"""预览：打开 riverside.blend，按 materials.json 搭两段平涂材质，用 Cycles（只算一次硬阴影射线）渲染。

亮 = color×贴图，暗 = shade×贴图，再乘顶点色 R，全部在 Gamma 空间里算，和游戏一致。
公共道具和树是同尺寸的占位（这里做成简单形体，方便看构图），河面、对岸、街对面的楼也只是预览背景，都不导出。

用法：python preview.py [--views a,b] [--out 目录] [--scale 1] [--samples 12] [--sheet 联系表.jpg]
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
    rc = g.n('ShaderNodeRaycast'); g.link(g.vec('ADD', geo.outputs['Position'], g.vec('SCALE', geo.outputs['True Normal'], k=g.math('SUBTRACT', .02, g.math('MULTIPLY', back, .04)))), rc.inputs['Position']); dv = g.n('ShaderNodeCombineXYZ'); [setattr(dv.inputs[i], 'default_value', float(sun[i])) for i in range(3)]; g.link(dv.outputs[0], rc.inputs['Direction']); rc.inputs['Length'].default_value = 160      # 方向必须连线，不连就默认用法线
    lit = g.math('MULTIPLY', lit, g.math('SUBTRACT', 1., rc.outputs['Is Hit']))
    at = g.n('ShaderNodeAttribute', attribute_name='Raw'); sep = g.n('ShaderNodeSeparateXYZ'); g.link(at.outputs['Vector'], sep.inputs[0]); ao = sep.outputs[0]; rnd = sep.outputs[2]
    c1, c0 = tuple(col * lg), tuple(sh * dg)
    f = g.mix(lit, c0, c1)
    if mode == 'night':
        nlg = g.n('ShaderNodeAttribute', attribute_name='Lamp'); f = g.vec('ADD', f, g.vec('MULTIPLY', nlg.outputs['Vector'], tuple(col)))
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
            V, F = blob(w * .36, seed, .2); p.tri(V + A([0, 0, h * .80]), F, cols[0], 60)
            for i in range(34):
                a = i * 2.4; rr = w * .5 * math.sqrt((i + .8) / 34); z1 = h * (.80 + .10 * math.cos(rr / w * 3)); L = h * g.uniform(.45, .62); x, y = rr * math.cos(a), rr * math.sin(a)
                p.tube([(x * .8, y * .8, z1), (x * 1.02, y * 1.02, z1 - L * .3), (x * 1.08, y * 1.08, z1 - L * .7), (x * 1.04, y * 1.04, z1 - L)], [.12, .24, .20, .03], cols[i % len(cols)], 5)
        else:
            m = 11
            for i in range(m):
                t = i / (m - 1); a = i * 2.4; rr = w * .5 * (.60 if i else 0) * math.sqrt(t + .15); z = th + (h - th) * (.42 + .30 * g.random()) if i else th + (h - th) * .60; V, F = blob(w * (.27 if i else .34) * g.uniform(.9, 1.12), seed * 31 + i); p.tri(V + A([rr * math.cos(a), rr * math.sin(a), min(z, h - w * .25)]), F, cols[i % len(cols)], 60)
            for s in (-1, 1): p.tube([(0, 0, th * .7), (s * w * .13, .1, th * 1.05), (s * w * .22, .2, th * 1.35)], [.1, .07, .04], trunk, 6)
        D[n] = p
    crown('sakura_a', 6.4, 6.2, ['paint.pink', 'paint.pink!', 'paint.lpink'], 'paint.bark', 1); crown('sakura_b', 7.2, 6.8, ['paint.pink', 'paint.pink!', 'paint.pink'], 'paint.bark', 2); crown('sakura_c', 6.8, 6.4, ['paint.pink!', 'paint.pink', 'paint.lpink'], 'paint.bark', 3)
    crown('sakura_young', 4, 2.9, ['paint.pink', 'paint.pink!'], 'paint.bark', 4); crown('tree_green_a', 7, 6, ['paint.leafg', 'paint.moss', 'paint.leafg'], 'paint.brown', 5); crown('tree_green_b', 7, 5.6, ['paint.leafg', 'paint.leafg', 'paint.dkgreen'], 'paint.brown', 6); crown('willow', 7.2, 6.4, ['paint.moss', 'paint.leafg', 'paint.moss!'], 'paint.brown', 7, 'willow')
    b = Part(); [b.box((0, -.2 + i * .16, .42), (1.6, .13, .04), 'wood.honey', .008) for i in range(4)]; [b.box((0, .27 + i * .02, .55 + i * .13), (1.6, .03, .10), 'wood.honey', .008) for i in range(2)]; [b.box((s * .62, .0, 0), (.06, .5, .42), 'paint.char', .01) for s in (-1, 1)]; [b.box((s * .62, .27, .4), (.05, .04, .4), 'paint.char', .01) for s in (-1, 1)]; D['bench_wood'] = b
    D['bench_stone'] = Part().box((0, 0, .33), (1.8, .5, .12), 'stone.slab', .02).box((-.6, 0, 0), (.3, .4, .33), 'stone.plain', .02).box((.6, 0, 0), (.3, .4, .33), 'stone.plain', .02)
    l = Part().cyl((0, 0, 0), .13, .3, 'paint.navy', 10).tube([(0, 0, .3), (0, 0, 3.2)], .045, 'paint.navy', 8).cyl((0, 0, 3.2), .17, .06, 'paint.navy', 10).cyl((0, 0, 3.26), .13, .34, 'lamp.lwarm', 8, r2=.17).cyl((0, 0, 3.6), .24, .12, 'paint.navy', 8, r2=.05).ball((0, 0, 3.75), .05, 'paint.navy', 6, 4); D['lamp_retro'] = l
    D['bins'] = Part().box((-.3, 0, 0), (.55, .5, 1.0), 'paint.sky', .04).box((.3, 0, 0), (.55, .5, 1.0), 'paint.mint', .04); D['vending_a'] = Part().box((0, 0, 0), (1.15, .75, 1.83), 'paint.white', .03).box((0, -.36, .8), (1.0, .04, .85), 'paint.aqua', .01); D['vending_b'] = Part().box((0, 0, 0), (1.15, .75, 1.83), 'paint.pink', .03).box((0, -.36, .8), (1.0, .04, .85), 'paint.aqua', .01)
    D['notice_board'] = Part().box((-.8, 0, 0), (.08, .08, 2.), 'wood.dark', .01).box((.8, 0, 0), (.08, .08, 2.), 'wood.dark', .01).box((0, 0, .8), (1.7, .1, 1.05), 'wood.honey', .02); D['bike_rack'] = Part().tube([(-1.2, 0, 0), (-1.2, 0, .8), (1.2, 0, .8), (1.2, 0, 0)], .03, 'paint.lgray', 6)
    D['a_board'] = Part().box((0, 0, 0), (.6, .3, .9), 'wood.honey', .02); D['cone'] = Part().cyl((0, 0, 0), .2, .03, 'paint.coral', 8).cyl((0, 0, .03), .13, .67, 'paint.coral', 10, r2=.03); D['bollard'] = Part().cyl((0, 0, 0), .09, .8, 'paint.navy', 10)
    D['planter'] = Part().box((0, 0, 0), (1.2, .45, .4), 'wood.dark', .02).add(Part().ball((-.3, 0, .42), .25, 'paint.leafg', 8, 4, (1, .8, .8))).add(Part().ball((.25, 0, .42), .27, 'paint.rose', 8, 4, (1, .8, .7))); D['crates'] = Part().box((0, 0, 0), (.9, .6, .45), 'wood.honey', .02).box((.1, 0, .45), (.6, .5, .45), 'wood.honey', .02)
    D['cafe_set'] = Part().cyl((0, 0, 0), .03, .7, 'paint.white', 8).cyl((0, 0, .7), .38, .03, 'wood.honey', 16)
    for a in (0, 2.1, 4.2): D['cafe_set'].cyl((.62 * math.cos(a), .62 * math.sin(a), .42), .2, .04, 'paint.sky', 12).cyl((.62 * math.cos(a), .62 * math.sin(a), 0), .03, .42, 'paint.white', 6)
    D['parasol_set'] = Part().add(D['cafe_set']).cyl((0, 0, .7), .03, 1.6, 'paint.white', 8).cyl((0, 0, 2.05), 1.1, .35, 'paint.pink', 8, r2=.05)
    V, F = blob(.5, 9, .2, 2, .82); D['bush_round'] = Part().tri(V + A([0, 0, .38]), F, 'paint.leafg', 60); h = Part(); [h.tri(blob(.42, 20 + i, .2, 2, 1.)[0] * A([1, .85, 1.05]) + A([-.72 + i * .48, 0, .45]), F, 'paint.leafg', 60) for i in range(4)]; D['hedge'] = h
    for n, cs in (('flowers_a', ('paint.rose', 'paint.white', 'paint.yellow')), ('flowers_b', ('paint.lilac', 'paint.white', 'paint.sky'))):
        p = Part(); g = np.random.default_rng(3); V, F = blob(.5, 8, .2, 2, .35); p.tri(V + A([0, 0, .08]), F, 'paint.leafg', 60)
        for i in range(26): a, r = g.uniform(0, TAU), .45 * math.sqrt(g.random()); p.ball((r * math.cos(a), r * math.sin(a), .25 - .2 * r), .055, cs[i % 3], 6, 3)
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
    d = bake.flat(part); d['R'] = np.where(d['R'] < 0, 1., d['R']); return bake.mesh(name, d, np.ones(len(d['P']), bool), coll)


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
        if n not in px: px[n] = instance('PX_' + n, D[n], coll); px[n].hide_render = True
        q = bpy.data.objects.new('px', px[n].data); q.location = (it['pos'][0], it['pos'][2], it['pos'][1]); q.rotation_euler = (0, 0, PI - rad(it['yaw'])); q.scale = (it['scale'],) * 3; coll.objects.link(q)
    ppl = ['person_a', 'person_b', 'person_c', 'person_d']
    for i, it in enumerate(layout['stands']):
        if it['pose'] in ('sit',) or i % 2: continue
        n = ppl[i % 4 if it['who'] != 'student' else i // 2 % 2]
        if n not in px: px[n] = instance('PX_' + n, D[n], coll); px[n].hide_render = True
        q = bpy.data.objects.new('px', px[n].data); q.location = (it['pos'][0], it['pos'][2], it['pos'][1]); q.rotation_euler = (0, 0, PI - rad(it['yaw'])); coll.objects.link(q)
    for it in layout['spots']:
        if it['kind'] == 'wifi': px['w'] = instance('PX_wifi', D['wifi_beacon'], coll); px['w'].location = (it['pos'][0], it['pos'][2], it['pos'][1])


def raw_attr(lamps):
    """给每个网格写原始数值的顶点色（着色器直接用），夜里再加灯光落点。"""
    done = set()
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.data.name in done or not o.data.color_attributes: continue
        me = o.data; done.add(me.name); n = len(me.loops)
        if 'Raw' not in me.attributes:
            c = np.zeros(n * 4, np.float32); me.color_attributes['Col'].data.foreach_get('color_srgb', c); a = me.attributes.new('Raw', 'FLOAT_VECTOR', 'CORNER'); a.data.foreach_set('vector', c.reshape(-1, 4)[:, :3].ravel())
        if lamps is None: continue
        v = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); M = np.array(o.matrix_world); v = v @ M[:3, :3].T + M[:3, 3]
        li = np.zeros(n, np.int32); me.loops.foreach_get('vertex_index', li); N = np.zeros(n * 3, np.float32); me.corner_normals.foreach_get('vector', N); N = N.reshape(-1, 3) @ M[:3, :3].T; p = v[li]; L = np.zeros((n, 3), np.float32)
        if o.name == 'px' or o.name.startswith('PX_'): L += .10
        for q, col, r in lamps:
            d = A(q) - p; k = np.linalg.norm(d, axis=1); m = k < r
            if not m.any(): continue
            w = np.clip(1 - k[m] / r, 0, 1) ** 1.3 * np.where(np.einsum('ij,ij->i', d[m], N[m]) / np.maximum(k[m], 1e-3) > -.05, 1, .25); L[m] += w[:, None] * A(col, np.float32) * .85
        a = me.attributes.get('Lamp') or me.attributes.new('Lamp', 'FLOAT_VECTOR', 'CORNER'); a.data.foreach_set('vector', np.minimum(L, 1.1).astype(np.float32).ravel())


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
            raw_attr(lamps if mode == 'night' else None)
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
