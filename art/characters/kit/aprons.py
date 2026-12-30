"""围裙和厨工服：挂脖、背带、半身三种围裙，食堂的白色短外套和套袖。

    w = closet.outfit(shirt=…, trousers=…, aprons=dict(st=aprons.WEAR["cafe_owner"]))
    w.parts = aprons.fit(w.parts, aprons.WEAR["cafe_owner"])   # 按这个人里面实际穿的衣服，把围裙撑到外面去（不调也能穿，厚衣服会顶出来）

曲面只有一张：Drape 从护胸上沿到下摆，按绕身体的弧长比例 t（0 正前，.25 左侧，±.5 正后）和高度取点，
围身、护胸、腰带、口袋、飘带都在它上面取位置，所以叠在一起的几层布间距处处一样。
折痕表同时推形体和画影子，坐标是 (离中线的比例, 从上到下的比例)。长度一律是米，折痕的宽和深是厘米。
"""
import functools
import os
from dataclasses import dataclass, replace

import numpy as np
from PIL import Image
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import map_coordinates

import body as B
import mesh
import parts as PT
import shirt as SR
from parts import Mat, Part

THICK = .0018                               # 布厚
TEX = 1024
GRID = .0225                                # 围身上一格多宽


@dataclass(frozen=True)
class Fold:
    """一条折痕。nodes 每行 (离中线的比例, 从上到下的比例, 齐边宽, 软边宽, 深, 影)，后四个是厘米、厘米、厘米、0–1；
    side 是齐边在哪侧，1 朝人物左边（正面看是画面右边）。"""
    nodes: tuple
    side: int = 1


# 长围裙：一大片从左胯斜着甩到下摆中间，另一侧一道窄的，两侧和下摆再散几道
LONG = (
    Fold(((.52, .20, .06, .2, 0, .1), (.44, .36, .10, 1.7, .22, .46), (.25, .66, .12, 4.0, .50, .52), (.02, 1.0, .12, 6.4, .90, .55)), -1),
    Fold(((-.66, .03, .08, .3, 0, .1), (-.59, .22, .12, 1.4, .25, .48), (-.50, .58, .14, 2.8, .55, .54), (-.45, 1.0, .14, 4.0, .95, .58)), 1),
    Fold(((-.24, .52, .05, .2, 0, .05), (-.20, .72, .10, 1.2, .25, .38), (-.17, 1.0, .12, 2.4, .70, .46)), -1),
    Fold(((.80, .10, .08, .2, 0, .1), (.74, .45, .12, 1.8, .40, .46), (.68, 1.0, .14, 3.4, .90, .54)), -1),
    Fold(((-.90, .14, .08, .2, 0, .1), (-.84, .55, .12, 1.7, .40, .44), (-.78, 1.0, .14, 2.8, .80, .52)), 1),
    Fold(((.43, .74, .05, .15, 0, .05), (.44, .87, .10, .9, .22, .34), (.46, 1.0, .12, 1.7, .50, .42)), 1),
)
# 短围裙：布短、垂不出大褶，两胯各斜一道，下摆微微张开
SHORT = (
    Fold(((.58, .04, .08, .3, 0, .1), (.44, .45, .12, 1.8, .25, .44), (.26, 1.0, .14, 4.0, .70, .52)), -1),
    Fold(((-.66, .02, .08, .3, 0, .1), (-.57, .40, .12, 1.4, .25, .44), (-.50, 1.0, .14, 2.8, .65, .52)), 1),
    Fold(((-.12, .50, .05, .15, 0, .05), (-.09, .76, .10, 1.0, .25, .34), (-.06, 1.0, .12, 1.9, .55, .44)), -1),
    Fold(((.88, .15, .06, .2, 0, .1), (.82, .60, .12, 1.2, .30, .40), (.77, 1.0, .14, 2.2, .55, .50)), -1),
    Fold(((-.90, .20, .06, .2, 0, .1), (-.85, .62, .12, 1.2, .30, .40), (-.80, 1.0, .14, 2.0, .55, .50)), 1),
)
# 腰带底下收进去的小褶
TUCKS = tuple(Fold(((u, 0, .10, a, .10, .62), (u + k * .010, l * .5, .10, a * 1.7, .16, .46), (u + k * .022, l, .03, .06, 0, .05)), s)
              for u, k, l, a, s in ((-.42, 1, .13, .28, -1), (-.24, 1, .08, .20, 1), (.17, -1, .10, .24, -1), (.38, -1, .15, .30, 1), (-.78, 1, .16, .26, 1), (.74, -1, .14, .28, -1)))
# 护胸（从腰往上数）：腰带勒出来的几道往上散，背带在两角各吊起一道
BIB = (
    Fold(((-.62, 0, .12, .35, .10, .60), (-.55, .16, .15, .9, .22, .46), (-.42, .36, .05, .15, 0, .05)), -1),
    Fold(((.58, 0, .12, .32, .10, .60), (.48, .20, .15, 1.0, .22, .46), (.34, .42, .05, .15, 0, .05)), 1),
    Fold(((.10, 0, .10, .25, .08, .50), (.12, .10, .10, .55, .14, .36), (.16, .22, .03, .08, 0, .05)), -1),
    Fold(((-.80, .55, .04, .1, 0, .05), (-.78, .78, .14, .7, .15, .32), (-.82, 1.0, .10, .3, .05, .22)), 1),
    Fold(((.82, .50, .04, .1, 0, .05), (.76, .76, .14, .8, .15, .34), (.80, 1.0, .10, .3, .05, .22)), -1),
)


@dataclass(frozen=True)
class Pocket:
    """贴袋。x 是中心离中线多远（both 时左右各一只），y 是袋口离腰线（护胸上的离护胸上沿）多远。"""
    x: float = 0.0
    y: float = .07
    w: float = .115
    h: float = .150
    both: bool = False
    bib: bool = False                       # 缝在护胸上
    split: tuple = ()                       # 袋子中间竖着缝几道，按宽度的比例
    slant: float = 0.0                      # 袋口外侧低多少
    rivet: bool = False                     # 袋口两角打铆钉


@dataclass(frozen=True)
class Style:
    """一件围裙。gap 是离身体多远：穿在衬衫外面用默认的，毛衣、作务衣外面再加一两厘米（fit 会自己补足）。"""
    gap: tuple = (.0190, .0150, .0190)      # 胸、腰、胯三处离身体多远
    waist: tuple = (1.0300, 1.0640)         # 腰带下沿、上沿
    drop: float = 0.0                       # 腰带前面比后面低多少（系在肚子底下）
    hem: float = .430
    hem_r: tuple = (.200, .168)             # 下摆半宽、半深
    hem_y: float = .006                     # 下摆中心比身体中线靠后多少
    flare: tuple = (.45, 2.2)               # 侧影：几成走弧线、弧线多急
    edge: tuple = (.32, .31)                # 围到哪：腰上、下摆处边缘的 t，.5 是在背后碰头
    back: tuple = ()                        # 另有一片后围身，从哪个 t 开始（腰、下摆）；侧面就成了开衩
    corner: float = 0.0                     # 下摆两角抹圆多少
    bib: tuple = ()                         # 护胸：(上沿高度, 上沿半宽, 底边到哪个 t, 腋下挖得多弯)；() 没有
    straps: str = ""                        # halter 挂脖，cross 背后打叉，straight 背后两条直的
    strap_w: float = .032
    strap_x: tuple = (.083, .070)           # 背带：过肩处、背后腰上离中线多远
    fix: str = ""                           # 背带和护胸怎么接：button 扣子，buckle 日字扣
    belt_from: float = 0.0                  # 腰带从哪个 t 开始露面，0 是整圈
    tie_w: float = .030                     # 背后系带多宽
    bow: str = "back"                       # back、front、"" 没有
    loop: float = .098                      # 蝴蝶结一只耳朵多长
    tail: tuple = (.230, .200)              # 左、右飘带多长
    pockets: tuple = ()
    tools: bool = False                     # 护胸兜里插手套和小铲
    folds: tuple = LONG
    fold: float = 1.0                       # 折痕起伏
    chains: bool = True                     # 下摆挂飘动链；盖在长裙外面时关掉，用 ride 跟着裙子走
    thigh: float = .35                      # 大腿最多带动几成
    lap: tuple = (0.0, 0.0)                 # 坐下时前面、两侧比大腿再高出多少：裤子厚就加，腿细裤子贴身就减
    coat: bool = False                      # 食堂的白色短外套、套袖
    skin: tuple = ()                        # 露出来的胳膊肘：(肤色, 背光色)；空着用 hands.Tone 默认的
    pattern: str = ""                       # dots 圆点，paint 溅满颜料
    weave: str = "canvas"                   # canvas、denim、plain
    dash: bool = False                      # 明线是一针一针的（粗线），不然是一道细线
    main: str = "#C9A06C"
    dark: str = "#A87E55"
    deep: str = "#7E5A48"                   # 折痕最深处
    inside: str = "#B48D61"
    tape: str = ""                          # 背带、腰带的颜色；空着和大身一样
    thread: str = "#8A6444"
    button: str = "#5A3B2C"
    second: str = "#FFFFFF"                 # 圆点的颜色
    ink: str = "#4A3028"
    shade: str = "#C3B4CE"
    seed: int = 3


# ---- 小工具 -------------------------------------------------------------------------------------------
def ramp(x, a, b):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a + (b - a) * t


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float) / 255


def bell(d, w):
    return np.clip(1 - (d / w) ** 2, 0, None) ** 2


def quads(I):
    """编号网格 -> 面。行从上往下、列从人物右手到左手（正面看从左到右）时朝外。"""
    I = np.asarray(I)
    return [[int(I[i, j]), int(I[i + 1, j]), int(I[i + 1, j + 1]), int(I[i, j + 1])] for i in range(len(I) - 1) for j in range(I.shape[1] - 1)]


def tris(I):
    """同上，拆成三角：两层布的对角线要切在同一边，不然折痕陡的地方里子会从面子里戳出来。"""
    return [t for a, b, c, d in quads(I) for t in ([a, b, c], [a, c, d])]


def grid_normals(P, wrap=False):
    a = np.gradient(P, axis=0)
    b = (np.roll(P, -1, 1) - np.roll(P, 1, 1)) if wrap else np.gradient(P, axis=1)
    return unit(np.cross(a, b))


# ---- 曲面 ----------------------------------------------------------------------------------------------
class Drape:
    """身体加松量、往下放成 A 字的光滑曲面。at(t, z, d)：d 往里多深，负的往外。"""
    DZ, NT = .005, 361

    def __init__(self, b, st):
        self.b, self.st = b, st
        self.zw = sum(st.waist) / 2                                          # 围身和护胸在腰带正中接上
        self.top = (st.bib[0] if st.bib else st.waist[1]) + .03
        self.z = np.arange(st.hem - .03, self.top + self.DZ, self.DZ)
        lim = np.array([self._lim(z) for z in self.z])                       # 半宽、前沿、后沿
        up = self.z > self.zw - st.drop / 2
        if st.bib and up.sum() > 3:                                          # 护胸是绷着的：腰窝那里悬空，不贴着身体凹进去
            for k, s, g in ((0, 1, .55), (1, -1, 1.0)):
                y = lim[up, k] * s
                hull = y.copy()
                zz = self.z[up]
                n = int(np.searchsorted(zz, st.bib[0] + .005))
                for i in range(n):
                    for j in range(i + 1, n):
                        m = slice(i, j + 1)
                        hull[m] = np.maximum(hull[m], np.interp(zz[m], zz[[i, j]], y[[i, j]]))
                lim[up, k] = s * (y + (hull - y) * g)
        low = self.z < self.zw
        w0 = np.array([np.interp(self.zw, self.z, lim[:, k]) for k in range(3)])
        w1 = np.array([st.hem_r[0], st.hem_y - st.hem_r[1], st.hem_y + st.hem_r[1]])
        sg = np.array([1, -1, 1])
        for i in np.nonzero(low)[0]:
            f = float(np.clip((self.zw - self.z[i]) / (self.zw - st.hem), 0, 1.06))
            a = mix(w0, w1, st.flare[0] * (1 - max(1 - f, 0) ** st.flare[1]) + (1 - st.flare[0]) * f)
            d = (a - lim[i]) * sg
            k = ramp(f, 0, .2)
            lim[i] = a + sg * .5 * (np.sqrt(d ** 2 + (.004 * k) ** 2) - d)   # 不够的地方撑到 lim，过渡是圆的
        zz = self.z[low]                                                     # 从胯上最宽的地方直直垂到下摆，不跟着腿收回去
        for k, s in enumerate(sg):
            y = lim[low, k] * s
            top, i = y.copy(), int(np.argmax(y * (zz > .82)))
            if y[0] < y[i]:
                y = top = np.maximum(y, np.interp(zz, zz[[0, i]], [y[i] - .002, y[i]]) * (zz <= zz[i]))
            for i in range(len(zz)):
                for j in range(i + 2, len(zz)):
                    m = slice(i, j + 1)
                    top[m] = np.maximum(top[m], np.interp(zz[m], zz[[i, j]], y[[i, j]]))
            lim[low, k] = s * (y + (top - y) * .9)
        a = np.linspace(-np.pi, np.pi, 1441)
        s, c = np.sin(a), np.cos(a)
        P, N, L = [], [], []
        for z, (w, yf, yb) in zip(self.z, lim):
            e = mix(2 / 2.25, 2 / 2.10, ramp(self.zw - z, 0, .25))
            y0 = mix(yf, yb, .48)
            q = np.stack([w * np.sign(s) * np.abs(s) ** e, y0 + np.where(c > 0, yf - y0, y0 - yb) * np.sign(c) * np.abs(c) ** e], -1)
            l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
            u = np.linspace(0, 1, self.NT)
            q = np.stack([np.interp(u, l / l[-1], q[:, i]) for i in (0, 1)], -1)
            g = np.roll(q[:-1], -1, 0) - np.roll(q[:-1], 1, 0)
            g = unit(np.concatenate([g, g[:1]]))
            P.append(q), N.append(np.stack([g[:, 1], -g[:, 0]], -1)), L.append(l[-1])
        self.P, self.N, self.L = np.array(P), np.array(N), np.array(L)

    def _lim(self, z):
        g = np.interp(z, [.92, self.zw - .01, self.zw + .055, 1.20], [self.st.gap[2], self.st.gap[1], max(self.st.gap[0], self.st.gap[1]) + .003, self.st.gap[0]])
        w, f, bk, y0 = self.b._t(np.clip(z * 100, 78, 133)) * .01
        return np.array([w + g, y0 - f - g, y0 + bk + g])

    def at(self, t, z, d=0.0):
        t, z, d = np.broadcast_arrays(np.asarray(t, float), np.asarray(z, float), np.asarray(d, float))
        c = np.stack([((z - self.z[0]) / self.DZ).ravel(), ((t + .5) % 1.0000001 * (self.NT - 1)).ravel()])
        get = lambda A: np.stack([map_coordinates(A[..., i], c, order=1, mode="nearest") for i in (0, 1)], -1).reshape(*t.shape, 2)
        p, n = get(self.P), unit(get(self.N))
        return np.concatenate([p - n * d[..., None], z[..., None]], -1)

    def around(self, z):
        return np.interp(z, self.z, self.L)

    def line(self, t):
        """腰线高度：前面可以低一些。"""
        return self.zw - self.st.drop * ramp(np.abs((np.asarray(t, float) + .5) % 1 - .5), .270, .100)

    def find(self, x, z):
        """正面离中线 x 米处的 t。"""
        t = np.linspace(0, .27, 200)
        return float(np.interp(x, self.at(t, z)[:, 0], t))


# ---- 一片布 ---------------------------------------------------------------------------------------------
class Sheet:
    """围身或护胸：u −1…1 从一边到另一边，f 0…1 从上（护胸是从腰）到头。x 是离中线的弧长，y 是离起点的距离，贴图按 (x, y) 画。"""

    def __init__(self, D, name, lo, hi, z, folds, length, sign=1, mid=0.0):
        self.D, self.name, self.lo, self.hi, self._z = D, name, lo, hi, z            # lo(f)、hi(f) 是两边的 t，z(t, u, f) 是高度
        self.folds, self.len, self.sign, self.mid = folds, length, sign, mid

    def t(self, u, f):
        a, b = self.lo(f), self.hi(f)
        return (a + b) / 2 + u * (b - a) / 2

    def z(self, u, f):
        return self._z(self.t(u, f), u, f)

    def half(self, f):
        """这一高度半幅布有多宽（米）。"""
        return (self.hi(f) - self.lo(f)) / 2 * self.D.around(self._z(self.t(0., f), 0., f))

    def fold(self, x, f):
        """(往外多少米, 影 0–1)。"""
        x, f = np.broadcast_arrays(np.asarray(x, float) * 100, np.asarray(f, float))
        h, tone = np.zeros(x.shape), np.zeros(x.shape)
        w = self.half(f) * 100
        for q in self.folds:
            n = np.array(q.nodes)
            g = PchipInterpolator(n[:, 1], n[:, [0, 2, 3, 4, 5]], extrapolate=False)(np.clip(f, n[0, 1], n[-1, 1]))
            on = ramp(f, n[0, 1] - .004, n[0, 1] + .001) * ramp(f, n[-1, 1] + .004, n[-1, 1] - .001) if n[-1, 1] < 1 else ramp(f, n[0, 1] - .004, n[0, 1] + .001)
            c, a, s, dep, k = np.moveaxis(g, -1, 0)
            d = (x - c * w) * q.side
            h += on * dep * (.55 * bell(d - a - 1.5, 2.2) - bell(d, np.where(d > 0, np.maximum(a * 1.5, 1.5), np.maximum(s * 1.2, 1.9))))
            m = ramp(d, a + .03, a - .03) * ramp(d, -s, -s * .25)
            tone = np.maximum(tone, on * k * m)
        return h * .01 * self.D.st.fold, tone

    def at(self, u, f, d=0.0, folds=True):
        u, f = np.broadcast_arrays(np.asarray(u, float), np.asarray(f, float))
        h = self.fold(u * self.half(f), f)[0] if folds else 0
        return self.D.at(self.t(u, f), self.z(u, f), d - h)

    def spot(self, x, y):
        """离中线 x、离起点 y（米）处的 (u, f)。"""
        f = np.asarray(y, float) / self.len
        return np.asarray(x, float) / self.half(f), f


# ---- 权重 ----------------------------------------------------------------------------------------------
BODY = ("Hips", "Spine", "Spine1", "Spine2", "Neck", "LeftShoulder", "RightShoulder", "LeftUpLeg", "RightUpLeg")


class Hang:
    """飘动链：前片、后片各挂几条，权重只看顶点在曲面上的位置，叠着的几层布一起动。"""

    def __init__(self, D, sheets, st):
        self.D, self.st, self.chains, self.sets = D, st, [], []
        self.long = st.hem < .60                                             # 到膝盖的：坐下时要从膝盖上折下来，多一节
        self.n = 4 if self.long else 3
        if not st.chains:
            return
        n = 0
        for s in sheets:
            e0, e1 = float(s.hi(0.)), float(s.hi(1.))
            if s.mid:                                                        # 后片：中间一对，边上一对
                ts = [-(.5 - s.lo(.6) % 1) * .82, -.045, .045, (.5 - s.lo(.6) % 1) * .82]
                ts = [.5 + q for q in ts]
            else:
                e = (e0 + e1) / 2
                ts = [q for q in (.055, .170, .285, .385) if q < e - .055] + [e - .012]
                ts = [-q for q in ts[::-1]] + ts
            self.sets.append((np.array(ts), len(self.chains)))
            for t in ts:
                c = (t + .5) % 1 - .5
                self.chains.append((c, s))
        half = {}
        for i, (c, s) in enumerate(self.chains):
            half.setdefault(round(abs(c), 4), len(half))
        self.names = [f"apron{half[round(abs(c), 4)]}_{'l' if c > 0 else 'r'}" for c, _ in self.chains]

    def zs(self, t, s):
        """节点高度。长的那几条前后不一样：坐下时前片先搭过大腿再垂，折在膝盖上的那处布比膝盖高，后面比膝盖低。"""
        z0, z1 = self.D.zw - .012, float(s.z(0., 1.)) + .002              # 腰带前面垂到肚子底下的，链子也从肚子上挂起，坐下时腰带才会跟着搭到腿上
        if not self.long:
            return np.array([z0, z0 + (z1 - z0) * .33, z0 + (z1 - z0) * .66, z1])
        c = np.cos(2 * np.pi * t)
        k = [mix(a, b_, abs(c)) for a, b_ in zip((.895, .715, .545), (.940, .785, .625) if c > 0 else (.860, .650, .480))]
        return np.array([z0, *np.minimum(np.maximum(k, z1 + np.array([.18, .12, .06])), z0 - np.array([.05, .12, .20])), z1])

    def weights(self, t, z, k):
        """第 k 片布上的点：(n, 身体骨数 + 链骨数)。"""
        t, z = np.asarray(t, float).ravel(), np.asarray(z, float).ravel()
        W = np.zeros((len(t), len(BODY) + self.n * len(self.chains)))
        if not self.chains:
            W[:, 0] = 1
            return W
        ts, first = self.sets[k]
        c = np.where(ts.mean() > .4, t % 1, t)
        u = np.interp(c, ts, np.arange(len(ts)))
        j = np.minimum(np.floor(u).astype(int), len(ts) - 2)
        a = 1 - (u - j)
        zz = np.array([self.zs((q + .5) % 1 - .5, self.chains[first][1]) for q in ts])
        zz = zz[j] * a[:, None] + zz[j + 1] * (1 - a)[:, None]
        sm = lambda up, dn: (lambda q: q * q * (3 - 2 * q))(np.clip((up - z) / (up - dn), 0, 1))
        q = sm(zz[:, 0] + .010, zz[:, 0] - .020)
        for i in range(1, self.n):
            q = q + sm(zz[:, i] + np.minimum(.055, .38 * (zz[:, i - 1] - zz[:, i])), zz[:, i] - np.minimum(.055, .38 * (zz[:, i] - zz[:, i + 1])))
        lo = np.clip(np.floor(q), 0, self.n - 1).astype(int)
        b = 1 - (q - lo)
        i, C = np.arange(len(t)), np.zeros((len(t), len(self.chains), self.n))
        hips = np.where(lo == 0, b, 0.)
        m = np.minimum(a, b)
        for jj, s, w in ((j, lo, m), (j, lo + 1, a - m), (j + 1, lo, b - m), (j + 1, lo + 1, 1 - np.maximum(a, b))):
            ok = s > 0
            C[i[ok], first + jj[ok], s[ok] - 1] += np.where(lo == 0, np.where(jj == j, a, 1 - a) * (1 - b), w)[ok]
        t1 = (t + .5) % 1 - .5
        leg = np.interp(np.abs(t1), [0, .042, .083, .125, .160, .20, .25, .32, .42, .46, .5], [0, .30, .68, .95, 1.0, .82, .60, .46, .46, .36, 0])
        leg = leg * self.st.thigh * ramp(z, .930, .775) * ramp(z, .500, .620)          # 膝盖以下不跟大腿：坐下时小腿那截是垂着的
        keep = 1 - leg
        W[:, 0] = hips * keep
        W[:, BODY.index("LeftUpLeg")] = np.where(t1 >= 0, leg, 0)
        W[:, BODY.index("RightUpLeg")] = np.where(t1 < 0, leg, 0)
        W[:, len(BODY):] = C.reshape(len(t), -1) * keep[:, None]
        return W

    def springs(self, W, n0):
        out = []
        for i, (t, s) in enumerate(self.chains):
            deep = self.st.gap[2] - .004 + mix(*self.st.lap, float(ramp(abs(t), .06, .18)))                                       # 链子走在布的里侧：搭在大腿上时，布比链子高出裤子那么厚
            pts = [tuple(float(v) for v in self.D.at(t, z, deep)) for z in self.zs(t, s)]
            c = abs(np.cos(2 * np.pi * t))
            r = mix(.030, .050, ramp(c, .2, .85)) if not self.long else mix(.052, .060, ramp(c, .2, .85))      # 长围裙离腿远一点：只有链子的节点碰得到腿，近了跑起来膝盖从两条链子中间顶出来
            feel = dict(kind="skirt", stiff=.72, drag=.45, gravity=.35, radius=round(float(r), 3), limit=80, hinge=True, inner=round(float(mix(.5, 3.0, c ** 1.5)), 2))
            if self.long:
                feel["wrap"] = True                                            # 坐下时裹着腿走，和 skirts 的长裙同一条规矩
            out.append(dict(name=self.names[i], parent="Hips", points=pts, w={k: W[:, n0 + self.n * i + k] for k in range(self.n)}, feel=feel))
        return out


def body_weights(p):
    """腰以上：分法和衬衫、开衫一样，几层衣服一起动。"""
    x, y, z = p[:, 0] * 100, p[:, 1] * 100, p[:, 2] * 100
    st = lambda a, b, q: ramp(q, a, b)
    W = np.zeros((len(p), len(BODY)))
    s1 = st(104.8, 109.6, z)
    s2 = np.minimum(s1, st(103.5, 113.5, z))
    s3 = np.minimum(s2, st(114., 124., z))
    ax = np.abs(x)
    nk = .45 * st(133.5, 139.5, z) * st(9, 5, ax)
    sh = s3 * SR._girdle(ax, y, z)
    W[:, 0], W[:, 1], W[:, 2], W[:, 3], W[:, 4] = 1 - s1, s1 - s2, s2 - s3, (s3 - sh) * (1 - nk), nk
    W[:, 5], W[:, 6] = np.where(x > 0, sh * (1 - nk), 0), np.where(x <= 0, sh * (1 - nk), 0)
    return W


# ---- 攒零件、排贴图 ----------------------------------------------------------------------------------------
class Cell:
    """贴图上的一格：里面按米说话，x 往右、y 往下。"""

    def __init__(self, x0, x1, y0, y1, res=1.0):
        self.x0, self.x1, self.y0, self.y1, self.res = x0, x1, y0, y1, res            # res 是比别的格子细几倍

    def size(self, s):
        return int(np.ceil((self.x1 - self.x0) * s * self.res)), int(np.ceil((self.y1 - self.y0) * s * self.res))


def pack(cells, size, gap=4):
    """按高度排架子，密度从高往低试，塞得下为止。"""
    s = 2600.
    while True:
        x = y = gap
        row, out = 0, {}
        for k, c in sorted(cells.items(), key=lambda q: -q[1].size(s)[1]):
            w, h = c.size(s)
            if x + w + gap > size:
                x, y, row = gap, y + row + gap, 0
            out[k] = (x, y)
            x, row = x + w + gap, max(row, h)
            if x > size or w + 2 * gap > size:
                y = 9e9
        if y + row + gap <= size:
            return s, out
        s *= .985


class Bag:
    """攒点、面、贴图坐标（格子名 + 米）、权重、描边、指定的法线。"""

    def __init__(self, nw):
        self.nw, self.n = nw, 0
        self.V, self.F, self.U, self.K, self.W, self.I, self.N = [], [], [], [], [], [], []
        self.back = set()                                                       # 里子的面号

    def add(self, v, f, cell, uv, w, ink=1.0, n=None):
        v = np.asarray(v, float).reshape(-1, 3)
        o, m = self.n, len(v)
        full = np.zeros((m, self.nw))
        full[:, :np.shape(w)[1]] = w
        self.V.append(v), self.U.append(np.asarray(uv, float).reshape(-1, 2)), self.K.extend([cell] * m), self.W.append(full)
        self.F += [[int(i) + o for i in q] for q in f]
        self.I.append(np.broadcast_to(ink, m).astype(float))
        self.N.append(np.full((m, 3), np.nan) if n is None else np.asarray(n, float).reshape(-1, 3))
        self.n += m
        return np.arange(o, o + m)

    def sheet(self, P, uv, w, cell, inside=None, thick=THICK, close=(1, 1, 1, 1), n=None, ink=1.0, relief=1.0):
        """有厚度的布：P (m,n,3) 是正面，inside 是里子的 (格子, uv)；close 上、右、下、左四边要不要包边。"""
        m, k = P.shape[:2]
        N = grid_normals(P)
        if np.abs(P[:, 0] - P[:, -1]).max() < 1e-5:                              # 首尾相接的一圈，接头两侧朝向一致
            N[:, 0] = N[:, -1] = unit(N[:, 0] + N[:, -1])
        O = self.add(P, tris(np.arange(m * k).reshape(m, k)), cell, uv, w, ink, n).reshape(m, k)
        w = np.asarray(w).reshape(m, k, -1)
        uv = np.asarray(uv, float).reshape(m, k, 2)
        Q = P - N * thick
        ic, iu = inside if inside else (cell, uv)
        first = len(self.F)
        I = self.add(Q, [q[::-1] for q in tris(np.arange(m * k).reshape(m, k))], ic, iu, w.reshape(m * k, -1), 0, None if n is None else -np.asarray(n)).reshape(m, k)
        if inside:
            self.back.update(range(first, len(self.F)))
        loops = [np.s_[0, ::-1], np.s_[::-1, -1], np.s_[-1, :], np.s_[:, 0]]                # 从外面看逆时针
        ends = {}
        for i, e in enumerate(loops):
            if not close[i]:
                continue
            a = P[e]
            back = {0: P[1, ::-1], 1: P[::-1, -2], 2: P[-2, :], 3: P[:, 1]}[i]
            o = unit(a - back)
            mid = a - N[e] * thick * .5 + o * min(thick * .35, .0010)
            ow, ou = w[e], uv[e]
            M = self.add(mid, [], cell, ou, ow, ink)
            E = self.add(Q[e], [], cell, ou, ow, 0)
            s = O[e]
            ends[i] = [(int(s[k]), int(M[k]), int(E[k])) for k in (0, -1)]
            for j in range(len(s) - 1):
                self.F += [[int(s[j + 1]), int(s[j]), int(M[j]), int(M[j + 1])], [int(M[j + 1]), int(M[j]), int(E[j]), int(E[j + 1])]]
        # 四角：两边的包边在角上各出去一点，中间补两个小三角
        for i, j in ((2, 1), (1, 0), (0, 3), (3, 2)):
            if close[i] and close[j]:
                (o, ma, e), mb = ends[i][1], ends[j][0][1]
                self.F += [[o, ma, mb], [ma, e, mb]]
        return O

    def tape(self, path, normal, width, thick, cell, w, skew=0.0, cross=(-1, -.84, 0, .84, 1), caps=True, x0=0.0, scale=1.0, ink=1.0):
        """一条带子：path (n,3) 中线，normal 正面朝向，width 每点多宽；截面是六边形带一条中线。贴图 x 沿长度。"""
        path, normal = np.asarray(path, float), unit(np.asarray(normal, float))
        n = len(path)
        width = np.broadcast_to(width, n)
        T = unit(np.gradient(path, axis=0))
        S = unit(np.cross(T, normal))                                                      # 正面看，沿 path 走时的左手边
        M = np.cross(S, T)
        c = np.array(cross)
        k = len(c)
        up = np.where(np.abs(c) == 1, 0, .5)
        ring = [(q, h) for q, h in zip(c, up)] + [(q, -h) for q, h in zip(c[::-1], up) if abs(q) < 1]
        l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
        g = np.linspace(0, 1, n) ** 6 * skew
        V = np.stack([path + S * (width * .5 * q)[:, None] + M * thick * h + T * (g * q)[:, None] for q, h in ring], 1)
        r = len(ring)
        Z = np.arange(n * r).reshape(n, r)
        F = [[Z[i, j], Z[i + 1, j], Z[i + 1, (j + 1) % r], Z[i, (j + 1) % r]] for i in range(n - 1) for j in range(r)]
        uv = np.stack([np.stack([x0 + l * scale + g * q, np.full(n, -q * .5) * np.minimum(width, 9)], -1) for q, h in ring], 1)
        if caps:
            for i, s in ((0, 1), (n - 1, -1)):
                for a in range(k - 1):
                    b1, b2 = (r - a) % r, r - a - 1
                    q = [Z[i, a], Z[i, a + 1], Z[i, b2 if b2 >= k - 1 else k - 1], Z[i, b1]]
                    q = [x for j, x in enumerate(q) if x != q[j - 1]]
                    F.append(q[::s])
        v = V.reshape(-1, 3)
        F = B.outward(v, F)
        return self.add(v, F, cell, uv.reshape(-1, 2), w(v) if callable(w) else np.repeat(np.asarray(w).reshape(n, -1), r, 0), ink)

    def lathe(self, c, n, up, prof, cell, w, seg=12, spin=0.0):
        """扣子、铆钉：prof 每行 (半径, 高)，最后一点收在中心。贴图格子里 (0,0) 是中心。"""
        n = unit(np.asarray(n, float))
        r = unit(np.cross(up, n))
        s = np.cross(n, r)
        a = np.arange(seg) * 2 * np.pi / seg + spin
        V = [c + (r * np.cos(a)[:, None] + s * np.sin(a)[:, None]) * q + n * h for q, h in prof[:-1]] + [(c + n * prof[-1][1])[None]]
        U = [np.stack([np.cos(a), -np.sin(a)], -1) * q for q, _ in prof[:-1]] + [np.zeros((1, 2))]
        m = len(prof) - 1
        F = [[i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j] for i in range(m - 1) for j in range(seg)]
        F += [[(m - 1) * seg + j, (m - 1) * seg + (j + 1) % seg, m * seg] for j in range(seg)]
        v = np.concatenate(V)
        return self.add(v, F, cell, np.concatenate(U), np.repeat(np.asarray(w).reshape(1, -1), len(v), 0))

    def part(self, name, mat, st, atlas, cells, hang=None, ink=None, extra=()):
        s, at = atlas
        v, uv, W, th, n = [np.concatenate(q) for q in (self.V, self.U, self.W, self.I, self.N)]
        px = np.zeros_like(uv)
        for k in set(self.K):
            i = np.array([q == k for q in self.K])
            c = cells[k]
            px[i] = np.array(at[k]) + (np.clip(uv[i], [c.x0, c.y0], [c.x1, c.y1]) - [c.x0, c.y0]) * s * c.res
        nn = PT.normals(v, self.F)
        ok = np.isfinite(n[:, 0])
        nn[ok] = n[ok]
        size = TEX
        bones = {k: W[:, i] for i, k in enumerate(BODY) if W[:, i].max() > 0}
        sp = (hang.springs(W, len(BODY)) if hang and hang.chains else []) + list(extra)
        return Part(name, v, self.F, mat, np.stack([px[:, 0] / size, 1 - px[:, 1] / size], -1), .0011, ink or st.ink, bones=bones, springs=sp, normals=nn, thin=th)


# ---- 做一件 --------------------------------------------------------------------------------------------
class Make:
    def __init__(self, b, st):
        self.b, self.st = b, st
        D = self.D = Drape(b, st)
        e, line = st.edge, D.line
        hem = lambda t, u, f: line(t) + (st.hem + st.corner * np.clip((np.abs(u) - .55) / .45, 0, 1) ** 2.4 - line(t)) * f
        L = float(D.zw - st.drop - st.hem)
        self.front = Sheet(D, "front", lambda f: -mix(*e, np.asarray(f, float)), lambda f: mix(*e, np.asarray(f, float)), hem,
                           st.folds + (TUCKS if st.belt_from == 0 else ()), L)
        self.sheets = [self.front]
        if st.back:
            k = st.back
            self.rear = Sheet(D, "rear", lambda f: mix(*k, np.asarray(f, float)), lambda f: 1 - mix(*k, np.asarray(f, float)), hem, SHORT + TUCKS[:4], float(D.zw - st.hem), mid=.5)
            self.sheets.append(self.rear)
        self.hang = Hang(D, self.sheets, st)
        self.nw = len(BODY) + self.hang.n * len(self.hang.chains) + 4                      # 最后四根是两条飘带
        if st.bib:
            zt, xt, tb, cut = st.bib
            ta = D.find(xt, zt)
            g = lambda f: ta + (tb - ta) * np.clip(1 - np.asarray(f, float), 0, 1) ** cut
            up = lambda t, u, f: line(t) + (zt - .004 * (1 - np.asarray(u) ** 2) - line(t)) * f
            self.bib = Sheet(D, "bib", lambda f: -g(f), g, up, BIB if st.belt_from == 0 else BIB[3:], float(zt - D.zw), -1)
        self.cells = {}
        self.bag = Bag(self.nw)                                                  # 围身和护胸要在同一件里：分开的话组装时会把护胸底边当成被围身盖住的剪掉
        self.extra = []
        self.form = SR.Form(b) if st.straps else None
        for i, s in enumerate(self.sheets):
            self._panel(s, i)
        if st.bib:
            self._bib()
        self._belt()
        for i, p in enumerate(st.pockets):
            self._pocket(i, p)
        if st.straps:
            self._straps()
        if st.bow:
            self._bow()
        if st.tools:
            self._tools()
        self.atlas = pack(self.cells, TEX)

    # 围身和护胸 ----
    def _grid(self, s, cols, rows):
        u = np.linspace(-1, 1, cols + 1)
        f = np.asarray(rows, float)
        U, F = np.meshgrid(u, f)
        P0, P = s.at(U, F, 0, False), s.at(U, F)
        sg = 1 if s is not getattr(self, "bib", None) else -1
        n = unit(grid_normals(P0) * .68 + grid_normals(P) * .32) * sg           # 折痕只露三成，明暗交界才干净
        x = U * s.half(F)
        return U, F, P, n, np.stack([x, F * s.len], -1)

    def _panel(self, s, i):
        w = max(float(s.half(0.)), float(s.half(1.)))
        cols, rows = max(int(round(2 * w / GRID / 2)) * 2, 12), max(int(round(s.len / .042)), 7)
        f = np.concatenate([[0, .05], np.linspace(.12, .975, rows - 1), [1.0]])
        U, F, P, n, uv = self._grid(s, cols, f)
        W = self.hang.weights(s.t(U, F), P[..., 2], i)
        self.cells[s.name] = Cell(-w - .002, w + .002, -.001, s.len + .003)
        self.cells.setdefault("in", Cell(0, .03, 0, .16, .5))
        inn = np.stack([.004 + (U + 1) * .011, .002 + F * .155], -1)
        self.bag.sheet(P, uv, W, s.name, ("in", inn), close=(0, 1, 1, 1), n=n)

    def _bib(self):
        s, st = self.bib, self.st
        w = float(max(s.half(0.), s.half(1.)))
        cols = max(int(round(2 * w / .019 / 2)) * 2, 10)
        U, F, P, n, uv = self._grid(s, cols, np.concatenate([[0, .025], np.linspace(.10, .97, 10), [1.0]]))
        P[0] = self.D.at(s.t(U[0], F[0]), P[0, :, 2] - .008, .0016)              # 底边掖进围身里面，两片的列数不一样，对着缝会漏
        self.cells["bib"] = Cell(-w - .002, w + .002, -.001, s.len + .003)
        inn = np.stack([.004 + (U + 1) * .011, .002 + F * .10], -1)
        r = np.s_[::-1]                                                          # 从上往下排，面才朝外
        self.bag.sheet(P[r], uv[r], body_weights(P[r].reshape(-1, 3)), "bib", ("in", inn[r]), close=(1, 1, 0, 1), n=n[r])

    # 腰带 ----
    def _belt(self):
        st, D = self.st, self.D
        hw, tw, e = (st.waist[1] - st.waist[0]) / 2, st.tie_w / 2, st.edge[0]
        full = st.belt_from == 0
        mid = 0. if st.bow == "front" else .5                                      # 接头藏在结底下
        ends = (mid - 1, mid) if full else (st.belt_from, 1 - st.belt_from)
        n = max(int(round((ends[1] - ends[0]) * float(D.around(D.zw)) / .021)), 8)
        t = np.linspace(*ends, n + 1)
        c = (t + .5) % 1 - .5
        k = ramp(np.abs(c), e - .015, e + .035) if full and not st.back else np.full(n + 1, 0. if full else 1.)
        h = mix(hw, tw, k)
        q = np.array([1, .9, 0, -.9, -1.])
        z = D.line(c) + q[:, None] * h
        bulge = np.array([0, .0006, .0012, .0006, 0])[:, None]
        P = D.at(c, z, -.0030 - bulge)
        l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[2], axis=0), axis=1))])
        self.cells["belt"] = Cell(-.002, l[-1] + .002, -hw - .001, hw + .001)
        uv = np.stack([np.repeat(l[None], 5, 0), -q[:, None] * np.repeat(h[None], 5, 0)], -1)
        W = np.zeros((5 * (n + 1), self.nw))
        W[:, 0] = 1
        if st.drop:
            k = np.repeat(ramp(np.abs(c), e + .06, e)[None], 5, 0).reshape(-1, 1)
            w = self.hang.weights(np.repeat(c[None], 5, 0), z, 0)
            W *= 1 - k
            W[:, :w.shape[1]] += w * k
        N = unit(grid_normals(P) * [1, 1, .3])
        self.bag.sheet(P, uv, W, "belt", thick=.0022, close=(1, not full, 1, not full), n=N)
        self.belt_len = l[-1]

    # 口袋 ----
    def _pocket(self, i, p):
        st = self.st
        s, bag = self.bib if p.bib else self.front, self.bag
        name = f"pocket{i}"
        self.cells[name] = Cell(-p.w / 2 - .002, p.w / 2 + .002, -.002, p.h + .002)
        nx, ny = max(int(round(p.w / .016)), 6), max(int(round(p.h / .022)), 5)
        for side in ((1, -1) if p.both else (1,)):
            a = np.concatenate([[-1, -.95], np.linspace(-.80, .80, nx - 3), [.95, 1]])
            v = np.concatenate([[0, .035], np.linspace(.16, .84, ny - 3), [.955, 1]])
            A, V = np.meshgrid(a, v)
            r = min(.10, .010 / p.w) * np.clip((V - .82) / .18, 0, 1) ** 2                         # 底下两角抹圆
            x = side * p.x + A * (1 - r * np.abs(A) ** 4) * p.w / 2
            low = p.slant * (A * side + 1) / 2 * (1 - V)
            y = p.y + V * p.h + low
            y = (s.len - y) if p.bib else y
            u, f = s.spot(x, y)
            puff = .0024 * (1 - V) ** 1.5 * (1 - A ** 4) + .0010 * (1 - A ** 2) * (1 - V)      # 袋口微微张开
            edge = np.maximum(np.abs(A), V)
            lift = np.where(edge > .99, .0012, .0026) + np.where(edge > .99, 0, puff)
            lift = np.where((V < .01) & (np.abs(A) < .99), .0026 + puff, lift)
            P = s.at(u, f, -lift)
            uv = np.stack([A * p.w / 2, V * p.h], -1)
            w = body_weights(P.reshape(-1, 3)) if p.bib else self.hang.weights(s.t(u, f), s.z(u, f), 0)
            n0 = grid_normals(s.at(u, f, 0, False))
            n = unit(n0 * .7 + grid_normals(P) * .3)
            I = bag.add(P, quads(np.arange(P.shape[0] * P.shape[1]).reshape(P.shape[:2])), name, uv, w, np.where(edge > .99, 1, .8).ravel(), n).reshape(P.shape[:2])
            # 袋口往里翻一道
            Q = s.at(u[1], f[1], -np.where(np.abs(a) > .99, .0012, .0008))
            o = P[0] - unit(grid_normals(P)[0]) * .0012 + [0, 0, .0003]
            W0 = np.asarray(w).reshape(*P.shape[:2], -1)
            m = bag.add(np.concatenate([o, Q]), [], name, np.concatenate([uv[0], uv[1]]), np.concatenate([W0[0], W0[1]]), 0)
            k = len(a)
            for j in range(k - 1):
                bag.F += [[int(I[0, j]), int(I[0, j + 1]), int(m[j + 1]), int(m[j])], [int(m[j]), int(m[j + 1]), int(m[k + j + 1]), int(m[k + j])]]
            if p.rivet:
                for q in (-1, 1):
                    uu, ff = s.spot(side * p.x + q * (p.w / 2 - .009), (s.len - p.y - .010) if p.bib else p.y + .010 + p.slant * (q * side + 1) / 2)
                    self._stud(bag, s, float(uu), float(ff), -.0030, .0042, 0 if not p.bib else None)

    def _stud(self, bag, s, u, f, d, r, k):
        """铆钉。"""
        self.cells["metal"] = Cell(-.012, .012, -.012, .012, 1.4)
        c, n = s.at(u, f, d), s.at(u, f, d - 1) - s.at(u, f, d)
        w = body_weights(c[None]) if k is None else self.hang.weights([s.t(u, f)], [c[2]], k)
        bag.lathe(c, n, np.array([0, 0, 1.]), [(r, 0), (r * .92, .0012), (r * .5, .0018), (0, .0020)], "metal", w, 8)

    # 背带 ----
    def _path(self, pts, off, n=26, hold=2):
        """过肩的带子：控制点贴到身体外面 off 处，再绷紧（来回抹匀、贴回去）。前 hold 个点已经在护胸上，不动。"""
        F, cm = self.form, 100
        P = np.asarray(pts, float) * cm
        head = P[:hold].copy()
        P[hold:] = F.put(P[hold:], off * cm, 12)
        q = mesh.catmull(P, n)
        d = np.linalg.norm(q[:, None] - head[None], axis=-1).min(1)
        free = ramp(d, .5, 6.)[:, None]
        for _ in range(30):
            r = q.copy()
            r[1:-1] = (q[:-2] + q[2:]) / 2
            r = q + (r - q) * .6 * free
            g = F.put(r, off * cm, 2)
            dist = F.at(r)[0][:, None]
            q = np.where((free > .02) & (dist < off * cm), r + (g - r) * free, r)            # 只往外推，悬空的地方留着
            q[0], q[-1] = P[0], q[-1]
        q = SR.along(q, np.linspace(0, 1, n))
        return q / cm, unit(F.at(q)[1])

    def _straps(self):
        st, s, D = self.st, self.bib, self.D
        zt, xt = st.bib[:2]
        off = min(st.gap[0], .024) * .36 + .0040
        xs, xb = st.strap_x
        x0 = xt - st.strap_w * .62
        flip = np.array([-1, 1, 1.])
        L = []
        for side in (1, -1):
            f1, f0 = 1 - .028 / s.len, 1 - .002 / s.len
            a, b_ = [s.at(x0 / float(s.half(f)), f, d) for f, d in ((f1, .0062), (f0, .0036))]
            zw = float(D.line(.5))
            top = [(mix(x0, xs, .5), -.075, 1.290), (xs, -.040, 1.325), (xs, .018, 1.350)]
            if st.straps == "halter":
                xs2 = xs - .014
                rest = [(mix(x0, xs, .6), -.075, 1.290), (xs + .001, -.040, 1.325), (xs2 + .004, .008, 1.352), (xs2 - .001, .038, 1.356), (.048, .074, 1.355), (.024, .093, 1.350), (0, .097, 1.349), (-.024, .093, 1.350), (-.048, .074, 1.355)]
            elif st.straps == "cross":
                rest = top + [(xs * .93, .075, 1.315), (xs * .60, .105, 1.260), (-.002, .115, 1.192), (-xb * .72, .100, 1.110)]
            else:
                rest = top + [(xs * .95, .075, 1.315), (xs * .84, .105, 1.250), (mix(xb, xs, .4), .110, 1.150), (xb, .100, 1.090)]
            P, N = self._path([a, b_, *rest], off, 44 if st.straps == "halter" else 30)
            if st.straps == "halter":                                              # 多走过后中一段再剪掉，接头才是平的
                k = int(np.argmax((P[:, 1] > .05) & (P[:, 0] <= 0)))
                P, N = P[:k + 1].copy(), N[:k + 1].copy()
                P[-1] = P[-2] + (P[-1] - P[-2]) * P[-2, 0] / max(P[-2, 0] - P[-1, 0], 1e-6)
                P[-1, 0] = 0
                N[-1] = unit(N[-1] * [0, 1, 1])
            if st.straps != "halter":                                              # 下头塞进背后的腰带里
                t = .5 - (xb if st.straps == "straight" else -xb) / float(D.around(zw))
                e = D.at(t, np.array([zw + .030, zw + .004]), np.array([.0004, .0010]))
                q = np.concatenate([P[:-3], e])
                P = mesh.catmull(q, 32)
                N = unit(self.form.at(P * 100)[1])
            n = len(P)
            N[:2] = unit(s.at(0., f1, -1.) - s.at(0., f1, 0.))
            for _ in range(3):
                N[1:-1] = unit(N[:-2] + N[1:-1] * 2 + N[2:])
            over = 0
            if st.straps == "cross":                                              # 交叉的地方一条压着另一条
                over = .0012 * side * np.exp(-((P[:, 2] - P[np.argmin(np.abs(P[:, 0]) + (P[:, 1] < .03) * 9), 2]) / .035) ** 2) * (P[:, 1] > .03)
            P = P + N * np.reshape(over, (-1, 1))
            if side < 0:
                P, N = P * flip, N * flip
            if st.straps == "halter" and side < 0:                                 # 挂脖是一整条
                P, N = np.concatenate([L[0][0], P[::-1][1:]]), np.concatenate([L[0][1], N[::-1][1:]])
                N[n - 1] = unit(N[n - 1] * [0, 1, 1])
                L = [(P, N)]
            else:
                L.append((P, N))
        m = max(np.linalg.norm(np.diff(P, axis=0), axis=1).sum() for P, _ in L)
        self.cells["strap"] = Cell(-.002, m + .002, -st.strap_w / 2 - .001, st.strap_w / 2 + .001)
        for P, N in L:
            w = st.strap_w
            if st.straps == "halter":                                              # 绕到颈后收窄，藏在领子底下
                w = w * mix(.60, 1.0, ramp(P[:, 1], .040, -.030))
            self.bag.tape(P, N, w, .0020, "strap", body_weights)
        self.strap_paths = L
        for side in (1, -1):
            if st.fix == "button":
                self.cells["button"] = Cell(-.011, .011, -.011, .011, 2.0)
                f = 1 - .017 / s.len
                u = side * x0 / float(s.half(f))
                c, n = s.at(u, f, -.0002), s.at(u, f, -1.) - s.at(u, f, 0.)
                r = .0096
                self.bag.lathe(c, n, np.array([0, 0, 1.]), [(r * .9, 0), (r, .0012), (r * .94, .0028), (r * .74, .0032), (r * .60, .0024), (0, .0024)], "button", body_weights(c[None]), 14)
            if st.fix == "buckle":
                self._buckle(side, x0)

    def _buckle(self, side, x0):
        """日字扣：护胸上沿伸出来一截布襻，背带穿过去再折回来。"""
        s, st = self.bib, self.st
        self.cells["metal"] = Cell(-.012, .012, -.012, .012, 1.4)
        P, N = next((P, N) for P, N in self.strap_paths if P[0, 0] * side > 0 or st.straps == "halter")
        if st.straps == "halter" and side < 0:
            P, N = P[::-1], N[::-1]
        l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        at = lambda q, A: np.array([np.interp(q, l, A[:, i]) for i in range(3)])
        c, n = at(.060, P), unit(at(.060, N))
        T = unit(at(.070, P) - at(.050, P))
        S = unit(np.cross(T, n))
        n = np.cross(S, T)
        w, h, bar = st.strap_w / 2 + .0035, .0135, .0020
        c = c + n * .0032
        loop = [(-w, -h), (w, -h), (w, h), (-w, h)]
        pts, ro = [], .004
        for k, (x, y) in enumerate(loop):
            sx, sy = np.sign(x), np.sign(y)
            order = [(x, y - sy * ro), (x - sx * ro * .3, y - sy * ro * .3), (x - sx * ro, y)]
            pts += order[::-1] if k % 2 else order
        pts = np.array(pts)
        ring = c + S * pts[:, :1] + T * pts[:, 1:]
        m = len(ring)
        tn = unit(np.roll(ring, -1, 0) - np.roll(ring, 1, 0))
        o = np.cross(tn, n)
        prof = np.array([(1, 0), (0, 1), (-1, 0), (0, -1)]) * bar
        V = np.stack([ring + o * a + n * b_ * .8 for a, b_ in prof], 1).reshape(-1, 3)
        F = [[i * 4 + j, ((i + 1) % m) * 4 + j, ((i + 1) % m) * 4 + (j + 1) % 4, i * 4 + (j + 1) % 4] for i in range(m) for j in range(4)]
        self.bag.add(V, B.outward(V, F), "metal", np.tile([[.004, -.004], [-.004, -.006], [.002, .004], [.006, .006]], (m, 1)), body_weights(V))
        bp = np.array([c - S * w - n * .0002, c - S * w * .4 + n * .0008, c + S * w * .4 + n * .0008, c + S * w - n * .0002])
        self.bag.tape(bp, np.repeat(n[None], 4, 0), .0042, .0030, "metal", body_weights, cross=(-1, 0, 1), x0=-.006, scale=.2)
        # 折回来压在上面的一截
        q = np.linspace(.064, .098, 5)
        self.bag.tape(np.array([at(k, P) + unit(at(k, N)) * .0024 for k in q]), np.array([at(k, N) for k in q]), st.strap_w * .97, .0020, "strap", body_weights, x0=.03)

    # 蝴蝶结 ----
    def _bow(self):
        st, D = self.st, self.D
        t0 = 0. if st.bow == "front" else .5
        z0 = float(D.line(t0))
        c = D.at(t0, z0, -.0052)
        n = np.array([0, -1., 0]) if t0 == 0 else np.array([0, 1., 0])
        r = np.array([1., 0, 0]) if t0 == 0 else np.array([-1., 0, 0])             # 从外面看的右手边
        up = np.array([0, 0, 1.])
        k = st.loop / .098
        local = lambda q: c + r * np.asarray(q)[..., :1] + n * np.asarray(q)[..., 1:2] + up * np.asarray(q)[..., 2:3]
        w = st.tie_w
        # 两只耳朵：带子出去、折回来，竖着的宽度在梢头最大，往下耷拉
        prof_w = np.array([.42, .62, .98, 1.22, 1.30, 1.22, .98, .62, .42]) * w * 1.12
        for s, tilt, big in ((1, 0., 1.0), (-1, .004, .95)):
            q = np.array([(.004, .0070, .003), (.022, .0150, .006), (.052, .0230, .005), (.082, .0200, -.003), (.098, .0095, -.011),
                          (.086, .0005, -.016), (.056, -.0005, -.013), (.024, .0010, -.005), (.004, .0010, -.001)])
            q = q * [k * big, 1.0, 1.0 * k] + np.array([0, 0, 1.]) * (-tilt * q[:, :1] / .098)
            q[:, 0] *= s
            P = local(q)
            P = mesh.catmull(P, 17)
            L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
            ww = np.interp(np.linspace(0, 1, 17), np.linspace(0, 1, 9), prof_w)
            T = unit(np.gradient(P, axis=0))
            side = unit(np.repeat((up + r * s * .30)[None], 17, 0) - T * (T @ (up + r * s * .30))[:, None])   # 耳朵的宽边略朝外倒
            N = unit(np.cross(side, T))
            self.cells["loop"] = Cell(-.002, .235 * max(k, 1) + .002, -.026, .026)
            self.bag.tape(P, N, ww, .0018, "loop", np.ones((17, 1)), scale=.235 * max(k, 1) / L[-1], cross=(-1, -.86, -.3, .3, .86, 1))
        # 飘带：从结底下出来，贴着后面垂下去
        self.cells["tail"] = Cell(-.002, max(st.tail) + .012, -w * .72, w * .72)
        for i, (s, ln) in enumerate(zip((1, -1), st.tail)):
            m = 11
            g = np.linspace(0, 1, m)
            z = z0 - .004 - g * ln
            x = s * (.007 + .038 * g ** .8 * (ln / .23) + .006 * np.sin(g * 5.5 + i))
            t = t0 + x * (r[0]) / D.around(z)
            P = D.at((t + .5) % 1 - .5, z, -(.0070 + .0060 * ramp(g, 0, .25) + .0050 * np.sin(g * 6 + i * 2) * g))
            P[0] = c + n * .0040 + r * s * .004 - up * .004
            N = unit(np.repeat(n[None], m, 0) + r * s * .25 * np.cos(g * 5 + i)[:, None] * g[:, None])
            ww = w * np.interp(g, [0, .12, .4, 1], [.50, .74, 1.0, 1.18])
            pts = np.array([P[0], P[5], P[-1]])
            a, b_ = ramp(g, .0, .30), ramp(g, .32, .72)
            sw = np.stack([a - b_, b_], 1)
            WW = np.zeros((m, self.nw))
            WW[:, 0] = 1 - a
            WW[:, -4 + 2 * i:self.nw - 4 + 2 * i + 2] = sw
            self.bag.tape(P, N, ww, .0016, "tail", WW, skew=.010 * s)
            nm = "apron_tail_" + ("l" if s * r[0] > 0 else "r")
            self.extra.append((dict(name=nm, parent="Hips", points=[tuple(map(float, q_)) for q_ in pts], feel=dict(kind="skirt", stiff=.55, drag=.40, gravity=.35, radius=.014, limit=50)), i))
        # 结：一截竖着裹过来的带子
        a = np.linspace(-1, 1, 7)
        P = local(np.stack([a * 0, .0118 * np.sqrt(np.clip(1 - np.abs(a) ** 2.6, 0, 1)) + .0010, a * w * .56], -1))
        N = unit(n + up * (np.sign(a) * np.abs(a) ** 3 * 1.6)[:, None])
        self.cells["knot"] = Cell(-.002, .052, -.016, .016)
        self.bag.tape(P, N, w * np.array([.62, .74, .84, .88, .84, .74, .62]), .0040, "knot", np.ones((7, 1)), scale=.048 / np.linalg.norm(np.diff(P, axis=0), axis=1).sum(), cross=(-1, -.7, 0, .7, 1))

    # 手套和小铲 ----
    def _tools(self):
        """大兜左半边搭着一副手套（指头朝外耷拉着），右半边插一把小铲，露出木柄和铲肩。"""
        s, B_ = self.bib, self.bag
        self.cells.update(glove=Cell(0, .060, -.012, .012), wood=Cell(0, .040, -.010, .010), steel=Cell(0, .040, -.016, .016))

        def on(x, y, d):
            u, f = s.spot(x, s.len - np.asarray(y, float))
            return s.at(u, f, -np.asarray(d, float))
        nrm = lambda x, y: unit(on(x, y, 1.) - on(x, y, 0.))

        def tube(P, r, flat, cell, uv, seg=8, n=None):
            """两头收圆的管子；flat 是厚度比宽度扁多少。"""
            P = np.asarray(P, float)
            T = unit(np.gradient(P, axis=0))
            n = nrm(np.zeros(1), np.array([.12]))[0] if n is None else n
            S = unit(np.cross(T, n))
            M = np.cross(S, T)
            a = np.arange(seg) * 2 * np.pi / seg
            V = (P[:, None] + S[:, None] * (np.cos(a) * r[:, None])[..., None] + M[:, None] * (np.sin(a) * r[:, None] * flat)[..., None])
            k = len(P)
            F = [[i * seg + j, (i + 1) * seg + j, (i + 1) * seg + (j + 1) % seg, i * seg + (j + 1) % seg] for i in range(k - 1) for j in range(seg)]
            v = np.concatenate([V.reshape(-1, 3), P[:1], P[-1:]])
            F += [[j, (j + 1) % seg, k * seg] for j in range(seg)] + [[(k - 1) * seg + (j + 1) % seg, (k - 1) * seg + j, k * seg + 1] for j in range(seg)]
            g = np.linspace(uv[0], uv[1], k)
            U = np.concatenate([np.stack([np.repeat(g[:, None], seg, 1), np.repeat(np.cos(a)[None] * uv[2], k, 0)], -1).reshape(-1, 2), [[uv[0], 0], [uv[1], 0]]])
            B_.add(v, B.outward(v, F), cell, U, body_weights(v))
        y0 = .112
        q = np.linspace(0, 1, 7)
        for lay, dx, dy in ((0, .010, -.006), (1, 0., 0.)):                          # 两只叠着，底下那只露出一点边
            for i, (x, l, a) in enumerate(((-.0700, .046, -.13), (-.0545, .059, -.05), (-.0385, .062, .03), (-.0235, .051, .14))):
                if lay == 0 and i < 2:
                    continue
                d = np.interp(q, [0, .2, .45, 1], [.0050, .0125, .0140, .0105]) + (.0035 if lay else -.002)
                P = on(x + dx + a * q * l, y0 - .012 + dy + q * (l + .012), d)
                tube(P, .0076 * np.array([.90, .96, 1, .98, .96, .88, .50]), .82, "glove", (.012, .058, .010))
            P = on(np.full(6, -.0465 + dx), y0 - .024 + dy + np.linspace(0, .026, 6), np.array([.0035, .0055, .0075, .0090, .0098, .0092]) + (.002 if lay else 0))
            tube(P, np.array([.024, .0285, .0305, .0310, .0305, .0250]), .22, "glove", (.001, .013, .010), 12)
        P = on(np.array([-.066, -.074, -.078, -.079]), y0 - .016 + np.array([0, .008, .018, .028]), np.array([.009, .013, .013, .0105]))
        tube(P, np.array([.0070, .0082, .0080, .0045]), .85, "glove", (.012, .058, .010))
        x = np.linspace(.049, .056, 9)
        y = y0 - np.linspace(.008, .082, 9)
        tube(on(x, y, .0125), np.array([.0062, .0070, .0088, .0098, .0100, .0102, .0104, .0100, .0062]), 1.0, "wood", (.001, .039, .009), 10)
        tube(on(np.linspace(.0475, .0495, 4), y0 + np.array([.010, .002, -.006, -.012]), .0118), np.array([.0052, .0056, .0062, .0066]), 1.0, "steel", (.001, .012, .004), 8)
        g, h = np.meshgrid(np.linspace(-1, 1, 7), np.linspace(0, 1, 4))
        P = on(.0465 + g * np.interp(h, [0, .35, 1], [.010, .0225, .0245]), y0 - .017 + h * .032, .0052 + .0030 * (1 - g * g))
        B_.sheet(P, np.stack([.014 + h * .024, g * .014], -1), body_weights(P.reshape(-1, 3)), "steel", thick=.0014)

    def parts(self):
        st, H = self.st, self.hang
        ex = []
        W = np.concatenate(self.bag.W)
        for d, i in self.extra:
            ex.append(dict(d, w={k: W[:, self.nw - 4 + 2 * i + k] for k in range(2)}))
        p = self.bag.part("apron", "aprons", st, self.atlas, self.cells, H, extra=ex)
        # 里子单独一件，材质不算布：不然组装时会以为整件围裙是穿在裙子里面的，把面子剪出洞
        back = _only(p, "apron_in", [i in self.bag.back for i in range(len(p.f))])
        return [_only(p, "apron", [i not in self.bag.back for i in range(len(p.f))]), replace(back, mat="aprons_in")]


def _only(p, name, keep):
    """只留 keep 的面。"""
    f = [q for q, k in zip(p.f, keep) if k]
    ids = np.unique(np.concatenate(f))
    new = np.zeros(len(p.v), int)
    new[ids] = np.arange(len(ids))
    return replace(p, name=name, v=p.v[ids], f=[[int(new[i]) for i in q] for q in f], uv=p.uv[ids], normals=p.normals[ids], thin=p.thin[ids],
                   bones={k: v[ids] for k, v in p.bones.items()}, springs=[dict(c, w={k: v[ids] for k, v in c["w"].items()}) for c in p.springs])


@functools.lru_cache(4)
def _make(st):
    return Make(B.Body(), st)


def build(b=None, st=None, **kw):
    """返回 [apron 面子和所有小件, apron_in 里子]；食堂的还有 aprons_coat 短外套、aprons_collar 立领、aprons_sleeves 套袖、aprons_arms 露出来的胳膊肘。"""
    st = st or Style(**kw)
    m = _make(st) if b is None else Make(b, st)
    return m.parts() + ((_coat(st) if b is None else Coat(b, st)).parts(st) if st.coat else [])


# ---- 贴图 ------------------------------------------------------------------------------------------------
class Canvas:
    """一格的画布，放大一倍画再缩小。X、Y 是米。"""

    def __init__(self, c, s, base, ss=2):
        w, h = c.size(s)
        k = s * c.res * ss
        self.c, self.ss = c, ss
        self.X, self.Y = np.meshgrid(c.x0 + (np.arange(w * ss) + .5) / k, c.y0 + (np.arange(h * ss) + .5) / k)
        self.a = np.empty((*self.X.shape, 3))
        self.a[:] = base

    def lay(self, col, m):
        self.a += (np.asarray(col, float) - self.a) * np.clip(m, 0, 1)[..., None]

    def line(self, d, w=.0004, soft=.0003):
        """离线 d 米处的线：半宽 w。"""
        return ramp(np.abs(d), w + soft, w)

    def small(self):
        h, w = self.X.shape
        k = self.ss
        return np.clip(self.a.reshape(h // k, k, w // k, k, 3).mean((1, 3)), 0, 1)


class Paint:
    def __init__(self, mk):
        self.mk, self.st = mk, mk.st
        self.c = {k: rgb(getattr(self.st, k)) for k in ("main", "dark", "deep", "inside", "thread", "button", "second")}
        self.c["tape"] = rgb(self.st.tape or self.st.main)
        self.g = np.random.default_rng(self.st.seed)

    def tone(self, v, m):
        """影子：乘上去，圆点、颜料在影子里也还看得见；越深越往最深色走。"""
        for a, b_, k in (("main", "dark", np.clip(m * 1.75, 0, 1)), ("dark", "deep", np.clip((m - .52) / .48, 0, 1) * .62)):
            v.a *= 1 + (self.c[b_] / np.maximum(self.c[a], .02) - 1) * k[..., None]

    def cloth(self, v, ox=0.0, oy=0.0, tape=False, big=9.):
        """底布：织纹、圆点、颜料。ox、oy 是这一格在大身上的位置，花样对得上。"""
        st, X, Y = self.st, v.X + ox, v.Y + oy
        if tape and st.tape:
            v.a[:] = self.c["tape"]
        if st.pattern == "dots" and not tape:
            p = .080
            i = np.round(X / p * 2)
            gx = X - i * p / 2
            gy = (Y / p + (i % 2) * .5 + .25) % 1 * p - p / 2
            r = np.hypot(gx, gy)
            v.lay(self.c["second"], ramp(r, .0090, .0083))
        if st.pattern == "paint" and not tape:
            self.splash(v, X, Y, big)
        a = {"canvas": .018, "denim": .030, "plain": .008}[st.weave]
        if st.weave == "denim":
            tw = np.sin((X * .7 + Y) * 2 * np.pi / .0021)
        else:
            tw = np.sin(X * 2 * np.pi / .0026) * np.sin(Y * 2 * np.pi / .0026)
        v.a *= (1 + a * tw)[..., None]

    def splash(self, v, X, Y, big=9.):
        """溅上去的颜料：中间一摊，四周放射的长滴和小点。"""
        for x, y, r, col in SPLASH:
            if r > big:
                continue
            c = rgb(col)
            i, j = np.nonzero(np.abs(X[0] - x) < r * 4.6)[0], np.nonzero(np.abs(Y[:, 0] - y) < r * 4.6)[0]
            if not len(i) or not len(j):
                continue
            box = np.s_[j[0]:j[-1] + 1, i[0]:i[-1] + 1]
            g = np.random.default_rng([self.st.seed, int(abs(x) * 1e4), int(y * 1e4)])
            dx, dy = X[box] - x, Y[box] - y
            d, a = np.hypot(dx, dy), np.arctan2(dy, dx)
            wob = sum(g.uniform(.05, .14) * np.sin(k * a + g.uniform(0, 6.3)) for k in (2, 3, 5))
            m = ramp(d, r * (1 + wob) + .0004, r * (1 + wob) - .0004)
            b0 = g.uniform(0, 6.3)                                                # 往一个方向甩过去的，那一侧的滴子长
            for k in range(9):
                b = b0 + g.normal(0, 1.15) + (np.pi if k % 4 == 3 else 0)
                far = .45 + .55 * max(np.cos(b - b0), 0)
                l, e = r * g.uniform(1.5, 3.1) * far + r * .55, r * g.uniform(.09, .20)
                p, q = dx * np.cos(b) + dy * np.sin(b), np.abs(-dx * np.sin(b) + dy * np.cos(b))
                u = np.clip(p / l, 0, 1)
                w = e * (1.7 * (1 - u) ** 2 + .30 + .75 * ramp(u, .62, .90)) * (np.sqrt(np.clip(1 - ((u - .86) / .14) ** 2, 0, 1)) if k % 3 else 1 - u * .9) ** (u > .86)
                m = np.maximum(m, ramp(q, w + .0003, w - .0003) * (p > 0) * (p < l))
                if g.random() < .7:                                               # 断开的小点，顺着甩的方向拉长
                    l2, e2 = l * g.uniform(1.12, 1.55), e * g.uniform(.5, .95)
                    m = np.maximum(m, ramp(np.hypot((p - l2) * .55, q), e2 + .0003, e2 - .0003))
            v.a[box] += (c - v.a[box]) * (m * .94)[..., None]

    def stitch(self, v, d, along, on=1.0, col=None):
        """明线：d 是离线多远，along 是沿线走到哪（米）。"""
        st = self.st
        c = self.c["thread"] if col is None else col
        if st.dash:
            p = .0072
            m = v.line(d, .00062, .0004) * ramp(np.abs(along % p - p / 2), p * .36, p * .30)
            v.lay(self.c["dark"], v.line(d, .0009, .0009) * .35 * on)
        else:
            p = .0044
            m = v.line(d, .00036, .00036) * (.62 + .38 * ramp(np.abs(along % p - p / 2), p * .42, p * .34))
        v.lay(c, m * on)

    # 一格一格画 ----
    def panel(self, v, s):
        st, X = self.st, v.X
        f = np.clip(v.Y / s.len, 0, 1)
        half = s.half(f)
        bib = s.name == "bib"
        self.cloth(v, 0, (-v.Y * 2 if bib else 0))
        far, end = half - np.abs(X), s.len - v.Y
        soft = .30 * ramp(np.abs(X) / half, .70, 1.0) * (0 if bib else 1)
        self.tone(v, np.maximum(s.fold(X, f)[1], soft * .5))
        if st.belt_from == 0:
            self.tone(v, .62 * ramp(v.Y, (st.waist[1] - st.waist[0]) / 2 + .006, (st.waist[1] - st.waist[0]) / 2 + .001))       # 腰带压着的影子
        if st.bow and not bib:                                                    # 蝴蝶结落在布上的影子
            x = np.abs(X) if s.name == "rear" or st.bow == "front" else self.mk.D.around(self.mk.D.zw - v.Y) / 2 - np.abs(X)
            y, w, g = v.Y - .006, st.tie_w, np.clip(v.Y / max(st.tail), 0, 1)
            k = st.loop / .098
            m = ramp(np.hypot((x - .056 * k) / (.047 * k), (y - .010) / .026), 1.03, .97)
            m = np.maximum(m, ramp(np.abs(x - .010 - .038 * g ** .8 * max(st.tail) / .23), w * .56 + .0008, w * .56 - .0008) * (v.Y < max(st.tail) + .004))
            self.tone(v, .74 * m)
        for i, p in enumerate(st.pockets):
            if p.bib != bib or s.name == "rear":
                continue
            for q in ((1, -1) if p.both else (1,)):
                dx, dy = X - q * p.x, (s.len - v.Y if bib else v.Y) - p.y - p.h / 2
                e = np.maximum(np.abs(dx) - p.w / 2, np.abs(dy) - p.h / 2)
                e2 = np.maximum(np.abs(dx + .0035) - p.w / 2, np.abs(dy - .0045) - p.h / 2)
                self.tone(v, .55 * ramp(e2, .0010, -.0005))
                self.tone(v, .95 * ramp(e, .0012, .0002))
        hem = .024 if bib else .017
        self.stitch(v, end - hem, X, ramp(far, .004, .006))
        self.stitch(v, far - .0095, v.Y, ramp(end, hem - .001, hem + .001))
        v.lay(self.c["dark"], v.line(end - hem - .0016, .0003, .0009) * .5 * ramp(far, .008, .010))
        if st.dash:
            self.stitch(v, end - .0045, X, ramp(far, .004, .006))
        v.lay(self.c["deep"], ramp(np.minimum(end, far), .0009, .0002) * .55)

    def pocket(self, v, i):
        p, st = self.st.pockets[i], self.st
        s = self.mk.bib if p.bib else self.mk.front
        X, Y = v.X, v.Y
        self.cloth(v, p.x, (s.len + p.y) if p.bib else p.y, big=.0105 if p.both else 9.)    # 左右两只共用一格，大块颜料会成对出现，不画
        self.tone(v, .42 * ramp(p.w * .5 + X, p.w * .16 * (Y / p.h) + .002, 0))
        e = np.minimum(p.w / 2 - np.abs(X), p.h - Y)
        for d in ((.0035, .0085) if st.dash or p.rivet else (.0045,)):
            self.stitch(v, e - d, np.where(p.h - Y < p.w / 2 - np.abs(X), X, Y))
        self.stitch(v, Y - .0165, X, ramp(e, .002, .004))
        v.lay(self.c["dark"], v.line(Y - .0182, .0003, .0009) * .55)
        for k in p.split:
            x = X - (k - .5) * p.w
            v.lay(self.c["deep"], v.line(x, .0003, .0007) * .45 * (Y > .001))
            for q in (-.0024, .0024):
                self.stitch(v, x - q, Y)
        v.lay(self.c["deep"], ramp(np.minimum(e, Y), .0009, .0002) * .5)

    def tape(self, v, w, creases=(), ends=0.0):
        """背带、腰带、飘带：两边各一道明线。w(x) 是那里的半宽。"""
        self.cloth(v, tape=True)
        hw = w(v.X)
        e = hw - np.abs(v.Y)
        for x0, y0, x1, y1, a, k in creases:
            u = (v.X - x0) / (x1 - x0)
            d = v.Y - mix(y0, y1, u)
            wd = a * np.sin(np.pi * np.clip(u, 0, 1) ** .55)
            self.tone(v, k * ramp(np.abs(d), wd + .0002, wd - .0004) * (u > 0) * (u < 1))
        self.stitch(v, e - .0040, v.X, 1.0 if hw.max() > .010 else 0)
        v.lay(self.c["deep"], ramp(e, .0008, .0001) * .5)

    def round(self, v, col, holes=True, metal=False):
        r = np.hypot(v.X, v.Y)
        v.a[:] = col
        if metal:
            v.lay(np.minimum(col * 1.35 + .10, 1), ramp(np.hypot(v.X + .0014, v.Y + .0016), .0022, .0012))
            v.lay(col * .62, ramp(r, .0032, .0041))
            return
        v.lay(col * .70, v.line(r - .0066, .0005, .0004) + ramp(r, .0098, .0104))
        v.lay(np.minimum(col * 1.30 + .05, 1), v.line(r - .0082, .0005, .0005) * (v.X - v.Y * 1.2 > 0))
        for x, y in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            v.lay(col * .32, ramp(np.hypot(v.X - x * .0019, v.Y - y * .0019), .0011, .0007))

    def image(self, path):
        mk, st, c = self.mk, self.st, self.c
        s, at = mk.atlas
        img = np.empty((TEX, TEX, 3))
        img[:] = c["main"]
        for k, cell in mk.cells.items():
            v = Canvas(cell, s, c["main"])
            if k in ("front", "rear", "bib"):
                self.panel(v, getattr(mk, k))
            elif k == "in":
                v.a[:] = c["inside"]
                y = v.Y / .157
                v.lay(c["dark"] * .92, .75 * ramp(y, .45, 0))
                v.lay(c["dark"] * .85, v.line(v.Y - .1500, .0002, .0004) * .8)
            elif k.startswith("pocket"):
                self.pocket(v, int(k[6:]))
            elif k == "belt":
                hw, tw = (st.waist[1] - st.waist[0]) / 2, st.tie_w / 2
                self.tape(v, self._belt_half, [(x, -hw * .9, x + .05, hw * .5, .0016, .42) for x in np.arange(.06, mk.belt_len, .137)])
            elif k == "strap":
                self.tape(v, lambda x: np.full_like(x, st.strap_w / 2))
            elif k == "loop":
                L, w = cell.x1 - .002, .52 * st.tie_w * 1.12
                self.tape(v, lambda x: np.interp(x / L, np.linspace(0, 1, 9), np.array([.42, .62, .98, 1.22, 1.30, 1.22, .98, .62, .42]) * st.tie_w * .56),
                          [(0, .001, L * .34, .006, .0026, .80), (0, -.003, L * .24, -.011, .0020, .70), (L, .001, L * .70, .008, .0024, .70), (L, -.002, L * .74, -.009, .0022, .80)])
            elif k == "tail":
                L = max(st.tail)
                self.tape(v, lambda x: st.tie_w / 2 * np.interp(x / L, [0, .12, .4, 1], [.50, .74, 1.0, 1.18]), [(0, .0, L * .55, .004, .0024, .72), (0, -.004, L * .30, -.009, .0014, .6), (L * .5, -.012, L, -.004, .0022, .40)])
                v.lay(c["dark"], v.line(v.X - L + .010 - v.Y / st.tie_w * .017, .0004, .0004) * .6)
            elif k == "knot":
                self.cloth(v, tape=True)
                for y, a in ((-.006, .0010), (.0005, .0014), (.007, .0010)):
                    self.tone(v, .8 * ramp(np.abs(v.Y - y - .003 * np.sin(v.X * 60)), a + .0003, a - .0003) * ramp(np.abs(v.X - .024), .026, .012))
            elif k == "button":
                self.round(v, c["button"])
            elif k == "metal":
                self.round(v, rgb(METAL), metal=True)
            else:
                getattr(self, "_" + k)(v)
            x, y = at[k]
            a = v.small()
            h, w = a.shape[:2]
            pad = np.pad(a, ((2, 2), (2, 2), (0, 0)), mode="edge")
            img[y - 2:y + h + 2, x - 2:x + w + 2] = pad
        Image.fromarray((img * 255 + .5).astype("uint8")).save(path)
        return path

    def _glove(self, v):
        v.a[:] = rgb("#EDE6D8")
        v.lay(rgb("#C9BFB6"), .8 * ramp(np.abs(v.X - .012), .0012, .0004) + .55 * ramp(v.Y, -.003, -.010))
        v.lay(rgb("#3C5A48"), ramp(v.X, .0395, .0405))
        v.lay(rgb("#2A4236"), .8 * ramp(v.X, .0395, .0405) * ramp(v.Y, -.003, -.007))

    def _wood(self, v):
        v.a[:] = rgb("#A9623C")
        v.lay(rgb("#874A32"), .85 * ramp(v.Y, -.001, -.005))
        v.lay(rgb("#CB8455"), ramp(np.abs(v.Y - .0045), .0014, .0006))
        v.lay(rgb("#6E3B2B"), ramp(np.abs(v.X - .031), .0010, .0004))

    def _steel(self, v):
        v.a[:] = rgb("#C6CAD6")
        v.lay(rgb("#9197AC"), ramp(v.Y, -.002, -.004))
        v.lay(rgb("#EEF1F7"), ramp(np.abs(v.Y - .0050), .0016, .0008))

    def _belt_half(self, x):
        st, L = self.st, self.mk.belt_len
        hw, tw, e = (st.waist[1] - st.waist[0]) / 2, st.tie_w / 2, st.edge[0]
        if st.belt_from:
            return np.full_like(x, tw)
        if st.back:
            return np.full_like(x, hw)
        t = x / L + ((0. if st.bow == "front" else .5) - 1)
        return mix(hw, tw, ramp(np.abs((t + .5) % 1 - .5), e - .015, e + .035))


METAL = "#C49A4E"
# 面具摊围裙上的颜料：离中线、离腰线多远，多大，颜色。照三视图的位置
SPLASH = (
    (-.058, .345, .034, "#4A67B8"), (.140, .345, .021, "#5FA077"), (.070, .385, .018, "#E8B64C"), (.082, .190, .017, "#E8B64C"), (-.112, .095, .017, "#C63B45"),
    (-.140, .440, .017, "#8E5AA0"), (-.020, .455, .012, "#E8B64C"), (-.092, .245, .010, "#C63B45"), (.165, .440, .013, "#C63B45"), (.050, .290, .009, "#8E5AA0"),
    (.108, .100, .009, "#5E8FC7"), (-.020, .215, .009, "#E8B64C"), (.160, .240, .012, "#8E5AA0"), (-.165, .280, .011, "#5E8FC7"), (.012, .150, .006, "#5FA077"),
    (.100, .455, .009, "#4A67B8"), (-.215, .360, .015, "#8E5AA0"), (.220, .330, .014, "#E8B64C"), (-.230, .190, .011, "#E8B64C"), (.230, .160, .010, "#4A67B8"),
    (-.170, .170, .008, "#C63B45"), (.190, .090, .008, "#C63B45"), (.010, .410, .007, "#C63B45"), (-.070, .165, .007, "#5E8FC7"), (.040, .465, .006, "#4A67B8"), (.099, .232, .0080, "#C63B45"), (.139, .178, .0095, "#5E8FC7"), (.128, .252, .0055, "#E8B64C"))


def mats(texdir, st=None, **kw):
    st = st or Style(**kw)
    os.makedirs(texdir, exist_ok=True)
    tex = Paint(_make(st)).image(os.path.join(texdir, "aprons.png"))
    dim = "#" + "".join("%02X" % round(255 * v) for v in mix(np.ones(3), rgb(st.shade), .55))      # 里子总背着光，不分明暗
    out = {"aprons": Mat("#FFFFFF", st.shade, tex, kind="cloth"), "aprons_in": Mat(dim, dim, tex, kind="flat")}
    if st.coat:
        import hands
        tone = hands.Tone(*st.skin)
        out["aprons_coat"] = Mat("#FFFFFF", "#C9C8E0", _coat(st).image(os.path.join(texdir, "aprons_coat.png")), kind="cloth")
        out["aprons_skin"] = Mat(tone.skin, tone.shade, kind="skin")
    return out


# ---- 食堂的白色短外套、套袖 -----------------------------------------------------------------------------------
# 折影：从根到梢 (横坐标, 高度)、最宽处半宽、深浅，厘米；f 前面、b 后背是 (x, z)，s 袖子是 (绕手臂的角度, 离中线)，0 朝身体、90 朝前、180 朝外
CREASE = {
    "f": ((13.2, 120.5, 9.4, 128.2, .55, .70), (-13.2, 120.8, -9.0, 127.4, .60, .74), (12.6, 118, 7.5, 112, .5, .6), (-12.4, 117.6, -8.0, 111, .5, .6)),
    "b": ((12.8, 119.5, 7.2, 112.6, .62, .78), (-12.8, 120.2, -8.2, 111.8, .66, .78), (12.0, 122.5, 8.6, 127.6, .50, .62), (-12.0, 122.8, -8.2, 127.0, .52, .62),
          (2.6, 105.2, 5.2, 113.4, .60, .74), (-3.2, 105.2, -4.6, 112.0, .55, .70), (7.6, 105.2, 8.4, 110.4, .45, .66), (-8.4, 105.2, -10.0, 111.0, .50, .66), (.4, 105.2, .2, 109.0, .32, .55),
          (4.0, 98.6, 5.6, 89.0, .60, .72), (-4.6, 98.6, -7.4, 87.4, .70, .74), (9.4, 98.6, 11.4, 90.0, .55, .66), (-10.0, 98.6, -11.8, 91.0, .50, .62), (.8, 98.6, .2, 92.4, .40, .60),
          (7.2, 74.2, 6.0, 83.0, .55, .52), (-9.0, 74.2, -8.2, 82.0, .50, .50)),
    "s": ((60, 16.8, 96, 24.5, 13, .74), (-52, 16.8, -88, 25.0, 13, .72), (112, 19.2, 150, 27.6, 10, .55), (-128, 19.6, -160, 28.2, 10, .52), (24, 30.4, 58, 23.0, 11, .62), (-30, 30.4, -58, 24.0, 10, .58), (176, 30.4, 168, 24.6, 8, .42)),
}


def crease(p, q, kind, scale=1.0):
    """点落在折影里几成。p、q 是设计坐标。"""
    out = np.zeros(np.shape(p))
    for x0, y0, x1, y1, w, k in CREASE[kind]:
        r = np.array([1., .15]) if kind == "s" else np.array([1., 1.])             # 袖子的角度折成长度
        k0 = .075 if kind == "s" else 1.
        d = np.array([(x1 - x0) * k0, y1 - y0])
        L = np.hypot(*d)
        px = ((p - x0 + 180) % 360 - 180 if kind == "s" else p - x0) * k0
        u = (px * d[0] + (q - y0) * d[1]) / L ** 2
        e = np.abs(px * d[1] - (q - y0) * d[0]) / L
        ww = w * k0 * np.sin(np.pi * np.clip(u, 0, 1) ** .50) * scale
        out = np.maximum(out, k * ramp(e, ww + .06, ww - .06) * (u > 0) * (u < 1))
    return out


class Coat:
    """短外套：衬衫那张网取上半截，腰以下自己放下去；套袖和露出来的一小截胳膊单独做。内部用厘米。"""
    HEM, SLEEVE = 74.2, 30.4

    def __init__(self, b, st):
        self.b = b
        F = self.F = SR.Form(b)
        k = SR.Style(ease=1.30, shoulder=.8, vee=133.3)
        off = SR.Ease(b, k)
        Q, g = SR._half(b, F, k, 1)
        up = g["low"][7:]
        th = off.angle(Q[up[0]])
        th[0], th[-1] = 0, np.pi
        belt = (st.waist[0] + st.waist[1]) * 50
        o0 = np.interp(np.cos(th), [-1, 0, 1], [2.5, 1.9, 2.6])
        rows = []
        for z in (self.HEM, self.HEM + 1.0, 79., 84., 89., 94., 98., belt - 1.6, belt, belt + 1.6, 105.4, 107.8):
            o = np.interp(z, [74, 86, 92, belt - 2, belt, belt + 2, 107, 110.3], [4.2, 2.7, 2.5, 2.0, 1.55, 1.8, 2.5, 2.5])
            o = o * np.interp(z, [104, 110.3], [1, 0]) + o0 * np.interp(z, [104, 110.3], [0, 1])
            q = b.torso_at(th, np.full(len(th), z * .01), o * .01) * 100
            rows.append(q)
        low = np.concatenate([np.array(rows), Q[up]])
        low[:, 0, 0] = low[:, -1, 0] = 0
        FU, BU, R = Q[g["FU"]], Q[g["BU"]], Q[g["rings"][:15]]
        FU[:, 0, 0] = 0
        x = R[..., 0]
        ang = np.arctan2(R[..., 2] - 128.4, -(R[..., 1] - 2.1))
        wide = ramp(x, 16, 30) * 1.15 * (1 + .10 * np.cos(ang * 3 + 1))
        R = R + np.stack([x * 0, -np.cos(ang), np.sin(ang)], -1) * wide[..., None]
        R[1:, :, 0] += (self.SLEEVE - 30.0) * ramp(x[1:], 20, 30)
        self.grids = {}
        F0 = np.concatenate([low[:, :SR.NF + 1], FU[1:]])
        B0 = np.concatenate([low[:, SR.NF:], BU[1:]])
        self.J = len(low) - 1

        def relief(P, a, b_, kind, flip=1):
            n = grid_normals(P) * flip
            h = crease(a, b_, kind, 1.9) * np.array([.34, .34, .30][("f", "b", "s").index(kind)])
            for _ in range(2):
                h[1:-1, 1:-1] = (h[1:-1, 1:-1] * 2 + h[:-2, 1:-1] + h[2:, 1:-1] + h[1:-1, :-2] + h[1:-1, 2:]) / 6
            h[-1] = h[0] = h[:, 0] = h[:, -1] = 0
            return P - n * h[..., None]
        out = []
        for sd in (1, -1):
            m = np.array([sd, 1, 1.])
            f = relief(F0, F0[..., 0] * sd, F0[..., 2], "f") * m
            bk = relief(B0, B0[..., 0] * sd, B0[..., 2], "b") * m
            r = np.concatenate([R, R[:, :1]], 1)
            a = np.broadcast_to(np.linspace(0, 360, r.shape[1])[None], r.shape[:2])
            r = relief(r, a, r[..., 0], "s", 1) * m
            out.append((f, bk, r, a))
        self.out = out
        # 展开：横坐标是离中线的弧长，纵坐标是离上沿的长度
        cum = lambda P, ax: np.concatenate([np.zeros_like(np.take(P[..., 0], [0], ax)), np.cumsum(np.linalg.norm(np.diff(P, axis=ax), axis=-1), ax)], ax)

        def flat(P):
            u, v = cum(P, 1), cum(P, 0)
            v = v.mean(1, keepdims=True) * .5 + v * .5
            return u, v.max() - v
        self.fu, self.bu = flat(F0), flat(B0[:, ::-1])
        self.bu = tuple(q[:, ::-1] for q in self.bu)
        P = np.concatenate([R, R[:, :1]], 1)
        self.su = cum(P, 1), cum(P, 0).mean(1, keepdims=True) + 0 * P[..., 0]
        self.cells = {"front": self._cell(self.fu, 2), "back": self._cell(self.bu, 2), "sleeve": self._cell(self.su, 1),
                      "in": Cell(0, .03, 0, .03), "collar": Cell(-.002, .47, -.002, .045), "over": Cell(-.002, .262, -.002, .200), "button": Cell(-.011, .011, -.011, .011, 1.6), "skin": Cell(0, .02, 0, .02)}
        self.F0, self.B0, self.R0 = F0, B0, P
        self.atlas = pack(self.cells, TEX)
        self.neck = np.concatenate([FU[-1, :SR.NK + 1], BU[-1, SR.NF - SR.NK + 1:]])     # 领口一圈，从前中到后中

    @staticmethod
    def _cell(u, n):
        a, v = u
        return Cell(-a.max() * .01 * (n > 1) - .002, a.max() * .01 + .002, -.002, v.max() * .01 + .002)

    def parts(self, st):
        bag = Bag(len(BODY))
        w = lambda v: np.zeros((len(np.reshape(v, (-1, 3))), len(BODY)))
        ink = "#5E5A78"
        for sd, (f, bk, r, a) in zip((1, -1), self.out):
            for P, (u, v), cell in ((f, self.fu, "front"), (bk, self.bu, "back")):
                m, n = P.shape[:2]
                I = np.arange(m * n).reshape(m, n)[::-1]                              # 从上往下
                q = quads(I) if (sd > 0) == (cell == "front") else [k[::-1] for k in quads(I)]
                uv = np.stack([u * sd * (1 if cell == "front" else -1), v], -1) * .01
                bag.add(P * .01, self._way(P, q), cell, uv, w(P))
                # 下摆往里翻
                n0 = [unit((q_ - [0, 1., 0]) * [1, 1, 0]) for q_ in (P[0], P[2])]
                e = np.stack([P[0], P[0] - n0[0] * .22 + [0, 0, -.05], P[2] - n0[1] * .40], 0)
                k = quads(np.arange(3 * n).reshape(3, n))
                bag.add(e * .01, self._way(e, k, -1), "in", np.stack(np.meshgrid(np.linspace(.004, .026, n), [.004, .015, .026]), -1), w(e), [1.0] * n + [0] * 2 * n)
            m, n = r.shape[:2]
            uv = np.stack(self.su, -1) * .01
            I = np.arange(m * n).reshape(m, n)
            bag.add(r * .01, self._way(r, quads(I), axis=(128.4, 2.1)), "sleeve", uv, w(r))
            c = np.array([r[-1, 0, 0], 2.1, 128.4])
            out_ = unit((r[-1] - c) * [0, 1, 1])
            s_ = np.array([sd, 0, 0])
            e = np.stack([r[-1], r[-1] - out_ * .22 + s_ * .05, r[-1] - out_ * .42 - s_ * 2.4])
            bag.add(e * .01, self._way(e, quads(np.arange(3 * n).reshape(3, n)), -1, axis=(128.4, 2.1)), "in", np.stack(np.meshgrid(np.linspace(.004, .026, n), [.004, .015, .026]), -1), w(e), [1.0] * n + [0] * 2 * n)
        return [self._finish(bag, "aprons_coat", ink, False), self._collar(ink), self._over(ink), self._arm()]

    @staticmethod
    def _way(P, q, sign=1, axis=None):
        """整片一起朝外（sign −1 朝里）：衣身看离身体中轴，袖子看离手臂中轴。"""
        v = np.reshape(P, (-1, 3))
        a = np.array([v[k[2]] - v[k[0]] for k in q])
        b_ = np.array([v[k[3]] - v[k[1]] for k in q])
        n, c = np.cross(a, b_), np.array([v[k].mean(0) for k in q])
        r = c * [0, 1, 1] - [0, axis[1], axis[0]] if axis else c * [1, 1, 0] - [0, 1., 0]
        return q if (n * r).sum(-1).sum() * sign > 0 else [k[::-1] for k in q]

    def _finish(self, bag, name, ink, bones=True):
        """bones=False：袖子要跟着手臂各节走，权重交给组装时按身体分。"""
        p = bag.part(name, "aprons_coat", None, self.atlas, self.cells, ink=ink)
        return p if bones else replace(p, bones=None)

    def _collar(self, ink):
        """立领：贴着脖子立起来，前面两角抹圆，中间留个小口。顺带胸口的两颗扣子。"""
        bag = Bag(len(BODY))
        N = self.neck
        ring = np.concatenate([N * [-1, 1, 1], N[::-1][1:]])                       # 从人物右前绕过后颈到左前
        l = SR.arclen(ring)
        ring = SR.along(ring, np.linspace(0, 1, 37))
        x = np.linspace(-1, 1, 37)
        c = np.array([0, 2.6, 0])
        d = unit((ring - c) * [1, 1, 0])
        h = 3.3 * np.clip(1 - ramp(np.abs(x), .90, 1.0) * .42, 0, 1)
        rows = []
        for f, o in ((0, .10), (.12, .26), (.5, .18), (.90, .10), (1.0, .02)):
            p = ring + d * o + [0, 0, 1] * (h * f - .25)[:, None]
            p[:, 1] += ramp(np.abs(x), .80, 1.0) * f * 1.1                         # 前面跟着脖子往后仰
            p[:, 0] += np.sign(x) * ramp(np.abs(x), .93, 1.0) * (.25 + f * .55)
            rows.append(p)
        P = np.array(rows)[::-1] * .01
        uv = np.stack(np.meshgrid(np.linspace(0, l[-1] * .01, 37), np.linspace(0, .036, 5)), -1)
        f = PT.normals(P.reshape(-1, 3), quads(np.arange(5 * 37).reshape(5, 37)))
        if (f * np.tile(d, (5, 1))).sum() < 0:
            P, uv = P[:, ::-1], uv[:, ::-1]
        w = body_weights(P.reshape(-1, 3))
        bag.sheet(P, uv, w, "collar", thick=.0024)
        surf = self.out[0][0]
        for sx in (4.2, -4.2):
            q = surf.reshape(-1, 3) * [np.sign(sx), 1, 1]
            z = 129.6
            i = np.argsort(np.linalg.norm(q[:, [0, 2]] - [sx, z], axis=1))[:4]
            y = np.average(q[i, 1], weights=1 / (np.linalg.norm(q[i][:, [0, 2]] - [sx, z], axis=1) + .05))
            y = min(y, float(self.F.front(sx, z, .95)))
            c0 = np.array([sx, y - .02, z]) * .01
            n = np.array([sx * .012, -.86, .42])
            bag.lathe(c0, n, np.array([0, 0, 1.]), [(.0085, 0), (.0094, .0012), (.0088, .0028), (.0068, .0030), (.0056, .0022), (0, .0022)], "button", body_weights(c0[None]), 14)
        return self._finish(bag, "aprons_collar", ink)

    def _over(self, ink):
        """套袖：两头松紧带收住，中间鼓着，堆出一圈圈的褶。"""
        bag = Bag(len(BODY))
        xs = np.array([33.6, 34.5, 35.0, 35.7, 36.9, 38.8, 41.0, 43.4, 45.8, 47.8, 49.2, 50.0, 50.6, 51.6])
        off = np.array([1.55, .85, .62, 1.55, 2.35, 2.75, 2.65, 2.85, 2.75, 2.25, 1.35, .55, .75, 1.35])
        gat = np.array([.30, .16, .10, .26, .22, .12, .10, .10, .12, .20, .24, .08, .16, .30])
        m = 28
        a = np.linspace(0, 2 * np.pi, m + 1)
        for sd in (1, -1):
            R = []
            for i, (x, o, g) in enumerate(zip(xs, off, gat)):
                wave = g * np.cos(a * 14 + (i % 2) * .4) + .22 * np.sin(a * 2 + x * .9) * (o > 1.5) + .16 * np.sin(a * 3 - x * 1.3) * (o > 1.5)
                R.append(self.b.arm_at(a, np.full(m + 1, x * .01), (o + wave) * .01, sd) * 100)
            R = np.array(R)
            R[..., 2] -= .35 * np.interp(xs, [35, 41, 47, 50], [0, 1, 1, 0])[:, None]        # 往下坠一点
            R[:, -1] = R[:, 0]
            k = len(xs)
            uv = np.stack(np.meshgrid(np.linspace(0, .260, m + 1), (xs - xs[0]) * .0105), -1)
            bag.add(R * .01, self._way(R, quads(np.arange(k * (m + 1)).reshape(k, m + 1)), axis=(128.4, 2.1)), "over", uv, np.zeros((k * (m + 1), len(BODY))))
            for e, s_ in ((0, 1), (-1, -1)):                                            # 两头往里翻
                c = R[e] * [1, 0, 0] + [0, 2.1, 128.4]
                o = unit(R[e] - c)
                q = np.stack([R[e], R[e] - o * .16 - np.array([s_ * sd, 0, 0]) * .05, R[e] - o * .5 + np.array([s_ * sd, 0, 0]) * 1.0])
                bag.add(q * .01, self._way(q, quads(np.arange(3 * (m + 1)).reshape(3, m + 1)), -1, axis=(128.4, 2.1)), "in", np.stack(np.meshgrid(np.linspace(.004, .026, m + 1), [.004, .015, .026]), -1), np.zeros((3 * (m + 1), len(BODY))), [1.0] * (m + 1) + [0] * 2 * (m + 1))
        return self._finish(bag, "aprons_sleeves", ink, False)

    def _arm(self):
        """袖口和套袖之间露出来的胳膊肘。"""
        V, F = [], []
        a = np.linspace(0, 2 * np.pi, 21)[:-1]
        for sd in (1, -1):
            R = np.array([self.b.arm_at(a, np.full(20, x * .01), .0002, sd) for x in (26.5, 28.5, 30, 31.2, 32.4, 33.6, 35.2, 36.8)])
            v, f = mesh.loft(R)
            V.append((v, self._way(v * 100, f, axis=(128.4, 2.1))))
        v, f = mesh.join(V)
        return Part("aprons_arms", v, f, "aprons_skin", np.full((len(v), 2), .5), .0011, "#6B4038")

    def image(self, path):
        s, at = self.atlas
        main, dark, deep = rgb("#F6F5F9"), rgb("#D3D0E2"), rgb("#A9A5C4")
        img = np.empty((TEX, TEX, 3))
        img[:] = main
        from scipy.interpolate import LinearNDInterpolator, NearestNDInterpolator

        def field(v, u, vals, sg=(1,)):
            key = np.concatenate([np.stack([u[0] * k, u[1]], -1).reshape(-1, 2) for k in sg]) * .01
            val = np.concatenate([(np.stack(vals, -1) * [k if len(sg) > 1 else 1, 1]).reshape(-1, 2) for k in sg])
            q = np.stack([v.X, v.Y], -1)
            out = LinearNDInterpolator(key, val)(q)
            bad = np.isnan(out[..., 0])
            out[bad] = NearestNDInterpolator(key, val)(q[bad])
            return out[..., 0], out[..., 1], bad

        def tone(v, m):
            v.lay(dark, np.clip(m * 1.75, 0, 1))
            v.lay(deep, np.clip((m - .55) / .45, 0, 1) * .55)

        def seam(v, d, both=True):
            v.lay(deep, v.line(d, .0004, .0004) * .9)
            if both:
                v.lay(dark, v.line(np.abs(d) - .0040, .0003, .0003) * .9)
        for k, c in self.cells.items():
            v = Canvas(c, s, main)
            if k == "front":
                x, z, _ = field(v, self.fu, (self.F0[..., 0], self.F0[..., 2]), (1, -1))
                tone(v, crease(x, z, "f"))
                e = x - np.interp(z, [74, 118, 128, 134], [6.0, 6.0, 5.6, 1.2])            # 双排扣：左边盖着右边的那条边
                v.lay(dark, .8 * ramp(e, .9, .1) * ramp(e, -.02, .02))
                v.lay(deep, ramp(np.abs(e), .07, .03))
                v.lay(dark, ramp(np.abs(e + .55), .05, .02) * .9)
                seam(v, (z - self.HEM - 2.0) * .01, False)
            elif k == "back":
                x, z, _ = field(v, (self.bu[0], self.bu[1]), (-self.B0[..., 0], self.B0[..., 2]), (1, -1))
                tone(v, crease(x, z, "b"))
                seam(v, x * .01 * (z < 128.2) + 9 * (z >= 128.2))
                seam(v, (z - 128.4) * .01)
                seam(v, (z - self.HEM - 2.0) * .01, False)
                belt = (WEAR["canteen_aunt"].waist[0] + WEAR["canteen_aunt"].waist[1]) * 50
                tone(v, .5 * ramp(np.abs(z - belt + .4), 3.0, 1.2))
            elif k == "sleeve":
                a, x, _ = field(v, self.su, (np.broadcast_to(np.linspace(0, 360, self.R0.shape[1])[None], self.R0.shape[:2]), np.broadcast_to(self.R0.mean(1)[:, None, 0], self.R0.shape[:2])))
                tone(v, crease(a, x, "s"))
                tone(v, .62 * ramp(v.Y, .008, .001))
                seam(v, (x - self.SLEEVE + 1.9) * .01, False)
                v.lay(dark, .7 * ramp(np.minimum(a, 360 - a), 34, 14))
            elif k == "collar":
                seam(v, v.Y - .0045, False)
                v.lay(dark, .9 * ramp(v.Y, .027, .036))
                seam(v, np.minimum(v.X, .45 - v.X) - .005, False)
            elif k == "over":
                x = v.Y / .0105 + 33.6
                w = v.X / .260 * 2 * np.pi
                for i in range(14):                                                         # 松紧带上一道道的褶，长短错开
                    c0 = (i + .5) / 14 * 2 * np.pi
                    dd = np.abs((w - c0 + np.pi) % (2 * np.pi) - np.pi)
                    for x0, l, q in ((35.0, 2.4 + 1.6 * ((i * 5) % 7) / 7, 1), (50.0, 2.6 + 1.9 * ((i * 3) % 7) / 7, -1)):
                        u = (x - x0) * q / l
                        tone(v, .74 * ramp(dd, .085 * np.clip(1 - u, 0, 1) + .012, .085 * np.clip(1 - u, 0, 1) - .012) * (u > 0) * (u < 1))
                    tone(v, .6 * ramp(dd, .05, .02) * ((x < 34.6) | (x > 50.4)))
                for x0, w0, w1, a_, k_ in ((40.0, .3, 2.2, .45, .60), (43.2, 1.6, 3.7, .40, .55), (45.6, 3.4, 5.2, .45, .60), (41.6, 4.4, 6.1, .40, .55), (46.4, .5, 1.8, .35, .5), (38.4, 2.8, 4.2, .35, .5)):
                    u = (w - w0) / (w1 - w0)
                    d_ = x - x0 - 1.0 * np.sin(u * 2.4)
                    ww = a_ * np.sin(np.pi * np.clip(u, 0, 1) ** .6)
                    tone(v, k_ * ramp(np.abs(d_), ww + .05, ww - .05) * (u > 0) * (u < 1))
                for x0 in (34.75, 50.25):
                    v.lay(deep, ramp(np.abs(x - x0), .10, .04) * .8)
            elif k == "button":
                Paint.round(None, v, rgb("#D9D7E4"))
            elif k == "in":
                v.a[:] = dark * .97
            x, y = at[k]
            a = v.small()
            h, w = a.shape[:2]
            img[y - 2:y + h + 2, x - 2:x + w + 2] = np.pad(a, ((2, 2), (2, 2), (0, 0)), mode="edge")
        Image.fromarray((img * 255 + .5).astype("uint8")).save(path)
        return path


@functools.lru_cache(2)
def _coat(st):
    return Coat(B.Body(), st)


# ---- 按里面穿的衣服撑开 -------------------------------------------------------------------------------------
MINE = ("apron", "apron_in")
SKIP = ("hand", "nail", "neck", "ear", "face", "hair", "head", "bow", "badge", "apron", "arm", "brow")


def outward(p):
    """每个点往外的方向：腰以下水平，肩上跟着身体的坡走。"""
    b = B.Body()
    q = b._t(np.clip(p[:, 2] * 100, 78, 133)) * .01
    dy = p[:, 1] - q[:, 3]
    d = np.where(dy < 0, q[:, 1], q[:, 2])
    n = unit(np.stack([p[:, 0] / q[:, 0] ** 2, dy / d ** 2, np.zeros(len(p))], -1))
    k = ramp(p[:, 2], 1.24, 1.31)[:, None]
    if (k > 0).any():
        g = unit(SR.Form(b).at(p * 100)[1])
        n = unit(n * (1 - k) + g * k)
    return n


def _cinch(p, D, st, margin):
    """腰带把里面宽松的上衣勒进去：腰带那一圈勒到底，往上很快鼓回来，往下被围身压着、鼓得慢一些。"""
    v, z = p.v.copy(), p.v[:, 2]
    whole = _charms(p, D)
    row = np.clip(np.round((z - D.z[0]) / D.DZ).astype(int), 0, len(D.z) - 1)
    for i in np.unique(row[(np.abs(z - D.zw) < .30) & (np.abs(v[:, 0]) < .27)]):
        m = np.nonzero((row == i) & (np.abs(v[:, 0]) < .27))[0]
        q = D.P[i]
        c = np.array([0, (q[:, 1].min() + q[:, 1].max()) / 2])
        a = lambda w: np.arctan2(w[:, 0], -w[:, 1])
        k = np.argsort(a(q - c))
        g = v[m, :2] - c
        r, t = np.linalg.norm(g, axis=1), a(g) / (2 * np.pi)
        out = r - np.interp(a(g), a(q - c)[k], np.linalg.norm(q - c, axis=1)[k]) + margin
        d = z[m] - D.line(t)
        if len(whole):
            out = np.where(np.isin(m, np.concatenate(whole)), 0, out)
        low = mix(.045, .150, ramp(np.abs(t), st.edge[0] + .07, st.edge[0] + .01))
        pull = np.clip(out, 0, None) * np.exp(-(d / np.where(d > 0, .045, low)) ** 2)
        v[m, :2] -= g / np.maximum(r, 1e-6)[:, None] * pull[:, None]
    for m in whole:                                                             # 衣带的结挂在腰带外面：整个挪到贴着腰带，不压扁
        c = v[m].mean(0)
        t = np.arctan2(c[0], -c[1]) / (2 * np.pi)
        q, n = D.at(t, D.line(t)), D.at(t, D.line(t), -1.) - D.at(t, D.line(t))
        v[m] -= n * ((v[m] - q) @ n).min() - n * .0085
    return v


def _charms(p, D):
    """衣服上跨着腰带垂下来的小件（作务衣的系带结）：每件的点号。"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    z = p.v[:, 2]
    if z.min() > D.zw or z.max() < D.zw:
        return []
    same = np.unique(np.round(p.v, 5), axis=0, return_inverse=True)[1].ravel()
    e = np.array([(same[q[i]], same[q[i - 1]]) for q in p.f for i in range(len(q))])
    lab = connected_components(coo_matrix((np.ones(len(e)), e.T), (len(z),) * 2), False)[1][same]
    out = []
    for k in np.unique(lab):
        m = np.nonzero(lab == k)[0]
        lo, hi = p.v[m].min(0), p.v[m].max(0)
        t = np.arctan2((lo + hi)[0], -(lo + hi)[1]) / (2 * np.pi)
        if len(m) > 3 and lo[2] < D.line(t) - .015 and hi[2] > D.line(t) + .015 and (hi - lo)[2] < .28 and (hi - lo)[0] < .16:
            out.append(m)
    return out


def fit(parts, st, margin=None, most=.075, skip=SKIP):
    """按里面实际穿的几件，把围裙不够松的地方往外撑，几层布一起挪；腰带附近反过来，把太宽松的上衣勒进去。
    返回换好的部件表，要在 assemble 之前调。"""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    from scipy.sparse import coo_matrix
    from scipy.spatial import cKDTree
    mine = [i for i, p in enumerate(parts) if p.name in MINE]
    inner = [i for i, p in enumerate(parts) if p.name == "aprons_coat" or not p.name.startswith(tuple(skip))]
    if not mine or not inner:
        return parts
    D, out = _make(st).D, list(parts)
    margin = margin or (.0045 if st.chains else .0100)                          # 盖在百褶裙外面的多留一点：褶在动起来以后会错位
    for i in inner:
        out[i] = replace(parts[i], v=_cinch(parts[i], D, st, margin + .003))
    hang = {i: set(np.concatenate(m).tolist()) for i in inner if (m := _charms(parts[i], D))}
    V, F = mesh.join([(out[i].v, [q for q in out[i].f if q[0] not in hang.get(i, ())]) for i in inner])
    tree = BVHTree.FromPolygons(V.tolist(), F)
    P, G = mesh.join([(parts[i].v, parts[i].f) for i in mine])
    # 只量顶点会漏：里面的褶尖会从两个顶点中间戳出来，所以面心、对角线中点也量
    P = np.asarray(P, float)
    S = np.concatenate([P, np.array([P[list(q)].mean(0) for q in G]), np.array([(P[q[0]] + P[q[2]]) / 2 for q in G])])
    N = outward(S)
    need = np.zeros(len(S))
    for i, (p, n) in enumerate(zip(S, N)):
        h = tree.ray_cast(Vector(p + n * most), Vector(-n), most + .001)
        if h[0] is not None:
            need[i] = most - h[3] + margin
    t = np.arctan2(S[:, 0], -S[:, 1]) / (2 * np.pi)
    need = np.minimum(need, np.interp(np.abs(S[:, 2] - D.line(t)), [.018, .060, .130], [.010, .030, most]))
    pairs = cKDTree(S).query_pairs(.032, output_type="ndarray")
    a, b_ = np.concatenate([pairs, pairs[:, ::-1], np.stack([np.arange(len(S))] * 2, 1)]).T
    d = np.linalg.norm(S[a] - S[b_], axis=1)
    top = need.copy()
    np.maximum.at(top, a, need[b_] * (1 - .55 * (d / .032) ** 2))              # 先取附近最大的，再抹匀：顶出来的不会只有一个尖
    M = coo_matrix((np.exp(-(d / .013) ** 2), (a, b_)), (len(S),) * 2).tocsr()
    M = M.multiply(1 / np.asarray(M.sum(1))).tocsr()
    for _ in range(3):
        top = M @ top
    o = 0
    for i in mine:
        n = len(parts[i].v)
        out[i] = replace(parts[i], v=parts[i].v + N[o:o + n] * top[o:o + n, None])
        o += n
    print(f"围裙往外撑：最多 {top.max() * 1000:.0f} 毫米，{int((need > .001).sum())} 个点不够松", flush=True)
    return out


# ---- 谁穿什么 -----------------------------------------------------------------------------------------------
WEAR = {
    "canteen_aunt": Style(gap=(.030, .026, .030), waist=(.984, 1.030), hem=.437, hem_r=(.200, .178), edge=(.320, .315), bib=(1.262, .108, .285, 2.3), straps="halter", strap_x=(.080, 0), fix="button",
                          tie_w=.036, tail=(.215, .200), pockets=(Pocket(0, .062, .150, .130, bib=True),), coat=True,
                          main="#A6BF93", dark="#83A07A", deep="#5E7B68", inside="#8AA47C", thread="#78966F", button="#7F8F78", ink="#3B4A3E", shade="#BDB9D6"),
    "homeware_boss": Style(gap=(.030, .028, .030), waist=(1.010, 1.044), hem=.412, hem_r=(.222, .186), edge=(.405, .455), bib=(1.290, .112, .405, 2.7), straps="cross", strap_x=(.088, .080), fix="button",
                           belt_from=.385, tie_w=.034, loop=.092, tail=(.200, .215), strap_w=.034, pockets=(Pocket(.150, .118, .112, .165, both=True),), pattern="dots", weave="denim", dash=False,
                           main="#2F3F72", dark="#222E5A", deep="#181F42", inside="#26345F", tape="#34467C", thread="#B79A6A", button="#8C6A3E", second="#F3F2EE", ink="#1A1C36", shade="#B5B2D2"),
    "cafe_owner": Style(waist=(1.032, 1.066), hem=.384, hem_r=(.200, .168), edge=(.452, .458), tie_w=.036, tail=(.270, .250), pockets=(Pocket(.112, .070, .108, .158, both=True),), weave="denim",
                        main="#5B4440", dark="#412E2E", deep="#2A1E22", inside="#4A3634", thread="#8D7064", ink="#231A1E", shade="#B9AFC8"),
    "baker": Style(waist=(1.034, 1.064), hem=.444, hem_r=(.250, .226), hem_y=.001, edge=(.320, .285), bib=(1.262, .102, .215, 1.15), straps="straight", strap_x=(.078, .058), strap_w=.028, fix="button", tie_w=.042, loop=.108,
                   tail=(.290, .270), pockets=(Pocket(0, .100, .200, .150),), dash=True, chains=False, main="#E1BF98", dark="#C39A74", deep="#9C7558", inside="#C9A580", thread="#8A6040", button="#5B3E30", ink="#54392C", shade="#C6B7CE"),
    "mask_seller": Style(gap=(.042, .042, .042), waist=(1.006, 1.040), hem=.514, hem_r=(.198, .172), edge=(.300, .272), bow="front", tie_w=.030, loop=.066, tail=(.150, .135), folds=SHORT,
                         pockets=(Pocket(.118, .125, .092, .150, both=True),), pattern="paint", main="#EBE4D6", dark="#CFC4B8", deep="#A79A9A", inside="#D8CFC0", thread="#B6A890", ink="#5B4E4C", shade="#CDC5DA"),
    "gardener": Style(lap=(-.008, -.008), waist=(1.006, 1.040), hem=.580, hem_r=(.202, .172), edge=(.246, .232), back=(.254, .270), bib=(1.222, .106, .205, 1.2), straps="halter", strap_x=(.086, 0), strap_w=.030, fix="buckle",
                      tie_w=.036, loop=.094, tail=(.210, .225), folds=SHORT, fold=.45, tools=True, weave="canvas",
                      pockets=(Pocket(.122, .098, .108, .150, both=True, rivet=True, slant=.004), Pocket(0, .112, .180, .098, bib=True, split=(.52,), rivet=True), Pocket(-.030, .034, .108, .062, bib=True)),
                      tape="#40574A", main="#394E42", dark="#27382F", deep="#1A2722", inside="#2E4037", thread="#B8A05C", button="#B08A48", ink="#17231F", shade="#B4B2CE"),
    "ramen_uncle": Style(gap=(.030, .028, .032), lap=(.004, .045), waist=(.934, .966), drop=.086, hem=.604, hem_r=(.180, .172), edge=(.268, .245), tie_w=.030, tail=(.180, .165), folds=SHORT,
                         pockets=(Pocket(0, .045, .262, .125, split=(.5,)),), dash=False, main="#F4F3F2", dark="#CFCDDC", deep="#A4A1BC", inside="#DEDCE6", thread="#A9A6BE", ink="#4C4860", shade="#CBC8DF"),
    "crowd_staff_f": Style(lap=(-.012, -.012), waist=(1.030, 1.064), hem=.690, hem_r=(.186, .158), edge=(.300, .270), corner=.060, tie_w=.030, loop=.086, tail=(.190, .175), folds=SHORT,
                           pockets=(Pocket(0, .070, .250, .150, split=(.34, .66)),), main="#A8503F", dark="#863B35", deep="#61292C", inside="#8E4338", thread="#D9A98C", ink="#3B1B20", shade="#BDB0CE"),
    "crowd_staff_m": Style(gap=(.0190, .0250, .0210), waist=(1.024, 1.060), hem=.420, hem_r=(.194, .166), edge=(.335, .325), bib=(1.250, .100, .240, 1.5), straps="cross", strap_x=(.082, .068), strap_w=.026, fix="buckle", tie_w=.030, tail=(.210, .190),
                           pockets=(Pocket(.110, .092, .112, .155, both=True), Pocket(.030, .050, .085, .095, bib=True)), weave="denim", tape="#7A5A44",
                           main="#4C5666", dark="#39414F", deep="#272C39", inside="#414A59", thread="#A9B0BC", ink="#1B1D28", shade="#B8B5D0"),
}
