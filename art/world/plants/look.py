"""Blender 侧的公用件：交付的材质表、网格对象、plants.blend 里用的两段平涂材质。"""
import numpy as np
import bpy
from mathutils import Vector
from pathlib import Path

# 交付的材质表，也是预览材质的来源
MATERIALS = {
    'M_Plants_Bark': dict(kind='opaque', color='#FFFFFF', shade='#A999CB', tex='plants_bark.png', night=0),
    'M_Plants_Sakura': dict(kind='cutout', color='#FFFFFF', shade='#E9C3E0', tex='plants_a.png', night=0),
    'M_Plants_Green': dict(kind='cutout', color='#FFFFFF', shade='#83A9C8', tex='plants_b.png', night=0),
    'M_Plants_Pine': dict(kind='cutout', color='#FFFFFF', shade='#7F9DC6', tex='plants_b.png', night=0),
    'M_Plants_Ginkgo': dict(kind='cutout', color='#FFFFFF', shade='#A9B7B4', tex='plants_b.png', night=0),
    'M_Plants_GreenFar': dict(kind='cutout', color='#FFFFFF', shade='#83A9C8', tex='plants_a.png', night=0),
    'M_Plants_PineFar': dict(kind='cutout', color='#FFFFFF', shade='#7F9DC6', tex='plants_a.png', night=0),
    'M_Plants_GinkgoFar': dict(kind='cutout', color='#FFFFFF', shade='#A9B7B4', tex='plants_a.png', night=0),
    'M_Plants_Maple': dict(kind='cutout', color='#FFFFFF', shade='#BD8CC0', tex='plants_a.png', night=0),
    'M_Plants_Flower': dict(kind='cutout', color='#FFFFFF', shade='#B9B4E2', tex='plants_a.png', night=0),
}
SUN = Vector((-.52, -.50, .69)).normalized()


def hex3(s):
    return tuple(int(s[i:i + 2], 16) / 255 for i in (1, 3, 5))


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = 'METRIC'
    sc.unit_settings.scale_length = 1
    return sc


# ------------------------------------------------------------------ 网格
def mesh_from(name, a, mats):
    me = bpy.data.meshes.new(name)
    P, T = a['P'].astype(np.float32), a['T'].astype(np.int32)
    me.vertices.add(len(P)); me.vertices.foreach_set('co', P.ravel())
    me.loops.add(len(T) * 3); me.loops.foreach_set('vertex_index', T.ravel())
    me.polygons.add(len(T)); me.polygons.foreach_set('loop_start', np.arange(len(T), dtype=np.int32) * 3)
    names = [m for m in MATERIALS if m in set(a['M'])]
    for n in names:
        me.materials.append(mats[n])
    ix = {n: i for i, n in enumerate(names)}
    me.polygons.foreach_set('material_index', np.array([ix[n] for n in a['M']], np.int32))
    uv = me.uv_layers.new(name='UVMap')
    uv.uv.foreach_set('vector', a['UV'][T.ravel()].astype(np.float32).ravel())
    col = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
    c = np.c_[a['C'], np.ones(len(P))][T.ravel()]
    col.data.foreach_set('color_srgb', c.astype(np.float32).ravel())
    me.update(calc_edges=True)
    me.validate(clean_customdata=False)
    me.polygons.foreach_set('use_smooth', np.ones(len(T), bool))
    me.normals_split_custom_set(a['N'][T.ravel()].astype(np.float32))
    me.update()
    return me


# ------------------------------------------------------------------ plants.blend 里的材质
class Nodes:
    def __init__(s, tree):
        s.t, s.x = tree, 0

    def add(s, kind, **kw):
        n = s.t.nodes.new(kind)
        s.x += 180
        n.location = (s.x, 0)
        for k, v in kw.items():
            setattr(n, k, v)
        return n

    def link(s, a, b):
        s.t.links.new(a, b)

    def math(s, op, a, b=None):
        n = s.add('ShaderNodeMath', operation=op)
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            elif v is not None:
                s.link(v, n.inputs[i])
        return n.outputs[0]

    def mix(s, f, a, b, blend='MIX'):
        n = s.add('ShaderNodeMix', data_type='RGBA', blend_type=blend)
        for sock, v in ((n.inputs[0], f), (n.inputs[6], a), (n.inputs[7], b)):
            if isinstance(v, (int, float)):
                sock.default_value = v
            elif isinstance(v, (tuple, list)):
                sock.default_value = tuple(v)[:3] + (1,)
            else:
                s.link(v, sock)
        return n.outputs[2]


def toon(mat, color, shade, image=None, cutout=False):
    """两段平涂：N·L 硬边分亮暗，亮=color×贴图，暗=shade×贴图，再乘顶点色 R。全程按 Gamma 空间算，最后转线性自发光。
    叶子双面，背面不翻法线：Blender 会自动把背面法线翻过来，这里再翻回去。"""
    mat.use_nodes = True
    t = mat.node_tree
    t.nodes.clear()
    n = Nodes(t)
    geo = n.add('ShaderNodeNewGeometry')
    sc = n.add('ShaderNodeVectorMath', operation='SCALE')
    n.link(geo.outputs['Normal'], sc.inputs[0]); n.link(n.math('SUBTRACT', 1., n.math('MULTIPLY', geo.outputs['Backfacing'], 2.)), sc.inputs['Scale'])
    dot = n.add('ShaderNodeVectorMath', operation='DOT_PRODUCT'); dot.inputs[1].default_value = tuple(SUN)
    n.link(sc.outputs[0], dot.inputs[0])
    lit = n.add('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); lit.inputs[1].default_value, lit.inputs[2].default_value = -.02, .02
    n.link(dot.outputs['Value'], lit.inputs[0])
    c = n.mix(lit.outputs[0], tuple(shade), tuple(color))
    if image is not None:
        im = n.add('ShaderNodeTexImage', image=image, interpolation='Linear', extension='REPEAT')
        c = n.mix(1., c, im.outputs['Color'], 'MULTIPLY')
        at = n.add('ShaderNodeVertexColor', layer_name='Col')
        sp = n.add('ShaderNodeSeparateColor'); n.link(at.outputs['Color'], sp.inputs[0])
        r, cb = n.math('POWER', sp.outputs[0], 1 / 2.2), n.add('ShaderNodeCombineColor')
        for i in range(3):
            n.link(r, cb.inputs[i])
        c = n.mix(1., c, cb.outputs[0], 'MULTIPLY')
    g = n.add('ShaderNodeGamma'); g.inputs[1].default_value = 2.2
    n.link(c, g.inputs[0])
    em = n.add('ShaderNodeEmission'); n.link(g.outputs[0], em.inputs[0])
    sh = em.outputs[0]
    if cutout:
        tr = n.add('ShaderNodeBsdfTransparent'); mx = n.add('ShaderNodeMixShader')
        n.link(n.math('GREATER_THAN', im.outputs['Alpha'], .5), mx.inputs[0]); n.link(tr.outputs[0], mx.inputs[1]); n.link(sh, mx.inputs[2])
        sh = mx.outputs[0]
    n.link(sh, n.add('ShaderNodeOutputMaterial').inputs[0])
    mat.surface_render_method = 'DITHERED'
    mat.use_backface_culling = False
    return mat


def plant_materials(tex=None):
    """tex=None 时只建空材质（导出 FBX 用，只要名字）；给贴图目录就连上平涂节点。"""
    ims, out = {}, {}
    for name, s in MATERIALS.items():
        m = out[name] = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        if tex is None:
            continue
        if s['tex'] not in ims:
            i = ims[s['tex']] = bpy.data.images.load(str(Path(tex) / s['tex']), check_existing=True)
            i.colorspace_settings.name = 'Non-Color'
            i.alpha_mode = 'CHANNEL_PACKED'
        toon(m, hex3(s['color']), hex3(s['shade']), ims[s['tex']], cutout=s['kind'] == 'cutout')
    return out
