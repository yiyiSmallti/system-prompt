"""剔除哪儿都看不见的三角面：从走得到的地方（人眼和相机高度）、山上、屋顶平台、外路和空中几圈往回打射线。"""
import math
import multiprocessing as mp
import numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import plan as PL


def eyes(I):
    """观察点：街面每 1.5 米一处、高 1.0/2.7/4.4；山上、台阶、屋顶平台；外路；空中几圈。"""
    ys, xs = np.nonzero(I['flood']); P_ = np.stack([I['ax'][xs], I['ax'][ys]], 1); _, i = np.unique(np.round(P_ / 1.5).astype(int), axis=0, return_index=True); G = P_[np.sort(i)]
    A = [np.column_stack([G, np.full(len(G), PL.H0 + h)]) for h in (.9, 2.6, 4.3)]
    q = np.stack(np.meshgrid(np.arange(-72, 2, 2.2), np.arange(-72, 5, 2.2)), -1).reshape(-1, 2); free = ~np.any([PL.inside(l['poly'], q) for l in PL.build_lots().L if l['h'] > .2], 0); q = q[free & PL.inside(PL.HILL, q)]; h = np.where(PL.inside(PL.TOP, q), PL.H2, PL.H1); A += [np.column_stack([q, h + e]) for e in (1.0, 2.8)]
    for a, b, w, za, zb in PL.STAIRS.values(): A.append(np.array([[*(a + (b - a) * t), za + (zb - za) * t + e] for t in np.linspace(0, 1, 6) for e in (1.2, 3.)]))
    import catpath as C; A.append(np.array([(C.FR @ np.array([x, y, z + e, 1.]))[:3] for x, y, z in C.WAY for e in (.9, 1.8, 3.)])); r = C._p3['poly'].mean(0); A.append(np.array([[r[0] + dx, r[1] + dy, C.TOPZ + .3 + e] for dx in (-2, 0, 2) for dy in (-2, 0, 2) for e in (.9, 1.8, 3.)]))
    t = np.arange(-86, 90, 5.); A.append(np.array([[*p, e] for p in [(x, v) for v in t for x in (76, 86, -79)] + [(v, y) for v in t for y in (76, 86, -80)] for e in (1.2, 3.2)], float))
    A += [np.array([[R * math.cos(a), R * math.sin(a), z] for a in np.arange(n) * 2 * math.pi / n]) for R, z, n in ((112, 14, 40), (100, 38, 40), (62, 62, 24), (30, 80, 10))]; return np.vstack(A)


_G = {}


def _work(ij):
    G = _G; V, F, N, L, C, near, E, Ef, cast = (G[k] for k in ('V', 'F', 'N', 'L', 'C', 'near', 'E', 'Ef', 'cast')); out = []
    for i in G['idx'][ij[0]:ij[1]]:
        n, c = N[i], C[i]; s = [c] if L[i] < .02 else [c] + [c * .3 + V[k] * .7 for k in F[i]]; e = np.concatenate([E[near[i]], Ef]); e = [Vector(t) for t in e[(e - c) @ n > .03]]; seen = -1.
        for q in s:
            o = Vector(q + n * .004)
            for t in e:
                w = t - o
                if cast(o, w, w.length)[0] is None: seen = w.length; break
            if seen > 0: break
        out.append(seen)
    return out


def sight(a, E, opaque, K=70, far=220, workers=4):
    """a 为 geo.arrays()；返回每个面最近从多远处看得到（米），-1 为哪儿都看不见。opaque 之外的材质（叶子、玻璃、水）不挡视线，也不参加，记 0。"""
    from scipy.spatial import cKDTree
    V, F, MI = a['V'], a['F'], a['MI']; P0, P1, P2 = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; N = np.cross(P1 - P0, P2 - P0); L = np.linalg.norm(N, axis=1); N = N / np.maximum(L, 1e-12)[:, None]; C = (P0 + P1 + P2) / 3; op = np.isin(MI, opaque); occ = op & (a['OB'] == 0)
    bvh = BVHTree.FromPolygons(V.tolist(), F[occ].tolist(), all_triangles=True); near = cKDTree(E).query(C, k=K, workers=workers)[1]; Ef = E[np.random.default_rng(3).permutation(len(E))[:far]]; Ef = np.concatenate([Ef, E[-114:]])
    idx = np.nonzero(op & (a['OB'] == 0) & (L > 1e-10))[0]; idx = np.random.default_rng(9).permutation(idx); _G.update(V=V, F=F, N=N, L=L, C=C, near=near, E=E, Ef=Ef, cast=bvh.ray_cast, idx=idx); n = len(idx); st = 4000; jobs = [(k, min(k + st, n)) for k in range(0, n, st)]
    with mp.get_context('fork').Pool(workers) as p: r = p.map(_work, jobs, chunksize=1)
    m = np.zeros(len(F)); m[idx] = [v for q in r for v in q]; return m
