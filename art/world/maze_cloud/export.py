"""导出：maze_cloud.fbx、maze_cloud_col.fbx、layout.json、materials.json、maze_cloud.blend。

坐标：Blender (x,y,z) = Unity (x,z,y)。写 FBX 前整个场景绕 Z 转 180°（和 cache_sea_deep 的 scene=True 一样），
转完直接写进顶点，物体上不留旋转和缩放；只有会动的件带一个位置（转轴 / 滑动的起点）。
"""
import datetime as dt
import json
import math
import types
from pathlib import Path
import bpy
import numpy as np
import toon

# 原样照抄 assets/scenes/cache_sea_deep/export_fbx.py
SETTINGS=dict(axis_forward='-Z',axis_up='Y',apply_scale_options='FBX_SCALE_UNITS',
              bake_space_transform=True,mesh_smooth_type='FACE',object_types={'MESH','EMPTY'},
              use_selection=True,add_leaf_bones=False,bake_anim=False,use_mesh_modifiers=True,
              path_mode='STRIP',use_custom_props=True)
TURN = np.array([-1., -1., 1.])                                          # 绕 Z 转 180°


def fix_clock():
    """FBX 头里会写当前时间，换成固定的，重跑才会一个字节都不差。"""
    from io_scene_fbx import export_fbx_bin as e
    class Fixed(dt.datetime):
        @classmethod
        def now(cls, tz=None): return cls(2025, 1, 1)
    e.datetime = types.SimpleNamespace(datetime=Fixed)
    from io_scene_fbx import fbx_utils as u
    u._keys_to_uuids.clear(); u._uuids_to_keys.clear()


def empty_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True); u = bpy.context.scene.unit_settings; u.system = 'METRIC'; u.scale_length = 1.


def bare(name, V, F):
    """只有形状、没有材质的网格（碰撞体）。"""
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(V, float).tolist(), [], np.asarray(F).tolist()); me.update(); ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); return ob


def write(path, root, make):
    """make() 建好物体并返回列表；全部挂到原点处的根 Empty 下面再导出。"""
    empty_scene(); r = bpy.data.objects.new(root, None); bpy.context.scene.collection.objects.link(r); obs = make()
    for o in obs: o.parent = r
    bpy.context.view_layer.update(); bpy.ops.object.select_all(action='DESELECT')
    for o in [r] + obs: o.select_set(True)
    bpy.context.view_layer.objects.active = r; fix_clock(); bpy.ops.export_scene.fbx(filepath=str(path), **SETTINGS)


def visual(path, w, ao):
    def make():
        r = [toon.to_object(n, [a[0] * TURN] + list(a[1:]), None, ao[n]) for n, a in w.parts.items()]
        for n, (a, o) in w.moving.items(): ob = toon.to_object(n, [a[0] * TURN] + list(a[1:]), None, ao[n]); ob.location = np.asarray(o, float) * TURN; r.append(ob)
        return r
    write(path, 'MazeCloud', make)


def weld(V, F):
    """并掉重合的点，碰撞体少一半顶点。"""
    k, i = np.unique(np.round(V, 4), axis=0, return_inverse=True); f = i.ravel()[F]; ok = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2]); return k, f[ok]


def collision(path, w):
    def make():
        V, F = w.col.geo().arrays()[:2]; r = [bare('C_static', *(lambda v, f: (v * TURN, f))(*weld(V, F)))]
        for n, (g, o) in sorted(w.col.mv.items()): V, F = g.arrays()[:2]; ob = bare(n, *(lambda v, f: (v * TURN, f))(*weld(V, F))); ob.location = np.asarray(o, float) * TURN; r.append(ob)
        return r
    write(path, 'MazeCloud_Col', make)


def dump(path, d):
    """一个条目一行：好读，也好看差异。"""
    j = lambda v: json.dumps(v, ensure_ascii=False, separators=(',', ':')); out = []
    for k, v in d.items():
        if k == 'walk':
            f = lambda a, n: ',\n'.join('   ' + ','.join(j(x) for x in a[i:i + n]) for i in range(0, len(a), n)); out.append(' "walk":{"nodes":[\n%s],\n  "edges":[\n%s]}' % (f(v['nodes'], 6), f(v['edges'], 12)))
        elif isinstance(v, list) and v: out.append(' %s:[\n%s]' % (j(k), ',\n'.join('  ' + j(x) for x in v)))
        else: out.append(' %s:%s' % (j(k), j(v)))
    Path(path).write_text('{\n%s\n}\n' % ',\n'.join(out), encoding='utf-8')


def materials(path, used):
    out = []
    for n in used:
        s = toon.MATERIALS[n]; d = dict(kind=s['kind'], color=s['color'], shade=s['shade'], tex=s['tex'], night=s.get('night', 0))
        if 'alpha' in s: d['alpha'] = s['alpha']
        out.append(' %s:%s' % (json.dumps(n), json.dumps(d)))
    Path(path).write_text('{\n%s\n}\n' % ',\n'.join(out), encoding='utf-8')


def blend(path, w, ao, tex, views):
    """可以直接打开看的 .blend：Visual、Moving 带预览材质，Collision 默认藏着，机位各放一台相机。贴图用相对路径指到 game 目录。"""
    import build
    empty_scene(); build.to_scene(w, tex, ao); toon.world(); toon.setup(1280, 720, 8); c = build.collection('Collision')
    V, F = w.col.geo().arrays()[:2]; obs = [(bare('C_static', *weld(V, F)), (0, 0, 0))] + [(bare(n, *weld(*g.arrays()[:2])), o) for n, (g, o) in sorted(w.col.mv.items())]
    for ob, o in obs: ob.location = o; bpy.context.scene.collection.objects.unlink(ob); c.objects.link(ob)
    c.hide_render = True; c.hide_viewport = True; k = build.collection('Cameras')
    for n, (p, q) in views.items(): toon.camera(p, q); ob = bpy.data.objects['Cam']; ob.name = 'Cam_' + n; ob.data.name = 'Cam_' + n; bpy.context.scene.collection.objects.unlink(ob); k.objects.link(ob)
    bpy.context.scene.camera = bpy.data.objects['Cam_' + next(iter(views))]
    rel = '//' + '../' * 3 + 'game/Assets/SystemPrompt/Resources/World/maze_cloud/tex/'
    for im in bpy.data.images:
        if im.source == 'FILE': im.filepath = rel + Path(im.filepath).name
    bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True, relative_remap=False)
