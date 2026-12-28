# -*- coding: utf-8 -*-
"""几何内核：二维曲线、带浮雕的参数曲面蒙皮、倒角基本体、三角面汤。

车身是解析曲面：s 绕车半圈（车头正中 → 车头转角 → 侧面 → 车尾转角 → 车尾正中），v 从裙边往上
再翻过肩线。门缝、窗框、车灯、轮拱都是 (s, v) 平面上的多边形，一次带约束的三角化后抬到曲面上。
法线由曲面求导得到，不受三角划分影响，所以门缝和窗框再密，车漆的明暗也不会起皱。

坐标：Blender 米制，车头朝 -Y，车的左侧是 +X，上是 +Z，地面 z=0。
"""
import math

import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

TAU = math.tau


def arr(x):
    return np.asarray(x, dtype=float)


def unit(v):
    v = arr(v)
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    return v / np.maximum(n, 1e-12)


def lerp(a, b, t):
    return a + (b - a) * t


def cross2(a, b):
    return a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]


def smooth01(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ 二维曲线

ERR = .0024      # 圆角弦高误差（米），决定小圆角分几段


def arc_step(r):
    """半径 r 的圆角每段转多少度：误差不超过 ERR，限制在 15°–50°。"""
    return max(15., min(50., 2 * math.degrees(math.acos(max(-1., 1 - ERR / max(r, 1e-6))))))


def fillet(pts, closed=True, step=None):
    """折线倒圆。每个控制点 (x, y[, r[, 段数]])，r 是圆角半径；step 是每段角度，缺省按半径自适应。返回加密后的折线。"""
    n = len(pts)
    out = []
    for i, p in enumerate(pts):
        r = p[2] if len(p) > 2 else 0.0
        c = arr(p[:2])
        if r <= 0 or (not closed and i in (0, n - 1)):
            out.append(c)
            continue
        u = arr(pts[(i - 1) % n][:2]) - c
        w = arr(pts[(i + 1) % n][:2]) - c
        lu, lw = np.linalg.norm(u), np.linalg.norm(w)
        if lu < 1e-9 or lw < 1e-9:
            out.append(c)
            continue
        u, w = u / lu, w / lw
        ang = math.acos(max(-1.0, min(1.0, float(u @ w))))
        if math.pi - ang < 2e-3 or ang < 1e-3:
            out.append(c)
            continue
        t = min(r / math.tan(ang / 2), .495 * lu, .495 * lw)
        r = t * math.tan(ang / 2)
        ctr = c + unit(u + w) * (r / math.sin(ang / 2))
        a0 = math.atan2(*(c + u * t - ctr)[::-1])
        a1 = math.atan2(*(c + w * t - ctr)[::-1])
        da = (a1 - a0 + math.pi) % TAU - math.pi
        k = int(p[3]) if len(p) > 3 else max(1, math.ceil(abs(da) / math.radians(step or arc_step(r)) - 1e-6))
        for j in range(k + 1):
            a = a0 + da * j / k
            out.append(ctr + r * arr([math.cos(a), math.sin(a)]))
    return dedupe(arr(out), closed)


def dedupe(p, closed=True, eps=1e-6):
    keep = [0]
    for i in range(1, len(p)):
        if np.linalg.norm(p[i] - p[keep[-1]]) > eps:
            keep.append(i)
    if closed and len(keep) > 1 and np.linalg.norm(p[keep[0]] - p[keep[-1]]) <= eps:
        keep.pop()
    return p[keep]


def area2(p):
    x, y = p[:, 0], p[:, 1]
    return float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)) / 2


def offset_poly(p, d, closed=True):
    """沿左法线平移 d（逆时针多边形时正值是往里缩）。"""
    p = arr(p)[:, :2]
    if closed:
        a, b = np.roll(p, 1, 0), np.roll(p, -1, 0)
    else:
        a = np.vstack([2 * p[0] - p[1], p[:-1]])
        b = np.vstack([p[1:], 2 * p[-1] - p[-2]])
    t0, t1 = unit(p - a), unit(b - p)
    n0 = np.stack([-t0[:, 1], t0[:, 0]], 1)
    n1 = np.stack([-t1[:, 1], t1[:, 0]], 1)
    m = unit(n0 + n1)
    k = 1 / np.maximum((m * n0).sum(1), .3)
    return p + m * (arr(d) * k)[:, None]


def inset(ctrl, d, rmin=.003):
    """控制多边形整体内缩 d，圆角半径跟着减小；ctrl 要逆时针。"""
    q = offset_poly([c[:2] for c in ctrl], d)
    return [(x, y, max((c[2] if len(c) > 2 else 0) - d, rmin if len(c) > 2 and c[2] > 0 else 0))
            for (x, y), c in zip(q, ctrl)]


def strip(p, hw, closed=False):
    """折线加宽成条带多边形（半宽 hw，可以逐点给）。"""
    p = arr(p)
    hw = np.broadcast_to(arr(hw), (len(p),))
    return np.vstack([offset_poly(p, hw, closed), offset_poly(p, -hw, closed)[::-1]])


def rrect(cx, cy, w, h, r):
    """圆角矩形的控制点，逆时针。"""
    a, b = w / 2, h / 2
    return [(cx - a, cy - b, r), (cx + a, cy - b, r), (cx + a, cy + b, r), (cx - a, cy + b, r)]


def circle(cx, cy, r, n=24, ry=None, a0=0.0):
    a = np.linspace(0, TAU, n, endpoint=False) + a0
    return np.stack([cx + r * np.cos(a), cy + (ry or r) * np.sin(a)], 1)


def spline(pts, n=8, closed=False):
    """过点的 Catmull-Rom 曲线（向心参数），每段 n 份。"""
    p = arr(pts)
    m = len(p)
    out = []
    for i in range(m if closed else m - 1):
        p1, p2 = p[i], p[(i + 1) % m]
        p0 = p[(i - 1) % m] if closed or i > 0 else 2 * p1 - p2
        p3 = p[(i + 2) % m] if closed or i < m - 2 else 2 * p2 - p1
        t0 = 0.0
        t1 = t0 + math.sqrt(max(np.linalg.norm(p1 - p0), 1e-9))
        t2 = t1 + math.sqrt(max(np.linalg.norm(p2 - p1), 1e-9))
        t3 = t2 + math.sqrt(max(np.linalg.norm(p3 - p2), 1e-9))
        for t in np.linspace(t1, t2, n, endpoint=False):
            a1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1
            a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
            a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
            b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2
            b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3
            out.append((t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2)
    if not closed:
        out.append(p[-1])
    return arr(out)


def curve(*pts, step=4.0):
    """单值曲线函数 y = f(x)：控制点 (x, y[, r])，r 是拐角圆角；两端外延为常数。"""
    q = fillet([tuple(p) for p in pts], closed=False, step=step)
    x, y = q[:, 0], q[:, 1]
    assert np.all(np.diff(x) > -1e-9), ('曲线必须单值', pts)
    return lambda t: np.interp(t, x, y)


def flow(*pts):
    """过点的光滑单值曲线（PCHIP），用在车顶、引擎盖的中线。"""
    from scipy.interpolate import PchipInterpolator
    p = arr(pts)
    f = PchipInterpolator(p[:, 0], p[:, 1], extrapolate=False)
    lo, hi = p[0], p[-1]

    xs = np.linspace(lo[0], hi[0], 1201)
    ys = f(xs)
    return lambda t: np.interp(t, xs, ys)


def pieces(*segs):
    """分段光滑的单值曲线：每段一组点（段内 PCHIP），段与段之间是折棱。"""
    fs = [flow(*g) for g in segs]
    br = [g[0][0] for g in segs[1:]]

    def f(t):
        t = arr(t)
        k = np.searchsorted(br, t, side='right')
        out = np.empty(t.shape)
        for i, g in enumerate(fs):
            m = k == i
            if m.any():
                out[m] = g(t[m])
        return out
    return f


def inside(poly, q):
    """点是否在多边形里（向量化射线法）。"""
    poly, q = arr(poly), arr(q)
    px, py = poly[:, 0], poly[:, 1]
    qx, qy = np.roll(px, -1), np.roll(py, -1)
    out = np.zeros(len(q), bool)
    for i in range(0, len(q), 4096):
        x, y = q[i:i + 4096, 0][:, None], q[i:i + 4096, 1][:, None]
        c = (py[None] > y) != (qy[None] > y)
        with np.errstate(divide='ignore', invalid='ignore'):
            xi = (qx - px) * (y - py) / (qy - py) + px
        out[i:i + 4096] = ((x < xi) & c).sum(1) % 2 == 1
    return out


def dist_poly(pl, q, closed=True):
    """点到折线的距离（向量化）。"""
    pl, q = arr(pl), arr(q)
    a = pl if closed else pl[:-1]
    b = np.roll(pl, -1, 0) if closed else pl[1:]
    d = b - a
    dd = np.maximum((d * d).sum(1), 1e-18)
    out = np.empty(len(q))
    for i in range(0, len(q), 2048):
        w = q[i:i + 2048, None] - a[None]
        t = np.clip((w * d[None]).sum(2) / dd, 0, 1)
        r = w - t[..., None] * d[None]
        out[i:i + 2048] = np.sqrt((r * r).sum(2).min(1))
    return out


def tri_poly(outer, holes=()):
    """多边形（可带洞）三角化，返回 (点, 逆时针三角)。"""
    V, E = [], []
    for q in (outer, *holes):
        i0, n = len(V), len(q)
        V += [Vector((float(a), float(b))) for a, b in arr(q)[:, :2]]
        E += [(i0 + i, i0 + (i + 1) % n) for i in range(n)]
    v, _, f, ov, _, _ = delaunay_2d_cdt(V, E, [], 0, 1e-6, True)
    src = np.vstack([arr(q)[:, :2] for q in (outer, *holes)])
    vv = arr([src[o[0]] if o else tuple(p) for p, o in zip(v, ov)])
    t = np.array(f, int).reshape(-1, 3)
    c = vv[t].mean(1)
    ok = inside(outer, c)
    for h in holes:
        ok &= ~inside(h, c)
    t = t[ok]
    a = vv[t]
    ar = cross2(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])
    t[ar < 0] = t[ar < 0][:, ::-1]
    return vv, t[np.abs(ar) > 1e-12]


# ------------------------------------------------------------------ 三角面汤

class Soup:
    """一堆三角面；每块 = 位置 (n,3,3)、法线 (n,3,3)、材质名、UV (n,3,2，缺省为 nan)、随机数 B (n)、是否小件。"""

    def __init__(self, *parts):
        self.c = []
        self.join(*parts)

    def add(self, P, N, mat, uv=None, b=0.0):
        P = arr(P).reshape(-1, 3, 3)
        n = len(P)
        if not n:
            return self
        N = arr(N)
        if N.ndim == 1:
            N = np.broadcast_to(N, (n, 3, 3))
        elif N.ndim == 2:
            N = np.repeat(N[:, None], 3, 1)
        uv = np.full((n, 3, 2), np.nan) if uv is None else arr(uv).reshape(n, 3, 2)
        self.c.append([P.copy(), unit(N.reshape(n, 3, 3)), mat, uv.copy(), np.broadcast_to(arr(b), (n,)).copy(), False])
        return self

    def quads(self, P, N, mat, uv=None, b=0.0):
        """四边形 (n,4,3)，逆时针；沿较短的对角线切开。"""
        P = arr(P).reshape(-1, 4, 3)
        n = len(P)
        N = arr(N)
        if N.ndim == 1:
            N = np.broadcast_to(N, (n, 4, 3))
        elif N.ndim == 2:
            N = np.repeat(N[:, None], 4, 1)
        a = np.linalg.norm(P[:, 0] - P[:, 2], axis=1) <= np.linalg.norm(P[:, 1] - P[:, 3], axis=1) + 1e-9
        k = np.where(a[:, None], [[0, 1, 2, 0, 2, 3]], [[0, 1, 3, 1, 2, 3]])
        i = np.arange(n)[:, None]
        b = np.repeat(np.broadcast_to(arr(b), (n,)), 2)
        U = None if uv is None else arr(uv).reshape(n, 4, 2)[i, k].reshape(-1, 3, 2)
        return self.add(P[i, k].reshape(-1, 3, 3), N[i, k].reshape(-1, 3, 3), mat, U, b).clean()

    def clean(self):
        """去掉最后一块里退化的三角。"""
        P, N, m, uv, b, s = self.c[-1]
        ok = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) > 1e-10
        self.c[-1] = [P[ok], N[ok], m, uv[ok], b[ok], s]
        return self

    def join(self, *others):
        for o in others:
            if o is not None:
                self.c += [[P.copy(), N.copy(), m, uv.copy(), b.copy(), s] for P, N, m, uv, b, s in o.c]
        return self

    def __iadd__(self, o):
        return self.join(o)

    def __add__(self, o):
        return Soup(self, o)

    def xf(self, M):
        """按矩阵变换，返回新的；镜像时自动翻绕向。"""
        M = arr(M)
        R, t = (M[:3, :3], M[:3, 3]) if M.shape == (4, 4) else (M, np.zeros(3))
        nm = np.linalg.inv(R).T
        flip = np.linalg.det(R) < 0
        o = Soup()
        for P, N, m, uv, b, s in self.c:
            P2, N2, U2 = P @ R.T + t, unit(N @ nm.T), uv
            if flip:
                P2, N2, U2 = P2[:, ::-1], N2[:, ::-1], U2[:, ::-1]
            o.c.append([P2.copy(), N2.copy(), m, U2.copy(), b.copy(), s])
        return o

    def move(self, x=0.0, y=0.0, z=0.0):
        M = np.eye(4)
        M[:3, 3] = (x, y, z)
        return self.xf(M)

    def rot(self, axis, deg):
        return self.xf(rot(axis, deg))

    def scale(self, x, y=None, z=None):
        return self.xf(np.diag([x, x if y is None else y, x if z is None else z]))

    def mirror(self, axis='x'):
        return self.scale(*[-1 if a == axis else 1 for a in 'xyz'])

    def at(self, o, x, y, z=None):
        """局部坐标 → 以 o 为原点、x/y/z 为三轴（z 缺省为 x×y）。"""
        x = unit(x)
        z = unit(np.cross(x, y)) if z is None else unit(z)
        y = np.cross(z, x)
        M = np.eye(4)
        M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, z, o
        return self.xf(M)

    def paint(self, mat, only=None):
        """换材质（only 限定原来的材质名）。"""
        for c in self.c:
            if only is None or c[2] == only:
                c[2] = mat
        return self

    def small(self, on=True):
        """标成小件：不参与大面的遮蔽计算。"""
        for c in self.c:
            c[5] = on
        return self

    def seed(self, b):
        for c in self.c:
            c[4][:] = b
        return self

    def project(self, f, only=None):
        """用 f(P, N) -> uv 重新给 UV。"""
        for c in self.c:
            if only is None or c[2] == only:
                c[3] = arr(f(c[0], c[1])).reshape(-1, 3, 2)
        return self

    @property
    def tris(self):
        return sum(len(c[0]) for c in self.c)

    def bounds(self):
        P = np.concatenate([c[0].reshape(-1, 3) for c in self.c])
        return P.min(0), P.max(0)


def rot(axis, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    if isinstance(axis, str):
        axis = {'x': (1, 0, 0), 'y': (0, 1, 0), 'z': (0, 0, 1)}[axis]
    x, y, z = unit(axis)
    return arr([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s],
                [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s],
                [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])


def facen(P):
    P = arr(P).reshape(-1, 3, 3)
    return unit(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]))


def soften(P, deg=38.0):
    """按夹角阈值平滑：同一位置、夹角小于阈值的面平均法线（按面积加权）。"""
    P = arr(P).reshape(-1, 3, 3)
    raw = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    fn = unit(raw)
    key = np.round(P.reshape(-1, 3), 5)
    _, inv = np.unique(key, axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    order = np.argsort(inv, kind='stable')
    N = np.empty((len(P) * 3, 3))
    lim = math.cos(math.radians(deg))
    i = 0
    while i < len(order):
        j = i
        while j < len(order) and inv[order[j]] == inv[order[i]]:
            j += 1
        g = order[i:j]
        f = g // 3
        ok = fn[f] @ fn[f].T > lim
        N[g] = ok.astype(float) @ raw[f]
        i = j
    return unit(N).reshape(-1, 3, 3)


# ------------------------------------------------------------------ 基本体

def rbox(sx, sy, sz, r=.02, mat='@trim', seg=1, uv=None, b=0.0, skip=''):
    """圆角长方体，中心在原点。seg=0 直角，1 一段倒角（44 面，法线渐变），2+ 圆角。
    skip 里写不要的面，如 '-z'（贴着别的东西、看不见），四壁会一直延伸到那一面。"""
    h = arr([sx, sy, sz]) / 2
    s = Soup()
    drop = {(('xyz'.index(k[1])), 1 if k[0] == '+' else -1) for k in skip.split()}
    if seg == 0 or r <= 0:
        P, N = [], []
        for a in range(3):
            c, d = (a + 1) % 3, (a + 2) % 3
            for g in (1, -1):
                if (a, g) in drop:
                    continue
                q = []
                for u, w in ((-1, -1), (1, -1), (1, 1), (-1, 1))[::g]:
                    p = np.zeros(3)
                    p[a], p[c], p[d] = g * h[a], u * h[c], w * h[d]
                    q.append(p)
                n = np.zeros(3)
                n[a] = g
                P.append(q)
                N.append(n)
        return s.quads(P, arr(N), mat, uv, b)
    r = min(r, h.min() * .98)
    lo = arr([-h[a] if (a, -1) in drop else r - h[a] for a in range(3)])
    hi = arr([h[a] if (a, 1) in drop else h[a] - r for a in range(3)])
    if seg == 1:
        P, N = [], []

        def pt(a, g, sg):
            p = np.where(arr(sg) > 0, hi, lo)
            p[a] = g * h[a]
            n = np.zeros(3)
            n[a] = g
            return p, n
        for a in range(3):
            c, d = (a + 1) % 3, (a + 2) % 3
            for g in (1, -1):
                if (a, g) in drop:
                    continue
                q = []
                for u, w in ((-1, -1), (1, -1), (1, 1), (-1, 1))[::g]:
                    sg = np.zeros(3)
                    sg[a], sg[c], sg[d] = g, u, w
                    q.append(pt(a, g, sg))
                P.append([x[0] for x in q])
                N.append([x[1] for x in q])
        for a in range(3):
            c, d = (a + 1) % 3, (a + 2) % 3
            for g in (1, -1):
                for u in (1, -1):
                    if (a, g) in drop or (c, u) in drop:
                        continue
                    q = []
                    for (ax, sgn, w) in ((a, g, -1), (a, g, 1), (c, u, 1), (c, u, -1)):
                        sg = np.zeros(3)
                        sg[a], sg[c], sg[d] = g, u, w
                        q.append(pt(ax, sgn, sg))
                    pp = arr([x[0] for x in q])
                    want = np.zeros(3)
                    want[a], want[c] = g, u
                    if np.cross(pp[1] - pp[0], pp[2] - pp[0]) @ want < 0:
                        q = q[::-1]
                    P.append([x[0] for x in q])
                    N.append([x[1] for x in q])
        s.quads(P, arr(N), mat, uv, b)
        T, TN = [], []
        for g in (1, -1):
            for u in (1, -1):
                for w in (1, -1):
                    if (0, g) in drop or (1, u) in drop or (2, w) in drop:
                        continue
                    q = [pt(0, g, (g, u, w)), pt(1, u, (g, u, w)), pt(2, w, (g, u, w))]
                    pp = arr([x[0] for x in q])
                    if np.cross(pp[1] - pp[0], pp[2] - pp[0]) @ arr([g, u, w]) < 0:
                        q = q[::-1]
                    T.append([x[0] for x in q])
                    TN.append([x[1] for x in q])
        if T:
            s.add(T, arr(TN), mat, None, b)
        return s
    n = seg - 1
    k = np.tan(np.radians(45.0) * np.arange(n + 1) / n) if n else arr([0])
    for a in range(3):
        c, d = (a + 1) % 3, (a + 2) % 3
        for g in (1, -1):
            if (a, g) in drop:
                continue
            la, lb = [np.concatenate([[lo[e]] if (e, -1) in drop else lo[e] - r * k[::-1], [hi[e]] if (e, 1) in drop else hi[e] + r * k]) for e in (c, d)]
            A, B = np.meshgrid(la, lb, indexing='ij')
            p = np.zeros(A.shape + (3,))
            p[..., a], p[..., c], p[..., d] = g * h[a], A, B
            core = np.clip(p, lo, hi)
            nn = unit(p - core)
            s += grid(core + r * nn, nn, mat, flip=g < 0, b=b)
    return s


def grid(P, N, mat, uv=None, flip=False, b=0.0, closed_u=False):
    """参数网格 (m, n, 3)，朝向为 du×dv；flip 反过来。"""
    P, N = arr(P), arr(N)
    if closed_u:
        P, N = np.concatenate([P, P[:1]]), np.concatenate([N, N[:1]])
        uv = None if uv is None else np.concatenate([arr(uv), arr(uv)[:1]])

    def q(a):
        a = arr(a)
        o = np.stack([a[:-1, :-1], a[1:, :-1], a[1:, 1:], a[:-1, 1:]], 2)
        o = o.reshape(-1, 4, a.shape[-1])
        return o[:, ::-1] if flip else o
    return Soup().quads(q(P), q(N), mat, None if uv is None else q(uv), b)


def lathe(prof, n=24, mat='@trim', mats=None, crease=35.0, a0=0.0, a1=TAU, uv=None, b=0.0):
    """旋转体，轴为 +Z。prof = [(r, z)…]，按「底心 → 外缘 → 顶心」的方向走，外侧为正面。
    mats 给每一段的材质；uv='disc' 时按平面投影给 0–1 的 UV（除以最大半径）。"""
    p = arr(prof)
    d = np.diff(p, axis=0)
    ln = np.linalg.norm(d, axis=1)
    nn = unit(np.stack([d[:, 1], -d[:, 0]], 1))
    m = len(p) - 1
    full = abs(a1 - a0 - TAU) < 1e-6
    a = np.linspace(a0, a1, n + 1)
    ca, sa = np.cos(a), np.sin(a)
    if full:
        ca[-1], sa[-1] = ca[0], sa[0]
    lim = math.cos(math.radians(crease))
    s = Soup()
    rm = p[:, 0].max()
    for i in range(m):
        if ln[i] < 1e-9:
            continue
        na = nn[i] * ln[i]
        nb = nn[i] * ln[i]
        if i > 0 and ln[i - 1] > 1e-9 and nn[i - 1] @ nn[i] > lim:
            na = na + nn[i - 1] * ln[i - 1]
        if i < m - 1 and ln[i + 1] > 1e-9 and nn[i + 1] @ nn[i] > lim:
            nb = nb + nn[i + 1] * ln[i + 1]
        na, nb = unit(na), unit(nb)
        (r0, z0), (r1, z1) = p[i], p[i + 1]
        P = np.stack([np.stack([r0 * ca, r0 * sa, np.full(n + 1, z0)], 1),
                      np.stack([r1 * ca, r1 * sa, np.full(n + 1, z1)], 1)], 1)
        N = np.stack([np.stack([na[0] * ca, na[0] * sa, np.full(n + 1, na[1])], 1),
                      np.stack([nb[0] * ca, nb[0] * sa, np.full(n + 1, nb[1])], 1)], 1)
        U = P[..., :2] / (2 * rm) + .5 if uv == 'disc' else None
        s += grid(P, N, mats[i] if mats else mat, U, b=b)
    return s


def cyl(r, h, n=16, mat='@trim', bev=0.0, r2=None, caps='tb', b=0.0, cap_mat=None):
    """圆柱，底在 z=0，顶在 z=h，可带倒角、锥度；caps 里 t 顶 b 底。"""
    r2 = r if r2 is None else r2
    p, m = [], []
    if 'b' in caps:
        p += [(0, 0)]
        m += [cap_mat or mat]
    if bev and 'b' in caps:
        p += [(r - bev, 0), (r, bev)]
        m += [mat, mat]
    else:
        p += [(r, 0)]
        m += [mat]
    if bev and 't' in caps:
        p += [(r2, h - bev), (r2 - bev, h)]
        m += [mat, cap_mat or mat]
    else:
        p += [(r2, h)]
        m += [cap_mat or mat]
    if 't' in caps:
        p += [(0, h)]
    return lathe(p, n, mats=m[:len(p) - 1], b=b, crease=50)


def tube(path, r, n=8, mat='@trim', closed=False, caps=True, b=0.0, up=None):
    """沿三维折线的圆管；r 可以逐点给。"""
    p = arr(path)
    k = len(p)
    if closed:
        t = unit(np.roll(p, -1, 0) - np.roll(p, 1, 0))
    else:
        t = np.empty_like(p)
        t[1:-1] = unit(unit(p[2:] - p[1:-1]) + unit(p[1:-1] - p[:-2]))
        t[0], t[-1] = unit(p[1] - p[0]), unit(p[-1] - p[-2])
    u = arr(up) if up is not None else (arr([0, 0, 1]) if abs(t[0][2]) < .9 else arr([1, 0, 0]))
    U = []
    for i in range(k):
        u = unit(u - t[i] * (u @ t[i]))
        U.append(u)
    U = arr(U)
    if closed:
        # 把首尾的扭转摊平
        v0 = np.cross(t[0], U[0])
        w = unit(U[-1] - t[0] * (U[-1] @ t[0]))
        tw = math.atan2(w @ v0, w @ U[0])
        for i in range(k):
            U[i] = rot(t[i], -math.degrees(tw) * i / k) @ U[i]
    V = np.cross(t, U)
    a = np.linspace(0, TAU, n + 1)
    a[-1] = 0
    rr = np.broadcast_to(arr(r), (k,))
    N = U[:, None] * np.cos(a)[None, :, None] + V[:, None] * np.sin(a)[None, :, None]
    P = p[:, None] + N * rr[:, None, None]
    s = grid(P, N, mat, flip=True, b=b, closed_u=closed)
    if caps and not closed:
        for i, g in ((0, -1), (k - 1, 1)):
            q = P[i, :-1]
            c = p[i]
            T = [[c, q[j], q[(j + 1) % n]][::g] for j in range(n)]
            s.add(T, t[i] * g, mat, None, b).clean()
    return s


def torus(R, r, n=24, m=8, mat='@trim', a0=0.0, a1=TAU, b=0.0):
    """圆环，轴为 +Z。"""
    a = np.linspace(a0, a1, n + 1)
    full = abs(a1 - a0 - TAU) < 1e-6
    pts = np.stack([R * np.cos(a), R * np.sin(a), np.zeros(n + 1)], 1)
    return tube(pts[:-1] if full else pts, r, m, mat, closed=full, b=b, up=(0, 0, 1))


def slab(ctrl, depth, bev=.004, mat='@trim', side=None, uv=None, step=None, back=False, b=0.0, front=True, crease=35.0,
         holes=()):
    """平板：控制多边形（逆时针，局部 xy 平面）从 z=0 挤到 z=depth，正面朝 +Z，边缘倒角。
    uv(xy) -> uv 给正面用。holes 是正面上的洞（控制多边形，逆时针）。"""
    side = side or {'M_kit': '@trim', 'M_sign': '@trim', 'M_inside': '%dgrey'}.get(mat, mat)
    q = fillet(ctrl, True, step)
    if area2(q) < 0:
        q = q[::-1]
        ctrl = ctrl[::-1]
    s = Soup()
    z1 = depth - bev
    qi = q
    if bev > 0:
        qi = fillet(inset(ctrl, bev), True, step)
        if len(qi) != len(q):
            qi = offset_poly(q, bev)
    t = unit(np.roll(q, -1, 0) - q)
    fn = np.stack([t[:, 1], -t[:, 0]], 1)
    pn = np.roll(fn, 1, 0)
    ok = (fn * pn).sum(1) > math.cos(math.radians(crease))
    na = np.where(ok[:, None], unit(fn + pn), fn)
    nb = np.where(np.roll(ok, -1)[:, None], unit(fn + np.roll(fn, -1, 0)), fn)
    q2, qi2 = np.roll(q, -1, 0), np.roll(qi, -1, 0)

    def z(p, h):
        return np.column_stack([p, np.full(len(p), h)])
    s.quads(np.stack([z(q, 0), z(q2, 0), z(q2, z1), z(q, z1)], 1),
            np.stack([z(na, 0), z(nb, 0), z(nb, 0), z(na, 0)], 1), side, None, b)
    if bev > 0:
        zn = np.tile([0., 0, 1], (len(q), 1))
        s.quads(np.stack([z(q, z1), z(q2, z1), z(qi2, depth), z(qi, depth)], 1),
                np.stack([z(na, 0), z(nb, 0), zn, zn], 1), side, None, b)
    if front:
        vv, tt = tri_poly(qi, [fillet(h, True, step) for h in holes])
        P = z(vv, depth)[tt]
        s.add(P, arr([0, 0, 1]), mat, None if uv is None else arr(uv(vv))[tt], b)
    if back:
        vv, tt = tri_poly(q)
        s.add(z(vv, 0)[tt][:, ::-1], arr([0, 0, -1]), side, None, b)
    return s


def sweep(prof, path, up=(0, 0, 1), mat='@trim', crease=35.0, closed=False, caps=True, b=0.0, closed_prof=True, scale=None, mats=None):
    """把二维截面（x 朝右，y 朝上，逆时针）沿三维折线扫出来。mats 给截面每条边单独的材质，None 是不要这一面。"""
    pr = arr(prof)
    p = arr(path)
    k = len(p)
    if closed:
        t = unit(np.roll(p, -1, 0) - np.roll(p, 1, 0))
        seg = unit(np.roll(p, -1, 0) - p)
        nxt, prv = seg, np.roll(seg, 1, 0)
    else:
        seg = unit(np.diff(p, axis=0))
        nxt = np.vstack([seg, seg[-1:]])
        prv = np.vstack([seg[:1], seg])
        t = unit(nxt + prv)
    up = np.broadcast_to(arr(up), (k, 3))
    X = unit(np.cross(t, up))
    Y = np.cross(X, t)
    mit = 1 / np.maximum((nxt * t).sum(1), .35)
    sc = np.ones(k) if scale is None else arr(scale)
    P = p[:, None] + X[:, None] * (pr[None, :, 0:1] * (mit * sc)[:, None, None]) + Y[:, None] * (pr[None, :, 1:2] * sc[:, None, None])
    m = len(pr)
    s = Soup()
    rng = range(m if closed_prof else m - 1)
    e = np.roll(pr, -1, 0) - pr
    en = unit(np.stack([e[:, 1], -e[:, 0]], 1))
    lim = math.cos(math.radians(crease))
    for j in rng:
        j2 = (j + 1) % m
        n0, n1 = en[j], en[j]
        if closed_prof or j > 0:
            if en[j - 1] @ en[j] > lim:
                n0 = unit(en[j - 1] + en[j])
        if closed_prof or j < m - 2:
            if en[j2] @ en[j] > lim:
                n1 = unit(en[j] + en[j2])
        G = np.stack([P[:, j], P[:, j2]], 1)
        N = np.stack([X * n0[0] + Y * n0[1], X * n1[0] + Y * n1[1]], 1)
        if mats is None or mats[j]:
            s += grid(G, N, mats[j] if mats else mat, b=b, closed_u=closed)
    if caps and not closed and closed_prof:
        vv, tt = tri_poly(pr)
        for i, g in ((0, 1), (k - 1, -1)):
            Q = p[i] + X[i] * (vv[:, :1] * sc[i]) + Y[i] * (vv[:, 1:2] * sc[i])
            T = Q[tt]
            s.add(T if g > 0 else T[:, ::-1], -t[i] * g, mat, None, b)
    return s


def strut(a, b, r, n=8, mat='@trim', caps=True):
    return tube([a, b], r, n, mat, caps=caps)


def bar(a, b, w, h, mat='@trim', bev=.004, up=(0, 0, 1)):
    """两点之间的方杆（宽 w、高 h，带倒角）。"""
    a, b = arr(a), arr(b)
    y = unit(b - a)
    x = unit(np.cross(y, up))
    z = np.cross(x, y)
    L = np.linalg.norm(b - a)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, z, (a + b) / 2
    return rbox(w, L, h, bev, mat).xf(M)


# ------------------------------------------------------------------ 参数曲面

_TH = np.linspace(0, math.pi / 2, 1501)


def _corner_table(p):
    x, y = np.sin(_TH) ** (2 / p), 1 - np.cos(_TH) ** (2 / p)
    s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))])
    s /= s[-1]
    return s, x, y


_TT = np.linspace(0, 1, 1201)


def fn(v):
    """常数或函数 → 查表函数（t 在 0–1）。"""
    if not callable(v):
        return lambda t, v=float(v): np.full(np.shape(t), v)
    y = arr(v(_TT))
    return lambda t: np.interp(t, _TT, y)


class Surface:
    """有 P(sv)、N(sv) 的曲面。"""
    h = 6e-4

    def P(self, q):
        raise NotImplementedError

    def lim(self):
        return None

    def N(self, q):
        q = arr(q)
        h = self.h
        a, b, c, d = q.copy(), q.copy(), q.copy(), q.copy()
        a[:, 0] -= h
        b[:, 0] += h
        c[:, 1] -= h
        d[:, 1] += h
        L = self.lim()
        if L is not None:
            for x in (a, b, c, d):
                np.clip(x[:, 0], L[0], L[1], x[:, 0])
                np.clip(x[:, 1], L[2], L[3], x[:, 1])
        return unit(np.cross(self.P(b) - self.P(a), self.P(d) - self.P(c)))

    def frame(self, q):
        """曲面上一点的 (位置, s 方向, v 方向, 法线)。"""
        q = arr(q).reshape(1, 2)
        p, n = self.P(q)[0], self.N(q)[0]
        e = q.copy()
        e[0, 0] += 1e-3
        x = unit(self.P(e)[0] - p)
        return p, x, np.cross(n, x), n


class Shell(Surface):
    """绕车半圈的壳体（只算 x≥0 的左半，右半镜像）。

    w 半宽；yf/yr 车头车尾（车头是负数）；z0(x,y) 下沿；top(x,y) 顶面高度；
    dS/dF/dR 侧、头、尾随高度 t∈[0,1] 的内收量；rF/rR 平面转角半径（可随 t 变）；
    Rh=(头, 侧, 尾) 与 Rv 是上沿翻到顶面的圆角；bow 是头尾的外凸，tap 是两端收窄。
    """

    def __init__(self, w, yf, yr, z0, top, H, Rh=(.05, .05, .05), Rv=.05, dS=0., dF=0., dR=0., rF=.2, rR=.2,
                 bowF=0., bowR=0., tapF=0., tapR=0., ytF=None, ytR=None, p=2.35, pw=2.0, F=None, belly=0.0):
        self.w, self.yf, self.yr, self.H = w, yf, yr, H
        self.z0, self.top = z0 if callable(z0) else (lambda x, y, v=z0: np.full(np.shape(x), float(v))), top
        self.Rh, self.Rv = Rh, Rv
        self.dS, self.dF, self.dR, self.rF, self.rR = map(fn, (dS, dF, dR, rF, rR))
        self.bowF, self.bowR, self.tapF, self.tapR = bowF, bowR, tapF, tapR
        self.ym = (yf + yr) / 2
        self.ytF = self.ym if ytF is None else ytF
        self.ytR = self.ym if ytR is None else ytR
        self.pw = pw
        self.belly = belly
        r0, r1 = float(self.rF(0.)), float(self.rR(0.))
        self.s1 = w - r0
        self.s2 = self.s1 + r0 * 1.6
        self.s3 = self.s2 + (yr - yf - r0 - r1)
        self.s4 = self.s3 + r1 * 1.6
        self.S = self.s4 + w - r1
        self.F = F or 1.57 * (max(Rh) + Rv) / 2
        self.V = H + self.F
        self.tab = _corner_table(p)
        self.memo, self.seeds = {}, {}
        # 侧面中段的 y 只由 s 决定，门缝、窗边这些竖线就不会跟着车头的倾角歪；两端各留一小段过渡
        t = np.r_[np.linspace(0, 1, 41), np.ones(9)]
        f = np.r_[np.zeros(41), np.linspace(0, math.pi / 2, 9)]
        a, b = self._ends(t, f)
        self.ya, self.yb = (a.min() + a.max()) / 2, (b.min() + b.max()) / 2
        L = self.yb - self.ya
        self.ga, self.gb = (1.25 * np.abs(a - self.ya).max() + .01) / L, (1.25 * np.abs(b - self.yb).max() + .01) / L
        if self.ga + self.gb > 1:
            self.ga = self.gb = 1.

    def lim(self):
        return 0., self.S, 0., self.V

    def _ends(self, t, f):
        """侧面中段两头的 y（转角与直段的交界）。"""
        k = 1 - np.cos(f)
        rf = np.maximum(self.rF(t) - (self.Rh[0] + self.Rh[1]) / 2 * k * .8, .02)
        rr = np.maximum(self.rR(t) - (self.Rh[2] + self.Rh[1]) / 2 * k * .8, .02)
        return self.yf + self.dF(t) + self.Rh[0] * k + rf, self.yr - self.dR(t) - self.Rh[2] * k - rr

    def ring(self, s, t, f):
        """t 是墙面高度 0–1，f 是翻边角 0–π/2。"""
        k = 1 - np.cos(f)
        iF, iS, iR = self.dF(t) + self.Rh[0] * k, self.dS(t) + self.Rh[1] * k, self.dR(t) + self.Rh[2] * k
        rf = np.maximum(self.rF(t) - (self.Rh[0] + self.Rh[1]) / 2 * k * .8, .02)
        rr = np.maximum(self.rR(t) - (self.Rh[2] + self.Rh[1]) / 2 * k * .8, .02)
        W, yF, yR = self.w - iS, self.yf + iF, self.yr - iR
        ts, tx, ty = self.tab
        x, y = np.empty_like(s), np.empty_like(s)
        a = np.clip(s / self.s1, 0, 1)
        x[:] = a * (W - rf)
        y[:] = yF
        m = (s > self.s1) & (s <= self.s2)
        g = (s[m] - self.s1) / (self.s2 - self.s1)
        x[m] = W[m] - rf[m] + rf[m] * np.interp(g, ts, tx)
        y[m] = yF[m] + rf[m] * np.interp(g, ts, ty)
        m = (s > self.s2) & (s <= self.s3)
        g = (s[m] - self.s2) / (self.s3 - self.s2)
        x[m] = W[m]
        y[m] = (lerp(self.ya, self.yb, g) + (yF[m] + rf[m] - self.ya) * np.clip(1 - g / self.ga, 0, 1)
                + (yR[m] - rr[m] - self.yb) * np.clip(1 - (1 - g) / self.gb, 0, 1))
        m = (s > self.s3) & (s <= self.s4)
        g = 1 - (s[m] - self.s3) / (self.s4 - self.s3)
        x[m] = W[m] - rr[m] + rr[m] * np.interp(g, ts, tx)
        y[m] = yR[m] - rr[m] * np.interp(g, ts, ty)
        m = s > self.s4
        g = np.clip((s[m] - self.s4) / (self.S - self.s4), 0, 1)
        x[m] = (1 - g) * (W[m] - rr[m])
        y[m] = yR[m]
        uf = np.clip((self.ytF - y) / (self.ytF - yF), 0, 1) ** self.pw
        ur = np.clip((y - self.ytR) / (yR - self.ytR), 0, 1) ** self.pw
        x *= 1 - self.tapF * uf - self.tapR * ur
        q = (x / self.w) ** 2
        y = (y + self.bowF * q * np.clip((self.ym - y) / (self.ym - yF), 0, 1) ** 2
             - self.bowR * q * np.clip((y - self.ym) / (yR - self.ym), 0, 1) ** 2)
        return x, y

    def P(self, q):
        q = arr(q)
        s, v = np.clip(q[:, 0], 0, self.S), np.clip(q[:, 1], 0, self.V)
        t = np.clip(v / self.H, 0, 1)
        f = np.clip((v - self.H) / self.F, 0, 1) * (math.pi / 2)
        one, zero = np.ones_like(s), np.zeros_like(s)
        x, y = self.ring(s, t, f)
        x0, y0 = self.ring(s, zero, zero)
        x1, y1 = self.ring(s, one, zero)
        zb = self.z0(x0, y0)
        zt = self.top(x1, y1) - self.Rv
        z = np.where(v <= self.H, zb + (zt - zb) * t, self.top(x, y) - self.Rv * (1 - np.sin(f)))
        return np.stack([x, y, z], 1)

    def N(self, q):
        n = Surface.N(self, q)
        q = arr(q)
        m = (q[:, 0] < 1e-5) | (q[:, 0] > self.S - 1e-5)
        n[m, 0] = 0
        return unit(n)

    def rect(self, v0=0.0, v1=None):
        """整张展开面的边界，转角处先放好断点。"""
        v1 = self.V if v1 is None else v1
        b = [0, self.s1, self.s2, (self.s2 + self.s3) / 2, self.s3, self.s4, self.S]
        mid = [self.H] if v0 < self.H < v1 else []
        return arr([(x, v0) for x in b] + [(self.S, m) for m in mid] + [(x, v1) for x in b[::-1]] + [(0, m) for m in mid])

    def iso(self, v=(), s=(), v0=0.0, v1=None, s0=0.0, s1=None):
        """等参约束线：v 是横线（绕车），s 是竖线。"""
        v1 = self.V if v1 is None else v1
        hi = self.S if s1 is None else s1
        b = [s0] + [x for x in (self.s1, self.s2, (self.s2 + self.s3) / 2, self.s3, self.s4) if s0 < x < hi] + [hi]
        return [arr([(x, a) for x in b]) for a in v] + \
            [arr([(a, v0)] + ([(a, self.H)] if v0 < self.H < v1 else []) + [(a, v1)]) for a in s]

    def corners(self, n=5):
        """前后转角的竖线位置；n 可以给 (前, 后) 两个分段数。"""
        n, m = n if isinstance(n, tuple) else (n, n)
        return list(np.linspace(self.s1, self.s2, n + 1)) + list(np.linspace(self.s3, self.s4, m + 1))

    def rolls(self, n=4):
        """翻边圆角的横线位置（不含最上沿）。"""
        return [self.H + self.F * i / n for i in range(n)]

    # 物理坐标 → 曲面坐标 --------------------------------------------------

    def solve(self, a, b, axes, lo, hi, vmax=None):
        """找 (s, v) 使曲面点在 axes 两个分量上等于 (a, b)。"""
        a, b = np.atleast_1d(arr(a)), np.atleast_1d(arr(b))
        vmax = self.H if vmax is None else vmax
        key = (a.tobytes(), b.tobytes(), tuple(axes), lo, hi, vmax)
        if key in self.memo:
            return self.memo[key].copy()
        kg = (tuple(axes), lo, hi, vmax)
        if kg not in self.seeds:
            G = np.stack(np.meshgrid(np.linspace(lo, hi, 60), np.linspace(0, vmax, 24), indexing='ij'), -1).reshape(-1, 2)
            self.seeds[kg] = G, self.P(G)[:, axes]
        G, PG = self.seeds[kg]
        d = (PG[None, :, 0] - a[:, None]) ** 2 + (PG[None, :, 1] - b[:, None]) ** 2
        q = G[d.argmin(1)].copy()
        h = 1e-4
        for _ in range(14):
            p0 = self.P(q)[:, axes]
            r = p0 - np.stack([a, b], 1)
            if np.abs(r).max() < 2e-7:
                break
            qs, qv = q.copy(), q.copy()
            ds = np.where(q[:, 0] + h > hi, -h, h)
            dv = np.where(q[:, 1] + h > vmax, -h, h)
            qs[:, 0] += ds
            qv[:, 1] += dv
            Js = (self.P(qs)[:, axes] - p0) / ds[:, None]
            Jv = (self.P(qv)[:, axes] - p0) / dv[:, None]
            det = Js[:, 0] * Jv[:, 1] - Jv[:, 0] * Js[:, 1]
            det = np.where(np.abs(det) < 1e-6, np.where(det < 0, -1e-6, 1e-6), det)
            st = np.stack([(r[:, 0] * Jv[:, 1] - Jv[:, 0] * r[:, 1]) / det,
                           (Js[:, 0] * r[:, 1] - r[:, 0] * Js[:, 1]) / det], 1)
            q -= np.clip(st, -.25, .25)
            q[:, 0] = np.clip(q[:, 0], lo, hi)
            q[:, 1] = np.clip(q[:, 1], 0, vmax)
        self.memo[key] = q.copy()
        return q

    def side(self, yz, vmax=None):
        """侧视图上的点 (y, z) → (s, v)。"""
        p = arr(yz)
        return self.solve(p[:, 0], p[:, 1], [1, 2], self.s1 + (self.s2 - self.s1) * .15,
                          self.s4 - (self.s4 - self.s3) * .15, vmax)

    def front(self, xz, vmax=None):
        """正视图上的点 (x, z) → (s, v)；x 可以略小于 0（跨过正中，由三角化裁掉）。"""
        return self._end(xz, 0., self.s2 - (self.s2 - self.s1) * .1, 1, vmax)

    def rear(self, xz, vmax=None):
        """后视图上的点 (|x|, z) → (s, v)。"""
        return self._end(xz, self.s3 + (self.s4 - self.s3) * .1, self.S, -1, vmax)

    def sz(self, pts):
        """(s, 高度 z) → (s, v)：横贯车头、转角和侧面的保险杠、腰线用。"""
        p = arr(pts)
        s = np.clip(p[:, 0], 0, self.S)
        z0 = self.P(np.column_stack([s, np.zeros(len(s))]))[:, 2]
        z1 = self.P(np.column_stack([s, np.full(len(s), self.H)]))[:, 2]
        return np.column_stack([p[:, 0], (p[:, 1] - z0) / (z1 - z0) * self.H])

    def s_at(self, y, z):
        """侧面高度 z 处，纵向位置 y 对应的 s。"""
        return float(self.side([(y, z)])[0, 0])

    def sf(self, x, z):
        """车头正视图 (x, z) 处的 s。"""
        return float(self.front([(x, z)])[0, 0])

    def sr(self, x, z):
        """车尾后视图 (x, z) 处的 s。"""
        return float(self.rear([(x, z)])[0, 0])

    def _end(self, xz, lo, hi, g, vmax):
        p = arr(xz)
        q = self.solve(np.maximum(p[:, 0], 0), p[:, 1], [0, 2], lo, hi, vmax)
        neg = p[:, 0] < 0
        q[neg, 0] = (p[neg, 0] if g > 0 else self.S - p[neg, 0])
        return q


class Height(Surface):
    """高度场 z = g(x, y)，参数就是 (x, y)，正面朝上。"""

    def __init__(self, g):
        self.g = g

    def P(self, q):
        q = arr(q)
        return np.column_stack([q, self.g(q[:, 0], q[:, 1])])


class Plane(Surface):
    """平面：o + s·a + v·b。"""

    def __init__(self, o, a, b):
        self.o, self.a, self.b = arr(o), unit(a), unit(b)
        self.n = unit(np.cross(self.a, self.b))

    def P(self, q):
        q = arr(q)
        return self.o + q[:, :1] * self.a + q[:, 1:2] * self.b

    def N(self, q):
        return np.tile(self.n, (len(q), 1))


class Offset(Surface):
    """另一张曲面沿法线平移 d。"""

    def __init__(self, base, d):
        self.base, self.d = base, d

    def lim(self):
        return self.base.lim()

    def P(self, q):
        return self.base.P(q) + self.base.N(q) * self.d

    def N(self, q):
        return self.base.N(q)


# ------------------------------------------------------------------ 蒙皮

class Region:
    """曲面上的一块：多边形（s, v）、材质、浮雕高度。mat=None 是洞。

    off 可以是常数或函数 off(sv)；plateau 是函数型浮雕的平台高度（平台上的点用曲面法线，倒角处自然过渡）。
    lines 是附加的约束折线 (折线, 是否闭合)；hole 是从多边形里扣掉的一块（环形缝）。
    ret 是沿法线往里折的边（窗洞、轮拱的厚度），低于 ret_low 的一截用黑裙边的颜色；wall 是与邻块高差处的侧壁材质。
    """

    def __init__(self, poly, mat, off=0., plateau=None, lines=(), dest=None, b=0., uv=None, flat=False, wall=None,
                 ret=0., ret_mat=None, ret_dir=None, ret_low=-9., step=True, hole=None):
        self.hole, self.ret_low = hole, ret_low
        self.poly, self.mat, self.off, self.plateau = arr(poly), mat, off, plateau
        self.lines, self.dest, self.b, self.uv, self.flat = list(lines), dest, b, uv, flat
        self.wall, self.ret, self.ret_mat, self.ret_dir, self.step = wall, ret, ret_mat, ret_dir, step

    def offs(self, q):
        return self.off(q) if callable(self.off) else np.full(len(q), float(self.off))


def pad(ctrl, to, mat, h, bev=.008, base=0.0, step=None, **kw):
    """凸台或凹坑：边缘带倒角。ctrl 是物理平面上的控制多边形（逆时针），to 把它映射到曲面坐标。"""
    if area2(arr([c[:2] for c in ctrl])) < 0:
        ctrl = ctrl[::-1]
    fine = []
    for i, c in enumerate(ctrl):        # 内外两圈的圆角分同样的段数，倒角面才整齐
        r = c[2] if len(c) > 2 else 0
        a, b = unit(arr(c[:2]) - arr(ctrl[i - 1][:2])), unit(arr(ctrl[(i + 1) % len(ctrl)][:2]) - arr(c[:2]))
        turn = math.degrees(math.acos(max(-1., min(1., float(a @ b)))))
        fine.append((c[0], c[1], r, max(1, math.ceil(turn / (step or arc_step(r)) - 1e-6))))
    q = to(fillet(fine, True))
    qi = to(fillet([(*a[:3], b[3]) for a, b in zip(inset(ctrl, bev), fine)], True))
    rungs = [(np.stack([a, b]), False) for a, b in zip(q, qi)] if len(q) == len(qi) else []

    def off(p):
        d = dist_poly(q, p)
        d = np.where(inside(q, p), d, 0)
        return base + h * np.clip(d / (bev * .94), 0, 1)
    return Region(q, mat, off, plateau=base + h, lines=[(qi, True), *rungs], **kw)


def patch(ctrl, to, mat, off=0.0, step=None, **kw):
    """平贴的色块、玻璃、灯片。"""
    return Region(to(fillet(ctrl, True, step)), mat, off, **kw)


def groove(path, hw=.005, depth=.011, mat='@gap', closed=False, base=0.0):
    """V 形缝：沿曲面坐标折线，半宽 hw。"""
    path = arr(path)

    def off(p):
        d = dist_poly(path, p, closed)
        return base - depth * (1 - np.clip(d / (hw * .97), 0, 1))
    if not closed:
        return Region(strip(path, hw), mat, off, lines=[(path, False)], flat=True)
    if area2(path) < 0:
        path = path[::-1]
    return Region(offset_poly(path, -hw), mat, off, lines=[(path, True)], flat=True, hole=offset_poly(path, hw))


STATS = None      # 调面数时设成 []，记下每块区域的三角数


def notch(p, closed, cuts):
    """在折线穿过等参约束线的地方先放好点：这些点三角化时反正要出现，先放上能少一半加密点。"""
    p = arr(p)
    b = np.roll(p, -1, 0) if closed else p[1:]
    out = []
    for i in range(len(b)):
        a, c = p[i], b[i]
        ts = []
        for k in (0, 1):
            d = c[k] - a[k]
            if abs(d) > 1e-7:
                t = (cuts[k] - a[k]) / d
                m = np.linalg.norm(c - a)
                ts += [x for x in t if 1e-3 < x * m < m - 1e-3]
        out.append(a)
        last = -1.
        for t in sorted(ts):
            if (t - last) * np.linalg.norm(c - a) > 1e-3:
                out.append(a + (c - a) * t)
                last = t
    if not closed:
        out.append(p[-1])
    return arr(out)


def densify(surf, p, closed, tol, lmax):
    """按抬升到曲面后的弦高误差加密折线。"""
    p = arr(p)
    for _ in range(7):
        a = p if closed else p[:-1]
        b = np.roll(p, -1, 0) if closed else p[1:]
        m = (a + b) / 2
        Pa, Pb, Pm = surf.P(a), surf.P(b), surf.P(m)
        ln = np.linalg.norm(Pb - Pa, axis=1)
        u = (Pb - Pa) / np.maximum(ln, 1e-9)[:, None]
        w = Pm - Pa                     # 只看偏离弦的垂距，沿弦方向的疏密不均不算误差
        err = np.linalg.norm(w - (w * u).sum(1)[:, None] * u, axis=1)
        cut = (err > tol) | (ln > lmax)
        cut &= ln > .004
        if not cut.any():
            break
        out = []
        for i in range(len(a)):
            out.append(a[i])
            if cut[i]:
                out.append(m[i])
        if not closed:
            out.append(p[-1])
        p = arr(out)
    return p


def skin(surf, outer, regions, out, base='M_paint', lines=(), pts=None, gap=.03, tol=.002, lmax=.8, base_off=0.0,
         mirror=False, flip=False, dest='body', fixed=False, creases=(), base_uv=None, base_b=0.0, rim=None,
         rim_mat=None, rim_dir=None, base_flat=False):
    """把曲面按区域切开并抬成三角面，加进 out[dest]（Soup 字典）。

    outer 是定义域边界；fixed=True 时边界顶点不再加密（和邻面共用）。lines 是额外的约束折线，pts 是内部自由点。
    rim：定义域边界往里折的深度（函数 q->深度 或常数）。返回 (曲面坐标点, 三角)。
    """
    iso = [[float(l[0][k]) for l in lines if len(l) and np.ptp(arr(l)[:, k]) < 1e-9] for k in (0, 1)]
    iso = [arr(sorted(set(x))) for x in iso]

    def fine(p, closed):
        return densify(surf, notch(p, closed, iso), closed, tol, lmax)
    O = arr(outer) if fixed else fine(outer, True)
    cons = [(O, True)]
    for r in regions:
        r.q = fine(r.poly, True)
        cons.append((r.q, True))
        for l, closed in r.lines:
            cons.append((fine(l, closed), closed))
        if r.hole is not None:
            r.hq = fine(r.hole, True)
            cons.append((r.hq, True))
    for l in lines:
        cons.append((densify(surf, l, False, tol, lmax), False))
    V, E = [], []
    for q, closed in cons:
        i0, n = len(V), len(q)
        V += [tuple(p) for p in q]
        E += [(i0 + i, i0 + (i + 1) % n) for i in range(n if closed else n - 1)]
    if pts is not None and len(pts):
        g = arr(pts)
        g = g[inside(O, g)]
        d = np.full(len(g), 9.)
        for q, closed in cons:
            if len(g):
                d = np.minimum(d, dist_poly(q, g, closed))
        V += [tuple(p) for p in g[d > gap]]
    src = arr(V)
    v, _, f, ov, _, _ = delaunay_2d_cdt([Vector((float(a), float(b))) for a, b in V], E, [], 0, 2e-5, True)
    vv = arr([src[o[0]] if o else tuple(p) for p, o in zip(v, ov)])
    T = np.array(f, int).reshape(-1, 3)
    a = vv[T]
    ar = cross2(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])
    T[ar < 0] = T[ar < 0][:, ::-1]
    T = T[np.abs(ar) > 1e-10]
    c = vv[T].mean(1)
    ok = inside(O, c)
    T, c = T[ok], c[ok]
    rid = np.full(len(T), -1)
    for k, r in enumerate(regions):
        m = inside(r.q, c)
        if r.hole is not None:
            m &= ~inside(r.hq, c)
        rid[m] = k
    solid = np.array([k < 0 or regions[k].mat is not None for k in rid], bool)
    used = np.unique(T)
    P0, N0 = np.zeros((len(vv), 3)), np.zeros((len(vv), 3))
    P0[used], N0[used] = surf.P(vv[used]), surf.N(vv[used])
    # 每个三角角点的浮雕高度和法线
    q3 = vv[T]
    O3 = np.full((len(T), 3), float(base_off))
    N3 = N0[T].copy()
    if len(creases):
        for cv in creases:
            m = np.abs(q3[..., 1] - cv) < 2e-4
            if m.any():
                sg = np.where(c[:, None, 1] > cv, 1, -1) * np.ones((1, 3))
                e = q3.copy()
                e[..., 1] += sg * 4e-3
                N3[m] = surf.N(e[m])
    for k, r in enumerate(regions):
        m = rid == k
        if not m.any() or r.mat is None:
            continue
        O3[m] = r.offs(q3[m].reshape(-1, 2)).reshape(-1, 3)
        if callable(r.off):
            e = q3[m]
            ctr = e.mean(1, keepdims=True)
            dd = ctr - e
            e = (e + dd * np.minimum(.25, .004 / np.maximum(np.linalg.norm(dd, axis=2, keepdims=True), 1e-9))).reshape(-1, 2)
            h = 5e-4

            def D(p):
                return surf.P(p) + surf.N(p) * r.offs(p)[:, None]
            n = unit(np.cross(D(e + [h, 0]) - D(e - [h, 0]), D(e + [0, h]) - D(e - [0, h]))).reshape(-1, 3, 3)
            if r.plateau is not None:
                top = np.abs(O3[m] - r.plateau) < 2e-5
                n[top] = N3[m][top]
            N3[m] = n
    P3 = P0[T] + N0[T] * O3[..., None]
    if base_flat:
        m = rid < 0
        N3[m] = facen(P3[m])[:, None]
    for k, r in enumerate(regions):
        if r.flat and r.mat is not None:
            m = rid == k
            N3[m] = facen(P3[m])[:, None]

    def emit(P, N, mat, d, uvf, b, wall=False):
        if not len(P):
            return
        if flip:
            P, N = P[:, ::-1], -N[:, ::-1]
        if mirror:
            P, N = (P * [-1, 1, 1])[:, ::-1], (N * [-1, 1, 1])[:, ::-1]
        out[d].add(P, N, mat, None if uvf is None else uvf(P, N), b).clean()

    for k in range(-1, len(regions)):
        m = (rid == k)
        if not m.any():
            continue
        if k < 0:
            if base is not None:
                emit(P3[m], N3[m], base, dest, base_uv, base_b)
            continue
        r = regions[k]
        if r.mat is not None:
            emit(P3[m], N3[m], r.mat, r.dest or dest, r.uv, r.b)
    # 高差处的侧壁、洞口的折边
    if base is None:
        solid &= rid >= 0
    em = {}
    for t in range(len(T)):
        for j in range(3):
            a, b = T[t][j], T[t][(j + 1) % 3]
            em.setdefault((min(a, b), max(a, b)), []).append((t, j))
    walls, joint = {}, {}

    def put(key, quad):
        walls.setdefault(key, []).append(quad)

    def edge(t, j):
        a, b = T[t][j], T[t][(j + 1) % 3]
        return a, b, O3[t][j], O3[t][(j + 1) % 3]
    for (ea, eb), l in em.items():
        if len(l) == 2:
            (t1, j1), (t2, j2) = l
            k1, k2 = rid[t1], rid[t2]
            if k1 == k2:
                continue
            s1, s2 = solid[t1], solid[t2]
            if s1 and s2:
                a, b, oa, ob = edge(t1, j1)
                b2, a2, pb, pa = edge(t2, j2)
                assert a == a2 and b == b2
                if max(abs(oa - pa), abs(ob - pb)) < 2e-5:
                    continue
                if (oa + ob) < (pa + pb):   # 让 1 是高的一侧
                    k1, k2 = k2, k1
                    a, b, oa, ob, pa, pb = b, a, pb, pa, ob, oa
                hi, lo = (regions[k1] if k1 >= 0 else None), (regions[k2] if k2 >= 0 else None)
                if (hi is not None and not hi.step) or (lo is not None and not lo.step):
                    continue
                mt = (lo.wall if lo is not None and lo.wall else None) or \
                     (hi.wall if hi is not None and hi.wall else None) or (hi.mat if hi is not None else base)
                d = (hi.dest if hi is not None else None) or dest
                if d == 'glass':
                    d = dest
                if lo is not None and lo.ret:   # 玻璃：侧壁一直折到内壁，玻璃边搭在上面
                    mt, d, pa, pb = lo.ret_mat or mt, dest, pa - lo.ret, pb - lo.ret
                put((mt, d), [P0[a] + N0[a] * oa, P0[a] + N0[a] * pa, P0[b] + N0[b] * pb, P0[b] + N0[b] * ob])
            elif s1 or s2:
                if s2:
                    t1, j1, k1, k2 = t2, j2, k2, k1
                r = regions[k2] if k2 >= 0 else None
                if r is None or not r.ret:
                    continue
                a, b, oa, ob = edge(t1, j1)
                da, db = N0[a] * -r.ret, N0[b] * -r.ret
                if r.ret_dir is not None:
                    da = db = arr(r.ret_dir) * r.ret
                own = regions[k1].mat if k1 >= 0 else base
                pa, pb = P0[a] + N0[a] * oa, P0[b] + N0[b] * ob
                mt = '@trim' if own == '@trim' or (pa[2] + pb[2]) / 2 < r.ret_low else r.ret_mat or own          # 黑裙边那一截的折边也是黑的
                put((mt, dest), [pa, pa + da, pb + db, pb])
                joint.setdefault((k2, a), {})['from'] = (pa, da, mt)
                joint.setdefault((k2, b), {})['to'] = (pb, db, mt)
        elif rim is not None and solid[l[0][0]]:
            t1, j1 = l[0]
            a, b, oa, ob = edge(t1, j1)
            ra = rim(vv[[a, b]]) if callable(rim) else arr([rim, rim])
            if ra.max() <= 0:
                continue
            k1 = rid[t1]
            pa, pb = P0[a] + N0[a] * oa, P0[b] + N0[b] * ob
            da, db = (N0[a] * -ra[0], N0[b] * -ra[1]) if rim_dir is None else (arr(rim_dir) * ra[0], arr(rim_dir) * ra[1])
            put((rim_mat or (regions[k1].mat if k1 >= 0 else base), dest), [pa, pa + da, pb + db, pb])
    for j in joint.values():          # 折边沿途高低不同的地方补一条，不留缝
        if len(j) == 2:
            (p, dp, mt), (q, dq, _) = j['to'], j['from']
            if np.abs(p - q).max() > 5e-5:
                put((mt, dest), [p, p + dp, q + dq, q])
    if STATS is not None:
        STATS.append(([(k, 'base' if k < 0 else regions[k].mat, int((rid == k).sum())) for k in range(-1, len(regions))],
                      {k: len(v) * 2 for k, v in walls.items()}))
    for (mt, d), Q in walls.items():
        mt = {'M_kit': '@trim', 'M_sign': '@trim', 'M_inside': '%dgrey'}.get(mt, mt)      # 贴花边上的台阶不能去采图集
        tmp = Soup().quads(Q, arr([0, 0, 1]), mt)
        P = tmp.c[0][0]
        if len(P):
            emit(P, soften(P, 40), mt, d, None, 0.0)
    return vv, T


def boundary(surf, vv, T, axis, val, eps=2e-4):
    """取落在某条参数边上的顶点，按另一坐标排序：给邻面共用。"""
    u = np.unique(T)
    q = vv[u]
    q = q[np.abs(q[:, axis] - val) < eps]
    q = q[np.argsort(q[:, 1 - axis])]
    keep = np.concatenate([[True], np.diff(q[:, 1 - axis]) > 1e-6])
    return q[keep]
