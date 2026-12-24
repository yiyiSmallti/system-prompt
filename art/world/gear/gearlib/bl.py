"""Blender 侧：数组 ↔ 网格、FBX 导出（SETTINGS 照抄 cache_sea_deep/export_fbx.py）、回导、存 .blend。"""
import datetime
import math
import os
import bpy
import numpy as np
from mathutils import Matrix

SETTINGS = dict(axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_UNITS',
                bake_space_transform=True, mesh_smooth_type='FACE', object_types={'MESH', 'EMPTY'},
                use_selection=True, add_leaf_bones=False, bake_anim=False, use_mesh_modifiers=True,
                path_mode='STRIP', use_custom_props=True)
STAMP = datetime.datetime(2026, 12, 24, 3, 0, 0)       # 文件头里的时间写死，重跑逐字节一致


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.unit_settings.system = 'METRIC'
    s.unit_settings.scale_length = 1
    try:
        bpy.ops.preferences.addon_enable(module='io_scene_fbx')
    except Exception:
        pass
    import io_scene_fbx.export_fbx_bin as X
    if not getattr(X, '_gear_fixed', False):
        org = X.fbx_header_elements

        def fixed(root, scene_data, time=None):
            return org(root, scene_data, STAMP)
        X.fbx_header_elements = fixed
        X._gear_fixed = True


def material(name):
    return bpy.data.materials.get(name) or bpy.data.materials.new(name)


def mesh_object(name, a, coll=None):
    """a: dict(V,T,N,UV,COL,MAT)。"""
    me = bpy.data.meshes.new(name)
    V, T = a['V'], a['T']
    me.vertices.add(len(V))
    me.vertices.foreach_set('co', V.astype(np.float32).ravel())
    me.loops.add(len(T) * 3)
    me.loops.foreach_set('vertex_index', T.astype(np.int32).ravel())
    me.polygons.add(len(T))
    me.polygons.foreach_set('loop_start', np.arange(len(T), dtype=np.int32) * 3)
    names = list(dict.fromkeys(a['MAT'].tolist()))
    for n in names:
        me.materials.append(material(n))
    ix = {n: i for i, n in enumerate(names)}
    me.polygons.foreach_set('material_index', np.array([ix[m] for m in a['MAT'].tolist()], np.int32))
    me.update(calc_edges=True)
    uv = me.uv_layers.new(name='UV0')
    uv.data.foreach_set('uv', a['UV'].astype(np.float32).ravel())
    col = me.color_attributes.new(name='Col', type='BYTE_COLOR', domain='CORNER')
    col.data.foreach_set('color_srgb', a['COL'].astype(np.float32).ravel())
    me.color_attributes.active_color = col
    me.color_attributes.render_color_index = 0
    me.polygons.foreach_set('use_smooth', np.ones(len(T), bool))
    me.normals_split_custom_set(a['N'].reshape(-1, 3).astype(np.float32).tolist())
    me.update()
    ob = bpy.data.objects.new(name, me)
    (coll or bpy.context.scene.collection).objects.link(ob)
    return ob


def build_item(iid, arr, coll=None):
    root = bpy.data.objects.new(iid, None)
    root.empty_display_size = 0.02
    (coll or bpy.context.scene.collection).objects.link(root)
    obs = []
    for k, a in arr.items():
        name = f'{iid}_mesh' if k == 'main' else f'A_{iid}_{k}'
        piv = a.get('pivot')
        b = dict(a)
        if piv is not None:
            b['V'] = a['V'] - np.asarray(piv)
        ob = mesh_object(name, b, coll)
        ob.parent = root
        if piv is not None:
            ob.location = piv
        obs.append(ob)
    bpy.context.view_layer.update()
    return root, obs


def export(path, root, obs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in [root] + obs:
        o.hide_set(False)
        o.select_set(True)
    bpy.context.view_layer.objects.active = root
    bpy.ops.export_scene.fbx(filepath=str(path), **SETTINGS)


def reimport(path):
    """空场景里回导，返回 (数组, 事实)。"""
    reset()
    bpy.ops.import_scene.fbx(filepath=str(path), use_custom_normals=True)
    bpy.context.view_layer.update()
    obs = list(bpy.context.scene.objects)
    roots = [o for o in obs if o.parent is None]
    meshes = sorted([o for o in obs if o.type == 'MESH'], key=lambda o: o.name)
    facts = dict(roots=[(o.name, o.type) for o in roots], local_raw=raw_transforms(path),
                 meshes=[o.name for o in meshes], direct=all(o.parent in roots for o in meshes), materials=[], uv=[], col=[], tri=True, local=[])
    out = {}
    pid = 0
    for o in meshes:
        me = o.data
        n = len(me.polygons)
        facts['tri'] &= all(p.loop_total == 3 for p in me.polygons)
        facts['uv'].append([u.name for u in me.uv_layers])
        facts['col'].append([(c.name, c.data_type, c.domain) for c in me.color_attributes])
        facts['local'].append([list(r) for r in o.matrix_local])
        facts['materials'] += [m.name for m in me.materials]
        M = np.array(o.matrix_world)
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get('co', co)
        V = co.reshape(-1, 3).astype(float) @ M[:3, :3].T + M[:3, 3]
        vi = np.empty(n * 3, np.int32)
        me.loops.foreach_get('vertex_index', vi)
        nr = np.empty(n * 9, np.float32)
        me.corner_normals.foreach_get('vector', nr)
        R = M[:3, :3] / np.cbrt(abs(np.linalg.det(M[:3, :3])))
        uv = np.empty(n * 6, np.float32)
        me.uv_layers[0].data.foreach_get('uv', uv)
        cl = np.empty(n * 12, np.float32)
        me.color_attributes[0].data.foreach_get('color_srgb', cl)
        mi = np.empty(n, np.int32)
        me.polygons.foreach_get('material_index', mi)
        names = [m.name for m in me.materials]
        key = o.name
        # 连通壳编号（按顶点号）
        T = vi.reshape(-1, 3)
        p = components(T, len(V)) + pid
        pid = int(p.max()) + 1 if len(p) else pid
        out[key] = dict(V=V, T=T, N=nr.reshape(-1, 3, 3).astype(float) @ R.T, UV=uv.reshape(-1, 3, 2).astype(float), COL=cl.reshape(-1, 3, 4).astype(float),
                        MAT=np.array([names[i] for i in mi]), PID=p)
    return out, facts


def raw_transforms(path):
    """直接读 FBX 里写的 Lcl 变换（Unity 看到的就是它），不受 Blender 导入器换轴影响。"""
    from io_scene_fbx import parse_fbx
    root, _ = parse_fbx.parse(str(path), use_namedtuple=True)
    out = {}
    for e in root.elems:
        if e.id != b'Objects':
            continue
        for m in e.elems:
            if m.id != b'Model':
                continue
            r = dict(t=[0.0] * 3, r=[0.0] * 3, s=[1.0] * 3)
            for p in m.elems:
                if p.id == b'Properties70':
                    for q in p.elems:
                        k = {b'Lcl Translation': 't', b'Lcl Rotation': 'r', b'Lcl Scaling': 's'}.get(q.props[0])
                        if k:
                            r[k] = [round(float(v), 6) for v in q.props[4:7]]
            out[m.props[1].split(b'\x00')[0].decode()] = r
    return out


def components(T, n):
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    r = np.concatenate([T[:, 0], T[:, 1]])
    c = np.concatenate([T[:, 1], T[:, 2]])
    g = coo_matrix((np.ones(len(r)), (r, c)), shape=(n, n))
    _, lab = connected_components(g, directed=False)
    return lab[T[:, 0]]


# ------------------------------------------------------------------ .blend 里的预览材质

def node_material(name, spec, texdir):
    """两段平涂：N·L 硬边；亮 = color×贴图，暗 = shade×贴图，再乘顶点色 R。视图变换用 Raw。"""
    m = material(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N, Lk = nt.nodes, nt.links

    def h(c):
        c = c.lstrip('#')
        return tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (1,)

    def nd(t, x, y, **kw):
        n = N.new(t)
        n.location = (x, y)
        for k, v in kw.items():
            setattr(n, k, v)
        return n
    out = nd('ShaderNodeOutputMaterial', 900, 0)
    em = nd('ShaderNodeEmission', 500, 0)
    if spec.get('tex'):
        im = bpy.data.images.get(spec['tex']) or bpy.data.images.load(os.path.join(texdir, spec['tex']))
        im.colorspace_settings.name = 'Non-Color'
        tx = nd('ShaderNodeTexImage', -700, 200, image=im)
        tcol = tx.outputs['Color']
    else:
        w = nd('ShaderNodeRGB', -700, 200)
        w.outputs[0].default_value = (1, 1, 1, 1)
        tcol = w.outputs[0]

    def mul(a, b, x, y):
        n = nd('ShaderNodeMix', x, y, data_type='RGBA', blend_type='MULTIPLY')
        n.inputs['Factor'].default_value = 1
        for s, v in ((n.inputs[6], a), (n.inputs[7], b)):
            if isinstance(v, tuple):
                s.default_value = v
            else:
                Lk.new(v, s)
        return n.outputs[2]
    if spec['kind'] == 'lamp':
        Lk.new(mul(tcol, h(spec['color']), -100, 100), em.inputs['Color'])
    else:
        g = nd('ShaderNodeNewGeometry', -900, -200)
        d = nd('ShaderNodeVectorMath', -700, -200, operation='DOT_PRODUCT')
        L = np.array([0.45, -0.62, 0.64])
        d.inputs[1].default_value = tuple(L / np.linalg.norm(L))
        Lk.new(g.outputs['Normal'], d.inputs[0])
        r = nd('ShaderNodeMapRange', -500, -200, clamp=True)
        r.inputs['From Min'].default_value = -0.04
        r.inputs['From Max'].default_value = 0.08
        Lk.new(d.outputs['Value'], r.inputs['Value'])
        mx = nd('ShaderNodeMix', -300, -100, data_type='RGBA')
        Lk.new(r.outputs[0], mx.inputs['Factor'])
        mx.inputs[6].default_value = h(spec['shade'])
        mx.inputs[7].default_value = h(spec['color'])
        c = mul(tcol, mx.outputs[2], -100, 100)
        va = nd('ShaderNodeVertexColor', -500, -450, layer_name='Col')
        sp = nd('ShaderNodeSeparateColor', -300, -450)
        Lk.new(va.outputs['Color'], sp.inputs[0])
        pw = nd('ShaderNodeMath', -100, -450, operation='POWER')
        pw.inputs[1].default_value = 1 / 2.2
        Lk.new(sp.outputs[0], pw.inputs[0])
        cb = nd('ShaderNodeCombineColor', 60, -450)
        for i in range(3):
            Lk.new(pw.outputs[0], cb.inputs[i])
        Lk.new(mul(c, cb.outputs[0], 250, 0), em.inputs['Color'])
    if spec['kind'] == 'glass':
        tr = nd('ShaderNodeBsdfTransparent', 500, -150)
        ms = nd('ShaderNodeMixShader', 700, 0)
        ms.inputs[0].default_value = spec.get('alpha', 0.4)
        Lk.new(tr.outputs[0], ms.inputs[1])
        Lk.new(em.outputs[0], ms.inputs[2])
        Lk.new(ms.outputs[0], out.inputs['Surface'])
        try:
            m.surface_render_method = 'BLENDED'
        except Exception:
            pass
    else:
        Lk.new(em.outputs[0], out.inputs['Surface'])
    m.use_backface_culling = spec['kind'] != 'cutout'
    return m


def save_blend(path, items, materials, texdir, place, families):
    """items: {id: 数组}；place: {id: (x,y,z)}，按系列分集合排开。"""
    reset()
    sc = bpy.context.scene
    sc.view_settings.view_transform = 'Raw'
    sc.display_settings.display_device = 'sRGB'
    for fam, ids in families.items():
        c = bpy.data.collections.new(fam)
        sc.collection.children.link(c)
        for iid in ids:
            root, obs = build_item(iid, items[iid], c)
            root.location = place[iid]
    for n, spec in materials.items():
        if bpy.data.materials.get(n):
            node_material(n, spec, texdir)
    for im in bpy.data.images:
        if im.source == 'FILE':
            im.pack()
    cam = bpy.data.cameras.new('Camera')
    co = bpy.data.objects.new('Camera', cam)
    co.location = (0, -7.5, 1.9)
    co.rotation_euler = (math.radians(82), 0, 0)
    cam.lens = 45
    sc.collection.objects.link(co)
    sc.camera = co
    sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in {e.identifier for e in type(sc.render).bl_rna.properties['engine'].enum_items} else sc.render.engine
    sc.render.resolution_x, sc.render.resolution_y = 1600, 900
    w = bpy.data.worlds.new('World')
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value = (0.90, 0.93, 0.98, 1)
    for area in getattr(bpy.context, 'screen', None).areas if getattr(bpy.context, 'screen', None) else []:
        pass
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
