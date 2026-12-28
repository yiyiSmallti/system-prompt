"""DeepSeek 战斗服的长发：发箍前面的刘海和鬓发、半扎在脑后的一层、从耳后散到大腿的两大蓬卷发、胸前两绺、头顶一根大弯的呆毛。

发色全在画里（art_deepseek_battle.py），这里只管面：
    front    发箍前面，从右边发箍绕过额头到左边发箍一整片：正对立绘的地方用立绘拆下来的刘海，转到侧面换成侧面图
    mane     发箍后面，左右各一片：头顶、后脑，到背后收成搭在斗篷上的一层卷
    wing     斗篷两边各一大蓬，绕一圈的筒：背后、外侧、前面、里侧分别是四张图；从背后看，中间露着斗篷和腰后的蝴蝶结
    curl*    立在外轮廓上的卷，转到边上时露出画里的轮廓
    side_* drop_*   垂到胸前的两绺：正面照立绘，侧面照侧面图，两片十字交着
    ahoge    实心的细带
单位厘米，坐标 (x, d, z)：下巴尖 z = 0，d 朝脸前，x 正是人物左侧。

    build(b=None, st=Style()) -> [battle_hair_front, battle_hair_long, battle_hair_lock, battle_hair_wisp]
    mats(texdir, st=Style()) -> {"battle_hair": Mat}
"""
import functools
import math
import os
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from types import SimpleNamespace

import numpy as np
from scipy.interpolate import PchipInterpolator, RegularGridInterpolator
from scipy.ndimage import gaussian_filter1d

import art_deepseek_battle as ART
import hair as HR
import head as H
import locks as LK
import mesh
import project as PJ
import who_deepseek
from cut_claude import opaque, ribbon
from hair import CHIN, smooth, unit
from parts import Mat

PJ.INK = (.10, .12, .36)                 # 剪出来的边补的墨线，藏青

# 外壳，照侧面、背面的剪影量的：高度、前面多深、半宽、后面多深、最宽处多深、身侧的前沿停在多深（发箍以上由发箍定）；脖子以下是搭在斗篷上的那一层
LOOP = np.array([
    [22.95, -2.6, 0.05, -3.4, -3, 0], [22.8, -0.6, 1.5, -5.4, -2.9, 0], [22.45, 1.6, 2.8, -7, -2.8, 0], [21.9, 3.5, 4, -8.33, -2.6, 0], [21.2, 5.3, 5.1, -9.64, -2.4, 0], [20.3, 6.9, 6.15, -11.01, -2.2, 0], [19.3, 8.2, 7.05, -12.17, -2, 0],
    [18.1, 9.2, 7.85, -13.09, -1.9, 0], [16.7, 10, 8.5, -13.93, -1.8, 0], [15, 10.6, 9.05, -14.58, -1.7, 0], [13, 10.8, 9.5, -15.05, -1.6, -3.4], [11, 10.6, 9.75, -15.32, -1.6, -3.4], [9, 10.1, 9.9, -15.49, -1.7, -3.5], [7, 9.6, 10.1, -15.66, -1.9, -3.7],
    [5, 9.2, 10.5, -15.83, -2.4, -4], [3, 8.6, 11.1, -16.2, -3.4, -4.8], [1, 7, 12, -16.73, -5.2, -6.4], [-1, 4, 13.2, -17.37, -7.6, -8.6], [-3, 0, 14.6, -18, -9.8, -10.6], [-5, -3, 15.8, -18.8, -11.4, -12.2], [-8, -5, 16.8, -19.7, -12.6, -13.2],
    [-12, -5.2, 17.6, -20.5, -13.2, -13.6], [-16, -5.2, 18, -21.1, -13.4, -13.8], [-20, -5.2, 18, -21.7, -13.6, -14], [-24, -5.2, 17.8, -22.3, -13.8, -14.2], [-28, -5.2, 17.4, -22.8, -14, -14.4], [-60, -5.2, 17, -23, -14, -14.4]])
_loop = PchipInterpolator(LOOP[::-1, 0], LOOP[::-1, 1:])
BAND = ((13.4, -2.9), (15, -2.2), (18.2, -.75), (21, .55), (22.95, 1.4))      # 发箍前沿在每个高度多深：侧面图里斜着的一条
FREE = PchipInterpolator((-30, -5, -2, 1, 4, 8, 12, 24, 34, 41, 47, 52, 58), (0, 0, 1.2, 3.4, 5.2, 5.4, 4.6, 4.2, 4.4, 4.6, 4.8, 3.8, .4))      # 往下几厘米 -> 外轮廓上散开的卷伸出去几厘米
TOP, HEM = 22.9, -28.0
# 斗篷两边的两大蓬：高度、里侧到 |x| 多少、外侧到多少、前面多深、后面多深。里侧让开斗篷的下摆角和裙子，从背后看得见它们
WING = np.array([
    [7, 6.6, 9.2, -5.2, -11.6], [4, 7.2, 10.0, -6.0, -13.4], [1, 8.0, 11.2, -7.2, -16.2], [-2, 9.4, 13.2, -9.0, -18.6], [-5, 11.6, 15.8, -11.0, -20.8], [-8, 14.2, 18.8, -12.4, -22.8], [-11, 16.6, 21.8, -13.2, -24.6], [-14, 18.4, 24.0, -13.2, -26.0],
    [-17, 19.4, 25.4, -13.0, -27.0], [-20, 19.4, 26.8, -12.8, -27.6], [-23, 18.6, 27.8, -12.8, -28.0], [-26, 18.2, 28.6, -13.0, -28.4], [-29, 18.8, 29.2, -13.4, -28.8], [-33, 20.0, 29.7, -14.0, -29.2], [-37, 21.0, 30.0, -14.8, -29.6], [-41, 21.4, 29.6, -15.6, -29.4],
    [-45, 21.2, 28.2, -16.4, -28.2], [-49, 20.0, 25.8, -17.2, -26.2], [-53, 18.4, 22.6, -17.6, -23.6]])
_wing = PchipInterpolator(WING[::-1, 0], WING[::-1, 1:])


def ring(z, u, off=0.0):
    """外壳在高度 z 的一圈（左半边）：u 从 0（背后正中）到 1（最宽处）再到 2（正前方正中）。返回 (|x|, d)。"""
    F, S, back, m, _ = np.moveaxis(_loop(np.clip(z, HEM - .5, 22.95)), -1, 0)
    soft = smooth((z + 9) / 10)                                                     # 头上是圆的，搭在斗篷上的那层方一点
    nb, a = 2.6 - .5 * soft, np.radians(90 * np.asarray(u, float))
    s, c = np.abs(np.sin(a)), np.abs(np.cos(a))
    x, k = (S + off) * np.where(u < 1, s ** (2 / nb), s ** (2 / 2.15)), np.where(u < 1, c ** (2 / nb), c ** (2 / 2.15))
    return x, np.where(u < 1, m + (back - off - m) * k, m + (F + off - m) * k)


def levels(n, z0, z1, u, warp=1.0):
    """从 z0 到 z1 的 n + 1 个高度，沿着外壳 u 那条经线按走过的长度匀开。"""
    z = np.linspace(z0, z1, 1600)
    x, d = ring(z, np.full(len(z), u))
    L = np.concatenate([[0], np.cumsum(np.sqrt(np.diff(z) ** 2 + np.diff(d) ** 2 + np.diff(x) ** 2))])
    return np.interp(np.linspace(0, 1, n + 1) ** warp * L[-1], L, z)


def tube(z, a):
    """左边那一蓬在高度 z 的一圈：a 从里侧正中起，经过背后（.25）、外侧（.5）、前面（.75）回到里侧，0–1。返回 (x, d)。"""
    x0, x1, d1, d0 = np.moveaxis(_wing(np.clip(z, -53, 7)), -1, 0)
    t, e = 2 * math.pi * np.asarray(a, float), 2 / 2.7
    c, s = np.cos(t), np.sin(t)
    p = lambda v: np.sign(v) * np.abs(v) ** e
    return (x0 + x1) / 2 - (x1 - x0) / 2 * p(c), (d0 + d1) / 2 - (d1 - d0) / 2 * p(s)


def cut_at(z, d, front):
    """这个高度上，外壳前半圈（或后半圈）走到深度 d 时的 u。"""
    u = np.linspace(.0, 2, 401)
    out = []
    for a, b in zip(np.atleast_1d(z), np.atleast_1d(d)):
        q = ring(np.full(401, a), u)[1]
        out.append(np.interp(b, q, u))
    return np.array(out)


def edge(z):
    """身侧那片的前沿：发箍以上跟着发箍，以下照表。"""
    return np.where(z > 13.4, np.interp(z, *zip(*BAND)), _loop(np.clip(z, HEM, 22.9))[..., 4])


def faced(out, *a, **k):
    """project.band 靠点阵的凹凸猜哪面朝外，平的一片会猜反；这里直接说清楚朝哪边。"""
    keep = PJ.normals
    PJ.normals = lambda G, o=None, size=None: keep(G, np.array(out, float), size)
    try:
        return PJ.band(*a, **k)
    finally:
        PJ.normals = keep


# ---- 发箍前面 -----------------------------------------------------------------------------------------
ROWS = 28
WHORL = np.array([0, -3.0, 22.97])        # 发旋：前后几片的上沿都收到这一点，头顶不留小孔


BULGE = .30                              # 前面这层比外壳再高出多少


# 脸在每个高度（行）、离正中多远（列）处有多深：鬓发要浮在它外面
CHEEK = RegularGridInterpolator((np.arange(2, 14), np.arange(3, 8, .5)), np.array([
    [5.4, 4.5, 3.4, 2.2, .8, 0, -1, -2, -3, -3], [6.6, 6.2, 5.7, 4.8, 3.4, 1.5, 0, -1, -3, -3], [7.2, 7.0, 6.7, 6.3, 5.6, 3.7, 1, -1, -3, -3], [7.3, 7.2, 7.0, 6.6, 6.1, 5.1, 2.4, 0, -2, -3],
    [7.2, 7.1, 6.9, 6.6, 6.1, 5.3, 3.4, .5, -2, -3], [7.1, 7.0, 6.8, 6.5, 6.1, 5.5, 4.2, 1.5, -2, -3], [7.1, 7.0, 6.8, 6.5, 6.1, 5.6, 4.7, 2.6, -1, -3], [7.1, 7.0, 6.8, 6.5, 6.2, 5.7, 5.0, 3.6, 0, -2],
    [7.5, 7.3, 7.1, 6.8, 6.3, 5.8, 5.0, 3.9, .5, -2], [7.6, 7.4, 7.2, 6.8, 6.4, 5.8, 5.1, 4.0, 1.3, -1], [7.6, 7.4, 7.1, 6.7, 6.3, 5.7, 5.0, 4.0, 2.1, -.5], [7.5, 7.2, 6.9, 6.6, 6.1, 5.5, 4.8, 3.8, 2.2, 0]]))


def shell_d(x, z):
    """外壳在 (x, z) 处的深度，眉心那几缕弯回鼻梁前面。"""
    F, S, _, m, _ = np.moveaxis(_loop(np.clip(z, HEM, 22.95)), -1, 0)
    s = np.clip(np.abs(x) / (S + BULGE), 0, 1) ** (2.15 / 2)
    return m + (F + BULGE - m) * (1 - s * s) ** (1 / 2.15) - .9 * smooth((11 - z) / 4) * smooth(1 - np.abs(x) / 4.5)


def beside(x, z):
    """眼睛那么高往下：鬓发从眼角外侧斜着往耳朵退，侧面看过去眼睛和脸颊露着，正面看还是画里那样搭在脸边。"""
    d, a = shell_d(x, z), np.abs(x)
    face = CHEEK(np.stack([np.clip(z, 2, 13), np.clip(a, 3, 7.5)], -1)) + .4
    new = 7.4 - 1.25 * (a - 4.0) + np.interp(z, (4.5, 7.5), (.5, 2.2)) * np.sin(np.pi * np.clip((a - 6.1) / 4.4, 0, 1))      # 太阳穴外面鼓一点，盖住鳍耳的根
    new = np.maximum(new, face)
    return d + (np.minimum(d, new) - d) * smooth((12.0 - z) / 3.5)


def settle(P):
    """立绘里头顶画得高一点：越往上越往画里抬，发旋对得上；鬓发往后退了多少，取画时补回一半，正面和立绘两头都不走样。"""
    P = P + np.array([0, 0, 1.0]) * np.interp(P[:, 2], (13, 19, 21.5), (0, .7, 1.0))[:, None]
    return P + np.stack([0 * P[:, 0], .5 * (shell_d(P[:, 0], P[:, 2]) - P[:, 1]) * smooth((12.0 - P[:, 2]) / 3.5), 0 * P[:, 0]], -1)


def fringe():
    """发箍前面一整片：从右边发箍绕过额头到左边发箍。"""
    z = levels(240, TOP, 1.6, 1.62)
    u0 = cut_at(z, edge(z) - 1.0, True)
    U = RegularGridInterpolator((np.linspace(0, 1, 241),), np.stack([z, u0], -1))

    def grid(s, t):
        h, a = U(t[:, None]).T
        q = 2 * s - 1                                                               # -1 右边发箍，0 正中，1 左边发箍
        u = 2 - (2 - a) * np.abs(q)
        x, d = ring(h, u, BULGE - .5 * smooth((np.abs(q) - .87) / .07))             # 快到发箍的地方压下去，不和箍的前沿咬在一起
        k = smooth((u - 1.0) / .12)
        G = np.stack([np.sign(q) * x, d + (beside(x, h) - d) * k, h], -1)
        return WHORL + (G - WHORL) * np.clip(t * ROWS, 0, 1)[:, None]
    arts = [(ART.FRINGE, None, 1.0, settle), (ART.TEMPLE_L, None, 1 / 1.42), (ART.TEMPLE_R, None, 1 / 2.0)]
    keep = lambda P, s, t: (np.maximum(P[:, 1] - 2.8, P[:, 2] - 4.9), np.full(len(P), .5))      # 鬓角后面、耳朵底下那一截交给 drop_*
    return PJ.band(grid, arts, "front", rows=ROWS, cols=48, size=(1500, 940), comb=.10, layer="front", keep=keep)


def veil(side):
    """正中两侧各立一片：侧面看过去，刘海的缝里还是头发，不透光；正面看它藏在眉心那几缕后面。"""
    own = ART.TEMPLE_L if side > 0 else ART.TEMPLE_R

    def grid(s, t):
        return np.stack([side * (.55 - .25 * s), 6.2 + 5.0 * s, 17.5 - 10.9 * t], -1)
    return faced((side, 0, 0), grid, [(own, None, 1.0)], "veil_" + ("l" if side > 0 else "r"), rows=10, cols=5, size=(300, 740), layer="fore")


# ---- 发箍后面 -----------------------------------------------------------------------------------------
def behind(side):
    """发箍后面一边一片：u 从背后正中到身侧的前沿。"""
    n = 400
    z = levels(n, TOP, HEM, .25)
    u1 = gaussian_filter1d(cut_at(z, edge(z) + .25, False), 3, mode="nearest")
    T = np.linspace(0, 1, n + 1)

    def grid(s, t):
        h, a = np.interp(t, T, z), np.interp(t, T, u1)
        x, d = ring(h, a * s, -.35 * smooth((s - .72) / .2) * smooth((h - 2) / 4) - .10)
        G = np.stack([side * x, d, h], -1)
        return WHORL + (G - WHORL) * np.clip(t * 40, 0, 1)[:, None]
    return PJ.band(grid, [(ART.TIER_L if side > 0 else ART.TIER_R, None, 1.0), (ART.TIER_B, None, 1.0)], "mane_l" if side > 0 else "mane_r", rows=40, cols=20, size=(1000, 1900), comb=.09, layer="long")


def below(P):
    """long_in 画到下巴底下一厘米为止；再往上的地方把它翻上去接着用，不露出换画的横缝。"""
    return np.stack([P[:, 0], P[:, 1], np.where(P[:, 2] > .4, .8 - P[:, 2], P[:, 2])], -1)


def wings(side):
    """斗篷两边的两大蓬，各是绕一圈的筒。"""
    z = np.linspace(7, -53, 61)
    own, far, sd = (ART.LEFT, ART.RIGHT, "l") if side > 0 else (ART.RIGHT, ART.LEFT, "r")

    def grid(s, t):
        h = np.interp(t, np.linspace(0, 1, 61), z)
        x, d = tube(h, s)
        return np.stack([side * x, d, h], -1)
    return PJ.band(grid, [(own, None, 1.0), (ART.BACK, None, 1.0), (ART.IN[sd], None, 1.0, below), (far, None, .9)], "wing_" + sd, rows=34, cols=28, size=(1500, 1500), layer="long")


# 立着的卷，一边几片：朝哪个方向（0 正后方，90 正侧面），取哪张画的哪一头，从多高到多高
CURLS = ((4, "side", (3, -54)), (46, "back", (2, -53)), (88, "back", (3, -52)), (128, "in", (-3, -50)), (-72, "inner", (-20, -52)), (165, "in", (-1, -26)))


def curls():
    """外轮廓上散开的卷：每个方向一片，从那个方向的侧面看过去它正好在轮廓线上。"""
    z, out = np.linspace(3, -56, 60), []
    source = {("side", 1): (ART.LONG_L, "hair", 1), ("side", -1): (ART.LONG_R, "hair", -1), ("back", 1): (ART.LONG_B, "hair", -1), ("back", -1): (ART.LONG_B, "hair", 1), ("in", 1): (ART.LONG_IN, "in_l", 1), ("in", -1): (ART.LONG_IN, "in_r", -1), ("inner", 1): (ART.LONG_IN, "in_l", -1), ("inner", -1): (ART.LONG_IN, "in_r", 1)}
    for s, sd in ((1, "l"), (-1, "r")):
        for i, (a, src, (top, bot)) in enumerate(CURLS):
            go = np.array([math.sin(math.radians(a)), -math.cos(math.radians(a))])
            foot = []
            for h in z:
                q = np.stack(tube(np.full(121, h), np.linspace(0, 1, 121)), -1)
                foot.append(q[(q @ go).argmax()])
            foot = gaussian_filter1d(np.array(foot), 2, axis=0, mode="nearest")
            ext = FREE(-z) * smooth((z - bot) / 6) * smooth((top - z) / 4) * (.7 if src == "inner" else 1)
            r = np.flatnonzero((z <= top) & (z >= bot))
            r = slice(r[0], r[-1] + 1)
            out.append(PJ.curls(*source[src, s], np.stack([s * foot[:, 0], foot[:, 1], z], -1)[r], np.tile([s * go[0], go[1], 0], (len(z), 1))[r], ext[r], z[r], wave=(.9 * (-1) ** i, 17.0, 1.7 * i), rows=16, cols=3, name=f"curl{i}_{sd}", key=f"curl{i}_{sd}"))
            if src.startswith("in"):
                out[-1]["piece"].img[..., :3] = np.clip(out[-1]["piece"].img[..., :3] * ART.AIRY, 0, 1)
    return out


# ---- 胸前两绺、呆毛 -----------------------------------------------------------------------------------
LOCK = PchipInterpolator((-14, -11, -8, -5, -2, 0, 2, 5, 9), (8.6, 7.6, 6.8, 6.1, 4.7, 3.1, 1.6, .9, .4))      # 胸前两绺在每个高度多深：从鬓角底下出来，贴着脖子两边、领子，搭到胸口
ASIDE = np.array([(-13, 0, .3), (-9, -.4, .2), (-6, -.8, 0), (-3, -1.3, .3), (0, -.7, .6), (3, -.2, .3), (7, .6, 0)])      # 立绘歪着头，扶正以后两绺各横着挪多少：高度，右手边，左手边
HANG = PchipInterpolator((-14, -9, -6, -2, 2, 5, 9), (8.6, 7.9, 6.9, 6.6, 7.6, 8.7, 9.2))      # 侧着看的那一片离正中多远
SLIDE = PchipInterpolator((-14, -9, -6, -2, 1, 4, 9), (5.6, 4.2, 3.0, 1.7, .7, .3, 0))      # 侧面图里这一绺直直垂在肩头，搭到胸前要往前挪多少


def rim(art, name):
    """侧面图里某一块在每个高度的前沿、后沿，离中轴几厘米（往前为正）。"""
    m, (c, y0) = art.region(name), art.px(np.zeros((1, 3)))[0]
    y = np.flatnonzero(m.sum(1) > 8)
    x = np.stack([m[y].argmax(1), m.shape[1] - 1 - m[y][:, ::-1].argmax(1)], -1)
    d = np.sort((x - c) * art.view.r[1] / ART.HEAD, 1)
    return [functools.partial(np.interp, xp=(y0 - y[::-1]) / ART.HEAD, fp=gaussian_filter1d(d[::-1, k], 14, mode="nearest")) for k in (1, 0)]


def drops():
    def depth(P, T):
        x, z = P[:, 0], P[:, 2]
        out = np.where(x > 0, T, 1 - T) - .5
        return LOCK(np.clip(z, -14, 9)) - 2.6 * out * smooth((z + 12) / 6) + .5 * (1 - (2 * T - 1) ** 2)

    def bend(G, T):
        x, z = G[..., 0], G[..., 2]
        return np.stack([x - np.where(x < 0, np.interp(z, ASIDE[:, 0], ASIDE[:, 1]), np.interp(z, ASIDE[:, 0], ASIDE[:, 2])), G[..., 1], z], -1)
    lock, out = ART.SIDES.region("lock"), []
    for s in "lr":
        out.append(ART.SIDES.skin("side_" + s, depth, rows=20, cols=6, bend=bend, wide=12, soft=8, under=24, above=lock, layer="fore", cut=dict(inset=0, line=0)))
    for k, sd, art in ((1, "l", ART.HEAD_L), (-1, "r", ART.HEAD_R)):
        near, far = rim(art, "drop")                                                   # 画里这一绺的前沿、后沿
        slide = lambda z: SLIDE(np.clip(z, -14, 9))
        ahead = lambda z: near(z) + slide(z) + (4.8 - near(z) - slide(z)) * smooth((z - 2.6) / 1.4)      # 上头往前一直伸到鬓角底下，往后一直接到飘带
        aback = lambda z: -2.5 + (far(z) + slide(z) + 2.5) * smooth((4.0 - z) / 3.2)

        def grid(s, t, k=k):
            z = 9.0 - 18.2 * t
            d = ahead(z) + .3 - s * (ahead(z) - aback(z) + .6)
            x = HANG(z) + .5 * np.sin(math.pi * s)
            return np.stack([k * (x + (np.minimum(x, 9.55 - d / 1.25) - x) * smooth((z - 1.5) / 2)), d, z], -1)

        def back(P):                                                                   # 画外面的地方把画折回来接着用
            z = np.minimum(P[:, 2], 17.0 - P[:, 2])
            a, b, d = near(z), far(z), P[:, 1] - slide(P[:, 2])
            d = np.where(d > a, np.maximum(2 * a - d, b + .15), np.where(d < b, np.minimum(2 * b - d, a - .15), d))
            return np.stack([P[:, 0], d, z], -1)
        keep = lambda P, s, t: (np.minimum(ahead(P[:, 2]) - P[:, 1], P[:, 1] - aback(P[:, 2])), np.full(len(P), .35))
        out.append(faced((k, 0, 0), grid, [(ART.Over(art, back), None, 1.0)], "drop_" + sd, rows=18, cols=7, size=(280, 580), layer="fore", keep=keep))
    for k, sd in ((1, "l"), (-1, "r")):                                           # 鬓角底下、脖子旁边垫一截：两绺后面看进去也是头发
        def under(s, t, k=k):
            z = 4.2 - 10.4 * t
            return np.stack([k * (3.2 + 6.4 * s), LOCK(np.clip(z, -14, 9)) - .8 - 1.5 * (s - .35) ** 2, z], -1)
        up = lambda P: np.stack([P[:, 0], P[:, 1], np.where(P[:, 2] > .8, 1.6 - P[:, 2], P[:, 2])], -1)      # 画从下巴尖画起，再往上翻上去接着用
        out.append(faced((0, 1, 0), under, [(ART.UNDER[sd], None, 1.0, up)], "under_" + sd, rows=9, cols=5, size=(300, 480), layer="fore"))
    return out


AHOGE = np.array([(585, 200, .2), (598, 150, .2), (597, 105, .6), (578, 64, 1.4), (545, 36, 2.4), (497, 20, 3.6), (446, 18, 4.8), (394, 30, 6.0), (347, 52, 7.0), (313, 84, 7.8), (292, 122, 8.2), (287, 162, 8.0), (298, 194, 7.3), (320, 211, 6.4), (346, 208, 5.6), (372, 192, 5.0)])      # front.jpg 的像素和那里多深；深浅照侧面图


def strand():
    P = mesh.catmull(ART.VIEW.at(AHOGE[:, :2] / ART.K + ART.AT, AHOGE[:, 2]), 200)
    P = P + (np.array([.6, -.6, 21.9]) - P[0]) * (1 - np.linspace(0, 1, len(P)))[:, None] ** 3
    flat = np.linalg.svd(P - P.mean(0), full_matrices=False)[2][2]
    face = np.cross(flat, np.gradient(P, axis=0))
    face *= np.sign(face[len(P) // 3, 2])
    return dict(ribbon("ahoge", P, 1.75, unit(face), None, 0, fine=True, key="fine0", prof=(.55, .8, 1, 1, .9, .7), curl=.72, tail=1.3, thick=.6, step=1.5), chain={"ahoge": 1.0})


# ---- 汇总 ---------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Style:
    ramp: tuple = ("#1A1F5C", "#232C80", "#2C3F9E", "#3350B8", "#3558C4", "#5B86EE", "#A9C8FF")      # 墨线、最深、暗面、过渡、本色、亮部、高光；只管呆毛
    shade: str = "#C6CCF0"               # 背光面，乘在贴图上
    under: str = "#8F98D2"               # 压在底下的地方再乘上这个
    ink_w: float = .0007
    size: tuple = (4096, 2048)
    tone: tuple = ((1.0, 1.03, .965), (.048, 0, 0))      # 分层原画比设定图和立绘都艳一点：贴图乘多少、加多少


def paint_fine(st, w=22, h=300):
    x, y = np.linspace(0, 1, w)[None, :, None], np.linspace(0, 1, h)[:, None, None]
    dark, main, light = (LK.rgb(st.ramp[k]) for k in (2, 4, 5))
    c = np.where(x < .45, main, dark)
    c = c + (light - c) * (np.exp(-((y - .30) / .08) ** 2) + np.exp(-((y - .62) / .06) ** 2)) * (x < .45) * .8
    return opaque(np.broadcast_to(c, (h, w, 3)))


def crisp(c, much=1.0):
    """两边的大卷重画得偏青、偏匀：照设定图把中间调压得更靛，亮处提得更白；最暗的地方画得太艳，发紫，收一点。"""
    r, g, b = np.moveaxis(c, -1, 0)
    dark = np.clip(.31 - g, 0, 1) * smooth((b - .40) / .15)                         # 墨线不动
    g2 = g - .09 * smooth((.58 - g) / .14) * smooth((g - .31) / .10) + .45 * dark - .5 * np.clip(g - .86, 0, 1)
    r2 = np.minimum(1.12 * r + .03, .62 * g2 + .35 * smooth((g - .45) / .3)) + .35 * np.clip(g - .78, 0, 1)
    return np.clip(c + much * (np.stack([r2, g2, b + .05 * smooth((g - .4) / .3) - .03 - .5 * dark], -1) - c), 0, 1)


def airy(c):
    """两边的大卷在设定图里是透着光的亮蓝：暗处、中间调提起来，梢上再往白里提。"""
    r, g, b = np.moveaxis(c, -1, 0)
    return np.clip(np.stack([r + np.interp(g, (0, .15, .3, .5, .7, .9), (0, .03, .06, .035, .01, .14)), g + np.interp(g, (0, .15, .3, .5, .62, .76, .9), (0, .06, .13, .15, .13, .06, 0)), b + .42 * (1 - b) * smooth((b - .3) / .2)], -1), 0, 1)


def outward(v, mid=(-3.0, -9.0)):
    """明暗跟着整蓬头发的大形走：离中轴往外，稍微朝上。"""
    z = v[:, 2]
    c = np.interp(z, (-20, 4), mid[::-1])
    r = np.stack([v[:, 0], v[:, 1] - c, np.interp(z, (-40, 0, 12, 23), (3.5, 2.0, 3.0, 14.0))], -1)
    return unit(r)


@functools.lru_cache(2)
def compose(st):
    for a in ART.SHEETS:
        a.labels
    with ThreadPoolExecutor(4) as pool:                                               # 几大片各算各的
        wing, mane, head = (list(pool.map(f, q)) for f, q in ((wings, (1, -1)), (behind, (1, -1)), (lambda _: fringe(), (0,))))
    head += [veil(1), veil(-1)]                                                         # faced 要临时换掉公用的朝向函数，不能和上面几片同时算
    long_, lock, wisp = mane + wing + curls(), drops(), [strand()]
    for m in head:
        m["n"], m["inner"] = unit(.45 * m["own_n"] + .55 * outward(m["v"])), 1.0
        m["dim"] = np.full(len(m["v"]), .8 if m["name"].startswith("veil") else 1.0)
    for m in long_:
        z = m["v"][:, 2]
        m["n"], m["inner"], m["dim"] = outward(m["v"]), float(m["name"].startswith("mane")), np.ones(len(z))
        if m["name"].startswith("wing"):                                                 # 前面、里侧照自己的朝向；靠近脖子的地方压着影子
            k = smooth(((m["own_n"] * [-np.sign(m["v"][:, 0].mean()), 1.6, 0]).sum(1) - .1) / .5)[:, None]
            m["n"] = unit(m["n"] * (1 - k) + unit(m["own_n"] + [0, .3, .3]) * k)
            m["dim"] = 1 - (1 - np.interp(z, (-12, 0), (1, .45))) * k[:, 0]
        m["chain"] = sway(m)
    for m in lock:
        m["n"], m["inner"] = np.tile(unit(np.array([np.sign(m["v"][:, 0].mean()) * .3, 1.0, .25])), (len(m["v"]), 1)), 0.0
        m["dim"] = np.interp(m["v"][:, 2], (1, 4), (1, .95 if m["name"].startswith("drop") else .7))
        m["chain"] = {"side_" + m["name"][-1]: np.ones(len(m["v"]))}
    at = LK.Atlas(st.size)
    for m in head + lock + long_:
        img = m["piece"].img
        img[..., :3] = np.clip(img[..., :3] * st.tone[0] + st.tone[1], 0, 1)
        if m["name"][:4] in ("wing", "curl"):
            z = np.polyval(np.polyfit(m["xv"][:, 1], m["v"][:, 2], 1), np.linspace(0, 1, len(img)))      # 肩膀以上和里面那层同色，不露上沿；越往下越亮
            c = crisp(img[..., :3])
            img[..., :3] = c + (airy(c) - c) * smooth((1 - z) / 9)[:, None, None]
        elif m["layer"] == "fore" and not m["name"].startswith("veil"):
            img[..., :3] = crisp(img[..., :3], .6)
            img[..., 0] = np.clip(img[..., 0] + np.interp(img[..., 1], (.6, .75, .95), (0, .05, .14)), 0, 1)
        elif m["name"].startswith("mane"):
            img[..., :3] = np.clip(crisp(img[..., :3], .5) + (.02, 0, 0), 0, 1)
        at.add(m["key"], img, dict(front=1.0, fore=.9).get(m["layer"], dict(mane=.78, wing=.66).get(m["name"][:4], .7)))
    at.add("fine0", paint_fine(st))
    return SimpleNamespace(head=head, long=long_, lock=lock, wisp=wisp, atlas=at.pack())


# ---- 飘动 ---------------------------------------------------------------------------------------------
def pivots(z):
    """一边两条链在每个高度的位置：背后那层、斗篷旁边那一蓬。"""
    _, S, back, _, _ = _loop(np.clip(z, HEM, 22.9)).T
    x0, x1, d1, d0 = _wing(np.clip(z, -53, 7)).T
    return dict(hair_c=(.4 * S, back + 1), hair_s=((x0 + x1) / 2, (d0 + d1) / 2))


def sway(m):
    """背后那层跟着正中的链，左右平滑过渡；两边两蓬各跟各的。"""
    left = smooth(m["v"][:, 0] / 8 + .5)
    k = "hair_c" if m["name"].startswith("mane") else "hair_s"
    return {k + "_l": left, k + "_r": 1 - left}


def chains(c):
    out = {}
    for s, sd in ((1, "l"), (-1, "r")):
        for k, low, n in (("hair_c", -25, 5), ("hair_s", -50, 7)):
            z = np.linspace(2, low, n)
            x, d = pivots(z)[k]
            out[k + "_" + sd] = np.stack([s * x, d, z], -1)
        C = next(m for m in c.lock if m["name"] == "side_" + sd)["frame"].C
        t = np.linspace(3, -10.5, 5)
        out["side_" + sd] = np.stack([np.interp(-t, -C[:, 2], C[:, 0]), np.interp(-t, -C[:, 2], C[:, 1]), t], -1)
    w = c.wisp[0]["frame"]
    out["ahoge"] = np.stack([np.interp(np.linspace(.05, 1, 6), w.u, w.C[:, k]) for k in range(3)], -1)
    return out


def springs(c, ms):
    """按高度算走到第几节；权重在每节正中到 1，往两头线性过渡，第一节上半截渐渐归头。
    搭在斗篷背上的那层和垂在胸前的两绺跟着上身走：身子前倾、转头歪头时不陷进斗篷，发根跟头转、发身留在身上。"""
    o = np.concatenate([[0], np.cumsum([len(m["v"]) for m in ms])])
    out = []
    for name, P in chains(c).items():
        n = len(P) - 1
        w = np.zeros((n + 1, o[-1]))
        for k, m in enumerate(ms):
            share = m["chain"].get(name)
            if share is None:
                continue
            q = np.interp(m["u"], np.linspace(.05, 1, n + 1), np.arange(n + 1)) if name == "ahoge" else np.interp(-m["v"][:, 2], -P[:, 2], np.arange(n + 1))
            w[:n, o[k]:o[k + 1]] = [np.clip(q - j + (.5 if j else 0), 0, 1) * share for j in range(n)]
            if name.startswith("side"):                                              # 胸前两绺：从太阳穴到胸口慢慢从跟头变成跟身子
                w[:n, o[k]:o[k + 1]] = np.maximum(w[:n, o[k]:o[k + 1]] * smooth((3 - m["v"][:, 2]) / 9), 0)
        if w.any():
            out.append(dict(name=name, parent="Spine2" if name.startswith(("hair_c", "side")) else "Head", points=[tuple(map(float, p)) for p in H.world(P, CHIN)], w={j: w[j] - w[j + 1] for j in range(n)}))
    return out


# ---- 对外 ---------------------------------------------------------------------------------------------
def build(b=None, st=None):
    st = st or Style()
    c = compose(st)
    m = c.wisp[0]
    n, v = HR.vertex_normals(m["v"], m["f"]), m["v"]
    n = unit(n * .4 + unit(np.stack([v[:, 0], v[:, 1] + 4, np.full(len(v), 4.0)], -1)) * .6)
    wisp = HR.Strands("battle_hair_wisp", H.world(v, CHIN), mesh.flip(m["f"]) if HR.volume(H.world(v, CHIN), m["f"]) < 0 else m["f"], "battle_hair", c.atlas.uv(m["key"], *m["uv"].T), st.ink_w, st.ramp[0], bones={"Head": np.ones(len(v))},
                      springs=springs(c, c.wisp), normals=HR.world_n(n), thin=m["thin"])
    return [LK.part("battle_hair_front", c.head, c.atlas, "battle_hair", 0, st.ramp[0]), LK.part("battle_hair_long", c.long, c.atlas, "battle_hair", 0, st.ramp[0], springs=springs(c, c.long)),
            LK.part("battle_hair_lock", c.lock, c.atlas, "battle_hair", 0, st.ramp[0], springs=springs(c, c.lock)), wisp]


def mats(texdir, st=None):
    st = st or Style()
    os.makedirs(texdir, exist_ok=True)
    return {"battle_hair": Mat("#FFFFFF", st.shade, compose(st).atlas.paint(texdir + "/battle_hair.png"), alpha=True, kind="hair", edge=.42, blend="cutout", under=st.under)}
