"""网格体检：同向共面重叠（会闪）、悬空件、退化面、超尺寸拉伸的贴图。"""
import math

import numpy as np


def coplanar(P3, mi, skip=(), tol=.002, min_area=4e-4):
    """同一平面、同一朝向、面积有重叠的三角形对。按平面分组后全局扫一遍包围盒和分离轴，最后才精确求交。"""
    n = np.cross(P3[:, 1] - P3[:, 0], P3[:, 2] - P3[:, 0])
    A = np.linalg.norm(n, axis=1)
    n = n / (A[:, None] + 1e-12)
    mid = P3.mean(1)
    d = (n * mid).sum(1)
    idx = np.nonzero((A > 1e-3) & ~np.isin(mi, list(skip)))[0]
    found = []
    for sh in (0., .5):                                        # 两套错开的格子，避免正好落在格线两边
        key = np.concatenate([np.round(n[idx] * 50 + sh), np.floor(d[idx, None] / (tol * 2) + sh)], 1).astype(np.int64)
        _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
        inv = inv.ravel()
        ax = np.argmax(np.abs(n[idx[first]]), 1)[inv]          # 同组用同一个投影方向
        keep = np.array([[1, 2], [0, 2], [0, 1]])[ax]
        q = np.take_along_axis(P3[idx], np.repeat(keep[:, None], 3, 1), 2)
        lo, hi = q.min(1), q.max(1)
        o = np.lexsort((lo[:, 0], inv))
        g, q, lo, hi, ids = inv[o].astype(np.float64), q[o], lo[o], hi[o], idx[o]
        c = np.maximum(np.searchsorted(g * 1e4 + lo[:, 0], g * 1e4 + hi[:, 0] - 1e-4) - np.arange(len(g)) - 1, 0)
        cum = np.cumsum(c)
        s0 = 0
        while s0 < len(g):                                     # 分块，免得一次铺开太多对
            s1 = max(s0 + 1, int(np.searchsorted(cum, (cum[s0 - 1] if s0 else 0) + 3_000_000)))
            cc = c[s0:s1]
            I = np.repeat(np.arange(s0, s1), cc)
            J = I + 1 + np.arange(len(I)) - np.repeat(np.cumsum(cc) - cc, cc)
            s0 = s1
            ok = (lo[J, 1] < hi[I, 1] - 1e-4) & (hi[J, 1] > lo[I, 1] + 1e-4)
            I, J = I[ok], J[ok]
            v = mid[ids[J]] - mid[ids[I]]                      # 间距按两个三角形中心互相量，离原点再远也准
            ok = (np.abs((v * n[ids[I]]).sum(1)) < tol) & (np.abs((v * n[ids[J]]).sum(1)) < tol)
            I, J = I[ok], J[ok]
            for side in (0, 1):                                # 分离轴
                for e in range(3):
                    U, V = (J, I) if side else (I, J)
                    t = q[U][:, (e + 1) % 3] - q[U][:, e]
                    m = np.stack([t[:, 1], -t[:, 0]], 1) / (np.linalg.norm(t, axis=1)[:, None] + 1e-12)
                    a_, b_ = np.einsum('ijk,ik->ij', q[U], m), np.einsum('ijk,ik->ij', q[V], m)
                    ok = (a_.max(1) > b_.min(1) + .002) & (b_.max(1) > a_.min(1) + .002)
                    I, J = I[ok], J[ok]
            found += [(int(min(x, y)), int(max(x, y)), q[i], q[j]) for i, j, x, y in zip(I, J, ids[I], ids[J])]
    seen, out = set(), []
    for x, y, u, v in found:
        if (x, y) not in seen:
            seen.add((x, y))
            if overlap(u, v) > min_area:
                out.append((x, y))
    return sorted(out)


def overlap(a, b):
    """两个平面三角形的交集面积"""
    def ccw(t):
        return t if (t[1][0] - t[0][0]) * (t[2][1] - t[0][1]) - (t[1][1] - t[0][1]) * (t[2][0] - t[0][0]) > 0 else t[::-1]
    p, c = [tuple(v) for v in ccw(a)], [tuple(v) for v in ccw(b)]
    for i in range(3):
        (x0, y0), (x1, y1) = c[i], c[(i + 1) % 3]
        f = lambda v: (x1 - x0) * (v[1] - y0) - (y1 - y0) * (v[0] - x0)
        out = []
        for k in range(len(p)):
            u, v = p[k], p[(k + 1) % len(p)]
            fu, fv = f(u), f(v)
            if fu >= 0:
                out.append(u)
            if (fu >= 0) != (fv >= 0):
                t = fu / (fu - fv)
                out.append((u[0] + (v[0] - u[0]) * t, u[1] + (v[1] - u[1]) * t))
        p = out
        if len(p) < 3:
            return 0.
    return abs(sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))) / 2


def floating(P3, tol=.015, ground=.17, crowns=()):
    """碰不到地面、也碰不到别的件的零件。先按真实相交连成块，再量离地的块到别的块的实际距离，tol 以内算挨着。crowns=[(x, y, 半径, z0, z1)] 是道具树的树冠，伸进树冠里的件算长在树上。
    返回 [(面数, 最低点, 中心, 尺寸, 离最近的件多远, 其中一个面的序号)]"""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    m = len(P3)
    v, inv = np.unique(np.round(P3.reshape(-1, 3) / .002).astype(np.int64), axis=0, return_inverse=True)
    F = inv.reshape(-1, 3)
    bvh = lambda Q: BVHTree.FromPolygons([tuple(p) for p in Q.reshape(-1, 3)], [(i * 3, i * 3 + 1, i * 3 + 2) for i in range(len(Q))], all_triangles=True)
    t = bvh(P3)
    pr = np.array(t.overlap(t), np.int64)
    ea, eb = [pr[:, 0], np.arange(m), np.arange(m), np.arange(m)], [pr[:, 1], m + F[:, 0], m + F[:, 1], m + F[:, 2]]

    def comps():
        a, b = np.concatenate(ea), np.concatenate(eb)
        lab = connected_components(coo_matrix((np.ones(len(a), np.int8), (a, b)), (m + len(v),) * 2), directed=False)[1][:m]
        lo = np.full(lab.max() + 1, 1e9)
        np.minimum.at(lo, lab, P3[..., 2].min(1))
        return lab, lo, np.nonzero((np.bincount(lab, minlength=len(lo)) > 0) & (lo > ground))[0]
    lab, lo, up = comps()
    held = set()
    for x, y, r, z0, z1 in crowns:
        q = P3.reshape(-1, 3)
        q = np.nonzero((np.hypot(q[:, 0] - x, q[:, 1] - y) < r) & (q[:, 2] > z0) & (q[:, 2] < z1))[0] // 3
        held |= set(np.unique(q).tolist())
    held = np.array(sorted(held), np.int64)
    T = np.nonzero(np.isin(lab, up))[0]                        # 离地的件：顶点和边上每隔几厘米取点，找 tol 以内的别的面
    A, B = [], []
    seen = set()
    for i in T:
        for e in range(3):
            p, q = P3[i][e], P3[i][(e + 1) % 3]
            for s in np.linspace(0, 1, min(12, 1 + int(np.linalg.norm(q - p) / .06) + 1))[:-1]:
                w = p + (q - p) * s
                k = tuple(np.round(w * 400).astype(int))
                if (k, lab[i]) in seen:
                    continue
                seen.add((k, lab[i]))
                for h in t.find_nearest_range(Vector(w), tol):
                    if lab[h[2]] != lab[i]:
                        A.append(i)
                        B.append(h[2])
    ea.append(np.array(A, np.int64))
    eb.append(np.array(B, np.int64))
    lab, lo, up = comps()
    c3 = P3.mean(1)
    out, link = [], [[], []]
    for c in up:                                               # 剩下的：反过来量一遍，顺便报出间隙
        q = np.nonzero(lab == c)[0]
        a, b = P3[q].reshape(-1, 3).min(0), P3[q].reshape(-1, 3).max(0)
        near = np.nonzero((P3.max(1) > a - .4).all(1) & (P3.min(1) < b + .4).all(1) & (lab != c))[0]
        d, who = 9., -1
        if len(near):
            tq, tn = bvh(P3[q]), bvh(P3[near])
            w = P3[near].reshape(-1, 3)
            k = np.nonzero(((w > a - .1) & (w < b + .1)).all(1))[0][:4000]
            for j in k:
                h = tq.find_nearest(Vector(w[j]), .4)
                if h[0] is not None and h[3] < d:
                    d, who = h[3], int(near[j // 3])
            for p in P3[q].reshape(-1, 3)[:600]:
                h = tn.find_nearest(Vector(p), .4)
                if h[0] is not None and h[3] < d:
                    d, who = h[3], int(near[h[2]])
        if d <= tol:
            link[0].append(int(q[0]))
            link[1].append(who)
        else:
            out.append((c, int(len(q)), round(float(lo[c]), 2), [round(float(x), 2) for x in c3[q].mean(0)], [round(float(x), 2) for x in b - a], round(float(d), 3), int(q[0])))
    if link[0]:
        ea.append(np.array(link[0], np.int64))
        eb.append(np.array(link[1], np.int64))
        old = lab
        lab, lo, up = comps()
        out = [r for r in out if lab[r[6]] in set(up.tolist())]
        for c in up:                                           # 几件互相挨着、整组悬空的也要报
            q = np.nonzero(lab == c)[0]
            if not any(lab[r[6]] == c for r in out):
                out.append((c, len(q), round(float(lo[c]), 2), [round(float(x), 2) for x in c3[q].mean(0)], [round(float(x), 2) for x in np.ptp(P3[q].reshape(-1, 3), 0)], .4, int(q[0])))
    ok = set(lab[held].tolist()) if len(held) else set()
    return sorted([r[1:] for r in out if lab[r[6]] not in ok], key=lambda r: -r[4])
