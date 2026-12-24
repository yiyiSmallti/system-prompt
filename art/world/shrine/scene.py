"""bpy 侧：三角面 → 网格对象、预览用两段平涂材质、天空、灯光、相机、渲染。"""
import math
import bpy
import numpy as np

KEY = 'shrine'
LAMPS = []
CYCLES = False                 # preview.py 打开；调部件的小图仍可用 EEVEE
PRE = 'M_shrine_'
# kind, 亮面色, 暗面色（偏冷紫）, 贴图, 夜里发光, 其它
MATS = {
    'moss':   dict(kind='ground', color='#FFFFFF', shade='#97AACC', tex='moss.png', night=0),
    'dirt':   dict(kind='ground', color='#FFFFFF', shade='#AFA2CC', tex='dirt.png', night=0),
    'gravel': dict(kind='ground', color='#FFFFFF', shade='#B2AAD2', tex='gravel.png', night=0),
    'stone':  dict(kind='opaque', color='#FFFFFF', shade='#B0AAD0', tex='stone.png', night=0),
    'rock':   dict(kind='opaque', color='#FFFFFF', shade='#A9A5CE', tex='rock.png', night=0),
    'trim':   dict(kind='opaque', color='#FFFFFF', shade='#B5A6C8', tex='trim.png', night=0),
    'print':  dict(kind='opaque', color='#FFFFFF', shade='#BAAFD4', tex='print.png', night=0),
    'roof':   dict(kind='opaque', color='#FFFFFF', shade='#99A8D2', tex='roof.png', night=0),
    'leaf':   dict(kind='cutout', color='#FFFFFF', shade='#A2ADD6', tex='leaf.png', night=0),
    'water':  dict(kind='water', color='#FFFFFF', shade='#9FB2D8', tex='water.png', night=0),
    'glass':  dict(kind='glass', color='#D4F1FA', shade='#AEBFE6', tex='', night=0, alpha=.42),
    'window': dict(kind='window', color='#FFFFFF', shade='#A89CC8', tex='window.png', night=1.6),
    'lamp':   dict(kind='lamp', color='#FFFFFF', shade='#E8C9B4', tex='lamp.png', night=2.4),
    'glow':   dict(kind='lamp', color='#FFFFFF', shade='#C8D6DE', tex='glow.png', night=2.6),
}
ORDER = list(MATS)


def rgb(h):
    return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))


def to_mesh(name, tri, col=None):
    """tri: {材质: (P, N, UV, C)}，三角面数组 → 焊好点的网格，带 UV0、Col、自定义法线。"""
    mats = [m for m in ORDER if m in tri]
    P = np.concatenate([tri[m][0] for m in mats])
    N = np.concatenate([tri[m][1] for m in mats])
    U = np.concatenate([tri[m][2] for m in mats])
    C = np.concatenate([tri[m][3] for m in mats])
    mi = np.concatenate([np.full(len(tri[m][0]), k) for k, m in enumerate(mats)])
    n = len(P)
    flat = P.reshape(-1, 3)
    _, first, inv = np.unique(np.round(flat * 5000).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    inv = inv.reshape(-1)
    t = inv.reshape(-1, 3)                                  # 焊点后塌成线的碎面去掉
    ok = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])
    if not ok.all():
        return to_mesh(name, {m: tuple(a[ok[mi == k]] for a in tri[m][:4]) for k, m in enumerate(mats)}, col)
    _, ix, cnt = np.unique(np.sort(t, 1), axis=0, return_index=True, return_counts=True)
    if (cnt > 1).any():                                     # 正反两面共用同一组点，有的导入器会当重复面删掉：背面错开半毫米
        dup = np.ones(n, bool)
        dup[ix] = False
        f = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
        Q = P + (dup[:, None] * f / np.maximum(np.linalg.norm(f, axis=1, keepdims=True), 1e-12) * .0008)[:, None]
        return to_mesh(name, {m: (Q[mi == k], *tri[m][1:4]) for k, m in enumerate(mats)}, col)
    V = flat[first]
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V))
    me.vertices.foreach_set('co', V.astype(np.float32).ravel())
    me.loops.add(n * 3)
    me.loops.foreach_set('vertex_index', inv.astype(np.int32))
    me.polygons.add(n)
    me.polygons.foreach_set('loop_start', np.arange(0, n * 3, 3, dtype=np.int32))
    me.polygons.foreach_set('material_index', mi.astype(np.int32))
    me.update(calc_edges=True)
    uv = me.uv_layers.new(name='UVMap')
    uv.data.foreach_set('uv', U.astype(np.float32).ravel())
    at = me.color_attributes.new(name='Col', type='BYTE_COLOR', domain='CORNER')
    c4 = np.ones((n * 3, 4), np.float32)
    c4[:, :3] = np.clip(C.reshape(-1, 3), 0, 1)
    at.data.foreach_set('color_srgb', c4.ravel())
    for m in mats:
        me.materials.append(material(m))
    me.polygons.foreach_set('use_smooth', np.ones(n, bool))
    me.normals_split_custom_set(np.clip(N.reshape(-1, 3), -1, 1).astype(np.float32))
    ob = bpy.data.objects.new(name, me)
    (col or bpy.context.scene.collection).objects.link(ob)
    return ob


def material(m):
    name = PRE + m
    return bpy.data.materials.get(name) or bpy.data.materials.new(name)


# ---------- 预览材质 ----------
FOG = dict(day=('#D6E8F4', 60, 420, .62), night=('#26305C', 40, 300, .55), clay=('#FFFFFF', 1, 2, 0))


def node(t, kind, x=0, **kw):
    n = t.nodes.new(kind)
    n.location = (x, 0)
    for k, v in kw.items():
        if k in n.bl_rna.properties and not isinstance(v, dict):
            setattr(n, k, v)
    return n


def shade_material(m, spec, tex, mode='day', cull=True, nm=None):
    """亮 = color×贴图，暗 = shade×贴图，N·L 硬边（含投影），再乘 Col.R。全部在 gamma 空间算。"""
    mat = nm or material(m)
    mat.use_nodes = True
    t = mat.node_tree
    t.nodes.clear()
    L = t.links.new
    out = node(t, 'ShaderNodeOutputMaterial', 1400)

    def rgbn(c, x=0):
        n = node(t, 'ShaderNodeRGB', x)
        n.outputs[0].default_value = (*c, 1)
        return n.outputs[0]

    def mul(a, b, x=400, f=1., mode_='MULTIPLY'):
        n = node(t, 'ShaderNodeMix', x)
        n.data_type, n.blend_type = 'RGBA', mode_
        n.inputs[0].default_value = f if not hasattr(f, 'links') else 0
        if hasattr(f, 'links'):
            L(f, n.inputs[0])
        L(a, n.inputs[6])
        L(b, n.inputs[7])
        return n.outputs[2]
    alpha = None
    if mode != 'clay' and spec.get('tex'):
        im = node(t, 'ShaderNodeTexImage', -200)
        img = bpy.data.images.load(str(tex / spec['tex']), check_existing=True)
        img.colorspace_settings.name = 'Non-Color'
        im.image = img
        base, alpha = im.outputs[0], im.outputs[1]
    else:
        base = rgbn((1, 1, 1) if mode != 'clay' else (.93, .92, .94))
        if mode == 'clay' and spec.get('tex') and spec['kind'] == 'cutout':
            im = node(t, 'ShaderNodeTexImage', -200)
            im.image = bpy.data.images.load(str(tex / spec['tex']), check_existing=True)
            alpha = im.outputs[1]
    c = rgb(spec['color']) if mode != 'clay' else (1, 1, 1)
    s = rgb(spec['shade']) if mode != 'clay' else (.72, .70, .82)
    at = node(t, 'ShaderNodeVertexColor', -400)
    at.layer_name = 'Col'
    sep = node(t, 'ShaderNodeSeparateColor', -300)
    L(at.outputs[0], sep.inputs[0])
    p = node(t, 'ShaderNodeMath', -200)
    p.operation = 'POWER'
    p.inputs[1].default_value = 1 / 2.2
    L(sep.outputs[0], p.inputs[0])
    ao = p.outputs[0]
    df = node(t, 'ShaderNodeBsdfDiffuse', 0)
    sr = node(t, 'ShaderNodeShaderToRGB', 100)
    L(df.outputs[0], sr.inputs[0])
    if mode in ('day', 'clay'):
        rp = node(t, 'ShaderNodeValToRGB', 200)
        rp.color_ramp.interpolation = 'LINEAR'
        th = .10 if spec['kind'] == 'cutout' else .22
        rp.color_ramp.elements[0].position, rp.color_ramp.elements[1].position = th, th + .05
        L(sr.outputs[0], rp.inputs[0])
        lit = mul(base, rgbn(c))
        drk = mul(base, rgbn(s))
        col = mul(drk, lit, 600, rp.outputs[0], 'MIX')
        if spec['kind'] == 'lamp':
            col = lit
        col = mul(col, comb(t, L, ao), 700)
    else:
        lit = mul(base, rgbn(c))
        amb = mul(lit, rgbn((.24, .30, .56)))
        amb = mul(amb, comb(t, L, ao), 650)
        g = node(t, 'ShaderNodeGamma', 300)
        g.inputs[1].default_value = .62
        L(sr.outputs[0], g.inputs[0])
        ltd = mul(lit, g.outputs[0], 660)
        ltd = mul(ltd, comb(t, L, ao), 670)
        col = mul(amb, ltd, 700, 1., 'ADD')
        if spec['kind'] == 'lamp':
            col = mul(base, rgbn((1, 1, 1)), 700)
        if spec['kind'] == 'window':                     # 按 B 随机亮灯
            pb = node(t, 'ShaderNodeMath', -100)
            pb.operation = 'LESS_THAN'
            pb.inputs[1].default_value = .55 ** 2.2
            L(sep.outputs[2], pb.inputs[0])
            col = mul(col, mul(base, rgbn((1., .84, .60))), 800, pb.outputs[0], 'MIX')
    fc, f0, f1, fm = FOG[mode if mode in FOG else 'day']
    if fm:
        cd = node(t, 'ShaderNodeCameraData', 700)
        mr = node(t, 'ShaderNodeMapRange', 800)
        for i, v in ((1, f0), (2, f1), (3, 0), (4, fm)):
            mr.inputs[i].default_value = v
        L(cd.outputs[1], mr.inputs[0])
        col = mul(col, rgbn(rgb(fc)), 900, mr.outputs[0], 'MIX')
    gm = node(t, 'ShaderNodeGamma', 1000)
    gm.inputs[1].default_value = 2.2
    L(col, gm.inputs[0])
    em = node(t, 'ShaderNodeEmission', 1100)
    L(gm.outputs[0], em.inputs[0])
    sh = em.outputs[0]
    k = spec['kind']
    if k in ('cutout', 'glass') and (alpha is not None or k == 'glass'):
        tr = node(t, 'ShaderNodeBsdfTransparent', 1100)
        mx = node(t, 'ShaderNodeMixShader', 1250)
        if k == 'cutout':
            gt = node(t, 'ShaderNodeMath', 1100)
            gt.operation = 'GREATER_THAN'
            gt.inputs[1].default_value = .5
            L(alpha, gt.inputs[0])
            L(gt.outputs[0], mx.inputs[0])
        else:
            mx.inputs[0].default_value = spec.get('alpha', .5) + .2
        L(tr.outputs[0], mx.inputs[1])
        L(sh, mx.inputs[2])
        sh = mx.outputs[0]
        mat.surface_render_method = 'DITHERED' if k == 'cutout' else 'BLENDED'
    L(sh, out.inputs[0])
    mat.use_backface_culling = cull and k not in ('cutout',)
    mat.use_backface_culling_shadow = False
    return mat


def cy_material(m, spec, tex, mode='day', cull=True, nm=None):
    """Cycles 版两段平涂：表面是白色漫反射（只取受光量），亮面色、暗面色各写一条 AOV，出图时再硬切合成。
    软件光栅渲整座山太慢，光线追踪快得多，树叶镂空和投影也更准。"""
    mat = nm or material(m)
    mat.use_nodes = True
    t = mat.node_tree
    t.nodes.clear()
    L = t.links.new
    k = spec['kind']
    clay = mode == 'clay'

    def math_(op, a, b=None, x=0):
        n = node(t, 'ShaderNodeMath', x)
        n.operation = op
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if hasattr(v, 'links'):
                L(v, n.inputs[i])
            else:
                n.inputs[i].default_value = v
        return n.outputs[0]

    def mul(a, c, fac=None, blend='MULTIPLY'):
        n = node(t, 'ShaderNodeMix', 300)
        n.data_type, n.blend_type = 'RGBA', blend
        n.inputs[0].default_value = 1
        if fac is not None:
            L(fac, n.inputs[0])
        for i, v in ((6, a), (7, c)):
            if hasattr(v, 'links'):
                L(v, n.inputs[i])
            else:
                n.inputs[i].default_value = (*v, 1)
        return n.outputs[2]
    a = None
    base = (.93, .92, .94) if clay else (1, 1, 1)
    if spec.get('tex') and (not clay or k == 'cutout'):
        im = node(t, 'ShaderNodeTexImage', -200)
        im.image = bpy.data.images.load(str(tex / spec['tex']), check_existing=True)
        im.image.colorspace_settings.name = 'Non-Color'
        if not clay:
            base = im.outputs[0]
        if k == 'cutout':
            a = math_('GREATER_THAN', im.outputs[1], .5)
    at = node(t, 'ShaderNodeVertexColor', -400)
    at.layer_name = 'Col'
    sep = node(t, 'ShaderNodeSeparateColor', -300)
    L(at.outputs[0], sep.inputs[0])
    ao = comb(t, L, math_('POWER', sep.outputs[0], 1 / 2.2))
    lit = mul(base, rgb(spec['color']) if not clay else (1, 1, 1))
    drk = mul(base, rgb(spec['shade']) if not clay else (.72, .70, .82))
    if mode == 'night':
        drk = mul(lit, (.24, .30, .56))
        if k == 'lamp':
            drk = base if hasattr(base, 'links') else mul(base, (1, 1, 1))
            lit = mul(drk, (0, 0, 0))
        elif k == 'window':
            on = math_('LESS_THAN', sep.outputs[2], .55 ** 2.2)
            w = mul(base, (1., .84, .60))
            lit, drk = mul(lit, w, on, 'MIX'), mul(drk, w, on, 'MIX')
    elif k == 'lamp' and not clay:
        drk = lit
    if not (mode == 'night' and k == 'lamp'):
        lit, drk = mul(lit, ao), mul(drk, ao)
    fc, f0, f1, fm = FOG[mode if mode in FOG else 'day']
    if fm:
        cd = node(t, 'ShaderNodeCameraData', 500)
        mr = node(t, 'ShaderNodeMapRange', 600)
        for i, v in ((1, f0), (2, f1), (3, 0), (4, fm)):
            mr.inputs[i].default_value = v
        L(cd.outputs[1], mr.inputs[0])
        lit, drk = (mul(c, rgb(fc), mr.outputs[0], 'MIX') for c in (lit, drk))
    lp = node(t, 'ShaderNodeLightPath', -500)
    if k == 'glass':                                          # 每个采样随机决定透不透，平均下来就是半透明
        tc = node(t, 'ShaderNodeTexCoord', -600)
        wn = node(t, 'ShaderNodeTexWhiteNoise', -500)
        L(tc.outputs['Window'], wn.inputs[0])
        a = math_('LESS_THAN', wn.outputs[0], spec.get('alpha', .5) + .15)
        a = math_('MULTIPLY', a, math_('SUBTRACT', 1, lp.outputs['Is Shadow Ray']))
    if k == 'cutout':                                         # 树冠里的叶片互相不投影，免得碎成一片紫斑；往外照样投影
        vo = node(t, 'ShaderNodeTexVoronoi', -700)            # 界线按小块随机错开，不然平卡片上会出现一条直边
        vo.inputs['Scale'].default_value = 3.4
        L(node(t, 'ShaderNodeNewGeometry', -800).outputs['Position'], vo.inputs['Vector'])
        vs = node(t, 'ShaderNodeSeparateColor', -650)
        L(vo.outputs['Color'], vs.inputs[0])
        lim = math_('ADD', math_('MULTIPLY', vs.outputs[0], 4.2), 1.7)
        near = math_('MULTIPLY', lp.outputs['Is Shadow Ray'], math_('LESS_THAN', lp.outputs['Ray Length'], lim))
        a = math_('MULTIPLY', a, math_('SUBTRACT', 1, near))
    if cull and k != 'cutout':
        gm = node(t, 'ShaderNodeNewGeometry', -500)
        f = math_('MAXIMUM', math_('SUBTRACT', 1, gm.outputs['Backfacing']), lp.outputs['Is Shadow Ray'])
        a = f if a is None else math_('MULTIPLY', a, f)
    for name, c in (('lit', lit), ('dark', drk)):
        o = node(t, 'ShaderNodeOutputAOV', 900)
        o.aov_name = name
        L(c if a is None else mul(c, comb(t, L, a)), o.inputs[0])
    df = node(t, 'ShaderNodeBsdfDiffuse', 800)
    df.inputs[0].default_value = (1, 1, 1, 1)
    sh = df.outputs[0]
    if a is not None:
        tr, mx = node(t, 'ShaderNodeBsdfTransparent', 800), node(t, 'ShaderNodeMixShader', 900)
        L(a, mx.inputs[0])
        L(tr.outputs[0], mx.inputs[1])
        L(sh, mx.inputs[2])
        sh = mx.outputs[0]
    L(sh, node(t, 'ShaderNodeOutputMaterial', 1000).inputs[0])
    return mat


def cy_setup(w=1280, h=720, samples=8, threads=0):
    sc = setup(w, h, samples)
    sc.render.engine = 'CYCLES'
    c = sc.cycles
    c.samples, c.use_adaptive_sampling, c.use_denoising = samples, False, False
    c.max_bounces = c.diffuse_bounces = c.glossy_bounces = c.transmission_bounces = 0
    c.transparent_max_bounces = 28
    c.seed = 1
    sc.render.use_persistent_data = True
    if threads:
        sc.render.threads_mode, sc.render.threads = 'FIXED', threads
    v = bpy.context.view_layer
    v.use_pass_diffuse_direct = v.use_pass_environment = v.use_pass_position = v.use_pass_normal = True
    for n in ('lit', 'dark'):
        if n not in [a.name for a in v.aovs]:
            v.aovs.add().name = n
    s = sc.render.image_settings
    if hasattr(s, 'media_type'):
        s.media_type = 'MULTI_LAYER_IMAGE'
    s.file_format, s.color_depth, s.exr_codec = 'OPEN_EXR_MULTILAYER', '16', 'NONE'
    if hasattr(s, 'use_exr_interleave'):
        s.use_exr_interleave = True
    return sc


def read_exr(path):
    """读不压缩的单段多层 EXR：{通道名: 二维数组}。"""
    b = open(path, 'rb').read()
    i, ch, win = 8, [], None

    def s(i):
        j = b.index(b'\0', i)
        return b[i:j].decode(), j + 1
    while b[i]:
        name, i = s(i)
        kind, i = s(i)
        n = int.from_bytes(b[i:i + 4], 'little')
        i += 4
        if name == 'channels':
            j = i
            while b[j]:
                c, j = s(j)
                ch.append((c, int.from_bytes(b[j:j + 4], 'little')))
                j += 16
        elif name == 'dataWindow':
            win = np.frombuffer(b, '<i4', 4, i)
        elif name == 'compression' and b[i]:
            raise ValueError('EXR 有压缩')
        i += n
    i += 1
    w, h = win[2] - win[0] + 1, win[3] - win[1] + 1
    size = [2 if k == 1 else 4 for _, k in ch]
    row = 8 + w * sum(size)
    a = np.frombuffer(b, np.uint8, row * h, i + 8 * h).reshape(h, row)[:, 8:]
    out, o = {}, 0
    for (c, k), z in zip(ch, size):
        out[c] = np.ascontiguousarray(a[:, o:o + w * z]).view({0: '<u4', 1: '<f2', 2: '<f4'}[k]).astype(np.float32)
        o += w * z
    return out


def cy_shoot(path, mode='day'):
    from PIL import Image
    sc = bpy.context.scene
    tmp = str(path) + '.exr'
    sc.render.filepath = tmp
    bpy.ops.render.render(write_still=True)
    e = read_exr(tmp)
    import os
    os.remove(tmp)

    def get(*names):
        for n in names:
            for x, y, z in ('RGB', 'XYZ', 'rgb'):
                k = [c for c in e if c.split('.')[-2:] == [n, x] or c.endswith(n + '.' + x)]
                if k:
                    pre = k[0][:-1]
                    return np.stack([e[pre + x], e[pre + y], e[pre + z]], -1)
        raise KeyError((names, sorted(e)))
    lit, drk = get('lit'), get('dark')
    d = np.maximum(get('Diffuse Direct', 'DiffDir'), 0)
    from scipy.ndimage import maximum_filter
    env = np.maximum(get('Environment', 'Env'), 0)
    big = maximum_filter(env, (5, 5, 1))                                   # 轮廓像素里天空只占一部分，按占比混，不然会镶一圈白点
    cov = np.where(lit.max(-1) > 1e-3, np.clip(env.max(-1) / np.maximum(big.max(-1), 1e-6), 0, 1), 0)[..., None]
    env = np.where(lit.max(-1, keepdims=True) > 1e-3, cov * big ** (1 / 2.2), env ** (1 / 2.2))
    d = d / np.maximum(1 - cov, .1)
    if mode == 'night':
        out = np.clip(drk + lit * (d ** .62 + lamp_light(get('Position'), get('Normal'))), 0, 1.2)
        from scipy.ndimage import gaussian_filter
        hot = np.clip(out.max(-1, keepdims=True) - .80, 0, 1) * out          # 灯芯外一圈柔光
        k = out.shape[1] / 1280
        out = out + sum(gaussian_filter(hot, (s * k, s * k, 0)) * a for s, a in ((5, .55), (18, .8), (48, .7)))
    else:
        f = np.clip((d[..., :1] - .20) / .06, 0, 1)
        out = drk + (lit - drk) * f * f * (3 - 2 * f)
    out = out + env
    Image.fromarray((np.clip(out, 0, 1) * 255 + .5).astype(np.uint8)).save(path, quality=92, subsampling=0)


def lamp_light(P, N):
    """夜里的点光：不投影、按距离收尾，和游戏里的小范围点光一个意思。"""
    out = np.zeros_like(P)
    ok = np.abs(N).sum(-1) > .1
    p, n = P[ok], N[ok]
    n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)
    acc = np.zeros_like(p)
    for q, c, r, k in LAMPS:
        v = np.asarray(q, np.float32) - p
        d2 = (v * v).sum(1)
        R = r * 1.45
        i = np.where(d2 < R * R)[0]
        if not len(i):
            continue
        d = np.sqrt(d2[i])
        t = d / R
        a = np.clip(1 - t ** 4, 0, 1) ** 2 / (1 + 9 * t * t)
        nl = np.clip((v[i] * n[i]).sum(1) / np.maximum(d, .05) * .8 + .2, 0, 1)
        acc[i] += (a * nl)[:, None] * np.array(rgb(c), np.float32) * 1.5
    out[ok] = acc * 1.15 / (1 + .8 * acc.max(1, keepdims=True))      # 按最亮的通道压，灯下不发白、保住暖色
    return out


def comb(t, L, v):
    n = node(t, 'ShaderNodeCombineColor', 500)
    for i in range(3):
        L(v, n.inputs[i])
    return n.outputs[0]


def plain(name, color, shade, mode='day', kind='opaque', cull=False):
    """占位物用的纯色材质。"""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    return (cy_material if CYCLES else shade_material)(name, dict(kind=kind, color=color, shade=shade, tex=''), None, mode, cull, m)


# ---------- 天空、灯、渲染 ----------
def world(mode='day'):
    w = bpy.data.worlds.get('W') or bpy.data.worlds.new('W')
    bpy.context.scene.world = w
    w.use_nodes = True
    t = w.node_tree
    t.nodes.clear()
    L = t.links.new
    out = node(t, 'ShaderNodeOutputWorld', 900)
    bg = node(t, 'ShaderNodeBackground', 800)
    lp = node(t, 'ShaderNodeLightPath', 500)                # 天空只给相机看，不照亮物体，明暗才分得开
    L(lp.outputs[0], bg.inputs[1])
    if mode == 'clay':
        bg.inputs[0].default_value = (.80, .84, .92, 1)
        L(bg.outputs[0], out.inputs[0])
        return
    tc = node(t, 'ShaderNodeTexCoord', -400)
    sp = node(t, 'ShaderNodeSeparateXYZ', -200)
    L(tc.outputs[0], sp.inputs[0])
    rp = node(t, 'ShaderNodeValToRGB', 0)
    e = rp.color_ramp.elements
    lin = lambda h: tuple(v ** 2.2 for v in rgb(h)) + (1,)
    stops = [(0., '#CFE6F5'), (.06, '#BFE0F5'), (.22, '#93C8F0'), (.55, '#5FA6E4')] if mode == 'day' else [(0., '#3C4A86'), (.10, '#2C3870'), (.35, '#1B2452'), (.7, '#121A40')]
    e[0].position, e[0].color = stops[0][0], lin(stops[0][1])
    e[1].position, e[1].color = stops[1][0], lin(stops[1][1])
    for p, c in stops[2:]:
        k = e.new(p)
        k.color = lin(c)
    L(sp.outputs[2], rp.inputs[0])
    col = rp.outputs[0]
    ns = node(t, 'ShaderNodeTexNoise', -100)                # 大块的卡通云
    mp = node(t, 'ShaderNodeMapping', -300)
    mp.inputs['Scale'].default_value = (1.7, 1.7, 5.2)
    L(tc.outputs[0], mp.inputs[0])
    L(mp.outputs[0], ns.inputs[0])
    ns.inputs['Scale'].default_value, ns.inputs['Detail'].default_value = 1.9, 4
    cr = node(t, 'ShaderNodeValToRGB', 100)
    cr.color_ramp.elements[0].position, cr.color_ramp.elements[1].position = .575, .60
    L(ns.outputs[0], cr.inputs[0])
    m2 = node(t, 'ShaderNodeMapRange', 100)
    for i, v in ((1, .02), (2, .12), (3, 0), (4, .9 if mode == 'day' else .16)):
        m2.inputs[i].default_value = v
    L(sp.outputs[2], m2.inputs[0])
    ml = node(t, 'ShaderNodeMath', 200)
    ml.operation = 'MULTIPLY'
    L(cr.outputs[0], ml.inputs[0])
    L(m2.outputs[0], ml.inputs[1])
    mx = node(t, 'ShaderNodeMix', 400)
    mx.data_type = 'RGBA'
    L(ml.outputs[0], mx.inputs[0])
    L(col, mx.inputs[6])
    mx.inputs[7].default_value = (1, 1, 1, 1) if mode == 'day' else (.42, .48, .75, 1)
    L(mx.outputs[2], bg.inputs[0])
    L(bg.outputs[0], out.inputs[0])


def lights(mode='day', lamps=(), sun=(-38, 0, 24)):
    for o in [o for o in bpy.data.objects if o.type == 'LIGHT']:
        bpy.data.objects.remove(o)
    if mode in ('day', 'clay'):
        s = bpy.data.lights.new('Sun', 'SUN')
        s.energy, s.angle = math.pi if CYCLES else 3.2, .004
        o = bpy.data.objects.new('Sun', s)
        o.rotation_euler = [math.radians(a) for a in (47, 0, -28)]       # 从西南方照过来
        bpy.context.scene.collection.objects.link(o)
    else:
        s = bpy.data.lights.new('Moon', 'SUN')
        s.energy, s.color = .10, (.55, .68, 1.)
        s.use_shadow = False
        o = bpy.data.objects.new('Moon', s)
        o.rotation_euler = [math.radians(a) for a in (40, 0, 30)]
        bpy.context.scene.collection.objects.link(o)
        LAMPS[:] = lamps
        for p, c, r, k in (() if CYCLES else lamps):
            l = bpy.data.lights.new('L', 'POINT')
            l.energy, l.color = 2.4 * r * r, tuple(v ** 2.2 for v in rgb(c))
            l.shadow_soft_size, l.use_shadow = .25, False
            l.use_custom_distance, l.cutoff_distance = True, r * 2.0
            o = bpy.data.objects.new('L', l)
            o.location = p
            bpy.context.scene.collection.objects.link(o)


def setup(w=1280, h=720, samples=8):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE'
    sc.eevee.taa_render_samples = samples
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
    sc.view_settings.view_transform = 'Standard'
    sc.render.image_settings.file_format = 'JPEG'
    sc.render.image_settings.quality = 90
    sc.eevee.use_shadows = True
    sc.render.film_transparent = False
    if hasattr(sc.eevee, 'shadow_pool_size'):
        sc.eevee.shadow_pool_size = '1024'
    if sc.camera is None:
        c = bpy.data.cameras.new('Cam')
        c.clip_start, c.clip_end = .05, 3000
        o = bpy.data.objects.new('Cam', c)
        sc.collection.objects.link(o)
        sc.camera = o
    return sc


def look(eye, target, fov=62, ortho=None):
    """fov = 水平视角（度）。"""
    from mathutils import Vector
    o = bpy.context.scene.camera
    e, t = Vector(eye), Vector(target)
    o.location = e
    o.rotation_euler = (t - e).to_track_quat('-Z', 'Y').to_euler()
    c = o.data
    c.type = 'ORTHO' if ortho else 'PERSP'
    if ortho:
        c.ortho_scale = ortho
    else:
        c.sensor_width = 36
        c.lens = 18 / math.tan(math.radians(fov) / 2)


def shoot(path):
    sc = bpy.context.scene
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def sheet(paths, out, cols=2, w=800, labels=None):
    """拼联系表。"""
    from PIL import Image, ImageDraw
    from paint import font
    ims = [Image.open(p).convert('RGB') for p in paths]
    h = round(w * ims[0].height / ims[0].width)
    rows = math.ceil(len(ims) / cols)
    S = Image.new('RGB', (cols * w, rows * h), '#222')
    d = ImageDraw.Draw(S)
    for i, im in enumerate(ims):
        x, y = i % cols * w, i // cols * h
        S.paste(im.resize((w, h), Image.LANCZOS), (x, y))
        if labels:
            d.rectangle([x, y, x + 14 + 11 * len(labels[i]), y + 22], fill='#000')
            d.text((x + 6, y + 11), labels[i], '#FFF', font(14, 'Sans'), anchor='lm')
    S.save(out, quality=86)
