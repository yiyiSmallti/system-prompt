"""手和脖子。

    parts = hands.build(b)                                # hand_l、hand_r、nail_l、nail_r、neck，材质键都是 skin
    specs = hands.mats(texdir)                            # 手、指甲、脖子共用一张 skin_body.png
    arm = rig.armature(b, fingers=hands.JOINTS)
    rig.pose(arm, "stand"); hands.pose(arm, "relax")      # rig.pose 会把所有骨头归零，手指要后摆

手：大形是一个隐式曲面（掌、四指、拇指、两块掌肉平滑相接），布线是手工排好的环线，落到这个面上再抹匀；
指根以外的环直接按剖面表取点。左手为准，右手镜像。布线固定，换尺寸、换人都是同一套点号、同一张贴图。
内部用厘米，原点在手腕（body.ARM 的末端），x 朝指尖、y 朝小指侧（世界 +Y）、z 朝手背。
"""
import os
from dataclasses import dataclass, field
from functools import lru_cache

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree

import body as B
import mesh
from parts import Mat, Part, normals

NAMES = ("Index", "Middle", "Ring", "Pinky")

# 剖面表：位置（0 掌指关节，1、2 指间关节，3 指尖；负数是往手腕的厘米数）、半宽、背侧高、掌侧高
FINGER = np.array([
    [-3.2, .46, .42, .45],
    [-1.4, .68, .76, .70],
    [0.00, .84, .92, .92],
    [0.22, .84, .84, .95],
    [0.42, .785, .735, .90],
    [0.62, .720, .665, .79],
    [0.80, .685, .640, .690],
    [1.00, .698, .668, .605],
    [1.22, .655, .612, .640],
    [1.50, .615, .568, .638],
    [1.80, .586, .535, .565],
    [2.00, .592, .535, .522],
    [2.20, .555, .488, .554],
    [2.45, .505, .422, .551],
    [2.70, .430, .363, .490],
    [3.00, .345, .301, .409],
])
THUMB = np.array([
    [-2.4, .60, .50, .55],
    [-1.2, .90, .76, .82],
    [0.00, 1.08, .92, 1.06],
    [0.35, 1.08, .88, 1.12],
    [0.70, .950, .82, .955],
    [1.00, .865, .765, .775],
    [1.25, .755, .672, .726],
    [1.55, .687, .621, .700],
    [1.80, .665, .603, .631],
    [2.00, .640, .598, .550],
    [2.20, .605, .532, .588],
    [2.45, .535, .442, .590],
    [2.70, .445, .368, .535],
    [3.00, .345, .308, .440],
])
# 手掌的板：x、拇指侧边、小指侧边、手背高、掌心低、方圆指数。x<=0 接 body 的前臂
PALM = np.array([
    [1.4, -2.34, 2.46, 1.58, -1.50, 2.10],
    [3.0, -2.45, 2.74, 1.46, -1.16, 2.25],
    [4.6, -2.68, 2.98, 1.36, -0.96, 2.35],
    [6.2, -2.90, 3.10, 1.26, -0.88, 2.40],
    [7.4, -2.98, 3.06, 1.14, -0.86, 2.40],
    [8.6, -2.95, 2.95, 1.02, -0.84, 2.40],
    [9.6, -2.90, 2.90, 0.95, -0.82, 2.40],
])
WEB = np.array([[-3.6, 8.1], [-1.58, 9.15], [.18, 9.20], [1.94, 8.35], [3.6, 7.2]])     # 指缝前缘：y -> x
GAPS = {"Index": (8.95, 9.15), "Middle": (9.15, 9.20), "Ring": (9.20, 8.35), "Pinky": (8.35, 7.90)}     # 每根手指两侧指缝的 x


@dataclass
class Digit:
    at: tuple            # 第一个关节
    yaw: float           # 往小指侧偏的角度
    bend: tuple          # 三个关节的自然弯度
    seg: tuple           # 三节长
    roll: float          # 绕指轴的扭转，负数朝拇指侧
    size: float = 1.0


@dataclass
class Hand:
    length: float = 16.8                       # 腕到中指尖
    thick: float = 1.0                         # 手指粗细
    wide: float = 1.0                          # 手掌宽窄
    nail: float = 1.0                          # 指甲长短
    digits: dict = field(default_factory=lambda: {
        "Index": Digit((7.45, -2.32, .20), -4.5, (5, 5, 4), (3.90, 2.35, 2.25), -7, .985),
        "Middle": Digit((7.60, -.68, .32), -.8, (4.5, 5, 4), (4.20, 2.70, 2.32), -1, 1.02),
        "Ring": Digit((7.20, .95, .24), 3.2, (5, 6, 4), (3.95, 2.55, 2.25), 5, .97),
        "Pinky": Digit((6.50, 2.46, -.02), 8.5, (5, 6, 4), (3.45, 2.15, 2.05), 12, .84),
        "Thumb": Digit((1.75, -1.55, -.45), -41, (13, 10, 6), (4.15, 3.00, 2.45), -50, 1.0)})


def _step(x):
    t = np.clip(x, 0, 1)
    return t * t * (3 - 2 * t)


def _smin(a, b, k):
    h = np.clip(1 - np.abs(a - b) / k, 0, 1)
    return np.minimum(a, b) - h ** 3 * k / 6


class Axis:
    """一根手指的中轴和剖面。t 是离第一个关节的弧长。"""

    def __init__(self, g, table, thick=1.0):
        y, p, r = np.radians([g.yaw, g.bend[0], g.roll])
        d = np.array([np.cos(p) * np.cos(y), np.cos(p) * np.sin(y), -np.sin(p)])
        a = np.array([-np.sin(y), np.cos(y), 0.0])
        b = np.cross(d, a)
        self.a = a * np.cos(r) - b * np.sin(r)
        self.d, self.b = d, b * np.cos(r) + a * np.sin(r)
        self.M = np.array(g.at, float)
        self.seg = np.array(g.seg, float)
        self.knot = np.concatenate([[0], np.cumsum(self.seg)])
        self.L = self.knot[-1]
        t = np.linspace(-6, self.L + .8, 1300)
        be = np.radians(g.bend[1]) * _step((t - self.knot[1]) / .9 + .5) + np.radians(g.bend[2]) * _step((t - self.knot[2]) / .7 + .5)
        D = np.cos(be)[:, None] * d - np.sin(be)[:, None] * self.b
        N = np.cos(be)[:, None] * self.b + np.sin(be)[:, None] * d
        C = np.concatenate([[np.zeros(3)], np.cumsum((D[1:] + D[:-1]) / 2 * np.diff(t)[:, None], 0)])
        C += self.M - np.array([np.interp(0, t, C[:, i]) for i in range(3)])
        self._t, self._C, self._N, self._D = t, C, N, D
        s = table[:, 0]
        self.prof = PchipInterpolator(np.where(s <= 0, s, np.interp(s, np.arange(4), self.knot)), table[:, 1:] * g.size * thick)
        self.cap = self.knot[2] + .62 * self.seg[2]
        self.n = 2.15
        self.back = table[0, 0]                                       # 往手腕延伸到哪里为止

    def at(self, t):
        f = lambda A: np.stack([np.interp(t, self._t, A[:, i]) for i in range(3)], -1)
        return f(self._C), f(self._N), f(self._D)

    def joints(self):
        return self.at(self.knot)[0]

    def size(self, t):
        q = self.prof(np.clip(t, self.prof.x[0], self.prof.x[-1]))
        s = np.clip((t - self.cap) / (self.L - self.cap), 0, 1)
        return q * np.sqrt(np.clip(1 - s ** 2.4, 0, 1))[..., None], s

    def surf(self, t, phi, off=0.0):
        """t、phi（弧度，0 手背、π/2 小指侧、π 掌侧）处的表面点。"""
        t, phi = np.broadcast_arrays(np.asarray(t, float), np.asarray(phi, float))
        q, s = self.size(t)
        c, n, _ = self.at(t)
        S, K = np.sin(phi), np.cos(phi)
        e = 2 / self.n
        a = (q[..., 0] + off) * np.sign(S) * np.abs(S) ** e
        b = (np.where(K > 0, q[..., 1], q[..., 2]) + off) * np.sign(K) * np.abs(K) ** e + .10 * s ** 2
        return c + a[..., None] * self.a + b[..., None] * n

    def dist(self, p):
        """近似的带符号距离；只在指根附近用，所以中轴当直线。"""
        q = p - self.M
        t = q @ self.d
        a, b = q @ self.a, q @ self.b
        w = self.prof(np.clip(t, self.prof.x[0], self.prof.x[-1]))
        r = np.hypot(a, b)
        e = np.maximum(0, (self.back - t) / 1.2)                              # 手腕一头收圆，别从掌根另一侧冒出来
        k = (np.abs(a / w[:, 0]) ** self.n + np.abs(b / np.where(b > 0, w[:, 1], w[:, 2])) ** self.n + e ** self.n) ** (1 / self.n)
        r = np.sqrt(r * r + (e * 1.2) ** 2)
        return r - r / np.maximum(k, 1e-6)


def _bump(x, y, c, r, deg):
    """掌心里一块柔和的肉：以 c 为中心、半径 r、转 deg 度的高斯包。"""
    a = np.radians(deg)
    u, v = (x - c[0]) * np.cos(a) + (y - c[1]) * np.sin(a), (y - c[1]) * np.cos(a) - (x - c[0]) * np.sin(a)
    return np.exp(-(u / r[0]) ** 2 - (v / r[1]) ** 2)


def _tri(p, A, B_, C):
    """到三角形 ABC 的距离（虎口那片皮）。"""
    A, B_, C = (np.asarray(q, float) for q in (A, B_, C))
    n = np.cross(B_ - A, C - A)
    n /= np.linalg.norm(n)
    d2 = None
    inside = np.ones(len(p), bool)
    for a, b in ((A, B_), (B_, C), (C, A)):
        e = b - a
        t = np.clip((p - a) @ e / (e @ e), 0, 1)
        q = ((p - a - t[:, None] * e) ** 2).sum(1)
        d2 = q if d2 is None else np.minimum(d2, q)
        inside &= (p - a) @ np.cross(n, e) > 0
    return np.where(inside, np.abs((p - A) @ n), np.sqrt(d2))


class Shape:
    """整只手的隐式曲面。"""

    def __init__(self, h, b):
        self.k, self.wide = h.length / 16.8, h.wide
        self.o = np.array(b.joints["Hand"]) * 100                              # 手腕
        self.ax = {n: Axis(g, THUMB if n == "Thumb" else FINGER, h.thick) for n, g in h.digits.items()}
        x = np.array([-8., -6.4, -4.8, -3.2, -1.6, 0.])                       # 前臂这段照 body 的表
        q = b._a(self.o[0] + x * self.k) / self.k
        o = b._a(self.o[0]) / self.k
        rows = np.stack([x, -q[:, 1] + q[:, 3] - o[3], q[:, 1] + q[:, 3] - o[3], q[:, 0] + q[:, 2] - o[2],
                         -q[:, 0] + q[:, 2] - o[2], np.full(6, 2.0)], -1)
        T = np.concatenate([rows, PALM])
        self.tab = PchipInterpolator(T[:, 0], T[:, 1:])
        self.x = (T[0, 0], T[-1, 0])
        self.web = PchipInterpolator(WEB[:, 0], WEB[:, 1])

    def palm(self, p):
        x, y, z = p.T
        yr, yu, zt, zb, n = self.tab(np.clip(x, *self.x)).T
        zb = zb - .46 * _bump(x, y, (2.9, -1.45), (2.3, 1.45), -36) - .34 * _bump(x, y, (2.7, 1.75), (2.7, 1.15), 5)   # 大小鱼际
        xe = self.web(np.clip(y, WEB[0, 0], WEB[-1, 0]))
        s = np.clip((x - (xe - 1.9)) / 1.9, 0, 1)                            # 蹼：手背一侧往指缝斜下去
        zt = zt + (-.12 - zt) * s ** 1.7
        zb = zb + (-.66 - zb) * s ** 3
        zm, th = (zt + zb) / 2, (zt - zb) / 2
        yc, hw = (yr + yu) / 2, (yu - yr) / 2
        e = np.maximum(0, (x - (xe - .7)) / .7)
        k = (np.abs((y - yc) / hw) ** n + np.abs((z - zm) / th) ** n + e ** n) ** (1 / n)
        r = np.sqrt((y - yc) ** 2 * .5 + (z - zm) ** 2 + (e * .7) ** 2)
        return r - r / np.maximum(k, 1e-6)

    def __call__(self, p):
        d = self.palm(p)
        f = None
        for n in NAMES:
            g = self.ax[n].dist(p)
            f = g if f is None else _smin(f, g, .16)
        d = _smin(d, f, .55)
        t = self.ax["Thumb"]
        web = _tri(p, t.M + t.d * .6, t.M + t.d * 3.0, (6.0, -2.35, -.30)) - .46                 # 虎口
        k = 1.0 + 1.3 * _bump(p[:, 0], p[:, 1], (.9, -2.5), (1.7, .9), -20)               # 手腕到拇指根收成一道缓弧
        return _smin(d, _smin(t.dist(p), web, .8), k)

    def grad(self, p, h=.01):
        g = np.stack([self(p + e) - self(p - e) for e in np.eye(3) * h], -1) / (2 * h)
        return g

    def world(self, p):
        """手里的厘米 -> 世界坐标（米，左手）。"""
        p = np.array(p, float)
        p[..., 1] *= 1 + (self.wide - 1) * _step((p[..., 0] + 1) / 4)
        return (p * self.k + self.o) * .01

    def project(self, p, steps=4):
        for _ in range(steps):
            g = self.grad(p)
            p = p - np.clip(self(p), -.6, .6)[:, None] * g / np.maximum((g * g).sum(1, keepdims=True), .05)
        return p


# ---- 布线 -------------------------------------------------------------------------------------------
SIDES = 12
PHI = np.arange(SIDES) * np.pi / 6                 # 0 手背正中，3 小指侧，6 掌侧正中，9 拇指侧
DORSAL, PALMAR = [10, 11, 0, 1, 2], [4, 5, 6, 7, 8]
ROWS5 = [5.30, 3.95, 2.65, 1.45, .45, -.65, -1.9, -3.7, -6.0]       # 掌指关节以后的横排（x）


class Net:
    """顶点编号的小账本。"""

    def __init__(self):
        self.p, self.n, self.free, self.f = [], 0, [], []

    def add(self, pts, free):
        pts = np.asarray(pts, float).reshape(-1, 3)
        ids = np.arange(self.n, self.n + len(pts))
        self.p.append(pts)
        self.free.append(np.broadcast_to(free, (len(pts),)).astype(float))
        self.n += len(pts)
        return ids

    def loft(self, A, B_):
        """两圈之间铺面；A 靠近身体，B 靠近指尖，点序是手背→小指侧→掌侧。"""
        n = len(A)
        self.f += [[A[i], B_[i], B_[(i + 1) % n], A[(i + 1) % n]] for i in range(n)]


def _finger_rings(ax, thumb=False, root=None):
    """返回 [(t 数组(12,), ...)]，从指根到指尖。"""
    k1, k2 = ax.knot[1], ax.knot[2]
    L3 = ax.seg[2]
    c = np.cos(PHI)
    dor, pal = (1 + c) / 2, (1 - c) / 2
    j = lambda k, d, p, s: k + s * (d * dor + p * pal)
    r = []
    if thumb:
        (d1, p1), (d2, p2) = (.55, .42), (.48, .32)
    else:
        (d1, p1), (d2, p2) = (.46, .30), (.38, .25)
        hi = np.full(12, max(.76 * k1, root.max() + .5))
        r += [root + (hi - root) * f for f in (1 / 3, 2 / 3, 1)]
    a, b = j(k1, d1, p1, 1), j(k2, d2, p2, -1)
    r += [j(k1, d1, p1, -1), np.full(12, k1), a, a + (b - a) / 3, a + (b - a) * 2 / 3, b, np.full(12, k2), j(k2, d2, p2, 1)]
    cap, tip = ax.cap, ax.L - ax.cap
    r += [np.full(12, k2 + .42 * L3), np.full(12, cap + .10 * tip), np.full(12, cap + .52 * tip), np.full(12, cap + .84 * tip)]
    return r


# 掌部前四排：拇指根的洞由这几个点圈定（x, y, z），其余的线从指根的位置渐渐过渡到手腕上均分
BASE = {0: [(6.00, -2.60, .75), (4.45, -2.25, 1.0), (2.95, -2.10, 1.0), (1.65, -2.00, .85)],
        25: [(6.40, -2.95, .10), None, None, (1.40, -2.55, -.20)],
        24: [(6.35, -2.75, -.50), None, None, (1.45, -1.90, -1.40)],
        23: [(6.00, -2.00, -.92), (4.60, -1.05, -1.1), (3.10, -.62, -1.35), (1.60, -.85, -1.60)]}
KEEP = [g * 5 + i for g in range(4) for i in (0, 2, 4)] + [20] + [21 + g * 5 + i for g in range(4) for i in (0, 2, 4)] + [41]


def _palm_rows(S, top):
    """掌根到前臂，每排 26 点。top 是掌指关节后面那排 42 点。"""
    ang = np.pi - (np.arange(26) + 1) * 2 * np.pi / 26          # 0 小指侧，π/2 手背，π 拇指侧
    out, top = [], top[KEEP]
    for r, x in enumerate(ROWS5):
        yr, yu, zt, zb, _ = S.tab(x)
        yc, hw, zc, th = (yr + yu) / 2, (yu - yr) / 2, (zt + zb) / 2, (zt - zb) / 2
        an = ang if r < 4 else ang + twist * (.62, .32, .12, 0, 0)[r - 4]        # 拇指根把线挤偏了，往手腕慢慢匀回来
        q = np.stack([np.full(26, float(x)), yc + hw * np.cos(an), zc + th * np.sin(an)], -1)
        if r < 4:
            w = (.95, .62, .30, .10)[r]
            for i, v in BASE.items():
                if v[r] is not None:
                    q[i] = v[r]
            for i0, i1, sg in ((0, 12, 1), (12, 23, -1)):
                k = np.arange(i0 + 1, i1)
                t = (k - i0) / (i1 - i0)
                a0, a1 = (np.arccos(np.clip((q[e, 1] - yc) / hw, -1, 1)) for e in (i0, i1))
                y = (yc + hw * np.cos(a0 + (a1 - a0) * t)) * (1 - w) + top[k, 1] * w
                f = (y - q[i0, 1]) / (q[i1, 1] - q[i0, 1])
                q[k] = np.stack([q[i0, 0] + (q[i1, 0] - q[i0, 0]) * f, y, zc + sg * th * np.sqrt(np.clip(1 - ((y - yc) / hw) ** 2, 0, 1))], -1)
                if r == 0:                                      # 第一排跟着掌指关节的弧线
                    q[k, 0] = np.minimum(top[k, 0] - 1.25, 6.0 if sg > 0 else 6.1)
            if r == 0:
                q[12, 0] = top[12, 0] - 1.1
            if r == 3:
                twist = (np.arctan2((q[:, 2] - zc) / th, (q[:, 1] - yc) / hw) - ang + np.pi) % (2 * np.pi) - np.pi
        out.append(q)
    return out


def net(h, b):
    S = Shape(h, b)
    N = Net()
    ring, roots = {}, {}
    for n in NAMES + ("Thumb",):
        ax = S.ax[n]
        rs = []
        if n != "Thumb":
            u, w = GAPS[n]                                     # 指根那圈跟着两侧的指缝走，手背一侧退后
            m, lo = (u + w) / 2, min(u, w)
            x = np.array([lo - .42, lo * .5 + w * .5 - .42, w - .40, w, w - .08, m * .5 + w * .5 - .05, m - .02,
                          m * .5 + u * .5 - .05, u - .08, u, u - .40, lo * .5 + u * .5 - .42])
            root = (x - ax.M[0]) / ax.d[0]
            rs.append(N.add(ax.surf(root, PHI), .35))
            roots[n] = root
        ts = _finger_rings(ax, n == "Thumb", None if n == "Thumb" else root)
        for i, t in enumerate(ts):
            rs.append(N.add(ax.surf(t, PHI), .5 if n == "Thumb" and i < 2 else 0))    # 拇指头两圈还在虎口里
        tip = N.add(ax.surf(ax.cap + .975 * (ax.L - ax.cap), PHI[[0, 3, 6, 9]]), 0)
        ring[n + "_t"] = ([] if n == "Thumb" else [root]) + ts + [np.full(4, ax.L)]
        ring[n + "_ids"] = rs + [tip]
        for a, c in zip(rs[:-1], rs[1:]):
            N.loft(a, c)
        r = rs[-1]
        for q in range(4):
            a, c = q * 3, tip[q]
            nx = tip[(q + 1) % 4]
            N.f.append([r[a - 1], r[a], r[a + 1], c][::-1])
            N.f.append([r[a + 1], r[a + 2], nx, c][::-1])
        N.f.append(list(tip)[::-1])
        ring[n] = rs

    # 掌指关节附近：每根手指手背、掌侧各 5 条线，两边各 1 条，一圈 42
    def loop42(fn):
        out = []
        for n in NAMES:
            out += [fn(n, k) for k in DORSAL]
        out.append(fn("Pinky", 3))
        for n in NAMES[::-1]:
            out += [fn(n, k) for k in PALMAR]
        return out + [fn("Index", 9)]

    row0 = np.array(loop42(lambda n, k: ring[n][0][k]))
    rows = [row0]
    for t in (.98, .50, 0., -.55):
        at = lambda n, k: (.5 * S.ax[n].knot[1] / 4.0 + roots[n][k]) / 2 if t > .9 else t * S.ax[n].knot[1] / 4.0
        pts = np.array(loop42(lambda n, k: S.ax[n].surf(at(n, k), PHI[k])))
        rows.append(N.add(pts, .5))
    gap = {4: 0, 9: 1, 14: 2, 25: 2, 30: 1, 35: 0}                             # 一圈里跨指缝的格子 -> 第几个指缝
    P, mid = np.concatenate(N.p), {}
    for g, (A, C) in enumerate(zip(NAMES[:-1], NAMES[1:])):                    # 指缝正中加一条线：弯过来是圆的，张开手指时也均匀
        a, c = ring[A][0], ring[C][0]
        y = (P[a[3]] + P[c[9]])[1] / 2
        x = float(S.web(y))
        p = [(x - .40, y - .02, .30), (x + .02, y, -.38), (x - .14, y, -.75)]
        m = N.add(p, .5)
        N.f += [[a[2], a[3], m[1], m[0]], [m[0], m[1], c[9], c[10]], [a[3], a[4], m[2], m[1]], [m[1], m[2], c[8], c[9]]]
        up, dn = 5 * g + 4, 35 - 5 * g
        mid[up], mid[dn] = m[0], m[2]
        ring.setdefault("web", []).append(m)
    for r, (a, c) in enumerate(zip(rows[:-1], rows[1:])):
        for i in range(42):
            j = (i + 1) % 42
            if r == 0 and i in gap:
                N.f += [[a[i], mid[i], c[i]], [mid[i], a[j], c[j]], [mid[i], c[j], c[i]]]
            else:
                N.f.append([a[i], a[j], c[j], c[i]])

    # 42 收成 26：每组 4 格并成 2 格，全用四边面
    P = np.concatenate(N.p)
    old = rows[-1]
    red = [N.add(pts, (.35, .3, .3, .35, .5)[r] if r < 5 else 0.) for r, pts in enumerate(_palm_rows(S, P[old]))]
    a, c = old, red[0]
    P = np.concatenate(N.p)
    for g, q in zip([0, 5, 10, 15, 21, 26, 31, 36], [0, 3, 6, 9, 13, 16, 19, 22]):
        A, C = a[g:g + 5], c[q:q + 3]
        mid = [PchipInterpolator([0, 1, 2], P[C])(i / 2) for i in (1, 2, 3)]
        m = N.add((P[A[1:4]] + mid) / 2, .6)
        ring.setdefault("mids", []).append((g, q, m))
        N.f += [[A[0], A[1], m[0], C[0]], [A[1], A[2], m[1], m[0]], [A[2], A[3], m[2], m[1]], [A[3], A[4], C[2], m[2]],
                [m[0], m[1], C[1], C[0]], [m[1], m[2], C[2], C[1]]]
    for (i, k), (q, r) in zip([(4, 5), (9, 10), (14, 15), (19, 20), (20, 21), (25, 26), (30, 31), (35, 36), (40, 41), (41, 0)],
                              [(2, 3), (5, 6), (8, 9), (11, 12), (12, 13), (15, 16), (18, 19), (21, 22), (24, 25), (25, 0)]):
        N.f.append([a[i], a[k], c[r], c[q]])
    hole = {(r, i) for r in range(3) for i in (23, 24, 25)}
    for r, (a, c) in enumerate(zip(red[:-1], red[1:])):
        N.f += [[a[i], a[(i + 1) % 26], c[(i + 1) % 26], c[i]] for i in range(26) if (r, i) not in hole]

    # 拇指：掌侧那个 3×3 的洞正好 12 条边，和拇指一圈对上
    R5, R6, R7, R8 = red[:4]
    T0 = [R8[0], R7[0], R6[0], R5[0], R5[25], R5[24], R5[23], R6[23], R7[23], R8[23], R8[24], R8[25]]
    P = np.concatenate(N.p)
    T3 = ring["Thumb"][0]
    ax = S.ax["Thumb"]
    rel = P[T0] - ax.at(ax.knot[1] * .5)[0]
    phi = np.arctan2(rel @ ax.a, rel @ ax.b)
    off = min(range(12), key=lambda o: -np.cos(phi - np.roll(PHI, o)).sum())
    T0 = [T0[(i + off) % 12] for i in range(12)]
    # 洞口到拇指关节之间的三圈：在曲面上拉直线，再按弧长均分，虎口里才不会挤成一团
    q = np.linspace(0, 1, 25)[None, :, None]
    way = P[T0][:, None] * (1 - q) + P[T3][:, None] * q
    for _ in range(12):
        way[:, 1:-1] = S.project(way[:, 1:-1].reshape(-1, 3), 3).reshape(12, 23, 3)
        way[:, 1:-1] = way[:, 1:-1] * .5 + (way[:, :-2] + way[:, 2:]) * .25
    cum = np.concatenate([np.zeros((12, 1)), np.cumsum(np.linalg.norm(np.diff(way, axis=1), axis=2), 1)], 1)
    prev = np.array(T0)
    for w in (.27, .52, .77):
        cur = N.add(np.array([[np.interp(w * c[-1], c, l[:, a]) for a in range(3)] for c, l in zip(cum, way)]), .6)
        N.loft(prev, cur)
        prev = cur
        ring.setdefault("base", []).append(cur)
    N.loft(prev, T3)
    ring["T0"], ring["rows"], ring["red"] = np.array(T0), rows, red
    return S, N, ring


def relax(S, N, it=60):
    P, free = np.concatenate(N.p), np.concatenate(N.free)
    used = np.zeros(len(P), bool)
    used[np.unique(np.concatenate([np.array(f) for f in N.f]))] = True
    e = np.array([[f[i], f[(i + 1) % len(f)]] for f in N.f for i in range(len(f))])
    e = np.unique(np.sort(e, 1), axis=0)
    a, b = np.concatenate([e, e[:, ::-1]]).T
    deg = np.maximum(np.bincount(a, minlength=len(P)), 1)[:, None]
    mv = (free > 0) & used
    P[mv] = S.project(P[mv])
    P0 = P.copy()
    for _ in range(it):
        s = np.zeros_like(P)
        np.add.at(s, a, P[b])
        s /= deg
        q = P + .5 * (s - P) * free[:, None] + .2 * (P0 - P)
        P[mv] = S.project(q[mv], 2)
    return P, used


# ---- 权重 -------------------------------------------------------------------------------------------
BONES = ["ForeArm", "Hand"] + ["Hand%s%d" % (n, i) for n in ("Thumb",) + NAMES for i in (1, 2, 3)]


def _weights(S, N, ring, P):
    """每个点对 BONES 的权重。指节处三圈环线分到一成、一半、九成，掌指关节掌侧的过渡放得靠前（肉垫留在掌上）。"""
    n = len(P)
    col = {k: i for i, k in enumerate(BONES)}
    own, pin = np.zeros((n, 5)), np.zeros(n, bool)
    joint = np.zeros((n, 5, 2))                                               # 每根手指第 2、3 节各占多少
    who = [g for g in range(4) for _ in range(5)] + [3] + [g for g in (3, 2, 1, 0) for _ in range(5)] + [0]
    for i, nm in enumerate(NAMES + ("Thumb",)):
        ax = S.ax[nm]
        for r, (ids, t) in enumerate(zip(ring[nm + "_ids"], ring[nm + "_t"])):
            c = np.cos(PHI[[0, 3, 6, 9]] if len(ids) == 4 else PHI)
            h = .74 * (1 + c) / 2 + .48 * (1 - c) / 2
            if i == 4:
                h = h * 1.15
            joint[ids, i, 0] = _step((t - ax.knot[1]) / (2 * h) + .5)
            joint[ids, i, 1] = _step((t - ax.knot[2]) / (2 * h * .85) + .5)
            own[ids, i] = 1
            pin[ids] = r > 1 or i == 4
    for row in ring["rows"][1:]:
        own[row, who] = 1
    for g, m in enumerate(ring["web"]):
        own[m, g] = own[m, g + 1] = .5
    e0, e1 = np.array([[q[i], q[(i + 1) % len(q)]] for q in N.f for i in range(len(q))]).T
    e0, e1 = np.concatenate([e0, e1]), np.concatenate([e1, e0])
    deg = np.maximum(np.bincount(e0, minlength=n), 1)[:, None]

    def blur(W, keep, pin, k):
        for _ in range(k):
            s = np.zeros_like(W)
            np.add.at(s, e0, W[e1])
            W = np.where(pin[:, None], W, W * keep + s / deg * (1 - keep))
        return W
    up = np.sin(PHI)
    own[ring["T0"], 4] = .30 - .10 * up                                       # 虎口一侧跟得少，掌根一侧跟得多
    for ids, k in zip(ring["base"], ((.58, .14), (.84, .07), (.97, .01))):
        own[ids, 4] = k[0] - k[1] * up
    hold = own[:, 4] > .8
    hold[np.concatenate(ring["rows"][1:3])] = True
    own[:, 4] = blur(own[:, 4:], .4, hold | (own[:, :4].sum(1) > .99) & pin, 9)[:, 0]     # 往掌心和虎口背面匀开，拇指对掌时皮肤是整片跟过去的
    f = own.copy()
    for i, nm in enumerate(NAMES):
        ax = S.ax[nm]
        q = P - ax.M
        t, s = q @ ax.d, np.clip((q @ ax.b) / .8, -1, 1)
        f[:, i] *= _step((t - (.42 - .37 * s)) / (2 * (.88 - .13 * s)) + .5)
    hand = _step((P[:, 0] + .15) / 2.8 + .5)
    W = np.zeros((n, len(BONES)))
    rest = np.clip(1 - f.sum(1), 0, 1)
    W[:, 0], W[:, 1] = 1 - hand, rest * hand
    for i, nm in enumerate(NAMES + ("Thumb",)):
        g, a, b = f[:, i] * hand, joint[:, i, 0], joint[:, i, 1]
        for k, v in enumerate((g * (1 - a), g * (a - b), g * b)):
            W[:, col["Hand%s%d" % (nm, k + 1)]] = np.clip(v, 0, 1)
    W = blur(W, .55, pin | (P[:, 0] < -2), 3)
    return W / np.maximum(W.sum(1, keepdims=True), 1e-9)


# ---- 指甲 -------------------------------------------------------------------------------------------
RIM = [0, 1, 2, 3, 4, 9, 14, 19, 24, 23, 22, 21, 20, 15, 10, 5]                # 5×5 格子的外圈


def _nail(ax, long=1.0):
    """一片指甲：5×5 的格子，四周往肉里收一圈边。返回 (点, 面, 法线, (U, V))；U、V 是甲面上的横竖坐标。"""
    U, V = np.meshgrid(np.linspace(-1, 1, 5), np.linspace(0, 1, 5))
    t0, t1 = ax.knot[2] + .47 * ax.seg[2], ax.L + .16 * long - .44
    t = t0 + (t1 - t0) * (.14 * U ** 2 + (1 - .30 * U ** 2) * V)               # 甲根、甲尖都是弧
    s = np.clip((t - ax.cap) / (ax.L - ax.cap), 0, 1.2) * .78                  # 指尖往下圆，甲面接着往前直着走
    q = ax.prof(np.clip(t, 0, ax.L)) * np.sqrt(np.clip(1 - s ** 2.4, 0, 1))[..., None]
    a = U * q[..., 0] * .80 * (1 - .20 * (1 - V) ** 3 - .22 * V ** 4)
    c, n, d = ax.at(t)
    b = q[..., 1] * (1 - np.abs(a / q[..., 0]) ** ax.n) ** (1 / ax.n) + .05 * s ** 2 + .022
    G = c + a[..., None] * ax.a + b[..., None] * n
    du, dv = np.gradient(G, axis=1), np.gradient(G, axis=0)
    nm = np.cross(dv, du)
    nm /= np.linalg.norm(nm, axis=-1, keepdims=True)
    F = [[r * 5 + i, r * 5 + i + 1, r * 5 + i + 6, r * 5 + i + 5] for r in range(4) for i in range(4)]
    G, nm, n, d, U, V = (x.reshape(25, -1) for x in (G, nm, n, d, U, V))
    R = G[RIM] - n[RIM] * (.085 + .13 * V[RIM] ** 4) - d[RIM] * .07 * V[RIM] ** 4
    F += [[25 + i, 25 + (i + 1) % 16, RIM[(i + 1) % 16], RIM[i]] for i in range(16)]
    UV = np.concatenate([np.c_[U, V], np.c_[U, V][RIM] * 1.10 - [0, .05]])
    if np.cross(G[1] - G[0], G[5] - G[0]) @ nm[0] < 0:
        F = [f[::-1] for f in F]
    return np.concatenate([G, R]), F, np.concatenate([nm, nm[RIM]]), UV


# ---- 展开 -------------------------------------------------------------------------------------------
ATLAS = 30.0                                                                  # 贴图边长合多少厘米
SPOT = {"palm": (.3, .3), "Index": (16.0, .3), "Middle": (20.0, .3), "Ring": (24.2, .3), "Pinky": (16.0, 9.6), "Thumb": (22.1, 9.8), "neck": (.3, 17.0)}
NAIL_AT = {"Thumb": (23.6, 21.9), "Index": (27.4, 21.9), "Middle": (23.6, 25.1), "Ring": (27.4, 25.1), "Pinky": (23.6, 28.2)}     # 甲片中心
NAIL_ZOOM = 2.2
NECK_UV = (21.4, 12.6)


def _charts(S, N, ring, P):
    """每块展开图 {块名: {顶点: [(x, y), ...]}}，厘米。手指是剪开的筒，手掌是从小指侧剪开的筒；剪口上的点有两个位置。"""
    C = {}

    def put(c, ids, x, y):
        for i, a, e in zip(*(np.ravel(v) for v in np.broadcast_arrays(ids, x, y))):
            C.setdefault(c, {}).setdefault(int(i), []).append((float(a), float(e)))
    cols = [(4 + j) % 12 for j in range(13)]
    for n in NAMES + ("Thumb",):
        rings, ys = [np.asarray(r) for r in ring[n + "_ids"][:-1]], [np.broadcast_to(t, 12) for t in ring[n + "_t"][:-1]]
        tip = ring[n + "_ids"][-1]
        if n == "Thumb":                                                       # 虎口里那几圈没有正经的 t，按弧长往回量
            for r in ring["base"][::-1] + [ring["T0"]]:
                ys.insert(0, ys[0] - np.linalg.norm(P[r] - P[rings[0]], axis=1))
                rings.insert(0, r)
        w = np.mean([np.linalg.norm(np.roll(P[r], -1, 0) - P[r], axis=1).sum() for r in rings[1 if n != "Thumb" else 3:]])
        lo = min(y.min() for y in ys)
        for r, y in zip(rings, ys):
            put(n, r[cols], w * np.arange(13) / 12, y[cols] - lo)
        top = ys[-1].mean() - lo + .32
        put(n, tip[[2, 3, 0, 1, 1]], w * np.array([2, 5, 8, 11, 0]) / 12, top)
        put("dot", tip, SPOT[n][0] + np.array([0, .3, .3, 0]) + w * .4, SPOT[n][1] + top + .25 + np.array([0, 0, .3, .3]))
    red, rows = [np.asarray(r) for r in ring["red"]], [np.asarray(r) for r in ring["rows"]]
    o26, o42 = (12 + np.arange(27)) % 26, (20 + np.arange(43)) % 42
    w = np.mean([np.linalg.norm(np.diff(P[r[o26]], axis=0), axis=1) for r in red[3:]], 0)
    u26 = np.concatenate([[0], np.cumsum(w)]) * 15.3 / w.sum()
    u42 = np.interp(np.arange(43), [(KEEP[e] - 20) % 42 for e in o26[:-1]] + [42], u26)
    y = P[:, 0] + 6
    for r in red:
        put("palm", r[o26], u26, y[r[o26]])
    for r in rows:
        put("palm", r[o42], u42, y[r[o42]])
    for g, q, m in ring["mids"]:
        a, c = u42[(g - 20) % 42 + np.arange(5)], u26[(q - 12) % 26 + np.arange(3)]
        put("palm", m, (a[1:4] + np.interp([.5, 1, 1.5], [0, 1, 2], c)) / 2, y[m])
    for g, (m, A, B_) in enumerate(zip(ring["web"], NAMES[:-1], NAMES[1:])):   # 指缝：手背一半跟手背，掌侧一半跟手掌
        a, c = ring[A][0], ring[B_][0]
        for i, p, q, e in ((5 * g + 4, a[[2, 3]], c[[10, 9]], m[0]), (35 - 5 * g, c[[8, 9]], a[[4, 3]], m[2])):
            u0, u1 = u42[(i - 20) % 42], u42[(i - 20) % 42 + 1]
            put("palm", e, (u0 + u1) / 2, y[e])
            put("palm", p[1], u0 * .72 + u1 * .28, y[p[0]] + np.linalg.norm(P[p[1]] - P[p[0]]))
            put("palm", q[1], u0 * .28 + u1 * .72, y[q[0]] + np.linalg.norm(P[q[1]] - P[q[0]]))
            put("palm", m[1], (u0 + u1) / 2, y[e] + np.linalg.norm(P[m[1]] - P[e]))
    for c in C:
        if c != "dot":
            for k, v in C[c].items():
                C[c][k] = [(a + SPOT[c][0], e + SPOT[c][1]) for a, e in v]
    return C


def _cut(F, C):
    """按展开图拆点。返回 (原顶点号, uv 厘米, 面, 块名)。"""
    keys, src, uv, tag, out = {}, [], [], [], []
    order = ["dot", "palm"] + list(NAMES) + ["Thumb"]
    for f in F:
        c = next(k for k in order if all(i in C[k] for i in f))
        cand = [C[c][i] for i in f]
        one = np.mean([k[0] for k in cand if len(k) == 1] or [np.mean(k, 0) for k in cand], 0)
        q = []
        for i, k in zip(f, cand):
            j = min(range(len(k)), key=lambda j: (k[j][0] - one[0]) ** 2 + (k[j][1] - one[1]) ** 2)
            key = (i, c, j)
            if key not in keys:
                keys[key] = len(src)
                src.append(i), uv.append(k[j]), tag.append(c)
            q.append(keys[key])
        out.append(q)
    return np.array(src), np.array(uv), out, tag


# ---- 脖子 -------------------------------------------------------------------------------------------
@dataclass
class Neck:
    front: float = 6.5                         # 胸前做到颈根关节以下多少厘米
    side: float = 7.6                          # 肩上做到离中线多远
    back: float = .1
    relief: float = 1.0                        # 锁骨和胸锁乳突肌的起伏
    drawn: bool = False                        # 下巴的影子照 Tone.edge 画死在贴图里，脖子自己不分明暗，也不再收头投下来的影子


COLS = 36
TURN = np.linspace(-np.pi, np.pi, COLS + 1)
TURN = TURN - .35 * np.sin(TURN)                                              # 前面的列密一些；0 正前，正数往左
BONE = PchipInterpolator([0, 8, 22, 42, 62, 80, 180], [.78, .85, 1.12, 1.38, 1.45, 1.40, 1.55])
HOOK = PchipInterpolator([12, 16, 21, 28, 42, 62, 80], [.0, .42, .80, 1.08, 1.38, 1.45, 1.40])         # 锁骨的高度（离颈根关节多少厘米），按角度


class Column:
    """脖子和肩胸的皮肤：上段照 body 的脖子、下段照躯干，中间用一段缓弧接成斜方肌。厘米。"""

    def __init__(self, b, st):
        self.b, self.st = b, st
        self.root, self.nod = b.joints["Neck"][2] * 100, b.joints["Head"][2] * 100

    def lines(self, th, k=60):
        """每个角度一条从头里往下走到胸口的线，(点, 角度, 3)。"""
        th = np.asarray(th, float)
        up = lambda z: self.b.neck_at(th[None], np.asarray(z)[:, None] * .01) * 100
        dn = lambda z: self.b.torso_at(th[None], np.asarray(z)[:, None] * .01) * 100
        zA, zB = self.root + 4.7, self.root + .7
        A, B_ = up([zA + .2, zA]), dn([zB, zB - .2])
        unit = lambda v: v / np.linalg.norm(v, axis=-1, keepdims=True)
        L = np.linalg.norm(B_[0] - A[1], axis=-1, keepdims=True)
        ta, tb = unit(A[1] - A[0]) * L * 1.05, unit(B_[1] - B_[0]) * L * .95
        t = np.linspace(0, 1, k)[1:-1, None, None]
        h = (2 * t ** 3 - 3 * t ** 2 + 1) * A[1] + (t ** 3 - 2 * t ** 2 + t) * ta + (3 * t ** 2 - 2 * t ** 3) * B_[0] + (t ** 3 - t ** 2) * tb
        return np.concatenate([up(np.linspace(self.nod + 3.6, zA, k)), h, dn(np.linspace(zB, self.root - self.st.front - 1.5, 2 * k))])

    def at(self, th, z):
        """角度 th（弧度，0 正前，正数往左）、高度 z 处的表面点；th、z 是一样长的一维数组。"""
        M = self.lines(th)
        return np.array([[np.interp(-e, -M[:, i, 2], M[:, i, k]) for k in range(3)] for i, e in enumerate(z)])

    def path(self, deg, z):
        """皮肤上的一条线：(点, 朝外的法线)。"""
        th, z = np.radians(deg), self.root + z
        p = self.at(th, z)
        n = np.cross(self.at(th + .03, z) - p, self.at(th, z + .15) - p)
        return p, n / np.linalg.norm(n, axis=1, keepdims=True)

    def bone(self):
        """锁骨（左边），从胸骨切迹往外。"""
        deg = np.linspace(8, 80, 40)
        return self.path(deg, BONE(deg))

    def cord(self):
        """胸锁乳突肌前缘（左边），从切迹往耳后。"""
        z = np.linspace(.5, 10, 44)
        return self.path(np.interp(z, [.5, 1.3, 2.4, 4, 5.8, 7.8, 10], [6, 8, 13, 25, 47, 78, 108]), z)

    def relief(self, p):
        """沿法线的起伏（厘米）。"""
        q = np.abs(p) * [1, 0, 0] + p * [0, 1, 1]
        bone, cord = self.bone()[0], self.cord()[0]
        dc, tc, _ = _near(q, bone)
        dm, tm, _ = _near(q, cord)
        e = .20 * np.exp(-(dc / .42) ** 2) * np.interp(tc, [0, .12, .6, 1], [.6, 1, .7, .1])
        up, _, _ = _near(q, bone + [.2, .55, .75])
        e -= .12 * np.exp(-(up / .6) ** 2) * np.interp(tc, [0, .25, .7, 1], [0, 1, .8, 0])                       # 锁骨上窝
        e += .13 * np.exp(-(dm / .50) ** 2) * np.interp(tm, [0, .1, .45, .8, 1], [.6, 1, .8, .3, 0])
        e -= .16 * np.exp(-(p[:, 0] / .75) ** 2 - ((p[:, 2] - self.root - 1.35) / .7) ** 2) * (p[:, 1] < 1)       # 胸骨切迹
        return e * self.st.relief

    def grid(self):
        """(行, 列, 3) 的点，第一行在头里面。"""
        st, th = self.st, TURN[:-1]
        M = self.lines(th)
        arc = np.concatenate([np.zeros((1, COLS)), np.cumsum(np.linalg.norm(np.diff(M, axis=0), axis=2), 0)])
        a, z = np.abs(th), M[..., 2]
        i = [np.argmin(np.abs(a - np.radians(d))) for d in (50, 68, 90, 135)]                                        # 下沿：前面到 V 领以下，肩上到衬衫领下
        zR = [z[np.argmax(np.hypot(M[:, c, 0], M[:, c, 1] - 2.7) > r), c] for c, r in zip(i, (st.side, st.side, st.side, st.side - .2))]
        end = PchipInterpolator(np.radians([0, 24, 50, 68, 90, 135, 180]), [self.root - st.front, self.root - st.front * .74, *zR, self.root - st.back])(a)
        hang = self.nod - self.root
        cut = lambda e: np.array([np.interp(-e[c], -z[:, c], arc[:, c]) for c in range(COLS)])
        S = [cut(np.full(COLS, self.root + hang * f)) for f in (1.39, 1.14, .95, .78, .62)]
        lo, ridge = cut(end), cut(self.root + BONE(np.degrees(a)))             # 有一排点正好沿着锁骨走，起伏才不会锯齿
        gap = np.minimum(.55, (lo - ridge) * .3)
        S += [S[4] + (ridge - gap - S[4]) * f for f in (.17, .34, .52, .74, 1)] + [ridge]
        S += [ridge + gap + (lo - ridge - gap) * f for f in np.linspace(0, 1, 6)]
        G = np.array([[[np.interp(s[c], arc[:, c], M[:, c, k]) for k in range(3)] for c in range(COLS)] for s in S])
        n = np.cross(np.gradient(G, axis=0), np.roll(G, -1, 1) - np.roll(G, 1, 1))
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        n *= np.sign((n * (G - [0, 2.5, 0]) * [1, 1, 0]).sum(-1, keepdims=True).sum(0, keepdims=True))
        return G + n * self.relief(G.reshape(-1, 3)).reshape(G.shape[:2])[..., None]


def _near(p, line, far=np.inf):
    """点到折线的距离、最近处在折线上的比例、最近点。超过 far 的不算（距离给无穷大）。"""
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    t = np.linspace(0, 1, 700)
    q = np.stack([np.interp(t * L[-1], L, line[:, k]) for k in range(3)], -1)
    d, i = cKDTree(q).query(p, distance_upper_bound=far)
    i = np.minimum(i, len(t) - 1)
    return d, t[i], q[i]


def _neck_mesh(b, st):
    """返回 (点 厘米, 面)。背后正中剪开，剪口上的点有两份。"""
    G = Column(b, st).grid()
    G = np.concatenate([G, G[:, :1]], 1)
    m, n, _ = G.shape
    F = [[r * n + i, r * n + i + 1, (r + 1) * n + i + 1, (r + 1) * n + i][::-1] for r in range(m - 1) for i in range(n - 1)]
    return G.reshape(-1, 3), F


@lru_cache(None)
def _neck_uv():
    """按默认身体算一次，别的身体照用：顶点一一对应，贴图就能通用。"""
    P, _ = _neck_mesh(B.Body(), Neck())
    G = P.reshape(-1, COLS + 1, 3)
    d = np.linalg.norm(np.diff(G[:, COLS // 2], axis=0), axis=1)               # 按正前方的弧长排行，藏在头里和衣服里的压短
    d[:2] *= .3
    d[-3:] *= .6
    v = np.concatenate([[0], np.cumsum(d)]) / d.sum()
    u = (TURN + np.pi) / (2 * np.pi) * .75 + np.linspace(0, 1, COLS + 1) * .25
    return np.stack([np.broadcast_to(u, G.shape[:2]) * NECK_UV[0] + SPOT["neck"][0],
                     SPOT["neck"][1] + NECK_UV[1] * (1 - np.broadcast_to(v[:, None], G.shape[:2]))], -1).reshape(-1, 2)


# ---- 成品 -------------------------------------------------------------------------------------------
def _face():
    import face
    return face.Style()


def _hand(h, b):
    S, N, ring = net(h, b)
    P, _ = relax(S, N)
    return S, N, ring, P


def _shade(P, N, ring):
    """明暗用的法线：按距离把附近朝向相近的法线揉在一起（掌、腕揉得宽，手指窄），交界线才是干净的弧线，不跟着布线拐；
    指缝再按网格揉几遍、往掌侧偏一点，亮条到指根收成尖。P 是手里的厘米。"""
    n = normals(P * .01, N.f)
    area, dip, near = np.zeros((3, len(P)))
    for f in N.f:
        q = P[f]
        area[f] += np.linalg.norm(np.cross(q[1] - q[0], q[2] - q[0])) / len(f)
    unit = lambda x: x / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-9)
    size = np.full(len(P), .28)
    size[np.concatenate(ring["rows"][2:] + ring["red"] + [m[2] for m in ring["mids"]] + ring["base"][:1])] = .70
    size[np.concatenate(ring["web"] + ring["base"][1:])] = .42
    size[np.concatenate(ring["rows"][:2])] = .85
    e = np.array([[f[i], f[(i + 1) % len(f)]] for f in N.f for i in range(len(f))])
    a, b = np.concatenate([e, e[:, ::-1]]).T
    deg = np.maximum(np.bincount(a, minlength=len(P)), 1)
    for _ in range(8):
        size = size + (np.bincount(a, size[b], len(P)) / deg - size) * .6
    wide = _step((size - .30) / .15)
    near[np.concatenate(ring["web"] + [ring[m][0] for m in NAMES] + ring["rows"][1:2])] = 1
    for _ in range(2):
        near = np.maximum(near, .7 * np.bincount(a, near[b], len(P)) / deg)
    for m in NAMES:
        for r, k in zip(ring[m][:2], (.5, .2)):
            dip[r[[3, 9]]], dip[r[[4, 8]]] = k, k * .6
    dip[[m[1] for m in ring["web"]]], dip[[m[2] for m in ring["web"]]] = 1.8, 1.0
    d2 = ((P[:, None] - P[None]) ** 2).sum(-1)
    for k in range(3):
        if k == 2:
            for _ in range(6):
                s = np.stack([np.bincount(a, n[b, i], len(P)) for i in range(3)], -1) / deg[:, None]
                n = unit(n + (s - n) * (.5 * near)[:, None])
            n, size = unit(n - dip[:, None] * [0, 0, 1]), size * .6
        n = unit((np.exp(-d2 / (2 * size[:, None] ** 2)) * np.clip(n @ n.T, 0, 1) ** 2 * area) @ n)
    for _ in range(8):
        s = np.stack([np.bincount(a, n[b, i], len(P)) for i in range(3)], -1) / deg[:, None]
        n = unit(n + (s - n) * (.5 * wide)[:, None])
    return n


@lru_cache(None)
def _layout():
    """展开图只按默认的手算一次：布线固定，换了尺寸的手也是同一套点号、同一张贴图。"""
    S, N, ring, P = _hand(Hand(), B.Body())
    src, uv, F, tag = _cut(N.f, _charts(S, N, ring, P))
    nails = {}
    for n in NAMES + ("Thumb",):
        ax = S.ax[n]
        v, f, _, U = _nail(ax)
        c, _, d = ax.at(ax.L - .6)
        q = np.stack([(v - c) @ ax.a, (v - c) @ d], -1)[:25]
        q -= (q.max(0) + q.min(0)) / 2
        q = np.concatenate([q, q[RIM] + np.sign(np.round(q[RIM], 2)) * .035])
        nails[n] = q * NAIL_ZOOM + NAIL_AT[n]
    return src, uv, F, tag, nails, (S, ring, P)


def build(b=None, hand=None, neck=None, nails=True, ink_color=None):
    """返回 [Part]：hand_l、hand_r、nail_l、nail_r、neck。hand / neck 给 False 就不做那一件。

    换尺寸传 Hand(length=, thick=, wide=, nail=, digits=)、Neck(...)；骨架的手指用 joints(hand, b)。贴图通用，不用跟着重画。
    描边和脸同一种线（粗细、颜色）。
    """
    b = b or B.Body()
    ink = dict(ink=.0007, ink_color=ink_color or _face().ink)
    out = []
    if hand is not False:
        hand = hand or Hand()
        S, N, ring, P = _hand(hand, b)
        src, uv, F, _, nail_uv, _ = _layout()
        W = _weights(S, N, ring, P)[src]
        v = S.world(P)
        out += _pair("hand", v[src], F, uv / ATLAS, {k: W[:, i] for i, k in enumerate(BONES)}, _shade(P, N, ring)[src], **ink)
        if nails:
            V, G, U, M, w, n = [], [], [], [], {}, 0
            for nm in NAMES + ("Thumb",):
                q, f, nn, _ = _nail(S.ax[nm], hand.nail)
                V.append(S.world(q)), M.append(nn), U.append(nail_uv[nm] / ATLAS)
                G += [[i + n for i in k] for k in f]
                w["Hand%s3" % nm] = (n, n + len(q))
                n += len(q)
            bones = {k: ((np.arange(n) >= a) & (np.arange(n) < e)).astype(float) for k, (a, e) in w.items()}
            out += _pair("nail", np.concatenate(V), G, np.concatenate(U), bones, normals=np.concatenate(M), ink=0)
    if neck is not False:
        neck = neck or Neck()
        p, f = _neck_mesh(b, neck)
        n, k = normals(p * .01, f), None
        if neck.drawn:                                                        # 法线朝前上方：光从哪边来都是亮的
            k = _step((p[:, 2] - Column(b, neck).root) / 1.6 + .5)
            n = n * (1 - k[:, None]) + (n * .3 + np.array([0, -.45, .9])) * k[:, None]
            n /= np.linalg.norm(n, axis=1, keepdims=True)
        out.append(Part("neck", p * .01, f, "skin", _neck_uv() / ATLAS, only=("Spine2", "Neck", "Head", "LeftShoulder", "RightShoulder"), rounds=3, normals=n, drawn=k, **ink))
    return out


def _pair(name, v, f, uv, bones, normals=None, **kw):
    """左手和镜像的右手。"""
    m = np.array([-1., 1, 1])
    w = {k: x for k, x in bones.items() if x.max() > 0}
    return [Part(name + "_l", v, f, "skin", uv, bones={"Left" + k: x for k, x in w.items()}, normals=normals, **kw),
            Part(name + "_r", v * m, [q[::-1] for q in f], "skin", uv, bones={"Right" + k: x for k, x in w.items()},
                 normals=None if normals is None else normals * m, **kw)]


def joints(hand=None, b=None):
    """左手的指关节 {'Thumb1': (x, y, z), ... 'Pinky4'}（米，4 是指尖），直接传给 rig.armature(fingers=)。"""
    S = Shape(hand or Hand(), b or B.Body())
    return {"%s%d" % (n, i + 1): tuple(float(x) for x in p) for n in ("Thumb",) + NAMES for i, p in enumerate(S.world(S.ax[n].joints()))}


JOINTS = joints()


# ---- 贴图 -------------------------------------------------------------------------------------------
@dataclass
class Tone:
    """一套肤色。skin、shade 默认跟脸走，换角色时传那张脸的 skin、skin_shade；后面三个是乘在肤色上的淡色，画在贴图里。"""
    skin: str = field(default_factory=lambda: _face().skin)
    shade: str = field(default_factory=lambda: _face().skin_shade)
    flush: str = "#FFB3A4"                     # 关节、指尖的血色
    line: str = "#C97F70"                      # 掌纹、指节褶、锁骨下的线
    nail: str = "#FFD2CF"
    rosy: float = 1.0                          # 血色深浅
    cast: float = .32                          # 下巴投影深浅，0 不画。游戏里还有实时投影叠上来，再深就脏了（Neck.drawn 的脖子不收实时投影，画足）
    edge: tuple = (5.2, 0., 0., 3.0)           # 投影的下沿：正前方离颈根多高，往她右手边、左手边每厘米抬多少，边有多软（厘米）
    cords: float = .15                         # 脖子上两条筋的线


# 掌纹（手掌朝上看的 x、y），每条：点、粗细（厘米）、深浅
CREASE = [([(5.50, -1.72), (5.32, -1.30), (4.6, -.75), (3.4, -.30), (2.0, -.18), (.9, -.35)], .055, .62),
          ([(5.56, -1.62), (5.44, -1.15), (5.05, -.35), (4.35, .75), (3.6, 1.75)], .045, .48),
          ([(5.35, 2.75), (5.75, 1.75), (6.25, .55), (6.85, -.45), (7.45, -1.15)], .050, .56)]


def _rgb(h):
    return np.array([int(h.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)], float) / 255


def _bake(v, f, uv, n):
    """把顶点属性铺到 n×n 的贴图上。返回 (像素行, 列, 插值后的属性)，每个像素只属于一个三角形。"""
    Y, X, A = [], [], []
    done = np.zeros((n, n), bool)
    px = np.stack([uv[:, 0] * n - .5, (1 - uv[:, 1]) * n - .5], -1)
    for q in f:
        for t in ((q[0], q[i], q[i + 1]) for i in range(1, len(q) - 1)):
            a, b, c = px[list(t)]
            lo, hi = np.floor(np.minimum(np.minimum(a, b), c)).astype(int), np.ceil(np.maximum(np.maximum(a, b), c)).astype(int)
            x, y = np.meshgrid(np.arange(max(lo[0], 0), min(hi[0], n - 1) + 1), np.arange(max(lo[1], 0), min(hi[1], n - 1) + 1))
            D = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
            if abs(D) < 1e-9:
                continue
            u = ((x - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (y - a[1])) / D
            w = ((b[0] - a[0]) * (y - a[1]) - (x - a[0]) * (b[1] - a[1])) / D
            m = (u >= -1e-4) & (w >= -1e-4) & (u + w <= 1 + 1e-4) & ~done[y, x]
            if m.any():
                y, x, u, w = y[m], x[m], u[m][:, None], w[m][:, None]
                done[y, x] = True
                Y.append(y), X.append(x), A.append(v[t[0]] * (1 - u - w) + v[t[1]] * u + v[t[2]] * w)
    return np.concatenate(Y), np.concatenate(X), np.concatenate(A)


class Paint:
    """一批像素的颜色，tint 是往上叠一层淡色。"""

    def __init__(self, k):
        self.c = np.ones((k, 3))

    def tint(self, mask, color):
        self.c *= 1 + (color - 1) * np.clip(mask, 0, 1)[:, None]


def _stroke(p, pts, width, up=None):
    """一笔两头淡出的线。up 是各点处皮肤的法线，量距离时不算这个方向（网格是折面，和曲线差一点高低）。"""
    c = mesh.catmull(pts, 80)
    d, t, q = _near(p, c, width * 3 if up is None else 1.0)
    if up is not None:
        n = np.stack([np.interp(t, np.linspace(0, 1, len(up)), up[:, k]) for k in range(3)], -1)
        v = np.where(np.isfinite(d)[:, None], p - q, 9)
        d = np.linalg.norm(v - (v * n).sum(1, keepdims=True) * n, axis=1)
    ends = np.sin(np.pi * np.clip(t, .02, .98)) ** .6                          # 细到不足一个像素会断成锯齿，所以两头收一半粗细、其余靠变淡
    w = width * np.clip(ends, .5, 1)
    return (1 - _step((d - w * .35) / (w * .75))) * np.clip(ends * 1.5 - .1, 0, 1)


def paint_skin(path, tone=None, n=2048):
    """手、指甲、脖子共用的一张皮肤贴图（乘在肤色上）。"""
    from PIL import Image
    from scipy.ndimage import distance_transform_edt
    t_ = tone or Tone()
    src, uv, F, tag, nails, (S, ring, P) = _layout()
    flush, line, k = _rgb(t_.flush), _rgb(t_.line), t_.rosy
    img = np.ones((n, n, 3))
    mask = np.zeros((n, n), bool)

    def put(y, x, c):
        img[y, x], mask[y, x] = c, True
    g = lambda x, s: np.exp(-(x / s) ** 2)
    tag = np.array(tag)
    owner = np.array([tag[f[0]] for f in F])
    p3 = P[src]
    dusk = _rgb(t_.shade) / _rgb(t_.skin)
    webs = np.array([P[m[1]] for m in ring["web"]])
    grad = S.grad(p3)

    def palm(c, p, up):
        """按手里的坐标画：掌指关节、大小鱼际、掌纹、指缝。手指根部也过一遍，接缝两边才连得上。"""
        back, pad = _step(up * .8 + .5), _step(-up * .8 + .5)
        for m in NAMES:
            ax = S.ax[m]
            q = p - ax.surf(np.array([.10]), np.array([0.]))[0]
            c.tint(k * .115 * back * g(q @ ax.d, .95) * g(q @ ax.a, .72), flush)
        c.tint(k * .10 * back * _step((p[:, 0] - 3) / 6), flush)
        c.tint(k * .20 * pad * np.clip(_bump(p[:, 0], p[:, 1], (3.1, -1.9), (2.2, 1.2), -36) + _bump(p[:, 0], p[:, 1], (2.7, 2.1), (2.6, .9), 5)
                                       + _bump(p[:, 0], p[:, 1], (7.4, .2), (1.0, 3.2), 0), 0, 1), flush)
        flat = p * [1, 1, 0]
        for pts, w, a in CREASE:
            c.tint(a * _step((-up - .15) / .4) * _stroke(flat, [(e[0], e[1], 0) for e in pts], w), line)      # 掌缘上不画，拐过去会拉丝
        c.tint(.55 * g(np.linalg.norm(p[:, None] - webs, axis=2).min(1), .52), dusk)

    for nm in NAMES + ("Thumb",):                                             # 手指：按离关节的弧长和绕指角度画
        ax = S.ax[nm]
        ids = np.unique(np.concatenate([f for f, o in zip(F, owner) if o == nm]))
        t, fade = np.zeros(len(src)), np.ones(len(src))
        at = {}
        for r, q in zip(ring[nm + "_ids"], ring[nm + "_t"]):
            at.update({int(i): float(e) for i, e in zip(r, np.broadcast_to(q, len(r)))})
        if nm == "Thumb":
            for r in [ring["T0"]] + ring["base"]:
                at.update({int(i): float((P[i] - ax.M) @ ax.d) for i in r})
        t[ids] = [at[int(src[i])] for i in ids]
        root = [ring["T0"]] + ring["base"] if nm == "Thumb" else ring[nm + "_ids"][:3]            # 和手掌那块相接的地方血色从 0 渐起
        for r, e in zip(root, (0, .3, .7, 1)):
            fade[np.isin(src, r)] = e
        c, up, _ = ax.at(t)
        q = p3 - c
        y, x, A = _bake(np.concatenate([p3, t[:, None], (q @ ax.a)[:, None], (q * up).sum(1)[:, None], grad, fade[:, None]], 1),
                        [f for f, o in zip(F, owner) if o == nm], uv / ATLAS, n)
        t, up = A[:, 3], A[:, 5] / np.maximum(np.hypot(A[:, 4], A[:, 5]), 1e-6)          # up: 1 手背，-1 掌侧
        c = Paint(len(t))
        palm(c, A[:, :3], A[:, 8])
        k1, k2, L3 = ax.knot[1], ax.knot[2], ax.seg[2]
        back, pad, fade = _step(up * .8 + .5), _step(-up * .8 + .5), A[:, 9]
        c.tint(k * .15 * fade * _step((t - k1 * .35) / (ax.L - k1 * .35)), flush)
        c.tint(k * (.22 + .10 * pad) * _step((t - k2 - .15 * L3) / (.8 * L3)), flush)
        c.tint(k * .17 * fade * back * g(t - k1, .80), flush)
        c.tint(k * .12 * back * g(t - k2, .55), flush)
        w = ax.size(np.array([k1]))[0][0, 0]
        arc = np.clip(1 - (A[:, 4] / w) ** 2, 0, 1)
        for j, amp in ((k1, .44), (k2, .36)):                                 # 关节的褶，两头淡出；手背上只留一点点
            c.tint(amp * pad * arc * g(t - j - .10 * arc, .030), line)
            c.tint(amp * .40 * back * arc ** 3 * g(t - j + .04 - .09 * arc, .024), line)
        if nm != "Thumb":
            lo = ring[nm + "_t"][0].max() - .02
            c.tint(.36 * pad * arc * g(t - lo - .05 * arc, .032), line)
        put(y, x, c.c)
    y, x, _ = _bake(p3, [f for f, o in zip(F, owner) if o == "dot"], uv / ATLAS, n)          # 指尖正中的小方块
    c = Paint(len(y))
    for a in (.10, .15, .27):
        c.tint(np.full(len(y), a * k), flush)
    put(y, x, c.c)
    y, x, A = _bake(np.concatenate([p3, grad], 1), [f for f, o in zip(F, owner) if o == "palm"], uv / ATLAS, n)
    c = Paint(len(y))
    palm(c, A[:, :3], A[:, 5])
    c.tint(.26 * _step(-A[:, 5]) * _stroke(A[:, :3] * [1, 1, 0], [(.22, -1.1, 0), (.02, -.3, 0), (.05, .7, 0), (.20, 1.3, 0)], .040), line)   # 腕横纹
    put(y, x, c.c)

    for m, q in nails.items():                                                # 指甲：U 横、V 从甲根到甲尖
        _, f, _, U = _nail(S.ax[m])
        y, x, A = _bake(U, f, q / ATLAS, n)
        u, v = np.abs(A[:, 0]), A[:, 1]
        c = Paint(len(u))
        c.tint(.78 + .22 * _step((.75 - v) / .75), _rgb(t_.nail))
        tip = _step((v - .83 - .06 * u ** 2) / .035)
        moon = .55 * _step((.17 - v - .20 * u ** 2) / .05)
        gleam = .85 * _step((.13 - np.abs(A[:, 0] + .38 - .10 * (v - .5))) / .05) * _step((v - .30) / .05) * _step((.70 - v) / .05)
        c.c += (1 - c.c) * np.clip(np.maximum(np.maximum(tip * .82, moon), gleam), 0, 1)[:, None]
        rim = np.maximum(np.maximum(_step((u - .90) / .08), _step((.055 - v) / .045)), .5 * _step((v - .965) / .03))
        c.tint(.40 * rim, line)
        put(y, x, c.c)

    b = B.Body()                                                              # 脖子：按没有起伏的底面量距离
    col = Column(b, Neck())
    q, f = _neck_mesh(b, Neck(relief=0))
    y, x, A = _bake(np.concatenate([q, np.tile(TURN, len(q) // (COLS + 1))[:, None]], 1), f, _neck_uv() / ATLAS, n)
    p, th = A[:, :3], A[:, 3]
    z, X = p[:, 2] - col.root, p[:, 0]
    c = Paint(len(p))
    ax_ = p * [0, 1, 1] + np.abs(p) * [1, 0, 0]
    c.tint(k * .10 * g(X, 3.4) * _step((2 - z) / 6) * (np.abs(th) < 1.6), flush)
    (bone, bn), (cord, cn) = col.bone(), col.cord()
    dc, tc, near = _near(ax_, bone)
    c.tint(.42 * np.where(ax_[:, 2] < near[:, 2], g(dc, .50), g(dc, .10)) * np.interp(tc, [0, .06, .2, .55, .8], [0, .8, 1, .45, 0]), dusk)
    hd = np.array([12, 14, 17, 21, 26, 32, 40, 50, 60.]); hk, hn = col.path(hd, HOOK(hd))
    c.tint(.50 * _stroke(ax_, hk, .080, hn), line)
    c.tint(t_.cords * _stroke(ax_, cord[0:21:4], .13, cn[0:21:4]), line)
    # 下巴的投影：光从左前上方来，下沿往右边斜下去；过了耳根收到下颌里，颈后归头发和明暗管。右后侧本来就背光，减半，免得叠成两层
    e0, right, left, soft = t_.edge
    edge = e0 + np.where(X < 0, right, left) * X
    edge = edge + (11.5 - edge) * _step((np.abs(np.degrees(th)) - 72) / 62)
    c.tint(t_.cast * _step((z - edge) / soft), dusk)
    put(y, x, c.c)
    d, i = distance_transform_edt(~mask, return_indices=True)                  # 每块往外扩 12 像素，缩小时不漏白
    img = np.where((d < 12 * n / 2048)[..., None], img[i[0], i[1]], 1.0)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    dot = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 + 1 / 32                # 有序抖动：淡渐变只跨几级灰度，直接取整会看到台阶
    Image.fromarray((np.clip(img, 0, 1) * 255 + np.tile(dot, (n // 4, n // 4))[..., None]).clip(0, 255).astype("uint8"), "RGB").save(path)
    return path


def mats(texdir, tone=None, n=2048):
    t = tone or Tone()
    return {"skin": Mat(t.skin, t.shade, paint_skin(os.path.join(texdir, "skin_body.png"), t, n), kind="skin")}


# ---- 姿势 -------------------------------------------------------------------------------------------
# 每根手指：掌指屈、张开（往小指侧为正）、近端指间屈、远端指间屈；拇指：腕掌屈、外展、内旋、掌指屈、指间屈
POSES = {
    "tpose": dict(Index=(0, 0, 0, 0), Middle=(0, 0, 0, 0), Ring=(0, 0, 0, 0), Pinky=(0, 0, 0, 0), Thumb=(0, 0, 0, 0, 0)),
    "relax": dict(Index=(7, 5, 12, 6), Middle=(8, 0, 14, 7), Ring=(10, -5, 16, 8), Pinky=(17, -11, 17, 8), Thumb=(12, 6, 13, 5, 10)),
    "fist": dict(Index=(76, 2, 132, 62), Middle=(80, 0, 130, 60), Ring=(84, -2, 128, 58), Pinky=(88, -4, 128, 56), Thumb=(32, 6, 12, 40, 48)),
    "peace": dict(Index=(-4, -7, 4, 2), Middle=(-4, 9, 4, 2), Ring=(75, -3, 110, 73), Pinky=(91, -7, 99, 72), Thumb=(21, 1, 14, 62, 20)),
}


def pose(arm, kind="relax", hand=None, sides=("Left", "Right"), gain=1.0):
    """摆手指。kind 是 POSES 里的名字，或者同样格式的字典。骨架要用 joints() 的关节建。"""
    from mathutils import Matrix, Quaternion, Vector
    import rig
    S = Shape(hand or Hand(), B.Body())
    P = POSES[kind] if isinstance(kind, str) else kind
    for side in sides:
        m = 1 if side == "Left" else -1
        for nm, q in P.items():
            ax = S.ax[nm]
            _, up, fwd = ax.at(ax.knot)
            thumb = nm == "Thumb"
            for k in range(3):
                b = arm.pose.bones[rig.bone("%sHand%s%d" % (side, nm, k + 1))]
                R = b.bone.matrix_local.to_3x3().inverted()
                ax_ = lambda v: (R @ Vector((v[0], v[1] * m, v[2] * m))).normalized()          # 镜像后的转轴（伪矢量）
                flex = q[0] if k == 0 else (q[k + 2] if thumb else q[k + 1])
                r = Quaternion(ax_(ax.a), np.radians(flex * gain))
                if k == 0:
                    r = Quaternion(ax_(up[0]), np.radians(q[1] * gain)) @ r
                    if thumb:
                        r = r @ Quaternion(ax_(fwd[0]), np.radians(q[2] * gain))
                b.rotation_mode = "QUATERNION"
                b.rotation_quaternion = r
