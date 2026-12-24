# -*- coding: utf-8 -*-
"""几何查错：看得见的反面、共面重叠、悬空件。verify.py 会调用；单独跑：python check.py tris.npz"""
import math
import multiprocessing as mp
import sys
from collections import defaultdict

import numpy as np
import bpy                                           # noqa: F401  先载入 bpy 才有 mathutils
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def _tree(P): return BVHTree.FromPolygons(P.reshape(-1, 3).tolist(), np.arange(len(P) * 3).reshape(-1, 3).tolist(), all_triangles=True)


def normals(P):
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def _back(a):
    P, eyes, rays, seed = a
    t, N = _tree(P), normals(P)
    rng = np.random.default_rng(seed)
    out = []
    for e in eyes:
        d = rng.normal(size=(rays, 3)); d[:, 2] *= .8
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        o = Vector(e)
        for v in d:
            q, _, i, _ = t.ray_cast(o, Vector(v))
            if i is None:
                if v[2] < -.01:                      # 往下看却什么都没打到：在地块范围里就是漏洞
                    x, y = e[:2] - v[:2] * e[2] / v[2]
                    if abs(x) < 72.9 and -84.9 < y < 72.9:
                        out.append((-1, x, y, 0., *e))
            elif N[i] @ v > .02:
                out.append((i, *q, *e))
    return out


def back_faces(P, eyes, rays=2500, procs=4):
    """从 eyes 往四面八方看，打到背面的三角形；三角形号是 -1 的是从地上的洞漏出去的视线。P 里不要放玻璃和叶片。"""
    with mp.get_context('fork').Pool(procs) as p:
        r = p.map(_back, [(P, e, rays, i) for i, e in enumerate(np.array_split(eyes, procs))])
    return [q for s in r for q in s]


def _down(a):
    P, pts = a
    t = _tree(P)
    return [(x, y) for x, y in pts if t.ray_cast(Vector((x, y, 80)), Vector((0, 0, -1)))[0] is None]


def holes(P, step=.2, procs=4):
    """从天上往下看，整块地 ±73 × −85…73 都得有东西接住。"""
    X, Y = np.meshgrid(np.arange(-72.93, 73, step), np.arange(-84.93, 73, step))
    pts = np.stack([X.ravel(), Y.ravel()], 1)
    with mp.get_context('fork').Pool(procs) as p:
        return [q for s in p.map(_down, [(P, a) for a in np.array_split(pts, procs * 3)], 1) for q in s], len(pts)


def _near(a):
    P, pts, own, r, N, same = a
    t = _tree(P)
    out = []
    for p, i in zip(pts, own):
        for _, _, j, d in t.find_nearest_range(Vector(p), r):
            if j != i and (not same or N[i] @ N[j] > .985):
                out.append((i, j))
    return out


def _cross(a):
    P, inv, E = a
    t = _tree(P)
    out = []
    for i, a, b in E.tolist():
        o, d = Vector(P[i, a]), Vector(P[i, b]) - Vector(P[i, a])
        L = d.length; d /= L; s = .002
        for _ in range(6):
            q, _, j, h = t.ray_cast(o + d * s, d, L - s)
            if j is None: break
            if inv[j] != inv[i]: out.append((i, j))
            s += h + 1e-4
            if s >= L: break
    return out


def _split(f, P, pts, own, r, N, same, procs):
    q = np.array_split(np.arange(len(pts)), procs * 3)
    with mp.get_context('fork').Pool(procs) as p:
        return [x for s in p.map(f, [(P, pts[a], own[a], r, N, same) for a in q], 1) for x in s]


def coplanar(P, r=.0012, procs=4, amin=4e-4):
    """同向、贴得比 r 还近的两个面。返回 {(i, j)}。"""
    A = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2
    e = np.stack([np.linalg.norm(P[:, i] - P[:, (i + 1) % 3], axis=1) for i in range(3)], 1).max(1)
    h = 2 * A / np.maximum(e, 1e-9)                  # 最短的高，太细的不查
    k = np.nonzero((A > amin) & (h > .012))[0]
    W = np.array([[1 / 3, 1 / 3, 1 / 3], [.6, .2, .2], [.2, .6, .2], [.2, .2, .6]])
    pts = np.einsum('wc,tcd->twd', W, P[k]).reshape(-1, 3)
    return {tuple(sorted(q)) for q in _split(_near, P, pts, np.repeat(k, 4), r, normals(P), True, procs)}


def floating(P, prim, ground, r=.03, procs=4):
    """和地面连不上的零件。prim 是每个三角形所属零件号，ground 是地面零件号集合。"""
    ids, inv = np.unique(prim, return_inverse=True)
    pts, own = [], []
    for a, b in ((0, 1), (1, 2), (2, 0)):
        L = np.linalg.norm(P[:, a] - P[:, b], axis=1)
        n = np.minimum(np.ceil(L / .3).astype(int), 12)
        for m in np.unique(n):
            s = np.nonzero(n == m)[0]
            for t in range(m):
                pts.append(P[s, a] + (P[s, b] - P[s, a]) * (t / m)); own.append(s)
    pts, own = np.concatenate(pts), np.concatenate(own)
    key = np.concatenate([np.round(pts / .02).astype(np.int64), inv[own][:, None]], 1)
    _, u = np.unique(key, axis=0, return_index=True)
    pts, own = pts[u], own[u]
    par = list(range(len(ids)))

    def find(x):
        while par[x] != x:
            par[x] = par[par[x]]; x = par[x]
        return x
    e = np.concatenate([np.stack([np.arange(len(P)), np.full(len(P), a), np.full(len(P), b)], 1) for a, b in ((0, 1), (1, 2), (2, 0))])
    e = e[np.linalg.norm(P[e[:, 0], e[:, 1]] - P[e[:, 0], e[:, 2]], axis=1) > .06]
    with mp.get_context('fork').Pool(procs) as p:    # 边穿过别的零件也算连着
        cut = [x for s in p.map(_cross, [(P, inv, a) for a in np.array_split(e, procs * 3)], 1) for x in s]
    for i, j in _split(_near, P, pts, own, r, normals(P), False, procs) + cut:
        a, b = find(inv[i]), find(inv[j])
        if a != b:
            par[a] = b
    base = {find(i) for i, q in enumerate(ids) if q in ground}
    g = defaultdict(list)
    for i in range(len(ids)):
        f = find(i)
        if f not in base:
            g[f].append(i)
    return [(ids[v], np.isin(inv, v)) for v in g.values()]


def eyes_for(P, pts, lo=1.6, hi=3.2):
    """把站位点抬到人眼和相机高度，去掉卡在实体里的。"""
    t = _tree(P)
    out = []
    for x, y, z in pts:
        for h in (lo, hi):
            q, _, _, d = t.ray_cast(Vector((x, y, z + h)), Vector((0, 0, -1)))
            if q is not None and d > .8 and t.find_nearest(Vector((x, y, z + h)))[3] > .3:
                out.append((x, y, z + h))
    return np.array(out)


def base(prim, tag, mat, mats):
    """算作「地」的部件：地面、站台、道砟。"""
    return set(prim[tag == '地面'].tolist()) | set(prim[tag == '站台'].tolist()) | set(prim[(tag == '铁轨') & (mat == mats.index('M_Gravel'))].tolist())


def summary(P, mat, tag, prim, mats, solid, what, pts):
    """给 verify.py：一行 JSON。"""
    import json
    from collections import Counter
    o, idx = {}, np.nonzero(solid)[0]
    top = lambda c: {str(k): int(n) for k, n in Counter(c).most_common(8)}
    if 'back' in what:
        E = eyes_for(P[solid], pts)
        r = back_faces(P[solid], E)
        h = [tag[idx[i]] for i, *_ in r if i >= 0]
        esc = [(round(float(q[0])), round(float(q[1]))) for i, *q in r if i < 0]
        o.update(视点=len(E), 射线=len(E) * 2500, 反面=len(h), 反面占比=round(len(h) / max(1, len(E) * 2500), 6), 反面分布=top(h), 漏出视线=len(esc), 漏出位置=top(esc))
    if 'hole' in what:
        h, n = holes(P[solid])
        o.update(俯查点=n, 地面洞=len(h), 洞位置=top([(round(x), round(y)) for x, y in h]))
    if 'coplanar' in what:
        h = {tuple(sorted((int(prim[idx[i]]), int(prim[idx[j]])))): tag[idx[i]] for i, j in coplanar(P[solid])}
        o.update(共面对=len(h), 共面分布=top(h.values()))
    if 'float' in what:
        r = floating(P, prim, base(prim, tag, mat, mats))
        o.update(悬空组=len(r), 悬空例=[str(tag[np.nonzero(f)[0][0]]) for _, f in r[:8]])
    print('JSON' + json.dumps(o, ensure_ascii=False))


def main():
    import time
    d = np.load(sys.argv[1], allow_pickle=True)
    P, mat, tag, prim, mats = d['pos'], d['mat'], d['tag'], d['prim'], d['mats'].tolist()
    solid = ~np.isin(mat, [mats.index(m) for m in ('M_Leaf', 'M_Glass', 'M_Jet')])
    what = sys.argv[2] if len(sys.argv) > 2 else 'back,coplanar,float'
    if '--json' in sys.argv:
        return summary(P, mat, tag, prim, mats, solid, what, d['pts'])
    N = normals(P)
    if 'back' in what:
        t = time.time()
        E = eyes_for(P[solid], d['pts'])
        idx = np.nonzero(solid)[0]
        g = defaultdict(list)
        for i, *q in back_faces(P[solid], E):
            if i < 0:
                g[('漏洞', '')].append((-1, *np.round(q[:3]), tuple(np.round(q[3:], 1).tolist()))); continue
            i = idx[i]; g[(tag[i], mats[mat[i]])].append((i, *N[i], tuple(np.round(q[3:], 1).tolist())))
        print('反面：%d 个视点 %.1f 秒' % (len(E), time.time() - t))
        for k, v in sorted(g.items(), key=lambda q: -len(q[1])):
            c = defaultdict(int)
            if k[0] == '漏洞':
                for q in v: c[tuple(float(x) for x in q[1:3])] += 1
                print('  %5d 视线从地上漏出去' % len(v), sorted(c.items(), key=lambda q: -q[1])[:8]); continue
            for q in v: c[q[0]] += 1
            e = defaultdict(int)
            for q in v: e[q[4]] += 1
            top = sorted(c.items(), key=lambda q: -q[1])[:int(sys.argv[3]) if len(sys.argv) > 3 else 5]
            print('  %5d %s %s' % (len(v), *k), '眼', sorted(e, key=lambda q: -e[q])[:2], '  '.join('%s~%s n%s ×%d' % (np.round(P[a].min(0), 2).tolist(), np.round(P[a].max(0), 2).tolist(), np.round(N[a], 1).tolist(), n) for a, n in top))
    if 'coplanar' in what:
        t = time.time()
        g = defaultdict(list)
        for i, j in coplanar(P[solid]):
            i, j = np.nonzero(solid)[0][[i, j]]
            g[(tag[i], tag[j], mats[mat[i]], mats[mat[j]])].append((*P[i].mean(0), *N[i]))
        print('共面重叠 %.1f 秒' % (time.time() - t))
        for k, v in sorted(g.items(), key=lambda q: -len(q[1]))[:60]:
            v = np.array(v)
            c = defaultdict(int)
            for q in v: c[tuple(np.round(q[:3], 1)) + tuple(np.round(q[3:], 1))] += 1
            print('  %5d %s / %s  %s %s' % (len(v), *k), ' '.join('%s' % (tuple(float(x) for x in a),) for a, n in sorted(c.items(), key=lambda q: -q[1])[:3]))
    if 'float' in what:
        t = time.time()
        r = floating(P, prim, base(prim, tag, mat, mats))
        print('悬空件 %d 组 %.1f 秒' % (len(r), time.time() - t))
        g = defaultdict(list)
        for ids, f in r:
            p = P[f].reshape(-1, 3)
            g[tag[np.nonzero(f)[0][0]]].append((p.min(0), p.max(0), sorted({mats[m] for m in mat[f]})))
        for k, v in sorted(g.items(), key=lambda q: -len(q[1])):
            print('  %4d %s' % (len(v), k), '  '.join('%s~%s %s' % (np.round(a, 2).tolist(), np.round(b, 2).tolist(), ','.join(m)) for a, b, m in v[:4]))


if __name__ == '__main__':
    main()
