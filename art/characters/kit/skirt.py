"""百褶裙：腰头、24 道顺风褶、下摆两条线、侧面隐形拉链、里子和安全裤。裙身挂 12 条飘动链。

褶的横截面按布的走向排点：压在底下的折线 -> 褶沟 -> 褶面 -> 折边 -> 折回去的背面，下一道接着走。
链的权重只看顶点在裙子上的位置（绕腰多少、离腰多远），叠在一起的几层布因此一起动，不会互相穿。
"""
import os
from dataclasses import dataclass

import numpy as np
from PIL import Image

import body as B
import legs
import mesh
import parts as PT
from parts import Mat, Part

CHAINS = 12
TEX = 2048


@dataclass
class Style:
    """一条裙子。长度是米，角度方向：从正前开始往人物左侧数。"""
    waist: tuple = (1.0200, 1.0540)     # 腰头下沿、上沿
    hem: float = .7680
    hem_r: tuple = (.1900, .1575)       # 下摆半宽、半深
    hem_y: float = .0040                # 下摆中心比身体中线靠后多少
    ease: float = .0056                 # 腰口离身体多远，衬衫塞在里面
    hip: float = .0064                  # 胯上至少留这么多
    flare: tuple = (.50, 2.4)           # 侧影：多少成走弧线、弧线多急（其余是直的 A 字）
    bell: tuple = (0., 0.)               # 腰头一下来就往外撑多少（宽、厚），到下摆收完。上衣盖住腰头、裙子一露出来就是斜的那种
    pleats: int = 24
    lap: tuple = (.10, .42)             # 折进去多宽，占一道褶的比例：腰、下摆。腰那头藏着看不见，做窄了弯起来不互穿
    depth: tuple = (.0013, .0112)       # 褶深：腰、下摆
    groove: tuple = (.035, .165)        # 褶沟露出多宽，占一道褶的比例：腰、下摆
    slant: float = .0040                # 每道褶的下摆斜多少
    uneven: float = .16                 # 各道褶张开得不一样
    cloth: float = .0012                # 布厚
    lines: tuple = ((.0250, .0300), (.0350, .0400))   # 两条线，离下摆的距离
    between: str = None                 # 两条线中间的颜色，不给就是裙子的颜色
    cast: tuple = (.032, .100)          # 折边在褶面上投的影子多宽，占褶面几成：腰、下摆多出来的
    zip_at: int = None                  # 拉链藏在第几道折边底下；不给就在人物左侧正中
    lining_top: float = .9350           # 里子收口的高度，收进安全裤里
    shorts_hem: float = .7870           # 安全裤裤口，比下摆高 2 厘米
    joints: tuple = (.258, .627)        # 飘动链中间两个关节在裙长上的位置
    thigh: float = .35                  # 下摆那头大腿最多带动裙子几成
    thigh_z: tuple = (.930, .775)       # 从哪个高度开始带、到哪里带满：越靠腰越少，不然坐下时前片会被拎离大腿
    # hinge：链子只在自己那条径向的竖直面里摆，不会从大腿侧面滑下去；往外最多 limit 度，坐下时前片才能折到大腿上
    feel: tuple = (("stiff", .72), ("limit", 80), ("hinge", True))
    radius: tuple = (.026, .042, .070)  # 链子离腿多远：两侧、前后、正中。正中那两条悬在两腿之间，小了会被风压进腿缝；前后小了链子从大腿侧面滑下去，腿就顶穿下摆
    inner: tuple = (.5, 3.0)            # 每节往身体里最多几度：两侧、前后。骨盆一倾裙子会陷进屁股，两侧离胯最近，给得最小
    seed: int = 5
    main: str = "#3A3E57"
    light: str = "#454963"
    dark: str = "#2C2F45"
    deep: str = "#1E1F32"               # 褶沟
    edge: str = "#5F6385"               # 折边上一线亮色
    line: str = "#9CC8EE"
    inside: str = "#26273B"             # 里子
    shorts: str = "#1F2031"
    pull: str = "#4A4E69"
    shade: str = "#B7B2CA"

    def __post_init__(self):
        if self.zip_at is None:
            self.zip_at = self.pleats // 4

    def at(self, f):
        """裙长比例 -> 高度。0 腰头下沿，1 下摆。"""
        return self.waist[0] - np.asarray(f) * (self.waist[0] - self.hem)


def ramp(x, a, b):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a + (b - a) * t


# ---- 曲面 --------------------------------------------------------------------------------------------
class Cone:
    """裙子最外一层的光滑曲面。at(t, z, d)：t 是绕腰的弧长比例（0 正前、.25 左侧、.5 正后），d 往里多深。"""

    def __init__(self, b, st):
        self.b, self.st, self._ring = b, st, {}
        q = b._t(st.waist[0] * 100) * .01
        self.w0 = np.array([q[0] + st.ease, q[3] - q[1] - st.ease, q[3] + q[2] + st.ease])
        self.w1 = np.array([st.hem_r[0], st.hem_y - st.hem_r[1], st.hem_y + st.hem_r[1]])

    def frac(self, z):
        """0 腰头下沿，1 下摆。"""
        return (self.st.waist[0] - np.asarray(z, float)) / (self.st.waist[0] - self.st.hem)

    def axes(self, z):
        """半宽、前后边沿的 y。"""
        st = self.st
        q = self.b._t(np.clip(z * 100, *self.b.torso[[0, -1], 0])) * .01
        body = np.array([q[0], q[3] - q[1], q[3] + q[2]])
        f = float(self.frac(z))
        if f <= 0:
            return body + np.array([st.ease, -st.ease, st.ease])
        g = min(f, 1)
        a = mix(self.w0, self.w1, st.flare[0] * (1 - (1 - g) ** st.flare[1]) + (1 - st.flare[0]) * g)
        k = ramp(f, 0, .25)
        lim = body + np.array([1, -1, 1]) * mix(st.ease, st.hip, k)
        s = np.array([1, -1, 1])
        a = a + s * np.array([st.bell[0], st.bell[1], st.bell[1]]) * ramp(f, 0, .08) * (1 - g)
        d = (a - lim) * s
        return a + s * .5 * (np.sqrt(d ** 2 + (.003 * k) ** 2) - d)      # 不够的地方撑到 lim，过渡是圆的

    def ring(self, z):
        z = round(float(z), 6)
        if z not in self._ring:
            w, yf, yb = self.axes(z)
            a = np.linspace(0, 2 * np.pi, 2881)
            s, c = np.sin(a), np.cos(a)
            e = mix(2 / 2.25, 2 / 2.10, ramp(self.frac(z), 0, 1))
            y0 = mix(yf, yb, .48)
            x = w * np.sign(s) * np.abs(s) ** e
            y = y0 + np.where(c > 0, yf - y0, y0 - yb) * np.sign(c) * np.abs(c) ** e
            p = np.stack([x, y], -1)
            L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
            u = np.linspace(0, 1, 1441)
            p = np.stack([np.interp(u, L / L[-1], p[:, i]) for i in (0, 1)], -1)
            g = np.roll(p[:-1], -1, 0) - np.roll(p[:-1], 1, 0)
            g = np.concatenate([g, g[:1]])
            g /= np.linalg.norm(g, axis=1, keepdims=True)
            self._ring[z] = (u, p, np.stack([g[:, 1], -g[:, 0]], -1), L[-1])
        return self._ring[z]

    def at(self, t, z, d=0.0):
        """z 是一个数。返回 (n,3)。"""
        u, p, n, _ = self.ring(z)
        t = np.asarray(t, float) % 1
        P = np.stack([np.interp(t, u, p[:, i]) for i in (0, 1)], -1)
        N = np.stack([np.interp(t, u, n[:, i]) for i in (0, 1)], -1)
        return np.column_stack([P - N * np.broadcast_to(d, t.shape)[:, None], np.full(len(t), z)])

    def around(self, z):
        return self.ring(z)[3]


class Folds:
    """每道褶在不同高度上的样子。"""

    def __init__(self, st):
        self.st = st
        g = np.random.default_rng(st.seed)
        n = st.pleats
        self.a, self.b, self.c = (g.uniform(-1, 1, n) for _ in range(3))

    def open(self, f):
        return np.clip((np.asarray(f, float) - .10) / .90, 0, 1) ** 1.6

    def edge(self, k, o):
        """第 k 条折边绕腰的位置。"""
        n = self.st.pleats
        return (k + self.st.uneven * .30 * o * self.b[k % n]) / n

    def depth(self, k, o):
        d0, d1 = self.st.depth
        return mix(d0, d1, o) * (1 + self.st.uneven * o * self.a[k % self.st.pleats])

    def section(self, k, f):
        """第 k 道褶的七个点：绕腰位置 t、深度 d、褶内位置 s。"""
        st, n = self.st, self.st.pleats
        o = float(self.open(f))
        D = self.depth(k, o)
        w = mix(*st.groove, o ** 1.15) * (1 + st.uneven * 1.6 * o * self.c[k % n])
        nose = mix(.0008, .0027, o)
        s = np.array([-mix(*st.lap, o ** .7), w, mix(w, .955, .26), mix(w, .955, .60), .955, 1.0, .984])
        d = np.array([D, .84 * D, .52 * D, .19 * D, 0, .34 * nose, nose])
        a, b = self.edge(k, o), self.edge(k + 1, o)
        t = np.where(s < 0, a + s / n, mix(a, b, s))
        return t, d, s


def lift(st, s, f):
    """下摆每道褶往折边那侧斜下去。"""
    return st.slant * (.70 - np.asarray(s)) * ramp(f, .50, 1.0)


# ---- 展开 --------------------------------------------------------------------------------------------
# 图集（像素）：两行，每行半圈褶，下面依次是腰头、里子、安全裤和拉链头
CELL, X0, ROW_H, OUT_H = 170, 4, 864, 780
SX = np.array([0, 36, 65, 102, 146, 154, 163])     # 七列点在一格里的横坐标，褶多时整格按比例收窄
SECT = (-.42, .165, .37, .64, .955, 1.0, .984)     # 这七列在下摆处的褶内位置
NC = len(SX)
WAIST_Y, WAIST_H = 1732, 132
IN_Y, IN_H = 1872, 80
SHORT_Y, SHORT_H = 1960, 84


def cell(st):
    """一道褶在图上占多宽，和七列点的横坐标。"""
    c = min(CELL, (TEX - X0) // (st.pleats // 2))
    return c, SX * (c / CELL)


def px(x, y):
    return np.stack([np.asarray(x, float) / TEX, 1 - np.asarray(y, float) / TEX], -1)


# ---- 裙身 --------------------------------------------------------------------------------------------
ROWS = np.array([-.018, .055, .135, .218, .305, .395, .485, .580, .680, .785, .895, .988, 1.0])


def body_grid(C, G, st):
    """裙身 ROWS 行。返回 [(P, UV, T)]，每半圈一张。"""
    n = st.pleats
    wide, sx = cell(st)
    zs = st.at(ROWS)
    ys = (zs[0] - zs) / (zs[0] - st.hem) * OUT_H
    out = []
    for h in range(2):
        ks = range(h * n // 2, (h + 1) * n // 2)
        P, U, T = [], [], []
        x = np.concatenate([X0 + wide * m + sx for m in range(len(ks))] + [[X0 + wide * len(ks)]])
        for f, z, y in zip(ROWS, zs, ys):
            t, d, s = (np.concatenate(q) for q in zip(*[G.section(k, f) for k in ks]))
            t2, d2, s2 = G.section(ks[-1] + 1, f)                            # 收尾：下一道的折线
            t, d, s = np.append(t, t2[0]), np.append(d, d2[0]), np.append(s, s2[0])
            if f < 0:                                                        # 藏在腰头里的一圈：几层布并到一处，不留缝
                j = np.arange(len(t)) % NC
                t, d = np.where(j == 0, t + st.lap[0] / n, np.where(j == NC - 1, np.roll(t, 1), t)), np.full(len(t), .0006)
            p = C.at(t, z, d)
            p[:, 2] += lift(st, s, f)
            P.append(p), U.append(px(x, np.full(len(x), h * ROW_H + 2 + y))), T.append(t)
        out.append((np.array(P), np.array(U), np.array(T)))
    return out


SOLE = .945                                                                  # 封边上沿的高度（裙长比例）


def sole(C, G, st, first):
    """下摆的封边，像鞋底一样：每道折起来的几层之间补平，再从褶的里侧斜着接到里子上，从下往上看不到褶的背面。
    不往回翻一层贴边，弯起来就没有东西会从面子里戳出来。first(k) 是第 k 道褶下沿第一个点的编号。返回 (V, F, UV, t)。"""
    n, wide, sx = st.pleats, *cell(st)
    V, F, U, T = [], [], [], []
    base, x = first(n), np.append(sx[:4], wide + sx[0])
    for k in range(n):
        t = mix(G.section(k, 1.0)[0][0], G.section(k + 1, 1.0)[0][0], np.array([0, .30, .60, .90, 1.0]))
        h, q = divmod(k, n // 2)
        V.append(C.at(t, float(st.at(SOLE)), under(C, G, st, SOLE) - .0010)), T.append(t)
        U.append(px(X0 + wide * q + x, np.full(5, h * ROW_H + 2 + OUT_H + 40)))
        e, r = [first(k) + j for j in (0, 1, 2, 3, NC)], range(base + 5 * k, base + 5 * k + 5)
        F += [[e[j], r[j], r[j + 1], e[j + 1]] for j in range(4)]
        F += [[e[3], e[4], first(k) + 6, first(k) + 4], [first(k) + 4, first(k) + 6, first(k) + 5]]
    return np.concatenate(V), F, np.concatenate(U), np.concatenate(T)


def grid_faces(m, n):
    return [[i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1] for i in range(m - 1) for j in range(n - 1)]


def waistband(C, st, cols=48):
    """腰头：上下都收进去，拉链那里前片搭在后片上。"""
    z0, z1 = st.waist
    prof = [(.0002, z0 + .0012), (.0016, z0 - .0008), (.0024, z0 + .0006), (.0024, z1 - .0016), (.0016, z1), (-st.ease * .5, z1 - .0003), (.0014 - st.ease, z1 - .0040)]
    t0 = G_edge(st, st.zip_at)
    t = t0 + np.linspace(0, 1, cols + 1)
    tab = .0013 * ramp(np.linspace(0, 1, cols + 1), 1 - .055, 1 - .030)
    t, tab = np.append(t, t[-1]), np.append(tab, 0)
    t[-2] += .0004
    P, U = [], []
    L = np.concatenate([[0], np.cumsum([np.hypot(prof[i + 1][0] - prof[i][0], prof[i + 1][1] - prof[i][1]) for i in range(len(prof) - 1)])])
    for (o, z), l in zip(prof, L):
        P.append(C.at(t, z, -(o + tab * (o > .001))))
        U.append(px(np.append(np.linspace(6, TEX - 10, cols + 1), TEX - 5), np.full(cols + 2, WAIST_Y + 4 + (L[-1] - l) / L[-1] * (WAIST_H - 8))))
    P, U = np.array(P)[::-1], np.array(U)[::-1]                         # 从上往下排，面和裙身同向
    return P.reshape(-1, 3), grid_faces(len(prof), cols + 2), U.reshape(-1, 2)


def G_edge(st, k):
    return k / st.pleats


def under(C, G, st, f):
    """里子离裙面多远：比最深的褶再深一点，靠下摆多留 2 毫米。"""
    return mix(*st.depth, float(G.open(f))) * (1 + st.uneven * .8) + st.cloth + .0038 + .0020 * float(ramp(f, .70, .95))


def lining(b, C, G, st, cols=48):
    """里子：贴着褶里面的一层光面，上沿收进安全裤，从下往上看不到褶的背面。返回 (V, F, UV, t, z)。"""
    f = [.960, *ROWS[-3:4:-1]]                                           # 和裙身同高的圈，弯起来才不会从褶里戳出来
    t = np.linspace(0, 1, cols + 1)
    P = []
    for q in f:
        z = float(st.at(q))
        w, yf, yb, y0 = b._t(z * 100) * .01
        gap = np.abs(C.axes(z) - [w, y0 - yf, y0 + yb]).min() - slim(z)      # 离安全裤多远，别压进去
        P.append(C.at(t, z, min(under(C, G, st, q), gap - .0030)))
    z = st.lining_top
    q, y0 = C.at(t, z), b._t(z * 100)[3] * .01
    P.append(b.torso_at(np.arctan2(q[:, 0], y0 - q[:, 1]), np.full(cols + 1, z), slim(z) - .0040))
    n = len(P)
    U = [px(np.linspace(6, TEX - 6, cols + 1), np.full(cols + 1, IN_Y + IN_H - 6 - i / (n - 1) * (IN_H - 12))) for i in range(n)]
    z = np.array(P)[..., 2]
    z[-1] = 9                                                            # 收口的一圈全归胯
    return np.array(P).reshape(-1, 3), grid_faces(n, cols + 1), np.array(U).reshape(-1, 2), np.tile(t, n), z.ravel()      # 从下往上排，法线朝里


def pull(C, st):
    """隐形拉链的水滴头：扁扁一片，藏在腰头下面折边后头的褶沟里，正面剪影上看不到它。"""
    t, z = G_edge(st, st.zip_at) + .0048, st.waist[0] - .0074
    c = C.at(np.array([t]), z, -.0002)[0]
    n = C.at(np.array([t]), z, -1.0002)[0] - c
    e = np.array([-n[1], n[0], 0])
    a = np.linspace(0, 2 * np.pi, 9)[:-1]
    r = np.where(np.cos(a) > .5, .56, 1.0)
    ring = np.stack([np.sin(a) * .0017 * r, np.cos(a) * .0052], -1)
    V, U = [], []
    for o, k, q in ((-.0012, 1.0, 1.24), (.0001, 1.0, 1.0), (.0004, .66, .66)):          # 往外多少、大小、贴图上的大小
        V.append(c + e * ring[:, :1] * k + np.array([0, 0, 1.0]) * ring[:, 1:] * k + n * o)
        U.append(px(1990 + 22 * q * np.sin(a), SHORT_Y + 42 - 30 * q * np.cos(a)))
    v, f = mesh.loft(V, closed=True, caps=(False, True))
    v = np.array(v)
    f = B.outward(v, f + [[7, 6, 5, 4], [7, 4, 3, 0], [0, 3, 2, 1]])[:-3]          # 贴着布的那面不要
    return v, f, np.concatenate([*U, px([1990], [SHORT_Y + 42])])


# ---- 安全裤 ------------------------------------------------------------------------------------------
def slim(z):
    """安全裤离身体多远：胯上往里收，反正看不见，省得裙子一往里摆就把它露出来。"""
    return float(np.interp(z, [.848, .880, .915, .950], [.0018, -.0080, -.0160, -.0200]))


def shorts(b, st, n=14, m=5, off=.0018):
    """平角安全裤，藏在裙子里的纯色光面。上面半圈腰身，接一条裆线合成一圈，再均匀过渡到裤口。"""
    L = legs.Leg(b, legs.Style())
    th = np.linspace(0, np.pi, n + 1)
    rows = [b.torso_at(th, np.full(n + 1, z), slim(z)) for z in (.950, .915, .880, .848)]
    f, k = rows[-1][0], rows[-1][-1]                                     # 前中、后中
    seam = np.array([[k[1], .848], [.0980, .828], [.0740, .808], [.0350, .7985], [-.0050, .7975], [-.0430, .8045], [-.0680, .822], [f[1], .848]])
    c = mesh.catmull(seam, m + 2)[1:-1]
    top = np.concatenate([rows[-1], np.column_stack([np.zeros(m), c])])
    w = np.radians(38)
    a = np.concatenate([np.linspace(-w, np.pi + w, n + 1), np.linspace(np.pi + w, 2 * np.pi - w, m + 2)[1:-1]])
    leg = lambda z, o: L.at(a, np.full(len(a), z), o)
    end = leg(st.shorts_hem, off + .0002)
    ring = [top, mix(top, end, .34), mix(top, end, .68), end]
    N = len(a)
    for _ in range(3):                                                   # 中间两圈抹匀，裆线只在中线上滑
        for i in (1, 2):
            q = (ring[i - 1] + ring[i + 1] + np.roll(ring[i], 1, 0) + np.roll(ring[i], -1, 0)) / 4
            ring[i] = mix(ring[i], q, .5)
    ring += [leg(st.shorts_hem - .0008, off - .0006), leg(st.shorts_hem + .0035, .0004)]
    V = np.concatenate([*rows[:-1], *ring])
    h = n + 1
    F = [[i * h + j, (i + 1) * h + j, (i + 1) * h + j + 1, i * h + j + 1] for i in range(3) for j in range(n)]
    o = 3 * h
    F += [[o + i * N + j, o + (i + 1) * N + j, o + (i + 1) * N + (j + 1) % N, o + i * N + (j + 1) % N] for i in range(len(ring) - 1) for j in range(N)]
    R = len(rows) - 1 + len(ring)
    y = lambda i: SHORT_Y + 6 + (SHORT_H - 14) * i / (R - 1)
    U = [px(8 + 90 * np.arange(h), np.full(h, y(i))) for i in range(3)] + [px(8 + 90 * np.arange(N), np.full(N, y(3 + i))) for i in range(len(ring))]
    # 每圈最后一格绕回第一列，另拆一列点出来，贴图才不会倒着拉过去
    V, U = [*V], [*np.concatenate(U)]
    for i in range(len(ring)):
        V.append(V[o + i * N]), U.append(px([8 + 90 * N], [y(3 + i)])[0])
    e = o + len(ring) * N
    for i in range(len(ring) - 1):
        g = F[3 * n + i * N + N - 1]
        g[2], g[3] = e + i + 1, e + i
    V, U = np.array(V), np.array(U)
    V[:, 0] = np.maximum(V[:, 0], 0)
    q, g = mesh.mirror_x(V, F)
    V, F = mesh.join([(V, F), (q, g)])
    return V, F, np.concatenate([U, U])


# ---- 法线 --------------------------------------------------------------------------------------------
def facets(C, st, N, fan=.4, tilt=8, keep=.35):
    """每道褶上下用一样的法线，左右只转 fan 成：两段明暗的交界就顺着褶走，不会斜着切过几道褶。
    折边那几列留 keep 成原来的法线，描边才能从折边往外长；下摆那圈往下偏，底边也描得到。N 是按形体算的法线，返回改过的。"""
    n, rows = st.pleats // 2 * NC + 1, len(ROWS)
    out = N.copy()
    zs = st.at(ROWS[3:])
    s = np.clip(SECT, 0, 1)
    for k in range(st.pleats):
        h, q = divmod(k, st.pleats // 2)
        ids = h * rows * n + np.arange(rows)[:, None] * n + q * NC + np.arange(NC)
        t = (k + .55 + fan * (s - .55)) / st.pleats
        e = np.mean([(C.at(t, z, -1.0) - C.at(t, z))[:, :2] for z in zs], 0)
        a = np.arctan2(e[:, 1], e[:, 0]) - np.radians(tilt)
        up = np.median(N[ids][2:-1, 2:5, 2])
        g = np.column_stack([np.cos(a) * np.sqrt(1 - up * up), np.sin(a) * np.sqrt(1 - up * up), np.full(NC, up)])
        m = np.repeat(g[None], rows, 0)
        m[-1, :, 2] -= .60
        fold = [0, NC - 2, NC - 1]
        m[:, fold] = m[:, fold] * (1 - keep) + N[ids][:, fold] * keep
        out[ids] = m / np.linalg.norm(m, axis=-1, keepdims=True)
    return out


# ---- 权重 --------------------------------------------------------------------------------------------
def thigh_share(t, z, st):
    """左、右大腿各带动几成。最多 st.thigh，正对大腿的地方最大，侧后渐小，前后正中归零（每个顶点只跟一条腿，加上链骨不超过四根）。
    髋关节以上不给，免得抬腿时往肚子里钻。"""
    t = np.asarray(t, float) % 1
    w = np.interp(np.minimum(t, 1 - t), [0, .042, .083, .125, .160, .20, .25, .32, .42, .46, .5], [0, .30, .68, .95, 1.0, .82, .60, .46, .46, .36, 0])
    w = w * st.thigh * ramp(z, *st.thigh_z)
    return np.where(t < .5, w, 0), np.where(t < .5, 0, w)


def chain_weights(t, z, st):
    """返回 {链号: {节号: w}} 和腰上那份。每个顶点最多三根链骨，加一根大腿骨刚好四根。"""
    t, z = np.asarray(t, float) % 1, np.asarray(z, float)
    u = t * CHAINS
    j0 = np.floor(u).astype(int) % CHAINS
    a = 1 - (u - np.floor(u))                                            # 归 j0 的那份
    z0, (z1, z2) = st.waist[0], st.at(st.joints)
    # 节方向的位置：0 全归腰，1 第一节，2 第二节，3 第三节
    q = ramp(z, z0 - .001, z0 - .030) + ramp(z, z1 + .034, z1 - .045) + ramp(z, z2 + .045, z2 - .045)
    lo = np.clip(np.floor(q), 0, 2).astype(int)
    b = 1 - (q - lo)                                                     # 归 lo 的那份
    W = np.zeros((len(t), CHAINS, 3))
    hips = np.where(lo == 0, b, 0.0)
    i = np.arange(len(t))
    j1 = (j0 + 1) % CHAINS
    m = np.minimum(a, b)                                                 # 两个方向的混合合成三份而不是四份
    for j, s, w in ((j0, lo, m), (j0, lo + 1, a - m), (j1, lo, b - m), (j1, lo + 1, 1 - np.maximum(a, b))):
        ok = s > 0
        W[i[ok], j[ok], s[ok] - 1] += np.where(lo == 0, np.where(j == j0, a, 1 - a) * (1 - b), w)[ok]
    return hips, W


def springs(C, t, z, st):
    """Part.springs 和 Part.bones。两者相加正好是 1。"""
    hips, W = chain_weights(t, z, st)
    L, R = thigh_share(t, z, st)
    keep = 1 - L - R
    bones = {"Hips": hips * keep, "LeftUpLeg": L, "RightUpLeg": R}
    zs = [st.waist[0], *st.at(st.joints), st.hem]
    out = []
    for j in range(CHAINS):
        pts = [tuple(float(v) for v in C.at(np.array([j / CHAINS]), q)[0]) for q in zs]
        c = abs(np.cos(2 * np.pi * j / CHAINS))
        r = st.radius[2] if c > .99 else mix(*st.radius[:2], ramp(c, .25, .6))
        feel = dict(st.feel, inner=round(float(mix(*st.inner, c ** 1.5)), 2), radius=round(float(r), 3))
        out.append(dict(name=f"skirt{j:02d}", parent="Hips", points=pts, w={i: W[:, j, i] * keep for i in range(3)}, feel=feel))
    return bones, out


# ---- 组装 --------------------------------------------------------------------------------------------
def build(b=None, st=None, **kw):
    """返回 [裙子, 安全裤]，材质键都是 "skirt"。kw 覆盖 Style 里的同名参数。"""
    b, st = b or B.Body(), st or Style(**kw)
    C, G = Cone(b, st), Folds(st)
    V, F, U, T, Z, K = [], [], [], [], [], []

    def add(v, f, uv, t=None, z=None, ink=1.0):
        o = sum(len(q) for q in V)
        V.append(v), U.append(uv), F.extend([[i + o for i in q] for q in f])
        T.append(np.zeros(len(v)) if t is None else t)
        Z.append(np.full(len(v), 9.0) if t is None else v[:, 2] if z is None else z)       # 9：全归胯
        K.append(np.broadcast_to(ink, len(v)))
        return o
    for P, uv, t in body_grid(C, G, st):
        m, n = P.shape[:2]
        k = np.ones((m, n))
        k[:, 0::NC], k[:, NC - 1::NC] = 0, .5                                # 藏起来的折线不描，免得描边从褶里露头
        add(P.reshape(-1, 3), grid_faces(m, n), uv.reshape(-1, 2), t.ravel(), ink=k.ravel())
    half = st.pleats // 2
    v, f, uv, t = sole(C, G, st, lambda k: 2 * m * n if k == st.pleats else k // half * m * n + (m - 1) * n + k % half * NC)
    V.append(v), U.append(uv), F.extend(f), T.append(t), Z.append(v[:, 2]), K.append(np.zeros(len(v)))
    v, f, uv, t, z = lining(b, C, G, st)
    add(v, f, uv, t, z, 0)
    v, f, uv = waistband(C, st)
    o = add(v, f, uv)
    add(*pull(C, st), ink=.6)
    band = slice(o + 3 * (len(v) // 7), o + 5 * (len(v) // 7))                # 腰头正面的上下两圈
    v = np.concatenate(V)
    N = facets(C, st, PT.normals(v, F))
    N[band] = N[band] * [1, 1, 0] + [0, 0, 1e-6]                             # 取水平，明暗交界是一条竖线
    N[band] /= np.linalg.norm(N[band], axis=1, keepdims=True)
    bones, sp = springs(C, np.concatenate(T), np.concatenate(Z), st)
    skirt = Part("skirt", v, F, "skirt", np.concatenate(U), .0011, "#1E1E30", bones=bones, springs=sp, thin=np.concatenate(K), normals=N)
    v, f, uv = shorts(b, st)
    return [skirt, Part("skirt_shorts", v, f, "skirt", uv, 0, bones=legs.hip_weights(v))]


# ---- 贴图 --------------------------------------------------------------------------------------------
def rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255


def paint(st, path, ss=2):
    """整张图集。先放大 ss 倍画，再缩小。"""
    top, hem = st.waist[0], st.hem
    zt = top - ROWS[0] * (top - hem)
    c = {k: rgb(getattr(st, k)) for k in ("main", "light", "dark", "deep", "edge", "line", "inside", "shorts", "pull")}
    img = np.empty((TEX * ss, TEX * ss, 3), np.float32)
    img[:] = c["dark"]
    G = Folds(st)
    g = np.random.default_rng(st.seed + 40)

    def lay(col, k, m):
        return col + (k - col) * np.clip(m, 0, 1)[..., None]
    half, (cw, _) = st.pleats // 2, cell(st)
    y, x = np.mgrid[0:ROW_H * ss, 0:cw * ss].astype(np.float32)
    x, y = (x + .5) / ss * (CELL / cw), (y + .5) / ss - 2
    H = (y / OUT_H * (zt - hem) - (zt - top)) * 100                      # 离腰头下沿多少厘米
    h = (OUT_H - y) / OUT_H * (zt - hem) * 100                           # 离下摆多少厘米
    f = H / 100 / (top - hem)
    o = G.open(np.clip(f, 0, 1)).astype(np.float32)
    p = (x - SX[1]) / (SX[-2] - SX[1])                                   # 褶面上：0 沟边，1 折边
    twill = np.sin((x * 1.0 + y) * 2 * np.pi / 4.0) * .5 + np.sin((y - x * .5) * 2 * np.pi / 2.7) * .2
    for k in range(st.pleats):
        r1, r2, r3 = g.uniform(-1, 1, 3)
        v = -.45 * np.exp(-np.clip(p, 0, 9) / .15) * (.35 + .65 * o) + .46 * ramp(p, .45, 1.0) - .06
        v = v - .50 * np.exp(-np.clip(H, 0, 99) / 1.3) + .16 * ramp(f, .15, .55) - .22 * ramp(h, 2.4, 0)
        v = v * (1 + .10 * r3)
        col = c["main"] + (c["light"] - c["main"]) * np.clip(v, 0, 1)[..., None] + (c["dark"] - c["main"]) * np.clip(-v, 0, 1)[..., None]
        # 折边在褶面上投的影子：上尖下宽，边是硬的
        wide = st.cast[0] + st.cast[1] * o ** 1.2 * (1 + .35 * r1)
        soft = .012
        core = ramp(p, wide * .95, wide * .35)[..., None]
        col = lay(col, mix(c["dark"] * .90, c["deep"], .60 * core), ramp(p, wide + soft, wide - soft) * .95)
        # 压线：离折边 3 毫米，缝到胯
        end = 7.4 + .5 * r2
        w = mix(2.8, 4.2, f)                                             # 褶面这一高度实际多宽（厘米）
        s = np.abs((1 - p) * w - .32)
        dash = ramp(np.abs((H * 1.0) % .34 - .17), .150, .125)
        st_ = ramp(s, .055, .02) * ramp(H, end, end - 4.5) * (H > 0)
        col = lay(col, c["dark"] * .82, st_ * .55 * dash)
        col = lay(col, c["edge"], ramp(np.abs((1 - p) * w - .255), .035, .01) * ramp(H, end, end - 4.5) * (H > 0) * .20 * dash)
        # 折边一线亮色
        col = lay(col, c["edge"], ramp(p, .955, .972) * ramp(p, 1.0, .985) * (.28 + .47 * o))
        # 腰头底下一道实线
        col = lay(col, c["deep"], ramp(H, .24, .16))
        # 褶沟和折回去的背面
        gv = ramp(x, SX[1] - 1.0, SX[1] + .4) * ramp(x, SX[-2] + 1.6, SX[-2] - .2)
        deep = c["deep"] * (.86 + .28 * ramp(x, 0, SX[1]))[..., None]
        col = col * gv[..., None] + deep * (1 - gv[..., None])
        # 下摆缉线
        col = lay(col, c["dark"] * .9, ramp(np.abs(h - .95), .05, .02) * .45 * gv)
        # 两条线：斜度只跟下摆的一半，褶和褶之间错得少，远看还是连着的两条
        hl = h + 50 * st.slant * (.70 - np.interp(x, SX, SECT)).astype(np.float32)
        if st.between:
            q = rgb(st.between)
            m = ramp(hl, st.lines[0][1] * 100 - .02, st.lines[0][1] * 100 + .02) * ramp(hl, st.lines[-1][0] * 100 + .02, st.lines[-1][0] * 100 - .02)
            col = lay(col, lay(np.broadcast_to(q, col.shape), q * .72, ramp(p, wide + soft, wide - soft)), m * gv)
        for a, b_ in st.lines:
            a, b_ = a * 100, b_ * 100
            m = ramp(hl, a - .018, a + .018) * ramp(hl, b_ + .018, b_ - .018)
            rim = ramp(hl, a - .085, a - .03) * ramp(hl, b_ + .085, b_ + .03) - m
            col = lay(col, c["deep"], np.clip(rim, 0, 1) * .55 * gv)
            lit = c["line"] * (.985 + .05 * np.clip(v, -1, .4))[..., None]
            hue = c["line"] / c["line"].max()                            # 影子里的线往自己的色相上加深，换别的颜色也不发灰
            lit = lay(lit, c["line"] * hue ** 1.1 * .83, ramp(p, wide + soft, wide - soft))
            dim = c["line"] * hue ** 1.3 * .55
            col = lay(col, lit * gv[..., None] + dim * (1 - gv[..., None]), m)
        col = col * (1 + .016 * twill * gv)[..., None]
        # 翻进去的下摆
        inn = ramp(y, OUT_H + 1.0, OUT_H + 3.0)
        col = lay(col, c["inside"] * (1.10 + .10 * ramp(y, OUT_H + 70, OUT_H))[..., None], inn)
        X = (X0 + cw * (k % half)) * ss
        Y = (k // half) * ROW_H * ss
        img[Y:Y + ROW_H * ss, X:X + cw * ss] = col
        if k % half == 0:
            img[Y:Y + ROW_H * ss, :X] = col[:, :1]
        if k % half == half - 1:
            img[Y:Y + ROW_H * ss, X + cw * ss:] = col[:, -1:]
    # 腰头
    y, x = np.mgrid[0:WAIST_H * ss, 0:TEX * ss].astype(np.float32)
    x, y = (x + .5) / ss / TEX, (y + .5) / ss / WAIST_H
    up, dn = .27, .93                                                    # 正面在图里的上下沿
    e = (y - up) / (dn - up)
    v = -.75 * ramp(e, .20, 0) + .35 * ramp(e, .20, .5) - .30 * ramp(e, .75, 1.0)
    col = c["main"] + (c["light"] - c["main"]) * np.clip(v, 0, 1)[..., None] + (c["dark"] - c["main"]) * np.clip(-v, 0, 1)[..., None]
    um = x * 73.0                                                        # 周长约 73 厘米
    for q in (.105, .895):
        dash = ramp(np.abs(um % .34 - .17), .150, .125)
        col = lay(col, c["dark"] * .85, ramp(np.abs(e - q), .020, .008) * (.30 + .5 * dash))
    col = lay(col, c["edge"], ramp(np.abs(e - .015), .022, .006) * .55)
    col = lay(col, c["deep"], ramp(e, 1.0, 1.03) + ramp(e, -.03, -.06))
    col = lay(col, c["deep"], ramp(np.abs(um - 72.2), .05, .02) * (e > 0) * .7)
    tw = np.sin((x * TEX + y * WAIST_H) * 2 * np.pi / 4.0) * .5
    col = col * (1 + .016 * tw)[..., None]
    img[WAIST_Y * ss:(WAIST_Y + WAIST_H) * ss] = col
    # 里子：越往上越暗；安全裤：纯色，裤口一道缉线
    y = (np.arange(IN_H * ss, dtype=np.float32) + .5) / ss / IN_H
    img[IN_Y * ss:(IN_Y + IN_H) * ss] = (c["inside"] * mix(.80, 1.08, ramp(y, .1, .95))[:, None])[:, None]
    y = (np.arange(SHORT_H * ss, dtype=np.float32) + .5) / ss / SHORT_H
    col = c["shorts"] * mix(.92, 1.05, ramp(y, .3, .9))[:, None]
    col = col + (c["inside"] * 1.12 - col) * (ramp(np.abs(y - .895), .022, .008) * .8)[:, None]
    img[SHORT_Y * ss:(SHORT_Y + SHORT_H) * ss] = col[:, None]
    y, x = np.mgrid[0:SHORT_H * ss, 0:(TEX - 1950) * ss].astype(np.float32)
    x, y = (x + .5) / ss + 1950 - 1990, (y + .5) / ss - 42
    col = c["pull"] * (.80 + .35 * ramp(-x - y * .4, -16, 16))[..., None]
    img[SHORT_Y * ss:(SHORT_Y + SHORT_H) * ss, 1950 * ss:] = col
    im = Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype("uint8"), "RGB")
    im.resize((TEX, TEX), Image.LANCZOS).save(path)
    return path


def mats(texdir, st=None, **kw):
    st = st or Style(**kw)
    os.makedirs(texdir, exist_ok=True)
    return {"skirt": Mat("#FFFFFF", st.shade, paint(st, os.path.join(texdir, "skirt.png")), kind="cloth")}
