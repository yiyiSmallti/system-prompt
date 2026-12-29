"""Claude 的饰品：圆框眼镜、左耳上方的雏菊和丝带、流苏耳环、左手腕的珠串；眼镜单独拿出来给配角用。

    build(st=WEAR["claude"])  mats(texdir, st=WEAR["claude"])             一整套
    build(st=WEAR["landlord"]) / glasses(Glasses(...))                    只要眼镜，材质 glasses、glasses_lens

内部用厘米，坐标 (x, y, z) 和世界同向：y 朝后，z 从下巴尖量起，所以「往前 d」写成 y = -d；写参数的地方一律用 (x, d, z)，和 head.py 一致。
眼镜自己找位置：Glasses.face 给谁的脸，就贴着谁的鼻梁、脸颊架上去，并且离开他睁眼、眨眼、笑眼时的睫毛。
"""
import functools
import math
import os
from dataclasses import dataclass, field, replace

import numpy as np
from PIL import Image
from scipy.interpolate import PchipInterpolator

import ear as EAR
import face as FC
import hair as HR
import head as H
import mesh
import who_claude
from parts import Mat, Part
from shirt import Cell, mix, offset, rgb, sheet

CHIN = 1.409
step, unit = H._step, HR.unit


# ---- 参数 ---------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Glasses:
    """一副眼镜，长度厘米。wire 是镜圈的（正面看多宽, 前后多厚）；top、bottom 是上半圈、下半圈粗细的倍数，0 就没有那半圈。"""
    at: tuple = (3.22, 6.66)               # 镜片中心 (x, z)
    half: tuple = (2.30, 2.26)             # 镜片半宽、半高
    square: float = 2.0                    # 2 是正圆，越大越方
    slant: float = 0.0                     # 外侧上挑多少（每厘米）
    wire: tuple = (.115, .115)
    plastic: bool = False                  # 板材框：截面带棱，镜腿扁
    top: float = 1.0
    bottom: float = 1.0
    ends: tuple = None                     # 只有下半圈的细丝：里、外两头比水平高多少度
    bridge: tuple = (150, .42)             # 鼻梁架接在镜圈的哪个角度（度，180 是正内侧），往上拱多高
    pads: bool = True                      # 鼻托
    wrap: float = .10                      # 两片镜片往两边斜过去多少
    frame: str = "#D8955F"
    shade: str = "#A9768C"
    ink: str = "#6A3526"
    ink_w: float = .00042
    lens: str = "#FFFFFF"                  # 镜片颜色
    clear: float = .02                     # 镜片有多不透明
    glare: float = .26                     # 反光道多亮，0 不画
    push: tuple = None                     # 推在头顶：(镜片中心往前 d, 高 z, 仰起多少度)
    over: float = 0                        # 鼻梁架和鼻托往镜头挪近多少米：刘海的尖正好垂在鼻梁上时不挡住它
    face: object = field(default_factory=FC.Style)


@dataclass(frozen=True)
class Style:
    orange: str = "#EC6530"                # 丝带
    orange_deep: str = "#B9401F"
    cream: str = "#FAEFE2"
    black: str = "#443C44"
    gold: str = "#F0B85A"
    silk: str = "#F4C878"                  # 流苏
    bead: str = "#F08226"
    ink: str = "#4A1D1A"
    daisy: who_claude.Daisy = who_claude.DAISY
    room: float = .20                      # 头发比 ROOM 蓬出来多少厘米，丝带跟着往外让
    wrist: float = 53.6                    # 手链在左手腕的位置（离身体中线）；衬衫袖口要在它里侧
    glasses: Glasses = field(default_factory=lambda: Glasses(at=(3.32, 6.84), half=(2.40, 2.38), ends=(18, -30), wrap=.38, wire=(.070, .070), bridge=(176, .32), frame="#B57C42", shade="#7E502D", ink="#6E4020", ink_w=.0002,
                                                             clear=0, glare=0, over=.02, face=who_claude.FACE))
    sash: str = "black"                    # 三色丝带里黑的那两片换成哪种颜色（orange 就只剩橙和奶白）
    pearl: tuple = ()                      # 花心珠子的 (暗, 中, 亮) 三色；空着就是原画的金色
    with_flower: bool = True
    with_earrings: bool = True
    with_bracelet: bool = True


def V(x, d, z):
    return np.array([x, -d, z], float)


def pts(q):
    return np.array(q, float) * [1, -1, 1]


# ---- 形体 ---------------------------------------------------------------------------------------------
class Bag:
    """把小零件攒成一件。每加一个都按体积把朝向摆正。"""

    def __init__(self):
        self.v, self.f, self.uv, self.n, self.w, self.k = [], [], [], [], [], 0

    def add(self, v, f, uv, t=None, thin=1.0, closed=True):
        """t 是这个零件每个顶点在飘动链上走到第几节，None 就跟着骨头。"""
        v = np.asarray(v, float)
        if closed and HR.volume(v, f) < 0:
            f = mesh.flip(f)
        self.v.append(v), self.uv.append(np.asarray(uv, float))
        self.f += [[int(i) + self.k for i in q] for q in f]
        self.w.append(np.full(len(v), -9.0) if t is None else np.asarray(t, float))
        self.n.append(np.broadcast_to(thin, (len(v),)).astype(float))
        self.k += len(v)

    def part(self, name, mat, ink, color, bones=("Head",), at=CHIN, chain=None, **k):
        v, t = np.concatenate(self.v), np.concatenate(self.w)
        sp = []
        if chain:
            n = len(chain["points"]) - 1
            on = t > -5
            w = {i: np.where(on, np.clip(t - i + .5, 0, 1) - (np.clip(t - i - .5, 0, 1) if i < n - 1 else 0), 0) for i in range(n)}
            sp = [dict(chain, parent="Head", points=[tuple(q) for q in np.array(chain["points"]) * .01 + [0, 0, at]], w=w)]
        return Part(name, v * .01 + [0, 0, at], self.f, mat, np.concatenate(self.uv), ink, color, bones={b: np.full(len(v), 1 / len(bones)) for b in bones},
                    springs=sp, thin=np.concatenate(self.n), **k)


def quads(m, n):
    return [[i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j] for i in range(m - 1) for j in range(n - 1)]


def box(cell):
    """贴图上的一格 (u0, v0, u1, v1)：0..1 的坐标 -> uv。"""
    u0, v0, u1, v1 = cell
    return lambda a: np.stack([u0 + (u1 - u0) * a[..., 0], v0 + (v1 - v0) * a[..., 1]], -1).reshape(-1, 2)


FULL = box((.01, .01, .99, .99))


def tube(C, N, w, h, n=6, closed=False, hard=False, uv=FULL):
    """沿 C 扫一根管子：N 是截面的宽方向，w、h 是宽、厚的一半。两头收圆封口。贴图 u 沿长度，v 绕一圈。"""
    C, N = np.asarray(C, float), np.asarray(N, float)
    m = len(C)
    T = unit(np.roll(C, -1, 0) - np.roll(C, 1, 0) if closed else np.gradient(C, axis=0))
    N = unit(N - T * (N * T).sum(1, keepdims=True))
    B = np.cross(T, N)
    w, h = [np.broadcast_to(np.asarray(a, float), (m,)).copy() for a in (w, h)]
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
    if hard:                                                                  # 八边的圆角方：平面带小倒角
        n, a, c = 8, None, .74
        co, si = np.array([1, 1, c, -c, -1, -1, -c, c, 1]), np.array([-c, c, 1, 1, c, -c, -1, -1, -c])
    else:
        a = np.linspace(0, 2 * np.pi, n + 1)
        co, si = np.cos(a), np.sin(a)
        co[-1], si[-1] = co[0], si[0]
    rows = [(i, 1, 0) for i in range(m)]
    if closed:
        rows, s = rows + [(0, 1, 0)], np.append(s, s[-1] + np.linalg.norm(C[0] - C[-1]))
    else:
        rows = [(0, .55, -.6)] + rows + [(m - 1, .55, .6)]
        s = np.concatenate([[0], s, [s[-1]]])
    G = np.array([C[i] + T[i] * e * min(w[i], h[i]) + k * (N[i] * w[i] * co[:, None] + B[i] * h[i] * si[:, None]) for i, k, e in rows])
    U = np.stack(np.broadcast_arrays((s / s[-1])[:, None], np.linspace(0, 1, n + 1)[None]), -1)
    v, f, u = G.reshape(-1, 3), quads(len(rows), n + 1), uv(U)
    if not closed:
        k = len(v)
        ends = [C[0] - T[0] * min(w[0], h[0]), C[-1] + T[-1] * min(w[-1], h[-1])]
        v, u = np.concatenate([v, ends]), np.concatenate([u, uv(np.array([[0, .5], [1, .5]]))])
        o = (len(rows) - 1) * (n + 1)
        f = f + [[j + 1, j, k] for j in range(n)] + [[o + j, o + j + 1, k + 1] for j in range(n)]
    return v, f, u


def lathe(prof, at, axis, n=8, uv=FULL, wave=None, up=None):
    """旋转体：prof 是 (半径, 沿轴多远)，两端半径 0 就是尖。uv v 沿轮廓，u 绕一圈。wave(角度) 给半径乘上花边。"""
    ax = unit(np.asarray(axis, float))
    a = unit(np.cross(ax, up if up is not None else ([0, 1, 0] if abs(ax[1]) < .9 else [1, 0, 0])))
    b = np.cross(ax, a)
    th = np.linspace(0, 2 * np.pi, n + 1)
    d = np.cos(th)[:, None] * a + np.sin(th)[:, None] * b
    d[-1] = d[0]
    k = np.ones(n + 1) if wave is None else wave(th)
    k[-1] = k[0]
    prof = np.array(prof, float)
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(prof, axis=0).T))])
    s /= s[-1]
    v, u, f, ids = [], [], [], []
    for i, (r, h) in enumerate(prof):
        c = np.asarray(at, float) + ax * h
        ids.append(np.arange(n + 1) + len(v) if r > 0 else np.full(n + 1, len(v)))
        if r > 0:
            v += list(c + d * (r * (1 + (k - 1) * min(1, 2 * s[i])))[:, None])
            u += [(j / n, 1 - s[i]) for j in range(n + 1)]
        else:
            v.append(c), u.append((.5, 1 - s[i]))
    for A, B in zip(ids[:-1], ids[1:]):
        for j in range(n):
            q = [A[j], A[j + 1], B[j + 1], B[j]]
            q = [x for i, x in enumerate(q) if x != q[i - 1]]
            f.append(q)
    return np.array(v), f, uv(np.array(u))


def ball(at, r, n=8, m=5, axis=(0, 0, 1), uv=FULL, flat=None):
    """珠子。flat 给一个朝向时贴图从那边正投影，高光总在朝外的一面。"""
    a = np.linspace(0, np.pi, m)
    v, f, u = lathe([(r * math.sin(x) if 0 < i < m - 1 else 0, -r * math.cos(x)) for i, x in enumerate(a)], at, axis if flat is None else flat, n, uv)
    if flat is not None:
        z = unit(np.asarray(flat, float))
        rt = unit(np.cross([0, 0, 1.0], z)) if abs(z[2]) < .95 else np.array([1.0, 0, 0])
        q = (v - at) / r
        u = uv(np.stack([.5 + .48 * q @ rt, .5 + .48 * q @ np.cross(z, rt)], -1))
    return v, f, u


# ---- 眼镜 ---------------------------------------------------------------------------------------------
def _oval(g, a, grow=0.0):
    """镜圈的平面形状：角度（弧度，0 朝外）-> 相对镜片中心的 (x, z)。"""
    e = 2 / g.square
    x = (g.half[0] + grow) * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** e
    z = (g.half[1] + grow) * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** e
    return x, z + g.slant * x


@functools.lru_cache(8)
def _need(key):
    """这张脸各处要求镜片至少在多前面：(点 (x, z), d)。皮肤留一点缝，睫毛按睁、眨、笑、惊讶几种表情取最前。"""
    st = _need.face
    S = H.Surface(st.face.rings)
    x, z = [a.ravel() for a in np.meshgrid(np.linspace(.30, 6.0, 39), np.linspace(3.6, 9.6, 41))]
    P, D = [np.stack([x, z], -1)], [FC.depth(S, st.face, x, z) + .13]
    for e in (None, "Blink", "BlinkSmile", "Wide", "Angry"):
        f = st.face if e is None else FC.expression(st, e)[0]
        for lift, make in ((.26, FC._lash), (.20, FC._lower)):
            if make is FC._lash or st.lower:
                p = make(S, f, st)[0]
                p = p[p[:, 0] > 0]
                P.append(p[:, [0, 2]]), D.append(p[:, 1] + lift)
    return np.concatenate(P), np.concatenate(D)


def _seat(g):
    """镜片所在的浅弧面 (x, z) -> d（x >= 0）：两边斜着往后，刚好让过脸颊、鼻梁和睫毛。"""
    _need.face = g.face
    q, need = _need(repr(g.face))
    form = lambda x, z: -g.wrap * x - ((x - g.at[0]) ** 2 + (z - g.at[1]) ** 2) / 44
    x, z = (q[:, 0] - g.at[0]) / (g.half[0] + .12), (q[:, 1] - g.at[1]) / (g.half[1] + .12)
    k = np.hypot(x, z) < 1
    if g.ends:                                                                  # 没有上半圈，只看那根丝底下
        k &= (np.hypot(x, z) > .84) & (z < math.sin(math.radians(max(g.ends))) + .05)
    d0 = (need[k] - form(*q[k].T)).max()
    return lambda x, z: d0 + form(x, z)


def _arc(k, lo=.06):
    """镜圈哪一段有框：粗细 k 大于 lo 的那一段连续角度，全有就返回 None。"""
    on = k > lo
    if on.all():
        return None
    i = np.where(on & ~np.roll(on, 1))[0][0]
    return (i + np.arange(on.sum())) % len(k)


def glasses(g=None):
    """一副眼镜 -> [glasses, glasses_lens]，跟着头。"""
    g = g or Glasses()
    seat = _seat(g)
    cx, cz = g.at
    n = 36 if g.square > 2.4 else 28
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    if g.square > 2.4:                                                         # 方框的四个角多分几段
        x, z = _oval(g, np.linspace(0, 2 * np.pi, 2001))
        s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(z)))])
        a = np.interp(np.arange(n) / n * s[-1], s, np.linspace(0, 2 * np.pi, 2001))
    if g.ends:
        a = np.radians(np.linspace(180 - g.ends[0], 360 + g.ends[1], 24))
        k = np.ones(24)
    else:
        k = g.bottom + (g.top - g.bottom) * step(-.30, .30, np.sin(a))
    x, z = _oval(g, a)
    rim = np.stack([cx + x, -seat(cx + x, cz + z), cz + z], -1)
    q = np.gradient(rim, axis=0) if g.ends else np.roll(rim, -1, 0) - np.roll(rim, 1, 0)
    out = unit(np.stack([q[:, 2], 0 * a, -q[:, 0]], -1))
    w, h = g.wire[0] / 2, g.wire[1] / 2
    bag, lens = Bag(), Bag()
    nose = Bag() if g.over else bag
    ids = np.arange(len(k)) if g.ends else _arc(k)
    ring = lambda s: tube((rim if ids is None else rim[ids]) * [s, 1, 1], (out if ids is None else out[ids]) * [s, 1, 1],
                          w * (k if ids is None else k[ids]), h * (np.maximum(k, .5) if ids is None else np.maximum(k[ids], .5)), 5, ids is None, g.plastic)
    # 鼻梁架
    t = math.radians(g.bridge[0])
    bx, bz = _oval(g, np.array([t]))
    p0 = np.array([cx + bx[0], 0, cz + bz[0]])
    p0[1] = -seat(p0[0], p0[2])
    S = H.Surface(g.face.face.rings)
    top = p0[2] + g.bridge[1]
    mid = max(-p0[1] + .06, float(FC.depth(S, g.face.face, .02, top)[0]) + .15 + h)
    C = mesh.catmull([p0, (p0[0] * .55, -(mid * .7 - p0[1] * .3), top - g.bridge[1] * .22), (0, -mid, top), (-p0[0] * .55, -(mid * .7 - p0[1] * .3), top - g.bridge[1] * .22), p0 * [-1, 1, 1]], 9)
    bw = w * (1.0 if g.plastic else .92)
    nose.add(*tube(C, np.tile([0, 0, 1.0], (9, 1)), bw, h * .92, 5, False, g.plastic))
    # 镜腿：从镜圈外侧上方接出去，搭过耳朵根，顺着耳后弯下来
    t = math.radians(g.ends[1] if g.ends else 24 if g.square < 2.4 else 38)
    ex, ez = _oval(g, np.array([t]))
    e = np.array([cx + ex[0], cz + ez[0]])
    ed = seat(*e)
    if g.push:
        path = [(e[0], ed, e[1]), (e[0] + .55, ed - .25, e[1] + .02), (7.6, ed - 3.4, e[1] + .3), (8.6, ed - 7.0, e[1] - .2), (8.2, ed - 9.6, e[1] - 1.6)]
    elif g.ends:                                                                # 从镜圈外端直接往后走，正面看不出一截横的
        path = [(e[0], ed, e[1]), (e[0] + .06, ed - .35, e[1] + .02), (e[0] + .24, 4.9, e[1] + .12), (6.45, 2.6, 7.3)] + [tuple(np.array(q) + EAR.Ear(**g.face.ear).at - EAR.Ear().at) for q in ((7.05, .30, 8.80), (7.02, -.9, 8.98), (6.92, -1.95, 8.55), (6.76, -2.72, 7.55), (6.50, -3.05, 6.45))]
    else:
        path = [(e[0], ed, e[1]), (e[0] + .40, ed - .12, e[1] + .05), (max(6.42, e[0] + .62), 5.55, e[1] + .06 + (8.42 - e[1]) * .22), (6.98, 2.6, 8.42), (7.05, .30, 8.86), (7.02, -.9, 8.98), (6.92, -1.95, 8.55),
                (6.76, -2.72, 7.55), (6.50, -3.05, 6.45)]
    L = mesh.catmull(pts(path), 60)
    s = np.linspace(0, 1, 60)
    key = np.array([0, .05, .20, .42, .60, .69, .76, .83, .91, 1])                 # 耳朵那里弯，多分几段
    L = np.stack([np.interp(key, s, L[:, i]) for i in range(3)], -1)
    lw = PchipInterpolator([0, .06, .3, .8, 1], [1.0, 1.25, 1.0, 1.0, 1.25] if not g.plastic else [1.0, 1.15, .95, .8, .85])(key) * (w if not g.plastic else g.wire[0] * .62)
    ld = np.full(10, h * .95 if not g.plastic else h * .72)
    for s_ in (1, -1):
        m = np.array([s_, 1, 1.0])
        v, f, u = ring(s_)
        kk = k if ids is None else k[ids]
        kk = np.append(kk, kk[0]) if ids is None else np.concatenate([kk[:1], kk, kk[-1:]])
        kk = np.repeat(np.clip(kk, .3, 1), 9 if g.plastic else 6)
        bag.add(v, f, u, thin=np.concatenate([kk, np.full(len(v) - len(kk), .5)]))
        bag.add(*tube(L * m, np.tile([0, 0, 1.0], (10, 1)), lw, ld, 5, False, g.plastic))
        if g.pads:                                                             # 鼻托：一根弯丝，一片小椭圆，贴着鼻梁两侧
            pz = cz + g.half[1] * .02
            px = .60
            pd = float(FC.depth(S, g.face.face, px, pz)[0]) + .07
            rx = cx - (g.half[0] * math.sqrt(max(1 - .06 ** 2, 0)))
            base = np.array([rx, -seat(rx, pz + .1), pz + .14])
            tip = np.array([px + .02, -pd, pz])
            nose.add(*tube(np.array([base, (base + tip) / 2 + [0, .10, .10], tip]) * m, np.tile([0, 0, 1.0], (3, 1)), .032, .032, 4), thin=.12)
            v, f, u = ball([0, 0, 0], 1, 6, 4, uv=FULL)
            nrm = unit(np.array([.62, -.78, 0]))
            side = np.cross(nrm, [0, 0, 1.0])
            v = tip + nrm * v[:, :1] * .045 + side * v[:, 1:2] * .10 + np.array([0, 0, 1.0]) * v[:, 2:] * .20
            nose.add(v * m, f, u, thin=.12)
        if not g.clear and not g.glare:                                        # 看不见的镜片不做
            continue
        rr = [0, .55, 1.0]
        sg = 24
        b = np.linspace(0, 2 * np.pi, sg, endpoint=False)
        bx, bz = _oval(g, b, -.01)
        X, Z = [np.concatenate([[c], *(c + q * r for r in rr[1:])]) for c, q in ((cx, bx), (cz, bz))]
        v = np.stack([X * s_, -(seat(X, Z) + .10 * (1 - np.concatenate([[0], np.repeat(rr[1:], sg)]) ** 2)), Z], -1)
        f = [[0, 1 + j, 1 + (j + 1) % sg] for j in range(sg)] + [[1 + j, 1 + sg + j, 1 + sg + (j + 1) % sg, 1 + (j + 1) % sg] for j in range(sg)]
        c = np.cross(v[f[0][1]] - v[0], v[f[0][2]] - v[0])
        u = np.stack([.5 + (v[:, 0] - s_ * cx) / (2.1 * g.half[0]), .5 + (Z - cz) / (2.1 * g.half[1])], -1)
        lens.add(v, f if c[1] < 0 else mesh.flip(f), u, closed=False)
    out = [bag.part("glasses", "glasses", g.ink_w, g.ink)] + ([nose.part("glasses_nose", "glasses_nose", g.ink_w, g.ink)] if g.over else []) + ([lens.part("glasses_lens", "glasses_lens", 0, g.ink)] if lens.v else [])
    if g.push:
        d, zz, deg = g.push
        r = math.radians(deg)
        o = np.array([0, -seat(cx, cz), cz])
        for p in out:
            q = (p.v - [0, 0, CHIN]) * 100 - o
            y, z = q[:, 1] * math.cos(r) + q[:, 2] * math.sin(r), -q[:, 1] * math.sin(r) + q[:, 2] * math.cos(r)
            p.v = np.stack([q[:, 0], y - d, z + zz], -1) * .01 + [0, 0, CHIN]
    return out


def _glasses_mats(t, g):
    n = 128
    v = (np.arange(n) + .5)[:, None] / n * np.ones((1, n))
    u = v.T
    col = np.ones((n, n, 3)) * rgb("#FFFFFF")
    lay = lambda c, m: col + (rgb(c) - col) * np.clip(m, 0, 1)[..., None]
    col = lay("#8A6470", .55 * step(.10, .02, np.abs(v - .5)))                     # 朝里的一面
    col = lay(mix(g.frame, "#5A3040", .5), .25 * step(.94, 1.0, u) + .25 * step(.06, 0, u))
    Image.fromarray((np.clip(col, 0, 1) * 255 + .5).astype("uint8")).save(t + "/glasses.png")
    n = 256
    y, x = np.mgrid[0:n, 0:n]
    x, y = (x + .5) / n * 2 - 1, 1 - (y + .5) / n * 2
    tint = rgb(g.lens)
    a = g.clear * (1 + .25 * step(-.6, .9, y) if g.clear > .3 else np.ones_like(x))
    s = x * .80 + y * .60                                                       # 反光道斜着走：一宽一窄，两头收掉
    w = x * -.60 + y * .80 + .16
    line = lambda c, h: step(h + .02, h - .02, np.abs(s - c))
    m = np.maximum(line(-.30, .115), line(-.06, .038)) * step(.86, .56, np.abs(w - .08)) * step(-.42, -.05, w + .2) * step(.08, -.12, y)      # 只在下半片，不糊住眼睛
    edge = step(.84, .89, np.hypot(x, y)) * step(-.35, -.75, y * .8 + x * -.5) * .55     # 下缘一线
    m = np.maximum(m, edge) * g.glare
    al = m + a * (1 - m)
    c = (np.ones(3) * m[..., None] + tint * (a * (1 - m))[..., None]) / np.maximum(al, 1e-3)[..., None]
    Image.fromarray((np.clip(np.dstack([c, al]), 0, 1) * 255 + .5).astype("uint8"), "RGBA").save(t + "/glasses_lens.png")
    frame = Mat(g.frame, _mul(g.frame, g.shade), t + "/glasses.png", kind="leather" if g.plastic else "metal")
    return {"glasses": frame, **({"glasses_nose": replace(frame, near=g.over)} if g.over else {}),
            "glasses_lens": Mat("#FFFFFF", "#FFFFFF", t + "/glasses_lens.png", alpha=True, kind="flat")}


def _mul(a, b):
    return "#%02X%02X%02X" % tuple(int(round(float(x) * 255)) for x in rgb(a) * rgb(b))


# ---- 雏菊和丝带 ---------------------------------------------------------------------------------------
# 花瓣、丝带的画都从立绘上分出来（art/claude/daisy_*.png 透明底，花心在正中偏左下；ribbons.png 是拉直的四条：圈、橙、米白、黑，从根到梢）
ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), "art", "claude")
MID, PER = np.array([611., 636.]) / 1254, 143. / 1254                         # 花心在画里的位置，一厘米占画的多少

# 丝带底下的头发有多大：高度、前缘、半宽、后缘、最宽处的深度
ROOM = np.array([
    [-14, 2.0, 20.0, -26.0, -14.0], [-10, 2.0, 17.7, -24.0, -12.0], [-6, 2.0, 15.0, -21.0, -10.5], [-2, 2.5, 12.5, -18.0, -9.0], [0, 3.0, 11.5, -17.0, -8.5], [2, 3.5, 10.6, -16.0, -8.0], [4, 4.0, 9.5, -15.3, -8.0],
    [6, 4.5, 8.7, -14.8, -8.0], [8, 5.5, 8.4, -14.5, -8.0], [10, 8.0, 8.6, -14.3, -7.5], [12, 9.5, 9.5, -14.2, -7.0], [14, 10.2, 9.5, -14.0, -6.0], [16, 10.0, 9.0, -13.5, -4.0], [18, 9.2, 7.9, -12.8, -3.5],
    [20, 7.4, 7.1, -11.0, -2.5], [21, 5.4, 6.2, -8.8, -.95], [22, 3.8, 4.8, -7.1, -.7], [22.75, 2.5, 3.3, -5.0, -.4], [23.2, 1.4, 1.8, -2.5, -.05], [23.35, .4, 0, .4, .4]])


class Around:
    """头发外壳：把点推到壳外至少 gap 厘米。"""

    def __init__(self, st):
        self.sh, self.more = HR.Shell(ROOM), st.room

    def off(self, p):
        d, n = self.sh.sd(p * [1, -1, 1])
        return d - self.more, n * [1, -1, 1]

    def out(self, p, gap, soft=.5):
        s = p.shape
        p = p.reshape(-1, 3)
        d, n = self.off(p)
        return (p + n * (np.logaddexp(0, (gap - d) / soft * 2) * soft / 2)[:, None]).reshape(s)


def _petals(st):
    """两层花瓣加一颗珠子：画直接铺在微微鼓起、边上往后翻的面上，里面那层比外面的高半厘米；背面也有里圈和珠子，从背后看还是一整朵。
    压到头皮的花瓣让出来，贴着头发弯过去。返回零件和每个点朝前（1）还是朝后（-1）。"""
    D, sk, bag, face = st.daisy, HR.Skull(), Bag(), []
    C, n, rt, up = D.frame()
    a = np.linspace(0, 2 * np.pi, 41)[:-1]

    def lay(rings, high, cell, r=1.0, n_=40, front=1):
        q = np.concatenate([[[0, 0]], *(k * r * np.stack([np.cos(a[::40 // n_]), np.sin(a[::40 // n_])], -1) for k in rings)])
        h = high(np.linalg.norm(q, axis=1) / r)
        v = C + rt * (q[:, :1] * D.wide) + up * q[:, 1:] + n * h[:, None]
        d, m = sk.sd(v * [1, -1, 1])
        v = v + m * [1, -1, 1] * (np.logaddexp(0, (.55 + h - d) / .2) * .2)[:, None]
        m = n_
        f = [[0, 1 + j, 1 + (j + 1) % m] for j in range(m)] + [[1 + i * m + j, 1 + i * m + m + j, 1 + i * m + m + (j + 1) % m, 1 + i * m + (j + 1) % m] for i in range(len(rings) - 1) for j in range(m)]
        bag.add(v, f if front > 0 else mesh.flip(f), cell(np.stack([MID[0] + q[:, 0] * PER, 1 - MID[1] + q[:, 1] * PER], -1)), closed=False)
        face.append(np.full(len(v), front))

    lay((.18, .36, .54, .70, .85, 1.03), D.bloom, box((0, 0, .5, 1)), D.r)
    lay((.30, .50, .70, .86, 1.05), lambda s: .42 + .50 * s - .42 * s ** 3, box((.5, 0, 1, 1)), .755 * D.r)
    lay((.40, .70, .88, .97, 1.0), lambda s: .50 + .92 * np.sqrt(np.maximum(1 - s * s, 0)), box((.5, 0, 1, 1)), 1.17, 20)
    lay((.30, .50, .70, .86, 1.05), lambda s: D.bloom(.755 * s) - .16, box((.5, 0, 1, 1)), .755 * D.r, front=-1)
    lay((.40, .70, .88, .97, 1.0), lambda s: -.20 - .70 * np.sqrt(np.maximum(1 - s * s, 0)), box((.5, 0, 1, 1)), 1.17, 20, -1)
    return bag, np.concatenate(face)


# 丝带尾：颜色、路径 (x, d, z)、头尾宽、面朝哪边（离正前几度，头 -> 尾）、归哪条链、尾端 (斜切, 豁口)
TAILS = (("cream", ((9.4, -1.6, 13.0), (9.9, -2.2, 9.0), (10.2, -2.9, 5.0), (10.3, -3.2, 1.2)), (1.0, 2.2), (30, 34), "a", (0, .30)),
         ("orange", ((9.5, -2.2, 13.4), (10.8, -3.1, 8.6), (11.8, -3.9, 3.0), (12.7, -4.6, -2.5)), (1.3, 3.0), (34, 40), "a", (0, .42)),
         ("orange", ((9.6, -3.0, 13.4), (11.2, -4.6, 9.6), (13.1, -5.8, 6.0), (15.0, -6.8, 2.2)), (1.3, 2.9), (46, 56), "b", (1.1, 0)),
         ("black", ((9.8, -2.6, 13.2), (11.4, -6.0, 9.8), (12.4, -8.2, 6.4), (13.4, -9.8, 2.8)), (1.0, 1.9), (90, 104), "b", (.7, 0)))
# 丝带圈：颜色、根、尖 (x, d, z)、根宽、尖宽、面朝哪边、鼓多高、尖和根浮在头发外多少。橙的朝前、黑的朝侧面，正面侧面各看见一只整的
LOOPS = (("orange", (9.1, -2.2, 13.9), (11.4, -2.7, 7.8), 1.2, 3.1, 14, .80, 1.2, .40),
         ("black", (9.6, -3.2, 13.9), (13.0, -4.5, 7.7), 1.0, 2.7, 84, .75, 1.6, .60),
         ("orange", (9.2, -3.2, 14.3), (14.2, -7.4, 10.4), 1.2, 3.2, 50, .90, 1.3, .40))


def _turn(a):
    a = np.radians(a)
    return np.stack([np.sin(a), -np.cos(a), 0 * a], -1)


def _tail(q):
    """一条丝带尾：中面 (m, n, 3)、纸样坐标、沿长度 0..1。"""
    color, path, wd, az, _, cut = q
    t = np.linspace(0, 1, 10)
    C = mesh.catmull(pts(path), 60)
    C = np.stack([np.interp(t, np.linspace(0, 1, 60), C[:, i]) for i in range(3)], -1)
    L = np.linalg.norm(np.diff(C, axis=0), axis=1).sum()
    T = unit(np.gradient(C, axis=0))
    N = _turn(az[0] + (az[1] - az[0]) * t)
    N = unit(N - T * (N * T).sum(1, keepdims=True))
    B = np.cross(T, N)
    w = (wd[0] + (wd[1] - wd[0]) * step(0, .55, t) ** .8) / 2
    v = np.array([-1, -.5, 0, .5, 1])
    G = C[:, None] + B[:, None] * (w[:, None] * v)[..., None]
    end = (cut[0] * v - cut[1] * (1 - 2 * np.abs(v))) * step(.82, 1, t)[:, None]
    G = G + T[:, None] * end[..., None]
    ph = {"cream": 7.6, "orange": 11.2, "black": 9.3}[color]                        # 两条橙的起伏同步，叠着也不互相穿
    big = .26 if color != "cream" else .14
    wave = big * step(.1, .5, t)[:, None] * np.sin(2 * np.pi * (1.25 * t[:, None] + .10 * v) + ph) + .16 * step(.05, .4, t)[:, None] * v ** 2 * np.cos(5 * t[:, None] + ph)
    wave = wave - .30 * step(.45, .0, t)[:, None] * (1 - v ** 2)                      # 上头收着，中间一道沟
    G = G + N[:, None] * wave[..., None]
    U = np.stack([L * t[:, None] + end, w[:, None] * v], -1)
    return G, U, t, N


def _loop(q):
    """一个丝带圈：从根出去，在尖上折回来。"""
    color, a, b, w0, w1, az, puff, *_ = q
    a, b = V(*a), V(*b)
    n = _turn(np.array(float(az)))
    D = b - a
    L = np.linalg.norm(D)
    D = D / L
    n = unit(n - D * (n @ D))
    B = np.cross(D, n)
    s = np.array([0, .16, .32, .52, .72, .87, .965, 1.0, 1.035, 1.13, 1.32, 1.62, 2.0])
    go = np.minimum(s, 2 - s)
    front = np.where(s <= 1, 1, -1)
    belly = puff * np.sin(np.pi * np.clip(go, 0, 1) ** .85) ** .8
    end = .62 * puff * np.sqrt(np.clip(1 - ((go - .80) / .20) ** 2, 0, 1))                # 折回去的地方是圆的
    k = step(.62, .86, go)
    h = np.where(front > 0, belly * (1 - k) + end * k, -(.22 * belly * (1 - k) + end * k))
    w = (w0 + (w1 - w0) * step(0, .75, go)) / 2
    v = np.array([-1, -.34, .34, 1])
    G = a + D * (L * go)[:, None, None] + n * h[:, None, None] + B * (w[:, None] * v)[..., None]
    G = G - n * (.26 * step(.62, .0, go)[:, None] * np.exp(-(v / .5) ** 2) * (front > 0)[:, None])[..., None]
    G = G + D * (.10 * (1 - v ** 2) * step(.6, 1, go)[:, None])[..., None]
    m = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G[:, 1], axis=0), axis=1))])
    return G, np.stack(np.broadcast_arrays(m[:, None], w[:, None] * v), -1)


CHAIN = {"a": ((9.8, -2.0, 11.8), (10.7, -2.7, 7.2), (11.3, -3.4, 2.6), (12.2, -4.2, -2.2)),
         "b": ((10.4, -3.4, 12.0), (12.0, -5.2, 8.8), (13.2, -6.8, 5.4), (14.2, -8.2, 2.4))}


def _ribbons(st, air, cells):
    """两件：跟着各自那条链的尾，圈并在 a 里、跟头。"""
    # 丝带是照花在 (9.6, -.7, 15.6) 的时候描的：根跟着花走，垂到耳朵边上就不再往里收
    move = lambda G: G + (V(*st.daisy.at) - V(9.6, -.7, 15.6)) * np.stack([step(7, 13.5, G[..., 2]), *np.ones((2, *G.shape[:-1]))], -1)
    shut = lambda G, *i: np.where(np.isin(np.arange(len(G)), i), 0, .07)[:, None] * np.ones((1, G.shape[1]))      # 藏在花底下的断口收成一条边
    out = {}
    for ch in "ab":
        bag, P = Bag(), air.out(move(pts(CHAIN[ch])), .55)
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        for i, q in enumerate(TAILS):
            if q[4] != ch:
                continue
            G, U, t, N = _tail(q)
            gap = .10 + ((.12, 1.00, .55, .08)[i] - .10) * step(.18, .52, t)[:, None] * np.ones((1, 5))      # 上半截贴着头发，压在圈底下
            G = air.out(move(G), gap.ravel(), .6)
            v, f, u, back = sheet(G, shut(G, 0), U, borders=(0, 1, 1, 1))
            k = G[..., 0].size
            # 走到链的第几节：按离链起点多远算
            z = np.interp(np.linalg.norm(v - P[0], axis=1) * np.sign(P[0][2] - v[:, 2] + .3), L, np.arange(4.0), left=-.5)
            z = np.where(v[:, 2] > P[0][2], -.5, z)
            bag.add(v, f, cells["tail%d" % i].uv(u), z, thin=.9, closed=False)
        if ch == "a":
            for i, q in enumerate(LOOPS):
                G, U = _loop(q)
                far = np.minimum(U[:, :1, 0], U[:, :1, 0].max() - U[:, :1, 0]) / U[..., 0].max() * 2                  # 0 在根，1 在圈尖
                G = air.out(move(G), (q[8] + (q[7] - q[8]) * step(.10, .65, far) * np.ones((1, 4))).ravel(), .6)
                v, f, u, back = sheet(G, shut(G, 0, len(G) - 1), U, borders=(0, 0, 1, 1))
                inner = cells["in_" + q[0]](np.stack([np.minimum(u[:, 0], u[:, 0].max() - u[:, 0]) / u[:, 0].max() * 2, .5 + u[:, 1] / 5], -1))
                bag.add(v, f, np.where(back[:, None] > 0, cells["loop%d" % i].uv(u), inner), closed=False)
        out[ch] = (bag, P)
    return out


# ---- 耳环 ---------------------------------------------------------------------------------------------
LOBE = V(*EAR.lobe(EAR.Ear(**who_claude.FACE.ear)))      # 耳钉的位置
LACE = box((1.01, .01, 1.99, .99))      # 金件贴图的右半张：镂空花纹


def _earring(cells):
    """左耳：(金件, 流苏)，各带沿链的位置。尺寸照立绘量：叶形耳钉、一粒镂空长珠、一粒大圆珠、束口、将近四厘米长的流苏。"""
    gold, silk = Bag(), Bag()
    x, y, z = LOBE + [.12, 0, 0]
    down = np.array([0, 0, -1.0])
    at = lambda v: np.clip((z - .4 - v[:, 2]) / 3.1, 0, 1) + np.clip((z - 3.5 - v[:, 2]) / 3.7, 0, 1)
    leaf = lathe(((0, 0), (.17, .13), (.21, .28), (.13, .47), (0, .62)), (x - .02, y, z + .24), down, 6)
    gold.add(*leaf)
    for prof, z0, n, uv in ((((.05, 0), (.05, .30)), .34, 5, FULL),
                            (((0, 0), (.15, .06), (.24, .24), (.25, .44), (.23, .64), (.14, .80), (0, .87)), .58, 7, LACE),
                            (((0, 0), (.10, .04), (.14, .13), (.10, .22), (0, .27)), 1.50, 6, FULL),
                            (((0, 0), (.30, .05), (.52, .22), (.65, .50), (.65, .74), (.52, 1.02), (.30, 1.19), (0, 1.24)), 1.84, 10, LACE),
                            (((.20, 0), (.34, .03), (.36, .14), (.27, .18), (.27, .23), (.39, .27), (.39, .39), (.30, .43)), 3.05, 9, FULL)):
        v, f, u = lathe(prof, (x, y, z - z0), down, n, uv)
        gold.add(v, f, u, at(v))
    lobes = lambda th: 1 + .06 * np.cos(5 * th)
    v, f, u = lathe(((.30, 0), (.44, .10), (.50, .50), (.64, 1.50), (.84, 2.90), (.99, 3.78), (.86, 3.86), (0, 3.55)), (x, y, z - 3.44), down, 12, cells["silk"], lobes)
    k = np.hypot(v[:, 0] - x, v[:, 1] - y) * (v[:, 2] < z - 7.1)
    v[:, 2] += .13 * k * np.sin(7 * np.arctan2(v[:, 1] - y, v[:, 0] - x) + 1)      # 穗子底下剪得不齐
    silk.add(v, f, u, at(v))
    return gold, silk, np.array([(x, y, z - .4), (x, y, z - 3.5), (x, y, z - 7.2)])


# ---- 手链 ---------------------------------------------------------------------------------------------
def _bracelet(st, cells):
    """左手腕：一圈橙珠隔着几颗金珠，手背那面垂一枚小金坠。坐标是世界厘米。"""
    beads, gold = Bag(), Bag()
    a = np.linspace(0, 2 * np.pi, 721)
    e = 2 / 2.35
    co, si = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** e, np.sign(np.sin(a)) * np.abs(np.sin(a)) ** e
    k = (st.wrist - 53.6)
    ry, rz, cy, cz = 2.74 + .16 * k, 1.74, 1.80 - .10 * k, 128.44 - .04 * k
    r = .30
    ring = np.stack([st.wrist + .34 * si, cy + (ry + r + .04) * co, cz + (rz + r + .04) * si], -1)      # 手背那边滑下去一点
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(ring, axis=0), axis=1))])
    n = int(s[-1] / (2 * r * .985))
    t = (np.arange(n) + .5) / n * s[-1]
    Q = np.stack([np.interp(t, s, ring[:, i]) for i in range(3)], -1)
    mid = np.array([st.wrist, cy, cz])
    last = np.argmax(Q[:, 2] - .15 * np.abs(Q[:, 1] - cy))
    for i, p in enumerate(Q):
        n_ = unit((p - mid) * [0, 1, 1.6])
        if (i - last) % 7 in (1, 6):
            gold.add(*ball(p, r * .86, 6, 4, (1, 0, 0)))
        else:
            beads.add(*ball(p, r, 8, 4, uv=cells["bead"], flat=n_))
    p = Q[last]
    o = np.array([1.0, 0, 0])                                                   # 垂手时朝下
    th = np.linspace(0, 2 * np.pi, 9)[:-1]
    c = p + [r + .13, 0, .06]
    gold.add(*tube(np.stack([c[0] + .16 * np.cos(th), c[1] + .16 * np.sin(th), c[2] + 0 * th], -1), np.stack([np.cos(th), np.sin(th), 0 * th], -1), .034, .034, 4, True), thin=.6)
    gold.add(*lathe(((0, 0), (.07, .02), (.09, .10), (.23, .30), (.29, .52), (.22, .72), (0, .84)), c + [.12, 0, .02], o, 8))
    return beads, gold


# ---- 贴图 ---------------------------------------------------------------------------------------------
SIZE = 1024


@functools.lru_cache(2)
def _cells():
    C, y = {}, 6
    for i, q in enumerate(TAILS):
        u = _tail(q)[1].reshape(-1, 2)
        C["tail%d" % i] = Cell(6, y, 36., u, SIZE)
        y += C["tail%d" % i].h + 8
    x, top = max(C["tail%d" % i].x + C["tail%d" % i].w for i in range(4)) + 10, 6
    for i, q in enumerate(LOOPS):
        u = _loop(q)[1].reshape(-1, 2)
        C["loop%d" % i] = c = Cell(x, top, (SIZE - x - 8) / (np.ptp(u[:, 0]) + .26), u, SIZE)
        top += c.h + 8
    y = max(y, top)
    for k, (x, w, h) in {"silk": (220, 300, 200), "bead": (530, 128, 128), "in_orange": (670, 128, 64), "in_black": (806, 128, 64)}.items():
        C["_" + k] = (x, y, w, h)
        C[k] = box(((x + 2) / SIZE, 1 - (y + h - 2) / SIZE, (x + w - 2) / SIZE, 1 - (y + 2) / SIZE))
    assert y + 200 < SIZE, y
    return C


def _tones(st, k):
    if k == "orange":
        return st.orange, st.orange_deep, mix(st.orange, "#FFC08A", .50), mix(st.orange_deep, "#5A1A2C", .45)
    if k == "cream":
        return st.cream, mix(st.cream, "#C79F9C", .60), "#FFFFFF", "#A87F86"
    return st.black, mix(st.black, "#1C161E", .65), mix(st.black, "#A096A8", .45), "#17121A"


STRIP = {"loop": 0, "orange": 1, "cream": 2, "black": 3}
SATIN = {"tail": ((30, 91, 101, 112, 121, 148, 255), ((84, 28, 20), (176, 74, 41), (240, 102, 53), (249, 112, 61), (252, 119, 68), (254, 127, 77), (255, 168, 120))),
         "loop": ((30, 93, 104, 112, 117, 152, 255), ((84, 28, 20), (159, 53, 30), (190, 71, 40), (227, 94, 54), (250, 115, 65), (254, 127, 77), (255, 168, 120)))}


def _paint_ribbon(img, c, q, loop):
    """丝带：把画里拉直的那一条照纸样铺上去。圈走到尖上折回来，折到后面去的一半暗一点。"""
    pic = np.asarray(Image.open(ART + "/ribbons.png").convert("RGB")) / 255.
    k = STRIP["loop" if loop and q[0] == "orange" else q[0]]
    w = pic.shape[1] // 4
    pic = pic[:, k * w:(k + 1) * w]
    G = (_loop(q) if loop else _tail(q))[1]
    m, half = G[:, G.shape[1] // 2, 0], np.abs(G[:, -1, 1])
    U, V_ = c.grid(2)
    L = m[-1]
    t = np.clip(U / L, 0, 1)
    y, dark = (1 - np.abs(1 - 2 * t), step(.49, .53, t)) if loop else (t, 0 * t)
    x = np.clip(V_ / np.interp(np.clip(U, 0, L), m, half) / 2 + .5, 0, 1)
    from scipy.ndimage import map_coordinates
    out = np.stack([map_coordinates(pic[..., i], [y * (pic.shape[0] - 1), x * (w - 1)], order=1) for i in range(3)], -1)
    if q[0] == "orange":                                                         # 重画的那张反光太亮、暗处不够深：按绿色的深浅换成立绘上量的颜色
        g, to = SATIN["loop" if loop else "tail"]
        out = np.stack([np.interp(out[..., 1] * 255, g, [k[i] for k in to]) for i in range(3)], -1) / 255
    out = out * (1 - .24 * dark[..., None] * [.7, 1.0, 1.0])
    img[c.y:c.y + c.h, c.x:c.x + c.w] = out.reshape(c.h, 2, c.w, 2, 3).mean((1, 3))


# 重画的那朵比立绘上的亮：花瓣的颜色照立绘上量的明暗分布压回去（重画的 -> 立绘的，红、绿、蓝各一条）
PETAL = (((0, .675, .925, .973, .992, 1), (0, .537, .757, .875, .949, .990)), ((0, .243, .376, .447, .518, .647, 1), (0, .145, .275, .357, .443, .553, .90)),
         ((0, .082, .169, .231, .306, .463, 1), (0, .043, .114, .169, .231, .325, .80)))


def _paint_daisy(path, pearl=()):
    """两层花瓣并排：左边外圈，右边里圈和珠子。"""
    out = np.zeros((512, 1024, 4))
    for i, n in enumerate(("outer", "inner")):
        a = np.asarray(Image.open(ART + f"/daisy_{n}.png").convert("RGBA").resize((512, 512), Image.LANCZOS)) / 255.
        y, x = np.mgrid[0:512, 0:512] / 512 - MID[::-1, None, None]
        far = step(1.17 * PER, 1.24 * PER, np.hypot(x, y))[..., None] if i else 1.0      # 珠子不动
        a[..., :3] += (np.stack([np.interp(a[..., k], *PETAL[k]) for k in range(3)], -1) - a[..., :3]) * far
        if i and pearl:                                                                  # 珠子按原来的深浅换颜色，高光和暗边还在原处
            k = a[..., :3] @ (.30, .59, .11)
            lo, hi = np.percentile(k[(far[..., 0] < .5) & (a[..., 3] > .5)], (4, 97))
            c = np.stack([np.interp((k - lo) / (hi - lo), (0, .5, 1), [rgb(q)[j] for q in pearl]) for j in range(3)], -1)
            a[..., :3] += (c - a[..., :3]) * (1 - far)
        out[:, i * 512:i * 512 + 512] = a
    Image.fromarray((np.clip(out, 0, 1) * 255 + .5).astype("uint8"), "RGBA").save(path)
    return path


def _disc(img, at, base, deep, hi, spec):
    """一颗珠子的正面：下缘压暗，左上一块高光，右下一弯反光。"""
    x0, y0, w, h = at
    y, x = np.mgrid[0:h * 2, 0:w * 2]
    x, y = (x + .5) / w - 1, 1 - (y + .5) / h
    c = np.ones((h * 2, w * 2, 3)) * rgb(base)
    lay = lambda col, m: c + (rgb(col) - c) * np.clip(m, 0, 1)[..., None]
    r = np.hypot(x, y)
    c = lay(deep, .85 * step(.60, .68, np.hypot(x + .16, y - .20)))
    c = lay(hi, .75 * step(.52, .46, np.hypot(x + .22, y - .26)))
    c = lay(hi, .55 * step(.80, .84, r) * step(.95, .91, r) * step(-.2, -.7, y - .5 * x))
    c = lay(spec, .95 * step(1.08, .92, np.hypot((x + .32) / .20, (y - .40) / .15)))
    c = c.reshape(h, 2, w, 2, 3).mean((1, 3))
    img[y0:y0 + h, x0:x0 + w] = c


def _paint(st, path):
    C = _cells()
    img = np.broadcast_to(rgb(st.orange_deep), (SIZE, SIZE, 3)).copy()
    dye = lambda q: (st.sash, *q[1:]) if q[0] == "black" else q
    for i, q in enumerate(TAILS):
        _paint_ribbon(img, C["tail%d" % i], dye(q), False)
    for i, q in enumerate(LOOPS):
        _paint_ribbon(img, C["loop%d" % i], dye(q), True)
    for k in ("orange", "black"):                                               # 圈的里面：背着光，越往根越深
        x0, y0, w, h = C["_in_" + k]
        _, deep, _, ink = _tones(st, st.sash if k == "black" else k)
        t = step(.9, .1, (np.arange(w) + .5) / w)[None, :, None]
        img[y0:y0 + h, x0:x0 + w] = rgb(mix(deep, ink, .12)) * (1 - t) + rgb(mix(deep, ink, .75)) * t
    _disc(img, C["_bead"], st.bead, mix(st.bead, "#A8321E", .60), mix(st.bead, "#FFC070", .55), "#FFF3DC")
    # 流苏：一根根线，扎口处最深，往下散开
    x0, y0, w, h = C["_silk"]
    g = np.random.default_rng(4)
    u, v = np.meshgrid((np.arange(w) + .5) / w, (np.arange(h) + .5) / h)
    c = np.ones((h, w, 3)) * rgb(st.silk)
    lay = lambda col, m: c + (rgb(col) - c) * np.clip(m, 0, 1)[..., None]
    dark = mix(st.silk, "#9C5A2C", .72)
    c = lay(mix(st.silk, "#FFF6D6", .72), step(.08, .16, v) * step(.62, .34, v))      # 上半截迎着光
    for i in range(34):
        p, b, k = (i + g.uniform(-.3, .3)) / 34, g.uniform(.45, 1.0), g.uniform(.25, .9)
        d = np.abs((u - p - .012 * np.sin(3 * v + i) + .5) % 1 - .5)
        c = lay(dark if i % 3 else mix(st.silk, "#FFFFFF", .78), k * step(.0085, .003, d) * step(b + .02, b - .15, v) * step(.0, .06, v))
    for i in range(5):
        d = np.abs((u - (i + .5) / 5 + .5) % 1 - .5)
        c = lay(dark, .60 * step(.030, .012, d) * step(.02, .12, v))                # 五股之间的沟
    c = lay(dark, .75 * step(.12, .03, v) + .8 * step(.955, .975, v) + .25 * step(.80, .95, v))
    img[y0:y0 + h, x0:x0 + w] = c
    Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype("uint8")).save(path)
    return path


def _paint_gold(st, path, n=128):
    """金件：沿着轮廓上亮下暗，中间一道亮，棱上一线深。"""
    v = 1 - (np.arange(n)[:, None] + .5) / n * np.ones((1, n))                     # 1 在上
    u = (np.arange(n)[None] + .5) / n * np.ones((n, 1))
    c = np.ones((n, n, 3)) * rgb(st.gold)
    lay = lambda col, m: c + (rgb(col) - c) * np.clip(m, 0, 1)[..., None]
    c = lay(mix(st.gold, "#B25E2C", .75), .80 * step(.42, .30, v) + .55 * step(.94, 1.0, v))
    c = lay(mix(st.gold, "#FFF6D8", .80), .90 * step(.09, .06, np.abs(v - .68)))
    c = lay(mix(st.gold, "#FFE9A8", .60), .45 * step(.06, .03, np.abs(v - .16)))
    t = 2 * np.pi * u                                                              # 右半张是镂空珠子：斜着交叉的丝，格子里深一点
    net = np.minimum(np.abs(np.sin(5 * t + 9 * v)), np.abs(np.sin(5 * t - 9 * v)))
    lace = c * (1 - .34 * step(.35, .60, net)[..., None] * np.array([.55, .95, 1.4])) + .16 * step(.22, .08, net)[..., None] * (1 - c)
    Image.fromarray((np.clip(np.concatenate([c, lace], 1), 0, 1) * 255 + .5).astype("uint8")).save(path)
    return path


# ---- 对外 ---------------------------------------------------------------------------------------------
FEEL = {"a": dict(kind="ribbon", stiff=.46, drag=.36, gravity=.30, radius=.010, limit=40), "b": dict(kind="ribbon", stiff=.50, drag=.36, gravity=.28, radius=.010, limit=40),
        "tassel": dict(kind="ribbon", stiff=.34, drag=.24, gravity=.55, radius=.006, limit=42)}


def flower(st=None):
    """雏菊和丝带 -> [flower, ribbon_a, ribbon_b]。"""
    st = st or Style()
    C, air, (bag, face) = _cells(), Around(st), _petals(st)
    o, n, *_ = st.daisy.frame()
    v = np.concatenate(bag.v)
    out = [bag.part("claude_flower", "claude_daisy", 0, st.ink, normals=unit((v - o) + n * (5.0 * face)[:, None]))]      # 亮暗按整朵花的弧面分
    for ch, (b, P) in _ribbons(st, air, C).items():
        out.append(b.part("claude_ribbon_" + ch, "charms_claude", .00075, st.ink, chain=dict(name="ribbon_" + ch, points=P, feel=FEEL[ch])))
    return out


def earrings(st=None):
    st = st or Style()
    gold, silk, P = _earring(_cells())
    out = []
    for s, k in ((1, "l"), (-1, "r")):
        m = np.array([s, 1, 1.0])
        for b, name, mat in ((gold, "gold", "charms_claude_gold"), (silk, "silk", "charms_claude")):
            q = b.part(f"claude_tassel_{name}_{k}", mat, .0006, st.ink, chain=dict(name="tassel_" + k, points=P * m, feel=FEEL["tassel"]))
            q.v = q.v * m
            q.f = q.f if s > 0 else mesh.flip(q.f)
            q.uv = q.uv * ([.5, 1] if name == "gold" else [1, 1])
            out.append(q)
    return out


def bracelet(st=None):
    st = st or Style()
    b, g = _bracelet(st, _cells())
    g = g.part("claude_beads_gold", "charms_claude_gold", .0005, st.ink, ("LeftHand",), 0)
    g.uv = g.uv * [.5, 1]
    return [b.part("claude_beads", "charms_claude", .0005, st.ink, ("LeftHand",), 0), g]


def build(b=None, st=None):
    st = st or Style()
    if isinstance(st, Glasses):
        return glasses(st)
    out = glasses(st.glasses) if st.glasses else []
    return out + (flower(st) if st.with_flower else []) + (earrings(st) if st.with_earrings else []) + (bracelet(st) if st.with_bracelet else [])


def mats(texdir, st=None):
    st = st or Style()
    os.makedirs(texdir, exist_ok=True)
    if isinstance(st, Glasses):
        return _glasses_mats(texdir, st)
    out = _glasses_mats(texdir, st.glasses) if st.glasses else {}
    out["charms_claude"] = Mat("#FFFFFF", "#EDD3CD", _paint(st, texdir + "/charms_claude.png"))
    out["claude_daisy"] = Mat("#FFFFFF", "#F0D8D0", _paint_daisy(texdir + "/claude_daisy.png", st.pearl), alpha=True, blend="cutout", near=.055)
    out["charms_claude_gold"] = Mat("#FFFFFF", "#C08E9A", _paint_gold(st, texdir + "/charms_claude_gold.png"), kind="metal")
    return out


_BLACK = dict(plastic=True, frame="#34323A", shade="#8E88A8", ink="#121017", ink_w=.0005, pads=False)
WEAR = {
    "claude": Style(),
    # 便服：花大一圈，丝带只有橙的和一条奶白的
    "claude_casual": Style(sash="orange", pearl=("#BE7A50", "#F0CDA8", "#FFF6E8"), daisy=replace(who_claude.DAISY, r=4.5)),
    # 秦老师：细黑方框，扁、窄
    "teacher_homeroom": Glasses(at=(3.45, 7.10), half=(2.32, 1.42), square=5.0, wire=(.15, .16), bridge=(158, .16), glare=.26, slant=.02, **_BLACK),
    # 程一行：黑粗框，高一点、圆角
    "club_ai_head": Glasses(at=(3.42, 7.02), half=(2.48, 1.86), square=4.0, wire=(.34, .24), top=1.12, bridge=(152, .12), glare=.24, **_BLACK),
    # 音无：淡茶色圆墨镜，细金属框，小
    "record_owner": Glasses(at=(3.42, 7.10), half=(1.92, 1.88), wire=(.12, .12), bridge=(146, .30), frame="#B08A62", shade="#9A7C94", ink="#3A2620", lens="#8A4E34", clear=.58, glare=.30),
    # 汐见阿姨：老花镜推在头顶，红褐板材，上粗下细
    "landlord": Glasses(at=(3.40, 7.0), half=(2.35, 1.55), square=3.4, wire=(.24, .20), plastic=True, bottom=.62, bridge=(150, .14), pads=False,
                        frame="#8A4438", shade="#A07A96", ink="#33151A", glare=.42, clear=.16, push=(10.4, 21.6, 44)),
}
