"""女学生的发型：三个基础款 bob（短发）、long（长直发）、tied（扎起来的），其余靠 Style 变出来。

    build(b=None, st=Style()) -> [hair_cap, hair, hair_tail, hair_ahoge, hair_wisp, hair_tie]      没有的不在列表里
    mats(texdir, st=Style()) -> {"cuts_girl": Mat, "cuts_girl_tie": Mat}
    WEAR = {人物 id: Style}，COLORS = {路人 id: [三种发色的 Style]}

坐标和 hair.py 一样是厘米 (x, d, z)，下巴尖 z=0，d 朝脸前为正。发片、贴图、发束明暗都用 hair.py 的；这里多了三样东西：
垂到背后的长发贴着一层往下延长的外壳走（Style.drape 给出每个高度离背多远，衣服厚就往外推）；
马尾和辫子贴着一根自己的芯（Core）走，朝向和明暗都按芯算；飘动链可以按名字分、节数不限。
"""
import functools
import math
import os
from dataclasses import dataclass, replace
from types import SimpleNamespace

import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.spatial import cKDTree

import hair as HR
import head as H
import mesh
from hair import CHIN, smooth, unit
from parts import Mat, Part

# 扎起来的头发贴着头：每行同 hair.SHELL，高度、前深、半宽、后深、最宽处的深度
TIGHT = np.array([
    [-9.0, 6.0, 4.6, -6.0, -1.5], [-5.0, 6.6, 4.7, -6.1, -1.5], [-1.0, 7.4, 5.0, -6.3, -1.5], [1.0, 8.0, 5.6, -6.6, -1.5], [3.0, 8.6, 6.7, -7.4, -1.5],
    [5.0, 9.1, 7.8, -8.8, -1.5], [7.0, 9.5, 8.6, -10.5, -1.5], [9.0, 9.8, 9.1, -11.7, -1.5], [11.0, 10.0, 9.3, -12.2, -1.5], [13.0, 10.0, 9.2, -12.2, -1.48],
    [15.0, 9.7, 9.0, -11.7, -1.42], [16.8, 9.05, 8.2, -10.8, -1.32], [18.4, 8.05, 7.2, -9.7, -1.15], [19.8, 6.8, 6.05, -8.4, -.92], [21.0, 5.45, 4.85, -6.95, -.62],
    [22.0, 4.05, 3.65, -5.35, -.28], [22.75, 2.7, 2.4, -3.6, .08], [23.2, 1.5, 1.2, -1.65, .32], [23.35, .4, 0, .4, .4]])


@dataclass
class Strand(HR.Lock):
    chain: str = None                    # None 按方位自动归链；"" 跟着头不动；别的是链名，几束同名的归一条
    core: object = None                  # 贴着哪根芯走；空着贴头发外壳


# ---- 贴着走的面 ---------------------------------------------------------------------------------------
class Core:
    """一根弯的芯，粗细沿长度变；对发片来说和外壳是一回事。"""

    def __init__(self, axis, r):
        self.C = mesh.catmull(np.array(axis, float), 160)
        self.r = PchipInterpolator(np.linspace(0, 1, len(r)), r)(np.linspace(0, 1, 160))
        self.T = unit(np.gradient(self.C, axis=0))
        n = unit(np.cross(self.T[0], [0, 0, 1.0]) if abs(self.T[0][2]) < .95 else np.array([1.0, 0, 0]))
        self.X = np.empty_like(self.C)
        for i, t in enumerate(self.T):
            n = unit(n - t * (n @ t))
            self.X[i] = n
        self.Y = np.cross(self.T, self.X)
        self.t = cKDTree(self.C)

    def sd(self, q):
        q = np.asarray(q, float)
        d, i = self.t.query(q, k=3)
        w = 1 / (d ** 2 + 1e-4)
        w /= w.sum(-1, keepdims=True)
        c, t, r = ((A[i] * w[..., None]).sum(-2) for A in (self.C, self.T, self.r[:, None]))
        t = unit(t)
        p = q - c
        p = p - t * (p * t).sum(-1, keepdims=True)
        return np.linalg.norm(p, axis=-1) - r[..., 0], unit(p + 1e-7)

    def at(self, u, phi, k=1.0):
        """沿长度 u、绕芯 phi 度、离芯 k 倍半径处的点。"""
        i = np.clip(np.asarray(u, float) * 159, 0, 159)
        g = lambda A: np.stack([np.interp(i, np.arange(160), A[:, j]) for j in range(3)], -1)
        a = np.radians(phi)
        r = np.interp(i, np.arange(160), self.r) * k
        return g(self.C) + g(self.X) * (r * np.cos(a))[..., None] + g(self.Y) * (r * np.sin(a))[..., None]


def shell_of(st):
    t = (TIGHT if st.tight else HR.SHELL).copy()
    k = np.interp(t[:, 0], [14, 17.5, 19.8, 21.5, 23.3], [1, 1.05, 1.11, 1.26, 1.32])            # 头顶撑圆，发旋那里才不是一个尖
    t[:, 1], t[:, 2], t[:, 3] = (t[:, 1] - t[:, 4]) * k + t[:, 4], t[:, 2] * k, (t[:, 3] - t[:, 4]) * k + t[:, 4]
    v = 1 + (st.volume - 1) * smooth((t[:, 0] + 6) / 8)
    t[:, 1], t[:, 3], t[:, 2] = (t[:, 1] - t[:, 4]) * v + t[:, 4], (t[:, 3] - t[:, 4]) * v + t[:, 4], t[:, 2] * v
    k = t[:, 0] > 18
    t[k, 0] = 18 + (t[k, 0] - 18) * st.volume
    if st.drape:                                                               # 往下接一段垂在背后的面：过了脖子整片退到肩膀后面
        z, b, w = np.array(st.drape, float).T
        low = np.stack([z, np.interp(z, [-10, 6], [9.0, 9.6]), w, b, np.interp(z, [-8, 6], [0, 1]) * (-1.5 - b - 1.9) + b + 1.9], -1)[np.argsort(z)]
        t = t[t[:, 0] >= 7]
        t = np.concatenate([low, t])
    return HR.Shell(t)


# ---- 梳子：落点和常用的几种走法 ------------------------------------------------------------------------
def two(k, tips):
    """左右对称的束，右边把发尖次序和侧甩反过来。"""
    t = [tuple(q) + (0,) * (5 - len(q)) for q in tips]
    return tuple(t) if k > 0 else tuple((q[0], q[1], q[2], -q[3], q[4]) for q in t[::-1])


ONE = ((1, 1, 1),)
FORK = ((1.1, .68, .86, -.6, .2), (2.2, 1, 1))
SPLAY = ((1.0, .62, .80, -1.5, .3), (2.5, 1, 1), (.9, .70, .88, 1.3, .2))      # 两边的小尖往外撇开
FORK3 = ((1.0, .64, .82, -.7, .3), (2.2, 1, 1), (1.0, .72, .90, .5, .15))
XYZ = lambda *p: np.array(p, float)


class Comb:
    def __init__(self, sh, st):
        self.sh, self.st, self.out = sh, st, []
        self.g = np.random.default_rng(st.seed)

    def lock(self, name, path, width, tips=ONE, **k):
        self.out.append(Strand(name, path, width, tips, **k))

    def R(self, az, off=-1.4):
        return self.sh.root(az, .22, off)

    def T(self, az, r, off=0.0):
        a = math.radians(az)
        return self.sh.top(r * math.sin(a), self.sh.pole + r * math.cos(a), off)

    def fall(self, name, az, to, z1, width, tips=FORK, off=0.0, flick=None, turn=11.0, **k):
        """从发旋出来贴着外壳往下，方位从 az 转到 to，到 z1；flick = (多长, 转多少度, 朝哪个方位)，角度取负就是往里扣。"""
        a = lambda z: az + (to - az) * smooth((20.5 - z) / turn)
        zs = [z for z in (20.6, 18.4, 15.6, 12.6, 9.6, 6.4, 3.0, 0.0, -3.0, -6.5, -11, -17, -24, -31, -38, -45) if z > z1 + 1.2]
        p = [self.R(az), self.T(az, 2.4, off * .5 + .15)] + [self.sh.at(a(z), z, off * smooth((22 - z) / 5)) for z in zs + [z1]]
        self.lock(name, self.flick(p, flick), width, tips, **{**dict(prof=(1, 1, 1, .94, .74), tail=1.2, rows=(11, 6)), **k})

    def under(self, name, az, z0, z1, width, lv, tips=ONE, flick=None, sway=0.0, n=5, **k):
        """里层：从底帽里冒出来，在上层底下 lv 厘米处往下走，过了上层的发尖再浮出来。"""
        z = np.linspace(z0, z1, n)
        u = np.linspace(0, 1, n)
        p = [self.sh.at(az + sway * math.sin(q * 3.0), h, lv - 1.1 * (1 - smooth(q / .35)) + .7 * smooth((q - .5) / .5)) for q, h in zip(u, z)]
        self.lock(name, self.flick(p, flick), width, tips, **{**dict(prof=(1, 1, .95, .82), taper=.46, tail=1.15, layer="mid", fan=0, rows=(5, 6)), **k})

    def flick(self, p, f):
        if not f:
            return p
        l, ang, to = f
        q, s = math.radians(to), 1 if ang > 0 else -1
        return HR.curl(p, l, abs(ang), (s * math.sin(q), s * math.cos(q), 0), power=self.st.snap, n=4)

    def bang(self, name, az, xm, xt, zt, w, tips=ONE, off=0.0, dip=1.1, **k):
        """刘海：发旋往前拱过来，额头上在 xm，尖落到 (xt, zt)。"""
        F, T = self.sh.front, self.sh.top
        z = [q for q in (20.2, 17.4, 14.6, 12.2, 10.2) if q > zt + 1.0]
        x = lambda q: xm * (.62 + .38 * smooth((20.4 - q) / 5)) if q > 15 else xm + (xt - xm) * ((15 - q) / (15 - zt)) ** 1.4
        o = lambda q: off - dip * smooth((15 - q) / (15 - zt)) ** 1.5
        p = [self.R(az), T(xm * .16, 1.9, off - .2), T(xm * .34, 3.5, off - .1)] + [F(x(q), max(q, 7.5), o(q)) + [0, -.25 * max(7.5 - q, 0), min(q - 7.5, 0)] for q in z + [zt]]
        self.lock(name, p, w, tips, **{**dict(layer="bang", fan=12, prof=(1, 1, 1.03, .96, .74), tail=1.25, rows=(11, 6)), **k})

    def wisps(self, *rows):
        """额头空档里的细丝：(宽, 上 x, 中 x, 尖 x, 尖 z)。"""
        F = self.sh.front
        for i, (w, a, m, t, z) in enumerate(rows):
            self.lock("bang_s%d" % i, [F(a, 17, -.6), F((a + m) / 2, 14.6, -.35), F(m, 12.2, -.4), F((m + t) / 2, (12.2 + z) / 2, -.7), F(t, z, -1.2)], w,
                      layer="bang", fan=0, thick=.10, ridge=.34, prof=(.5, 1, 1), taper=.40, tail=1.05, rows=(4, 5), cols=2)

    def temple(self, k, w, low, tips=None, name="temple", **q):
        """鬓：压着刘海根部，垂在耳朵前面；low 是太阳穴以下的几个点 (x, d, z)。"""
        F, S, T = self.sh.front, self.sh.side, self.sh.top
        n = "l" if k > 0 else "r"
        x0 = min(8.15, self.sh.row(12.4)[1] * .9)
        p = [self.R(k * 38), T(k * 1.05, 1.5, -.3), T(k * 2.5, 2.8, .05), F(k * 4.7, 19.9, .15), S(4.6, 17.4, .0, k), S(4.6, 14.9, -.45, k), XYZ(k * x0, 4.5, 12.4)]
        self.lock(f"{name}_{n}", p + [XYZ(k * a, b, c) for a, b, c in low], w, two(k, tips or ((.9, .64, .84, -.35, .1), (1.7, 1, 1), (1.1, .70, .88, .25, .1))),
                  **{**dict(prof=(1, .98, .95, .90, .76), layer="side", rows=(13, 6), hug=(.22, .80)), **q})
        self.lock(f"{name}_in_{n}", [self.sh.at(k * 38, 18, -1.3), self.sh.at(k * 40, 15, -.9), XYZ(k * 7.6, 6.0, 13.0), XYZ(k * 7.4, 5.2, 10.6), XYZ(k * 7.0, 4.3, 8.4), XYZ(k * 6.7, 3.8, 7.0)],
                  3.4, thick=.25, prof=(1, 1, .92), taper=.60, tail=1.4, fan=0, rows=(5, 4), layer="side", hug=(.3, .5), cols=2, chain="")

    def pull(self, name, p0, p1, w, off=0.0, lift=.35, n=8, c=(0, -1.5, 10.5), root=None, soft=.34, **k):
        """梳到扎头发的地方 p1：绕着头心从 p0 转过去，中间拱起一点。p0 在发际；给了 root（方位）就从发旋出来，和刘海的根接得上。"""
        if root is not None:
            p0, k = self.T(root, 3.8, off), {**dict(fan=9, prof=(1, 1, 1, .84, .52, .26)), **k}
        c, p0, p1 = np.array(c, float), np.array(p0, float), np.array(p1, float)
        a, b = p0 - c, p1 - c
        ra, rb = np.linalg.norm(a), np.linalg.norm(b)
        a, b = a / ra, b / rb
        g = math.acos(np.clip(a @ b, -1, 1))
        P = []
        for u in np.linspace(0, 1, n):
            q = c + (a * math.sin((1 - u) * g) + b * math.sin(u * g)) / math.sin(g) * (ra + (rb - ra) * u)
            e = off + lift * math.sin(math.pi * u) - (1.6 * (1 - smooth(u / soft)) if root is None else 0)
            for _ in range(3):
                d, m = self.sh.sd(q)
                q = q + m * (e - d) * (1 - smooth((u - .80) / .2))
            P.append(q)
        if root is not None:
            P = [self.R(root), self.T(root, 1.9, off + .1)] + P
        self.lock(name, P, w, ONE, **{**dict(prof=(.45, .98, 1.08, .84, .52, .26), taper=.93, tail=2, fan=0, rows=(9, 2), thick=.22, ridge=.13, chain=""), **k})

    def tail(self, name, core, strands, chain, wave=0.0, turns=1.6, **k):
        """一束马尾：strands 每行 (绕芯多少度, 离芯几倍, 从哪到哪, 宽, 发尖)。"""
        for i, (phi, r, u0, u1, w, tips) in enumerate(strands):
            u = np.linspace(u0, u1, 9)
            f = self.g.uniform(0, 6.28)
            p = core.at(u, phi + wave * 26 * np.sin(u * turns * 6.28 + f), r * (1 + wave * .32 * np.sin(u * turns * 6.28 + f + 1.6)))
            self.lock(f"{name}_{i}", list(p), w, tips, **{**dict(layer="top", fan=5, prof=(.75, 1, 1.05, .98, .74), tail=1.25, rows=(9, 6), chain=chain, core=core), **k})


# ---- 刘海 ---------------------------------------------------------------------------------------------
def fringe(c, kind):
    b = c.bang
    if kind == "messy":                                                        # 夏鸣：碎，中间一束落到两眼之间，两边往外撇开
        n = dict(prof=(1, 1, 1, .92, .62), tail=1.15)
        b("bang_a", -8, -1.0, .7, 6.4, 4.3, ((.8, .72, .86, -1.2, .1), (2.4, 1, 1)), off=.12, **n)
        b("bang_b", 16, 2.0, 3.6, 8.2, 3.8, ((2.2, 1, 1), (.8, .74, .90, .8, .1)), off=-.12, **n)
        b("bang_c", -30, -3.4, -5.0, 8.4, 4.2, ((2.3, 1, 1), (.8, .70, .85, 1.0, .1)), off=-.05, **n)
        b("bang_d", 36, 4.4, 6.3, 7.6, 4.0, ((.8, .68, .84, -1.1, .1), (2.2, 1, 1)), off=.10, **n)
        for k, z in ((-1, 4.8), (1, 4.4)):
            b("bang_e" + "rl"[k > 0], k * 54, k * 6.6, k * 8.1, z, 4.4, two(-k, ((2.1, 1, 1), (.8, .68, .82, 1.1, .2))), off=.25, dip=.2, tail=1.2)
        c.wisps((.5, -2.4, -2.9, -2.2, 7.6), (.45, 3.0, 3.6, 4.4, 8.0))
    elif kind == "droop":                                                      # 沈望舒：软、厚，几束往一边倒，快盖到眼睛
        b("bang_a", 10, 1.4, -.9, 6.0, 4.6, ((2.3, 1, 1), (.9, .74, .88, .9, .1)), off=.15, prof=(1, 1, 1, .95, .66), tail=1.2)
        b("bang_b", -18, -2.2, -3.4, 7.4, 4.4, ((.9, .70, .86, -.9, .1), (2.2, 1, 1)), off=-.15, prof=(1, 1, 1, .95, .70), tail=1.2)
        b("bang_c", -42, -5.0, -6.3, 6.6, 4.4, ((2.1, 1, 1), (.9, .68, .84, .9, 0)), off=.05)
        b("bang_d", 34, 4.3, 4.4, 7.2, 4.4, ((.9, .70, .86, -1.0, 0), (2.2, 1, 1)), off=-.05, prof=(1, 1, 1, .95, .70), tail=1.2)
        for k, z in ((-1, 4.0), (1, 3.6)):
            b("bang_e" + "rl"[k > 0], k * 56, k * 6.9, k * 8.0, z, 4.6, two(-k, ((2.0, 1, 1), (.9, .72, .86, .7, .1))), off=.22, dip=.2)
        c.wisps((.5, 2.2, 1.2, 1.9, 6.6), (.42, -3.4, -3.9, -3.6, 6.4), (.42, 5.2, 5.6, 4.9, 6.8))
    elif kind == "sharp":                                                      # 闻风：偏分，尖长而利落
        n = dict(prof=(1, 1, 1, .94, .66), tail=1.15)
        b("bang_a", 10, 1.2, -1.0, 6.2, 4.6, ((2.5, 1, 1), (.8, .74, .88, 1.2, .1)), off=.15, **n)
        b("bang_b", 32, 3.8, 5.0, 8.1, 4.4, ((.8, .72, .86, -1.0, .1), (2.4, 1, 1)), off=-.08, **n)
        b("bang_c", -20, -2.4, -4.4, 8.3, 4.6, ((2.4, 1, 1), (.8, .70, .86, 1.1, .1)), off=-.05, **n)
        b("bang_d", -44, -5.2, -7.0, 6.2, 4.0, ((2.2, 1, 1), (.8, .72, .86, .8, 0)), off=.10, **n)
        for k, z in ((-1, 3.6), (1, 4.2)):
            b("bang_e" + "rl"[k > 0], k * 58, k * 7.1, k * 8.8, z, 4.4, two(-k, ((2.2, 1, 1), (.8, .72, .85, .9, .1))), off=.25, dip=.2)
        c.wisps((.5, .2, .9, .3, 7.2), (.42, 4.6, 5.4, 6.0, 7.0))
    elif kind == "blunt":                                                      # 殷半夏：齐刘海，切口平，底边略弯
        t = dict(prof=(1, 1, 1, 1, 1), tail=5, dip=1.3, rows=(12, 3), thick=.35, ridge=.10)
        for i, (x, w) in enumerate(((0, 3.7), (-3.3, 3.8), (3.3, 3.8), (-6.2, 3.6), (6.2, 3.6))):
            z = c.st.brow - .018 * x * x
            b("bang_%d" % i, x * 9, x * .98, x, z, w, ((1, .955, .992), (1.25, .955, 1), (1, .955, .988)), off=(.1, -.12, -.12, .05, .05)[i], **t)
    elif kind == "swept":                                                      # 路人甲：偏分，往两边分开
        b("bang_a", 16, 1.5, -1.9, 8.3, 4.6, ((1.7, 1, 1), (1.2, .74, .92, .6, 0)), off=.15)
        b("bang_b", -20, -2.4, -4.6, 8.2, 4.4, ((1.8, 1, 1), (1.0, .72, .90, .7, 0)), off=-.05)
        b("bang_c", 34, 4.0, 5.0, 8.4, 4.2, ((1.0, .72, .88, -.5, 0), (1.8, 1, 1)), off=-.02)
        for k in (-1, 1):
            b("bang_e" + "rl"[k > 0], k * 56, k * 6.4, k * 7.7, 6.0, 4.4, two(-k, ((1.9, 1, 1), (.9, .74, .88, .6, 0))), off=.15, dip=.4)
        c.wisps((.45, 2.4, 2.8, 2.2, 8.2), (.4, -4.2, -4.8, -5.2, 7.4))
    elif kind == "airy":                                                       # 路人乙：直而薄，尖参差
        for i, (x, xt, z, w) in enumerate(((-4.4, -5.0, 8.3, 3.9), (-1.6, -1.7, 8.9, 4.0), (1.5, 1.5, 9.1, 4.0), (4.4, 5.0, 8.4, 3.9))):
            b("bang_%d" % i, x * 8, x, xt, z, w, ((1, .74, .92, -.25, 0), (1.3, .80, 1, 0, 0), (1, .70, .89, .25, 0)), off=(.05, -.1, .08, -.05)[i], prof=(1, 1, 1, 1, .92), tail=1.5)
        for k in (-1, 1):
            b("bang_e" + "rl"[k > 0], k * 56, k * 6.8, k * 7.5, 6.6, 3.8, two(-k, ((1.9, 1, 1), (1, .78, .90, .4, 0))), off=.12, dip=.4)
    elif kind == "round":                                                      # 路人丙：盖住眉毛，两头低，尖是软的
        for i, (x, w) in enumerate(((0, 4.0), (-3.4, 4.0), (3.4, 4.0), (-6.1, 3.6), (6.1, 3.6))):
            b("bang_%d" % i, x * 9, x * .98, x * 1.02, 9.0 - .030 * x * x, w, ((1, .80, .96, -.1, 0), (1.3, .84, 1), (1, .78, .95, .1, 0)), off=(.1, -.1, -.1, .08, .08)[i],
              prof=(1, 1, 1, 1, .96), tail=1.7)


# ---- 基础款一：短发 ------------------------------------------------------------------------------------
def bob(sh, st):
    """三层：上层从发旋出来，盖到耳朵下面；中层垂到下巴；后颈一层贴着脖子。st.flip 决定外翘还是垂顺。"""
    c = Comb(sh, st)
    fringe(c, st.fringe)
    up, lo = st.flip[:3], st.flip[3:]
    j = lambda a: c.g.uniform(-a, a)
    for k, n in ((-1, "r"), (1, "l")):
        c.temple(k, 5.2, st.temple)
        c.lock("ear_" + n, [XYZ(k * 8.3, .9, 14.4), XYZ(k * 8.35, .8, 12.8), XYZ(k * 8.3, .5, 11.2), XYZ(k * 8.35, .0, 9.6), XYZ(k * 8.6, -.7, 7.8)], 3.2, two(k, ((1.2, .52, .82, -.2, 0), (1.5, 1, 1))),
               prof=(1, 1, .95, .8), taper=.45, tail=1.1, thick=.25, ridge=.2, layer="mid", fan=0, rows=(3, 4), chain="")
        for i, (az, to, dz, dl, da, head, off, w, tips) in enumerate((                # 高低错开，两层翘尖在剪影上分得开；越往后脑勺越长、越贴脖子
                (64, 104, .2, .6, 4, 90, .10, 6.4, SPLAY), (90, 119, 1.8, .2, 12, 102, .55, 4.8, FORK), (113, 138, -2.2, .6, -8, 124, .05, 6.8, SPLAY),
                (139, 151, .2, -.2, -18, 146, .52, 5.0, FORK), (160, 167, -3.6, -.6, -48, 164, .10, 6.6, SPLAY))):
            c.fall(f"top{i}_{n}", k * az, k * to + j(2), up[0] + dz + j(.6), w, two(k if i % 2 else -k, tips), off, (up[1] + dl + j(.4), up[2] + da + j(5), k * head), prof=(1, 1, 1, 1.02, .92), tail=1.45)
        for i, (az, dz, dl, da, head, lv) in enumerate(((102, .6, 1.2, 14, 92, -2.4), (120, -.8, .2, 2, 107, -2.4), (138, -2.0, -.9, -24, 133, -2.1), (156, -2.8, -2.0, -46, 156, -2.8), (172, -3.2, -2.4, -58, 170, -3.1))):
            c.under(f"mid{i}_{n}", k * az, 13, lo[0] + dz + j(.4), 5.2, lv, two(k if i % 2 else -k, FORK), (lo[1] + dl + j(.4), lo[2] + da + j(5), k * head), sway=k * 4, prof=(1, 1, 1, .94), tail=1.35)
        for i, (az, z) in enumerate(((122, 1.4), (143, .3), (164, .1))):
            c.under(f"nape{i}_{n}", k * az, 9, z, 5.0, -4.3 + .4 * (i % 2), ONE, (3.6, 22 - 6 * i, k * az), layer="nape", rows=(4, 4), cols=2)
    c.fall("top_c", 180, 180, up[0] - 2.4, 6.0, SPLAY, .52, (up[1] - .4, up[2] - 52, 186), prof=(1, 1, 1, 1.02, .92), tail=1.45)
    c.under("nape_c", 180, 9, 0, 5.4, -4.0, ONE, (3.6, 8, 178), layer="nape", rows=(4, 4), cols=2)
    g = dict(taper=.40, tail=1.15, thick=.45, prof=(1, 1, .9), rows=(7, 7), cols=2)
    for i, (az, to, z, l, a, head, w) in enumerate(st.over):                          # 搭在最外面的短束，剪影上部靠它们
        c.fall("over%d" % i, az, to, z, w, ONE, .60, (l, a, head), **g)
    if st.cowlick:
        cowlick(c, st.cowlick)
    for i, (k, d, z, r) in enumerate(((1, -.6, 17.5, 1.6), (-1, -1.6, 16.5, 1.7), (1, -4.5, 12.0, 1.9), (-1, -4.0, 9.5, 1.8))):      # 飞散的细丝
        c.lock("wisp_%d" % i, [sh.side(d, z, -.4, k), sh.side(d - .3, z - 2.4, r * .55, k), sh.side(d - .7, z - 5.2, r, k), sh.side(d - 1.2, z - 7.8, r * .9, k), sh.side(d - 1.4, z - 9.6, r * .3, k)], .24,
               taper=.45, fan=0, prof=(.4, 1, 1), thick=.03, ridge=.5, rows=(4, 5), cols=2, layer="wisp")
    return c.out


def cowlick(c, kind):
    if kind == "loop":                                                         # 夏鸣：头顶一根，往左前方弯成半圈
        o = c.sh.top(0, c.sh.pole + .4, -1.6)
        p = [(0, -.1, -.6), (-.3, .3, .8), (-.5, .7, 2.3), (-.2, 1.2, 3.8), (.7, 1.8, 5.0), (2.1, 2.5, 5.6), (3.5, 3.1, 5.3), (4.6, 3.6, 4.3), (5.2, 3.9, 3.1)]
        c.lock("ahoge_a", [o + q for q in np.array(p)], .95, fan=0, prof=(.3, .85, 1, .9), taper=.32, thick=.08, ridge=.42, rows=(6, 10), cols=2, layer="ahoge", up=(.45, 1, 0), shine=(.32, 1.2))
    else:                                                                      # 沈望舒：后脑勺睡翘的一撮，三根尖朝上叉开
        for i, (x, w, p) in enumerate((
                (.4, 2.0, ((0, 1.2, -1.6), (0, -.4, .2), (.3, -1.7, 1.8), (1.0, -2.6, 3.8), (2.2, -2.7, 5.9), (3.7, -2.0, 7.4), (5.2, -1.2, 7.9))),
                (-.5, 1.7, ((0, .8, -1.6), (-.1, -.9, .0), (-.2, -2.6, 1.0), (-.3, -4.2, 2.6), (.1, -5.2, 4.6), (.8, -5.4, 6.6))),
                (-1.2, 1.3, ((0, .6, -1.6), (-.4, -1.2, -.2), (-1.1, -3.2, .3), (-2.0, -5.0, 1.0), (-2.7, -6.4, 2.4), (-2.9, -7.0, 3.8))))):
            o = c.sh.top(x, -5.0, -.3)
            c.lock("ahoge_%d" % i, [o + q for q in np.array(p, float)], w, fan=0, prof=(.7, 1, 1, .9), taper=.34, tail=1.1, thick=.12, ridge=.40, rows=(5, 8), cols=2, layer="ahoge", up=(.3, -.7, .7), shine=(.40, 1.2))


# ---- 基础款二：长直发 ----------------------------------------------------------------------------------
def long(sh, st):
    """后面一整片，外层九束从发旋一直垂到底，里层六束填缝；过了脖子整片在肩膀后面。st.low 是发尾的高度。"""
    c = Comb(sh, st)
    fringe(c, st.fringe)
    z1, cut = st.low, st.blunt
    ends = ((1, .90, .982, -.2, 0), (1.4, 1, 1), (1, .93, .99, .2, 0)) if cut else ((1.0, .84, .95, -.4, 0), (2.0, 1, 1), (.8, .88, .97, .3, 0))
    e = dict(prof=(1, 1, 1, 1, 1, .92), tail=2.2, rows=(st.rows, 4), thick=.42) if cut else dict(prof=(1, 1, 1, 1, .96, .80), tail=1.4, rows=(st.rows, 5), thick=.48)
    nb = st.bins
    for i, a in enumerate(np.linspace(-1, 1, 9)):
        az = 180 - a * 114
        to = 180 - a * 80
        z = z1 + 3.4 * abs(a) ** 2.2 + (.5 if i % 2 else 0)
        c.fall("back_%d" % i, az, to, z, 5.4 - .5 * abs(a), ends if i % 2 else two(-1, ends), .30 if i % 2 else -.02, st.curl_in and (st.curl_in[0], st.curl_in[1], to), turn=13,
               chain="hair_%d" % min(int((a + 1) / 2 * nb), nb - 1), **e)
    for i, a in enumerate(np.linspace(-1, 1, 6)):
        z = np.array([8, 3, -2, -6.5, -12, *np.linspace(-18, z1 + 3.5, 4)] if z1 < -28 else [8, 3, -2, -6.5, -11, z1 + 2.5])
        p = [sh.at(180 - a * (66 if h > 0 else 62), h, -.95 - 1.7 * smooth((h + 1) / 8)) for h in z]
        c.lock("in_%d" % i, p, 5.0, ends, prof=(1, 1, 1, .95), tail=1.8, layer="mid", fan=0, rows=(st.rows - 5, 3), cols=2, thick=.2, chain="hair_%d" % min(int((a + 1) / 2 * nb), nb - 1))
    for k, n in ((-1, "r"), (1, "l")):
        if cut:                                                                # 公主切：齐颊一片，切口平；后面一束细的从耳前搭到肩上
            c.lock("panel_" + n, [c.R(k * 46), c.T(k * 46, 2.4, .1), sh.at(k * 47, 20.4, .15), sh.at(k * 50, 17.8, .1), sh.at(k * 54, 15.0, -.1), XYZ(k * 8.7, 5.4, 12.2), XYZ(k * 8.3, 5.5, 9.4),
                                  XYZ(k * 7.9, 5.6, 6.8), XYZ(k * 7.5, 5.7, 4.4), XYZ(k * 7.2, 5.8, 2.5)], 4.9, ((1, .955, .99), (1.3, .955, 1), (1, .955, .992)),
                   prof=(1, 1, 1, 1, 1), tail=5, rows=(13, 3), thick=.4, ridge=.1, layer="side", hug=(.55, .95), chain="side_" + n)
        y = st.front
        c.lock("front_" + n, [c.R(k * 62), c.T(k * 62, 2.4, -.1), sh.at(k * 64, 20.3, -.1), sh.at(k * 68, 17.4, -.1), sh.at(k * 72, 14.2, -.15), *[XYZ(k * a, b, z) for a, b, z in y]], 4.0 if cut else 5.0,
               two(k, ends), prof=(1, 1, 1, .92, .80), tail=2.4 if cut else 1.3, rows=(13, 5), thick=.4, layer="side", chain="side_" + n)
        if not cut:
            c.temple(k, 4.4, st.temple)
    if st.cowlick:
        cowlick(c, st.cowlick)
    return c.out


# ---- 基础款三：扎起来 ----------------------------------------------------------------------------------
def tied(sh, st):
    """头皮上梳紧，扎成一条高马尾（st.tie 一个点）或者两条低辫（braid=True，左右各一条）。"""
    c = Comb(sh, st)
    fringe(c, st.fringe)
    for k in (-1, 1):
        c.temple(k, st.lock_w, st.temple)
        c.lock("burn_" + "rl"[k > 0], [sh.at(k * 50, 15.6, -1.4), sh.at(k * 56, 13.4, -.8), XYZ(k * 8.0, 3.0, 11.4), XYZ(k * 7.7, 2.3, 9.6), XYZ(k * 7.3, 1.9, 7.8), XYZ(k * 6.9, 1.8, 5.8)], 3.6,      # 耳朵前面贴着皮肤的一片
               two(k, ((1, .60, .80, -.2, 0), (1.8, 1, 1))), prof=(1, 1, .95), taper=.5, tail=1.15, thick=.15, ridge=.15, fan=0, rows=(4, 5), cols=2, layer="side", hug=(.25, .55), chain="")
    P = np.array(st.tie, float)
    if not st.braid:
        core = Core(st.axis, st.girth)
        t0 = core.T[0]
        aim = lambda s: P + unit((s - P) - t0 * ((s - P) @ t0)) * .9 - t0 * .5
        for i, (az, z, w, off) in enumerate(((32, 17.6, 4.2, .1), (47, 14.8, 4.4, -.1), (60, 12.4, 4.4, .1), (74, 10.8, 4.2, -.1), (92, 10.2, 4.2, .1), (108, 9.0, 4.2, -.08), (122, 7.4, 4.2, .08), (138, 6.2, 4.0, -.06), (155, 5.4, 4.0, .06), (172, 5.2, 3.8, -.04))):
            for k, n in ((-1, "r"), (1, "l")):
                s = sh.at(k * az, z, -1.0)
                c.pull(f"pull{i}_{n}", s, aim(s), w, off + (.08 if k > 0 else 0), n=8 if i < 6 else 7)
        for i, a in enumerate((66, 100, 138, 180, -138, -100, -66)):
            s = c.T(a, 3.8)
            c.pull(f"crown{i}", s, aim(s + [0, 0, 5]), 4.6, (.12, -.05, .16, .02)[min(i, 6 - i)], .15, root=a)
        c.tail("tail", core, st.tail, "hair_tail", st.wave)
    else:
        for k, n in ((-1, "r"), (1, "l")):
            tie = P * [k, 1, 1]
            starts = [50, 78, 108, 140, *[sh.top(k * .7, d, -.5) for d in (-2.0, -4.0, -6.0, -8.0)], *[sh.back(k * .7, z, -.5) for z in (17.8, 15.4, 12.8, 10.0, 7.2, 4.6)],
                      sh.back(k * 1.0, 2.4, -.6), sh.at(k * 44, 16.6, -1), sh.at(k * 62, 12.2, -1), sh.at(k * 80, 10.6, -1)]
            part = dict(soft=.10, prof=(.95, 1.05, 1.05, .84, .52, .26))
            for i, s in enumerate(starts):                                     # 前四束从发旋出来，后面的从中缝和发际出来
                az, s = (k * s, c.T(k * s, 3.8)) if i < 4 else (None, s)
                e = tie + unit((s - tie) * [1, 1, .35]) * .75
                c.pull(f"pull{i}_{n}", s, e, (4.8, 4.8, 4.6, 4.4, 4.0, 4.0, 4.0, 4.0, 3.8, 3.8, 3.6, 3.4, 3.2, 3.2, 3.0, 4.2, 4.2, 3.8)[i], .10 * (-1) ** i, .15, n=8 if i < 11 or i > 14 else 6, c=(0, -1.5, 9), root=az,
                       rows=(8, 2) if i < 11 or i > 14 else (6, 2), **(part if 4 <= i < 15 else {}))
            core = Core([q * np.array([k, 1, 1]) for q in np.array(st.axis, float)], st.girth)
            c.out += plait(core, "braid_" + n, "hair_braid_" + n)
            c.tail("tuft_" + n, core, st.tail, "hair_braid_" + n, 0, rows=(3, 4), cols=2, fan=2)
    for i, (w, pts) in enumerate(st.stray):                                    # 没扎进去的碎发
        for k in (-1, 1):
            c.lock("wisp_%d%s" % (i, "rl"[k > 0]), [XYZ(k * a, b, z) for a, b, z in pts], w, taper=.45, fan=0, prof=(.5, 1, 1), thick=.04, ridge=.45, rows=(4, 5), cols=2, layer="wisp", chain="")
    return c.out


@dataclass
class Cord(Strand):
    """辫子里的一股：不是发片，是跟着编织路线走的扁管子。"""
    phase: float = 0.0


def plait(core, name, chain, laps=4.6, end=.80):
    u = np.linspace(0, end, 90)
    out = []
    for i in range(3):
        a = u * laps / end * 2 * math.pi + i * 2 * math.pi / 3
        w = np.interp(u * 159, np.arange(160), core.r)
        at = lambda A: np.stack([np.interp(u * 159, np.arange(160), A[:, j]) for j in range(3)], -1)
        out.append(Cord(f"{name}{i}", list(at(core.C) + at(core.X) * (w * .62 * np.sin(a))[:, None] + at(core.Y) * (w * .40 * np.sin(2 * a))[:, None]), 4.2, chain=chain, core=core, layer="side", phase=i))
    return out


def cord(L, rows=46, m=7):
    """一股辫子 -> 封闭的扁管子，字段和 hair.solid 的一样。"""
    fr = HR.Frame(L.core, L.path[::3] + [L.path[-1]])
    u = np.linspace(0, 1, rows)
    C, T, _, _, _ = fr.at(u)
    i = np.clip(L.core.t.query(C)[1], 0, 159)
    r = L.core.r[i] * np.interp(u, [0, .06, .94, 1], [.55, 1, 1, .55])
    X = unit(L.core.X[i] - T * (L.core.X[i] * T).sum(1, keepdims=True))
    Y = np.cross(T, X)
    a = np.linspace(0, 2 * math.pi, m) + math.pi / 2                           # 接缝朝里
    P = C[:, None] + X[:, None] * (np.cos(a)[None, :, None] * r[:, None, None] * .60) + Y[:, None] * (np.sin(a)[None, :, None] * r[:, None, None] * .52)
    V = np.concatenate([P.reshape(-1, 3), C[:1], C[-1:]])
    g = lambda p, q: p * m + q
    F = [[g(p, q), g(p, q + 1), g(p + 1, q + 1), g(p + 1, q)] for p in range(rows - 1) for q in range(m - 1)]
    F += [[g(0, q + 1), g(0, q), len(V) - 2] for q in range(m - 1)] + [[g(rows - 1, q), g(rows - 1, q + 1), len(V) - 1] for q in range(m - 1)]
    if HR.volume(V, F) > 0:
        F = mesh.flip(F)
    uv = np.concatenate([np.stack(np.broadcast_arrays(np.linspace(0, 1, m)[None], u[:, None]), -1).reshape(-1, 2), [[.5, 0], [.5, 1]]])
    return dict(v=V, f=F, uv=uv, back=np.zeros(len(V)), u=uv[:, 1], frame=fr, lock=L, thin=np.ones(len(V)), grooves=[])


# ---- 参数 ---------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Style(HR.Style):
    cut: object = bob                    # bob 短发 / long 长直发 / tied 扎起来
    has_clip: bool = False               # 发饰都在 headwear 里
    has_ahoge: bool = False
    size: int = 1024
    ink_w: float = .0008
    chains: int = 6                      # 短发后面分几条链
    seed: int = 3                        # 高低长短的小差别
    fringe: str = "messy"                # 刘海：messy 碎 / droop 软厚 / sharp 偏分利落 / blunt 齐 / swept 两边分 / airy 薄 / round 盖眉
    brow: float = 9.5                    # 齐刘海切在多高
    temple: tuple = ((7.75, 4.2, 10.2), (7.4, 4.2, 8.0), (7.1, 4.2, 5.8), (6.9, 4.2, 3.6), (7.0, 3.8, 1.6))      # 鬓发从太阳穴往下的几个点
    cowlick: str = ""                    # loop 头顶一根弯的 / tuft 后脑勺睡翘一撮
    # 短发
    flip: tuple = (9.2, 6.4, 88, 2.4, 6.4, 74)      # 上层：翘起的高度、发尾长、转多少度；中层同样三个数。度数取负是往里扣
    snap: float = 1.8                    # 发尾翘得多急：1 是一路匀着弯，越大越是先垂着、到末尾才翘
    over: tuple = ()                     # 搭在外面的短束：(发旋方位, 落点方位, 高度, 发尾长, 度数, 朝向, 宽)
    # 长发
    drape: tuple = ()                    # 垂下来的面：(高度, 离身体中线往后多深, 半宽)，衣服厚就把第二个数调小
    low: float = -20.0                   # 发尾高度，厘米，下巴是 0
    blunt: bool = False                  # 发尾齐、两颊公主切
    curl_in: tuple = ()                  # 发尾 (多长, 度数)，负数往里扣
    front: tuple = ()                    # 耳前垂到肩上的那束，太阳穴以下的点
    bins: int = 5                        # 后面一整片分几条链
    joints: int = 6                      # 长链几节
    rows: int = 13
    # 扎起来
    tight: bool = False                  # 头皮上梳紧
    tie: tuple = (0, 0, 0)               # 扎在哪里；两条辫子时是左边那个
    axis: tuple = ()                     # 马尾、辫子的中线
    girth: tuple = ()                    # 沿中线的半径
    tail: tuple = ()                     # 马尾每束：(绕中线几度, 离中线几倍, 从哪到哪, 宽, 发尖)
    wave: float = 0.0                    # 马尾的波浪
    braid: bool = False
    lock_w: float = 4.2                  # 鬓发宽
    stray: tuple = ()
    tie_r: tuple = (1.55, .42, 0.0)      # 发圈：半径、粗、褶子起伏
    tie_color: str = "#26252C"


# ---- 组装 ---------------------------------------------------------------------------------------------
@functools.lru_cache(4)
def compose(st):
    sh, sk = shell_of(st), HR.Skull()
    ms = []
    for L in st.cut(sh, st):
        if isinstance(L, Cord):
            ms.append(cord(L))
            continue
        m = HR.solid(L.core or sh, L, sk)
        if L.up is None and L.core is None:                                     # 不穿进头皮和脸，里层的根埋进底帽
            near = np.where(m["back"] > 0, *((.38, .5) if L.layer == "bang" else (.22, .34)))
            if not L.fan:
                near = near - .75 * (1 - smooth(m["u"] / .16))
            for _ in range(3):
                d, n = sk.sd(m["v"])
                m["v"] = m["v"] + n * np.clip(near - d, 0, None)[:, None]
        ms.append(m)
    ms.append(HR.scalp(sh, sk, st.hairline))
    # 装箱：长度方向压到四成五。发丝是顺着长的，横向的精度更值钱
    ps = [dict(m, frame=m["frame"] and SimpleNamespace(s=[m["frame"].s[-1] * .45])) for m in ms]
    HR.pack(ps, st.size, 4)
    for m, p in zip(ms, ps):
        m["rect"], m["tex"] = p["rect"], p["tex"]
    HR.occlude(ms)
    return sh, sk, ms


def chains(ms, st):
    """{链名: (根到梢的点, {束号: 各顶点走到第几节}, 手感)}"""
    loose = lambda m: m["frame"] is not None and m["lock"].layer != "wisp" and m["lock"].chain is None
    out = {k: (P, q, None) for k, (P, q) in HR.chains([m if loose(m) else dict(m, frame=None) for m in ms], st.chains).items()}
    g = {}
    for i, m in enumerate(ms):
        L, fr = m["lock"], m["frame"]
        if fr is None or not L.chain:
            continue
        low = 0 if L.core is not None else np.nonzero(fr.C[:, 2] < (3.0 if L.chain[:4] == "hair" else 9.0))[0][0]      # 长发从脖子往下才动，头皮上那段不离开头
        g.setdefault(L.chain, []).append((i, fr, fr.s[low], L.width))
    for name, q in g.items():
        w = np.array([a[3] for a in q])
        w = w / w.sum()
        if "braid" in name or "tail" in name:                                   # 马尾和辫子的骨头走中线
            c = ms[q[0][0]]["lock"].core
            n = st.joints
            P = c.C[np.round(np.linspace(0, 159, n + 1)).astype(int)]
            at = {i: c.t.query(ms[i]["v"])[1] / 159 * n for i, *_ in q}
        else:
            n = 3 if name[:4] == "side" else st.joints
            l = max(fr.s[-1] - s0 for _, fr, s0, _ in q) / n
            P = np.array([sum(k * fr.at(min(s0 + l * j, fr.s[-1]) / fr.s[-1])[0] for k, (_, fr, s0, _) in zip(w, q)) for j in range(n + 1)])
            at = {i: (ms[i]["u"] * fr.s[-1] - s0) / l for i, fr, s0, _ in q}
        feel = dict(kind="hair", stiff=.66, drag=.46, gravity=.24, radius=.016, limit=24) if name[:4] == "hair" else dict(kind="hair", stiff=.66, drag=.44, gravity=.22, radius=.010, limit=22)
        out[name] = (P, at, feel)
    return out


def springs(ch, ids, ms):
    o = np.concatenate([[0], np.cumsum([len(ms[i]["v"]) for i in ids])])
    out = []
    for name, (P, q, feel) in sorted(ch.items()):
        n = len(P) - 1
        w = np.zeros((n + 1, o[-1]))
        for k, i in enumerate(ids):
            if i in q:
                w[:n, o[k]:o[k + 1]] = [np.clip(q[i] - j + .5, 0, 1) for j in range(n)]
        if w.any():
            s = dict(name=name, parent="Head", points=[tuple(map(float, p)) for p in H.world(P, CHIN)], w={j: w[j] - w[j + 1] for j in range(n)})
            out.append(dict(s, feel=feel) if feel else s)
    return out


def shading(sh, m):
    L = m["lock"]
    if L.layer != "scalp" and L.core is not None:
        return HR.shading(L.core, dict(m, lock=replace(L, up=None)), .30)
    return HR.shading(sh, m, .74 if L.name[:4] in ("pull", "crow") else .42)      # 梳紧的束并成一整块受光，缝靠贴图和线


def ties(st):
    """发圈：绕着马尾根部一圈，tie_r 第三个数大于 0 时是有褶的布发圈。"""
    k = [(np.array(st.axis, float), 0)] if not st.braid else []
    if st.braid:
        a = np.array(st.axis, float)
        k = [(a, 0), (a, .80), (a * [-1, 1, 1], 0), (a * [-1, 1, 1], .80)]
    R, r, puff = st.tie_r
    V, F, UV = [], [], []
    n, m = 21, 7
    for a, u in k:
        c = Core(a, st.girth)
        i = int(u * 159)
        o, t, x, y = c.C[i], c.T[i], c.X[i], c.Y[i]
        rr = R if not st.braid else R * (1 if u == 0 else .74)
        th, ph = np.linspace(0, 2 * math.pi, n), np.linspace(0, 2 * math.pi, m)
        w = 1 + puff * np.cos(th * 7)
        w2 = 1 + puff * .8 * np.sin(th * 7 + 1)
        q = o + (x * np.cos(th)[:, None] + y * np.sin(th)[:, None])[:, None] * (rr + r * w[:, None] * np.cos(ph)[None])[..., None] + t * (r * 1.25 * w2[:, None] * np.sin(ph)[None])[..., None]
        q[-1], q[:, -1] = q[0], q[:, 0]
        f = [[p * m + s, p * m + s + 1, (p + 1) * m + s + 1, (p + 1) * m + s] for p in range(n - 1) for s in range(m - 1)]
        q = q.reshape(-1, 3)
        V.append(q), F.append(mesh.flip(f) if HR.volume(q, f) > 0 else f)
        UV.append(np.stack(np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m), indexing="ij"), -1).reshape(-1, 2))
    v, f = mesh.join(list(zip(V, F)))
    return Part("hair_tie", H.world(v, CHIN), f, "cuts_girl_tie", np.concatenate(UV), .0007, "#17161D", bones={"Head": np.ones(len(v))})


def build(b=None, st=None):
    st = st or Style()
    sh, _, ms = compose(st)
    ch, out = chains(ms, st), []
    cored = lambda m: m["lock"].layer != "scalp" and m["lock"].core is not None
    for name, pick, ink, color in (
            ("hair_cap", lambda m: m["lock"].layer == "scalp", 0, st.ink),
            ("hair", lambda m: m["lock"].layer in ("bang", "side", "top", "mid", "nape") and not cored(m), st.ink_w, st.ink),
            ("hair_tail", cored, st.ink_w, st.ink),
            ("hair_ahoge", lambda m: m["lock"].layer == "ahoge", st.ink_w, st.ink),
            ("hair_wisp", lambda m: m["lock"].layer == "wisp", st.ink_w * .35, st.dark)):
        ids = [i for i, m in enumerate(ms) if pick(m)]
        if not ids:
            continue
        g = [ms[i] for i in ids]
        v, f = mesh.join([(m["v"], m["f"]) for m in g])
        out.append(HR.Strands(name, H.world(v, CHIN), f, "cuts_girl", np.concatenate([m["tex"] for m in g]), ink, color, bones={"Head": np.ones(len(v))},
                              springs=springs(ch, ids, ms), normals=np.concatenate([shading(sh, m) for m in g]), thin=np.concatenate([m["thin"] for m in g])))
    if st.axis:
        t = ties(st)
        if st.braid:                                                           # 辫梢的发圈跟着辫子走
            tl = next(p for p in out if p.name == "hair_tail")
            near = cKDTree(tl.v).query(t.v)[1]
            t.springs = [dict(s, w={j: np.asarray(w)[near] for j, w in s["w"].items()}) for s in tl.springs]
        out.append(t)
    return out


# ---- 贴图 ---------------------------------------------------------------------------------------------
def paint(st, path):
    from PIL import Image
    _, _, ms = compose(st)
    S = st.size
    img = np.tile(HR.rgb(st.dark), (S, S, 1))
    for i, m in enumerate(ms):
        x, y, w, h = m["rect"]
        img[y - 4:y + h + 4, x - 4:x + w + 4] = np.pad(HR.paint_lock(st, m, w, h, 40 + i), ((4, 4), (4, 4), (0, 0)), mode="edge")
    Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype("uint8"), "RGB").save(path)
    return path


def paint_tie(st, path, n=128):
    """发圈：细皮筋是一圈圈的纹，布发圈是放射的褶。"""
    from PIL import Image
    c = HR.rgb(st.tie_color)
    y, x = np.mgrid[0:n, 0:n] / n
    k = .5 + .5 * np.cos(x * 7 * 2 * np.pi + .9 * np.cos(y * 2 * np.pi)) if st.tie_r[2] else .5 + .5 * np.cos(x * 60 * np.pi + y * 6.28)
    a = c * np.array([.62, .60, .72]) + (c * 1.06 - c * np.array([.62, .60, .72])) * smooth((k - .10) / .22)[..., None]
    a = a + (np.minimum(c * 1.35 + .05, 1) - a) * (smooth((k - .86) / .08) * .5)[..., None]
    Image.fromarray((np.clip(a, 0, 1) * 255).astype("uint8"), "RGB").save(path)
    return path


def mats(texdir, st=None):
    st = st or Style()
    os.makedirs(texdir, exist_ok=True)
    out = {"cuts_girl": Mat("#FFFFFF", st.shade, paint(st, texdir + "/cuts_girl.png"), kind="hair", edge=.44)}
    if st.axis:
        out["cuts_girl_tie"] = Mat("#FFFFFF", "#BDB6D6", paint_tie(st, texdir + "/cuts_girl_tie.png"))
    return out


# ---- 颜色 ---------------------------------------------------------------------------------------------
def dye(dark, mid, tip, gloss, line, ink, warm, shade="#D6D0E4"):
    return dict(dark=dark, mid=mid, tip=tip, gloss=gloss, line=line, ink=ink, warm=warm, shade=shade)


RASPBERRY = dye("#8E2F48", "#B2465F", "#C65E75", "#EE9DAB", "#74243B", "#43101F", "#DB8683", "#D6B9CF")
LAVENDER = dye("#8E8398", "#B1A6BB", "#C5BBCD", "#E8E1ED", "#7D7189", "#443B55", "#D8B9C3", "#D8D0E0")
FLAX = dye("#82634F", "#AC8A6D", "#C3A387", "#E8CDB2", "#6E4E3B", "#3E2A1F", "#DBAA8E", "#CFC0DC")
INK = dye("#201E27", "#36333E", "#46434F", "#7F7A90", "#16141C", "#0F0D15", "#3E3B47", "#D6D2E2")
BLACK = dye("#26252B", "#3C3A42", "#55525D", "#817D8D", "#1C1B21", "#131218", "#77615F", "#DAD8E4")
BROWN = dye("#3B2B28", "#594139", "#725549", "#A98A76", "#2C1F1D", "#1D1413", "#96705F", "#D5CDE0")
CHESTNUT = dye("#50342C", "#744C40", "#8F6556", "#C99E8A", "#42271F", "#2B1612", "#BE7F69", "#D0C2DC")
LINEN = dye("#8A705E", "#B49A82", "#CCB59C", "#EFDFCA", "#735B46", "#40301F", "#DDB195", "#CFC4DE")

_BACK = ((5, -14.2, 11.85), (3, -14.0, 11.8), (0, -13.9, 11.7), (-4, -14.0, 11.6), (-8, -14.4, 11.2), (-14, -14.8, 11.0), (-22, -14.9, 11.0), (-32, -14.9, 11.0), (-46, -15.1, 10.8), (-60, -15.4, 10.6))      # 校服加开衫，离布两厘米
_CAPE = ((5, -14.3, 11.9), (3, -14.3, 11.9), (0, -14.3, 12.0), (-4, -14.6, 12.2), (-8, -15.0, 12.4), (-14, -15.8, 12.6), (-22, -17.0, 12.6), (-32, -18.4, 12.2), (-46, -19.9, 11.4), (-60, -20.6, 10.6))      # 披到手肘的斗篷外面

WEAR = {
    "band_vocal": Style(cowlick="loop", volume=1.05, snap=1.2, temple=((7.9, 4.4, 10.2), (7.6, 4.5, 8.0), (7.3, 4.6, 5.6), (7.1, 4.6, 3.2), (7.3, 4.3, 1.0), (8.0, 3.7, -.8)), **RASPBERRY, flip=(9.8, 7.8, 88, 4.8, 7.6, 84),
                        over=((54, 80, 11.4, 7.8, 92, 86, 5.4), (-54, -80, 10.8, 8.0, 94, -86, 5.4), (80, 106, 10.2, 7.0, 104, 98, 4.4), (-84, -110, 10.8, 6.8, 106, -100, 4.4), (128, 140, 10.4, 6.2, 74, 132, 3.2), (-134, -146, 11.2, 5.8, 72, -138, 3.0))),
    "astro": Style(cowlick="tuft", fringe="droop", snap=1.3, volume=1.05, seed=8, **LAVENDER, flip=(8.6, 6.4, 56, 3.4, 6.0, 40),
                   temple=((7.9, 4.3, 10.2), (7.6, 4.4, 7.8), (7.4, 4.5, 5.2), (7.0, 4.6, 2.4), (6.5, 4.5, .0), (6.0, 4.6, -1.6)),
                   over=((52, 82, 12.0, 6.0, 84, 87, 4.4), (-52, -80, 11.4, 6.2, 82, -86, 4.4), (78, 104, 10.8, 6.2, 96, 97, 3.6), (-80, -106, 10.2, 6.4, 94, -99, 3.6), (122, 134, 10.0, 6.2, 50, 126, 3.4), (-128, -142, 11.0, 5.8, 50, -134, 3.2))),
    "occult_head": Style(cut=long, fringe="blunt", blunt=True, low=-45.0, drape=_CAPE, rows=17, joints=7, seed=1, ring=(16.4, 2.2), **INK,
                         front=((9.1, .6, 11.0), (8.9, 1.4, 7.6), (8.6, 2.6, 4.2), (8.4, 3.6, 1.0), (8.3, 4.3, -2.0), (8.2, 4.8, -4.6))),
    "reporter": Style(cut=tied, fringe="sharp", tight=True, volume=1.11, seed=5, joints=6, wave=1.0, **FLAX, tie=(.6, -10.0, 18.3), tie_r=(1.95, .62, 0),
                      axis=((.6, -10.4, 18.6), (.8, -12.2, 20.2), (1.3, -15.0, 21.2), (2.1, -17.4, 18.0), (2.9, -18.6, 12.4), (3.4, -18.6, 6.0), (3.5, -17.8, -.6), (3.1, -17.2, -7.4), (2.4, -17.2, -13.5)),
                      girth=(1.3, 2.5, 3.4, 3.9, 3.9, 3.4, 2.5, 1.3),
                      tail=((0, 1, 0, .97, 4.8, FORK3), (48, 1.02, 0, .84, 4.4, FORK), (96, 1, 0, 1, 4.8, FORK3), (142, 1.05, 0, .78, 4.2, FORK), (188, 1, 0, .94, 4.8, FORK3), (232, 1.03, 0, .86, 4.4, FORK), (276, 1, 0, .99, 4.8, FORK3),
                            (322, 1.05, 0, .74, 4.2, FORK), (70, .45, .1, .92, 4.2, ONE), (250, .45, .1, .96, 4.2, ONE)),
                      temple=((8.9, 4.2, 10.2), (9.0, 4.1, 7.8), (8.7, 4.2, 5.2), (8.1, 4.5, 2.6), (8.0, 4.3, .4), (8.9, 3.7, -1.4)), lock_w=5.4,
                      stray=((.34, ((8.4, 1.4, 11.6), (8.6, 1.9, 9.0), (8.4, 2.6, 6.2), (7.8, 3.2, 3.4), (7.6, 3.0, 1.2))), (.26, ((6.4, -5.0, 8.4), (6.6, -5.7, 5.6), (6.6, -6.1, 3.0), (6.1, -6.0, .6), (5.4, -5.4, -1.2))), (.30, ((8.6, -1.4, 15.4), (9.7, -1.8, 14.0), (10.7, -2.4, 11.6), (11.0, -3.0, 8.8), (10.4, -3.2, 6.8))))),
    "crowd_girl_a": Style(cut=long, fringe="swept", low=-19.0, drape=_BACK, joints=4, rows=13, seed=2, curl_in=(5.0, -34), bins=5, **BROWN,
                          temple=((7.8, 4.2, 10.2), (7.5, 4.3, 7.6), (7.2, 4.4, 5.0), (6.8, 4.6, 2.6)),
                          front=((9.4, .4, 11.0), (9.4, .9, 7.8), (9.2, 1.8, 4.4), (8.9, 3.2, 1.0), (8.6, 5.4, -2.6), (8.3, 8.4, -6.4), (7.9, 11.4, -10.4), (7.6, 13.0, -14.6))),
    "crowd_girl_b": Style(cut=tied, fringe="airy", tight=True, volume=1.0, seed=4, joints=5, wave=.12, **BLACK, tie=(0, -10.8, 16.6), tie_r=(2.15, .95, .20), tie_color="#5C86C8",
                          axis=((0, -11.4, 16.8), (0, -13.2, 17.8), (0, -15.4, 17.4), (0, -16.8, 14.2), (0, -16.8, 8.6), (0, -16.2, 3.0), (0, -15.0, -3.4), (0, -15.4, -9.0)),
                          girth=(1.4, 2.1, 2.7, 3.0, 3.0, 2.8, 2.4, 1.8),
                          tail=((0, 1, 0, .99, 4.0, FORK), (60, 1, 0, .96, 4.0, FORK), (120, 1, 0, 1, 4.0, FORK), (180, 1, 0, .97, 4.0, FORK), (240, 1, 0, 1, 4.0, FORK), (300, 1, 0, .95, 4.0, FORK), (90, .4, .1, .98, 3.4, ONE)),
                          temple=((7.7, 4.8, 10.2), (7.3, 5.0, 8.0), (6.9, 5.2, 5.8), (6.3, 5.4, 3.8)), lock_w=4.0,
                          stray=((.24, ((6.3, -5.0, 8.4), (6.5, -5.7, 5.6), (6.4, -6.0, 3.2), (5.9, -5.8, 1.0), (5.3, -5.3, -.4))),)),
    "crowd_girl_c": Style(cut=tied, fringe="round", tight=True, volume=1.0, seed=6, joints=6, braid=True, **CHESTNUT, tie=(6.9, -4.2, 1.6), tie_r=(1.4, .34, 0), tie_color="#2E4A86",
                          axis=((7.1, -4.3, 1.8), (8.1, -3.5, -.4), (8.8, -1.4, -2.4), (9.0, 1.8, -4.0), (9.0, 5.6, -6.3), (8.8, 8.8, -10.0), (8.6, 10.7, -14.5), (8.4, 11.8, -19.2), (8.2, 12.3, -24.5)),
                          girth=(1.1, 1.6, 1.8, 1.8, 1.75, 1.65, 1.5, 1.3, 1.0), tail=((0, .7, .79, .98, 1.9, ONE), (120, .7, .79, 1, 1.9, ONE), (240, .7, .79, .97, 1.9, ONE)),
                          temple=((7.7, 4.8, 10.2), (7.4, 4.9, 7.8), (7.0, 5.0, 5.4), (6.5, 5.1, 3.2)), lock_w=3.6),
}
_EAR = ((0, 16.4), (30, 16.0), (46, 14.4), (58, 12.0), (70, 10.3), (84, 10.2), (96, 8.8), (108, 5.8), (126, 3.6), (145, 3.0), (180, 3.0))      # 扎起来露出耳朵：底帽下沿绕着耳朵走
for _k in ("reporter", "crowd_girl_b", "crowd_girl_c"):
    WEAR[_k] = replace(WEAR[_k], hairline=_EAR)
_IN = lambda who, *tones: [replace(WEAR[who], **t) for t in tones]
COLORS = {                                                                     # 第一个就是 WEAR 里的那身
    "crowd_girl_a": _IN("crowd_girl_a", BROWN, BLACK, LINEN),
    "crowd_girl_b": _IN("crowd_girl_b", BLACK, CHESTNUT, LINEN),
    "crowd_girl_c": _IN("crowd_girl_c", CHESTNUT, BROWN, BLACK),
}
