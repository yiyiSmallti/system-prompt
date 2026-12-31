"""女主角的头发：蓬松凌乱的黑短发，刘海在两眼中间交叉，两鬓贴着脸，后面一层层往外翘的尖梢，头顶一根呆毛。

照原画里的层次铺成弯片（art_player_female.py 分的层），每张画贴在正对它的那一面：
    刘海一绺一片，用的是立绘那一层，照立绘的取景贴；左右各一片外罩（从发旋罩过耳朵上面），背后一片外罩，都贴着头发的大形，轮廓是顺的；
    背后那片底下两排带尖的；脑后往后翘的几个大尖左右各一片，立在后脑勺上；头顶一整张盖住各片的上沿；贴着头皮还有一层底子。
    搭在脸颊上的、耳朵后面垂下来的、往外翘的尖，都是一绺一绺单独做的（实心的扁带，画是从立绘里顺着那一绺拉直的）；外面再飘十根细丝。
单位厘米，坐标 (x, d, z)：x 她的左边，d 脸前，z 从下巴尖往上。

    build(b=None, st=Style()) -> [player_hair, player_hair_top, player_hair_front, player_hair_side, player_hair_back, player_hair_ahoge, player_clip]，扎起来的再加 player_hair_tail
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
import tied_player as TIED
import wear_player_female as WEAR
from cut_claude import opaque, ribbon, solid_normals
from hair import CHIN, smooth, unit
from parts import Mat, Part

INK = (.070, .060, .085)
CUT = dict(ink=INK, inset=4, line=3.5)

# 头发的大形（不算飘出去的梢），照四张头的剪影量的：高度、前缘、半宽、后缘、最宽处的深度
MASS = np.array([
    [-8, 3.0, 8.3, -11.4, -3.0], [-4, 4.7, 9.2, -12.4, -3.0], [0, 6.2, 10.3, -13.2, -3.2], [4, 8.9, 11.3, -14.1, -3.5], [8, 10.5, 11.5, -14.5, -3.8], [10, 11.1, 11.5, -14.55, -3.9], [12, 11.25, 11.3, -14.4, -4.0],
    [14, 10.85, 10.9, -14.0, -3.9], [15, 10.7, 10.6, -13.65, -3.7], [16, 10.3, 10.2, -13.1, -3.4], [17, 9.7, 9.65, -12.7, -3.1], [18, 9.0, 9.0, -12.1, -2.9], [19, 8.3, 8.25, -11.25, -2.7], [20, 7.3, 7.35, -10.2, -2.5],
    [21, 6.1, 6.15, -8.9, -2.35], [22, 4.5, 4.75, -7.3, -2.3], [22.8, 2.6, 3.1, -5.4, -2.3], [23.2, 1.1, 1.8, -4.0, -2.3], [23.4, -2.3, 0, -2.3, -2.3]])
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
PUFF = ((0, .4), (40, .4), (60, .35), (75, .45), (90, .6), (105, .65), (125, .65), (180, .55)), ((-8, .5), (-4, .6), (0, .7), (4, 1), (8, 1.1), (12, 1))      # RING 再往外鼓多少：(方位, 厘米)、(高度, 乘多少)
NEAR, FAR = 1.9, 2.15      # 前半圈、后半圈的超椭圆：前面圆一点，后面方一点
MID = -1.5


@functools.lru_cache(None)
def rings():
    """(高度, 方位, 半径)：方位 0 是脸前，180 是脑后。"""
    az = np.radians(np.linspace(0, 180, 181))
    out = {}
    for z, q in RING.items():
        x, d = np.array(q, float).T
        out[z] = PchipInterpolator(np.arctan2(x, d - MID), np.hypot(x, d - MID))(az) + np.interp(np.degrees(az), *zip(*PUFF[0])) * np.interp(z, *zip(*PUFF[1]))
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
        at, run = np.linspace(0, 18, 121), lambda x: 1.15 + 1.2 * smooth((x - 6.5) / 3)
        T = [_envelope(x[::-1], -d[::-1], at, run) for x, d in ((x[90:], d[90:]) for x, d in zip(X, D))]
    else:                                                                            # 刘海：横着是离正中多远，返回多深。立绘的镜头偏在她左前方，左边（near）能一直贴到太阳穴，右边（far）太斜，早点直着出去
        at, run = np.linspace(0, 13, 105), lambda x: (4.2 if kind == "near" else 2.3) + 0 * x
        T = [_envelope(x, d, at, run) for x, d in ((x[:91], d[:91]) for x, d in zip(X, D))]
    f = RegularGridInterpolator((zs, at), gaussian_filter(np.array(T), (1.5, 1.5), mode="nearest"))
    return lambda c, z: f(np.stack([np.clip(z, zs[0], zs[-1]), np.clip(c, at[0], at[-1])], -1))


def flank(d, z, off=0.0):
    return np.maximum(sheet("flank")(d, z) + off, .2)


def nape(x, z, off=0.0):
    return sheet("nape")(np.abs(x), z) + off


def brow(x, z, off=0.0):
    return np.where(x > 0, sheet("near")(np.abs(x), z), sheet("far")(np.abs(x), z)) + off


def cast(view, off, back=-16.0):
    """给 skin 的 depth：顺着这张画的镜头方向打到刘海那个面上，再抬 off(高度)。面陡的地方也收得住；最深到 back，画里比大形还宽的就从那里直着伸出去。"""
    a, b = view.f[0] / view.f[1], view.f[2] / view.f[1]

    def depth(P, T):
        lo, hi = np.full(len(P), back), np.full(len(P), 16.0)
        for _ in range(26):
            m = (lo + hi) / 2
            z = P[:, 2] + (m - P[:, 1]) * b
            far = m > brow(P[:, 0] + (m - P[:, 1]) * a, z, off(z))
            lo, hi = np.where(far, lo, m), np.where(far, m, hi)
        return (lo + hi) / 2
    return depth


def hull(az, z, off=0.0):
    """大形上的点，往外 off 厘米，和那里朝外的方向。方位是度：0 脸前，正的往她左边，180 脑后。"""
    zs, a, R = rings()
    g = RegularGridInterpolator((zs, np.degrees(a)), R)
    az, z = (np.array(q, float) for q in np.broadcast_arrays(az, z))

    def at(p, q):
        r = g(np.stack([np.clip(q, zs[0], zs[-1]), np.abs((p + 180) % 360 - 180)], -1))
        return np.stack([np.sin(np.radians(p)) * r, np.cos(np.radians(p)) * r + MID, q], -1)
    n = unit(np.cross(at(az, z + .3) - at(az, z - .3), at(az + 2, z) - at(az - 2, z)))
    return at(az, z) + n * np.broadcast_to(off, az.shape)[..., None], n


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
def top(z):
    """越往上越往里收：各片的上沿都藏到头顶那张底下，外轮廓由它来画。"""
    return .5 * smooth((z - 17.5) / 2.5)


def sides():
    sk, sh = solids()
    clear = ((sk, .3), (sh, .3))
    out = []
    for s, art in (("l", ART.HEAD_L), ("r", ART.HEAD_R)):
        out += [art.skin("up", lambda P, T: flank(P[:, 1], P[:, 2], .1 - .8 * smooth((P[:, 1] - .5) / 2.5) - top(P[:, 2])), rows=32, cols=34, wide=50, soft=18, under=40, above=art.region("fringe"), clear=clear, cut=CUT, layer="side", key="up_" + s) | dict(name="up_" + s),
                art.skin("back", lambda P, T: 0 * P[:, 1] + FIN, rows=24, cols=20, wide=50, soft=18, clear=clear[1:], cut=dict(CUT, inset=0, line=0), layer="fin", key="back_" + s) | dict(name="back_" + s)]
    return out


FIN = 3.4      # 往后翘的几个大尖立在离正中多远的地方：根部埋在背后那片里，正后面看是一条线


def back():
    sk, sh = solids()
    clear, art = ((sk, .3), (sh, .3)), ART.HEAD_B
    under_ = lambda x: .08 - .30 * smooth((np.abs(x) - 7.4) / 1.4)                       # 两边钻到侧面那片的后沿底下
    return [art.skin("up", lambda P, T: nape(P[:, 0], P[:, 2], under_(P[:, 0]) - top(P[:, 2])), rows=36, cols=40, wide=50, soft=18, clear=clear, cut=CUT, layer="back", key="up_b") | dict(name="up_b")]


def front():
    """刘海四片：中间一大绺、它左边一绺、右边一绺、盖过右太阳穴的一绺，画面里哪个压着哪个就谁在外面。发梢往脸那边收一点。"""
    sk, _ = solids()
    A, clear = ART.LOCKS, ((sk, .3),)
    skin = lambda k, off, rows, cols, **q: A.skin(k, cast(A.view, lambda z: off - top(z) - .45 * smooth((7.5 - z) / 3), dict(l2=1.5).get(k, -16.0)), rows=rows, cols=cols, wide=30, soft=10, pad=8, clear=clear, cut=dict(CUT, inset=0, line=0), layer="front", key="bang_" + k, **q) | dict(name="bang_" + k)
    return [skin("l2", .10, 30, 9, under=40, above=A.region("c")), skin("r1", .12, 26, 16, under=40, above=A.region("c") | A.region("r2")), skin("c", .32, 32, 18), skin("r2", .34, 34, 18)]


# ---- 一绺一绺的 ---------------------------------------------------------------------------------------
# 往外翘的尖：(从哪个方位、多高起头, 到哪个方位、多高, 梢子离开大形多远, 多宽, 用哪一绺的画)。先是立绘右边那条轮廓上的，再是左边的，最后是脑后的
FLICKS = (
    (93, 19.4, 104, 14.2, 2.4, 1.5, "cheek_c"), (97, 16.4, 111, 8.6, 3.8, 1.8, "cheek_d"), (103, 15.4, 116, 7.0, 2.6, 1.4, "cheek_a"), (112, 12.6, 117, 4.6, 2.6, 1.9, "cheek_c"), (109, 8.6, 112, -.4, 2.6, 2.0, "cheek_d"), (113, 5.6, 122, -3.0, 3.2, 2.0, "cheek_c"),
    (-80, 19.6, -84, 14.8, 4.6, 1.2, "cheek_c"), (-88, 18.6, -92, 12.8, 3.6, 1.2, "cheek_a"), (-95, 16.8, -94, 8.4, 5.8, 1.8, "cheek_d"), (-101, 14.8, -102, 6.6, 3.8, 1.4, "cheek_b"), (-111, 12.8, -114, 5.2, 2.8, 1.9, "cheek_c"), (-106, 9.2, -103, .6, 4.2, 2.2, "cheek_d"), (-112, 6.0, -120, -2.2, 3.4, 2.0, "cheek_c"),
    (127, 14.2, 135, 6.6, 2.8, 2.0, "cheek_d"), (133, 9.4, 143, 1.6, 3.1, 2.0, "cheek_c"), (126, 4.6, 132, -3.4, 3.0, 2.0, "cheek_d"), (153, 6.4, 159, -1.0, 2.2, 1.9, "cheek_c"),
    (-125, 13.6, -134, 6.0, 2.8, 1.9, "cheek_c"), (-134, 9.8, -144, 2.0, 3.1, 2.0, "cheek_d"), (-127, 4.4, -131, -3.6, 3.0, 2.0, "cheek_c"), (-154, 6.0, -162, -1.2, 2.2, 1.8, "cheek_d"))
# 贴着大形垂下来的：(哪一边, 沿途 (方位, 高度, 离大形多远), 多宽, 根部收多窄, 用哪一绺的画)。根藏在别的头发底下，或者尖着从面上起头
DROPS = (                                                                           # 右边脸颊上的四绺，左耳朵前面的一绺：梢子停在立绘里的地方
    ("r", ((66, 18.8, 0), (76, 15.0, .16), (85, 11.0, .16), (87, 7.4, .14), (83, 4.8, 0), (76, 3.2, -.2)), 2.0, .9, "cheek_d"), ("r", ((56, 18.8, 0), (67, 15.0, .22), (76, 11.3, .22), (77, 7.8, .2), (71, 5.2, .05), (62, 3.6, -.15)), 2.1, .9, "cheek_c"),
    ("r", ((46, 18.8, 0), (57, 15.0, .28), (66, 11.5, .28), (66, 8.0, .25), (58, 5.6, .1), (47, 3.9, -.1)), 2.1, .9, "cheek_b"), ("r", ((36, 18.8, 0), (46, 15.6, .34), (56, 12.0, .34), (57, 8.8, .3), (50, 6.4, .15), (41, 4.8, -.1)), 2.0, .9, "cheek_a"),
    ("r", ((24, 19.0, -.1), (34, 16.4, .02), (44, 13.6, .04), (49, 11.0, .04), (47, 8.8, 0), (41, 7.2, -.2)), 2.6, .9, "cheek_b"),      # 垫在刘海左边那片和脸颊上的几绺之间
    ("l", ((60, 16.2, -.15), (62, 13.2, .06), (63, 10.4, .1), (62, 7.4, .1), (58, 4.6, -.1), (51, 2.0, -.2), (45, .2, -.2)), 2.1, .9, "cheek_b"),
    # 盖过耳朵上沿往后走的一绺
    ("l", ((50, 18.8, 0), (58, 16.4, .2), (70, 13.9, .3), (84, 11.6, .35), (97, 9.4, .35), (107, 7.0, .25), (112, 4.8, 0), (113, 2.6, -.2)), 2.5, .9, "cheek_b"),
    ("r", ((72, 18.6, 0), (78, 16.0, .2), (86, 13.4, .3), (94, 11.0, .35), (102, 8.8, .3), (109, 6.6, .2), (113, 4.4, 0), (114, 2.4, -.2)), 2.5, .9, "cheek_b"),
    # 往后一直排到脑后，梢子往两边撇；耳朵后面那绺露全长，其余的根藏在背后那片底下。外面一排，里面一排补在缝里
    ("lr", ((107, 12.0, -.25), (111, 8.8, .12), (113, 5.4, .15), (113, 2.0, .1), (113, -1.4, .3), (110, -4.6, 1.2)), 2.8, .07, "cheek_d"),
    ("lr", ((124, 12.6, -.9), (130, 8.0, -.45), (132, 5.4, -.3), (132, 3.0, -.1), (131, -.4, .1), (128, -3.0, .5), (122, -5.2, 1.3)), 2.9, .07, "cheek_c"),
    ("lr", ((145, 12.4, -1.1), (148, 8.0, -.6), (150, 5.0, -.45), (150, 2.0, -.3), (149, -1.0, -.1), (145, -3.6, .3), (138, -5.6, 1.0)), 2.9, .07, "cheek_b"),
    ("lr", ((165, 12.0, -1.1), (166, 8.0, -.7), (167, 4.4, -.55), (167, .6, -.4), (165, -2.6, -.1), (159, -5.4, .5)), 2.9, .07, "cheek_d"),
    ("l", ((182, 12.0, -1.1), (182, 8.0, -.7), (182, 4.4, -.55), (181, .6, -.4), (178, -2.6, -.1), (172, -5.2, .4)), 2.7, .07, "cheek_a"),
    ("lr", ((119, 10.4, -1.3), (121, 7.0, -1.0), (122, 4.0, -.8), (122, 1.0, -.6), (120, -2.0, -.3), (116, -4.2, .2)), 2.8, .07, "cheek_a"), ("lr", ((138, 10.8, -1.4), (140, 7.4, -1.1), (141, 3.8, -.95), (141, .4, -.8), (138, -2.4, -.5), (133, -4.8, 0)), 2.8, .07, "cheek_d"),
    ("lr", ((156, 10.6, -1.4), (157, 7.2, -1.2), (158, 3.4, -1.05), (158, 0, -.9), (156, -2.6, -.6), (151, -4.8, -.1)), 2.8, .07, "cheek_c"), ("lr", ((174, 10.6, -1.4), (174, 7.2, -1.2), (175, 3.4, -1.05), (174, 0, -.9), (172, -2.4, -.6), (168, -4.4, -.2)), 2.8, .07, "cheek_b"))
# 离开大形往里走的，直接给位置：耳朵后面绕过脖子搭在领子上的一绺、它前面一短绺、耳朵前面贴着脸的一绺。(走线, 多宽, 朝哪边, 用哪一绺的画)
FALLS = (([(7.6, -4.9, 12.0), (8.9, -4.7, 9.6), (9.5, -4.4, 7.2), (9.2, -4.0, 4.8), (8.5, -3.2, 2.0), (7.4, -1.7, -1.0), (5.9, 1.0, -4.3)], 2.6, (.75, .6, 0), "cheek_b"),
         ([(7.4, -4.2, 10.0), (8.7, -3.8, 7.4), (8.8, -3.2, 4.6), (8.1, -2.2, 1.6), (6.9, .4, -1.6)], 1.9, (.7, .7, 0), "cheek_a"),
         ([(7.6, 1.9, 12.6), (7.9, 1.0, 10.4), (7.6, .5, 8.2), (7.2, .6, 6.0), (6.6, 1.5, 3.2)], 2.3, (1, .3, 0), "cheek_a"))
# 飘在外面的细丝：沿途 (方位, 高度, 离大形多远)
WISPS = (((58, 22.0, .1), (80, 20.6, .6), (94, 17.8, .9), (100, 14.4, 1.1), (104, 11.4, .9), (103, 9.4, .5)), ((66, 21.6, .1), (88, 19.6, .5), (102, 17.0, .8), (110, 14.4, 1.7), (114, 13.0, 2.7)),
         ((-50, 22.0, .1), (-70, 20.4, .7), (-82, 17.4, 1.2), (-88, 14, 1.5), (-90, 10.6, 1.5), (-88, 8.0, .9)), ((-60, 21.0, .1), (-80, 18.2, .7), (-90, 14.6, 1.0), (-96, 11.2, 2.1), (-98, 9.8, 3.2)),
         ((-98, 9.0, 0), (-101, 5.6, 1.2), (-104, 2.2, 1.4), (-101, -.4, .7)), ((108, 8.4, 0), (112, 5.0, 1.1), (114, 1.6, 1.4), (110, -1.4, .8)), ((150, 20.6, .1), (146, 16.8, .7), (140, 12.4, 1.1), (138, 8.6, 2.2)),
         ((-152, 20.2, .1), (-148, 16, .7), (-142, 11.6, 1.2), (-141, 8.0, 2.3)), ((-102, 3.0, 0), (-106, .2, .9), (-108, -2.6, 1.8)), ((106, 2.4, 0), (110, -.6, .9), (111, -3.2, 1.7)))


def lock(name, P, width, face, art, layer, prof=(.62, 1, 1, .92), curl=.45, tail=1.5, cap=.5, thick=.30, step=1.7, **k):
    """一条扁带，两头收尖，中间鼓。画是 ART.strip 拉直的那一绺。"""
    m = ribbon(name, P, width, face, None, 1, prof=prof, curl=curl, tail=tail, cap=cap, thick=thick, step=step, **k)
    return m | dict(xv=m["uv"], key="lock_" + art, layer=layer)


def edgeways(a, n, k):
    """往外翘的那些要在轮廓线上看见：宽面从朝外（k = 0）慢慢拧到朝着轮廓线那一侧（k = 1）。"""
    t = np.stack([-np.cos(np.radians(a)), np.sin(np.radians(a)), 0 * n[:, 0]], -1) * np.where(a > 0, 1, -1)[:, None]      # 绕着头的方向，取朝脸的那头
    return unit(n * (1 - k)[:, None] + t * k[:, None])


def rest(P):
    """梢子搭在肩膀上，不戳进去。"""
    d, n = solids()[1].sd(P)
    return P + n * np.maximum(.3 - d, 0)[:, None]


def falls():
    out, sk = [], solids()[0]
    for i, (sides_, q, w, cap, art) in enumerate(DROPS):
        a, z, o = PchipInterpolator(np.linspace(0, 1, len(q)), np.array(q, float))(np.linspace(0, 1, 40)).T
        a, z, o = (gaussian_filter(v, 2.5, mode="nearest") for v in (a, z, o))
        for e in sides_:
            P, n = hull(a if e == "l" else -a, z, o)
            out.append(lock(f"drop_{i}{e}", P if i < 6 else rest(P), w, n, art, "front" if i < 6 else "side" if q[0][0] < 119 else "back", cap=cap, tail=1.1, thick=.22 if i < 6 else .3))
    for s, e in ((1, "l"), (-1, "r")):
        for i, (q, w, face, art) in enumerate(FALLS):
            P = mesh.catmull(np.array(q, float), 40) * [s, 1, 1]
            d, n = sk.sd(P)
            P = P + n * (gaussian_filter(np.maximum(.35 - d, 0), 3) * smooth(np.linspace(0, 1, 40) / .3))[:, None]
            out.append(lock(f"fall_{i}{e}", rest(P), w, np.tile(unit(np.array(face) * [s, 1, 1]), (40, 1)), art, "side", cap=.07))
    return out


def flicks():
    out = []
    for i, (a0, z0, a1, z1, far, w, art) in enumerate(FLICKS):
        t = np.linspace(0, 1, 32)
        a = a0 + (a1 - a0) * t
        P, n = hull(a, z0 + (z1 - z0) * (1 - (1 - t) ** 1.5), -.45 + (far + .45) * t ** 1.9)
        out.append(lock(f"flick_{i}", rest(P), w * 1.3, edgeways(a, n, .8 * smooth(t / .6)), art, "side" if abs(a0) < 120 else "back", prof=(.5, 1, 1, .92), curl=.3, tail=.85, cap=.07, thick=.36))
    return out


def wisps():
    out = []
    for i, q in enumerate(WISPS):
        a, z, o = PchipInterpolator(np.linspace(0, 1, len(q)), np.array(q, float))(np.linspace(0, 1, 48)).T
        P, n = hull(a, z, o)
        out.append(lock(f"wisp_{i}", P, .15, edgeways(a, n, .6 + 0 * a), "wisp", "side" if abs(q[0][0]) < 120 else "back", prof=(.7, 1, .8), curl=.6, step=.9, fine=True))
    return out


RIM = ((0, 18.2), (35, 17.0), (55, 15.8), (80, 14.4), (110, 13.6), (180, 13.0))      # 头顶那张铺到多低：(方位, 高度)


def crown():
    """头顶一整张，盖住各片的上沿；下沿往里收，钻到各片底下去。"""
    e = PchipInterpolator(*zip(*RIM))
    arts = [(ART.LOCKS, ["c", "l2", "l3", "r1", "r2", "top"], 1.0), (ART.HEAD_L, ["up", "rear"], 1.0), (ART.HEAD_R, ["up", "rear"], 1.0), (ART.HEAD_B, ["up"], 1.0)]
    return swirl(PJ.dome(grown(.24), arts, RIM, name="crown", rows=20, cols=64, size=(1536, 512), whorl=(1.3, 1.0), hug=(grown(-1.0), 0.0, lambda a, z: smooth((e(a) + 2.4 + .7 * np.sin(np.radians(a * 14)) - z) / 2.4))))


def swirl(m, flat=.38, turn=70, dark=.8):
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
    low = PchipInterpolator((0, 35, 55, 70, 82, 95, 108, 122, 150, 180), (15.0, 14.2, 12.6, 11.2, 10.6, 10.4, 8.6, 2.4, -3.9, -4.2))
    r = np.linspace(0, 13, 261)

    def grid(s, t):
        az = np.radians(s * 360 - 180)
        z = 21.2 + (low(np.abs(np.degrees(az))) - 21.2) * t ** .8
        go = np.stack([np.sin(az), np.cos(az), 0 * az], -1)
        P = np.stack([0 * z, 0 * z - 1.5, z], -1)[:, None] + go[:, None] * r[None, :, None]
        d = sk.sd(P.reshape(-1, 3))[0].reshape(len(z), -1) - .30
        i = np.maximum(len(r) - 1 - (d[:, ::-1] < 0).argmax(1), 1)                    # 最外面那一次穿过去的地方
        hang = PchipInterpolator((-4, -3, -2, -1, 1, 3, 5, 6.2, 8), (9.3, 8.8, 8.0, 7.1, 6.2, 5.7, 5.6, 5.4, 0))(np.clip(z, -4, 8)) * smooth((np.abs(np.degrees(az)) - 105) / 25)      # 贴着领子外面走，再往外就从侧面片和背后片之间的缺口里鼓出来
        deg = np.abs(np.degrees(az))
        full = np.linalg.norm(hull(deg, np.maximum(z, 1))[0][:, :2] - [0, MID], axis=1) - 1.7 - .5 * smooth((3 - z) / 4)      # 离外面的大形一厘米半多：缝里看见的是它，不塌下去；再近就和里排那几绺互相穿
        return np.stack([0 * z, 0 * z - 1.5, z], -1) + go * np.maximum(np.maximum(np.where((d < 0).any(1), r[i], 0), hang), full * smooth((deg - 78) / 24))[:, None]

    def tips(P, s, t):                                                                # 下沿剪成一排尖梢
        az = s * 360 - 180
        w = np.abs(2 * np.mod((az + 5 * np.sin(np.radians(az * 2.6))) / 15, 1) - 1)
        return np.where(np.abs(az) > 112, P[:, 2] + 3.6 - 1.9 * w ** .8 - .6 * np.sin(np.radians(az * 5)) ** 2, 9.0), 0 * s + .12
    m = PJ.band(grid, [(a, ["hair"], 1.0) for a in ART.SWEPT], "under", rows=18, cols=48, size=(1280, 420), keep=tips, layer="base")
    img = m["piece"].img
    img[..., :3] = np.minimum(img[..., :3] @ PJ.LUM, .30)[..., None] * [1.0, .96, 1.14]      # 只要深浅：底层画里混着脖子的红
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
    shade: str = "#E6E3EC"               # 背光面，乘在贴图上：原画的黑发上下一样深，只比亮面暗一点，偏蓝
    under: str = "#C2BDCB"               # 压在底下的地方再乘上这个
    ink: str = "#14111A"
    ramp: tuple = ("#1D1926", "#36303F", "#453E4F", "#706588")      # 呆毛：墨线、暗面、本色、亮部
    size: tuple = (4096, 2048)
    clip: str = WEAR.GREEN                # 发夹
    main: str = "#FFFFFF"                 # 乘在整张贴图上
    collar: bool = False                  # 穿高立领的风衣：后面和两边的头发收进领子里，翘出去的梢子搁在领口上
    tied: bool = False                    # 在家：左耳后面低低扎一小束，见 tied_player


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
        list(go.map(lambda a: a.labels, [ART.HEAD_L, ART.HEAD_R, ART.HEAD_B, ART.LOCKS] + ART.SWEPT))
        base, top, head, flanks, rear, horn = [q.result() for q in [go.submit(f) for f in (under, crown, front, sides, back, ahoge)]]
    cards = [base, top] + head + flanks + rear
    for m in cards[2:]:                                                                 # 剪下来以后和大片断开的小碎块不要
        a = m["piece"].img[..., 3]
        n, _ = label(a > .3, np.ones((3, 3)))
        a[(n > 0) & (np.bincount(n.ravel())[n] < 1500)] = 0
    loose = falls() + flicks() + wisps()
    if st.tied:                                                                         # 往后颈垂的都拢去扎了；耳朵前面的留着，左边只留贴着脸的一绺
        loose = [m for m in loose if not (m["name"].startswith("drop_") and int(m["name"][5:-1]) >= 8) and m["name"] not in ("fall_0l", "fall_0r", "fall_1l")] + TIED.gathers(lock) + TIED.strays(lock)
    head += [m for m in loose if m["layer"] == "front"]
    flanks += [m for m in loose if m["layer"] == "side"]
    rear += [m for m in loose if m["layer"] in ("back", "gather")]
    cards = [base, top] + head + flanks + rear
    if st.collar:
        for m in flanks + rear:
            m["v"] = collared(m)
    if st.tied:
        zs, a, R = rings()
        full = RegularGridInterpolator((zs, np.degrees(a)), R)
        for m in [base] + flanks + rear:
            if m["layer"] != "gather":
                m["v"] = TIED.pulled(m, lambda q, z: full(np.stack([np.clip(z, zs[0], zs[-1]), q], -1)))
            m["swing"] = 0 if m["layer"] == "gather" else np.interp(m["v"][:, 2], (6, 12), (.3, 1)) if not m["name"].startswith("fall") else 1
    for m in cards:
        m["n"] = unit(sh.sd(m["v"])[1] * [1, 1, .55] + [0, 0, .12])                    # 明暗跟着大形走
        m["inner"] = .45 if m["layer"] == "front" else .7
    bunch = []
    if st.tied:
        bunch = TIED.tail(lock) + [TIED.band()]
        for m in bunch:
            m["n"] = m["n"] if m["layer"] == "tie" else solid_normals(m)
            m["inner"] = .5
    shade(cards + bunch)
    for m in loose + bunch:
        m["dim"] = .55 + .45 * m["dim"]                                             # 一绺一绺的在画里都画着自己的明暗，压得太暗就成了一团黑
    base["dim"], top["dim"] = base["dim"] * .5, np.ones(len(top["v"]))
    at = LK.Atlas(st.size)
    for m in cards:
        if "piece" in m:
            at.add(m["key"], m["piece"].img, dict(base=.6, fin=.9).get(m["layer"], 1.0))
    for k in ART.STRANDS:
        at.add("lock_" + k, ART.strip(k), 1.2)
    at.add("lock_wisp", opaque(np.full((64, 12, 3), LK.rgb(st.ramp[1]))), .6)
    at.add("ahoge", paint_tuft(st))
    if bunch:
        at.add("tie", TIED.paint_band(LK.rgb(TIED.GREEN)), 1.2)
    return SimpleNamespace(bunch=bunch, base=base, top=top, head=head, flanks=flanks, rear=rear, tuft=horn, atlas=at.pack())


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
CLIP_AT, CLIP_HALF = (812, 465), .98       # 它的中心在立绘里哪个像素（bangs_p.jpg 那张的坐标）；半边长


def clip(cards):
    """夹在太阳穴前面那绺上，比头发面再朝前转一点，正面看也是方的。"""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    A = ART.PORTRAIT
    p = A.base(np.array([CLIP_AT]) / ART.LOCKS.k + ART.LOCKS.at0)
    c = (p + A.f * ((cast(A, lambda z: .34 + 0 * z)(p, None) - p[:, 1]) / A.f[1])[:, None])[0]
    n = hull(np.degrees(np.arctan2(c[0], c[1] - MID))[None], c[2:])[1][0]
    n = unit(unit(n * [1, 1, 0]) + [0, .55, 0])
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


HOLD = ((-5, .75), (0, .55), (5, .25), (9, .10)), .15      # 短发自己撑得住形，梢子才飘：(高度, 跟着链走几成)；刘海只跟这么多，头歪了也不会甩进脸里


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
        w = np.array([np.clip(q - j + (.5 if j else 0), 0, 1) * share for j in range(n)] + [0 * q]) * (HOLD[1] if name.startswith("bang") else np.interp(v[:, 2], *zip(*HOLD[0])))
        if w.max() > .02:
            w = w * np.concatenate([np.broadcast_to(m.get("swing", 1.0), len(m["v"])) for m in ms])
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
    return [part("player_hair", [c.base], False), part("player_hair_top", [c.top], False), part("player_hair_front", c.head), part("player_hair_side", c.flanks), part("player_hair_back", c.rear), tuft, clip(c.head + c.flanks)] + (
        [LK.part("player_hair_tail", c.bunch, c.atlas, "player_hair", 0, st.ink, springs=TIED.chain(c.bunch))] if c.bunch else [])


def mats(texdir, st=None):
    st = st or Style()
    os.makedirs(texdir, exist_ok=True)
    return {"player_hair": Mat(st.main, st.shade, compose(st).atlas.paint(texdir + "/player_hair.png"), alpha=True, kind="hair", edge=.42, blend="cutout", under=st.under),
            "player_clip": Mat("#FFFFFF", "#A6B9CF", WEAR.paint_plate(texdir + "/player_clip.png", st.clip), kind="metal", near=.05)}
