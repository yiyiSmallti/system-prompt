"""首饰和手腕上的小东西：耳环、镯子、手表、手绳、拨片项链、防静电手环、针插。

    jewels.build(st=jewels.WEAR["fortune"])，jewels.mats(texdir, st=...)

一个人一份，合成一个部件 jewels、一张小贴图。直接在 T 姿里做，厘米；手腕上的都锁在小臂上，耳环挂在耳垂上，自己会晃。
"""
import os
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

import body as B
from parts import Mat, Part, normals

N = 512
# 贴图里各格的位置 (x0, y0, x1, y1)，像素，y 朝下
CELL = {"gold": (0, 0, 512, 60), "silver": (0, 64, 512, 124), "dark": (0, 128, 512, 188), "strap": (0, 192, 512, 316), "face": (0, 320, 192, 512),
        "a": (200, 322, 260, 382), "b": (264, 322, 324, 382), "c": (328, 322, 388, 382), "d": (392, 322, 452, 382), "dome": (200, 390, 512, 512)}
WRIST = np.array([2.0, 128.5])                      # 手腕截面中心 (y, z)
SKIN = (2.33, 1.93)                                 # 手腕那里皮肤的半深、半高


@dataclass(frozen=True)
class Style:
    """items 里每件是 (种类, 边, 参数…)，边 1 是她的左边、-1 右边、0 不分。"""
    items: tuple = ()
    gold: str = "#E8C05C"
    silver: str = "#C4C7D2"
    dark: str = "#37333A"
    strap: str = "links"                            # 带子怎么画：links 钢表链、braid 编绳、plain 纯色带、leather 皮带
    main: str = "#C4C7D2"                           # 带子颜色
    second: str = "#8F93A4"
    a: str = "#F1EFEA"                              # 四块纯色，各件自己用
    b: str = "#E4C24C"
    c: str = "#8E2F45"
    d: str = "#2C2A31"
    edge: float = .60
    ink: str = "#2E2430"


GOLD_INK = "#4A2F1C"
WEAR = {
    "fortune": Style((("hoop", 1, 3.5, .21, 1.0), ("hoop", -1, 3.5, .21, 1.0), ("bangles", 1, 4), ("bangles", -1, 4)), ink=GOLD_INK),
    "accessory_owner": Style((("charm", 1, "star"), ("charm", -1, "moon")), gold="#D9B45C", ink=GOLD_INK),
    "mask_seller": Style((("hoop", 1, 1.65, .23, 1.15), ("hoop", -1, 1.65, .23, 1.15)), gold="#D6A948", ink=GOLD_INK),
    "teacher_homeroom": Style((("watch", 1),), strap="links", main="#C6CAD4", second="#8B90A3"),
    "band_guitar": Style((("cord", 1), ("cord", -1), ("pick", 0)), strap="braid", main="#7A5040", second="#C9A98C", dark="#33272B", a="#B9B6C2", ink="#2B1B1C"),
    "phone_master": Style((("static", 1),), strap="plain", main="#F2CB35", second="#C99A1C", d="#3B3A42", ink="#33280F"),
    "boutique_staff": Style((("pins", 1),), strap="leather", main="#4A4042", second="#2E272B", c="#93324C", ink="#241A20"),
}


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def spot(name, u, v):
    """格子里的位置 -> UV。u、v 0–1，v 朝下。"""
    x0, y0, x1, y1 = CELL[name]
    u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
    return np.stack([(x0 + 2 + u * (x1 - x0 - 4)) / N, 1 - (y0 + 2 + v * (y1 - y0 - 4)) / N], -1)


NECK = "贴着脖子"                                  # 不写死骨头：单成一个部件，组装时和脖子的皮肤按同一套规矩取权重


class Bag:
    def __init__(self):
        self.P, self.F, self.N, self.UV, self.B, self.S, self.K, self.n = [], [], [], [], [], [], [], 0

    def add(self, P, F, uv, bone, spring=None, ink=1., N=None):
        """bone {骨名: 权重数}；spring (链名, 这块布跟它几成)。绕向按「离自己的中线朝外」由各形状自己保证。"""
        P = np.asarray(P, float)
        self.P.append(P), self.UV.append(np.asarray(uv, float)), self.B.append(bone), self.S.append(spring), self.K.append(np.full(len(P), ink))
        self.N.append(normals(P * .01, F) if N is None else N)
        self.F += [[int(i) + self.n for i in f] for f in F]
        self.n += len(P)


def sweep(C, U, V, sec, closed=True, cell="gold", turns=1., caps=True):
    """截面 sec (s,2) 或 (k,s,2) 沿中线 C (k,3) 扫过去，U、V 是每处截面的两轴。贴图：u 沿着走，v 绕截面一圈。"""
    k = len(C)
    sec = np.broadcast_to(sec, (k, *np.shape(sec)[-2:]))
    s = sec.shape[1]
    P = C[:, None] + U[:, None] * sec[..., :1] + V[:, None] * sec[..., 1:]
    P = np.concatenate([P, P[:, :1]], 1)
    if closed:
        P = np.concatenate([P, P[:1]], 0)
    m = len(P)
    ix = np.arange(m * (s + 1)).reshape(m, s + 1)
    F = np.stack([ix[:-1, :-1], ix[1:, :-1], ix[1:, 1:], ix[:-1, 1:]], -1).reshape(-1, 4)
    q = P.reshape(-1, 3)
    mid = np.repeat(np.concatenate([C, C[:1]]) if closed else C, s + 1, 0)
    c = np.cross(q[F[:, 2]] - q[F[:, 0]], q[F[:, 3]] - q[F[:, 1]])
    turn = (c * (q[F].mean(1) - mid[F].mean(1))).sum() < 0
    F = (F[:, ::-1] if turn else F).tolist()
    uv = spot(cell, np.broadcast_to(np.linspace(0, turns, m)[:, None], ix.shape) % 1.0001, np.broadcast_to(np.linspace(0, 1, s + 1), ix.shape)).reshape(-1, 2)
    if not closed and caps:
        for e, w in ((0, -1), (-1, 1)):
            r = ix[e, :-1].tolist()
            t = C[0] - C[1] if e == 0 else C[-1] - C[-2]
            o = np.cross(q[r[1]] - q[r[0]], q[r[2]] - q[r[0]])
            F.append(r if o @ t > 0 else r[::-1])
    return q, F, uv


def oval(n, a, b, e=2.0, phase=0.):
    t = np.arange(n) / n * 2 * np.pi + phase
    c, s = np.cos(t), np.sin(t)
    return np.stack([a * np.sign(c) * np.abs(c) ** (2 / e), b * np.sign(s) * np.abs(s) ** (2 / e)], -1)


def lathe(at, ax, prof, n=14, cell="silver", face=None):
    """绕轴转一圈的壳：prof [(半径, 高)…] 从底到顶。face 给格子名就把顶面贴上那格（圆形取景）。"""
    ax = unit(np.asarray(ax, float))
    u = unit(np.cross(ax, [0, 1., 0] if abs(ax[1]) < .9 else [1., 0, 0]))
    v = np.cross(ax, u)
    t = np.arange(n + 1) / n * 2 * np.pi
    d = np.cos(t)[:, None] * u + np.sin(t)[:, None] * v
    d[-1] = d[0]
    P = np.concatenate([at + r * d + h * ax for r, h in prof])
    m = len(prof)
    ix = np.arange(m * (n + 1)).reshape(m, n + 1)
    F = np.stack([ix[:-1, :-1], ix[:-1, 1:], ix[1:, 1:], ix[1:, :-1]], -1).reshape(-1, 4).tolist()
    uv = spot(cell, np.broadcast_to(np.linspace(0, 1, n + 1), ix.shape), np.broadcast_to(np.linspace(.9, .1, m)[:, None], ix.shape)).reshape(-1, 2)
    F = [[a for k, a in enumerate(f) if np.linalg.norm(P[a] - P[f[k - 1]]) > 1e-9] for f in F]
    F = [f for f in F if len(f) > 2]
    if prof[-1][0] > 0:
        r, h = prof[-1]
        a = len(P)
        P = np.concatenate([P, at + r * d[:-1] + h * ax])
        uv = np.concatenate([uv, spot(face, .5 + .5 * np.sin(t[:-1] - np.pi / 2), .5 - .5 * np.cos(t[:-1] - np.pi / 2)) if face else spot(cell, np.full(n, .5), np.full(n, .25))])
        F.append(list(range(a, a + n)))
    used = np.unique(np.concatenate(F))
    new = -np.ones(len(P), int)
    new[used] = np.arange(len(used))
    return P[used], [[int(new[i]) for i in f] for f in F], uv[used]


def ball(at, r, cell, n=8, sq=1., ax=(0, 0, 1.), spot_=(.5, .5), rings=5):
    t = np.linspace(-np.pi / 2, np.pi / 2, rings)
    P, F, uv = lathe(np.asarray(at, float), ax, [(max(r * np.cos(x), 0) if abs(x) < 1.57 else 0., r * sq * np.sin(x)) for x in t], n, cell)
    return P, F, np.repeat(spot(cell, *spot_)[None], len(P), 0) if spot_ else uv


# ---- 耳环 ----------------------------------------------------------------------------------------------
@lru_cache(1)
def lobe():
    """左耳垂正面中央。"""
    import ear
    v = next(p for p in ear.build() if p.name == "ear_L").v * 100
    low = v[:, 2].min()
    q = v[(v[:, 2] > low + .35) & (v[:, 2] < low + 1.05)]
    out = q[q[:, 0] > q[:, 0].max() - .25]
    return np.array([out[:, 0].max(), out[:, 1].mean() - .05, low + .62])


def looks(side):
    """耳环的平面：斜着朝前朝外，正面和侧面都看得见整个圈。返回 (横向, 法线)。"""
    n = unit(np.array([.72 * side, -.70, 0]))
    return np.cross([0, 0, 1.], n), n


def stud(bag, side, r=.27):
    at = lobe() * [side, 1, 1]
    out = np.array([side, -.25, 0.])
    P, F, uv = lathe(at - unit(out) * .10, out, [(r * .8, 0), (r, .10), (r * .8, .24), (0, .32)], 10, "gold")
    bag.add(P, F, uv, "Head")
    return at + unit(out) * .10


def spring(bag, side, pivot, tip):
    name = "ear_" + ("l" if side > 0 else "r")
    return name, pivot, tip


def hoop(bag, side, R, r, tall):
    top = stud(bag, side, .30)
    X, n = looks(side)
    k = 34 if R > 2.5 else 26
    t = np.arange(k) / k * 2 * np.pi
    pivot = top + np.array([.06 * side, 0, -.16])
    c = pivot - np.array([0, 0, R * tall - r])
    C = c + X * (np.sin(t) * R)[:, None] + np.array([0, 0, 1.]) * (np.cos(t) * R * tall)[:, None]
    U = unit(C - c)
    P, F, uv = sweep(C, U, np.repeat(n[None], k, 0), oval(7, r, r * 1.05), True, "gold", 1)
    bag.add(P, F, uv, "Head", spring(bag, side, pivot, c - [0, 0, R * tall]))


def link(bag, side, at, r, wire, n, sp, k=12):
    """小环。at 是环的顶点。"""
    t = np.arange(k) / k * 2 * np.pi
    X = np.cross([0, 0, 1.], n)
    c = at - np.array([0, 0, r])
    C = c + X * (np.sin(t) * r * .8)[:, None] + np.array([0, 0, 1.]) * (np.cos(t) * r)[:, None]
    P, F, uv = sweep(C, unit(C - c), np.repeat(n[None], k, 0), oval(5, wire, wire), True, "gold")
    bag.add(P, F, uv, "Head", sp, .7)
    return at - np.array([0, 0, 2 * r])


def plate(out, n, thick, bulge, cell, X, at):
    """轮廓 out (k,2) 做成中间鼓、边上有倒角的小牌子。"""
    k = len(out)
    mid = out.mean(0)
    Z = np.array([0, 0, 1.])
    put = lambda q, h: at + q[:, :1] * X + q[:, 1:] * Z + n * h
    ins = mid + (out - mid) * .80
    rows = [put(ins, -thick / 2), put(out, -thick * .25), put(out, thick * .25), put(ins, thick / 2)]
    P = np.concatenate(rows + [put(mid[None], -thick / 2 - bulge), put(mid[None], thick / 2 + bulge)])
    j = np.roll(np.arange(k), -1)
    i = np.arange(k)
    F = []
    for a in range(3):
        F += np.stack([a * k + i, a * k + j, (a + 1) * k + j, (a + 1) * k + i], -1).tolist()
    F += [[3 * k + a, 3 * k + b, 4 * k + 1] for a, b in zip(i, j)] + [[b, a, 4 * k] for a, b in zip(i, j)]
    c = sum(np.dot(P[f[0]] - at, np.cross(P[f[1]] - P[f[0]], P[f[2]] - P[f[0]])) for f in F)
    if c < 0:
        F = [f[::-1] for f in F]
    lo, hi = out.min(0), out.max(0)
    h = np.concatenate([np.tile(1 - (out - lo)[:, 1] / (hi - lo)[1], 4), [.45, .30]])
    uv = spot(cell, np.full(len(P), .5), .15 + .5 * np.clip(h, 0, 1))
    return P, F, uv


def charm(bag, side, kind):
    top = stud(bag, side, .22)
    X, n = looks(side)
    pivot = top + np.array([.05 * side, 0, -.10])
    sp = spring(bag, side, pivot, pivot - np.array([0, 0, 4.0]))
    at = pivot
    for _ in range(3):
        at = link(bag, side, at, .24, .055, n, sp) + np.array([0, 0, .08])
    if kind == "star":
        t = np.arange(10) * np.pi / 5
        R = np.where(np.arange(10) % 2 == 0, 1.32, .60)
        out = np.stack([np.sin(t) * R, np.cos(t) * R], -1)
        P, F, uv = plate(out, n, .24, .16, "gold", X, at - np.array([0, 0, 1.28]))
        bag.add(P, F, uv, "Head", sp)
    else:
        k = 25
        a = np.radians(np.linspace(52, 336, k))                                  # 开口朝前上
        w = .40 * np.sin(np.linspace(0, np.pi, k)) ** .7 + .045
        c = np.stack([np.cos(a), np.sin(a)], -1) * (1.38 - (w - .045) * .9)[:, None]
        C = at - np.array([0, 0, 1.32]) + c[:, :1] * X * side + c[:, 1:] * np.array([0, 0, 1.])
        U = unit(np.cross(n, np.gradient(C, axis=0)))
        P, F, uv = sweep(C, U, np.repeat(n[None], k, 0), w[:, None, None] * np.array(oval(8, 1, .55)), False, "gold")
        bag.add(P, F, uv, "Head", sp)


# ---- 手腕 ----------------------------------------------------------------------------------------------
def around(x, ry, rz, k, side, tilt=0., off=(0, 0), e=2.15):
    """绕手腕的一圈中线，从手背正中（+Z，垂手时朝外）开始往前走。返回 (点, 朝外, 沿手臂方向)。"""
    t = np.arange(k) / k * 2 * np.pi
    c, s = np.cos(t), np.sin(t)
    y = -ry * np.sign(s) * np.abs(s) ** (2 / e)
    z = rz * np.sign(c) * np.abs(c) ** (2 / e)
    C = np.stack([np.full(k, x) + tilt * z, WRIST[0] + off[0] + y, WRIST[1] + off[1] + z], -1) * [side, 1, 1]
    T = unit(np.roll(C, -1, 0) - np.roll(C, 1, 0))
    A = np.repeat(np.array([[side, 0, 0.]]), k, 0)
    U = unit(np.cross(T, A))
    if ((C - C.mean(0)) * U).sum() < 0:
        U = -U
    return C, U, A


def fore(side):
    return ("Left" if side > 0 else "Right") + "ForeArm"


def band(bag, side, x, width, thick, cell="strap", turns=1., k=28, gap=.10):
    """贴着手腕的一条带子，四边倒角。"""
    C, U, A = around(x, SKIN[0] + gap + thick / 2, SKIN[1] + gap + thick / 2, k, side)
    b, w, h = min(.07, thick * .3), width / 2, thick / 2
    sec = np.array([(h, -w + b), (h, w - b), (h - b, w), (-h, w), (-h, -w), (h - b, -w)])
    P, F, uv = sweep(C, U, A, sec, True, cell, turns)
    # 截面第一条边是正面，占贴图上 5%–95%，其余几条窄边取边上的颜色
    m = len(P) // 7
    v = np.tile([.06, .94, .985, .985, .015, .015, .06], m)
    u = np.repeat(np.linspace(0, 1, m), 7)
    # 最后一点回到第一点：窄边落在正面起点那侧
    bag.add(P, F, spot(cell, u, v), fore(side))


def bangles(bag, side, num):
    for i in range(num):
        r = (.17, .21, .17, .20)[i % 4]
        x = 47.6 + i * .98
        C, U, A = around(x, 2.72 + .05 * (i % 2), 2.42 + .04 * ((i + 1) % 2), 26, side, tilt=(.07, -.05, .06, -.06)[i % 4], off=((.10, -.08, .06, -.05)[i % 4], .22), e=2.0)
        P, F, uv = sweep(C, U, A, oval(5, r, r * 1.25), True, "gold", 1)
        bag.add(P, F, uv, fore(side))


def watch(bag, side):
    x = 49.2
    band(bag, side, x, 1.55, .24)
    top = np.array([side * x, WRIST[0], WRIST[1] + SKIN[1] + .10])
    P, F, uv = lathe(top, (0, 0, 1.), [(1.50, -.14), (1.72, .02), (1.76, .30), (1.62, .50), (1.36, .52), (1.32, .44)], 22, "silver", "face")
    bag.add(P, F, uv, fore(side))
    P, F, uv = lathe(top + np.array([side * 1.68, 0, .18]), (side, 0, 0), [(.20, 0), (.24, .06), (.24, .26), (.16, .32)], 8, "silver")            # 表冠在朝手那侧
    bag.add(P, F, uv, fore(side))
    for s in (1, -1):                                                                                                                       # 表耳：表壳和表链之间的一段
        C, U, A = around(x, SKIN[0] + .24, SKIN[1] + .30, 48, side)
        ii = [(s * j) % 48 for j in range(3, 7)]
        w = np.array([1.12, 1.05, .95, .84])
        sec = np.stack([np.array([(.17, -q + .08), (.17, q - .08), (.09, q), (-.12, q), (-.12, -q), (.09, -q)]) for q in w])
        P, F, uv = sweep(C[ii], U[ii], A[ii], sec, False, "silver")
        bag.add(P, F, uv, fore(side))


def rope(bag, path, r, bone, cell, turns, k, n=7, ink=1., spring_=None, end=True):
    """两股拧的绳：半径一鼓一鼓。"""
    import mesh
    C = mesh.catmull(path, k)
    T = unit(np.gradient(C, axis=0))
    ref = np.array([0, 0, 1.]) if abs(T[:, 2]).mean() < .7 else np.array([0, 1., 0])
    U = unit(np.cross(T, ref))
    V = np.cross(T, U)
    q = r * (1 + .10 * np.cos(np.arange(k) * 2.2))
    if end:
        q[-3:] *= (1.45, 1.6, .9)                                                 # 梢上打一个结
    P, F, uv = sweep(C, U, V, q[:, None, None] * np.array(oval(n, 1, 1)), False, cell, turns)
    bag.add(P, F, uv, bone, spring_, ink)


def cord(bag, side):
    x, k = 49.4, 40
    C, U, A = around(x, SKIN[0] + .30, SKIN[1] + .30, k, side, tilt=.10 * side)
    r = .30 * (1 + .09 * np.cos(np.arange(k) / k * 2 * np.pi * 20))
    P, F, uv = sweep(C, U, A, r[:, None, None] * np.array(oval(7, 1, 1.25)), True, "strap", 1)
    bag.add(P, F, uv, fore(side))
    i = 31 if side > 0 else 31                                                    # 绳结在手背靠后的一边，梢垂向手
    p = C[i]
    P, F, uv = ball(p + U[i] * .15, .46, "strap", 8, spot_=(.02, .5))
    bag.add(P, F, uv, fore(side))
    for dy, ln in ((.0, 3.0), (.45, 2.2)):
        q = p + U[i] * .25
        d = np.array([side, 0, 0.])
        rope(bag, [q, q + d * ln * .35 + U[i] * (.32 + dy * .3), q + d * ln * .7 + U[i] * (.40 + dy) + [0, dy * .4, 0], q + d * ln + U[i] * (.30 + dy) + [0, dy * .5, 0]], .15, fore(side), "strap", .35, 9, 5, .8)


def static(bag, side):
    x = 49.4
    band(bag, side, x, 1.70, .20)
    # 手背偏前的黑色按扣
    C, U, A = around(x, SKIN[0] + .32, SKIN[1] + .32, 40, side)
    ii = [1, 2, 3, 4, 5]
    sec = np.array([(.10, -.56), (.10, .56), (.03, .64), (-.10, .64), (-.10, -.64), (.03, -.64)])
    P, F, _ = sweep(C[ii], U[ii], A[ii], sec, False, "d")
    bag.add(P, F, np.repeat(spot("d", .5, .5)[None], len(P), 0), fore(side))
    # 卷卷线：从带子后侧出来，绕个弯垂向手
    import mesh
    y1 = WRIST[0] + SKIN[0]
    path = np.array([(49.9, y1 + .15, 129.0), (51.2, y1 + .85, 129.3), (53.0, y1 + 1.45, 129.5), (54.9, y1 + 1.65, 129.4), (56.3, y1 + 1.15, 129.2), (56.9, y1 + .45, 129.1)])
    turns, k = 13, 105
    A = mesh.catmull(path, k)
    T = unit(np.gradient(A, axis=0))
    U = unit(np.cross(T, [0, 0, 1.]))
    V = np.cross(T, U)
    a = np.linspace(0, turns * 2 * np.pi, k)
    H = A + (U * np.cos(a)[:, None] + V * np.sin(a)[:, None]) * .30
    TH = unit(np.gradient(H, axis=0))
    O = unit(H - A)
    P, F, uv = sweep(H * [side, 1, 1], unit(O - TH * (O * TH).sum(1, keepdims=True)) * [side, 1, 1], np.cross(TH, O) * [side, 1, 1], oval(4, .135, .135, phase=.78), False, "b")
    b = np.clip((np.abs(P[:, 0]) - 51.5) / 4, 0, 1) * .5
    bag.add(P, F, np.repeat(spot("b", .5, .5)[None], len(P), 0), {fore(side): 1 - b, fore(side).replace("ForeArm", "Hand"): b}, None, .7)


def pins(bag, side):
    x = 49.0
    band(bag, side, x, 1.35, .24)
    ax = unit(np.array([-.62 * side, -.10, .78]))                                 # 软垫朝外、朝手肘那头仰着
    c = np.array([side * x, WRIST[0], WRIST[1] + SKIN[1] + 1.25])
    P, F, uv = lathe(c, ax, [(.75, -1.42), (1.45, -1.12), (1.90, -.55), (2.06, .02), (2.02, .16), (1.86, .17)], 18, "dark")
    bag.add(P, F, uv, fore(side))
    t = np.linspace(0, np.pi / 2, 6)
    n = 18
    P, F, uv = lathe(c + ax * .10, ax, [(1.88 * np.cos(q) if q < 1.57 else 0., 1.42 * np.sin(q)) for q in t], n, "dome")
    bag.add(P, F, uv, fore(side))
    u = unit(np.cross(ax, [0, 1., 0]))
    v = np.cross(ax, u)
    for i, (a, b, ln, col) in enumerate(((-.55, -.60, 2.3, "a"), (.10, -.20, 2.7, "b"), (-.25, .50, 2.4, "a"), (.55, .62, 2.1, "b"))):
        d = unit(ax + u * a * .45 + v * b * .55)
        q = c + ax * .5 + u * a + v * b
        C = q + d * np.linspace(.4, ln, 3)[:, None]
        U = np.repeat(unit(np.cross(d, [0, 0, 1.]))[None], 3, 0)
        P, F, uv = sweep(C, U, np.cross(d, U), oval(4, .055, .055), False, "silver")
        bag.add(P, F, uv, fore(side), None, .5)
        P, F, uv = ball(C[-1], .26, col, 8)
        bag.add(P, F, uv, fore(side), None, .8)


# ---- 项链 ----------------------------------------------------------------------------------------------
def pick(bag, side):
    """细皮绳贴着脖子绕到胸口，挂一枚拨片。绳子藏在衬衫领子里，只露前面一段。"""
    import hands
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    skin = next(p for p in hands.build() if p.name == "neck")
    tree = BVHTree.FromPolygons((skin.v * 100).tolist(), [list(f) for f in skin.f])
    k = 56
    t = np.arange(k) / k * 2 * np.pi
    a = np.abs((t + np.pi) % (2 * np.pi) - np.pi)
    z = np.interp(np.degrees(a), [0, 8, 16, 26, 38, 55, 80, 120, 180], [132.6, 133.0, 133.8, 134.7, 135.6, 136.6, 137.5, 138.3, 138.7])
    b, C = B.Body(), []
    for q, h in zip(t, z):
        d = np.array([np.sin(q), -np.cos(q), 0])
        o = np.array([0, 2.6, h]) + d * 30
        r = tree.ray_cast(Vector(o), Vector(-d))
        p = np.array(r[0]) if r[0] is not None else b.neck_at(q, h * .01) * 100
        C.append(p + d * .20)
    C = np.array(C)
    for _ in range(3):
        C = (np.roll(C, 1, 0) + 2 * C + np.roll(C, -1, 0)) / 4
    T = unit(np.roll(C, -1, 0) - np.roll(C, 1, 0))
    O = unit(C - np.array([0, 2.6, 0]) * [1, 1, 0] - [0, 0, 1] * C[:, 2:])
    U = unit(O - T * (O * T).sum(1, keepdims=True))
    P, F, uv = sweep(C, U, np.cross(T, U), oval(5, .10, .10), True, "dark")
    bag.add(P, F, uv, NECK, None, .7)
    n = unit(np.array([0, -.90, .30]))
    at = C[0] + n * .16
    kk = 12
    q = np.arange(kk) / kk * 2 * np.pi
    c = at - np.array([0, 0, .26])
    R = c + np.stack([np.sin(q) * .20, np.zeros(kk), np.cos(q) * .30], -1)
    P, F, uv = sweep(R, unit(R - c), np.repeat(np.array([[0, -1., 0]]), kk, 0), oval(5, .06, .06), True, "silver")
    bag.add(P, F, uv, NECK, None, .6)
    # 拨片：上宽下尖的圆角三角
    s = np.arange(26) / 26 * 2 * np.pi
    r = 1 / (np.abs(np.cos(s)) ** 2.6 + np.abs(np.sin(s)) ** 2.6) ** (1 / 2.6)
    x, y = np.sin(s) * r, np.cos(s) * r
    out = np.stack([x * .98 * np.interp(y, [-1, -.7, -.2, .5, 1], [.20, .48, .80, 1.0, .92]), y * 1.12], -1)
    Z = unit(np.array([0, 0, 1.]) - n * n[2])
    P, F, uv = plate(out, np.array([0, -1., 0]), .15, .02, "a", np.array([1., 0, 0]), np.zeros(3))
    c = at - Z * 1.55 + n * .30
    P = c + P[:, :1] * np.array([1., 0, 0]) + P[:, 2:] * Z - P[:, 1:2] * n
    bag.add(P, F, np.repeat(spot("a", .5, .5)[None], len(P), 0), NECK)


MAKE = {"hoop": hoop, "charm": charm, "bangles": bangles, "watch": watch, "cord": cord, "static": static, "pins": pins, "pick": pick}


def build(b=None, st=None):
    """返回 [jewels]；有项链的再多一件 jewels_neck。材质键都是 jewels。"""
    st = st or WEAR["fortune"]
    hard, soft = Bag(), Bag()
    for kind, side, *arg in st.items:
        MAKE[kind](soft if kind == "pick" else hard, side, *arg)
    return [q for g, name in ((hard, "jewels"), (soft, "jewels_neck")) if g.n for q in [part(g, name, st)]]


def part(g, name, st):
    n, bones, chains, o = g.n, {}, {}, 0
    for P, w, s in zip(g.P, g.B, g.S):
        k = slice(o, o + len(P))
        for bone, x in () if w is NECK else w.items() if isinstance(w, dict) else [(w, 1.)]:
            bones.setdefault(bone, np.zeros(n))[k] = x
        if s:
            c = chains.setdefault(s[0], dict(name=s[0], parent="Head", points=[tuple(s[1] * .01), tuple(s[2] * .01)], w={0: np.zeros(n)},
                                             feel=dict(kind="ribbon", stiff=.30, drag=.22, gravity=.55, radius=.004, limit=42)))
            c["w"][0][k] = 1
        o += len(P)
    how = dict(bones=bones) if bones else dict(only=("Spine2", "Neck", "LeftShoulder", "RightShoulder"), rounds=2)
    return Part(name, np.concatenate(g.P) * .01, g.F, "jewels", np.concatenate(g.UV), .00075, st.ink, normals=np.concatenate(g.N), thin=np.concatenate(g.K),
                springs=list(chains.values()), **how)


# ---- 贴图 ----------------------------------------------------------------------------------------------
def rgb(h):
    return np.array([int(h.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255


def step(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def paint(st, path):
    img = np.zeros((N, N, 3), np.float32) + rgb(st.main)
    grid = lambda c: np.meshgrid((np.arange(c[2] - c[0]) + .5) / (c[2] - c[0]), (np.arange(c[3] - c[1]) + .5) / (c[3] - c[1]))
    put = lambda k, col: img.__setitem__((slice(CELL[k][1], CELL[k][3]), slice(CELL[k][0], CELL[k][2])), col)
    white, night = np.ones(3), rgb("#5A3A3C")
    for k in ("gold", "silver", "dark"):                                # 金属条：绕截面一圈一道亮、一道暗，边都是硬的
        u, v = grid(CELL[k])
        c = rgb(getattr(st, k))
        col = np.broadcast_to(c, (*u.shape, 3)).copy()
        w = v + .05 * np.sin(2 * np.pi * u * 3)
        dn = night if k == "gold" else rgb("#4B4A66")
        col += (dn - col) * (.36 * step(w, .52, .56) * (1 - step(w, .84, .88)))[..., None]
        col += (white - col) * ((.62 if k != "dark" else .18) * step(w, .14, .17) * (1 - step(w, .27, .30)))[..., None]
        put(k, col)
    u, v = grid(CELL["strap"])
    A, S = rgb(st.main), rgb(st.second)
    col = np.broadcast_to(A, (*u.shape, 3)).copy()
    if st.strap == "links":                                             # 三排表链，中排窄而亮
        i = np.floor(u * 30)
        x = u * 30 - i
        row = np.where(v < .31, 0, np.where(v > .69, 2, 1))
        y = np.where(row == 0, v / .31, np.where(row == 2, (v - .69) / .31, (v - .31) / .38))
        x = np.where(row == 1, (x + .5) % 1, x)
        col += (white - col) * (np.where(row == 1, .50, .16) * step(x, .16, .2) * (1 - step(x, .5, .54)))[..., None]
        col += (S - col) * (.8 * step(x, .70, .74))[..., None]
        gap = np.maximum(np.maximum(1 - step(x, .03, .09), step(x, .91, .97)), np.maximum(1 - step(y, .02, .08), step(y, .92, .98)))
        col += (rgb("#4B4D5E") - col) * (gap * .85)[..., None]
    elif st.strap == "braid":                                           # 四股编：深浅两色的斜格
        p, q = u * 20 + v * 2.5, u * 20 - v * 2.5
        a, b_ = p - np.floor(p), q - np.floor(q)
        k = (np.floor(p) + np.floor(q)) % 2 == 0
        col = np.where(k[..., None], A, S)
        col = col + (rgb(st.dark) - col) * (.85 * np.maximum(step(np.abs(a - .5), .36, .44), step(np.abs(b_ - .5), .36, .44)))[..., None]
        col = col + (white - col) * (.16 * (1 - step(np.hypot(a - .4, b_ - .45), .14, .2)))[..., None]
    else:
        e = np.minimum(v, 1 - v)
        col += (S - col) * (.75 * (1 - step(e, .075, .085)))[..., None]
        if st.strap == "leather":
            col += (white - col) * (.12 * step(v, .22, .25) * (1 - step(v, .40, .43)))[..., None]
            col += (rgb("#8A7A74") - col) * (((e > .13) & (e < .165) & ((u * 60) % 1 < .6))[..., None] * .8)
        else:                                                           # 织带：细细的横纹
            col += (S - col) * (.30 * step(np.cos(2 * np.pi * u * 60), .5, .8) * (e > .1))[..., None]
    put("strap", col)
    for k in "abcd":
        put(k, rgb(getattr(st, k)))
    u, v = grid(CELL["dome"])                                           # 软垫：一瓣瓣缝线，v 0 是顶
    col = np.broadcast_to(rgb(st.c), (*u.shape, 3)).copy()
    x = np.abs((u * 8) % 1 - .5)
    col += (white - col) * (.20 * (1 - step(x, .16, .2)) * step(v, .30, .34) * (1 - step(v, .55, .6)))[..., None]
    col += (rgb("#4A1428") - col) * np.maximum(step(x, .44, .47) * .9, .55 * step(v, .80, .84))[..., None]
    put("dome", col)
    s = 4                                                               # 表盘
    im = Image.new("RGB", (192 * s, 192 * s), "#23262F")
    g = ImageDraw.Draw(im)
    c = 96 * s
    dot = lambda r, col_: g.ellipse([c - r, c - r, c + r, c + r], fill=col_)
    dot(95 * s, "#AEB3C2"), dot(84 * s, "#262A36"), dot(60 * s, "#30364A")
    for i in range(12):
        a = i * np.pi / 6
        d = np.array([np.sin(a), -np.cos(a)])
        p, q = c + d * 62 * s, c + d * 79 * s
        g.line([*p, *q], fill="#E9ECF4", width=(9 if i % 3 == 0 else 5) * s)
    for a, r, w in ((-55, 40, 9), (62, 58, 6)):
        a = np.radians(a)
        g.line([c, c, c + np.sin(a) * r * s, c - np.cos(a) * r * s], fill="#F4F6FB", width=w * s)
    dot(7 * s, "#F4F6FB")
    put("face", np.asarray(im.resize((192, 192), Image.LANCZOS), np.float32) / 255)
    Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype("uint8"), "RGB").save(path)
    return path


def mats(texdir, st=None):
    st = st or WEAR["fortune"]
    os.makedirs(texdir, exist_ok=True)
    return {"jewels": Mat("#FFFFFF", "#B9A9BE", paint(st, os.path.join(texdir, "jewels.png")), edge=st.edge, kind="metal")}
