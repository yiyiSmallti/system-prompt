"""几何体检：同一平面上朝同一边的重叠面（会闪）、没有挨着任何东西的悬空件。verify.py 用它检查交付的 FBX。"""
import math
import numpy as np

def _clip(sub, tri):
    """凸多边形裁剪，返回重叠多边形。"""
    out = sub
    for i in range(3):
        a, b = tri[i], tri[(i + 1) % 3]; e = b - a; src, out = out, []
        if len(src) == 0: return np.zeros((0, 2))
        d = [e[0] * (p[1] - a[1]) - e[1] * (p[0] - a[0]) for p in src]
        for k in range(len(src)):
            p, q, dp, dq = src[k], src[(k + 1) % len(src)], d[k], d[(k + 1) % len(src)]
            if dp >= 0: out.append(p)
            if (dp > 0 > dq) or (dp < 0 < dq): out.append(p + (q - p) * dp / (dp - dq))
    return np.array(out).reshape(-1, 2)
def _area(p): return 0. if len(p) < 3 else .5 * abs(np.dot(p[:, 0], np.roll(p[:, 1], -1)) - np.dot(p[:, 1], np.roll(p[:, 0], -1)))

def coplanar(P, tol=.0008, amin=4e-5, skip=None):
    """P (n,3,3)。返回 [(i, j, 重叠面积)]：同朝向、平面间距小于 tol 的重叠三角面。"""
    P = np.asarray(P, float); c = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); L = np.linalg.norm(c, axis=1); ok = L > 1e-9
    if skip is not None: ok &= ~skip
    ids = np.flatnonzero(ok); n = c[ids] / L[ids, None]; d = np.einsum('ij,ij->i', n, P[ids, 0]); key = np.round(n * 40).astype(int); out = []; groups = {}
    for a, (k, dd) in enumerate(zip(map(tuple, key), np.floor(d / .004).astype(int))): groups.setdefault((k, dd), []).append(a); groups.setdefault((k, dd + 1), []).append(a)
    seen = set()
    for (k, dd), g in groups.items():
        if len(g) < 2: continue
        g = np.array(g); nn = n[g[0]]; ax = np.argsort(np.abs(nn))[:2]; ax.sort(); Q = P[ids[g]][:, :, ax]; lo, hi = Q.min(1), Q.max(1); o = np.argsort(lo[:, 0], kind='stable'); lo, hi, Q, g = lo[o], hi[o], Q[o], g[o]; dg, ng = d[g], n[g]; end = np.searchsorted(lo[:, 0], hi[:, 0] - 1e-4)
        for i in range(len(g)):
            j = np.arange(i + 1, end[i])
            if not len(j): continue
            m = (lo[j, 1] < hi[i, 1] - 1e-4) & (hi[j, 1] > lo[i, 1] + 1e-4) & (np.abs(dg[j] - dg[i]) < tol) & ((ng[j] @ ng[i]) > .9999)
            for q in j[m]:
                pr = (ids[g[i]], ids[g[q]]) if ids[g[i]] < ids[g[q]] else (ids[g[q]], ids[g[i]])
                if pr in seen: continue
                seen.add(pr); T = Q[i] if np.cross(np.r_[Q[i][1] - Q[i][0], 0], np.r_[Q[i][2] - Q[i][0], 0])[2] > 0 else Q[i][::-1]; A = _area(_clip([v for v in Q[q]], T)) / max(1e-6, np.abs(nn[np.argmax(np.abs(nn))]))
                if A > amin: out.append((int(pr[0]), int(pr[1]), float(A)))
    return out

def components(P, w=1e-4):
    """按共用顶点把三角面分成一件一件。"""
    P = np.asarray(P, float); key = np.round(P.reshape(-1, 3) / w).astype(np.int64); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.reshape(-1, 3)
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    m = inv.max() + 1; r = np.r_[inv[:, 0], inv[:, 1]]; c = np.r_[inv[:, 1], inv[:, 2]]; _, lab = connected_components(coo_matrix((np.ones(len(r)), (r, c)), (m, m)), False); return np.unique(lab[inv[:, 0]], return_inverse=True)[1]

def floating(P, eps=.006, detail=False):
    """每一件都要能一路挨到地面、墙或大件（表面距离不超过 eps）。返回没挨着的件：[三角面序号数组]。"""
    from mathutils.bvhtree import BVHTree
    P = np.asarray(P, float); lab = components(P); k = lab.max() + 1; order = np.argsort(lab, kind='stable'); st = np.searchsorted(lab[order], np.arange(k + 1)); mem = [order[st[i]:st[i + 1]] for i in range(k)]; lo = np.array([P[m].min((0, 1)) for m in mem]) - eps; hi = np.array([P[m].max((0, 1)) for m in mem]) + eps; trees, pts = {}, {}
    def tree(i):
        if i not in trees: q = P[mem[i]]; trees[i] = BVHTree.FromPolygons(q.reshape(-1, 3).tolist(), np.arange(len(q) * 3).reshape(-1, 3).tolist(), all_triangles=True)
        return trees[i]
    def smp(i):
        if i not in pts: q = P[mem[i]]; pts[i] = np.unique(np.round(np.concatenate([q.reshape(-1, 3), q.mean(1), (q + np.roll(q, 1, 1)).reshape(-1, 3) / 2]), 5), axis=0)
        return pts[i]
    def near(a, b):
        for i, j in ((a, b), (b, a)):
            q = smp(i); q = q[((q >= lo[j]) & (q <= hi[j])).all(1)]; t = tree(j)
            if any(t.find_nearest(v, eps)[0] is not None for v in q.tolist()): return True
        return bool(tree(a).overlap(tree(b)))
    par = list(range(k))
    def find(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    o = np.argsort(lo[:, 0]); lo_, hi_ = lo[o], hi[o]; end = np.searchsorted(lo_[:, 0], hi_[:, 0])
    for i in range(k):
        j = np.arange(i + 1, end[i]); m = (lo_[j, 1] <= hi_[i, 1]) & (hi_[j, 1] >= lo_[i, 1]) & (lo_[j, 2] <= hi_[i, 2]) & (hi_[j, 2] >= lo_[i, 2])
        for q in j[m]:
            a, b = find(o[i]), find(o[q])
            if a != b and near(o[i], o[q]): par[a] = b
    root = np.array([find(i) for i in range(k)]); main = np.bincount(root, [len(m) for m in mem], k).argmax()
    if not detail: return [mem[i] for i in range(k) if root[i] != main]
    big = P[np.concatenate([mem[i] for i in range(k) if root[i] == main])]; T = BVHTree.FromPolygons(big.reshape(-1, 3).tolist(), np.arange(len(big) * 3).reshape(-1, 3).tolist(), all_triangles=True); out = []  # 按成团的件报告：离最近的大件还差多少
    for r in sorted(set(root.tolist()) - {main}):
        ii = [i for i in range(k) if root[i] == r]; q = np.unique(np.concatenate([smp(i) for i in ii]), axis=0); d = [(T.find_nearest(v, 9.)[3] or 9., v) for v in q.tolist()]; g, v = min(d, key=lambda t: t[0]); out.append((np.concatenate([mem[i] for i in ii]), len(ii), g, v))
    return out
