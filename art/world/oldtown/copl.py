"""找共面重叠：同一处有两张朝向相同、贴在一起的面，游戏里会闪。"""
import multiprocessing as mp
import numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

_G = {}


def _work(r):
    P, N, bvh, eps = _G['P'], _G['N'], _G['bvh'], _G['eps']; out = []
    for i in range(*r):
        n = N[i]; T_ = P[i]; c = T_.mean(0); hits = 0; other = -1; opp = 0
        for q in (c, c * .4 + T_[0] * .6, c * .4 + T_[1] * .6, c * .4 + T_[2] * .6):
            for _, nn, j, d in bvh.find_nearest_range(Vector(q), eps):
                if j == i: continue
                k = nn.x * n[0] + nn.y * n[1] + nn.z * n[2]
                if k > .9995: hits += 1; other = j; break
                if k < -.9995: opp += 1
        if hits or opp >= 3: out.append((i, hits, other, opp))
    return out


def find(V, F, eps=.0008, amin=2e-4, workers=4):
    """返回 [(面, 命中点数, 对方, 反向命中数)]。"""
    P = V[F]; N = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); L = np.linalg.norm(N, axis=1); ok = L > amin; idx = np.nonzero(ok)[0]; P, N = P[ok], N[ok] / L[ok][:, None]
    _G.update(P=P, N=N, eps=eps, bvh=BVHTree.FromPolygons(V.tolist(), F[ok].tolist(), all_triangles=True)); n = len(P); st = 5000
    with mp.get_context('fork').Pool(workers) as p: r = p.map(_work, [(k, min(n, k + st)) for k in range(0, n, st)], chunksize=1)
    return [(int(idx[i]), h, int(idx[j]) if j >= 0 else -1, o) for q in r for i, h, j, o in q], L
