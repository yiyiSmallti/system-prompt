"""鞋：乐福鞋 build()、运动鞋 sneakers()、室内鞋 indoor()，三双用同一个鞋楦改款；贴图 mats()，换色 dye()。

内部一律用厘米、左脚局部坐标：u 正数是脚外侧，y 负数朝脚尖，z 朝上，脚中心 u=0；出口处才换成米、镜像出右脚。
"""
import os
from dataclasses import dataclass, field, replace

import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.ndimage import gaussian_filter, gaussian_filter1d, map_coordinates

import mesh
import parts
from parts import Mat, Part

# ---- 鞋楦 -------------------------------------------------------------------------------------------
# 20 个站点绕鞋一圈：脚跟正中 -> 外侧 -> 脚尖 -> 内侧。OUT 是大底边沿 (u, y)
OUT = np.array([
    [0.0, 7.50], [2.66, 6.66], [3.74, 4.30], [3.70, 1.40], [3.70, -1.70], [4.08, -4.80], [4.52, -7.70], [4.62, -10.40],
    [4.18, -13.20], [2.76, -15.68], [-0.35, -17.00], [-3.10, -15.82], [-4.36, -13.30], [-4.62, -10.40], [-4.42, -7.80],
    [-3.74, -4.90], [-3.22, -1.90], [-3.26, 1.40], [-3.52, 4.30], [-2.58, 6.66]])
# RIM 是鞋帮上沿 (u, y, z)：前半圈是鞋头的 U 形缝，后半圈是鞋口，在横带底下换手
RIM = np.array([
    [0.0, 6.86, 9.55], [1.98, 6.10, 9.12], [3.12, 3.80, 7.95], [3.58, 0.90, 6.85], [3.62, -2.00, 6.10], [3.50, -4.80, 5.78],
    [3.30, -7.50, 5.60], [3.16, -10.20, 5.12], [2.66, -12.70, 4.84], [1.54, -14.42, 4.82], [-0.30, -15.10, 4.86],
    [-1.94, -14.48, 4.84], [-2.92, -12.70, 4.88], [-3.28, -10.20, 5.20], [-3.28, -7.50, 5.80], [-3.36, -4.80, 6.02],
    [-3.42, -2.00, 6.30], [-3.36, 0.90, 6.98], [-2.94, 3.80, 8.02], [-1.92, 6.10, 9.14]])
RIDGE = np.array([[-14.8, 4.74], [-13.6, 5.36], [-12.0, 5.74], [-10.0, 6.18], [-8.3, 7.00], [-7.0, 7.86], [-5.7, 8.84],
                  [-4.4, 9.76], [-3.1, 10.52], [-2.0, 11.1]])             # 脚背正中 (y, z)
SOLE_TOP = np.array([[-17.0, 2.03], [-15.5, 1.88], [-13.5, 1.80], [-11.5, 1.82], [-9.0, 1.82], [-6.5, 1.94], [-4.0, 2.24],
                     [-1.5, 2.73], [1.0, 3.16], [4.0, 3.43], [7.5, 3.61]])
SOLE_LOW = np.array([[-17.0, .28], [-15.5, .12], [-13.5, .02], [-11.5, .02], [-9.0, 0.0], [-6.5, .11], [-4.0, .52],
                     [-1.5, 1.18], [1.0, 1.72], [4.0, 1.99], [7.5, 2.14]])


def ramp(x, a, b):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def mix(a, b, t):
    return a + (b - a) * t


def arc(p):
    """折线的累计长度，沿倒数第二维。"""
    d = np.linalg.norm(np.diff(p, axis=-2), axis=-1)
    return np.concatenate([np.zeros(d.shape[:-1] + (1,)), np.cumsum(d, -1)], -1)


def dense(p, k):
    """把折线按 弧长 + k*转角 均分用的累计量：弯的地方点更密。"""
    t = unit(np.gradient(p, axis=0))
    return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1) + k * np.linalg.norm(np.diff(t, axis=0), axis=1))])


@dataclass
class Shape:
    """一款鞋的形，全是厘米。"""
    out: np.ndarray = field(default_factory=lambda: OUT.copy())
    rim: np.ndarray = field(default_factory=lambda: RIM.copy())
    ridge: np.ndarray = field(default_factory=lambda: RIDGE.copy())
    top: np.ndarray = field(default_factory=lambda: SOLE_TOP.copy())
    low: np.ndarray = field(default_factory=lambda: SOLE_LOW.copy())
    ledge: tuple = (.54, .50, .42)            # 大底比鞋帮宽出多少：脚尖、中段、脚跟
    lean: tuple = (.10, .12, .20, .27, .27)   # 鞋帮根部往外鼓多少，y = -15 -9 -2 3 7
    close: tuple = (83, 80, 70)               # 鞋口往里收：离水平多少度，y = -2 3 7
    full: tuple = (.60, .54, .34)             # 鞋头那圈鼓不鼓，y = -15 -13 -10；小就圆一点、斜着上去
    crown: tuple = (2.2, 2.7)                 # 横截面的饱满度：鞋面、鞋舌，越大越方
    join: float = -5.9                        # U 形缝和鞋口换手的 y，藏在横带底下
    tongue: tuple = (-3.0, -3.0, -3.08, -3.4, -4.3)      # 鞋舌后沿的 y，正中 -> 两侧（|w| = 0 .35 .65 .85 1）
    wing: tuple = ((3.18, 5.92), (3.12, 6.02), (2.96, 6.55), (2.7, 7.5))   # 鞋舌两侧 (u, z)，y = join + (-.1 1.3 2.9 4.9)


class Last:
    def __init__(self, sp):
        self.sp = sp
        d = sum(np.linalg.norm(np.diff(np.vstack([c, c[:1]]), axis=0), axis=1) for c in (sp.out, sp.rim))
        self.k = np.concatenate([[0], np.cumsum(d)]) / d.sum()
        loop = lambda c: CubicSpline(self.k, np.vstack([c, c[:1]]), bc_type="periodic")
        self.o, self.r = loop(sp.out), loop(sp.rim)
        self.zt = PchipInterpolator(sp.top[:, 0], sp.top[:, 1])
        self.zb = PchipInterpolator(sp.low[:, 0], sp.low[:, 1])
        self.zr = CubicSpline(sp.ridge[:, 0], sp.ridge[:, 1])
        self.a = np.linspace(0, 1, 4001)
        self.R, self.O = self.r(self.a), self.o(self.a)
        self.toe = self.a[np.argmin(self.R[:, 1])]                             # 鞋头最前的那一站
        self.tip = self.a[np.argmin(self.O[:, 1])]
        lat, med, fore = self.a <= self.toe, self.a >= self.toe, self.R[:, 1] < 5
        self.sides = self.R[lat & fore][::-1], self.R[med & fore]               # 外、内两侧上沿，按 y 递增
        self.round = arc(self.O)[-1]

    def at_y(self, y, side, rim=True):
        """上沿（或大底边沿）走到 y 处的站点参数；side 1 外侧、-1 内侧。"""
        q, c = (self.R, self.toe) if rim else (self.O, self.tip)
        k = (self.a <= c if side > 0 else self.a >= c) & (q[:, 1] < (6 if rim else 6.6))
        o = np.argsort(q[k, 1])
        return np.interp(y, q[k, 1][o], self.a[k][o])

    def outline(self, a, inset=0.0):
        """大底边沿往里收 inset，返回 (m,2)。"""
        a = np.asarray(a, float) % 1
        t = unit(self.o(a, 1))
        return self.o(a) + np.stack([t[..., 1], -t[..., 0]], -1) * np.broadcast_to(inset, a.shape)[..., None]

    def ledge(self, y):
        a, b, c = self.sp.ledge
        return np.interp(y, [-17, -13, -5, 2, 7.5], [a, b, b, c, c])

    def front(self, a):
        """1 = 鞋头那半圈（收进 U 形缝），0 = 鞋口那半圈。"""
        return 1 - ramp(self.r(np.asarray(a) % 1)[..., 1], self.sp.join - 1.7, self.sp.join + 1.5)

    def _ctrl(self, a):
        """鞋帮的剖面：从大底到上沿的一条三次曲线，四个控制点。"""
        a = np.asarray(a, float) % 1
        f = self.outline(a, self.ledge(self.o(a)[:, 1]))
        F = np.column_stack([f, self.zt(np.clip(f[:, 1], -17, 7.5)) - .16])      # 往大底里插一点
        R, t0, t1 = self.r(a), unit(self.o(a, 1)), unit(self.r(a, 1)[:, :2])
        n0, n1 = np.stack([t0[:, 1], -t0[:, 0]], -1), np.stack([t1[:, 1], -t1[:, 0]], -1)
        w, y, L = self.front(a), R[:, 1], np.linalg.norm(R - F, axis=1)
        lean = np.interp(y, [-15, -9, -2, 3, 7], self.sp.lean)
        T0 = unit(np.column_stack([-n0 * lean[:, None], np.ones(len(a))]))
        phi = np.radians(mix(np.interp(y, [-2, 3, 7], self.sp.close), np.interp(y, [-15.3, -13.5, -10], [25, 32, 47]), w))
        T1 = np.column_stack([n1 * np.cos(phi)[:, None], np.sin(phi)])
        full = np.interp(y, [-15, -13, -10], self.sp.full)                     # 鞋头鼓、两侧收
        return F, F + T0 * (mix(.36, full, w) * L)[:, None], R - T1 * (mix(.36, .34, w) * L)[:, None], R

    def _bez(self, a, t):
        A, B, C, D = (q[:, None] for q in self._ctrl(a))
        t = t[..., None]
        s = 1 - t
        return A * s ** 3 + 3 * B * s * s * t + 3 * C * s * t * t + D * t ** 3

    def wall(self, a, v=None, r=None):
        """鞋帮上的点。a: (m,)；v: (k,) 或 (m,k) 是弧长比例，0 在大底、1 在上沿；或者给 r = 离上沿多少厘米。
        返回 (点, 朝外法线, 每列总长, 朝上切线)。"""
        a = np.atleast_1d(np.asarray(a, float))
        g = np.linspace(0, 1, 81)
        s = arc(self._bez(a, np.broadcast_to(g, (len(a), 81))))
        L = s[:, -1]
        v = 1 - np.asarray(r, float) / L[:, None] if v is None else np.asarray(v, float)
        v = np.broadcast_to(v, (len(a), v.shape[-1]))
        t = np.stack([np.interp(v[i] * L[i], s[i], g) for i in range(len(a))])
        e = 1e-3
        Ta = self._bez(a + e, t) - self._bez(a - e, t)
        Tv = unit(self._bez(a, np.clip(t + e, 0, 1)) - self._bez(a, np.clip(t - e, 0, 1)))
        return self._bez(a, t), unit(np.cross(Tv, Ta)), L, Tv

    def edges(self, y):
        """鞋面左右边沿 (u, z)：前段就是 U 形缝，往后是鞋舌的两侧。"""
        y, out = np.asarray(y, float), []
        for q, s in zip(self.sides, (1, -1)):
            i, w = q[:, 1] < self.sp.join - 1.0, np.array(self.sp.wing)
            yy = np.concatenate([q[i, 1], self.sp.join + np.array([-.1, 1.3, 2.9, 4.9])])
            uu = np.concatenate([q[i, 0], w[:, 0] * s])
            zz = np.concatenate([q[i, 2], w[:, 1] + (0 if s > 0 else .14)])
            yy, k = np.unique(yy, return_index=True)
            out.append((np.interp(y, yy, uu[k]), PchipInterpolator(yy, zz[k])(np.clip(y, yy[0], yy[-1]))))
        return out

    def top(self, u, y):
        """鞋面和鞋舌的高度。"""
        (ul, zl), (um, zm) = self.edges(y)
        w = np.clip((np.asarray(u, float) - (ul + um) / 2) / np.maximum((ul - um) / 2, 1e-4), -1, 1)
        p = mix(self.sp.crown[0], self.sp.crown[1], ramp(y, self.sp.join - 3, self.sp.join + 2))
        return mix(zm, zl, (w + 1) / 2) + (self.zr(y) - (zl + zm) / 2) * (1 - np.abs(w) ** p)

    def top_n(self, q, e=.02):
        u, y = q[..., 0], q[..., 1]
        return unit(np.stack([(self.top(u - e, y) - self.top(u + e, y)) / (2 * e), (self.top(u, y - e) - self.top(u, y + e)) / (2 * e),
                              np.ones(u.shape)], -1))

    def hoops(self, y0=-13.0, y1=-2.2, blur=2.0, taut=True):
        """跨过脚背的一圈圈截面，按离脊线的弧长重采样；横带、鞋带这类压在鞋面上的东西都贴着它做。"""
        ys, ts = np.linspace(y0, y1, 109), np.linspace(-8, 8, 161)
        G = np.zeros((109, 161, 3))
        v = np.linspace(0, 1, 50)
        WL, WM = self.wall(self.at_y(ys, 1), v)[0], self.wall(self.at_y(ys, -1), v)[0]
        (ul, _), (um, _) = self.edges(ys)
        for i, y in enumerate(ys):
            u = np.linspace(ul[i], um[i], 80)
            q = np.concatenate([WL[i], np.column_stack([u, np.full(80, y), self.top(u, y)])[1:-1], WM[i][::-1]])
            k = 49 + np.argmin(np.abs(u))
            if taut:                                                             # 皮带绷着，凹下去的地方直接跨过去
                keep = hull(q[:, [0, 2]])
                q = np.column_stack([np.interp(np.arange(len(q)), keep, q[keep, d]) for d in range(3)])
            s = arc(q)
            for d in range(3):
                G[i, :, d] = np.interp(ts, s[k] - s[::-1], q[::-1, d])           # t 正数在外侧
            for side, end in ((1, s[k]), (-1, s[-1] - s[k])):                    # 超出大底就顺着往下延
                G[i, :, 2] -= np.maximum(side * ts - end, 0)
        for d in range(3):
            G[..., d] = gaussian_filter(G[..., d], (blur, blur * 3), mode="nearest")
        self._h = ys, ts, G
        return self

    def over(self, y, t, off=0.0):
        """横跨脚背的坐标 (y 站, 离脊线的弧长 t) -> 点，off 往外。"""
        ys, ts, G = self._h
        y, t, off = np.broadcast_arrays(np.asarray(y, float), np.asarray(t, float), np.asarray(off, float))

        def at(yy, tt):
            c = [(yy - ys[0]) / (ys[1] - ys[0]), (tt - ts[0]) / (ts[1] - ts[0])]
            return np.stack([map_coordinates(G[..., d], c, order=1, mode="nearest") for d in range(3)], -1)
        e = .15
        n = unit(np.cross(at(y, t + e) - at(y, t - e), at(y + e, t) - at(y - e, t)))
        return at(y, t) + n * off[..., None]


# ---- 攒网格 -----------------------------------------------------------------------------------------
class Bag:
    """一只鞋的零件袋。每块记下顶点、面、图集坐标（厘米）和画贴图要用的属性。"""

    def __init__(self):
        self.items = []

    def add(self, name, v, f, xy, chart=None, **attr):
        """chart 相同的几块在图集里共用一处（鞋带）。"""
        v, xy = np.asarray(v, float).reshape(-1, 3), np.asarray(xy, float).reshape(-1, 2)
        attr = {k: np.broadcast_to(np.asarray(a, float), np.shape(a) or (len(v),)).reshape(-1) for k, a in attr.items()}
        f = [[i for j, i in enumerate(q) if np.abs(v[i] - v[q[j - 1]]).max() > 1e-4] for q in f]     # 两点重合的边去掉
        v, f, use = mesh.prune(v, [q for q in f if len(q) > 2])
        self.items.append(dict(name=name, v=v, f=f, attr={k: a[use].copy() for k, a in attr.items()}, xy=xy[use], chart=chart or len(self.items)))

    def sheet(self, name, G, xy, flip=False, **kw):
        """(列, 行, 3) 的格子铺四边面。绕鞋往前走、行往上翻时法线朝外；反了给 flip。"""
        m, n, _ = G.shape
        F = [[i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j] for i in range(m - 1) for j in range(n - 1)]
        self.add(name, G, mesh.flip(F) if flip else F, xy, **kw)

    def pack(self, gap=.3):
        """排进图集：高的先放，一行放不下就另起一行；还不够就整张一起缩。"""
        box, rows, at = {}, [], {}
        for q in self.items:
            a, b = box.get(q["chart"], (np.inf, -np.inf))
            box[q["chart"]] = np.minimum(a, q["xy"].min(0)), np.maximum(b, q["xy"].max(0))
        for k, (a, b) in sorted(box.items(), key=lambda t: t[1][0][1] - t[1][1][1]):
            w, h = b - a + gap
            row = next((r for r in rows if r[0] + w <= SHEET[0] + gap / 2), None)
            if not row:
                rows.append(row := [gap / 2, sum(r[2] for r in rows) + gap / 2, h])
            at[k] = np.array(row[:2]) - a
            row[0] += w
        z = min(1, SHEET[0] / (max(r[0] for r in rows) - gap / 2), SHEET[1] / (rows[-1][1] + rows[-1][2] - gap / 2))
        for q in self.items:
            q["xy"] = (q["xy"] + at[q["chart"]]) * z
        return self

    def join(self, take=lambda name: True):
        """并成一份 (点, 面, 图集坐标)，take 挑名字。"""
        qs = [q for q in self.items if take(q["name"])] or [dict(v=np.zeros((0, 3)), f=[], xy=np.zeros((0, 2)))]
        n = np.cumsum([0] + [len(q["v"]) for q in qs])
        return np.concatenate([q["v"] for q in qs]), [[i + n[k] for i in f] for k, q in enumerate(qs) for f in q["f"]], np.concatenate([q["xy"] for q in qs])


def along(G, j=None):
    """格子沿列、沿行的平均弧长。"""
    a = np.linalg.norm(np.diff(G, axis=0), axis=-1)
    b = np.linalg.norm(np.diff(G, axis=1), axis=-1).mean(0)
    return np.concatenate([[0], np.cumsum(a.mean(1) if j is None else a[:, j])]), np.concatenate([[0], np.cumsum(b)])


def grid2(a, b):
    return np.stack(np.meshgrid(a, b, indexing="ij"), -1)


def hull(p):
    """从右下绕过上方到左下的凸包，返回留下的点的序号。"""
    out, turn = [], lambda a, b, c: (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
    for i in range(len(p)):
        while len(out) > 1 and turn(p[out[-2]], p[out[-1]], p[i]) <= 0:
            out.pop()
        out.append(i)
    return np.array(out)


def ladder(L, R):
    """两条同长的点列之间搭横档；两边重合的一头收成三角。"""
    n, V, F = len(L), np.concatenate([L, R]), []
    for i in range(n - 1):
        q = [i, i + 1, n + i + 1, n + i]
        if np.linalg.norm(V[i] - V[n + i]) < 1e-6:
            q = q[:3]
        elif np.linalg.norm(V[i + 1] - V[n + i + 1]) < 1e-6:
            q = [i, i + 1, n + i]
        F.append(q)
    return V, F


def spread(L, g, rounds=80):
    """四条边定好以后把里面的点铺匀，高度贴着鞋面。"""
    t, x = np.linspace(0, 1, g.shape[0])[:, None, None], np.linspace(0, 1, g.shape[1])[None, :, None]
    co = (1 - t) * g[:1] + t * g[-1:] + (1 - x) * g[:, :1] + x * g[:, -1:]
    co = co - ((1 - t) * (1 - x) * g[0, 0] + (1 - t) * x * g[0, -1] + t * (1 - x) * g[-1, 0] + t * x * g[-1, -1])
    g[1:-1, 1:-1] = co[1:-1, 1:-1]
    for _ in range(rounds):
        m = (g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:]) / 4
        m[..., 2] = L.top(m[..., 0], m[..., 1])
        g[1:-1, 1:-1] = m


def unroll(L, g):
    """鞋面摊平：脊线弧长 x 横向弧长。"""
    yd = np.linspace(-15.6, g[..., 1].max() + .4, 300)
    sd = arc(np.column_stack([yd, L.zr(yd)]))
    q = np.linspace(0, 1, 40)[None] * g[..., 0].reshape(-1, 1)
    y = np.repeat(g[..., 1].reshape(-1, 1), 40, 1)
    lat = arc(np.stack([q, y, L.top(q, y)], -1))[:, -1].reshape(g.shape[:2]) * np.sign(g[..., 0])
    return np.stack([np.interp(g[..., 1], yd, sd), lat], -1)


class Upper:
    """鞋帮、U 形缝、鞋口、鞋面鞋舌、里子。c 是款式参数。"""

    def __init__(self, L, B, c):
        self.L, self.B, self.c = L, B, c
        self.nw, self.ns, self.nt = c.grid
        self.columns()
        self.walls()
        self.collar()
        self.seam()
        self.plug()
        self.inside()

    def columns(self):
        """列的站点参数。前半圈和鞋面格子的边一一对应，后半圈按弯曲程度加密。"""
        L, c = self.L, self.c
        s = arc(L.R)
        S, A = lambda a: np.interp(a, L.a, s), lambda x: np.interp(x, s, L.a)
        j1, j2, m = L.at_y(L.sp.join, 1), L.at_y(L.sp.join, -1), S(L.toe)
        self.aF = A(np.concatenate([np.linspace(S(j1), m - c.nose, self.ns + 1), np.linspace(m - c.nose, m + c.nose, self.nw + 1)[1:],
                                    np.linspace(m + c.nose, S(j2), self.ns + 1)[1:]]))
        a = np.linspace(j2, 1 + j1, 2001)
        d = dense(L.o(a % 1), 2.4)
        self.aB = aB = np.interp(np.linspace(0, d[-1], c.back + 1), d, a)
        # 后跟片的前沿占住两列
        eM, eL = L.at_y(c.counter[0], -1), 1 + L.at_y(c.counter[0], 1)
        self.kM, self.kL = int(np.argmin(abs(aB - eM))), int(np.argmin(abs(aB - eL)))
        aB[self.kM], aB[self.kL] = eM, eL

    def slant(self, a, v):
        """后半圈的列往前下方斜，跟着后跟片前沿走。"""
        aB, kM, kL = self.aB, self.kM, self.kL
        w = np.where(a > 1, ramp(a, 1, aB[kL]) * (1 - ramp(a, aB[kL], aB[-1])), -ramp(a, 1, aB[kM]) * (1 - ramp(a, aB[kM], aB[0])))
        return a + w * self.c.counter[1] / self.L.round * (1 - v) ** 1.15

    def foot(self, a):
        """墙顶停在上沿下面多少：插到滚边或缝脊底下一点。"""
        y = self.L.r(np.asarray(a) % 1)[..., 1]
        return mix(self.c.seam, self.c.cuff_at(y)[0], ramp(y, self.L.sp.join + .1, self.L.sp.join + 1.6)) - .14

    def skin(self, a, off=0.0, back=True):
        """按 rows 取鞋帮上的格子，上端插到滚边 / 缝脊底下一点。返回 (格子, 离大底, 离上沿)。"""
        L, c, a = self.L, self.c, np.asarray(a, float)
        foot = self.foot(a)
        ln = L.wall(a, np.array([0, 1.]))[2]
        v = np.asarray(c.rows)[None] * (1 - foot / ln)[:, None]
        A = np.repeat(a[:, None], v.shape[1], 1)
        A = self.slant(A, v / v[:, -1:]) if back else A
        p, n, ln, _ = L.wall(A.ravel(), v.reshape(-1, 1))
        off = np.broadcast_to(np.asarray(off, float).reshape(-1, 1) if np.ndim(off) == 1 else off, v.shape)[..., None]
        ln = ln.reshape(v.shape)
        return (p + n).reshape(v.shape + (3,)) * off + p.reshape(v.shape + (3,)) * (1 - off), v * ln, ln * (1 - v)

    def walls(self):
        L, c, aB, kM, kL = self.L, self.c, self.aB, self.kM, self.kL
        e = .16 / L.round
        # 前帮：从外侧后跟片前沿绕鞋头到内侧后跟片前沿，两头各往后跟片底下塞一点
        lat, med = aB[kL:-1].copy(), aB[1:kM + 1].copy()
        lat[0], med[-1] = lat[0] - e, med[-1] + e
        P = [self.skin(lat), self.skin(self.aF, back=False), self.skin(med)]
        G, q, r = (np.concatenate([p[i] for p in P]) for i in range(3))
        s, _ = along(G)
        X = np.repeat(s[:, None], q.shape[1], 1)
        self.B.sheet("vamp", G, np.stack([X, q], -1), s=X - np.interp(L.toe, self.aF, s[len(lat):len(lat) + len(self.aF)]), q=q, r=r)
        self.panel("counter", aB[kM:kL + 1], c.counter[2], 1)

    def panel(self, name, a, d, mid):
        """高出一层的皮，两头各收一道小斜面。d 是高多少，mid 是 s=0 放在哪一站。"""
        k = 1 / self.L.round
        a = np.concatenate([[a[0], a[0] + .07 * k, a[0] + .24 * k], a[1:-1], [a[-1] - .24 * k, a[-1] - .07 * k, a[-1]]])
        G, q, r = self.skin(a, np.concatenate([[0, d * .92], np.full(len(a) - 4, d), [d * .92, 0]]))
        s, _ = along(G)
        X = np.repeat(s[:, None], q.shape[1], 1)
        self.B.sheet(name, G, np.stack([X, q], -1), s=X - np.interp(mid, a, s), q=q, r=r, e=np.minimum(X, s[-1] - X))
        return G

    def collar(self):
        """鞋口滚边，往里翻成里子。profile 是 (离上沿, 往外, 跟不跟着后跟片抬高)。"""
        L, c, aB = self.L, self.c, self.aB
        lift = c.counter[2] * ramp(aB, aB[self.kM] - .02, aB[self.kM] + .01) * (1 - ramp(aB, aB[self.kL] - .01, aB[self.kL] + .02))
        pr = np.array(c.collar)
        wide, fade = c.cuff_at(L.r(aB % 1)[:, 1])
        p, n, _, tv = L.wall(aB, r=np.maximum(pr[:, 0], 0)[None] * (wide / c.cuff)[:, None])
        fade = mix(.35, 1, fade)[:, None]                                        # 只收外面鼓的，里子不动，不然最前端没有厚度
        off = pr[:, 1][None] * np.where(pr[:, 1] > 0, fade, 1) + lift[:, None] * pr[:, 2][None]
        G = p + n * off[..., None] + tv * np.maximum(-pr[:, 0], 0)[None, :, None] * fade[..., None]
        for v, o in c.lining:
            p, n, _, _ = L.wall(aB, np.array([v]))
            G = np.concatenate([G, p - n * o], 1)
        s, r = along(G, 2)
        k = len(pr) - 1
        r[k + 1:] = r[k] + .4 * np.arange(1, len(r) - k)                         # 里子深色，只留一窄条贴图
        X = grid2(s, r)
        self.B.sheet("cuff", G, X, s=X[..., 0] - np.interp(1, aB, s), r=X[..., 1])
        self.lin = G[:, k:]
        self.cuff_r = r

    def seam(self):
        """U 形缝：一条立起来的脊，钻到横带底下就压平。profile 是 (离上沿, 高度比例)。"""
        L, c, a = self.L, self.c, self.aF
        fl = 1 - .8 * ramp(L.r(a)[:, 1], L.sp.join - 2.2, L.sp.join - 1.2)
        pr = np.array(c.ridge_profile) * [c.seam, c.ridge]
        p, n, _, _ = L.wall(a, r=np.repeat(pr[:, 0][None], len(a), 0))
        G = p + n * (pr[:, 1][None] * fl[:, None])[..., None]
        s, r = along(G, 2)
        X = grid2(s, r)
        self.B.sheet("ridge", G, X, s=X[..., 0] - np.interp(L.toe, a, s), r=X[..., 1])
        p, n, _, _ = L.wall(a, r=np.full((len(a), 1), c.seam * .34))              # 鞋面的边塞到脊底下
        self.inner = (p - n * .03)[:, 0]

    def plug(self):
        """鞋面 + 鞋舌：一整张格子，行从鞋头排到舌尖；鞋舌的边包圆、翻到背面。"""
        L, sp, c = self.L, self.L.sp, self.c
        nw, ns, nt = self.nw, self.ns, self.nt
        side = lambda y, k: np.column_stack([L.edges(y)[k][0], y, L.edges(y)[k][1]])
        w = np.linspace(1, -1, 401)
        ye = PchipInterpolator([0, .35, .65, .85, 1], sp.tongue)(np.abs(w))
        (ul, _), (um, _) = L.edges(ye)
        ue = (ul + um) / 2 + (ul - um) / 2 * w
        end = gaussian_filter1d(np.column_stack([ue, ye, L.top(ue, ye)]), c.tongue_soft, axis=0, mode="nearest")
        d = dense(end, 1.1)
        g = np.zeros((ns + nt + 1, nw + 1, 3))
        for k, (col, e) in enumerate(((0, self.inner[:ns + 1][::-1]), (nw, self.inner[ns + nw:]))):
            e = e.copy()
            i = e[:, 1] > sp.join - 1.0
            e[i] = side(e[i, 1], k)
            g[:ns + 1, col] = e
            g[ns:, col] = side(np.linspace(sp.join, end[0, 1], nt + 1), k)
        g[0] = self.inner[ns:ns + nw + 1]
        g[-1] = np.column_stack([np.interp(np.linspace(0, d[-1], nw + 1), d, end[:, i]) for i in range(3)])
        spread(L, g)
        xy = unroll(L, g)
        n = nw + 1
        F = [[i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1] for i in range(ns + nt) for j in range(nw)]
        # 鞋舌的边
        last = ns + nt
        li = np.array([*range(ns, last + 1), *[last] * nw, *range(last - 1, ns - 1, -1)])
        lj = np.array([*[0] * (nt + 1), *range(1, nw + 1), *[nw] * nt])
        ii, ij = li - (li == last), lj + (lj == 0) - (lj == nw)
        p, N = g[li, lj], L.top_n(g)[li, lj]
        out = p - g[ii, ij]
        out, dx = unit(out - N * (out * N).sum(-1, keepdims=True)), unit(xy[li, lj] - xy[ii, ij])
        V, X, E = [g.reshape(-1, 3)], [xy.reshape(-1, 2)], [np.zeros(g.shape[0] * n)]
        prev, n0, m, th, tot = li * n + lj, g.shape[0] * n, len(li), c.tongue_thick, 0
        for o, dn, st in ((.30 * th, .20 * th, .3 * th), (.30 * th, .80 * th, .6 * th), (-.12 * th, th, .45 * th)):
            tot += st
            V.append(p + out * o - N * dn), X.append(xy[li, lj] + dx * tot), E.append(np.full(m, tot))
            cur = n0 + np.arange(m)
            F += [[prev[k], cur[k], cur[k + 1], prev[k + 1]] for k in range(m - 1)]
            prev, n0 = cur, n0 + m
        X = np.concatenate(X)
        self.B.add("top", np.concatenate(V), F, X, edge=np.concatenate(E), x=X[:, 0], w=X[:, 1])
        self.g = g

    def inside(self):
        """鞋舌背面、脚趾那头和鞋垫：深色，凑成不漏光的内腔。"""
        L, c, ns = self.L, self.c, self.ns
        k = self.g[ns:, ::2]
        k = k - L.top_n(k) * c.tongue_thick
        n = k.shape[1]
        far, low = np.full(n, L.sp.join - 2.8), np.full(n, L.sp.join - 3.6)
        k = np.concatenate([k[::-1], np.column_stack([k[0, :, 0] * .96, far, np.minimum(k[0, :, 2] - .8, 5.0)])[None],
                            np.column_stack([k[0, :, 0] * .86, low, np.full(n, 1.95)])[None]])
        self.B.sheet("pad", k, grid2(np.arange(len(k)) * .5, np.arange(n) * .6), flip=True)
        for i, j in ((-1, 0), (0, -1)):                                          # 内腔两侧和里子接上
            q, f = np.concatenate([self.lin[i], k[self.nt:, j]]), [[0, 2, 3], [0, 3, 4, 1]]
            self.B.add("gusset", q, f if j else mesh.flip(f), [(0, 0), (1, 0), (0, .5), (.5, .6), (1, .5)])
        e, h = self.lin[:, -1], len(self.lin) // 2
        v, f = ladder(np.concatenate([k[-1:, -1], e[:h + 1]]), np.concatenate([k[-1:, 0], e[h:][::-1]]))
        v = v * [1.03, 1, 1] + [0, 0, .12]                                       # 比里子的底高一点，互相插住
        self.B.add("insole", v, mesh.flip(f), v[:, 1::-1] * .3)


def strap_edges(c, t):
    """横带前沿、后沿的 y，两头四个角收圆。贴图上的缝影也照这条线画。"""
    k = np.abs(t) / c.strap_half
    a, b = (c.strap_y[i] + c.strap_sweep[i] * k ** 1.35 for i in (0, 1))
    nip = np.interp(c.strap_half - np.abs(t), [0, .34, 1.1], [.09, .015, 0]) * (b - a)
    return a + nip, b - nip


def strap(L, B, c):
    """横带：压在鞋面上的一条皮，正中挖一个菱形口。沿 t 横跨脚背，沿 c 从前沿到后沿。"""
    T, th, (sl, sh) = c.strap_half, c.strap_thick, c.slot
    ts = np.array([0, sl * .25, sl * .5, sl * .75, sl, *np.linspace(sl, T - .34, 11)[1:], T])
    ts = np.concatenate([-ts[:0:-1], ts])
    edge = strap_edges(c, ts)
    gap = np.where(np.abs(ts) < sl - .01, sh * (1 - np.minimum(np.abs(ts) / sl, 1)) ** .85, 0) / 3.0
    #        前沿根 前沿  斜面  肉      口前唇   口后唇  肉    斜面   后沿  后沿根
    lane = [(0, -.05), (0, th * .66), (.024, th), (.27, th), (.5, th), (.5, th), (.73, th), (.976, th), (1, th * .66), (1, -.05)]
    C, off = (np.repeat(np.array([q[i] for q in lane])[None], len(ts), 0) for i in (0, 1))
    C = C + gap[:, None] * np.array([0, 0, 0, -.45, -1, 1, .45, 0, 0, 0])
    off[[0, -1], 1:-1] = np.minimum(off[[0, -1], 1:-1], th * .66)
    C, off = np.concatenate([C[:1], C, C[-1:]]), np.concatenate([np.full((1, 10), -.05), off, np.full((1, 10), -.05)])
    ts, gap = np.concatenate([ts[:1], ts, ts[-1:]]), np.concatenate([[0], gap, [0]])
    e0, e1 = (np.concatenate([e[:1], e, e[-1:]]) for e in edge)
    tt = np.repeat(ts[:, None], 10, 1)
    G = L.over(mix(e0[:, None], e1[:, None], C), tt, off)
    W = arc(G[len(G) // 2 + 3])                                                  # 口子外面那列的宽度当摊平坐标
    X = tt.copy()
    X[0], X[-1] = X[0] - .2, X[-1] + .2
    Y = np.repeat(W[None], len(ts), 0) + 3.0 * gap[:, None] * np.array([0, 0, 0, -.45, -1, 1, .45, 0, 0, 0])
    n = 10
    F = [[i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1] for i in range(len(ts) - 1) for j in range(9) if j != 4]
    shut = gap <= 0
    F = [[q - 1 if q % n == 5 and shut[q // n] else q for q in f] for f in F]       # 口子两头焊上
    V, xy, t_, c_, pit = [G.reshape(-1, 3)], [np.stack([X, Y], -1).reshape(-1, 2)], [tt.ravel()], [Y.ravel()], [np.zeros(G.shape[0] * n)]
    # 口子的壁和底
    op = np.nonzero(~shut)[0]
    op = np.concatenate([[op[0] - 1], op, [op[-1] + 1]])
    n0, lip = len(ts) * n, []
    for s, j in ((1, 4), (-1, 5)):
        cc, k = C[op, j] + s * np.minimum(.02, gap[op] * .5), np.arange(len(op)) + n0
        V.append(L.over(mix(e0[op], e1[op], cc), ts[op] * .985, th - .14)), xy.append(np.stack([X[op, 0], Y[op, j] + s * np.minimum(.06, gap[op] * 1.5)], -1))
        t_.append(ts[op]), c_.append(Y[op, j]), pit.append(np.ones(len(op)))
        top = [i * n + (4 if shut[i] else j) for i in op]
        F += [[top[i], k[i], k[i + 1], top[i + 1]][::-s] for i in range(len(op) - 1)]
        lip.append(k)
        n0 += len(op)
    F += [[lip[0][i], lip[0][i + 1], lip[1][i + 1], lip[1][i]] for i in range(len(op) - 1)]
    V, xy, t_, c_, pit = (np.concatenate(q) for q in (V, xy, t_, c_, pit))
    B.add("strap", V, F, xy, t=t_, c=c_, pit=pit)
    c.strap_w = W


def sole(L, B, c):
    """大底：台面、侧壁、底面；rows 是 (往里收, 从哪条线算, 高度差)；后跟另做一块。"""
    sp, m = L.sp, c.side

    def side(a0, a1):
        a = np.linspace(a0, a1, 1201)
        d = dense(L.o(a % 1), 3.2)
        return np.interp(np.linspace(0, d[-1], m + 1), d, a)
    a, b = side(0, L.tip), side(1, L.tip)
    for q, k in ((a, 1), (b, -1)):                                                # 有折角的地方一定要有一列
        for y in c.snap:
            i = np.argmin(np.abs(L.o(q % 1)[:, 1] - y) + 9 * (np.arange(len(q)) == 0) + 9 * (np.arange(len(q)) == len(q) - 1))
            q[i] = L.at_y(y, k, False)
    a = np.concatenate([a, b[::-1][1:]])                                           # 外侧往前、内侧往回，首尾重合
    y = np.clip(L.o(a % 1)[:, 1], sp.top[0, 0], sp.top[-1, 0])
    G = np.stack([np.column_stack([L.outline(a, i(y) if callable(i) else i), (L.zt(y) if k == "t" else L.zb(y)) + (h(y) if callable(h) else h)])
                  for i, k, h in c.sole_rows(L)], 1)
    s, r = along(G, 2)
    q = np.concatenate([np.zeros((len(s), 1)), np.cumsum(np.linalg.norm(np.diff(G, axis=1), axis=-1), 1)], 1)
    X = grid2(s, r[-1] - r)
    X[..., 0] *= min(1, (SHEET[0] - .4) / s[-1])                                 # 大鞋一圈比图集还长就压一点
    B.sheet("welt", G, X, flip=True, s=np.repeat((s - s[m])[:, None], len(r), 1), b=np.repeat(np.minimum(s, s[-1] - s)[:, None], len(r), 1),
            r=q, hb=np.maximum(q[:, -2:-1] - q, 0))                               # s 从鞋尖量，b 从后跟正中量
    v, f = ladder(G[:m + 1, -1], G[m:, -1][::-1])                                 # 底板和侧壁翻进来的那圈共点
    B.add("under", v, f, v[:, 1::-1])
    if c.heel:
        heel(L, B, c, a)


def heel(L, B, c, cols):
    """跟：D 形的一块，前脸略凹、往前上方斜。接缝放在前脸正中，藏在脚弓底下。cols 是大底的列，跟着它分段，相交的那条线才平直。"""
    yb, slope, bow = c.heel
    a, e = L.at_y(yb + .32, -1, False), L.at_y(yb + .32, 1, False)
    a = np.concatenate([[a], cols[cols > a + .005], 1 + cols[(cols > 0) & (cols < e - .005)], [1 + e]])

    def ring(inset, z, dy):
        o, y = L.outline(a, inset), yb + dy
        o[:, 1] = np.maximum(o[:, 1], y + .32)
        ul, um = o[-1, 0], o[0, 0]
        face = lambda t: (mix(ul, um, t), y + bow * 4 * t * (1 - t))
        q = np.concatenate([[face(.5), face(.7), (um + .36, y), (um + .10, y + .09)], o, [(ul - .10, y + .09), (ul - .36, y), face(.3), face(.5)]])
        return np.column_stack([q, z(np.clip(q[:, 1], -17, 7.5)) + .12 if callable(z) else np.full(len(q), z)])
    G = np.stack([ring(0, L.zb, 0), ring(-.06, .15, slope), ring(.08, 0, slope + .12), ring(.62, 0, slope + .45)], 1)
    s, r = along(G, 1)
    q = np.concatenate([np.zeros((len(s), 1)), np.cumsum(np.linalg.norm(np.diff(G, axis=1), axis=-1), 1)], 1)
    X = grid2(s, r[-1] - r)
    B.sheet("heel", G, X, flip=True, s=X[..., 0] - s[4 + np.argmin(np.abs(a - 1))], r=q, hb=np.maximum(q[:, -2:-1] - q, 0))
    q, n, k = G[:, -1], len(G), len(a)                                           # 前脸是凹的，从前脸往后弧搭横档才不会伸出去
    v, f = ladder(q[np.array([3, 2, 1, 0, n - 2, n - 3, n - 4])[np.linspace(0, 6, k).round().astype(int)]], q[4:4 + k])
    B.add("tread", v, mesh.flip(f), v[:, 1::-1])


class Slip(Upper):
    """室内鞋：没有 U 形缝，鞋面一整片圆过去；胶皮包头高出一层；鞋口一整圈滚边。"""

    def __init__(self, L, B, c):
        self.L, self.B, self.c = L, B, c
        self.nw, self.ns, self.nc = c.grid                                       # 横向、U 边每侧、其中包头占几格
        self.columns()
        self.throat()
        self.walls()
        self.dome()
        self.binding()

    def columns(self):
        super().columns()
        L, c = self.L, self.c
        s = arc(L.R)
        S, m = lambda a: np.interp(a, L.a, s), np.interp(L.toe, L.a, s)
        half = lambda k, n: np.concatenate([np.linspace(S(L.at_y(L.sp.join, k)), S(L.at_y(c.cap[0], k)), self.ns - self.nc + 1),
                                            np.linspace(S(L.at_y(c.cap[0], k)), n, self.nc + 1)[1:]])
        l, r = half(1, m - c.nose), half(-1, m + c.nose)[::-1]
        self.aF = np.interp(np.concatenate([l, np.linspace(m - c.nose, m + c.nose, self.nw + 1)[1:-1], r]), s, L.a)

    def foot(self, a):
        y = self.L.r(np.asarray(a) % 1)[..., 1]
        return (self.c.cuff - .14) * ramp(y, self.L.sp.join + .1, self.L.sp.join + 1.8)

    def slant(self, a, v):
        """后半圈同乐福鞋；前半圈让包头的后沿往后下方斜。"""
        F = self.aF
        i, j = self.ns - self.nc, self.ns + self.nw + self.nc
        bump = np.interp(a, [F[0], F[i], F[self.ns], F[self.ns + self.nw], F[j], F[-1]], [0, -1, 0, 0, 1, 0])
        return np.where((a > F[0]) & (a < F[-1]), a + bump * self.c.cap[1] / self.L.round * (1 - v) ** 1.1, super().slant(a, v))

    def throat(self):
        """鞋口前沿：从外侧接口往前绕过脚背到内侧接口，记成横跨坐标 (y, t)。"""
        L, c = self.L, self.c
        y0, tt = L.sp.join, np.linspace(0, 8, 801)
        ys = np.linspace(y0 - c.throat, y0, 12)

        def to(k):                                                               # 每个 y 处从脊线到上沿多远
            q, r = L.over(ys[:, None], tt[None] * k), L.r(L.at_y(ys, k))
            return tt[np.argmin(np.linalg.norm(q - r[:, None], axis=2), axis=1)]
        f = np.linspace(0, np.pi, 600)
        y = y0 - c.throat * np.sin(f)
        t = np.where(f < np.pi / 2, np.interp(y, ys, to(1)), np.interp(y, ys, to(-1))) * np.cos(f)
        d = arc(L.over(y, t))
        d = np.interp(np.linspace(0, d[-1], self.nw + 1), d, f)
        self.f, self.ty = d, np.column_stack([np.interp(d, f, y), np.interp(d, f, t)])

    def lip(self, r, off):
        """离鞋口前沿 r、往外 off 的点；r 在鞋面里量。"""
        L, (y, t), e = self.L, self.ty.T, .05
        P, N = L.over(y, t), L.over(y, t, 1.0) - L.over(y, t)
        A, B = (L.over(y + e, t) - L.over(y - e, t)) / (2 * e), (L.over(y, t + e) - L.over(y, t - e)) / (2 * e)
        U = unit(np.cross(N, unit(np.gradient(P, axis=0))))
        U = U * np.sign(U[len(U) // 2, 1])                                       # 朝鞋口里
        aa, ab, bb, ua, ub = ((p * q).sum(1) for p, q in ((A, A), (A, B), (B, B), (U, A), (U, B)))
        k = aa * bb - ab * ab
        return L.over(y - r * (ua * bb - ub * ab) / k, t - r * (ub * aa - ua * ab) / k, off)

    def walls(self):
        L, c, aB, aF, kM, kL = self.L, self.c, self.aB, self.aF, self.kM, self.kL
        e, i, j, self.corner = .16 / L.round, self.ns - self.nc, self.ns + self.nw + self.nc, ()
        lat, med = np.concatenate([aB[kL:-1], aF[:i + 1]]), np.concatenate([aF[j:], aB[1:kM + 1]])
        lat[[0, -1]] += [-e, e]
        med[[0, -1]] += [-e, e]
        for a in (lat, med):
            G, q, r = self.skin(a)
            X = np.repeat(along(G)[0][:, None], q.shape[1], 1)
            self.B.sheet("vamp", G, np.stack([X, q], -1), s=X, q=q, r=r)
            self.corner = (self.corner[0], G[0, -1]) if len(self.corner) else (G[-1, -1],)
        self.panel("counter", aB[kM:kL + 1], c.counter[2], 1)
        self.tip = self.panel("cap", aF[i:j + 1], c.cap[2], L.toe)[:, -1]

    def dome(self):
        """鞋面：前几行是包头，后面是帆布，最后一行就是鞋口前沿。"""
        L, c, nw, ns, nc = self.L, self.c, self.nw, self.ns, self.nc
        g, rim = np.zeros((ns + 1, nw + 1, 3)), L.r(self.aF)
        g[:, 0], g[:, -1], g[0], g[-1] = rim[:ns + 1][::-1], rim[ns + nw:], rim[ns:ns + nw + 1], self.lip(0, 0)
        # 包头的后沿：一条弧，正中靠前，两侧往后下方顺到鞋帮上
        w = np.linspace(1, -1, 201)
        q = np.column_stack([mix(g[nc, -1, 0], g[nc, 0, 0], (w + 1) / 2), mix(g[nc, -1, 1], g[nc, 0, 1], (w + 1) / 2) - c.cap[3] * (1 - w * w)])
        self.edge = q = np.column_stack([q, L.top(q[:, 0], q[:, 1])])
        d = arc(q)
        g[nc] = np.column_stack([np.interp(np.linspace(0, d[-1], nw + 1), d, q[:, i]) for i in range(3)])
        spread(L, g[:nc + 1])
        spread(L, g[nc:])
        N, (a, b) = L.top_n(g), (g[nc - 1:nc + 1])
        d, w = np.linalg.norm(b - a, axis=1)[:, None], self.tip
        # 包头：和鞋帮那圈的上沿共用边，后沿也是三道收下去
        G = np.concatenate([g[:nc] + N[:nc] * c.cap[2], [b + (a - b) * .24 / d + N[nc] * c.cap[2], b + (a - b) * .07 / d + N[nc] * c.cap[2] * .92, b]])
        m = len(w)
        G[0] = w[nc + 2:m - nc - 2]
        G[:, 0], G[:, -1] = w[:nc + 3][::-1], w[m - nc - 3:]
        self.B.sheet("dome", G, unroll(L, G) * [1, -1], flip=True)
        G = g[nc:].copy()
        G[0] += (a - b) * .12 / d - N[nc] * .02
        G[0, 0], G[0, -1] = self.corner                                          # 和鞋帮塞在包头底下的那一角是同一点，不然有一丝缝
        self.B.sheet("top", G, unroll(L, g[nc:]) * [1, -1], flip=True)
        self.g = g

    def cap_edge(self):
        """包头后沿的线：内侧鞋帮 -> 鞋面 -> 外侧鞋帮，画贴图用。"""
        L, F, v = self.L, self.aF, np.linspace(0, 1, 60)[:, None]
        side = lambda a: L.wall(self.slant(np.full((60, 1), a), v).ravel(), v)[0][:, 0]
        q = self.edge
        return np.concatenate([side(F[self.ns - self.nc]), np.column_stack([np.interp(np.linspace(0, 200, 400), np.arange(201), q[:, i]) for i in range(3)]),
                               side(F[self.ns + self.nw + self.nc])])

    def binding(self):
        """鞋口滚边和里子：一整圈，后面贴着鞋帮，前面贴着鞋面。"""
        L, c, aB = self.L, self.c, self.aB
        lift = c.counter[2] * ramp(aB, aB[self.kM] - .02, aB[self.kM] + .01) * (1 - ramp(aB, aB[self.kL] - .01, aB[self.kL] + .02))
        rows = []
        for r, off, k in c.collar:
            p, n, _, tv = L.wall(aB, r=np.full((len(aB), 1), max(r, 0)))
            p, n, tv = p[:, 0], n[:, 0], tv[:, 0]
            rows.append(np.concatenate([p + n * (off + lift * k)[:, None] - tv * min(r, 0), self.lip(r, off)[1:-1]]))
        p, n, _, _ = L.wall(aB, np.array([c.lining[0]]))
        p = p[:, 0] - n[:, 0] * c.lining[1]
        f = self.f[1:-1]
        h = np.cos(f)
        low = np.column_stack([np.where(h > 0, p[-1, 0], -p[0, 0]) * h, L.sp.join - 3.8 * np.sin(f), np.full(len(f), p[-1, 2])])
        rows.append(np.concatenate([p, low]))
        G = np.stack(rows, 1)
        n = len(G)                                                               # 两头接口处抹圆
        d = np.minimum(np.abs(np.arange(n) - len(aB) + 1), np.minimum(np.arange(n), n - np.arange(n)))
        w = np.exp(-(d / 1.6) ** 2)[:, None, None]
        G = G * (1 - w) + gaussian_filter1d(G, 1.1, axis=0, mode="wrap") * w
        G = np.concatenate([G, G[:1]])
        s, r = along(G, 1)
        k = len(rows) - 2
        r[-1] = r[k] + .5
        X = grid2(s, r)
        self.B.sheet("cuff", G, X, s=X[..., 0] - np.interp(1, aB, s[:len(aB)]), r=X[..., 1])
        self.cuff_r = r
        e, o = G[:-1, -1], int(np.argmin(abs(aB - 1)))
        k = np.arange(len(e) // 2 + 1)
        v, f = ladder(e[(o - k) % len(e)], e[(o + k) % len(e)])
        v = v * [1.03, 1, 1] + [0, 0, .12]
        self.B.add("insole", v, f, v[:, 1::-1] * .3)


def band(L, B, c):
    """松紧带：两头缝在鞋口里面，从袜子上跨过去。"""
    T, th, (sweep, dip) = c.band_half, c.band_thick, c.band_shape
    ts = np.linspace(-T, T, c.band_n + 1)
    y0, y1 = (c.band_y[i] + sweep * (np.abs(ts) / T) ** 1.6 for i in (0, 1))
    lane = np.array([(.05, 0), (0, .5), (.05, 1), (.5, 1), (.95, 1), (1, .5), (.95, 0), (.05, 0)])
    off = lane[None, :, 1] * th + (c.band_lift - dip * ramp(np.abs(ts), 2.9, 4.7))[:, None]
    G = L.over(mix(y0[:, None], y1[:, None], lane[None, :, 0]), np.repeat(ts[:, None], 8, 1), off)
    s, r = along(G)
    X = grid2(s, r)
    B.sheet("band", G, X, flip=True, t=np.repeat(ts[:, None], 8, 1), c=X[..., 1])
    c.band_r = r


def loafer_shape():
    """乐福鞋：圆头，后跟中段鼓、上口往里收。"""
    out, rim = OUT.copy(), RIM.copy()
    out[[0, 1, 7, 8, 9, 10, 11, 12, 13, 19]] = [[0, 7.80], [2.66, 6.88], [4.56, -10.0], [3.86, -12.85], [2.40, -15.30], [-.32, -16.62], [-2.82, -15.40], [-4.06, -12.95], [-4.56, -10.0], [-2.58, 6.88]]
    rim[:6] = [[0, 6.68, 9.99], [1.98, 5.98, 9.52], [3.12, 3.80, 8.24], [3.58, .90, 7.00], [3.62, -2.00, 6.17], [3.50, -4.80, 5.79]]
    rim[8:13] = [[2.36, -12.40, 5.06], [1.28, -14.05, 4.84], [-.30, -14.80, 4.74], [-1.72, -14.12, 4.86], [-2.66, -12.40, 5.10]]
    rim[16:] = [[-3.42, -2.00, 6.38], [-3.36, .90, 7.13], [-2.94, 3.80, 8.31], [-1.92, 5.98, 9.54]]
    return Shape(out, rim, lean=(.10, .12, .20, .27, .34), close=(83, 78, 52))


def round_shape():
    """鞋头更圆更鼓的乐福鞋：U 形缝退后、抬高，鞋头的帮子往外鼓，正面看是一个圆包。"""
    s = loafer_shape()
    s.rim[7:14] = [[2.94, -9.80, 5.86], [2.24, -11.70, 5.86], [1.22, -13.00, 5.74], [-.30, -13.55, 5.68], [-1.68, -13.05, 5.76], [-2.56, -11.70, 5.92], [-3.06, -9.80, 5.96]]
    s.ridge[:5] = [[-13.55, 5.68], [-12.6, 6.22], [-11.4, 6.50], [-9.9, 6.80], [-8.3, 7.24]]
    s.lean = (.55, .30, .22, .27, .34)
    return s


def penny_shape():
    """Claude 那双：照设定图侧面量的。跟高四厘米，鞋头微微翘起；U 形缝一直包到鞋头，正中高、两侧低；鞋口一条直线斜上去，鞋舌立着。"""
    s = loafer_shape()
    s.out[7:14] = [[4.56, -9.9], [3.95, -12.6], [2.55, -14.95], [-.32, -16.2], [-2.95, -15.05], [-4.12, -12.7], [-4.56, -9.9]]
    s.rim[:] = [[0, 6.68, 10.65], [1.98, 5.98, 10.30], [3.12, 3.80, 9.40], [3.58, .90, 8.25], [3.62, -2.00, 7.10], [3.46, -4.80, 6.02],
                [3.22, -7.50, 5.05], [2.98, -10.0, 4.66], [2.36, -12.10, 4.98], [1.24, -13.55, 5.46], [-.30, -14.15, 5.66], [-1.72, -13.60, 5.48],
                [-2.66, -12.10, 5.02], [-3.02, -10.0, 4.74], [-3.22, -7.50, 5.15], [-3.32, -4.80, 6.12], [-3.42, -2.00, 7.20], [-3.36, .90, 8.32],
                [-2.94, 3.80, 9.44], [-1.92, 5.98, 10.32]]
    s.ridge = np.array([[-14.15, 5.66], [-13.2, 6.16], [-11.8, 6.52], [-10.0, 6.95], [-8.6, 7.48], [-7.3, 8.18], [-6.1, 8.95], [-4.8, 9.95], [-3.6, 10.92], [-2.4, 11.7]])
    s.top = np.array([[-17.0, 3.0], [-16.2, 2.72], [-14.9, 2.30], [-13.5, 1.92], [-11.8, 1.58], [-10.0, 1.42], [-8.2, 1.40], [-6.5, 1.55], [-4.7, 1.95],
                      [-2.9, 2.50], [-1.2, 3.00], [.6, 3.45], [2.4, 3.75], [5.0, 4.05], [7.5, 4.20]])
    s.low = np.array([[-17.0, 1.70], [-16.2, 1.42], [-14.9, .95], [-13.5, .50], [-11.8, .14], [-10.0, 0], [-8.2, 0], [-6.5, .12], [-4.7, .60],
                      [-2.9, 1.20], [-1.2, 1.75], [.6, 2.20], [2.4, 2.50], [5.0, 2.80], [7.5, 2.95]])
    s.wing = ((3.12, 5.75), (3.06, 6.50), (2.92, 7.60), (2.7, 8.9))
    s.lean, s.full = (.34, .24, .20, .27, .34), (.46, .46, .34)
    return s


@dataclass
class Cut:
    """款式参数，厘米。"""
    shape: Shape = field(default_factory=loafer_shape)
    grid: tuple = (14, 7, 4)                  # 鞋面横向、U 形缝每侧、鞋舌的格数
    nose: float = 2.9                         # 鞋头圆弧占 U 形缝的半长
    back: int = 26                            # 后半圈列数
    rows: tuple = (0, .15, .34, .53, .71, .87, 1)
    counter: tuple = (3.1, 2.7, .085)         # 后跟片：上端的 y、下端往前斜多少、厚
    cuff: float = .80                         # 滚边宽
    collar: tuple = ((.80, 0, 0), (.77, .075, 1), (.10, .10, 1), (-.02, -.04, 0), (.10, -.24, 0), (1.1, -.32, 0))
    puff: tuple = None                        # 海绵领口往前消下去的一段：离接口 (起, 止)、最前端剩几成宽
    lining: tuple = ((.04, .54),)
    seam: float = .38
    ridge: float = .17
    ridge_profile: tuple = ((1, 0), (.82, .62), (.46, 1), (.14, .66), (0, -.15))
    tongue_thick: float = .30
    tongue_soft: float = 12
    strap_half: float = 6.3
    strap_y: tuple = (-8.35, -5.75)
    strap_sweep: tuple = (1.35, 1.75)
    strap_thick: float = .27
    slot: tuple = (2.15, .24)
    side: int = 32
    snap: tuple = ()                          # 大底必须有一列的 y
    heel: tuple = (.35, .55, .35)             # 跟：前脸的 y、往下往后斜多少、凹多少
    sewn: bool = True                         # 画不画针脚；抛光的皮面上只有缝，没有线
    shine: tuple = ((-.1, 2.9, 1.0, 0), (-8.9, 3.4, .85, 0), (8.7, 3.2, .75, 0))      # 鞋帮上的亮片：沿缝的位置、半长、尖垂多少、离缝多远

    def cuff_at(self, y):
        """滚边在 y 处的宽，和鼓起来几成。"""
        if not self.puff:
            return np.full(np.shape(y), self.cuff), np.ones(np.shape(y))
        a, b, end = self.puff
        k = ramp(y, self.shape.join + a, self.shape.join + b)
        return self.cuff * mix(end, 1, k), k

    def sole_rows(self, L):
        lg = lambda y: L.ledge(y) + .12
        return [(lg, "t", -.04), (.11, "t", 0), (0, "t", -.11), (.05, "b", .15), (.20, "b", 0), (.55, "b", 0)]


def inset(out, d):
    """大底边沿整圈往里收 d。"""
    k = Last(Shape(out=out)).k[:-1]
    c = CubicSpline(np.append(k, 1), np.vstack([out, out[:1]]), bc_type="periodic")
    t = unit(c(k, 1))
    return out + np.stack([t[:, 1], -t[:, 0]], -1) * d


def slip_shape():
    """室内鞋：平底、鞋面贴着脚背、鞋口开得大。"""
    rim = RIM.copy()
    rim[:6] = [[0.0, 6.80, 8.95], [1.98, 6.02, 8.55], [3.06, 3.75, 7.50], [3.46, .90, 6.55], [3.50, -2.00, 6.05], [3.42, -4.80, 5.98]]
    rim[15:] = [[-3.30, -4.80, 6.16], [-3.32, -2.00, 6.22], [-3.26, .90, 6.66], [-2.90, 3.75, 7.56], [-1.92, 6.02, 8.57]]
    ridge = np.array([[-15.10, 4.86], [-14.0, 5.30], [-12.0, 5.78], [-10.0, 6.20], [-8.3, 6.72], [-7.0, 7.32], [-5.7, 8.08],
                      [-4.4, 9.00], [-3.1, 10.0], [-2.0, 11.0]])
    top = np.array([[-17.0, 2.05], [-15.5, 1.78], [-13.5, 1.62], [-11.5, 1.55], [-9.0, 1.54], [-6.5, 1.56], [-4.0, 1.62],
                    [-1.5, 1.70], [1.0, 1.78], [4.0, 1.86], [7.5, 1.95]])
    low = np.array([[-17.0, .50], [-15.5, .22], [-13.5, .06], [-11.5, 0], [-9.0, 0], [-6.5, 0], [-4.0, 0], [-1.5, 0], [1.0, 0], [4.0, 0], [7.5, .06]])
    return Shape(inset(OUT, .26), rim, ridge, top, low, ledge=(.24, .22, .20), join=-4.7)


@dataclass
class SlipCut(Cut):
    shape: Shape = field(default_factory=slip_shape)
    grid: tuple = (12, 7, 2)
    back: int = 24
    rows: tuple = (0, .20, .42, .64, .84, 1)
    counter: tuple = (4.9, 1.3, .07)
    cuff: float = .46
    collar: tuple = ((.44, 0, 1), (.40, .07, 1), (.15, .11, 1), (-.05, 0, 0), (.08, -.17, 0))
    lining: tuple = (.06, .50)
    cap: tuple = (-12.0, 1.9, .10, .7)        # 包头：后沿在上沿处的 y、到大底往后斜多少、高出多少、正中往前弯多少
    throat: float = 2.7                       # 鞋口前沿比两侧接口靠前多少
    band_half: float = 5.7
    band_thick: float = .26
    band_y: tuple = (-5.50, -3.60)
    band_shape: tuple = (.75, .50)
    band_lift: float = .02
    band_n: int = 14
    side: int = 22
    heel: object = None

    def sole_rows(self, L):
        lg = lambda y: L.ledge(y) + .12
        return [(lg, "t", -.04), (.07, "t", 0), (0, "t", -.09), (0, "b", .52), (-.06, "b", .42), (-.05, "b", .14), (.12, "b", 0), (.50, "b", 0)]


def sport_shape():
    """运动鞋：厚底往外撇、鞋头鼓、鞋口垫海绵，两侧鞋帮抬到最上一个鞋眼，脚踝那里凹下去，鞋舌再高出一截。"""
    rim = np.array([
        [0.0, 7.02, 11.50], [2.12, 6.48, 11.12], [3.22, 4.05, 8.85], [3.60, 1.10, 8.05], [3.42, -1.60, 9.15], [2.86, -4.20, 9.35],
        [2.92, -7.10, 7.80], [3.18, -10.10, 6.80], [2.78, -12.80, 6.36], [1.52, -14.75, 6.34], [-0.30, -15.48, 6.36],
        [-1.98, -14.80, 6.36], [-3.02, -12.80, 6.41], [-3.26, -10.10, 6.95], [-2.88, -7.10, 7.95], [-2.76, -4.20, 9.48],
        [-3.26, -1.60, 9.30], [-3.40, 1.10, 8.20], [-3.02, 4.05, 8.95], [-2.05, 6.48, 11.14]])
    ridge = np.array([[-15.48, 6.36], [-14.2, 6.94], [-12.2, 7.42], [-10.2, 7.86], [-8.6, 8.38], [-7.0, 9.10], [-5.7, 9.86],
                      [-4.4, 10.80], [-3.5, 11.66], [-2.8, 12.58], [-2.3, 13.55], [-1.9, 14.6]])
    top = np.array([[-18.4, 3.92], [-17.25, 3.86], [-16.8, 3.36], [-15.0, 3.20], [-12.0, 3.10], [-9.0, 3.14], [-6.0, 3.28],
                    [-3.0, 3.54], [0.0, 3.90], [3.0, 4.26], [5.5, 4.46], [8.4, 4.54]])
    low = np.array([[-18.4, 1.10], [-16.6, .55], [-15.0, .20], [-13.0, .03], [-11.0, 0], [-6.0, 0], [-2.3, 0],
                    [-1.5, .50], [1.5, .56], [2.4, 0], [5.6, 0], [7.4, .28], [8.4, .55]])
    out = inset(OUT, -.32) * [1.0, 1.035]
    return Shape(out, rim, ridge, top, low, ledge=(.66, .50, .78), crown=(2.2, 3.0), join=-3.6, tongue=(-2.12, -2.12, -2.15, -2.25, -2.6),
                 wing=((2.62, 9.65), (2.66, 11.7), (2.62, 14.0), (2.5, 15.6)))


@dataclass
class SportCut(Cut):
    shape: Shape = field(default_factory=sport_shape)
    grid: tuple = (10, 7, 4)
    back: int = 24
    rows: tuple = (0, .22, .45, .68, .86, 1)
    counter: tuple = (2.6, 3.4, .10)
    cuff: float = 1.35
    collar: tuple = ((1.35, 0, 1), (1.30, .07, 1), (.80, .24, 1), (.20, .20, 1), (-.10, -.04, 0), (.12, -.34, 0), (1.0, -.44, 0))
    lining: tuple = ((.05, .60),)
    puff: tuple = (.1, 2.6, .45)
    seam: float = .42
    ridge: float = .10
    ridge_profile: tuple = ((1, 0), (.90, .80), (.45, 1), (.10, .85), (0, -.15))
    tongue_thick: float = .80
    tongue_soft: float = 7
    stay_in: tuple = ((1.85, -3.05), (1.70, -5.0), (1.50, -7.0), (1.32, -8.6), (.95, -9.5), (0, -9.85))      # 鞋眼片内沿 (t, y)，外侧端 -> 正中
    stay_out: tuple = ((3.20, -2.45), (4.85, -3.05), (5.00, -4.6), (4.10, -6.9), (2.72, -9.1), (1.45, -10.6), (0, -11.2))
    stay_thick: float = .22
    stay_n: int = 9
    holes: tuple = (-9.0, -7.7, -6.4, -5.1, -3.8)                                                        # 鞋眼的 y
    lace: tuple = (.50, .25)
    side: int = 22
    snap: tuple = (-17.25, -16.8, -2.3, -1.5, 1.5, 2.4)
    heel: object = None

    def sole_rows(self, L):
        lg = lambda y: L.ledge(y) + .12
        back = lambda y: .10 + .30 * ramp(y, 3.5, 8.0) + .14 * ramp(-y, 14.5, 18.0)      # 上口往里收，越靠两头越明显
        flare = lambda y: .20 * ramp(y, 1.0, 8.0) + .12 * ramp(-y, 6.0, 12.0)            # 下口往外撇
        return [(lg, "t", -.04), (lambda y: back(y) + .13, "t", 0), (back, "t", -.13), (lambda y: back(y) * .8 + .10, "t", -1.10),
                (lambda y: -.08 - flare(y) * .7, "b", .95), (lambda y: -.12 - flare(y), "b", .30), (lambda y: .06 - flare(y), "b", 0), (.60, "b", 0)]


def stay(L, B, c):
    """鞋眼片：一块马蹄形的皮，盖住鞋帮和鞋舌的接口。返回两条边 (t, y) 的取值函数。"""
    def edge(q):
        q = np.array(q, float)
        p = mesh.catmull(np.concatenate([q, (q * [-1, 1])[-2::-1]]), 201)
        return p
    I, O = edge(c.stay_in), edge(c.stay_out)
    n = 2 * c.stay_n
    k = np.linspace(0, 1, 201)
    d = dense((I + O) / 2, 1.6)
    at = np.interp(np.linspace(0, d[-1], n + 1), d, k)
    pick = lambda p, u: np.column_stack([np.interp(u, k, p[:, i]) for i in (0, 1)])
    #        内沿根    内沿        斜面       肉         斜面       外沿        外沿根
    lane = [(.0, -.10), (0, .62), (.05, 1), (.45, 1), (.955, .95), (1, .55), (1, -.10)]
    a, b, m, th = pick(I, at), pick(O, at), len(lane), c.stay_thick
    C, off = (np.repeat(np.array([q[i] for q in lane])[None], n + 1, 0) for i in (0, 1))
    off = np.where(off < 0, off, off * th)
    C[[0, -1]] = .5 + (C[[0, -1]] - .5) * .93
    off[[0, -1], 1:-1] = np.minimum(off[[0, -1], 1:-1], th * .62)
    a, b = np.concatenate([a[:1], a, a[-1:]]), np.concatenate([b[:1], b, b[-1:]])
    C, off = np.concatenate([C[:1], C, C[-1:]]), np.concatenate([np.full((1, m), -.10), off, np.full((1, m), -.10)])
    q = a[:, None] + (b - a)[:, None] * C[..., None]
    G = L.over(q[..., 1], q[..., 0], off)
    # 摊平：横跨坐标本身就是近似等长的
    xy = np.stack([q[..., 0], q[..., 1] * 1.25], -1)
    e = np.zeros(q.shape[:2])
    e[:, [1, 2, 4, 5]] = [0, .08, .12, 0]
    side = unit(b - a)[:, None] * np.array([-.28, -.10, 0, 0, 0, .10, .28])[None, :, None]
    xy = xy + side
    xy[0], xy[-1] = xy[0] + [0, .35], xy[-1] + [0, .35]
    s = arc(q.mean(1))
    B.sheet("stay", G, xy * [-1, 1], flip=True, t=q[..., 0], y=q[..., 1], c=C, end=np.repeat(np.minimum(s, s[-1] - s)[:, None], m, 1))
    c.stay_edges = pick(I, k), pick(O, k)


def tube(P, N, w, h, close=False):
    """扁带子：沿 P 扫一个菱形截面，N 是带面朝向。返回 (段, 4, 3)，一圈四个点。"""
    T = unit(np.gradient(P, axis=0))
    N = unit(N - T * (N * T).sum(1, keepdims=True))
    S = np.cross(T, N)
    w = np.broadcast_to(w, len(P))[:, None]
    return np.stack([P + S * w / 2, P + N * h * .62, P - S * w / 2, P - N * h * .38], 1)


def laces(L, B, c):
    """交叉的鞋带和蝴蝶结。全部在横跨坐标里走线，自然贴着脚背；同样的几根共用一条贴图。"""
    w, h = c.lace
    half = c.stay_edges[0][:101]
    hole = lambda y: np.interp(y, half[::-1, 1], half[::-1, 0]) + .60                                       # 鞋眼离正中多远
    ys, base = c.holes, c.stay_thick + .02
    c.eyes = np.array([(hole(y) * k, y) for y in ys for k in (1, -1)])
    c.lace_on = []

    def run(name, path, x0, length, width=1.0, n=0):
        """path: (y, t, off) 的折线；n 给了就先圆滑再重采样。贴图上从 x0 起占 length 长。"""
        p = np.array(path, float)
        p = mesh.catmull(p, n) if n else p
        P = L.over(p[:, 0], p[:, 1], p[:, 2])
        G = tube(P, L.over(p[:, 0], p[:, 1], p[:, 2] + 1) - P, w * np.interp(np.linspace(0, 1, len(p)), np.linspace(0, 1, np.size(width)), np.ravel(width)), h)
        G = np.concatenate([G, G[:, :1]], 1)
        s, _ = along(G)
        X = grid2(s / s[-1] * length, np.arange(5) * .3)
        B.sheet(name, G, X + [x0, 0], flip=True, chart="lace", s=X[..., 0], c=X[..., 1], end=np.minimum(X[..., 0], length - X[..., 0]))
        c.lace_on.append(L.over(p[:, 0], p[:, 1], 0))
    e = np.linspace(0, 1, 5)
    bar = lambda ya, yb, ta, tb, up: np.column_stack([mix(ya, yb, e), mix(ta, tb, e), base + up * np.sin(np.pi * e) - .12 * (np.abs(e - .5) > .49)])
    run("lace", bar(ys[0], ys[0], hole(ys[0]), -hole(ys[0]), .06), 0, 4.8)
    for i in range(len(ys) - 1):
        a, b = ys[i], ys[i + 1]
        k = 1 if i % 2 else -1
        run("lace", bar(a, b, hole(a) * k, -hole(b) * k, .03), 0, 4.8)
        run("lace", bar(a, b, -hole(a) * k, hole(b) * k, .22), 0, 4.8)
    y0 = ys[-1] - .40
    for k in (1, -1):
        loop = [(0, .20, .52), (.44, 1.15, .78), (.46, 2.25, .92), (-.02, 3.25, .90), (-.92, 3.82, .74), (-1.68, 3.52, .60),
                (-1.70, 2.65, .58), (-1.06, 1.45, .60), (-.12, .25, .50)]
        run("bow", [(y0 + a, b * k, d) for a, b, d in loop], 5.2, 11.5, (.8, 1, 1.05, 1, .95, 1, 1, 1, .8), 14)
        tail = [(-.10, .15, .50), (-1.05, .62, .70), (-2.25, 1.02, .66), (-3.45, 1.62, .56), (-4.05, 2.02, .50)]
        run("bow", [(y0 + a, b * k, d) for a, b, d in tail], 17.1, 5.0, (.8, 1, 1, 1, .9))
    p = [(y0 + .02, t, .60 + d) for t, d in ((.50, -.12), (.30, .04), (-.30, .04), (-.50, -.12))]
    h = h * 1.9
    run("bow", p, 22.5, 1.2, (.95, 1.8, 1.8, .95))


# ---- 贴图 -------------------------------------------------------------------------------------------
SHEET = (60.0, 30.0)                                                            # 图集多大，厘米


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255


def soft(x, a, b):
    """a 处 0、b 处 1 的线性过渡，画硬边用很窄的 a..b。"""
    return np.clip((x - a) / (b - a), 0, 1)


def line(d, w, e=.018):
    """离中线 d、线宽 w 的一笔。"""
    return soft(np.abs(d), w / 2 + e, w / 2 - e)


def lay(c, color, m):
    color = rgb(color) if isinstance(color, str) else color
    return c + (color - c) * np.asarray(m)[..., None]


def stitch(s, d, pitch=.40, length=.25, w=.062):
    """沿 s 走的一排针脚，d 是离针脚线的距离。"""
    u = (s / pitch - np.floor(s / pitch) - .5) * pitch
    return soft(np.hypot(np.maximum(np.abs(u) - length / 2, 0), d), w / 2 + .016, w / 2 - .016)


def raster(q, N, k, W, H):
    """把一块零件铺到图上：返回 (行, 列, {属性: 每像素的值})。N 是顶点法线，X、Y 是图集坐标（厘米）。"""
    x = q["xy"] * k - .5
    x[:, 1] = H - 1 - x[:, 1]
    names = list(q["attr"])
    A = np.column_stack([q["v"], N] + [q["attr"][n] for n in names]).astype(np.float32)
    R, C, D = [], [], []
    for f in q["f"]:
        for t in ((f[0], f[1], f[2]), (f[0], f[2], f[-1]))[:len(f) - 2]:
            a, b, c = x[list(t)]
            x0, y0 = np.maximum(np.floor(np.minimum(np.minimum(a, b), c)).astype(int), 0)
            x1, y1 = np.ceil(np.maximum(np.maximum(a, b), c)).astype(int) + 1
            det = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            if abs(det) < 1e-9:
                continue
            X, Y = np.meshgrid(np.arange(x0, min(x1, W)), np.arange(y0, min(y1, H)))
            v = ((X - a[0]) * (c[1] - a[1]) - (Y - a[1]) * (c[0] - a[0])) / det
            w = ((b[0] - a[0]) * (Y - a[1]) - (b[1] - a[1]) * (X - a[0])) / det
            m = (v > -1e-4) & (w > -1e-4) & (v + w < 1 + 1e-4)
            v, w = v[m][:, None].astype(np.float32), w[m][:, None].astype(np.float32)
            R.append(Y[m]), C.append(X[m]), D.append(A[t[0]] * (1 - v - w) + A[t[1]] * v + A[t[2]] * w)
    D = np.concatenate(D)
    out = {n: D[:, 6 + i] for i, n in enumerate(names)}
    out["P"], out["N"] = D[:, :3], unit(D[:, 3:6])
    R, C = np.concatenate(R), np.concatenate(C)
    out["X"], out["Y"] = C / k, (H - 1 - R) / k
    return R, C, out


def paint(B, brush, path, size=2048):
    """逐块上色，两倍大小画完缩小，接缝外再往外延几个像素。"""
    from PIL import Image
    from scipy.ndimage import distance_transform_edt
    W, H = 2 * size, int(2 * size * SHEET[1] / SHEET[0])
    img, on = np.zeros((H, W, 3), np.float32), np.zeros((H, W), bool)
    v, f, _ = B.join()
    N = np.split(parts.normals(v * .01, f), np.cumsum([len(q["v"]) for q in B.items])[:-1])
    for q, n in zip(B.items, N):
        r, c, a = raster(q, n, W / SHEET[0], W, H)
        img[r, c] = np.clip(brush(q["name"], a), 0, 1)
        on[r, c] = True
    d, (i, j) = distance_transform_edt(~on, return_indices=True)
    near = d < 24
    img[near] = img[i[near], j[near]]
    img[~near] = img[on].mean(0)
    Image.fromarray((img * 255 + .5).astype(np.uint8)).resize((size, H // 2), Image.LANCZOS).save(path)
    return path


@dataclass
class Leather:
    """乐福鞋的配色。"""
    base: str = "#5F4842"
    dark: str = "#322526"                     # 暗部
    light: str = "#826B69"                    # 亮部
    gleam: str = "#B99D95"                    # 高光块
    core: str = "#EDE0DB"                     # 高光心
    ink: str = "#251A1A"                      # 缝和边的线
    thread: str = "#856B64"
    sole: str = "#4B3935"
    tread: str = "#372C29"
    lining: str = "#302526"
    insole: str = "#4A3939"
    sink: float = .34                         # 侧面往下沉多深


def star(s, r, at, arm, drop, tail=2.4, thick=.30):
    """高光块：贴着缝的一条细长亮片，中间往下垂一个尖。s 沿缝，r 离缝。返回 (整块, 亮心)。"""
    d = np.abs(s - at)
    a = np.clip(1 - d / arm, 0, 1)
    bot = thick * a ** .75 + drop * np.clip(1 - d / (.75 * drop), 0, 1) ** 1.8
    m = soft(r, -.01, .02) * soft(r, bot + .015, bot - .015) * (a > 0)
    in_ = .62 * thick * np.clip(1 - d / (.66 * arm), 0, 1) ** .75 + .62 * drop * np.clip(1 - d / (.66 * drop), 0, 1) ** 1.8
    c = soft(r, .05, .08) * soft(r, in_ + .015, in_ - .015) * (d < .64 * arm)
    return np.maximum(m, line(s - at, .13, .03) * soft(r, tail, tail * .45) * .45 * (r > 0)), c


def leaf(x, y, w):
    """两头尖的高光：x 从 0 走到 1，y 是横向距离，w 是最宽处。"""
    h = w / 2 * np.clip(4 * x * (1 - x), 0, 1) ** .55
    return soft(np.abs(y), h + .015, h - .015) * (h > .012)


def loafer_brush(L, c, k):
    """乐福鞋：每块零件怎么画。k 是 Leather。"""
    from scipy.spatial import cKDTree
    t = np.linspace(-c.strap_half, c.strap_half, 700)
    e, q = strap_edges(c, t), np.linspace(0, 1, 120)
    rim = cKDTree(np.concatenate([L.over(e[0], t), L.over(e[1], t)]))
    tail = cKDTree(np.concatenate([L.over(mix(e[0][i], e[1][i], q), t[i]) for i in (0, -1)]))
    ink, base, sewn = rgb(k.ink), rgb(k.base), float(c.sewn)

    def hide(a, low=0.0):
        """皮子的底色：朝上的面是固有色，越往侧面越深越红，设定图里就是这样沉下去的。low 是另外压暗多少。"""
        v = np.clip(.10 * a["N"][:, 0] + .42 * np.abs(a["N"][:, 1]) + .90 * a["N"][:, 2], 0, 1)          # 前后一样亮，后跟才不会黑下去
        x = lay(np.repeat(base[None], len(v), 0), k.light, .20 * soft(v, .25, 1.0) ** 1.6)
        return lay(x, k.dark, np.clip(low + k.sink * soft(v, .80, 0), 0, 1))

    def under_strap(x, a):
        d, z = rim.query(a["P"], workers=-1)[0], tail.query(a["P"], workers=-1)[0]
        x = lay(x, k.dark, .55 * np.exp(-(np.minimum(d, z) / .28) ** 2))
        return lay(x, ink, np.maximum(soft(d, .12, .08), soft(z, .07, .04)))

    def brush(name, a):
        P = a["P"]
        if name in ("vamp", "counter"):
            s, q, r = a["s"], a["q"], a["r"]
            x = hide(a, .24 * soft(q, 3.6, 0) + .24 * soft(q, 1.4, 0) + .10 * soft(r, 1.0, .3))
            if name == "vamp":
                f = soft(P[:, 1], -5.0, -7.5)                                    # 只有前半圈收进 U 形缝
                w = np.min([np.abs(s - at) for at in (-.1, -8.9, 8.7)], 0)        # 亮片之间映着暗处，贴着边条又反上来一线亮
                x = lay(x, k.dark, .30 * soft(q, .75, .95) * soft(q, 3.2, 1.2) * soft(w, .4, 2.1) * soft(np.abs(s), 9.5, 5.5) * f)
                x = lay(x, k.light, .30 * soft(q, .95, .75) * soft(q, .3, .5) * soft(np.abs(s), 9.5, 6.5) * f)
                for at in (-.1, -8.9, 8.7):
                    x = lay(x, k.light, .45 * np.exp(-((s - at) / .95) ** 2) * soft(q, .3, 1.0) * f)
                for at, arm, drop, far in c.shine:
                    m, h = star(s, r - .44 - far, at, arm, drop)
                    x = lay(x, k.gleam, (.22 * line(s - at, .16, .05) * soft(q, .45, 1.4) + .75 * leaf((s - at) / 1.0 + .5, q - .44, .13)) * f)
                    x = lay(lay(x, k.gleam, m * f), k.core, h * f)
                x = lay(x, ink, line(r - .38, .10) * f)
                x = under_strap(x, a)
            else:
                x = lay(x, k.light, .5 * np.exp(-((np.abs(s) - 4.3) / .55) ** 2))
                w = .42 * np.clip((4.4 - r) / 3.4, 0, 1) ** .6 + .02
                m = soft(np.abs(s), w + .05, w - .05) * soft(r, .90, .93)
                x = lay(x, k.light, .55 * np.exp(-(s / 1.1) ** 2) * soft(r, 5.5, 2.0))
                x = lay(x, k.gleam, m * soft(r, 4.4, 2.2))
                x = lay(x, k.core, soft(np.abs(s), w * .5 + .02, w * .5 - .02) * soft(r, .95, .98) * soft(r, 2.7, 2.3))
                y = np.abs(s) - 4.15 - .10 * (r - 1.8) ** 2
                w = .15 * np.sqrt(np.clip(1 - ((r - 1.75) / .85) ** 2, 0, 1))
                x = lay(x, k.gleam, soft(np.abs(y), w + .015, w - .015) * (w > 0))
                x = lay(x, k.light, .7 * soft(np.abs(y), .10, .04) * soft(r, 2.4, 2.8) * soft(q, .3, 1.2))
                d = a["e"]
                x = lay(x, ink, soft(d, .12, .08))
                x = lay(x, k.light, .75 * line(d - .165, .05))
                x = lay(x, k.dark, .55 * sewn * stitch(q, d - .36, w=.085))
                x = lay(x, k.thread, sewn * stitch(q, d - .36))
            x = lay(x, ink, soft(q, .27, .21))
            return lay(x, k.dark, .35 * soft(q, .55, .25))
        if name == "ridge":
            s, r, f = a["s"], a["r"], .4
            x = hide(a)
            x = lay(x, k.light, .7 * line(r - .23, .13, .03))
            for at, arm in ((-.1, 1.5), (-8.9, 1.6), (8.7, 1.5)):
                x = lay(x, k.core, .85 * line(r - .23, .07) * soft(np.abs(s - at), arm, arm * .7))
            x = lay(x, ink, np.maximum(soft(r, .055, .02), soft(r, .42, .46)))
            d = ((s / .72 - (r - .23) * .35) % 1 - .5) * .72                      # 一针一针绕过去的线
            i = soft(np.abs(r - .235), .20, .15) * soft(np.abs(s), 10.4, 10.1)
            x = lay(x, k.dark, .55 * sewn * i * line(d, .085))
            return lay(x, k.light, .35 * sewn * i * line(d - .085, .06))
        if name == "cuff":
            s, r = a["s"], a["r"]
            R = rows["cuff"]
            x = hide(a, .10)
            x = lay(x, k.light, .55 * soft(r, R[2] - .16, R[2]))
            for at, w in ((0, .42), (4.5, .20), (-4.5, .20)):
                h = w * mix(.55, 1, soft(r, .14, R[2]))
                f = soft(r, .13, .16) * soft(r, R[2] + .10, R[2] + .04)
                x = lay(lay(x, k.gleam, soft(np.abs(s - at), h, h - .03) * f), k.core, soft(np.abs(s - at), h * .55, h * .55 - .03) * f * soft(r, .32, .36))
            x = lay(x, k.dark, .55 * sewn * stitch(s, r - .24, w=.085))
            x = lay(x, k.thread, sewn * stitch(s, r - .24))
            x = lay(x, ink, soft(r, .10, .06))
            x = lay(x, k.lining, soft(r, R[3] + .05, R[3] + .14))
            return lay(x, "#1E1212", .8 * soft(r, R[4] + .3, R[5] + .5))
        if name == "top":
            u, y = a["x"], a["w"]
            front = P[:, 1] < c.shape.join
            x = hide(a)
            d = rim.query(P, workers=-1)[0]
            ed = a["edge"]
            # 鞋头那块：一道横过来的柔光，贴着缝一小撮亮
            z = soft(P[:, 1], -13.8, -12.6) * soft(P[:, 1], -9.2, -10.6)
            x = lay(x, k.light, .40 * z * soft(np.abs(y), 2.5, .8))
            w = .26 * np.sqrt(np.clip(1 - ((u - 1.05) / .62) ** 2, 0, 1))
            x = lay(x, k.gleam, soft(np.abs(y), w + .015, w - .015) * (w > 0))
            x = lay(x, k.core, soft(np.abs(y), w * .5 + .015, w * .5 - .015) * (w > .1))
            x = lay(x, k.light, .5 * soft(np.abs(y), .42, .12) * front * soft(u, 1.7, 3.4))
            # 鞋舌正中一道亮，两侧折下去的地方各一片柔光
            g = (P[:, 1] + 5.95) / 2.75
            x = lay(lay(x, k.gleam, leaf(g, y - .05, .42)), k.core, leaf((g - .1) / .8, y - .05, .20))
            x = lay(x, k.light, .5 * np.exp(-((np.abs(y) - 2.2) / .5) ** 2) * soft(g, 0, .3))
            x = lay(x, k.light, .8 * soft(ed, .02, .06) * soft(ed, .16, .10))
            x = lay(x, k.lining, soft(ed, .22, .28))
            # 缝边、横带边
            x = lay(x, k.dark, .55 * np.exp(-(d / .30) ** 2))
            x = lay(x, ink, soft(d, .15, .11))
            b = seam.query(P, workers=-1)[0]
            x = lay(x, k.dark, .40 * np.exp(-(b / .22) ** 2) * front)
            return lay(x, ink, soft(b, .11, .07) * front)
        if name == "strap":
            s, y, w = a["t"], a["c"], c.strap_w
            x = hide(a)
            e0, e1 = y - w[2], w[7] - y
            e = np.minimum(np.minimum(e0, e1), c.strap_half - np.abs(s))
            mid = (y - w[4])
            h, f = .11 + .10 * np.abs(mid), soft(np.abs(mid), .27, .30) * soft(e, .36, .40)
            x = lay(lay(x, k.gleam, soft(np.abs(s - .05), h + .015, h - .015) * f), k.core, soft(np.abs(s - .05), h * .5 + .015, h * .5 - .015) * f)
            x = lay(x, k.light, .55 * np.exp(-((np.abs(s) - .49 * c.strap_half) / .55) ** 2) * soft(e, .30, .55))
            x = lay(x, k.dark, .30 * soft(np.abs(s), c.strap_half - 1.7, c.strap_half))
            x = lay(x, k.dark, .55 * sewn * stitch(s, e - .27, w=.085) * (np.abs(s) < c.strap_half - .2))
            x = lay(x, k.thread, sewn * stitch(s, np.minimum(e0, e1) - .27) * soft(np.abs(s), c.strap_half - .27, c.strap_half - .30))
            x = lay(x, k.light, .85 * line(e - .05, .07))
            x = lay(x, k.dark, soft(e, .0, -.04))
            x = lay(x, ink, soft(e, -.10, -.16))
            sl, sh = c.slot                                                       # 口子照公式画，不靠网格的列数
            g = np.maximum(sh * np.clip(1 - np.abs(s) / sl, 0, 1) ** .85, .045)
            return lay(x, ink, soft(np.abs(mid) - g, .05, 0) * soft(np.abs(s), sl + .03, sl - .05))
        if name in ("welt", "heel"):
            s, r, h = a["s"], a["r"], a["hb"]
            x = np.repeat(rgb(k.sole)[None], len(s), 0)
            x = lay(x, k.dark, .45 * soft(h, .9, .1) * (1 if name == "heel" else soft(P[:, 1], .6, -.6)))
            if name == "welt":
                e = r - rows["ledge"](P[:, 1])                                    # 台面边沿处 0
                x = lay(x, k.base, .55 * soft(e, .02, -.03))
                x = lay(x, ink, soft(r, .30, .22))
                x = lay(x, k.thread, sewn * stitch(s, e + .20, .46, .27, .07) * soft(r, .22, .30))
                x = lay(x, k.light, .9 * line(e - .06, .10))
                x = lay(x, ink, line(e - .52, .075))
                x = lay(x, k.base, .7 * line(e - .60, .06))
                for t, at, arm in ((s, -.1, 1.5), (s, -9.2, 1.9), (s, 9.0, 1.7), (a["b"], 0, 1.3), (a["b"], 4.4, .9)):
                    m, h = star(t, e - .13, at, arm, .22, .01, .13)
                    x = lay(lay(x, k.gleam, m * soft(e, .48, .45)), k.core, .8 * h)
                    v, top = soft(e, .12, .30), .70 if at in (-.1, 0) else .35    # 底和跟正前、正后各一道竖的反光
                    x = lay(x, k.gleam, top * np.exp(-((t - at) / .30) ** 2) * v * soft(a["hb"], -.05, .25))
                    if top > .5:
                        x = lay(x, k.core, .75 * np.exp(-((t - at) / .15) ** 2) * v * soft(a["hb"], .1, .7))
            else:
                x = lay(x, k.light, .85 * np.exp(-(s / .62) ** 2) * soft(r, .05, .30) * soft(h, .50, .62))
                x = lay(x, k.gleam, .55 * np.exp(-(s / .24) ** 2) * soft(r, .05, .30) * soft(h, .50, .9))
                x = lay(x, ink, line(h - .50, .06))
                x = lay(x, k.tread, soft(h, .50, .48))
            return x
        if name in ("under", "tread"):
            x = np.repeat(rgb(k.tread)[None], len(P), 0)
            o = L.outline(np.linspace(0, 1, 1500))
            d = cKDTree(o).query(P[:, :2], workers=-1)[0]
            x = lay(x, k.sole, .7 * line(d - .55, .07))
            z = soft(d, .75, .80) * (soft(P[:, 1], -4.6, -4.8) if name == "under" else soft(P[:, 1], 1.6, 1.8))
            return lay(x, k.sole, .6 * z * line(((P[:, 1] + .1 * P[:, 0] ** 2 * .3) / .5 % 1 - .5) * .5, .10))
        if name == "insole":
            return lay(np.repeat(rgb(k.insole)[None], len(P), 0), k.lining, .75 * soft(P[:, 1], 2.5, -5.5))
        return np.repeat(rgb(k.lining)[None] * .72, len(P), 0)
    seam = cKDTree(L.wall(L.a, r=np.full((len(L.a), 1), c.seam * .10))[0][:, 0])
    rows = brush.rows = dict(cuff=c.cuff_r, ledge=lambda y: L.ledge(y) + .02)
    return brush


def _loafer(c=None):
    c = c or Cut()
    L, B = Last(c.shape).hoops(), Bag()
    c.cuff_r = Upper(L, B, c).cuff_r
    strap(L, B, c)
    sole(L, B, c)
    return L, B.pack(), c


def _sport(c=None):
    c = c or SportCut()
    L, B = Last(c.shape).hoops(blur=1.2), Bag()
    c.cuff_r = Upper(L, B, c).cuff_r
    stay(L, B, c)
    laces(L, B, c)
    sole(L, B, c)
    return L, B.pack(), c


def _slip(c=None):
    c = c or SlipCut()
    L, B = Last(c.shape).hoops(blur=.8, taut=False), Bag()
    u = Slip(L, B, c)
    c.cuff_r, c.cap_edge, c.lip = u.cuff_r, u.cap_edge(), u.lip(0, 0)
    band(L, B, c)
    sole(L, B, c)
    return L, B.pack(), c


@dataclass
class Canvas:
    """室内鞋的配色：换 cap 就是别的年级。"""
    base: str = "#F6F5FA"
    dark: str = "#CDC8E0"                     # 暗部
    line: str = "#8783A5"                     # 缝和边的线
    thread: str = "#BDB8D4"
    cap: str = "#4474BE"
    cap_dark: str = "#2D5096"
    cap_light: str = "#6E9ADB"
    gleam: str = "#A9CBF4"
    core: str = "#F4FAFF"
    sole: str = "#EFEDF6"
    tread: str = "#CFCBDF"
    lining: str = "#A29EBB"
    insole: str = "#BDB9D0"


def near(x, y, pts):
    """到一条圆滑折线的距离，和落在线上的位置 0–1。"""
    P = mesh.catmull(np.array(pts, float), 24)
    d, h = np.full(x.shape, 9.0), np.zeros(x.shape)
    for i in range(23):
        a, e = P[i], P[i + 1] - P[i]
        t = np.clip(((x - a[0]) * e[0] + (y - a[1]) * e[1]) / (e @ e), 0, 1)
        q = np.hypot(x - a[0] - t * e[0], y - a[1] - t * e[1])
        k = q < d
        d[k], h[k] = q[k], ((i + t[k]) / 23)
    return d, h


def crease(x, y, pts, w):
    """两头尖的一笔折痕。pts 是 (x, y) 折线，w 是最宽处。"""
    d, h = near(x, y, pts)
    h = w / 2 * np.clip(4 * h * (1 - h), 0, 1) ** .7
    return soft(d, h + .02, h - .02) * (h > .012)


@dataclass
class White:
    """运动鞋的配色。"""
    base: str = "#F8F7FC"
    dark: str = "#CFCBE2"
    line: str = "#8F8AAA"
    thread: str = "#C4C0DA"
    panel: str = "#EFEDF7"                    # 鞋眼片、后跟片
    lace: str = "#FCFBFF"
    hole: str = "#5E5A78"
    sole: str = "#F4F3F9"
    tread: str = "#CBC7DB"
    lining: str = "#BDB9D0"
    deep: str = "#79759A"                     # 鞋里最深处
    insole: str = "#C6C2D6"


def sport_brush(L, c, k):
    from scipy.spatial import cKDTree
    u = np.linspace(0, 200, 1200)                                                                    # 取密一点，影子的边才不起波纹
    I, O = (L.over(np.interp(u, np.arange(201), q[:, 1]), np.interp(u, np.arange(201), q[:, 0])) for q in c.stay_edges)
    q = np.linspace(0, 1, 40)[:, None]
    ends = np.concatenate([mix(c.stay_edges[0][i], c.stay_edges[1][i], q) for i in (0, -1)])
    inner, outer = cKDTree(np.concatenate([I, L.over(ends[:, 1], ends[:, 0])])), cKDTree(O)
    laced = cKDTree(np.concatenate([a[:-1][:, None] * (1 - q[None]) + a[1:][:, None] * q[None] for a in c.lace_on]).reshape(-1, 3))
    seam = cKDTree(L.wall(L.a, r=np.full((len(L.a), 1), c.seam * .10))[0][:, 0])
    R = c.cuff_r

    def skin(a, low=0.0, base=None):
        x = np.repeat(rgb(base or k.base)[None], len(a["P"]), 0)
        return lay(x, k.dark, np.clip(low + .30 * soft(a["N"][:, 2], .25, -.35), 0, 1))

    def row(x, u, d, at=.26):
        return lay(x, k.thread, stitch(u, d - at, .30, .19, .055))

    def brush(name, a):
        P = a["P"]
        y, z = P[:, 1], P[:, 2]
        if name in ("vamp", "counter"):
            s, q, r = a["s"], a["q"], a["r"]
            x = skin(a, .42 * soft(q, 1.3, .1))
            wide, puff = c.cuff_at(y)                                                                # 海绵领口下面
            x = lay(x, k.dark, .55 * soft(r - wide, .75, .10) * mix(.5, 1, puff) * soft(y, L.sp.join - .3, L.sp.join))
            if name == "vamp":
                d, h = near(y, z, [(-10.1, 6.9), (-9.7, 5.6), (-8.9, 4.4), (-7.6, 3.1)])             # 前围条的后沿
                x = lay(x, k.dark, .55 * soft(d, .45, .0) * (y > -9.0 - (z - 4.5) * .55))
                x = lay(x, k.line, line(d, .075))
                x = row(x, z * 1.15, np.where(y > -9.0 - (z - 4.5) * .55, 9, d))
                # 侧帮：一条斜着的拼缝，几道受力的折痕
                f = np.array([(-6.2, 7.6), (-3.8, 6.35), (-1.6, 5.45), (.4, 4.95), (2.6, 4.7)])
                d, h = near(y, z, f)
                x = lay(x, k.dark, .38 * soft(d, .6, 0) * (z < PchipInterpolator(*f.T)(np.clip(y, -6.2, 2.6))))
                x = lay(x, k.line, .75 * line(d, .06))
                x = row(x, y, np.where(z < PchipInterpolator(*f.T)(np.clip(y, -6.2, 2.6)), 9, d), .20)
                for pts, w, al in (([(-7.6, 6.2), (-6.2, 5.2), (-5.4, 4.2)], .30, .60), ([(-6.6, 6.7), (-5.0, 5.4), (-4.2, 4.6)], .20, .50),
                                   ([(-3.0, 7.0), (-1.4, 6.5), (.4, 6.5)], .20, .50), ([(-13.6, 5.2), (-12.6, 4.6), (-11.8, 4.5)], .16, .40)):
                    x = lay(x, k.dark, al * crease(y, z, pts, w))
                d = outer.query(P, workers=-1)[0]
                x = lay(lay(x, k.dark, .55 * np.exp(-(d / .30) ** 2)), k.line, soft(d, .13, .09))
                x = lay(x, k.line, .9 * line(r - c.seam, .07) * soft(y, L.sp.join - 1.5, L.sp.join - 2.5))
            else:
                e = a["e"]
                x = lay(x, k.line, soft(e, .11, .07))
                x = row(x, q, e, .28)
                g, h = near(s, r, [(-5.2, 5.0), (-3.8, 3.5), (-1.6, 2.75), (0, 2.6), (1.6, 2.75), (3.8, 3.5), (5.2, 5.0)])      # 后包的弧线
                x = lay(x, k.dark, .50 * soft(g, .55, 0) * (r < 2.6 + .075 * s * s))
                x = lay(x, k.line, line(g, .075))
                w = 1.35 - .16 * (r - 1.4)                                                            # 后跟提带
                t = np.abs(s) - w
                x = lay(x, k.panel, soft(t, .03, -.03) * soft(r, 2.32, 2.26))
                x = lay(x, k.line, np.maximum(line(t, .06) * (r < 2.3), line(r - 2.3, .06) * (t < 0)))
            x = lay(x, k.line, .9 * soft(q, .25, .20))
            return x
        if name == "ridge":
            r = a["r"]
            x = skin(a)
            x = lay(x, k.line, np.maximum(soft(r, .06, .03), .85 * soft(r, R_[0] - .09, R_[0] - .05)))
            return lay(x, k.thread, stitch(a["s"], r - .20, .30, .19, .055))
        if name == "cuff":
            s, r = a["s"], a["r"]
            x = skin(a, .10)
            x = lay(x, k.base, .9 * np.exp(-((r - R[2]) / .30) ** 2))
            x = lay(x, k.dark, .50 * soft(r, .45, .08))
            x = lay(x, k.line, soft(r, .10, .06))
            x = row(x, s, r, .22)
            d = outer.query(P, workers=-1)[0]                                                        # 前端塞在鞋眼片底下
            x = lay(lay(x, k.dark, .55 * np.exp(-(d / .30) ** 2)), k.line, soft(d, .13, .09))
            t = np.abs(s) - 1.62
            x = lay(x, k.panel, soft(t, .03, -.03) * soft(r, R[3] + .1, R[3]))
            x = lay(x, k.line, line(t, .06) * soft(r, R[3] + .15, R[3] + .05))
            i = soft(r, R[3] + .16, R[3] + .24)
            x = lay(x, k.lining, i)
            x = lay(x, k.dark, .5 * i * line(((r / .20) % 1 - .5) * .20, .07) * line(((s / .20) % 1 - .5) * .20, .07))
            return lay(x, k.deep, .85 * soft(r, R[4], R[6] + .2))
        if name == "top":
            u, w, ed = a["x"], a["w"], a["edge"]
            x = skin(a)
            di, do, dl = (t.query(P, workers=-1)[0] for t in (inner, outer, laced))
            toe = (do < di) & (y < -6)                                                                # 鞋眼片外面那一片
            # 鞋头一片透气孔
            gx, gy = ((u / .42) % 1 - .5) * .42, (((w + .21 * (np.floor(u / .42) % 2)) / .42) % 1 - .5) * .42
            hole = soft(np.hypot(gx, gy), .080, .050) * toe * soft(do, .55, .60) * soft(seam.query(P, workers=-1)[0], .55, .60)
            x = lay(x, k.line, .62 * hole)
            # 鞋舌：两侧和鞋带底下暗，边上一圈车线，上头一块布标
            x = lay(x, k.dark, ~toe * np.maximum(.75 * soft(di, .75, .05), .55 * soft(dl, .55, .1)))
            tip = ~toe * (y > -5.2)
            x = lay(x, k.thread, tip * stitch(np.where(np.abs(w) > 1.7, u, w), b_(P) - .38, .30, .19, .055))
            lu, lw = u - label, w
            t = np.maximum(np.abs(lu) - .42, np.abs(lw) - .92)
            x = lay(x, k.panel, soft(t, .03, 0) * tip)
            x = lay(x, k.line, line(t, .055) * tip)
            x = lay(x, k.line, .8 * tip * np.maximum(line(lu - .10, .07) * (np.abs(lw) < .58), line(lu + .14, .07) * (np.abs(lw) < .36)))
            x = lay(lay(x, k.dark, .55 * toe * np.exp(-(do / .30) ** 2)), k.line, soft(do, .13, .09) * toe)
            b = seam.query(P, workers=-1)[0]
            x = lay(x, k.dark, .40 * np.exp(-(b / .22) ** 2) * toe)
            x = lay(x, k.line, .9 * soft(b, .11, .07) * toe)
            return lay(x, k.lining, soft(ed, .62, .72))
        if name == "stay":
            t, cc = a["t"], a["c"]
            x = skin(a, 0, k.panel)
            di, do = inner.query(P, workers=-1)[0], outer.query(P, workers=-1)[0]
            x = lay(x, k.dark, .55 * soft(laced.query(P, workers=-1)[0], .42, .12) * (np.abs(t) < 3.2))
            g = np.min([np.hypot(np.abs(t) - e[0], (a["y"] - e[1]) * 1.2) for e in c.eyes[::2]], axis=0)
            x = lay(x, k.line, .8 * soft(g, .26, .22))
            x = lay(x, k.hole, soft(g, .17, .13))
            for q in (di, do):
                x = lay(x, k.base, .9 * soft(q, .30, .26) * soft(q, .20, .24))
                x = lay(x, k.thread, stitch(a["Y"] + a["X"] * .6, q - .36, .30, .19, .055))
            return lay(x, k.line, .9 * np.maximum(np.maximum(soft(cc, .02, .0), soft(cc, .985, 1.0)), soft(a["end"], .07, .03)))
        if name in ("lace", "bow"):
            r, e = a["c"], a["end"]
            x = np.repeat(rgb(k.lace)[None], len(P), 0)
            top = np.abs(r - .3)                                                                      # 朝外的那条棱
            x = lay(x, k.dark, .60 * soft(top, .10, .30))
            x = lay(x, k.thread, .45 * line(((a["s"] / .17 + top * 1.8) % 1 - .5) * .17, .045))
            x = lay(x, k.dark, .60 * soft(e, .55, .05) * (name == "lace"))
            return lay(x, k.line, .7 * soft(top, .34, .48))
        if name == "welt":
            s, r, h = np.abs(a["s"]), a["r"], a["hb"]
            e = r - L.ledge(y) - .16
            x = np.repeat(rgb(k.sole)[None], len(s), 0)
            x = lay(x, k.base, .9 * soft(e, .30, .05))
            x = lay(x, k.line, .9 * soft(r, .20, .15))
            # 雕出来的面：上沿利、往下化开
            for f, deep in ((((3.2, .70), (5.5, 1.20), (8.5, 1.62), (11.5, 1.50), (14.5, 1.00)), .62), (((11.8, 2.10), (14.5, 1.85), (17.0, 1.50), (19.5, 1.35)), .42),
                            (((18.6, 2.50), (21.0, 2.25), (24.0, 1.55), (26.5, .95)), .66)):
                f = np.array(f)
                t = PchipInterpolator(f[:, 0], f[:, 1])(np.clip(s, f[0, 0], f[-1, 0]))
                u = np.clip((s - f[0, 0]) / (f[-1, 0] - f[0, 0]), 0, 1)
                w = ramp(u, 0, .30) * ramp(u, 1, .70)
                x = lay(x, k.dark, .80 * w * soft(h - t, .02, -.02) * np.exp(-np.maximum(t - h, 0) / deep))
                x = lay(x, k.line, .55 * line(h - t, .05) * w)
            g = 1.02 + .10 * np.sin(s * .42)                                                         # 上缘下面的一道槽
            on = soft(s, 2.9, 3.4)
            x = lay(x, k.dark, .55 * on * soft(e - g, .32, .0) * soft(e - g, -.02, .02))
            x = lay(x, k.line, .75 * on * line(e - g, .06))
            # 鞋尖的防撞块、后跟的横槽
            t = s - 2.95 + .28 * (h - 1.2)
            x = lay(x, k.line, .75 * line(t, .06) * soft(h, .62, .68))
            x = lay(x, k.dark, .45 * soft(t, .0, .35) * soft(t, .9, .4) * soft(h, .6, .9) * (s < 5))
            for i, w in ((1.15, 1.75), (1.55, 1.45), (1.95, 1.15)):
                x = lay(x, k.dark, .9 * line(h - i, .10) * soft(s, w + .06, w - .06))
            for i, w in ((1.35, 1.7), (1.80, 1.35)):
                x = lay(x, k.dark, .9 * line(h - i, .11) * soft(a["b"], w + .06, w - .06))
            # 外底：一条线，底边一排缺口
            x = lay(x, k.line, .85 * line(h - .46, .06))
            x = lay(x, k.tread, .75 * soft(h, .44, .41))
            i = ((s + .4) / 2.05 % 1 - .5) * 2.05
            return lay(x, k.hole, .85 * line(i, .13) * soft(h, .26, .20) * (s > 1.2))
        if name == "under":
            x = np.repeat(rgb(k.tread)[None], len(P), 0)
            d = cKDTree(L.outline(np.linspace(0, 1, 1500))).query(P[:, :2], workers=-1)[0]
            u, v = ((P[:, 0] / 1.15) % 1 - .5) * 1.15, ((y / 1.15 + .5 * (np.floor(P[:, 0] / 1.15) % 2)) % 1 - .5) * 1.15
            m = soft(np.maximum(np.abs(u), np.abs(v)), .42, .40) * soft(np.maximum(np.abs(u), np.abs(v)), .30, .32)
            x = lay(x, k.line, .55 * m * soft(d, .95, 1.0) * ((y < -2.6) | (y > 2.7)))
            return lay(x, k.line, .6 * line(d - .80, .07))
        return np.repeat(rgb(k.insole if name == "insole" else k.deep)[None], len(P), 0)
    R_ = [np.linalg.norm(np.diff(np.array(c.ridge_profile) * [c.seam, c.ridge], axis=0), axis=1).sum()]
    q = np.linspace(-.99, .99, 300)
    ends = np.array(L.sp.tongue)
    te = PchipInterpolator([0, .35, .65, .85, 1], ends)(np.abs(q))
    (ul, _), (um, _) = L.edges(te)
    ue = (ul + um) / 2 + (ul - um) / 2 * q
    ys = np.linspace(L.sp.join, ends[-1], 60)
    (sl, zl), (sm, zm) = L.edges(ys)
    rimline = cKDTree(np.concatenate([np.column_stack([ue, te, L.top(ue, te)]), np.column_stack([sl, ys, zl]), np.column_stack([sm, ys, zm])]))
    b_ = lambda P: rimline.query(P, workers=-1)[0]
    yd = np.linspace(-15.6, -2.0, 300)
    label = np.interp(-3.12, yd, arc(np.column_stack([yd, L.zr(yd)])))
    return brush


def slip_brush(L, c, k):
    from scipy.spatial import cKDTree
    q = np.linspace(0, len(c.lip) - 1, 400)
    capline, lip = cKDTree(c.cap_edge), cKDTree(np.column_stack([np.interp(q, np.arange(len(c.lip)), c.lip[:, i]) for i in range(3)]))

    def cloth(a, low=0.0):
        """帆布：淡淡的上下渐变加细密的平纹。"""
        x = np.repeat(rgb(k.base)[None], len(a["P"]), 0)
        x = lay(x, k.dark, np.clip(low + .30 * soft(a["N"][:, 2], .25, -.35), 0, 1))
        w = np.sin(a["X"] * 2 * np.pi / .12) * np.sin(a["Y"] * 2 * np.pi / .12)
        return x * (1 + .012 * w)[:, None]

    def rubber(a):
        """胶皮包头：上亮下暗，顶上一道月牙形的高光。"""
        P, N = a["P"], a["N"]
        el = np.arctan2(N[:, 2], np.hypot(N[:, 0], N[:, 1]))
        x = np.repeat(rgb(k.cap)[None], len(P), 0)
        x = lay(x, k.cap_light, .55 * soft(el, .35, 1.25))
        x = lay(x, k.cap_dark, .60 * soft(P[:, 2], 3.0, 1.7))
        d = capline.query(P, workers=-1)[0]
        x = lay(x, k.cap_dark, .35 * np.exp(-((d - .34) / .16) ** 2))
        for n0, wide, tall in ((.40, .30, .105), (-.02, .055, .055)):              # 偏在外侧肩上，正中一条弧看着像笑脸
            t = (N[:, 0] - n0) / wide
            h = tall * np.sqrt(np.clip(1 - t * t, 0, 1))
            e = np.abs(el - .86 - .30 * N[:, 0] ** 2) - h
            x = lay(lay(x, k.gleam, soft(e, .012, -.012) * (h > 0)), k.core, soft(e, -.030, -.045) * (h > 0))
        x = lay(x, k.gleam, .8 * line(d - .175, .055))
        return lay(x, k.cap_dark, soft(d, .11, .08)), d

    def brush(name, a):
        P = a["P"]
        if name in ("vamp", "counter", "top"):
            q, front = a.get("q"), P[:, 1] < L.sp.join
            if name == "top":
                x = cloth(a)
                r = lip.query(P, workers=-1)[0]
            else:
                x, r = cloth(a, .42 * soft(q, 1.5, .1)), a["r"]
                r = np.where(front, lip.query(P, workers=-1)[0], r)
            d = capline.query(P, workers=-1)[0]
            # 走路时脚趾后面会折的地方
            v = np.where(P[:, 0] > 0, 1, -1) * (P[:, 0] + .1)
            for pts, w, al in (([(3.9, -8.6), (3.2, -9.3), (2.2, -9.75), (1.2, -9.9)], .17, .75), ([(3.7, -10.2), (3.0, -10.6), (2.2, -10.75)], .12, .55),
                               ([(3.9, -7.3), (3.3, -7.8), (2.5, -8.05)], .11, .45)):
                x = lay(x, k.dark, al * crease(v, P[:, 1], pts, w))
            x = lay(x, k.dark, .55 * soft(r, .95, .45))
            x = lay(x, k.line, soft(r, .47, .43) * .9)
            if name == "counter":
                e = a["e"]
                x = lay(x, k.line, soft(e, .10, .06))
                for o in (.26, .42):
                    x = lay(x, k.thread, stitch(q, e - o, .30, .19, .05))
            else:
                x = lay(x, k.dark, .55 * np.exp(-((d - .05) / .26) ** 2))
                x = lay(x, k.line, soft(d, .11, .07))
                x = lay(x, k.thread, stitch(np.where(np.abs(P[:, 0]) > 2.2, P[:, 2], P[:, 0]), d - .30, .30, .19, .05))
            return x if q is None else lay(x, k.line, .9 * soft(q, .24, .20))
        if name in ("cap", "dome"):
            x, d = rubber(a)
            return x if name == "dome" else lay(x, k.cap_dark, .9 * soft(a["q"], .26, .20))
        if name == "cuff":
            s, r, R = a["s"], a["r"], c.cuff_r
            x = lay(np.repeat(rgb(k.base)[None], len(s), 0), k.dark, .34)
            x = lay(x, k.base, .9 * soft(r, R[1] + .02, R[2]))
            x = lay(x, k.thread, stitch(s, r - .16, .30, .19, .05))
            x = lay(x, k.line, soft(r, .06, .03))
            x = lay(x, k.lining, soft(r, R[3], R[3] + .06))
            return lay(x, "#6E6A8A", .75 * soft(r, R[4], R[5]))
        if name == "band":
            t, y = a["t"], a["c"]
            w = c.band_r
            x = lay(np.repeat(rgb(k.base)[None], len(t), 0), k.dark, .22 + .50 * soft(np.abs(t), 2.6, 5.2))
            x = lay(x, k.thread, .75 * line(((y / .165) % 1 - .5) * .165, .050, .014))
            x = lay(x, k.base, .6 * soft(np.abs(t + .4), 1.9, 1.2) * line(((y / .165 + .5) % 1 - .5) * .165, .07, .02))
            e = np.minimum(y - w[1], w[5] - y)
            x = lay(x, k.line, .8 * soft(e, .07, .02))
            return lay(x, k.lining, soft(y, w[5] + .05, w[5] + .10))
        if name == "welt":
            s, r, h = a["s"], a["r"], a["hb"]
            e = r - L.ledge(P[:, 1]) - .02
            x = np.repeat(rgb(k.sole)[None], len(s), 0)
            x = lay(x, k.base, .9 * soft(e, .10, .0))
            x = lay(x, k.line, .9 * soft(r, .17, .12))
            x = lay(x, k.dark, .55 * line(e - .10, .05))
            x = lay(x, k.dark, .40 * soft(h, 1.1, .6))
            i = soft(np.abs(s), 3.7, 3.4)                                         # 鞋尖一排防滑的竖棱
            x = lay(x, k.thread, .8 * i * line(((s / .24) % 1 - .5) * .24, .075) * soft(h, 1.02, 1.06) * soft(e, .20, .26))
            x = lay(x, k.cap, soft(h, .70, .73) * soft(h, .93, .90))
            x = lay(x, k.line, line(h - .60, .06))
            x = lay(x, k.tread, .8 * soft(h, .58, .55))
            return lay(x, k.line, .7 * soft(h, .10, .02))
        if name == "under":
            x = np.repeat(rgb(k.tread)[None], len(P), 0)
            d = cKDTree(L.outline(np.linspace(0, 1, 1500))).query(P[:, :2], workers=-1)[0]
            y = P[:, 1] + .22 * np.abs((P[:, 0] / 1.3) % 1 - .5) * 2.6
            x = lay(x, k.thread, .8 * soft(d, .72, .76) * line((y / .52 % 1 - .5) * .52, .15))
            return lay(x, k.line, .6 * line(d - .66, .06))
        return np.repeat(rgb(k.insole)[None], len(P), 0)
    return brush


# ---- 出口 -------------------------------------------------------------------------------------------
@dataclass
class Kind:
    make: object                              # () -> (Last, Bag, Cut)
    brush: object
    colors: object                            # 配色类
    ink: str
    shade: str
    cloth: str = "leather"
    early: float = .35                        # 脚背比脚底早多少开始折；鞋口开到脚趾根、袜子露着的要给 0，和袜子一起折


KINDS = dict(loafer=Kind(_loafer, loafer_brush, Leather, "#211617", "#D8CDD6"),
             indoor=Kind(_slip, slip_brush, Canvas, "#4A4664", "#CBC8E1", "cloth", 0),
             sneaker=Kind(_sport, sport_brush, White, "#4F4B68", "#CBC8E1"))


def weights(v, early=.35):
    """{骨: 权重}，v 是厘米。过渡段照 legs.leg_weights 来，踮脚时袜子不会从鞋面里顶出来。
    高出脚踝的鞋舌跟小腿两成：再多，勾脚时会挤成一团；再少，绷脚时支棱得太开。"""
    y, z = v[:, 1], v[:, 2]
    h = np.maximum(z - 2.2, 0)                                                   # 离跖趾关节越高挤得越厉害，过渡段跟着放宽，脚背才不会折进自己里面
    toe = np.clip((-y - 7.0 + early * h) / (3.2 + (.85 + early) * h), 0, 1)
    toe = mix(ramp(-y, 5.6, 11.6), toe, ramp(z, 1.6, 3.2))                       # 大底厚，弯得缓一点才没有死折
    leg = .2 * ramp(z + 1.2 * np.clip(-y / 5, -1, 1), 9.0, 14.0) * (1 - np.clip((-y - 1.2) / 3, 0, 1) * (1 - ramp(z, 11.5, 13.5)))
    return {"Leg": leg, "Foot": (1 - leg) * (1 - toe), "ToeBase": (1 - leg) * toe}


def pair(kind, cut=None, x=.085, y=0.0, scale=1.0, ink=.0010, ink_color=None):
    """左右两只并成一个 Part，鞋带单独一个（描边细一半），材质键都是 "shoe_" + kind。
    scale 可以给一个数或 (宽, 长, 高)，以踝关节正下方为中心；cut 是改过的款式参数，mats() 也要给同一份。"""
    k = KINDS[kind]
    _, B, _ = k.make(cut)
    c0, out = np.array([0, 2.4, 0]), []
    for tail, thin in (("", 1), ("_lace", .55)):
        v, f, xy = B.join(lambda n: (n in ("lace", "bow")) == bool(tail))
        if not len(v):
            continue
        v = (v - c0) * np.broadcast_to(scale, 3) + c0 + np.array([x, y, 0]) * 100
        w, n, uv = weights(v, k.early), len(v), xy / SHEET
        V, F = mesh.join([(v * .01, f), mesh.mirror_x(v * .01, f)])
        bones = {s + b: np.concatenate([a * k, a * (1 - k)]) for s, k in (("Left", 1), ("Right", 0)) for b, a in w.items() if a.any()}
        out.append(Part("shoe_" + kind + tail, V, F, "shoe_" + kind, np.concatenate([uv, uv]), ink=ink * thin, ink_color=ink_color or k.ink, bones=bones))
    return out


def build(b=None, **kw):
    """酒棕色乐福鞋，比楦宽一成。参数见 pair()。"""
    return pair("loafer", **{"scale": (1.10, 1, 1), **kw})


def sneakers(b=None, **kw):
    """白色运动鞋。贴图用 mats(texdir, ("sneaker",))。"""
    return pair("sneaker", **kw)


def indoor(b=None, **kw):
    """室内鞋：白帆布、蓝胶头。贴图用 mats(texdir, ("indoor",))。"""
    return pair("indoor", **kw)


def dye(colors, **to):
    """换色：dye(Leather(), base="#26242B")、dye(Canvas(), cap="#C2473F")。同一组的暗部、亮部、高光按原来的差距跟着走。"""
    M = np.array([[.4122214708, .5363325363, .0514459929], [.2119034982, .6806995451, .1073969566], [.0883024619, .2817188376, .6299787005]])
    K = np.array([[.2104542553, .7936177850, -.0040720468], [1.9779984951, -2.4285922050, .4505937099], [.0259040371, .7827717662, -.8086757660]])

    def lab(h):
        c = rgb(h)
        return K @ np.cbrt(M @ np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4))

    def back(q):
        c = np.clip(np.linalg.solve(M, np.linalg.solve(K, q) ** 3), 0, 1)
        c = np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)
        return "#%02X%02X%02X" % tuple(np.round(c * 255).astype(int))
    out = {}
    for key, new in to.items():
        a, b = lab(getattr(colors, key)), lab(new)
        ca, cb = complex(*a[1:]), complex(*b[1:])
        turn = cb / ca if abs(ca) > .01 else 1                                   # 色相转过去，彩度按比例
        out[key] = new
        for n in GROUPS.get(key, ()):
            if hasattr(colors, n):
                q = lab(getattr(colors, n))
                z = complex(*q[1:]) * turn
                out[n] = back(np.array([np.clip(b[0] + q[0] - a[0], .10, .98), z.real, z.imag]))
    return replace(colors, **out)


GROUPS = dict(base=("dark", "light", "gleam", "core", "ink", "thread", "line"), cap=("cap_dark", "cap_light", "gleam", "core"), sole=("tread",), lining=("insole", "deep"))


def mats(texdir, kinds=("loafer",), colors=None, cuts=None, size=2048):
    """画贴图、出材质 {"shoe_" + 款式: Mat}。colors、cuts: {款式: 配色对象 / 款式参数}，不给用默认。"""
    os.makedirs(texdir, exist_ok=True)
    out = {}
    for n in kinds:
        k = KINDS[n]
        L, B, c = k.make((cuts or {}).get(n))
        path = paint(B, k.brush(L, c, (colors or {}).get(n) or k.colors()), os.path.join(texdir, f"shoe_{n}.png"), size)
        out["shoe_" + n] = Mat("#FFFFFF", k.shade, path, kind=k.cloth)
    return out
