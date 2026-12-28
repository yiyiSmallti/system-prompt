"""ChatGPT 的白长发：刘海和两边鬓发、从头顶顺到臀部的一大片、两侧到小腿的大波浪、胸前左右各一绺、耳朵边上往外翘的几缕、头顶弯弯的呆毛。

头发是原画里一层层拆出来的弯片（art_chatgpt.py）。头顶到后脑勺是一整张底帽；从底帽里面开始左右各一圈，从背后正中绕过外侧、前沿再折回里面，一直到小腿；底帽和这两圈取的是同一组画，
同一个地方颜色一样，接缝看不出来。背后正中那片和两侧的之间空着，露出袖子和裙子，翅膀从这里出来。外轮廓上一片片立着的卷，边就是画里的外轮廓。单位厘米，坐标 (x, d, z)。

    build(b=None, st=Style()) -> [chatgpt_hair, chatgpt_hair_front, chatgpt_hair_long, chatgpt_hair_wisp]
    mats(texdir, st=Style()) -> {"chatgpt_hair": Mat}
"""
import concurrent.futures as cf
import contextlib
import functools
import math
import os
from dataclasses import dataclass
from types import SimpleNamespace

import numpy as np
from scipy.interpolate import PchipInterpolator, RegularGridInterpolator
from scipy.ndimage import binary_closing, binary_dilation, distance_transform_edt, gaussian_filter, gaussian_filter1d, zoom

import art_chatgpt as ART
import hair as HR
import head as H
import locks as LK
import mesh
import project as PJ
from cut_claude import Cover, opaque, ribbon, solid_normals
from hair import CHIN, smooth, unit
from parts import Mat

# 头壳，照设定图四面的剪影量的：高度、前缘、半宽、后缘、最宽处的深度。从后脑勺一路斜着往外放，不贴脖子
CROWN = np.array([
    [-9, 3.0, 17.0, -21.6, -7.0], [-6, 4.4, 15.6, -21.2, -6.0], [-3, 5.6, 14.0, -19.8, -4.9], [0, 7.2, 12.6, -18.0, -3.8], [3, 8.8, 11.7, -16.9, -2.9], [6, 9.9, 11.2, -16.1, -2.3],
    [8, 10.4, 11.1, -15.5, -2.0], [10, 10.7, 10.9, -14.9, -1.8], [12, 10.7, 10.6, -14.4, -1.6], [14, 10.5, 10.2, -13.9, -1.5], [16, 9.9, 9.7, -13.2, -1.5], [17.8, 9.0, 9.1, -12.4, -1.5],
    [19.3, 7.9, 8.3, -11.3, -1.5], [20.6, 6.6, 7.3, -10.1, -1.5], [21.7, 5.2, 6.2, -8.7, -1.55], [22.6, 3.6, 4.9, -7.2, -1.7], [23.3, 1.9, 3.4, -5.5, -1.8], [23.75, .3, 1.8, -3.7, -1.9], [23.95, -1.9, 0, -1.9, -1.9]])
DOME = CROWN.copy()                      # 底帽：前面压在刘海底下
DOME[:, 1] -= np.interp(CROWN[:, 0], (20.6, 22.6), (1.0, .1))
# 长发外层的大形，只管法线（明暗）：高度、前缘、半宽、后缘、弧心深度
HULL = np.array([[-104, -4, 13, -15, -12], [-92, 0, 22, -19, -13], [-80, 3, 29, -23, -14], [-68, 3, 31, -27, -15], [-56, 3, 34, -29, -15], [-44, 3, 33.5, -29.5, -14], [-32, 3, 31, -28.5, -13], [-20, 3, 26.5, -26, -12], [-12, 3, 23.5, -23.5, -10]])

# ---- 头顶、刘海、鬓发 ----------------------------------------------------------------------------------
LOW = ((0, 15.6), (25, 15.0), (45, 13.0), (60, 11.2), (75, 9.8), (90, 9.2), (105, 8.4), (120, 6.0), (135, 3.2), (155, 1.0), (180, .4))      # 底帽铺到多低：方位（0 正前方）、高度
# 脸旁两大束的弧面：高度、靠脸那条边多深、外缘多深；外缘一直到尖耳朵的根
SIDE = np.array([[-8, 5.2, 3.0], [-4, 5.0, 1.6], [0, 5.0, .4], [4, 4.8, -.7], [6, 4.6, -1.2], [8, 4.8, -1.6], [10, 5.6, -1.8], [12, 6.2, -1.7], [14, 6.6, -1.4], [16, 7.0, -.9], [18, 7.2, -.1], [20, 6.4, .9], [21.4, 5.4, 1.5], [22.4, 4.4, 1.7], [23.4, 2.8, 1.4]])
TUCK = ((5, 7, 9, 11, 13), (.8, .5, .1, -.2, 0))      # 刘海中间比头发的大形往里收多少：梢子弯回鼻梁前面
# 立绘里歪着头，头发照样往下垂，落到头上两边就都往一边斜；扶正以后两条边在哪（照设定图正面量的）：高度、靠脸那条边、外缘
STAND = dict(r=np.array([[-6, 5.6, 8.2], [-4, 5.0, 8.5], [-2, 4.8, 8.9], [0, 4.7, 9.3], [2, 4.8, 9.5], [4, 5.2, 9.6], [6, 5.8, 9.7], [8, 6.0, 9.7], [10, 5.9, 9.7], [12, 5.7, 9.5], [14, 5.4, 9.1], [16, 4.9, 8.3]]),
             l=np.array([[-6, 5.7, 8.2], [-4, 5.1, 8.4], [-2, 4.8, 8.7], [0, 4.8, 9.0], [2, 5.1, 9.3], [4, 5.4, 9.6], [6, 5.8, 9.8], [8, 5.9, 9.9], [10, 5.8, 9.9], [12, 5.6, 9.8], [14, 5.3, 9.5], [16, 4.8, 8.9]]))


@contextlib.contextmanager
def violet():
    """工具包自己剪出来的边补的是橙发的墨线，这里换成紫的。"""
    old, PJ.INK = PJ.INK, ART.INK
    try:
        yield
    finally:
        PJ.INK = old


def swoop(side):
    """脸旁一大束多深：从外缘往前绕四分之一圈到靠脸那条边。"""
    f = PchipInterpolator(SIDE[:, 0], SIDE[:, 1:])

    def depth(P, T):
        t, (a, b) = T if side > 0 else 1 - T, f(np.clip(P[:, 2], SIDE[0, 0], SIDE[-1, 0])).T
        return b + (a - b) * (1 - t ** 1.7)
    return depth


def upright(side):
    """每个高度上两条边各挪到 STAND 的位置，中间按比例；头顶不动。"""
    S = STAND["l" if side > 0 else "r"]

    def bend(G, T):
        x, z = np.abs(G[..., 0]), G[..., 2]
        a, b = (0, -1) if side > 0 else (-1, 0)
        edge = [np.interp(z, *(gaussian_filter1d(q[np.argsort(z[:, j])], 6, mode="nearest") for q in (z[:, j], x[:, j]))) for j in (a, b)]
        w, to = edge[1] - edge[0], [np.interp(z, S[:, 0], S[:, i]) for i in (1, 2)]
        k, half = np.clip((x - edge[0]) / np.maximum(w, 1), 0, 1), np.minimum(to[1] - to[0], 1.12 * w) / 2      # 梢子越往下越细，不拉宽
        go = ((to[0] + to[1]) / 2 - half - edge[0]) * (1 - k) + ((to[0] + to[1]) / 2 + half - edge[1]) * k
        return np.stack([np.sign(G[..., 0]) * (x + go * smooth((18.5 - z) / 4)), G[..., 1], z], -1)
    return bend


def soften(m, hi, lo, ink=(.62, .56, .82)):
    """梢子叠在衣服上的那一段，剪口的墨线提淡：hi 往上不动，到 lo 全换成画里碎发线条的淡紫，几层叠着也不毛。"""
    a, (G, p) = m["piece"].img, m["grid"]
    y = p[..., 1].mean(1)
    z = np.interp(np.linspace(0, 1, len(a)), y[np.argsort(y)], G[..., 2].mean(1)[np.argsort(y)])
    k = smooth((hi - z) / max(hi - lo, .1))[:, None] * (distance_transform_edt(a[..., 3] > .5) < 6)
    a[..., :3] += (np.maximum(a[..., :3], ink) - a[..., :3]) * k[..., None]


def front(sk, base):
    """正面：刘海一整片，两边的鬓发各一片压在外面，外缘往里卷，接到底帽上。"""
    top, ink = Cover(base), dict(inset=0, line=2.2, ink=ART.SOFT)
    L, R = (ART.SIDES.skin("side_" + s, swoop(k), rows=34, cols=14, bend=upright(k), cut=ink, clear=((top, .35), (sk, lambda G: np.interp(G[:, 2], (3, 7), (.35, .75)))), wide=40, soft=24) for s, k in (("l", 1), ("r", -1)))
    for m, k in ((L, 1), (R, -1)):                                                    # 外缘的轮廓线在侧面是斜着贴的，会拉成一条粗黑线：淡一点
        a = m["piece"].img
        out = distance_transform_edt(a[..., 3] > .5) < 9
        out &= (np.cumsum(a[..., 3][:, ::k] > .5, 1)[:, ::k] > .5 * (a[..., 3] > .5).sum(1)[:, None])
        a[..., :3] = np.where(out[..., None], np.maximum(a[..., :3], (.64, .59, .85)), a[..., :3])
    rim = [e[np.argsort(e[:, 2])] for e in (PJ.brim(L, 0)[1], PJ.brim(R, 1)[1])]      # 靠脸那条边：刘海到这里往后折，钻到底下

    def edge(P):
        x0, d0 = (np.where(P[..., 0] > 0, *(np.interp(P[..., 2], e[:, 2], np.abs(e[:, k])) for e in rim)) for k in (0, 1))
        return np.maximum(x0, .5), d0 - .6

    def fringe(P, T):
        x, (x0, d0), f = np.abs(P[:, 0]), edge(P), np.interp(P[:, 2], CROWN[:, 0], CROWN[:, 1]) - np.interp(P[:, 2], *TUCK)
        return np.where(x < x0, d0 + (np.maximum(f, d0) - d0) * (1 - (x / x0) ** 1.6), d0 - np.clip(x - x0, 0, 1) * 1.6)

    def fold(G, T):
        x, x0 = np.abs(G[..., 0]), edge(G)[0]
        return np.stack([np.sign(G[..., 0]) * np.minimum(x, x0 + (x - x0) * .15), G[..., 1], G[..., 2]], -1)
    lock = ART.SIDES.region("side_l") | ART.SIDES.region("side_r")
    hid = binary_dilation(lock, iterations=24) & (distance_transform_edt(binary_closing(lock | ART.BANGS.region("bangs"), iterations=10)) > 20)      # 两张画之间差的那一线也垫上
    hid &= np.indices(hid.shape)[0] < 690                                             # 太阳穴以下不垫，免得从鬓发另一边露出来
    bangs = ART.BANGS.skin("bangs", fringe, rows=34, cols=34, under=44, above=hid, cut=dict(inset=0, line=0), clear=((top, .12), (sk, lambda G: .35 - .27 * smooth((np.abs(G[:, 0]) - edge(G)[0] + 1.2) / 1.0))), bend=fold,
                           firm=lambda G: 1 - smooth((edge(G)[1] - G[..., 1] - .5) / 1.0) * (np.abs(G[..., 0]) >= edge(G)[0]), wide=56, soft=10)
    clear = ((top, .3), (sk, .5))
    wraps = [a.skin("lock", temple(k), rows=24, cols=6, wide=30, soft=14, cut=ink, clear=clear, key="lock_" + s) for a, k, s in ((ART.LOCK_L, 1, "l"), (ART.LOCK_R, -1, "r"))]
    for m in wraps:
        m["name"] = m["key"]
        soften(m, 3, -1)
    for m in (L, R):
        soften(m, 5, 0)
    return [PJ.seam(L, 1, top, 20, 8.5), PJ.seam(R, 0, top, 20, 8.5), bangs, R, L, *wraps]


def temple(side):
    """鬓发转到侧面的那一段离正中多远：前半贴着鬓发的弧面、压在外面一点，过了外缘一直往后，到耳根前面收回来。"""
    S, f = STAND["l" if side > 0 else "r"], PchipInterpolator(SIDE[:, 0], SIDE[:, 1:])

    def depth(P, T):
        d, z = P[:, 1], P[:, 2]
        lo, hi = (np.interp(z, S[:, 0], S[:, i]) for i in (1, 2))
        a, b = f(np.clip(z, SIDE[0, 0], SIDE[-1, 0])).T
        t = np.clip(1 - (d - b) / (a - b), 0, 1) ** (1 / 1.7)
        return lo + t * (hi - lo) + .22 - .75 * smooth((b - .5 - d) / 2.6)
    return depth


# 站姿下从侧面看衬衫的表面：行是高度 -18 … -4，列是前后 d = 0、1.5 … 7.5，值是离正中多远
FLANKS = RegularGridInterpolator((np.arange(-18, -3, 2.0), np.arange(0, 7.6, 1.5)), np.array([
    [17.2, 16.1, 12.6, 11.8, 10.4, 8.7], [16.7, 15.8, 13.0, 12.0, 10.7, 8.5], [16.3, 15.5, 12.8, 11.6, 9.9, 7.1], [15.8, 14.4, 12.6, 10.8, 8.3, 3.0], [14.0, 12.8, 11.4, 8.7, 4.0, 1.0], [11.8, 11.0, 8.1, 5.8, 1.0, 0], [7.3, 5.1, 5.0, 3.0, 0, 0], [5.4, 3.5, 0, 0, 0, 0]]))


def hang(P, T):
    """胸前那一绺的侧面：从鬓发底下出来，顺着领子搭到肩头前面，贴着衬衫走。"""
    free = np.interp(P[:, 2], (-13, -10, -7, -4, 0, 3), (9.3, 9.1, 8.6, 8.1, 7.8, 7.6))
    on = FLANKS(np.stack([np.clip(P[:, 2], -18, -4), np.clip(P[:, 1], 0, 7.5)], -1)) + .8 + 1.2 * np.exp(-((P[:, 2] + 7) / 2.2) ** 2) - 9 * smooth((P[:, 2] + 5) / 3)
    return np.logaddexp(1.6 * free, 1.6 * on) / 1.6 + .3 * (1 - (2 * T - 1) ** 2)


HEADS = [(ART.FRONT, ["top_l", "top_r"], 1.0), (ART.HEAD_L, ["hair"], 1.0), (ART.HEAD_R, ["hair"], 1.0), (ART.HEAD_B, ["hair"], 1.0), (ART.SWEPT_L, ["hair"], .8), (ART.SWEPT_R, ["hair"], .8), (ART.SWEPT_B, ["hair"], .8)]
FALLS = [(ART.LONG_L, ["hair"], 1.0), (ART.LONG_R, ["hair"], 1.0), (ART.LONG_B, ["hair"], 1.0)]


def crown():
    """贴头的那一层：发旋到后颈一整张，太阳穴那一段收到贴着头皮，让位给外面的鬓发。"""
    snug = lambda a, z: .9 * smooth((116 - a) / 40) * smooth((18.5 - z) / 5)
    m = PJ.dome(HR.Shell(DOME), HEADS + FALLS, LOW, rows=18, cols=48, size=(1792, 800), whorl=(1.3, 1.0), hug=(HR.Skull(), .2, snug))
    a = m["piece"].img[..., :3]                                                       # 发旋周围哪张画都是斜着看的，一块深一块浅：横着抹匀，往下慢慢放开
    k = smooth((.17 - np.linspace(0, 1, len(a))) / .10)[:, None, None]
    a[:] = a + (gaussian_filter1d(gaussian_filter1d(a, 90, axis=1, mode="wrap"), 6, axis=0, mode="nearest") - a) * k
    P = zoom(m["v"].reshape(*m["grid"], 3), (a.shape[0] / m["grid"][0], a.shape[1] / m["grid"][1], 1), order=1, grid_mode=False)      # 背面那张画里旋以上的一小截是横着看的，铺平了成一排竖道：拿旁边的颜色盖掉
    w = smooth((P[..., 2] - 21.75) / .5) * smooth((3.2 - np.abs(P[..., 0])) / 1.0) * smooth((-2.0 - P[..., 1]) / 1.0)
    w = np.maximum(w, k[..., 0] * (np.abs(P[..., 0]) < 3.2) * (P[..., 1] < 0))[..., None]
    wide = lambda q: gaussian_filter(np.pad(q, ((0, 0), (300, 300), (0, 0)), mode="wrap"), (12, 60, 0))[:, 300:-300]
    q = 1 - .98 * w                                                                   # 正顶上整圈都要盖，留一点自己的颜色垫底
    a[:] = a + (wide(a * q) / wide(q) - a) * w
    return m


# ---- 长发 ---------------------------------------------------------------------------------------------
# 左半边每个高度的横截面，一圈七个点 (|x|, d)：背后正中、正中那片的肩、它和两侧之间（翅膀、手臂那里凹进去）、两侧最靠后处、最外侧、前沿、折回里面到头。
# 外侧和后缘照设定图剪影量，再收进来让给外轮廓上的卷；前沿躲开袖子和裙子，露出耳朵
RING = {
    12: ((0, -13.9), (4.4, -13.2), (7.2, -11.4), (9.1, -8.2), (9.9, -5.6), (9.2, -4.6), (5, -7)), 8: ((0, -15.0), (4.6, -14.3), (7.6, -12.5), (9.6, -9), (10.5, -6.2), (9.8, -4.8), (4, -7.6)),
    4: ((0, -16.2), (4.8, -15.5), (8, -13.6), (10.2, -10), (11.2, -7), (10.3, -5.1), (0, -8.6)), 0: ((0, -17.6), (5.2, -17), (8.8, -15.2), (11.3, -11.6), (12.6, -8.4), (11.4, -5.6), (0, -9.4)),
    -4: ((0, -20.2), (6, -19.6), (10, -17.6), (13.2, -14.2), (15.2, -10.4), (13.6, -6.6), (0, -10.6)), -8: ((0, -21.4), (7, -20.4), (11.5, -17.8), (16.2, -15.6), (19.2, -11.8), (17.0, -7.4), (8, -11)),
    -14: ((0, -22.4), (7.5, -21.4), (12.5, -18), (18, -16.6), (22.0, -12.8), (19.6, -8.0), (12.5, -10.6)), -20: ((0, -24.2), (8, -23), (13.5, -18.6), (19.5, -17.8), (23.8, -13.8), (21.2, -8.2), (14.4, -10.4)),
    -26: ((0, -25.8), (8.5, -24.4), (14, -19.6), (21, -19.2), (26.2, -14.8), (23.4, -8.2), (15.8, -10.4)), -32: ((0, -26.2), (9, -24.8), (14.8, -20.6), (21.5, -20.8), (27, -15.6), (24.2, -8.0), (17.6, -10)),
    -38: ((0, -26.8), (9.5, -25.6), (15.5, -22), (22, -22.8), (28.4, -16.6), (25.4, -8.4), (20.4, -10)), -44: ((0, -26.8), (9.5, -25.8), (16, -23.4), (23, -24.4), (29.8, -18), (26.8, -9.8), (22, -11.4)),
    -50: ((0, -26.6), (9.5, -25.8), (16.5, -24.2), (23.5, -25.2), (30, -19.2), (27, -12.2), (20.4, -14)), -56: ((0, -26.4), (9, -25.8), (16.5, -24.8), (23.5, -25.4), (30.2, -20.2), (27, -14.4), (18.8, -16.6)),
    -62: ((0, -26.4), (8, -26), (15.5, -25.2), (22.5, -25.2), (29.4, -20.4), (26, -15.6), (18, -18.2)), -68: ((0, -25.8), (7, -25.6), (14.5, -25), (21, -24.8), (27, -20), (23.4, -15.2), (14.5, -17.6)),
    -74: ((0, -23), (8, -23), (13.5, -23), (20, -22.8), (26.4, -18), (23, -13), (11.8, -14.8)), -80: ((0, -21.4), (8, -21.4), (12.5, -21.2), (19, -21), (25, -16.4), (21.5, -12), (10.2, -13.2)),
    -86: ((0, -19.8), (8, -19.8), (12, -19.6), (17.5, -19.4), (21.4, -15.4), (18.5, -11.4), (9.8, -12.6)), -92: ((0, -18), (8, -18), (11.5, -18), (16, -18), (19.5, -14.6), (17, -11), (9, -12.2)),
    -98: ((0, -16.8), (7, -16.8), (10.5, -16.8), (14.5, -16.8), (17.4, -14), (15.4, -11), (8.2, -12)), -104: ((0, -15.4), (6, -15.4), (9, -15.4), (12, -15.4), (12.6, -13.4), (11.6, -11.2), (7.4, -12.2))}
AHEAD = ((-104, 4.5), (-98, 5), (-86, 5.5), (-80, 5), (-74, 3.5), (-68, 1), (-64, 0))      # 裙摆以下整个往前挪：垂在腿的外侧，把后面的尾巴让出来
KNOT = (0, .13, .26, .40, .57, .72, 1.0)      # 七个点各在一圈里的几成
_z = np.array(sorted(RING), float)
_ring = PchipInterpolator(_z, np.array([RING[int(z)] for z in _z], float) + np.interp(_z, *zip(*AHEAD))[:, None, None] * [0, 1])
LEVELS = np.arange(12.0, -104.1, -1.0)
# 背后正中那片到 |x| 多少为止、两侧的从多少起：中间空着露出袖子和裙子；正中那片垂到臀部，收成一撮盖住尾巴根
MIDDLE = ((-71, -3), (-69, 4.5), (-66, 7.5), (-63, 10.4), (-60, 13.0), (-56, 15.4), (-50, 15.6), (-42, 14.6), (-36, 14.2), (-27, 13.2), (-20, 12.2), (-13.5, 11.8), (-12, 40))
FLANK = ((-104, 9.0), (-90, 10.4), (-80, 11.4), (-73, 12.8), (-69, 15.4), (-66, 18.4), (-62, 19.6), (-56, 20.2), (-51, 21.2), (-47, 22.6), (-43, 23.0), (-39, 21.8), (-33, 19.2), (-27, 17.2), (-20, 15.4), (-16, 13.8), (-13.5, 12.2), (-12, 0))


@functools.lru_cache(None)
def loops():
    """每个高度的横截面：(高度, 65, 2) 的 (|x|, d)。"""
    out = []
    for P in _ring(LEVELS):
        q = PchipInterpolator(KNOT, P)(np.linspace(0, 1, 65))
        q = gaussian_filter1d(np.concatenate([q[12:0:-1] * [-1, 1], q, np.repeat(q[-1:], 12, 0)]), 1.6, axis=0)[12:-12]
        out.append(q)
    return np.array(out)


@functools.lru_cache(None)
def reach():
    """画里的外轮廓在每个高度伸到多远：(外侧, 背后)。"""
    up, low = LEVELS >= -64, LEVELS < -64
    side, deep = np.zeros(len(LEVELS)), np.zeros(len(LEVELS))
    side[up] = np.mean([ART.LONG_B.outline("hair", k, LEVELS[up]) for k in (1, -1)], 0)
    side[low] = np.mean([ART.LOW_F.outline(n, k, LEVELS[low]) for n, k in (("l", 1), ("r", -1))], 0)
    deep[up] = np.mean([ART.LONG_L.outline("hair", 1, LEVELS[up]), ART.LONG_R.outline("hair", -1, LEVELS[up])], 0)
    Q = loops()
    deep[low] = -Q[low, :, 1].min(1) + np.interp(LEVELS[low], (-104, -92, -64), (.8, 2.4, deep[up][-1] + Q[up][-1, :, 1].min()))
    side[LEVELS > 5], deep[LEVELS > 5] = 0, 0
    return gaussian_filter1d(side, 1.5, mode="nearest"), gaussian_filter1d(deep, 1.5, mode="nearest")


def bell(sd):
    """一边（l、r）的一圈长发：背后、外侧、里面分别取背面、侧面、正面那张画，拐角的地方按朝向混过去。"""
    Q = loops()
    at = RegularGridInterpolator((-LEVELS, np.linspace(0, 1, 65)), Q)
    ahead, back = -Q[..., 1].max(1), -Q[..., 1].min(1)

    def turned(art, name):
        """发尾只有正面一张，从侧面看也用它：画里靠腿那边对到前沿，外侧那边对到后缘。"""
        e = np.sort(np.abs(art.reach(name, LEVELS, .6)), 1)
        e = gaussian_filter1d(e, 2.5, axis=0, mode="nearest")

        def move(P):
            f = lambda q: np.interp(-P[:, 2], -LEVELS, q)
            t = (-P[:, 1] - f(ahead)) / (f(back) - f(ahead))
            return np.stack([P[:, 0], -(f(e[:, 0]) + t * (f(e[:, 1]) - f(e[:, 0]))), P[:, 2]], -1)
        return move
    side, head, swept, art, low = dict(l=(1, ART.HEAD_L, ART.SWEPT_L, ART.LONG_L, ART.LOW_L), r=(-1, ART.HEAD_R, ART.SWEPT_R, ART.LONG_R, ART.LOW_R))[sd]

    def grid(s, t):
        z = 11 - 4 * smooth((s - .6) / .2)
        z = z + (LEVELS[-1] - z) * t ** 1.2                                         # 靠头的地方密一点
        p = at(np.stack([-z, s], -1))
        return np.stack([side * p[:, 0], p[:, 1], z], -1)

    def keep(P, s, t):
        """离剪口多少厘米、剪口能挪几厘米：背后正中和两侧之间空着；里面那层让开手臂和腿。剪口顺着画里一绺一绺的边走，越往下放得越宽，梢子才是尖的。"""
        x, z = np.abs(P[:, 0]), P[:, 2]
        out = x - np.interp(z, *zip(*FLANK))
        want = np.where(s < KNOT[5], np.maximum(np.interp(z, *zip(*MIDDLE)) - x, out), out + 1.0)
        return np.minimum(want, 9), 1.3 + 2.4 * smooth((-z - 46) / 10)
    arts = [(head, ["hair"], 1.0), (swept, ["hair"], .8), (art, ["hair"], 1.0), (low, [sd], 1.0, turned(low, sd)), (ART.HEAD_B, ["hair"], 1.0), (ART.SWEPT_B, ["hair"], .8), (ART.LONG_B, ["hair"], 1.0), (ART.LOW_B, ["l", "r"], 1.0),
            (ART.LONG_IN, ["l", "r"], 1.0), (ART.LOW_F, ["l", "r"], 1.0)]
    return PJ.band(grid, arts, "bell_" + sd, rows=48, cols=36, size=(1180, 1440), keep=keep)


# 立着的卷，一边几片：朝哪个方向（0 正后方，90 正侧面，再大就偏前）、取哪张画哪一头（own 自己这边）、长在横截面的哪一段上（一圈里的几成）、从多高到多高、伸出去照哪条轮廓（0 外侧，1 背后）
CURLS = ((0, "side", "own", (0, .16), (1, -67), 1), (8, "side", "own", (.30, .45), (-34, -68), 1), (48, "back", "far", (.30, .57), (-8, -68), .5), (90, "back", "own", (.45, .65), (6, -68), 0), (126, "in", "own", (.5, .72), (-6, -68), 0),
         (12, "low", "own", (.13, .45), (-61, -103), 1), (52, "low", "far", (.3, .6), (-62, -103), .5), (90, "low", "own", (.45, .65), (-61, -104), 0), (134, "low", "far", (.5, .74), (-61, -103), 0))


def curls():
    """外轮廓上往外翘的卷：每个方向一片，从那个方向的侧面看过去正好在轮廓线上。"""
    Q, env, out = loops(), reach(), []
    s_ = np.linspace(0, 1, 65)
    source = {("side", 1): (ART.LONG_L, "hair", 1), ("side", -1): (ART.LONG_R, "hair", -1), ("back", 1): (ART.LONG_B, "hair", -1), ("back", -1): (ART.LONG_B, "hair", 1),
              ("in", 1): (ART.LONG_IN, "l", 1), ("in", -1): (ART.LONG_IN, "r", -1), ("low", 1): (ART.LOW_F, "l", 1), ("low", -1): (ART.LOW_F, "r", -1)}
    far0 = [np.maximum(env[0] - Q[..., 0].max(1), 0), np.maximum(env[1] + Q[..., 1].min(1), 0)]
    for s, sd in ((1, "l"), (-1, "r")):
        for i, (a, kind, whose, (lo, hi), (top, low), mix) in enumerate(CURLS):
            k = s if whose == "own" else -s
            go = np.array([math.sin(math.radians(a)), -math.cos(math.radians(a))])
            r = np.flatnonzero((LEVELS <= top) & (LEVELS >= low))
            r = slice(r[0], r[-1] + 1)
            z, q = LEVELS[r], Q[r]
            on = np.where((s_ >= lo) & (s_ <= hi), q @ go, -1e3)
            foot = gaussian_filter1d(q[np.arange(len(q)), on.argmax(1)], 3, axis=0, mode="nearest")
            foot += go * (gaussian_filter1d(on.max(1), 1.5, mode="nearest") - foot @ go)[:, None]
            ext = (far0[0] * (1 - mix) + far0[1] * mix)[r]
            ext = np.minimum(ext, 7) * smooth((z - low) / 7 + .1) * smooth((top - z) / 6 + (.06 if top > 0 else .1))
            ext = ext - .7 * (1 - smooth((top - z) / 4 - .05))                            # 上头那一截轮廓线埋在大面里，慢慢探出来
            foot[:, 0] = np.maximum(foot[:, 0], .3)                                           # 背后正中左右各一片，错开一点，不叠在一起
            out.append(dict(PJ.curls(*source[kind, k], np.stack([s * foot[:, 0], foot[:, 1], z], -1), np.tile([s * go[0], go[1], 0], (len(z), 1)), ext, z, wave=(1.1 * (-1) ** i, 19.0, 1.7 * i),
                                     rows=max(int(round((z[0] - z[-1]) / 3)), 4), name=f"curl{i}_{sd}", key=f"curl{i}_{sd}")))
            if top > 0:
                faint(out[-1], 9.0, 20)
    return out


# 穿好衬衫以后胸前的表面（领子、衬衫，不算领结）：高度，|x| 在 3、4.5 … 12 厘米处的深度
CHEST = np.array([[-18, 11.2, 9.2, 8.7, 8.0, 7.0, 5.6, 3.0], [-16, 10.9, 8.9, 8.5, 7.8, 6.8, 5.6, 2.6], [-14, 10.2, 9.0, 7.6, 7.0, 6.2, 5.0, 2.6], [-12, 9.8, 8.5, 6.6, 6.0, 5.3, 4.2, 2.5], [-10, 8.6, 7.7, 5.2, 4.7, 3.9, 3.1, 1.2],
                  [-8, 7.2, 6.3, 4.8, 2.8, 1.8, .7, -6], [-6, 4.5, 3.8, 2.8, -1, -5, -6, -6], [-4, -1, -1, -2, -5, -6, -6, -6], [0, -6, -6, -6, -6, -6, -6, -6]])
_chest = RegularGridInterpolator((CHEST[:, 0], np.arange(3, 12.1, 1.5)), CHEST[:, 1:])


def chest(P, T):
    """胸前那两绺：从鬓发底下出来，搭在领子和衬衫上；中间鼓，两边贴着。"""
    x, z = np.abs(P[:, 0]), P[:, 2]
    low = _chest(np.stack([np.clip(z, -18, 0), np.clip(x - 1.5, 3, 12)], -1)) + .8 + .4 * smooth((-z - 4) / 4)      # 歪头的时候会往旁边滑两厘米，按更靠里、更鼓的那一点留空
    free = np.interp(z, (-16, -12, -8, -4, 0, 3, 7), (3.8, 3.6, 3.4, 3.2, 2.9, 2.2, 1.0))
    return np.logaddexp(1.8 * free, 1.8 * low) / 1.8 + .45 * (1 - (2 * T - 1) ** 2)


def drape():
    """长发外层的大形：头上沿用头壳，往下撑成一个水滴形。"""
    return HR.Shell(np.concatenate([HULL, [q for q in CROWN if q[0] > -8]]))


def pivots(z):
    """一边四条链在每个高度的位置 {名字: (|x|, d)}：正中那片、外侧那股的后面、外侧、前沿。"""
    P = _ring(np.clip(z, _z[0], _z[-1]))
    return dict(hair_c=(P[..., 1, 0], P[..., 1, 1] + 1), hair_s2=(P[..., 3, 0], P[..., 3, 1] + 2.5), hair_s1=(P[..., 4, 0] - 1, P[..., 4, 1]), hair_s0=(P[..., 5, 0] - 1.5, P[..., 5, 1] - 1.5))


def sway(m):
    """每个点跟着哪几条链动：{链: 分量}。只看位置，几片叠在一起的地方动得一样，不会互相穿。"""
    kind, _, s = m["name"].partition("_")
    if kind in ("fore", "hang"):
        return {"side_" + s: np.ones(len(m["v"]))}
    x, d, z = np.abs(m["v"][:, 0]), m["v"][:, 1], m["v"][:, 2]
    left = smooth(m["v"][:, 0] / 6 + .5)                                              # 正中那一条两边各跟一半
    r = np.interp(z, (-50, -10, 5), (8.0, 6.0, 4.0))
    w = {k: np.exp(-((x - p) ** 2 + (d - q) ** 2) / (2 * r * r)) + 1e-9 for k, (p, q) in pivots(z).items()}
    total = sum(w.values())
    return {f"{k}_{q}": v / total * share for k, v in w.items() for q, share in (("l", left), ("r", 1 - left))}


def faint(m, cm, res=None):
    """从别的头发底下钻出来的那一头：墨线提成淡紫，往下 cm 厘米慢慢回来，断口上不留一截黑边。res 是一厘米几行像素，不给就从网格上量。"""
    a = m["piece"].img
    tall = len(a) / res if res else np.linalg.norm(np.diff(m["grid"][0], axis=0), axis=2).mean(1).sum()
    k = 1 - smooth(np.linspace(0, tall, len(a)) / cm - .15)[:, None, None]
    a[..., :3] += (np.maximum(a[..., :3], (.80, .77, .93)) - a[..., :3]) * k


def long():
    """底帽以下：左右各一圈的一大蓬、外轮廓上的卷、胸前左右各一绺。"""
    with cf.ThreadPoolExecutor(3) as ex:                                              # 三样各算各的，一起跑快一倍
        ends = ex.submit(curls)
        bells = list(ex.map(bell, "lr"))
    for m in bells:                                                                   # 从背面看见的（隔着空当看到对面的里子）压暗一点
        m["inner"] = np.full(len(m["v"]), .5)
    out = bells + ends.result() + [ART.FORE.skin(s, chest, rows=18, cols=6, wide=12, soft=8, cut=dict(inset=0, line=0), layer="fore", key="fore_" + s) for s in "lr"]
    out += [a.skin("hang", hang, rows=14, cols=4, wide=8, soft=5, cut=dict(inset=0, line=1.6, ink=ART.SOFT), layer="fore", key="hang_" + s) for a, s in ((ART.HANG_L, "l"), (ART.HANG_R, "r"))]
    for m in out[-4:]:
        m["name"] = m["key"]
        faint(m, 5.0)
        soften(m, 9, 8)
    return drape(), [dict(m, key="long_" + m["key"], chain=sway(m)) for m in out]


# 耳朵边上往外、往后甩的几缕（左边的，右边镜过去）：走线、宽、名字
FLICKS = ((((10.2, -6.6, 15.2), (11.5, -9.2, 13.9), (13.2, -11.8, 11.8), (14.8, -13.9, 9.9), (16.4, -15.8, 8.8), (18.4, -17.6, 9.1)), 1.7), (((10.6, -8.4, 13.6), (12.6, -11.6, 11.0), (14.2, -14.0, 7.6), (15.0, -15.4, 4.4), (14.7, -15.6, 1.4), (13.8, -15.0, -.6)), .7),
          (((9.6, -6.6, 8.6), (12.0, -9.2, 4.6), (14.2, -11.0, 2.2), (16.4, -12.0, 1.2), (18.8, -12.6, 2.0)), 1.7))
# 角底下、耳朵上面往后拢的三股（写的是左边，右边镜过去）：从鬓发后沿底下出来，收到耳后那几缕的根上。画里这块被角、花、耳朵挡着，贴图是空的；第四股垫在鬓发里面，堵住画里两绺之间透出皮肤的缝；最后两股从耳根后面垂到肩上，盖住脖子侧面
SWEEP = ((((8.7, -1.0, 13.0), (9.6, -3.0, 13.3), (10.0, -5.0, 13.9), (9.7, -7.0, 14.7), (9.0, -8.6, 15.2), (7.4, -9.8, 15.5)), 2.5, (1, 0, .25)), (((8.9, -1.0, 11.2), (9.7, -3.0, 11.5), (10.25, -5.0, 12.4), (10.2, -6.9, 13.7), (9.4, -8.5, 14.8), (7.6, -9.8, 15.3)), 2.6, (1, 0, .1)),
         (((8.9, -1.0, 9.5), (9.75, -3.0, 9.7), (10.4, -5.0, 10.6), (10.6, -6.8, 12.3), (9.8, -8.3, 14.0), (8.0, -9.6, 15.0)), 2.7, (1, 0, 0)), (((7.3, 1.3, 12.6), (7.65, 1.3, 9.0), (7.75, 1.4, 5.0), (7.8, 1.6, 1.0), (7.6, 1.8, -2.0)), 3.2, (1, .42, 0)),
         (((5.7, -2.7, 7.4), (6.5, -3.3, 4.4), (6.9, -3.9, 1.4), (7.2, -4.6, -1.6), (7.9, -5.7, -4.6), (8.8, -7.1, -7.2)), 4.6, (1, 0, .05)), (((6.3, -1.3, 4.6), (6.9, -1.8, 2.2), (7.15, -2.4, -.2), (7.3, -3.2, -2.5), (7.6, -4.4, -4.6)), 2.4, (1, .25, 0)))
AHOGE_D = (4.3, 5.05, 5.7, 6.1, 6.0, 5.4, 4.7, 3.8, 2.9, 2.1, 1.5, 1.0, .7)      # 呆毛的正中在每个点多深，照设定图侧面量的


def flyaway(sh):
    """实心的细带：头顶弯成月牙的呆毛；耳朵边上往外翘的几缕，从角和花的后面出来。"""
    P = mesh.catmull(ART.VIEW.at(ART.AHOGE[:, :2] / ART.K + ART.AT, np.array(AHOGE_D)), 200)
    P[:14] += (1 - np.arange(14) / 14)[:, None] ** 1.4 * [0, -1.0, -.8]                     # 根扎进头顶的头发里
    flat = np.linalg.svd(P - P.mean(0), full_matrices=False)[2][2]
    flat, half = flat * np.sign(flat[1]), ART.AHOGE[:, 2] / ART.K / ART.VIEW.s                      # 宽面差不多朝前，侧过来看还有厚度
    face = unit(flat + .3 * np.cross(flat, unit(np.gradient(P, axis=0))))
    out = [dict(ribbon("ahoge", P, 2 * half.max(), face, None, 0, key="wisp0", prof=half / half.max(), curl=.985, tail=1.0, thick=.42, step=1.2, cap=1.0), chain={"ahoge": 1.0})]
    for i, (q, w) in enumerate(FLICKS):
        for s, sd in ((1, "l"), (-1, "r")):
            p = mesh.catmull(np.array(q, float) * [s, 1, 1], 120)
            out.append(dict(ribbon(f"flick{i}_{sd}", p, w, np.tile(unit(np.array([.55 * s, .75, .35])), (len(p), 1)), None, 0, key="wisp1", prof=(.10, .85, 1, .86, .66, .40), curl=.8, tail=1.3, thick=.26, step=2.2), chain={}))
    for i, (q, w, face) in enumerate(SWEEP):
        for s, sd in ((1, "l"), (-1, "r")):
            p = mesh.catmull(np.array(q, float) * [s, 1, 1], 120)
            out.append(dict(ribbon(f"sweep{i}_{sd}", p, w, np.tile(unit(np.array(face, float) * [s, 1, 1]), (len(p), 1)), None, 0, key="wisp2", prof=(.8 if i < 3 else .1, 1, 1, .92, .75), curl=.7, tail=1.6, thick=.24, step=2.0, cap=1.0), chain={}))
            if i % 2:                                                                     # 挨着的两股别是同一个样子
                out[-1]["uv"][:, 0] = 1 - out[-1]["uv"][:, 0]
    return out


# ---- 汇总、贴图 ---------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Style:
    ramp: tuple = ("#6C63A0", "#B7A9E8", "#D9CFF7", "#EAE4FC", "#F6F3FE", "#FBF9FF", "#FFFFFF")      # 墨线、最深、暗面、过渡、本色、亮部、高光，从原画上取的
    shade: str = "#EAE4FB"               # 背光面（乘在贴图上），落到淡紫
    under: str = "#E3DBF8"               # 压在底下的地方再乘上这个
    ink_w: float = 0.0011
    size: tuple = (4096, 2048)

    @property
    def ink(self):
        return self.ramp[0]


@functools.lru_cache(2)
def compose(st):
    with violet(), cf.ThreadPoolExecutor(1) as ex:
        rest = ex.submit(long)
        sh, sk, base = HR.Shell(CROWN), HR.Skull(), crown()
        head = front(sk, base)
        low, tail = rest.result()
    wisp = flyaway(sh)
    base["n"], base["inner"] = LK.face_out(sh, base), 1.0
    LK.bury([base], [(m["v"], m["f"]) for m in head])                                  # 压在刘海、鬓发底下的暗一点
    base["dim"] = 1 - .3 * (1 - base["dim"])
    for m in head:
        m["inner"], m["n"], m["dim"] = 1.0, unit(sh.sd(m["v"])[1] + [0, .9, .3]), m.get("dim", np.ones(len(m["v"])))      # 脸旁边的头发朝前多转一点：画里两边都是亮的
    for m in tail:
        z, fore = m["v"][:, 2], m["layer"] == "fore"
        ahead = np.tile([.35 * np.sign(m["v"][:, 0].mean()), 1.0, .25], (len(z), 1))      # 朝前的地方照着前面来的光
        k = np.ones(len(z)) if fore else smooth((m["side"] - KNOT[5] + .04) / .08)
        m["n"] = unit(unit(ahead) * k[:, None] + unit(LK.face_out(low, m, 0) * [.62, 1, .8]) * (1 - k[:, None]))      # 往两边的坡放平一点，从背后看两侧才不全落在暗面里
        m["dim"] = np.interp(z, (1, 5), (1, .7)) if fore else 1 - .45 * k * smooth((z + 16) / 12)      # 脖子两边往里折的地方，头和前面那绺挡着光
    at = LK.Atlas(st.size)
    for m in [base] + head + tail:
        at.add(m["key"], m["piece"].img, dict(long=.62, fore=.8).get(m["layer"], 1.0))      # 脸旁边的给足，长发按身子的比例画，粗一点看不出来
    for i in (0, 1, 2):
        at.add(f"wisp{i}", paint_wisp(i))
    return SimpleNamespace(shell=sh, low=low, base=base, head=head, tail=tail, wisp=wisp, atlas=at.pack())


def paint_wisp(i):
    """呆毛、往外翘的几缕，都是画里那一条拉直了。"""
    return opaque(ART.strip(*((("ahoge", ART.AHOGE), ("sides", ART.FLICK[:-2], 96, 640, .60), ("head_r", ART.FALL, 128, 640))[i])))


# ---- 飘动 ---------------------------------------------------------------------------------------------
def chains(c):
    """{链名: 从根到梢的几个点}。正中那片短，两侧的长；卷跟着最后一节走，不会被拧散。"""
    out = {}
    for s, sd in ((1, "l"), (-1, "r")):
        for k in ("hair_c", "hair_s2", "hair_s1", "hair_s0"):
            z = np.linspace(2, -60 if k == "hair_c" else -88, 8)
            x, d = pivots(z)[k]
            out[k + "_" + sd] = np.stack([s * x, d, z], -1)
        C = next(m for m in c.tail if m["name"] == "fore_" + sd)["frame"].C
        t = np.linspace(2, -12, 5)
        out["side_" + sd] = np.stack([np.interp(-t, -C[:, 2], C[:, 0]), np.interp(-t, -C[:, 2], C[:, 1]), t], -1)
    f = next(m for m in c.wisp if m["name"] == "ahoge")["frame"]
    out["ahoge"] = np.stack([np.interp(np.linspace(.05, 1, 5), f.u, f.C[:, k]) for k in range(3)], -1)
    return out


def springs(c, ms):
    """按高度算走到第几节；权重在每节正中到 1，往两头线性过渡，第一节上半截渐渐归头。"""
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
        if w.any():
            out.append(dict(name=name, parent="Head", points=[tuple(map(float, p)) for p in H.world(P, CHIN)], w={j: w[j] - w[j + 1] for j in range(n)}))
    return out


# ---- 对外 ---------------------------------------------------------------------------------------------
def build(b=None, st=None):
    st = st or Style()
    c, name = compose(st), "chatgpt_hair"
    v, f = mesh.join([(m["v"], m["f"]) for m in c.wisp])
    uv = np.concatenate([c.atlas.uv(m["key"], *m["uv"].T) for m in c.wisp])
    wisp = HR.Strands(name + "_wisp", H.world(v, CHIN), f, name, uv, st.ink_w * .6, "#8D83BE", bones={"Head": np.ones(len(v))}, springs=springs(c, c.wisp),
                      normals=np.concatenate([HR.world_n(solid_normals(m)) for m in c.wisp]), thin=np.concatenate([m["thin"] for m in c.wisp]))
    return [LK.part(name, [c.base], c.atlas, name, st.ink_w, st.ink), LK.part(name + "_front", c.head, c.atlas, name, 0, st.ink), LK.part(name + "_long", c.tail, c.atlas, name, 0, st.ink, springs=springs(c, c.tail)), wisp]


def mats(texdir, st=None):
    st = st or Style()
    os.makedirs(texdir, exist_ok=True)
    return {"chatgpt_hair": Mat("#FFFFFF", st.shade, compose(st).atlas.paint(texdir + "/chatgpt_hair.png"), alpha=True, kind="hair", edge=.42, blend="cutout", under=st.under)}
