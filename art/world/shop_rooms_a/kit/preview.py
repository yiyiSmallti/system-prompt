"""预览：Cycles 只发相机光线，材质是纯发光的两段平涂，和规格写的算法一致（全部在 sRGB 数值上直接相乘）。"""
import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from PIL import Image, ImageDraw

from .paint import font, rgb
from .room import TEX

LIGHT = Vector((-.38, -.52, .77)).normalized()   # 指向光源
NIGHT = (.30, .33, .56)


def _f(c):
    return tuple(v / 255 for v in rgb(c))


class N:
    """节点小工具。"""

    def __init__(self, nt):
        self.nt = nt

    def new(self, t, **k):
        n = self.nt.nodes.new(t)
        for a, v in k.items():
            setattr(n, a, v)
        return n

    def link(self, a, b):
        self.nt.links.new(a, b)

    def put(self, sock, v):
        if hasattr(v, 'links') or isinstance(v, bpy.types.NodeSocket):
            self.link(v, sock)
        else:
            sock.default_value = v

    def m(self, op, a, b=0., c=0.):
        n = self.new('ShaderNodeMath', operation=op)
        for i, v in enumerate((a, b, c)):
            self.put(n.inputs[i], v)
        return n.outputs[0]

    def vm(self, op, a, b=(0, 0, 0), s=None):
        n = self.new('ShaderNodeVectorMath', operation=op)
        self.put(n.inputs[0], a)
        if s is not None:
            self.put(n.inputs[3], s)
        elif op not in ('NORMALIZE', 'LENGTH'):
            self.put(n.inputs[1], b)
        return n.outputs['Value'] if op in ('DOT_PRODUCT', 'LENGTH', 'DISTANCE') else n.outputs['Vector']


def prepare(room):
    """把顶点色 R 另存一份浮点属性给预览用（在存盘和导出之后调用）。"""
    for name in room.b.parts:
        me = bpy.data.objects[name].data
        n = len(me.loops)
        a = np.zeros(n * 4, 'f4')
        me.color_attributes['Col'].data.foreach_get('color_srgb', a)
        at = me.attributes.new('aoR', 'FLOAT', 'CORNER')
        at.data.foreach_set('value', a.reshape(-1, 4)[:, 0].copy())


def shade_all(room, mode):
    imgs = {}
    lamps = room.lay['lamps']
    for short, spec in room.mats.items():
        mat = bpy.data.materials[f'M_{room.key}_{short}']
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        n = N(nt)
        kind = spec['kind']
        out = n.new('ShaderNodeOutputMaterial')
        em = n.new('ShaderNodeEmission')
        geo = n.new('ShaderNodeNewGeometry')
        col, sha = _f(spec['color']), _f(spec['shade'])
        rgbv, alpha = None, None
        if spec.get('tex') and mode != 'clay':
            if spec['tex'] not in imgs:
                im = bpy.data.images.load(str(TEX / spec['tex']), check_existing=True)
                im.colorspace_settings.name = 'Non-Color'
                imgs[spec['tex']] = im
            t = n.new('ShaderNodeTexImage', image=imgs[spec['tex']], interpolation='Linear')
            rgbv, alpha = t.outputs['Color'], t.outputs['Alpha']
        ndl = n.vm('DOT_PRODUCT', geo.outputs['Normal'], tuple(LIGHT))
        lit = n.m('GREATER_THAN', ndl, .02)
        ao = n.new('ShaderNodeAttribute', attribute_name='aoR').outputs['Fac']
        if mode == 'clay':
            col, sha = (.97, .96, .98), (.74, .72, .84)
        mixn = n.new('ShaderNodeMix', data_type='VECTOR')
        n.put(mixn.inputs[0], lit)
        mixn.inputs[4].default_value = sha
        mixn.inputs[5].default_value = col
        tone = mixn.outputs[1]
        if kind == 'lamp' and mode != 'clay':
            tone = col
        base = n.vm('MULTIPLY', rgbv, tone) if rgbv is not None else tone
        if kind != 'lamp' and not (kind == 'glass'):
            base = n.vm('SCALE', base, s=ao)
        if mode == 'night':
            total = NIGHT
            if short != 'sky':
                for L in lamps:
                    p = (L['pos'][0], L['pos'][2], L['pos'][1])
                    d = n.vm('SUBTRACT', p, geo.outputs['Position'])
                    dist = n.vm('LENGTH', d)
                    att = n.m('MAXIMUM', n.m('SUBTRACT', 1., n.m('DIVIDE', dist, L['range'] * 1.15)), 0.)
                    att = n.m('MULTIPLY', att, att)
                    dn = n.vm('DOT_PRODUCT', geo.outputs['Normal'], n.vm('NORMALIZE', d))
                    st = n.m('MULTIPLY_ADD', n.m('GREATER_THAN', dn, 0.), .55, .45)
                    total = n.vm('ADD', total, n.vm('SCALE', _f(L['color']), s=n.m('MULTIPLY', n.m('MULTIPLY', att, st), .95)))
            lit_ = n.vm('MULTIPLY', base, n.vm('MINIMUM', total, (1.12, 1.12, 1.12)))
            if spec['night'] > 0:
                e = n.vm('MULTIPLY', rgbv, col) if rgbv is not None else col
                e = n.vm('SCALE', e, s=min(1., .55 + .25 * spec['night']))
                lit_ = n.vm('MAXIMUM', lit_, e)
            base = lit_
        n.put(em.inputs['Color'], base)
        if kind == 'glass':
            # 透明按比例衰减、自身颜色按比例相加，没有随机采样噪点
            al = spec.get('alpha', .2) if mode != 'clay' else .12
            tr = n.new('ShaderNodeBsdfTransparent')
            tr.inputs[0].default_value = (1 - al, 1 - al, 1 - al, 1)
            em.inputs['Strength'].default_value = al
            ms = n.new('ShaderNodeAddShader')
            n.link(tr.outputs[0], ms.inputs[0]); n.link(em.outputs[0], ms.inputs[1]); n.link(ms.outputs[0], out.inputs[0])
        elif kind == 'cutout' and alpha is not None:
            tr = n.new('ShaderNodeBsdfTransparent')
            ms = n.new('ShaderNodeMixShader')
            n.link(n.m('GREATER_THAN', alpha, .5), ms.inputs[0])
            n.link(tr.outputs[0], ms.inputs[1]); n.link(em.outputs[0], ms.inputs[2]); n.link(ms.outputs[0], out.inputs[0])
        else:
            # 背面不画，和游戏里一样能看出反面
            tr = n.new('ShaderNodeBsdfTransparent')
            ms = n.new('ShaderNodeMixShader')
            n.link(geo.outputs['Backfacing'], ms.inputs[0])
            n.link(em.outputs[0], ms.inputs[1]); n.link(tr.outputs[0], ms.inputs[2]); n.link(ms.outputs[0], out.inputs[0])


def setup(w=1280, h=720, samples=12, threads=0):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    cy = sc.cycles
    cy.device = 'CPU'; cy.samples = samples; cy.use_denoising = False; cy.use_adaptive_sampling = False
    cy.max_bounces = 0; cy.transparent_max_bounces = 40; cy.min_transparent_bounces = 40; cy.min_light_bounces = 8; cy.pixel_filter_type = 'BLACKMAN_HARRIS'; cy.filter_width = 1.3
    cy.seed = 1
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    sc.view_settings.view_transform = 'Raw'
    if threads:
        sc.render.threads_mode = 'FIXED'; sc.render.threads = threads
    sc.render.use_persistent_data = True
    w = bpy.data.worlds.get('W') or bpy.data.worlds.new('W')
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (.80, .88, .96, 1)
    cam = bpy.data.objects.get('PreviewCam')
    if not cam:
        cam = bpy.data.objects.new('PreviewCam', bpy.data.cameras.new('PreviewCam'))
        sc.collection.objects.link(cam)
    sc.camera = cam
    for o in bpy.data.collections['Collision'].objects:
        o.hide_render = True
    return cam


def render(room, view, path, mode='day'):
    sc = bpy.context.scene
    cam = sc.camera
    pos, look = Vector(view['pos']), Vector(view['look'])
    cam.location = pos
    d = look - pos
    if view['kind'] == 'top':
        cam.rotation_euler = (0, 0, 0)
        cam.data.type = 'ORTHO'
        cam.data.ortho_scale = view['fov']
    else:
        cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        cam.data.type = 'PERSP'
        cam.data.sensor_fit = 'HORIZONTAL'
        cam.data.angle = math.radians(view['fov'])
    cam.data.clip_start = .03
    for name in room.b.parts:
        bpy.data.objects[name].hide_render = name in view.get('hide', ())
    sc.world.node_tree.nodes['Background'].inputs[0].default_value = (.10, .11, .22, 1) if mode == 'night' else (.80, .88, .96, 1)
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def sheet(paths, out, cols=2, cw=784, labels=None, quality=88):
    ims = [Image.open(p).convert('RGB') for p in paths]
    ch = round(cw * ims[0].height / ims[0].width)
    rows = math.ceil(len(ims) / cols)
    S = Image.new('RGB', (cols * cw, rows * ch), (30, 30, 46))
    d = ImageDraw.Draw(S)
    for i, im in enumerate(ims):
        x, y = i % cols * cw, i // cols * ch
        S.paste(im.resize((cw - 4, ch - 4), Image.LANCZOS), (x + 2, y + 2))
        if labels:
            f = font('sans', 17)
            w = f.getlength(labels[i])
            d.rectangle([x + 6, y + 6, x + 18 + w, y + 32], fill=(38, 39, 61))
            d.text((x + 12, y + 19), labels[i], font=f, fill=(255, 255, 255), anchor='lm')
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    S.save(out, quality=quality)
