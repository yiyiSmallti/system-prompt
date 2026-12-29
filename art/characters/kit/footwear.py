"""配角和路人的鞋袜。WEAR[id] 是每个人的鞋，SOCKS[id] 是每个人的袜子（或光脚、丝袜）。

    w = closet.outfit(footwear=footwear.wear("nurse"), ...)      # 鞋和腿一起出，不用再写 legs={}
    w = closet.outfit(footwear=dict(st=footwear.WEAR["nurse"]))   # 只要鞋

一只鞋 = 一整张鞋面（从大底一列列翻过脚背到鞋口，没有接缝）+ 领口里子 + 大底和跟 + 鞋带、鞋舌、搭带、扣子这些贴在鞋面上的小件。
内部是厘米、左脚局部坐标，和 shoes.py 一样：u 正数朝脚外侧，y 负数朝脚尖，z 朝上；出口处才换成米、镜像出右脚。
乐福鞋和运动鞋直接用 shoes.py 的，只换色、减面、加图案。
"""
import os
from dataclasses import dataclass, field, replace

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.spatial import cKDTree

import body
import legs
import mesh
import parts
import shoes
from parts import Mat, Part
from shoes import along, arc, crease, dense, grid2, ladder, lay, leaf, line, mix, near, ramp, rgb, soft, stitch, unit


# ---- 颜色 -------------------------------------------------------------------------------------------
def hexa(c):
    return "#%02X%02X%02X" % tuple(np.round(np.clip(c, 0, 1) * 255).astype(int))


def deep(h, k=1.0):
    """同色系更深、偏冷偏紫：浅色只压一点，深色压得多。"""
    c = rgb(h)
    lum = float(c @ [.3, .6, .1])
    f = mix(.52, .82, lum ** .8)
    return hexa(mix(c, mix(c * f, np.array([.30, .24, .46]) * (.35 + .95 * lum), .22), k))


def lift(h, k):
    return hexa(mix(rgb(h), np.array([.97, .96, 1.0]), k))


def inked(h):
    """缝和边的线：深色鞋近黑，浅色鞋是灰紫。"""
    c = rgb(h)
    lum = float(c @ [.3, .6, .1])
    return hexa(mix(c * .30, np.array([.46, .43, .56]) * c ** .3, ramp(lum, .35, .95)))


@dataclass(frozen=True)
class Style:
    """尺寸全是厘米，按母版（1.62 米）的脚。"""
    kind: str = "oxford"                      # 材质键 footwear_<kind>；loafer、sneaker 走 shoes.py
    # 鞋楦
    wide: float = 1.04                        # 整只横向缩放
    point: float = 0.0                        # 鞋头收尖多少，负数更圆更宽
    ridge: tuple = ((-16.0, 3.7), (-15.6, 4.7), (-14.7, 5.4), (-12.6, 5.95), (-10.2, 6.45), (-8.3, 7.1), (-6.9, 7.85), (-5.6, 8.8),
                    (-4.4, 9.9), (-3.4, 11.1), (-2.7, 12.6), (-2.4, 14.5))           # 脚背正中 (y, z)
    back: tuple = ((3.4, 7.05), (4.6, 7.22), (6.2, 7.08), (8.2, 6.85), (10, 6.8), (13, 6.75))      # 后跟正中 (z, y)
    crown: tuple = (2.4, 2.0)                 # 横截面多方
    shaft: tuple = ((8, .45, .45, .4), (14, .45, .45, .45))      # 脚踝以上比腿松多少 (z, 两侧, 前, 后)
    turn: tuple = (8.0, 12.5)                 # 从脚的截面过渡到小腿截面的高度
    # 鞋口
    rim: tuple = ((-4.8, 9.6), (-3, 8.6), (-1, 7.9), (1.5, 7.8), (4.5, 8.4), (7, 9.2))             # 侧面看的鞋口线 (y, z)，从脚背到后跟
    throat: tuple = (-4.8, .06)               # 鞋口最前端的 y，和俯视时往后弯多少（u² 的系数）；靴筒给空
    open: float = 0.0                         # 大于 0 是敞后跟：鞋面从圈长的这个比例才开始
    collar: str = "turn"                      # turn 折边 / bind 滚边 / puff 海绵 / roll 雨靴的圈
    # 大底
    top: tuple = ((-17, 2.0), (-15, 1.85), (-11, 1.82), (-6.5, 1.95), (-1.5, 2.6), (4, 3.05), (7.5, 3.15))     # 台面 (y, z)
    low: tuple = ((-17, .3), (-15.5, .12), (-13.5, .02), (-9, 0), (-6.5, .1), (-4, .45), (-1.5, .95), (1, 1.3), (4, 1.4), (7.5, 1.45))
    ledge: tuple = (.50, .46, .42)            # 大底比鞋帮宽出多少：脚尖、中段、脚跟
    sole: str = "welt"                        # welt 皮鞋底 / cup 胶边 / lug 齿底 / slab 平板 / wood 木底
    lugs: int = 0                             # 每侧几个齿
    notch: float = .92                        # 齿缝多深
    heel: tuple = (1.0, .5, .3)               # 跟：前脸的 y、往前斜、凹；空就是平底
    # 小件
    laces: tuple = ()                         # (最下一排离鞋尖的弧长, 最上一排比鞋口低多少, 排数, 下宽, 上宽, 是否交叉, 是否打结, 带宽)
    tongue: tuple = ()                        # (起点比鞋口低多少, 高出鞋口多少, 半宽, 厚)
    straps: tuple = ()                        # 见 Strap
    studs: int = 0                            # 沿大底上沿一圈铜钉，每侧几颗
    # 画法
    paint: str = "leather"                    # leather / canvas / cloth / rubber / wood
    lines: tuple = ()                         # 见 Line
    eyelet: str = None
    gloss: float = 1.0
    scuff: float = 0.0
    fox: float = 0.0                          # 胶边上画几道线
    outsole: float = 0.0                      # 底边多高一条是外底的颜色
    perf: bool = False                        # 鞋头一片透气孔
    flower: bool = False
    zipper: float = None                      # 外侧拉链在哪个 y
    # 颜色
    base: str = "#2B2930"
    cap: str = "#F6F4F6"                      # 鞋头片、包头
    trim: str = "#4A4038"                     # 另一种皮、滚边
    lace: str = "#5F5D69"
    thread: str = None
    solec: str = "#2A2628"
    tread: str = "#211E20"
    heelc: str = None                         # 跟的颜色和大底不一样时给（包皮的跟，只有底上一条是外底的颜色）
    lining: str = "#3A343A"
    insole: str = "#5A4E4A"
    metal: str = "#C9A45C"
    stripe: str = "#4A4850"                   # 胶边的线、运动鞋侧面的条
    ink: str = None
    shade: str = "#D3CBDC"
    # 蒙皮、面数
    leg: float = .2                           # 脚踝以上跟小腿几成，靴子给 1
    early: float = .35
    cols: int = 38
    rows: int = 7
    side: int = 20
    worn: float = 0.0                         # 后跟外侧磨掉多少
    size: int = 1024


@dataclass(frozen=True)
class Strap:
    """一条搭带。on="over" 横跨脚背：at 是离鞋尖的弧长，span 是左右伸到哪；on="ring" 绕脚跟：path 是 (圈长比例, 高度)。"""
    on: str = "over"
    at: float = 12.0
    span: tuple = (-6, 6)
    skew: float = 0.0                         # 外侧比内侧靠后多少
    path: tuple = ()
    w: float = 1.4
    thick: float = .22
    color: str = "base"
    buckle: float = None                      # 扣子在 0–1 的哪里
    n: int = 12
    lift: float = 0.0
    round: float = .35                        # 两头收圆


@dataclass(frozen=True)
class Line:
    """画在鞋面上的一道缝。on：cap (u, y) 俯视；side (y, z) 侧视；lt (|t|, 弧长) 脚背；heel (|u|, z) 背视。
    sew 是针脚离缝多远（正数在行进方向左边；cap 是朝鞋尖那边），fill 给颜色字段名就把左边那片填上。"""
    on: str
    pts: tuple
    sew: tuple = (.24,)
    fill: str = None
    face: int = 0                             # 1 只画外侧，-1 只画内侧
    w: float = .085
    loop: bool = False


# ---- 鞋面的曲面 -------------------------------------------------------------------------------------
OUT = shoes.inset(shoes.OUT, .10)
LV = .14                                                                        # 高度方向的取样间隔


class Form:
    """at(a, h, off)：a 绕鞋一圈（0 后跟正中，.25 外侧，.5 脚背正中，.75 内侧），h 是高度。over(l, t, off)：离鞋尖的弧长、离脊线的横向弧长。"""

    def __init__(self, st):
        self.st = st
        out = OUT.copy()
        k = ramp(-out[:, 1], 9.5, 17)
        out[:, 0] = mix(out[:, 0], (out[:, 0] + .25) * (1 - st.point) - .25, k)
        out[:, 1] -= .5 * st.point * k
        self.L = L = shoes.Last(shoes.Shape(out=out, top=np.array(st.top, float), low=np.array(st.low, float), ledge=st.ledge))
        a = np.linspace(0, 1, 6001)
        q = L.outline(a, L.ledge(L.o(a)[:, 1]))
        tip, tail = np.argmin(q[:, 1]), 0
        lat, med = q[:tip + 1][::-1], q[tip:]
        self.y0, self.y1 = q[tip, 1], q[tail, 1]
        U = lambda s: (lambda y: np.interp(y, s[:, 1], s[:, 0]))
        lat, med = (s[np.argsort(s[:, 1], kind="stable")] for s in (lat, med))
        self.ul, self.um = U(lat), U(med)
        self.zt = lambda y: L.zt(np.clip(y, st.top[0][0], st.top[-1][0]))
        self.h0 = float(self.zt(self.y0))
        self.h1 = max([z + 3.4 for _, z in st.rim] + [z + 1.6 for k in st.straps for _, z in k.path])
        self._levels()
        self._rim()
        self._hoops()

    # 一圈圈水平截面：低处是脚的截面，过了脚踝换成小腿的截面
    def _levels(self):
        st, h0 = self.st, self.h0
        R = np.array(st.ridge, float)
        zz = np.concatenate([[h0, h0 + .5 * (R[0, 1] - h0)], R[:, 1], [R[-1, 1] + 40]])
        yy = np.concatenate([[self.y0, self.y0 - .02 + .25 * max(R[0, 0] - self.y0, 0)], R[:, 0], [R[-1, 0] + 3]])
        yy = np.maximum.accumulate(yy + np.arange(len(yy)) * 1e-4)
        YF = PchipInterpolator(zz, yy)
        zd = np.linspace(h0, zz[-1], 6000)
        yd = YF(zd)
        ZR = lambda y: np.interp(y, yd, zd)
        B = np.array(st.back, float)
        YB = lambda h: np.interp(h, np.concatenate([[h0 + .6], B[:, 0]]), np.concatenate([[self.y1], B[:, 1] + self.y1 - 7.05]))
        self.h = np.arange(h0, self.h1 + LV, LV)
        self.a = np.linspace(0, 1, 321)
        e, (p, q) = .5 - .5 * np.cos(np.pi * np.linspace(0, 1, 161)), st.crown
        leg = legs.Leg(body.Body(), legs.Style())
        th = np.linspace(np.pi, 0, 161)
        low = np.array([[6, 3.0, -8.1, 6.6], [8, 3.0, -5.3, 6.6], [10, 3.05, -3.0, 6.5], [12, 3.12, -1.8, 6.35]])
        G = np.zeros((len(self.a), len(self.h), 3))
        T = np.array(st.shaft, float)
        zs = np.arange(14, 42, 1.0)
        S = [leg.at(np.linspace(0, 2 * np.pi, 73)[:-1], np.full(72, z * .01)) * 100 - [8.5, 0, 0] for z in zs]
        tab = np.concatenate([np.column_stack([low, np.zeros(4)]), [[z, np.ptp(s[:, 0]) / 2, s[:, 1].min(), s[:, 1].max(), (s[:, 0].min() + s[:, 0].max()) / 2] for z, s in zip(zs, S)]])
        tab = PchipInterpolator(tab[:, 0], tab[:, 1:])
        for i, h in enumerate(self.h):
            yf, yb = float(YF(h)), float(YB(h))
            y = yb + (yf - yb) * e
            yh = np.clip(y + (self.y1 - yb) * ramp(y, 1.0, max(yb, 1.1)), self.y0, self.y1)
            z = h + (self.zt(y) - h0) * np.clip(1 - (h - h0) / 4.5, 0, 1)
            base = self.zt(y)
            tau = np.clip((z - base) / np.maximum(ZR(y) - base, .05), 0, 1)
            if h > h0 + .3:
                tau = np.clip(tau / max(tau[-1], .5), 0, 1)
            g = (1 - tau ** p) ** (1 / q) * (1 + .05 * np.exp(-((h - h0 - 1.3) / 1.2) ** 2) * ramp(h, h0, h0 + 1))
            ul, um = self.ul(yh), self.um(yh)
            m, w = (ul + um) / 2, (ul - um) / 2 * g
            foot = [np.column_stack([m + s * w, y, z]) for s in (1, -1)]
            k = float(ramp(h, *st.turn))
            if k > 0:
                hw, f, b, cx = tab(np.clip(h, 6, 41))
                es, ef, eb = (np.interp(h, T[:, 0], T[:, j]) for j in (1, 2, 3))
                hw, f, b = hw + es, f - ef, b + eb
                calf = [np.column_stack([cx + s * hw * np.sin(th), (f + b) / 2 - (b - f) / 2 * np.cos(th), np.full(161, h)]) for s in (1, -1)]
            half = []
            for j in (0, 1):
                fr = np.linspace(0, 1, 161)
                P = self._even(foot[j], fr)
                half.append(P if k <= 0 else mix(P, self._even(calf[j], fr), k))
            G[:, i] = np.concatenate([half[0], half[1][-2::-1]])
        loop = np.concatenate([G[:-1], G[:-1], G[:-1]])
        for d in range(3):
            loop[..., d] = gaussian_filter(loop[..., d], (1.6, 1.3), mode="nearest")
        if self.h1 > 20:                                                         # 靴筒要顺：腿的弧度抹平，脚腕那里不留折角
            k = ramp(self.h, 9, 15)[None, :, None]
            loop = mix(loop, gaussian_filter(loop, (0, 22, 0), mode="nearest"), k)
        n = len(self.a) - 1
        keep = G[:, 0].copy()
        G = np.concatenate([loop[n:2 * n], loop[n:n + 1]])
        G[:, 0] = keep
        self.G = G
        da = np.concatenate([G[1:], G[1:2]]) - np.concatenate([G[-2:-1], G[:-1]])
        N = unit(np.cross(np.gradient(G, axis=1), da))
        self.N = -N if N[80, 5, 0] < 0 else N
        self.s = arc(G)                                                          # 每列从大底往上的弧长

    @staticmethod
    def _even(p, fr):
        s = arc(p)
        return np.column_stack([np.interp(fr * s[-1], s, p[:, d]) for d in range(3)])

    def _pick(self, Q, a, h):
        a, h = np.broadcast_arrays(np.asarray(a, float), np.asarray(h, float))
        c = [(a % 1) * (len(self.a) - 1), (h - self.h0) / LV]
        if Q.ndim == 2:
            return map_coordinates(Q, c, order=1, mode="nearest")
        return np.stack([map_coordinates(Q[..., d], c, order=1, mode="nearest") for d in range(Q.shape[-1])], -1)

    def at(self, a, h, off=0.0):
        return self._pick(self.G, a, h) + unit(self._pick(self.N, a, h)) * np.asarray(off, float)[..., None]

    def run(self, a, s, off=0.0):
        """沿一列走弧长 s。a (m,)，s、off (m, n)。返回 (点, 高度)。"""
        a, s = np.asarray(a, float), np.asarray(s, float)
        tab = self._pick(self.s, a[:, None], self.h[None])
        h = np.stack([np.interp(s[i], tab[i], self.h) for i in range(len(a))])
        return self.at(a[:, None], h, off), h

    def _rim(self):
        """每一列爬到鞋口为止：侧面看碰到鞋口线，或者往后翻过了鞋口最前端。"""
        r, G = np.array(self.st.rim, float), self.G
        T = PchipInterpolator(r[:, 0], r[:, 1])(np.clip(G[..., 1], r[0, 0], r[-1, 0]))
        g = G[..., 2] - T
        if self.st.throat:
            y, k = self.st.throat
            g = np.minimum(g, (G[..., 1] - y - k * G[..., 0] ** 2) * 1.0)
            g = np.where(G[..., 1] > 2, G[..., 2] - T, g)
        i = np.argmax(g >= 0, 1)
        i = np.where((g >= 0).any(1), i, G.shape[1] - 1)
        j = np.arange(len(G))
        u = np.where(i > 0, -g[j, np.maximum(i - 1, 0)] / np.where(i > 0, g[j, i] - g[j, np.maximum(i - 1, 0)], 1), 0)
        h = self.h[np.maximum(i - 1, 0)] + np.clip(u, 0, 1) * LV * (i > 0)
        n = len(h) - 1
        h = gaussian_filter(np.concatenate([h[:-1], h[:-1], h]), 6.0 if self.st.open else 3.0)[n:2 * n + 1]
        self.top = h
        self.l1 = float(np.interp(h[n // 2], self.h, self.s[n // 2]))            # 鞋口最前端离鞋尖的弧长

    def rim(self, a):
        """鞋口的高度（圈的高度，不是弧长）。"""
        return np.interp(np.asarray(a, float) % 1, self.a, self.top)

    def _hoops(self):
        """垂直于脚背走向的一圈圈截面，鞋带、搭带、鞋舌都贴着它。"""
        c = (len(self.a) - 1) // 2
        rg, l = self.G[c], self.s[c]
        self.ls, self.ts = np.linspace(2.0, l[-1] - .3, 140), np.linspace(-9.5, 9.5, 191)
        T = unit(np.column_stack([np.zeros(len(l)), gaussian_filter(np.gradient(rg[:, 1]), 4), gaussian_filter(np.gradient(rg[:, 2]), 4)]))
        pick = lambda Q, x: np.array([np.interp(x, l, Q[:, d]) for d in range(3)])
        w = slice(c - 118, c + 119)
        G = self.G[w]
        H = np.zeros((len(self.ls), len(self.ts), 3))
        for i, x in enumerate(self.ls):
            R, t = pick(rg, x), unit(pick(T, x))
            f = (G - R) @ t
            k = np.argmax(f > 0, 1)
            k = np.where(f.max(1) <= 0, G.shape[1] - 1, k)
            j = np.arange(len(G))
            u = np.where(k > 0, f[j, k] / np.where(k > 0, f[j, k] - f[j, k - 1], 1), 0)[:, None]
            q = G[j, k] * (1 - u) + G[j, np.maximum(k - 1, 0)] * u
            s = arc(q)
            o = np.interp(0, np.arange(len(q)) - 118, s)
            for d in range(3):
                H[i, :, d] = np.interp(self.ts, (o - s)[::-1], q[::-1, d])       # t 正数在外侧
            H[i, :, 2] -= np.maximum(self.ts - o, 0) + np.maximum(o - s[-1] - self.ts, 0)      # 过了大底就顺着往下延
        for d in range(3):
            H[..., d] = gaussian_filter(H[..., d], (1.5, 2), mode="nearest")
        self.H = H
        M = unit(np.cross(np.gradient(H, axis=1), np.gradient(H, axis=0)))
        self.M = M * np.sign(M[40, 95, 2])
        self.Tl, self.Tt = np.gradient(H, self.ls, axis=0), np.gradient(H, self.ts, axis=1)

    def over(self, l, t, off=0.0):
        l, t, off = np.broadcast_arrays(np.asarray(l, float), np.asarray(t, float), np.asarray(off, float))
        c = [(l - self.ls[0]) / (self.ls[1] - self.ls[0]), (t - self.ts[0]) / (self.ts[1] - self.ts[0])]
        f = lambda Q: np.stack([map_coordinates(Q[..., d], c, order=1, mode="nearest") for d in range(3)], -1)
        return f(self.H) + unit(f(self.M)) * off[..., None]

    def ridge_at(self, y):
        """脚背正中走到 y 处的弧长。"""
        c = (len(self.a) - 1) // 2
        return float(np.interp(y, np.maximum.accumulate(self.G[c][:, 1]), self.s[c]))


# ---- 零件袋 -----------------------------------------------------------------------------------------
class Bag(shoes.Bag):
    def pack(self, gap=.35, width=40.0):
        """同 shoes.Bag.pack，但图集的长宽比按装了多少定：1:1 或 2:1。"""
        box, rows, at = {}, [], {}
        for q in self.items:
            a, b = box.get(q["chart"], (np.inf, -np.inf))
            box[q["chart"]] = np.minimum(a, q["xy"].min(0)), np.maximum(b, q["xy"].max(0))
        for k, (a, b) in sorted(box.items(), key=lambda t: t[1][0][1] - t[1][1][1]):
            w, h = b - a + gap
            row = next((r for r in rows if r[0] + w <= width + gap / 2 and h <= r[2] + 1e-6), None)
            if not row:
                rows.append(row := [gap / 2, sum(r[2] for r in rows) + gap / 2, h])
            at[k] = np.array(row[:2]) - a
            row[0] += w
        W, H = max(r[0] for r in rows) - gap / 2, rows[-1][1] + rows[-1][2] - gap / 2
        W, H = W + gap, H + gap
        tall = 1.0 if H > .62 * W else .5
        self.sheet_size = (max(W, H / tall), max(W, H / tall) * tall)
        for q in self.items:
            q["xy"] = q["xy"] + at[q["chart"]]
        return self


COLLAR = {   # (离鞋口, 往外)，第一行和鞋面最后一行共点；最后几行是里子
    "turn": ((.42, 0), (.38, .07), (.06, .08), (-.05, -.04), (.10, -.24), (1.0, -.32)),
    "bind": ((.40, 0), (.36, .09), (.10, .12), (-.06, .0), (.08, -.22), (1.0, -.30)),
    "puff": ((1.15, 0), (1.05, .16), (.42, .26), (-.06, .02), (.10, -.32), (1.0, -.40)),
    "roll": ((.85, 0), (.80, .16), (.12, .18), (-.04, .05), (.05, -.14), (1.2, -.22)),
}


def shell(F, B, st):
    """鞋面、领口、里子、鞋垫。"""
    d = F.at(F.a, F.h0 + 1.0)
    m = F.at(F.a, np.minimum(F.rim(F.a), 7.0))
    e = dense(d, 4.0) / dense(d, 4.0)[-1] * .7 + arc(m) / arc(m)[-1] * .3
    if st.open:
        i, j = np.interp([st.open, 1 - st.open], F.a, e)
        a = np.interp(np.linspace(i, j, st.cols + 1), e, F.a)
    else:
        n = st.cols // 2
        mid = np.interp(.5, F.a, e)
        a = np.interp(np.concatenate([np.linspace(0, mid, n + 1), np.linspace(mid, 1, n + 1)[1:]]), e, F.a)
    pr = np.array(COLLAR[st.collar])
    top = np.array([np.interp(z, F.h, F._pick(F.s, x, F.h)) for x, z in zip(a, F.rim(a))])
    if st.open:                                                                 # 敞后跟：两头斜着收进大底
        k = np.clip((np.abs(a - .5) - (.5 - st.open)) / -.02, 0, 1)
        top = np.maximum(top * np.sqrt(k), .22)
    sq = np.clip(top / 2.4, .12, 1)[:, None]                                    # 矮的地方领口跟着收窄
    p, _ = F.run(np.array([.5]), np.linspace(0, 1, 300)[None] * (F.l1 - pr[0, 0]))      # 行照脚背正中那条线的弯曲程度排，鞋头才圆
    d = dense(p[0], 2.6)
    v = np.interp(np.linspace(0, 1, st.rows + 1), d / d[-1], np.linspace(0, 1, 300))
    s = v[None] * (top[:, None] - pr[0, 0] * sq)
    G, _ = F.run(a, s, np.zeros_like(s))
    x = a * 34.0
    q = np.repeat(top[:, None], s.shape[1], 1)
    B.sheet("shell", G, np.stack([np.repeat(x[:, None], s.shape[1], 1), s], -1), a=np.repeat(a[:, None], s.shape[1], 1), q=s, r=q - s)
    last = np.minimum(top * .55, 2.6)                                           # 只往里翻一小截：再深，脚腕和脚趾弯下去时会从外面顶出来
    if st.open:                                                                 # 敞后跟的两侧看得到里面，翻到底
        last = mix(last, top, ramp(np.abs(a - .5), .40 - st.open, .48 - st.open))
    down = np.concatenate([np.repeat(pr[None, :, 0], len(a), 0) * sq, last[:, None]], 1)
    off = np.concatenate([pr[:, 1], [-.34]])[None] * np.where(np.concatenate([pr[:, 1], [-1]]) > 0, mix(.5, 1, sq), 1)
    down[:, 5] = np.minimum(down[:, 5], down[:, 6] - .02)
    G, _ = F.run(a, np.maximum(top[:, None] - down, .02), off)
    r = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G, axis=1), axis=-1).mean(0))])
    r[5:] = r[4] + np.array([.4, .8])                                           # 里子深色，只留一窄条贴图
    B.sheet("collar", G, grid2(x, r), a=np.repeat(a[:, None], len(r), 1), r=np.repeat(r[None], len(a), 0), k=np.repeat(np.arange(len(r))[None], len(a), 0))
    F.cols_a, F.top_s, F.collar_r = a, top, r
    # 鞋垫：一整张，贴着台面
    L, n = F.L, 12
    y = mix(F.y0 + .5, F.y1 - .45, .5 - .5 * np.cos(np.pi * np.linspace(0, 1, n)))
    z = F.zt(y) + .10
    P = np.stack([np.column_stack([F.ul(y) - .10, y, z]), np.column_stack([(F.ul(y) + F.um(y)) / 2, y, z - .04]), np.column_stack([F.um(y) + .10, y, z])], 1)
    B.sheet("insole", P, np.stack([P[..., 1] * .5, P[..., 0] * .5], -1), flip=True)


def sole(F, B, st):
    """大底：台面、侧壁、底面。lug 的齿真的缺下去，剪影上看得见。"""
    L, sp = F.L, F.L.sp
    lug = st.sole == "lug" and st.lugs

    def side(a0, a1):
        a = np.linspace(a0, a1, 1501)
        q = L.o(a % 1)
        if not lug:
            d = dense(q, 3.0)
            return np.interp(np.linspace(0, d[-1], st.side + 1), d, a)
        d = arc(q)
        n, g = st.lugs, .16                                                     # 一齿一缺，缺口占 2g
        e = np.concatenate([[0]] + [[i + .5 - g, i + .5 - g + .05, i + .5 + g - .05, i + .5 + g] for i in range(n)] + [[n]]) / n
        return np.interp(e * d[-1], d, a)
    a, b = side(0, L.tip), side(1, L.tip)
    a = np.concatenate([a, b[::-1][1:]])
    y = np.clip(L.o(a % 1)[:, 1], st.top[0][0], st.top[-1][0])
    yl = np.clip(y, st.low[0][0], st.low[-1][0])
    lg = L.ledge(y) + .12
    n = len(a)
    one = np.ones(n)
    zt, zb = L.zt(y), L.zb(yl)
    if st.sole in ("cup", "slab"):
        rows = [(lg, zt - .04), (.09 * one, zt), (0 * one, zt - .09), (-.02 * one, zb + .30), (.05 * one, zb), (.55 * one, zb)]
    elif st.sole == "wood":
        rows = [(lg, zt - .04), (.13 * one, zt), (0 * one, zt - .16), (.02 * one, zb + .14), (.14 * one, zb), (.6 * one, zb)]
    elif lug:
        m = st.lugs * 4 + 2
        cut = np.zeros(n)
        for j in range(n):
            i = j if j < m else n - 1 - j
            cut[j] = i % 4 in (2, 3) and 0 < i < m - 1
        rows = [(lg, zt - .04), (.10 * one, zt), (0 * one, zt - .10), (.0 * one, zb + st.notch + .10), (.34 * cut - .03, zb + st.notch * cut + .02), (.55 * one, zb + st.notch * cut)]
    else:
        rows = [(lg, zt - .04), (.10 * one, zt), (0 * one, zt - .11), (.04 * one, zb + .15), (.18 * one, zb), (.55 * one, zb)]
    G = np.stack([np.column_stack([L.outline(a, i), z]) for i, z in rows], 1)
    if st.worn:
        k = st.worn * ramp(G[..., 1], 1.0, 7.0) * ramp(G[..., 0], -2.5, 3.2)
        G[..., 2] += k * ramp(G[..., 2], 2.4, .2)
        G[..., 0] += .35 * k * ramp(G[..., 2], 2.6, .8)
    s, r = along(G, 2)
    q = np.concatenate([np.zeros((n, 1)), np.cumsum(np.linalg.norm(np.diff(G, axis=1), axis=-1), 1)], 1)
    X = grid2(s, r[-1] - r)
    X[..., 0] *= min(1, 39.0 / s[-1])
    m = int(np.argmin(np.abs(a - L.tip)))
    F.wall_h = zt - zb
    B.sheet("welt", G, X, flip=True, s=np.repeat((s - s[m])[:, None], len(r), 1), b=np.repeat(np.minimum(s, s[-1] - s)[:, None], len(r), 1), r=q,
            hb=np.maximum(q[:, -2:-1] - q, 0))
    v, f = ladder(G[:m + 1, -1], G[m:, -1][::-1])
    B.add("under", v, f, v[:, 1::-1] * .5)
    if st.heel:
        c = shoes.Cut(heel=st.heel)
        shoes.heel(L, B, c, a)


def band(F, B, st, k, i):
    """一条搭带：压在鞋面上的皮，两边和两头都收下去。"""
    p = np.linspace(0, 1, k.n + 1)
    if k.on == "over":
        ln = k.span[1] - k.span[0]
        t = k.span[0] + ln * p
        c = k.at + k.skew * (t / 6)
        ends = np.minimum(p, 1 - p) * abs(ln)
        fn = lambda e, off: F.over(c[:, None] + e, t[:, None], off)
        sgn = 1
    else:
        q = np.array(k.path, float)
        d = np.concatenate([[0], np.cumsum(np.hypot(np.diff(q[:, 0]) * 26, np.diff(q[:, 1])))])
        aa, hh = (PchipInterpolator(d / d[-1], q[:, j])(p) for j in (0, 1))
        ln = float(arc(F.at(aa, hh))[-1])
        ends = np.minimum(p, 1 - p) * ln
        closed = abs(q[0, 0] - q[-1, 0]) % 1 < 1e-6
        ends = ends + 9 * closed
        P = F.at(aa, hh)
        T = unit(np.gradient(P, axis=0))
        slope = np.clip(np.gradient(hh) / np.maximum(np.linalg.norm(np.gradient(P, axis=0), axis=1), 1e-6), -.8, .8)
        w1 = np.sqrt(1 - slope ** 2)
        da = -slope / np.maximum(np.linalg.norm(F.at(aa + .004, hh) - F.at(aa - .004, hh), axis=1) / .008, 5) * np.sign(q[-1, 0] - q[0, 0])

        def fn(e, off):
            h = hh[:, None] + e * w1[:, None]
            return F.at(aa[:, None] + e * da[:, None], h, off)
        sgn = -1 if q[-1, 0] > q[0, 0] else 1
    w = k.w / 2 * np.where(ends < k.round, np.sqrt(np.clip(1 - (1 - ends / k.round) ** 2, .30, 1)), 1)
    lane = np.array([(-1, -.35), (-1, .62), (-.86, 1), (0, 1.06), (.86, 1), (1, .62), (1, -.35)])
    off = np.repeat(lane[None, :, 1] * k.thick, len(p), 0) + k.lift
    off[:, [0, -1]] = np.minimum(-.06, k.lift - .06) if k.on == "over" and not k.lift else k.lift - .10
    G = fn(w[:, None] * lane[None, :, 0], off)
    if not (k.on == "ring" and closed):
        low = fn(w[:, None] * lane[None, :, 0], np.full_like(off, off[:, 0].min()))
        G = np.concatenate([low[:1], G, low[-1:]])
        p = np.concatenate([p[:1], p, p[-1:]])
    s, r = along(G, 3)
    n = len(p)
    X = grid2(s, r)
    B.sheet(f"strap{i}", G, X, flip=sgn > 0, p=np.repeat(p[:, None], 7, 1), c=np.repeat(lane[None, :, 0], n, 0) * k.w / 2, s=np.repeat(s[:, None], 7, 1),
            end=np.repeat(np.minimum(s, s[-1] - s)[:, None], 7, 1))
    if k.on == "ring":                                                          # 绕过脚跟悬空的那截看得见背面
        back = fn(w[:, None] * np.array([[-1, 0, 1.0]]), np.full((k.n + 1, 3), k.lift - .10))
        B.sheet("lining", back, grid2(np.arange(k.n + 1) * .3, np.arange(3) * .25), flip=sgn < 0)
    if k.buckle is not None:
        j = k.buckle * k.n
        i0 = int(np.clip(np.floor(j), 0, k.n - 1))
        e = np.array([-1, -.5, .5, 1.0])[None] * k.w / 2
        M = mix(fn(np.zeros((1, 1)), np.full((k.n + 1, 1), k.thick + k.lift + .02))[i0, 0], fn(np.zeros((1, 1)), np.full((k.n + 1, 1), k.thick + k.lift + .02))[i0 + 1, 0], j - i0)
        up = unit(fn(np.full((1, 1), .5), np.full((k.n + 1, 1), 0.0))[i0, 0] - fn(np.full((1, 1), -.5), np.full((k.n + 1, 1), 0.0))[i0, 0])
        T = unit(fn(np.zeros((1, 1)), np.zeros((k.n + 1, 1)))[i0 + 1, 0] - fn(np.zeros((1, 1)), np.zeros((k.n + 1, 1)))[i0, 0])
        buckle(B, M, T, up, unit(np.cross(T, up)) * (1 if np.cross(T, up) @ (M - [0, 2 * (k.on == "ring"), M[2] - 3 * (k.on == "over")]) > 0 else -1), k.w)


def buckle(B, M, T, U, N, w):
    """方扣：一圈金属框，中间一根针。"""
    a, b, c = w * .52, w * .66, .16
    ring = np.array([(-a, -b + c), (-a + c, -b), (a - c, -b), (a, -b + c), (a, b - c), (a - c, b), (-a + c, b), (-a, b - c), (-a, -b + c)])
    out, V = np.sign(ring) * .10, []
    for o, h in ((-1.6, 0), (-1, .13), (1, .13), (1.6, 0)):
        q = ring + out * o
        V.append(M + T * q[:, :1] + U * q[:, 1:] + N * h)
    G = np.stack(V, 1)
    s = np.arange(9) * .3
    flip = np.cross(T, U) @ N > 0
    B.sheet("metal", G, grid2(s, np.arange(4) * .15), flip=not flip, chart="metal")
    pin = np.array([(-a, 0), (0, 0), (a, 0)])
    G = np.stack([M + T * pin[:, :1] + U * o + N * h for o, h in ((-.09, .05), (0, .17), (.09, .05))], 1)
    B.sheet("metal", G, grid2(np.arange(3) * .3, np.arange(3) * .15), flip=flip, chart="metal")


def tongue(F, B, st):
    """鞋舌：从鞋带底下伸出来的一片，上口圆。"""
    a, b, hw, th = st.tongue
    a, b = F.l1 - a, F.l1 + b
    lane = np.array([(-1, -.06), (-.93, .7), (-.5, 1), (0, 1.08), (.5, 1), (.93, .7), (1, -.06), (.6, -.45), (-.6, -.45), (-1, -.06)])
    e = np.array([0, .3, .6, .82, .94, 1.0])
    w = hw * np.array([.86, .94, 1, 1, .90, .66])
    t = np.array([1, 1, 1, 1, .85, .45])
    G = F.over(a + (b - a) * e[:, None], lane[None, :, 0] * w[:, None], lane[None, :, 1] * th * t[:, None])
    G = np.concatenate([G, np.repeat(G[-1:].mean(1, keepdims=True), 10, 1)])
    s, r = along(G[:-1], 3)
    s = np.append(s, s[-1] + .4)
    B.sheet("tongue", G, grid2(s, r * .9), e=np.repeat((s[-1] - s)[:, None], 10, 1), t=np.repeat(lane[None, :, 0] * hw, 7, 0), i=np.repeat(np.arange(10.)[None], 7, 0))


def laces(F, B, st):
    """鞋带：每排压在脚背上，截面是个扁三角；要打结就再挂一个蝴蝶结。同一种的共用一条贴图。"""
    l0, l1, n, w0, w1, cross, bow, w = st.laces
    l1 = F.l1 - l1
    ls, hw = np.linspace(l0, l1, n), np.linspace(w0, w1, n)
    F.eyes = np.column_stack([hw, ls])
    base = .10 if not st.tongue else .13
    F.lace_on = []

    def bar(la, lb, ta, tb, up):
        e = np.linspace(0, 1, 5)
        l, t = mix(la, lb, e), mix(ta, tb, e)
        o = np.array([-.02, base + up * .6, base + up, base + up * .6, -.02])
        P, N = F.over(l, t, o), F.over(l, t, o + 1) - F.over(l, t, o)
        T = unit(np.gradient(P, axis=0))
        S = np.cross(T, unit(N))
        G = np.stack([P + S * w / 2 - N * .07, P + N * .07, P - S * w / 2 - N * .07], 1)
        s = arc(P)
        B.sheet("lace", G, grid2(s / s[-1] * 4.5, np.arange(3) * .3), flip=True, chart="lace", s=np.repeat(s[:, None], 3, 1), c=np.repeat(np.arange(3.)[None], 5, 0),
                end=np.repeat(np.minimum(s, s[-1] - s)[:, None], 3, 1))
        F.lace_on.append(F.over(np.linspace(la, lb, 24), np.linspace(ta, tb, 24)))
    if cross:
        bar(ls[0], ls[0], hw[0], -hw[0], .05)
        for i in range(n - 1):
            k = 1 if i % 2 else -1
            bar(ls[i], ls[i + 1], hw[i] * k, -hw[i + 1] * k, .02)
            bar(ls[i], ls[i + 1], -hw[i] * k, hw[i + 1] * k, .16)
    else:
        for i in range(n):
            bar(ls[i], ls[i], hw[i], -hw[i], .05)
    if not bow:
        return
    l0, z = l1 + .05, float(bow)

    def tube(path, m, chart_x, wd):
        q = mesh.catmull(np.array(path, float) * [z, z, 1], m)
        P = F.over(l0 + q[:, 0], q[:, 1], q[:, 2])
        N = F.over(l0 + q[:, 0], q[:, 1], q[:, 2] + 1) - P
        G = shoes.tube(P, N, w * wd, .20)
        G = np.concatenate([G, G[:, :1]], 1)
        s = arc(P)
        B.sheet("lace", G, grid2(s, np.arange(5) * .22) + [chart_x, 0], flip=True, chart="lace", s=np.repeat(s[:, None], 5, 1), c=np.repeat(np.array([0, 1., 2, 2, 0])[None], m, 0),
                end=np.repeat(np.full(m, 9.)[:, None], 5, 1))
    for k in (1, -1):
        tube([(0, .12 * k, .42), (.35, 1.0 * k, .72), (.15, 2.1 * k, .72), (-.75, 2.75 * k, .52), (-1.25, 2.3 * k, .42), (-.75, 1.2 * k, .50), (-.05, .15 * k, .42)], 10, 5.2, 1)
        tube([(-.05, .12 * k, .42), (-.95, .60 * k, .55), (-2.0, 1.05 * k, .42), (-2.9, 1.5 * k, .30)], 5, 5.2, .9)
    tube([(0, .42, .36), (0, .2, .56), (0, -.2, .56), (0, -.42, .36)], 4, 5.2, 1.6)


def studs(F, B, st):
    """铜钉：小圆顶。"""
    g = np.linspace(0, 2 * np.pi, 7)[:-1]
    lo, hi = (st.open + .045 if st.open else .06), .47
    for k in (1, -1):
        for a in np.linspace(lo, hi, st.studs):
            a = a if k > 0 else 1 - a
            P, _ = F.run(np.array([a]), np.array([[.48]]), np.zeros((1, 1)))
            Q, _ = F.run(np.array([a]), np.array([[.48]]), np.ones((1, 1)))
            p, N = P[0, 0], unit(Q[0, 0] - P[0, 0])
            T = unit(np.cross([0, 0, 1.0], N))
            U = np.cross(N, T)
            v = np.concatenate([p + .21 * (np.cos(g)[:, None] * T + np.sin(g)[:, None] * U) - N * .02, [p + N * .15]])
            B.add("metal", v, [[i, (i + 1) % 6, 6] for i in range(6)], np.column_stack([np.append(np.cos(g), 0), np.append(np.sin(g), 0)]) * .2 + .2, chart="metal")


def make(st):
    """(曲面, 零件袋)。"""
    F, B = Form(st), Bag()
    shell(F, B, st)
    sole(F, B, st)
    if st.tongue:
        tongue(F, B, st)
    if st.laces:
        laces(F, B, st)
    for i, k in enumerate(st.straps):
        band(F, B, st, k, i)
    if st.studs:
        studs(F, B, st)
    return F, B.pack()


# ---- 贴图 -------------------------------------------------------------------------------------------
def signed(x, y, pts, loop=False):
    """到圆滑折线的有向距离：正数在行进方向左边。返回 (距离, 沿线弧长)。"""
    P = np.array(pts, float)
    if loop:                                                                     # 闭合的一片，逆时针给点，里面是正
        q = np.concatenate([P[-1:], P, P[:2]])
        P = np.concatenate([(1 - k) ** 2 * mix(b, a, .18) + 2 * k * (1 - k) * b + k * k * mix(b, c, .18) for a, b, c in zip(q[:-2], q[1:-1], q[2:]) for k in [np.linspace(0, 1, 6)[:, None]]])
        P = np.concatenate([P, P[:1]])
    else:
        P = mesh.catmull(P, 40) if len(P) > 2 else np.linspace(P[0], P[1], 5)
    inside = np.zeros(x.shape, bool)
    best, sg, sl = np.full(x.shape, 1e9), np.ones(x.shape), np.zeros(x.shape)
    s = arc(P)
    for i in range(len(P) - 1):
        a, e = P[i], P[i + 1] - P[i]
        if e @ e < 1e-12:
            continue
        if loop and e[1]:
            inside ^= ((a[1] > y) != (a[1] + e[1] > y)) & (x < a[0] + e[0] * (y - a[1]) / e[1])
        k = ((x - a[0]) * e[0] + (y - a[1]) * e[1]) / (e @ e)
        c = np.clip(k, 0, 1)
        dx, dy = x - a[0] - c * e[0], y - a[1] - c * e[1]
        d = np.hypot(dx, dy)
        m = d < best - 1e-9
        best[m], sg[m], sl[m] = d[m], np.sign(e[0] * dy[m] - e[1] * dx[m] + 1e-12), s[i] + c[m] * (s[i + 1] - s[i])
    return best * np.where(inside, 1, -1) if loop else best * sg, sl


def blobs(P, seed, f=1.0):
    """低频起伏，切一刀就是形状利落的一片磨痕。"""
    g = np.random.default_rng(seed)
    out = np.zeros(len(P))
    for _ in range(9):
        k = g.normal(size=3) * f
        out += np.sin(P @ k + g.uniform(0, 6.3))
    return out / 9 ** .5


class Brush:
    def __init__(self, F, st):
        self.F, self.st = F, st
        c = {n: getattr(st, n) for n in ("base", "cap", "trim", "lace", "solec", "tread", "lining", "insole", "metal", "stripe")}
        self.c = c
        self.ink = st.ink or inked(st.base)
        light = float(rgb(st.base) @ [.3, .6, .1])
        self.thread = st.thread or (lift(st.base, .28) if light < .6 else deep(st.base, .8))
        self.hoop = cKDTree(F.H.reshape(-1, 3))
        self.laced = cKDTree(np.concatenate(F.lace_on)) if getattr(F, "lace_on", None) else None
        self.strap = [(k, self._strap(k)) for k in st.straps]

    def _strap(self, k):
        F, p = self.F, np.linspace(0, 1, 60)
        if k.on == "over":
            t = mix(k.span[0], k.span[1], p)
            q = [F.over(k.at + k.skew * t / 6 + s * k.w / 2, t) for s in (-1, 1)]
            return cKDTree(np.concatenate(q))
        q = np.array(k.path, float)
        d = np.concatenate([[0], np.cumsum(np.hypot(np.diff(q[:, 0]) * 26, np.diff(q[:, 1])))])
        aa, hh = (PchipInterpolator(d / d[-1], q[:, j])(p) for j in (0, 1))
        return cKDTree(np.concatenate([F.at(aa, hh + s * k.w / 2) for s in (-1, 1)]))

    def lt(self, P):
        i = self.hoop.query(P, workers=-1)[1]
        F, n = self.F, len(self.F.ts)
        i, j = i // n, i % n
        d, a, b = P - F.H[i, j], F.Tl[i, j], F.Tt[i, j]                          # 最近的格点再加一步线性，画出来的线才不起毛
        go = lambda e, w: np.clip((d * e).sum(1) / np.maximum((e * e).sum(1), .2), -w, w)
        return F.ls[i] + go(a, .15), F.ts[j] + go(b, .06)

    def flat(self, color, n):
        return np.repeat(rgb(color)[None], n, 0)

    # -- 材料 --
    def stuff(self, a, color, low=0.0, kind=None):
        """一块料子的底色。皮子朝上亮、朝下深；布多一层平纹。"""
        kind, N = kind or self.st.paint, a["N"]
        x = self.flat(color, len(N))
        if kind in ("leather", "rubber"):
            v = np.clip(.16 * np.abs(N[:, 0]) + .42 * np.abs(N[:, 1]) + .92 * N[:, 2], 0, 1)
            x = lay(x, lift(color, .16), .5 * soft(v, .55, 1.0) ** 1.4)
            return lay(x, deep(color), np.clip(low + .42 * soft(v, .62, .10), 0, 1))
        x = lay(x, deep(color), np.clip(low + .30 * soft(N[:, 2], .20, -.35), 0, 1))
        if kind == "wood":
            P = a["P"]
            u = P[:, 0] + .16 * np.sin(P[:, 1] * .45) + .55 * P[:, 2] + .04 * np.sin(P[:, 1] * 1.3 + P[:, 2])
            g = np.abs((u / .62) % 1 - .5) * .62
            return lay(x, deep(color), .42 * soft(g, .055, .02) + .16 * soft(np.sin(u * 2.3 + 1), .3, .9))
        w = np.sin(a["X"] * 2 * np.pi / .16) * np.sin(a["Y"] * 2 * np.pi / .16)
        return x * (1 + (.016 if kind == "canvas" else .010) * w)[:, None]

    def shine(self, x, a, color, g):
        """皮鞋、雨靴的高光：鞋头一道弯月、两侧长条、后跟一道竖光，边缘利落。"""
        P, N, st = a["P"], a["N"], self.st
        u, y, z, q, r = P[:, 0], P[:, 1], P[:, 2], a["q"], a["r"]
        c1, c2 = lift(color, .46), lift(color, .84)
        el = np.arctan2(N[:, 2], np.hypot(N[:, 0], N[:, 1]))
        toe = soft(y, -10.4, -10.9)
        for n0, wide, tall in ((.42, .32, .12), (-.46, .24, .085), (.00, .05, .05)):
            h = tall * np.sqrt(np.clip(1 - ((N[:, 0] - n0) / wide) ** 2, 0, 1))
            e = np.abs(el - .92 - .20 * N[:, 0] ** 2) - h
            x = lay(lay(x, c1, g * toe * soft(e, .014, -.014) * (h > 0)), c2, g * toe * soft(e, -.035, -.055) * (h > 0))
        for y0, ln, q0, w in ((-9.6, 6.2, 1.75, .30), (-2.6, 4.4, 1.55, .22)):
            k = (y - y0) / ln
            x = lay(x, c1, .85 * g * leaf(k, q - q0 - .25 * np.sin(np.pi * np.clip(k, 0, 1)), w) * (np.abs(u) > 1.5) * soft(r, .5, .8))
        hgt = np.maximum(q + r, 1)
        w = .34 * np.clip(4 * (q / hgt) * (1 - q / hgt), 0, 1) ** .35 * np.clip(hgt / 7, 0, 1)
        m = (y > 3) * (w > .02)
        x = lay(x, c1, g * m * soft(np.abs(u), w + .02, w - .02) * soft(r, .55, .6))
        x = lay(x, c2, .9 * g * m * soft(np.abs(u), w * .45 + .02, w * .45 - .02) * soft(r, .65, .7) * soft(r, 3.6, 3.0))
        if self.F.h1 > 14 and st.leg >= 1:                                       # 靴筒：外前侧一道长光
            s = (a["a"] % 1 - .30) * 28
            for o, wd, z0, z1 in ((0, .34, 9.5, self.F.h1 - 4.6), (12.0, .24, 11.0, self.F.h1 - 6)):
                k = (z - z0) / max(z1 - z0, 1)
                x = lay(x, c1, .9 * g * leaf(k, s - o + .3 * np.sin(k * 5), wd * 1.6))
                x = lay(x, c2, .8 * g * leaf(k * 1.5 - .3, s - o + .3 * np.sin(k * 5), wd * .7))
        return x

    def seams(self, x, a, l, t):
        st, P = self.st, a["P"]
        for ln in st.lines:
            on = np.ones(len(P), bool)
            if ln.on == "cap":
                d, s = signed(P[:, 0], P[:, 1], ln.pts)
                d = -d                                                           # 从内往外画，正数朝鞋尖
                on = P[:, 1] < -5
            elif ln.on == "side":
                d, s = signed(P[:, 1], P[:, 2], ln.pts, ln.loop)
            elif ln.on == "lt":
                d, s = signed(np.abs(t), l, ln.pts)
                on = P[:, 1] < 2.5
            else:
                d, s = signed(np.abs(P[:, 0]), P[:, 2], ln.pts)
                on = P[:, 1] > 3.2
            if ln.face:
                on = on & (P[:, 0] * ln.face > 0)
            if ln.fill:
                m = on * soft(d, -.02, .02)
                y = self.stuff(a, self.c.get(ln.fill, ln.fill), .30 * soft(a["q"], 1.1, .1), None if ln.fill != "cap" else "rubber" if st.paint == "canvas" else None)
                x = x + (y - x) * m[:, None]
            x = lay(x, deep(self.c["base"]), .45 * on * soft(d, -.42, -.05) * (d < 0))
            x = lay(x, self.ink, on * line(d, ln.w))
            for o in ln.sew:
                x = lay(x, self.thread, .9 * on * stitch(s, d - o, .34, .21, .060))
        return x

    def drops(self, x, a, name):
        """鞋带、搭带、鞋舌落在鞋面上的影子。"""
        P, dk = a["P"], deep(self.c["base"])
        if self.laced is not None:
            d = self.laced.query(P, workers=-1)[0]
            x = lay(x, dk, .75 * soft(d, .42, .30))
        for k, tr in self.strap:
            d = tr.query(P, workers=-1)[0]
            x = lay(lay(x, dk, .7 * soft(d, .34, .22)), self.ink, soft(d, .09, .05))
        return x

    # -- 每块 --
    def shell(self, a):
        st, P = self.st, a["P"]
        q, r, y, z = a["q"], a["r"], P[:, 1], P[:, 2]
        l, t = self.lt(P)
        x = self.stuff(a, st.base, .34 * soft(q, 1.3, .05))
        if st.paint in ("leather", "cloth", "canvas") and not st.studs and st.paint != "wood":      # 走路折出来的几道
            v = np.abs(P[:, 0] + .1)
            for pts, w, al in (([(4.2, -7.3), (3.3, -8.4), (2.2, -8.9), (.9, -9.0)], .20, .60), ([(4.0, -9.3), (3.1, -9.9), (2.0, -10.1)], .14, .5), ([(3.9, -5.4), (3.1, -6.3), (2.3, -6.7)], .15, .45)):
                x = lay(x, deep(st.base, 1.25), al * crease(v, y, pts, w) * (q > .6))
        x = self.seams(x, a, l, t)
        if st.scuff:
            n = blobs(P, 5, .85) + .5 * blobs(P, 9, 2.4)
            k = soft(q, 2.6, .3) + .8 * soft(y, -12.5, -15)
            x = lay(x, lift(mixhex(st.base, "#9A8468", .5), .05), st.scuff * .7 * soft(n + k * 1.1, 2.0, 2.06))
            x = lay(x, deep(st.base, 1.2), st.scuff * .6 * soft(blobs(P, 21, 1.6), 1.9, 1.96))
        if st.gloss:
            col = st.base
            x = self.shine(x, a, col, st.gloss)
        if st.eyelet and st.laces:
            g = np.min([np.hypot(np.abs(t) - w - .10, l - o) for w, o in self.F.eyes], 0) * 1.0
            x = lay(lay(x, st.eyelet, soft(g, .27, .23)), self.ink, np.maximum(soft(g, .15, .11), .8 * line(g - .27, .05)))
        if st.zipper is not None:
            d, m = np.abs(y - st.zipper), (P[:, 0] > 0) * soft(z, 6.4, 6.5) * soft(r, .5, .55)
            x = lay(lay(x, deep(st.base, 1.3), m * soft(d, .36, .32)), self.ink, m * line(d - .36, .06))
            x = lay(lay(x, st.metal, m * soft(d, .17, .13)), self.ink, .7 * m * soft(d, .15, .11) * line((z / .30 % 1 - .5) * .30, .10))
            x = lay(x, st.metal, (P[:, 0] > 0) * soft(np.maximum(d / .24, np.abs(self.F.h1 - 4.7 - z) / .55), 1.0, .85))
        if st.flower:
            for l0, t0, s, tn in ((2.3, .2, 1.15, 0), (1.9, 2.9, .95, .5), (1.7, -2.8, 1.0, 1.1), (4.0, -2.0, .62, .3), (4.2, 2.1, .6, .9), (2.0, 5.2, .8, .2), (2.2, -5.0, .7, .7)):
                dx, dy = t - t0, l - (self.F.l1 - l0)
                ang, rad = np.arctan2(dy, dx) + tn, np.hypot(dx, dy) / s
                pe = .52 + .40 * np.abs(np.cos(2.5 * ang)) ** .7
                x = lay(lay(x, self.ink, soft(rad, pe + .10, pe + .04)), "#E9DDBE", soft(rad, pe + .02, pe - .03))
                x = lay(x, "#C98F3E", soft(rad, .26, .21))
        if st.perf:
            gx, gy = (P[:, 0] / .55 % 1 - .5) * .55, (y / .55 % 1 - .5) * .55
            x = lay(x, self.ink, .75 * soft(np.hypot(gx, gy), .12, .08) * soft((P[:, 0] + .2) ** 2 / 4.4 + (y + 13.1) ** 2 / 1.3, 1.0, .9))
        x = self.drops(x, a, "shell")
        if st.sole != "wood" or st.paint != "wood":
            x = lay(x, self.ink, soft(q, .20, .15))
            x = lay(x, deep(st.base), .5 * soft(q, .5, .2))
        x = lay(x, deep(st.base), .40 * soft(r, .95, .50))
        return lay(x, self.ink, .9 * line(r - .46 * np.clip((q + r) / 2.4, .12, 1), .07)) if st.collar != "puff" else lay(x, self.ink, .9 * line(r - 1.17, .06))

    def collar(self, a):
        st, R, r = self.st, self.F.collar_r, a["r"]
        c = st.trim if st.collar == "bind" else st.base
        x = self.stuff(a, c, 0, "cloth" if st.collar == "bind" else None)
        x = lay(x, lift(c, .24), .6 * line(r - R[2], .16, .05) * (st.collar != "bind"))
        s = a["a"] * 30
        if st.collar in ("turn", "puff"):
            x = lay(x, self.thread, .9 * stitch(s, r - .24, .34, .21, .06))
        if st.collar == "roll":
            x = lay(x, lift(c, .5), soft(np.abs(s - 9), .6, .5) * line(r - .45, .22, .03))
        x = lay(x, self.ink, soft(r, .08, .04))
        x = self.drops(x, a, "collar")
        x = lay(x, st.lining, soft(r, R[3] + .02, R[3] + .08))
        return lay(x, deep(st.lining, 1.3), .85 * soft(r, R[4], R[5]))

    def tongue(self, a):
        st = self.st
        c = st.base
        x = self.stuff(a, c, .10)
        x = lay(x, self.thread, .9 * (a["i"] < 6.5) * stitch(np.where(a["e"] < .8, a["t"], a["e"]), np.minimum(a["e"], st.tongue[2] - np.abs(a["t"])) - .34, .34, .21, .06))
        x = self.drops(x, a, "tongue")
        return lay(x, st.lining, soft(a["i"], 6.2, 6.5))

    def laceb(self, a):
        x = self.flat(self.st.lace, len(a["s"]))
        e = np.abs(a["c"] - 1)
        x = lay(x, deep(self.st.lace), .75 * soft(e, .45, .75))
        x = lay(x, deep(self.st.lace), .35 * line(((a["s"] / .22 + e * .8) % 1 - .5) * .22, .06))
        return lay(x, deep(self.st.lace, 1.2), .6 * soft(a["end"], .45, .1))

    def strapb(self, a, i):
        k = self.st.straps[i]
        col = self.c.get(k.color, k.color)
        x = self.stuff(a, col, 0, "leather" if self.st.paint == "wood" else None)
        e = np.minimum(k.w / 2 - np.abs(a["c"]), a["end"])
        g = self.st.gloss if self.st.paint != "wood" else .5
        x = lay(x, lift(col, .45), .7 * g * leaf((a["p"] - .30) / .22, a["c"] - .10 * k.w, .22 * k.w))
        x = lay(x, lift(col, .22), .7 * line(e - .07, .07))
        if k.w > .8:
            x = lay(x, self.st.thread or lift(col, .34), stitch(np.where(a["end"] < .3, a["c"], a["s"]), e - .22, .34, .21, .06))
        if k.buckle is not None:                                                 # 扣子前面打的孔
            for o in (-1.5, 1.5, 2.2):
                x = lay(x, inked(col), soft(np.hypot(a["s"] - k.buckle * a["s"].max() - o, a["c"]), .13, .08))
        return lay(x, inked(col), soft(e, .02, -.03))

    def welt(self, a, heel=False):
        st, P = self.st, a["P"]
        s, r, h = a["s"], a["r"], a["hb"]
        kind = "wood" if st.sole == "wood" else "rubber"
        x = self.stuff(a, st.solec, 0, kind)
        ik, dk = inked(st.solec), deep(st.solec)
        if heel and st.heelc:
            x, ik, dk, st = self.stuff(a, st.heelc, 0, kind), inked(st.heelc), deep(st.heelc), replace(st, solec=st.heelc)
        if heel:
            x = lay(x, dk, .5 * soft(r, .5, 0) * (kind != "wood"))
            x = lay(x, lift(st.solec, .4), .6 * st.gloss * (kind != "wood") * soft(np.abs(s), .30, .24))
            x = lay(x, ik, .8 * line(h - .42, .06))
            return lay(x, st.tread, soft(h, .42, .38))
        e = r - self.F.L.ledge(np.clip(P[:, 1], -17, 7.5)) - .02
        x = lay(x, ik, soft(r, .20, .14))
        x = lay(x, lift(st.solec, .30), .8 * line(e - .03, .11))
        if st.sole == "welt":
            x = lay(x, lift(st.solec, .35), .9 * stitch(s, e + .20, .44, .26, .07) * soft(r, .2, .26))
            x = lay(x, ik, .9 * line(e - .50, .07))
            for t, at in ((s, 0), (s, -9), (s, 9), (a["b"], 0)):
                x = lay(x, lift(st.solec, .55), st.gloss * .8 * leaf((t - at) / 3.4 + .5, e - .28, .16))
        if st.sole in ("cup", "slab"):
            x = lay(x, dk, .5 * soft(h, .75, .25))
            for i in range(int(st.fox)):
                x = lay(x, st.stripe, line(h - 1.35 + .42 * i, .13 if i == 0 else .09))
            if st.fox:                                                           # 鞋尖的加厚胶片
                x = lay(x, ik, .8 * line(np.abs(s) - 3.7 - .3 * h, .07) * soft(e, .05, .1))
                x = lay(x, dk, .5 * line(((s / .30) % 1 - .5) * .30, .09) * (np.abs(s) < 3.5) * soft(h, .35, .45) * soft(e, .35, .45))
            x = lay(x, ik, .7 * line(h - (st.outsole or .30), .05))
            if st.outsole:
                x = lay(x, st.tread, soft(h, st.outsole - .02, st.outsole - .06))
        if st.sole == "lug":
            x = lay(x, st.trim, .9 * soft(e, .36, .32) * soft(r, .2, .26) * (st.trim != st.base))
            x = lay(x, lift(st.trim, .35), .9 * stitch(s, e - .18, .44, .26, .07))
            x = lay(x, ik, line(e - .38, .07))
            x = lay(x, dk, .55 * soft(h, 1.05, .75))
            x = lay(x, ik, .8 * line(h - 1.10, .06))
        if st.scuff:
            x = lay(x, "#8F7A60", st.scuff * .55 * soft(blobs(P, 33, 1.6) + soft(h, 1.6, .2), 1.95, 2.02))
        return lay(x, st.tread, .7 * soft(h, .10, .03) * (kind != "wood"))

    def __call__(self, name, a):
        st, n = self.st, len(a["P"])
        if name in ("shell", "collar", "tongue", "welt"):
            return getattr(self, name)(a)
        if name == "heel":
            return self.welt(a, True)
        if name == "lace":
            return self.laceb(a)
        if name.startswith("strap"):
            return self.strapb(a, int(name[5:]))
        if name == "metal":
            v = a["N"][:, 2]
            x = lay(self.flat(st.metal, n), deep(st.metal, 1.4), soft(v, .1, -.5))
            return lay(x, "#FFF6DA", soft(v, .55, .62))
        if name == "insole":
            x = lay(self.flat(st.insole, n), deep(st.insole, 1.3), .8 * soft(a["P"][:, 1], -1.0 if st.open else 3, -5.5))
            return lay(x, lift(st.insole, .3), .8 * stitch(a["P"][:, 1], np.minimum(self.F.ul(a["P"][:, 1]) - a["P"][:, 0], a["P"][:, 0] - self.F.um(a["P"][:, 1])) - .35, .4, .24, .06) * bool(st.open))
        if name in ("under", "tread"):
            x = self.flat(st.tread, n)
            return lay(x, lift(st.tread, .18), .7 * line(((a["P"][:, 1] + .25 * np.abs(a["P"][:, 0])) / .8 % 1 - .5) * .8, .18))
        return self.flat(deep(st.lining), n)


def mixhex(a, b, t):
    return hexa(mix(rgb(a), rgb(b), t))


def paint(B, brush, path, size, sheet):
    """同 shoes.paint，图集大小跟着这双鞋走。"""
    from PIL import Image
    from scipy.ndimage import distance_transform_edt
    ratio = sheet[1] / sheet[0]
    W, H = 2 * size, int(round(2 * size * ratio))
    img, on = np.zeros((H, W, 3), np.float32), np.zeros((H, W), bool)
    v, f, _ = B.join()
    N = np.split(parts.normals(v * .01, f), np.cumsum([len(q["v"]) for q in B.items])[:-1])
    for q, n in zip(B.items, N):
        r, c, a = shoes.raster(q, n, W / sheet[0], W, H)
        img[r, c] = np.clip(brush(q["name"], a), 0, 1)
        on[r, c] = True
    d, (i, j) = distance_transform_edt(~on, return_indices=True)
    near_ = d < 16
    img[near_] = img[i[near_], j[near_]]
    img[~near_] = img[on].mean(0)
    Image.fromarray((img * 255 + .5).astype(np.uint8)).resize((size, H // 2), Image.LANCZOS).save(path)
    return path


# ---- 乐福鞋、运动鞋：借 shoes.py ----------------------------------------------------------------------
def borrowed(st):
    """(shoes 里的款式名, 减过面的款式参数, 配色)。"""
    if st.kind == "loafer":
        k = shoes.dye(shoes.Leather(), base=st.base, sole=st.solec)
        return "loafer", shoes.Cut(grid=(10, 5, 3), back=20, rows=(0, .22, .50, .80, 1), side=20, strap_y=(-8.35, -5.75)), replace(k, gleam=lift(st.base, .5), core=lift(st.base, .88))
    k = shoes.dye(shoes.White(), base=st.base)
    ik = st.ink or inked(st.base)
    k = replace(k, dark=deep(st.base), line=ik, thread=st.thread or lift(st.base, .3), panel=st.cap, lace=st.lace, sole=st.solec, tread=st.tread, lining=deep(st.lining, .3), deep=deep(st.lining, 1.2), hole=inked(st.cap))
    return "sneaker", shoes.SportCut(grid=(8, 5, 3), back=18, rows=(0, .28, .58, .84, 1), side=17, stay_n=7), k


def extra(brush, L, c, st):
    """在运动鞋的底图上加一层：侧面的斜条、网布、银色护片、泥。"""
    def go(name, a):
        x, P = brush(name, a), a["P"]
        y, z = P[:, 1], P[:, 2]
        ik = st.ink or inked(st.base)
        if name == "vamp" and "bar" in st.sole:                                  # 侧面一道斜条
            for o, w in ((0, .62),):
                d, _ = signed(y, z, ((-6.6, 8.2), (-3.4, 3.2)))
                m = (z < 8.2) * (a["q"] > .3)
                x = lay(lay(x, ik, m * soft(np.abs(d + o), w + .08, w + .04)), st.stripe, m * soft(np.abs(d + o), w + .02, w - .02))
        if name == "vamp" and "run" in st.sole:                                  # 跑鞋：网布鞋头、几片护条
            gx, gy = ((a["X"] / .34) % 1 - .5) * .34, ((a["Y"] / .34) % 1 - .5) * .34
            x = lay(x, deep(st.base), .55 * soft(np.hypot(gx, gy), .10, .07) * (a["q"] > .9))
            for pts, w in ((((-15.6, 4.2), (-12.6, 4.9), (-9.4, 4.4), (-6.4, 3.5)), .55), (((-6.8, 7.4), (-5.0, 5.4), (-3.4, 3.4)), .42), (((-4.2, 8.0), (-1.8, 5.8), (.6, 3.9)), .42), (((3.6, 8.6), (1.6, 6.2), (1.2, 4.0)), .5)):
                d, s = signed(y, z, pts)
                x = lay(lay(x, ik, soft(np.abs(d), w + .07, w + .03)), st.stripe, soft(np.abs(d), w + .01, w - .03))
                x = lay(x, lift(st.stripe, .5), .8 * line(d - w * .5, .10))
        if name == "top" and "run" in st.sole:
            gx, gy = ((a["X"] / .34) % 1 - .5) * .34, ((a["Y"] / .34) % 1 - .5) * .34
            x = lay(x, deep(st.base), .5 * soft(np.hypot(gx, gy), .10, .07))
        if st.trim and name == "welt" and "two" in st.sole:                      # 双色中底
            x = lay(x, st.trim, .9 * soft(a["hb"], .92, .86) * soft(a["hb"], .48, .54))
        if st.scuff and name in ("vamp", "counter", "welt", "stay", "top"):
            n = blobs(P, 5, 1.1) + .5 * blobs(P, 9, 2.8) + soft(z, 5, 1)
            x = lay(x, "#8C775F" if name != "welt" else "#6E5C4C", st.scuff * .7 * soft(n, 2.15, 2.22))
        return x
    return go


# ---- 出口 -------------------------------------------------------------------------------------------
def weights(v, st):
    """在 shoes.weights 上改脚踝以上：靴筒整个跟小腿，过渡的高度和 legs.leg_weights 一样，袜子和靴子一起折。"""
    W = shoes.weights(v, st.early)
    y, z = v[:, 1], v[:, 2]
    leg = st.leg * ramp(z + 1.2 * np.clip(-y / 5, -1, 1), 9.0, 14.0)
    if st.leg <= .2:
        return W
    k = (1 - leg) / np.maximum(1 - W["Leg"], 1e-6)
    return {"Leg": leg, "Foot": W["Foot"] * k, "ToeBase": W["ToeBase"] * k}


def pieces(st):
    """(曲面或 Last, 零件袋, 图集大小, 款式参数)。"""
    if st.kind in ("loafer", "sneaker"):
        n, cut, _ = borrowed(st)
        L, B, c = shoes.KINDS[n].make(cut)
        return L, B, shoes.SHEET, c
    F, B = make(st)
    return F, B, B.sheet_size, None


def shoe(st):
    """一双鞋：鞋身和鞋带各一个部件，共用一张贴图。"""
    _, B, sheet, _ = pieces(st)
    out, key = [], "footwear_" + st.kind
    wide = st.wide * (1.06 if st.kind == "loafer" else 1.0)
    for tail, thin in (("", 1.0), ("_lace", .55)):
        v, f, xy = B.join(lambda n: (n in ("lace", "bow")) == bool(tail))
        if not len(v):
            continue
        v = v.copy()
        if st.worn and st.kind == "sneaker":                                    # 跑歪了的跟：外后角磨薄，整个后跟往外塌
            k = ramp(v[:, 1], .5, 7.5) * ramp(v[:, 0], -3.0, 3.6)
            v[:, 2] += st.worn * k * ramp(v[:, 2], 3.6, .4)
            v[:, 0] += st.worn * .55 * ramp(v[:, 1], -1, 6) * ramp(v[:, 2], 1, 8)
        w = weights(v, st)
        v = v * [wide, 1, 1] + [8.5, 0, 0]
        uv = xy / np.array(sheet)
        V, F = mesh.join([(v * .01, f), mesh.mirror_x(v * .01, f)])
        n = len(v)
        bones = {s + b: np.concatenate([a * k, a * (1 - k)]) for s, k in (("Left", 1), ("Right", 0)) for b, a in w.items() if a.any()}
        out.append(Part(key + tail, V, F, key, np.concatenate([uv, uv]), ink=.0010 * thin, ink_color=st.ink or hexa(rgb(inked(st.base)) * .8), bones=bones))
    return out


FOOT = np.insert(legs.FOOT, 3, [[-3.95, 9.05, 6.42, 5.00, 2.72, .20], [-4.80, 8.40, 5.72, 3.95, 2.70, .33]], axis=0)


@dataclass
class Sock(legs.Style):
    """legs.Style 加两个开关。直接给 legs.build 也能用，但袜口低于大腿时要走这里的 build(socks=...)：legs.py 的皮肤在膝盖上没有分段。"""
    foot: np.ndarray = field(default_factory=lambda: FOOT.copy())      # 拖鞋、凉鞋露着后跟，脚跟那一弯加两圈
    bare: bool = False                        # 光脚：没有袜子，脚也按皮肤画


def hose(b, st):
    """皮肤和袜子。露出来的膝盖、小腿按 legs.ROWS 分段；连裤袜不出皮肤，光脚整条腿是一张皮肤。"""
    L, bare = legs.Leg(b, st), getattr(st, "bare", False)
    v, f, uv, _ = legs.build_sock(L, st)
    if bare:
        return [legs.pair(v, f, uv, "leg_skin", "leg_skin", ink=.0009, ink_color=st.skin_ink)]
    sock = legs.pair(v, f, uv, "leg_sock", "leg_sock", ink=.0011, ink_color=st.sock_ink)
    if st.sock > .76:
        return [sock]
    s = st.sock
    zs = [z for z in (st.top, .776, .757, .741, .728) if z > s + .03] + [z for z in legs.ROWS if s + .03 < z < .72] + [s + .0215, s + .0145, s + .0085, s + .0035, s - .0035]
    th = legs.angles()
    R = np.array([L.at(th, np.full(len(th), z), legs.press(st, z) - (.0016 if z < s else .0085 * (z == st.top))) for z in zs])
    zs = np.array(zs)
    uv = np.stack([np.tile(np.linspace(0, 1, len(th)), len(zs)), np.repeat((zs - zs[-1]) / (zs[0] - zs[-1]), len(th))], -1) * .992 + .004
    skin = legs.pair(R.reshape(-1, 3), legs.grid_faces(len(zs), len(th)), uv, "leg_skin", "leg_skin", ink=.0009, ink_color=st.skin_ink)
    return [skin, sock]


def paint_bare(b, st, skin, shade, path, w=512, h=1024):
    """乘在肤色上：膝盖和脚踝的血色、几道折痕。脚趾一律在鞋头里，不画。"""
    from PIL import Image
    _, _, _, info = legs.build_sock(legs.Leg(b, st), st)
    y, x = np.mgrid[0:h, 0:w]
    u, t = ((x + .5) / w - .004) / .992, 1 - ((1 - (y + .5) / h) - .004) / .992
    zr = np.concatenate([info["z"], st.foot[:, 1:4:2].mean(1) * .01])
    Z = np.interp(t * info["total"], info["s"], zr) * 100
    A = (legs.TH0 + u * 2 * np.pi + np.pi) % (2 * np.pi) - np.pi
    warm = np.clip(rgb(shade) / rgb(skin), 0, 1)
    rose, bell = warm * [1.0, .95, .96], legs.bell
    col = np.ones((h, w, 3))
    col = lay(col, rose, .40 * bell(A, .02, .62) * bell(Z, 51.6, 3.0) + .24 * bell(np.abs(A), 3.14, .7) * bell(Z, 50, 2.6))
    col = lay(col, rose, .30 * soft(np.abs(A), 2.2, 2.9) * soft(Z, 8, 5.5))
    col = lay(col, rose * [.95, .84, .86], legs.creases(A, Z) * .7)
    Image.fromarray((np.clip(col, 0, 1) * 255 + .5).astype("uint8")).save(path)
    return path


def hose_mats(texdir, b, st):
    if getattr(st, "bare", False):
        import face
        d = face.Style()
        skin, shade = st.skin or d.skin, st.skin_shade or d.skin_shade
        return {"leg_skin": Mat(skin, shade, paint_bare(b, st, skin, shade, os.path.join(texdir, "leg_skin.png")), kind="skin")}
    out = legs.mats(texdir, st, b)
    if st.sock > .76:
        out.pop("leg_skin")
    return out


def build(b=None, st=None, socks=None):
    """一双鞋；socks 给 SOCKS 里的一份就连腿一起出（材质键 leg_skin、leg_sock）。"""
    out = shoe(st or WEAR["teacher_homeroom"])
    return out + (hose(b or body.Body(), socks) if socks else [])


def mats(texdir, st=None, socks=None, b=None):
    st = st or WEAR["teacher_homeroom"]
    os.makedirs(texdir, exist_ok=True)
    F, B, sheet, c = pieces(st)
    path, key = os.path.join(texdir, f"footwear_{st.kind}.png"), "footwear_" + st.kind
    if st.kind in ("loafer", "sneaker"):
        n, _, k = borrowed(st)
        brush = shoes.KINDS[n].brush(F, c, k)
        paint(B, extra(brush, F, c, st) if n == "sneaker" else brush, path, st.size, sheet)
    else:
        paint(B, Brush(F, st), path, st.size, sheet)
    out = {key: Mat("#FFFFFF", st.shade, path, kind="leather" if st.paint in ("leather", "rubber", "wood") else "cloth")}
    if socks:
        out.update(hose_mats(texdir, b or body.Body(), socks))
    return out


def wear(who, legs=True):
    """closet.outfit(footwear=wear("nurse"))。legs=False 只要鞋。"""
    s = dict(socks=SOCKS[who]) if legs and who in SOCKS else {}
    return dict(st=WEAR[who], build=s, mats=s)


# ---- 基础款 -----------------------------------------------------------------------------------------
FLAT = ((-17, .45), (-15.5, .18), (-13.5, .04), (-11.5, 0), (7.5, 0))
HEEL_STRIP = Line("heel", ((.85, 2.6), (.78, 5.5), (.95, 9.5)), (.22,))

OXFORD = Style(kind="oxford", laces=(11.6, .5, 4, 1.2, 1.5, False, 0, .42), tongue=(2.2, 1.3, 1.6, .24), point=.06,
               lines=(Line("cap", ((-5, -11.6), (-2, -12.0), (0, -12.05), (2, -12.0), (5, -11.6)), (-.24, .22)),
                      Line("side", ((-8.6, 7.1), (-7.6, 5.4), (-6.6, 3.6), (-6.2, 1.6)), (-.24,)),
                      Line("lt", ((2.35, 18.6), (2.2, 15.5), (2.0, 12.5), (1.2, 11.5), (0, 11.3)), (.22,)), HEEL_STRIP))
LOAFER = Style(kind="loafer", base="#2C2A31", solec="#2B282C")
PUMP = Style(kind="pump", wide=.96, point=.20, base="#35343B", collar="turn",
             ridge=((-15.9, 2.9), (-15.4, 3.7), (-14.4, 4.35), (-12.4, 5.0), (-10.2, 5.75), (-8.3, 6.7), (-6.9, 7.6), (-5.6, 8.6), (-4.4, 9.7), (-3.4, 11.0), (-2.7, 12.6), (-2.4, 14.5)),
             rim=((-10.8, 5.4), (-8.5, 4.75), (-5, 4.5), (-2, 4.75), (2, 5.6), (5, 6.8), (7, 7.8)), throat=(-10.8, .14),
             top=((-17, 1.35), (-15, 1.25), (-11, 1.35), (-6.5, 1.75), (-1.5, 2.75), (4, 3.2), (7.5, 3.3)),
             low=((-17, .5), (-15.5, .30), (-13.5, .10), (-9, 0), (-6.5, .35), (-4, .95), (-1.5, 1.75), (1, 2.35), (4, 2.6), (7.5, 2.65)),
             ledge=(.16, .10, .14), heel=(2.4, .35, .2), solec="#2B2A30", insole="#8A7A72", lining="#6E6460", gloss=.7, rows=6)
CANVAS_LOW = Style(kind="canvas", paint="canvas", gloss=0, wide=1.02, point=-.04, sole="cup", heel=(), fox=1, low=((-17, .5), (-15.5, .16), (-13.5, .02), (-11, 0), (7.5, 0)),
                   top=((-17, 3.0), (-15.5, 2.85), (-12, 2.75), (-6.5, 2.75), (0, 2.85), (7.5, 3.05)), ledge=(.24, .20, .20),
                   ridge=((-16.1, 4.2), (-15.75, 5.1), (-14.8, 5.8), (-12.6, 6.25), (-10.2, 6.7), (-8.3, 7.35), (-6.9, 8.1), (-5.6, 9.0), (-4.4, 10.1), (-3.4, 11.3), (-2.7, 12.8), (-2.4, 14.8)),
                   laces=(9.0, .7, 5, 1.25, 1.75, True, .9, .36), tongue=(2.4, 1.5, 1.8, .22), eyelet="#D9D6DE",
                   lines=(Line("cap", ((-5, -10.9), (-2.6, -11.9), (0, -12.25), (2.6, -11.9), (5, -10.9)), (-.24,), "cap"),
                          Line("lt", ((2.75, 18.5), (2.7, 15.5), (2.25, 11.0), (1.9, 8.6)), (.22,)),
                          Line("side", ((-6.4, 8.6), (-5.6, 6.2), (-4.4, 4.2), (-4.0, 2.4)), (.22, .40)), HEEL_STRIP),
                   base="#D8CBB4", cap="#F4F1EC", lace="#FAF8F6", solec="#F4F1EC", tread="#C9B79C", stripe="#4A4650", lining="#A59C9C", insole="#CFC7BE", shade="#CBC6DC")
CANVAS_HIGH = replace(CANVAS_LOW, rim=((-3, 13.9), (-1, 13.4), (2, 12.7), (4.5, 12.9), (7, 13.4)), throat=(), leg=1.0, turn=(8.0, 12.0),
                      shaft=((8, .5, .5, .45), (12, .55, .6, .5), (15, .6, .7, .55)), laces=(9.0, .8, 7, 1.25, 1.85, True, .9, .36), tongue=(2.4, 1.3, 1.9, .24),
                      lines=(CANVAS_LOW.lines[0], Line("lt", ((3.0, 23.5), (2.9, 19), (2.7, 15.5), (2.25, 11.0), (1.9, 8.6)), (.22,)),
                             Line("side", ((-5.6, 8.0), (-4.9, 6.0), (-4.2, 4.2), (-4.0, 2.4)), (.22, .40)),
                             Line("heel", ((.85, 2.6), (.78, 7.5), (.85, 14.5)), (-.22, .22))), rows=9)
SNEAKER = Style(kind="sneaker", base="#F6F5FA", cap="#EFEDF6", lace="#FBFAFE", solec="#F4F3F9", tread="#CBC7DB", lining="#BDB9D0", sole="plain", shade="#CBC8E1", ink="#6E6A8A", trim=None)

_LUG_LOW = ((-17, .75), (-15.5, .28), (-13.5, .05), (-11.5, 0), (7.5, 0))
_BOOT_TOP = ((-17, 2.75), (-15, 2.55), (-11, 2.45), (-6.5, 2.5), (-1.5, 2.8), (4, 3.05), (7.5, 3.15))
BOOT = Style(kind="boot", leg=1.0, wide=1.06, point=-.05, gloss=.35, cols=34, sole="lug", lugs=8, notch=.62, heel=(), low=_LUG_LOW, top=_BOOT_TOP, ledge=(.42, .40, .40),
             ridge=((-16.0, 4.5), (-15.65, 5.6), (-14.7, 6.5), (-12.4, 6.95), (-10.2, 7.15), (-8.3, 7.5), (-6.9, 8.2), (-5.6, 9.2), (-4.5, 10.4), (-3.6, 11.8), (-3.0, 13.4), (-2.6, 15.5)),
             rim=((-3, 14.0), (0, 13.1), (3, 12.9), (7, 13.6)), throat=(), shaft=((8, .7, .7, .6), (14, .8, .8, .7)), collar="puff", rows=8,
             laces=(12.0, .8, 6, 1.35, 1.85, True, .95, .30), tongue=(2.6, 1.3, 2.1, .34), eyelet="#C2A56A",
             lines=(Line("lt", ((3.1, 23.6), (2.9, 19), (2.6, 14.5), (1.6, 11.4), (0, 11.1)), (.22, .42)),
                    Line("side", ((-8.4, 7.8), (-7.0, 5.8), (-5.4, 4.4), (-4.2, 2.6)), (-.22, -.42)),
                    Line("side", ((7.6, 7.6), (4.6, 7.2), (2.6, 5.6), (2.0, 2.6)), (.24,))),
             base="#6B4A3C", trim="#B08A5E", solec="#3A3030", tread="#2A2324", lace="#3C2C28", lining="#4A3A36")
HEELED = Style(kind="ankle", leg=1.0, wide=.92, point=.10, gloss=.55, base="#463F4C", rim=((-3, 17.8), (0, 17.4), (7, 17.4)), throat=(),
               ridge=((-15.8, 3.2), (-15.3, 4.1), (-14.2, 4.8), (-12.4, 5.4), (-10.2, 6.1), (-8.3, 6.95), (-6.9, 7.8), (-5.6, 8.9), (-4.5, 10.2), (-3.6, 11.6), (-3.0, 13.2), (-2.6, 15.5)),
               shaft=((8, .4, .5, .4), (14, .75, .8, .6), (18, .9, 1.0, .8)), top=((-17, 1.9), (-15, 1.75), (-11, 1.75), (-6.5, 2.0), (-1.5, 2.9), (4, 3.3), (7.5, 3.4)),
               low=((-17, .4), (-15.5, .16), (-13.5, .03), (-9, 0), (-6.5, .2), (-4, .85), (-1.5, 1.7), (1, 2.35), (4, 2.6), (7.5, 2.65)), ledge=(.34, .30, .28), heel=(1.6, .5, .3),
               lines=(Line("side", ((-7.6, 8.1), (-5.0, 5.6), (-1.2, 5.0), (1.6, 6.2), (3.2, 5.2), (3.6, 2.8)), (-.22,)),
                      Line("heel", ((.0, 3.0), (.0, 9.0), (.0, 15.0)), ())), solec="#352F3A", tread="#29242C", lining="#5A505E", rows=9, metal="#CDB078", zipper=2.2)
WELLIE = Style(kind="wellie", paint="rubber", leg=1.0, wide=1.10, point=-.08, gloss=.75, sole="lug", lugs=8, notch=.66, heel=(), low=_LUG_LOW, top=_BOOT_TOP, ledge=(.36, .30, .30), collar="bind",
               ridge=((-16.0, 4.5), (-15.65, 5.6), (-14.7, 6.5), (-12.4, 7.0), (-10.2, 7.3), (-8.5, 7.8), (-7.2, 8.7), (-6.1, 9.8), (-5.2, 11.2), (-4.6, 12.8), (-4.2, 15), (-4.0, 18)),
               back=((3.4, 7.05), (4.8, 7.3), (7, 7.1), (10, 6.9), (13, 7.0)), turn=(9.5, 15),
               shaft=((8, .9, 1.2, .5), (14, 1.65, 2.4, .8), (20, 1.9, 2.4, 1.3), (26, 1.9, 2.0, 1.4), (34, 1.9, 1.9, 1.4)), rim=((-5, 29.6), (-1, 29.1), (2, 28.7), (7, 28.3)), throat=(),
               lines=(Line("lt", ((4.6, 7.0), (4.0, 12.5), (2.6, 16.6), (0, 18.0)), ()), Line("heel", ((2.6, 2.5), (2.2, 7.0), (1.3, 9.6), (0, 10.3)), ())),
               base="#36493F", trim="#2A3A33", solec="#22312B", tread="#1B2622", lining="#54463C", insole="#4A4038", rows=13, cols=30)
SLIPPER = Style(kind="slipper", paint="cloth", gloss=0, wide=1.06, point=-.10, open=.165, sole="slab", heel=(), low=FLAT, collar="bind", rim=((-6.6, 8.6), (-4.6, 7.3), (-2.5, 5.3), (-.8, 3.4), (7, 2.4)), throat=(-6.6, .08),
                top=((-17, 2.0), (-15, 1.9), (-9, 1.95), (-1.5, 2.45), (4, 2.75), (7.5, 2.85)), ledge=(.34, .30, .24),
                ridge=((-15.9, 4.0), (-15.5, 5.0), (-14.5, 5.8), (-12.4, 6.35), (-10.2, 6.85), (-8.3, 7.5), (-6.9, 8.3), (-5.6, 9.2), (-4.4, 10.3), (-3.4, 11.5), (-2.7, 13), (-2.4, 15)),
                lines=(Line("cap", ((-5, -9.6), (-2.6, -10.4), (0, -10.7), (2.6, -10.4), (5, -9.6)), ()),), base="#A5A6B4", trim="#8E8FA0", solec="#ECEBF2", tread="#C9C6D6", lining="#7E7F92", insole="#B9B9C6", shade="#CBC8E1", early=0, rows=7)
CLOG = replace(SLIPPER, kind="clog", paint="leather", gloss=.45, collar="turn", sole="wood", open=.16, studs=7, base="#4A3532", trim="#4A3532", solec="#D2A05F", tread="#8A6238", lining="#3A2A2A", insole="#A87C54", metal="#D9AE5C", shade="#D3CBDC",
               top=((-17, 2.75), (-15, 2.6), (-9, 2.5), (-1.5, 2.75), (4, 2.95), (7.5, 3.05)), low=((-17, 1.1), (-15.5, .55), (-13.5, .15), (-10.5, 0), (-7, 0), (-5.6, .35), (-4, 1.15), (-2, 1.35), (-.6, 1.2), (.2, .15), (1, 0), (7.5, 0)),
               ledge=(.26, .22, .20), rim=((-6.6, 8.6), (-4.6, 7.2), (-2.6, 5.1), (-1, 3.3), (7, 2.6)), lines=(Line("cap", ((-5, -8.6), (-2.6, -9.4), (0, -9.7), (2.6, -9.4), (5, -8.6)), (.22,)),))
SANDAL = Style(kind="sandal", gloss=.4, wide=.98, open=.25, sole="slab", heel=(), low=FLAT, collar="turn", base="#6B4638", solec="#46342F", tread="#33262A", insole="#8E6A55", lining="#57403A", metal="#C8BFAE",
               top=((-17, 2.1), (-15, 1.95), (-9, 1.95), (-1.5, 2.4), (4, 2.7), (7.5, 2.8)), ledge=(.42, .40, .30), point=-.02, early=0,
               ridge=((-15.8, 3.5), (-15.2, 4.35), (-14.2, 4.95), (-12.4, 5.35), (-10.2, 5.95), (-8.3, 6.85), (-6.9, 7.6), (-5.6, 8.4), (-4.4, 9.5), (-3.4, 10.7), (-2.7, 12.3), (-2.4, 14.5)),
               rim=((-10.4, 6.0), (-8.6, 5.3), (-6.8, 4.3), (-5, 3.1), (-4, 2.4), (7, 2.2)), throat=(-10.4, .12), shaft=((8, .16, .16, .16), (14, .16, .16, .16)), turn=(6.5, 10.0), rows=6)
VELCRO = replace(CANVAS_LOW, kind="velcro", paint="leather", gloss=.35, laces=(), tongue=(3.0, 1.2, 2.0, .3), eyelet=None, wide=1.08, point=-.10, fox=0, base="#C8414A", solec="#F3EAE0", tread="#D8C8B4", thread="#E88A88",
                 straps=(Strap(at=11.4, span=(-4.6, 4.9), w=1.9, thick=.36, color="base"), Strap(at=13.8, span=(-4.8, 5.1), w=1.9, thick=.36, color="base")), collar="puff",
                 lines=(Line("cap", ((-5, -10.4), (-2.6, -11.6), (0, -12.0), (2.6, -11.6), (5, -10.4)), (-.22,)), Line("side", ((7.6, 6.4), (4.4, 6.0), (2.4, 4.8), (1.8, 2.4)), (.24,))), lining="#E9DDD6")
CLOTH = Style(kind="cloth", paint="cloth", gloss=0, wide=1.02, point=-.02, sole="slab", heel=(), low=FLAT, collar="bind", base="#5C4A55", trim="#4B3B46", solec="#C9B8A4", tread="#A89682", lining="#7A6A70", insole="#B7A798",
              top=((-17, 1.75), (-15, 1.6), (-9, 1.6), (-1.5, 2.1), (4, 2.5), (7.5, 2.6)), ledge=(.20, .18, .18), shade="#CBC3DA",
              rim=((-7.4, 7.4), (-5, 6.2), (-2, 5.5), (2, 5.7), (5, 6.7), (7, 7.5)), throat=(-7.4, .10),
              lines=(Line("lt", ((0, 11.0), (1.8, 9.6), (3.6, 7.6), (5.2, 5.2)), ()),), rows=6)
EVA = Style(kind="eva", paint="rubber", gloss=.30, wide=1.08, point=-.12, sole="lug", lugs=8, notch=.42, heel=(), low=_LUG_LOW, top=_BOOT_TOP, ledge=(.22, .20, .20), collar="turn", base="#F3F2F7", trim="#F3F2F7", solec="#ECEAF3", tread="#C6C2D6",
            lining="#B9B5CC", insole="#CFCBDD", thread="#F3F2F7", shade="#CBC8E1", rim=((-4.8, 9.7), (-2, 8.3), (1.5, 7.9), (5, 8.3), (7, 8.8)), throat=(-4.8, .06),
            ridge=((-15.9, 4.6), (-15.5, 5.6), (-14.5, 6.35), (-12.4, 6.75), (-10.2, 7.1), (-8.3, 7.7), (-6.9, 8.4), (-5.6, 9.3), (-4.4, 10.3), (-3.4, 11.5), (-2.7, 13), (-2.4, 15)),
            lines=(Line("cap", ((-5, -10.6), (-2.6, -11.6), (0, -11.9), (2.6, -11.6), (5, -10.6)), ()), Line("side", ((-8.8, 7.4), (-6.2, 5.6), (-2, 5.0), (3, 5.4), (7.6, 5.8)), ())))

HIKER = replace(BOOT, kind="hiker", gloss=0, scuff=.6, base="#75604E", trim="#57493E", cap="#4A413B", solec="#443D3A", tread="#2E2928", lace="#A08D72", eyelet="#C0B296", thread="#B7A07E", wide=1.12,
                rim=((-3.2, 12.8), (0, 11.4), (3, 11.1), (7, 12.0)), laces=(11.8, .8, 5, 1.4, 1.9, True, 1.0, .32), tongue=(2.4, 1.3, 2.2, .36),
                lines=(Line("side", ((-7.3, 6.9), (-5.2, 4.3), (-2.2, 4.3), (-3.6, 8.0)), (-.2,), "stripe", loop=True), Line("side", ((-1.6, 8.2), (.2, 4.4), (4.6, 4.6), (5.6, 8.0), (2.6, 9.4)), (-.2,), "stripe", loop=True),
                       Line("cap", ((-5.2, -10.2), (-2.6, -11.8), (0, -12.3), (2.6, -11.8), (5.2, -10.2)), (-.22,), "cap"), BOOT.lines[0]), stripe="#4E4844")
WORK = replace(BOOT, kind="work", base="#574C44", trim="#8A7350", lace="#B09A74", scuff=.6, gloss=0, solec="#3A3331", tread="#2B2625", thread="#8E7C60", eyelet="#B59A62",
               lines=BOOT.lines + (Line("cap", ((-5, -11.0), (-2.6, -11.9), (0, -12.2), (2.6, -11.9), (5, -11.0)), (.22, -.22)),))

COURT = replace(CANVAS_LOW, kind="court", paint="leather", gloss=.12, collar="puff", wide=1.10, point=-.10, fox=0, perf=True, cols=36,
                rim=((-4.8, 9.9), (-3, 8.7), (-1, 7.9), (1.5, 7.7), (4.5, 8.5), (7, 9.6)),
                lines=(Line("cap", ((-5, -9.6), (-3.4, -11.2), (-1.6, -11.6), (0, -11.6), (1.6, -11.6), (3.4, -11.2), (5, -9.6)), (.22,)), CANVAS_LOW.lines[1],
                       Line("side", ((8.2, 6.4), (5.2, 6.2), (3.2, 5.0), (2.6, 2.6)), (.22,)), HEEL_STRIP),
                base="#F6F5FA", cap="#F6F5FA", lace="#FBFAFE", solec="#F7F6FA", tread="#D6D2E2", eyelet="#C9C5D8", lining="#C4C0D4", trim="#E8E6F0", shade="#CBC8E1")
STRIPE = Line("side", ((-6.0, 6.5), (-3.4, 2.4), (-1.0, 2.4), (-3.7, 7.2)), (), "stripe", loop=True)


def court(c, stripe=None, **k):
    """一双板鞋：换主色；给 stripe 就在侧面加一道斜条。"""
    li = {"lines": COURT.lines + (STRIPE,), "stripe": stripe} if stripe else {}
    return replace(COURT, **{**dict(base=c, trim=deep(c, .5), lining=mixhex(c, "#8A869C", .4), thread=lift(c, .4)), **li, **k})


_run = dict(sole="run two")
WEAR = {
    # 黑皮鞋
    "teacher_homeroom": OXFORD,
    "clocksmith": replace(OXFORD, base="#26242C", gloss=1.25),
    "crowd_office_m": replace(OXFORD, lines=OXFORD.lines[1:], base="#302C32", gloss=.8),
    "guard": replace(LOAFER, base="#2B2A32", wide=1.04),
    "station_staff": replace(LOAFER, base="#28262E"),
    "cafe_owner": replace(LOAFER, base="#37333A", wide=.96),
    "crowd_staff_m": replace(OXFORD, base="#322E33", gloss=.7),
    # 低跟鞋
    "nurse": PUMP,
    "crowd_office_f": replace(PUMP, base="#3B3036", solec="#2E262B", point=.26),
    # 帆布鞋
    "band_vocal": replace(CANVAS_HIGH, base="#B73F4C", trim="#A82F3E", thread="#F0B4B4"),
    "arcade_staff": replace(CANVAS_HIGH, base="#A03C6E", trim="#8C2560", thread="#E59AC4", fox=2),
    "librarian": replace(CANVAS_LOW, base="#7B6258", trim="#664F47", thread="#B79D90", lace="#F3EDE4", cap="#EFE8DA", solec="#EFE8DA"),
    "band_guitar": replace(CANVAS_LOW, base="#CDBBA2", trim="#B5A288", thread="#F2E8D8", fox=2, cap="#F3EDE0", solec="#F3EDE0"),
    "crowd_casual_f": replace(CANVAS_LOW, base="#B3BFD2", trim="#9AA8BE", stripe="#5B78B0", thread="#EEF3FA"),
    "crowd_mother": replace(CANVAS_LOW, base="#4C5670", trim="#3C455C", thread="#9AA5C0"),
    # 跑鞋、球鞋
    "reporter": replace(SNEAKER, base="#C3C4CE", cap="#AEB0BE", stripe="#E6E7EE", trim="#7F8296", solec="#EDEDF3", tread="#3C3C48", lace="#D4D5DE", lining="#8E90A0", ink="#4E4F60", **_run),
    "courier": replace(SNEAKER, base="#4B484F", cap="#5A5658", stripe="#77706C", trim="#6A5C50", solec="#A89886", tread="#4A4240", lace="#9A8C7C", lining="#3A3436", ink="#262226", thread="#8A7C70", worn=1.4, scuff=.6, shade="#CFC6D8", **_run),
    "clerk_day": COURT,
    "clerk_night": replace(SNEAKER, base="#343238", cap="#2A282E", stripe="#55535E", trim="#6C6A76", solec="#4A4852", tread="#26242A", lace="#26242A", lining="#3A3840", ink="#19171C", sole="bar two", shade="#D3CBDC"),
    "band_bass": court("#33313A", solec="#F2F1F6", tread="#33313A", outsole=.55, lace="#2A282E", eyelet="#5A5866", lining="#3A3840", shade="#D0CADC"),
    "crowd_casual_m": replace(SNEAKER, base="#5D6B80", cap="#EDECF2", stripe="#EDECF2", lace="#F6F5FA", ink="#2E3548", sole="bar"),
    "cap_kid": court("#4A6696", "#F6F5FA"),
    "crowd_kid_f": court("#EDB4C0", "#FBF8FB"),
    "crowd_kid_m": court("#739A8B", "#F6F5FA"),
    "crowd_staff_f": court("#E9E6EF", "#B4B8D0"),
    # 靴子
    "phone_master": HIKER,
    "scrap_seller": WORK,
    "accessory_owner": HEELED,
    "record_owner": replace(BOOT, base="#6B493B", trim="#B08660", laces=(), tongue=(), eyelet=None, gloss=.8, thread="#C08A62", collar="turn",
                            lines=(Line("side", ((-7.8, 8.0), (-6.0, 6.2), (-3.4, 5.4), (-1.6, 4.2), (-1.0, 2.6)), (-.22, -.42)), Line("side", ((2.6, 14.0), (2.2, 8), (1.6, 2.6)), (.22,)), HEEL_STRIP)),
    "photographer": replace(BOOT, base="#5E463C", trim="#B4957A", solec="#352C2C", gloss=.45),
    # 雨靴
    "gardener": replace(WELLIE, straps=(Strap(on="ring", path=((.10, 26.6), (.18, 26.65), (.28, 26.75), (.36, 26.8)), w=1.5, thick=.18, color="trim", buckle=.62, n=8),)),
    "ramen_uncle": replace(WELLIE, base="#34323C", trim="#4A4854", solec="#2A2830", tread="#211F26", lining="#3E3A44", collar="roll", gloss=1.0, rim=((-5, 25.6), (2, 25.3), (7, 25.1)),
                           lines=(Line("cap", ((-5.2, -9.6), (-2.6, -10.8), (0, -11.2), (2.6, -10.8), (5.2, -9.6)), ()),)),
    # 拖鞋
    "club_ai_head": SLIPPER,
    "book_owner": replace(SLIPPER, kind="mule", paint="leather", gloss=.45, collar="turn", base="#6B4336", trim="#6B4336", solec="#5A3D32", tread="#3E2C28", lining="#A88468", insole="#B08C6E", thread="#A87C60", shade="#D3CBDC",
                          top=((-17, 1.7), (-15, 1.55), (-9, 1.6), (-1.5, 2.2), (4, 2.6), (7.5, 2.7)), sole="welt", lines=(Line("cap", ((-5, -8.4), (-2.6, -9.6), (0, -10.0), (2.6, -9.6), (5, -8.4)), (.22, .42)),)),
    "landlord": replace(SLIPPER, kind="mule", paint="leather", gloss=.15, collar="turn", base="#6E4E60", trim="#6E4E60", solec="#4A4048", tread="#352E36", lining="#4E3C48", insole="#8A7480", flower=True, lines=(), shade="#D3CBDC",
                        rim=((-8.2, 7.4), (-6.2, 6.5), (-4, 5.0), (-2.2, 3.4), (7, 2.4)), throat=(-8.2, .08), open=.19),
    # 便鞋
    "homeware_boss": CLOG,
    "baker": replace(CLOG, base="#DDB277", paint="wood", gloss=0, studs=0, ink="#7A5430", lines=(), trim="#7A4A34", thread="#C08A62", point=-.14, wide=1.08, open=.20,
                     rim=((-10, 6.4), (-8, 5.5), (-5, 4.3), (-2.4, 3.0), (7, 2.6)), throat=(-10, .06), insole="#C99A62", lining="#8A6238",
                     top=((-17, 3.0), (-15, 2.8), (-9, 2.7), (-1.5, 2.85), (4, 3.0), (7.5, 3.1)), ledge=(.10, .10, .16), solec="#DDB277",
                     straps=(Strap(at=9.0, span=(-8.6, 8.6), w=2.9, thick=.22, lift=.08, color="#7A4A34", n=16, round=.1),)),
    "canteen_aunt": EVA,
    # 包头凉鞋
    "boutique_staff": replace(SANDAL, straps=(Strap(at=11.2, span=(-8.8, 8.8), w=1.9, thick=.22, lift=.05, n=16), Strap(on="ring", path=((.32, 7.6), (.25, 6.9), (.15, 7.3), (0, 7.7), (-.15, 7.3), (-.25, 6.9), (-.32, 7.6)), w=1.15, thick=.2, n=18),
                                      Strap(on="ring", path=((.17, 7.3), (.30, 8.7), (.42, 9.9), (.5, 10.3), (.58, 9.9), (.70, 8.7), (.83, 7.3)), w=1.1, thick=.2, buckle=.26, n=16, lift=.06))),
    "fortune": replace(SANDAL, base="#4A342F", solec="#3C2C2A", wide=.92, point=.12, open=.265, rim=((-11.2, 5.7), (-9.6, 5.0), (-7.8, 4.0), (-6, 3.0), (-5, 2.4), (7, 2.2)), throat=(-11.2, .14),
                       straps=(Strap(at=10.0, span=(-8.4, 8.4), skew=1.2, w=.78, thick=.18, lift=.04, n=14), Strap(at=10.8, span=(-8.4, 8.4), skew=-1.2, w=.78, thick=.18, lift=.08, n=14),
                               Strap(on="ring", path=((.5, 12.6), (.36, 12.2), (.18, 11.8), (0, 11.6), (-.18, 11.8), (-.36, 12.2), (-.5, 12.6)), w=.75, thick=.18, buckle=.22, n=20),
                               Strap(on="ring", path=((.02, 11.4), (.12, 9.2), (.24, 5.6), (.29, 2.9)), w=.72, thick=.18, n=8), Strap(on="ring", path=((.98, 11.4), (.88, 9.2), (.76, 5.6), (.71, 2.9)), w=.72, thick=.18, n=8)), metal="#D2A44E"),
    # 童鞋、布鞋
    "lost_child": VELCRO,
    "cat_granny": CLOTH,
    "crowd_granny": replace(CLOTH, base="#4A4650", trim="#3A3640", lines=(), solec="#EDE8E4", tread="#C9C0B8", rim=((-9, 6.5), (-7, 5.4), (-3, 4.9), (2, 5.3), (5, 6.4), (7, 7.2)), throat=(-9, .12)),
    "crowd_grandpa": replace(CLOTH, base="#33313A", trim="#26242B", solec="#F0EDEE", tread="#C9C3C6", lining="#E3DEDC", insole="#D9D3CE", wide=1.06, rim=((-8.4, 6.9), (-6, 5.7), (-3, 5.1), (2, 5.5), (5, 6.6), (7, 7.3)), throat=(-8.4, .10),
                             lines=(Line("lt", ((0, 13.5), (0.02, 9), (0, 4)), ()),)),
}
# 校服统一的棕色乐福鞋，减过面的
for _k in ("occult_head", "astro", "crowd_girl_a", "crowd_girl_b", "crowd_girl_c", "crowd_boy_a", "crowd_boy_b"):
    WEAR[_k] = replace(LOAFER, base="#5F4842", solec="#4B3935")


# 路人的换色
VARIANTS = {
    "crowd_office_m": [replace(WEAR["crowd_office_m"], base=c, solec=d) for c, d in (("#5A3F36", "#3A2A28"), ("#7A5238", "#4A3228"))],
    "crowd_office_f": [replace(WEAR["crowd_office_f"], base=c, solec=deep(c)) for c in ("#B59C88", "#7C3E48", "#3A4460")],
    "crowd_casual_f": [replace(WEAR["crowd_casual_f"], base=c, trim=deep(c, .6), thread=lift(c, .5)) for c in ("#D9A24A", "#7FA3C4", "#B45A5A")],
    "crowd_casual_m": [replace(WEAR["crowd_casual_m"], base=c, ink=inked(c)) for c in ("#3A3840", "#7A8A5C", "#A8604A")],
    "crowd_mother": [replace(WEAR["crowd_mother"], base=c, trim=deep(c, .6), thread=lift(c, .5)) for c in ("#D8CBB4", "#8A6A62", "#6B7F74")],
    "crowd_kid_f": [court(c, "#FBF8FB") for c in ("#C9BBDD", "#E6CD8A", "#C9686E")],
    "crowd_kid_m": [court(c, "#F6F5FA") for c in ("#4A6696", "#B8625A", "#4A4850")],
    "crowd_granny": [replace(WEAR["crowd_granny"], base=c, trim=deep(c, .7)) for c in ("#6E4E5A", "#4E5E58", "#5A4A40")],
    "crowd_grandpa": [court(c) for c in ("#6E6A72", "#4A5670")],
}


# ---- 袜子 -------------------------------------------------------------------------------------------
def knit(main, top, band=.014, sheer=.0, **k):
    """一种颜色的棉袜。top 是袜口离地（米，母版）；sheer 是撑薄透肉几成。"""
    light = float(rgb(main) @ [.3, .6, .1])
    kw = dict(main=main, dark=deep(main, .55 if light < .6 else .22), deep=deep(main, 1.0), sheer=mixhex(main, "#E8C4B4", sheer), glint=lift(main, .30), sock=top, band=band,
              sock_ink=hexa(rgb(inked(main)) * .75), sock_shade="#CFC8D8" if light < .5 else "#CBC8E1", hem_shadow=0, squeeze=.0010, bulge=.0010, cloth=.0014)
    return Sock(**{**kw, **k})


def tights(main, sheer):
    """连裤袜、丝袜：一直穿到裙子和安全裤里，不出皮肤。"""
    return knit(main, .792, .010, sheer, squeeze=0, bulge=0, cloth=.0004)


BARE = Sock(bare=True, sock=.792, band=.010, squeeze=0, bulge=0, cloth=0.0, main="#F6DCD0", dark="#EFCFC2", deep="#DDB1A4", sheer="#F6DCD0", glint="#FBE9E0", hem_shadow=0)
SHORT, MID, KNEE = .170, .235, .430
WHITE, NAVY, BLACK, GREY = "#F4F3F8", "#2E3350", "#34313A", "#6B6974"
SOCKS = {
    "teacher_homeroom": knit(GREY, MID), "guard": knit(NAVY, MID), "station_staff": knit(NAVY, MID), "clocksmith": knit("#4A4650", MID), "cafe_owner": knit(BLACK, MID),
    "crowd_office_m": knit("#3E3C48", MID), "crowd_staff_m": knit(BLACK, MID), "crowd_staff_f": knit(WHITE, SHORT),
    "nurse": tights("#E0C4B6", .35), "crowd_office_f": tights("#D9B9A9", .35),
    "band_vocal": knit(WHITE, .158), "arcade_staff": tights("#36333B", .22), "librarian": knit("#D9CDBB", MID), "band_guitar": knit(WHITE, MID),
    "crowd_casual_f": knit("#E9E4E0", SHORT), "crowd_mother": knit("#E4E1E8", SHORT),
    "reporter": knit(WHITE, .215, .020), "courier": knit("#4A4648", .135), "clerk_day": knit(WHITE, SHORT), "clerk_night": knit(BLACK, SHORT), "band_bass": knit(BLACK, SHORT),
    "crowd_casual_m": knit(WHITE, SHORT), "cap_kid": knit(WHITE, .175, .022), "crowd_kid_f": knit(WHITE, .20, .018), "crowd_kid_m": knit(WHITE, .20, .018),
    "phone_master": knit("#5A5650", MID), "scrap_seller": knit("#6A6250", MID), "accessory_owner": knit("#463F4C", .145), "record_owner": knit("#4A3A36", MID), "photographer": knit("#4E4A48", MID),
    "gardener": knit(WHITE, MID), "ramen_uncle": knit(GREY, MID), "club_ai_head": knit(NAVY, MID), "landlord": BARE, "book_owner": knit("#CDB9A2", MID),
    "homeware_boss": knit("#55525C", MID), "baker": BARE, "canteen_aunt": knit(WHITE, MID), "boutique_staff": BARE, "fortune": BARE,
    "lost_child": knit(WHITE, .185, .020), "cat_granny": knit("#DDD3C8", .24), "crowd_granny": knit("#CFC4BC", MID), "crowd_grandpa": knit("#8A8690", MID),
    # 穿校服乐福鞋的
    "occult_head": tights("#413C43", .20), "astro": knit(WHITE, KNEE, .022), "crowd_girl_a": legs.Style(), "crowd_girl_b": knit(WHITE, .195, .018), "crowd_girl_c": knit(NAVY, KNEE, .022),
    "crowd_boy_a": knit(WHITE, MID), "crowd_boy_b": knit(NAVY, MID),
}
