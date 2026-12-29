"""连帽衫和夹克：一套版型出十来件，款式全靠 Style 里的参数。

和 cardigan.py 同一套手法：形体在垂手站姿里做，做完按权重反推回 T 姿；底形是最小二乘光顺的曲面，折痕表同时推形体和画影子。
布线比开衫疏一半，领子、帽子、口袋、拉链是另外缝上去的件，都在同一张贴图里。模块里用厘米，交出去换成米。

    closet.outfit(jackets=dict(st=jackets.WEAR["band_vocal"]), ...)      # 部件名 jacket（有抽绳的多一件 jacket_cord）
"""
import os
from dataclasses import dataclass, replace
from functools import lru_cache

import numpy as np
from PIL import Image
from scipy.interpolate import LinearNDInterpolator, PchipInterpolator
from scipy.ndimage import distance_transform_edt
from scipy.spatial import cKDTree

import cardigan as K
from cardigan import ARM0, A0, A1, ELBOW, REF, WRIST, Fold, Net, across, along, arc, axis, bell, bump, curve, fair, flatten, links, raster, rgb, ring, step, unit, vnormals
from parts import Mat, Part

# ---- 布线：身体 (行, 列) 列从后中数到门襟；袖子 (圈, 列) 从袖窿数到袖口 ------------------------------------
NECK_N, SHO, SIDE, LOW, UP, RINGS, STACK = 5, 6, 8, 18, 10, 23, 9
JB, JF = NECK_N + SHO, NECK_N + SHO + SIDE
J, TOP, M = JF + SHO, LOW + UP, SIDE + 2 * UP
KN = LOW + 7                                                               # 门襟在这一行拐进领口
SEW = SIDE // 2                                                            # 侧缝在腋下第几列，袖底缝接着它
JS = JB + SEW

# ---- 版型表（站姿，人物左半边，厘米）；每条都有装袖、落肩两版，按 Style.drop 混 ----------------------------------
SIZE = np.array([                       # z，半宽，前、后最远处的 y（衣长以下的不用管）
    [72, 17.6, -11.6, 13.2], [80, 17.2, -11.4, 13.0], [86, 16.8, -11.2, 12.8], [92, 16.0, -11.0, 12.3], [98, 15.2, -11.0, 11.9], [104, 14.7, -11.2, 11.7],
    [109, 14.6, -11.5, 11.7], [114, 14.8, -11.9, 11.8], [120, 15.4, -12.1, 12.1], [124, 16, -11.6, 12.1], [128, 16.4, -10.2, 11.9], [131.5, 16.6, -8.3, 11.6], [136, 17, -5, 11.0]])
ROUND_F, ROUND_B, MID = 2.5, 2.8, 1.0                                      # 横截面有多方；前后分界在 y 多少
SHOULDER = (np.array([[8.4, 2.4, 136.7], [10.2, 2.4, 136.2], [11.9, 2.4, 135.6], [13.4, 2.4, 134.9], [14.6, 2.4, 133.9], [15.5, 2.3, 132.5]]),
            np.array([[8.4, 2.4, 136.7], [11.0, 2.5, 135.9], [13.7, 2.5, 134.9], [16.1, 2.4, 133.4], [18.1, 2.2, 130.4], [19.2, 2.2, 127.1]]))
HOLE_F = (np.array([[13.2, -4.4, 113.0], [12.9, -6.0, 116], [12.8, -6.8, 119], [13.0, -6.6, 122.5], [13.7, -5.2, 126.5], [14.7, -2.2, 130.3], [15.5, 2.3, 132.5]]),
          np.array([[14.9, -4.7, 112.1], [15.25, -5.7, 114.4], [15.4, -6.0, 117.0], [15.55, -6.1, 119.5], [16.2, -5.6, 122.6], [17.7, -3.4, 125.5], [19.2, 2.2, 127.1]]))
HOLE_B = (np.array([[13.2, 9.0, 113.0], [13.0, 10.3, 116], [13.0, 10.9, 119], [13.2, 10.7, 122.5], [13.8, 9.4, 126.5], [14.7, 6.6, 130.3], [15.5, 2.3, 132.5]]),
          np.array([[14.9, 9.6, 112.1], [15.25, 10.4, 114.4], [15.4, 10.6, 117.0], [15.5, 10.5, 119.5], [16.2, 9.9, 122.6], [17.7, 7.7, 125.5], [19.2, 2.2, 127.1]]))
CROTCH = (np.array([12.4, 2.2, 111.4]), np.array([13.3, 2.2, 109.8]))
NECK = np.array([[8.4, 2.4, 136.7], [7.7, 5.7, 136.4], [6.0, 8.7, 135.9], [3.3, 10.4, 135.4], [0, 11.0, 135.2]])     # 肩颈点到后中
NECK_OPEN = np.array([[7.6, -4.4, 133.8], [8.4, -.9, 135.7]])                # 门襟顶到肩颈点中间经过的点：敞开、扣上
NECK_SHUT = np.array([[5.6, -5.6, 132.9], [8.1, -1.6, 135.2]])
BLADE_X = np.array([0, 4, 8, 12, 15.0])
SLEEVE = np.array([                     # 沿手臂离肩关节多远；外、内、前、后四个半径
    [2, 6.0, 5.3, 6.0, 6.1], [10, 6.0, 5.0, 5.9, 6.1], [16, 5.9, 4.9, 5.8, 6.0], [22, 5.8, 4.8, 5.7, 5.9], [28, 5.5, 4.7, 5.4, 5.6], [34, 5.2, 4.6, 5.1, 5.2], [40, 4.9, 4.4, 4.9, 4.9]])

# 折痕表直接用开衫的：袖子那几条照搬，衣身的往里挪（装袖的袖窿靠里）、腰以下按衣长压缩
_BODY = [f for f in K.FOLDS if f.chart != "s"]
_SLV = [f for f in K.FOLDS if f.chart == "s"]
_CAP = (1, 3)                                                              # 落肩袖才有的肩头第二滴影子


@dataclass(frozen=True)
class Style:
    """尺寸是厘米，都按 1.62 米的母版身体。位置：袖子用「离肩关节多远」（肘 20.6，腕 40.8），衣身用离地高度。"""
    # 大形
    bottom: float = 86.0                # 下摆底边离地
    hem: float = 5.0                    # 下摆罗纹（或折边）多高
    hem_kind: str = "rib"               # rib 罗纹 / band 布腰头 / plain 平下摆
    wide: float = 0.0                   # 衣身半宽加多少
    bulk: float = 0.0                   # 前后各加多厚
    flare: float = 0.0                  # 下摆再往外放多少
    blouse: float = 0.8                 # 下摆收口上方鼓出多少
    drop: float = 0.3                   # 0 装袖，1 落肩
    arm: float = 0.0                    # 袖子加肥
    puff: float = 0.8                   # 袖口上方堆出多少
    spread: float = 20.0                # 配套的 Look.arms：垂手时上臂离身体几度，衣身越宽张得越开
    end: float = 42.0                   # 袖口到手臂哪儿
    cuff: float = 5.0
    cuff_kind: str = "rib"              # rib / elastic 松紧 / band 袖头 / roll 卷起来
    crush: float = 1.0                  # 袖口上方的横褶有多重
    fold: float = 0.8                   # 折痕深浅；硬挺的料子小一点
    slouch: float = 0.0                 # 袖子太长太宽，肘上肘下多出几道之字形的斜折，外侧跟着鼓两鼓
    calm: tuple = ()                    # 前襟那三道斜折不要哪几道（0 起）：和斜插袋交叉会画成一个叉
    # 前面
    front: str = "zip"                  # zip / button / pullover
    edge: tuple = ((84, 8.4), (100, 8.4), (115, 7.9), (124, 7.4), (131.4, 6.6))       # 门襟缝：(离地, 离中线)，从下往上，最后一个是领口；.4 是拉上
    placket: float = 3.0                # 扣子门襟多宽
    buttons: tuple = ()                 # 扣子离地多高
    pull: float = 0.0                   # 拉链头停在多高
    # 领子
    collar: str = "hood"                # hood / fold 翻领 / stand 立领 / rib 罗纹领
    collar_h: float = 3.2
    fall: float = 1.0                   # 翻领多大、帽子多大（倍数）
    wing: tuple = ()                    # 翻领的领尖：领口处、往后一点各一组 (外, 上, 沿门襟往下)，按 fall 放大；空着是垂下来的长尖
    snap: bool = False                  # 扣子做成小按扣：没有线眼，门襟另一边也是一颗颗的，领尖上各一颗
    cord: bool = True                   # 帽子抽绳
    # 口袋：(种类, 离门襟缝, 离下摆缝, 宽, 高, 哪边)；种类 patch 贴袋 / flap 带袋盖的贴袋 / slim 小胸袋；哪边 0 两边、1 左、-1 右
    pockets: tuple = ()
    welts: tuple = ()                   # 画上去的斜插袋：(种类 cut / zip / flap, (离门襟缝, 离下摆缝) 下端, 上端)
    kangaroo: bool = False
    # 画上去的线和图案
    raglan: bool = False
    yoke: float = 0.0                   # 后背过肩线离地多高，0 不要；front_yoke 同
    front_yoke: float = 0.0
    princess: float = 0.0               # 后背两道竖缝离中线多远
    center: bool = False                # 后中缝
    stripe: str = ""                    # 竖条颜色
    pattern: str = ""                   # raglan_sleeve 插肩袖换色 / rider 骑手服色块
    heart: bool = False
    elbow: str = ""                     # 肘部补丁颜色
    worn: bool = False
    sleeve_pocket: bool = False         # 左臂的拉链小袋
    tag: float = 0.0                    # 胸前名牌离下摆缝多高，0 不要
    epaulet: bool = False
    pen: bool = False
    # 颜色：deep 是折痕最深处，不写就由 main 推
    main: str = "#E9AC45"
    deep: str = ""
    second: str = "#33323A"
    second_deep: str = ""
    trim: str = ""                      # 罗纹、领子的颜色，空着跟大身
    inside: str = ""
    metal: str = "#C9CBD6"
    cord_c: str = "#F3EFE6"
    button: str = "#3A3330"
    stitch: str = ""                    # 明线颜色，空着是同色暗线
    shade: str = "#C8C3D2"
    ink: str = "#2A2230"


def tones(h, deep=""):
    """一种布的固有色、最深色、亮色、线色。深的往冷紫里走。"""
    c = rgb(h)
    d = rgb(deep) if deep else c * np.array([.60, .56, .68]) + np.array([.02, .015, .045])
    return np.stack([c, d, c + (1 - c) * .13, d * .52 + np.array([.03, .02, .05])]).astype(np.float32)


# ---- 底形 ----------------------------------------------------------------------------------------------
class Grid:
    """外层左半边的编号。body[i,j]，-1 是袖窿缺口；slv[k,m]，第 0 圈就是袖窿。"""

    def __init__(self):
        n, G = 0, -np.ones((TOP + 1, J + 1), int)
        for i in range(TOP + 1):
            for j in range(J + 1):
                if i > LOW and JB < j < JF:
                    continue
                if i == TOP and j >= JF:
                    G[i, j] = G[i, JB - (j - JF)]              # 肩线前后共用
                    continue
                G[i, j] = n
                n += 1
        R = np.empty((RINGS + 1, M), int)
        R[0] = [G[LOW, j] for j in range(JB, JF)] + [G[i, JF] for i in range(LOW, TOP)] + [G[i, JB] for i in range(TOP, LOW, -1)]
        for k in range(1, RINGS + 1):
            R[k] = np.arange(n, n + M)
            n += M
        self.body, self.slv, self.n = G, R, n
        self.ij = [(i, j) for i in range(TOP) for j in range(J) if i < LOW or j < JB or j >= JF]
        F = [[G[i, j], G[i + 1, j], G[i + 1, j + 1], G[i, j + 1]] for i, j in self.ij]
        self.nb = len(F)
        F += [[R[k, m], R[k + 1, m], R[k + 1, (m + 1) % M], R[k, (m + 1) % M]] for k in range(RINGS) for m in range(M)]
        self.F = F


class Cut:
    """一个款式的版型：横截面、前后片的面、门襟线、袖子的半径。"""

    def __init__(self, st):
        self.st = st
        self.z0 = st.bottom + st.hem
        mix = lambda q: q[0] * (1 - st.drop) + q[1] * st.drop
        self.shoulder, self.hole_f, self.hole_b, self.crotch = map(mix, (SHOULDER, HOLE_F, HOLE_B, CROTCH))
        for q in (self.hole_f, self.hole_b, self.crotch[None]):            # 衣身加宽，袖窿底跟着往外往下挪；肩头不动
            k = 1 - step(q[:, 2], 116, 130)
            q[:, 0] += st.wide * .7 * k
            q[:, 2] -= st.wide * .6 * k
            q[:, 1] += np.sign(q[:, 1] - 2.2) * st.bulk * .6 * k
        self.size = PchipInterpolator(SIZE[:, 0], SIZE[:, 1:])
        self.neck = NECK.copy()                                            # 帽子的领圈开得大，衬衫领、立领贴着脖子
        if st.collar != "hood":
            self.neck[:, 0] *= .90
            self.shoulder[0, 0] = self.neck[0, 0]
        e = np.array(st.edge, float)
        self.edge = PchipInterpolator(e[:, 0], e[:, 1])
        self.zn, self.xn = e[-1]
        self.z1 = float(self.crotch[2]) + 1.0
        self.tight = st.cuff_kind in ("rib", "elastic", "band")
        self.seam_s = st.end - st.cuff
        self.sl = [PchipInterpolator(SLEEVE[:, 0], SLEEVE[:, k]) for k in range(1, 5)]

    def ease(self, z):
        st, t = self.st, np.asarray(z, float) - self.z0
        gather = st.hem_kind != "plain"
        q = np.interp(t, [-6, -.5, 2.5, 7, 16], [-.5, -.3, 1, .75, 0] if gather else [0, 0, 0, 0, 0])
        return st.blouse * q + st.flare * np.interp(t, [-6, 0, 22], [1.1, 1, 0])

    def dims(self, z):
        st = self.st
        w, f, b = np.moveaxis(self.size(np.clip(z, 72, 136)), -1, 0)
        e, k = self.ease(z), 1 - step(z, 118, 131)
        return w + st.wide * k + e, f - (st.bulk * k + e * .8), b + st.bulk * k + e * .8

    def xe(self, z):
        q = self.st.edge
        return self.edge(np.clip(z, q[0][0], q[-1][0]))

    def front_y(self, x, z):
        w, f, _ = self.dims(z)
        return MID + (f - MID) * np.clip(1 - np.clip(np.abs(x) / (w + 1.2), 0, .999) ** ROUND_F, 0, 1) ** (1 / ROUND_F)

    def section(self, z):
        """高度 z 的横截面，从后中到门襟缝的密点。"""
        w, f, b = self.dims(z)
        t = np.linspace(0, np.pi, 1400)
        s, c = np.sin(t), np.cos(t)
        n = np.where(c > 0, ROUND_B, ROUND_F)
        x = w * np.abs(s) ** (2 / n)
        y = np.where(c > 0, MID + (b - MID) * np.abs(c) ** (2 / n), MID + (f - MID) * np.abs(c) ** (2 / n))
        xe = float(self.xe(z)) * (0 if self.st.front == "pullover" else 1)
        k = np.nonzero((c < 0) & (x < xe))[0]
        k = k[0] if len(k) else len(t)
        P = np.stack([x, y, np.full_like(x, z)], -1)[:k]
        return np.concatenate([P, [[xe, P[-1, 1] if xe > .8 else f, z]]])

    def sleeve_r(self, s):
        st = self.st
        k = step(s, 0, 10) * st.arm
        hump = st.puff * np.exp(-((s - self.seam_s + 3.2) / 3.4) ** 2) if self.tight else 0
        q = [f(np.clip(s, SLEEVE[0, 0], SLEEVE[-1, 0])) for f in self.sl]
        if st.slouch:                                                      # 肘上鼓一下、肘下折进去、小臂再鼓一下
            k = k + st.slouch * (1.5 * np.exp(-((s - 18) / 3.2) ** 2) - .9 * np.exp(-((s - 23.4) / 2.0) ** 2) + 1.3 * np.exp(-((s - 27.6) / 2.4) ** 2) - .8 * np.exp(-((s - 32) / 1.7) ** 2))
        return [r + k * a + hump * h for r, a, h in zip(q, (1, .55, .8, .8), (1.1, .5, .9, .9))]

    def cuff_r(self):
        if self.st.cuff_kind == "roll":
            return [r - .15 for r in self.sleeve_r(self.seam_s)]
        big = max(0, 30 - self.seam_s) * .06                               # 推到小臂上的袖口要宽一点
        return [4.35 + big, 3.75 + big, 4.3 + big, 4.3 + big] if self.st.cuff_kind != "band" else [4.7, 4.0, 4.6, 4.6]


def base(st):
    """光顺的底形（没有折痕）。返回 (Grid, 位置)。"""
    g, cut = Grid(), Cut(st)
    g.cut = cut
    G, R = g.body, g.slv
    pins, tri, X, hard = [], [], np.zeros((g.n, 3)), 200

    def pin(ids, Q, w):
        for a, q in zip(ids, Q):
            X[a] = q
            pins.append((a, q, w))

    def lay(ids, P, w, tight=1.):
        pin(ids, along(curve(P), 1 - (1 - np.linspace(0, 1, len(ids))) ** tight), w)
    z0, z1 = cut.z0, cut.z1
    c = cut.section(z1)
    L = arc(c)
    near = lambda q: L[np.argmin(((c[:, :2] - q) ** 2).sum(1))] / L[-1]
    ub, uf = near(cut.hole_b[0, :2]), near(cut.hole_f[0, :2])
    top = np.concatenate([np.linspace(0, ub, JB + 1)[:-1], np.linspace(ub, uf, SIDE + 1)[:-1], np.linspace(uf, 1, SHO + 1)])
    g.cols = lambda t: np.linspace(0, 1, J + 1) * (1 - t ** 1.5) + top * t ** 1.5
    for i in range(LOW + 1):
        t = i / LOW
        X[G[i]] = along(cut.section(z0 + (z1 - z0) * t), g.cols(t))
        if i < LOW - 1:
            pin(G[i], X[G[i]], .6 if i else 60)
        pin(G[i, J:], X[G[i, J:]], hard)
    # 门襟、领口
    xn = 0 if st.front == "pullover" else cut.xn
    z = np.linspace(z1, cut.zn, 60)
    x = cut.xe(z) * (0 if st.front == "pullover" else 1)
    pin(G[LOW:KN + 1, J], along(np.stack([x, cut.front_y(x, z), z], -1), np.linspace(0, 1, KN - LOW + 1)), hard)
    t = np.clip(xn / 6.5, 0, 1)
    knee = X[G[KN, J]].copy()
    lay(G[KN:, J], [knee, *(NECK_SHUT * (1 - t) + NECK_OPEN * t) * [cut.neck[0, 0] / NECK[0, 0], 1, 1], cut.neck[0]], hard)
    lay(G[TOP, NECK_N::-1], cut.neck, hard)
    lay(G[TOP, NECK_N:JB + 1], cut.shoulder, hard, 1.3)
    lay(G[LOW:, JF], cut.hole_f, hard)
    lay(G[LOW:, JB], cut.hole_b, hard)
    lay(G[LOW, JB:JF + 1], [cut.hole_b[0], cut.crotch, cut.hole_f[0]], hard)
    zs = np.array([z1, 119, 125, 130, 133.4])
    lay(G[LOW:, 0], np.concatenate([np.stack([0 * zs, cut.dims(zs)[2], zs], -1), NECK[-1:]]), 20)

    def coons(ids):
        """横竖两向插出一片的 (x, z)。"""
        E = X[ids]
        u, v = np.linspace(0, 1, E.shape[1])[None, :, None], np.linspace(0, 1, E.shape[0])[:, None, None]
        P = E[:, :1] * (1 - u) + E[:, -1:] * u + E[:1] * (1 - v) + E[-1:] * v
        return P - (E[0, 0] * (1 - u) * (1 - v) + E[0, -1] * u * (1 - v) + E[-1, 0] * (1 - u) * v + E[-1, -1] * u * v)
    P = coons(G[LOW:, :JB + 1])                                            # 上背落到肩胛的面上
    blade = np.interp(np.abs(P[..., 0]), BLADE_X, [0, .05, .35, 1.4, 2.6]) * (1 + 1.2 * step(P[..., 2], 124, 134))
    P[..., 1] = np.interp(P[..., 2], zs, cut.dims(zs)[2]) - blade
    for i in range(1, UP - 1):
        pin(G[LOW + i, 1:JB - 2], P[i, 1:JB - 2], 1.2)
    P = coons(G[LOW:, JF:])
    P[..., 1] = cut.front_y(P[..., 0], P[..., 2])
    for i in range(1, KN - LOW + 1):
        pin(G[LOW + i, JF + 3:J], P[i, 3:-1], 1.2)
    # 袖子
    phi = 180 - (np.arange(M) - SIDE / 2) * 360 / M
    rel = X[R[0]] - ARM0
    s0 = rel[:, 0] * np.cos(A0) - rel[:, 2] * np.sin(A0)
    long, end = RINGS - STACK, cut.seam_s
    knee_s, cr = end - 9.5, cut.cuff_r()
    g.ring_t = np.tile(s0, (RINGS + 1, 1))
    for k in range(1, RINGS + 1):
        s = s0 + (knee_s - s0) * k / long if k <= long else np.full(M, knee_s + (end - .3 - knee_s) * (k - long) / STACK)
        r = cut.sleeve_r(s)
        if k >= RINGS - 2 and cut.tight:                                   # 最后两圈翻到袖口上面，再收进缝里
            q, ds = [(.86, -.5), (.50, .25), (.0, -.15)][k - RINGS + 2]
            r = [a * q + (b + .12) * (1 - q) for a, b in zip(cut.sleeve_r(s - 1), cr)]
            s = np.full(M, end + ds)
        g.ring_t[k] = s
        w = hard if k >= RINGS - 1 else 8 if k >= long + 2 else np.clip((k - 1) / 6, 0, 1) ** 2 * .8
        if w:
            pin(R[k], ring(phi, s, r), w)
    g.ring_s, g.phi, g.end = g.ring_t, phi, end

    def line(ids, close=False):
        ids = list(ids) + (list(ids[:2]) if close else [])
        tri.extend((a, b, c, 1.) for a, b, c in zip(ids, ids[1:], ids[2:]))
    for i in range(TOP + 1):
        if i <= LOW:
            line(G[i])
        else:
            line(G[i, :JB + 1]), line(G[i, JF:])
    for j in range(J + 1):
        line(G[:, j] if j <= JB or j >= JF else G[:LOW + 1, j])
    for s in range(SHO + 1):
        tri.append((G[TOP - 1, NECK_N + s], G[TOP, NECK_N + s], G[TOP - 1, JF + SHO - s], 1.))
    for k in range(1, RINGS + 1):
        line(R[k], True)
    for m in range(M):
        line(R[:RINGS, m])
        if m >= SIDE:                                                      # 过袖窿：肩头光滑连过去，越往腋下越是一条褶
            up = m - SIDE if m <= SIDE + UP else M - m
            a = G[min(LOW + up, TOP), JF + 1 if m <= SIDE + UP else JB - 1]
            tri.append((a, R[0, m], R[1, m], float(np.clip((X[R[0, m], 2] - 115) / 9, 0, 1))))
    X = fair(g.n, tri, pins)
    X[G[:, 0], 0] = 0
    return g, X


# ---- 折痕 ----------------------------------------------------------------------------------------------
# slouch 的斜折：起点、拐点、终点（角度：0 朝外、90 朝前；离肩关节多远），深、影
SLOUCH = (((132, 13.6), (88, 14.0), (30, 20.5), .75, .62), ((20, 21.6), (62, 23.2), (112, 22.6), 1.0, .85), ((116, 22.4), (70, 26.0), (24, 25.0), .7, .70), ((24, 26.0), (60, 30.4), (114, 28.6), .9, .80), ((112, 29.6), (76, 31.6), (30, 33.2), .7, .65))


def folds(st, side):
    """这个款式的折痕：开衫的表挪位置、改轻重，再加袖口上方的横褶和下摆的小帐篷。side = -1 时后背取镜像。"""
    out, z0, end = [], st.bottom + st.hem, st.end - st.cuff
    dx = -2.5 * (1 - st.drop) + st.wide * .3
    for n, f in enumerate(_BODY):
        if n == 5 or n in _CAP and st.drop < .6:                           # 第 5 条是往开衫贴袋甩的，和下面几条打架
            continue
        q = np.array(f.nodes, float)
        a = np.abs(q[:, 0])
        q[:, 0] = np.sign(q[:, 0]) * np.maximum(a + dx * step(a, 6, 12), 0)
        q[:, 1] = np.where(q[:, 1] < 108, z0 + (q[:, 1] - 78.3) * (108 - z0) / (108 - 78.3), q[:, 1])
        if n < 4 and st.drop < .6:                                         # 装袖的肩头贴身，那滴影子要短
            q = q[2:]
            q[0, 5], q[0, 2:4] = .3, .08
        q[:, 4] *= st.fold
        q[:, 5] *= (.62 + .38 * st.drop) if n < 4 else 1
        if f.chart == "k":                                                 # 夹克的后背没有针织纹撑着，折痕要画得肯定一点
            q[:, 5] = np.minimum(q[:, 5] * 1.9, .78)
        elif n >= 4:
            q[:, 5] = np.minimum(q[:, 5] * 1.3, .7)
        out.append(replace(f, nodes=tuple(map(tuple, q))))
    for f in _SLV:
        q = np.array(f.nodes, float)
        q[:, 5] = np.minimum(q[:, 5] * 1.2, .82)
        q[:, 1] = np.where(q[:, 1] > 9, 9 + (q[:, 1] - 9) * min((end - 9) / 22, 1.12), q[:, 1])
        q[:, 4] *= st.fold
        out.append(replace(f, nodes=tuple(map(tuple, q))))
    x = 12.3 + st.drop * 2.3 + st.wide * .5                               # 前襟：腋下往胸前甩两道，腰侧往下摆甩一道
    for n, f in enumerate((((x, 122.5, .05, .1, 0, .1), (x - 1.0, 118.5, .2, .9, .10, .5), (x - 2.6, 113.0, .24, 1.3, .16, .55), (x - 3.9, 107.5, .16, .8, .10, .4), (x - 4.6, 103.5, .04, .08, 0, .1)),
              ((x + .3, 115.5, .05, .1, 0, .2), (x - .3, 111.5, .22, 1.0, .14, .6), (x - 1.5, 106.0, .24, 1.2, .18, .55), (x - 2.4, 101.0, .05, .1, 0, .15)),
              ((x + 1.6, z0 + 13.5, .05, .1, 0, .2), (x + .7, z0 + 10.0, .22, 1.1, .14, .55), (x - .7, z0 + 5.5, .22, 1.2, .16, .5), (x - 1.8, z0 + 2.0, .05, .1, 0, .15)))):
        if n in st.calm:
            continue
        out.append(Fold("f", tuple((a, b, c, d, e * st.fold, t * min(1, .3 + st.fold * .8)) for a, b, c, d, e, t in f), -1))
    if st.crush:                                                           # 每条：中间角度、半宽、离袖口缝多远、两头翘起多少、深、影
        for c, half, up, lift, deep, tone in ((-8, 74, 1.6, 1.5, .55, .85), (28, 62, 4.3, 1.9, .55, .70), (-58, 50, 6.0, 2.0, .45, .55), (172, 60, 2.6, -1.0, .45, .55), (96, 38, 7.4, 1.6, .35, .5)):
            t = np.array([-1, -.72, -.3, .15, .6, 1])
            w = np.array([.04, .16, .26, .28, .18, .04])
            q = np.stack([c + half * t, end - up - lift * t ** 2 - .25 * np.sin(3 * t), w, w * 3.2, deep * st.crush * (1 - t ** 4), tone * min(st.crush, 1) * (1 - .5 * t ** 2)], -1)
            out.append(Fold("s", tuple(map(tuple, q)), 1, .9, .3))
    for (p0, s0), (p1, s1), (p2, s2), deep, tone in SLOUCH if st.slouch else ():
        t = np.linspace(0, 1, 6)
        w = np.array([.04, .18, .26, .24, .14, .04])
        for k in (1, -1):                                                  # 袖子前后两面各一套，后面那套往下错一点，正面看两边不重
            q = np.stack([k * ((1 - t) ** 2 * p0 + 2 * t * (1 - t) * p1 + t * t * p2), ((1 - t) ** 2 * s0 + 2 * t * (1 - t) * s1 + t * t * s2 + .8 * (k < 0)) * end / 37, w, w * 6,
                          deep * st.slouch * np.sin(np.pi * t), tone * min(st.slouch, 1) * np.sin(np.pi * np.clip(t, .06, .94)) ** .5], -1)
            out.append(Fold("s", tuple(map(tuple, q)), k, .9, .3))
    if st.hem_kind != "plain" and st.blouse > .3:
        for c, x, h, tone in (("f", 11.2, 4.4, .55), ("f", 14.6, 5.4, .5), ("k", 12.4, 5.0, .5), ("k", -7.0, 4.2, .5), ("k", 2.2, 3.6, .42), ("k", -12.6, 5.2, .5)):
            s = np.sign(x)
            out.append(Fold(c, ((x, z0 + h, .03, .05, 0, .1), (x + .15 * s, z0 + h * .55, .12, .6, .12 * st.fold, tone), (x + .5 * s, z0 + .2, .18, 1.4, .2 * st.fold, tone + .1)), -1 if c == "f" else 1))
    if side < 0:
        out = [replace(f, nodes=tuple((-n[0], *n[1:]) for n in f.nodes), hard=-f.hard) if f.chart == "k" else f for f in out]
    return out


class Cloth(K.Cloth):
    """底形的密采样；和开衫的只差布线。"""

    def __init__(self, g, X, N, k=8):
        self.g, self.X = g, X
        q = np.array(g.F)
        t = (np.arange(k) + .5) / k
        a, b = [c.ravel() for c in np.meshgrid(t, t, indexing="ij")]
        w = np.stack([(1 - a) * (1 - b), a * (1 - b), a * b, (1 - a) * b])
        mix = lambda A: np.einsum("wk,nwd->nkd", w, A[q]).reshape(-1, 3)
        self.P, self.N = mix(X), unit(mix(N))
        k0, m0 = np.divmod(np.arange(len(q) - g.nb), M)
        m1 = (m0 + 1) % M
        s = np.einsum("wk,nw->nk", w, np.stack([g.ring_t[k0, m0], g.ring_t[k0 + 1, m0], g.ring_t[k0 + 1, m1], g.ring_t[k0, m1]], 1)).ravel()
        phi = (g.phi[m0][:, None] - 360 / M * b[None]).ravel()
        self.at = {"s": (np.tile(np.arange(g.nb * k * k, len(self.P)), 3), cKDTree(np.concatenate([np.stack([(phi + o) * self.PHI, s], 1) for o in (-360, 0, 360)])))}
        self.half = len(self.P)
        self.P, self.N = [np.concatenate([v, v * [-1, 1, 1]]) for v in (self.P, self.N)]
        body = np.tile(np.arange(self.half) < g.nb * k * k, 2)
        for c, y in (("f", -1), ("b", 1), ("k", 1)):
            i = np.nonzero(body & (self.N[:, 1] * y > .1))[0]
            self.at[c] = i, cKDTree(self.P[i] * [1, .1, 1])
        self.skin = np.nonzero(body)[0]
        self.tree = cKDTree(self.P[self.skin])

    def nearest(self, P):
        """衣身上最近处的 (位置, 法线)，抹匀过。"""
        d, i = self.tree.query(P, 8)
        w = 1 / (d ** 2 + .05)
        w = (w / w.sum(-1, keepdims=True))[..., None]
        i = self.skin[i]
        return (self.P[i] * w).sum(-2), unit((self.N[i] * w).sum(-2))


def rim(g, X, n=900):
    """袖窿一圈的密点，和每点有多靠近腋下（肩头 0，腋下 1）。"""
    P = along(np.concatenate([X[g.slv[0]], X[g.slv[0, :1]]]), np.linspace(0, 1, n))
    return P, 1 - step(P[:, 2], 117, 125)


def press(g, X, N, lines, fs):
    """折痕让底形往里陷多少。谷不能比网格还窄，不然一个点陷一个点不陷。缝上不动。"""
    h, G, R = np.zeros(len(X)), g.body, g.slv
    body = np.zeros(len(X), bool)
    body[G[G >= 0]] = True
    arm = ~body
    arm[R[0]] = True
    for line, f in zip(lines, fs):
        ids = np.nonzero(arm if f.chart == "s" else body)[0]
        ok, d, q = across(line, X[ids], N[ids])
        h[ids[ok]] += q[:, 2] * bell(d, np.maximum(np.where(d > 0, q[:, 0], q[:, 1]) * 1.3, 1.45))
    C, k = rim(g, X)
    d, i = cKDTree(C).query(X)
    h += .28 * k[i] * bell(d, np.where(arm, 2.2, 1.0))
    k = np.ones(len(X))
    k[G[1]], k[G[0]] = .55, 0
    k[G[G[:, J - 1] >= 0, J - 1]] *= .6
    k[G[:, J]] = 0
    k[G[TOP - 1, :NECK_N + 1]], k[G[TOP, :NECK_N + 1]] = .6, 0
    k[R[RINGS - 1]], k[R[RINGS]] = .4, 0
    return h * k


def apart(g, X, gap=.25):
    """站着时袖子贴着衣身：把袖子里侧推到衣身外面留一丝缝。腋下往下几厘米本来就叠着，那儿不推。"""
    R = g.slv
    F = np.array(g.F[:g.nb])
    F = F[(X[F][:, :, 0].min(1) > 8) & (X[F][:, :, 2].max(1) < g.cut.crotch[2] + 10)]
    t = (np.arange(4) + .5) / 4
    a, b = [c.ravel() for c in np.meshgrid(t, t, indexing="ij")]
    w = np.stack([(1 - a) * (1 - b), a * (1 - b), a * b, (1 - a) * b])
    N = vnormals(X, g.F[:g.nb])
    P, N = [np.einsum("wk,nwd->nkd", w, A[F]).reshape(-1, 3) for A in (X, N)]
    N, X, tree = unit(N), X.copy(), cKDTree(P)
    zc = g.cut.crotch[2]
    far = step(X[R[1:], 2], zc - 2.5, zc - 6)
    inner = np.abs((g.phi + 180) % 360 - 180) > 55
    room = np.clip(g.ring_t[1:], 0, 40) * np.radians(g.cut.st.spread - 19)     # 进游戏手臂会再张开这么多，不用全推掉，不然里面的衬衫袖子没地方待
    for _ in range(6):
        d, i = tree.query(X[R[1:]])
        s = ((X[R[1:]] - P[i]) * N[i]).sum(-1) + room
        push = (np.clip(gap - s, 0, 2) * far * (d < 2.5) * inner)[..., None] * N[i]
        for _ in range(2):
            p = np.concatenate([0 * push[:1], push, 0 * push[:1]])
            push = np.where(np.abs(push).sum(-1, keepdims=True) > 0, push, (p[:-2] + p[2:] + np.roll(push, 1, 1) + np.roll(push, -1, 1)) / 4)
        X[R[1:RINGS]] += push[:-1]
    return X


def shading(g, X0, X1, relief=.18):
    """打光用的法线：大形看光顺的底形，折痕只露两成，明暗交界才干净；袖口的堆褶按真形。返回 (每点法线, 袖子那面的袖窿一圈)。"""
    G, R = g.body, g.slv
    k = np.full((g.n, 1), relief)
    k[R[1:]] = (relief + .45 * step(g.ring_t[1:], g.end - 9, g.end - 4))[..., None]
    out = []
    for F in (g.F[:g.nb], g.F[g.nb:]):
        n, A = unit(vnormals(X0, F) * (1 - k) + vnormals(X1, F) * k), links(F, g.n)
        for _ in range(9):
            n = unit(n + A @ n)
        out.append(n)
    body, arm = out
    body[G[:, 0], 0] = 0
    open_ = np.clip(X0[G[4, J], 0] / 5, 0, 1)
    turn = 1 - (.25 + .25 * open_) * step(np.arange(J + 1), JF - 1, JF + 4)      # 前襟往正前方扳一点，影子留在腋下
    for j in range(JF - 1, J + 1):
        i = G[G[:, j] >= 0, j]
        body[i, 0] *= 1 - (1 - turn[j]) * step(X0[i, 2], 133, 126)
    body = unit(body)
    g.turn = turn
    w = step(X0[R[0], 2], 116, 126)[:, None]
    both = body[R[0]] + arm[R[0]]
    a, b = body[R[0]] * (1 - w) + both / 2 * w, arm[R[0]] * (1 - w) + both / 2 * w
    n = arm
    n[G[G >= 0]] = body[G[G >= 0]]
    n[R[0]] = a
    return unit(n), unit(b)


# ---- 纸样 ----------------------------------------------------------------------------------------------
def patterns(g, net):
    """后片、前片、袖片的纸样。前片的横坐标从门襟缝往侧缝数，竖坐标从下摆缝往上数。"""
    G, R, X = g.body, g.slv, g.X
    col = arc(X[G[4, :]])
    for name, take in (("back", lambda j: j < JS), ("front", lambda j: j >= JS)):
        F = [f for f, (_, j) in zip(g.F, g.ij) if take(j)]
        ids, inv = np.unique(np.array(F), return_inverse=True)
        at = {}
        for i in range(TOP + 1):
            for j in range(J + 1):
                if G[i, j] >= 0 and (j <= JS if name == "back" else j >= JS):
                    at.setdefault(int(G[i, j]), (i, j))
        init = np.array([[(0 if name == "back" else col[JS]) - col[at[int(k)][1]], X[k, 2]] for k in ids])
        U = flatten(X[ids], inv.reshape(-1, 4).tolist(), init, [np.nonzero(ids == G[i, 0])[0][0] for i in range(TOP + 1)] if name == "back" else ())
        if name == "front":
            a, b = [U[np.nonzero(ids == G[i, J])[0][0]] for i in (0, LOW)]
            t = np.arctan2(b[0] - a[0], b[1] - a[1])
            U = (U - a) @ np.array([[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]])
        net.lay(name, ids, U[:, 0], U[:, 1])
    m = (np.arange(M + 1) + SEW) % M
    V, n = X[R[:, m]].reshape(-1, 3), M + 1
    F = [[k * n + t, (k + 1) * n + t, (k + 1) * n + t + 1, k * n + t + 1] for k in range(RINGS) for t in range(M)]
    a = arc(np.concatenate([X[R[14]], X[R[14, :1]]]))
    s = g.ring_s[:, m]
    U = flatten(V, F, np.stack([np.broadcast_to(a, s.shape), -s], -1).reshape(-1, 2)).reshape(RINGS + 1, n, 2)
    q = U[-1, -1] - U[-1, 0]
    t = -np.arctan2(q[1], q[0])
    U = (U - U[-1, 0]) @ np.array([[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]])
    net.lay("sleeve", R[:, m[:-1]], U[:, :-1, 0], U[:, :-1, 1])
    net.wrap["sleeve"] = {int(i): U[k, -1] for k, i in enumerate(R[:, SEW])}
    g.sleeve_uv = np.roll(U[:, :-1], SEW, 1)                               # [圈, 列]


# ---- 缝上去的件 -------------------------------------------------------------------------------------------
IN_COL = [0, 3, NECK_N, 8, JB, JS, JF, JF + 3, J]
IN_ROW = [0, 3, 6, 9, 12, 15, LOW, LOW + 4, KN, TOP]


def lining(net, isl, ids, depth, a=0.):
    """里子的贴图只看多深：0 露在外面，1 最里面。"""
    net.lay(isl, ids, np.broadcast_to(np.asarray(a, float), np.shape(ids)), np.broadcast_to(np.asarray(depth, float) * 6, np.shape(ids)))


class Tailor:
    """把领子、口袋这些件加到 Net 里：法线按自己的形体算，跟着最近的衣身走。"""

    def __init__(self, st, g, net, cloth, X):
        self.st, self.g, self.net, self.cloth = st, g, net, cloth
        self.ids = np.unique(g.body[g.body >= 0])
        self.near = cKDTree(X[self.ids])
        self.soft, self.firm = [], []

    def add(self, P, N=None, src=None, soft=True):
        sh = P.shape[:-1]
        Q = P.reshape(-1, 3)
        if src is None:
            src = self.ids[self.near.query(Q)[1]]
        ids = self.net.add(P, np.broadcast_to(np.asarray(src).reshape(sh if np.ndim(src) else ()), sh), N if N is not None else np.zeros_like(P))
        if soft:
            self.soft.append(ids.ravel())
        return ids

    def sheet(self, P, isl, uv, face, smooth=2, close=False):
        """(m, n, 3) 的点铺成面；face(P 中心) 给出大致朝外的方向，用来定正反。uv 是 (m, n, 2) 的纸样坐标。"""
        m, n, _ = P.shape
        q = np.arange(m * n).reshape(m, n)
        F = [[q[i, j], q[i + 1, j], q[i + 1, j + 1], q[i, j + 1]] for i in range(m - 1) for j in range(n - 1)]
        V = P.reshape(-1, 3)
        N = vnormals(V, F)
        if (N * face(V)).sum() < 0:
            F, N = [f[::-1] for f in F], -N
        if smooth:
            A = links(F, len(V))
            for _ in range(smooth):
                N = unit(N + A @ N)
        ids = self.add(P, N.reshape(P.shape))
        for f in F:
            self.net.face(ids.ravel()[f], isl)
        self.net.lay(isl, ids, uv[..., 0], uv[..., 1])
        return ids

    def box(self, c, X_, Y_, Z_, size, sw, bevel=.18, front=None):
        """小硬件：长宽厚的盒子，Z_ 朝外，前面一圈小倒角。sw 是色块号；front 给 (片名, 半宽, 半高) 时正面画那张图。"""
        w, h, d = np.array(size) / 2
        k = min(bevel, w * .5, h * .5)
        X_, Y_, Z_, c = map(np.asarray, (X_, Y_, Z_, c))
        at = lambda a, b, e: c + X_ * a + Y_ * b + Z_ * e
        ring_ = lambda a, b, e: np.stack([at(-a, -b, e), at(a, -b, e), at(a, b, e), at(-a, b, e)])
        P = np.stack([ring_(w, h, -d), ring_(w, h, d - k * .6), ring_(w - k, h - k, d)])
        src = self.ids[self.near.query(c)[1]]
        N = unit((P - c) + Z_ * d * 1.5)
        ids = self.add(P, N, src)
        for a, b in ((0, 1), (1, 2)):
            for i in range(4):
                j = (i + 1) % 4
                self.net.face([ids[a, i], ids[a, j], ids[b, j], ids[b, i]], "bits")
        swatch(self.net, ids, sw)
        cap = self.add(P[2], np.broadcast_to(Z_, (4, 3)), src)
        self.net.face(list(cap), front[0] if front else "bits")
        if front:
            self.net.lay(front[0], cap, np.array([-1, 1, 1, -1]) * front[1], np.array([-1, -1, 1, 1]) * front[2])
        else:
            swatch(self.net, cap, sw)
        self.firm.append(np.concatenate([ids.ravel(), cap]))

    def disc(self, c, T, A, O, r, h=.28, n=9, sw=2):
        """扣子：一圈边、一圈凹进去的面。"""
        th = np.arange(n) * 2 * np.pi / n
        d = np.cos(th)[:, None] * A + np.sin(th)[:, None] * T
        src = self.ids[self.near.query(c)[1]]
        q = [self.add(c + d * r * a + O * b, unit(d * k + O * (1.1 - k)), src) for a, b, k in ((1, -.08, 1), (.94, h, .6), (.62, h * .75, 0))]
        for lo, hi in zip(q, q[1:]):
            self.net.strip(hi, lo, "button", True)
        self.net.face(list(q[-1]), "button")
        for i, a in zip(q, (1.12, .93, .62)):
            self.net.lay("button", i, np.cos(th) * a, np.sin(th) * a)
        self.firm.append(np.concatenate(q))


SW = 8                                                                     # 色块：金属亮、金属暗、扣子、绳子、白、黑塑料、大身、大身深


def swatch(net, ids, k):
    ids = np.asarray(ids).ravel()
    a = np.linspace(.3, .7, len(ids))
    net.lay("bits", ids, k + a, .3 + .4 * (np.arange(len(ids)) % 2))


def loop_frame(X, g, n):
    """领口一圈（门襟顶 0 到后中 1）n 个站点：(位置, 朝外的水平方向, 朝门襟的方向, 参数)。"""
    G = g.body
    P = curve(X[np.concatenate([G[KN:, J], G[TOP, NECK_N - 1::-1]])], 600)
    t = np.linspace(0, 1, n)
    Q = along(P, t)
    T = np.gradient(along(P, np.linspace(0, 1, 200)), axis=0)
    T = np.stack([np.interp(t, np.linspace(0, 1, 200), T[:, k]) for k in range(3)], -1)
    T[-1] = -1, 0, 0
    o = unit(np.stack([T[:, 1], -T[:, 0], 0 * T[:, 0]], -1))
    o[(o * (Q - [0, 2.8, 0]))[:, :2].sum(1) < 0] *= -1
    o[-1] = 0, 1, 0
    Q[-1, 0] = 0
    return Q, o, -unit(T), t


def span(table, t, n=None):
    """站点表 [(参数, ((外, 上, 前), …)), …] 插到 t 上：(len(t), 几个控制点, 3)；给 n 就沿截面再抹圆成 n 点。"""
    a = np.array([q[0] for q in table], float)
    q = PchipInterpolator(a, np.array([q[1] for q in table], float), axis=0)(t)
    return q if n is None else np.stack([curve(x, 300)[np.searchsorted(arc(curve(x, 300)), np.linspace(0, arc(curve(x, 300))[-1], n)).clip(0, 299)] for x in q])


# 帽子搭在背后：从领缝下面往外翻、垂到底、鼓出来、到帽口、再翻进里面。(外, 上, 前)，前是沿领口朝门襟
HOOD = (
    (0.0, ((.0, -.5, .1), (.3, -.35, .2), (.7, -.5, .4), (1.3, -.7, .6), (1.75, -.35, .6), (1.7, .25, .5), (1.15, .75, .3), (.4, .9, .15), (.0, .45, 0), (.15, .1, -.2), (.4, .0, -.4))),
    (0.2, ((.0, -.5, 0), (.6, .1, 0), (1.3, -.2, 0), (2.6, -.9, 0), (3.4, -.2, 0), (3.4, .9, 0), (2.4, 2.0, 0), (.9, 2.4, 0), (.2, 1.5, 0), (.6, .8, 0), (1.2, .6, 0))),
    (0.45, ((.0, -.4, 0), (1.0, .0, 0), (2.2, -.4, 0), (4.1, -1.2, 0), (5.1, -.4, 0), (5.1, 1.0, 0), (3.7, 2.6, 0), (1.4, 3.1, 0), (.5, 2.0, 0), (1.3, 1.0, 0), (2.3, .7, 0))),
    (0.72, ((.0, -.4, 0), (1.3, -3.2, 0), (2.0, -8.0, 0), (3.0, -12.4, 0), (5.4, -11.4, 0), (7.9, -6.0, 0), (6.4, .3, 0), (3.0, 3.9, 0), (1.6, 2.2, 0), (3.0, -2.5, 0), (4.4, -6.0, 0))),
    (1.0, ((.0, -.4, 0), (1.3, -4.8, 0), (1.5, -11.5, 0), (1.9, -17.2, 0), (4.2, -16.6, 0), (8.0, -10.2, 0), (7.6, -1.6, 0), (3.4, 3.4, 0), (1.9, 1.8, 0), (3.2, -4.5, 0), (4.6, -9.5, 0))))


def fold_collar(h, k, wing=()):
    """翻领：里面贴脖子的一圈、折线、翻下来的外面、压在衣身上的边、背面。k 是翻下来那片多大，l 是折线往脖子靠多少。"""
    q = lambda edge, mid, h, f, l: ((-.35, -1.3, 0), (-.25 - l * .5, h * .5, 0), (-.10 - l, h, f * .15), (.38 - l, h + .16, f * .25), (*mid, f * .55), (*(np.add(mid, edge) / 2 + [.1, .1]), f * .78), (*edge, f), (edge[0] - .1, edge[1] - .25, f * .97), (*(np.add(mid, edge) / 2 - .2), f * .75), (mid[0] - .25, mid[1] - .35, f * .5), (.25 - l * .7, h - .5, f * .15), (.15, -.4, 0))
    if wing:                                                               # 短而宽的领尖，下沿差不多是平的
        (a, b, c), (d, e, f) = np.multiply(wing, k)
        return ((0.0, q((a, b), (a * .55, .4 * k), h * .60, c, 0)), (0.2, q((d, e), (d * .55, .6 * k), h * .85, f, .1)), *fold_collar(h, k)[2:])
    return ((0.0, q((4.6 * k, -3.0 * k), (2.5 * k, .2), h * .60, 3.4 * k, 0)), (0.2, q((3.9 * k, -2.2 * k), (2.2 * k, .5), h * .85, 1.6 * k, .1)),
            (0.45, q((1.9 * k, -.7), (1.0 * k, .8), h * .66, .3, .15)), (0.75, q((1.6 * k, -2.6 * k), (.75 * k, .5), h * .88, 0, .7)), (1.0, q((1.5, -3.2 * k), (.7, .3), h, 0, 1.15)))


def stand_collar(h, lean, thick=.55):
    """立领、罗纹领：越往上越往脖子收，两侧和后面收得多。"""
    q = lambda h, l: ((.05, -.5, 0), (.12 - l * .30, h * .3, 0), (.14 - l * .70, h * .7, 0), (.12 - l, h - .15, 0), (-.12 - l, h + .1, 0), (-thick + .15 - l, h - .15, 0), (-thick - .05 - l * .5, h * .55, 0), (-thick + .1, -1.6, 0))
    return tuple((t, q(h * a, lean * b)) for t, a, b in ((0, .94, .35), (.25, .97, .8), (.5, 1, 1.0), (.75, 1.02, 1.2), (1, 1.03, 1.3)))


def collar(st, g, net, T, X):
    """领子或帽子。都是一圈截面沿领口走一趟，门襟那头封口。"""
    n = 13
    Q, o, f, t = loop_frame(X, g, n)
    kind = st.collar
    table = HOOD if kind == "hood" else fold_collar(st.collar_h, st.fall, st.wing) if kind == "fold" else stand_collar(st.collar_h, 1.0 if kind == "rib" else 1.9)
    C = span(table, t, 15 if kind == "hood" else None)
    if kind == "hood":
        k = st.fall
        C = C * np.array([k, k, k])
    if kind == "hood" and T.g.cut.xn < 2:
        C[0, :, 2] *= .3
    P = Q[:, None] + o[:, None] * C[..., :1] + np.array([0, 0, 1.0]) * C[..., 1:2] + f[:, None] * C[..., 2:]

    def lift(ix, gap, stick):
        """离衣身至少 gap 厘米；stick 那几个站点再往回收，贴住衣身。"""
        S, N = T.cloth.nearest(P[:, ix])
        d = ((P[:, ix] - S) * N).sum(-1)
        want = np.maximum(d, gap)
        want = want * (1 - stick) + gap * stick
        P[:, ix] += N * (want - d)[..., None] * (np.linalg.norm(P[:, ix] - S, axis=-1) < 9)[..., None]
    if kind == "hood":
        rest = 1 - step(t, .45, .8)
        for i in range(1, 11):
            lift(i, .12 + .10 * i if i < 5 else .9, rest * (.8 if 2 <= i <= 4 else 0))
    elif kind == "fold":
        up = (1 - step(t, .3, .6)) * .5 if st.wing else 0 * t                # 领尖伸到肩头的褶子上，垫高一点才不会陷进去
        lift(4, .72, 0 * t), lift(5, .62 + up, 1 + 0 * t), lift(6, .44 + up, 1 + 0 * t)
        for top, low, d in ((6, 7, .26), (5, 8, .40), (4, 9, .40)):                     # 背面照着正面往里退，两层才不会咬在一起
            P[:, low] = P[:, top] - T.cloth.nearest(P[:, top])[1] * d - np.array([0, 0, .12]) * (low == 7)
    P[-1, :, 0] = 0
    P[:, :, 0] = np.maximum(P[:, :, 0], 0 if g.cut.xn > 2 else .03 * (t < .5)[:, None])
    if st.front == "pullover":                                             # 套头的帽子在喉咙底下左右连成一片
        P[0, :, 0] = 0
    a = arc(Q)
    b = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=-1).mean(0))])
    centre = P.mean(1)
    face = lambda V: V - np.repeat(centre, P.shape[1], 0)
    if kind == "hood":                                                     # 两头站点宽窄差得多，按每站自己的弧长摊
        own = np.concatenate([np.zeros((n, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=-1), 1)], 1)
        wide = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=-1).mean(1))])
        uv = np.stack([np.broadcast_to(wide[:, None], own.shape), np.broadcast_to(b, own.shape)], -1)
        a = wide
    else:
        uv = np.stack(np.broadcast_arrays(a[:, None], b), -1)
    ids = T.sheet(P, "collar", uv, face, 1)
    g.neck = dict(a=a, b=b, t=t, P=P)
    if st.snap and kind == "fold":                                         # 领尖上的按扣
        c = P[:2, 5:7].mean((0, 1))
        O = T.cloth.nearest(c[None])[1][0]
        A = unit(np.cross([0, 0, 1.0], O))
        T.disc(c + O * .06, np.cross(O, A), A, O, .42, .16, 8)
    if st.front == "pullover":
        return ids
    cap = T.add(P[0].copy(), np.broadcast_to(unit(f[0] + [0, 0, -.3]), P[0].shape))
    m = P.shape[1]
    out = f[0]
    ends = [[k, k + 1, m - 2 - k, m - 1 - k] for k in range(m // 2 - 1)] + ([[m // 2 - 1, m // 2, m // 2 + 1]] if m % 2 else [])
    if kind == "fold":                                                     # 正面和背面的点不是首尾对称的，逐格配
        ends = [[6, 7, 8, 5], [5, 8, 9, 4], [4, 9, 10, 3], [3, 10, 2], [2, 10, 1], [1, 10, 11, 0]]
    for q in ends:
        v = P[0][q]
        nn = np.cross(v[1] - v[0], v[2] - v[0])
        q = q if nn @ out > 0 else q[::-1]
        net.face(cap[q], "collar")
    net.lay("collar", cap, np.full(m, -.3), b)
    return ids


def placket(st, g, net, T, X, H):
    """门襟：拉链牙或扣子门襟，敞着的往里翻一条挂面。"""
    G = g.body
    ids = np.concatenate([H[::-1], G[:KN + 1, J]])
    P0 = np.concatenate(net.P)[ids]
    prev = np.concatenate([np.concatenate(net.P)[g.hem_ids[::-1, J - 1]], X[G[:KN + 1, J - 1]]])
    D = unit(np.gradient(P0, axis=0))
    A = unit(P0 - prev)
    A = unit(A - D * (A * D).sum(-1, keepdims=True))
    for _ in range(2):
        A[1:-1] = unit(A[:-2] + 2 * A[1:-1] + A[2:])
    A[:, 1] *= .6
    A = unit(A - D * (A * D).sum(-1, keepdims=True))
    N = unit(np.cross(A, D))
    N[N[:, 1] > 0] *= -1
    shut = 1 - step(P0[:, 0], .8, 2.0)                                     # 拉上的一段：两半在中线上碰头
    wide = st.placket if st.front == "button" else .55
    at = lambda c, h: P0 + A * np.asarray(c)[..., None] + N * np.asarray(h)[..., None]
    zero, one = np.zeros(len(P0)), np.ones(len(P0))
    rows = [(-.22 * one, .03), (-.14 * one, .20), (wide - .12 + zero, .20), (wide + zero, .02), ((wide - .1) + zero, -.42), (-2.6 * one, -.62)]
    if st.front == "button":
        rows[0] = (0 * one, .0)
        rows[1] = (.06 * one, .22)
    Q = []
    for c, h in rows:
        q = at(c, h * one)
        lim = np.where(shut > .5, .062, -9)
        q[:, 0] = np.maximum(q[:, 0], lim)
        if h < -.3:
            q[shut > .5, 0] = np.maximum(q[shut > .5, 0], .062 if h > -.5 else .07)
        if h < -.6:                                                        # 挂面贴着布的里面走，直着伸会从领口那段弯处顶出来
            S, n = T.cloth.nearest(q)
            low = np.arange(len(q)) < len(H)                               # 下摆那几行不在布的网上，直着往里伸
            q = np.where(low[:, None], q, S - n * (.20 + T.sink[T.near.query(q, 5)[1]].mean(1))[:, None])
            q[shut > .5, 0] = np.maximum(q[shut > .5, 0], .07)
        Q.append(q)
    ln = arc(P0)
    nn = [N * .6 - A, N, N, unit(N + A), unit(A - N), -N]
    L = [net.add(q, ids, unit(a)) for q, a in zip(Q, nn)]
    isl = "band" if st.front == "button" else "teeth"
    for k in range(3):
        if isl == "band":
            net.strip(L[k + 1], L[k], "band")
        else:                                                              # 牙是重复的：每一格都用同一小段贴图
            for i in range(len(ids) - 1):
                c = [L[k + 1][i], L[k][i], L[k][i + 1], L[k + 1][i + 1]]
                v = [np.concatenate(net.P)[j] for j in c]
                src = [ids[i], ids[i], ids[i + 1], ids[i + 1]]
                q = net.add(np.array(v), np.array(src), np.stack([nn[k + 1][i], nn[k][i], nn[k][i + 1], nn[k + 1][i + 1]]))
                net.face(q, "teeth")
                x = np.array([-.35, 0, 1, 1.25])
                net.lay("teeth", q, np.array([0, 0, 3, 3.]), x[[k + 1, k, k, k + 1]])
    if isl == "band":
        for q, b in zip(L[:4], (0, .12, wide - .1, wide + .12)):
            net.lay("band", q, ln, b)
    for k in (3, 4):
        net.strip(L[k + 1], L[k], "in")
    lining(net, "in", L[3], .0), lining(net, "in", L[4], .1), lining(net, "in", L[5], .35)
    g.front_line = dict(P=P0, A=A, N=N, T=D, ids=ids, ln=ln, wide=wide)


def on_piece(net, isl, X, N, uv):
    """纸样上的点落回外层曲面：(位置, 法线)。"""
    d = net.uv[isl]
    ids = np.array([i for i in d if i < len(X)])
    q = np.array([d[i] for i in ids])
    f = LinearNDInterpolator(q, np.concatenate([X[ids], N[ids]], 1))(uv)
    bad = ~np.isfinite(f).all(-1)
    if bad.any():
        f[bad] = np.concatenate([X[ids], N[ids]], 1)[cKDTree(q).query(np.asarray(uv)[bad])[1]]
    return f[..., :3], unit(f[..., 3:]), ids[cKDTree(q).query(uv)[1]]


def patch(T, X, N, isl, piece, u0, v0, w, h, lift, tip=0., nx=6, ny=6, base=0., cut=.7):
    """鼓起来的一块布：贴袋、袋盖、肩襻。tip 是底边中间往下尖多少，cut 是下面两个角切掉多少。"""
    e = .22
    U = np.concatenate([[0, e], np.linspace(e, w - e, nx - 2)[1:-1], [w - e, w]])
    V = np.concatenate([[0, e], np.linspace(e, h - e, ny - 2)[1:-1], [h - e, h]])
    U, V = np.meshgrid(U, V)
    a, b = U.copy(), V.copy()
    b -= tip * (1 - np.abs(2 * U / w - 1)) * (1 - V / h) ** 2
    k = np.clip(1 - np.minimum(U, w - U) / 1.6, 0, 1) * np.clip(1 - V / 1.6, 0, 1)           # 下面两个角
    a += np.where(U < w / 2, 1, -1) * k * cut * .5
    b += k * cut * .5
    edge = np.minimum(np.minimum(U, w - U), np.minimum(V, h - V))
    t = np.clip(edge / 2.0, 0, 1)
    d = base + np.where(edge < .01, -.12, lift * (.55 + .45 * t))
    P, n, src = on_piece(T.net, piece, X, N, np.stack([u0 + a, v0 + b], -1))
    P = P + n * d[..., None]
    m = np.arange(P.shape[0] * P.shape[1]).reshape(P.shape[:2])
    F = [[m[i, j], m[i, j + 1], m[i + 1, j + 1], m[i + 1, j]] for i in range(m.shape[0] - 1) for j in range(m.shape[1] - 1)]
    o = vnormals(P.reshape(-1, 3), F)
    if (o * n.reshape(-1, 3)).sum() < 0:
        F, o = [f[::-1] for f in F], -o
    ids = T.net.add(P, src, unit(o.reshape(P.shape) * .5 + n))
    for f in F:
        T.net.face(ids.ravel()[f], isl)
    T.net.lay(isl, ids, a, b)
    return P, n


POCKET = {"patch": .45, "flap": .75, "slim": .25}


def pockets(st, g, net, T, X, N, side):
    for i, (kind, u, v, w, h, who) in enumerate(st.pockets):
        if who and who != side:
            continue
        patch(T, X, N, f"pocket{i}", "front", u, v, w, h, POCKET[kind])
        if kind == "flap":
            fh = min(h * .36, 4.6)
            P, n = patch(T, X, N, f"flap{i}", "front", u - .35, v + h - fh + .5, w + .7, fh, .28, .9, 7, 4, POCKET[kind] + .12, 1.1)
            for x in ((.5,) if w > 9 or st.front == "button" else (.18, .82)):
                j = int(round(x * (P.shape[1] - 1)))
                O = n[1, j]
                A = unit(np.cross([0, 0, 1.0], O))
                T.disc(P[1, j] + O * .02 + np.array([0, 0, .7]), np.cross(O, A), A, O, .44 if st.snap else .62, .2, 8)
    if st.sleeve_pocket and side > 0:
        uv = g.sleeve_uv[np.argmin(np.abs(g.ring_t[:, SIDE + UP] - 8.5)), SIDE + UP]
        P, n = patch(T, X, N, "armpocket", "sleeve", uv[0] - 3.6, uv[1] - 10.5, 7.2, 10.5, .32, cut=.2)
        O = n[3, 3]
        A = unit(np.cross([0, 0, 1.0], O))
        T.box(P[3, 3] + O * .16, A, np.cross(O, A), O, (.5, 1.5, .25), 0)
    if st.tag and side > 0:
        x = 5.4 if g.cut.xe(110) < 2 else 2.2
        P, n, _ = on_piece(net, "front", X, N, np.array([[x + 2.7, st.tag]]))
        O = unit(n[0] + [0, -.6, 0])
        A = unit(np.cross([0, 0, 1.0], O))
        up = np.cross(O, A)
        c = P[0] + O * (.62 if any(k[0] == "slim" for k in st.pockets) else .40)
        T.box(c, A, up, O, (5.6, 3.7, .22), 4, .12, ("tag", 2.6, 1.7))
        T.box(c + up * 2.1 + O * .1, A, up, O, (.8, 1.3, .3), 0)
    if st.pen and side > 0:
        k = st.pockets[0]
        P, n, _ = on_piece(net, "front", X, N, np.array([[k[1] + k[3] * .30, k[2] + k[4] + .3]]))
        A = unit(np.cross([0, 0, 1.0], n[0]))
        T.box(P[0] + n[0] * 1.35 - np.array([0, 0, 1.1]), A, np.cross(n[0], A), n[0], (.42, 3.4, .42), 4, .12)


def hardware(st, g, net, T, X, side):
    """拉链头、扣子、肩襻。"""
    if st.front == "pullover":
        return
    L = g.front_line
    at = lambda z: [np.stack([np.interp(z, L["P"][:, 2], L[k][:, c]) for c in range(3)]) for k in ("P", "A", "N", "T")]
    if st.pull and side > 0:
        P, A, N, D = at(st.pull)
        shut = g.cut.xe(st.pull) < 1
        c = P + A * (.36 if shut else .22) + N * .34
        T.box(c, A, D, N, (.95, 1.5, .4), 0)
        T.box(c - D * 1.9 + N * .16 - np.array([0, 0, .2]), A, D, N, (.62, 2.5, .22), 1)
    if side < 0:
        for z in st.buttons:
            P, A, N, D = at(z)
            T.disc(P + A * L["wide"] * .5 + N * .2, D, A, N, *((.48, .18) if st.snap else (.78, .26)))
    if st.epaulet:
        s = along(X[g.body[TOP, NECK_N:JB + 1]], np.array([.40, .46, .72, .97, 1.0]))
        w = np.array([-1.7, -1.5, 0, 1.5, 1.7])
        P = s[:, None] + np.array([0, 1.0, 0]) * w[:, None] * np.array([.55, .9, 1, 1, 1])[:, None, None]
        S, N = T.cloth.nearest(P)
        d = np.array([[-.1, .1, .1, .1, -.1], [-.1, .45, .5, .45, -.1], [-.1, .45, .5, .45, -.1], [-.1, .45, .5, .45, -.1], [-.1, -.1, -.1, -.1, -.1]])
        P = S + N * d[..., None]
        T.sheet(P, "epaulet", np.stack(np.broadcast_arrays(np.array([0, .4, 3, 6, 6.4])[:, None], w + 1.7), -1), lambda V: V * 0 + [.3, 0, 1], 1)
        O = N[1, 2]
        A = unit(np.cross([0, 1.0, 0], O))
        T.disc((P[1, 2] + P[2, 2]) / 2 * .5 + P[1, 2] * .5 + O * .02, np.array([0, 1.0, 0]), A, O, .62, .2, 8)


# ---- 外壳 ----------------------------------------------------------------------------------------------
def shell(st, g, X, N, sink, cloth, side):
    G, R, cut = g.body, g.slv, g.cut
    Nx, cap = shading(g, g.X, X)
    X = apart(g, X)
    for i in range(4):                                                     # 下摆收口上下的法线别一会儿朝天一会儿朝地
        Nx[G[i], 2] = Nx[G[i], 2] * (i / 4) + .04 * (1 - i / 4)
    Nx = unit(Nx)
    net = Net(X, Nx)
    net.own = {("sleeve", int(i)): n for i, n in zip(R[0], cap)}
    for k, f in enumerate(g.F):
        net.face(f, "sleeve" if k >= g.nb else "back" if g.ij[k][1] < JS else "front")
    patterns(g, net)
    # 下摆：离缝 .35、一半、到底，再翻进里面
    cols, zs, rs = g.cols(0), cut.z0, .16 if st.hem_kind != "plain" else 0.
    drop, H, HP = (.35, st.hem * .5, st.hem - .3), [], []
    for dz in drop:
        P = along(cut.section(zs - dz), cols)
        t = np.gradient(P, axis=0)
        n = unit(np.stack([-t[:, 1], t[:, 0], 0 * t[:, 0]], -1))
        n[0] = 0, 1, 0
        P[:-1] += n[:-1] * rs
        if st.front == "pullover":
            P[-1, 0] = 0
        H.append(net.add(P, G[0], unit(n * np.stack([g.turn, 1 + 0 * g.turn, g.turn], -1) + [0, 0, .04]))), HP.append((P, n))
    for lo, hi in zip(H, [G[0]] + H):
        net.strip(lo, hi, "hem")
    ha = arc(HP[1][0])
    for q, b in zip([G[0]] + H, (0, *drop)):
        net.lay("hem", q, ha, -b)
    g.hem_ids = np.stack(H)
    P2, n2 = HP[-1]
    down = np.array([0, 0, -1.0])
    e1, e2 = P2 + down * .3 - n2 * .22, P2 + down * .05 - n2 * .5
    sec = along(cut.section(zs + 1.4), cols) - n2 * .90
    for q in (e1, e2, sec):
        q[0, 0] = 0
        q[-1, 0] = 0 if st.front == "pullover" else max(q[-1, 0], .07)
    L1 = net.add(e1, G[0], unit(n2 * .5 + down))
    L2, L3 = net.add(e2, G[0], -n2), net.add(sec, G[0], -n2)
    net.strip(L1, H[-1], "hem"), net.strip(L2, L1, "in"), net.strip(L3, L2, "in")
    net.lay("hem", L1, ha, -drop[2] - .42), lining(net, "in", L1, 0), lining(net, "in", L2, .05), lining(net, "in", L3, .3)
    g.ha = ha
    # 里层：疏一半的网，躲开折痕最深的地方
    I, hide = -np.ones((len(IN_ROW), len(IN_COL)), int), np.zeros((len(IN_ROW), len(IN_COL)))
    for a, i in enumerate(IN_ROW):
        for b, j in enumerate(IN_COL):
            if i > LOW and JB < j < JF:
                continue
            if i == TOP and j >= JF:
                c = IN_COL.index(JB - (j - JF))
                I[a, b], hide[a, b] = I[a, c], hide[a, c]
                continue
            nb = G[max(i - 2, 0):i + 3, max(j - 1, 0):j + 2]
            p, n = g.X[G[i, j]], N[G[i, j]]
            hide[a, b] = step(p[0], 8, 11.5) * step(p[2], 109, 117)
            d = .5 * (1 - .6 * hide[a, b]) + max(0, sink[nb[nb >= 0]].max())
            q = p - n * d
            if j == 0 or (j == J and st.front == "pullover"):
                q[0] = 0
            if j == J and st.front != "pullover":
                q[0] = max(q[0], .07)
            I[a, b] = net.add(q[None], G[i, j], -n)[0]
            lining(net, "in", I[a, b:b + 1], np.clip(.35 + (i / TOP - .5) ** 2 * -1.2 + .5 * (1 - abs(i / TOP * 2 - 1)), .1, 1))
    for a in range(len(IN_ROW) - 1):
        for b in range(len(IN_COL) - 1):
            q = [I[a, b], I[a, b + 1], I[a + 1, b + 1], I[a + 1, b]]
            if min(q) < 0 or hide[a:a + 2, b:b + 2].mean() > .5 or len(set(q)) < 4:
                continue
            net.face(q, "in")
    # 袖口
    cr, kind = cut.cuff_r(), st.cuff_kind
    rad = unit(ring(g.phi, np.full(M, st.end - 2.), [r * 1.1 for r in cr]) - ring(g.phi, np.full(M, st.end - 2.), cr))
    down_arm = np.array([np.cos(A1), 0, -np.sin(A1)])
    up = lambda s, dr, ph=g.phi: ring(ph, np.full(len(ph), s), [r + dr for r in cr])
    hi = {"rib": .18, "elastic": .14, "band": .16, "roll": .45}[kind]
    C = [R[RINGS]]
    for s, dr, n in ((.3 if kind != "roll" else -.35, hi, rad * .7 - down_arm * (.7 if kind == "roll" else 0)), (st.cuff * .5, hi + (.12 if kind == "roll" else -.06), rad), (st.cuff - .3, hi, rad),
                     (st.cuff, -.02, unit(rad * .5 + down_arm)), (st.cuff - .3, -.32, -rad)):
        C.append(net.add(up(cut.seam_s + s, dr), R[RINGS], unit(n)))
    ct = (np.arange(M) - SEW) % M
    P = up(st.end - 2, hi)[np.r_[SEW:M, 0:SEW + 1]]
    ca = arc(P)
    cb = [.35, 0, -st.cuff * .5, -st.cuff + .3, -st.cuff - .1]
    for k in range(4):
        net.strip(C[k], C[k + 1], "cuff", True)
    for k in range(5):
        net.lay("cuff", C[k], ca[ct], cb[k], ca[-1])
    net.strip(C[4], C[5], "in", True)
    lining(net, "in", C[4], .1), lining(net, "in", C[5], .3)
    half, prev = np.arange(0, M, 2), C[5]
    for s, dr, dp in ((st.cuff - 3.2, -.42, .8), (st.cuff - 7.0, -.6, 1.0)):
        r = net.add(up(cut.seam_s + s, dr, g.phi[half]), R[RINGS, half], -rad[half])
        if len(prev) == M:
            net.zip(np.append(prev, prev[0]), np.append(r, r[0]), np.arange(M + 1), np.append(half, M), "in")
        else:
            net.strip(prev, r, "in", True)
        lining(net, "in", r, dp)
        prev = r
    T = Tailor(st, g, net, cloth, X)
    T.sink = sink[T.ids]
    if st.front != "pullover":
        placket(st, g, net, T, X, g.hem_ids[:, J])
    collar(st, g, net, T, X)
    pockets(st, g, net, T, X, Nx, side)
    hardware(st, g, net, T, X, side)
    g.out = X
    net.tailor = T
    return net


# ---- 权重和反推 T 姿 --------------------------------------------------------------------------------------
def weights(g, P, a, s):
    """(点数, 骨数)。P 是站姿位置，a 是跟着手臂几成，s 是在手臂的哪儿。"""
    x, z, J3 = P[:, 0], P[:, 2], REF.joints
    W = np.zeros((len(P), len(K.BONES)))
    up = np.stack([step(z, J3[k][2] * 100 - r, J3[k][2] * 100 + r) for k, r in (("Spine", 6), ("Spine1", 5), ("Spine2", 5))], -1)
    sh = up[:, 2] * step(x, 3.5, 11.0) * step(z, 117, 128)
    leg = .45 * step(z, 92, 76) * step(x, 1.0, 7.0)
    W[:, 0], W[:, 8] = (1 - up[:, 0]) * (1 - leg), (1 - up[:, 0]) * leg
    W[:, 1], W[:, 2], W[:, 3], W[:, 4] = up[:, 0] - up[:, 1], up[:, 1] - up[:, 2], up[:, 2] - sh, sh
    W *= 1 - a[:, None]
    fo, ha = step(s, ELBOW - 5, ELBOW + 5), .4 * step(s, WRIST - 2, WRIST + 5)
    W[:, 5], W[:, 6], W[:, 7] = a * (1 - fo), a * (fo - ha), a * ha
    np.put_along_axis(W, np.argsort(-W, axis=1)[:, 4:], 0, axis=1)
    W[W < .01] = 0
    return W / W.sum(1, keepdims=True)


def follow(g, X, fade=(7, 10, 8, 8, 3.5, 3), q=1.3):
    """布跟着上臂走几成，算法和开衫一样。"""
    G, R = g.body, g.slv
    ids = np.unique(G[G >= 0])
    front = np.zeros(g.n, bool)
    front[G[:, JF:][G[:, JF:] >= 0]] = True
    edge = X[R[0]]
    e = np.where(np.sin(np.radians(g.phi)) > 0, *[np.interp(edge[:, 2], K.HOLD[:, 0], K.HOLD[:, k]) for k in (1, 2)])
    for _ in range(2):
        e = (np.roll(e, 1) + 2 * e + np.roll(e, -1)) / 4
    d, i = cKDTree(edge).query(X)
    low, top = np.clip((g.cut.crotch[2] - X[:, 2]) / 6, 0, 1), step(edge[:, 2], 120, 126.5)
    far = np.where(front, *fade[:2]) * (1 - low) + fade[2] * low
    far = far * (1 - top[i]) + fade[3] * top[i]
    a = np.ones(g.n)
    a[ids] = (e[i] * np.clip(1 - d / far, 0, 1) ** q * step(X[:, 0], 0, 6))[ids]
    for m in range(M):
        L = arc(X[R[:, m]])
        a[R[:, m]] = 1 - (1 - e[m]) * np.exp(-L / (fade[4] * (1 - top[m]) + fade[5] * top[m])) * (1 - step(L, 10, 24))
    A = links(g.F, g.n)
    for _ in range(3):
        a = (a + A @ a) / 2
        a[G[:, 0]], a[R[RINGS - STACK:]] = 0, 1
    return a


CORD = (128.6, 113.5)                                                      # 抽绳从哪儿垂到哪儿


def cord(st, g, cloth, X):
    """一根抽绳（左半边），站姿：(位置 (圈, 5, 3), 中线)。圈 5 是金属头。"""
    x = g.cut.xe(126) + 2.4
    z = np.array([CORD[0] + .8, CORD[0], 125, 121, 117, CORD[1] + 1.2, CORD[1] + 1.0, CORD[1] - .9, CORD[1] - 1.0])
    p = np.stack([np.linspace(x, x + .5, len(z)), 0 * z, z], -1)
    p[:, 1] = g.cut.front_y(p[:, 0], z)
    S, N = cloth.nearest(p)
    p = S + N * np.array([-.1, .5, .62, .72, .8, .85, .85, .85, .85])[:, None]
    p[:, 2] = z
    for k in range(2, len(p)):                                             # 布往里收的地方绳子直着垂
        p[k, 1] = min(p[k, 1], p[k - 1, 1] + .02)
    r = np.array([.24, .24, .24, .24, .24, .24, .34, .34, .12])
    th = np.arange(5) * 2 * np.pi / 5
    c = np.stack([np.cos(th), np.sin(th), 0 * th], -1)
    return p[:, None] + c[None] * r[:, None, None], p


@lru_cache(4)
def design(st, side=1):
    """半件衣服，都按左半边的坐标来；side = -1 时后背的折痕取镜像，左右就能不一样。"""
    g, X = base(st)
    mid = g.body[:, 0]
    N = vnormals(X, g.F)
    N[mid, 0] = 0
    N = unit(N)
    cloth = Cloth(g, X, N)
    both = [folds(st, side), folds(st, -side)]
    lines = [[cloth.lift(f) for f in q] for q in both]
    h, h2 = [press(g, X, N, a, b) for a, b in zip(lines, both)]
    h[mid] = (h[mid] + h2[mid]) / 2
    sink = h.copy()
    near = g.body[:, :3]
    sink[near] = np.maximum(h, h2)[near]
    g.lines, g.folds, g.X, g.N, g.cloth = lines[0], both[0], X, N, cloth
    Y = X - N * h[:, None]
    Y[mid, 0] = 0
    net = shell(st, g, Y, N, np.maximum(sink, 0), cloth, side)
    P, src, _ = net.done()
    a0, s0 = follow(g, X), np.zeros(g.n)
    s0[g.slv] = g.ring_s
    a, s = a0[src], s0[src]
    cuff = src >= g.slv[RINGS].min()
    s[cuff] = ((P[cuff] - ARM0) * np.array([np.cos(A1), 0, -np.sin(A1)])).sum(-1) + ELBOW * (1 - np.cos(A1 - A0))
    T = net.tailor
    if T.soft:
        ids = np.concatenate(T.soft)
        d, i = T.near.query(P[ids], 8)
        w = 1 / (d + 1.0) ** 2
        a[ids] = (a0[T.ids[i]] * w).sum(1) / w.sum(1) * step(P[ids, 0], 0, 5)
    W = weights(g, P, a, s)
    for q in T.firm:                                                       # 硬物整块走
        W[q] = W[q].mean(0)
    return g, net, P, K.unpose(P, W), W


# ---- 图集 ----------------------------------------------------------------------------------------------
TEX, DRAW = 1024, 2048                                                     # 画的时候大一倍，再缩下来
FINE = {"teeth": 2.2, "bits": .8, "button": 1.8, "in": .5, "tag": 1.5}


@dataclass
class Cell:
    lo: np.ndarray
    size: tuple
    k: float
    x: int = 0
    y: int = 0
    turn: bool = False

    def px(self, q):
        p = (q - self.lo) * self.k + 5
        u, v = p[:, 0], self.size[1] - p[:, 1]
        if self.turn:
            u, v = self.size[1] - v, u
        return np.stack([u + self.x, v + self.y], -1)


@lru_cache(4)
def cells_of(st):
    """左右两半用到的片合在一起排版：从高到矮贴着天际线放，放不下就整体缩一点。"""
    box = {}
    for side in (1, -1):
        _, isl, uv, _ = K.split(design(st, side)[1])
        for k in dict.fromkeys(isl):
            q = uv[isl == k]
            lo, hi = q.min(0), q.max(0)
            if k == "back":
                hi = np.array([-lo[0], hi[1]])
            if k == "bits":
                lo, hi = np.zeros(2), np.array([SW, 1.0])
            if k in box:
                lo, hi = np.minimum(lo, box[k][0]), np.maximum(hi, box[k][1])
            box[k] = lo, hi
    box.setdefault("bits", (np.zeros(2), np.array([SW, 1.0])))
    want = sorted(box, key=lambda k: -max(box[k][1] - box[k][0]))
    for dens in np.arange(30, 6, -.25):
        sky, cells = np.zeros(DRAW, int), {}
        for k in want:
            f = dens * FINE.get(k, 1)
            w, h = [int(np.ceil(v * f)) + 10 for v in box[k][1] - box[k][0]]
            best = None
            for turn in ((0, 1) if k != "back" else (0,)):
                a, b = (h, w) if turn else (w, h)
                if a > DRAW or b > DRAW:
                    continue
                top = np.array([sky[i:i + a].max() for i in range(0, DRAW - a + 1, 8)])
                i = int(np.argmin(top + np.arange(len(top)) * 1e-4))
                if top[i] + b <= DRAW and (best is None or top[i] + b < best[0]):
                    best = top[i] + b, i * 8, int(top[i]), bool(turn), a, b
            if best is None:
                break
            _, x, y, turn, a, b = best
            sky[x:x + a] = y + b
            cells[k] = Cell(box[k][0], (w, h), f, x, y, turn)
        else:
            return cells
    raise ValueError("夹克的片塞不进一张图")


# ---- 对外 ----------------------------------------------------------------------------------------------
def build(b=None, st=None):
    st = st or Style()
    V, N, U, F, Th, W, n0 = [], [], [], [], [], {}, 0
    cells = cells_of(st)
    for side in (1, -1):
        g, net, P, T, w = design(st, side)
        src, isl, uv, f = K.split(net)
        q = np.empty((len(src), 2))
        for k in dict.fromkeys(isl):
            i = isl == k
            q[i] = cells[k].px(uv[i] * ([-1, 1] if k == "back" and side < 0 else [1, 1]))
        n = net.done()[2][src]
        for i, (k, a) in enumerate(zip(isl, src)):
            n[i] = net.own.get((k, int(a)), n[i])
        n = K.rest_normals(unit(n), w[src])
        V.append(T[src] * [side, 1, 1]), N.append(n * [side, 1, 1]), U.append(q)
        Th.append(np.where(isl == "in", 0., np.where(np.isin(isl, ("teeth", "bits", "button", "tag")), .6, 1.)))
        F += [[int(i) + n0 for i in (c if side > 0 else c[::-1])] for c in f]
        for i, bone in enumerate(K.BONES):
            W.setdefault(bone if side > 0 else K.other(bone), []).append((n0, w[src, i]))
        n0 += len(src)
    V, N, U, Th = [np.concatenate(v) for v in (V, N, U, Th)]
    U = np.stack([U[:, 0] / DRAW, 1 - U[:, 1] / DRAW], -1)
    bones = {}
    for bone, q in W.items():
        w = np.zeros(n0)
        for o, x in q:
            w[o:o + len(x)] = x
        if w.max() > 0:
            bones[bone] = w
    out = [Part("jacket", V * .01, F, "jacket", U, .0011, st.ink, bones=bones, normals=K.even_armhole(V, N, bones), thin=Th)]
    if st.cord and st.collar == "hood":
        out.append(cords(st, cells))
    return out


def cords(st, cells):
    g, _, _, _, _ = design(st, 1)
    P, line = cord(st, g, g.cloth, g.out)
    m, n, _ = P.shape
    F = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(m - 1) for j in range(n)]
    F = [f[::-1] for f in F] + [[(m - 1) * n + j for j in range(n)][::-1]]
    v = P.reshape(-1, 3)
    if ((vnormals(v, F[:-1]) * (v - np.repeat(line, n, 0))).sum()) < 0:
        F = [f[::-1] for f in F]
    a = np.zeros(len(v))
    W = weights(g, v, a, a)
    wl = weights(g, line, np.zeros(m), np.zeros(m))
    T, L = K.unpose(v, W), K.unpose(line, wl)
    sw = np.where(np.repeat(np.arange(m), n) >= 6, 0, 3)
    uv = cells["bits"].px(np.stack([sw + .35 + .3 * (np.arange(len(v)) % 2), np.full(len(v), .5)], -1))
    uv = np.stack([uv[:, 0] / DRAW, 1 - uv[:, 1] / DRAW], -1)
    knots = L[[1, 4, 8]]
    t = np.interp(-v[:, 2], -line[[1, 4, 8], 2], [0, 1, 2])
    w0 = np.clip(t * 1.2, 0, 1) * np.clip(1.5 - t, 0, 1)
    w1 = np.clip(t - .5, 0, 1)
    V, FF, UV, bones, springs = [], [], [], {}, []
    for side, o in ((1, 0), (-1, len(v))):
        V.append(T * [side, 1, 1]), UV.append(uv)
        FF += [[i + o for i in (f if side > 0 else f[::-1])] for f in F]
        for i, bone in enumerate(K.BONES):
            if W[:, i].max() > 0:
                b = bones.setdefault(bone if side > 0 else K.other(bone), np.zeros(len(v) * 2))
                b[o:o + len(v)] += W[:, i]
        pad = lambda x: np.concatenate([x if side > 0 else 0 * x, x if side < 0 else 0 * x])
        springs.append(dict(name="cord_" + ("l" if side > 0 else "r"), parent="Spine2", points=[tuple(p * np.array([side, 1, 1]) * .01) for p in knots],
                            w={0: pad(w0), 1: pad(w1)}, feel=dict(kind="ribbon", stiff=.45, drag=.40, gravity=.45, radius=.006, limit=28)))
    return Part("jacket_cord", np.concatenate(V) * .01, FF, "jacket", np.concatenate(UV), .0008, st.ink, bones=bones, springs=springs)


# ---- 贴图 ----------------------------------------------------------------------------------------------
HEART = ("...XXX...XXX...", "..XooXX.XXoXX..", ".XooooXXXooooX.", "XoWWooooooooooX", "XoWWooooooooooX", "XoWoooooooooooX", "XoooooooooooooX", ".XoooooooooooX.", "..XoooooooooX..", "...XoooooooX...", "....XoooooX....", ".....XoooX.....", "......XoX......", ".......X.......")


class Brush(K.Ink):
    """一片布的画布，每个像素可以有自己的布色。"""

    def __init__(self, a, b, k, tone, thread=""):
        super().__init__(a, b, k)
        self.thread = rgb(thread) if thread else None
        self.tone = np.broadcast_to(tone[:, None, None], (4, *a.shape, 3)).copy()
        self.top = []

    def dye(self, m, tone):
        """换一块布的颜色。"""
        m = np.asarray(m, np.float32)[None, ..., None]
        self.tone = self.tone * (1 - m) + tone[:, None, None] * m

    def flat(self, m, c):
        """盖在最上面、只跟着折痕暗一点的平色：反光条、图案。"""
        self.top.append((np.asarray(m, np.float32)[..., None], np.asarray(c, np.float32)))

    def topstitch(self, d, k=.55, gap=.62, u=None, where=1.):
        """一道明线：细沟加一段段针脚。u 是沿线的长度。"""
        dash = 1. if u is None else step(np.abs((u / gap) % 1 - .5), .46, .34)
        if self.thread is not None:                                        # 深色布上的浅色明线
            self.flat(min(k * 1.5, 1) * bump(d, .045, self.aa) * dash * where, self.thread)
            return
        self.ink = np.maximum(self.ink, k * bump(d, .035, self.aa * .8) * dash * where)
        self.add(.22, bump(d - .10, .05, .05) * where)

    def done(self):
        main, deep, light, line = self.tone
        v = np.clip(self.v * (1 - .45 * self.dark) - self.dark, -1.1, 1.)[..., None]
        col = main + (light - main) * np.clip(v, 0, None) + (deep - main) * np.clip(-v, 0, 1)
        for m, c in self.top:
            col = col + (c * (1 - .42 * np.clip(-v, 0, 1) * np.array([1, 1.02, .85])) - col) * m
        return col + (line - col) * np.clip(self.ink, 0, 1)[..., None]


def polyline(a, b, pts):
    """到折线的距离，和沿线的长度。"""
    p = np.array(pts, float)
    d, u, L = np.full(a.shape, 99.), np.zeros(a.shape), arc(p)
    for i in range(len(p) - 1):
        e = p[i + 1] - p[i]
        t = np.clip(((a - p[i, 0]) * e[0] + (b - p[i, 1]) * e[1]) / (e @ e), 0, 1)
        r = np.hypot(a - p[i, 0] - t * e[0], b - p[i, 1] - t * e[1])
        u, d = np.where(r < d, L[i] + t * (L[i + 1] - L[i]), u), np.minimum(d, r)
    return d, u


def welt(I, st, kind, lo, hi):
    """斜插袋：一条窄袋唇，或一道拉链。"""
    a, b = I.a, I.b
    lo, hi = np.array(lo, float), np.array(hi, float)
    T = unit(hi - lo)
    c, L = (lo + hi) / 2, np.linalg.norm(hi - lo) / 2
    u, v = (a - c[0]) * T[0] + (b - c[1]) * T[1], (a - c[0]) * T[1] - (b - c[1]) * T[0]
    w = {"cut": .75, "zip": .55, "flap": 1.5}[kind]
    d = np.maximum(np.abs(u) - L, np.abs(v) - w)
    I.cover(.40 * step(d, .9, 0) * (d > 0) * (v > -w))
    if kind == "zip":
        teeth = step(np.abs((u / .42) % 1 - .5), .30, .20) * step(np.abs(v), .30, .24)
        I.flat(d < 0, rgb("#2B2A31"))
        I.flat((d < -.05) * teeth, rgb(st.metal))
        I.flat((np.abs(u - L + 1.1) < .75) * (np.abs(v) < .36), rgb(st.metal) * .92)
        I.topstitch(d - .45, .5, u=u)
    else:
        I.add(.25, (d < 0) * 1.), I.draw(d, .055, .9), I.topstitch(d + .22, .45, u=u)
        if kind == "flap":
            r = np.hypot(u + L * .0, v)
            I.flat(step(r, .62, .54), rgb(st.metal)), I.flat(step(r, .34, .26), rgb(st.metal) * .62)
        else:
            I.draw(np.where(np.abs(u) < L, v - w + .05, 9), .10, .95)


def seam_x(z, back):
    """插肩缝在高度 z 处离中线多远。"""
    return np.interp(z, [112, 117, 122, 127, 131, 134, 136.5], [13.3, 12.7, 11.9, 10.7, 9.4, 8.1, 6.4] if back else [13.3, 12.6, 11.7, 10.4, 9.1, 8.2, 7.2])


def cloth_piece(I, st, g, k, P, Nn, phi, s, hit, tc):
    """衣身、袖子：色块、折痕、缝线。"""
    a, b, X, G = I.a, I.b, g.X, g.body
    z, x = P[..., 2], np.abs(P[..., 0])
    slv = k == "sleeve"
    ang = np.degrees(phi)
    second = tones(st.second, st.second_deep)
    rag = np.full(a.shape, 9.) if slv or not st.raglan else (x - seam_x(z, k == "back")) * .85
    if st.pattern == "raglan_sleeve":
        I.dye(hit if slv else step(rag, -I.aa, I.aa) * hit, second)
    if st.pattern == "rider":                                              # 上半截亮色，胸口一圈反光条，下半截黑；袖子外侧亮色、里侧黑，上臂一圈反光条
        silver = tones("#C4C8D2", "#8D8FA6")
        if slv:
            side = np.interp(s, [0, 12, 20, 36], [118, 104, 92, 86])
            I.dye(step(np.abs(ang + 8) - side, -1.2, 1.2), second)
            m = bump(s - 13.4, 1.55, I.aa)
        else:
            I.dye(step(z, 121.4 + I.aa, 121.4 - I.aa), second)
            m = bump(z - 121.4, 1.75, I.aa)
        I.dye(m, silver)
        d = (s - 13.4) if slv else (z - 121.4)
        e = 1.55 if slv else 1.75
        I.draw(np.abs(d) - e, .045, .75), I.add(.5, bump(d - .5, .22, .1) * m)
    if st.stripe:
        q = np.abs(((a if k == "back" else a - 1.2 if k == "front" else a - g.sleeve_uv[14, SIDE + UP, 0]) / 2.55 + (.5 if k == "back" else 0)) % 1 - .5) * 2.55
        I.flat(step(q, .10 + I.aa * .5, .10 - I.aa * .5) * hit, rgb(st.stripe))
    I.add(.07, step(z, 84, 128) * 2 - 1)
    K.crease(I, slv, P, Nn, hit, g)
    C, nook = rim(g, X)
    Pl = np.where(hit[..., None], np.stack([x, P[..., 1], z], -1), 0).reshape(-1, 3)
    hole, i = cKDTree(C).query(Pl, distance_upper_bound=9)
    hole, tuck = np.minimum(hole, 9).reshape(a.shape), np.append(nook, 0)[i].reshape(a.shape)
    if st.raglan:                                                          # 插肩：袖窿那圈只留腋下的影子，缝画在胸前斜着的那条上
        if not slv:
            I.sew(rag, .85), I.topstitch(rag + .5, .4)
        I.draw(np.where(z < 114, hole, 9), .045, .7)
    else:
        I.sew(hole, .85)
        if not slv:
            I.topstitch(hole - .7, .5, u=z)
    I.cover((.55 if slv else .42) * tuck * (1 - step(hole, .2, 4.0)) ** 1.6)
    if slv:
        I.cover(.28 * step(np.abs(ang), 108, 160) * (1 - step(s, 12, 30)))
        if st.elbow:
            d0 = np.hypot(((ang + 52 + 180) % 360 - 180) * .105 / 4.1, (s - 20.5) / 5.8)
            d = (d0 - 1) * 3.9
            I.dye(step(d, I.aa, -I.aa), tones(st.elbow)), I.draw(d, .06, .95), I.topstitch(d + .45, .7, .9, np.arctan2(s - 20.5, ang + 52) * 5), I.cover(.3 * step(d, .6, 0) * (d > 0))
        if st.worn:
            scuffs(I, 5)
        return
    tree = lambda q: cKDTree(along(q, np.linspace(0, 1, 700)))
    far = lambda q: np.minimum(tree(q).query(Pl, distance_upper_bound=3)[0], 9).reshape(a.shape)
    side = step(x, 10.5, 12.5) * step(z, 86, 95) * step(z, 122, 110) * step(np.abs(P[..., 1] - 2.3), 8, 3.5)
    I.cover(.26 * side)
    if not st.raglan:
        I.sew(far(X[G[TOP, NECK_N:JB + 1]]), .7)
    I.draw(b if k == "front" else 9 + 0 * b, .001, 0)
    d = far(X[G[0]])
    if st.hem_kind != "plain":
        I.draw(d, .05, .8), I.cover(.40 * step(d, .8, .04))
    d = far(X[np.concatenate([G[KN:, J], G[TOP, NECK_N - 1::-1]])])
    I.draw(d, .05, .8), I.cover(.55 * step(d, 2.2, .04))
    yoke = st.yoke if k == "back" else st.front_yoke
    if yoke:
        d = z - yoke - (.25 * (x / 6) ** 2 if k == "back" else -.02 * x)
        I.sew(-d, .8), I.topstitch(d - .45, .6, u=a)
    if k == "back":
        if st.princess:
            d = x - st.princess - .06 * (z - 100)
            d = np.where(z < (st.yoke or 134) - .05, d, 9)
            I.sew(d, .7), I.topstitch(d - .45, .5, u=b)
        if st.center:
            d = np.where(z < (st.yoke or 134) - .05, x, 9)
            I.draw(d, .05, .75), I.topstitch(d - .45, .45, u=b)
        if st.heart:
            n, m, sz = len(HEART[0]), len(HEART), 1.13
            i, j = np.floor((x * np.sign(P[..., 0]) * -1) / sz + n / 2).astype(int), np.floor((120.6 + m * sz / 2 - z) / sz).astype(int)
            ok = (i >= 0) & (i < n) & (j >= 0) & (j < m) & hit
            grid = np.array([[".XoW".index(c) for c in r] for r in HEART])
            v = np.where(ok, grid[j.clip(0, m - 1), i.clip(0, n - 1)], 0)
            for q, c in ((1, "#BC2C68"), (2, "#BC2C68"), (3, "#F6D3DF")):
                I.flat(v == q, rgb(c))
            d = distance_transform_edt(v > 0) * I.aa / .7
            I.flat((v > 0) * step(d, .42, .32), rgb("#EFB4C8"))
    else:
        if st.front == "zip":
            tape = st.pattern == "rider"
            if tape:
                I.flat(step(a, .75 + I.aa, .75 - I.aa) * hit, rgb("#25242B"))
            I.topstitch(a - (1.25 if tape else .85), .6, u=b)
            I.cover(.35 * step(a, .5, 0))
        elif st.front == "button":
            I.draw(a, .05, .8), I.cover(.35 * step(a, .5, 0))
        if st.kangaroo:
            w, h = 11.4, 14.8
            p = [(.9, h), (5.8, h), (w, h * .33), (w, 0)]
            d, u = polyline(a, b, p)
            inn = (b < h) & (a < w) & ((a - 5.8) * (h * .33 - h) - (b - h) * (w - 5.8) > 0)
            slit = (u > 4.9) & (u < 4.9 + np.hypot(w - 5.8, h * .67))
            I.add(.16, inn * 1.)
            I.cover(.62 * step(d, 1.0, 0) * ~inn * slit), I.cover(.30 * step(d, .6, 0) * ~inn * ~slit)
            I.draw(d, np.where(slit, .075, .045), .95), I.topstitch(np.where(inn, d - .55, 9), .55, u=u), I.add(.3, bump(np.where(inn, d - .15, 9), .07, .05) * slit)
        for w in st.welts:
            welt(I, st, *w)
        for i, (kind, u, v, w, h, who) in enumerate(st.pockets):           # 贴袋底下的影子
            if who == 0:
                d = np.maximum(np.maximum(u - a, a - u - w), np.maximum(v - b, b - v - h))
                I.cover(np.where(d < 0, .5, .42 * step(d, .8, 0) * (b < v + h)))
    if st.worn:
        scuffs(I, 3)


def scuffs(I, seed):
    """旧衣服上磨白的几道短线。"""
    r = np.random.default_rng(seed)
    lo, hi = [I.a.min(), I.b.min()], [I.a.max(), I.b.max()]
    for _ in range(16):
        c, t, n = r.uniform(lo, hi), r.uniform(.5, 1.1), r.uniform(.5, 1.7)
        d, _ = polyline(I.a, I.b, [c, c + n * np.array([np.cos(t), np.sin(t)])])
        I.add(.9, bump(d, .05, .04))


def paint(st, path):
    g, net, _, _, _ = design(st, 1)
    cells = cells_of(st)
    src, isl, uv, F = K.split(net)
    main = tones(st.main, st.deep)
    trim = tones(st.trim) if st.trim else main
    inside = tones(st.inside) if st.inside else np.stack([main[0] * .74 + main[1] * .26, main[1] * .8, main[0], main[3]])
    X, R = g.X, g.slv
    pad = np.full((net.n - len(X), 3), np.nan)
    pos, nor = np.concatenate([X, pad]), np.concatenate([g.N, pad])
    phi, s_ = np.zeros(net.n), np.zeros(net.n)
    phi[R], s_[R] = np.radians(g.phi), g.ring_t
    atlas = np.empty((DRAW, DRAW, 3), np.float32)
    atlas[:] = main[0]
    for k, cell in cells.items():
        w, h = cell.size
        x, y = np.meshgrid(np.arange(w) + .5, np.arange(h) + .5)
        a, b = cell.lo[0] + (x - 5) / cell.k, cell.lo[1] + (h - y - 5) / cell.k
        I, hit = Brush(a, b, cell.k, main, st.stitch), None
        if k in ("back", "front", "sleeve"):
            ids = np.nonzero(isl == k)[0]
            at = -np.ones(len(src), int)
            at[ids] = np.arange(len(ids))
            tri = [t for f in F if isl[f[0]] == k for t in ([at[f[0]], at[f[1]], at[f[2]]], [at[f[0]], at[f[2]], at[f[3]]])]
            A = np.concatenate([pos[src[ids]], nor[src[ids]], np.stack([np.cos(phi), np.sin(phi), s_], 1)[src[ids]]], 1)
            q = np.stack([(uv[ids, 0] - cell.lo[0]) * cell.k + 5, h - (uv[ids, 1] - cell.lo[1]) * cell.k - 5], -1)
            if k == "back":
                m = np.stack([(-uv[ids, 0] - cell.lo[0]) * cell.k + 5, q[:, 1]], -1)
                tri = tri + [[i + len(ids) for i in t] for t in tri]
                q, A = np.concatenate([q, m]), np.concatenate([A, A * [-1, 1, 1, -1, 1, 1, 1, 1, 1]])
            A, hit = raster(q, np.array(tri), A, w, h)
            cloth_piece(I, st, g, k, A[..., :3].astype(float), A[..., 3:6].astype(float), np.arctan2(A[..., 7], A[..., 6]), A[..., 8], hit, main)
        elif k in ("hem", "cuff"):
            kind = st.hem_kind if k == "hem" else st.cuff_kind
            size = st.hem if k == "hem" else st.cuff
            lo, hi = uv[isl == k, 0].min(), uv[isl == k, 0].max()
            if kind != "plain":
                I.dye(1 + 0 * a, inside if kind == "roll" else trim)
            if kind in ("rib", "elastic"):
                p = (hi - lo) / np.round((hi - lo) / (.72 if kind == "rib" else 1.15))
                v, gap = K.rib(a - lo, b, p)
                I.add(.22, v - .35), I.cover((.55 if kind == "rib" else .38) * gap)
                I.cover(.45 * step(b, -.7, -.02))
            elif kind == "plain":
                if st.stripe and k == "hem":
                    q = np.abs(((a - hi if False else hi - a - 1.2) / 2.55) % 1 - .5) * 2.55
                    I.flat(step(q, .16, .10), rgb(st.stripe))
                I.topstitch(b + .15, .6, u=a), I.topstitch(b + size - .45, .45, u=a)
            else:
                I.topstitch(b + .45, .6, u=a), I.topstitch(b + size - .5, .6, u=a)
                if kind == "roll":
                    I.cover(.45 * bump(b + size * .55 + .25 * np.sin(a * .7), .10, .35)), I.cover(.3 * step(b, -.8, 0))
                if kind == "band" and k == "hem":                          # 布腰头：侧后方一段松紧，前后各一颗按扣
                    q = (hi - a) / (hi - lo)
                    v, gap = K.rib(a, b, .9)
                    e = step(np.abs(q - .62), .20, .18)
                    I.cover(.5 * gap * e)
                    for c in (.045, .36):
                        r = np.hypot(a - (hi - c * (hi - lo)), b + size / 2)
                        I.flat(step(r, .62, .54), rgb(st.metal)), I.flat(step(r, .32, .26), rgb(st.metal) * .6)
                if kind == "band" and k == "cuff":                         # 袖襻
                    c = lo + (hi - lo) * .42
                    d = np.maximum(np.abs(a - c) - 3.0, np.abs(b + size / 2) - 1.15)
                    I.draw(d, .05, .9), I.add(.18, (d < 0) * 1.), I.cover(.35 * step(d, .5, 0) * (d > 0))
                    r = np.hypot(a - c - 2.0, b + size / 2)
                    I.flat(step(r, .66, .58), rgb(st.button)), I.flat(step(r, .30, .24), rgb(st.button) * 1.5)
            I.draw(b, .05, .6), I.add(.28, bump(b + size - .28, .10, .06)), I.cover(.35 * step(b, -size + .1, -size - .2))
        elif k == "band":
            wide = st.placket
            I.sew(b - .05, .7), I.topstitch(b - .55, .55, u=a), I.topstitch(wide - .5 - b, .55, u=a), I.add(.3, bump(b - wide + .15, .08, .06))
            L = g.front_line
            for z in st.buttons:
                m = np.interp(z, L["P"][:, 2], L["ln"])
                d = np.maximum(np.abs(a - m) - .14, np.abs(b - wide / 2) - .75)
                if st.snap:
                    r = np.hypot(a - m, b - wide / 2)
                    I.flat(step(r, .46, .40), rgb(st.button)), I.draw(r - .43, .045, .95), I.draw(r - .20, .05, .8)
                    continue
                I.cover(.45 * step(d, .3, .1)), I.draw(d, .05, .95)
        elif k == "teeth":
            t = np.floor(b * 0 + a / .5).astype(int)
            f = (a / .5) % 1
            m = rgb(st.metal)
            lit = np.where(f < .62, 1.05, .45)[..., None] * np.where((b > .15) & (b < .9), 1., .55)[..., None]
            I.flat(1 + 0 * a, m)
            I.top[-1] = (np.ones((*a.shape, 1), np.float32), np.clip(m * lit, 0, 1))
        elif k == "collar":
            collar_paint(I, st, g, trim if st.collar == "rib" else main, inside)
        elif k.startswith(("pocket", "flap", "armpocket", "epaulet")):
            pocket_paint(I, st, k, a, b, cell)
        elif k == "button":
            r, th = np.hypot(a, b), np.arctan2(b, a)
            stud = st.front == "zip" or st.snap
            I.dye(1 + 0 * a, tones(st.metal if stud and not st.snap else st.button))
            I.add(.6, bump(r - .80, .10, .05) * (.55 + .45 * np.cos(th - 2.2))), I.cover(.55 * step(r, .66, .58) * step(-np.cos(th - 2.2), -.9, .9)), I.cover(.5 * step(r, .92, 1.05)), I.draw(r - .66, .04, .7)
            if not stud:
                I.draw(np.hypot(np.abs(a) - .20, np.abs(b) - .20), .10, .95)
            else:
                I.draw(r - .22, .05, .6)
        elif k == "bits":
            c = [rgb(st.metal), rgb(st.metal) * .72, rgb(st.button), rgb(st.cord_c), rgb("#F7F6F2"), rgb("#2B2A31"), main[0], main[1]]
            I.flat(1 + 0 * a, 0)
            I.top[-1] = (np.ones((*a.shape, 1), np.float32), np.array(c, np.float32)[np.clip(np.floor(a).astype(int), 0, SW - 1)])
        elif k == "tag":
            I.dye(1 + 0 * a, tones("#F7F6F2", "#C9C8DA"))
            d = np.maximum(np.abs(a) - 2.25, np.abs(b) - 1.35)
            I.draw(d, .05, .35)
            I.flat((np.abs(b - .95) < .28) & (np.abs(a) < 2.2), rgb(st.main))
            I.flat((np.maximum(np.abs(a + 1.35) - .62, np.abs(b + .25) - .75) < 0), rgb("#CFD6DC"))
            for y0, l in ((.25, 1.2), (-.35, 1.0), (-.85, .7)):
                I.flat((np.abs(b - y0) < .11) & (a > -.35) & (a < -.35 + 2 * l), rgb("#8E93A4"))
        else:
            I.dye(1 + 0 * a, inside)
            I.cover(.75 * step(b, .8, 5.5))
        col = I.done()
        if hit is not None:
            i = distance_transform_edt(~hit, return_distances=False, return_indices=True)
            col = col[i[0], i[1]]
        if cell.turn:
            col = np.rot90(col, -1)
        atlas[cell.y:cell.y + col.shape[0], cell.x:cell.x + col.shape[1]] = col
    im = Image.fromarray((np.clip(atlas, 0, 1) * 255 + .5).astype("uint8"), "RGB")
    im.resize((TEX, TEX), Image.LANCZOS).save(path)
    return path


def collar_paint(I, st, g, tone, inside):
    a, b, q = I.a, I.b, g.neck
    B, wide = q["b"], q["a"][-1]
    I.dye(1 + 0 * a, tone)
    if st.collar == "hood":
        n = len(B) - 1
        rimb, bottom = B[int(round(n * .70))], B[int(round(n * .32))]
        I.dye(step(b, rimb + .5, rimb + .5 + I.aa), inside)
        I.cover(.62 * step(b, rimb + 1.2, B[-1] - 2)), I.cover(.60 * step(b, bottom - .5, bottom - 5))
        I.sew(b - rimb + 1.9, .55), I.topstitch(b - rimb + 1.5, .5, u=a), I.draw(b - rimb - .5, .05, .7), I.add(.3, bump(b - rimb + .3, .25, .15))
        I.draw(a - wide, .06, .9), I.topstitch(wide - a - .5, .5, u=b)
        up = lambda u, v: (u * wide, bottom + v * (rimb - bottom))
        for pts, w, tone_ in (([(.30, .55), (.52, .42), (.74, .26), (.97, .10)], .95, .55), ([(.42, .86), (.62, .74), (.82, .60), (.98, .50)], .8, .42), ([(.62, .12), (.78, .02), (.92, -.06)], .6, .5), ([(.10, .5), (.26, .62), (.44, .66)], .55, .42)):
            p = curve(np.array([up(*c) for c in pts]), 40)
            d, u = polyline(a, b, p)
            t = u / arc(p)[-1]
            below = np.interp(a, *zip(*sorted(map(tuple, p)))) if p[-1, 0] > p[0, 0] else 0
            k = np.sin(np.pi * np.clip(t, 0, 1)) ** .6
            m = np.where(b < below, step(d, w * k + .02, 0), step(d, .06 + I.aa, .02))
            I.cover(tone_ * m * (k > .05)), I.add(.25, bump(np.where(b > below, d - .25, 9), .12, .12) * k)
        return
    if st.collar == "rib":
        v, gap = K.rib(a, b, wide / round(wide / .66))
        I.add(.22, v - .35), I.cover(.55 * gap)
        return
    if st.stripe and st.collar == "fold" and st.hem_kind == "plain":
        d = np.abs((a / 2.55) % 1 - .5) * 2.55
        I.flat(step(d, .13 + I.aa * .5, .13 - I.aa * .5), rgb(st.stripe))
    if st.collar == "fold":
        edge = B[6]
        I.dye(step(b, B[2] - .3, B[2] - .3 - I.aa), inside)
        I.topstitch(edge - .55 - b, .65, u=a), I.topstitch(np.where(b < edge, a - .45, 9), .6, u=b)
        I.add(.32, bump(b - edge + .15, .10, .07)), I.cover(.55 * step(b, edge + .3, edge + .8)), I.cover(.30 * step(b, B[2], 0))
        d, _ = polyline(a, b, [(wide * .42, B[3] + .3), (wide * .47, B[3] + 2.2), (wide * .55, edge - .8)])
        I.cover(.4 * step(d, .8, .1))
        return
    top = B[4]
    I.dye(step(b, top, top + I.aa), tones(st.second))
    I.topstitch(top - .7 - b, .6, u=a)
    if st.pattern == "rider":
        I.flat(step(a, .75 + I.aa, .75 - I.aa), rgb("#25242B")), I.topstitch(a - 1.25, .6, u=b)
        f = np.abs((b / .5) % 1 - .5) < .3
        I.flat((a < .36) & f & (b < top), rgb(st.metal) * .9)
    I.cover(.5 * step(b, B[1] + .4, 0) * (b < top)), I.cover(.6 * step(b, top + 1, B[-1]))


def pocket_paint(I, st, k, a, b, cell):
    lo = cell.lo
    hi = lo + (np.array(cell.size) - 10) / cell.k
    d = np.minimum(np.minimum(a - lo[0], hi[0] - a), np.minimum(b - lo[1], hi[1] - b))
    if k == "armpocket":
        I.dye(1 + 0 * a, tones(st.second, st.second_deep) if st.pattern == "raglan_sleeve" else I.tone[:, 0, 0])
        x = (a - lo[0]) / (hi[0] - lo[0])
        u = np.abs(x - .70) * (hi[0] - lo[0])
        in_ = (b > lo[1] + 1.2) & (b < hi[1] - 1.0)
        I.flat((u < .55) & in_, rgb("#2B2A31")), I.flat((u < .24) & in_ & (np.abs((b / .42) % 1 - .5) < .28), rgb(st.metal))
        I.draw(d - .1, .05, .8), I.topstitch(d - .5, .9, u=a + b)
        return
    if k == "epaulet":
        I.topstitch(np.minimum(np.minimum(b - lo[1], hi[1] - b), a - lo[0]) - .5, .6, u=a), I.cover(.3 * step(hi[0] - a, 1.2, 0))
        return
    if st.stripe:
        q = np.abs(((a - (lo[0] + hi[0]) / 2) / 2.55 + .5) % 1 - .5) * 2.55
        I.flat(step(q, .13 + I.aa * .5, .13 - I.aa * .5), rgb(st.stripe))
    if k.startswith("flap"):
        t = np.abs((a - lo[0]) / (hi[0] - lo[0]) * 2 - 1)
        low = lo[1] + .9 * t
        I.topstitch(np.minimum(np.minimum(a - lo[0], hi[0] - a), b - low) - .5, .65, u=a + b), I.cover(.25 * step(hi[1] - b, .7, 0)), I.add(.25, bump(b - low - .15, .10, .08))
        return
    kind = st.pockets[int(k[6:])][0]
    I.topstitch(np.minimum(np.minimum(a - lo[0], hi[0] - a), b - lo[1]) - .5, .65, u=a + b)
    if kind == "flap":
        I.cover(.55 * step(hi[1] - b, 5.6, 4.0))
        d1, _ = polyline(a, b, [(lo[0] + (hi[0] - lo[0]) * .5, lo[1] + .6), (lo[0] + (hi[0] - lo[0]) * .5, hi[1])])
        I.draw(d1, .04, .35)
    else:
        I.sew(hi[1] - 2.0 - b, .6), I.add(.3, bump(hi[1] - b - .2, .1, .07))
    for (x0, y0), (x1, y1) in (((.12, .72), (.34, .34)), ((.9, .6), (.66, .2))):
        L = hi - lo
        d1, u = polyline(a, b, [lo + L * [x0, y0], lo + L * [x1, y1]])
        I.cover(.34 * step(d1, .9 * np.sin(np.pi * np.clip(u / np.hypot(*(L * [x1 - x0, y1 - y0])), 0, 1)) + .01, 0))


def mats(texdir, st=None):
    st = st or Style()
    os.makedirs(texdir, exist_ok=True)
    return {"jacket": Mat("#FFFFFF", st.shade, paint(st, os.path.join(texdir, "jacket.png")), kind="cloth")}


# ---- 谁穿什么 -------------------------------------------------------------------------------------------
OPEN = lambda x, top=None: ((78, x), (100, x), (115, x - .3), (124, x - .4), (131.4, top or x - .4))
HOODIE = Style()
CLERK = Style(main="#417A88", deep="#235063", stripe="#B4D0D3", collar="fold", collar_h=2.6, fall=.9, cord=False, metal="#D7DAE2", drop=.25, tag=26.5, fold=.75)

WEAR = {
    # 芥末黄，敞着，袖子推到肘下，堆在胳膊上
    "band_vocal": Style(bottom=84.0, hem=4.6, wide=1.6, bulk=.8, flare=1.7, blouse=.9, drop=.75, arm=.7, puff=1.3, end=27.0, cuff=3.6, crush=1.35, edge=OPEN(8.6, 7.2), pull=86.2, kangaroo=True, fall=1.0,
                        main="#F8C464", deep="#C98A3C", inside="#D9A04A", metal="#D9DAE2"),
    # 宽大的黑色；三视图里是敞开的拉链款，套头的见 ALT
    "band_bass": Style(bottom=82.0, hem=4.8, wide=2.6, bulk=1.6, flare=.2, blouse=1.1, drop=1.0, spread=24, arm=1.7, puff=2.1, end=46.4, cuff=5.6, crush=1.3, edge=OPEN(7.2, 6.8), pull=84.4, kangaroo=True, fall=1.05,
                       main="#36353C", deep="#201F28", inside="#2C2B33", cord_c="#8A8A96", metal="#C3C5CF"),
    "clerk_day": replace(CLERK, bottom=90.0, hem=4.2, wide=.3, blouse=.8, raglan=True, trim="#2A737C", end=41.8, cuff=4.6, arm=.2, puff=1.0,
                         edge=((86, .4), (118, .4), (123, .55), (126, 2.0), (129, 4.4), (131.4, 6.2)), pull=123.0, pockets=(("slim", 4.6, 22.0, 6.8, 7.6, 1),), welts=(("cut", (8.6, 3.0), (5.8, 11.4)),)),
    "clerk_night": replace(CLERK, bottom=85.5, hem=2.6, hem_kind="plain", wide=.7, blouse=0, flare=.3, drop=.4, end=41.6, cuff=2.6, cuff_kind="elastic", arm=.5, puff=1.1, edge=OPEN(5.5, 6.2), pull=87.0, yoke=130.4, tag=36.0,
                           pockets=(("patch", 2.6, .8, 9.6, 10.4, 0),)),
    "phone_master": Style(main="#383D57", deep="#232640", bottom=89.0, hem=4.2, hem_kind="band", wide=.4, blouse=.9, drop=.25, arm=-.5, end=26.5, cuff=4.4, cuff_kind="roll", crush=.75, puff=.3, fold=.75,
                          edge=OPEN(4.8, 6.6), pull=92.0, collar="fold", collar_h=2.9, fall=1.08, cord=False, pockets=(("flap", 3.4, 24.5, 8.6, 9.6, 0),), welts=(("cut", (9.6, 4.0), (7.0, 13.2)),),
                          yoke=129.4, princess=9.0, stitch="#8990B4", sleeve_pocket=True, pen=True, inside="#6B7190", metal="#C6C9D4"),
    "arcade_staff": Style(main="#3C3B45", deep="#23222E", second="#AD2C66", second_deep="#731D50", bottom=97.0, hem=4.4, wide=.3, bulk=.4, blouse=1.1, drop=.2, arm=1.6, puff=1.4, end=42.0, cuff=5.0, crush=1.15, raglan=True,
                          edge=OPEN(5.8, 6.4), pull=99.0, collar="rib", collar_h=3.2, cord=False, welts=(("flap", (5.6, 5.0), (3.4, 10.2)),), pattern="raglan_sleeve", heart=True, metal="#D2D4DE"),
    "courier": Style(main="#F4D23E", deep="#C08F35", second="#3A3942", second_deep="#22212D", inside="#302F39", trim="#34333C", bottom=84.6, hem=3.6, wide=.9, bulk=.2, blouse=1.0, drop=.3, arm=.6, puff=1.0, end=42.4, cuff=3.4, crush=.9, raglan=True,
                     edge=((80, .4), (131.4, .4)), pull=130.6, collar="stand", collar_h=5.4, cord=False, welts=(("zip", (8.8, 6.0), (6.4, 18.5)),), pattern="rider", fold=.75, metal="#C9CCD6"),
    "scrap_seller": Style(main="#625D4A", deep="#3F3A36", bottom=80.6, hem=3.0, hem_kind="plain", wide=.9, bulk=.3, flare=.6, blouse=0, drop=.25, arm=.6, end=42.4, cuff=5.0, cuff_kind="band", crush=.8, puff=.6, fold=.9,
                          front="button", placket=3.0, edge=((76, 6.0), (100, 6.0), (115, 6.1), (124, 6.8), (131.4, 8.0)), buttons=(84.5, 91.5, 98.5, 105.5, 112.5), collar="fold", collar_h=3.4, fall=1.15, cord=False,
                          pockets=(("flap", .7, 25.0, 6.8, 9.6, 0), ("flap", 1.4, 4.6, 11.6, 12.4, 0)), yoke=129.0, center=True, elbow="#7A5B4C", epaulet=True, worn=True, stitch="#8E8A6E", button="#4B443C", inside="#504D3E"),
    "crowd_casual_m": Style(main="#A9ABB6", deep="#71708A", bottom=84.6, hem=4.8, wide=.8, bulk=.3, blouse=.9, drop=.2, arm=.4, puff=1.2, end=42.0, cuff=5.4, crush=1.0, edge=OPEN(6.0, 6.2), pull=87.0, kangaroo=True, fall=.94,
                            inside="#8B8C9B", metal="#D9DBE4", cord_c="#F4F2EE"),
    "crowd_grandpa": Style(main="#CDB48C", deep="#8E7464", bottom=87.0, hem=4.4, hem_kind="band", wide=.6, bulk=.3, blouse=1.0, drop=.3, arm=.4, puff=.7, end=41.6, cuff=4.4, cuff_kind="band", crush=.7, fold=.75,
                           edge=((82, .4), (112, .4), (117, .6), (122, 1.9), (127, 3.9), (131.4, 5.8)), pull=116.5, collar="fold", collar_h=2.8, fall=.96, cord=False, welts=(("cut", (9.4, 4.0), (6.4, 13.6)),), yoke=128.6, front_yoke=124.0, stitch="#A98F70",
                           metal="#B9A98C", inside="#A58E72"),
}
# 换个穿法：贝斯手的套头款（TASKS 里写的是套头，三视图画的是拉链敞开）
ALT = {"band_bass": replace(WEAR["band_bass"], front="pullover", edge=((78, .4), (131.4, .4)), pull=0.0)}
