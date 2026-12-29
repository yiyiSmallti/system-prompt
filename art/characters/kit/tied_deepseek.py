"""DeepSeek 夏季校服系在腰上的鲸鱼连帽衫：后摆从腰上垂下来分成两片（中间让出尾巴），帽子和两只小鲸鳍倒垂在背后，两只袖子绕到身前打个结。

    closet.outfit(tied_deepseek=dict(st=Style(SKIRT)))      -> [tied_coat]，一张贴图 tied_coat

全部贴着裙子的外形铺：先把裙子做出来，量它每个方向、每个高度有多宽，再往外垫。权重交给 person.ride 跟裙子走。
内部用厘米。角度从正前开始往人物左侧数。
"""
import os
from dataclasses import dataclass, field

import numpy as np
from PIL import Image
from scipy.interpolate import PchipInterpolator, RegularGridInterpolator
from scipy.ndimage import gaussian_filter, map_coordinates

import skirt
from parts import Mat, Part, normals

TEX = 1024
RECT = dict(back=(6, 6, 640, 560), wrap=(6, 580, 640, 130), sleeve=(6, 724, 640, 200), knot=(660, 6, 220, 220), hood=(660, 240, 358, 330), fin=(660, 584, 200, 150), edge=(880, 584, 60, 60), pull=(950, 584, 60, 100), end=(880, 700, 60, 60))


@dataclass
class Style:
    over: skirt.Style = field(default_factory=skirt.Style)      # 系在哪条裙子外面
    main: str = "#A6C2FB"
    light: str = "#C6D9FF"
    deep: str = "#7F9BE4"
    line: str = "#4C63AE"
    lining: str = "#6C86D6"
    white: str = "#F6F8FF"
    fin: str = "#5784F3"
    fin_deep: str = "#3C62C8"
    shade: str = "#CACEEC"
    ink: str = "#2B3160"


rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float) / 255
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def step(x, a, b):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


bell = lambda x, c, w: np.exp(-((np.asarray(x, float) - c) / w) ** 2)


class Under:
    """裙子外面的那层壳：at(角度, 高度, 垫多厚) -> 点。褶子抹平，取最外沿。"""

    def __init__(self, st):
        v = np.concatenate([p.v for p in skirt.build(st=st) if p.name == "skirt"]) * 100
        self.cy = st.hem_y * 100
        t, r, z = np.degrees(np.arctan2(v[:, 0], -(v[:, 1] - self.cy))) % 360, np.hypot(v[:, 0], v[:, 1] - self.cy), v[:, 2]
        T, Z = np.arange(0, 360, 10.), np.linspace(z.min(), z.max(), 16)
        R = np.full((len(T), len(Z)), np.nan)
        for i, a in enumerate(T):
            d = np.abs((t - a + 180) % 360 - 180) < 9
            for j, h in enumerate(Z):
                q = r[d & (np.abs(z - h) < 2.4)]
                R[i, j] = q.max() if len(q) else np.nan
        for i in range(len(T)):
            ok = ~np.isnan(R[i])
            R[i] = np.interp(Z, Z[ok], R[i][ok])
        R = gaussian_filter(R, (.8, .6), mode=("wrap", "nearest"))
        self.top, self.low = Z[-1], Z[0]
        self.f = RegularGridInterpolator((np.append(T, 360), Z), np.concatenate([R, R[:1]]), bounds_error=False, fill_value=None)

    def at(self, a, z, off=0.):
        a, z, off = np.broadcast_arrays(np.asarray(a, float), np.asarray(z, float), np.asarray(off, float))
        r = self.f(np.stack([a % 360, np.clip(z, self.low, self.top)], -1)).reshape(a.shape) + off
        r = r + np.clip(self.low - z, 0, None) * .08
        t = np.radians(a)
        return np.stack([r * np.sin(t), self.cy - r * np.cos(t), z], -1)


class Bag:
    def __init__(self):
        self.v, self.uv, self.f, self.n = [], [], [], 0

    def grid(self, P, slot, mid, flip=False):
        """P (行, 列, 3)；mid 是大致的中心（同形或一个点），面朝离开它的一边。整张铺满 slot 那块贴图。"""
        m, n, _ = P.shape
        x, y, w, h = RECT[slot]
        u, t = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m))
        a = np.arange(m * n).reshape(m, n)
        F = np.stack([a[:-1, :-1], a[:-1, 1:], a[1:, 1:], a[1:, :-1]], -1).reshape(-1, 4)
        V = P.reshape(-1, 3)
        c = np.broadcast_to(mid, P.shape).reshape(-1, 3)
        d = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]])
        if ((d * (V[F] - c[F]).mean(1)).sum() < 0) != flip:
            F = F[:, ::-1]
        for q in F:
            q = [int(k) for i, k in enumerate(q) if np.abs(V[k] - V[q[i - 1]]).max() > 1e-5]
            if len(q) > 2:
                self.f.append([k + self.n for k in q])
        self.v.append(V)
        self.uv.append(np.stack([(x + u.ravel() * w) / TEX, 1 - (y + t.ravel() * h) / TEX], -1))
        self.n += m * n

    def sheet(self, O, I, slot):
        """一片有厚度的布：外面一张、里面一张，四边封上。"""
        self.grid(O, slot, I)
        self.grid(I, "end", O)
        ring = lambda G: np.concatenate([G[0], G[1:, -1], G[-1, -2::-1], G[-2::-1, 0]])
        a, b = ring(O), ring(I)
        self.grid(np.stack([a, b]), "edge", np.broadcast_to(O.mean((0, 1)), (2, len(a), 3)))


def tube(C, N, w, h, n=16, twist=None, lump=None):
    """沿 C 走的扁管子，N 是朝外的方向；w、h 是半宽、半厚。返回 (行, 列, 3) 和中线。"""
    T = unit(np.gradient(C, axis=0))
    N = unit(N - T * (N * T).sum(-1, keepdims=True))
    S = np.cross(T, N)
    a = np.linspace(0, 2 * np.pi, n + 1)
    c, s = np.cos(a), np.sin(a)
    c, s = np.sign(c) * np.abs(c) ** .8, np.sign(s) * np.abs(s) ** .8
    k = 1 if lump is None else lump(np.linspace(0, 1, len(C))[:, None], a[None])
    P = C[:, None] + (N[:, None] * (h[:, None] * c)[..., None] + S[:, None] * (w[:, None] * s)[..., None]) * (k if np.isscalar(k) else k[..., None])
    return P, np.broadcast_to(C[:, None], P.shape)


# ---- 褶子：几何和画都用这几个式子 ------------------------------------------------------------------------------
def drape(a, q):
    """后摆的竖褶：a 角度，q 从腰 0 到下摆 1。返回鼓出多少厘米。"""
    x = np.radians(a)
    return (.18 + 1.0 * q) * (.55 * np.sin(7 * x + .6 + .5 * q) + .30 * np.sin(12 * x + 1.9 - .8 * q)) + .45 * bell(q, .06, .05) * np.sin(16 * x)


CREASES = ((.09, .5, .10, .020), (.21, 2.6, -.05, .014), (.33, -1.3, .07, .018), (.47, 1.2, -.06, .013), (.58, 3.3, .05, .020), (.70, -.4, -.05, .015), (.86, 1.9, .04, .016), (.95, -2.0, .05, .015))


def crumple(u, a, seed=0):
    """袖子的横褶：u 沿长 0–1，a 绕一圈。几道错开的细沟，各占小半圈，当中是平的。"""
    out = 1.0
    for i, (at, side, tilt, wide) in enumerate(CREASES):
        x = a - side - seed * (1 + i % 3)
        out = out - .13 * bell(u, at + tilt * np.sin(x), wide) * step(np.cos(x), -.25, .75)
    return out + .025 * np.sin(7 * u + seed + np.cos(a))


ZTOP, HEM = 108.4, 71.5
VENT = lambda z: 4.6 * step(z, 92.5, 85.0) + .02          # 后中分开多宽（半边，厘米）


def coat(st):
    U, B = Under(st.over), Bag()
    # 后摆：每边一片，从胯前面绕到后中
    m, n = 30, 26
    q = np.linspace(0, 1, m)
    for s in (1, -1):
        G = []
        for lay in (1, 0):
            rows = []
            for k in q:
                a0 = 58 + 6 * step(k, 0, 1)
                low = HEM - 4.5 * step(np.linspace(0, 1, n), .45, 0)                         # 两边的衣角比后面长
                z = ZTOP + (low - ZTOP) * k
                r = np.linalg.norm(U.at(180., z[-1])[:2] - [0, U.cy])
                a1 = 180 - np.degrees(VENT(z[-1]) / r)
                a = a0 + (a1 - a0) * np.linspace(0, 1, n)
                off = .55 + 1.1 * step(k, 0, .35) + 1.5 * bell(a, 180, 22) * step(k, .25, .6) + drape(a * s, k) * .8
                rows.append(U.at(a * s, z, np.maximum(off, .35) + (.55 if lay else 0)))
            G.append(np.array(rows))
        B.sheet(G[0], G[1], "back")
    # 帽子：翻下来扣在背后的一个软口袋，底下收圆
    m, n = 16, 25
    G = []
    for lay in (1, 0):
        rows = []
        for k in np.linspace(0, 1, m):
            half = 11.5 * (1 - .16 * bell(k, 0, .3)) * np.sqrt(max(1 - max(k - .35, 0) ** 2 / .4226, .0)) + .3
            x = np.linspace(-1, 1, n)
            z = 107.6 - 20.5 * k + 1.0 * np.abs(x) ** 2 * k
            r = np.linalg.norm(U.at(180., z[n // 2])[:2] - [0, U.cy])
            a = 180 + np.degrees(x * half / r)
            puff = 4.4 * np.sin(np.pi * np.clip(k * .82 + .10, 0, 1)) ** .8 * (1 - np.abs(x) ** 2.6)
            rows.append(U.at(a, z, 2.4 + (puff + .5 if lay else 0) + .5 * np.sin(9 * x + 3 * k) * k * (1 - x * x)))
        G.append(np.array(rows))
    B.sheet(G[0], G[1], "hood")
    # 帽子两边的小鲸鳍，斜着垂在胯后面
    for s in (1, -1):
        t = np.linspace(0, 1, 11)
        root, tip = U.at(180 - s * 52, 100.5, 3.2), U.at(180 - s * 74, 85.5, 6.8)
        C = root + (tip - root) * t[:, None] + unit(root * [1, 1, 0]) * (1.5 * np.sin(np.pi * t))[:, None]
        out = unit(C * [1, 1, 0])
        side = unit(np.cross(np.gradient(C, axis=0), out))
        w = 4.3 * np.sin(np.pi * np.clip(t * .86 + .14, 0, 1)) ** .75
        x = np.linspace(-1, 1, 9)
        th = .75 * (1 - np.abs(x) ** 2)[None] * (1 - t[:, None] ** 3) + .05
        base = C[:, None] + side[:, None] * (w[:, None] * x)[..., None]
        B.grid(base + out[:, None] * th[..., None], "fin", base)
        B.grid(base - out[:, None] * th[..., None], "fin", base)
    # 腰上卷着的一圈：两只袖子的上半截，从胯后面绕到身前
    for s in (1, -1):
        k = np.linspace(0, 1, 34)
        a = 128 - (128 - 3) * k
        z = 106.4 + .5 * np.sin(np.pi * k) - 3.6 * step(k, .45, 1)
        w, h = 2.9 - .8 * step(k, .6, 1), 1.45 + .25 * step(k, .5, 1)
        C = U.at(a * s, z, h * .75 + .5)
        N = C - np.stack([0 * a, 0 * a + U.cy, z], -1)
        P, c = tube(C, N, w, h, lump=lambda u, t, s=s: crumple(u, t, s))
        B.grid(P, "wrap", c)
    # 垂下来的两截袖子，袖口有罗纹
    for s, (a0, a1, z1, lift, seed) in ((-1, (-2, -29, 79.0, 1.7, 1.1)), (1, (5, 15, 83.5, 2.5, 2.7))):
        k = np.linspace(0, 1, 30)
        z = 102.4 + (z1 - 102.4) * k ** .94
        a = a0 + (a1 - a0) * step(k, 0, 1.15)
        body, rib = step(k, 0, .22), step(k, .775, .80)
        w = (2.0 + 2.0 * body) * (1 - .30 * rib)
        h = (1.4 + .75 * body) * (1 - .12 * rib)
        w[-1], h[-1] = w[-1] * .9, h[-1] * .9
        C = U.at(a, z, h + lift * step(k, .25, 0) + .45)
        P, c = tube(C, C - np.stack([0 * a, 0 * a + U.cy, z], -1), w, h, lump=lambda u, t, e=seed: 1 + (crumple(u, t, e) - 1) * (u < .76))
        B.grid(P, "sleeve", c)
        inn = [P[-1], P[-1] * .80 + C[-1] * .20, P[-3] * .72 + C[-3] * .28, np.broadcast_to(C[-4], P[-1].shape)]     # 袖口往里看是深的
        B.grid(np.array(inn), "end", C[-1] + unit(C[-1] - C[-2]) * 4, flip=False)
    # 结
    a, t = np.meshgrid(np.linspace(0, 2 * np.pi, 21), np.linspace(-np.pi / 2, np.pi / 2, 13))
    c = U.at(1.0, 102.3, 2.5)
    e = lambda x, p: np.sign(x) * np.abs(x) ** p
    k = 1 + .07 * np.sin(3 * a + 2.5 * t) + .05 * np.sin(5 * t + 1.0)
    P = c + np.stack([3.5 * e(np.cos(t), .7) * e(np.sin(a), .8) * k, -2.3 * e(np.cos(t), .7) * e(np.cos(a), .8) * k, 3.1 * e(np.sin(t), .85)], -1)
    P[..., 2] += P[..., 0] * -.16
    B.grid(P[::-1], "knot", c)
    # 衣角上的白拉链坠子
    for s in (1, -1):
        o = U.at(64 * s, HEM - 4.2, 2.6)
        r, up = unit(np.cross([0, 0, 1.], unit((o - [0, U.cy, o[2]])))), np.array([0, 0, 1.])
        out = unit(o - [0, U.cy, o[2]])
        x, y = np.meshgrid(np.linspace(-.55, .55, 3), np.linspace(.6, -4.4, 6))
        F = o + r * x[..., None] + up * y[..., None]
        B.sheet(F + out * .22, F - out * .22, "pull")
    v, uv = np.concatenate(B.v) * .01, np.concatenate(B.uv)
    return Part("tied_coat", v, B.f, "tied_coat", uv, .0011, st.ink, bones={"Hips": np.ones(len(v))}, normals=normals(v, B.f))


# ---- 贴图 ----------------------------------------------------------------------------------------------
def paint(st, path):
    im = np.empty((TEX, TEX, 3))
    c = {k: rgb(getattr(st, k)) for k in ("main", "light", "deep", "line", "lining", "white", "fin", "fin_deep")}
    im[:] = c["main"]

    def put(slot, fn, pad=4):
        x, y, w, h = RECT[slot]
        u, t = np.meshgrid((np.arange(-pad, w + pad) + .5) / w, (np.arange(-pad, h + pad) + .5) / h)
        q = np.clip(fn(np.clip(u, 0, 1), np.clip(t, 0, 1)), 0, 1)
        im[y - pad:y + h + pad, x - pad:x + w + pad] = q

    def lay(col, k, much):
        return col + (c[k] - col) * np.clip(much, 0, 1)[..., None]

    def cloth(hgt, soft=2.0, cut=1.0):
        """照高低画：凹处一块边缘利落的淡影，最深的沟里一笔线，高处一点亮。"""
        g = gaussian_filter(hgt, soft)
        d = (g - gaussian_filter(g, 26)) / max(g.std(), 1e-6)
        col = np.broadcast_to(c["main"], (*g.shape, 3)).copy()
        col = lay(col, "light", .55 * step(d, .75 * cut, 1.15 * cut))
        col = lay(col, "deep", .60 * step(d, -.55 * cut, -.85 * cut))
        return lay(col, "line", .55 * step(d, -1.35 * cut, -1.75 * cut))

    def back(u, t):
        a = 60 + 120 * u
        col = cloth(drape(a, t))
        rib = step(t, .845, .85)
        col = lay(col, "deep", rib * .42 * (np.sin(u * 2 * np.pi * 62) > .2))
        col = lay(col, "line", .75 * bell(t, .845, .0045))
        zip_ = step(u, .040, .036)
        col = lay(col, "white", zip_)
        col = lay(col, "line", .7 * bell(u, .040, .004) + .55 * bell(u, .018, .003) + .35 * zip_ * (np.sin(t * 2 * np.pi * 70) > .75))
        return lay(col, "line", .35 * bell(t, .0, .02))
    put("back", back)
    put("wrap", lambda u, t: cloth(crumple(t, u * 2 * np.pi, 1.0), 1.5))

    def sleeve(u, t):
        col = cloth(np.where(t < .76, crumple(t, u * 2 * np.pi, 1.1), 1.0), 1.5)
        rib = step(t, .775, .78)
        col = col * (1 - rib[..., None]) + c["main"] * rib[..., None]
        col = lay(col, "deep", rib * .50 * (np.sin(u * 2 * np.pi * 26) > .1))
        return lay(col, "line", .8 * bell(t, .778, .006))
    put("sleeve", sleeve)
    put("knot", lambda u, t: cloth(np.sin(6 * np.pi * u + 5 * t) + .7 * np.sin(9 * t + 4 * np.pi * u + 1), 2.0))

    def hood(u, t):
        x = u * 2 - 1
        col = cloth(np.sin(9 * x + 3 * t) * t + .6 * np.sin(5 * t + 2 * np.abs(x)), 3)
        col = lay(col, "line", .75 * bell(x, 0, .008))                                        # 帽顶的缝
        for q in (-.035, .035):
            col = lay(col, "line", .5 * bell(x, q, .005) * (np.sin(t * 2 * np.pi * 40) > 0))
        edge = 1 - np.maximum(np.abs(x), 0)
        return lay(col, "deep", .55 * step(edge, .10, .04))
    put("hood", hood)

    def fin(u, t):
        col = np.broadcast_to(c["fin"], (*u.shape, 3)).copy()
        col = lay(col, "fin_deep", .8 * step(np.abs(u - .5), .30, .36))
        for q in (-.2, 0, .2):
            col = lay(col, "fin_deep", .8 * bell(u - .5, q * t, .012) * step(t, .15, .3))
        return col
    put("fin", fin)
    put("edge", lambda u, t: np.broadcast_to(c["deep"], (*u.shape, 3)))
    put("end", lambda u, t: np.broadcast_to(c["lining"], (*u.shape, 3)))
    put("pull", lambda u, t: lay(lay(np.broadcast_to(c["white"], (*u.shape, 3)).copy(), "line", .6 * bell(t, .25, .02)), "deep", .4 * step(u, .7, .8)))
    Image.fromarray((im * 255).round().astype("u1")).save(path)
    return path


def build(b=None, st=None):
    return [coat(st or Style())]


def mats(texdir, st=None):
    st = st or Style()
    os.makedirs(texdir, exist_ok=True)
    return {"tied_coat": Mat("#FFFFFF", st.shade, paint(st, os.path.join(texdir, "tied_coat.png")))}
