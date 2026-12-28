"""翻驳领的外衣：西装、双排扣制服、保安短夹克、白大褂、风衣。

    import tailored
    parts = tailored.build(st=tailored.WEAR["crowd_office_m"])      # 部件 tailored 和扣子 tailored_knob、tailored_metal
    specs = tailored.mats(texdir, st=同一个 Style)

做法跟 cardigan 一样：在垂手站姿里定形，用厘米，做完按自己的权重反推回 T 姿；光顺底形的解法、折痕表、墨线画法都从那边拿。
衣身的边就是翻折线：领子和驳头是另外的厚片，从里面翻过这条边再贴着衣身躺下，所以翻折处是圆的。
"""
import os
from dataclasses import dataclass, replace
from functools import lru_cache

import numpy as np
from PIL import Image
from scipy.interpolate import PchipInterpolator, RectBivariateSpline
from scipy.ndimage import distance_transform_edt
from scipy.spatial import cKDTree

import cardigan as C
from cardigan import Fold, along, arc, bell, curve, step, unit, vnormals
from parts import Mat, Part

# ---- 版型表（站姿，厘米）---------------------------------------------------------------------------------
# 横截面：高度、半宽、前深、后深、前后中心。男款的腰放得宽：man 体型腰放大 1.24 倍、胯不放大，拉伸后才是直的
CUT_M = ((46, 19.6, 12.6, 14.0, .3), (62, 19.0, 12.2, 13.8, .3), (76, 18.5, 11.5, 13.3, .3), (87, 18.1, 11.5, 13.2, .2), (92, 17.0, 11.3, 12.4, .1), (97, 15.6, 11.0, 11.4, 0), (102, 14.3, 10.8, 10.6, 0),
         (106, 13.9, 11.0, 10.4, 0), (110, 14.1, 11.3, 10.7, 0), (115, 14.7, 11.7, 11.3, .1), (120, 15.1, 12.0, 11.7, .2), (124, 15.2, 11.7, 11.7, .4), (128, 15.2, 10.6, 11.2, .8), (131, 15.0, 9.4, 10.0, 1.4), (134, 14.6, 7.0, 8.0, 2.0))
CUT_F = ((46, 19.6, 12.6, 14.0, .3), (62, 19.2, 13.0, 14.0, .3), (78, 19.0, 12.6, 14.0, .3), (87, 18.2, 12.3, 13.3, .2), (92, 16.8, 11.8, 12.3, .1), (97, 14.7, 11.1, 11.0, 0), (102, 12.6, 10.4, 9.9, 0),
         (106, 12.1, 10.4, 9.6, 0), (110, 12.7, 10.9, 9.9, 0), (115, 13.8, 11.5, 10.7, .1), (120, 14.5, 11.9, 11.3, .2), (124, 14.8, 11.6, 11.4, .4), (128, 15.0, 10.6, 11.0, .8), (131, 15.0, 9.3, 10.0, 1.4), (134, 14.6, 7.0, 8.0, 2.0))
CUT_COAT = ((46, 21.6, 14.0, 16.2, .4), (56, 21.0, 13.4, 15.8, .4), (68, 20.0, 12.7, 15.0, .3), (78, 19.2, 12.2, 14.4, .3), (87, 18.3, 11.9, 13.6, .2), (92, 17.2, 11.6, 12.7, .1), (97, 15.8, 11.3, 11.7, 0), (102, 14.6, 11.1, 11.0, 0),
            (106, 14.2, 11.1, 10.8, 0), (110, 14.4, 11.4, 11.0, 0), (115, 14.9, 12.0, 11.5, .1), (120, 15.2, 12.4, 11.8, .2), (124, 15.3, 12.1, 11.8, .4), (128, 15.3, 10.8, 11.3, .8), (131, 15.1, 9.4, 10.1, 1.4), (134, 14.6, 7.0, 8.0, 2.0))
CUT_TRENCH = ((46, 23.6, 15.6, 17.6, .4), (56, 22.6, 14.8, 17.0, .4), (68, 21.2, 13.8, 16.0, .3), (78, 20.0, 13.0, 15.1, .3), (87, 18.7, 12.3, 14.1, .2), (92, 17.3, 11.9, 13.0, .1), (97, 15.4, 11.6, 11.8, 0), (101, 13.6, 11.2, 10.8, 0),
              (104, 13.0, 11.0, 10.5, 0), (107, 13.5, 11.4, 10.8, 0), (110, 14.6, 12.0, 11.6, 0), (115, 15.3, 12.6, 12.1, .1), (120, 15.5, 12.8, 12.2, .2), (124, 15.5, 12.4, 12.1, .4), (128, 15.4, 11.0, 11.5, .8), (131, 15.1, 9.5, 10.2, 1.4), (134, 14.6, 7.0, 8.0, 2.0))
CUT_SHORT = ((94, 15.2, 10.6, 11.2, 0), (97.5, 14.7, 10.5, 10.8, 0), (99.5, 15.6, 11.4, 11.6, 0), (102, 16.5, 12.2, 12.5, 0), (106, 16.6, 12.4, 12.6, 0), (110, 16.3, 12.4, 12.4, 0), (115, 16.0, 12.6, 12.2, .1), (120, 15.7, 12.8, 12.0, .2),
             (124, 15.5, 12.7, 11.8, .4), (128, 15.4, 11.5, 11.3, .8), (131, 15.1, 9.4, 10.1, 1.4), (134, 14.6, 7.0, 8.0, 2.0))
# 袖管：沿手臂离肩关节多远、外内前后四个半径
ARM_M = ((3, 7.4, 4.6, 6.0, 6.1), (8, 6.7, 4.7, 6.0, 6.0), (14, 5.8, 4.6, 5.6, 5.6), (20, 5.2, 4.5, 5.1, 5.1), (27, 4.7, 4.2, 4.7, 4.7), (34, 4.5, 3.8, 4.7, 4.4), (43, 4.2, 3.6, 5.3, 4.2))
ARM_F = ((3, 7.0, 4.6, 5.9, 6.0), (8, 6.5, 4.7, 5.9, 5.9), (14, 5.7, 4.7, 5.5, 5.5), (20, 5.2, 4.6, 5.1, 5.1), (27, 4.8, 4.3, 4.7, 4.7), (34, 4.5, 3.8, 4.7, 4.4), (43, 4.2, 3.6, 5.3, 4.2))
ARM_BLOUSE = ((3, 7.5, 4.8, 6.5, 6.6), (8, 7.6, 4.9, 6.8, 6.8), (14, 7.4, 5.1, 6.9, 6.8), (20, 7.2, 5.1, 6.9, 6.7), (27, 7.1, 5.0, 6.8, 6.7), (33, 7.0, 5.0, 6.7, 6.7), (36.5, 6.3, 4.6, 6.1, 6.1), (38, 4.7, 3.7, 4.9, 4.6), (43, 4.7, 3.8, 5.4, 4.6))
NECK = ((7.45, 2.9, 137.2), (7.1, 5.6, 137.5), (5.9, 8.3, 137.7), (3.4, 10.2, 137.8), (0, 10.8, 137.8))     # 翻折线绕过后颈：在衬衫领外面，比它矮
SHOULDER = np.array([[7.45, 2.9, 137.2], [8.5, 2.8, 136.4], [10.4, 2.6, 136.0], [13.0, 2.5, 135.3], [15.2, 2.4, 134.5]])
HOLE_F = np.array([[13.75, -5.5, 118.6], [13.9, -5.6, 121.6], [14.5, -4.8, 125.3], [15.5, -2.3, 129.4]])
HOLE_B = np.array([[14.0, 9.3, 118.6], [14.1, 9.4, 121.6], [14.6, 8.6, 125.3], [15.6, 6.2, 129.4]])
CROTCH_Z = 115.4
BLADE = C.BLADE.copy()
BLADE[:, 1:] -= .55

# ---- 折痕（写法见 cardigan.Fold；f 前面左右对称，k 后背左右各画各的，s 袖子）-----------------------------------
SLEEVE_FOLDS = tuple(replace(f, nodes=tuple((*n[:4], n[4] * .75, n[5] * .85) for n in f.nodes)) for f in C.FOLDS if f.chart == "s" and f.nodes[-1][2] < 2)
_DRAPE = (
    Fold("f", ((13.7, 127.5, .05, .06, 0, .2), (13.4, 124, .20, .5, .12, .62), (13.1, 119.5, .20, .7, .16, .60), (13.3, 115.5, .12, .5, .10, .5), (13.7, 112.5, .04, .06, 0, .2)), -1, .6, .3),
    Fold("k", ((13.6, 128, .05, .06, 0, .2), (13.2, 123.5, .22, .7, .16, .62), (12.9, 118.5, .22, .9, .18, .58), (13.2, 113.5, .05, .1, 0, .2)), 1, .6, .3),
    Fold("k", ((-13.6, 127.4, .05, .06, 0, .2), (-13.1, 123, .22, .8, .16, .62), (-12.8, 117.4, .22, .8, .18, .55), (-13.2, 112.5, .05, .1, 0, .2)), -1, .6, .3))
_BACK = (
    Fold("k", ((10.8, 126, .05, .1, 0, 0), (10.6, 121.5, .22, 1.5, .10, .26), (10.9, 115.5, .22, 1.4, .14, .32), (11.8, 110.5, .05, .1, 0, .1)), 1),
    Fold("k", ((-9.6, 127, .05, .1, 0, 0), (-9.8, 122, .22, 1.5, .10, .24), (-10.6, 116, .22, 1.5, .14, .34), (-11.8, 110, .05, .1, 0, .1)), -1))
_WAIST_B = (
    Fold("k", ((13.0, 108.2, .05, .08, 0, .2), (10.0, 106.8, .16, .7, .12, .55), (6.6, 106.4, .14, .6, .08, .42), (4.4, 106.9, .04, .06, 0, 0)), 1, .8, .3),
    Fold("k", ((-13.0, 107.4, .05, .08, 0, .2), (-10.4, 105.8, .16, .8, .12, .55), (-7.2, 105.2, .14, .6, .08, .40), (-5.0, 105.6, .04, .06, 0, 0)), -1, .8, .3),
    Fold("k", ((12.0, 103.0, .05, .08, 0, .1), (9.4, 102.2, .14, .6, .08, .40), (6.8, 102.6, .04, .06, 0, 0)), 1, .8),
    Fold("k", ((-9.8, 101.2, .05, .08, 0, .1), (-7.2, 100.6, .14, .5, .08, .36), (-4.6, 101.2, .04, .06, 0, 0)), -1, .8))
_PULL = (                                                                  # 扣住的腰：从扣子往两侧斜着扯开
    Fold("f", ((1.8, 106.9, .05, .08, 0, .2), (4.2, 107.6, .12, .4, .08, .28), (7.4, 109.4, .10, .5, .08, .18), (9.4, 110.8, .04, .06, 0, 0)), -1, .9),
    Fold("f", ((3.4, 104.2, .05, .08, 0, .1), (6.4, 102.8, .12, .5, .08, .30), (9.6, 100.4, .10, .5, .08, .22), (11.2, 98.8, .04, .06, 0, 0)), 1, .9),
    Fold("f", ((13.6, 106.6, .05, .08, 0, .2), (11.0, 106.8, .14, .6, .12, .42), (9.0, 107.4, .04, .06, 0, .1)), -1, .8))
_LONG = (                                                                  # 长下摆往下散的几道
    Fold("f", ((12.6, 99, .05, .1, 0, 0), (13.6, 90, .25, 1.4, .18, .30), (14.8, 78, .28, 1.8, .30, .38), (15.8, 64, .30, 2.2, .40, .42), (16.4, 50, .30, 2.4, .40, .46)), -1),
    Fold("f", ((8.6, 80, .05, .1, 0, 0), (9.0, 72, .22, 1.2, .16, .24), (9.6, 60, .25, 1.6, .28, .32), (9.9, 48, .25, 1.8, .30, .36)), 1),
    Fold("k", ((10.4, 100, .05, .1, 0, 0), (11.4, 90, .25, 1.5, .20, .30), (12.4, 78, .28, 1.9, .32, .38), (13.2, 62, .30, 2.4, .42, .42), (13.6, 46, .30, 2.6, .42, .46)), 1),
    Fold("k", ((-10.8, 99, .05, .1, 0, 0), (-11.9, 88, .25, 1.6, .20, .32), (-12.9, 76, .28, 2.0, .32, .38), (-13.8, 60, .30, 2.4, .42, .42), (-14.0, 46, .30, 2.6, .42, .46)), -1),
    Fold("k", ((4.6, 84, .05, .1, 0, 0), (5.2, 72, .22, 1.2, .18, .26), (5.8, 60, .25, 1.6, .28, .32), (6.2, 46, .25, 1.8, .30, .36)), 1),
    Fold("k", ((-4.4, 78, .05, .1, 0, 0), (-5.2, 68, .22, 1.3, .18, .26), (-6.0, 56, .25, 1.7, .28, .34), (-6.4, 46, .25, 1.8, .30, .38)), -1))
_GATHER = tuple(                                                           # 腰带、罗纹上面挤出来的短褶
    Fold(c, ((x, z, .05, .3 * w, .05, .55), (x + d * .4, z + s * 1.4, .16, .8 * w, .14, .46), (x + d, z + s * h, .04, .08, 0, 0)), hard, .6)
    for c, hard, rows in (("f", -1, ((4.6, 1.2, .8, 5.4), (8.4, 1.6, 1.1, 8.2), (12.4, .8, 1.0, 6.0))), ("k", 1, ((3.4, 1.0, .9, 6.6), (7.6, 1.4, 1.2, 9.4), (11.8, .8, 1.0, 6.4))), ("k", -1, ((-1.8, -.8, .7, 5.0), (-5.8, -1.2, 1.1, 8.6), (-10.2, -1.2, 1.2, 7.4))))
    for x, d, w, h in rows for z, s in ((99.6, 1),))
_CINCH = tuple(replace(f, nodes=tuple((n[0], (106.4 + (n[1] - 99.6) * .8) if up else (101.6 - (n[1] - 99.6) * 1.2), *n[2:]) for n in f.nodes)) for f in _GATHER for up in (1, 0))
_BLOUSE_FOLDS = (
    Fold("f", ((13.0, 121, .05, .1, 0, 0), (11.6, 115.5, .22, 1.3, .12, .36), (11.0, 109, .24, 1.6, .14, .40), (11.8, 103, .05, .2, 0, .2)), -1),
    Fold("k", ((9.8, 122, .05, .1, 0, 0), (10.6, 115, .24, 1.7, .24, .38), (12.2, 108, .26, 1.8, .30, .46), (13.6, 102.5, .05, .2, 0, .3)), 1),
    Fold("k", ((-6.6, 114, .05, .1, 0, 0), (-8.4, 108.5, .24, 1.6, .24, .42), (-10.6, 103.5, .10, .8, .10, .5), (-11.6, 101, .04, .1, 0, .2)), -1),
    Fold("k", ((-12.4, 122, .05, .1, 0, 0), (-11.8, 116, .24, 1.6, .24, .40), (-12.6, 109.5, .10, .8, .10, .3), (-13.2, 106, .04, .1, 0, 0)), -1))
FOLDS = {"suit": _DRAPE + _BACK + _WAIST_B, "pull": _PULL, "long": _LONG, "gather": _GATHER, "cinch": _CINCH, "blouse": _BLOUSE_FOLDS, "sleeve": SLEEVE_FOLDS}


@dataclass(frozen=True)
class Style:
    """尺寸是厘米，都按垂手站着的母版写；x 正数是穿的人左边，前襟的 x 负数是盖过中线。"""
    cut: tuple = CUT_M
    arm: tuple = ARM_M
    hem: float = 77.5                   # 下摆高
    edge: tuple = ((77.5, 5.4), (79.0, 2.6), (82, .4), (87, -1.0), (94, -1.7), (108, -2.0))      # 前襟的 (高, x)，从下摆到翻折起点（第一颗扣子）；敞着穿全给正数
    roll: tuple = ((115, .9), (122, 3.7), (129, 6.3), (133.4, 7.35))                              # 翻折线再往上
    top: float = 1                      # 哪边盖在外面：1 左边（男），-1 右边（女）；扣子钉在盖住的那片的反面看不见，露出来的都在外面这片
    closed: bool = True
    tip: tuple = (15.9, 134.2)          # 肩头 (x, z)
    # 驳头：串口在翻折线上的高度、驳头尖 (x, z)、缺口在串口线上的比例、外边鼓出多少；领子尖 (x, z)；领子后中翻到多高
    gorge: float = 131.6
    peak: tuple = (11.6, 128.0)
    notch: float = .60
    belly: float = .9
    collar: tuple = (10.2, 130.6)
    fall: float = 134.0
    wide: float = 0.                    # 领子绕肩那段再放宽多少
    cuff: float = 42.2                  # 袖口沿手臂到哪（衬衫袖口在它外面露一圈要配 shirt.Style(cuff_end=54.4)）
    cuff_kind: str = "vent"             # vent 开衩小扣 / gold 两道金线 / rib 收口 / tab 袖襻 / plain
    thick: float = .45
    buttons: tuple = ((0, 107.2), (0, 97.4))        # 外面那片上的扣子 (x, z)；敞着穿时钉在下面那片上
    button: str = "#2E2A33"
    knob: float = 1.0                   # 扣子半径
    metal: bool = False                 # 扣子是金属的，单独一件
    pockets: tuple = ()                 # Patch 的参数，见 patch()
    band: float = 0.                    # 下摆收口多高
    belt: bool = False
    epaulet: bool = False
    pins: bool = False                  # 领章
    cape: bool = False                  # 风衣的前后挡布
    folds: tuple = ("suit", "pull", "sleeve")
    weave: str = "plain"                # plain / twill / cord 灯芯绒 / pin 细条纹
    stitch: bool = False                # 边上的明线
    seams_f: tuple = (((8.4, 119.5), (8.0, 112), (7.8, 105), (8.4, 95)),)
    seams_b: tuple = (((13.2, 119.5), (11.2, 113), (10.2, 106), (10.9, 96), (11.6, 77)),)
    vent: float = 20.                   # 后中开衩多高，0 不要
    long: bool = False                  # 下摆跟着大腿走、带飘动链
    main: str = "#4B4D5C"
    light: str = "#5F6273"
    deep: str = "#2C2C3C"
    line: str = "#1F1E2A"
    inside: str = "#3A3846"
    trim: str = "#4B4D5C"               # 肩章、腰带
    gold: str = "#D9A93C"
    shade: str = "#C6C0D4"
    ink: str = "#1E1C28"


# ---- 网 ------------------------------------------------------------------------------------------------
NK, SHO, SIDE, UP, RINGS = 4, 8, 8, 11, 19
JB, JF = NK + SHO, NK + SHO + SIDE
J = JF + SHO
M = SIDE + 2 * UP
SEW = 4                                 # 侧缝、袖底缝在腋下第几列


@lru_cache(64)
def table(rows):
    a = np.array(rows, float)
    a = a[np.argsort(a[:, 0])]
    f = PchipInterpolator(a[:, 0], a[:, 1:])
    return lambda x: f(np.clip(x, a[0, 0], a[-1, 0]))


class Grid:
    """左半边。body[i, j]：行从下摆到肩线，列从后中到前襟边；-1 是袖窿缺口。slv[k, m]：第 0 圈就是袖窿。"""

    def __init__(self, st):
        self.low = LOW = 23 if st.long else 13 if st.band else 17
        self.top = TOP = LOW + UP
        n, G = 0, -np.ones((TOP + 1, J + 1), int)
        for i in range(TOP + 1):
            for j in range(J + 1):
                if i > LOW and JB < j < JF:
                    continue
                if i == TOP and j >= JF:
                    G[i, j] = G[i, JB - (j - JF)]
                    continue
                G[i, j], n = n, n + 1
        R = np.empty((RINGS + 1, M), int)
        R[0] = [G[LOW, j] for j in range(JB, JF)] + [G[i, JF] for i in range(LOW, TOP)] + [G[i, JB] for i in range(TOP, LOW, -1)]
        for k in range(1, RINGS + 1):
            R[k] = np.arange(n, n + M)
            n += M
        self.body, self.slv, self.n = G, R, n
        self.ij = [(i, j) for i in range(TOP) for j in range(J) if i < LOW or j < JB or j >= JF]
        self.F = [[G[i, j], G[i + 1, j], G[i + 1, j + 1], G[i, j + 1]] for i, j in self.ij]
        self.nb = len(self.F)
        self.F += [[R[k, m], R[k + 1, m], R[k + 1, (m + 1) % M], R[k, (m + 1) % M]] for k in range(RINGS) for m in range(M)]
        self.phi = 180 - (np.arange(M) - SIDE / 2) * 360 / M


def section(st, z, a0=0., n=700):
    """高度 z 的横截面密点，从后中绕过左侧到前中，再过中线一段。"""
    w, f, b, y0 = table(st.cut)(z)
    t = np.linspace(np.pi, -1.0, n)
    s, c = np.sin(t), np.cos(t)
    e = 2 / 2.45
    q = np.stack([w * np.sign(s) * np.abs(s) ** e, y0 - np.where(c > 0, f, b) * np.sign(c) * np.abs(c) ** e, np.full(n, z)], 1)
    q[0, 0] = 0
    return q


def front_y(st, x, z):
    w, f, _, y0 = np.moveaxis(table(st.cut)(z), -1, 0)
    return y0 - f * np.clip(1 - np.clip(np.abs(x) / w, 0, 1) ** 2.45, 1e-4, 1) ** (1 / 2.45)


def edge_x(st, z):
    q = np.array(st.edge + st.roll, float)
    return PchipInterpolator(q[:, 0], q[:, 1])(np.clip(z, q[0, 0], q[-1, 0]))


def heights(st, LOW, z1):
    """从下摆到腋下每行多高；腰带、收口这些要折的地方正好有一行。"""
    z = np.linspace(st.hem, z1, LOW + 1)
    if st.band:
        z = np.concatenate([[st.hem, st.hem + st.band * .5, st.hem + st.band - .3, st.hem + st.band + .5], np.linspace(st.hem + st.band + 2, z1, LOW - 3)])
    elif st.long:
        z = np.concatenate([np.linspace(st.hem, 100.6, LOW - 7), [102, 104, 106, 107.4], np.linspace(110, z1, 4)])
    else:
        z = np.concatenate([[st.hem, st.hem + 1.6], np.linspace(st.hem + 5, z1, LOW - 1)])
    return z


def base(st):
    """光顺的底形（没有折痕）。"""
    g = Grid(st)
    G, R, LOW, TOP = g.body, g.slv, g.low, g.top
    pins, tri, X = [], [], np.zeros((g.n, 3))

    def pin(ids, Q, w):
        for a, q in zip(ids, Q):
            X[a] = q
            pins.append((a, q, w))

    def lay(ids, P, w, tight=1.):
        pin(ids, along(curve(P), 1 - (1 - np.linspace(0, 1, len(ids))) ** tight), w)
    z1 = CROTCH_Z
    g.z = heights(st, LOW, z1)

    def cut(z):
        q, x = section(st, z), edge_x(st, z)
        k = np.nonzero((q[:, 1] < -2) & (q[:, 0] < x))[0]
        return q[:k[0] + 1] if len(k) else q
    c = cut(z1)
    L = arc(c)
    near = lambda k: L[k] / L[-1]
    side = np.argmax(c[:, 0])
    kb = int(np.argmin(np.abs(c[:side, 1] - 8.4)))
    kf = side + int(np.argmin(np.abs(c[side:, 1] + 4.6)))
    ub, uf = near(kb), near(kf)
    top = np.concatenate([np.linspace(0, ub, JB + 1)[:-1], np.linspace(ub, uf, SIDE + 1)[:-1], np.linspace(uf, 1, SHO + 1)])
    kk = c[kf, 0] / c[:, 0].max()

    def flank(z):
        """前侧那列（袖窿前缘往下）该在弧长多少：按半宽的比例定。前襟收圆角、往外斜的那几行，侧面和后背的列不跟着挪，缝线才直。"""
        q = section(st, z)
        n = int(np.argmax(q[:, 0]))
        return arc(q)[n + int(np.argmax(q[n:, 0] < kk * q[:, 0].max()))]
    for i, z in enumerate(g.z):
        q = cut(z)
        L = arc(q)
        hold = min(flank(z), L[-1] - 1.5)
        u = np.where(top <= uf, top / uf * hold, hold + (top - uf) / (1 - uf) * (L[-1] - hold))
        X[G[i]] = np.stack([np.interp(u, L, q[:, k]) for k in range(3)], -1)
        if i < LOW - 1:
            pin(G[i], X[G[i]], .8 if i else 60)
    hard = 200
    # 前襟边：下面跟着截面，翻折线贴着胸口往上，绕到脖子侧面
    zz = np.array([z1, *[q[0] for q in st.edge + st.roll if q[0] > z1 + 1 and q[0] < 131.5]])
    e = np.stack([edge_x(st, zz), front_y(st, edge_x(st, zz), zz), zz], 1)
    x = float(edge_x(st, 133.4))
    lay(G[LOW:, J], np.concatenate([e, [[x, -5.0, 133.4], [max(x, 7.3) + .25, -1.4, 136.0]], NECK[:1]]), hard)
    lay(G[TOP, NK::-1], NECK, hard)
    tip = np.array([[st.tip[0], 2.3, st.tip[1] - .5]])
    lay(G[TOP, NK:JB + 1], np.concatenate([SHOULDER * [1, 1, 1], tip]) if st.tip[0] > 15.4 else np.concatenate([SHOULDER[:-1], tip]), hard, 1.15)
    lay(G[LOW:, JF], np.concatenate([c[kf][None], HOLE_F, tip]), hard)
    lay(G[LOW:, JB], np.concatenate([c[kb][None], HOLE_B, tip]), hard)
    lay(G[LOW, JB:JF + 1], [c[kb], [c[:, 0].max() - .3, 2.0, z1 - .6], c[kf]], hard)
    spine = np.array([[0, float(front_back(st, z)), z] for z in (z1, 120, 124.5)] + [[0, 11.7, 130], [0, 10.9, 134.2], [0, 10.8, 137.8]])
    lay(G[LOW:, 0], spine, 20)

    def coons(E):
        a, b = E.shape[:2]
        u, v = np.linspace(0, 1, b)[None, :, None], np.linspace(0, 1, a)[:, None, None]
        P = E[:, :1] * (1 - u) + E[:, -1:] * u + E[:1] * (1 - v) + E[-1:] * v
        return P - (E[0, 0] * (1 - u) * (1 - v) + E[0, -1] * u * (1 - v) + E[-1, 0] * (1 - u) * v + E[-1, -1] * u * v)
    P = coons(X[G[LOW:, :JB + 1]])
    y = RectBivariateSpline(BLADE[:, 0], C.BLADE_X, BLADE[:, 1:], kx=3, ky=3).ev(P[..., 2], P[..., 0])
    P[..., 1] = y
    for i in range(1, UP - 2):
        pin(G[LOW + i, 1:JB - 2], P[i, 1:JB - 2], 1.2)
    P = coons(X[G[LOW:, JF:]])
    k = step(P[..., 0], 13.2, 10.5) * step(P[..., 2], 131.5, 128)
    P[..., 1] = front_y(st, P[..., 0], P[..., 2]) * k + P[..., 1] * (1 - k)
    for i in range(1, UP - 1):
        pin(G[LOW + i, JF + 2:J], P[i, 2:-1], 1.2)
    # 袖子
    rel = X[R[0]] - C.ARM0
    s0 = rel[:, 0] * np.cos(C.A0) - rel[:, 2] * np.sin(C.A0)
    rad = table(st.arm)
    g.ring_t = np.tile(s0, (RINGS + 1, 1))
    for k in range(1, RINGS + 1):
        s = s0 + (st.cuff - s0) * k / RINGS
        if st.cuff_kind == "rib":                          # 罗纹口上下各要一圈
            tail = {RINGS: st.cuff, RINGS - 1: 40.0, RINGS - 2: 38.0, RINGS - 3: 37.0, RINGS - 4: 35.6}
            s = np.full(M, tail[k]) if k in tail else s0 + (34.0 - s0) * k / (RINGS - 5)
        g.ring_t[k] = s
        q = C.ring(g.phi, s, [rad(s)[..., n] for n in range(4)])
        pin(R[k], q, hard if k == RINGS else 6 if k > RINGS - 5 and st.cuff_kind == "rib" else np.clip((k - .6) / 5, 0, 1) ** 2 * 1.2)
    g.ring_s = g.ring_t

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
    for s in range(SHO + 1):
        tri.append((G[TOP - 1, NK + s], G[TOP, NK + s], G[TOP - 1, JF + SHO - s], 1.))
    for k in range(1, RINGS + 1):
        line(R[k], True)
    for m in range(M):
        line(R[:, m])
        if m >= SIDE:                                      # 过袖窿：肩头连得顺，腋下折着
            up = m - SIDE if m <= SIDE + UP else M - m
            a = G[min(LOW + up, TOP), JF + 1 if m <= SIDE + UP else JB - 1]
            tri.append((a, R[0, m], R[1, m], float(np.clip((X[R[0, m], 2] - 117) / 12, 0, .8))))
    X = C.fair(g.n, tri, pins)
    X[G[:, 0], 0] = 0
    return g, X


def front_back(st, z):
    _, _, b, y0 = table(st.cut)(z)
    return y0 + b


# ---- 折痕 ----------------------------------------------------------------------------------------------
class Cloth:
    """底形的密采样：折痕表里的坐标落到曲面上；cling 让任何一点贴到衣身外面多高。"""

    def __init__(self, g, X, N, k=4):
        q = np.array(g.F)
        t = (np.arange(k) + .5) / k
        a, b = [c.ravel() for c in np.meshgrid(t, t, indexing="ij")]
        w = np.stack([(1 - a) * (1 - b), a * (1 - b), a * b, (1 - a) * b])
        mix = lambda A: np.einsum("wk,nw...->nk...", w, A[q]).reshape(-1, *A.shape[1:])
        P, Nn = mix(X), unit(mix(N))
        m0 = np.divmod(np.arange(len(q) - g.nb), M)[1]
        nb = g.nb * k * k
        s = np.zeros(g.n)
        s[g.slv] = g.ring_t
        phi = (g.phi[m0][:, None] - 360 / M * b[None]).ravel()
        self.at = {"s": (np.tile(np.arange(nb, len(P)), 3), cKDTree(np.concatenate([np.stack([(phi + o) * .115, mix(s)[nb:]], 1) for o in (-360, 0, 360)])))}
        self.P, self.N = [np.concatenate([v, v * [-1, 1, 1]]) for v in (P, Nn)]
        self.body = np.tile(np.arange(len(P)) < nb, 2)
        for c, y in (("f", -1), ("k", 1)):
            i = np.nonzero(self.body & (self.N[:, 1] * y > .1))[0]
            self.at[c] = i, cKDTree(self.P[i] * [1, .1, 1])
        i = np.nonzero(self.body)[0]
        self.skin = self.P[i], self.N[i], cKDTree(self.P[i])

    def lift(self, f):
        q, c = np.array(f.nodes, float), f.chart
        k = [.115, 1] if c == "s" else [1, 1]
        n = max(int(arc(q[:, :2] * k)[-1] / .2), 12)
        p, e = curve(q[:, :2] * k, n, q[:, 2:])
        if c != "s":
            p = np.stack([p[:, 0], np.full(n, -1.6 if c == "f" else 1.6), p[:, 1]], 1)
        ids, tree = self.at[c]
        d, i = tree.query(p, 12)
        w = 1 / (d ** 2 + .05)
        w = (w / w.sum(1, keepdims=True))[..., None]
        P, N = (self.P[ids[i]] * w).sum(1), (self.N[ids[i]] * w).sum(1)
        for _ in range(min(24, n // 2)):
            for v in (P, N):
                v[1:-1] = (v[:-2] + v[1:-1] * 2 + v[2:]) / 4
        N, T = unit(N), unit(np.gradient(P, axis=0))
        return P, N, T, unit(np.cross(N, T)) * (f.hard or 1), e

    def cling(self, p, h, rounds=3):
        """返回 (离衣身 h 的点, 那儿的法线)。"""
        P, N, tree = self.skin
        p = np.asarray(p, float)
        q, h = p.reshape(-1, 3).copy(), np.broadcast_to(h, p.shape[:-1]).reshape(-1, 1)
        for _ in range(rounds):
            d, i = tree.query(q, 10)
            w = 1 / (d ** 2 + .12)
            w = (w / w.sum(1, keepdims=True))[..., None]
            n = unit((N[i] * w).sum(1))
            q += n * (h - ((q - (P[i] * w).sum(1)) * n).sum(1, keepdims=True))
        return q.reshape(p.shape), n.reshape(p.shape)


def press(g, X, N, lines, folds):
    """折痕让底形往里陷多少；谷不能比网格窄。边上不动。"""
    h, G, R = np.zeros(len(X)), g.body, g.slv
    body = np.zeros(len(X), bool)
    body[G[G >= 0]] = True
    arm = ~body
    arm[R[0]] = True
    for line, f in zip(lines, folds):
        ids = np.nonzero(arm if f.chart == "s" else body)[0]
        ok, d, q = C.across(line, X[ids], N[ids])
        np.add.at(h, ids[ok], q[:, 2] * bell(d, np.maximum(np.where(d > 0, q[:, 0], q[:, 1]) * 1.3, 1.7)))
    rim = X[R[0]]
    k = 1 - step(rim[:, 2], 119, 127)
    d, i = cKDTree(rim).query(X)
    h += .22 * k[i] * bell(d, np.where(arm, 2.0, .9))
    k = np.ones(len(X))
    k[G[G[:, J] >= 0, J]] = 0
    k[G[G[:, J - 1] >= 0, J - 1]] *= .5
    k[G[g.top, :NK + 1]] = 0
    k[R[RINGS]] = .3
    return h * k


def apart(g, X, gap=.25):
    """垂手时袖子内侧让到衣身外面；腋下几厘米本来就叠着，不推。"""
    G, R = g.body, g.slv
    f = np.array([q for q in g.F[:g.nb] if X[q][:, 0].min() > 8 and X[q][:, 2].max() < 123])
    t = (np.arange(4) + .5) / 4
    a, b = [c.ravel() for c in np.meshgrid(t, t, indexing="ij")]
    w = np.stack([(1 - a) * (1 - b), a * (1 - b), a * b, (1 - a) * b])
    N = vnormals(X, g.F[:g.nb])
    P, N = [np.einsum("wk,nwd->nkd", w, A[f]).reshape(-1, 3) for A in (X, N)]
    N, X, tree = unit(N), X.copy(), cKDTree(P)
    far = step(X[R[1:], 2], 113.5, 108.5)
    inner = np.abs((g.phi + 180) % 360 - 180) > 60
    for _ in range(6):
        d, i = tree.query(X[R[1:]])
        s = ((X[R[1:]] - P[i]) * N[i]).sum(-1)
        push = (np.clip(gap - s, 0, 3) * far * (d < 3) * inner)[..., None] * N[i]
        for _ in range(2):
            p = np.concatenate([0 * push[:1], push, push[-1:]])
            push = np.where(np.abs(push).sum(-1, keepdims=True) > 0, push, (p[:-2] + p[2:] + np.roll(push, 1, 1) + np.roll(push, -1, 1)) / 4)
        X[R[1:]] += push
    return X


def shading(g, X0, X1, relief=.28):
    """打光的法线：大形看底形，折痕只露一点，交界才干净。前襟往正前方扳，影子留在侧面。"""
    G, R = g.body, g.slv
    out = []
    for F in (g.F[:g.nb], g.F[g.nb:]):
        n, A = unit(vnormals(X0, F) * (1 - relief) + vnormals(X1, F) * relief), C.links(F, g.n)
        for _ in range(6):
            n = unit(n + A @ n)
        out.append(n)
    body, arm = out
    body[G[:, 0], 0] = 0
    turn = 1 - .5 * step(np.arange(J + 1), JF, JF + 5)
    for j in range(JF, J + 1):
        i = G[G[:, j] >= 0, j]
        body[i, 0] *= 1 - (1 - turn[j]) * step(X0[i, 2], 134, 128)
    body = unit(body)
    a = np.abs((g.phi + 180) % 360 - 180)
    arm[R[1:], 0] -= .16 * step(a, 98, 126) * step(a, 175, 140)
    w = step(X0[R[0], 2], 117, 127)[:, None]
    both = body[R[0]] + arm[R[0]]
    p, q = body[R[0]] * (1 - w) + both / 2 * w, arm[R[0]] * (1 - w) + both / 2 * w
    n = arm
    n[G[G >= 0]] = body[G[G >= 0]]
    n[R[0]] = p
    return unit(n), unit(q)


# ---- 外壳 ----------------------------------------------------------------------------------------------
class Net(C.Net):
    """a 是跟着上臂走几成，s 是沿手臂多远（权重只靠这两个数和位置）。"""

    def __init__(self, P, N, a, s):
        super().__init__(P, N)
        self.a, self.s = [np.asarray(a, float)], [np.asarray(s, float)]

    def add(self, P, a, N, s=0.):
        P = np.asarray(P, float)
        shape = P.shape[:-1]
        ids = np.arange(self.n, self.n + int(np.prod(shape))).reshape(shape)
        self.P.append(P.reshape(-1, 3)), self.N.append(np.broadcast_to(N, P.shape).reshape(-1, 3))
        for q, v in ((self.a, a), (self.s, s)):
            q.append(np.broadcast_to(np.asarray(v, float), shape).ravel())
        self.n += ids.size
        return ids

    def done(self):
        return [np.concatenate(q) for q in (self.P, self.N, self.a, self.s)]


def patterns(g, X, net):
    """后片、前片、袖片的纸样（厘米），贴图上的条纹才一样宽。"""
    G, R, js = g.body, g.slv, JB + SEW
    col = arc(X[G[4]])
    for name, take in (("back", lambda j: j < js), ("front", lambda j: j >= js)):
        F = [f for f, (_, j) in zip(g.F, g.ij) if take(j)]
        ids, inv = np.unique(np.array(F), return_inverse=True)
        at = {}
        for i in range(g.top + 1):
            for j in range(J + 1):
                if G[i, j] >= 0 and (j <= js if name == "back" else j >= js):
                    at.setdefault(int(G[i, j]), (i, j))
        init = np.array([[(0 if name == "back" else col[js]) - col[at[int(k)][1]], X[k, 2]] for k in ids])
        find = {int(k): n for n, k in enumerate(ids)}
        U = C.flatten(X[ids], inv.reshape(-1, 4).tolist(), init, [find[int(k)] for k in G[:, 0]] if name == "back" else ())
        if name == "front":
            a, b = U[find[int(G[2, js])]], U[find[int(G[g.low, js])]]
            t = np.arctan2(b[0] - a[0], b[1] - a[1])
            U = (U - a) @ np.array([[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]])
        net.lay(name, ids, U[:, 0], U[:, 1])
    m = (np.arange(M + 1) + SEW) % M
    n = M + 1
    F = [[k * n + t, (k + 1) * n + t, (k + 1) * n + t + 1, k * n + t + 1] for k in range(RINGS) for t in range(M)]
    a = arc(np.concatenate([X[R[12]], X[R[12, :1]]]))
    s = np.concatenate([g.ring_s, g.ring_s[:, :1]], 1)[:, np.r_[m[:-1], m[0]]]
    U = C.flatten(X[R[:, m]].reshape(-1, 3), F, np.stack([np.broadcast_to(a, s.shape), -s], -1).reshape(-1, 2)).reshape(RINGS + 1, n, 2)
    net.lay("sleeve", R[:, m[:-1]], U[:, :-1, 0], U[:, :-1, 1])
    net.wrap["sleeve"] = {int(i): U[k, -1] for k, i in enumerate(R[:, SEW])}


def rim_of(g, net, st, X, N):
    """衣身的边（下摆、前襟、翻折线、后领）翻边到里子。返回里沿的点号、边上每点朝布外的方向。"""
    G = g.body
    L0 = np.concatenate([G[0], G[1:, J], G[g.top, NK - 1::-1]])
    P, n = net.P[0][L0], N[L0]
    T = np.gradient(P, axis=0)
    out = np.cross(n, T)
    out = unit(out - n * (out * n).sum(-1, keepdims=True))
    c = np.zeros((len(L0), 3))
    c[J] = unit(np.array([-.7, 0, -.7]) - n[J] * (np.array([-.7, 0, -.7]) @ n[J]))
    out[J] = c[J]
    for k in (0, -1):                                          # 后中两边要焊得上
        out[k, 0] = 0
    out = unit(out)
    a = net.a[0][L0]
    L1 = net.add(P + out * .16 - n * st.thick * .5, a, unit(out + n * .15))
    L2 = net.add(P - n * st.thick, a, -n)
    s = arc(P)
    net.strip(L1, L0, "rim"), net.strip(L2, L1, "rim")
    for q, b in ((L0, 0), (L1, .3), (L2, .6)):
        net.lay("rim", q, s, b)
    return L0, L2, out


def lining(g, net, st, X, N, sink, L2):
    """里子：疏一半的网，折痕深的地方多让一点。肩头、袖窿里面看不见，不做。"""
    G, LOW, TOP = g.body, g.low, g.top
    # 下摆在腿上、胯上弯得厉害，里子疏了会从弯处顶出来：排密、多让开一点；扣着的长外套只做底下一截，再往上看不见
    rows = sorted({0, *range(2, LOW, 2), LOW, LOW + 3, LOW + 6, LOW + 9, TOP})
    cols = [0, 2, NK, NK + 3, NK + 6, JB, JB + 2, JB + SEW, JF - 2, JF, JF + 3, JF + 6, J]
    I = -np.ones((len(rows), len(cols)), int)
    where = np.zeros(I.shape + (3,))
    for a, i in enumerate(rows):
        for b, j in enumerate(cols):
            if G[i, j] < 0:
                continue
            q = G[max(i - 2, 0):i + 3, max(j - 1, 0):j + 2]
            p, n = X[G[i, j]], N[G[i, j]]
            d = st.thick + .05 + max(0, sink[q[q >= 0]].max()) + .35 * (step(p[2], 96, 86) if st.long else step(p[2], 106, 100))
            I[a, b] = net.add((p - n * d)[None], net.a[0][G[i, j]], -n)[0]
            where[a, b] = p
    sew = cols.index(JB + SEW)
    for a in range(len(rows) - 1):
        for b in range(len(cols) - 1):
            q = [I[a, b], I[a, b + 1], I[a + 1, b + 1], I[a + 1, b]]
            if min(q) < 0 or (rows[a] >= LOW and JB <= cols[b] < JF):
                continue
            # 扣着的长下摆两片前襟叠着，腿一弯里子会翻到外层前面，叠着的那截不做
            if st.long and st.closed and rows[a] < LOW and (rows[a] > 5 or where[a:a + 2, b:b + 2, 0].min() < 7):
                continue
            if step(where[a:a + 2, b:b + 2, 0], 8.5, 10).min() > .5 and where[a:a + 2, b:b + 2, 2].min() > 114:
                continue
            net.face(q, "in_back" if b < sew else "in_front")
    for a, i in enumerate(rows):
        for b, j in enumerate(cols):
            for name, ok in (("back", b <= sew), ("front", b >= sew)):
                if ok and I[a, b] >= 0:
                    net.lay("in_" + name, [I[a, b]], *net.uv[name][int(G[i, j])])
    cn = cols.index(NK)
    net.zip(I[0], L2[:J + 1], cols, np.arange(J + 1), "in_rim")
    chain = np.concatenate([I[:, -1], I[-1, cn - 1::-1]])
    tc = np.concatenate([[J + i for i in rows], [J + TOP + NK - j for j in cols[cn - 1::-1]]])
    net.zip(chain, L2[J:], tc, np.arange(J, len(L2)), "in_rim")
    s = arc(net.P[0][np.concatenate([G[0], G[1:, J], G[TOP, NK - 1::-1]])])
    net.lay("in_rim", L2, s, 0)
    net.lay("in_rim", I[0], s[cols], .6), net.lay("in_rim", chain, s[tc], .6)


def cuffs(g, net, st, P):
    """袖口翻边，里面做进去几厘米。"""
    R, rad = g.slv, table(st.arm)
    end = np.array([np.cos(C.A1), 0, -np.sin(C.A1)])
    ring = lambda s, dr: C.ring(g.phi, np.full(M, s), [rad(s)[n] + dr for n in range(4)])
    N = unit(ring(st.cuff, .5) - ring(st.cuff, 0))
    d = P[R[RINGS]] - ring(st.cuff, 0)
    prev, b, w = R[RINGS], 0, arc(np.concatenate([P[R[RINGS]], P[R[RINGS, :1]]]))
    cut = (np.arange(M) - SEW) % M
    net.lay("cuff_in", prev, w[cut], 0, w[-1])
    for s, dr, n, y in ((st.cuff + .16, -.2, unit(end + N * .2), .3), (st.cuff, -st.thick, -N, .6), (st.cuff - 3.6, -st.thick - .15, -N, 3.8)):
        r = net.add(ring(s, dr) + d, 1., n, s)
        net.strip(prev, r, "cuff_in", True)
        net.lay("cuff_in", r, w[cut], y, w[-1])
        prev = r


def slab(net, G, N, uv, name, a, deep=.42, borders=(1, 1, 1, 1), lip=.12, flat=False):
    """贴在衣身外面的厚片：外面一层，四周的边圆一下再插进底下的布里；flat 是小金属片，边只缓缓斜下去一圈。G (m,n,3)，di × dj 朝外。"""
    m, n = G.shape[:2]
    a = np.broadcast_to(np.asarray(a, float), (m, n))
    ids = net.add(G, a, N)
    for i in range(m - 1):
        net.strip(ids[i], ids[i + 1], name)
    net.lay(name, ids, uv[..., 0], uv[..., 1])
    # 四条边连成一圈走，转角处才没有缝
    loop = [(0, j) for j in range(n)] + [(i, n - 1) for i in range(1, m)] + [(m - 1, j) for j in range(n - 2, -1, -1)] + [(i, 0) for i in range(m - 2, 0, -1)]
    di, dj = np.gradient(G, axis=0), np.gradient(G, axis=1)
    side = lambda i, j: [k for k, ok in enumerate((i == 0, i == m - 1, j == 0, j == n - 1)) if ok]
    way = lambda i, j, k: unit((-di if k == 0 else di if k == 1 else -dj if k == 2 else dj)[i, j])
    O = np.array([unit(sum(way(i, j, k) for k in side(i, j))) for i, j in loop])
    Q, K, A, U = [np.array([q[i, j] for i, j in loop]) for q in (G, N, a, uv)]
    shared = [frozenset(side(*p)) & frozenset(side(*q)) for p, q in zip(loop, loop[1:] + loop[:1])]
    on = [any(borders[k] for k in s) for s in shared]
    for k, o in enumerate(loop):                               # 半边收口、半边不收的角，往外的方向只按收口的那边算，另一半镜像过来才对得上
        s = side(*o)
        if len(s) == 2 and sum(bool(borders[x]) for x in s) == 1:
            O[k] = way(*o, next(x for x in s if borders[x]))
    O = unit(O - K * (O * K).sum(-1, keepdims=True))
    if not borders[0]:                                         # 后中那一行两半对接，不许离开中线
        mid = [i == 0 for i, _ in loop]
        O[mid, 0] = 0
        O[mid] = unit(O[mid])
    e1 = net.add(Q + O * lip - K * (.12 if flat else deep * .35), A, unit(O + K * (1.6 if flat else .35)))
    e2 = net.add(Q + O * lip * .6 - K * deep, A, unit(O))
    outward = lambda U, d: U + np.stack([(O * unit(dj[tuple(zip(*loop))])).sum(-1), (O * unit(di[tuple(zip(*loop))])).sum(-1)], -1) * d
    e0 = np.array([ids[i, j] for i, j in loop])
    net.lay(name, e1, *outward(U, .2).T), net.lay(name, e2, *outward(U, .4).T)
    n = len(loop)
    use = np.zeros(n, bool)
    for t in range(n):
        if on[t]:
            u = (t + 1) % n
            net.face([e0[t], e0[u], e1[u], e1[t]], name)
            if not flat:
                net.face([e1[t], e1[u], e2[u], e2[t]], name)
            use[[t, u]] = True
    return ids


def spread_of(net, g, P):
    """片上的点跟着上臂走几成：看它底下那块衣身。"""
    G = g.body
    ids = np.unique(G[G >= 0])
    d, i = cKDTree(net.P[0][ids]).query(np.asarray(P).reshape(-1, 3), 4)
    w = 1 / (d + .3) ** 2
    return ((net.a[0][ids][i] * w).sum(1) / w.sum(1)).reshape(np.shape(P)[:-1])


def lapels(st, g, net, cloth, X, N, rim, out, under):
    """驳头和领子。每行从翻折线里面绕上来，圆圆地翻过去，再贴着衣身躺下。"""
    G = g.body
    ids = np.concatenate([G[:, J], G[g.top, NK - 1::-1]])
    o = out[J:]
    Q = curve(np.concatenate([X[ids], o, N[ids]], 1), 900)
    P, O, Nn = Q[:, :3], unit(Q[:, 3:6]), unit(Q[:, 6:])
    P[-1, 0] = O[-1, 0] = Nn[-1, 0] = 0
    s = arc(P)
    zb = st.edge[-1][0]
    front = np.arange(len(P)) < np.argmax(P[:, 2] > 136.5)
    kb, kg = [int(np.argmin(np.where(front, np.abs(P[:, 2] - z), 99))) for z in (zb, st.gorge)]
    xz = lambda q: np.array([q[0], front_y(st, q[0], q[1]), q[1]])
    T, B, Rg = xz(st.peak), P[kb], P[kg]
    Nt = Rg + (T - Rg) * st.notch
    Cp = xz(st.collar)
    # 驳头外边：起点到尖，中间往外鼓
    k = np.linspace(0, 1, 60)[:, None]
    d = unit(T - B)
    side = unit(np.cross([0, 1., 0], d))
    side *= np.sign(side[0]) or 1
    rail = B + (T - B) * k + side * st.belly * 4 * k * (1 - k) * (.55 + .45 * k)
    t0 = np.array([.10, .30, .55, .80, 1.])
    wrap = lambda p, o, n, h: np.stack([p - n * (st.thick + .06) - o * .02, p + o * .30 - n * .12, p + n * (h * .85) - o * .10], 1)

    def leaf(kk, E, rows, name, borders, high, lo=None):
        """E(u, t) 给每行各点大致在哪；high(t) 是离衣身多高。"""
        p, oo, n = P[kk], O[kk], Nn[kk]
        body = np.stack([E(i) for i in range(rows)])
        h = np.broadcast_to(high, body.shape[:2]).copy()
        if under:                                              # 压在底下的那片：过了中线就贴着衣身，不能从外面那片顶出来
            h *= .25 + .75 * step(body[..., 0], -.6, 1.2)
        if name == "lapel":                                    # 翻折起点那儿薄薄地贴着，侧面看前胸才不会冒出一级台阶
            h *= (.45 + .55 * step(np.arange(rows)[::-1], 0, 3.5))[:, None]
        q, m = cloth.cling(body, h)
        w = wrap(p, oo, n, h[:, :1])
        if name == "collar":                                  # 串口那行和驳头错开一丝，两片的边才不会叠在同一条线上
            w = w + np.array([-.03, .03, 0])[:, None] * oo[:, None]
        V = np.concatenate([w, q], 1)
        K = np.concatenate([np.stack([-n, oo, unit(n + oo * .5)], 1), m], 1)
        if name == "collar":
            V[0, :, 0], K[0, :, 0] = 0, 0
        push = cover(st, V, under)
        V[..., 1] += push
        own = vnormals(V.reshape(-1, 3), [[i * V.shape[1] + j, (i + 1) * V.shape[1] + j, (i + 1) * V.shape[1] + j + 1, i * V.shape[1] + j + 1] for i in range(rows - 1) for j in range(V.shape[1] - 1)]).reshape(V.shape)
        own *= np.sign((own * K).sum(-1, keepdims=True).mean())
        K = unit(K * .55 + own * .45)
        if name == "collar":
            K[0, :, 0] = 0
        K = unit(K * [.75, 1, 1])
        across = np.concatenate([np.zeros((rows, 1)), np.cumsum(np.linalg.norm(np.diff(V, axis=1), axis=-1), 1)], 1)
        uv = np.stack([across, np.broadcast_to(-s[kk][:, None], across.shape)], -1)
        return slab(net, V, K, uv, name, spread_of(net, g, V), borders=borders)
    corner = lambda q: np.stack([q[0] + (q[1] - q[0]) * k for k in (.15, .55, 1)] + [q[1] + (q[2] - q[1]) * k for k in (.5, 1)])      # 串口那行有一列正好落在缺口上
    n = 9
    u = 1 - np.linspace(0, 1, n) ** 1.1
    kk = np.round(kb + (kg - kb) * u).astype(int)

    def E(i):
        if i == 0:
            return corner([Rg, Nt, T])
        e = np.stack([np.interp(u[i], k[:, 0], rail[:, c]) for c in range(3)])
        e = P[kk[i]] + unit(e - P[kk[i]]) * max(np.linalg.norm(e - P[kk[i]]), .55) if np.linalg.norm(e - P[kk[i]]) > 1e-6 else P[kk[i]] + side * .55
        return P[kk[i]] + (e - P[kk[i]]) * t0[:, None]
    leaf(kk, E, n, "lapel", (1, 1, 0, 1), np.array([.62, .62, .50, .42, .42]))
    # 领子：后中到串口
    n = 11
    w = st.wide
    E3 = curve(np.array([[0, 12.0 + w * .3, st.fall], [4.0 + w * .2, 11.4 + w * .3, st.fall + .1], [7.5 + w * .6, 8.8 + w * .3, st.fall + .7], [9.4 + w, 4.0, st.fall + 1.3], [9.7 + w, -.8, st.fall + .5], Cp]), 300)
    kk = np.round(np.linspace(len(P) - 1, kg, n)).astype(int)
    edge = along(E3, np.linspace(0, 1, n) ** .95)
    gor = np.array([Rg, Nt, Cp])

    def E(i):
        if i == n - 1:
            return corner(gor)
        return P[kk[i]] + (edge[i] - P[kk[i]]) * t0[:, None]
    leaf(kk, E, n, "collar", (0, 1, 0, 1), np.array([.66, .74, .66, .56, .50]))
    g.leaf = dict(rail=rail, gorge=np.array([Rg, T]), collar=np.concatenate([gor[1:], E3[::-1]]), roll=P[kb:])


def cover(st, P, under):
    """压在底下的那片前襟往里让多少（y 往后）。"""
    if not under:
        return np.zeros(P.shape[:-1])
    x, z = P[..., 0], P[..., 2]
    hide = 1 - step(x + np.minimum(edge_x(st, z), 3), 0, 1.6)
    return (st.thick + .28) * hide * (P[..., 1] < 0) * step(z, 137, 133)


# ---- 口袋、扣子、肩章、腰带 --------------------------------------------------------------------------------
@dataclass(frozen=True)
class Patch:
    """前面的一块：中心 (x, z)、宽高、往外侧斜多少度、圆角、厚、哪边（0 两边，1 左，-1 右）、画法（flap 袋盖 / bag 贴袋 / welt 袋唇 / yoke 挡布）、中间要不要扣子。"""
    x: float
    z: float
    w: float
    h: float
    tilt: float = 0.
    r: float = .8
    lift: float = .35
    side: int = 0
    kind: str = "flap"
    knob: float = 0.
    point: float = 0.                   # 下边中间尖下去多少


def patches(st, g, net, cloth, side, under):
    for n, p in enumerate(st.pockets):
        if p.side and p.side != side:
            continue
        nu, nv = (6 if p.w > 4 else 3), (5 if p.h > 6 else 3)
        u = np.concatenate([[0], np.linspace(.04 if p.w > 4 else .2, .96 if p.w > 4 else .8, nu - 1), [1]]) * p.w - p.w / 2
        v = p.h / 2 - np.concatenate([[0], np.linspace(.08 if p.h > 6 else .2, .92 if p.h > 6 else .8, nv - 1), [1]]) * p.h
        U, V = np.meshgrid(u, v)
        a, b = U.copy(), V.copy()
        for sx in (-1, 1):                                     # 下面两个角摊圆
            x, y = (U * sx - (p.w / 2 - p.r)), -(V + p.h / 2 - p.r)
            k = (x > 0) & (y > 0)
            q = np.maximum(x, y) / np.maximum(np.hypot(x, y), 1e-9)
            a, b = np.where(k, sx * (p.w / 2 - p.r + x * q), a), np.where(k, -(p.h / 2 - p.r) - y * q, b)
        b -= p.point * (1 - np.abs(U) / (p.w / 2)) * (.5 - V / p.h)
        t = np.radians(p.tilt)
        X_, Z_ = p.x + a * np.cos(t) + b * np.sin(t), p.z - a * np.sin(t) + b * np.cos(t)
        # 横向按弧长量：靠侧面的口袋顺着身体转过去
        P0 = np.stack([wrap_x(st, X_, Z_), 0 * X_, Z_], -1)
        P0[..., 1] = front_y(st, P0[..., 0], Z_)
        lift = np.full(U.shape, p.lift)
        if p.kind == "bag":                                    # 贴袋口微微张开
            lift += (.35 if p.h > 10 else .12) * (1 - (2 * U / p.w) ** 2) * step(V, p.h * .1, p.h / 2)
        G, N = cloth.cling(P0, lift)
        N = unit(N * [.7, 1, 1])
        G[..., 1] += cover(st, G, under)
        slab(net, G, N, np.stack([U + p.w / 2, V + p.h / 2], -1), f"patch{n}", spread_of(net, g, G), deep=p.lift + .12, lip=.08)
        if p.knob:
            i = nv - 1
            c, m = cloth.cling(P0[i, nu // 2][None], p.lift)
            knob(net, c[0], m[0], p.knob, spread_of(net, g, c)[0], st)


def wrap_x(st, a, z):
    """离前中的弧长 -> x。"""
    a, z = np.broadcast_arrays(np.asarray(a, float), np.asarray(z, float))
    out = np.empty(a.shape)
    for i, (q, h) in enumerate(zip(a.ravel(), z.ravel())):
        x = np.linspace(0, table(st.cut)(h)[0] * .999, 200)
        L = arc(np.stack([x, front_y(st, x, h)], 1))
        out.ravel()[i] = np.interp(abs(q), L, x) * (np.sign(q) or 1)
    return out


KNOB = np.array([[1.12, -.12], [.86, .06], [.72, .14], [.50, .08]])       # 侧面：半径、高（按扣子半径的倍数）。侧壁缓缓地斜，法线离正前方不到 35 度：组装器剪藏面时，侧着看得见领子、袋盖、腰带的件会被当成压在底下


def knob(net, c, N, r, a, st, n=8, s=0.):
    """一颗扣子：外圈鼓、中间凹。"""
    up = unit(np.array([0, 0, 1.]) - N * N[2])
    lat = np.cross(up, N)
    th = np.arange(n) * 2 * np.pi / n
    d = np.cos(th)[:, None] * lat + np.sin(th)[:, None] * up
    name = "gold" if st.metal else "button"
    dome = [(1.15, -.10), (.85, .08), (.55, .20), (.25, .26)] if st.metal else KNOB
    q = [net.add(c + d * r * x + N * r * h, a, unit(d * k + N * (1 - .6 * k)), s) for (x, h), k in zip(dome, (1, .8, .3, 0))]
    mid = net.add((c + N * r * (.28 if st.metal else .06))[None], a, N[None], s)
    for lo, hi in zip(q, q[1:]):
        net.strip(hi, lo, name, True)
    for k, (x, _) in zip(q, ((1.0, 0), (.86, 0), (.66, 0), (.46, 0))):
        net.lay(name, k, np.cos(th) * x * 1.1, np.sin(th) * x * 1.1)
    net.lay(name, mid, 0, 0)
    for i in range(n):
        net.face([mid[0], q[-1][i], q[-1][(i + 1) % n]], name)
    net.solid.append(np.concatenate([*q, mid]))


def buttons(st, g, net, cloth, side):
    if (side == st.top) != st.closed:                          # 扣着：露在外面那片；敞着：钉在里面那片
        return
    for x, z in st.buttons:
        c, n = cloth.cling(np.array([[x, front_y(st, x, z), z]]), .30)
        knob(net, c[0], unit(n[0] * [.75, 1, .75]), st.knob, spread_of(net, g, c)[0], st)


def epaulet(st, g, net, cloth):
    """肩襻：从袖窿缝往领子走，尖头一颗扣子。"""
    x = np.array([15.3, 14.0, 12.7, 11.4, 10.0, 9.2])
    w = np.array([2.3, 2.3, 2.3, 2.2, 1.7, .5])
    v = np.array([-1, -.7, 0, .7, 1.])
    line = SHOULDER[np.argsort(SHOULDER[:, 0])]
    P0 = np.stack([np.stack([np.full(5, a), 2.3 + v * b, np.interp(a, line[:, 0], line[:, 2]) - .25 * np.abs(v)], -1) for a, b in zip(x, w)])
    G, N = cloth.cling(P0, .42)
    uv = np.stack([v[None] * w[:, None] + 2.4, np.broadcast_to((15.3 - x)[:, None], G.shape[:2])], -1)
    slab(net, G[::-1], N[::-1], uv[::-1], "epaulet", spread_of(net, g, G[::-1]), deep=.5, lip=.08)
    c, n = cloth.cling(np.array([[11.2, 2.3, np.interp(11.2, line[:, 0], line[:, 2])]]), .64)
    knob(net, c[0], n[0], .8, spread_of(net, g, c)[0], replace(st, metal=True))


def pin(st, g, net, cloth):
    """领章：领子上一枚斜着的小金片。"""
    c = np.array([st.collar[0] - 1.9, st.collar[1] + 1.3])
    ax = unit(np.array([.35, 1.]))
    u, v = np.meshgrid([-.62, -.42, 0, .42, .62], [1.5, 1.2, 0, -1.2, -1.5])
    u = np.where(np.abs(v) > 1.3, u * .7, u)
    x, z = c[0] + ax[1] * u + ax[0] * v, c[1] - ax[0] * u + ax[1] * v
    G, N = cloth.cling(np.stack([x, front_y(st, x, z), z], -1), 1.02)
    slab(net, G, N, np.stack([u / 2.2, v / 2.2], -1) * .8, "gold", spread_of(net, g, G), lip=.2, flat=True)


def belt(st, g, net, cloth, side):
    """腰带：贴着束紧的腰绕一圈，前中一只方扣，带尾从扣子里穿出来垂着。"""
    S = []
    for h, d in ((106.1, -.15), (105.8, .45), (104, .62), (102.2, .45), (101.9, -.15)):
        q = section(st, h)
        k = 350 + int(np.argmin(np.abs(q[350:, 0])))
        p = along(q[:k + 1], np.linspace(1, 0, 18))
        t = np.gradient(p, axis=0)
        n = np.stack([t[:, 1], -t[:, 0], 0 * t[:, 0]], -1)
        n[[0, -1], 0] = 0
        p = p + unit(n) * d
        p[[0, -1], 0] = 0
        S.append((p, unit(n)))
    G, N = np.stack([q[0] for q in S]), np.stack([q[1] for q in S])
    ids = net.add(G, 0., unit(N + np.array([.5, .2, 0, -.2, -.5])[:, None, None] * [0, 0, 1]))
    for i in range(4):
        net.strip(ids[i], ids[i + 1], "belt")
    s = arc(G[2])
    net.lay("belt", ids, s[None], np.array([0, .5, 2, 3.5, 4])[:, None])
    if side != st.top:
        return
    P, N = cloth.cling(np.array([[0, front_y(st, 0, 104.), 104.]]), .98)
    c = P[0]
    frame = np.array([[-2.9, 2.9], [2.9, 2.9], [2.9, -2.9], [-2.9, -2.9]])
    ring = []
    for k, h in ((1.22, -.10), (1.0, .28), (.74, .28), (.60, .10)):
        ring.append(net.add(np.stack([c[0] + frame[:, 0] * k, 0 * frame[:, 0] + c[1] - h, c[2] + frame[:, 1] * k], -1), 0., unit(np.stack([frame[:, 0] * .2 * (1 if k == 1 else -1), 0 * frame[:, 0] - (1 if h > 0 else .2), frame[:, 1] * .2 * (1 if k == 1 else -1)], -1))))
    for a, b in zip(ring, ring[1:]):
        for i in range(4):
            j = (i + 1) % 4
            net.face([a[i], a[j], b[j], b[i]][::-1], "buckle")
    for r, k in zip(ring, (0, .3, .7, 1)):
        net.lay("buckle", r, np.array([0, 1, 2, 3.]), k)
    net.solid.append(np.concatenate(ring))
    # 带尾
    u, v = np.meshgrid([-1.9, -1.6, 0, 1.6, 1.9], np.linspace(0, 1, 5))
    L = 15.
    x = .1 + v * .5 + u * .97
    y = 104 - 1.2 * v - v * L * .92 + u * .24
    P0 = np.stack([x, front_y(st, x, y), y], -1)
    G, N = cloth.cling(P0, .62 + .5 * np.sin(np.pi * v))
    slab(net, G, N, np.stack([u + 2, -v * L], -1), "tail", 0., deep=.5, lip=.08)


# ---- 权重和飘动链 -----------------------------------------------------------------------------------------
HOLD = np.array([[115, .30, .55], [118.5, .40, .70], [121.5, .48, .74], [125, .58, .72], [128, .62, .68], [133, .60, .60]])
THIGH = (90., 71.)


def follow(g, X):
    """布跟着上臂走几成：衣身上离袖窿越远越少，袖子里几厘米就全跟。"""
    G, R = g.body, g.slv
    ids = np.unique(G[G >= 0])
    front = np.zeros(g.n, bool)
    front[G[:, JF:][G[:, JF:] >= 0]] = True
    rim = X[R[0]]
    e = np.where(np.sin(np.radians(g.phi)) > 0, *[np.interp(rim[:, 2], HOLD[:, 0], HOLD[:, k]) for k in (1, 2)])
    for _ in range(3):
        e = (np.roll(e, 1) + 2 * e + np.roll(e, -1)) / 4
    d, i = cKDTree(rim).query(X)
    low, top = np.clip((CROTCH_Z - X[:, 2]) / 6, 0, 1), step(rim[:, 2], 124, 131)
    far = np.where(front, 7, 9) * (1 - low) + 7 * low
    far = far * (1 - top[i]) + 9.5 * top[i]
    a = np.ones(g.n)
    a[ids] = (e[i] * np.clip(1 - d / far, 0, 1) ** 1.3 * step(X[:, 0], 0, 6))[ids]
    for m in range(M):
        L = arc(X[R[:, m]])
        a[R[:, m]] = 1 - (1 - e[m]) * np.exp(-L / (2.3 * (1 - top[m]) + 4.5 * top[m])) * (1 - step(L, 7 + 3 * top[m], 14 + 8 * top[m]))
    A = C.links(g.F, g.n)
    for _ in range(3):
        a = (a + A @ a) / 2
        a[G[:, 0]], a[R[RINGS - 5:]] = 0, 1
    return a


def weights(st, P, a, s):
    """身上的骨头 (点数, 骨数)，按 cardigan.BONES 的次序；长外套的下摆另有一份给飘动链。"""
    x, y, z = P.T
    W = np.zeros((len(P), len(C.BONES)))
    J3 = C.REF.joints
    up = np.stack([step(z, J3[k][2] * 100 - r, J3[k][2] * 100 + r) for k, r in (("Spine", 6), ("Spine1", 5), ("Spine2", 5))], -1)
    sh = up[:, 2] * step(x, 3.5, 11.0) * step(z, 119, 130)
    if st.long:
        leg = step(z, *THIGH) * (.60 + .25 * step(y, 4, -5))
        l = step(x, -4.5, 4.5)
    else:
        leg, l = .5 * step(z, 91, 76) * step(x, 1, 8), 1
    W[:, 0] = (1 - up[:, 0]) * (1 - leg)
    W[:, 8], W[:, 9] = (1 - up[:, 0]) * leg * l, (1 - up[:, 0]) * leg * (1 - l)
    W[:, 1], W[:, 2], W[:, 3], W[:, 4] = up[:, 0] - up[:, 1], up[:, 1] - up[:, 2], up[:, 2] - sh, sh
    W *= 1 - a[:, None]
    fo, ha = step(s, C.ELBOW - 5, C.ELBOW + 5), .35 * step(s, C.WRIST - 2, C.WRIST + 5)
    W[:, 5], W[:, 6], W[:, 7] = a * (1 - fo), a * (fo - ha), a * ha
    k = np.argsort(-W, axis=1)[:, 4:]
    np.put_along_axis(W, k, 0, axis=1)
    W[W < .01] = 0
    return W / W.sum(1, keepdims=True)


def chains(st, P):
    """长下摆的飘动链，每条两节：后面一条，前面敞着的左右各一条、扣着的一条。每个顶点最多跟三节链骨加一条腿，或者两节加两条腿，
    不超过四根：超了会被截断，前襟叠着的两层截得不一样，一迈步就互相顶穿。P 是整件的站姿位置。返回 [(名字, 点, {节: 权重})]。"""
    x, y, z = P.T
    z0, z1 = 84., st.hem
    t = step(z, 86, 70) * .92
    q, f = step(z, 69, 57), step(y, 4, -4)
    m = np.minimum(1 - f, 1 - q)                               # 前后、上下两个方向的混合合成三份
    part = {"b": (m, 1 - f - m), "f": (1 - q - m, 1 - np.maximum(1 - f, 1 - q))}
    out = []
    for n, sides in (("b", (("", 0),)), ("f", (("", 0),) if st.closed else (("_l", 1), ("_r", -1)))):
        for name, sx in sides:
            k = t * (1 if not sx else step(x * sx, -.5, .5))
            pt = [(sx * 9., float(front_y(st, sx * 9., v)) if n == "f" else float(front_back(st, v)), v) for v in np.linspace(z0, z1 + 1, 3)]
            out.append((f"hem_{n}{name}", pt, {i: w * k for i, w in enumerate(part[n])}))
    return out


# ---- 半件 ----------------------------------------------------------------------------------------------
def fold_of(st):
    return tuple(f for k in st.folds for f in FOLDS[k])


@lru_cache(8)
def form(st):
    """两边共用的底形。"""
    g, X = base(st)
    N = vnormals(X, g.F)
    N[g.body[:, 0], 0] = 0
    N = unit(N)
    cloth = Cloth(g, X, N)
    g.folds = fold_of(st)
    g.lines = [cloth.lift(f) for f in g.folds]
    g.X, g.N = X, N
    return g, X, N, cloth


@lru_cache(8)
def design(st, side=1):
    g, X, N, cloth = form(st)
    mirror = lambda f: replace(f, nodes=tuple((-n[0], *n[1:]) for n in f.nodes), hard=-f.hard) if f.chart == "k" else f
    both = [g.folds, tuple(mirror(f) for f in g.folds)][::side]
    h, h2 = [press(g, X, N, [cloth.lift(f) for f in q], q) for q in both]
    mid = g.body[:, 0]
    h[mid] = (h[mid] + h2[mid]) / 2
    sink = np.maximum(h, 0)
    sink[g.body[:, :3]] = np.maximum(h, h2)[g.body[:, :3]]
    X1 = X - N * h[:, None]
    X1[mid, 0] = 0
    under = st.closed and side != st.top
    push = cover(st, X1, under)
    push[g.slv[1:]] = 0
    Nx, cap = shading(g, X, X1)
    X1 = apart(g, X1)
    X1[:, 1] += push
    X0 = X.copy()
    X0[:, 1] += push
    s = np.zeros(g.n)
    s[g.slv] = g.ring_s
    net = Net(X1, Nx, follow(g, X), s)
    net.own = {("sleeve", int(i)): n for i, n in zip(g.slv[0], cap)}
    for k, f in enumerate(g.F):
        net.face(f, "sleeve" if k >= g.nb else "back" if g.ij[k][1] < JB + SEW else "front")
    patterns(g, X, net)
    _, L2, out = rim_of(g, net, st, X, N)
    lining(g, net, st, X0, N, sink, L2)
    cuffs(g, net, st, X1)
    lapels(st, g, net, cloth, X, N, L2, out, under)
    patches(st, g, net, cloth, side, under)
    buttons(st, g, net, cloth, side)
    if st.epaulet:
        epaulet(st, g, net, cloth)
    if st.pins:
        pin(st, g, net, cloth)
    if st.belt:
        belt(st, g, net, cloth, side)
    P, _, a, s = net.done()
    W = weights(st, P, a, s)
    for q in net.solid:
        W[q] = W[q].mean(0)
    return g, net, P, W


# ---- 图集 ----------------------------------------------------------------------------------------------
TEX = 1024
COARSE = {"in_back": .4, "in_front": .4, "cuff_in": .5, "rim": .5, "in_rim": .35, "button": 2.2, "gold": 2.2, "buckle": 1.2, "belt": .8}


@lru_cache(8)
def cells_of(st):
    box = {}
    for side in (1, -1):
        _, isl, uv, _ = C.split(design(st, side)[1])
        for k in dict.fromkeys(isl):
            q = uv[isl == k]
            lo, hi = q.min(0), q.max(0)
            if k in box:
                lo, hi = np.minimum(lo, box[k][0]), np.maximum(hi, box[k][1])
            box[k] = lo, hi
    if "back" in box:
        lo, hi = box["back"]
        box["back"] = lo, np.array([-lo[0], hi[1]])
    want = sorted(box, key=lambda k: -max((box[k][1] - box[k][0]) * COARSE.get(k, 1)))
    for dens in np.arange(20, 5, -.2):
        sky, cells = np.zeros(TEX, int), {}
        for k in want:
            f = dens * COARSE.get(k, 1)
            w, h = [int(np.ceil(v * f)) + 8 for v in box[k][1] - box[k][0]]
            best = None
            for turn in (0, 1):
                a, b = (h, w) if turn else (w, h)
                if a > TEX or b > TEX:
                    continue
                top = np.array([sky[i:i + a].max() for i in range(0, TEX - a + 1, 4)])
                i = int(np.argmin(top + np.arange(len(top)) * 1e-4))
                if top[i] + b <= TEX and (best is None or top[i] + b < best[0]):
                    best = top[i] + b, i * 4, int(top[i]), bool(turn), a, b
            if best is None:
                break
            _, x, y, turn, a, b = best
            sky[x:x + a] = y + b
            cells[k] = C.Cell(box[k][0], (w, h), f, x, y, turn)
        else:
            return cells
    raise ValueError("外衣的片塞不进一张图")


# ---- 对外 ----------------------------------------------------------------------------------------------
METAL = ("gold", "buckle")


def build(b=None, st=None):
    st = st or Style()
    cells = cells_of(st)
    V, N, U, F, K, W, S, kind = [], [], [], [], [], [], [], []
    for side in (1, -1):
        g, net, P, w = design(st, side)
        src, isl, uv, f = C.split(net)
        q = np.empty((len(src), 2))
        for k in dict.fromkeys(isl):
            i = isl == k
            q[i] = cells[k].px(uv[i] * ([-1, 1] if k == "back" and side < 0 else [1, 1]))
        n = net.done()[1][src]
        for i, (k, a) in enumerate(zip(isl, src)):
            n[i] = net.own.get((k, int(a)), n[i])
        T = C.unpose(P, w)[src]
        n = C.rest_normals(n, w[src])
        o = sum(len(x) for x in V)
        V.append(T * [side, 1, 1]), N.append(n * [side, 1, 1]), U.append(q), S.append(P[src] * [side, 1, 1])
        K.append(np.array([0. if k.startswith("in_") or k == "cuff_in" else 1. for k in isl]))
        W.append(w[src])
        kind += [2 if k in METAL else 1 if k == "button" else 0 for k in isl]
        F += [[int(i) + o for i in (c if side > 0 else c[::-1])] for c in f]
    n1 = len(V[0])
    V, N, U, K, S = [np.concatenate(v) for v in (V, N, U, K, S)]
    U = np.stack([U[:, 0] / TEX, 1 - U[:, 1] / TEX], -1)
    bones = {}
    for i, bone in enumerate(C.BONES):
        for part, at, name in ((W[0], slice(0, n1), bone), (W[1], slice(n1, None), C.other(bone))):
            if part[:, i].max() > 0:
                bones.setdefault(name, np.zeros(len(V)))[at] += part[:, i]
    N = C.even_armhole(V, N, bones)
    ch = chains(st, S) if st.long else []
    if ch:                                                     # Part 的规矩：身上的骨头按 1 - 链的份额缩。大腿那份要原样留住，只从胯里出
        t = sum(w for _, _, q in ch for w in q.values())
        leg = bones.get("LeftUpLeg", 0) + bones.get("RightUpLeg", 0)
        c = np.minimum(t, bones["Hips"])
        ch = [(m, p, {k: w * c / np.maximum(t, 1e-9) for k, w in q.items()}) for m, p, q in ch]
        bones["Hips"] = bones["Hips"] - c
        s = np.maximum(sum(bones.values()), 1e-9)
        bones = {k: np.where(c > .999, 0, w / s) for k, w in bones.items()}
    kind, out = np.array(kind), []
    for name, take in (("tailored", kind == 0), ("tailored_knob", kind == 1), ("tailored_metal", kind == 2)):       # 扣子单独一件：剪藏着的面是按件判断里外的，和带里子的衣身混在一起会被当成压在衬衫底下
        f = [q for q in F if take[q[0]]]
        if not f:
            continue
        ids = np.unique(np.concatenate(f))
        new = np.full(len(V), -1)
        new[ids] = np.arange(len(ids))
        sp = [dict(name=m, parent="Hips", points=[tuple(np.array(p) * .01) for p in q], w={k: w[ids] for k, w in ww.items()}) for m, q, ww in ch]
        if name != "tailored" and not any(w.max() > 0 for c in sp for w in c["w"].values()):
            sp = []
        out.append(Part(name, V[ids] * .01, [[int(new[i]) for i in q] for q in f], "tailored_metal" if name == "tailored_metal" else "tailored", U[ids], .0011 if name == "tailored" else .0007, st.ink,
                        bones={k: w[ids] for k, w in bones.items() if w[ids].max() > 0}, normals=N[ids], thin=K[ids], springs=sp))
    return out


def strip(parts, st, names=("shirt", "knit_top", "knit_vest"), ties=("tie", "tie_loop", "tie_back")):
    """装配之前把里面那件藏在外衣底下、永远看不见的面拿掉：袖管、腋下、后背。手臂一甩这几处最容易顶出来，收得再紧也有漏的。
    留下领口、敞开的前襟、袖口那一圈；领带从 V 领底下往下的一截也拿掉，不然会从驳头里戳出来。parts 是全身的部件，返回新的一份。"""
    out = []
    for p in parts:
        if p.name in names or p.name in ties and st.closed:
            x, y, z = np.array([p.v[list(q)].mean(0) for q in p.f]).T * 100
            x = np.abs(x)
            wide = (edge_x(st, z) + 5.5) if not st.closed else np.interp(z, [104, 110, 128, 134], [5, 6, 9.5, 11])
            keep = (x > 46.5) | (y < 2) & (x < wide) | (z > 132.5) & (x < 9.5)
            if p.name in ties:
                roll = np.array(st.roll)
                keep = z > np.interp(0, roll[:, 1], roll[:, 0]) + (.3 if roll[0, 1] < -1 else -1.2)     # 双排扣的 V 底压在另一片驳头上，剪到底
            f = [q for q, k in zip(p.f, keep) if k]
            if not f:
                continue
            ids = np.unique(np.concatenate(f))
            new = np.full(len(p.v), -1)
            new[ids] = np.arange(len(ids))
            cut = lambda a: None if a is None else np.asarray(a)[ids]
            p = replace(p, v=p.v[ids], f=[[int(new[i]) for i in q] for q in f], uv=cut(p.uv), normals=cut(p.normals), thin=cut(p.thin), gloss=cut(p.gloss),
                        bones=None if p.bones is None else {k: np.asarray(w)[ids] for k, w in p.bones.items()}, springs=[dict(q, w={k: np.asarray(w)[ids] for k, w in q["w"].items()}) for q in p.springs])
        out.append(p)
    return out


# ---- 贴图 ----------------------------------------------------------------------------------------------
SS = 2


def weave(st, I, a, b):
    if st.weave == "cord":                                     # 灯芯绒：一条条竖棱
        x = a / .62 - np.floor(a / .62) - .5
        I.cover(.34 * step(np.abs(x), .26, .46)), I.add(.42, np.exp(-((x + .10) / .13) ** 2) - .3)
    elif st.weave == "pin":
        x = a / 1.7 - np.floor(a / 1.7) - .5
        I.add(.85, C.bump(x * 1.7, .035, .05))
    elif st.weave == "twill":
        x = (a + b) / .42 - np.floor((a + b) / .42) - .5
        I.add(.10, np.cos(2 * np.pi * x))


def near_line(Q, pts):
    """像素到一条折线（在 (x, z) 投影里）的距离。"""
    p = curve(np.array(pts, float), 200) if len(pts) > 2 else along(np.array(pts, float), np.linspace(0, 1, 200))
    d, _ = cKDTree(p).query(Q, distance_upper_bound=4)
    return np.minimum(d, 9)


def sleeve_paint(st, I, ang, s):
    e = st.cuff - s                                            # 离袖口多远
    if st.cuff_kind == "vent":                                 # 后侧开衩和一排小扣
        d = (ang + 108) * .078
        I.sew(np.where(e < 10.5, d, 9), .7)
        for k in range(3):
            r = np.hypot(d - 1.0, e - 3.0 - 2.1 * k) / .72
            I.cover(.9 * step(r, 1.35, 1.0)), I.add(1.1, C.bump(r - .55, .18, .15) * (r < 1)), I.draw(r - 1, .10, .9)
    elif st.cuff_kind == "tab":
        for lo in (5.2, 8.6):
            I.sew(np.abs(e - lo), .8)
        r = np.hypot((ang + 60) * .08, e - 6.9) / .8
        I.cover(.9 * step(r, 1.3, 1.0)), I.add(1.1, C.bump(r - .5, .2, .15) * (r < 1)), I.draw(r - 1, .1, .9)
    elif st.cuff_kind == "plain":
        I.sew(np.abs(e - 2.6), .55)
    if st.stitch or st.cuff_kind in ("vent", "gold"):
        I.draw(e - .5, .03, .35)
    I.cover(.25 * step(e, .45, 0))


def paint(st, path):
    c = {k: C.rgb(getattr(st, k)) for k in ("main", "light", "deep", "line", "inside")}
    g, X, N, cloth = form(st)
    cells = cells_of(st)
    net = design(st, 1)[1]
    big = TEX * SS
    atlas = np.empty((big, big, 3), np.float32)
    atlas[:] = c["main"]
    G, R = g.body, g.slv
    phi, s_ = np.zeros(g.n), np.zeros(g.n)
    phi[R], s_[R] = np.radians(g.phi), g.ring_t
    rim = along(np.concatenate([X[R[0]], X[R[0, :1]]]), np.linspace(0, 1, 900))
    nook = 1 - step(rim[:, 2], 118, 126)
    hole = cKDTree(rim)
    edge = cKDTree(along(X[np.concatenate([G[:, J], G[g.top, NK - 1::-1]])], np.linspace(0, 1, 900)))
    hem = cKDTree(along(X[G[0]], np.linspace(0, 1, 900)))
    shoulder = cKDTree(along(X[G[g.top, NK:JB + 1]], np.linspace(0, 1, 300)))
    for k, cell in cells.items():
        cell = C.Cell(cell.lo, (cell.size[0] * SS, cell.size[1] * SS), cell.k * SS, cell.x * SS, cell.y * SS, cell.turn)
        w, h = cell.size
        px = cell.k
        x, y = np.meshgrid(np.arange(w) + .5, np.arange(h) + .5)
        a, b = cell.lo[0] + (x - 4 * SS) / px, cell.lo[1] + (h - y - 4 * SS) / px
        I = C.Ink(a, b, px)
        col, hit = None, None
        if k in ("back", "front", "sleeve"):
            faces = [q for q, (i, j) in zip(g.F, g.ij) if (j < JB + SEW) == (k == "back")] if k != "sleeve" else g.F[g.nb:]
            at, uvs, src, tri = {}, [], [], []
            wide = net.wrap.get(k)
            for q in faces:
                uv = [net.uv[k][i] for i in q]
                ids = []
                over = wide and max(u[0] for u in uv) - min(u[0] for u in uv) > 12
                for i, u in zip(q, uv):
                    far = bool(over and i in wide and u[0] < max(v[0] for v in uv) - 12)
                    if (i, far) not in at:
                        at[i, far] = len(src)
                        src.append(i), uvs.append(wide[i] if far else u)
                    ids.append(at[i, far])
                tri += [[ids[0], ids[1], ids[2]], [ids[0], ids[2], ids[3]]]
            src, uvs = np.array(src), np.array(uvs)
            A = np.concatenate([X, N, np.stack([np.cos(phi), np.sin(phi), s_], 1)], 1)[src]
            q = np.stack([(uvs[:, 0] - cell.lo[0]) * px + 4 * SS, h - (uvs[:, 1] - cell.lo[1]) * px - 4 * SS], -1)
            if k == "back":
                m = np.stack([(-uvs[:, 0] - cell.lo[0]) * px + 4 * SS, q[:, 1]], -1)
                tri = tri + [[i + len(src) for i in t] for t in tri]
                q, A = np.concatenate([q, m]), np.concatenate([A, A * [-1, 1, 1, -1, 1, 1, 1, 1, 1]])
            A, hit = C.raster(q, np.array(tri), A, w, h)
            P, Nn, s = A[..., :3].astype(float), A[..., 3:6].astype(float), A[..., 8]
            Pl = np.where(hit[..., None], np.abs(P[..., :1]) * [1, 0, 0] + P * [0, 1, 1], 0).reshape(-1, 3)
            Pf = np.where(hit[..., None], P, 0).reshape(-1, 3)
            weave(st, I, a, b)
            I.add(.10, step(P[..., 2], 84, 128) * 2 - 1)
            C.crease(I, k == "sleeve", P, Nn, hit, g)
            far = lambda t, Q=Pl, m=4: np.minimum(t.query(Q, distance_upper_bound=m)[0], 9).reshape(hit.shape)
            d, i = hole.query(Pl, distance_upper_bound=9)
            d, tuck = np.minimum(d, 9).reshape(hit.shape), np.append(nook, 0)[i].reshape(hit.shape)
            I.sew(d, .8), I.cover((.55 if k == "sleeve" else .42) * tuck * (1 - step(d, .2, 3.8)) ** 1.6)
            if k == "sleeve":
                ang = np.degrees(np.arctan2(A[..., 7], A[..., 6]))
                I.cover(.26 * step(np.abs(ang), 110, 165) * (1 - step(s, 12, 32)))
                if st.cuff_kind == "rib":
                    r, gap = C.rib(a, b, .55)
                    m = step(s, 37.6, 38.0)
                    I.cover(.40 * gap * m), I.add(.15 * m, r - .3), I.sew(np.abs(s - 37.8), .8), I.cover(.55 * step(s, 34.5, 37.6) * step(s, 38, 37.7) * (.5 + .5 * np.cos(np.radians(ang * 9 + 40))))
                else:
                    sleeve_paint(st, I, ang, s)
            else:
                z, xx = P[..., 2], P[..., 0]
                Q2 = Pl[:, [0, 2]]
                I.sew(far(shoulder), .6)
                side = step(np.abs(xx), 11.5, 13.5) * step(z, 88, 97) * step(z, 122, 110) * step(np.abs(P[..., 1] - 2), 7, 3)
                I.cover(.24 * side)
                for line in (st.seams_f if k == "front" else st.seams_b):
                    I.sew(near_line(Q2, line).reshape(hit.shape), .62)
                de, dh = far(edge), far(hem)
                I.cover(.30 * step(dh, .5, .02)), I.cover(.24 * step(de, .4, .02))
                if st.stitch:
                    I.draw(np.where(z < st.edge[-1][0], de, 9) - .75, .035, .5), I.draw(dh - 1.6, .035, .5)
                elif not st.band:
                    I.draw(np.where(z < st.edge[-1][0], de, 9) - .45, .025, .35)
                if st.band:
                    zb = st.hem + st.band
                    m = step(z, zb + .15, zb - .15)
                    r, gap = C.rib(a, b, .62)
                    I.cover(.34 * gap * m), I.add(.15 * m, r - .3), I.sew(np.abs(z - zb), .9), I.cover(.35 * step(z, zb + 1.8, zb) * (1 - m))
                if st.belt:
                    I.cover(.8 * step(np.abs(z - 103.8), 3.0, 2.2))
                if k == "back":
                    if not st.cape:
                        I.sew(np.where(z > (st.hem + st.vent if st.vent else 0), xx, 9), .6)
                    if st.vent:
                        m = z < st.hem + st.vent
                        I.draw(np.where(m, xx, 9), .07, 1.), I.cover(np.where(m, .55 * step(xx, -1.5, 0) * (xx < 0), 0)), I.add(.3, C.bump(xx - .2, .08, .06) * m)
                    if st.band:                                 # 后肩的过肩缝
                        I.sew(z - 128.2, .8)
                    if st.cape:                                 # 后背的挡雨布，下沿中间低
                        d = z - (117.2 - 1.8 * np.cos(np.clip(xx / 13, -1, 1) * np.pi / 2))
                        I.draw(d, .08, 1.), I.cover(.55 * step(d, -1.6, 0) * (d < 0)), I.draw(d - .7, .03, .5), I.add(.25, C.bump(d - .3, .1, .08))
                    I.cover(.65 * step(z, 132.8, 134.2) * step(np.abs(xx), 12, 9))              # 领子底下
                else:
                    leaf = g.leaf
                    for line, wid in ((leaf["rail"], 1.3), (leaf["collar"][:, :], 1.2)):
                        d = cKDTree(along(np.asarray(line)[:, [0, 2]], np.linspace(0, 1, 400))).query(Q2, distance_upper_bound=3)[0].reshape(hit.shape)
                        I.cover(.62 * step(np.minimum(d, 9), wid, .15) * (z < 133.6))
                    for p in st.pockets:
                        t = np.radians(p.tilt)
                        pts = np.array([[p.x - p.w / 2 * np.cos(t) - p.h / 2 * np.sin(t), p.z + p.w / 2 * np.sin(t) - p.h / 2 * np.cos(t)], [p.x + p.w / 2 * np.cos(t) - p.h / 2 * np.sin(t), p.z - p.w / 2 * np.sin(t) - p.h / 2 * np.cos(t)]])
                        if p.side == 0:
                            pts[:, 0] = wrap_x(st, pts[:, 0], pts[:, 1])
                            pts[:, 1] -= p.point * .4
                            I.cover(.5 * step(near_line(Q2, pts).reshape(hit.shape), 1.1, .1))
        elif k in ("lapel", "collar"):
            weave(st, I, b if k == "collar" else a, a if k == "collar" else b)
            I.add(.16, 1)
            ids = [i for i in net.uv[k]]
            uvv = np.array([net.uv[k][i] for i in ids])
            rows = 9 if k == "lapel" else 11
            ug = uvv[:rows * 8].reshape(rows, 8, 2)
            wide = np.interp(b.ravel(), ug[::-1, 0, 1] if ug[0, 0, 1] > ug[-1, 0, 1] else ug[:, 0, 1], (ug[::-1] if ug[0, 0, 1] > ug[-1, 0, 1] else ug)[:, -1, 0]).reshape(a.shape)
            d = wide - a
            I.cover(.30 * step(d, .30, .02)), I.draw(d - (.8 if st.stitch else .5), .03, .45)
            I.add(.35, C.bump(a - 1.2, .5, .6)), I.cover(.38 * step(a, .75, .1))
            top = ug[0, 0, 1] if k == "lapel" else ug[-1, 0, 1]
            d2 = np.abs(b - top)
            I.cover(.22 * step(d2, .35, .03))
            if k == "lapel" and st.cuff_kind == "vent" and not st.long:                                # 插花眼
                q = np.array([wide.max() - 1.6, top - 2.6])
                I.draw(np.hypot(np.maximum(np.abs(a - q[0]) - .8, 0), (b - q[1]) + .35 * (a - q[0])), .07, .8)
        elif k.startswith("patch"):
            p = st.pockets[int(k[5:])]
            weave(st, I, a + p.x, b + p.z)
            I.add(.12, 1)
            d = np.minimum(np.minimum(a, p.w - a), b)
            q = np.hypot(np.maximum(np.abs(a - p.w / 2) - p.w / 2 + p.r, 0), np.maximum(p.r - b, 0))
            d = np.where((np.abs(a - p.w / 2) > p.w / 2 - p.r) & (b < p.r), p.r - q, d)
            if p.kind == "welt":
                d = np.minimum(d, p.h - b)
            I.cover(.35 * step(d, .16, -.05))
            if p.kind in ("flap", "bag", "yoke") and p.h > 2:
                I.draw(np.where(b < p.h - .1, d - .55, 9), .03, .5)
            if p.kind == "bag":
                I.draw(b - (p.h - 2.2), .035, .6), I.draw(b - (p.h - .3), .03, .5), I.cover(.24 * step(b, 0, 2.5) * step(np.abs(a - p.w * .3), 3, 0))
            if p.kind == "flap":
                I.cover(.32 * step(b, p.h - .7, p.h))
            if p.kind == "chest":                              # 褶裥胸袋
                I.draw(np.where(b < p.h - .1, d - .5, 9), .03, .5)
                for x0 in (p.w / 2 - .8, p.w / 2 + .8):
                    I.sew(np.where(b < p.h - 1, a - x0, 9), .55)
                I.cover(.5 * step(b, p.h - 5.4, p.h - 4.2))
        elif k in ("belt", "tail", "epaulet"):
            e = np.minimum(b, 4 - b) if k == "belt" else np.minimum(a, 4 - a) if k == "tail" else 9 + 0 * a
            I.cover(.3 * step(e, .3, 0))
            for q in (.55, .95):
                I.draw(e - q, .028, .45)
            if k == "belt":
                I.cover(.45 * step(a, 2.8, 4.2) * (a > 0) * step(a, 6, 4.2))
            if k == "epaulet":
                ww = np.interp(b, [0, 4.4, 5.2, 6.1], [2.3, 2.1, 1.7, .5])
                e = ww - np.abs(a - 2.4)
                I.cover(.35 * step(e, .18, 0)), I.draw(e - .45, .028, .5)
        elif k == "button":
            r = np.hypot(a, b)
            I.add(.8, C.bump(r - .84, .10, .06)), I.cover(.55 * step(r, .70, .58)), I.cover(.6 * step(r, .98, 1.1))
            I.draw(np.hypot(np.abs(a) - .2, np.abs(b) - .2), .09, .95)
            v = C.rgb(st.button)
            col = I.color({**c, "main": v, "light": v + (1 - v) * .45, "deep": v * .5, "line": v * .28})
        elif k in METAL:
            r = np.hypot(a, b)
            v = C.rgb(st.gold)
            if k == "gold":
                I.add(1.0, np.exp(-(((a + .30) / .26) ** 2 + ((b - .34) / .20) ** 2))), I.cover(.75 * step(r, .78, 1.0)), I.cover(.40 * step(a * .6 - b, .25, .65))
                I.draw(r - .72, .04, .45)
            else:
                I.cover(.4 * step(b, .5, 1))
            col = I.color({**c, "main": v, "light": np.clip(v + (1 - v) * .75, 0, 1), "deep": v * [.62, .50, .42], "line": v * [.36, .28, .28]})
        elif k == "rim":
            I.cover(.12 * step(b, .1, .6))
        else:                                                  # 里子
            if k == "in_front":                                # 靠前襟是同料的挂面
                q = net.uv["front"]
                e = np.array([q[int(i)] for i in G[:, J]])
                o = np.argsort(e[:, 1])
                d = np.interp(b.ravel(), e[o, 1], e[o, 0]).reshape(b.shape) - a
                k2 = step(np.abs(d), 7.2, 7.0)
                I.cover(.18 + 0 * a), I.sew(np.abs(d) - 7.1, .8)
                v = I.color(c, "inside")
                col = v * (1 - k2[..., None]) + I.color(c, "main") * k2[..., None]
            else:
                I.cover(.25 * step(b, 3, 8) if k == "cuff_in" else .22 + 0 * a)
                col = I.color(c, "main" if k in ("cuff_in", "in_rim") else "inside")
        if col is None:
            q = c if k not in ("belt", "tail", "epaulet") else {**c, "main": C.rgb(st.trim), "light": C.rgb(st.trim) + (1 - C.rgb(st.trim)) * .14, "deep": C.rgb(st.trim) * [.62, .60, .70]}
            col = I.color(q)
        if k == "sleeve" and st.cuff_kind == "gold":           # 袖口两道金线
            v = C.rgb(st.gold)
            for lo in (3.6, 5.4):
                d = np.abs(st.cuff - s - lo)
                m = step(d, .50, .42)[..., None]
                t = np.clip(I.dark, 0, .8)[..., None]
                col = col * (1 - m) + (v * (1 - t * .45) + .10 * C.bump(d, .12, .1)[..., None]) * m
                col = col * (1 - .7 * C.bump(d - .52, .05, .04)[..., None])
        if hit is not None:
            i = distance_transform_edt(~hit, return_distances=False, return_indices=True)
            col = col[i[0], i[1]]
        if cell.turn:
            col = np.rot90(col, -1)
        atlas[cell.y:cell.y + col.shape[0], cell.x:cell.x + col.shape[1]] = col
    im = Image.fromarray((np.clip(atlas, 0, 1) * 255 + .5).astype("uint8"), "RGB").resize((TEX, TEX), Image.LANCZOS)
    im.save(path)
    return path


def mats(texdir, st=None):
    st = st or Style()
    os.makedirs(texdir, exist_ok=True)
    f = paint(st, os.path.join(texdir, "tailored.png"))
    out = {"tailored": Mat("#FFFFFF", st.shade, f, kind="cloth")}
    if any(k in cells_of(st) for k in METAL):
        out["tailored_metal"] = Mat("#FFFFFF", "#B8A0B4", f, kind="metal")
    return out


# ---- 各人的款式 -----------------------------------------------------------------------------------------
_WELT = Patch(10.2, 120.4, 6.8, 1.5, tilt=-6, r=.1, lift=.22, side=1, kind="welt")
_FLAPS = (Patch(11.4, 95.4, 9.6, 3.6, tilt=3, r=1.3), _WELT)

SUIT_M = Style(pockets=_FLAPS)
SUIT_F = Style(cut=CUT_F, arm=ARM_F, hem=82.5, edge=((82.5, 6.2), (84.5, 3.0), (88, .6), (94, -1.2), (106.5, -1.8)), roll=((114, .9), (122, 3.9), (129, 6.4), (133.4, 7.35)), top=-1, tip=(15.2, 133.9),
               peak=(10.6, 127.4), collar=(9.4, 130.4), buttons=((0, 105.6),), pockets=(Patch(11.0, 96.6, 8.2, 2.8, tilt=5, r=1.1), replace(_WELT, w=5.6, x=9.6, z=119.4)),
               seams_f=(((13.0, 118.5), (10.2, 114), (8.0, 107), (8.2, 96), (9.6, 83)),), seams_b=(((13.2, 119.5), (10.0, 113), (8.0, 106), (8.8, 96), (10.6, 83)),), vent=14)
WEAR = {
    "crowd_office_m": replace(SUIT_M, weave="pin", cut=((46, 18.0, 12.0, 13.0, .3), (76, 17.0, 11.3, 12.4, .3), (87, 16.6, 11.3, 12.2, .2), (92, 16.0, 11.2, 11.9, .1), (97, 15.4, 11.0, 11.4, 0), (102, 14.9, 10.9, 10.9, 0),
                                                             (106, 14.6, 11.0, 10.7, 0), (110, 14.6, 11.3, 10.9, 0)) + CUT_M[9:]),      # 胯收窄、腰放直：腰线挪低以后下摆会撑成裙摆
    "crowd_office_f": replace(SUIT_F, main="#A3968F", light="#B8ACA4", deep="#6E5F68", line="#4A3E48", inside="#8E7F7E", trim="#A3968F", button="#5E4F50", shade="#C9BFD2", ink="#3A303A"),
    "record_owner": replace(SUIT_M, closed=False, tip=(16.3, 134.2), edge=((77.5, 9.0), (79, 6.8), (82, 5.4), (87, 4.7), (94, 4.4), (108, 4.6)), roll=((115, 5.0), (122, 5.7), (129, 6.7), (133.4, 7.5)), peak=(12.6, 126.6), collar=(11.2, 129.6),
                            buttons=((5.8, 107.2), (5.6, 97.0)), folds=("suit", "sleeve"), weave="cord", stitch=True, main="#6F4E3A", light="#8A654B", deep="#432C2A", line="#331D1B", inside="#5B3A2E", trim="#6F4E3A", button="#3A231C",
                            shade="#C7B6CB", ink="#2A1A1C"),
    "station_staff": replace(SUIT_M, cut=((46, 17.4, 11.8, 13.0, .3), (76, 16.9, 11.4, 12.8, .3), (87, 16.7, 11.4, 12.6, .2), (92, 16.3, 11.3, 12.1, .1), (97, 15.8, 11.1, 11.5, 0), (102, 15.2, 11.0, 11.0, 0), (106, 14.9, 11.1, 10.8, 0), *CUT_M[8:]), hem=79.5, edge=((79.5, -6.2), (83, -6.9), (95, -7.0), (112, -6.6)), roll=((118, -2.6), (124, 2.0), (129.4, 5.9), (133.4, 7.35)), peak=(13.0, 129.6), notch=.52, belly=.5, collar=(10.6, 131.0), gorge=131.4,
                             buttons=tuple((x, z) for z in (113.6, 105.8, 98.0) for x in (-5.0, 5.0)), metal=True, knob=.95, cuff_kind="gold", pockets=(Patch(12.2, 95.6, 8.6, 3.6, tilt=2, r=1.0), replace(_WELT, z=119.6, x=10.6)),
                             folds=("suit", "sleeve"), vent=16, main="#343A5C", light="#454C72", deep="#1E2140", line="#14152B", inside="#2A2D48", trim="#343A5C", shade="#BDB8D2", ink="#14152A"),
    "guard": replace(SUIT_M, cut=CUT_SHORT, arm=ARM_BLOUSE, hem=103.6, band=4.0, edge=((103.6, -1.7), (108, -1.8), (125.5, -1.7)), roll=((128.5, 1.8), (131.2, 5.2), (133.6, 7.2)), tip=(16.0, 133.6), gorge=131.8, peak=(7.4, 128.6), notch=.55, belly=.2,
                     collar=(8.8, 127.0), wide=.3, buttons=((0, 123.2), (0, 117.2), (0, 111.6), (0, 106.6)), knob=.75, cuff_kind="rib", cuff=43.0, epaulet=True, vent=0,
                     pockets=(Patch(8.4, 117.4, 7.2, 7.6, r=.6, kind="chest", lift=.30), Patch(8.4, 121.0, 7.6, 3.0, r=.5, lift=.62, knob=.6, point=.8), Patch(10.8, 111.0, 1.5, 6.6, tilt=14, r=.1, lift=.25, kind="welt")),
                     folds=("suit", "blouse", "gather", "sleeve"), seams_f=(), seams_b=(), stitch=True, main="#767F98", light="#8B94AC", deep="#4A4E6A", line="#2F3248", inside="#5D6480", trim="#2E3557", button="#33364C", shade="#BFBBD4", ink="#26283C"),
    "nurse": replace(SUIT_F, cut=CUT_COAT, arm=ARM_M, hem=53.0, long=True, closed=False, top=1, tip=(15.5, 133.9), edge=((53.0, 6.2), (75, 5.0), (95, 4.4), (113, 4.4)), roll=((118, 4.8), (124, 5.8), (129.4, 6.9), (133.4, 7.5)),
                     peak=(11.2, 126.6), collar=(10.2, 129.8), buttons=tuple((5.9 if z < 113 else 6.0, z) for z in (110, 102, 93.6, 85, 75.6)), knob=.85, cuff_kind="plain", cuff=42.6,
                     pockets=(Patch(12.4, 85.6, 12.4, 14.6, r=1.2, kind="bag", lift=.35), Patch(11.4, 118.8, 7.4, 8.0, r=.8, side=1, kind="bag", lift=.22)),
                     folds=("suit", "long", "sleeve"), stitch=True, seams_f=(((12.6, 117.5), (10.4, 112), (9.6, 104), (10.0, 92), (10.8, 72), (11.4, 53)),), seams_b=(((13.2, 119.5), (10.0, 113), (8.0, 105), (8.6, 92), (10.0, 72), (11.0, 53)),), vent=36,
                     main="#F1F0F6", light="#FFFFFF", deep="#AAA8C6", line="#77738F", inside="#DDDBEA", trim="#F1F0F6", button="#D9D8E6", shade="#CBC8E2", ink="#5B5670"),
    "crowd_mother": replace(SUIT_F, cut=CUT_TRENCH, arm=ARM_M, hem=52.0, long=True, top=-1, tip=(15.8, 133.8), edge=((52.0, -4.6), (60, -5.4), (90, -6.2), (113, -6.0)), roll=((118, -2.4), (124, 1.9), (129.4, 5.8), (133.4, 7.3)),
                            peak=(13.4, 126.4), notch=.55, belly=.7, collar=(11.6, 128.6), fall=131.8, wide=.8, buttons=tuple((x, z) for z in (115.2, 95.4, 85.4) for x in (-4.4, 4.4)), knob=1.05, cuff_kind="tab", cuff=42.6, belt=True, epaulet=True, cape=True,
                            pockets=(Patch(11.6, 91.0, 2.2, 13.0, tilt=10, r=.3, lift=.28, kind="welt"), Patch(9.4, 123.6, 8.8, 10.4, r=2.4, lift=.30, side=-1, kind="yoke")), folds=("suit", "long", "cinch", "sleeve"), stitch=True, seams_f=(), seams_b=(), vent=34,
                            main="#CBB28E", light="#DCC7A6", deep="#93775F", line="#5E4A42", inside="#A98F72", trim="#C2A781", button="#5A4034", gold="#8A6A4A", shade="#CDBFD0", ink="#44343A"),
}
# 换色：(名字, 只换颜色的 Style)
VARIANTS = {
    "crowd_office_m": {"navy": dict(main="#39415E", light="#4D5676", deep="#212540", line="#161829", inside="#2D3249", weave="plain"),
                       "brown": dict(main="#6E5B50", light="#83705F", deep="#43333A", line="#2C2129", inside="#544542", weave="twill"),
                       "light": dict(main="#8C919E", light="#A3A8B4", deep="#5C5C74", line="#3B3A4E", inside="#737687", weave="plain")},
    "crowd_office_f": {"navy": dict(main="#434B6B", light="#586183", deep="#282C49", line="#191B30", inside="#363D58", button="#23263C", ink="#191B2E"),
                       "wine": dict(main="#7D4A55", light="#96606A", deep="#4B2A3A", line="#331A28", inside="#633A46", button="#3A2028", ink="#2E1823"),
                       "charcoal": dict(main="#55535E", light="#6A6875", deep="#34313F", line="#22202C", inside="#454350", button="#2A2832", ink="#1F1D28")},
    "crowd_mother": {"navy": dict(main="#4A5474", light="#5F6A8C", deep="#2C3150", line="#1B1E35", inside="#3C4460", trim="#444D6C", button="#24283F", ink="#1B1D30"),
                     "olive": dict(main="#8B8A6A", light="#A09F80", deep="#5A5650", line="#3A3638", inside="#72714F", trim="#838261", button="#463C34", ink="#302C2E")},
}


def variant(who, name):
    return replace(WEAR[who], **{"trim": VARIANTS[who][name].get("main", WEAR[who].trim), **VARIANTS[who][name]})
