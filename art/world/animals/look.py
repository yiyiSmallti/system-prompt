# -*- coding: utf-8 -*-
"""预览：两段平涂（N·L 硬边，亮=color×贴图，暗=shade×贴图，再乘顶点色 R）+ 反壳描边。视图变换用 Raw，等于在 Gamma 空间里乘。"""
import bpy, math, os
import numpy as np
from mathutils import Matrix, Vector
from kit import hexc, activate
LIGHT = np.array([-.42, -.62, .66]); LIGHT = LIGHT / np.linalg.norm(LIGHT)

def reset(bg='#DCEBF5'):
    bpy.ops.wm.read_factory_settings(use_empty=True); setup(bg)
def setup(bg='#DCEBF5'):
    sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE'; sc.view_settings.view_transform = 'Raw'; sc.eevee.taa_render_samples = 12
    w = bpy.data.worlds.new('bg'); sc.world = w; w.use_nodes = True; nt = w.node_tree; b = nt.nodes['Background']; b.inputs[0].default_value = (*hexc(bg), 1)
    k = nt.nodes.new('ShaderNodeBackground'); k.inputs[0].default_value = (0, 0, 0, 1); lp = nt.nodes.new('ShaderNodeLightPath'); mx = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); nt.links.new(k.outputs[0], mx.inputs[1]); nt.links.new(b.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], nt.nodes['World Output'].inputs[0])   # 天空只给镜头看，不照亮地面，投影才显得出来
    l = bpy.data.lights.new('sun', 'SUN'); l.energy = 3.2; l.angle = .02; o = bpy.data.objects.new('sun', l); sc.collection.objects.link(o)
    o.rotation_euler = Vector(-LIGHT).to_track_quat('-Z', 'Y').to_euler(); return sc
class NT:
    def __init__(s, m): m.use_nodes = True; s.t = m.node_tree; s.t.nodes.clear()
    def n(s, kind, **kw):
        x = s.t.nodes.new('ShaderNode' + kind)
        for k, v in kw.items(): setattr(x, k, v)
        return x
    def l(s, a, b): s.t.links.new(a, b)
GLOW = None   # 夜景里的一盏灯：(位置, 半径, 压过夜色的倍数)
def glow(T, col):
    """灯附近的颜色按距离和朝向变亮变暖。"""
    if GLOW is None: return col
    P, R, W = GLOW; g = T.n('NewGeometry'); d = T.n('VectorMath', operation='SUBTRACT'); d.inputs[0].default_value = tuple(P); T.l(g.outputs['Position'], d.inputs[1]); ln = T.n('VectorMath', operation='LENGTH'); T.l(d.outputs[0], ln.inputs[0])
    f = T.n('MapRange', interpolation_type='SMOOTHERSTEP'); f.inputs[1].default_value = R; f.inputs[2].default_value = .10; T.l(ln.outputs['Value'], f.inputs[0]); u = T.n('VectorMath', operation='NORMALIZE'); T.l(d.outputs[0], u.inputs[0]); c = T.n('VectorMath', operation='DOT_PRODUCT'); T.l(u.outputs[0], c.inputs[0]); T.l(g.outputs['Normal'], c.inputs[1])
    q = T.n('MapRange'); q.inputs[1].default_value = -.12; q.inputs[2].default_value = .10; q.inputs[3].default_value = .22; T.l(c.outputs['Value'], q.inputs[0]); m = T.n('Math', operation='MULTIPLY'); T.l(f.outputs[0], m.inputs[0]); T.l(q.outputs[0], m.inputs[1])
    w = T.n('Mix', data_type='RGBA'); w.inputs[6].default_value = (1, 1, 1, 1); w.inputs[7].default_value = (*W, 1); T.l(m.outputs[0], w.inputs[0]); k = T.n('Mix', data_type='RGBA', blend_type='MULTIPLY'); k.inputs[0].default_value = 1; T.l(col, k.inputs[6]); T.l(w.outputs[2], k.inputs[7]); return k.outputs[2]
def toon(name, color='#FFFFFF', shade='#B9A9CF', image=None, attr=None, alpha=None, flat=False, light=None, rim=None, ao=True, view=True):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); T = NT(m); L = LIGHT if light is None else light
    if flat: base = T.n('RGB'); base.outputs[0].default_value = (*hexc(color), 1); col = base.outputs[0]
    else:
        g = T.n('NewGeometry'); d = T.n('VectorMath', operation='DOT_PRODUCT'); d.inputs[1].default_value = tuple(L); T.l(g.outputs['Normal'], d.inputs[0])
        r = T.n('MapRange'); r.inputs[1].default_value = .02; r.inputs[2].default_value = .07; T.l(d.outputs['Value'], r.inputs[0])
        mx = T.n('Mix', data_type='RGBA'); mx.inputs[6].default_value = (*hexc(shade), 1); mx.inputs[7].default_value = (*hexc(color), 1); T.l(r.outputs[0], mx.inputs[0]); col = mx.outputs[2]
    if image or attr:
        if image: t = T.n('TexImage'); t.image = bpy.data.images.load(image, check_existing=True); t.image.colorspace_settings.name = 'Non-Color'; t.interpolation = 'Linear'
        else: t = T.n('Attribute'); t.attribute_name = attr
        k = T.n('Mix', data_type='RGBA', blend_type='MULTIPLY'); k.inputs[0].default_value = 1; T.l(col, k.inputs[6]); T.l(t.outputs['Color'], k.inputs[7]); col = k.outputs[2]
    if ao and not flat:
        a = T.n('Attribute'); a.attribute_name = 'Col'; sp = T.n('SeparateColor'); T.l(a.outputs['Color'], sp.inputs[0]); gm = T.n('Math', operation='POWER'); gm.inputs[1].default_value = 1 / 2.2; T.l(sp.outputs[0], gm.inputs[0])
        k = T.n('Mix', data_type='RGBA', blend_type='MULTIPLY'); k.inputs[0].default_value = 1; T.l(col, k.inputs[6]); T.l(gm.outputs[0], k.inputs[7]); col = k.outputs[2]
    if rim:
        f = T.n('LayerWeight'); f.inputs[0].default_value = .35; p = T.n('MapRange'); p.inputs[1].default_value = .25; p.inputs[2].default_value = .85; T.l(f.outputs['Facing'], p.inputs[0])
        k = T.n('Mix', data_type='RGBA'); k.inputs[7].default_value = (*hexc(rim), 1); T.l(p.outputs[0], k.inputs[0]); T.l(col, k.inputs[6]); col = k.outputs[2]
    if not flat: col = glow(T, col)
    e = T.n('Emission'); T.l(col, e.inputs[0]); out = T.n('OutputMaterial'); sh = e.outputs[0]
    if alpha is not None:
        tr = T.n('BsdfTransparent'); ms = T.n('MixShader'); ms.inputs[0].default_value = alpha
        if rim:
            q = T.n('Math', operation='MAXIMUM'); q.inputs[1].default_value = alpha; T.l(p.outputs[0], q.inputs[0]); T.l(q.outputs[0], ms.inputs[0])
        T.l(tr.outputs[0], ms.inputs[1]); T.l(sh, ms.inputs[2]); sh = ms.outputs[0]; m.surface_render_method = 'BLENDED'
    m.use_backface_culling = True; T.l(sh, out.inputs[0]); return m   # 和游戏的 Toon.shader 一样剔除背面
def ground_mat(name, lit='#EFE6D8', shade='#BDB2C9', side=None):
    """会接投影的两段平涂；side 是立面的颜色。"""
    m = bpy.data.materials.new(name); T = NT(m); d = T.n('BsdfDiffuse'); d.inputs[0].default_value = (1, 1, 1, 1); s = T.n('ShaderToRGB'); T.l(d.outputs[0], s.inputs[0])
    r = T.n('MapRange'); r.inputs[1].default_value = .16; r.inputs[2].default_value = .22; b = T.n('RGBToBW'); T.l(s.outputs[0], b.inputs[0]); T.l(b.outputs[0], r.inputs[0])
    mx = T.n('Mix', data_type='RGBA'); mx.inputs[6].default_value = (*hexc(shade), 1); mx.inputs[7].default_value = (*hexc(lit), 1); T.l(r.outputs[0], mx.inputs[0])
    if side:
        g = T.n('NewGeometry'); z = T.n('SeparateXYZ'); T.l(g.outputs['Normal'], z.inputs[0]); q = T.n('MapRange'); q.inputs[1].default_value = .45; q.inputs[2].default_value = .60; T.l(z.outputs[2], q.inputs[0]); c = T.n('Mix', data_type='RGBA'); c.inputs[6].default_value = (*hexc(side), 1); c.inputs[7].default_value = (*hexc(lit), 1); T.l(q.outputs[0], c.inputs[0]); T.l(c.outputs[2], mx.inputs[7])
    e = T.n('Emission'); T.l(glow(T, mx.outputs[2]), e.inputs[0]); o = T.n('OutputMaterial'); T.l(e.outputs[0], o.inputs[0]); return m
def line_mat(color='#3A2C3C'):
    n = 'LINE_' + color; m = bpy.data.materials.get(n)
    if not m: m = toon(n, color, flat=True); m.use_backface_culling = True; m.use_backface_culling_shadow = True
    return m
def outline(o, w=.0009, color='#3A2C3C', group=None):
    me = o.data; me.materials.append(line_mat(color)); k = len(me.materials) - 1
    s = o.modifiers.new('line', 'SOLIDIFY'); s.thickness = w; s.offset = 1; s.use_flip_normals = True; s.use_rim = False; s.material_offset = k; s.material_offset_rim = k; s.use_quality_normals = False
    if group: s.vertex_group = group
def freeze(o, M=None):
    """把当前姿势固化成静态网格副本。"""
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    c = bpy.data.objects.new(o.name + '_pose', me); bpy.context.scene.collection.objects.link(c)
    me.transform(o.matrix_world); 
    if M is not None: c.matrix_world = M
    return c
def camera(loc, at, fov=None, ortho=None):
    c = bpy.data.cameras.new('cam'); o = bpy.data.objects.new('cam', c); bpy.context.scene.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); c.clip_start = .01; c.clip_end = 500
    if ortho: c.type = 'ORTHO'; c.ortho_scale = ortho
    else: c.angle = math.radians(fov or 35)
    bpy.context.scene.camera = o; return o
def shoot(path, w, h, samples=12):
    sc = bpy.context.scene; sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.resolution_percentage = 100; sc.eevee.taa_render_samples = samples
    ext = os.path.splitext(path)[1].lower(); sc.render.image_settings.file_format = 'JPEG' if ext == '.jpg' else 'PNG'; sc.render.image_settings.quality = 92
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True); sc.render.filepath = path; bpy.ops.render.render(write_still=True)
def label(path, items, size=22, out=None, fill=(64, 52, 78)):
    from PIL import Image, ImageDraw, ImageFont
    im = Image.open(path).convert('RGB'); d = ImageDraw.Draw(im)
    fp = next((p for p in ('/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc', '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc') if os.path.exists(p)), None)
    for x, y, t, *o in items:
        f = ImageFont.truetype(fp, o[0] if o else size, index=2) if fp else ImageFont.load_default(); d.text((x, y), t, fill=fill, font=f)
    im.save(out or path, quality=92)
