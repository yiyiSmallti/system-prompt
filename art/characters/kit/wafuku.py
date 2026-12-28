"""和服类：小袖、作务衣、半缠，配袴、束脚裤、内襟、汗衫和露出来的胳膊。一个 Style 就是一个人的一身。

    w = closet.outfit(hands={}, wafuku=dict(st=wafuku.WEAR["miko"]), zori=dict(st=zori.WEAR["miko"]))

上衣和开衫用同一套做法：在垂手站姿里定形（版型表是约束，中间最小二乘光顺），折痕表同时推网格、画影子，最后按权重倒回 T 姿。
布线、展平、折痕、打光、排图直接用 cardigan.py 的函数；它的网格疏密写在模块常量里，所以这里另载入一份、改成配角的疏密，不碰开衫自己那份。
领子是一整条带子：从左襟下摆绕过后颈到右襟下摆。斜襟左片在外、右片往里让 9 毫米。上衣的表用厘米，裤子、袴、胳膊用米。
"""
import importlib.util
import os
import sys
from dataclasses import dataclass, replace
from functools import lru_cache

import numpy as np
from PIL import Image
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.ndimage import distance_transform_edt
from scipy.spatial import cKDTree

import body as B
import cardigan
import legs
import mesh
import parts as PT
import skirt
from parts import Mat, Part


def _copy(mod):
    """同一份源码另载一份，改它的模块常量不影响原来的。"""
    spec = importlib.util.spec_from_file_location("_wafuku_" + mod.__name__, mod.__file__)
    m = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = m                                                 # dataclass 要按模块名找回自己
    spec.loader.exec_module(m)
    return m


def _loom():
    m = _copy(cardigan)
    m.NECK_N, m.SHO, m.SIDE, m.LOW, m.UP, m.RINGS, m.STACK, m.SEW = 5, 7, 8, 18, 11, 20, 10, 4
    m.BACK_N = m.NECK_N + m.SHO
    m.J, m.JB, m.JF = m.BACK_N + m.SIDE + m.SHO, m.BACK_N, m.BACK_N + m.SIDE
    m.TOP, m.M = m.LOW + m.UP, m.SIDE + 2 * m.UP
    m.RIB, m.ROUND = 1.3, (.7, .7)
    m.COARSE = {k: .45 for k in ("in_back", "in_front", "in_sleeve", "band_in", "pocket_in")}
    return m


C = _loom()
SK = _copy(skirt)
SK.ROWS = np.array([-.018, .055, .125, .19, .25, .31, .37, .43, .49, .54, .59, .64, .70, .77, .85, .93, .988, 1.0])      # 胯和膝盖多几行，弯起来才圆
unit, step, curve, along, arc, Fold = C.unit, C.step, C.curve, C.along, C.arc, C.Fold
NECK_N, LOW, UP, TOP, J, JB, JF, M, RINGS = C.NECK_N, C.LOW, C.UP, C.TOP, C.J, C.JB, C.JF, C.M, C.RINGS


# ==== 版型 ==============================================================================================
@dataclass(frozen=True)
class Cut:
    """上衣的纸样，站姿、左半边、厘米。换尺寸改这里。"""
    trunk: tuple                             # 衣身每个高度：(z, 半宽, 前中 y, 后中 y)，第一行就是下摆
    edge: tuple                              # 领子外沿 (x, y, z)，下摆到后颈正中；y 给 None 就贴着衣身
    seam: tuple                              # 领子和衣身的缝，点数、高度和 edge 对应；第 turn 个点是肩线起点
    turn: int
    end: tuple                               # 袖口到哪儿：(绕手臂的角度, 离肩关节多远)；0 外侧、90 前、180 内侧、270 后
    tube: tuple                              # 袖子四面多宽：(袖长比例, 外, 内, 前, 后)
    broad: float = 1.                        # 落肩多少，1 和开衫一样宽
    square: float = 2.3                      # 袖子横截面多方
    under: float = 0.                        # 斜襟：右片往里让多少，0 是对襟敞开


def _x(x, k):
    """落肩的宽窄：离脖子 8 厘米以内不动，外面按比例收。"""
    x = np.asarray(x, float)
    return np.where(x > 8, 8 + (x - 8) * k, x)


_NAPE = ((5.7, .8, 138.3), (5.6, 3.6, 138.5), (4.5, 6.6, 138.4), (2.6, 8.4, 138.2), (0, 9.0, 138.1))
_NAPE_S = ((8.8, -.7, 135.9), (8.7, 2.6, 136.2), (7.8, 6.0, 135.9), (6.0, 8.7, 135.2), (3.4, 10.4, 134.6), (0, 10.9, 134.3))


def crossed(hem, low, apex, knee, band=5., slope=.39):
    """斜襟领子的两条线。apex 是 V 尖的高度，外沿往下每厘米斜 slope，到 x = low、z = knee 折成竖直。"""
    z = apex
    e = [(low, None, hem), (low, None, hem + (knee - hem) * .5), (low + .15, None, knee - 3), (low + 1.6, None, knee + 4.5)]
    for d in (18., 12.5, 7.):
        if z - d > knee + 7:
            e.append((-slope * d, None, z - d))
    e += [(0, -10.5, z), (1.6, -9.2, z + 3), (3.3, -6.8, z + 5.7), (4.8, -3.4, z + 7.9)]
    w = band * np.hypot(1, slope)
    s = [(x + (band if h <= knee else w), None, h) for x, _, h in e if h < z - 1]
    s += [(w - .3, -10.2, z - .3), (6.7, -7.9, z + 2.4), (8.0, -4.6, z + 4.6), (8.6, -2.4, z + 5.7)]
    k = z - 129.5
    nape = [(x, y, h) for x, y, h in _NAPE]
    e, s = e + nape, s + list(_NAPE_S)[1 if k > .8 else 0:]
    if k > .8:
        s.insert(len(s) - 5, (8.75, .2, 136.0))
    return tuple(e), tuple(s), len(s) - 5


def _samue(hem, trunk, low, knee, band, broad, end, tube, apex=129.5):
    e, s, t = crossed(hem, low, apex, knee, band)
    return Cut(trunk, e, s, t, end, tube, broad, under=.95)


_SLEEVE = ((0, 6.2, 5.0, 6.0, 6.0), (.3, 6.3, 5.0, 6.3, 6.2), (.65, 6.8, 5.2, 6.9, 6.8), (1, 7.4, 5.8, 7.5, 7.4))
CUTS = {
    # 小袖：衣身塞进袴腰，上面松松鼓出一圈；袖子从肘往下越来越宽，里侧兜下来一大片
    "kosode": _samue(99, ((99, 11.4, -8.6, 9.0), (104, 11.0, -8.6, 8.6), (107.5, 11.6, -9.3, 9.2), (110, 13.0, -10.7, 10.8), (113, 13.7, -11.4, 11.5)), -7.2, 104, 4.8, .88,
                     ((0, 42.5), (45, 42.6), (90, 45), (135, 51.5), (180, 57.0), (215, 57.0), (270, 50), (315, 44)),
                     ((0, 6.2, 5.0, 6.0, 6.0), (.25, 6.2, 5.0, 6.6, 6.4), (.5, 6.4, 5.4, 8.0, 8.4), (.75, 6.6, 7.4, 9.8, 11.4), (1, 6.8, 9.2, 11.2, 13.4)), 128.4),
    "samue": _samue(74.5, ((74.5, 17.2, -11.2, 13.6), (82, 17.7, -11.3, 13.6), (88, 17.8, -11.1, 13.2), (95, 16.8, -10.9, 12.0), (102, 15.2, -10.8, 11.2), (107, 14.4, -10.9, 11.0), (113, 14.2, -11.4, 11.5)),
                    -8.6, 107, 4.6, .86, ((0, 32), (90, 33.6), (180, 36.4), (270, 34)), _SLEEVE),
    # 袖子卷到肘上：管子短，外面再翻一道厚边
    "rolled": _samue(83, ((83, 17.8, -11.6, 14.4), (88, 17.5, -11.5, 13.9), (95, 15.9, -11.1, 11.8), (102, 14.7, -11.0, 11.2), (107, 14.5, -11.1, 11.1), (113, 14.6, -11.5, 11.6)),
                     -8.3, 101, 5.2, .92, ((0, 21.6), (90, 22.2), (180, 23.4), (270, 22.4)),
                     ((0, 6.4, 5.2, 6.2, 6.2), (.5, 6.6, 5.0, 6.4, 6.4), (.85, 6.4, 4.7, 6.2, 6.3), (1, 5.8, 4.5, 5.8, 5.9))),
    "hanten": Cut(((72, 18.8, -12.6, 14.6), (80, 18.6, -12.6, 14.5), (90, 17.6, -12.3, 13.8), (100, 16.4, -12.1, 12.9), (107, 15.6, -12.0, 12.5), (113, 15.4, -12.0, 12.4)),
                  ((4.5, None, 72), (4.3, None, 85), (4.2, None, 100), (4.2, None, 112), (4.3, -11.9, 121), (4.6, -10.8, 126.5), (5.0, -8.8, 131), (5.5, -5.6, 134.8), (5.9, -2.0, 137.2)) + _NAPE[:1] + ((5.8, 3.4, 138.2), (4.7, 6.7, 138.1), (2.7, 8.6, 138), (0, 9.2, 138)),
                  ((8.8, None, 72), (8.6, None, 85), (8.5, None, 100), (8.5, None, 112), (8.6, -11.0, 121), (8.8, -9.8, 126.2), (9.1, -7.4, 130.6), (9.3, -4.3, 133.8), (9.3, -1.4, 135.5), (9.3, .8, 136.1)) + ((9.1, 2.8, 136.3), (8.2, 6.1, 136.0), (6.3, 8.8, 135.3), (3.5, 10.5, 134.6), (0, 11.0, 134.3))[0:],
                  10, ((0, 34.6), (90, 36.2), (180, 39), (270, 36.8)),
                  ((0, 7.0, 5.4, 6.6, 6.6), (.3, 7.1, 5.3, 6.9, 6.8), (.65, 7.7, 5.4, 7.5, 7.5), (1, 8.4, 6.2, 8.1, 8.2)), 1.),
}
SHOULDER = C.SHOULDER[1:]
Z1 = C.HOLE_F[0, 2]

# ---- 折痕（写法见 cardigan.Fold）------------------------------------------------------------------------------
_ARM = C.FOLDS[:4]                            # 肩头吊到腋下的两滴，前后各一对
_NEARHOLE = (
    Fold("f", ((13.0, 111.5, .05, .1, 0, .2), (11.4, 108.6, .2, .9, .14, .42), (9.0, 105.4, .22, 1.0, .16, .40), (6.6, 103.4, .05, .1, 0, 0)), 1),
    Fold("k", ((12.6, 113, .05, .1, 0, .2), (11.2, 109.4, .22, 1.2, .16, .44), (9.0, 105.4, .24, 1.3, .20, .44), (6.4, 102.4, .06, .12, 0, .1)), 1),
    Fold("k", ((-12.8, 111, .05, .1, 0, .2), (-11.8, 107, .22, 1.3, .16, .42), (-10.0, 102, .24, 1.4, .20, .42), (-7.8, 98, .06, .12, 0, .1)), -1),
    Fold("k", ((9.6, 127.5, .06, .1, 0, 0), (10.4, 123, .22, 1.4, .10, .24), (11.8, 118, .22, 1.2, .16, .34), (12.8, 114.2, .05, .1, 0, .2)), 1),
    Fold("k", ((-9.2, 126.5, .06, .1, 0, 0), (-10.2, 122.4, .22, 1.4, .10, .24), (-11.7, 117.4, .22, 1.2, .16, .34), (-12.8, 113.8, .05, .1, 0, .2)), -1))
_SWING = (                                    # 宽袖外侧、后侧顺着袖长甩下去的两片
    Fold("s", ((-20, 5, .05, .08, 0, 0), (-28, 10, .2, 1.0, .12, .30), (-40, 17, .25, 1.6, .20, .42), (-52, 25, .22, 1.5, .18, .42), (-60, 31, .05, .1, 0, .2)), -1),
    Fold("s", ((14, 8, .1, .2, 0, 0), (20, 14, .24, 1.2, .10, .26), (32, 22, .25, 1.6, .16, .34), (42, 30, .08, .3, 0, .1)), 1))
_BIG = (                                      # 小袖：大袖兜下来的长影子
    Fold("s", ((36, 18, .05, .1, 0, 0), (44, 26, .22, 1.2, .14, .32), (54, 35, .25, 2.4, .24, .40), (62, 43, .06, .2, 0, .2)), 1),
    Fold("s", ((-30, 14, .05, .1, 0, 0), (-38, 22, .22, 1.2, .14, .32), (-46, 32, .25, 2.6, .26, .42), (-52, 42.5, .08, .3, .05, .3)), -1),
    Fold("s", ((112, 26, .05, .1, 0, 0), (122, 34, .22, 1.4, .16, .34), (132, 43, .25, 2.4, .22, .40), (140, 51, .06, .2, 0, .2)), 1),
    Fold("s", ((-104, 24, .05, .1, 0, 0), (-116, 33, .22, 1.6, .18, .34), (-128, 43, .25, 2.8, .26, .42), (-138, 54, .06, .2, 0, .2)), -1))
_SKIRT = C.FOLDS[17:21] + (C.FOLDS[5],)         # 后背顺到下摆的长褶，前面腰里甩出来的一道
_WAIST = (                                    # 后腰被围裙带勒出来的
    Fold("k", ((3.0, 108.5, .05, .1, 0, 0), (4.6, 104.8, .2, .9, .14, .36), (7.8, 101.0, .22, 1.2, .18, .42), (11.4, 98.4, .05, .1, 0, .1)), -1),
    Fold("k", ((-2.4, 107.0, .05, .1, 0, 0), (-4.4, 103.6, .2, .9, .14, .36), (-7.8, 99.8, .22, 1.2, .18, .42), (-11.6, 97.2, .05, .1, 0, .1)), 1))
_ROLL = (                                     # 卷起来的袖子上面堆的
    Fold("s", ((-62, 13.4, .04, .08, 0, 0), (-30, 15.2, .18, .7, .16, .46), (2, 16.4, .20, 1.0, .20, .50), (34, 15.6, .18, .7, .16, .44), (58, 13.8, .04, .08, 0, 0)), -1),
    Fold("s", ((78, 11.5, .05, .1, 0, 0), (62, 14.0, .18, .8, .16, .46), (40, 16.8, .18, .7, .12, .4), (24, 18, .04, .08, 0, 0)), 1),
    Fold("s", ((-40, 7.0, .05, .1, 0, 0), (-56, 10.5, .2, 1.0, .16, .42), (-80, 14.5, .2, 1.0, .16, .42), (-100, 17, .05, .1, 0, 0)), -1))
_FLUFF = (                                    # 小袖鼓在袴腰上面的一圈
    Fold("f", ((10.6, 113.6, .05, .1, 0, 0), (9.4, 111.4, .18, .8, .10, .34), (7.6, 109, .2, 1.4, .10, .36), (6.6, 107.6, .06, .2, 0, .2)), 1),
    Fold("f", ((5.4, 113.2, .05, .1, 0, 0), (4.6, 111, .16, .6, .08, .30), (3.8, 108.6, .16, .9, .08, .32), (3.4, 107.4, .06, .2, 0, .2)), 1),
    Fold("k", ((5.0, 114.4, .05, .1, 0, 0), (4.8, 111.8, .16, .8, .10, .30), (4.4, 109, .18, 1.2, .10, .34), (4.2, 107.5, .06, .2, 0, .2)), 1),
    Fold("k", ((-6.2, 114, .05, .1, 0, 0), (-5.8, 111.6, .16, .8, .10, .30), (-5.2, 108.8, .18, 1.2, .10, .34), (-5.0, 107.5, .06, .2, 0, .2)), -1))
FOLDS = {"kosode": _ARM + _NEARHOLE[3:] + tuple(C._IN and (Fold("s", C._IN, 1), Fold("s", C._IN2, -1))) + _BIG + _FLUFF,
         "samue": _ARM + _NEARHOLE + (Fold("s", C._IN, 1), Fold("s", C._IN2, -1), Fold("s", C._EL, 1), Fold("s", C._EL2, -1)) + _SWING + _SKIRT,
         "rolled": _ARM + _NEARHOLE[1:] + _WAIST + (Fold("s", C._IN, 1), Fold("s", C._IN2, -1)) + _ROLL,
         "hanten": _ARM + _NEARHOLE[3:] + (Fold("s", C._IN, 1), Fold("s", C._IN2, -1)) + _SWING}


# ==== 参数 ==============================================================================================
@dataclass(frozen=True)
class Style:
    """一个人的一身。颜色之外的开关：pants 束脚裤、hakama 袴、collar 内襟颜色、vest 汗衫颜色、arms 露出来的胳膊从哪里开始（T 姿离中线多少米，0 不做）。"""
    cut: str = "samue"
    main: str = "#7A2F42"
    light: str = "#8C3C4F"
    deep: str = "#4E1C31"
    line: str = "#38142A"                    # 缝线、窄缝
    inside: str = "#5A2236"                  # 里子
    band: str = None                         # 领子颜色，不给和大身一样
    thread: str = None                       # 明线颜色，不给就只有暗线
    shade: str = "#C6B9D6"
    ink: str = "#2A1226"
    thick: float = .45
    roll: float = 0.                         # 袖口往外卷多宽
    quilt: tuple = ()                        # 绗缝：一格多宽、多高、鼓多少
    pocket: tuple = ()                       # 贴袋：离领缝、离下摆、宽、高、袋口斜多少（厘米）
    pockets: int = 1                         # 1 只有左边，2 左右都有
    tie: float = 0.                          # 腰侧系带的高度，0 没有
    tie_w: float = 1.7
    tie_len: float = 10.
    collar: str = None
    vest: str = None
    pants: bool = False
    hakama: str = None                       # 袴的颜色
    arms: float = 0.
    skin: str = None                         # 胳膊的肤色和背光色，不给跟脸走；要和这个人的脸、hands.Tone 同一个颜色
    skin_shade: str = None
    sway: bool = False                       # 大袖子的飘动链


WEAR = {
    "miko": Style("kosode", "#F6F3F8", "#FFFFFF", "#C4BCD8", "#8E86A6", "#AE2733", shade="#CFC9E2", ink="#4A4460", collar="#BA2834", hakama="#B82B37", arms=.330, skin="#FEF1EA", sway=True),
    "ramen_uncle": Style("rolled", "#3B4163", "#495075", "#272A47", "#191B33", "#2E3250", shade="#B9B6D4", ink="#15172E", roll=5.4, pocket=(4.6, 3.2, 9.4, 10.6, 0.), tie=99.5, tie_w=2.3, tie_len=10.5, arms=.205, skin="#EBBE96"),
    "mask_seller": Style("samue", collar="#F1E8DA", thread="#C08A97", pocket=(6.6, 34.0, 8.6, 9.6, 0.), tie=110.0, tie_w=2.0, tie_len=9.0, pants=True, arms=.300, skin="#FCEADD"),
    "river_grandpa": Style("hanten", "#3E4262", "#4B5072", "#292B47", "#1B1C33", "#4A4E6C", band="#363A58", thread="#C9CCDA", shade="#B9B6D4", ink="#14162C", thick=.8,
                           quilt=(8.6, 9.6, .42), pocket=(2.2, 3.0, 11.0, 12.4, 0.), pockets=2, vest="#F1F0F2", arms=.320, skin="#B87F58"),
}


# ==== 上衣的底形 ==========================================================================================
def _hole(P, k):
    P = np.array(P, float)
    P[:, 0] = _x(P[:, 0], k)
    return P


class Form:
    """一件上衣的约束：衣身横截面、领子两条线、袖窿。side = -1 是斜襟压在底下的右片（也按左半边的坐标写）。"""

    def __init__(self, st, side):
        self.c = c = CUTS[st.cut]
        self.side = side
        t = np.array(c.trunk, float)
        self.hem, self.taper = t[0, 0], 20                                      # 从袖窿底往下多少厘米以内，衣身慢慢变宽去接袖窿
        if st.hakama:                                                          # 塞在袴腰里的一段照袴的腰围收，到腰带上沿才鼓出来
            self.taper = 1.6
            K = SK.Cone(B.Body(), _dress(st))
            q = [K.at(np.array([.25, 0, .5]), z * .01) * 100 for z in (99, 103, 107, 110, 111.3)]
            t = np.array([[z, p[0, 0] - m, p[1, 1] + m, p[2, 1] - m] for z, m, p in zip((99, 103, 107, 110, 111.3), (3., 2.2, 1.2, .8, .8), q)] + [t[-1]])
        self._t = PchipInterpolator(t[:, 0], t[:, 1:])
        self.hf, self.hb = _hole(C.HOLE_F, c.broad), _hole(C.HOLE_B, c.broad)
        self.fork = _hole([C.CROTCH], c.broad)[0]
        self.E, self.S = self.line(c.edge), self.line(c.seam)
        sh = _hole(np.concatenate([[[8.7, 2.6, 136.2]], SHOULDER]), c.broad)
        sh[0] = self.S[c.turn]
        self.shoulder = sh

    def sink(self, P):
        """右片往里让。"""
        P = np.array(P, float)
        if self.side < 0 and self.c.under:
            P[..., 1] += self.c.under * step(P[..., 0], 10.5, 4.5) * step(P[..., 2], 136, 131.5) * (P[..., 1] < 0)
        return P

    def ring(self, z):
        """高度 z 的横截面：从后中绕过左侧、过前中，一直到右边侧面。"""
        w, f, b = self._t(np.clip(z, self.hem, 113))
        D, p = b - f, float(step(z, Z1 - self.taper, Z1))
        mix = lambda a, q: tuple(np.array(a) * (1 - p) + np.array(q) * p)
        cb = mix((.89 * w, b - .25 * D), self.hb[0, :2])
        sd = mix((w, f + .47 * D), self.fork[:2] + [.35, 0])
        cf = mix((.88 * w, f + .20 * D), self.hf[0, :2])
        md = (.50 * w, f + .50)
        q = [(-.45 * w, b - .55), (0, b), (.45 * w, b - .55), cb, sd, cf, md, (0, f), (-md[0], md[1]), (-cf[0], cf[1])]
        c = curve(np.array(q, float), 1500)
        c = c[np.argmin(np.abs(c[:300, 0])):]
        c[0] = 0, b
        return self.sink(np.concatenate([c, np.full((len(c), 1), z)], 1))

    def at(self, x, z):
        """衣身前面 (x, z) 处的点。"""
        c = self.ring(z)
        i = np.nonzero((c[:, 1] < 1.5) & (np.arange(len(c)) > 400))[0]
        return c[i[np.argmin(np.abs(c[i, 0] - x))]]

    def line(self, P):
        out = [self.at(p[0], p[2]) if p[1] is None else self.sink(p) for p in P]
        return np.array(out)

    def section(self, z):
        """从后中到领缝。"""
        c = self.ring(z)
        s = np.interp(z, self.S[:5, 2], self.S[:5, 0])
        i = np.nonzero((c[:, 1] < 1.5) & (np.arange(len(c)) > 400))[0]
        return c[:i[np.argmin(np.abs(c[i, 0] - s))] + 1]


def ring(phi, s, r, n):
    return C.ring(phi, s, r, n)


def base(st, side):
    """光顺的底形（没有折痕）。返回 (Grid, 位置)。"""
    f, g = Form(st, side), C.Grid()
    G, R, cut = g.body, g.slv, f.c
    pins, tri, X = [], [], np.zeros((g.n, 3))

    def pin(ids, Q, w):
        for a, q in zip(ids, Q):
            X[a] = q
            pins.append((a, q, w))

    def lay(ids, P, w, tight=1.):
        pin(ids, along(curve(P), 1 - (1 - np.linspace(0, 1, len(ids))) ** tight), w)
    c = f.section(Z1)
    L = arc(c)
    near = lambda q: L[np.argmin(((c[:, :2] - q) ** 2).sum(1))] / L[-1]
    ub, uf = near(f.hb[0, :2]), near(f.hf[0, :2])
    top = np.concatenate([np.linspace(0, ub, JB + 1)[:-1], np.linspace(ub, uf, C.SIDE + 1)[:-1], np.linspace(uf, 1, C.SHO + 1)])
    g.cols = lambda t: np.linspace(0, 1, J + 1) * (1 - t ** 1.5) + top * t ** 1.5
    for i in range(LOW + 1):
        t = i / LOW
        X[G[i]] = along(f.section(f.hem + (Z1 - f.hem) * t), g.cols(t))
        q = g.cols(t)                                                          # 下摆不是一刀平的：两侧低一点，前后各有几处起伏
        fade = (1 - t) ** 2 * (0 if st.cut == "kosode" else 1)
        X[G[i], 2] += fade * (.35 - .9 * np.exp(-((q - .5) / .16) ** 2) + .28 * np.cos(q * 21 + .4) * (q > .02))
        X[G[i], :2] *= 1 + (fade * .022 * np.sin(q * 25 + 1.1) * step(q, 0, .1))[:, None]
        if i < LOW - 1:
            pin(G[i], X[G[i]], .8 if i else 60)
    hard = 200
    S, k = f.S, cut.turn
    up = S[(np.arange(len(S)) <= k) & (S[:, 2] > Z1 + 1)]
    lay(G[LOW:, J], np.concatenate([[c[-1]], up]), hard)
    lay(G[TOP, NECK_N::-1], S[k:], hard)
    lay(G[TOP, NECK_N:JB + 1], f.shoulder, hard, 1.3)
    lay(G[LOW:, JF], f.hf, hard)
    lay(G[LOW:, JB], f.hb, hard)
    lay(G[LOW, JB:JF + 1], [f.hb[0], f.fork, f.hf[0]], hard)
    lay(G[LOW:, 0], np.array([[0, f._t(113)[2], Z1], [0, 11.9, 119], [0, 12.0, 125], [0, 11.8, 130], S[-1]]), 20)

    def patch(A):
        """四边围出来的片，里面先直着拉过去。"""
        a, b = A.shape[:2]
        u, v = np.linspace(0, 1, b)[None, :, None], np.linspace(0, 1, a)[:, None, None]
        P = A[:, :1] * (1 - u) + A[:, -1:] * u + A[:1] * (1 - v) + A[-1:] * v
        return P - (A[0, 0] * (1 - u) * (1 - v) + A[0, -1] * u * (1 - v) + A[-1, 0] * (1 - u) * v + A[-1, -1] * u * v), u[..., 0], v[..., 0]
    P, u, v = patch(X[G[LOW:, :JB + 1]])
    P[..., 1] = C.RectBivariateSpline(C.BLADE[:, 0], C.BLADE_X, C.BLADE[:, 1:], kx=3, ky=3).ev(P[..., 2], P[..., 0])
    for i in range(1, UP):
        pin(G[LOW + i, 1:JB - 2], P[i, 1:JB - 2], 1.5)
    P, u, v = patch(X[G[LOW:, JF:]])                                          # 前胸：两条边之间往前鼓一点，不会塌进胸口
    P[..., 1] -= 5.6 * u * (1 - u) * (1 - v) ** .6 * (.45 if not cut.under else 1)
    for i in range(1, UP):
        pin(G[LOW + i, JF + 2:J], P[i, 2:-1], 1.2)
    # 袖子
    phi = 180 - (np.arange(M) - C.SIDE / 2) * 360 / M
    rel = X[R[0]] - C.ARM0
    s0 = rel[:, 0] * np.cos(C.A0) - rel[:, 2] * np.sin(C.A0)
    q = np.array(cut.end, float)
    s1 = CubicSpline(np.append(q[:, 0], 360), np.append(q[:, 1], q[0, 1]), bc_type="periodic")(phi % 360) if len(q) > 4 else PchipInterpolator(np.append(q[:, 0], 360), np.append(q[:, 1], q[0, 1]))(phi % 360)
    q = np.array(cut.tube, float)
    rad = [PchipInterpolator(q[:, 0], q[:, k]) for k in range(1, 5)]
    g.ring_t = np.tile(s0, (RINGS + 1, 1))
    for k in range(1, RINGS + 1):
        t = k / RINGS
        s = s0 + (s1 - s0) * t
        g.ring_t[k] = s
        w = hard if k == RINGS else 6 if k > RINGS - 3 else min((k - 1) / 6, 1) ** 2 * .8
        P = ring(phi, s, [r(t) for r in rad], cut.square)
        X[R[k]] = P
        if w:
            pin(R[k], P, w)
    g.ring_s, g.phi, g.end = g.ring_t, phi, float(s1.min())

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
    for s in range(C.SHO + 1):
        tri.append((G[TOP - 1, NECK_N + s], G[TOP, NECK_N + s], G[TOP - 1, JF + C.SHO - s], 1.))
    for k in range(1, RINGS + 1):
        line(R[k], True)
    for m in range(M):
        line(R[:, m])
        if m >= C.SIDE:                                                       # 过袖窿：肩头光滑连过去，越往腋下越是一条褶
            h = m - C.SIDE if m <= C.SIDE + UP else M - m
            a = G[min(LOW + h, TOP), JF + 1 if m <= C.SIDE + UP else JB - 1]
            tri.append((a, R[0, m], R[1, m], float(np.clip((X[R[0, m], 2] - 115) / 9, 0, 1))))
    g.form = f
    return g, C.fair(g.n, tri, pins)


# ==== 外壳：下摆、袖口、领子、里子 ============================================================================
class _Plain:
    pocket = ()


def ribbon(P, W, w, h):
    """扁带子：沿 P 走，W 是横过带面的方向，w 每处多宽，h 半厚。返回 (点 (段,4,3), 法线, 长度, 横向)，一圈四个点。"""
    P, W = np.asarray(P, float), np.asarray(W, float)
    T = unit(np.gradient(P, axis=0))
    W = unit(W - T * (W * T).sum(1, keepdims=True))
    N = np.cross(T, W)
    w = np.broadcast_to(w, len(P))[:, None]
    V = np.stack([P - W * w / 2, P + N * h, P + W * w / 2, P - N * h], 1)
    return V, unit(np.stack([-W + N * .3, N, W + N * .3, -N], 1)), arc(P), np.stack([-w[:, 0] / 2, 0 * w[:, 0], w[:, 0] / 2, 0 * w[:, 0]], 1)


def bow(at, t, up, out, loop, w, tail, fall=(.10, -.16), h=.10, droop=.16, open_=.9, thin=1.):
    """蝴蝶结：两个耳朵、一个结、两条垂带。t 朝人物左侧，loop 是耳朵长，tail 是两条带子多长，fall 是带子各往左右偏多少。
    返回 [(点, 法线, 沿长, 横向, 是哪条垂带或 None)]。"""
    out_ = []
    u = np.linspace(0, 1, 11)
    for s in (1, -1):
        go = np.sin(np.pi * u) ** .8 * loop
        P = at + t * (s * (go + .12 * w))[:, None] - up * (droop * go)[:, None] + out * (open_ * np.cos(np.pi * u) * np.sin(np.pi * u) ** .5 + 1.3 * h * np.cos(np.pi * u) + .25)[:, None]
        wide = w * (.38 + .62 * np.sin(np.pi * np.clip(u, .02, .98)) ** .7)
        out_.append((*ribbon(P, np.tile(up + t * s * droop, (11, 1)) * -s, wide, h), None))
    u = np.linspace(0, 1, 7)
    for i, s in enumerate((1, -1)):
        x = s * (.18 * w + .25 * w * u) + fall[i] * tail[i] * u
        P = at + t * x[:, None] - up * (.1 * w + tail[i] * u)[:, None] + out * (.10 + .35 * np.sin(np.pi * u) * (1 - u) - .15 * u + .12 * i)[:, None]
        out_.append((*ribbon(P, np.tile(-t + up * s * .06, (7, 1)), w * (.42 + .20 * step(u, 0, .35)) * thin, h), i))
    a = np.linspace(0, 1, 7) * 2 * np.pi
    k = .30 * w                                                               # 结：一小截带子横着绕一圈
    P = at + out * (np.cos(a) * k * .9 + .32)[:, None] + up * (np.sin(a) * k * 1.25)[:, None]
    V, nn, a_, b_ = ribbon(P, np.tile(t, (7, 1)), .62 * w, h * 1.5)
    V[-1], nn[-1] = V[0], nn[0]
    out_.append((V, nn, a_, b_, None))
    return out_


def shell(st, g, X, N, sink, side):
    G, R, f = g.body, g.slv, g.form
    Nx, cap = C.shading(g, g.X, X, front=1. if f.c.under else .7)
    b = np.unique(G[LOW + 2:][G[LOW + 2:] >= 0])                                # 后肩的明暗交界收到肩线上，不在肩胛上乱爬
    k = step(g.X[b, 1], 3.2, 6.0) * step(g.X[b, 2], 117, 124)
    Nx[b] = unit(Nx[b] * (1 - k[:, None] * [0, 0, .75]) + k[:, None] * [0, .35, 0])
    X = C.apart(g, X, _Plain)
    net = C.Net(X, Nx)
    net.own = {("sleeve", int(i)): n for i, n in zip(R[0], cap)}
    ij = [(i, j) for i in range(TOP) for j in range(J) if i < LOW or j < JB or j >= JF]
    for k, q in enumerate(g.F):
        net.face(q, "sleeve" if k >= g.nb else "back" if ij[k][1] < JB + C.SEW else "front")
    C.patterns(g, net)
    if st.quilt:                                                               # 绗缝：缝线上不动，格子中间鼓起来
        lift = np.zeros(len(X))
        for k in ("back", "front", "sleeve"):
            ids = np.array(list(net.uv[k]))
            lift[ids] = np.maximum(lift[ids], puff(np.array(list(net.uv[k].values())), st)[0])
        lift[G[0]], lift[G[:, J][G[:, J] >= 0]], lift[R[RINGS]] = 0, 0, 0
        X = X + N * lift[:, None] * st.quilt[2]
        net.P[0] = X
    th, down = st.thick, np.array([0, 0, -1.])
    cut = JB + C.SEW
    halves = (("back", np.arange(0, cut + 1)), ("front", np.arange(cut, J + 1)))

    def tub(name, new, old, db=0.):
        """新的一圈点借用底下那圈的纸样坐标。"""
        for i, o in zip(np.ravel(new), np.ravel(old)):
            net.uv.setdefault("in_" + name, {})[int(i)] = np.asarray(net.uv[name][int(o)]) + [0, db]
            if int(o) in net.wrap.get(name, {}):
                net.wrap.setdefault("in_" + name, {})[int(i)] = np.asarray(net.wrap[name][int(o)]) + [0, db]
    # 下摆：翻个圆边，再接里子
    n = N[G[0]] * [1, 1, 0]
    n = unit(n)
    P = X[G[0]]
    e1, e2 = net.add(P + down * .30 - n * th * .4, G[0], unit(n * .4 + down)), net.add(P + down * .02 - n * th, G[0], unit(-n + down * .3))
    rows = [2, 5] if f.c.under else [3, 7, 11, 15, LOW, LOW + 4, LOW + 8, TOP]
    prev = G[0], e1, e2
    I = {0: e2}
    for i in rows:
        q = G[i]
        ids = np.full(J + 1, -1)
        ok = (q >= 0) & ((i <= LOW) | (np.arange(J + 1) <= JB) | (np.arange(J + 1) >= JF))
        near = np.array([max(sink[G[max(i - 2, 0):i + 3, max(j - 1, 0):j + 2].clip(0)].max(), 0) for j in range(J + 1)])
        near = np.array([near[q == a].max() for a in q])                       # 肩线前后共用的点，两边里子要一样厚才合得上
        hide = step(X[q, 0], 9, 13) * step(X[q, 2], 116, 124)
        ids[ok] = net.add((g.X[q] - N[q] * (th * (1 - .7 * hide) + near)[:, None])[ok], q[ok], -N[q][ok])
        I[i] = ids
    for name, js in halves:
        for i, (a, db) in enumerate(((G[0], -1.2), (e1, -.8), (e2, -.4))):
            tub(name, a[js], G[0][js], db)
        for a, b in ((G[0], e1), (e1, e2)):
            net.strip(a[js], b[js], "in_" + name)
        ks = sorted(I)
        for i in ks[1:]:
            ok = I[i][js] >= 0
            tub(name, I[i][js][ok], G[i][js][ok])
        for a, b in zip(ks, ks[1:]):
            for j in js[:-1]:
                q = [I[a][j], I[a][j + 1], I[b][j + 1], I[b][j]]
                if min(q) >= 0 and not (a >= LOW and JB <= j < JF):
                    net.face(q, "in_" + name)
    # 袖口：翻边，里子往上走一截；卷起来的在外面再绕一道
    P, n = X[R[RINGS]], Nx[R[RINGS]]
    go = unit(X[R[RINGS]] - X[R[RINGS - 1]])
    flat = unit(n - go * (n * go).sum(1, keepdims=True))
    e1, e2 = net.add(P + go * .30 - flat * th * .4, R[RINGS], unit(flat * .4 + go)), net.add(P - flat * th, R[RINGS], unit(-flat + go * .3))
    ring_ = [(R[RINGS], -1.2), (e1, -.8), (e2, -.4)]
    deep = RINGS - 2, RINGS - 5, RINGS - 9, RINGS - 11
    for k in deep[:3]:
        ring_.append((net.add(g.X[R[k]] - N[R[k]] * (th + np.maximum(sink[R[k]], 0))[:, None], R[k], -N[R[k]]), 0))
    ring_.append((net.add(ring(g.phi, g.ring_t[deep[3]], [3.4] * 4, 2), R[deep[3]], go), 0))                      # 最里面收到胳膊上，从袖口望进去不会看穿
    for k, (a, db) in enumerate(ring_):
        tub("sleeve", a, R[RINGS] if k < 3 else R[deep[k - 3]], db)
    for (a, _), (b, _) in zip(ring_, ring_[1:]):
        net.strip(a, b, "in_sleeve", True)
    if st.roll:
        w = st.roll
        P = P + flat * .02
        wob = .22 * np.sin(np.radians(g.phi) * 3 + 1) + .14 * np.sin(np.radians(g.phi) * 5)      # 手卷的，边不会一样齐
        cc, b = [], [0, .5, 1.1, w * .5, w - .5, w, w + .5]
        prof = ((.35, .30, go + flat * .3), (.06, .72, flat + go * .5), (-w * .48, 1.0, flat), (-w * .90, .80, flat - go * .35), (-w, .42, -go + flat * .4), (-w * .86, -.10, -go))
        for d, r, nn in prof:
            cc.append(net.add(P + go * (d + wob * (d < -1))[:, None] + flat * (r + .10 * np.sin(np.radians(g.phi) * 4) * (r > 1))[:, None], R[RINGS], unit(nn)))
        order = np.r_[C.SEW:M, 0:C.SEW]
        loop = np.concatenate([P[order], P[order[:1]]])
        ca = arc(loop) * 1.18
        c0 = net.add(P - go * .30 - flat * .18, R[RINGS], flat)                 # 另起一圈藏在袖口里，不和袖口共边
        rr = [np.asarray(q)[order] for q in [c0] + cc]
        for q, y in zip(rr, b):
            net.lay("cuff", q, ca[:-1], y, ca[-1])
        for a, c_ in zip(rr, rr[1:]):
            net.strip(a, c_, "cuff", True)
    # 领子：一整条带子，从下摆绕到后颈
    seam = np.concatenate([G[:, J], G[TOP, NECK_N - 1::-1]])
    S0 = net.P[0][seam] if st.quilt else X[seam]
    Es, Ss = curve(f.E, 1400), curve(f.S, 1400)
    a = arc(Ss)
    u = a[cKDTree(Ss).query(S0)[1]] / a[-1]
    ks = arc(f.S) / arc(f.S)[-1]
    ke = arc(f.E) / arc(f.E)[-1]
    m_ = min(len(ks), len(ke))
    E0 = along(Es, np.interp(u, np.append(ks[:m_ - 1], 1), np.append(ke[:m_ - 1], 1)))
    T, A = np.gradient(S0, axis=0), E0 - S0
    T[-1], A[-1, 0] = (-1, 0, 0), 0
    T = unit(T)
    wide = np.linalg.norm(A, axis=1)
    A = unit(A)
    Nb = unit(np.cross(T, A))
    if (Nb[2:LOW] @ [0, -1, 0]).mean() < 0:
        Nb = -Nb
    at = lambda c, h: S0 + A * np.broadcast_to(c, len(S0))[:, None] + Nb * np.broadcast_to(h, len(S0))[:, None]
    r = .20 + .10 * (st.thick > .6)
    lift = .22 * step(np.arange(len(S0)), LOW - 2, LOW + 4)                    # 胸口往上领子离身，中间拱起来一点
    full = [at(.32, r), at(wide * .5, r + .06 + lift), at(wide - .34, r)], at(wide, -th * .35), [at(wide - .34, -th * .8), at(wide * .5, lift - th * .8), at(-.7, -th * .55)]
    B1 = [net.add(p, seam, unit(Nb + A * k)) for p, k in zip(full[0], (-.15, 0, .25))]
    BE = net.add(full[1], seam, unit(A + Nb * .2))
    BI = [net.add(p, seam, unit(-Nb + A * k)) for p, k in zip(full[2], (.25, 0, 0))]
    sa = arc(S0)
    for q, b in zip((seam, *B1, BE), (0, .32, .5, 1, 1)):
        net.lay("band", q, sa, wide * b if b in (.5, 1) else b)
    net.lay("band", B1[2], sa, wide - .34)
    for a_, b_ in zip((seam, *B1), (*B1, BE)):
        net.strip(a_, b_, "band")
    for q, b in zip((BE, *BI), (wide, wide - .34, wide * .5, -.7)):
        net.lay("band_in", q, sa, b)
    for a_, b_ in zip((BE, *BI), BI):
        net.strip(a_, b_, "band_in")
    foot = [[B1[0][0], B1[1][0], BI[1][0], BI[2][0]], [B1[1][0], B1[2][0], BI[0][0], BI[1][0]], [B1[2][0], BE[0], BI[0][0]]]     # 下端封口
    for i, y in zip((B1[0][0], B1[1][0], B1[2][0], BE[0], BI[0][0], BI[1][0], BI[2][0]), (.3, wide[0] / 2, wide[0] - .3, wide[0], wide[0] - .3, wide[0] / 2, .3)):
        net.lay("foot", [i], y, 0 if i in (B1[0][0], B1[1][0], B1[2][0]) else .3 if i == BE[0] else .6)
    for q in foot:
        net.face(q, "foot")
        net.down = getattr(net, "down", []) + [len(net.F) - 1]
    g.band = dict(seam=seam, E=full[1], S=S0, wide=wide, A=A, N=Nb)
    if st.pocket and (side > 0 or st.pockets > 1):
        patch(st, g, net, Nx)
    net.tails = []
    if st.tie and side > 0:
        z = full[1][:LOW + 4, 2]
        k = int(np.argmin(np.abs(z - st.tie)))
        o = Nb[k]
        t = unit(np.cross([0, 0, 1.], o))
        t = t * np.sign(t[0])
        c = full[1][k] + A[k] * .1 + o * (.30 + th)
        many = []
        for V, nn, a_, b_, tail in bow(c, t, np.array([0, 0, 1.]), o, st.tie_w * 1.9, st.tie_w * 1.45, (st.tie_len, st.tie_len * .86), droop=.30):
            ids = net.add(V, seam[k], nn)
            for x in range(4):
                net.lay("tie", ids[:, x], a_, b_[:, x] + (st.tie_w if x == 3 else 0) * 0)
            for x in range(4):
                net.strip(ids[:, x], ids[:, (x + 1) % 4], "tie")
            if np.abs(V[0] - V[-1]).max() > .01:
                net.face(ids[0], "tie"), net.face(ids[-1][::-1], "tie")
            many.append(ids.ravel())
            if tail is not None:
                net.tails.append((ids, V[:, 1]))
        net.solid.append(np.concatenate(many))
    return net


def patch(st, g, net, Nx):
    """贴袋：在前片的纸样上摆一块，落回曲面，比大身高出两三毫米，袋口微微张着。"""
    x0, y0, w, h, _ = st.pocket
    at = net.uv["front"]
    ids = np.array(list(at))
    uv = np.array([at[i] for i in ids])
    on, near = C.LinearNDInterpolator(uv, np.concatenate([net.P[0][ids], g.N[ids], Nx[ids]], 1)), cKDTree(uv)
    U, V = np.array([0, .3, w * .36, w * .68, w - .3, w]), np.array([0, .3, h * .34, h * .68, h - .5, h])
    U, V = np.meshgrid(U, V)
    e = np.minimum(np.minimum(U, w - U), V)
    d = np.interp(e, [0, .3, 3], [-.05, .26, .32]) + .22 * step(V, h * .4, h) * np.sin(np.pi * U / w) ** 2
    q = on(np.stack([x0 + U, y0 + V], -1))
    src = ids[near.query(np.stack([x0 + U, y0 + V], -1))[1]]
    side = np.stack([0 * U, 0 * U, 0 * U], -1)
    a = net.add(q[..., :3] + q[..., 3:6] * d[..., None], src, unit(q[..., 6:] + side))
    for i in range(len(a) - 1):
        net.strip(a[i], a[i + 1], "pocket")
    net.lay("pocket", a, U, V)
    b = net.add(q[-1, :, :3] + q[-1, :, 3:6] * (d[-1] - .24)[:, None], src[-1], unit(-q[-1, :, 3:6] * .4 + [0, 0, 1.]))        # 袋口翻进去的一条厚边
    c = net.add(q[-2, :, :3] - q[-1, :, 3:6] * .02 + [0, 0, -1.0], src[-1], q[-1, :, 3:6])
    net.strip(a[-1], b, "pocket"), net.strip(b, c, "pocket")
    net.lay("pocket", b, U[-1], h + .3), net.lay("pocket", c, U[-1], h + 1.4)


def puff(uv, st):
    """绗缝：(格子里鼓多少 0–1, 离最近的缝线多远)。横线通长，竖线隔行错开一点。"""
    w, h, _ = st.quilt
    y = uv[..., 1] / h + .12
    x = uv[..., 0] / w + .08 * np.sin(np.floor(y) * 2.4)
    dy, dx = np.abs(y - np.round(y)) * h, np.abs(x - np.round(x)) * w
    return (1 - np.exp(-(dy / 1.5) ** 2)) * (1 - .55 * np.exp(-(dx / 1.4) ** 2)), dy, dx


# ==== 折痕、权重、展开 ========================================================================================
def _scaled(f, k):
    if f.chart == "s" or k == 1:
        return f
    return replace(f, nodes=tuple((float(np.sign(n[0]) * _x(abs(n[0]), k)), *n[1:]) for n in f.nodes))


@lru_cache(8)
def design(st, side=1):
    """半件上衣，都按左半边的坐标来。返回 (g, net, 站姿位置, T 姿位置, 权重)。"""
    g, X = base(st, side)
    mid = g.body[:, 0]
    X[mid, 0] = 0
    N = C.vnormals(X, g.F)
    N[mid, 0] = 0
    N = unit(N)
    cloth = C.Cloth(g, X, N)
    folds = tuple(_scaled(f, g.form.c.broad) for f in FOLDS[st.cut])
    turn = lambda f: replace(f, nodes=tuple((-n[0], *n[1:]) for n in f.nodes), hard=-f.hard) if f.chart == "k" else f
    both = [folds, tuple(turn(f) for f in folds)][::side]
    lines = [[cloth.lift(f) for f in q] for q in both]
    tone, deep = {"kosode": (1.55, 1.3), "rolled": (1.9, 1.6)}.get(st.cut, (1.6, 1.4))     # 这几种布比针织硬，折痕更深更清楚
    for q in lines:
        for l in q:
            l[4][:, 2] *= deep
            l[4][:, 3] = np.minimum(l[4][:, 3] * tone, .95)
    h, h2 = [C.press(g, X, N, a, b) for a, b in zip(lines, both)]
    h[mid] = (h[mid] + h2[mid]) / 2
    sink = h.copy()
    near = g.body[:, :3]
    sink[near] = np.maximum(h, h2)[near]
    g.lines, g.folds, g.X, g.N = lines[0], both[0], X, N
    net = shell(st, g, X - N * h[:, None], N, np.maximum(sink, 0), side)
    P, src, _ = net.done()
    W = weights(st, g, P, src)
    for q in net.solid:
        W[q] = W[q].mean(0)
    net.F = oriented(net.F, P, net.done()[2], set(getattr(net, "down", ())))
    return g, net, P, C.unpose(P, W), W


def oriented(F, P, N, down=()):
    """连在一起的面统一朝向，再按点上定好的法线投票，决定整片往哪边翻。"""
    near, new = {}, np.unique(np.round(P / 2e-3).astype(np.int64), axis=0, return_inverse=True)[1].ravel()
    for i, q in enumerate(F):
        for a, b in zip(q, [*q[1:], q[0]]):
            a, b = int(new[a]), int(new[b])
            if a != b:
                near.setdefault((min(a, b), max(a, b)), []).append((i, a < b))
    link = [[] for _ in F]
    for e in near.values():
        if len(e) == 2:
            (i, s), (j, t) = e
            link[i].append((j, s == t)), link[j].append((i, s == t))
    turn, out = [None] * len(F), list(F)
    for k in range(len(F)):
        if turn[k] is not None:
            continue
        turn[k], todo, group = False, [k], []
        while todo:
            i = todo.pop()
            group.append(i)
            for j, flip in link[i]:
                if turn[j] is None:
                    turn[j] = turn[i] ^ flip
                    todo.append(j)
        vote = 0.
        for i in group:
            q = F[i]
            a = P[q]
            n = sum(np.cross(a[m] - a[0], a[m + 1] - a[0]) for m in range(1, len(q) - 1))
            vote += (n @ N[q].mean(0) if i not in down else 0) * (-1 if turn[i] else 1)
        for i in group:
            if turn[i] ^ (vote < 0):
                out[i] = list(F[i])[::-1]
    return out


def weights(st, g, P, src):
    W = C.weights(g, P, src)
    W[:, 6] += W[:, 7]                                                        # 宽袖子不跟手腕弯
    W[:, 7] = 0
    x = P[:, 0]
    k = step(x, 11, 7.5) * step(P[:, 1], 3, -1)                               # 领口露着皮肤：领子和胸口的皮肤一样只跟胸椎，肩膀一动才不会缩到皮肤里去
    W[:, 3] += W[:, 4] * k
    W[:, 4] *= 1 - k
    k = step(x, -1, -7)                                                       # 斜襟搭过中线的部分归右腿
    W[:, 9] += .45 * step(P[:, 2], 92, 76) * k * W[:, 0]
    W[:, 0] *= 1 - .45 * step(P[:, 2], 92, 76) * k
    return W / W.sum(1, keepdims=True)


def pieces(st, side):
    """拆好的片。斜襟右片没有口袋和系带，贴图另画一份。"""
    src, isl, uv, f = C.split(design(st, side)[1])
    if side < 0 and CUTS[st.cut].under:
        isl = np.where(isl == "front", "front2", isl)
    return src, isl, uv, f


@lru_cache(8)
def cells_of(st):
    q = [pieces(st, s)[1:3] for s in (1, -1)]
    return C.pack(np.concatenate([a for a, _ in q]), np.concatenate([b for _, b in q]))


def coat(st):
    """上衣。右半边镜像回去。"""
    V, N, U, F, K, W, links, cells = [], [], [], [], [], {}, [], cells_of(st)
    for side in (1, -1):
        g, net, P, T, w = design(st, side)
        if side < 0:                                                           # 后中缝两边的点取成一模一样
            n = min(len(P), len(first))
            on = np.nonzero((np.abs(P[:n, 0]) < 2e-3) & (np.abs(first[:n, 0]) < 2e-3))[0]
            T = T.copy()
            T[on] = first[on]
        else:
            first = T.copy()
            T = first
        T[np.abs(P[:, 0]) < 2e-3, 0] = 0
        src, isl, uv, f = pieces(st, side)
        q = np.empty((len(src), 2))
        for k in dict.fromkeys(isl):
            i = isl == k
            q[i] = cells[k, 1 if k == "band" and side < 0 else 0].px(uv[i] * ([-1, 1] if k == "back" and side < 0 else [1, 1]))
        n = net.done()[2][src]
        for i, (k, a) in enumerate(zip(isl, src)):
            n[i] = net.own.get((k, int(a)), n[i])
        o, mir = sum(len(x) for x in V), np.array([side, 1, 1.])
        V.append(T[src] * mir), N.append(C.rest_normals(n, w[src]) * mir), U.append(q)
        K.append(np.array([0. if k.startswith("in_") or k.endswith("_in") else .8 if k == "tie" else 1. for k in isl]))
        F += [[int(i) + o for i in (c if side > 0 else c[::-1])] for c in f]
        for i, bone in enumerate(C.BONES):
            W.setdefault(bone if side > 0 else C.other(bone), []).append((o, w[src, i]))
        if st.sway:
            links.append(_sway(g, net, P, T, src, side, o))
        for i, (ids, line) in enumerate(net.tails):                          # 系带：两节，跟着结走
            w0 = w[ids[0, 0]]
            z = P[src][:, 2]
            on = np.isin(src, ids)
            a, b = line[0, 2], line[-1, 2]
            pts = C.unpose(np.array([line[0], line[3], line[-1]]), np.tile(w0, (3, 1)))
            t = step(z, a, a - 2.5)
            t2 = step(z, a + (b - a) * .4, a + (b - a) * .66)
            links.append((f"bow_wafuku{i}", "Spine", pts, {0: on * t * (1 - t2), 1: on * t * t2}, o, None))
    n_ = sum(len(x) for x in V)
    V, N, U, K = [np.concatenate(v) for v in (V, N, U, K)]
    U = np.stack([U[:, 0] / C.TEX, 1 - U[:, 1] / C.TEX], -1)
    bones = {}
    for bone, q in W.items():
        w = np.zeros(n_)
        for o, x in q:
            w[o:o + len(x)] += x
        if w.max() > 0:
            bones[bone] = w
    springs = []
    for name, parent, pts, w, o, feel in links:
        full = {}
        for k, x in w.items():
            full[k] = np.zeros(n_)
            full[k][o:o + len(x)] = x
        springs.append({"name": name, "parent": parent, "points": [tuple(map(float, p * .01)) for p in pts], "w": full, **({"feel": feel} if feel else {})})
    return Part("wafuku", V * .01, F, "wafuku", U, .0011, st.ink, bones=bones, normals=C.even_armhole(V, N, bones), thin=K, springs=springs)


def _sway(g, net, P, T, src, side, o):
    """大袖子兜下来的那一角：两节链子，跟小臂。手一抬它自己往下坠。"""
    R = g.slv
    m = int(np.argmax(g.ring_s[RINGS]))
    c0 = P[R[int(RINGS * .55)]].mean(0)
    Q = np.stack([c0, P[R[int(RINGS * .8), m]] * .6 + c0 * .4, P[R[RINGS, m]]])
    W = np.zeros((3, len(C.BONES)))
    W[:, C.BONES.index("LeftForeArm")] = 1
    pts = C.unpose(Q, W) * [side, 1, 1]
    ax = Q[-1] - Q[0]
    L = np.linalg.norm(ax)
    s = ((P[src] - Q[0]) @ (ax / L)) / L
    on = src >= 0
    on &= np.isin(src, np.unique(np.concatenate([R[int(RINGS * .45):].ravel(), np.nonzero(net.done()[1] >= 0)[0]])))
    arm = np.isin(net.done()[1][src], R[int(RINGS * .4):])
    k = step(s, .15, .75) * arm * .85
    t = step(s, .45, .8)
    return ("sode_l" if side > 0 else "sode_r", "LeftForeArm" if side > 0 else "RightForeArm", pts, {0: k * (1 - t), 1: k * t}, o,
            dict(kind="coat", stiff=.38, drag=.55, gravity=.60, radius=.020, limit=55))


# ==== 上衣的贴图 =============================================================================================
def rgb(h):
    return C.rgb(h)


def slub(a, b, seed=3):
    """竹节布：断断续续的横纹，明暗差很小，只在近处看得出布。"""
    g = np.random.default_rng(seed)
    r = g.normal(size=(64, 512)).astype(np.float32)
    y, x = np.floor(b / .16).astype(int) % 512, (a / 3.1) % 64
    i = np.floor(x).astype(int)
    return r[i, y] * (1 - (x - i)) + r[(i + 1) % 64, y] * (x - i)


def dashes(I, s, d, w=.055, pitch=.95, on=.60):
    """一排明线，返回遮罩。"""
    u = np.abs((s / pitch) % 1 - .5) * pitch
    return step(u, on * pitch / 2 + .05, on * pitch / 2 - .05) * C.bump(d, w, I.aa)


def paint(st, path):
    c = {k: rgb(getattr(st, k)) for k in ("main", "light", "deep", "line", "inside")}
    if st.band:
        k = rgb(st.band) - c["main"]
        cb = {**c, "main": rgb(st.band), "light": np.clip(c["light"] + k, 0, 1), "deep": np.clip(c["deep"] + k * .7, 0, 1)}
    else:
        cb = c
    cells = cells_of(st)
    T2 = C.TEX
    atlas = np.empty((T2, T2, 3), np.float32)
    atlas[:] = c["main"]
    thread = rgb(st.thread) if st.thread else None
    last = 0
    for (k, twin), cell in sorted(cells.items(), key=lambda q: q[0][0] == "front2"):
        side = -1 if k == "front2" else 1
        if side != last:
            last = side
            g, net = design(st, side)[:2]
            src, isl, uv, F = pieces(st, side)
            G, R, X = g.body, g.slv, g.X
            base_, norm = net.done()[0].copy(), net.done()[2].copy()
            base_[:len(X)], norm[:len(X)] = X, g.N
            rim, nook = C.rim(g, X)
            loop = lambda q: np.concatenate([q, q[:1]])
            dense = lambda q: cKDTree(along(q, np.linspace(0, 1, 1500)))
            lines = {"shoulder": X[G[TOP, NECK_N:JB + 1]], "edge": np.concatenate([X[G[:, J]], X[G[TOP, NECK_N::-1]]]), "hem": X[G[0]], "end": loop(X[R[RINGS]]), "side": X[G[:LOW + 1, JB + C.SEW]]}
            lines = {n: dense(v) for n, v in lines.items()}
        w, h = cell.size
        x, y = np.meshgrid(np.arange(w) + .5, np.arange(h) + .5)
        a, b = cell.lo[0] + (x - 4) / cell.k, cell.lo[1] + (h - y - 4) / cell.k
        I = C.Ink(a, b, cell.k)
        main, use, sew = "main", c, np.zeros(a.shape, np.float32)
        hit = None
        if k in ("back", "front", "front2", "sleeve", "in_back", "in_front", "in_sleeve"):
            ids = np.nonzero(isl == k)[0]
            at = -np.ones(len(src), int)
            at[ids] = np.arange(len(ids))
            tri = [t for f in F if isl[f[0]] == k for t in [[at[f[0]], at[f[i]], at[f[i + 1]]] for i in range(1, len(f) - 1)]]
            A = np.concatenate([base_[src[ids]], norm[src[ids]]], 1)
            q = np.stack([(uv[ids, 0] - cell.lo[0]) * cell.k + 4, h - (uv[ids, 1] - cell.lo[1]) * cell.k - 4], -1)
            if k == "back":
                m = np.stack([(-uv[ids, 0] - cell.lo[0]) * cell.k + 4, q[:, 1]], -1)
                tri = tri + [[i + len(ids) for i in t] for t in tri]
                q, A = np.concatenate([q, m]), np.concatenate([A, A * [-1, 1, 1, -1, 1, 1]])
            A, hit = C.raster(q, np.array(tri), A, w, h)
            Q, Nn = A[..., :3].astype(float), A[..., 3:].astype(float)
            Ql = np.where(hit[..., None], np.abs(Q[..., :1]) * [1, 0, 0] + Q * [0, 1, 1], 0) if k == "back" else np.where(hit[..., None], Q, 0)
            Ql = Ql.reshape(-1, 3)
            far = lambda n, r=6: np.minimum(lines[n].query(Ql, distance_upper_bound=r)[0], 9).reshape(hit.shape)
        if k in ("back", "front", "front2", "sleeve"):
            I.add(.05 if st.cut != "kosode" else .03, slub(a, b))
            I.add(.12, step(Q[..., 2], 84, 128) * 2 - 1)
            C.crease(I, k == "sleeve", Q, Nn, hit, g)
            hole, i = cKDTree(rim).query(Ql, distance_upper_bound=9)
            hole, tuck = np.minimum(hole, 9).reshape(hit.shape), np.append(nook, 0)[i].reshape(hit.shape)
            I.sew(hole, .8)
            I.cover((.60 if k == "sleeve" else .48) * tuck * (1 - step(hole, .2, 4.0)) ** 1.6)
            if thread is not None:
                sew = np.maximum(sew, dashes(I, np.where(k == "sleeve", b * .3 + a, Q[..., 2] + Q[..., 1]), hole - .55) * .8)
            if st.quilt:
                pf, dy, dx = puff(np.stack([a, b], -1), st)
                w0, h0 = st.quilt[:2]
                yy = (b / h0 + .12) % 1
                I.cover(.42 * step(dy, 1.0, .0) * (yy > .5)), I.cover(.30 * step(dx, .8, 0) * (1 - step(np.abs(yy - .5), .32, .47)))
                I.add(.42, step(pf, .55, .95) * step(yy, .5, .78)), I.draw(dy, .045, .8), I.draw(np.where(np.abs(yy - .5) < .43, dx, 9), .04, .7)
                for r_ in (.0, .5):                                            # 缝线两头揪出来的小褶
                    t = np.abs(((a / w0 + r_) % 1) - .5) * w0
                    I.cover(.34 * step(t, .34 * np.clip(1 - dy / 1.7, 0, 1), 0) * (dy < 1.7))
            if k == "sleeve":
                d = far("end")
                if not st.roll:
                    n = 1.2 if st.cut == "kosode" else 2.6
                    I.draw(np.where(d < 5, d - n, 9), .032, .28 if st.cut == "kosode" else .55), I.cover(.20 * step(d, .5, .05))
                    if thread is not None:
                        sew = np.maximum(sew, dashes(I, a, d - n - .16))
                else:
                    I.cover(.72 * step(d, st.roll + 1.6, st.roll + .1))        # 卷边底下的影子
            else:
                I.sew(far("shoulder"), .5) if st.cut == "hanten" else None
                d = far("side")
                I.draw(np.where(Q[..., 2] < 110, d, 9), .035, .55)
                d = far("edge", 8)
                I.draw(d, .05, .9), I.cover(.50 * step(d, .85, .04))
                d = far("hem")
                if st.cut != "kosode":
                    I.draw(np.where(d < 5, d - 2.4, 9), .032, .5), I.cover(.22 * step(d, .5, .05)), I.add(.25, C.bump(d - .35, .10, .08))
                    if thread is not None:
                        sew = np.maximum(sew, dashes(I, a, d - 2.55))
                if k == "back" and st.cut != "hanten":
                    I.sew(np.where(hit, a + .02, 9), .55)                      # 背缝
                if k == "front" and st.pocket:
                    x0, y0, w_, h_, _ = st.pocket
                    d = np.maximum(np.maximum(x0 - a, a - x0 - w_), np.maximum(y0 - b, b - y0 - h_))
                    I.cover(np.where(d < 0, .6, .40 * step(d, .6, 0) * (b < y0 + h_ - .3)))
                if st.cut == "kosode":                                         # 袴腰压着的一圈
                    I.cover(.30 * step(Q[..., 2], 112.4, 111.4))
        elif k in ("in_back", "in_front", "in_sleeve"):
            main = "inside"
            I.add(.06, slub(a, b))
            deepz = step(Q[..., 2], 78, 96) if k != "in_sleeve" else step(far("end", 30), 2.0, 13.0)
            I.cover(.55 * deepz)
        elif k in ("band", "band_in"):
            use = cb
            hw = uv[isl == "band", 1].max()
            I.add(.045 if st.cut != "kosode" else .02, slub(b, a, 5))
            if k == "band":
                ids = np.nonzero(isl == "band")[0]
                o = np.argsort(uv[ids, 0])
                am, bm = uv[ids[o], 0], uv[ids[o], 1]
                bins = np.linspace(am.min(), am.max(), 40)
                top = PchipInterpolator(bins, [bm[np.abs(am - q) < 6].max() for q in bins])(np.clip(a, am.min(), am.max()))
                I.draw(b, .05, .7), I.cover(.30 * step(b, .5, .05)), I.add(.30, C.bump(top - b - .22, .10, .08)), I.draw(top - b, .05, .5)
                if st.cut in ("samue", "rolled"):
                    I.draw(top - b - .75, .03, .5)
                    for q in ((.33, .62) if st.cut == "rolled" else ()):
                        I.draw(b - top * q, .028, .42)
                    I.draw(b - .55, .03, .45)
                    if thread is not None:
                        sew = np.maximum(sew, dashes(I, a, b - .72))
                for q, r_ in ((.60, .8), (.665, .6), (.74, .7)):               # 领子转过肩的地方有几道挤出来的斜褶
                    d = a - (am.max() * q) + (b - hw / 2) * .8
                    I.cover(.22 * r_ * step(np.abs(d), .7, .05) * step(b, .2, 1.4) * step(top - b, .1, 1.4))
            else:
                I.cover(.35)
        elif k == "cuff":
            I.add(.05, slub(a, b, 8))
            wr = np.sin(a * .9 + 1.7) + .6 * np.sin(a * 2.13)
            e = b / st.roll
            I.cover(.55 * step(e, .16, .02)), I.cover(.45 * step(e, .92, 1.02)), I.add(.32, step(e, .45, .8) * step(e, .97, .85))
            for q, s_ in ((.0, 1), (.27, -1), (.51, 1), (.74, -1)):
                L0 = uv[isl == "cuff", 0].max() + .8
                d = ((a / L0 - q + .5) % 1 - .5) * L0 - s_ * (e - .5) * 3.4 + .3 * wr
                I.cover(.42 * step(np.abs(d), .75 * np.clip(1 - np.abs(e - .5) * 1.7, 0, 1) + 1e-3, 0))
            I.draw(e * st.roll - .62, .03, .5)
        elif k == "pocket":
            _, _, w_, h_, _ = st.pocket
            I.add(.05, slub(a + st.pocket[0], b + st.pocket[1]))
            d = np.minimum(np.minimum(a, w_ - a), b)
            I.add(.28, C.bump(h_ - b - .15, .10, .07)), I.draw(np.where(b < h_ - 1.0, d - .42, 9), .03, .5), I.draw(h_ - b - 1.3, .032, .6), I.cover(.40 * step(d, .02, -.12))
            I.cover(.22 * step(b, h_ - 1.4, h_ - 2.2) * step(b, h_ - 4.2, h_ - 1.6))
            if thread is not None:
                sew = np.maximum(sew, np.maximum(dashes(I, np.where(d == b, a, b), np.where(b < h_ - 1.0, d - .55, 9)), dashes(I, a, h_ - b - 1.45)))
        elif k == "tie":
            I.draw(np.abs(b) - st.tie_w * .34, .035, .5), I.cover(.30 * step(np.abs(a % 7 - 3.5), .9, .1) * step(np.abs(b), .0, .5))
        else:
            I.cover(.35)
            main = "inside" if k == "pocket_in" else "main"
        col = I.color(use, main)
        if k in ("in_back", "in_front", "in_sleeve"):                          # 翻边的一圈还是面料
            d = far("end" if k == "in_sleeve" else "hem")
            e = (step(b, *((.0, -.1) if k == "in_sleeve" else (.2, .0))) if k != "in_sleeve" else step(d, .52, .36)) * (.0 if st.cut == "kosode" else 1.)
            e = np.where(k == "in_sleeve", e, step(d, .6, .4))
            col = col + (c["main"] * .82 - col) * (e * (st.cut != "kosode"))[..., None]
        if thread is not None:
            col = col + (thread * (1 - .30 * I.dark[..., None]) - col) * np.clip(sew * .85, 0, 1)[..., None]
        if hit is not None:
            i = distance_transform_edt(~hit, return_distances=False, return_indices=True)
            col = col[i[0], i[1]]
        if cell.turn:
            col = np.rot90(col, -1)
        atlas[cell.y:cell.y + col.shape[0], cell.x:cell.x + col.shape[1]] = col
    Image.fromarray((np.clip(atlas, 0, 1) * 255 + .5).astype("uint8"), "RGB").resize((1024, 1024), Image.LANCZOS).save(path)
    return path


# ==== 内襟 ================================================================================================
def collar(st):
    """小袖、作务衣领口里露出来的一圈内襟，跟着外面那件的领子走，两件一起动。"""
    V, F, N, U, bones = [], [], [], [], {}
    show = 1.5 if st.cut == "samue" else 1.0
    for side in (1, -1):
        g, net, P, T, W = design(st, side)
        q = g.band
        i0 = int(np.argmin(np.abs(q["E"][:, 2] - 126.8)))
        E, A, Nb, wide, src = (q[k][i0:] for k in ("E", "A", "N", "wide", "seam"))
        out = show * step(np.arange(len(E)), 0, 3.2) - .5 * (1 - step(np.arange(len(E)), 0, 3.2))
        back = step(E[:, 1], 0, 6)
        out = out * (1 - .45 * back)
        o = -st.thick * .8 - .32
        lay = lambda c, h: E + A * np.broadcast_to(c, len(E))[:, None] + Nb * np.broadcast_to(h, len(E))[:, None]
        rows = [(lay(-2.6, o - .1), Nb), (lay(out - .25, o + .06), Nb), (lay(out, o - .08), A + Nb * .2), (lay(out - .25, o - .24), -Nb), (lay(-2.0, o - .32), -Nb)]
        w = W[src]
        m, n = len(rows), len(E)
        p = np.array([C.unpose(a, w) for a, _ in rows]) * [side, 1, 1]
        nn = np.array([C.rest_normals(unit(b), w) for _, b in rows]) * [side, 1, 1]
        k = sum(len(x) for x in V)
        f = [[k + a * n + b, k + a * n + b + 1, k + (a + 1) * n + b + 1, k + (a + 1) * n + b] for a in range(m - 1) for b in range(n - 1)]
        V.append(p.reshape(-1, 3)), N.append(nn.reshape(-1, 3)), F.extend(f)
        U.append(np.stack(np.broadcast_arrays(np.linspace(.02, .98, n)[None], np.array([.06, .40, .5, .6, .94])[:, None]), -1).reshape(-1, 2))
        for i, b in enumerate(C.BONES):
            x = np.tile(w[:, i], m)
            if x.max() > 0:
                b = b if side > 0 else C.other(b)
                bones.setdefault(b, []).append((k, x))
    V, N, U = np.concatenate(V), np.concatenate(N), np.concatenate(U)
    full = {}
    for b, q in bones.items():
        full[b] = np.zeros(len(V))
        for k, x in q:
            full[b][k:k + len(x)] += x
    F = _face_out(V, F, N)
    return Part("wafuku_collar", V * .01, F, "wafuku_in", U * [.98, .24], .0008, st.ink, bones=full, normals=N)


def _face_out(V, F, N):
    out = []
    for q in F:
        a = V[q]
        n = sum(np.cross(a[k] - a[0], a[k + 1] - a[0]) for k in range(1, len(q) - 1))
        out.append(q[::-1] if n @ N[q].sum(0) < 0 else list(q))
    return out


# ==== 汗衫 ================================================================================================
_NECKLINE = ((0, 1.224), (18, 1.232), (32, 1.262), (44, 1.305), (56, 1.330), (75, 1.326), (90, 1.318), (112, 1.326), (140, 1.330), (160, 1.316), (180, 1.306))
_VEST_FOLDS = (([(-.50, 119), (-.20, 116.4), (.15, 115.0)], .9), ([(.62, 113), (.30, 110), (-.05, 108.4)], 1.0), ([(-.70, 109.5), (-.35, 106.4), (.05, 105.2)], 1.0), ([(.10, 104.8), (.45, 106.4), (.70, 109.0)], .8), ([(-.12, 121), (.10, 118.8), (.42, 118.0)], .7))


def vest(b, st, cols=36):
    """圆领白汗衫，下摆塞在裤腰里。外面一直有衣服，肩膀那段只做到遮住就行。"""
    th = np.linspace(-np.pi, np.pi, cols + 1)
    top = PchipInterpolator(np.radians([q[0] for q in _NECKLINE]), [q[1] for q in _NECKLINE])(np.abs(th))
    t = np.array([0, .07, .16, .27, .39, .51, .63, .75, .86, .95, 1.0])
    P, U = [], []
    for q in t:
        z = .985 + (top - .985) * q
        zc = z * 100
        dent = sum(legs.stroke(th, zc, p, w) for p, w in _VEST_FOLDS)
        off = .0035 + .0075 * step(z, 1.052, 1.085) - .0045 * step(z, 1.24, 1.31) - .0035 * dent * step(z, 1.05, 1.08)
        P.append(b.torso_at(th, z, off)), U.append(np.stack([(th + np.pi) / (2 * np.pi), (z - .985) / .36], -1))
    a, n = P[-1], b.torso_at(th, top, .02) - b.torso_at(th, top, .01)
    n = unit(n)
    P += [a + n * -.0012 + [0, 0, .0016], a - n * .004]
    U += [U[-1] + [0, .008], U[-1] + [0, .016]]
    v, f = mesh.loft(P, closed=False)
    f = B.outward(v, f)
    uv = np.concatenate(U) * [.96, .66] + [.02, .30]
    return Part("wafuku_vest", v, f, "wafuku_in", uv, .0008, "#6A6478", only=("Hips", "Spine", "Spine1", "Spine2"), normals=PT.normals(v, f) * 1.)


def paint_in(st, path, n=512):
    """内襟和汗衫共用一张：下面四分之一是内襟，上面是汗衫。"""
    W = H = n * 2
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    u, v = (x + .5) / W, 1 - (y + .5) / H
    img = np.ones((H, W, 3), np.float32) * rgb(st.vest or st.collar)
    if st.collar:
        c = rgb(st.collar)
        k = v < .27
        e = v / .24
        col = c * (1 - .16 * step(np.abs(e - .5), .13, .02) * 0 - .20 * step(e, .34, .10) - .25 * step(e, .60, .80))[..., None]
        col = legs.lay(col, c * .72, C.bump(e - .30, .012, .008) * .7)
        img = np.where(k[..., None], col, img)
    if st.vest:
        c, deep = rgb(st.vest), rgb("#BDB6D0")
        th, z = ((u - .02) / .96 * 2 - 1) * np.pi, ((v - .30) / .66 * .36 + .985) * 100
        k = v > .28
        top = PchipInterpolator(np.radians([q[0] for q in _NECKLINE]), [q[1] * 100 for q in _NECKLINE])(np.clip(np.abs(th), 0, np.pi))
        d = top - z
        col = np.broadcast_to(c, img.shape).copy()
        for p, w in _VEST_FOLDS:
            col = legs.lay(col, deep, legs.stroke(th, z, p, w * 1.0, .25) * .85)
        col = legs.lay(col, deep, .55 * step(d, 2.2, 1.0) * step(d, .9, 1.02) + .8 * C.bump(d - 1.0, .05, .04))
        col = legs.lay(col, deep, .5 * step(z, 106.5, 105.0))
        img = np.where(k[..., None], col, img)
    Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype("uint8")).resize((n, n), Image.LANCZOS).save(path)
    return path


# ==== 胳膊 ================================================================================================
def arms(b, st, cols=14):
    """从袖子里到手腕的胳膊，末圈塞进手的腕口里一点。T 姿做，权重跟素体走。"""
    x = np.array([st.arms] + [q for q in (.215, .235, .255, .275, .292, .305, .318, .331, .345, .365, .395, .430, .465, .495, .512, .5215) if q > st.arms + .006])
    th = np.linspace(0, 2 * np.pi, cols + 1) - np.pi * .75
    P = []
    for q in x:
        lump = .0012 * np.exp(-((q - .37) / .035) ** 2) * (1 + np.cos(th - .4)) + .0022 * np.exp(-((q - .322) / .012) ** 2) * np.exp(-((np.cos(th) + 1) / .5) ** 2)     # 小臂的肚子、胳膊肘
        P.append(b.arm_at(th, np.full(len(th), q), lump - (.0010 if q > .52 else .0002) - .004 * (q == x[0])))
    v, f = mesh.loft(P, closed=False)
    f = B.outward(v, f)
    u = np.stack([np.tile(np.linspace(0, 1, cols + 1), len(x)), np.repeat((x - .2) / .33, cols + 1)], -1) * [.98, .96] + .01
    out = []
    n = len(v)
    q, g = mesh.mirror_x(v, f)
    V, F = mesh.join([(v, f), (q, g)])
    return Part("wafuku_arms", V, F, "wafuku_skin", np.concatenate([u, u]), .0007, "#8A5A56", only=("Arm", "ForeArm", "Hand"), rounds=2)


def paint_skin(st, skin, shade, path, n=256):
    W = n * 2
    y, x = np.mgrid[0:W, 0:W].astype(np.float32)
    th, s = (((x + .5) / W - .01) / .98 * 2 - .75) * np.pi, ((1 - (y + .5) / W) - .01) / .96 * 33 + 20
    warm = np.clip(rgb(shade) / rgb(skin), 0, 1)
    a = (th + np.pi) % (2 * np.pi) - np.pi
    col = np.ones((W, W, 3), np.float32)
    for c, t, w in ((31.0, .0, .16), (32.2, .1, .12)):                          # 肘窝两道
        col = legs.lay(col, warm, .55 * np.exp(-((s - c - .5 * a ** 2) / w) ** 2) * step(np.abs(a - t), .95, .3))
    col = legs.lay(col, warm, .40 * np.exp(-((s - 32.0) / 1.0) ** 2) * np.exp(-((np.abs(a) - np.pi) / .55) ** 2))
    Image.fromarray((np.clip(col, 0, 1) * 255 + .5).astype("uint8")).resize((n, n), Image.LANCZOS).save(path)
    return path


# ==== 束脚裤 ===============================================================================================
_EASE = PchipInterpolator([.118, .134, .146, .158, .172, .195, .24, .30, .38, .47, .53, .62, .70, .80, .88],
                          [.0095, .0098, .0150, .0290, .0375, .0410, .0385, .0365, .0355, .0370, .0365, .0310, .0250, .0210, .0190])
_LEG_FOLDS = (([(.2, 76), (.9, 72.4), (1.7, 70.6)], 1.3), ([(-.3, 73), (.1, 69), (.7, 66.4)], 1.0), ([(2.2, 75), (2.9, 71.6), (3.7, 70.4)], 1.4), ([(3.9, 67), (3.3, 63.4), (2.6, 61.5)], 1.1),
              ([(-.55, 55), (.05, 51.6), (.75, 50.4)], 1.0), ([(.9, 49), (.3, 46.8), (-.4, 46.2)], .9), ([(2.1, 53), (2.8, 50.4), (3.6, 50.9)], 1.2), ([(3.8, 47.6), (3.1, 46.0), (2.3, 47.0)], 1.0),
              ([(-.5, 34), (-.1, 28), (.5, 23.6)], 1.2), ([(1.5, 38), (1.8, 30), (1.6, 23.5)], 1.3), ([(3.7, 36), (3.2, 29), (2.7, 24.2)], 1.3), ([(.5, 30), (.8, 25), (1.2, 21.6)], .9),
              ([(-.25, 16.2), (-.2, 19), (-.05, 22)], .7), ([(.55, 16.2), (.6, 18.6), (.75, 21)], .7), ([(1.35, 16.2), (1.35, 19), (1.25, 21.6)], .7), ([(2.2, 16.2), (2.15, 18.6), (2.3, 21)], .7), ([(3.0, 16.2), (3.05, 19), (2.95, 22)], .7), ([(3.9, 16.2), (3.8, 18.4), (3.9, 20.6)], .7), ([(4.8, 16.2), (4.75, 18.8), (4.65, 21)], .7))


def _pant_dent(th, z):
    return sum(legs.stroke(th, z, p, w, .75) for p, w in _LEG_FOLDS)


def pants(b, st, n=14, m=5):
    """作务衣的裤子：腰臀宽松，脚踝收一条带子，外侧打个小结。返回 [裤子]。"""
    L = legs.Leg(b, legs.Style())
    th = np.linspace(0, np.pi, n + 1)
    rows = [b.torso_at(th, np.full(n + 1, z), o) for z, o in ((1.030, .003), (1.028, .0055), (1.000, .0060), (.965, .0070), (.930, .0085), (.895, .0075), (.862, .0110))]
    f, k = rows[-1][0], rows[-1][-1]
    seam = np.array([[k[1], .862], [.108, .836], [.080, .806], [.040, .790], [-.004, .788], [-.050, .796], [-.082, .822], [f[1], .862]])
    c = mesh.catmull(seam, m + 2)[1:-1]
    top = np.concatenate([rows[-1], np.column_stack([np.zeros(m), c])])
    w = np.radians(38)
    a = np.concatenate([np.linspace(-w, np.pi + w, n + 1), np.linspace(np.pi + w, 2 * np.pi - w, m + 2)[1:-1]])
    N = len(a)
    zs = np.array([.700, .655, .610, .570, .535, .505, .475, .445, .405, .360, .315, .275, .240, .210, .190, .175, .162, .150])

    def leg(z):
        o = _EASE(z) - .0052 * _pant_dent(a, np.full(N, z * 100)) + .0022 * np.sin(a * 7 + 1) * np.exp(-((z - .172) / .03) ** 2)
        p = L.at(a, np.full(N, z), o)
        p[:, 0] = np.maximum(p[:, 0], .0035 + .012 * np.clip((.80 - z) / .3, 0, 1))      # 两条裤腿中间留条缝
        return p
    ring = [top] + [legs.mix(top, leg(.700), t) for t in (.3, .65)] + [leg(z) for z in zs]
    for _ in range(3):
        for i in (1, 2, 3):
            q = (ring[i - 1] + ring[i + 1] + np.roll(ring[i], 1, 0) + np.roll(ring[i], -1, 0)) / 4
            ring[i] = legs.mix(ring[i], q, .5)
    flat = lambda z, o: L.at(a, np.full(N, z), o)
    ring += [flat(.1445, .0100), flat(.1430, .0126), flat(.1220, .0126), flat(.1200, .0110), flat(.1205, .0070), flat(.150, .0060)]
    h, V, U, F = n + 1, [], [], []
    zz = lambda P: P[:, 2].mean()
    for i, p in enumerate(rows[:-1]):
        V.append(p), U.append(np.stack([np.arange(h) / N, np.full(h, .985 - .115 * i / len(rows))], -1))
    o0 = (len(rows) - 1) * h
    s = arc(np.array([p[h // 2] for p in ring]))
    s = s / s[-1]
    for i, p in enumerate(ring):                                               # 每圈末尾多一列，贴图才接得上
        V.append(np.concatenate([p, p[:1]])), U.append(np.stack([np.arange(N + 1) / N, np.full(N + 1, .87 - .86 * s[i])], -1))
    for i in range(len(rows) - 1):
        lo = (i + 1) * h if i < len(rows) - 2 else o0
        F += [[i * h + j, lo + j, lo + j + 1, i * h + j + 1] for j in range(n)]
    for i in range(len(ring) - 1):
        F += [[o0 + i * (N + 1) + j, o0 + (i + 1) * (N + 1) + j, o0 + (i + 1) * (N + 1) + j + 1, o0 + i * (N + 1) + j + 1] for j in range(N)]
    V, U = np.concatenate(V), np.concatenate(U)
    V[:, 0] = np.where(np.abs(V[:, 0]) < 2e-3, 0, V[:, 0])
    body, nk = len(V), []
    # 脚踝外侧的结
    at = L.at(np.array([1.75]), np.array([.1325]), .0145)[0] * 100
    out = unit(np.array([.98, .18, 0.]))
    t = np.array([-.18, .98, 0.])
    for q, nn, x, y, _ in bow(at, t, np.array([0, 0, 1.]), out, 2.6, 1.3, (3.6, 3.0), h=.10, droop=.35, open_=.5):
        o, r = len(V), len(q)
        V = np.concatenate([V, q.reshape(-1, 3) * .01])
        nk.append(nn.reshape(-1, 3))
        U = np.concatenate([U, np.stack(np.broadcast_arrays(.02 + .012 * np.arange(r)[:, None], np.array([.002, .004, .006, .004])[None]), -1).reshape(-1, 2)])
        F += [[o + i * 4 + j, o + (i + 1) * 4 + j, o + (i + 1) * 4 + (j + 1) % 4, o + i * 4 + (j + 1) % 4] for i in range(r - 1) for j in range(4)]
        if np.abs(q[0] - q[-1]).max() > .01:
            F += [[o + 3, o + 2, o + 1, o], [o + 4 * r - 4 + j for j in range(4)]]
    F = B.outward(V, [q for q in F if max(q) < body]) + oriented([q for q in F if max(q) >= body], V * 100, np.concatenate([np.zeros((body, 3)), *nk]))
    q, g = mesh.mirror_x(V, F)
    VV, FF = mesh.join([(V, F), (q, g)])
    bones = {}
    for W, o in ((_pant_weights(V, "Left"), 0), (_pant_weights(q, "Right"), len(V))):
        for kk, x in W.items():
            bones.setdefault(kk, np.zeros(2 * len(V)))[o:o + len(V)] += x
    return Part("wafuku_pants", VV, FF, "wafuku_pants", np.concatenate([U, U]), .0011, st.ink, bones=bones)


def _pant_weights(v, side):
    W = legs.leg_weights(v, side)
    W[side + "Leg"] = W[side + "Leg"] + W[side + "Foot"] + W[side + "ToeBase"]   # 裤脚的带子扎在小腿上，不跟脚面弯
    W[side + "Foot"], W[side + "ToeBase"] = 0 * W[side + "Leg"], 0 * W[side + "Leg"]
    return {k: x for k, x in W.items()}


def paint_pants(st, path, w=768, h=1024, ss=2):
    b = B.Body()
    p = pants_axis(b)
    H, W = h * ss, w * ss
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    u, v = (x + .5) / W, 1 - (y + .5) / H
    N = 20
    a = np.concatenate([np.linspace(-np.radians(38), np.pi + np.radians(38), 15), np.linspace(np.pi + np.radians(38), 2 * np.pi - np.radians(38), 7)[1:]])
    th = np.interp(u * N, np.arange(21), a).astype(np.float32)
    z = np.interp(v, p[1][::-1], p[0][::-1]).astype(np.float32) * 100
    c = {k: rgb(getattr(st, k)) for k in ("main", "light", "deep", "line")}
    I = C.Ink(u * 60, z, 12)
    I.add(.05, slub(u * 60, z))
    I.add(.10, step(z, 30, 90) * 2 - 1)
    for q, r in _LEG_FOLDS:
        I.cover(legs.stroke(th, z, q, r * .85, .22) * .55)
    I.draw((th - np.pi / 2) * 6.5, .05, .7), I.cover(.22 * step(np.abs((th - np.pi / 2) * 6.5), .6, .05))
    I.cover(.55 * step(z, 16.6, 14.6) * (z > 14.3)), I.draw(z - 14.35, .05, .8)
    I.cover(.35 * step(z, 12.6, 12.0)), I.draw(z - 12.7, .035, .5), I.draw(z - 13.9, .035, .5)
    I.cover(.45 * step(z, 80, 84) * step(np.abs(np.abs(th - np.pi / 2) - np.pi / 2), .5, .05) * .6)
    col = I.color(c)
    if st.thread:
        m = dashes(I, z, (th - np.pi / 2) * 6.5 - .42) * (z > 16)
        col = col + (rgb(st.thread) - col) * (m * .8)[..., None]
    Image.fromarray((np.clip(col, 0, 1) * 255 + .5).astype("uint8")).resize((w, h), Image.LANCZOS).save(path)
    return path


def pants_axis(b):
    """贴图上从上到下每一行多高：(高度, v)。"""
    P = pants(b, WEAR["mask_seller"])
    n = 6 * 15 + 27 * 21
    z, v = P.v[:n, 2], P.uv[:n, 1]
    k = np.unique(np.round(v, 5))[::-1]
    return np.array([z[np.abs(v - q) < 1e-4].mean() for q in k]), k


# ==== 袴 ==================================================================================================
def _dress(st):
    c = rgb(st.hakama)
    hx = lambda q: "#%02X%02X%02X" % tuple(int(round(float(x) * 255)) for x in np.clip(q, 0, 1))
    return SK.Style(waist=(1.036, 1.112), hem=.118, hem_r=(.246, .206), hem_y=.013, ease=.019, hip=.024, flare=(.30, 1.7), pleats=18, lap=(.10, .38), depth=(.0036, .0145), groove=(.03, .105),
                       slant=.0040, uneven=.26, lines=(), lining_top=.99, seed=11, main=st.hakama, light=hx(c * 1.09 + .015), dark=hx(c * [.80, .72, .82]), deep=hx(c * [.46, .36, .52]),
                       edge=hx(c * .9 + [.14, .10, .10]), inside=hx(c * [.62, .5, .6]), shade="#C4AFCB")


def _drape(v):
    """袴和垂在它前面的带子共用的权重：腰里跟胯，往下左右各跟各的腿，中间一宽条两边各占一半。返回 (权重, 归左腿几成)。"""
    x, _, z = np.asarray(v).T
    w = np.interp(z, [.12, .60, .95], [.15, .095, .045])
    l = step(x, -w, w)
    up = 1 - step(z, .72, .97)
    lo = .82 * (1 - step(z, .39, .60))
    sp = .6 * step(z, .97, 1.07)
    return {"Hips": (1 - up) * (1 - sp), "Spine": (1 - up) * sp, "LeftUpLeg": up * (1 - lo) * l, "RightUpLeg": up * (1 - lo) * (1 - l), "LeftLeg": up * lo * l, "RightLeg": up * lo * (1 - l)}, l


def hakama(b, st):
    """绯袴：褶裙的褶子拉到脚踝，各跟各的腿走——两腿之间的布一半一半，迈步、坐下都有布盖着；膝盖以下六条短链子自己荡。返回 [袴, 腰带]。"""
    sk = _dress(st)
    K, G = SK.Cone(b, sk), SK.Folds(sk)
    V, F, U, ink = [], [], [], []

    def add(v, f, uv, k=1.):
        o = sum(len(q) for q in V)
        V.append(np.asarray(v)), U.append(np.asarray(uv)), F.extend([[int(i) + o for i in q] for q in f]), ink.append(np.broadcast_to(k, len(v)))
        return o
    for P, uv, t in SK.body_grid(K, G, sk):
        m, n = P.shape[:2]
        k = np.ones((m, n))
        k[:, 0::SK.NC], k[:, SK.NC - 1::SK.NC] = 0, .5
        add(P.reshape(-1, 3), SK.grid_faces(m, n), uv.reshape(-1, 2), k.ravel())
    half = sk.pleats // 2
    v, f, uv, t = SK.sole(K, G, sk, lambda k: 2 * m * n if k == sk.pleats else k // half * m * n + (m - 1) * n + k % half * SK.NC)
    V.append(v), U.append(uv), F.extend(f), ink.append(np.zeros(len(v)))
    t = np.linspace(0, 1, 37)
    P = np.array([K.at(t, float(sk.at(q)), SK.under(K, G, sk, q)) for q in (.955, .895, .785, .660)])           # 里子只到膝盖上面，再高看不见
    add(P.reshape(-1, 3), SK.grid_faces(4, 37), np.stack(np.broadcast_arrays((.02 + .96 * t)[None], np.array([1868, 1870, 1872, 1874])[:, None]), -1).reshape(-1, 2) / [1, SK.TEX] * [1, -1] + [0, 1], 0)
    v = np.concatenate(V)
    N = SK.facets(K, sk, PT.normals(v, F))
    x, y, z = v.T
    bones, l = _drape(v)
    springs = []
    zs = (.470, .300, .118)
    for side, s, share in (("Left", 1, l), ("Right", -1, 1 - l)):
        a = np.arctan2(s * (x - s * .06), -(y - .013))                         # 绕着这条腿，0 前、90 外、180 后
        A = np.array([-.10, 1.45, 2.95])
        d = np.abs(np.angle(np.exp(1j * (a[:, None] - A))))
        k = 1 / (d + .12) ** 4
        k /= k.sum(1, keepdims=True)
        for i, deg in enumerate((-.10, 1.45, 2.95)):
            t0 = {0: .055, 1: .25, 2: .445}[i]
            pts = [K.at(np.array([t0]), h)[0] * [s, 1, 1] for h in zs]
            e = .62 * share * k[:, i]
            q0, q1 = 1 - step(z, .33, .50), 1 - step(z, .17, .33)
            springs.append(dict(name=f"skirt_hakama{i}_{side[0].lower()}", parent=side + "Leg", points=[tuple(map(float, p)) for p in pts],
                                w={0: e * q0 * (1 - q1), 1: e * q0 * q1}, feel=dict(kind="skirt", stiff=.55, drag=.5, gravity=.35, radius=.045, limit=40)))
    out = [Part("wafuku_hakama", v, F, "wafuku_hakama", np.concatenate(U), .0011, "#3A0E1C", bones=bones, springs=springs, thin=np.concatenate(ink), normals=N)]
    # 腰带：上下两道叠着，前面打一个大结
    t = np.linspace(0, 1, 41)
    f_ = np.cos(2 * np.pi * t)
    prof = [(.0010, 1.0260), (.0062, 1.0265), (.0060, 1.0560), (.0074, 1.0600), (.0068, 1.0835), (.0080, 1.0870), (.0082, 1.0980), (.0066, 1.1120), (.0040, 1.1130), (-.0060, 1.1090)]      # 两道之间只留一个缓坡：做成沟会被当成藏起来的面剪掉
    e_ = np.array([0, .05, .36, .40, .68, .72, .85, .97, .985, 1.])            # 每圈在贴图腰带那条里的高度，和 paint_hakama 的三道对应
    R = np.array([[K.at(np.array([q]), z)[0] + [0, 0, -.0045 * max(np.cos(2 * np.pi * q), 0) * (1 if i in (2, 3, 4, 5) else .3)] for q in t] for i, (_, z) in enumerate(prof)])
    c0 = np.array([K.at(t, z, -1.) - K.at(t, z) for _, z in prof])
    R = R + unit(c0) * np.array([o for o, _ in prof])[:, None, None]
    vv, ff = mesh.loft(R, closed=False)
    ff = B.outward(vv, ff)
    uv = np.stack([np.tile(t * .98 + .01, len(prof)), np.repeat(1 - (SK.WAIST_Y + 8 + (1 - e_) * 112) / SK.TEX, len(t))], -1)
    front = K.at(np.array([0.]), 1.068)[0]
    at = (front + [0, -.0075, 0]) * 100
    B_, tails = [], []
    nv, caps = len(vv), []
    VV, FF, UU, NN = [vv], list(ff), [uv], [PT.normals(vv, ff)]
    for q, nn, a_, b_, tail in bow(at, np.array([1., 0, 0]), np.array([0, 0, 1.]), np.array([0, -1., 0]), 10.0, 7.0, (20.5, 19.0), fall=(.10, -.10), h=.13, droop=.24, open_=1.5, thin=1.35):
        r = len(q)
        o = nv
        if tail is not None:                                                   # 垂带搭在袴的前面，跟着袴往前张
            fall = np.array([K.at(np.array([0.]), z * .01)[0, 1] for z in q[..., 2].ravel()]).reshape(r, 4) - front[1]
            q = q + np.stack([0 * fall, np.minimum(fall, 0) * 100 - .55 * step(np.arange(r), 0, 2)[:, None], 0 * fall], -1)
        FF += [[o + i * 4 + j, o + i * 4 + (j + 1) % 4, o + (i + 1) * 4 + (j + 1) % 4, o + (i + 1) * 4 + j] for i in range(r - 1) for j in range(4)]
        if np.abs(q[0] - q[-1]).max() > .01:
            caps += [[o + j for j in range(4)], [o + 4 * r - 1 - j for j in range(4)]]
        VV.append(q.reshape(-1, 3) * .01), NN.append(nn.reshape(-1, 3))
        UU.append(np.stack([np.repeat(.02 + a_ / 32., 4), 1 - (1960 + b_.ravel() * 20) / SK.TEX], -1))
        if tail is not None:
            tails.append((slice(o, o + 4 * r), q[:, 1] * .01))
        nv += 4 * r
    VV, UU, NN = np.concatenate(VV), np.concatenate(UU), np.concatenate(NN)
    FF = ff + oriented(FF[len(ff):] + caps, VV * 100, NN)
    ribbons = []
    for i, (sl, line) in enumerate(tails):
        on = np.zeros(nv)
        on[sl] = 1
        z = VV[:, 2]
        a0, b0 = line[0, 2], line[-1, 2]
        k, k2 = .35 * on * step(z, a0 - .02, a0 - .08), step(z, a0 + (b0 - a0) * .35, a0 + (b0 - a0) * .65)
        ribbons.append(dict(name=f"bow_hakama{i}", parent="Hips", points=[tuple(map(float, line[j])) for j in (1, 3, 6)], w={0: k * (1 - k2), 1: k * k2}, feel=dict(limit=60)))
    out.append(Part("wafuku_obi", VV, FF, "wafuku_hakama", UU, .0011, "#3A0E1C", bones=_drape(VV)[0], springs=ribbons, normals=NN))
    return out


def paint_hakama(st, path):
    sk = _dress(st)
    SK.paint(sk, path)
    im = np.asarray(Image.open(path).convert("RGB"), np.float32) / 255
    im = im.copy()
    c = {k: rgb(getattr(sk, k)) for k in ("main", "light", "dark", "deep", "edge", "inside")}
    T2 = SK.TEX
    y, x = np.mgrid[1732:T2, 0:T2].astype(np.float32)
    col = np.empty((*y.shape, 3), np.float32)
    col[:] = c["main"]
    e = 1 - (y - SK.WAIST_Y - 8) / 112                                     # 腰带：下沿 0，上沿 1
    for lo, hi in ((.05, .36), (.40, .68), (.72, .97)):
        k = (e - lo) / (hi - lo)
        on = (k > -.1) & (k < 1.1)
        col = legs.lay(col, c["dark"], np.where(on, .85 * step(k, .30, .02) + .35 * step(k, .85, 1.0), 0))
        col = legs.lay(col, c["light"], np.where(on, .6 * step(k, .5, .7) * step(k, .95, .8), 0))
        col = legs.lay(col, c["deep"], np.where(np.abs(e - lo + .02) < .02, .9, 0))
    for q in (.13, .37, .61, .86):                                             # 勒出来的斜皱
        d = np.abs(x / T2 - q - (e - .5) * .03)
        col = legs.lay(col, c["dark"], step(d, .006, .001) * .6 * (e > 0) * (e < 1))
    k = np.abs(y - 1960) / 20                                                  # 蝴蝶结的带子：离中线多少厘米
    s = (x / T2 - .02) * 32
    r = y > 1878
    b = np.empty_like(col)
    b[:] = c["main"]
    b = legs.lay(b, c["dark"], .85 * step(np.abs((y - 1960) / 20 - .9), .5 * np.clip(1 - s / 6, 0, 1) + 1e-3, 0) + .85 * step(np.abs((y - 1960) / 20 + 1.0), .6 * np.clip(1 - s / 7, 0, 1) + 1e-3, 0))
    b = legs.lay(b, c["dark"], .5 * step(s, 1.8, .3))
    b = legs.lay(b, c["deep"], C.bump(k - 2.55, .04, .03) * .5)
    b = legs.lay(b, c["light"], .5 * step(k, 1.6, 2.4))
    col = np.where(r[..., None], b, col)
    col[(y > 1862) & (y < 1878)] = c["inside"]
    im[1732:] = col
    Image.fromarray((np.clip(im, 0, 1) * 255 + .5).astype("uint8")).resize((1024, 1024), Image.LANCZOS).save(path)
    return path


# ==== 对外 ==================================================================================================
def hands_for(who):
    """这个人的 hands 参数：汗衫领口低，胸前的皮肤要多做一截。"""
    import hands
    return dict(build=dict(neck=hands.Neck(front=13.0))) if who == "river_grandpa" else {}


def build(b=None, st=None):
    """按 st 里的开关给出这一身的全部部件：wafuku（上衣）、wafuku_collar、wafuku_vest、wafuku_arms、wafuku_pants、wafuku_hakama、wafuku_obi。"""
    b, st = b or B.Body(), st or WEAR["mask_seller"]
    out = [coat(st)]
    if st.collar:
        out.append(collar(st))
    if st.vest:
        out.append(vest(b, st))
    if st.arms:
        out.append(arms(b, st))
    if st.pants:
        out.append(pants(b, st))
    if st.hakama:
        out += hakama(b, st)
    return out


def shade_of(skin):
    """只给了肤色时的背光色：肤色越深压得越重，和各人的脸用同一个比例。"""
    k = np.clip((.93 - rgb(skin).mean()) / .40, 0, 1)
    c = rgb(skin) * (np.array([.935, .830, .830]) * (1 - k) + np.array([.83, .72, .76]) * k)
    return "#%02X%02X%02X" % tuple(int(round(float(x) * 255)) for x in np.clip(c, 0, 1))


def mats(texdir, st=None):
    st = st or WEAR["mask_seller"]
    os.makedirs(texdir, exist_ok=True)
    at = lambda n: os.path.join(texdir, n + ".png")
    out = {"wafuku": Mat("#FFFFFF", st.shade, paint(st, at("wafuku")), kind="cloth")}
    if st.collar or st.vest:
        out["wafuku_in"] = Mat("#FFFFFF", "#CFC9E2" if st.vest or sum(rgb(st.collar)) > 2 else "#C4AFCB", paint_in(st, at("wafuku_in")), kind="cloth")
    if st.arms:
        import face
        d = face.Style()
        skin = st.skin or d.skin
        shade = st.skin_shade or (shade_of(skin) if st.skin else d.skin_shade)
        out["wafuku_skin"] = Mat(skin, shade, paint_skin(st, skin, shade, at("wafuku_skin")), kind="skin")
    if st.pants:
        out["wafuku_pants"] = Mat("#FFFFFF", st.shade, paint_pants(st, at("wafuku_pants")), kind="cloth")
    if st.hakama:
        out["wafuku_hakama"] = Mat("#FFFFFF", "#C4AFCB", paint_hakama(st, at("wafuku_hakama")), kind="cloth")
    return out
