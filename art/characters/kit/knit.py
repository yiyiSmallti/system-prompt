"""针织衫：背心、套头衫、高领；麻花、平针、罗纹、菱形格，外加一件布马甲。

    w = closet.outfit(shirt=dict(st=knit.SHIRT["claude"]), knit=dict(st=knit.WEAR["claude"]), …)

内部用厘米。身体部分和衬衫一样先铺在离身体一定松量的面上，再展平成纸样，针脚、麻花、折影都在纸样上画。
权重直接取衬衫那张壳的：里外两层在同一个地方的权重一样，手臂怎么动，袖窿边都不会把衬衫顶出来。
预览和别的体型组装时法线会按形体重算，所以明暗要靠形体本身干净，这里不写自定义法线。
"""
import os
from dataclasses import dataclass, replace
from functools import lru_cache

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree

import body as B
import cardigan as CD
import mesh
import shirt as S
from parts import Mat, Part
from shirt import Fold, arclen, along, step, table, unit


@dataclass(frozen=True)
class Style:
    """尺寸是厘米，高度从脚底量，都按 1.62 米的母版。"""
    kind: str = "vest"                  # vest 背心，pullover 长袖
    neck: str = "v"                     # v、crew 圆领、turtle 高领
    stitch: str = "cable"               # cable 麻花、plain 平针、rib 罗纹、argyle 菱形格、cloth 梭织布（马甲）
    back: str = ""                      # 后背的针法，不写就和前面一样
    vee: float = 123.6                  # V 领的边最低到哪
    hem: float = 101.6                  # 下摆底边
    rib: float = 3.7                    # 下摆罗纹高，0 是折边
    neck_w: float = 1.9                 # 领口罗纹宽
    arm_w: float = 1.6                  # 袖窿罗纹宽
    wide: float = 0.0                   # 背心肩头再往外伸多少
    cuff: float = 5.4                   # 长袖袖口罗纹长
    cuff_end: float = 54.6              # 袖口到哪（离中线，手腕在 52）
    ease: float = 1.0                   # 松量倍数：1 套在衬衫外面，.55 贴身穿、上面还要套外套
    loose: float = 0.0                  # 胸以下再放宽多少厘米
    side: tuple = ()                    # 只管两侧，再放（收）多少：((高度, 厘米), …)
    hang: float = 0.0                   # 0 照着腰收，1 从胸口直直垂到下摆（男款、宽松款）
    puff: float = 0.7                   # 下摆罗纹上头鼓出来多少
    sleeve: float = 1.0                 # 袖子松量倍数
    shoulder: float = 1.2               # 和里面衬衫的 shoulder 写一样的
    tucked: bool = False                # 下摆塞进裙腰、裤腰（hem 写 102.6、rib 写 0）
    open: float = 0.0                   # 前面敞开：半边的空当，0 是套头
    fold: float = 1.0                   # 折痕起伏
    dense: float = 1.0                  # 布线疏密，配角 .8
    thick: float = 0.28
    raise_: float = 0.12                # 罗纹比大身高出多少
    cables: tuple = (0.0, 5.9)          # 麻花离中线多远（左右各一条）
    point: float = 0.0                  # 马甲前面两个尖比下摆低多少
    buttons: tuple = ()                 # 扣子高度
    pockets: tuple = ()                 # 贴袋 (x, 上沿 z, 宽, 高, 颜色)
    badge: tuple = ()                   # 校徽 (x, z)
    main: str = "#F9E9D6"
    light: str = ""                     # 不写的几种由 main 推出来
    soft: str = ""                      # 折影
    deep: str = ""                      # 折痕最深处
    line: str = ""                      # 缝线、针脚
    trim: str = ""                      # 罗纹颜色，不写和大身一样
    accent: str = "#C9CCD6"             # 菱形格
    wood: str = "#4A3A34"               # 扣子
    shade: str = "#CFC4DA"              # 背光面乘的颜色
    ink: str = "#4A3444"
    tex: int = 2048


CLAUDE = Style(vee=123.6, hem=100.75, rib=3.4, dense=1.3, puff=1.0, side=((96, .6), (103, .6), (107, .3), (110, .8), (112, .6), (113.5, -.2), (115, -1.1), (116.5, -1.4), (118, -1.2), (120, -.8), (123, -.1), (130, 0)),
               light="#FFF8EC", soft="#EED6C4", deep="#D8B4A6", line="#AD8579", shade="#EBDCD6", ink="#6B4A48")
_CAST = Style(stitch="plain", dense=.8, tex=1024)
_MAN = replace(_CAST, wide=.7, hem=96.6, rib=4.6, loose=.5, hang=.85, puff=.8, vee=121.5)
_HIGH = replace(_CAST, kind="pullover", neck="turtle", ease=.5, puff=.25, sleeve=.45, shoulder=.4, hem=100.5, rib=3.0, cuff=4.0, cuff_end=53.0, fold=.6)
WEAR = {
    "claude": CLAUDE,
    "club_ai_head": replace(_MAN, main="#6B6973", badge=(7.4, 126.0)),
    "book_owner": replace(_MAN, main="#39463C", vee=122.5, pockets=((8.0, 125.6, 6.0, 7.0, "#EAD9C2"),)),
    "landlord": replace(_CAST, stitch="cable", back="plain", cables=(7.6,), open=3.8, vee=122.0, hem=83.0, rib=3.6, puff=.2, loose=2.0, hang=1., neck_w=2.2, arm_w=1.3, wide=1.2,
                        pockets=((8.6, 97.5, 6.8, 8.6, ""),), main="#DCC7A4"),
    "nurse": replace(_HIGH, stitch="rib", main="#C9C8D0", tucked=True, hem=102.4, rib=0.),
    "clerk_night": replace(_HIGH, main="#3B3942"),
    "record_owner": replace(_HIGH, main="#35343B", hem=102.4, rib=0., tucked=True),
    "homeware_boss": replace(_CAST, kind="pullover", neck="crew", main="#9C2F3E", hem=102.4, rib=0., tucked=True, loose=.5, puff=.1, cuff_end=53.6, shoulder=.6, ease=.8),
    "crowd_girl_b": replace(_CAST, main="#3E4766", trim=""),
    "crowd_casual_f": replace(_CAST, kind="pullover", neck="crew", main="#D9A7A0", hem=98.5, rib=4.2, loose=.4, hang=.6, puff=.8, shoulder=.6, ease=.8),
    "clocksmith": replace(_CAST, stitch="cloth", main="#57555F", vee=117.5, hem=99.0, rib=0., neck_w=.7, arm_w=.7, puff=0., loose=.2, point=4.2,
                          raise_=.05, buttons=(115.2, 111.4, 107.6, 103.8, 100.0), fold=.8, wood="#2E2A30"),
}
_SH = S.Style(shoulder=1.2, ease=1.25, pouch=.45, with_pocket=False, with_badge=False, bow_size=.74)
SHIRT = {                               # 里面配的衬衫
    "claude": _SH,
    "crowd_girl_b": _SH,
    "club_ai_head": replace(_SH, with_bow=False),
    "book_owner": replace(_SH, white="#FFFFFF", with_bow=False),
    "clocksmith": replace(_SH, with_bow=False),
}


def tones(st):
    """没写的几种颜色从本色推：越深的地方越偏冷偏紫。"""
    c = S.rgb(st.main)
    lum = float(c @ [.3, .59, .11])
    h = lambda a: "#%02X%02X%02X" % tuple(int(round(float(x) * 255)) for x in np.clip(a, 0, 1))
    k = np.array([.80, .77, .88], np.float32)
    return dict(main=st.main, light=st.light or h(c + (1 - c) * (.16 if lum < .5 else .35)), soft=st.soft or h(c * k), deep=st.deep or h(c * k * k * .86),
                line=st.line or h(c * k * k * k * .72))


# ---- 松量 ----------------------------------------------------------------------------------------------
Z = (84, 96, 104, 108, 110.5, 113, 116, 120, 124, 128, 131, 134, 137.5)
FRONT = table(Z, (2.0, 2.0, 2.0, 1.95, 1.8, 1.65, 1.45, 1.25, 1.2, 1.0, .85, .8, .7))
SIDE = table(Z, (1.9, 1.8, 1.75, 1.75, 1.5, 1.1, .90, .85, .95, 1.05, 1.0, .9, .75))
BACK = table(Z, (2.0, 2.0, 2.0, 2.15, 2.2, 2.1, 1.9, 1.65, 1.45, 1.2, 1.05, .9, .75))
SLEEVE = table((12, 16, 22, 28, 32, 36, 41, 44, 46.5, 48.2, 49.2), (1.3, 1.55, 1.8, 1.8, 1.7, 1.9, 2.5, 2.7, 2.3, 1.5, .9))


class Ease:
    def __init__(self, b, st):
        self.st, self.a = st, S.Ease(b, S.Style(shoulder=st.shoulder))
        self.side = table(*zip(*st.side)) if st.side else None

    def ring(self, c, z):
        """c 是方位角的余弦（前 1，后 -1）。"""
        o = SIDE(z) + (np.where(c > 0, FRONT(z), BACK(z)) - SIDE(z)) * c * c
        k = self.st.ease + (1 - self.st.ease) * step(110, 105, z)      # 再贴身的款，下摆也要盖得住裤腰、裙腰
        o = o * k + self.st.loose * step(131, 115, z)
        if self.side:
            o = o + self.side(z) * (1 - c * c)
        if self.st.tucked:
            o = o * (1 - step(108.5, 105.6, z)) + .22 * step(108.5, 105.6, z)
        return o + (self._gap(z, 0) + (np.where(c > 0, self._gap(z, 1), self._gap(z, 2)) - self._gap(z, 0)) * c * c if self.st.hang else 0)

    def _gap(self, z, k):
        """从胸口到下摆拉直，比贴身的那条线宽出多少。k：0 侧面、1 前、2 后。缝以下的罗纹不再跟着胯往外撇。"""
        r = lambda z: self.a.b._t(np.clip(z, 78, 136))[..., k] + (SIDE, FRONT, BACK)[k](z)
        z1, z0 = 118., self.st.hem
        t = np.clip((z - z0) / (z1 - z0), 0, 1)
        return self.st.hang * np.clip(r(np.float64(z0)) * (1 - t) + r(np.float64(z1)) * t - r(z), 0, None) * (z < z1)

    def __call__(self, p):
        x, z = np.abs(p[..., 0]), p[..., 2]
        o = self.ring(np.cos(self.a.angle(p)), z)
        # 衬衫肩头垫高的那块照样让出来
        cap = self.st.shoulder * step(5.0, 12.0, x) * step(27.0, 13.5, x) * step(124.0, 133.0, z) * np.exp(-((p[..., 1] - 1.6) / 4.2) ** 2)
        if self.st.kind == "vest":
            return o + cap
        w = step(12.5, 17.5, x)
        return o * (1 - w) + SLEEVE(x) * w * self.st.sleeve + cap


@lru_cache(2)
def _form():
    return S.Form(B.Body())


@lru_cache(2)
def _under():
    """里面那件衬衫的壳，只用它的权重。"""
    return S.Shell(B.Body(), S.Style())


# ---- 折痕 ----------------------------------------------------------------------------------------------
# f 前、b 后：(x, z)，照她自己的左右，+x 是她左手边；F、B 的高度从下摆罗纹的缝往上量
FOLDS = (
    # 胸下面一片软的，两边高低不一样
    Fold("f", ((-12.8, 120.4), (-10.4, 119.4), (-7.4, 118.3), (-4.2, 118.6), (-1.9, 120.2), (-3.0, 117.4), (-6.2, 115.4), (-9.6, 115.4), (-12.2, 117.6)), .40, .22, 0, .06, .30),
    Fold("f", ((12.8, 120.6), (10.2, 119.6), (7.6, 118.8), (4.6, 118.9), (2.1, 120.3), (3.4, 117.9), (6.0, 116.0), (9.2, 116.2), (12.2, 118.2)), .40, .20, 0, .06, .30),
    # 腋下甩出来的
    Fold("f", ((-12.9, 118.6), (-11.2, 118.0), (-9.4, 116.3), (-8.0, 113.7), (-7.6, 112.0), (-9.0, 113.4), (-10.6, 115.2), (-12.2, 116.8)), .85, .25, 3.4, .22, .16),
    Fold("f", ((12.9, 118.8), (11.6, 117.6), (10.4, 115.6), (9.8, 113.4), (9.9, 111.8), (10.9, 113.6), (12.0, 115.8)), .80, .25, -3.2, .20, .16),
    # 腰里横着扯的
    Fold("F", ((-12.9, 7.6), (-10.8, 7.2), (-8.0, 7.3), (-5.2, 8.4), (-3.9, 9.2), (-6.0, 6.8), (-8.8, 5.7), (-11.4, 5.9)), .75, .20, 3.6, .22, .16),
    Fold("F", ((12.9, 8.6), (10.6, 7.8), (8.0, 7.7), (6.0, 8.2), (7.8, 6.6), (10.4, 6.3), (12.4, 7.0)), .75, .22, -3.0, .22, .16),
    Fold("F", ((12.8, 5.2), (10.2, 4.7), (7.2, 5.0), (3.6, 6.4), (6.4, 4.0), (9.6, 3.2), (12.2, 3.7)), .65, .18, -3.4, .18, .16),
    Fold("F", ((-1.6, 1.0), (-.8, 3.2), (.4, 6.4), (1.2, 8.8), (1.4, 5.8), (1.2, 2.6), (.4, .9)), .45, .14, 0, .12, .22),
    # 罗纹收口上头的小帐篷
    Fold("F", ((-10.2, .1), (-9.4, 1.0), (-8.2, 1.5), (-6.6, 1.3), (-5.4, .5), (-5.0, .1)), .80, .55, 0, .12, .12),
    Fold("F", ((-3.6, .1), (-2.9, .7), (-1.8, .9), (-.8, .5), (-.4, .1)), .70, .50, 0, .08, .12),
    Fold("F", ((2.2, .1), (3.0, 1.0), (4.6, 1.5), (6.2, 1.1), (7.2, .1)), .80, .55, 0, .12, .12),
    Fold("F", ((9.0, .1), (9.6, .8), (10.8, 1.1), (11.8, .7), (12.2, .1)), .75, .50, 0, .10, .12),
    # 后背：肩胛撑起来往腰里收，腰窝横着堆
    Fold("b", ((-12.6, 121.0), (-11.0, 121.4), (-9.0, 119.6), (-7.0, 116.2), (-5.6, 112.4), (-7.6, 114.4), (-9.8, 117.2), (-11.6, 119.4)), .75, .20, 3.6, .22, .20),
    Fold("b", ((12.6, 121.2), (10.8, 121.0), (9.4, 118.6), (8.2, 115.4), (7.6, 112.6), (9.2, 114.8), (11.0, 117.6)), .75, .20, -3.4, .22, .20),
    Fold("b", ((-2.2, 126.5), (-1.2, 122.0), (-.6, 117.0), (.4, 112.4), (1.2, 117.4), (.8, 122.6), (.2, 126.4)), .24, .14, 0, .08, .40),
    Fold("B", ((-12.6, 8.4), (-9.8, 7.4), (-6.4, 7.6), (-2.6, 8.8), (-5.6, 6.5), (-9.2, 5.7), (-12.0, 6.4)), .75, .20, 3.8, .24, .16),
    Fold("B", ((12.6, 7.4), (9.6, 6.8), (6.4, 7.0), (3.2, 7.6), (6.2, 5.8), (9.4, 5.2), (12.0, 5.6)), .75, .20, -3.8, .24, .16),
    Fold("B", ((-12.4, 4.4), (-9.0, 3.7), (-5.6, 4.3), (-7.8, 2.9), (-11.4, 2.7)), .60, .18, 3.0, .16, .16),
    Fold("B", ((-9.6, .1), (-8.6, 1.2), (-6.8, 1.5), (-5.0, 1.0), (-4.2, .1)), .80, .55, 0, .12, .12),
    Fold("B", ((-1.8, .1), (-.8, 1.0), (.8, 1.3), (2.6, .9), (3.4, .1)), .80, .55, 0, .10, .12),
    Fold("B", ((6.0, .1), (7.0, 1.0), (8.8, 1.3), (10.4, .9), (11.2, .1)), .80, .55, 0, .10, .12),
)


# ---- 半边的底形 ------------------------------------------------------------------------------------------
def _perp(E, N, first=None):
    """曲线 E 上每点在布面里、垂直于曲线的方向（切向 × 法线的反向）。"""
    T = unit(np.gradient(E, axis=0))
    if first is not None:
        T[0] = unit(first)
    A = unit(np.cross(N, T))
    for _ in range(3):
        A[1:-1] = unit(A[:-2] + 2 * A[1:-1] + A[2:])
    return A


class Half:
    """她左半边（x>=0）的壳。low 下半圈 (行, 列)：列从前中到后中；FU、BU 上半身前后；loop 袖窿。"""

    def __init__(self, b, st):
        self.b, self.st, F = b, st, _form()
        self.F, self.off = F, Ease(b, st)
        d = lambda n: max(int(round(n * st.dense)), 4)
        NF, NB, NR = d(15), d(14), d(12)
        NK = d(8)
        self.NF, self.NB, self.NR, self.NK = NF, NB, NR, NK
        off, wide = self.off, st.kind == "vest"
        self.zs = zs = st.hem + (st.rib or .6)                     # 罗纹的缝
        lin = lambda k: np.linspace(0, 1, k + 1)
        curve = lambda pts, t: along(F.put(mesh.catmull(np.asarray(pts, float), 200), off), t)
        nrm = lambda p: unit(F.at(p)[1])
        # 领口的边和缝
        if st.neck == "v":
            v = st.vee
            k = (135.9 - v) / (135.9 - 123.6)
            f_ = lambda x, z: (x, 0, 135.9 - (135.9 - z) * k)
            front = [(0, 0, v), f_(1.15, 125.05), f_(2.3, 126.5), f_(3.45, 127.95), f_(4.8, 130.2), f_(5.95, 132.9), (7.0, 2.6, 136.0)]
            back = [(7.0, 2.6, 136.0), (6.3, 6.4, 136.3), (3.6, 8.6, 135.7), (0, 9.4, 135.3)]
        elif st.neck == "crew":
            front = [(0, -5, 132.8), (2.4, -4.4, 133.3), (4.4, -2.4, 134.8), (5.9, .4, 136.2), (6.2, 2.8, 136.7)]
            back = [(6.2, 2.8, 136.7), (5.3, 6.0, 136.9), (3.0, 7.9, 136.6), (0, 8.5, 136.5)]
        else:
            front = [(0, -2.6, 134.8), (2.4, -2.0, 135.1), (4.2, -.2, 135.7), (5.4, 1.6, 136.2), (5.6, 3.3, 136.6)]
            back = [(5.6, 3.3, 136.6), (4.8, 6.0, 136.9), (2.6, 7.7, 136.8), (0, 8.2, 136.8)]
        front, back = [np.array(q, float) for q in (front, back)]
        y = lambda q: np.c_[q[:, 0], np.where(q[:, 1] == 0, F.front(q[:, 0], q[:, 2]), q[:, 1]), q[:, 2]]
        nf, nb = curve(y(front), lin(NK)), curve(back, lin(NB - NF + NK))
        if st.open:                                                # 敞开的前襟：领口从门襟缝往上斜
            x = np.linspace(0, 1, NK + 1)
            nf[:, 0] = st.open + (nf[:, 0] - 0) * (1 - st.open / 7.0)
            nf = F.put(nf, off, 6)
        w = 0 if st.neck == "turtle" else st.neck_w
        E = np.concatenate([nf, nb[1:]])
        A = _perp(E, nrm(E))
        A[-1] = unit(A[-1] * [0, 1, 1])
        ln = np.ones(len(E))
        if not st.open:
            t = unit(E[1] - E[0])
            a0 = unit(np.cross(nrm(E[:1])[0], t))
            up = unit(np.array([0, a0[1], a0[2]]))
            A[0], ln[0] = up, 1 / max(a0 @ up, .35)                # 尖角处斜接，两条罗纹才一样宽
        neck = F.put(E - A * (w * ln)[:, None], off, 6)
        neck[-1, 0] = 0
        if not st.open:
            neck[0, 0] = 0
        self.neck_edge, self.neck_A = E, A
        # 袖窿的边和缝：前、后各 NR 段，从腋下到肩
        if wide:
            U = (14.3, 2.0, 119.2)
            ef = [U, (12.7, -3.0, 120.8), (11.5, -4.6, 123.8), (11.15, -4.2, 127.6), (11.55, -2.2, 131.2), (12.3, 2.0, 134.6)]
            eb = [U, (13.0, 6.6, 120.8), (12.0, 8.0, 123.8), (11.7, 7.8, 127.6), (11.95, 5.8, 131.2), (12.3, 2.0, 134.6)]
        else:
            U = (14.7, 2.0, 120.0)
            ef = [U, (12.9, -2.6, 122.8), (12.15, -3.6, 127.0), (12.5, -2.0, 131.3), (13.4, 2.0, 133.6)]
            eb = [U, (13.1, 6.0, 122.8), (12.5, 7.4, 127.0), (12.9, 6.0, 131.3), (13.4, 2.0, 133.6)]
        if wide:
            ef, eb = [[(x + st.wide * float(step(119.5, 124, z)), y_, z) for x, y_, z in q] for q in (ef, eb)]
        ef, eb = curve(ef, lin(NR)), curve(eb, lin(NR))
        ef[0] = eb[0] = F.put([U], off, 12)[0]
        L = np.concatenate([ef, eb[-2:0:-1]])                       # 一整圈
        n = nrm(L)
        T = unit(np.roll(L, -1, 0) - np.roll(L, 1, 0))
        Aa = unit(np.cross(T, n))                                   # 朝手臂
        for _ in range(4):
            Aa = unit(np.roll(Aa, 1, 0) + 2 * Aa + np.roll(Aa, -1, 0))
        Aa = unit(Aa - n * (Aa * n).sum(1, keepdims=True))
        hole = F.put(L - Aa * st.arm_w, off, 6) if wide else L
        self.arm_edge, self.arm_A = L, Aa
        hf, hb = hole[:NR + 1], np.concatenate([hole[:1], hole[:NR - 1:-1]])
        # 下半圈
        P, cnt = [], 0

        def add(q):
            nonlocal cnt
            q = np.asarray(q, float).reshape(-1, 3)
            P.append(q)
            cnt += len(q)
            return np.arange(cnt - len(q), cnt)
        fine = np.linspace(0, np.pi, 400)
        q = b.torso_at(fine, 1.17, .013) * 100
        Lq = arclen(q)
        mid = np.interp(np.pi / 2, fine, Lq)
        a0 = np.interp(st.open, q[:200, 0], Lq[:200]) if st.open else 0.
        self.th = th = np.interp(np.concatenate([np.linspace(a0, mid, NF + 1), np.linspace(mid, Lq[-1], NB + 1)[1:]]), Lq, fine)
        z0 = min(hole[0, 2], neck[0, 2] - 6.)
        k = step(NF * .9, 0, np.arange(NF + 1))
        zb = np.concatenate([hole[0, 2] + (z0 - hole[0, 2]) * k, hole[0, 2] + (120.6 - hole[0, 2]) * step(0, NB, np.arange(1, NB + 1))])
        rise = np.array([0, .4, 1.1, 2.0, 3.2, 4.8] if st.rib else [0, 1.4, 3.0, 4.8])
        more = max(int(round((zb.mean() - zs - 4.8) / 1.75 * st.dense)), 4)
        rows = [zs + r for r in rise] + [None] * more
        low = []
        for i, z in enumerate(rows):
            z = np.full(len(th), z) if z is not None else (zs + rise[-1]) + (zb - zs - rise[-1]) * (i - len(rise) + 1) / more
            q = self.wrap(th, z)
            if z is not None and i == len(rows) - 1:
                q[NF] = hole[0]
            low.append(add(q))
        self.low = low = np.array(low)
        J = len(low) - 1
        Q = np.concatenate(P)
        N_, S_ = neck[NK], hole[NR]
        t = lin(NF - NK)[1:-1, None]
        mids = F.put(S_ + (N_ - S_) * t + [0, 0, .4] * np.sin(np.pi * t), off)
        sh = np.concatenate([S_[None], mids, N_[None]])
        c0, c1 = Q[low[J][0]], Q[low[J][-1]]
        cf = curve([c0, (c0 + neck[0]) / 2, neck[0]], lin(NR))
        cb = curve([c1, (0, 11, 125), (0, 11, 130), neck[-1]], lin(NR))
        cb[:, 0] = 0
        if not st.open:
            cf[:, 0] = 0

        def coons(bot, tp, lf, rt):
            t, u = lin(len(lf) - 1)[:, None, None], lin(len(bot) - 1)[None, :, None]
            return (1 - t) * bot[None] + t * tp[None] + (1 - u) * lf[:, None] + u * rt[:, None] - (
                (1 - t) * ((1 - u) * bot[0] + u * bot[-1]) + t * ((1 - u) * tp[0] + u * tp[-1]))
        gf = coons(Q[low[J][:NF + 1]], np.concatenate([neck[:NK + 1], sh[::-1][1:]]), cf, hf)
        gb = coons(Q[low[J][NF:]], np.concatenate([sh, neck[NK + 1:]]), hb, cb)
        FU, BU = np.zeros((NR + 1, NF + 1), int), np.zeros((NR + 1, NB + 1), int)
        FU[0], BU[0] = low[J][:NF + 1], low[J][NF:]
        for j in range(1, NR + 1):
            FU[j] = add(gf[j])
        m = NF - NK
        for j in range(1, NR):
            BU[j] = add(gb[j])
        BU[NR][:m + 1] = FU[NR][NK:][::-1]
        BU[NR][m + 1:] = add(gb[NR][m + 1:])
        self.FU, self.BU, self.m = FU, BU, m
        self.loop = np.concatenate([[low[J][NF]], FU[1:NR, NF], [FU[NR, NF]], BU[1:NR, 0][::-1]])
        self.neck = np.concatenate([FU[NR][:NK + 1], BU[NR][m + 1:]])
        Q = np.concatenate(P)
        fc = S._quads(low) + S._quads(FU) + S._quads(BU)
        fix = np.zeros(len(Q), bool)
        for g in (low[:len(rise)], self.loop, FU[NR], BU[NR]):
            fix[np.ravel(g)] = True
        cen, edge = np.concatenate([low[:, -1], BU[:, -1]]), np.concatenate([low[:, 0], FU[:, 0]])
        fix[edge] = True                                            # 前中不钉住，会被旁边的点往上带，翻到 V 领尖外面去
        if not st.open:
            cen = np.concatenate([cen, edge])
        self.mid = np.unique(cen)
        e = np.array([(f[i], f[(i + 1) % 4]) for f in fc for i in range(4)])
        e = np.concatenate([e, e[:, ::-1]])
        deg = np.bincount(e[:, 0], minlength=len(Q))[:, None]
        for it in range(48):
            g = np.zeros_like(Q)
            np.add.at(g, e[:, 0], Q[e[:, 1]])
            g /= deg
            g[self.mid, 0] = 0
            Q = np.where(fix[:, None], Q, (Q + g) / 2)
            if it % 6 == 5:
                Q[~fix] = self.settle(Q[~fix])
                Q[self.mid, 0] = 0
        self.fc, self.rings = fc, None
        if not wide:
            Q = self.arm(Q)
        self.Q = Q

    def settle(self, q):
        """贴回松量面；低处按截面放，高处按距离场。"""
        hi = q[:, 2] > 111
        q = q.copy()
        q[hi] = self.F.put(q[hi], self.off, 4)
        return q

    def wrap(self, th, z, extra=0.):
        """方位角 th、高度 z 处离身体 off 的点。"""
        z = np.broadcast_to(np.asarray(z, float), th.shape).astype(float)
        o = self.off.ring(np.cos(th), z) + extra
        lo = self.b.torso_at(th, z * .01, o * .01) * 100
        k = step(107, 112, z)[:, None]
        if k.max() > 0:
            hi = self.F.put(lo, self.off, 6, (1, 1, 0))
            lo = lo * (1 - k) + hi * k
        return lo

    def arm(self, Q):
        """袖子：从袖窿一圈圈过渡到垂直手臂的圈，做法和衬衫一样。"""
        st, b, F = self.st, self.b, self.F
        M, A = 2 * self.NR, Q[self.loop]
        cy, cz = 1.95, 127.6
        a0 = np.unwrap(np.arctan2(-(A[:, 1] - cy), -(A[:, 2] - cz)))
        a1 = np.arange(M) * 2 * np.pi / M
        end = st.cuff_end - st.cuff
        k = max(int(round(17 * st.dense)), 10)
        X = np.concatenate([np.linspace(19.0, end - 3.4, k), end - np.array([2.3, 1.3, .5, 0])])
        pre, lim, rings, n = 5, b.arm[:, 0], [self.loop], len(Q)
        P = [Q]
        for i in range(1, pre + len(X)):
            t = min(i / pre, 1.)
            x = A[:, 0] + (X[0] - A[:, 0]) * t if i < pre else np.full(M, X[i - pre])
            a = a0 + (a1 - a0) * step(0, 1.2, t)
            rz, ry, z0, y0 = np.moveaxis(b._a(np.clip(x, lim.min(), lim.max())), -1, 0)
            r = np.hypot(ry * np.sin(a), rz * np.cos(a)) + 1.
            q = np.stack([x, y0 - r * np.sin(a), z0 - r * np.cos(a)], -1)
            if i < pre:
                q = F.put(q, self.off, 10, (.3, 1, 1))
            else:                                                   # 袖口的位置可调，松量表跟着袖口缝走
                s = x + (49.2 - end) * step(28, end, x)
                o = SLEEVE(s) * st.sleeve
                q = F.put(q, o, 10, (0, 1, 1))
            P.append(q)
            rings.append(np.arange(n, n + M))
            n += M
        self.rings = np.array(rings)
        return np.concatenate(P)


# ---- 整件 ----------------------------------------------------------------------------------------------
class Net:
    """攒零件：每片自己带一份顶点，接缝两侧位置完全一样。"""

    def __init__(self):
        self.v, self.f, self.q, self.isl, self.thin, self.w, self.n = [], [], [], [], [], [], 0

    def add(self, v, f, q, isl, side=1, thin=1., w=None):
        """side=-1 时按左半边给的，翻到右边去。q 是纸样坐标。"""
        v = np.asarray(v, float).reshape(-1, 3)
        self.v.append(v * [side, 1, 1])
        self.f += [[int(i) + self.n for i in (c if side > 0 else c[::-1])] for c in f]
        self.q.append(np.asarray(q, float).reshape(-1, 2)), self.isl.append(isl)
        self.thin.append(np.broadcast_to(np.asarray(thin, float), len(v)).copy()), self.w.append(w)
        self.n += len(v)

    def grid(self, G, q, isl, side=1, out=None, thin=1., wrap=False, keep=None):
        """G (m,n,3)。out 是第一行上大致朝外的方向，用来定面的朝向。wrap 把第一行接到最后一行。"""
        m, n, _ = G.shape
        I = np.arange(m * n).reshape(m, n)
        f = [[I[i, j], I[(i + 1) % m, j], I[(i + 1) % m, j + 1], I[i, j + 1]] for i in range(m if wrap else m - 1) for j in range(n - 1)]
        P = G.reshape(-1, 3)
        a = f[(len(f) // (2 * (n - 1))) * (n - 1) + 1]
        c = np.cross(P[a[1]] - P[a[0]], P[a[3]] - P[a[0]])
        if c @ out[a[0] // n] < 0:
            f = [k[::-1] for k in f]
        self.add(P, f, q, isl, side, thin)


def _flat(V, F, init, spine=()):
    """展平；没有中线可钉的，转到中间竖直。"""
    ids, inv = np.unique(np.array(F), return_inverse=True)
    at = {int(k): i for i, k in enumerate(ids)}
    sp = [at[int(i)] for i in spine if int(i) in at]
    return ids, CD.flatten(V[ids], inv.reshape(-1, 4).tolist(), init[ids], sp)


class Make:
    """一件针织衫的全部零件、纸样和排版。build 和 mats 都从它这里取。"""

    def __init__(self, st):
        self.st, self.b = st, B.Body()
        self.h = h = Half(self.b, st)
        self.net, self.info = Net(), {}
        Q = h.Q
        faces = list(h.fc) + ([q[::-1] for q in S._quads(h.rings, True)] if h.rings is not None else [])
        self.faces = faces
        self.nrm = S.normals(Q, faces)
        self.nrm[h.mid, 0] = 0
        self.nrm = unit(self.nrm)
        self._patterns()
        self.V = {s: Q + self.nrm * self._relief(s)[:, None] for s in (1, -1)}
        a = (self.V[1][h.mid] + self.V[-1][h.mid]) / 2                # 中线两边要陷得一样深才焊得上
        for s in (1, -1):
            self.V[s][h.mid] = a * [0, 1, 1]
        for s in (1, -1):
            self._body(s), self._neck(s), self._hem(s)
            if h.rings is None:
                self._arm(s)
            else:
                self._sleeve(s)
        if st.open:
            for s in (1, -1):
                self._lining(s)
        self._extras()
        self._pack()

    # -- 纸样
    def _patterns(self):
        h, st = self.h, self.st
        low, NF = h.low, h.NF
        cum = lambda G: np.concatenate([np.zeros((len(G), 1)), np.cumsum(np.linalg.norm(np.diff(h.Q[G], axis=1), axis=-1), 1)], 1)
        self.q, self.ids, self.fs = {}, {}, {}
        for k, grids in (("front", (low[:, :NF + 1], h.FU)), ("back", (low[:, NF:], h.BU))):
            init = np.zeros((len(h.Q), 2))
            F = []
            for G in grids:
                u = cum(G)
                u = u + st.open if k == "front" else u[:, -1:] - u
                init[G] = np.stack([u, h.Q[G][..., 2]], -1)
                F += S._quads(G)
            spine = () if k == "front" and st.open else (grids[0][:, 0] if k == "front" else grids[0][:, -1])
            if k == "front" and not st.open:
                spine = np.concatenate([spine, h.FU[:, 0]])
            elif k == "back":
                spine = np.concatenate([spine, h.BU[:, -1]])
            if k == "back":
                F = [f[::-1] for f in F]                             # 后片从后中往侧缝量，朝向反一下才不会翻个儿
            ids, U = _flat(h.Q, F, init, spine)
            q = np.full((len(h.Q), 2), np.nan)
            q[ids] = U
            if k == "front" and st.open:                             # 门襟边下段摆竖直
                a, c = q[low[0, 0]], q[low[-1, 0]]
                t = np.arctan2(c[0] - a[0], c[1] - a[1])
                R = np.array([[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]])
                q = (q - a) @ R + [st.open, 0]
            q[:, 1] += h.Q[low[0]][:, 2].mean() - np.nanmean(q[low[0][:NF + 1] if k == "front" else low[0][NF:]][:, 1])   # 纵坐标就是高度
            self.q[k], self.ids[k], self.fs[k] = q, ids, [f if k == "front" else f[::-1] for f in F]
        self.map = {}
        for k, y in (("front", "f"), ("back", "b")):
            i = self.ids[k]
            xz, q = h.Q[i][:, [0, 2]], self.q[k][i]
            s = 1 if k == "front" else -1                            # 后片从外面看，她的左边在左
            self.map[y] = S._lookup(np.concatenate([xz, xz * [-1, 1]]), np.concatenate([q * [s, 1], q * [-s, 1]]))
        if h.rings is not None:
            g = h.rings
            G = np.concatenate([g, g[:, :1]], 1)
            P = h.Q[G]
            k, n = G.shape
            rr = np.linalg.norm(np.diff(P, axis=1), axis=-1).sum(1).mean()
            I = np.arange(k * n).reshape(k, n)
            sf = [q[::-1] for q in S._quads(I)]
            q = S.flatten(P.reshape(-1, 3), sf, np.stack([P[..., 0], np.repeat(np.linspace(0, rr, n)[None], k, 0)], -1).reshape(-1, 2))
            d = q[I[-1]].mean(0) - q[I[6]].mean(0)
            t = np.arctan2(d[1], d[0])
            self.sq = (q - q[0]) @ np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]])
            self.sG, self.sf = G, sf
            al = np.arange(n) * 360 / (n - 1)
            e = self.st.cuff_end - self.st.cuff
            self.sx = P[..., 0] + (51 - e) * step(28, e, P[..., 0])        # 折痕表按衬衫的袖口缝 51 写，挪过去
            self.map["s"] = S._lookup(np.stack([self.sx, np.repeat(al[None], k, 0)], -1).reshape(-1, 2), self.sq)
            self.info["ang"] = np.repeat(al[None], k, 0)

    def folds(self, at):
        """[(折痕, 纸样上的多边形)]。at: f、b、s。"""
        zs, out = self.h.zs, []
        if at == "s":
            for d in S.FOLDS:
                if d.at == "s":
                    out.append((replace(d, soft=d.soft + .10, line=d.line * .6), S.rounded(d.pts, self.map["s"])))
            return out
        for d in FOLDS:
            if d.at.lower() != at or (d.at in "FB" and not self.st.rib and min(p[1] for p in d.pts) < .2):
                continue
            p = np.array(d.pts, float)
            if d.at in "FB":
                p[:, 1] += zs
            if self.st.open and at == "f":
                if np.abs(p[:, 0]).min() < self.st.open:
                    continue
            out.append((d, p))
        return out

    def straight(self, k):
        """竖纹的横坐标。按纸样走，胸口往上的竖纹会跟着肩往里歪；正面那一片改成照着 x 走，从前面看才是直的。"""
        i = self.ids[k]
        x, u = np.abs(self.h.Q[i, 0]), self.q[k][i][:, 0]
        near = np.abs(self.h.Q[i, 2] - 116) < 2.5
        o = np.argsort(x[near])
        g = np.polyfit(x[near][o], u[near][o] - x[near][o], 3, w=1 + 8. * (x[near][o] < 9))
        t = step(6.5, 11.5, x)
        return (x + np.polyval(g, x)) * (1 - t) + u * t

    def _relief(self, side):
        """每个点离底形多高：下摆上头的鼓包、折痕。缝上不动。"""
        h, st, Q = self.h, self.st, self.h.Q
        x, z = Q[:, 0] * side, Q[:, 2]
        out = np.zeros(len(Q))
        r = z - h.zs
        th = np.degrees(np.arctan2(Q[:, 0] * side, -Q[:, 1]))
        wob = 1 + .22 * np.sin(np.radians(th * 3 + 40)) + .16 * np.sin(np.radians(th * 7 + 200))
        low = np.zeros(len(Q), bool)
        low[h.low.ravel()] = True
        out += low * st.puff * wob * np.interp(r, [0, .4, 1.1, 2.0, 3.2, 4.8, 7.5, 10.5], [0, .52, .92, 1., .90, .60, .18, 0])
        for k in ("f", "b"):
            i = self.ids["front" if k == "f" else "back"]
            p = np.stack([x[i], z[i]], -1)
            g = np.zeros(len(i))
            for d, poly in self.folds(k):
                poly = S.rounded(poly)
                e = S.inside(p, poly)
                t = np.clip((p - poly[0]) @ S.axis(poly), 0, 1)
                g += d.h * (1 - .45 * t) * (.50 * np.exp(-((e + .7) / .7) ** 2) - step(-.35, 1.0, e))
            out[i] = np.where(np.isin(i, h.low[:, h.NF]), 0, 0) + out[i] + g * st.fold * np.where(np.isin(i, h.low[:, h.NF]), .5, 1.)
        if h.rings is not None:
            q, g = self.sq, np.zeros(len(self.sq))
            for d, poly in self.folds("s"):
                e = S.inside(q, poly)
                t = np.clip((q - poly[0]) @ S.axis(poly), 0, 1)
                g += d.h * (1 - .45 * t) * (.55 * np.exp(-((e + .6) / .6) ** 2) - step(-.3, 1.0, e))
            c = np.zeros(len(Q))
            np.add.at(out, self.sG.ravel(), g * st.fold * .8), np.add.at(c, self.sG.ravel(), 1)
            on = self.sG[1:].ravel()
            out[on] /= np.maximum(c[on], 1)
        for _ in range(2):
            out = CD.links(self.faces, len(Q)) @ out * .5 + out * .5          # 抹一遍，明暗交界才不打锯齿
        still = np.concatenate([h.loop, h.neck, h.low[0], h.FU[h.NR]] + ([h.rings[-1]] if h.rings is not None else []))
        out[still] = 0
        return out

    # -- 大身
    def _body(self, s):
        for k in ("front", "back"):
            i = self.ids[k]
            at = np.full(len(self.h.Q), -1)
            at[i] = np.arange(len(i))
            u = self.q[k][i] * [s if k == "front" else -s, 1]
            P, lp = self.V[s][i], self.h.Q[self.h.loop]                 # 腋下折进去的那几厘米墨线收细
            ink = np.ones(len(P)) if self.h.rings is not None else .1 + .9 * step(1.2, 3.5, cKDTree(lp[lp[:, 2] < 121.5]).query(self.h.Q[i])[0])
            self.net.add(P, [[at[a] for a in f] for f in self.fs[k]], u, k, s, ink)

    def _band(self, seam, edge, A, w, isl, s, wrap=False, cap=(), n=None):
        """一圈罗纹：从缝 seam 到边 edge，再翻到里面去。只在布面上走，边外沿倒圆。"""
        st, F, off = self.st, self.h.F, self.h.off
        r, th = st.raise_, st.thick
        mitre = 0. if wrap or st.open else np.linalg.norm(edge[0] - seam[0]) / w      # 尖角斜接的那条边比罗纹宽
        t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.concatenate([edge, edge[:1]]) if wrap else edge, axis=0), axis=1))])
        if w > 1:
            prof = ((0, 0), (.22 / w, r), (.55, r + .03), (1 - .20 / w, r), (1, -.02), (1 - .14 / w, -th), (0, -th), (-.9 / w, -th))
        else:
            prof = ((0, 0), (.3, r), (1 - .16 / w, r), (1, -.02), (1 - .14 / w, -th), (-.9 / w, -th))
        N0 = unit(F.at(edge)[1]) if n is None else n
        G, y, last = [], [], None
        for i, (c, o) in enumerate(prof):
            p = seam + (edge - seam) * c
            if i and n is None:
                p = F.put(p, off, 4)
            p = p + N0 * o if i else seam
            y.append(0 if last is None else np.linalg.norm(p - last, axis=1).mean())
            last = p
            G.append(p)
        y = np.cumsum(y)
        G = np.stack(G, 1)
        if wrap:
            G = np.concatenate([G, G[:1]])
        u = np.broadcast_to(t[:, None], G.shape[:2])
        q = np.stack([u, np.broadcast_to(-y[None], G.shape[:2])], -1)
        if mitre > 1.02:                                             # 纸样上斜切，罗纹的棱才一直垂直于边
            q[0, :, 0] -= (np.array([c for c, _ in prof]) - 1).clip(None, 0) * -w * np.sqrt(mitre ** 2 - 1)
        flat = np.arange(len(prof)) < len(prof) - (3 if w > 1 else 2)
        self.info[isl] = dict(y=y, w=y[3 if w <= 1 else 4], len=t[-1])
        if st.neck == "v" and mitre:
            self.info[isl]["tip"] = q[0, :5 if w > 1 else 4]
        ink = np.where(np.broadcast_to(flat, G.shape[:2]), 1., 0.)
        if wrap:                                                     # 腋下那一段折在一起，墨线会从褶里露出一截黑茬
            ink = ink * (.1 + .9 * step(120.5, 123.5, G[:, 4 if w > 1 else 3, 2]))[:, None]
        self.net.grid(G, q, isl, s, np.concatenate([N0, N0[:1]]) if wrap else N0, ink.ravel())
        return G, q

    def _neck(self, s):
        h, st = self.h, self.st
        seam = self.V[s][h.neck]
        if st.neck == "turtle":
            return self._turtle(s, seam)
        edge, A = h.neck_edge, h.neck_A
        if st.open:                                                  # 门襟连着领口一条到底
            z = [st.hem, st.hem + .25 * st.rib, st.hem + .6 * st.rib, h.zs - .2] if st.rib else [st.hem]
            low = np.concatenate([self._hem_at(np.array([h.th[0]]), zz, -.03 if zz == st.hem else 0.) for zz in z])
            body = np.concatenate([self.V[s][h.low[:, 0]], self.V[s][h.FU[1:h.NR, 0]]])
            P = np.concatenate([low, body])
            n = np.concatenate([self._out(low), unit(h.F.at(body)[1])])
            T = np.gradient(np.concatenate([P, seam[:1]]), axis=0)[:-1]
            a = unit(np.cross(n, unit(T)))
            k = step(0, 1, np.clip((P[:, 2] - (seam[0, 2] - 6)) / 6, 0, 1))[:, None]
            a = unit(a * (1 - k) + unit(edge[0] - seam[0]) * k)
            nn = np.concatenate([n, unit(h.F.at(edge)[1])])
            seam, edge = np.concatenate([P, seam]), np.concatenate([P + a * st.neck_w, edge])
            G, q = self._band(seam, edge, None, st.neck_w, "neck", s, n=nn)
            # 底端封口
            c = G[0]
            self.net.add(np.concatenate([c[1:7]]), [[0, 1, 4, 5], [1, 2, 3, 4]] if s > 0 else [[0, 1, 4, 5], [1, 2, 3, 4]], q[0][1:7] - [.3, 0], "neck", s)
            return
        self._band(seam, edge, A, st.neck_w, "neck", s)

    def _turtle(self, s, seam):
        """高领：贴着脖子上去，翻下来一层。前面低、后面高，下巴低头时不顶。"""
        h, b = self.h, self.b
        c = np.array([0, b._n(136.)[2]])
        th = np.arctan2(seam[:, 0], -(seam[:, 1] - c[1]))
        th[0], th[-1] = 0, np.pi
        bk = (1 - np.cos(th)) / 2
        base = ((136.6, .50, .5), (138.8, .52, .9))                    # 领座：从缝上去，藏进翻下来的那层里
        roll = ((136.2, .22, .5), (138.4, .30, .8), (140.4, .42, 1), (140.9, .62, 1), (140.6, .86, 1), (139.4, 1.0, 1), (137.7, 1.02, 1), (136.9, .98, 1), (136.75, .84, 1), (137.6, .66, 1))
        u = arclen(b.neck_at(th, 1.38, .008) * 100)
        out = np.stack([np.sin(th), -np.cos(th), 0 * th], -1)
        at = 0
        for prof, G, face, thin in ((base, [seam], out, 1.), (roll, [], -out, np.array([0, 0, 1, 1, 1, 1, 1, 1, 0, 0.]))):
            for z, o, k in prof:
                G.append(b.neck_at(th, (z + (bk * 1.5 - .4) * k) * .01, o * .01) * 100)
                G[-1][[0, -1], 0] = 0
            y = at + np.cumsum([0] + [np.linalg.norm(d - a, axis=1).mean() for a, d in zip(G, G[1:])])
            at = y[-1] + .2
            G = np.stack(G, 1)
            q = np.stack(np.broadcast_arrays(u[:, None], -y[None]), -1)
            self.net.grid(G, q, "neck", s, face, np.broadcast_to(thin, G.shape[:2]).ravel())
        self.info["neck"] = dict(y=y, w=y[8], len=u[-1])

    def _out(self, p):
        q = self.b._t(np.clip(p[:, 2], 78, 136))
        return unit(np.stack([p[:, 0] / q[:, 0] ** 2, (p[:, 1] - q[:, 3]) / q[:, 1] ** 2, 0 * p[:, 0]], -1))

    def _hem_at(self, th, z, o=0.):
        """下摆罗纹上的点：比缝口略微张开，马甲前面两个尖往下探。"""
        st, zs = self.st, self.h.zs
        t = np.clip((zs - z) / max(zs - st.hem, .1), 0, 1)
        P = self.h.wrap(th, np.full(len(th), zs), .22 * t + o)
        if st.hang:
            P[:, :2] += (self.h.wrap(th, np.full(len(th), z), o) - self.h.wrap(th, np.full(len(th), zs), o))[:, :2]
        else:
            P[:, :2] += (self.b.torso_at(th, z * .01, 0) - self.b.torso_at(th, zs * .01, 0))[:, :2] * 100
        P[:, 2] = z - self._point(th) * t
        return P

    def _point(self, th):
        a = np.degrees(th)
        return self.st.point * np.interp(a, [0, 5, 16, 50, 90, 180], [-.05, .25, 1, .25, -.10, .05])

    def _hem(self, s):
        h, st = self.h, self.st
        r, tk, H = st.raise_, st.thick, h.zs - st.hem
        seam = self.V[s][h.low[0]]
        rows = [(.2, r), (H * .5, r + .02), (H - .22, r), (H, -.03), (H - .12, -tk), (H * .4, -tk), (-1.4, -tk - .1)] if st.rib else \
               [(H - .18, .02), (H, -.06), (H - .12, -tk), (-1.6, -tk)]
        G, y = [seam], [0]
        for dz, o in rows:
            G.append(self._hem_at(h.th, h.zs - dz, o))
            G[-1][-1, 0] = 0
            if not st.open:
                G[-1][0, 0] = 0
        for a, d in zip(G, G[1:]):
            y.append(np.linalg.norm(d - a, axis=1).mean())
        y, G = np.cumsum(y), np.stack(G, 1)
        u = arclen(G[:, 1])
        q = np.stack(np.broadcast_arrays(u[:, None], -y[None]), -1)
        self.info["hem"] = dict(y=y, w=y[4 if st.rib else 2], len=u[-1])
        flat = np.arange(G.shape[1]) < (6 if st.rib else 3)
        self.net.grid(G, q, "hem", s, self._out(seam), np.where(np.broadcast_to(flat, G.shape[:2]).ravel(), 1., 0.))

    def _arm(self, s):
        h = self.h
        self._band(self.V[s][h.loop], h.arm_edge, h.arm_A, self.st.arm_w, "arm", s, wrap=True)

    def _sleeve(self, s):
        h, st = self.h, self.st
        self.net.add(self.V[s][self.sG].reshape(-1, 3), self.sf, self.sq, "sleeve", s)
        # 袖口罗纹
        g = self.V[s][h.rings[-1]]
        a = np.arange(len(g)) * 2 * np.pi / len(g)
        r, tk, L, e = st.raise_, st.thick, st.cuff, st.cuff_end
        k = .10 + .22 * st.sleeve
        rows = ((e - L + .2, .45 * k + r + .1), (e - L * .5, k + r - .05), (e - .22, k + r), (e, k - .03), (e - .12, k - tk), (e - 2.2, k - tk), (e - 3.8, k - tk - .1))
        G, y = [g], [0]
        for x, o in rows:
            cy, cz, ry, rz = S.cuff_ring(np.clip((x - 51) / 5.6, -.6, .7))
            G.append(np.stack([np.full(len(a), x), cy - (ry - .12 + o) * np.sin(a), cz - (rz - .12 + o) * np.cos(a)], -1))
        for p, d in zip(G, G[1:]):
            y.append(np.linalg.norm(d - p, axis=1).mean())
        y, G = np.cumsum(y), np.stack(G, 1)
        G = np.concatenate([G, G[:1]])
        u = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G[:, 2], axis=0), axis=1))])
        q = np.stack(np.broadcast_arrays(u[:, None], -y[None]), -1)
        aa = np.append(a, 2 * np.pi)
        self.info["cuff"] = dict(y=y, w=y[4], len=u[-1])
        flat = np.arange(G.shape[1]) < 6
        self.net.grid(G, q, "cuff", s, np.stack([0 * aa, -np.sin(aa), -np.cos(aa)], -1), np.where(np.broadcast_to(flat, G.shape[:2]).ravel(), 1., 0.))

    def _lining(self, s):
        """敞开穿的那件要有里子：疏一半的网，往里收一层厚度。"""
        h = self.h
        d = self.st.thick + .10
        sink = np.maximum(0, -self._relief(s))
        sink[h.mid] = np.maximum(sink, -self._relief(-s))[h.mid]
        V = self.V[s] - self.nrm * (d + sink)[:, None]
        V[h.mid, 0] = 0
        for G, isl in ((h.low[:, :h.NF + 1], "front"), (h.FU, "front"), (h.low[:, h.NF:], "back"), (h.BU, "back")):
            ii = sorted({*range(0, len(G), 2), len(G) - 1})
            jj = sorted({*range(0, G.shape[1], 2), G.shape[1] - 1})
            g = G[np.ix_(ii, jj)]
            f = [q[::-1] for q in S._quads(np.arange(g.size).reshape(g.shape))]
            u = arclen(V[g[0]])
            q = np.stack(np.broadcast_arrays(u[None] % 3.9, (V[g][..., 2] % 3.9)), -1)
            self.net.add(V[g], f, np.clip(q, .1, 3.8), "in", s, 0.)

    # -- 贴袋、扣子、校徽
    def surf(self, s):
        i = self.ids["front"]
        at = np.full(len(self.h.Q), -1)
        at[i] = np.arange(len(i))
        f = [[at[a] for a in q] for q in self.fs["front"]]
        W, self.names = self.weigh(self.V[s][i])
        return S.Surf(self.q["front"][i], f, self.V[s][i], W)

    def _extras(self):
        st = self.st
        if not (st.pockets or st.buttons or st.badge):
            return
        for s in (1, -1):
            sf = None
            for n, (x, z, w, hh, col) in enumerate(st.pockets):
                if not st.open and s != np.sign(x):
                    continue
                sf = sf or self.surf(s)
                xs = np.array([-.5, -.475, -.42, -.2, 0, .2, .42, .475, .5]) * w
                ys = ((0, -.02), (.14, .15), (.4, .22), (1.7, .20), (hh * .5, .22), (hh - .5, .20), (hh - .14, .14), (hh, -.02))
                c = self.map["f"]([[abs(x), z]])[0]
                q = np.array([[(a * (1 - .04 * (y / hh) ** 6), -y) for a in xs] for y, _ in ys])
                P, N, W = sf.at((c + q).reshape(-1, 2))
                H = np.repeat(np.array([o for _, o in ys])[:, None], len(xs), 1)
                H[:, [0, -1]] = -.02
                G = (P + N * H.reshape(-1, 1)).reshape(*H.shape, 3)
                self.net.grid(G, q, f"pocket{n}", s, np.array([0, -1, 0.]) * np.ones((len(ys), 1)))
            if s > 0 and st.badge:
                sf = sf or self.surf(s)
                v, f, u = S._badge()
                p, n, _ = sf.at(self.map["f"]([st.badge]))
                self.net.add(S._frame(p[0] + n[0] * .02, n[0], np.array([0, 0, 1.]))(v * [.8, .8, .7]), f, u, "badge")
            if s > 0:
                for z in st.buttons:
                    v, f, u = S._button(12, .62)
                    c = self.map["f"]([[.02, z - (self._point(np.zeros(1))[0] * 0)]])[0] * [0, 1] + [.02, 0]
                    p, n, _ = (sf := sf or self.surf(s)).at([c])
                    p[0, 0], n[0] = 0, unit(n[0] * [0, 1, 1])
                    self.net.add(S._frame(p[0] + n[0] * .03, n[0], np.array([0, 0, 1.]))(v * [1, 1, 1.3]), f, u, "button")

    # -- 权重
    def weigh(self, v):
        sh = _under()
        p = v.copy()
        d, i = cKDTree(sh.base).query(p, 8)
        w = 1 / np.maximum(d, .2) ** 2
        W = np.einsum("nk,nkb->nb", w / w.sum(1, keepdims=True), sh.w[i])
        names = list(sh.names)
        up = step(134.8, 139.0, v[:, 2])[:, None] * (np.abs(v[:, :1]) < 7)
        if self.st.neck == "turtle":
            e = np.zeros(len(names))
            e[names.index("Neck")] = 1
            W = W * (1 - up) + e * up
        return W, names

    # -- 排版
    def _pack(self):
        st, net = self.st, self.net
        box = {}
        for k, q in zip(net.isl, net.q):
            lo, hi = q.min(0), q.max(0)
            a = box.setdefault(k, [lo, hi])
            a[0], a[1] = np.minimum(a[0], lo), np.maximum(a[1], hi)
        if "in" in box:
            box["in"] = [np.zeros(2), np.full(2, 3.9)]
        order = sorted(box, key=lambda k: -(box[k][1] - box[k][0])[1])
        for s in np.arange(44, 6, -.5) * st.tex / 2048:
            cells, x, y, row, ok = {}, 4, 4, 0, True
            free = []                                                # 每一行右边剩下的空当，矮条塞进去
            for k in order:
                w, h_ = [int(np.ceil((d + .24) * s)) for d in box[k][1] - box[k][0]]
                for r in free:
                    if r[2] - r[0] >= w + 4 and r[3] - r[1] >= h_ + 4:
                        px, py = r[0], r[1]
                        r[1] += h_ + 6
                        break
                else:
                    if y + h_ + 4 > st.tex or w + 8 > st.tex:
                        ok = False
                        break
                    px, py = 4, y
                    free.append([4 + w + 6, y, st.tex, y + h_ + 4])
                    y += h_ + 6
                cells[k] = S.Cell(px, py, s, np.array(box[k]), size=st.tex)
            if ok:
                break
        self.cells = cells

    def part(self):
        net, st = self.net, self.st
        v = np.concatenate(net.v)
        uv = np.concatenate([self.cells[k].uv(q) for k, q in zip(net.isl, net.q)])
        W, names = self.weigh(v)
        o = 0
        for k, p in zip(net.isl, net.v):                             # 扣子、校徽是硬的
            if k in ("button", "badge"):
                W[o:o + len(p)] = W[o:o + len(p)].mean(0)
            o += len(p)
        on = W.max(0) > .004
        return Part("knit_vest" if st.kind == "vest" else "knit_top", v * .01, net.f, "knit", uv, .0011, st.ink,
                    bones={n: W[:, k] for k, n in enumerate(names) if on[k]}, thin=np.concatenate(net.thin))


@lru_cache(4)
def _make(st):
    return Make(st)


def build(b=None, st=None):
    return [_make(st or Style()).part()]


# ---- 贴图 ----------------------------------------------------------------------------------------------
bump = CD.bump
WALE, ROW = .44, .34


class Ink(S.Canvas):
    """一格画布，加上这件衣服的几种颜色。"""

    def __init__(self, cell, c):
        super().__init__(cell, c["main"])
        self.col, self.px = c, 1 / self.s

    def tone(self, k, m):
        self.lay(self.col[k], m)

    def edge(self, p, a=.8, w=.06, soft=.9, k=.55):
        """一道缝：缝线，两边软软地暗下去。"""
        self.line([p], self.col["soft"], soft, k, soft * .22), self.line([p], self.col["deep"], .2, k * .6, .05), self.line([p], self.col["line"], w, a)


def stitches(c, u, v, k=1.):
    """平针：一列列小 V，列间一道细沟。对比压得很低，远看是一块平色。"""
    x = np.abs(u / WALE - np.floor(u / WALE) - .5)
    y = v / ROW + x * 1.25
    y = np.abs(y - np.floor(y) - .5)
    c.tone("soft", k * (.36 * step(.33, .5, x) + .34 * step(.30, .48, y) * (1 - step(.36, .5, x))))
    c.tone("light", k * .30 * step(.26, .05, y) * step(.42, .28, x))


def ribs(c, u, v, p, k=1.):
    """单罗纹：一条条圆棱，中间是暗沟，沟的一侧压一线深色。"""
    x = u / p - np.floor(u / p) - .5
    g = step(.27, .42, np.abs(x))
    c.tone("soft", k * .75 * g), c.tone("deep", k * .55 * step(.40, .5, np.abs(x)))
    y = v / ROW + np.abs(x) * 1.4
    y = np.abs(y - np.floor(y) - .5)
    c.tone("soft", k * .30 * step(.34, .5, y) * (1 - g)), c.tone("light", k * .55 * np.exp(-((x + .08) / .11) ** 2))


CABLE, TURN = 1.32, 1.62                                               # 麻花半宽、一节多高


def cable(c, x, v, on=1.):
    """一条麻花：两股绳往外甩、往中间收，叠成一串 V。每股单独有轮廓、高光，和压在下面那头的影。"""
    a = np.abs(x)
    near = (a < CABLE + .75) * on
    # 两侧的反针沟
    gut = near * step(CABLE - .15, CABLE + .06, a) * step(CABLE + .62, CABLE + .42, a)
    y = np.abs(v / ROW * .8 - np.floor(v / ROW * .8) - .5)
    c.tone("soft", gut * .8), c.tone("deep", gut * .35 * step(.25, .5, y))
    c.tone("deep", near * .7 * bump(a - CABLE - .06, .04, .05)), c.tone("light", near * .8 * bump(a - CABLE - .60, .07, .05))
    inside = near * step(CABLE + .06, CABLE - .04, a)
    c.tone("soft", inside * .9), c.tone("deep", inside * .25)
    p0, p1 = np.array([-.12, -.22]), np.array([1.12, 2.02])
    d = p1 - p0
    L = np.hypot(*d)
    d = d / L
    for k in (2, 1, 0, -1, -2):                                            # 从上往下叠，下面一节压着上面一节
        y = v / TURN
        y = (y - np.floor(y) + k) * TURN
        t = ((a - p0[0]) * d[0] + (y - p0[1]) * d[1]) / L
        n = (a - p0[0]) * d[1] - (y - p0[1]) * d[0]                     # 正的在外侧下方
        w = .46 * np.clip(np.sin(np.pi * np.clip(t, 0, 1) ** .82), 0, 1) ** .62
        ok = inside * (t > 0) * (t < 1)
        m = ok * step(.035, -.035, np.abs(n) - w)
        for tone, q in (("main", 1.), ("light", .85 * step(.30, .0, np.abs(n + .13)) * step(.10, .35, t) * step(1, .75, t)), ("soft", .5 * step(.08, .42, n)),
                        ("soft", .8 * step(.34, .10, t)), ("deep", .35 * step(.20, .0, t)), ("soft", .45 * step(.78, 1., t))):
            c.tone(tone, m * q)
        s = t * L / .30 + np.abs(n) * 1.6                               # 股上的针脚
        c.tone("soft", m * .45 * step(.34, .5, np.abs(s - np.floor(s) - .5)))
        c.tone("line", ok * .85 * bump(np.abs(n) - w, .035 + .02 * step(.6, .1, t), .04))


def fabric(c, st, kind, back=False):
    """大身的针法。c.U 从中线量，c.V 是高度。"""
    u, v = c.U, c.V
    if kind == "cable":
        at = sorted({s * a for a in st.cables for s in (1, -1)})
        d = np.min([np.abs(u - a) for a in at], 0)
        free = step(CABLE + .5, CABLE + .8, d)
        stitches(c, u, v, .8 * free)
        x = np.abs(u)                                                  # 麻花之间的竖条：每四列一道反针
        x = x / (WALE * 4) + .5
        x = np.abs(x - np.floor(x) - .5)
        c.tone("soft", free * .7 * step(.41, .47, x)), c.tone("line", free * .35 * bump(x - .5, .02, .02))
        c.tone("light", free * .6 * bump(x - .36, .05, .05))
        for a in at:
            cable(c, u - a, v)
    elif kind == "rib":
        ribs(c, u, v, .62, .8)
    elif kind == "argyle":
        stitches(c, u, v, .7)
        w, h_ = 6.4, 9.0
        q = np.abs(((u / w) % 1) - .5) * 2 + np.abs(((v / h_) % 1) - .5) * 2
        c.lay(st.accent, step(1.02, .98, q) * .92)
        q2 = np.abs((((u / w) + .5) % 1) - .5) * 2 + np.abs((((v / h_) + .5) % 1) - .5) * 2
        c.lay(c.col["light"], .8 * bump(q2 - 1, .022, .02))
        stitches(c, u, v, .45)
    elif kind == "cloth":
        t = (u + v) / .22
        c.tone("soft", .16 * step(.2, .5, np.abs(t - np.floor(t) - .5)))
    else:
        stitches(c, u, v)


def _paint_body(mk, k):
    st, h = mk.st, mk.h
    c = Ink(mk.cells[k], tones(st))
    i = mk.ids[k]
    s0 = 1 if k == "front" else -1
    U = c.U
    c.U = np.where(U < 0, -1, 1) * c.field(np.concatenate([mk.q[k][i], mk.q[k][i] * [-1, 1]]), np.tile(mk.straight(k)[:, None], (2, 1)))[0]
    fabric(c, st, (st.back or st.stitch) if k == "back" else st.stitch, k == "back")
    c.U = U
    both = lambda q: (q * [s0, 1], q * [-s0, 1])
    at = lambda ids: both(mk.q[k][ids])
    # 两侧和下段慢慢暗一点，做出圆筒
    width = np.nanmax(mk.q[k][i][:, 0])
    c.tone("soft", .45 * step(width - 4.2, width - .4, np.abs(c.U)))
    for d, p in mk.folds("f" if k == "front" else "b"):
        p = S.rounded(p, mk.map["f" if k == "front" else "b"])
        p = along(np.concatenate([p, p[:1]]), np.linspace(0, 1, 161))[:-1]     # 点匀开，描线才量得准
        c.fold(p, d.tone * min(st.fold, 1), d.to, d.line * .6, d.soft, color=c.col["soft"], ink=c.col["deep"])
        c.fold(p, d.tone * .55 * min(st.fold, 1), .0, 0, d.soft + .05, color=c.col["deep"])
    c.tone("soft", .8 * step(h.zs + 1.1, h.zs + .2, c.V))
    c.tone("deep", .7 * step(h.zs + .35, h.zs, c.V))
    G = h.FU if k == "front" else h.BU
    fine = lambda p: along(p, np.linspace(0, 1, 90))
    rows = [h.low[:, h.NF]]                                            # 侧缝
    arm = np.concatenate([[h.low[-1, h.NF]], G[1:, h.NF if k == "front" else 0]])
    neck = G[h.NR][:h.NK + 1] if k == "front" else G[h.NR][h.m:]
    sho = G[h.NR][h.NK:] if k == "front" else G[h.NR][:h.m + 1]
    for q in at(rows[0]):
        c.line([fine(q)], c.col["soft"], .5, .5, .1), c.line([fine(q)], c.col["line"], .06, .5)
    for ids, soft, a in ((sho, .5, .55), (arm, 1.5, .85), (neck, 1.7, .85)):
        for q in at(ids):
            c.edge(fine(q), a, .07, soft, .6 if soft > 1 else .35)
    if st.open and k == "front":
        for q in at(np.concatenate([h.low[:, 0], h.FU[1:, 0]])):
            c.edge(fine(q), .85, .07, 1.0)
    if st.stitch == "cloth":
        _tailor(mk, c, k)
    n = 0
    for x, z, w, hh, _ in st.pockets:                                  # 贴袋落在大身上的影
        if k == "front":
            for s in ((1, -1) if st.open else (np.sign(x),)):
                q = mk.map["f"]([[abs(x), z]])[0]
                p = q + np.array([(-w / 2, 0), (w / 2, 0), (w / 2, -hh), (-w / 2, -hh)]) + [-.10, -.16]
                c.shape([p * [s, 1]], c.col["deep"], .8, .10)
    if st.badge and k == "front":
        q = mk.map["f"]([st.badge])[0]
        c.shape([q + np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)]) * 1.05 + [-.08, -.12]], c.col["deep"], .8, .08)
    return c


def _tailor(mk, c, k):
    """布马甲：前面叠襟、省道、挖袋；后面中缝和一条收腰带。"""
    st, f = mk.st, mk.map["f" if k == "front" else "b"]
    L = lambda pts: along(f(mesh.catmull(np.array(pts, float), 60)), np.linspace(0, 1, 60))
    if k == "front":
        e = L(((1.15, st.vee - .2), (1.15, 112), (1.15, 106), (1.0, mk.h.zs)))
        c.line([e + [.16, 0]], c.col["soft"], .7, .8, .10), c.line([e], c.col["line"], .09, .95), c.line([e - [.14, 0]], c.col["light"], .09, .7)
        c.line(S.dashes(e - [.42, 0], .22, .12), c.col["line"], .04, .5)
        for s in (1, -1):
            c.edge(L(((6.6 * s, 118.5), (6.2 * s, 112), (6.0 * s, 105.5), (6.2 * s, 101))), .55, .05, .5, .35)
            for x0, x1, z, d in ((4.0, 10.6, 107.2, .9),) + (((5.2, 9.6, 121.4, .5),) if s > 0 else ()):
                a, b = f([[x0 * s, z]])[0], f([[x1 * s, z + d]])[0]
                t = unit(b - a)
                n = np.array([-t[1], t[0]])
                n = n if n[1] > 0 else -n
                w = .95
                c.shape([np.array([a, b, b - n * w, a - n * w]) + [-.06, -.18]], c.col["deep"], .8, .08)
                c.shape([np.array([a, b, b - n * w, a - n * w])], c.col["main"], 1.)
                c.line([np.array([a, b, b - n * w, a - n * w, a])[[0, 1]]], c.col["line"], .12, 1.), c.line([np.array([b, b - n * w, a - n * w, a])], c.col["line"], .055, .9)
                c.line([np.array([a, b]) - n * .16], c.col["light"], .08, .8)
    else:
        c.edge(L(((0, 133), (0, 122), (0, 112), (0, mk.h.zs))), .7, .06, .5, .4)
        a, b = L(((-9.6, 107.0), (0, 107.4), (9.6, 107.0))), None
        c.line([a + [0, -.25]], c.col["deep"], 1.75, .7, .10), c.line([a], c.col["line"], 1.62, 1.), c.line([a], c.col["main"], 1.48, 1.)
        c.line([a + [0, .55]], c.col["light"], .08, .6), c.line(S.dashes(a - [0, .5], .22, .12), c.col["line"], .04, .6)
        q = f([[0, 107.4]])[0]
        box = lambda w, h_: q + np.array([(-w, -h_), (w, -h_), (w, h_), (-w, h_), (-w, -h_)])
        c.line([box(1.15, 1.05)], "#5A4630", .42, 1.), c.line([box(1.15, 1.05)], "#C9A45C", .26, 1.), c.line([q + np.array([(0, -1.0), (0, 1.0)])], "#C9A45C", .16, 1.)


def _paint_strip(mk, k):
    """罗纹条：外面一段是罗纹，翻到里面的一段暗下去。"""
    st, d = mk.st, mk.info[k]
    col = tones(replace(st, main=st.trim, light="", soft="", deep="", line="") if st.trim else st)
    c = Ink(mk.cells[k], col)
    y, w = -c.V, d["w"]
    if st.stitch == "cloth":
        fabric(c, st, "cloth")
        c.tone("line", .45 * bump(y - w + .45, .03, .03))
    else:
        p = {"hem": .80, "cuff": .62}.get(k, .58)
        ribs(c, c.U, c.V, d["len"] / max(round(d["len"] / p), 1), 1.)
    c.tone("soft", .8 * step(.55, .05, y)), c.tone("line", .8 * bump(y, .07, .04))
    if k == "neck" and st.neck == "turtle":
        r = d["y"]
        c.tone("soft", .8 * step(r[2] + .1, r[2] - .9, y)), c.tone("deep", .5 * step(r[0], r[0] - 1.6, y)), c.tone("light", .5 * bump(y - r[4], .25, .2))
        c.tone("soft", .5 * step(r[7] - 1.0, r[7], y))
    else:
        c.tone("light", .75 * bump(y - w + .32, .10, .08))
    c.tone("deep", .85 * step(w + .02, w + .22, y))
    if "tip" in d and st.stitch != "cloth":
        c.line([d["tip"]], c.col["line"], .09, .8)                       # 尖角的斜接缝
    return c


def _paint_pocket(mk, n):
    x, z, w, hh, col = mk.st.pockets[n]
    st = replace(mk.st, main=col, light="", soft="", deep="", line="") if col else mk.st
    c = Ink(mk.cells[f"pocket{n}"], tones(st))
    y = -c.V
    if col:
        c.tone("soft", .10 * np.sin(2 * np.pi * c.U / .16) * np.sin(2 * np.pi * c.V / .16) + .05)
    else:
        stitches(c, c.U, c.V, .8)
        c.lay(c.col["main"], step(1.75, 1.65, y))
        ribs(c, c.U, c.V, .6, step(1.75, 1.65, y))
    e = np.minimum(w / 2 - np.abs(c.U), hh - y)
    c.tone("soft", .8 * step(.5, .0, e)), c.tone("line", .9 * bump(y - 1.7, .04, .03)), c.tone("soft", .6 * step(2.5, 1.75, y) * step(1.7, 1.75, y))
    s = (c.U + c.V) / .34
    c.tone("line", .7 * bump(e - .32, .03, .03) * step(.18, .22, np.abs(s - np.floor(s) - .5)))
    c.shape([S.drop((-w * .5, -hh * .45), (w * .15, -hh * .62), (0, .5))], c.col["soft"], .6, .12)
    return c


def _paint_small(mk, k):
    if k == "badge":
        c = Ink(mk.cells[k], dict(main="#3FBF7F", light="#8FE3B8", soft="#2FA069", deep="#1D7A4E", line="#1D5A41"))
        c.line([np.array([(-.72, .55), (-.72, .72), (-.40, .72)]), np.array([(.72, -.55), (.72, -.72), (.40, -.72)])], "#EAFBF2", .10, .9)
        c.line([np.array([(-.45, .30), (-.10, 0), (-.45, -.30)]), np.array([(.05, -.32), (.45, -.32)])], "#EAFBF2", .15, 1.)
        return c
    if k == "button":
        c = Ink(mk.cells[k], tones(replace(mk.st, main=mk.st.wood, light="", soft="", deep="", line="")))
        r = np.hypot(c.U, c.V)
        c.tone("light", .9 * bump(r - .47, .07, .05) * step(-.4, .5, (c.V - c.U) / np.maximum(r, .01))), c.tone("line", .9 * bump(r - .36, .03, .03))
        c.tone("line", step(.10, .07, np.hypot(np.abs(c.U) - .13, np.abs(c.V) - .13)))
        return c
    c = Ink(mk.cells[k], tones(mk.st))
    c.tone("soft", .9)
    x = c.U / WALE
    c.tone("deep", .35 + .25 * step(.3, .5, np.abs(x - np.floor(x) - .5)))
    return c


def paint(st, path):
    from PIL import Image
    mk = _make(st)
    img = np.empty((st.tex, st.tex, 3), np.float32)
    img[:] = S.rgb(st.main)
    for k in mk.cells:
        c = _paint_body(mk, k) if k in ("front", "back") else _paint_sleeve(mk) if k == "sleeve" else _paint_pocket(mk, int(k[6:])) if k.startswith("pocket") else \
            _paint_strip(mk, k) if k in mk.info else _paint_small(mk, k)
        c.put(img)
    Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype("uint8"), "RGB").save(path)
    return path


def _paint_sleeve(mk):
    st = mk.st
    c = Ink(mk.cells["sleeve"], tones(st))
    n = mk.sG.shape[1]
    kind = "plain" if st.stitch in ("cable", "argyle") else st.stitch
    U, V = c.U, c.V
    c.U, c.V = V, -U                                                    # 袖子的针脚顺着手臂走
    fabric(c, st, kind)
    if st.stitch == "cable":
        cable(c, c.U - mk.sq[:, 1].mean(), c.V)
    c.U, c.V = U, V
    x, a = c.field(mk.sq, np.stack([mk.sx.ravel(), mk.info["ang"].ravel()], -1))
    c.tone("soft", .55 * np.cos(np.radians(a)).clip(0) ** 1.5 * step(14, 20, x))
    for d, p in mk.folds("s"):
        c.fold(p, d.tone * min(st.fold, 1), d.to, d.line, d.soft, color=c.col["soft"], ink=c.col["line"], open=d.open)
        c.fold(p, d.tone * .5 * min(st.fold, 1), 0., 0, d.soft + .05, color=c.col["deep"], open=d.open)
    c.tone("deep", .7 * step(50.2, 51., x))
    I = np.arange(mk.sG.size).reshape(mk.sG.shape)
    c.edge(along(mk.sq[I[0]], np.linspace(0, 1, 100)), .85, .07, 1.3, .6)
    for j in (0, -1):
        c.line([along(mk.sq[I[:, j]], np.linspace(0, 1, 60))], c.col["line"], .06, .5)
    return c


def mats(texdir, st=None):
    st = st or Style()
    os.makedirs(texdir, exist_ok=True)
    return {"knit": Mat("#FFFFFF", st.shade, paint(st, os.path.join(texdir, "knit.png")), kind="cloth")}
