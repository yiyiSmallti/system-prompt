"""预览渲染：Cycles 只算光照遮挡（白色漫反射），颜色走 AOV，最后在 numpy 里按两段平涂合成。没有 GPU 时比 EEVEE 快一个量级。"""
import bpy, math, os, struct
import numpy as np
from mathutils import Matrix, Vector
import mat as M
from bl import _n, _math, _vec, _mix, hexc, camera, ortho, sheet, mesh, from_geo, compact, normals_of

DAY_FOG, NIGHT_FOG = (.80, .90, 1.0), (.105, .11, .25)
NIGHT_AMB = np.array([.245, .262, .47], np.float32)


# ---------------------------------------------------------------- 读未压缩的多层 EXR
def read_exr(path):
    b = open(path, 'rb').read(); p = 8; at = {}
    def cstr(p): e = b.index(b'\0', p); return b[p:e].decode(), e + 1
    while b[p]:
        n, p = cstr(p); t, p = cstr(p); s = struct.unpack_from('<i', b, p)[0]; p += 4; at[n] = b[p:p + s]; p += s
    p += 1; x0, y0, x1, y1 = struct.unpack('<4i', at['dataWindow']); W, H = x1 - x0 + 1, y1 - y0 + 1; assert at['compression'][0] == 0, 'EXR 要不压缩'
    ch = []; q = 0; c = at['channels']
    while c[q]: e = c.index(b'\0', q); nm = c[q:e].decode(); ty = struct.unpack_from('<i', c, e + 1)[0]; ch.append((nm, {1: 2, 2: 4, 0: 4}[ty])); q = e + 1 + 16
    row = sum(k for _, k in ch) * W; off = np.frombuffer(b, '<u8', H, p); raw = np.frombuffer(b, np.uint8); out = {n: np.empty((H, W), np.float32) for n, _ in ch}
    for o in off:
        y = struct.unpack_from('<i', b, int(o))[0] - y0; s = int(o) + 8
        for n, k in ch: out[n][y] = np.frombuffer(b, '<f2' if k == 2 else '<f4', W, s); s += W * k
    return out


# ---------------------------------------------------------------- 材质：漫反射算光，AOV 出颜色
SINGLE = bool(os.environ.get('OLDTOWN_SINGLE'))                    # 只画正面，和游戏里一样，专门用来找洞


def material(name, d, tex, mode, clip=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); L = t.links.new; out = _n(t, 'ShaderNodeOutputMaterial'); kind = d['kind']
    at = _n(t, 'ShaderNodeAttribute', attribute_name='Col', attribute_type='GEOMETRY'); g = _n(t, 'ShaderNodeGamma'); L(at.outputs['Color'], g.inputs[0]); g.inputs[1].default_value = 1 / 2.2; sp = _n(t, 'ShaderNodeSeparateColor'); L(g.outputs[0], sp.inputs[0]); ao, rn = sp.outputs[0], sp.outputs[2]; al = None
    if tex and (mode != 'clay' or kind == 'cutout'): im = bpy.data.images.load(tex, check_existing=True); im.colorspace_settings.name = 'Non-Color'; ti = _n(t, 'ShaderNodeTexImage', image=im); T_, al = ti.outputs[0], ti.outputs[1]
    if mode == 'clay' or not tex: T_ = _vec(t, 'SCALE', (.93, .93, .95), None, 1.)
    col, sh = (hexc(d['color']), hexc(d['shade'])) if mode != 'clay' else ((1, 1, 1), (.66, .67, .75)); nt = d.get('night', 0) if mode == 'night' else 0
    a = _vec(t, 'SCALE', _vec(t, 'MULTIPLY', T_, col), None, ao); b = _vec(t, 'SCALE', _vec(t, 'MULTIPLY', T_, sh), None, ao); cd = _n(t, 'ShaderNodeCameraData'); vd = cd.outputs['View Distance']; e = None
    if mode == 'day': f = _math(t, 'MULTIPLY', _math(t, 'DIVIDE', _math(t, 'SUBTRACT', vd, 28), 260, True), .5); a, b = _mix(t, f, a, DAY_FOG), _mix(t, f, b, DAY_FOG)
    if nt:
        on = _math(t, 'MULTIPLY', _math(t, 'SUBTRACT', rn, .45), 30, True)
        if kind == 'window': e = _vec(t, 'SCALE', _vec(t, 'MULTIPLY', T_, (1.0, .80, .50)), None, _math(t, 'MULTIPLY', on, .62 * nt))
        elif kind == 'sign': e = _vec(t, 'SCALE', T_, None, _math(t, 'MULTIPLY', on, .60 * nt))
        elif kind == 'lamp': e = _vec(t, 'SCALE', T_, None, _math(t, 'ADD', _math(t, 'MULTIPLY', on, .50 * nt), .05))
    df = _n(t, 'ShaderNodeBsdfDiffuse'); df.inputs[0].default_value = (1, 1, 1, 1); fin = df.outputs[0]; k = None
    if kind == 'cutout': k = _math(t, 'GREATER_THAN', al, .5)
    elif kind == 'glass': k = _math(t, 'MULTIPLY', 0., 1.)
    if clip is not None: gp = _n(t, 'ShaderNodeNewGeometry'); sx = _n(t, 'ShaderNodeSeparateXYZ'); L(gp.outputs['Position'], sx.inputs[0]); cl = _math(t, 'GREATER_THAN', sx.outputs[2], clip); k = _math(t, 'MULTIPLY', k, cl) if k is not None else cl
    if SINGLE: gb = _n(t, 'ShaderNodeNewGeometry'); fr = _math(t, 'SUBTRACT', 1., gb.outputs['Backfacing']); k = _math(t, 'MULTIPLY', k, fr) if k is not None else fr
    if k is not None: tr = _n(t, 'ShaderNodeBsdfTransparent'); mx = _n(t, 'ShaderNodeMixShader'); L(k, mx.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(fin, mx.inputs[2]); fin = mx.outputs[0]
    L(fin, out.inputs[0]); wt = _math(t, 'ADD', 0. if kind != 'water' else 1., 0.)
    for nm, v, s in (('cA', a, 0), ('cB', b, 0), ('cE', e, 0), ('fD', _math(t, 'MULTIPLY', vd, .01), 1), ('fW', wt, 1)):
        if v is None: continue
        o = _n(t, 'ShaderNodeOutputAOV', aov_name=nm)
        if k is not None: kk = k if kind != 'glass' else float(d.get('alpha', .4)) * (.12 if mode == 'night' else .32); v = _math(t, 'MULTIPLY', v, kk) if s else _vec(t, 'SCALE', v, None, kk)
        if kind == 'glass' and nm in ('fD', 'fW'): continue
        L(v, o.inputs[1 if s else 0])
    return m


def materials(texdir, mode, clip=None): return [material(n, d, os.path.join(texdir, d['tex']) if d.get('tex') else None, mode, clip) for n, d in M.MATS.items()]


def setup(mode, size=(1280, 720), ss=2, spp=2):
    s = bpy.context.scene; s.render.engine = 'CYCLES'; c = s.cycles; c.device = 'CPU'; c.samples = spp; c.use_adaptive_sampling = False; c.max_bounces = 0; c.diffuse_bounces = 0; c.transparent_max_bounces = 12; c.caustics_reflective = c.caustics_refractive = False; c.use_denoising = mode == 'night'; c.seed = 3; c.pixel_filter_type = 'BOX'; c.filter_width = 1.; c.use_light_tree = True
    if mode == 'night': c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.denoising_prefilter = 'FAST'; c.denoising_quality = 'FAST'
    r = s.render; r.resolution_x, r.resolution_y = int(size[0] * ss), int(size[1] * ss); r.resolution_percentage = 100; r.film_transparent = True; r.use_persistent_data = True; r.image_settings.media_type = 'MULTI_LAYER_IMAGE'; r.image_settings.file_format = 'OPEN_EXR_MULTILAYER'; r.image_settings.color_depth = '16'; r.image_settings.exr_codec = 'NONE'; r.image_settings.use_exr_interleave = True
    s.view_settings.view_transform = 'Raw'; vl = s.view_layers[0]
    for n, ty in (('cA', 'COLOR'), ('cB', 'COLOR'), ('cE', 'COLOR'), ('fD', 'VALUE'), ('fW', 'VALUE')): a = vl.aovs.add(); a.name = n; a.type = ty
    w = bpy.data.worlds.new('W'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0, 0, 0, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0; s['mode'] = mode; s['ss'] = ss; return s


def sun(az=205, el=46): l = bpy.data.lights.new('Sun', 'SUN'); l.energy = math.pi; l.angle = 0; o = bpy.data.objects.new('Sun', l); bpy.context.scene.collection.objects.link(o); a, b = math.radians(az), math.radians(el); o.rotation_euler = Vector((math.sin(a) * math.cos(b), math.cos(a) * math.cos(b), math.sin(b))).to_track_quat('Z', 'Y').to_euler(); return o


def lamp(p, color, rng, power=1., size=.12):
    """夜灯。强度按“半径处大约 0.25”折算。"""
    l = bpy.data.lights.new('L', 'POINT'); l.color = hexc(color); l.energy = 4 * math.pi * math.pi * .60 * (rng * .42) ** 2 * power; l.shadow_soft_size = size; o = bpy.data.objects.new('L', l); o.location = p; bpy.context.scene.collection.objects.link(o); return o


# ---------------------------------------------------------------- 天空
def _vnoise(x, y, seed):
    r = np.random.default_rng(seed).random((64, 64)); xi, yi = np.floor(x).astype(int), np.floor(y).astype(int); fx, fy = x - xi, y - yi; fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy); q = lambda a, b: r[a % 64, b % 64]
    return (q(xi, yi) * (1 - fx) + q(xi + 1, yi) * fx) * (1 - fy) + (q(xi, yi + 1) * (1 - fx) + q(xi + 1, yi + 1) * fx) * fy


def sky(cam, W, H, mode):
    if cam.data.type == 'ORTHO': return np.broadcast_to(np.array([.80, .88, .95] if mode != 'night' else [.06, .07, .17], np.float32), (H, W, 3)).copy()
    tx = math.tan(cam.data.angle / 2); X, Y = np.meshgrid((np.arange(W) + .5) / W * 2 - 1, 1 - (np.arange(H) + .5) / H * 2); d = np.stack([X * tx, Y * tx * H / W, -np.ones_like(X)], -1); d /= np.linalg.norm(d, axis=2)[..., None]; d = d @ np.array(cam.matrix_world.to_3x3()).T; z = d[..., 2]
    st = dict(day=[(-.2, (.90, .96, 1)), (.0, (.88, .95, 1)), (.12, (.72, .87, 1)), (.38, (.47, .73, .97)), (1, (.27, .55, .92))], night=[(-.2, (.25, .22, .40)), (0, (.25, .22, .40)), (.14, (.17, .165, .35)), (.4, (.085, .095, .25)), (1, (.045, .055, .17))], clay=[(-.2, (.90, .92, .95)), (1, (.78, .83, .9))])[mode]
    c = np.stack([np.interp(z, [p for p, _ in st], [q[k] for _, q in st]) for k in range(3)], -1); k = np.maximum(z, 0) + .20; u, v = d[..., 0] / k, d[..., 1] / k
    if mode == 'day':
        n = sum(_vnoise(u * f + 9 * f, v * f + 5 * f, 11 + i) * a for i, (f, a) in enumerate(((.9, .5), (1.9, .27), (4.1, .14), (8.6, .09)))); f = np.clip((n - .53) * 11, 0, 1) * np.clip((z + .02) * 14, 0, 1); f = f * f * (3 - 2 * f); sh = np.clip((n - .60) * 7, 0, 1); cl = np.stack([1. - .10 * sh, 1. - .06 * sh, 1. - .015 * sh], -1); c = c * (1 - f[..., None] * .92) + cl * f[..., None] * .92
    if mode == 'night':
        r = np.random.default_rng(4); a, b = np.floor(u * 34).astype(int), np.floor(v * 34).astype(int); h = ((a * 73856093) ^ (b * 19349663)) & 1023; fu, fv = u * 34 - a - .5, v * 34 - b - .5; s = (h < 22) * np.clip(1 - (fu ** 2 + fv ** 2) * 60, 0, 1) * np.clip(z * 6, 0, 1); c = c + s[..., None] * np.array([.8, .85, 1.])
    return c.astype(np.float32)


def shoot(cam, path, size=None, tmp=None, refl=None):
    """渲一张并合成。refl 为镜像相机渲出的水面倒影（同尺寸 RGB）。"""
    from PIL import Image
    s = bpy.context.scene; s.camera = cam; mode = s['mode']; ss = int(s['ss']); tmp = tmp or path + '.exr'; s.render.filepath = tmp; bpy.ops.render.render(write_still=True); tmp = tmp if os.path.exists(tmp) else tmp + '.exr'; e = read_exr(tmp); os.remove(tmp)
    ly = lambda n, c: next(v for k, v in e.items() if k.endswith(f'{n}.{c}')); rgb = lambda n: np.stack([ly(n, c) for c in 'RGB'], -1)
    A, B = rgb('cA'), rgb('cB'); lt = rgb('Combined'); al = np.clip(ly('Combined', 'A'), 0, 1)[..., None]; wt = next(v for k, v in e.items() if '.fW.' in k or k.endswith('fW.X') or k.endswith('fW.V'))[..., None]; H, W = al.shape[:2]
    if mode == 'night':
        pk = lt.max(2, keepdims=True); lt = lt / (pk + .62) * 1.22; am = 1 - .72 * np.clip(pk / (pk + .62), 0, 1); D = next(v for k, v in e.items() if '.fD.' in k)[..., None] * 100; f = np.clip((D - 25) / 200, 0, 1) * .45; E = rgb('cE'); c = A * (NIGHT_AMB * am + lt) + E * (1 - A * .35); c = c * (1 - f) + np.array(NIGHT_FOG) * f * al
        if refl is not None: c = c * (1 - wt * .62) + refl * wt * .72
    else:
        st = np.clip((lt.mean(2, keepdims=True) - .26) * 12 + .5, 0, 1); c = B + (A - B) * st
        if refl is not None: c = c * (1 - wt * .30) + refl * wt * .30
    c = c + sky(cam, W, H, mode) * (1 - al); c = np.clip(c, 0, 1)
    if ss > 1: c = c.reshape(H // ss, ss, W // ss, ss, 3).mean((1, 3))
    if path is None: return c
    if mode == 'night': c = glow(c)
    Image.fromarray((c * 255 + .5).astype(np.uint8)).save(path, quality=92); return path


def glow(a, k=.55, th=.80):
    from PIL import Image, ImageFilter
    b = np.clip((a.max(2, keepdims=True) - th) / (1 - th), 0, 1) * a; B = Image.fromarray((b * 255).astype(np.uint8)); w = a.shape[1] / 1280; g = sum(np.asarray(B.filter(ImageFilter.GaussianBlur(r * w)), np.float32) / 255 * q for r, q in ((3, .5), (9, .6), (26, .8))); return np.clip(1 - (1 - a) * (1 - np.clip(g * k, 0, 1)), 0, 1)


def mirror_cam(cam, z):
    """关于水面 z 的镜像相机（左右翻转后仍是合法相机）。"""
    o = bpy.data.objects.new('Mir', cam.data); bpy.context.scene.collection.objects.link(o); S = Matrix.Diagonal((1, 1, -1, 1)); S[2][3] = 2 * z; o.matrix_world = S @ cam.matrix_world @ Matrix.Diagonal((-1, 1, 1, 1)); return o
