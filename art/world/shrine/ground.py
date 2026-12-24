"""地形：平台、山路、池塘和坡面，外加石阶、石垣、排水沟、铺石。
坐标 Blender 局部：x 东、y 北、z 上；街区范围 ±73。"""
import math
import numpy as np
from scipy.interpolate import RBFInterpolator
from scipy.spatial import Voronoi, cKDTree
import kit
from kit import catmull, inset, resample, smooth, unit
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

R0 = 73.
Z0, ZA, ZB, ZC, ZL, ZP, ZR, ZJ = .12, 4.6, 9.4, 14.0, 20.0, 1.6, 12.6, 15.2
WATER, BED = 1.22, .5


def inside(poly, P):
    """点是否在多边形内（向量化射线法）。"""
    P = np.asarray(P, float)
    a = np.asarray(poly, float)
    b = np.roll(a, -1, 0)
    x, y = P[..., 0][..., None], P[..., 1][..., None]
    c = (a[:, 1] > y) != (b[:, 1] > y)
    with np.errstate(divide='ignore', invalid='ignore'):
        xi = (b[:, 0] - a[:, 0]) * (y - a[:, 1]) / (b[:, 1] - a[:, 1]) + a[:, 0]
    return (c & (x < xi)).sum(-1) % 2 == 1


def dist_poly(poly, P):
    """点到多边形边界的距离。"""
    P = np.asarray(P, float)[..., None, :]
    a = np.asarray(poly, float)
    b = np.roll(a, -1, 0)
    d = b - a
    t = np.clip(((P - a) * d).sum(-1) / np.maximum((d * d).sum(-1), 1e-12), 0, 1)
    return np.linalg.norm(P - (a + t[..., None] * d), axis=-1).min(-1)


_lat = np.random.default_rng(777).random((8, 128, 128))


def vnoise(x, y, f, k):
    x, y = np.asarray(x, float) * f + 500, np.asarray(y, float) * f + 500
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    u, v = smooth(x - i), smooth(y - j)
    g = _lat[k % 8]
    q = lambda a, b: g[(i + a) % 128, (j + b) % 128]
    return (q(0, 0) * (1 - u) + q(1, 0) * u) * (1 - v) + (q(0, 1) * (1 - u) + q(1, 1) * u) * v


# ---------- 平台 ----------
def rnd(p, n=5):
    return catmull(p, n, True)


POND = rnd([(39.6, 1), (40.2, 8), (43.2, 13.0), (48.5, 14.8), (54.5, 13.4), (58.2, 9), (58.8, 2.6), (55, -3.2), (49, -5), (43, -4)], 5)
ISLE = rnd([(50.6, 7.6), (52.4, 9.2), (54.6, 8.6), (55.4, 6.4), (53.8, 4.8), (51.4, 5.2)], 4)
PLAT = {   # 名字: (外形, 面高, 地面材质)
    'sando': (np.array([(-6.5, -73), (6.5, -73), (6.5, -57.02), (-6.5, -57.02)]), Z0, 'gravel'),
    'A': (np.array([(-20.5, -47.5), (20.5, -47.5), (23, -44.8), (23, -32.6), (19.6, -29.5), (-16, -29.5), (-20.6, -32), (-22.5, -35), (-22.5, -45)]), ZA, 'gravel'),
    'B': (np.array([(-7, -18), (5.6, -18), (7, -16.8), (7, -14.8), (5.6, -13.5), (-6, -13.5), (-8, -15)]), ZB, 'gravel'),
    'C': (np.array([(-20, -3.64), (20, -3.64), (24, 0), (24, 27), (20.5, 32), (13, 36), (-10, 36), (-17, 35.4), (-22, 31), (-24, 26), (-24, 0)]), ZC, 'gravel'),
    'L': (rnd([(-61.4, 13.2), (-62, 7), (-60, 1.8), (-55, .3), (-50.6, 2.2), (-49.4, 7), (-50.8, 12), (-55, 15.2), (-59, 15.8)], 4), ZL, 'gravel'),
    'R': (rnd([(-9, 50.2), (-9.6, 55.5), (-7, 60.5), (-1, 62.4), (6, 61.8), (9.4, 57), (8.6, 51), (3, 48.4), (-4.5, 47.8)], 4), ZR, 'dirt'),
    'P': (rnd([(41.5, -9.0), (50, -10.2), (57.5, -8.2), (62.2, -3.6), (63.4, 4.5), (62.0, 12.4), (57, 18), (50.5, 20.4), (44.5, 20.8), (42.6, 17), (43.5, 11), (43.5, -1), (39.0, -5.6)], 4), ZP, 'dirt'),
    'I': (ISLE, ZP + .02, 'moss'),
    'E': (np.array([(68.4, -4.4), (73, -4.4), (73, 4.4), (68.4, 4.4)]), Z0, 'gravel'),
    'J': (rnd([(-43.4, 2.6), (-42, .4), (-39.4, .2), (-38.2, 2.6), (-39.4, 5.0), (-42, 5.4)], 3), ZJ, 'dirt'),
    'SW': (np.array([(-73, -73), (-7.1, -73), (-7.1, -71.5), (-73, -71.5)]), Z0, 'dirt'),
    'SE': (np.array([(7.1, -73), (73, -73), (73, -71.5), (7.1, -71.5)]), Z0, 'dirt'),
    'ES': (np.array([(71.7, -71.5), (73, -71.5), (73, -4.4), (71.7, -4.4)]), Z0, 'dirt'),
    'EN': (np.array([(71.7, 4.4), (73, 4.4), (73, 73), (71.7, 73)]), Z0, 'dirt'),
}
WALK_PLAT = ('sando', 'A', 'B', 'C', 'L', 'R', 'P', 'I', 'E', 'J')
HOLES = {'dW': np.array([(-7.1, -73), (-6.5, -73), (-6.5, -57.02), (-7.1, -57.02)]), 'dE': np.array([(6.5, -73), (7.1, -73), (7.1, -57.02), (6.5, -57.02)])}


# ---------- 山路 ----------
class Path:
    """由低到高的一条路：中心线 + 若干段台阶，其余是缓坡。"""

    def __init__(s, name, pts, z0, z1, w, walk=None, flights=None, k=None, rough=True, half=None, d=.42, h=.16, grade=.05):
        s.name, s.w, s.rough = name, w, rough
        s.half = half or w / 2                    # 地形让出的半宽
        s.walk = walk or w / 2 - .05              # 可走半宽
        p = np.asarray(pts, float)
        s.c = resample(p if len(p) == 2 else catmull(p, 14), .2)
        s.s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(s.c, axis=0), axis=1))])
        s.L = s.s[-1]
        t = unit(np.gradient(s.c, axis=0))
        s.t, s.n = t, np.stack([-t[:, 1], t[:, 0]], 1)        # n 指左
        s.z0, s.z1 = z0, z1
        s.fl = []                                  # (s0, 步深, 步高, 级数, 起点高)
        if flights:
            s.fl = flights
        elif k:
            N = int(round((z1 - z0 - grade * s.L) / (h - grade * d)))
            N = max(N, k)
            per = [N // k + (1 if i < N % k else 0) for i in range(k)]
            flat = (s.L - N * d) / (k + 1)
            g = (z1 - z0 - N * h) / max(s.L - N * d, 1e-6)
            u, z = flat * .75, z0 + g * flat * .75
            gap = (s.L - N * d - 1.5 * flat) / max(k - 1, 1) if k > 1 else 0
            for n in per:
                s.fl.append((u, d, h, n, z))
                u, z = u + n * d + gap, z + n * h + g * gap
        ks, kz = [0.], [z0]
        for u, d_, h_, n, z in s.fl:               # 斜面线：踏步中点相连
            ks += [u - d_ / 2, u + (n - .5) * d_]
            kz += [z, z + n * h_]
        ks.append(s.L)
        kz.append(z1)
        s.ks, s.kz = np.array(ks), np.array(kz)
        s.tree = cKDTree(s.c)

    def at(s, u, off=0.):
        """弧长 u、左偏 off 处的平面点。"""
        x = np.interp(u, s.s, s.c[:, 0]), np.interp(u, s.s, s.c[:, 1])
        n = unit(np.array([np.interp(u, s.s, s.n[:, 0]), np.interp(u, s.s, s.n[:, 1])]))
        e = 0.
        if u < 0 or u > s.L:
            i = 0 if u < 0 else -1
            e = u if u < 0 else u - s.L
            return s.c[i] + s.t[i] * e + s.n[i] * off
        return np.array(x) + n * off

    def z(s, u):
        return np.interp(u, s.ks, s.kz)

    def near(s, P):
        """最近点弧长与带符号横偏。"""
        P = np.asarray(P, float)
        d, i = s.tree.query(P)
        r = P - s.c[i]
        u = np.clip(s.s[i] + np.einsum('...i,...i', r, s.t[i]), 0, s.L)
        return u, np.einsum('...i,...i', r, s.n[i])

    def zxy(s, P):
        return s.z(s.near(P)[0])

    def in_flight(s, u, m=0.):
        u = np.asarray(u, float)
        r = np.zeros(u.shape, bool)
        for a, d, h, n, z in s.fl:
            r |= (u > a - m) & (u < a + n * d + m)
        return r

    def poly(s, half=None, step=.8, u0=0., u1=None):
        half = half or s.half
        u1 = s.L if u1 is None else u1
        ks = [u0] + sorted(v for a, d, h, n, z in s.fl for v in (a, a + n * d) if u0 + .02 < v < u1 - .02) + [u1]
        us = np.concatenate([np.linspace(a, b, max(2, int(round((b - a) / step)) + 1))[:-1] for a, b in zip(ks[:-1], ks[1:])] + [[u1]])   # 台阶两端必落在边界点上
        l, r = np.array([s.at(u, half) for u in us]), np.array([s.at(u, -half) for u in us])
        return np.concatenate([r, l[::-1]])


def bez(a, b, c, d, n=40):
    t = np.linspace(0, 1, n)[:, None]
    a, b, c, d = map(np.array, (a, b, c, d))
    return (1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c + t ** 3 * d


_f2 = resample(bez((4.5, -29.5), (4.5, -24.2), (0, -23.4), (0, -18.0)), .2)
_L2 = float(np.linalg.norm(np.diff(_f2, axis=0), axis=1).sum())
_d2 = (_L2 - .5) / 30
PATH = {
    'F1': Path('F1', [(0, -57.02), (0, -47.5)], Z0, ZA, 6.4, 3.12, [(0, .34, .16, 28, Z0)], rough=False, half=4.25),
    'F2': Path('F2', _f2, ZA, ZB, 4.6, 1.98, [(.25, _d2, .16, 30, ZA)], rough=False, half=2.55),
    'F3': Path('F3', [(0, -13.5), (0, -3.64)], ZB, ZC, 6.4, 3.12, [(0, .34, 4.6 / 29, 29, ZB)], rough=False, half=4.25),
    'east': Path('east', [(47.2, 19.6), (43, 23.4), (37, 25.6), (31, 22.6), (28.4, 15.2), (27.4, 7.4), (24, 3)], ZP, ZC, 2.6, k=4),
    'south': Path('south', [(41.2, -7.6), (35.2, -14.5), (30.2, -24.5), (23, -36.5)], ZP, ZA, 2.6, k=2),
    'gate': Path('gate', [(68.4, 0), (63.05, .3)], Z0, ZP, 5.6, 2.62, [(.4, .5, 1.48 / 9, 9, Z0)], rough=False, half=3.0),
    'bam1': Path('bam1', [(-22.5, -38), (-29, -32.5), (-35.6, -22), (-38.4, -10), (-40.6, .4)], ZA, ZJ, 2.4, k=5),
    'bam2': Path('bam2', [(-24, 1.5), (-33, 1.7), (-38.4, 2.4)], ZC, ZJ, 2.6, k=1),
    'bam3': Path('bam3', [(-42.0, 5.2), (-45.6, 10.4), (-44.0, 18.6), (-48.8, 25.4), (-55.6, 23.4), (-57.2, 15.4)], ZJ, ZL, 2.4, k=4),
    'relay': Path('relay', [(-7.4, 49.6), (-13.4, 46.6), (-16.8, 41.4), (-13.6, 35.7)], ZR, ZC, 2.2, k=2),
}

# ---------- 坡面设计点（粗形） ----------
BASE = np.array([
    # 南缘与参道两侧
    (-73, -71.4, 1.6), (-55, -71.4, 1.9), (-35, -71.4, 1.9), (-16, -71.4, 1.6), (-9, -71.4, .7), (9, -71.4, .7), (16, -71.4, 1.5), (35, -71.4, 1.7), (55, -71.4, 1.5), (71, -71.4, 1.1),
    (-60, -64, 3.6), (-42, -62, 4.6), (-28, -60, 4.6), (-15, -61, 2.6), (15, -61, 2.3), (28, -60, 3.4), (45, -62, 2.8), (62, -62, 1.8),
    (-14, -52, 2.1), (14, -52, 2.0), (-28, -50, 5.6), (-42, -48, 7.4), (-60, -46, 7.0), (29, -50, 4.0), (45, -48, 4.2), (60, -45, 2.4),
    (-30, -40, 6.6), (-46, -34, 9.2), (-62, -30, 8.6), (31, -36, 4.4), (45, -30, 4.6), (60, -26, 2.4), (-73, -45, 3.4), (-73, -20, 2.4),
    # 平台 A 以北到境内南垣
    (-13, -25, 7.8), (-24, -26, 8.6), (-13, -18, 10.4), (-14, -9, 11.8), (-24, -14, 11.8), (14, -25, 7.0), (24, -26, 6.0), (13, -17, 9.2), (14, -9, 11.4), (24, -14, 9.0),
    # 西坡竹林与瞭望台
    (-30, -20, 9.4), (-29, -8, 12.6), (-31, 9, 15.4), (-30, 22, 16.2), (-44, -18, 11.6), (-46, -8, 13.4), (-50, -3, 14.2), (-57, -6, 14.6), (-66, -8, 8.6), (-73, 2, 2.8),
    (-37, 12, 17.4), (-50, 18, 19.2), (-66, 10, 14.0), (-73, 20, 3.2), (-66, 28, 13.4), (-52, 32, 18.6), (-38, 30, 18.4), (-73, 45, 3.6), (-60, 45, 12.6),
    # 北坡（基站四周高起）
    (-26, 38, 17.0), (-24, 48, 18.2), (-42, 48, 16.8), (-16, 58, 18.4), (-14, 66, 19.0), (2, 68, 19.4), (15, 65, 18.6), (17, 54, 18.0), (12, 44, 17.2), (0, 42.5, 16.8), (-6, 42, 16.6),
    (-40, 64, 12.0), (-60, 66, 6.0), (-73, 73, 2.6), (-40, 73, 8.0), (-15, 73, 11.0), (5, 73, 11.6), (25, 73, 9.0), (45, 73, 5.0), (71, 73, 2.2),
    # 东坡与池塘
    (26, 40, 15.8), (34, 48, 13.4), (32, 60, 13.0), (46, 45, 8.6), (56, 40, 5.6), (62, 55, 4.0), (71, 50, 1.9), (71, 25, 1.7), (65, 28, 3.4), (56, 27, 4.4), (45, 31, 7.4),
    (33.5, 30, 12.0), (34, 13, 7.2), (34, 4, 7.0), (31, -4, 9.2), (37, 1, 3.6), (37, 12, 4.4), (35, 19, 7.4), (30, -13, 7.2), (38, -16, 4.0), (47, -18, 4.0), (60, -14, 2.2), (71, -25, 1.3), (68, -9, 1.2), (68, 10, 1.5), (71, 10, 1.2),
], float)
_rbf = RBFInterpolator(BASE[:, :2], BASE[:, 2], kernel='thin_plate_spline', smoothing=.6)

FEAT = []      # (名字, 外形, 可走?)
SMP = None


def offs(name, x, y):
    """平台边界外侧地形比平台高多少（负 = 低，配石垣）。"""
    if name == 'A':
        o = 0.
        if y < -46.6:
            o = -2.5 * smooth((21.5 - abs(x)) / 3)
        elif y > -31.6:
            o = .95 * smooth((abs(x - 4.5) - 2.6) / .8) * smooth((21 - abs(x)) / 2)
        elif x < -19.8:
            o = .7 * smooth((abs(y + 38) - 1.6) / 1.2) * smooth((y + 46.5) / 1.5)
        return o
    if name == 'C':
        if y < -2.6 and abs(x) < 21.5:
            return -2.35 * smooth((22.5 - abs(x)) / 4)
        if y > 30:
            return 1.05 * smooth((abs(x + 13.6) - 1.5) / 1.4) * smooth((y - 30) / 2)
        if x < -23 and y > 5:
            return .5 * smooth((y - 5) / 4)
        return 0.
    if name in ('SW', 'SE'):
        return (.55 + 1.05 * smooth((abs(x) - 8) / 9)) * (1 if y > -72.4 else 0)
    if name in ('ES', 'EN'):
        return (.6 + .6 * smooth((abs(y) - 5) / 9) + .7 * smooth((y - 40) / 20)) * (1 if x < 72.2 else 0)
    if name == 'sando':
        return .0
    if name == 'E':
        return .4 * smooth((abs(y) - 3.2) / .8) if x < 72.9 else 0.
    if name == 'L':
        return -.18
    if name == 'R':
        return .25
    return 0.


BLEND = {'A': 4.2, 'B': 3.2, 'C': 4.0, 'L': 3.0, 'R': 3.4, 'P': 5.0, 'sando': 5.0, 'E': 4.5, 'SW': 4., 'SE': 4., 'ES': 4., 'EN': 4., 'J': 3.0, 'I': 1.0}


def outward(poly, step):
    """外形逆时针重采样 + 朝外法线。"""
    p = kit.ccw(poly)
    q = resample(np.concatenate([p, p[:1]]), step)[:-1]
    t = unit(np.roll(q, -1, 0) - np.roll(q, 1, 0))
    return q, np.stack([t[:, 1], -t[:, 0]], 1)


def beside(name, q, o, m=.16):
    """边界外侧 m 米处是不是另一个面（是就没有坡面可接）。"""
    r = np.zeros(len(q), bool)
    for k, pl, _ in FEAT:
        if k != name:
            r |= inside(pl, q + o * m)
    return r | inside(POND, q + o * m)


def setup():
    """采样所有边界，准备坡面高度函数。"""
    global SMP, FEAT
    FEAT = [(n, p, z) for n, (p, z, m) in PLAT.items()] + [(n, q.poly(), None) for n, q in PATH.items()] + [(n, p, Z0) for n, p in HOLES.items()]
    P, Z, D, F = [], [], [], []
    for k, (n, poly, z) in enumerate(FEAT):
        if n == 'I':
            continue
        q, o = outward(poly, .22)
        ok = ~beside(n, q, o)
        for m, pl, _ in FEAT:                       # 落在别的面里的边界不算
            if m != n:
                ok &= ~(inside(pl, q) & (dist_poly(pl, q) > .06))
        edge = (np.abs(q) > R0 - .02).any(1)        # 街区外沿不约束坡面
        q = q[ok & ~edge]
        if n in PLAT:
            zz = np.array([z + offs(n, *a) for a in q])
            d = BLEND[n]
        elif n in HOLES:
            zz, d = np.full(len(q), Z0 + .3), 5.0
        else:
            path = PATH[n]
            u, o = path.near(q)
            zz = path.z(u)
            fl = path.in_flight(u, .1)
            zz = zz + np.where(fl, .13 if path.rough else .1, .015)
            d = 3.4 if path.rough else 4.0
        P.append(q)
        Z.append(zz)
        D.append(np.full(len(q), d))
        F.append(np.full(len(q), k))
    q = resample(np.concatenate([POND, POND[:1]]), .22)[:-1]
    ok = ~inside(PLAT['P'][0], q)
    P.append(q[ok])
    Z.append(np.full(int(ok.sum()), ZP - .05))
    D.append(np.full(int(ok.sum()), 4.5))
    F.append(np.full(int(ok.sum()), 98))
    P, Z, D, F = map(np.concatenate, (P, Z, D, F))
    SMP = (cKDTree(P), P, Z, D, F)


def height(x, y, detail=True):
    """坡面高度：粗形 + 起伏，靠近平台和山路时平滑收到边界高度。"""
    q = np.stack([np.ravel(x), np.ravel(y)], 1).astype(float)
    h = _rbf(q)
    tree, P, Z, D, F = SMP
    d, i = tree.query(q, k=28, distance_upper_bound=6.0)
    ok = np.isfinite(d)
    i2 = np.where(ok, i, 0)
    w = np.where(ok, 1 - smooth(d / D[i2]), 0)
    W = w / (d + 1e-3) ** 1.6
    W[~ok] = 0
    s = W.sum(1)
    tgt = np.where(s > 0, (W * Z[i2]).sum(1) / np.maximum(s, 1e-12), 0)
    inf = w.max(1)
    d0 = np.where(ok[:, 0], d[:, 0], 9.)
    if detail:
        far = smooth((d0 - .5) / 4.5)
        a, b = q[:, 0], q[:, 1]
        h = h + far * ((vnoise(a, b, .085, 0) - .5) * 1.5 + (vnoise(a, b, .21, 1) - .5) * .7)
        tgt = tgt + smooth((d0 - .1) / 1.2) * (vnoise(a, b, .55, 2) - .42) * .3
    return (h * (1 - inf) + tgt * inf).reshape(np.shape(x))


def walk_z(x, y):
    """可走面高度（平台、山路斜面线），不在可走面上返回 nan。"""
    q = np.array([[x, y]], float)
    for n in ('I',) + WALK_PLAT:
        p, z, _ = PLAT[n]
        if n == 'P' and inside(POND, q)[0]:
            continue
        if inside(p, q)[0]:
            for r in PATH.values():                            # 台阶头几级伸进平台里的，按台阶算
                u, o = r.near(q)
                if abs(o[0]) <= r.half and dist_end(r, q[0]) and r.in_flight(u, .1)[0] and z < r.z(u[0]) < z + .8:
                    return float(r.z(u[0]))
            return z
    for n, p in PATH.items():
        u, o = p.near(q)
        if abs(o[0]) <= p.half and dist_end(p, q[0]):
            return float(p.z(u[0]))
    return float('nan')


def dist_end(p, q):
    """不越过路两端。"""
    i = int(p.tree.query(q)[1])                                # 只在离端点最近时才比，盘山路中段会绕到端点平面外
    if i == 0:
        return (q - p.c[0]) @ p.t[0] > -.3
    return i < len(p.c) - 1 or (q - p.c[-1]) @ p.t[-1] < .3


def mesh(g, extra=()):
    """整块地面：带约束的三角剖分，按所在区域给高度和材质。"""
    rng = np.random.default_rng(5)
    V, E, idx = [], [], {}

    def vid(p):
        k = (round(float(p[0]), 3), round(float(p[1]), 3))
        if k not in idx:
            idx[k] = len(V)
            V.append(k)
        return idx[k]

    def loop(poly, step):
        n = len(poly)
        for a, b in zip(poly, np.roll(poly, -1, 0)):
            m = max(1, int(round(np.linalg.norm(b - a) / step)))
            q = [vid(a + (b - a) * t / m) for t in range(m + 1)]
            for i, j in zip(q[:-1], q[1:]):
                if i != j:
                    E.append((i, j))
    loop(np.array([(-R0, -R0), (R0, -R0), (R0, R0), (-R0, R0)]), 2.4)
    for n, p, z in FEAT:
        loop(np.clip(p, -R0, R0), .75 if n not in ('SW', 'SE', 'ES', 'EN') else 1.6)
    loop(POND, .75)
    for p in PATH.values():                                    # 台阶两端横着切一刀，挖掉台阶后不留豁口
        for a, d, h, n, z in p.fl:
            for u in (a, a + n * d):
                i, j = vid(p.at(u, p.half)), vid(p.at(u, -p.half))
                E.append((i, j))
    for p in extra:
        loop(np.asarray(p, float), .8)
    allp = np.concatenate([resample(np.concatenate([p, p[:1]]), .3) for _, p, _ in FEAT] + [POND])
    bt = cKDTree(allp)
    pts = []
    for step, lo, hi in ((.94, .5, 2.4), (1.75, 2.2, 7.), (3.1, 6.6, 99.)):
        a = np.arange(-R0 + step * .6, R0 - step * .4, step)
        q = np.stack(np.meshgrid(a, a), -1).reshape(-1, 2)
        q = q + (rng.random(q.shape) - .5) * step * .62
        q = q[(np.abs(q) < R0 - .35).all(1)]
        d = bt.query(q)[0]
        flat = np.zeros(len(q), bool)                          # 平地上只留够算遮蔽的点
        for _, pl, _ in FEAT:
            flat |= inside(pl, q)
        pts.append(q[(d > lo) & (d <= hi) & (~flat | (rng.random(len(q)) < (.42 if step < 1.2 else .7)))])
    for p in np.concatenate(pts):
        vid(p)
    r = delaunay_2d_cdt([Vector(v) for v in V], E, [], 0, 1e-4, False)
    P = np.array([(v.x, v.y) for v in r[0]])
    T = np.array([t for t in r[2] if len(t) == 3], int)
    c = P[T].mean(1)
    zone = np.full(len(T), -1)
    order = [n for n in PLAT if n not in ('I', 'P')] + ['I', 'P'] + list(PATH) + list(HOLES)
    names = {n: k for k, n in enumerate(order)}
    pond = inside(POND, c) & ~inside(ISLE, c)
    for n in reversed(order):
        poly = PLAT[n][0] if n in PLAT else HOLES[n] if n in HOLES else PATH[n].poly()
        zone[inside(poly, c)] = names[n]
    zone[pond] = -2
    xy = P[T]
    # 平台和路口之间夹着的细条不算山坡，并进旁边的面，不然会竖起一片土刺
    e = np.linalg.norm(xy - np.roll(xy, 1, 1), axis=2).max(1)
    d1, d2 = xy[:, 1] - xy[:, 0], xy[:, 2] - xy[:, 0]
    thin = (zone == -1) & (np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) / np.maximum(e, 1e-9) < .14)
    for t in np.where(thin)[0]:
        hit = []
        for o in ((.16, 0), (-.16, 0), (0, .16), (0, -.16)):
            k = [names[n] for n in order if n not in HOLES and n != 'P' and inside(PLAT[n][0] if n in PLAT else PATH[n].poly(), (c[t] + o)[None])[0]]
            hit += k[:1]
        if len(hit) >= 2:
            zone[t] = min(hit)
    z = np.zeros(T.shape)
    mats = np.full(len(T), 'moss', object)
    ter = zone == -1
    H = height(P[:, 0], P[:, 1])
    z[ter] = H[T][ter]
    keep = np.ones(len(T), bool)
    for n, k in names.items():
        s = zone == k
        if not s.any():
            continue
        if n in PLAT:
            z[s], mats[s] = PLAT[n][1], PLAT[n][2]
        elif n in HOLES:
            keep &= ~s
        else:
            p = PATH[n]
            u, o = p.near(xy[s].reshape(-1, 2))
            z[s] = p.z(u).reshape(-1, 3)
            uc, _ = p.near(c[s])
            f = p.in_flight(uc)
            mats[s] = 'dirt' if p.rough else 'gravel'
            idx_ = np.where(s)[0]
            keep[idx_[f]] = False
    # 池底：岸边陡降
    s = zone == -2
    dd = dist_poly(POND, xy[s].reshape(-1, 2)).reshape(-1, 3)
    di = dist_poly(ISLE, xy[s].reshape(-1, 2)).reshape(-1, 3)
    z[s] = BED - .25 * smooth(np.minimum(dd, di) / 3)
    mats[s] = 'dirt'
    Q = np.concatenate([xy, z[..., None]], -1)
    nn = np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0])
    flip = nn[:, 2] < 0
    Q[flip] = Q[flip][:, ::-1]
    # 坡面用平滑法线（只在坡面内部平均）
    N = unit(np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0]))
    # 岩壁：按顶点平均坡度分，再并掉零碎的三角，免得草石交界成锯齿
    vz = np.zeros(len(P))
    vc = np.zeros(len(P))
    np.add.at(vz, T[ter].ravel(), np.repeat(N[ter][:, 2], 3))
    np.add.at(vc, T[ter].ravel(), 1)
    vz = vz / np.maximum(vc, 1)
    steep = ter & (vz[T].mean(1) < .665) & (N[:, 2] < .76)
    side = {}
    for t in np.where(ter)[0]:
        for a, b in ((0, 1), (1, 2), (2, 0)):
            side.setdefault((min(T[t, a], T[t, b]), max(T[t, a], T[t, b])), []).append(t)
    nb = [[] for _ in range(len(T))]
    for v in side.values():
        if len(v) == 2:
            nb[v[0]].append(v[1])
            nb[v[1]].append(v[0])
    for _ in range(4):
        new = steep.copy()
        for t in np.where(ter)[0]:
            if len(nb[t]) >= 2:
                k = sum(steep[u] for u in nb[t])
                if k * 2 > len(nb[t]) and not steep[t]:
                    new[t] = True
                elif k <= len(nb[t]) - 2 and k < 2 and steep[t]:
                    new[t] = k == 1 and len(nb[t]) == 2
        steep = new
    mats[steep] = 'rock'
    g.cliff = Q[steep]
    g.cliff_edge = []                                          # (a, b, 岩壁一侧的中心, 草坡在上面吗)
    for (a, b), v in side.items():
        if len(v) == 2 and steep[v[0]] != steep[v[1]]:
            r_, m_ = (v[0], v[1]) if steep[v[0]] else (v[1], v[0])
            pa, pb = (np.array([*P[w], H[w]]) for w in (a, b))
            g.cliff_edge.append((pa, pb, Q[r_].mean(0), Q[m_].mean(0)[2] > Q[r_].mean(0)[2]))
    for m in ('moss', 'rock', 'dirt', 'gravel'):
        for cls in (ter, ~ter):
            s = keep & (mats == m) & cls
            if not s.any():
                continue
            q = Q[s]
            nr = np.repeat(N[s][:, None], 3, 1)
            if m == 'moss' and cls is ter:
                key = np.round(q.reshape(-1, 3) * 500).astype(int)
                _, iv = np.unique(key, axis=0, return_inverse=True)
                iv = iv.reshape(-1)
                acc = np.zeros((iv.max() + 1, 3))
                np.add.at(acc, iv, nr.reshape(-1, 3))
                nr = unit(acc)[iv].reshape(-1, 3, 3)
            x, y = q[..., 0], q[..., 1]
            shade = 1.0 - .13 * smooth((vnoise(x, y, .11, 4) - .45) * 3) if m == 'moss' else 1.
            if m == 'rock':                                    # 岩层：一道一道的明暗，贴图之外再给大块面分层
                shade = .93 + .07 * np.sin(q[..., 2] * 2.7 + 5 * vnoise(x, y, .16, 9))
            g.add(m, q, N=nr, ao=shade)
    seams(g, T, Q, P, keep, flip, zone, order)
    # 街区外沿裙边（北、西是山坡断面；南、东在 0.12 收平，只留薄裙）
    on = {}
    for a, b, tz in ((0, 1, z), (1, 2, z), (2, 0, z)):
        for ax in (0, 1):
            for sg in (-1, 1):
                m = (np.abs(xy[:, a, ax] - sg * R0) < 1e-3) & (np.abs(xy[:, b, ax] - sg * R0) < 1e-3) & keep
                for t in np.where(m)[0]:
                    p0, p1 = xy[t, a], xy[t, b]
                    on.setdefault((ax, sg), []).append((p0, p1, tz[t, a], tz[t, b]))
    for (ax, sg), L in on.items():
        q = []
        for p0, p1, z0, z1 in L:
            f = np.array([[*p0, z0], [*p1, z1], [*p1, -.6], [*p0, -.6]])
            n = np.cross(f[1] - f[0], f[2] - f[0])
            q.append(f if n[ax] * sg > 0 else f[::-1])
        g.add('rock', np.array(q), bake=False, ao=.8)
    set_land(Q[keep])
    return Q[keep], zone[keep], names


WALLED = ('A', 'C', 'SW', 'SE', 'ES', 'EN', 'E')               # 这几块高差大的边另砌石垣


def seams(g, T, Q, P, keep, flip, zone, order):
    """相邻两块地皮高低不接的地方竖一道土坎，挖掉的台阶和水沟两边往下包，免得从缝里看见天。"""
    T = T.copy()
    T[flip] = T[flip][:, ::-1]                                  # 与 Q 的点序一致
    side = {}
    for t, (a, b, c) in enumerate(T):
        for i, j in ((0, 1), (1, 2), (2, 0)):
            p, q = T[t, i], T[t, j]
            side.setdefault((min(p, q), max(p, q)), []).append((t, i if p < q else j, j if p < q else i))
    F, A = [], []
    for (p, q), v in side.items():
        if len(v) != 2:
            continue
        (s, i, j), (t, k, l) = v
        if not keep[s] and not keep[t]:
            continue
        if keep[s] and keep[t]:
            a0, a1, b0, b1 = Q[s, i, 2], Q[s, j, 2], Q[t, k, 2], Q[t, l, 2]
            if max(abs(a0 - b0), abs(a1 - b1)) < .022 or -2 in (zone[s], zone[t]):      # 池岸另有石头围着
                continue
            n = [order[z] for z in (zone[s], zone[t]) if z >= 0 and order[z] in WALLED]
            if n and min(abs(offs(n[0], *P[p])), abs(offs(n[0], *P[q]))) > .3:            # 石垣后面不用再垫
                continue
            lo = t if a0 + a1 > b0 + b1 else s
            h, d = ((a0, a1), (b0, b1)) if lo == t else ((b0, b1), (a0, a1))
            d = (min(d[0], h[0]) - .02, min(d[1], h[1]) - .02)
        else:
            lo = t if keep[s] else s
            h = (Q[s, i, 2], Q[s, j, 2]) if keep[s] else (Q[t, k, 2], Q[t, l, 2])
            d = (h[0] - .42, h[1] - .42)
        A_, B_ = P[p], P[q]
        f = [(*A_, d[0]), (*B_, d[1]), (*B_, h[1]), (*A_, h[0])]
        e = B_ - A_
        w = Q[lo].mean(0)[:2] - A_                              # 朝低的一侧
        F.append(f if e[0] * w[1] - e[1] * w[0] < 0 else f[::-1])
        A.append((.70, .70, .92, .92) if e[0] * w[1] - e[1] * w[0] < 0 else (.92, .92, .70, .70))
    g.add('dirt', np.array(F), ao=np.array(A), bake=False)
    g.log['补缝'] = len(F) * 2


LAND = [None]


def set_land(Q):
    from mathutils.bvhtree import BVHTree
    LAND[0] = BVHTree.FromPolygons(np.asarray(Q, float).reshape(-1, 3).tolist(), np.arange(len(Q) * 3).reshape(-1, 3).tolist())


def land(x, y, miss=None):
    """地面网格的真实高度。网格比公式稀，坡上两者能差半米，往坡上摆东西以网格为准。"""
    from mathutils import Vector
    X, Y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
    H = np.array(height(X, Y), float).reshape(X.shape) if miss is None else np.full(X.shape, float(miss))     # 台阶下面没有地皮
    out = np.empty(X.shape)
    for i in np.ndindex(X.shape):
        out[i] = H[i]
        for e in (0, .004, -.007):                             # 正好压在边上会漏，挪一丝再试
            h = LAND[0].ray_cast(Vector((X[i] + e, Y[i] + e * .7, 60.)), Vector((0, 0, -1)), 90.)[0]
            if h is not None:
                out[i] = h.z
                break
    return out


# ---------- 石垣 ----------
def wall(g, P, lo, hi, out, seed=0, course=.42, lean=.09, cap=True, mat='stone', gap=.012, wide=1.):
    """P 折线上的砌石墙，lo/hi 逐点上下沿，out 逐点朝外法线（平面）。"""
    rng = np.random.default_rng(seed)
    P, out = np.asarray(P, float), np.asarray(out, float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    L = s[-1]
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    top = hi.max()

    def pos(u, z, push):
        p = np.array([np.interp(u, s, P[:, 0]), np.interp(u, s, P[:, 1])])
        n = unit(np.array([np.interp(u, s, out[:, 0]), np.interp(u, s, out[:, 1])]))
        r = p + n * (push + lean * max(0, top - z))
        return np.array([r[0], r[1], z])
    # 从外侧看，u 增加方向在左还是右
    m = len(P) // 2
    d = P[min(m + 1, len(P) - 1)] - P[max(m - 1, 0)]
    right = (d[0] * out[m][1] - d[1] * out[m][0]) < 0      # out 在前进方向右侧
    z, faces = top, []
    ztest = lo.min() - .2
    ph, row, amp = rng.uniform(0, 6.28, (90, 2)), 0, .050 * min(1.3, course / .45)
    wz = lambda u, k: 0. if k == 0 else amp * (math.sin(u * 1.7 + ph[k, 0]) + .55 * math.sin(u * 4.1 + ph[k, 1]))
    while z > ztest:
        h = course * rng.uniform(.82, 1.22)
        u = -rng.random() * .7
        jt = jb = 0.                                        # 上一块右缝的歪斜，接给下一块的左缝
        row += 1
        while u < L - .05:
            w = rng.uniform(.5, 1.05) * (h / .42) ** .4 * wide
            a, b = max(0, u), min(L, u + w)
            if L - b < .22:
                b = L
            u = b if b == L else u + w
            if b - a < .1:
                continue
            um = (a + b) / 2
            lm, ha, hb = np.interp(um, s, lo), np.interp(a, s, hi), np.interp(b, s, hi)
            at, ab = jt, jb
            jt, jb = (0., 0.) if b == L else tuple(rng.uniform(-.075, .075, 2) * min(1.4, h / .42))
            if z < lm - .12 or z - h > max(ha, hb) - .06:
                continue
            ta, tb = min(z + wz(a, row - 1), ha + .02), min(z + wz(b, row - 1), hb + .02)
            za, zb = z - h + wz(a, row), z - h + wz(b, row)
            ta, tb = max(ta, za + .07), max(tb, zb + .07)
            ps = rng.uniform(.035, .075)
            g1, bv = gap, .035
            O = [pos(a + ab + g1, za + g1, 0), pos(b + jb - g1, zb + g1, 0), pos(b + jt - g1, tb - g1, 0), pos(a + at + g1, ta - g1, 0)]
            I = [pos(a + ab + g1 + bv, za + g1 + bv * .8, ps), pos(b + jb - g1 - bv, zb + g1 + bv * .8, ps), pos(b + jt - g1 - bv, tb - g1 - bv * .8, ps), pos(a + at + g1 + bv, ta - g1 - bv * .8, ps)]
            fs = [I] + [[O[k], O[(k + 1) % 4], I[(k + 1) % 4], I[k]] for k in (1, 2, 3)]      # 下棱朝地，省掉
            fs = np.array(fs)
            if not right:
                fs = fs[:, ::-1]
            g.add(mat, fs, ao=rng.uniform(.86, 1.))
        z -= h
    n = max(2, int(L / 1.2) + 1)
    us = np.linspace(0, L, n)
    back = []
    for a, b in zip(us[:-1], us[1:]):
        q = [pos(a, np.interp(a, s, lo) - .3, -.015), pos(b, np.interp(b, s, lo) - .3, -.015), pos(b, np.interp(b, s, hi) - .02, -.015), pos(a, np.interp(a, s, hi) - .02, -.015)]
        back.append(q if right else q[::-1])
    g.add(mat, np.array(back), ao=.6, bake=False)
    if cap:
        u = 0
        while u < L - .05:
            w = rng.uniform(1., 1.7)
            b = L if L - (u + w) < .6 else u + w
            p0, p1 = pos(u + .006, 0, 0)[:2], pos(b - .006, 0, 0)[:2]
            zt = (np.interp(u, s, hi) + np.interp(b, s, hi)) / 2 + rng.uniform(-.008, .008)
            n2 = unit(np.array([np.interp((u + b) / 2, s, out[:, 0]), np.interp((u + b) / 2, s, out[:, 1])]))
            t = unit(np.array([*(P[-1] - P[0]), 0])) if len(P) == 2 else unit(np.array([*(p1 - p0), 0]))
            q0 = np.array([np.interp((u + b) / 2, s, P[:, 0]), np.interp((u + b) / 2, s, P[:, 1])]) - n2 * .13
            R = np.stack([t, np.cross([0, 0, 1.], t), [0, 0, 1.]], 1)
            sec = np.array([(-.22, -.09), (.22, -.09), (.22, .05), (.195, .075), (-.195, .075), (-.22, .05)])
            Lh = (b - u - .012) / 2
            E = [np.array([q0[0], q0[1], zt + .055]) + sg * Lh * R[:, 0] + sec[:, :1] * R[:, 1] + sec[:, 1:] * R[:, 2] for sg in (-1, 1)]
            k = np.arange(1, 6)
            ao = rng.uniform(.9, 1)
            g.add(mat, np.stack([E[0][k], E[0][(k + 1) % 6], E[1][(k + 1) % 6], E[1][k]], 1), ao=ao)
            for e, f in ((0, 1), (1, 0)):
                g.add(mat, np.array([[E[e][0], E[e][1], E[e][2], E[e][5]], [E[e][5], E[e][2], E[e][3], E[e][4]]])[:, ::(-1 if e == 0 else 1)], ao=ao)
            u = b


def plat_walls(g):
    """平台边界上高差大的地方砌石垣。"""
    done = []
    for n in WALLED:
        poly, z, _ = PLAT[n]
        q, outn = outward(poly, .4)
        o = np.array([offs(n, *p) for p in q])
        o[beside(n, q, outn) | (np.abs(q) > R0 - .05).any(1)] = 0      # 开口、邻面、街区外沿不砌
        m = len(q)
        on = np.abs(o) > .22
        if on.all():
            starts = [0]
        else:
            starts = [i for i in range(m) if on[i] and not on[i - 1]]
        for st in starts:
            i, seg = st, []
            sg = np.sign(o[st])
            while on[i % m] and np.sign(o[i % m]) == sg and len(seg) < m:
                seg.append(i % m)
                i += 1
            if len(seg) < 3:
                continue
            P, O, D = q[seg], o[seg], outn[seg]
            if sg < 0:                                      # 平台高：墙朝外
                foot = height(P[:, 0] + D[:, 0] * .5, P[:, 1] + D[:, 1] * .5)
                wall(g, P, np.minimum(foot, z + O) - .15, np.full(len(P), z), D, seed=len(done) + 7, course=.58, wide=1.2)
            else:                                           # 坡面高：墙朝里
                wall(g, P, np.full(len(P), z), z + O, -D, seed=len(done) + 7, course=.45 if n in ('A', 'C') else .76, lean=.07, wide=1.2 if n in ('A', 'C') else 1.6)
            done.append((n, P, sg, O))
    return done


# ---------- 石阶 ----------
def stairs(g, p, half, seed=0):
    """整石台阶：每级 3–5 块，前沿倒角，块间留浅槽。"""
    rng = np.random.default_rng(seed)
    for u0, d, h, n, z0 in p.fl:
        for i in range(n):
            s, z = u0 + i * d, z0 + (i + 1) * h
            m = int(rng.integers(3, 6)) if half > 2.6 else int(rng.integers(2, 4))
            j = np.sort(np.concatenate([[-half], -half + 2 * half * (np.arange(1, m) + rng.uniform(-.22, .22, m - 1)) / m, [half]]))[::-1]
            f = []
            for a, b in zip(j[:-1], j[1:]):                 # a 左 b 右
                dz = rng.uniform(-.006, .004)
                zt, e, v = z + dz, .016, .007
                P = lambda u, o, zz: np.array([*p.at(u, o), zz])
                s1 = s + d + .03
                A, B = P(s + e, a - v, zt), P(s + e, b + v, zt)
                C, D = P(s1, b + v, zt), P(s1, a - v, zt)
                A2, B2 = P(s, a, zt - e), P(s, b, zt - e)
                A3, B3 = P(s, a, z - h - .02), P(s, b, z - h - .02)
                C2, D2 = P(s1, b, zt - .012), P(s1, a, zt - .012)
                q = np.array([[A, B, C, D], [A2, B2, B, A], [A3, B3, B2, A2], [B2, C2, C, B], [D2, A2, A, D]])
                g.add('stone', q, ao=rng.uniform(.9, 1.), b=rng.random())


def rough_steps(g, p, half, seed=0):
    """山路台阶：毛石压边，踏面是夯土。"""
    rng = np.random.default_rng(seed)
    for u0, d, h, n, z0 in p.fl:
        for i in range(n):
            s, z = u0 + i * d, z0 + (i + 1) * h
            m = int(rng.integers(2, 4))
            W = half + .12
            j = np.sort(np.concatenate([[-W], -W + 2 * W * (np.arange(1, m) + rng.uniform(-.25, .25, m - 1)) / m, [W]]))[::-1]
            for a, b in zip(j[:-1], j[1:]):
                q, e, dp = rng.uniform(-.03, .03, 2), .028, rng.uniform(.17, .24)
                zt = z + rng.uniform(-.008, .012)
                P = lambda u, o, zz: np.array([*p.at(u, o), zz])
                a1, b1 = a - .008, b + .008
                A, B = P(s + q[0] + e, a1 - e, zt), P(s + q[1] + e, b1 + e, zt)
                C, D = P(s + dp + .03, b1 + e, zt), P(s + dp + .03, a1 - e, zt)
                A2, B2, C2, D2 = P(s + q[0], a1, zt - e), P(s + q[1], b1, zt - e), P(s + dp + .06, b1, zt - e), P(s + dp + .06, a1, zt - e)
                A3, B3 = P(s + q[0], a1, z - h - .04), P(s + q[1], b1, z - h - .04)
                g.add('stone', np.array([[A, B, C, D], [A2, B2, B, A], [A3, B3, B2, A2], [B2, C2, C, B], [C2, D2, D, C], [D2, A2, A, D]]), ao=rng.uniform(.84, 1.))
            P = lambda u, o, zz: np.array([*p.at(u, o), zz])
            g.add('dirt', np.array([[P(s + .06, W, z - .035), P(s + .06, -W, z - .035), P(s + d + .06, -W, z - .012), P(s + d + .06, W, z - .012)]]))
            g.add('dirt', np.array([[P(s + .06, W, z - h - .06), P(s + .06, -W, z - h - .06), P(s + .06, -W, z - .035), P(s + .06, W, z - .035)]]), ao=.62)   # 石缝后面的土


def ears(g, p, half, seed=0, w=.42):
    """石阶两侧的垂带石和排水沟、外沿石。"""
    rng = np.random.default_rng(seed)
    u0, d, h, n, z0 = p.fl[0]
    L = n * d
    for sg in (1, -1):
        us = np.linspace(0, L, 9)
        for a, b in zip(us[:-1], us[1:]):
            z = lambda u: z0 + h + (u - u0) * h / d
            pts = []
            for u in (a + .006, b - .006):
                o0, o1 = sg * half, sg * (half + w)
                pts.append([np.array([*p.at(u, o0), z(u) - .3]), np.array([*p.at(u, o0), z(u) + .13]), np.array([*p.at(u, o0 + sg * .03), z(u) + .16]),
                            np.array([*p.at(u, o1 - sg * .03), z(u) + .16]), np.array([*p.at(u, o1), z(u) + .13]), np.array([*p.at(u, o1), z(u) - .45])])
            G = np.array(pts)
            g.grid('stone', G, su=False, sv=False, flip=sg < 0, ao=rng.uniform(.9, 1))
        # 沟：内壁 / 沟底水 / 外沿
        us = np.linspace(-.1, L, 11)
        rows = []
        for u in us:
            z = z0 + max(0, (u - u0)) * h / d + .02
            c0, c1, c2 = sg * (half + w), sg * (half + w + .3), sg * (half + w + .52)
            rows.append([np.array([*p.at(u, c0), z - .28]), np.array([*p.at(u, c1), z - .28]), np.array([*p.at(u, c1), z + .11]), np.array([*p.at(u, c1 + sg * .025), z + .135]),
                         np.array([*p.at(u, c2), z + .135]), np.array([*p.at(u, c2 + sg * .2), z - .16])])
        g.grid('stone', np.array(rows), su=False, sv=False, flip=sg < 0, ao=.92)
        # 上下望柱
        for u, zz in ((-.24, z0), (L + .22, z0 + n * h)):
            c = p.at(u, sg * (half + w / 2))
            g.box('stone', (c[0], c[1], zz + .4), (.5, .5, .8), bev=.03, skip='zZ')
            g.box('stone', (c[0], c[1], zz + .85), (.6, .6, .12), bev=.03)
            with g.at(c[0], c[1], zz + .91):
                g.lathe('stone', [(.2, 0), (.24, .08), (.2, .2), (.09, .29), (0, .32)], 8)
            g.sbox(c[0], c[1], .56, .56, zz - .3, zz + 1.2, tag='newel')


def curbs(g, p, half, w=.3, up=.12, seed=0):
    """台阶路两侧的低边石（顺斜面线，一段段）。"""
    rng = np.random.default_rng(seed)
    for sg in (1, -1):
        us = np.linspace(-.02, p.L + .02, max(3, int(p.L / 1.05)))
        for a, b in zip(us[:-1], us[1:]):
            k = up + rng.uniform(-.02, .03)
            G = []
            for u in (a + .008, (a + b) / 2, b - .008):
                z, o0, o1 = float(p.z(np.clip(u, 0, p.L))) + .06, sg * half, sg * (half + w)
                Q = lambda o, zz: np.array([*p.at(u, o), zz])
                G.append([Q(o0, z - .4), Q(o0, z + k - .025), Q(o0 + sg * .025, z + k), Q(o1 - sg * .03, z + k), Q(o1, z + k - .03), Q(o1 + sg * .12, z - .3)])
            g.grid('stone', np.array(G), su=False, sv=False, flip=sg < 0, ao=rng.uniform(.88, 1))


def pond(g):
    """水面、池岸和岛岸的石沿。"""
    p = resample(np.concatenate([POND, POND[:1]]), .9)[:-1]
    g.poly('water', np.column_stack([kit.ccw(p), np.full(len(p), WATER)]), bake=False)
    for poly, inward in ((POND, True), (ISLE, False)):
        q, o = outward(poly, .7)
        c = np.concatenate([q, q[:1]])
        n = np.concatenate([o, o[:1]]) * (-1 if inward else 1)      # 石沿朝水
        G = np.stack([np.column_stack([c + n * k, np.full(len(c), z)]) for k, z in ((-.02, ZP - .02), (.05, ZP - .06), (.02, BED - .05))], 1)
        g.grid('rock', G, su=True, sv=False, flip=not inward, ao=np.broadcast_to([.9, .85, .55], (len(c), 3)).copy())


def shore(g, poly, inward, avoid, seed=0, gap=.16):
    """池岸石：大小不一的平顶石和圆石挨着排，探出水面，不是一圈水泥沿。avoid = [(x, y, r)]"""
    rng = np.random.default_rng(seed)
    q, o = outward(poly, .25)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.concatenate([q, q[:1]]), axis=0), axis=1))])
    qq, oo = np.concatenate([q, q[:1]]), np.concatenate([o, o[:1]]) * (-1 if inward else 1)
    at = lambda s: (np.array([np.interp(s, L, qq[:, 0]), np.interp(s, L, qq[:, 1])]), unit(np.array([np.interp(s, L, oo[:, 0]), np.interp(s, L, oo[:, 1])])))
    s, i = .2, 0
    while s < L[-1] - .5:
        w = rng.choice([.42, .62, .85, 1.1], p=[.25, .33, .27, .15]) * rng.uniform(.9, 1.1)
        c, n = at(s + w / 2)
        s += w + (.03 if rng.random() > gap else rng.uniform(.5, 1.3))
        i += 1
        if any((c[0] - a) ** 2 + (c[1] - b) ** 2 < r * r for a, b, r in avoid):
            continue
        t = np.array([-n[1], n[0]])
        if rng.random() < .68:                                  # 平顶石
            m = int(rng.integers(6, 9))
            th = (np.arange(m) + rng.uniform(-.22, .22, m)) * 2 * np.pi / m
            d = rng.uniform(.26, .42)
            pl = c + n * rng.uniform(-.06, .08) + np.outer(np.cos(th) * w / 2 * rng.uniform(.92, 1.06, m), t) + np.outer(np.sin(th) * d * rng.uniform(.9, 1.08, m), n)
            g.slab('rock', pl, WATER - .25, ZP + rng.uniform(.03, .17), bev=.05, ao=rng.uniform(.9, 1.))
        else:
            g.rock((*(c + n * .06), ZP - .22), (w * .56, .36, rng.uniform(.28, .5)), 7000 + seed * 100 + i, 1, .35, sink=.2, rot=math.degrees(math.atan2(t[1], t[0])))


def ditch(g, a, b, z, side, w=.6):
    """平地排水沟：a→b，side = 沟在线的哪侧（1 左 -1 右）。"""
    a, b = np.array(a, float), np.array(b, float)
    L = np.linalg.norm(b - a)
    t = (b - a) / L
    n = np.array([-t[1], t[0]]) * side
    us = np.linspace(0, L, max(2, int(L / 1.1)))
    P = lambda u, o, zz: np.array([*(a + t * u + n * o), zz])
    for u0, u1 in zip(us[:-1], us[1:]):
        rows = [[P(u, 0, z - .02), P(u, 0, z + .04), P(u, .13, z + .04), P(u, .15, z + .02), P(u, .15, z - .26), P(u, w - .15, z - .26), P(u, w - .15, z + .02), P(u, w - .13, z + .04), P(u, w, z + .04), P(u, w, z - .05)] for u in (u0 + .005, u1 - .005)]
        g.grid('stone', np.array(rows), su=False, sv=False, flip=side < 0)
    g.grid('water', np.array([[P(0, .15, z - .17), P(0, w - .15, z - .17)], [P(L, .15, z - .17), P(L, w - .15, z - .17)]]), flip=side < 0, bake=False)
    for u in np.arange(2.2, L - 1, 4.4):                    # 石盖板
        c = a + t * u + n * w / 2
        R = np.stack([np.array([*t, 0]), np.array([*n, 0]) * side, [0, 0, 1.]], 1)
        g.box('stone', (c[0], c[1], z + .06), (.8, w + .02, .09), bev=.02, skip='z', R=R)


# ---------- 铺石 ----------
def pave(g, x0, x1, y0, y1, z, seed=0, long='y', sz=(.75, 1.25), row=(.6, .85), kerb=True, lift=.035):
    """条石路：按排错缝，底下垫一层暗色缝底。long = 行进方向。"""
    rng = np.random.default_rng(seed)
    if long == 'x':
        with g.at(0, 0, 0, -90):
            return pave(g, -y1, -y0, x0, x1, z, seed, 'y', sz, row, kerb, lift)
    g.quad('stone', (x0, y0, z + .006), (x1, y0, z + .006), (x1, y1, z + .006), (x0, y1, z + .006), ao=.62, bake=False)
    k = .22 if kerb else 0
    y = y0
    while y < y1 - .02:
        h = rng.uniform(*row)
        ye = y1 if y1 - (y + h) < .35 else y + h
        x = x0 + k
        off = rng.random() * .5
        first = True
        while x < x1 - k - .02:
            w = rng.uniform(*sz) * (1 - off if first else 1)
            first = False
            xe = x1 - k if x1 - k - (x + w) < .4 else x + w
            j = .009
            g.slab('stone', [(x + j, y + j), (xe - j, y + j), (xe - j, ye - j), (x + j, ye - j)], z, z + lift + rng.uniform(-.006, .008), bev=.014, sides=False, ao=rng.uniform(.88, 1.))
            x = xe
        y = ye
    if kerb:
        for a, b in ((x0, x0 + k), (x1 - k, x1)):
            y = y0
            while y < y1 - .02:
                ye = y1 if y1 - (y + 1.2) < .5 else y + rng.uniform(1., 1.5)
                g.slab('stone', [(a, y + .006), (b, y + .006), (b, ye - .006), (a, ye - .006)], z, z + lift + .035, bev=.02, ao=rng.uniform(.9, 1.))
                y = ye


def crazy(g, poly, z, seed=0, size=.62, lift=.035, drop=0., avoid=()):
    """乱石铺：不规则石片。drop = 随机缺几块（露出底下的地）。"""
    rng = np.random.default_rng(seed)
    p = kit.ccw(poly)
    lo, hi = p.min(0) - size, p.max(0) + size
    a = np.stack(np.meshgrid(np.arange(lo[0], hi[0], size), np.arange(lo[1], hi[1], size * .9)), -1)
    a[1::2, :, 0] += size / 2
    a = a.reshape(-1, 2) + (rng.random((a.size // 2, 2)) - .5) * size * .55
    v = Voronoi(a)
    for i, r in enumerate(v.point_region):
        reg = v.regions[r]
        if not reg or -1 in reg or rng.random() < drop:
            continue
        q = v.vertices[reg]
        if not (inside(p, q).all() and np.linalg.norm(q - a[i], axis=1).max() < size * 1.3):
            continue
        if any(inside(o, a[i:i + 1])[0] for o in avoid):
            continue
        q = kit.ccw(q)
        e = np.linalg.norm(np.roll(q, -1, 0) - q, axis=1)
        q = q[e > .07]
        if len(q) < 3:
            continue
        g.slab('stone', inset(q, .02), z, z + lift + rng.uniform(-.006, .01), bev=.022, sides=False, ao=rng.uniform(.86, 1.))


def steppers(g, pts, z, seed=0, r=(.26, .36), lift=.05, mat='stone'):
    """飞石：单块踏石。"""
    rng = np.random.default_rng(seed)
    for x, y in pts:
        n = int(rng.integers(6, 9))
        a = np.sort(np.arange(n) / n * 6.283 + rng.uniform(-.25, .25, n))
        R = rng.uniform(*r)
        q = np.stack([x + np.cos(a) * R * rng.uniform(.86, 1.12, n), y + np.sin(a) * R * rng.uniform(.8, 1.05, n)], 1)
        g.slab(mat, q, z - .06, z + lift, bev=.03, ao=rng.uniform(.9, 1))


def cliff_grass(g, seed=4):
    """草坡和岩壁交界处：草从边上翻过来、垂下去，盖住三角面的折线。"""
    rng = np.random.default_rng(seed)
    V, UV, N, A = [], [], [], []
    u0, v0, u1, v1 = kit.RECTS['leaf:fringe']
    h0, h1, h2, h3 = kit.RECTS['leaf:hang']
    for a, b, c, up in g.cliff_edge:
        L = np.linalg.norm(b - a)
        t = (b - a) / max(L, 1e-6)
        d = c - (a + b) / 2
        d = unit(d - t * (d @ t))                              # 沿岩面离开草坡的方向
        nn = unit(np.cross(t, d))
        nn = nn if nn[2] > 0 or (abs(nn[2]) < .1 and nn[:2] @ (c - a)[:2] > 0) else -nn
        for k in range(2 if L > 1.7 else 1):
            m = 2 if L > 1.7 else 1
            p, q = a + (b - a) * k / m - t * .10, a + (b - a) * (k + 1) / m + t * .10
            h = rng.uniform(.34, .56) if up else rng.uniform(.24, .40)
            o = nn * .05
            w = d * h + nn * rng.uniform(.0, .10)
            r = -d * .10 + nn * .03
            f = rng.random() < .5
            V.append([p + r + o, q + r + o, q + w + o, p + w + o])
            UV.append([(u1, v0), (u0, v0), (u0, v1), (u1, v1)] if f else [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
            N.append(unit(nn * .4 + (0, 0, .8)))
            A.append(rng.uniform(.86, 1.))
        if up and rng.random() < .34:                          # 岩顶垂下的藤
            k = rng.random()
            m, w, h = a + (b - a) * k, rng.uniform(.32, .52), rng.uniform(.75, 1.5)
            o = nn * .11
            tt = unit(t * (1, 1, .2))
            V.append([m - tt * w + d * h + o, m + tt * w + d * h + o, m + tt * w - d * .08 + o, m - tt * w - d * .08 + o])
            UV.append([(h0, h1), (h2, h1), (h2, h3), (h0, h3)])
            N.append(unit(nn * .7 + (0, 0, .5)))
            A.append(rng.uniform(.84, .98))
    if V:
        A = np.array(A)[:, None]
        g.add('leaf', np.array(V), UV=np.array(UV), N=np.repeat(np.array(N)[:, None], 4, 1), ao=np.concatenate([A * .86, A * .86, A, A], 1), sway=np.broadcast_to([0, 0, .15, .15], (len(V), 4)), bake=False)


def fringe(g, seed=3):
    """草边：坡面与路、平台交界处的一圈草，盖住硬接缝。"""
    rng = np.random.default_rng(seed)
    P, R, U, N, A = [], [], [], [], []
    rects = kit.RECTS['leaf:fringe']
    for n, poly, z in FEAT:
        if n in ('SW', 'SE', 'ES', 'EN', 'dW', 'dE', 'I', 'F1', 'F3', 'L'):
            continue
        q = resample(np.concatenate([poly, poly[:1]]), .95)
        for a, b in zip(q[:-1], q[1:]):
            m = (a + b) / 2
            t = unit(b - a)
            o = np.array([t[1], -t[0]]) * (1 if kit.area2(poly) > 0 else -1)     # 朝外
            e = m + o * .12
            if any(inside(pl, (m + o * .3)[None])[0] for k, pl, _ in FEAT if k != n) or inside(POND, (m + o * .25)[None])[0] or (np.abs(m) > R0 - .3).any():
                continue
            if n in PLAT and abs(offs(n, *m)) > .3:
                continue
            h0, h1 = height(a[0] + o[0] * .12, a[1] + o[1] * .12), height(b[0] + o[0] * .12, b[1] + o[1] * .12)
            hh = rng.uniform(.09, .15)
            zz = (float(h0) + float(h1)) / 2 - .02
            P.append([*e, zz + hh])
            R.append([*(b - a) * .55, (float(h1) - float(h0)) / 2])
            U.append([*(-o * rng.uniform(.01, .07)), hh])
            N.append([*(-o * .35), .94])
            A.append(rng.uniform(.86, 1))
    P, R, U, N = map(np.array, (P, R, U, N))
    m = len(P)
    flip = rng.random(m) < .5
    u0, v0, u1, v1 = rects
    uv = np.broadcast_to(np.array([(u0, v0), (u1, v0), (u1, v1), (u0, v1)]), (m, 4, 2)).copy()
    uv[flip] = uv[flip][:, [1, 0, 3, 2]]
    V = np.stack([P - R - U, P + R - U, P + R + U, P - R + U], 1)
    g.add('leaf', V, UV=uv, N=np.repeat(unit(N)[:, None], 4, 1), ao=np.repeat(np.array(A)[:, None], 4, 1) * [[.8, .8, 1, 1]], sway=np.broadcast_to([0, 0, .35, .35], (m, 4)), bake=False)


setup()
