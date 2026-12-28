# -*- coding: utf-8 -*-
"""预览用：两段平涂材质、公共道具和人的替身、远景替身。只进 .blend 的 Reference 集合，不导出。"""
import math
import os
import bpy
from kit import *
from world import G0

# 名字: (kind, color, shade, 贴图, night, 其它)
SPEC = dict(
    M_build=('opaque', '#FFFFFF', '#BFB7DE', 'build.png', 0, {}), M_prop=('opaque', '#FFFFFF', '#BAB1DD', 'prop.png', 0, {}),
    M_sign=('sign', '#FFFFFF', '#BDB4DC', 'sign.png', 1.1, {}), M_glass=('glass', '#C9E8F6', '#9FB6DC', None, 0, dict(alpha=.26)),
    M_window=('window', '#FFFFFF', '#A9B0DA', 'window.png', 1.5, {}), M_lamp=('lamp', '#FFF0C4', '#F3D9AE', None, 2.6, {}),
    M_cut=('cutout', '#FFFFFF', '#ABAED8', 'cut.png', 0, {}), M_water=('water', '#FFFFFF', '#9DB7E0', 'water.png', 0, {}),
    M_grass=('ground', '#FFFFFF', '#98B0CA', 'grass.png', 0, {}), M_pave=('ground', '#FFFFFF', '#B0A7D4', 'pave.png', 0, {}),
    M_track=('ground', '#FFFFFF', '#AA97C8', 'track.png', 0, {}), M_court=('ground', '#FFFFFF', '#AFA8D2', 'court.png', 0, {}))


def spec_json():
    out = {}
    for n, (k, c, s, t, g, e) in SPEC.items():
        d = dict(kind=k, color=c, shade=s)
        if t: d['tex'] = t
        d['night'] = g; d.update(e); out[n] = d
    return out


def hexf(c): return tuple(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))


def switches():
    """全局开关：夜晚、白模。"""
    g = bpy.data.node_groups.new('SW', 'ShaderNodeTree'); o = g.nodes.new('NodeGroupOutput')
    for n in ('night', 'clay'):
        g.interface.new_socket(n, in_out='OUTPUT', socket_type='NodeSocketFloat')
        v = g.nodes.new('ShaderNodeValue'); v.name = v.label = n; v.outputs[0].default_value = 0; g.links.new(v.outputs[0], o.inputs[n])
    return g


def toon(name, texdir, sw):
    kind, color, shade, tex, night, extra = SPEC[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, K = nt.nodes, nt.links
    def node(t, **k):
        x = N.new('ShaderNode' + t)
        for a, b in k.items(): setattr(x, a, b)
        return x
    def val(op, a, b=0., c=None):
        x = node('Math', operation=op)
        for i, q in enumerate((a, b) if c is None else (a, b, c)):
            if isinstance(q, (int, float)): x.inputs[i].default_value = q
            else: K.new(q, x.inputs[i])
        return x.outputs[0]
    def vec(op, a, b):
        x = node('VectorMath', operation=op)
        for i, q in enumerate((a, b)):
            if q is None: continue
            tgt = x.inputs['Scale'] if op == 'SCALE' and i == 1 else x.inputs[i]
            if isinstance(q, (int, float)): tgt.default_value = q
            elif isinstance(q, tuple): tgt.default_value = q
            else: K.new(q, tgt)
        return x.outputs['Value' if op in ('DOT_PRODUCT', 'LENGTH') else 'Vector']
    def mix(f, a, b):
        x = node('Mix', data_type='VECTOR'); K.new(f, x.inputs[0]) if not isinstance(f, (int, float)) else setattr(x.inputs[0], 'default_value', f)
        for i, q in ((4, a), (5, b)):
            if isinstance(q, tuple): x.inputs[i].default_value = q
            else: K.new(q, x.inputs[i])
        return x.outputs[1]
    s = node('Group'); s.node_tree = sw
    if tex:
        t = node('TexImage', interpolation='Linear')
        im = bpy.data.images.get(tex) or bpy.data.images.load(os.path.join(texdir, tex), check_existing=True); im.colorspace_settings.name = 'Non-Color'; t.image = im; T, Al = t.outputs[0], t.outputs[1]
    else:
        q = node('CombineXYZ'); [setattr(q.inputs[i], 'default_value', 1.) for i in range(3)]; T, Al = q.outputs[0], None
    at = node('VertexColor', layer_name='Col'); sp = node('SeparateColor'); K.new(at.outputs[0], sp.inputs[0])
    ao, rnd = val('POWER', sp.outputs[0], 1 / 2.2), val('POWER', sp.outputs[2], 1 / 2.2)
    d = node('BsdfDiffuse'); d.inputs[0].default_value = (1, 1, 1, 1); r = node('ShaderToRGB'); K.new(d.outputs[0], r.inputs[0]); L = r.outputs[0]
    x = node('SeparateColor'); K.new(L, x.inputs[0]); mx = val('MAXIMUM', x.outputs[0], x.outputs[2])
    f = node('MapRange', interpolation_type='SMOOTHSTEP'); K.new(mx, f.inputs[0]); f.inputs[1].default_value = .05; f.inputs[2].default_value = .11; fac = f.outputs[0]
    lit, dark = vec('MULTIPLY', T, hexf(color)), vec('MULTIPLY', T, hexf(shade))
    day = vec('SCALE', mix(fac, dark, lit), ao) if kind != 'lamp' else lit
    # 夜：冷色环境光 + 灯照亮的部分 + 自发光
    base = vec('SCALE', vec('MULTIPLY', lit, (.27, .31, .56)), ao)
    nig = vec('ADD', base, vec('MULTIPLY', lit, vec('MINIMUM', vec('SCALE', L, .9), (.95, .95, .95))))
    if kind == 'sign': nig = vec('ADD', vec('SCALE', T, .78), vec('SCALE', base, .3))
    if kind == 'lamp': nig = vec('SCALE', lit, 1.05)
    if kind == 'window':
        on = val('GREATER_THAN', rnd, .42); warm = vec('ADD', vec('MULTIPLY', T, (.62, .48, .3)), (.42, .32, .14)); nig = mix(on, vec('MULTIPLY', T, (.22, .27, .5)), warm)
    out = mix(s.outputs['night'], day, nig)
    cl = node('CombineXYZ'); v = val('MULTIPLY', val('ADD', val('MULTIPLY', fac, .3), .64), ao); [K.new(v, cl.inputs[i]) for i in range(3)]
    out = mix(s.outputs['clay'], out, cl.outputs[0])
    e = node('Emission'); K.new(out, e.inputs[0]); o = node('OutputMaterial'); last = e.outputs[0]
    if kind in ('cutout', 'glass'):
        tr = node('BsdfTransparent'); mxs = node('MixShader')
        if kind == 'cutout': K.new(val('GREATER_THAN', Al, .5), mxs.inputs[0]); m.surface_render_method = 'DITHERED'
        else: mxs.inputs[0].default_value = extra['alpha']; m.surface_render_method = 'BLENDED'
        K.new(tr.outputs[0], mxs.inputs[1]); K.new(last, mxs.inputs[2]); last = mxs.outputs[0]
    K.new(last, o.inputs[0]); m.use_backface_culling = kind != 'cutout'
    m.diffuse_color = (*hexf(color), extra.get('alpha', 1))
    return m


# ===================== 替身 =====================
def person(K, x, y, z, yaw, pose='stand', who='student', seed=0):
    r = random.Random(seed); girl = r.random() < .55
    hair = r.choice(['p:hairb', 'p:hairn', 'p:hairb', 'p:hairg', 'p:brown'])
    top = dict(student='p:navy', staff='p:offwhite', adult='p:grey3', elder='p:lav', child='p:yellow').get(who, 'p:navy')
    if who == 'student' and r.random() < .4: top = r.choice(['p:cloth', 'p:pink2', 'p:sky2'])
    h = dict(child=1.2, elder=1.58).get(who, r.uniform(1.6, 1.76)); k = h / 1.7
    with K.at(x, y, z, 180 - yaw + 0, k=k):                        # 正面 -y
        sit = pose == 'sit'; dz = -.46 if sit else 0
        for s in (-1, 1):
            if sit: K.tube([(s * .09, 0, .06), (s * .09, -.42, .06), (s * .09, -.42, -.42)], .062, 6, 'p:skin' if girl else 'p:navyd')
            else: K.cyl((s * .085, 0, .06), (s * .09, 0, .82), .055, .075, 7, 'p:skin' if girl else 'p:navyd', ''); K.cbox(s * .087, -.04, 0, .1, .24, .08, 'p:ink', .02, 'b')
        b = 0 if sit else .82
        if girl and who == 'student': K.lathe([(.25, b - .16), (.16, b + .14)], 10, 'p:navyd')
        K.lathe([(.15, b), (.145, b + .2), (.19, b + .45), (.12, b + .56), (.05, b + .58)], 10, top)
        for s in (-1, 1): K.tube([(s * .19, 0, b + .5), (s * .25, -.02, b + .28), (s * .22, -.1 if r.random() < .6 else -.22, b + .08 if r.random() < .8 else b + .3)], .042, 6, top)
        K.cyl((0, 0, b + .56), (0, 0, b + .64), .045, n=6, skin='p:skin', caps=''); K.ball(0, -.01, b + .76, .115, 'p:skin', 10, 7, 1.1); K.lathe([(.118, b + .72), (.137, b + .8), (.125, b + .9), (.06, b + .955), (0, b + .96)], 10, hair, 0, .02)
        if girl: K.lathe([(.07, b + .45), (.13, b + .62), (.13, b + .8), (.06, b + .9)], 8, hair, 0, .07)
        for s in (-1, 1): K.cbox(s * .045, -.118, b + .75, .022, .01, .035, 'p:ink')


def tree(K, x, y, z, id, scale=1., seed=0):
    r = random.Random(seed); h, w = dict(sakura_young=(4., 2.8), tree_green_a=(7., 5.6), tree_green_b=(7., 5.4), ginkgo=(7., 4.4)).get(id, (7., 6.6))
    leaf = dict(tree_green_a='p:leaf', tree_green_b='p:leaf2', ginkgo='p:lime').get(id, 'p:pink')
    with K.at(x, y, z, r.uniform(0, 360), k=scale):
        if id == 'pine':
            K.cyl((0, 0, 0), (0, 0, 7.), .2, .05, 7, 'p:woodd'); [K.cyl((0, 0, 2. + i * 1.4), (0, 0, 4. + i * 1.4), 1.9 - i * .42, .1, 9, 'p:leafd', '0') for i in range(4)]; return
        t = h * .42; K.cyl((0, 0, 0), (0, 0, t), w * .045, w * .028, 8, 'p:brown', '')
        for i in range(4): a = i * 1.7 + r.random(); K.cyl((0, 0, t * .82), (cos(a) * w * .26, sin(a) * w * .26, h * .62), w * .022, w * .01, 5, 'p:brown', '')
        n = 9 if w > 4 else 5
        for i in range(n):
            a = 2 * pi * i / (n - 2); q = w * .29 if i < n - 2 else w * .08; R = w * r.uniform(.19, .235)
            K.ball(cos(a) * q, sin(a) * q, h * (.62 + .1 * r.random()) if i < n - 2 else h * .78 + (i - n + 2) * .2, R, leaf if i % 3 else ('p:pink2' if leaf == 'p:pink' else leaf), 10, 7, .86)


def prop(K, id, x, y, z, yaw, scale, seed=0):
    from world import PROP_SIZE, TREES
    if id in TREES: return tree(K, x, y, z, id, scale, seed)
    w, d, h = PROP_SIZE.get(id, (1, 1, 1)); r = random.Random(seed)
    with K.at(x, y, z, 180 - yaw, k=scale):                        # 公共道具正面 -y，yaw 0 朝北
        if id.startswith('vending'):
            K.cbox(0, 0, 0, w, d, h, 'p:sky2' if id[-1] == 'a' else 'p:cloth', .03); K.box(-.48, -.385, .8, .3, -.375, 1.7, 'p:glow', 0, 'n')
            for i in range(18): K.cbox(-.4 + i % 6 * .125, -.39, .86 + i // 6 * .29, .07, .03, .2, r.choice(['p:red', 'p:term', 'p:yellow', 'p:blue', 'p:pink2', 'p:brown']))
            K.box(-.4, -.385, .3, .25, -.375, .5, 'p:dark', 0, 'n')
        elif id == 'bench_wood':
            for i in range(3): K.box(-.8, -.25 + i * .17, .4, .8, -.1 + i * .17, .44, 'p:wood1', .01)
            K.box(-.8, .24, .55, .8, .28, .8, 'p:wood1', .01); [K.box(s * .62 - .03, -.22, 0, s * .62 + .03, .28, .4, 'p:iron') for s in (-1, 1)]
        elif id == 'bench_stone': K.cbox(0, 0, .35, w, d, .1, 'p:stone', .02); [K.cbox(s * .6, 0, 0, .25, .4, .35, 'p:stone2') for s in (-1, 1)]
        elif id == 'lamp_retro': K.lathe([(.16, 0), (.12, .3), (.05, .4), (.045, 3.2), (.1, 3.25)], 8, 'p:iron'); K.lathe([(.12, 3.25), (.2, 3.6)], 8, 'M_lamp'); K.lathe([(.25, 3.58), (.05, 3.8), (0, 3.8)], 8, 'p:iron')
        elif id == 'lamp_street': K.cyl((0, 0, 0), (0, 0, 6.3), .09, .06, 8, 'p:grey3'); K.beam((0, 0, 6.3), (0, -1.2, 6.45), .08, .08, 'p:grey3'); K.cbox(0, -1.1, 6.36, .3, .6, .06, 'M_lamp')
        elif id in ('bike_a', 'bike_b'):
            c = 'p:red' if id[-1] == 'a' else 'p:teal'
            for s in (-.52, .52):
                with K.at(0, s, .33, 0, 0, 90): K.lathe([(.3, -.02), (.33, 0), (.3, .02), (.28, 0), (.3, -.02)], 14, 'p:dark')
            K.tube([(0, .52, .33), (0, .05, .3), (0, -.32, .72), (0, .18, .72), (0, .05, .3)], .02, 5, c); K.beam((0, -.52, .33), (0, -.38, .95), .03, .03, c); K.beam((-.25, -.36, 1.), (.25, -.36, 1.), .025, .025, 'p:silver'); K.cbox(0, .24, .84, .14, .24, .06, 'p:ink'); K.cbox(0, -.62, .7, .3, .24, .2, 'p:silver')
        elif id == 'parasol_set':
            c = r.choice(['p:pink', 'p:sky', 'p:cloth']); K.cyl((0, 0, 0), (0, 0, 2.4), .025, n=6, skin='p:white')
            for i in range(8): a, b = pi / 4 * i, pi / 4 * (i + 1); K.poly([(1.1 * cos(a), 1.1 * sin(a), 2.), (1.1 * cos(b), 1.1 * sin(b), 2.), (0, 0, 2.4)], c if i % 2 else 'p:white'); K.poly([(1.1 * cos(b), 1.1 * sin(b), 2.), (1.1 * cos(a), 1.1 * sin(a), 2.), (0, 0, 2.36)], 'p:offwhite')
            K.cyl((0, 0, .7), (0, 0, .74), .42, n=14, skin='p:white', caps='01')
            for i in range(3): a = 2.1 * i; q = (.72 * cos(a), .72 * sin(a)); K.cyl((*q, .4), (*q, .45), .19, n=10, skin='p:wood1', caps='01'); K.cyl((*q, 0), (*q, .4), .03, n=5, skin='p:white')
        elif id == 'cafe_set':
            K.cyl((0, 0, .7), (0, 0, .74), .4, n=14, skin='p:wood1', caps='01'); K.cyl((0, 0, 0), (0, 0, .7), .04, n=6, skin='p:white')
            for s in (-1, 1): K.cbox(s * .62, 0, .4, .38, .38, .05, 'p:wood1', .01); K.cbox(s * .8, 0, .45, .04, .38, .3, 'p:wood1'); K.cyl((s * .62, 0, 0), (s * .62, 0, .4), .03, n=5, skin='p:white')
        elif id == 'planter': K.cbox(0, 0, 0, w, d, .4, 'p:terra', .02); [K.bush(-.48 + i * .16, r.uniform(-.08, .08), .36, .32, .36, ('tulip', 'leaf2', 'rape')[i % 3], 2, .4) for i in range(7)]
        elif id == 'pots': [(K.cyl((-.28 + i * .28, r.uniform(-.1, .1), 0), (-.28 + i * .28, 0, .22), .09, .12, 8, 'p:terra'), K.ball(-.28 + i * .28, 0, .36, .16, ['p:leaf', 'p:leaf2', 'p:pink2'][i], 6, 4)) for i in range(3)]
        elif id == 'flag': K.cyl((0, 0, 0), (0, 0, 2.4), .02, n=5, skin='p:white'); K.sheet([(.02, 0, .9), (.5, 0, .9), (.5, 0, 2.3), (.02, 0, 2.3)], r.choice(['p:pink2', 'p:sky2', 'p:term', 'p:yellow'])); K.cyl((0, 0, 0), (0, 0, .1), .2, n=8, skin='p:grey3')
        elif id == 'cone': K.cbox(0, 0, 0, .35, .35, .04, 'p:orange'); K.cyl((0, 0, .04), (0, 0, .7), .13, .03, 8, 'p:orange'); K.cyl((0, 0, .34), (0, 0, .5), .086, .064, 8, 'p:white', '')
        elif id == 'bush_round': K.ball(0, 0, .36, .46, 'p:leaf2', 9, 6, .84); [K.card(.36 * cos(t), .36 * sin(t), .1 + .1 * (i % 3), .7, .55, 'leaf1' if i % 2 else 'leaf2', 90 + math.degrees(t), -18, (0, .3)) for i, t in enumerate(np.linspace(0, 6.28, 9)[:-1])]
        elif id.startswith('flowers'): [K.bush(r.uniform(-.4, .4), r.uniform(-.4, .4), 0, .3, .3, ('tulip', 'rape', 'tuft')[i % 3] if id[-1] == 'a' else ('rape', 'tuft', 'tulip')[i % 3], 2, .4) for i in range(11)]
        elif id == 'grass': [K.bush(r.uniform(-.2, .2), r.uniform(-.2, .2), 0, .42, .28, 'tuft', 2, .4) for _ in range(4)]
        elif id == 'string_lights':
            P = [(4. * i / 12, 0, -.28 * sin(pi * i / 12)) for i in range(13)]; K.tube(P, .008, 3, 'p:dark'); [K.ball(p[0], 0, p[2] - .06, .05, 'M_lamp', 6, 4) for p in P[1:-1]]
        elif id == 'bike_rack': [K.tube([(-1.1 + i * .55, -.3, 0), (-1.1 + i * .55, -.3, .7), (-1.1 + i * .55, .3, .7), (-1.1 + i * .55, .3, 0)], .025, 5, 'p:silver') for i in range(5)]
        elif id == 'bins': [K.cbox(-.36 + i * .36, 0, 0, .33, .45, .95, ['p:sky2', 'p:term', 'p:yellow'][i], .03) for i in range(3)]
        elif id == 'notice_board': K.cbox(0, 0, .8, 1.8, .1, 1.1, 'p:wood3', .02); K.sign(-.82, .9, -.05, 1.8, 'prop/rule', -.052, .008, 'p:leafd'); [K.sign(.05 + i % 2 * .38, .92 + i // 2 * .46, .37 + i % 2 * .38, 1.34 + i // 2 * .46, 'prop/ps_' + 'adbc'[i], -.052, .008, 'p:leafd') for i in range(4)]; [K.cbox(s * .8, 0, 0, .08, .08, .8, 'p:wood3') for s in (-1, 1)]
        elif id == 'truck_small': K.box(-.9, -2.2, .5, .9, -.9, 1.9, 'p:cloth', .12); K.box(-.95, -.8, .75, .95, 2.3, 2.2, 'p:sky', .05); K.box(-.78, -2.23, 1.25, .78, -2.2, 1.75, 'p:navy2', 0, 'n'); [K.cyl((s * .95, q, .35), (s * .75, q, .35), .35, n=12, skin='p:dark', caps='01') for s in (-1, 1) for q in (-1.5, 1.4)]
        elif id == 'wifi_beacon': K.cyl((0, 0, 0), (0, 0, .3), .4, .3, 10, 'p:white'); K.cyl((0, 0, .3), (0, 0, 2.6), .09, .06, 8, 'p:white'); K.ball(0, 0, 2.8, .26, 'p:term', 12, 8); [K.tube([(.4 * (1 + k * .3) * cos(t), 0, 2.8 + .4 * (1 + k * .3) * sin(t)) for t in np.linspace(.5, 2.6, 8)], .02, 5, 'p:term') for k in range(2)]
        elif id == 'fountain_drink': K.cbox(0, 0, 0, .3, .3, .85, 'p:silver', .03); K.cbox(0, 0, .85, .4, .4, .1, 'p:silver', .03)
        elif id == 'a_board': [K.box(-.3, s * .28 - .02, 0, .3, s * .28 + .02, .9, 'p:wood3') for s in (-1, 1)]
        elif id == 'crates': K.cbox(0, 0, 0, .9, .6, .45, 'p:wood1', .02); K.cbox(.05, 0, .45, .8, .55, .45, 'p:wood2', .02)
        elif id == 'boxes': K.cbox(-.1, 0, 0, .8, .7, .45, 'p:tan', .01); K.cbox(.05, .05, .45, .55, .5, .35, 'p:wood1', .01)
        elif id == 'hedge': K.cbox(0, 0, 0, w, d, h, 'p:leaf2', .1)
        else: K.cbox(0, 0, 0, w, d, h, 'p:grey1', .02)


def backdrop(K):
    """街区外面的远景替身：马路、河、远山、教学区和住宅的大形。颜色已经带空气透视。"""
    far = 420
    with K.at(0, 0, 0):
        flat = lambda z, skin, *q: K.poly([(p[0], p[1], z) for p in rect(*q)], skin)
        flat(G0, 'p:stone', -far, 73, far, far); flat(G0, 'p:stone', 73, -73, 85, 73); flat(G0, 'p:mint', -247, -73, -73, 73); flat(G0, 'p:stone', -far, -73, -247, 73)
        # 南边的马路：两侧人行道、车道、正对侧门的斑马线
        flat(G0, 'M_pave', -far, -76, far, -73); flat(0, 'p:grey3', -far, -84, far, -76); flat(G0, 'M_pave', -far, -87, far, -84); flat(G0, 'p:stone', -far, -far, far, -87)
        K.poly([(-far, -76, 0), (far, -76, 0), (far, -76, G0), (-far, -76, G0)], 'p:offwhite'); K.poly([(far, -84, 0), (-far, -84, 0), (-far, -84, G0), (far, -84, G0)], 'p:offwhite')
        for i in range(8): flat(.006, 'p:cloth', -2.6, -83.55 + i * .95, 2.6, -83.1 + i * .95)
        for i in range(-10, 11): abs(i) > 1 and flat(.006, 'p:cloth', i * 6 - 1.4, -80.06, i * 6 + 1.4, -79.94)
        flat(-3, 'p:sky', 85, -far, 150, far); flat(.3, 'p:mint', 150, -far, far, far); K.poly([(85, -far, -3), (85, far, -3), (85, far, G0), (85, -far, G0)], 'p:grey1')
        r = random.Random(5)
        for x, y, w, d, h in ((-108, 0, 26, 60, 13), (-120, 52, 50, 16, 11), (-118, -48, 40, 16, 12)):
            K.cbox(x, y, 0, w, d, h, 'p:cream', .1, 'b'); K.box(x - w / 2 - .5, y - d / 2 - .5, h, x + w / 2 + .5, y + d / 2 + .5, h + .5, 'p:navy2'); K.slab([(y - d / 2 - .5, h + .5), (y + d / 2 + .5, h + .5), (y, h + 5.5)], x - w / 2 - .5, x + w / 2 + .5, 'p:navy2')
            for i in range(int(d / 4)):
                for j in range(3): K.box(x + w / 2, y - d / 2 + 1.2 + i * 4, 1.6 + j * 3.7, x + w / 2 + .05, y - d / 2 + 3.4 + i * 4, 3.7 + j * 3.7, 'p:sky2', 0, 'w')
        K.cbox(-100, 0, 0, 7, 7, 24, 'p:cream', .1, 'b'); K.cyl((-100, 0, 24), (-100, 0, 34), 5.4, .05, 4, 'p:navy2', '', False, 45)
        for i in range(26):
            x = -200 + i * 16 + r.uniform(-4, 4); y = -112 - r.uniform(0, 40); w, h = r.uniform(8, 14), r.uniform(6, 12); K.cbox(x, y, 0, w, 9, h, r.choice(['p:cream', 'p:offwhite', 'p:pink', 'p:cloth']), .1, 'b'); K.slab([(y - 5, h), (y + 5, h), (y, h + 2.6)], x - w / 2 - .5, x + w / 2 + .5, r.choice(['p:navy2', 'p:terra', 'p:teal']))
        for i in range(22):
            y = -170 + i * 16 + r.uniform(-4, 4); w, h = r.uniform(9, 15), r.uniform(6, 14); K.cbox(170 + r.uniform(0, 30), y, 0, 10, w, h, r.choice(['p:cream', 'p:offwhite', 'p:grey1']), .1, 'b')
        for i in range(30):
            a = radians(20 + i * 5.2 + r.uniform(-2, 2)); d = r.uniform(230, 330); K.ball(d * cos(a), d * sin(a), -8, r.uniform(38, 66), r.choice(['p:mint', 'p:teal', 'p:mint', 'p:leaf']), 14, 8, r.uniform(.7, 1.1))
        for i in range(60):
            s = r.random()
            x, y = (r.uniform(-180, 80), r.uniform(80, 95)) if s < .5 else ((r.uniform(-84, -78), r.uniform(-70, 70)) if s < .7 else (r.uniform(-120, 84), r.uniform(-98, -88)))
            if abs(y) < 9 or abs(y + 30) < 7 or abs(y - 40) < 7 or abs(x) < 8: continue
            tree(K, x, y, 0, r.choice(['sakura_a', 'tree_green_a', 'sakura_b', 'tree_green_b']), r.uniform(.9, 1.15), i)
