"""建模 -> FBX、碰撞、远景、layout.json、materials.json、.blend。

python export.py <产物目录> <blend 路径> <期望值.json>      贴图要先由 paint.py 画进 <产物目录>/tex
FBX 的设置和坐标约定照抄 assets/scenes/cache_sea_deep/export_fbx.py。
"""
import datetime, json, math, os, sys, types
from collections import Counter
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import meshio

KEY = 'residential'
SCENE_ROTATION = Matrix.Diagonal((-1., -1., 1., 1.))        # 绕 Z 转 180°，写成精确值
SETTINGS = dict(axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_UNITS',
                bake_space_transform=True, mesh_smooth_type='FACE', object_types={'MESH', 'EMPTY'},
                use_selection=True, add_leaf_bones=False, bake_anim=False, use_mesh_modifiers=True,
                path_mode='STRIP', use_custom_props=True)


def freeze_clock():
    """FBX 头里会写当前时间；固定下来，重跑才能逐字节一致。"""
    from io_scene_fbx import export_fbx_bin as m

    class T(datetime.datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 4, 5, 15, 0, 0)
    for n in ('datetime',):
        if hasattr(m, n):
            setattr(m, n, types.SimpleNamespace(datetime=T, timezone=datetime.timezone, timedelta=datetime.timedelta))


def bounds(objs, m=None):
    m = m or Matrix.Identity(4)
    p = np.concatenate([np.array([tuple(m @ (o.matrix_world @ Vector(c))) for c in o.bound_box]) for o in objs])
    return dict(min=p.min(0).round(5).tolist(), max=p.max(0).round(5).tolist())


def export(path, root, objs):
    """转 180° 直接写进网格数据，物体上只剩平移：活动件在 Unity 里的本地轴才和 layout.json 的轴一致。"""
    def turn():
        for o in objs:
            o.data.transform(SCENE_ROTATION)
            o.location = SCENE_ROTATION @ o.location
        bpy.context.view_layer.update()
    turn()
    bpy.ops.object.select_all(action='DESELECT')
    for o in [root] + objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = root
    bpy.ops.export_scene.fbx(filepath=str(path), **SETTINGS)
    turn()


def snapshot(objs):
    return dict(bounds=bounds(objs), rotated_bounds=bounds(objs, SCENE_ROTATION),
                triangles=sum(len(o.data.polygons) for o in objs),
                objects={o.name: dict(origin=[round(c, 5) for c in o.matrix_world.translation], tris=len(o.data.polygons), slots=[s.material.name for s in o.material_slots],
                                      faces=dict(sorted(Counter(o.data.materials[p.material_index].name for p in o.data.polygons).items())),
                                      box=bounds([o])) for o in objs})


def group(name):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    r = bpy.data.objects.new(name, None)
    c.objects.link(r)
    return c, r


def tree_of(ds):
    vs, ts, o = [], [], 0
    for d in ds:
        vs.append(d['V'])
        ts.append(d['T'] + o)
        o += len(d['V'])
    return BVHTree.FromPolygons([tuple(p) for p in np.concatenate(vs).tolist()], np.concatenate(ts).tolist(), all_triangles=True)


def dress(M, tex, blend):
    """给 .blend 里的材质接上贴图，打开就能看；FBX 导出时不带这些。"""
    for n, d in meshio.MATS.items():
        m = M[n]
        m.use_nodes = True
        t = m.node_tree
        t.nodes.clear()
        out = t.nodes.new('ShaderNodeOutputMaterial')
        b = t.nodes.new('ShaderNodeBsdfPrincipled')
        b.inputs['Roughness'].default_value = 1.
        b.inputs['Specular IOR Level'].default_value = 0.
        t.links.new(b.outputs[0], out.inputs[0])
        c = m.diffuse_color
        b.inputs['Base Color'].default_value = c
        if d['tex']:
            im = bpy.data.images.load(str(Path(tex) / d['tex']), check_existing=True)
            im.filepath = '//' + os.path.relpath(Path(tex) / d['tex'], Path(blend).parent)
            x = t.nodes.new('ShaderNodeTexImage')
            x.image = im
            t.links.new(x.outputs[0], b.inputs['Base Color'])
            if d['kind'] == 'cutout':
                t.links.new(x.outputs[1], b.inputs['Alpha'])
        if d['kind'] == 'glass':
            b.inputs['Alpha'].default_value = d['alpha']
        if d['kind'] == 'lamp':
            b.inputs['Emission Color'].default_value = c
            b.inputs['Emission Strength'].default_value = 1.


def main(out, blend, expect):
    from shots import objects
    from town import town
    from layout import layout
    out = Path(out)
    reg = meshio.full_reg(json.load(open(os.environ.get('REG', out / 'tex' / 'reg.json'))))
    k = town(reg)
    freeze_clock()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = 'METRIC'
    bpy.context.scene.unit_settings.scale_length = 1
    M = {}
    for n, d in meshio.MATS.items():
        M[n] = bpy.data.materials.new(n)
        h = d['color'].lstrip('#')
        M[n].diffuse_color = [((int(h[i:i + 2], 16) / 255 + .055) / 1.055) ** 2.4 for i in (0, 2, 4)] + [1.]
        M[n].use_backface_culling = d['kind'] != 'cutout'
    exp = {}
    # 主模型
    c, r = group(KEY)
    main_ = objects(k, M, c, r)
    # 碰撞体
    c, r2 = group(KEY + '_col')
    cd = meshio.arrays(k.col)
    cols = [meshio.make('C_static', cd, M, c, root=r2)]
    for n, (s, o) in k.colobjs.items():
        cols.append(meshio.make(n, meshio.arrays(s), M, c, o, r2))
    # 远景
    c, r3 = group(KEY + '_far')
    fd = meshio.arrays(k.far)
    fd['R'] = meshio.bake_ao(fd, [fd], 2)
    far = [meshio.make('Far', fd, M, c, root=r3)]
    bpy.context.view_layer.update()
    for f, r_, objs in ((KEY + '.fbx', bpy.data.objects[KEY], main_), (KEY + '_col.fbx', r2, cols), (KEY + '_far.fbx', r3, far)):
        exp[f] = snapshot(objs)
        export(out / f, r_, objs)
        print('  %-22s %7d 面 %6.1f MB' % (f, exp[f]['triangles'], (out / f).stat().st_size / 1e6))
    # layout 和材质表
    bvh = tree_of([cd])

    def floor(x, y, z):
        x, y = max(-72.98, min(72.98, x)), max(-72.98, min(72.98, y))      # 口子的点正好在边界上
        h = bvh.ray_cast(Vector((x, y, z + 1.)), Vector((0, 0, -1)), 3.)
        assert h[0] is not None and h[1].z > .5, ('脚下没有地', x, y, z)
        return h[0].z
    L = layout(k, floor)
    json.dump(L, open(out / 'layout.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    json.dump({n: {q: v for q, v in d.items()} for n, d in meshio.MATS.items()}, open(out / 'materials.json', 'w'), ensure_ascii=False, indent=1)
    exp['tags'] = {t: v for t, v in sorted(getattr(k, 'counts', {}).items())}
    json.dump(exp, open(expect, 'w'), ensure_ascii=False)
    if blend and blend != '-':
        for n in (KEY + '_col', KEY + '_far'):
            bpy.context.view_layer.layer_collection.children[n].hide_viewport = True
        dress(M, out / 'tex', blend)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(blend), compress=True, relative_remap=False)
        print('  blend %.1f MB' % (os.path.getsize(blend) / 1e6))


if __name__ == '__main__':
    main(*sys.argv[1:4])
