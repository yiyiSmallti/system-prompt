"""顶点遮蔽：每个角往半球打固定方向的射线，近处挡得越多越暗。方向固定，相邻顶点不会出噪点。"""
import math
import multiprocessing as mp
import numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

_G = {}


def _work(ij):
    P, K, dirs, D, cast = _G['P'], _G['K'], _G['dirs'], _G['D'], _G['bvh'].ray_cast; out = np.empty(ij[1] - ij[0])
    for n, i in enumerate(range(*ij)):
        o = Vector(P[i]); s = 0.; ds, tot = dirs[K[i]]
        for d, w in ds:
            h = cast(o, d, D)[3]
            if h is not None: s += w * (1 - h / D)
        out[n] = s / tot
    return out


def bake(V, F, SM, occ, do, dist=1.5, n=56, workers=4):
    """occ 挡光的面，do 要算的面。返回 (m,3) 遮挡量 0–1。"""
    k = np.arange(n) + .5; ph = np.arccos(1 - 2 * k / n); th = math.pi * (1 + 5 ** .5) * k; S = np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1); Sv = [Vector(s) for s in S]
    f = F[do]; p = V[f]; N = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]; c = p.mean(1, keepdims=True); d = c - p; L = np.linalg.norm(d, axis=2, keepdims=True); q = p + d / np.maximum(L, 1e-9) * np.minimum(.05, .35 * L) + N[:, None] * .012
    nk = np.round(N * 24).astype(np.int64); un, ni = np.unique(nk, axis=0, return_inverse=True); ni = ni.ravel(); key = np.column_stack([np.round(p.reshape(-1, 3) / 2e-3).astype(np.int64), np.repeat(ni, 3)]); u, i = np.unique(key, axis=0, return_inverse=True); i = i.ravel(); m = len(u); Q = np.zeros((m, 3)); np.add.at(Q, i, q.reshape(-1, 3)); Q /= np.bincount(i)[:, None]
    dirs = []
    for v in un / 24.: v = v / np.linalg.norm(v); w = S @ v; j = np.nonzero(w > .10)[0]; dirs.append(([(Sv[t], float(w[t])) for t in j], float(w[j].sum())))
    o = np.lexsort((Q[:, 2], np.floor(Q[:, 1] / 6), np.floor(Q[:, 0] / 6))); _G.update(P=Q[o].tolist(), K=u[o, 3].tolist(), dirs=dirs, D=dist, bvh=BVHTree.FromPolygons(V.tolist(), F[occ].tolist(), all_triangles=True)); jobs = [(a, min(a + 6000, m)) for a in range(0, m, 6000)]
    with mp.get_context('fork').Pool(workers) as pool: r = np.concatenate(pool.map(_work, jobs, chunksize=1))
    A = np.empty(m); A[o] = r; A *= np.clip(.9 / np.maximum(np.bincount(i, L.ravel(), m) / np.maximum(np.bincount(i, minlength=m), 1), .01), .35, 1.)      # 大面只有角上几个点，遮蔽要减弱，不然整面都暗
    A = A[i].reshape(-1, 3); s = SM[do]
    if s.any(): t = np.zeros(len(V)); c = np.zeros(len(V)); np.add.at(t, f[s], A[s]); np.add.at(c, f[s], 1); A[s] = (t / np.maximum(c, 1))[f[s]]
    out = np.zeros((len(F), 3)); out[do] = A; return out
