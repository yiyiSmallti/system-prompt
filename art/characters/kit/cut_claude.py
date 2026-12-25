"""Claude 的长发：中分八字刘海、绕头一圈的麻花辫、垂到膝盖的长卷发、胸前左右各一绺、头顶弯成圈的呆毛。

头发是原画里一层层拆出来的弯片（art_claude.py），从哪边看都是同一套：刘海一片、两边鬓发各一片、往外飘的细丝一片；贴头往后梳的底层一整张；辫子以下左右各一圈，从背后正中绕过外侧、前沿再折回里面。
转过去的地方换成正对那一边的画。辫子是另外画直的一条，贴在两道鼓起上，呆毛是实心的细带。单位厘米，坐标 (x, d, z)。

    build(b=None, st=Style()) -> [claude_hair, claude_hair_front, claude_hair_braid, claude_hair_long, claude_hair_wisp]
    mats(texdir, st=Style()) -> {"claude_hair": Mat}

改颜色：Style 的 ramp（墨线、最深、暗面、过渡、本色、亮部、高光）管呆毛，别的颜色在画里。
"""
import functools
import math
import os
from dataclasses import dataclass
from types import SimpleNamespace

import numpy as np
from scipy.interpolate import LinearNDInterpolator, PchipInterpolator, RegularGridInterpolator
from scipy.spatial import cKDTree
from scipy.ndimage import binary_closing, binary_dilation, distance_transform_edt, gaussian_filter, gaussian_filter1d, minimum_filter1d

import art_claude as ART
import charms_claude
import ear as EAR
import hair as HR
import head as H
import locks as LK
import mesh
import project as PJ
import who_claude
from hair import CHIN, smooth, unit
from parts import Mat

# 长发外层的大形，只管法线（明暗）：高度、半宽、后缘、弧心深度
HULL = np.array([
    [16, 10.0, -12.6, -1.6], [8, 11.3, -13.8, -3.0], [2, 12.6, -14.8, -5.0], [-4, 14.9, -16.6, -8.0], [-10, 17.8, -18.4, -11.0], [-20, 22.6, -21.6, -12.4], [-30, 27.0, -24.6, -13.0],
    [-40, 30.6, -27.6, -13.0], [-50, 33.0, -29.6, -13.0], [-60, 34.0, -30.6, -12.8], [-70, 33.6, -30.2, -12.6], [-80, 32.0, -29.0, -12.4], [-100, 29.0, -27.0, -12.0]])


# ---- 实心的细带：呆毛、飞丝 -----------------------------------------------------------------------------
def even(P, n):
    """等弧长重采样，顺手抹掉接头处的折角。"""
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    Q = np.stack([np.interp(np.linspace(0, s[-1], n), s, P[:, k]) for k in range(3)], -1)
    return np.concatenate([Q[:1], gaussian_filter1d(Q, 1.4, axis=0, mode="nearest")[1:-1], Q[-1:]])


def ribbon(name, P, width, face, turn=None, at=.6, prof=(.72, 1, .96), curl=None, thick=.36, fine=False, key=None, tail=1.9, ring=(), cap=.35, step=11.5, wrap=0.0):
    """一条实心发带。P 是走线；face 是逐点宽面朝向；到 at（占全长）为止宽面拧到 turn，再往后顺着线平移，圈卷才不打结。curl 起收尖。"""
    M = 181
    curl = at + (1 - at) * .20 if curl is None else curl
    n0 = len(P)
    C = even(np.asarray(P, float), M)
    F = np.stack([np.interp(np.linspace(0, 1, M), np.linspace(0, 1, n0), np.asarray(face, float)[:, k]) for k in range(3)], -1)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
    u = s / s[-1]
    if turn is not None:
        F = unit(F + np.asarray(turn, float) * smooth((u - .18) / max(at - .18, .1))[:, None])
    T = unit(np.gradient(C, axis=0))
    N, prev = np.empty_like(T), None
    for i in range(M):
        a = F[i] - T[i] * (F[i] @ T[i])
        if prev is not None:
            g = unit(prev - T[i] * (prev @ T[i]))
            a = unit(g + (unit(a) - g) * (.25 if u[i] < at else 0) * np.clip(np.linalg.norm(a) * 2 - .4, 0, 1))
        N[i] = prev = unit(a)
    B = np.cross(T, N)
    bend = np.concatenate([[0], np.arccos(np.clip((T[1:] * T[:-1]).sum(1), -1, 1))])
    m = s / step + np.cumsum(bend) / math.radians(24 if fine else 19)        # 弯的地方多分几段
    rows = np.interp(np.linspace(0, m[-1], max(int(math.ceil(m[-1])), 5) + 1), m, u)
    pr = PchipInterpolator(np.linspace(0, 1, len(prof)), prof)
    half = lambda v: width / 2 * float(pr(min(v / curl, 1))) * max(1 - np.clip((v - curl) / (1 - curl), 0, 1) ** tail, 0)
    at_ = lambda A, v: np.array([np.interp(v, u, A[:, k]) for k in range(3)])
    # 截面：正面四点鼓、背面两点浅；细丝三点
    sec = [(-1, 0, 0), (-.42, 1, .29), (.42, 1, .71), (1, 0, 1), (.46, -.62, .73), (-.46, -.62, .27)] if not fine else [(-1, 0, 0), (0, 1.3, .5), (1, 0, 1)]
    if not fine and width <= 4.0:
        sec = [(-1, 0, 0), (0, 1.15, .5), (1, 0, 1), (0, -.6, .5)]
    k = len(sec)
    V, UV, thin, U = [at_(C, 0)], [(.5, 0)], [.6], [0]
    for v in rows[1:-1] if fine else rows[:-1]:
        c, t, nn, bb, w = at_(C, v), at_(T, v), at_(N, v), at_(B, v), half(v)
        root = cap + (1 - cap) * smooth(v * s[-1] / 5)
        sag = (w * root) ** 2 * wrap * (1 - smooth(v / at / .7)) if at else 0            # 上半截顺着后脑勺的弧包过去，不然平着的一片两边翘出来，和旁边的互相戳穿
        for a, h, x in sec:
            V.append(c + bb * a * w * root + nn * (h * thick * (.55 + .45 * smooth(v / at) if at else 1) * w * root - sag * a * a))
            UV.append((x, v)), thin.append(1 - .7 * smooth((v - .72) / .28)), U.append(v)
    V.append(at_(C, 1)), UV.append((.5, 1)), thin.append(.2), U.append(1)
    nr = (len(V) - 2) // k
    V[0] = V[0] - at_(T, 0) * .15
    f = [[0, 1 + (j + 1) % k, 1 + j] for j in range(k)]
    for r in range(nr - 1):
        a = 1 + r * k
        f += [[a + j, a + (j + 1) % k, a + k + (j + 1) % k, a + k + j] for j in range(k)]
    a = 1 + (nr - 1) * k
    f += [[a + j, a + (j + 1) % k, len(V) - 1] for j in range(k)]
    V = np.array(V)
    if HR.volume(V, f) > 0:
        f = mesh.flip(f)
    fr = SimpleNamespace(s=s, u=u, C=C, T=T, N=N, B=B, half=half)
    return dict(name=name, v=V, f=f, uv=np.array(UV, float), u=np.array(U), thin=np.array(thin), frame=fr, key=key or name,
                lock=SimpleNamespace(name=name, width=width, layer="mid", shine=None), grooves=[], ring=ring)


# ---- 头顶到辫子 ---------------------------------------------------------------------------------------
# 头壳，照设定图四个方向的剪影量的：高度、前缘、半宽、后缘、最宽处的深度。头顶圆，后脑勺比前额鼓
CROWN = np.array([
    [-9.0, 5.6, 8.4, -9.4, -1.5], [-5.0, 7.0, 9.0, -11.0, -1.5], [-1.0, 8.0, 9.6, -12.4, -1.5], [1.0, 8.6, 10.0, -12.8, -1.5], [3.0, 9.2, 10.4, -13.0, -1.5], [5.0, 9.7, 10.8, -13.2, -1.5],
    [7.0, 10.2, 11.0, -13.2, -1.5], [9.0, 10.6, 11.0, -13.3, -1.5], [11.0, 10.8, 10.9, -13.3, -1.5], [13.0, 10.75, 10.6, -13.3, -1.5], [15.0, 10.4, 10.1, -13.1, -1.5], [16.7, 9.8, 9.5, -12.7, -1.5],
    [18.1, 9.0, 8.8, -11.9, -1.5], [19.3, 7.9, 7.95, -10.9, -1.45], [20.4, 6.3, 6.9, -9.6, -1.45], [21.3, 4.6, 5.8, -8.2, -1.5], [22.0, 3.0, 4.5, -6.7, -1.6], [22.5, 1.5, 3.1, -5.1, -1.7], [22.82, 0, 1.6, -3.4, -1.75], [22.95, -1.8, 0, -1.8, -1.8]])
# 贴着头的那一层：太阳穴梳得紧，只比头皮鼓一点；最宽的地方在耳朵后面
DOME = CROWN.copy()
DOME[:, 1] = CROWN[:, 1] - np.interp(CROWN[:, 0], (20.4, 22.4), (1.3, .1))
DOME[:, 2] = np.where(CROWN[:, 0] < 19, np.interp(CROWN[:, 0], (-9, 5, 7, 9, 11, 13, 15, 16.7, 18.1), (7.0, 8.2, 8.7, 9.0, 9.1, 9.1, 9.0, 8.8, 8.4)), CROWN[:, 2] - .15)
DOME[:, 4] = np.interp(CROWN[:, 0], (15, 16.7, 18.1, 19.3, 20.4, 22, 22.95), (-5.5, -4.6, -3.4, -2.6, -2.1, -1.8, -1.8))


def shell_of(st):
    return HR.Shell(CROWN)


# 脸旁两大束的弧面：高度、靠脸那条边多深、外缘多深。外缘照侧面图量，靠脸那边让开头面
SIDE = np.array([[-3, 5.4, 2.6], [1, 5.4, 2.2], [4, 5.0, 1.4], [6, 4.6, .8], [8, 4.75, .1], [10, 5.6, 0], [12, 6.1, 0], [14, 6.4, .1], [16, 6.9, .4], [18, 7.2, .9], [19.5, 6.9, 1.5], [20.7, 5.85, 1.9], [21.6, 4.2, 1.7], [22.6, 1.7, .9]])


VIEW = ART.VIEW


LOW = ((0, 14.2), (30, 13.2), (45, 11.0), (60, 8.0), (72, 6.2), (85, 5.4), (99, 5.0), (112, 4.6), (125, 6.4), (150, 9.6), (180, 9.8))      # 贴头那层铺到多低，前面和耳朵边上再照画里的发际线剪
BROW = ((0, 15.6), (35, 15.4), (48, 13.4), (56, 10.6), (64, 8.8), (73, 8.4), (80, 9.6), (95, 10.4), (108, 10.2), (180, 9.0))      # 这条线以上都是头发，不剪；太阳穴往下留一小截鬓角


OUTER = ((-3, 2, 6, 9, 12, 15.5, 18, 19.5, 20.8, 21.8, 22.6), (-6.2, -5.4, -4.6, -3.6, -1.8, 1.6, 4.0, 4.8, 4.9, 4.0, 2.4))      # 往外飘的那几缕：高度、深度


TUCK = ((5, 7, 9, 11, 13), (.8, .5, .1, -.2, 0))      # 刘海中间比头发的大形往里收多少：梢子弯回鼻梁前面，额头那里鼓一点


def swoop(side):
    """脸旁一大束多深：从外缘往前绕四分之一圈到靠脸那条边。"""
    f = PchipInterpolator(SIDE[:, 0], SIDE[:, 1:])

    def depth(P, T):
        z = np.clip(P[:, 2], SIDE[0, 0], SIDE[-1, 0])
        t, (a, b) = T if side > 0 else 1 - T, f(z).T
        return b + (a - b) * (1 - t ** 1.7)
    return depth


def forward(G, sk, gap):
    """往里挪过的地方沿着脸面往前绕：只加深浅，不往旁边顶，靠脸那条边才停在要它停的高低左右上。梢子搭在镜圈外面。"""
    for _ in range(24):
        G = G + np.clip(gap - sk.sd(G.reshape(-1, 3))[0], 0, None).reshape(G.shape[:2])[..., None] * [0, 1, 0]
    g = charms_claude.WEAR["claude"].glasses
    x, d, z = np.moveaxis(G, -1, 0)
    r = np.hypot((x - g.at[0]) / g.half[0], (z - g.at[1]) / g.half[1])
    over = charms_claude._seat(g)(x, z) + .14
    return np.stack([x, d + np.maximum(over - d, 0) * (1 - smooth((r - 1.1) / .35)) * (1 - smooth((z - 6.1) / .9)), z], -1)


def upright(side, sk):
    """立绘里歪着头，头发照样往下垂，落到头上两边就都往一边斜；这里扶成头不歪时的样子，宽窄照设定图的正面（正面那颗头也歪着 4.5°，扶正了再量）。
    两边的梢子都往里卷，搭在脸颊上：露出来的脸从眼睛往下越来越窄，这是她脸小的原因，别放宽。"""
    def bend(G, T):
        x, z, k = G[..., 0], G[..., 2], T if side > 0 else 1 - T                      # k：靠脸那边 0，外缘 1
        if side > 0:
            a = np.interp(z, (2.4, 3.4, 5.0, 6.4, 8.0, 10.0, 12.0, 14.5), (.5, .4, .25, .1, -.15, -.35, -.25, 0))
            b = .3 * smooth((17 - z) / 3)
            return forward(np.stack([x + a * (1 - k) + b * k, G[..., 1], z], -1), sk, .34)
        else:
            a = np.interp(z, (3.4, 4.7, 5.2, 6.3, 7.6, 8.9, 10.5), (1.8, 1.7, 1.45, 1.2, .85, .4, .1))
            b = x[:, :1] * (np.interp(z, (8, 10, 12.5, 14, 16, 18), (.83, .84, .89, .92, .97, 1)) - 1)
        return np.stack([x + a * (1 - k) + b * k, G[..., 1], z], -1)
    return bend


class Cover(HR.Field):
    """铺好的贴头那层，当成表面：鬓发要盖在它外面。往下快到边的地方慢慢不管。"""

    def __init__(self, m):
        self.p, n = m["v"], HR.vertex_normals(m["v"], m["f"])
        self.nrm = n * np.sign((n * (m["v"] - m["v"].mean(0))).sum(1).mean())
        self.t = cKDTree(self.p)

    def sd(self, q):
        d, n = super().sd(q)
        return d + 2 * np.clip(9 - q[:, 2], 0, None), n


def front(sk, base):
    """正面：刘海一整片，两边的鬓发、右边往外飘的几缕各一片压在外面。"""
    top = Cover(base)
    L, R = (ART.SIDES.skin("side_" + s, swoop(k), rows=34, cols=14, bend=upright(k, sk), clear=((top, .35), (sk, lambda G: np.interp(G[:, 2], (8, 10.5), (.3, .7)))), root=(top, 2.2, .14), wide=40, soft=24) for s, k in (("l", 1), ("r", -1)))
    rim = [e[np.argsort(e[:, 2])] for e in (PJ.brim(L, 0)[1], PJ.brim(R, 1)[1])]        # 靠脸那条边：刘海到这里往后折，钻到底下

    def edge(P):
        x0, d0 = (np.where(P[..., 0] > 0, *(np.interp(P[..., 2], e[:, 2], np.abs(e[:, k])) for e in rim)) for k in (0, 1))
        return np.maximum(x0, .5), d0 - .35

    def fringe(P, T):
        x, (x0, d0), f = np.abs(P[:, 0]), edge(P), np.interp(P[:, 2], CROWN[:, 0], CROWN[:, 1]) - np.interp(P[:, 2], *TUCK)
        return np.where(x < x0, d0 + (np.maximum(f, d0) - d0) * (1 - (x / x0) ** 1.8), d0 - np.clip(x - x0, 0, 1) * 1.6)

    def fold(G, T):
        x, x0 = np.abs(G[..., 0]), edge(G)[0]
        return np.stack([np.sign(G[..., 0]) * np.minimum(x, x0 + (x - x0) * .15), G[..., 1], G[..., 2]], -1)
    lie = LinearNDInterpolator(R["grid"][0][..., [0, 2]].reshape(-1, 2), R["grid"][0][..., 1].ravel())

    def loose(P, T):
        """往外飘的几缕：从头顶弯出来，上半截贴在右边那束外面，过了太阳穴就往后，落在耳朵后面、压着后面的长发：设定图的侧面看不见它横在脸上。"""
        a, b = np.interp(P[:, 2], *OUTER), lie(P[:, [0, 2]]) + .3
        k = smooth((P[:, 2] - 10.5) / 8)
        d = np.maximum(a, np.where(np.isnan(b), -9, b * k + a * (1 - k)))
        d = gaussian_filter(d.reshape(-1, 65), (9, 9), mode="nearest").ravel()
        return d + smooth((12 - P[:, 2]) / 9) * (.5 * (P[:, 0] + 9.5) + .7 * np.sin((P[:, 2] - 1) / 2.6))

    slim = lambda G, T: np.stack([G[..., 0] * np.interp(G[..., 2], (-3, 4, 10, 18, 22), (.80, .86, .87, .93, 1)), G[..., 1], G[..., 2]], -1)
    lock = ART.SIDES.region("side_l") | ART.SIDES.region("side_r")
    hid = binary_dilation(lock, iterations=24) & (distance_transform_edt(binary_closing(lock | ART.BANGS.region("bangs"), iterations=10)) > 20)      # 两张画之间差的那一线也垫上；离外轮廓近的地方不垫，免得从鬓发另一边露出来
    x = np.arange(hid.shape[1])
    hid &= np.indices(hid.shape)[0] < np.where(x < 797, 601 + (797 - x) * .187, 588 - (x - 797) * 1.6)      # 太阳穴以下也不垫；左边收成一个尖，转过去看是刘海自己的梢
    return [PJ.seam(L, 1, top, 20, 7.5), PJ.seam(R, 0, top, 20, 7.5), ART.BANGS.skin("bangs", fringe, rows=34, cols=34, under=44, above=hid, cut=dict(inset=0, line=0), clear=((top, .12), (sk, .35)), root=(top, 1.6, .02), bend=fold, firm=lambda G: 1 - smooth((edge(G)[1] - G[..., 1] - .5) / 1.0) * (np.abs(G[..., 0]) >= edge(G)[0]), wide=56, soft=10), R, L, ART.WISPS.skin("wisps", loose, rows=44, cols=14, wide=260, soft=110, pad=72, bend=slim, clear=((top, .36),), firm=lambda G: smooth((G[..., 2] - 16) / 2), root=(top, 4.0, .40))]


def snug(a, z):
    """太阳穴那一段贴头那层收到贴着皮肤的程度，让位给盖在外面的鬓发：a 是方位，0 是正前方。"""
    return smooth((112 - a) / 22) * smooth((17.5 - z) / 3)


def beside(P):
    """耳朵底下不铺头发，免得从耳朵前缘贴着脸的地方戳出来：前半圈让到轮廓外面，上面和后面压在耳廓底下。"""
    e = EAR.Ear(**who_claude.FACE.ear)
    q = (np.stack([np.abs(P[:, 0]), P[:, 1], P[:, 2]], -1) - e.at) @ EAR.axes(e).T / [e.size * e.wide, e.size, e.size]
    phi = np.degrees(np.arctan2(q[:, 1] - EAR.MID[1], q[:, 0] - EAR.MID[0]))
    rho = np.hypot(q[:, 0] - EAR.MID[0], q[:, 1] - EAR.MID[1]) / EAR.outline(phi)
    return np.where(np.abs(q[:, 2]) < 4, smooth((rho - np.interp(phi % 360, (90, 125, 230, 270), (.84, 1.06, 1.06, .84))) / .05), 1.0)


def crown(st):
    """贴头往后梳的那一层：头顶到后脑勺一整张，铺到辫子底下、耳朵后面，前面照发际线剪。"""
    side = [(ART.SWEPT_L, ["hair"], 1.0), (ART.SWEPT_R, ["hair"], 1.0), (ART.SWEPT_B, ["hair"], 1.0)]
    first = lambda P, N: 40 * smooth((N @ VIEW.f - .12) / .14) * smooth((P[:, 2] - 16.5) / 2)      # 正面看得见的头顶全照立绘，那道白高光是她的样子；上面那圈墨线不要
    return PJ.dome(HR.Shell(DOME), [(ART.FRONT, ["dome", "band_l"], first, None, 9), (ART.SWEPT_T, ["hair"], .92)] + side, LOW, edge=(side, BROW), hug=(HR.Skull(), .15, snug), hole=beside, mold=lambda p: press(p, .5, 1.3, .03)[0])


BRAID = PchipInterpolator(*zip((58, 16.8), (80, 15.8), (99, 14.8), (112, 14.0), (128, 13.2), (144, 12.3), (159, 11.7), (180, 11.2)))      # 辫子的正中：方位（绕着 d = -5 转，0 是正前方，左右一样）-> 高度，照侧面、背面的画量的


def braid(base):
    """从太阳穴后上方斜着绕到脑后、在正后方碰头的三股辫，两头收细钻进鬓发底下。"""
    top, az = Cover(base), np.linspace(60, 300, 45)
    go = np.stack([np.sin(np.radians(az)), np.cos(np.radians(az)), 0 * az], -1)
    r = np.linspace(4, 14, 201)
    P = np.array([0, -5.0, 0]) + go[:, None] * r[None, :, None] + BRAID(180 - np.abs(az - 180))[:, None, None] * [0, 0, 1.0]
    g = gaussian_filter1d(r[(top.sd(P.reshape(-1, 3))[0].reshape(len(az), -1) > 0).argmax(1)], 1.5, mode="nearest")
    m = PJ.plait(top, list(np.array([0, -5.0, 0]) + go * g[:, None] + BRAID(180 - np.abs(az - 180))[:, None] * [0, 0, 1.0]), ART.PLAIT, "braid", 784, lift=.4, dive=(6.0, 1.3))
    turn = np.degrees(np.arctan2(m["v"][:, 0], m["v"][:, 1] + 5))
    m["f"] = [f for f in m["f"] if not 0 < turn[f].mean() < 84]                       # 左边那头藏在花底下
    return [m]


def press(v, low=.28, wide=1.2, skin=.20):
    """左耳上方那朵花压着的地方头发往里让，让到花瓣背后，再深也不进头皮。返回 (挪过的点, 花落在边上的影子)。"""
    D = who_claude.DAISY
    C, n, rt, up = D.frame()
    q = v * [1, -1, 1] - C
    R = np.hypot(q @ rt / D.wide, q @ up) / D.r
    k = smooth((wide - R) / .34) * (q @ n > -6)
    v = v - n * [1, -1, 1] * (np.maximum(q @ n - D.bloom(np.minimum(R, 1)) + low, 0) * k)[:, None]
    d, u = HR.Skull().sd(v)
    return v + u * (np.maximum(skin - d, 0) * (k > 0))[:, None], 1 - .6 * smooth((1.22 - R) / .22) * (q @ n > -6)


# ---- 辫子以下 -----------------------------------------------------------------------------------------
# 长发每边一大蓬，是绕了一圈的一整片：背后（贴着背，到两边往后鼓出去）、外侧、前沿、折回里面。每个高度量八个数（厘米），外轮廓照设定图四个方向：
# 外侧在 |x| 多少、那里多深；里面那层到两边往前到多深；背后在 |x| 多少处最鼓、鼓到多深（往后为正）、外缘再收回来多少；背后正中多深、里面正中多深
LOBE = np.array([
    [12, 9.8, -5.5, -1.9, 3.5, 13, 6.5, 13.2, 8], [8, 10, -5.8, -2.3, 4, 13.4, 6.4, 13.4, 8], [4, 10.3, -6.4, -2.8, 5, 14, 6.2, 13.6, 8], [0, 11.5, -7.4, -4, 6, 14.9, 5.8, 13.6, 8.4],
    [-4, 13.6, -9, -5.8, 7, 15.8, 5.4, 13.3, 9.4], [-9, 17, -10.8, -7, 7.5, 17.3, 5.4, 13.2, 11.2], [-14, 21, -12.4, -7.4, 7.5, 19.3, 5.6, 13.2, 12], [-19, 24.2, -14, -7.4, 8, 21.6, 6, 13.2, 12],
    [-23.5, 27, -15.4, -7.3, 8.5, 23.6, 6.5, 13.2, 12], [-28, 29.8, -17, -7.3, 9, 26.2, 7, 13.2, 12], [-33, 33.2, -18.2, -7.3, 9.5, 29, 7.4, 13.2, 12], [-37.5, 35.8, -19.2, -7.4, 10, 30.5, 7.8, 13.3, 12.1],
    [-42, 37.6, -20.4, -7.9, 10.5, 31.8, 7.9, 13.6, 12.4], [-47, 39, -21.6, -8.8, 11, 33.6, 8, 14.2, 13], [-51.5, 39.6, -22.8, -10.2, 11.2, 34.8, 7.8, 15.6, 14.4], [-56, 39.8, -24, -11.7, 11.5, 35.2, 7.6, 17.4, 16.2],
    [-61, 39.8, -25, -13.2, 11.8, 35.4, 7.3, 18.6, 17.4], [-65.5, 38.6, -25, -14, 12, 34.6, 7, 19.7, 18.5], [-70, 36.4, -24, -13.8, 12, 32.4, 6.5, 20.6, 19.2], [-75, 33, -21.6, -11.6, 12, 29.2, 6, 21, 19.4],
    [-79.5, 30, -19, -9.8, 11.5, 25, 5, 20.2, 18.8], [-84, 26, -17, -9, 11, 22, 4, 19, 17.6], [-89, 21.4, -15.6, -8.8, 10.5, 19, 3.2, 18, 16.6], [-94, 16.5, -14.6, -8.8, 10, 17.6, 2.5, 17.2, 15.8]])
_lobe = PchipInterpolator(LOBE[::-1, 0], LOBE[::-1, 1:])
FREE = PchipInterpolator((-20, 8, 10, 16, 24, 34, 48, 60, 68, 75, 81, 87, 97), (0, 0, .1, 1.6, 3.6, 5.2, 6.4, 6.8, 5.6, 3.4, 1.4, .2, 0))      # 往下几厘米 -> 外轮廓上散开的卷伸出去几厘米；大面要收进来这么多


def lobe(z):
    z = np.clip(z, LOBE[-1, 0], LOBE[0, 0])
    q = _lobe(z).T
    q[0] -= FREE(-z)
    q[4] = np.maximum(q[4] - FREE(-z), np.minimum(q[4], q[6] + 1.2))
    q[1] = np.maximum(q[1], -q[4] + 2.5)
    q[3] = np.minimum(q[3], q[0] - 3)
    return q


def rear(x, z):
    """背后那一整片多深。贴着后颈的一段从头上顺下来；肩膀以下中间两股往后荡开，在 |x| = xR 最深，外侧两股一路收到手臂后面。"""
    S, _, _, xR, deep, rim, B, _ = lobe(z)
    x, k = np.abs(x), smooth((z + 12) / 16)
    flat = B - 1.2 - x ** 2 * (.016 + .046 * k)
    near = flat + (deep - flat) * smooth((x - .24 * xR) / (.76 * xR))
    far = deep - np.minimum(5.0, .4 * np.maximum(deep - B, 0)) * np.clip(1 - x / xR, 0, 1) ** 2
    return near * k + far * (1 - k) - rim * np.clip((x - xR) / (S + 1.5 - xR), 0, 1.25) ** 1.7


def lining(x, z):
    """正面那片：正中垫在背后，到两边往前到翅膀的前沿，外缘微微往后。"""
    S, _, F, _, _, _, B, A = lobe(z)
    x, up, A = np.abs(x), smooth((z + 12) / 8), np.minimum(A, B - 1.9)
    lo, hi = np.maximum(.25 * S, 11.5) * (1 - up) + 3.5 * up, np.maximum(.62 * S, 18.5) * (1 - up) + 8.5 * up      # 身子的背、肩膀、裙子都让开
    return -A + (F + A) * smooth((x - lo) / (hi - lo)) - (1.2 + 2.0 * up) * np.clip((x - S + 3) / 4, 0, 1.3) ** 2


def flank(d, z):
    """侧面那片离身体正中多远：近似一块平板，前后两头稍微收进来。"""
    S, D, F, _, deep, _, _, _ = lobe(z)
    up = smooth((z + 28) / 32)
    a, b = np.clip((d - D) / (F - D), 0, 1.2), np.clip((D - d) / (D + deep + 1), 0, 1.2)
    return S - np.where(d > D, (1.6 + 1.4 * up) * a ** 2, (1.6 + 5.0 * up ** 2) * b ** 2)


AHEAD = ((15.5, -4.4), (12, -3.4), (8, -2.6), (4, -2.8), (0, -3.0), (-3, -3.5), (-6, -5.0), (-9, -6.2), (-14, -7.1), (-20, -7.2), (-37, -7.2), (-42, -7.8), (-47, -8.8), (-55, -11.4), (-63, -13.4), (-70, -13.8), (-75, -11.4), (-80, -9.6), (-86, -8.8), (-96, -8.6))      # 前沿停在多深：露出耳朵，贴着脖子收进去，从肩膀、手臂背后垂下来，到裙子那里再往后让
LEVELS = np.arange(15.5, -97.1, -1.0)
KNOT = (0, .52, .74, 1)                  # 一圈里：背后正中、后外角、前沿、折回里面到头
INNER = PchipInterpolator((12, 14, 20, 28, 36, 44, 52, 60, 65, 69, 73, 77, 84, 97), (12.6, 13.0, 14.4, 17.2, 20.5, 23.6, 24.6, 25.0, 23.6, 20.5, 15.5, 11, 8, 6))      # 往下几厘米 -> 折回里面那层到 |x| 多少为止：手臂后面空着，从背后看得见袖子；手底下再往里长


SHOULDER = ((0, 5, 8, 11, 13, 14.5, 16, 17), (-4.0, -4.2, -5.2, -6.0, -6.8, -10.5, -13.2, -16.3))      # 穿好衣服以后肩膀顶上的线：|x| -> 高度


def arch(x, z):
    """里面那层的边：到肩膀顶上再低两厘米半，肩头外侧那段再长两厘米半，由 tuck 弯进肩膀里（头歪着也不露缝，从背后看还是停在肩线上），再往下留手臂外侧的，从背后看不挡肩头。大于 0 是留下的，厘米。"""
    x = np.abs(x)
    return np.maximum(z - np.interp(x, *SHOULDER) + 2.6 + 2.6 * smooth((x - 6.5) / 2) * smooth((15 - x) / 2), x - INNER(np.clip(-z, 12, 97)))


def tuck(p, z, s):
    """里面那层到了肩线以下往前弯进肩膀里多少厘米。"""
    x = np.abs(p[:, 0])
    return 5.2 * smooth((np.interp(x, *SHOULDER) - .9 - z) / 2.6) * smooth((s - KNOT[2] - .02) / .05) * smooth((16 - x) / 2.5) * smooth((x - 4.5) / 2) * (z > -20)


def lit(m):
    """从背面看见时压暗多少：里面暗；肩膀上面那一段里层从背后的缝里露出来，和外面差不多亮；手臂往下的几个卷从背后也看得见，没有东西挡光，只暗一点。"""
    z, back = m["v"][:, 2], smooth((m["side"] - KNOT[2] + .04) / .08)
    return (1 - .75 * back * smooth((z + 14) / 6)) * (1 - .65 * smooth((-z - 24) / 12))


@functools.lru_cache(None)
def loops():
    """辫子以下每个高度的横截面（左半边）：(高度, 列, 2) 的 (|x|, d)，列从背后正中绕过外侧、前沿折回里面正中。往上贴着头，往下撑开成背后、外侧、里面三个面围出来的样子，拐角磨圆。"""
    from skimage.measure import find_contours
    dome, sk, h, out = HR.Shell(DOME), HR.Skull(), .2, []
    for z in LEVELS:
        S, _, _, _, deep, _, _, _ = lobe(z)
        x, d = np.meshgrid(np.arange(0, S + 5, h), np.arange(-deep - 4, 1, h), indexing="ij")
        X, D, Z = x.ravel(), d.ravel(), np.full(x.size, z)
        k, into = smooth((9 - z) / 9), smooth((-3 - z) / 9)
        ahead = float(np.interp(-z, *zip(*((-a, b) for a, b in AHEAD))))
        inside = np.minimum(lining(X, Z), ahead)                                       # 正中那层跟着前沿一起往后退
        shell = np.minimum(D + np.maximum(rear(X, Z), 1.0 - inside), flank(D, Z) - X)      # 至少厚一厘米
        if k < 1:
            q = np.stack([X, D, Z], -1)
            t = snug(np.degrees(np.arctan2(X, D - np.interp(z, DOME[:, 0], DOME[:, 4]))), z) * smooth((z - 2) / 5)
            shell = shell * k + (.45 - dome.sd(q)[0] * (1 - t) - (sk.sd(q)[0] - .15) * t) * (1 - k)
        inner = (1.7 - shell) * (1 - into) + (inside - D) * into
        F = np.minimum(np.minimum(shell, inner), ahead - D).reshape(x.shape)
        P = max(find_contours(F, 0), key=len) * h + [0, -deep - 4]
        P = P if P[0, 1] < P[-1, 1] else P[::-1]
        P[[0, -1], 0] = 0
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        P = np.stack([np.interp(np.arange(0, L[-1], .25), L, P[:, i]) for i in (0, 1)], -1)
        P = gaussian_filter1d(np.concatenate([P[40:0:-1] * [-1, 1], P, P[-2:-42:-1] * [-1, 1]]), np.interp(z, (-20, 0, 12), (6.5, 5, 3)), axis=0)[40:-40]
        b = int(np.argmax(P @ [.64, -.77]))
        c = b + int(np.argmax((P @ [.3, .95] - 1e3 * (P[:, 0] < .5 * P[:, 0].max()))[b:]))
        stop = np.interp(z, (-18, -12), (float(INNER(max(-z, 12))) - 1.5, 0))
        i = np.interp(np.linspace(0, 1, 65), KNOT, (0, b, c, c + np.flatnonzero(P[c:, 0] >= stop)[-1]))
        out.append(np.stack([np.interp(i, np.arange(len(P)), P[:, j]) for j in (0, 1)], -1))
    return gaussian_filter1d(np.array(out), 1.5, axis=0, mode="nearest")


def bell():
    """辫子底下垂到膝盖的一蓬，左右各一圈：背后、外侧、里面分别是背面、侧面、正面那张画，拐角的地方按朝向混过去。"""
    Q, free = loops(), FREE(-LEVELS)
    at, wide, back, ahead = RegularGridInterpolator((-LEVELS, np.linspace(0, 1, 65)), Q), Q[..., 0].max(1) + free, -Q[..., 1].min(1) + free, Q[..., 1].max(1)

    def fit(art, name, axis, lo, hi, mid=None):
        """画和模型的宽窄对不齐：每个高度把模型的两边 lo、hi 对到画里的两边，中间按比例挪；给了 mid 就两边各按各的比例，mid 不动。"""
        e = np.sort(art.reach(name, LEVELS, .9 if mid is None else .25) * art.view.r[axis], 1) * np.interp(free, (0, 3), (.945, 1))[:, None]
        if mid is None:                                                             # 耳朵后面那一段前沿：画里凹进去的轮廓线不要落到面上来
            e[:, 1] = minimum_filter1d(e[:, 1], 7) - 1.2 * smooth((LEVELS + 10) / 6)
        e, m = (gaussian_filter1d(np.stack(q, -1), 2.5, axis=0, mode="nearest") for q in (e.T, (lo, hi)))

        def move(P):
            P, x, at = P.copy(), P[:, axis], lambda q: np.interp(-P[:, 2], -LEVELS, q)
            (a, b), (c, d) = (at(q[:, 0]) for q in (m, e)), (at(q[:, 1]) for q in (m, e))
            if mid is None:
                x = b + (x - a) * (d - b) / (c - a)
            else:
                x = mid + (x - mid) * np.clip(np.where(x < mid, (b - mid) / (a - mid), (d - mid) / (c - mid)), .8, 1.35)
            P[:, axis] = x
            return P
        return move
    rows, out = 46, []
    for name, side, art in (("bell_l", 1, ART.LONG_L), ("bell_r", -1, ART.LONG_R)):
        q = at(np.stack([np.full(65, -13.5), np.linspace(0, 1, 65)], -1))
        top = np.minimum(BRAID(np.clip(np.degrees(np.arctan2(q[:, 0], q[:, 1] + 5)), 35, 180)), LEVELS[0])
        over = np.linspace(0, 1, 65) > KNOT[2]
        top[over] = np.minimum(top[over], np.linspace(top[~over][-1], 11.5, over.sum()))

        def grid(s, t, side=side, top=top):
            a = np.interp(s, np.linspace(0, 1, 65), top)
            z = a + (LEVELS[-1] - a) * t ** 1.25                                       # 靠头的地方密一点
            p = at(np.stack([-z, s], -1))
            return np.stack([side * p[:, 0], p[:, 1] + tuck(p, z, s), z], -1)
        arts = [(art, ["back"], 1.0, fit(art, "back", 1, -back, ahead)), (ART.LONG_B, ["mane"], 1.0, fit(ART.LONG_B, "mane", 0, -wide, wide, 0)), (ART.LONG_IN, ["wing_l", "wing_r"], 1.0, fit(ART.LONG_IN, ("wing_l", "wing_r"), 0, -wide, wide, 0))]

        def keep(P, s, t):
            """里面那层让开手臂；最底下几个卷只留在背面和里面，侧面窄得放不下。离剪口多少厘米，剪口能挪几厘米：手底下那一段没有东西挡着，放宽了顺着一绺一绺的边走。"""
            tip = P[:, 2] + np.interp(s, (KNOT[1] - .15, KNOT[1] - .02, KNOT[2], KNOT[2] + .03), (104, 84, 84, 104))      # 往背后那头斜着放长，收成圆的一蓬
            return np.minimum(np.where(s > KNOT[2], arch(P[:, 0], P[:, 2]), 9), tip), 1.6 + 2.9 * smooth((-P[:, 2] - 60) / 8)
        out.append(PJ.band(grid, arts, name, rows=rows, cols=34, size=(1180, 1440), up=lambda s: np.where(s < KNOT[2] + .02, .06, 0), keep=keep))
    return out


# 立着的卷，一边几片：朝哪个方向（0 正后方，90 正侧面，再大就偏前），取哪张画的哪一头（自己这边的写 own），长在哪一股上（两股分界的 |x| 占 S 几成，from 到 to），从多高到多高
CURLS = ((0, "own_side", (0, .5), (-8, -78)), (0, "own_side", (.62, .8), (-62, -97)), (46, "far_back", (.5, 1), (-8, -97)), (91, "own_back", (.5, 1), (-8, -97)), (128, "far_in", (.5, 1), (-8, -97)))


def curls():
    """外轮廓上散开的卷：每个方向一片，从那个方向的侧面看过去它正好在轮廓线上。"""
    Q, on, out = loops(), LEVELS < -8, []
    z = LEVELS[on]
    source = {("side", 1): (ART.LONG_L, "back", 1), ("side", -1): (ART.LONG_R, "back", -1), ("back", 1): (ART.LONG_B, "mane", -1), ("back", -1): (ART.LONG_B, "mane", 1), ("in", 1): (ART.LONG_IN, "wing_l", 1), ("in", -1): (ART.LONG_IN, "wing_r", -1)}
    S = np.array([lobe(h)[0] for h in z])[:, None]
    for s, sd in ((1, "l"), (-1, "r")):
        for i, (a, src, (lo, hi), (top, low)) in enumerate(CURLS):
            whose, _, kind = src.partition("_")
            k = s if whose == "own" else -s
            go = np.array([math.sin(math.radians(a)), -math.cos(math.radians(a))])
            q = Q[on]
            far = np.where((q[..., 0] >= lo * S) & (q[..., 0] <= hi * S), q @ go, -1e3)
            foot = gaussian_filter1d(q[np.arange(len(q)), far.argmax(1)], 3, axis=0, mode="nearest")
            foot += go * (gaussian_filter1d(far.max(1), 1.5, mode="nearest") - foot @ go)[:, None]
            ext = FREE(-z) * smooth((z - low) / 9) * (smooth((top - z) / 9) if top < -8 else 1)      # 到这一股的头尾慢慢收进去
            r = np.flatnonzero((z <= top) & (z >= low - 1))
            r = slice(r[0], r[-1] + 1)
            out.append(dict(PJ.curls(*source[kind, k], np.stack([s * foot[:, 0], foot[:, 1], z], -1)[r], np.tile([s * go[0], go[1], 0], (len(z), 1))[r], ext[r], z[r], wave=(1.2 * (-1) ** i, 19.0, 1.7 * i), rows=max(int(round((z[r][0] - z[r][-1]) / 3)), 4), name=f"curl{i}_{sd}", key=f"curl{i}_{sd}")))
    return out


# 穿好背心以后胸前的表面（领子、衬衫、背心，不算领结）：高度，横着 0、1.5 … 18 厘米处的深度
CHEST = np.array([
    [0, -6.6, -6.2, -5.5, -6.0, -8.1, -9.0, -9.0, -9.0, -9.0, -9.0, -9.0, -9.0, -9.0],
    [-3, -6.4, -4.1, 1.0, 2.0, .1, -5.6, -8.4, -8.9, -9.0, -9.0, -9.0, -9.0, -9.0],
    [-6, -1.7, 2.4, 4.7, 4.9, 4.4, 3.2, 2.3, 1.3, -.1, -4.8, -8.7, -9.0, -9.0],
    [-9, 6.3, 6.2, 6.0, 6.0, 6.0, 5.7, 5.1, 4.5, 3.6, 1.4, -3.3, -8.1, -9.0],
    [-12, 8.1, 8.1, 8.2, 8.2, 7.9, 7.5, 6.9, 6.2, 4.9, 3.1, 1.5, -2.8, -8.2],
    [-15, 9.7, 9.8, 9.8, 9.6, 9.2, 8.7, 8.1, 7.2, 5.7, 3.4, 2.1, -.1, -6.4],
    [-18, 10.5, 10.4, 10.3, 10.1, 9.7, 9.2, 8.4, 7.5, 5.8, 3.1, 2.1, .5, -5.6],
    [-21, 10.5, 10.4, 10.3, 10.0, 9.6, 9.0, 8.2, 7.0, 5.0, 2.8, 2.1, 1.0, -3.8],
    [-24, 9.9, 9.9, 9.8, 9.5, 9.0, 8.2, 7.1, 5.1, 3.0, 2.4, 2.1, 1.5, -1.5],
    [-27, 8.9, 8.9, 8.8, 8.5, 7.9, 7.1, 5.7, 3.5, 2.3, 2.3, 2.2, 1.8, .5],
    [-30, 8.4, 8.4, 8.3, 8.0, 7.5, 6.8, 5.5, 3.5, 2.1, 2.1, 2.2, 2.0, 1.4],
    [-33, 8.9, 8.9, 8.8, 8.7, 8.4, 7.8, 6.7, 5.2, 2.9, 2.0, 2.3, 2.3, 2.1],
    [-36, 10.1, 10.1, 10.1, 9.9, 9.7, 9.2, 8.3, 7.0, 5.1, 2.9, 2.2, 2.3, 2.2],
    [-39, 10.3, 10.3, 10.2, 10.1, 9.8, 9.4, 8.7, 7.5, 5.8, 3.1, 1.8, 2.1, 2.2],
    [-42, 10.2, 10.2, 10.1, 9.9, 9.7, 9.3, 8.6, 7.7, 6.4, 4.2, 2.0, 2.1, 2.5]])
HANG, _x = CHEST[:, 1:].copy(), np.arange(0, 18.1, 1.5)                                 # 头发从胸口直着垂，不跟着腰和身侧凹进去：
for i, dx in zip(range(2, len(HANG)), (0, .6, .9, 1.4, 1.4, .7, .2, -.4, -.9, -1.3, -1.0, 0, 0)):      # 每往下 3 厘米，这绺头发自己横着挪了多少
    HANG[i] = np.maximum(HANG[i], np.interp(_x - dx, _x, HANG[i - 1]) - .3)
_chest = RegularGridInterpolator((CHEST[::-1, 0], _x), HANG[::-1])
_neck = PchipInterpolator((-34, -28, -20, -14, -9, -6, -4, -2, 0, 2, 4, 9), (-6, -1, 4.6, 5.9, 4.7, 2.5, .1, -2.0, -3.0, -3.5, -3.9, -4.6))      # 从耳环里侧出来，绕过脖子
# 高清重绘里胸前两绺比设定图正面偏里：高度，她左手边、右手边的一绺各往外挪多少
ASIDE = np.array([(-34, 0, 0), (-26, .2, 0), (-22, .5, 0), (-18, 1.0, 0), (-14, 1.0, .2), (-10, 1.3, .4), (-8, 1.4, .5), (-5, .9, .2), (-2, .1, -.4), (1, -.5, -.9), (4, -.9, -1.2), (9, -1.0, -1.3)])


def aside(x, z):
    return np.where(x > 0, np.interp(z, ASIDE[:, 0], ASIDE[:, 1]), -np.interp(z, ASIDE[:, 0], ASIDE[:, 2]))


def rest(x, z, lean=0.0):
    """胸前那两绺贴着的面：从耳环后面出来，绕过脖子搭在领子上，再贴着胸口垂下去。lean 是没贴到衣服的地方再往前多少。"""
    low = _chest(np.stack([np.clip(z, -42, 0), np.clip(np.abs(x), 0, 18)], -1)) + .5
    return np.logaddexp(1.6 * (_neck(np.clip(z, -34, 9)) + lean), 1.6 * low) / 1.6


def chest(P, T):
    """胸前那两绺：中间鼓、两边贴着身子；脖子到肩膀那一段外侧往后转，从侧面看也有宽度。"""
    x, z = P[:, 0] + aside(P[:, 0], P[:, 2]), P[:, 2]
    out = np.where(x > 0, T, 1 - T) - .5
    return rest(x, z, -2.4 * out * smooth((z + 15) / 8)) + np.interp(z, (-34, -28, -5, 0, 3), (.7, 1.4, 1.2, .5, .4)) * (1 - (2 * T - 1) ** 2)


def drape():
    """长发外层的大形：头顶那段沿用头壳，辫子以下照 HULL 撑成一个水滴形。前面那半圈用不着，只管法线别乱。"""
    low = [[z, float(np.interp(z, (-10, 2, 8, 16), (3.0, 5.0, 8.0, 9.4))), w, b, c] for z, w, b, c in HULL[::-1]]
    return HR.Shell(np.array(low + [list(q) for q in CROWN if q[0] > 16.5]))


def pivots(z):
    """一边四条链在每个高度的位置 {名字: (|x|, d)}：中间那股、外侧那股的后面、外侧、前沿。"""
    S, D, F, xR, deep, _, B, _ = lobe(z)
    return dict(hair_c=(xR, -deep + 1), hair_s2=(.74 * S, -deep + 3.5), hair_s1=(S, D), hair_s0=(.86 * S, F - 1))


def sway(m):
    """每个点跟着哪几条链动：{链: 分量}。只看位置，几片叠在一起的地方动得一样，不会互相穿。"""
    kind, _, s = m["name"].partition("_")
    if kind == "fore":
        return {"side_" + s: np.ones(len(m["v"]))}
    x, d, z = np.abs(m["v"][:, 0]), m["v"][:, 1], m["v"][:, 2]
    left = smooth(m["v"][:, 0] / 6 + .5)                                            # 正中那一条两边各跟一半
    at = pivots(z)
    r = np.interp(z, (-50, -10, 5), (9.0, 6.0, 4.0))
    w = {k: np.exp(-((x - p) ** 2 + (d - q) ** 2) / (2 * r * r)) + 1e-9 for k, (p, q) in at.items()}
    total = sum(w.values())
    return {f"{k}_{q}": v / total * share for k, v in w.items() for q, share in (("l", left), ("r", 1 - left))}


def long():
    """辫子以下：左右各一圈的一大蓬，胸前左右各一绺。"""
    def root(G, T):
        """根部收到耳朵后面，在脖子和流苏中间细细一绺，再照设定图往外挪。"""
        x, z = G[..., :1], G[..., 2:]
        m = x[:, x.shape[1] // 2:][:, :1]
        x = m + (x - m) * np.interp(z, (-8, -2, 4), (1, .62, .5))
        return np.concatenate([x * np.interp(z, (-4, 1, 6), (1, .96, .78)) + aside(x, z), G[..., 1:]], -1)
    out = [dict(m, inner=lit(m)) for m in bell()] + curls() + [ART.FORE.skin("fore_" + s, chest, rows=30, cols=8, wide=12, soft=8, bend=root, layer="fore") for s in "lr"]
    return drape(), [dict(m, key="long_" + m["key"], chain=sway(m)) for m in out]


AHOGE = ((522, 142), (545, 116), (563, 92), (574, 66), (566, 44), (538, 33), (500, 35), (455, 50), (405, 85), (355, 135), (305, 190), (262, 236), (228, 272),
         (203, 304), (178, 352), (150, 424), (120, 500), (98, 565), (80, 645), (70, 720), (66, 790), (72, 855), (88, 908), (112, 950), (140, 978), (165, 986), (190, 978))      # front.png 的像素；后半截压在散开的一缕上


def flyaway(sh):
    """头顶弯成圈的呆毛：从发旋竖起来，往前绕过头顶，顺着右边散开的那几缕一直垂到嘴边。侧面看是额头前面的一整圈，正面看搭在鬓发外缘上。"""
    q = np.array([(x / 3 + 312, y / 3) for x, y in AHOGE])
    # 每个点多深，照设定图侧面的那一圈量的
    d = np.array([1.0, .8, .6, .6, 1.0, 1.9, 2.9, 4.0, 5.0, 5.9, 6.8, 7.5, 8.1, 8.6, 9.2, 10.1, 10.9, 11.4, 11.8, 11.8, 11.5, 10.9, 10.2, 9.4, 8.7, 8.2, 7.9])
    P = VIEW.at(q, d)
    P[:3] = VIEW.on(HR.Shell(DOME), q[:3], .08)                                          # 根贴着头顶滑下来，到发缝收尖
    P = mesh.catmull(P, 220)
    flat = np.linalg.svd(P - P.mean(0), full_matrices=False)[2][2]                       # 圈所在的平面；宽的那面朝圈外，哪边看都有粗细
    face = np.cross(flat, np.gradient(P, axis=0))
    face *= np.sign(face[len(P) // 6, 2])
    return [dict(ribbon("ahoge", P, .66, unit(face), None, 0, fine=True, key="fine0", prof=(.1, .95, .85, .6, .55, .55), curl=.8, tail=1.3, thick=.9, step=.8), chain={"ahoge": 1.0})]


# ---- 汇总、贴图 ---------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Style:
    ramp: tuple = ("#5A1C10", "#A34A2C", "#DB6A3E", "#E9754A", "#F47C4C", "#FDAE84", "#FFD3B0")      # 墨线、最深、暗面、过渡、本色、亮部、高光，从设定图上取的
    shade: str = "#F4DCD2"               # 背光面（乘在贴图上），落到砖红
    under: str = "#E4C0B2"               # 压在底下的地方再乘上这个
    ink_w: float = 0.0008
    has_ahoge: bool = True
    size: tuple = (4096, 2048)

    @property
    def ink(self):
        return self.ramp[0]


@functools.lru_cache(2)
def compose(st):
    sh, sk = shell_of(st), HR.Skull()
    base = crown(st)
    head = front(sk, base)
    low, tail = long()
    plait, wisp = braid(base), [m for m in flyaway(sh) if st.has_ahoge or m["name"] != "ahoge"]
    over = Cover(base)
    for m in tail:
        if m["name"].startswith("bell"):                                              # 后发顶上那一截盖在贴头那层外面，两层贴得太近会互相穿
            g, u = over.sd(m["v"])
            m["v"] = m["v"] + u * (np.clip(.35 - g, 0, .9) * (m["side"] < KNOT[2]))[:, None]
    base["n"], base["inner"] = LK.face_out(sh, base), 1.0
    for m in head:
        m["inner"] = float(m["name"] != "wisps")                                      # 刘海、鬓发的背面
    shade = [press(base["v"])[1]]
    for m in head + plait:                                                            # 刘海在鬓发底下，压得深一点；贴头那层铺的时候压过了
        m["v"], k = press(m["v"]) if m["name"].startswith("side") else press(m["v"], .36, 1.25, .12)
        shade.append(k)
    LK.bury([base], [(m["v"], m["f"]) for m in plait + head])                             # 画里没有的影子只有贴头那层要补：压在刘海、鬓发、辫子底下的暗一点
    for m in head:
        m["n"], m["dim"] = sh.sd(m["v"])[1], m.get("dim", np.ones(len(m["v"])))
    for m, k in zip([base] + head + plait, shade):
        m["dim"] = m["dim"] * k
    for m in tail:
        s, k = np.sign(m["v"][:, 0].mean()), smooth((-m["v"][:, 2] - 24) / 12)[:, None] * (m["layer"] != "fore")
        ahead = np.array([.35 * s, 1.0, .25]) * (1 - k) + np.array([.45 * s, .2, .85]) * k      # 朝前的地方照着前面来的光；手臂往下前后都看得见，照着上面来的光
        k = np.ones(len(m["v"])) if m["layer"] == "fore" else smooth((m["side"] - KNOT[2] + .04) / .08)
        m["n"] = unit(unit(ahead) * k[:, None] + LK.face_out(low, m, 0) * (1 - k[:, None]))
        m["dim"] = np.interp(m["v"][:, 2], (1, 5) if m["layer"] == "fore" else (7.5, 12), (1, .7))      # 辫子、耳朵、鬓发的影子
        if m["layer"] != "fore":
            m["dim"] = np.minimum(m["dim"], 1 - .75 * smooth((m["side"] - KNOT[2] + .14) / .10) * smooth((m["v"][:, 2] + 13) / 10))      # 耳朵后面、脖子两边往里折的地方，头和前面那绺挡着光
    at = LK.Atlas(st.size)
    for m in [base] + head + tail:
        at.add(m["key"], m["piece"].img, dict(long=.62, fore=.8).get(m["layer"], 1.0))      # 脸旁边的给足，长发按身子的比例画，粗一点看不出来
    at.add("braid", plait[0]["piece"].img, .8)
    at.add("fine0", paint_fine(st, 0))
    return SimpleNamespace(shell=sh, low=low, base=base, head=head, tail=tail, plait=plait, wisp=wisp, atlas=at.pack())


def opaque(c):
    return np.concatenate([np.clip(c, 0, 1), np.ones((*c.shape[:2], 1))], -1).astype(np.float32)


def paint_fine(st, i, w=22, h=300):
    """呆毛和飞丝：两段平涂，中间一两块亮斑。"""
    x, y = np.linspace(0, 1, w)[None, :, None], np.linspace(0, 1, h)[:, None, None]
    dark, main, light = (LK.rgb(st.ramp[k]) for k in (2, 4, 5))
    c = np.where(x < .42, main, dark + (main - dark) * .35)
    c = c + (light - c) * (np.exp(-((y - (.22 + .1 * i)) / .07) ** 2) + np.exp(-((y - (.62 + .06 * i)) / .05) ** 2)) * (x < .42) * .8
    return opaque(np.broadcast_to(c, (h, w, 3)))


# ---- 飘动 ---------------------------------------------------------------------------------------------
def chains(c):
    """{链名: 从根到梢的几个点}。卷跟着最后一节走，不会被拧散。"""
    out, z = {}, np.linspace(3, -64, 8)
    for s, sd in ((1, "l"), (-1, "r")):
        for k, (x, d) in pivots(z).items():
            out[k + "_" + sd] = np.stack([s * x, d, z], -1)
        C = next(m for m in c.tail if m["name"] == "fore_" + sd)["frame"].C
        t = np.linspace(3, -30, 6)
        out["side_" + sd] = np.stack([np.interp(-t, -C[:, 2], C[:, 0]), np.interp(-t, -C[:, 2], C[:, 1]), t], -1)
    w = next((m for m in c.wisp if m["name"] == "ahoge"), None)
    if w:
        C, u = w["frame"].C, w["frame"].u
        out["ahoge"] = np.stack([np.interp(np.linspace(.05, 1, 6), u, C[:, k]) for k in range(3)], -1)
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
            if name == "ahoge":
                q = np.interp(m["u"], np.linspace(.05, 1, n + 1), np.arange(n + 1))
            else:
                q = np.interp(-m["v"][:, 2], -P[:, 2], np.arange(n + 1))
            w[:n, o[k]:o[k + 1]] = [np.clip(q - j + (.5 if j else 0), 0, 1) * share for j in range(n)]
        if w.any():
            out.append(dict(name=name, parent="Head", points=[tuple(map(float, p)) for p in H.world(P, CHIN)], w={j: w[j] - w[j + 1] for j in range(n)}))
    return out


# ---- 对外 ---------------------------------------------------------------------------------------------
def solid_normals(m):
    """细丝：自己的形和外壳各一半，明暗不会碎。"""
    n, v = HR.vertex_normals(m["v"], m["f"]), m["v"]
    return unit(n * .4 + unit(np.stack([v[:, 0], v[:, 1] + 4, np.full(len(v), 4.0)], -1)) * .6)


def build(b=None, st=None):
    st = st or Style()
    c = compose(st)

    def bulk(name, ms, ink, n):
        v, f = mesh.join([(m["v"], m["f"]) for m in ms])
        uv = np.concatenate([c.atlas.uv(m["key"], *m["uv"].T) for m in ms])
        return HR.Strands(name, H.world(v, CHIN), f, "claude_hair", uv, ink, st.ink, bones={"Head": np.ones(len(v))}, springs=springs(c, ms) if "chain" in ms[0] else [],
                          normals=np.concatenate([HR.world_n(n(m)) for m in ms]), thin=np.concatenate([m["thin"] for m in ms]))
    return [LK.part("claude_hair", [c.base], c.atlas, "claude_hair", st.ink_w, st.ink), LK.part("claude_hair_front", c.head, c.atlas, "claude_hair", 0, st.ink), LK.part("claude_hair_braid", c.plait, c.atlas, "claude_hair", 0, st.ink),
            LK.part("claude_hair_long", c.tail, c.atlas, "claude_hair", 0, st.ink, springs=springs(c, c.tail)), bulk("claude_hair_wisp", c.wisp, st.ink_w * .5, solid_normals)]


def mats(texdir, st=None):
    st = st or Style()
    os.makedirs(texdir, exist_ok=True)
    return {"claude_hair": Mat("#FFFFFF", st.shade, compose(st).atlas.paint(texdir + "/claude_hair.png"), alpha=True, kind="hair", edge=.42, blend="cutout", under=st.under)}
