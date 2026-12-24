"""可走性：在碰撞体上打 0.25 米的网格，量出半径 0.4 米的人站得下、走得通的地方。布局取地面高度和验收共用。"""
import heapq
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

    def fits(s, x, y, z): return all(s.b.find_nearest((x, y, z + k), R - .01)[0] is None for k in (.55, 1., 1.5))

    def drop(s, x, y, z):
        """人在 z 高度迈到 (x, y)：身子过不去返回 None；下面没地返回 False；否则返回落脚点，被墙顶住就往外让一点。"""
        if not s.fits(x, y, z): return None
        h = s.b.ray_cast((x, y, z + .5), (0, 0, -1), 90.)[0]
        if h is None: return False
        for _ in range(6):
            q = [s.b.find_nearest((x, y, h.z + k), R - .01) for k in (.55, 1., 1.5)]; q = [v for v in q if v[0] is not None]
            if not q: return x, y, h.z
            v = min(q, key=lambda v: v[3]); dx, dy = x - v[0].x, y - v[0].y; L = math.hypot(dx, dy)
            if L < 1e-3: break
            t = max(.06, math.sqrt(max(R * R - v[3] ** 2, 0)) if L < .02 else R - v[3] + .02); x, y = x + dx / L * t, y + dy / L * t; k = s.b.ray_cast((x, y, h.z + .5), (0, 0, -1), 90.)[0]
            if k is None: return False
            h = k
        return x, y, h.z

    def falls(s):
        """从走得到的格子往四周迈，再一路往下掉：掉到没有地的地方，或者怎么走都回不到走得到的地方，就报出来。返回 [(x, y, z, 说明)]。"""
        inside = lambda x, y: -73.1 < x < 86 and abs(y) < 72.9; home = lambda x, y, z: s.near(x, y, z, .12, .35); memo = {}; bad = []; Q = set(); D4 = ((1, 0), (-1, 0), (0, 1), (0, -1)); key = lambda p: (math.floor(p[0] / S + 1e-4), math.floor(p[1] / S + 1e-4), round(p[2] * 4))
        for a, b in D4:
            for k in range(LAY):
                r = s.reach[k]; z = s.z[k]; ok = np.zeros_like(r); I2, J2 = np.clip(np.arange(NX) + a, 0, NX - 1), np.clip(np.arange(NY) + b, 0, NY - 1)
                for q in range(LAY):
                    with np.errstate(invalid='ignore'): ok |= s.reach[q][I2][:, J2] & (np.abs(s.z[q][I2][:, J2] - z) < .3)
                Q |= {(X0 + (i + a + .5) * S, Y0 + (j + b + .5) * S, float(z[i, j])) for i, j in zip(*np.where(r & ~ok))}
        for x, y, z in sorted(Q):
            if not inside(x, y): continue
            p = s.drop(x, y, z)
            if p is None: continue
            todo, seen, ok = [(p and p[2] or 0., p)], set(), None
            while todo and ok is None:          # 哪儿低先往哪儿走
                p = heapq.heappop(todo)[1]
                if p is False: ok = '下面没有地'; break
                k = key(p)
                if k in seen: continue
                seen.add(k)
                if k in memo: ok = memo[k]; break
                if not inside(*p[:2]) or home(*p): ok = True; break
                if len(seen) > 4000: break
                for a, b in D4:
                    n = s.drop(p[0] + a * S, p[1] + b * S, p[2])
                    if n is False: ok = '下面没有地'; break
                    if n and n[2] < p[2] + .3: heapq.heappush(todo, (n[2], n))
            ok = ok or '出不来'
            for k in seen: memo[k] = ok
            if ok is not True: bad.append((round(x, 1), round(y, 1), round(z, 2), ok))
        return bad

    def slope(s):
        """走得到的地方最陡多少度（隔半米量高差）。"""
        m = 0.
        for k in range(LAY):
            z = np.where(s.reach[k], s.z[k], np.nan)
            for d in (z[2:] - z[:-2], z[:, 2:] - z[:, :-2]):
                if np.isfinite(d).any(): v = np.abs(d[np.isfinite(d)]); v = v[v < .55]; m = max(m, float(np.quantile(v, .9995)) if len(v) else 0.)
        return math.degrees(math.atan(m / (2 * S)))

    def gap(s, x, y, z, hs=(.5, 1., 1.5), lim=3.):
        """离最近的碰撞面多远（几个高度取最小）。"""
        q = [s.b.find_nearest((x, y, z + h), lim)[3] for h in hs]; return min([lim if v is None else v for v in q])
