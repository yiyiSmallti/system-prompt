"""验收：重新导入每个 FBX，核对坐标、面数、材质、UV、顶点色；核对 layout 点位、路网、车道、可达性、贴图。

    python check.py                 结果写进 report.json，有一项不过就返回非零
    python check.py --repro         再从零建一遍，逐文件比对哈希（多花二十来秒）

可达性在 0.1 米格子上做：碰撞体和公共道具的占地膨胀 0.4 米以后还能走通才算过。
"""
import argparse
import hashlib
import json
import math
import subprocess
import sys
import tempfile
import time
from collections import Counter, deque
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bpy
import numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
from PIL import Image
from scipy import ndimage
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

GAME = HERE.parents[2] / 'game/Assets/SystemPrompt/Resources/World/roads'
OPENINGS = [(x, z) for x in (-160, 0, 160) for z in (87, 73, -73, -87)] + [(x, z) for x in (-87, -73, 73, 87) for z in (0, -160)]
OUT = {}
FAIL = []


def ok(name, cond, detail=''):
    OUT.setdefault('checks', []).append(dict(name=name, ok=bool(cond), detail=detail))
    if not cond:
        FAIL.append(name)
    print(('通过 ' if cond else '不过 ') + name + (f'  {detail}' if detail != '' else ''))


def load(path):
    """导入 FBX，把场景件多转的那半圈转回来，返回 {对象名: 数组}。"""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path), use_custom_normals=True)
    bpy.context.view_layer.update()
    undo = Matrix.Rotation(-math.pi, 4, 'Z')
    roots = [o for o in bpy.data.objects if o.parent is None]
    out = {}
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        me = o.data
        V = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get('co', V)
        M = np.array(undo @ o.matrix_world)
        V = V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        L = np.empty(len(me.loops), np.int32)
        me.loops.foreach_get('vertex_index', L)
        tot = np.empty(len(me.polygons), np.int32)
        me.polygons.foreach_get('loop_total', tot)
        mi = np.empty(len(me.polygons), np.int32)
        me.polygons.foreach_get('material_index', mi)
        d = dict(V=V, tri=bool((tot == 3).all()), F=L.reshape(-1, 3) if (tot == 3).all() else None, mi=mi, mats=[s.material.name if s.material else None for s in o.material_slots],
                 parent=o.parent.name if o.parent else None, origin=list(M[:3, 3]))
        if me.uv_layers:
            uv = np.empty(len(me.loops) * 2, np.float32)
            me.uv_layers[0].uv.foreach_get('vector', uv)
            d['uv'] = uv.reshape(-1, 2)
        if me.color_attributes:
            a = me.color_attributes[0]
            c = np.empty(len(me.loops) * 4, np.float32)
            a.data.foreach_get('color_srgb', c)
            d['col'], d['colname'], d['coltype'] = c.reshape(-1, 4), a.name, a.data_type
        N = np.empty(len(me.loops) * 3, np.float32)
        me.corner_normals.foreach_get('vector', N)
        d['N'] = N.reshape(-1, 3) @ M[:3, :3].T
        out[o.name] = d
    return [r.name for r in roots], [list(np.array(r.matrix_world).ravel()) for r in roots], out


def root_meta(path, name):
    """直接读 FBX 二进制：根节点的平移、旋转、缩放都没写或者是默认值。"""
    from io_scene_fbx import parse_fbx
    tree, _ = parse_fbx.parse(str(path))
    gs = next(e for e in tree.elems if e.id == b'GlobalSettings')
    ax = {e.props[0].decode(): e.props[-1] for e in next(e for e in gs.elems if e.id == b'Properties70').elems if e.props[0] in (b'UnitScaleFactor', b'UpAxis', b'FrontAxis', b'CoordAxis')}
    ob = next(e for e in tree.elems if e.id == b'Objects')
    root = next(e for e in ob.elems if e.id == b'Model' and e.props[1].decode().split('\x00')[0] == name)
    tr = {e.props[0].decode(): list(e.props[-3:]) for e in next(e for e in root.elems if e.id == b'Properties70').elems if e.props[0] in (b'Lcl Translation', b'Lcl Rotation', b'Lcl Scaling')}
    good = all(np.allclose(v, [1, 1, 1] if 'Scaling' in k else [0, 0, 0], atol=1e-6) for k, v in tr.items())
    return good, ax, sum(e.id in (b'Texture', b'Video') for e in ob.elems)


def tri_arrays(objs):
    return np.concatenate([d['V'][d['F']] for d in objs.values()])


def coplanar_overlaps(T, names):
    """共面重叠：同一平面、同朝向、投影重叠的三角面对。只查水平面和竖直面，抽样点落在另一个三角面里算重叠。"""
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    ar = np.linalg.norm(n, axis=1) / 2
    keep = ar > 4e-4
    T, n, ar, idx = T[keep], n[keep] / (2 * ar[keep])[:, None], ar[keep], np.nonzero(keep)[0]
    hits = Counter()
    bad = []
    for ax in range(3):
        for sg in (1, -1):
            m = n[:, ax] * sg > .9999
            if not m.any():
                continue
            t, ii = T[m], idx[m]
            key = np.round(t[:, 0, ax] / 5e-4).astype(np.int64)
            o = [i for i in range(3) if i != ax]
            order = np.argsort(key, kind='stable')
            t, ii, key = t[order], ii[order], key[order]
            st = np.concatenate([[0], np.nonzero(np.diff(key))[0] + 1, [len(key)]])
            for a, b in zip(st[:-1], st[1:]):
                if b - a < 2:
                    continue
                P = t[a:b][:, :, o]
                lo, hi = P.min(1), P.max(1)
                s = np.argsort(lo[:, 0])
                P, lo, hi, jj = P[s], lo[s], hi[s], ii[a:b][s]
                for i in range(len(P)):
                    j1 = np.searchsorted(lo[:, 0], hi[i, 0] - 1e-3)
                    cand = np.arange(i + 1, j1)
                    if len(cand) == 0:
                        continue
                    cand = cand[(lo[cand, 1] < hi[i, 1] - 1e-3) & (hi[cand, 1] > lo[i, 1] + 1e-3)]
                    for j in cand[sat(P[i], P[cand])] if len(cand) else ():
                        hits[tuple(sorted((str(names[jj[i]]), str(names[jj[j]]))))] += 1
                        bad.append((str(names[jj[i]]), ax, *[round(float(x), 2) for x in T[np.searchsorted(idx, jj[i])].mean(0)]))
    return hits, bad


def sat(t, Q, eps=1.5e-3):
    """分离轴判定：三角形 t 和一批三角形 Q 重叠深度都超过 1.5 毫米才算。"""
    m = np.ones(len(Q), bool)
    for A in (np.broadcast_to(t, Q.shape), Q):
        for i in range(3):
            e = A[:, (i + 1) % 3] - A[:, i]
            n = np.stack([-e[:, 1], e[:, 0]], 1) / np.maximum(np.linalg.norm(e, axis=1), 1e-9)[:, None]
            a = np.einsum('kj,ij->ki', n, t)
            b = np.einsum('kj,kij->ki', n, Q)
            m &= np.minimum(a.max(1), b.max(1)) - np.maximum(a.min(1), b.min(1)) > eps
    return m


# ================================================================ 可达性
def floating(objs, poles, tol=.012):
    """悬空件：按相连的面拆成小块，隔着 1.2 厘米以内算挨着。一路连不到地面、也没搭在公共电线杆上的就是悬空。"""
    V, F, off = [], [], 0
    for d in objs.values():
        V.append(d['V'])
        F.append(d['F'] + off)
        off += len(d['V'])
    V, F = np.concatenate(V).astype(np.float64), np.concatenate(F)
    _, inv = np.unique(np.round(V * 2e3).astype(np.int64), axis=0, return_inverse=True)
    W = inv.reshape(-1)[F]
    n = W.max() + 1
    _, lab = connected_components(coo_matrix((np.ones(2 * len(W), bool), (W[:, [0, 1]].T.ravel(), W[:, [1, 2]].T.ravel())), (n, n)), directed=False)
    fl = np.unique(lab[W[:, 0]], return_inverse=True)[1]
    m = fl.max() + 1
    order = np.argsort(fl, kind='stable')
    faces = np.split(order, np.searchsorted(fl[order], np.arange(1, m)))
    T = V[F]
    par = list(range(m + 1))                    # m 号是地面

    def find(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i
    todo = []
    pole = np.array([[p[0], p[2]] for p in poles])
    for i, fs in enumerate(faces):
        P = T[fs].reshape(-1, 3)
        x, y, z = P[P[:, 2].argmin()]
        road = min(abs(abs(x) - 80), abs(abs(y) - 80)) < 4
        if z <= (0 if road else .12) + .016:         # 落花贴片比地砖高 1.3 厘米
            par[i] = m
        elif z > 5 and (np.hypot(*(P[:, None, :2] - pole[None]).transpose(2, 0, 1)) < 1).any():
            par[i] = m
        else:
            todo.append(i)
    tree = BVHTree.FromPolygons(V.tolist(), F.tolist())
    owner = fl.tolist()
    rng = np.random.default_rng(1)

    def points(i):
        t = T[faces[i]]
        yield from rng.permutation(np.unique(t.reshape(-1, 3), axis=0)).tolist()
        s = tol * 1.3
        e = np.linalg.norm(np.roll(t, -1, axis=1) - t, axis=2)
        for q, w in zip(t, e):                  # 面上撒点：以最长边为底，一排一排往顶点收
            j = int(w.argmax())
            a, ab, ac = q[j], q[(j + 1) % 3] - q[j], q[(j + 2) % 3] - q[j]
            L = float(w[j])
            rows = max(1, math.ceil(np.linalg.norm(np.cross(ab, ac)) / L / s))
            for r in range(rows + 1):
                f = 1 - r / rows
                u = np.linspace(0, f, max(1, math.ceil(L * f / s)) + 1)[:, None]
                yield from (a + u * ab + (1 - f) * ac).tolist()
    gen = {i: points(i) for i in todo}
    moved = True
    while moved:
        moved = False
        for i in list(gen):
            if find(i) == find(m):
                del gen[i]
                continue
            for p in gen[i]:
                hit = False
                for _, _, f, _ in tree.find_nearest_range(p, tol):
                    a, b = find(i), find(owner[f])
                    if a != b:
                        par[min(a, b)] = max(a, b)
                        hit = True
                if hit:
                    moved = True
                    break
            else:
                del gen[i]
    groups = {}
    for i in todo:
        if find(i) != find(m):
            groups.setdefault(find(i), []).append(i)
    out = []
    for g in groups.values():
        P = T[np.concatenate([faces[i] for i in g])].reshape(-1, 3)
        lo, hi = P.min(0), P.max(0)
        out.append([[round(float(v), 2) for v in (lo[0], lo[2], lo[1])], [round(float(v), 2) for v in (hi[0], hi[2], hi[1])]])
    return sorted(out)


RES = .1
X0, Z0, NX, NZ = -240.0, -240.0, 4800, 3300


def raster_tris(T2, grid, val):
    """把 xz 平面上的三角面涂进网格（保守取整到格心）。"""
    for t in T2:
        lo = np.floor((t.min(0) - (X0, Z0)) / RES).astype(int)
        hi = np.ceil((t.max(0) - (X0, Z0)) / RES).astype(int)
        lo, hi = np.maximum(lo, 0), np.minimum(hi, (NX, NZ))
        if (hi <= lo).any():
            continue
        gx = X0 + (np.arange(lo[0], hi[0]) + .5) * RES
        gz = Z0 + (np.arange(lo[1], hi[1]) + .5) * RES
        X, Z = np.meshgrid(gx, gz)
        s = [(t[(i + 1) % 3][0] - t[i][0]) * (Z - t[i][1]) - (t[(i + 1) % 3][1] - t[i][1]) * (X - t[i][0]) for i in range(3)]
        m = ((s[0] >= -1e-6) & (s[1] >= -1e-6) & (s[2] >= -1e-6)) | ((s[0] <= 1e-6) & (s[1] <= 1e-6) & (s[2] <= 1e-6))
        grid[lo[1]:hi[1], lo[0]:hi[0]][m] = val


def reach(col, layout, foot):
    T = tri_arrays(col)
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    ln = np.linalg.norm(n, axis=1)
    nz = n[:, 2] / np.maximum(ln, 1e-12)
    flat = nz > .7
    zmax = T[:, :, 2].max(1)
    ground = np.zeros((NZ, NX), bool)
    raster_tris(T[flat & (zmax < .5)][:, :, :2], ground, True)
    solid = np.zeros((NZ, NX), bool)
    # 会挡人的：顶面高出地面 0.35 米以上的碰撞体，取它的水平投影
    top = T[flat & (zmax >= .5)]
    raster_tris(top[:, :, :2], solid, True)
    wall = T[(np.abs(nz) < .5) & (zmax > .5)]
    for t in wall:
        for i in range(3):
            a, b = t[i], t[(i + 1) % 3]
            k = max(2, int(np.hypot(*(b - a)[:2]) / (RES * .5)) + 1)
            p = a[None, :2] + (b - a)[None, :2] * np.linspace(0, 1, k)[:, None]
            q = ((p - (X0, Z0)) / RES).astype(int)
            q = q[(q[:, 0] >= 0) & (q[:, 0] < NX) & (q[:, 1] >= 0) & (q[:, 1] < NZ)]
            solid[q[:, 1], q[:, 0]] = True
    static = solid.copy()
    for pid, x, z, hw, hd, yaw in foot:
        if pid in ('cone',):
            continue
        a = math.radians(yaw)
        ux, uz = np.array([math.cos(a), -math.sin(a)]), np.array([math.sin(a), math.cos(a)])
        c = np.array([x, z])
        if pid == 'bus_stop':        # 候车亭只有背板和立柱挡人
            back = c - uz * (hd - .1)
            P = [back + ux * sx * hw + uz * sz * .1 for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        else:
            P = [c + ux * sx * hw + uz * sz * hd for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        raster_tris(np.array([[P[0], P[1], P[2]], [P[0], P[2], P[3]]]), solid, True)
    for x, z in OPENINGS:                       # 口子外面接着街区地面，补 1.2 米当作可走
        h = z in (87, 73, -73, -87) and x in (-160, 0, 160)
        s = 1 if (z in (87, -73) if h else x in (-73, 87)) else -1
        i, j = cell(x, z)
        k, d = 30, 12
        if h:
            ground[min(i, i + s * d) - 1:max(i, i + s * d) + 2, j - k:j + k] = True
        else:
            ground[i - k:i + k, min(j, j + s * d) - 1:max(j, j + s * d) + 2] = True
    dist = ndimage.distance_transform_edt(~(solid | ~ground)) * RES
    dstat = ndimage.distance_transform_edt(~(static | ~ground)) * RES
    free = dist >= .4
    lab, _ = ndimage.label(free, structure=np.ones((3, 3)))
    return ground, static, dist, dstat, lab


def footprints(L):
    """公共道具的占地：(id, x, z, 半宽, 半深, yaw)。树只算树干。"""
    from plan import SIZE
    out = []
    for p in L['props']:
        w, d, _ = SIZE[p['id']]
        tree = p['id'].startswith(('sakura', 'tree_', 'ginkgo'))
        out.append((p['id'], p['pos'][0], p['pos'][2], .22 if tree else w / 2 * p['scale'], .22 if tree else d / 2 * p['scale'], p['yaw']))
    return out


def corners(f, grow=0.0):
    _, x, z, hw, hd, yaw = f
    a = math.radians(yaw)
    ux, uz = np.array([math.cos(a), -math.sin(a)]), np.array([math.sin(a), math.cos(a)])
    return np.array([np.array([x, z]) + ux * sx * (hw + grow) + uz * sz * (hd + grow) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))])


def clashes(foot, static):
    """道具互相重叠，或者压在自己的碰撞体上。"""
    C = [corners(f) for f in foot]
    bad = []
    for i, f in enumerate(foot):
        for j in range(i + 1, len(foot)):
            g = foot[j]
            if abs(f[1] - g[1]) > 4 or abs(f[2] - g[2]) > 4 or f[0] == g[0] == 'guard_rail':
                continue
            if all(min(max(A @ n), max(B @ n)) - max(min(A @ n), min(B @ n)) > .02 for A, B, n in
                   [(C[i], C[j], np.array([-(P[(k + 1) % 4] - P[k])[1], (P[(k + 1) % 4] - P[k])[0]]) / max(np.linalg.norm(P[(k + 1) % 4] - P[k]), 1e-6)) for P in (C[i], C[j]) for k in range(2)]):
                bad.append((f[0], g[0], round(f[1], 1), round(f[2], 1)))
        P = corners(f, -.06)
        for s in np.linspace(0, 1, 7):
            for t in np.linspace(0, 1, 5):
                x, z = (P[0] * (1 - s) + P[1] * s) * (1 - t) + (P[3] * (1 - s) + P[2] * s) * t
                if static[cell(x, z)]:
                    bad.append((f[0], '自建件', round(f[1], 1), round(f[2], 1)))
                    break
            else:
                continue
            break
    return bad


def cell(x, z):
    return int((z - Z0) / RES), int((x - X0) / RES)


def near_label(lab, x, z, r=.5):
    i, j = cell(x, z)
    k = int(r / RES)
    w = lab[max(0, i - k):i + k + 1, max(0, j - k):j + k + 1]
    v = w[w > 0]
    return Counter(v.tolist()).most_common(1)[0][0] if len(v) else 0


# ================================================================ 主流程
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--game', default=str(GAME))
    ap.add_argument('--art', default=str(HERE))
    ap.add_argument('--repro', action='store_true')
    a = ap.parse_args()
    game, art = Path(a.game), Path(a.art)
    t0 = time.time()
    L = json.loads((game / 'layout.json').read_text(encoding='utf-8'))
    M = json.loads((game / 'materials.json').read_text(encoding='utf-8'))
    foot = footprints(L)

    # —— FBX
    stats = {}
    objs = {}
    for f, limit in (('roads', 150000), ('roads_col', 8000), ('roads_far', 6000)):
        roots, mats, O = load(game / f'{f}.fbx')
        objs[f] = O
        n = sum(len(d['F']) if d['tri'] else 0 for d in O.values())
        T = tri_arrays(O)
        lo, hi = T.min((0, 1)), T.max((0, 1))
        stats[f] = dict(objects=len(O), triangles=n, bounds_unity=dict(min=[round(float(v), 3) for v in (lo[0], lo[2], lo[1])], max=[round(float(v), 3) for v in (hi[0], hi[2], hi[1])]))
        ok(f'{f}：只有一个根 Empty，网格直接挂它下面', roots == [f] and all(d['parent'] == f for d in O.values()), roots)
        rt, ax, linked = root_meta(game / f'{f}.fbx', f)
        ok(f'{f}：根变换为单位矩阵，Y 朝上，单位 1 米', rt and ax['UpAxis'] == 1 and ax['UnitScaleFactor'] == 100, ax)
        raw = (game / f'{f}.fbx').read_bytes()
        ok(f'{f}：材质只有名字，没有带进贴图和本机路径', not linked and not any(k in raw for k in (b'/home/', b'/tmp/', b'/root/')))
        ok(f'{f}：全部三角面，不超过 {limit}', all(d['tri'] for d in O.values()) and n <= limit, n)
        ok(f'{f}：没有零面积面', bool((np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) > 1e-10).all()))
    R = objs['roads']
    b = stats['roads']['bounds_unity']
    ok('模型范围在 ±233.1 以内（z 到 87.1）', b['min'][0] > -233.1 and b['max'][0] < 233.1 and b['min'][2] > -233.1 and b['max'][2] < 87.1, b)
    ok('切块名是 V_列_行 或 A_*', all(n.startswith(('V_', 'A_')) for n in R))
    ok('每块材质槽不超过 12', max(len(d['mats']) for d in R.values()) <= 12, max(len(d['mats']) for d in R.values()))
    used = {m for f in ('roads', 'roads_far') for d in objs[f].values() for m in d['mats']}
    ok('材质名都在 materials.json 里', used <= set(M), sorted(used - set(M)))
    ok('materials.json 没有用不上的材质', set(M) <= used, sorted(set(M) - used))
    ok('每个网格都有 UV', all('uv' in d for f in ('roads', 'roads_far') for d in objs[f].values()))
    ok('顶点色叫 Col，byte color', all(d.get('colname') == 'Col' and d.get('coltype') == 'BYTE_COLOR' for f in ('roads', 'roads_far') for d in objs[f].values()))
    col = np.concatenate([d['col'] for d in R.values()])
    ok('Col：R 在 0.35–1，A=1', col[:, 0].min() > .35 and col[:, 3].min() > .99, [round(float(col[:, 0].min()), 2), round(float(col[:, 0].max()), 2)])
    ok('Col：只有植物和旗子带摆动量 G', float(col[:, 1].max()) <= .6, round(float(col[:, 1].max()), 2))
    agree = []
    for d in R.values():
        T = d['V'][d['F']]
        fn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
        fn /= np.linalg.norm(fn, axis=1)[:, None]
        agree.append(np.einsum('ij,ikj->ik', fn, d['N'].reshape(-1, 3, 3)).min(1))
    agree = np.concatenate(agree)
    ok('法线与面朝向一致（没有反面）', float((agree < .2).mean()) < .001, dict(min=round(float(agree.min()), 3), share=round(float((agree < .2).mean()), 5)))
    J = {'J_sw': (-80, -80), 'J_se': (80, -80), 'J_nw': (-80, 80), 'J_ne': (80, 80)}
    err = 0
    for n, d in R.items():
        if n.startswith('A_'):
            j = J['_'.join(n.split('_')[2:4])]
            err = max(err, abs(d['origin'][0] - j[0]), abs(d['origin'][1] - j[1]), abs(d['V'][:, 0].mean() - j[0]) - 9, abs(d['V'][:, 1].mean() - j[1]) - 9)
    ok('信号灯对象的原点在各自路口中心，灯面在路口 9 米内', err < 1e-3, round(float(err), 4))
    ok('路口中心处路面高 0', all(probe(R, x, z) is not None and abs(probe(R, x, z)) < .012 for x, z in J.values()))
    ok('街区边界处人行道高 0.12', all(abs((probe(R, x + dx, z + dz) or 9) - .12) < .002 for x, z, dx, dz in ((0, 87, 0, -.05), (0, 73, 0, .05), (-160, -87, 0, .05), (-73, 0, -.05, 0), (87, -160, -.05, 0), (160, -73, 0, -.05))))
    names = np.concatenate([np.array([d['mats'][i] for i in d['mi']]) for d in R.values()])
    hits, bad = coplanar_overlaps(tri_arrays(R), names)
    nh = sum(hits.values())
    OUT['coplanar_samples'] = bad[:60]
    ok('同向共面重叠', nh == 0, {'/'.join(k): v for k, v in hits.most_common(6)} if nh else 0)
    air = floating(R, [p['pos'] for p in L['props'] if p['id'] == 'utility_pole'])
    ok('没有悬空件（每一块都连得到地面或电线杆）', not air, dict(count=len(air), boxes=air[:12]) if air else 0)

    # —— 贴图
    tot = 0
    good = True
    for f in sorted((game / 'tex').glob('*.png')):
        w, h = Image.open(f).size
        tot += f.stat().st_size
        good &= all(v & (v - 1) == 0 and v <= 2048 for v in (w, h))
    ok('贴图边长是 2 的幂且不超过 2048', good)
    ok('贴图合计不超过 12 MB', tot < 12e6, round(tot / 1e6, 2))
    ok('materials.json 里的贴图都在', all((game / 'tex' / m['tex']).exists() for m in M.values()))

    # —— 可达性
    ground, static, dist, dstat, lab = reach(objs['roads_col'], L, foot)
    pts = [('spawn', s['id'], s['pos']) for s in L['spawns']] + [('spot', s['id'], s['pos']) for s in L['spots']] + [('stand', i, s['pos']) for i, s in enumerate(L['stands'])] + [('walk', i, p) for i, p in enumerate(L['walk']['nodes'])]
    off = [(k, i) for k, i, p in pts if not in_ground(ground, p[0], p[2])]
    ok('点位都在地面上', not off, off[:8])
    seat = {s['id'] for s in L['spots'] if s['kind'] == 'sit'}
    inn = [(k, i, round(float(dstat[cell(p[0], p[2])]), 2)) for k, i, p in pts if k != 'walk' and i not in seat and dstat[cell(p[0], p[2])] < .28]
    ok('点位不在碰撞体里', not inn, inn[:8])
    main_ = Counter(near_label(lab, s['pos'][0], s['pos'][2]) for s in L['spawns']).most_common(1)[0][0]
    un = [s['id'] for s in L['spawns'] if near_label(lab, s['pos'][0], s['pos'][2]) != main_]
    ok('出生点互相走得到', not un, un)
    un = [f'{x},{z}' for x, z in OPENINGS if near_label(lab, x + (-.6 if x in (87, -73) else .6 if x in (-87, 73) else 0), z + (-.6 if z in (87, -73) else .6 if z in (-87, 73) else 0)) != main_]
    ok(f'走得到全部 {len(OPENINGS)} 个街区口子（0.4 米半径，算上公共道具）', not un, un)
    un = [s['id'] for s in L['spots'] if not touch(lab, s['pos'], main_, 1.0 if s['kind'] == 'sit' else .55)]
    ok(f'走得到全部 {len(L["spots"])} 个 spot', not un, un)
    clear = []
    for x, z in OPENINGS:                       # 口子净宽
        h = z in (87, 73, -73, -87)
        w = 0
        for s in (-1, 1):
            q = 0
            while q < 8:
                px, pz = (x + s * q, z) if h else (x, z + s * q)
                ins = .5 * (1 if (z in (73, -87) and h) or (not h and x in (-87, 73)) else -1)
                i, j = cell(px + (0 if h else ins), pz + (ins if h else 0))
                if dist[i, j] <= .05:
                    break
                q += .1
            w += q
        clear.append(round(w, 1))
    ok('口子净宽不小于 6 米', min(clear) >= 6, min(clear))
    # 走不出去：能走到的格子离边界的距离
    zz, xx = np.nonzero(lab == main_)
    wx, wz = X0 + (xx + .5) * RES, Z0 + (zz + .5) * RES
    ok('六个断头都走不过去', wx.min() > -224.5 and wx.max() < 227.5 and wz.min() > -228.2, dict(x=[round(float(wx.min()), 1), round(float(wx.max()), 1)], z=round(float(wz.min()), 1)))

    # 断头里面是封死的：就算街区地面全都能走，也进不去
    zz, xx = np.mgrid[0:NZ, 0:NX]
    wx, wz = X0 + (xx + .5) * RES, Z0 + (zz + .5) * RES
    inn = (np.abs(wx) < 233) & (wz > -233) & (wz < 233)
    lb, _ = ndimage.label(inn & ~static, structure=np.ones((3, 3)))
    home = lb[cell(0, 0)]
    leak = [n for n, x, z in (('学园路西', -229, 80), ('镜面路西', -229, -80), ('学园路东', 231, 80), ('镜面路东', 231, -80), ('旧港路南', -80, -231), ('潜川路南', 80, -231)) if lb[cell(x, z)] == home]
    ok('断头里侧从街区那边也钻不进去', not leak, leak)
    bad = clashes(foot, static)
    ok('公共道具互不重叠，也不压在自己的大件上', not bad, bad[:8])

    # —— 路网
    N, E = np.array(L['walk']['nodes']), L['walk']['edges']
    adj = [[] for _ in N]
    for i, j, w in E:
        adj[i].append(j)
        adj[j].append(i)
    seen, dq = {0}, deque([0])
    while dq:
        for j in adj[dq.popleft()]:
            if j not in seen:
                seen.add(j)
                dq.append(j)
    ok('人行路网连通', len(seen) == len(N), f'{len(N)} 点 {len(E)} 边')
    miss = [o for o in OPENINGS if np.hypot(N[:, 0] - o[0], N[:, 2] - o[1]).min() > .01]
    ok('路网在每个口子的边界中点都有节点', not miss, miss)
    worst = []
    for i, j, w in E:
        p, q = N[i], N[j]
        k = max(2, int(np.hypot(*(q - p)[[0, 2]]) / .1))
        t = np.linspace(0, 1, k)[:, None]
        s = p + (q - p) * t
        m = min(float(dist[cell(x, z)]) for x, _, z in s)
        worst.append((round(m, 2), i, j))
    worst.sort()
    ok('路网每条边两侧至少留 0.35 米', worst[0][0] >= .35, [(w, N[i][[0, 2]].tolist(), N[j][[0, 2]].tolist()) for w, i, j in worst[:4]])

    # —— 车道
    lanes = {q['id']: q for q in L['lanes']}
    ok('车道 next 都存在', all(n in lanes for q in lanes.values() for n in q['next']))
    ok('每条车道都有下一条（车能一直开）', all(q['next'] for q in lanes.values()), len(lanes))
    gap = max(math.dist(q['points'][-1], lanes[n]['points'][0]) for q in lanes.values() for n in q['next'])
    ok('车道首尾相接', gap < .02, round(gap, 3))
    turn = 0
    for q in lanes.values():
        for n in q['next']:
            P = [np.array(p) for p in q['points']][-2:] + [np.array(p) for p in lanes[n]['points']][1:2]
            a0, a1 = P[1] - P[0], P[2] - P[1]
            turn = max(turn, abs(math.degrees(math.atan2(a0[0] * a1[1] - a0[1] * a1[0], a0 @ a1))))
    ok('接头处转向不超过 25 度', turn < 25, round(turn, 1))
    rev = {k: set() for k in lanes}
    for q in lanes.values():
        for n in q['next']:
            rev[n].add(q['id'])

    def flood(s, g):
        seen, dq = {s}, deque([s])
        while dq:
            for n in g(dq.popleft()):
                if n not in seen:
                    seen.add(n)
                    dq.append(n)
        return seen
    s = next(iter(lanes))
    ok('任意车道都能开到任意车道', len(flood(s, lambda i: lanes[i]['next'])) == len(lanes) == len(flood(s, lambda i: rev[i])))
    hit = []
    for q in lanes.values():                    # 车身半宽 0.85 不碰路缘石和碰撞体
        P = np.array(q['points'])
        for p0, p1 in zip(P[:-1], P[1:]):
            for t in np.linspace(0, 1, max(2, int(math.dist(p0, p1) / .5))):
                x, z = p0 + (p1 - p0) * t
                if dist[cell(x, z)] < .85 or not in_road(x, z, .8):
                    hit.append((q['id'], round(float(x), 1), round(float(z), 1)))
                    break
    ok('车道中心线两侧 0.85 米没有障碍，不上人行道', not hit, hit[:5])
    ok('公交站都指向存在的车道', all(b['lane'] in lanes for b in L['bus_stops']), len(L['bus_stops']))

    # —— 数量
    C = Counter(s['kind'] for s in L['spots'])
    ok('stands ≥25，spots ≥12，含 1 个 wifi', len(L['stands']) >= 25 and len(L['spots']) >= 12 and C['wifi'] == 1, dict(stands=len(L['stands']), spots=len(L['spots']), kinds=dict(C)))
    wf = next(s for s in L['spots'] if s['kind'] == 'wifi')['pos']
    ok('信标位直径 2 米内没有东西', float(dist[cell(wf[0], wf[2])]) >= 1.0, round(float(dist[cell(wf[0], wf[2])]), 2))
    ids = [s['id'] for s in L['spots'] + L['spawns']]
    ok('点位 id 不重复', len(ids) == len(set(ids)))
    want = {(x, 80) for x in (-160, 0, 160)} | {(x, -80) for x in (-160, 0, 160)} | {(x, z) for x in (-80, 80) for z in (0, -160)}
    have = {(c['pos'][0], c['pos'][2]) for c in L['crossings']}
    ok('规定位置的斑马线都有，路口四面都有', want <= have and all(sum(c['light'] == j for c in L['crossings']) == (3 if j in ('J_nw', 'J_ne') else 4) for j in J), len(have))
    sig = {s['id']: s for s in L['signals']}
    ok('斑马线的灯号、信号组里的对象名都对得上', all(c['light'] in sig or c['light'] == '' for c in L['crossings']) and all(n in R for s in sig.values() for g in s['groups'].values() for n in g))
    need = {'spawns', 'doors', 'spots', 'stands', 'walk', 'props', 'lamps', 'sounds', 'movers', 'areas', 'lanes', 'crossings'}
    ok('layout 字段齐全', need <= set(L))
    ok('roads.blend 不超过 20 MB', (art / 'roads.blend').stat().st_size < 20e6, round((art / 'roads.blend').stat().st_size / 1e6, 2))

    # —— 复现
    if a.repro:
        with tempfile.TemporaryDirectory() as td:
            subprocess.run([sys.executable, str(HERE / 'build.py'), '--no-check', '--out', td], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            h = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
            files = sorted(p.relative_to(game) for p in game.rglob('*') if p.is_file() and p.suffix != '.meta')
            diff = [str(f) for f in files if not (Path(td) / 'game' / f).exists() or h(game / f) != h(Path(td) / 'game' / f)]
        ok('从零重建，逐文件哈希一致', not diff, diff or f'{len(files)} 个文件')
    old = art / 'report.json'
    if not a.repro and old.exists():
        prev = [c for c in json.loads(old.read_text(encoding='utf-8')).get('checks', []) if c['name'].startswith('从零重建')]
        for c in prev:
            c['note'] = '上一次 --repro 的结果'
            if not c['ok']:
                FAIL.append(c['name'])
        OUT['checks'] += prev
    OUT.update(key='roads', passed=not FAIL, failed=FAIL, fbx=stats, chunks=len([n for n in R if n.startswith('V_')]), animated=len([n for n in R if n.startswith('A_')]), materials=len(M), texture_mb=round(tot / 1e6, 2),
               layout={k: len(v) if isinstance(v, list) else dict(nodes=len(v['nodes']), edges=len(v['edges'])) for k, v in L.items() if isinstance(v, (list, dict))},
               props=dict(sorted(Counter(p['id'] for p in L['props']).items())))
    (art / 'report.json').write_text(json.dumps(OUT, ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o)) + '\n', encoding='utf-8')
    print(f'{len(OUT["checks"]) - len(FAIL)}/{len(OUT["checks"])} 通过，{time.time() - t0:.1f}s')
    sys.exit(1 if FAIL else 0)


def in_ground(g, x, z):
    """边界中点正好压在地面边线上，取周围一格。"""
    i, j = cell(x, z)
    return bool(g[i - 1:i + 2, j - 1:j + 2].any())


def touch(lab, p, m, r):
    i, j = cell(p[0], p[2])
    k = int(r / RES)
    return bool((lab[i - k:i + k + 1, j - k:j + k + 1] == m).any())


def in_road(x, z, h):
    """车身是否在车行道或路口圆角内。"""
    H = min(abs(z - 80), abs(z + 80)) <= 4 - h
    V = min(abs(x - 80), abs(x + 80)) <= 4 - h and z < 84
    if H or V:
        return True
    for jx in (-80, 80):
        for jz in (-80, 80):
            dx, dz = abs(x - jx), abs(z - jz)
            if dx <= 7 and dz <= 7 and math.hypot(7 - dx, 7 - dz) >= 3 + h:
                return True
    return False


def probe(objs, x, z, top=.5):
    """从上往下看，(x,z) 处低于 top 的最高面。"""
    best = None
    for d in objs.values():
        T = d['V'][d['F']]
        lo, hi = T.min(1), T.max(1)
        m = (lo[:, 0] <= x) & (hi[:, 0] >= x) & (lo[:, 1] <= z) & (hi[:, 1] >= z) & (hi[:, 2] < top)
        for t in T[m]:
            a, b, c = t
            det = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            if abs(det) < 1e-9:
                continue
            u = ((x - a[0]) * (c[1] - a[1]) - (z - a[1]) * (c[0] - a[0])) / det
            v = ((b[0] - a[0]) * (z - a[1]) - (b[1] - a[1]) * (x - a[0])) / det
            if u >= -1e-6 and v >= -1e-6 and u + v <= 1 + 1e-6:
                h = a[2] + u * (b[2] - a[2]) + v * (c[2] - a[2])
                best = h if best is None or h > best else best
    return best


if __name__ == '__main__':
    main()
