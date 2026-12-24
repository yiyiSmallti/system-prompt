# -*- coding: utf-8 -*-
"""镜原站前商店街（key=shopping）：一条命令从零重建所有产物。

    python build.py                全部：贴图、模型、FBX、json、.blend、验收、预览
    python build.py --no-shots     不渲预览
    python build.py --out 目录     产物写到别处（验收时用来比对两次重建是否一致）
"""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
KEY = 'shopping'

if os.environ.get('PYTHONHASHSEED') != '0':               # 散列种子固定，集合顺序才稳定
    os.environ['PYTHONHASHSEED'] = '0'
    os.execv(sys.executable, [sys.executable, *sys.argv])

sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import math

import bpy
import numpy as np
from mathutils import Matrix

import cull
import kit
import mesh
import tex
import town
from geo import GROUND, MATS, k

# 照抄 assets/scenes/cache_sea_deep/export_fbx.py
SCENE_ROTATION = Matrix.Rotation(math.pi, 4, 'Z')
SETTINGS = dict(axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_UNITS', bake_space_transform=True,
                mesh_smooth_type='FACE', object_types={'MESH', 'EMPTY'}, use_selection=True, add_leaf_bones=False,
                bake_anim=False, use_mesh_modifiers=True, path_mode='STRIP', use_custom_props=True)

MATERIALS = {
    'M_Wall': dict(kind='opaque', shade='#D0C7E2', tex='wall.png'),
    'M_Paint': dict(kind='opaque', shade='#CDC4E0', tex='paint.png'),
    'M_Ground': dict(kind='ground', shade='#C2B9D8', tex='ground.png'),
    'M_Window': dict(kind='window', shade='#B4BADC', tex='window.png', night=1.1),
    'M_Glass': dict(kind='glass', color='#DDF1FB', shade='#A9C2E0', tex='glass.png', alpha=.15),
    'M_Roof': dict(kind='glass', color='#E9F5FB', shade='#B9CDE6', tex='roof.png', alpha=.42),
    'M_Show': dict(kind='sign', shade='#EADDE6', tex='show.png', night=.9),
    'M_Sign': dict(kind='sign', shade='#D6C9DE', tex='sign.png', night=1.3),
    'M_Sign2': dict(kind='sign', shade='#D6C9DE', tex='sign2.png', night=1.3),
    'M_Screen': dict(kind='sign', shade='#E6DFEE', tex='screen.png', night=1.6),
    'M_Lamp': dict(kind='lamp', shade='#E4DCEF', tex='lamp.png', night=3),
    'M_Leaf': dict(kind='cutout', shade='#A6B6C8', tex='leaf.png'),
}
MATERIALS = {n: dict(kind=m['kind'], color=m.get('color', '#FFFFFF'), shade=m['shade'], tex=m['tex'], night=m.get('night', 0), **({'alpha': m['alpha']} if 'alpha' in m else {})) for n, m in MATERIALS.items()}


def log(*a):
    print(f'[{time.time() - T0:6.1f}s]', *a, flush=True)


def plain(name, polys, coll, pivot=(0, 0, 0)):
    """碰撞体：只有位置，三角化，共用顶点焊上。"""
    pts, tri = {}, []
    for p in polys:
        q = [tuple(round(v - o, 4) for v, o in zip(c, pivot)) for c in p]
        i = [pts.setdefault(c, len(pts)) for c in q]
        for j in range(1, len(i) - 1):
            t = (i[0], i[j], i[j + 1])
            if len(set(t)) == 3:
                tri.append(t)
    me = bpy.data.meshes.new(name)
    me.from_pydata(list(pts), [], tri)
    me.materials.append(mesh.material('M_Paint'))
    me.uv_layers.new(name='UVMap')
    c = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
    c.data.foreach_set('color_srgb', np.ones(len(tri) * 12, np.float32))
    me.update()
    ob = bpy.data.objects.new(name, me)
    ob.location = pivot
    coll.objects.link(ob)
    return ob


def far_mesh(coll):
    """远景简模：街区外形加最大的那些招牌和亮窗。"""
    base = [f for f in k.far if len(f) == 4 and f[3] == .5]
    cards = [f for f in k.far if not (len(f) == 4 and f[3] == .5)]

    def area(f):
        p = [np.array(v) for v in f[0]]
        return np.linalg.norm(np.cross(p[1] - p[0], p[2] - p[0]))
    room = 5900 - sum(len(f[0]) - 2 for f in base)
    cards = sorted(cards, key=lambda f: -round(area(f), 3))[:room // 2]
    P, UV, M, B = [], [], [], []
    for pts, uv, mat, b in base + cards:
        for j in range(1, len(pts) - 1):
            for i in (0, j, j + 1):
                P.append(pts[i])
                UV.append(uv[i])
            M.append(mat)
            B.append(b)
    n = len(M)
    P = np.array(P)
    # 高处亮、贴地暗一点，省得简模发平
    ao = np.clip(.8 + P[:, 2] / 40, .8, 1).reshape(n, 3)
    T = dict(P=P, V=np.arange(n * 3).reshape(n, 3), uv=np.array(UV, np.float32).reshape(n, 3, 2), g=np.zeros((n, 3), np.float32), a=ao, mat=np.array(M), b=np.array(B, np.float32), smooth=np.zeros(n, bool), obj=np.zeros(n, int))
    return mesh.make('V_far', T, np.arange(n), (0, 0, 0), coll)


def export(path, name, objects):
    """根 Empty 在原点；转 180 度直接烘进网格，活动件只留位置，转轴方向在 Unity 里就是世界方向。"""
    from io_scene_fbx import export_fbx_bin
    import datetime
    sc = bpy.context.scene
    root = bpy.data.objects.new(name, None)
    sc.collection.objects.link(root)
    made = []
    for o in objects:
        me = o.data.copy()
        me.transform(Matrix.Rotation(math.pi, 4, 'Z'))
        q = bpy.data.objects.new('tmp', me)
        n = o.name
        o.name = n + '_src'
        q.name = n
        q.location = SCENE_ROTATION @ o.location
        q.parent = root
        sc.collection.objects.link(q)
        made.append((q, o, n))
    bpy.ops.object.select_all(action='DESELECT')
    for q, _, _ in made:
        q.select_set(True)
    root.select_set(True)
    bpy.context.view_layer.objects.active = root
    # 时间戳固定，重跑逐字节一致
    real = export_fbx_bin.datetime.datetime if hasattr(export_fbx_bin, 'datetime') and hasattr(export_fbx_bin.datetime, 'datetime') else None

    class Fixed(datetime.datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2025, 1, 1, tzinfo=tz)
    if real:
        export_fbx_bin.datetime.datetime = Fixed
    try:
        bpy.ops.export_scene.fbx(filepath=str(path), **SETTINGS)
    finally:
        if real:
            export_fbx_bin.datetime.datetime = real
    for q, o, n in made:
        me = q.data
        bpy.data.objects.remove(q, do_unlink=True)
        bpy.data.meshes.remove(me)
        o.name = n
    bpy.data.objects.remove(root, do_unlink=True)


def rounded(v):
    if isinstance(v, float):
        v = round(v, 3)
        return int(v) if v == int(v) else v
    if isinstance(v, dict):
        return {a: rounded(b) for a, b in v.items()}
    if isinstance(v, (list, tuple)):
        return [rounded(q) for q in v]
    return v


def layout():
    lamps = [dict(pos=[p[0], p[2], p[1]], color=c, range=r, kind=q) for p, c, r, q in k.lamps]
    L = dict(key=KEY, version=1, spawns=kit.LAY['spawns'], doors=kit.LAY['doors'], spots=kit.LAY['spots'], stands=kit.LAY['stands'], walk=kit.LAY['walk'],
             props=kit.LAY['props'], lamps=lamps, sounds=kit.LAY['sounds'], movers=kit.LAY['movers'], areas=kit.LAY['areas'])
    return rounded(L)


def dump(path, data):
    """每条记录一行，方便看差异。"""
    out = []
    for a, v in data.items():
        if isinstance(v, list) and v and isinstance(v[0], (dict, list)):
            out.append(f'{json.dumps(a)}: [\n  ' + ',\n  '.join(json.dumps(q, ensure_ascii=False) for q in v) + '\n ]')
        elif isinstance(v, dict) and a == 'walk':
            out.append(f'{json.dumps(a)}: {{"nodes": {json.dumps(v["nodes"])},\n  "edges": {json.dumps(v["edges"])}}}')
        else:
            out.append(f'{json.dumps(a)}: {json.dumps(v, ensure_ascii=False)}')
    Path(path).write_text('{\n ' + ',\n '.join(out) + '\n}\n', encoding='utf-8')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', type=Path, help='产物根目录，默认是仓库根')
    ap.add_argument('--no-shots', action='store_true')
    ap.add_argument('--no-check', action='store_true')
    a = ap.parse_args()
    root = a.out or HERE.parents[2]
    art, res = root / 'art/world' / KEY, root / 'game/Assets/SystemPrompt/Resources/World' / KEY
    for d in (art, res / 'tex'):
        d.mkdir(parents=True, exist_ok=True)
    log('贴图')
    reg = tex.build(res / 'tex')
    log('建模')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    k.load(reg)
    town.build()
    T = mesh.finish(k)
    log('三角面', len(T['V']), '，剔除看不见的')
    keep = cull.cull(T, test_leak=True)
    T = {q: (v if q == 'P' else v[keep]) for q, v in T.items()}
    log('剩', len(T['V']))
    sc = bpy.context.scene
    C = {}
    for n in ('near', 'col', 'far'):
        C[n] = bpy.data.collections.new(n)
        sc.collection.children.link(C[n])
    for n, (idx, pivot) in mesh.groups(k, T).items():
        mesh.make(n, T, idx, pivot, C['near'])
    plain('C_static', k.sol, C['col'])
    for n, polys in k.solm.items():
        plain(n, polys, C['col'], k.pivot.get('A_' + n[4:] if n.startswith('C_A_') else n[2:], (0, 0, 0)))
    far_mesh(C['far'])
    for n, suffix in (('near', ''), ('col', '_col'), ('far', '_far')):
        export(res / f'{KEY}{suffix}.fbx', KEY + suffix, sorted(C[n].objects, key=lambda o: o.name))
        log('导出', KEY + suffix, sum(len(o.data.polygons) for o in C[n].objects))
    dump(res / 'layout.json', layout())
    (res / 'materials.json').write_text('{\n ' + ',\n '.join(f'{json.dumps(n)}: {json.dumps(m)}' for n, m in MATERIALS.items()) + '\n}\n', encoding='utf-8')
    for n in ('col', 'far'):
        sc.view_layers[0].layer_collection.children[n].exclude = True
    import shots
    shots.setup(MATERIALS, res / 'tex', lamps=k.lamps)
    sc['source'] = 'art/world/shopping/build.py'
    for im in bpy.data.images:
        im.filepath = f'//../../../game/Assets/SystemPrompt/Resources/World/{KEY}/tex/{Path(im.filepath).name}'
    bpy.context.preferences.filepaths.save_version = 0          # 不留 .blend1 备份
    bpy.ops.wm.save_as_mainfile(filepath=str(art / f'{KEY}.blend'), compress=True, relative_remap=False)
    log('存 .blend')
    if not a.no_check:
        subprocess.run([sys.executable, str(HERE / 'check.py'), '--root', str(root)], check=False)
        log('验收完')
    if not a.no_shots:
        subprocess.run([sys.executable, str(HERE / 'preview.py'), '--root', str(root)], check=True)
        log('预览完')


T0 = time.time()
if __name__ == '__main__':
    main()
