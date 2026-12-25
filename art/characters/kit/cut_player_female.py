"""女主角的头发：蓬松凌乱的黑短发，刘海在两眼中间交叉，两鬓贴着脸，后面一层层往外翘的尖梢，头顶一根呆毛。

照原画里的层次铺成弯片（art_player_female.py 分的层），每张画贴在正对它的那一面：
    刘海一整片；左右各一片外罩（从发旋罩过耳朵上面，前面一绺贴着脸，后面一绺垂到胸前）；背后一片外罩；
    外罩底下左右后三片更碎的梢子；脑后往后翘的几个大尖左右各一片，立在后脑勺上；头顶一整张盖住各片的上沿；贴着头皮还有一层底子。
单位厘米，坐标 (x, d, z)：x 她的左边，d 脸前，z 从下巴尖往上。

    build(b=None, st=Style()) -> [player_hair, player_hair_top, player_hair_front, player_hair_side, player_hair_back, player_hair_ahoge, player_clip]
    mats(texdir, st=Style()) -> {"player_hair": Mat, "player_clip": Mat}
"""
import functools
import math
import os
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from types import SimpleNamespace

import numpy as np
from scipy.interpolate import PchipInterpolator, RegularGridInterpolator
from scipy.ndimage import gaussian_filter, label

import art_player_female as ART
import hair as HR
import head as H
import locks as LK
import mesh
import project as PJ
import wear_player_female as WEAR
from cut_claude import opaque, ribbon, solid_normals
from hair import CHIN, smooth, unit
from parts import Mat, Part

INK = (.070, .060, .085)
CUT = dict(ink=INK, inset=4, line=3.5)

# 头发的大形（不算飘出去的梢），照四张头的剪影量的：高度、前缘、半宽、后缘、最宽处的深度
MASS = np.array([
    [-8, 3.0, 8.0, -11.0, -3.0], [-4, 4.5, 8.8, -12.0, -3.0], [0, 6.0, 9.9, -12.8, -3.2], [4, 8.6, 10.8, -13.7, -3.5], [8, 10.1, 10.9, -13.9, -3.8], [10, 10.7, 10.9, -13.95, -3.9], [12, 10.9, 10.7, -13.85, -4.0],
    [14, 10.55, 10.2, -13.4, -3.9], [15, 10.2, 9.9, -13.05, -3.7], [16, 9.75, 9.5, -12.65, -3.4], [17, 9.25, 9.0, -12.1, -3.1], [18, 8.65, 8.35, -11.4, -2.8], [19, 7.95, 7.5, -10.45, -2.4], [20, 7.0, 6.5, -9.25, -2.0],
    [21, 5.8, 5.25, -7.8, -1.5], [22, 4.2, 3.8, -6.0, -1.1], [22.8, 2.5, 2.4, -4.1, -.85], [23.2, 1.2, 1.3, -2.7, -.8], [23.4, -.8, 0, -.8, -.8]])
_mass = PchipInterpolator(MASS[:, 0], MASS[:, 1:])


def grown(off):
    """大形整个往外胀 off 厘米。"""
    t = MASS.copy()
    t[:, 1:4] += off * np.array([1, 1, -1])
    t[-1, 1:4] = MASS[-1, 1:4]
    t[-5:, 0] += off * np.array([.7, .85, .95, 1, 1])
    return HR.Shell(t, n=(NEAR, FAR))


# 头发外面那一层，每个高度绕一圈的样子：从脸正中绕过太阳穴、耳朵后面，到后脑勺正中，(离正中多远, 深度)。14 往上照 MASS
RING = {
    12: ((0, 10.9), (2, 10.5), (3.8, 9.2), (5.2, 7.6), (6.35, 5.7), (7.15, 3.8), (7.8, 1.8), (8.5, 0), (9.7, -2.5), (10.5, -5), (10.5, -7.5), (9.7, -10), (8.2, -11.8), (6, -13.1), (3, -13.75), (0, -13.9)),
    8: ((0, 10.3), (2, 9.9), (3.8, 8.6), (5.1, 6.9), (6.1, 4.8), (6.7, 3.0), (7.15, 1.0), (7.8, -1.2), (9.2, -3.6), (10.4, -5.8), (10.6, -7.9), (9.8, -10.1), (8.3, -11.9), (6, -13.2), (3, -13.85), (0, -14)),
    4: ((0, 9.5), (2, 9.1), (3.7, 7.8), (4.9, 6.2), (5.8, 4.3), (6.3, 2.5), (6.7, .6), (7.5, -1.6), (9.0, -3.8), (10.2, -5.8), (10.5, -7.7), (9.8, -9.8), (8.3, -11.6), (6, -12.9), (3, -13.5), (0, -13.7)),
    0: ((0, 6.0), (2, 5.6), (3.6, 4.6), (4.6, 3.3), (5.4, 1.8), (6.2, .1), (7.2, -1.9), (8.4, -3.8), (9.5, -5.7), (9.9, -7.4), (9.3, -9.3), (8.0, -10.9), (5.9, -12.1), (3, -12.75), (0, -12.95)),
    -4: ((0, 5.0), (2, 4.4), (3.6, 3.2), (4.6, 1.6), (5.6, -.4), (6.9, -2.6), (8.1, -4.7), (8.8, -6.7), (8.7, -8.5), (7.7, -10.2), (5.9, -11.5), (3, -12.3), (0, -12.5)),
    -8: ((0, 5.0), (2, 4.4), (3.6, 3.2), (4.6, 1.6), (5.5, -.4), (6.7, -2.6), (7.8, -4.7), (8.4, -6.7), (8.3, -8.5), (7.5, -10.1), (5.8, -11.4), (3, -12.2), (0, -12.4))}
NEAR, FAR = 1.9, 2.15      # 前半圈、后半圈的超椭圆：前面圆一点，后面方一点
MID = -1.5


@functools.lru_cache(None)
def rings():
    """(高度, 方位, 半径)：方位 0 是脸前，180 是脑后。"""
    az = np.radians(np.linspace(0, 180, 181))
    out = {}
    for z, q in RING.items():
        x, d = np.array(q, float).T
        out[z] = PchipInterpolator(np.arctan2(x, d - MID), np.hypot(x, d - MID))(az)
    for z in (14, 15, 16, 17, 18, 19, 20, 21, 22, 22.8, 23.2, 23.38):
        F, W, B, S = _mass(z)
        t = np.linspace(0, np.pi, 721)
        c, k = np.cos(t), np.sin(t)
        e = np.where(c > 0, NEAR, FAR)
        x, d = W * np.abs(k) ** (2 / e), S + np.where(c > 0, F - S, S - B) * np.sign(c) * np.abs(c) ** (2 / e)
        out[z] = np.interp(az, np.arctan2(x, d - MID), np.hypot(x, d - MID))
    z = np.array(sorted(out))
    zs = np.arange(-8, 23.4, .25)
    R = gaussian_filter(PchipInterpolator(z, np.array([out[k] for k in z]))(zs), (2.2, 3.0), mode="nearest")
    return zs, az, R


def _envelope(x, y, at, run):
    """曲线 y(x) 的外包：比 run(x) 陡的地方改成顺着这个坡度直着出去。画贴在太陡的地方会拉开，梢子也是从那里往外撇的。"""
    Y = np.interp(at, x, y, left=-99, right=-99)
    g = np.concatenate([[0], np.cumsum(run((at[1:] + at[:-1]) / 2) * np.diff(at))])
    return np.max(Y[:, None] - np.abs(g[:, None] - g[None]), 0)


@functools.lru_cache(None)
def sheet(kind):
    zs, az, R = rings()
    X, D = np.sin(az) * R, np.cos(az) * R + MID
    if kind == "flank":                                                              # 横着是深度，返回离正中多远
        at, run = np.linspace(-22, 14, 217), lambda d: np.where(d > -3, 1.75, 1.35)
        T = [_envelope(d[::-1], x[::-1], at, run) for x, d in zip(X, D)]
    elif kind == "nape":                                                             # 横着是离正中多远，返回往后多远
        at, run = np.linspace(0, 18, 121), lambda x: 1.15 - .8 * smooth((x - 9.2) / 1.6)
        T = [_envelope(x[::-1], -d[::-1], at, run) for x, d in ((x[90:], d[90:]) for x, d in zip(X, D))]
    else:
        at, run = np.linspace(0, 12, 97), lambda x: (1.7 if kind == "brow" else 4.5) + 0 * x
        T = [_envelope(x, d, at, run) for x, d in ((x[:91], d[:91]) for x, d in zip(X, D))]
    f = RegularGridInterpolator((zs, at), gaussian_filter(np.array(T), (1.5, 1.5), mode="nearest"))
    return lambda c, z: f(np.stack([np.clip(z, zs[0], zs[-1]), np.clip(c, at[0], at[-1])], -1))


def flank(d, z, off=0.0):
    return np.maximum(sheet("flank")(d, z) + off, .2)


def nape(x, z, off=0.0):
    return sheet("nape")(np.abs(x), z) + off


def brow(x, z, off=0.0):
    return sheet("brow")(np.abs(x), z) + off


# 胸前那两绺离正中多远处多深：从耳朵后面出来，绕过脖子搭在领子前面
LOCK_X = (3, 5, 6.5, 7.5, 8.5, 10, 12)
LOCK = {12: (-3.6, -3.6, -3.6, -3.7, -3.9, -4.8, -6), 9: (-3.4, -3.4, -3.4, -3.6, -3.9, -4.9, -6.2), 5: (-2.9, -2.9, -3.0, -3.3, -3.8, -5.0, -6.4), 3: (-1.6, -1.7, -2.1, -2.7, -3.5, -4.9, -6.4),
        0: (.3, .0, -.8, -1.6, -2.7, -4.5, -6.2), -2.5: (1.3, .9, .1, -.8, -2.0, -4.0, -6.0), -5: (2.2, 1.6, .7, -.2, -1.5, -3.6, -5.8)}


@functools.lru_cache(None)
def _lock():
    z, x, zs = np.array(sorted(LOCK), float), np.linspace(3, 12, 73), np.linspace(-5, 12, 69)
    T = PchipInterpolator(z, np.array([PchipInterpolator(LOCK_X, LOCK[k])(x) for k in z]))(zs)
    f = RegularGridInterpolator((zs, x), gaussian_filter(T, 1.5, mode="nearest"))
    return lambda a, b: f(np.stack([np.clip(b, -5, 12), np.clip(np.abs(a), 3, 12)], -1))


class Shoulder(HR.Field):
    """穿好衣服以后肩膀和领子的上沿：梢子搭在上面，不戳进去。行是深度，列是离正中多远。"""
    D = np.array([-14, -12, -10, -8, -6, -4, -2, 0, 2, 4, 6.0])
    X = np.arange(0, 17, 2.0)
    Z = np.array([[-16, -16, -17, -18, -20, -22, -24, -25, -26], [-9.4, -9.8, -10.3, -11.1, -12.5, -15.4, -17, -19, -21], [-4.0, -4.2, -4.9, -6.3, -7.0, -7.7, -9.3, -10.9, -12], [-1.3, -1.7, -2.7, -3.7, -5.1, -6.1, -6.7, -7.7, -8.6],
                  [-1.1, -1.1, -1.4, -3.1, -3.8, -4.9, -5.4, -6.1, -6.8], [-1.1, -1.1, -1.5, -2.8, -3.4, -4.4, -4.7, -5.2, -5.8], [-1.1, -1.1, -2.1, -2.9, -3.4, -4.1, -4.3, -4.8, -5.3], [-1.2, -1.3, -2.9, -3.6, -3.8, -4.3, -4.5, -4.8, -5.2],
                  [-3.6, -3.4, -4.0, -4.4, -4.6, -5.1, -5.2, -5.6, -6.0], [-7.6, -6.6, -5.3, -5.8, -5.8, -6.3, -6.7, -7.2, -7.8], [-12, -11, -9, -9, -9, -9.5, -10, -11, -12]])

    def __init__(self):
        x, d = np.linspace(-16, 16, 129), np.linspace(-14, 6, 101)
        X, D = np.meshgrid(x, d)
        f = RegularGridInterpolator((self.D, self.X), self.Z)
        Z = gaussian_filter(f(np.stack([D.ravel(), np.abs(X).ravel()], -1)).reshape(X.shape), 2)
        gd, gx = np.gradient(Z, d, x)
        n = unit(np.stack([-gx, -gd, np.ones_like(Z)], -1))
        self.f = RegularGridInterpolator((d, x), np.concatenate([Z[..., None], n], -1), bounds_error=False, fill_value=None)

    def sd(self, q):
        g = self.f(np.stack([np.clip(q[:, 1], -14, 6), np.clip(q[:, 0], -16, 16)], -1))
        n = unit(g[:, 1:])
        return (q[:, 2] - g[:, 0]) * n[:, 2], n


@functools.lru_cache(None)
def solids():
    return HR.Skull(), Shoulder()


# ---- 各层 ---------------------------------------------------------------------------------------------
def tucked(z, top, low, a, b):
    """底下那层比外罩往里收多少：高处 a，梢子那里 b。"""
    return b + (a - b) * smooth((z - low) / (top - low))


def top(z):
    """越往上越往里收：各片的上沿都藏到头顶那张底下，外轮廓由它来画。"""
    return .5 * smooth((z - 17.5) / 2.5)


def sides():
    sk, sh = solids()
    clear = ((sk, .3), (sh, .3))
    out = []
    for s, art in (("l", ART.HEAD_L), ("r", ART.HEAD_R)):
        fringe, over = art.region("fringe"), art.region("up") | art.region("back")
        out += [art.skin("up", lambda P, T: flank(P[:, 1], P[:, 2], .1 - .5 * smooth((P[:, 1] - 5.4) / 1.0) - top(P[:, 2])), rows=40, cols=34, wide=50, soft=18, under=40, above=fringe, clear=clear, cut=CUT, layer="side", key="up_" + s) | dict(name="up_" + s),
                art.skin("back", lambda P, T: 0 * P[:, 1] + FIN, rows=24, cols=20, wide=50, soft=18, clear=clear[1:], cut=dict(CUT, inset=0, line=0), layer="fin", key="back_" + s) | dict(name="back_" + s),
                art.skin("low", lambda P, T: np.maximum(flank(P[:, 1], P[:, 2], -tucked(P[:, 2], 8, -1, .6, .3)), 5.0), rows=22, cols=24, wide=40, soft=14, under=46, above=over, clear=clear, cut=CUT, layer="side", key="low_" + s) | dict(name="low_" + s)]
    return out


FIN = 3.4      # 往后翘的几个大尖立在离正中多远的地方：根部埋在背后那片里，正后面看是一条线


def back():
    sk, sh = solids()
    clear, art = ((sk, .3), (sh, .3)), ART.HEAD_B
    under_ = lambda x: -.18 * smooth((np.abs(x) - 7.2) / 1.2) * smooth((10.6 - np.abs(x)) / .8)      # 两边钻到侧面那片的后沿底下，再往外撇
    return [art.skin("up", lambda P, T: nape(P[:, 0], P[:, 2], under_(P[:, 0]) - top(P[:, 2])), rows=36, cols=40, wide=50, soft=18, clear=clear, cut=CUT, layer="back", key="up_b") | dict(name="up_b"),
            art.skin("low", lambda P, T: nape(P[:, 0], P[:, 2], -tucked(P[:, 2], 8, -1, .6, .3)), rows=24, cols=40, wide=40, soft=14, under=46, above=art.region("up"), clear=clear, cut=CUT, layer="back", key="low_b") | dict(name="low_b")]


def front():
    sk, sh = solids()
    return [ART.SIDES.skin(s, lambda P, T: _lock()(P[:, 0], P[:, 2]), rows=24, cols=10, wide=40, soft=14, clear=((sh, .35),), cut=dict(CUT, inset=0, line=0), layer="lock", key="lock_" + s) | dict(name="lock_" + s) for s in "lr"] + \
        [ART.TEMPLE.skin(s, lambda P, T: sheet("temple")(np.abs(P[:, 0]), P[:, 2]) - .16 - top(P[:, 2]), rows=26, cols=16, wide=30, soft=10, under=34, above=ART.BANGS.region("bangs"), clear=((sk, .25),), cut=dict(CUT, inset=0, line=0), layer="front", key="temple_" + s) | dict(name="temple_" + s) for s in "lr"] + \
        [ART.BANGS.skin("bangs", lambda P, T: brow(P[:, 0], P[:, 2], .22 - top(P[:, 2])), rows=34, cols=34, wide=30, soft=10, clear=((sk, .45),), cut=CUT, layer="front", key="bangs")]


RIM = ((0, 18.0), (35, 16.0), (55, 14.6), (80, 13.8), (110, 13.4), (180, 13.0))      # 头顶那张铺到多低：(方位, 高度)


def crown():
    """头顶一整张，盖住各片的上沿；下沿往里收，钻到各片底下去。"""
    e = PchipInterpolator(*zip(*RIM))
    arts = [(ART.HEAD_F, ["top"], 1.0), (ART.HEAD_L, ["up", "rear"], 1.0), (ART.HEAD_R, ["up", "rear"], 1.0), (ART.HEAD_B, ["up"], 1.0)]
    return swirl(PJ.dome(grown(.30), arts, RIM, name="crown", rows=20, cols=64, size=(1536, 512), whorl=(1.3, 1.0), hug=(grown(-1.0), 0.0, lambda a, z: smooth((e(a) + 2.4 - z) / 2.4))))


def swirl(m, flat=.56, turn=70, dark=.62):
    """头顶平的那一块四张画都是斜着擦过去的，拉成了放射的花。换掉：在坡度够的那一圈取发丝的颜色，顺着往发旋收，越近越暗，带一点旋。"""
    img = m["piece"].img
    h, w = img.shape[:2]
    q = m["v"].reshape(*m["grid"], 3)
    q[:, 0] = q[:, -1] = (q[:, 0] + q[:, -1]) / 2 * [0, 1, 1]                             # 后中的接缝两边对齐
    n = np.asarray(grown(.30).sd(m["v"])[1]).reshape(*m["grid"], 3)
    r, c = np.linspace(0, 1, n.shape[0]), np.linspace(0, 1, n.shape[1])
    V, U = np.linspace(0, 1, h), np.linspace(0, 1, w)
    side = RegularGridInterpolator((r, c), np.hypot(n[..., 0], n[..., 1]))(np.stack(np.meshgrid(V, U, indexing="ij"), -1))
    at = gaussian_filter((np.maximum.accumulate(side, 0) < flat).sum(0).astype(float), 40, mode="wrap")           # 每个方位从第几行起坡度够
    ring = np.stack([img[np.clip(at + k, 0, h - 1).astype(int), np.arange(w), :3] for k in range(2, 40, 2)]).mean(0)
    ring = ring + (gaussian_filter(ring, (60, 0), mode="wrap") - ring) * .25
    y, x = np.mgrid[0:h, 0:w]
    t = np.clip((at + 26 - y) / 26, 0, None)                                             # 0 还是画，1 以上全换
    up = np.clip((at - y) / np.maximum(at, 1), 0, 1)
    new = ring[(x + turn / 360 * w * up ** 1.5).astype(int) % w]
    img[..., :3] += (new * (1 - (1 - dark) * up ** 1.3)[..., None] - img[..., :3]) * smooth(np.clip(t, 0, 1))[..., None]
    return m


def under():
    """贴着头皮的底子：各片之间的缝里看见的是它，不是皮肤。脑后往下离开脖子，罩在衬衫领子外面，梢子之间不露白领子。"""
    sk, _ = solids()
    low = PchipInterpolator((0, 35, 55, 70, 82, 95, 108, 122, 150, 180), (15.0, 14.2, 12.6, 11.2, 10.6, 10.4, 8.6, 2.4, -3.4, -3.6))
    r = np.linspace(0, 13, 261)

    def grid(s, t):
        az = np.radians(s * 360 - 180)
        z = 21.2 + (low(np.abs(np.degrees(az))) - 21.2) * t ** .8
        go = np.stack([np.sin(az), np.cos(az), 0 * az], -1)
        P = np.stack([0 * z, 0 * z - 1.5, z], -1)[:, None] + go[:, None] * r[None, :, None]
        d = sk.sd(P.reshape(-1, 3))[0].reshape(len(z), -1) - .30
        i = np.maximum(len(r) - 1 - (d[:, ::-1] < 0).argmax(1), 1)                    # 最外面那一次穿过去的地方
        hang = PchipInterpolator((-4, -3, -2, -1, 1, 3, 5, 6.2, 8), (9.3, 8.8, 8.0, 7.1, 6.2, 5.7, 5.6, 5.4, 0))(np.clip(z, -4, 8)) * smooth((np.abs(np.degrees(az)) - 105) / 25)      # 贴着领子外面走，再往外就从侧面片和背后片之间的缺口里鼓出来
        return np.stack([0 * z, 0 * z - 1.5, z], -1) + go * np.maximum(np.where((d < 0).any(1), r[i], 0), hang)[:, None]

    def tips(P, s, t):                                                                # 下沿剪成一排尖梢
        az = s * 360 - 180
        w = np.abs(2 * np.mod((az + 5 * np.sin(np.radians(az * 2.6))) / 15, 1) - 1)
        return np.where(np.abs(az) > 112, P[:, 2] + 3.6 - 1.9 * w ** .8 - .6 * np.sin(np.radians(az * 5)) ** 2, 9.0), 0 * s + .12
    m = PJ.band(grid, [(a, ["hair"], 1.0) for a in ART.SWEPT], "under", rows=18, cols=48, size=(1280, 420), keep=tips, layer="base")
    img = m["piece"].img
    img[..., :3] = np.minimum(img[..., :3] @ PJ.LUM, .30)[..., None] * [1.0, .985, 1.12]      # 只要深浅：底层画里混着脖子的红
    return m


AHOGE = ((0, 4.6, 21.0), (-.55, 5.9, 22.8), (-1.05, 7.0, 24.6), (-.75, 7.3, 26.4), (.75, 6.7, 27.7), (2.9, 5.4, 28.05), (4.7, 4.0, 27.3), (5.6, 3.0, 26.1), (5.75, 2.5, 25.0))      # 从发旋往前上方竖起来，再往她左边弯过去


def ahoge():
    P = mesh.catmull(np.array(AHOGE, float), 60)
    flat = np.linalg.svd(P - P.mean(0), full_matrices=False)[2][2]
    face = np.cross(flat, np.gradient(P, axis=0))
    face = unit(unit(face) * .55 + flat * np.sign(flat[1]) * .85)                   # 宽面斜着：正面、侧面都有粗细
    return dict(ribbon("ahoge", P, 1.3, face, None, 0, key="ahoge", prof=(.60, .95, 1, .80, .45), curl=.8, tail=1.3, thick=.34, step=2.2), chain={"ahoge": 1.0})


# ---- 高立领 ------------------------------------------------------------------------------------------
# 战斗装风衣的领子，在头的坐标里量的。方位 0 脸前、180 脑后；上沿多高；四个高度上领子里面离中轴多远
AZ = (30, 45, 60, 75, 90, 105, 120, 135, 150, 165, 180)
RIDGE = (-9.7, -3.8, .8, 1.5, 2.4, 2.5, 2.5, 2.3, 2.1, 1.9, 1.8)
INSIDE = {2.5: (20, 18, 14.6, 12.4, 12.2, 11.3, 11.3, 12.0, 11.9, 11.8, 11.6), 1: (18, 15, 13.3, 11.8, 10.2, 10.1, 10.3, 10.4, 10.4, 10.2, 10.2), -1: (16, 13.5, 11.5, 9.2, 9.1, 8.1, 8.5, 9.5, 9.7, 9.5, 9.5),
          -3: (14, 12, 8.6, 7.4, 7.3, 7.2, 7.6, 8.3, 8.7, 8.6, 8.6), -5: (12, 9.1, 7.7, 7.1, 7.0, 7.1, 7.6, 8.1, 8.5, 8.4, 8.4)}


def ridge(v):
    return np.interp(np.degrees(np.arctan2(np.abs(v[:, 0]), v[:, 1] - MID)), AZ, RIDGE)


def collared(m):
    """头发收进立领：离领口三厘米就开始往里拢，外层在外、里层在里；往后翘的大尖不拢，压平了搁在领口上。"""
    v = m["v"].copy()
    r, az = np.hypot(v[:, 0], v[:, 1] - MID), np.degrees(np.arctan2(np.abs(v[:, 0]), v[:, 1] - MID))
    z = np.array(sorted(INSIDE))
    inside = RegularGridInterpolator((z, AZ), np.array([INSIDE[k] for k in z]))(np.stack([np.clip(v[:, 2], z[0], z[-1]), np.clip(az, AZ[0], AZ[-1])], -1))
    top_ = ridge(v)
    if m["layer"] == "fin":
        e = top_ + 1.3
        v[:, 2] = np.where(v[:, 2] < e, e - (e - v[:, 2]) * (1 - .78 * smooth((r - 8.5) / 2)), v[:, 2])
        return v
    zs, a, R = rings()
    full = RegularGridInterpolator((zs, np.degrees(a)), R)(np.stack([np.clip(v[:, 2], zs[0], zs[-1]), az], -1))
    want = inside - .55 - .3 * np.clip(full + .4 - r, 0, 2.5)
    k = smooth((top_ + 3.4 - v[:, 2]) / 3.4)
    r1 = np.where(r > want, r + (want - r) * k, r)
    v[:, 0] *= r1 / r
    v[:, 1] = MID + (v[:, 1] - MID) * r1 / r
    return v


# ---- 汇总 ---------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Style:
    shade: str = "#DCDAE3"               # 背光面，乘在贴图上：原画的黑发上下一样深，只比亮面暗一点
    under: str = "#9C98AC"               # 压在底下的地方再乘上这个
    ink: str = "#14111A"
    ramp: tuple = ("#211D28", "#3B3644", "#4A4554", "#7A7396")      # 呆毛：墨线、暗面、本色、亮部
    size: tuple = (4096, 2048)
    clip: str = WEAR.GREEN                # 发夹
    main: str = "#FDFFF3"                 # 乘在整张贴图上：原画头像比设定图偏紫一点，拉回去
    collar: bool = False                  # 穿高立领的风衣：后面和两边的头发收进领子里，翘出去的梢子搁在领口上


def shade(cards, reach=3.2):
    """每个点被别的头发压住多深：1 露在最外面。缝里、外罩底下自己暗下去。"""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    v, f = mesh.join([(m["v"], m["f"]) for m in cards if m["layer"] != "top"])      # 头顶那张和各片是接着的，不算挡
    ray = BVHTree.FromPolygons(v.tolist(), f).ray_cast
    for m in cards:
        n, dim = m["n"], np.zeros(len(m["v"]))
        t = unit(np.cross(n, [0, 0, 1.0]))
        for a, b, w in ((0, 0, .4), (.9, .5, .18), (-.9, .5, .18), (0, 1.1, .24)):
            d = unit(n + t * a + np.array([0, 0, b]))
            for i in range(len(n)):
                q = ray(Vector(m["v"][i] + n[i] * .15), Vector(d[i]), reach)[3]
                if q is not None:
                    dim[i] += w * (1 - .5 * q / reach)
        e = np.array([[g[i], g[i - 1]] for g in m["f"] for i in range(len(g))])
        for _ in range(2):
            s, c = dim.copy(), np.ones(len(dim))
            for i, j in ((0, 1), (1, 0)):
                np.add.at(s, e[:, i], dim[e[:, j]])
                np.add.at(c, e[:, i], 1)
            dim = s / c
        m["dim"] = 1 - np.clip((dim - .06) * 1.15, 0, 1)
    return cards


@functools.lru_cache(2)
def compose(st):
    sh = grown(0)
    with ThreadPoolExecutor(4) as go:
        list(go.map(lambda a: a.labels, [ART.HEAD_L, ART.HEAD_R, ART.HEAD_B, ART.BANGS, ART.SIDES, ART.HEAD_F] + ART.SWEPT))
        base, top, head, flanks, rear, tuft = [q.result() for q in [go.submit(f) for f in (under, crown, front, sides, back, ahoge)]]
    cards = [base, top] + head + flanks + rear
    for m in head + flanks + rear:                                                      # 剪下来以后和大片断开的小碎块不要
        a = m["piece"].img[..., 3]
        n, _ = label(a > .3, np.ones((3, 3)))
        a[(n > 0) & (np.bincount(n.ravel())[n] < 1500)] = 0
    if st.collar:
        for m in flanks + rear + [q for q in head if q["layer"] == "lock"]:
            m["v"] = collared(m)
    for m in cards:
        m["n"] = unit(sh.sd(m["v"])[1] * [1, 1, .55] + [0, 0, .12])                    # 明暗跟着大形走
        m["inner"] = .45 if m["name"] == "bangs" else .7
    shade(cards)
    for m in cards:
        if m["key"].startswith("low"):
            m["dim"] = .45 + .55 * m["dim"]                                         # 罩子的缺口里露出来的也是外面，不能一片黑
    base["dim"], top["dim"] = base["dim"] * .5, np.ones(len(top["v"]))
    at = LK.Atlas(st.size)
    for m in cards:
        at.add(m["key"], m["piece"].img, dict(base=.6, fin=.9).get(m["layer"], 1.0))
    at.add("ahoge", paint_tuft(st))
    return SimpleNamespace(base=base, top=top, head=head, flanks=flanks, rear=rear, tuft=tuft, atlas=at.pack())


def paint_tuft(st, w=96, h=640):
    """呆毛：平涂，靠里一道暗面，两块亮斑，几根发丝。"""
    x, y = np.linspace(0, 1, w)[None, :, None], np.linspace(0, 1, h)[:, None, None]
    ink, dark, main, light = (LK.rgb(c) for c in st.ramp)
    c = main + (dark - main) * smooth((x - .58) / .06) * np.ones_like(y)
    k = (np.exp(-((y - .30 - .05 * np.sin(x * 40)) / .055) ** 2) + .7 * np.exp(-((y - .66 - .04 * np.sin(x * 33 + 1)) / .05) ** 2)) * (x < .60) * (x > .08)
    c = c + (light - c) * k
    for a, s in ((.22, .9), (.44, .7), (.74, .8)):
        c = c + (ink - c) * (s * np.exp(-((x - a - .03 * np.sin(y * 5)) / .012) ** 2))
    return opaque(c)


# ---- 发夹 ---------------------------------------------------------------------------------------------
CLIP_AT, CLIP_HALF = (3.4, 12.8), .98      # 从左边看它在哪里：(深度, 高度)；半边长


def clip(cards):
    """夹在太阳穴前面那绺上，比头发面再朝前转一点，正面看也是方的。"""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    d, z = CLIP_AT
    c = np.array([flank(np.array([d]), np.array([z]))[0], d, z])
    e = .3
    a, b = (np.array([flank(np.array([d + i]), np.array([z + j]))[0], d + i, z + j]) for i, j in ((e, 0), (0, e)))
    n = np.cross(a - c, b - c)
    n = unit((unit(n * np.sign(n[0])) + [0, .55, 0]) * [1, 1, 0])
    up = np.array([0, 0, 1.0])                                                       # 立正：正面、侧面看都是方的
    rt = unit(np.cross(up, n))
    ray = BVHTree.FromPolygons(*(lambda v, f: (v.tolist(), f))(*mesh.join([(m["v"], m["f"]) for m in cards]))).ray_cast
    top = [(np.array(h[0]) - c) @ n for i in (-.8, 0, .8) for j in (-.8, 0, .8) for h in [ray(Vector(c + (rt * i + up * j) * CLIP_HALF + n * 4), Vector(-n), 6)] if h[0] is not None]
    o = c + n * (np.sort(top)[-3:].mean() + .02)
    (v, f), uv = WEAR.plate(o, n, up, np.array([1.08, 1.0]) * CLIP_HALF, .16)
    return Part("player_clip", H.world(v, CHIN), [q[::-1] for q in f], "player_clip", uv, .0006, "#0F3A26", bones={"Head": np.ones(len(v))})


# ---- 飘动 ---------------------------------------------------------------------------------------------
CHAINS = {"hair_c": [(0, -13.6, 9), (0, -13.6, 4), (0, -12.8, -1), (0, -12.4, -6)], "hair_bl": [(6.5, -11.8, 9), (6.6, -12, 4), (6.6, -11.3, -1), (6.6, -11, -6)], "hair_sl": [(10.6, -5.5, 9), (10.6, -5.5, 4), (9.8, -5.5, -1), (8.6, -5.5, -5)],
          "side_l": [(8.4, -3.2, 6), (8.0, -2.4, 2), (6.4, -.8, -1.5), (4.8, .8, -4.6)], "bang_l": [(7.0, 3.4, 12), (6.9, 3.0, 9), (6.6, 3.2, 6), (6.2, 3.6, 3.4)], "bang_c": [(0, 10.9, 13), (0, 10.4, 10), (0, 9.9, 6.6)]}
CHAINS = {**CHAINS, **{k[:-1] + "r": [(-x, d, z) for x, d, z in q] for k, q in CHAINS.items() if k.endswith("l")}}


def springs(ms, tuft=None, held=False):
    """每条链管附近的点，越往下跟得越多；根部归头。"""
    if tuft is not None:
        C, u = tuft["frame"].C, tuft["frame"].u
        P = np.stack([np.interp(np.linspace(.05, 1, 6), u, C[:, k]) for k in range(3)], -1)
        q = np.interp(tuft["u"], np.linspace(.05, 1, 6), np.arange(6))
        w = np.array([np.clip(q - j + (.5 if j else 0), 0, 1) for j in range(5)] + [0 * q])
        return [dict(name="ahoge", parent="Head", points=[tuple(map(float, p)) for p in H.world(P, CHIN)], w={j: w[j] - w[j + 1] for j in range(5)})]
    v = np.concatenate([m["v"] for m in ms])
    front_ = np.concatenate([np.full(len(m["v"]), m["layer"] == "front") for m in ms])
    near = {}
    for name, P in CHAINS.items():
        P = np.array(P, float)
        z = np.clip(v[:, 2], P[-1, 2], P[0, 2])
        c = np.stack([np.interp(-z, -P[:, 2], P[:, k]) for k in (0, 1)], -1)
        near[name] = np.exp(-((v[:, :2] - c) ** 2).sum(1) / (2 * 3.4 ** 2)) * np.where(name.startswith("bang"), front_ + .15, ~front_ + 1e-6) + 1e-9
    total, out = sum(near.values()), []
    for name, P in CHAINS.items():
        P = np.array(P, float)
        n = len(P) - 1
        q = np.interp(-v[:, 2], -P[:, 2], np.arange(n + 1))
        share = near[name] / total
        w = np.array([np.clip(q - j + (.5 if j else 0), 0, 1) * share for j in range(n)] + [0 * q])
        if w.max() > .05:
            if held and not name.startswith("bang"):                                 # 梢子掖在领子里：越靠近领口越不动
                w = w * np.where(np.concatenate([np.full(len(m["v"]), m["layer"] == "fin") for m in ms]), 1, smooth((v[:, 2] - ridge(v) - .5) / 5))
            out.append(dict(name=name, parent="Head", points=[tuple(map(float, p)) for p in H.world(P, CHIN)], w={j: w[j] - w[j + 1] for j in range(n)}))
    return out


# ---- 对外 ---------------------------------------------------------------------------------------------
def build(b=None, st=None):
    st = st or Style()
    c = compose(st)
    part = lambda name, ms, move=True: LK.part(name, ms, c.atlas, "player_hair", 0, st.ink, springs=springs(ms, held=st.collar) if move else [])
    m = c.tuft
    v = m["v"]
    tuft = HR.Strands("player_hair_ahoge", H.world(v, CHIN), m["f"], "player_hair", c.atlas.uv("ahoge", *m["uv"].T), .0006, st.ink, bones={"Head": np.ones(len(v))}, springs=springs([m], m), normals=HR.world_n(solid_normals(m)), thin=m["thin"])
    return [part("player_hair", [c.base], False), part("player_hair_top", [c.top], False), part("player_hair_front", c.head), part("player_hair_side", c.flanks), part("player_hair_back", c.rear), tuft, clip(c.head + c.flanks)]


def mats(texdir, st=None):
    st = st or Style()
    os.makedirs(texdir, exist_ok=True)
    return {"player_hair": Mat(st.main, st.shade, compose(st).atlas.paint(texdir + "/player_hair.png"), alpha=True, kind="hair", edge=.42, blend="cutout", under=st.under),
            "player_clip": Mat("#FFFFFF", "#A6B9CF", WEAR.paint_plate(texdir + "/player_clip.png", st.clip), kind="metal", near=.05)}
