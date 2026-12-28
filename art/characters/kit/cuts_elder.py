"""配角的发型：成年女性二、老人、小孩。单位、坐标、一束头发的写法都和 hair.py 一样，发片、贴图、飘动链也用它的。

    w = closet.outfit(cuts_elder=dict(st=cuts_elder.WEAR["homeware_boss"]), ...)       # 代替 hair=...
    build(b=None, st=Style()) -> [hair_cap, hair, hair_wisp, hair_prop]      没有的不在列表里；hair_prop 是毛笔、木簪、发圈
    mats(texdir, st=Style()) -> {"hair": Mat, "hair_prop": Mat}

七种剪法（Style.cut），其余全是参数：
    perm    短烫：一卷一片，从发顶一圈压一圈，每片贴着外壳拐一个 S 再勾回来，中间鼓、根和梢埋下去
    updo    全部往后拢进一个发髻（mask_seller、cat_granny）
    tucked  全收进帽子，只露鬓边两缕（canteen_aunt）
    braids  两条短麻花辫，头顶压平给头巾（baker）
    slant   一边长一边短，头顶压平给棒球帽（arcade_staff）
    buns    齐刘海短发加两个丸子（lost_child）
    bowl    齐刘海、发尾内扣（crowd_kid_f）

外壳 = 贴头皮的底子 TIGHT + Style.puff 里按高度给的蓬松量。戴帽子的人帽檐以上 puff 是 0，发片最高离头皮 2.3–3.5 厘米（发旋处最厚，
侧面和后面约 1.7），用 crown(st) 量；headwear.wear 会再往帽子里压一次。发髻的表面并进外壳的距离场里，绕在髻上的发片和贴着头的用同一套代码。
"""
import functools
import math
import os
from dataclasses import dataclass, replace

import numpy as np
from scipy.interpolate import PchipInterpolator

import hair
import head as H
import mesh
from hair import CHIN, Lock, smooth, unit
from parts import Mat, Part

# 高度、前深、半宽、后深、最宽处的深度：比头皮大一厘米多一点
TIGHT = np.array([
    [-8.0, 3.2, 4.0, -6.0, -2.4],
    [-6.0, 3.4, 4.0, -6.0, -2.4],
    [-4.0, 3.8, 4.1, -6.1, -2.4],
    [-2.0, 4.6, 4.3, -6.2, -2.3],
    [0.0, 5.7, 4.8, -6.4, -2.2],
    [2.0, 7.0, 5.7, -6.9, -2.0],
    [4.0, 8.1, 6.9, -7.9, -1.8],
    [6.0, 8.8, 7.75, -9.3, -1.6],
    [8.0, 9.1, 8.2, -10.6, -1.5],
    [10.0, 9.3, 8.4, -11.1, -1.4],
    [12.0, 9.4, 8.5, -11.1, -1.3],
    [14.0, 9.15, 8.45, -10.6, -1.2],
    [16.0, 8.45, 8.05, -9.55, -1.1],
    [17.6, 7.45, 7.3, -8.3, -.95],
    [19.0, 6.15, 6.15, -6.95, -.7],
    [20.2, 4.6, 4.65, -5.3, -.3],
    [21.0, 3.2, 3.1, -3.5, .1],
    [21.45, 1.9, 1.6, -1.5, .4],
    [21.6, .6, 0.0, .6, .6],
])


@dataclass(frozen=True)
class Style:
    cut: str = "perm"
    # 颜色：发根、大面、发梢、天使环、发丝线、刘海尖透出的肤色、背光面、墨线
    dark: str = "#5A262C"
    mid: str = "#8C3E44"
    tip: str = "#A65458"
    gloss: str = "#CF8D86"
    line: str = "#451A20"
    warm: str = "#A86A62"
    shade: str = "#C9BCD8"
    ink: str = "#32121A"
    ink_w: float = 0.0008
    ring: tuple = (16.6, 2.2)
    size: int = 1024
    chains: int = 3
    puff: tuple = ((-8, 0, 0, 0), (22, 0, 0, 0))      # 外壳比 TIGHT 蓬出多少：(高度, 前, 侧, 后)，中间插值
    raise_: float = 0.0                                # 头顶整个抬高多少
    hairline: tuple = ((0, 16.2), (30, 15.8), (48, 15.0), (60, 13.6), (71, 11.4), (80, 10.4), (96, 9.2), (106, 6.8), (126, 4.4), (145, 3.4), (180, 3.0))
    # 短烫
    curl: float = 3.6                                  # 一卷多宽
    turn: float = 190.0                                # 发尾勾回来多少度
    low: float = 2.8                                   # 最下面一圈从多高开始（发尾再往下 4 厘米左右）
    fringe: str = "part"                               # part 偏分往两边卷；up 往上卷，额头全露
    ear: int = 0                                       # 1 左耳露出来（夹铅笔），-1 右耳，0 都盖住
    spill: int = 9                                    # 剪影上翘出去的小钩
    seed: int = 3
    # 发髻：(方位, 贴在哪个高度, 离头多远, 半径, 半深)
    buns: tuple = ()
    messy: float = 0.0                                 # 发髻松散的程度，0 光滑
    prop: str = ""                                     # brush 毛笔、stick 木簪、tie 发圈
    drop: float = 0.0                                  # 垂着的发尾整体再长（负）或短（正）多少厘米


# ---- 画发束的手 ---------------------------------------------------------------------------------------
def shell_of(st):
    t = TIGHT.copy()
    q = np.array(st.puff, float)
    a, b, c = (np.interp(t[:, 0], q[:, 0], q[:, k]) for k in (1, 2, 3))
    k = np.clip(np.minimum(t[:, 2], 3) / 3, 0, 1)                                  # 顶上收成一点的几圈不再往外撑
    t[:, 1] += a * k
    t[:, 2] += b * k
    t[:, 3] -= c * k
    t[:, 0] += st.raise_ * smooth((t[:, 0] - 11) / 10)
    return hair.Shell(t)


class Bench:
    def __init__(self, sh):
        self.sh, self.out = sh, []
        self.F, self.K, self.S, self.A, self.T = sh.front, sh.back, sh.side, sh.at, sh.top
        self.zt = sh._q[:, 0].max()

    def L(self, name, path, width, tips=((1, 1, 1),), **k):
        self.out.append(Lock(name, path, width, tips, **k))

    @staticmethod
    def two(k, tips):                                                             # 右边把发尖次序和侧甩反过来
        t = [tuple(q) + (0,) * (5 - len(q)) for q in tips]
        return t if k > 0 else [(q[0], q[1], q[2], -q[3], q[4]) for q in t[::-1]]

    def on(self, p, off=0.0):
        """落到外壳上，再离开 off。"""
        p = np.array(p, float)
        for _ in range(5):
            d, n = self.sh.sd(p)
            p = p - n * (d - off)
        return p

    def skin(self, az, z, off=-.35):
        """发际线上的根：落到头皮里面一点，不是外壳上。"""
        p = self.A(az, z)
        for _ in range(4):
            d, n = self.sk.sd(p)
            p = p - n * (d - off)
        return p

    def glide(self, pts, offs, n=9):
        """过这几个点、贴着外壳走的一条线，离壳远近沿途由 offs 给。"""
        c = mesh.catmull(np.array(pts, float), n)
        o = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(offs)), offs)
        return [self.on(p, q) for p, q in zip(c, o)]

    def fall(self, a0, a1, z1, off=(.05, .15), root=-1.2, m=7):
        """从发旋放射、贴着外壳落到高度 z1，方位由 a0 慢慢偏到 a1。"""
        z = self.zt - .45 - (self.zt - .45 - z1) * np.linspace(0, 1, m) ** 1.25
        u = (z[0] - z) / (z[0] - z1)
        return [self.sh.root(a0, .22, root)] + [self.A(a0 + (a1 - a0) * q ** 1.4, y, off[0] + (off[1] - off[0]) * q + (.2 if i == 0 else 0)) for i, (y, q) in enumerate(zip(z, u))]

    def trail(self, p, way, length, h, n=11, m=66):
        """在外壳表面上画曲线：way 是 [(沿长度, 朝向)]，0 度往下、正的往右（从外面看）；h 是 [(沿长度, 离壳)]。"""
        t = np.linspace(0, 1, m)
        w = np.radians(PchipInterpolator(*np.array(way, float).T)(t)) if len(way) > 2 else np.radians(np.interp(t, *np.array(way, float).T))
        o = PchipInterpolator(*np.array(h, float).T)(t)
        p, P = self.on(p), []
        for i in range(m):
            nn = self.sh.sd(p)[1]
            dn = np.array([0, 0, -1.0]) - nn * -nn[2]
            if np.linalg.norm(dn) < .25:
                dn = np.array([p[0], p[1] - self.sh.pole, 0]) + 1e-6
            dn = unit(dn - nn * (dn @ nn))
            P.append(p + nn * o[i])
            p = self.on(p + (dn * math.cos(w[i]) + np.cross(dn, nn) * math.sin(w[i])) * length / (m - 1))
        return [P[i] for i in np.linspace(0, m - 1, n).round().astype(int)]


def way(az, up=0.0):
    return (math.sin(math.radians(az)), math.cos(math.radians(az)), up)


# ---- 发髻 ---------------------------------------------------------------------------------------------
class Ball:
    """头上的一个髻：扁一点的球，轴朝外。at(离轴多少度, 绕轴多少度) 是表面上的点。"""

    def __init__(self, sh, az, z, lift, r, deep, tilt=0.0):
        p = sh.at(az, z)
        self.a = unit(sh.sd(p)[1] + np.array([0, 0, tilt]))
        self.c, self.r, self.deep = p + self.a * lift, r, deep
        up = np.array([0, 0, 1.0]) - self.a * self.a[2]
        self.u = unit(up) if np.linalg.norm(up) > .1 else np.array([0, -1.0, 0])
        self.v = np.cross(self.a, self.u)

    def at(self, q, f, off=0.0):
        q, f = np.radians(q), np.radians(f)
        s = (self.u * np.cos(f)[..., None] + self.v * np.sin(f)[..., None]) * np.sin(q)[..., None]
        p = s * self.r + self.a * np.cos(q)[..., None] * self.deep
        n = unit(s / self.r + self.a * np.cos(q)[..., None] / self.deep)
        return self.c + p + n * np.asarray(off, float)[..., None], n

    def fill(self, k=.93):
        """里面垫的实心球，发片之间不透光。"""
        q, f = np.linspace(8, 172, 9), np.linspace(0, 360, 15)
        P = np.stack([self.c + (self.at(np.full(15, x), f)[0] - self.c) * k for x in q])
        P[:, -1] = P[:, 0]
        V, F = mesh.loft(P, closed=False)
        n = len(V)
        V = np.concatenate([V, P[0, :-1].mean(0)[None], P[-1, :-1].mean(0)[None]])
        F += [[j + 1, j, n] for j in range(14)] + [[8 * 15 + j, 8 * 15 + j + 1, n + 1] for j in range(14)]
        U, Q = np.meshgrid(np.linspace(0, 1, 15), np.linspace(.3, .8, 9))
        return solid_dict(V, F, np.concatenate([np.stack([U.ravel(), Q.ravel()], -1), [[.5, .3], [.5, .8]]]), "ball")


def solid_dict(V, F, uv, name):
    if hair.volume(V - V.mean(0), F) > 0:
        F = mesh.flip(F)
    return dict(v=V, f=F, uv=uv, back=np.zeros(len(V)), u=uv[:, 1], frame=None, thin=np.ones(len(V)), lock=Lock(name, [], 60, layer="scalp"), grooves=[])


def attach(sh, balls):
    """把发髻露在外面的表面并进外壳的距离场。"""
    P, N = [sh.p], [sh.nrm]
    for b in balls:
        q, f = np.meshgrid(np.linspace(2, 150, 26), np.arange(0, 360, 7.5))
        p, n = b.at(q.ravel(), f.ravel())
        d, _ = sh.sd(p)
        P.append(p[d > .15]), N.append(n[d > .15])
    sh.p, sh.nrm = np.concatenate(P), np.concatenate(N)
    sh.t = hair.cKDTree(sh.p)


def wind(b, ball, name, n=5, hand=1, sweep=235, wide=.92, messy=0.0, seed=0, ring=True):
    """把头发绕成髻：n 束从根部起，绕着轴一圈圈收到中间，后一束压着前一束；根部再箍一圈。"""
    g = np.random.default_rng(seed)
    t = np.linspace(0, 1, 10)
    for i in range(n):
        j = g.normal(size=4) * messy
        q = 112 - (108 - 16 * (i % 2)) * t ** .85 + 14 * j[0] * np.sin(math.pi * t)
        f = 360 / n * i + hand * sweep * (1 + .18 * j[1]) * t
        off = np.interp(t, (0, .2, .55, 1), (-.5, .10, .25 + .35 * abs(j[2]), -.3))
        b.L(f"{name}_{i}", list(ball.at(q, f, off)[0]), ball.r * wide * (1 + .12 * j[3]), taper=.66, tail=1.5, fan=0, prof=(.75, 1, 1.05), thick=.5, ridge=.22, cols=4, rows=(12, 5), layer="top", shine=(.4, 1.5))
    if ring:
        b.L(name + "_ring", list(ball.at(np.full(10, 104.0), np.linspace(20, 20 + hand * 345, 10), np.linspace(.25, .4, 10))[0]), ball.r * .36, taper=.8, fan=0, prof=(.7, 1, 1), thick=.3, ridge=.4, rows=(13, 3), cols=2, layer="mid")


# ---- 剪法 ---------------------------------------------------------------------------------------------
def perm(b, st):
    g = np.random.default_rng(st.seed)
    s, A = st.curl, b.A

    def edge(z, k):
        """这个高度上，头发从多大的方位开始（再往前是脸）。"""
        e = float(np.interp(z, (4, 8, 11, 13.5, 15.5, 17), (74, 70, 64, 52, 38, 0)))
        return max(e, float(np.interp(z, (4, 11.5, 14), (104, 100, 60)))) if k == st.ear else e
    top = b.zt
    G = dict(tail=1.25, fan=0, prof=(.7, 1.05, 1.05), thick=.85, ridge=.30, layer="mid")

    def wave(name, p, l, w, hand, out=.0, rows=(7, 8), lift=0.0, fork=True, **k):
        """一大片：左右摆一个半来回，尾巴勾一圈；宽的旁边再分一小撮。每摆一次鼓一下。"""
        q = g.uniform(.85, 1.15, 4)
        b.L(name, b.trail(p, [(0, -hand * 26 * q[0]), (.22, hand * 34 * q[1]), (.46, -hand * 40 * q[2]), (.70, hand * 50 * q[3]), (1, hand * st.turn)], l,
                          [(0, -.95), (.14, .1 + lift), (.32, .75 + lift), (.50, .35 + lift), (.72, .85 + lift + out * .5), (1, .25 + lift + out)], 13), w,
            b.two(hand, ((1.0, .50, .76, -.95, .4), (2.0, 1, 1))) if fork else ((1, 1, 1),), taper=.40, cols=2, rows=rows, shine=(g.uniform(.24, .34), 1.5), **{**G, **k})
    # 从下往上几层，上一层的发尾搭在下一层的根上；起点高低错开，左右摆的方向一阵一阵地换
    zs = np.arange(st.low + s * 1.35, top - s * 1.1, s * 1.32)
    for r, z in enumerate(zs):
        f, w, bk, _ = b.sh.row(z)
        n = max(int(round(2 * math.pi * math.sqrt((w * w + ((f - bk) / 2) ** 2) / 2) / (s * 1.17))), 7)
        hand = 1
        for i in range(n):
            az = (i + .5 * (r % 2)) * 360 / n - 180 + g.uniform(-6, 6)
            k = 1 if az > 0 else -1
            zz = z + g.uniform(-.16, .16) * s
            hand = -hand if g.uniform() < .62 else hand
            e = edge(zz, k)
            if abs(az) < e:
                continue
            h = k if abs(az) < e + 16 else hand                                      # 挨着脸的往后翻，不扎进脸里
            face = abs(az) < e + 16
            wave(f"curl_{r}_{i}", A(az, zz), s * g.uniform(2.75, 3.3) * (.86 if r == 0 else 1), s * g.uniform(1.25, 1.55) * (.76 if face else 1), h, rows=(7, 9) if face else (7, 7), out=1.5 if r == 0 else .3, fork=(i + r) % 3 == 0)
    # 发顶：从发旋放射出来的长片，盖到半腰
    n = 9
    for i in range(n):
        az = (i + .4) * 360 / n + g.uniform(-5, 5)
        a = (az + 180) % 360 - 180
        near = abs(a) < 46
        if near and st.fringe != "up":
            continue
        hand, z1 = 1 if i % 2 else -1, top - s * g.uniform(1.7, 2.2) * (.55 if near else 1)
        p = b.fall(a, a + hand * 4, z1, (.0, .9), m=6)
        o = (.35, 1.15, .55, 1.0) if i % 2 else (.0, .7, .15, .7)
        p = [p[0]] + [b.on(b.A(a + hand * w * 9, q[2]), h) for q, w, h in zip(p[1:], (0, .7, .2, -1.6, -.6, 1.4), (*o, .5, .9))]
        c = b.trail(p[-1], [(0, hand * 34), (.3, -hand * 36), (.6, hand * 40), (1, hand * st.turn)], s * (1.7 if near else 2.4), [(0, .9), (.3, .4), (.6, 1.0), (1, .3)], 9)
        b.L(f"crown_{i}", p + c[1:], s * 1.85, b.two(hand, ((1.0, .60, .80, -.9, .35), (1.7, 1, 1), (.9, .66, .86, .9, .35))), taper=.5, rows=(11, 8), shine=(.40, 1.8), **{**G, "fan": 8, "layer": "top", "prof": (1, 1.05, 1.0), "thick": .9})
    fringe(b, st, g)
    # 零碎的小卷：补在大片之间和下沿，剪影上翘出去的就靠它们
    for i in range(st.spill):
        u = (i + g.uniform(.2, .8)) / st.spill
        az = (56 + 248 * u + 180) % 360 - 180
        z = st.low + (0, 6.5, 12.0)[i % 3] + g.uniform(-1, 1.6)
        if i % 4 != 2:                                                              # 多数放在正侧面，正面看过去轮廓才不是一条直边
            az, z = (1 if i % 2 else -1) * g.uniform(86, 116), st.low + 1.0 + 11.5 * g.uniform(.15, 1) * ((i // 2) % 3) / 2
        if abs(az) < edge(z, 1 if az > 0 else -1) + 8:
            z = g.uniform(14, top - 4)
        hand = 1 if g.uniform() > .5 else -1
        if i < 3 and st.fringe != "up":                                              # 头顶翘着的两三圈
            p = b.sh.root((30, -80, 140)[i], 2.4, 0)
            b.L(f"spill_{i}", b.trail(p, [(0, hand * 30), (.4, 0), (1, -hand * 190)], 8.5, [(0, -.6), (.3, 1.3), (.65, 2.0), (1, .8)]), 1.2, taper=.35, tail=1.2, fan=0, prof=(.22, 1, 1), thick=.12, ridge=.5, rows=(6, 8), cols=2, layer="mid")
            continue
        b.L(f"spill_{i}", b.trail(A(az, z), [(0, -hand * 20), (.4, hand * 50), (1, hand * 300)], g.uniform(5.0, 7.0), [(0, -.4), (.35, 1.2), (.75, 2.3), (1, 2.0)]),
            g.uniform(.9, 1.7), taper=.3, tail=1.2, fan=0, prof=(.8, 1, 1), thick=.12, ridge=.5, rows=(4, 8), cols=2, layer="mid")


def fringe(b, st, g):
    s, T, F = st.curl, b.T, b.F
    k_ = dict(taper=.42, tail=1.2, fan=0, thick=.65, ridge=.34, rows=(8, 9), layer="bang", shine=(.34, 1.4))
    if st.fringe == "up":
        # 往上往后卷：从发际线根部拱起来，卷筒横着排，额头全露
        for i, (x, w) in enumerate(((-7.0, 3.2), (-4.4, 3.4), (-1.6, 3.6), (1.4, 3.5), (4.2, 3.4), (6.9, 3.2))):
            hand = -1 if x < .5 else 1
            z = 15.6 - .045 * x * x
            b.L(f"bang_{i}", b.trail(F(x, z + 4.2), [(0, hand * 8), (.3, hand * 20), (.6, hand * 110), (1, hand * 300)], s * 2.7, [(0, -.9), (.25, .7), (.6, 1.25), (1, .5)]), w, prof=(.8, 1.05, 1), **k_)
        for i, x in enumerate((-5.6, -.2, 5.4)):
            hand = -1 if x < 0 else 1
            b.L(f"bang_t{i}", b.trail(F(x, 19.2 - .05 * abs(x)), [(0, -hand * 30), (.4, hand * 10), (1, hand * 230)], s * 2.3, [(0, -1), (.3, .9), (.6, 1.3), (1, .5)]), 3.3, prof=(.7, 1.05, 1), **k_)
        return
    # 偏分：发缝在人物左眼上方。左右各几束从发缝拱起来扫下去，尾巴往外勾
    p = 1.3
    for i, (x, d, a, l, w, h) in enumerate((                                         # 上面的几片：起点、朝向、长、宽、鼓多高
            (p - .3, 2.4, (-76, -44, 2, -140), 17.0, 5.0, .9), (p - .1, 4.6, (-66, -40, 14, -135), 15.8, 4.6, 1.15), (p + .3, 2.6, (76, 46, -2, 140), 15.6, 4.8, .9), (p + .3, 4.8, (66, 42, -14, 135), 14.4, 4.4, 1.15))):
        b.L(f"bang_{i}", b.trail(T(x, d), [(0, a[0]), (.35, a[1]), (.66, a[2]), (1, a[3])], l, [(0, -.9), (.18, h * .7), (.5, h), (.8, .8), (1, .5)], 13), w,
            b.two(-1 if i < 2 else 1, ((2.0, 1, 1), (1.0, .62, .82, .6, .2))) if i % 2 else ((1, 1, 1),), prof=(.45, 1, 1.05), **k_)
    up = lambda z: z + st.raise_ * float(smooth((z - 13) / 9))
    # 贴着额头的一层：从发缝往两边斜着拱下去，摆一个弯，尾巴翘起来；额头露出一块尖顶的三角
    for i, (w, q) in enumerate((
            (4.0, ((0, 20.0, -.5), (-.9, 18.4, .5), (-2.6, 16.6, .9), (-4.4, 14.6, .9), (-5.6, 12.4, .7), (-6.3, 10.6, .6), (-7.4, 9.6, .8), (-8.4, 10.0, 1.2))),
            (2.9, ((.2, 19.4, -.5), (-.2, 17.8, .5), (-1.3, 15.9, .8), (-2.0, 13.8, .7), (-2.5, 11.9, .4), (-3.6, 10.5, .3), (-4.8, 10.5, .7), (-5.3, 11.4, 1.0))),
            (3.8, ((.1, 20.0, -.5), (.9, 18.5, .5), (2.3, 17.0, .9), (3.7, 15.2, .9), (4.8, 13.2, .7), (5.6, 11.5, .6), (6.7, 10.7, .8), (7.5, 11.3, 1.2))),
            (1.8, ((.2, 19.0, -.4), (.8, 17.4, .5), (1.6, 16.0, .7), (2.1, 14.4, .5), (2.9, 13.1, .4), (3.8, 13.1, .6), (4.0, 13.9, .8))))):
        b.L(f"bang_in{i}", [T(p + q[0][0] * .5, 4.4, -.5), T(p + q[0][0], 6.2, .4 if w > 2 else .1)] + [F(x + p, up(z), o) for x, z, o in q[1:]], w, b.two(-1 if i < 2 else 1, ((2.0, 1, 1), (1.0, .60, .80, .5, .2))) if w > 3 else ((1, 1, 1),), prof=(.5, 1, 1.05), **{**k_, "thick": .5, "rows": (10, 7)})
    # 脸颊两边：贴着脸往下的两串卷，尾巴往外勾，压住大卷和脸之间的空
    X = lambda *q: np.array(q, float)
    for k in (-1, 1):
        two = b.two
        if k == st.ear:                                                             # 耳朵露着：只有鬓角前面短短一缕
            b.L("cheek_ear", [b.A(k * 50, 16.0, -.5), b.A(k * 56, 14.2, .6), X(k * 8.5, 4.8, 12.0), X(k * 8.3, 4.5, 10.2), X(k * 7.8, 4.8, 8.6), X(k * 8.0, 5.0, 7.4), X(k * 8.7, 4.8, 7.2)], 2.3, **{**k_, "layer": "side", "thick": .4, "rows": (8, 7), "prof": (.7, 1, 1)})
            b.L("ear_edge", [X(k * 11.2, -3.8, 12.4), X(k * 11.3, -4.2, 10.4), X(k * 10.2, -4.4, 8.2), X(k * 9.8, -4.4, 5.8), X(k * 10.7, -3.9, 3.8), X(k * 11.8, -3.7, 3.5), X(k * 12.3, -3.7, 4.7)], 3.8, **{**k_, "layer": "mid", "thick": .7, "cols": 2, "rows": (9, 8), "prof": (.5, 1, 1), "up": (k * .55, .85, 0)})
            for i, (a, z, l, w) in enumerate(((110, 13.0, 9.6, 4.2), (114, 8.8, 8.4, 4.2))):
                b.L(f"ear_back{i}", b.trail(b.A(k * a, z), [(0, k * 6), (.3, -k * 22), (.65, k * 40), (1, k * 200)], l, [(0, -.9), (.2, .2), (.5, .7), (1, .6)]), w, **{**k_, "layer": "mid", "thick": .7, "cols": 2, "prof": (.7, 1, 1)})
            continue
        low = 6.0 if st.fringe == "up" else 0.0
        q = [b.A(k * 50, 16.4, -.6), b.A(k * 56, 14.6, .7), X(k * 9.0, 4.9, 12.2), X(k * 8.6, 5.0, 10.2), X(k * 8.8, 4.5, 8.4)]
        if low:
            b.L(f"cheek_{k}", [*q[:4], X(k * 8.2, 4.8, 8.2), X(k * 8.7, 4.6, 6.9), X(k * 9.6, 4.2, 7.2)], 3.0, **{**k_, "layer": "side", "thick": .5, "rows": (9, 7), "prof": (.7, 1, 1)})
            continue
        b.L(f"cheek_{k}", [*q, X(k * 8.3, 4.6, 6.6), X(k * 8.3, 4.3, 4.9), X(k * 9.2, 3.8, 4.0), X(k * 10.2, 3.5, 4.6)], 3.2, two(k, ((1.0, .62, .80, -.6, .2), (1.8, 1, 1))), **{**k_, "layer": "side", "thick": .55, "rows": (12, 8), "prof": (.7, 1, 1, .95)})
        b.L(f"cheek_b{k}", [b.A(k * 68, 12.0, -.8), b.A(k * 70, 10.0, -.1), X(k * 9.8, 2.4, 7.4), X(k * 9.2, 2.7, 5.2), X(k * 8.5, 2.8, 3.2), X(k * 8.7, 2.7, 1.4), X(k * 9.7, 2.4, .6), X(k * 10.6, 2.0, 1.4)], 3.4, **{**k_, "layer": "side", "thick": .5, "rows": (9, 8), "prof": (.8, 1, 1)})


def updo(b, st):
    """全部往后往上拢进发髻。先铺从后颈往上走的，再铺两侧的，最后是前面从发缝往两边落、绕过耳朵上沿去后面的。"""
    two, X = b.two, lambda *p: np.array(p, float)
    ball = b.balls[0]
    hub = ball.c - ball.a * ball.deep * .55                                          # 都收到髻的根部里
    old = st.prop == "stick"                                                         # 猫奶奶：不留刘海，鬓边几缕软的

    def to(f, q=118):
        return ball.at(np.array(q), np.array(f), np.array(-.6))[0]
    g = dict(fan=0, tail=2.2, taper=.8, rows=(11, 2), layer="top", thick=.42, ridge=.12)
    for i, a in enumerate((180, 160, -160, 139, -139, 119, -119, 104, -104)):                    # 后颈
        z = 3.0 if abs(a) > 150 else 3.4 if abs(a) > 130 else 4.6 if abs(a) > 110 else 6.6
        e = -1 if a > 0 else 1
        end = to(180 + (180 - abs(a)) * 1.25 * -e * (-1))
        m = b.on(b.A(a, 10.0))
        b.L(f"nape_{i}", [*[b.skin(a, z)], *b.glide([b.A(a, z + 2.0), m, b.on((m + hub) / 2 + [0, 0, 1.0]), b.on(end)], (-.6, .3, .45, .1), 8), hub], 5.0, prof=(.5, 1.08, 1.0, .72), **g)
    for k, n in ((-1, "r"), (1, "l")):
        # 两侧：从鬓角、耳后往后走
        for i, (p0, p1, p2, f, w) in enumerate((
                ((k * 92, 8.4), (k * 110, 10.4), (k * 138, 13.0), 112, 5.0), ((k * 74, 10.8), (k * 96, 12.0), (k * 128, 14.4), 92, 5.0), ((k * 60, 14.0), (k * 86, 15.8), (k * 120, 17.0), 70, 4.6))):
            b.L(f"side_{n}{i}", [b.skin(*p0), *b.glide([(b.A(*p0) + b.A(*p1)) / 2, b.A(*p1), b.A(*p2), b.on(to(k * f))], (.1, .35, .5 + .1 * i, .1), 8), hub], w, prof=(.5, 1.05, 1.0, .7), **g)
        b.L(f"crown2_{n}", [*b.glide([b.T(k * 2.8, 2.4), b.T(k * 3.9, -1.0), b.T(k * 3.6, -4.4), b.on(to(k * 30))], (-.5, .62, .66, .5, .0), 8), hub], 5.0, prof=(.6, 1.1, 1, .8), **g)
        b.L(f"crown_{n}", [*b.glide([b.T(k * .9, 2.8), b.T(k * 1.7, -1.4), b.on(to(k * 14))], (-.6, .62, .6, .0), 8), hub], 6.4, prof=(.22, 1.1, 1, .8), **g)
        # 前面：发缝在正中，往两边落下来再往后绕
        p = .25 * k
        f0 = dict(g, fan=0, rows=(14, 2), thick=.5)
        for i, (d, x1, z1, a2, z2, a3, z3, f, w, o) in enumerate((
                (7.4, 4.6, 15.8, 82, 11.6, 126, 13.0, 84, 4.8, .45), (4.8, 5.0, 18.2, 84, 15.2, 126, 16.4, 62, 4.8, .65), (1.6, 4.4, 20.0, 92, 18.4, 134, 18.8, 40, 4.8, .8))):
            b.L(f"front_{n}{i}", [*b.glide([b.T(p, d), b.F(k * x1, z1), b.A(k * a2, z2), b.A(k * a3, z3), b.on(to(k * f))], (-.35, o, o, o - .1, .1), 11), hub], w, prof=(.5, 1.05, 1.0, .7), **f0)
        s = dict(fan=0, tail=1.15, prof=(.5, 1, 1), taper=.4, cols=2)
        s["prof"] = (.2, 1, 1)
        if old:
            # 猫奶奶：太阳穴前散下来的软缕，不挡脸
            b.L("temple_" + n, [b.A(k * 46, 16.4, -.5), b.A(k * 54, 14.8, .5), X(k * 8.7, 4.6, 12.0), X(k * 9.0, 3.6, 8.6), X(k * 8.5, 3.6, 5.4), X(k * 8.0, 4.0, 2.4)], 1.5, two(k, ((1.3, 1, 1), (1, .6, .8, .5, .1))),
                thick=.2, ridge=.4, rows=(8, 8), layer="side", **s)
            b.L("loose_" + n, [b.A(k * 78, 13.0, -.4), b.A(k * 84, 10.6, .7), X(k * 9.4, .6, 8.0), X(k * 9.6, 1.0, 4.6), X(k * 9.2, 1.8, 1.6), X(k * 9.6, 2.2, -.4)], .9, thick=.12, ridge=.45, rows=(7, 8), layer="side", **s)
            b.L("wisp_" + n, [b.A(k * 112, 6.0, -.3), b.A(k * 112, 3.4, .5), b.A(k * 110, 1.2, 1.0), b.A(k * 112, -1.2, 1.2)], .5, thick=.05, ridge=.5, rows=(4, 6), layer="mid", **s)
            continue
        # 葛叶：中分刘海弯到眼角外面，鬓角长长一缕过下巴
        b.L("bang_" + n, [b.T(k * .2, 6.4, -.5), b.F(k * 1.5, 19.0, .75), b.F(k * 3.3, 16.8, 1.1), b.F(k * 4.8, 14.0, .9), b.F(k * 5.9, 11.4, .6), b.F(k * 6.8, 9.0, .35), b.F(k * 7.3, 7.2, .3)], 5.0,
            two(-k, ((1.4, 1, 1), (1.2, .74, .90, .5, .1), (1.1, .60, .80, .5, .1), (.9, .52, .70, .5, .1))), fan=0, thick=.4, ridge=.3, prof=(.5, 1, 1, .85), tail=1.25, rows=(12, 9), layer="bang")
        b.L("bang_in_" + n, [b.F(k * .7, 18.0, -.4), b.F(k * 1.7, 15.6, .4), b.F(k * 2.5, 13.2, .3), b.F(k * 3.0, 11.0, -.1), b.F(k * 3.2, 9.0, -.4)], 1.7, thick=.15, ridge=.36, rows=(6, 7), layer="bang", **s)
        b.L("temple_" + n, [b.A(k * 54, 15.0, -.6), b.A(k * 58, 13.4, .2), X(k * 8.5, 4.6, 11.4), X(k * 8.4, 4.2, 8.0), X(k * 7.9, 4.4, 5.0), X(k * 7.6, 4.6, 2.0), X(k * 7.9, 4.4, -1.4), X(k * 7.6, 4.2, -4.6)], 2.2,
            two(k, ((1.4, 1, 1), (1.0, .55, .78, .6, .1))), fan=0, thick=.22, ridge=.4, prof=(.22, 1, .9), taper=.4, tail=1.15, rows=(9, 9), layer="side")
        b.L("loose_" + n, [b.A(k * 80, 12.0, -.3), b.A(k * 86, 9.8, .9), X(k * 9.6, .2, 7.0), X(k * 9.4, .4, 3.8), X(k * 8.8, 1.0, 1.0)], .6, thick=.08, ridge=.45, rows=(5, 7), layer="side", **s)
        for j, (a, z) in enumerate(((122, 4.6), (146, 3.4))):
            b.L(f"nape_loose_{n}{j}", [b.A(k * a, z + 1.4, -.5), b.A(k * a, z - .4, .5), b.A(k * (a - 3), z - 2.4, 1.0), b.A(k * (a - 9), z - 4.4, 1.5)], .7, thick=.08, ridge=.45, rows=(4, 6), layer="nape", **s)
    wind(b, ball, "bun", 5 if old else 6, hand=1, sweep=200 if old else 230, wide=1.0 if old else .92, messy=st.messy, seed=st.seed)
    if st.messy:                                                                    # 髻上翘出来的几撮
        for i, (f, l, w, c) in enumerate(((20, 5.6, 1.5, 70), (-35, 5.0, 1.2, 80), (75, 4.6, 1.2, -70), (150, 5.8, 1.6, 60), (-140, 6.2, 1.5, -60), (-95, 4.6, 1.1, 70))):
            p, nn = ball.at(np.array([74.0, 92.0, 104.0]), np.array([f - c * .6, f - c * .2, f]), np.array([-.4, .5, .9]))
            t = unit(unit(ball.at(np.array(90.0), np.array(f))[1]) + .5 * unit(p[2] - p[1]))
            e = [p[2] + t * l * .3 + ball.a * .1, p[2] + t * l * .62 - ball.a * .5, p[2] + t * l * .85 - ball.a * 1.5]
            b.L(f"tuft_{i}", [*p, *e], w, two(1 if c > 0 else -1, ((1.4, 1, 1), (1, .5, .75, .5, .2))) if w > 1.3 else ((1, 1, 1),), fan=0, thick=.16, ridge=.42, prof=(.7, 1, .9), taper=.4, tail=1.15, rows=(6, 7), cols=2, layer="mid")


def tucked(b, st):
    """头发都收在帽子里：帽檐下面只看得到往后拢的一层和鬓边两缕。"""
    X = lambda *p: np.array(p, float)
    g = dict(fan=0, tail=2.4, taper=.8, rows=(8, 2), layer="mid", thick=.18, ridge=.08, prof=(.9, 1.1, 1.05, 1))
    for i, a in enumerate((180, 156, -156, 132, -132, 111, -111)):
        z = 3.0 if abs(a) > 150 else 3.6 if abs(a) > 125 else 5.0
        b.L(f"nape_{i}", [b.skin(a, z), *b.glide([b.A(a, z + 2), b.A(a, z + 5), b.A(a * .98, 13), b.A(a * .94, 20.6)], (-.1, .15, .2, .0), 7)], 4.6, **g)
    for k, n in ((-1, "r"), (1, "l")):
        for i, (p0, p1, p2, w) in enumerate((((74, 10.4), (92, 10.8), (124, 12.0), 3.4), ((66, 12.4), (88, 13.6), (120, 15.0), 3.8), ((46, 15.0), (72, 16.6), (116, 17.6), 4.2), ((16, 16.4), (40, 18.8), (110, 20.0), 4.6))):
            b.L(f"side_{n}{i}", b.glide([b.A(k * q[0], q[1]) for q in (p0, p1, p2)], (-.75, .2, .1), 8), w, **g)
        s = dict(fan=0, tail=1.15, layer="side")
        b.L("temple_" + n, [b.A(k * 62, 15.4, -.4), b.A(k * 67, 13.2, .35), X(k * 8.35, 3.2, 10.8), X(k * 8.35, 2.8, 8.2), X(k * 8.2, 2.7, 5.4), X(k * 8.0, 2.9, 2.6), X(k * 8.3, 3.1, .0)], 1.8,
            b.two(k, ((1.4, 1, 1), (1.0, .55, .80, -.4, .1))), thick=.2, ridge=.4, prof=(.22, 1, .95), taper=.4, rows=(8, 9), **s)
        b.L("loose_" + n, [b.A(k * 72, 13.4, -.3), b.A(k * 76, 11.2, .5), X(k * 8.7, 1.8, 8.4), X(k * 9.0, 1.9, 5.6), X(k * 8.8, 2.3, 3.2)], .6, thick=.08, ridge=.45, prof=(.22, 1, 1), taper=.4, rows=(5, 7), cols=2, **s)


def rope(P, up, amp, per, n=40):
    """三股辫：给中心线，返回三股的中心线。amp 是左右摆幅，per 是一个来回多长。"""
    C = mesh.catmull(np.array(P, float), n)
    T = unit(np.gradient(C, axis=0))
    N = unit(np.array(up, float) - T * (T @ np.array(up, float))[:, None])
    B = np.cross(T, N)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
    k = np.interp(s / s[-1], (0, .10, .9, 1), (.55, 1, .92, .5))[:, None]
    out = []
    for j in range(3):
        f = 2 * math.pi * (s / per + j / 3)
        out.append(C + (B * amp * np.sin(f)[:, None] + N * amp * .52 * np.sin(2 * f)[:, None]) * k)
    return out


BRAID = np.array([(6.6, -4.4, 5.0), (7.5, -3.6, 2.8), (8.2, -1.9, .7), (8.4, .5, -1.4), (8.2, 3.0, -3.3), (7.8, 5.0, -5.1), (7.4, 6.3, -7.2), (7.2, 6.8, -9.2)])      # 头 0–5 点是辫身，往后是发梢；绕过领子搭在肩窝前面


def braids(b, st):
    """头巾底下：前面的刘海和鬓发垂着，其余从头顶中缝分到两边，绕过耳朵上沿收进耳后两条短辫。"""
    two, F, A, X = b.two, b.F, b.A, lambda *p: np.array(p, float)
    # 刘海：中间偏一点分开，两束大的弯到眼角外，中间几缕落在眉心
    g = dict(layer="bang", fan=0, prof=(.22, 1.05, 1.0, .72), tail=1.3, rows=(11, 9))
    b.L("bang_a", [b.T(-.3, 6.0, -.5), F(-1.2, 17.8, .35), F(-1.9, 15.2, .5), F(-1.8, 12.6, .3), F(-1.0, 10.2, -.05), F(.2, 8.4, -.4)], 3.4, ((1.0, .62, .84, -.7, .1), (1.5, 1, 1), (.8, .72, .88, .35, .1)), **g)
    b.L("bang_b", [b.T(.8, 6.0, -.4), F(1.9, 17.8, .45), F(2.7, 15.2, .6), F(3.1, 12.6, .4), F(3.0, 10.4, .1), F(2.4, 8.9, -.2)], 3.3, ((1.4, 1, 1), (1.0, .64, .86, .6, .1)), **g)
    b.L("bang_c", [b.T(-1.7, 5.8, -.3), F(-3.3, 17.6, .5), F(-4.5, 15.0, .7), F(-5.3, 12.4, .5), F(-5.7, 10.2, .3), F(-5.8, 8.2, .1)], 3.6, ((1.3, 1, 1), (1.0, .70, .88, .5, .1), (.8, .56, .74, .55, .1)), **g)
    b.L("bang_d", [b.T(2.2, 5.8, -.2), F(4.0, 17.5, .55), F(5.2, 15.0, .75), F(6.0, 12.4, .55), F(6.4, 10.2, .3), F(6.4, 8.4, .1)], 3.4, ((.9, .58, .76, -.5, .1), (1.4, 1, 1)), **g)
    for k, n in ((-1, "r"), (1, "l")):
        # 鬓：两缕，一长一短，尖在下巴旁边
        b.L("temple_" + n, [A(k * 40, 17.6, -.6), A(k * 47, 16.0, .5), A(k * 53, 13.4, .7), X(k * 8.4, 4.9, 10.8), X(k * 8.3, 4.5, 8.2), X(k * 7.9, 4.5, 5.6), X(k * 7.3, 5.0, 3.2), X(k * 6.6, 5.4, 1.2)], 3.0,
            two(k, ((1.0, .58, .76, -.4, .1), (1.5, 1, 1), (1.0, .66, .86, .4, .1))), fan=0, prof=(.22, 1, 1, .8), tail=1.2, layer="side", rows=(11, 9))
        b.L("loose_" + n, [A(k * 66, 14.0, -.3), A(k * 71, 11.6, .8), X(k * 9.2, 2.6, 9.0), X(k * 9.3, 2.4, 6.4), X(k * 8.8, 2.9, 3.8)], .9, fan=0, prof=(.22, 1, 1), taper=.4, tail=1.15, thick=.1, ridge=.42, rows=(6, 8), cols=2, layer="side")
        root = BRAID[0] * [k, 1, 1]
        h = dict(fan=0, tail=2.2, taper=.82, rows=(11, 2), layer="top", thick=.36, ridge=.12, prof=(.7, 1.05, 1, .62))
        for i, (a, z, a1, z1, a2, z2, w) in enumerate(((172, 20.0, 164, 12.0, 146, 7.0, 4.6), (150, 20.4, 142, 13.0, 130, 8.0, 4.6), (122, 20.4, 120, 14.0, 117, 9.0, 4.6), (90, 20.0, 97, 14.6, 107, 10.0, 4.4), (62, 19.6, 80, 13.8, 100, 10.0, 4.6), (40, 20.0, 66, 14.6, 97, 10.6, 4.4), (178, 13.0, 168, 8.0, 146, 5.4, 4.6))):
            b.L(f"sweep_{n}{i}", [*b.glide([A(k * a, z + 1.4), A(k * a1, z1), A(k * a2, z2), root + [k * .3, -.2, 1.4]], (-.6, .15 + .05 * (i % 5), .3, .1), 9), root - [0, 0, .4]], w, **h)
        b.L("nape_" + n, [b.skin(k * 178, 3.4), *b.glide([A(k * 170, 5.0), A(k * 158, 5.6), A(k * 140, 5.6)], (-.3, .1, .2), 6), root - [0, .2, .2]], 4.2, fan=0, tail=2.2, taper=.8, rows=(6, 2), layer="nape", thick=.3, ridge=.12, prof=(.9, 1, .7))
        C = BRAID[:6] * [k, 1, 1]
        for j, P in enumerate(rope(C, (k * .75, .55, .1), .82, 6.4)):
            b.L(f"braid_{n}{j}", list(P), 1.95, fan=0, prof=(.75, 1, 1, .95), taper=.86, tail=2.6, thick=.42, ridge=.42, rows=(25, 2), layer="braid", up=(k * .75, .55, .1))
        E = mesh.catmull(BRAID * [k, 1, 1], 30)[20:]
        for j, (o, w) in enumerate((((0, .25, 0), 2.6), ((k * .75, -.1, .5), 1.9), ((-k * .7, .1, .3), 1.9))):       # 发圈下面散开的发梢
            q = [E[i] + np.array(o) * np.interp(i, (0, 4, 9), (.1, 1, .5)) for i in (0, 2, 4, 6, 8, 9)]
            b.L(f"braid_{n}tail{j}", q, w, ((1, .55, .85, -.3), (1.6, 1, 1), (1, .5, .8, .3)), fan=0, prof=(.45, 1.1, 1), tail=1.3, thick=.35, ridge=.3, rows=(5, 6), layer="braid", up=(k * .75, .55, .1), cols=2)


def bob_back(b, spec, lens, w=5.4, layer="top", off=(.05, .2), flip=16, g=None, name="back"):
    """后面和两侧落下来的一圈。spec 是 [(从发旋哪个方位出来, 落到哪个方位)]，lens 是各自落到的高度。"""
    s3 = ((1.0, .72, .90, -.5, .1), (2.0, 1, 1), (1.0, .66, .84, .5, .1))
    s2 = ((1.0, .68, .88, -.5, .15), (1.8, 1, 1))
    for i, ((a0, a1), z) in enumerate(zip(spec, lens)):
        k = 1 if a1 > 0 else -1
        p = b.fall(a0, a1, z + 3.0, (off[0] + .22 * (i % 2), off[1] + .22 * (i % 2)))
        b.L(f"{name}_{i}", hair.curl(p, 3.2, flip, way(a1)) if flip > 0 else p + [b.A(a1, z, off[1] - .5)], w, s3 if i % 3 == 1 else b.two(k if i % 2 else -k, s2), **{**dict(prof=(1, 1, 1, .95, .8), tail=1.25, rows=(12, 6), layer=layer), **(g or {})})


def under(b, azs, z0, z1, w, lv=-.9, flip=20, layer="nape", l=3.0):
    """外层发尾之间露出来的下一层。"""
    for i, a in enumerate(azs):
        k = 1 if a > 0 else -1
        p = [b.A(a, z0, lv - 1.2), b.A(a, (z0 + z1) / 2, lv - .3), b.A(a, z1 + 1.0, lv), b.A(a, z1, lv + .1)]
        b.L(f"under_{layer}_{i}", hair.curl(p, l, flip, way(a)), w, b.two(k if i % 2 else -k, ((1.0, .60, .84, -.5, .1), (1.6, 1, 1))), fan=0, prof=(1, 1, .95, .85), taper=.4, tail=1.2, layer=layer, rows=(5, 6), thick=.35)


def slant(b, st):
    """人物右边长过下巴、盖住右眼；左边短，往耳后别，露出左耳。发尾削碎。"""
    two, F, A, X, S = b.two, b.F, b.A, lambda *p: np.array(p, float), b.S
    bob_back(b, ((180, 176), (156, 152), (-156, -152), (130, 128), (-132, -130), (108, 111), (-108, -110)), (-1.6, -.8, -2.2, .4, -2.8, 2.2, -3.4), 5.4, flip=22, off=(.0, .25))
    under(b, (170, -166, 146, -144, 124, -122, -104), 9.0, .6, 4.4, lv=-1.1, flip=26)
    under(b, (180, 158, -156), 8.0, -1.0, 4.2, lv=-2.0, flip=24, layer="mid")
    # 右边：长的一片，前高后低往下巴走
    g = dict(tail=1.25, rows=(13, 9), prof=(1, 1, 1, .95, .78))
    b.L("long_a", [*b.fall(-84, -88, 9.0, (.1, .35), m=6), X(-9.6, .2, 5.6), X(-9.7, .8, 2.2), X(-9.3, 1.6, -1.2), X(-8.5, 2.6, -4.4)], 5.6, ((1.0, .64, .82, -.5, .2), (1.0, .72, .92, -.4, .1), (1.8, 1, 1)), layer="side", **g)
    b.L("long_b", [*b.fall(-60, -62, 10.0, (.2, .5), m=6), X(-9.2, 4.4, 6.6), X(-9.0, 4.8, 3.0), X(-8.4, 5.4, -.6), X(-7.6, 6.0, -3.6)], 5.0, ((1.5, 1, 1), (1.0, .74, .92, .5, .1), (.9, .60, .80, .6, .1)), layer="side", **g)
    # 刘海：发缝在左眼上方，一大片往右盖过右眼
    p = dict(layer="bang", fan=0, prof=(.45, 1.05, 1.0, .75), tail=1.25, rows=(12, 9))
    b.L("bang_in", [b.T(2.0, 5.6, -.6), F(.6, 18.6, .3), F(-1.2, 15.8, .4), F(-2.6, 12.8, .3), F(-3.5, 9.8, .15), F(-3.9, 7.0, .1), F(-3.9, 4.2, .2)], 5.2, ((1.0, .60, .76, -.5, .1), (1.7, 1, 1), (1.0, .70, .84, .5, .1)), **p)
    b.L("bang_a", [b.T(2.2, 5.0, -.4), F(.4, 19.6, .7), F(-2.0, 17.4, .95), F(-4.0, 14.4, .9), F(-5.3, 11.2, .7), F(-6.0, 8.0, .6), F(-6.2, 5.0, .7), F(-6.0, 2.6, .9)], 5.0, ((1.0, .66, .84, -.5, .1), (1.7, 1, 1), (1.0, .72, .88, .5, .1)), **p)
    b.L("bang_b", [b.T(1.6, 3.6, -.4), F(-1.4, 20.0, .5), F(-4.2, 18.0, .8), F(-6.4, 15.0, .8), F(-7.7, 11.6, .7), F(-8.2, 8.2, .7), F(-8.2, 4.8, .8), F(-7.8, 1.6, .8)], 4.4, ((1.0, .60, .80, -.4, .1), (1.7, 1, 1)), **p)
    for i, (a, e) in enumerate(((0, 14.5), (34, 15.0), (-40, 15.5))):                 # 帽子后开口（反戴朝前）里露出来的一块
        b.L(f"gap_{i}", b.fall(a, a * 1.1, e, (.0, .2), m=6), 5.6, tail=2, prof=(1, 1, .9), rows=(8, 3), layer="top")
    b.L("bang_c", [b.T(2.4, 6.0, -.7), F(1.9, 18.4, .1), F(1.2, 16.0, .2), F(.4, 13.4, .1), F(-.4, 11.0, -.1), F(-1.0, 9.2, -.3)], 1.8, ((1, 1, 1), (1, .55, .78, .5, .1)), **{**p, "cols": 2, "rows": (8, 8)})
    # 左边：往后拢，几缕短的搭在眼角、耳朵前
    b.L("bang_d", [b.T(2.8, 5.4, -.5), F(3.9, 18.8, .5), F(5.4, 16.4, .7), F(6.6, 13.8, .55), F(7.4, 11.4, .4), F(7.7, 9.2, .3)], 3.4, ((1.0, .56, .74, -.6, .1), (1.4, 1, 1), (1.0, .70, .88, .4, .1)), **p)
    b.L("bang_e", [b.T(2.9, 6.2, -.6), F(3.4, 18.4, .2), F(4.3, 16.0, .3), F(4.9, 13.6, .2), F(5.0, 11.4, 0), F(4.8, 9.8, -.2)], 1.3, **{**p, "cols": 2, "rows": (7, 7), "taper": .4})
    b.L("tuck_a", hair.curl([*b.fall(62, 66, 14.6, (.2, .4), m=5), S(1.6, 12.4, .5), S(-.2, 10.6, .55), S(-2.2, 9.0, .5)], 4.4, 34, (.8, -.6, -.1)), 4.6, ((1.0, .66, .84, -.5, .2), (1.7, 1, 1), (1.0, .74, .90, .4, .2)), layer="top", **g)
    b.L("tuck_b", hair.curl([*b.fall(84, 92, 11.6, (.3, .5), m=6), S(-3.6, 8.6, .5), S(-4.6, 6.0, .4)], 4.4, 40, (1, -.3, 0)), 4.6, ((1.0, .60, .80, -.5, .2), (1.7, 1, 1)), layer="top", **g)
    b.L("temple_l", [A(58, 15.6, -.5), A(64, 13.4, .4), X(8.6, 3.2, 10.8), X(8.5, 3.0, 8.6), X(8.0, 3.3, 6.4), X(7.4, 3.8, 4.6)], 2.0, two(1, ((1.0, .55, .76, -.3, .1), (1.4, 1, 1))), fan=0, prof=(.22, 1, .95), taper=.4, tail=1.2, thick=.2, layer="side", rows=(8, 8), cols=2)
    for i, (a, z, l, t) in enumerate(((-120, 4.0, 5.0, -100), (118, 5.6, 4.4, 100), (-92, 3.0, 5.4, -80), (150, 3.0, 4.4, 130))):
        b.L(f"flick_{i}", hair.curl([A(a, z + 3, -.2), A(a, z + 1.4, .5), A(a, z, .7)], l, 50, way(t)), 1.0, fan=0, prof=(.7, 1, 1), taper=.3, tail=1.1, thick=.1, ridge=.45, rows=(4, 8), cols=2, layer="mid")


def blunt(b, z, n=6, half=6.6, off=.2, w=3.0, jag=.35):
    """齐刘海：从头顶并排落下来，发尾齐着一条线，只留一点点尖。"""
    for i in range(n):
        x = -half + 2 * half * (i + .5) / n
        u = x / half
        o = off + .18 * (i % 2)
        e = z + .5 * u * u + (.3, -.25, .1, .35, -.2, .15)[i % 6]
        path = [b.T(x * .10, 1.6, -.9), b.T(x * .32, 4.4, o + .1), b.F(x * .72, 18.4, o + .1), b.F(x * .92, 15.4, o + .1), b.F(x, 12.6, o - .1), b.F(x * 1.0, e, o - .35)]
        b.L(f"bang_{i}", path, w, ((1, .80, .985, -.1, 0), (1.5, 1, 1), (.8, .86, .97, .1, 0)) if i % 2 else ((1.5, 1, 1), (1, .78, .97, .12, 0)), layer="bang", fan=0, prof=(.3, .95, 1.05, 1.06), tail=2.7, thick=.4, ridge=.16, rows=(11, 3), shine=(.5, 2))


def buns(b, st):
    """齐刘海、两鬓齐到下巴，后面一圈到脖子，头顶两侧各一个丸子。"""
    two, A, X, d = b.two, b.A, lambda *p: np.array(p, float), st.drop
    bob_back(b, ((180, 180), (157, 157), (-157, -157), (134, 134), (-134, -134), (112, 111), (-112, -111)), (-.6 + d, .3 + d, -.1 + d, .2 + d, -.4 + d, 1.0 + d, .5 + d), 5.8, flip=-1)
    under(b, (168, -168, 146, -146, 122, -122, 106, -106), 8.0, .6 + d, 4.4, lv=-.9, flip=16, l=2.6)
    blunt(b, 9.7, 6, 6.4, .25, 2.9)
    for k, n in ((-1, "r"), (1, "l")):
        for i, (a, z, a1, z1, w) in enumerate(((47, 14.2, 72, 15.8, 5.0), (66, 11.6, 88, 13.0, 4.6), (92, 9.6, 104, 11.6, 4.4))):      # 鬓角、耳朵上沿往上拢进丸子，耳朵露着
            q = b.balls[0 if k > 0 else 1]
            b.L(f"pull_{n}{i}", [*b.glide([A(k * a, z), A(k * a1, z1), b.on(q.c - q.a * q.deep * .7 + [k * .6 * (1 - i), 0, -1.0])], (-.75, .3, .4), 7), q.c - q.a * q.deep * .4], w, fan=0, tail=2.2, taper=.8, rows=(9, 2), layer="top", thick=.36, ridge=.12, prof=(.85, 1.05, 1, .7))
        b.L("fill_" + n, b.fall(k * 50, k * 57, 13.2, (.0, .15), m=6), 5.4, tail=2, prof=(1, 1, .95), rows=(9, 3), layer="top")
        b.L("fill_b" + n, b.fall(k * 84, k * 88, 16.0, (.0, .1), m=6), 5.4, tail=2, prof=(1, 1, .95), rows=(8, 3), layer="top")
        b.L("temple_" + n, [A(k * 24, 21.2, -.6), A(k * 44, 18.6, .4), A(k * 52, 15.6, .5), X(k * 9.0, 4.8, 12.2), X(k * 9.1, 4.6, 8.8), X(k * 8.8, 4.7, 5.0), X(k * 8.3, 5.0, 1.6 + d), X(k * 7.7, 5.3, -1.6 + d)], 3.6,
            two(k, ((1.3, 1, 1), (1.2, .82, .95, .15, 0), (.9, .72, .86, .3, 0))), fan=0, prof=(.45, 1, 1, .92), tail=1.8, layer="side", rows=(12, 6))
        b.L("loose_" + n, [A(k * 72, 14.0, -.3), A(k * 76, 11.6, .9), X(k * 10.2, 2.4, 8.4), X(k * 10.4, 2.4, 5.2), X(k * 10.0, 2.9, 2.0 + d), X(k * 10.2, 3.2, -.2 + d)], .9, fan=0, prof=(.22, 1, 1), taper=.4, tail=1.15, thick=.1, ridge=.42, rows=(7, 8), cols=2, layer="side")
    for i, ball in enumerate(b.balls):
        k = 1 if i == 0 else -1
        wind(b, ball, f"bun{i}", 5, hand=k, sweep=240, wide=.95, messy=st.messy, seed=st.seed + i)
        for j, (f, l) in enumerate(((-150 * k, 3.8), (165 * k, 3.2), (-100 * k, 3.0))):                # 丸子根上漏出来的几根
            p = ball.at(np.array([100.0, 112.0]), np.array([f - 20, f]), np.array([.1, .7]))[0]
            o = unit(ball.at(np.array(90.0), np.array(f))[1] * [1, 1, .4] + [0, 0, -.35])
            b.L(f"tuft_{i}{j}", [p[0], p[1], p[1] + o * l * .5, p[1] + o * l + [0, 0, -.7]], .55, fan=0, prof=(.8, 1, 1), taper=.3, tail=1.1, thick=.08, ridge=.45, rows=(3, 6), cols=2, layer="mid")


def bowl(b, st):
    """齐刘海，发尾往里扣到脸颊；头顶压平戴圆帽。"""
    two, A, X, d = b.two, b.A, lambda *p: np.array(p, float), st.drop
    bob_back(b, ((180, 180), (156, 156), (-156, -156), (132, 132), (-132, -132), (108, 108), (-108, -108), (86, 87), (-86, -87)), (1.6 + d, 1.8 + d, 1.6 + d, 1.8 + d, 1.7 + d, 1.9 + d, 1.8 + d, 2.4 + d, 2.3 + d), 5.8, flip=-1, off=(.05, .1), g=dict(tail=2.0))
    under(b, (168, -168, 144, -144, 120, -120, 98, -98), 8.0, 3.4 + d, 4.8, lv=-1.3, flip=-24, l=2.0)
    blunt(b, 10.0, 6, 6.4, .2, 2.9)
    for k, n in ((-1, "r"), (1, "l")):
        b.L("fill_" + n, b.fall(k * 54, k * 64, 7.0 + d, (.0, .1), m=7), 6.0, tail=2, prof=(1, 1, 1), rows=(11, 3), layer="top")
        b.L("temple_" + n, [A(k * 34, 20.4, -.6), A(k * 46, 18.2, .3), A(k * 54, 15.4, .4), X(k * 8.9, 4.4, 12.0), X(k * 9.2, 4.0, 8.8), X(k * 9.0, 3.9, 5.8 + d), X(k * 8.1, 4.3, 3.2 + d)], 4.0,
            two(k, ((1.3, 1, 1), (1.2, .80, .95, .15, 0), (.9, .72, .88, .2, 0))), fan=0, prof=(.45, 1, 1.05, 1), tail=2.0, layer="side", rows=(11, 6))


CUTS = dict(perm=perm, updo=updo, tucked=tucked, braids=braids, slant=slant, buns=buns, bowl=bowl)


# ---- 底子 ---------------------------------------------------------------------------------------------
def pad(sh, sk, st):
    """短烫底下的一层：离外壳一厘米的整块头发，卷与卷之间看到的是头发不是空的；下沿收回到头皮。"""
    e = {k: PchipInterpolator((0, 34, 50, 62, 72, 90, 110, 140, 180), (17.0, 15.6, 13.8, 11.4, 7.0, 4.8, 3.8, 3.2, 3.2) if k != st.ear else (17.0, 15.6, 13.8, 12.8, 11.8, 11.2, 5.4, 3.2, 3.2)) for k in (-1, 1)}
    az, q = np.linspace(-180, 180, 37), np.linspace(0, 1, 8)
    P = np.zeros((len(q) + 1, len(az), 3))
    for j, a in enumerate(az):
        r1 = np.interp(float(e[1 if a >= 0 else -1](abs(a))) + min(st.low - 2.8, 2.6) * smooth((abs(a) - 60) / 30), sh._q[:, 0], sh._r)
        r = (sh.n - 1.25) + (r1 - (sh.n - 1.25)) * q
        p = sh.base(np.full(len(q), abs(a)), r)
        p[:, 0] = np.abs(p[:, 0]) * (1 if a >= 0 else -1)
        P[:-1, j] = p
        P[-1, j] = p[-1]
    P[:-1] -= sh.sd(P[:-1])[1] * np.interp(q, [0, .1, .3, .85, 1], [.9, .8, .75, .9, 1.4])[:, None, None]
    d, n = sk.sd(P[-1])
    P[-1] = P[-1] - n * (d + .3)[:, None] + [0, 0, .8]
    d, n = sk.sd(P[:-1])
    P[:-1] += n * np.clip(.3 - d, 0, None)[..., None]
    P[:, -1] = P[:, 0]
    V, F = mesh.loft(P, closed=False)
    V = np.concatenate([V, P[0].mean(0)[None] + [0, 0, .05]])
    F += [[j + 1, j, len(V) - 1] for j in range(len(az) - 1)]
    U, Q = np.meshgrid(np.linspace(0, 1, len(az)), np.append(q * .9, 1))
    if (np.cross(V[F[3][1]] - V[F[3][0]], V[F[3][2]] - V[F[3][0]]) * sh.sd(V[F[3][0]][None])[1][0]).sum() > 0:
        F = mesh.flip(F)
    uv = np.concatenate([np.stack([U.ravel(), Q.ravel()], -1), [[.5, 0]]])
    return dict(v=V, f=F, uv=uv, back=np.zeros(len(V)), u=uv[:, 1], frame=None, thin=np.ones(len(V)), lock=Lock("pad", [], 60, layer="scalp"), grooves=[])


def unfold(m):
    """拐弯比自己还窄的地方，内侧的边会越过圆心翻过去，描边挤成一团黑星。把内侧收到圆心以内。"""
    fr = m["frame"]
    k = np.gradient(fr.T, axis=0) / np.maximum(np.gradient(fr.s), 1e-6)[:, None]
    k = hair.gaussian_filter1d((k * fr.B).sum(1), 2.5, mode="nearest")
    c, _, _, b, _ = fr.at(m["u"])
    w = ((m["v"] - c) * b).sum(1)
    q = np.interp(m["u"], fr.u, k)
    lim = np.where(w * q > 0, .72 / np.maximum(np.abs(q), 1e-6), 1e9)
    o = np.clip(np.abs(w) - lim, 0, None)
    m["v"] = m["v"] - b * (np.sign(w) * o)[:, None]
    m["thin"] = m["thin"] * np.clip(1 - 2.2 * o, .15, 1)


def patch(b, st, ms):
    """短烫是撒出来的，总有几处两卷没搭上、看得到底子。从外面往里打一遍光，漏的地方各补一卷。"""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    v, f = mesh.join([(m["v"], m["f"]) for m in ms])
    ray, g = BVHTree.FromPolygons(v.tolist(), f).ray_cast, np.random.default_rng(st.seed + 50)
    miss = []
    for z in np.arange(st.low + 3.5, b.zt - 2.2, 1.3):
        for a in np.arange(-180, 180, 8.0):
            if abs(a) < (112 if (a > 0) == (st.ear > 0) and st.ear else 84) and z < 15 or abs(a) < 60:
                continue
            p = b.A(a, z)
            n = b.sh.sd(p)[1]
            if ray(Vector(p + n * 4), Vector(-n), 4.7)[0] is None:
                miss.append((a, z, p))
    n0, used = len(b.out), []
    crowd = lambda q: sum(np.linalg.norm(q[2] - o[2]) < 2.6 for o in miss)
    for a, z, p in sorted(miss, key=crowd, reverse=True):                            # 漏得最大的先补
        if len(used) == 5 or any(np.linalg.norm(p - o) < st.curl * 1.3 for o in used):
            continue
        used.append(p)
        h, s = 1 if g.uniform() < .5 else -1, st.curl
        b.L(f"patch_{len(used)}", b.trail(b.A(a - h * 6, min(z + s * 1.15, b.zt - 1.2)), [(0, h * 24), (.3, h * 4), (.62, -h * 30), (1, -h * st.turn)], s * 2.8, [(0, -.9), (.2, .1), (.45, .55), (.75, .5), (1, .2)], 13), s * 1.35,
            taper=.42, tail=1.25, fan=0, prof=(.7, 1.05, 1.05), thick=.8, ridge=.3, cols=2, rows=(7, 7), layer="mid", shine=(.3, 1.5))
    return b.out[n0:]


# ---- 组装 ---------------------------------------------------------------------------------------------
@functools.lru_cache(8)
def compose(st):
    """全部发束和它们在图集里的位置；build、mats 都从这里取。"""
    sh, sk = shell_of(st), hair.Skull()
    base = [pad(sh, sk, st) if st.cut == "perm" else hair.scalp(sh, sk, st.hairline)]
    if st.cut in ("tucked", "braids", "slant", "bowl", "updo", "buns"):                       # hair.scalp 在发旋处往里陷了一块，发根不从那里出来的要垫平
        v = base[0]["v"]
        d, n = sh.sd(v)
        base[0]["v"] = v + n * (np.clip(-.45 - d, 0, None) * smooth((v[:, 2] - 15.5) / 3.5))[:, None]
    b = Bench(sh)
    b.sk = sk
    b.balls = [Ball(sh, *q) for q in st.buns]
    if b.balls:
        full = shell_of(st)
        attach(full, b.balls)
    CUTS[st.cut](b, st)
    if b.balls:
        sh = full
        base += [q.fill() for q in b.balls]
    def grow(L):
        m = hair.solid(sh, L, sk)
        if st.cut == "perm" or L.name.startswith("bun"):
            unfold(m)
        if L.up is None:
            near = np.where(m["back"] > 0, *((.38, .5) if L.layer == "bang" else (.22, .34)))
            if not L.fan:                                                             # 不从发旋出来的根埋进底子
                near = near - .75 * (1 - smooth(m["u"] / .16))
            for _ in range(3):
                d, n = sk.sd(m["v"])
                m["v"] = m["v"] + n * np.clip(near - d, 0, None)[:, None]
        return m
    ms = [grow(L) for L in b.out]
    if st.cut == "perm":
        ms += [grow(L) for L in patch(b, st, ms)]
    ms += base
    hair.pack(ms, st.size, pad=3)
    hair.occlude(ms)
    return sh, ms, b


def crown(st, z=15.0):
    """高度 z（离下巴，厘米）以上，发片最远离头皮多少厘米：做帽子的按这个数加里衬。"""
    _, ms, _ = compose(st)
    v = np.concatenate([m["v"] for m in ms])
    v = v[v[:, 2] > z]
    return float(hair.Skull().sd(v)[0].max())


def swing(ms, st):
    """飘动链，格式同 hair.chains。短烫整团一起晃，按高度给节数；辫子沿中心线。"""
    skip = lambda m: dict(m, frame=None)
    if st.cut == "perm":
        out = {}
        z0 = 7.5
        for name, lo, hi in (("hair_l", 60, 135), ("hair_b", 135, 225), ("hair_r", 225, 300)):
            ids = [i for i, m in enumerate(ms) if m["lock"].layer == "mid" and lo <= math.degrees(math.atan2(m["v"][:, 0].mean(), m["v"][:, 1].mean() + 1.5)) % 360 < hi]
            q = np.concatenate([ms[i]["v"] for i in ids])
            c, l = q[q[:, 2] < z0].mean(0), (z0 - q[:, 2].min()) / 3
            out[name] = (np.array([[c[0], c[1], z0 - l * j] for j in range(4)]), {i: (z0 - ms[i]["v"][:, 2]) / l for i in ids})
        return out
    out = hair.chains([m if m["lock"].layer in ("side", "mid", "nape", "top") and not m["lock"].name.startswith(("bun", "tuft")) and not (st.cut in ("updo", "tucked", "braids") and m["lock"].layer != "side") else skip(m) for m in ms], st.chains)
    if st.cut == "braids":
        for k, n in ((1, "l"), (-1, "r")):
            C = mesh.catmull(BRAID * [k, 1, 1], 101)
            s = np.linspace(0, 1, 101)
            P = np.array([C[8], C[37], C[68], C[100]])
            q = {}
            for i, m in enumerate(ms):
                if m["lock"].name.startswith("braid_" + n):
                    j = np.argmin(((m["v"][:, None] - C[None]) ** 2).sum(-1), 1)
                    q[i] = (s[j] - .08) / .92 * 3
            out["hair_braid_" + n] = (P, q)
    return out


# ---- 毛笔、木簪、发圈 -----------------------------------------------------------------------------------
def lathe(o, d, prof, col, n=10):
    """绕轴转出来的小件。prof 是 [(沿轴多远, 半径)]，贴图占一条竖带 col（共四条）。"""
    d = unit(np.array(d, float))
    x = unit(np.cross(d, [0, 0, 1.0]) if abs(d[2]) < .9 else np.cross(d, [1.0, 0, 0]))
    y = np.cross(d, x)
    a = np.linspace(0, 2 * math.pi, n + 1)
    s = np.array(prof, float)
    P = np.array([np.asarray(o) + d * t + (x * np.cos(a)[:, None] + y * np.sin(a)[:, None]) * r for t, r in s])
    P[:, -1] = P[:, 0]
    V, F = mesh.loft(P, closed=False)
    m = len(V)
    V = np.concatenate([V, P[0, :-1].mean(0)[None], P[-1, :-1].mean(0)[None]])
    k = (len(s) - 1) * (n + 1)
    F += [[j + 1, j, m] for j in range(n)] + [[k + j, k + j + 1, m + 1] for j in range(n)]
    v = (s[:, 0] - s[0, 0]) / (s[-1, 0] - s[0, 0])
    U, Q = np.meshgrid(np.linspace(.04, .96, n + 1), v * .98 + .01)
    uv = np.concatenate([np.stack([U.ravel(), Q.ravel()], -1), [[.5, .01], [.5, .99]]])
    uv[:, 0] = (col + uv[:, 0]) / 4
    if hair.volume(V - V.mean(0), F) > 0:
        F = mesh.flip(F)
    return V, F, uv


BRUSH = ((0, .28), (.06, .42), (.5, .46), (5.2, .44), (5.3, .50), (5.55, .50), (5.65, .44), (11.4, .43), (11.5, .50), (11.75, .50), (11.85, .43), (15.2, .43), (15.3, .60), (16.4, .62), (16.5, .56), (17.2, .82), (18.2, .86), (19.4, .66), (20.4, .36), (21.2, .06))
STICK = ((0, .10), (.5, .22), (2.5, .30), (13.5, .36), (13.7, .30), (13.9, .30), (14.2, .58), (14.8, .74), (15.5, .66), (15.9, .30))


def props(b, st):
    """[(顶点, 面, uv, 跟哪条链走)]"""
    if st.prop == "brush":
        q = b.balls[0]
        d = unit(np.array([.80, -.46, .40]))
        return [(*lathe(q.c - d * 8.2 + q.a * 1.2 + np.array([0, 0, 1.0]), d, BRUSH, 0, 12), None)]
    if st.prop == "stick":
        q = b.balls[0]
        d = unit(np.array([.90, -.42, .06]))
        return [(*lathe(q.c - d * 6.4 + q.a * .6, d, STICK, 1, 10), None)]
    if st.prop == "tie":
        out = []
        for k, n in ((1, "l"), (-1, "r")):
            C = mesh.catmull(BRAID * [k, 1, 1], 101)
            c, t = C[69], unit(C[73] - C[65])
            out.append((*lathe(c - t * .55, t, ((0, .85), (.08, 1.12), (.38, 1.24), (.55, 1.12), (.72, 1.24), (1.02, 1.12), (1.10, .85)), 2, 12), "hair_braid_" + n))
        return out
    return []


def paint_props(path, n=256):
    """四条竖带：竹杆毛笔、木簪、红棕发圈。v=0 在上是起点那头。"""
    from PIL import Image
    v, u = np.mgrid[0:n, 0:n // 4] / np.array([n - 1.0, n // 4 - 1.0]).reshape(2, 1, 1)
    c = lambda h: hair.rgb(h)
    g = np.random.default_rng(5)
    img = np.ones((n, n, 3), np.float32)
    grain = lambda a: 1 - a * (np.sin(u * 40 + 3 * np.sin(v * 9)) > .72)[..., None]

    def bands(q):
        out = np.zeros(v.shape + (3,), np.float32)
        for a, h in q:
            out[v >= a] = c(h)
        return out
    L = BRUSH[-1][0]
    a = bands([(0, "#8A5A34"), (.02, "#B98852"), (5.2 / L, "#8A5A34"), (5.65 / L, "#C09059"), (11.4 / L, "#8A5A34"), (11.85 / L, "#B98852"), (15.25 / L, "#4A3A44"), (16.45 / L, "#F1E9DD")]) * grain(.10)
    e = v + .012 * np.sin(u * 31) + .008 * np.sin(u * 57 + 1)
    for x, h in ((18.2, "#C9B6DC"), (18.9, "#8E6BB4"), (19.9, "#5A62B8"), (20.8, "#35407E")):
        a[e > x / L] = c(h)
    a[(v > 16.5 / L) & (np.abs(((u * 9) % 1) - .5) < .05)] *= .86
    img[:, :n // 4] = a
    L = STICK[-1][0]
    a = bands([(0, "#7C4C2E"), (13.5 / L, "#4E2C1C"), (14.0 / L, "#8A5636")]) * grain(.16)
    a[(np.abs(u - .3) < .06) & (v > .05) & (v < .82)] = c("#A8744A")
    img[:, n // 4:n // 2] = a
    a = bands([(0, "#6E2F28"), (.12, "#A24E3E"), (.44, "#6E2F28"), (.56, "#A24E3E"), (.90, "#6E2F28")])
    a *= (1 - .22 * (np.abs(((u * 12) % 1) - .5) < .10))[..., None]
    img[:, n // 2:3 * n // 4] = a
    Image.fromarray((np.clip(img, 0, 1)[::-1] * 255 + .5).astype("uint8"), "RGB").save(path)      # v 向上
    return path


# ---- 对外 ---------------------------------------------------------------------------------------------
STIFF = dict(kind="hair", stiff=.84, drag=.52, gravity=.06, radius=.012, limit=12)
ROPE = dict(kind="hair", stiff=.60, drag=.42, gravity=.26, radius=.016, limit=30)


def build(b=None, st=None):
    st = st or WEAR["homeware_boss"]
    sh, ms, bench = compose(st)
    ch, out = swing(ms, st), []

    def feel(sp):
        for s in sp:
            if st.cut == "perm":
                s["feel"] = STIFF
            elif "braid" in s["name"]:
                s["feel"] = ROPE
        return sp
    thin = lambda m: m["lock"].width < .8
    for name, pick, ink, color in (("hair_cap", lambda m: m["lock"].layer == "scalp", 0, st.ink), ("hair", lambda m: m["lock"].layer != "scalp" and not thin(m), st.ink_w, st.ink),
                                   ("hair_wisp", lambda m: m["lock"].layer != "scalp" and thin(m), st.ink_w * .5, st.dark)):
        ids = [i for i, m in enumerate(ms) if pick(m)]
        if not ids:
            continue
        g = [ms[i] for i in ids]
        v, f = mesh.join([(m["v"], m["f"]) for m in g])
        nm = [ball_normals(m) if m["lock"].name == "ball" else hair.shading(sh, m, .20 if st.cut == "perm" else .34 if m["lock"].name.startswith("bun") else .42) for m in g]
        out.append(Part(name, H.world(v, CHIN), f, "hair", np.concatenate([m["tex"] for m in g]), ink, color, bones={"Head": np.ones(len(v))}, springs=feel(hair.springs(ch, ids, ms)),
                        normals=np.concatenate(nm), thin=np.concatenate([m["thin"] for m in g])))
    q = props(bench, st)
    if q:
        v, f = mesh.join([(a, c) for a, c, _, _ in q])
        n = [len(a) for a, *_ in q]
        sp = []
        for i, (_, _, _, link) in enumerate(q):
            if link:
                w = np.repeat([1.0 if j == i else 0.0 for j in range(len(q))], n)
                P = ch[link][0]
                sp.append(dict(name=link, parent="Head", points=[tuple(map(float, p)) for p in H.world(P, CHIN)], w={1: w}, feel=ROPE))
        out.append(Part("hair_prop", H.world(v, CHIN), f, "hair_prop", np.concatenate([c for _, _, c, _ in q]), .0007, "#2E1C1A", bones={"Head": np.ones(len(v))}, springs=sp))
    return out


def ball_normals(m):
    c = m["v"].mean(0)
    return hair.world_n(unit(m["v"] - c))


def mats(texdir, st=None):
    st = st or WEAR["homeware_boss"]
    os.makedirs(texdir, exist_ok=True)
    from PIL import Image
    _, ms, _ = compose(st)
    S = st.size
    img = np.tile(hair.rgb(st.dark), (S, S, 1))
    for i, m in enumerate(ms):
        x, y, w, h = m["rect"]
        img[y - 3:y + h + 3, x - 3:x + w + 3] = np.pad(np.clip(hair.paint_lock(st, m, w, h, 40 + i) * (1.22 if m["lock"].name == "pad" else 1), 0, 1), ((3, 3), (3, 3), (0, 0)), mode="edge")
    path = texdir + "/hair.png"
    Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype("uint8"), "RGB").save(path)
    out = {"hair": Mat("#FFFFFF", st.shade, path, kind="hair", edge=.44)}
    if st.prop:
        out["hair_prop"] = Mat("#FFFFFF", "#B8A8C4", paint_props(texdir + "/hair_prop.png"), kind="cloth")
    return out


# ---- 谁用哪款 -----------------------------------------------------------------------------------------
RED = dict(dark="#5A262C", mid="#8C3E44", tip="#A65458", gloss="#CF8D86", line="#451A20", warm="#A86A62", shade="#C9BCD8", ink="#32121A")
BLACK = dict(dark="#2E2B35", mid="#504D58", tip="#6B6774", gloss="#9A95A6", line="#1C1A22", warm="#7A6266", shade="#CFCDE0", ink="#17151C")
SILVER = dict(dark="#9A91A2", mid="#C4BCC6", tip="#D9D3DB", gloss="#F4F0F5", line="#82788C", warm="#D9C2BE", shade="#C3BCDA", ink="#4E4656")
GREY = dict(dark="#7E7888", mid="#ABA5B0", tip="#C6C0CA", gloss="#EAE6EC", line="#686274", warm="#C8B0AC", shade="#BEB8D6", ink="#403A4A")
WHEAT = dict(dark="#AE7B47", mid="#DAAE6C", tip="#EBCB90", gloss="#F8E4B2", line="#8C5C30", warm="#E6B592", shade="#CDC3DA", ink="#54341F")
MINT = dict(dark="#78AA98", mid="#A3CEBA", tip="#C2E2D2", gloss="#E2F7EA", line="#4F8C79", warm="#D6DCC8", shade="#C0CAE2", ink="#29493F")
PLUM = dict(dark="#2C2236", mid="#4B3C58", tip="#645472", gloss="#9583A6", line="#1F1828", warm="#80606C", shade="#CBC4E2", ink="#17111E")
BARK = dict(dark="#33262A", mid="#53423F", tip="#6C5A54", gloss="#A08A82", line="#271C20", warm="#86645C", shade="#CDC2DA", ink="#1C1318")
UMBER = dict(dark="#32272D", mid="#50434A", tip="#6A5B61", gloss="#9C8B91", line="#261D23", warm="#86645C", shade="#CDC4DE", ink="#1B131A")
CHESTNUT = dict(dark="#4C322C", mid="#75503F", tip="#916A54", gloss="#C9A184", line="#38231F", warm="#A67866", shade="#CCBDD4", ink="#281815")

_PERM = ((-8, .8, .8, .6), (-2, 1.2, 2.0, 1.8), (2, 1.2, 3.5, 3.0), (6, 1.0, 4.0, 3.4), (10, .9, 3.2, 2.7), (14, .9, 2.2, 2.0), (18, 1.1, 1.5, 1.6), (22, 1.0, 1.0, 1.0))
_LINE = ((0, 16.0), (30, 15.7), (48, 14.8), (60, 13.2), (71, 11.2), (80, 10.6), (96, 9.8), (106, 7.4), (126, 4.4), (145, 3.2), (180, 2.8))
_HIGH = ((0, 17.6), (18, 16.6), *_LINE[2:6], (96, 10.4), (106, 8.6), (126, 5.6), (145, 4.2), (180, 3.8))                                          # 发缝那里尖上去一点

WEAR = {
    "homeware_boss": Style("perm", **RED, puff=_PERM, raise_=2.2, ink_w=.001, ear=1, seed=3, spill=11),
    "landlord": Style("perm", **BLACK, puff=tuple((z, a * .9, b * .72, c * .74) for z, a, b, c in _PERM), raise_=1.3, turn=205, curl=3.7, low=2.0, seed=11, spill=8, ink_w=.001),
    "crowd_granny": Style("perm", **GREY, puff=tuple((z, a * .9, b * .72, c * .8) for z, a, b, c in _PERM), raise_=1.5, curl=3.35, turn=265, low=6.8, fringe="up", seed=7, spill=5),
    "mask_seller": Style("updo", **PLUM, puff=((-8, 0, 0, 0), (6, 0, .1, .1), (12, .2, .4, .5), (18, .5, .5, .5), (22, .4, .4, .4)), raise_=.5, hairline=_HIGH, buns=((180, 18.0, 3.7, 5.4, 4.7, .5),), messy=.7, prop="brush", ring=(15.2, 2.2), seed=2),
    "cat_granny": Style("updo", **SILVER, puff=((-8, 0, 0, 0), (3, 0, .5, .8), (9, .1, 1.3, 1.6), (14, .2, 1.4, 1.4), (18, .5, .9, .8), (22, .4, .4, .4)), raise_=.3, hairline=_HIGH, buns=((180, 18.8, 3.0, 4.5, 4.2, .35),), messy=.0, prop="stick", ring=(14.6, 2.4), seed=5),
    "canteen_aunt": Style("tucked", **BARK, raise_=.8, hairline=_HIGH, ring=(13.0, 1.6)),
    "baker": Style("braids", **WHEAT, puff=((-8, 0, 0, 0), (4, 0, .2, .1), (9, .2, .5, .3), (14, .3, .3, .1), (17, 0, 0, 0), (22, 0, 0, 0)), raise_=.9, hairline=_LINE, prop="tie", ring=(14.4, 2.0)),
    "arcade_staff": Style("slant", **MINT, puff=((-8, .4, 1.4, 1.2), (0, .3, 2.0, 1.8), (5, .2, 1.5, 1.4), (9, .2, .9, .7), (13, .3, .4, .1), (16, .1, 0, 0), (22, 0, 0, 0)), raise_=.9, ring=(13.4, 2.0)),
    "lost_child": Style("buns", **UMBER, puff=((-8, .6, .4, .6), (-1, .5, 1.0, 1.2), (3, .4, 1.6, 2.0), (6, .4, 1.8, 2.2), (10, .5, 1.6, 1.7), (16, .7, 1.2, 1.3), (22, .7, .7, .7)), raise_=1.7, hairline=_HIGH, buns=((118, 18.0, 2.4, 3.4, 3.3), (-118, 18.0, 2.4, 3.4, 3.3)), messy=.2, seed=4, ring=(15.6, 2.4)),
    "crowd_kid_f": Style("bowl", **CHESTNUT, puff=((-8, 0, 1.0, .8), (2, .2, 2.4, 2.2), (6, .3, 1.9, 1.9), (10, .3, 1.1, 1.0), (14, .2, .4, .3), (17, 0, 0, 0), (22, 0, 0, 0)), raise_=.9, ring=(12.8, 1.8)),
}
COLORS = {
    "crowd_granny": [WEAR["crowd_granny"], replace(WEAR["crowd_granny"], **SILVER), replace(WEAR["crowd_granny"], **{**BLACK, "mid": "#5B5662", "tip": "#8D8793", "gloss": "#B8B2BE"})],
    "crowd_kid_f": [WEAR["crowd_kid_f"], replace(WEAR["crowd_kid_f"], **BLACK), replace(WEAR["crowd_kid_f"], **WHEAT)],
}
