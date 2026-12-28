"""预览渲染：两段平涂（N·L 硬边分亮暗，再乘顶点色 R），和游戏里的算法一致。CPU 上用 Cycles 只算自发光，不算光照。
背面按 Unity 的习惯剔除；漏空的地方会露出洋红底色，方便发现破面。"""
import math, sys, json
from pathlib import Path
import numpy as np
import bpy
from mathutils import Vector, Matrix
from spec import *

HOLE = (1.0, .0, .75)


def hexrgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


class Nodes:
    """节点搭起来啰嗦，包一层。"""
    def __init__(s, tree):
        s.t = tree
        tree.nodes.clear()

    def new(s, kind, **k):
        n = s.t.nodes.new(kind)
        for a, v in k.items():
            setattr(n, a, v)
        return n

    def put(s, sock, v):
        if hasattr(v, 'links') or isinstance(v, bpy.types.NodeSocket):
            s.t.links.new(v, sock)
        elif v is not None:
            sock.default_value = v

    def math(s, op, a, b=None, c=None, clamp=False):
        n = s.new('ShaderNodeMath', operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)):
            if v is not None:
                s.put(n.inputs[i], v)
        return n.outputs[0]

    def vec(s, op, a, b=None, c=None):
        n = s.new('ShaderNodeVectorMath', operation=op)
        for i, v in enumerate((a, b, c)):
            if v is not None:
                if op == 'SCALE' and i == 1:
                    s.put(n.inputs['Scale'], v)
                else:
                    s.put(n.inputs[i], v)
        return n.outputs['Value' if op in ('DOT_PRODUCT', 'LENGTH', 'DISTANCE') else 'Vector']

    def mix(s, f, a, b):
        n = s.new('ShaderNodeMix', data_type='VECTOR')
        s.put(n.inputs[0], f)
        s.put(n.inputs[4], a)
        s.put(n.inputs[5], b)
        return n.outputs[1]


def shade(mat, d, sun, night=None, clay=False, patches=False):
    mat.use_nodes = True
    n = Nodes(mat.node_tree)
    out = n.new('ShaderNodeOutputMaterial')
    geo = n.new('ShaderNodeNewGeometry')
    kind = d['kind']
    tex, alpha = (1.0, 1.0, 1.0), None
    if d.get('tex') and not (clay and kind != 'cutout'):
        im = bpy.data.images.load(str(TEX / d['tex']), check_existing=True)
        im.colorspace_settings.name = 'Non-Color'
        im.alpha_mode = 'CHANNEL_PACKED'
        t = n.new('ShaderNodeTexImage', image=im, interpolation='Linear')
        tex, alpha = t.outputs['Color'], t.outputs['Alpha']
        if clay:
            tex = (1.0, 1.0, 1.0)
    col, dark = hexrgb(d['color']), hexrgb(d['shade'])
    if clay:
        col, dark = (.93, .92, .95), (.74, .73, .82)
        if kind == 'opaque' and mat.name == 'M_View':
            dark = col
    vc = n.new('ShaderNodeVertexColor', layer_name='Col')
    sep = n.new('ShaderNodeSeparateColor')
    n.put(sep.inputs[0], vc.outputs['Color'])
    ao = n.math('POWER', sep.outputs[0], 1 / 2.2)
    flat = kind in ('lamp',) or mat.name == 'M_View'
    base = n.vec('MULTIPLY', tex, col)
    if flat:
        c = base
        ndl = None
    else:
        ndl = n.vec('DOT_PRODUCT', geo.outputs['Normal'], tuple(sun))
        lit = n.new('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP')
        n.put(lit.inputs[0], ndl)
        lit.inputs[1].default_value, lit.inputs[2].default_value = .04, .10
        f = lit.outputs[0]
        if patches:                                                     # 游戏里太阳有实时投影，这里用射线模拟
            ray = n.new('ShaderNodeRaycast')
            n.put(ray.inputs['Position'], n.vec('ADD', geo.outputs['Position'], n.vec('SCALE', geo.outputs['Normal'], .004)))
            ray.inputs['Direction'].default_value = tuple(sun)
            ray.inputs['Length'].default_value = 12.0
            f = n.math('MULTIPLY', f, n.math('SUBTRACT', 1.0, ray.outputs['Is Hit']))
        c = n.vec('SCALE', n.mix(f, n.vec('MULTIPLY', tex, dark), base), ao)
    if night is not None:
        amb = night['ambient']
        if kind in ('lamp', 'sign', 'window'):
            c = n.vec('SCALE', base, min(1.25, .35 + .5 * d['night']))
        elif mat.name == 'M_View':
            c = n.vec('MULTIPLY', base, (.10, .13, .30))
        else:
            light = amb
            for p, lc, rg in night['lamps']:
                v = n.vec('SUBTRACT', p, geo.outputs['Position'])
                L = n.vec('LENGTH', v)
                k = n.math('SUBTRACT', 1.0, n.math('DIVIDE', L, rg), clamp=True)
                w = n.math('MULTIPLY', n.vec('DOT_PRODUCT', geo.outputs['Normal'], n.vec('NORMALIZE', v)), .5)
                k = n.math('MULTIPLY', n.math('MULTIPLY', k, k), n.math('ADD', w, .5))
                light = n.vec('ADD', light, n.vec('SCALE', lc, n.math('MULTIPLY', k, night['gain'])))
            light = n.vec('MINIMUM', light, (1.0, .97, .92))
            c = n.vec('SCALE', n.vec('MULTIPLY', base, light), ao)
    em = n.new('ShaderNodeEmission')
    n.put(em.inputs['Color'], c)
    clear = n.new('ShaderNodeBsdfTransparent')
    if kind == 'glass':
        mx = n.new('ShaderNodeMixShader')
        mx.inputs[0].default_value = d.get('alpha', .2) if night is None else d.get('alpha', .2) * .6
        n.t.links.new(clear.outputs[0], mx.inputs[1])
        n.t.links.new(em.outputs[0], mx.inputs[2])
        n.t.links.new(mx.outputs[0], out.inputs[0])
        return
    vis = n.math('SUBTRACT', 1.0, geo.outputs['Backfacing'])
    if kind == 'cutout':
        vis = n.math('MULTIPLY', vis, n.math('GREATER_THAN', alpha, .5))
    mx = n.new('ShaderNodeMixShader')
    n.put(mx.inputs[0], vis)
    n.t.links.new(clear.outputs[0], mx.inputs[1])
    n.t.links.new(em.outputs[0], mx.inputs[2])
    n.t.links.new(mx.outputs[0], out.inputs[0])


def setup(size=(1280, 720), spp=16):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    c = sc.cycles
    c.device, c.samples, c.use_denoising, c.use_adaptive_sampling = 'CPU', spp, False, False
    c.max_bounces, c.transparent_max_bounces = 0, 24
    c.min_transparent_bounces = 24                                      # 默认会随机掐断透明光线，玻璃后面全是噪点
    c.pixel_filter_type, c.filter_width = 'BLACKMAN_HARRIS', 1.4
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = *size, 100
    sc.view_settings.view_transform, sc.view_settings.look, sc.view_settings.gamma, sc.view_settings.exposure = 'Raw', 'None', 1, 0
    sc.display_settings.display_device = 'sRGB'
    sc.render.image_settings.file_format = 'PNG'
    sc.render.use_persistent_data = True
    w = sc.world or bpy.data.worlds.new('World')
    sc.world = w
    w.use_nodes = True
    n = Nodes(w.node_tree)
    bg = n.new('ShaderNodeBackground')
    bg.inputs[0].default_value = (*HOLE, 1)
    n.t.links.new(bg.outputs[0], n.new('ShaderNodeOutputWorld').inputs[0])
    if not sc.camera:
        cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam'))
        sc.collection.objects.link(cam)
        sc.camera = cam
    return sc


def style(sun=(.35, .62, .70), night=None, clay=False, patches=False):
    v = Vector(sun).normalized()
    for m in bpy.data.materials:
        if m.name in MATS:
            shade(m, MATS[m.name], v, night, clay, patches)


def look(cam, pos, at, fov=70):
    d = Vector(at) - Vector(pos)
    q = d.to_track_quat('-Z', 'Y')
    cam.matrix_world = Matrix.Translation(pos) @ q.to_matrix().to_4x4()
    cam.data.type = 'PERSP'
    cam.data.angle = math.radians(fov)
    cam.data.clip_start, cam.data.clip_end = .02, 200


def shot(path, pos, at, fov=70, ortho=None, bg=None):
    sc = bpy.context.scene
    look(sc.camera, pos, at, fov)
    if ortho:
        sc.camera.data.type = 'ORTHO'
        sc.camera.data.ortho_scale = ortho
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    from PIL import Image
    a = np.asarray(Image.open(path).convert('RGB')).astype(int)          # 数一数露出来的洋红，有就是破面或者漏空
    m = (abs(a[..., 0] - 255) < 26) & (a[..., 1] < 40) & (abs(a[..., 2] - 191) < 26)
    if bg:                                                              # 俯视图本来就看得见房子外面，换成底色
        far = np.linalg.norm(a - np.array((255, 0, 191)), axis=-1)[..., None] / 170
        Image.fromarray(np.clip(np.where(far < 1, a * far + np.array(bg) * (1 - far), a), 0, 255).astype(np.uint8)).save(path)
        return path
    if m.sum() > 3:
        y, x = np.nonzero(m)
        print(f'漏空 {Path(path).stem} {int(m.sum())} 像素，中位 ({np.median(x) / a.shape[1]:.2f}, {np.median(y) / a.shape[0]:.2f})', flush=True)
    return path


def sheet(paths, out, cols=2, w=800, labels=None, q=88):
    """拼成一张联系表。"""
    from PIL import Image, ImageDraw, ImageFont
    ims = [Image.open(p).convert('RGB') for p in paths]
    h = int(ims[0].height * w / ims[0].width)
    rows = (len(ims) + cols - 1) // cols
    im = Image.new('RGB', (cols * w + (cols - 1) * 4, rows * h + (rows - 1) * 4), (40, 40, 48))
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', 18, index=2)
    for i, p in enumerate(ims):
        x, y = i % cols * (w + 4), i // cols * (h + 4)
        im.paste(p.resize((w, h), Image.LANCZOS), (x, y))
        if labels:
            d.text((x + 8, y + 6), labels[i], font=f, fill=(255, 255, 255), stroke_width=2, stroke_fill=(20, 20, 30))
    im.save(out, quality=q)
    return out
