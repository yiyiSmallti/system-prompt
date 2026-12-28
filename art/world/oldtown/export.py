"""写出：.blend、三个 FBX、layout.json、materials.json。FBX 设置照抄 cache_sea_deep。"""
import datetime, json, math, os, types
import numpy as np
import bpy, addon_utils
import bl, mat

SETTINGS = dict(axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_UNITS', bake_space_transform=True, mesh_smooth_type='FACE', object_types={'MESH', 'EMPTY'}, use_selection=True, add_leaf_bones=False, bake_anim=False, use_mesh_modifiers=True, path_mode='STRIP', use_custom_props=True)
CELL = 146 / 3; LEAF = 'M_OT_Leaf'


def split(D):
    """按 48.67 米切块：[(名字, 面掩码, 轴心)]；V_<列>_<行>，列从西到东，行从南到北。"""
    c = D['V'][D['F']].mean(1); q = np.clip(((c[:, :2] + 73) / CELL).astype(int), 0, 2); st = D['OB'] == 0
    return [(f'V_{x}_{y}', st & (q[:, 0] == x) & (q[:, 1] == y), np.zeros(3)) for x in range(3) for y in range(3)] + [(n, D['OB'] == i, np.array(D['objo'][i], float)) for i, n in enumerate(D['objs']) if i]


def objects(D, mats, turn, coll=None):
    """turn 为真时整件绕 Z 转 180 度后应用（写 FBX 用），否则保持 +Y 为北（写 .blend 用）。"""
    s = np.array([-1., -1., 1.]) if turn else np.ones(3); out = []; leaf = mat.NAMES.index(LEAF)
    for n, k, o in split(D):
        if not k.any(): continue
        V, F, _ = bl.compact(D['V'], D['F'][k]); used, mi = np.unique(D['MI'][k], return_inverse=True); NR = bl.normals_of(V, F, D['SM'][k], D['MI'][k], leaf); ob = bl.mesh(n, (V - o) * s, F, D['UV'][k], mi, D['SM'][k], D['COL'][k], [mats[i] for i in used], None if NR is None else NR * s, coll); ob.location = o * s; out.append(ob)
    return out


def write_fbx(path, root, obs):
    e = bpy.data.objects.new(root, None); bpy.context.scene.collection.objects.link(e); bpy.context.view_layer.update()
    for o in obs: o.parent = e
    bpy.context.view_layer.update(); bpy.ops.object.select_all(action='DESELECT'); [x.select_set(True) for x in (e, *obs)]; bpy.context.view_layer.objects.active = e; bpy.ops.export_scene.fbx(filepath=path, **SETTINGS)


def steady():
    """时间戳固定，好让重跑的 FBX 逐字节一致（对象编号靠 PYTHONHASHSEED=0）。"""
    addon_utils.enable('io_scene_fbx'); import io_scene_fbx.export_fbx_bin as E; t = datetime.datetime(2026, 1, 1); E.datetime = types.SimpleNamespace(datetime=types.SimpleNamespace(now=lambda tz=None: t), timezone=datetime.timezone, timedelta=datetime.timedelta)


def plain(): return [bpy.data.materials.new(n) for n in mat.NAMES]


def run(D, art, game):
    steady(); tex = os.path.join(game, 'tex'); mk = lambda C, s, coll=None: [bl.mesh(n, V * s, F, coll=coll) for n, (V, F) in C.items()]; turn = np.array([-1., -1., 1.])
    bl.reset(); write_fbx(f'{game}/oldtown.fbx', 'oldtown', objects(D['near'], plain(), True)); bl.reset(); write_fbx(f'{game}/oldtown_far.fbx', 'oldtown_far', objects(D['far'], plain(), True)); bl.reset(); write_fbx(f'{game}/oldtown_col.fbx', 'oldtown_col', mk(D['col'], turn))
    s = bl.reset(); m = bl.materials(tex, 'day'); C = {k: bpy.data.collections.new(k) for k in ('近景', '碰撞', '远景')}; [s.collection.children.link(c) for c in C.values()]; objects(D['near'], m, False, C['近景']); [setattr(o, 'name', 'F_' + o.name) for o in objects(D['far'], m, False, C['远景'])]; mk(D['col'], np.ones(3), C['碰撞'])
    for k in ('碰撞', '远景'): s.view_layers[0].layer_collection.children[k].exclude = True
    p = f'{art}/oldtown.blend'; bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=p, compress=True); bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_as_mainfile(filepath=p, compress=True)
    write_json(D, game)


def write_json(D, game):
    rows = lambda L: '[\n' + ',\n'.join('  ' + json.dumps(x, ensure_ascii=False) for x in L) + ']' if L else '[]'; J = D['layout']; o = []
    for k, v in J.items():
        if k == 'walk': o.append(f'"walk": {{"nodes": {json.dumps(v["nodes"])},\n  "edges": {json.dumps(v["edges"])}}}')
        elif isinstance(v, list): o.append(f'"{k}": {rows(v)}')
        else: o.append(f'"{k}": {json.dumps(v, ensure_ascii=False)}')
    open(f'{game}/layout.json', 'w').write('{' + ',\n '.join(o) + '}\n'); open(f'{game}/materials.json', 'w').write('{\n' + ',\n'.join(f'  "{n}": {json.dumps(d, ensure_ascii=False)}' for n, d in mat.MATS.items()) + '\n}\n')
