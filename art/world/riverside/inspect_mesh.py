"""模型体检：从人走得到的地方往四周看，查背面朝外的面；查悬空件；查贴得太近会闪的重合面。

输入是 bake.flat() 的大数组（build.py 在内存里直接传，verify.py 从导出的 FBX 重建）。
"""
import math
import multiprocessing as mp

import numpy as np
from mathutils.bvhtree import BVHTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

_b = _n = None


def weld(P, dec=3):
    """顶点焊接：返回 (顶点, 面)，退化面也留着，下标和输入一致。"""
    V, inv = np.unique(np.round(P.reshape(-1, 3), dec), axis=0, return_inverse=True); return V, inv.reshape(-1, 3)


def components(P, dec=3):
    V, F = weld(P, dec); n = len(V); E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]]])
    lab = connected_components(coo_matrix((np.ones(len(E), np.int8), (E[:, 0], E[:, 1])), (n, n)), False)[1]; return np.unique(lab[F[:, 0]], return_inverse=True)[1]


def _tree(P):
    return BVHTree.FromPolygons(P.reshape(-1, 3).tolist(), np.arange(len(P) * 3).reshape(-1, 3).tolist(), all_triangles=True)


def fnormal(P):
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def sphere(n):
    i = np.arange(n) + .5; z = 1 - 2 * i / n; a = i * math.pi * (3 - 5 ** .5); r = np.sqrt(1 - z * z); return np.stack([r * np.cos(a), r * np.sin(a), z], 1)


def _look(job):
    out = []; rc = _b.ray_cast; near = _b.find_nearest_range
    for t, c, n, eyes in job:
        for e in eyes:
            d = (e[0] - c[0], e[1] - c[1], e[2] - c[2]); L = (d[0] ** 2 + d[1] ** 2 + d[2] ** 2) ** .5; d = (d[0] / L, d[1] / L, d[2] / L); o = (c[0] - n[0] * .002 + d[0] * .002, c[1] - n[1] * .002 + d[1] * .002, c[2] - n[2] * .002 + d[2] * .002)
            if rc(o, d, L)[0] is None:
                a = (n[1], -n[0], 0.) if abs(n[2]) < .9 else (0., n[2], -n[1]); m = (a[0] ** 2 + a[1] ** 2 + a[2] ** 2) ** .5; b = (n[1] * a[2] - n[2] * a[1], n[2] * a[0] - n[0] * a[2], n[0] * a[1] - n[1] * a[0]); q = [tuple(o[i] + (a[i] * u + b[i] * v) / m * .003 for i in range(3)) for u, v in ((1, 0), (-.5, .87), (-.5, -.87))]
                if sum(rc(p, d, L)[0] is None for p in q) < 2: continue        # 只有一条线擦着棱穿过去，是数值误差
                if not any(q[1][0] * n[0] + q[1][1] * n[1] + q[1][2] * n[2] < -.5 for q in near(c, .0025)): out.append((t, L, *e, *c))      # 贴着一张反向的（双面薄片）不算
                break
    return out


def eyepoints(nav, P, n=700, seed=3, S=.25, X0=-74., Y0=-74.):
    """走得到的地方随机取 n 个眼点（1.6 米）；头顶没东西的再加一半 3 米高的（第三人称相机）。"""
    global _b
    _b = _tree(P); k, i, j = np.where(nav.reach); g = np.random.default_rng(seed); s = g.choice(len(k), min(n, len(k)), replace=False); E = np.stack([X0 + (i[s] + .5) * S, Y0 + (j[s] + .5) * S, nav.z[k[s], i[s], j[s]]], 1); hi = [e + [0, 0, 3.] for e in E[::2] if _b.ray_cast((e[0], e[1], e[2] + 1.), (0, 0, 1), 3.2)[0] is None]; return np.concatenate([E + [0, 0, 1.6], np.array(hi)])


def backfaces(P, M, mats, eyes, two_sided=('leaf',), k=36, reach=30.):
    """每个面都查一遍：从背面朝附近的眼点看过去，中间没东西挡着就是露了背面（游戏里会剔除成窟窿）。返回 [(位置, 面数, 材质, 面积, '从', 眼点, 三角形号)]。"""
    global _b
    two = np.array([any(m.endswith('_' + q) for q in two_sided) for m in mats])[M]; _b = _tree(P); N = fnormal(P); ar = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2; e = P - np.roll(P, 1, 1); alt = 2 * ar / np.maximum(np.linalg.norm(e, axis=2).max(1), 1e-9); ix = np.where(~two & (ar > 2e-5) & (alt > .012))[0]; C = P[ix].mean(1); E = np.asarray(eyes)       # 细到一厘米的线绳不算
    dist, near = cKDTree(E).query(C, k=k); d = E[near] - C[:, None]; back = ((d * N[ix][:, None]).sum(-1) < -.03 * dist) & (dist < reach) & (dist > .15); g = np.random.default_rng(6); jobs = []
    for a in np.where(back.any(1))[0]:
        s = np.where(back[a])[0]; s = np.r_[s[:5], g.choice(s[5:], min(5, len(s) - 5), replace=False)] if len(s) > 5 else s; jobs.append((int(ix[a]), C[a].tolist(), N[ix[a]].tolist(), E[near[a][s]].tolist()))
    with mp.get_context('fork').Pool(4) as pool: r = [q for part in pool.imap_unordered(_look, [jobs[i:i + 1500] for i in range(0, len(jobs), 1500)]) for q in part]
    if not r: return []
    r = np.array(sorted(r)); t = r[:, 0].astype(int); lab = components(P[t], 2); res = []
    for q in range(lab.max() + 1): s = np.where(lab == q)[0]; b = s[ar[t[s]].argmax()]; res.append((np.round(r[b, 5:8], 2).tolist(), len(s), mats[int(M[t[b]])], round(float(ar[t[s]].sum()), 4), '从', np.round(r[b, 2:5], 1).tolist(), int(t[b])))
    return sorted(res, key=lambda v: -v[3])


def floating(P, M, mats, gap=.03):
    """没有和别的零件相交、也没有挨着（gap 米内）的连通块，一路连不到地面就算悬空。"""
    lab = components(P); n = lab.max() + 1; V, F = weld(P, 4); tr = BVHTree.FromPolygons(V.tolist(), F.tolist(), all_triangles=True); pr = np.array(tr.overlap(tr)); a, b = lab[pr[:, 0]], lab[pr[:, 1]]; k = a != b; a, b = a[k], b[k]
    main = np.bincount(lab).argmax()

    def group(a, b): return connected_components(coo_matrix((np.ones(len(a), np.int8), (a, b)), (n, n)), False)[1]
    order = np.argsort(lab, kind='stable'); st = np.searchsorted(lab[order], np.arange(n + 1)); g = group(a, b); root = g[main]; EA, EB = [a], [b]
    for c in np.where(g != root)[0]:       # 没连上的，拿顶点去找最近的别的零件
        t = order[st[c]:st[c + 1]]; q = np.unique(np.concatenate([P[t].reshape(-1, 3), P[t].mean(1)]), axis=0); q = q[np.linspace(0, len(q) - 1, min(len(q), 60)).astype(int)]; near = set()
        for p in q.tolist():
            for h in tr.find_nearest_range(p, gap): near.add(int(lab[h[2]]))
        near.discard(int(c)); EA.append(np.full(len(near), c)); EB.append(np.array(sorted(near), int))
    g = group(np.concatenate(EA), np.concatenate(EB).astype(int)); root = g[main]; rng = np.random.default_rng(7)
    for c in np.where(g != root)[0]:       # 面贴面、顶点却离得远的：在表面上密密取点再找一遍
        T = P[order[st[c]:st[c + 1]]]; ar = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / 2; m = int(min(1600, max(80, ar.sum() / .0012))); t = rng.choice(len(T), m, p=ar / max(ar.sum(), 1e-12)); u, v = np.sqrt(rng.random(m)), rng.random(m); q = T[t, 0] * (1 - u)[:, None] + T[t, 1] * (u * (1 - v))[:, None] + T[t, 2] * (u * v)[:, None]; near = set()
        for p in q.tolist():
            for h in tr.find_nearest_range(p, gap * .6): near.add(int(lab[h[2]]))
        near.discard(int(c)); EA.append(np.full(len(near), c)); EB.append(np.array(sorted(near), int))
    g = group(np.concatenate(EA), np.concatenate(EB).astype(int)); root = g[main]; bad = np.where(g != root)[0]; res = []
    for c in bad: t = order[st[c]:st[c + 1]]; p = P[t].reshape(-1, 3); res.append((np.round(p.mean(0), 2).tolist(), len(t), mats[int(M[t[0]])], np.round(np.ptp(p, axis=0), 2).tolist(), int(t[0]), int(g[c])))
    return n, sorted(res, key=lambda v: -v[1])


def _fight(job):
    pts, nn, tid = job; out = []; rc = _b.ray_cast
    for p, n, t in zip(pts, nn, tid):
        o = (p[0] + n[0] * .0032, p[1] + n[1] * .0032, p[2] + n[2] * .0032); d = (-n[0], -n[1], -n[2]); h = rc(o, d, .0064)
        for _ in range(4):
            if h[0] is None: break
            if h[2] != t and h[1][0] * n[0] + h[1][1] * n[1] + h[1][2] * n[2] > .985: out.append((t, h[2])); break
            e = h[0]; h = rc((e[0] + d[0] * 1e-4, e[1] + d[1] * 1e-4, e[2] + d[2] * 1e-4), d, .0064 - (h[3] if h[3] else 0))
    return out


def fighting(P, M, mats, skip=('leaf', 'water', 'glass'), dens=9.):
    """同向、相距 3 毫米以内的两层面。返回 [(中心, 取样点数, 材质 A, 材质 B, 重叠面积, 一对三角形的号)]。"""
    global _b
    k = ~np.array([any(m.endswith('_' + q) for q in skip) for m in mats])[M]; ix = np.where(k)[0]; Q = P[ix]; N = fnormal(Q); ar = np.linalg.norm(np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0]), axis=1) / 2; g = np.random.default_rng(4)
    m = np.minimum(np.maximum(1, (ar * dens).astype(int)), 60); m[ar < 1.5e-4] = 0; t = np.repeat(np.arange(len(Q)), m); u = np.sqrt(g.random(len(t))); v = g.random(len(t)); u = .06 + .88 * u; p = Q[t, 0] * (1 - u)[:, None] + Q[t, 1] * (u * (1 - v))[:, None] + Q[t, 2] * (u * v)[:, None]; _b = _tree(Q)
    jobs = [(p[i:i + 6000].tolist(), N[t[i:i + 6000]].tolist(), t[i:i + 6000].tolist()) for i in range(0, len(t), 6000)]
    with mp.get_context('fork').Pool(4) as pool: r = [q for part in pool.imap_unordered(_fight, jobs) for q in part]
    if not r: return len(t), []
    r = np.array(r); V, F = weld(P[ix], 3); cen = Q.mean(1); share = np.array([len(set(F[a]) & set(F[b])) for a, b in r]); r = r[share < 1]
    if not len(r): return len(t), []
    key = np.concatenate([np.floor(cen[r[:, 0]] / 1.).astype(int), M[ix[r[:, 0]]][:, None], M[ix[r[:, 1]]][:, None]], 1); K, inv, cnt = np.unique(key, axis=0, return_inverse=True, return_counts=True); inv = inv.ravel(); res = []
    for q in range(len(K)): s = np.where(inv == q)[0]; res.append((np.round(cen[r[s, 0]].mean(0), 2).tolist(), int(cnt[q]), mats[K[q, 3]], mats[K[q, 4]], round(float((ar / np.maximum(m, 1))[r[s, 0]].sum()), 3), int(ix[r[s[0], 0]]), int(ix[r[s[0], 1]])))
    return len(t), sorted(res, key=lambda v: -v[1])
