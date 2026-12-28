"""预览：打开 riverside.blend，按 materials.json 搭两段平涂材质，用 Cycles（只算一次硬阴影射线）渲染。

亮 = color×贴图，暗 = shade×贴图，再乘顶点色 R，全部在 Gamma 空间里算，和游戏一致。
公共道具和树是同尺寸的占位（这里做成简单形体，方便看构图），河面、对岸、街对面的楼也只是预览背景，都不导出。

用法：python preview.py [--views a,b@night] [--out 目录] [--scale 1] [--samples 12] [--white] [--sheet 联系表.jpg]
不带 --views 就出终稿那一套（FINAL），写到 preview/。
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import bpy
from PIL import Image, ImageDraw

import paint as tx
import plan as pl
from kit import A, PI, TAU, Part, icosphere, norm, rad

BASE = Path(__file__).resolve().parent
GAME = BASE.parents[2] / 'game/Assets/SystemPrompt/Resources/World/riverside'
SUN = dict(pm=(238, 44), am=(118, 42), noon=(200, 58), dusk=(268, 9), night=(140, 50))
# 视角：相机 (x,y,z)，看向 (x,y,z)，视角（水平，度），时段。z 是绝对标高
VIEWS = {}
LIGHTS = []


def view(name, cam, to, fov=62, sun='pm', title=''):
    VIEWS[name] = (cam, to, fov, sun, title)


def ground(x, y): return float(pl.height(A([x], float), A([y], float))[0])


# ---------------------------------------------------------------- 天空
def sky(mode):
    W, Hh = 4096, 2048; el = np.linspace(90, -90, Hh)[:, None]
    stops = dict(night=[(-90, '#1B2140'), (0, '#3E4C82'), (12, '#2F3B70'), (45, '#1C2550'), (90, '#141B40')], dusk=[(-90, '#C98A86'), (0, '#FFD9A0'), (5, '#FFC38F'), (14, '#F7A79A'), (30, '#B99AC8'), (55, '#7C8CC8'), (90, '#5B74B8')]).get(mode, [(-90, '#CFE6EE'), (0, '#E4F4F8'), (8, '#C3E5F6'), (28, '#94CBF0'), (60, '#6BB0E6'), (90, '#579EDC')])
    a = [s[0] for s in stops]; c = A([tx.rgb(s[1]) for s in stops], float); im = np.stack([np.interp(el[:, 0], a, c[:, k]) for k in range(3)], 1)[:, None] * np.ones((1, W, 1))
    if mode == 'dusk':     # 西边更暖
        az = np.linspace(-180, 180, W)[None]; w = np.exp(-((az + 92) / 60) ** 2) * np.exp(-((el - 4) / 16) ** 2); im = im + (A([255, 236, 190.]) - im) * w[..., None] * .75
    img = Image.fromarray(im.astype('uint8')); d = ImageDraw.Draw(img); r = np.random.default_rng(5)
    if mode == 'night':
        for _ in range(420): x, y = r.uniform(0, W), r.uniform(100, 900); s = r.uniform(.8, 2.2); d.ellipse([x - s, y - s, x + s, y + s], (225, 232, 255))
    cols = dict(night=('#46548A', '#56659C'), dusk=('#E79AA0', '#FFE3C4')).get(mode, ('#CFE1F2', '#FFFFFF'))
    for i in range(13 if mode != 'night' else 7):
        s = r.uniform(.55, 1.25); x, y = (i + r.uniform(.25, .75)) * W / (13 if mode != 'night' else 7), Hh / 2 - (r.uniform(70, 150) if i % 2 else r.uniform(230, 420)); n = int(r.integers(6, 10)); L = r.uniform(90, 170) * s
        q = [(x + (i / (n - 1) - .5) * L * 2, y - math.sin(i / (n - 1) * PI) * L * .20 * r.uniform(.6, 1.2), (24 + 40 * math.sin(i / (n - 1) * PI)) * s * r.uniform(.8, 1.15)) for i in range(n)]
        for col, dy, k in ((cols[0], 10 * s, 1.), (cols[1], 0, .96)):
            for X, Y, R in q:
                for o in (-W, 0, W): d.ellipse([X + o - R * k, Y - R * k * .86 + dy, X + o + R * k, Y + R * k * .60 + dy], tx.rgb(col))
            for o in (-W, 0, W): d.rounded_rectangle([x + o - L, y + dy - 6 * s, x + o + L, y + dy + 26 * s], 18 * s, tx.rgb(col))
    return img


# ---------------------------------------------------------------- 材质
class G:
    """节点小帮手。"""
    def __init__(s, nt): s.nt = nt; nt.nodes.clear()
    def n(s, t, **k):
        x = s.nt.nodes.new(t)
        for a, b in k.items(): setattr(x, a, b)
        return x
    def link(s, a, b): s.nt.links.new(a, b); return s
    def math(s, op, a, b=None, c=None):
        x = s.n('ShaderNodeMath', operation=op)
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            if hasattr(v, 'is_output'): s.link(v, x.inputs[i])
            else: x.inputs[i].default_value = v
        return x.outputs[0]
    def vec(s, op, a, b=None, k=None):
        x = s.n('ShaderNodeVectorMath', operation=op)
        for i, v in enumerate((a, b)):
            if v is None: continue
            if hasattr(v, 'is_output'): s.link(v, x.inputs[i])
            else: x.inputs[i].default_value = v
        if k is not None:
            if hasattr(k, 'is_output'): s.link(k, x.inputs['Scale'])
            else: x.inputs['Scale'].default_value = k
        return x.outputs['Value' if op in ('DOT_PRODUCT', 'LENGTH', 'DISTANCE') else 'Vector']
    def mix(s, f, a, b): return s.vec('ADD', s.vec('SCALE', a, k=s.math('SUBTRACT', 1., f)), s.vec('SCALE', b, k=f))


def rawimg(path):
    im = bpy.data.images.load(str(path), check_existing=True); im.colorspace_settings.name = 'Non-Color'; return im


GRADE = dict(pm=((1, 1, 1), (1, 1, 1)), am=((1, 1, 1), (1, 1, 1)), noon=((1, 1, 1), (1, 1, 1)), dusk=((1.10, .84, .68), (.70, .58, .84)), night=((.40, .46, .74), (.30, .34, .60)))
FOG = dict(dusk='#F9C4A4', night='#33406F')


def nightmap(lamps, k=8):
    """夜里的灯光落点：俯视的光照图，RGB 是灯色之和，A 存灯的高度。"""
    W, Hh = int(161 * k), int(146 * k); M = np.zeros((Hh, W, 4), np.float32); w = np.full((Hh, W), 1e-6, np.float32)
    for (x, y, z), col, r in lamps:
        g = float(pl.height(A([np.clip(x, -73, 85.)]), A([np.clip(y, -72.9, 72.9)]))[0]); dz = min(abs(z - g), r * .75); a, b = int((x + 73) * k), int((y + 73) * k); R = int(r * k); xs = slice(max(0, a - R), min(W, a + R)); ys = slice(max(0, b - R), min(Hh, b + R))
        if xs.start >= xs.stop or ys.start >= ys.stop: continue
        X, Y = np.meshgrid(np.arange(xs.start, xs.stop), np.arange(ys.start, ys.stop)); q = np.clip(1 - np.sqrt(((X - a) / k) ** 2 + ((Y - b) / k) ** 2 + dz * dz) / r, 0, 1) ** 1.25; M[ys, xs, :3] += q[..., None] * A(col, np.float32) * 1.15; M[ys, xs, 3] += q * z; w[ys, xs] += q
    M[..., 3] = M[..., 3] / w / 40 + .5; M[..., :3] = np.minimum(M[..., :3], 1.15); im = bpy.data.images.get('NightMap') or bpy.data.images.new('NightMap', W, Hh, float_buffer=True, alpha=True); im.colorspace_settings.name = 'Non-Color'; im.alpha_mode = 'CHANNEL_PACKED'; im.pixels.foreach_set(M.ravel()); im.update(); return im


CROWN = dict(sakura='#E2B4DE', tree='#86AFC0', willow='#93B4BE', bush='#86AFC0', hedge='#86AFC0', flowers='#9DB4CC')       # 占位植物单独的背光色


def toon(m, spec, mode, tex, white=False):
    """spec: materials.json 里的一项。"""
    m.use_nodes = True; g = G(m.node_tree); az, el = (rad(v) for v in SUN[mode]); sun = A([math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)])
    col, sh = (A(tx.rgb(spec[k])) / 255. for k in ('color', 'shade')); lg, dg = (A(v, float) for v in GRADE[mode]); kind = spec['kind']; out = g.n('ShaderNodeOutputMaterial'); em = g.n('ShaderNodeEmission')
    geo = g.n('ShaderNodeNewGeometry'); alpha = None
    if white: base = None; col, sh = A([.94, .94, .95]), A([.66, .67, .76])
    if spec.get('tex') and (not white or kind == 'cutout'):
        t = g.n('ShaderNodeTexImage', image=rawimg(tex / spec['tex']), interpolation='Linear'); alpha = t.outputs['Alpha'] if kind == 'cutout' else None
        base = None if white else t.outputs['Color']
    else: base = None
    nl = g.vec('DOT_PRODUCT', geo.outputs['Normal'], tuple(sun)); back = geo.outputs['Backfacing']
    if kind == 'cutout': nl = g.math('ADD', nl, .0)
    lit = g.math('GREATER_THAN', nl, .06)
    dv = g.n('ShaderNodeCombineXYZ'); [setattr(dv.inputs[i], 'default_value', float(sun[i])) for i in range(3)]      # 方向必须连线，不连就默认用法线
    pos = g.vec('ADD', geo.outputs['Position'], g.vec('SCALE', geo.outputs['True Normal'], k=g.math('SUBTRACT', .02, g.math('MULTIPLY', back, .04)))); sun_in, thru = None, None
    for i in range(3):       # 打到叶片卡片就查那一点贴图的透明度，镂空处继续往前走，最多穿三层
        rc = g.n('ShaderNodeRaycast'); rc.sample_attribute_items.new('VECTOR', 'UVMap'); rc.sample_attribute_items.new('FLOAT', 'Leaf'); rc.inputs['Value_0'].default_value = 'UVMap'; rc.inputs['Value_1'].default_value = 'Leaf'
        g.link(pos, rc.inputs['Position']); g.link(dv.outputs[0], rc.inputs['Direction']); rc.inputs['Length'].default_value = 160; hit = rc.outputs['Is Hit']; free = g.math('SUBTRACT', 1., hit)
        sun_in = free if thru is None else g.math('ADD', sun_in, g.math('MULTIPLY', thru, free)); lt = g.n('ShaderNodeTexImage', image=rawimg(tex / 'leaf.png'), interpolation='Closest'); g.link(rc.outputs['Attribute_0'], lt.inputs['Vector'])
        cut = g.math('MULTIPLY', hit, g.math('MULTIPLY', rc.outputs['Attribute_1'], g.math('LESS_THAN', lt.outputs['Alpha'], .5))); thru = cut if thru is None else g.math('MULTIPLY', thru, cut); pos = g.vec('ADD', rc.outputs['Hit Position'], g.vec('SCALE', dv.outputs[0], k=.02))
    lit = g.math('MULTIPLY', lit, g.math('ADD', sun_in, thru))
    at = g.n('ShaderNodeAttribute', attribute_name='Raw'); sep = g.n('ShaderNodeSeparateXYZ'); g.link(at.outputs['Vector'], sep.inputs[0]); ao = sep.outputs[0]; rnd = sep.outputs[2]
    c1, c0 = tuple(col * lg), tuple(sh * dg)
    f = g.mix(lit, c0, c1)
    if mode == 'night':
        ps = g.n('ShaderNodeSeparateXYZ'); g.link(geo.outputs['Position'], ps.inputs[0]); uv = g.n('ShaderNodeCombineXYZ'); g.link(g.math('DIVIDE', g.math('ADD', ps.outputs[0], 73.), 161.), uv.inputs[0]); g.link(g.math('DIVIDE', g.math('ADD', ps.outputs[1], 73.), 146.), uv.inputs[1])
        lm = g.n('ShaderNodeTexImage', image=bpy.data.images['NightMap'], interpolation='Linear', extension='CLIP'); g.link(uv.outputs[0], lm.inputs['Vector']); up = g.math('SUBTRACT', ps.outputs[2], g.math('MULTIPLY', g.math('SUBTRACT', lm.outputs['Alpha'], .5), 40.))
        k = g.math('SUBTRACT', 1., g.math('MULTIPLY', g.math('MAXIMUM', g.math('SUBTRACT', up, .5), 0.), .28)); k = g.math('MAXIMUM', k, 0.); q = g.n('ShaderNodeSeparateXYZ'); g.link(lm.outputs['Color'], q.inputs[0]); f = g.vec('SCALE', f, k=g.math('SUBTRACT', 1., g.math('MULTIPLY', g.math('MINIMUM', g.math('MULTIPLY', q.outputs[0], k), 1.), .55))); f = g.vec('ADD', f, g.vec('SCALE', g.vec('MULTIPLY', lm.outputs['Color'], tuple(col)), k=k))       # 灯下暖光盖过夜色
    if base is not None: f = g.vec('MULTIPLY', f, base)
    f = g.vec('SCALE', f, k=ao)
    if not white and mode in ('night', 'dusk') and spec.get('night'):
        k = spec['night'] * (1 if mode == 'night' else .5); e = g.vec('MULTIPLY', base, tuple(col)) if base is not None else tuple(col)
        if kind == 'window':
            on = g.math('GREATER_THAN', rnd, .45); f = g.mix(on, f, g.vec('MULTIPLY', e, (1.15, .98, .66)) if mode == 'night' else f)
        elif kind in ('lamp', 'sign'): f = g.vec('SCALE', e, k=min(1.25, .55 + .35 * k))
    if not white:      # 一点空气感
        cam = g.n('ShaderNodeCameraData'); fog = g.math('MULTIPLY', g.math('SUBTRACT', 1., g.math('EXPONENT', g.math('MULTIPLY', cam.outputs['View Distance'], -1 / 420.))), .75)
        f = g.mix(fog, f, tuple(A(tx.rgb(FOG.get(mode, '#D5ECF6'))) / 255.))
    g.link(f, em.inputs['Color']); sf = em.outputs[0]
    if kind == 'glass' or (kind == 'cutout' and alpha is not None):
        tr = g.n('ShaderNodeBsdfTransparent'); mx = g.n('ShaderNodeMixShader')
        if kind == 'glass': mx.inputs[0].default_value = spec.get('alpha', .35)
        else: g.link(g.math('GREATER_THAN', alpha, .5), mx.inputs[0])
        g.link(tr.outputs[0], mx.inputs[1]); g.link(sf, mx.inputs[2]); sf = mx.outputs[0]
    if kind != 'cutout':       # 和游戏一样剔除背面，哪里开口、哪里面朝反了一眼就能看见
        tr = g.n('ShaderNodeBsdfTransparent'); mx = g.n('ShaderNodeMixShader'); g.link(back, mx.inputs[0]); g.link(sf, mx.inputs[1]); g.link(tr.outputs[0], mx.inputs[2]); sf = mx.outputs[0]
    g.link(sf, out.inputs['Surface'])


# ---------------------------------------------------------------- 占位道具
def blob(r, seed, k=.16, sub=3, z=.9):
    V, F = icosphere(sub); g = np.random.default_rng(seed); d = norm(g.normal(size=(16, 3))); q = np.max(V @ d.T, 1); q = 1 - k + k * (q - q.min()) / np.ptp(q) * 1.6
    return V * q[:, None] * r * A([1, 1, z]), F


def proxies():
    """id → Part（尺寸照规格表，正面朝 -Y）。"""
    D = {}

    def crown(n, h, w, cols, trunk, seed, form='round'):
        p = Part(); g = np.random.default_rng(seed); th = h * .42; p.tube([(0, 0, -.05), (.06, .02, th * .5), (0, 0, th), (.05, -.04, h * .66)], [.21 * w / 6, .17 * w / 6, .14 * w / 6, .06], trunk, 8)
        if form == 'willow':
            for i in range(7):       # 伞形树冠
                a = i * 2.4; rr = w * .24 * (i > 0); V, F = blob(w * (.25 if i else .30), seed * 7 + i, .16, 3, .62); p.tri(V + A([rr * math.cos(a), rr * math.sin(a), h * (.84 if i else .90)]), F, cols[i % 2], 60)
            for i in range(84):      # 垂下来的枝条：借藤蔓卡片，绕冠沿三圈
                a = i * 2.39996; k = i % 3; rr = w * (.27, .39, .49)[k]; z1 = h * (.90, .85, .77)[k]; L = h * g.uniform(.40, .62); W_ = g.uniform(.95, 1.35); d = A([math.cos(a), math.sin(a), 0]); s = A([-d[1], d[0], 0]); t = np.linspace(0, 1, 4); c = d * (rr * (.93 + .16 * np.sin(t * 2.1)))[:, None] + A([0, 0, 1.]) * (z1 - L * t)[:, None]
                u0, v0, u1, v1 = tx.atlas('leaf.vine', (0, 0, 1, 1))
                for q in range(3): X = A([c[q + 1] - s * W_ / 2, c[q + 1] + s * W_ / 2, c[q] + s * W_ / 2, c[q] - s * W_ / 2]); va, vb = v1 + (v0 - v1) * t[q + 1], v1 + (v0 - v1) * t[q]; U = A([(u0, va), (u1, va), (u1, vb), (u0, vb)]); ix = [[0, 1, 2], [0, 2, 3]]; p.emit('leaf.vine', X[ix], np.broadcast_to(norm(d + A([0, 0, .8])), (2, 3, 3)), U[ix], r=1.)
        else:
            m = 11
            for i in range(m):
                t = i / (m - 1); a = i * 2.4; rr = w * .5 * (.60 if i else 0) * math.sqrt(t + .15); z = th + (h - th) * (.42 + .30 * g.random()) if i else th + (h - th) * .60; V, F = blob(w * (.27 if i else .34) * g.uniform(.9, 1.12), seed * 31 + i); p.tri(V + A([rr * math.cos(a), rr * math.sin(a), min(z, h - w * .25)]), F, cols[i % len(cols)], 60)
            for s in (-1, 1): p.tube([(0, 0, th * .7), (s * w * .13, .1, th * 1.05), (s * w * .22, .2, th * 1.35)], [.1, .07, .04], trunk, 6)
        D[n] = p
    crown('sakura_a', 6.4, 6.2, ['paint.pink', 'paint.pink!', 'paint.lpink'], 'paint.bark', 1); crown('sakura_b', 7.2, 6.8, ['paint.pink', 'paint.pink!', 'paint.pink'], 'paint.bark', 2); crown('sakura_c', 6.8, 6.4, ['paint.pink!', 'paint.pink', 'paint.lpink'], 'paint.bark', 3)
    crown('sakura_young', 4, 2.9, ['paint.pink', 'paint.pink!'], 'paint.bark', 4); crown('tree_green_a', 7, 6, ['paint.leafg', 'paint.moss', 'paint.leafg'], 'paint.brown', 5); crown('tree_green_b', 7, 5.6, ['paint.leafg', 'paint.leafg', 'paint.dkgreen'], 'paint.brown', 6); crown('willow', 7.2, 6.4, ['paint.leafg', 'paint.moss', 'paint.leafg!', 'paint.moss!'], 'paint.brown', 7, 'willow')
    b = Part(); [b.box((0, -.2 + i * .16, .42), (1.6, .13, .04), 'wood.honey', .008) for i in range(4)]; [b.box((0, .27 + i * .02, .55 + i * .13), (1.6, .03, .10), 'wood.honey', .008) for i in range(2)]; [b.box((s * .62, .0, 0), (.06, .5, .42), 'paint.char', .01) for s in (-1, 1)]; [b.box((s * .62, .27, .4), (.05, .04, .4), 'paint.char', .01) for s in (-1, 1)]; D['bench_wood'] = b
    D['bench_stone'] = Part().box((0, 0, .33), (1.8, .5, .12), 'stone.slab', .02).box((-.6, 0, 0), (.3, .4, .33), 'stone.plain', .02).box((.6, 0, 0), (.3, .4, .33), 'stone.plain', .02)
    l = Part().cyl((0, 0, 0), .13, .3, 'paint.navy', 10).tube([(0, 0, .3), (0, 0, 3.2)], .045, 'paint.navy', 8).cyl((0, 0, 3.2), .17, .06, 'paint.navy', 10).cyl((0, 0, 3.26), .13, .34, 'lamp.lwarm', 8, r2=.17).cyl((0, 0, 3.6), .24, .12, 'paint.navy', 8, r2=.05).ball((0, 0, 3.75), .05, 'paint.navy', 6, 4); D['lamp_retro'] = l
    q = Part()
    for s, m in ((-1, 'paint.sky'), (1, 'paint.mint')):
        q.box((s * .30, 0, .06), (.54, .48, .80), m, .03).box((s * .30, 0, 0), (.46, .40, .06), 'paint.char', 0).box((s * .30, 0, .86), (.58, .52, .05), 'paint.white', .015).lathe([(.25, .91), (.20, 1.02), (.001, 1.06)], m, 14, (s * .30, 0, 0)).box((s * .30, -.245, .66), (.30, .02, .09), 'paint.ink', .008).box((s * .30, -.245, .30), (.24, .015, .20), 'paint.white', .008)
    D['bins'] = q; D['vending_a'] = Part().box((0, 0, 0), (1.15, .75, 1.83), 'paint.white', .03).box((0, -.36, .8), (1.0, .04, .85), 'paint.aqua', .01); D['vending_b'] = Part().box((0, 0, 0), (1.15, .75, 1.83), 'paint.pink', .03).box((0, -.36, .8), (1.0, .04, .85), 'paint.aqua', .01)
    for v in 'ab':
        for r_ in range(3): [D['vending_' + v].cyl((-.36 + .145 * i, -.395, .86 + .27 * r_), .042, .17, ('paint.coral', 'paint.teal', 'paint.yellow', 'paint.blue')[(i + r_ * 2) % 4], 8) for i in range(6)]
        D['vending_' + v].box((-.05, -.375, .28), (.72, .03, .20), 'paint.char', .01).box((.44, -.375, .52), (.12, .03, .22), 'paint.lgray', .008)
    D['notice_board'] = Part().box((-.8, 0, 0), (.08, .08, 2.), 'wood.dark', .01).box((.8, 0, 0), (.08, .08, 2.), 'wood.dark', .01).box((0, 0, .8), (1.7, .1, 1.05), 'wood.honey', .02); D['bike_rack'] = Part().tube([(-1.2, 0, 0), (-1.2, 0, .8), (1.2, 0, .8), (1.2, 0, 0)], .03, 'paint.lgray', 6)
    D['a_board'] = Part().box((0, 0, 0), (.6, .3, .9), 'wood.honey', .02); D['cone'] = Part().cyl((0, 0, 0), .2, .03, 'paint.coral', 8).cyl((0, 0, .03), .13, .67, 'paint.coral', 10, r2=.03); D['bollard'] = Part().cyl((0, 0, 0), .09, .8, 'paint.navy', 10)
    D['planter'] = Part().box((0, 0, 0), (1.2, .45, .4), 'wood.dark', .02).add(Part().ball((-.3, 0, .42), .25, 'paint.leafg', 8, 4, (1, .8, .8))).add(Part().ball((.25, 0, .42), .27, 'paint.rose', 8, 4, (1, .8, .7))); D['crates'] = Part().box((0, 0, 0), (.9, .6, .45), 'wood.honey', .02).box((.1, 0, .45), (.6, .5, .45), 'wood.honey', .02)
    D['cafe_set'] = Part().cyl((0, 0, 0), .03, .7, 'paint.white', 8).cyl((0, 0, .7), .38, .03, 'wood.honey', 16)
    for a in (0, 2.1, 4.2): D['cafe_set'].cyl((.62 * math.cos(a), .62 * math.sin(a), .42), .2, .04, 'paint.sky', 12).cyl((.62 * math.cos(a), .62 * math.sin(a), 0), .03, .42, 'paint.white', 6)
    D['parasol_set'] = Part().add(D['cafe_set']).cyl((0, 0, .7), .03, 1.6, 'paint.white', 8).cyl((0, 0, 2.05), 1.1, .35, 'paint.pink', 8, r2=.05)
    V, F = blob(.5, 9, .2, 2, .82); D['bush_round'] = Part().tri(V + A([0, 0, .38]), F, 'paint.leafg', 60); h = Part(); [h.tri(blob(.42, 20 + i, .2, 2, 1.)[0] * A([1, .85, 1.05]) + A([-.72 + i * .48, 0, .45]), F, 'paint.leafg', 60) for i in range(4)]; D['hedge'] = h
    for n, cs in (('flowers_a', ('paint.rose', 'paint.white', 'paint.yellow')), ('flowers_b', ('paint.lilac', 'paint.white', 'paint.sky'))):
        p = Part(); g = np.random.default_rng(3); V, F = blob(.44, 8, .2, 2, .30); p.tri(V + A([0, 0, .05]), F, 'paint.leafg', 60)
        for i in range(9): a, r = i * 2.4, .44 * math.sqrt((i + .3) / 9); p.card('leaf.' + ('bloom' if n == 'flowers_a' else 'daisy'), (r * math.cos(a), r * math.sin(a), .02), .50, .40, yaw=a, cross=2)
        for i in range(20): a, r = g.uniform(0, TAU), .42 * math.sqrt(g.random()); p.ball((r * math.cos(a), r * math.sin(a), .36 - .3 * r), .038, cs[i % 3], 6, 3)
        D[n] = p
    D['grass'] = Part().card('leaf.tuft1', (0, 0, 0), .6, .3, cross=2); D['bike_a'] = Part().tube([(0, -.85, .33), (0, -.5, .33), (0, 0, .33), (0, .55, .33)], .02, 'paint.sky', 5).lathe([(.31, -.02), (.33, 0), (.31, .02)], 'paint.char', 14, (0, -.55, .33), R=A([[0, 0, 1], [1, 0, 0], [0, 1, 0]])).lathe([(.31, -.02), (.33, 0), (.31, .02)], 'paint.char', 14, (0, .55, .33), R=A([[0, 0, 1], [1, 0, 0], [0, 1, 0]])).tube([(0, -.45, .95), (0, -.5, .33)], .02, 'paint.sky', 5).tube([(0, .25, .9), (0, 0, .33)], .02, 'paint.sky', 5).box((0, .25, .9), (.14, .24, .05), 'paint.dbrown', .01); D['bike_b'] = D['bike_a']
    D['string_lights'] = Part().tube([(4 * t, 0, -.9 * 4 * t * (1 - t) * .5) for t in np.linspace(0, 1, 9)], .008, 'paint.char', 4)
    for t in np.linspace(.06, .94, 8): D['string_lights'].ball((4 * t, 0, -1.8 * t * (1 - t) - .07), .05, 'lamp.lwarm', 6, 4)
    D['flag'] = Part().cyl((0, 0, 0), .02, 2.4, 'paint.white', 6).box((.3, 0, 1.2), (.55, .02, 1.1), 'paint.coral', 0); D['phone_booth'] = Part().box((0, 0, 0), (.95, .95, 2.3), 'paint.coral', .04); D['fountain_drink'] = Part().box((0, 0, 0), (.4, .4, .95), 'paint.lgray', .03)
    D['wifi_beacon'] = Part().cyl((0, 0, 0), .4, .16, 'paint.white', 16).cyl((0, 0, .16), .1, 2.5, 'paint.lgray', 10).ball((0, 0, 2.85), .16, 'lamp.lcold', 10, 6)
    for i in (1, 2): D['wifi_beacon'].lathe([(.18 * i + .06, -.02), (.18 * i + .08, 0), (.18 * i + .06, .02)], 'paint.green', 24, (0, 0, 2.85), R=A([[1, 0, 0], [0, 0, -1], [0, 1, 0]]))
    for n, top, bot in (('person_a', 'paint.navy', 'paint.steel'), ('person_b', 'paint.white', 'paint.navy'), ('person_c', 'paint.sky', 'paint.char'), ('person_d', 'paint.rose', 'paint.cream')):
        p = Part().tube([(-.09, 0, .04), (-.08, 0, .8)], [.055, .075], 'paint.skin' if n == 'person_b' else bot, 8).tube([(.09, 0, .04), (.08, 0, .8)], [.055, .075], 'paint.skin' if n == 'person_b' else bot, 8); p.lathe([(.20, .66), (.17, .92), (.15, 1.05), (.19, 1.28), (.12, 1.40), (.05, 1.43)], top, 12); p.lathe([(.23, .60), (.17, .95)], bot, 12)
        for s in (-1, 1): p.tube([(s * .18, 0, 1.33), (s * .24, .02, 1.08), (s * .22, -.05, .82)], [.05, .045, .035], top, 7); p.box((s * .09, -.05, 0), (.10, .24, .07), 'paint.char', .02)
        p.ball((0, 0, 1.54), .115, 'paint.skin', 12, 8).ball((0, .025, 1.565), .13, dict(person_a='paint.dbrown', person_b='paint.ink', person_c='paint.brown', person_d='paint.dbrown')[n], 12, 6, z0=-.15); D[n] = p
    return D


def instance(name, part, coll):
    """占位件和背景：不走 AO，直接给白色顶点色。"""
    import bake
    d = bake.flat(part); z = d['P'][..., 2]; t = (z - z.min()) / max(1e-6, np.ptp(z)); d['R'] = np.where(d['R'] < 0, .84 + .16 * np.clip(t * 1.5, 0, 1) if name.startswith('PX_') else 1., d['R']); return bake.mesh(name, d, np.ones(len(d['P']), bool), coll)


def backdrop(coll, layout):
    p = Part(); g = np.random.default_rng(9)
    X = [85, 150]; p.quads('water', [[(85, -160, -3), (150, -160, -3), (150, 160, -3), (85, 160, -3)]])
    for x0, x1, z0, z1, m in ((150, 160, -3.2, 2.2, 'grass'), (160, 230, 2.2, 2.4, 'grass')): p.quads(m, [[(x0, -160, z0), (x1, -160, z1), (x1, 160, z1), (x0, 160, z0)]])
    for s in (1, -1):                                 # 南北两侧的路和街
        p.quads('paint.lgray', [[(-160, s * 80 - 7, .115), (160, s * 80 - 7, .115), (160, s * 80 + 7, .115), (-160, s * 80 + 7, .115)]] if s > 0 else [[(-160, -87, .115), (160, -87, .115), (160, -73, .115), (-160, -73, .115)]])
        p.quads('paint.slate', [[(-160, s * 80 - 4, .125), (160, s * 80 - 4, .125), (160, s * 80 + 4, .125), (-160, s * 80 + 4, .125)]])
    p.quads('paint.lgray', [[(-87, -73, .115), (-73, -73, .115), (-73, 73, .115), (-87, 73, .115)]]); p.quads('paint.slate', [[(-84, -73, .125), (-76, -73, .125), (-76, 73, .125), (-84, 73, .125)]])
    for y in np.arange(-2.6, 3, 1.): p.box((-80, y, .125), (7.4, .5, .01), 'paint.white', 0, skip='b')
    cols = ['paint.cream', 'paint.white', 'paint.pale', 'paint.warm', 'paint.lgray']; roofs = ['paint.navy', 'paint.brick', 'paint.steel', 'paint.teal']
    def house(x, y, w, d, h, i, face):
        p.box((x, y, 0), (w, d, h), cols[i % 5], .05); p.box((x, y, h), (w + .5, d + .5, .4), roofs[i % 4], .05)
        for k in range(int(h // 3)):
            for q in np.arange(-w / 2 + 1.4, w / 2 - .6, 2.6): p.box((x + q, y - face * (d / 2), 1.0 + k * 3), (1.3, .12, 1.4), 'window', 0)
    i = 0
    for x in np.arange(-150, 60, 13.): i += 1; h = g.uniform(5.5, 11); house(x, 97 + g.uniform(0, 5), 11, 10, h, i, 1); i += 1; h = g.uniform(5.5, 10); house(x, -97 - g.uniform(0, 5), 11, 10, h, i, -1)
    for y in np.arange(-150, 160, 13.):
        i += 1; h = g.uniform(5, 8.5); w = 10; p.box((-97 - g.uniform(0, 5), y, 0), (w, 11, h), cols[i % 5], .05); p.box((-98, y, h), (w + 3, 11.6, .4), roofs[i % 4], .05)
        i += 1; h = g.uniform(6, 20); p.box((205 + g.uniform(0, 25), y, 2), (12, 11, h), cols[i % 5], .05); p.box((205 + g.uniform(0, 20), y + 5, 2), (9, 9, h * .7), cols[(i + 2) % 5], .05)
    o = instance('Backdrop', p, coll); o.visible_shadow = False
    D = proxies(); px = {}
    for it in layout['props']:
        n = it['id']
        if n not in D: D[n] = Part().box((0, 0, 0), (.6, .6, .8), 'paint.mgray', .03)
        if n not in px:
            px[n] = instance('PX_' + n, D[n], coll); px[n].hide_render = True; fam = next((k for k in CROWN if n.startswith(k)), None)
            if fam:
                me = px[n].data; me.materials[me.materials.find('M_rv_paint')] = bpy.data.materials.get('PX_' + fam) or bpy.data.materials.new('PX_' + fam)
        q = bpy.data.objects.new('px', px[n].data); q.location = (it['pos'][0], it['pos'][2], it['pos'][1]); q.rotation_euler = (0, 0, PI - rad(it['yaw'])); q.scale = (it['scale'],) * 3; coll.objects.link(q)
    ppl = ['person_a', 'person_b', 'person_c', 'person_d']
    for i, it in enumerate(layout['stands']):
        if it['pose'] in ('sit',) or i % 2: continue
        n = ppl[i % 4 if it['who'] != 'student' else i // 2 % 2]
        if n not in px: px[n] = instance('PX_' + n, D[n], coll); px[n].hide_render = True
        q = bpy.data.objects.new('px', px[n].data); q.location = (it['pos'][0], it['pos'][2], it['pos'][1]); q.rotation_euler = (0, 0, PI - rad(it['yaw'])); coll.objects.link(q)
    for it in layout['spots']:
        if it['kind'] == 'wifi': px['w'] = instance('PX_wifi', D['wifi_beacon'], coll); px['w'].location = (it['pos'][0], it['pos'][2], it['pos'][1])


def raw_attr():
    """给每个网格写原始数值的顶点色，着色器直接用。"""
    done = set()
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.data.name in done or not o.data.color_attributes: continue
        me = o.data; done.add(me.name); n = len(me.loops)
        if 'Raw' not in me.attributes:
            c = np.zeros(n * 4, np.float32); me.color_attributes['Col'].data.foreach_get('color_srgb', c); a = me.attributes.new('Raw', 'FLOAT_VECTOR', 'CORNER'); a.data.foreach_set('vector', c.reshape(-1, 4)[:, :3].ravel())
        if 'Leaf' not in me.attributes:
            mi = np.zeros(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', mi); lf = np.array([m is not None and m.name.endswith('_leaf') for m in me.materials] or [False], np.float32); me.attributes.new('Leaf', 'FLOAT', 'FACE').data.foreach_set('value', lf[np.minimum(mi, len(lf) - 1)])


def setup(blend=None, layout=None, mats=None, tex=None):
    if blend: bpy.ops.wm.open_mainfile(filepath=str(blend))
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.use_denoising = False; c.max_bounces = 0; c.transparent_max_bounces = 24; c.use_adaptive_sampling = False; c.seed = 1
    sc.render.use_persistent_data = False; sc.view_settings.view_transform = 'Raw'; sc.view_settings.look = 'None'; sc.display_settings.display_device = 'sRGB'; sc.render.image_settings.file_format = 'PNG'; sc.render.film_transparent = False; sc.cycles.pixel_filter_type = 'BLACKMAN_HARRIS'; sc.cycles.filter_width = 1.3
    if 'Preview' not in bpy.data.collections: co = bpy.data.collections.new('Preview'); sc.collection.children.link(co); backdrop(co, layout)
    for n in ('Collision', 'Far'):
        if n in bpy.data.collections: bpy.data.collections[n].hide_render = True
    return sc


def render(names, out, layout, mats, tex, scale=1., samples=12, white=False, tag=''):
    sc = bpy.context.scene; state = None; res = []; out = Path(out); out.mkdir(parents=True, exist_ok=True)
    lamps = [((l['pos'][0], l['pos'][2], l['pos'][1]), A(tx.rgb(l['color'])) / 255., l['range']) for l in layout['lamps']] + [((p['pos'][0], p['pos'][2], p['pos'][1] + 3.4), A(tx.rgb('#FFD9A0')) / 255., 8.) for p in layout['props'] if p['id'].startswith('lamp_')]
    for nm in sorted(names, key=lambda n: VIEWS[n][3]):
        cam, to, fov, mode, _ = VIEWS[nm]
        if state != mode:
            raw_attr()
            if mode == 'night': nightmap(lamps)
            for n, h in CROWN.items():
                if 'PX_' + n in bpy.data.materials: toon(bpy.data.materials['PX_' + n], dict(mats['M_rv_paint'], shade=h), mode, tex, white)
            for m in bpy.data.materials:
                if m.name in mats: toon(m, mats[m.name], mode, tex, white)
            f = Path(out) / f'.sky_{mode}.png'; sky(mode).save(f); w = sc.world or bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True; g = G(w.node_tree); im = bpy.data.images.load(str(f), check_existing=False); im.colorspace_settings.name = 'Non-Color'; e = g.n('ShaderNodeTexEnvironment', image=im); b = g.n('ShaderNodeBackground'); g.link(e.outputs[0], b.inputs[0]); g.link(b.outputs[0], g.n('ShaderNodeOutputWorld').inputs[0]); state = mode
            if white: b.inputs[0].default_value = (.86, .88, .93, 1); w.node_tree.links.remove(b.inputs[0].links[0])
        cd = bpy.data.cameras.get('Cam') or bpy.data.cameras.new('Cam'); co = bpy.data.objects.get('Cam')
        if not co: co = bpy.data.objects.new('Cam', cd); sc.collection.objects.link(co)
        d = A(to, float) - A(cam, float); from_ = A(cam, float)
        from mathutils import Vector
        co.location = from_; co.rotation_euler = Vector(d).to_track_quat('-Z', 'Y').to_euler(); cd.clip_end = 900; cd.clip_start = .05
        if fov < 0: cd.type = 'ORTHO'; cd.ortho_scale = -fov
        else: cd.type = 'PERSP'; cd.angle = rad(fov)
        W, Hh = (1280, 720) if fov > 0 else (1280, 1120); sc.render.resolution_x = int(W * scale); sc.render.resolution_y = int(Hh * scale); sc.render.resolution_percentage = 100; sc.cycles.samples = samples; sc.camera = co
        p = out / f'{nm}{tag}.png'; sc.render.filepath = str(p); bpy.ops.render.render(write_still=True); res.append(p)
    return res


def sheet(files, path, cols=3, w=640):
    from paint import font
    ims = [Image.open(f).convert('RGB') for f in files]; hs = [int(i.height * w / i.width) for i in ims]; rows = [max(hs[k:k + cols]) for k in range(0, len(ims), cols)]
    S = Image.new('RGB', (w * cols, sum(rows)), (30, 30, 40)); d = ImageDraw.Draw(S)
    for k, im in enumerate(ims):
        x, y = k % cols * w, sum(rows[:k // cols]); S.paste(im.resize((w, hs[k]), Image.LANCZOS), (x, y)); d.rectangle([x, y, x + 12 * len(files[k].stem) + 12, y + 24], (30, 30, 40)); d.text((x + 6, y + 2), files[k].stem, (255, 255, 255), font(16))
    S.save(path, quality=88)


# ---------------------------------------------------------------- 视角
E, P_ = 1.65, -.78          # 眼睛的标高：公园里、亲水平台上（堤顶是 5.6）
for k, v in dict(
    gate=((-77, -1, 1.7), (-60, .5, 3.2), 66), avenue=((-46, 1.4, E), (-20, -.4, 3.), 62), plaza=((-9.6, -4.4, 1.7), (20, 3, 4.2), 68), truck=((-17.2, -8.2, E), (-10.4, -14.6, 1.75), 66), picnic=((-3.6, 6, 1.7), (-13, 11.4, .2), 62),
    pond=((-22, 25.4, 1.75), (-36, 36, .7), 66), wist=((-60.8, 12.8, 1.7), (-44, 13.4, 1.9), 64), play=((-26.4, -17.6, 1.7), (-42, -28, 1.4), 68), net=((-34.6, -19, 1.7), (-31, -23.6, 2.3), 66), tow=((-42.4, -19.8, 1.7), (-46.4, -25.2, 2.4), 60),
    theatre=((1.6, -31.8, 1.7), (15, -39, 2.2), 70), toilet=((-3, -50.4, 1.7), (-14, -56, 1.9), 62), fit=((-43.2, -61.6, 1.7), (-54, -54.5, .9), 66), bastion=((8, -6.6, E), (27, 1.4, 6.2), 72),
    crest=((41, -24, 5.6), (36.5, 2, 7.4), 66), crestn=((41.6, 27, 5.55), (44.5, 60, 3.8), 66), rail=((40.4, 6.6, 5.6), (74, 24, -2.2), 66), sunset=((35.9, 14.6, 5.6), (0, 13, 1), 66), bridge=((42.6, 38.6, 5.6), (58, 42, 5.2), 62), rampa=((44.6, -13.2, 5.65), (47.6, -23, 3.4), 70), stepstop=((43.4, -7.6, 5.7), (50.4, 1.8, 3.2), 70),
    steps=((74.4, -3.2, P_), (52, 1, 4.2), 68), stepsz=((66.6, 0, P_), (54, 0, 1.6), 62), platform=((67.4, -11.4, P_), (84, 14, -1.8), 70), basin=((69.6, 20.8, P_), (84, 30.4, -1.9), 70), lampr=((66.4, 24.8, .2), (76.4, 26.6, -2.4), 62), kayak=((72.6, 40, P_), (77.6, 37.4, -1.5), 58),
    fish=((81.6, 9.2, P_), (86.2, 15.8, -2.2), 62), stones=((69.4, -34.8, P_), (80.6, -37.2, -2.5), 60), heron=((80.6, -20.6, -.9), (75.6, -31, -2.6), 56), levee=((80.8, 58, P_), (60, 30, .8), 68), ramp=((52.8, -29.8, 4.6), (72, -40, -2.6), 66),
    top=((7.5, 0, 140), (7.5, .01, 0), -166), topc=((42, 0, 60), (42, .01, 0), -40), topr=((74, 4, 60), (74, 4.01, 0), -44), islet=((75.4, -33.2, P_), (79.4, -37, -2.6), 58), rule=((-35.4, -17.9, 1.6), (-36.6, -16.0, 1.3), 40), petals=((-52.4, 3.2, E), (-48.2, 8.2, .2), 60), door=((35.4, -2.6, 5.6), (30.4, -.4, 5.5), 62), tele=((43.6, 8.8, 5.6), (46.6, 12.6, 5.), 56), seats=((19.6, -32.4, 3.6), (8.2, -37, 1.4), 64), wave=((60.8, 1.2, 1.5), (77, 0, -2.4), 66), slide=((-41.6, -29.6, 1.6), (-47.2, -25.6, 1.4), 62), swing=((-49.6, -19.8, 1.6), (-52.2, -28.6, 1.4), 62), pier=((67.6, 18.8, -.6), (76.4, 28.6, -1.7), 72), pier2=((68.3, 21.2, P_), (74.4, 25.6, -1.6), 66), oldboat=((67.9, 21.5, P_), (71.0, 23.5, -1.95), 56), oldboat2=((74.6, 26.3, P_), (70.6, 23.2, -2.1), 52), oldboat3=((69.5, 26.4, P_), (71.0, 23.2, -2.05), 58), marks=((69.05, 23.95, -1.55), (70.25, 23.72, -2.2), 34), lantern=((69.0, 25.3, -1.2), (70.2, 24.3, -1.7), 40), stone=((22.5, 3.7, 5.4), (25.5, 1.5, 4.25), 48), stone2=((23.6, -.6, 5.5), (25.4, 1.5, 4.3), 44), dusk=((74, -2.4, P_), (40, .6, 6.4), 58, 'dusk'), night1=((8, -6.6, E), (27, 1.4, 6), 72, 'night'), night2=((67.6, 12.4, P_), (84, 27, -1.2), 70, 'night'), night3=((-17.2, -8.2, E), (-10.4, -14.6, 1.75), 66, 'night')).items(): view(k, *v)
FINAL = dict(day1_gate='gate', day2_pond='pond@am', day3_truck='truck', day4_play='play', day5_theatre='theatre', day6_lighthouse='bastion', day7_steps='steps@am', day8_pier='pier', day9_oldboat='oldboat', day10_stone='stone', dusk_lighthouse='dusk', night1_plaza='night1', night2_platform='platform@night', night3_oldboat='pier2@night', top='top', white='bastion')


def main():
    import argparse
    import shutil
    import tempfile
    a = argparse.ArgumentParser(); a.add_argument('--views'); a.add_argument('--out', type=Path, default=BASE / 'preview'); a.add_argument('--scale', type=float, default=1.); a.add_argument('--samples', type=int, default=12); a.add_argument('--sheet', type=Path); a.add_argument('--white', action='store_true'); k = a.parse_args()
    L, M = (json.load(open(GAME / f)) for f in ('layout.json', 'materials.json')); setup(blend=BASE / 'riverside.blend', layout=L); t = Path(tempfile.mkdtemp()); k.out.mkdir(parents=True, exist_ok=True)
    jobs = {n: FINAL.get(n, n) for n in k.views.split(',')} if k.views else FINAL; made = {}
    for n in list(jobs.values()):          # 写成 avenue@night 就把那个视角换个时段
        if '@' in n: b, m = n.split('@'); VIEWS[n] = (*VIEWS[b][:3], m, '')
    for w in (False, True):
        q = {n: v for n, v in jobs.items() if (n == 'white' or k.white) == w}
        if q: r = dict(zip(sorted(q.values(), key=lambda n: VIEWS[n][3]), render(list(q.values()), t / str(w), L, M, GAME / 'tex', k.scale, k.samples, white=w))); made |= {n: r[v] for n, v in q.items()}
    for n, f in made.items(): Image.open(f).convert('RGB').save(k.out / f'{n}.jpg', quality=90); print(k.out / f'{n}.jpg')
    if k.sheet: sheet([k.out / f'{n}.jpg' for n in jobs], k.sheet)
    shutil.rmtree(t)


if __name__ == '__main__': main()
