"""披在身上的布：短斗篷、小毯子、流苏披肩、从头上披下来的长披巾。

    capes.build(st=capes.WEAR["astro"])，capes.mats(texdir, st=capes.WEAR["astro"])

形体是把一块平裁的布按垂手站姿搭在「身体加里面那身衣服」上，让它自己垂下来算出来的：版型给长短，Under 给里面有多厚。
只算左半边，后中对称。算完按权重倒回 T 姿，站姿里看到的就是垂好的样子。模块里用厘米，交出去换成米。
"""
import os
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import distance_transform_edt, gaussian_filter
from scipy.spatial import cKDTree

import body as B
import cardigan as CG
from parts import Mat, Part

step, unit = CG.step, CG.unit
TEX = 1024
ARMS = ("LeftArm", "LeftForeArm", "LeftHand")


# ---- 里面有多厚 -----------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Under:
    """披着的布底下是什么：在素体外面再加多少厘米。"""
    torso: tuple = ((78, 1.2, 1.2, 1.2), (104, 1.8, 1.8, 1.8), (124, 1.3, 1.6, 1.2), (131, 1.2, 2.2, 1.2), (135, 1.0, 1.2, 1.0))      # 高度，两侧、前、后
    arm: tuple = ((0, 1.2, .8, 1.2, 1.2), (20, 1.5, 1.2, 1.5, 1.5), (41, 1.5, 1.2, 1.5, 1.5))                                    # 离肩多远，外、内、前、后
    skirt: tuple = ()                      # 高度，半宽、前深、后深
    head: tuple = ()                       # 头带头发的椭球：中心 y、z，半宽、前深、后深、半高
    hair: tuple = ()                       # 披在背后的长发：高度，半宽，最靠后到哪
    square: float = 2.25                   # 衣身截面多方：宽松的开衫、背心肩胛两角是撑出去的
    neck: float = 1.0
    fill: float = 6.0                      # 手臂和身体之间多窄的缝当成填平的：不填，布会掉进去叠成一团


CLOAK = Under(((78, 3.0, 3.0, 3.0), (104, 3.2, 2.6, 3.2), (124, 1.8, 1.4, 1.8), (131, 1.4, 1.3, 1.6), (135, 1.6, 1.2, 1.2)),          # 里面是衬衫，越往下垫得越开，斗篷才是 A 字
              ((0, 1.0, .8, 1.2, 1.2), (8, 1.7, 1.0, 3.2, 2.6), (22, 4.8, 1.2, 6.2, 5.0), (32, 4.2, 1.2, 6.2, 4.6), (41, 1.5, 1.2, 1.5, 1.5)), fill=10)
CARDIGAN = Under(
    ((72, 6.8, 4.8, 8.4), (81, 6.0, 4.0, 7.6), (91, 3.6, 2.8, 5.2), (97, 3.4, 2.6, 5.3), (105, 4.0, 2.6, 5.5), (111, 3.3, 2.1, 5.0), (119, 2.8, 2.0, 4.0), (126, 2.4, 1.9, 3.8), (131, 2.0, 1.8, 2.8), (135, 1.8, 1.4, 2.2)),
    ((0, 3.2, 1.4, 2.8, 3.8), (4, 3.8, 1.8, 3.2, 5.2), (14, 4.9, 3.0, 4.4, 4.8), (26, 7.0, 2.6, 6.2, 6.4), (33, 8.0, 2.6, 7.0, 7.4), (39, 5.4, 2.4, 5.0, 5.2)), neck=1.8, square=3.6)
VEST = Under(
    ((70, 4.5, 3.8, 4.5), (84, 3.6, 3.8, 3.6), (92, 4.2, 4.0, 3.8), (100, 6.0, 4.3, 5.0), (105, 6.3, 4.4, 5.1), (110, 5.5, 4.4, 4.7), (115, 3.7, 3.6, 3.7), (120, 2.4, 2.7, 3.0), (126, 1.9, 2.9, 2.6), (131, 1.8, 3.3, 2.4), (135, 1.6, 2.0, 1.9)),
    ((0, 3.0, 1.2, 2.6, 2.4), (8, 3.1, 1.8, 2.2, 2.4), (20, 2.2, 1.6, 2.1, 2.2), (30, 2.9, 1.8, 2.9, 2.9), (36, 3.2, 1.8, 3.1, 3.1), (41, 2.0, 1.4, 2.0, 2.0)), neck=1.6, square=3.0)
DRESS = Under(
    ((78, 1.5, 1.5, 3.5), (100, 1.9, 1.9, 2.5), (110, 2.0, 1.8, 2.0), (122, 1.8, 1.5, 2.0), (131, 1.4, 2.6, 2.0), (135, 1.4, 1.8, 2.0)),
    ((0, 2.3, 1.0, 2.0, 2.0), (12, 2.4, 1.8, 2.2, 2.2), (22, 2.9, 2.4, 2.8, 2.8), (27, 2.4, 1.6, 2.2, 2.2), (41, 1.9, 1.6, 1.8, 1.8)),
    ((108, 12.2, 10.0, 9.8), (95, 16.0, 13.2, 13.4), (85, 17.8, 15.2, 15.6), (70, 21.6, 18.8, 19.6), (50, 24.8, 21.6, 22.6), (30, 27.2, 23.8, 25.0)),
    (3.0, 151.5, 14.6, 12.0, 14.6, 14.4), ((86, 13.0, 15.0), (92, 16.5, 19.0), (98, 20.0, 22.8), (106, 23.0, 25.2), (115, 23.0, 23.6), (125, 20.3, 22.8), (135, 16.2, 20.3), (145, 13.2, 17.0), (152, 12.5, 15.8)), neck=2.0)


# ---- 款式 ----------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Style:
    """尺寸厘米。版型两种：fan 扇形（领口一圈往外放射），sheet 一整块方布（上边绕过脖子、垂到身前）。"""
    name: str = "cape"                     # 材质键和部件名都从它来；同一个人不会同时穿两件
    cut: str = "fan"
    neck: tuple = ((0, 10.9, 136.4), (4.1, 10.0, 136.5), (7.1, 7.0, 136.5), (8.5, 2.5, 136.2), (7.9, -2.4, 135.0), (5.3, -5.9, 133.6), (2.7, -7.6, 132.9), (1.0, -8.1, 132.7))    # 领口从后中到前面，钉住不动
    length: tuple = ((0, 38.0), (.5, 37.0), (1, 36.0))      # 从领口到下摆多长：0 后中，1 前边
    span: float = 88                       # fan：半边扇形多少度，越大下摆褶越多
    open: float = .15                      # fan：前边越往下越往两侧让开几成
    width: float = 58                      # sheet：半边多宽
    under: Under = CLOAK
    grid: tuple = (23, 35)                 # 半边网格的行、列
    waves: float = 3.6                     # 半边大约几道褶
    ripple: float = 3.4
    bend: float = 3500                     # 布多硬
    thick: float = .28
    gap: float = .45                       # 离里面的衣服多远
    chains: tuple = (("hem_cape_b", 0, .34, .38, 2, "Spine2"), ("hem_cape_{s}", 1, .30, .42, 2, "Spine2"))     # 名字、在哪一列、带动多宽、从多高开始、几节、父骨
    print_: str = "cape"                   # 画法：cape stars knit veil
    collar: float = 3.6                    # 立领高，0 不要
    clasp: bool = True                     # 月牙扣
    roll: tuple = ()                       # 领口往外翻卷的一道：粗细、到第几成收尖
    fringe: tuple = ()                     # 流苏：半边几根、长、粗
    main: str = "#38353E"
    light: str = "#48454F"
    deep: str = "#211E28"
    line: str = "#17151D"
    edge: str = "#5D3C88"                  # 滚边、花边
    edge2: str = "#7A56A8"
    inside: str = "#4B2E72"
    inside_deep: str = "#331D52"
    metal: str = "#D9DCE6"
    shade: str = "#BDB6D2"
    ink: str = "#19161F"


WEAR = {
    "occult_head": Style(),
    "astro": Style(
        "blanket", "sheet", ((0, 12.9, 137.6), (4.8, 11.9, 137.7), (8.6, 8.2, 137.5), (10.3, 3.0, 136.9), (10.6, -2.2, 135.4), (11.2, -7.0, 132.2), (11.9, -10.8, 126.0), (12.6, -12.6, 118.0)),
        ((0, 53.0), (.5, 54.0), (1, 58.0)), width=66, under=CARDIGAN, grid=(23, 37), waves=3.2, ripple=1.4, bend=1500, thick=.45,
        chains=(("hem_cape_b", 0, .30, .42, 2, "Spine2"), ("hem_cape_{s}", 1, .30, .30, 2, "Spine2")), print_="stars", collar=0, clasp=False, roll=(1.35, .42),
        main="#4A4E7A", light="#585D8C", deep="#33365C", line="#1E2144", edge="#E3D6BB", edge2="#F1E8D2", inside="#4A4E7A", inside_deep="#33365C", shade="#C4BCD2", ink="#1C1D38"),
    "cat_granny": Style(
        "shawl", "sheet", ((0, 11.9, 137.4), (4.7, 11.0, 137.4), (8.1, 7.4, 137.1), (9.2, 2.5, 136.3), (9.2, -2.8, 134.7), (9.1, -7.6, 131.2), (9.0, -10.6, 125.0), (9.2, -12.0, 116.0)),
        ((0, 54.0), (.2, 46.0), (.45, 39.0), (.75, 30.0), (1, 12.0)), width=66, under=VEST, grid=(20, 35), waves=2.5, ripple=1.0, bend=5000, thick=.6, gap=.6,
        chains=(("hem_cape_b", 0, .30, .45, 2, "Spine2"), ("hem_cape_{s}", 1, .28, .35, 2, "Spine2")), print_="knit", collar=0, clasp=False, roll=(1.1, .55), fringe=(25, 6.2, .66),
        main="#7E4268", light="#93547B", deep="#562A4B", line="#3D1C36", edge="#7E4268", edge2="#93547B", inside="#683457", inside_deep="#4A2440", shade="#BDADC9", ink="#331A2C"),
    "fortune": Style(
        "veil", "sheet", ((0, -6.8, 165.4), (6.6, -7.2, 162.8), (12.0, -5.2, 156.6), (14.6, -3.2, 149.0), (14.4, -3.0, 142.0), (13.4, -3.6, 137.4), (12.8, -6.0, 133.8), (13.8, -9.4, 126.0), (17.0, -10.0, 117.0)),
        ((0, 104.0), (.28, 84.0), (.50, 60.0), (.78, 42.0), (1, 24.0)), width=112, under=DRESS, grid=(31, 35), waves=3.0, ripple=1.0, bend=250, thick=.22, gap=.4,
        chains=(("hem_cape_b", 0, .26, .52, 3, "Spine2"), ("hem_cape_{s}", .88, .26, .10, 2, "LeftArm")), print_="veil", collar=0, clasp=False,
        main="#5A3271", light="#6A3F83", deep="#3D1F54", line="#260E3A", edge="#D6AE55", edge2="#F0D489", inside="#5A3271", inside_deep="#3D1F54", shade="#C2B4CE", ink="#231030"),
}


# ---- 碰撞用的距离场 --------------------------------------------------------------------------------------
LO, HI, H = np.array([-6., -40., 30.]), np.array([66., 42., 178.]), .8


def _oval(x, y, w, f, b, y0, e=2.25):
    d = np.where(y < y0, f, b)
    return (np.abs(x) / w) ** e + (np.abs(y - y0) / d) ** e < 1


@lru_cache(4)
def field(u):
    """返回 (合起来的距离和梯度 [..., 4], 躯干的距离, 手臂的距离)。"""
    b = B.Body()
    ax = [np.arange(LO[k], HI[k], H) for k in range(3)]
    X, Y, Z = np.meshgrid(*ax, indexing="ij")
    z = ax[2]
    T = np.array(u.torso, float)
    e = [np.interp(z, T[:, 0], T[:, k]) for k in (1, 2, 3)]
    q = b._t(np.clip(z, 78, 136))
    body = _oval(X, Y, q[:, 0] + e[0], q[:, 1] + e[1], q[:, 2] + e[2], q[:, 3], u.square) & (Z > 70) & (Z < 136)
    q = b._n(np.clip(z, 133.6, 146))
    body |= _oval(X, Y, q[:, 0] + u.neck, q[:, 1] + u.neck, q[:, 1] + u.neck, q[:, 2], 2) & (Z >= 134) & (Z < 147)
    if u.skirt:
        S = np.array(sorted(u.skirt), float)
        q = [np.interp(z, S[:, 0], S[:, k]) for k in (1, 2, 3)]
        body |= _oval(X, Y, *q, 0) & (Z < S[-1, 0])
    if u.hair:
        S = np.array(u.hair, float)
        w, k = [np.interp(z, S[:, 0], S[:, c]) for c in (1, 2)]
        body |= _oval(X, Y, w, 5, k - 4, 4, 3) & (Z > S[0, 0]) & (Z < S[-1, 0])
    if u.head:
        y0, z0, w, f, k, h = u.head
        body |= (X / w) ** 2 + ((Y - y0) / np.where(Y < y0, f, k)) ** 2 + ((Z - z0) / h) ** 2 < 1
    d0 = np.array([np.cos(CG.A0), 0, -np.sin(CG.A0)])
    s = (X - CG.ARM0[0]) * d0[0] + (Z - CG.ARM0[2]) * d0[2]
    c, O = CG.axis(s)
    o, fr = (X - c[..., 0]) * O[..., 0] + (Z - c[..., 2]) * O[..., 2], c[..., 1] - Y
    A = np.array(u.arm, float)
    q = b._a(np.clip(s + 11.2, 9, 52))
    r = [np.interp(s, A[:, 0], A[:, k]) for k in (1, 2, 3, 4)]
    hand = step(s, CG.WRIST - 1, CG.WRIST + 6)
    ro, rf = np.where(o > 0, q[..., 0] + r[0], q[..., 0] + r[1]), np.where(fr > 0, q[..., 1] + r[2], q[..., 1] + r[3]) + 2.4 * hand
    limb = ((np.abs(o) / ro) ** 2.2 + (np.abs(fr) / rf) ** 2.2 < 1) & (s > -4) & (s < CG.WRIST + 17)

    def dist(k):
        return gaussian_filter((distance_transform_edt(~k) - distance_transform_edt(k)) * H, 1.1).astype(np.float32)
    k = body | limb
    k = distance_transform_edt(~k) * H < u.fill
    all_ = dist((distance_transform_edt(k) * H > u.fill) | body | limb)
    g = np.gradient(all_, H)
    return np.stack([all_, *g], -1).astype(np.float32), dist(body), dist(limb)


def sample(F, P):
    """三线性取值。F (nx,ny,nz[,k])。"""
    q = (np.asarray(P) - LO) / H
    q = np.clip(q, 0, np.array(F.shape[:3]) - 1.001)
    i = q.astype(int)
    t = q - i
    out = 0
    for a in (0, 1):
        wa = t[..., 0] if a else 1 - t[..., 0]
        for b_ in (0, 1):
            wb = wa * (t[..., 1] if b_ else 1 - t[..., 1])
            for c in (0, 1):
                w = wb * (t[..., 2] if c else 1 - t[..., 2])
                v = F[i[..., 0] + a, i[..., 1] + b_, i[..., 2] + c]
                out = out + (w[..., None] if v.ndim > w.ndim else w) * v
    return out


# ---- 版型 ----------------------------------------------------------------------------------------------
def neckline(st, n=200):
    c = CG.curve(np.array(st.neck, float), n)
    return c, CG.arc(c)


def flat(st, m, n):
    """平裁的布 (m, n, 2)，行从领口到下摆，列从后中到前边。返回 (坐标, 离领口多远, 列的位置 0–1)。"""
    t, v = np.linspace(0, 1, n), np.linspace(0, 1, m)
    L = PchipInterpolator(*np.array(st.length, float).T)(t)
    ell = v[:, None] * L
    if st.cut == "fan":
        a = np.radians(st.span)
        r = neckline(st)[1][-1] / a + ell                          # 领口的弧长正好等于领口线
        a = a * (t - st.open * step(t, .35, 1) * v[:, None] ** .6)
        Q = np.stack([r * np.sin(a), r * np.cos(a)], -1)
    else:
        Q = np.stack([np.broadcast_to(t * st.width, ell.shape), ell], -1)
    return Q, ell, t


def start(st, Q, ell, t):
    """布一开始举在哪儿，领口钉在哪几列、钉到哪儿。"""
    c, L = neckline(st)
    m, n = ell.shape
    sit = np.stack([np.interp(t * (L[-1] if st.cut == "fan" else st.width), L, c[:, k]) for k in range(3)], -1)
    pin = np.ones(n, bool) if st.cut == "fan" else t * st.width <= L[-1]
    wave = st.ripple * np.sin(2 * np.pi * (st.waves * t + .08 * st.waves * np.sin(5 * t))) * (ell / ell.max()) * step(t, 0, .06)
    if st.under.head:                                             # 从头上落下来：先平平地举在头顶上
        P = np.stack([Q[..., 0], c[0, 1] + Q[..., 1], np.full(ell.shape, 169.0) + wave], -1)
        return P, pin, sit
    g = np.gradient(c, axis=0)
    out = unit(np.stack([-g[:, 1], g[:, 0], 0 * g[:, 0]], -1))                # 领口往外
    out[0] = [0, 1, 0]
    s = t * (L[-1] if st.cut == "fan" else st.width)
    D = unit(np.stack([np.interp(s, L, out[:, k]) for k in range(3)], -1))
    if st.cut == "sheet":
        over = np.clip(s - L[-1], 0, None)
        sit = sit + over[:, None] * np.array([.10, -.99, 0])
        D = unit(D * (1 - step(over, 0, 6))[:, None] + np.array([1, .1, 0]) * step(over, 0, 6)[:, None])
    P = sit + ell[..., None] * D + np.array([0, 0, 1.]) * (wave + .06 * ell)[..., None]
    return P, pin, sit


def drape(st, P, Q, pin, sit, F, steps=2600, dt=1 / 480):
    """布的模拟：小步长、每步一遍约束。经纬不伸长，斜向略软，隔一个点的弹簧管硬度。"""
    m, n = P.shape[:2]
    ids = np.arange(m * n).reshape(m, n)
    q = Q.reshape(-1, 2)
    if not st.under.head:
        for _ in range(6):                                                    # 钉住的边也不能陷在衣服里
            s = sample(F, sit)
            sit = sit + unit(s[:, 1:]) * np.clip(st.gap + st.thick - s[:, :1], 0, None) * [1, 1, 0]
        sit[0, 0] = 0
    J, I = np.meshgrid(np.arange(n), np.arange(m))
    groups = []

    def link(di, dj, color, soft):
        a = ids[max(0, -di):m - max(di, 0), max(0, -dj):n - max(dj, 0)]
        b = ids[max(0, di):m + min(di, 0), max(0, dj):n + min(dj, 0)]
        k = color(I.ravel()[a], J.ravel()[a])
        for x in (0, 1):
            i, j = a[k == x], b[k == x]
            groups.append((i, j, np.linalg.norm(q[i] - q[j], axis=1), soft))
    even = lambda x: x % 2
    link(0, 1, lambda i, j: even(j), 0), link(1, 0, lambda i, j: even(i), 0)
    link(1, 1, lambda i, j: even(i), 1 / 9000), link(1, -1, lambda i, j: even(i), 1 / 9000)
    link(0, 2, lambda i, j: even(j // 2), 1 / st.bend), link(2, 0, lambda i, j: even(i // 2), 1 / st.bend)
    x = P.reshape(-1, 3).copy()
    v = np.zeros_like(x)
    w = np.ones(len(x))
    top = ids[0][pin]
    w[top] = 0
    begin, mid = x[top].copy(), ids[:, 0]
    apart, near = max(1.0, st.thick * 2 + .5), np.zeros((0, 2), int)           # 布和布叠在一起时至少隔这么远：里外两层才不会互相顶穿
    gi, gj = I.ravel(), J.ravel()
    for k in range(steps):
        v *= .9975 if k < steps * .7 else .985
        late = k > steps * .7                                                 # 长布会被自己坠长：最后减轻重力、多抹一遍，尺寸收回来
        v[:, 2] -= (200 if late else 980) * dt
        L = np.linalg.norm(v, axis=1, keepdims=True)
        v *= np.minimum(1, 260 / np.maximum(L, 1e-6))
        p = x + v * dt
        f = float(step(k / steps, 0, .22))
        p[top] = begin * (1 - f) + sit[pin] * f
        for i, j, rest, soft in (groups * 2 if late else groups):
            d = p[i] - p[j]
            l = np.sqrt((d * d).sum(1)) + 1e-9
            wi, wj = w[i], w[j]
            c = (l - rest) / l / (wi + wj + soft / dt ** 2 + 1e-9)
            d *= c[:, None]
            p[i] -= d * wi[:, None]
            p[j] += d * wj[:, None]
        if k % 12 == 0:
            near = cKDTree(p).query_pairs(apart + .5, output_type="ndarray")
            near = near[np.maximum(np.abs(gi[near[:, 0]] - gi[near[:, 1]]), np.abs(gj[near[:, 0]] - gj[near[:, 1]])) > 2]
            near = near[np.linalg.norm(q[near[:, 0]] - q[near[:, 1]], axis=1) > apart * 1.5]
        if len(near):
            a, b = near.T
            d = p[a] - p[b]
            l = np.linalg.norm(d, axis=1) + 1e-9
            d *= (np.clip(apart - l, 0, None) / l * .35)[:, None]
            np.add.at(p, a, d * w[a][:, None]), np.add.at(p, b, -d * w[b][:, None])
        s = sample(F, p)
        hit = np.clip(st.gap + st.thick - s[:, 0], 0, None) * (w > 0)
        g = s[:, 1:]
        g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-6)
        p += g * np.minimum(hit, 1.0)[:, None]
        on = hit > 0
        move = p[on] - x[on]
        move -= g[on] * (move * g[on]).sum(1, keepdims=True)
        p[on] -= move * .12
        p[mid, 0] = 0
        p[:, 0] = np.where(I.ravel() * 0 + J.ravel() > 0, np.maximum(p[:, 0], .25 * np.minimum(J.ravel(), 3)), p[:, 0])
        v = (p - x) / dt
        x = p
    return x.reshape(m, n, 3)


def normal(P):
    """网格法线，朝外；后中那一列落在对称面上。"""
    i = np.gradient(P, axis=0)
    j = np.concatenate([(P[:, 1:2] - P[:, :1]) * [1, 0, 0] * 2, P[:, 2:] - P[:, :-2], (P[:, -1:] - P[:, -2:-1]) * 2], 1)
    N = unit(np.cross(j, i))
    N[:, 0, 0] = 0
    return unit(N)


def fair(P, rounds, F=None, keep=None, k=.5):
    """抹平小皱。边上的点只沿着边抹，后中只在对称面里抹。"""
    P = P.copy()
    for _ in range(rounds):
        E = np.pad(P, ((1, 1), (1, 1), (0, 0)), "edge")
        E[1:-1, 0] = P[:, 1] * [-1, 1, 1]
        A = (E[1:-1, :-2] + E[1:-1, 2:]) / 2
        C = (E[:-2, 1:-1] + E[2:, 1:-1]) / 2
        M = (A + C) / 2
        M[0], M[-1] = A[0], A[-1]
        M[:, -1] = C[:, -1]
        M[0, -1], M[-1, -1], M[0, 0], M[-1, 0] = P[0, -1], P[-1, -1], P[0, 0], P[-1, 0]
        Q = P * (1 - k) + M * k
        if keep is not None:
            Q[0, keep] = P[0, keep]
        P = Q
    if F is not None:
        s = sample(F, P)
        g = unit(s[..., 1:])
        d = np.clip(.3 - s[..., 0], 0, 2)
        if keep is not None:
            d[0, keep] = 0
        P = P + g * d[..., None]
        P[:, 0, 0] = 0
    return P


@lru_cache(8)
def made(st):
    """返回字典：fine 细网格的站姿位置、版型坐标，折痕明暗；P、N 是取一半密度的成品网格。"""
    m, n = [2 * k - 1 for k in st.grid]
    Q, ell, t = flat(st, m, n)
    F, torso, limb = field(st.under)
    P, pin, sit = start(st, Q, ell, t)
    P = drape(st, P, Q, pin, sit, F)
    P = fair(fair(P, 14, F, pin), 3, None, pin)
    N = normal(P)
    # 往里凹的地方：隔两格的二阶差分顺着法线的那份，再抹一抹。竖着的凹主要是肩头撑出来的，只算一点点，不然肩下会有一块圆斑
    S = fair(P, 10)
    lap = np.zeros((m, n))
    for ax, h in ((1, np.linalg.norm(np.diff(Q, axis=1), axis=2).mean()), (0, np.linalg.norm(np.diff(Q, axis=0), axis=2).mean())):
        k = 2
        E = np.pad(S, [(k, k) if a == ax else (0, 0) for a in range(3)], "edge")
        if ax == 1:
            E[:, :k] = S[:, k:0:-1] * [-1, 1, 1]
        a, b = (E[:, :-2 * k], E[:, 2 * k:]) if ax == 1 else (E[:-2 * k], E[2 * k:])
        lap += ((a + b - 2 * S) * N).sum(-1) / (k * h) ** 2 * (1 if ax else .12)
    lap = gaussian_filter(lap, (2.2, 1.3), mode="nearest")
    return dict(Q=Q, ell=ell, t=t, fine=P, fold=lap, P=P[::2, ::2], N=normal(fair(P, 2))[::2, ::2], pin=pin[::2], torso=torso, limb=limb)


# ---- 权重 ----------------------------------------------------------------------------------------------
BONES = ["Hips", "Spine", "Spine1", "Spine2", "Neck", "Head", "LeftShoulder", *ARMS]


def arm_place(P):
    """沿手臂多远、朝外多少、朝前多少。"""
    d0 = np.array([np.cos(CG.A0), 0, -np.sin(CG.A0)])
    s = ((P - CG.ARM0) * d0).sum(-1)
    c, O = CG.axis(s)
    return s, ((P - c) * O).sum(-1), c[..., 1] - P[..., 1]


def skin(st, P, M):
    """站姿的网格 (m,n,3) -> (m,n,骨数)。搭在手臂上的跟手臂，其余跟躯干，头上的跟头。"""
    dt, da = sample(M["torso"], P), sample(M["limb"], P)
    s, o, f = arm_place(P)
    a = step(dt - da, -2.0, 4.0) * step(s, -2, 7)
    fo = step(s, CG.ELBOW - 6, CG.ELBOW + 7) * np.clip(.66 + .36 * f / np.maximum(np.hypot(o, f), 1), .25, 1)
    W = np.zeros((*P.shape[:2], len(BONES)))
    z, x, J = P[..., 2], P[..., 0], B.Body().joints
    up = [step(z, J[k][2] * 100 - r, J[k][2] * 100 + r) for k, r in (("Spine", 6), ("Spine1", 5), ("Spine2", 5))]
    sh = up[2] * step(x, 3.5, 11.0) * step(z, 117, 128)
    W[..., 0], W[..., 1], W[..., 2], W[..., 3], W[..., 6] = 1 - up[0], up[0] - up[1], up[1] - up[2], up[2] - sh, sh
    W *= (1 - a)[..., None]
    W[..., 7], W[..., 8] = a * (1 - fo), a * fo
    if st.under.head:
        hd, nk = step(z, 137, 150), step(z, 129, 141)
        W *= (1 - nk)[..., None]
        W[..., 4], W[..., 5] = nk * (1 - hd), nk * hd
    for _ in range(5):
        E = np.pad(W, ((1, 1), (1, 1), (0, 0)), "edge")
        W = (W * 4 + E[:-2, 1:-1] + E[2:, 1:-1] + E[1:-1, :-2] + E[1:-1, 2:]) / 8
    W[:, 0, 6:] = 0
    return W / W.sum(-1, keepdims=True)


def hang(st, P, W, M):
    """飘动链：(名字, 父骨, 点, {节: 权重 (m,n)})，权重从原来的骨头里匀出来。返回 (链, 每点剩下几成)。"""
    m, n = P.shape[:2]
    t, v = np.linspace(0, 1, n), np.linspace(0, 1, m)
    out, left = [], np.ones((m, n))
    for name, at, wide, v0, k, parent in st.chains:
        j = int(round(at * (n - 1)))
        rows = np.linspace(v0, 1, k + 1) * (m - 1)
        pts = np.stack([np.interp(rows, np.arange(m), P[:, j, c]) for c in range(3)], -1)
        side = step(np.abs(t - at), wide, wide * .15)
        q = np.clip((v - v0) / (1 - v0), 0, 1) * k
        w = {i: np.clip(1 - np.abs(np.clip(q, 0, k - .5) - i - .5), 0, 1) for i in range(k)}
        w[0] = np.where(q < .5, np.clip(q / .5, 0, 1), w[0])
        w = {i: (x[:, None] * side * .85) for i, x in w.items()}
        out.append((name, parent, pts, w))
        left = left - sum(w.values())
    return out, left


def rest_pose(P, N, W, springs):
    """站姿倒回 T 姿：飘动骨跟着父骨。W (n, 骨数)，springs [(父骨, 权重 (n,))]。"""
    T = np.stack([CG._S.get(k, np.eye(4)) for k in BONES])
    X = np.einsum("nb,bij->nij", W, T)
    for parent, w in springs:
        X = X + w[:, None, None] * CG._S.get(parent, np.eye(4))
    v = np.linalg.solve(X, np.concatenate([P, np.ones((len(P), 1))], 1)[..., None])[:, :3, 0]
    return v, unit(np.linalg.solve(X[:, :3, :3], N[..., None])[..., 0])


# ---- 贴图上的位置 ----------------------------------------------------------------------------------------
def layout(st):
    """版型坐标 -> 贴图坐标 (0–1，v 朝上)。cape 里外两种颜色，分两格；其余两面一样，共用一格。毯子的星座左右不同，整幅铺开。"""
    Q = made(st)["Q"].reshape(-1, 2)
    lo, hi = Q.min(0), Q.max(0)
    pad = .006
    if st.print_ == "stars":
        k = (1 - 2 * pad) / (2 * hi[0])
        return dict(out=lambda q, side: np.stack([.5 + side * q[:, 0] * k, 1 - pad - q[:, 1] * k], -1), k=k, extra=1 - 2 * pad - hi[1] * k)
    room = .64 if st.print_ == "cape" else .90 if st.fringe or st.roll else 1
    k = min((1 - 2 * pad) / (hi - lo)[0], (room - 2 * pad) / (hi - lo)[1])
    out = lambda q, side: np.stack([pad + (q[:, 0] - lo[0]) * k, 1 - pad - (hi[1] - q[:, 1] if st.cut == "fan" else q[:, 1] - lo[1]) * k], -1)
    r = dict(out=out, k=k, extra=1 - pad - (hi - lo)[1] * k - pad)
    if st.print_ == "cape":
        g = .52 * k
        r["in"] = lambda q, side: np.stack([pad + (q[:, 0] - lo[0]) * g, pad + (q[:, 1] - lo[1]) * g], -1)
        r["inbox"] = (0, 0, (hi - lo)[0] * g + 2 * pad, (hi - lo)[1] * g + 2 * pad)
    return r


class Bag:
    """收点收面。"""

    def __init__(self):
        self.P, self.N, self.UV, self.W, self.K, self.F, self.S, self.n = [], [], [], [], [], [], {}, 0

    def add(self, P, N, uv, W, faces, ink=1., springs=None):
        o, k = self.n, len(P)
        self.P.append(P), self.N.append(N), self.UV.append(uv), self.W.append(W), self.K.append(np.broadcast_to(np.asarray(ink, float), k))
        self.F += [[int(i) + o for i in f] for f in faces]
        for key, w in (springs or {}).items():
            self.S.setdefault(key, []).append((o, w))
        self.n += k
        return o


def quads(ix):
    """(m,n) 编号 -> 面，绕向见文件里的行列方向（外面朝外）。"""
    a, b, c, d = ix[:-1, :-1], ix[:-1, 1:], ix[1:, 1:], ix[1:, :-1]
    return np.stack([a, b, c, d], -1).reshape(-1, 4).tolist()


def flip(f):
    """翻面，但第一个点不动：引擎把四边形从第一个点切开，里外两层得沿同一条对角线切，不然弯处两层互相穿，露出一粒粒里子。"""
    return [f[0], *f[:0:-1]]


def split(F, P):
    """每个四边形从短的那条对角线切开。"""
    return [f if np.linalg.norm(P[f[0]] - P[f[2]]) <= np.linalg.norm(P[f[1]] - P[f[3]]) else [*f[1:], f[0]] for f in F]


def tube(C, U, V, r, closed=False):
    """沿中线 C (k,3) 扫一圈圈椭圆：U、V 是截面两轴 (k,3)，r (k, 边数, 2) 是截面上的坐标。返回点和面（朝外由调用方定）。"""
    P = C[:, None] + U[:, None] * r[..., :1] + V[:, None] * r[..., 1:]
    k, s = P.shape[:2]
    i = np.arange(k * s).reshape(k, s)
    j = np.roll(i, -1, 1)
    f = np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4).tolist()
    return P.reshape(-1, 3), f


def soft_normals(P, f):
    from parts import normals
    return normals(P, f)


def half(st, side):
    """一半斗篷：外层、里层、边。都在左边做，右边镜像交给 build。"""
    M = made(st)
    P, N = M["P"], M["N"]
    m, n = P.shape[:2]
    W = skin(st, P, M)
    ch, left = hang(st, P, W, M)
    W = W * left[..., None]
    q, lay = M["Q"][::2, ::2].reshape(-1, 2), layout(st)
    uo = lay["out"](q, side)
    ui = lay["in"](q, side) if "in" in lay else uo
    bag, ix = Bag(), np.arange(m * n).reshape(m, n)
    flat_ = lambda a: a.reshape(m * n, -1)
    sp = {name: {i: w.ravel() for i, w in x.items()} for name, _, _, x in ch}
    pick = lambda i: {(k, c): w[i] for k, x in sp.items() for c, w in x.items()}
    w, p, nn = flat_(W), flat_(P), flat_(N)
    fc = split(quads(ix), p)
    bag.add(p, nn, uo, w, fc, 1., pick(slice(None)))
    tight = np.clip(1 + M["fold"][::2, ::2].ravel() * 2.2, .35, 1)               # 往外鼓的急弯里，里层缩多了会从旁边顶出来
    back = p - nn * (st.thick * tight)[:, None]
    back[ix[:, 0], 0] = 0
    bag.add(back, -nn, ui, w, [flip(f) for f in fc], 0., pick(slice(None)))
    # 边：外缘、鼓出来的一道、里缘
    loop = np.concatenate([ix[0], ix[1:, -1], ix[-1, -2::-1]])
    away = np.concatenate([P[0] - P[1], P[1:, -1] - P[1:, -2], P[-1, -2::-1] - P[-2, -2::-1]])
    away[n - 1] = (P[0, -1] - P[1, -1]) + (P[0, -1] - P[0, -2])
    away[n + m - 2] = (P[-1, -1] - P[-2, -1]) + (P[-1, -1] - P[-1, -2])
    away = unit(away - nn[loop] * (away * nn[loop]).sum(1, keepdims=True))
    for e in (0, -1):
        away[e, 0] = 0
    a, b, c = p[loop], p[loop] - nn[loop] * st.thick * .5 + away * st.thick * .55, back[loop]
    k = len(loop)
    r = np.arange(3 * k).reshape(3, k)
    rim = []
    for u in range(2):
        rim += np.stack([r[u, :-1], r[u + 1, :-1], r[u + 1, 1:], r[u, 1:]], -1).tolist()
    bag.add(np.concatenate([a, b, c]), np.concatenate([nn[loop], away, -nn[loop]]), np.tile(uo[loop], (3, 1)), np.tile(w[loop], (3, 1)), rim, 1., pick(np.tile(loop, 3)))
    dress(st, bag, M, P, N, W, sp, side, lay)
    return bag, ch


def dress(st, bag, M, P, N, W, sp, side, lay):
    """立领、翻卷的领边、流苏。权重都取自它挨着的那几个点。"""
    m, n = P.shape[:2]
    if st.collar:
        C, arc = P[0], CG.arc(P[0])
        g = np.gradient(C, axis=0)
        out = unit(np.stack([-g[:, 1], g[:, 0], 0 * g[:, 0]], -1))
        out[0] = [0, 1, 0]
        end = np.sqrt(np.clip(1 - (np.clip(arc - arc[-1] + 2.2, 0, None) / 2.2) ** 2, .02, 1))          # 前角收圆
        rows = []
        for h, o in ((-.12, .10), (.30, .12), (.7, .32), (1.0, .85)):
            rows.append(C + np.array([0, .10, .99]) * (h * st.collar * (.35 + .65 * end if h > 0 else 1 + 0 * end))[:, None] + out * o)
        R = np.stack(rows[::-1])
        nr = normal(R)
        k = len(R)
        ix = np.arange(k * n).reshape(k, n)
        th = .32
        w = np.repeat(W[0][None], k, 0).reshape(-1, len(BONES))
        w[:, BONES.index("Neck")] += np.repeat(np.linspace(.35, 0, k), n)
        w /= w.sum(1, keepdims=True)
        x0, y0 = .56, lay["extra"] - .012
        s = arc / arc[-1] * (.985 - x0)
        uv = np.stack([np.broadcast_to(x0 + s, (k, n)), np.broadcast_to(y0 - np.linspace(0, .13, k)[:, None], (k, n))], -1).reshape(-1, 2)
        p, q = R.reshape(-1, 3), nr.reshape(-1, 3)
        bag.add(p, q, uv, w, quads(ix))
        back = p - q * th
        back[ix[:, 0], 0] = 0
        bag.add(back, -q, uv - [0, .17], w, [flip(f) for f in quads(ix)], 0.)
        loop = np.concatenate([ix[0], ix[1:, -1]])
        a = np.concatenate([R[0] - R[1], R[1:, -1] - R[1:, -2]])
        a[n - 1] += R[0, -1] - R[0, -2]
        a = unit(a)
        a[0, 0] = 0
        e = len(loop)
        r = np.arange(3 * e).reshape(3, e)
        f = [x for u in range(2) for x in np.stack([r[u, :-1], r[u + 1, :-1], r[u + 1, 1:], r[u, 1:]], -1).tolist()]
        bag.add(np.concatenate([p[loop], p[loop] - q[loop] * th / 2 + a * th * .5, back[loop]]), np.concatenate([q[loop], a, -q[loop]]), np.tile(uv[loop], (3, 1)), np.tile(w[loop], (3, 1)), f)
    if st.roll:
        r0, t1 = st.roll
        k = int(np.ceil(t1 * (n - 1))) + 1
        t = np.linspace(0, 1, k)
        rad = r0 * (1 - .86 * step(t, .35, 1.0))
        up = unit(P[0, :k] - P[1, :k])
        nn = N[0, :k]
        C = P[0, :k] + nn * (rad * .55 - .15)[:, None] + up * (rad * .25)[:, None]
        T = np.gradient(C, axis=0)
        T[0] = [1, 0, 0]
        T = unit(T)
        U = unit(nn - T * (nn * T).sum(1, keepdims=True))
        V = np.cross(T, U)
        ang = np.arange(8) / 8 * 2 * np.pi
        sec = np.stack([np.cos(ang) * 1.0, np.sin(ang) * 1.25], -1)
        p, f = tube(C, U, V, rad[:, None, None] * sec)
        p[:8, 0] = 0
        q = soft_normals(p, f)
        if ((p - np.repeat(C, 8, 0)) * q).sum(1).mean() < 0:
            f, q = [x[::-1] for x in f], -q
        q[:8, 0] = 0
        # 接缝拆开，贴图绕一圈
        i = np.arange(k * 8).reshape(k, 8)
        i = np.concatenate([i, i[:, :1]], 1)
        L = CG.arc(C)
        uv = np.stack([np.broadcast_to(.01 + L[:, None] / 76, i.shape), np.broadcast_to(.012 + np.arange(9) / 8 * .045, i.shape)], -1)
        w = np.repeat(W[0, :k][:, None], 9, 1)
        j = np.arange(k * 9).reshape(k, 9)
        g = quads(j)
        a = p[i.ravel()]
        c = np.cross(a[g[4][1]] - a[g[4][0]], a[g[4][3]] - a[g[4][0]])
        if c @ q[i.ravel()][g[4][0]] < 0:
            g = [x[::-1] for x in g]
        s = {(key, c_): np.repeat(x.reshape(m, n)[0, :k], 9) for key, y in sp.items() for c_, x in y.items()}
        bag.add(a, unit(q[i.ravel()]), uv.reshape(-1, 2), w.reshape(-1, len(BONES)), g, 1., s)
        e = i[-1, :8]                                            # 收尖那头封口
        bag.add(p[e], np.repeat(T[-1:], 8, 0), uv[-1, :8], np.repeat(W[0, k - 1:k], 8, 0), [list(range(8)) if np.cross(p[e[1]] - p[e[0]], p[e[2]] - p[e[0]]) @ T[-1] > 0 else list(range(8))[::-1]], 0.,
                {kk: x[:8] * 0 + x[-1] for kk, x in s.items()})
    if st.fringe:
        num, long_, r = st.fringe
        E = P[-1]
        L = CG.arc(E)
        F = field(st.under)[0]
        for a in range(num):
            s = (a + .5 if a else .28) / num * L[-1] * .995
            j = min(int(np.searchsorted(L, s)) - 1, n - 2)
            u = (s - L[j]) / (L[j + 1] - L[j])
            root = E[j] * (1 - u) + E[j + 1] * u - N[-1, j] * st.thick * .5
            tan = unit(E[j + 1] - E[j])
            ln = long_ * (1 + .10 * np.sin(a * 2.4))
            C = root + np.array([0, 0, -1.]) * (np.array([-.10, .10, .22, .62, 1.0]) * ln)[:, None]
            for _ in range(3):
                d = sample(F, C)
                C = C + unit(d[:, 1:]) * np.clip(r * .9 - d[:, 0], 0, 2)[:, None]
            C[:, 0] = np.maximum(C[:, 0], r * .8)
            U = np.repeat(unit(tan * [1, 1, 0])[None], 5, 0)
            V = np.repeat(np.cross([0, 0, 1.], U[0])[None], 5, 0)
            ang = np.arange(5) / 5 * 2 * np.pi + a
            sec = np.stack([np.cos(ang), np.sin(ang)], -1)
            p, f = tube(C, U, V, (np.array([.55, 1.0, .72, 1.0, .72]) * r)[:, None, None] * sec)
            f = f + [[4, 3, 2, 1, 0], [20, 21, 22, 23, 24]]
            q = soft_normals(p, f)
            if ((p - np.repeat(C, 5, 0)) * q).sum() < 0:
                f, q = [x[::-1] for x in f], -q
            col = np.array([.0, .2, .4, .6, .8])
            uv = np.stack([.62 + .012 + np.tile(np.abs(col - .4), 5) * .09 + .05 * (a % 6), np.repeat(.062 - np.array([0, .10, .22, .62, 1.0]) * .05, 5)], -1)
            w = np.repeat((W[-1, j] * (1 - u) + W[-1, j + 1] * u)[None], 25, 0)
            z = {(key, c_): np.full(25, x.reshape(m, n)[-1, j] * (1 - u) + x.reshape(m, n)[-1, j + 1] * u) for key, y in sp.items() for c_, x in y.items()}
            bag.add(p, q, uv, w, f, .8, z)


def crescent(st, at, N):
    """月牙扣：开口朝她的左前方，两尖收细，中间厚，像一枚银胸针。"""
    k, s = 25, 8
    a = np.radians(np.linspace(38, 322, k))
    c = np.stack([np.cos(a), np.sin(a)], -1) * 1.5
    w = .66 * np.sin(np.linspace(0, np.pi, k)) ** .62 + .12
    c = c + np.stack([np.cos(a), np.sin(a)], -1) * (-(w - .12) * .42)[:, None]             # 外缘保持正圆，里缘往外让
    x, y = np.array([1., 0, 0]), unit(np.cross(N, [1., 0, 0]))
    y = y if y[2] > 0 else -y
    C = at + c[:, :1] * x + c[:, 1:] * y
    T = unit(np.gradient(C, axis=0))
    U = np.cross(T, N)
    ang = np.arange(s) / s * 2 * np.pi
    sec = np.stack([np.cos(ang), np.sin(ang) * .52], -1)
    p, f = tube(C, U, np.repeat(N[None], k, 0), w[:, None, None] * sec)
    f += [list(range(s))[::-1], list(range(len(p) - s, len(p)))]
    q = soft_normals(p, f)
    if ((p - np.repeat(C, s, 0)) * q).sum() < 0:
        f, q = [i[::-1] for i in f], -q
    return p, f, q


def build(b=None, st=None):
    st = st or Style()
    bags = [half(st, s) for s in (1, -1)]
    V, NN, U, K, F, bones, springs = [], [], [], [], [], {}, {}
    o = 0
    for side, (g, ch) in zip((1, -1), bags):
        P, N, W = np.concatenate(g.P), np.concatenate(g.N), np.concatenate(g.W)
        par, moves = {name: parent for name, parent, _, _ in ch}, []
        for (name, c), xs in g.S.items():
            w = np.zeros(len(P))
            for a, x in xs:
                w[a:a + len(x)] = x
            moves.append((name, c, w))
        # 每点最多四根骨：组装时会砍掉多的，倒回 T 姿之前就得先砍好，不然摆回站姿时布会皱成一团
        A = np.concatenate([W, np.stack([w for _, _, w in moves], 1)], 1)
        np.put_along_axis(A, np.argsort(-A, axis=1)[:, 4:], 0, axis=1)
        A[A < .01] = 0
        A /= A.sum(1, keepdims=True)
        W, moves = A[:, :len(BONES)], [(name, c, A[:, len(BONES) + i]) for i, (name, c, _) in enumerate(moves)]
        P, N = rest_pose(P, N, W, [(par[name], w) for name, _, w in moves])
        k = np.array([side, 1, 1.])
        V.append(P * k), NN.append(N * k), U.append(np.concatenate(g.UV)), K.append(np.concatenate(g.K))
        F += [[i + o for i in (f if side > 0 else flip(f))] for f in g.F]
        lr = lambda x: x if side > 0 else x.replace("Left", "Right")
        for i, name in enumerate(BONES):
            bones.setdefault(lr(name), []).append((o, W[:, i]))
        for name, parent, pts, _ in ch:
            T = np.linalg.inv(CG._S.get(parent, np.eye(4)))
            pt = (np.concatenate([pts, np.ones((len(pts), 1))], 1) @ T.T)[:, :3] * k
            if "{s}" not in name:
                pt[:, 0] = 0
            r = springs.setdefault(name.format(s="l" if side > 0 else "r"), dict(parent=lr(parent), points=pt * .01, w={}))
            for nm, c, w in moves:
                if nm == name:
                    r["w"].setdefault(c, []).append((o, w))
        o += len(P)

    def whole(xs):
        w = np.zeros(o)
        for a, x in xs:
            w[a:a + len(x)] += x
        return w
    bones = {k: w for k, w in ((k, whole(x)) for k, x in bones.items()) if w.max() > 1e-6}
    feel = dict(kind="coat", stiff=.62, drag=.50, gravity=.34, radius=.030, limit=28)
    if st.print_ == "veil":
        feel = dict(kind="coat", stiff=.48, drag=.46, gravity=.36, radius=.034, limit=34)
    sp = [dict(name=k, parent=r["parent"], points=[tuple(map(float, p)) for p in r["points"]], w={c: whole(x) for c, x in r["w"].items()}, feel=dict(feel)) for k, r in springs.items()]
    out = [Part(st.name, np.concatenate(V) * .01, F, st.name, np.concatenate(U), .0011, st.ink, bones=bones, normals=np.concatenate(NN), thin=np.concatenate(K), springs=sp)]
    if st.clasp:
        M = made(st)
        e = M["P"][0, -1]
        n = unit(np.array([0, -.93, .36]))
        p, f, q = crescent(st, np.array([0, e[1] - .55, e[2] + .35]), n)
        out.append(Part(st.name + "_clasp", p * .01, f, st.name + "_metal", np.full((len(p), 2), .5), .0008, "#3A3A4C", bones={"Spine2": np.ones(len(p))}, normals=q))
    return out


# ---- 贴图 ----------------------------------------------------------------------------------------------
def rgb(h):
    return np.array([int(h.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255


def line(d, w, aa):
    return 1 - step(np.abs(d), w - aa, w + aa)


class Sheet:
    """一格布的像素：版型坐标 a、b，离下摆和前边多远、沿着它们走了多远，折痕深浅。"""

    def __init__(self, st, uv, n):
        M = made(st)
        m_, n_ = M["Q"].shape[:2]
        ix = np.arange(m_ * n_).reshape(m_, n_)
        px = np.stack([uv[:, 0] * n, (1 - uv[:, 1]) * n], -1)
        tri = np.array([[f[0], f[1], f[2]] for f in quads(ix)] + [[f[0], f[2], f[3]] for f in quads(ix)])
        A = np.concatenate([M["Q"].reshape(-1, 2), M["fold"].reshape(-1, 1), M["ell"].reshape(-1, 1), np.broadcast_to(M["t"], (m_, n_)).reshape(-1, 1)], 1)
        a, self.hit = CG.raster(px, tri, A, n, n)
        self.a, self.b, self.fold, self.ell, self.t = np.moveaxis(a, -1, 0)
        q, self.aa = a[self.hit][:, :2], .7 / np.linalg.norm(px[1] - px[0]) * np.linalg.norm(M["Q"][0, 1] - M["Q"][0, 0])
        self.dh, self.sh, self.de, self.se = [np.full((n, n), 99., np.float32) for _ in range(4)]
        for C, d, s in ((M["Q"][-1], self.dh, self.sh), (M["Q"][:, -1] if st.cut == "fan" else M["Q"][0], self.de, self.se)):
            L = CG.arc(C)
            x = np.linspace(0, L[-1], 4000)
            D = np.stack([np.interp(x, L, C[:, k]) for k in (0, 1)], -1)
            dd, i = cKDTree(D).query(q)
            d[self.hit], s[self.hit] = dd, x[i]
        if st.cut == "sheet":                                                                          # 短边也算前边的延续
            C = M["Q"][:, -1]
            L = CG.arc(C)
            dd = (C[-1, 0] - q[:, 0])
            use = dd < self.de[self.hit]
            e, s = self.de[self.hit], self.se[self.hit]
            e[use], s[use] = dd[use], (st.width + q[:, 1])[use]
            self.de[self.hit], self.se[self.hit] = e, s
        self.d = np.minimum(self.dh, self.de)
        self.s = np.where(self.dh < self.de, self.sh, self.se)


def folds(S, k0=.055, k1=.085):
    """折痕：凹进去超过一定程度的地方一片深色，边是利落的；最深的窄缝再压一道。"""
    on = step(S.ell, 4, 13)                                        # 领口、肩头的弯是身体撑的，不是褶
    return (step(S.fold, k0, k0 + .010) * .62 + step(S.fold, k1 + .03, k1 + .05) * .38) * on, step(-S.fold, k0 * 1.1, k0 * 1.1 + .02) * on


def tint(c, v, li):
    """v 往 deep 走几成，li 往 light 走几成。"""
    col = c["main"] + (c["light"] - c["main"]) * li[..., None]
    return col + (c["deep"] - col) * np.clip(v, 0, 1)[..., None]


def over(col, c, m):
    return col + (c - col) * np.clip(m, 0, 1)[..., None]


def cape(st, S, c, inner=False):
    v, li = folds(S, .046, .075)
    if inner:
        col = c["inside"] + (c["inside_deep"] - c["inside"]) * step(S.fold * -1, .05, .07)[..., None] * .8
        col = over(col, c["edge"], line(S.d - .0, 1.0, S.aa))
        return over(col, c["inside_deep"], line(S.d - 1.0, .06, S.aa))
    col = tint(c, v, li * .8)
    col = over(col, c["deep"], .55 * step(S.d, 1.75, 1.15))
    band = line(S.d, 1.05, S.aa)
    e = c["edge"] + (c["edge2"] - c["edge"]) * line(S.d - .42, .16, S.aa)[..., None] * .7
    e = e + (c["inside_deep"] - e) * (v * .7)[..., None]
    col = over(col, e, band)
    return over(col, c["line"], line(S.d - 1.05, .07, S.aa) * .9)


# 星图：每个星座是一串 (x, y, 大小)，按连线顺序写；x 从她的右手边数起，整块毯子宽 2×width，y 从上往下。大小 ≥1 画十字星芒，小的画圆点
SKY = (
    ((-12, 12, 1.5), (-7, 14.5, .6), (-3, 13, .5)),
    ((-9, 24, .7), (-10.5, 31, .8), (-2, 30, .55), (5, 29, .8), (9.5, 24, .6), (7.5, 17.5, 1.2), (2, 18.5, .6), (-9, 24, 0)),
    ((-6, 38.5, .6), (0, 37.8, .5), (7, 36, 1.2)),
    ((12, 9, .6), (15, 13, 1.3), (20, 11.5, .6)), ((-24, 9, .6), (-20, 16, .7), (-23, 21, .5)), ((-19, 34, 1.4),), ((17, 38, 1.5),),
    ((21, 21, .7), (22, 27, .6), (27, 30, 1.2), (31, 25, .6)), ((-32, 26, .6), (-28, 30, 1.1), (-25.5, 27, .5)), ((-34, 38, .6), (-28, 40, .7)), ((31, 39, .6), (36, 36, .5), (40, 40, 1.2)),
    ((30, 8, 1.2), (35, 12, .6), (34, 18, .7), (40, 20, .5)), ((-31, 6, .6), (-36, 11, 1.3), (-42, 9, .6), (-45, 14, .5)), ((-41, 22, .6), (-46, 28, 1.3), (-52, 26, .6)),
    ((45, 9, .7), (50, 14, 1.2), (55, 11, .5)), ((46, 28, .6), (52, 32, .8), (50, 38, .5)), ((-50, 38, .7), (-55, 34, .5)), ((-53, 7, .9),), ((-38, 33, .9),), ((39, 29, .8),), ((9, 4.5, .6),), ((-16, 27, .5),), ((25, 4.5, .5),), ((55, 22, .9),), ((-56, 18, .5),))


def stars(st, S, c, uv, n):
    v, li = folds(S, .045, .075)
    col = tint(c, v, li * .6)
    ss = 4
    im = Image.new("L", (n * ss, n * ss), 0)
    g = ImageDraw.Draw(im)
    k = layout(st)["k"] * n * ss
    top = .006 * n * ss
    at = lambda x, y: (n * ss / 2 + x * k, top + y * k)
    for con in SKY:
        P = [np.array(at(x, y)) for x, y, _ in con]
        for a, b in zip(P[:-1], P[1:]):
            d = unit(b - a)
            g.line([*(a + d * k * 1.0), *(b - d * k * 1.0)], fill=205, width=int(.16 * k))
        for (x, y, r), p in zip(con, P):
            if r >= 1:
                for turn, long_, w in ((0, 1.6, .17), (45, .85, .13)):
                    t = np.radians(np.arange(8) * 45 + turn)
                    R = np.where(np.arange(8) % 2 == 0, r * long_, w * 1.35)
                    g.polygon([tuple(p + k * q * np.array([np.sin(z), -np.cos(z)])) for z, q in zip(t, R)], fill=255)
            elif r:
                g.ellipse([p[0] - r * .55 * k, p[1] - r * .55 * k, p[0] + r * .55 * k, p[1] + r * .55 * k], fill=255)
    m = np.asarray(im.resize((n, n), Image.LANCZOS), np.float32) / 255
    gold = c["edge"] * (1 - .28 * v[..., None])
    col = over(col, gold, m)
    e = c["edge"] + (c["edge2"] - c["edge"]) * line(S.d - .55, .22, S.aa)[..., None]
    e = e * (1 - .30 * v[..., None] * np.array([.8, 1, .8]))
    col = over(col, c["deep"], .5 * step(S.d, 2.1, 1.5))
    col = over(col, e, line(S.d, 1.25, S.aa))
    return over(col, c["line"], line(S.d - 1.25, .08, S.aa) * .8)


def braid(x, s, period):
    """三股麻花：x 横向 -1–1，s 沿着走多远。返回 (明暗 -1–1, 股与股之间的缝)。"""
    best, tone, seam = np.full(x.shape, -9.), np.zeros(x.shape), np.ones(x.shape)
    for k in range(3):
        a = 2 * np.pi * (s / period + k / 3)
        c, z = .56 * np.sin(a), np.cos(2 * a)
        d = (x - c) / .43
        on = np.abs(d) < 1
        top = on & (z > best)
        slope = np.cos(a)
        st_ = np.cos(2 * np.pi * (s / 1.05 + np.abs(d) * .55 * np.sign(slope + 1e-6)))
        tone = np.where(top, .50 * (1 - d * d) + .16 * st_ - .25, tone)
        seam = np.where(top, step(np.abs(d), .74, .98), seam)
        best = np.where(top, z, best)
    return tone, seam


def knit(st, S, c):
    """粗毛线：底子是一粒粒的桂花针，沿前边一条麻花，离下摆一段一条横着的麻花，麻花两边各一道凸棱。"""
    v, li = folds(S, .040, .075)
    a, b = S.a, S.b
    u, w = S.sh / .95, S.dh / .72
    chk = np.cos(np.pi * u) * np.cos(np.pi * w)
    tone = np.where(chk > 0, .42 * np.abs(chk) ** .6, -.62 * np.abs(chk) ** .8) * .7
    seam = np.zeros(a.shape)
    front = (S.de < 8.2) & (S.dh > 4)
    for d0, half_, coord, run, on in ((13.5, 3.5, S.dh, S.sh, S.de > 8.2), (28.5, 2.6, S.dh, S.sh, S.de > 8.2), (4.3, 3.0, S.de, S.se, S.dh > 3.0)):
        x = (coord - d0) / half_
        k = on & (np.abs(x) < 1.0)
        t, g = braid(x, run, 11.0 if half_ > 3 else 8.5)
        tone, seam = np.where(k, t + .1, tone), np.where(k, g, seam)
        for e in (-1, 1):                                          # 两边的凸棱
            y = (coord - d0 - e * (half_ + .55)) / .45
            k = on & (np.abs(y) < 1)
            tone, seam = np.where(k, .45 * (1 - y * y) - .1 + .12 * np.cos(2 * np.pi * run / .8), tone), np.where(k, step(np.abs(y), .7, 1), seam)
    hem = S.d < 2.4                                                 # 边上几行平针收口
    tone, seam = np.where(hem, .35 * np.cos(2 * np.pi * S.d / .8), tone), np.where(hem, step(np.abs(S.d - 2.3), .16, .04), seam)
    col = c["main"] + (c["light"] - c["main"]) * np.clip(tone * 1.7, 0, 1)[..., None] + (c["deep"] - c["main"]) * np.clip(-tone * 1.0, 0, 1)[..., None] * .75
    col = over(col, c["deep"], seam * .85)
    col = over(col, c["line"], np.clip(seam - .75, 0, 1) * 1.6)
    return over(col, c["deep"], v * .62)


def flower(x, y, R):
    r, a = np.hypot(x, y), np.arctan2(y, x)
    pet = R * (.34 + .66 * np.abs(np.cos(3 * a)) ** .8)
    return r, pet


def veil(st, S, c):
    """深紫薄绸，金花边：外面一道宽金线，中间一朵花两片叶子排过去，里面两道细线。"""
    v, li = folds(S, .040, .075)
    col = tint(c, v, li * .75)
    band = step(S.d, 4.9 + S.aa, 4.9 - S.aa)
    col = over(col, c["deep"] * .55 + c["main"] * .45, band * .8)
    w, y = 4.6, S.d - 2.55
    x = (S.s / w - np.floor(S.s / w) - .5) * w
    r, pet = flower(x, y, 1.05)
    aa = S.aa
    m = (1 - step(r, pet - aa, pet + aa)) * step(r, .20, .20 + aa)
    x2 = np.abs(x) - w / 2
    for sg in (1, -1):
        for ang, lx in ((38, .55), (-38, .55)):
            t = np.radians(ang * sg)
            px_, py = (x2 + lx) * np.cos(t) + y * np.sin(t), -(x2 + lx) * np.sin(t) + y * np.cos(t)
            q = (px_ / .72) ** 2 + (py / .24) ** 2
            m = np.maximum(m, 1 - step(q, .8, 1.25))
    m = np.maximum(m, line(np.hypot(x2, y), .20, aa))
    for d0, h in ((.42, .42), (4.25, .20), (4.85, .10)):
        m = np.maximum(m, line(S.d - d0, h, aa))
    g = c["edge"] + (c["edge2"] - c["edge"]) * (line(S.d - .34, .13, aa) + .55 * step(-S.fold, .02, .05))[..., None].clip(0, 1)
    g = g + (rgb("#8A6234") - g) * (v * .75)[..., None]
    return over(col, g, m)


def paint(st, path, n=TEX):
    c = {k: rgb(getattr(st, k)) for k in ("main", "light", "deep", "line", "edge", "edge2", "inside", "inside_deep")}
    M, lay = made(st), layout(st)
    Q = M["Q"].reshape(-1, 2)
    img = np.broadcast_to(c["main"], (n, n, 3)).copy()

    def put(col, hit):
        """贴上去，边缘往外溢几个像素。"""
        d, i = distance_transform_edt(~hit, return_indices=True)
        k = d < 7
        img[k] = col[i[0], i[1]][k]
    if st.print_ == "stars":
        for side in (1, -1):
            uv = lay["out"](Q, side)
            S = Sheet(st, uv, n)
            put(stars(st, S, c, uv, n), S.hit)
    else:
        S = Sheet(st, lay["out"](Q, 1), n)
        put({"cape": cape, "knit": knit, "veil": veil}[st.print_](st, S, c), S.hit)
        if "in" in lay:
            S = Sheet(st, lay["in"](Q, 1), n)
            put(cape(st, S, c, True), S.hit)
    y, x = np.mgrid[0:n, 0:n] + .5
    u, v = x / n, 1 - y / n
    if st.collar:                                                  # 立领：外面一格、里子一格
        y0 = lay["extra"] - .012
        for k, (top, main, dark) in enumerate(((y0, c["main"], c["deep"]), (y0 - .17, c["inside"], c["inside_deep"]))):
            m = (u > .545) & (v < top + .010) & (v > top - .145)
            h = (top - v) / .13
            col = np.broadcast_to(main, img.shape) + (dark - main) * (step(h, .68, .76) * .8)[..., None]
            if not k:
                col = over(col, c["edge"], step(h, .075, .055))
                col = over(col, c["line"], line(h - .075, .010, .006))
            img[m] = col[m]
    if st.roll:                                                    # 翻卷的领边
        m = v < .066
        h = (v - .012) / .045
        w = (np.abs(h * 8 % 8 - 4) / 4)
        if st.print_ == "knit":
            z = np.cos(2 * np.pi * (u * 76 / .95)) * np.cos(np.pi * h * 10)
            col = c["main"] + (c["light"] - c["main"]) * np.clip(z, 0, 1)[..., None] + (c["deep"] - c["main"]) * np.clip(-z, 0, 1)[..., None] * .7
        else:
            col = np.broadcast_to(c["main"], img.shape) + (c["deep"] - c["main"]) * (step(np.sin(2 * np.pi * (u * 76 / 7.5 + .7 * np.sin(u * 40))) + 1.6 * np.cos(2 * np.pi * h), 1.7, 1.8) * .6)[..., None]
        m &= u < .60
        img[m] = col[m]
    if st.fringe:                                                  # 流苏：一根根线
        m = (v < .072) & (u > .61)
        z = np.cos(2 * np.pi * u / .0085) * .6 + np.cos(2 * np.pi * u / .0137 + 1)
        h = (.062 - v) / .05
        col = c["main"] + (c["light"] - c["main"]) * step(z, .2, .7)[..., None] + (c["deep"] - c["main"]) * step(-z, .3, .9)[..., None]
        col = over(col, c["deep"], line(h - .20, .035, .02) * .9)
        img[m] = col[m]
    Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype("uint8"), "RGB").save(path)
    return path


def mats(texdir, st=None):
    st = st or Style()
    os.makedirs(texdir, exist_ok=True)
    out = {st.name: Mat("#FFFFFF", st.shade, paint(st, os.path.join(texdir, st.name + ".png")), kind="cloth")}
    if st.clasp:
        out[st.name + "_metal"] = Mat(st.metal, "#8587A8", edge=.70, kind="metal")
    return out
