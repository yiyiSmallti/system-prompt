"""中年和老年男性的发型（顺带几个戴帽子的年轻人和男孩）。发束、贴图、明暗都用 hair.py 的，这里只管外壳、走向和配色。

    closet.outfit(cuts_man=dict(st=cuts_man.WEAR["guard"]), ...)       # 部件 hair_cap、hair、hair_wisp、hair_tie，材质键 hair、hair_tie

四种底子，Style.cut 选：short 从发旋往四周落的短发；slick 从发际线往后梳；tied 往后拢成一束扎在脑后；buzz 一根根立着的寸头。
外壳不是写死的表：thick 四个数是头顶、前、侧、后的头发厚度（1 等于男主角那么蓬），从头骨往外长，所以改厚薄不会露头皮。
戴帽子的写 hat=(前沿高度, 后沿高度, 留多厚)：帽沿以上整个压进这个厚度里，帽子按头骨加这个厚度做就不会穿；帽沿以下照常蓬开。
单位厘米，坐标 (x, d, z) 和 hair.py 一样；方位 0 是正前，正数在人物左侧。
"""
import functools
import math
import os
from dataclasses import dataclass, replace

import numpy as np
from scipy.interpolate import PchipInterpolator

import hair
import head as H
import mesh
from cut_boy import SHELL_BOY
from hair import CHIN, Lock, curl, rgb, smooth, unit
from parts import Mat, Part

# 发际线：(方位, 高度)
LINE = ((0, 16.8), (30, 16.5), (46, 16.0), (58, 13.6), (70, 11.0), (80, 9.9), (96, 9.2), (106, 7.4), (126, 5.6), (145, 4.8), (180, 4.6))
LINE_OLD = ((0, 16.3), (12, 16.4), (26, 16.9), (38, 16.3), (50, 14.0), (62, 11.6), (72, 10.3), (80, 9.7), (96, 9.2), (106, 7.4), (126, 5.6), (145, 4.8), (180, 4.6))      # 两边额角往上退
LINE_PART = ((0, 18.9), (6, 18.0), (14, 17.0), (28, 16.5), (46, 16.0), (58, 13.6), (70, 11.0), (80, 9.9), (96, 9.2), (106, 7.4), (126, 5.6), (145, 4.8), (180, 4.6))      # 中间分开露额头的，正中抬高
LINE_CROP = ((0, 12.7), (30, 12.6), (46, 12.5), (56, 12.2), (62, 11.0), (68, 7.8), (74, 7.0), (80, 7.6), (88, 9.0), (96, 9.2), (106, 7.4), (126, 5.6), (145, 4.8), (180, 4.6))      # 推子推出来的直角鬓


@dataclass(frozen=True)
class Style:
    cut: str = "short"
    # ---- 颜色 ----
    dark: str = "#23242F"                # 根部和暗处
    mid: str = "#383A49"                 # 大面
    tip: str = "#4C4F62"                 # 发梢
    gloss: str = "#7A7F98"               # 天使环
    line: str = "#191A22"                # 发丝线
    warm: str = "#6A5862"                # 刘海尖透出来的肤色
    shade: str = "#CFCEE2"               # 背光面，乘在贴图上
    ink: str = "#15141B"
    ink_w: float = .0008
    ring: tuple = (16.4, 2.2)            # 天使环的高度、齿长
    fleck: tuple = None                  # 夹杂的另一种发色 (颜色, 多浓)：花白
    roots: tuple = None                  # 漂染后长出来的发根 (颜色, 多长)
    under: str = None                    # 两侧和后颈推短的那一截另给颜色
    tie: str = "#2B2A33"                 # 发圈
    # ---- 外壳 ----
    thick: tuple = (1., 1., 1., 1.)      # 头顶、前、侧、后
    low: tuple = None                    # 长发垂到肩上的那一段另给外壳：((高度, 前深, 半宽, 后深), …)，从高到低
    hat: tuple = None
    line_at: tuple = LINE
    neck: float = 1.28                   # 本人脖子有多粗（shape.neck[0]），后颈的头发按它让开
    # ---- 走向 ----
    bangs: tuple = ()                    # (发根方位, 发尖方位, 发尖高度, 宽, 几个尖, 发尖离外壳多远)
    part: float = 1.4                    # 刘海从什么时候开始往两边分：越小分得越早，额头露得越多
    side: float = 7.0                    # 耳朵前面的头发到多低
    burn: float = 6.2                    # 鬓角到多低
    ear: float = 9.0                     # 盖到耳朵哪里，9 以上整只露着
    crown: float = 9.6                   # 后脑最外一层到多低，0 不要这一层
    middle: float = 6.6                  # 第二层
    nape: float = 4.6                    # 后颈
    flare: float = 26                    # 发尾往外翘几度
    tufts: tuple = ()                    # 搭在最外面往外翘的几撮：(方位, 高度, 长, 翘多少, 宽)
    spikes: tuple = ()                   # 从里面立起来、尖往一边倒的几撮：(方位, 高度, 长, 往哪个方位倒, 宽)
    wisps: tuple = ()                    # 飞丝：(方位, 从多高, 到多高, 离开多远)
    end: float = 6.0                     # slick：往后梳的发尾到多低
    rise: float = .5                     # slick、tied：从发际线起每走一厘米鼓高多少，越大额前拱得越高
    knot: tuple = (-11.2, 11.0)          # tied：扎在哪里 (d, z)
    tail: tuple = ()                     # tied：尾巴的走向，相对发圈的 (d, z)
    puff: float = 1.0                    # tied：尾巴多蓬
    loose: tuple = ()                    # 散下来的几缕：(方位, 从多高, 到多高, 宽, 往外甩几度, 离外壳)
    chains: int = 0                      # 后面分几条飘动链；短发不用
    seed: int = 1
    size: int = 1024


# ---- 外壳 ---------------------------------------------------------------------------------------------
_S = H.Surface(H.RINGS)
_R = np.linspace(0, 17, 700)
_PROFILE = {th: np.concatenate([_S.base(np.full(700, th), _R), [H.POLE_TOP]]) for th in (0, 90, 180)}


def mould(st):
    """从头骨往外按 thick 长出外壳表。hat 以上收到只剩 room。"""
    T = SHELL_BOY.copy()
    top, *reg = st.thick
    zs, hs = [], []
    for (col, th, i, s), k in zip(((1, 0, 1, 1), (2, 90, 0, 1), (3, 180, 1, -1)), reg):
        Q = _PROFILE[th][:, [i, 2]] * [s, 1]
        P = np.stack([T[:, col] * s, T[:, 0]], -1)
        q = Q[np.linalg.norm(P[:, None] - Q[None], axis=-1).argmin(1)]
        q[0 if col != 2 else 0] = q[0]
        g = P - q
        w = smooth((T[:, 0] - 16.5) / 4)
        kk = k * (1 - w) + top * w
        new = q + g * kk[:, None]
        if st.hat:
            z0 = {1: st.hat[0], 2: (st.hat[0] + st.hat[1]) / 2, 3: st.hat[1]}[col]
            tight = q + unit(g) * np.minimum(np.linalg.norm(new - q, axis=1), st.hat[2])[:, None]
            w = smooth((T[:, 0] - z0 + 3.4) / 4.0)[:, None]
            new = new * (1 - w) + tight * w
        low = T[:, 0] < 6                                                         # 头骨在这里已经收进脖子，跟着上面一行的增减走
        j = int(np.argmin(np.abs(T[:, 0] - 6)))
        new[low] = P[low] + (new[j] - P[j]) * [1, 0] * np.interp(T[low, 0], [-6, 6], [.4, 1])[:, None]
        zs.append(new[:, 1]), hs.append(new[:, 0] * s)
    z = np.maximum.accumulate(np.mean(zs, 0) + np.arange(len(T)) * 1e-4)
    out = T.copy()
    out[:, 0] = z
    for col, a, h in zip((1, 2, 3), zs, hs):
        o = np.argsort(a)
        out[:, col] = np.interp(z, a[o], h[o])
    out[-1] = (max(max(a.max() for a in zs), z[-2] + .06), 1.6, 0, 1.6, 1.6)
    keep = np.concatenate([[True], np.diff(out[:, 0]) > .03])
    out = out[keep]
    if st.low:
        a = np.array(sorted(st.low), float)
        up = out[out[:, 0] > a[-1, 0] + 1.2]
        out = np.concatenate([[[z, f, w, b, -1.9] for z, f, w, b in a], up])
    return hair.Shell(out)


class Comb:
    """一把梳子：在外壳上给落点，收集发束。"""

    def __init__(self, st, sh, sk):
        self.st, self.sh, self.sk, self.top = st, sh, sk, sh._q[:, 0].max()
        self.g, self.out = np.random.default_rng(st.seed), []
        self.line = PchipInterpolator(*np.array(st.line_at, float).T)

    def L(self, name, path, width, tips=1, k=1, split=.62, **o):
        """tips 给数字就用现成的几种分叉；split 是从多长的地方开始分叉收尖，长的束要晚一点，不然收成冰锥；k 为 -1 时左右反过来。"""
        if isinstance(tips, int):
            j = self.g.uniform(.92, 1.08, 4)
            tips = {1: ((1, 1, 1),),
                    2: ((1.0, split * j[0], split + (1 - split) * .6, -.55 * j[1], .2), (2.0, 1, 1)),
                    3: ((.9, split * .96 * j[0], split + (1 - split) * .5, -.55 * j[1], .15), (1.8, 1, 1), (1.0, split * 1.06 * j[2], split + (1 - split) * .68, .5 * j[3], .15))}[tips]
        t = [tuple(q) + (0,) * (5 - len(q)) for q in tips]
        if k < 0:
            t = [(q[0], q[1], q[2], -q[3], q[4]) for q in t[::-1]]
        self.out.append(Lock(name, path, width, tuple(t), **o))

    def fall(self, a0, a1, z1, off=(.1, .2), root=-1.3, power=1.4):
        """从发旋放射、贴着外壳落到高度 z1，方位由 a0 慢慢偏到 a1。"""
        z = [self.top - t for t in (.43, 1.7, 3.8, 6.4, 9.2, 12.0, 14.6, 17)]
        z = [q for q in z if q > z1 + 1.2] + [z1]
        t = [(z[0] - q) / max(z[0] - z1, .1) for q in z]
        return [self.sh.root(a0, .22, root)] + [self.sh.at(a0 + (a1 - a0) * u ** power, q, off[0] + (off[1] - off[0]) * u + (.22 if i == 0 else 0)) for i, (q, u) in enumerate(zip(z, t))]

    def skin(self, d, z, off, k=1):
        """贴在脸侧：前后位置 d、高度 z 处的皮肤，抬高 off。"""
        P = self.sk.p
        i = np.argmin((P[:, 1] - d) ** 2 + (P[:, 2] - z) ** 2 + 99 * (P[:, 0] < 1))
        p = np.array([P[i, 0], d, z]) + self.sk.nrm[i] * off
        return p * [k, 1, 1]

    def scalp(self, az, z, off):
        """头皮上方位 az、高度 z 的点。"""
        a = abs((az + 180) % 360 - 180)
        q = _S.base(np.full(700, a), _R)
        p = q[np.argmin(np.abs(q[:, 2] - z))].copy()
        p[0] = abs(p[0])
        p = p + self.sk.sd(p[None])[1][0] * off
        return p * [1 if (az + 180) % 360 - 180 >= 0 else -1, 1, 1]

    def drape(self, pts, off, n=9, rise=None):
        """几个大概的落点连成线，再压到离外壳 off 的地方。off 是沿线的几个值；rise 是从发际线起每走一厘米最多离头皮多高，慢慢鼓起来才不会顶出一道檐。"""
        P = mesh.catmull(np.array(pts, float), n)
        o = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(off)), off)
        for _ in range(5):
            d, nn = self.sh.sd(P)
            P = P - nn * (d - o)[:, None]
        if rise:
            for _ in range(2):
                s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
                d, nn = self.sk.sd(P)
                P = P - nn * np.clip(d - (.42 + rise * s), 0, None)[:, None]
        return list(P)

    def way(self, az, up=0.0):
        return (math.sin(math.radians(az)), math.cos(math.radians(az)), up)

    # ---- 几种底子共用的几块 ----
    def bangs(self):
        for i, (a0, a1, z1, w, n, off) in enumerate(self.st.bangs):
            self.L("bang_%d" % i, self.fall(a0, a1, z1, (.05 + .28 * (i % 2), off), power=self.st.part), w, n, 1 if a1 >= a0 else -1,
                   split=.68, layer="bang", fan=11, prof=(1, 1, 1.03, .96, .78), tail=1.25, rows=(8, 5))

    def temples(self, front=True):
        st, sh = self.st, self.sh
        for k, n in ((-1, "r"), (1, "l")):
            z = st.side
            if front:
                self.L("temple_" + n, [sh.root(k * 58, .22, -1.3), sh.at(k * 56, self.top - .5, .1), sh.at(k * 56, self.top - 2.6, .15), sh.side(4.2, self.top - 5, .1, k), sh.side(4.0, 15.6, 0, k),
                                       sh.side(3.7, 13.4, -.25, k), self.skin(3.5, 13.4 - (13.4 - z) * .32, 1.0, k), self.skin(3.3, 13.4 - (13.4 - z) * .62, .7, k), self.skin(3.1, z, .4, k)], 5.4, 3, k,
                       prof=(1, .97, .94, .9, .84), tail=1.2, layer="side", rows=(9, 5), hug=(.45, .9))
            self.L("burn_" + n, [sh.at(k * 66, 14.6, -1.3), sh.at(k * 68, 12.8, -1.0), self.skin(1.9, 11, .75, k), self.skin(1.7, 9.2, .5, k), self.skin(1.6, (st.burn + 9.2) / 2, .34, k), self.skin(1.7, st.burn, .2, k)], 2.5, 2, k,
                   prof=(1, 1, .9), taper=.6, tail=1.3, thick=.16, ridge=.16, fan=0, rows=(4, 4), layer="mid", hug=(.25, .6))
            e = st.ear                                                            # 耳朵上面往后扫的一束
            self.L("ear_" + n, curl([sh.root(k * 74, .22, -1.3), sh.at(k * 74, self.top - .5, .2), sh.at(k * 75, self.top - 2.8, .3), sh.side(1.0, max(17.0, e + 6.8), .3, k), sh.side(.4, max(14.4, e + 4.7), .25, k), sh.side(-.9, e + 2.6, .15, k),
                                     sh.side(-2.6 + .9 * (e > 10), e + .8 * (e < 10), .1, k)], 3.6 if e < 10 else 2.4, st.flare * (1.1 if e < 10 else .5), (k * .75, -.9, .1)), 5.2 if e < 10 else 4.4, 3, -k, prof=(1, 1, 1, .92, .8), tail=1.2, rows=(8, 5))
            y = [13.2 - (15.4 - e) * q for q in (.3, .55, .78, 1)]
            self.L("over_ear_" + n, [sh.at(k * 64, 15.4, -1.4), sh.at(k * 72, 13.2, -1.0), sh.side(.6, y[0], -.7, k), sh.side(-1.0, y[1], -.55, k), sh.side(-2.6, y[2], -.5, k), sh.side(-4.0, y[3], -.4, k)], 3.6, 2, -k,
                   prof=(1, 1, .95), tail=1.15, thick=.25, ridge=.22, layer="mid", fan=0, rows=(5, 5))

    def back(self, crown=True):
        """后脑一层压一层：最外一层从发旋落下来，底下两层只露发尾。"""
        st, g = self.st, self.g
        for i, (a, more, lean) in enumerate(((95, .6, 4), (-96, -.2, -8), (114, -1.0, 11), (-116, 1.3, -5), (136, 1.2, 8), (-137, -.8, -13), (158, -.9, 14), (-160, .9, -4), (181, .2, 9)) if crown and st.crown else ()):
            z, s = st.crown + more, 1 if a > 0 else -1                             # 高低、斜向都错开，不然像一圈栅栏
            self.L("crown_%d" % i, curl(self.fall(a - 3 * s, a + lean, z, (.05 + .2 * (i % 3), .1 + .25 * (i % 3))), 3.8, st.flare + g.uniform(-6, 10), self.way(a + lean * 1.8)), 5.4, 2 + i % 2, 1 if lean > 0 else -1,
                   split=.76, tail=1.15, rows=(8, 5), prof=(1, 1, 1, .95, .82))
        for i, a in enumerate((101, -102, 121, -122, 142, -141, 162, -163, 180)):
            z, s, lv = st.middle + g.uniform(-.9, .9) + (1.0 if abs(a) < 110 else 0), 1 if a > 0 else -1, (-.35, -.6)[i % 2]
            self.L("mid_%d" % i, curl([self.sh.at(a - 6 * s, 16.0, -1.9), self.sh.at(a - 4 * s, 12.8, -1.5), self.sh.at(a - 2 * s, z + 2.6, lv - .7), self.sh.at(a, z, lv)], 4.4 if st.low else 2.7, st.flare * .8, self.way(a + (g.uniform(-20, 20) if st.low else 0))), 4.6, 2, 1 if i % 3 else -1,
                   prof=(1, 1, .95, .82), taper=.44, tail=1.15, layer="mid", fan=0, rows=(5, 5))
        for i, a in enumerate((116, -117, 133, -134, 150, -151, 167, -168, 183)):
            z, lv = st.nape + g.uniform(-.35, .35) + (.6 if abs(a) < 125 else 0), (-.5, -.8)[i % 2]
            self.L("nape_%d" % i, [self.sh.at(a, 10, -2.4), self.sh.at(a, 7.8, -1.7), self.sh.at(a, z + 1.2, lv - .3), self.sh.at(a + g.uniform(-3, 3), z, lv), self.sh.at(a + g.uniform(-7, 7), z - 1.5, lv + .05)], 3.8, 2, 1 if i % 2 else -1,
                   prof=(1, 1, .95, .85), taper=.42, tail=1.2, thick=.3, layer="nape", fan=0, rows=(4, 4))

    def extras(self):
        st, sh = self.st, self.sh
        for i, (a, z, l, ang, w) in enumerate(st.tufts):
            self.L("over_%d" % i, curl(self.fall(a * .96, a, z, (.3, .55), -1.5), l * 1.08, ang * 1.25, self.way(a, float(np.interp(z, [14, 18, 21], [.1, .5, 1.6])))), w, 1 if w < 2.6 else 2, 1 if i % 2 else -1, taper=.34, tail=1.15, thick=.45, prof=(1, 1, .9), rows=(6, 5), cols=2 if w < 2.6 else 3, fan=5 if z > 15.5 else 9)
        for i, (a, z, l, to, w) in enumerate(st.spikes):
            p = sh.at(a, min(z, self.top - 1.1), -.35)
            nn, t = sh.sd(p[None])[1][0], np.array(self.way(to))
            t = unit(t - nn * (nn @ t))
            path = [p - nn * .5 - t * l * .55, p - t * l * .2 + nn * .12, p + t * l * .20 + nn * l * .20, p + t * l * .54 + nn * l * .38, p + t * l * .95 + nn * l * .42]
            self.L("spike_%d" % i, path, w, 2 if w > 2.3 else 1, 1 if i % 2 else -1, fan=0, split=.5, prof=(.8, 1, .95), taper=.45, tail=1.2, thick=.4, ridge=.25, rows=(4, 4), cols=2, up=tuple(unit(nn - t * .35)))
        for i, (a, z, z1, w, ang, off) in enumerate(st.loose):
            s = 1 if a > 0 else -1
            zs = np.linspace(z, z1, 5)
            self.L("loose_%d" % i, curl([sh.at(a - 6 * s, z + 2.4, -1.4)] + [sh.at(a, q, off - .9 * (1 - j / 4) ** 2) for j, q in enumerate(zs)], 2.6 + w * .95, ang * 1.5, self.way(a + 8 * s)), w, 1 if w < 2 else 2, s,
                   fan=0, prof=(.8, 1, .95), taper=.4, tail=1.15, thick=.3, ridge=.3, rows=(6, 6), cols=2 if w < 2 else 3, layer="side" if abs(a) < 90 else "mid")
        for i, (a, z0, z1, h) in enumerate(st.wisps):
            zs = np.linspace(z0, z1, 5)
            self.L("wisp_%d" % i, [sh.at(a + 2 * j, q, o) for j, (q, o) in enumerate(zip(zs, (-.2, h * .8, h, h * .8, h * .3)))], .24, 1,
                   taper=.45, fan=0, prof=(.4, 1, 1), thick=.03, ridge=.5, rows=(6, 6), cols=2, layer="wisp")

    # ---- 四种底子 ----
    def short(self):
        self.temples()
        self.back()
        self.bangs()
        self.extras()

    def swept(self, a, to, end, z_mid=None, off=(0, .1), n=10):
        """从额前方位 a 的发际线往后，经头顶落到后面方位 to、高度 end。"""
        s, b = 1 if a >= 0 else -1, abs(a)
        x = np.interp(b, [0, 13, 27, 42, 58, 75], [0, 1.9, 3.9, 6.0, 8.0, 9.2])
        z = np.interp(b, [0, 13, 27, 42, 58, 75], [23, 22.7, 21.6, 18.8, 14.8, 12.0])
        z0 = float(self.line(b))
        back = self.sh.at(to + (6 if a >= 0 else -6) * (b > 50), max(end + 6, 12) if b < 50 else end + 3.5)
        body = self.drape([self.scalp(a, z0 + .3, .6), (s * x, -1.8, z), back, self.sh.at(to, end)], off, n, self.st.rise)
        return [self.scalp(a, z0 - .15, -.30)] + body

    def slick(self):
        st, g = self.st, self.g
        long = st.low is not None
        o = dict(fan=0, prof=(.55, 1, 1, 1, 1 if long else .9), tail=1.15, thick=.30, ridge=.2)
        for i, (a, to, more) in enumerate(((0, 184, 0), (13, 171, 1.4), (-13, -164, .5), (27, 160, -.4), (-27, -152, 1.6), (42, 143, 1.2), (-42, -141, -.3), (57, 128, .2), (-57, -124, 1.5), (73, 111, 1.4), (-73, -108, .6))):
            e = st.end + more * (1.3 if long else .9)
            way = self.way(to + (g.uniform(-24, 24) if long else 0))
            self.L("swept_%d" % i, curl(self.swept(a, to, e, off=(.0 + .2 * (i % 2), .05 + .22 * (i % 2))), g.uniform(4.2, 5.8) if long else 3.2, st.flare + g.uniform(-14, 14) * (1 if long else .4), way), 4.5 if abs(a) < 50 else 4.9,
                   3 if long else 2 + i % 2, 1 if a * (-1) ** i > 0 else -1, split=.82 if long else .80, rows=(11, 6), **o)
        o.update(thick=.22, prof=(.6, 1, 1, .9, .7), cols=2, rows=(11, 4))
        for i, (a, to) in enumerate(((6, 178), (-7, -171), (20, 164), (-19, -156), (34, 150), (-35, -147), (50, 134), (-49, -131))):             # 梳齿的痕迹：压在大束接缝上的窄条
            self.L("comb_%d" % i, self.swept(a, to + g.uniform(-5, 5), st.end + g.uniform(1.0, 5), off=(.30, .40)), 1.4, 1, taper=.5, **o)
        for k, n in ((-1, "r"), (1, "l")):                                         # 耳朵上沿往后梳
            sh = self.sh
            self.L("ear_" + n, [self.skin(3.4, 11.8, -.2, k), self.skin(2.4, 11.4, .7, k), sh.side(.4, 11.0, .1, k), sh.side(-2.2, 10.0, .15, k), sh.side(-4.8, 8.6, .1, k), sh.side(-6.6, 7.0, .1, k)], 3.8, 3, -k,
                   fan=0, tail=1.2, rows=(6, 5), prof=(.8, 1, 1, .9), layer="mid", thick=.35)
        self.temples_only()
        self.back(crown=False)
        self.extras()

    def temples_only(self):
        keep = len(self.out)
        self.temples(front=False)
        self.out[keep:] = [q for q in self.out[keep:] if q.name[:4] == "burn"]

    def tied(self):
        st, g, sh = self.st, self.g, self.sh
        K = np.array([0, *st.knot], float)
        o = dict(fan=0, prof=(.6, 1, 1, .8, .5), taper=.96, tail=1.0, thick=.42, ridge=.12)
        for i, a in enumerate((0, 14, -14, 28, -28, 43, -43, 59, -59, 76, -76)):    # 前面和两侧往后拢，越靠近发圈越窄、压得越紧
            s, b = 1 if a >= 0 else -1, abs(a)
            x = np.interp(b, [0, 14, 28, 43, 59, 76], [.3, 2.0, 4.0, 6.0, 7.8, 8.8])
            z = np.interp(b, [0, 14, 28, 43, 59, 76], [23, 22.7, 21.6, 18.8, 15.0, 11.6])
            z0 = float(self.line(b))
            q = np.radians(np.interp(b, [0, 76], [0, 125]))                         # 绕着发圈排开
            e = K + [s * 1.0 * math.sin(q), .35, 1.0 * math.cos(q)]
            m = K + [s * 4.6 * math.sin(q), 2.0, 4.6 * math.cos(q)]
            body = self.drape([self.scalp(a, z0 + .3, .6), (s * x, -1.8, z), m], (.1 + .24 * (i % 2),) * 3, 9, st.rise)
            self.L("swept_%d" % i, [self.scalp(a, z0 - .15, -.3)] + body + [(body[-1] + e) / 2 + [0, -.15, 0], e], 4.6, 1, rows=(12, 2), **o)
        o.update(cols=2, thick=.3)
        for i, a in enumerate((7, -8, 21, -20, 36, -35, 51, -52)):
            s, b = 1 if a >= 0 else -1, abs(a)
            q = np.radians(np.interp(b, [0, 76], [0, 125]))
            e = K + [s * .9 * math.sin(q), .2, .9 * math.cos(q)]
            m = K + [s * 4.4 * math.sin(q), 1.8, 4.4 * math.cos(q)]
            z0 = float(self.line(b))
            body = self.drape([self.scalp(a, z0 + 1.2, .8), (s * np.interp(b, [0, 28, 59], [0, 4.0, 7.8]), -1.8, np.interp(b, [0, 28, 59], [23, 21.6, 15.6])), m], (-.2, .5, .5), 8, st.rise)
            self.L("comb_%d" % i, body + [(body[-1] + e) / 2 + [0, -.25, 0], e], 1.5, 1, rows=(10, 2), **o)
        o.update(cols=3, thick=.35, layer="nape")
        for i, a in enumerate((98, -99, 116, -117, 135, -136, 155, -156, 178)):   # 后颈往上拢
            s = 1 if a > 0 else -1
            q = np.radians(np.interp(abs(a), [98, 180], [118, 180]))
            e = K + [s * .95 * math.sin(q), .4, .95 * math.cos(q)]
            z0 = float(self.line(abs(a)))
            m = K + [s * 3.4 * math.sin(q), 1.6, 3.4 * math.cos(q)]
            body = self.drape([self.scalp(a, z0 + .6, .9), m], (-1.0, -.4, .0), 5)
            self.L("nape_up_%d" % i, [self.scalp(a, z0 - .2, -.3)] + body + [e], 3.6, 1, rows=(6, 2), **o)
        # 尾巴：绕着中轴一圈，外面的翘得开、里面的垂得直
        T = np.array([(0, 0), *st.tail], float)
        n = 9
        for i in range(n):
            a = 2 * math.pi * i / n + .3
            r = np.array([math.cos(a), math.sin(a)])                               # 横向、纵向
            l = g.uniform(.82, 1.12)
            P = []
            for j, (d, z) in enumerate(T):
                u = j / (len(T) - 1)
                spread = st.puff * (.45 + 2.0 * math.sin(min(u * 1.25, 1) * math.pi / 2))
                P.append(K + [r[0] * spread + g.normal() * .3 * u, d * (1 + (l - 1) * u) - .5 * r[1] * spread * .4, z * (1 + (l - 1) * u) + r[1] * spread * .7])
            P.append(P[-1] + (P[-1] - P[-2]) * .55 + [r[0] * .9, -.8 * g.uniform(.2, 1.2), .3])
            self.L("tail_%d" % i, P, 2.7 * st.puff, 2 if i % 2 else 3, 1 if r[0] > 0 else -1, fan=0, prof=(.5, 1, 1.05, .9), taper=.4, tail=1.1, thick=.35, ridge=.25, rows=(6, 6), layer="tail", up=(r[0], -.35, r[1] + .25))
        self.temples_only()
        self.bangs()
        self.extras()

    def buzz(self):
        """寸头：头顶一簇簇短茬立起来，两侧和后颈推得很短、贴着头皮。"""
        g, sh = self.g, self.sh
        self.temples_only()
        self.back(crown=False)
        z, i = self.top - .35, 0
        while z > 11.4:
            f, w, b, m = sh.row(z)
            c = math.pi * (w + (f - b) / 2)
            n = max(int(c / 1.3), 5)
            up = float(smooth((z - 12) / 5))
            for j in range(n):
                a = (j + .5 * (i % 2) + g.uniform(-.2, .2)) / n * 360 - 180
                lo = float(self.line(abs(a)))
                if z < lo + .1:
                    continue
                p = sh.at(a, z, 0)
                nn = sh.sd(p[None])[1][0]
                down = unit(np.array([0, .25 * (abs(a) < 60) - .15, -1.0]) - nn * (nn @ np.array([0, 0, -1.0])))
                fwd = unit(np.array([g.normal() * .3, .55, .2]))
                t = unit(nn * (.22 + .50 * up) + down * (1 - up) * .95 + fwd * up * .75 + g.normal(size=3) * .10)
                gap = float(self.sk.sd(p[None])[0][0]) - .30
                l = g.uniform(.45, .68) + (1 - up) + gap * up * .75
                q = p - nn * (gap + .1 * up) - down * .4                       # 从底帽外面一点长出来，不能悬在外壳上
                self.L("fuzz_%d_%d" % (i, j), [q, q + t * l * .5, q + t * l + nn * .08 * up], 1.0 + .75 * (1 - up), 1, fan=0, taper=.2, tail=1.25, thick=.10, ridge=.12, rows=(1, 2), cols=2, layer="top" if z > 11 else "nape", up=tuple(unit(nn + down * .2)))
            z -= .85 if z > self.top - 3 else 1.15
            i += 1


# ---- 组装 ---------------------------------------------------------------------------------------------
def _off_neck(v, k):
    """脖子比母版粗的人：后颈的发尾让到脖子外面。"""
    c, r = np.array([0, -2.5]), np.array([3.15, 3.4]) * k + .28
    q = (v[:, :2] - c) / r
    l = np.linalg.norm(q, axis=1)
    out = c + q / np.maximum(l, 1e-6)[:, None] * r
    w = (smooth((4.6 - v[:, 2]) / 1.5) * (l < 1))[:, None]
    return np.concatenate([v[:, :2] * (1 - w) + out * w, v[:, 2:]], 1)


@functools.lru_cache(4)
def compose(st):
    """全部发束（厘米）和它们在图集里的位置。build 和 mats 都从这里取，UV 和贴图才对得上。"""
    sh, sk = mould(st), hair.Skull()
    c = Comb(st, sh, sk)
    getattr(c, st.cut)()
    ms = []
    for L in c.out:
        m = hair.solid(sh, L, sk)
        if L.up is None:
            near = np.where(m["back"] > 0, .22, .34)
            if not L.fan:                                                         # 里层的根埋进底帽，看不到齐头的断面
                near = near - .75 * (1 - smooth(m["u"] / .16))
            for _ in range(3):
                d, n = sk.sd(m["v"])
                m["v"] = m["v"] + n * np.clip(near - d, 0, None)[:, None]
        if L.layer in ("nape", "mid", "tail", "top"):
            m["v"] = _off_neck(m["v"], st.neck)
        ms.append(m)
    m = hair.scalp(sh, sk, st.line_at)
    a, b = m["v"][:41], m["v"][41:82]                                             # 顶上收得很扁的外壳，底帽最里一圈会挤成一条缝，按外面一圈撑开
    a[:, :2] = a[:, :2].mean(0) + (b[:, :2] - b[:, :2].mean(0)) * .5
    ms.append(m)
    for m in ms:                                                                  # 发旋正上方外壳是平的，往里压的点会从顶上冒出来，结成一个小疙瘩
        v, z = m["v"], c.top + (.30 if m["lock"].layer != "scalp" else -.15)
        near = np.hypot(v[:, 0], v[:, 1] - 1.6) < 2.0
        v[:, 2] = np.where(near & (v[:, 2] > z), z + .12 * (v[:, 2] - z), v[:, 2])
    if st.hat:
        zf, zb, room = st.hat
        for m in ms[:-1]:                                                         # 帽沿以上按比例压扁，里外的次序不变；底帽本来就贴着头皮，不用压
            v = m["v"]
            d, n = sk.sd(v)
            up = smooth((v[:, 2] - np.interp(v[:, 1], [-9.5, 8], [zb, zf]) + 1.5) / 1.8)
            m["v"] = v - n * ((np.maximum(d, 0) - room * np.tanh(np.maximum(d, 0) / room)) * up)[:, None]
    hair.pack(ms, st.size, pad=3)
    hair.occlude(ms)
    return sh, sk, ms


def _chains(st, ms):
    """两鬓各一条、后面按方位分 st.chains 条、扎起来的尾巴一条，每条三节。没过下巴的短发不动。"""
    g = {}
    if not st.chains:
        return g
    for i, m in enumerate(ms):
        L, fr = m["lock"], m["frame"]
        if fr is None or L.layer in ("bang", "wisp") or L.name[:4] in ("burn", "comb"):
            continue
        tail = L.layer == "tail"
        low = np.nonzero(fr.u > .16 if tail else fr.C[:, 2] < 7.5)[0]
        if len(low) < 20 or L.name[:4] == "nape" or not tail and fr.C[-1, 2] > 3:
            continue
        x, d = fr.C[low, 0].mean(), fr.C[low, 1].mean() + 1.5
        az = math.degrees(math.atan2(x, d)) % 360
        name = "hair_tail" if tail else "side_" + ("l" if x > 0 else "r") if L.layer == "side" else "hair_%d" % np.clip((az - 95) / 170 * st.chains, 0, st.chains - 1)
        g.setdefault(name, []).append((i, fr, fr.s[low[0]], L.width * (fr.s[-1] - fr.s[low[0]])))
    out = {}
    for name, q in sorted(g.items()):
        w = np.array([a[3] for a in q])
        w = w / w.sum()
        l = sum(k * (fr.s[-1] - s0) for k, (_, fr, s0, _) in zip(w, q)) / 3
        P = [sum(k * fr.at(min(s0 + l * j, fr.s[-1]) / fr.s[-1])[0] for k, (_, fr, s0, _) in zip(w, q)) for j in range(4)]
        out[name] = (np.array(P), {i: (ms[i]["u"] * fr.s[-1] - s0) / l for i, fr, s0, _ in q})
    return out


def _tie(st):
    """发圈：扁扁的一圈，套在尾巴根上。"""
    K = np.array([0, *st.knot], float)
    t = unit(np.array([0, *st.tail[0]], float))
    x, y = np.array([1.0, 0, 0]), np.cross(t, [1.0, 0, 0])
    R = []
    for a in np.linspace(0, 2 * np.pi, 15)[:-1]:
        c = x * math.cos(a) + y * math.sin(a)
        R.append([K + c * (1.12 * (.9 + .1 * st.puff) + .30 * math.cos(b)) + t * (.15 + .42 * math.sin(b)) for b in np.linspace(0, 2 * np.pi, 9)])
    R = np.array(R + R[:1])
    V, F = mesh.loft(R, closed=False)
    uv = np.stack(np.meshgrid(np.linspace(0, 1, 15), np.linspace(0, 1, 9), indexing="ij"), -1).reshape(-1, 2)
    v = H.world(V, CHIN)
    q = F[3]
    n = np.cross(v[q[1]] - v[q[0]], v[q[2]] - v[q[0]])
    if n @ (v[q].mean(0) - H.world(K + t * .15, CHIN)) < 0:
        F = mesh.flip(F)
    return v, F, uv


def _shading(st, sh, m):
    if m["lock"].name[:4] == "fuzz":
        return hair.world_n(sh.sd(m["v"])[1])
    return hair.shading(sh, m)


def build(b=None, st=None):
    st = st or WEAR["photographer"]
    sh, _, ms = compose(st)
    ch, out = _chains(st, ms), []
    for name, layers, ink in (("hair_cap", ("scalp",), 0), ("hair", ("bang", "side", "top", "mid", "nape", "tail"), st.ink_w), ("hair_wisp", ("wisp",), st.ink_w * .35)):      # 寸头不描边，簇与簇之间勾上线像一身刺
        ids = [i for i, m in enumerate(ms) if m["lock"].layer in layers]
        if not ids:
            continue
        g = [ms[i] for i in ids]
        v, f = mesh.join([(m["v"], m["f"]) for m in g])
        out.append(hair.Strands(name, H.world(v, CHIN), f, "hair", np.concatenate([m["tex"] for m in g]), 0 if st.cut == "buzz" else ink, st.ink if ink == st.ink_w else st.dark, bones={"Head": np.ones(len(v))},
                                springs=hair.springs(ch, ids, ms), normals=np.concatenate([_shading(st, sh, m) for m in g]), thin=np.concatenate([m["thin"] for m in g])))
    if st.cut == "tied":
        v, f, uv = _tie(st)
        out.append(Part("hair_tie", v, f, "hair_tie", uv, .0007, st.ink, bones={"Head": np.ones(len(v))}))
    return out


# ---- 贴图 ---------------------------------------------------------------------------------------------
def _paint(st, m, w, h, seed):
    L = m["lock"]
    low = st.under and L.layer in ("nape", "scalp") or st.under and L.name[:4] in ("burn",)
    if low:
        u = rgb(st.under)
        hx = lambda c: "#%02X%02X%02X" % tuple(int(255 * min(q, 1)) for q in c)
        st = replace(st, dark=hx(u * .8), mid=st.under, tip=hx(u * 1.25 + .02), gloss=hx(u * 1.7 + .08), line=hx(u * .6))
    p = hair.paint_lock(st, m, w, h, seed)
    g = np.random.default_rng(seed + 900)
    c = rgb(st.mid)
    if c.mean() > .7:                                                             # 白发的缝隙不能压得太黑，看着像脏
        p = p + np.maximum(c - p, 0) * .38
    if m["frame"] is None:
        return c + (rgb(st.dark) - c) * (hair.strokes(g, w, h, 60., 500, .22, (.08, .2)) * .5)[..., None] if st.cut == "buzz" else p
    if L.name[:4] == "fuzz":                                                      # 寸头远看是一整片，簇与簇之间只留一点深浅
        c = rgb(st.mid)
        return np.clip(c + (p - c) * .05, 0, 1)
    wc, hc = max(L.width, .5), m["frame"].s[-1]
    if st.fleck and not low:                                                      # 一根根夹在里面的另一种发色，沿着发束走
        k = hair.strokes(g, w, h, wc, max(int(wc * 3.2), 1), .13, (.25, .7))
        p = p + (rgb(st.fleck[0]) * p.mean(-1, keepdims=True) / max(rgb(st.mid).mean(), .05) - p) * (k * st.fleck[1])[..., None]
    if st.roots and not low and L.fan:
        c, l = st.roots
        x, y = (np.arange(w) + .5) / w * wc, (np.arange(h) + .5)[:, None] / h * hc
        t = np.cumsum(g.uniform(.25, .8, int(wc / .25) + 4)) - .3                 # 往发梢方向伸出去的尖齿
        e = l * g.uniform(.5, 1.0, len(t))
        i = np.clip(np.searchsorted(t, x) - 1, 0, len(t) - 2)
        s = (x - t[i]) / (t[i + 1] - t[i])
        edge = e[i] * (.35 + .65 * (1 - np.abs(2 * s - 1)) ** .8)
        k = smooth((edge[None] - y) / .12 + .5)
        d = hair.paint_lock(replace(st, dark=c, mid=c, tip=c, gloss="#5A5560", line="#15131A"), m, w, h, seed)
        p = p * (1 - k[..., None]) + d * k[..., None]
    return np.clip(p, 0, 1)


def mats(texdir, st=None):
    from PIL import Image
    st = st or WEAR["photographer"]
    os.makedirs(texdir, exist_ok=True)
    _, _, ms = compose(st)
    S, pad = st.size, 3
    img = np.tile(rgb(st.dark), (S, S, 1))
    for i, m in enumerate(ms):
        x, y, w, h = m["rect"]
        img[y - pad:y + h + pad, x - pad:x + w + pad] = np.pad(_paint(st, m, w, h, 40 + i + 100 * st.seed), ((pad, pad), (pad, pad), (0, 0)), mode="edge")
    path = texdir + "/hair.png"
    Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype("uint8"), "RGB").save(path)
    out = {"hair": Mat("#FFFFFF", st.shade, path, kind="hair", edge=.44)}
    if st.cut == "tied":
        out["hair_tie"] = Mat(st.tie, "#%02X%02X%02X" % tuple(int(q * 170) for q in rgb(st.tie)), kind="hair")
    return out


# ---- 配色 ---------------------------------------------------------------------------------------------
def _dye(mid, dark, tip, gloss, line, shade, ink, **k):
    return dict(mid=mid, dark=dark, tip=tip, gloss=gloss, line=line, shade=shade, ink=ink, **k)


NAVY = _dye("#383A49", "#24252F", "#4B4E61", "#7A7F98", "#1A1B23", "#CFCEE2", "#15141B")
BLACK = _dye("#33313B", "#212028", "#484552", "#75717F", "#17161D", "#D2CFE0", "#141219")
UMBER = _dye("#3B3233", "#262021", "#544748", "#85757A", "#1C1718", "#D3CADB", "#171214", warm="#80655F")          # 黑棕
OLIVE = _dye("#3D3A34", "#282620", "#55514A", "#8A857A", "#1D1B17", "#CFCADA", "#16140F", warm="#80695A")          # 橄榄黑
BROWN = _dye("#4C3834", "#33241F", "#694F48", "#A08278", "#271A17", "#D4C6D6", "#1E1312", warm="#8F6A5E")
TAUPE = _dye("#8D7F7A", "#6B5F5C", "#A69790", "#CCBFB8", "#4B403E", "#C2B7CE", "#2E2629", warm="#A98C80")          # 灰褐
IRON = _dye("#8C8E98", "#666873", "#A9ABB4", "#D2D4DC", "#4D4F5A", "#B9B6D0", "#33323D", warm="#A99C9E")           # 花白
SILVER = _dye("#D3D4DB", "#A9A9B7", "#E6E7EC", "#FFFFFF", "#8F8F9F", "#C7C5DB", "#504E5F", warm="#E2CFC8")
WHITE = _dye("#E4E2E6", "#BDB9C6", "#F3F1F3", "#FFFFFF", "#9C97A9", "#CDC8DF", "#5A5566", warm="#EBD9D0")
BLOND = _dye("#DDD0B2", "#BFAE8E", "#EEE4CC", "#FFFBEE", "#94815F", "#C8BBCB", "#4A3A34", warm="#E8CDAF")

# ---- 每个人 -------------------------------------------------------------------------------------------
_MESS = ((80, 19.4, 3.6, 62, 1.7), (-78, 19.8, 3.8, 66, 1.8), (100, 14.6, 4.4, 56, 2.7), (-98, 15.0, 4.6, 58, 2.7), (150, 18.6, 3.6, 56, 1.9), (-146, 18.2, 3.8, 58, 1.9), (132, 13.6, 4.6, 50, 2.9), (-134, 13.2, 4.6, 52, 2.8), (176, 14.8, 4.4, 48, 2.8))
_SPIKE = ((12, 21.6, 4.6, 34, 1.9), (-20, 21.4, 4.9, -44, 2.0), (50, 21.0, 4.4, 78, 1.8), (-60, 21.0, 4.7, -82, 1.9), (100, 20.9, 4.4, 104, 1.8), (-108, 21.0, 4.2, -116, 1.8), (150, 21.2, 4.6, 160, 1.9), (-155, 20.8, 4.5, -166, 2.0))      # 头顶支棱起来的
_FLICK = ((86, 9.8, 3.4, 70, 2.9), (-85, 9.4, 3.6, 72, 2.9), (106, 8.4, 3.4, 60, 3.2), (-104, 8.8, 3.4, 60, 3.2), (148, 8.2, 3.2, 46, 3.2), (-150, 7.8, 3.2, 46, 3.2))      # 帽沿底下往外翘的发尾
_FRINGE = ((-12, 10, 8.6, 4.2, 3, -.8), (14, -8, 9.0, 4.0, 2, -1.0), (-34, -31, 8.4, 4.6, 3, -.8), (34, 32, 8.6, 4.6, 3, -.8), (-52, -47, 7.6, 3.8, 2, -.6), (52, 48, 7.4, 3.8, 2, -.6))

WEAR = {
    "guard": Style(**IRON, thick=(.6, .7, .72, .75), hat=(12.8, 10.6, .85), neck=1.42, fleck=("#DDDEE4", .55), side=7.6, burn=6.6, ear=9.4, crown=8.0, middle=6.4, nape=5.0, flare=30, line_at=LINE_OLD, seed=3),
    "station_staff": Style(**SILVER, thick=(.6, .6, .5, .58), hat=(12.8, 10.6, .85), side=7.8, burn=6.6, ear=9.4, crown=8.0, middle=6.2, nape=4.9, flare=16, line_at=LINE_OLD, seed=4),
    "crowd_grandpa": Style(**IRON, thick=(.5, .5, .5, .55), hat=(13.2, 10.4, 1.0), neck=1.12, fleck=("#EDEDF1", .7), side=8.4, burn=7.0, ear=9.6, crown=7.8, middle=6.4, nape=5.2, flare=14, line_at=LINE_OLD, seed=5),
    "courier": Style(**BLACK, thick=(.9, .9, .85, .8), hat=(13.8, 10.2, 1.2), neck=1.20, bangs=tuple((a, c, z - .7, w, n, o) for a, c, z, w, n, o in _FRINGE), side=5.6, burn=6.0, ear=8.4, crown=7.8, middle=5.8, nape=4.0, flare=40, tufts=_FLICK, seed=6),
    "cap_kid": Style(**BROWN, thick=(.9, .9, .85, .85), hat=(13.4, 10.4, 1.2), neck=.80, bangs=_FRINGE, side=5.4, burn=6.0, ear=8.0, crown=7.6, middle=5.6, nape=3.8, flare=46, tufts=_FLICK, seed=7),
    "crowd_kid_m": Style(**BLACK, thick=(.7, .7, .65, .65), hat=(13.4, 10.4, 1.2), neck=.80, bangs=tuple((a, c, z + .9, w, n, o) for a, c, z, w, n, o in _FRINGE), side=7.4, burn=6.6, ear=9.4, crown=8.0, middle=6.4, nape=4.8, flare=18, seed=8),
    "photographer": Style(**NAVY, line_at=LINE_PART, thick=(1.25, .92, .62, .70), side=9.6, burn=5.8, ear=10.4, crown=9.8, middle=7.0, nape=4.8, flare=30,
                          part=.8, bangs=((26, 55, 9.8, 4.2, 3, -.3), (-24, -53, 10.2, 4.2, 3, -.3), (12, 44, 10.4, 4.0, 2, .1), (-12, -43, 11.0, 4.0, 2, .1), (5, 30, 11.4, 2.6, 2, .4), (-3, -26, 12.6, 2.4, 2, .4), (2, 13, 13.4, 1.6, 1, .5)),
                          tufts=_MESS, spikes=_SPIKE, wisps=((82, 20.6, 15.6, 1.0), (-80, 20.4, 15.2, 1.0), (176, 21.4, 17, .9)), seed=2),
    "phone_master": Style(**BLOND, line_at=LINE_PART, thick=(1.35, 1.0, .72, .78), roots=("#2B262A", 10.5), under="#2E2A2E", side=10.2, burn=6.6, ear=10.8, crown=11.4, middle=8.8, nape=4.8, flare=46,
                          part=.9, bangs=((28, 54, 9.8, 4.2, 3, -.3), (-26, -52, 10.2, 4.2, 3, -.3), (14, 44, 10.4, 4.2, 3, .1), (-13, -42, 11.0, 4.2, 3, .1), (6, 31, 10.8, 3.0, 2, .4), (-4, -28, 11.8, 2.8, 2, .4), (-2, -8, 13.4, 3.0, 2, .5)),
                          spikes=tuple((a, z, l * 1.1, to, w * 1.15) for a, z, l, to, w in _SPIKE) + ((2, 22.4, 4.4, 20, 2.2), (-30, 22.4, 4.4, -30, 2.2), (170, 22.4, 4.2, 150, 2.2)), tufts=_MESS + ((116, 17.0, 4.0, 66, 2.2), (-118, 17.2, 4.0, 66, 2.2), (88, 12.6, 4.2, 74, 2.4), (-88, 12.8, 4.2, 74, 2.4), (156, 13.6, 4.2, 60, 2.4), (-158, 13.2, 4.2, 60, 2.4)), seed=9),
    "river_grandpa": Style(**WHITE, thick=(1.15, .82, .56, .64), neck=1.12, side=10.2, burn=5.6, ear=10.8, crown=10.2, middle=7.2, nape=5.0, flare=30, line_at=LINE_PART,
                           part=1.0, bangs=((-14, -4, 16.2, 3.0, 2, -.1), (4, 18, 14.6, 3.2, 3, .1), (-12, -27, 15.6, 3.2, 3, 0), (20, 36, 13.4, 3.6, 3, -.1), (-24, -42, 14.0, 3.6, 3, -.1), (38, 54, 11.6, 3.8, 3, -.4), (-38, -55, 12.0, 3.8, 3, -.4)),
                           tufts=_MESS, spikes=_SPIKE + ((14, 19.6, 3.4, 40, 2.2), (-22, 19.8, 3.4, -45, 2.2)), seed=10),
    "clocksmith": Style(**WHITE, cut="slick", thick=(.58, .60, .40, .48), neck=1.12, line_at=LINE_OLD, burn=6.6, ear=9.4, end=7.4, crown=0, middle=6.4, nape=4.8, flare=4, seed=11),
    "record_owner": Style(**TAUPE, cut="slick", thick=(.95, .85, .72, .9), line_at=LINE_OLD, burn=6.2, end=1.2, crown=0, middle=1.8, nape=1.4, flare=64, rise=1.0,
                          low=((6.0, 6.5, 8.4, -12.2), (3.0, 6.0, 8.2, -12.2), (0.0, 5.5, 7.8, -11.8), (-3.0, 5.0, 7.6, -11.4), (-6.0, 5.0, 7.6, -11.2)), chains=5, seed=12),
    "book_owner": Style(**OLIVE, cut="tied", line_at=LINE_PART, thick=(1.25, .95, .52, .62), burn=5.0, knot=(-11.4, 11.0), tail=((-1.6, .5), (-3.2, -.4), (-4.2, -2.6), (-4.4, -5.0)), puff=.82,
                        part=.7, bangs=((22, 56, 4.4, 3.6, 2, -.2), (-22, -56, 4.8, 3.6, 2, -.2), (9, 45, 5.6, 4.0, 2, .15), (-9, -44, 6.2, 4.0, 2, .15), (4, 33, 8.4, 2.0, 1, .4), (-5, -31, 9.0, 1.8, 1, .4), (32, 60, 8.0, 4.2, 2, -.3), (-32, -60, 8.4, 4.2, 2, -.3)),
                        loose=((62, 12, 5.2, 2.0, 70, .1), (-62, 12, 5.6, 2.0, 70, .1), (124, 7, 3.0, 2.0, 56, -.3), (-126, 7, 2.6, 2.0, 56, -.3), (156, 6.5, 2.0, 1.4, 30, -.6), (-158, 6.5, 2.4, 1.4, 30, -.6)),
                        wisps=((40, 22, 15, 1.2), (-44, 22, 14, 1.3), (-90, 18, 9, 1.4), (92, 17, 9, 1.2)), tufts=((26, 20.6, 3.6, 50, 1.5), (-40, 20.4, 3.6, 52, 1.5), (88, 16.5, 4.0, 50, 1.6), (-92, 17, 4.0, 50, 1.6)), chains=1, seed=13),
    "scrap_seller": Style(**UMBER, cut="tied", thick=(1.0, 1.0, .56, .62), neck=1.20, burn=5.4, knot=(-11.6, 14.6), tail=((-1.8, 1.2), (-3.8, 1.4), (-5.4, -.6), (-6.0, -4.0)), puff=1.5,
                          bangs=_FRINGE[:4] + ((-52, -50, 5.0, 3.6, 3, .2), (52, 51, 4.6, 3.6, 3, .2), (4, 16, 10.6, 1.8, 1, .3), (-22, -20, 9.0, 1.8, 1, .3)),
                          loose=((66, 12, 5.0, 2.2, 82, .1), (-66, 12, 5.4, 2.2, 84, .1), (108, 9, 4.6, 2.6, 80, .1), (-110, 9, 4.2, 2.6, 82, .1), (138, 7, 2.6, 2.2, 46, -.4), (-136, 7, 2.8, 2.2, 48, -.4), (165, 6.5, 2.2, 2.0, 40, -.5), (-168, 6.5, 2.4, 2.0, 40, -.5)),
                          tufts=((76, 17.6, 3.8, 66, 1.8), (-74, 18.0, 3.8, 68, 1.8), (20, 20.8, 3.4, 60, 1.6)) + _MESS[2:4], spikes=_SPIKE[:7],
                          wisps=((60, 22, 14, 1.7), (-64, 22, 13, 1.8), (96, 17, 8, 1.8), (-94, 17, 8, 1.8), (6, 22.6, 19, 1.2)), chains=1, seed=14),
    "ramen_uncle": Style(**BLACK, cut="buzz", thick=(.30, .40, .34, .38), line_at=LINE_CROP, neck=1.42, burn=6.4, middle=6.9, nape=5.4, flare=5, seed=15),
}

# 路人换色，第一个就是 WEAR 里的
COLORS = {
    "crowd_grandpa": [WEAR["crowd_grandpa"], replace(WEAR["crowd_grandpa"], **{**WHITE, "fleck": None}), replace(WEAR["crowd_grandpa"], **{**NAVY, "fleck": ("#B9BBC6", .5)})],
    "crowd_kid_m": [WEAR["crowd_kid_m"], replace(WEAR["crowd_kid_m"], **BROWN), replace(WEAR["crowd_kid_m"], **OLIVE)],
}
