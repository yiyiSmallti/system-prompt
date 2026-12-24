"""预览用的两段平涂材质、天空、太阳、相机；以及把 Geo 变成 Blender 网格。

游戏在 Gamma 空间：亮 = color×贴图，暗 = shade×贴图，再乘顶点色 R。这里在线性空间相乘，和 Gamma 空间等价。
太阳方向（指向光源）Blender 坐标 (-0.45,-0.55,0.70)，即从西南上方照来。
"""
import math
import os
import bpy
import numpy as np
from mathutils import Vector
from geo import MATS

SUN = (-.45, -.55, .70)


def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]; return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c]


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.unit_settings.system = 'METRIC'; s.unit_settings.scale_length = 1; return s


def material(name, spec, texdir, night=0., clay=False, tint=(.20, .22, .46)):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new; kind = spec['kind']
    out = N('ShaderNodeOutputMaterial'); em = N('ShaderNodeEmission'); tex = None
    def mul(a, b, fac=1.):
        x = N('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = fac
        for i, v in ((6, a), (7, b)):
            if hasattr(v, 'links'): L(v, x.inputs[i])
            else: x.inputs[i].default_value = (*v, 1)
        return x.outputs[2]
    if spec.get('tex') and not clay:
        tex = N('ShaderNodeTexImage'); path = os.path.join(texdir, spec['tex']); tex.image = bpy.data.images.load(path, check_existing=True)
    col, sh = lin(spec['color']), lin(spec['shade'])
    if clay: col, sh = lin('#F2EFEA'), lin('#A9A3BD')
    a = mul(col, tex.outputs[0]) if tex else None; b = mul(sh, tex.outputs[0]) if tex else None
    d = N('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value = (1, 1, 1, 1); s2 = N('ShaderNodeShaderToRGB'); L(d.outputs[0], s2.inputs[0]); r = N('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHSTEP'; r.inputs[1].default_value = .03; r.inputs[2].default_value = .09; L(s2.outputs[0], r.inputs[0])
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; L(r.outputs[0], mx.inputs[0])
    for i, v, c in ((6, b, sh), (7, a, col)):
        if v: L(v, mx.inputs[i])
        else: mx.inputs[i].default_value = (*c, 1)
    vc = N('ShaderNodeVertexColor'); vc.layer_name = 'Col'; sp = N('ShaderNodeSeparateColor'); L(vc.outputs[0], sp.inputs[0]); cr = N('ShaderNodeCombineColor')
    for i in range(3): L(sp.outputs[0], cr.inputs[i])
    c = mul(mx.outputs[2], cr.outputs[0])
    if night:
        c = mul(c, tint)
        if spec.get('night') and tex:
            g = N('ShaderNodeMath'); g.operation = 'GREATER_THAN'; L(sp.outputs[2], g.inputs[0]); g.inputs[1].default_value = .10 if kind == 'window' else -1; k = N('ShaderNodeMath'); k.operation = 'MULTIPLY'; L(g.outputs[0], k.inputs[0]); k.inputs[1].default_value = min(1.15, spec['night'] * .62)
            ad = N('ShaderNodeMix'); ad.data_type = 'RGBA'; ad.blend_type = 'ADD'; L(k.outputs[0], ad.inputs[0]); L(c, ad.inputs[6]); L(tex.outputs[0], ad.inputs[7]); c = ad.outputs[2]
    L(c, em.inputs[0]); last = em.outputs[0]; m.use_backface_culling = True
    al = None
    if kind == 'glass': v = N('ShaderNodeValue'); v.outputs[0].default_value = spec.get('alpha', .3); al = v.outputs[0]; m.surface_render_method = 'BLENDED'; m.use_transparent_shadow = True
    elif kind == 'cutout' and tex: g = N('ShaderNodeMath'); g.operation = 'GREATER_THAN'; L(tex.outputs[1], g.inputs[0]); g.inputs[1].default_value = .5; al = g.outputs[0]
    if al: t = N('ShaderNodeBsdfTransparent'); ms = N('ShaderNodeMixShader'); L(al, ms.inputs[0]); L(t.outputs[0], ms.inputs[1]); L(last, ms.inputs[2]); last = ms.outputs[0]
    L(last, out.inputs[0]); return m


def to_object(name, arr, coll=None, ao=None, origin=(0, 0, 0)):
    """arr = Geo.arrays()。返回网格物体；顶点色 Col 用字节色，存原值（sRGB 字节）。"""
    V, F, T, M, S, G, B = arr; nf = len(F); me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co', (V - np.asarray(origin)).astype(np.float32).ravel()); me.loops.add(nf * 3); me.loops.foreach_set('vertex_index', F.astype(np.int32).ravel()); me.polygons.add(nf); me.polygons.foreach_set('loop_start', np.arange(0, nf * 3, 3, dtype=np.int32))
    used = np.unique(M); lut = np.zeros(len(MATS), np.int32); lut[used] = np.arange(len(used))
    for i in used: me.materials.append(bpy.data.materials.get(MATS[i]) or bpy.data.materials.new(MATS[i]))
    me.polygons.foreach_set('material_index', lut[M]); me.polygons.foreach_set('use_smooth', S); uv = me.uv_layers.new(name='UV0'); uv.uv.foreach_set('vector', T.astype(np.float32).ravel())
    c = np.ones((nf * 3, 4), np.float32); c[:, 0] = 1 if ao is None else ao; c[:, 1] = G[F].ravel(); c[:, 2] = np.repeat(B % 1.0 if len(B) else B, 3); at = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER'); at.data.foreach_set('color_srgb', c.ravel()); me.color_attributes.active_color = at
    me.update(calc_edges=True); me.validate(); ob = bpy.data.objects.new(name, me); (coll or bpy.context.scene.collection).objects.link(ob); ob.location = origin; return ob


def world(night=0., strength=math.pi):
    s = bpy.context.scene; w = bpy.data.worlds.get('W') or bpy.data.worlds.new('W'); s.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
    tc = N('ShaderNodeTexCoord'); sp = N('ShaderNodeSeparateXYZ'); L(tc.outputs[0], sp.inputs[0]); cr = N('ShaderNodeValToRGB'); L(sp.outputs[2], cr.inputs[0]); e = cr.color_ramp.elements; pal = [(0, '#EDE7F8'), (.02, '#F4EFFB'), (.16, '#C5E0F8'), (.55, '#7FB4EA')] if not night else [(0, '#4C4688'), (.03, '#4A4488'), (.2, '#2E2C66'), (.6, '#191A45')]
    e[0].position, e[0].color = pal[0][0], (*lin(pal[0][1]), 1); e[1].position, e[1].color = pal[-1][0], (*lin(pal[-1][1]), 1)
    for p, c in pal[1:-1]: q = e.new(p); q.color = (*lin(c), 1)
    lp = N('ShaderNodeLightPath'); bg = N('ShaderNodeBackground'); L(cr.outputs[0], bg.inputs[0]); L(lp.outputs[0], bg.inputs[1]); o = N('ShaderNodeOutputWorld'); L(bg.outputs[0], o.inputs[0])
    old = bpy.data.objects.get('Sun'); l = old.data if old else bpy.data.lights.new('Sun', 'SUN'); l.energy = strength; l.angle = math.radians(.6); l.use_shadow = True
    if not old: ob = bpy.data.objects.new('Sun', l); s.collection.objects.link(ob); ob.rotation_euler = Vector(SUN).to_track_quat('Z', 'Y').to_euler()


def camera(pos, look, fov=52., near=.1, far=600.):
    s = bpy.context.scene; ob = bpy.data.objects.get('Cam')
    if not ob: ob = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); s.collection.objects.link(ob)
    c = ob.data; c.type = 'PERSP'; c.sensor_fit = 'VERTICAL'; c.angle = math.radians(fov); c.clip_start = near; c.clip_end = far; ob.location = pos; ob.rotation_euler = (Vector(look) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler(); s.camera = ob; return ob


def setup(w=1280, h=720, samples=8):
    s = bpy.context.scene; s.render.engine = 'BLENDER_EEVEE'; s.eevee.taa_render_samples = samples; s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100; s.view_settings.view_transform = 'Standard'; s.view_settings.look = 'None'; s.render.image_settings.file_format = 'JPEG'; s.render.image_settings.quality = 92; s.render.film_transparent = False; s.eevee.use_shadows = True


def render(path): bpy.context.scene.render.filepath = str(path); bpy.ops.render.render(write_still=True)


MATERIALS = {
    'M_Arch': dict(kind='opaque', color='#FFFFFF', shade='#C2BBE6', tex='trim.png', night=0),
    'M_Floor': dict(kind='ground', color='#FFFFFF', shade='#C8C3EA', tex='floor.png', night=0),
    'M_Window': dict(kind='window', color='#FFFFFF', shade='#DAD3F2', tex='windows.png', night=1.6),
    'M_Sky': dict(kind='window', color='#FFFFFF', shade='#E2DEF6', tex='sky.png', night=.7),
    'M_Sign': dict(kind='sign', color='#FFFFFF', shade='#E0DAF5', tex='signs.png', night=1.8),
    'M_Prop': dict(kind='opaque', color='#FFFFFF', shade='#C6BFE8', tex='props.png', night=0),
    'M_Cloth': dict(kind='opaque', color='#FFFFFF', shade='#C6BFE8', tex='trim.png', night=0),
    'M_Glass': dict(kind='glass', color='#E4F0FC', shade='#C9CDF0', tex='trim.png', alpha=.26, night=0),
    'M_Plaster': dict(kind='opaque', color='#FFFDFA', shade='#BFB4DA', tex='props.png', night=0),
    'M_Paper': dict(kind='cutout', color='#FFFFFF', shade='#CFC9EC', tex='slips.png', night=.2),
    'M_Leaf': dict(kind='cutout', color='#FFFFFF', shade='#A79FD2', tex='leaf.png', night=0),
    'M_Stele': dict(kind='opaque', color='#FFFFFF', shade='#C3BCE4', tex='stele.png', night=0),
    'M_Crack': dict(kind='sign', color='#FFFFFF', shade='#EDE8FA', tex='crack.png', night=.9),
    'M_Clock': dict(kind='sign', color='#FFFFFF', shade='#D9D3F2', tex='clock.png', night=1.3),
    'M_Cloud': dict(kind='opaque', color='#FFFFFF', shade='#CFCBF0', tex='cloud.png', night=0),
    'M_Water': dict(kind='water', color='#FFFFFF', shade='#C4C6EE', tex='water.png', night=.2),
    'M_Lamp': dict(kind='lamp', color='#FFF6DE', shade='#FFEFC8', tex='cloud.png', night=2.4),
}
