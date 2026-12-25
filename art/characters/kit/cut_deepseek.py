"""DeepSeek 的长卷发：发根深靛蓝、发尾亮青蓝，垂到大腿；齐眉厚刘海、圆润的两鬓，头顶一根大弯呆毛。

    closet.outfit(cut_deepseek={})                                          # LOOSE：不戴帽子
    closet.outfit(cut_deepseek=dict(st=cut_deepseek.HOODED))                # 头顶和后脑勺贴着头，长发从帽子下沿出来，呆毛从帽顶穿出来

build(b=None, st=None) -> [hair_cap, hair, hair_ahoge, hair_wisp]，材质键 hair_deepseek。
单位、坐标和写法跟 hair.py 一样：厘米 (x, d, z)，下巴尖 z=0，d 朝前。发束、贴图、飘动链都用 hair.py 的工具，
这里另外给一张一直画到大腿的外壳：下半截是背后越散越开的一大片，中轴往后挪，手臂和身体都在它前面。
"""
import functools
import math
import os
from dataclasses import dataclass

import numpy as np

import hair as H
import head
import mesh
import who_deepseek
from parts import Mat, Part

CHIN = H.CHIN
SOFT = .80                                          # 垂下来的长发按外壳的法线打光：一大片同明暗，不是一根根圆管子
# 高度、前深、半宽、后深、最宽处的深度。前面那半圈在下巴以下用不着，只管法线别乱
SHELL = np.array([
    [-72, 4.0, 21.0, -21.0, -9.5], [-66, 4.0, 22.7, -22.0, -9.5], [-60, 4.0, 24.4, -23.0, -9.5], [-54, 4.0, 26.2, -24.0, -9.6], [-48, 4.0, 27.8, -24.8, -9.7],
    [-42, 4.0, 28.7, -25.2, -9.7], [-36, 4.0, 28.7, -25.2, -9.6], [-30, 4.0, 27.7, -24.8, -9.4], [-25, 4.0, 26.2, -24.0, -9.1], [-20, 4.0, 24.0, -23.0, -8.6],
    [-16, 4.2, 21.7, -22.0, -8.7], [-12, 4.6, 18.9, -20.8, -8.2], [-8, 5.4, 16.1, -19.3, -7.2], [-5, 6.2, 14.1, -18.0, -5.9], [-2, 7.2, 12.6, -16.8, -4.2],
    [1, 8.4, 11.1, -15.7, -2.4], [4, 9.6, 10.35, -15.2, -1.8], [7, 10.4, 10.1, -14.9, -1.55], [9.5, 10.8, 10.05, -14.7, -1.5], [12, 10.95, 9.95, -14.4, -1.5],
    [14.2, 10.75, 9.6, -13.8, -1.45], [16.2, 10.1, 9.2, -12.8, -1.35], [18, 9.0, 8.2, -11.3, -1.15], [19.4, 7.6, 7.0, -9.8, -0.9], [20.6, 6.0, 5.6, -8.0, -0.6],
    [21.6, 4.4, 4.2, -6.1, -0.28], [22.35, 2.9, 2.7, -4.0, 0.06], [22.8, 1.6, 1.3, -1.8, 0.3], [22.95, 0.4, 0, 0.4, 0.4]])


@dataclass(frozen=True)
class Style:
    hooded: bool = False                 # 戴着帽子：头顶、后脑勺和两侧收薄，去掉翘在外面的散发
    tuft: tuple = None                   # 呆毛的根 (x, d, z) 厘米；不给就按戴不戴帽子取 TUFT 里的值。帽子厚薄不同时改这里
    tuft_size: float = 1.0
    front: float = 0.0                   # 胸前两缕再往前推多少厘米，领子或帽领厚的衣服用
    parted: float = 0.0                  # 1：背后正中收短到腰上，露出腰后的蝴蝶结，长的都分到两侧手臂后面
    # 高度（厘米，下巴尖为 0）-> 本色：渐变沿着长度走
    ramp: tuple = ((23, "#394896"), (14, "#4257AA"), (6, "#4156A7"), (-3, "#4562B3"), (-12, "#4970BE"), (-20, "#4F86CC"), (-28, "#5A9DDA"), (-36, "#66B2E5"), (-46, "#78C6EE"), (-60, "#90D8F5"))
    line: str = "#1D2560"                # 发丝线、缝隙往这个颜色压
    gloss: str = "#9FC6FF"               # 天使环、亮丝往这个颜色提
    bang_tip: str = "#A9A4DC"            # 刘海尖透出来的肤色
    shade: str = "#C9CDEE"
    ink: str = "#27357A"                 # 描边比深线亮：束多，描黑了远看是一团铁丝
    ink_w: float = .0006
    chains: int = 8                      # 背后分几条飘动链；另有胸前两条、呆毛一条
    size: int = 2048


LOOSE = Style()
HOODED = Style(hooded=True)
BATTLE = Style(parted=1.0, front=3.4, ramp=((23, "#32429A"), (14, "#3C52B2"), (6, "#3B50AE"), (-3, "#3F60C0"), (-12, "#417ADA"), (-20, "#4494EC"), (-28, "#4CACF7"), (-36, "#58C0FC"), (-46, "#6CD3FD"), (-60, "#8CE2FD")))
TUFT = {False: (1.5, -.2, 22.4), True: (2.7, 1.5, 25.3)}

# 只算明暗用的灰阶：hair.paint_lock 照它画，出来的亮度再按高度换成蓝色
GREY = H.Style(dark="#626262", mid="#808080", tip="#888888", gloss="#DBDBDB", line="#1A1A1A", warm="#808080", ring=(15.4, 2.3), has_clip=False)


# ---- 发型 ---------------------------------------------------------------------------------------------
def shell_of(st):
    t = SHELL.copy()
    if st.hooded:                                                                 # 帽子里只留三厘米上下的发量，出了帽子下沿再散开
        k = H.smooth((t[:, 0] + 5) / 9)
        t[:, 2] *= 1 - .055 * k
        t[:, 3] = t[:, 4] + (t[:, 3] - t[:, 4]) * (1 - .10 * k)
        t[:, 0] -= .35 * H.smooth((t[:, 0] - 15) / 6)
    return H.Shell(t)


def cut(sh, st):
    F, S, A, X = sh.front, sh.side, sh.at, lambda *p: np.array(p, float)
    R = lambda az, off=-1.35: sh.root(az, .22, off)
    T = lambda x, d, off=0.0: sh.top(x, d, off + .28 * max(0, 1 - abs(math.hypot(x, d - sh.pole) - 2.2) / 1.6))
    ring = lambda az, r, off=0.0: T(r * math.sin(math.radians(az)), sh.pole + r * math.cos(math.radians(az)), off)
    out = []

    def L(name, path, width, tips=((1, 1, 1),), **k):
        out.append(H.Lock(name, path, width, tips, **k))

    def two(k, tips):
        t = [tuple(q) + (0,) * (5 - len(q)) for q in tips]
        return t if k > 0 else [(q[0], q[1], q[2], -q[3], q[4]) for q in t[::-1]]

    def fall(a0, a1, z0, z1, off, amp, ph, lam=(27, 19), drift=0.0, lead=(), step=2.3, free=6.0, io=.62):
        """顺着外壳垂下来的大波浪：左右摆和里外摆差四分之一圈，合起来是一根螺旋，从哪个方向看都是弯的。"""
        n = max(int((z0 - z1) / step), 4)
        q, wave = [], ph
        for i in range(n + 1):
            z = z0 + (z1 - z0) * i / n
            t = i / n
            wave += 2 * math.pi * ((z0 - z1) / n) / np.interp(t, [0, 1], lam) if i else 0
            g = amp * float(H.smooth((free - z) / 30)) * (1 + .4 * float(H.smooth((-22 - z) / 22)))                            # 过了下巴才慢慢卷起来
            az = a0 + (a1 - a0) * float(H.smooth((10 - z) / 22))
            p = A(az, z)
            nn = sh.sd(p[None])[1][0]
            side = H.unit(np.cross([0, 0, 1.0], nn))
            o = np.interp(t, [0, .5, 1], off) if isinstance(off, tuple) else off
            q.append(p + side * (g * math.sin(wave) + drift * t ** 1.6) + nn * (o + io * g * math.cos(wave)))
        return list(lead) + q

    def hook(q, length, angle, turn, up=.35, power=1.15, n=7):
        """发尾卷起来：turn 往哪边卷（1 是从外面看的一侧，-1 另一侧），up 掺多少往外翘。"""
        nn = sh.sd(np.array(q[-1])[None])[1][0]
        nn = H.unit(nn * [1, 1, 0])
        side = H.unit(np.cross([0, 0, 1.0], nn))
        return H.curl(q, length, angle, side * turn + nn * up, power, n)

    def ends(az, z1):
        """这个方位的发束落到哪里。parted 时正中的一律收到腰上，长短差别压小；两侧照旧。"""
        k = st.parted * float(H.smooth((abs((az + 360) % 360 - 180) - 58) / -22))
        return z1 + (-15.5 + (z1 + 40) * .28 - z1) * k, k

    def tide(az, amp, late):
        """背后的波浪左右镜像，从正中往外一束比一束晚一点：邻近的几束顺着同一道弯走，不会乱成一团面条。"""
        a = abs((az + 180) % 360 - 180)
        return (amp if az > 0 else -amp), (180 - a) / 20 * .75 + late

    # ---- 刘海：从发旋拱下来，中间三束搭着落到眉毛，圆圆的一整片，发尖分小撮；眉尾上方各留一道缝 ----
    g = dict(layer="bang", fan=11, prof=(1, 1.02, 1.04, .98, .80), tail=1.15, rows=(16, 9), thick=.5, ridge=.26)
    L("bang_r1", [R(-24), T(-.9, 3.0, -.1), F(-1.6, 20.2, .0), F(-2.0, 17.6, .1), F(-2.05, 14.9, .1), F(-1.6, 12.4, -.05), F(-1.0, 10.2, -.5), F(-.15, 8.0, -1.15)], 4.4,
      ((1.0, .66, .80, .55, .1), (1.9, 1, 1)), **g)
    L("bang_l1", [R(24), T(.9, 3.0, -.3), F(1.7, 20.2, -.25), F(2.1, 17.6, -.2), F(2.2, 14.9, -.2), F(2.0, 12.4, -.35), F(1.75, 10.2, -.8), F(1.35, 8.5, -1.35)], 4.4,
      ((1.8, 1, 1), (1.1, .68, .86, -.55, .1)), **g)
    L("bang_c", [R(2), T(.1, 3.0, .1), F(.15, 20.2, .30), F(.25, 17.6, .45), F(.35, 14.9, .5), F(.4, 12.6, .3), F(.7, 10.9, -.1), F(1.1, 9.3, -.7)], 2.6,
      ((1, 1, 1),), **{**g, "prof": (1, 1, 1, .92, .78)})
    for k, n in ((-1, "r"), (1, "l")):                                            # 盖住额角的宽束，往外落到眼尾；再往外是包住脸颊的圆鬓
        L("bang_%s2" % n, [R(k * 38), T(k * 1.5, 2.6, -.2), F(k * 3.3, 20.0, -.1), F(k * 4.85, 17.4, 0), F(k * 5.95, 14.6, .05), F(k * 6.6, 12.0, -.1), X(k * 7.05, 6.6, 9.8), X(k * 6.7, 6.0, 7.5)], 4.7,
          two(k, ((1.1, .72, .87, -.1, .1), (2.1, 1, 1))), **{**g, "prof": (1, 1, 1.02, .98, .78)})
        L("bang_%s3" % n, [R(k * 52), T(k * 1.9, 2.1, 0), F(k * 4.6, 19.8, .1), F(k * 6.6, 17.2, .2), S(4.6, 14.6, .15, k), S(4.0, 12.0, .05, k), X(k * 8.35, 3.6, 9.4), X(k * 7.95, 3.6, 7.0), X(k * 7.2, 4.0, 5.0), X(k * 6.05, 4.8, 3.6)], 5.0,
          two(k, ((.9, .68, .84, -.4, .1), (1.7, 1, 1), (1.0, .76, .90, .5, .15))[::-1]), **{**g, "prof": (1, 1, 1, .97, .78), "hug": (.45, .95)})
    g = dict(layer="bang", fan=0, thick=.10, ridge=.34, prof=(.5, 1, 1), taper=.45, tail=1.1, rows=(5, 7), cols=2)
    for i, (w, p) in enumerate([(.55, [F(-3.5, 16.8, -.7), F(-4.0, 14.4, -.5), F(-4.0, 12.2, -.6), F(-3.6, 10.4, -.95), F(-3.0, 9.1, -1.3)]), (.5, [F(3.9, 16.8, -.7), F(4.3, 14.4, -.5), F(4.3, 12.2, -.6), F(3.95, 10.4, -.95), F(3.5, 9.4, -1.3)])]):
        L("bang_s%d" % i, p, w, **g)

    # ---- 两鬓：从发旋盖过耳朵，圆圆地包住脸颊；底下伸出来的长束垂到胸前 ----
    for k, n in ((-1, "r"), (1, "l")):
        L("temple_" + n, [R(k * 66), T(k * 2.2, 1.1, .05), S(2.6, 19.6, .15, k), S(2.55, 17.0, .2, k), S(2.35, 14.2, .2, k), S(2.1, 11.4, .15, k), S(1.9, 8.6, .0, k), X(k * 9.75, 2.0, 6.0), X(k * 8.85, 2.6, 3.7), X(k * 7.5, 3.6, 2.0)], 5.9,
          two(k, ((.9, .70, .86, -.5, .15), (1.7, 1, 1), (1.2, .74, .90, .5, .1))), prof=(1, 1, 1, .95, .80), layer="bang", rows=(16, 8), tail=1.3, thick=.5)
        L("ear_" + n, [S(1.6, 17.4, -1.9, k), S(1.6, 14.6, -2.0, k), X(k * 7.75, 1.6, 12.0), X(k * 7.5, 1.7, 10.0), X(k * 7.25, 1.9, 8.0), X(k * 7.0, 2.2, 6.0), X(k * 6.7, 2.7, 4.0), X(k * 6.6, 3.2, 1.8), X(k * 6.9, 3.6, -.4)], 2.7,      # 夹在脸和鬓角中间，大面朝前，挡住人耳朵
          prof=(.6, 1, 1), taper=.6, tail=1.2, layer="bang", fan=0, rows=(8, 5), up=(k * .25, 1, 0), thick=.15, ridge=.2, cols=2)
        # 胸前长束：发根压在鬓角底下，大面朝前
        f = st.front + (.8 if st.hooded else -.8)
        L("side_%s1" % n, [S(1.4, 15.0, -1.7, k), X(k * 8.35, 1.3, 12.2), X(k * 8.45, 1.4, 9.5), X(k * 8.5, 1.6, 7.0), X(k * 8.35, 2.1, 4.5), X(k * 7.8, 3.1, 2.0), X(k * 6.9, 4.8 + f * .3, -.6), X(k * 6.0, 6.8 + f * .7, -3.2), X(k * 5.85, 8.6 + f, -5.8), X(k * 6.6, 9.5 + f, -8.2),
                           X(k * 7.6, 10.2 + f, -10.0), X(k * 8.9, 10.8 + f, -11.0), X(k * 9.9, 11.0 + f, -10.6)], 3.1,
          two(k, ((1.6, 1, 1), (1.0, .64, .82, .9, .5))), prof=(.45, 1, 1, .95), taper=.5, tail=1.15, layer="side", fan=0, rows=(13, 12), up=(k * .8, 1, .1), thick=.4)
        L("side_%s2" % n, [S(.6, 13.4, -1.5, k), X(k * 8.9, 1.0, 10.8), X(k * 9.0, 1.2, 8.6), X(k * 9.1, 1.4, 6.0), X(k * 9.0, 2.0, 3.4), X(k * 8.6, 3.0, .8), X(k * 8.3, 4.2 + f * .3, -1.8), X(k * 8.6, 5.6 + f * .7, -4.4), X(k * 9.2, 6.9 + f, -6.6), X(k * 9.1, 8.0 + f, -8.8),
                           X(k * 8.0, 9.0 + f, -10.6), X(k * 6.6, 9.8 + f, -11.8), X(k * 5.5, 10.4 + f, -11.4)], 2.6,
          two(k, ((.9, .65, .82, -.8, .4), (1.5, 1, 1))), prof=(.45, 1, 1, .9), taper=.5, tail=1.15, layer="side", fan=0, rows=(13, 12), up=(k * .9, 1, .1), thick=.35)
        if st.hooded:                                                             # 帽领把它压在底下，只会从布里戳出一个尖
            continue
        L("side_%s3" % n, [X(k * 9.1, .6, 7.0), X(k * 9.4, .7, 4.4), X(k * 9.6, 1.0, 1.8), X(k * 9.6, 1.8, -.8), X(k * 9.2, 3.0 + f * .5, -3.2), X(k * 9.4, 4.0 + f, -5.4), X(k * 10.4, 4.8 + f, -7.2), X(k * 11.6, 5.4 + f, -7.6), X(k * 12.2, 5.7 + f, -6.7)], 1.5,
          layer="side", fan=0, taper=.4, tail=1.1, rows=(9, 10), up=(k * 1, 1, .1), thick=.2, prof=(.3, 1, .9), cols=2)

    # ---- 背后最外一层：从发旋一直落下去的大束，过了肩慢慢扭成大波浪，发尾分两尖 ----
    lead = lambda az, off=0.0: [R(az), ring(az, 2.3, off), ring(az, 4.6, off), A(az, 20.3, off), A(az, 18.5, off), A(az, 16.6, off), A(az, 14.7, off)]
    g = dict(prof=(.95, 1.0, 1.06, 1.02), tail=1.15, rows=(26, 24), thick=.26, ridge=.10)
    pair = lambda k, a: two(k, ((1.0, .60, .86, a, .4), (1.9, 1, 1)))
    for i, (a0, a1, z1, amp, ph, off, w, ln, an, tw) in enumerate([
            (84, 91, -27, 1.8, 0, .05, 5.4, 13, 170, -1), (102, 106, -39, 2.4, math.pi, .40, 6.2, 14, 175, 1), (121, 122, -31, 2.5, .3, .0, 6.4, 14, 185, -1), (140, 139, -43, 2.6, math.pi + .3, .45, 6.4, 14, 160, 1), (160, 158, -34, 2.6, .5, .05, 6.4, 14, 175, -1),
            (180, 180, -46, 2.6, math.pi + .4, .50, 6.6, 14, 160, 1), (-160, -158, -36, 2.6, .2, .05, 6.4, 14, 175, 1), (-140, -139, -41, 2.6, math.pi, .45, 6.4, 14, 165, -1), (-121, -122, -33, 2.5, .4, .0, 6.4, 14, 185, 1), (-102, -106, -37, 2.4, math.pi + .2, .40, 6.2, 14, 175, -1), (-84, -91, -29, 1.8, .2, .05, 5.4, 13, 170, 1)]):
        z1, k = ends(a1, z1)
        amp, ph = tide(a1, amp, .0)
        L("back_%d" % i, hook(fall(a0, a1, 12.6, z1, off, amp, ph, lam=(30, 21), lead=lead(a0, off), io=.18), ln - 3 * k, an, tw, .45), w, pair(tw, 1.6 * tw), **{**g, "rows": (15 if k > .5 else 20, 16)})

    # ---- 中层：一直压在外层底下，从梭子形的缝里和下沿露出来，一根一个尖 ----
    g = dict(prof=(.4, .95, 1.12, 1.15), tail=1.25, rows=(11, 19), cols=2, thick=.26, ridge=.13, layer="mid", fan=0)
    for i, (az, z0, z1, amp, ph, w, ln, an, tw, up) in enumerate([
            (94, 4, -43, 2.4, 2.4, 5.2, 14, 190, 1, .7), (112, 6, -36, 2.8, .4, 5.6, 15, 205, -1, .5), (131, 6, -49, 2.9, 2.9, 5.8, 15, 165, 1, .5), (150, 6, -40, 3.0, .2, 5.8, 15, 205, -1, .5), (170, 6, -52, 3.0, 3.3, 6.0, 15, 160, 1, .5),
            (-94, 4, -46, 2.4, 3.0, 5.2, 14, 190, -1, .7), (-112, 6, -39, 2.8, .1, 5.6, 15, 205, 1, .5), (-131, 6, -51, 2.9, 3.4, 5.8, 15, 160, -1, .5), (-150, 6, -43, 3.0, .6, 5.8, 15, 205, 1, .5), (-170, 6, -48, 3.0, 2.7, 6.0, 15, 170, -1, .5)]):
        z1, k = ends(az, z1)
        amp, ph = tide(az, amp, .8)
        L("mid_%d" % i, hook(fall(az, az, z0, z1, (-2.4, -1.7, -.9), amp, ph, lam=(28, 20), free=4, io=.16), ln - 3 * k, an, tw, up, 1.1, 9), w + .4, two(tw, ((1.0, .46, .80, 2.2, .5), (1.5, 1, 1))), **{**g, "rows": (8, 14) if k > .5 else g["rows"]})

    # ---- 里层：最宽最长的底，透过缝看得到的深色 ----
    deep = -64 if st.hooded else -57
    g = dict(prof=(.8, 1, 1.05, 1.0), tail=1.15, taper=.62, rows=(8, 10), cols=2, thick=.22, ridge=.08, layer="nape", fan=0)
    for i, (az, z0, z1, amp, w, ln, an, tw) in enumerate([
            (103, 3, -50, 1.9, 7.6, 11, 160, 1), (123, 3, deep, 2.0, 8.0, 12, 165, -1), (144, 3, -54, 2.0, 8.4, 12, 150, 1), (165, 3, -57, 2.0, 8.4, 12, 160, -1), (180, 4, -51, 2.0, 8.4, 12, 165, 1),
            (-103, 3, -52, 1.9, 7.6, 11, 165, -1), (-123, 3, -57, 2.0, 8.0, 12, 160, 1), (-144, 3, deep, 2.0, 8.4, 12, 155, -1), (-165, 3, -54, 2.0, 8.4, 12, 165, 1)]):
        z1, k = ends(az, z1)
        L("nape_%d" % i, hook(fall(az, az, z0, z1, (-4.0, -3.4, -2.2), amp, i * 1.9, lam=(28, 21), free=0, io=.15), ln, an, tw, .4), w, two(tw, ((1.1, .62, .86, 1.8, .3), (1.8, 1, 1))), **{**g, "rows": (6, 8) if k > .5 else g["rows"]})

    # ---- 压在最外面的几束大卷：根是个尖，贴着外层慢慢变宽，卷大半圈 ----
    g = dict(prof=(.02, .60, 1.0, 1.12), tail=1.2, fan=0, thick=.24, ridge=.14, rows=(9, 18), cols=2, layer="mid")
    for i, (az, z0, z1, w, ln, an, tw) in enumerate([
            (121, 0, -31, 4.0, 16, 230, 1), (-120, -2, -28, 4.0, 16, 230, -1), (149, -5, -38, 4.2, 17, 225, -1), (-150, -3, -36, 4.2, 17, 225, 1), (172, 3, -27, 3.8, 16, 235, 1), (-171, -9, -43, 4.2, 17, 220, -1), (135, -15, -47, 4.0, 16, 215, -1), (-133, -15, -46, 4.0, 16, 215, 1)]):
        z1, k = ends(az, z1)
        amp, ph = tide(az, 3.1, 1.5)
        L("curl_%d" % i, hook(fall(az, az, min(z0, z1 + 14), z1, (.0, .7, 1.3), amp, ph, lam=(24, 18), free=8, io=.18), ln - 3 - 2 * k, an - 65, tw, .3, 1.5, 10), w + .8, two(tw, ((1.0, .40, .78, 2.4, .4), (1.3, 1, 1))), **g)

    # ---- 一层层往外甩的发尾：剪影两侧那一串钩子就靠它们，一束比一束低；要宽，细了远看只剩墨线 ----
    g = dict(prof=(.02, .70, 1.05, 1.1), tail=1.3, fan=0, thick=.24, ridge=.14, rows=(9, 15), cols=2, layer="mid")
    head = 0 if st.hooded else 9                                                  # 戴帽子时从帽子下沿外面起，不从帽子布里戳出来
    for i, (az, z0, z1, off, w, ln, an, turn, up) in enumerate([
            (90, 9, -9, 1.2, 3.0, 11.0, 165, -.3, 1), (-92, 9, -6, 1.1, 2.9, 11.0, 170, .3, 1), (97, 6, -18, 1.4, 4.2, 13, 170, -.35, 1), (-96, 6, -15, 1.4, 4.1, 13, 175, .35, 1),
            (92, 0, -27, 1.5, 5.2, 15, 180, -.3, 1), (-93, -1, -24, 1.5, 5.2, 15, 180, .3, 1), (99, -8, -36, 1.5, 5.6, 16, 190, .4, 1), (-99, -8, -34, 1.5, 5.6, 16, 185, -.4, 1),
            (91, -13, -44, 1.0, 5.6, 15, 195, .3, .9), (-91, -13, -42, 1.0, 5.6, 15, 195, -.3, .9), (110, -18, -50, 1.2, 5.4, 15, 185, -.6, .8), (-110, -18, -51, 1.2, 5.4, 15, 180, .6, .8),
            (171, 8, -17, 1.3, 3.0, 12.0, 175, .5, 1), (-158, 6, -24, 1.4, 3.4, 13, 175, -.5, 1)]):
        z1, k = ends(az, z1)
        tw = 1 if turn > 0 else -1
        L("flick_%d" % i, hook(fall(az, az, min(z0, head), z1, (-.4, .7, off), 1.8, i * 1.3, lam=(24, 18), free=4, io=.4), ln, an, turn, up, 1.05, 9), w, two(tw, ((1.0, .55, .84, 1.6, .5), (1.8, 1, 1))) if w > 4 else ((1, 1, 1),), **g)

    # ---- 细碎的飞丝 ----
    g = dict(taper=.45, fan=0, prof=(.4, 1, 1), thick=.03, ridge=.5, rows=(9, 10), cols=2, layer="wisp")
    wisps = [(.24, hook(fall(86, 90, 9, -4, (-.6, .8, 2.4), 1.0, 1.0, free=12), 9, 170, .3, 1)), (.24, hook(fall(-86, -90, 8, -8, (-.6, .8, 2.4), 1.0, 2.0, free=12), 9, 175, -.3, 1)),
             (.26, hook(fall(110, 106, -6, -30, (-.6, 1.6, 3.2), 1.6, 2.5), 10, 180, .3, 1)),
             (.26, hook(fall(-112, -108, -8, -28, (-.6, 1.6, 3.2), 1.6, .8), 10, 180, -.3, 1))]
    if not st.hooded:
        wisps += [(.24, hook(fall(170, 172, 10, -1, (-.6, .7, 1.8), 1.0, .6, free=14), 8, 160, .4, 1)), (.24, [F(-2.4, 18.6, -.4), F(-3.4, 17.0, .7), F(-4.2, 14.6, 1.2), F(-4.6, 12.0, 1.1), F(-4.4, 9.8, .3), F(-3.7, 8.3, -.8)]), (.22, [F(3.4, 18.2, -.4), F(4.6, 16.4, .6), F(5.6, 14.0, 1.0), F(6.0, 11.6, .8), F(5.9, 9.8, .0)])]
    for i, (w, p) in enumerate(wisps):
        L("wisp_%d" % i, p, w, **g)
    return out


def tuft(st):
    """头顶的大呆毛：从根往上，绕一个大圈落到右前方，尖往回勾。坐标是相对根的 (x, d, z)，正面、侧面两张图合起来量的。"""
    o = np.array(st.tuft or TUFT[st.hooded], float)
    p = np.array([(-.15, .1, -2.2), (0, 0, -1.0), (.35, -.15, .8), (.6, -.05, 2.7), (.25, .8, 4.5), (-1.2, 2.1, 5.8), (-3.5, 3.8, 6.2), (-6.1, 5.7, 5.3), (-8.4, 7.4, 3.6), (-10.0, 8.4, 1.6), (-10.1, 8.2, .1), (-9.0, 7.3, -.6), (-7.6, 6.2, -.3)])
    return [H.Lock("ahoge_big", [o + q * st.tuft_size for q in p], 1.35 * st.tuft_size, fan=0, prof=(.55, .75, 1, 1), taper=.36, tail=1.35, thick=.16, ridge=.34, rows=(12, 20), cols=3, layer="ahoge", up=(.62, .78, .15), shine=(.34, 1.6))]


@functools.lru_cache(4)
def compose(st):
    """全部发束（厘米）和它们在图集里的位置；build 和 mats 都从这里取。"""
    sh, sk = shell_of(st), H.Skull(who_deepseek.FACE.face)
    ms = []
    for L in cut(sh, st) + tuft(st):
        m = H.solid(sh, L, sk)
        if L.up is None or L.layer == "side":
            near = np.where(m["back"] > 0, *((.38, .5) if L.layer == "bang" else (.22, .34)))
            if not L.fan:
                near = near - .75 * (1 - H.smooth(m["u"] / .16))
            for _ in range(3):                                                    # 不穿进头皮和脸
                d, n = sk.sd(m["v"])
                m["v"] = m["v"] + n * np.clip(near - d, 0, None)[:, None] * (m["v"][:, 2:3] > 1.5)
        ms.append(m)
    ms.append(H.scalp(sh, sk, ((0, 16.6), (30, 16.2), (48, 15.0), (60, 12.6), (70, 9.4), (80, 6.0), (96, 4.6), (110, 4.0), (126, 3.6), (145, 3.2), (180, 3.0))))
    H.pack(ms, st.size)
    H.occlude(ms, step=.8)
    return sh, sk, ms


# ---- 飘动链 -------------------------------------------------------------------------------------------
def chains(ms, st, n=6):
    """背后按方位分 st.chains 条、每条 n 节，胸前左右各一条 3 节，整束归一条链。
    同一条链里长短不齐，按高度对节，不按比例：同一高度的头发弯得一样，才不会互相穿。返回 {链名: (各节端点, {束号: 每个顶点走到第几节})}。"""
    g = {}
    for i, m in enumerate(ms):
        L, fr = m["lock"], m["frame"]
        if fr is None or L.layer in ("bang", "ahoge"):
            continue
        if L.layer == "side":
            name = "side_" + ("l" if fr.C[-1, 0] > 0 else "r")
        else:
            c = fr.C[fr.C[:, 2] < -4] if (fr.C[:, 2] < -4).any() else fr.C[-20:]
            name = "hair_%d" % np.clip(((math.degrees(math.atan2(c[:, 0].mean(), c[:, 1].mean() + 6)) % 360) - 98) / 164 * st.chains, 0, st.chains - 1)
        g.setdefault(name, []).append((i, fr, np.minimum.accumulate(fr.C[:, 2]), L.width))
    out = {}
    for name, q in sorted(g.items()):
        side = name[:4] == "side"
        k = 3 if side else n
        top = 3.0 if side else -3.0 if st.hooded else 1.5                         # 帽子里面的一截跟着头，不在里面乱晃
        low = [z[-1] for _, _, z, _ in q]
        lv = np.linspace(top, min(low) if side else np.mean(sorted(low)[:3]), k + 1)
        P = []
        for z in lv:
            w = [(a * (.15 if zz[-1] > z + .01 or zz[0] < z else 1), fr.at(np.interp(-z, -zz, fr.u))[0]) for _, fr, zz, a in q]
            P.append(sum(a * p for a, p in w) / sum(a for a, _ in w))
        P = np.array(P)
        P[:, 2] = lv
        out[name] = (P, {i: np.interp(-np.interp(ms[i]["u"], fr.u, zz), -lv, np.arange(k + 1.0)) - np.clip(np.interp(ms[i]["u"], fr.u, zz) - top, 0, None) / (lv[0] - lv[1]) for i, fr, zz, _ in q})
    return out


def springs(ch, ids, ms):
    o = np.concatenate([[0], np.cumsum([len(ms[i]["v"]) for i in ids])])
    out = []
    for name, (P, q) in ch.items():
        n = len(P) - 1
        w = np.zeros((n + 1, o[-1]))
        for k, i in enumerate(ids):
            if i in q:
                w[:n, o[k]:o[k + 1]] = [np.clip(q[i] - j + .5, 0, 1) for j in range(n)]
        if w.any():
            feel = dict(kind="hair", stiff=.60, drag=.44, gravity=.22, radius=.018, limit=34) if name[:4] == "hair" else None
            out.append(dict(name=name, parent="Head", points=[tuple(map(float, p)) for p in head.world(P, CHIN)], w={j: w[j] - w[j + 1] for j in range(n)}, feel=feel))
    return out


def build(b=None, st=None):
    st = st or Style()
    sh, _, ms = compose(st)
    ch, out = {**chains(ms, st), **H.chains([m for m in ms if m["lock"].layer == "ahoge"])}, []
    a = next(i for i, m in enumerate(ms) if m["lock"].layer == "ahoge")
    ch["ahoge_big"] = (ch["ahoge_big"][0], {a: ch["ahoge_big"][1][0]})
    for name, layers, ink in (("hair_cap", ("scalp",), 0), ("hair", ("bang", "side", "top", "mid", "nape"), st.ink_w), ("hair_ahoge", ("ahoge",), st.ink_w), ("hair_wisp", ("wisp",), st.ink_w * .35)):
        ids = [i for i, m in enumerate(ms) if m["lock"].layer in layers]
        g = [ms[i] for i in ids]
        v, f = mesh.join([(m["v"], m["f"]) for m in g])
        nn = np.concatenate([H.shading(sh, m, .42 if m["lock"].layer in ("bang", "side", "ahoge", "wisp", "scalp") else SOFT) for m in g])
        out.append(Part(name, head.world(v, CHIN), f, "hair_deepseek", np.concatenate([m["tex"] for m in g]), ink, st.ink, bones={"Head": np.ones(len(v))},
                           springs=springs(ch, ids, ms), normals=nn, thin=np.concatenate([m["thin"] for m in g])))
    return out


# ---- 贴图 ---------------------------------------------------------------------------------------------
def tint(st, m, grey):
    """把灰阶换成蓝色：这一点有多高决定本色，灰的往发丝线压，亮的往高光提。"""
    from scipy.ndimage import map_coordinates
    L = m["lock"]
    h, w = grey.shape[:2]
    q = m["maps"][..., 0]
    z = map_coordinates(q, np.meshgrid(np.linspace(0, q.shape[0] - 1, h), np.linspace(0, q.shape[1] - 1, w), indexing="ij"), order=1)
    if L.layer == "side":                                                         # 胸前两缕短，到尖上也要走到青蓝
        z = np.where(z < 5, 5 + (z - 5) * 2.6, z)
    hs = np.array([a for a, _ in st.ramp], float)[::-1]
    cs = np.array([H.rgb(c) for _, c in st.ramp])[::-1]
    base = np.stack([np.interp(z, hs, cs[:, j]) for j in range(3)], -1)
    base = np.clip(base * (1 + .11 * (np.random.default_rng(sum(map(ord, L.name)) * 13).uniform() - .5)), 0, 1)        # 每束深浅错开一点，大片才分得出束
    v = grey.mean(-1, keepdims=True)
    if L.layer in ("top", "mid", "nape"):                                           # 垂下来的那一截画成一绺一绺的：几根长长的暗线顺着弯走，靠边压深，中间提亮
        g = np.random.default_rng(sum(map(ord, L.name)) * 5 + 1)
        wc, x = max(L.width, .5), (np.arange(w) + .5) / w
        low = H.smooth((6 - z) / 14)[..., None]
        v = v * (1 - .16 * low * H.smooth((np.abs(2 * x - 1) - .50) / .50)[None, :, None])
        v = v - .30 * low * H.strokes(g, w, h, wc, max(int(wc / .85), 2), .11, (.30, .75))[..., None]
        v = v - .14 * low * H.strokes(g, w, h, wc, int(wc / .30) + 1, .07, (.10, .35))[..., None]
        v = v + .16 * low * H.strokes(g, w, h, wc, max(int(wc / 1.1), 1), .34, (.16, .40))[..., None]
    lo, hi = np.clip((v - .10) / .40, 0, 1) ** (1.3 if L.layer in ("mid", "nape") else .95), np.clip((v - .50) / .36, 0, 1.25)
    deep = base * .30 + H.rgb(st.line) * .70
    col = deep + (base - deep) * lo
    col = col + (base * .38 + H.rgb(st.gloss) * .62 - col) * hi
    if L.layer == "bang" and L.name[:4] == "bang":
        t = H.smooth((np.arange(h) / h - .52) / .48)[:, None, None]
        col = col + (H.rgb(st.bang_tip) - col) * t * .62
    return col


def paint(st, path):
    from PIL import Image
    _, _, ms = compose(st)
    S = st.size
    img = np.tile(H.rgb(st.ramp[0][1]), (S, S, 1))
    for i, m in enumerate(ms):
        x, y, w, h = m["rect"]
        img[y - 5:y + h + 5, x - 5:x + w + 5] = np.pad(tint(st, m, H.paint_lock(GREY, m, w, h, 40 + i)), ((5, 5), (5, 5), (0, 0)), mode="edge")
    Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype("uint8"), "RGB").save(path)
    return path


def mats(texdir, st=None):
    st = st or Style()
    os.makedirs(texdir, exist_ok=True)
    return {"hair_deepseek": Mat("#FFFFFF", st.shade, paint(st, texdir + "/hair_deepseek.png"), kind="hair", edge=.44)}
