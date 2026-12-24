# -*- coding: utf-8 -*-
"""验收：重新读回交付的 FBX、json、贴图，逐条核对，结果进 report.json。

  python verify.py --room cafe     单间，结果写到 WORK/cafe.verify.json
  python verify.py --merge         汇总五间和公共文件，写 report.json
build.py 会自动并行调用。坐标除非特别说明都是 Unity 坐标 (x, 上, z)。
"""
import argparse
import collections
import json
import math
import os
import re
import sys
from pathlib import Path

import numpy as np

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import build as B  # noqa: E402

OUT = BASE.parents[2] / 'game/Assets/SystemPrompt/Resources/World/shop_rooms_b'
if os.environ.get('SRB_OUT'):
    OUT = Path(os.environ['SRB_OUT'])
KINDS = {'talk', 'shop', 'sit', 'look', 'item', 'photo', 'stall', 'board', 'cat', 'wifi', 'phone'}
POSES = {'stand', 'sit', 'lean', 'phone', 'queue', 'work', 'chat'}
WHO = {'student', 'adult', 'elder', 'child', 'staff', 'any'}
MKIND = {'opaque', 'ground', 'cutout', 'glass', 'window', 'sign', 'lamp', 'water'}
STEP = .30          # 迈得上去的高度
CELL = .05          # 可达性网格
MAX_TRI, MAX_COL, MAX_SLOT = 60000, 8000, 12


class Log:
    def __init__(s):
        s.checks = {}

    def add(s, name, ok, **kw):
        s.checks[name] = dict(ok=bool(ok), **kw)
        return ok


# ------------------------------------------------------------------ 直接读 FBX 二进制

def raw_fbx(path):
    """不经过 Blender 的导入器：读出网格顶点、节点变换，换算成 Unity 里看到的坐标。"""
    import bpy  # noqa: F401  先载入它，自带插件的路径才在
    from io_scene_fbx import parse_fbx
    root, ver = parse_fbx.parse(str(path))
    sec = {e.id: e for e in root.elems}
    gs = {}
    for p in sec[b'GlobalSettings'].elems[-1].elems:
        if p.id == b'P':
            gs[p.props[0].decode()] = p.props[4] if len(p.props) > 4 else None
    geo, model = {}, {}
    for e in sec[b'Objects'].elems:
        name = e.props[1].split(b'\x00')[0].decode() if len(e.props) > 1 and isinstance(e.props[1], bytes) else ''
        if e.id == b'Geometry':
            v = next(q for q in e.elems if q.id == b'Vertices').props[0]
            f = next(q for q in e.elems if q.id == b'PolygonVertexIndex').props[0]
            geo[e.props[0]] = (np.array(v, float).reshape(-1, 3), np.array(f, np.int64))
        elif e.id == b'Model':
            t = {'Lcl Translation': (0, 0, 0), 'Lcl Rotation': (0, 0, 0), 'Lcl Scaling': (1, 1, 1)}
            for q in e.elems:
                if q.id == b'Properties70':
                    for p in q.elems:
                        k = p.props[0].decode()
                        if k in t:
                            t[k] = tuple(p.props[4:7])
            model[e.props[0]] = dict(name=name, kind=e.props[2].decode(), **t)
    con = [(c.props[1], c.props[2]) for c in sec[b'Connections'].elems if c.props[0] == b'OO']
    par = {a: b for a, b in con if a in model}
    mesh = {b: a for a, b in con if a in geo and b in model}
    k = gs.get('UnitScaleFactor', 1) * .01
    out = {}
    for m, d in model.items():
        d['parent'] = model[par[m]]['name'] if par.get(m) in model else None
        if m in mesh:
            v, f = geo[mesh[m]]
            w = (v * np.array(d['Lcl Scaling']) + np.array(d['Lcl Translation'])) * k
            d['unity'] = w * np.array([-1, 1, 1])
            d['pivot'] = (np.array(d['Lcl Translation']) * k * np.array([-1, 1, 1])).tolist()
            d['poly'] = f
            assert np.all((f < 0).reshape(-1, 3) == [False, False, True]), d['name'] + ' 不是三角网'
            d['tri'] = np.where(f < 0, -f - 1, f).reshape(-1, 3)[:, ::-1]  # 翻手性后绕向跟着翻
        out[d['name']] = d
    return dict(axes=[gs.get(q) for q in ('UpAxis', 'UpAxisSign', 'FrontAxis', 'FrontAxisSign', 'CoordAxis', 'CoordAxisSign')], unit=k, nodes=out)


def reimport(path):
    """用 Blender 导入器再读一遍：材质名、UV、顶点色。"""
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path))
    res = {}
    for o in bpy.data.objects:
        d = dict(type=o.type, parent=o.parent.name if o.parent else None)
        if o.type == 'MESH':
            me = o.data
            n = len(me.loops)
            d['faces'] = len(me.polygons)
            d['quads'] = sum(1 for p in me.polygons if p.loop_total != 3)
            d['mats'] = [m.name if m else None for m in me.materials]
            mi = np.zeros(len(me.polygons), np.int32)
            me.polygons.foreach_get('material_index', mi)
            d['mi'] = mi
            d['uvs'] = [u.name for u in me.uv_layers]
            if me.uv_layers:
                uv = np.zeros(n * 2, np.float32)
                me.uv_layers[0].data.foreach_get('uv', uv)
                d['uv'] = uv.reshape(-1, 2)
            d['cols'] = [(c.name, c.data_type, c.domain) for c in me.color_attributes]
            if me.color_attributes:
                c = np.zeros(n * 4, np.float32)
                me.color_attributes[0].data.foreach_get('color_srgb', c)
                d['col'] = c.reshape(-1, 4)
            co = np.zeros(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get('co', co)
            w = np.array(o.matrix_world)
            d['world'] = co.reshape(-1, 3) @ w[:3, :3].T + w[:3, 3]
        res[o.name] = d
    return res


# ------------------------------------------------------------------ 碰撞体和可达性

def boxes_of(nodes):
    """碰撞体全是方盒，每 8 个点一只：底面四角、下沿、上沿。"""
    out = []
    for name, d in nodes.items():
        if 'unity' not in d:
            continue
        v = d['unity']
        assert len(v) % 8 == 0 and len(d['tri']) == len(v) // 8 * 12, name
        for q in v.reshape(-1, 8, 3):
            out.append((name, q[:4][:, [0, 2]], float(q[:, 1].min()), float(q[:, 1].max())))
    return out


def dist_poly(P, poly):
    """点到凸多边形的平面距离，里面是负数。"""
    a = poly
    s = np.sum(a[:, 0] * np.roll(a[:, 1], -1) - np.roll(a[:, 0], -1) * a[:, 1])
    if s < 0:
        a = a[::-1]
    best = np.full(P.shape[:-1], 1e9)
    ins = np.full(P.shape[:-1], -1e9)
    for i in range(len(a)):
        p, q = a[i], a[(i + 1) % len(a)]
        e = q - p
        L = np.hypot(*e)
        if L < 1e-9:
            continue
        r = P - p
        t = np.clip((r @ e) / L / L, 0, 1)
        d = np.linalg.norm(r - t[..., None] * e, axis=-1)
        best = np.minimum(best, d)
        ins = np.maximum(ins, (r[..., 0] * e[1] - r[..., 1] * e[0]) / L)
    return np.where(ins < 0, ins, best)


class Nav:
    def __init__(s, boxes, lo=STEP, hi=1.70):
        s.boxes = [b for b in boxes if not b[0].startswith('C_Door')]
        P = np.concatenate([b[1] for b in boxes])
        s.x0, s.z0 = P.min(0) - .5
        s.x1, s.z1 = P.max(0) + .5
        s.nx, s.nz = int((s.x1 - s.x0) / CELL) + 1, int((s.z1 - s.z0) / CELL) + 1
        X, Z = np.meshgrid(s.x0 + np.arange(s.nx) * CELL, s.z0 + np.arange(s.nz) * CELL, indexing='ij')
        s.G = np.stack([X, Z], -1)
        s.clear = np.full(X.shape, 1e9)   # 到最近障碍的距离
        s.floor = np.zeros(X.shape, bool)
        s.obs = [b for b in s.boxes if b[3] > lo and b[2] < hi]
        for b in s.obs:
            s.clear = np.minimum(s.clear, dist_poly(s.G, b[1]))
        for b in s.boxes:
            if abs(b[3]) < .02:
                s.floor |= dist_poly(s.G, b[1]) <= 0

    def ij(s, x, z):
        return int(round((x - s.x0) / CELL)), int(round((z - s.z0) / CELL))

    def flood(s, x, z, r):
        """从 (x,z) 出发、半径 r 的人能走到哪些格子。"""
        ok = (s.clear >= r - 1e-6) & s.floor
        seen = np.zeros(ok.shape, bool)
        i, j = s.ij(x, z)
        if not ok[i, j]:
            return seen
        seen[i, j] = True
        while True:
            m = seen.copy()
            m[1:] |= seen[:-1]
            m[:-1] |= seen[1:]
            m[:, 1:] |= seen[:, :-1]
            m[:, :-1] |= seen[:, 1:]
            m &= ok
            if (m == seen).all():
                return seen
            seen = m

    def near(s, seen, x, z):
        """离 (x,z) 最近的可达格子有多远。"""
        q = s.G[seen]
        return float(np.hypot(q[:, 0] - x, q[:, 1] - z).min()) if len(q) else 99.0

    def clr(s, x, z):
        return float(min(dist_poly(np.array([x, z]), b[1]) for b in s.obs))


def sealed(boxes, start, r=.10):
    """封闭性：半径 0.1 米的小球从出生点漫灌，水平和竖直都跑不出盒子围成的壳。"""
    st = [b for b in boxes]
    P = np.concatenate([b[1] for b in st])
    lo = np.array([P[:, 0].min() - 1, min(b[2] for b in st) - 1, P[:, 1].min() - 1])
    hi = np.array([P[:, 0].max() + 1, max(b[3] for b in st) + 1, P[:, 1].max() + 1])
    c = .125
    n = ((hi - lo) / c).astype(int) + 1
    X, Z = np.meshgrid(lo[0] + np.arange(n[0]) * c, lo[2] + np.arange(n[2]) * c, indexing='ij')
    G = np.stack([X, Z], -1)
    Y = lo[1] + np.arange(n[1]) * c
    solid = np.zeros((n[0], n[1], n[2]), bool)
    for _, poly, a, b in st:
        m = dist_poly(G, poly) <= r
        k = (Y >= a - r) & (Y <= b + r)
        solid[:, k, :] |= m[:, None, :]
    seen = np.zeros(solid.shape, bool)
    i, j, k = ((np.array(start) - lo) / c).round().astype(int)
    seen[i, j, k] = not solid[i, j, k]
    while True:
        m = seen.copy()
        for ax in range(3):
            a = [slice(None)] * 3
            b = [slice(None)] * 3
            a[ax], b[ax] = slice(1, None), slice(None, -1)
            m[tuple(a)] |= seen[tuple(b)]
            m[tuple(b)] |= seen[tuple(a)]
        m &= ~solid
        if (m == seen).all():
            break
        seen = m
    edge = seen[0].any() or seen[-1].any() or seen[:, 0].any() or seen[:, -1].any() or seen[:, :, 0].any() or seen[:, :, -1].any()
    return not edge and seen.any(), float(seen.sum() * c ** 3)


# ------------------------------------------------------------------ 网格质量

def caps(V, T, P):
    """建模时省掉的隐藏面（箱底、贴墙的背面）补回来，只用来判断谁挨着谁。
    本来就是凸的件用凸包补全；其余按开口边逐圈补扇面。"""
    import bmesh
    E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    Eo = np.concatenate([P, P, P])
    key = np.sort(E, 1)
    _, inv, cnt = np.unique(key, axis=0, return_inverse=True, return_counts=True)
    m = cnt[inv.ravel()] == 1
    V2, T2, P2 = [], [], []
    order = np.argsort(P, kind='stable')
    st, en = np.searchsorted(P[order], np.arange(P.max() + 2)), np.searchsorted(P[order], np.arange(P.max() + 2), 'right')
    hulled = set()
    for q in np.unique(Eo[m]).tolist():
        t = T[order[st[q]:en[q]]]
        vs = np.unique(t)
        if len(vs) < 4 or len(vs) > 260 or len(t) > 500:
            continue
        a, b_, c = V[t[:, 0]], V[t[:, 1]], V[t[:, 2]]
        n = np.cross(b_ - a, c - a)
        n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
        if ((V[vs][None] - a[:, None]) * n[:, None]).sum(-1).max() > 2e-4:
            continue
        bm = bmesh.new()
        bv = [bm.verts.new(v) for v in V[vs].tolist()]
        for i, v in enumerate(bv):
            v.index = i
        try:
            bmesh.ops.convex_hull(bm, input=bm.verts)
            bmesh.ops.triangulate(bm, faces=bm.faces)
            for f in bm.faces:
                T2.append(tuple(int(vs[v.index]) for v in f.verts))
                P2.append(q)
            hulled.add(q)
        except RuntimeError:
            pass
        bm.free()
    nxt = collections.defaultdict(list)
    own = {}
    for (a, b_), o in zip(E[m].tolist(), Eo[m].tolist()):
        if o not in hulled:
            nxt[a].append(b_)
            own[a] = o
    while nxt:
        a = next(iter(nxt))
        loop, q = [a], a
        while True:
            w = nxt[q].pop()
            if not nxt[q]:
                del nxt[q]
            if w == a or w not in nxt:
                break
            loop.append(w)
            q = w
        if len(loop) >= 3:
            c = len(V) + len(V2)
            V2.append(V[loop].mean(0))
            for i in range(len(loop)):
                T2.append((loop[(i + 1) % len(loop)], loop[i], c))
                P2.append(own[a])
    if not T2:
        return V, T, P
    return (np.concatenate([V, V2]) if V2 else V), np.concatenate([T, T2]), np.concatenate([P, P2])


def mesh_quality(rid, nodes, imp, info, cams, lay):
    """退化面、同向共面重叠、悬空件、从人眼看过去的反面、贴图拉伸。"""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    z = np.load(B.WORK / f'{rid}.parts.npz')
    V, T, P, M, UV, base = [], [], [], [], [], 0
    for name, d in nodes.items():
        if 'unity' not in d:
            continue
        v, t = d['unity'], d['tri']
        V.append(v)
        T.append(t + base)
        P.append(z[name + '__part'])
        assert len(P[-1]) == len(t), name
        M += [imp[name]['mats'][i] for i in imp[name]['mi']]
        UV.append(imp[name]['uv'].reshape(-1, 3, 2)[:, ::-1])   # 三角的绕向翻过，贴图坐标跟着翻
        base += len(v)
    V, T, P, UV = np.concatenate(V), np.concatenate(T), np.concatenate(P), np.concatenate(UV)
    M = np.array(M)
    lab = [q[1] for q in info['parts']]
    free = np.array([q[2] for q in info['parts']], bool)
    A, Bv, C = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    N = np.cross(Bv - A, C - A)
    ar = np.linalg.norm(N, axis=1) / 2
    N /= np.maximum(ar * 2, 1e-12)[:, None]
    res = {}
    bad = np.where(ar < 1e-9)[0]
    res['degenerate'] = dict(count=int(len(bad)), where=collections.Counter(lab[P[i]] for i in bad).most_common(5))

    tree = BVHTree.FromPolygons(V.tolist(), T.tolist(), epsilon=0)
    # —— 同向共面：两件东西的面贴在一起、朝向一样，画面上会闪
    cen = (A + Bv + C) / 3
    S = [(cen, np.arange(len(T)))]
    big = np.where(ar > 4e-4)[0]
    for q in (A, Bv, C):
        S.append((cen[big] * .5 + q[big] * .5, big))
    pts, own = np.concatenate([q[0] for q in S]), np.concatenate([q[1] for q in S])
    w = np.where(ar > 4e-4, ar / 4, ar)
    hit = collections.Counter()
    ex = {}
    skip = np.array([m == 'M_Sky' for m in M])
    for p, i in zip(pts.tolist(), own.tolist()):
        if ar[i] < 2e-6 or skip[i]:
            continue
        for co, no, j, dd in tree.find_nearest_range(p, .0009):
            if j == i or P[j] == P[i] or skip[j]:
                continue
            if float(N[i] @ N[j]) > .9995:
                n = Vector(N[i].tolist())
                h = tree.ray_cast(Vector(p) + n * .0012, n, .03)
                if h[2] is not None:       # 外面还盖着东西，看不见
                    continue
                k = tuple(sorted((lab[P[i]], lab[P[j]])))
                hit[k] += w[i]
                ex.setdefault(k, [round(c, 3) for c in p])
                break
    tot = sum(hit.values())
    res['coplanar'] = dict(area_cm2=round(tot * 1e4, 1), pairs=[[*k, round(v * 1e4, 1), ex[k]] for k, v in hit.most_common(12)])

    # —— 悬空：把相交或贴着（6 毫米内）的部件连起来，连不到房子的就是悬空
    n = len(info['parts'])
    VV, TT, PP = caps(V, T, P)
    solid = BVHTree.FromPolygons(VV.tolist(), TT.tolist(), epsilon=0)
    par = list(range(n))

    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    pl = P.tolist()
    pp = PP.tolist()
    for a, b in solid.overlap(solid):
        a, b = find(pp[a]), find(pp[b])
        if a != b:
            par[a] = b
    used = np.zeros(n, bool)
    used[P] = True
    room = {i for i in range(n) if used[i] and lab[i] in ('room', '窗外')}
    r0 = min(room)
    for i in room:
        par[find(i)] = find(r0)
    tri = VV[TT]
    E = np.concatenate([tri.reshape(-1, 3), (tri[:, 0] + tri[:, 1]) / 2, (tri[:, 1] + tri[:, 2]) / 2, (tri[:, 2] + tri[:, 0]) / 2, tri.mean(1)])
    Eo = np.concatenate([np.repeat(PP, 3), PP, PP, PP, PP])
    loose = np.array([find(int(q)) != find(r0) for q in range(n)])
    for rnd in range(4):
        ids = np.where(loose[Eo])[0]
        if not len(ids):
            break
        for p, o in zip(E[ids].tolist(), Eo[ids].tolist()):
            for co, no, j, dd in solid.find_nearest_range(p, .006):
                if pp[j] != o:
                    a, b = find(o), find(pp[j])
                    if a != b:
                        par[a] = b
        new = np.array([find(int(q)) != find(r0) for q in range(n)])
        if (new == loose).all():
            break
        loose = new
    # 插在里面的也算连着：六个方向里至少五个先碰到同一件（立杆插进人台、垫板嵌进柜子）
    corner = [T[P == q].ravel() for q in range(n)]
    ax6 = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
    for rnd in range(3):
        moved = False
        for q in np.where(loose & used)[0].tolist():
            vs = V[np.unique(corner[q])]
            for p in vs[::max(1, len(vs) // 40)].tolist():
                me = find(q)
                c = collections.Counter()
                for d in ax6:
                    j = tree.ray_cast([p[k] + d[k] * 1e-4 for k in range(3)], d, .8)[2]
                    if j is not None and find(pl[j]) != me:
                        c[find(pl[j])] += 1
                for k, m in c.items():
                    if m >= 5:
                        par[me] = k
                        moved = True
                        break
        loose = np.array([find(int(q)) != find(r0) for q in range(n)])
        if not moved:
            break
    # 反过来再量一遍：旁边东西的角点离悬着的件近不近（细线的端头、长杆的中段）
    if (loose & used).any():
        lt = np.where(loose[PP])[0]
        small = BVHTree.FromPolygons(VV.tolist(), TT[lt].tolist(), epsilon=0)
        c = VV[TT[lt]].reshape(-1, 3)
        m = ~loose[Eo] & (E > c.min(0) - .006).all(1) & (E < c.max(0) + .006).all(1)
        for p, o in zip(E[m].tolist(), Eo[m].tolist()):
            for co, no, j, dd in small.find_nearest_range(p, .006):
                a, b = find(o), find(pp[lt[j]])
                if a != b:
                    par[a] = b
        loose = np.array([find(int(q)) != find(r0) for q in range(n)])
    fl = [i for i in range(n) if used[i] and loose[i] and not free[i]]
    grp = collections.defaultdict(list)
    for i in fl:
        grp[find(i)].append(i)
    items = []
    for g in grp.values():
        m = np.isin(P, g)
        c = V[T[m]].reshape(-1, 3)
        rest = BVHTree.FromPolygons(V.tolist(), T[~m].tolist(), epsilon=0)
        gap = min((rest.find_nearest(q)[3] or 9) for q in c[::max(1, len(c) // 400)].tolist())
        items.append([lab[g[0]], len(g), [round(float(q), 2) for q in (c.min(0) + c.max(0)) / 2], [round(float(q), 2) for q in c.max(0) - c.min(0)], round(float(gap), 4)])
    res['floating'] = dict(count=len(items), items=sorted(items, key=lambda q: -q[4])[:40])

    # —— 反面：人能站到的地方往四面八方看，第一眼碰到的面必须朝着人
    eyes = [(c['eye'][0], c['eye'][2], c['eye'][1]) for c in cams if not c.get('ortho')]
    eyes += [(q[0], h, q[2]) for q in lay['walk']['nodes'] for h in (1.6, .8) if q[2] > .3]
    k = 2600
    i = np.arange(k) + .5
    ph, th = np.arccos(1 - 2 * i / k), math.pi * (1 + 5 ** .5) * i
    D = np.stack([np.cos(th) * np.sin(ph), np.cos(ph), np.sin(th) * np.sin(ph)], 1).tolist()
    back, rays, exb = collections.Counter(), 0, {}
    clear = {n_ for n_, m_ in info['mats'].items() if m_['kind'] in ('glass', 'cutout')}
    for e in eyes:
        for d in D:
            o = e
            for _ in range(6):
                co, no, j, dd = tree.ray_cast(o, d, 30)
                if j is None:
                    break
                if float(N[j] @ np.array(d)) > 1e-4:
                    if any(float(N[q[2]] @ np.array(d)) < -1e-4 for q in tree.find_nearest_range(co, .0015)):
                        break              # 双面布：同一处另有一面朝着人
                    if M[j] in clear:      # 透明件从背面看就穿过去
                        o = tuple(co[q] + d[q] * 1e-4 for q in range(3))
                        continue
                    key = lab[pl[j]] + '/' + M[j]
                    back[key] += 1
                    exb.setdefault(key, [round(c, 2) for c in co])
                elif M[j] in clear:
                    o = tuple(co[q] + d[q] * 1e-4 for q in range(3))
                    continue
                break
            rays += 1
    res['backface'] = dict(rays=rays, hits=sum(back.values()), where=[[a, c, exb[a]] for a, c in back.most_common(10)])

    # —— 贴图拉伸：同一个面上两个方向的贴图密度差太多
    e1, e2 = Bv - A, C - A
    L1 = np.linalg.norm(e1, axis=1)
    ux = e1 / np.maximum(L1, 1e-9)[:, None]
    uy = np.cross(N, ux)
    x2, y2 = (e2 * ux).sum(1), (e2 * uy).sum(1)
    t1, t2 = UV[:, 1] - UV[:, 0], UV[:, 2] - UV[:, 0]
    det = L1 * y2
    okk = (ar > 8e-4) & (np.abs(det) > 1e-9)
    J = np.zeros((len(T), 2, 2))
    J[okk, :, 0] = t1[okk] / L1[okk, None]
    J[okk, :, 1] = (t2[okk] - J[okk, :, 0] * x2[okk, None]) / y2[okk, None]
    from PIL import Image
    tex = {m: info['mats'][m]['tex'] for m in info['mats']}
    size = {m: Image.open(OUT / 'tex' / t).size if t else (1, 1) for m, t in tex.items()}
    J *= np.array([size[m] for m in M], float)[:, :, None]     # 每米多少像素
    sv = np.linalg.svd(J, compute_uv=False)
    lim = np.array([5 if tex[m] == 'wood.png' else 3 for m in M])    # 木纹顺着纹理方向拉长看不出来，放宽到 5
    st = okk & (sv[:, 1] > 12) & (sv[:, 0] / np.maximum(sv[:, 1], 1e-9) > lim) & np.array([bool(tex[m]) and m not in ('M_Sky', 'M_Steam') for m in M])
    cs = collections.Counter()
    for i in np.where(st)[0]:
        cs[lab[P[i]] + '/' + M[i]] += ar[i]
    res['stretch'] = dict(area_m2=round(float(sum(cs.values())), 3), where=[[a, round(c, 3)] for a, c in cs.most_common(8)])
    return res


# ------------------------------------------------------------------ 单间

def check_room(rid):
    L = Log()
    info = json.loads((B.WORK / f'{rid}.info.json').read_text(encoding='utf-8'))
    lay = json.loads((OUT / f'{rid}.json').read_text(encoding='utf-8'))
    mats = json.loads((OUT / 'materials.json').read_text(encoding='utf-8')) if (OUT / 'materials.json').exists() else info['mats']
    raw = raw_fbx(OUT / f'{rid}.fbx')
    rcol = raw_fbx(OUT / f'{rid}_col.fbx')
    imp = reimport(OUT / f'{rid}.fbx')
    N, CN = raw['nodes'], rcol['nodes']
    meshes = {k: d for k, d in N.items() if 'unity' in d}

    # 结构：根节点在原点、单位变换，网格直接挂在下面
    root = N.get(rid)
    unit = lambda d: max(abs(v) for v in d['Lcl Rotation']) < 1e-4 and max(abs(v - 1) for v in d['Lcl Scaling']) < 1e-5
    names_ok = all(re.fullmatch(r'V_0_0|Ceiling|A_\w+', k) for k in meshes)
    L.add('fbx_structure', root and root['kind'] == 'Null' and unit(root) and max(map(abs, root['Lcl Translation'])) < 1e-6 and all(d['parent'] == rid and unit(d) for d in meshes.values()) and names_ok
          and 'V_0_0' in meshes and 'Ceiling' in meshes and raw['axes'] == [1, 1, 2, 1, 0, 1] and abs(raw['unit'] - 1) < 1e-6,
          objects=sorted(meshes), axes=raw['axes'], metres_per_unit=raw['unit'])
    croot = CN.get(rid + '_col')
    cm = {k: d for k, d in CN.items() if 'unity' in d}
    L.add('col_structure', croot and unit(croot) and all(d['parent'] == rid + '_col' and unit(d) for d in cm.values()) and 'C_static' in cm and all(k == 'C_static' or 'A_' + k[2:] in meshes for k in cm), objects=sorted(cm))

    # 坐标：FBX 里换算出来的 Unity 坐标 = 搭建坐标 (x, z, y)
    import bpy
    keep = {k: (d['unity'], d.get('pivot')) for k, d in meshes.items()}
    bpy.ops.wm.open_mainfile(filepath=str(B.WORK / f'{rid}.blend'))
    err, perr = 0.0, 0.0
    for k, (u, pv) in keep.items():
        o = bpy.data.objects[f'{rid}/{k}']
        co = np.zeros(len(o.data.vertices) * 3, np.float32)
        o.data.vertices.foreach_get('co', co)
        w = co.reshape(-1, 3) + np.array(o.location)
        assert len(w) == len(u), k
        err = max(err, float(np.abs(w[:, [0, 2, 1]] - u).max()))
        perr = max(perr, float(np.abs(np.array(o.location)[[0, 2, 1]] - np.array(pv)).max()))
        iw = imp[k]['world']
        err = max(err, float(np.abs(iw * [-1, -1, 1] - w).max()))
    allv = np.concatenate([d['unity'] for d in meshes.values()])
    inn = meshes['V_0_0']['unity']
    L.add('coordinates', err < 2e-4 and perr < 2e-4, max_error_m=round(err, 6), pivot_error_m=round(perr, 6), bounds=[[round(float(v), 2) for v in q] for q in (allv.min(0), allv.max(0))])
    far = {k: round(float(np.linalg.norm(np.maximum(0, np.maximum(d['unity'].min(0) - d['pivot'], np.array(d['pivot']) - d['unity'].max(0))))), 3) for k, d in meshes.items() if k.startswith('A_')}
    L.add('pivots', all(v < .15 for v in far.values()), pivot_to_bounds_m=far)

    # 面数、材质、UV、顶点色
    tris = {k: len(d['tri']) for k, d in meshes.items()}
    L.add('triangles', sum(tris.values()) <= MAX_TRI and all(imp[k]['quads'] == 0 for k in meshes), total=sum(tris.values()), limit=MAX_TRI, per_object=tris)
    ct = sum(len(d['tri']) for d in cm.values())
    L.add('collider_triangles', ct <= MAX_COL, total=ct, limit=MAX_COL, boxes=ct // 12)
    used = sorted({m for k in meshes for m in imp[k]['mats']})
    L.add('materials', all(m in mats for m in used) and max(len(imp[k]['mats']) for k in meshes) <= MAX_SLOT, slots={k: len(imp[k]['mats']) for k in meshes}, missing=[m for m in used if m not in mats], used=used)
    uvok, colok, rng = True, True, {}
    for k in meshes:
        d = imp[k]
        uvok &= len(d['uvs']) >= 1 and np.isfinite(d['uv']).all()
        colok &= len(d['cols']) == 1 and d['cols'][0][0] == 'Col' and d['cols'][0][1] == 'BYTE_COLOR' and d['cols'][0][2] == 'CORNER'
        c = d['col']
        rng[k] = [round(float(c[:, 0].min()), 2), round(float(c[:, 0].max()), 2), round(float(c[:, 1].max()), 2), round(float(c[:, 3].min()), 2)]
        colok &= c[:, 0].min() > .5 and c[:, 3].min() > .99
    sway = collections.Counter()
    for k in meshes:
        d = imp[k]
        g = d['col'].reshape(-1, 3, 4)[:, :, 1].max(1) > .02
        for i in np.unique(d['mi'][g]):
            sway[d['mats'][i]] += int((g & (d['mi'] == i)).sum())
    L.add('uv', uvok)
    L.add('vertex_color', colok, R_min_R_max_Gmax_Amin=rng, sway_faces=dict(sway))

    # 碰撞：封闭
    bx = boxes_of(cm)
    sp = lay['spawns'][0]['pos']
    ok, vol = sealed(bx, (sp[0], 1.0, sp[2]))
    L.add('sealed', ok, inner_volume_m3=round(vol, 1))
    floors = [b for b in bx if b[2] < -.1 and abs(b[3]) < .02]
    L.add('floor_level', bool(floors), top_y=[round(b[3], 3) for b in floors])

    # 布局字段
    miss = [k for k in ('key', 'version', 'spawns', 'doors', 'spots', 'stands', 'walk', 'props', 'lamps', 'sounds', 'movers', 'areas') if k not in lay]
    ids = [q['id'] for k in ('spawns', 'doors', 'spots') for q in lay[k]]
    bad = [q['id'] for q in lay['spots'] if q['kind'] not in KINDS] + [q for q in lay['stands'] if q['pose'] not in POSES or q['who'] not in WHO]
    L.add('layout_schema', not miss and not bad and lay['key'] == rid and len(set(ids)) == len(ids) and lay['doors'][0]['id'] == rid, missing=miss, bad=bad, count={k: len(lay[k]) for k in ('spawns', 'doors', 'spots', 'stands', 'lamps', 'sounds', 'movers', 'areas')})
    kinds = collections.Counter(q['kind'] for q in lay['spots'])
    L.add('shopkeeper', kinds['shop'] >= 1 and any(q['who'] == 'staff' for q in lay['stands']), shop_spots=[q['id'] for q in lay['spots'] if q['kind'] == 'shop'], staff=sum(q['who'] == 'staff' for q in lay['stands']), kinds=dict(kinds))
    L.add('movers', all(q['object'] in meshes and q['kind'] in ('slide', 'turn') and q['on'] in ('near', 'switch', 'loop') and abs(math.hypot(*q['axis']) - 1) < 1e-6 for q in lay['movers']) and {q['object'] for q in lay['movers']} == {k for k in meshes if k.startswith('A_')},
          objects=[q['object'] for q in lay['movers']])
    lo, hi = inn.min(0), inn.max(0)
    wall = info.get('walls')
    L.add('lamps_inside', all(lo[i] < q['pos'][i] < hi[i] for q in lay['lamps'] for i in range(3)), count=len(lay['lamps']))

    # 每个点：在地面上、不在碰撞体里
    nav = Nav(bx)
    inside = []

    def buried(p, h0, h1, r=0.0):
        for nm, poly, a, b in bx:
            if nm.startswith('C_Door'):
                continue
            if b > p[1] + h0 and a < p[1] + h1 and dist_poly(np.array([p[0], p[2]]), poly) < r - 1e-3:
                return nm
        return None

    def ground(p):
        """脚下最近的碰撞面高度。"""
        t = [b for _, poly, a, b in bx if b <= p[1] + .05 and dist_poly(np.array([p[0], p[2]]), poly) <= 0]
        return max(t) if t else None
    pts = [('spawn ' + q['id'], q['pos'], .4) for q in lay['spawns']] + [('door ' + q['id'], q['pos'], .4) for q in lay['doors']]
    pts += [('spot ' + q['id'], q['pos'], .25) for q in lay['spots'] if q['kind'] != 'sit']
    pts += [(f'stand {i} {q["who"]}', q['pos'], .20) for i, q in enumerate(lay['stands']) if q['pose'] != 'sit']
    pts += [(f'node {i}', q, .25) for i, q in enumerate(lay['walk']['nodes'])]
    for nm, p, r in pts:
        g = ground(p)
        if g is None or abs(g - p[1]) > .03:
            inside.append([nm, '脚下不是地面', p, g])
        elif buried(p, .06, 1.6, r):
            inside.append([nm, '离障碍不到 %.2f 米' % r, p])
    for q in lay['spots']:
        if q['kind'] == 'sit':
            p = q['pos']
            g = ground([p[0], p[1] + .02, p[2]])
            if g is None or not -.005 <= p[1] - g <= .09:
                inside.append(['sit ' + q['id'], '坐面下没有支撑或陷进碰撞体', p, g])
            if buried(p, .05, .9):
                inside.append(['sit ' + q['id'], '身子卡在碰撞体里', p])
    L.add('points_clear', not inside, checked=len(pts) + kinds['sit'], problems=inside)

    # 可达性：0.4 米半径从出生点走
    seen = nav.flood(sp[0], sp[2], .40)
    seat = nav.flood(sp[0], sp[2], .25)
    un = []
    for q in lay['doors']:
        d = nav.near(seen, q['pos'][0], q['pos'][2])
        if d > .10:
            un.append(['door ' + q['id'], round(d, 2)])
    for q in lay['spots']:
        d = nav.near(seen, q['pos'][0], q['pos'][2])
        if d > (.95 if q['kind'] == 'sit' else .15):
            un.append([q['kind'] + ' ' + q['id'], round(d, 2)])
    for i, q in enumerate(lay['stands']):
        if q['who'] != 'staff':
            d = nav.near(seat, q['pos'][0], q['pos'][2])
            if d > .15:
                un.append([f'stand {i}', round(d, 2)])
    for i, q in enumerate(lay['walk']['nodes']):
        d = nav.near(seen, q[0], q[2])
        if d > .10:
            un.append([f'node {i}', round(d, 2)])
    L.add('reachable', not un, radius=.40, area_m2=round(float(seen.sum()) * CELL ** 2, 1), unreachable=un)

    # 路网：连通，每条边的净宽和写的一致
    nd, ed = lay['walk']['nodes'], lay['walk']['edges']
    adj = collections.defaultdict(set)
    for a, b, w in ed:
        adj[a].add(b)
        adj[b].add(a)
    vis, todo = {0}, [0]
    while todo:
        for q in adj[todo.pop()] - vis:
            vis.add(q)
            todo.append(q)
    narrow = []
    for a, b, w in ed:
        p, q = np.array([nd[a][0], nd[a][2]]), np.array([nd[b][0], nd[b][2]])
        n = max(2, int(np.hypot(*(q - p)) / .05))
        c = min(nav.clr(*(p + (q - p) * t / n)) for t in range(n + 1))
        if c * 2 < w - .02:
            narrow.append([a, b, w, round(c * 2, 2)])
    d0 = min(math.dist((q[0], q[2]), (lay['doors'][0]['pos'][0], lay['doors'][0]['pos'][2])) for q in nd)
    L.add('walk_graph', len(vis) == len(nd) and d0 < .3 and not narrow, nodes=len(nd), edges=len(ed), connected=len(vis) == len(nd), door_gap_m=round(d0, 2), too_narrow=narrow)

    # 相机：人眼以上（1.9 米）的空档有多宽，背后 3.5 米被挡多少
    hi_ = Nav(bx, 1.75, 2.15)
    cl = np.where(hi_.flood(sp[0], sp[2], .15), hi_.clear, 0)
    i, j = np.unravel_index(np.argmax(cl), cl.shape)
    row = hi_.clear[:, j] > .05
    colm = hi_.clear[i, :] > .05

    def run(m, k):
        a = b = k
        while a > 0 and m[a - 1]:
            a -= 1
        while b < len(m) - 1 and m[b + 1]:
            b += 1
        return (b - a) * CELL
    mid = np.array([(lo[0] + hi[0]) / 2, lay['spawns'][0]['pos'][2] + 1.5])
    ceil = min(b[2] for b in bx if b[2] > 2 and dist_poly(mid, b[1]) <= 0)
    wx, wz = run(row, i), run(colm, j)
    L.add('camera_space', max(wx, wz) >= 6 and ceil >= 3, clear_circle_m=round(float(cl.max()) * 2, 2), clear_width_x_m=round(wx, 2), clear_depth_z_m=round(wz, 2), ceiling_m=round(ceil, 2))

    q = mesh_quality(rid, meshes, imp, info, info['cams'], lay)
    L.add('degenerate_faces', q['degenerate']['count'] == 0, **q['degenerate'])
    L.add('coplanar_overlap', q['coplanar']['area_cm2'] < 1.0, **q['coplanar'])
    L.add('floating_parts', q['floating']['count'] == 0, **q['floating'])
    L.add('backfaces_seen', q['backface']['hits'] <= q['backface']['rays'] * 2e-4, allowed='不超过万分之二的视线（门扇和灯罩端头的细缝）', **q['backface'])
    L.add('texture_stretch', q['stretch']['area_m2'] < .25, **q['stretch'])

    # 任务里点名要的东西
    want = {
        'boutique': lambda: dict(rails=[k for k in info['by'] if '衣' in k], mannequins='人台' in ''.join(info['by']), fitting=any('fitting' in s['id'] for s in lay['spots']), mirror=any('mirror' in s['id'] for s in lay['spots'])),
        'cafe': lambda: dict(date_pairs=pairs(lay), **story_cafe(info, meshes)),
        'arcade': lambda: dict(machines=sorted({s['id'].split('_')[1] for s in lay['spots'] if s['kind'] == 'look'})),
        'ramen': lambda: dict(stools=sum(s['id'].startswith('ramen_seat') for s in lay['spots']), **story_ramen(info, meshes)),
        'bakery': lambda: dict(breads=len(info.get('breads') or [])),
    }[rid]()
    ok = {'boutique': lambda d: d['mannequins'] and d['fitting'] and d['mirror'], 'cafe': lambda d: len(d['date_pairs']) >= 3 and d['clocks'] == d['kinds'] == 30 and d['closest_m'] > .25 and d['half_cup'] and d['desk_clock_intruders'] == 0 and d['desk_top_err_mm'] < 1, 'arcade': lambda d: len(d['machines']) >= 6, 'ramen': lambda d: d['stools'] == 8 and not d['rice'] and d['title'] and d['board_err_mm'] < 1 and d['board_intruders'] == 0, 'bakery': lambda d: d['breads'] >= 15}[rid](want)
    L.add('brief', ok, **want)
    return dict(room=rid, name=info['name'], ok=all(c['ok'] for c in L.checks.values()), checks=L.checks)


def intruders(nodes, lo, hi):
    """有多少个三角面伸进了这个长方体（Unity 坐标）。逐面用盒子的六个平面裁，裁完还有剩的就算；贴着边不算。"""
    n = 0
    lo, hi = np.array(lo) + .0005, np.array(hi) - .0005
    for d in nodes.values():
        P = d['unity'][d['tri']]
        near = np.all((P.min(1) < hi) & (P.max(1) > lo), 1)
        for t in P[near]:
            poly = [tuple(map(float, p)) for p in t]
            for k in range(3):
                for s, q in ((1, lo[k]), (-1, -hi[k])):
                    out = []
                    for a, b in zip(poly, poly[1:] + poly[:1]):
                        da, db = s * a[k] - q, s * b[k] - q
                        if da > 0:
                            out.append(a)
                        if (da > 0) != (db > 0):
                            out.append(tuple(a[i] + (b[i] - a[i]) * da / (da - db) for i in range(3)))
                    poly = out
                    if not poly:
                        break
                if not poly:
                    break
            n += bool(poly)
    return n


def firsthit(nodes, o, d, far=5):
    """从 o 朝 d 看出去，第一眼碰到的面有多远（米）；没碰到是 None。"""
    o, d = np.array(o, float), np.array(d, float)
    best = far
    for q in nodes.values():
        P = q['unity'][q['tri']].astype(float)
        a, e1, e2 = P[:, 0], P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]
        h = np.cross(d, e2)
        det = (e1 * h).sum(1)
        ok = np.abs(det) > 1e-12
        det = np.where(ok, det, 1)
        s = o - a
        u = (s * h).sum(1) / det
        c = np.cross(s, e1)
        v = (c * d).sum(1) / det
        t = (e2 * c).sum(1) / det
        t = t[ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-6)]
        if len(t):
            best = min(best, float(t.min()))
    return None if best == far else round(best, 4)


def story_cafe(info, meshes):
    """三十只钟；黑板上写了「半杯」；收银机旁边那块台面是空的，底下实实在在是台面。"""
    q = info['slots']['desk_clock']
    (x, y, z), (w, h, d) = q['pos'], q['size']
    lo, hi = np.array([x - w / 2, y + .001, z - d / 2]), np.array([x + w / 2, y + h, z + d / 2])
    drop = [firsthit(meshes, (x + i * w * .48, y + .05, z + j * d * .48), (0, -1, 0)) for i in (-1, 0, 1) for j in (-1, 0, 1)]
    C = info['clocks']
    near = min(math.hypot(a[1] - b[1], a[2] - b[2]) for i, a in enumerate(C) for b in C[:i] if a[0] == b[0])
    return dict(clocks=len(C), kinds=len({c[3] for c in C}), closest_m=round(near, 2), half_cup='半杯' in info['texts'], desk_clock_intruders=intruders(meshes, lo, hi), desk_top_err_mm=max(abs((v or 9) - .05) for v in drop) * 1000)


def story_ramen(info, meshes):
    """整间店没有一个「饭」字；小黑板的板面就在 README 写的那个位置，正前方没有东西挡着。"""
    q = info['slots']['new_dish_board']
    (x, y, z), (w, h) = q['pos'], q['size']
    look = [firsthit(meshes, (x - .5, y + j * h * .47, z + i * w * .47), (1, 0, 0)) for i in (-1, 0, 1) for j in (-1, 0, 1)]
    lo, hi = np.array([x - .30, y - h / 2, z - w / 2]), np.array([x - .001, y + h / 2, z + w / 2])
    return dict(rice=[t for t in info['texts'] if '饭' in t], title='今晚的新菜：' in info['texts'], board_err_mm=round(max(abs((v or 9) - .5) for v in look) * 1000, 2), board_intruders=intruders(meshes, lo, hi))


def pairs(lay):
    """两人对坐的位子：两张椅子面对面、相距不到两米。"""
    S = {q['id']: q for q in lay['spots'] if q['kind'] == 'sit'}
    out = []
    for i, a in S.items():
        if i.endswith('_a') and i[:-2] + '_b' in S:
            b = S[i[:-2] + '_b']
            dx, dz = b['pos'][0] - a['pos'][0], b['pos'][2] - a['pos'][2]
            L = math.hypot(dx, dz)
            fa = (math.sin(math.radians(a['yaw'])) * dx + math.cos(math.radians(a['yaw'])) * dz) / L
            fb = -(math.sin(math.radians(b['yaw'])) * dx + math.cos(math.radians(b['yaw'])) * dz) / L
            if L < 2.05 and fa > .9 and fb > .9:
                out.append([i[:-2], round(L, 2)])
    return out


# ------------------------------------------------------------------ 汇总

def merge(rooms=B.ROOMS, extra=None):
    from PIL import Image
    L = Log()
    mats = json.loads((OUT / 'materials.json').read_text(encoding='utf-8'))
    hexc = re.compile(r'#[0-9A-Fa-f]{6}$')
    bad = [k for k, m in mats.items() if not k.startswith('M_') or m['kind'] not in MKIND or not hexc.match(m['color']) or not hexc.match(m['shade']) or not 0 <= m['night'] <= 3 or (m['tex'] and not (OUT / 'tex' / m['tex']).exists()) or (m['kind'] == 'glass' and 'alpha' not in m)]
    L.add('materials_json', not bad, count=len(mats), bad=bad)
    tex, big, tot = {}, [], 0
    for p in sorted((OUT / 'tex').glob('*')):
        w, h = Image.open(p).size
        tex[p.name] = [w, h, p.stat().st_size]
        tot += p.stat().st_size
        if any(v & (v - 1) or v > 2048 for v in (w, h)):
            big.append(p.name)
    unused = sorted(set(tex) - {m['tex'] for m in mats.values()})
    L.add('textures', not big and tot <= 12 * 1024 * 1024 and not unused, total_mb=round(tot / 1048576, 2), limit_mb=12, bad_size=big, unused=unused, files=tex)
    want = {f'{r}{s}' for r in rooms for s in ('.fbx', '_col.fbx', '.json')} | {'materials.json', 'tex'}
    have = {p.name for p in OUT.iterdir()}
    L.add('files', want == have, missing=sorted(want - have), extra=sorted(have - want))
    bl = BASE / 'shop_rooms_b.blend'
    if bl.exists():
        L.add('blend', bl.stat().st_size <= 20 * 1024 * 1024, mb=round(bl.stat().st_size / 1048576, 2))
    pv = sorted(p.name for p in (BASE / 'preview').glob('*.jpg')) if (BASE / 'preview').exists() else []
    if pv:
        c = collections.Counter('night' if '_night' in n else 'clay' if '_clay' in n else 'top' if '_top' in n else 'day' for n in pv)
        L.add('preview', c['day'] >= 8 and c['night'] >= 2 and c['top'] >= 1 and c['clay'] >= 1, count=dict(c), files=pv)
    if extra:
        L.add('rebuild_identical', extra['ok'], **{k: v for k, v in extra.items() if k != 'ok'})
    R = [json.loads((B.WORK / f'{r}.verify.json').read_text(encoding='utf-8')) for r in rooms]
    ids = collections.Counter(q['id'] for r in rooms for q in json.loads((OUT / f'{r}.json').read_text(encoding='utf-8'))['spots'])
    L.add('spot_ids_unique', max(ids.values()) == 1, count=len(ids))
    return dict(key='shop_rooms_b', ok=all(c['ok'] for c in L.checks.values()) and all(r['ok'] for r in R), shared=L.checks, rooms={r['room']: dict(name=r['name'], ok=r['ok'], checks=r['checks']) for r in R})


def show(r):
    bad = {k: v for k, v in r['checks'].items() if not v['ok']}
    print(f"{r['room']}: {'全部通过' if not bad else f'{len(bad)} 项不过'}（共 {len(r['checks'])} 项）")
    for k, v in bad.items():
        print('  ✗', k, json.dumps({a: b for a, b in v.items() if a != 'ok'}, ensure_ascii=False)[:1500])


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--room')
    ap.add_argument('--merge', action='store_true')
    a = ap.parse_args()
    if a.room:
        r = check_room(a.room)
        (B.WORK / f'{a.room}.verify.json').write_text(json.dumps(r, ensure_ascii=False, default=float), encoding='utf-8')
        show(r)
    if a.merge:
        r = merge()
        print('汇总', '通过' if r['ok'] else '有不过的')
        for k, v in r['shared'].items():
            if not v['ok']:
                print('  ✗', k, json.dumps(v, ensure_ascii=False)[:600])
