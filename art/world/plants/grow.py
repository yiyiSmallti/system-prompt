"""花木的网格生成（纯 numpy，不依赖 bpy）。

做法：先摆树冠的球形团块，再从主干分叉，用带弯势的曲线连到每个团块；树冠是围着团块的叶簇面片，
法线从团块中心往外（再掺一点整冠中心和朝上），二分光影成团。
坐标是 Blender 的：x 右、y 后、z 上，正面朝 -Y，原点在底面中心。
顶点色：R 遮蔽、G 风摆、B 每张面片一个随机相位、A=1。
"""
import numpy as np
from paint import CELLS, ATLAS, BARK, BARK_W, BARK_H, BARK_PAD, MISC, seed_of

UP = np.array([0., 0., 1.])
TAU = 2 * np.pi
CAP = 7900          # 大树近景总面数上限（规格 8000）
BARKM, SAKURA, GREEN, MAPLE, GINKGO, PINE, FLOWER = (
    'M_Plants_Bark', 'M_Plants_Sakura', 'M_Plants_Green', 'M_Plants_Maple', 'M_Plants_Ginkgo', 'M_Plants_Pine', 'M_Plants_Flower')


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def sstep(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def polar(az, rho, z):
    a = np.radians(az)
    return np.array([rho * np.cos(a), rho * np.sin(a), z])


def fib(n):
    i = np.arange(n) + .5
    z = 1 - 2 * i / n
    t = i * 2.399963
    s = np.sqrt(1 - z * z)
    return np.c_[s * np.cos(t), s * np.sin(t), z]


class Mesh:
    def __init__(s):
        s.P, s.N, s.UV, s.C, s.T, s.M, s.n = [], [], [], [], [], [], 0

    def add(s, P, N, UV, C, T, mat):
        P = np.asarray(P, float).reshape(-1, 3)
        T = np.asarray(T, int).reshape(-1, 3)
        s.P.append(P); s.N.append(unit(np.asarray(N, float).reshape(-1, 3))); s.UV.append(np.asarray(UV, float).reshape(-1, 2))
        C = np.asarray(C, float).reshape(-1, 3)
        s.C.append(np.clip(C, 0, 1)); s.T.append(T + s.n); s.M += [mat] * len(T); s.n += len(P)

    def tris(s, mat=None):
        return len(s.M) if mat is None else sum(m == mat for m in s.M)

    def arrays(s):
        return dict(P=np.concatenate(s.P), N=np.concatenate(s.N), UV=np.concatenate(s.UV), C=np.concatenate(s.C),
                    T=np.concatenate(s.T), M=list(s.M))


def cell_uv(name, inset=2.):
    _, x, y, w, h = CELLS[name]
    return (x + inset) / ATLAS, 1 - (y + h - inset) / ATLAS, (x + w - inset) / ATLAS, 1 - (y + inset) / ATLAS


def catmull(ctrl, n):
    """过控制点的平滑曲线，按弧长均匀取 n 点。"""
    c = np.asarray(ctrl, float)
    c = np.vstack([2 * c[0] - c[1], c, 2 * c[-1] - c[-2]])
    out = []
    for i in range(1, len(c) - 2):
        t = np.linspace(0, 1, 24, endpoint=False)[:, None]
        a, b, d, e = c[i - 1], c[i], c[i + 1], c[i + 2]
        out.append(.5 * (2 * b + (d - a) * t + (2 * a - 5 * b + 4 * d - e) * t ** 2 + (3 * b - a - 3 * d + e) * t ** 3))
    out = np.vstack(out + [c[-2][None]])
    return resample(out, n)


def resample(P, n, bias=1.):
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    q = np.linspace(0, 1, n) ** bias * s[-1]
    return np.c_[tuple(np.interp(q, s, P[:, k]) for k in range(3))]


def hermite(a, b, ta, tb, n):
    t = np.linspace(0, 1, n)[:, None]
    return (2 * t ** 3 - 3 * t ** 2 + 1) * a + (t ** 3 - 2 * t ** 2 + t) * ta + (-2 * t ** 3 + 3 * t ** 2) * b + (t ** 3 - t ** 2) * tb


def wobble(P, amp, rng, cyc=1.6):
    """枝条的拗劲：两端不动，中间沿两个垂直方向扭。"""
    n = len(P)
    t = np.linspace(0, 1, n)
    env = np.sin(np.pi * t) ** .75
    d = unit(P[-1] - P[0])
    e1 = unit(np.cross(d, [.31, .17, 1.])); e2 = np.cross(d, e1)
    L = np.linalg.norm(P[-1] - P[0])
    w = [sum(rng.normal(0, 1) / (h ** .8) * np.sin(TAU * cyc * h * t + rng.uniform(0, TAU)) for h in (1, 2)) for _ in range(2)]
    return P + (env * w[0])[:, None] * e1 * amp * L * .62 + (env * w[1])[:, None] * e2 * amp * L * .62


def strip_v(strip, a):
    y, h = BARK[strip]
    top, bot = 1 - (y + BARK_PAD) / BARK_H, 1 - (y + h - BARK_PAD) / BARK_H
    return bot + (top - bot) * a


def tube(m, P, R, strip, sides, G, A, wraps=1, stretch=1.5, u0=0., tip=True, shape=None, base_axis=None, mat=BARKM, rnd=0., u_per_m=None, ground=False):
    """沿曲线扫出的枝干。G、A 是按位置求风摆和遮蔽的函数。base_axis=(点, 方向)：根部法线往母枝表面靠，接缝不显。"""
    P, R = np.asarray(P, float), np.asarray(R, float)
    n = len(P)
    T = unit(np.gradient(P, axis=0))
    if tip and unit(P[-1] - P[-2]) @ T[-2] < .5:          # 梢头打了个死弯：顺着前一节的方向收尖，免得尖锥翻过来
        P = np.vstack([P[:-1], P[-2] + T[-2] * np.linalg.norm(P[-1] - P[-2])])
        T = unit(np.gradient(P, axis=0))
    e = np.zeros((n, 3))
    ref = np.array([0., 1., 0.]) if abs(T[0][1]) < .8 else np.array([1., 0., 0.])
    e[0] = unit(np.cross(T[0], ref))
    for i in range(1, n):
        e[i] = unit(e[i - 1] - T[i] * (e[i - 1] @ T[i]))
    f = np.cross(T, e)
    ang = TAU * np.arange(sides) / sides
    RR = np.repeat(R[:, None], sides, 1)
    if shape is not None:
        RR = RR * shape(P, ang)
    ring = P[:, None] + RR[..., None] * (np.cos(ang)[None, :, None] * e[:, None] + np.sin(ang)[None, :, None] * f[:, None])
    if ground:
        ring[0, :, 2] = 0.
    dj = np.roll(ring, -1, 1) - np.roll(ring, 1, 1)
    di = np.gradient(ring, axis=0)
    N = np.cross(dj, di)
    flat = np.linalg.norm(N, axis=-1) < 1e-9
    N[flat] = np.broadcast_to(T[:, None], N.shape)[flat]
    N = unit(N)
    if base_axis is not None:
        q, d = base_axis
        for i, k in ((1, .85), (2, .35)):       # 0 是埋在芯里的尖
            v = ring[i] - q
            g = N[i]
            b = unit(g * (1 - k) + unit(v - (v @ d)[:, None] * d) * k)
            bad = ((b * g).sum(1) < .35) | ((b * N[0]).sum(1) < .1)
            N[i] = np.where(bad[:, None], unit(g * .75 + b * .25), b)      # 拧过头的少掺一点，别翻到背面
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    if u_per_m is None:
        rr = max(float(np.mean(R[:max(2, n // 2)])), .008)
        u_per_m = (BARK[strip][1] - 2 * BARK_PAD) / (TAU * rr / wraps) / BARK_W / stretch
    U = u0 + s * u_per_m
    per = sides // wraps
    cols = [(k * per + j, j / per) for k in range(wraps) for j in range(per + 1)]
    ci = np.array([c for c, _ in cols]) % sides
    cv = strip_v(strip, np.array([a for _, a in cols]))
    nc, last = len(cols), n - 1 if tip else n
    V = ring[:last][:, ci].reshape(-1, 3)
    NN = N[:last][:, ci].reshape(-1, 3)
    UV = np.stack([np.repeat(U[:last, None], nc, 1), np.repeat(cv[None], last, 0)], -1).reshape(-1, 2)
    t = []
    for i in range(last - 1):
        for k in range(wraps):
            for j in range(per):
                a = i * nc + k * (per + 1) + j
                t += [(a, a + 1, a + nc + 1), (a, a + nc + 1, a + nc)]
    if tip:
        b0 = len(V)
        mid = np.array([(cols[k * (per + 1) + j][1] + cols[k * (per + 1) + j + 1][1]) / 2 for k in range(wraps) for j in range(per)])
        idx = [(last - 1) * nc + k * (per + 1) + j for k in range(wraps) for j in range(per)]
        V = np.vstack([V, np.repeat(P[-1][None], len(idx), 0)])
        NN = np.vstack([NN, unit(NN[idx] + T[-1] * .8)])
        UV = np.vstack([UV, np.c_[np.full(len(idx), U[-1]), strip_v(strip, mid)]])
        t += [(a, a + 1, b0 + i) for i, a in enumerate(idx)]
    m.add(V, NN, UV, np.c_[A(V, NN), G(V), np.full(len(V), rnd)], t, mat)


OCT = np.array([(-.44, -1), (.44, -1), (1, -.44), (1, .44), (.44, 1), (-.44, 1), (-1, .44), (-1, -.44)], float)
QUAD = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)], float)


def card(m, c, n, up, w, h, cell, mat, nf, af, gf, dome=.16, kind='oct', rng=None, flip=None, rnd=0.):
    """一张叶簇面片：八角形微微鼓起（8 面）、四角形鼓起（4 面）或平片（2 面）。几何正面朝外。"""
    n = unit(n)
    up = up - n * (up @ n)
    up = unit(up) if np.linalg.norm(up) > .05 else unit(np.cross(n, [.7, .7, .1]))
    rt = np.cross(up, n)
    shp = OCT if kind == 'oct' else QUAD
    x, y = shp[:, 0:1] * w / 2, shp[:, 1:2] * h / 2
    d = dome * (w + h) / 2
    V = c + rt * x + up * y - n * d * .45
    q = shp.copy()
    if kind == 'flat':
        t = [(0, 1, 2), (0, 2, 3)]
        V = c + rt * x + up * y
    else:
        V = np.vstack([V, c + n * d * .55]); q = np.vstack([q, [[0, 0]]])
        k = len(shp)
        t = [(k, i, (i + 1) % k) for i in range(k)]
    N = nf(V, c)
    if (N.mean(0) @ n) < 0 and kind == 'flat':
        t = [(a, c_, b) for a, b, c_ in t]
    u0, v0, u1, v1 = cell_uv(cell)
    if flip if flip is not None else (rng is not None and rng.random() < .5):
        u0, u1 = u1, u0
    UV = np.c_[u0 + (u1 - u0) * (q[:, 0] * .5 + .5), v0 + (v1 - v0) * (q[:, 1] * .5 + .5)]
    rim = np.linalg.norm(q, axis=1) > .1
    m.add(V, N, UV, np.c_[af(V, N, c), np.clip(gf(V) + rim * .16, 0, 1), np.full(len(V), rnd)], t, mat)


def ribbon(m, P, side, w, cell, mat, nf, af, gf, u=(0., 1.), v=(0., 1.), rnd=0., gadd=0., flip=False, thick=0.):
    """沿曲线的长条面片（枝梢、柳条、花穗）。贴图 v=0 在 P[0]，v=1 在末端；w 可逐段给。"""
    P = np.asarray(P, float)
    n = len(P)
    T = unit(np.gradient(P, axis=0))
    S = np.asarray(side, float)
    S = np.broadcast_to(S, (n, 3))
    S = unit(S - T * np.sum(S * T, 1)[:, None])
    w = np.broadcast_to(np.asarray(w, float), (n,))
    V = np.empty((n * 2, 3))
    V[0::2], V[1::2] = P - S * w[:, None] / 2, P + S * w[:, None] / 2
    u0, v0, u1, v1 = cell_uv(cell)
    ua, ub = u0 + (u1 - u0) * u[0], u0 + (u1 - u0) * u[1]
    if flip:
        ua, ub = ub, ua
    t = np.linspace(v[0], v[1], n)
    UV = np.empty((n * 2, 2))
    UV[0::2], UV[1::2] = np.c_[np.full(n, ua), v0 + (v1 - v0) * t], np.c_[np.full(n, ub), v0 + (v1 - v0) * t]
    N = nf(V, None)
    tr = []
    g = np.cross(S, T)
    fwd = np.sum(g * N[0::2], 1).mean() >= 0
    for i in range(n - 1):
        a = 2 * i
        q = [(a, a + 1, a + 3), (a, a + 3, a + 2)]
        tr += q if fwd else [(x, z, y) for x, y, z in q]
    gg = np.clip(gf(V) + np.repeat(np.linspace(0, 1, n), 2) * gadd, 0, 1)
    m.add(V, N, UV, np.c_[af(V, N, None), gg, np.full(len(V), rnd)], tr, mat)


# ------------------------------------------------------------------ 树冠场：法线、遮蔽、风摆
class Crown:
    def __init__(s, c, r, H, zf, sq=1., lo=.7, bias=.28, whole=.45, flat=.5, stiff=1., center=None, tr=.66, puff=.5):
        s.puff = puff
        s.c, s.r, s.H, s.zf, s.sq, s.lo, s.bias, s.whole, s.flat, s.stiff, s.tr = np.asarray(c, float), np.asarray(r, float), H, zf, sq, lo, bias, whole, flat, stiff, tr
        w = s.r[:, None] ** 2
        s.C = (s.c * w).sum(0) / w.sum() - UP * .12 * H if center is None else np.asarray(center, float)
        s.rho = max(np.hypot(s.c[:, 0], s.c[:, 1]) + s.r)
        s.dirs = fib(28)

    def near(s, p):
        d = np.linalg.norm(p - s.c, axis=1) / s.r
        return int(np.argmin(d))

    def normal(s, k):
        cc = s.c[k] - UP * s.r[k] * .28
        def f(V, pc):
            q = V if pc is None else V + (pc - V) * s.flat
            a = q - cc
            a[:, 2] /= s.sq ** 1.3
            return unit(unit(a) + s.whole * unit(q - s.C) + s.bias * UP)
        return f

    def normals(s, k, V, q):
        """k: 每点所属团块；q: 所属花球的球心。法线主要看花球在团块上的位置，再带一点花球自己的鼓。"""
        P = V + (q - V) * s.flat
        a = P - (s.c[k] - UP * (s.r[k] * .22)[:, None])
        a[:, 2] /= s.sq ** 1.3
        return unit(unit(a) + s.whole * unit(P - s.C) + s.bias * UP + s.puff * (V - q))

    def open(s, P, N):
        """按团块当软球算开阔度：每挡一团透过三分之一。"""
        w = np.clip(N @ s.dirs.T, 0, 1) + .12
        T = np.ones((len(P), len(s.dirs)))
        for c, r in zip(s.c, s.r):
            b = c - P
            tca = b @ s.dirs.T
            d = np.sqrt(np.maximum((b * b).sum(1)[:, None] - tca ** 2, 0))
            blk = (1 - sstep(r * .45, r * 1.02, d)) * sstep(0, r * .7, tca)
            T *= 1 - s.tr * blk
        return (w * T).sum(1) / w.sum(1)

    def ao(s, V, N, pc=None):
        q = V if pc is None else np.repeat(np.asarray(pc)[None], len(V), 0) * .6 + V * .4
        return s.lo + (1 - s.lo) * np.clip(s.open(q, N) * 1.25 - .08, 0, 1)

    def bare(s, P, D):
        """从 P 往 D 看出去有没有花挡着：1 全空，0 挡死。"""
        T = np.ones(len(P))
        for c, r in zip(s.c, s.r):
            b = c - P
            t, d2 = (b * D).sum(1), (b * b).sum(1)
            T *= 1 - (1 - sstep(r * .70, r * .98, np.sqrt(np.maximum(d2 - t ** 2, 0)))) * ((t > 0) | (d2 < (.9 * r) ** 2))
        return T

    def bark_ao(s, V, N):
        g = sstep(0, .35, V[:, 2])
        return np.clip((.74 + .26 * s.open(V, N) * 1.2) * (.86 + .14 * g), .66, 1)

    def sway(s, V):
        h = np.hypot(V[:, 0], V[:, 1]) / s.rho
        z = np.clip((V[:, 2] - s.zf) / max(s.H - s.zf, .1), 0, 1)
        return np.clip((.52 * h ** 1.25 + .34 * z ** 1.1) * sstep(s.zf * .55, s.zf * 1.45, V[:, 2] + h * s.zf * .55), 0, .84) * s.stiff


# ------------------------------------------------------------------ 枝干骨架
class Bones:
    """枝条拓扑。每条枝记住从母枝哪里分出；粗细按管道模型：越靠根承担的枝越多越粗。"""

    def __init__(s, trunk, r, own=2.2):
        s.b = [dict(P=np.asarray(trunk, float), lvl=0, par=-1, at=0., own=own, kids=[])]
        s.r = r

    def grow(s, target, rng, end=None, levels=(0,), lo=.35, hi=.97, up=.25, wob=.045, n=9, own=None, pen=.45, turn=.7, lvl=None, start=.95, cyc=1.6):
        best = None
        for i, b in enumerate(s.b):
            if b['lvl'] not in levels:
                continue
            P = b['P']
            T = unit(np.gradient(P, axis=0))
            for k in range(len(P)):
                f = k / (len(P) - 1)
                if not lo <= f <= hi:
                    continue
                v = target - P[k]
                L = np.linalg.norm(v)
                # 已经分过枝的位置让一让，免得一处冒出一把
                crowd = sum(np.exp(-((f - s.b[c]['at']) / .07) ** 2) for c in b['kids'])
                cost = L * (1 + turn * (1 - T[k] @ v / max(L, 1e-6))) + pen * b['lvl'] + .22 * crowd + 1.6 * max(0., P[k][2] - target[2] - .15 * L)
                if best is None or cost < best[0]:
                    best = (cost, i, k, T[k], v / max(L, 1e-6), L)
        _, i, k, t, d, L = best
        b = s.b[i]
        q = b['P'][k]
        ta = unit(t * .60 + d * .80 + UP * up) * L * start
        tb = unit(d if end is None else end) * L * .85
        P = wobble(hermite(q, target, ta, tb, n), wob, rng, cyc)
        nb = dict(P=P, lvl=b['lvl'] + 1 if lvl is None else lvl, par=i, at=k / (len(b['P']) - 1), own=L * .55 if own is None else own, kids=[])
        s.b.append(nb)
        b['kids'].append(len(s.b) - 1)
        return len(s.b) - 1

    def solve(s, tip=.007, pw=.5):
        def load(i):
            b = s.b[i]
            b['load'] = b['own'] + sum(load(c) for c in b['kids'])
            return b['load']
        tot = load(0)
        for i, b in enumerate(s.b):
            n = len(b['P'])
            f = np.linspace(0, 1, n)
            L = b['own'] * (1 - f) + sum(np.where(f <= s.b[c]['at'] + .5 / (n - 1), s.b[c]['load'], 0.) for c in b['kids'])
            R = s.r * (np.maximum(L, 1e-4) / tot) ** pw
            K = np.array([.2, .6, .2])
            for _ in range(2):
                R = np.convolve(np.r_[R[0], R, R[-1]], K, 'valid')
            b['R'] = np.maximum(np.minimum(np.minimum.accumulate(R), R[0] * np.interp(f, [0, .62, .86, 1], [1, .84, .46, .10])), tip)
        for b in s.b[1:]:
            pr = s.b[b['par']]
            rp = np.interp(b['at'], np.linspace(0, 1, len(pr['R'])), pr['R'])
            if b['R'][0] > rp * .82:
                b['R'] = np.maximum(b['R'] * (rp * .82 / b['R'][0]), tip)

    def mesh(s, m, strip, crown, rng, sides=lambda r: 12 if r > .15 else 9 if r > .095 else 7 if r > .055 else 5 if r > .026 else 4,
             flare=None, step=1., wraps=2, skip=(), G=None):
        G = G or crown.sway
        for i, b in enumerate(s.b):
            if b['lvl'] in skip:
                continue
            P, R = b['P'], b['R']
            if b['par'] < 0:
                shape = flare
                sd = sides(R[0])
                w = wraps if sd % wraps == 0 else 1
                tube(m, P, R, strip, sd, G, crown.bark_ao, wraps=w, stretch=1.25, u0=rng.random(), shape=shape, ground=True)
                continue
            pr = s.b[b['par']]
            k = int(round(b['at'] * (len(pr['P']) - 1)))
            rp, q = pr['R'][k], pr['P'][k]
            d = unit(np.gradient(pr['P'], axis=0))[k]
            dist = np.linalg.norm(P - q, axis=1)
            L = dist[-1]
            # 根部从母枝芯里的一个尖开始，再接加粗的那圈：两根枝夹角小的时候也没有口子露在外面、看穿到后面
            core, cut = np.interp([rp * .15, rp * .55], dist, np.linspace(0, 1, len(P)))
            tt = np.r_[core, np.linspace(cut, 1, max(3, int(round(len(P) * step)) - 1))]
            f0 = np.linspace(0, 1, len(P))
            P2 = np.c_[tuple(np.interp(tt, f0, P[:, c]) for c in range(3))]
            R2 = np.interp(tt, f0, R)
            s_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P2, axis=0), axis=1))]
            R2 = R2 * (1 + .50 * np.exp(-(s_ - s_[1]) / max(R2[1] * 1.6, .02)))
            R2[0] = min(rp, R2[1]) * .15
            sd = sides(R[0])
            tube(m, P2, R2, strip, sd, G, crown.bark_ao, stretch=1.3 + 1.5 * (1 - min(1, R[0] / .1)), u0=rng.random(), base_axis=(q, d))


def root_flare(rng, r, n=5, amp=1.0, fall=.26, ridge=.05):
    """树根外张：几道板根错落往外撑，往上收成微微起伏的树身。"""
    a0 = np.sort(rng.uniform(0, TAU / n, n) * .55 + TAU * np.arange(n) / n)
    am = rng.uniform(.65, 1.15, n)
    p1, p2 = rng.uniform(0, TAU, 2)
    def f(P, ang):
        z = np.maximum(P[:, 2:3], 0)
        d = (ang[None, :, None] - a0[None, None] + np.pi) % TAU - np.pi
        lob = (am * np.exp(-(d / .36) ** 2)).sum(-1)
        k = np.exp(-z / fall)
        return 1 + amp * k * (.34 + .66 * lob) + ridge * np.cos(3 * ang + p1 + z * 1.7) * (1 - k) + ridge * .6 * np.cos(2 * ang + p2 - z * 1.1)
    return f


# ------------------------------------------------------------------ 树冠面片
def clump_dirs(rng, n, bottom=.55):
    """团块表面的方向：均匀铺开，朝下的稀一点，好从底下看见枝条。"""
    d = fib(n)
    a, b = rng.uniform(0, TAU), rng.normal(0, .25)
    ca, sa, cb, sb = np.cos(a), np.sin(a), np.cos(b), np.sin(b)
    d = d @ np.array([[ca, sa, 0], [-sa, ca, 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, cb, sb], [0, -sb, cb]])
    keep = (d[:, 2] > -.45) | (rng.random(n) < bottom)
    return d[keep]


class Cards:
    """平的四角面片先攒着，最后一次算完位置、法线、遮蔽和风摆。"""

    def __init__(s):
        s.v = []

    def put(s, c, n, u, w, h, cell, k, q, rnd, lo=-1., flip=False, fold=0.):
        """fold: 沿 0-2 对角线折起的高度（占边长）。折过的片从哪边看都不会整张压成一条线，面数不变。"""
        s.v.append((c, n, u, w, h, k, q, rnd, lo, cell, flip, fold))

    def mesh(s, m, crown, mat, rigid=False):
        """rigid: 整张片子只用一个法线（取在花球位置上）。"""
        if not s.v:
            return
        col = list(zip(*s.v))
        c, n, u, q = (np.array(col[i], float) for i in (0, 1, 2, 6))
        w, h, rnd, lo = (np.array(col[i], float) for i in (3, 4, 7, 8))
        k = np.array(col[5]); fl = np.array(col[10])
        n = unit(n)
        u = u - n * (u * n).sum(1)[:, None]
        bad = np.linalg.norm(u, axis=1) < .06
        u[bad] = np.cross(n[bad], [.7, .7, .1])
        u = unit(u); r = np.cross(u, n)
        V = c[:, None] + r[:, None] * (QUAD[:, 0] * w[:, None] / 2)[..., None] + u[:, None] * (QUAD[:, 1] * h[:, None] / 2)[..., None]
        V = V + n[:, None] * (np.array([1, -1, 1, -1]) * (np.array(col[11], float) * np.minimum(w, h))[:, None])[..., None]
        K = len(c)
        kk, qq = np.repeat(k, 4), np.repeat(q, 4, 0)
        P = V.reshape(-1, 3)
        N = crown.normals(kk, qq if rigid else P, qq)
        rect = np.array([cell_uv(x) for x in col[9]])
        fx = QUAD[:, 0] * .5 + .5
        fx = np.where(fl[:, None], 1 - fx, fx)
        U = rect[:, 0:1] + (rect[:, 2:3] - rect[:, 0:1]) * fx
        W = rect[:, 1:2] + (rect[:, 3:4] - rect[:, 1:2]) * (QUAD[:, 1] * .5 + .5)
        A = crown.lo + (1 - crown.lo) * np.clip(crown.open(P * .35 + qq * .65, N) * 1.25 - .08, 0, 1)
        lo4 = np.repeat(lo, 4)
        A = np.where(lo4 >= 0, lo4, A)
        G = np.clip(crown.sway(P) + .12, 0, 1)
        back = (N.reshape(K, 4, 3).mean(1) * n).sum(1) < 0
        t = np.where(back[:, None], np.array([0, 2, 1, 0, 3, 2]), np.array([0, 1, 2, 0, 2, 3])) + np.arange(K)[:, None] * 4
        m.add(P, N, np.c_[U.ravel(), W.ravel()], np.c_[A, G, np.repeat(rnd, 4)], t, mat)


def limb_shade(bones, size, side, down, r0=.03, end=.80):
    """粗枝正下方留的空档：(采样点, 水平半径, 往下多深)。花球不挡在这里，仰头看枝条才是一路连着的，不会像被锯断。"""
    P, R = [], []
    for b in bones.b[1:]:
        x = np.linspace(0, end, 24) * (len(b['P']) - 1)
        r = np.interp(x, np.arange(len(b['R'])), b['R'])
        q = np.c_[tuple(np.interp(x, np.arange(len(b['P'])), b['P'][:, k]) for k in range(3))]
        P.append(q[r > r0]); R.append(r[r > r0])
    return np.vstack(P), np.concatenate(R) + size * side, size * down


def puff_sites(seed, crown, gap, bottom, bury, shell, shade=None):
    """花球的位置：各团块表面均匀铺，埋进别的团块的、和邻团挤在一起的、挡在粗枝正下方的去掉。"""
    rng = np.random.default_rng(seed)
    S3 = np.array([1, 1, crown.sq])
    out, pts = [], np.zeros((0, 3))
    for k in range(len(crown.r)):
        c, r = crown.c[k], crown.r[k]
        n = max(5, int(round(13.5 * (r / gap) ** 2 * (1 if crown.sq > .8 else .5 + .55 * crown.sq))))
        new = []
        for d in clump_dirs(rng, n, bottom):
            p = c + d * S3 * r * rng.uniform(*shell)
            o = np.linalg.norm((p - crown.c) / S3, axis=1) / crown.r
            o[k] = 9
            if o.min() < bury or (len(pts) and np.min(np.linalg.norm(pts - p, axis=1)) < gap * .52):
                continue
            if shade is not None:
                v = shade[0] - p
                if np.any((np.hypot(v[:, 0], v[:, 1]) < shade[1]) & (v[:, 2] > -.12) & (v[:, 2] < shade[2])):
                    continue
            new.append(p); out.append((k, p, d))
        if new:
            pts = np.vstack([pts, np.array(new)])
    return out


def foliage(m, crown, mat, rng, pick, size, budget, bottom=.6, tilt=.32, bury=.66, shell=(.76, .90), inner=2, inner_size=.90, up=.55, aspect=1., spread=.12, cap=1.12, roll=.45, inner_r=.55, inner_lo=.97, shade=None):
    """树冠：团块表面铺满半米大的花球，每个花球三张片子像三脚架一样围着朝外的轴，共用一个球心法线。
    轮廓由花瓣的裁切边决定；明暗交界顺着花球走。budget 是叶片总面数，自动反推疏密。"""
    seed = int(rng.integers(1 << 30))
    per = 3
    big = [k for k in range(len(crown.r)) if crown.r[k] > inner_r]
    want = (budget - 2 * inner * len(big)) / 2 / per
    lo_, hi_ = size * .35, size * 2.5
    for _ in range(9):
        gap = (lo_ * hi_) ** .5
        if len(puff_sites(seed, crown, gap, bottom, bury, shell, shade)) > want:
            lo_ = gap
        else:
            hi_ = gap
    sites = puff_sites(seed, crown, hi_, bottom, bury, shell, shade)
    S3 = np.array([1, 1, crown.sq])
    P = np.array([p for _, p, _ in sites]); D = np.array([d for _, _, d in sites])
    ND = unit(D / S3) if crown.sq < .8 else D
    op = crown.open(P, ND)
    tint = rng.normal(0, .10, len(crown.r))          # 团和团之间略有深浅
    cards = Cards()
    for (k, p, d), nd, o in zip(sites, ND, op):
        cell = lambda: pick(rng, 'out', d[2], o + tint[k])
        ph, rnd = rng.uniform(0, np.pi), rng.random()
        e1 = unit(np.cross(nd, [.31, .17, 1.] if abs(nd[2]) < .9 else [1., .2, 0])); e2 = np.cross(nd, e1)
        q = p - nd * size * .10
        def turn(u, n_, a):
            u = u - n_ * (u @ n_)
            if np.linalg.norm(u) < .08:
                u = np.cross(n_, e1)
            u = unit(u)
            return u * np.cos(a) + np.cross(n_, u) * np.sin(a)
        for j in range(3):          # 和朝外的轴夹 40 度：正面看三张都摊着，要偏开 50 度才会有一张侧立，那时它已经被邻球挡住
            t = np.cos(ph + j * TAU / 3) * e1 + np.sin(ph + j * TAU / 3) * e2
            n_ = unit(nd * .76 + t * .65 + rng.normal(0, tilt * .4, 3))
            s = size * cap * rng.uniform(.90, 1.10)
            cards.put(p + (nd * rng.uniform(-.02, .10) + t * rng.normal(0, spread)) * size, n_, turn(UP * up + nd * (1 - up), n_, rng.normal(0, roll)), s, s * aspect, cell(), k, q, rnd, flip=rng.random() < .5, fold=.12 * rng.choice([-1, 1]))
    for k in big:
        for j in range(inner):
            a = np.pi * j / max(inner, 1) + k * 1.3
            d = np.array([np.cos(a), np.sin(a), .35])
            s = crown.r[k] * inner_size
            cards.put(crown.c[k] + UP * crown.r[k] * .22 * crown.sq, d, UP + rng.normal(0, .2, 3), s, s * max(crown.sq, .55), pick(rng, 'in', 0, .2), k, crown.c[k] - UP * crown.r[k] * .3, rng.random(), lo=crown.lo if inner_lo is None else inner_lo)
    cards.mesh(m, crown, mat)


FARMAT = {'M_Plants_Green': 'M_Plants_GreenFar', 'M_Plants_Pine': 'M_Plants_PineFar', 'M_Plants_Ginkgo': 'M_Plants_GinkgoFar'}      # 远景叶丛都在图集 a，明暗色和近景一样
FARFN, FITS = {}, {}
# 简模的摆法 (种子, 参数)：pick_far.py 逐个试出来的，40 米处远近切换时跳得最小的一组。改了近景模型要重挑
FARPICK = {'sakura_a': (8, {}), 'sakura_b': (9, {}), 'sakura_c': (1, {}), 'sakura_big': (1, {}), 'sakura_young': (1, {}), 'tree_green_a': (2, {}), 'tree_green_b': (3, {}),
           'ginkgo': (7, {}), 'maple': (0, {}), 'pine': (7, {}), 'willow': (5, {}), 'bamboo': (13, {})}


def far_pick(name, build):
    FARFN[name] = build
    return build(FARPICK[name][0], **FARPICK[name][1])


def far_tree(name, crown, bones, strip, mat, pick, size, aspect, roll=.3, **bk):
    """近景建好以后顺手登记简模的建法，按 FARPICK 里挑好的摆法建一份。"""
    def build(seed, mul=1., roll=roll):
        f = Mesh()
        far_bones(f, bones, strip, crown, **bk)
        far_foliage(f, crown, FARMAT.get(mat, mat), np.random.default_rng(seed_of(name + '_far') + seed), pick, 298 - f.tris(), size * mul, aspect, roll)
        return f
    return far_pick(name, build)


def far_foliage(m, crown, mat, rng, pick, budget, size=2.25, aspect=1., roll=.3, drop=.45, out=.35, axw=.76):
    """远看简模：每个团块几对交叉的大面片。一对面片都朝团外斜着，交线指向团外，从哪边看都不是一道竖线。
    一对共用一个法线，明暗交界落在花团的边上，不会在大片子中间拉一道斜线；取色规则和近景同一套。"""
    c, r, S3 = crown.c, crown.r, np.array([1, 1, crown.sq])
    keep = [k for k in range(len(r)) if r[k] >= drop * r.max()]
    w, n = r[keep] ** 2, budget // 4
    cnt = np.maximum(1, np.floor(n * w / w.sum())).astype(int)
    while cnt.sum() > n:
        cnt[np.argmax(cnt)] -= 1
    for i in np.argsort(-w)[:n - cnt.sum()]:
        cnt[i] += 1
    cards = Cards()
    for k, q in zip(keep, cnt):
        o = unit(c[k] - crown.C)
        D = o[None]
        if q > 1:                   # 朝外的半边均匀分几个方向
            D = clump_dirs(rng, 2 * q + 2, 1.)
            D = D[np.argsort(-(D @ o))[:q]]
        for d in D:
            p, sh, nd = c[k] + d * S3 * r[k] * (out if q > 1 else .05), c[k] + d * S3 * r[k] * .85, unit(d / S3)
            s, rnd, cell = r[k] * size * rng.uniform(.95, 1.08) * (1.12 if q == 1 else 1), rng.random(), pick(rng, 'far', d[2], crown.open(sh[None], nd[None])[0])
            e1 = unit(np.cross(nd, [.31, .17, 1.] if abs(nd[2]) < .9 else [1., .2, 0])); e2 = np.cross(nd, e1); ph = rng.uniform(0, np.pi)
            for j in range(2):
                t = np.cos(ph + j * np.pi) * e1 + np.sin(ph + j * np.pi) * e2
                cards.put(p + t * r[k] * .10, nd * axw + t * (1 - axw ** 2) ** .5, UP * .8 + nd * .2 + rng.normal(0, roll, 3), s, s * aspect, cell, k, sh, rnd, flip=rng.random() < .5)
    cards.mesh(m, crown, mat, rigid=True)


def far_bones(m, bones, strip, crown, trunk_n=4, limbs=4, G=None, join=False):
    """简模的枝干。join: 主干走到最高的那根大枝就顺着它拐出去，花团缝里不会露出一根尖刺，也没有断口。"""
    G = G or crown.sway
    P, R = bones.b[0]['P'], bones.b[0]['R']
    big = sorted(range(1, len(bones.b)), key=lambda i: -bones.b[i]['load'])[:limbs]
    if join:
        top = max((i for i in big if bones.b[i]['par'] == 0), key=lambda i: bones.b[i]['at'])
        c = bones.b[top]
        k = int(round(c['at'] * (len(P) - 1)))
        P, R = np.vstack([P[:k + 1], c['P'][2:]]), np.r_[R[:k + 1], np.minimum(c['R'][2:] * 1.1, R[k])]
        big.remove(top)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    R = np.interp(np.linspace(0, s[-1], trunk_n + 1), s, R)
    R[0] *= 1.45
    tube(m, resample(P, trunk_n + 1), R, strip, 5, G, crown.bark_ao, stretch=1.25, ground=True)
    for i in big:
        c = bones.b[i]
        tube(m, resample(c['P'], 3), np.interp([0, .5, 1], np.linspace(0, 1, len(c['R'])), c['R']) * 1.1, strip, 3, G, crown.bark_ao, stretch=1.6)


def twigs(m, crown, bones, strip, rng, per, reach=(.75, 1.05), r0=.013, sprig=None, sprig_mat=None, rim=.0, sprig_len=1.0, sprig_w=.5, small=.62, sprig_p=.5, segs=3, droop=.0, ends=None):
    """团块里散开的细枝：从枝头往团面伸，花间露得出来；一部分枝头接一条画好的枝梢，让轮廓细碎。"""
    cards = Cards()
    for k in range(len(crown.r)):
        c, r = crown.c[k], crown.r[k]
        # 从最靠近团心的枝头出发
        src, tan = c, UP
        if ends is not None:
            src, tan = ends[k]
        n = per if r > small else max(2, per // 2)
        off = rng.uniform(0, TAU)
        outw = unit(np.array([c[0], c[1], 0.]) + 1e-6)
        for j in range(n):
            a = off + j * 2.39996
            d = unit(np.array([np.cos(a), np.sin(a), rng.uniform(-.45, .75)]) + outw * .55 + tan * .25)
            d = unit(d + tan * max(0., .45 - d @ tan) * 1.2)
            e = c + d * r * rng.uniform(*reach) * np.array([1, 1, crown.sq])
            v = e - src
            L = np.linalg.norm(v)
            P = wobble(hermite(src, e, unit(tan * 1.1 + unit(v)) * L, unit(v - UP * (.25 + droop)) * L * .8, 8), .03, rng)
            P = resample(P, segs + 1)
            tube(m, P, np.linspace(r0 * rng.uniform(.9, 1.25), r0 * .45, segs + 1), strip, 3, crown.sway, crown.bark_ao, stretch=2.8, u0=rng.random())
            if sprig and rng.random() < sprig_p and (d @ outw > -.2 or d[2] > .2):
                T = unit(P[-1] - P[-2])
                l = sprig_len * rng.uniform(.85, 1.15)
                s0 = unit(np.cross(T, UP if abs(T[2]) < .9 else np.array([1., 0, 0])))
                cards.put(P[-1] + T * l * .18, s0 * rng.choice([-1, 1]) + np.cross(s0, T) * rng.uniform(.6, 1.4), T, sprig_w * l / sprig_len, l, sprig[rng.integers(len(sprig))], k, c, rng.random(), flip=rng.random() < .5, fold=.20)
    cards.mesh(m, crown, sprig_mat)


# ------------------------------------------------------------------ 樱花
SKA, SKB, SKC = tuple(f'sk_a{i}' for i in range(1, 7)), tuple(f'sk_b{i}' for i in range(1, 5)), tuple(f'sk_c{i}' for i in range(1, 5))


def pick_sakura(shift=0.):
    """上面近白、下面和团缝里深粉；shift 让三种树深浅错开。远景用同一套规则取拼好的大花团。"""
    def f(rng, layer, z, op):
        if layer == 'in':
            return SKC[rng.integers(len(SKC))]
        t = .62 * z + 1.05 * (op - .60) + rng.normal(0, .13) + shift
        i = 0 if t > .04 else 1 if t > -.38 else 2
        return f'sk_f{i + 1}' if layer == 'far' else (SKA, SKB, SKC)[i][rng.integers((6, 4, 4)[i])]
    return f


def umbrella(rng, rings, sats=(0, 0, 0, 0), jit=.07, lean=(0, 0), lean_z=2., zjit=.055):
    """伞形树冠的团块：rings=[(个数, 半径处, 高, 团半径, 起始角)]，sats 同，挂在外沿下缘。"""
    c, r, kind = [], [], []
    for i, (n, rho, z, rr, a0) in enumerate(list(rings) + [tuple(sats) + (17.,)] if sats[0] else rings):
        for k in range(n):
            a = a0 + 360 * k / n + rng.normal(0, 360 / max(n, 3) * .11)
            p = polar(a, rho * (1 + rng.normal(0, jit)), z + rng.normal(0, zjit * z if n > 1 else 0))
            c.append(p + np.array([lean[0], lean[1], 0]) * np.clip((z - lean_z) / 4, 0, 1))
            r.append(rr * (1 + rng.normal(0, jit)))
            kind.append(i)
    return np.array(c), np.array(r), np.array(kind)


def tree(name, H, D, trunk, tr, rings, sats, mat, strip, pick, size, limb_ring=0, limb_n=4, seed=0, lo=.7, budget=4600, inner=2, bottom=.6, sq=1., sprig=None,
         tw=2, wob=.045, flare=1., fork=(.62, .95), bias=.28, whole=.45, flat=.72, puff=.55, sprig_len=1.05, sprig_w=.52, sprig_p=.5, end_up=(-.05, .4, 1.), far_size=2.25, step=1., bits=0, bitcells=None, tilt=.32,
         roll=.45, lean=(0, 0), jit=.07, shell=(.76, .90), trunk_rings=13, limb_up=.45, bury=.66, own=2.2, droop=0., stiff=1., tw_r=.010, pw=.5, limb_start=.95, sub_levels=(1,), trs=.66, ridge=.05, aspect=1., cyc=.9, wraps=2,
         far_aspect=None, inner_size=.90, reach=(.55, .84), up=.55, limb_n1=11, limb_n2=8, segs=3, zjit=.055, clear=(.70, 2.2)):
    """一棵树：团块 → 骨架 → 枝干网格 → 细枝 → 叶簇 → 远看简模。最后微调到规定的高和冠径。"""
    rng = np.random.default_rng(seed_of(name) + seed)
    c, r, kind = umbrella(rng, rings, sats, jit, lean, zjit=zjit)
    T = catmull(trunk, trunk_rings)
    zf = T[int(fork[0] * (trunk_rings - 1))][2]
    crown = Crown(c, r, H, zf, sq=sq, lo=lo, bias=bias, whole=whole, flat=flat, stiff=stiff, tr=trs, puff=puff)
    bones = Bones(T, tr, own=own)
    ends = [None] * len(r)
    order = np.where(kind == limb_ring)[0]
    first = order[np.round(np.linspace(0, len(order), limb_n, endpoint=False)).astype(int)] if limb_n < len(order) else order
    rest = [i for i in range(len(r)) if i not in set(first)]
    rest.sort(key=lambda i: (-r[i], i))
    def go(i, levels, lo_, hi_, up_, n, lv=None, st=.95, wb=wob):
        o = unit(np.array([c[i][0], c[i][1], 0.]))
        z = (c[i][2] - c[:, 2].min()) / max(np.ptp(c[:, 2]), .1)
        e = o * (1 - .8 * z) + UP * np.interp(z, [0, .5, 1], end_up)
        j = bones.grow(c[i] - UP * r[i] * .18 * sq, rng, end=e, levels=levels, lo=lo_, hi=hi_, up=up_, wob=wb, n=n, lvl=lv, start=st, cyc=cyc)
        P = bones.b[j]['P']
        ends[i] = (P[-1], unit(P[-1] - P[-2]))
    for i in first:
        go(i, (0,), fork[0], fork[1], limb_up, limb_n1, 1, limb_start)
    for i in rest:
        go(i, (0, 1) + ((2,) if 2 in sub_levels else ()), .30, .90, .22, limb_n2, wb=wob * .6)
    bones.solve(pw=pw)
    m = Mesh()
    fl = root_flare(rng, tr, amp=flare, fall=.20 + tr * .35, ridge=ridge)
    bones.mesh(m, strip, crown, rng, flare=fl, step=step, wraps=wraps)
    twigs(m, crown, bones, strip, rng, tw, sprig=sprig, sprig_mat=mat, sprig_len=sprig_len, sprig_w=sprig_w, sprig_p=sprig_p, ends=ends, droop=droop, r0=tw_r, reach=reach, segs=segs)
    if bits:        # 贴着枝条开的小簇：先补从外面看得见的粗枝，免得花团缝里露出一截光杆
        P, R, o = [], [], []
        for b in bones.b[1:]:
            x = np.linspace(.42, .94, 16) * (len(b['P']) - 1)
            P.append(np.c_[tuple(np.interp(x, np.arange(len(b['P'])), b['P'][:, k]) for k in range(3))]); R.append(np.interp(x, np.arange(len(b['R'])), b['R']))
        P, R = np.vstack(P), np.concatenate(R)
        o = unit(P * [1, 1, 0] + 1e-6); sd = np.cross(UP, o)
        e = np.mean([crown.bare(P, unit(o + sd * a + UP * z)) for a, z in ((0, 0), (.7, 0), (-.7, 0), (.35, .3), (-.35, .3))], 0)
        score = (e + .06) * np.sqrt(R) * rng.uniform(.8, 1.2, len(P))
        cd, w0 = Cards(), bitcells[1]
        for _ in range(bits):
            i = int(np.argmax(score))
            score *= 1 - .92 * np.exp(-((np.linalg.norm(P - P[i], axis=1) / (w0 * 1.05)) ** 2))
            s = w0 * rng.uniform(.88, 1.18)
            q = P[i] + unit(o[i] * .7 + UP * .45 + rng.normal(0, .45, 3)) * (R[i] + s * .20)
            a0, rnd = rng.uniform(0, np.pi), rng.random()
            ax = unit(o[i] * .8 - UP * .5); e1 = unit(np.cross(ax, [.31, .17, 1.])); e2 = np.cross(ax, e1)      # 朝外朝下，人站在树下看得到正面
            for j in range(3):
                a = a0 + j * TAU / 3
                cd.put(q, ax * .76 + (e1 * np.cos(a) + e2 * np.sin(a)) * .65, UP + rng.normal(0, .3, 3), s, s, bitcells[0][rng.integers(len(bitcells[0]))], crown.near(P[i]), P[i], rnd, flip=rng.random() < .5, fold=.15)
        cd.mesh(m, crown, mat)
    foliage(m, crown, mat, rng, pick, size, min(budget - m.tris(mat), CAP - m.tris()), inner=inner, bottom=bottom, tilt=tilt, roll=roll, shell=shell, bury=bury, aspect=aspect, inner_size=inner_size, up=up,
            shade=limb_shade(bones, size, *clear) if clear else None)
    return fit(m, far_tree(name, crown, bones, strip, mat, pick, far_size, aspect if far_aspect is None else far_aspect, trunk_n=5, join=True), H, D, name)


def fit(m, f, H, D, name, depth=None):
    """整体缩放到规定高度和冠径（两者都只许小改）。"""
    P = np.concatenate(m.P)
    sz = np.ptp(P, 0)
    k = np.array([D / ((sz[0] + sz[1]) / 2 if depth is None else sz[0]), 0, H / P[:, 2].max()])
    k[1] = k[0] if depth is None else depth / sz[1]
    if max(abs(k - 1)) > .14:
        print(f'  [fit] {name}: 缩放 {k.round(3)} 偏大，团块布局要调')
    off = np.zeros(3)
    if depth is not None:
        mid = (P.max(0) + P.min(0)) / 2; off = np.array([mid[0], mid[1], 0])
    FITS[name] = (off, k)
    for q in (m, f):
        if q is not None:
            q.P = [(p - off) * k for p in q.P]
            q.P = [np.c_[p[:, :2], np.maximum(p[:, 2], 0)] for p in q.P]      # 叶尖、桩脚不许扎进地里
    return m, f


SK = dict(mat=SAKURA, strip='sakura', size=.54, budget=4850, sprig=('sk_s1', 'sk_s2'), bits=40, bitcells=(SKA + SKB, .36), lo=.91, bias=.40, sprig_len=.80, sprig_w=.40, reach=(.50, .76))


def sakura_a():
    return tree('sakura_a', 7., 6.8, [(0, 0, 0), (.03, .02, .5), (.16, -.02, 1.15), (.20, .04, 1.85), (.08, .10, 2.7), (.02, .06, 3.7), (.10, .0, 4.8)], .235,
                [(8, 2.42, 3.70, .90, 10), (7, 1.98, 4.84, .96, 34), (4, 1.00, 5.72, .98, 70)], (7, 2.80, 2.98, .47), limb_n=4, seed=2, zjit=.04, pick=pick_sakura(.06), **SK)


def sakura_b():
    return tree('sakura_b', 6.2, 6.8, [(0, 0, 0), (-.05, .0, .4), (-.20, .03, .95), (-.32, .0, 1.5), (-.30, -.05, 2.3), (-.12, -.05, 3.2), (.0, .0, 4.1)], .255,
                [(8, 2.36, 3.25, .84, 32), (7, 1.74, 4.42, .88, 0), (3, .74, 5.32, .82, 20)], (9, 2.80, 2.55, .45), limb_n=5, fork=(.36, .72), seed=2, zjit=.075, pick=pick_sakura(-.10), **SK)


def sakura_c():
    return tree('sakura_c', 7.5, 6.2, [(0, 0, 0), (.02, .03, .6), (-.12, .05, 1.3), (-.10, -.04, 2.1), (.10, -.06, 3.0), (.14, .02, 4.0), (.02, .04, 5.2)], .225,
                [(7, 2.12, 3.80, .84, 0), (6, 1.74, 5.12, .88, 40), (4, .86, 6.30, .80, 10)], (7, 2.60, 2.95, .45), limb_n=4, fork=(.42, .80), seed=1, limb_up=.6, zjit=.075, pick=pick_sakura(-.24), **SK)


def sakura_young():
    k = dict(SK, size=.38, bits=10, bitcells=(SKA + SKB, .24), budget=1500, sprig_len=.52, sprig_w=.26)
    m, f = tree('sakura_young', 4., 2.7, [(0, 0, 0), (.01, .01, .5), (-.04, .0, 1.1), (.02, .02, 1.7), (.05, .0, 2.4), (.0, .0, 3.1)], .062,
                [(5, .70, 2.35, .43, 0), (4, .57, 3.02, .45, 40), (1, .05, 3.60, .40, 0)], (0, 0, 0, 0), limb_n=5, fork=(.48, .80), flare=.35, tw_r=.007, pick=pick_sakura(.0),
                inner=1, own=.6, limb_up=.55, limb_n1=7, limb_n2=6, **k)
    # 新栽的树有木桩撑着：两根斜桩夹一根横木，草绳绑在树上
    ao, sw = (lambda V, N: np.full(len(V), .95)), (lambda V: np.zeros(len(V)))
    for sx in (-1, 1):
        q = np.array([[sx * .42, .20, 0.], [sx * .30, .13, .62], [sx * .20, .075, 1.12]])
        post(m, q, .030, 'wood', sw, ao)
    post(m, np.array([[-.36, .085, .98], [.0, .085, 1.0], [.36, .085, .98]]), .026, 'wood', sw, ao)
    P0 = np.array([[.0, .0, .945], [-.005, .0, 1.055]])
    post(m, P0 + np.array([-.030, .012, 0]), .083, 'rope', sw, ao, sides=8, cap=False)
    m.P = [np.c_[p[:, :2], np.maximum(p[:, 2], 0)] for p in m.P]
    return m, f


def misc_uv(kind, u, v):
    y, h = BARK['misc']
    i = MISC.index(kind)
    return np.c_[(i + .06 + .88 * np.asarray(u)) / 8, 1 - (y + BARK_PAD + (h - 2 * BARK_PAD) * (1 - np.asarray(v))) / BARK_H]


def post(m, P, r, kind, G, A, sides=6, cap=True):
    """木桩、绳箍：颜色取树皮图 misc 条带里的一块。"""
    P = np.asarray(P, float); n = len(P)
    T = unit(np.gradient(P, axis=0))
    e = unit(np.cross(T[0], [.2, 1, .1])); f = np.cross(T[0], e)
    a = TAU * np.arange(sides + 1) / sides
    N = np.cos(a)[:, None] * e + np.sin(a)[:, None] * f
    V = np.vstack([p + N * r for p in P])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; s = s / s[-1]
    UV = np.vstack([misc_uv(kind, np.full(sides + 1, t), a / TAU) for t in s])
    NN = np.tile(N, (n, 1)); k = sides + 1
    t = [q for i in range(n - 1) for j in range(sides) for q in ((i * k + j, i * k + j + 1, i * k + k + j + 1), (i * k + j, i * k + k + j + 1, i * k + k + j))]
    m.add(V, NN, UV, np.c_[A(V, NN), G(V), np.zeros(len(V))], t, BARKM)
    if cap:
        V = np.vstack([P[-1], P[-1] + N[:-1] * r]); NN = np.repeat(T[-1][None], len(V), 0)
        m.add(V, NN, misc_uv(kind, .5 + .3 * np.r_[0, np.cos(a[:-1])], .5 + .3 * np.r_[0, np.sin(a[:-1])]), np.c_[A(V, NN), G(V), np.zeros(len(V))],
              [(0, 1 + j, 1 + (j + 1) % sides) for j in range(sides)], BARKM)


def sakura_big():
    k = dict(SK, size=.80, bits=44, bitcells=(SKA + SKB, .48), budget=4550, inner=1, sprig_p=.45, tw=1, sprig_len=1.0, sprig_w=.50, pick=pick_sakura(.0), limb_n1=10, limb_n2=6, segs=2, clear=(.25, .8))
    return tree('sakura_big', 11., 13., [(0, 0, 0), (.05, .0, .7), (.30, .05, 1.6), (.42, .0, 2.6), (.25, .15, 3.8), (.05, .15, 5.3), (.0, .0, 7.4)], .52,
                [(10, 4.75, 4.75, 1.36, 6), (7, 3.50, 6.75, 1.42, 25), (4, 1.80, 8.60, 1.36, 5), (1, .0, 9.65, 1.15, 50)], (10, 5.8, 3.40, .64), limb_n=6, fork=(.30, .58),
                flare=.95, trunk_rings=14, limb_up=.35, own=4., tw_r=.014, limb_start=1.1, wob=.055, zjit=.06, **k)


# ------------------------------------------------------------------ 绿树、银杏、枫、松
FARCUT = -.30


def pick2(light, mid, deep, a=-.05, b=-.6, far=None):
    def f(rng, layer, z, op):
        if layer == 'far' and far:
            return far[0 if len(far) < 2 or .62 * z + .9 * (op - .62) + rng.normal(0, .12) > FARCUT else 1]
        if layer == 'in':
            return deep[rng.integers(len(deep))]
        t = .62 * z + .9 * (op - .62) + rng.normal(0, .22)
        s = light if t > a else mid if t > b else deep
        return s[rng.integers(len(s))]
    return f


def tree_green_a():
    """香樟：圆润的大云团。"""
    return tree('tree_green_a', 7., 5.8, [(0, 0, 0), (.02, .02, .6), (.10, .0, 1.4), (.06, -.05, 2.2), (-.04, .0, 3.2), (.0, .03, 4.6)], .20,
                [(6, 1.86, 3.42, 1.08, 12), (5, 1.34, 4.66, 1.14, 40), (2, .42, 5.72, 1.06, 25)], (6, 2.35, 2.78, .62), mat=GREEN, strip='brown',
                pick=pick2(('ga_1', 'ga_2'), ('ga_2', 'ga_d'), ('ga_d',), far=('ga_f1', 'ga_f2')), size=.58, budget=3900, limb_n=4, fork=(.45, .85), lo=.74, bias=.24, far_size=2.05)


def tree_green_b():
    """榉树：主枝往上扇开的花瓶形，叶层分明。"""
    return tree('tree_green_b', 7., 5.6, [(0, 0, 0), (-.02, .0, .7), (-.06, .04, 1.5), (.02, .02, 2.1), (.10, .0, 3.0), (.06, .02, 4.6)], .185,
                [(7, 1.95, 4.30, .94, 20), (5, 1.30, 5.30, 1.00, 50), (3, .72, 6.02, .92, 10)], (6, 1.75, 3.15, .62), mat=GREEN, strip='brown',
                pick=pick2(('gb_1', 'gb_2'), ('gb_2',), ('gb_2', 'ga_d'), far=('gb_f1', 'gb_f2')), size=.55, budget=3900, limb_n=5, fork=(.34, .62), lo=.74, limb_up=.95, limb_start=1.15, bias=.24, sq=.82, seed=1, far_size=2.05)


def ginkgo():
    """银杏：直干，枝条斜着往上收，尖塔形。"""
    return tree('ginkgo', 7., 3.9, [(0, 0, 0), (.0, .01, 1.), (.03, .0, 2.2), (-.02, .0, 3.6), (.01, .0, 5.0), (.0, .0, 6.3)], .165,
                [(5, 1.12, 2.75, .74, 0), (5, 1.05, 3.75, .76, 36), (4, .80, 4.70, .72, 10), (3, .50, 5.55, .62, 50), (1, .0, 6.35, .55, 0)], (4, 1.25, 2.15, .46), mat=GINKGO, strip='brown',
                pick=pick2(('gk_1',), ('gk_2',), ('gk_2',), far=('gk_f',)), size=.50, budget=3600, limb_n=5, fork=(.22, .50), lo=.80, limb_up=.9, bias=.24, inner=1, wob=.03, sub_levels=(1,), jit=.05,
                own=3.)


def maple():
    """鸡爪枫（春天也是红的出猩猩）：矮分叉多干，叶层横着铺开。"""
    return tree('maple', 6., 5.4, [(0, 0, 0), (.04, .0, .35), (.14, .03, .85), (.10, .0, 1.5), (-.08, .0, 2.4), (.0, .0, 3.8)], .165,
                [(6, 1.72, 2.90, .92, 0), (5, 1.28, 3.98, .94, 32), (3, .62, 4.96, .86, 15), (1, .1, 5.50, .74, 0)], (6, 2.05, 2.25, .54), mat=MAPLE, strip='brown',
                pick=pick2(('mp_1',), ('mp_2', 'mp_1'), ('mp_2',), 0., -.5, far=('mp_f',)), size=.56, budget=3700, limb_n=5, fork=(.28, .62), lo=.78, sq=.52, limb_up=.55, bias=.30, inner=1, seed=3,
                wob=.06, far_aspect=.66, far_size=2.1, end_up=(.0, .25, .7))


def pine():
    """松：S 形弯干，枝平伸，针叶一层层托成云片。"""
    name = 'pine'
    rng = np.random.default_rng(seed_of(name) + 4)
    H, D = 8., 5.6
    pads = [(18, 1.95, 3.35, 1.10), (200, 2.05, 3.95, 1.16), (112, 1.55, 4.75, 1.06), (300, 1.60, 5.15, 1.08), (45, 1.15, 5.95, .98), (215, 1.10, 6.35, .95), (0, .10, 7.35, 1.12),
            (150, 1.20, 3.05, .78), (335, 1.35, 4.15, .80), (75, .95, 6.95, .70), (255, .95, 7.05, .72)]
    T = catmull([(0, 0, 0), (.10, .02, .7), (.42, .04, 1.6), (.48, .0, 2.5), (.12, -.05, 3.5), (-.22, -.02, 4.5), (-.16, .03, 5.6), (.10, .02, 6.6), (.12, .0, 7.3)], 17)
    c = np.array([polar(a, rho, z) for a, rho, z, _ in pads]); r = np.array([p[3] for p in pads])
    for i in range(len(c)):       # 云片跟着树干的弯走
        c[i][:2] += np.array([np.interp(c[i][2], T[:, 2], T[:, k]) for k in (0, 1)])
    crown = Crown(c, r, H, 2.6, sq=.36, lo=.74, bias=.50, whole=.35, flat=.45, stiff=.6)
    bones = Bones(T, .215, own=5.)
    ends = []
    for i in range(len(r)):
        o = unit(np.array([c[i][0], c[i][1], 0.]) - np.array([np.interp(c[i][2], T[:, 2], T[:, 0]), np.interp(c[i][2], T[:, 2], T[:, 1]), 0]) + 1e-6)
        j = bones.grow(c[i] - UP * r[i] * .30, rng, end=o + UP * .10, levels=(0,), lo=.34, hi=.985, up=-.10, wob=.06, n=8, own=1.1, turn=.25)
        P = bones.b[j]['P']; ends.append((P[-1], unit(P[-1] - P[-3])))
        for s_ in (-1, 1):        # 云片底下再分两杈
            d = unit(o + s_ * .9 * np.cross(UP, o))
            bones.grow(c[i] + d * r[i] * .62 - UP * r[i] * .20, rng, end=d + UP * .3, levels=(1,), lo=.45, hi=.9, up=0., wob=.05, n=5, own=.4)
    bones.solve(tip=.012)
    m = Mesh()
    bones.mesh(m, 'pine', crown, rng, flare=root_flare(rng, .2, amp=.85, fall=.26, ridge=.06))
    pick = pick2(('pn_1',), ('pn_2', 'pn_1'), ('pn_2',), -.1, -.6, far=('pn_f',))
    foliage(m, crown, PINE, rng, pick, .56, 3400, bottom=.55, roll=.35, shell=(.78, .98), up=.75)
    return fit(m, far_tree(name, crown, bones, 'pine', PINE, pick, 2.2, .62, roll=.12, trunk_n=6, limbs=4), H, D, name)


def willow():
    """垂柳：主枝拱上去，长条一层层垂下来，下摆参差。"""
    name = 'willow'
    rng = np.random.default_rng(seed_of(name))
    H, D = 8., 6.6
    T = catmull([(0, 0, 0), (.04, .0, .6), (.20, .02, 1.5), (.18, .0, 2.4), (.02, .04, 3.5), (.0, .0, 5.2)], 13)
    c, r, kind = umbrella(rng, [(7, 2.10, 5.95, 1.10, 0), (4, 1.10, 6.95, 1.0, 30), (1, .0, 7.45, .85, 0)], jit=.05)
    crown = Crown(c, r, H, 2.4, lo=.62, bias=.38, whole=.9, flat=0., center=(0, 0, 4.8))
    bones = Bones(T, .25, own=2.)
    for i in np.argsort(kind):
        o = unit(np.array([c[i][0], c[i][1], 0.]) + 1e-6)
        bones.grow(c[i] + o * .25 + UP * .15, rng, end=o * .9 - UP * .25, levels=(0,) if kind[i] == 0 else (0, 1), lo=.38, hi=.95, up=.9, wob=.05, n=10, start=1.2)
    n1 = len(bones.b)
    tips = []
    for i in range(1, n1):       # 每根主枝再分出几根拱下去的细枝，柳条从这些枝上垂
        b = bones.b[i]
        for f_ in (.45, .62, .78, .9):
            p = b['P'][int(f_ * (len(b['P']) - 1))]
            o = unit(np.array([p[0], p[1], 0.]) + rng.normal(0, .5, 3) * np.array([1, 1, 0]))
            e = p + o * rng.uniform(.55, 1.0) + UP * rng.uniform(.05, .45)
            j = bones.grow(e, rng, end=o - UP * .8, levels=(1, 2) if b['lvl'] == 1 else (2,), lo=.35, hi=.97, up=.6, wob=.05, n=6, own=.35, lvl=3)
            tips.append(j)
    bones.solve(tip=.010)
    m = Mesh()
    bones.mesh(m, 'brown', crown, rng, flare=root_flare(rng, .25, amp=.9, fall=.28))
    nf = lambda V, pc: unit(unit((V - crown.C) * np.array([1, 1, .55])) + UP * .42)
    ao = lambda V, N, pc: np.clip(.62 + .38 * np.clip((np.hypot(V[:, 0], V[:, 1]) - .7) / 2.2, 0, 1) + .16 * np.clip((V[:, 2] - 4.5) / 3, 0, 1), .6, 1)
    def gw(V): return np.clip(crown.sway(V) * .7, 0, .6)
    def strand(M, p, o, L, w, cells, segs, nc):        # nc: 一条面片上并排几根柳条
        reach = rng.uniform(.18, .42)
        t = np.linspace(0, 1, segs + 1)
        s_ = np.minimum(t * L / reach, 6)
        P = p + o * (reach * (1 - np.exp(-s_ * .9)))[:, None] + UP * (.10 * np.sin(np.clip(s_, 0, np.pi)) - np.maximum(t * L - reach * .55, 0) * .97)[:, None]
        P += np.cross(UP, o) * (.05 * np.sin(t * 5 + rng.uniform(0, 6)) * t)[:, None]
        side = np.cross(UP, o) + rng.normal(0, .55, 3) * np.array([1, 1, 0])
        k = int(rng.integers(0, 5 - nc))
        vtop = 1. if rng.random() < .6 else rng.uniform(.80, 1.)
        ribbon(M, P, side, w, cells[k], GREEN, nf, ao, gw, u=(0., float(nc)), v=(vtop, max(0., vtop - L / 4.0)), rnd=rng.random(), gadd=.42, flip=False)
    W4 = ('wl_1', 'wl_2', 'wl_3', 'wl_4')
    far_src = []
    for j in tips + list(range(1, n1)):
        P = bones.b[j]['P']
        for f_ in ((.35, .6, .8, 1.) if j in tips else (.34, .48, .62, .76, .88, 1.)):
            p = P[int(f_ * (len(P) - 1))]
            o = unit(np.array([p[0], p[1], 0.]) + rng.normal(0, .55, 3) * np.array([1, 1, 0]) + 1e-6)
            bottom = rng.uniform(.95, 2.1) if np.hypot(p[0], p[1]) > 1.5 else rng.uniform(1.9, 3.6)
            L = float(np.clip(p[2] - bottom, .9, 3.95))
            two = rng.random() < .62
            strand(m, p, o, L, .62 if two else .36, W4, 5 if L > 2 else 4, 1 + two)
            far_src.append((p, o, L))
    def far(seed, w=1.5, limbs=6, near=.75, sd=.45, lift=.5):
        """简模：主枝边上披十几根一片的柳帘，上沿高出枝条一点，下摆对齐贴图里参差的梢。"""
        rng = np.random.default_rng(seed_of(name + '_far') + seed)
        f = Mesh()
        far_bones(f, bones, 'brown', crown, trunk_n=3, limbs=limbs)
        big = sorted(range(1, len(bones.b)), key=lambda i: -bones.b[i]['load'])[:limbs]
        seg = np.concatenate([np.linspace(q[k], q[k + 1], 9) for i in big for q in [resample(bones.b[i]['P'], 3)] for k in (0, 1)])
        src = [t for t in far_src if np.linalg.norm(seg - t[0], axis=1).min() < near]      # 只留从简模枝条附近垂下来的
        Q = np.array([p for p, _, _ in src])
        ids, dm = [int(np.argmax(Q[:, 2] + rng.normal(0, .3, len(Q))))], np.full(len(Q), 1e9)
        while len(ids) < min((298 - f.tris()) // 4, len(Q)):        # 隔得最开的一批
            dm = np.minimum(dm, np.linalg.norm((Q - Q[ids[-1]]) * [1, 1, .6], axis=1))
            ids.append(int(np.argmax(dm * rng.uniform(.8, 1.2, len(Q)))))
        for i in ids:
            p, o, L = src[i]
            L, u0, reach = max(L, 1.6), rng.uniform(0, 1 - w / 2.), rng.uniform(.18, .42)
            P = np.array([p - o * .10 + UP * lift, p + o * reach * .8 - UP * L * .30, p + o * reach * 1.1 - UP * L])
            ribbon(f, P, np.cross(UP, o) + rng.normal(0, sd, 3) * [1, 1, 0], w, 'wl_f', FARMAT[GREEN], nf, ao, gw, u=(u0, u0 + w / 2.), v=(min(1., (L + lift) / 4.), 0.), rnd=rng.random(), gadd=.42, flip=rng.random() < .5)
        return f
    return fit(m, far_pick(name, far), H, D, name)


def bamboo():
    """一丛竹：九竿，竿梢往外弯，叶子成簇垂着。"""
    name = 'bamboo'
    rng = np.random.default_rng(seed_of(name) + 1)
    H, D = 6., 3.
    m = Mesh()
    n = 9
    cul = []
    for i in range(n):
        a = i * 2.39996 + .4
        rho = .10 + .44 * np.sqrt(i / (n - 1))
        b = np.array([rho * np.cos(a), rho * np.sin(a), 0.])
        h = H * (1 - .30 * (i / (n - 1)) ** 1.2) * rng.uniform(.95, 1.02) if i else H
        o = unit(np.array([np.cos(a), np.sin(a), 0.]) + rng.normal(0, .35, 3) * np.array([1, 1, 0]))
        t = np.linspace(0, 1, 9)
        P = b + UP * (h * t)[:, None] + o * ((.04 * t + (.36 + .22 * rng.random()) * t ** 3.2) * h * .20)[:, None]
        cul.append((P, .046 * (1 - .28 * i / n), o, h))
    c = np.array([p[int(.72 * 8)] for p, _, _, _ in cul]); crown = Crown(c, np.full(n, .72), H, 1.0, lo=.62, bias=.35, whole=.8, flat=.4, center=(0, 0, 2.8), stiff=1.)
    sway = lambda V: np.clip((np.maximum(V[:, 2], 0) / H) ** 1.7 * .62, 0, .7)
    ao = lambda V, N: np.clip(.66 + .34 * sstep(0, 1.6, V[:, 2]) - .10 * sstep(2.2, 3.6, V[:, 2]), .6, 1)
    farl, culm = [], []
    for i, (P, r, o, h) in enumerate(cul):
        R = r * np.array([1., 1., .98, .94, .88, .78, .62, .42, .12])
        # 竹节在贴图上每 1/4 一道，一节 0.36 米
        tube(m, P, R, 'bamboo', 7, sway, ao, u_per_m=.25 / .36, u0=i * .25, tip=True, ground=True)
        culm.append((P, r))
        for k, t in enumerate(np.linspace(.32 + .03 * (i % 3), .985, 15)):
            x = t * 8; j = min(int(x), 7)
            p = P[j] + (P[j + 1] - P[j]) * (x - j)
            a = k * 2.2 + i
            d = unit(np.array([np.cos(a), np.sin(a), 0]) + o * .5)
            ln = .42 * (1 - .45 * t) + .08
            e = p + d * ln + UP * ln * .40
            tube(m, np.array([p, p + d * ln * .5 + UP * ln * .30, e]), [.009, .007, .003], 'bamboo', 3, sway, ao, u_per_m=.25 / .3)
            nf = lambda V, pc: unit(unit((V if pc is None else V * .5 + pc * .5) - np.array([0, 0, 2.6])) + UP * .35)
            s = rng.uniform(.80, 1.02) * (1.08 - .35 * t)
            tilt = unit(d + UP * rng.uniform(.35, .8))
            hang = unit(-d * .55 - UP)      # 叶簇从枝梢往下往外披
            q = e - hang * s * .02
            P3 = np.array([q, q + d * s * .30 - UP * s * .24, q + d * s * .42 - UP * s * .78])
            side = np.cross(UP, d) + rng.normal(0, .3, 3)
            aoL = lambda V, N, pc: np.clip(.66 + .34 * sstep(.2, 1.1, np.hypot(V[:, 0], V[:, 1])) + .1 * sstep(4, 6, V[:, 2]), .62, 1)
            ribbon(m, P3, side, s * .98, 'bm_1', GREEN, nf, aoL, sway, v=(1., 0.), rnd=rng.random(), gadd=.22, flip=rng.random() < .5)
            ribbon(m, np.array([p, p + d * s * .20 - UP * s * .30, p + d * s * .26 - UP * s * .74]), np.cross(UP, d) + d * rng.uniform(-1.4, 1.4), s * .82, 'bm_1', GREEN, nf,
                   lambda V, N, pc: np.full(len(V), .70), sway, v=(1., 0.), rnd=rng.random(), gadd=.2, flip=rng.random() < .5)
            farl.append((P3 - (e - p) * .7, side, s))
    def far(seed, w=1.3, ln=1.7):
        """简模：竿照旧，叶簇隔几丛留一丛，换成一片画好七八丛的大片。"""
        rng = np.random.default_rng(seed_of(name + '_far') + seed)
        f = Mesh()
        for P, r in culm:           # 竿藏在叶子里，一段直的就够
            tube(f, P[[0, -1]], np.array([r, r * .4]) * 1.5, 'bamboo', 3, sway, ao, u_per_m=.25 / .36, ground=True)
        q = (298 - f.tris()) // 4
        for j in ((np.arange(q) + rng.random(q)) * len(farl) / q).astype(int):      # 沿每竿从下到上均匀抽
            P3, side, s = farl[j]
            a, b = culm[j * n // len(farl)][0][[0, -1]]                             # 叶丛的根收到直竿边上，不悬空
            q0 = P3[0] + rng.normal(0, .05, 3)
            foot = a + (b - a) * np.clip((q0 - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
            q0 = foot + (q0 - foot) * min(1., .12 / np.linalg.norm(q0 - foot))
            ribbon(f, np.array([q0, q0 + (P3[1] - P3[0]) * ln * .55, q0 + (P3[2] - P3[0]) * ln]), side, s * w, 'bm_f', FARMAT[GREEN], nf, aoL, sway, v=(1., 0.), rnd=rng.random(), gadd=.2, flip=rng.random() < .5)
        return f
    return fit(m, far_pick(name, far), H, D, name)


# ------------------------------------------------------------------ 灌木、绿篱、花草
def zero(V): return np.zeros(len(V))


def bush_round():
    """修圆的杜鹃：叶团上零星开着花。"""
    rng = np.random.default_rng(seed_of('bush_round'))
    m = Mesh()
    C = np.array([0, 0, .34])
    R = np.array([.44, .44, .38])
    nf = lambda V, pc: unit(unit(((V if pc is None else V * .55 + pc * .45) - C + UP * .10) / R) + UP * .25)
    ao = lambda V, N, pc: np.clip(.62 + .38 * sstep(-.02, .52, V[:, 2]) + 0 * N[:, 0], .58, 1)
    gf = lambda V: np.clip(V[:, 2] * .28, 0, .4)
    for i, d in enumerate(fib(50)):
        if d[2] < -.42:
            continue
        p = C + d * R * .86
        p[2] = max(p[2], .13)
        card(m, p, unit(d + rng.normal(0, .22, 3) + UP * .05), UP + rng.normal(0, .15, 3), .43, .43, 'bu_1', GREEN, nf, ao, gf, dome=.16, kind='oct', rng=rng, rnd=rng.random())
    for d in fib(74):
        if d[2] < -.30:
            continue
        p = C + d * R * .97
        card(m, p, unit(d + rng.normal(0, .42, 3)), UP + rng.normal(0, .4, 3), .27, .27, 'bu_1', GREEN, nf, ao, gf, kind='flat', rng=rng, rnd=rng.random())
    for a in range(5):
        d = np.array([np.cos(a * 1.257), np.sin(a * 1.257), 0])
        card(m, np.array([0, 0, .28]) + d * .12, d, UP, .62, .52, 'ga_d', GREEN, nf, lambda V, N, pc: np.full(len(V), .60), gf, dome=.05, kind='flat', rng=rng)
    P = [d for d in fib(64) if d[2] > .0]
    rng.shuffle(P)
    for d in P[:12]:
        p = C + d * R * 1.05
        card(m, p, unit(d + UP * .25 + rng.normal(0, .12, 3)), UP + rng.normal(0, .5, 3), .17, .17, ('az_1', 'az_2')[rng.integers(2)], FLOWER, nf, lambda V, N, pc: np.ones(len(V)), gf, dome=.14, kind='quad', rng=rng)
    return fit(m, None, .8, 1., 'bush_round', depth=1.)


def hedge():
    """绿篱 2×0.7×0.9：剪平的长方，两头平，能一段段接起来。里芯是不透明的深绿盒，外面两层叶簇。"""
    rng = np.random.default_rng(seed_of('hedge'))
    m = Mesh()
    hx, hy, h = .97, .24, .80
    def nf(V, pc):
        q = V if pc is None else V * .30 + pc * .70
        a = q / np.array([1.0, .35, .9]) - np.array([0, 0, .42])
        a[:, 0] *= .55
        n = np.sign(a) * np.abs(a) ** 3.2
        return unit(n + UP * .10 * np.linalg.norm(n, axis=1)[:, None])
    gf = lambda V: np.clip(V[:, 2] ** 2 * .22, 0, .3)
    ao = lambda V, N, pc=None: np.clip(.64 + .36 * sstep(.0, .72, V[:, 2]), .58, 1)
    u0, v0, u1, v1 = cell_uv('gs_2'); vv = v0 + (v1 - v0) * .10; uu = (u0 + u1) / 2
    for ax, s in ((0, 1), (0, -1), (1, 1), (1, -1), (2, 1)):
        n = np.zeros(3); n[ax] = s
        a = np.array([0, 1., 0]) if ax == 0 else np.array([1., 0, 0])
        b = np.cross(n, a)
        half = np.array([hx - .07, hy - .05, h / 2 - .03])
        cc = np.array([0, 0, h / 2 - .03]) + n * half
        V = np.array([cc + a * (half @ np.abs(a)) * i + b * (half @ np.abs(b)) * j for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        m.add(V, np.repeat(n[None], 4, 0), np.full((4, 2), 0) + np.array([uu, vv]), np.c_[np.full(4, .62), gf(V), np.zeros(4)], [(0, 1, 2), (0, 2, 3)], GREEN)
    def put(p, n, w, tilt, up=UP):
        card(m, np.array(p, float), unit(np.array(n, float) + rng.normal(0, tilt, 3)), up + rng.normal(0, .22, 3), w, w, 'bu_1', GREEN, nf, ao, gf, kind='flat', rng=rng, rnd=rng.random())
    for lay, (w, tilt, out) in enumerate(((.40, .08, .012), (.29, .26, .030))):
        nx = 6 if lay == 0 else 8
        e = 1 - w * .60
        for sy in (-1, 1):
            for j, z in enumerate((.21, .44, .62)):
                for i in range(nx):
                    x = (i + .5) / nx * 2 - 1 + (.06 if j % 2 else -.06)
                    put((np.clip(x * .97, -e, e), sy * (hy + out), z + rng.normal(0, .02)), (0, sy, .05), w * rng.uniform(.92, 1.08), tilt)
        for i in range(nx):
            for y in (-.13, 0, .13):
                put((np.clip(((i + .5) / nx * 2 - 1 + (.06 if y else -.05)) * .97, -e, e), y, h - .01 + out), (0, y * .8, 1), w * rng.uniform(.92, 1.08), tilt, np.array([0, 1., 0]))
        if lay == 0:
            for i in range(9):
                for sy in (-1, 1):
                    put((np.clip(((i + .5) / 9 * 2 - 1) * .98, -e, e), sy * (hy - .035), h - .055), (0, sy, .9), w * .86, .12)
            for sx in (-1, 1):
                for y in (-.12, .12):
                    put((sx * (hx - .10), y, h - .06), (sx, 0, .9), w * .80, .10)
        for sx in (-1, 1):
            for y, z in ((-.11, .19), (.11, .21), (-.10, .42), (.10, .44), (-.10, .62), (.10, .62)):
                put((sx * (hx - .02), y, z), (sx, 0, 0), w * .80, tilt * .5)
    return fit(m, None, .9, 2., 'hedge', depth=.7)


def blade(m, b, o, L, w, cell, mat, lean, rng, ao0=.70, segs=2, g=.9, stripw=1., nrm=None, twist=.4, wide=.45, ucol=None):
    """一片草叶或带状叶：根宽梢尖，往外弯。"""
    t = np.linspace(0, 1, segs + 1)
    P = b + UP * (L * t * np.sqrt(np.clip(1 - (lean * t) ** 2 * .55, .1, 1)))[:, None] + o * (L * lean * t ** 1.8)[:, None]
    s = unit(np.cross(UP, o) + o * rng.uniform(-twist, twist))
    ww = w * np.clip(np.sin(np.pi * (wide * .55 + t * (1 - wide * .55))), 0, 1) ** .7
    V, UV, tr = [], [], []
    u0, v0, u1, v1 = cell_uv(cell, 3)
    uc = rng.uniform(.25, .75) if ucol is None else ucol
    ua, ub = u0 + (u1 - u0) * max(0, uc - .5 * stripw), u0 + (u1 - u0) * min(1, uc + .5 * stripw)
    for i in range(segs):
        V += [P[i] - s * ww[i] / 2, P[i] + s * ww[i] / 2]; UV += [(ua, v0 + (v1 - v0) * t[i]), (ub, v0 + (v1 - v0) * t[i])]
    V.append(P[-1]); UV.append(((ua + ub) / 2, v1))
    for i in range(segs - 1):
        a = 2 * i; tr += [(a, a + 1, a + 3), (a, a + 3, a + 2)]
    a = 2 * (segs - 1); tr.append((a, a + 1, a + 2))
    V = np.array(V)
    n = UP * .9 + o * .35 if nrm is None else nrm
    if np.cross(V[1] - V[0], V[2] - V[0]) @ n < 0:
        tr = [(x, z, y) for x, y, z in tr]
    h = np.r_[np.repeat(t[:-1], 2), 1.]
    m.add(V, np.repeat(unit(n)[None], len(V), 0), UV, np.c_[ao0 + (1 - ao0) * np.clip(h * 1.5, 0, 1), np.clip(h ** 1.6 * g, 0, 1), np.full(len(V), rng.random())], tr, mat)


def grass():
    rng = np.random.default_rng(seed_of('grass'))
    m = Mesh()
    for i in range(38):
        a = i * 2.39996
        rho = .20 * np.sqrt((i + .5) / 38)
        o = unit(np.array([np.cos(a), np.sin(a), 0]) + rng.normal(0, .18, 3) * np.array([1, 1, 0]))
        L = rng.uniform(.25, .39) * (1 - .25 * rho / .2)
        blade(m, np.array([rho * np.cos(a), rho * np.sin(a), 0]), o, L, rng.uniform(.026, .040), ('gs_1', 'gs_2')[int(rng.random() < .35)], GREEN, rng.uniform(.25, .60), rng, segs=3 if i % 3 else 2, stripw=.4)
    return fit(m, None, .3, .6, 'grass', depth=.6)


def flowers_a():
    """郁金香一小片：粉、黄、白三色错开，叶丛连成片。"""
    rng = np.random.default_rng(seed_of('flowers_a') + 2)
    m = Mesh()
    pts = [(-.30, -.30), (.00, -.37), (.31, -.29), (-.15, -.17), (.16, -.16), (-.39, -.07), (.39, -.05), (.01, -.02), (-.22, .05), (.23, .07), (-.36, .20), (.38, .22), (.06, .19), (-.13, .27), (.21, .35), (-.29, .38), (.02, .41)]
    col = [0, 2, 1, 1, 0, 2, 2, 0, 1, 0, 0, 1, 2, 0, 0, 2, 1]
    one = lambda V, N, pc: np.ones(len(V))
    for i, ((x, y), c) in enumerate(zip(pts, col)):
        b = np.array([x + rng.normal(0, .02), y + rng.normal(0, .02), 0.])
        o = unit(np.array([b[0], b[1], 0.]) + rng.normal(0, .4, 3) * np.array([1, 1, 0]))
        top = b + UP * rng.uniform(.125, .185) + o * .03
        nf = lambda V, pc, q=top: unit((V - q) * 1.1 + UP * .055 + o * .02)
        a = rng.uniform(0, np.pi)
        s = np.array([np.cos(a), np.sin(a), 0]); cu = unit(top - b)
        V = np.array([b - s * .007, b + s * .007, top + s * .006, top - s * .006]); u0, v0, u1, v1 = cell_uv('bl_a', 3); uu = u0 + (u1 - u0) * .3
        m.add(V, np.repeat(unit(o + UP * .4)[None], 4, 0), [(uu, v0), (uu + .004, v0), (uu + .004, v0 + (v1 - v0) * .7), (uu, v0 + (v1 - v0) * .7)], np.c_[[.7, .7, 1, 1], [0, 0, .5, .5], [0] * 4], [(0, 1, 2), (0, 2, 3)], FLOWER)
        rnd = rng.random()
        for k in range(2):
            d = np.array([np.cos(a + k * np.pi / 2), np.sin(a + k * np.pi / 2), 0])
            card(m, top + cu * .052, np.cross(d, cu), cu, .108, .130, f'tu_{c + 1}', FLOWER, nf, one, lambda V: np.full(len(V), .34), kind='flat', rng=rng, rnd=rnd, flip=False)
        for k in range(2):
            h = rng.uniform(.17, .22) * (1 - .12 * k)
            aa = a + .7 + k * np.pi / 2
            n = np.array([np.cos(aa), np.sin(aa), .0]) + o * .12
            card(m, b + UP * h * .485, n, UP, h * 1.06, h, 'tl_1', FLOWER, lambda V, pc: np.repeat(unit(UP * .9 + o * .3)[None], len(V), 0), lambda V, N, pc: np.clip(.70 + 1.9 * V[:, 2], .7, 1),
                 lambda V: np.clip(V[:, 2] * 1.6 - .16, 0, .3), kind='flat', rng=rng, rnd=rnd)
    return fit(m, None, .3, 1., 'flowers_a', depth=1.)


def flowers_b():
    """喜林草和雏菊的花毯：贴地一层，边上垂下来，几朵高出来。"""
    rng = np.random.default_rng(seed_of('flowers_b') + 1)
    m = Mesh()
    nf = lambda V, pc: unit(np.c_[V[:, 0] * .8, V[:, 1] * .8, np.full(len(V), .62)])
    ao = lambda V, N, pc=None: np.clip(.66 + 1.9 * V[:, 2], .62, 1)
    gf = lambda V: np.clip(V[:, 2] * 1.1, 0, .35)
    lay = [((-.20, -.20, .145), .60, 'fb_1'), ((.21, -.17, .155), .60, 'fb_2'), ((-.18, .20, .150), .60, 'fb_2'), ((.20, .21, .145), .60, 'fb_1'), ((.0, .0, .195), .56, 'fb_1')]
    for p, w, c in lay:
        p = np.array(p)
        card(m, p, unit(np.array([p[0] * .75, p[1] * .75, 1])), np.array([rng.normal(), rng.normal(), 0]), w, w, c, FLOWER, nf, ao, gf, dome=.11, kind='oct', rng=rng, rnd=rng.random())
    for i in range(8):
        a = i * TAU / 8 + .2
        d = np.array([np.cos(a), np.sin(a), 0])
        card(m, d * .39 + UP * .085, unit(d + UP * .55), UP, .36, .22, ('fb_1', 'fb_2')[i % 2], FLOWER, nf, ao, gf, dome=.05, kind='quad', rng=rng, rnd=rng.random())
    for i in range(17):
        a, rho = i * 2.39996, .40 * np.sqrt((i + .5) / 17)
        h = rng.uniform(.205, .285) - .12 * rho
        p = np.array([rho * np.cos(a), rho * np.sin(a), h])
        d = unit(np.array([p[0], p[1] - .12, .55]) + rng.normal(0, .15, 3))
        card(m, p, d, UP, .098, .098, ('da_1', 'nm_1')[i % 2], FLOWER, nf, lambda V, N, pc: np.ones(len(V)), lambda V: np.full(len(V), .34), dome=-.12, kind='quad', rng=rng, rnd=rng.random())
        s = np.array([.004, 0, 0]); u0, v0, u1, v1 = cell_uv('bl_a', 3); uu = u0 + (u1 - u0) * .3
        b = p * np.array([.9, .9, 0]) + UP * .08
        m.add(np.array([b - s, b + s, p]), np.repeat(UP[None], 3, 0), [(uu, v0), (uu + .003, v0), (uu, v0 + .1)], [(.75, .1, 0), (.75, .1, 0), (.9, .3, 0)], [(0, 1, 2)], FLOWER)
    return fit(m, None, .3, 1., 'flowers_b', depth=1.)


# ------------------------------------------------------------------ 紫藤、常春藤、荷
def wisteria():
    """一串串紫藤，原点在顶上的藤，往下垂。"""
    rng = np.random.default_rng(seed_of('wisteria') + 1)
    m = Mesh()
    ao = lambda V, N: np.full(len(V), .85)
    gf = lambda V: np.clip(-V[:, 2] * .62, 0, .8)
    P = catmull([(-.44, .03, -.05), (-.20, -.05, -.02), (.05, .04, -.045), (.26, -.02, -.015), (.46, .03, -.06)], 9)
    tube(m, P, np.array([.012, .017, .020, .021, .020, .019, .017, .013, .008]), 'brown', 5, zero, ao, stretch=2.2)
    P2 = catmull([(-.30, -.10, -.05), (-.10, .06, -.01), (.12, -.05, -.05), (.34, .08, -.04)], 7)
    tube(m, P2, np.linspace(.013, .007, 7), 'brown', 4, zero, ao, stretch=2.4)
    lens = [.98, .72, .86, .60, 1.08, .78, .66, .90, .55]
    xs = [(-.36, .02), (-.27, -.17), (-.15, .12), (-.06, -.10), (.04, .04), (.15, -.19), (.21, .15), (.32, -.03), (.42, .08)]
    for i, ((x, y), L) in enumerate(zip(xs, lens)):
        top = np.array([x, y, -.075 - .055 * ((i * 2) % 3) - .02 * (i % 2)])
        tube(m, np.array([[x * .97, y * .55, -.03], (top + [x * .97, y * .55, -.03]) / 2 + [0, 0, .008], top - UP * .03]), [.005, .004, .003], 'brown', 3, gf, ao, stretch=3.)
        a = i * 1.1
        drift = np.array([np.cos(i * 2.1), np.sin(i * 2.1), 0]) * .05
        t = np.linspace(0, 1, 4)
        Q = top - UP * (L * t)[:, None] + drift * (np.sin(t * 2.6))[:, None]
        nf = lambda V, pc, q=top: unit(np.c_[(V[:, 0] - q[0]) * 3.2, (V[:, 1] - q[1]) * 3.2, np.full(len(V), .30)] + unit(np.array([x, y - .25, 0])) * .35)
        w = .225 + .10 * L
        for k in range(3):
            s = np.array([np.cos(a + k * np.pi / 3), np.sin(a + k * np.pi / 3), 0])
            ribbon(m, Q, s, w * np.array([1.0, 1.04, 1., 1.]), ('ws_1', 'ws_2')[(i + k) % 2], FLOWER, nf, lambda V, N, pc: np.clip(.80 + .20 * sstep(.0, .5, -V[:, 2]), .74, 1), gf, v=(1., 0.), rnd=rng.random(), flip=bool(k % 2))
    nl = lambda V, pc: unit(np.c_[V[:, 0] * .8, V[:, 1] * .8, np.full(len(V), .7)])
    for i in range(20):
        a = i * 2.39996
        d = unit(np.array([np.cos(a), np.sin(a) * .8, 0]))
        b = P[i % 9] + UP * (.012 - .03 * (i % 4))
        L = rng.uniform(.28, .40)
        Q = np.array([b, b + d * L * .5 + UP * (.03 - .02 * (i % 3)), b + d * L * .92 - UP * (.05 + .07 * (i % 4))])
        s = np.cross(d, UP) + rng.normal(0, .2, 3)
        # 羽叶格子是横的：u 沿长度，用转 90° 的 UV
        u0, v0, u1, v1 = cell_uv('ws_l')
        S = unit(s); w = L * .46
        V = np.vstack([Q - S * w / 2, Q + S * w / 2]); n = nl(V, None)
        UV = np.vstack([np.c_[np.linspace(u0, u1, 3), np.full(3, v0)], np.c_[np.linspace(u0, u1, 3), np.full(3, v1)]])
        tr = [(0, 1, 4), (0, 4, 3), (1, 2, 5), (1, 5, 4)]
        if np.cross(V[1] - V[0], V[4] - V[0]) @ UP < 0:
            tr = [(p_, r_, q_) for p_, q_, r_ in tr]
        m.add(V, n, UV, np.c_[np.full(6, .95), np.tile([0, .15, .3], 2), np.full(6, rng.random())], tr, FLOWER)
    P = np.concatenate(m.P)
    m.P = [p - UP * P[:, 2].max() for p in m.P]
    return m, None


def ivy():
    """墙面常春藤 2×2.5：贴墙（y=0）长成一整片，左右两边差不多高，并排放能接成一面墙；上沿参差，留几个破口露墙和藤，几条梢头探出去。"""
    rng = np.random.default_rng(seed_of('ivy') + 5)
    m = Mesh()
    ao = lambda V, N: np.full(len(V), .80)
    gf = lambda V: np.clip(-V[:, 1] * .9, 0, .16)
    env = lambda x: np.interp(x, [-1, -.86, -.72, -.54, -.36, -.16, .02, .20, .38, .56, .74, .88, 1], [1.62, 1.86, 1.52, 2.02, 2.20, 1.74, 1.92, 2.26, 2.04, 1.60, 1.96, 1.72, 1.56])
    holes = [(-.56, 1.10, .12), (.14, 1.32, .14), (.60, .78, .11)]
    vines = []
    for x0, x1, z1 in ((-.70, -.84, 2.10), (-.52, -.50, 2.28), (-.30, -.10, 2.20), (.06, .22, 2.46), (.38, .52, 2.24), (.66, .84, 2.06)):
        t = np.linspace(0, 1, 9)
        x = x0 + (x1 - x0) * t ** 1.1 + .055 * np.sin(t * 8 + rng.uniform(0, 6)) * np.sin(np.pi * t)
        P = np.c_[x, np.full(9, -.018 - .010 * (len(vines) % 2)), z1 * t]
        tube(m, resample(P, 7), np.linspace(.015, .005, 7) * rng.uniform(.8, 1.2), 'brown', 3, zero, ao, stretch=2.4)
        vines.append(P)
    nf = lambda V, pc: unit(np.c_[V[:, 0] * .42, np.full(len(V), -.80), .30 + (V[:, 2] - 1.2) * .10] + ((V - pc) * 1.6 if pc is not None else 0))
    def lf(p, w, back, kind):
        n = unit(np.array([rng.normal(0, .30), -1., rng.uniform(-.05, .50)]))
        card(m, p, n, UP + rng.normal(0, .35, 3) * np.array([1, 0, 1]), w, w, 'iv_2' if back else 'iv_1', GREEN, nf,
             lambda V, N, pc: np.clip(.76 + .24 * sstep(.03, .12, -V[:, 1]), .6, 1), gf, dome=.12, kind=kind, rng=rng, rnd=rng.random())
    pts = []
    for back in (1, 0):
        for k in range(5200):
            x, z = rng.uniform(-1, 1), 2.5 * rng.random()
            e = min(env(x) - z, (1 - abs(x)) * 1.6 + .32)            # 离边缘多远
            w = np.interp(e, [0, .5], [.30, .53]) * rng.uniform(.88, 1.12) * (.78 if back else 1.)
            if e < w * .22 or abs(x) > 1.04 - w * .46 or z < w * .34 or any(np.hypot(x - a, z - b) < c + (.02 if back else w * .30) for a, b, c in holes) or \
               any(np.hypot(x - a, z - b) < (.515 if b2 == back else .15) * (w + w2) / 2 for a, b, w2, b2 in pts):
                continue
            pts.append((x, z, w, back))
    for i, (x, z, w, back) in enumerate(pts):
        lf(np.array([x, (-.036 if back else -.070 - .022 * (i % 3)), z]), w, back, 'flat' if back or w < .44 else 'quad')
    def shoot(b, d, L, y):
        d = unit(np.array([d[0], 0, d[1]])); w = L * .5
        card(m, np.array([b[0], y, b[1]]) + d * L * .5, np.array([rng.normal(0, .12), -1., .10]), d, w, L, 'iv_s', GREEN, nf, lambda V, N, pc: np.full(len(V), .96), gf, kind='flat', rng=rng, rnd=rng.random())
    for i, P in enumerate(vines):                                      # 探出去的藤梢：一节接一节爬到头
        s_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        out = [f for f in np.linspace(0, 1, 60) if np.interp(f * s_[-1], s_, P[:, 2]) > env(np.interp(f * s_[-1], s_, P[:, 0])) - .16]
        t = (min(out) if out else .86) * s_[-1]
        while t < s_[-1] - .10:
            L = min(.40, s_[-1] - t + .06)
            a_, b_ = (np.array([np.interp(q, s_, P[:, 0]), np.interp(q, s_, P[:, 2])]) for q in (t, min(t + L, s_[-1])))
            shoot(a_, b_ - a_, L, -.052 - .012 * (i % 3)); t += L * .62
    for x, a_ in ((-.88, 92), (-.70, 80), (-.46, 98), (-.26, 72), (-.08, 100), (.10, 78), (.30, 96), (.50, 74), (.64, 100), (.80, 78), (.90, 90)):      # 上沿再散几条短的
        a_ = np.radians(a_ + rng.normal(0, 8)); L = rng.uniform(.26, .36)
        shoot(np.array([x * .96, env(x) - .12]), np.array([np.cos(a_), np.sin(a_)]), L, -.046)
    P = np.concatenate(m.P)
    lo, hi = P.min(0), P.max(0)
    k = np.array([2. / (hi[0] - lo[0]), 1., 2.5 / hi[2]])
    m.P = [(p - np.array([(lo[0] + hi[0]) / 2, 0, 0])) * k for p in m.P]
    m.P = [np.c_[p[:, 0], np.minimum(p[:, 1], -.004), np.maximum(p[:, 2], 0)] for p in m.P]
    return m, None


def disc(m, c, n, r, cell, mat, rng, nf, ao, g, sides=12, dish=.12, wave=.03, rot=None):
    """圆叶：中心低、边缘起伏的浅碟。"""
    n = unit(n)
    e = unit(np.cross(n, [.3, 1, .2])); f = np.cross(n, e)
    a = TAU * np.arange(sides) / sides + (rng.uniform(0, TAU) if rot is None else rot)
    p1, p2 = rng.uniform(0, TAU, 2)
    q = [np.zeros((1, 3))]
    uv = [np.zeros((1, 2))]
    for rr in (.52, 1.):
        w = wave * r * (np.sin(a * 3 + p1) + .6 * np.sin(a * 5 + p2)) * rr ** 2
        q.append((np.cos(a)[:, None] * e + np.sin(a)[:, None] * f) * r * rr + n * (dish * r * rr ** 1.6 + w)[:, None])
        uv.append(np.c_[np.cos(a), np.sin(a)] * rr * .5)
    V = c + np.vstack(q); q2 = np.vstack(uv)
    u0, v0, u1, v1 = cell_uv(cell, 1)
    UV = np.c_[u0 + (u1 - u0) * (q2[:, 0] + .5), v0 + (v1 - v0) * (q2[:, 1] + .5)]
    k = sides
    t = [(0, 1 + i, 1 + (i + 1) % k) for i in range(k)]
    t += [x for i in range(k) for x in ((1 + i, 1 + k + i, 1 + k + (i + 1) % k), (1 + i, 1 + k + (i + 1) % k, 1 + (i + 1) % k))]
    N = nf(V, n)
    m.add(V, N, UV, np.c_[ao(V), np.full(len(V), g), np.full(len(V), rng.random())], t, mat)


def stalk(m, a, b, r, bow, rng, g0=0., g1=.4, mat=GREEN, cell='gs_2', sides=4):
    """荷梗、花茎：用叶片渐变条上色的细管。"""
    t = np.linspace(0, 1, 4)[:, None]
    P = a + (b - a) * t + bow * (4 * t * (1 - t))
    u0, v0, u1, v1 = cell_uv(cell, 4)
    k = sides + 1
    an = TAU * np.arange(k) / sides
    N = np.c_[np.cos(an), np.sin(an), np.zeros(k)]
    V = np.vstack([p + N * r for p in P])
    UV = np.vstack([np.c_[u0 + (u1 - u0) * (.2 + .25 * np.arange(k) / sides), np.full(k, v0 + (v1 - v0) * (.15 + .5 * s))] for s in t[:, 0]])
    tr = [q for i in range(3) for j in range(sides) for q in ((i * k + j, i * k + j + 1, i * k + k + j + 1), (i * k + j, i * k + k + j + 1, i * k + k + j))]
    m.add(V, np.tile(N, (4, 1)), UV, np.c_[np.full(len(V), .85), np.repeat(g0 + (g1 - g0) * t[:, 0], k), np.zeros(len(V))], tr, mat)


def lotus_bloom(m, c, rng, R=.17, open_=1., rings=((8, 1.0, .92, 'lo_1'), (7, .92, .62, 'lo_1'), (6, .76, .36, 'lo_2'))):
    """荷花：三层花瓣，外层摊开、里层收拢，中间莲蓬。"""
    n0 = rng.uniform(0, TAU)
    for li, (n, sc, lean, cell) in enumerate(rings):
        for k in range(n):
            a = n0 + TAU * k / n + li * .4
            d = np.array([np.cos(a), np.sin(a), 0])
            L, w = R * sc * 1.12, R * sc * .62
            th = (lean * open_ + .06) * np.array([1.55, 1.15, .62])          # 每段与竖直的夹角，越往尖越立起来
            st = L / 3
            P = c + d * (.018 + np.r_[0, np.cumsum(np.sin(th))] * st)[:, None] + UP * (np.r_[0, np.cumsum(np.cos(th))] * st)[:, None]
            s = np.cross(UP, d)
            nf = lambda V, pc, d=d: unit(np.repeat((d * .55 + UP * .75)[None], len(V), 0))
            ribbon(m, P, s, np.array([w * .5, w * .95, w * 1.02, w * .80]), cell, FLOWER, nf, lambda V, N, pc: np.clip(.80 + (V[:, 2] - c[2]) * 1.6, .75, 1), lambda V: np.full(len(V), .4), rnd=.3)
    if open_ > .5:
        disc(m, c + UP * .035, UP, .046, 'lo_c', FLOWER, rng, lambda V, n: np.repeat(UP[None], len(V), 0), lambda V: np.ones(len(V)), .4, sides=8, dish=.0, wave=0.)


def lotus():
    """一组荷：浮叶贴水，立叶高低错开，两朵花一枝苞。原点在水面。"""
    rng = np.random.default_rng(seed_of('lotus') + 2)
    m = Mesh()
    one = lambda V: np.ones(len(V))
    flat = [(-.62, -.42, .40), (.30, -.72, .36), (.78, -.10, .34), (-.86, .34, .32), (.12, .10, .30), (.55, .66, .38), (-.28, .78, .35)]
    for i, (x, y, r) in enumerate(flat):
        disc(m, np.array([x, y, .012 + .006 * (i % 3)]), UP + rng.normal(0, .015, 3), r, 'lp_1', GREEN, rng, lambda V, n: np.repeat(UP[None], len(V), 0) + (V - V[0]) * .10, one, .10, sides=12, dish=.035, wave=.012)
    high = [(-.18, -.30, .42, .36, (-.25, -.5)), (.52, .22, .58, .40, (.4, -.25)), (-.50, .36, .66, .38, (-.45, -.10)), (.10, .62, .40, .30, (.1, -.3))]
    for x, y, h, r, (tx, ty) in high:
        c = np.array([x, y, h]); n = unit(np.array([tx, ty, 1.35]))
        disc(m, c, n, r, 'lp_1', GREEN, rng, lambda V, n: unit(np.repeat(n[None], len(V), 0) + (V - V[0]) * .9), one, .38, sides=12, dish=.20, wave=.050)
        stalk(m, np.array([x * .92, y * .92, -.02]), c + n * .01, .011, np.array([.03, .02, 0]), rng, g1=.38)
    for (x, y, h, o) in ((.06, -.22, .60, 1.), (-.22, .30, .84, .82)):
        b = np.array([x, y, h])
        stalk(m, np.array([x + .04, y + .03, -.02]), b, .011, np.array([-.03, .02, 0]), rng, g1=.42)
        lotus_bloom(m, b, rng, .185, o)
    b = np.array([.36, -.12, .72])
    stalk(m, np.array([.33, -.10, -.02]), b, .010, np.array([.03, .02, 0]), rng, g1=.42)
    lotus_bloom(m, b, rng, .15, .10, rings=((6, 1., .20, 'lo_2'), (3, .9, .05, 'lo_2')))
    P = np.concatenate(m.P)
    mid = (P.max(0) + P.min(0)) / 2
    m.P = [p - np.array([mid[0], mid[1], 0]) for p in m.P]
    return m, None


# ------------------------------------------------------------------ 盆栽
def pot(m, prof, kind, sides=22, soil=None, rings=True):
    """车削的花盆：prof=[(半径, 高)] 从盆底往上、翻过盆沿到内壁；soil=(半径, 高) 盖土面。"""
    prof = np.array(prof, float)
    a = TAU * np.arange(sides + 1) / sides
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(prof, axis=0).T))]; s = s / s[-1]
    k = sides + 1
    for i in range(len(prof) - 1):          # 每段自己的法线，折边清楚
        (r0, z0), (r1, z1) = prof[i], prof[i + 1]
        d = np.array([z1 - z0, -(r1 - r0)]); d = d / max(np.hypot(*d), 1e-9)
        V = np.vstack([np.c_[r0 * np.cos(a), r0 * np.sin(a), np.full(k, z0)], np.c_[r1 * np.cos(a), r1 * np.sin(a), np.full(k, z1)]])
        N = np.tile(np.c_[d[0] * np.cos(a), d[0] * np.sin(a), np.full(k, d[1])], (2, 1))
        # 竖向按高度取色带：misc 块里的横线落在盆沿下
        f = lambda z: np.clip(.98 - .9 * z / prof[:, 1].max(), 0, 1)
        UV = misc_uv(kind, np.tile(np.abs(((a / TAU * 2) % 1) * 2 - 1), 2), 1 - np.r_[np.full(k, f(z0)), np.full(k, f(z1))])
        inside = d[0] < -.3
        ao = np.r_[np.full(k, .66 if inside else .72 + .28 * min(1, z0 / .12)), np.full(k, .74 if inside else .72 + .28 * min(1, z1 / .12))]
        t = [q for j in range(sides) for q in ((j, j + 1, k + j + 1), (j, k + j + 1, k + j))]
        m.add(V, N, UV, np.c_[ao, np.zeros(2 * k), np.zeros(2 * k)], t, BARKM)
    if soil:
        r, z = soil
        V = np.vstack([[0, 0, z + .012], np.c_[r * np.cos(a[:-1]), r * np.sin(a[:-1]), np.full(sides, z)]])
        m.add(V, np.repeat(UP[None], len(V), 0), misc_uv('soil', .5 + .5 * np.r_[0, np.cos(a[:-1])], .5 + .5 * np.r_[0, np.sin(a[:-1])]),
              np.c_[np.r_[.9, np.full(sides, .70)], np.zeros(sides + 1), np.zeros(sides + 1)], [(0, 1 + j, 1 + (j + 1) % sides) for j in range(sides)], BARKM)


def potted_a():
    """白瓷盆里的龟背竹。"""
    rng = np.random.default_rng(seed_of('potted_a') + 1)
    m = Mesh()
    pot(m, [(.135, 0), (.150, .012), (.198, .30), (.212, .305), (.212, .352), (.200, .360), (.184, .350), (.178, .300)], 'white', soil=(.180, .315))
    n = 15
    for i in range(n):
        a = i * 2.39996 + .5
        t = i / (n - 1)
        o = np.array([np.cos(a), np.sin(a), 0])
        h = .50 + .47 * (1 - t) ** .8 + rng.normal(0, .02)
        rho = .06 + .17 * t ** .7
        b = np.array([o[0] * .05, o[1] * .05, .31]); e = np.array([o[0] * rho, o[1] * rho, h])
        stalk(m, b, e, .0085, o * .03 + UP * .03, rng, g1=.35, sides=3)
        L = rng.uniform(.29, .37) * (1 - .12 * (1 - t))
        P = np.array([e, e + o * L * .52 + UP * .02 * (1 - t), e + o * L * .88 - UP * L * (.28 + .30 * t)])
        nf = lambda V, pc, o=o: unit(np.repeat((UP * .95 + o * .35)[None], len(V), 0) + (V - np.array([0, 0, .55])) * .5)
        ribbon(m, P, np.cross(UP, o) + UP * rng.normal(0, .15), L * .86, 'mo_1', GREEN, nf, lambda V, N, pc: np.clip(.72 + .9 * (V[:, 2] - .45), .70, 1), lambda V: np.full(len(V), .30), rnd=rng.random(), gadd=.25, flip=bool(i % 2))
    return m, None


def potted_b():
    """陶盆橄榄树：细干、灰绿的圆冠。"""
    rng = np.random.default_rng(seed_of('potted_b'))
    m = Mesh()
    pot(m, [(.130, 0), (.142, .012), (.190, .27), (.214, .272), (.216, .335), (.202, .345), (.186, .335), (.180, .29)], 'terracotta', soil=(.182, .302))
    T = catmull([(0, 0, .30), (.015, .01, .52), (-.02, .0, .78), (.01, .0, 1.05), (.0, .0, 1.22)], 8)
    c = np.array([[0, 0, 1.20], [.15, .04, 1.08], [-.14, .07, 1.10], [.02, -.15, 1.06], [.03, .13, 1.27]]); r = np.array([.21, .19, .19, .19, .16])
    crown = Crown(c, r, 1.5, .85, lo=.64, bias=.25, whole=.6, stiff=.7)
    bones = Bones(T, .020, own=.5)
    for i in range(1, 5):
        bones.grow(c[i], rng, levels=(0,), lo=.55, hi=.95, up=.4, n=5, wob=.04)
    bones.solve(tip=.004)
    bones.mesh(m, 'brown', crown, rng, sides=lambda r_: 6 if r_ > .014 else 3, wraps=1)
    foliage(m, crown, GREEN, rng, lambda *_: 'ol_1', .20, 700, bottom=.9, inner_r=.1)
    return fit_h(m, 1.5)


def potted_c():
    """蓝釉浅盆里的天竺葵和蕨叶。"""
    rng = np.random.default_rng(seed_of('potted_c') + 3)
    m = Mesh()
    pot(m, [(.150, 0), (.165, .010), (.236, .15), (.250, .152), (.252, .192), (.238, .200), (.220, .192), (.215, .155)], 'blue', soil=(.218, .166))
    nf = lambda V, pc: unit(V - np.array([0, 0, .10]) + UP * .1)
    ao = lambda V, N, pc: np.clip(.68 + 1.3 * (V[:, 2] - .20), .66, 1)
    gf = lambda V: np.clip((V[:, 2] - .16) * .9, 0, .4)
    for i in range(12):
        a = i * TAU / 12 + rng.normal(0, .1)
        o = np.array([np.cos(a), np.sin(a), 0])
        L = rng.uniform(.27, .34)
        P = np.array([o * .06 + UP * .17, o * (.06 + L * .55) + UP * (.17 + L * .55), o * (.06 + L * .98) + UP * (.17 + L * (.42 + .2 * (i % 2)))])
        ribbon(m, P, np.cross(UP, o), .125, 'fr_a', FLOWER, nf, ao, gf, rnd=rng.random(), gadd=.2, flip=bool(i % 2))
    c, r = [], []
    for i in range(8):
        a = i * 2.39996
        rho = .150 * np.sqrt(i / 7)
        p = np.array([rho * np.cos(a), rho * np.sin(a), .455 - .50 * rho ** 1.1 + rng.normal(0, .018)])
        stalk(m, np.array([p[0] * .4, p[1] * .4, .17]), p, .006, np.zeros(3), rng, g1=.3, sides=3, mat=FLOWER, cell='bl_a')
        c.append(p); r.append(rng.uniform(.066, .080))
    crown = Crown(c, r, .55, .2, lo=.86, bias=.35, whole=.4, flat=.4, stiff=.5)
    foliage(m, crown, FLOWER, rng, lambda *_: 'gr_1', .105, 420, inner=0, bottom=.3, bury=.7, tilt=.25, up=.5)
    return m, None


def fit_h(m, H):
    k = H / np.concatenate(m.P)[:, 2].max()
    m.P = [p * k for p in m.P]
    return m, None


# id: (函数, 碰撞体, 树干半径或 None)。catalog 的 size 由网格实测
ASSETS = {
    'sakura_a': (sakura_a, 'cylinder', .32), 'sakura_b': (sakura_b, 'cylinder', .42), 'sakura_c': (sakura_c, 'cylinder', .28),
    'sakura_young': (sakura_young, 'cylinder', .36), 'sakura_big': (sakura_big, 'cylinder', .68),
    'tree_green_a': (tree_green_a, 'cylinder', .24), 'tree_green_b': (tree_green_b, 'cylinder', .22),
    'pine': (pine, 'cylinder', .36), 'ginkgo': (ginkgo, 'cylinder', .18), 'maple': (maple, 'cylinder', .24), 'willow': (willow, 'cylinder', .36),
    'bamboo': (bamboo, 'cylinder', .60),
    'bush_round': (bush_round, 'cylinder', .42), 'hedge': (hedge, 'box', None),
    'flowers_a': (flowers_a, 'none', None), 'flowers_b': (flowers_b, 'none', None), 'grass': (grass, 'none', None),
    'wisteria': (wisteria, 'none', None), 'ivy': (ivy, 'none', None), 'lotus': (lotus, 'none', None),
    'potted_a': (potted_a, 'cylinder', .21), 'potted_b': (potted_b, 'cylinder', .22), 'potted_c': (potted_c, 'cylinder', .25),
}

if __name__ == '__main__':
    import sys, time
    ids = sys.argv[1].split(',') if len(sys.argv) > 1 else list(ASSETS)
    for i in ids:
        t = time.time()
        m, f = ASSETS[i][0]()
        a = m.arrays()
        s = np.ptp(a['P'], 0)
        mats = sorted(set(a['M']))
        print(f"{i:14s} {len(a['T']):5d} 面 (皮 {m.tris(BARKM)})  far {f.tris() if f else 0:3d}  宽{s[0]:.2f} 深{s[1]:.2f} 高{s[2]:.2f} minz{a['P'][:, 2].min():.3f}  {mats}  {time.time() - t:.1f}s")
