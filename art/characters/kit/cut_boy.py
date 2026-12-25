"""男主角的头发：蓬乱的黑短发，头顶一根弯成圈的呆毛。最外层直接用原画（art_player_male），不再一束一束地捏。

    closet.outfit(cut_boy={}, ...)

从里到外：
under   贴着头皮的底层，贴 swept_* 那几张又平又服帖的画，压暗，只在发尖之间露一点
dome    蓬起来的整张外壳，左、右、后各贴 head_l / head_r / head_b，下沿照画里的发尖剪开，耳朵那里是空的
bangs   垂在额前的刘海，照立绘的 bangs 剪，离额头三厘米，风一吹会动
locks   两鬓各四根，从刘海外侧垂下来贴着太阳穴，颜色照立绘里那几根取
flicks  往外翘的尖梢，设定图侧面、背面剪影上量到的几个照原位，其余方位补齐，从哪边看轮廓都是乱的；每一根自己的一块贴图
wisps   头顶几根细飞丝；ahoge 呆毛
"""
import functools
import math
import os
from dataclasses import dataclass
from types import SimpleNamespace

import numpy as np
from scipy.interpolate import PchipInterpolator, RegularGridInterpolator
from scipy.ndimage import gaussian_filter

import art_player_male as ART
import hair as HR
import head as H
import locks as LK
import mesh
import project as PJ
import who_player_male as WHO
from cut_claude import ribbon
from hair import smooth, unit
from parts import Mat

CHIN = HR.CHIN
# 蓬起来的外壳，照设定图四个方向的剪影量的：高度、前深、半宽、后深、最宽处的深度
SHELL_BOY = np.array([
    [-6.0, 4.6, 4.6, -6.9, -2.4], [-4.0, 4.8, 4.7, -7.0, -2.4], [-2.0, 5.2, 4.8, -7.1, -2.4], [0.0, 5.8, 5.1, -7.4, -2.4], [2.0, 6.6, 5.7, -7.5, -2.3],
    [4.0, 7.5, 6.6, -7.9, -2.1], [6.0, 8.6, 7.7, -8.7, -1.9], [8.0, 9.6, 8.8, -9.8, -1.7], [10.0, 10.2, 9.6, -10.8, -1.5], [12.0, 10.4, 9.95, -11.25, -1.3],
    [14.0, 10.3, 9.9, -11.2, -1.1], [16.0, 9.8, 9.45, -10.6, -.9], [17.8, 9.0, 8.6, -9.7, -.7], [19.4, 7.9, 7.5, -8.5, -.4], [20.7, 6.7, 6.3, -7.2, 0.0],
    [21.7, 5.5, 5.0, -5.7, .4], [22.4, 4.4, 3.9, -4.3, .8], [22.85, 3.2, 2.4, -2.2, 1.2], [23.1, 2.3, 1.1, .1, 1.45], [23.18, 1.6, 0.0, 1.6, 1.6]])


@functools.lru_cache(None)
def shell():
    return HR.Shell(SHELL_BOY)


@functools.lru_cache(None)
def skull():
    return HR.Skull(WHO.FACE.face)


# ---- 贴头的两层 ---------------------------------------------------------------------------------------
def dome():
    """外壳：正面到发际线为止，两鬓、耳后、后颈照画里的发尖剪。"""
    side = [(ART.HEAD_L, ["hair"], 1.0), (ART.HEAD_R, ["hair"], 1.0), (ART.HEAD_B, ["hair"], 1.0)]
    low = ((0, 14.6), (28, 14.4), (38, 12.8), (50, 11.6), (59, 10.8), (67, 6.4), (92, 5.4), (106, 3.2), (120, 1.0), (180, .7))      # 太阳穴前面那一段交给鬓发
    whole = ((0, 0), (28, 0), (36, 12.4), (110, 12.4), (125, 7.5), (180, 7.0))      # 这条线以上不剪
    return PJ.dome(shell(), side + [(bangs_art(), ["top", "bangs"], 1.0)], low, rows=20, cols=56, size=(2048, 760), whorl=(1.2, .62), edge=(side, whole))


def under():
    side = [(ART.SWEPT_L, ["hair"], 1.0), (ART.SWEPT_R, ["hair"], 1.0), (ART.SWEPT_B, ["hair"], 1.0)]
    low = ((0, 14.4), (40, 14.0), (58, 12.0), (74, 8.6), (86, 8.6), (94, 11.2), (106, 11.2), (118, 4.5), (180, 3.0))
    return PJ.dome(shell(), side, low, name="under", rows=10, cols=40, size=(1024, 384), hug=(skull(), .20, lambda az, z: np.ones(len(z))))


# ---- 刘海 ---------------------------------------------------------------------------------------------
ROWS = PchipInterpolator(SHELL_BOY[:-1, 0], SHELL_BOY[:-1, 1:])


@functools.lru_cache(None)
def bangs_art():
    """额前的刘海：顶上到发旋前面，他左边到 64 度、右边到 51 度，下沿两侧剪成尖，停在眼睛上面。"""
    top = [(-50, 13), (-51, 17.8)] + [(a, TOP(a)) for a in np.linspace(-44, 56, 14)] + [(64, 17.8), (63, 13)]          # 立绘的头往他右边转，那一侧的画侧过去就拉开了，早点交给侧面图
    return ART.fringe(bangs=ART.SPLIT_R[::-1] + ART.TEETH_R + [tuple(q) for q in ART.px(np.array([shell().at(a, z, 0) for a, z in top]))] + ART.TEETH_L + ART.SPLIT_L)


def TOP(a):
    return 19.8 - 1.9 * (np.abs(a) / 70) ** 2


def rim(P, out=.22):
    """外壳正面有多深，浮出去 out；外壳立起来的地方改成顺着切线走。"""
    f, w, _, m = ROWS(np.clip(P[:, 2], -6, 23.1)).T
    a = np.abs(P[:, 0]) / (w + .22)
    c, e = np.minimum(a, .90), 2.2
    arc = (1 - c ** e) ** (1 / e)
    return m + (f + out - m) * (arc - np.clip(a - .90, 0, .2) * c ** (e - 1) * (1 - c ** e) ** (1 / e - 1))


def sink(P):
    """0–1：离两边和顶上的剪口多近，这一圈沉到外壳底下，看不到边。发尖那一截（十厘米以下）底下没有外壳，不沉。"""
    az = np.degrees(np.arcsin(np.clip(P[:, 0] / (ROWS(np.clip(P[:, 2], -6, 23.1))[:, 1] + .25), -1, 1)))
    return np.maximum(smooth((np.abs(az) - np.where(az < 0, 39, 50)) / 9) * smooth((P[:, 2] - 9) / 2), smooth((P[:, 2] - TOP(az) + 1.0) / .8))


def fore(P, T):
    """刘海每一点多深：浮在外壳外面两毫米。"""
    return rim(P, .22 - .50 * sink(P))


def over(P):
    """下面还有外壳的地方，刘海要浮在它外面多少。"""
    az = np.degrees(np.arctan2(np.abs(P[:, 0]), P[:, 1] + 1.3))
    return np.where((P[:, 2] > 14.2) | ((az > 44) & (P[:, 2] > 12.0)), .16 - .50 * sink(P), -9.0)


def lay(art, name, depth, wide, soft, **kw):
    """铺一束，另外记下每个像素离真正的底色多远：圈出来的剪口两边都是头发，不该描边。"""
    from scipy.ndimage import distance_transform_edt
    cut = dict(inset=0, line=0, ink=ART.INK)
    m = art.skin(name, depth, wide=wide, soft=soft, cut=cut, **kw)
    Y, lo, _ = art.rim(art.cut(name, 0, None, **cut)[2], wide, soft, 4)
    (h, w), y, x = m["piece"].img.shape[:2], int(Y[0]), max(int(lo.min()), 0)
    m["bare"] = distance_transform_edt(art.fade(art.img) > .5)[y:y + h, x:x + w]
    return m


def bangs():
    return lay(bangs_art(), "bangs", fore, 40, 26, rows=24, cols=26, clear=((skull(), .45), (shell(), over)))


# ---- 鬓发 ---------------------------------------------------------------------------------------------
@functools.lru_cache(None)
def temple():
    """头面外面四毫米有多深，(左右, 高低) 查；脸边往外继续往耳朵前面退。"""
    x, z = np.linspace(0, 11, 45), np.linspace(-2, 14, 33)
    P = np.stack([*np.meshgrid(x, [11.0], z, indexing="ij")], -1).reshape(-1, 3)
    for _ in range(40):                                                              # 从正前方往里走，碰到头面停
        P[:, 1] = np.maximum(P[:, 1] - np.maximum(skull().sd(P)[0] - .40, 0), 2.2 - 1.3 * np.maximum(P[:, 0] - 7.2, 0))
    return RegularGridInterpolator((x, z), P[:, 1].reshape(len(x), len(z)))


# 每边四根：宽、多鼓、宽面往前转多少；先从外壳里钻出来的几点（方位、高度、浮出外壳多少）；再贴着太阳穴往下的几点（离正中多远、高度）；
# 颜色照立绘里这一根取：它在刘海那张画里的走线、宽（像素）。立绘里梢子甩到脸颊上，侧面图里直着垂，两边各让一步。
LOCK = ((1.7, .20, .25, ((46, 14.6, -.9), (47, 13.0, -.15), (49, 11.5, .12)), ((6.35, 9.5), (6.15, 7.7), (5.45, 5.9)), ((765, 425), (783, 480), (810, 563), (830, 640), (833, 697), (823, 747), (800, 778)), 30),
        (2.6, .22, .25, ((53, 15.2, -.9), (55, 13.6, -.15), (56, 11.6, .22)), ((6.90, 9.2), (6.62, 7.3), (5.70, 5.0)), ((795, 420), (817, 480), (843, 563), (863, 640), (867, 713), (847, 767), (805, 808)), 40),
        (2.3, .34, .45, ((61, 15.0, -.9), (63, 13.4, -.15), (64, 11.2, .24), (65, 9.0, .18)), ((7.25, 7.2), (6.55, 5.5)), ((825, 420), (850, 480), (887, 580), (903, 647), (900, 707), (887, 747), (862, 782)), 33),
        (1.8, .42, .60, ((70, 14.6, -.9), (72, 13.0, -.1), (73, 10.6, .24), (73, 8.4, .18), (70, 6.3, .10)), (), ((850, 420), (877, 480), (907, 563), (917, 630), (923, 687), (927, 735)), 20),
        (1.8, .20, .25, ((-46, 14.6, -.9), (-47, 13.0, -.15), (-49, 11.5, .12)), ((-6.35, 9.4), (-6.10, 7.6), (-5.30, 6.0)), ((345, 540), (357, 600), (380, 733), (403, 800), (433, 843), (460, 863), (488, 869)), 30),
        (2.7, .24, .30, ((-53, 15.2, -.9), (-55, 13.6, -.15), (-56, 11.6, .22)), ((-6.95, 9.1), (-6.65, 7.2), (-5.55, 5.1)), ((315, 540), (327, 600), (357, 733), (387, 817), (427, 867), (460, 890), (493, 894)), 37),
        (2.4, .50, .80, ((-61, 15.0, -.9), (-63, 13.4, -.15), (-64, 11.2, .24), (-65, 9.0, .18)), ((-7.35, 7.3), (-6.60, 5.7)), ((288, 540), (300, 600), (333, 750), (367, 840), (400, 883), (433, 902)), 27),
        (2.1, .55, .95, ((-71, 14.6, -.9), (-73, 13.0, -.1), (-75, 10.6, .26), (-76, 8.4, .20), (-73, 6.3, .10)), (), ((272, 540), (283, 600), (310, 760), (333, 830), (357, 867), (378, 902)), 23))


def chord(Q, n):
    """过这几点的顺滑走线，按长度匀开 n 点。"""
    Q = np.asarray(Q, float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))])
    return PchipInterpolator(s / s[-1], Q)(np.linspace(0, 1, n))


def locks():
    out, sh = [], shell()
    for i, (wide, fat, front, up, low, path, w) in enumerate(LOCK):
        P = chord([sh.at(*q) for q in up] + [(x, float(temple()([[abs(x), z]])[0]) + .10, z) for x, z in low], 60)
        P = gaussian_filter(P, (3, 0), mode="nearest")
        n, (g, m) = sh.sd(P)[1], skull().sd(P)
        P = P + m * np.clip(.42 - g, 0, None)[:, None]
        k = smooth((1.6 - g) / 1.0)[:, None] * .8                                    # 贴到脸上以后宽面跟着脸走
        n = unit(n * (1 - k) + m * k + np.array([0, front, 0]) * smooth((np.linspace(0, 1, 60) - .30) / .35)[:, None])      # 稍微朝前，正面侧面都有宽度
        r = ribbon(f"lock{i}", P, wide, n, None, 1.0, prof=(.70, 1, 1, .92), curl=.52, thick=fat, tail=1.25, step=1.0, cap=.6, key=f"lock{i}")
        r["path"], r["px"] = path, w
        out.append(r)
    return out


@functools.lru_cache(None)
def strands():
    """立绘拆出来的刘海，头发以外的地方拿最近的头发颜色填满；盖在鬓发上的眼尾睫毛、眉梢也当成外面。"""
    from scipy.ndimage import binary_erosion, distance_transform_edt
    art = bangs_art()
    on = binary_erosion((art.fade(art.img) > .95) & (art.img[..., 2] - art.img[..., 0] < .15), iterations=4)      # 边上蓝的是背后打来的光，不取
    for x0, y0, x1, y1 in ART.LASHES:
        on[y0:y1, x0:x1] = False
    return art.img[..., :3][tuple(distance_transform_edt(~on, return_distances=False, return_indices=True))]


def pick(q):
    """刘海那张画上这些像素（…, 2）的颜色。"""
    from scipy.ndimage import map_coordinates
    img = strands()
    return hue(np.stack([map_coordinates(img[..., k], [q[..., 1], q[..., 0]], order=1, mode="nearest") for k in range(3)], -1), .84)


def copy(st, path, w, W=110, Hh=420):
    """顺着立绘里这一根的走线把颜色拉直取下来，两边收一道墨线。"""
    C = chord(path, Hh)
    t = unit(np.gradient(C, axis=0))
    x = (np.arange(W) + .5) / W
    c = pick(C[:, None] + np.stack([-t[:, 1], t[:, 0]], -1)[:, None] * ((.5 - x) * w * 1.15)[None, :, None])
    m = gaussian_filter(np.median(c, 1), (12, 0))[:, None]                            # 两绺之间的黑缝往这一段的本色提，不留黑块
    c = np.clip(c + np.clip(.66 - c @ [.30, .59, .11] / (m @ [.30, .59, .11]), 0, 1)[..., None] * m, 0, 1)
    edge = np.maximum(smooth((.070 - x) / .035), smooth((x - .930) / .035))[None, :, None] * smooth((np.arange(Hh) / Hh - .40) / .15)[:, None, None]
    return np.concatenate([c + (np.array(LK.rgb(st.ramp[0])) - c) * edge, np.ones((Hh, W, 1))], -1).astype(np.float32)


# ---- 翘起来的尖梢 -------------------------------------------------------------------------------------
# 剪影上量到的：方位（0 正前，90 他的左边，180 正后）、尖的高度、伸出外壳多远、从多高的地方长出来（比尖高多少）、宽、尖往上翘多少
SEEN = ((180, 18.2, 3.0, 4.6, 2.3, .45), (180, 13.0, 3.7, 6.0, 2.9, .30), (180, 9.0, 3.1, 5.6, 2.6, .15), (178, 5.9, 2.2, 4.6, 2.0, -.05), (184, 4.3, 1.4, 4.0, 1.6, -.20),
        (92, 16.8, 2.9, 4.6, 2.0, .20), (90, 12.8, 3.6, 6.2, 2.9, .30), (108, 8.4, 3.0, 5.6, 2.4, .10),
        (-90, 18.7, 3.0, 4.2, 2.0, .40), (-90, 14.2, 3.8, 6.0, 2.8, .45), (-107, 9.0, 3.3, 5.8, 2.5, .30),
        (24, 15.4, 2.8, 5.2, 1.5, .10), (-27, 14.8, 2.4, 5.0, 1.4, .10), (63, 10.0, 1.9, 5.6, 1.7, -.05), (-64, 9.8, 1.9, 5.6, 1.7, -.05))
# 其余方位：(从哪到哪, 几根, 尖的高度, 伸出多远, 长, 宽, 翘)
FILL = ((46, 314, 6, 17.4, 1.7, 5.0, 2.3, .15), (66, 294, 8, 13.4, 2.4, 6.2, 2.8, .25), (112, 248, 6, 9.6, 2.1, 5.8, 2.5, .15), (118, 242, 6, 6.2, 1.5, 5.0, 2.1, -.10))
# 不翘的几绺。前四根盖住刘海和外壳的接缝，停在耳朵上面；后面是后颈长短不齐的碎发
DOWN = ((70, 11.2, .45, 9.6, 2.8, .1), (60, 11.6, .50, 9.0, 2.4, .2), (-70, 11.0, .45, 9.8, 2.8, .1), (-60, 11.4, .50, 9.2, 2.4, .2),
        (124, 2.0, .60, 4.6, 1.5, .1), (136, 1.0, .40, 4.8, 1.4, 0), (149, 1.7, .70, 4.4, 1.3, .1), (162, .7, .45, 5.0, 1.5, 0), (174, 1.5, .60, 4.6, 1.2, .1),
        (-173, .6, .40, 5.0, 1.4, 0), (-160, 1.4, .65, 4.4, 1.3, .1), (-147, .8, .45, 5.0, 1.5, 0), (-134, 1.8, .55, 4.6, 1.4, 0), (-122, 2.4, .60, 4.4, 1.5, .1),
        (113, 4.0, 1.0, 5.0, 1.6, 0), (117, 2.7, 1.2, 5.0, 1.6, -.1),
        (-106, 5.2, 2.6, 5.4, 2.1, -.05), (-110, 3.3, 1.9, 5.2, 2.0, -.1), (-115, 1.8, 1.4, 5.2, 1.9, -.1), (-124, .3, .9, 5.0, 1.7, -.1), (-81, 7.7, .32, 5.8, 2.1, 0), (-107, 6.8, .30, 6.2, 2.8, 0),
        (-107, 4.3, 1.9, 5.2, 2.4, -.05), (-112, 2.5, 1.2, 5.2, 2.4, -.1), (-119, 1.0, .8, 5.0, 2.1, -.1))      # 最后九绺：立绘左下角从耳朵上面到脖子那一片


def table():
    g, out = np.random.default_rng(11), [list(q) for q in SEEN]
    for a0, a1, n, z, ext, long, wide, hook in FILL:
        for i in range(n):
            az = a0 + (a1 - a0) * (i + .5) / n + g.uniform(-.28, .28) * (a1 - a0) / n
            q = [(az + 180) % 360 - 180, z + g.uniform(-1.3, 1.3), ext * g.uniform(.72, 1.18), long * g.uniform(.85, 1.2), wide * g.uniform(.8, 1.15), hook + g.uniform(-.25, .3)]
            if min(math.hypot(((q[0] - s[0] + 180) % 360 - 180) * .17, q[1] - s[1]) for s in SEEN) > 2.2:
                out.append(q)
    out += [[a + (5 if i % 2 else -5), z - 1.1, ext * .80, long * .9, wide * .45, hook * .5] for i, (a, z, ext, long, wide, hook) in enumerate(out) if z < 17]      # 每根大的旁边跟一根细的
    return out + [list(q) for q in DOWN]


def flicks():
    g, sh, out = np.random.default_rng(5), shell(), []
    rows = table()
    for i, (az, z, ext, long, wide, hook) in enumerate(rows):
        down = i >= len(rows) - len(DOWN)
        turn = g.uniform(7, 17) * (1 if g.random() < .5 else -1) * (.35 if i < len(SEEN) or down else 1)
        step = ((0, 1.0, -1.0), (.24, .74, -.60), (.46, .48, -.02), (.68, .22, .27 * ext + .04), (.86, .06, .63 * ext), (1.0, 0, ext))
        P = [sh.at(az + turn * a, min(z + long * h, 22.6), o) for a, h, o in step]
        P[-1][2] += hook
        P = PchipInterpolator([0, .24, .48, .70, .87, 1], np.array(P))(np.linspace(0, 1, 60))
        n = sh.sd(P)[1]
        t = unit(np.gradient(P, axis=0))
        n = unit(n - t * (n * t).sum(1, keepdims=True))
        out.append(ribbon(f"flick{i}", P, wide * (1 if down else .88), n, None, 1.0, prof=(.55, .95, 1), curl=.46, thick=.26 if down else .58, tail=.82, step=1.25, cap=.4, key=f"flick{i}"))
    return out


def wisps():
    """头顶那几根细飞丝：从发旋出来，离外壳几毫米顺着轮廓往下，梢上才离开一点。"""
    g, sh, out = np.random.default_rng(8), shell(), []
    for i, (az, z, up) in enumerate(((34, 15.4, .7), (-30, 16.6, .8), (76, 14.8, .7), (-72, 13.6, .8), (128, 15.6, .8), (-122, 16.6, .8))):
        s = np.linspace(0, 1, 40)
        P = np.array([sh.at(az * (.55 + .45 * a ** .7) + 5 * a * (-1) ** i, 22.6 + (z - 22.6) * a ** 1.4, .04 + up * math.sin(math.pi * min(a * .92, 1)) + .16 * a) for a in s])
        n = unit(np.cross(np.gradient(P, axis=0), [0, 0, 1.0]) + 1e-6)
        out.append(ribbon(f"wisp{i}", P, g.uniform(.14, .20), n, None, 1.0, fine=True, key=f"wisp{i}", prof=(.5, 1, .9, .6), curl=.8, tail=1.3, thick=.9, step=2.6))
    return out


# 呆毛的走线：设定图侧面给深度和高度，背面给左右
AHOGE = np.array([(-.75, 2.6, 21.6), (-.95, 3.5, 22.8), (-1.3, 4.6, 24.0), (-1.45, 5.2, 25.2), (-1.2, 5.05, 26.3), (-.35, 4.3, 27.3), (.85, 2.9, 28.05), (2.1, 1.2, 28.35), (3.2, -.5, 28.1), (4.05, -1.7, 27.45), (4.6, -2.45, 26.6), (4.7, -2.6, 25.8)])


def ahoge():
    P = mesh.catmull(AHOGE[0] + (AHOGE - AHOGE[0]) * .88, 200)                          # 立绘里的呆毛比设定图短四分之一，取中间
    flat = np.linalg.svd(P - P.mean(0), full_matrices=False)[2][2]                       # 圈所在的平面；宽的那面朝圈外
    face = np.cross(flat, np.gradient(P, axis=0))
    face *= np.sign(face[len(P) // 2, 2])
    face = unit(unit(face) + flat * .55)                                              # 斜过来一点，正面侧面看都有宽度
    return ribbon("ahoge", P, 1.75, face, None, 1.0, prof=(.42, .80, .92, .74, .46, .20), curl=.80, thick=.95, tail=1.1, step=1.5, key="ahoge", cap=.8)


# ---- 贴图、汇总 ---------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Style:
    ramp: tuple = ("#121018", "#24222D", "#302E3A", "#3B3945", "#4E4B59", "#7F7A9C")      # 墨线、最深、暗、本色、亮、高光，从重画的头上取的
    shade: str = "#D2CEDF"               # 背光面，乘在贴图上
    under: str = "#7E7A92"               # 压在底下的地方再乘上这个
    ink_w: float = 0.0008
    size: tuple = (4096, 2048)

    @property
    def ink(self):
        return self.ramp[0]


def paint(st, seed, w, h, glow, fine=False):
    """一根尖梢自己的一块图：两边收墨线，里面几条粗细不一的发丝线，一段冷色高光；每根的种子不同，没有两根一样。"""
    g = np.random.default_rng(100 + seed)
    ink, deep, dim, main, lit, hi = (LK.rgb(c) for c in st.ramp)
    y, x = np.mgrid[0:h, 0:w]
    x, y = (x + .5) / w, (y + .5) / h
    c = main + (dim - main) * smooth((.55 - x) / .5)[..., None] * .8 + (lit - main) * (smooth((x - .52) / .3) * smooth((.98 - x) / .25))[..., None] * .55
    if glow:
        a = .30 + .12 * g.random()
        for j in range(5):
            x0, dy = g.uniform(.2, .85), g.uniform(-.05, .05)
            c = c + (hi - c) * (np.exp(-((x - x0) / .055) ** 2) * smooth((y - a - dy + .10) / .04) * smooth((a + dy + .07 - y) / .10))[..., None] * .75
    for j in range(2 if fine else 9):
        x0, x1, y0, y1 = g.uniform(.10, .92), g.uniform(.30, .72), g.uniform(-.2, .45), g.uniform(.55, 1.15)
        at = x0 + (x1 - x0) * y ** 1.3
        k = np.exp(-((x - at) / (g.uniform(.010, .026))) ** 2) * smooth((y - y0) / .12) * smooth((y1 - y) / .25)
        c = c + ((ink if j % 3 else deep) - c) * k[..., None] * g.uniform(.55, .95)
    edge = np.maximum(smooth((.075 - x) / .035), smooth((x - .925) / .035)) * (1 if fine or seed >= 300 else smooth((y - .44) / .16))      # 从外壳里钻出来的地方不描边
    c = c + (ink - c) * edge[..., None]
    return np.concatenate([np.clip(c, 0, 1), np.ones((h, w, 1))], -1).astype(np.float32)


def bleed(img, ink, bare, top=.30):
    """刘海的剪边收拾干净：细得只剩一两个像素的碎线、断开的小块去掉；靠边五个像素改用里面的颜色，立绘的底色、亮边、断断续续的旧墨线都不留；
    再沿着剪边匀匀地描一道细墨线；圈出来的剪口（外面挨着的不是底色，bare 是离底色多远）和最上面 top 那么多贴着外壳，不描。"""
    from scipy.ndimage import binary_dilation, binary_erosion, binary_opening, distance_transform_edt, gaussian_filter, label
    ball = np.hypot(*np.mgrid[-2:3, -2:3]) < 2.3
    on = img[..., 3] > .5
    keep = binary_dilation(binary_opening(on, ball), ball) & on
    lab, _ = label(keep, np.ones((3, 3)))
    size = np.bincount(lab.ravel())
    keep &= size[lab] > .03 * size[1:].max()
    a = np.where(gaussian_filter(keep.astype(np.float32), .8) > .35, img[..., 3], 0)
    j = distance_transform_edt(~binary_erosion(keep, iterations=5), return_distances=False, return_indices=True)
    c = img[..., :3][tuple(j)]
    y = np.linspace(0, 1, len(img))[:, None]
    d, near = distance_transform_edt(a > .5, return_indices=True)
    k = smooth((3.4 - d) / 1.8) * smooth((y - top) / .15) * gaussian_filter((bare[tuple(near)] < 4).astype(np.float32), 1.0) * .85
    return np.concatenate([c + (np.array(LK.rgb(ink)) - c) * k[..., None], a[..., None]], -1).astype(np.float32)


def hue(img, k, violet=0.0):
    """立绘偏蓝紫、设定图偏灰，两边各让一步：k 是彩度乘多少，violet 是亮的地方往紫里带几成。"""
    c = img[..., :3]
    L = (c @ [.30, .59, .11])[..., None]
    c = L + (c - L) * k
    c = c + (L * np.array([1.0, .945, 1.29]) - c) * smooth((L - .26) / .25) * violet
    return np.concatenate([np.clip(c, 0, 1), img[..., 3:]], -1).astype(np.float32)


def lift(st, out, tips):
    """尖梢根部那一截从外壳上取色、取朝向，正着看和外壳融在一起；往外走再换成自己的图、自己的朝向。返回每根的图。"""
    from scipy.ndimage import zoom
    from scipy.spatial import cKDTree
    img = out["piece"].img[..., :3]
    h, w = img.shape[:2]
    a, b = out["grid"]
    fine = lambda A, k: np.stack([zoom(A.reshape(a, b, -1)[..., j], (h // k / a, w // k / b), order=1, grid_mode=False) for j in range(3)], -1)
    P, N = fine(out["v"], 1), fine(out["n"], 1)
    tree = cKDTree(P.reshape(-1, 3), balanced_tree=False, compact_nodes=False)
    imgs, W, Hh = [], 84, 300
    for i, m in enumerate(tips):
        L, R = np.vstack([m["v"][1:-1:4], m["v"][-1:]]), np.vstack([m["v"][3:-1:4], m["v"][-1:]])
        v = np.append(m["uv"][1:-1:4, 1], 1)
        y, x = (np.arange(Hh) + .5) / Hh, (np.arange(W) + .5) / W
        at = lambda A: np.stack([np.interp(y, v, A[:, k]) for k in range(3)], -1)[:, None]
        q = at(L) + (at(R) - at(L)) * x[None, :, None]
        j = tree.query(q.reshape(-1, 3), workers=-1)[1]
        lock = "path" in m
        own = copy(st, m["path"], m["px"], W, Hh) if lock else paint(st, i, W, Hh, False)
        k = smooth((y - (.26 if lock else .40)) / (.28 if lock else .38))[:, None, None]
        root = pick(ART.px(q)) if lock and abs(m["v"][0, 0]) < 8.0 else img.reshape(-1, 3)[j].reshape(Hh, W, 3)      # 里侧三根的根接着刘海那张画，外侧一根接外壳
        own[..., :3] = root * (1 - k) + own[..., :3] * k
        imgs.append(own)
        m["n"], m["thin"] = N.reshape(-1, 3)[tree.query(m["v"])[1]], np.asarray(m["thin"]) * smooth((m["uv"][:, 1] - (.36 if lock else .44)) / .22)
    return imgs


@functools.lru_cache(2)
def compose(st):
    sh = shell()
    out, low, fringe, tips, fly, curl = dome(), under(), bangs(), flicks() + locks(), wisps(), ahoge()
    for m in (out, low):
        a, b = m["grid"]                                                              # 脑后正中那条缝，左右两列点对齐
        q = m["v"].reshape(a, b, 3)
        q[:, 0] = q[:, -1] = (q[:, 0] + q[:, -1]) / 2
        m["v"] = q.reshape(-1, 3)
        m["n"], m["inner"] = LK.face_out(sh, m, 0), 1.0
    fringe["n"], fringe["inner"], fringe["dim"] = sh.sd(fringe["v"])[1], 1.0, np.ones(len(fringe["v"]))
    fringe["piece"].img = hue(bleed(fringe["piece"].img, st.ramp[0], fringe["bare"]), .84)
    out["piece"].img = hue(out["piece"].img, 1, .30)
    LK.bury([out], [(fringe["v"], fringe["f"])])
    az = np.degrees(np.arctan2(np.abs(out["v"][:, 0]), out["v"][:, 1] + 1.3))
    out["dim"] = np.maximum(out["dim"], np.maximum(smooth((out["v"][:, 2] - 16.5) / 2.5), smooth((az - 42) / 8)))      # 和刘海接缝的地方两边一样亮
    low["dim"] = np.full(len(low["v"]), .25)
    at = LK.Atlas(st.size)
    at.add(out["key"], out["piece"].img).add(low["key"], low["piece"].img, .7).add(fringe["key"], fringe["piece"].img, 1.15)
    for m, q in zip(tips, lift(st, out, tips)):
        at.add(m["key"], q)
    for i, m in enumerate(fly):
        at.add(m["key"], paint(st, 300 + i, 20, 260, False, True))
    at.add(curl["key"], paint(st, 500, 120, 760, True))
    return SimpleNamespace(shell=sh, dome=out, under=low, bangs=fringe, tips=tips, wisps=fly, ahoge=curl, atlas=at.pack())


# ---- 飘动 ---------------------------------------------------------------------------------------------
def _chain(name, P, q, share):
    """P 是从根到梢的几个点，q 是每个顶点走到第几节，share 是跟着这条链动几成。"""
    n = len(P) - 1
    w = np.zeros((n + 1, len(q)))
    w[:n] = [np.clip(q - j + (.5 if j else 0), 0, 1) * share for j in range(n)]
    return dict(name=name, parent="Head", points=[tuple(map(float, p)) for p in H.world(np.array(P), CHIN)], w={j: w[j] - w[j + 1] for j in range(n)})


def swing(m):
    """刘海三条链：左、中、右。短刘海跟着头走，只有下半截的尖微微动，所以链短、只占四成。"""
    x, z = m["v"][:, 0], m["v"][:, 2]
    at = dict(bang_r=-5.6, bang_c=.2, bang_l=5.8)
    w = {k: np.exp(-((x - a) / 2.6) ** 2) + 1e-9 for k, a in at.items()}
    total, zs = sum(w.values()) / .4, (12.4, 10.6, 8.8, 7.0)
    return [_chain(k, [shell().front(a, h, .2) for h in zs], np.interp(-z, [-h for h in zs], range(4)), w[k] / total) for k, a in at.items()]


# ---- 对外 ---------------------------------------------------------------------------------------------
def build(b=None, st=None):
    st = st or Style()
    c = compose(st)

    def bulk(name, ms, ink, springs=()):
        v, f = mesh.join([(m["v"], m["f"]) for m in ms])
        n = unit(HR.vertex_normals(v, f) * .45 + unit(np.stack([v[:, 0], v[:, 1] + 1.5, v[:, 2] - 9], -1)) * .55)      # 自己的形和头各一半，明暗不碎
        k = np.concatenate([smooth((m["uv"][:, 1] - .45) / .35) if "n" in m else np.ones(len(m["v"])) for m in ms])[:, None]
        n = unit(n * k + np.concatenate([m.get("n", np.zeros((len(m["v"]), 3))) for m in ms]) * (1 - k))
        return HR.Strands(name, H.world(v, CHIN), f, "boy_hair", np.concatenate([c.atlas.uv(m["key"], *m["uv"].T) for m in ms]), ink, st.ink, bones={"Head": np.ones(len(v))}, springs=list(springs),
                          normals=HR.world_n(n), thin=np.concatenate([m["thin"] for m in ms]))
    C, u = c.ahoge["frame"].C, c.ahoge["frame"].u
    s = np.linspace(.04, 1, 6)
    curl = _chain("ahoge", np.stack([np.interp(s, u, C[:, k]) for k in range(3)], -1), np.interp(c.ahoge["u"], s, range(6)), 1.0)
    return [LK.part("boy_hair", [c.under, c.dome], c.atlas, "boy_hair", 0, st.ink), LK.part("boy_hair_bangs", [c.bangs], c.atlas, "boy_hair", 0, st.ink, springs=swing(c.bangs)),
            bulk("boy_hair_flick", c.tips + c.wisps, st.ink_w), bulk("boy_hair_ahoge", [c.ahoge], st.ink_w, [curl])]


def mats(texdir, st=None):
    st = st or Style()
    os.makedirs(texdir, exist_ok=True)
    return {"boy_hair": Mat("#FFFFFF", st.shade, compose(st).atlas.paint(texdir + "/boy_hair.png"), alpha=True, kind="hair", edge=.42, blend="cutout", under=st.under)}
