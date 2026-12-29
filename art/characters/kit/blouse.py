"""夏装和女式衬衫：ChatGPT 的无袖衬衫配分体长袖、学生夏装短袖、面包房的泡泡袖上衣、系带领衬衫。

    import blouse
    st = blouse.WEAR["chatgpt"]
    parts, specs = blouse.build(st=st), blouse.mats(texdir, st)

版型、领子、门襟、扣子、领结、折痕的画法都用 shirt.py 的，这里只换袖子、袖窿、腰线高低、折痕表和颜色。
shirt.py 的袖长、鼓包、折痕是模块里的常量，borrowed() 在做一件衣服的时候临时换掉，做完放回去。
内部用厘米。皮肤（肩膀、手臂）用手那张 "skin" 材质，所以一身里必须有 hands。
"""
import os
from contextlib import contextmanager
from dataclasses import dataclass, replace

import numpy as np
from scipy.interpolate import PchipInterpolator, RegularGridInterpolator

import body as B
import hands as HD
import parts as PT
import shirt as SH
from shirt import along, arclen, drop, offset, rgb, step, unit


@dataclass
class Style(SH.Style):
    sleeve: str = "long"              # long 长袖；short 短袖；apart 无袖衣身配一对分开的长袖
    throat: float = 0.0               # 领口里再立一截扣好的门襟，顶上小缺口的高度（厘米）；0 不做
    puff: tuple = ((12, .75), (15, .85), (20, 1.0), (26, 1.15), (31, 1.05), (35, 1.45), (39, 2.3), (43, 3.0), (45.4, 2.7), (47.2, 1.8), (48.4, 1.0), (49.4, .45), (52, .3))
    #                                   袖子离手臂多远：(离身体中线, 厘米)
    under: float = .5                 # 袖子朝下那一面少鼓几成，手臂垂下来不顶着身体
    reach: float = 27.6               # 短袖袖口到哪（离身体中线）
    lift: float = 0.0                 # 腰线比母版高几厘米；裙腰要跟着抬：skirt.Style(waist=(1.020 + lift/100, 1.054 + lift/100))
    strap: tuple = ((120.5, 14.6), (122.5, 13.2), (124.5, 12.0), (127.0, 10.9), (130.0, 9.7), (133.0, 8.3), (137.0, 6.6))
    #                                   无袖款前面袖窿的走向：(高度, 离中线多远)；后面多留 back 厘米
    back: float = 1.9
    armband: bool = False             # 左上臂的黑袖章
    armband_at: tuple = (16.2, 23.6)
    rim: str = None                   # 分体袖上口的包边颜色；None 和袖子同色（设定图如此）
    tie: str = "bow"                  # bow 校服领结；ribbon 细长的系带。都要 with_bow=True
    tail: float = 1.0                 # 垂带多长（倍数）
    fine: bool = True                 # 布线密度；False 给配角和路人用，面数减到六成
    gathers: bool = False             # 后背过肩下面抽细褶
    darts: bool = False               # 前身两道腰省
    cloth: str = "#F8F8FC"            # 布的本色，下面两个是折影最深处和线的颜色
    crease: str = "#ABAFCE"
    seam: str = "#7E819F"


# ---- 折痕表 ------------------------------------------------------------------------------------------
Fold = SH.Fold
_P = [f for f in SH.FOLDS if f.at == "p"]
# 无袖款：布贴身。前身的折影都从两处放射出来：领结底下往两边斜着散，裙腰上往上散成一把。坐标按抬高后的腰线（111.5）给
# 衬衫前面的几道亮：从 (x, z) 到 (x, z)，圆头那端半宽往哪边、多宽，弯多少
GLEAM = ((-2.3, 130.0, -11.6, 124.6, (.42, .80), .32), (-2.4, 127.2, -9.4, 118.6, (.66, .60), .22), (-8.6, 112.3, -10.4, 121.0, (.70, 0), .32), (-6.2, 112.3, -7.4, 121.4, (.72, 0), .30), (-4.2, 112.3, -5.2, 118.6, (.52, 0), .1), (-2.6, 112.3, -3.2, 119.0, (.50, 0), .1),
         (2.4, 129.8, 11.6, 123.8, (-.44, .78), -.30), (2.5, 126.8, 9.2, 118.8, (-.66, .58), -.22), (8.3, 112.3, 10.2, 121.4, (-.70, 0), .32), (6.0, 112.3, 7.0, 121.8, (-.72, 0), .30), (4.0, 112.3, 5.0, 118.8, (-.52, 0), .1), (2.4, 112.3, 3.0, 119.4, (-.50, 0), .1))
NEAT = [
    Fold("f", drop((-2.0, 131.0), (-9.6, 127.6), (.20, .66), .35), .62, .10, 3.0, .12),
    Fold("f", drop((-2.6, 128.9), (-10.8, 121.6), (.52, .66), .30), .66, .10, 3.6, .12),
    Fold("f", drop((-2.2, 125.6), (-7.8, 117.4), (.72, .46), .20), .56, .06, 2.0, .10),
    Fold("f", drop((-9.7, 112.2), (-11.5, 119.8), (.82, 0), .3), .90, .16, 3.4, .22),
    Fold("f", drop((-7.3, 112.2), (-9.0, 122.8), (.92, 0), .35), .95, .14, 4.6, .24),
    Fold("f", drop((-5.4, 112.2), (-5.9, 117.2), (.58, 0), -.2), .82, .14, 2.2, .14),
    Fold("f", drop((-3.3, 112.2), (-4.9, 120.2), (.66, 0), .25), .86, .12, 3.0, .16),
    Fold("f", drop((-1.9, 112.2), (-2.4, 115.6), (.42, 0)), .70, .14, 1.2, .10),
    Fold("f", ((-12.0, 124.0), (-10.6, 122.4), (-9.2, 119.9), (-8.6, 118.0), (-9.9, 118.8), (-11.4, 120.8), (-12.2, 122.6)), .60, .16, 2.4, .16),
    Fold("f", drop((-11.9, 113.4), (-12.2, 118.6), (.5, 0)), .60, .18),
    Fold("f", drop((2.1, 130.8), (9.4, 127.0), (-.22, .64), -.30), .62, .10, -3.0, .12),
    Fold("f", drop((2.7, 128.4), (10.8, 120.6), (-.54, .62), -.25), .66, .10, -3.6, .12),
    Fold("f", drop((2.2, 125.0), (7.4, 118.2), (-.70, .46), -.20), .54, .06, -2.0, .10),
    Fold("f", drop((9.5, 112.2), (11.3, 119.2), (-.82, 0), .3), .90, .16, -3.4, .22),
    Fold("f", drop((7.0, 112.2), (8.8, 123.6), (-.92, 0), .35), .95, .14, -4.6, .24),
    Fold("f", drop((5.2, 112.2), (5.4, 116.6), (-.56, 0), .2), .80, .14, -2.0, .14),
    Fold("f", drop((3.1, 112.2), (4.7, 121.0), (-.66, 0), .25), .86, .12, -3.0, .16),
    Fold("f", drop((1.8, 112.2), (2.5, 116.0), (-.42, 0)), .68, .14, -1.2, .10),
    Fold("f", ((12.0, 124.2), (10.9, 122.2), (9.8, 119.4), (9.5, 117.4), (10.6, 118.6), (11.7, 120.8), (12.3, 122.8)), .60, .16, -2.4, .16),
    Fold("f", drop((11.8, 113.2), (12.2, 118.0), (.5, 0)), .60, .18),
    Fold("b", drop((-3.0, 112.2), (-5.6, 122.0), (.95, 0), .3), .75, .14, 3.0, .20),
    Fold("b", drop((-7.8, 112.2), (-9.4, 120.0), (.9, 0), .2), .80, .16, 3.0, .20),
    Fold("b", ((3.0, 112.4), (4.4, 114.6), (5.6, 117.6), (6.4, 121.8), (7.4, 119.8), (6.8, 116.0), (5.0, 113.0)), .62, .14, 2.4, .18),
    Fold("b", drop((9.0, 112.2), (10.4, 119.4), (-.85, 0), .2), .80, .16, 3.0, .20),
    Fold("b", drop((12.2, 123.6), (9.2, 119.8), (.3, -.9)), .50, .12, 0, .12),
    Fold("b", drop((-12.2, 123.6), (-9.2, 119.4), (-.3, -.9)), .50, .12, 0, .12),
    *_P]


def _sleeve_folds(st):
    """袖子的折痕。长袖：袖窿、肘弯留着校服衬衫那几块但放淡，袖口上面换成一圈水滴形的抽褶；短袖：肩头挂下来几道长的。"""
    if st.sleeve == "short":
        e = st.reach
        out = [f for f in SH.FOLDS if f.at == "s" and max(p[0] for p in f.pts) < 27.7]
        return out + [
            Fold("s", drop((17.6, 126), (e - 3.2, 112), (0, 13), .3), .52, .14, 3.0, .20),
            Fold("s", drop((18.4, 232), (e - 3.6, 246), (0, 13), -.3), .52, .14, -3.0, .20),
            Fold("s", drop((e - .2, 156), (22.4, 168), (0, 10), .2), .42, .12, 0, .16),
            Fold("s", drop((e - .2, 206), (23.4, 198), (0, 9), .2), .38, .12, 0, .14),
            Fold("s", drop((e - .2, 62), (22.0, 52), (0, 12), .2), .46, .14, 0, .16),
            Fold("s", drop((e - .2, 300), (22.6, 308), (0, 12), .2), .46, .14, 0, .16)]
    e, k = st.cuff_end - st.cuff_len, .55 if st.sleeve == "apart" else .75
    out = []
    if st.sleeve == "apart":                                             # 上臂到鼓包，顺着手臂几道长长的淡影
        out += [Fold("s", drop((e - r, a), (e - r - L, a + d), (0, w), .3), .40, .05, 0, .14) for r, L, a, d, w in ((9, 15, 78, 10, 7), (8, 19, 116, -8, 8), (10, 13, 158, 6, 7), (9, 17, 214, -8, 8), (8, 15, 262, 8, 7), (11, 11, 306, -6, 6))]
    for f in SH.FOLDS:
        far = max(p[0] for p in f.pts)
        if f.at == "s" and far < 41 and not (st.sleeve == "apart" and far < 28):
            out.append(replace(f, tone=f.tone * k, to=f.to and f.to * k, line=f.line * .6, h=f.h * .9))
    big = 1.0 + .25 * (max(q[1] for q in st.puff) - 3)
    for a, L, w, tone in ((22, 6.6, 15, .9), (62, 3.9, 10, .7), (101, 7.4, 16, .95), (146, 4.2, 10, .7), (184, 6.2, 14, .9), (226, 7.6, 15, .95), (268, 4.0, 10, .7), (304, 6.8, 15, .92), (340, 3.8, 9, .7)):
        out.append(Fold("s", drop((e, a), (e - L * big, a + (4 if L > 5 else -3)), (0, w), .2 if a % 4 else -.2), tone, .16, 1.6 + L * .22, .30 if L > 5 else .16))
    # 鼓包往下坠：朝外、朝后各一片长长的淡影
    return out + [Fold("s", ((e - 9.5, 166), (e - 7.0, 150), (e - 3.6, 142), (e - 2.2, 152), (e - 3.6, 166), (e - 6.6, 176)), .24, .10, 0, .10),
                  Fold("s", ((e - 11, 250), (e - 7.6, 262), (e - 3.4, 284), (e - 2.4, 276), (e - 4.4, 258), (e - 8.0, 242)), .26, .10, 0, .10)]


# ---- 借 shirt.py 的版型 --------------------------------------------------------------------------------
COILS = (19.0, 21.0, 23.0, 25.0, 26.7, 28.3, 29.8, 31.0, 32.2, 33.4, 34.9, 36.8, 38.7, 40.6, 42.4, 44.0, 45.2)      # 袖子的圈，肘弯密一些
ROUGH = (19.0, 22.0, 25.0, 27.6, 29.8, 31.6, 33.4, 35.6, 37.8, 40.0, 42.2, 44.2)


@contextmanager
def density(st):
    """布线密度也是 shirt.py 的常量。做一件衣服从头到尾都要在这里面。"""
    keep = {k: getattr(SH, k) for k in ("NF", "NB", "NR", "NK")}
    try:
        if not st.fine:
            SH.NF, SH.NB, SH.NR, SH.NK = 11, 11, 9, 5
        yield
    finally:
        for k, v in keep.items():
            setattr(SH, k, v)


class Ease(SH.Ease):
    """松量：衣身照校服衬衫，袖子按 Style.puff。"""

    def __init__(self, b, st):
        super().__init__(b, st)
        self.SLEEVE = SH.table(*np.array(st.puff, float).T)
        self.under = st.under

    def __call__(self, p):
        x, z = np.abs(p[..., 0]), p[..., 2]
        c = np.cos(self.angle(p))
        o = self.SIDE(z) + (np.where(c > 0, self.FRONT(z), self.BACK(z)) - self.SIDE(z)) * c * c
        w = step(12.5, 17.5, x)
        cap = self.cap * step(5.0, 12.0, x) * step(27.0, 13.5, x) * step(124.0, 133.0, z) * np.exp(-((p[..., 1] - 1.6) / 4.2) ** 2)
        down = np.clip((128.5 - z) / 3.0, 0, 1) * step(17, 24, x)
        return o * self.k * (1 - w) + self.SLEEVE(x) * w * (1 - self.under * down) + cap


def raised(z, L):
    """腰线抬高：105.5 以下整个抬 L，往上慢慢收，腋下不动。"""
    return z + L * (1 - step(105.5, 120.5, z))


@contextmanager
def borrowed(st, cut=None):
    """临时换掉 shirt.py 的常量和两个函数。cut 是没剪过的那层壳，给了就在它上面剪出无袖的袖窿。"""
    half, weights, keep = SH._half, SH.skin_weights, {}
    if st.sleeve == "short":
        sx = tuple(np.linspace(19.0, st.reach, 7)) if st.fine else tuple(np.linspace(19.0, st.reach, 4))
    else:
        e = st.cuff_end - st.cuff_len
        sx = tuple(x for x in (COILS if st.fine else ROUGH) if x < e - 3.6) + ((e - 2.7, e - 1.9, e - 1.2, e - .55, e + .1, e + 1.0) if st.fine else (e - 3.2, e - 1.9, e - .8, e + .1, e + 1.0))
        if not st.fine:                                                  # shirt.py 会按袖口长短把袖子再缩一遍，先放大回去，不然袖子够不着袖口，露一圈手腕
            sx = tuple(30 + (x - 30) * 22 / (22 + st.cuff_end - SH.Style.cuff_end) if x > 30 else x for x in sx)
    cols = {}

    def _half(b, F, st_, side):
        Q, g = half(b, F, st_, side)
        if st.lift:
            i = np.unique(np.concatenate([g["low"][1:].ravel(), g["FU"].ravel(), g["BU"].ravel()]))
            d = F.at(Q[i])[0]
            q = Q[i] * [1, 1, 0] + np.stack([0 * d, 0 * d, raised(Q[i, 2], st.lift)], -1)
            Q[i] = F.put(q, lambda p: d, 6, (1, 1, 0))
            Q[g["low"][:, -1], 0] = Q[g["BU"][:, -1], 0] = 0
        _round(Q, g, b, st)
        if cut:
            Q, cols[side] = _halter(Q, g, st)
        return Q, g

    def skin_weights(sh):
        """腰线抬高了，权重还按原来的高度分：塞进裙腰的那截照旧全归胯。"""
        if cut:
            w = cut.w.copy()
            for sd, (cf, cb) in cols.items():
                for G, C in ((sh.g[sd]["FU"], cf), (sh.g[sd]["BU"], cb)):
                    for r, c in zip(G, C):
                        w[r] = _pick(cut.w[r], c)
            return w, cut.names
        z = np.linspace(100, 125, 500)
        was, sh.base = sh.base, sh.base.copy()
        n = np.ones(len(was), bool)
        for g in sh.g.values():
            n[g["rings"][1:].ravel()] = False
        n &= was[:, 2] < 121
        sh.base[n, 2] = np.interp(was[n, 2], raised(z, st.lift), z)
        out = weights(sh)
        sh.base = was
        return out
    # 校服衬衫的折痕是给开衫里露出来那一条看的，单穿时后背袖窿边那两块太重
    plain = [replace(f, tone=.40, line=0) if f.at == "b" and abs(f.pts[0][0]) > 12 and f.pts[0][1] > 124 else f for f in SH.FOLDS if f.at != "s"]
    folds = ([*NEAT] if st.sleeve == "apart" else plain) + _sleeve_folds(st)
    new = dict(SX=sx, Ease=Ease, FOLDS=folds, Bow=Bow, _half=_half, skin_weights=skin_weights)
    try:
        for k, v in new.items():
            keep[k] = getattr(SH, k)
            setattr(SH, k, v)
        yield
    finally:
        for k, v in keep.items():
            setattr(SH, k, v)


def _round(Q, g, b, st):
    """鼓起来的袖子按手臂的截面直接往外放。距离场在手臂上方四五厘米以外会被脖子根带偏，蓬松的袖子照它推会削成平顶。"""
    off = Ease(b, st)
    n = g["rings"].shape[1]
    a = np.arange(n) * 2 * np.pi / n
    for r in g["rings"][5:]:
        x = Q[r, 0]
        rz, ry, z0, y0 = np.moveaxis(b._a(x), -1, 0)
        way = np.stack([0 * a, -np.sin(a), -np.cos(a)], -1)
        o = 1.
        for _ in range(8):
            q = np.stack([x, y0, z0], -1) + way * (np.hypot(ry * np.sin(a), rz * np.cos(a)) + o)[:, None]
            o = off(q)
        if st.sleeve != "short":                                         # 末端收进袖口里
            t = x[0] - st.cuff_end + st.cuff_len
            cy, cz, cry, crz = SH.cuff_ring(0)
            k = -.24 - .06 * step(.1, .8, t)
            q[:, 1:] += (np.stack([cy - (cry + k) * np.sin(a), cz - (crz + k) * np.cos(a)], -1) - q[:, 1:]) * step(-1.0, -.02, t)
        Q[r] += (q - Q[r]) * step(17.5, 22, x)[:, None]


def _pick(row, c):
    """一行点按小数列号取值。"""
    i = np.minimum(np.floor(c).astype(int), len(row) - 2)
    t = (c - i)[:, None]
    return row[i] * (1 - t) + row[i + 1] * t


def _halter(Q, g, st):
    """把袖窿往里收成无袖的样子：每行点沿原来的布面重新排，列数不变，纸样和贴图照旧能用。"""
    Q = Q.copy()
    lim = PchipInterpolator(*np.array(st.strap, float).T)
    out = []
    for G, back in ((g["FU"], 0), (g["BU"], 1)):
        n, C = G.shape[1] - 1, []
        still = SH.NF - SH.NK if back else SH.NK                         # 领口那几列不动
        for j, r in enumerate(G):
            c = np.linspace(0, n, 400)
            p = _pick(Q[r], c)
            gap = np.abs(p[:, 0]) - lim(np.clip(p[:, 2], st.strap[0][0], st.strap[-1][0])) - st.back * back * step(121, 125, p[:, 2]) * step(136, 131, p[:, 2])
            on = (gap > 0) & ((c < n * .7) if back else (c > n * .3))
            e = 0. if back else float(n)
            if j and on.any():
                e = c[on].max() if back else c[on].min()
            t = np.arange(n + 1.)
            C.append(np.where(t < still, e + (still - e) * t / still, t) if back else np.where(t > still, still + (e - still) * (t - still) / (n - still), t))
        C[-1][0 if back else -1] = out[0][-1][-1] * -1 + SH.NF if back else C[-1][-1]     # 肩缝上前后共用一个点
        out.append(C)
    new = {id(G): [_pick(Q[r], c) for r, c in zip(G, C)] for G, C in zip((g["FU"], g["BU"]), out)}
    for G in (g["FU"], g["BU"]):
        for r, p in zip(G, new[id(G)]):
            Q[r] = p
    return Q, out


class Shell(SH.Shell):
    def __init__(self, b, st, cut=None):
        self.cut = cut
        with borrowed(st, cut):
            super().__init__(b, st)
            self.folds(), self.folds(True)                              # 折痕表只在这里换过，趁现在算好存住

    def _cut(self):
        super()._cut()
        if self.cut:                                                    # 袖子不在这层上，袖窿边的法线别被它带歪
            far = np.concatenate([g["rings"][1:].ravel() for g in self.g.values()])
            bad = np.zeros(len(self.base), bool)
            bad[far] = True
            self.weld_faces = [q for q in self.weld_faces if not bad[q].any()]


class Bow(SH.Bow):
    """领结。ribbon 是细长的系带：两个环耷拉下来，垂带又长又窄。"""
    _bend = None

    def place(self, dx, dz, c):
        if self._bend == "wing":
            a = np.radians(-30)
            x, z = dx * .84, dz * .66
            dx, dz = x * np.cos(a) - z * np.sin(a), x * np.sin(a) + z * np.cos(a)
        elif self._bend == "tail":
            dx, dz = dx * .62 + .15, dz * 1.45                            # 末端裁平：外边原来短一截，补长
            dz = dz - 1.35 * np.clip(dx - 1.1, 0, None) * step(1.5, 8.0, -dz)
        elif self._bend == "long":
            dz = dz * self.sh.st.tail
        return super().place(dx, dz, c)

    def _with(self, k, fn, sd):
        self._bend = k if k == "long" or self.sh.st.tie == "ribbon" else None
        try:
            return fn(sd)
        finally:
            self._bend = None

    def wing(self, sd):
        return self._with("wing", super().wing, sd)

    def tail(self, sd):
        return self._with("tail", super().tail, sd) if self.sh.st.tie == "ribbon" else self._with("long", super().tail, sd)


# ---- 边、袖章、皮肤 -----------------------------------------------------------------------------------
def band_of(P, T, N, prof, close=True):
    """沿一条边 P 铺一圈窄条。prof 是 [(往布里走多远, 高出布面多少)]，从外面的一头绕过边走到里面。返回 (点, 面, 每行走了多长)。"""
    G = np.stack([P + T * t + N * h for t, h in prof])
    if close:
        G = np.concatenate([G, G[:, :1]], 1)
    f = SH._quads(np.arange(G[..., 0].size).reshape(G.shape[:2]))
    k = len(prof) // 2
    a = np.cross(G[k, 1] - G[k, 0], G[k + 1, 0] - G[k, 0])
    q = np.array(prof, float)
    way = np.array([q[k + 1, 1] - q[k, 1], -(q[k + 1, 0] - q[k, 0])])      # 剖面往前走的左手边是外面
    f = f if a @ (T[0] * way[0] + N[0] * way[1]) > 0 else [x[::-1] for x in f]
    return G.reshape(-1, 3), f, arclen(q)


BIND = ((.62, -.05), (.60, .10), (.52, .15), (.10, .15), (-.10, .08), (-.13, -.06), (-.02, -.18), (.42, -.24))


def _binding(sh, ids, inn, wt):
    """给一圈边点包边：ids 是边上的点，inn 是里面一排。返回 (点, 面, 纸样, 权重)。uv 来回折着排，针脚接得上。"""
    n = SH.normals(sh.v, sh.weld_faces)
    P, N = sh.v[ids], n[ids]
    for _ in range(2):
        N = unit((np.roll(N, 1, 0) + 2 * N + np.roll(N, -1, 0)) / 4)
        P = P * .5 + (np.roll(P, 1, 0) + np.roll(P, -1, 0)) * .25
    return _edge(P, sh.v[inn], N, wt)


def _edge(P, inside_, N, wt, prof=BIND):
    e = unit(np.roll(P, -1, 0) - np.roll(P, 1, 0))
    T = inside_ - P
    T = T - (T * e).sum(1, keepdims=True) * e
    T = unit(T - (T * N).sum(1, keepdims=True) * N)
    v, f, y = band_of(P, T, N, prof)
    c = len(P) + 1
    k = np.abs((np.arange(c) / 5) % 2 - 1) * 6.0
    u = np.stack(np.broadcast_arrays(k[None], -y[:, None]), -1).reshape(-1, 2)
    w = np.concatenate([wt, wt[:1]])
    return v, f, u, np.tile(w, (len(prof), 1))


def _skin_uv(v):
    """手那张贴图左下角是空白的纯肤色。"""
    q = np.stack([v[:, 0], v[:, 2]], -1)
    return np.array([.05, .02]) + (q - q.min(0)) / np.ptp(q, 0) * [.12, .05]


def _shoulder_skin(sh, cut, names):
    """无袖款露出来的肩膀：和衣服同一套布线、同一套权重，只是贴在身体上，怎么动都在布下面。"""
    out = []
    for sd in (1, -1):
        g, f = sh.g[sd], []
        cf, cb = cut
        J = len(g["low"]) - 1
        f += SH._quads(g["low"][J - 4:, SH.NF - 6:SH.NF + 7])
        for G, C, back in ((g["FU"], cf, 0), (g["BU"], cb, 1)):
            for j in range(SH.NR):
                e = [C[j][0 if back else -1], C[j + 1][0 if back else -1]]
                for i in range(G.shape[1] - 1):
                    if (i < max(e) + 2.2) if back else (i + 1 > min(e) - 2.2):
                        f.append([G[j][i], G[j][i + 1], G[j + 1][i + 1], G[j + 1][i]])
        f += [q[::-1] for q in SH._quads(g["rings"][:9], True)]
        if sd < 0:
            f = [q[::-1] for q in f]
        out += f
    ids = np.unique(np.array(out))
    new = np.zeros(len(sh.v), int)
    new[ids] = np.arange(len(ids))
    out = [[int(new[i]) for i in q] for q in out]
    v = sh.F.put(sh.base[ids], .06, 10)
    for _ in range(2):                                                    # 揉匀再贴回去，明暗交界才干净
        d = PT.normals(v, out) * 0
        k = np.zeros(len(v))
        for q in out:
            for a, b in zip(q, q[1:] + q[:1]):
                d[a] += v[b]
                d[b] += v[a]
                k[a] += 1
                k[b] += 1
        rim = k < 7.5
        v = np.where(rim[:, None], v, v * .5 + d / k[:, None] * .5)
        v = sh.F.put(v, .06, 4)
    return v, out, sh.w[ids]


ELBOW = ((46.0, 0), (43.0, 0), (39.8, 0), (37.0, 0), (35.0, 0), (33.2, 0), (31.6, 0), (30.0, 0), (28.0, 0), (25.0, 0), (21.0, 0), (17.0, -.1), (13.5, -.4))


def _arm_skin(b, sh, sd):
    """短袖下面露出来的手臂：从手那件的断口接上去，一直伸进袖子里。"""
    a = np.pi - (np.arange(26) + 1) * 2 * np.pi / 26
    a = np.append(a, a[0])
    R = []
    for x, o in ELBOW:
        rz, ry, cz, cy = b._a(x)
        R.append(np.stack([np.full(27, x), cy + (ry + o) * np.cos(a), cz + (rz + o) * np.sin(a)], -1))
    G = np.array(R)
    v = G.reshape(-1, 3)
    f = SH._quads(np.arange(len(v)).reshape(G.shape[:2]))
    c = f[0]
    if np.cross(v[c[1]] - v[c[0]], v[c[3]] - v[c[0]]) @ (v[c[0]] - [v[c[0]][0], 2.1, 128.5]) < 0:
        f = [q[::-1] for q in f]
    n, x = sh.names, v[:, 0]
    w = np.zeros((len(v), len(n)))
    k = "Left" if sd > 0 else "Right"
    fo = step(b.joints["ForeArm"][0] * 100 - 5, b.joints["ForeArm"][0] * 100 + 5, x)
    fo[np.abs(x - 46) < .01] = 1
    w[:, n.index(k + "Arm")], w[:, n.index(k + "ForeArm")] = 1 - fo, fo
    return v * [sd, 1, 1], f if sd > 0 else [q[::-1] for q in f], w


def _armband(sh, st, n=30):
    """袖章：套在袖子外面的一圈硬一点的布，下口微微张开，两头往里折。"""
    x0, x1 = st.armband_at
    L = x1 - x0
    prof = ((1.6, -.10), (.30, .02), (0, .10), (.05, .20), (.45, .24), (L * .5, .27), (L - 1.15, .30), (L - 1.05, .24), (L - .12, .28), (L, .18), (L - .05, .06), (L - 1.8, -.04))
    a = np.radians(np.linspace(0, 360, n + 1))
    G = []
    for t, h in prof:
        x = x0 + t + 0 * a
        rz, ry, cz, cy = np.moveaxis(sh.b._a(x), -1, 0)
        q = np.stack([x, cy - (ry + 1) * np.sin(a), cz - (rz + 1) * np.cos(a)], -1)
        q = sh.F.put(q, sh.off, 8, (0, 1, 1))
        o = unit((q - np.stack([x, cy, cz], -1)))
        G.append(q + o * (h + .16 + .14 * t / L))
    G = np.array(G)
    G[:, -1] = G[:, 0]
    s = arclen(G[5])
    y = arclen(np.array(prof))
    f = SH._quads(np.arange(G[..., 0].size).reshape(G.shape[:2]))
    v = G.reshape(-1, 3)
    c = f[5 * n]
    if np.cross(v[c[1]] - v[c[0]], v[c[3]] - v[c[0]]) @ (v[c[0]] - [v[c[0]][0], 2.1, 128.5]) < 0:
        f = [q[::-1] for q in f]
    w = SH._nearest_weights(sh, v)
    return v, f, np.stack(np.broadcast_arrays(-s[None], -y[:, None]), -1).reshape(-1, 2), w, (y, s)


_Cell = SH.Cell


def _snug(x, y, s, q, size=SH.SIZE, pad=.12):
    """领结贴图里两条垂带各占 410 像素宽，带子做长了就缩一点放。"""
    return _Cell(x, y, min(s, 410 / (np.ptp(q[:, 0]) + 2 * pad)) if y == 562 else s, q, size, pad)


# ---- 组装 --------------------------------------------------------------------------------------------
class Make(SH.Make):
    def __init__(self, b, st):
        self.b, self.st = b, st
        full = self.full = Shell(b, st)
        apart = st.sleeve == "apart"
        sh = self.sh = Shell(b, st, full) if apart else full
        nm = sh.names
        self.cells, self.parts, self.info, self.cloth = {}, [], {}, {}
        C, Cell = self.cells, SH.Cell
        C["body"] = Cell(8, 8, min(24.5, 2028 / (np.ptp(sh.q[:, 0]) + .24), 1096 / (np.ptp(sh.q[:, 1]) + .24)), sh.q)
        C["sleeve"] = Cell(8, 1112, min(24., 926 / (np.ptp(full.sq[:, 1]) + .24), 992 / (np.ptp(full.sq[:, 0]) + .24)), full.sq)
        ends = (np.array([[0, 0], [6.0, -3.2]]))
        C["trim"] = Cell(1012, 1640, 26., ends)
        g = SH.Bag()
        g.add(sh.v[sh.src], sh.f, C["body"].uv(sh.q), sh.w[sh.src])
        self.cloth["body"] = sh.q, sh.v[sh.src], sh.f
        dark = lambda n: np.tile(C["dark"].uv(np.zeros((1, 2))), (n, 1))
        C["dark"] = Cell(1180, 1640, 26., np.array([[-1., -1], [1, 1]]))
        S = SH.Bag() if apart else g                                      # 分体袖单独一件
        for sd in (1, -1):
            i = full.sG[sd]
            v, w, q = full.v[i], full.w[i], full.sq.reshape(*i.shape, 2)
            if apart:
                v, w, q = self._open(full, v, w, q)
            elif st.sleeve == "short":                                    # 肘在袖口下面，整条短袖只跟上臂走，口子才不会歪
                k = ("Left" if sd > 0 else "Right")
                w[..., nm.index(k + "Arm")] += w[..., nm.index(k + "ForeArm")]
                w[..., nm.index(k + "ForeArm")] = 0
            m, n = v.shape[:2]
            f = [x[::-1] for x in SH._quads(np.arange(m * n).reshape(m, n))]
            S.add(v.reshape(-1, 3), f, C["sleeve"].uv(q.reshape(-1, 2)), w.reshape(m * n, -1), flip=sd < 0)
            if apart:
                N = SH.normals(v.reshape(-1, 3), f if sd > 0 else [x[::-1] for x in f]).reshape(v.shape)
                N[:, 0] = N[:, -1] = unit(N[:, 0] + N[:, -1])
                t = _edge(v[0, :-1], v[1, :-1], N[0, :-1], w[0, :-1], ((.47, -.05), (.45, .06), (.38, .09), (.08, .09), (-.07, .05), (-.09, -.03), (-.02, -.08), (.30, -.12)))
                S.add(t[0], t[1], C["trim"].uv(t[2]) if st.rim is None else dark(len(t[2])), t[3], thin=.4)
            if st.sleeve == "short":
                self._hem(S, v, w, f, sd, dark)
        if st.sleeve != "short":
            cf = [SH._cuff(sh, sd) for sd in (1, -1)]
            C["cuff"] = Cell(1706, 1480, 22., cf[0][2])

            def arm(v, sd):
                w = np.zeros((len(v), len(nm)))
                k = "Left" if sd > 0 else "Right"
                h = SH._wrist(b, np.abs(v[:, 0]))
                w[:, nm.index(k + "ForeArm")], w[:, nm.index(k + "Hand")] = 1 - h, h
                return w
            for (v, f, u, *_), sd in zip(cf, (1, -1)):
                S.add(v, f, C["cuff"].uv(u), arm(v, sd), flip=sd < 0)
        if apart:                                                         # 袖窿包边
            for sd in (1, -1):
                k = sh.g[sd]
                J = len(k["low"]) - 1
                ids = np.concatenate([[k["low"][J][SH.NF]], k["FU"][1:, SH.NF], k["BU"][1:SH.NR, 0][::-1]])
                inn = np.concatenate([[k["low"][J - 1][SH.NF]], k["FU"][1:-1, SH.NF - 1], [k["FU"][-1, SH.NF - 1]], k["BU"][1:SH.NR, 1][::-1]])
                t = _binding(sh, ids, inn, sh.w[ids])
                g.add(t[0], t[1], C["trim"].uv(t[2]), t[3], thin=.4)
        self._front(g, S, None if st.sleeve == "short" else (cf, arm))
        if st.armband:                                                    # 和袖子并成一件：分开的话组装时会把它的里衬当成被袖子盖住，剪掉一半
            v, f, u, w, self.info["armband"] = _armband(full, st)
            C["armband"] = Cell(1012, 1740, min(24., 680 / (np.ptp(u[:, 0]) + .24), 300 / (np.ptp(u[:, 1]) + .24)), u)
            S.add(v, f, C["armband"].uv(u), w)
        self.parts.append(g.part("shirt", "shirt", nm, .0011, st.white_ink))
        if apart:
            self.parts.append(S.part("sleeves", "shirt", nm, .0011, st.white_ink))
        if st.with_badge and st.with_pocket:
            bv, bf, bu = SH._badge()
            c, rt, up = self.info["pocket"]
            p3, n3, w3 = self.surf.at([c + rt * -.85 + up * 2.25])
            q3, _, _ = self.surf.at([c + rt * -.85 + up * 3.25])
            C["badge"] = Cell(1012, 1880, 128 / 2.4, bu)
            h = SH.Bag()
            h.add(SH._frame(p3[0] + n3[0] * .10, n3[0], unit(q3[0] - p3[0]))(bv), bf, C["badge"].uv(bu), w3)
            self.parts.append(h.part("badge", "shirt", nm, .0005, st.badge_ink))
        h = SH.Bag()
        v, f, u, back, w, roll = SH._collar(sh)
        C["collar"], C["collar_in"] = Cell(1012, 1112, 44., u), Cell(1012, 1500, 19., u)
        h.add(v, f, np.where(back[:, None] > 0, C["collar_in"].uv(u), C["collar"].uv(u)), w)
        self.cloth["collar"] = u[back < 1], v[back < 1], None
        self.info["roll"] = roll
        self.parts.append(h.part("collar", "shirt", nm, .0011, st.white_ink))
        if st.with_bow:
            with borrowed(st):
                SH.Cell = _snug
                try:
                    self._bow()
                finally:
                    SH.Cell = Cell
        self._skin(nm)

    def _open(self, sh, v, w, q):
        """分体袖的上口：肩头掖在肩线底下，正面看是连着的；往腋下、往后退出去一点，露出一圈皮肤；口子收紧贴着手臂，往下三排慢慢松开。"""
        n = v.shape[1]
        c = np.arange(n)
        t = PchipInterpolator([0, 50, 95, 140, 180, 220, 265, 310, 360], [1.0, 1.0, .75, -.1, -.95, -.1, .35, .85, 1.0])(c * 360 / (n - 1))
        out = [[], [], []]
        for f, o in ((0, .16), (.22, .24), (.48, .38), (.75, .54)):
            y = t + (2 - t) * f
            i = np.clip(np.floor(y).astype(int), 0, None)                # 肩头比袖窿还往里，顺着头两圈外推
            k = (y - i)[:, None]
            p, ww, qq = [x[i, c] * (1 - k) + x[i + 1, c] * k for x in (v, w, q)]
            p = sh.F.put(p, o, 8)
            m = step(.05, -.25, y)[:, None]
            ww = ww * (1 - m) + SH._nearest_weights(sh, p) * m
            for a, x in zip(out, (p, ww, qq)):
                a.append(x)
        for x in out[:2]:
            for r in x:
                r[-1] = r[0]
        return [np.concatenate([np.array(a), x[2:]]) for a, x in zip(out, (v, w, q))]

    def _hem(self, g, v, w, f, sd, dark):
        """短袖袖口：折边、往里走几厘米的里子。布线疏的只走两圈，再往里减面以后会从外面那层戳出来。"""
        deep = 8 if self.st.fine else 4
        N = SH.normals(v.reshape(-1, 3), f if sd > 0 else [x[::-1] for x in f]).reshape(v.shape)
        N[:, 0] = N[:, -1] = unit(N[:, 0] + N[:, -1])
        T = unit(v[-2] - v[-1])
        rows = [v[-1], v[-1] - T * .10 - N[-1] * .10, v[-1] + T * .02 - N[-1] * .28] + [v[-k] - N[-k] * .32 for k in range(2, deep)]
        W = [w[-1], w[-1], w[-1]] + [w[-k] for k in range(2, deep)]
        G = np.array(rows)
        m, n = G.shape[:2]
        fi = [x[::-1] for x in SH._quads(np.arange(m * n).reshape(m, n))]
        uv = dark(m * n)
        uv[:2 * n] = self.cells["trim"].uv(np.stack(np.broadcast_arrays(np.linspace(.3, 5.7, n)[None], np.array([-1.0, -1.3])[:, None]), -1).reshape(-1, 2))
        g.add(G.reshape(-1, 3), fi, uv, np.array(W).reshape(m * n, -1), flip=sd < 0)

    def _front(self, g, S, cuffs):
        """门襟、扣子、口袋。"""
        sh, st, C, Cell = self.sh, self.st, self.cells, SH.Cell
        trim = .55
        G, N, H, q, W = SH._placket(sh)
        G[0, :, 2] += .15                                                 # 藏在裙腰里的那头错开一点，不和衣身的边挤在一起
        u = q.reshape(-1, 2)
        C["placket"] = Cell(1960, 1112, min(26., 850 / u[:, 1].max()), u)
        self.cloth["placket"] = u, (G + N * H).reshape(-1, 3), SH._quads(np.arange(len(u)).reshape(q.shape[:2]))
        g.add(self.cloth["placket"][1], self.cloth["placket"][2], C["placket"].uv(u), W.reshape(-1, W.shape[-1]), thin=trim)
        bv, bf, bu = SH._button()
        C["button"] = Cell(1960, 2048 - 80, 62., bu * 1.0)
        G, N, W, y = G[:-1, 3], N[:-1, 3], W[:-1, 3], q[:-1, 3, 1]
        self.info["buttons"], self.info["placket"], self.info["brim"] = [], (G[:, 2], y), None if st.with_bow else q[-2]
        for z in st.buttons:
            c, nn, w = [np.stack([np.interp(z, G[:, 2], a) for a in A.T]) for A in (G, N, W)]
            nn[0] = 0
            up = np.cross([1., 0, 0], nn)
            g.add(SH._frame(c + unit(nn) * .185, unit(nn), up * np.sign(up[2]))(bv), bf, C["button"].uv(bu), w, thin=trim)
            self.info["buttons"].append(float(np.interp(z, G[:, 2], y)))
        if cuffs:
            for (_, _, _, q, nn), sd in zip(cuffs[0], (1, -1)):
                S.add(SH._frame(q - nn * .01, nn, np.array([1., 0, 0]))(bv * [.82, .82, .9]), bf, C["button"].uv(bu), cuffs[1](q[None], sd)[0], thin=trim)
        if st.throat:
            self._throat(g, bv, bf, bu, trim)
        surf = self.surf = SH.Surf(sh.q, sh.f, sh.v[sh.src], sh.w[sh.src])
        if st.with_pocket:
            v, f, u, w, c, rt, up = SH._pocket(sh, surf)
            C["pocket"] = Cell(1402, 1480, 34., u)
            g.add(v, f, C["pocket"].uv(u), w, thin=trim)
            self.cloth["pocket"] = u, v, f
            self.info["pocket"] = (c, rt, up)

    def _throat(self, g, bv, bf, bu, trim):
        """结的上方、两片领子之间：领子前头收拢，在结上面碰成一个 V 形小缺口，缺口底下露一颗扣子。贴着脖子前面立着，离皮肤半厘米。"""
        sh, low = self.sh, self.st.throat
        a, b = np.meshgrid(np.linspace(-1, 1, 15), np.linspace(0, 1, 8))
        x = a * 3.75
        z = 132.0 + (low + NOTCH(np.abs(x)) - 132.0) * b
        q = np.stack([np.abs(x), z], -1)
        e = .05
        dx, dz = (THROAT(q + [e, 0]) - THROAT(q)) / e * np.sign(x), (THROAT(q + [0, e]) - THROAT(q)) / e
        n = unit(np.stack([dx, -np.ones_like(dx), dz], -1))
        P = (np.stack([x, THROAT(q), z], -1) + n * (.55 + .12 * np.exp(-(x / 1.2) ** 2))[..., None]).reshape(-1, 3)
        u, f = np.stack([x, z - 132.0], -1).reshape(-1, 2), SH._quads(np.arange(a.size).reshape(a.shape))
        N = SH.normals(P, f)
        if N[:, 1].mean() > 0:
            f, N = [q[::-1] for q in f], -N
        self.cells["throat"] = SH.Cell(1410, 1490, 32., u)                       # 没有口袋的款式，口袋那一格空着
        g.add(P, f, self.cells["throat"].uv(u), SH._nearest_weights(sh, P), thin=trim)
        i = int(np.argmin(np.hypot(u[:, 0] + .1, u[:, 1] - (low - 132.0 - 1.0))))
        g.add(SH._frame(P[i], N[i], np.array([0., 0, 1]))(bv * .66), bf, self.cells["button"].uv(bu), np.repeat(SH._nearest_weights(sh, P[i:i + 1]), len(bv), 0), thin=trim)

    def _skin(self, nm):
        st = self.st
        if st.sleeve == "long":
            return
        g = SH.Bag()
        if st.sleeve == "apart":
            with borrowed(st):
                cut = _halter(self.full.base.copy(), self.full.g[1], st)[1]
            v, f, w = _shoulder_skin(self.full, cut, nm)
            g.add(v, f, _skin_uv(v), w)
        else:
            for sd in (1, -1):
                v, f, w = _arm_skin(self.b, self.sh, sd)
                g.add(v, f, _skin_uv(v), w)
        self.parts.append(g.part("skin", "skin", nm, .0007, HD._face().ink))


# ---- 贴图 --------------------------------------------------------------------------------------------
def _neckline(c, sh, st):
    """敞开的 V 领边、肩缝、后领口的影子。照 shirt.py 衣身里的那一段。"""
    for sd in (1, -1):
        G, sg = sh.g[sd], 1 if sd > 0 else -1
        NK, NF, NR = SH.NK, SH.NF, SH.NR
        m = NF - NK
        at = lambda w, t=0: sh.q[[sh.at[int(i), t] for i in w]]
        edge = at(G["FU"][NR][:NK + 1])
        lip = [sh.q[[sh.at[int(i), 0] for i in r]] for r in G["lf"][:, :NK]]
        c.shape([np.concatenate([edge[:NK], lip[1][::-1]])], SH.DEEP, .55, .05)
        c.line([offset(edge, -sg * 1.9)], SH.SOFT, 1.3, .9, .22)
        c.seam(offset(edge, -sg * 2.35), .55, lit=0)
        c.sew(offset(edge, -sg * .42), .7)
        for p, w in ((at(G["FU"][NR][NK:]), -sg), (at(G["BU"][NR][:m + 1], 1), -sg)):
            c.line([p], SH.LINE, .08, .7)
            c.sew(offset(p, w * .35), .5)
        c.line([at([*G["BU"][NR][m + 1:]])], SH.FOLD, 1.6, .8, .3)


def _paint_body(mk, tree):
    """衣身。大半照 shirt.py，袖窿按有袖、无袖分开画。"""
    bare = mk.st.sleeve == "apart"
    sh, st, g = mk.sh, mk.st, mk.sh.g
    c = SH.Canvas(mk.cells["body"], SH.BASE)
    v = sh.base[sh.src]
    row = np.full(len(sh.base), 9.)
    for k in g.values():
        row[k["low"][:9]] = np.arange(9.)[:, None]
    deg, z, r = c.field(sh.q, np.stack([np.degrees(sh.off.angle(v)), v[:, 2], row[sh.src]], -1))
    w = 105.4 + st.lift
    c.lay(SH.SOFT, .70 * (1 - step(w - .5, w + 9, z)) + .40 * np.exp(-((deg - 92) / 24) ** 2) * (1 - step(120, 131, z)))
    cast, ao = c.cast(mk.cloth["body"], tree, lambda p: (p[..., 2] > 113) & (p[..., 1] < 6))
    if bare:                                                             # 整片铺一层淡影，折与折之间留出几道亮的，都从领结、腰头往外散
        c.lay(SH.SOFT, .35)                                              # 再深就比袖子暗一截，像背心套衬衫
        for x0, z0, x1, z1, u, k in GLEAM:
            c.shape([sh.poly("f", drop((x0, z0), (x1, z1), u, k))], SH.HI, .9, .55)
    c.lay(SH.FOLD, .85 * step(.30, .70, cast))
    c.lay(SH.DEEP, .7 * ao)
    c.lay(SH.FOLD, .60 * step(4.95, 4.2, r))                             # 鼓包底下往里收的斜面
    c.folds(sh.folds())
    c.lay(SH.DEEP, .9 * step(2.35, 1.9, r))
    _neckline(c, sh, st)
    for sd in (1, -1):
        G, sg = g[sd], 1 if sd > 0 else -1
        J = len(G["low"]) - 1
        at = lambda w, t=0: sh.q[[sh.at[int(i), t] for i in w]]
        hf = at([G["low"][J][SH.NF], *G["FU"][1:SH.NR + 1, SH.NF]])
        hb = np.concatenate([at([G["low"][J][SH.NF], *G["BU"][1:SH.NR, 0]]), at([G["BU"][SH.NR][0]], 1)])
        for p, k in ((hf, sg), (hb, -sg)):
            p = along(p, np.linspace(0, 1, 60))
            if not bare:                                                  # 压线在衣身这边
                c.line([p], SH.FOLD, .40, .55, .10)
                c.line([p], SH.LINE, .065, .8)
                c.sew(offset(p, k * .42), .5)
                continue
            # 包边压出来的一线影，外面跟着一道抻开的淡影
            c.line([offset(p, k * .74)], SH.FOLD, .42, .75, .07)
            c.line([offset(p, k * .64)], SH.LINE, .07, .75)
            c.line([offset(p, k * 1.5)], SH.SOFT, 1.0, .6, .3)
        if not bare:                                                      # 后袖窿夹进去的一条、腋窝
            c.line([along(hb[1:max(5, SH.NR * 2 // 3)], np.linspace(0, 1, 40))], SH.DEEP, .5, .5, .14)
            hole = np.concatenate([hb[1:4][::-1], hf[:4]])
            d = np.full(c.U.shape, 9., np.float32)
            b = c.box(hole, 2.4)
            d[b] = SH.near(np.stack([c.U[b].ravel(), c.V[b].ravel()], -1), hole).reshape(d[b].shape)
            c.lay(SH.DEEP, .55 * step(1.3, .1, d))
        c.seam(along(at(G["low"][4:, SH.NF]), np.linspace(0, 1, 40)), .5, .06, 0)
        if st.darts:                                                     # 一道长缝从腰走到肩，腰上两边各抻出一点影
            p = sh.line("f", ((sd * 4.8, w + .4), (sd * 5.5, w + 5), (sd * 6.8, w + 11.5), (sd * 7.1, w + 16.5), (sd * 6.2, w + 21.5)), 50)
            k = np.linspace(1, 0, 50)
            c.shape([SH.ribbon(offset(p, sd * .22), .5 * k + .02)], SH.FOLD, .5, .08)
            c.line([p], SH.LINE, .06, .38)
    _backseams(c, sh, st)
    for sd, k, a in ((1, .42, .75), (-1, .25, .45)):
        p = sh.line("f", ((1.30 * sd, 130.4 if st.with_bow else st.vee + 1.6), (1.30 * sd, 120), (1.30 * sd, w - 1.5)), 50)
        c.line([p], SH.FOLD, k, a, .06)
        c.line([p], SH.LINE, .10, .75 * a)
    for x, y, d in ((-1.35, 117.3, -2.6), (1.35, 114.0 if bare else 107.3, 2.4), (1.35, 122.4, 2.2)):
        c.fold(sh.poly("f", drop((x, y), (x + d, y - .35), (0, .24))), .50, .10, 1.4)
    if "pocket" in mk.info:                                               # 口袋落在衣身上的影
        p, rt, up = mk.info["pocket"]
        w, h, tip = SH.POCKET
        q = np.array([(-w / 2, h / 2), (-w / 2, -h / 2), (0, -h / 2 - tip), (w / 2, -h / 2), (w / 2, h / 2)]) + [-.05, -.12]
        c.shape([p + q[:, :1] * rt + q[:, 1:] * up], SH.DEEP, .60, .05)
    c.weave()
    return c


def _backseams(c, sh, st):
    """过肩横缝和后中的褶。"""
    x = 12.0 if st.sleeve == "apart" else 12.55
    line = lambda pts: sh.line("b", pts, 40)
    yoke = np.concatenate([line(((x, 128.9), (6.4, 128.85), (.02, 128.7)))[:-1], line(((-.02, 128.7), (-6.4, 128.85), (-x, 128.9)))])
    c.line([offset(yoke, -.30)], SH.FOLD, .55, .5, .10)
    c.seam(yoke, .9, .07, lit=.10)
    c.sew(offset(yoke, .42), .5)
    a = line(((.75, 128.6), (.75, 118), (.75, 104 + st.lift)))
    c.line([offset(a, .30)], SH.FOLD, .55, .5, .10)
    c.seam(a, .9, .08, lit=-.10)
    e = line(((-1.45, 128.6), (-1.4, 125.4), (-1.3, 121.2)))
    c.line([e], SH.LINE, np.linspace(.09, .01, len(e)), .85)


def _gather(c, sh):
    """过肩下面一排细褶，长短错开；前身肩缝下面也有一小排。"""
    rng = np.random.default_rng(4)
    for x in np.linspace(-9.6, 9.6, 25):
        L = rng.uniform(2.2, 7.5) * (1 - .4 * abs(x) / 10)
        c.fold(sh.poly("b", drop((x, 128.6), (x * 1.04 + rng.uniform(-.3, .3), 128.6 - L), (.17 + .02 * L, 0))), .72, .10, .8 + L * .22, .07)
    for s in (1, -1):
        for x in np.linspace(5.2, 10.2, 7):
            L = rng.uniform(1.8, 4.6)
            c.fold(sh.poly("f", drop((s * x, 133.2 - .16 * (x - 5) ** 1.4), (s * (x * 1.02), 133.0 - L - .2 * (x - 5)), (.18, 0))), .55, .08, .7 + L * .2, .07)


def _paint_sleeve(mk):
    sh, st = mk.full, mk.st
    c = SH.Canvas(mk.cells["sleeve"], SH.BASE)
    I = np.arange(len(sh.sq)).reshape(sh.sG[1].shape)
    P = sh.base[sh.sG[1]]
    n = I.shape[1] - 1
    ang = np.repeat(np.arange(n + 1)[None] * 360 / n, len(P), 0)
    x, a = c.field(sh.sq, np.stack([P[..., 0].ravel(), ang.ravel()], -1))
    short, apart = st.sleeve == "short", st.sleeve == "apart"
    e = st.reach if short else st.cuff_end - st.cuff_len
    lo = np.cos(np.radians(a)).clip(0) ** 1.5
    c.lay(SH.SOFT, (.75 * lo + (.25 * step(18, e, x) if short else .45 * step(e - 9, e, x))) * step(13, 19, x))
    c.folds(sh.folds(True))
    cap = along(sh.sq[I[0]], np.linspace(0, 1, 100))
    full = np.linspace(0, 1, 60)
    if not apart:
        c.lay(SH.DEEP, .60 * step(17.2, 14.8, x) * step(70, 30, np.minimum(a, 360 - a)))
        c.line([cap], SH.FOLD, .55, .5, .12)
        c.line([along(sh.sq[I[0, int(n * .62):]], np.linspace(0, 1, 40))], SH.DEEP, .9, .8, .12)
        c.line([cap], SH.LINE, .065, .8)
    if st.gathers:                                                       # 袖山抽褶
        for k in np.linspace(118, 242, 15):
            L = 2.6 + 2.4 * (np.sin(k * 1.7) * .5 + .5)
            c.fold(sh.poly("s", drop((13.6, k), (13.6 + L, k + 1.5), (0, 2.3))), .60, .08, .9 + L * .2, .07)
    for j, w in ((0, 1), (-1, -1)):                                      # 袖底缝
        p = sh.sq[I[:, j]]
        c.line([p], SH.LINE, .08, .7)
        c.sew(offset(p, .32 * w), .5)
    s = sh.map["s", 1]
    ring = lambda d: along(s(np.stack([np.full(60, e - d), np.linspace(.5, 359.5, 60)], -1)), np.linspace(0, 1, 120))
    if short:                                                            # 袖口折边
        c.lay(SH.HI, .5 * step(e - 2.1, e - 1.7, x))
        c.line([ring(2.42)], SH.FOLD, .34, .75, .07)
        c.line([ring(2.24)], SH.LINE, .065, .7)
        c.sew(ring(2.02), .8)
        c.line([ring(.05)], SH.FOLD, .20, .7, .04)
    else:
        c.lay(SH.DEEP, .75 * step(e - .65, e, x))
        for da, w in ((0, .07), (11, .05)):                              # 袖衩
            c.seam(along(s([(e, 246 + da), (e - 3.4, 246 + da), (e - 6.4, 246 + da)]), np.linspace(0, 1, 30)), .7, w, .08)
        c.seam(s([(e - 6.4, 246), (e - 6.9, 251.5), (e - 6.4, 257)]), .7, .05, 0)
    c.weave()
    return c


def _paint_trim(mk):
    """包边：一条平布，靠里一行针脚。"""
    c = SH.Canvas(mk.cells["trim"], "#FBFBFE")
    c.sew(np.stack([np.linspace(0, 6, 80), np.full(80, -.24)], -1), .8)
    c.lay(SH.SOFT, .9 * step(-.62, -.75, c.V))
    c.lay(SH.DEEP, .9 * step(-1.05, -1.3, c.V))
    return c


def _paint_throat(mk):
    """缺口往两边斜下去的是领子的前边：线上面是领面，白的；线底下是里头的门襟，暗一点。"""
    c, low = SH.Canvas(mk.cells["throat"], "#FBFBFE"), mk.st.throat - 132.0
    x = np.linspace(-3.8, 3.8, 81)
    edge = low - .12 - .62 * np.abs(x) ** 1.1
    under = step(-.05, .10, np.interp(c.U, x, edge) - c.V)
    c.lay(SH.SOFT, .95 * under)
    c.lay(SH.FOLD, .8 * under * step(.5, 1.6, np.abs(c.U)))
    c.lay(SH.SOFT, .7 * (1 - under) * step(2.4, 3.6, np.abs(c.U)))
    c.line([np.array([(.52, 0.), (.52, low - .3)])], SH.LINE, .09, .8)
    c.line([np.stack([x, edge], -1)], SH.LINE, .15, .95)
    c.line([np.stack([x, low + NOTCH(np.abs(x)) - .04], -1)], SH.LINE, .13, .9)
    return c


NOTCH = lambda x: .80 * x + .02 * x * x                                  # 领口缺口：离中线 x 厘米的地方比缺口底高多少
# 脖子前面的曲面：行是高度 132–139，列是离中线 0、0.6 … 3.6 厘米，值是前后位置（往前是负）
THROAT = RegularGridInterpolator((np.arange(0, 3.7, .6), np.arange(132, 139.1)), np.array([
    [-4.67, -4.66, -4.65, -4.63, -4.59, -4.55, -4.50], [-3.77, -3.76, -3.75, -3.76, -3.72, -3.67, -3.58], [-2.80, -2.84, -2.88, -2.87, -2.78, -2.69, -2.59], [-1.92, -1.96, -2.00, -1.90, -1.74, -1.54, -1.33],
    [-1.31, -1.31, -1.30, -1.10, -.87, -.52, -.04], [-.89, -.86, -.78, -.52, -.07, .58, 1.87], [-.72, -.66, -.51, -.22, .37, 1.43, 2.75], [-.74, -.67, -.48, -.17, .41, 1.82, 3.2]]).T, bounds_error=False, fill_value=None)

CREST = ((907, 347), (923.5, 418), 32, 5.2)                             # 设定图正面（mid_f.jpg）袖章外沿那条斜线的两头，校徽从这条线往里占多少像素，最外面多宽是袖章的墨线（不要，不然顶上那根尖镜过去变成两根）


def _crest():
    """袖章上的校徽：设定图正面只露出靠前的半个，按外沿那条斜线扶正，另一半照着镜过去。返回 (不透明度, 高, 宽)，厘米。"""
    from PIL import Image
    from scipy.ndimage import gaussian_filter, label, map_coordinates
    a = np.asarray(Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "art/chatgpt/mid_f.jpg")).convert("RGB"), np.float32) / 255
    (x0, y0), (x1, y1), w, rim = CREST
    t, u = np.meshgrid(np.linspace(0, 1, 8 * (y1 - y0)), np.linspace(-w, -rim, int(8 * (w - rim))), indexing="ij")
    y = y0 + (y1 - y0) * t + u * (x1 - x0) / (y1 - y0)
    m = map_coordinates(a.min(2), [y, x0 + (x1 - x0) * t + u], order=3)
    m = np.clip((m - .50) / .22, 0, 1) * ((t > .30) | (u > -11))                 # 左上角是袖章上沿的蓝线，不要
    lab, n = label(m > .5)
    big = np.bincount(lab.ravel(), minlength=n + 1)
    m = gaussian_filter(np.where(np.isin(lab, np.flatnonzero(big < 260)[0:]) & (lab > 0), 0, m), .8)
    return np.concatenate([m, m[:, ::-1]], 1), (y1 - y0) / 16.53, 2 * (w - rim) / 16.53 * 1.12


def _paint_armband(mk):
    """黑袖章：上沿一线白、一道细蓝线，下面一道细蓝线、一道白边，正外侧一枚白线绣的校徽。u 是绕手臂的弧长（负的），v 是剖面走过的长度（负的）。"""
    from scipy.ndimage import map_coordinates
    c = SH.Canvas(mk.cells["armband"], "#363748")
    y, s = mk.info["armband"]
    U, V = -c.U, -c.V
    top, bot, end = y[2], y[6], y[8]                                      # 上沿、黑布下沿、白边下沿
    c.lay("#4A4B60", .8 * step(.55, .95, np.cos((U / s[-1] - .42) * 2 * np.pi)))
    for u, d, L in ((.13, .5, 3.4), (.31, -.4, 2.6), (.66, .5, 3.0), (.88, -.5, 2.8)):       # 布面几道浅折
        p = SH.leaf((-s[-1] * u, -(top + .9)), (-(s[-1] * u + d), -(top + .9 + L)), .55, .1)
        c.fold(p, .55, .2, 0, .10, "#232430")
    blue, white = "#90C1F2", "#F8F8FF"
    mid = lambda a, b_: step(a - .02, a + .02, V) * step(b_ + .02, b_ - .02, V)
    c.lay(white, mid(top - .22, top + .12))
    c.lay("#232430", mid(top + .12, top + .20))
    c.lay(blue, mid(top + .20, top + .42))
    c.lay(blue, mid(bot - .50, bot - .22))
    c.lay("#232430", mid(bot - .22, bot - .02))
    c.lay(white, mid(bot - .02, y[-1] + 1))
    c.lay("#C9C6E2", .9 * mid(bot - .02, bot + .20) + .8 * step(end + .15, end + .5, V))
    c.lay("#14141D", .9 * step(top - .25, top - .45, V))
    e = np.linspace(0, s[-1], 200)
    c.sew(np.stack([-e, np.full(200, -(end - .22))], -1), .8)
    m, h, w = _crest()
    q = [((V - (top + bot) / 2) / h + .5) * (m.shape[0] - 1), ((U - s[-1] * 152 / 360) / w + .5) * (m.shape[1] - 1)]
    c.lay("#F4F2FD", map_coordinates(m, q, order=1, mode="constant") * (abs(V - (top + bot) / 2) < h / 2))
    return c


def _ramp(st):
    """白布上画好的明暗换成这块布自己的颜色：按亮度查表。"""
    key = np.array([rgb(k) for k in (SH.LINE, SH.DEEP, SH.FOLD, SH.SOFT, SH.BASE, SH.HI)])
    c, d, n = rgb(st.cloth), rgb(st.crease), rgb(st.seam)
    to = np.array([n, d, c + (d - c) * .40, c + (d - c) * .16, c, c + (1 - c) * .55])
    lum = key @ [.3, .4, .3]

    def f(img):
        y = img @ np.array([.3, .4, .3])
        y = np.clip(y, lum[0] * .6, 1)
        out = np.stack([np.interp(y, lum, to[:, k]) for k in range(3)], -1)
        return out * np.minimum(y / lum[0], 1)[..., None]
    return f


def _paint(mk, path):
    from PIL import Image
    st, by = mk.st, {p.name: p for p in mk.parts}
    img = np.broadcast_to(rgb("#F0F0F8"), (SH.SIZE, SH.SIZE, 3)).copy()
    tree = SH._tree([by[k] for k in ("collar", "bow") if k in by])
    body = _paint_body(mk, tree)
    if st.gathers:
        _gather(body, mk.sh)
    r = mk.info["roll"]
    todo = [body, _paint_sleeve(mk), SH._paint_placket(mk, tree), SH._paint_button(mk), SH._paint_collar(mk), _paint_trim(mk),
            SH._paint_inside(mk.cells["collar_in"], "#C4C6E0", "#9A9FC6", (r - .2, r - 2.5)), SH.Canvas(mk.cells["dark"], "#B4B7D4")]
    todo += [paint(mk) for k, paint in (("cuff", SH._paint_cuff), ("pocket", SH._paint_pocket), ("throat", _paint_throat)) if k in mk.cells]
    for c in todo:
        c.put(img)
    img = _ramp(st)(img)
    if st.rim:
        c = SH.Canvas(mk.cells["dark"], st.rim)
        c.put(img)
    for k, paint in (("badge", SH._paint_badge), ("armband", _paint_armband)):
        if k in mk.cells:
            paint(mk).put(img)
    Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype(np.uint8)).save(path)
    return path


def _paint_bow(mk, path):
    """shirt.py 的领结深色里掺了固定的蓝；别的颜色的结把那几档蓝换成自己的深色。"""
    st, was = mk.st, SH.mix
    if st.tie == "ribbon":
        own = {"#6C92EC": was(st.bow_deep, st.bow_ink, .15), "#4A72D0": was(st.bow_deep, st.bow_ink, .45), "#2F54AE": was(st.bow_deep, st.bow_ink, .75)}
        SH.mix = lambda a, b, t: was(a, own.get(b, b), t)
    try:
        return SH._paint_bow(mk, path)
    finally:
        SH.mix = was


# ---- 对外 --------------------------------------------------------------------------------------------
_cache = {}
NAMES = {"shirt": "blouse", "sleeves": "blouse_sleeves", "badge": "blouse_badge", "collar": "blouse_collar",
         "bow": "blouse_bow", "skin": "blouse_skin"}
MATS = {"shirt": "blouse", "bow": "blouse_bow", "skin": "skin"}


def _make(b=None, st=None):
    b, st = b or B.Body(), st or Style()
    key = (b.torso.tobytes(), b.neck.tobytes(), b.arm.tobytes(), repr(sorted(b.joints.items())), repr(st))
    if key not in _cache:
        _cache.clear()
        _cache[key] = Make(b, st)
    return _cache[key]


def _whole(b, st, then):
    with density(st or Style()):
        return then(_make(b, st))


def build(b=None, st=None):
    """返回 [Part]：blouse（衣身，连着的袖子也在里面）、blouse_collar，按款式还有 blouse_sleeves（分体袖连袖章）、blouse_badge、blouse_bow、blouse_skin。"""
    return [replace(p, name=NAMES[p.name], mat=MATS[p.mat]) for p in _whole(b, st, lambda mk: mk.parts)]


def mats(texdir, st=None, b=None):
    """{"blouse", "blouse_bow"}；肩膀和手臂用 hands 的 "skin"。"""
    os.makedirs(texdir, exist_ok=True)

    def draw(mk):
        out = {"blouse": PT.Mat(mk.st.white, mk.st.white_shade, _paint(mk, texdir + "/blouse.png"))}
        if mk.st.with_bow:
            out["blouse_bow"] = PT.Mat("#FFFFFF", mk.st.bow_shade, _paint_bow(mk, texdir + "/blouse_bow.png"))
        return out
    return _whole(b, st, draw)


SHORT = ((12, .75), (15, 1.0), (18, 1.45), (21, 1.95), (24, 2.45), (28, 3.0))
BALLOON = ((12, .9), (14, 1.45), (18, 1.75), (24, 2.0), (30, 2.7), (35, 3.7), (39, 4.6), (42.5, 5.0), (45, 4.5), (47, 3.1), (48.4, 1.6), (49.4, .5), (52, .3))
FULL = ((12, .8), (15, .95), (20, 1.15), (26, 1.4), (31, 1.6), (35, 2.2), (39, 3.1), (42.5, 3.7), (45, 3.4), (47, 2.4), (48.4, 1.3), (49.4, .5), (52, .3))
CHATGPT = Style(sleeve="apart", with_pocket=False, with_badge=False, darts=True, armband=True, lift=7.0, ease=.66, pouch=.34, fold=.6, shoulder=.25, tail=1.06, vee=133.5, throat=135.5, bow_z=132.4,
                strap=((120.5, 15.2), (122.5, 14.5), (124.5, 13.8), (127.0, 13.2), (130.0, 12.7), (132.0, 12.5), (133.5, 12.1), (135.0, 10.6), (137.0, 9.0)), back=1.2,
                cuff_end=53.6, cuff_len=4.6, buttons=(127.6, 122.9, 118.2, 114.4), bow_size=.93,
                cloth="#FBFAFF", crease="#B3A9DA", seam="#7D74A6", white_shade="#DED8F0", white_ink="#4E4870",
                bow="#B2D7F7", bow_deep="#97C5F4", bow_shade="#B4C2F0")
SUMMER = Style(sleeve="short", puff=SHORT, under=.35, shoulder=1.2)
WEAR = {
    "chatgpt": CHATGPT,
    "student_summer_f": SUMMER,
    "student_summer_m": replace(SUMMER, with_bow=False),                 # 领带用 tie.py
    "crowd_girl_c": replace(SUMMER, fine=False),
    "baker": Style(fine=False, puff=BALLOON, under=.40, shoulder=1.0, with_bow=False, with_pocket=False, with_badge=False, gathers=True, vee=132.7,
                   cuff_end=54.2, cuff_len=4.8, buttons=(130.9, 127.4, 122.4, 117.4, 112.4, 107.8),
                   cloth="#F8F1EA", crease="#CBB3A8", seam="#8E7468", white_shade="#D8C8CE", white_ink="#5E4A48"),
    "accessory_owner": Style(fine=False, tie="ribbon", puff=FULL, with_pocket=False, with_badge=False, shoulder=1.0, cuff_end=54.2, cuff_len=4.8, bow_size=1.0,
                             cloth="#D9CCEE", crease="#A590CC", seam="#6A5590", white_shade="#DCD7EE", white_ink="#4A3A68",
                             bow="#A98CCB", bow_deep="#9273BC", bow_shade="#B7AEDD", bow_ink="#4A3570"),
}
