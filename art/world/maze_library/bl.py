"""静默书库：Blender 侧。把 Geo 缓冲变成网格、预览材质和渲染（两段平涂，照规格的公式在编码空间里相乘）。"""
import math
import numpy as np
import bpy
from kit import MATS

# 材质表：键就是 materials.json 的内容；预览直接读它，保证所见即所交
MATERIALS = {
    'M_Books':      dict(kind='opaque', color='#FFFFFF', shade='#9A83A8', tex='books.png', night=0),
    'M_Trim':       dict(kind='opaque', color='#FFFFFF', shade='#9C82A2', tex='trim.png', night=0),
    'M_Cards':      dict(kind='opaque', color='#FFFFFF', shade='#8F86B4', tex='cards.png', night=0),
    'M_Mail':       dict(kind='opaque', color='#FFFFFF', shade='#9A83A8', tex='mail.png', night=0),
    'M_FloorWood':  dict(kind='ground', color='#FFFFFF', shade='#9A80A2', tex='floor_wood.png', night=0),
    'M_FloorDeep':  dict(kind='ground', color='#FFFFFF', shade='#8C84B2', tex='floor_deep.png', night=0),
    'M_FloorNight': dict(kind='ground', color='#FFFFFF', shade='#8E84AE', tex='floor_night.png', night=0),
    'M_Carpet':     dict(kind='ground', color='#FFFFFF', shade='#9A7EA4', tex='carpet.png', night=0),
    'M_Foliage':    dict(kind='cutout', color='#FFFFFF', shade='#A294C4', tex='foliage.png', night=0),
    'M_Glow':       dict(kind='lamp', color='#FFFFFF', shade='#E6CDD8', tex='glow.png', night=1.6),
    'M_Sign':       dict(kind='sign', color='#FFFFFF', shade='#B8A2BC', tex='sign.png', night=0.8),
    'M_Glass':      dict(kind='glass', color='#BFD6FF', shade='#9FB2EA', tex='', night=0.3, alpha=0.16),
    'M_Beam':       dict(kind='glass', color='#DDE7FF', shade='#C3CFF6', tex='', night=0.3, alpha=0.07),
}

def finish(buf, origin=(0, 0, 0)):
    """四边形缓冲 → 焊接好的三角网格数组。"""
    n = buf.n; P = buf.P[:n] - np.asarray(origin, float); d = np.cross(P[:, 2] - P[:, 0], P[:, 3] - P[:, 1]); l = np.linalg.norm(d, axis=1, keepdims=True); flat = d / np.maximum(l, 1e-12)
    N = np.where(buf.S[:n, None, None], buf.N[:n], np.repeat(flat[:, None, :], 4, 1)); N = N / np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-9)
    alt = np.linalg.norm(P[:, 1] - P[:, 3], axis=1) < np.linalg.norm(P[:, 0] - P[:, 2], axis=1) - 1e-6                  # 走较短的对角线
    I = np.where(alt[:, None, None], np.array([[[0, 1, 3], [1, 2, 3]]]), np.array([[[0, 1, 2], [0, 2, 3]]])).reshape(-1, 3); q = np.repeat(np.arange(n), 2)
    A = P[q, I[:, 0]]; B = P[q, I[:, 1]]; C = P[q, I[:, 2]]; ok = np.linalg.norm(np.cross(B - A, C - A), axis=1) > 2e-7; q, I = q[ok], I[ok]
    pick = lambda X: X[q[:, None], I]
    V = pick(P).reshape(-1, 3); key = np.round(V * 1e4).astype(np.int64); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1)
    order = np.argsort(first, kind='stable'); rank = np.empty(len(order), np.int64); rank[order] = np.arange(len(order))
    T = rank[inv].reshape(-1, 3); good = (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])
    v, T = V[first[order]], T[good]; _, f1 = np.unique(np.sort(T, 1), axis=0, return_index=True); twin = np.ones(len(T), bool); twin[f1] = False      # 正反两片不能共用同样的三个顶点，导入时会被当成重复面丢掉
    if twin.any(): k = int(twin.sum()); v = np.concatenate([v, v[T[twin].ravel()]]); T = T.copy(); T[twin] = np.arange(k * 3).reshape(-1, 3) + len(v) - k * 3
    return dict(v=v, t=T, uv=pick(buf.UV[:n])[good], c=pick(buf.C[:n])[good], n=pick(N)[good], m=buf.M[:n][q][good])

def slots(m): return [i for i in range(len(MATS)) if (m == i).any()]

def make_mesh(name, d, mats, extra_n=False):
    """建 bpy 网格：UV0、Col（R 环境光遮蔽 / G 摆动 / B 随机 / A=1）、自定义法线、材质槽。"""
    me = bpy.data.meshes.new(name); nv, nt = len(d['v']), len(d['t']); me.vertices.add(nv); me.loops.add(nt * 3); me.polygons.add(nt)
    me.vertices.foreach_set('co', d['v'].astype(np.float32).ravel()); me.loops.foreach_set('vertex_index', d['t'].astype(np.int32).ravel()); me.polygons.foreach_set('loop_start', np.arange(nt, dtype=np.int32) * 3)
    if 'm' in d:
        use = slots(d['m']); lut = np.zeros(len(MATS), np.int32)
        for k, i in enumerate(use): me.materials.append(mats[MATS[i]]); lut[i] = k
        me.polygons.foreach_set('material_index', lut[d['m']])
    me.polygons.foreach_set('use_smooth', np.ones(nt, bool)); me.update(calc_edges=True)
    if 'uv' in d:
        me.uv_layers.new(name='UVMap').uv.foreach_set('vector', d['uv'].astype(np.float32).ravel())
        col = np.ones((nt * 3, 4), np.float32); col[:, :3] = d['c'].reshape(-1, 3); a = me.color_attributes.new(name='Col', type='BYTE_COLOR', domain='CORNER'); a.data.foreach_set('color_srgb', col.ravel()); me.color_attributes.active_color = a; me.color_attributes.render_color_index = 0
    if 'n' in d: me.normals_split_custom_set(d['n'].reshape(-1, 3).astype(np.float32))
    if extra_n: me.attributes.new('PN', 'FLOAT_VECTOR', 'CORNER').data.foreach_set('vector', d['n'].astype(np.float32).ravel())
    return me

# ==================================================================== 预览材质
def hexrgb(c): c = c.lstrip('#'); return tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))
LIGHT = np.array([-0.42, -0.50, 0.76]); LIGHT /= np.linalg.norm(LIGHT)
NLAMP = 14

def node(nt, kind, op=None, **kw):
    n = nt.nodes.new(kind)
    if op: n.operation = op
    for k, v in kw.items(): setattr(n, k, v)
    return n
def wire(nt, src, dst): nt.links.new(src, dst)

def lamp_group():
    """夜景灯池：离镜头最近的十几盏灯，按距离分两级亮度。位置每个镜头更新。"""
    g = bpy.data.node_groups.new('LampPool', 'ShaderNodeTree'); g.interface.new_socket('Color', in_out='OUTPUT', socket_type='NodeSocketVector'); geo = node(g, 'ShaderNodeNewGeometry'); at = node(g, 'ShaderNodeAttribute', attribute_name='PN'); out = node(g, 'NodeGroupOutput'); acc = None
    for i in range(NLAMP):
        pos = node(g, 'ShaderNodeCombineXYZ'); pos.name = f'pos{i}'; col = node(g, 'ShaderNodeCombineXYZ'); col.name = f'col{i}'; rad = node(g, 'ShaderNodeValue'); rad.name = f'rad{i}'
        sub = node(g, 'ShaderNodeVectorMath', 'SUBTRACT'); wire(g, pos.outputs[0], sub.inputs[0]); wire(g, geo.outputs['Position'], sub.inputs[1]); ln = node(g, 'ShaderNodeVectorMath', 'LENGTH'); wire(g, sub.outputs[0], ln.inputs[0]); nrm = node(g, 'ShaderNodeVectorMath', 'NORMALIZE'); wire(g, sub.outputs[0], nrm.inputs[0])
        dot = node(g, 'ShaderNodeVectorMath', 'DOT_PRODUCT'); wire(g, nrm.outputs[0], dot.inputs[0]); wire(g, at.outputs['Vector'], dot.inputs[1]); st = node(g, 'ShaderNodeMapRange'); st.inputs[1].default_value = -.05; st.inputs[2].default_value = .25; st.inputs[3].default_value = .35; wire(g, dot.outputs['Value'], st.inputs[0])
        dv = node(g, 'ShaderNodeMath', 'DIVIDE'); wire(g, ln.outputs['Value'], dv.inputs[0]); wire(g, rad.outputs[0], dv.inputs[1]); mr = node(g, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); mr.inputs[1].default_value = 1.05; mr.inputs[2].default_value = .15; wire(g, dv.outputs[0], mr.inputs[0])
        mu = node(g, 'ShaderNodeMath', 'MULTIPLY'); wire(g, mr.outputs[0], mu.inputs[0]); wire(g, st.outputs[0], mu.inputs[1]); sc = node(g, 'ShaderNodeVectorMath', 'SCALE'); wire(g, col.outputs[0], sc.inputs[0]); wire(g, mu.outputs[0], sc.inputs['Scale'])
        if acc is None: acc = sc
        else: ad = node(g, 'ShaderNodeVectorMath', 'ADD'); wire(g, acc.outputs[0], ad.inputs[0]); wire(g, sc.outputs[0], ad.inputs[1]); acc = ad
    wire(g, acc.outputs[0], out.inputs[0]); return g

def preview_materials(texdir, mode='day', clay=False, normal='PN'):
    """mode: day / night；clay=True 出白模。背面剔除按 Unity 的单面规则，镂空和玻璃两面可见。"""
    out = {}; pool = lamp_group() if mode == 'night' else None; amb = (.30, .31, .52)
    for name, m in MATERIALS.items():
        mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); kind = m['kind']; src = node(nt, 'ShaderNodeAttribute', attribute_name='PN').outputs['Vector'] if normal == 'PN' else node(nt, 'ShaderNodeNewGeometry').outputs['Normal']; dot = node(nt, 'ShaderNodeVectorMath', 'DOT_PRODUCT'); dot.inputs[1].default_value = LIGHT; wire(nt, src, dot.inputs[0]); st = node(nt, 'ShaderNodeMapRange'); st.inputs[1].default_value = .10; st.inputs[2].default_value = .14; wire(nt, dot.outputs['Value'], st.inputs[0])
        lit = node(nt, 'ShaderNodeMix', data_type='VECTOR'); lit.inputs[4].default_value = hexrgb(m['shade'] if not clay else '#B9ACCB'); lit.inputs[5].default_value = hexrgb(m['color'] if not clay else '#F3EEE6'); wire(nt, st.outputs[0], lit.inputs[0]); cur = lit.outputs[1]; alpha = None
        if m['tex']:
            im = bpy.data.images.load(str(texdir / m['tex']), check_existing=True); im.colorspace_settings.name = 'Non-Color'; im.alpha_mode = 'CHANNEL_PACKED'; tx = node(nt, 'ShaderNodeTexImage', image=im); alpha = tx.outputs['Alpha']
            if not clay: mu = node(nt, 'ShaderNodeVectorMath', 'MULTIPLY'); wire(nt, cur, mu.inputs[0]); wire(nt, tx.outputs['Color'], mu.inputs[1]); cur = mu.outputs[0]
        base = cur; ca = node(nt, 'ShaderNodeAttribute', attribute_name='Col'); sp = node(nt, 'ShaderNodeSeparateColor'); wire(nt, ca.outputs['Color'], sp.inputs[0]); enc = node(nt, 'ShaderNodeMath', 'POWER'); enc.inputs[1].default_value = 1 / 2.2; wire(nt, sp.outputs[0], enc.inputs[0])
        if mode == 'night':
            gl = node(nt, 'ShaderNodeGroup', node_tree=pool); ad = node(nt, 'ShaderNodeVectorMath', 'ADD'); ad.inputs[0].default_value = amb; wire(nt, gl.outputs[0], ad.inputs[1]); mu = node(nt, 'ShaderNodeVectorMath', 'MULTIPLY'); wire(nt, cur, mu.inputs[0]); wire(nt, ad.outputs[0], mu.inputs[1]); cur = mu.outputs[0]
        sc = node(nt, 'ShaderNodeVectorMath', 'SCALE'); wire(nt, cur, sc.inputs[0]); wire(nt, enc.outputs[0], sc.inputs['Scale']); cur = sc.outputs[0]
        if mode == 'night' and m['night'] and not clay: e = node(nt, 'ShaderNodeVectorMath', 'SCALE'); wire(nt, base, e.inputs[0]); e.inputs['Scale'].default_value = min(1.05, .55 + .3 * m['night']); mx = node(nt, 'ShaderNodeVectorMath', 'MAXIMUM'); wire(nt, cur, mx.inputs[0]); wire(nt, e.outputs[0], mx.inputs[1]); cur = mx.outputs[0]
        sep = node(nt, 'ShaderNodeSeparateXYZ'); wire(nt, cur, sep.inputs[0]); com = node(nt, 'ShaderNodeCombineXYZ')
        for i in range(3): pw = node(nt, 'ShaderNodeMath', 'POWER'); pw.inputs[1].default_value = 2.2; wire(nt, sep.outputs[i], pw.inputs[0]); wire(nt, pw.outputs[0], com.inputs[i])
        em = node(nt, 'ShaderNodeEmission'); wire(nt, com.outputs[0], em.inputs[0]); tr = node(nt, 'ShaderNodeBsdfTransparent'); mix = node(nt, 'ShaderNodeMixShader'); o = node(nt, 'ShaderNodeOutputMaterial'); wire(nt, em.outputs[0], mix.inputs[1]); wire(nt, tr.outputs[0], mix.inputs[2]); wire(nt, mix.outputs[0], o.inputs[0]); geo = node(nt, 'ShaderNodeNewGeometry')
        if kind == 'cutout': lt = node(nt, 'ShaderNodeMath', 'LESS_THAN'); lt.inputs[1].default_value = .5; wire(nt, alpha, lt.inputs[0]); wire(nt, lt.outputs[0], mix.inputs[0])
        elif kind == 'glass': mix.inputs[0].default_value = 1 - m['alpha']
        else: wire(nt, geo.outputs['Backfacing'], mix.inputs[0])
        out[name] = mat
    return out, pool

def background(sc, mode='day'):
    """潜空间的天：下暖上冷。白天是暖灰紫，夜里压成墨蓝到梅紫。"""
    w = bpy.data.worlds.new('sky'); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); tc = node(nt, 'ShaderNodeTexCoord'); sp = node(nt, 'ShaderNodeSeparateXYZ'); wire(nt, tc.outputs['Generated'], sp.inputs[0]); r = node(nt, 'ShaderNodeValToRGB'); wire(nt, sp.outputs[2], r.inputs[0]); e = r.color_ramp.elements
    stops = {'day': ((0, '#C98B62'), (.10, '#A8708A'), (.30, '#5E5590'), (.75, '#2F3A6E')), 'night': ((0, '#4A2A44'), (.12, '#33284E'), (.35, '#1D2348'), (.8, '#121833'))}[mode]
    while len(e) < len(stops): e.new(.5)
    for q, (p, c) in zip(e, stops): q.position = p; q.color = (*[v ** 2.2 for v in hexrgb(c)], 1)
    bg = node(nt, 'ShaderNodeBackground'); wire(nt, r.outputs[0], bg.inputs[0]); o = node(nt, 'ShaderNodeOutputWorld'); wire(nt, bg.outputs[0], o.inputs[0])

def setup_scene(w=1280, h=720, samples=12):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = samples; c.use_denoising = False; c.max_bounces = 0; c.transparent_max_bounces = 24; c.use_adaptive_sampling = False; c.pixel_filter_type = 'BLACKMAN_HARRIS'; sc.render.use_persistent_data = True; sc.render.resolution_x = w; sc.render.resolution_y = h; sc.render.resolution_percentage = 100; sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.render.image_settings.file_format = 'PNG'
    cam = bpy.data.cameras.new('cam'); ob = bpy.data.objects.new('cam', cam); sc.collection.objects.link(ob); sc.camera = ob; cam.clip_start = .05; cam.clip_end = 600; return sc, ob

def aim(ob, eye, at, fov=55, ortho=None):
    from mathutils import Vector
    ob.location = eye; ob.rotation_euler = (Vector(at) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler(); ob.data.type = 'ORTHO' if ortho else 'PERSP'
    if ortho: ob.data.ortho_scale = ortho
    else: ob.data.sensor_fit = 'VERTICAL'; ob.data.angle = math.radians(fov)

def set_lamps(pool, lamps, eye, at):
    """lamps: [(x,y,z,r,(颜色))]；挑离视线中段最近的若干盏。"""
    e, a = np.asarray(eye, float), np.asarray(at, float); d = (a - e) / max(1e-6, np.linalg.norm(a - e)); score = []
    for i, l in enumerate(lamps):
        v = np.asarray(l[:3]) - e; t = float(np.dot(v, d)); score.append((max(0, -t) * 3 + max(0, t) * .55 + np.linalg.norm(v - d * max(0, t)) * 1.0, i))
    pickd = [lamps[i] for _, i in sorted(score)[:NLAMP]]
    for i in range(NLAMP):
        p, c, r = pool.nodes[f'pos{i}'], pool.nodes[f'col{i}'], pool.nodes[f'rad{i}']
        if i < len(pickd): l = pickd[i]; r.outputs[0].default_value = l[3] * 1.15; [setattr(p.inputs[k], 'default_value', l[k]) for k in range(3)]; [setattr(c.inputs[k], 'default_value', l[4][k] * .85) for k in range(3)]
        else: r.outputs[0].default_value = .01; [setattr(c.inputs[k], 'default_value', 0) for k in range(3)]
