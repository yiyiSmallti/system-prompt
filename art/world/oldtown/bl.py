"""Blender 侧：数组转网格、预览材质（白天两段平涂、夜景、白模）、灯光、相机和渲染。"""
import bpy, math, os
import numpy as np
from mathutils import Matrix, Vector
import mat as M

EE = 'BLENDER_EEVEE'


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene
    s.unit_settings.system = 'METRIC'; return s


def hexc(h): h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


# ---------------------------------------------------------------- 网格
def mesh(name, V, F, UV=None, MI=None, SM=None, COL=None, mats=(), NR=None, coll=None):
    """由数组建网格。COL (m,3,4) 为 0–1 原值；NR (m,3,3) 自定义法线（可空）。"""
    me = bpy.data.meshes.new(name); m = len(F); V = np.asarray(V, np.float32); F = np.asarray(F, np.int32)
    me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel()); me.loops.add(3 * m); me.loops.foreach_set('vertex_index', F.ravel()); me.polygons.add(m); me.polygons.foreach_set('loop_start', np.arange(0, 3 * m, 3, dtype=np.int32))
    for x in mats: me.materials.append(x)
    if MI is not None: me.polygons.foreach_set('material_index', np.asarray(MI, np.int32))
    me.polygons.foreach_set('use_smooth', np.zeros(m, bool) if SM is None else np.asarray(SM, bool)); me.update(calc_edges=True)
    if UV is not None: u = me.uv_layers.new(name='UV0'); u.data.foreach_set('uv', np.asarray(UV, np.float32).ravel())
    if COL is not None:
        c = me.color_attributes.new(name='Col', type='BYTE_COLOR', domain='CORNER'); c.data.foreach_set('color_srgb', np.clip(np.asarray(COL, np.float32), 0, 1).ravel()); me.color_attributes.active_color = c; me.color_attributes.render_color_index = 0
    if NR is not None: me.normals_split_custom_set(np.asarray(NR, np.float32).reshape(-1, 3))
    o = bpy.data.objects.new(name, me); (coll or bpy.context.scene.collection).objects.link(o); return o


def compact(V, F):
    u, i = np.unique(F, return_inverse=True); return V[u], i.reshape(F.shape), u


def normals_of(V, F, SM, MI, leaf):
    """叶片统一朝上打光，其余交给平直/光滑标记。返回自定义法线或 None。"""
    k = MI == leaf
    if not k.any(): return None
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; n = np.cross(b - a, c - a); l = np.linalg.norm(n, axis=1); fn = n / np.maximum(l, 1e-12)[:, None]; N = np.repeat(fn[:, None], 3, 1)
    s = SM & ~k
    if s.any():
        acc = np.zeros_like(V); f = F[s]
        for j in range(3): np.add.at(acc, f[:, j], n[s])
        acc /= np.maximum(np.linalg.norm(acc, axis=1), 1e-12)[:, None]; N[s] = acc[f]
    up = np.array([-.25, -.35, .9]); up /= np.linalg.norm(up); N[k] = up; return N


# ---------------------------------------------------------------- 预览材质
def _n(t, kind, **kw):
    n = t.nodes.new(kind)
    for k, v in kw.items(): setattr(n, k, v)
    return n


def _math(t, op, a, b=None, clamp=False):
    n = _n(t, 'ShaderNodeMath', operation=op, use_clamp=clamp)
    for i, x in enumerate((a, b)):
        if x is None: continue
        if isinstance(x, (int, float)): n.inputs[i].default_value = x
        else: t.links.new(x, n.inputs[i])
    return n.outputs[0]


def _vec(t, op, a, b=None, s=None):
    n = _n(t, 'ShaderNodeVectorMath', operation=op)
    for i, x in enumerate((a, b)):
        if x is None: continue
        if isinstance(x, (tuple, list)): n.inputs[i].default_value = x[:3]
        else: t.links.new(x, n.inputs[i])
    if s is not None:
        if isinstance(s, (int, float)): n.inputs['Scale'].default_value = s
        else: t.links.new(s, n.inputs['Scale'])
    return n.outputs['Vector'] if op not in ('DOT_PRODUCT', 'LENGTH') else n.outputs['Value']


def _mix(t, f, a, b):
    n = _n(t, 'ShaderNodeMix', data_type='RGBA', blend_type='MIX'); n.clamp_factor = True
    for i, x in ((0, f), (6, a), (7, b)):
        if isinstance(x, (int, float)): n.inputs[i].default_value = x
        elif isinstance(x, (tuple, list)): n.inputs[i].default_value = (*x[:3], 1)
        else: t.links.new(x, n.inputs[i])
    return n.outputs[2]


NIGHT_AMB, NIGHT_FOG, DAY_FOG = (.235, .25, .46), (.10, .11, .25), (.80, .90, 1.0)


def material(name, d, tex, mode):
    """mode: day / night / clay"""
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); L = t.links.new; out = _n(t, 'ShaderNodeOutputMaterial'); kind = d['kind']; m.use_backface_culling = kind != 'cutout'
    at = _n(t, 'ShaderNodeAttribute', attribute_name='Col', attribute_type='GEOMETRY'); g = _n(t, 'ShaderNodeGamma'); L(at.outputs['Color'], g.inputs[0]); g.inputs[1].default_value = 1 / 2.2; sp = _n(t, 'ShaderNodeSeparateColor'); L(g.outputs[0], sp.inputs[0]); ao, rn = sp.outputs[0], sp.outputs[2]
    df = _n(t, 'ShaderNodeBsdfDiffuse'); df.inputs[0].default_value = (1, 1, 1, 1); s2 = _n(t, 'ShaderNodeShaderToRGB'); L(df.outputs[0], s2.inputs[0]); bw = _n(t, 'ShaderNodeRGBToBW'); L(s2.outputs[0], bw.inputs[0]); al = None
    if tex and mode != 'clay':
        im = bpy.data.images.load(tex, check_existing=True); im.colorspace_settings.name = 'Non-Color'; ti = _n(t, 'ShaderNodeTexImage', image=im, interpolation='Linear'); T_ = ti.outputs[0]; al = ti.outputs[1]
        if kind == 'water':
            tc = _n(t, 'ShaderNodeUVMap', uv_map='UV0'); L(tc.outputs[0], ti.inputs[0])
    else: T_ = _vec(t, 'SCALE', (.90, .90, .92), None, 1.0) if mode == 'clay' else _vec(t, 'SCALE', (1, 1, 1), None, 1.0); al = None
    if mode == 'clay' and kind == 'cutout': im = bpy.data.images.load(tex, check_existing=True); ti = _n(t, 'ShaderNodeTexImage', image=im); al = ti.outputs[1]
    col, sh = hexc(d['color']), hexc(d['shade'])
    if mode == 'clay': col, sh = (1, 1, 1), (.70, .70, .76)
    if mode in ('day', 'clay'):
        st = _math(t, 'MULTIPLY', _math(t, 'SUBTRACT', bw.outputs[0], .30), 14, True)
        if kind == 'lamp' and mode == 'day': c = _vec(t, 'MULTIPLY', T_, _mix(t, st, sh, col))
        else: c = _vec(t, 'MULTIPLY', T_, _mix(t, st, sh, col))
        c = _vec(t, 'SCALE', c, None, ao)
        if kind == 'water' and mode == 'day':
            fr = _n(t, 'ShaderNodeFresnel'); fr.inputs[0].default_value = 1.33; c = _mix(t, _math(t, 'MULTIPLY', fr.outputs[0], .75), c, (.80, .92, 1.0))
        cd = _n(t, 'ShaderNodeCameraData'); f = _math(t, 'MULTIPLY', _math(t, 'DIVIDE', _math(t, 'SUBTRACT', cd.outputs['View Distance'], 25), 260, True), .55); c = _mix(t, f, c, DAY_FOG) if mode == 'day' else c
    else:
        amb = NIGHT_AMB; lit = _vec(t, 'MINIMUM', s2.outputs[0], (1.15, 1.08, 1.0)); base = _vec(t, 'ADD', _vec(t, 'SCALE', amb, None, ao), lit); c = _vec(t, 'MULTIPLY', _vec(t, 'MULTIPLY', T_, col), base); on = _math(t, 'MULTIPLY', _math(t, 'SUBTRACT', rn, .45), 30, True); nt = d.get('night', 0)
        if kind == 'window': c = _vec(t, 'ADD', c, _vec(t, 'SCALE', _vec(t, 'MULTIPLY', T_, (1.0, .80, .50)), None, _math(t, 'MULTIPLY', on, .62 * nt)))
        elif kind == 'sign': c = _vec(t, 'ADD', c, _vec(t, 'SCALE', T_, None, _math(t, 'MULTIPLY', on, .62 * nt)))
        elif kind == 'lamp': c = _vec(t, 'ADD', _vec(t, 'SCALE', c, None, .4), _vec(t, 'SCALE', T_, None, _math(t, 'ADD', _math(t, 'MULTIPLY', on, .52 * nt), .05)))
        elif kind == 'water':
            gl = _n(t, 'ShaderNodeBsdfGlossy'); gl.inputs[0].default_value = (1, 1, 1, 1); gl.inputs['Roughness'].default_value = .16
        cd = _n(t, 'ShaderNodeCameraData'); f = _math(t, 'MULTIPLY', _math(t, 'DIVIDE', _math(t, 'SUBTRACT', cd.outputs['View Distance'], 25), 200, True), .5); c = _mix(t, f, c, NIGHT_FOG)
    em = _n(t, 'ShaderNodeEmission'); L(c, em.inputs[0]); fin = em.outputs[0]
    if mode == 'night' and kind == 'water': mx = _n(t, 'ShaderNodeMixShader'); mx.inputs[0].default_value = .55; L(fin, mx.inputs[1]); L(gl.outputs[0], mx.inputs[2]); fin = mx.outputs[0]
    if kind in ('cutout', 'glass') and al is not None or kind == 'glass':
        tr = _n(t, 'ShaderNodeBsdfTransparent'); mx = _n(t, 'ShaderNodeMixShader'); f = _math(t, 'GREATER_THAN', al, .5) if kind == 'cutout' else float(d.get('alpha', .4)) * (.55 if mode == 'night' else 1)
        if isinstance(f, float): mx.inputs[0].default_value = f
        else: L(f, mx.inputs[0])
        L(tr.outputs[0], mx.inputs[1]); L(fin, mx.inputs[2]); fin = mx.outputs[0]; m.surface_render_method = 'BLENDED' if kind == 'glass' else 'DITHERED'
    L(fin, out.inputs[0]); return m


def materials(texdir, mode, names=None):
    return [material(n, d, os.path.join(texdir, d['tex']) if d.get('tex') else None, mode) for n, d in M.MATS.items()]


# ---------------------------------------------------------------- 场景
def world(mode):
    s = bpy.context.scene; w = bpy.data.worlds.new('W'); s.world = w; w.use_nodes = True; t = w.node_tree; t.nodes.clear(); L = t.links.new
    out = _n(t, 'ShaderNodeOutputWorld'); bg = _n(t, 'ShaderNodeBackground'); L(bg.outputs[0], out.inputs[0]); lp = _n(t, 'ShaderNodeLightPath'); tc = _n(t, 'ShaderNodeTexCoord'); sp = _n(t, 'ShaderNodeSeparateXYZ'); L(tc.outputs['Generated'], sp.inputs[0])
    r = _n(t, 'ShaderNodeValToRGB'); L(sp.outputs[2], r.inputs[0]); e = r.color_ramp.elements
    stops = dict(day=[(0, (.86, .94, 1)), (.10, (.76, .89, 1)), (.35, (.50, .75, .97)), (1, (.30, .58, .92))], night=[(0, (.21, .19, .37)), (.10, (.16, .16, .34)), (.35, (.08, .09, .24)), (1, (.045, .055, .17))], clay=[(0, (.86, .88, .92)), (1, (.72, .77, .85))])[mode]
    while len(e) < len(stops): e.new(.5)
    for q, (p, c) in zip(e, stops): q.position = p; q.color = (*c, 1)
    c = r.outputs[0]
    if mode == 'day':                                       # 几朵手绘感的积云
        v = _n(t, 'ShaderNodeVectorMath', operation='DIVIDE'); cm = _n(t, 'ShaderNodeCombineXYZ'); z = _math(t, 'ADD', sp.outputs[2], .22); L(z, cm.inputs[0]); L(z, cm.inputs[1]); cm.inputs[2].default_value = 1; L(tc.outputs['Generated'], v.inputs[0]); L(cm.outputs[0], v.inputs[1]); nz = _n(t, 'ShaderNodeTexNoise'); L(v.outputs[0], nz.inputs['Vector']); nz.inputs['Scale'].default_value = 1.5; nz.inputs['Detail'].default_value = 4; nz.inputs['Roughness'].default_value = .52
        f = _math(t, 'MULTIPLY', _math(t, 'SUBTRACT', nz.outputs[0], .56), 9, True); c = _mix(t, _math(t, 'MULTIPLY', f, .85), c, (.985, .99, 1))
    vis = _mix(t, lp.outputs['Is Camera Ray'], tuple({'day': 0., 'night': 0., 'clay': 0.}[mode] for _ in range(3)), c)
    if mode == 'night': vis = _mix(t, _math(t, 'MAXIMUM', lp.outputs['Is Camera Ray'], lp.outputs['Is Glossy Ray']), (0, 0, 0), c)
    L(vis, bg.inputs[0]); return w


def sun(az=215, el=48, e=3.1416, soft=0.4):
    """az 为太阳所在方位（0 北 90 东）。"""
    l = bpy.data.lights.new('Sun', 'SUN'); l.energy = e; l.angle = math.radians(soft); o = bpy.data.objects.new('Sun', l); bpy.context.scene.collection.objects.link(o); a, b = math.radians(az), math.radians(el)
    d = Vector((math.sin(a) * math.cos(b), math.cos(a) * math.cos(b), math.sin(b))); o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); l.shadow_maximum_resolution = .02 if hasattr(l, 'shadow_maximum_resolution') else 0; return o


def setup(mode, size=(1280, 720), samples=8):
    s = bpy.context.scene; s.render.engine = EE; s.render.resolution_x, s.render.resolution_y = size; s.render.resolution_percentage = 100; s.eevee.taa_render_samples = samples; s.view_settings.view_transform = 'Raw'; s.view_settings.look = 'None'; s.display_settings.display_device = 'sRGB'
    s.render.image_settings.file_format = 'PNG'; s.render.film_transparent = False; s.eevee.use_shadows = True; s.eevee.shadow_ray_count = 1; s.eevee.shadow_step_count = 4; s.render.use_persistent_data = True; s.eevee.use_raytracing = False
    if hasattr(s.eevee, 'light_threshold'): s.eevee.light_threshold = .02
    world(mode); return s


def camera(pos, look, fov=60, name='Cam'):
    c = bpy.data.cameras.new(name); c.sensor_fit = 'HORIZONTAL'; c.angle = math.radians(fov); c.clip_start = .08; c.clip_end = 900; o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o)
    o.location = pos; o.rotation_euler = (Vector(look) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler(); return o


def ortho(pos, look, scale, name='Cam'):
    o = camera(pos, look, 50, name); o.data.type = 'ORTHO'; o.data.ortho_scale = scale; return o


def lamp(pos, color, rng, power=1.0, shadow=False):
    l = bpy.data.lights.new('L', 'POINT'); c = hexc(color); l.color = c; l.energy = 9.0 * rng * power; l.shadow_soft_size = .10; l.use_shadow = shadow; l.use_custom_distance = True; l.cutoff_distance = rng * 1.25; o = bpy.data.objects.new('L', l); o.location = pos; bpy.context.scene.collection.objects.link(o); return o


def shoot(cam, path):
    s = bpy.context.scene; s.camera = cam; s.render.filepath = path; bpy.ops.render.render(write_still=True); return path


def bloom(path, k=.55, th=.80):
    """夜景加一点光晕（只在预览图上）。"""
    from PIL import Image, ImageFilter
    im = Image.open(path).convert('RGB'); a = np.asarray(im, np.float32) / 255; b = np.clip((a.max(2, keepdims=True) - th) / (1 - th), 0, 1) * a; B = Image.fromarray((b * 255).astype(np.uint8)); w = im.size[0] / 1280
    g = sum(np.asarray(B.filter(ImageFilter.GaussianBlur(r * w)), np.float32) / 255 * q for r, q in ((3, .5), (9, .6), (26, .8))); Image.fromarray((np.clip(1 - (1 - a) * (1 - np.clip(g * k, 0, 1)), 0, 1) * 255).astype(np.uint8)).save(path)


def sheet(paths, out, cols=3, w=760, labels=None, q=86):
    from PIL import Image, ImageDraw, ImageFont
    ims = [Image.open(p).convert('RGB') for p in paths]; h = int(w * ims[0].size[1] / ims[0].size[0]); r = math.ceil(len(ims) / cols); S = Image.new('RGB', (cols * w, r * h), '#222'); d = ImageDraw.Draw(S); f = ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', 20)
    for i, im in enumerate(ims):
        p = (i % cols * w, i // cols * h); S.paste(im.resize((w, h), Image.LANCZOS), p)
        if labels: d.text((p[0] + 8, p[1] + 4), str(labels[i]), font=f, fill='#fff', stroke_width=3, stroke_fill='#000')
    S.save(out, quality=q); return out


def from_geo(g, mats, name='Geo', aomap=None, leaf=True):
    """整坨转成一个对象（测试用）。"""
    a = g.arrays(); F = a['F']; ao = a['AO'][F]; col = np.stack([ao, a['WD'][F], np.repeat(a['RN'][:, None], 3, 1), np.ones_like(ao)], -1); V, f, _ = compact(a['V'], F)
    return mesh(name, V, f, a['UV'], a['MI'], a['SM'], col, mats, normals_of(V, f, a['SM'], a['MI'], M.NAMES.index('M_OT_Leaf')) if leaf else None)
