"""头上戴的：帽子、头巾、头盔、头灯、面具、发夹。每个人一条 Style，写在 WEAR 里。

    parts = build(st=WEAR["guard"]);  specs = mats(texdir, st=WEAR["guard"])
    parts, hair = wear(parts, hair_parts, WEAR["guard"])      # 和头发对一次：帽子里的头发压进去、看不见的剪掉；发夹、面具贴到真的发面上

单位厘米，坐标 (x, y, z)：下巴尖是原点，x 是人物左侧，y 朝后，z 朝上。帽子另有自己的坐标：w 垂直于帽口往上，方位 th 从帽子正前量，90 是左。

帽口不是写死的：从头骨往外量 room 那么厚的头发，得到一圈贴合的帽口，所以换发型只改 room，整体想大一圈改 grow。
每块料都是一张四边形网格（sheet），上色函数拿到的是每个像素在帽子上的真实位置和离边多远，缝线、草编、针脚都按厘米画。
"""
import functools
import math
import os
from dataclasses import dataclass, replace
from types import SimpleNamespace

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import map_coordinates

import body as B
import hair as HR
import mesh
import parts as PT
from parts import Mat, Part

CHIN = 1.409
INK = "#2A2230"


@dataclass(frozen=True)
class Style:
    kind: str = "cap"                    # cap peaked flatcap bowl chef helmet kerchief towel lamp loupe straw cone mask star moon clock paper
    main: str = "#C8353B"                # 大面
    trim: str = "#A3262F"                # 第二色：帽圈、滚边、带子
    dark: str = "#26262E"                # 皮带、帽檐这些深色件
    metal: str = "#D9A83C"
    glow: str = "#F7F3DC"                # 灯、表盘、镜片
    rim: tuple = (12.4, 9.0)             # 帽口（带子）前、后离下巴多高
    room: tuple = (1.3, 1.6, 1.6, 1.3)   # 头皮外面留多厚的头发：前、侧、后、顶
    grow: float = 0.0                    # 整圈再撑大多少
    tall: float = 0.0                    # 帽顶再高多少
    turn: bool = False                   # 反着戴
    roll: float = 0.0                    # 往人物左边歪几度
    visor: tuple = (58, 6.4, 2.7, 1.4)   # 帽檐：左右张到多少度、伸出多长、前端低多少、两侧弯下多少
    brim: tuple = (4.2, 2.7)             # 一圈的帽檐：多宽、外沿低多少
    has: tuple = ()                      # 附件：hole badge caps elastic strap bow cord chip
    at: tuple = (40, 13.5)               # 夹子、面具：贴在头上的方位和高度
    spin: float = 0.0                    # 夹子、面具在自己平面里转多少度（正数往人物右边倒）
    tip: float = 0.0                     # 面具往上仰多少度
    lift: float = 0.0                    # 离发面多远
    scale: float = 1.0
    shell: str = "bob"                   # 夹子先贴在哪层头发上：bob 是女主角那样蓬的，short 是贴头的
    who: str = ""                        # 挂在背后的写人名：背会随体型拉宽压扁，帽子和面具按那个人的身材反着补回来，才还是圆的
    away: tuple = (1.6, 1.2)             # 挂在背后的：离背、离胸口多远（看里面穿多厚）
    loose: bool = True                   # 结的带子、头巾尖要不要飘动链
    size: int = 1024


# ---- 小工具 -------------------------------------------------------------------------------------------
def rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255


def hexof(c):
    return "#%02X%02X%02X" % tuple(int(round(float(v) * 255)) for v in np.clip(c, 0, 1))


def deep(c, k=1.0):
    """同色系更深、偏冷偏紫的折痕色。"""
    return hexof(rgb(c) * (1 - k * np.array([.20, .25, .13])))


def lit(c, k=1.0):
    return hexof(1 - (1 - rgb(c)) * (1 - .16 * k))


def sm(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def curve(xs, ys):
    return PchipInterpolator(np.asarray(xs, float), np.asarray(ys, float))


def polar(r, th, w):
    a = np.radians(th)
    r, a, w = np.broadcast_arrays(np.asarray(r, float), a, np.asarray(w, float))
    return np.stack([r * np.sin(a), -r * np.cos(a), w], -1)


@functools.lru_cache(None)
def skull():
    return HR.Skull()


@functools.lru_cache(None)
def shell(kind):
    if kind == "short":
        import cut_boy
        return HR.Shell(cut_boy.SHELL_BOY)
    return HR.Shell()


def reach(o, d, room, lo=1.0, hi=22.0, field=None):
    """从 o 往 d 走，走到离头皮（或别的曲面）room 那么远要多长。"""
    d = np.atleast_2d(d)
    o = np.broadcast_to(np.asarray(o, float), d.shape)
    s = np.linspace(lo, hi, 127)
    q = o[:, None] + d[:, None] * s[:, None]
    g = (field or skull()).sd((q * [1, -1, 1]).reshape(-1, 3))[0].reshape(q.shape[:2]) - np.broadcast_to(room, len(d))[:, None]
    i = np.where((g < 0).any(1), np.minimum(len(s) - 1 - np.argmax(g[:, ::-1] < 0, 1), len(s) - 2), 0)
    k = np.arange(len(d))
    a, b = g[k, i], g[k, i + 1]
    return s[i] + np.clip(-a / np.where(np.abs(b - a) < 1e-9, 1, b - a), 0, 1) * (s[1] - s[0])


# ---- 坐标架 -------------------------------------------------------------------------------------------
class Frame:
    """局部坐标 -> 世界。M 的三行是局部 x、y、w 轴；S 是最后的各向缩放（背后的东西用来抵消体型）。"""

    def __init__(self, o, M, S=(1, 1, 1)):
        self.o, self.M, self.S = np.asarray(o, float), np.asarray(M, float), np.asarray(S, float)

    def __call__(self, p):
        return self.o + (np.asarray(p, float) @ self.M) * self.S

    def inv(self, q):
        return ((np.asarray(q, float) - self.o) / self.S) @ self.M.T

    def sub(self, o, n, up, spin=0.0):
        """在自己上面再立一个架子：o 是局部位置，n 朝外，up 大致朝上。x 朝看的人的右手边。"""
        return Frame(self(o), look(np.asarray(n, float), np.asarray(up, float), spin) @ self.M, self.S)


def look(n, up, spin=0.0):
    n = unit(n)
    x = unit(np.cross(up, n))
    y = np.cross(n, x)
    c, s = math.cos(math.radians(spin)), math.sin(math.radians(spin))
    return np.stack([x * c + y * s, y * c - x * s, n])


FLAT = Frame((0, 0, 0), np.eye(3))


class Seat(Frame):
    """帽口所在的平面。R(th, w) 是离帽口 w 高的那一圈半径，H 是帽顶该有多高。"""

    def __init__(self, st):
        self.st = st
        self.room = np.array(st.room, float) + st.grow
        f, _, b, top = self.room
        y0, y1 = -8.0 - f, 9.9 + b
        a = math.atan2(st.rim[0] - st.rim[1], y1 - y0)
        k = -1 if st.turn else 1
        c, s = math.cos(a), math.sin(a)
        M = np.array([[k, 0, 0], [0, k * c, -k * s], [0, s, c]], float)
        if st.roll:
            c, s = math.cos(math.radians(st.roll)), math.sin(math.radians(st.roll))
            M = M @ np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]])
        super().__init__((0, (y0 + y1) / 2, sum(st.rim) / 2), M)
        self._t = np.arange(96) * 3.75
        self._r = {}
        self.H = float(reach(self.o, self.M[2], top)[0]) + st.tall

    def ring(self, w):
        w = round(float(w), 2)
        if w not in self._r:
            d = polar(1.0, self._t, 0) @ self.M
            c = -d[:, 1]
            f, s, b, _ = self.room
            room = s + (f - s) * np.clip(c, 0, 1) ** 2 + (b - s) * np.clip(-c, 0, 1) ** 2
            q = np.fft.rfft(reach(self((0, 0, w)), d, room))
            q[6:] = 0                                                              # 只留大弧，鼻梁、眉弓不要带到帽口上
            self._r[w] = np.fft.irfft(q, 96)
        return self._r[w]

    def R(self, th, w=0.0):
        return np.interp(np.asarray(th, float) % 360, np.append(self._t, 360), np.append(self.ring(w), self.ring(w)[0]))


def hang(st, z, lean, under, far):
    """背后的架子：w 朝外（往后），-y 朝上，lean 是下端往外撇几度。under(r) 是离中心 r 处背面有多高、far 是半径，
    架子往外推到背面整个离开衣服 away 那么远。"""
    b = B.Body()
    a = math.radians(lean)
    c, s = math.cos(a), math.sin(a)
    S = np.ones(3)
    if st.who:
        import cast
        import shape
        S = 1 / shape.Fit(cast.SHAPE[st.who]).S["Spine2"]
    up = [0, 0, CHIN * 100]
    fr = Frame(b.torso_at(math.pi, z, 0) * 100 - up, np.array([[1, 0, 0], [0, s, -c], [0, c, s]], float), S)
    T, Z = np.meshgrid(np.radians(np.linspace(100, 260, 41)), np.linspace(.98, 1.335, 48))
    q = fr.inv(b.torso_at(T, Z, st.away[0] * .01).reshape(-1, 3) * 100 - up)
    r = np.hypot(q[:, 0], q[:, 1])
    m = r < far
    fr.o = fr((0, 0, float((q[m, 2] - under(r[m])).max())))
    return fr


# ---- 一块料 -------------------------------------------------------------------------------------------
@dataclass
class Cloth:
    v: np.ndarray
    f: list
    uv: np.ndarray                       # 0..1，v 朝下
    size: tuple                          # 宽、高（厘米）
    grid: dict                           # 每个网格点上的值，上色时插值到像素
    axes: tuple
    paint: object
    mat: str
    ink: float
    ink_color: str
    chain: tuple
    cover: bool
    dense: float
    thin: np.ndarray


def arcs(P, axis):
    d = np.linalg.norm(np.diff(P, axis=axis), axis=2)
    z = np.zeros((1, P.shape[1]) if axis == 0 else (P.shape[0], 1))
    return np.cumsum(np.concatenate([z, d], axis), axis)


def sheet(fr, P, paint, ref=None, pole=(0, 0), wrap=False, tube=False, mat="cloth", ink=.0011, ink_color=INK, chain=None, cover=False, dense=1.0, thin=None, **ex):
    """P (m, n, 3) 局部坐标，一行一行铺。wrap：首尾两列是同一条缝；tube：首尾两行是同一条缝；pole：第一行、最后一行收成一点。
    ref 给一个局部点时按背向它定正面，不给就按封闭体定。ex 是另外要带给上色函数的 (m, n) 数。"""
    P = np.array(P, float)
    if wrap:
        P[:, -1] = P[:, 0]
    if tube:
        P[-1] = P[0]
    for k in (0, 1):
        if pole[k]:
            P[-k] = P[-k].mean(0)
    m, n, _ = P.shape
    g = {k: np.broadcast_to(np.asarray(v, float), (m, n)) for k, v in ex.items()}
    W = fr(P)
    g.update(x=P[..., 0], y=P[..., 1], w=P[..., 2], S=arcs(W, 1), D=arcs(W, 0))
    F = []
    for i in range(m - 1):
        for j in range(n - 1):
            a = i * n + j
            q = [a, a + 1, a + n + 1, a + n]
            if i == 0 and pole[0]:
                q = [a, a + n + 1, a + n]
            elif i == m - 2 and pole[1]:
                q = [a, a + 1, a + n]
            F.append(q)
    V = W.reshape(-1, 3)
    c = fr(np.asarray(ref, float)) if ref is not None else V.mean(0)
    s = sum(np.dot(V[q[0]] - c, np.cross(V[q[i]] - V[q[0]], V[q[i + 1]] - V[q[0]])) for q in F for i in range(1, len(q) - 1))
    if s < 0:
        F = mesh.flip(F)
    thin = np.ones((m, n)) if thin is None else np.broadcast_to(np.asarray(thin, float), (m, n))
    k = max(1, math.ceil(g["S"].max() / 34))                                         # 太长的一圈切成几段摞起来，贴图不浪费
    cut = np.unique(np.round(np.linspace(0, n - 1, k + 1)).astype(int))
    out = []
    for a, b in zip(cut[:-1], cut[1:]):
        J = np.arange(a, b + 1)
        ix = np.arange(m * n).reshape(m, n)[:, J]
        mp = -np.ones(m * n, int)
        mp[ix.ravel()] = np.arange(ix.size)
        f = [[int(mp[i]) for i in q] for q in F if (mp[q] >= 0).all()]
        sub = {q: v[:, J] for q, v in g.items()}
        du, dv = np.linalg.norm(np.diff(W[:, J], axis=1), axis=2).mean(0), np.linalg.norm(np.diff(W[:, J], axis=0), axis=2).mean(1)
        du, dv = np.maximum(du, .02 * du.sum() / len(du)), np.maximum(dv, .02 * dv.sum() / len(dv))
        u, v = np.concatenate([[0], np.cumsum(du)]), np.concatenate([[0], np.cumsum(dv)])
        size = (max(np.linalg.norm(np.diff(W[:, J], axis=1), axis=2).sum(1).max(), .3), max(v[-1], .3))
        u, v = u / u[-1], v / v[-1]
        U, Q = np.meshgrid(u, v)
        uv = np.stack([U.ravel(), Q.ravel()], -1)
        vv, ff, used = mesh.prune(W[:, J].reshape(-1, 3), f)
        out.append(Cloth(vv, ff, uv[used], size, sub, (u, v), paint, mat, ink, ink_color, chain, cover, dense, thin[:, J].ravel()[used]))
    return out


def pack(cs, size, pad=4):
    """高的先放，一排排摆；宽度定比例，高度剩下的再拉满。"""
    order = sorted(range(len(cs)), key=lambda i: -cs[i].size[1] * cs[i].dense)

    def lay(k, q=1.0):
        x = y = h = 0
        at = {}
        for i in order:
            a, b = (int(math.ceil(s * cs[i].dense * k * r)) + 2 * pad for s, r in zip(cs[i].size, (1, q)))
            if a > size:
                return None
            if x + a > size:
                x, y, h = 0, y + h, 0
            if y + b > size:
                return None
            at[i] = (x + pad, y + pad, a - 2 * pad, b - 2 * pad)
            x, h = x + a, max(h, b)
        return at
    a, b = .5, 400.0
    for _ in range(26):
        c = (a + b) / 2
        a, b = (c, b) if lay(c) else (a, c)
    p, q = 1.0, 2.6
    for _ in range(18):
        c = (p + q) / 2
        p, q = (c, q) if lay(a, c) else (p, c)
    return lay(a, p)


# ---- 几种常用的形 ----------------------------------------------------------------------------------------
def revolve(fr, prof, n, paint, sx=1.0, sy=1.0, **k):
    """prof：(半径, 高) 从里到外，绕局部 w 转一圈；半径 0 收成一点。"""
    prof = np.array(prof, float)
    a = np.linspace(0, 360, n + 1)
    P = polar(prof[:, :1], a, prof[:, 1:]) * [sx, sy, 1]
    return sheet(fr, P, paint, ref=(0, 0, prof[:, 1].min() - 2) if "ref" not in k else k.pop("ref"), wrap=True, pole=(prof[0, 0] == 0, prof[-1, 0] == 0), a=np.broadcast_to(a, P.shape[:2]),
                 r=np.broadcast_to(prof[:, :1], P.shape[:2]), **k)


def extrude(fr, line, h, paint, bevel=.12, dome=.0, back=True, c=(0, 0), **k):
    """把一条闭合轮廓（从 c 看得见每一点）拉成有倒角的一块。"""
    L = np.array(line, float)
    L = np.concatenate([L, L[:1]]) - c
    s = 1 - bevel / np.linalg.norm(L, axis=1).mean()
    rows = ([(0, 0)] if back else []) + [(s, 0), (1, bevel * .8), (1, h - bevel * .8), (s, h), (.55, h + dome * .7), (0, h + dome)]
    P = np.stack([np.concatenate([L * q + c, np.full((len(L), 1), z)], 1) for q, z in rows])
    return sheet(fr, P, paint, ref=None if back else (0, 0, -3), wrap=True, pole=(back, True), k=np.broadcast_to(np.array([q if z > h * .7 else 1.2 for q, z in rows])[:, None], P.shape[:2]), **k)


SEC = np.array([(-1, 0), (-.93, .8), (0, 1), (.93, .8), (1, 0), (.93, -.8), (0, -1), (-.93, -.8), (-1, 0)], float)
HEX = np.stack([-np.cos(np.radians(np.arange(7) * 60)), np.sin(np.radians(np.arange(7) * 60))], 1)
OCT = np.array([(-1, 0), (-.71, .71), (0, 1), (.71, .71), (1, 0), (.71, -.71), (0, -1), (-.71, -.71), (-1, 0)], float)


def ribbon(fr, path, nrm, wid, thk, paint, sec=SEC, m=None, **k):
    """沿一条线走的带子（或绳子）：两头封死。nrm 是带子正面朝哪，一个向量或每个控制点一个。"""
    path = np.array(path, float)
    m = m or 14
    C = mesh.catmull(path, m)
    N = np.broadcast_to(np.array(nrm, float), path.shape)
    t = np.linspace(0, 1, len(path))
    u = np.linspace(0, 1, m)
    N = np.stack([np.interp(u, t, N[:, i]) for i in range(3)], -1)
    T = unit(np.gradient(C, axis=0))
    N = unit(N - T * (N * T).sum(1, keepdims=True))
    X = np.cross(T, N)
    wid, thk = (np.interp(u, np.linspace(0, 1, len(np.atleast_1d(q))), np.atleast_1d(q)) for q in (wid, thk))
    P = C[:, None] + X[:, None] * (sec[:, 0] * wid[:, None])[..., None] + N[:, None] * (sec[:, 1] * thk[:, None])[..., None]
    P = np.concatenate([C[:1, None].repeat(len(sec), 1), P, C[-1:, None].repeat(len(sec), 1)])
    u = np.concatenate([[0], u, [1]])
    return sheet(fr, P, paint, wrap=True, pole=(1, 1), t=np.broadcast_to(u[:, None], P.shape[:2]), v=np.broadcast_to(sec[:, 0], P.shape[:2]),
                 face=np.broadcast_to(sec[:, 1], P.shape[:2]), **k)


def visor(s, paint, spec=None, base=.10, thick=.30, nq=4, ns=15, w0=.14, **k):
    """月牙形帽檐：根在帽口，往前伸，前端低下去、两侧弯下来，上下两面加圆边。"""
    span, out, drop, bow = spec or s.st.visor
    a = span * np.sin(np.linspace(-math.pi / 2, math.pi / 2, ns))
    kk = np.clip(1 - np.abs(a / span) ** 2.3, 0, 1) ** .62
    I = polar(s.R(a) + base, a, w0)
    d = np.stack([.30 * np.sin(np.radians(a)), -np.ones(ns), np.zeros(ns)], -1)
    xm = np.abs(I[:, 0]).max()
    q = np.linspace(0, 1, nq + 1)

    def at(q, off):
        p = I + d * (out * kk * q)[:, None]
        p[:, 2] += off * np.minimum(1, kk * 2.5) - drop * kk * q ** 1.25 - bow * (np.abs(p[:, 0]) / xm) ** 2 * np.minimum(1, (kk * q * 1.6)) ** .8
        return p
    cols = [(x, thick / 2, x) for x in q] + [(1 + thick * .5 / out, 0, 1)] + [(x, -thick / 2, -x - .001) for x in q[::-1]]
    P = np.stack([at(x, o) for x, o, _ in cols] + [at(q[0], thick / 2)], 1)
    Q = np.array([c[2] for c in cols] + [0.])
    return sheet(s, P, paint, wrap=True, pole=(1, 1), q=np.broadcast_to(Q, P.shape[:2]), a=np.broadcast_to(a[:, None], P.shape[:2]), edge=np.broadcast_to((out * kk)[:, None], P.shape[:2]), **k)


def on(cs, o, d):
    """从世界坐标 o 往 d 打到这些料的哪里、那里朝哪（钉徽章、瓶盖用）。"""
    v, f = mesh.join([(c.v, c.f) for c in cs])
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    p, n, _, _ = BVHTree.FromPolygons(v.tolist(), f).ray_cast(Vector(o), Vector(unit(np.array(d, float))))
    if p is None:
        raise ValueError("没打中")
    n = np.array(n)
    return np.array(p), n if n @ np.array(d) > 0 else -n


# ---- 上色 -------------------------------------------------------------------------------------------
def fill(G, c):
    return np.ones(G.S.shape + (3,)) * rgb(c)


def over(col, c, a):
    return col * (1 - a[..., None]) + rgb(c) * a[..., None]


def line(G, d, w):
    """d 是离线多远（厘米），w 是线宽；边上软化一个像素。"""
    return np.clip((w / 2 - np.abs(d)) / G.px + .5, 0, 1)


def below(G, d, soft=0.0):
    return np.clip(-d / (G.px + soft) + .5, 0, 1)


def dash(s, on_=.30, off=.18):
    return ((s % (on_ + off)) < on_).astype(float)


def stitch(G, col, d, s, c, w=.075):
    """一条针脚：先压一道浅沟，再落线。"""
    col = over(col, deep(hexof(col.reshape(-1, 3).mean(0)), .8), line(G, d, w * 2.2) * .35)
    return over(col, c, line(G, d, w) * dash(s) * .9)


def stroke(G, X, Y, pts, wid, n=60):
    """两头尖（按 wid 给的宽度走）的一笔，X、Y 是平面坐标。返回遮罩。"""
    C = mesh.catmull(np.array(pts, float), n)
    W = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(wid)), wid)
    out = np.zeros(X.shape)
    lo, hi = C.min(0) - max(wid) - .1, C.max(0) + max(wid) + .1
    m = (X > lo[0]) & (X < hi[0]) & (Y > lo[1]) & (Y < hi[1])
    if not m.any():
        return out
    q = np.stack([X[m], Y[m]], -1)
    best = np.full(len(q), 9.0)
    for a, b, wa, wb in zip(C[:-1], C[1:], W[:-1], W[1:]):
        e = b - a
        t = np.clip(((q - a) @ e) / max(e @ e, 1e-9), 0, 1)
        best = np.minimum(best, np.linalg.norm(q - a - t[:, None] * e, axis=1) - (wa + (wb - wa) * t) / 2)
    out[m] = np.clip(-best / G.px + .5, 0, 1)
    return out


def fold(G, X, Y, a, b, wide, lean=.35):
    """一道折痕：从 a 到 b 的一片，一侧是利落的边，另一侧斜着收窄；a 端宽、b 端尖。"""
    a, b = np.array(a, float), np.array(b, float)
    L = np.linalg.norm(b - a)
    e = (b - a) / L
    t = ((X - a[0]) * e[0] + (Y - a[1]) * e[1]) / L
    h = -(X - a[0]) * e[1] + (Y - a[1]) * e[0] - lean * wide * np.sin(np.clip(t, 0, 1) * math.pi)
    w = wide * np.clip(1 - t, 0, 1) ** .8 * sm(t / .08)
    return np.where((t > 0) & (t < 1), np.clip(h / G.px + .5, 0, 1) * np.clip((w - h) / G.px + .5, 0, 1), 0)


def weave(G, col, k=.018, p=.16):
    """斜纹布：很淡的一层斜线。"""
    f = ((G.S + G.D) / p) % 1
    return col * (1 - k * (np.abs(f - .5) * 2)[..., None] * min(1, p / (2.2 * G.px)))


def plain(c, k=0):
    return lambda G: fill(G, c)


def metal(c):
    """圆片金属：上半亮、下缘深，中间一道斜光。"""
    def f(G):
        R = max(np.abs(G.x).max(), np.abs(G.y).max(), 1e-6)
        d = (G.x * -.5 + G.y * .86) / R
        col = over(fill(G, c), deep(c, 1.9), below(G, (d + .30) * R))
        return over(col, lit(c, 3.6), below(G, (np.abs(d - .40) - .10) * R) * .9)
    return f


# ---- 棒球帽 ------------------------------------------------------------------------------------------
def cap(st):
    s = Seat(st)
    H, n, hole = s.H, 2.55, "hole" in st.has
    th = (np.arange(6)[:, None] * 60 + np.array([0, .075, .3, .5, .7, .925]) * 60).ravel()
    A, up = 26.0, 3.6
    if hole:                                                                       # 帽后的拱形开口：列按椭圆排，两边才立得直
        q = np.array([.1, .32, .6, .82, .95, 1.0])
        th = np.concatenate([th[np.abs(th - 180) > A + 4], 180 + A * np.concatenate([-q, [0], q]), [180 - A - 3, 180 + A + 3]])
    th = np.append(np.sort(th), 360.0)
    low = up * np.sqrt(np.clip(1 - ((th - 180) / A) ** 2, 0, 1)) if hole else np.zeros(len(th))
    R = s.R(th) + .28
    f0 = np.arcsin(np.clip(low / H, 0, 1) ** (n / 2))
    seam = np.abs((th + 30) % 60 - 30)

    def pt(f, dr=0., dw=0.):
        c, w = np.cos(f) ** (2 / n), np.sin(f) ** (2 / n)
        groove = .16 * np.exp(-(np.radians(seam) * R * c / .32) ** 2) * sm(c * 3) if dr == 0 else 0
        puff = .22 * np.sin(np.radians(np.minimum(seam, 30) * 6)) * np.sin(2 * f)
        front = .45 * np.clip(np.cos(np.radians(th)), 0, 1) ** 2 * np.sin(2 * f)     # 前片衬了硬衬，立得高一点
        return polar(np.maximum(R * c + dr - groove + puff + front, 0), th, H * w + dw)
    rows = [pt(f0, -.44, 1.9), pt(f0, -.38, .16), pt(f0, -.24, 0), pt(f0, -.06, 0), pt(f0, 0.001, .15)]
    ts = [.07, .16, .26, .37, .48, .59, .70, .80, .90]
    rows += [pt(f0 + (math.pi / 2 - f0) * t) for t in ts] + [np.tile([0, 0, H], (len(th), 1))]
    P = np.stack(rows)
    inn = np.array([1, 1, .6, 0, 0] + [0] * 10)[:, None]
    e = P[..., 2] - low
    c = st.main

    def cloth(G):
        col = weave(G, fill(G, c))
        r = np.hypot(G.x, G.y)
        for k in range(6):                                                           # 每片从帽口往上两道浅折
            for da, l, wd in ((9, 4.6, .8), (47, 5.6, .9), (28, 3.2, .5)):
                a = np.radians(G.th - (k * 60 + da)) * np.maximum(r, 1)
                col = over(col, deep(c), fold(G, a, G.e, (0, .2), (.9 if da < 30 else -.9, l + .5 * (k % 3)), wd, -.3 if da < 30 else .3) * (G.inn < .3) * .75)
        d = np.radians((G.th + 30) % 60 - 30) * r
        col = over(col, deep(c, 1.6), line(G, d, .09))
        for q in (-.34, .34):
            col = stitch(G, col, d - q, G.D, lit(c, 1.2) if c != "#26262E" else "#5A5866", .07)
        for q in (.45, 1.05):
            col = stitch(G, col, G.e - q, G.th * .17, lit(c, 1.2) if c != "#26262E" else "#5A5866", .07)
        da, dw = np.radians((G.th % 60) - 30) * r, G.w - .70 * H                       # 每片一个透气孔
        q = np.hypot(da, dw * 1.35)
        col = over(over(col, deep(c, 1.3), line(G, q - .20, .22)), deep(c, 3.0), below(G, q - .11))
        return over(col, deep(c, 1.5), np.clip(G.inn * 1.4 - .1, 0, 1))
    out = sheet(s, P, cloth, ref=(0, 0, 2), wrap=True, pole=(0, 1), cover=True, th=np.broadcast_to(th, P.shape[:2]), inn=np.broadcast_to(inn, P.shape[:2]), e=e)
    crown = list(out)
    out += revolve(s.sub((0, 0, H - .08), (0, 0, 1), (0, -1, 0)), [(.85, -.05), (.84, .16), (.6, .34), (0, .42)], 10, plain(lit(c, .4)))

    def peak(G):
        col = weave(G, fill(G, c))
        w = np.abs(G.q) * G.edge
        for q in np.arange(.55, 7, .78):
            col = stitch(G, col, np.where(G.edge > q, G.edge - w - q, 9), G.a * .17, lit(c, 1.2) if c != "#26262E" else "#5A5866", .07)
        return over(col, deep(c, 1.7) if G.q.min() < 0 else c, (G.q < -.0005) * 1.0)
    out += visor(s, peak)
    if hole:                                                                       # 调节带
        a = np.linspace(180 - A - 5, 180 + A + 5, 13)
        Q = np.stack([polar(s.R(a) + dr, a, w) for dr, w in ((.0, .12), (.18, .12), (.26, .24), (.26, 1.26), (.18, 1.38), (.0, 1.38), (.0, .12))])

        def band(G):
            col = fill(G, st.trim)
            if "strap" in st.has:
                return over(col, deep(st.trim, 1.4), line(G, G.w - .32, .07) + line(G, G.w - 1.18, .07))
            q = np.hypot(((G.th - 180) * .17 + .4) % .8 - .4, G.w - .75)                    # 按扣一排小圆点
            return over(over(col, lit(st.trim, 2.0), below(G, q - .24)), deep(st.trim, 1.6), below(G, q - .12))
        out += sheet(s, Q, band, ref=(0, -9, .75), tube=True, th=np.broadcast_to(a, Q.shape[:2]))
        if "strap" in st.has:
            p, d = on(out[-1:], s((0, 0, .75)), (0, 1, 0) @ s.M)
            fr = s.sub(s.inv(p), (0, 1, 0), (0, 0, 1))
            L = [(-1.0, -.85), (1.0, -.85), (1.0, .85), (-1.0, .85)]
            out += frame(fr, L, .26, .30, metal(st.metal))
    if "caps" in st.has:                                                             # 三枚汽水瓶盖别在左前方，互相挨着
        for (a, w), c1, c2, mark in (((43, 6.9), "#C9CCD6", "#8E93A6", 0), ((29, 4.2), "#D8353C", "#F3D9D4", 1), ((50, 3.4), "#E0A92C", "#8A5A18", 2)):
            d = polar(1.0, a, 0) @ s.M
            p, nn = on(crown, s((0, 0, w)), d)
            out += bottlecap(s.sub(s.inv(p) - s.M @ nn * .05, s.M @ nn, (0, 0, 1), (12, -20, 30)[mark]), c1, c2, mark)
    if "elastic" in st.has:
        out += elastic(s, st)
    return out


def frame(fr, L, w, h, paint, **k):
    """带孔的方框（扣子）：沿轮廓走一圈的方截面。"""
    L = np.array(L, float)
    c = L.mean(0)
    I = c + (L - c) * (1 - w / np.abs(L - c).max(0))
    rows = [(L, 0), (L, h * .8), (c + (L - c) * .97, h), (c + (I - c) * 1.03, h), (I, h * .8), (I, 0), (L, 0)]
    P = np.stack([np.concatenate([np.concatenate([q, q[:1]]), np.full((len(L) + 1, 1), z)], 1) for q, z in rows])
    return sheet(fr, P, paint, wrap=True, tube=True, mat="metal", ink=.0007, **k)


def bottlecap(fr, c, c2, mark):
    n = 30
    a = np.linspace(0, 360, n + 1)
    k = np.where(np.arange(n + 1) % 2 == 0, 1.0, .905)
    rows = [(1.62, .0, 1), (1.64, .14, 1), (1.42, .62, .35), (1.22, .76, 0), (0, .80, 0)]
    P = np.stack([polar(r * (1 + (k - 1) * q), a, h) for r, h, q in rows])

    def f(G):
        r, x, y = np.hypot(G.x, G.y), G.x, G.y
        col = over(fill(G, c), deep(c, 1.6), below(G, 1.27 - r) * (((a_ := (G.a / 24) % 1) > .32) & (a_ < .68)))
        col = over(col, deep(c, 1.8), line(G, r - 1.24, .09))
        col = over(col, c2, line(G, r - .98, .10))
        if mark == 0:                                                                 # 汽水气泡
            for u, v, q in ((-.25, -.15, .34), (.32, .18, .22), (.05, .52, .15)):
                col = over(col, c2, line(G, np.hypot(x - u, y - v) - q, .10))
        elif mark == 1:                                                               # 星
            t = np.arctan2(x, y)
            q = np.abs((t / (2 * math.pi / 5) + .5) % 1 - .5) * 2
            col = over(col, c2, below(G, r - (.70 - .40 * q)))
        else:                                                                         # 波浪
            for u in (-.28, .0, .28):
                col = over(col, c2, line(G, y - u - .10 * np.sin(x * 6), .13) * below(G, r - .78))
        return over(col, lit(c, 3.5), stroke(G, x, y, [(-.95, .55), (-.62, .92), (-.15, 1.10)], (.02, .17, .02)))
    return sheet(fr, P, f, ref=(0, 0, -2), wrap=True, pole=(0, 1), mat="metal", ink=.0007, dense=2.6, a=np.broadcast_to(a, P.shape[:2]))


CHEEK = ([95, 104, 113, 122, 132, 137, 142, 151, 161, 170, 180], [6.32, 6.35, 6.37, 6.43, 6.50, 6.36, 6.18, 5.80, 5.72, 5.84, 5.94])
"""jaw 那条线上脸皮离中心多远：头皮场不含腮和下巴底，这里按戴帽绳的几张脸（圆脸小孩、骑手）量出来取最外的。"""


def jaw(a0, m, off, dy=0.0):
    """从左边鬓角绕过下巴底下到右边的一条线（世界坐标），给帽绳和头盔带子用。a0 是从竖直向上量的起点角度。"""
    a = np.radians(np.linspace(a0, 180, m))
    c = np.array([0, -1.2 + dy, 7.0])
    d = unit(np.stack([np.sin(a), -.30 * sm((a / math.pi - .5) * 2), np.cos(a)], -1))
    r = np.interp(np.degrees(a), *CHEEK) + off
    p = c + d * r[:, None]
    return p, unit(p - [0, 0, 6])


def elastic(s, st):
    """小学生帽子的松紧绳：从帽口两侧垂到下巴底下。"""
    p, n = jaw(104, 9, .22)
    y = s.inv(p[0])
    a = s(polar(s.R(np.degrees(math.atan2(y[0], -y[1]))) - .1, np.degrees(math.atan2(y[0], -y[1])), .5))
    p = np.concatenate([[a, (a + p[0]) / 2 + [.15, 0, 0]], p])
    n = np.concatenate([[(1, 0, 0)] * 2, n])
    q, m = p[:-1][::-1] * [-1, 1, 1], n[:-1][::-1] * [-1, 1, 1]
    return ribbon(FLAT, np.concatenate([p, q]), np.concatenate([n, m]), .14, .10, plain("#F2EFEA"), sec=OCT[::2], m=30, ink=.0006)


# ---- 大檐帽 ------------------------------------------------------------------------------------------
def peaked(st):
    s = Seat(st)
    th = np.linspace(0, 360, 45)
    R, c = s.R(th) + .30, np.cos(np.radians(th))
    f = (1 + c) / 2
    out_ = np.where(c > 0, 3.0 + (1.9 - 3.0) * c ** 2, 3.0 + (2.5 - 3.0) * c ** 2)          # 帽墙往外撇多少：前面立着，两侧最宽
    top = 6.3 + 2.7 * f ** 1.5
    hb, Hc = 3.3, max(s.H + .3, 9.9)
    rr = R + out_
    soft = .16 * np.sin(np.radians(th * 5 + 20)) + .10 * np.sin(np.radians(th * 8 + 75))
    rows = [(R - .1, np.full(45, hb - .1)), (R + .10, np.full(45, hb + .25)), (R + out_ * .50 + soft, hb + (top - hb) * .40), (R + out_ * .86 + soft, hb + (top - hb) * .74),
            (rr, top - .30), (rr + .17, top - .06), (rr - .05, top + .20)]
    rows += [(rr * k, top + .20 + (Hc - top - .2) * (1 - k ** 2.0) + soft * .7 * k * (1 - k) * 3) for k in (.86, .66, .42, .2)] + [(rr * 0, np.full(45, Hc))]
    P = np.stack([polar(r, th, w) for r, w in rows])
    row = np.broadcast_to(np.arange(len(rows))[:, None], P.shape[:2])
    m = st.main

    def crown(G):
        col = weave(G, fill(G, m), .03)
        r = np.maximum(np.hypot(G.x, G.y), .5)
        wall = G.row < 4.6
        for a, l, wd in ((22, 4.2, 1.0), (58, 3.8, 1.3), (97, 3.4, 1.1), (140, 3.0, 1.3), (168, 2.6, .8), (205, 3.0, 1.2), (246, 3.6, 1.2), (287, 3.6, 1.2), (325, 4.2, 1.1)):
            x = np.radians((G.th - a + 180) % 360 - 180) * r
            col = over(col, deep(m, 1.2), fold(G, x, G.w - hb, (0, .1), (1.4 if a < 180 else -1.4, l), wd) * wall * .8)
        for a in (0, 90, 180, 270):                                                    # 帽顶四片、帽墙前后左右各一道拼缝
            x = np.radians((G.th - a + 180) % 360 - 180) * r
            col = over(col, deep(m, 2.0), line(G, x, .10))
            col = over(col, lit(m, .9), line(G, x - .14, .07) * .6)
        col = over(col, st.trim if "badge" in st.has else lit(m, .9), 1.0 * ((G.row > 4.45) & (G.row < 5.6)) * (1.0 if "piping" in st.has else .35))
        return col
    o = sheet(s, P, crown, ref=(0, 0, 5), wrap=True, pole=(0, 1), cover=True, th=np.broadcast_to(th, P.shape[:2]), row=row)
    wall = list(o)
    bc = st.trim if "badge" in st.has else m

    def band(G):
        col = weave(G, fill(G, bc), .03)
        if "badge" in st.has:                                                          # 红帽圈上下露一线藏青
            col = over(col, m, np.clip(below(G, G.w - .32) + below(G, 3.05 - G.w), 0, 1))
        else:
            col = over(over(col, deep(m, 1.6), line(G, G.w - hb + .12, .16)), lit(m, .8), line(G, G.w - .4, .07) * .6)
        return over(col, deep(bc, 1.8), (G.inn > .5) * 1.0)
    B_ = np.stack([polar(R + dr, th, w) for dr, w in ((-.40, 1.6), (-.36, .1), (-.22, 0), (-.05, 0), (.02, .12), (.06, 1.7), (.10, hb - .08), (-.02, hb + .02))])
    o += sheet(s, B_, band, ref=(0, 0, 1), wrap=True, cover=True, th=np.broadcast_to(th, B_.shape[:2]), inn=np.broadcast_to(np.array([1, 1, 1, 0, 0, 0, 0, 0])[:, None], B_.shape[:2]))
    d = st.dark

    def peak(G):
        col = fill(G, d)
        x = np.abs(G.q)
        col = over(col, lit(d, 3.4), below(G, (np.abs(x - .46 - .10 * np.cos(np.radians(G.a * 2.4))) - .085) * G.edge) * below(G, np.abs(G.a) - 41) * (G.q > 0))     # 漆皮高光是一弯月牙
        col = over(col, lit(d, 1.6), below(G, (np.abs(x - .70) - .03) * G.edge) * below(G, np.abs(G.a) - 30) * (G.q > 0))
        col = over(col, lit(d, 1.2), line(G, (1 - x) * G.edge - .22, .10))
        return over(col, deep(d, .8), (G.q < -.0005) * 1.0)
    o += visor(s, peak, base=.02, w0=.16, mat="leather")
    a = np.linspace(-67, 67, 19)
    Q = np.stack([polar(s.R(a) + .30 + dr, a, w) for dr, w in ((0, .30), (.17, .32), (.22, .42), (.22, 1.02), (.17, 1.12), (0, 1.14), (0, .30))])
    o += sheet(s, Q, lambda G: over(over(fill(G, d), lit(d, 2.4), line(G, G.w - .86, .13)), deep(d, 1.5), line(G, G.w - .48, .06)), ref=(0, 9, .7), tube=True, mat="leather", ink=.0008)
    for q in (-68, 68):
        n = polar(1.0, q, 0)
        fr = s.sub(polar(s.R(q) + .32, q, .78), n, (0, 0, 1))
        o += revolve(fr, [(.52, 0), (.54, .22), (.40, .42), (0, .52)], 12, metal(st.metal), mat="metal", ink=.0007, dense=2)
    if "badge" in st.has:
        p, n = on(wall, s((0, 0, 6.3)), polar(1.0, 0, 0) @ s.M)
        o += badge(s.sub(s.inv(p) - s.M @ n * .06, s.M @ n, (0, 0, 1)), st)
    return o


def badge(fr, st):
    """金徽：藏青底的椭圆，一圈金边，中间一只轮子，两边月桂叶抱上来。"""
    g, m = st.metal, st.main

    def f(G):
        r, x, y = np.hypot(G.x, G.y), G.x, G.y
        col = over(fill(G, m), g, below(G, .98 - r))
        a = np.degrees(np.arctan2(x, y))
        wheel = line(G, r - .60, .15) + below(G, r - .20) + line(G, np.radians((a + 30) % 60 - 30) * r, .11) * below(G, r - .60)
        col = over(col, g, np.clip(wheel, 0, 1))
        return over(col, deep(g, 1.8), below(G, y + .75) * below(G, 1.0 - r) * .8)
    o = revolve(fr, [(1.24, -.6), (1.24, .22), (1.12, .34), (.98, .34), (.92, .24), (0, .30)], 20, f, mat="metal", ink=.0007, dense=5)
    for k in (-1, 1):
        for i, a in enumerate(np.linspace(149, 38, 6)):
            t = math.radians(a)
            c = np.array([k * math.sin(t) * 1.52, math.cos(t) * 1.54, -.08])
            d = np.array([k * (math.cos(t) * -.72 + math.sin(t) * .52), math.sin(t) * .72 + math.cos(t) * .52, 0])
            d, l = unit(d), .56 - .03 * i
            e = np.array([-d[1], d[0], 0])
            L = np.stack([c + d * u * l + e * v * l for u, v in ((-1, 0), (-.2, .46), (1.05, 0), (-.2, -.46), (-1, 0))])
            P = np.stack([L - [0, 0, .16 * (i % 2)], c + (L - c) * .96 + [0, 0, .28], np.tile(c + [0, 0, .46], (5, 1))])
            o += sheet(fr, P, lambda G: over(fill(G, g), deep(g, 1.3), (G.s < 0) * 1.0), ref=c + [0, 0, -1], wrap=True, pole=(0, 1), mat="metal", ink=.0004,
                       s=np.broadcast_to(np.array([1, 1, 1, -1, -1]) * k, (3, 5)))
    return o


# ---- 鸭舌帽 ------------------------------------------------------------------------------------------
def flatcap(st):
    s = Seat(st)
    th = np.linspace(0, 360, 41)
    R, c = s.R(th) + .30, np.cos(np.radians(th))
    f = np.clip(c, 0, 1) ** 1.4
    H = s.H + .3
    rows = [polar(R + dr, th, w) for dr, w in ((-.42, 1.8), (-.36, .14), (-.2, 0), (-.04, 0), (.02, .14))]
    for t in (.10, .22, .36, .50, .65, .80, .92, 1.0):
        a = t * math.pi / 2
        cc, w = np.cos(a) ** .86, np.sin(a) ** .92
        w = w * (1 - f) + (w ** 1.75) * f                                                  # 前面一路斜下去，搭在帽檐上
        r = (R + (.9 + .5 * (1 - np.abs(c))) * math.sin(min(t * 2.4, 1) * math.pi) ** 1.0) * cc
        p = polar(r, th, H * w)
        p[:, 1] -= 3.5 * f * math.sin(min(t * 2.6, 1) * math.pi * .5) * (1 - t) ** .75
        p += polar(.14 * np.sin(np.radians(th * 6 + 40)) * math.sin(math.pi * t), th, 0)
        rows.append(p)
    P = np.stack(rows)
    m = st.main

    def tweed(c0, G):
        col = fill(G, c0)
        u, v = G.S / 1.15, G.D / 1.15                                                      # 人字呢：一列一列换方向的斜纹
        z = (np.abs(((G.S / .42) % 2) - 1) * .42 + G.D) / .20
        col = over(col, deep(c0, .55), ((z % 1) < .5) * .55)
        return over(col, st.trim, np.clip(line(G, (u % 2.6 - 1.3) * 1.15, .10) + line(G, (v % 2.6 - 1.3) * 1.15, .10), 0, 1) * .45)

    def cloth(G):
        col = tweed(m, G)
        r = np.maximum(np.hypot(G.x, G.y), .5)
        for a in (62, 298, 180):
            x = np.radians((G.th - a + 180) % 360 - 180) * r
            col = over(col, deep(m, 1.8), line(G, x, .10))
        for a, l, wd in ((30, 3.2, .9), (85, 4.0, 1.1), (120, 3.4, 1.2), (155, 3.0, .9), (210, 3.0, 1.0), (245, 3.6, 1.2), (330, 3.2, .9)):
            x = np.radians((G.th - a + 180) % 360 - 180) * r
            col = over(col, deep(m, 1.5), fold(G, x, G.D - 2.2, (0, .1), (1.2 if a < 180 else -1.2, l), wd) * (G.inn < .3) * .8)
        return over(col, deep(m, 1.8), np.clip(G.inn * 1.5, 0, 1))
    inn = np.array([1, 1, .6] + [0] * (len(rows) - 3))[:, None]
    o = sheet(s, P, cloth, ref=(0, 0, 3), wrap=True, pole=(0, 1), cover=True, th=np.broadcast_to(th, P.shape[:2]), inn=np.broadcast_to(inn, P.shape[:2]))
    top = P[-1, 0]
    o += revolve(s.sub(top - [0, 0, .06], (0, 0, 1), (0, -1, 0)), [(.8, -.05), (.78, .16), (.55, .32), (0, .4)], 10, plain(deep(m, .5)))

    def peak(G):
        col = tweed(m, G)
        col = stitch(G, col, (1 - np.abs(G.q)) * G.edge - .4, G.a * .17, st.trim)
        return over(col, deep(m, 1.8), (G.q < -.0005) * 1.0)
    return o + visor(s, peak, thick=.36)


# ---- 圆帽、草帽 ----------------------------------------------------------------------------------------
def dome(fr, R, H, n, th, paint, ts, first=(-.1, -.2), **k):
    rows = [polar(R + first[0], th, first[1])]
    for t in ts:
        a = t * math.pi / 2
        r = R * math.cos(a) ** (2 / n) if t < 1 else R * 0
        p = polar(r, th, H * math.sin(a) ** (2 / n))
        rows.append(p)
    P = np.stack(rows)
    return sheet(fr, P, paint, ref=(0, 0, H * .3), wrap=True, pole=(0, 1), th=np.broadcast_to(th, P.shape[:2]), **k)


def ringbrim(fr, R, W, drop, th, paint, thick=.30, up=1.5, shape=1.5, **k):
    """一圈帽檐：上面、圆边、底面、帽口里翻上去的一截，一张网格走完。drop(th) 是外沿低多少。"""
    q = np.array([0, .33, .67, 1.0])
    rows = [(R - .14, np.full(len(th), .52), 0)] + [(R + .12 + W * x, -drop(th) * x ** shape + thick / 2, x) for x in q]
    rows += [(R + .12 + W + thick * .5, -drop(th), 1)] + [(R + .12 + W * x, -drop(th) * x ** shape - thick / 2, -x - .01) for x in q[::-1][:3]]
    rows += [(R - .12, np.full(len(th), -thick / 2 + .02), -.02), (R - .20, np.full(len(th), up), -.02)]
    P = np.stack([polar(r, th, w) for r, w, _ in rows])
    Q = np.broadcast_to(np.array([x for _, _, x in rows])[:, None], P.shape[:2])
    s = sheet(fr, P, paint, ref=(0, 0, -30), wrap=True, th=np.broadcast_to(th, P.shape[:2]), q=Q, wide=np.full(P.shape[:2], W), **k)
    return s


def bowl(st):
    """小学生的圆帽：半球帽身，一圈往下垂的软檐。"""
    s = Seat(st)
    th = np.linspace(0, 360, 43)
    R, m = s.R(th) + .28, st.main

    def body(G):
        col = weave(G, fill(G, m))
        r = np.maximum(np.hypot(G.x, G.y), .4)
        d = np.radians((G.th + 30) % 60 - 30) * r
        col = over(col, deep(m, 1.4), line(G, d, .09))
        for q in (-.32, .32):
            col = stitch(G, col, d - q, G.D, lit(m, 1.6), .07)
        for a, l, wd in ((18, 3.6, .8), (52, 4.4, 1.0), (100, 3.6, .9), (138, 4.6, 1.0), (170, 3.4, .8), (222, 4.4, 1.0), (262, 3.6, .9), (305, 4.4, 1.0), (340, 3.2, .7)):
            x = np.radians((G.th - a + 180) % 360 - 180) * r
            col = over(col, deep(m), fold(G, x, G.w - 1.5, (0, .1), (1.0 if a < 180 else -1.0, l), wd) * .85)
        return col

    def brim(G):
        col = weave(G, fill(G, m))
        for q in np.arange(.5, 5, .85):
            col = stitch(G, col, (1 - np.abs(G.q)) * G.wide - q, G.th * .2, lit(m, 1.6), .07)
        for a in range(12, 360, 47):
            x = np.radians((G.th - a + 180) % 360 - 180) * np.hypot(G.x, G.y)
            col = over(col, deep(m), fold(G, x, np.abs(G.q) * G.wide, (0, 0), (.6, 3.2), .8) * .7 * (G.q > 0))
        return over(col, deep(m, 1.5), (G.q < -.001) * 1.0)
    o = dome(s, R, s.H, 2.35, th, body, (0, .12, .28, .45, .62, .79, .92, 1), cover=True)
    o += revolve(s.sub((0, 0, s.H - .06), (0, 0, 1), (0, -1, 0)), [(.8, -.05), (.78, .15), (.55, .3), (0, .36)], 10, plain(lit(m, .3)))
    W, d = st.brim
    o += ringbrim(s, R, W, lambda t: d + .12 * np.sin(np.radians(t * 5)) - .55 * np.clip(np.cos(np.radians(t)), 0, 1) ** 2, th, brim, shape=1.15, cover=True)
    rb = [(.10, .20), (.20, .28), (.20, 1.42), (.08, 1.50)]
    P = np.stack([polar(R * math.cos(math.asin(min(1, (max(w, 0) / s.H)) ** (2.35 / 2))) ** (2 / 2.35) + dr, th, w) for dr, w in rb])
    o += sheet(s, P, lambda G: over(weave(G, fill(G, st.trim), .03), deep(st.trim, 1.2), line(G, G.w - .4, .07) + line(G, G.w - 1.3, .07)), ref=(0, 0, .8), wrap=True)
    return o + (elastic(s, st) if "elastic" in st.has else [])


def straw_paint(c, step=.62):
    """草辫一圈圈盘上去：每圈上沿一道亮边、下沿一道深缝，圈里是人字形的草茎。coord 取沿料子往下的距离。"""
    def f(G, d, s):
        k = np.floor(d / step)
        v = d / step - k
        tone = .5 + .5 * np.sin(k * 12.9898 + np.floor(s / 3.1 + k * .37) * 4.1)
        col = fill(G, c) * (1 - .045 * tone[..., None])
        z = (s + np.abs(v - .5) * .55 + k * .21) % .36 / .36
        col = over(col, deep(c, 1.0), ((z < .24) * 1.0) * .55)
        col = over(col, lit(c, 1.5), ((z > .5) & (z < .72) & (v > .15) & (v < .6)) * .6)
        return over(col, deep(c, 2.0), np.clip((np.abs(v - .5) - .5) / (G.px / step) + 1.1, 0, 1) * .8)
    return f


def straw(st):
    """草帽挂在背后：帽口朝着背，绳子从肩上绕到胸前。"""
    fr = hang(st, 1.180, 2, lambda r: np.where(r < 6.5, 5.0, -.8), 14.5)
    th = np.linspace(0, 360, 37)
    a = np.radians(th)
    R = 1 / np.sqrt((np.sin(a) / 7.4) ** 2 + (np.cos(a) / 8.6) ** 2)
    c, wv = st.main, straw_paint(st.main)
    H = 7.6
    o = dome(fr, R, H, 3.6, th, lambda G: wv(G, G.D, G.th * .14), (0, .10, .30, .52, .72, .88, 1))
    W, d = st.brim
    fall = lambda t: d - .9 * np.cos(np.radians(t * 2)) + .18 * np.sin(np.radians(t * 5 + 30))

    def brim(G):
        col = wv(G, np.abs(G.q) * G.wide, G.th * .22)
        return over(over(col, deep(c, 1.3), (G.q < -.001) * .7), deep(c, 1.2), line(G, (1 - np.abs(G.q)) * G.wide - .28, .12))
    o += ringbrim(fr, R, W, fall, th, brim, thick=.34, up=2.4)
    t = st.trim
    P = np.stack([polar(R * (1 - .012 * w) + dr, th, w) for dr, w in ((.02, .30), (.16, .36), (.16, 2.04), (.0, 2.12))])
    o += sheet(fr, P, lambda G: over(over(fill(G, t), lit(t, 1.4), line(G, G.w - .55, .10) + line(G, G.w - 1.86, .10)), deep(t, 1.4), fold(G, (G.th - 60) * .14, G.w, (0, .3), (3, 1.8), .5) +
                                     fold(G, (G.th - 210) * .14, G.w, (0, .3), (4, 1.6), .5)), ref=(0, 0, 1), wrap=True, th=np.broadcast_to(th, P.shape[:2]))
    return o + cords(st, fr, 6.2, 10.5, st.dark, .19, 1.200, bead=True)


def cords(st, fr, x, up, c, r, zv, bead=False, bow=False):
    """两根绳子从背后的帽子绕过两肩，在胸前合到一处。x、up 是绳子在帽子上的位置（局部，离中心多宽、多高）。"""
    b, (back, front) = B.Body(), st.away
    at = lambda th, z, off: b.torso_at(math.radians(th), z, off * .01) * 100 - [0, 0, CHIN * 100]
    o, tone = [], lambda G: over(fill(G, c), deep(c, 1.5), (((G.D / (r * 2.4) + G.v * .5) % 1) < .30) * .8)                 # 绞股
    v = at(0, zv, front + r)
    for k in (1, -1):
        p0 = fr((k * x, -up, .25))
        over_ = np.array([k * 6.4, 2.6, 135.6 - CHIN * 100 + front * .75])
        P = [p0, (p0 + at(k * 152, 1.325, back + r)) / 2 + [0, .3, 0], at(k * 150, 1.330, back * .8 + r), over_, at(k * 33, 1.315, front + r), at(k * 22, 1.262, front + r), at(k * 12, 1.205, front + r), v + [k * r * .8, 0, .3]]
        o += ribbon(FLAT, P, [(0, 1, 0)] * 3 + [(0, 0, 1)] + [(0, -1, .2)] * 4, r, r, tone, sec=HEX, m=30, ink=.0008)
    d = np.array([0, -1, .12])
    if bead:                                                                         # 木珠收口，下面两截绳头
        o += revolve(FLAT.sub(v + [0, -.1, -.5], (0, .12, 1), (0, -1, 0)), [(0, -.75), (.42, -.62), (.52, 0), (.42, .62), (0, .75)], 10, metal(st.metal), ref=(0, 0, 0), ink=.0007)
        for k in (1, -1):
            q = v + [k * .06, 0, -1.2]
            o += ribbon(FLAT, [q, q + [k * .35, -.1, -1.4], q + [k * .55, 0, -2.9]], d, (r, r, r * 1.25), r, tone, sec=OCT, m=6, ink=.0008)
    if bow:                                                                          # 草绳在胸前打一个蝴蝶结
        o += revolve(FLAT.sub(v + [0, -.35, 0], d, (0, 0, 1)), [(0, -.6), (.55, -.4), (.72, 0), (.55, .4), (0, .55)], 10, plain(c), ref=(0, 0, 0), sx=1.1, ink=.0008)
        for k in (1, -1):
            q = v + [k * .06, -.45, 0]
            o += ribbon(FLAT, [q, q + [k * 1.5, -.35, 1.0], q + [k * 3.0, -.2, .9], q + [k * 3.3, -.1, -.1], q + [k * 2.2, -.3, -.7], q + [0, .1, -.1]], d, r * .85, r * .85, tone, sec=OCT, m=12, ink=.0008)
            o += ribbon(FLAT, [q, q + [k * .7, -.2, -1.6], q + [k * 1.0, .1, -3.4]], d, (r * .85, r * .85, r * 1.3), r * .85, tone, sec=OCT, m=7, ink=.0008)
    return o


def cone(st):
    """竹斗笠背在背后：尖朝外，竹篾从尖往外放射，横着一圈圈编。"""
    fr = hang(st, 1.150, 5, lambda r: 8.0 * (1 - r / 17.0) - .6, 17.0)
    th = np.linspace(0, 360, 49)
    Rm, H, c = 17.0, 8.6, st.main
    top = [(0, H + .25), (.09, H - .62), (.30, H - 2.48), (.56, H - 4.75), (.80, H - 6.85), (.985, H - 8.45)]
    rib = .10 * np.cos(np.radians(th * 24))
    P = np.stack([polar(Rm * q * 1.0, th, w + rib * min(q * 3, 1)) for q, w in top])

    def f(G):
        r = np.hypot(G.x, G.y)
        n = np.where(r < 4.6, 24, 48)                                 # 越往外竹篾劈得越细
        k = np.floor(r / .78)
        x = (G.th / 360 * n) % 1
        wide = 2 * math.pi * r / n
        odd = (np.floor(G.th / 360 * n) + k) % 2
        rand = np.sin(np.floor(G.th / 360 * n) * 12.9898 + k * 78.233) * .5 + .5
        col = over(fill(G, c), deep(c, .55), odd * .35 + (rand > .88) * .35)
        col = over(col, lit(c, 1.4), (1 - odd) * (rand < .30) * .55)
        col = over(col, deep(c, 1.5), line(G, (np.abs(x - .5) - .5) * wide, .07) * .7)
        col = over(col, deep(c, 1.7), line(G, (np.abs(r / .78 - k - .5) - .5) * .78, .07) * .75)
        a = np.radians((G.th + 7.5) % 15 - 7.5) * r
        col = over(over(col, deep(c, 2.0), line(G, a, .34)), lit(c, .8), line(G, a, .18))
        for q in (5.0, 10.6):
            col = over(over(col, deep(c, 2.2), line(G, r - q, .42)), lit(c, .8), line(G, r - q, .26))
        return over(col, deep(c, 1.8), below(G, r - 1.2) * .5)
    o = sheet(fr, P, f, ref=(0, 0, 0), wrap=True, pole=(1, 0), th=np.broadcast_to(th, P.shape[:2]))
    Q = np.stack([polar(Rm * q, th, w) for q, w in ((.985, H - 8.75), (.6, H - 5.6), (.2, H - 2.1), (0, H - .7))])
    o += sheet(fr, Q, lambda G: over(fill(G, deep(c, 1.7)), deep(c, 2.6), line(G, np.radians((G.th + 7.5) % 15 - 7.5) * np.hypot(G.x, G.y), .2)), ref=(0, 0, 40), wrap=True, pole=(0, 1),
               th=np.broadcast_to(th, Q.shape[:2]))
    a = np.radians(np.linspace(0, 360, 6))
    E = np.stack([polar(Rm + .42 * math.cos(q), th, H - 8.6 + .42 * math.sin(q)) for q in a])
    o += sheet(fr, E, lambda G: over(fill(G, lit(c, .2)), deep(c, 1.8), ((G.th % 9) < 1.6) * .85), wrap=True, tube=True, th=np.broadcast_to(th, E.shape[:2]))
    o += revolve(fr, [(1.15, H - .72), (1.2, H - .3), (.95, H + .32), (0, H + .62)], 12, lambda G: over(fill(G, lit(c, .4)), deep(c, 1.8), line(G, np.radians((G.a + 15) % 30 - 15) * G.r, .12)))
    return o + cords(st, fr, 6.6, 12.0, st.trim, .34, 1.225, bow=True)


# ---- 厨工帽 ------------------------------------------------------------------------------------------
def chef(st):
    """白厨工帽：前面硬帽圈加一片小檐，帽身打褶鼓起来，往后垂，把头发全包进去，后面松紧带抽紧。"""
    s = Seat(st)
    g = np.random.default_rng(4)
    np_ = 17
    ws = 1 + g.uniform(-.28, .28, np_)
    st_ = np.concatenate([[0], np.cumsum(ws / ws.sum())]) * 360
    th = np.concatenate([st_[i] + (st_[i + 1] - st_[i]) * np.array([0, .25, .5, .75]) for i in range(np_)] + [[360.]])
    pl = np.append(np.tile([-1., .25, .85, .25], np_), -1.)
    am = np.append(np.repeat(g.uniform(.75, 1.25, np_), 4), 0)
    am[-1] = am[0]
    R, c = s.R(th) + .25, np.cos(np.radians(th))
    bk, fr = np.clip(-c, 0, 1), np.clip(c, 0, 1)
    hb = 1.5 + 1.4 * sm((c + .35) / .9)
    H = s.H + .8
    big = 1 - .55 * fr ** 1.5 + .12 * bk
    T = [0, .05, .13, .25, .39, .54, .69, .83, .94, 1.0]
    rho = curve([0, .05, .13, .25, .39, .54, .69, .83, .94, 1], [0, .10, .19, .26, .265, .20, .03, -.28, -.64, -1])
    hh = curve([0, .05, .13, .25, .39, .54, .69, .83, .94, 1], [0, .015, .06, .18, .38, .60, .79, .925, .985, 1])
    front = curve([0, .05, .13, .25, .39, .54, .69, .83, .94, 1], [1, 1.08, 1.13, 1.12, 1.03, .87, .65, .38, .14, 0])
    amp = curve([0, .05, .13, .25, .45, .7, .9, 1], [.10, .34, .52, .55, .42, .24, .08, 0])
    rows = []
    for t in T:
        q = float(rho(t))
        g_ = (1 + (q * big if q > 0 else q)) * (1 - fr ** 1.1) + float(front(t)) * fr ** 1.1                     # 正面贴着额头圆过去，不能像锅沿一样立着
        r = R * g_ + float(amp(t)) * pl * am
        w = hb + (H - hb) * float(hh(t)) - 1.9 * bk ** 1.4 * math.sin(math.pi * min(t / .42, 1)) * .9        # 后面垂下来盖过松紧带
        rows.append(polar(np.maximum(r, 0) if t < 1 else r * 0, th, w))
    P = np.stack(rows)
    m = st.main

    def crown(G):
        col = fill(G, m)
        v = np.clip((-G.pl - .25) / 1.25, 0, 1)                                            # 褶谷里一条尖尖的影子，往上越收越细
        k = np.clip(1 - G.t / .62, 0, 1)
        col = over(col, deep(m, .62), np.clip((v - (1 - k * .85)) / .05, 0, 1))
        col = over(col, deep(m, 1.25), np.clip((v - (1 - k * .38)) / .05, 0, 1) * (G.t < .4))
        i = np.searchsorted(st_, G.th % 360, side="right") - 1                                     # 褶谷的细线走到帽顶附近收尖
        x = np.minimum(G.th % 360 - st_[i], st_[np.minimum(i + 1, np_)] - G.th % 360)
        col = over(col, deep(m, 1.25), line(G, np.radians(x) * np.maximum(np.hypot(G.x, G.y), .3), .17 * np.clip(1.05 - G.t, 0, 1) ** .6) * (G.t < .55 + .33 * ((i * 7) % 5) / 4))
        col = over(col, deep(m, .9), np.clip((.028 - G.t) / .008, 0, 1) * .8)
        return over(col, deep(m, .8), line(G, np.radians((G.th + 90) % 180 - 90) * np.maximum(np.hypot(G.x, G.y), .4), .08) * (G.t > .45) * .8)
    X = P.shape[:2]
    o = sheet(s, P, crown, ref=(0, 0, 4), wrap=True, pole=(0, 1), cover=True, pl=np.broadcast_to(pl, X), t=np.broadcast_to(np.array(T)[:, None], X), th=np.broadcast_to(th, X))
    a = np.linspace(0, 360, 41)
    ra, ca = s.R(a) + .30, np.cos(np.radians(a))
    ha = 1.5 + 1.4 * sm((ca + .35) / .9) + .1
    gat = np.where(ca < -.45, .10 * (-1) ** np.arange(41), 0)
    B_ = np.stack([polar(ra - .46, a, .95), polar(ra - .38, a, .1), polar(ra - .2, a, 0), polar(ra - .04, a, 0), polar(ra + gat, a, .12), polar(ra + .03 + gat, a, ha - .12), polar(ra - .42, a, ha - .22)])

    def band(G):
        col = over(fill(G, m), deep(m, .5), line(G, G.row - 5.6, .5))
        e = np.minimum(G.w - .35, G.hb - .35 - G.w)
        col = stitch(G, col, np.where(np.cos(np.radians(G.th)) > -.4, e, 9), G.th * .17, deep(m, 1.2), .07)
        x = np.abs(((G.th / 4.1) % 1) - .5)
        col = over(col, deep(m, .9), ((x < .16) & (np.cos(np.radians(G.th)) < -.45)) * .8)          # 后面松紧带的细褶
        return over(col, deep(m, 1.4), (G.row < 2.4) * 1.0)
    X = B_.shape[:2]
    o += sheet(s, B_, band, ref=(0, 0, 1), wrap=True, cover=True, th=np.broadcast_to(a, X), row=np.broadcast_to(np.arange(7)[:, None], X), hb=np.broadcast_to(ha, X))

    def peak(G):
        col = stitch(G, fill(G, m), (1 - np.abs(G.q)) * G.edge - .35, G.a * .17, deep(m, 1.2), .07)
        return over(col, deep(m, 1.3), (G.q < -.0005) * 1.0)
    return o + visor(s, peak, nq=3, ns=13, thick=.26)


# ---- 头盔 -------------------------------------------------------------------------------------------
VENTS = ((0, 1, 26, 62), (0, 1, 78, 112), (0, 1, 126, 152), (1, 1, 14, 50), (1, 1, 62, 98), (1, 1, 110, 146), (2, 1, 34, 76), (2, 1, 90, 130))       # 第几道、-、从前往后几度到几度


def helmet(st):
    """骑行头盔：蛋形壳上前后走向的几道长孔，下沿一圈黑色护边，前面一片短檐，后脑一个旋钮，两侧带子在下巴底下扣住。"""
    s = Seat(st)
    n, H = 2.25, s.H
    lines = [0, 6.5, 17, 24, 31, 36, 42, 49, 56, 64, 74]
    al = np.array([-x for x in lines[:0:-1]] + lines, float)
    lane = {0: (0, 6.5), 1: (17, 31), 2: (42, 56)}
    be = np.array(sorted({0, 7, 180, 172, 163, *(x for _, _, a, b in VENTS for x in (a, (a + b) / 2, b)), 20}), float)
    A, Be = np.meshgrid(np.radians(al), np.radians(be))
    d = np.stack([np.sin(A), -np.cos(A) * np.cos(Be), np.cos(A) * np.sin(Be)], -1)
    d[:, 0], d[:, -1] = (polar(1.0, x, 0) for x in (np.interp(be, [0, 180], [-74, -106]), np.interp(be, [0, 180], [74, 106])))          # 两侧最外一列落到帽口上

    def rad(d):
        th = np.degrees(np.arctan2(d[..., 0], -d[..., 1]))
        r = np.hypot(d[..., 0], d[..., 1]) / (s.R(th) + .55)
        return 1 / (r ** n + (np.abs(d[..., 2]) / H) ** n) ** (1 / n)
    crest = .30 * np.cos(np.radians(al) * 4.0) * np.sin(np.radians(be))[:, None]            # 肋条一道道鼓起
    P = d * (rad(d) + crest)[..., None]
    P[:, :, 1] += .9 * np.clip(P[:, :, 1] / 10, 0, 1) ** 2 * np.clip(P[:, :, 2] / H, 0, 1)        # 后脑往后拖一点
    N = unit(P - [0, 0, -2])
    y, bl = st.main, st.dark
    m, k = P.shape[:2]
    hole, loops = np.zeros((m - 1, k - 1), bool), []
    for ln, _, b0, b1 in VENTS:
        i0, i1 = np.argmin(np.abs(be - b0)), np.argmin(np.abs(be - b1))
        for sd in ((1,) if ln == 0 else (1, -1)):
            lo, hi = lane[ln] if ln else (-6.5, 6.5)
            j0, j1 = sorted((int(np.argmin(np.abs(al - sd * lo))), int(np.argmin(np.abs(al - sd * hi)))))
            hole[i0:i1, j0:j1] = True
            L = [(i0, j) for j in range(j0, j1)] + [(i, j1) for i in range(i0, i1)] + [(i1, j) for j in range(j1, j0, -1)] + [(i, j0) for i in range(i1, i0, -1)]
            loops.append((L, (i0 + i1) / 2, (j0 + j1) / 2))

    def top(G):
        col = fill(G, y)
        a = np.abs(G.al)
        col = over(col, bl, np.clip((a - (66 - 8 * sm((G.be - 100) / 60))) / .25, 0, 1))
        col = over(col, bl, np.clip((G.be - 158 - 6 * np.cos(np.radians(a * 5))) / .25, 0, 1))
        col = over(col, deep(y, 1.2), np.clip((a - 36) / .4, 0, 1) * np.clip((39 - a) / .4, 0, 1) * (G.be > 8) * (G.be < 150) * .8)
        return col
    ex = dict(al=np.broadcast_to(al, (m, k)), be=np.broadcast_to(be[:, None], (m, k)))
    o = sheet(s, P, top, ref=(0, 0, 0), cover=True, **ex)
    for c in o:                                                                      # 孔的位置挖掉面
        cen = np.array([np.mean([s.inv(c.v[i]) for i in q], 0) for q in c.f])
        gc = (P[:-1, :-1] + P[1:, :-1] + P[1:, 1:] + P[:-1, 1:]) / 4
        dd = np.linalg.norm(cen[:, None] - gc.reshape(1, -1, 3), axis=2).argmin(1)
        keep = [q for q, i in zip(c.f, dd) if not hole.ravel()[i]]
        c.v, c.f, used = mesh.prune(c.v, keep)
        c.uv, c.thin = c.uv[used], c.thin[used]
    for L, ci, cj in loops:
        L = [q for u, v in zip(L, L[1:] + L[:1]) for q in (u, ((u[0] + v[0]) / 2, (u[1] + v[1]) / 2))]        # 每条边中间再加一点，孔才圆
        L.append(L[0])
        mid = lambda A: np.array([(A[int(i), int(j)] + A[math.ceil(i), math.ceil(j)]) / 2 for i, j in L])
        p, nn = mid(P), unit(mid(N))
        c0, n0 = p[:-1].mean(0), unit(nn[:-1].mean(0))
        hi, hj = max(abs(i - ci) for i, _ in L), max(abs(j - cj) for _, j in L)
        kk = np.array([.90 / (abs((i - ci) / hi) ** 2.6 + abs((j - cj) / hj) ** 2.6) ** (1 / 2.6) for i, j in L])[:, None]      # 长方孔的四角收圆
        r1 = c0 + (p - c0) * kk + n0 * ((p - c0) @ n0)[:, None] * (1 - kk) * .5 - nn * .22
        Q = np.stack([p, r1, np.tile(c0 - n0 * 1.5, (len(L), 1))])
        o += sheet(s, Q, lambda G: over(fill(G, deep(y, .8)), deep(bl, .5), (G.row > 1.04) * 1.0), ref=c0 - n0 * 6, wrap=True, pole=(0, 1), cover=True, ink=0,
                   row=np.broadcast_to(np.arange(3)[:, None], Q.shape[:2]))
    th = np.linspace(0, 360, 33)
    c = np.cos(np.radians(th))
    R = s.R(th) + .55
    lo = -1.5 * np.clip(-c, 0, 1) ** 1.5 - .5
    E = [polar(R - .9, th, 1.2), polar(R - .75, th, lo + .1), polar(R - .45, th, lo - .12), polar(R + .10, th, lo), polar(R + .38, th, lo + .55), polar(R + .30, th, .85 + .5 * np.clip(-c, 0, 1)), polar(R - .15, th, 1.2 + .5 * np.clip(-c, 0, 1))]
    E = np.stack(E)
    o += sheet(s, E, lambda G: over(over(fill(G, bl), lit(bl, 1.7), line(G, G.row - 4.35, .22)), deep(bl, 1.5), (G.row < 1.5) * 1.0), ref=(0, 0, 0), wrap=True, cover=True,
               row=np.broadcast_to(np.arange(7)[:, None], E.shape[:2]))
    o += visor(s, lambda G: over(over(fill(G, bl), lit(bl, 2.2), line(G, (np.abs(G.q) - .62) * G.edge, .20) * (np.abs(G.a) < 34) * (G.q > 0)), deep(bl, 1.2), (G.q < -.0005) * 1.0), base=.45, thick=.4, w0=.1, nq=3, ns=13)
    fr = s.sub(polar(s.R(180) + 1.0, 180, -.7), (0, 1, -.1), (0, 0, 1))                                       # 后面的调节旋钮
    o += revolve(fr, [(1.0, -.1), (1.0, .45), (.82, .60), (0, .62)], 14, lambda G: over(over(fill(G, bl), lit(bl, 1.8), line(G, G.r - .55, .14)), lit(bl, 1.2), line(G, np.radians((G.a + 15) % 30 - 15) * G.r, .10) * (G.r > .8)), ink=.0007)
    # 带子：耳前、耳后两根在耳朵下面合成一根，兜到下巴底下，左侧一个插扣
    web = lambda G: over(over(fill(G, bl), lit(bl, 1.3), line(G, np.abs(G.v) - .72, .16)), deep(bl, 1.4), ((G.D % .34) < .1) * .35)
    J, nn = jaw(118, 7, .20)
    for kx in (1, -1):
        mx = np.array([kx, 1, 1.])
        f0, b0 = s(polar(s.R(kx * 74) - .35, kx * 74, .1)), s(polar(s.R(kx * 118) - .35, kx * 118, -.5))
        join = J[0] * mx + [kx * .12, .9, 0]
        o += ribbon(FLAT, [f0, f0 * .5 + join * .5 + [kx * .55, -.25, 0], join], [(kx, 0, 0)] * 3, .62, .09, web, sec=SEC[::2], m=6, ink=.0008)
        o += ribbon(FLAT, [b0, b0 * .5 + join * .5 + [kx * 1.35, 1.1, .1], join], [(kx, 0, .1)] * 3, .62, .09, web, sec=SEC[::2], m=6, ink=.0008)
    Q, nq = np.concatenate([[J[0] + [.12, .9, .3]], J[1:], (J[1:-1] * [-1, 1, 1])[::-1], [J[0] * [-1, 1, 1] + [-.12, .9, .3]]]), np.concatenate([nn, (nn[:-1] * [-1, 1, 1])[::-1]])
    o += ribbon(FLAT, Q, nq, .66, .11, web, sec=SEC[::2], m=20, ink=.0008)
    p, q = J[2] * .5 + J[3] * .5, unit(nn[2] + nn[3])
    o += extrude(FLAT.sub(p + q * .06, q, J[2] - J[3]), [(-.72, -1.0), (.72, -1.0), (.80, 0), (.72, 1.0), (-.72, 1.0), (-.80, 0)], .42, lambda G: over(fill(G, bl), lit(bl, 1.9), line(G, G.y, .16) + line(G, np.abs(G.y) - .62, .10)), ink=.0007)
    return o


# ---- 三角头巾 -----------------------------------------------------------------------------------------
def kerchief(st):
    """三角巾：长边搭在头顶前面，两角在耳后翘出来，尖垂到后颈。布从头顶往三个角绷，下摆自己起伏。"""
    c = np.array([0, 2.0, 9.4])
    f, sd, b, tp = np.array(st.room) + st.grow
    a = np.sin(np.linspace(-1, 1, 27) * math.pi / 2 * .93) / math.sin(math.pi / 2 * .93) * .975
    q = np.array([0, .03, .10, .19, .28, .38, .48, .58, .68, .78, .88, .965, 1.0])
    k, b_ = np.abs(a), q[:, None]
    corner, tail = np.array([12.4, 3.2, 7.4]) - c, np.array([0, 13.6, -1.2]) - c                # 两角翘在耳朵后面，尖垂到后颈
    end = corner * np.stack([np.sign(a), 1 + 0 * a, 1 + 0 * a], -1)
    uc, yz = unit(corner), (k ** 2.2)[:, None]
    E = np.array([0, -.70, .72]) * (1 - yz) + uc * [0, 1, 1] * yz                                # 前沿：从额发上面横过去落到两角，中间不能有折
    E[:, 0] = np.sin(a * math.pi / 2) * uc[0]
    E = unit(E)
    x = np.radians(a * 84)
    M = unit(np.stack([np.sin(x), .30 * (1 - k), np.cos(x)], -1)) * (1 - (k ** 3)[:, None]) + uc * np.stack([np.sign(a), 1 + 0 * a, 1 + 0 * a], -1) * (k ** 3)[:, None]
    def way(t):                                                                              # 前沿到下摆差不多转了半圈，中间要点明从头顶过；只有靠近下摆才显出尖，上面是圆的
        kk = (k ** 1.9 * (1 - t ** 5) + k * t ** 5)[:, None]
        hem = tail * (1 - kk) + end * kk
        return unit(E * (1 - t) ** 2 + M * 2.3 * t * (1 - t) + unit(hem) * t ** 2), np.linalg.norm(hem, axis=1)
    fine = np.linspace(0, 1, 81)
    turn = np.array([way(t)[0][len(a) // 2 + 3] for t in fine])
    turn = np.concatenate([[0], np.cumsum(np.arccos(np.clip((turn[1:] * turn[:-1]).sum(1), -1, 1)))])
    D, rh = (np.stack(x) for x in zip(*[way(np.interp(t * turn[-1], turn, fine)) for t in q]))      # 每排转过的角度一样大
    rc = np.linalg.norm(corner)
    room = sd + (tp - sd) * np.clip(D[..., 2], 0, 1) ** 2 + (b - sd) * np.clip(D[..., 1], 0, 1) ** 2 + (f - sd) * np.clip(-D[..., 1], 0, 1) ** 2
    r = reach(c, D.reshape(-1, 3), room.ravel()).reshape(D.shape[:2])
    r = np.maximum(r, r * (1 - b_ ** 2.6) + rh * b_ ** 2.6)                                     # 越往下越不贴头，直着绷到下摆
    r = r + (np.maximum(rc, r) - r) * k ** 5
    r = r + .50 * b_ ** 1.8 * np.cos(a * math.pi * 3.6) * (1 - k ** 4) + .10 * (b_ < .05)
    P = c + D * r[..., None]
    fs = [[i * len(a) + j, i * len(a) + j + 1, (i + 1) * len(a) + j + 1, (i + 1) * len(a) + j] for i in range(len(q) - 1) for j in range(len(a) - 1)]
    N = PT.normals(P.reshape(-1, 3), fs).reshape(P.shape)
    I = P - N * (.20 if (N * D).sum() > 0 else -.20)
    m = st.main
    long = np.linalg.norm(np.diff(P, axis=0), axis=2).sum(0)

    def f_(G):
        col = weave(G, fill(G, m), .03, .2)
        e = np.minimum((1 - G.b) * G.long, G.S.max() * 0 + 99)
        for (a0, b0), (a1, b1), w in (((.30, 1.0), (.16, .52), 1.1), ((-.26, 1.0), (-.10, .46), 1.3), ((.66, 1.0), (.44, .55), .8), ((-.62, 1.0), (-.42, .48), .9), ((.05, 1.0), (.02, .72), .7)):
            col = over(col, deep(m, .7), fold(G, G.a * 15, G.b * 17, (a0 * 15, b0 * 17), (a1 * 15, b1 * 17), w))
        col = stitch(G, col, np.where(G.inn < .5, G.b * G.long - .95, 9), G.S, deep(m, 1.9), .11)
        col = stitch(G, col, e - .95, G.S, deep(m, 1.9), .11)
        col = over(col, deep(m, 1.4), line(G, e - .1, .1) * .5)
        return over(col, deep(m, .45), (G.inn > .5) * 1.0)
    tip = np.clip((q[:, None] - .62) / .38, 0, 1) * (1 - sm(np.abs(a) / .62))
    root = P[8, 13]
    pts = [root, (root + P[-1, 13]) / 2, P[-1, 13]]
    ch = ("bow_scarf", pts) if st.loose else None
    Q = np.concatenate([P, I[::-1], P[:1]])                                                       # 外面、下摆、里面、前沿连成一整片
    X = Q.shape[:2]
    bb = np.concatenate([q, q[::-1], q[:1]])[:, None]
    inn = np.array([0.] * len(q) + [1.] * len(q) + [0.])[:, None]
    long = np.broadcast_to(np.maximum(long, .5), X)
    o = sheet(FLAT, Q, f_, tube=True, cover=True, chain=ch, a=np.broadcast_to(a, X), b=np.broadcast_to(bb, X), long=long, inn=np.broadcast_to(inn, X))
    for j, i in ((0, 2), (-1, -3)):                                                              # 两角的窄边
        S_ = np.stack([P[:, j], I[:, j]])
        z = np.zeros(S_.shape[:2])
        e = sheet(FLAT, S_, f_, chain=ch, a=z + a[j], b=np.broadcast_to(q, S_.shape[:2]), long=z + 9, inn=z)
        n = PT.normals(e[0].v, e[0].f)
        if (n * np.repeat([P[:, j] - P[:, i]], 2, 0).reshape(-1, 3)[:len(n)]).sum() < 0:
            e[0].f = mesh.flip(e[0].f)
        o += e
    return o


# ---- 扎在头上的毛巾 -------------------------------------------------------------------------------------
def loop(s, sec, th, paint, twist=None, **k):
    """贴着头一整圈的带子：sec 是截面 (离头多远, 高)，每个高度各自去量那一圈的半径，斜着也贴。"""
    P = np.stack([polar(s.R(th, w) + dr + (twist(th, i, w) if twist else 0), th, w) for i, (dr, w) in enumerate(sec)])
    X = P.shape[:2]
    return sheet(s, P, paint, wrap=True, tube=True, th=np.broadcast_to(th, X), row=np.broadcast_to(np.arange(len(sec))[:, None], X), **k)


def towel(st):
    s = Seat(st)
    th = np.linspace(0, 360, 45)
    sec = [(0, -1.45), (.34, -1.62), (.58, -1.05), (.48, -.35), (.66, .30), (.50, .95), (.34, 1.55), (0, 1.45), (0, -1.45)]
    tw = lambda t, i, w: (.13 * np.sin(np.radians(t * 3 + i * 75)) if 1 <= i <= 6 else 0) + (0 if i in (0, 7, 8) else -.12 * np.exp(-((t - 180) / 16) ** 2))
    m = st.main

    def f(G):
        col = fill(G, m)
        t = (G.th + 180) % 360 - 180
        for a, l, y0, y1, w in ((-34, 16, -.9, .7, .42), (12, 15, .9, -.5, .40), (66, 17, -1.0, .5, .45), (-88, 17, .8, -.6, .45), (120, 12, .7, -.4, .40), (-138, 12, -.8, .5, .4), (158, 7, -.3, .1, .5), (-158, 7, .4, 0, .5)):
            col = over(col, deep(m, .95), fold(G, t * .165, G.w, (a * .165, y0), ((a + l * (1 if a > 0 else -1) * 1.6) * .165, y1), w))
        for y in (-.62, .60):                                                             # 折起来的边
            d = G.w - y - .16 * np.sin(np.radians(G.th * 2 + y * 90))
            col = over(col, deep(m, .75), line(G, d, .10) * (np.sin(np.radians(G.th * 3 + y * 200)) > -.55) * .9)
        return over(col, deep(m, 1.3), ((G.row > 6.6) | (G.row < .4)) * 1.0)
    o = loop(s, sec, th, f, tw)
    r = float(s.R(180)) + .35
    kn = s.sub((0, r + .15, 0), (0, 1, 0), (0, 0, 1))
    cloth = lambda k: (lambda G: over(over(fill(G, m), deep(m, .95), fold(G, G.v * 1.2, G.D, (.5 * k, .1), (-.2 * k, 3.4), .75) * (G.face > -.2)), deep(m, .8), line(G, G.D - G.D.max() + .75, .08) * .7))
    o += revolve(kn, [(0, -.5), (.95, -.3), (1.22, .30), (1.0, .85), (.5, 1.12), (0, 1.16)], 12, lambda G: over(over(fill(G, m), deep(m, .95), fold(G, G.x, G.y, (-.5, -1.1), (.1, .9), .5)), deep(m, .9), line(G, G.x - .55, .10) * .8), ref=(0, 0, 0), sx=.98, sy=1.12)
    for k, n in ((1, "bow_towel_l"), (-1, "bow_towel_r")):                                  # x 朝看背面的人的右手边，正好是人物右侧，名字按人物的左右取
        lp = [(k * .5, .1, .45), (k * 1.9, .95, .95), (k * 3.5, 1.35, .75), (k * 4.7, 1.0, .3)]
        o += ribbon(kn, lp, [(0, -.15, 1), (0, -.1, 1), (k * .2, 0, 1), (k * .4, 0, 1)], (.42, 1.05, 1.42, .95), (.36, .52, .46, .22), cloth(k), m=9)
        tl = [(k * .35, -.2, .55), (k * 1.0, -1.9, 1.05), (k * 1.5, -4.0, .85), (k * 1.95, -6.0, .70)]
        pts = [kn(p) for p in tl[:1] + tl[1:3] + tl[3:]]
        w = lambda t: sm((t - .06) / .25)
        o += ribbon(kn, tl, [(0, .3, 1), (k * .1, .2, 1), (k * .2, .1, 1), (k * .2, .1, 1)], (.45, 1.05, 1.25, 1.30), (.30, .24, .20, .16), cloth(-k), m=10,
                    chain=("bow_towel_" + ("r" if kn((k, 0, 0))[0] < 0 else "l"), pts) if st.loose else None)
    return o


# ---- 头灯、单眼放大镜 -------------------------------------------------------------------------------------
def lamp(st):
    s = Seat(st)
    th = np.linspace(0, 360, 45)
    h = 1.12
    c, d = st.main, st.dark

    def web(G):
        col = over(fill(G, c), deep(c, 1.2), ((G.S % .36) < .12) * .5)
        col = over(col, lit(c, 1.6), line(G, np.abs(G.w) - .66, .13))
        return over(col, deep(c, 1.6), ((G.row > 4.4) | (G.row < .6)) * 1.0)
    o = loop(s, [(0, -h), (.20, -h), (.30, -h + .16), (.30, h - .16), (.20, h), (0, h), (0, -h)], th, web)
    r = float(s.R(0)) + .22
    fr = s.sub((0, -r, .1), (0, -1, -.02), (0, 0, 1))
    box = lambda a, b, q: [(-a + q, -b), (a - q, -b), (a, -b + q), (a, b - q), (a - q, b), (-a + q, b), (-a, b - q), (-a, -b + q)]

    def body(G):
        col = fill(G, d)
        col = over(col, lit(d, 2.0), line(G, np.abs(G.x) - 2.35, .14) * (np.abs(G.y) < 1.2))
        return over(col, lit(d, 2.6), line(G, G.y - 1.5, .12) * (np.abs(G.x) < 1.9))
    o += extrude(fr, box(3.5, 1.75, .5), .55, body, bevel=.14)                                                # 底座
    o += extrude(fr.sub((0, 0, .5), (0, 0, 1), (0, 1, 0)), box(2.75, 1.9, .55), 1.35, body, bevel=.2)               # 灯体
    g = st.glow

    def lens(G):
        col = over(fill(G, g), deep(g, .55), line(G, G.r - .92, .16))
        col = over(col, "#FFFFFF", below(G, G.r - .50))
        for a in range(0, 360, 45):
            col = over(col, deep(g, .4), line(G, np.radians((G.a - a + 180) % 360 - 180) * G.r, .10) * (G.r > .92) * (G.r < 1.25))
        return over(col, deep(d, .6), below(G, 1.30 - G.r))
    o += revolve(fr.sub((0, 0, 1.8), (0, 0, 1), (0, 1, 0)), [(1.62, 0), (1.66, .55), (1.52, .78), (1.32, .78), (1.26, .42), (0, .55)], 20, lens, mat="metal", dense=2.4)
    for x in (-1.0, 1.0):                                                                              # 顶上两个按钮
        o += revolve(fr.sub((x, 1.85, 1.15), (0, 1, 0), (0, 0, -1)), [(.45, -.05), (.45, .22), (.3, .32), (0, .32)], 8, plain(lit(d, 1.6)), ink=.0007)
    for a in (-72, 72):                                                                                 # 两侧的日字扣
        n = polar(1.0, a, 0)
        o += frame(s.sub(polar(s.R(a) + .26, a, 0), n, (0, 0, 1)), [(-.95, -1.32), (.95, -1.32), (.95, 1.32), (-.95, 1.32)], .30, .28, plain(lit(d, 1.0)))
    return o


def loupe(st):
    s = Seat(st)
    th = np.linspace(0, 360, 45)
    h, c = .62, st.main

    def belt(G):
        col = over(fill(G, c), lit(c, 1.5), line(G, np.abs(G.w) - .40, .08) * dash(G.S, .26, .16))
        col = over(col, deep(c, 1.2), line(G, np.abs(G.w) - .55, .1))
        return over(col, deep(c, 1.5), ((G.row > 4.4) | (G.row < .6)) * 1.0)
    o = loop(s, [(0, -h), (.16, -h), (.25, -h + .13), (.25, h - .13), (.16, h), (0, h), (0, -h)], th, belt, mat="leather")
    a = st.at[0]
    n = polar(1.0, a, 0)
    fr = s.sub(polar(s.R(a) + .12, a, .1), unit(n + [0, 0, .06]), (0, 0, 1))
    b, g = st.metal, st.glow

    def f(G):
        r = G.r
        col = fill(G, b)
        col = over(col, deep(b, 1.9), ((G.row > 1.5) & (G.row < 2.5)) * (((G.a % 15) < 6) * 1.0))                       # 滚花
        col = over(col, deep(b, 1.4), (np.abs((G.a - 215 + 180) % 360 - 180) < 55) * (G.row < 4.5) * .85)
        col = over(col, lit(b, 2.8), (np.abs((G.a - 330 + 180) % 360 - 180) < 13) * (G.row < 5.4) * .9)
        in_ = np.clip((G.row - 6.0) / .02, 0, 1)
        col = over(col, g, in_)
        col = over(col, deep(g, 1.8), in_ * below(G, .70 - r))
        col = over(col, "#CFE3F2", in_ * stroke(G, G.x, G.y, [(-.62, .05), (-.42, .48), (.02, .66)], (.03, .20, .03)))
        return over(col, "#8FB4D6", in_ * below(G, np.hypot(G.x - .32, G.y + .30) - .16))
    prof = [(1.42, 0), (1.42, .30), (1.12, .42), (1.12, 1.45), (1.36, 1.60), (1.38, 2.10), (1.24, 2.26), (1.04, 2.26), (.98, 1.90), (0, 2.02)]
    o += revolve(fr, prof, 20, f, mat="metal", dense=2.2, row=np.broadcast_to(np.array([0, 1, 1.4, 2.6, 3, 4, 5, 5.5, 6.05, 7.])[:, None], (10, 21)))
    for q in (a - 13, a + 13, -78, 78):                                                                    # 铆钉
        o += revolve(s.sub(polar(s.R(q) + .22, q, 0), polar(1.0, q, 0), (0, 0, 1)), [(.26, 0), (.24, .10), (0, .17)], 8, plain(b), mat="metal", ink=.0005)
    return o


# ---- 狐狸面具 ------------------------------------------------------------------------------------------
def fox(fr, st, chip):
    """白狐狸面具：额头宽、下巴尖，吻部鼓出来，两只立耳；红色的眼线、额纹、须纹和嘴。架子的 x 朝看的人的右手边，正好是面具自己的左边。"""
    t = np.linspace(0, 360, 37)
    out = curve([0, 25, 50, 75, 100, 125, 145, 162, 180], [3.35, 3.75, 4.30, 4.38, 4.20, 4.05, 4.25, 4.75, 5.05])
    ro = out(np.where(t > 180, 360 - t, t))
    a = np.radians(t)
    red, w0 = st.trim, st.main

    def zf(x, y):
        u = np.hypot(x, y) / np.interp(np.abs(np.degrees(np.arctan2(x, y))), np.linspace(0, 180, 60), out(np.linspace(0, 180, 60)))
        z = 2.7 * np.sqrt(np.clip(1 - .93 * u ** 2, 0, 1)) - .55
        z += 1.25 * np.exp(-(x / 1.15) ** 2 - ((y + 1.55) / 1.25) ** 2)                                         # 吻
        z += .35 * np.exp(-(x / .55) ** 2) * sm((y + 1.5) / 1.2) * sm((2.6 - y) / 1.6)                          # 鼻梁
        z -= .42 * np.exp(-((np.abs(x) - 1.85) / 1.05) ** 2 - ((y - .55 - (np.abs(x) - 1.85) * .35) / .62) ** 2)      # 眼窝
        z += .30 * np.exp(-((np.abs(x) - 2.35) / 1.0) ** 2 - ((y + 1.0) / 1.0) ** 2)                             # 颧骨
        return z
    q = np.array([0, .12, .24, .37, .50, .63, .76, .88, .97])
    X, Y = np.sin(a) * ro * q[:, None], np.cos(a) * ro * q[:, None]
    P = np.stack([X, Y, zf(X, Y)], -1)
    ex, ey = np.sin(a) * ro, np.cos(a) * ro
    edge = np.stack([ex, ey, zf(X[-1], Y[-1]) - .30], -1)
    q2 = [.94, .62, .3, 0]
    I = [np.stack([np.sin(a) * ro * k, np.cos(a) * ro * k, zf(np.sin(a) * ro * k, np.cos(a) * ro * k) - .42 * min(1, 2 * k + .3)], -1) for k in q2]
    P = np.concatenate([P, edge[None], np.stack(I)])
    side = np.broadcast_to(np.array([0] * 10 + [1] * 4)[:, None], P.shape[:2])

    def f(G):
        x, y = G.x, G.y
        X, col = np.abs(x), fill(G, w0)
        col = over(col, deep(w0, .55), stroke(G, X, y, [(.55, 1.5), (.62, .4), (.95, -.9)], (.05, .34, .05)) * .8)                 # 鼻梁侧面、颧骨下的影
        col = over(col, deep(w0, .55), stroke(G, X, y, [(3.7, -.8), (2.6, -2.5), (1.5, -3.5)], (.05, .5, .05)) * .7)
        col = over(col, "#E9A9A2", stroke(G, X, y, [(2.1, -.55), (3.0, -.35), (3.7, .1)], (.10, .55, .10)) * .55)                 # 颊上一抹淡红
        eye = [(.82, .12), (1.45, .52), (2.25, .92), (3.15, 1.62)]
        col = over(col, red, stroke(G, X, y, [(.62, -.12), (1.40, .66), (2.30, 1.18), (3.55, 2.15)], (.10, .62, .74, .06)))           # 红眼线包着细长的眼
        col = over(col, "#2B1A22", stroke(G, X, y, eye, (.05, .34, .36, .03)))
        col = over(col, red, stroke(G, X, y, [(1.15, 1.75), (1.85, 2.10), (2.65, 2.75)], (.05, .30, .04)))                      # 眉
        for p in ([(0, 3.15), (.0, 2.4), (0, 1.45)], ):
            col = over(col, red, stroke(G, X, y, p, (.06, .50, .06)))
        col = over(col, red, stroke(G, X, y, [(.36, 1.75), (.62, 2.35), (.46, 3.0)], (.05, .34, .05)))                          # 额头三瓣火
        for p, w in (([(2.05, -1.15), (2.95, -1.0), (3.85, -.55)], .26), ([(1.95, -1.70), (2.8, -1.75), (3.6, -1.50)], .24), ([(1.75, -2.25), (2.45, -2.45), (3.1, -2.4)], .20)):
            col = over(col, red, stroke(G, X, y, p, (.05, w, .03)))
        col = over(col, "#2B1A22", stroke(G, X, y, [(0, -1.62), (.16, -1.55), (.34, -1.42)], (.36, .30, .06)))                 # 鼻头
        col = over(col, red, stroke(G, X, y, [(0, -2.28), (.45, -2.55), (1.0, -2.45), (1.45, -2.0)], (.13, .17, .15, .03)))        # 嘴角翘起
        col = over(col, red, stroke(G, X, y, [(0, -1.8), (0, -2.05), (0, -2.3)], (.10, .10, .10)))
        return over(col, deep(w0, 1.1), (G.back > .5) * 1.0)
    o = sheet(fr, P[::-1], f, pole=(1, 1), wrap=True, dense=2.4, mat="hard", back=side[::-1])
    for k in (-1, 1):                                                                                     # 耳朵：前面内凹、涂红，背面鼓
        hurt = chip and k > 0
        c0, c1, tp = np.array([k * 1.05, 3.05, .55]), np.array([k * 3.75, 1.95, -.15]), np.array([k * 3.15, 6.45, -.45])
        mid = (c0 + c1) / 2 - [0, .55, 0]
        n = 12
        g = np.linspace(0, 2 * math.pi, n + 1)
        e1, e2 = (c1 - c0) / 2, np.array([0, .1, 1.0])
        sec = mid + np.cos(g)[:, None] * e1 * -1 + np.where(np.sin(g) > 0, .18, .75)[:, None] * np.sin(g)[:, None] * e2
        hs = np.array([0, .22, .45, .68, .86])
        bulge = np.array([1, .95, .78, .50, .24])
        if hurt:                                                                                         # 缺角：耳尖整个崩掉，断口是锯齿
            cut = np.interp(np.cos(g), [-1, -.6, -.25, .15, .55, 1], [.44, .56, .34, .62, .44, .60])
        rows = []
        for h, b in zip(hs, bulge):
            hh = cut * h / .86 if hurt else np.full(n + 1, h)
            bb = np.interp(hh, hs, bulge)
            rows.append(mid + (tp - mid) * hh[:, None] + (sec - mid) * bb[:, None])
        last = np.tile(tp, (n + 1, 1)) if not hurt else np.tile(rows[-1][:-1].mean(0) - [0, .15, .05], (n + 1, 1))
        Q = np.stack([np.tile(mid - [0, .3, .1], (n + 1, 1))] + rows + [last])
        X2 = Q.shape[:2]
        hh = np.array([0, *hs, 1])

        def ear(G, k=k, hurt=hurt):
            col = fill(G, w0)
            u = np.abs(G.g / math.pi - .5) * 2                                                             # 前面正中 0，两边 1
            inn = (G.g < math.pi) * below(G, (u - (.66 - .30 * G.h)) * 1.4) * below(G, (.10 - G.h) * 4) * below(G, (G.h - .84) * 4)
            col = over(col, red, inn)
            col = over(col, deep(red, 1.4), inn * below(G, (u - .22 + .2 * G.h) * 1.4))
            return over(col, "#B99F8E", (G.row > 5.25) * 1.0) if hurt else col
        o += sheet(fr, Q, ear, wrap=True, pole=(1, 1), dense=2.0, mat="hard", g=np.broadcast_to(g, X2), h=np.broadcast_to(hh[:, None], X2), row=np.broadcast_to(np.arange(7)[:, None], X2))
    return o


def tie_line(st, far=None):
    """面具两边的红绳：一根顺着左边头发、一根翻过头顶，都系到脑后发髻底下 [2, (5, 17, 3)]。far(o, d) 给出每个方向上头发有多远，不给就按发壳。"""
    c, fr = np.array([0, 1.0, 12.0]), perch(st)
    far = far or (lambda o, q: reach(o, q, .10, field=shell(st.shell)))
    out = []
    for e, back in (((3.6, 1.2, 0), (-.05, .93, .30)), ((-3.2, 2.4, 0), (-.30, .82, .50))):
        A, B_ = unit(fr(np.array(e) * st.scale) - c), unit(np.array(back))
        w, t = math.acos(A @ B_), np.linspace(0, 1, 17)[:, None]
        d = (np.sin(w * (1 - t)) * A + np.sin(w * t) * B_) / math.sin(w)
        r = np.minimum(far(c, d), reach(c, d, 3.4))                                        # 到发髻跟前就钻进去，不翻到髻外面
        r = np.maximum(np.maximum(r, np.append(r[1:], r[-1])), np.insert(r[:-1], 0, r[0]))
        r = np.convolve(np.pad(r, 2, "edge"), [.1, .2, .4, .2, .1], "valid") + .10
        n = unit(np.cross(d, B_ - A))
        out.append(np.stack([c + d * (r + .17 * math.cos(x))[:, None] + n * .17 * math.sin(x) for x in np.radians(np.linspace(0, 360, 5))]))
    return out


def mask(st):
    if not st.who:                                                                                       # 戴在头侧
        fr = perch(st)
        fr = fr.sub((0, 0, 0), (0, math.sin(math.radians(st.tip)), math.cos(math.radians(st.tip))), (0, 1, 0))
        k = st.scale
        o = fox(Frame(fr.o + unit(fr.M[2]) * .55, fr.M, (k, k, k)), st, "chip" in st.has)
        if "cord" in st.has:                                                                             # 红绳从面具两边绕到脑后
            for P in tie_line(st):
                o += sheet(FLAT, P, plain(st.trim), tube=True, ink=.0006)
        return o
    fr = hang(st, 1.120, 0, lambda r: np.where(r < 4 * st.scale, .8, -.4) * st.scale, 6.5 * st.scale)
    up = Frame(fr.o, np.stack([fr.M[0] * -1, -fr.M[1], fr.M[2]]), fr.S)                                       # 正面朝后，x 换到从背后看的右手边
    k = st.scale
    o = fox(Frame(up.o, up.M, up.S * k), st, "chip" in st.has)
    b, (back, front) = B.Body(), st.away
    at = lambda th, z, off: b.torso_at(math.radians(th), z, off * .01) * 100 - [0, 0, CHIN * 100]
    r, c = .22, st.trim
    tone = lambda G: over(fill(G, c), deep(c, 1.6), (((G.D / .5 + G.v * .5) % 1) < .30) * .8)
    kn = at(180, 1.262, back + .5)
    half = [kn + [.06, 0, .04], at(156, 1.318, back * .75 + r), np.array([6.4, 2.4, 135.4 - CHIN * 100 + front * .7]), at(38, 1.330, front + r), at(18, 1.312, front + r)]      # 从背上的结绕过颈根，在胸前垂成一个弧
    nr = [(0, 1, 0), (0, 1, .3), (0, 0, 1), (0, -1, .5), (0, -1, .3)]
    o += ribbon(FLAT, half + [at(0, 1.303, front + r)] + [p * [-1, 1, 1] for p in half[::-1]], nr + [(0, -1, .3)] + nr[::-1], r, r, tone, sec=OCT, m=36, ink=.0007)
    for sx in (1, -1):                                                                                    # 结下面分开系到面具两边
        e = up((sx * 1.0 * k, 3.1 * k, -.30))
        o += ribbon(FLAT, [kn + [sx * .06, 0, 0], (kn + e) / 2 + [0, .25, 0], e], (0, 1, 0), r, r, tone, sec=OCT, m=7, ink=.0007)
        o += ribbon(FLAT, [kn + [sx * .06, 0, .05], kn + [sx * 1.0, .5, .8], kn + [sx * 2.0, .4, .5], kn + [sx * 1.9, .3, -.4], kn + [sx * .06, .2, -.05]], (0, 1, 0), r * .9, r * .9, tone, sec=OCT, m=11, ink=.0007)
        o += ribbon(FLAT, [kn + [sx * .06, 0, -.1], kn + [sx * .5, .45, -1.1], kn + [sx * .75, .5, -2.3]], (0, 1, 0), (r * .9, r * .9, r * 1.5), r * .9, tone, sec=OCT, m=6, ink=.0007)
    o += revolve(FLAT.sub(kn, (0, 1, 0), (0, 0, 1)), [(0, -.4), (.55, -.2), (.68, .15), (.45, .6), (0, .7)], 9, plain(c), ref=(0, 0, 0), ink=.0007)
    return o


# ---- 发夹 -------------------------------------------------------------------------------------------
def perch(st):
    """贴在头发外壳上的架子：w 朝外，y 朝上，x 朝看的人的右手边。"""
    sh = shell(st.shell)
    p = sh.at(st.at[0], st.at[1])
    n = sh.sd(p[None])[1][0]
    p, n = p * [1, -1, 1], n * [1, -1, 1]
    return Frame(p + n * st.lift, look(n, np.array([0, 0, 1.0]), st.spin))


def pin(fr, c, w=1.5):
    """夹子背后的一条弹簧夹，侧面看得到。"""
    return extrude(fr, [(-w, -.22), (w, -.22), (w, .22), (-w, .22)], .16, plain(c), bevel=.05, mat="metal", ink=.0005)


def star(st):
    fr, k, c = perch(st), st.scale, st.main
    L = []
    for i in range(5):                                                                                   # 五个圆角：每个尖给三个点
        a = math.radians(i * 72)
        for da, r in ((-7, 1.44), (0, 1.52), (7, 1.44), (36, .80)):
            L.append((math.sin(a + math.radians(da)) * r * k, math.cos(a + math.radians(da)) * r * k))

    def f(G):
        r = np.hypot(G.x, G.y) / k
        t = np.degrees(np.arctan2(G.x, G.y))
        col = over(fill(G, c), deep(c, 1.1), ((t % 72) < 36) * (r > .16) * (G.k <= 1.0) * .55)                    # 每个角一半亮一半暗，像切出来的
        col = over(col, lit(c, 3.4), stroke(G, G.x / k, G.y / k, [(-.62, .30), (-.30, .46), (-.16, .82)], (.03, .16, .03)))
        return over(col, deep(c, 1.6), (G.k > 1.05) * 1.0)
    return pin(fr, st.metal, 1.1 * k) + extrude(fr.sub((0, 0, .1), (0, 0, 1), (0, 1, 0)), L, .36 * k, f, bevel=.10, dome=.30 * k, mat="hard", dense=5, ink=.0009)


def moon(st):
    fr, k, c = perch(st), st.scale, st.main
    a = np.radians(np.linspace(-148, 148, 17))
    wd = np.cos(a / 2 * .985) ** .85 * .62 * k + .04
    C = np.stack([-np.cos(a) * 1.02 * k, np.sin(a) * 1.02 * k, 0 * a + .30], -1)
    N = np.stack([-np.cos(a), np.sin(a), 0 * a], -1)
    C += N * (.42 * k - wd)[:, None] * .75
    S = np.array([(1, 0), (.72, .8), (0, 1.15), (-.72, .8), (-1, 0), (-.7, -.7), (.7, -.7), (1, 0)])
    P = C[:, None] + N[:, None] * (S[:, 0] * wd[:, None])[..., None] + np.array([0, 0, 1.0]) * (S[:, 1] * .26)[None, :, None]
    P = np.concatenate([P[:1].mean(1, keepdims=True).repeat(8, 1), P, P[-1:].mean(1, keepdims=True).repeat(8, 1)])
    X = P.shape[:2]

    def f(G):
        col = over(fill(G, c), deep(c, 1.2), below(G, (G.s + .15)) * .8)
        return over(col, lit(c, 3.4), line(G, (G.s - .48) * .6, .12) * (np.abs(G.t - .36) < .15))
    return pin(fr.sub((-1.0 * k, 0, 0), (0, 0, 1), (1, 0, 0)), st.metal, .7 * k) + sheet(fr, P, f, wrap=True, pole=(1, 1), mat="metal", dense=5, ink=.0009, s=np.broadcast_to(S[:, 0], X), t=np.broadcast_to(np.linspace(0, 1, X[0])[:, None], X))


def clock(st):
    """小圆钟：白盘、金边、十二个刻度，长针指十二，短针指三。"""
    fr, k = perch(st), st.scale
    m, d, w = st.metal, st.dark, st.glow

    def f(G):
        r, x, y = np.hypot(G.x, G.y) / k, G.x / k, G.y / k
        col = over(fill(G, w), m, below(G, 1.06 - r))
        col = over(col, deep(m, 1.6), below(G, 1.27 - r))
        a = np.degrees(np.arctan2(x, y))
        col = over(col, d, line(G, np.radians((a + 15) % 30 - 15) * r, .06) * (np.abs(r - .89) < .07))
        return over(col, d, line(G, np.radians((a + 45) % 90 - 45) * r, .11) * (np.abs(r - .85) < .11))
    o = pin(fr, st.metal, 1.2 * k) + revolve(fr.sub((0, 0, .1), (0, 0, 1), (0, 1, 0)), [(1.26 * k, 0), (1.34 * k, .14), (1.30 * k, .40), (1.14 * k, .46), (1.05 * k, .30), (0, .32)], 24, f, mat="metal", dense=6, ink=.0009)
    for L in ([(-.065, -.16), (.065, -.16), (.05, .74), (0, .80), (-.05, .74)], [(-.16, -.085), (-.16, .085), (.48, .07), (.56, 0), (.48, -.07)]):
        o += extrude(fr.sub((0, 0, .41), (0, 0, 1), (0, 1, 0)), np.array(L) * k, .08, plain(d), bevel=.02, mat="metal", ink=0)
    return o + revolve(fr.sub((0, 0, .45), (0, 0, 1), (0, 1, 0)), [(.12 * k, 0), (.11 * k, .10), (0, .12)], 8, plain(m), mat="metal", ink=0)


def paper(st):
    """小黄符：一张长纸条，上端压在发丝里，下端微微翘起来；朱砂画的符脚不是真的字。"""
    fr, k = perch(st), st.scale
    m, red = st.main, st.trim
    h = np.array([2.9, 2.2, 1.2, 0, -1.2, -2.3, -3.0]) * k
    w = np.array([-.10, .10, .16, .20, .30, .55, .95]) * k + .12
    x = np.array([-1, -.94, 0, .94, 1, .94, 0, -.94, -1]) * 1.12 * k
    z = np.array([0, 1, 1, 1, 0, -1, -1, -1, 0]) * .055
    P = np.stack([np.stack([x + .05 * i * k * .5, np.full(9, a), b + z - .09 * (x / k) ** 2], -1) for i, (a, b) in enumerate(zip(h, w))])
    P = np.concatenate([P[:1].mean(1, keepdims=True).repeat(9, 1), P, P[-1:].mean(1, keepdims=True).repeat(9, 1)])
    X = P.shape[:2]

    def f(G):
        x, y = G.x / k - .06, G.y / k
        col = over(fill(G, m), deep(m, .7), line(G, np.abs(x) - 1.0, .07) + line(G, np.abs(y) - 2.7, .07))
        s = [([(-.62, 2.05), (0, 2.25), (.62, 2.05)], (.10, .20, .06)), ([(0, 2.3), (.02, 1.6), (0, .9)], (.16, .13, .08)), ([(-.5, 1.45), (.1, 1.55), (.55, 1.35)], (.06, .16, .10)),
             ([(-.6, .75), (0, .95), (.62, .7), (.45, .1), (-.35, .25), (-.55, -.35), (.2, -.45), (.6, -.7)], (.10, .16, .12, .14, .12, .14, .12, .05)),
             ([(0, -.4), (-.05, -1.3), (.02, -2.1), (.35, -2.35)], (.08, .16, .14, .04)), ([(-.45, -1.05), (-.62, -1.6), (-.55, -2.1)], (.05, .14, .04)), ([(.42, -1.0), (.60, -1.5), (.52, -2.0)], (.05, .14, .04))]
        for p, q in s:
            col = over(col, red, stroke(G, x, y, p, q) * (G.face > -.3))
        return over(col, deep(m, .9), (G.face < -.5) * .8)
    face = np.broadcast_to(np.array([0, 1, 1, 1, 0, -1, -1, -1, 0]), X)
    return sheet(fr, P, f, wrap=True, pole=(1, 1), dense=4, mat="hard", face=face, ink=.0009)


KINDS = dict(cap=cap, peaked=peaked, flatcap=flatcap, bowl=bowl, chef=chef, helmet=helmet, kerchief=kerchief, towel=towel, lamp=lamp, loupe=loupe, straw=straw, cone=cone,
             mask=mask, star=star, moon=moon, clock=clock, paper=paper)
CLIPS = ("mask", "star", "moon", "clock", "paper")
BELTS = dict(towel=1.75, lamp=1.25, loupe=.75)                                                               # 带子的半高
SHADE = dict(cloth="#B9AFD2", hard="#BDB2D3", leather="#A79FC0", metal="#B39FB4")


# ---- 组装 -------------------------------------------------------------------------------------------
@functools.lru_cache(8)
def compose(st):
    cs = KINDS[st.kind](st)
    return cs, pack(cs, st.size)


def build(b=None, st=None):
    st = st or Style()
    cs, at = compose(st)
    bone = "Spine2" if st.who and st.kind in ("straw", "cone", "mask") else "Head"
    groups = {}
    for i, c in enumerate(cs):
        groups.setdefault((c.mat, c.ink, c.ink_color), []).append(i)
    out, n = [], {}
    for (mat, ink, color), ids in groups.items():
        g = [cs[i] for i in ids]
        v, f = mesh.join([(c.v, c.f) for c in g])
        uv = []
        for i, c in zip(ids, g):
            x, y, w, h = at[i]
            uv.append(np.stack([(x + c.uv[:, 0] * w) / st.size, 1 - (y + c.uv[:, 1] * h) / st.size], -1))
        key = "headwear" + ("" if mat == "cloth" else "_" + mat)
        n[key] = n.get(key, 0) + 1
        out.append(Part(key + ("" if n[key] == 1 else "_%d" % n[key]), v * .01 + [0, 0, CHIN], f, key, np.concatenate(uv), ink, color, bones={bone: np.ones(len(v))},
                        springs=springs(g, bone), thin=np.concatenate([c.thin for c in g])))
    return out


def springs(g, bone):
    o = np.concatenate([[0], np.cumsum([len(c.v) for c in g])])
    ch = {}
    for i, c in enumerate(g):
        if not c.chain:
            continue
        name, pts = c.chain[:2]
        P = np.array(pts, float)
        q, w = ch.setdefault(name, (P, np.zeros((len(P) - 1, o[-1]))))
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        e = unit(np.diff(P, axis=0))
        t = np.max([np.where((c.v - P[k]) @ e[k] > 0, s[k] + np.clip((c.v - P[k]) @ e[k], 0, s[k + 1] - s[k]), 0) for k in range(len(e))], 0)
        k = len(e)
        a = np.array([np.clip((t - s[j]) / (s[j + 1] - s[j]) + (.0 if j == 0 else .5), 0, 1) for j in range(k)])        # 每节的权重在节的正中到 1；第一节上半截归头，根部不脱开
        if name == "bow_scarf":                                                                               # 头巾只有垂在颈后的一截能动
            a = a * np.clip(1 - (np.abs(c.v[:, 0]) - 1.5) / 4.0, 0, 1)
        a = np.concatenate([a, np.zeros((1, len(t)))])
        w[:, o[i]:o[i + 1]] = np.maximum(a[:-1] - a[1:], 0)
    feel = dict(kind="ribbon", stiff=.66, drag=.42, gravity=.22, radius=.010, limit=26)
    return [dict(name=k, parent=bone, points=[tuple(map(float, p * .01 + [0, 0, CHIN])) for p in P], w={j: w[j] for j in range(len(w))}, feel=feel) for k, (P, w) in ch.items()]


def mats(texdir, st=None):
    from PIL import Image
    st = st or Style()
    os.makedirs(texdir, exist_ok=True)
    cs, at = compose(st)
    k, N = 2, st.size
    img = np.ones((N, N, 3)) * rgb(st.main)
    for i, c in enumerate(cs):
        x, y, w, h = at[i]
        p = 3
        ui, vi = (np.arange(-p * k, w * k + p * k) + .5) / (w * k), (np.arange(-p * k, h * k + p * k) + .5) / (h * k)
        u, v = c.axes
        J, I = np.meshgrid(np.interp(ui, u, np.arange(len(u))), np.interp(vi, v, np.arange(len(v))))
        G = SimpleNamespace(**{q: map_coordinates(a, [I, J], order=1, mode="nearest") for q, a in c.grid.items()})
        G.px = max(c.size[0] / (w * k), c.size[1] / (h * k))
        col = np.clip(c.paint(G), 0, 1)
        H_, W_ = col.shape[0] // k, col.shape[1] // k
        col = col[:H_ * k, :W_ * k].reshape(H_, k, W_, k, 3).mean((1, 3))
        img[y - p:y - p + H_, x - p:x - p + W_] = col
    path = texdir + "/headwear.png"
    Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype("u1")).save(path)
    kind = dict(cloth="cloth", hard="cloth", leather="leather", metal="metal")
    return {"headwear" + ("" if m == "cloth" else "_" + m): Mat("#FFFFFF", SHADE[m], path, kind=kind[m]) for m in {c.mat for c in cs}}


# ---- 和头发对位 ----------------------------------------------------------------------------------------
def _soft(d, lim, k=.6):
    """超过 lim 的压回来，越靠近越挤，里外次序不乱。"""
    x = d - (lim - k)
    return np.where(x > 0, lim - k + k * (1 - np.exp(-np.clip(x, 0, 50) / k)), d)


def _pick(p, keep):
    """只留下 keep 里的面，把按顶点存的东西一起裁掉。"""
    used = np.unique(np.concatenate([np.asarray(q) for q in keep]))
    mp = -np.ones(len(p.v), int)
    mp[used] = np.arange(len(used))
    sub = lambda a: None if a is None else np.asarray(a)[used]
    return replace(p, v=p.v[used], f=[[int(mp[i]) for i in q] for q in keep], uv=sub(p.uv), normals=sub(p.normals), thin=sub(p.thin), gloss=sub(p.gloss),
                   bones=None if p.bones is None else {k: np.asarray(w)[used] for k, w in p.bones.items()},
                   springs=[dict(c, w={i: np.asarray(w)[used] for i, w in c["w"].items()}) for c in p.springs])


def _locks(p, far, most):
    """每一束头发（面连着面的一片）里只要有一点离得超过 most，整束都算。"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    e = np.array([(q[i - 1], q[i]) for q in p.f for i in range(len(q))])
    n = len(p.v)
    _, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)), directed=False)
    top = np.full(lab.max() + 1, -99.0)
    np.maximum.at(top, lab, far)
    return top[lab] > most


def wear(parts, hair, st, drop=True):
    """帽子和真的头发对一次位，返回 (帽子部件, 头发部件)，两边都是新的，原来的不动。
    帽子、头巾：里面的头发压到帽子内侧，帽口往下慢慢放开；完全盖住的发片剪掉（drop=False 留着）。带子：经过的地方勒下去一道。
    夹子、面具：沿朝外的方向挪到真的发面上。挂在背后的不用调。"""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    if st.who and st.kind in ("straw", "cone", "mask"):
        return list(parts), list(hair)
    cm = lambda v: (np.asarray(v, float) - [0, 0, CHIN]) * 100
    if st.kind in CLIPS:
        fr = perch(st)
        v, f = mesh.join([(cm(p.v), p.f) for p in hair if "ahoge" not in p.name and "wisp" not in p.name])
        t, n = BVHTree.FromPolygons(v.tolist(), f), fr.M[2]
        w = 2.6 if st.kind == "mask" else .7
        hit = []
        for x, y in ((0, 0), (w, 0), (-w, 0), (0, w), (0, -w)):
            q = fr((x, y, 0))
            p = t.ray_cast(Vector(q + n * 6), Vector(-n), 14)[0]
            if p is not None:
                hit.append((np.array(p) - q) @ n)
        if not hit:
            return list(parts), list(hair)
        d = float(np.quantile(hit, .85 if st.kind == "mask" else .6)) + st.lift
        out = [replace(p, v=p.v + n * d * .01) for p in parts]
        if "cord" in st.has:
            def far(o, e):
                r = [t.ray_cast(Vector(o + x * 30), Vector(-x), 30)[3] for x in e]
                return np.array([30 - x if x is not None else 9.0 for x in r])
            old, new = (np.concatenate([P.reshape(-1, 3) for P in q]) for q in (tie_line(st), tie_line(st, far)))
            from scipy.spatial import cKDTree
            k = next(i for i, p in enumerate(parts) if p.mat == "headwear")
            out[k] = replace(parts[k], v=new[cKDTree(old).query(cm(parts[k].v))[1]] * .01 + [0, 0, CHIN])
        return out, list(hair)
    s = Seat(st)
    out = []
    if st.kind in BELTS:
        h = BELTS[st.kind]
        for p in hair:
            q = s.inv(cm(p.v))
            r, th = np.hypot(q[:, 0], q[:, 1]), np.degrees(np.arctan2(q[:, 0], -q[:, 1]))
            lim = np.where(np.abs(q[:, 2]) < 4, np.select([q[:, 2] < -h / 2, q[:, 2] > h / 2], [s.R(th, -h * .8), s.R(th, h * .8)], s.R(th)) + .55 * np.clip(np.abs(q[:, 2]) - h - .25, 0, None), 99)
            free = _locks(p, r - lim, 2.6)                                                                   # 离头远的整束（马尾、发髻）本来就在带子外面，一点不碰
            new = np.where(~free & (np.abs(q[:, 2]) < 4), _soft(r, lim - .22, .45), r)
            thin = "wisp" in p.name
            cut = thin & ~free & (np.abs(q[:, 2]) < h + .5) & (r > lim - .3)                                               # 飞丝横穿带子的整段剪掉
            q[:, :2] *= (new / np.maximum(r, 1e-6))[:, None]
            p = replace(p, v=s(q) * .01 + [0, 0, CHIN])
            if cut.any():
                p = _pick(p, [f_ for f_ in p.f if not cut[list(f_)].any()])
            out.append(p)
        return list(parts), out
    cs, _ = compose(st)
    v, f = mesh.join([(c.v, c.f) for c in cs if c.cover])
    t = BVHTree.FromPolygons(v.tolist(), f)
    scarf = st.kind == "kerchief"
    c = np.array([0, 2.0, 9.4]) if scarf else s((0, 0, 0))
    hole = "hole" in st.has
    for p in hair:
        q = cm(p.v)
        l = s.inv(q)
        d = np.linalg.norm(q - c, axis=1)
        e = (q - c) / np.maximum(d, 1e-6)[:, None]
        hit = np.array([t.ray_cast(Vector(c), Vector(x), 40)[3] or 0.0 for x in e])
        r, th = np.hypot(l[:, 0], l[:, 1]), np.degrees(np.arctan2(l[:, 0], -l[:, 1]))
        inside = hit > 0
        if not scarf:
            inside &= l[:, 2] >= 0
        if scarf:                                                                                          # 前沿外面一点的头发也压低，不拱到布上面来
            near = np.array([t.ray_cast(Vector(c), Vector(unit(x + [0, .30, .12])), 40)[3] or 0.0 for x in e])
            edge = ~inside & (near > 0) & (l[:, 2] > 0)
        lim = np.where(inside, hit - (.60 if st.kind == "chef" else .32), 99)
        if scarf:
            lim = np.where(edge, near + .05, lim)
        new = np.where(d - lim < (6 if scarf else 40), _soft(d, lim), d)
        q = c + e * new[:, None]
        if not scarf:                                                                                      # 帽口以下：贴着帽口出来，每往下一厘米放开一厘米多
            low = (l[:, 2] < 0) & (l[:, 2] > -5)
            lim = s.R(th) - .32 - 1.15 * l[:, 2]
            if hole:
                gap = (l[:, 2] >= 0) & ~inside
                low, lim = low | gap, np.where(gap, s.R(th) - .1, lim)
            k = np.where(low, _soft(r, lim), r) / np.maximum(r, 1e-6)
            m = s.inv(q)
            m[low, :2] = l[low, :2] * k[low, None]
            q = np.where(low[:, None], s(m), q)
        new = replace(p, v=q * .01 + [0, 0, CHIN])
        if drop:
            deepin = inside & (hit > 0) & ((q[:, 2] > 13.5) & (l[:, 2] > 0) if scarf else l[:, 2] > 1.9)
            if scarf:
                deepin &= np.array([t.ray_cast(Vector(c), Vector(unit(x + [0, -.22, 0])), 40)[3] is not None for x in e])
            if hole:
                deepin &= np.abs(th) < 180 - 48
            keep = [f_ for f_ in p.f if not all(deepin[i] for i in f_)]
            if not keep:
                continue
            if len(keep) < len(p.f):
                new = _pick(new, keep)
        out.append(new)
    return list(parts), out


# ---- 每个人 ------------------------------------------------------------------------------------------
STRAW = "#E0B866"
WEAR = {
    "canteen_aunt": Style("chef", main="#F3F2F7", rim=(13.0, 5.2), room=(.9, 1.7, 2.0, 1.4), visor=(56, 2.9, .9, .4)),
    "guard": Style("peaked", main="#2B3A66", trim="#22305A", dark="#25242C", rim=(11.9, 9.3), room=(1.3, 1.5, 1.5, 1.0), visor=(62, 4.6, 2.6, .3)),
    "station_staff": Style("peaked", main="#2A3052", trim="#C2333D", dark="#25242C", rim=(11.9, 9.3), room=(1.3, 1.5, 1.5, 1.0), visor=(62, 4.6, 2.6, .3), has=("badge",)),
    "arcade_staff": Style("cap", main="#33323B", trim="#26262E", dark="#26262E", turn=True, rim=(14.0, 8.6), room=(1.7, 1.9, 1.7, 1.5), has=("hole",), visor=(56, 6.6, 1.9, 1.5)),
    "cap_kid": Style("cap", main="#CF3A3D", trim="#A92D34", metal="#C98A3A", rim=(12.6, 9.2), room=(1.7, 1.9, 1.8, 1.6), has=("hole", "strap", "caps")),
    "crowd_kid_m": Style("cap", main="#F4C531", trim="#D9A21F", rim=(12.6, 9.2), room=(1.6, 1.8, 1.7, 1.5), has=("elastic",)),
    "crowd_kid_f": Style("bowl", main="#F4C531", trim="#E0A923", rim=(12.8, 9.4), room=(1.7, 2.0, 1.9, 1.6)),        # 松紧带会从鬓发里一截截戳出来，不要
    "crowd_grandpa": Style("flatcap", main="#8C7B68", trim="#5F5148", rim=(12.4, 9.0), room=(1.2, 1.4, 1.4, 1.2), visor=(54, 4.9, 1.7, .9)),
    "courier": Style("helmet", main="#F6CF2E", dark="#2C2B34", rim=(13.0, 8.8), room=(1.7, 1.9, 2.0, 2.4), visor=(60, 3.4, .7, .6)),
    "baker": Style("kerchief", main="#EAD3B4", rim=(14, 8), room=(1.4, 1.7, 1.8, 1.1)),
    "ramen_uncle": Style("towel", main="#F6F5F8", rim=(12.6, 9.8), room=(.22, .50, .75, 1.0)),
    "gardener": Style("straw", main=STRAW, trim="#2F4A3A", dark="#8A5A3A", metal="#B0713F", brim=(6.4, 1.3), who="gardener", away=(2.4, 3.0)),
    "river_grandpa": Style("cone", main="#D8B476", trim="#CDAF7C", who="river_grandpa", away=(4.0, 3.7)),
    "scrap_seller": Style("lamp", main="#3F3E49", dark="#33323C", rim=(13.2, 9.6), room=(1.7, 1.5, 1.2, 1.6)),
    "clocksmith": Style("loupe", main="#5A3C32", metal="#B98B45", glow="#2C4666", rim=(13.4, 8.8), room=(.55, 1.0, 1.15, 1.2), at=(-9, 0)),
    "mask_seller": Style("mask", main="#F6F3F0", trim="#C22F38", has=("cord",), at=(56, 15.0), spin=-12, tip=10, lift=-.1, scale=1.05, shell="short"),
    "lost_child": Style("mask", main="#F6F3F0", trim="#C22F38", has=("chip",), who="lost_child", away=(2.2, 1.3), scale=1.5),
    "band_vocal": Style("star", main="#F7C92F", metal="#C9A24A", at=(50, 14.6), spin=-10, scale=1.5),
    "astro": Style("moon", main="#F0C964", metal="#C9A24A", at=(50, 13.4), spin=135, scale=1.3),
    "cafe_owner": Style("clock", metal="#B8895A", dark="#3A2A2A", glow="#FBF7EE", at=(47, 14.2), spin=0),
    "occult_head": Style("paper", main="#F6D84E", trim="#C2352F", at=(66, 14.6), spin=-6, scale=1.2, lift=.5),
}
"""每个人戴的。crowd_ 开头的另有换色在 COLORS。"""
COLORS = {
    "crowd_grandpa": [WEAR["crowd_grandpa"], replace(WEAR["crowd_grandpa"], main="#6B7280", trim="#454C5C"), replace(WEAR["crowd_grandpa"], main="#7C6A4E", trim="#4C4132")],
    "crowd_kid_m": [WEAR["crowd_kid_m"]],
    "crowd_kid_f": [WEAR["crowd_kid_f"]],
}
