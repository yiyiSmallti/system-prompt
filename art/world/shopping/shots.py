# -*- coding: utf-8 -*-
"""预览渲染：两段平涂（N·L 硬边），夜里按 night 强度自发光。没有 GPU，用 EEVEE 软件渲染。"""
import math
from pathlib import Path

import bpy
import numpy as np
from PIL import Image

SUN_DAY = (math.radians(35), 0, math.radians(-24))           # 太阳在南偏西，高度 55 度，顺着主街照进来


def _mat(name, spec, tex, white=False):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = True
    nt = m.node_tree
    nt.nodes.clear()
    N = lambda t, **kw: _set(nt.nodes.new(t), kw)
    L = lambda a, b: nt.links.new(a, b)

    def math_(op, a, b=None, c=None):
        n = N('ShaderNodeMath', operation=op)
        for i, v in enumerate((a, b, c)):
            if v is not None:
                (L(v, n.inputs[i]) if hasattr(v, 'links') or hasattr(v, 'is_linked') else setattr(n.inputs[i], 'default_value', v))
        return n.outputs[0]

    def mix(f, a, b, mode='MIX'):
        n = N('ShaderNodeMix', data_type='RGBA', blend_type=mode, clamp_result=False)
        for i, v in ((0, f), (6, a), (7, b)):
            if hasattr(v, 'is_linked'):
                L(v, n.inputs[i])
            elif i == 0:
                n.inputs[0].default_value = v
            else:
                n.inputs[i].default_value = (*v[:3], 1)
        return n.outputs[2]
    vc = N('ShaderNodeVertexColor', layer_name='Col')
    # 顶点色是 byte，读出来按 sRGB 解码过，这里编回去
    sep = N('ShaderNodeSeparateColor')
    gam = N('ShaderNodeGamma')
    gam.inputs[1].default_value = 1 / 2.2
    L(vc.outputs[0], gam.inputs[0])
    L(gam.outputs[0], sep.inputs[0])
    ao, rnd = sep.outputs[0], sep.outputs[2]
    kind = spec['kind']
    col, shade = lin(spec['color']), lin(spec['shade'])
    base = None
    alpha = None
    if tex and not white:
        im = N('ShaderNodeTexImage')
        im.image = bpy.data.images.load(str(tex), check_existing=True)
        im.interpolation = 'Linear'
        base = im.outputs[0]
        if kind == 'cutout':
            alpha = math_('GREATER_THAN', im.outputs[1], .5)
        if kind == 'glass' and spec.get('texalpha'):
            alpha = im.outputs[1]
    elif white:
        base = N('ShaderNodeRGB').outputs[0]
        base.node.outputs[0].default_value = (.86, .86, .87, 1)
        col, shade = (1, 1, 1), lin('#A9A6BE')
        if tex and kind == 'cutout':
            im = N('ShaderNodeTexImage')
            im.image = bpy.data.images.load(str(tex), check_existing=True)
            alpha = math_('GREATER_THAN', im.outputs[1], .5)
    else:
        base = N('ShaderNodeRGB').outputs[0]                  # 没有贴图的占位体：物体的颜色当底色，日夜都带着
        base.node.outputs[0].default_value = (*col[:3], 1)
        col = (1, 1, 1)
    dif = N('ShaderNodeBsdfDiffuse')
    dif.inputs[0].default_value = (1, 1, 1, 1)
    s2r = N('ShaderNodeShaderToRGB')
    L(dif.outputs[0], s2r.inputs[0])
    bw = N('ShaderNodeRGBToBW')
    L(s2r.outputs[0], bw.inputs[0])
    night = N('ShaderNodeValue', name='NIGHT', label='NIGHT')
    lit = math_('MULTIPLY_ADD', bw.outputs[0], 9., -2.2)
    lit = math_('MINIMUM', math_('MAXIMUM', lit, 0.), 1.)
    if kind == 'cutout':                                      # 叶子受光柔一点
        lit = math_('MULTIPLY_ADD', lit, .75, .25)
    aow = math_('MULTIPLY_ADD', ao, 1.0, 0.0)
    tone = mix(lit, shade, col)
    day = mix(1., base, tone, 'MULTIPLY')
    aoc = N('ShaderNodeCombineColor')
    for i in range(3):
        L(aow, aoc.inputs[i])
    aog = N('ShaderNodeGamma')
    aog.inputs[1].default_value = 2.0
    L(aoc.outputs[0], aog.inputs[0])
    day = mix(1., day, aog.outputs[0], 'MULTIPLY')
    # 夜
    amb = mix(1., base, lin('#4A4F86'), 'MULTIPLY')
    pool = mix(1., base, s2r.outputs[0], 'MULTIPLY')
    ng = mix(1., mix(1., amb, aog.outputs[0], 'MULTIPLY'), pool, 'ADD')
    st = float(spec.get('night', 0))
    if kind in ('sign', 'lamp') and st:
        ng = mix(1., mix(1., base, tuple(c * (1.0 if kind == 'sign' else 1.25) * min(st, 1.5) for c in col), 'MULTIPLY'), mix(1., base, lin('#1C1E3A'), 'MULTIPLY'), 'ADD')
    if kind == 'window':
        on = math_('GREATER_THAN', rnd, .42)
        warm = mix(math_('GREATER_THAN', rnd, .82), lin('#FFD79A'), lin('#BFE3FF'))
        glow = mix(1., base, warm, 'MULTIPLY')
        glow = mix(1., glow, tuple(1.35 * st for _ in range(3)), 'MULTIPLY')
        ng = mix(on, mix(1., base, lin('#3A4272'), 'MULTIPLY'), glow)
    out = mix(night.outputs[0], day, ng)
    em = N('ShaderNodeEmission')
    L(out, em.inputs[0])
    sh = em.outputs[0]
    if kind in ('glass', 'water') and not white:
        tr = N('ShaderNodeBsdfTransparent')
        mx = N('ShaderNodeMixShader')
        a = spec.get('alpha', .3)
        clear = math_('SUBTRACT', 1., N('ShaderNodeLightPath').outputs['Is Shadow Ray'])      # 玻璃不投影子
        L(math_('MULTIPLY', clear, a if alpha is None else alpha), mx.inputs[0])
        L(tr.outputs[0], mx.inputs[1])
        L(sh, mx.inputs[2])
        sh = mx.outputs[0]
        m.surface_render_method = 'BLENDED'
        m.use_transparent_shadow = True
    elif white and kind == 'glass':
        tr = N('ShaderNodeBsdfTransparent')
        mx = N('ShaderNodeMixShader')
        L(math_('MULTIPLY', math_('SUBTRACT', 1., N('ShaderNodeLightPath').outputs['Is Shadow Ray']), .18), mx.inputs[0])
        L(tr.outputs[0], mx.inputs[1])
        L(sh, mx.inputs[2])
        sh = mx.outputs[0]
        m.surface_render_method = 'BLENDED'
    elif alpha is not None:
        tr = N('ShaderNodeBsdfTransparent')
        mx = N('ShaderNodeMixShader')
        L(alpha, mx.inputs[0])
        L(tr.outputs[0], mx.inputs[1])
        L(sh, mx.inputs[2])
        sh = mx.outputs[0]
        m.surface_render_method = 'DITHERED'
    o = N('ShaderNodeOutputMaterial')
    L(sh, o.inputs[0])
    return m


def _set(n, kw):
    for a, b in kw.items():
        setattr(n, a, b)
    return n


def lin(h):
    if not isinstance(h, str):
        return h
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in v)


def dome(night):
    """天空球：竖向渐变，几朵平涂的云。"""
    me = bpy.data.meshes.new('sky')
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=20, radius=460)
    for f in bm.faces:
        f.normal_flip()
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new('PREVIEW_sky', me)
    m = bpy.data.materials.new('PREVIEW_sky')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    co = nt.nodes.new('ShaderNodeNewGeometry')
    sp = nt.nodes.new('ShaderNodeSeparateXYZ')
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs[1].default_value, mr.inputs[2].default_value = -20, 380
    rp = nt.nodes.new('ShaderNodeValToRGB')
    cr = rp.color_ramp
    stops = [(0, '#E9F1FA'), (.16, '#C9E2F7'), (.45, '#8FC3EF'), (1, '#5B9FE0')] if not night else [(0, '#5A4A8C'), (.14, '#3E3B7C'), (.4, '#23295E'), (1, '#121738')]
    while len(cr.elements) < len(stops):
        cr.elements.new(.5)
    for e, (p, c) in zip(cr.elements, stops):
        e.position, e.color = p, (*lin(c), 1)
    em = nt.nodes.new('ShaderNodeEmission')
    o = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(co.outputs[0], sp.inputs[0])
    nt.links.new(sp.outputs[2], mr.inputs[0])
    nt.links.new(mr.outputs[0], rp.inputs[0])
    nt.links.new(rp.outputs[0], em.inputs[0])
    nt.links.new(em.outputs[0], o.inputs[0])
    me.materials.append(m)
    ob.visible_shadow = False
    return ob


def setup(materials, texdir, night=False, white=False, lamps=(), res=(1280, 720), samples=8, sun=SUN_DAY):
    MODE['white'] = white
    for m in [m for m in bpy.data.materials if m.name.startswith('PV_')]:
        bpy.data.materials.remove(m)
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE'
    sc.eevee.taa_render_samples = samples
    sc.eevee.use_raytracing = False
    sc.eevee.use_shadows = True
    sc.eevee.shadow_step_count = sc.eevee.shadow_ray_count = 1
    sc.eevee.shadow_resolution_scale = .35 if samples < 8 else .7
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'
    sc.render.film_transparent = False
    w = sc.world or bpy.data.worlds.new('w')
    sc.world = w
    w.use_nodes = True
    for n in w.node_tree.nodes:
        if n.type == 'BACKGROUND':
            n.inputs[0].default_value = (0, 0, 0, 1)
            n.inputs[1].default_value = 0
    for o in [o for o in bpy.data.objects if o.name.startswith('PREVIEW_')]:
        bpy.data.objects.remove(o, do_unlink=True)
    sc.collection.objects.link(dome(night))
    for name, spec in materials.items():
        t = Path(texdir) / spec['tex'] if spec.get('tex') else None
        _mat(name, spec, t, white)
    for m in bpy.data.materials:
        if m.node_tree and 'NIGHT' in m.node_tree.nodes:
            m.node_tree.nodes['NIGHT'].outputs[0].default_value = float(night)
    if not night:
        s = bpy.data.objects.new('PREVIEW_sun', bpy.data.lights.new('sun', 'SUN'))
        s.data.energy = math.pi
        s.data.angle = math.radians(.3)
        s.rotation_euler = sun
        sc.collection.objects.link(s)
    sc.camera = bpy.data.objects.get('PREVIEW_cam') or bpy.data.objects.new('PREVIEW_cam', bpy.data.cameras.new('cam'))
    if sc.camera.name not in sc.collection.objects:
        sc.collection.objects.link(sc.camera)


PV = dict(pink='#F6C9D8', pink2='#F0B4C8', pink3='#FBDCE6', leaf2='#B4CF98', leaf='#9CC08A', trunk='#8E6E63', dark='#4A4E63', white='#F2EFEA', gray='#A9ADB9', wood='#C49A6C', blue='#7FB2D9', red='#D9695F', green='#7FB08F', yellow='#EBC868', lamp='#FFF0C8', glassy='#BFDDE8',
          road='#A3A5B7', walk='#D9D2D6', b1='#EFE8E4', b2='#E3E6EE', b3='#F0E2DE', roofy='#AEB6C6', sea='#8FC1DF')


MODE = dict(white=False)


def _pm(name):
    n = 'PV_' + name
    if n not in bpy.data.materials:
        _mat(n, dict(kind='lamp' if name == 'lamp' else 'opaque', color=PV[name], shade='#CFC6E2', night=2.2 if name == 'lamp' else 0), None, MODE['white'])
        bpy.data.materials[n].node_tree.nodes['NIGHT'].outputs[0].default_value = 0
    return bpy.data.materials[n]


def white(me):
    c = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
    c.data.foreach_set('color_srgb', np.ones(len(me.loops) * 4, np.float32))


def context(night=False):
    """预览用的周边：马路、人行道、斑马线、对街的楼影。不进 FBX。"""
    import random
    r = random.Random(7)
    Q = {}

    def quad(c, a, b, d, e):
        Q.setdefault(c, []).append((a, b, d, e))

    def flat(c, x0, y0, x1, y1, z):
        quad(c, (x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))

    def block(c, x0, y0, x1, y1, h):
        p = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        for a, b in zip(p, p[1:] + p[:1]):
            quad(c, (*a, 0), (*b, 0), (*b, h), (*a, h))
            l = math.dist(a, b)
            n = max(1, int(l / 3.2))
            o = ((b[1] - a[1]) / l * .04, -(b[0] - a[0]) / l * .04)
            for i in range(n):
                for j in range(int(h / 3.1)):
                    u, v = (i + .28) / n, (i + .72) / n
                    q = [(a[0] + (b[0] - a[0]) * t + o[0], a[1] + (b[1] - a[1]) * t + o[1]) for t in (u, v)]
                    quad('lamp' if night and r.random() < .3 else 'glassy', (*q[0], 1.1 + j * 3.1), (*q[1], 1.1 + j * 3.1), (*q[1], 2.5 + j * 3.1), (*q[0], 2.5 + j * 3.1))
        flat('roofy', x0, y0, x1, y1, h)
    flat('road', -400, -400, 400, 400, -.03)
    for s in (-1, 1):
        for a, b in ((73, 76), (84, 87)):
            u, v = sorted((s * a, s * b))
            flat('walk', u, -87, v, 87, .12)
            flat('walk', -73, u, 73, v, .12)
        for i in range(7):
            u, v = sorted((s * 76.5, s * 83.5))
            flat('white', u, -2.8 + i * .86, v, -2.35 + i * .86, 0)
            flat('white', -2.8 + i * .86, u, -2.35 + i * .86, v, 0)
        t = -86
        while t < 80:
            for f in (0, 1):
                w, d, h = r.uniform(9, 17), r.uniform(9, 14), r.uniform(6, 13)
                if f == 0:
                    if not -10 < t < 6:
                        u, v = sorted((s * 88, s * (88 + d)))
                        block(r.choice(('b1', 'b2', 'b3')), u, t, v, t + w - .8, h)
                elif not (-10 < t < 6 or s < 0):
                    block(r.choice(('b1', 'b2', 'b3')), t, 88, t + w - .8, 88 + d, h)
            t += 16
    flat('sea', -400, -400, 400, -104, .2)
    for c, qs in Q.items():
        me = bpy.data.meshes.new('PREVIEW_ctx_' + c)
        me.from_pydata([p for q in qs for p in q], [], [(i, i + 1, i + 2, i + 3) for i in range(0, len(qs) * 4, 4)])
        white(me)
        me.materials.append(_pm(c))
        bpy.context.scene.collection.objects.link(bpy.data.objects.new('PREVIEW_ctx_' + c, me))


def _proxy(id_):
    """公共道具的占位体：外形尺寸与规格表一致，只在预览里用，不进 FBX。"""
    import bmesh
    from mathutils import Matrix
    bm = bmesh.new()
    mats = []

    def slot(c):
        if c not in mats:
            mats.append(c)
        return mats.index(c)

    def box(x0, y0, z0, x1, y1, z1, c):
        g = bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)) @ Matrix.Diagonal((x1 - x0, y1 - y0, z1 - z0, 1)))
        for f in {f for v in g['verts'] for f in v.link_faces}:
            f.material_index = slot(c)

    def ball(x, y, z, r, c, s=1., sub=2):
        g = bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r, matrix=Matrix.Translation((x, y, z)) @ Matrix.Diagonal((1, 1, s, 1)))
        for f in {f for v in g['verts'] for f in v.link_faces}:
            f.material_index = slot(c)
            f.smooth = True

    def cyl(x, y, z0, z1, r, c, r2=None):
        g = bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=r, radius2=r if r2 is None else r2, depth=z1 - z0, matrix=Matrix.Translation((x, y, (z0 + z1) / 2)))
        for f in {f for v in g['verts'] for f in v.link_faces}:
            f.material_index = slot(c)
    # 局部坐标：正面朝 +y
    if id_.startswith(('sakura', 'tree')):
        import random
        q = random.Random(id_)
        h, r = dict(sakura_young=(4., 1.35), sakura_a=(6., 3.1), sakura_b=(6.8, 3.3)).get(id_, (7., 2.9))
        cs = ('pink', 'pink2', 'pink3') if id_.startswith('sakura') else ('leaf', 'green', 'leaf2')
        t = .05 * r + .03
        cyl(0, 0, 0, h * .5, t, 'trunk', t * .7)
        for i in range(5):                                    # 主枝
            a = i * 1.257 + .4
            g = bmesh.ops.create_cone(bm, cap_ends=False, segments=7, radius1=t * .6, radius2=t * .25, depth=r * .9, matrix=Matrix.Translation((.33 * r * math.cos(a), .33 * r * math.sin(a), h * .56)) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Rotation(.95, 4, 'Y'))
            for f in {f for v in g['verts'] for f in v.link_faces}:
                f.material_index = slot('trunk')
        z0, z1 = h * .52, h * .98
        for i in range(46):                                   # 花团：大小不一的圆团堆成伞形
            a, u = i * 2.39996, ((i + .5) / 46)
            w = math.sin(math.pi * (.16 + .74 * u)) ** .8
            d = r * .8 * w * math.sqrt(q.uniform(.35, 1))
            ball(d * math.cos(a), d * math.sin(a), z0 + (z1 - z0) * u * .86, r * q.uniform(.2, .32), cs[(i * 7) % 3], .84, 3 if r > 2 else 2)
    elif id_ == 'lamp_retro':
        cyl(0, 0, 0, .3, .14, 'dark')
        cyl(0, 0, .3, 3.3, .045, 'dark')
        cyl(0, 0, 3.3, 3.62, .12, 'lamp', .17)
        cyl(0, 0, 3.62, 3.8, .2, 'dark', .02)
    elif id_ == 'bench_wood':
        box(-.8, -.25, .4, .8, .25, .45, 'wood')
        box(-.8, -.3, .5, .8, -.24, .8, 'wood')
        for x in (-.65, .6):
            box(x, -.25, 0, x + .05, .25, .4, 'dark')
    elif id_ in ('bike_a', 'bike_b', 'scooter'):
        for y in (-.52, .52):
            g = bmesh.ops.create_cone(bm, cap_ends=False, segments=16, radius1=.33, radius2=.33, depth=.05, matrix=Matrix.Translation((0, y, .33)) @ Matrix.Rotation(math.pi / 2, 4, 'Y'))
            for f in {f for v in g['verts'] for f in v.link_faces}:
                f.material_index = slot('dark')
        box(-.03, -.5, .45, .03, .45, .62, 'red' if id_ != 'bike_b' else 'blue')
        box(-.03, -.3, .6, .03, -.24, .95, 'dark')
        box(-.25, .4, .95, .25, .44, 1.0, 'dark')
        if id_ == 'scooter':
            box(-.2, -.6, .4, .2, .1, .8, 'yellow')
    elif id_ == 'cafe_set':
        cyl(0, 0, .7, .75, .38, 'white')
        cyl(0, 0, 0, .7, .04, 'dark')
        for a in (0, 2.1, 4.2):
            box(.62 * math.cos(a) - .2, .62 * math.sin(a) - .2, .4, .62 * math.cos(a) + .2, .62 * math.sin(a) + .2, .46, 'wood')
    elif id_ == 'planter':
        box(-.6, -.22, 0, .6, .22, .4, 'gray')
        for i in range(4):
            ball(-.42 + i * .28, 0, .45, .17, 'leaf' if i % 2 else 'pink2')
    elif id_ == 'gacha':
        for i in range(2):
            for j in range(2):
                box(-.58 + i * .6, -.22, .1 + j * .6, -.02 + i * .6, .22, .66 + j * .6, ('red', 'blue', 'yellow', 'green')[i + j * 2])
                box(-.52 + i * .6, .2, .34 + j * .6, -.08 + i * .6, .235, .62 + j * .6, 'glassy')
    elif id_ == 'claw_machine':
        box(-.5, -.5, 0, .5, .5, .72, 'pink2')
        box(-.42, .5, .12, .02, .52, .5, 'white')
        box(.12, .5, .2, .4, .52, .5, 'dark')
        box(-.5, .5, .72, .5, .62, .82, 'white')
        box(-.5, -.5, .72, .5, -.45, 1.7, 'blue')
        for x in (-.5, .45):
            for y in (-.5, .45):
                box(x, y, .72, x + .05, y + .05, 1.7, 'white')
        for i in range(9):
            ball(-.32 + (i % 3) * .32, -.3 + (i // 3) * .3, .84 + .07 * (i % 2), .15, ('yellow', 'pink', 'green', 'white', 'red')[i % 5])
        box(-.02, -.02, 1.35, .02, .02, 1.7, 'gray')
        box(-.52, -.52, 1.7, .52, .52, 1.95, 'red')
        box(-.44, .52, 1.75, .44, .54, 1.9, 'yellow')
    elif id_.startswith('vending'):
        box(-.575, -.375, 0, .575, .33, 1.83, 'red' if id_.endswith('a') else 'blue')
        box(-.5, .33, .75, .5, .375, 1.7, 'glassy')
        box(-.35, .33, .2, .35, .37, .45, 'dark')
    elif id_ == 'phone_booth':
        for x in (-.44, .4):
            for y in (-.44, .4):
                box(x, y, 0, x + .05, y + .05, 2.1, 'red')
        box(-.475, -.475, 2.1, .475, .475, 2.3, 'red')
        box(-.42, -.42, .3, .42, .42, 2.1, 'glassy')
    elif id_ == 'notice_board':
        box(-.9, -.05, .75, .9, .05, 1.85, 'wood')
        box(-.82, .05, .82, .82, .07, 1.78, 'white')
        for x in (-.85, .78):
            box(x, -.05, 0, x + .07, .05, .75, 'wood')
    elif id_ == 'bins':
        for i in range(3):
            box(-.58 + i * .4, -.25, 0, -.22 + i * .4, .25, 1., ('blue', 'green', 'gray')[i])
    elif id_ == 'bike_rack':
        for i in range(6):
            box(-1.2 + i * .47, -.4, 0, -1.16 + i * .47, .4, .06, 'gray')
            box(-1.2 + i * .47, .1, 0, -1.16 + i * .47, .16, .8, 'gray')
    elif id_ == 'bollard':
        cyl(0, 0, 0, .8, .08, 'white')
    elif id_ == 'mailbox':
        box(-.25, -.25, .3, .25, .25, 1.35, 'red')
        box(-.06, -.06, 0, .06, .06, .3, 'dark')
    elif id_ == 'flag':
        cyl(0, 0, 0, 2.4, .025, 'white')
        box(.03, -.005, .6, .55, .005, 2.3, 'pink2')
    else:
        w, d, h, c = dict(boxes=(1, .8, .8, 'wood'), crates=(.9, .6, .9, 'yellow'), ac_unit=(.8, .35, .6, 'white')).get(id_, (.6, .6, .8, 'gray'))
        box(-w / 2, -d / 2, 0, w / 2, d / 2, h, c)
    me = bpy.data.meshes.new('PV_' + id_)
    bm.to_mesh(me)
    bm.free()
    white(me)
    for c in mats:
        me.materials.append(_pm(c))
    return me


def proxies(props, night=False):
    """按 layout 的 props 摆占位体。Unity 坐标 (x,z,y)，yaw 从 +Y 顺时针。"""
    context(night)
    me = {}
    for i, p in enumerate(props):
        m = me.get(p['id']) or me.setdefault(p['id'], _proxy(p['id']))
        o = bpy.data.objects.new(f'PREVIEW_p{i}', m)
        o.location = (p['pos'][0], p['pos'][2], p['pos'][1])
        o.rotation_euler = (0, 0, -math.radians(p['yaw']))
        o.scale = (p.get('scale', 1),) * 3
        bpy.context.scene.collection.objects.link(o)
    for n in bpy.data.materials:
        if n.name.startswith('PV_'):
            n.node_tree.nodes['NIGHT'].outputs[0].default_value = float(night)


def batch(views, folder, lamps=(), night=False, bloom=.5, limit=64, reach=46, suffix='.jpg'):
    """一次渲完一组机位：每个机位一帧，着色器只编译一次。
    views: [(名字, 眼睛, 看向, 焦距[, 正交宽度])]"""
    from mathutils import Vector
    sc = bpy.context.scene
    cam = sc.camera
    cam.rotation_mode = 'QUATERNION'
    cam.data.sensor_width = 36
    cam.data.clip_start, cam.data.clip_end = .05, 700
    for o in [o for o in bpy.data.objects if o.name.startswith('PREVIEW_lamp')]:
        bpy.data.objects.remove(o, do_unlink=True)
    pool = []
    if night:
        for i in range(limit):
            d = bpy.data.lights.new('l', 'POINT')
            d.shadow_soft_size, d.use_shadow = .25, False
            o = bpy.data.objects.new(f'PREVIEW_lamp{i}', d)
            sc.collection.objects.link(o)
            pool.append(o)
    for f, v in enumerate(views, 1):
        name, eye, tgt, lens = v[:4]
        cam.location = eye
        cam.rotation_quaternion = (Vector(tgt) - Vector(eye)).to_track_quat('-Z', 'Y')
        cam.data.lens = lens
        cam.data.type = 'ORTHO' if len(v) > 4 else 'PERSP'
        cam.data.ortho_scale = v[4] if len(v) > 4 else 6
        for path in ('location', 'rotation_quaternion'):
            cam.keyframe_insert(path, frame=f)
        for path in ('lens', 'type', 'ortho_scale'):
            cam.data.keyframe_insert(path, frame=f)
        if night:
            fwd = (Vector(tgt) - Vector(eye)).normalized()
            cost = lambda l: (Vector(l[0]) - Vector(eye)).length * (1 if (Vector(l[0]) - Vector(eye)).dot(fwd) > -3 else 4)
            near = sorted(lamps, key=cost)[:limit]
            for i, o in enumerate(pool):
                if i < len(near) and math.dist(near[i][0], eye) < reach:
                    p, c, r, _ = near[i]
                    o.location, o.data.energy, o.data.color = p, 1.45 * r * r, lin(c)
                else:
                    o.location, o.data.energy, o.data.color = (0, 0, -90), 0, (0, 0, 0)
                o.keyframe_insert('location', frame=f)
                o.data.keyframe_insert('energy', frame=f)
                o.data.keyframe_insert('color', frame=f)
    sc.frame_start, sc.frame_end = 1, len(views)
    sc.render.use_persistent_data = True
    folder = Path(folder)
    sc.render.filepath = str(folder / '_f####')
    bpy.ops.render.render(animation=True)
    out = []
    for f, v in enumerate(views, 1):
        raw = folder / f'_f{f:04d}.png'
        im = Image.open(raw).convert('RGB')
        if night and bloom:
            from scipy.ndimage import gaussian_filter
            a = np.asarray(im, np.float32) / 255
            q = im.width / 1280
            hi = np.clip(a.max(2, keepdims=True) - .62, 0, 1) * 2.2 * a
            g = sum(gaussian_filter(hi, (s * q, s * q, 0)) * w for s, w in ((3, .5), (11, .45), (34, .4)))
            a = 1 - (1 - a) * (1 - np.clip(g * bloom, 0, 1))
            im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
        p = folder / (v[0] + suffix)
        im.save(p, quality=92)
        raw.unlink()
        out.append(p)
    return out


def sheet(files, out, cols=2, w=960):
    """联系表。"""
    ims = [Image.open(f).convert('RGB') for f in files]
    h = round(w * ims[0].height / ims[0].width)
    rows = -(-len(ims) // cols)
    s = Image.new('RGB', (cols * w + (cols - 1) * 6, rows * h + (rows - 1) * 6), '#20232E')
    for i, im in enumerate(ims):
        s.paste(im.resize((w, h), Image.LANCZOS), ((i % cols) * (w + 6), (i // cols) * (h + 6)))
    s.save(out, quality=90)
