"""ChatGPT 的头发：白里透淡紫的超长大波浪，垂到小腿。

    build(b=None, st=Style()) -> [chatgpt_hair_cap, chatgpt_hair, chatgpt_hair_in, chatgpt_hair_ahoge, chatgpt_hair_wisp]
    mats(texdir, st=Style()) -> {"chatgpt_hair": Mat}

单位和坐标同 hair.py：厘米，(x, d, z)，下巴尖 z=0，d 朝脸前为正，x 正是人物左侧。发片、图集、遮挡、贴着外壳走的坐标架都用 hair.py 的，
这里只有三样自己的：照设定图量的外壳、脖子以下自由悬垂的走向（HULL / Fall / back）、白发的画法。

从头顶下来：刘海和两侧长鬓（SIDE 链）；从太阳穴往后编的两小股（跟头）；后面的长发见 back()，一层压一层，走在 Fall 那张水滴形外壳上，浪是整头同一道；
最里面衬一层（chatgpt_hair_in，不描边：几片叠得近，墨壳会从缝里露出黑块），前面看是手臂和身体之间那片淡紫。
左右各写左边一份，右边镜像后错开一点波浪的相位和长短。

给别的零件让出的地方（厘米，左侧，右侧对称）：
    HORN   龙角根部：这一圈头发压平，不搭浮在上面的细束，角插进去就行
    EAR    尖耳朵从长鬓和后发之间横着伸出来的口子
    FLOWER 左耳上方的发饰中心，后面是平的
    WING   翅根：后面正中那一片从翅根外面过，两侧的从翅根里面过
"""
import functools
import math
import os
from dataclasses import dataclass
from types import SimpleNamespace

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d, map_coordinates

import hair as HR
import head as H
import mesh
from hair import Lock, Strands, smooth, unit
from parts import Mat

HORN, EAR, FLOWER, WING = (9.0, -4.4, 17.0), (9.0, -4.0, 8.0), (10.6, -4.5, 13.3), (6.0, -12.0, -17.0)

# 外壳，列的意思同 hair.SHELL：高度、前深、半宽、后深、最宽处的深度。比女主角的窄而高，后脑更鼓
SHELL = np.array([
    [-9.0, 6.0, 8.6, -16.6, -2.4], [-7.0, 6.3, 8.9, -16.5, -2.4], [-5.0, 6.8, 9.1, -16.4, -2.4], [-3.0, 7.4, 9.3, -16.2, -2.3], [-1.0, 8.0, 9.5, -16.0, -2.2],
    [1.0, 8.7, 9.7, -15.8, -2.1], [3.0, 9.3, 9.85, -15.5, -2.0], [5.0, 9.8, 10.0, -15.2, -1.9], [7.0, 10.15, 10.1, -15.0, -1.8], [9.0, 10.35, 10.15, -14.75, -1.7],
    [11.0, 10.4, 10.1, -14.45, -1.6], [13.0, 10.25, 9.95, -14.0, -1.5], [15.0, 9.8, 9.55, -13.35, -1.42], [16.8, 9.1, 8.95, -12.45, -1.32], [18.4, 8.1, 8.05, -11.25, -1.15],
    [19.8, 6.9, 6.95, -9.85, -.92], [21.0, 5.55, 5.7, -8.2, -.62], [22.0, 4.15, 4.3, -6.4, -.28], [22.75, 2.8, 2.85, -4.35, .08], [23.2, 1.5, 1.4, -1.95, .32], [23.4, .4, 0, .4, .4]])

# 长发最外面那层：高度、半宽、后缘、弧心深度。照背面图量半宽，照侧面图量后缘；翅膀那一段（-8 到 -34）两侧收在翅膀前面走
HULL = np.array([
    [5, 10.2, -15.4, -3.4], [2, 11.8, -16.2, -5.6], [-3, 15.8, -17.8, -7.8], [-9, 21.0, -19.8, -9.4], [-17, 25.4, -22.2, -10.4], [-26, 28.0, -24.4, -11.4], [-36, 29.8, -26.4, -12.0],
    [-46, 30.6, -27.4, -12.4], [-56, 31.0, -28.0, -12.4], [-66, 30.8, -27.4, -12.2], [-76, 29.0, -25.4, -11.8], [-86, 25.0, -22.2, -11.4], [-97, 19.5, -18.6, -11.0], [-108, 14.5, -15.8, -11.0]])


class Drape:
    """外壳往下的延伸：脖子以上贴外壳，往下慢慢放开，长鬓改成大面朝前，不再包着外壳走。"""

    def __init__(self, sh, near=0.0):
        self.sh, self.near = sh, near

    def sd(self, q):
        q = np.asarray(q, float)
        d, n = self.sh.sd(q)
        a = smooth((q[..., 1] + 1) / 2.5)                                         # 前面的长鬓：过了颧骨就转成大面朝前
        w = smooth((4 + 6 * a - q[..., 2]) / 10)
        r = unit(np.stack([turn(q[..., 2]) * q[..., 0] * (1 - a) + .30 * q[..., 0] * a, np.minimum(q[..., 1] + 3, -1) * (1 - a) + 5 * a, 0 * w], -1))
        return (d + 6 * w) * (1 - self.near), unit(n * (1 - w)[..., None] + r * w[..., None])


def turn(z):
    """发片朝旁边偏多少：肩膀一带包着身体，侧面看才不漏空；往下越来越朝后，正面背面看到的都是大面。"""
    return .42 + .5 * smooth((z + 42) / 36)


@dataclass(frozen=True)
class Style:
    base: str = "#FBF9FF"                # 大面
    fold: str = "#EAE4FA"                # 折进去的一片
    deep: str = "#CCC0EC"                # 缝里、被压住的地方
    tip: str = "#EFE8FD"                 # 发梢
    line: str = "#A394D6"                # 发丝线
    gloss: str = "#FFFFFF"
    warm: str = "#F6DCE4"                # 刘海尖透出来的肤色
    shade: str = "#EFEBFC"               # 背光面，乘在贴图上
    ink: str = "#6E62A2"
    ink_w: float = 0.0009
    ring: tuple = (16.4, 2.6)
    wave: float = 1.0                    # 波浪大小
    length: float = 1.0                  # 脖子以下的长短
    has_ahoge: bool = True
    hairline: tuple = ((0, 16.6), (30, 16.2), (48, 15.6), (60, 14.4), (71, 12.4), (80, 11.4), (96, 10.4), (106, 8.4), (120, 6.0), (145, 4.0), (180, 3.4))
    size: int = 2048


# ---- 脖子以下 -----------------------------------------------------------------------------------------
class Fall:
    """垂下来的长发走在哪里。HULL 接在头壳下面做成一张外壳，一束的位置 = 外壳上一点 + 往里收几厘米 + 波浪。
    波浪的相位只跟高度走，整头是同一道浪，层与层隔开的距离又大过相位差带来的起伏，所以一挂压一挂，谁也不穿谁。"""

    def __init__(self, st):
        self.st = st
        z = HULL[:, 0] * np.where(HULL[:, 0] > 0, 1, st.length)
        self.sh = HR.Shell(np.array([[a, 6.0, w, b, c] for a, (_, w, b, c) in zip(z[::-1], HULL[::-1])] + [q for q in SHELL if q[0] > 6]))
        t = np.linspace(-6, -110, 200)
        self._z, self._th = t, np.concatenate([[0], np.cumsum(2 * math.pi * -np.diff(t) / np.interp(-t[1:], (6, 40, 80), (24.0, 21.5, 19.0)))])

    def az(self, x, z):
        """后面正中那一挂按离中线几厘米来排，换成方位角。"""
        return math.copysign(180 - math.degrees(math.asin(min(abs(x) / self.sh.row(z)[1], .98))), x or 1)

    def phase(self, z):
        return float(np.interp(-z, -self._z, self._th))

    def sd(self, q):
        return self.sh.sd(q)

    def at(self, az, z, off=0.0, lat=0.0, amp=(0, 0), ph=0.0, late=0.0, ln=1.0, k=None, face=None):
        """amp 是波浪往旁边、往外的大小；lat 再往外侧挪。ph 只错开往旁边的摆，往外的起伏整侧同步，层与层才不互穿；
        ln 是往旁边摆的频率，k 指定朝哪边算外侧（背后正中的一律朝人物左侧）。"""
        k = k or (1 if az >= 0 else -1)
        p = self.sh.at(az, z)
        n = self.sh.sd(p[None])[1][0]
        s = unit(np.cross([0, 0, 1.0], (face or self).sd(p[None])[1][0])) * k                                       # 离开后背正中的方向
        g, th = self.st.wave * float(smooth((2 - z) / 30)), self.phase(z)
        return p + n * (off + amp[1] * g * math.cos(th + late)) + s * (lat + amp[0] * g * math.sin(th * ln + ph))


class Facing:
    """整束朝着一个固定方向的发片（方位角：0 正前、90 正侧、180 正后），头上还贴着外壳，过了耳朵才慢慢转过来。
    两侧那一挂靠前的往前斜、后面的往后斜，合起来像一圈，正面、侧面、背面看都是大面，不是一排刀口；
    朝向要是跟着外壳走，波浪一摆发片就来回拧，背面会从正面穿出来。"""

    def __init__(self, fl, az):
        self.sh, self.way = fl.sh, np.array([math.sin(math.radians(az)), math.cos(math.radians(az)), 0])

    def sd(self, q):
        q = np.asarray(q, float)
        d, n = self.sh.sd(q)
        w = smooth((5 - q[..., 2]) / 18)[..., None]
        return d, unit(n * (1 - w) + self.way * w)


def back(st, fl, R, T, two):
    """后面的长发 -> [(Lock, 链名, 沿线哪里是浪底)]。宁可少而宽，一束有一束的胖瘦，不做一排平行的面条。
    背后正中：long 从发旋到梢，左右往同一边摆（照镜子摆会在中间挤出一串菱形）；over 从一侧斜着搭到另一侧；curl 是下沿散开的弯。
    两侧：long 三大束、底下 mid、low 两层宽片挡空隙；lobe 一个比一个低，往外鼓一下再卷回来，剪影上一波一波的靠它们；wave 是细丝。"""
    out, A = [], fl.sh.at

    def put(name, chain, k, q, dip, width, tips, face=fl, **g):
        P = np.array(q)
        u = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        out.append((Lock(name + {1: "_l", -1: "_r", 0: ""}[k], list(P), width, two(k or 1, tips), **{**dict(layer="long", fan=0, cols=2), **g}), chain,
                    dict(shell=face, dip=(u / u[-1], np.array(dip + [0.0] * (len(P) - len(dip)))))))

    def hooked(q, hook, k, face):
        """发尾：长, 转几度, 往外侧几分, 往外翘几分。"""
        n = face.sd(q[-1][None])[1][0]
        l, an, side, up = hook
        return HR.curl(q, l * st.wave ** .5, an, unit(np.cross([0, 0, 1.0], n)) * (k or 1) * side + n * up + np.array([0, 0, .25]), 1.0, 8)

    def lock(name, chain, k, head, way, z0, z1, off, width, hook, amp, ph=0.0, tips=((1, 1, 1),), mid=False, ln=.95, beat=0, face=fl, **g):
        """way：高度 -> 位置。mid 时数字是离中线几厘米（负数过到另一边），否则是方位角。beat：沿线胖瘦几回。"""
        zs, vs = zip(*sorted(way))
        way, m = PchipInterpolator(zs, vs), k or 1
        n = max(int((z0 - z1) / 2.4), 4)
        q, dip = [np.array(p, float) for p in head], [0.0] * len(head)
        turn_ = 0.0 if mid else .7 * (m < 0)
        for i in range(n + 1):
            t, z = i / n, z0 + (z1 - z0) * i / n
            v = m * float(way(np.clip(z, zs[0], zs[-1])))
            o = float(np.interp(t, np.linspace(0, 1, len(off)), off)) if isinstance(off, tuple) else off
            q.append(fl.at(fl.az(v, z) if mid else v, z, o, 0, amp, ph, turn_, ln, 1 if mid else m, face))
            dip.append(-math.cos(fl.phase(z) + turn_) * float(smooth((-6 - z) / 24)))
        if beat:                                                                   # 一束头发鼓起来的地方宽、拐弯的地方窄
            t = np.linspace(0, 1, 6 * beat + 1)
            p0 = PchipInterpolator(np.linspace(0, 1, len(g["prof"])), g["prof"])(t)
            g["prof"] = tuple(p0 * (1 + .15 * smooth((t - .25) / .2) * np.cos(2 * math.pi * beat * t + 1.7 * ph + (m < 0))))
        put(name, chain, k, hooked(q, hook, k if not mid else 1, face), dip, width, tips, face, **g)

    def lobe(name, chain, k, z0, h, az, w, out_, hook, face, tips=((1, 1, 1),), **g):
        """往外鼓一下再卷回来的一束。根是尖的，压在上一束底下。"""
        q = []
        for i in range(10):
            t = i / 9
            z = z0 - h * t
            q.append(fl.at(k * az, z, .2 + 1.3 * math.sin(math.pi * t ** .8), out_ * math.sin(math.pi * t ** .9), face=face))
        put(name, chain, k, hooked(q, hook, k, face), [math.cos(math.pi * i / 9 * 2) * -.5 for i in range(10)], w, tips, face, **{**dict(prof=(.04, .62, 1.0, 1.12, 1.0), taper=.62, tail=1.5, thick=.8, ridge=.14, rows=(7, 10)), **g})

    zl = lambda z: z * st.length
    C, S = (2.7, .5), (3.0, 1.6)                                                   # 波浪大小：背后正中往旁边摆，两侧往外鼓
    crown = lambda k, a, o: [R(k * a[0]), T(k * 2.2 * math.sin(math.radians(a[0])), fl.sh.pole + 2.9 * math.cos(math.radians(a[0])), o * .3), A(k * a[0], 21.0, o * .6), A(k * a[1], 17.8, o), A(k * a[2], 13.6, o), A(k * a[3], 9.4, o)]
    F1, F2 = ((1.0, .80, .94, -1.6, .5), (1.9, 1, 1)), ((1.9, 1, 1), (1.0, .76, .92, 1.6, .5))
    big = dict(fan=12.5, taper=.80, tail=1.6, thick=.40, ridge=.10, rows=(38, 11))
    # ---- 背后正中 ----
    for name, ch, k, a, o, way, z1, w, hook, ph, tips, beat in (
            ("long_a", "hair_a", 1, (173, 172, 171, 170), .30, ((4, 2.6), (-10, 2.6), (-24, 2.0), (-40, 3.4), (-58, 3.4)), -55, 7.6, (15, 170, 1, .2), .0, F2, 3),
            ("long_a", "hair_a", -1, (171, 171, 171, 170), .05, ((4, 2.4), (-10, 2.4), (-24, 4.0), (-40, 3.6), (-58, 2.2)), -60, 7.4, (15, 170, -1, .2), .5, F1, 3),
            ("long_b", "hair_b_l", 1, (146, 147, 150, 153), .0, ((4, 6.6), (-10, 6.6), (-24, 7.0), (-38, 9.4), (-52, 10.6)), -48, 7.6, (15, 175, 1, .2), .8, F2, 3),
            ("long_b", "hair_b_r", -1, (146, 147, 150, 153), .30, ((4, 6.4), (-10, 6.6), (-24, 8.4), (-38, 9.6), (-52, 9.8)), -45, 7.8, (15, 175, -1, .2), 1.2, F1, 3),
            ("long_c", "hair_c_l", 1, (130, 131, 134, 139), -.5, ((4, 8.8), (-10, 9.2), (-24, 9.6), (-38, 12.4), (-50, 13.6)), -41, 7.0, (15, 185, 1, .1), 1.6, F2, 2),
            ("long_c", "hair_c_r", -1, (130, 131, 134, 139), -.5, ((4, 8.8), (-10, 9.2), (-24, 9.8), (-38, 12.8), (-50, 13.4)), -49, 7.0, (15, 185, -1, .1), .6, F1, 2)):
        lock(name, ch, k, crown(k, a, o), way, 5.0, zl(z1), (o, -1.2, -1.3) if name == "long_c" else o, w, hook, C, ph, tips, mid=True, ln=.86, beat=beat, prof=(1, .92, .90, .98, 1.08, 1.02, .86), **big)
    under = dict(prof=(.7, .95, 1.05, 1.0), taper=.72, tail=1.5, thick=.40, ridge=.10, rows=(17, 9), mid=True, ln=.86)
    lock("mid_a", "hair_a", 0, [A(180, 9.5, -2.8)], ((4, .1), (-60, .1)), 4.0, zl(-62), (-2.7, -2.4, -2.3), 9.6, (13, 160, -1, .1), C, .3, F1, **under)
    for k in (1, -1):
        n = "l" if k > 0 else "r"
        lock("mid_c", "hair_c_" + n, k, [A(k * 148, 9.5, -2.8)], ((4, 6.6), (-20, 7.0), (-40, 9.6), (-56, 9.6)), 4.0, zl(-54 - 3 * k), (-2.4, -2.1, -2.0), 9.0, (13, 170, k, .1), C, .3, F2, **under)
        lock("low_b", "hair_b_" + n, k, [A(k * 158, 8.5, -4.0)], ((4, 4.2), (-40, 4.6), (-66, 4.0)), 3.0, zl(-66 + 3 * k), (-4.2, -3.6, -3.4), 6.8, (12, 150, k, .3), C, .9 + k, F2, **{**under, "layer": "low"})
    # 从一侧斜着搭到另一侧，后背才有前后
    g = dict(prof=(.02, .70, 1.05, 1.05, .95), taper=.70, tail=1.6, thick=.30, ridge=.10, rows=(18, 9), mid=True, ln=.86, beat=2)
    lock("over_a", "hair_a", 1, [A(152, 18.0, -.4), A(156, 14.6, .2), A(160, 10.6, .7)], ((6, 4.6), (-12, 3.4), (-28, -2.4), (-46, -6.4)), 6.0, zl(-41), (1.0, 1.0, 1.1), 5.6, (15, 180, -1, .2), C, .2, F2, **g)
    lock("over_b", "hair_b_r", -1, [A(-138, 16.0, -.5), A(-140, 13.0, .1), A(-143, 9.6, .7)], ((6, 7.4), (-14, 7.0), (-30, 4.0), (-50, 1.0)), 6.0, zl(-49), (1.1, 1.7, 1.9), 5.2, (14, 175, 1, .2), C, .9, F1, **g)
    lock("over_c", "hair_b_l", 1, [A(134, 13.0, -.5), A(138, 9.5, .2)], ((6, 7.6), (-14, 8.4), (-32, 5.4), (-52, 7.0)), 5.0, zl(-37), (.8, 1.3, 1.9), 5.0, (15, 185, 1, .1), C, 1.4, F2, **g)
    g = dict(prof=(.03, .7, 1.05, 1.1), taper=.60, tail=1.5, thick=.40, ridge=.12, rows=(7, 9), mid=True, ln=.86)
    for i, (ch, k, x, z0, z1, w, hook) in enumerate((("a", 1, 1.0, -30, -50, 4.6, (14, 195, 1, .2)), ("a", -1, 3.6, -38, -58, 4.6, (14, 190, 1, .2)), ("b", 1, 8.6, -24, -42, 4.8, (15, 195, 1, .2)),
                                                 ("b", -1, 9.0, -28, -47, 5.0, (15, 195, 1, .2)), ("c", 1, 11.6, -30, -51, 4.6, (14, 190, 1, .2)), ("c", -1, 12.6, -20, -37, 4.6, (15, 195, 1, .2)))):
        lock("curl%d" % i, "hair_a" if ch == "a" else "hair_%s_%s" % (ch, "l" if k > 0 else "r"), k, [], ((z0, x), (z1, x + 1.0)), zl(z0), zl(z1), (.1, 1.5, 2.3), w, (hook[0], hook[1], hook[2] * k, hook[3]), C, 0, **g)
    # ---- 两侧 ----
    for k, n in ((1, "l"), (-1, "r")):
        e = 1.5 * k
        to = lambda az: Facing(fl, k * az)
        ch = lambda q: "hair_%s_%s" % (q, n)
        for q, a, o, way, z1, w, hook, ph, prof in (
                ("d", (118, 119, 123, 128), .05, ((4, 127), (-6, 116), (-20, 113), (-34, 116), (-50, 121), (-70, 128)), -70 + e, 7.4, (16, 185, -1, .1), .2, (1, .84, .82, 1.0, 1.05, 1.0, .9)),
                ("e", (104, 106, 112, 119), .40, ((4, 115), (-6, 106), (-20, 103), (-34, 105), (-50, 110), (-86, 120)), -84 - e, 7.6, (17, 175, 1, .2), .9, (1, .84, .82, 1.0, 1.05, 1.0, .9)),
                ("f", (92, 95, 102, 109), .0, ((4, 110), (-6, 100), (-20, 94), (-34, 94), (-50, 98), (-70, 103)), -64 + e, 7.2, (17, 190, -1, .1), 1.6, (1, .82, .80, 1.0, 1.05, 1.0, .9))):
            lock("long_" + q, ch(q), k, crown(k, a, o), way, 5.0, zl(z1), o, w, hook, S, ph, F1 if q == "e" else F2, beat=3, prof=prof, face=to(dict(d=150, e=122, f=42)[q]), **big)
        g = dict(prof=(.42, .50, .78, 1.0, 1.06, 1.05, 1.02), taper=.74, tail=1.6, thick=.60, ridge=.10, rows=(28, 12), beat=3)
        lock("mid_e", ch("e"), k, [A(k * 110, 9.5, -2.8)], ((4, 110), (-6, 103), (-24, 102), (-50, 106), (-92, 116)), 4.0, zl(-91 + e), (-2.6, -2.2, -2.0), 7.6, (16, 140, 1, .2), S, .5, F2, face=to(120), **g)
        lock("mid_d", ch("d"), k, [A(k * 132, 9.5, -2.8)], ((4, 132), (-6, 119), (-24, 117), (-50, 124), (-84, 136)), 4.0, zl(-80 - e), (-2.6, -2.2, -2.0), 7.8, (15, 130, -1, .2), S, .4 if k < 0 else 1.3, F1, face=to(150), **g)
        g = dict(g, layer="low", rows=(20, 12))
        lock("low_d", ch("d"), k, [A(k * 140, 8.5, -4.0)], ((4, 140), (-6, 124), (-24, 122), (-50, 132), (-94, 148)), 3.0, zl(-95 - e), (-4.4, -4.2, -4.0), 8.6, (15, 130, 1, .2), S, .8, F2, face=to(158), **g)
        lock("low_f", ch("f"), k, [A(k * 112, 8.5, -4.0)], ((4, 114), (-6, 103), (-24, 97), (-50, 98), (-80, 104)), 3.0, zl(-83 + e), (-4.4, -4.2, -4.0), 8.4, (15, 130, -1, .2), S, 1.8, F1, face=to(108), **g)
        for i, (c, z0, h, az, w, o, hook) in enumerate((
                ("f", -3, 24, 96, 4.4, 3.4, (15, 200, -1, 0)), ("f", -14, 24, 90, 5.4, 4.2, (16, 200, 1, .0)), ("d", -34, 23, 114, 6.2, 3.6, (15, 195, 1, .1)), ("f", -30, 24, 94, 6.2, 4.6, (16, 205, -1, .1)),
                ("e", -45, 24, 105, 6.4, 4.2, (16, 195, 1, .2)), ("f", -48, 24, 95, 6.2, 4.6, (16, 200, -1, .1)), ("d", -60, 22, 126, 6.0, 3.6, (15, 195, -1, .2)), ("e", -64, 22, 110, 6.0, 4.0, (15, 185, 1, .2)),
                ("f", -40, 23, 92, 5.0, 4.6, (16, 200, 1, .1)), ("f", -60, 20, 96, 5.0, 4.2, (15, 190, 1, .1)))):
            lobe("lobe%d" % i, ch(c), k, zl(z0 + e), h, az, w, o, hook, to(dict(d=150, e=125, f=46)[c]))
        g = dict(prof=(.05, .8, 1, .9), taper=.5, tail=1.1, thick=.16, ridge=.22, rows=(14, 9))
        for i, (c, way, z0, z1, w, hook, off) in enumerate((
                ("f", ((0, 106), (-30, 94)), 0, -31, 1.4, (13, 200, 1, .2), (.2, 1.4, 1.8)), ("f", ((-24, 93), (-60, 97)), -24, -56, 1.6, (13, 200, -1, .2), (.2, 1.8, 2.0)), ("e", ((-40, 100), (-80, 110)), -44, -78, 1.8, (13, 190, 1, .2), (.2, 1.6, 2.0)))):
            lock("wave%d" % i, ch(c), k, [], way, zl(z0), zl(z1 + e), off, w, hook, S, 1.0 + i, face=to(90 if c == "f" else 125), **g)
        # 从角底下往后收的一片，盖住耳朵上沿，再落进后面
        lock("half", ch("e"), k, [R(k * 74), T(k * 2.6, -.2, -.1), A(k * 76, 20.0, -.15), A(k * 80, 17.2, -.2), A(k * 89, 14.4, -.25), A(k * 103, 12.0, -.15), A(k * 117, 9.6, .1), A(k * 124, 6.4, .5)], ((3, 122), (-14, 106)), 2.0, -15, (.7, .9), 5.0, (8, 120, 1, .3), S, 0,
             ((1.4, 1, 1), (1.0, .72, .88, .8, .3)), prof=(1, 1, .95, .8, .6), taper=.7, tail=1.1, rows=(20, 9), layer="top", fan=12.5)
        # 里衬：从后颈垂下来，前面看是手臂和身体之间那片淡紫，不描边
        g = dict(prof=(.8, .9, 1.1, 1.15, 1, .85), taper=.76, tail=1.8, thick=.5, ridge=.12, rows=(24, 6), layer="in", face=to(14))
        lock("in_b", ch("b"), k, [A(k * 150, 9.0, -5.2)], ((4, 3.6), (-24, 4.6), (-50, 6.4)), 4.0, zl(-50), (-5.0, -5.6, -5.6), 10.0, (9, 90, 1, 0), (1.2, .5), .8, mid=True, **g)
        lock("in_e", ch("e"), k, [A(k * 124, 9.0, -5.2)], ((4, 120), (-10, 108), (-40, 107), (-86, 118)), 4.0, zl(-86), (-5.6, -6.2, -6.4), 13.0, (9, 90, 1, 0), (1.3, .5), .8, **g)
    return out


@functools.lru_cache(4)
def fall(st):
    return Fall(st)


# ---- 剪发 ---------------------------------------------------------------------------------------------
def cut(sh, st):
    """-> [(Lock, 链名或 None, 长发另外带的东西)]"""
    F, K, S, A = sh.front, sh.back, sh.side, sh.at
    X = lambda *p: np.array(p, float)
    R = lambda az, off=-1.2: sh.root(az, .22, off)
    T = lambda x, d, off=0.0: sh.top(x, d, off + .25 * max(0, 1 - abs(math.hypot(x, d - sh.pole) - 2.2) / 1.6))
    out = []

    def L(name, chain, path, width, tips=((1, 1, 1),), **k):
        out.append((Lock(name, path, width, tips, **k), chain, {}))

    def two(k, tips):
        t = [tuple(q) + (0,) * (5 - len(q)) for q in tips]
        return t if k > 0 else [(q[0], q[1], q[2], -q[3], q[4]) for q in t[::-1]]

    # ---- 刘海：从头顶偏前的分缝散开。正中两束交叉，落到两眼之间；两边各一束停在眼睛上面，中间留一条三角形的缝 ----
    g = dict(layer="bang", fan=10, prof=(1, 1.02, 1.06, .98, .72), tail=1.3, rows=(15, 10), cols=2)
    L("bang_b", None, [R(16), T(.45, 2.0, -.2), T(.9, 3.8, -.3), F(1.35, 20.0, -.25), F(1.6, 17.4, -.1), F(1.55, 14.6, -.1), F(1.25, 12.0, -.3), F(.6, 9.6, -.6), F(-.9, 6.2, -1.2)], 4.2,
      ((1.8, 1, 1), (1.1, .66, .86, .7, .1)), **g)
    L("bang_a", None, [R(-16), T(-.45, 2.0, -.1), T(-.9, 3.8, -.05), F(-1.4, 20.0, .1), F(-1.7, 17.4, .25), F(-1.7, 14.7, .25), F(-1.35, 12.1, .1), F(-.5, 9.7, -.25), F(1.3, 6.8, -.85)], 4.2,
      ((1.0, .62, .80, -.9, .1), (1.9, 1, 1)), **g)
    for k, n in ((-1, "r"), (1, "l")):
        j = .15 if k > 0 else 0
        L("bang_side_" + n, None, [R(k * 34), T(k * 1.6, 3.2, -.3 + j), F(k * 3.6, 19.8, -.1 + j), F(k * 5.0, 17.4, .05 + j), F(k * 5.75, 14.8, .05 + j), F(k * 6.0, 12.4, -.1 + j), F(k * 5.5, 10.0, -.4), F(k * 4.3, 8.0 + j, -.9)], 4.5,
          two(k, ((1.8, 1, 1), (1.2, .72, .95, .3, .1))), **g)
    g = dict(layer="bang", fan=0, thick=.10, ridge=.34, prof=(.5, 1, 1), taper=.36, tail=1.05, rows=(5, 7), cols=2)
    for i, (w, pts) in enumerate([                                                # 缝里和眼睛上方的细丝
            (.45, [F(-2.9, 17.2, -.5), F(-3.3, 14.8, -.35), F(-3.3, 12.4, -.4), F(-2.9, 10.2, -.6), F(-2.0, 8.4, -1.1)]),
            (.5, [F(-6.3, 15.6, -.4), F(-6.6, 13.2, -.2), F(-6.6, 11.2, -.3), F(-6.2, 9.4, -.6), F(-5.4, 8.0, -1.0)]),
            (.45, [F(3.0, 17.2, -.6), F(3.4, 14.8, -.35), F(3.4, 12.6, -.4), F(2.9, 10.4, -.7), F(1.9, 8.2, -1.2)]),
            (.5, [F(6.3, 15.6, -.3), F(6.7, 13.0, -.1), F(6.7, 11.0, -.3), F(6.2, 9.2, -.6), F(5.3, 8.1, -1.0)])]):
        L("bang_s%d" % i, None, pts, w, **g)

    # ---- 两侧长鬓：贴着脸颊落到锁骨，再细成几缕搭到胸口，发尾打个小弯。整片在尖耳朵前面 ----
    for k, n in ((-1, "r"), (1, "l")):
        M = lambda x, d, z: X(k * x, d, z)
        ch = "side_" + n
        L("curtain_" + n, ch, [R(k * 56), T(k * 1.9, 1.9, -.05), T(k * 3.7, 3.4, .1), S(4.6, 18.6, .15, k), S(4.3, 16.0, .15, k), S(3.9, 13.2, .1, k), S(3.4, 10.4, .05, k), M(9.42, 3.05, 7.6), M(9.12, 2.75, 4.8),
                                  M(8.6, 2.6, 2.0), M(8.0, 3.3, -.8), M(7.6, 4.8, -4.0), M(7.9, 6.7, -7.4), M(8.7, 8.0, -10.2)], 6.8,
          two(k, ((1.1, .56, .74, -.6, .2), (1.1, .72, .90, -.4, .1), (1.9, 1, 1), (1.0, .62, .80, .5, .2))), prof=(1, 1, 1, .98, .74), layer="side", rows=(24, 12), cols=2, tail=1.5)
        L("curtain_in_" + n, ch, [A(k * 44, 17.0, -1.2), A(k * 45, 14.6, -.9), M(7.9, 5.6, 12.0), M(7.75, 5.0, 9.4), M(7.3, 4.6, 6.6), M(6.9, 4.4, 3.8), M(6.5, 4.6, 1.0), M(6.2, 5.2, -1.6), M(6.3, 6.0, -4.0)], 3.4,
          two(k, ((1.3, 1, 1), (1.0, .62, .84, .5, .2))), thick=.25, prof=(1, 1, .9), taper=.6, fan=0, rows=(9, 7), cols=2, layer="side")
        g = dict(layer="side", fan=0, thick=.3, ridge=.34, tail=1.05, taper=.5, cols=2)
        L("strand_a_" + n, ch, HR.curl([S(3.0, 12.5, .1, k), M(9.6, 2.0, 8.6), M(9.3, 1.9, 4.6), M(8.8, 2.6, .6), M(8.3, 4.0, -3.4), M(8.3, 6.0, -7.0), M(8.9, 7.7, -10.0)], 7.0, 150, (k, .1, .3)), 3.0,
          two(k, ((1.4, 1, 1), (1.0, .70, .90, .7, .3))), prof=(.3, 1, 1, .8), rows=(13, 9), **g)
        L("strand_b_" + n, ch, HR.curl([M(8.7, 3.6, 7.5), M(8.2, 3.4, 4.0), M(7.6, 3.8, .4), M(7.0, 5.2, -3.4), M(6.8, 7.4, -7.0), M(7.1, 9.1, -10.2)], 6.0, 130, (-k, .2, .2)), 2.0, prof=(.3, 1, 1), rows=(11, 9), **g)
        L("strand_c_" + n, ch, HR.curl([S(1.6, 11.0, -.1, k), M(9.75, .6, 7.0), M(9.3, .4, 3.0), M(8.7, 1.0, -1.0)], 5.0, 64, (k, .3, 0)), 1.8, prof=(.3, 1, 1), rows=(8, 8), up=(k, .35, 0), **g)
        L("cheek_" + n, ch, [M(8.6, 4.8, 10.5), M(8.0, 4.8, 8.0), M(7.3, 5.0, 5.8), M(6.5, 5.5, 4.2), M(5.8, 6.2, 3.4)], .8, prof=(.4, 1, 1), rows=(5, 7), **g)

    # ---- 太阳穴往后编的一小股：三缕绞着，从角和耳朵之间过去，到后脑散开翘一个尖 ----
    for k, n in ((-1, "r"), (1, "l")):
        mid = mesh.catmull([A(k * 62, 13.6, -.35), A(k * 72, 13.0, .15), A(k * 86, 12.5, .35), A(k * 100, 12.4, .45), A(k * 114, 12.2, .5), A(k * 127, 11.6, .55), A(k * 138, 10.6, .6)], 61)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(mid, axis=0), axis=1))])
        t, nn = unit(np.gradient(mid, axis=0)), sh.sd(mid)[1]
        b = np.cross(t, nn)
        ease = smooth(s / 3.5) * smooth((s[-1] - s) / 2.5 + .25)
        for i in range(3):
            th = 2 * math.pi * (s / 5.4 + i / 3)
            p = mid + b * (.78 * ease * np.sin(th))[:, None] + nn * (.42 * ease * np.sin(2 * th))[:, None]
            L("braid%d_%s" % (i, n), None, list(p[::2]), 1.35, prof=(.5, 1, 1, 1, .7), fan=0, thick=.15, ridge=.45, taper=.86, rows=(22, 3), cols=2, layer="braid")
        for i, (w, P) in enumerate(((2.0, [(8.8, -8.4, 12.6), (10.6, -9.8, 11.2), (12.5, -11.8, 9.4), (14.4, -13.4, 8.2), (16.3, -15.2, 7.8), (18.4, -17.2, 8.6)]),
                                    (1.2, [(8.9, -7.6, 13.0), (10.8, -8.8, 11.0), (12.8, -10.4, 8.6), (14.8, -11.6, 7.2), (16.6, -12.8, 7.0), (18.0, -13.8, 7.6)]),
                                    (2.3, [(9.0, -8.8, 9.0), (10.8, -10.1, 6.0), (12.8, -11.8, 3.2), (14.8, -13.2, 1.6), (16.6, -14.8, 1.0), (18.6, -16.6, 1.8)]))):
            L("flick%d_%s" % (i, n), None, [X(k * p[0], p[1], p[2]) for p in P], w, prof=(.75, 1, 1), fan=0, thick=.15, ridge=.25, taper=.30, tail=1.35, rows=(7, 11), cols=2, layer="braid", up=(k * .75, -.65, .1))

    # ---- 后面的长发，后颈再垫一层，不露脖子 ----
    out += back(st, fall(st), R, T, two)
    for i, (az, z1) in enumerate(((126, -5), (150, -6), (180, -5), (-150, -6), (-126, -5))):
        L("nape_%d" % i, "hair_a", [A(az, 10, -4.6), A(az, 7, -4.6), A(az, 4, -4.4), A(az, 1, -4.2), A(az, z1 / 2, -4.0), A(az, z1, -3.7)], 6.0, taper=.62, fan=0, rows=(3, 4), cols=2, layer="in")

    # ---- 飞丝：两侧那几根弧线 ----
    for k, n in ((1, "l"), (-1, "r")):
        for i, (w, P) in enumerate([(.5, [(10.3, -7.2, 13.2), (12.9, -8.2, 11.2), (14.8, -9.4, 7.8), (14.6, -10.2, 4.6), (12.9, -10.8, 2.0)]),
                                    (.5, [(12.4, -11.6, 1.6), (15.8, -12.4, -.9), (18.1, -13.0, -4.0), (18.4, -13.4, -7.4)])]):
            pts = [X(k * p[0], p[1], p[2]) for p in P]
            L("wisp%d_%s" % (i, n), None, pts, w, taper=.45, fan=0, prof=(.4, 1, 1), thick=.04, ridge=.5, rows=(8, 8), cols=2, layer="wisp")
    if st.has_ahoge:
        o = sh.top(.3, 4.4, -1.0)
        P = [(0, -.2, -.3), (.3, .6, 1.0), (1.7, 1.4, 2.2), (3.1, 1.7, 3.8), (3.2, 1.2, 5.4), (2.2, .2, 6.5), (.7, -1.2, 6.8), (-.8, -2.5, 6.5), (-1.9, -3.4, 5.7)]
        L("ahoge", "ahoge", [o + p for p in np.array(P)], 1.25, fan=0, prof=(.30, .75, 1), taper=.36, tail=1.1, thick=.08, ridge=.40, rows=(9, 14), cols=2, layer="ahoge", up=(.3, 1, .2))
    return out


# ---- 组装 ---------------------------------------------------------------------------------------------
DENSITY = {"bang": (1.5, 1.0), "side": (1.4, .85), "top": (1.2, .7), "braid": (1.5, .8), "ahoge": (1.5, 1), "wisp": (1, .5), "long": (1.0, .42), "low": (.8, .34), "in": (.45, .2), "scalp": (.45, .45)}      # 图集里横、竖各给多密


@functools.lru_cache(4)
def compose(st):
    sh, sk = HR.Shell(SHELL), HR.Skull()
    air, ms = Drape(sh), []
    for L, ch, more in cut(sh, st):
        m = HR.solid(more.get("shell", air), L, sk)
        m.update(chain=ch, **more)
        if "shell" in more and L.layer != "in":                                    # 宽发片拐弯时会扭，太薄的话背面会从正面穿出来，露出一块墨色
            u = np.asarray(m["u"])
            m["v"] = m["v"] - m["frame"].at(u)[2] * ((.60 if L.name[:3] in ("mid", "low") else .35) * np.asarray(m["back"]) * (1 - smooth((u - .72) / .2)))[:, None]
        if L.layer in ("bang", "side", "top", "braid"):
            near = np.where(m["back"] > 0, *((.38, .5) if L.layer == "bang" else (.24, .36)))
            if not L.fan:
                near = near - .75 * (1 - smooth(m["u"] / .16))
            up = m["v"][:, 2] > 1.5                                               # 下巴以下头面的距离场不可靠
            for _ in range(3):
                d, n = sk.sd(m["v"])
                m["v"] = m["v"] + n * (np.clip(near - d, 0, None) * up)[:, None]
        ms.append(m)
    ms.append(dict(HR.scalp(sh, sk, st.hairline), chain=None))
    fake = [dict(uv=m["uv"], frame=SimpleNamespace(s=[(m["frame"].s[-1] if m["frame"] else 7.0) * DENSITY[m["lock"].layer][1]]),
                 lock=SimpleNamespace(width=(m["lock"].width if m["frame"] else 27.0) * DENSITY[m["lock"].layer][0])) for m in ms]
    HR.pack(fake, st.size, 4)
    for m, q in zip(ms, fake):
        m["rect"], m["tex"] = q["rect"], q["tex"]
    HR.occlude(ms, nx=9, step=1.0)
    return sh, ms


# ---- 飘动链 -------------------------------------------------------------------------------------------
FEEL = {"hair": dict(kind="hair", stiff=.50, drag=.46, gravity=.20, radius=.022, limit=32), "side": dict(kind="hair", stiff=.60, drag=.42, gravity=.20, radius=.010, limit=26), "ahoge": dict(kind="hair", stiff=.55, drag=.22, gravity=.02, radius=.004, limit=45)}


MID = dict(a=0, b=5.6, c=9.4, d=113, e=105, f=97)                                    # 每条链走在哪里：前三条离中线几厘米，后三条是方位角


def chains(ms, st):
    """链名 -> (从根到梢的点, 顶点高度对应第几节)。节点取走向本身，不带波浪，链子摆起来才不打架。"""
    out = {}
    names = sorted({m["chain"] for m in ms if m["chain"]})
    for name in names:
        fam = name.split("_")[0]
        g = [m for m in ms if m["chain"] == name]
        if fam == "hair":
            q, k = name.split("_")[1], -1 if name.endswith("_r") else 1
            low = min(m["frame"].C[:, 2].min() for m in g if m["lock"].layer != "in")
            z = np.linspace(2.5, low + 5, 6 if q in "abc" else 8)
            fl = fall(st)
            P = np.array([fl.at(fl.az(k * MID[q], a) if q in "abc" else k * np.interp(-a, (0, 6, 34, 70), np.array([4, 0, 0, 14]) + MID[q]), a, -1.8) for a in z]) * [0 if q == "a" else 1, 1, 1]
        elif fam == "side":
            fr = next(m for m in g if m["lock"].name.startswith("strand_a"))["frame"]
            z = np.linspace(4.0, -13.5, 5)
            low = np.minimum.accumulate(fr.C[:, 2])
            P = np.stack([np.interp(-z, -low, fr.C[:, i]) for i in (0, 1)] + [z], -1)
        else:
            fr = g[0]["frame"]
            P, z = fr.at(np.array([.12, .40, .70, 1.0]))[0], None
        out[name] = (P, z)
    return out


def springs(ch, ids, ms):
    o = np.concatenate([[0], np.cumsum([len(ms[i]["v"]) for i in ids])])
    out = []
    for name, (P, z) in ch.items():
        N = len(P) - 1
        w = np.zeros((N + 1, o[-1]))
        for k, i in enumerate(ids):
            if ms[i]["chain"] != name:
                continue
            fr, u = ms[i]["frame"], ms[i]["u"]
            t = (u - .12) / .88 * N if z is None else np.interp(-np.interp(u, fr.u, np.minimum.accumulate(fr.C[:, 2])), -z, np.arange(N + 1), left=-1)
            if z is not None:                                                    # 链根往上也留一段过渡
                y = np.interp(u, fr.u, fr.C[:, 2])
                t = np.where(y > z[0], (z[0] - y) / (z[0] - z[1]), t)
            w[:N, o[k]:o[k + 1]] = [np.clip(t - j + .5, 0, 1) for j in range(N)]
        if w.any():
            out.append(dict(name=name, parent="Head", points=[tuple(map(float, p)) for p in H.world(P, HR.CHIN)], w={j: w[j] - w[j + 1] for j in range(N)}, feel=FEEL[name.split("_")[0]]))
    return out


# ---- 贴图 ---------------------------------------------------------------------------------------------
def paint_lock(st, m, w, h, seed):
    """白发：底色几乎是白的，层次全在淡紫的折面、发丝线和压住的地方。"""
    g = np.random.default_rng(seed)
    L, fr = m["lock"], m["frame"]
    W, HH = w * 2, h * 2
    wc, hc = (60.0, 16.0) if fr is None else (max(L.width, .5), fr.s[-1])
    x, y = (np.arange(W, dtype=np.float32) + .5) / W, ((np.arange(HH, dtype=np.float32) + .5) / HH)[:, None]
    X, Y = x * wc, y * hc
    q = m["maps"]
    co = np.meshgrid(np.linspace(0, q.shape[0] - 1, HH), np.linspace(0, q.shape[1] - 1, W), indexing="ij")
    ao, lee = (map_coordinates(q[..., k], co, order=1).astype(np.float32) for k in (1, 2))
    base, fold, deep, tip, line, gloss = map(HR.rgb, (st.base, st.fold, st.deep, st.tip, st.line, st.gloss))
    col = np.broadcast_to(base, (HH, W, 3)).astype(np.float32).copy()

    def lay(c, k):
        nonlocal col
        col += (c - col) * k[..., None]
    crown = L.layer in ("bang", "side", "top") or L.name[:5] == "long_"
    full = lambda a: np.broadcast_to(a, (HH, W)).astype(np.float32)
    long = L.layer in ("long", "low")
    if crown and L.fan:
        lay(fold, full(.75 * (1 - smooth(Y / 7.5))))                               # 发根
    lay(tip, full(.8 * smooth((hc - Y) / 16 * -1 + 1)))                            # 梢
    if fr is not None:
        n = lambda cm: max(int(wc / cm), 1)
        calm = .45 + .55 * smooth((Y - 38) / 30) if L.name[:5] == "long_" else .5 if L.name[:4] == "over" else 1      # 后背上半截留得干净些，波浪那一段才热闹
        s = HR.streaks(g, W, HH, n(1.0) + 2, (.18 / wc, .55 / wc), hc / 13)         # 折进去的一片片：边是利落的，两头尖
        lay(fold, .62 * calm * smooth((s - .55) / .16))
        lay(deep, .34 * calm ** 2 * smooth((s - 1.15) / .16))
        s = HR.streaks(g, W, HH, n(.45) + 2, (.06 / wc, .20 / wc), hc / 8)
        lay(fold, .45 * calm * smooth((s - .5) / .3))
        lay(gloss, .7 * smooth((-s - .5) / .3))
        ex = full(np.minimum(X, wc - X)[None]).copy()
        for c, o in m["grooves"]:
            ex = np.minimum(ex, np.abs(X - c * wc)[None] + 1.5 * (1 - smooth((y - (o - .30)) / .30)))
        lay(fold, (.55 if long else .70) * np.exp(-(ex / (.26 if long else .40)) ** 1.5))
        if wc > .8:
            lay(line, .62 * HR.strokes(g, W, HH, wc, n(.62) + 1, .055, (.12, .40)))
            lay(line, .34 * HR.strokes(g, W, HH, wc, n(.45) + 1, .040, (.08, .25)))
        if crown and wc > 2.4 and L.layer != "side" or L.name[:7] == "curtain" and L.fan:       # 天使环
            z = q[..., 0]
            d = np.abs(z - st.ring[0] - g.uniform(-.4, .4))
            top = max(int(len(d) * (.30 if hc > 60 else .62)), 2)
            if d[:top].min() < 1.2:
                r = gaussian_filter1d(d[:top].argmin(0).astype(float), 1.2) / (len(d) - 1)
                ring = np.interp(x, np.linspace(0, 1, q.shape[1]), r) * hc + .5 * (1 - (2 * x - 1) ** 2) + g.uniform(-.4, .4)
                high = st.ring[1] * g.uniform(.75, 1.2)
                around = np.exp(-((Y - ring - high * .1) / (high * 1.15)) ** 2)
                lay(fold, .50 * around)                                            # 白发上的亮环要靠两边压一点紫才看得见
                lay(gloss, np.clip(1.15 * HR.halo(g, X, Y, x, wc, ring, high), 0, 1))
        lay(line, .55 * np.exp(-(ex / .055) ** 2))
    if "dip" in m:                                                                  # 浪底压一层淡紫，浪尖留白；越往下越紫
        lay(fold, full(.42 * smooth((np.interp(y, *m["dip"]) + .10) / .9)))
        lay(fold, .22 * smooth((-48 - map_coordinates(q[..., 0], co, order=1)) / 40))
    k = 1 - np.minimum(smooth((ao - .20) / .50), .10 + .90 * smooth((lee - .12) / .5))
    if L.name[:5] == "long_":                                                      # 发旋后面压着好几层的根，遮挡照画会脏成一块一块
        k = k * smooth((Y - 12) / 14)
    lay(fold, .80 * smooth(k / .6))
    lay(deep, .50 * smooth((k - .5) / .5))
    if L.layer == "bang":
        lay(HR.rgb(st.warm), full(smooth((y - .84) / .16) * .55))
    if L.layer in ("in", "scalp"):
        col *= np.array([.945, .925, .985], np.float32)
    elif L.layer == "low" or L.name[:3] == "mid":                                   # 底下两层依次暗一点，层次才分得开
        col *= np.array([.965, .95, .99] if L.layer == "low" else [.985, .978, .996], np.float32)
    col = np.clip(col, 0, 1)
    return (col[::2, ::2] + col[1::2, ::2] + col[::2, 1::2] + col[1::2, 1::2]) / 4


def paint(st, path):
    from PIL import Image
    _, ms = compose(st)
    S = st.size
    img = np.tile(HR.rgb(st.fold), (S, S, 1))
    for i, m in enumerate(ms):
        x, y, w, h = m["rect"]
        img[y - 4:y + h + 4, x - 4:x + w + 4] = np.pad(paint_lock(st, m, w, h, 40 + i), ((4, 4), (4, 4), (0, 0)), mode="edge")
    Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype("uint8"), "RGB").save(path)
    return path


# ---- 对外 ---------------------------------------------------------------------------------------------
def build(b=None, st=None):
    st = st or Style()
    sh, ms = compose(st)
    ch, out = chains(ms, st), []
    for name, layers, ink in (("chatgpt_hair_cap", ("scalp",), 0), ("chatgpt_hair", ("bang", "side", "top", "braid", "long", "low"), st.ink_w), ("chatgpt_hair_in", ("in",), 0), ("chatgpt_hair_ahoge", ("ahoge",), st.ink_w),
                              ("chatgpt_hair_wisp", ("wisp",), st.ink_w * .35)):
        ids = [i for i, m in enumerate(ms) if m["lock"].layer in layers]
        if not ids:
            continue
        g = [ms[i] for i in ids]
        v, f = mesh.join([(m["v"], m["f"]) for m in g])
        nm = []
        for m in g:                                                               # 长发按自己那张外壳的朝向吃光：后背是一整片明暗，往下再放出一点波浪的起伏
            if "shell" in m:
                w = smooth((m["v"][:, 2] + 50) / 30)[:, None]
                q = unit(HR.shading(m["shell"], m, .97) * w + HR.shading(m["shell"], m, .74) * (1 - w))
                top = smooth((m["v"][:, 2] - 6) / 8)[:, None] * (m["back"][:, None] < .5)       # 头顶那一圈正好在明暗交界上，一束一个朝向会花成一块一块
                nm.append(unit(q * (1 - top) + HR.world_n(m["shell"].sh.sd(m["v"])[1]) * top) if m["lock"].layer != "in" else q)
            else:
                nm.append(HR.shading(sh, m))
        nm = np.concatenate(nm)
        out.append(Strands(name, H.world(v, HR.CHIN), f, "chatgpt_hair", np.concatenate([m["tex"] for m in g]), ink, st.ink, bones={"Head": np.ones(len(v))}, springs=springs(ch, ids, ms), normals=nm,
                           thin=np.concatenate([m["thin"] * (1 - .55 * smooth((m["v"][:, 2] + 34) / 16) if m["lock"].layer in ("long", "low") else 1) for m in g])))      # 后背那一片束多，墨线细一点才不像栅栏
    return out


def mats(texdir, st=None):
    st = st or Style()
    os.makedirs(texdir, exist_ok=True)
    return {"chatgpt_hair": Mat("#FFFFFF", st.shade, paint(st, texdir + "/chatgpt_hair.png"), kind="hair", edge=.44)}
