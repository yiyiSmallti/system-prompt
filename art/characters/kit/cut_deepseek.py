"""DeepSeek 的长卷发：从鲸鱼帽子里出来，根部深靛蓝、梢子亮青蓝。齐眉的刘海、脸两边垂到胸前的两股、背后和两侧的细密长卷发、帽顶穿出来的大弯呆毛。

头发是原画里一层层拆出来的弯片（art_deepseek.py），做法和 cut_claude.py 一样：刘海一片，脸边左右各一片，它们的外缘往后翻、接到帽子里子上；
长发左右各一圈，从背后正中绕过外侧、前沿再折回里面，转过去的地方换成正对那一边的画；外轮廓上再立几片散开的卷。呆毛是实心的带子，花纹从画上顺着弯取下来。
单位厘米，坐标 (x, d, z)，下巴尖 z = 0，d 朝前。帽子的大小在 art_deepseek.CAP，头发靠它收在帽子里，改了帽子头发跟着变。

    build(b=None, st=Style()) -> [hair_base, hair_front, hair_long, hair_ahoge]
    mats(texdir, st=Style()) -> {"hair_deepseek": Mat}
"""
import functools
import math
import os
from contextlib import contextmanager
from dataclasses import dataclass
from types import SimpleNamespace

import numpy as np
from scipy.interpolate import PchipInterpolator, RegularGridInterpolator
from scipy.ndimage import binary_closing, binary_erosion, gaussian_filter, gaussian_filter1d, map_coordinates, median_filter, zoom

import art_deepseek as ART
import hair as HR
import head as H
import locks as LK
import mesh
import project as PJ
import wear as W
from cut_claude import ribbon, solid_normals
from hair import CHIN, smooth, unit
from parts import Mat

MAT = "hair_deepseek"


@dataclass(frozen=True)
class Style:
    shade: str = "#CBCDEE"               # 背光面（乘在贴图上）
    under: str = "#A3A6D2"               # 压在底下的地方再乘上这个
    ink: str = "#1B2259"
    ink_w: float = .0007
    size: tuple = (4096, 2048)


HOODED = Style()
BATTLE = Style()                         # 战斗服换上自己那份发型以前先借这一套


NAVY = (.12, .15, .38)


@contextmanager
def navy():
    """project 里自己剪出来的边补的是橙发的墨线，这里换成深蓝的。"""
    old, PJ.INK = PJ.INK, NAVY
    try:
        yield
    finally:
        PJ.INK = old


# ---- 帽子里面 -----------------------------------------------------------------------------------------
def lining(gap=1.15):
    """帽子的面往里让 gap 厘米：头发往后接到这里为止，不从布里戳出来。"""
    q = ART.cap()[::-1]
    t = [[z, max(f - gap, c + .3), max(w - gap, .6), min(b + gap, c - .3), c] for z, w, c, f, b, _ in q if z < 25.2]
    return HR.Shell(np.array(t + [[25.7, .8, 1.6, -3.4, -1.0], [25.95, -1.0, 0, -1.0, -1.0]]))


def rim(z):
    """帽口在这个高度离中线多远、多深。"""
    return tuple(np.interp(-np.asarray(z, float), -ART.MOUTH[:, 2], ART.MOUTH[:, k]) for k in (0, 1))


class Under(HR.Field):
    """帽口后面的地方：离帽子的面至少多远才算没戳出来。给 skin 的 clear 用。"""

    def __init__(self):
        self.hood = lining(0.0)

    def sd(self, q):
        d, n = self.hood.sd(q)
        x, far = rim(q[:, 2])
        free = (q[:, 1] > far + .1) & (np.abs(q[:, 0]) < x + .1) & (q[:, 2] < 22.3) | (q[:, 2] < -7)
        return np.where(free, 9.0, -d), -n


# 贴着头的底，只管从缝里看过去不露头皮：高度、前缘、半宽、后缘、最宽处的深度
SCALP = np.array([
    [-6, 4.0, 7.4, -9.6, -2.0], [-2, 5.4, 8.2, -11.0, -1.8], [1, 7.0, 8.9, -12.4, -1.6], [4, 8.6, 9.4, -13.0, -1.6], [7, 8.9, 9.1, -13.2, -1.5], [9.5, 9.1, 9.0, -13.2, -1.5], [12, 9.1, 8.8, -13.0, -1.5], [14.2, 8.8, 8.5, -12.5, -1.45],
    [16.2, 7.6, 8.1, -11.7, -1.35], [18, 6.6, 7.4, -10.4, -1.15], [19.4, 5.2, 6.0, -9.0, -.9], [20.6, 4.0, 4.6, -7.4, -.6], [21.5, 2.9, 3.3, -5.6, -.28], [22.1, 1.8, 2.1, -3.6, -.1], [22.5, .9, .9, -1.6, -.1], [22.65, -.1, 0, -.1, -.1]])
HAIRLINE = ((0, 18.6), (35, 17.4), (55, 14.4), (70, 10.0), (84, 5.0), (105, 0.0), (130, -4.0), (180, -4.6))      # 方位 -> 底铺到多低


def base():
    """贴头的一层底，花纹借长发根部那一段。"""
    sh, rows, cols = HR.Shell(SCALP), 9, 32
    low = PchipInterpolator(*zip(*HAIRLINE))
    az, v = (a.ravel() for a in np.meshgrid(np.linspace(-180, 180, cols + 1), np.linspace(0, 1, rows + 1)))
    r0 = np.interp(low(np.abs(az)), sh._q[:, 0], sh._r)
    p = sh.base(np.abs(az), r0 + (sh.n - 1.0005 - r0) * (1 - v) ** 1.25)
    p[:, 0] = np.abs(p[:, 0]) * np.where(az < 0, -1, 1)
    img = ART.LONG_B.img[6:230, 400:850]
    img = np.concatenate([img, np.ones((*img.shape[:2], 1), np.float32)], -1)
    u = np.abs((az + 180) / 360 * 4 % 2 - 1)                                       # 绕一圈来回用四遍，接缝对得上
    j = (rows // 2) * (cols + 1) + cols // 2
    fr = HR.Frame(sh, np.stack([np.interp(np.linspace(0, 1, 12), np.linspace(0, 1, rows + 1), p[cols // 2::cols + 1][:, k]) for k in range(3)], -1))
    m = dict(name="base", key="base", piece=LK.Piece("base", img, np.zeros(97), np.ones(97), own=True), v=p, f=LK.lattice(rows, cols, p, sh.sd(p[j][None])[1][0]), xv=np.stack([.02 + .96 * u, .02 + .96 * v], -1), u=v, frame=fr, width=30.0,
             grid=(rows + 1, cols + 1), layer="top", inner=np.interp(p[:, 2], (3, 9), (.1, 1)), dim=np.interp(p[:, 2], (3, 9), (1, .55)))      # 脖子两边露得出来，和长发一样亮；往上才是帽子里的暗处
    m["n"] = sh.sd(p)[1]
    return m


# ---- 刘海和脸边两股 -----------------------------------------------------------------------------------
# 脸边那两股：高度、靠脸那条边多深、外缘多深。上面外缘压到帽口底下，下巴以下从帽领前面搭到胸口
SIDE = np.array([[-11, 13.2, 11.8], [-8, 11.8, 10.2], [-5, 9.9, 8.0], [-3, 8.2, 6.4], [-1, 6.9, 4.8], [1, 6.0, 3.4], [4, 5.3, 2.2], [6, 5.2, 1.3], [8, 5.4, .5], [10, 5.9, -.4], [11.5, 6.2, -1.2], [13, 6.5, -1.5], [14.5, 6.9, -1.0],
                 [16, 7.0, -.1], [17.5, 7.0, .8], [19, 6.5, 2.0], [20.5, 5.4, 3.4], [22, 4.0, 3.2]])
FRINGE = ((3, 5, 7, 9, 11, 13, 15, 16.7, 18.1, 19.3, 20.4, 21.3, 22, 22.6), (9.4, 9.8, 10.2, 10.5, 10.7, 10.7, 10.4, 9.9, 9.1, 8.1, 6.8, 5.4, 4.2, 3.0))      # 刘海正中：高度、多深


def fringe(P, T=None):
    """刘海那一整片：正中鼓在额前，往两边弯下去，外缘收到帽檐里面。"""
    x, z = np.abs(P[:, 0]), P[:, 2]
    rx, rd = rim(z)
    X, side = np.where(z > 11.5, np.maximum(rx, 2.4), 11.5), np.where(z > 11.5, rd - np.interp(z, (11.5, 16, 19), (.8, 1.1, 1.8)), np.interp(z, (3, 11.5), (2.4, -1.4)))
    f = np.interp(z, *FRINGE)
    return f - (f - side) * np.clip(x / X, 0, 1.25) ** 2.6


def swoop(side):
    """从靠脸那条边往后绕四分之一圈到外缘；眼睛以上压在刘海底下半厘米。"""
    f = PchipInterpolator(SIDE[:, 0], SIDE[:, 1:])

    def depth(P, T):
        z = np.clip(P[:, 2], SIDE[0, 0], SIDE[-1, 0])
        t, (a, b) = T if side > 0 else 1 - T, f(z).T
        d = b + (a - b) * (1 - t ** 1.7)
        return d + (np.minimum(d, fringe(P) - .6) - d) * smooth((z - 7.5) / 2.5)
    return depth


def tidy(m, far=3.2, below=10.5, top=99):
    """眼睛以下轮廓忽然变宽、变窄的地方，两行点之间会拉出又长又斜的面，横在脸前面像飘着一根丝：去掉。top 以上的面整个不要（压在刘海底下）。"""
    v = m["v"]
    keep = [f for f in m["f"] if v[f, 2].mean() < top and (v[f, 2].mean() > below or max(np.linalg.norm(v[a] - v[b]) for a, b in zip(f, [*f[1:], f[0]])) < far)]
    used = np.unique(np.concatenate(keep))
    new = np.cumsum(np.isin(np.arange(len(v)), used)) - 1
    return dict(m, f=[[int(new[i]) for i in f] for f in keep], **{k: m[k][used] for k in ("v", "xv", "u", "side")})


def covered(m):
    """眼睛以下立绘里两股有几处盖在刘海上：和整幅正面比，像两股的那些像素从刘海上抠掉。"""
    img = m["piece"].img.copy()
    (g, q), (h, w) = m["grid"], img.shape[:2]
    at = np.median(((ART.VIEW.px(g.reshape(-1, 3)) - ART.AT) * ART.K - q.reshape(-1, 2) * [w - 1, h - 1]), axis=0).round().astype(int)
    lock = np.max([ART.SIDES.cut(n, inset=0, line=0)[1] for n in ("side_l", "side_r")], axis=0)
    off = [gaussian_filter(np.abs(ART.FRONT.img - a.img).mean(-1), 5) for a in (ART.BANGS, ART.SIDES)]
    level = ART.VIEW.base(np.stack([np.full(len(lock), 627.0), np.arange(len(lock))], -1) / ART.K + ART.AT)[:, 2]
    gone = gaussian_filter(((off[1] < off[0]) & (lock > .4) & (level < 12)[:, None]).astype(np.float32), 1.5)
    x, y = np.clip(np.arange(w) + at[0], 0, lock.shape[1] - 1), np.clip(np.arange(h) + at[1], 0, lock.shape[0] - 1)
    img[..., 3] *= 1 - gone[np.ix_(y, x)]
    m["piece"].img = img
    return m


def tuck(m, hat, gap=.5):
    """铺完再一个点一个点地查一遍：帽口后面的点离帽布不到 gap 的往里收。下巴以下已经在帽子外面，不动。"""
    def into(v):
        for _ in range(4):
            d, n = hat.sd(v)
            v = v + n * (np.clip(gap - d, 0, 1.5) * smooth((v[:, 2] - .5) / 3))[:, None]
        return v
    G, q = m["grid"]
    return dict(m, v=into(m["v"]), grid=(into(G.reshape(-1, 3)).reshape(G.shape), q))


def front(sk):
    """正面三片。刘海整片搭在两股外面，两片哪儿都不互相穿；眼睛以下画里是两股压着刘海，被压住的像素直接抠掉。"""
    hat = Under()
    firm = lambda G: smooth((G[..., 2] - .5) / 3)                                   # 下巴以下在脖子前面，不拿头去顶
    L, R = (tidy(ART.SIDES.skin("side_" + s, swoop(k), rows=34, cols=8, clear=((sk, .35), (hat, 1.0)), firm=firm, wide=30, soft=14, layer="side"), top=13) for s, k in (("l", 1), ("r", -1)))
    B = tidy(ART.BANGS.skin("hair", fringe, rows=24, cols=30, clear=((sk, .5), (hat, 1.0)), wide=30, soft=10, key="bangs", layer="bang", cut=dict(inset=0, line=0)))
    B = dict(covered(B), name="bangs")
    L, R, B = (tuck(m, hat, k) for m, k in ((L, 1.05), (R, 1.05), (B, .5)))
    back = [PJ.seam(m, i, lining(1.9), 13.5, .5, gap=-.1, back=5.5, cols=5, tip=6) for m, i in ((L, 1), (R, 0))]
    back += [PJ.seam(dict(B, name="bang_" + s, key="bang_" + s), i, lining(), 22.2, 10.5, gap=-.1, back=5.5, cols=4, tip=2) for s, i in (("l", 1), ("r", 0))]      # 刘海外缘到帽檐里面
    return [flank(m) for m in back] + [L, R, B]


# 侧面图里眼睛那一块（头坐标：深、高）：颜色和头发一样深，取色时绕开
EYES = ((3.6, 4.6), (12.5, 4.6), (12.5, 10.6), (3.6, 10.6))


@functools.lru_cache(None)
def profile(s):
    """侧面图上帽口露出来的头发和它占的地方。"""
    a = getattr(ART, "HEAD_" + s.upper()).img
    r, g, b = np.moveaxis(a, -1, 0)
    ok = (b - r > .16) & (r < .50) & (b < .86) & (b - g > .08)
    ok &= ~W.polygon(ok.shape, [tuple(p) for p in ART.HEAD[s].px(np.array([[0, d, z] for d, z in EYES], float))])
    ok = binary_closing(binary_erosion(ok, iterations=1), iterations=4)
    return W.spread(a, ok), gaussian_filter(ok.astype(np.float32), 5)


def flank(m):
    """往后翻的那一条是从边上几列像素拉出来的，从侧面看一片糊：换成侧面图上同一处的头发，深浅对回正面这张。"""
    img = zoom(m["piece"].img, (3, 3, 1), order=1)
    h, w = img.shape[:2]
    S = max(h, w)
    f = np.array([list(q) + [-1] * (4 - len(q)) for q in m["f"]])
    v, t = m["v"], np.concatenate([f[:, :3], f[f[:, 3] >= 0][:, [0, 2, 3]]])
    N, fn = np.zeros_like(v), np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    for i in range(3):
        np.add.at(N, t[:, i], fn)
    R, C, P, N = W.texels(v, unit(N), np.stack([m["xv"][:, 0] * w / S, 1 - m["xv"][:, 1] * h / S], -1), f, S)
    on = (R < h) & (C < w)
    R, C, P, N = R[on], C[on], P[on], N[on]
    for s, k in (("l", 1), ("r", -1)):
        a = np.clip((np.abs(N[:, 0]) - .62) / .2, 0, 1) * smooth((P[:, 2] - 7) / 2.5) * (P[:, 0] * k > 2.5)
        hair, ok = profile(s)
        q = ART.HEAD[s].px(P)
        a = a * smooth((map_coordinates(ok, [q[:, 1], q[:, 0]], order=1) - .4) / .4)
        go = a > .01
        if go.sum() < 50:
            continue
        c = np.stack([map_coordinates(hair[..., i], [q[go, 1], q[go, 0]], order=1, mode="nearest") for i in range(3)], -1)
        old = img[R[go], C[go], :3]
        c = np.clip(c * (np.median(old, 0) / np.maximum(np.median(c, 0), .05)), 0, 1)
        img[R[go], C[go], :3] = old + (c - old) * a[go][:, None]
    m["piece"].img = img
    return m


# ---- 从帽子下沿出来的长发 -----------------------------------------------------------------------------
# 外轮廓照四张长发量的（连翘出来的卷一起算）：高度、半宽、最后面多深；最宽处多深、前沿多深、里面那层离外层多厚、里面那层到 |x| 多少为止
OUT = np.array([
    [13, 11.2, 13.4, -7.6, -4.4, 2.4, 7.8], [11, 11.7, 14.0, -8.0, -4.9, 2.5, 7.7], [9, 12.2, 14.4, -8.4, -5.4, 2.6, 7.6], [6, 12.4, 14.6, -8.6, -5.8, 3.0, 7.5], [3, 12.8, 14.8, -8.8, -6.4, 3.0, 7.0], [0, 13.6, 14.8, -8.8, -7.0, 3.2, 7.4], [-3, 15.2, 14.4, -8.8, -7.3, 3.0, 11.0], [-5, 17.6, 14.6, -8.9, -7.5, 2.8, 13.0], [-6.5, 19.8, 15.6, -9.2, -7.7, 2.8, 13.6],
    [-8, 21.4, 17.2, -9.8, -7.9, 3.0, 14.0], [-10, 23.2, 19.4, -10.8, -8.4, 3.2, 14.6], [-12, 24.8, 21.2, -11.8, -9.0, 3.4, 15.2], [-15, 26.8, 23.4, -12.9, -10.0, 3.8, 16.0], [-18, 28.6, 25.2, -13.9, -10.8, 4.0, 16.8], [-22, 30.2, 26.6, -14.4, -11.2, 4.2, 17.6],
    [-27, 32.0, 27.8, -14.8, -11.4, 4.2, 18.4], [-33, 34.0, 28.7, -15.0, -11.4, 4.2, 19.0], [-39, 34.9, 29.2, -15.2, -11.2, 4.2, 19.0], [-44, 33.8, 28.6, -15.2, -11.0, 4.0, 18.4], [-49, 30.6, 27.6, -15.0, -11.0, 3.6, 17.4], [-54, 26.4, 25.6, -14.8, -11.4, 3.2, 16.0], [-60, 21.6, 23.2, -14.6, -12.0, 2.8, 14.6], [-64, 18.0, 21.6, -14.6, -12.4, 2.4, 13.6]])
_out = PchipInterpolator(OUT[::-1, 0], OUT[::-1, 1:])
FREE = PchipInterpolator((-12, 4.0, 5.5, 8, 11, 16, 22, 30, 38, 46, 53, 58, 62, 66), (0, 0, .5, 1.7, 2.8, 3.8, 4.6, 5.4, 6.0, 6.0, 5.0, 3.0, .8, 0))      # 往下几厘米 -> 外轮廓上散开的卷伸出去多少；大面要收进来这么多
LEVELS = np.arange(13.0, -62.1, -1.0)
KNOT = (0, .56, .66, 1)                  # 一圈里：背后正中、外侧、前沿、折回里面到头


@functools.lru_cache(None)
def loops():
    """每个高度的横截面（左半边）：(高度, 列, 2) 的 (|x|, d)。"""
    out, e = [], 2 / 2.35
    for z in LEVELS:
        S, B, D, F, thick, stop = _out(z)
        S, B = S - FREE(-z), B - FREE(-z) * .92
        a = np.linspace(0, math.pi / 2, 90)
        outer = np.stack([S * np.sin(a) ** e, D - (B + D) * np.cos(a) ** e], -1)
        b = np.linspace(0, math.pi, 24)[1:-1]
        turn = np.stack([S - thick / 2 * (1 - np.cos(b)), D + (F - D) * np.sin(b)], -1)
        s, r = S - thick, B - thick
        inner = np.stack([s * np.sin(a[::-1]) ** e, D - np.maximum(r + D, .5) * np.cos(a[::-1]) ** e], -1)
        inner = inner[inner[:, 0] >= min(stop, s - 1)]
        out.append(np.concatenate([_even(q, n) for q, n in ((outer, 37), (np.concatenate([outer[-1:], turn, inner[:1]]), 8), (inner, 23))])[[*range(36), *range(37, 44), *range(45, 68)]])
    Q = gaussian_filter1d(np.array(out), 1.0, axis=1, mode="nearest")
    Q[:, 0, 0] = 0
    return gaussian_filter1d(Q, 1.3, axis=0, mode="nearest")


def _even(P, n):
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    return np.stack([np.interp(np.linspace(0, s[-1], n), s, P[:, k]) for k in range(P.shape[1])], -1)


COLS = loops().shape[1]
_s = np.linspace(0, 1, COLS)
AT = (35 / (COLS - 1), 43 / (COLS - 1))      # 外侧到头、前沿折回来的那两列


def bell():
    """左右各一圈。背后、外侧、里面分别是背面、侧面、正面那张画，拐角按朝向混过去。"""
    at, out = RegularGridInterpolator((-LEVELS, _s), loops()), []
    for name, side, art, inner in (("bell_l", 1, ART.LONG_L, "in_l"), ("bell_r", -1, ART.LONG_R, "in_r")):
        def grid(s, t, side=side):
            top = np.interp(s, (0, .3, AT[0], 1), (.5, 2.5, 10.0, 12.6))                  # 后脑勺那边藏在帽子里，不用铺到顶；里面那层要铺到两股后头
            z = top + (LEVELS[-1] - top) * t ** 1.12
            p = at(np.stack([np.clip(-z, -LEVELS[0], -LEVELS[-1]), np.clip(s, 0, 1)], -1))
            return np.stack([side * p[:, 0], p[:, 1], z], -1)
        arts = [(art, ["hair"], 1.0), (ART.LONG_B, ["hair"], 1.0), (ART.LONG_IN, [inner], 1.0)]

        def keep(P, s, t):
            """里面那层比画的短一截，和背后、侧面的下摆接上；往里到头的那条边也顺着发丝剪。"""
            tip = P[:, 2] + np.interp(s, (0, AT[0] - .1, AT[0], AT[1], 1), (90, 64, 59, 57, 55))
            stop = np.interp(-P[:, 2], -OUT[:, 0], OUT[:, 6])
            return np.minimum(np.where(s > AT[1], np.abs(P[:, 0]) - stop - 1.0, 9), tip), np.where(s > AT[1], np.where(tip < 6, 2.4, 1.0), 2.4)
        m = PJ.band(grid, arts, name, rows=44, cols=34, size=(1180, 1300), up=lambda s: np.full_like(s, .12), keep=keep)
        m["piece"].img[:, :6] = m["piece"].img[:, 6:7]                                # 背后那张画正中有一道暗线，左右两半各取到半道
        out.append(m)
    return out


# 立着的卷，一边几片：朝哪个方向（0 正后方，90 正侧面，再大就偏前；不放在 0 上，不然从背后看是一条竖线），取哪张画的哪一头，长在哪一段上（|x| 占半宽几成，从 到），从多高到多高
CURLS = ((17, "own_side", (.12, .45), (-7, -60)), (28, "far_back", (.3, .8), (-6, -58)), (58, "own_back", (.6, 1), (-5, -56)), (90, "own_back", (.7, 1), (-4, -56)), (112, "own_in", (.8, 1), (-5, -60)))


def curls():
    """外轮廓上散开的卷：从侧面看过去它正好在轮廓线上。"""
    Q, z, out = loops()[LEVELS < -4], LEVELS[LEVELS < -4], []
    source = {("side", 1): (ART.LONG_L, "hair", 1), ("side", -1): (ART.LONG_R, "hair", -1), ("back", 1): (ART.LONG_B, "hair", -1), ("back", -1): (ART.LONG_B, "hair", 1), ("in", 1): (ART.LONG_IN, "in_l", 1), ("in", -1): (ART.LONG_IN, "in_r", -1)}
    S = Q[..., 0].max(1)[:, None]
    for s, sd in ((1, "l"), (-1, "r")):
        for i, (a, src, (lo, hi), (top, low)) in enumerate(CURLS):
            whose, _, kind = src.partition("_")
            go = np.array([math.sin(math.radians(a)), -math.cos(math.radians(a))])
            far = np.where((Q[..., 0] >= lo * S) & (Q[..., 0] <= hi * S), Q @ go, -1e3)
            foot = gaussian_filter1d(Q[np.arange(len(Q)), far.argmax(1)], 3, axis=0, mode="nearest")
            foot += go * (gaussian_filter1d(far.max(1), 1.5, mode="nearest") - foot @ go)[:, None]
            ext = FREE(-z) * smooth((z - low) / 7) * smooth((top - z) / 4)
            r = np.flatnonzero((z <= top) & (z >= low - 1))
            r = slice(r[0], r[-1] + 1)
            out.append(PJ.curls(*source[kind, s if whose == "own" else -s], np.stack([s * foot[:, 0], foot[:, 1], z], -1)[r], np.tile([s * go[0], go[1], 0], (len(z), 1))[r], ext[r], z[r], wave=(1.1 * (-1) ** i, 17.0, 1.7 * i),
                                rows=max(int(round((z[r][0] - z[r][-1]) / 2.6)), 4), name=f"curl{i}_{sd}", key=f"curl{i}_{sd}"))
    return out


def ends():
    """连帽衫下摆底下露出来的那几绺：从背后那一大片里接下来，靠外的一头往前收；上头多留一截藏在大片里面，卷和卷之间的空当露出来的也是头发。"""
    def depth(P, T):
        return np.interp(np.abs(P[:, 0]), (5, 10, 16, 24, 30), (-21.4, -21.0, -18.6, -13.6, -11.0))
    out = [tidy(ART.LOW.skin(f"low_{s}", depth, rows=15, cols=7, wide=30, soft=10, layer="low", key=f"low_{s}", cut=dict(inset=0, line=0)), 5) for s in "lr"]
    return [dict(m, f=[f[::-1] for f in m["f"]]) for m in out]                      # 画是从正面取的，面却是从背后看的


def drape():
    """长发外层的大形，只管法线（明暗）。"""
    return HR.Shell(np.array([[z, float(np.interp(z, (-12, 0, 6), (2, 5, 8))), w, -b, -9.0] for z, w, b, *_ in OUT[::-1]] + [list(q) for q in SCALP if q[0] > 9]))


def pivots(z):
    """一边四条链在每个高度的位置 {名字: (|x|, d)}：背后正中、后外侧、外侧、前沿。"""
    S, B, D, F, _, _ = _out(np.clip(z, OUT[-1, 0], OUT[0, 0])).T
    return dict(hair_c=(.20 * S, -B + 3), hair_s2=(.62 * S, -.86 * B + 2.5), hair_s1=(.88 * S, D), hair_s0=(.80 * S, F - 1.5))


def sway(m):
    """每个点跟着哪几条链动：{链: 分量}。只看位置，几片叠在一起的地方动得一样，不会互相穿。"""
    x, d, z = np.abs(m["v"][:, 0]), m["v"][:, 1], m["v"][:, 2]
    left = smooth(m["v"][:, 0] / 8 + .5)
    r = np.interp(z, (-50, -10, 5), (8.0, 6.0, 4.0))
    w = {k: np.exp(-((x - p) ** 2 + (d - q) ** 2) / (2 * r * r)) + 1e-9 for k, (p, q) in pivots(z).items()}
    total = sum(w.values())
    return {f"{k}_{q}": v / total * share for k, v in w.items() for q, share in (("l", left), ("r", 1 - left))}


# ---- 呆毛 ---------------------------------------------------------------------------------------------
# ahoge.jpg 上的中线（像素）、半宽（像素）、多深（照侧面图量的）
AHOGE = np.array([[640, 268, 7, 1.2], [650, 222, 9, 1.4], [657, 168, 17.7, 1.5], [656, 120, 28.2, 1.7], [630, 80, 33.6, 2.4], [573, 46, 29.3, 3.8], [501, 44, 21, 5.4], [422, 66, 14.4, 7.2], [354, 113, 13, 8.8], [321, 162, 13.4, 9.7], [316, 197, 11.5, 9.8], [332, 217, 7, 9.2], [362, 209, 2.5, 8.2]], float)


def ahoge():
    """从帽顶穿出来，往前绕一个大圈，尖往回勾。"""
    n = 160
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(AHOGE[:, :2], axis=0), axis=1))])
    q = PchipInterpolator(s, AHOGE)(np.linspace(0, s[-1], n))
    q[:, :2] = gaussian_filter1d(q[:, :2], 5, axis=0, mode="nearest")
    P = ART.VIEW.at(q[:, :2] / ART.K + ART.AT, q[:, 3])
    flat = np.linalg.svd(P - P.mean(0), full_matrices=False)[2][2]                     # 圈所在的平面：画的是平着看它，宽的一面朝画外
    w = 2 * q[:, 2].max() / (ART.K * ART.VIEW.s)
    prof = tuple(q[np.linspace(0, n - 1, 12).astype(int), 2] / q[:, 2].max())
    m = ribbon("ahoge", P, w, np.tile(flat * np.sign(flat[1] + 1e-9), (n, 1)), None, 0, prof=prof, curl=.985, tail=1.0, thick=.34, step=2.2, cap=1.0, key="ahoge")
    t = unit(np.gradient(q[:, :2], axis=0))
    side = np.stack([-t[:, 1], t[:, 0]], -1)
    v, x = np.linspace(0, 1, 320), np.linspace(-1, 1, 48)
    at = lambda a: np.stack([np.interp(v, np.linspace(0, 1, n), a[:, k]) for k in range(a.shape[1])], -1)
    g = at(q[:, :2])[:, None] + at(side)[:, None] * (x[None, :, None] * np.maximum(at(q[:, 2:3]) - 2.5, 1.2)[:, None])
    img = np.stack([map_coordinates(ART.AHOGE.img[..., k], [g[..., 1], g[..., 0]], order=1, mode="nearest") for k in range(3)], -1)
    img[int(.84 * len(v)):] = img[int(.80 * len(v)):int(.84 * len(v))].mean(0)          # 尖上画里只剩墨线，用前面一点的颜色
    img[:int(.13 * len(v))] = img[int(.13 * len(v))]                                  # 根部画里没有那么长，从露头的地方接下去
    # 带子的左右和画的左右对一对
    side3 = m["frame"].B[60] @ (ART.VIEW.at((q[60:61, :2] + side[60]) / ART.K + ART.AT, q[60:61, 3]) - ART.VIEW.at(q[60:61, :2] / ART.K + ART.AT, q[60:61, 3]))[0]
    m["img"] = np.concatenate([img if side3 > 0 else img[:, ::-1], np.ones((*img.shape[:2], 1))], -1).astype(np.float32)
    return dict(m, chain={"ahoge": 1.0})


def blue(img):
    """拆层画的底是绿的，发丝边上还沾着一点：绿压到蓝的八成以下；发绿的墨线直接换成深蓝的。"""
    out = img.copy()
    out[..., 1] = np.minimum(out[..., 1], out[..., 2] * .78 + .02)
    k = smooth((.34 - img[..., 2]) / .1)[..., None]
    out[..., :3] = out[..., :3] * (1 - k) + np.array(NAVY, np.float32) * k
    return out


# 长发里层最深能有多深：高度 -> 颜色。拆层画里发丝之间的空当涂得比整张设定图里暗，成片的暗处抬到这个颜色，墨线不动
DEEP = ((5, 70, 84, 150), (-15, 72, 92, 168), (-30, 74, 106, 188), (-45, 84, 130, 212), (-60, 96, 150, 226))


def lift(m):
    img = m["piece"].img
    h = len(img)
    z = np.interp(np.linspace(0, 1, h), *(lambda o: (m["xv"][o, 1], gaussian_filter1d(m["v"][o, 2], 20)))(np.argsort(m["xv"][:, 1])))
    low = np.stack([np.interp(-z, [-q[0] for q in DEEP], [q[k] / 255 for q in DEEP]) for k in (1, 2, 3)], -1)[:, None]
    flat = np.stack([gaussian_filter(median_filter(img[::3, ::3, k], 7), 2) for k in range(3)], -1)
    flat = zoom(flat, (h / flat.shape[0], img.shape[1] / flat.shape[1], 1), order=1)
    m["piece"].img = np.concatenate([np.clip(img[..., :3] + np.clip(low - flat, 0, 1), 0, 1), img[..., 3:]], -1).astype(np.float32)
    return m


# ---- 汇总、贴图、飘动 ---------------------------------------------------------------------------------
@functools.lru_cache(2)
def compose(st):
    sk, low = HR.Skull(), drape()
    top, sh = base(), HR.Shell(SCALP)
    with navy():
        head = front(sk)
        tail = [dict(lift(m), chain=sway(m), inner=.2) for m in bell() + curls() + ends()]
    for m in head:
        m["n"], m["inner"] = unit(sh.sd(m["v"])[1] + [0, .35, .1]), 1.0
        m["dim"] = np.interp(m["v"][:, 2] - np.interp(np.abs(m["v"][:, 0]), *rim_top()), (-1.6, .1), (1, .45))      # 帽檐的影子
        if m["name"].endswith("_seam"):
            m["dim"] = m["dim"] * np.interp(m["side"], (0, .35, 1), (1, .9, .55 if m["name"].startswith("bang") else .35))
        if m["name"] in ("side_l", "side_r"):
            m["chain"] = {"side_" + m["name"][-1]: np.ones(len(m["v"]))}
    for m in tail:
        ahead = np.tile([.35 * np.sign(m["v"][:, 0].mean()), 1.0, .25], (len(m["v"]), 1))
        k = smooth((m["side"] - AT[1] + .04) / .08) if m["name"].startswith("bell") else np.zeros(len(m["v"]))
        m["n"] = unit(unit(ahead) * k[:, None] + LK.face_out(low, m, 0) * (1 - k[:, None]))
        m["dim"] = np.interp(m["v"][:, 2], (-5, 6), (1, .9))                          # 帽子底下
    at = LK.Atlas(st.size)
    for m in [top] + head + tail:
        at.add(m["key"], blue(m["piece"].img), dict(long=.60, top=.5).get(m["layer"], 1.0))
    tuft = ahoge()
    at.add("ahoge", blue(tuft["img"]), 1.0)
    return SimpleNamespace(base=top, head=head, tail=tail, tuft=tuft, atlas=at.pack())


def rim_top():
    """帽口上半圈：离中线多远 -> 高度。"""
    k = ART.MOUTH[:, 2] > 0
    return ART.MOUTH[k, 0], ART.MOUTH[k, 2]


def chains(c):
    """{链名: 从根到梢的几个点}。"""
    out, z = {}, np.linspace(-3, -58, 7)
    for s, sd in ((1, "l"), (-1, "r")):
        for k, (x, d) in pivots(z).items():
            out[k + "_" + sd] = np.stack([s * x, d, z], -1)
        m = next(m for m in c.head if m["name"] == "side_" + sd)
        C, t = m["frame"].C, np.linspace(1.0, -9.5, 4)
        out["side_" + sd] = np.stack([np.interp(-t, -C[:, 2], C[:, 0]), np.interp(-t, -C[:, 2], C[:, 1]), t], -1)
    fr = c.tuft["frame"]
    out["ahoge"] = np.stack([np.interp(np.linspace(.12, 1, 6), fr.u, fr.C[:, k]) for k in range(3)], -1)
    return out


def springs(c, ms):
    """按高度算走到第几节；权重在每节正中到 1，往两头线性过渡，第一节以上归头。"""
    o, out = np.concatenate([[0], np.cumsum([len(m["v"]) for m in ms])]), []
    for name, P in chains(c).items():
        n = len(P) - 1
        w = np.zeros((n + 1, o[-1]))
        for k, m in enumerate(ms):
            share = m.get("chain", {}).get(name)
            if share is None:
                continue
            q = np.interp(m["u"], np.linspace(.12, 1, n + 1), np.arange(n + 1)) if name == "ahoge" else np.interp(-m["v"][:, 2], -P[:, 2], np.arange(n + 1))
            w[:n, o[k]:o[k + 1]] = [np.clip(q - j + (.5 if j else 0), 0, 1) * share for j in range(n)]
        if w.any():
            out.append(dict(name=name, parent="Head", points=[tuple(map(float, p)) for p in H.world(P, CHIN)], w={j: w[j] - w[j + 1] for j in range(n)}))
    return out


def build(b=None, st=None):
    st = st or Style()
    c = compose(st)
    m, v = c.tuft, c.tuft["v"]
    tuft = HR.Strands("hair_ahoge", H.world(v, CHIN), m["f"], MAT, c.atlas.uv("ahoge", *m["uv"].T), st.ink_w, st.ink, bones={"Head": np.ones(len(v))}, springs=springs(c, [m]), normals=HR.world_n(solid_normals(m)), thin=m["thin"])
    return [LK.part("hair_base", [c.base], c.atlas, MAT, 0, st.ink), LK.part("hair_front", c.head, c.atlas, MAT, 0, st.ink, springs=springs(c, c.head)),
            LK.part("hair_long", c.tail, c.atlas, MAT, 0, st.ink, springs=springs(c, c.tail)), tuft]


def mats(texdir, st=None):
    st = st or Style()
    os.makedirs(texdir, exist_ok=True)
    return {MAT: Mat("#FFFFFF", st.shade, compose(st).atlas.paint(texdir + "/hair_deepseek.png"), alpha=True, kind="hair", edge=.42, blend="cutout", under=st.under)}
