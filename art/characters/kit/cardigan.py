"""针织开衫：宽松落肩、敞开穿、袖口堆褶。

形体直接在垂手站姿里做，做完按自己的权重反推回 T 姿，所以站姿里看到的就是设计的形。
底形是最小二乘光顺的曲面（版型表里的线是约束），折痕表同时推形体和画影子。
模块里用厘米，交出去换成米。
"""
import os
from dataclasses import dataclass, replace
from functools import lru_cache

import numpy as np
import scipy.sparse as sp
from PIL import Image
from scipy.interpolate import CubicSpline, LinearNDInterpolator, PchipInterpolator, RectBivariateSpline
from scipy.ndimage import distance_transform_edt
from scipy.sparse.linalg import splu
from scipy.spatial import cKDTree

import body as B
import mesh
from parts import Mat, Part

# ---- 布线：身体 (行, 列) 列从后中数到门襟缝；袖子 (圈, 列) 从袖窿数到袖口 ------------------------------------
NECK_N, SHO, SIDE, LOW, UP, RINGS, STACK = 6, 8, 10, 27, 14, 32, 15
BACK_N = NECK_N + SHO
J, JB, JF = BACK_N + SIDE + SHO, BACK_N, BACK_N + SIDE
TOP = LOW + UP
M = SIDE + 2 * UP                       # 袖子一圈多少点

# ---- 版型表（站姿，人物左半边，厘米）-------------------------------------------------------------------
# 横截面：z，后中 y，后背中段、后角、侧面、前角、门襟缝的 (x, y)
SECT = np.array([
    [73.0, 16.5, 8.3, 15.5, 15.8, 10.2, 19.8, 1.0, 17.7, -8.2, 15.5, -11.6],
    [78.0, 17.0, 8.4, 15.9, 16.2, 10.4, 20.3, 1.0, 18.1, -8.4, 15.5, -11.7],
    [81.0, 17.3, 8.5, 16.2, 16.6, 10.6, 21.1, 1.0, 18.7, -8.6, 15.3, -11.7],
    [86.0, 15.7, 8.2, 14.8, 15.9, 9.8, 19.3, 1.5, 17.6, -8.4, 14.6, -11.3],
    [91.0, 14.4, 8.0, 13.6, 15.3, 9.2, 17.9, 2.0, 16.8, -7.8, 13.9, -10.8],
    [97.0, 13.3, 7.9, 12.7, 15.4, 8.9, 16.0, 2.2, 16.2, -7.0, 13.3, -10.3],
    [101.5, 12.7, 7.9, 12.2, 15.2, 8.9, 14.9, 2.3, 15.9, -6.4, 12.9, -10.0],
    [105.0, 12.3, 8.0, 11.9, 15.1, 9.1, 13.9, 2.3, 15.7, -6.0, 12.6, -9.7],
    [108.0, 12.2, 8.0, 11.9, 15.2, 9.4, 13.7, 2.3, 15.6, -5.6, 12.45, -9.62],
    [111.0, 12.1, 8.0, 11.9, 15.2, 9.6, 13.6, 2.3, 15.5, -5.2, 12.3, -9.55]])
SEAM = np.array([                       # 门襟缝，往上到肩颈点
    [12.6, -9.7, 105.0], [12.45, -9.62, 108], [12.3, -9.55, 111], [12.0, -9.3, 119], [11.8, -8.6, 124.5], [11.2, -6.9, 129], [10.5, -4.0, 133.0],
    [9.8, -0.4, 135.5], [9.4, 2.6, 136.2]])
NECK = np.array([[9.4, 2.6, 136.2], [8.6, 5.8, 136.1], [6.8, 8.5, 135.4], [3.8, 10.2, 134.7], [0, 10.7, 134.4]])
OPEN = np.array([                       # 敞口边：门襟从缝往这个方向伸出去，宽度另算
    [13.0, -13.4, 73.0], [12.8, -13.1, 78], [12.5, -12.9, 81], [12.0, -12.3, 86], [11.4, -11.7, 91], [10.8, -11.1, 97], [10.1, -10.7, 103],
    [9.9, -10.6, 105], [9.7, -10.55, 108], [9.45, -10.5, 111], [9.0, -10.4, 119], [8.7, -9.8, 124.5], [8.1, -8.2, 129], [7.5, -5.1, 133.3], [7.0, -1.0, 136.5],
    [6.7, 2.6, 137.5], [6.3, 5.3, 137.5], [5.1, 7.6, 137.2], [3.0, 9.0, 136.9], [0, 9.5, 136.8]])
SHOULDER = np.array([[9.4, 2.6, 136.2], [11.5, 2.6, 135.6], [13.6, 2.5, 134.95], [15.6, 2.4, 133.9], [17.25, 2.3, 132.05], [18.45, 2.2, 129.7], [19.2, 2.2, 127.1]])
HOLE_F = np.array([[14.9, -4.7, 112.1], [15.25, -5.7, 114.4], [15.4, -6.0, 117.0], [15.55, -6.1, 119.5], [16.2, -5.6, 122.6], [17.7, -3.4, 125.5], [19.2, 2.2, 127.1]])
HOLE_B = np.array([[14.9, 9.6, 112.1], [15.25, 10.4, 114.4], [15.4, 10.6, 117.0], [15.5, 10.5, 119.5], [16.2, 9.9, 122.6], [17.7, 7.7, 125.5], [19.2, 2.2, 127.1]])
CROTCH = (13.3, 2.2, 109.8)
SPINE = np.array([[0, 12.1, 111.0], [0, 12.1, 119], [0, 12.1, 125], [0, 11.8, 130], [0, 10.7, 134.4]])
# 上背的起伏：每行一个高度，列是 x = 0、4、8、12、15 处的 y（肩胛撑起来的平面）
BLADE_X = np.array([0, 4, 8, 12, 15.0])
BLADE = np.array([
    [105, 12.3, 12.3, 11.9, 10.7, 8.9], [111, 12.1, 12.1, 11.9, 11.0, 9.6], [119, 12.1, 12.1, 11.9, 11.4, 10.6], [124, 12.1, 12.1, 11.8, 11.0, 9.9],
    [128, 11.95, 11.9, 11.4, 10.2, 8.5], [131, 11.6, 11.5, 10.8, 9.1, 6.7], [134, 10.8, 10.6, 9.4, 6.9, 4.3]])
# 袖子的管子：s 是沿手臂离肩关节多远；外、内、前、后四个半径。
# 袖子的表都按袖口缝在 s = CUFF_S 写，袖长变了就把手肘以下整段挪过去
CUFF_S = 38.2
SLEEVE = np.array([
    [4, 7.6, 5.4, 6.4, 6.4], [10, 7.5, 5.4, 6.5, 6.4], [14, 7.4, 5.4, 6.7, 6.5], [18, 7.4, 5.4, 6.9, 6.6], [22, 7.5, 5.2, 7.1, 6.9],
    [26, 7.9, 4.7, 7.3, 7.2], [30, 8.4, 4.6, 7.4, 7.5], [33, 8.5, 4.6, 7.4, 7.5], [35.5, 8.0, 4.3, 6.9, 7.1]])
CUFF = (5.0, 3.8, 4.9, 4.9)
THUMB = 1.3                             # 袖口在拇指根那边多撑开多少
TILT = 1.3                              # 那一侧的边再往回收多少：盖过掌指关节的话，拇指一弯就从罗纹里戳出来

# 下摆不是一刀平的：两侧稍低，后中和门襟稍高（比例从后中 0 到门襟缝 1，厘米）
SWAY = np.array([[0, .3], [.28, 0], [.5, -.7], [.7, -.6], [.86, .1], [1, .8]])


@dataclass(frozen=True)
class Fold:
    """一条折痕：同时推形体和画影子。

    nodes 每行 (u, v, 齐边宽, 软边宽, 深, 影)。chart 决定 (u, v)：f 前面、b 后背是 (x, z)，左右对称；k 也是后背，但左右各画各的；
    s 袖子是 (绕手臂的角度, 沿手臂的 s)。深是往里陷多少厘米，影 0–1，1 是最深色。
    hard 是齐边在哪侧（正面从上往下画时 1 朝外、-1 朝中线；后背相反；袖子 1 朝角度小的一边），0 两边都软；soft 是软边从哪儿开始淡；
    line 是贴着齐边压的细线。
    """
    chart: str
    nodes: tuple
    hard: int = 0
    soft: float = 1.
    line: float = 0.


# 袖口上方的堆褶：绕手臂一圈的三条控制线。上面的鼓包到「唇」往里翻，「窝」最深，再到「棱」鼓出来。
# 棱在前后（±75°）吊起两个尖，外侧像幔帐一样兜下来，手心那面各甩出一条斜棱；圈线就沿着这三条线走，折痕才不会锯齿。
# 角度, 唇、窝、棱的 s, 唇鼓、窝深、棱鼓
PILE = np.array([
    [-180, 32.6, 35.3, 37.0, .20, .60, .30], [-150, 32.2, 34.9, 36.9, .30, .80, .50], [-125, 31.4, 33.6, 35.4, .35, 1.05, .70],
    [-98, 30.7, 32.2, 33.5, .28, .65, .60], [-74, 30.5, 31.3, 32.1, .15, .15, .45], [-50, 30.6, 32.2, 33.9, .30, .90, .60],
    [-24, 30.6, 32.7, 35.1, .35, 1.30, .70], [2, 30.6, 32.8, 35.5, .35, 1.40, .75], [28, 30.6, 32.6, 34.9, .35, 1.25, .70],
    [54, 30.7, 32.0, 33.5, .28, .80, .55], [76, 30.5, 31.2, 31.9, .15, .15, .45], [100, 30.7, 32.3, 33.4, .30, .70, .65],
    [124, 31.3, 33.6, 35.3, .35, 1.15, .75], [150, 32.1, 35.0, 36.9, .30, .85, .50], [180, 32.6, 35.3, 37.0, .20, .60, .30]])

# 堆褶里的影子，都是底边平、顶边拱：中心角度、半宽（度）、底边 s、高、底边多软、影
ARCH = (
    (2, 57, 33.1, 2.35, .45, .80), (124, 25, 33.7, 2.1, .7, .75), (-126, 26, 33.8, 2.1, .7, .75), (180, 26, 35.2, 1.9, .9, .45),
    (-4, 50, 38.3, 1.35, .05, .80), (62, 17, 38.3, .60, .05, .75), (95, 16, 38.3, .65, .05, .75), (-66, 17, 38.3, .60, .05, .75), (-98, 16, 38.3, .65, .05, .75),
    (134, 22, 38.3, .75, .05, .7), (-134, 22, 38.3, .75, .05, .7), (180, 24, 38.3, .6, .05, .6))
TOP2 = (20.9, 121.1)                    # 落肩第二道缝在肩头最外侧的 (x, z)
# 人字棱底下的小三角：尖的角度、尖的 s、往外侧和往里侧每度斜多少、底边 s
DELTA = ((72, 33.2, .046, .115, 35.3), (-72, 33.2, .046, .115, 35.3))


def ways(*nodes):
    """左右对称地写袖子前后两面的折痕。"""
    return nodes, tuple((-n[0], *n[1:]) for n in nodes)


_IN, _IN2 = ways((78, 9.6, .05, .08, 0, .2), (84, 12, .16, .45, .10, .6), (94, 15.5, .18, .8, .20, .75), (106, 19.5, .20, 1.2, .22, .8), (118, 23.5, .08, .5, .06, .5), (124, 25.5, .03, .06, 0, .2))
_EL, _EL2 = ways((76, 18.5, .04, .08, 0, .1), (84, 21.5, .12, .45, .10, .5), (96, 25.5, .16, .85, .20, .65), (108, 29, .14, .7, .14, .65), (114, 31, .05, .15, 0, .4))
_UP, _UP2 = ways((58, 7.5, .3, .3, 0, 0), (57, 11, .8, .8, .06, .20), (60, 16, 1.0, 1.0, .08, .25), (67, 21.5, .7, .7, .05, .20), (72, 26, .2, .2, 0, 0))

FOLDS = (
    # 肩头吊下来的两滴：全身最深的影子，往腋下收
    Fold("f", ((15.3, 132.4, .05, .05, 0, .5), (15.3, 131.1, .27, .30, .22, .9), (15.25, 129, .28, .33, .42, .95), (15.1, 126.4, .17, .24, .48, .95), (15.1, 123.8, .20, .42, .48, .95), (15.35, 121.4, .18, .42, .35, .9), (15.5, 119.0, .05, .10, .1, .7)), -1, .3, .5),
    Fold("f", ((17.1, 131.0, .04, .05, 0, .4), (17.0, 129.8, .22, .24, .14, .85), (16.7, 127.6, .22, .27, .22, .9), (16.2, 125.3, .15, .22, .20, .85), (15.8, 123.2, .04, .06, 0, .6)), -1, .3, .4),
    Fold("b", ((15.4, 132.0, .05, .05, 0, .5), (15.4, 130.8, .27, .30, .22, .9), (15.35, 128.6, .28, .33, .42, .95), (15.2, 126.0, .17, .24, .48, .95), (15.2, 123.4, .20, .42, .48, .95), (15.3, 121.0, .18, .42, .35, .9), (15.4, 118.6, .05, .10, .1, .7)), 1, .3, .5),
    Fold("b", ((17.2, 130.4, .04, .05, 0, .4), (17.1, 129.2, .22, .24, .14, .85), (16.8, 127.0, .22, .27, .22, .9), (16.2, 124.7, .15, .22, .20, .85), (15.8, 122.6, .04, .06, 0, .6)), 1, .3, .4),
    # 前襟：肩到腋下一片软的，腰里往口袋甩一道
    Fold("f", ((12.9, 131.5, .3, .3, 0, 0), (13.1, 127.5, .8, .8, .08, .26), (13.6, 122, .9, .9, .12, .34), (14.3, 116.5, .7, .7, .10, .32), (14.8, 112, .2, .2, 0, .1))),
    Fold("f", ((14.2, 107.5, .08, .12, 0, .1), (14.7, 103.5, .22, .9, .12, .40), (15.6, 99.0, .24, 1.2, .18, .48), (16.6, 95.0, .08, .4, .05, .3), (17.0, 93.4, .03, .06, 0, 0)), -1),
    # 袖子：前后两面各有腋下、肘里两道往内侧甩的，外面一片软的；侧面一道从上臂甩到肘前，后面一弯月牙，堆褶上头一片软三角
    Fold("s", _IN, 1), Fold("s", _IN2, -1), Fold("s", _EL, 1, 1., .4), Fold("s", _EL2, -1, 1., .4), Fold("s", _UP), Fold("s", _UP2),
    Fold("s", ((10, 5.5, .1, .2, 0, 0), (7, 9.5, .25, 1.3, .08, .22), (12, 15, .28, 1.5, .10, .30), (27, 21.5, .25, 1.3, .12, .34), (45, 27, .14, .5, .05, .24), (53, 29.6, .04, .06, 0, 0)), -1),
    Fold("s", ((-32, 2.8, .05, .08, 0, 0), (-38, 6.5, .20, .8, .14, .46), (-47, 12, .25, 1.4, .24, .55), (-58, 18, .25, 1.5, .24, .52), (-70, 24, .18, .9, .14, .42), (-78, 28.5, .04, .1, 0, .2)), -1),
    Fold("s", ((-12, 20, .2, .2, 0, 0), (-7, 24, 1.0, 1.0, .05, .16), (-1, 28, 2.3, 2.3, .08, .24), (2, 30.7, 3.1, 3.1, 0, .26))),
    # 后背：肩胛撑起来，从肩胛往腋下、往腰窝、往下摆两侧散
    Fold("k", ((10.2, 132.0, .06, .1, 0, 0), (10.6, 129, .20, 1.1, .08, .20), (11.4, 124, .25, 1.9, .18, .34), (12.6, 117.5, .25, 1.6, .24, .42), (13.6, 112, .16, .8, .15, .42), (14.2, 108.5, .04, .08, 0, .2)), 1),
    Fold("k", ((-9.4, 132.6, .06, .1, 0, 0), (-10.0, 129.4, .20, 1.1, .08, .20), (-10.9, 124.6, .25, 1.9, .18, .34), (-12.3, 118.4, .25, 1.7, .24, .42), (-13.5, 112.8, .16, .8, .15, .42), (-14.2, 109, .04, .08, 0, .2)), -1),
    Fold("k", ((6.4, 127.6, 0.06, 0.1, 0, 0), (6.1, 125, 0.28, 1, 0.072, 0.154), (5.3, 120.5, 0.3, 1.1, 0.132, 0.198), (4, 114.5, 0.3, 1, 0.18, 0.198), (2.5, 108.3, 0.3, 1.1, 0.192, 0.198), (0.7, 101.5, 0.3, 1.5, 0.192, 0.231), (-1, 95.5, 0.26, 1.2, 0.144, 0.242), (-1.9, 91.6, 0.06, 0.12, 0.024, 0.165)), 1),
    Fold("k", ((-8.2, 128.2, 0.06, 0.1, 0, 0), (-8, 126, 0.28, 1, 0.072, 0.176), (-7.6, 122.5, 0.3, 1.1, 0.132, 0.198), (-6.8, 116, 0.3, 1, 0.18, 0.198), (-5.4, 109, 0.3, 1.1, 0.192, 0.198), (-3.9, 102, 0.3, 1.4, 0.192, 0.231), (-2.7, 96, 0.24, 1, 0.12, 0.242), (-2, 92, 0.06, 0.1, 0.024, 0.165)), -1),
    Fold("k", ((9.2, 113.5, .06, .1, 0, 0), (9.6, 109.5, .22, 1.2, .14, .30), (10.5, 103.5, .30, 1.7, .30, .40), (11.8, 97, .30, 1.8, .36, .42), (13.5, 90, .30, 1.7, .32, .42), (15.3, 83, .24, 1.3, .26, .52), (16.0, 78.3, .18, 1.0, .15, .62)), 1),
    Fold("k", ((-10.6, 113.5, .06, .1, 0, 0), (-11.0, 109, .22, 1.6, .14, .32), (-11.7, 102.5, .30, 3.0, .30, .42), (-12.3, 98.5, .30, 2.6, .36, .42), (-12.8, 93.5, .30, 1.5, .32, .38), (-13.9, 86.5, .28, 1.7, .26, .42), (-14.9, 80.5, .22, 1.3, .20, .54), (-15.3, 78.3, .18, 1.0, .10, .62)), -1),
    # 下摆收口：罗纹把布往里收，上面支起几顶小帐篷
    Fold("k", ((5.7, 92.5, .03, .05, 0, 0), (5.5, 89.5, .12, 1.0, .08, .28), (5.1, 85, .15, 3.0, .16, .32), (4.8, 78.3, .15, 5.6, .20, .36)), 1),
    Fold("k", ((-5.1, 91.5, .03, .05, 0, 0), (-4.9, 88.5, .12, 1.0, .08, .30), (-4.5, 84, .15, 3.0, .16, .34), (-4.2, 78.3, .15, 5.4, .20, .40)), -1),
    Fold("k", ((.3, 83.2, .03, .04, 0, 0), (.1, 81.2, .10, .5, .06, .30), (-.3, 78.3, .14, 1.4, .10, .48)), 1),
    Fold("k", ((8.9, 82.0, .03, .04, 0, 0), (8.7, 80.4, .10, .4, .06, .30), (8.3, 78.3, .14, 1.0, .10, .48)), 1),
    Fold("k", ((-9.6, 82.6, .03, .04, 0, 0), (-9.4, 80.8, .10, .4, .06, .30), (-9.0, 78.3, .14, 1.1, .10, .48)), -1),
)

REF = B.Body()
DOWN = (7.0, 64.0, 4.0)                 # 站姿里肩、上臂、小臂各转多少度，和 rig.pose("stand") 一致


@dataclass(frozen=True)
class Style:
    """尺寸是厘米。"""
    band: float = 3.0                   # 门襟宽
    hem: float = 5.0                    # 下摆罗纹高
    cuff: float = 7.0                   # 袖口罗纹长
    over: float = 5.8                   # 袖口盖过手腕多少
    thick: float = 0.5                  # 布厚
    raise_: float = 0.18                # 罗纹比大身厚出多少
    drop: float = 5.6                   # 袖窿缝往下多远还有一道平行的缝，0 不要
    buttons: tuple = (116.7, 107.5, 97.8, 88.5, 79.9)     # 五颗扣子的高度
    pocket: tuple = (1.5, 1.4, 12.8, 16.0, 2.4)           # 贴袋：前边离门襟缝、底边离下摆缝、宽、前边高、袋口往侧面斜下多少；() 不要
    main: str = "#504F58"
    light: str = "#605F6A"
    deep: str = "#33323D"               # 折痕最深处
    line: str = "#24232C"               # 缝线、窄缝
    inside: str = "#45424C"             # 里面
    wood: str = "#4A3A34"               # 扣子
    shade: str = "#C8C3D2"              # 背光面乘的颜色
    ink: str = "#1F1D27"
    # 下面几项默认不起作用，和原来一模一样
    sleeve: tuple = ()                  # 袖管粗细另给一张表（行同 SLEEVE）
    wrist: tuple = ()                   # 袖口罗纹的四个半径另给（同 CUFF）
    back: tuple = ()                    # 前襟往后收，贴近衬衫：((高度, 几厘米), …)，侧面才看得见里面的衬衫和裙子
    pile: tuple = ()                    # 堆褶的控制线另给一张表（同 PILE），画的影子跟着挪
    slide: float = 0.0                  # 堆褶整个往袖口挪多少厘米（朝外、前后那大半圈；手心那面不动）
    heap: float = 1.0                   # 堆褶一鼓一陷的倍数
    fade: tuple = (7, 10, 8, 8, 3.5, 3)  # 衣身、袖子隔袖窿多远就不跟、全跟手臂，见 follow。肩头那两个（第四、第六）太窄，回到 T 姿肩头的面会折过来，侧面看是一块黑
    near: float = .22                   # 垂手站着时袖子手心侧离衣身至少多远；负的是许它陷进去几厘米，手臂张开时布才坠得下来
    tilt: float = 0.0                   # 罗纹垂得比手臂直：朝外那侧的缝往手那边、手心那侧往回各多少厘米
    tone: float = 1.0                   # 衣身折影深浅的倍数
    melt: float = 0.0                   # 衣身折影的齐边化开多宽（软边宽度的几成），0 是原来的齐边
    knit: float = 1.0                   # 针织纹理深浅的倍数
    puff: float = 1.0                   # 贴袋鼓出来的倍数


# ---- 小工具 --------------------------------------------------------------------------------------------
def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def step(x, a, b):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def arc(P):
    return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])


def along(P, u):
    """折线上按弧长比例取点。"""
    L = arc(P)
    return np.stack([np.interp(np.asarray(u) * L[-1], L, P[:, k]) for k in range(P.shape[1])], -1)


def curve(P, n=400, extra=None):
    """过点的光滑曲线；extra 是跟着点走的附加列，一起插值。"""
    P = np.asarray(P, float)
    t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1) ** .5)])
    u = np.linspace(0, t[-1], n)
    c = CubicSpline(t, P, axis=0, bc_type="natural")(u)
    return c if extra is None else (c, PchipInterpolator(t, extra, axis=0)(u))


def vnormals(v, f):
    """顶点法线（角度加权由面积代替，网格均匀时够用）。"""
    n = np.zeros_like(v)
    q = np.array([list(k) + [k[-1]] * (4 - len(k)) for k in f])
    c = np.cross(v[q[:, 2]] - v[q[:, 0]], v[q[:, 3]] - v[q[:, 1]])
    t = q[:, 2] == q[:, 3]
    c[t] = np.cross(v[q[t, 1]] - v[q[t, 0]], v[q[t, 2]] - v[q[t, 0]])
    for i in range(4):
        m = ~t if i == 3 else slice(None)
        np.add.at(n, q[m, i], c[m])
    return unit(n)


# ---- 站姿的手臂 -----------------------------------------------------------------------------------------
def stand():
    """站姿里左臂各骨的 4×4 形变矩阵（厘米）。"""
    out, M4 = {}, np.eye(4)
    for name, deg in zip(("Shoulder", "Arm", "ForeArm"), DOWN):
        h = M4 @ np.array([*np.array(REF.joints[name]) * 100, 1])
        a = np.radians(deg)
        R = np.eye(4)
        R[0, 0], R[0, 2], R[2, 0], R[2, 2] = np.cos(a), np.sin(a), -np.sin(a), np.cos(a)
        R[:3, 3] = h[:3] - R[:3, :3] @ h[:3]
        M4 = R @ M4
        out["Left" + name] = M4
    out["LeftHand"] = M4
    return out


_S = stand()
ARM0 = (_S["LeftArm"] @ np.array([*np.array(REF.joints["Arm"]) * 100, 1]))[:3]
ELBOW = (REF.joints["ForeArm"][0] - REF.joints["Arm"][0]) * 100
WRIST = (REF.joints["Hand"][0] - REF.joints["Arm"][0]) * 100
A0, A1 = np.radians(DOWN[0] + DOWN[1]), np.radians(sum(DOWN))


def axis(s):
    """手臂中轴和朝外方向（离开身体、斜向上）。"""
    s = np.asarray(s, float)
    d0, d1 = np.array([np.cos(A0), 0, -np.sin(A0)]), np.array([np.cos(A1), 0, -np.sin(A1)])
    w = 1 / (1 + np.exp(-(s - ELBOW) / 1.5))
    c = (ARM0 + s[..., None] * d0) * (1 - w[..., None]) + (ARM0 + ELBOW * d0 + (s[..., None] - ELBOW) * d1) * w[..., None]
    a = A0 + (A1 - A0) * w
    return c, np.stack([np.sin(a), 0 * a, np.cos(a)], -1)


def ring(phi, s, r, n=2.2):
    """绕手臂一圈：phi 0 外侧、90 前、180 内侧、270 后（度）；r 是 (外, 内, 前, 后)，可以是数组。"""
    c, O = axis(s)
    a = np.radians(phi)
    ca, sa = np.cos(a), np.sin(a)
    e = 2 / n
    u = np.where(ca > 0, r[0], r[1]) * np.sign(ca) * np.abs(ca) ** e
    v = np.where(sa > 0, r[2], r[3]) * np.sign(sa) * np.abs(sa) ** e
    return c + O * u[..., None] + np.array([0, -1.0, 0]) * v[..., None]


_SL = [PchipInterpolator(SLEEVE[:, 0], SLEEVE[:, k]) for k in range(1, 5)]


@lru_cache(8)
def _tube(rows):
    t = np.array(rows, float)
    return t, [PchipInterpolator(t[:, 0], t[:, k]) for k in range(1, 5)]


def sleeve_r(s, rows=()):
    t, f = _tube(rows) if rows else (SLEEVE, _SL)
    s = np.clip(s, t[0, 0], t[-1, 0])
    return [q(s) for q in f]


def given(st, name):
    """后加的那几个字段。借底形去用的（战斗装的风衣）给的不是 Style，没写就按默认。"""
    return getattr(st, name, getattr(Style, name))


def lean(st, phi, s):
    """罗纹比手臂更竖直：袖口缝朝外那侧往手那边滑、手心那侧往回缩，往上到肘子下面慢慢没了。"""
    return given(st, "tilt") * np.cos(np.radians(phi)) * step(s, 27, CUFF_S)


# ---- 底形 ----------------------------------------------------------------------------------------------
class Grid:
    """外层左半边的编号。body[i,j]，-1 是袖窿缺口；slv[k,m]，第 0 圈就是袖窿。"""

    def __init__(self):
        n, G = 0, -np.ones((TOP + 1, J + 1), int)
        for i in range(TOP + 1):
            for j in range(J + 1):
                if i > LOW and JB < j < JF:
                    continue
                if i == TOP and j >= JF:
                    G[i, j] = G[i, BACK_N - (j - JF)]          # 肩线前后共用
                    continue
                G[i, j] = n
                n += 1
        R = np.empty((RINGS + 1, M), int)
        R[0] = [G[LOW, j] for j in range(JB, JF)] + [G[i, JF] for i in range(LOW, TOP)] + [G[i, JB] for i in range(TOP, LOW, -1)]
        for k in range(1, RINGS + 1):
            R[k] = np.arange(n, n + M)
            n += M
        self.body, self.slv, self.n = G, R, n
        F = [[G[i, j], G[i + 1, j], G[i + 1, j + 1], G[i, j + 1]] for i in range(TOP) for j in range(J)
             if i < LOW or j < JB or j >= JF]
        self.nb = len(F)
        F += [[R[k, m], R[k + 1, m], R[k + 1, (m + 1) % M], R[k, (m + 1) % M]] for k in range(RINGS) for m in range(M)]
        self.F = F


def fair(n, tri, pins):
    """二阶差分最小的曲面。tri: (a, b, c, 权重)；pins: (点号, 位置, 权重)。"""
    a, b, c, w = [np.array(q) for q in zip(*tri)]
    r, w = np.arange(len(a)), np.sqrt(w)
    D = sp.csr_matrix((np.concatenate([w, -2 * w, w]), (np.tile(r, 3), np.concatenate([a, b, c]))), shape=(len(a), n))
    i, P, q = np.array([p[0] for p in pins]), np.array([p[1] for p in pins], float), np.array([p[2] for p in pins], float)
    rhs = np.zeros((n, 3))
    np.add.at(rhs, i, P * q[:, None])
    return splu((D.T @ D + sp.csr_matrix((q, (i, i)), shape=(n, n)) + sp.eye(n) * 1e-9).tocsc()).solve(rhs)


_SEC = PchipInterpolator(SECT[:, 0], SECT[:, 1:])


def section(z):
    """高度 z 的横截面，从后中到门襟缝的密点。"""
    q = _SEC(z)
    pts = q[1:].reshape(-1, 2)
    c = curve(np.concatenate([[pts[0] * [-1, 1]], [[0, q[0]]], pts]), 900)
    c = c[np.argmin(np.abs(c[:, 0])):]
    c[0] = 0, q[0]
    return np.concatenate([c, np.full((len(c), 1), z)], 1)


_PL = CubicSpline(PILE[:, 0], np.concatenate([PILE[:-1, 1:], PILE[:1, 1:]]), axis=0, bc_type="periodic")


@lru_cache(8)
def _line(rows):
    t = np.array(rows, float)
    return CubicSpline(t[:, 0], np.concatenate([t[:-1, 1:], t[:1, 1:]]), axis=0, bc_type="periodic")


def slide(st, phi):
    return given(st, "slide") * step(np.abs((np.asarray(phi, float) + 180) % 360 - 180), 178, 118)


def pile(phi, st):
    """堆褶的控制线在角度 phi 处的 (唇, 窝, 棱, 唇鼓, 窝深, 棱鼓)。"""
    rows = given(st, "pile")
    q = np.moveaxis((_line(rows) if rows else _PL)((np.asarray(phi, float) + 180) % 360 - 180), -1, 0)
    return np.concatenate([q[:3] + slide(st, phi), q[3:] * given(st, "heap")])


def moved(st, phi):
    """角度 phi 处的窝比原来挪了多少。"""
    return pile(phi, st)[1] - _PL((phi + 180) % 360 - 180)[1]


def heap(phi, s, st):
    """堆褶让袖子在 (phi, s) 处鼓出去多少（窝是负的）。"""
    q = pile(phi, st)
    zero = np.zeros_like(q[0])
    X = np.stack([zero + 27.5, q[0], q[1], q[2], zero + CUFF_S - .7])
    Y = np.stack([zero, q[3], -q[4], q[5], zero])
    out = np.zeros(np.shape(s))
    for i in range(len(X) - 1):
        t = (s - X[i]) / (X[i + 1] - X[i])
        k = (t >= 0) & (t < 1)
        out = np.where(k, Y[i] + (Y[i + 1] - Y[i]) * step(t, 0, 1), out)
    return out


def droop(u, z):
    """下摆的弧度往上慢慢消失。u 是从后中到门襟缝的比例。"""
    return PchipInterpolator(SWAY[:, 0], SWAY[:, 1])(np.clip(u, 0, 1)) * step(z, 97, 76)


def base(st):
    """光顺的底形（没有折痕）。返回 (Grid, 位置)。"""
    g = Grid()
    G, R = g.body, g.slv
    pins, tri = [], []
    X = np.zeros((g.n, 3))

    def pin(ids, Q, w):
        for a, q in zip(ids, Q):
            X[a] = q
            pins.append((a, q, w))

    def lay(ids, P, w, tight=1.):
        """tight 大于 1 就往末尾加密。"""
        pin(ids, along(curve(P), 1 - (1 - np.linspace(0, 1, len(ids))) ** tight), w)

    z0, z1 = SECT[1, 0], SECT[-1, 0]
    c = section(z1)
    L = arc(c)
    near = lambda q: L[np.argmin(((c[:, :2] - q) ** 2).sum(1))] / L[-1]
    ub, uf = near(HOLE_B[0, :2]), near(HOLE_F[0, :2])
    top = np.concatenate([np.linspace(0, ub, JB + 1)[:-1], np.linspace(ub, uf, SIDE + 1)[:-1], np.linspace(uf, 1, SHO + 1)])
    g.cols = lambda t: np.linspace(0, 1, J + 1) * (1 - t ** 1.5) + top * t ** 1.5
    for i in range(LOW + 1):
        t = i / LOW
        X[G[i]] = along(section(z0 + (z1 - z0) * t), g.cols(t))
        X[G[i], 2] += droop(g.cols(t), z0 + (z1 - z0) * t)
        if i < LOW - 1:
            pin(G[i], X[G[i]], .6 if i else 60)
    hard = 200
    lay(G[LOW:, J], SEAM[SEAM[:, 2] >= z1], hard)
    lay(G[TOP, NECK_N::-1], NECK, hard)
    lay(G[TOP, NECK_N:JB + 1], SHOULDER, hard, 1.35)     # 肩头弯得急，点排密些
    lay(G[LOW:, JF], HOLE_F, hard)
    lay(G[LOW:, JB], HOLE_B, hard)
    lay(G[LOW, JB:JF + 1], [HOLE_B[0], CROTCH, HOLE_F[0]], hard)
    lay(G[LOW:, 0], SPINE, 20)
    # 上背：横竖两向插出 (x, z)，再落到肩胛的面上
    E = X[G[LOW:, :JB + 1]]
    u, v = np.linspace(0, 1, JB + 1)[None, :, None], np.linspace(0, 1, UP + 1)[:, None, None]
    P = E[:, :1] * (1 - u) + E[:, -1:] * u + E[:1] * (1 - v) + E[-1:] * v
    P -= E[0, 0] * (1 - u) * (1 - v) + E[0, -1] * u * (1 - v) + E[-1, 0] * (1 - u) * v + E[-1, -1] * u * v
    P[..., 1] = RectBivariateSpline(BLADE[:, 0], BLADE_X, BLADE[:, 1:], kx=3, ky=3).ev(P[..., 2], P[..., 0])
    for i in range(1, UP):
        pin(G[LOW + i, 1:JB - 3], P[i, 1:JB - 3], 1.5)
    # 袖子
    phi = 180 - (np.arange(M) - SIDE / 2) * 360 / M
    rel = X[R[0]] - ARM0
    s0 = rel[:, 0] * np.cos(A0) - rel[:, 2] * np.sin(A0)
    end = WRIST + st.over - st.cuff
    long = RINGS - STACK
    lip, dip, crest = pile(phi, st)[:3]
    wrist = given(st, "wrist") or CUFF
    g.ring_t = np.tile(s0, (RINGS + 1, 1))             # 表里的 s
    for k in range(1, RINGS + 1):
        if k <= long:
            s = s0 + (29.0 - s0) * k / long
        else:                                          # 唇、窝、棱各占一圈，中间匀开
            q = np.stack([np.full(M, 29.0), lip, dip, crest, np.full(M, CUFF_S - .5)])
            t = np.interp(k - long, [0, 2, 5, 9, STACK - 2], np.arange(5))
            i = min(int(t), 3)
            s = q[i] * (1 - t + i) + q[i + 1] * (t - i)
        r = sleeve_r(s, given(st, "sleeve"))
        if k >= RINGS - 2:                             # 最后两圈翻到罗纹上面，再收进缝里
            q, ds = [(.80, -.35), (.45, .25), (.0, -.15)][k - RINGS + 2]
            r = [a * q + (b + .12) * (1 - q) for a, b in zip(sleeve_r(s - 1, given(st, "sleeve")), wrist)]
            s = np.full(M, CUFF_S + ds)
        g.ring_t[k] = s
        P = ring(phi, s + (end - CUFF_S) * step(s, 10, 29) + lean(st, phi, s), r)
        w = hard if k >= RINGS - 1 else 8 if k >= long else np.clip((k - 1) / 6, 0, 1) ** 2 * .8
        if w:
            pin(R[k], P, w)
    g.ring_s = g.ring_t + (end - CUFF_S) * step(g.ring_t, 10, 29) + lean(st, phi, g.ring_t)
    g.phi, g.end = phi, end

    def line(ids, close=False):
        ids = list(ids) + (list(ids[:2]) if close else [])
        tri.extend((a, b, c, 1.) for a, b, c in zip(ids, ids[1:], ids[2:]))
    for i in range(TOP + 1):
        if i <= LOW:
            line(G[i])
        else:
            line(G[i, :JB + 1]), line(G[i, JF:])
        tri.append((G[i, 1], G[i, 0], G[i, 1], 0.))
    for j in range(J + 1):
        line(G[:, j] if j <= JB or j >= JF else G[:LOW + 1, j])
    for s in range(SHO + 1):
        tri.append((G[TOP - 1, NECK_N + s], G[TOP, NECK_N + s], G[TOP - 1, JF + SHO - s], 1.))
    for k in range(1, RINGS + 1):
        line(R[k], True)
    for m in range(M):
        line(R[:RINGS, m])
        if m >= SIDE:                                  # 过袖窿：肩头光滑连过去，越往腋下越是一条褶
            up = m - SIDE if m <= SIDE + UP else M - m
            a = G[min(LOW + up, TOP), JF + 1 if m <= SIDE + UP else JB - 1]
            tri.append((a, R[0, m], R[1, m], float(np.clip((X[R[0, m], 2] - 115) / 9, 0, 1))))
    return g, fair(g.n, tri, pins)



# ---- 折痕 ----------------------------------------------------------------------------------------------
class Cloth:
    """底形的密采样，把折痕表里的二维坐标落到曲面上。"""
    PHI = .115                                          # 一度大约多少厘米

    def __init__(self, g, X, N, k=6):
        self.g, self.X = g, X
        q = np.array(g.F)
        t = (np.arange(k) + .5) / k
        a, b = [c.ravel() for c in np.meshgrid(t, t, indexing="ij")]
        w = np.stack([(1 - a) * (1 - b), a * (1 - b), a * b, (1 - a) * b])
        mix = lambda A: np.einsum("wk,nwd->nkd", w, A[q]).reshape(-1, 3)
        self.P, self.N = mix(X), unit(mix(N))
        k0, m0 = np.divmod(np.arange(len(q) - g.nb), M)
        m1 = (m0 + 1) % M
        s = np.einsum("wk,nw->nk", w, np.stack([g.ring_t[k0, m0], g.ring_t[k0 + 1, m0], g.ring_t[k0 + 1, m1], g.ring_t[k0, m1]], 1)).ravel()
        phi = (g.phi[m0][:, None] - 360 / M * b[None]).ravel()
        self.at = {"s": (np.tile(np.arange(g.nb * k * k, len(self.P)), 3), cKDTree(np.concatenate([np.stack([(phi + o) * self.PHI, s], 1) for o in (-360, 0, 360)])))}
        self.P, self.N = [np.concatenate([v, v * [-1, 1, 1]]) for v in (self.P, self.N)]     # 右半边也要有，过中线的折痕才落得准
        body = np.tile(np.arange(len(self.P) // 2) < g.nb * k * k, 2)
        for c, y in (("f", -1), ("b", 1), ("k", 1)):
            i = np.nonzero(body & (self.N[:, 1] * y > .1))[0]
            self.at[c] = i, cKDTree(self.P[i] * [1, .1, 1])

    def lift(self, fold):
        """中线的密点：(位置, 法线, 切向, 指向齐边的横向, 附加列)。"""
        q, c = np.array(fold.nodes, float), fold.chart
        k = [self.PHI, 1] if c == "s" else [1, 1]
        n = max(int(arc(q[:, :2] * k)[-1] / .2), 12)
        p, e = curve(q[:, :2] * k, n, q[:, 2:])
        if c != "s":
            p = np.stack([p[:, 0], np.full(n, -1.6 if c == "f" else 1.6), p[:, 1]], 1)
        ids, tree = self.at[c]
        d, i = tree.query(p, 12)
        w = 1 / (d ** 2 + .02)
        w = (w / w.sum(1, keepdims=True))[..., None]
        P, N = (self.P[ids[i]] * w).sum(1), (self.N[ids[i]] * w).sum(1)
        for _ in range(min(24, n // 2)):                    # 采样点是一格一格的，抹平了线才不抖
            for v in (P, N):
                v[1:-1] = (v[:-2] + v[1:-1] * 2 + v[2:]) / 4
        N, T = unit(N), unit(np.gradient(P, axis=0))
        return P, N, T, unit(np.cross(N, T)) * (fold.hard or 1), e


def across(line, P, N=None, reach=4.0):
    """点落在折痕的哪儿：(哪些点够得着, 离中线多远——朝齐边为正, 该处的 (齐边宽, 另一边宽, 深, 影))。"""
    C, Nc, T, S, e = line
    d, i = cKDTree(C).query(P, distance_upper_bound=reach)
    ok = np.nonzero(np.isfinite(d))[0]
    i = i[ok]
    if N is not None:
        k = (N[ok] * Nc[i]).sum(-1) > -.1               # 贴在一起的另一层布不算
        ok, i = ok[k], i[k]
    r = P[ok] - C[i]
    ds = np.linalg.norm(C[1] - C[0]) + np.linalg.norm(C[-1] - C[-2])
    t = i + (r * T[i]).sum(-1) / max(ds / 2, 1e-6)
    k = (t > -1) & (t < len(C))                          # 过了两头的不算
    ok, i, r, t = ok[k], i[k], r[k], np.clip(t[k], 0, len(C) - 1)
    q = np.stack([np.interp(t, np.arange(len(C)), e[:, c]) for c in range(4)], 1)
    return ok, (r * S[i]).sum(-1), q


def bell(d, w):
    return np.clip(1 - (d / w) ** 2, 0, None) ** 2


def rim(g, X, n=1200):
    """袖窿一圈的密点，和每点有多靠近腋下（肩头 0，腋下 1）：越往下衣身和袖子越是折在一起的。"""
    P = along(np.concatenate([X[g.slv[0]], X[g.slv[0, :1]]]), np.linspace(0, 1, n))
    return P, 1 - step(P[:, 2], 116, 123.3)


def press(g, X, N, lines, folds):
    """折痕让底形往里陷多少。谷不能比网格还窄，不然一个点陷一个点不陷。缝上不动。"""
    h, G, R = np.zeros(len(X)), g.body, g.slv
    body = np.zeros(len(X), bool)
    body[G[G >= 0]] = True
    arm = ~body
    arm[R[0]] = True
    for line, f in zip(lines, folds):
        ids = np.nonzero(arm if f.chart == "s" else body)[0]
        ok, d, q = across(line, X[ids], N[ids])
        h[ids[ok]] += q[:, 2] * bell(d, np.maximum(np.where(d > 0, q[:, 0], q[:, 1]) * 1.3, 1.15))
    C, k = rim(g, X)
    d, i = cKDTree(C).query(X)
    h += .30 * k[i] * bell(d, np.where(arm, 2.0, .8))
    k = np.ones(len(X))
    k[G[1]], k[G[0]] = .55, 0
    k[G[G[:, J - 1] >= 0, J - 1]] *= .6
    k[G[:, J]] = 0
    k[G[TOP - 1, :NECK_N + 1]], k[G[TOP, :NECK_N + 1]] = .6, 0
    k[R[RINGS - 1]], k[R[RINGS]] = .5, 0
    return h * k


def apart(g, X, st, gap=.22):
    """站着时袖子贴着衣身：把袖子里侧推到衣身（和贴袋）外面留一丝缝，两层布才不会咬在一起。
    腋下往下几厘米身子和胳膊本来就叠着，那儿不推，各包各的，手一抬衬衫才不会露出来。"""
    G, R = g.body, g.slv
    f = np.array([q for q in g.F[:g.nb] if X[q][:, 0].min() > 9 and X[q][:, 2].max() < 122])
    t = (np.arange(5) + .5) / 5
    a, b = [c.ravel() for c in np.meshgrid(t, t, indexing="ij")]
    w = np.stack([(1 - a) * (1 - b), a * (1 - b), a * b, (1 - a) * b])
    N = vnormals(X, g.F[:g.nb])
    P, N = [np.einsum("wk,nwd->nkd", w, A[f]).reshape(-1, 3) for A in (X, N)]
    N, X = unit(N), X.copy()
    if st.pocket:
        z0 = SECT[1, 0] + st.pocket[1]
        P += N * (.55 * step(P[:, 1], 3.5, 1.5) * step(P[:, 2], z0 - 1, z0) * step(P[:, 2], z0 + st.pocket[3] + .5, z0 + st.pocket[3] - .5))[:, None]
    tree = cKDTree(P)
    far = step(X[R[1:], 2], 107.5, 104)
    inner = np.abs((g.phi + 180) % 360 - 180) > 60
    for _ in range(6):
        d, i = tree.query(X[R[1:]])
        s = ((X[R[1:]] - P[i]) * N[i]).sum(-1)
        push = (np.clip(gap - s, 0, 2) * far * (d < 2.5) * inner)[..., None] * N[i]
        for _ in range(2):
            p = np.concatenate([0 * push[:1], push, 0 * push[:1]])
            push = np.where(np.abs(push).sum(-1, keepdims=True) > 0, push, (p[:-2] + p[2:] + np.roll(push, 1, 1) + np.roll(push, -1, 1)) / 4)
        X[R[1:RINGS]] += push[:-1]
    return X


def links(F, n):
    """网格上相邻点的平均算子。"""
    f = np.array(F)
    ab = np.concatenate([f[:, [k, (k + 1) % 4]] for k in range(4)])
    A = sp.csr_matrix((np.ones(len(ab)), ab.T), shape=(n, n))
    A = (A + A.T).sign()
    return sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A


def shading(g, X0, X1, relief=.2, front=.5):
    """打光用的法线：大形看光顺的底形 X0，折痕（X1）只露两成，明暗交界才干净；堆褶按真形。
    前襟窄窄一条斜着绕过胸侧，整片都卡在明暗交界上，把它的法线往正前方扳，影子就只留在腋下。
    袖窿那圈衣身和袖子各用各的，到肩头并成一个。返回 (每点法线, 袖子那面的袖窿一圈)。"""
    G, R = g.body, g.slv
    k = np.full((g.n, 1), relief)
    k[R[1:]] = (relief + (1 - relief) * step(g.ring_t[1:], 26, 30))[..., None]
    out = []
    for F in (g.F[:g.nb], g.F[g.nb:]):
        n, A = unit(vnormals(X0, F) * (1 - k) + vnormals(X1, F) * k), links(F, g.n)
        for _ in range(8):
            n = unit(n + A @ n)
        out.append(n)
    body, arm = out
    body[G[:, 0], 0] = 0
    g.turn = 1 - (1 - front) * step(np.arange(J + 1), JF - 1, JF + 6)
    for j in range(JF - 1, J + 1):
        i = G[G[:, j] >= 0, j]
        body[i, 0] *= 1 - (1 - g.turn[j]) * step(X0[i, 2], 133, 126)
    body = unit(body)
    turn = np.abs((g.phi + 180) % 360 - 180)
    arm[R[1:], 0] -= .16 * step(turn, 98, 126) * step(turn, 175, 140)       # 袖子朝着衣身的一条也归到影子里，交界不要正好卡在缝边上
    w = step(X0[R[0], 2], 115, 124)[:, None]
    both = body[R[0]] + arm[R[0]]
    a, b = body[R[0]] * (1 - w) + both / 2 * w, arm[R[0]] * (1 - w) + both / 2 * w
    n = arm
    n[G[G >= 0]] = body[G[G >= 0]]
    n[R[0]] = a
    return unit(n), unit(b)


# ---- 展平 ----------------------------------------------------------------------------------------------
def flatten(V, F, init, spine=(), rounds=30):
    """把一片布展成纸样（as-rigid-as-possible），贴图上的针脚因此处处一样大。spine 上的点横坐标钉在 0。"""
    T = np.array([t for q in F for t in ([(q[0], q[1], q[2]), (q[0], q[2], q[3])] if len(q) == 4 else [tuple(q)])])
    A, B_, C = [V[T[:, k]] for k in range(3)]
    e = unit(B_ - A)
    n = unit(np.cross(B_ - A, C - A))
    f = np.cross(n, e)
    R = np.stack([np.zeros((len(T), 2)), np.stack([((B_ - A) * e).sum(-1), np.zeros(len(T))], -1), np.stack([((C - A) * e).sum(-1), ((C - A) * f).sum(-1)], -1)], 1)
    I, J_, W, D = [], [], [], []
    for k in range(3):
        i, j, o = k, (k + 1) % 3, (k + 2) % 3
        p, q = R[:, i] - R[:, o], R[:, j] - R[:, o]
        cot = (p * q).sum(-1) / np.maximum(np.abs(p[:, 0] * q[:, 1] - p[:, 1] * q[:, 0]), 1e-6)
        I.append(T[:, i]), J_.append(T[:, j]), W.append(np.clip(cot, .05, 20) / 2), D.append(R[:, i] - R[:, j])
    I, J_, w, D = np.concatenate(I), np.concatenate(J_), np.concatenate(W), np.concatenate(D)
    N, tri = len(V), np.tile(np.arange(len(T)), 3)
    L = sp.csr_matrix((np.concatenate([w, w, -w, -w]), (np.concatenate([I, J_, I, J_]), np.concatenate([I, J_, J_, I]))), shape=(N, N))
    pin = np.zeros(N)
    pin[list(spine)] = 1e4
    eps = sp.eye(N) * 1e-7
    solve = [splu((L + sp.diags(pin) + eps).tocsc()), splu((L + eps).tocsc())]
    U = np.array(init, float)
    for _ in range(rounds):
        d = U[I] - U[J_]
        c = np.zeros((len(T), 2))
        np.add.at(c, tri, np.stack([w * (d * D).sum(-1), w * (d[:, 1] * D[:, 0] - d[:, 0] * D[:, 1])], -1))
        c = unit(c)[tri]
        r = np.stack([c[:, 0] * D[:, 0] - c[:, 1] * D[:, 1], c[:, 1] * D[:, 0] + c[:, 0] * D[:, 1]], -1) * w[:, None]
        b = np.zeros((N, 2))
        np.add.at(b, I, r), np.add.at(b, J_, -r)
        b += U * 1e-7
        U = np.stack([solve[0].solve(b[:, 0]), solve[1].solve(b[:, 1])], -1)
    return U


# ---- 外壳：门襟、罗纹、圆边、里层 -------------------------------------------------------------------------
SEW = 5                                                                    # 侧缝在腋下第几列，袖底缝接着它
IN_COL = [0, 2, 4, NECK_N, JB - 5, JB - 3, JB, JB + 3, JB + SEW, JF - 3, JF, JF + 3, JF + 5, J]          # 里层只留这些行列；肩线前后要对得上
IN_ROW = [0, 3, 6, 9, 12, 15, 18, 21, 24, LOW, LOW + 4, LOW + 7, LOW + 10, TOP]


class Net:
    """一堆点和面。src 是每个点跟着底形的哪个点走（权重从那儿来）；每片（isl）自己有一份纸样坐标，单位厘米。"""

    def __init__(self, P, N):
        self.P, self.N, self.src = [np.asarray(P, float)], [np.asarray(N, float)], [np.arange(len(P))]
        self.n, self.F, self.isl, self.uv, self.wrap, self.solid = len(P), [], [], {}, {}, []

    def add(self, P, src, N):
        P = np.asarray(P, float)
        shape = P.shape[:-1]
        ids = np.arange(self.n, self.n + int(np.prod(shape))).reshape(shape)
        self.P.append(P.reshape(-1, 3)), self.N.append(np.broadcast_to(N, P.shape).reshape(-1, 3))
        self.src.append(np.concatenate(self.src)[np.broadcast_to(src, shape).ravel()])
        self.n += ids.size
        return ids

    def lay(self, isl, ids, a, b, wrap=None):
        """纸样坐标。wrap 给一圈的周长：接缝那列在另一头还有一份。"""
        ids = np.asarray(ids).ravel()
        q = np.stack(np.broadcast_arrays(a, b), -1).reshape(-1, 2).astype(float)
        self.uv.setdefault(isl, {}).update(zip(ids.tolist(), q))
        if wrap is not None:
            self.wrap.setdefault(isl, {}).update(zip(ids.tolist(), q + [wrap, 0]))

    def face(self, q, isl):
        self.F.append([int(i) for i in q]), self.isl.append(isl)

    def strip(self, lo, hi, isl, close=False):
        n = len(lo)
        for t in range(n if close else n - 1):
            u = (t + 1) % n
            self.face([lo[t], hi[t], hi[u], lo[u]], isl)

    def zip(self, lo, hi, tl, th, isl):
        """两条疏密不同的链缝起来，tl、th 是各自的位置参数。"""
        a = b = 0
        while a < len(lo) - 1 or b < len(hi) - 1:
            up = b == len(hi) - 1 or (a < len(lo) - 1 and tl[a + 1] + tl[a] <= th[b + 1] + th[b])
            if up:
                self.face([lo[a], hi[b], lo[a + 1]], isl)
                a += 1
            else:
                self.face([lo[a], hi[b], hi[b + 1]], isl)
                b += 1

    def done(self):
        return np.concatenate(self.P), np.concatenate(self.src), np.concatenate(self.N)


def patterns(g, net):
    """后片、前片、袖片的纸样。"""
    G, R, X = g.body, g.slv, g.X
    js = JB + SEW
    col = arc(X[G[4, :]])                                                 # 大致的横向位置，当展平的起点
    ij = [(i, j) for i in range(TOP) for j in range(J) if i < LOW or j < JB or j >= JF]
    for name, take in (("back", lambda j: j < js), ("front", lambda j: j >= js)):
        F = [f for f, (_, j) in zip(g.F, ij) if take(j)]
        ids, inv = np.unique(np.array(F), return_inverse=True)
        at = {}
        for i in range(TOP + 1):
            for j in range(J + 1):
                if G[i, j] >= 0 and (j <= js if name == "back" else j >= js):
                    at.setdefault(int(G[i, j]), (i, j))
        init = np.array([[(0 if name == "back" else col[js]) - col[at[int(k)][1]], X[k, 2]] for k in ids])
        U = flatten(X[ids], inv.reshape(-1, 4).tolist(), init, [np.nonzero(ids == G[i, 0])[0][0] for i in range(TOP + 1)] if name == "back" else ())
        if name == "front":                                                # 门襟缝下段摆竖直
            a, b = [U[np.nonzero(ids == G[i, J])[0][0]] for i in (0, LOW)]
            t = np.arctan2(b[0] - a[0], b[1] - a[1])
            U = (U - a) @ np.array([[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]])
        net.lay(name, ids, U[:, 0], U[:, 1])
    # 袖片从袖底缝剪开
    m = (np.arange(M + 1) + SEW) % M
    V = X[R[:, m]].reshape(-1, 3)
    n = M + 1
    F = [[k * n + t, (k + 1) * n + t, (k + 1) * n + t + 1, k * n + t + 1] for k in range(RINGS) for t in range(M)]
    w = arc(np.concatenate([X[R[20]], X[R[20, :1]]]))
    a = np.interp(np.arange(M + 1), np.arange(M + 1), w)
    s = np.concatenate([g.ring_s, g.ring_s[:, :1]], 1)[:, np.r_[m[:-1], m[0]]]
    U = flatten(V, F, np.stack([np.broadcast_to(a, s.shape), -s], -1).reshape(-1, 2)).reshape(RINGS + 1, n, 2)
    q = U[-1, -1] - U[-1, 0]                                              # 袖口摆水平
    t = -np.arctan2(q[1], q[0])
    U = (U - U[-1, 0]) @ np.array([[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]])
    net.lay("sleeve", R[:, m[:-1]], U[:, :-1, 0], U[:, :-1, 1])
    net.wrap["sleeve"] = {int(i): U[k, -1] for k, i in enumerate(R[:, SEW])}


def shell(st, g, X, N, sink):
    """在外层 X（底形 + 折痕）上接门襟、下摆、袖口、圆边和里层。N 是底形法线，sink 是每点折痕往里陷了多深。"""
    G, R = g.body, g.slv
    Nx, cap = shading(g, g.X, X)
    X = apart(g, X, st, st.near)
    # 下摆收口上下的法线别一会儿朝天一会儿朝地，不然明暗交界会在那儿打折
    for i in range(5):
        q = G[i]
        Nx[q, 2] = Nx[q, 2] * (i / 5) + .04 * (1 - i / 5)
    Nx = unit(Nx)
    net = Net(X, Nx)
    net.own = {("sleeve", int(i)): n for i, n in zip(R[0], cap)}
    ij = [(i, j) for i in range(TOP) for j in range(J) if i < LOW or j < JB or j >= JF]
    for k, f in enumerate(g.F):
        net.face(f, "sleeve" if k >= g.nb else "back" if ij[k][1] < JB + SEW else "front")
    patterns(g, net)
    cols = g.cols(0)
    # 下摆罗纹三行：离缝 .4、2.6、4.65
    H, zs = [], SECT[1, 0]
    drop = (.42, st.hem * .52, st.hem - .35)
    for dz, out in zip(drop, (st.raise_, st.raise_ + .04, st.raise_)):
        P = along(section(zs - dz), cols)
        t = np.gradient(P, axis=0)
        n = unit(np.stack([-t[:, 1], t[:, 0], 0 * t[:, 0]], -1))
        n[0] = 0, 1, 0
        P[:-1] += n[:-1] * out
        P[:, 2] += droop(cols, zs - dz)
        H.append((net.add(P, G[0], unit(n * np.stack([g.turn, 1 + 0 * g.turn, g.turn], -1) + [0, 0, .04])), P, n))
    H0, H1, H2 = [h[0] for h in H]
    net.strip(H0, G[0], "hem"), net.strip(H1, H0, "hem"), net.strip(H2, H1, "hem")
    ha = -arc(H[1][1])                                                 # 从外面看，后中往左边走
    for q, b in zip((G[0], H0, H1, H2), (0, *drop)):
        net.lay("hem", q, ha, -b)
    # 门襟：缝的走向、横过去的方向、朝外的方向
    low = [np.array([*_SEC(z)[9:11], z]) for z in OPEN[:7, 2]]
    ref = np.concatenate([low, SEAM, NECK[1:]])
    D, tr = OPEN - ref, arc(ref)
    seam = np.concatenate([[H2[J], H1[J], H0[J]], G[:, J], G[TOP, NECK_N - 1::-1]])
    P0 = np.concatenate(net.P)[seam]
    fine = curve(ref, 1200)
    tf = arc(fine) * tr[-1] / arc(fine)[-1]
    u = tf[np.argmin(((P0[:, None] - fine[None]) ** 2).sum(-1), 1)]
    T = np.gradient(P0, axis=0)
    T[-1] = -1, 0, 0
    T = unit(T)
    A = PchipInterpolator(tr, D, axis=0)(u)
    A = unit(A - T * (A * T).sum(-1, keepdims=True))
    A[-1, 0] = 0
    Nb = unit(np.cross(T, A))
    at = lambda c, h, q=slice(None): P0[q] + A[q] * c + Nb[q] * h
    w, rs = st.band, st.raise_
    Pa, Pb = at(.30, rs + .02), at(w - .22, rs)
    Pb[0] = at(w - .42, rs, 0) + T[0] * .12                         # 下角稍微抹圆
    A0_, A1_ = net.add(Pa, seam, Nb), net.add(Pb, seam, Nb)
    net.strip(A0_, seam, "band"), net.strip(A1_, A0_, "band")
    sa = (arc(P0) + arc(Pb)) / 2
    for q, b in ((seam, 0), (A0_, .30), (A1_, w - .22)):
        net.lay("band", q, sa, b)
    # 圆边：外沿 -> 中间 -> 里沿，从后中下摆一路走到后颈中点
    n2, P2 = H[2][2], H[2][1]
    down = np.array([0, 0, -1.0])
    L0 = np.concatenate([H2, [A0_[0]], A1_])
    e1 = np.concatenate([P2 + down * .30 - n2 * .24, [at(.30, -.08, 0) + down * .30, at(w - .16, -.08, 0) + down * .16], at(w, -.08)[1:]])
    e2 = np.concatenate([P2 + down * .02 - n2 * st.thick, [at(.30, -.36, 0) + down * .02, at(w - .42, -.36, 0) + T[0] * .1], at(w - .24, -.36)[1:]])
    sr = np.concatenate([G[0], [seam[0], seam[0]], seam[1:]])
    n1 = np.concatenate([n2 * .5 + down, [Nb[0] * .5 + down, Nb[0] * .4 + A[0] + down], Nb[1:] * .4 + A[1:]])
    L1, L2 = net.add(e1, sr, unit(n1)), net.add(e2, sr, np.concatenate([-n2, -Nb[:1], -Nb]))
    net.strip(L1[:J + 1], L0[:J + 1], "hem"), net.strip(L1[J:], L0[J:], "band")
    net.lay("hem", L1[:J + 1], ha, -drop[2] - .42)
    net.lay("band", L1[J:J + 3], np.array([-.4, -.4, -.3]), np.array([0, .3, w + .05])), net.lay("band", L1[J + 3:], sa[1:], w + .12)
    net.strip(L2[:J + 1], L1[:J + 1], "in_hem"), net.strip(L2[J:], L1[J:], "in_band")
    # 里层：疏一半的网，躲开折痕最深的地方
    I, hide = -np.ones((len(IN_ROW), len(IN_COL)), int), np.zeros((len(IN_ROW), len(IN_COL)))
    for a, i in enumerate(IN_ROW):
        for b, j in enumerate(IN_COL):
            if G[i, j] < 0:
                continue
            if i == TOP and j >= JF:
                c = IN_COL.index(BACK_N - (j - JF))
                I[a, b], hide[a, b] = I[a, c], hide[a, c]
                continue
            near = G[max(i - 3, 0):i + 4, max(j - 2, 0):j + 3]
            p, n = g.X[G[i, j]], N[G[i, j]]
            hide[a, b] = step(p[0], 9, 13) * step(p[2], 115, 123)            # 肩头里面看不见
            d = st.thick * (1 - .7 * hide[a, b]) + max(0, sink[near[near >= 0]].max())
            I[a, b] = net.add((p - n * d)[None], G[i, j], -n)[0]
    cut = IN_COL.index(JB + SEW)
    for a in range(len(IN_ROW) - 1):
        for b in range(len(IN_COL) - 1):
            q = [I[a, b], I[a, b + 1], I[a + 1, b + 1], I[a + 1, b]]
            if hide[a:a + 2, b:b + 2].min() > .55:                             # 肩头不垫里子，地方全让给衬衫
                continue
            if min(q) >= 0 and not (IN_ROW[a] >= LOW and JB <= IN_COL[b] < JF):
                net.face(q, "in_back" if b < cut else "in_front")
    for a, i in enumerate(IN_ROW):
        for b, j in enumerate(IN_COL):
            for name, ok in (("back", b <= cut), ("front", b >= cut)):
                if ok and I[a, b] >= 0:
                    net.lay("in_" + name, [I[a, b]], *net.uv[name][int(G[i, j])])
    cj = IN_COL.index(NECK_N)
    net.zip(I[0], L2[:J + 1], IN_COL, np.arange(J + 1), "in_hem")
    chain = np.concatenate([I[:, -1], I[-1, cj - 1::-1]])
    tc = np.concatenate([[J + 5 + i for i in IN_ROW], [J + 5 + TOP + NECK_N - j for j in IN_COL[cj - 1::-1]]])
    net.zip(chain, L2[J:], tc, np.arange(J, len(L2)), "in_band")
    net.lay("in_hem", L1[:J + 1], ha, -.4), net.lay("in_hem", L2[:J + 1], ha, 0), net.lay("in_hem", I[0], ha[IN_COL], st.hem - .2)
    net.lay("in_band", L1[J:J + 3], np.array([-.4, -.4, -.3]), np.array([w, w - .3, -.3])), net.lay("in_band", L1[J + 3:], sa[1:], -.3)
    net.lay("in_band", L2[J:J + 2], 0, np.array([w, w - .3])), net.lay("in_band", L2[J + 2:], sa, 0)
    net.lay("in_band", chain, sa[tc - J - 2], w)
    # 袖口罗纹
    cut = (np.arange(M) - SEW) % M
    wrist = st.wrist or CUFF
    rad = lambda ph: unit(ring(ph, np.full(len(ph), g.end + 3.), [r * 1.1 for r in wrist]) - ring(ph, np.full(len(ph), g.end + 3.), [r * 1.0 for r in wrist]))

    def up(s, dr, ph=g.phi):
        """罗纹的一圈，拇指根那边撑开一点、边往回收一点。"""
        t = bell(ph - 95, 65)
        return ring(ph, s + lean(st, ph, CUFF_S) - TILT * t * step(s - g.end, 1.5, st.cuff), [r + dr for r in wrist]) + rad(ph) * (THUMB * t * step(s - g.end, 1.5, st.cuff - 2))[:, None]
    end = np.array([np.cos(A1), 0, -np.sin(A1)])
    C, cb = [R[RINGS]], [.35, 0, -3.0, -st.cuff + .35, -st.cuff - .05, -st.cuff - .4]
    for s, dr, n in ((.35, rs, rad(g.phi)), (3.4, rs - .1, rad(g.phi)), (st.cuff - .35, rs, rad(g.phi)), (st.cuff, -.08, unit(rad(g.phi) * .5 + end)), (st.cuff - .3, -.36, -rad(g.phi))):
        C.append(net.add(up(g.end + s, dr), R[RINGS], n))
    P = up(g.end + 3.4, rs)[np.r_[SEW:M, 0:SEW + 1]]
    ca = arc(P)
    for k in range(4):
        net.strip(C[k], C[k + 1], "cuff", True)
    for k in range(5):
        net.lay("cuff", C[k], ca[cut], cb[k], ca[-1])
    net.strip(C[4], C[5], "cuff_in", True)
    net.lay("cuff_in", C[4], ca[cut], .4, ca[-1]), net.lay("cuff_in", C[5], ca[cut], 0, ca[-1])
    half = np.arange(0, M, 2)
    prev, tp, b = C[5], np.arange(M + 1), 0
    for s, dr in ((2.5, -st.thick), (-1.5, -st.thick), (-5, -.7)):             # 最里一圈收短收细：弯肘时才不会从外层顶出来
        r = net.add(up(g.end + s, dr, g.phi[half]), R[RINGS, half], -rad(g.phi[half]))
        if len(prev) == M:
            net.zip(np.append(prev, prev[0]), np.append(r, r[0]), tp, np.append(half, M), "cuff_in")
        else:
            net.strip(prev, r, "cuff_in", True)
        prev, b = r, s - st.cuff + .3
        net.lay("cuff_in", r, ca[cut[half]], b, ca[-1])
    g.ids = dict(H=np.stack([H0, H1, H2]), seam=seam, A0=A0_, A1=A1_, L0=L0, L1=L1, L2=L2, I=I, C=np.stack(C), sa=sa, ha=ha)
    if st.pocket:
        pocket(st, g, net, Nx)
    return net


# ---- 贴袋和扣子 -------------------------------------------------------------------------------------------
RIB = 2.5                                                                  # 袋口罗纹宽
ROUND = (.5, 2.0)                                                          # 贴袋下面两个角多圆：前、后


def pouch(st, u):
    """袋口在 u 处多高。"""
    _, _, w, h, slant = st.pocket
    return h - slant * np.clip(u / w, 0, 1)


def pocket(st, g, net, Nx):
    """在前片的纸样上画贴袋，再落回曲面往外鼓。袋口张着，里面翻进去一层。"""
    x0, y0, w, h, _ = st.pocket
    at = net.uv["front"]
    ids = np.array([i for i, q in at.items() if q[1] < y0 + h + 6])
    uv = np.array([at[i] for i in ids])
    on, near = LinearNDInterpolator(uv, np.concatenate([g.X[ids], g.N[ids], Nx[ids]], 1)), cKDTree(uv)
    U = np.array([0, .12, .36, 2.4, 4.6, 6.8, 8.8, w - 2, w - 1, w - .36, w - .12, w])
    n = len(U) - 1
    low = np.array([0, .12, .36, 1.0, 2.0])
    top = pouch(st, U)
    V = np.concatenate([np.tile(low[:, None], n + 1), low[-1] + (top - RIB - low[-1]) * np.array([.35, .7, 1])[:, None], [top - RIB / 2, top - .25, top]])
    U = np.broadcast_to(U, V.shape)
    edge = np.minimum(np.minimum(U, w - U), V)                             # 离三条缝边多远；袋口那边是开的
    t = np.clip(U / w, 0, 1)
    lift = np.interp(edge, [0, .12, .36, 2.5], [-.12, .28, .44, .50]) + .75 * np.interp(t, [0, .32, .7, 1], [0, 1, .15, 0]) * step(V, top - 10, top) * step(edge, .05, 1.5)
    lift = np.where(lift > 0, lift * st.puff, lift)
    a, b = U.copy(), V.copy()
    for c, r, sgn in ((ROUND[0], ROUND[0], -1), (w - ROUND[1], ROUND[1], 1)):       # 方角摊成圆角
        x, y = (U - c) * sgn, r - V
        k = (x > 0) & (y > 0)
        q = np.maximum(x, y) / np.maximum(np.hypot(x, y), 1e-9)
        a, b = np.where(k, c + sgn * x * q, a), np.where(k, r - y * q, b)

    def put(a, b, d):
        q = on(np.stack([x0 + a, y0 + b], -1))
        return q[..., :3] + q[..., 3:6] * d[..., None], q[..., 3:6], q[..., 6:], ids[near.query(np.stack([x0 + a, y0 + b], -1))[1]]
    P, N, S, src = put(a, b, lift)
    m = np.arange(P.shape[0] * P.shape[1]).reshape(P.shape[:2])
    local = [[m[i, j], m[i, j + 1], m[i + 1, j + 1], m[i + 1, j]] for i in range(m.shape[0] - 1) for j in range(n)]
    own = vnormals(P.reshape(-1, 3), local).reshape(P.shape)
    q = np.array([net.add(P[i], src[i], unit(S[i] + own[i] - N[i])) for i in range(len(P))])
    for i in range(len(q) - 1):
        net.strip(q[i, ::-1], q[i + 1, ::-1], "pocket")
    wide = lambda x, hi: np.where(x < .2, x * 3.5 - .42, np.where(x > hi - .2, hi + .42 - (hi - x) * 3.5, x))     # 侧壁在贴图上也要有地方
    net.lay("pocket", q, wide(U, w) + a - U, np.where(V < .2, V * 3.5 - .42, V) + b - V)
    prev = q[-1]
    for k, (dv, d) in enumerate(((.04, np.maximum(lift[-1] - .38, -.16)), (2.4, np.full(n + 1, .05)))):
        P, N, S, src = put(U[-1], top - dv, d)
        r = net.add(P, src, unit(-N + [0, 0, .6]))
        net.strip(prev[::-1], r[::-1], "pocket_in")
        net.lay("pocket_in", r, U[-1], -dv)
        if not k:
            net.lay("pocket_in", prev, U[-1], .3)
        prev = r


def spots(st, g, net):
    """扣子在门襟正中的位置：(中心, 往上, 朝前中, 朝外, 从下摆数起多长, 跟着哪个点)。"""
    P = np.concatenate(net.P)
    a, b = P[g.ids["A0"]], P[g.ids["A1"]]
    C = a + (b - a) * (st.band / 2 - .30) / (st.band - .52)
    n, out = int(np.argmax(C[:, 2])), []
    for z in st.buttons:
        t = np.interp(z, C[:n, 2], np.arange(n))
        i = int(t)
        T = unit(C[i + 1] - C[i])
        A = b[i] - a[i]
        A = unit(A - T * (A @ T))
        out.append((C[i] + (C[i + 1] - C[i]) * (t - i), T, A, np.cross(T, A), float(np.interp(t, np.arange(len(C)), g.ids["sa"])), g.ids["A0"][int(round(t))]))
    return out


KNOB = np.array([[.86, -.06, 1.15], [.875, .24, .93], [.74, .36, .76], [.60, .29, .60]])     # 扣子的侧面：半径、高、贴图上的半径


def knobs(st, g, net, n=14):
    th = np.arange(n) * 2 * np.pi / n
    for c, T, A, O, _, src in spots(st, g, net):
        d = np.cos(th)[:, None] * A + np.sin(th)[:, None] * T
        q = [net.add(c + d * r + O * h, src, unit(d * k + O * (1 - k * .6))) for (r, h, _), k in zip(KNOB, (1, .8, .15, -.25))]
        mid = net.add((c + O * .27)[None], src, O[None])
        for lo, hi, (_, _, ra), (_, _, rb) in zip(q, q[1:], KNOB, KNOB[1:]):
            net.strip(hi, lo, "button", True)
        for r, (_, _, k) in zip(q, KNOB):
            net.lay("button", r, np.cos(th) * k, np.sin(th) * k)
        net.lay("button", mid, 0, 0)
        for i in range(n):
            net.face([mid[0], q[-1][i], q[-1][(i + 1) % n]], "button")
        net.solid.append(np.concatenate([*q, mid]))


# ---- 权重和反推 T 姿 --------------------------------------------------------------------------------------
BONES = ["Hips", "Spine", "Spine1", "Spine2", "LeftShoulder", "LeftArm", "LeftForeArm", "LeftHand", "LeftUpLeg", "RightUpLeg"]


# 袖窿一圈的布跟上臂几成：高度、前侧、后侧。后侧跟得多，手往后甩时袖子才不会从后背顶出来
HOLD = np.array([[110, .35, .60], [115, .42, .80], [119, .45, .80], [122, .64, .80], [124.5, .72, .76], [127, .70, .70]])


def follow(g, X, hold=HOLD, fade=(7, 10, 8, 8, 3.5, 3), q=1.3):
    """布跟着上臂走几成：衣身上离袖窿越远越少（往前、往后、往下、肩线上各隔多远就不跟了），袖子里隔几厘米就全跟（腋下、肩头）。"""
    G, R = g.body, g.slv
    ids = np.unique(G[G >= 0])
    front = np.zeros(g.n, bool)
    front[G[:, JF:][G[:, JF:] >= 0]] = True
    rim = X[R[0]]
    e = np.where(np.sin(np.radians(g.phi)) > 0, *[np.interp(rim[:, 2], hold[:, 0], hold[:, k]) for k in (1, 2)])
    for _ in range(3):
        e = (np.roll(e, 1) + 2 * e + np.roll(e, -1)) / 4
    d, i = cKDTree(rim).query(X)
    low, top = np.clip((CROTCH[2] - X[:, 2]) / 6, 0, 1), step(rim[:, 2], 120, 126.5)
    far = np.where(front, *fade[:2]) * (1 - low) + fade[2] * low
    far = far * (1 - top[i]) + fade[3] * top[i]
    a = np.ones(g.n)
    a[ids] = (e[i] * np.clip(1 - d / far, 0, 1) ** q * step(X[:, 0], 0, 6))[ids]
    for m in range(M):
        L = arc(X[R[:, m]])
        a[R[:, m]] = 1 - (1 - e[m]) * np.exp(-L / (fade[4] * (1 - top[m]) + fade[5] * top[m])) * (1 - step(L, 10, 24))
    A = links(g.F, g.n)
    for _ in range(3):
        a = (a + A @ a) / 2
        a[G[:, 0]], a[R[RINGS - STACK:]] = 0, 1
    return a


def weights(g, P, src):
    """(点数, 骨数)。P 是站姿位置，src 是跟着底形的哪个点走。"""
    G, R = g.body, g.slv
    s = np.zeros(g.n)
    s[R] = g.ring_s
    a, s = (follow(g, g.X, fade=g.fade) if hasattr(g, "fade") else follow(g, g.X))[src], s[src]
    cuff = src >= R[RINGS].min()
    t = ((P[cuff] - ARM0) * np.array([np.cos(A1), 0, -np.sin(A1)])).sum(-1) + ELBOW * (1 - np.cos(A1 - A0))
    s[cuff] = t
    x, z = P[:, 0], P[:, 2]
    W = np.zeros((len(P), len(BONES)))
    J3 = REF.joints
    up = np.stack([step(z, J3[k][2] * 100 - r, J3[k][2] * 100 + r) for k, r in (("Spine", 6), ("Spine1", 5), ("Spine2", 5))], -1)
    sh = up[:, 2] * step(x, 3.5, 11.0) * step(z, 117, 128)
    leg = .45 * step(z, 92, 76) * step(x, 1.0, 7.0)
    W[:, 0] = (1 - up[:, 0]) * (1 - leg)
    W[:, 8] = (1 - up[:, 0]) * leg
    W[:, 1] = up[:, 0] - up[:, 1]
    W[:, 2] = up[:, 1] - up[:, 2]
    W[:, 3] = up[:, 2] - sh
    W[:, 4] = sh
    W *= 1 - a[:, None]
    fo, ha = step(s, ELBOW - 5, ELBOW + 5), .4 * step(s, WRIST - 2, WRIST + 5)
    W[:, 5] = a * (1 - fo)
    W[:, 6] = a * (fo - ha)
    W[:, 7] = a * ha
    k = np.argsort(-W, axis=1)[:, 4:]
    np.put_along_axis(W, k, 0, axis=1)
    W[W < .01] = 0
    return W / W.sum(1, keepdims=True)


def unpose(P, W):
    """站姿的点按权重倒回 T 姿。"""
    T = np.stack([_S.get(k, np.eye(4)) for k in BONES])
    Mx = np.einsum("nb,bij->nij", W, T)
    return np.linalg.solve(Mx, np.concatenate([P, np.ones((len(P), 1))], 1)[..., None])[:, :3, 0]


def rest_normals(N, W):
    """站姿的法线倒回 T 姿：游戏蒙皮拿混合矩阵直接乘法线，这里就除回去，站姿里才是设计的样子。"""
    A = np.einsum("nb,bij->nij", W, np.stack([_S.get(k, np.eye(4))[:3, :3] for k in BONES]))
    return unit(np.linalg.solve(A, N[..., None])[..., 0])


# ---- 图集 ----------------------------------------------------------------------------------------------
TEX = 2048
COARSE = {"in_back": .5, "in_front": .5, "in_hem": .6, "in_band": .6, "cuff_in": .5, "pocket_in": .5, "button": 1.8}     # 各片的精细程度，没写的是 1
TWIN = ("back", "band")                                                    # 左右各画各的；其余左右共用


def split(net):
    """按片拆顶点。返回 (每个新点对应的原点, 片名, 纸样坐标, 面)。"""
    at, src, uv, isl, F = {}, [], [], [], []
    wide = {k: max(q[0] for q in net.uv[k].values()) - min(q[0] for q in net.uv[k].values()) for k in net.wrap}
    for f, k in zip(net.F, net.isl):
        q = [net.uv[k][i] for i in f]
        over = k in net.wrap and max(c[0] for c in q) - min(c[0] for c in q) > wide[k] / 2
        out = []
        for i, c in zip(f, q):
            w = bool(over and c[0] < min(d[0] for d in q) + wide[k] / 2)
            key = (k, i, w)
            if key not in at:
                at[key] = len(src)
                src.append(i), isl.append(k), uv.append(net.wrap[k][i] if w else c)
            out.append(at[key])
        F.append(out)
    return np.array(src), np.array(isl), np.array(uv), F


@dataclass
class Cell:
    """一片在图集里的位置。纸样 (a, b) -> 像素：先减去 lo 乘 k，turn 为真再转 90 度。"""
    lo: np.ndarray
    size: tuple                         # 片自己的宽高（像素）
    k: float
    x: int = 0
    y: int = 0
    turn: bool = False

    def px(self, q):
        p = (q - self.lo) * self.k * [1, 1] + 4
        u, v = p[:, 0], self.size[1] - p[:, 1]
        if self.turn:
            u, v = self.size[1] - v, u
        return np.stack([u + self.x, v + self.y], -1)


def pack(isl, uv):
    """把各片塞进一张图：从大往小贴着天际线放，放不下就整体缩一点。"""
    names = list(dict.fromkeys(isl))
    box = {}
    for k in names:
        q = uv[isl == k]
        lo, hi = q.min(0), q.max(0)
        if k == "back":
            hi = np.array([-lo[0], hi[1]])
        box[k] = lo, hi - lo
    want = sorted([(k, t) for k in names for t in (range(2) if k == "band" else (0,))], key=lambda c: -max(box[c[0]][1]))
    for dens in np.arange(24, 8, -.25):
        sky, cells = np.zeros(TEX, int), {}
        for k, t in want:
            f = dens * COARSE.get(k, 1)
            w, h = [int(np.ceil(v * f)) + 8 for v in box[k][1]]
            best = None
            for turn in ((0, 1) if k != "back" else (0,)):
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
            cells[k, t] = Cell(box[k][0], (w, h), f, x, y, turn)
        else:
            return cells
    raise ValueError("开衫的片塞不进一张图")


@lru_cache(4)
def cells_of(st):
    """整件的排版。右半边的片最全（多了扣子），按它排，两边共用。"""
    _, isl, uv, _ = split(design(st, -1)[1])
    return pack(isl, uv)


# ---- 对外 ----------------------------------------------------------------------------------------------
@lru_cache(4)
def design(st, side=1):
    """半件衣服，都按左半边的坐标来；side = -1 时后背的折痕取镜像，左右就能不一样。"""
    g, X = base(st)
    mid = g.body[:, 0]
    X[mid, 0] = 0
    N = vnormals(X, g.F)
    N[mid, 0] = 0
    N = unit(N)
    cloth = Cloth(g, X, N)
    other = lambda f: replace(f, nodes=tuple((-n[0], *n[1:]) for n in f.nodes), hard=-f.hard) if f.chart == "k" else f
    soft = st.melt > 0
    high = lambda f, z: 1 - soft * (f.chart in "fb") * float(step(z, 127.5, 131.5))         # 肩头那两滴翻过肩线就成了侧面上的一块黑，化开的时候让它在肩线前面淡完
    cast = lambda f: f if f.chart == "s" or (st.tone, st.melt) == (1, 0) else replace(f, hard=0 if soft else f.hard, line=0. if soft else f.line, nodes=tuple((n[0], n[1], n[2] + st.melt * n[3], n[3], n[4] * high(f, n[1]), min(n[5] * st.tone, .95) * high(f, n[1])) for n in f.nodes))
    folds = tuple(cast(f) for f in FOLDS)
    both = [folds, tuple(other(f) for f in folds)][::side]
    lines = [[cloth.lift(f) for f in q] for q in both]
    h, h2 = [press(g, X, N, a, b) for a, b in zip(lines, both)]
    h[mid] = (h[mid] + h2[mid]) / 2                    # 中缝两边要陷得一样深才焊得上
    sink = h.copy()
    near = g.body[:, :3]
    sink[near] = np.maximum(h, h2)[near]
    h[g.slv[1:]] -= heap(g.phi, g.ring_t[1:], st)
    g.lines, g.folds, g.X, g.N, g.fade = lines[0], both[0], X, N, given(st, "fade")
    net = shell(st, g, X - N * h[:, None], N, np.maximum(sink, 0))
    if side < 0:
        knobs(st, g, net)
    P, src, _ = net.done()
    W = weights(g, P, src)
    for q in net.solid:                                # 扣子是硬的
        W[q] = W[q].mean(0)
    return g, net, P, unpose(P, W), W


def other(b):
    return b.replace("Left", "Right") if "Left" in b else b.replace("Right", "Left")


def even_armhole(V, N, bones, reach=2.2):
    """衣身和袖子的权重在袖窿交界，手臂一动两边的法线转得不一样，明暗会碎成几块硬边。交界那一圈的法线先抹匀。"""
    arm = sum((w for k, w in bones.items() if k[4:] in ("Arm", "ForeArm", "Hand") or k[5:] in ("Arm", "ForeArm", "Hand")), np.zeros(len(V)))
    k = np.clip(6 * arm * (1 - arm), 0, 1)
    ids, tree, out = np.nonzero(k > .02)[0], cKDTree(V), N.copy()
    for i in ids:
        j = np.array(tree.query_ball_point(V[i], reach * 2.2))
        w = np.exp(-((V[j] - V[i]) ** 2).sum(1) / (2 * reach ** 2)) * (N[j] @ N[i] > .2)
        out[i] = N[i] * (1 - k[i]) + unit((N[j] * w[:, None]).sum(0)) * k[i]
    return unit(out)


def settle(st, V, N):
    """敞开的前襟往后收：门襟附近收满，到侧面收成 0；袖子和后背不动。"""
    z, d = np.array(sorted(st.back), float).T
    lag = lambda p: PchipInterpolator(z, d)(np.clip(p[:, 2], z[0], z[-1])) * step(np.abs(p[:, 0]), 17.5, 12) * step(p[:, 1], -1, -6)
    g = np.stack([(lag(V + e) - lag(V - e)) / .2 for e in np.eye(3) * .1], -1)
    return V + lag(V)[:, None] * [0, 1, 0], unit(N - g * (N[:, 1] / np.maximum(1 + g[:, 1], .3))[:, None])


def build(b=None, st=None):
    st = st or Style()
    V, N, U, F, K, W, first = [], [], [], [], [], {}, None
    for side in (1, -1):
        g, net, P, T, w = design(st, side)
        src, isl, uv, f = split(net)
        cells = cells_of(st)
        q = np.empty((len(src), 2))
        for k in dict.fromkeys(isl):
            i = isl == k
            q[i] = cells[k, 1 if k == "band" and side < 0 else 0].px(uv[i] * ([-1, 1] if k == "back" and side < 0 else [1, 1]))
        n = net.done()[2][src]
        for i, (k, a) in enumerate(zip(isl, src)):
            n[i] = net.own.get((k, int(a)), n[i])
        v, n = T[src], rest_normals(n, w[src])
        new = np.ones(len(src), bool)                    # 后中缝上贴图也接得上的点，左右共用一个
        if side < 0:
            m = len(first)                               # 右半边多出来的（扣子）排在最后
            new[:m] = (np.abs(v[:m, 0]) > 1e-6) | (np.abs(q[:m] - first).max(1) > .01)
        first, o = q, sum(len(x) for x in V)
        at = np.where(new, o + np.cumsum(new) - 1, np.arange(len(src)))
        V.append(v[new] * [side, 1, 1]), N.append(n[new] * [side, 1, 1]), U.append(q[new])
        K.append(np.array([0. if k.startswith("in_") or k.endswith("_in") else 1. for k in isl])[new])     # 里层不描边：手往前伸时它会蹭到外层外面，描边就成了一块块黑斑
        F += [[int(at[i]) for i in (c if side > 0 else c[::-1])] for c in f]
        for i, bone in enumerate(BONES):
            W.setdefault(bone if side > 0 else other(bone), []).append((o, w[src, i][new]))
    V, N, U, K = [np.concatenate(v) for v in (V, N, U, K)]
    if st.back:
        V, N = settle(st, V, N)
    U = np.stack([U[:, 0] / TEX, 1 - U[:, 1] / TEX], -1)
    bones = {}
    for bone, q in W.items():
        w = np.zeros(len(V))
        for o, x in q:
            w[o:o + len(x)] = x
        if w.max() > 0:
            bones[bone] = w
    return [Part("cardigan", V * .01, F, "cardigan", U, .0011, st.ink, bones=bones, normals=even_armhole(V, N, bones), thin=K)]


# ---- 贴图 ----------------------------------------------------------------------------------------------
def rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255


def raster(px, tri, A, w, h):
    """把每个顶点的属性 A 铺到 h×w 的像素上。返回 (属性, 有没有布)。"""
    out, hit = np.zeros((h, w, A.shape[1]), np.float32), np.zeros((h, w), bool)
    for t in tri:
        p = px[t]
        x0, y0 = np.maximum(np.floor(p.min(0) - .5).astype(int), 0)
        x1, y1 = np.minimum(np.ceil(p.max(0) + .5).astype(int), (w - 1, h - 1))
        x, y = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
        d = (p[1, 0] - p[0, 0]) * (p[2, 1] - p[0, 1]) - (p[2, 0] - p[0, 0]) * (p[1, 1] - p[0, 1])
        if abs(d) < 1e-9:
            continue
        b = ((x - p[0, 0]) * (p[2, 1] - p[0, 1]) - (p[2, 0] - p[0, 0]) * (y - p[0, 1])) / d
        c = ((p[1, 0] - p[0, 0]) * (y - p[0, 1]) - (x - p[0, 0]) * (p[1, 1] - p[0, 1])) / d
        k = (b >= -.02) & (c >= -.02) & (b + c <= 1.02)
        out[y0:y1 + 1, x0:x1 + 1][k] = A[t[0]] + (A[t[1]] - A[t[0]]) * b[k][:, None] + (A[t[2]] - A[t[0]]) * c[k][:, None]
        hit[y0:y1 + 1, x0:x1 + 1] |= k
    return out, hit


def bump(d, w, soft=.03):
    """离线 d、半宽 w 的线，边缘约一个像素。"""
    return 1 - step(np.abs(d), w - soft, w + soft)


WALE, ROW = .48, .36                                                       # 一列针宽、一行针高


def knit(a, b):
    """平针：一列列 V，列与列之间一道细沟，每三行一道更浅的横纹。返回明暗。"""
    u = a / WALE
    x = np.abs(u - np.floor(u) - .5)                                       # 0 列中，.5 列边
    v = np.cos(2 * np.pi * (b / ROW + x * 1.1))
    g = step(x, .30, .5)
    r = b / ROW / 3
    return .42 * v * (1 - g) - 1.0 * g + .16 - .20 * step(np.abs(r - np.floor(r) - .5), .36, .5)


def rib(a, b, p, c=ROW):
    """单罗纹：一条条竖棱，中间是暗沟。返回 (棱上的明暗, 沟有多深 0–1)。"""
    x = a / p - np.floor(a / p) - .5
    g = step(np.abs(x), .27, .43)
    return np.cos(2 * np.pi * (b / c + np.abs(x) * 1.3)) * (1 - g) * .4 + np.exp(-((x + .10) / .12) ** 2), g


class Ink:
    """一片布的画布：v 是明暗（-1 最深色，0 固有色，1 亮色），dark 是影子，ink 是压上去的线。"""

    def __init__(self, a, b, k):
        self.a, self.b, self.aa = a, b, .7 / k
        self.v, self.ink, self.dark = [np.zeros(a.shape, np.float32) for _ in range(3)]

    def add(self, k, m):
        self.v += k * m

    def cover(self, m):
        """影子叠影子只取并集，不越叠越黑。"""
        self.dark = self.dark + m - self.dark * m

    def draw(self, d, w, k=1.):
        """离线 d 处压一条半宽 w 的线。"""
        self.ink = np.maximum(self.ink, k * bump(d, w, self.aa * .8))

    def sew(self, d, k=.8, lit=1.):
        """一条缝：细暗线，朝 d 大的那边翻起一线亮。"""
        self.draw(d, .045, k), self.add(.34 * lit, bump(d - .15, .05, .05)), self.cover(.22 * step(np.abs(d), .5, .03))

    def color(self, c, main="main"):
        v = np.clip(self.v * (1 - .45 * self.dark) - self.dark, -1.1, 1.)[..., None]
        col = c[main] + (c["light"] - c["main"]) * np.clip(v, 0, None) + (c["deep"] - c["main"]) * np.clip(-v, 0, None)
        return col + (c["line"] - col) * np.clip(self.ink, 0, 1)[..., None]


def crease(I, sleeve, P, N, hit, g):
    """把折痕表画到一片布上。P、N 是每个像素在底形上的位置和法线。"""
    idx = np.nonzero(hit.ravel())[0]
    Q, M_ = P.reshape(-1, 3)[idx], N.reshape(-1, 3)[idx]
    dark, ink, lit = [np.zeros(hit.size, np.float32) for _ in range(3)]
    for f, line in zip(g.folds, g.lines):
        if (f.chart == "s") != sleeve:
            continue
        sgn = np.where(Q[:, 0] < 0, -1, 1)[:, None] * [1, 0, 0] + [0, 1, 1] if f.chart != "k" else np.ones(3)
        reach = line[4][:, :2].max() * 1.2 + 1
        q = Q * sgn
        near = np.nonzero(((q > line[0].min(0) - reach) & (q < line[0].max(0) + reach)).all(1))[0]
        if not len(near):
            continue
        ok, d, e = across(line, q[near], (M_ * sgn)[near], reach)
        i, s, aa = idx[near[ok]], f.soft, I.aa
        wa, wb, _, tone = e.T
        soft = lambda d, w, s: 1 - step(d, w * (1 - .95 * s) - aa, w * (1 + .08 * s) + aa)
        m = tone * np.where(d > 0, soft(d, wa, 0 if f.hard else 1), soft(-d, wb, s)) * step(np.maximum(wa, wb), .02, .10)
        dark[i] = dark[i] + m - dark[i] * m
        if f.line:
            ink[i] = np.maximum(ink[i], f.line * step(tone, .3, .9) * bump(d - wa + .02, .05 * step(wa + wb, .05, .6), aa))
        if f.hard:                                          # 齐边外面布鼓起来，亮一线
            lit[i] = np.maximum(lit[i], tone * step(d, wa, wa + .1) * np.exp(-((d - wa) / .42) ** 2) * step(wa + wb, .2, 1.2))
    dark, ink, lit = [x.reshape(hit.shape) for x in (dark, ink, lit)]
    I.cover(dark), I.add(.30, lit * (1 - dark))
    I.ink = np.maximum(I.ink, ink)


def heaps(I, phi, s, st):
    """堆褶里的影子。"""
    for c, half, base, h, soft, tone in ARCH:
        base = base + (moved(st, c) if base < CUFF_S else 0)
        t = ((phi - c + 180) % 360 - 180) / half
        k = np.clip(1 - t * t, 0, None)
        top = base - h * k ** .75
        m = step(s, top - .05, top + .06) * (1 - step(s, base - soft * k, base + .06)) * (k > 0) * step(k, 0, .06)
        I.cover(tone * m)
        I.add(.30, step(k, .1, .5) * step(top - s, 0, .1) * np.exp(-((top - s) / .4) ** 2) * (s < top))
    for c, top, a, b, base in DELTA:
        top, base = top + moved(st, c), base + moved(st, c)
        t = (phi - c) * np.sign(c)                              # 正的朝里侧
        edge = top + np.where(t < 0, -t * a, t * b)
        I.cover(.72 * step(s, edge - .05, edge + .08) * (1 - step(s, base - .1, base + .1)))


def paint(st, path):
    g, net, _, _, _ = design(st, 1)
    c = {k: rgb(getattr(st, k)) for k in ("main", "light", "deep", "line", "inside", "wood")}
    src, isl, uv, F = split(net)
    cells = cells_of(st)
    marks = [q[4] for q in spots(st, g, net)]
    G, R, X = g.body, g.slv, g.X
    base = np.concatenate([X, np.full((net.n - len(X), 3), np.nan)])
    norm = np.concatenate([g.N, np.full((net.n - len(X), 3), np.nan)])
    phi, s_ = np.zeros(net.n), np.zeros(net.n)
    phi[R], s_[R] = np.radians(g.phi), g.ring_t
    C, nook = rim(g, X)
    seams = {"shoulder": X[G[TOP, NECK_N:JB + 1]], "edge": X[G[:, J]], "neck": X[G[TOP, :NECK_N + 1]], "hem": X[G[0]]}
    seams = {k: cKDTree(along(v, np.linspace(0, 1, 900))) for k, v in seams.items()}
    atlas = np.empty((TEX, TEX, 3), np.float32)
    atlas[:] = c["main"]
    wale = np.random.default_rng(7).normal(size=400).clip(-2, 2) * .5
    for (k, twin), cell in cells.items():
        w, h = cell.size
        x, y = np.meshgrid(np.arange(w) + .5, np.arange(h) + .5)
        a, b = cell.lo[0] + (x - 4) / cell.k, cell.lo[1] + (h - y - 4) / cell.k
        I = Ink(a, b, cell.k)
        main, px = "main", cell.k
        if k in ("back", "front", "sleeve"):
            ids = np.nonzero(isl == k)[0]
            at = -np.ones(len(src), int)
            at[ids] = np.arange(len(ids))
            tri = [t for f in F if isl[f[0]] == k for t in ([at[f[0]], at[f[1]], at[f[2]]], [at[f[0]], at[f[2]], at[f[3]]])]
            A = np.concatenate([base[src[ids]], norm[src[ids]], np.stack([np.cos(phi), np.sin(phi), s_], 1)[src[ids]]], 1)
            q = np.stack([(uv[ids, 0] - cell.lo[0]) * px + 4, h - (uv[ids, 1] - cell.lo[1]) * px - 4], -1)
            if k == "back":                                                # 右半边是镜像
                m = np.stack([(-uv[ids, 0] - cell.lo[0]) * px + 4, q[:, 1]], -1)
                tri = tri + [[i + len(ids) for i in t] for t in tri]
                q, A = np.concatenate([q, m]), np.concatenate([A, A * [-1, 1, 1, -1, 1, 1, 1, 1, 1]])
            A, hit = raster(q, np.array(tri), A, w, h)
            P, Nn, s = A[..., :3].astype(float), A[..., 3:6].astype(float), A[..., 8]
            Pl = np.where(hit[..., None], np.abs(P[..., :1]) * [1, 0, 0] + P * [0, 1, 1], 0).reshape(-1, 3)
            I.add(.20 * st.knit, knit(a, b)), I.add(.045 * st.knit, wale[np.floor(a / WALE).astype(int) % 400])
            I.add(.14, step(P[..., 2], 84, 128) * 2 - 1)
            crease(I, k == "sleeve", P, Nn, hit, g)
            hole, i = cKDTree(C).query(Pl, distance_upper_bound=9)
            hole, tuck = np.minimum(hole, 9).reshape(hit.shape), np.append(nook, 0)[i].reshape(hit.shape)
            I.sew(hole, .85)
            I.cover((.62 if k == "sleeve" else .50) * tuck * (1 - step(hole, .2, 4.2)) ** 1.6)     # 腋下窝里最暗，缝两边一起往外淡，抬手时才没有一块硬边的黑
            if k == "sleeve":
                ang = np.degrees(np.arctan2(A[..., 7], A[..., 6]))
                I.cover(.30 * step(np.abs(ang), 105, 160) * (1 - step(s, 12, 30)))
                heaps(I, ang, s, st)
                if st.drop:                                               # 落肩的第二道缝：正面看是一条斜直线，两头止于衣身
                    d = (P[..., 2] - TOP2[1] - .945 * (P[..., 0] - TOP2[0]) + (5.6 - st.drop) * 1.3) / 1.376
                    I.sew(np.where((np.abs(ang) < 124) & (s < 24), -d, 9), .8)
            else:
                far = lambda n: np.minimum(seams[n].query(Pl, distance_upper_bound=3)[0], 9).reshape(hit.shape)
                z = P[..., 2]
                side = step(np.abs(P[..., 0]), 10.5, 12.5) * step(z, 86, 95) * step(z, 122, 110) * step(np.abs(P[..., 1] - 2.3), 8, 3.5)
                I.cover(.30 * side)
                I.sew(far("shoulder"), .7)
                for n, w_, t in (("edge", .6, .40), ("neck", 1.6, .42), ("hem", .8, .42)):
                    d = far(n)
                    I.draw(d, .05, .8), I.cover(t * step(d, w_, .04))
                if k == "front" and st.pocket:                             # 贴袋底下和四周的影子
                    x0, y0, w_, _, _ = st.pocket
                    d = np.maximum(np.maximum(x0 - a, a - x0 - w_), np.maximum(y0 - b, b - y0 - pouch(st, a - x0)))
                    I.cover(np.where(d < 0, .65, .42 * step(d, .7, 0) * (b < y0 + pouch(st, a - x0) - .3)))
        elif k in ("hem", "cuff"):
            lo, hi = uv[isl == k, 0].min(), uv[isl == k, 0].max()
            p = (hi - lo) / np.round((hi - lo) / (.62 if k == "hem" else .50))
            v, gap = rib(a - lo, b, p)
            end = -(st.hem if k == "hem" else st.cuff) + .1
            I.add(.20, v - .35), I.cover(.50 * gap), I.add(-.12, 1)
            I.cover(.45 * step(b, -.7, -.02)), I.draw(b, .05, .6)
            I.add(.30, bump(b - end - .16, .10, .06)), I.cover(.35 * step(b, end, end - .3))
        elif k == "band":
            v, gap = rib(a, b, .40)
            I.add(.12, v - .35), I.cover(.34 * gap), I.add(-.06, 1)
            I.cover(.40 * step(b, .45, .02)), I.draw(b, .05, .5)
            I.add(.34, bump(b - st.band + .20, .10, .07)), I.cover(.35 * step(b, st.band, st.band + .15))
            for m in marks:
                if twin:                                                   # 她右边是扣子，影子落在扣子下面一点
                    I.cover(.75 * step(np.hypot(a - m + .22, b - st.band / 2), 1.12, .80))
                else:                                                      # 左边是扣眼：一道竖口，四周锁边
                    d = np.hypot(np.maximum(np.abs(a - m) - .72, 0), b - st.band / 2)
                    I.cover(.45 * step(d, .34, .16)), I.add(.45, bump(d - .24, .06, .05) * (.6 + .4 * np.cos(2 * np.pi * a / .16))), I.draw(d, .085, .95)
        elif k == "pocket":
            x0, y0, w_, _, _ = st.pocket
            top = pouch(st, a)
            band = step(top - RIB - b, .04, -.04)
            v, gap = rib(a, b, .50)
            I.add(1, (.20 * knit(a + x0, b + y0) + .045 * wale[np.floor((a + x0) / WALE).astype(int) % 400]) * (1 - band) + band * (.18 * (v - .35) - .06))
            I.cover(.42 * gap * band), I.sew(np.where(b > top - RIB, top - RIB - b, 9), .75), I.add(.30, bump(top - RIB - b - .15, .05, .05))
            I.cover(.30 * step(top - RIB - b, .9, .0) * (1 - band))
            I.add(.36, bump(top - b - .20, .10, .07)), I.draw(top - b - .42, .04, .45)
            d = np.minimum(np.minimum(a, w_ - a), b)                       # 三边压线
            q = np.hypot(np.maximum(a - w_ + ROUND[1], 0), np.maximum(ROUND[1] - b, 0))
            d = np.where((a > w_ - ROUND[1]) & (b < ROUND[1]), ROUND[1] - q, d)
            I.draw(np.where(b < top - .1, d - .42, 9), .035, .55), I.add(.26, bump(d - .22, .10, .08)), I.cover(.45 * step(d, .02, -.10))
            for nodes, hard in ((((1.0, 12.6, .05, .1, 0, 0), (1.8, 10.0, .2, 1.0, 0, .28), (3.2, 6.4, .2, 1.3, 0, .30), (4.4, 3.4, .06, .3, 0, .1)), 1),
                                (((8.6, 11.2, .05, .1, 0, 0), (10.0, 9.2, .2, 1.2, 0, .32), (11.6, 6.2, .2, 1.5, 0, .36), (12.6, 3.6, .1, .8, 0, .3)), 1),
                                (((6.0, .5, .05, .1, 0, .3), (6.4, 2.0, .15, .8, 0, .28), (7.2, 4.2, .04, .1, 0, 0)), -1)):
                q = np.array(nodes)
                p, e = curve(q[:, :2], 60, q[:, 2:])
                p, z = np.concatenate([p, np.zeros((60, 1))], 1), np.tile([0, 0, 1.0], (60, 1))
                T = unit(np.gradient(p, axis=0))
                ok, t, e = across((p, z, T, np.cross(z, T) * hard, e), np.stack([a, b, 0 * a], -1).reshape(-1, 3), reach=3)
                m = np.zeros(a.size, np.float32)
                m[ok] = e[:, 3] * np.where(t > 0, step(t, e[:, 0] + .04, e[:, 0] - .04), step(-t, e[:, 1], 0))
                I.cover(m.reshape(a.shape) * (1 - band))
        elif k == "button":
            r, th = np.hypot(a, b), np.arctan2(b, a)
            d = np.hypot(np.abs(a) - .17, np.abs(b) - .17)
            up = np.cos(th - 2.2)
            I.add(.55, bump(r - .80, .09, .05) * (.55 + .45 * up)), I.cover(.50 * step(r, .66, .58) * step(-up, -.9, .9)), I.cover(.55 * step(r, .92, 1.05)), I.draw(r - .66, .03, .6)
            I.draw(d, .085, .95)
            I.add(1.1, bump(np.minimum(np.abs(a - b), np.abs(a + b)) / 1.414, .045, .03) * (np.maximum(np.abs(a), np.abs(b)) < .17))
        else:
            main = "inside"
            if k in ("in_hem", "in_band"):
                v, gap = rib(a, b, .62 if k == "in_hem" else .40)
                I.add(.08, v - .3), I.cover(.40 * gap)
            else:
                I.add(.10, np.cos(2 * np.pi * b / ROW))
                I.cover(.8 * step(b, -1, -7) if k == "cuff_in" else .45 + .4 * step(b, 0, -2) if k == "pocket_in" else .35 * step(b, 90, 108))
        col = I.color({**c, "main": c["wood"], "light": c["wood"] + (1 - c["wood"]) * .32, "deep": c["wood"] * .55} if k == "button" else c, main)
        if k in ("back", "front", "sleeve"):                               # 布边以外用最近的颜色填，缩小时不漏底
            i = distance_transform_edt(~hit, return_distances=False, return_indices=True)
            col = col[i[0], i[1]]
        if cell.turn:
            col = np.rot90(col, -1)
        atlas[cell.y:cell.y + col.shape[0], cell.x:cell.x + col.shape[1]] = col
    Image.fromarray((np.clip(atlas, 0, 1) * 255 + .5).astype("uint8"), "RGB").save(path)
    return path


def mats(texdir, st=None):
    st = st or Style()
    os.makedirs(texdir, exist_ok=True)
    return {"cardigan": Mat("#FFFFFF", st.shade, paint(st, os.path.join(texdir, "cardigan.png")), kind="cloth")}
