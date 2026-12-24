# -*- coding: utf-8 -*-
"""预览渲染：EEVEE 两段平涂，按 materials.json 的数值在 Gamma 空间里算，和游戏一致。

    亮 = color×贴图，暗 = shade×贴图，再乘顶点色 R；背面剔除打开，露馅会直接看见。

    python preview.py                                                 全部终稿预览，写进 preview/（先跑 build.py）
    python preview.py --group street --scale .5                       只渲一组，缩小看构图
    python preview.py --tmp <目录> --only car_kei --views f,r --sheet a.jpg   迭代时看一张联系表
"""
import argparse
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bpy
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image, ImageFilter

import atlas

SUN = Vector((-.52, -.60, .78)).normalized()
NIGHT = (.30, .35, .60)
_img = {}


def rgbf(h):
    return [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]


def image(path):
    if path not in _img:
        if path is None:
            im = bpy.data.images.new('pv_white', 4, 4)
            im.generated_color = (1, 1, 1, 1)
        else:
            im = bpy.data.images.load(str(path))
        im.colorspace_settings.name = 'Non-Color'
        _img[path] = im
    return _img[path]


class G:
    """节点图小工具。"""

    def __init__(self, mat):
        mat.use_nodes = True
        self.t = mat.node_tree
        self.t.nodes.clear()

    def n(self, kind, **kw):
        x = self.t.nodes.new(kind)
        for k, v in kw.items():
            setattr(x, k, v)
        return x

    def l(self, a, b):
        self.t.links.new(a, b)

    def math(self, op, a, b=None, c=None):
        x = self.n('ShaderNodeMath', operation=op)
        for i, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                x.inputs[i].default_value = v
            else:
                self.l(v, x.inputs[i])
        return x.outputs[0]

    def vec(self, op, a, b=None, scale=None):
        x = self.n('ShaderNodeVectorMath', operation=op)
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (tuple, list, Vector)):
                x.inputs[i].default_value = tuple(v)
            else:
                self.l(v, x.inputs[i])
        if scale is not None:
            if isinstance(scale, (int, float)):
                x.inputs['Scale'].default_value = scale
            else:
                self.l(scale, x.inputs['Scale'])
        return x.outputs['Value' if op == 'DOT_PRODUCT' else 'Vector']


def toon(name, spec, tex, night=False, clay=False, color=None, shade=None):
    """一种材质的两段平涂。所有不透明材质的节点图结构相同，只编译一次着色器。"""
    m = bpy.data.materials.new(name)
    g = G(m)
    kind = spec['kind']
    col, shd = rgbf(color or spec['color']), rgbf(shade or spec['shade'])
    if clay and kind != 'glass':
        col, shd, tex = (.93, .93, .95), (.62, .63, .74), None
    im = g.n('ShaderNodeTexImage', image=image(tex))
    geo = g.n('ShaderNodeNewGeometry')
    ndl = g.vec('DOT_PRODUCT', geo.outputs['Normal'], SUN)
    ndl.node.name = 'sun'
    dif = g.n('ShaderNodeBsdfDiffuse')
    dif.inputs['Color'].default_value = (1, 1, 1, 1)
    s2r = g.n('ShaderNodeShaderToRGB')
    g.l(dif.outputs[0], s2r.inputs[0])
    sep = g.n('ShaderNodeSeparateColor')
    g.l(s2r.outputs[0], sep.inputs[0])
    vc = g.n('ShaderNodeVertexColor', layer_name='Col')
    sv = g.n('ShaderNodeSeparateColor')
    g.l(vc.outputs[0], sv.inputs[0])
    ao = g.math('POWER', sv.outputs[0], 1 / 2.2)
    if clay:
        ao = g.math('MAXIMUM', ao, .35)
    glow = float(spec.get('night', 0))
    if not night:
        vis = g.math('DIVIDE', sep.outputs[0], g.math('MAXIMUM', ndl, .03))
        lit = g.math('MULTIPLY', g.math('SMOOTH_MIN', g.math('MULTIPLY', g.math('SUBTRACT', ndl, .07), 28.), 1., .1),
                     g.math('GREATER_THAN', vis, .5))
        lit = g.math('MINIMUM', g.math('MAXIMUM', lit, 0.), 1.)
        mix = g.n('ShaderNodeMix', data_type='RGBA')
        g.l(lit, mix.inputs['Factor'])
        mix.inputs[6].default_value = (*shd, 1)
        mix.inputs[7].default_value = (*col, 1)
        out = g.vec('MULTIPLY', mix.outputs[2], im.outputs['Color'])
        out = g.vec('SCALE', out, scale=ao)
    else:
        base = g.vec('MULTIPLY', im.outputs['Color'], tuple(col))
        loc = g.vec('MINIMUM', g.vec('SCALE', s2r.outputs[0], scale=1.), (1.1, 1.1, 1.1))
        gm = g.n('ShaderNodeGamma')
        g.l(loc, gm.inputs[0])
        gm.inputs[1].default_value = 1 / 2.2
        amb = [n * (.55 + .45 * s / max(c, .05)) for n, s, c in zip(NIGHT, shd, col)]
        k = g.vec('ADD', tuple(amb), g.vec('SCALE', gm.outputs[0], scale=.85))
        dark = g.vec('SCALE', g.vec('MULTIPLY', base, k), scale=ao)
        f = min(1., glow) if kind in ('lamp', 'sign', 'window') else glow
        out = g.vec('ADD', g.vec('SCALE', dark, scale=1 - f), g.vec('SCALE', base, scale=f * (1 + .25 * max(0, glow - 1))))
    gam = g.n('ShaderNodeGamma')
    gam.inputs[1].default_value = 2.2
    g.l(out, gam.inputs[0])
    em = g.n('ShaderNodeEmission')
    g.l(gam.outputs[0], em.inputs[0])
    o = g.n('ShaderNodeOutputMaterial')
    if kind == 'glass':
        tr = g.n('ShaderNodeBsdfTransparent')
        mx = g.n('ShaderNodeMixShader')
        # 贴图亮处（反光带）稍微更不透明
        si = g.n('ShaderNodeSeparateColor')
        g.l(im.outputs['Color'], si.inputs[0])
        a = float(spec.get('alpha', .4))
        g.l(g.math('ADD', g.math('MULTIPLY', g.math('SUBTRACT', si.outputs[0], .8), .9), a), mx.inputs[0])
        g.l(tr.outputs[0], mx.inputs[1])
        g.l(em.outputs[0], mx.inputs[2])
        g.l(mx.outputs[0], o.inputs[0])
        m.surface_render_method = 'BLENDED'
    else:
        g.l(em.outputs[0], o.inputs[0])
    m.use_backface_culling = True
    m.use_backface_culling_shadow = False
    return m


def flat(name, color, shade=None, **kw):
    """布景用的纯色两段平涂。"""
    return toon(name, dict(kind=kw.pop('kind', 'opaque'), color=color, shade=shade or '#%02x%02x%02x' % tuple(
        int(255 * a * b) for a, b in zip(rgbf(color), (.68, .68, .86))), night=kw.pop('glow', 0)), None, **kw)


class Stage:
    def __init__(self, texdir, w=960, h=540, samples=8, night=False, clay=False):
        self.sc = bpy.context.scene
        s = self.sc
        s.render.engine = 'BLENDER_EEVEE'
        s.render.resolution_x, s.render.resolution_y = w, h
        s.eevee.taa_render_samples = samples
        s.render.film_transparent = True
        s.view_settings.view_transform = 'Standard'
        s.render.image_settings.file_format = 'PNG'
        s.render.image_settings.color_mode = 'RGBA'
        s.render.dither_intensity = 0
        wd = bpy.data.worlds.new('pv')
        wd.use_nodes = True
        wd.node_tree.nodes['Background'].inputs[1].default_value = 0
        s.world = wd
        cam = bpy.data.cameras.new('pv')
        self.cam = bpy.data.objects.new('pv', cam)
        s.collection.objects.link(self.cam)
        s.camera = self.cam
        self.night, self.clay, self.tex = night, clay, Path(texdir)
        if not night:
            l = bpy.data.lights.new('sun', 'SUN')
            l.energy = math.pi
            l.angle = .01
            o = bpy.data.objects.new('sun', l)
            o.rotation_euler = SUN.to_track_quat('Z', 'Y').to_euler()
            s.collection.objects.link(o)
        self.mats = {}

    def light(self, az, el=48):
        """太阳方向：az 是从车头方向往车左侧转的角度。"""
        a, e = math.radians(az), math.radians(el)
        v = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
        for m in bpy.data.materials:
            if m.name.startswith('PV_') and m.node_tree and 'sun' in m.node_tree.nodes:
                m.node_tree.nodes['sun'].inputs[1].default_value = v
        if 'sun' in bpy.data.objects:
            bpy.data.objects['sun'].rotation_euler = v.to_track_quat('Z', 'Y').to_euler()

    def material(self, name, color=None):
        k = (name, color)
        if k not in self.mats:
            sp = atlas.MATS[name]
            t = sp.get('tex')
            shade = shade_of(color) if color else None
            self.mats[k] = toon('PV_' + name + (color or ''), sp, self.tex / t if t else None, self.night, self.clay, color, shade)
        return self.mats[k]

    def bring(self, blend, key, at=(0, 0, 0), yaw=0, paint=None, far=False, movers=(), slide=0., steer=0.):
        """从 .blend 里搬一辆车进场，换成预览材质。yaw 是逆时针角度；slide 是车门开度，steer 是前轮转角。"""
        with bpy.data.libraries.load(str(blend), link=False) as (src, dst):
            dst.collections = [key]
        col = dst.collections[0]
        M = Matrix.Translation(at) @ Matrix.Rotation(math.radians(yaw), 4, 'Z')
        objs = []
        for o in list(col.objects):
            isfar = o.name.split('.')[1:2] == ['Far'] if o.type == 'MESH' else o.name.startswith(key + '_far')
            if o.type != 'MESH' or isfar != far:
                bpy.data.objects.remove(o) if o.type != 'MESH' else None
                continue
            objs.append(o)
        for o in objs:
            loc, n = o.location.copy(), o.name.split('.')[1]
            for v in movers:
                if v['object'] == n:
                    loc += Vector((-v['axis'][0], -v['axis'][2], v['axis'][1])) * v['amount'] * slide
            o.parent = None
            o.matrix_world = M @ Matrix.Translation(loc) @ Matrix.Rotation(math.radians(steer if n in ('A_wheel_fl', 'A_wheel_fr', 'A_wheel_f') else 0), 4, 'Z')
            self.sc.collection.objects.link(o)
            o.hide_render = False
            o.hide_set(False)
            me = o.data
            for i, m in enumerate(me.materials):
                n = m.name.split('.')[0]
                me.materials[i] = self.material(n, paint if n == 'M_paint' else None)
            if '.Glass' in o.name:
                o.visible_shadow = False
        return objs

    def ground(self, size=400, color='#DDE1EC', shade='#A9ADCB'):
        me = bpy.data.meshes.new('ground')
        s = size
        me.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)])
        self.raw(me, flat('PV_ground', color, shade, night=self.night))

    def raw(self, me, mat):
        """给布景网格补上 UV、顶点色后进场。"""
        if not me.uv_layers:
            me.uv_layers.new(name='UVMap')
        if 'Col' not in me.color_attributes:
            c = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
            c.data.foreach_set('color_srgb', np.ones(len(c.data) * 4, np.float32))
        me.materials.clear()
        me.materials.append(mat)
        o = bpy.data.objects.new(me.name, me)
        self.sc.collection.objects.link(o)
        return o

    def look(self, eye, at, lens=50):
        self.cam.location = eye
        self.cam.rotation_euler = (Vector(at) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
        self.cam.data.lens = lens
        self.cam.data.clip_start, self.cam.data.clip_end = .05, 1500

    def shoot(self, path):
        self.sc.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        im = Image.open(path).convert('RGBA')
        bg = sky(im.size, self.night)
        bg.alpha_composite(im)
        r = bg.convert('RGB')
        if self.night:
            r = bloom(r)
        return r


def shade_of(c):
    """按底色推一个偏冷偏紫的背光色。"""
    r, g, b = rgbf(c)
    y = .3 * r + .59 * g + .11 * b
    out = []
    for v, k, t in zip((r, g, b), (.735, .715, .84), (.012, .0, .035)):
        out.append(min(1, max(0, (v * .94 + y * .06) * k + t)))
    return '#%02X%02X%02X' % tuple(int(round(v * 255)) for v in out)


def sky(size, night):
    w, h = size
    y = np.linspace(0, 1, h)[:, None, None]
    a, b = (np.array([20., 26, 62]), np.array([74., 80, 140])) if night else (np.array([140., 198, 246]), np.array([240., 248, 255]))
    g = np.repeat(a + (b - a) * np.clip(y / .55, 0, 1) ** .8, w, 1).astype(np.uint8)
    return Image.fromarray(g).convert('RGBA')


def bloom(im):
    a = np.asarray(im).astype(float) / 255
    k = np.clip((a.max(-1, keepdims=True) - .82) / .18, 0, 1) * a
    src = Image.fromarray((k * 255).astype(np.uint8))
    out = a.copy()
    for r, g in ((im.width / 220, .45), (im.width / 60, .35)):
        b = np.asarray(src.filter(ImageFilter.GaussianBlur(r))).astype(float) / 255
        out = 1 - (1 - out) * (1 - b * g)
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8))


VIEWS = {
    'f': (-38, 1.55, 50, 0), 'r': (142, 1.55, 50, 0), 'fl': (38, 1.55, 50, 0), 'rl': (-142, 1.55, 50, 0),
    's': (90, 1.2, 60, 0), 'sr': (-90, 1.2, 60, 0), 'n': (0, 1.2, 60, 0), 'b': (180, 1.2, 60, 0), 'top': (-30, 6.0, 50, 0),
}


def frame(st, view, lo, hi, fill=.80):
    """按包围盒摆机位：方位角 0 是正前方，正值转向车的左侧。"""
    a, z, lens, _ = VIEWS[view]
    c = (Vector(lo) + Vector(hi)) / 2
    d = Vector((math.sin(math.radians(a)), -math.cos(math.radians(a)), 0))
    r = Vector((d.y, -d.x, 0))
    pts = [Vector((x, y, zz)) - c for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for zz in (lo[2], hi[2])]
    half = st.sc.render.resolution_x / st.sc.render.resolution_y
    tx = 18 / lens * fill
    ty = tx / half
    D = 0
    for p in pts:
        D = max(D, abs(p @ r) / tx + p @ d, abs(p.z) / ty + p @ d)
    st.look(Vector((c.x, c.y, 0)) + d * D + Vector((0, 0, z)), (c.x, c.y, c.z), lens)


def sheet(ims, cols, path, q=88):
    w, h = ims[0].size
    rows = math.ceil(len(ims) / cols)
    s = Image.new('RGB', (w * cols, h * rows), (255, 255, 255))
    for i, im in enumerate(ims):
        s.paste(im, ((i % cols) * w, (i // cols) * h))
    s.save(path, quality=q)


def iterate(a):
    """迭代用：几辆车 × 几个角度拼一张。"""
    tmp = Path(a.tmp)
    ims = []
    w, h = map(int, a.size.split('x'))
    for key in a.only.split(','):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        _img.clear()
        st = Stage(a.tex, w, h, a.samples, a.night, a.clay)
        st.ground()
        info = json.loads((tmp / f'{key}.json').read_text())
        p = a.paint or (info['meta'].get('paints') or [None])[0]
        st.bring(tmp / f'{key}.blend', key, paint=p, far=a.far)
        for v in a.views.split(','):
            if ':' in v:
                # 特写：角度:高:距离:目标x/y/z:焦距
                az, z, dist, at, lens = v.split(':')
                at = Vector([float(q) for q in at.split('/')])
                d = Vector((math.sin(math.radians(float(az))), -math.cos(math.radians(float(az))), 0))
                e = at + d * float(dist)
                e.z = float(z)
                st.look(e, at, float(lens))
                st.light(float(az) - 42)
            else:
                frame(st, v, info['min'], info['max'], 1.06)
                st.light(VIEWS[v][0] - 42)
            ims.append(st.shoot(Path(a.shots or tmp) / 'shot.png'))
    sheet(ims, a.cols, a.sheet)


# ------------------------------------------------------------------ 终稿预览

GAME = HERE.parents[2] / 'game/Assets/SystemPrompt/Resources/World/vehicles'
SMALL = ('car_kei', 'car_sedan', 'car_taxi', 'car_police', 'car_van', 'car_ice', 'truck_small', 'scooter')


def bay(i):
    """斜列停车位：第 i 个车位的中心和朝向。"""
    return (-14.6 + (i + .5) * 3.05 + 2.65 * math.tan(math.radians(28)) + .055, 6.65, 0), -28


PARKED = [('scooter', (-13.95, 5.2, 0), -30, '#F2948A'), ('car_kei', *bay(0), '#F6D06C'), ('car_police', *bay(1), '#F9FAFE'), ('car_sedan', *bay(2), '#8FB4E6'),
          ('car_taxi', *bay(3), '#FFD15C'), ('car_van', *bay(4), '#A9D8D3'), ('car_ice', *bay(5), '#F7B9CC'), ('truck_small', *bay(6), '#5F9FE0')]
BUS = ('bus_city', (13.4, 2.2, 0), -90, '#9CC8EE')
# 名字: 机位、看向、焦距、尺寸、太阳(方位,高度)、临时加的车、藏掉的停着的车
STREET = {
    'day_1_group': dict(eye=(-9.5, -13.4, 2.0), at=(-2.75, 5.6, 2.05), lens=24, size=(1920, 720), sun=(16, 50), cast=[BUS]),
    'day_2_bus': dict(stop=True, eye=(15.3, -6.9, 1.72), at=(7.6, -2.5, 1.62), lens=27, sun=(48, 48), hide=('truck_small',),
                      cast=[('bus_city', (6.4, -2.62, 0), 90, '#9CC8EE', dict(slide=1, steer=-7)), ('car_sedan', (-6.5, -2.2, 0), 90, '#F0A9BC')]),
    'day_3_ice': dict(eye=(1.0, -8.9, 1.62), at=(-3.3, -2.9, 1.62), lens=31, sun=(34, 50), hide=('car_ice',), cast=[('car_ice', (-3.2, -2.85, 0), 90, '#F7B9CC', dict(steer=6))]),
    'day_4_taxi': dict(eye=(-20.6, -2.5, 1.6), at=(-13.4, 1.7, .95), lens=32, sun=(-38, 46), hide=('car_taxi', 'car_sedan'),
                       cast=[('car_taxi', (-14.7, 2.0, 0), -90, '#FFD15C', dict(steer=9)), ('car_kei', (-8.3, 2.0, 0), -90, '#8FD8C0'), ('car_sedan', (-.8, 2.0, 0), -90, '#F3F5FA')]),
    'day_5_truck': dict(eye=(6.7, -6.6, 1.62), at=(12.1, 1.6, 1.25), lens=28, sun=(-30, 48), hide=('truck_small', 'scooter'),
                        cast=[('truck_small', (14.2, 2.2, 0), -90, '#5F9FE0', dict(steer=8)), ('scooter', (9.7, -2.95, 0), 62, '#8CC4EC', dict(steer=14))]),
    'day_6_rear': dict(eye=(-16.2, -6.5, 1.62), at=(-8.4, -1.2, .95), lens=31, sun=(-34, 48), hide=('car_sedan', 'car_van'),
                       cast=[('car_sedan', (-10.0, -2.15, 0), 90, '#F0A9BC'), ('car_van', (-2.6, -2.15, 0), 90, '#F7C978'), ('car_taxi', (.6, 2.1, 0), -90, '#8CD3B4')]),
    'top_street': dict(eye=(-.3, -10.8, 20.5), at=(-.3, 2.9, 0), lens=29, size=(1600, 900), sun=(-30, 52), cast=[
        ('bus_city', (8.4, 2.05, 0), -90, '#9CC8EE'), ('car_sedan', (-9.0, -2.1, 0), 90, '#F0A9BC'), ('car_van', (-1.6, -2.1, 0), 90, '#F7C978'), ('car_taxi', (6.2, -2.1, 0), 90, '#8CD3B4')]),
}
TRAIN = [('train_head', (0, 0, 0), 0, '#9CC8EE'), ('train_car', (0, 20, 0), 0, '#9CC8EE'), ('train_car', (0, 40, 0), 180, '#9CC8EE'), ('train_head', (0, 60, 0), 180, '#9CC8EE')]
PLATFORM = {
    'day_7_train': dict(eye=(3.55, -18.2, 2.72), at=(.75, -8.0, 2.15), lens=31, sun=(38, 46)),
    'day_8_doors': dict(eye=(4.05, -8.6, 2.68), at=(1.0, -4.7, 2.12), lens=25, sun=(55, 42), slide=1),
}

LINEUP = {'lineup': dict(eye=(-4.4, -15.6, 4.3), at=(1.25, 2.2, 1.55), lens=26, size=(1920, 660), sun=(4, 48), cast=[
    ('scooter', (-8.25, -.7, 0), -24, '#F2948A'), ('car_kei', (-6.4, 0, 0), -24, '#F6D06C'), ('car_police', (-3.6, 0, 0), -24, '#F9FAFE'), ('car_sedan', (-.7, 0, 0), -24, '#8FB4E6'),
    ('car_taxi', (2.3, 0, 0), -24, '#FFD15C'), ('car_van', (5.3, 0, 0), -24, '#A9D8D3'), ('car_ice', (8.4, 0, 0), -24, '#F7B9CC'), ('truck_small', (11.9, .3, 0), -24, '#5F9FE0'),
    ('bus_city', (2.2, 8.4, 0), -78, '#9CC8EE'), ('train_head', (5.0, 15.2, 0), -82, '#9CC8EE'), ('train_car', (24.81, 17.98, 0), -82, '#9CC8EE')])}


def place(st, q, cat, src, key, at, yaw, paint, kw=None):
    """搬一辆车进布景；夜里把 catalog.json 里登记的灯也点上。"""
    objs = st.bring(src, key, at, yaw, paint, movers=cat[key]['movers'], **(kw or {}))
    if st.night:
        M = Matrix.Translation(at) @ Matrix.Rotation(math.radians(yaw), 4, 'Z')
        power = dict(head=60, tail=5, indoor=20, sign=2.5, shop=22, beacon=16)
        for l in cat[key]['lamps']:
            x, y, z = l['pos']
            d = dict(head=(0, -1, -.13), tail=(0, 1, 0)).get(l['kind'], (0, 0, 0))
            p = M @ (Vector((-x, -z, y)) + Vector(d) * .12)
            q.lamp(p, power[l['kind']] * l['range'], l['color'], 'SPOT' if l['kind'] == 'head' else 'POINT', aim=M.to_3x3() @ Vector(d), cone=64)
    return objs


def scene(a, shots, night=False, clay=False):
    """一套布景连拍几张。"""
    shots = {k: v for k, v in shots.items() if not a.pick or v in a.pick.split(',')}
    if not shots:
        return
    import tempfile

    import stage
    cat = json.loads((GAME / 'catalog.json').read_text())
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _img.clear()
    st = Stage(GAME / 'tex', 1280, 720, a.samples, night, clay)
    book = next(b for b in (STREET, PLATFORM, LINEUP) if next(iter(shots)) in b)
    tmp = Path(tempfile.mkdtemp())
    q = st.ground() if book is LINEUP else (stage.street if book is STREET else stage.platform)(st, tmp)
    base = {}
    if book is STREET:
        for v in PARKED:
            base[v[0]] = place(st, q, cat, a.blend, *v)
    for name, s in shots.items():
        shown = book[name]
        extra = [o for v in (TRAIN if book is PLATFORM else shown.get('cast', ())) for o in place(st, q, cat, a.blend, *v[:4], dict(slide=shown.get('slide', 0)) if book is PLATFORM else v[4] if len(v) > 4 else None)]
        for k, objs in base.items():
            for o in objs:
                o.hide_render = k in shown.get('hide', ())
        for o in getattr(q, 'extra', ()):
            o.hide_render = not shown.get('stop')
        w, h = shown.get('size', (1280, 720))
        st.sc.render.resolution_x, st.sc.render.resolution_y = round(w * a.scale), round(h * a.scale)
        st.look(shown['eye'], shown['at'], shown['lens'])
        st.light(*shown['sun'])
        st.shoot(tmp / 'shot.png').save(Path(a.out) / f'{s}.jpg', quality=90)
        print('SHOT', s, flush=True)
        for o in extra:
            bpy.data.objects.remove(o)


def singles(a, keys):
    """每款车前 45 度、后 45 度。"""
    import tempfile
    cat = json.loads((GAME / 'catalog.json').read_text())
    tmp = Path(tempfile.mkdtemp())
    for k in keys:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        _img.clear()
        st = Stage(GAME / 'tex', round(1280 * a.scale), round(720 * a.scale), a.samples)
        st.ground()
        b = cat[k]['bounds']
        lo, hi = (-b['max'][0], -b['max'][2], b['min'][1]), (-b['min'][0], -b['min'][2], b['max'][1])
        st.bring(a.blend, k, paint=cat[k]['paints'][0], movers=(), steer=-10 if k in SMALL or k == 'bus_city' else 0)
        for v, n in (('f', 'front'), ('r', 'rear')):
            frame(st, v, lo, hi, .90)
            st.light(VIEWS[v][0] - 42)
            st.shoot(tmp / 'shot.png').save(Path(a.out) / f'{k}_{n}.jpg', quality=90)
        print('SHOT', k, flush=True)


GROUPS = {
    'singles_a': lambda a: singles(a, SMALL[:4]),
    'singles_b': lambda a: singles(a, SMALL[4:]),
    'singles_c': lambda a: singles(a, ('bus_city', 'train_head', 'train_car')),
    'street': lambda a: scene(a, {k: k for k in STREET}),
    'platform': lambda a: scene(a, {k: k for k in PLATFORM}),
    'night_street': lambda a: scene(a, {'day_1_group': 'night_1_group'}, night=True),
    'night_platform': lambda a: scene(a, {'day_7_train': 'night_2_train'}, night=True),
    'lineup': lambda a: scene(a, {'lineup': 'lineup'}),
    'clay': lambda a: scene(a, {'lineup': 'clay'}, clay=True),
}


def final(a):
    """全部终稿预览，分几个进程渲。"""
    import subprocess
    import time
    Path(a.out).mkdir(parents=True, exist_ok=True)
    if a.group:
        for g in a.group.split(','):
            GROUPS[g](a)
        return
    todo, live = list(GROUPS), {}
    while todo or live:
        while todo and len(live) < a.jobs:
            g = todo.pop(0)
            live[g] = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), *sys.argv[1:], '--group', g])
        for g, p in list(live.items()):
            if p.poll() is not None:
                del live[g]
                assert p.returncode == 0, g
        time.sleep(.2)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--tmp', help='迭代用：build.py --tmp 的目录')
    ap.add_argument('--shots')
    ap.add_argument('--tex', default=str(GAME / 'tex'))
    ap.add_argument('--only', default='')
    ap.add_argument('--views', default='f,r')
    ap.add_argument('--sheet', default='sheet.jpg')
    ap.add_argument('--cols', type=int, default=2)
    ap.add_argument('--size', default='960x600')
    ap.add_argument('--samples', type=int, default=8)
    ap.add_argument('--night', action='store_true')
    ap.add_argument('--clay', action='store_true')
    ap.add_argument('--far', action='store_true')
    ap.add_argument('--paint')
    ap.add_argument('--blend', default=str(HERE / 'vehicles.blend'))
    ap.add_argument('--out', default=str(HERE / 'preview'))
    ap.add_argument('--group', help='只渲其中几组：' + '、'.join(GROUPS))
    ap.add_argument('--pick', help='布景里只渲这几张，如 day_2_bus,night_1_group')
    ap.add_argument('--scale', type=float, default=1.)
    ap.add_argument('--jobs', type=int, default=3)
    a = ap.parse_args()
    if a.tmp:
        iterate(a)
    else:
        final(a)
