"""可走性：在碰撞体上打 0.25 米的网格，量出半径 0.4 米的人站得下、走得通的地方。布局取地面高度和验收共用。"""
import math
import multiprocessing as mp
import numpy as np
from mathutils.bvhtree import BVHTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

S = .25; R = .4; X0, Y0, X1, Y1 = -74., -74., 87., 74.; NX, NY = int((X1 - X0) / S), int((Y1 - Y0) / S); LAY = 6
_b = None


def bvh(P):
    """三角形数组 (T,3,3) → BVH，顶点焊接。"""
    V, inv = np.unique(np.round(P.reshape(-1, 3), 4), axis=0, return_inverse=True); F = inv.reshape(-1, 3)
    F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
    return BVHTree.FromPolygons(V.tolist(), F.tolist(), all_triangles=True)


def _rows(js):
    out = []; rc, fn = _b.ray_cast, _b.find_nearest
    for j in js:
        y = Y0 + (j + .5) * S
        for i in range(NX):
            x = X0 + (i + .5) * S; z = 30.; n = 0
            for _ in range(14):
                h = rc((x, y, z), (0, 0, -1), 60.)
                if h[0] is None or n >= LAY: break
                zz = h[0].z
                if h[1].z > .6: out.append((i, j, n, zz, all(fn((x, y, zz + k), R - .01)[0] is None for k in (.55, 1., 1.5)))); n += 1
                z = zz - .02
    return out


class Nav:
    def __init__(s, P):
        global _b
        s.b = _b = bvh(P); jobs = [list(range(k, NY, 32)) for k in range(32)]
        with mp.get_context('fork').Pool(4) as pool: r = [q for part in pool.imap_unordered(_rows, jobs) for q in part]
        a = np.array(r); i, j, k = a[:, 0].astype(int), a[:, 1].astype(int), a[:, 2].astype(int)
        s.z = np.full((LAY, NX, NY), np.nan); s.ok = np.zeros((LAY, NX, NY), bool); s.z[k, i, j] = a[:, 3]; s.ok[k, i, j] = a[:, 4] > 0
        zz = np.where(s.ok, s.z, np.nan); idx = np.arange(LAY * NX * NY).reshape(LAY, NX, NY); A_, B_ = [], []
        for p in range(LAY):
            for q in range(LAY):
                for u, v, iu, iv in ((zz[p, :-1], zz[q, 1:], idx[p, :-1], idx[q, 1:]), (zz[p, :, :-1], zz[q, :, 1:], idx[p, :, :-1], idx[q, :, 1:])):
                    with np.errstate(invalid='ignore'): m = np.abs(u - v) < .3
                    A_.append(iu[m]); B_.append(iv[m])
        A_, B_ = np.concatenate(A_), np.concatenate(B_); n = LAY * NX * NY; s.comp = connected_components(coo_matrix((np.ones(len(A_), np.int8), (A_, B_)), (n, n)), False)[1].reshape(LAY, NX, NY); s.main = None

    def cell(s, x, y): return min(max(int((x - X0) / S), 0), NX - 1), min(max(int((y - Y0) / S), 0), NY - 1)

    def floor(s, x, y, top=30.):
        """(x, y) 处从 top 往下第一块朝上的面。"""
        z = top
        for _ in range(20):
            h = s.b.ray_cast((x, y, z), (0, 0, -1), 80.)
            if h[0] is None: return None
            if h[1].z > .6: return h[0].z
            z = h[0].z - .01
        return None

    def seed(s, x, y, z):
        i, j = s.cell(x, y); k = [q for q in range(LAY) if s.ok[q, i, j] and abs(s.z[q, i, j] - z) < .35]; s.main = s.comp[k[0], i, j]; s.reach = s.ok & (s.comp == s.main); return s.main

    def near(s, x, y, z, rad=.3, dz=.4):
        """rad 米内有没有走得到的格子。"""
        i, j = s.cell(x, y); r = int(rad / S) + 1; a, b, c, d = max(i - r, 0), min(i + r + 1, NX), max(j - r, 0), min(j + r + 1, NY); I, J = np.meshgrid(np.arange(a, b), np.arange(c, d), indexing='ij'); m = np.hypot(X0 + (I + .5) * S - x, Y0 + (J + .5) * S - y) <= rad + S * .71
        with np.errstate(invalid='ignore'): return bool((s.reach[:, a:b, c:d] & m & (np.abs(s.z[:, a:b, c:d] - z) < dz)).any())

    def gap(s, x, y, z, hs=(.5, 1., 1.5), lim=3.):
        """离最近的碰撞面多远（几个高度取最小）。"""
        q = [s.b.find_nearest((x, y, z + h), lim)[3] for h in hs]; return min([lim if v is None else v for v in q])
