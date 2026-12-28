"""预览渲染：两段平涂（亮 = color×贴图，暗 = shade×贴图，再乘顶点色 R），在伽马空间里直接算，和游戏一致。"""
import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

from mats import MATS, SOFT
from paint import rgba

SUN = Vector((.40, -.55, .75)).normalized()      # Unity (0.4, 0.75, -0.55)
ENGINE = 'CYCLES'
AMB = (.30, .345, .56)                           # 夜里的环境色


def col(c):
    return tuple(x / 255 for x in rgba(c)[:3]) + (1,)


class Net:
    """少写几行节点连线"""

    def __init__(s, nt):
        s.nt = nt

    def n(s, t, **k):
        x = s.nt.nodes.new(t)
        for a, b in k.items():
            setattr(x, a, b)
        return x

    def put(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            s.nt.links.new(v, sock)
        else:
            if hasattr(v, '__len__'):
                n = len(sock.default_value)
                v = (tuple(v) + (1,))[:n]
            sock.default_value = v

    def m(s, op, a, b=0.0, c=None, clamp=False):
        x = s.n('ShaderNodeMath', operation=op, use_clamp=clamp)
        s.put(x.inputs[0], a); s.put(x.inputs[1], b)
        if c is not None:
            s.put(x.inputs[2], c)
        return x.outputs[0]

    def v(s, op, a, b=(0, 0, 0)):
        x = s.n('ShaderNodeVectorMath', operation=op)
        s.put(x.inputs[0], a)
        if op == 'SCALE':
            s.put(x.inputs[3], b)
        elif len(x.inputs) > 1:
            s.put(x.inputs[1], b)
        return x.outputs[1] if op in ('DOT_PRODUCT', 'LENGTH') else x.outputs[0]

    def mix(s, t, a, b):
        x = s.n('ShaderNodeMix', data_type='RGBA')
        s.put(x.inputs[0], t); s.put(x.inputs[6], a); s.put(x.inputs[7], b)
        return x.outputs[2]


def material(name, tex_dir, mode='day', lamps=(), cull=True, on=None):
    """mode: day / night / clay"""
    d = MATS[name]
    mt = bpy.data.materials.new(name)
    mt.use_nodes = True
    nt = mt.node_tree
    nt.nodes.clear()
    N = Net(nt)
    out = N.n('ShaderNodeOutputMaterial')
    geo = N.n('ShaderNodeNewGeometry')
    at = N.n('ShaderNodeAttribute', attribute_name='Col')
    raw = N.n('ShaderNodeGamma')
    nt.links.new(at.outputs['Color'], raw.inputs[0]); raw.inputs[1].default_value = 1 / 2.2
    sep = N.n('ShaderNodeSeparateColor')
    nt.links.new(raw.outputs[0], sep.inputs[0])
    R, B = sep.outputs[0], sep.outputs[2]
    kind = d['kind']
    lampish = kind in ('lamp', 'sign')
    if mode == 'clay':
        base = (.93, .92, .94, 1)
    elif d['tex']:
        p = str(Path(tex_dir) / d['tex'])
        im = bpy.data.images.load(p, check_existing=True)
        im.colorspace_settings.name = 'Non-Color'
        t = N.n('ShaderNodeTexImage', image=im, interpolation='Linear')
        base = t.outputs[0]
    else:
        base = (1, 1, 1, 1)
    nl = N.v('DOT_PRODUCT', geo.outputs['Normal'], tuple(SUN))
    lit = N.m('MULTIPLY_ADD', nl, 40.0, .5 - 40 * .04, True)
    if mode == 'clay':
        c = N.mix(lit, (.70, .69, .78, 1), (.97, .96, .95, 1))
        c = N.v('SCALE', c, R)
        if kind == 'glass' or name in SOFT:
            c = (.86, .91, .97)
    elif mode == 'day':
        c = N.mix(lit, col(d['shade']), col(d['color'])) if not lampish else col(d['color'])
        c = N.v('MULTIPLY', c, base)
        if not lampish:
            c = N.v('SCALE', c, R)
    else:
        L = AMB
        for i, (pos, lc, rng) in enumerate(lamps):
            dv = N.v('SUBTRACT', tuple(pos), geo.outputs['Position'])
            ln = N.v('LENGTH', dv)
            a = N.m('SUBTRACT', 1.0, N.m('DIVIDE', ln, rng), clamp=True)
            a = N.m('POWER', a, 1.5)
            k = N.v('DOT_PRODUCT', geo.outputs['Normal'], N.v('NORMALIZE', dv))
            k = N.m('MULTIPLY_ADD', k, 5.0, .55, True)
            k = N.m('MULTIPLY_ADD', k, .78, .22)
            L = N.v('ADD', L, N.v('SCALE', tuple(lc), N.m('MULTIPLY', a, k)))
        c = N.v('MULTIPLY', base, col(d['color']))
        live = on is None or name in on or kind == 'sign'          # 屏幕自己会亮，不看哪盏灯开着
        if lampish and live:
            c = N.v('SCALE', c, min(1.25, .72 + .22 * d['night']))
        elif kind == 'window':
            glow = N.m('GREATER_THAN', B, .42)
            c = N.mix(glow, N.v('MULTIPLY', c, AMB), (1.0, .83, .52, 1))
        else:
            c = N.v('MULTIPLY', N.v('SCALE', c, R), L)
            if d['night']:
                c = N.v('ADD', c, N.v('SCALE', base, d['night'] * .5))
    em = N.n('ShaderNodeEmission')
    N.put(em.inputs[0], c)
    sh = em.outputs[0]
    al = d.get('alpha')
    if ENGINE == 'CYCLES' and cull:              # Cycles 没有背面剔除，用透明代替
        tr, mx = N.n('ShaderNodeBsdfTransparent'), N.n('ShaderNodeMixShader')
        nt.links.new(geo.outputs['Backfacing'], mx.inputs[0])
        nt.links.new(sh, mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2])
        front, sh = sh, mx.outputs[0]
        if al is not None:
            k = N.m('MULTIPLY', al, N.m('SUBTRACT', 1.0, geo.outputs['Backfacing']))
            nt.links.new(k, mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(front, mx.inputs[2])
    elif al is not None:
        tr, mx = N.n('ShaderNodeBsdfTransparent'), N.n('ShaderNodeMixShader')
        mx.inputs[0].default_value = al
        nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(sh, mx.inputs[2])
        sh = mx.outputs[0]
        mt.surface_render_method = 'BLENDED'
    nt.links.new(sh, out.inputs[0])
    mt.use_backface_culling = cull
    return mt


def setup(w, h, samples=8):
    s = bpy.context.scene
    if ENGINE == 'CYCLES':                       # 只有自发光，几个采样就干净；不用编译着色器，比软件 EEVEE 快得多
        s.render.engine = 'CYCLES'
        s.cycles.device = 'CPU'
        s.cycles.samples = samples
        s.cycles.use_adaptive_sampling = False
        s.cycles.use_denoising = False
        s.cycles.max_bounces = 0
        s.cycles.transparent_max_bounces = 16
        s.cycles.min_transparent_bounces = 16      # 不然半透明的纱会变成雪花点
        s.cycles.pixel_filter_type = 'BLACKMAN_HARRIS'
        s.cycles.filter_width = 1.4
        s.render.use_persistent_data = True
    else:
        s.render.engine = 'BLENDER_EEVEE'
        s.eevee.taa_render_samples = samples
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100
    s.view_settings.view_transform = 'Raw'
    s.view_settings.look = 'None'
    s.render.film_transparent = False
    s.render.filter_size = 1.2
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_mode = 'RGB'
    w_ = bpy.data.worlds.new('W') if not s.world else s.world
    s.world = w_
    w_.use_nodes = True
    bg = w_.node_tree.nodes.get('Background')
    bg.inputs[0].default_value = (.36, .66, .91, 1)
    cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam'))
    s.collection.objects.link(cam)
    s.camera = cam
    cam.data.sensor_fit = 'VERTICAL'
    cam.data.clip_start, cam.data.clip_end = .03, 400
    return cam


def aim(cam, eye, to, fov=52.0, roll=0):
    eye, to = Vector(eye), Vector(to)
    cam.data.type = 'PERSP'
    cam.data.angle_y = math.radians(fov)
    cam.location = eye
    cam.rotation_euler = (to - eye).to_track_quat('-Z', 'Y').to_euler()


def ortho(cam, eye, to, size):
    aim(cam, eye, to)
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = size


def shoot(path):
    bpy.context.scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def sheet_of(files, out, cols=3, w=960, labels=None, gap=6):
    from PIL import Image, ImageDraw, ImageFont
    ims = [Image.open(f).convert('RGB') for f in files]
    h = int(w * ims[0].height / ims[0].width)
    rows = (len(ims) + cols - 1) // cols
    S = Image.new('RGB', (cols * w + (cols - 1) * gap, rows * h + (rows - 1) * gap), (30, 32, 44))
    d = ImageDraw.Draw(S)
    f = ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', 22, index=2)
    for i, im in enumerate(ims):
        x, y = (i % cols) * (w + gap), (i // cols) * (h + gap)
        S.paste(im.resize((w, h), Image.LANCZOS), (x, y))
        if labels:
            d.text((x + 10, y + 6), labels[i], fill=(255, 255, 255), font=f, stroke_width=3, stroke_fill=(30, 32, 44))
    S.save(out, quality=90)
    return S.size
