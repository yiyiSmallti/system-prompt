"""验收：重新导入每个 FBX，查坐标、面数、材质、UV、顶点色、共面、悬空；查 layout 的点和可达性；从零重跑比对。写 report.json。

  $PY kit/check.py              全部房间 + 重跑比对，约 1 分钟
  $PY kit/check.py --room X     只查一间，结果打印成 JSON（内部用）
"""
import argparse
import hashlib
import json
import math
import os
import subprocess
import sys
import tempfile
from collections import OrderedDict, deque
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import numpy as np  # noqa: E402

ROOMS = ('conbini', 'bookshop', 'phone_shop', 'homeware', 'accessory')
SIZE = {'conbini': (-7.2, 4.8, 9), 'bookshop': (-5.5, 5.5, 9), 'phone_shop': (-5, 5, 8), 'homeware': (-5.5, 5.5, 9), 'accessory': (-4.5, 4.5, 7)}
TRI, COL, SLOT, TEXMB = 60000, 8000, 12, 12.0
R = .4                                   # 可达性检查的人体半径
r3 = lambda v: [round(float(x), 3) for x in v]


# ================================================================ 读 FBX
def load(path):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path))
    out = OrderedDict()
    for ob in bpy.data.objects:
        d = dict(type=ob.type, parent=ob.parent.name if ob.parent else None, origin=np.array(ob.matrix_world.translation) * (-1, -1, 1))
        if ob.type == 'MESH':
            me = ob.data
            me.calc_loop_triangles()
            n = len(me.vertices)
            co = np.empty(n * 3, 'f4'); me.vertices.foreach_get('co', co)
            M = np.array(ob.matrix_world)
            co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
            d['co'] = co * (-1, -1, 1)              # 去掉导出时绕 Z 转的 180 度，回到制作坐标
            d['polys'] = len(me.polygons)
            m = len(me.loop_triangles)
            t = np.empty(m * 3, 'i4'); me.loop_triangles.foreach_get('vertices', t); d['tri'] = t.reshape(-1, 3)
            lt = np.empty(m * 3, 'i4'); me.loop_triangles.foreach_get('loops', lt); lt = lt.reshape(-1, 3)
            mi = np.empty(m, 'i4'); me.loop_triangles.foreach_get('material_index', mi); d['mi'] = mi
            d['mats'] = [s.name if s else None for s in me.materials]
            if me.uv_layers:
                uv = np.empty(len(me.loops) * 2, 'f4'); me.uv_layers[0].data.foreach_get('uv', uv); d['uv'] = uv.reshape(-1, 2)[lt]
            if me.color_attributes:
                c = me.color_attributes[0]
                q = np.empty(len(c.data) * 4, 'f4'); c.data.foreach_get('color_srgb', q)
                d['col'], d['colname'], d['coltype'] = q.reshape(-1, 4), c.name, (c.data_type, c.domain)
                d['colt'] = d['col'][lt] if c.domain == 'CORNER' else None
        out[ob.name] = d
    return out


# ================================================================ 网格检查
def coplanar(P, lab, full=False):
    """同朝向、同平面还互相盖住的三角面（会闪）。返回重叠面积和位置。"""
    e1, e2 = P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]
    n = np.cross(e1, e2); L = np.linalg.norm(n, axis=1); ok = L > 1e-8
    idx = np.flatnonzero(ok)
    n = n[ok] / L[ok, None]; Q = P[ok]
    d = (n * Q.mean(1)).sum(1)
    hits = {}
    for off, no in ((0., .5), (.5, .5), (0., .0), (.5, .0)):          # 法线和距离的格子各错开半格，免得正好压在格线上漏掉
        key = np.concatenate([np.floor(n * 150 + no), np.floor(d / .0008 + off)[:, None]], 1).astype('i4')
        _, inv = np.unique(key, axis=0, return_inverse=True)
        order = np.argsort(inv.ravel(), kind='stable'); g = inv.ravel()[order]
        cut = np.flatnonzero(np.diff(g)) + 1
        for grp in np.split(order, cut):
            if len(grp) < 2: continue
            ax = int(np.argmax(np.abs(n[grp[0]]))); uv = [i for i in range(3) if i != ax]
            T = Q[grp][:, :, uv]
            c = T.mean(1, keepdims=True)
            T = c + (T - c) * .985
            lo, hi = T.min(1), T.max(1)
            o = np.argsort(lo[:, 0]); T, lo, hi, gr = T[o], lo[o], hi[o], grp[o]
            for i in range(len(gr) - 1):
                j1 = np.searchsorted(lo[:, 0], hi[i, 0], 'left')
                if j1 <= i + 1: continue
                js = np.arange(i + 1, j1)
                js = js[(lo[js, 1] < hi[i, 1]) & (hi[js, 1] > lo[i, 1])]
                for j in js:
                    q = _clip(T[i], T[j])
                    a = 0. if q is None else abs(_area(q))
                    if a > 4e-6:
                        k = tuple(sorted((int(idx[gr[i]]), int(idx[gr[j]]))))
                        if k in hits: continue
                        c, z = q.mean(0), []                     # 格子只是初筛，再量一次重叠处两个面真正隔多远
                        for t in (gr[i], gr[j]): z.append((n[t] @ Q[t][0] - n[t][uv] @ c) / n[t][ax])
                        if abs(z[0] - z[1]) * abs(n[gr[i]][ax]) < .0008: hits[k] = a
    items = sorted(hits.items(), key=lambda kv: -kv[1])
    if full: return items
    return dict(pairs=len(items), area_cm2=round(sum(hits.values()) * 1e4, 2), worst=[dict(at=r3(P[a].mean(0)), mats=[lab[a], lab[b]], cm2=round(s * 1e4, 2)) for (a, b), s in items[:12]])


def _area(p):
    x, y = p[:, 0], p[:, 1]
    return .5 * float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def _clip(A, B):
    if _area(A) < 0: A = A[::-1]
    if _area(B) < 0: B = B[::-1]
    out = [tuple(p) for p in A]
    for i in range(3):
        a, b = B[i], B[(i + 1) % 3]
        nx, ny = -(b[1] - a[1]), b[0] - a[0]
        s = [nx * (p[0] - a[0]) + ny * (p[1] - a[1]) for p in out]
        new = []
        for k in range(len(out)):
            p, q, sp, sq = out[k], out[(k + 1) % len(out)], s[k], s[(k + 1) % len(out)]
            if sp >= 0: new.append(p)
            if sp * sq < 0: t = sp / (sp - sq); new.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
        out = new
        if len(out) < 3: return None
    return np.array(out)


def floating(P, skip, vox=.022, want=None):
    """按体素找悬空件：连通块之间隔着超过两格体素、又连不到房壳的，报出来。"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    P = P[~skip]
    if want is not None: want = [w for w, s in zip(want, skip) if not s]
    V, inv = np.unique(np.round(P.reshape(-1, 3), 4), axis=0, return_inverse=True)
    T = inv.reshape(-1, 3)
    n = len(V)
    g = coo_matrix((np.ones(len(T) * 2), (np.r_[T[:, 0], T[:, 0]], np.r_[T[:, 1], T[:, 2]])), (n, n))
    k, lab = connected_components(g, directed=False)
    tl = lab[T[:, 0]]
    A = V[T]
    L = np.linalg.norm(A - np.roll(A, 1, 1), axis=2).max(1)
    lo = np.floor(V.min(0) / vox).astype('i8') - 2; dim = np.floor(V.max(0) / vox).astype('i8') - lo + 3
    G = np.array([1, 2, 3, 4, 6, 8, 11, 15, 20, 28, 40, 56, 80, 112, 160, 224, 320, 450])
    m = G[np.minimum(np.searchsorted(G, np.ceil(L / (vox * .75))), len(G) - 1)]
    codes = []
    for q in np.unique(m):                          # 在每个三角面上撒点，换成体素编号；编号里带上连通块号
        s = np.flatnonzero(m == q)
        i, j = np.meshgrid(np.arange(q + 1), np.arange(q + 1), indexing='ij'); w = i + j <= q
        u, v = (i[w] / q)[None, :, None], (j[w] / q)[None, :, None]
        for part in np.array_split(s, max(1, len(s) * u.size // 300000)):
            X = A[part, None, 0] * (1 - u - v) + A[part, None, 1] * u + A[part, None, 2] * v
            c = np.floor(X / vox).astype('i8') - lo
            z = ((c[..., 0] * dim[1] + c[..., 1]) * dim[2] + c[..., 2]) * k + tl[part][:, None]
            codes.append(np.unique(z))
    z = np.unique(np.concatenate(codes))
    kk, ii = z // k, z % k
    E = [np.c_[ii[:-1], ii[1:]][kk[:-1] == kk[1:]]]
    for dx in ((1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 1, 0), (1, 0, 1), (0, 1, 1), (1, -1, 0), (1, 0, -1), (0, 1, -1)):
        q = kk + (dx[0] * dim[1] + dx[1]) * dim[2] + dx[2]; p = np.searchsorted(kk, q); p[p == len(kk)] = 0
        h = kk[p] == q
        E.append(np.c_[ii[h], ii[p[h]]])
    E = np.concatenate(E)
    _, grp = connected_components(coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), (k, k)), directed=False)
    size = np.bincount(grp[tl], minlength=grp.max() + 1)
    main = int(np.argmax(size))
    res = []
    for q in np.flatnonzero(size):
        if q == main: continue
        X = A[grp[tl] == q].reshape(-1, 3)
        res.append(dict(at=r3((X.min(0) + X.max(0)) / 2), size=r3(X.max(0) - X.min(0)), tris=int(size[q])))
        if want is not None: res[-1]['src'] = sorted({want[i] for i in np.flatnonzero(grp[tl] == q)})[:4]
    return sorted(res, key=lambda d: -d['tris'])


def inverted(P, lab, want=None):
    """面朝里的小件（在引擎里会被剔掉）。封闭的件看有向体积；敞口的件看正面是不是紧贴着别的东西、背面反而空着。"""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    _, v = np.unique(np.round(P.reshape(-1, 3) * 4000).astype('i8'), axis=0, return_inverse=True)
    t = v.ravel().reshape(-1, 3); n = int(t.max()) + 1
    k = connected_components(coo_matrix((np.ones(len(t) * 2), (np.r_[t[:, 0], t[:, 1]], np.r_[t[:, 1], t[:, 2]])), shape=(n, n)), directed=False)[1][t[:, 0]]
    N = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]) / 2; A = np.linalg.norm(N, axis=1); c = P.mean(1); m = int(k.max()) + 1
    cnt = np.bincount(k, None, m); lo, hi = np.full((m, 3), 9e9), np.full((m, 3), -9e9)
    for i in range(3):
        for q in range(3):
            np.minimum.at(lo[:, i], k, P[:, q, i]); np.maximum.at(hi[:, i], k, P[:, q, i])
    mid = (lo + hi) / 2; vol = np.bincount(k, (N * (c - mid[k])).sum(1), m) / 3
    e = np.sort(np.r_[t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]], 1); _, inv, num = np.unique(e, axis=0, return_inverse=True, return_counts=True)
    closed = np.ones(m, bool); closed[np.r_[k, k, k][num[inv.ravel()] % 2 == 1]] = False
    size = np.linalg.norm(hi - lo, axis=1)
    bv = BVHTree.FromPolygons(P.reshape(-1, 3).tolist(), [(i * 3, i * 3 + 1, i * 3 + 2) for i in range(len(P))])
    order = np.argsort(k, kind='stable'); start = np.searchsorted(k[order], np.arange(m + 1))
    out = []
    for i in range(m):
        if cnt[i] < 4 or size[i] > 1.6: continue
        f = order[start[i]:start[i + 1]]
        if closed[i]: bad = vol[i] < -.003 * A[f].sum() * size[i]
        elif vol[i] > .12 * np.prod(np.maximum(hi[i] - lo[i], 1e-4)): continue      # 敞口但明显朝外：背面靠墙的柜身之类
        else:
            f = f[np.argsort(-A[f])[:7]]; F, B = [], []
            for j in f:
                d = Vector(N[j] / max(A[j], 1e-12)); o = Vector(c[j])
                q = bv.ray_cast(o - d * .0015, -d, 3.)
                F.append(bv.ray_cast(o + d * .0015, d, 3.)[3] or 3.); B.append(0. if q[2] is not None and k[q[2]] == i else q[3] or 3.)
            bad = np.median(F) < .07 and np.median(B) > .6
        if bad: out.append(dict(at=r3(mid[i]), size=round(float(size[i]), 3), mat=lab[f[0]], tris=int(cnt[i]), **({'src': sorted({want[j] for j in f})[:3]} if want is not None else {})))
    return out


def see_back(P, lab, Q, n=120000):
    """站在能走到的地方朝四面八方看：第一眼撞到的是反面，引擎里那儿就是个洞。返回条数和最集中的几处；玻璃当作透明。"""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    ok = np.array([q != 'glass' for q in lab]); P, lab = P[ok], [q for q, k in zip(lab, ok) if k]
    bv = BVHTree.FromPolygons(P.reshape(-1, 3).tolist(), np.arange(len(P) * 3).reshape(-1, 3).tolist())
    N = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    rng = np.random.default_rng(5)
    C = Q[rng.integers(len(Q), size=600)] + np.stack([np.zeros(600), np.zeros(600), rng.choice((1.1, 1.6, 2.1), 600)], 1)
    C = [c for c in map(Vector, C.tolist()) if bv.find_nearest(c, .12)[3] is None]
    D = rng.normal(size=(n, 3)); D /= np.linalg.norm(D, axis=1)[:, None]
    hit, at = 0, {}
    for i, d in enumerate(D):
        q, _, f, r = bv.ray_cast(C[i % len(C)], Vector(d), 40)
        if f is None or N[f] @ d <= 0: continue
        hit += 1; k = tuple(int(math.floor(v / .3)) for v in q); g = at.setdefault(k, [0, r3(q), lab[f], round(r, 2)]); g[0] += 1
        if r < g[3]: g[1:] = [r3(q), lab[f], round(r, 2)]
    return dict(rays=n, hit=hit, worst=[dict(n=g[0], at=g[1], mat=g[2], dist=g[3]) for g in sorted(at.values(), key=lambda g: -g[0])[:6]])


def stretch(d, tex):
    """贴图拉伸：每个面 UV->世界 的两个主拉伸比。纯色块（UV 缩成一点）不算。"""
    P, uv = d['co'][d['tri']], d['uv']
    out = []
    for i, name in enumerate(d['mats']):
        t = tex.get(name)
        if not t or t[0] == 'shop_pal.png': continue
        s = np.flatnonzero(d['mi'] == i)
        a, b = P[s, 1] - P[s, 0], P[s, 2] - P[s, 0]
        wh = np.array(t[1])
        p, q = (uv[s, 1] - uv[s, 0]) * wh, (uv[s, 2] - uv[s, 0]) * wh
        det = p[:, 0] * q[:, 1] - p[:, 1] * q[:, 0]
        ar = np.linalg.norm(np.cross(a, b), axis=1) / 2
        ok = (np.abs(det) > 30) & (ar > .0025)
        a, b, p, q, det, s, ar = a[ok], b[ok], p[ok], q[ok], det[ok], s[ok], ar[ok]
        du = (a * q[:, 1:2] - b * p[:, 1:2]) / det[:, None]; dv = (b * p[:, 0:1] - a * q[:, 0:1]) / det[:, None]
        E, F, G = (du * du).sum(1), (du * dv).sum(1), (dv * dv).sum(1)
        w = np.sqrt(np.maximum(0, (E - G) ** 2 + 4 * F * F))
        k = np.sqrt((E + G + w) / np.maximum(1e-12, E + G - w))
        for j in np.flatnonzero(k > 2.2): out.append((float(k[j]), r3(P[s[j]].mean(0)), name.split('_')[-1], round(float(ar[j]), 4)))
    out.sort(reverse=True)
    return dict(over=len(out), worst=[dict(ratio=round(a, 2), at=b, mat=c, m2=s) for a, b, c, s in out[:8]])


# ================================================================ 碰撞体和可达性
class Solid:
    """碰撞网格：拆成凸块，做内部判断和最近距离。"""

    def __init__(self, objs):
        from mathutils.bvhtree import BVHTree
        V, F, n = [], [], 0
        for d in objs:
            V.append(d['co']); F.append(d['tri'] + n); n += len(d['co'])
        self.V, self.F = np.concatenate(V), np.concatenate(F)
        self.bvh = BVHTree.FromPolygons(self.V.tolist(), self.F.tolist(), all_triangles=True)
        par = list(range(n))

        def find(a):
            while par[a] != a: par[a] = par[par[a]]; a = par[a]
            return a
        for a, b, c in self.F.tolist(): par[find(a)] = find(b); par[find(b)] = find(c)
        lab = np.array([find(a) for a, _, _ in self.F.tolist()])
        self.parts, self.open = [], 0
        for q in np.unique(lab):
            T = self.V[self.F[lab == q]]
            m = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); L = np.linalg.norm(m, axis=1); m = m[L > 1e-9] / L[L > 1e-9, None]; T = T[L > 1e-9]
            off = (m * T[:, 0]).sum(1)
            X = T.reshape(-1, 3)
            convex = (X @ m.T - off).max() < 2e-3
            ed = self.F[lab == q]; es = np.sort(np.r_[ed[:, [0, 1]], ed[:, [1, 2]], ed[:, [2, 0]]], 1); _, cnt = np.unique(es, axis=0, return_counts=True)
            if not (cnt == 2).all(): self.open += 1
            self.parts.append((m, off, X.min(0), X.max(0), bool(convex and (cnt == 2).all())))

    def inside(self, p, eps=.004):
        for m, off, lo, hi, ok in self.parts:
            if ok and (p > lo).all() and (p < hi).all() and (m @ p - off).max() < -eps: return True
        return False

    def inside_many(self, P, eps=.004):
        out = np.zeros(len(P), bool)
        for m, off, lo, hi, ok in self.parts:
            if not ok: continue
            s = np.flatnonzero(~out & (P > lo).all(1) & (P < hi).all(1))
            if len(s): out[s[(P[s] @ m.T - off).max(1) < -eps]] = True
        return out

    def near(self, p, r):
        h = self.bvh.find_nearest(p, r)
        return h[3] if h[0] is not None else None

    def floors(self, x, y, top=12.):
        z, out = top, []
        for _ in range(24):
            loc, nor, i, dist = self.bvh.ray_cast((x, y, z), (0, 0, -1))
            if loc is None: break
            if nor.z > .5: out.append(loc.z)
            z = loc.z - .004
        return out

    def clear_many(self, P, r=R - .005):
        ok = np.ones(len(P), bool)
        for h in (.52, .9, 1.25, 1.6):                  # 最低的球抬到 0.52：35 度以内的坡面不算碰撞
            s = np.flatnonzero(ok); Q = P[s] + (0, 0, h)
            bad = self.inside_many(Q)
            f = self.bvh.find_nearest
            bad |= np.array([not b and f(q, r)[0] is not None for q, b in zip(Q.tolist(), bad)], bool)
            ok[s[bad]] = False
        return ok


def reach(S, start, box, step=.1):
    nx, ny = int(round((box[1] - box[0]) / step)) + 1, int(round((box[3] - box[2]) / step)) + 1
    C = [(i, j, z) for i in range(nx) for j in range(ny) for z in S.floors(box[0] + i * step, box[2] + j * step) if -.5 < z < 8]
    A = np.array(C)
    ok = S.clear_many(np.c_[box[0] + A[:, 0] * step, box[2] + A[:, 1] * step, A[:, 2]])
    N = {}
    for (i, j, z), k in zip(C, ok):
        if k: N.setdefault((i, j), []).append(z)
    s = min(((i, j, z) for (i, j), zs in N.items() for z in zs), key=lambda t: (box[0] + t[0] * step - start[0]) ** 2 + (box[2] + t[1] * step - start[1]) ** 2 + 4 * (t[2] - start[2]) ** 2)
    seen, dq = {s}, deque([s])
    while dq:
        i, j, z = dq.popleft()
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            for w in N.get((i + di, j + dj), ()):
                q = (i + di, j + dj, w)
                if q not in seen and abs(w - z) <= (.12 if di == 0 or dj == 0 else .16): seen.add(q); dq.append(q)
    P = np.array([(box[0] + i * step, box[2] + j * step, z) for i, j, z in seen])
    allp = np.array([(box[0] + i * step, box[2] + j * step, z) for (i, j), zs in N.items() for z in zs if z < 6])
    return P, allp


def check_room(key, out, work=None):
    E, W, rep = [], [], OrderedDict()
    err = lambda *m: E.append(' '.join(map(str, m)))
    warn = lambda *m: W.append(' '.join(map(str, m)))
    mats = json.loads((out / 'materials.json').read_text())
    lay = json.loads((out / f'{key}.json').read_text())
    x0, x1, D = SIZE[key]
    # ------------------------------------------------ 可见模型
    ob = load(out / f'{key}.fbx')
    ms = OrderedDict((k, d) for k, d in ob.items() if d['type'] == 'MESH')
    roots = [k for k, d in ob.items() if d['parent'] is None]
    if roots != [key] or ob[key]['type'] != 'EMPTY' or np.abs(ob[key]['origin']).max() > 1e-4: err('根节点不对', roots)
    for k, d in ob.items():
        if d['type'] == 'MESH' and d['parent'] != key: err(k, '没挂在根下面')
        if d['type'] not in ('MESH', 'EMPTY'): err('多余的对象', k)
    if 'Ceiling' not in ms: err('没有 Ceiling 对象')
    if any(not (k.startswith(('V_', 'A_')) or k == 'Ceiling') for k in ms): err('对象名不合规', list(ms))
    from PIL import Image
    tex, used = {}, set()
    for m, v in mats.items():
        if v.get('tex') and m.startswith(f'M_{key}_'): tex[m] = (v['tex'], Image.open(out / 'tex' / v['tex']).size)
    tot, obs = 0, OrderedDict()
    for k, d in ms.items():
        n = len(d['tri']); tot += n
        if d['polys'] != n: err(k, '没有三角化')
        if len(d['mats']) > SLOT: err(k, '材质槽', len(d['mats']))
        for m in d['mats']:
            used.add(m)
            if m not in mats: err(k, '材质不在 materials.json', m)
        if 'uv' not in d or not np.isfinite(d['uv']).all(): err(k, 'UV 缺失或非法')
        if d.get('colname') != 'Col' or d.get('coltype') != ('BYTE_COLOR', 'CORNER'): err(k, '顶点色不对', d.get('colname'), d.get('coltype'))
        c = d['col']
        if c[:, 3].min() < .999: err(k, '顶点色 A 不是 1')
        P = d['co'][d['tri']]
        ar = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2
        obs[k] = dict(tris=n, slots=len(d['mats']), origin=r3(d['origin']), min=r3(d['co'].min(0)), max=r3(d['co'].max(0)), ao=[round(float(c[:, 0].min()), 3), round(float(c[:, 0].mean()), 3)], sway_faces=int((d['colt'][:, :, 1].max(1) > .01).sum()), zero_area=int((ar < 1e-9).sum()))
        if obs[k]['zero_area']: err(k, '零面积面', obs[k]['zero_area'])
    if tot > TRI: err('面数超标', tot)
    rep['tris'], rep['objects'] = tot, obs
    dead = [m for m in mats if m.startswith(f'M_{key}_') and m not in used]
    if dead: warn('没用到的材质', dead)
    P = np.concatenate([d['co'][d['tri']] for d in ms.values()]); lab = [d['mats'][i].split(key + '_')[-1] for d in ms.values() for i in d['mi']]
    full = Path(work or '.') / f'{key}.full.npz'
    if work and full.exists():                                # 导出时去掉了谁也看不到的面，几何检查用剔除前的完整网格
        z = np.load(full); P, lab = z['P'], z['M'].tolist()
        rep['hidden_removed'] = json.loads((full.parent / f'{key}.stats.json').read_text())['hidden']
    import time; T0 = time.time(); tm = {}
    rep['coplanar'] = coplanar(P, lab); tm['coplanar'] = time.time() - T0; T0 = time.time()
    if rep['coplanar']['area_cm2'] > 20: err('共面重叠', rep['coplanar']['area_cm2'], 'cm²')
    rep['floating'] = floating(P, np.array([q in ('sky',) for q in lab]))
    tm['floating'] = time.time() - T0; T0 = time.time()
    if rep['floating']: warn('悬空件', len(rep['floating']))
    rep['inverted'] = inverted(P, lab); tm['inverted'] = time.time() - T0; T0 = time.time()
    if rep['inverted']: err('面朝里的小件', len(rep['inverted']), rep['inverted'][:3])
    st = [stretch(d, tex) for d in ms.values()]
    rep['stretch'] = dict(over=sum(s['over'] for s in st), worst=sorted((w for s in st for w in s['worst']), key=lambda w: -w['ratio'])[:8])
    tm['stretch'] = time.time() - T0; T0 = time.time()
    # ------------------------------------------------ 碰撞体
    co = load(out / f'{key}_col.fbx')
    cm = OrderedDict((k, d) for k, d in co.items() if d['type'] == 'MESH')
    rep['col_tris'] = sum(len(d['tri']) for d in cm.values())
    if rep['col_tris'] > COL: err('碰撞面数', rep['col_tris'])
    if [k for k, d in co.items() if d['parent'] is None] != [f'{key}_col']: err('碰撞体根节点不对')
    for k in cm:
        if k != 'C_static' and k[2:] not in ms: err('碰撞体没有同名活动件', k)
        if k != 'C_static' and np.abs(cm[k]['origin'] - ms[k[2:]]['origin']).max() > 2e-3: err(k, '原点和活动件不一致')
    S = Solid([d for k, d in cm.items() if 'door' not in k])
    Sd = Solid(list(cm.values()))
    rep['col_parts'], rep['col_open'] = len(S.parts), S.open + sum(not p[4] for p in S.parts)
    if rep['col_open']: warn('不封闭或不凸的碰撞块', rep['col_open'])
    # ------------------------------------------------ layout
    B = lambda p: np.array((p[0], p[2], p[1]), float)
    for f in ('spawns', 'doors', 'spots', 'stands', 'props', 'lamps', 'sounds', 'movers', 'areas'):
        if f not in lay: err('layout 缺字段', f)

    def ground(tag, p, tol=.05):
        z = [q for q in S.floors(p[0], p[1], p[2] + .7) if True]
        if not z or abs(z[0] - p[2]) > tol: err(tag, '不在地面上', r3(p), '地面', r3(z[:2])); return False
        return True

    def body(tag, p, r=.24):
        for h in (.35, .9, 1.4):
            q = p + (0, 0, h)
            if S.inside(q): err(tag, '在碰撞体里', r3(p)); return
            d = S.near(q, r)
            if d is not None: err(tag, f'离碰撞体只有 {d:.2f}', r3(p)); return
    for q in lay['spawns'] + lay['doors'] + [s for s in lay['spots'] if s['kind'] not in ('sit', 'cat')] + [s for s in lay['stands'] if s['pose'] != 'sit']:
        tag = q.get('id') or f"{q.get('who')}/{q.get('pose')}"
        p = B(q['pos'])
        if ground(tag, p): body(tag, p, .24 if 'who' in q else .3)
    for q in [s for s in lay['spots'] + lay['stands'] if s.get('kind') in ('sit', 'cat') or s.get('pose') == 'sit']:
        p = B(q['pos']); z = S.floors(p[0], p[1], p[2] + .3)
        if q.get('kind') != 'cat' and (not z or abs(z[0] - p[2]) > .12): err(q.get('id', 'sit'), '座面和碰撞体顶差太多', r3(p), r3(z[:1]))
        if S.inside(p + (0, 0, .3)): err(q.get('id', 'sit'), '坐下会陷进碰撞体', r3(p))
    N = [B(p) for p in lay['walk']['nodes']]
    for i, p in enumerate(N):
        if ground(f'路点{i}', p, .08): body(f'路点{i}', p, .3)
    adj = {i: set() for i in range(len(N))}
    for a, b, w in lay['walk']['edges']:
        adj[a].add(b); adj[b].add(a)
        m = max(2, int(np.linalg.norm(N[b] - N[a]) / .15))
        dmin = 9.
        for t in np.linspace(0, 1, m + 1):
            p = N[a] + (N[b] - N[a]) * t
            z = [q for q in S.floors(p[0], p[1], p[2] + .7)]
            if not z or abs(z[0] - p[2]) > .22: err(f'路段{a}-{b}', '离地', r3(p)); break
            for h in (.45, .95, 1.4):
                d = S.near((p[0], p[1], z[0] + h), 1.2)
                if d is not None and d < h * .80: dmin = min(dmin, d)
                if S.inside(np.array((p[0], p[1], z[0] + h))): dmin = 0
        if dmin < min(w / 2, .74) - .04: err(f'路段{a}-{b}', f'宽 {w} 实际只有 {dmin * 2:.2f}')
    seen, dq = {0}, deque([0])
    while dq:
        for j in adj[dq.popleft()]:
            if j not in seen: seen.add(j); dq.append(j)
    if len(seen) != len(N): err('路网不连通', len(seen), len(N))
    for d in lay['doors']:
        if min(np.linalg.norm(p - B(d['pos'])) for p in N) > .25: err('路网没接到门', d['id'])
    # ------------------------------------------------ 0.4 米半径可达性
    sp = B(lay['spawns'][0]['pos'])
    tm['layout'] = time.time() - T0; T0 = time.time()
    Q, allp = reach(S, sp, (x0 - .4, x1 + .4, -1.9, D + .4))
    tm['reach'] = time.time() - T0; T0 = time.time()
    rep['reach_m2'] = round(len(Q) * .01, 1)
    ex = r3(Q.min(0)) + r3(Q.max(0))
    rep['reach_box'] = ex
    if ex[0] < x0 or ex[3] > x1 or ex[4] > D or ex[1] < -1.5: err('走出了房间', ex)
    vis = np.concatenate([d['co'][d['tri']] for d in ms.values()]); vl = [d['mats'][i].split(key + '_')[-1] for d in ms.values() for i in d['mi']]
    sb = rep['see_back'] = see_back(vis, vl, Q); tm['see_back'] = time.time() - T0; T0 = time.time()
    if sb['hit'] > sb['rays'] * .001 or sb['worst'] and sb['worst'][0]['n'] > 12: err('看得到反面', sb['hit'], sb['worst'][:3])
    miss = []
    for q in lay['doors'] + lay['spots'] + [s for s in lay['stands'] if s['who'] != 'staff']:
        p = B(q['pos']); sit = q.get('kind') in ('sit', 'cat') or q.get('pose') == 'sit'
        dd = np.hypot(Q[:, 0] - p[0], Q[:, 1] - p[1])[np.abs(Q[:, 2] - p[2]) < (.75 if sit else .2)]
        if not len(dd) or dd.min() > (.95 if sit else .3): miss.append(q.get('id') or f"{q['who']}/{q['pose']}"); err('走不到', miss[-1], r3(p), f'最近 {dd.min() if len(dd) else -1:.2f}')
    rep['reach_targets'] = dict(total=len(lay['doors']) + len(lay['spots']) + sum(s['who'] != 'staff' for s in lay['stands']), missed=miss)
    # 封得住：从能走到的地方往 24 个方向看，都得撞上碰撞体
    leak = 0
    for p in Q[::37]:
        for a in range(24):
            v = (math.cos(a * math.pi / 12), math.sin(a * math.pi / 12), 0)
            for h in (.25, .9, 1.7):
                if S.bvh.ray_cast((p[0], p[1], p[2] + h), v, 40)[0] is None: leak += 1
    if leak: err('封不住，射线漏出去', leak)
    # 卡缝：人能挤进去（半径 0.3）但转不了身的死角
    H = [S.bvh.ray_cast((p[0], p[1], p[2] + 1.7), (0, 0, 1), 20)[3] for p in Q[::23]]
    rep['headroom'] = round(min((h + 1.7 for h in H if h is not None), default=99), 2)
    names = set(ms)
    for m in lay['movers']:
        if m['object'] not in names: err('movers 里的对象不存在', m['object'])
    kinds = {s['kind'] for s in lay['spots']}
    if 'shop' not in kinds: err('没有 kind=shop')
    if not any(s['who'] == 'staff' for s in lay['stands']): err('没有店员站位')
    shop = [s for s in lay['spots'] if s['kind'] == 'shop'][0]; sp2 = B(shop['pos'])
    st2 = min((B(s['pos']) for s in lay['stands'] if s['who'] == 'staff'), key=lambda p: np.linalg.norm(p - sp2)); v = st2 - sp2
    face = np.array((math.sin(math.radians(shop['yaw'])), math.cos(math.radians(shop['yaw'])), 0)); rep['shop_to_staff'] = round(float(np.linalg.norm(v)), 2)
    if v @ face < .75 * np.linalg.norm(v): err('shop 点没正对店员')
    if len(lay['lamps']) == 0 or len(lay['sounds']) == 0 or len(lay['areas']) == 0: err('灯、声音或区域是空的')
    rep['counts'] = {k: len(lay[k]) for k in ('spots', 'stands', 'lamps', 'movers', 'areas')} | {'walk': [len(N), len(lay['walk']['edges'])]}
    tm['rest'] = time.time() - T0
    if os.environ.get('CHECK_TIME'): print({k: round(v, 1) for k, v in tm.items()}, file=sys.stderr)
    rep['errors'], rep['warnings'] = E, W
    return rep


# ================================================================ 总查
def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def textures(out):
    from PIL import Image
    E, tot, rows = [], 0, OrderedDict()
    mats = json.loads((out / 'materials.json').read_text())
    use = {v['tex'] for v in mats.values() if v.get('tex')}
    for p in sorted((out / 'tex').glob('*')):
        w, h = Image.open(p).size; tot += p.stat().st_size; rows[p.name] = [w, h, p.stat().st_size]
        if w & (w - 1) or h & (h - 1) or max(w, h) > 2048: E.append(f'贴图尺寸 {p.name} {w}x{h}')
        if p.name not in use: E.append(f'没用到的贴图 {p.name}')
    for t in use:
        if t not in rows: E.append(f'缺贴图 {t}')
    if tot > TEXMB * 1e6: E.append(f'贴图合计 {tot / 1e6:.1f} MB')
    for m, v in mats.items():
        if v['kind'] not in ('opaque', 'ground', 'cutout', 'glass', 'window', 'sign', 'lamp', 'water') or not 0 <= v['night'] <= 3: E.append(f'材质字段 {m}')
        if v['kind'] == 'glass' and 'alpha' not in v: E.append(f'玻璃没有 alpha {m}')
    return dict(files=rows, total_mb=round(tot / 1e6, 2), materials=len(mats), errors=E)


def main():
    from kit.room import ART, OUT
    ap = argparse.ArgumentParser()
    ap.add_argument('--room', default='')
    ap.add_argument('--rooms', default=','.join(ROOMS))
    ap.add_argument('--work', default='')
    ap.add_argument('--no-rebuild', action='store_true')
    ap.add_argument('--dry', action='store_true', help='只打印，不写 report.json')
    a = ap.parse_args()
    if a.room:
        rep = check_room(a.room, OUT, a.work)
        print('@@' + json.dumps(rep, ensure_ascii=False)); return
    env = {**os.environ, 'PYTHONHASHSEED': '0'}
    tmp = tempfile.TemporaryDirectory(prefix='shop_check_')
    rb = Path(tmp.name) / 'out'

    def one(r):
        p = subprocess.run([sys.executable, __file__, '--room', r, *(['--work', a.work] if a.work else [])], cwd=HERE, env=env, capture_output=True, text=True)
        s = [x for x in p.stdout.splitlines() if x.startswith('@@')]
        return json.loads(s[0][2:]) if s else dict(errors=['检查脚本出错：' + p.stderr[-900:]], warnings=[])

    def rebuild():
        if a.no_rebuild: return None
        p = subprocess.run([sys.executable, 'build.py', '--quick', '--jobs', '2', '--work', str(Path(tmp.name) / 'w')], cwd=HERE, env={**env, 'SHOP_ROOMS_OUT': str(rb)}, capture_output=True, text=True)
        if p.returncode: return dict(same=False, errors=[p.stdout[-500:] + p.stderr[-500:]])
        A = {str(q.relative_to(OUT)): sha(q) for q in OUT.rglob('*') if q.is_file() and q.suffix != '.meta'}
        B = {str(q.relative_to(rb)): sha(q) for q in rb.rglob('*') if q.is_file()}
        diff = sorted(k for k in set(A) | set(B) if A.get(k) != B.get(k))
        return dict(same=not diff, files=len(A), diff=diff, errors=[f'重跑不一致 {k}' for k in diff])
    rooms = a.rooms.split(',')
    with ThreadPoolExecutor(3) as ex:
        fr = ex.submit(rebuild); res = list(ex.map(one, rooms)); rbk = fr.result()
    rep = OrderedDict(key='shop_rooms_a', ok=False, limits=dict(room_tris=TRI, col_tris=COL, slots=SLOT, texture_mb=TEXMB, body_radius=R))
    rep['textures'] = textures(OUT)
    if rbk is not None: rep['rebuild'] = rbk
    blend = ART / 'shop_rooms_a.blend'
    if blend.exists():
        rep['blend_mb'] = round(blend.stat().st_size / 1e6, 2)
        if rep['blend_mb'] > 20: rep['textures']['errors'].append('.blend 超过 20 MB')
    rep['rooms'] = OrderedDict(zip(rooms, res))
    ne = len(rep['textures']['errors']) + len((rbk or {}).get('errors', [])) + sum(len(r['errors']) for r in res)
    rep['ok'] = ne == 0
    if not a.dry: (ART / 'report.json').write_text(json.dumps(rep, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(f"贴图 {rep['textures']['total_mb']} MB", rep['textures']['errors'], '重跑一致' if rbk and rbk['same'] else rbk)
    for r, q in rep['rooms'].items():
        print(f"== {r}: {q.get('tris')} 面, 碰撞 {q.get('col_tris')}, 可达 {q.get('reach_m2')} m², 净高 {q.get('headroom')}, 共面 {(q.get('coplanar') or {}).get('pairs')} 对 {(q.get('coplanar') or {}).get('area_cm2')} cm², 悬空 {len(q.get('floating', []))}, 拉伸 {(q.get('stretch') or {}).get('over')}")
        for m in q['errors']: print('   ✗', m)
        for m in q['warnings']: print('   !', m)
    print('通过' if rep['ok'] else f'还有 {ne} 个问题')


if __name__ == '__main__':
    main()
