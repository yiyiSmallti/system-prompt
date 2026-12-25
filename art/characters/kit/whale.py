"""鲸鱼连帽衫和鲸尾：敞穿的厚卫衣、戴在头上的鲸鱼帽、锁骨前堆着的帽领、从后摆开衩里伸出来的尾巴。

衣身和袖子用开衫那套裁剪（fair、Fold、press、apart、paint），换一份版型表：更大、更厚、下摆前短后长。
版型表是模块里的全局量，所以把 cardigan.py 另外装载一份私有的来改，不动开衫。
帽子、帽领、鳍、尾巴都是「网格布」：一张 (行, 列) 的点阵对应贴图上一个矩形，贴图按每个像素的三维位置画，展得匀不匀都不影响花纹。
组装：arms=25，ride=(("whale_hoodie", "skirt", 1.03, .93),)，tuck=(("shirt", "whale_hoodie", 1.05),)。
模块里用厘米，交出去换成米。衣身、帽领按站姿做，再按权重倒回 T 姿；帽子跟头走，站姿和 T 姿一样。
"""
import importlib.util
import os
import sys
from dataclasses import dataclass, field, replace
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw
from scipy.interpolate import CubicSpline, LinearNDInterpolator, PchipInterpolator
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree

import art_deepseek as ART
import cardigan
import parts as PT
from battle_deepseek_tool import slim
from parts import Mat, Part

unit, step, arc, curve, along, bell, bump, rgb = [getattr(cardigan, k) for k in ("unit", "step", "arc", "curve", "along", "bell", "bump", "rgb")]
TEX = 2048
BODY_TEX = 1856                         # 衣身占贴图左上这么大一块，右边和下边留给下摆的鳍和带扣

# ---- 衣身的版型表（站姿，人物左半边，厘米；列的意思见 cardigan.py）-----------------------------------------
SECT = np.array([
    [73.0, 19.6, 9.0, 18.6, 17.6, 13.0, 22.4, 1.2, 19.4, -8.6, 0, 0],
    [78.0, 20.0, 9.2, 19.0, 18.2, 13.4, 23.0, 1.2, 20.0, -8.8, 0, 0],
    [81.0, 19.9, 9.2, 18.9, 18.3, 13.4, 23.0, 1.2, 20.0, -9.0, 0, 0],
    [86.0, 18.9, 9.0, 17.8, 17.9, 12.6, 22.0, 1.6, 19.4, -9.0, 0, 0],
    [91.0, 17.6, 8.8, 16.5, 17.2, 11.8, 20.4, 2.0, 18.4, -8.6, 0, 0],
    [97.0, 16.1, 8.5, 15.2, 16.7, 11.0, 18.3, 2.2, 17.3, -8.0, 0, 0],
    [101.5, 15.2, 8.4, 14.4, 16.2, 10.5, 16.8, 2.3, 16.7, -7.5, 0, 0],
    [105.0, 14.5, 8.3, 13.9, 15.9, 10.3, 15.5, 2.3, 16.2, -7.0, 0, 0],
    [108.0, 13.8, 8.2, 13.3, 15.6, 10.1, 14.6, 2.3, 15.9, -6.4, 0, 0],
    [111.0, 13.2, 8.1, 12.9, 15.4, 10.0, 13.9, 2.3, 15.6, -5.7, 0, 0]])
OPEN_X = np.array([[73, 13.6], [78, 13.2], [81, 12.8], [86, 12.0], [91, 11.1], [97, 10.3], [103, 9.6], [105, 9.4], [108, 9.1], [111, 8.8],
                   [119, 8.3], [124.5, 8.1], [129, 7.8], [133.3, 7.4], [136.5, 7.0]])       # 敞口边离中线多远
SPINE = np.array([[0, 13.2, 111.0], [0, 12.95, 119], [0, 12.7, 125], [0, 12.1, 130], [0, 10.7, 134.4]])
BLADE = np.array([
    [105, 14.5, 14.4, 13.9, 12.2, 10.0], [111, 13.2, 13.2, 12.9, 11.7, 9.9], [119, 12.95, 12.9, 12.6, 11.9, 10.8], [124, 12.75, 12.7, 12.3, 11.3, 10.0],
    [128, 12.4, 12.3, 11.7, 10.4, 8.6], [131, 11.75, 11.6, 10.9, 9.2, 6.7], [134, 10.8, 10.6, 9.4, 6.9, 4.3]])
SWAY = np.array([[0, 3.6], [.13, 2.4], [.27, -.7], [.40, -2.4], [.54, -2.2], [.74, -.7], [1, 1.0]])      # 后中拱起来给尾巴让路，两侧后角最低
# 袖子：沿手臂多远，外、内、前、后四个半径。画里从正面看贴着手臂垂下来，从侧面看却有身子一半宽，快到袖口才鼓开堆在罗纹上
SLEEVE = np.array([
    [4, 6.0, 5.3, 6.4, 6.4], [10, 5.6, 5.2, 6.7, 6.6], [14, 5.4, 5.2, 7.0, 6.9], [18, 5.3, 5.2, 7.3, 7.2], [22, 5.4, 5.1, 7.7, 7.6],
    [26, 5.5, 5.2, 8.1, 8.0], [30, 6.4, 5.6, 8.3, 8.3], [33, 6.9, 5.9, 8.3, 8.3], [35.5, 6.6, 6.0, 7.9, 7.9], [38.5, 5.3, 5.4, 6.7, 6.7], [42, 4.2, 4.4, 5.4, 5.4]])
# 袖口：罗纹收得紧，鼓包整圈兜下来盖住它的上沿，手心那面垂得最低
CUFF = (3.9, 3.2, 4.7, 4.7)
PILE = np.array([
    [-180, 34.0, 37.0, 40.2, .10, .25, .15], [-135, 33.6, 36.6, 39.7, .15, .35, .20], [-90, 33.0, 35.8, 38.9, .15, .35, .25], [-45, 32.6, 35.4, 38.6, .15, .40, .30],
    [0, 32.4, 35.2, 38.6, .15, .45, .30], [45, 32.6, 35.4, 38.6, .15, .40, .30], [90, 33.0, 35.8, 38.9, .15, .35, .25], [135, 33.6, 36.6, 39.7, .15, .35, .20], [180, 34.0, 37.0, 40.2, .10, .25, .15]])
# 落肩：肩线比开衫窄两厘米，袖窿还是低
SHOULDER = np.array([[9.4, 2.6, 136.2], [11.2, 2.6, 135.5], [12.9, 2.5, 134.6], [14.4, 2.4, 133.2], [15.6, 2.3, 131.2], [16.5, 2.2, 128.9], [17.1, 2.2, 126.4]])
HOLE_F = np.array([[14.7, -4.7, 112.1], [15.0, -5.7, 114.4], [15.05, -6.0, 117.0], [15.0, -6.1, 119.5], [15.2, -5.5, 122.4], [16.0, -3.3, 125.0], [17.1, 2.2, 126.4]])
HOLE_B = np.array([[14.7, 9.6, 112.1], [15.0, 10.4, 114.4], [15.05, 10.6, 117.0], [15.0, 10.5, 119.5], [15.2, 9.8, 122.4], [16.0, 7.6, 125.0], [17.1, 2.2, 126.4]])
ZIP = 1.25                              # 拉链布带宽
VENT = 2                                # 后摆开衩到第几列


def _cut():
    """开衫裁剪的私有副本，表都换成连帽衫的。"""
    name = "_whale_cut"
    spec = importlib.util.spec_from_file_location(name, os.path.join(os.path.dirname(os.path.abspath(__file__)), "cardigan.py"))
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    m.DOWN = (7.0, 58.0, 3.0)           # 衣身宽，手臂比开衫多张开几度来设计；组装时 arms 给 25
    m._S = m.stand()
    m.ARM0 = (m._S["LeftArm"] @ np.array([*np.array(m.REF.joints["Arm"]) * 100, 1]))[:3]
    m.A0, m.A1 = np.radians(sum(m.DOWN[:2])), np.radians(sum(m.DOWN))
    # 敞口边往中间收，门襟缝跟着挪到离它一条拉链宽的地方
    at = lambda z: np.interp(z, OPEN_X[:, 0], OPEN_X[:, 1])
    O, S = m.OPEN.copy(), m.SEAM.copy()
    low = np.concatenate([[[*m._SEC(z)[9:11], z] for z in O[:7, 2]], S])
    side = unit((low - O[:len(low)]) * [1, 1, 0])
    O[:15, 0] = at(O[:15, 2])
    O[:11, 1] -= .15
    seam = O[:len(low)] + side * ZIP
    k = step(seam[7:, 2], 127, 135.5)[:, None]
    S[:, :2] = seam[7:, :2] * (1 - k) + S[:, :2] * k
    T = SECT.copy()
    T[:, 10] = np.interp(T[:, 0], seam[:, 2], seam[:, 0])
    T[:, 11] = np.interp(T[:, 0], seam[:, 2], seam[:, 1])
    m.SECT, m.OPEN, m.SEAM, m.SPINE, m.BLADE, m.SWAY, m.TEX = T, O, S, SPINE, BLADE, SWAY, BODY_TEX
    m._SEC = PchipInterpolator(T[:, 0], T[:, 1:])
    sl = m.SLEEVE = SLEEVE
    m.SHOULDER, m.HOLE_F, m.HOLE_B, m.CUFF, m.PILE = SHOULDER, HOLE_F, HOLE_B, CUFF, PILE
    m._PL = CubicSpline(PILE[:, 0], np.concatenate([PILE[:-1, 1:], PILE[:1, 1:]]), axis=0, bc_type="periodic")
    m._SL = [PchipInterpolator(sl[:, 0], sl[:, i]) for i in range(1, 5)]
    m.knit = lambda a, b: 0 * a         # 卫衣布面是平的，不要针脚
    m.WALE = np.inf                     # 开衫一列列的针不要
    m.FOLDS = m.FOLDS + (                # 厚布的大褶：前襟下半、后腰两侧
        m.Fold("f", ((13.0, 98.5, .05, .1, 0, 0), (13.8, 95.0, .25, 1.3, .16, .40), (15.6, 90.0, .28, 1.7, .26, .48), (17.4, 85.5, .22, 1.2, .16, .40), (18.6, 82.6, .05, .1, 0, 0)), -1),
        m.Fold("f", ((14.6, 90.0, .05, .1, 0, 0), (15.0, 86.5, .22, 1.2, .14, .34), (16.2, 82.5, .24, 1.6, .20, .46), (17.0, 78.6, .20, 1.2, .14, .55)), -1),
        m.Fold("f", ((13.8, 83.0, .04, .06, 0, 0), (14.2, 81.0, .16, .7, .10, .34), (14.8, 78.5, .16, 1.0, .12, .50)), -1))
    # 厚布的影子比针织重、边更利落：整表加深，软边留出一段平的再淡出去
    m.FOLDS = tuple(m.replace(f, soft=min(f.soft, .55), nodes=tuple((*n[:4], n[4] * 1.15, min(n[5] * 1.35, .95)) for n in f.nodes)) for f in m.FOLDS)
    make = m.shell

    def shell(st, g, X, N, sink):
        net = make(st, g, X, N, sink)
        if st.vent:
            vent(m, g, net)
        return net
    m.shell = shell
    return m


def vent(m, g, net):
    """后中下摆开一道口给尾巴：罗纹去掉中间几列，两边和顶上把布的厚度封起来。"""
    q, G, K = g.ids, g.body, VENT
    P = np.concatenate(net.P)
    for r, k in zip((*q["H"], q["L1"], q["L2"]), (1.0, 1.06, 1.14, 1.15, 1.13)):       # 口子上窄下宽
        c = np.arange(K + 5)
        P[r[c], 0] *= 1 + (k - 1) * step(c, K + 4, K)
    net.P = [P]
    col = {int(i) for i in np.concatenate([G[0, :K + 1], q["H"][:, :K + 1].ravel(), q["L1"][:K + 1], q["L2"][:K + 1], q["I"][0, :2]])}
    keep = [k for k, f in enumerate(net.F) if not (net.isl[k] in ("hem", "in_hem") and set(f) <= col)]
    net.F, net.isl = [net.F[k] for k in keep], [net.isl[k] for k in keep]
    side = [int(i) for i in (G[0, K], *q["H"][:, K], q["L1"][K], q["L2"][K], q["I"][0, 1])]
    top = [int(i) for i in (*G[0, :K + 1], q["I"][0, 1], q["I"][0, 0])]
    for ids, want, name, (a, b) in ((side, [-1, 0, 0], "in_vent", (1, 2)), (top, [0, 0, -1], "in_top", (0, 1))):
        n = sum(np.cross(P[ids[i]] - P[ids[0]], P[ids[i + 1]] - P[ids[0]]) for i in range(1, len(ids) - 1))
        ids = ids if n @ want > 0 else ids[::-1]
        net.lay(name, ids, P[ids, a], P[ids, b])
        for i in range(1, len(ids) - 1):
            net.face([ids[-1], ids[i - 1], ids[i]] if i < len(ids) - 1 else [], name)


H = _cut()


@dataclass(frozen=True)
class Cut(H.Style):
    vent: bool = True


# ---- 尾巴的版型：中线 (y, z)、半宽、半厚；到尾叶再加外沿 (x, y, z) 和后缘鼓出多少 ----------------------------
# 日常这条照侧面图：从后摆开衩里出来先贴着腿后面收回去，到小腿鼓出去再收细，尾叶平平地贴着地往前后都伸
STEM = np.array([
    [15.3, 88.0, 0.30, 0.22], [15.9, 86.2, 1.11, 0.75], [17.0, 83.6, 1.67, 1.40], [18.0, 80.4, 1.94, 2.04], [18.1, 77.1, 2.00, 2.47], [16.6, 72.7, 1.94, 2.80],
    [13.8, 67.8, 2.00, 3.01], [11.2, 62.1, 2.17, 3.49], [10.8, 57.1, 2.39, 4.09], [11.5, 52.7, 2.44, 4.62], [13.0, 48.2, 2.56, 4.95], [14.5, 43.8, 2.61, 4.95],
    [16.2, 39.3, 2.61, 4.62], [18.1, 34.9, 2.50, 3.82], [19.6, 30.4, 2.28, 2.85], [20.5, 26.0, 2.06, 2.15], [20.6, 23.8, 2.11, 1.99]])
FLUKE = np.array([
    [20.6, 21.5, 3.2, 18.5, 21.6, 0.0, 1.98], [21.1, 19.9, 6.0, 14.0, 20.0, 0.2, 1.92], [22.2, 18.9, 9.8, 10.3, 18.9, 0.4, 1.85], [23.9, 18.3, 13.8, 9.5, 17.8, 0.9, 1.70],
    [26.0, 17.9, 17.6, 13.1, 16.9, 1.5, 1.42], [28.4, 17.6, 20.4, 20.2, 15.9, 2.4, 1.02], [30.1, 17.4, 22.1, 28.6, 15.3, 3.7, 0.34]])


# 战斗服的尾巴：从腰后搭在裙子外面，粗一倍；尾叶是一大片斜着垂下来的，后缘拖到脚边
STEM_B = np.array([
    [13.6, 104.0, .5, .3], [15.0, 101.0, 2.6, 1.1], [17.2, 95.0, 4.0, 2.0], [19.8, 87.0, 4.7, 2.9], [22.4, 76.0, 5.3, 4.0], [24.2, 64.0, 5.8, 4.8], [24.8, 52.0, 5.8, 5.0], [24.0, 42.0, 5.2, 4.6], [22.8, 34.5, 5.2, 3.7]])
FLUKE_B = np.array([
    [23.0, 28.4, 7.0, 20.0, 29.4, .2, 3.0], [25.8, 23.4, 10.0, 16.6, 24.8, .5, 2.5], [29.0, 19.4, 14.4, 14.4, 20.9, 1.0, 2.1], [32.0, 16.4, 20.0, 15.0, 17.8, 2.0, 1.7],
    [34.0, 14.4, 25.4, 19.4, 14.8, 3.6, 1.25], [35.2, 13.3, 29.2, 27.0, 12.0, 5.4, .8], [35.6, 12.9, 31.2, 35.0, 10.4, 6.8, .22]])
FORM = {"drop": (STEM, FLUKE, .5, (.55, .12, 1.3)), "trail": (STEM_B, FLUKE_B, 2.6, (1.25, .45, 1.0))}          # 后两项：尾叶两瓣往下垂多少；厚薄怎么往尖上收（越小两瓣越厚实）、尖上再薄几成、整体几倍


@dataclass(frozen=True)
class Tail:
    form: str = "drop"                  # drop 日常，从后摆开衩里垂下来；trail 战斗服，搭在裙子外面的大尾巴
    girth: float = 1.0                  # 尾巴粗细的倍数
    span: float = 1.0                   # 尾叶展开的倍数
    chord: float = 1.0                  # 尾叶前后长的倍数
    main: str = "#444C7C"
    light: str = "#6A74A8"              # 柔光
    deep: str = "#2F3560"
    shade: str = "#B4B3D6"
    galaxy: tuple = ()                  # 战斗服：从根到梢的渐变色，给了就再撒星点、勾亮边
    glow: str = "#7FE9FF"
    stars: int = 150


BATTLE = Tail(form="trail", shade="#C9CBF4", galaxy=("#141E63", "#17277A", "#1B3798", "#205CC8", "#45B6F8"), stars=420)


@dataclass(frozen=True)
class Style:
    """颜色都是固有色。wear 选要哪几件；whale=False 去掉鳍、眼睛、骨头坠子和下摆带扣，就是普通连帽衫。"""
    wear: tuple = ("hoodie", "hood", "tail")
    hood: str = "up"                    # up 戴着，down 放下来搭在背上
    whale: bool = True
    vent: bool = True                   # 后摆开衩，给尾巴留的
    strings: bool = True
    hem: float = 6.2
    cuff: float = 7.0
    over: float = 8.2                   # 袖口盖过手腕多少
    main: str = "#A6C2FB"
    light: str = "#C6D9FF"
    deep: str = "#6A89DC"               # 折痕最深处
    line: str = "#4C63AE"               # 缝线
    inside: str = "#6C86D6"             # 衣身里子
    lining: str = "#4A5CA4"             # 帽里
    fin: str = "#5784F3"
    fin_light: str = "#8FB0F7"
    fin_deep: str = "#4674EA"
    white: str = "#F6F8FF"
    grey: str = "#A9B2D6"               # 白色件上的暗部
    eye: str = "#33365F"
    shade: str = "#CACEEC"
    ink: str = "#2B3160"
    tail: Tail = field(default_factory=Tail)

    def cut(self):
        return Cut(band=ZIP, hem=self.hem, cuff=self.cuff, over=self.over, thick=.6, raise_=.24, drop=0, buttons=(), pocket=(), main=self.main, light=self.light,
                   deep=self.deep, line=self.line, inside=self.inside, wood=self.white, shade=self.shade, ink=self.ink, vent=self.vent)


BATTLE_TAIL = Style(wear=("tail",), tail=BATTLE)                             # 战斗服只要尾巴：closet.outfit(whale=dict(st=whale.BATTLE_TAIL))


# ---- 网格布 --------------------------------------------------------------------------------------------
@dataclass
class Slot:
    """一片网格布在贴图上的位置。su、sv 是每列、每行在矩形里的比例。"""
    key: str
    rect: tuple                          # x, y, 宽, 高
    P: np.ndarray
    su: np.ndarray
    sv: np.ndarray

    def texels(self, pad=3):
        """矩形里每个像素的三维位置、列和行的比例，四周多画 pad 个像素。"""
        x, y, w, h = self.rect
        a, b = np.meshgrid((np.arange(-pad, w + pad) + .5) / w, (np.arange(-pad, h + pad) + .5) / h)
        a, b = np.clip(a, 0, 1), np.clip(b, 0, 1)
        ij = [np.interp(b, self.sv, np.arange(len(self.sv))), np.interp(a, self.su, np.arange(len(self.su)))]
        return np.stack([map_coordinates(self.P[..., k], ij, order=1) for k in range(3)], -1), a, b


class Bag:
    """一件东西的全部网格布。同一个 key 的矩形可以给好几片用。"""

    def __init__(self):
        self.v, self.uv, self.f, self.w, self.thin, self.slots, self.n = [], [], [], [], [], {}, 0

    def put(self, key, P, rect, center, W, out=1, mirror=True, ink=1.0, su=None, sv=None):
        """P (行, 列, 3)。center 是大致的中心，用来判断哪面朝外（out=-1 朝里）；W 是 {骨名: (行, 列) 或一个数}。返回新点的范围。"""
        P = np.asarray(P, float)
        m, n, _ = P.shape
        su, sv = np.linspace(0, 1, n) if su is None else su, np.linspace(0, 1, m) if sv is None else sv
        x, y, w, h = rect
        u, v = np.meshgrid((x + np.asarray(su) * w) / TEX, 1 - (y + np.asarray(sv) * h) / TEX)
        i, j = [q.ravel() for q in np.meshgrid(np.arange(m - 1), np.arange(n - 1), indexing="ij")]
        a = i * n + j
        F = np.stack([a, a + 1, a + n + 1, a + n], 1)
        V = P.reshape(-1, 3)
        d = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]])
        c = center.reshape(-1, 3)[F].mean(1) if isinstance(center, np.ndarray) and center.shape == P.shape else np.asarray(center)
        if (d * (V[F].mean(1) - c)).sum() * out < 0:
            F = F[:, ::-1]
        faces = []
        for q in F:                                                          # 收成一点的地方，四边面去掉重合的角
            q = [int(k) for t, k in enumerate(q) if np.abs(V[k] - V[q[t - 1]]).max() > 1e-6]
            if len(q) > 2:
                faces.append(q)
        start = self.n
        for side in (1, -1) if mirror else (1,):
            self.v.append(V * [side, 1, 1]), self.uv.append(np.stack([u.ravel(), v.ravel()], -1)), self.thin.append(np.broadcast_to(ink, (m, n)).ravel().astype(float))
            self.w.append({(k if side > 0 else H.other(k)): np.broadcast_to(x_, (m, n)).ravel().astype(float) for k, x_ in W.items()})
            self.f += [[k + self.n for k in (q if side > 0 else q[::-1])] for q in faces]
            self.n += m * n
        self.slots.setdefault(key, Slot(key, rect, P, np.asarray(su, float), np.asarray(sv, float)))
        return start, m * n

    def bones(self):
        out = {}
        for o, w in zip(np.cumsum([0] + [len(v) for v in self.v]), self.w):
            for k, x in w.items():
                out.setdefault(k, np.zeros(self.n))[o:o + len(x)] += x
        return out

    def arrays(self):
        """去掉没有面用到的点。"""
        v, uv, thin, w = np.concatenate(self.v), np.concatenate(self.uv), np.concatenate(self.thin), self.bones()
        used = np.unique(np.concatenate(self.f))
        new = -np.ones(self.n, int)
        new[used] = np.arange(len(used))
        return v[used], [[int(new[k]) for k in q] for q in self.f], uv[used], thin[used], {k: x[used] for k, x in w.items() if x[used].max() > 0}, new


def leaf(C, width, thick, normal, m=15, n=12, belly=.8):
    """一片鼓鼓的叶子：C 中线的控制点，width 是 [(比例, 半宽)…]，normal 是正面朝哪儿。返回 (m, n+1, 3) 和中心线。"""
    t = np.clip((1 - np.cos(np.linspace(0, np.pi, m))) / 2, 0, 1)
    c = along(curve(C, 200), t)
    T = unit(np.gradient(c, axis=0))
    Nn = np.broadcast_to(np.asarray(normal, float), c.shape)
    Nn = unit(Nn - T * (Nn * T).sum(-1, keepdims=True))
    S = np.cross(T, Nn)
    w = np.maximum(PchipInterpolator(*np.array(width, float).T)(t), 0)
    a = np.linspace(0, 2 * np.pi, n + 1)
    a[-1] = 0
    e = thick * (w / w.max()) ** .55
    P = c[:, None] + S[:, None] * (w[:, None] * np.cos(a))[..., None] + Nn[:, None] * (e[:, None] * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** belly)[..., None]
    P[0], P[-1] = c[0], c[-1]
    return P, np.broadcast_to(c[:, None], P.shape)


def tube(C, r, n=7):
    """细管，两头收成一点。"""
    C = np.asarray(C, float)
    C = np.concatenate([C[:1], C, C[-1:]])
    R = np.full(len(C), r)
    R[[0, -1]] = 0
    T = unit(np.gradient(C[1:-1], axis=0))
    T = np.concatenate([T[:1], T, T[-1:]])
    U = unit(np.cross(T, [0, 1.0, .01]))
    V = np.cross(T, U)
    a = np.linspace(0, 2 * np.pi, n + 1)
    a[-1] = 0
    return C[:, None] + (U[:, None] * np.cos(a)[None, :, None] + V[:, None] * np.sin(a)[None, :, None]) * R[:, None, None], np.broadcast_to(C[:, None], (len(C), n + 1, 3))


def grid_normals(P):
    a, b = np.gradient(P, axis=1), np.gradient(P, axis=0)
    return unit(np.cross(a, b))


@dataclass(frozen=True)
class Crease:
    """网格布上的折痕，nodes 每行 (曲面坐标 u, v, 齐边宽, 软边宽, 深, 影)，意思同 cardigan.Fold。"""
    nodes: tuple
    hard: int = 1
    line: float = 0.


def laid(surface, folds):
    """把折痕落到曲面上：surface(u, v) -> 位置。返回 across() 认的线。"""
    out = []
    for f in folds:
        q = np.array(f.nodes, float)
        p, e = curve(q[:, :2], 90, q[:, 2:])
        P = surface(p[:, 0], p[:, 1])
        d = .02
        N = unit(np.cross(surface(p[:, 0] + d, p[:, 1]) - P, surface(p[:, 0], p[:, 1] + d) - P))
        N *= np.sign((N * (P - HEART)).sum(-1, keepdims=True))
        T = unit(np.gradient(P, axis=0))
        out.append((P, N, T, unit(np.cross(N, T)) * f.hard, e))
    return out


def dent(P, N, lines):
    """折痕让布往里陷多少。"""
    h = np.zeros(P.shape[:-1]).ravel()
    for L in lines:
        ok, d, q = H.across(L, P.reshape(-1, 3), N.reshape(-1, 3), 3.5)
        h[ok] += q[:, 2] * bell(d, np.maximum(np.where(d > 0, q[:, 0], q[:, 1]) * 1.2, .9))
    return h.reshape(P.shape[:-1])


# ---- 帽子 ----------------------------------------------------------------------------------------------
HEART = np.array([0, 5.0, 150.0])
CHIN_Z = 140.9


def _mouth():
    """帽口每一点在横截面上转到多少度（0 正前，180 正后）。"""
    x, d, z = ART.MOUTH.T
    w, c, n = (np.interp(-z - CHIN_Z, -DOME[:, 0], DOME[:, k]) for k in (1, 2, 5))
    a = np.degrees(np.arcsin(np.clip(x / np.maximum(w, 1e-6), 0, 1) ** (n / 2)))
    a = np.where(-d > c, 180 - a, a)
    a[0], a[-1] = 0, 180
    return np.stack([a, CHIN_Z + z], -1)


DOME = ART.cap() * [1, 1, -1, -1, -1, 1] + [CHIN_Z, 0, 0, 0, 0, 0]      # z, 半宽, 最宽处的 y, 前沿 y, 后沿 y, 方圆
RIM = _mouth()
HC, HR = 34, 22                                                             # 半边多少列、从头顶到帽口多少行
_Q = arc(DOME[:, :2])
_DOME = PchipInterpolator(_Q, DOME)
DUCT = (                                                                    # 帽子上的大褶：(角度, z)。别的折影都在贴图里，形体只留耳后往下兜的两道
    Crease(((104, 147.0, .05, .1, 0, 0), (118, 145.2, .28, 1.8, .30, .40), (138, 144.0, .28, 1.8, .34, .45), (156, 143.6, .05, .1, 0, 0)), -1),
    Crease(((112, 141.4, .05, .1, 0, 0), (126, 140.8, .22, 1.3, .22, .35), (146, 140.0, .05, .1, 0, 0)), -1))


def dome(th, q, off=0.0):
    """帽子曲面。th 角度（度），q 从头顶往下的行程，off 往外多少（近似）。"""
    z, w, yc, yf, yb, n = np.moveaxis(_DOME(np.clip(q, 0, _Q[-1])), -1, 0)
    a = np.radians(th)
    s, c, e = np.sin(a), np.cos(a), 2 / n
    x = (w + off) * np.sign(s) * np.abs(s) ** e
    y = yc + np.where(c > 0, yf - yc - off, yb - yc + off) * np.abs(c) ** e
    return np.stack(np.broadcast_arrays(x, y, z), -1)


def down_to(z):
    """高度 -> 行程。"""
    return np.interp(-np.asarray(z, float), -DOME[:, 0], _Q)


def on_dome(th, z):
    return dome(np.asarray(th, float), down_to(z))


def relax(th, q, rows=(5, HR), cols=(6, 28), scale=.26, times=500):
    """帽口下角往前勾，直着往下铺的列会越过帽口再折回来，布叠了一层，描边在那里打结。只在这一片里让格子互相匀开（Winslow 方程），绕着那个角走；四周和帽口不动。"""
    a, b = th * scale, np.array(np.broadcast_to(q, th.shape), float)
    s = np.s_[rows[0]:rows[1], cols[0]:cols[1]]
    d = lambda v: (np.roll(v, -1, 1) - np.roll(v, 1, 1))[s] / 2
    e = lambda v: (np.roll(v, -1, 0) - np.roll(v, 1, 0))[s] / 2
    for _ in range(times):
        A, B, C = e(a) ** 2 + e(b) ** 2, d(a) * e(a) + d(b) * e(b), d(a) ** 2 + d(b) ** 2
        for v in (a, b):
            x = np.roll(v, -1, 0)
            y = np.roll(v, 1, 0)
            cross = (np.roll(x, -1, 1) - np.roll(x, 1, 1) - np.roll(y, -1, 1) + np.roll(y, 1, 1))[s] / 4
            new = (A * (np.roll(v, -1, 1) + np.roll(v, 1, 1))[s] + C * (x + y)[s] - 2 * B * cross) / np.maximum(2 * (A + C), 1e-9)
            v[s] += .8 * (new - v[s])
    for j in range(cols[0], cols[1]):                                               # 角上的格子会被拉长，每一列再照长短匀开一半
        n = np.concatenate([[0], np.cumsum(np.hypot(np.diff(a[:, j]), np.diff(b[:, j])))])
        w = np.concatenate([[0], np.cumsum(np.hypot(np.diff(th[:, j]) * scale, np.diff(q[:, j])))])
        a[:, j], b[:, j] = (PchipInterpolator(n, v[:, j])(.5 * w / w[-1] * n[-1] + .5 * n) for v in (a, b))
    return a / scale, b


@lru_cache(2)
def shape_hood():
    """外层、里子、帽口线。列从正前数到正后，行从头顶数到帽口。"""
    r = curve(np.stack([RIM[:, 0] / 6, RIM[:, 1]], 1), 900) * [6, 1]          # 角度除以 6 让两个坐标差不多大，弯才匀
    r[0, 0], r[-1, 0] = 0, 180
    edge = along(np.concatenate([on_dome(r[:, 0], r[:, 1]), r], 1), np.linspace(0, 1, HC + 1))[:, 3:]
    qr, th0 = down_to(edge[:, 1]), np.linspace(0, 180, HC + 1)
    t = np.linspace(0, 1, HR + 1)
    t = t ** .95

    def sheet(t, off=0.0):
        P = dome(*relax(th0 + (edge[:, 0] - th0) * t[:, None] ** 1.5, qr * t[:, None]), off)
        P[:, [0, -1], 0] = 0
        return P
    lines = laid(on_dome, DUCT)
    P = sheet(t)
    N = grid_normals(P)
    q = ART.cap()[::-1]
    axis = np.stack([0 * P[..., 0], -np.interp(P[..., 2] - CHIN_Z, q[:, 0], q[:, 2]), P[..., 2]], -1)      # 朝外是离开同一高度的轴线：额前帽檐底下那一面朝着头，拿头心来判会判反
    N *= np.sign((N * (P - axis)).sum(-1, keepdims=True) + 1e-9)
    N[0] = 0, 0, 1
    out = P - N * (dent(P, N, lines) * step(np.arange(HR + 1), HR, HR - 2)[:, None])[..., None]
    out[:, [0, -1], 0] = 0
    i = np.append(np.arange(0, HR - 1, 2), (HR - 1, HR))                      # 里子用外层自己的那些行往里收：行对不上，它会抄近路戳到外面来
    ti = t[i]
    thin = np.interp(th0, (30, 62, 100, 130), (.22, .6, .6, .8))                                # 额前那一截帽檐上下两面只隔一厘米，收多了两层里子会互相穿出去
    inner = out[i] - N[i] * (thin * np.where(i == HR, .4, np.where(i == HR - 1, .85, 1))[:, None])[..., None]
    inner[:, [0, -1], 0] = 0
    return out, inner, P[-1], lines, t, ti


# 帽子上的鳍：中线（从根到尖）、半宽、正面朝向
HEAD_FIN = (((11.0, 3.0, 160.3), (13.4, 6.2, 159.0), (16.2, 9.8, 156.6), (18.5, 12.9, 153.9)), ((0, 0), (.10, 1.5), (.34, 2.65), (.62, 2.45), (.86, 1.15), (1, 0)), .95, (.50, -.62, .60))
BACK_FIN = (((0, 14.4, 158.0), (0, 16.6, 154.6), (0, 17.9, 151.0), (0, 18.2, 148.6), (0, 17.0, 145.8)), ((0, 0), (.22, 1.55), (.48, 2.5), (.72, 1.9), (.90, .75), (1, 0)), .95, (0, 1, .08))
# 鲸鱼的眼睛：在帽面哪里（角度、高）；从正前往外偏几度看过去是个正椭圆，半宽、半高。那块布又朝侧又朝下，顺着法线贴一个圆，正面看会缺一块角
EYE = (50, 162.2, 12, .97, 1.30)
EYE_RING = np.array([[1, -.25], [1, .13], [.88, .30], [.52, .42], [0, .47]])           # 从外圈到中心：半径几成、离布多高。最外一圈压进布里，不露底


def hood(st):
    B = Bag()
    P, inner, rim, lines, t, ti = shape_hood()
    head = {"Head": 1.0}
    B.put("hood", P, RECT["hood"], HEART, head, sv=t)
    B.put("lining", inner, RECT["lining"], HEART, head, out=-1, ink=0, sv=ti)
    r = np.concatenate([rim, rim[-2::-1] * [-1, 1, 1]])                       # 帽口白边一整圈
    T = unit(np.roll(r[:-1], -1, 0) - np.roll(r[:-1], 1, 0))
    T = np.concatenate([T, T[:1]])
    O = unit(np.cross(T, unit(r - HEART)))
    O = O * np.sign((O * (r - [0, 12.0, 150.0])).sum(-1, keepdims=True))      # 朝帽口外
    V = unit(r - HEART - O * ((r - HEART) * O).sum(-1, keepdims=True))
    a = np.linspace(0, 2 * np.pi, 8)
    a[-1] = 0
    tube_ = (r + O * .20 + V * .06)[:, None] + (O[:, None] * np.cos(a)[None, :, None] + V[:, None] * np.sin(a)[None, :, None] * .85) * .32
    tube_[-1] = tube_[0]
    B.put("pipe", tube_, RECT["pipe"], np.broadcast_to(r[:, None], tube_.shape), head, mirror=False, ink=.75)
    if st.whale:
        Q, c = leaf(*HEAD_FIN)
        B.put("headfin", Q, RECT["headfin"], c, head)
        Q, c = leaf(*BACK_FIN)
        B.put("backfin", Q, RECT["backfin"], c, head, mirror=False)
        o, n, _, _, _, E = eye_patch()
        B.put("eye", E, RECT["eye"], o - n, head, ink=0, sv=np.array([0, .12, .3, .6, 1]))
    v, f, uv, thin, w, _ = B.arrays()
    return Part("whale_hood", v * .01, f, "whale_hood", uv, .0011, st.ink, bones=w, thin=thin), B


@lru_cache(1)
def eye_patch():
    """眼心、布的朝向、看它的方向、椭圆的两根半轴、一圈圈的点。"""
    import bpy  # noqa: F401  mathutils 要等它先装进来
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    S = dome(*np.meshgrid(np.linspace(8, 100, 140), np.linspace(down_to(168.0), down_to(154.0), 120)))      # 量的是加密过的光滑帽面：布是一格格的平面，照着它走边上会有折角
    r, c = S.shape[:2]
    q = np.arange(r * c).reshape(r, c)
    cloth = BVHTree.FromPolygons([tuple(p) for p in S.reshape(-1, 3)], [tuple(map(int, p)) for p in np.stack([q[:-1, :-1], q[1:, :-1], q[1:, 1:], q[:-1, 1:]], -1).reshape(-1, 4)])
    a = np.radians(EYE[2])
    v = np.array([np.sin(a), -np.cos(a), 0])
    X, Y = np.array([np.cos(a), np.sin(a), 0]) * EYE[3], np.array([0, 0, EYE[4]])

    def land(p):
        h, n = cloth.ray_cast(Vector(p + v * 12), Vector(-v), 30)[:2]
        n = np.array(n)
        return np.array(h), n * np.sign(n @ v)
    o, n = land(on_dome(EYE[0], EYE[1]))
    t = np.linspace(0, 2 * np.pi, 29)
    t[-1] = 0
    E = np.array([[p + m * h for p, m in (land(o + (X * np.cos(w) + Y * np.sin(w)) * k) for w in t)] for k, h in EYE_RING])
    return o, n, v, X, Y, E


# ---- 帽领、抽绳、大臂鳍 -----------------------------------------------------------------------------------
# 帽领的横截面，逆着绕一圈：离领缝多远、离布多高，都是比例。中间凹一下，是帽子堆出来的两层
ROLL = np.array([[-.02, 0], [-.09, .28], [-.10, .62], [-.03, .90], [.12, 1.0], [.28, .95], [.40, .80], [.47, .70], [.55, .74], [.68, .72], [.84, .56], [.97, .34], [1.0, .16], [.93, .02], [.60, -.02]])
WIDE = {"up": ((0, .8), (.10, 1.9), (.26, 4.6), (.45, 6.7), (.72, 7.2), (1, 7.2)), "down": ((0, .9), (.10, 2.4), (.26, 4.6), (.45, 6.4), (.72, 11.0), (1, 17.5))}
TALL = {"up": ((0, .5), (.10, 1.5), (.26, 2.7), (.45, 3.4), (.72, 3.5), (1, 3.4)), "down": ((0, .5), (.10, 1.6), (.26, 3.1), (.45, 4.2), (.72, 5.4), (1, 6.0))}
LAP = ((0, .2), (.06, .9), (.16, 1.35), (.45, 1.5), (.75, 1.2), (1, .9))      # 帽领里沿盖过领缝多少厘米：拉链上段压在它底下
COL = 30                                                                    # 帽领半边多少站
DRAPE = (                                                                   # 帽领上的折痕：(第几站的比例, 绕一圈的比例)
    Crease(((.14, .34, .03, .05, 0, 0), (.26, .43, .20, .8, .16, .60), (.44, .47, .26, 1.0, .14, .72), (.62, .46, .26, 1.0, .13, .66), (.82, .46, .05, .1, 0, .3)), 1),
    Crease(((.34, .30, .03, .05, 0, 0), (.42, .42, .18, .9, .08, .52), (.47, .62, .20, 1.1, .16, .60), (.49, .80, .06, .3, .08, .5)), 1),
    Crease(((.60, .26, .03, .05, 0, 0), (.65, .42, .18, .9, .08, .50), (.67, .62, .20, 1.1, .17, .60), (.66, .80, .06, .3, .08, .5)), -1),
    Crease(((.93, .54, .03, .05, 0, 0), (.88, .64, .18, 1.1, .20, .54), (.84, .82, .06, .3, .08, .4)), 1),
    Crease(((.10, .40, .02, .04, 0, 0), (.17, .60, .14, .6, .12, .55), (.22, .80, .04, .1, .02, .4)), 1),
    Crease(((.30, .16, .02, .04, 0, 0), (.33, .30, .14, .6, .10, .45), (.32, .42, .04, .1, .02, .3)), -1))


class Coat:
    """做好的衣身：帽领、抽绳、鳍从它身上取位置和权重。"""

    def __init__(self, st):
        self.g, self.net, self.P, _, self.W = H.design(st.cut(), 1)
        g = self.g
        n = g.n
        self.X = self.P[:n]
        self.cloth = H.Cloth(g, self.X, unit(np.concatenate(self.net.N)[:n]))
        body = np.arange(len(self.cloth.P)) % (len(self.cloth.P) // 2) < g.nb * 36
        self.PB, self.NB = self.cloth.P[body], self.cloth.N[body]
        self.near, self.all = cKDTree(self.PB), cKDTree(self.P)

    def drop(self, p):
        """点落到衣身上：(位置, 法线)。"""
        d, i = self.near.query(p, 10)
        w = 1 / (d ** 2 + .01)
        w /= w.sum(-1, keepdims=True)
        N = unit((self.NB[i] * w[..., None]).sum(-2))
        q = (self.PB[i] * w[..., None]).sum(-2)
        return p - N * ((p - q) * N).sum(-1, keepdims=True), N

    def weight(self, p, k=8):
        """离得最近的几处布的权重。"""
        d, i = self.all.query(np.asarray(p, float), k)
        w = 1 / (d ** 2 + .05)
        w /= w.sum(-1, keepdims=True)
        W = (self.W[i] * w[..., None]).sum(-2)
        k = np.argsort(-W, -1)[..., 4:]
        np.put_along_axis(W, k, 0, -1)
        W[W < .02] = 0
        return W / W.sum(-1, keepdims=True)


def named(W):
    return {k: W[..., i] for i, k in enumerate(H.BONES)}


def flat(P, W):
    """站姿的网格倒回 T 姿。"""
    W = np.broadcast_to(W, (*P.shape[:-1], len(H.BONES)))
    return H.unpose(P.reshape(-1, 3), W.reshape(-1, len(H.BONES))).reshape(P.shape), W


@lru_cache(2)
def shape_collar(st):
    c = Coat(st)
    G, X = c.g.body, c.X
    path = np.concatenate([X[G[H.LOW:, H.J]], X[G[H.TOP, H.NECK_N - 1::-1]]])
    path = curve(path[path[:, 2] > 121.5], 500)
    path = path[np.argmin(np.abs(path[:, 2] - 124.6)):]
    u = np.linspace(0, 1, COL + 1)
    S = along(path, u)
    S[-1, 0] = 0
    T = unit(np.gradient(S, axis=0))
    T[-1] = -1, 0, 0
    _, N = c.drop(S)
    for _ in range(4):
        N[1:-1] = (N[:-2] + 2 * N[1:-1] + N[2:]) / 4
    N[-1, 0] = 0
    N = unit(N)
    O = np.cross(T, N)
    O = unit(O * np.sign((O * (S - [0, 2.5, 0]) * [1, 1, 0]).sum(-1, keepdims=True)))
    O[-1, 0] = 0
    wide, tall, lap = [PchipInterpolator(*np.array(k).T)(u) for k in (WIDE[st.hood], TALL[st.hood], LAP)]
    # 从领缝沿着布一步步往外走，记下每一步的位置和法线
    walk, norm, p, d = [S], [N], S, O
    m = 14
    for i in range(1, m + 1):
        q, n = c.drop(p + d * (wide / m)[:, None])
        q[-1, 0] = n[-1, 0] = 0
        d = unit(q - p)
        p = q
        walk.append(p), norm.append(unit(n))
    walk, norm = np.stack(walk, 1), np.stack(norm, 1)
    for a in (walk, norm):
        for _ in range(3):
            a[1:-1] = (a[:-2] + 2 * a[1:-1] + a[2:]) / 4
            a[-1, :, 0] = 0
    ring = curve(np.concatenate([ROLL, ROLL[:1]]), 23)
    ring[-1] = ring[0]
    ring[:, 1] = np.maximum(ring[:, 1], -.02)
    up = step(u, .08, .45)[:, None, None]
    k = np.clip(ring[:, 0], 0, 1) * m
    i0 = np.minimum(k.astype(int), m - 1)
    f = (k - i0)[None, :, None]
    base, nb = walk[:, i0] * (1 - f) + walk[:, i0 + 1] * f, norm[:, i0] * (1 - f) + norm[:, i0 + 1] * f
    lift = unit(nb * (1 - .55 * up) + np.array([0, 0, 1.0]) * .75 * up)
    P = base + lift * (ring[:, 1] * tall[:, None])[..., None] - O[:, None] * (np.clip(-ring[:, 0] / .10, 0, 1) * lap[:, None])[..., None] * np.array([1, 1, .3])
    P += nb * .12
    P[0] = P[0, :-1].mean(0)
    P[:, -1] = P[:, 0]
    at = [CubicSpline(np.linspace(0, 1, P.shape[1]), P[..., k], axis=1) for k in range(3)]

    def surface(a, b):
        i = np.clip(np.asarray(a) * COL, 0, COL - 1e-6)
        j = i.astype(int)
        r = i - j
        return np.stack([(lambda q: q[j, np.arange(len(j))] * (1 - r) + q[j + 1, np.arange(len(j))] * r)(s(b)) for s in at], -1)
    mid = P[:, :-1].mean(1, keepdims=True)
    lines = []
    for e in DRAPE:
        q = np.array(e.nodes, float)
        p, x = curve(q[:, :2], 90, q[:, 2:])
        C = surface(p[:, 0], p[:, 1])
        n = np.cross(surface(np.clip(p[:, 0] + .01, 0, 1), p[:, 1]) - C, surface(p[:, 0], p[:, 1] + .01) - C)
        n = unit(n * np.sign((n * (C - along(mid[:, 0], p[:, 0]))).sum(-1, keepdims=True)))
        t = unit(np.gradient(C, axis=0))
        lines.append((C, n, t, unit(np.cross(n, t)) * e.hard, x))
    Np = grid_normals(P)
    Np = unit(Np * np.sign((Np * (P - mid)).sum(-1, keepdims=True)))
    Np[:, -1] = Np[:, 0]
    Q = P - Np * dent(P, Np, lines)[..., None]
    Q[:, -1] = Q[:, 0]
    Q[-1, :, 0] = 0
    W = c.weight(walk[:, i0] * .5 + S[:, None] * .5, 10)                      # 离领缝近的布动得少，手一抬帽领才不会被扯走
    one = np.isin(H.BONES, ["Hips", "Spine", "Spine1", "Spine2"])             # 后中只留躯干的骨头，左右两半才严丝合缝
    k = step(np.abs(Q[..., 0]), 0, 3)[..., None]
    W = W * (one + (1 - one) * k)
    W /= W.sum(-1, keepdims=True)
    W[0] = W[0].mean(0)
    return c, Q, np.broadcast_to(mid, Q.shape), W, lines, S


BEAD = ((0, 0), (.04, .55), (.12, .95), (.24, .92), (.34, .50), (.5, .42), (.66, .50), (.76, .92), (.88, .95), (.96, .55), (1, 0))      # 骨头坠子的半宽
TIP = ((0, 0), (.06, .40), (.5, .42), (.94, .38), (1, 0))                    # 普通绳头


# 胸口的绣花，照 hoodie_f 量的：(离中线, 高度, 半宽)，厘米。她右边一条鲸尾，左边一枝鱼骨
STITCH = {-1: (((9.42, 112.77, .11), (8.96, 112.55, .13), (8.45, 112.12, .14), (8.47, 111.08, .13)), ((7.41, 112.86, .11), (7.85, 112.55, .13), (8.43, 112.12, .14))),
          1: (((9.57, 113.97, .02), (9.57, 113.41, .22), (9.57, 112.96, .32), (9.55, 112.45, .20), (9.57, 111.89, .14), (9.67, 110.68, .14), (9.70, 109.57, .14)),
              ((7.98, 112.68, .03), (8.40, 112.0, .13), (8.91, 111.59, .16), (9.55, 111.44, .14)), ((10.68, 112.48, .03), (10.12, 112.05, .12), (9.64, 111.81, .12)),
              ((8.89, 111.08, .12), (9.26, 110.88, .14), (9.67, 110.63, .13)), ((10.63, 111.10, .13), (10.30, 110.80, .15), (9.82, 110.56, .14)), ((9.23, 110.31, .08), (9.67, 110.39, .09)))}


def stitch(c, line, side):
    """一道绣线：贴着布的扁带子，中间鼓一点。返回 (点, 中线, {骨名: 权重})。"""
    q = np.array(line, float)
    q = (q - [9.4 if side > 0 else 8.5, 111.8, 0]) * [.80, .80, .85] + [10.05 if side > 0 else 9.75, 111.8, 0]            # 拉链比画里靠外，夹在拉链和抽绳中间放得下
    q = np.stack([(q[:, 0] + .12) / .928, 113.97 + (q[:, 1] - 104) / .93, q[:, 2] * 1.08], -1)      # 上面是她穿好以后的厘米，这里换回母版身高
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q[:, :2], axis=0), axis=1))])
    x, z, r = PchipInterpolator(s, q)(np.linspace(0, s[-1], max(4, int(s[-1] / .55) + 1))).T
    p, n = c.drop(np.stack([x, np.full(len(x), -11.0), z], -1))
    W = c.weight(p, 8)
    T = unit(np.gradient(p, axis=0))
    S = unit(np.cross(T, n))
    p = p + n * .05
    a = np.linspace(0, 2 * np.pi, 7)
    a[-1] = 0
    V = p[:, None] + S[:, None] * (r[:, None] * np.cos(a))[..., None] + n[:, None] * (np.maximum(r, .06)[:, None] * .7 * np.sin(a))[..., None]
    V, p = np.concatenate([p[None, :1].repeat(7, 1), V, p[None, -1:].repeat(7, 1)]), np.concatenate([p[:1], p, p[-1:]])
    W = np.concatenate([W[:1], W, W[-1:]])[:, None]
    (V, _), (p, _) = flat(V, W), flat(p[:, None], W)
    if side < 0:
        V, p = V * [-1, 1, 1], p * [-1, 1, 1]
    w = named(np.broadcast_to(W, (*V.shape[:2], W.shape[-1])))
    return V, np.broadcast_to(p, V.shape), {k if side > 0 else H.other(k): x for k, x in w.items()}


def trim(st):
    """跟着上身走的零碎：帽领、抽绳、大臂上的鳍、胸口的绣花。"""
    B, springs, chain = Bag(), [], []
    c, Q, mid, W, _, S = shape_collar(st)
    V, W = flat(Q, W)
    B.put("collar", V, RECT["collar"], flat(mid, W)[0], named(W))
    if st.strings:
        z = np.linspace(129.4, 109.4, 11)                                          # 上头藏进帽领底下
        p, n = c.drop(np.stack([np.interp(z, [112, 125, 129], [12.7, 11.8, 11.2]), np.full(11, -11.0), z], -1))
        p = p + n * np.interp(z, (109.4, 125.2, 127.4), (1.0, .75, .35))[:, None]
        w = c.weight(p[0], 12) * np.isin(H.BONES, ["Hips", "Spine", "Spine1", "Spine2"])      # 只跟躯干，手臂放下来绳子才是直着垂的
        w = w / w.sum()
        end = p[-1]
        knob, kc = leaf(np.stack([end + [0, -.05, .25], end + [.02, -.1, -1.6], end + [.05, -.1, -3.4]])[:3 if st.whale else 2], BEAD if st.whale else TIP, .42, n[-1], m=17, n=10, belly=.7)
        joints = H.unpose(np.stack([p[0], p[6], knob[-1, 0]]), np.tile(w, (3, 1)))
        for key, (P, cc) in (("cord", tube(p, .30)), ("bone", (knob, kc))):
            o, m = B.put(key, flat(P, w)[0], RECT["cord"] if key == "cord" else RECT["bone"], flat(cc, w)[0], named(w), ink=.7)
            chain.append((o, m, P[..., 2].ravel()))
        for side, tag in ((1, "l"), (-1, "r")):
            springs.append(dict(name=f"cord_{tag}", parent="Spine2", points=(joints * [side, 1, 1] * .01).tolist(), side=side, z=(p[0, 2], p[6, 2])))
    if st.whale:
        s, phi, up = np.array([9.0, 13.5, 18.5, 23.0, 26.5]), np.array([-6, -12, -22, -32, -42.0]), np.array([-.9, .2, 1.2, 2.2, 3.2])
        mid_ = H.ring(phi, s, [r + up for r in H.sleeve_r(s)])
        _, O = H.axis(s)
        P, cc = leaf(mid_, ((0, 0), (.08, 1.5), (.30, 3.1), (.55, 3.3), (.80, 1.9), (.94, .7), (1, 0)), 1.05, unit(O[2] * 1.0 + [0, -.55, .1]), m=17)
        w = c.weight(H.ring(phi[:3], s[:3], H.sleeve_r(s[:3])), 12).mean(0)
        B.put("armfin", flat(P, w)[0], RECT["armfin"], flat(cc, w)[0], named(w))
        for side, lines in STITCH.items():
            for i, q in enumerate(lines):
                V, m, w = stitch(c, q, side)
                B.put(f"stitch{side}{i}", V, RECT["cord"], m, w, mirror=False, ink=.45)
    v, f, uv, thin, w, new = B.arrays()
    for q in springs:
        a, b = np.zeros(len(v)), np.zeros(len(v))
        z0, z1 = q.pop("z")
        shift = 0 if q.pop("side") > 0 else 1
        for o, m, z in chain:
            ids = new[np.arange(o + shift * m, o + (shift + 1) * m)]
            k = ids >= 0
            y = step(z[k], z1 + 1.5, z1 - 1.5)
            a[ids[k]], b[ids[k]] = step(z[k], z0 - .3, z0 - 4) * (1 - y), y
        q.update(w={0: a, 1: b}, feel=dict(kind="ribbon", stiff=.72, drag=.45, gravity=.22, radius=.010, limit=20))
    return Part("whale_collar", v * .01, f, "whale_hood", uv, .0011, st.ink, bones=w, thin=thin, springs=springs), B


# ---- 衣身 ----------------------------------------------------------------------------------------------
@lru_cache(2)
def hem_bits(st):
    """下摆上的尾鳍、带扣和拉链头：和衣身同一个部件，组装时一起跟着裙子走。"""
    B, c = Bag(), Coat(st)
    ids, P = c.g.ids, c.P
    if st.whale:
        a = np.array([[16.2, 13.6, 85.0], [20.6, 15.6, 80.4], [25.6, 18.6, 74.6], [29.6, 21.2, 67.4]])
        Q, cc = leaf(a, ((0, 0), (.10, 1.5), (.34, 3.2), (.60, 3.3), (.84, 1.7), (.95, .65), (1, 0)), 1.0, unit(np.array([.42, -.85, .30])), m=16)
        w = c.weight(a[1], 14)
        B.put("hemfin", flat(Q, w)[0], RECT["hemfin"], flat(cc, w)[0], named(w))
        j = int(np.argmin(np.abs(P[ids["L1"][:H.J + 1], 1] + 5.0) + (P[ids["L1"][:H.J + 1], 0] < 10) * 99))
        top = P[ids["L1"][j]] + [-.1, .1, .5]
        w = c.weight(top, 10)
        for key, (Q, cc) in (("strap", tube(top + np.array([[0, 0, 0], [.05, 0, -1.4], [.1, 0, -2.8]]), .30)),
                             ("buckle", leaf(top + np.array([[.1, 0, -2.4], [.1, 0, -4.2], [.12, 0, -6.0]]), ((0, 0), (.05, .42), (.2, .52), (.6, .75), (.93, .95), (1, 0)), .34, (.75, -.66, 0), m=12, n=10, belly=.6))):
            B.put(key, flat(Q, w)[0], RECT["strap" if key == "strap" else "buckle"], flat(cc, w)[0], named(w), ink=.7)
    q = P[ids["A1"]]
    i = int(np.argmin(np.abs(q[:12, 2] - q[0, 2] - 4.6)))
    n = unit(np.array([.35, -1.0, 0]))
    o = q[i] + n * .30 - unit(q[i] - P[ids["A0"][i]]) * .35
    w = c.weight(o, 10)
    for key, C, k, h in (("pull", [[0, 0, .9], [0, 0, 0], [0, 0, -.9]], ((0, 0), (.06, .55), (.5, .62), (.94, .5), (1, 0)), .42),
                         ("pull", [[0, -.15, -.5], [.05, -.35, -2.3], [.1, -.45, -4.2]], ((0, 0), (.04, .28), (.45, .34), (.6, .46), (.95, .50), (1, 0)), .20)):
        Q, cc = leaf(o + np.array(C), k, h, n, m=10, n=8, belly=.6)
        B.put(key, flat(Q, w)[0], RECT["pull"], flat(cc, w)[0], named(w), mirror=False, ink=.7)
    return B


def hoodie(st):
    p = H.build(st=st.cut())[0]
    # 除了敞口边上一窄条和下摆，里子永远被身体挡着，弯腰抬手时却会从外层布里顶出来，不要
    q = p.v[np.array([[f[0], f[1], f[2], f[-1]] for f in p.f])]
    lost = np.array([p.thin[f].max() == 0 for f in p.f]) & (np.abs(q[..., 0]).max(1) < .30) & (q[..., 1].min(1) > -.07) & (q[..., 2].min(1) > .86) & (q[..., 2].max(1) < 1.31)   # 里层不描边，靠这个认
    p = replace(p, f=[f for f, k in zip(p.f, lost) if not k])
    uv = np.stack([p.uv[:, 0] * BODY_TEX, (1 - p.uv[:, 1]) * BODY_TEX], -1) / TEX
    uv[:, 1] = 1 - uv[:, 1]
    B = hem_bits(st)
    v, f, uv2, thin, w, _ = B.arrays()
    n = len(p.v)
    bones = {k: np.concatenate([p.bones.get(k, np.zeros(n)), w.get(k, np.zeros(len(v)))]) for k in {*p.bones, *w}}
    F = [list(q) for q in p.f] + [[i + n for i in q] for q in f]
    return Part("whale_hoodie", np.concatenate([p.v, v * .01]), F, "whale_hoodie", np.concatenate([uv, uv2]), .0011, st.ink, bones=bones,
                normals=np.concatenate([p.normals, PT.normals(v * .01, f)]), thin=np.concatenate([p.thin, thin]))


# ---- 尾巴 ----------------------------------------------------------------------------------------------
class BoneName(str):
    """挂在尾巴末节上的尾叶。变体型时 shape.Fit 只认身体的骨头，按冒号取名字；这里让它取到 Hips，和尾巴本身走同一个变换。"""

    def split(self, *a, **k):
        return ["Hips"]


LINKS, ROWS, AROUND = 8, 44, 36


def tail_grid(t):
    stem, fluke, sag, (full, taper, fat) = FORM[t.form]
    n, end = len(stem), stem[-1, 0]
    y, z = np.concatenate([stem[:, 0], fluke[:, 0]]), np.concatenate([stem[:, 1], fluke[:, 1]])
    x = np.concatenate([stem[:, 2] * t.girth, fluke[:, 2] * np.interp(fluke[:, 2], [3, 9], [t.girth, t.span])])
    ey, ez = np.concatenate([stem[:, 0], fluke[:, 3]]), np.concatenate([stem[:, 1], fluke[:, 4]])
    hd = np.concatenate([stem[:, 3], fluke[:, 6]])
    back = hd * (t.girth - 1)                                                # 粗了就整条往后让，正面还贴着裙子外面
    back[n:] = back[n - 1]
    y, ey = [np.where(np.arange(len(q)) >= n, end + (q - end) * t.chord, q) + back for q in (y, ey)]
    hd = hd * t.girth
    bow = np.concatenate([np.zeros(n), fluke[:, 5]]) * t.chord
    q = np.concatenate([[0], np.cumsum(np.hypot(np.diff(y), np.diff(z)) * .5 + np.sqrt(np.diff(x) ** 2 + np.diff(ey) ** 2 + np.diff(ez) ** 2) * .5)])
    A = np.stack([y, z, ey, ez], -1)
    r = np.linspace(0, q[-1], ROWS)
    C = CubicSpline(q, A, axis=0)(r)
    x, hd, bow = [PchipInterpolator(q, v)(r) for v in (x, hd, bow)]
    C[-1] = A[-1]
    a = np.linspace(0, 2 * np.pi, AROUND + 1)
    a[-1] = 0
    s, c = np.sin(a), np.cos(a)
    s[AROUND // 2] = 0
    k = np.abs(s)
    g = np.gradient(C[:, :2], axis=0)
    nn = unit(np.stack([g[:, 1] * -1, g[:, 0]], -1))                          # 中线的法向，朝后上方
    P = np.zeros((ROWS, AROUND + 1, 3))
    P[..., 0] = x[:, None] * s
    lean = step(r, q[n - 1], q[-1])[:, None]
    P[..., 1] = C[:, :1] * (1 - k) + C[:, 2:3] * k + bow[:, None] * np.sin(np.pi * np.clip(k, 0, 1)) ** .8
    P[..., 2] = C[:, 1:2] * (1 - k) + C[:, 3:4] * k - (.4 + 1.3 * sag * lean) * lean * k * (1 - k) * 4
    h = hd[:, None] * (1 + (fat - 1) * lean) * np.sign(c) * np.abs(c) ** (1 + (full - 1) * lean) * (1 - taper * lean * k)
    P[..., 1] += h * nn[:, :1]
    P[..., 2] += h * nn[:, 1:]
    tip = P[-1:].copy()                                                      # 后缘收成一条线
    pair = (AROUND // 2 - np.arange(AROUND + 1)) % AROUND
    tip[0] = (P[-1] + P[-1][pair]) / 2 + [0, .16, 0]
    first = np.broadcast_to(P[0].mean(0), P[:1].shape)
    P = np.concatenate([first, P, tip])
    P[:, -1] = P[:, 0]
    rr = np.concatenate([[0], r, [r[-1]]])
    mid = np.concatenate([C[:1], C, C[-1:]])
    axis = np.stack([np.zeros(len(mid)), mid[:, 0], mid[:, 1]], -1)
    return P, np.broadcast_to(axis[:, None], P.shape), rr, q[n], axis


def tail(st):
    t = st.tail
    P, c, r, root, axis = tail_grid(t)
    B = Bag()
    sv = np.linspace(0, 1, len(P))
    B.put("tail", P, RECT["tail"], c, {"Hips": 1.0}, mirror=False, sv=sv)
    v, f, uv, thin, w, new = B.arrays()
    ids = new.reshape(P.shape[:2])
    a = np.interp(FORM[t.form][0][2, 1], axis[::-1, 2], r[::-1])
    knots = np.linspace(a, root, LINKS + 1)
    J = np.stack([np.interp(knots, r, axis[:, k]) for k in range(3)], -1)
    x = (np.clip(r, a, root) - a) / (root - a) * LINKS                       # 每行在第几节
    W = np.stack([np.clip(1 - np.abs(np.clip(x, .5, LINKS - .5) - i - .5), 0, 1) for i in range(LINKS)], -1)
    W *= step(r, a - 3.5, a + 1)[:, None]
    out = np.abs(P[..., 0])
    fin = step(out, 2.4 * t.girth, 9.0 * t.span) * step(r, root - 1, root + 5)[:, None]
    ok = ids >= 0
    # 尾叶是尾巴末节的孩子，两样权重此消彼长
    ws = {i: np.zeros(len(v)) for i in range(LINKS)}
    for i in range(LINKS):
        ws[i][ids[ok]] = (np.broadcast_to(W[:, i:i + 1], ok.shape) * (1 - fin))[ok]
    springs = [dict(name="tail", parent="Hips", points=(J * .01).tolist(), w=ws, feel=dict(kind="tail", stiff=.50, drag=.36, gravity=.14, radius=.036 * t.girth, limit=24))]
    e = P[-2]
    j = int(np.argmax(e[:, 0]))
    for side, tag in ((1, "l"), (-1, "r")):
        x = np.zeros(len(v))
        x[ids[ok]] = (fin * (P[..., 0] * side > 0))[ok]
        p = np.stack([J[-1] + [2.6 * t.girth, .8, -.6], e[j]]) * [side, 1, 1]
        springs.append(dict(name=f"tailfin_{tag}", parent=BoneName(f"tail_{LINKS - 1}"), points=(p * .01).tolist(), w={0: x},
                            feel=dict(kind="tail", stiff=.62, drag=.40, gravity=.06, radius=.020, limit=26)))
    p = Part("whale_tail", v * .01, f, "whale_tail", uv, .0012, "#232748" if not t.galaxy else "#0E1645", bones={"Hips": np.ones(len(v))}, springs=springs, thin=thin)
    p.gloss = np.full(len(v), 1.5)
    return p, B


# ---- 贴图的版面 -----------------------------------------------------------------------------------------
RECT = {"hood": (8, 8, 1300, 1060), "lining": (1330, 8, 700, 600), "pipe": (1330, 640, 700, 24), "collar": (8, 1090, 1300, 620), "headfin": (1330, 690, 330, 200), "backfin": (1690, 690, 330, 200),
        "armfin": (1330, 910, 420, 260), "eye": (1780, 910, 240, 120), "cord": (1780, 1050, 240, 40), "bone": (1780, 1110, 160, 120), "tail": (8, 8, 2032, 2032),
        "hemfin": (BODY_TEX + 10, 20, 170, 330), "strap": (BODY_TEX + 10, 380, 170, 40), "buckle": (BODY_TEX + 10, 440, 170, 120), "pull": (BODY_TEX + 10, 580, 170, 100)}


class Board:
    """一张贴图。each 给出每片的画布：明暗、影子、线都用 cardigan.Ink 那一套叠。"""

    def __init__(self, st, base=None):
        self.im = np.empty((TEX, TEX, 3), np.float32)
        self.im[:] = rgb(st.main)
        if base is not None:
            self.im[:base.shape[0], :base.shape[1]] = base
        self.c = {k: rgb(getattr(st, k)) for k in ("main", "light", "deep", "line", "inside", "lining", "fin", "fin_light", "fin_deep", "white", "grey", "eye")}

    def open(self, slot, k=None):
        """画布和每个像素的位置。k 是一厘米多少像素，不给就按这片的大小估。"""
        P, a, b = slot.texels()
        if k is None:
            k = np.sqrt(slot.rect[2] * slot.rect[3] / max(np.linalg.norm(np.cross(np.gradient(slot.P, axis=0), np.gradient(slot.P, axis=1)), axis=-1).sum(), 1e-6))
        return H.Ink(a, b, k), P, a, b

    def close(self, slot, col, pad=3):
        x, y, w, h = slot.rect
        y0, x0 = max(y - pad, 0), max(x - pad, 0)
        q = np.clip(col, 0, 1)[y0 - y + pad:, x0 - x + pad:]
        q = q[:TEX - y0, :TEX - x0]
        self.im[y0:y0 + q.shape[0], x0:x0 + q.shape[1]] = q

    def tone(self, I, main, light, deep, line="line"):
        """Ink 里的明暗换成这几个颜色。"""
        c = self.c
        return I.color(dict(main=c[main], light=c[light], deep=c[deep], line=c[line]))

    def save(self, path):
        Image.fromarray((np.clip(self.im, 0, 1) * 255 + .5).astype("uint8"), "RGB").save(path)
        return path


def shadow(I, P, folds, lines, N=None):
    """折痕的影子：齐边一侧利落，另一侧淡出去；齐边外面布鼓起来亮一线。"""
    Q, dark, lit = P.reshape(-1, 3), np.zeros(P[..., 0].size, np.float32), np.zeros(P[..., 0].size, np.float32)
    for f, L in zip(folds, lines):
        reach = L[4][:, :2].max() * 1.2 + 1
        near = np.nonzero(((Q > L[0].min(0) - reach) & (Q < L[0].max(0) + reach)).all(1))[0]
        ok, d, e = H.across(L, Q[near], None if N is None else N.reshape(-1, 3)[near], reach)
        i = near[ok]
        wa, wb, _, t = e.T
        m = t * np.where(d > 0, 1 - step(d, wa - I.aa, wa + I.aa), 1 - step(-d, wb * .5, wb * 1.05)) * step(np.maximum(wa, wb), .02, .10)
        dark[i] = dark[i] + m - dark[i] * m
        lit[i] = np.maximum(lit[i], t * step(d, wa, wa + .1) * np.exp(-((d - wa) / .5) ** 2) * step(wa + wb, .2, 1.2))
    dark, lit = dark.reshape(I.v.shape), lit.reshape(I.v.shape)
    I.cover(dark), I.add(.40, lit * (1 - dark))


def dashes(x, run=.42, gap=.20):
    """明线的针脚。"""
    q = x % (run + gap)
    return step(q, 0, .05) * step(q, run + .05, run)


def fin_paint(bd, slot, back=False):
    """鳍：正蓝色的厚布，根上深一点，两条边亮一线。a 绕一圈（0、.5 是两条边），b 从根到尖。"""
    I, P, a, b = bd.open(slot)
    e = np.minimum(np.minimum(np.abs(a - 0), np.abs(a - 1)), np.abs(a - .5))        # 离边多远，圈的比例
    I.add(.30, step(b, .1, .8)), I.add(.45, step(e, .040, .010)), I.cover(.70 * step(b, .42, .0))
    bd.close(slot, bd.tone(I, "fin", "fin_light", "fin_deep"))


def paint_hood(st, path):
    bd = Board(st)
    _, _, rim, lines, _, _ = shape_hood()
    _, B = hood(replace(st, whale=True))
    _, T = trim(replace(st, whale=True, strings=True))
    s = B.slots["hood"]
    I, P, a, b = bd.open(s)
    N = unit(P - HEART)
    line = curve(rim, 1500)
    far, i = cKDTree(line).query(P.reshape(-1, 3))
    far, run = far.reshape(a.shape), (i * arc(line)[-1] / 1500).reshape(a.shape)
    I.add(.20, step(P[..., 2], 146, 165) * 2 - 1)
    shadow(I, P, DUCT, lines, N)
    I.sew(np.abs(P[..., 0]), .75)                                             # 头顶正中的缝
    I.draw(np.where(dashes(P[..., 1] + P[..., 2]) > .5, np.abs(P[..., 0]) - .42, 9), .035, .40)
    I.draw(np.where(dashes(run) > .5, far - 1.55, 9), .04, .50), I.add(.25, bump(far - 1.75, .06, .05)), I.cover(.16 * step(far, 1.5, 1.4))
    I.cover(.30 * step(far, .75, .35))
    I.cover(.26 * step(P[..., 2], 143.0, 139.6) * step(P[..., 1], 6, 13))
    if st.whale:
        for L, w, t in ((HEAD_FIN, 2.2, .55), (BACK_FIN, 1.9, .4)):           # 鳍底下的影子
            C = along(curve(L[0], 200), np.linspace(.02, .55 if L is HEAD_FIN else .98, 80))
            C[:, 2] -= .7 if L is HEAD_FIN else .3
            d = cKDTree(C).query(P.reshape(-1, 3))[0].reshape(a.shape)
            I.cover(t * step(d, w + .5, w))
        o, _, v, X, Y, _ = eye_patch()
        d = (np.hypot((P - o) @ X / (X @ X), (P - o) @ Y / (Y @ Y)) - 1) * EYE[3]
        I.cover(.5 * step(np.where((P - o) @ v > -4, d, 9), .45, .15))
    bd.close(s, bd.tone(I, "main", "light", "deep"))
    s = B.slots["lining"]
    I, P, a, b = bd.open(s)
    I.add(.30, step(b, .80, .98)), I.cover(.45 * step(b, .82, .55)), I.draw(np.abs(P[..., 0]), .07, .6)
    I.draw((b - .90) * 30, .05, .5)
    bd.close(s, bd.tone(I, "lining", "inside", "lining") * (1 - .22 * I.dark[..., None]))
    for q, keys in ((B, ("pipe",)), (T, ("cord", "bone"))):
        for k in keys:
            s = q.slots[k]
            I, P, a, b = bd.open(s)
            if k == "cord":
                I.cover(.55 * step(np.abs((b * 22 + a * 2) % 1 - .5), .36, .48))
            if k == "bone":
                I.cover(.5 * step(np.abs(b - .5), .17, .02) * .6)
            bd.close(s, bd.tone(I, "white", "white", "grey", "grey"))
    for q, k in ((B, "headfin"), (B, "backfin"), (T, "armfin")):
        fin_paint(bd, q.slots[k], k == "backfin")
    s = B.slots["eye"]
    I, P, a, b = bd.open(s)
    r = np.interp(b, [0, .12, .3, .6, 1], EYE_RING[:, 0])
    x, y = r * np.cos(a * 2 * np.pi), r * np.sin(a * 2 * np.pi)
    col = np.broadcast_to(bd.c["eye"], (*x.shape, 3)).copy()
    col += (bd.c["fin_deep"] - col) * (.65 * step(np.hypot(x, y + .25), 1.02, .95) * step(y, -.25, -.45) * step(np.hypot(x, y), .92, .86))[..., None]
    col += (1 - col) * (step(np.hypot(x, y - .48), .25, .20))[..., None]
    bd.close(s, col)
    # 帽领
    c, Q, _, _, lines, seam = shape_collar(st)
    s = T.slots["collar"]
    s = Slot(s.key, s.rect, Q, s.su, s.sv)                                    # 折痕是在站姿里定的
    I, P, a, b = bd.open(s)
    I.add(.30, step(a, .62, .24) * step(a, .02, .12))
    shadow(I, P, DRAPE, lines)
    I.cover(.60 * step(a, .74, .86) * step(b, .03, .15)), I.cover(.55 * step(a, .16, .06))
    I.cover(.22 * step(np.abs(a - .47), .05, .015) * step(b, .2, .4))
    I.sew(np.abs(P[..., 0]), .7)
    I.draw(np.where(dashes(b * 34) > .5, (a - .175) * 20, 9), .045, .45)
    bd.close(s, bd.tone(I, "main", "light", "deep"))
    return bd.save(path)


def pen(im, box, scale=3):
    """在贴图的一块上用折线画：返回 (画线, 画多边形, 收工)。"""
    x0, y0, x1, y1 = [int(v) for v in box]
    x0, y0 = max(x0, 0), max(y0, 0)
    q = Image.fromarray((np.clip(im[y0:y1, x0:x1], 0, 1) * 255 + .5).astype("uint8")).resize(((x1 - x0) * scale, (y1 - y0) * scale), Image.LANCZOS)
    d = ImageDraw.Draw(q)
    hexed = lambda c: tuple(int(v * 255 + .5) for v in c)
    at = lambda p: [((x - x0) * scale, (y - y0) * scale) for x, y in np.asarray(p)]

    def done():
        im[y0:y1, x0:x1] = np.asarray(q.resize((x1 - x0, y1 - y0), Image.BOX), np.float32) / 255
    return (lambda p, w, c: d.line(at(p), fill=hexed(c), width=max(int(round(w * scale)), 1), joint="curve")), (lambda p, c: d.polygon(at(p), fill=hexed(c))), done


def paint_hoodie(st, path):
    cut = st.cut()
    H.paint(cut, path)
    im = np.asarray(Image.open(path).convert("RGB"), np.float32) / 255
    bd, B = Board(st, im), hem_bits(replace(st, whale=True))
    im, c = bd.im, bd.c
    g, net, _, _, _ = H.design(cut, 1)
    cells = H.cells_of(cut)
    # 拉链：布带、一颗颗齿、外沿压线
    for t in (0, 1):
        cell = cells["band", t]
        w, h = cell.size[::-1] if cell.turn else cell.size
        line, _, done = pen(im, (cell.x, cell.y, cell.x + w, cell.y + h))
        q = np.array(list(net.uv["band"].values()))
        lo, hi = q[:, 0].min() + .2, q[:, 0].max()
        s = np.linspace(lo, hi, 60)
        rail = lambda b, w_, col: line(cell.px(np.stack([s, np.full(60, b)], -1)), w_ * cell.k, col)
        rail(.95, .95, c["white"]), rail(.52, .07, c["line"]), rail(.98, .42, c["grey"] * .35 + c["white"] * .65)
        for a in np.arange(lo, hi, .42):
            line(cell.px(np.array([[a, .76], [a, 1.22]])), .20 * cell.k, c["white"])
            line(cell.px(np.array([[a + .21, .78], [a + .21, 1.20]])), .10 * cell.k, c["grey"] * .8)
        done()
    # 前片：斜插袋、胸口的小鱼骨；后片：开衩上面的尖
    at = {n: (np.array(list(net.uv[n])), np.array(list(net.uv[n].values()))) for n in ("front", "back")}
    ids, uv = at["front"]
    k = (ids < g.n) & (g.N[np.minimum(ids, g.n - 1), 1] < -.25)
    front = LinearNDInterpolator(g.X[ids[k]][:, [0, 2]], uv[k])
    cell = cells["front", 0]
    w, h = cell.size[::-1] if cell.turn else cell.size
    line, fill, done = pen(im, (cell.x, cell.y, cell.x + w, cell.y + h))
    on = lambda p: cell.px(front(np.asarray(p, float)))
    s = np.linspace(0, 1, 30)[:, None]
    a, b, bend = np.array([12.4, 101.0]), np.array([18.2, 90.6]), np.array([.5, .25])
    lip = lambda off: a * (1 - s) + b * s + bend * np.sin(np.pi * s) + np.array([-.87, -.49]) * off
    line(on(np.concatenate([lip(0), lip(1.35)[::-1], lip(0)[:1]])), .11 * cell.k, c["line"] * .7 + c["deep"] * .3)
    line(on(lip(-.12)), .30 * cell.k, c["deep"]), line(on(lip(.02)), .12 * cell.k, c["line"]), line(on(lip(.22)), .12 * cell.k, c["light"])
    for i in range(0, 28, 2):
        line(on(lip(1.1)[i:i + 2]), .06 * cell.k, c["line"] * .5 + c["main"] * .5)
    if st.whale:
        o = np.array([10.55, 119.6])
        d, e = np.array([.45, -.89]), np.array([.89, .45])
        d, e = d * 1.35, e * 1.35
        for w_, tone in ((.40, c["line"] * .5 + c["deep"] * .5), (.20, c["white"])):
            for p in ([o - d * 1.0, o + d * .9], [o - d * .45 - e * .55, o - d * .45 + e * .55], [o - e * .45, o + e * .45], [o + d * .4 - e * .3, o + d * .4 + e * .3],
                    [o + d * .9, o + d * 1.4 + e * .45], [o + d * .9, o + d * 1.4 - e * .45]):
                line(on(np.linspace(*p, 6)), w_ * cell.k, tone)
    done()
    if st.vent:
        cell = cells["back", 0]
        w, h = cell.size
        o = net.uv["back"][int(g.body[0, 0])]
        e = net.uv["back"][int(g.body[0, VENT])]
        line, fill, done = pen(im, (cell.x, cell.y, cell.x + w, cell.y + h))
        half = abs(e[0]) * .62
        fill(cell.px(np.array([[-half, o[1] - .1], [half, o[1] - .1], [.25, o[1] + 2.3], [0, o[1] + 2.7], [-.25, o[1] + 2.3]])), c["lining"] * .8)
        line(cell.px(np.array([[-half - .1, o[1] - .1], [0, o[1] + 2.75], [half + .1, o[1] - .1]])), .14 * cell.k, c["line"])
        done()
    fin_paint(bd, B.slots["hemfin"])
    for k in ("strap", "buckle", "pull"):
        I, P, a, b = bd.open(B.slots[k])
        if k == "buckle":
            I.cover(.6 * step(np.abs(b - .30), .05, .02) + .5 * step(np.abs(b - .72), .04, .02))
        if k == "pull":
            I.cover(.5 * step(np.abs(b - .55), .06, .02))
        bd.close(B.slots[k], bd.tone(I, "white", "white", "grey", "grey"))
    return bd.save(path)


def paint_tail(st, path):
    t = st.tail
    _, B = tail(st)
    s = B.slots["tail"]
    P, a, b = s.texels()
    c = {k: rgb(getattr(t, k)) for k in ("main", "light", "deep", "glow")}
    top = np.cos(2 * np.pi * a)                                              # 1 正后面，-1 正前面
    rim = np.abs(np.sin(2 * np.pi * a))                                      # 1 两侧的边
    if t.galaxy:
        C = np.array([rgb(k) for k in t.galaxy])
        fl = step(b, .50, .72)                                               # 到了尾叶越往边上越亮
        x = np.clip(b * .80 + .24 * fl * step(rim, .45, 1) + .10 * step(b, .90, 1.0), 0, 1) * (len(C) - 1)
        col = np.stack([np.interp(x, np.arange(len(C)), C[:, k]) for k in range(3)], -1)
        # 顺着尾巴淌下来的几道星云：亮的一层、暗的一层
        flow = np.sin(P[..., 0] * .9 + np.sin(P[..., 2] * .16) * 2.2 + P[..., 1] * .25) + .6 * np.sin(P[..., 0] * -.5 + P[..., 2] * .23 + 1.3)
        lit = np.stack([np.interp(np.clip(x + .9, 0, len(C) - 1), np.arange(len(C)), C[:, k]) for k in range(3)], -1)
        col = col + (lit - col) * (.60 * step(flow, .55, 1.25) * (1 - .6 * fl))[..., None] + (C[0] - col) * (.40 * step(flow, -.7, -1.25) * (1 - .6 * fl))[..., None]
        halo = step(rim, .70, .98) * step(b, .06, .30) * .38                 # 边上透光：半透明的感觉靠它，不真的开透明
        col = col + (rgb("#2FA0F2") - col) * halo[..., None]
        edge = step(rim, .955, .995) * step(b, .2, .5) + step(b, .972, .992)
        col = col + (c["glow"] - col) * (.75 * np.clip(edge, 0, 1))[..., None]
        rng = np.random.default_rng(11)
        h, w = a.shape
        g_ = np.linalg.norm(np.gradient(P, axis=1), axis=-1), np.linalg.norm(np.gradient(P, axis=0), axis=-1)
        for i in range(t.stars):                                             # 星点：小的是圆点，大的是四角星；按那儿一厘米多少像素画，不会被拉扁
            x, y = rng.integers(20, w - 20), int(60 + (h - 90) * rng.random() ** .65)
            r = rng.choice([.12, .18, .26, .75, 1.25], p=[.32, .26, .16, .17, .09])
            kx, ky = 1 / max(g_[0][y, x], 1e-3), 1 / max(g_[1][y, x], 1e-3)
            if max(kx, ky) * r > 90 or max(kx, ky) > 4 * min(kx, ky):          # 尖上网格挤在一起，画了会拉成一道
                continue
            rx, ry = int(min(r * kx * 1.6, 240)) + 2, int(min(r * ky * 2.4, 300)) + 2
            y0, y1, x0, x1 = max(y - ry, 0), min(y + ry, h), max(x - rx, 0), min(x + rx, w)
            v, u = np.meshgrid((np.arange(y0, y1) - y) / ky / r, (np.arange(x0, x1) - x) / kx / r, indexing="ij")
            m = step(np.hypot(u, v), 1.1, .7) if r < .3 else np.maximum(step(np.sqrt(np.abs(u)) + np.sqrt(np.abs(v * .42)), 1.02, .86), .45 * step(np.hypot(u, v), .75, 0))
            col[y0:y1, x0:x1] += (np.array([.93, .99, 1.0]) - col[y0:y1, x0:x1]) * m[..., None] * (.75 + .25 * rng.random())
    else:
        col = np.broadcast_to(c["main"], (*a.shape, 3)).copy()
        soft = np.exp(-((np.sin(2 * np.pi * a) - .40) / .22) ** 2) * step(top, 0, .4)        # 背上一道柔光，偏左
        col += (c["light"] - col) * (.80 * soft * step(b, .06, .2) * step(b, .80, .62))[..., None]
        col += (c["deep"] - col) * (.55 * step(top, -.1, -.6) + .35 * step(b, .97, 1.0))[..., None]
        fl = step(b, .74, .84)                                               # 尾叶上两道顺着叶脉的亮面
        col += (c["light"] - col) * (.38 * fl * step(top, .1, .3) * step(np.abs(rim - .55 - .3 * (b - .85)), .20, .06) * step(b, .96, .90))[..., None]
    bd = Board(st)
    bd.im[:] = c["main"]
    bd.close(s, col)
    return bd.save(path)


# ---- 对外 ----------------------------------------------------------------------------------------------
SLIM = dict(whale_hoodie=.95, whale_collar=1.0, whale_hood=1.0, whale_tail=1.0)      # 交出去前各减到几成


def build(b=None, st=None):
    st = st or Style()
    out = []
    if "hoodie" in st.wear:
        out += [hoodie(st), trim(st)[0]]
    if "hood" in st.wear and st.hood == "up":
        out.append(hood(st)[0])
    if "tail" in st.wear:
        out.append(tail(st)[0])
    return [slim(p, SLIM[p.name]) for p in out]


def mats(texdir, st=None):
    st = st or Style()
    os.makedirs(texdir, exist_ok=True)
    at, out = lambda k: os.path.join(texdir, k + ".png"), {}
    if "hoodie" in st.wear:
        out["whale_hoodie"] = Mat("#FFFFFF", st.shade, paint_hoodie(st, at("whale_hoodie")))
    if "hoodie" in st.wear or "hood" in st.wear:
        out["whale_hood"] = Mat("#FFFFFF", st.shade, paint_hood(st, at("whale_hood")))
    if "tail" in st.wear:
        m = out["whale_tail"] = Mat("#FFFFFF", st.tail.shade, paint_tail(st, at("whale_tail")), soft=.05)
        m.gloss = .35                                                        # 导出时写进 json 的高光
    return out
