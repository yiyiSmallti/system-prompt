"""樱花道街区：一条命令从零重建全部产物。

    python build.py                贴图 → 网格 → 碰撞、简模 → .blend → FBX → layout / materials → 验收
    python build.py --out DIR      产物写到 DIR/res 和 DIR/art（验收脚本用它核对两次重建是否一致）
    python build.py --draft        只出 .blend 和 json，贴图已存在就不重画（调造型时用）
    python build.py --keeptex      全套产物，但贴图已存在就不重画

需要 Python 3.13 + bpy 5.2.3 + numpy + scipy + pillow，以及思源字体（fonts-noto-cjk）。随机数全部按名字取种子。
"""
import os
import sys

if os.environ.get('PYTHONHASHSEED') != '0':                    # FBX 的对象编号来自 hash()，固定下来才能逐字节一致
    os.environ['PYTHONHASHSEED'] = '0'
    os.execv(sys.executable, [sys.executable] + sys.argv)
sys.dont_write_bytecode = True

import argparse
import datetime
import json
import math
import time
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
RES = os.path.join(ROOT, 'game', 'Assets', 'SystemPrompt', 'Resources', 'World', 'sakura')
KEY = 'sakura'

import numpy as np

from atlas import MATERIALS, MAT_NAMES

SETTINGS = dict(axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_UNITS',
                bake_space_transform=True, mesh_smooth_type='FACE', object_types={'MESH', 'EMPTY'},
                use_selection=True, add_leaf_bones=False, bake_anim=False, use_mesh_modifiers=True,
                path_mode='STRIP', use_custom_props=True)


# ------------------------------------------------------------------ 贴图
def _paint(job):
    name, path = job
    import paint
    import paint_leaf
    import paint_sign
    from PIL import Image
    f = dict(avenue=paint.avenue, pave=paint.pave, grass=paint.grass, wall=paint.wall, roof=paint.roof, paint=paint.paintpng, window=paint.windows, lamp=paint.lamps,
             water=paint.water, leaf=paint_leaf.leafpng, sign=paint_sign.signs)[name]
    a = (np.clip(f(), 0, 1) * 255 + .5).astype(np.uint8)
    Image.fromarray(paint.thrifty(a, name)).save(path, optimize=True)
    return name, os.path.getsize(path)


def textures(pool, out, keep):
    os.makedirs(out, exist_ok=True)
    names = sorted({m['tex'][:-4] for m in MATERIALS.values() if m.get('tex')}, key=lambda n: -dict(avenue=9, leaf=8, sign=7, pave=6, wall=5).get(n, 1))
    return [pool.submit(_paint, (n, f'{out}/{n}.png')) for n in names if not (keep and os.path.exists(f'{out}/{n}.png'))]


# ------------------------------------------------------------------ FBX
def rz(P):
    """场景件约定：左乘绕 Z 转 180°"""
    Q = P.copy()
    Q[..., 0] *= -1
    Q[..., 1] *= -1
    return Q


def write_fbx(path, objs):
    """objs = [(对象名, 网格, 原点)]，网格数据已经转过 180°"""
    import bpy
    import io_scene_fbx.export_fbx_bin as ex

    class Still(datetime.datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 4, 1, 8, 0, 0)

    class Fake:
        datetime, timezone, timedelta = Still, __import__('datetime').timezone, __import__('datetime').timedelta
    keep, ex.datetime = ex.datetime, Fake
    sc = bpy.context.scene
    mine = {me.name for _, me, _ in objs}
    old = [*bpy.data.objects, *(m for m in bpy.data.meshes if m.name not in mine)]   # 场景里的同名对象先让开，否则导出的名字会带 .001
    for q in old:
        q.name = '~' + q.name
    root = bpy.data.objects.new(os.path.basename(path)[:-4], None)
    sc.collection.objects.link(root)
    made = [root]
    for name, me, org in objs:
        me.name = name
        o = bpy.data.objects.new(name, me)
        o.location = org
        sc.collection.objects.link(o)
        o.parent = root
        made.append(o)
        assert o.name == name and me.name == name, o.name
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT')
    for o in made:
        o.select_set(True)
    bpy.context.view_layer.objects.active = root
    bpy.ops.export_scene.fbx(filepath=path, **SETTINGS)
    ex.datetime = keep
    for o in made:
        bpy.data.objects.remove(o)
    for name, me, org in objs:
        bpy.data.meshes.remove(me)
    for q in old:
        q.name = q.name[1:]


# ------------------------------------------------------------------ 主流程
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out')
    ap.add_argument('--draft', action='store_true')
    ap.add_argument('--keeptex', action='store_true', help='贴图已存在就不重画，其余照常')
    ap.add_argument('--rays', type=int, default=16)
    ap.add_argument('--nocheck', action='store_true')
    A = ap.parse_args()
    res, art = (os.path.join(A.out, 'res'), os.path.join(A.out, 'art')) if A.out else (RES, HERE)
    os.makedirs(res, exist_ok=True)
    os.makedirs(art, exist_ok=True)
    T = [time.time()]

    def tick(s):
        T.append(time.time())
        print(f'{s:<10}{T[-1] - T[-2]:6.1f}s', flush=True)
    with ProcessPoolExecutor(3) as pool:
        jobs = textures(pool, res + '/tex', A.draft or A.keeptex)            # 先把画贴图的进程分出去，再载入 bpy
        import bpy
        import block
        import collide
        import layout
        from kit import Sink, arrays, bake_ao, to_mesh, unstack
        K = Sink()
        block.everything(K)
        tick('造型')
        print('共面件推开', unstack(K))
        tick('去共面')
        size = {n: s for n, s in (j.result() for j in jobs)}
        tick('贴图')
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    R = bake_ao(K, A.rays if not A.draft else 10)
    tick('环境光遮蔽')
    P3, N3, T3, C4, mi, oi, sec = arrays(K, R)
    col = collide.static(K)
    D = collide.far(K)
    dP, dN, dT, dC, dm, do, _ = arrays(D, np.ones((len(D.Pv), 3), np.float32))
    bvh = BVHTree.FromPolygons([tuple(p) for p in col.reshape(-1, 3)], [(i * 3, i * 3 + 1, i * 3 + 2) for i in range(len(col))], all_triangles=True)

    def top(x, y):
        c = lambda v: min(72.98, max(-72.98, v)) + .0007          # 正好落在边线上会漏，往里收一点
        h = bvh.ray_cast(Vector((c(x), c(y), 40.)), Vector((0, 0, -1.)), 60.)
        assert h[0] is not None, (x, y)
        return h[0].z
    L = layout.build(K, top)
    tick('碰撞布局')

    # ---- 场景文件：Blender 坐标，+Y 是北
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import stage
    sc = bpy.context.scene
    mats = {n: stage.material(n, MATERIALS[n], res + '/tex') for n in MAT_NAMES}
    order = [mats[n] for n in MAT_NAMES]
    ids = {i: n for n, i in K.objs.items()}
    names = [(i, f'V_{i % 3}_{i // 3}') for i in range(9)] + sorted(ids.items())
    cols = {}
    for n in ('街区', '碰撞', '远景简模'):
        cols[n] = bpy.data.collections.new(n)
        sc.collection.children.link(cols[n])
    out = []
    for i, n in names:
        k = oi == i
        if not k.any():
            continue
        org = np.array(K.pivots.get(n, (0., 0., 0.)))
        me = to_mesh(n, P3[k] - org, N3[k], T3[k], C4[k], mi[k], order)
        o = bpy.data.objects.new(n, me)
        o.location = org
        cols['街区'].objects.link(o)
        out.append((n, to_mesh(n + '_x', rz(P3[k] - org), rz(N3[k]), T3[k], C4[k], mi[k], order), tuple(rz(org))))
    cm = bpy.data.meshes.new('C_static')

    def plain(name, tri):
        v, inv = np.unique(np.round(tri.reshape(-1, 3), 4), axis=0, return_inverse=True)
        f = inv.reshape(-1, 3)
        f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
        me = bpy.data.meshes.new(name)
        me.from_pydata(v.tolist(), [], f.tolist())
        me.uv_layers.new(name='UVMap')
        me.update()
        return me
    bpy.data.meshes.remove(cm)
    cm = plain('C_static', col)
    o = bpy.data.objects.new('C_static', cm)
    o.hide_render = True
    cols['碰撞'].objects.link(o)
    far = []
    for i in range(9):
        k = do == i
        if k.any():
            n = f'F_{i % 3}_{i // 3}'
            o = bpy.data.objects.new(n, to_mesh(n, dP[k], dN[k], dT[k], dC[k], dm[k], order))
            o.hide_render = True
            cols['远景简模'].objects.link(o)
            far.append((n, to_mesh(n + '_x', rz(dP[k]), rz(dN[k]), dT[k], dC[k], dm[k], order), (0, 0, 0)))
    tick('建网格')
    with open(res + '/layout.json', 'w') as f:
        f.write(dump(L))
    with open(res + '/materials.json', 'w') as f:
        json.dump(MATERIALS, f, ensure_ascii=False, indent=1)
        f.write('\n')
    if not A.draft:
        write_fbx(f'{res}/{KEY}.fbx', out)
        write_fbx(f'{res}/{KEY}_col.fbx', [('C_static', plain('C_static_x', rz(col)), (0, 0, 0))])
        write_fbx(f'{res}/{KEY}_far.fbx', far)
        tick('FBX')
    for me in [m for m in bpy.data.meshes if m.users == 0]:
        bpy.data.meshes.remove(me)
    for im in bpy.data.images:                                 # 贴图用相对路径指回游戏目录
        im.filepath = bpy.path.relpath(im.filepath, start=art)
    bpy.ops.wm.save_as_mainfile(filepath=f'{art}/{KEY}.blend', compress=True, relative_remap=False)
    b1 = f'{art}/{KEY}.blend1'
    if os.path.exists(b1):
        os.remove(b1)
    tick('.blend')
    tiles = {n: int((oi == i).sum()) for i, n in names[:9]}
    parts = {n: int((sec == i).sum()) for n, i in K.secs.items()}
    print('三角面', len(P3), '碰撞', len(cm.polygons), '简模', len(dP), '道具', len(K.props), '灯', len(L['lamps']), '站位', len(L['stands']), '互动点', len(L['spots']), '路网', len(L['walk']['nodes']))
    print('分块', tiles)
    print('分项', parts)
    print('每块材质', {f'V_{i % 3}_{i // 3}': len(set(mi[oi == i].tolist())) for i in range(9)})
    if size:
        print('贴图 KB', {n: s // 1024 for n, s in sorted(size.items())}, sum(size.values()) // 1024)
    if not A.draft and not A.nocheck:
        import check
        check.main(res, art, extra=dict(parts=parts), fresh=not A.out)
        tick('验收')
    print(f'合计 {time.time() - T[0]:.0f}s')


def dump(L):
    """每个条目占一行，方便看差异"""
    one = lambda v: json.dumps(v, ensure_ascii=False)
    s = ['{']
    for i, (k, v) in enumerate(L.items()):
        end = ',' if i < len(L) - 1 else ''
        if isinstance(v, list) and v:
            s.append(f'"{k}": [')
            s += ['  ' + one(q) + (',' if j < len(v) - 1 else '') for j, q in enumerate(v)]
            s.append(']' + end)
        elif k == 'walk':
            s.append('"walk": {')
            s.append('  "nodes": ' + one(v['nodes']) + ',')
            s.append('  "edges": ' + one(v['edges']))
            s.append('}' + end)
        else:
            s.append(f'"{k}": {one(v)}{end}')
    return '\n'.join(s) + '\n}\n'


if __name__ == '__main__':
    main()
