"""建筑构件。局部坐标：立面在 y=0，朝外是 -Y，x 向右（面对立面看），z 向上。"""
import math
import numpy as np
from geo import *
from mat import W, D, R, G, P, I, SG, L, F, WN, glass, aspect
from geo import Strip

V3 = lambda *a: np.array(a, float)


# ---------------------------------------------------------------- 墙与洞口
def wall(g, x0, x1, z0, z1, S, holes=(), y=0., t=.14, fit=None, rows=True, rev=None, ao=1., extra=()):
    """带洞口的墙板。holes: [(x0,x1,z0,z1)]；fit=(z0,z1) 决定抹灰条带映射到哪一段。"""
    xs = {x0, x1}; zs = {z0, z1}
    for h in holes: xs |= {max(x0, h[0]), min(x1, h[1])}; zs |= {max(z0, h[2]), min(z1, h[3])}
    f0, f1 = fit or (z0, z1)
    if S.wrap:
        k = math.floor((z0 - f0) / S.h) * S.h + f0
        while k < z1:
            if k > z0 + .03: zs.add(k)
            k += S.h
    if rows and z1 - z0 > 1.6: zs |= {z0 + .42, z1 - .42}
    zs |= set(extra)
    def clean(s):
        o = []
        for v in sorted(s):
            if not o or v - o[-1] > .004: o.append(v)
        return o
    xs, zs = clean(xs), clean(zs); m = len(xs)
    v = [(a, y, b) for b in zs for a in xs]; F_, A, B = [], [], []; off = g.rng.random() * S.ulen
    for j in range(len(zs) - 1):
        for i in range(m - 1):
            cx, cz = (xs[i] + xs[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2
            if any(h[0] < cx < h[1] and h[2] < cz < h[3] for h in holes): continue
            F_.append([j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i]); A.append([xs[i], xs[i + 1], xs[i + 1], xs[i]])
            if S.wrap: b0 = (zs[j] + 1e-6 - f0) % S.h; b1 = b0 + zs[j + 1] - zs[j]
            else: b0, b1 = (zs[j] - f0) / (f1 - f0) * S.h, (zs[j + 1] - f0) / (f1 - f0) * S.h
            B.append([b0, b0, b1, b1])
    if not F_: return
    A = np.array(A) + off; B = np.clip(np.array(B), 0, S.h)
    uv = np.stack([A / S.ulen, S.v0 + (S.v1 - S.v0) * B / S.h], -1); g.add(v, F_, uv, S.mat, False, ao)
    rv = rev or S
    if t:
        for a, b, c, d in holes:
            a, b, c, d = max(a, x0), min(b, x1), max(c, z0), min(d, z1)
            g.quad((a, y, d), (a, y, c), (a, y + t, c), (a, y + t, d), rv, ao=.86); g.quad((b, y, c), (b, y, d), (b, y + t, d), (b, y + t, c), rv, ao=.86)
            g.quad((a, y + t, d), (b, y + t, d), (b, y, d), (a, y, d), rv, ao=.74)
            if c > z0 + .01: g.quad((a, y, c), (b, y, c), (b, y + t, c), (a, y + t, c), rv, ao=.95)


def rim(g, x0, x1, z0, z1, w, y0, y1, S, bottom=True, out=0., thick=True):
    """矩形框：正面、内侧、外侧。y0 为前沿，y1 为内侧深度，out 为外侧收到的 y。"""
    o = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]; i = [(x0 + w, z0 + (w if bottom else 0)), (x1 - w, z0 + (w if bottom else 0)), (x1 - w, z1 - w), (x0 + w, z1 - w)]; Q, A = [], []
    for k in range(4):
        if k == 0 and not bottom: continue
        a, b = o[k], o[(k + 1) % 4]; c, d = i[(k + 1) % 4], i[k]
        Q.append([(a[0], y0, a[1]), (b[0], y0, b[1]), (c[0], y0, c[1]), (d[0], y0, d[1])]); A.append(1.)
        if k or thick: Q.append([(d[0], y0, d[1]), (c[0], y0, c[1]), (c[0], y1, c[1]), (d[0], y1, d[1])]); A.append(.85)
        if out is not None and abs(out - y0) > .004: Q.append([(a[0], out, a[1]), (b[0], out, b[1]), (b[0], y0, b[1]), (a[0], y0, a[1])]); A.append(.95)
    g.quads(Q, S, A)


def bars(g, B, S, hor=False, back=False, ao=1.):
    """细条做成三棱柱：B 同 boxes 的写法，尖朝外 (-Y)。back 时补上背面。"""
    B = np.asarray(B, float)
    if B.size == 0: return
    a, y0, b, c, y1, d = B.T; Q = []; st_ = lambda *p: np.stack([np.stack(np.broadcast_arrays(*v), -1) for v in p], 1)
    if hor: m = (b + d) / 2; Q = [st_((a, y1, b), (c, y1, b), (c, y0, m), (a, y0, m)), st_((a, y0, m), (c, y0, m), (c, y1, d), (a, y1, d))] + ([st_((c, y1, b), (a, y1, b), (a, y1, d), (c, y1, d))] if back else [])
    else: m = (a + c) / 2; Q = [st_((a, y1, b), (m, y0, b), (m, y0, d), (a, y1, d)), st_((m, y0, b), (c, y1, b), (c, y1, d), (m, y0, d))] + ([st_((c, y1, b), (a, y1, b), (a, y1, d), (c, y1, d))] if back else [])
    g.quads(np.concatenate(Q), S, ao)


def pane(g, x0, x1, z0, z1, y, cell, r=None):
    """窗面：按洞口比例裁切图块，不拉伸。"""
    w, h = x1 - x0, z1 - z0; k = w / h; S = WN(cell)
    if k < 1: c = (1 - k) / 2; S = S.sub(c, 0, 1 - c, 1)
    else: c = (1 - 1 / k); S = S.sub(0, c * .3, 1, 1 - c * .7)
    g.quad((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), S, rnd=r, ao=.96)


CELLS = [0, 1, 3, 4, 5, 6, 7, 8, 9, 11, 13, 14, 15]


def window(g, x0, x1, z0, z1, style='plain', S=None, t=.14, cell=None, q=2, lit=None, sill=True):
    S = S or D('beam_d'); w, h = x1 - x0, z1 - z0; r = float(g.rng.random()) if lit is None else lit
    if cell is None: cell = (2 if g.rng.random() < .6 else 12) if style in ('lat', 'grid', 'step') and g.rng.random() < .7 else CELLS[int(g.rng.integers(len(CELLS)))]
    pane(g, x0, x1, z0, z1, t - .015, cell, r)
    if q > 1: rim(g, x0 - .06, x1 + .06, z0 - .02, z1 + .06, .075, -.035, t - .015, S)
    else: rim(g, x0, x1, z0, z1, .065, .0, t - .015, S, out=None, thick=False)
    y0, y1 = .03, t - .015
    if style == 'plain': bars(g, [[(x0 + x1) / 2 - .028, .045, z0, (x0 + x1) / 2 + .028, y1, z1]], S); q > 1 and g.boxes([[x0, .06, z0 + h * .62, x1, y1, z0 + h * .62 + .035]], S, 'yzZ')
    elif style == 'lat':
        n = max(4, int(round(w / (.13 if q > 1 else .24)))); xs = x0 + (np.arange(1, n) / n) * w; bars(g, [[x - .021, y0, z0, x + .021, y1 - .05, z1] for x in xs], S); q > 1 and bars(g, [[x0, y0 + .02, z0 + h * k - .018, x1, y1 - .04, z0 + h * k + .018] for k in (.3, .7)], S, True)
    elif style == 'grid':
        n = max(2, int(round(w / (.32 if q > 1 else .42)))); m = max(2, int(round(h / (.34 if q > 1 else .55)))); bars(g, [[x0 + w * k / n - .019, y0, z0, x0 + w * k / n + .019, y1 - .05, z1] for k in range(1, n)], S); bars(g, [[x0, y0 + .01, z0 + h * k / m - .019, x1, y1 - .05, z0 + h * k / m + .019] for k in range(1, m)], S, True)
    elif style == 'step':                                   # 步步锦：两圈方框加短棂
        B = []
        for k in (.16, .32): a, b, c, d = x0 + w * k, x1 - w * k, z0 + h * k * .9, z1 - h * k * .9; B += [[a, y0, c, a + .03, y1 - .05, d], [b - .03, y0, c, b, y1 - .05, d], [a + .03, y0, c, b - .03, y1 - .05, c + .03], [a + .03, y0, d - .03, b - .03, y1 - .05, d]]
        for u in (.33, .67): B += [[x0 + w * u - .013, y0, z0, x0 + w * u + .013, y1 - .05, z0 + h * .144], [x0 + w * u - .013, y0, z1 - h * .144, x0 + w * u + .013, y1 - .05, z1]]
        for u in (.33, .67): B += [[x0, y0, z0 + h * u - .013, x0 + w * .16, y1 - .05, z0 + h * u + .013], [x1 - w * .16, y0, z0 + h * u - .013, x1, y1 - .05, z0 + h * u + .013]]
        g.boxes(B, S, 'yxXzZ')
    elif style == 'shut':                                   # 外开百叶窗扇
        g.boxes([[(x0 + x1) / 2 - .022, .055, z0, (x0 + x1) / 2 + .022, y1, z1]], S, 'yxX')
        for s in (-1, 1):
            hx = x0 - .07 if s < 0 else x1 + .07; sw = w / 2 * .98
            with g.at(hx, -.05, 0, rz=(-.30 if s < 0 else .30) * (1 + .5 * g.rng.random())):
                a, b = (-sw, 0) if s < 0 else (0, sw); g.boxes([[a, -.035, z0, b, 0, z1]], S, 'yYxXZz'); n = 7 if q > 1 else 4; g.boxes([[a + .05, -.052, z0 + .08 + (h - .16) * k / n, b - .05, -.03, z0 + .08 + (h - .16) * (k + .55) / n] for k in range(n)], S, 'yzZ')
    if sill: g.bx(x0 - .12, -.12, z0 - .085, x1 + .12, .0, z0 - .005, S, bev=.012 if q > 1 else 0, skip='Y' if q > 1 or z0 > 2.4 else 'Yz')


def cage(g, x0, x1, z0, z1, d=.42, col='mosq', pots=True, step=.17):
    """防盗窗花架：细铁条笼子，底板放花盆。"""
    S = P(col); n = max(4, int((x1 - x0) / step)); X = np.linspace(x0, x1, n + 1); r = .009 if step < .2 else .012
    B = [[x - r, -d, z0, x + r, -d + 2 * r, z1] for x in X]; B += [[x0, -d, z, x1, -d + .02, z + .022] for z in (z0, (z0 + z1) / 2, z1 - .02)]
    bars(g, [[b[0] - .002, b[1] - .004, b[2], b[3] + .002, b[4], b[5]] for b in B[:n + 1]], S); bars(g, B[n + 1:], S, True); g.boxes([[x - r, -d, z, x + r, 0, z + .02] for x in (x0, x1) for z in (z0, (z0 + z1) / 2, z1 - .02)], S, 'xX'); g.bx(x0, -d, z0 - .034, x1, 0, z0 - .008, S, skip='Y')
    if pots:
        k = int((x1 - x0) / .34)
        for i in range(k):
            if g.rng.random() < .75: pot(g, x0 + (i + .5) * (x1 - x0) / k, -d * .5, z0, .09 + .03 * g.rng.random(), kind=None, q=1)


# ---------------------------------------------------------------- 植物与花盆
POTC = ['terra', 'clay', 'white', 'blue', 'stone2', 'jade', 'peach', 'navy']


def cards(g, x, y, z, w, h, name, n=2, wind=.6, rot=None, sag=0.):
    """交叉的镂空片，双面各一层（错开 6 毫米）。"""
    S = F(name); r0 = g.rng.random() * math.pi if rot is None else rot
    for k in range(n):
        a = r0 + math.pi * k / n; c, s = math.cos(a) * w / 2, math.sin(a) * w / 2; nx, ny = -math.sin(a) * .003, math.cos(a) * .003
        for f in (1, -1): v = [(x - c * f + nx * f * -1, y - s * f + ny * f * -1, z), (x + c * f + nx * f * -1, y + s * f + ny * f * -1, z), (x + c * f + nx * f * -1, y + s * f + ny * f * -1, z + h), (x - c * f + nx * f * -1, y - s * f + ny * f * -1, z + h)]; u0, v0, u1, v1 = S.r; g.add(v, [[0, 1, 2, 3]], [[(u0, v0), (u1, v0), (u1, v1), (u0, v1)] if f > 0 else [(u1, v0), (u0, v0), (u0, v1), (u1, v1)]], S.mat, False, (.72, .72, 1, 1), (0, 0, wind, wind))


def pot(g, x, y, z, r=.13, kind=None, col=None, q=2, h=None):
    """花盆 + 植物。kind: bush bush2 azalea grass flowers cactus"""
    c = col or POTC[int(g.rng.integers(len(POTC)))]; h = h or r * 1.7
    if q > 1: g.lathe([(r * .68, 0), (r * .95, h * .82), (r * 1.08, h * .84), (r * 1.08, h), (r * .86, h)], 8, P(c), True, x, y, z); g.disc(x, y, z + h * .9, r * .88, 8, P('wood3'), ao=.7)
    else: g.lathe([(r * .70, 0), (r * 1.05, h)], 6, P(c), True, x, y, z); g.disc(x, y, z + h * .92, r * 1.0, 6, P('wood3'), ao=.7)
    k = kind or ['bush', 'bush2', 'azalea', 'flowers', 'grass', 'bush'][int(g.rng.integers(6))]; s = r * (2.6 + g.rng.random() * 1.6)
    if k == 'cactus': g.cyl(x, y, z + h * .9, r * .42, r * 1.7, 7, P('leaf'), r2=r * .34, bev=r * .2)
    else: cards(g, x, y, z + h * .82, s * 1.25, s * {'flowers': .95, 'grass': .8}.get(k, 1.05), k, 2)


def planter(g, x0, x1, y0, y1, z, kind='azalea', S=None, h=.26):
    S = S or D('beam_w'); g.bx(x0, y0, z, x1, y1, z + h, S, bev=.012, skip='zZ' if z < 1.2 else 'Z'); g.quad((x0 + .02, y0 + .02, z + h * .82), (x1 - .02, y0 + .02, z + h * .82), (x1 - .02, y1 - .02, z + h * .82), (x0 + .02, y1 - .02, z + h * .82), P('wood3'), ao=.7)
    n = max(1, int((x1 - x0) / .42))
    for i in range(n): cards(g, x0 + (i + .5) * (x1 - x0) / n, (y0 + y1) / 2, z + h * .75, .55, .42, kind, 2)


# ---------------------------------------------------------------- 瓦屋面
def tiles(g, fn, xs, top, bot, col='grey', m=1, rw=.075, rh=.075, cap=True, tri=False, ribs=True, drip=True, ao=1.):
    """fn(x, t)->(...,3) 曲面；xs 为瓦垄位置；top/bot 为每条垄沿坡的起止距离。t 自脊向檐增大。"""
    xs = np.asarray(xs, float); n = len(xs) - 1; top = np.broadcast_to(np.asarray(top, float), n + 1); bot = np.broadcast_to(np.asarray(bot, float), n + 1)
    Sp, Sr, Se = R(col + '_pan'), R(col + '_rib'), R(col + '_ridge'); K = np.linspace(0, 1, m + 1)
    T_ = top[None] + (bot - top)[None] * K[:, None]; X = np.broadcast_to(xs[None], T_.shape); Q = fn(X, T_)                       # (m+1, n+1, 3)
    idx = lambda k, i: k * (n + 1) + i
    k, i = np.meshgrid(np.arange(m), np.arange(n), indexing='ij'); k, i = k.ravel(), i.ravel()
    F_ = np.stack([idx(k, i), idx(k + 1, i), idx(k + 1, i + 1), idx(k, i + 1)], 1); a = np.stack([T_[k, i], T_[k + 1, i], T_[k + 1, i + 1], T_[k, i + 1]], 1); o = g.rng.random()
    vv = np.where(np.array([1, 1, 0, 0], bool)[None], Sp.v0, Sp.v1); g.add(Q.reshape(-1, 3), F_, np.stack([a / Sp.ulen + o, np.broadcast_to(vv, a.shape)], -1), Sp.mat, False, ao)
    e = 1e-3; d = fn(X, T_ + e) - fn(X, T_ - e); d /= np.linalg.norm(d, axis=2)[..., None]; r = fn(X + e, T_) - fn(X - e, T_); r /= np.linalg.norm(r, axis=2)[..., None]; nn = np.cross(d, r); nn /= np.linalg.norm(nn, axis=2)[..., None]
    if ribs:
        prof = [(-rw, -.006), (0, rh), (rw, -.006)] if tri else [(-rw, -.006), (-rw * .55, rh), (rw * .55, rh), (rw, -.006)]; p = len(prof); ext = np.where(K[:, None, None] == 1, .035, 0.)
        V = np.stack([Q + r * a_ + nn * b_ + d * ext for a_, b_ in prof], 2)                              # (m+1, n+1, p, 3)
        keep = np.where(bot - top > .12)[0]; id3 = lambda k, i, j: (k * (n + 1) + i) * p + j; F_, A, B = [], [], []
        L_ = np.linspace(0, 1, p)
        for j in range(p - 1):
            k, i = np.meshgrid(np.arange(m), keep, indexing='ij'); k, i = k.ravel(), i.ravel(); F_.append(np.stack([id3(k, i, j), id3(k + 1, i, j), id3(k + 1, i, j + 1), id3(k, i, j + 1)], 1)); A.append(np.stack([T_[k, i], T_[k + 1, i], T_[k + 1, i], T_[k, i]], 1)); B.append(np.broadcast_to([L_[j], L_[j], L_[j + 1], L_[j + 1]], (len(k), 4)))
        A = np.concatenate(A); B = np.concatenate(B); g.add(V.reshape(-1, 3), np.concatenate(F_), np.stack([A / Sr.ulen + o, Sr.v0 + (Sr.v1 - Sr.v0) * B], -1), Sr.mat, False, ao)
        if cap:                                             # 瓦当：略大于瓦垄的圆片
            c = Q[-1][keep] + d[-1][keep] * .04; rr, n_ = r[-1][keep], nn[-1][keep]; ang = np.arange(6) * TAU / 6 + TAU / 12; Rr = rw * 1.12
            v = c[:, None] + rr[:, None] * (np.cos(ang) * Rr)[None, :, None] + n_[:, None] * (np.sin(ang) * Rr + rh * .18)[None, :, None]; f0 = np.array([[0, 1, 2, 3], [0, 3, 4, 5]]); f = (np.arange(len(keep))[:, None, None] * 6 + f0[None]).reshape(-1, 4)
            uv = np.stack([np.broadcast_to(.5 + .02 * np.cos(ang), (len(keep), 6)).ravel(), np.broadcast_to(Se.v0 + (Se.v1 - Se.v0) * (.5 + .3 * np.sin(ang)), (len(keep), 6)).ravel()], 1); g.add(v.reshape(-1, 3), f, uv, Se.mat, False, ao)
    if drip:                                                # 檐口滴水
        a_, b_ = Q[-1][:-1], Q[-1][1:]; dn = np.array([0, 0, -.075]); v = np.stack([a_ + dn, b_ + dn, b_, a_], 1).reshape(-1, 3); f = np.arange(n)[:, None] * 4 + np.arange(4)[None]; u = np.stack([np.stack([xs[:-1], xs[1:], xs[1:], xs[:-1]], 1) / Se.ulen, np.broadcast_to([Se.v0, Se.v0, Se.v0 + (Se.v1 - Se.v0) * .3, Se.v0 + (Se.v1 - Se.v0) * .3], (n, 4))], -1); g.add(v, f, u, Se.mat, False, ao)


def ridge(g, a, b, col='grey', w=.13, h=.24, ends=True, z=0.):
    """正脊：从 a 到 b（局部坐标点），两头收一块脊头。"""
    a, b = np.array(a, float), np.array(b, float); prof = [(w, -.05), (w, h * .62), (w * .62, h), (-w * .62, h), (-w, h * .62), (-w, -.05)] if ends else [(w, -.05), (w * .8, h), (-w * .8, h), (-w, -.05)]
    d = b - a; g.sweep(prof, [a, b], R(col + '_ridge'), cap=True)
    if ends:
        ang = math.atan2(d[1], d[0])
        for p, s in ((a, -1), (b, 1)):
            with g.at(*p, rz=ang if s > 0 else ang + math.pi): g.bx(-.10, -w * 1.18, -.08, .07, w * 1.18, h * 1.28, R(col + '_ridge'), bev=.03, skip='z')


def flatslope(g, fn, x0, x1, L_, col, caps=True):
    """整片画好瓦垄的坡面：两垄一条，檐口可加一排瓦当。"""
    S = R(col + '_sheet'); n = max(1, int(round((x1 - x0) / S.h))); xs = np.linspace(x0, x1, n + 1); a, b = fn(xs, np.zeros(n + 1)), fn(xs, np.full(n + 1, L_)); o = g.rng.random(); Q = np.stack([b[:-1], b[1:], a[1:], a[:-1]], 1); lu = L_ / S.ulen
    uv = np.stack([np.broadcast_to([lu + o, lu + o, o, o], (n, 4)), np.broadcast_to([S.v0, S.v1, S.v1, S.v0], (n, 4))], -1); g.add(Q.reshape(-1, 3), np.arange(4 * n).reshape(n, 4), uv, S.mat)
    dn = np.array([0, 0, -.075]); Se = R(col + '_ridge'); g.quad(b[0] + dn, b[-1] + dn, b[-1], b[0], Strip(Se.mat, Se.v0, Se.v0 + (Se.v1 - Se.v0) * .3, .08, Se.ulen, False))
    if caps:
        x2 = np.linspace(x0, x1, 2 * n + 1)[:-1] + (x1 - x0) / (4 * n) * 1.56; c = fn(x2, np.full(len(x2), L_ + .02)); r = .078; ang = np.arange(5) * TAU / 5 + TAU / 20; V = c[:, None] + np.stack([np.cos(ang) * r * np.sign(fn(np.array([1.]), np.array([0.]))[0, 0] - fn(np.array([0.]), np.array([0.]))[0, 0]), np.zeros(5), np.sin(ang) * r + .02], -1)[None]; m = len(x2)
        Fc = (np.arange(m)[:, None, None] * 5 + np.array([[0, 1, 2], [0, 2, 3], [0, 3, 4]])[None]).reshape(-1, 3); g.add(V.reshape(-1, 3), Fc, np.stack([np.full(5 * m, .5), np.full(5 * m, Se.v0 + (Se.v1 - Se.v0) * .6)], 1), Se.mat)


def eave_xs(x0, x1, sp): n = max(2, int(round((x1 - x0) / sp))); return np.linspace(x0, x1, n + 1)


def gable(g, x0, x1, y0, y1, ze, pitch, ov=.6, os_=.32, col='grey', wallS=None, wood=None, sp=.34, q=2, vent=True, hideL=False, hideR=False, m=1, paint=True):
    """双坡瓦顶，屋脊平行 x。ze 为檐口处墙顶高。返回脊高。"""
    wood = wood or D('beam_d'); tp = math.tan(rad(pitch)); c, s = math.cos(rad(pitch)), math.sin(rad(pitch)); ym = (y0 + y1) / 2; zr = ze + (ym - y0) * tp + .10; Lr = ((ym - y0) + ov) / c; oL, oR = os_ if hasattr(os_, '__len__') else (os_, os_); X0, X1 = x0 - oL, x1 + oR
    xs = eave_xs(X0, X1, sp)
    for sg in (-1, 1):
        def fn(x, t, sg=sg): return np.stack([x if sg < 0 else (X0 + X1) - x, ym + sg * t * c, zr - t * s], -1)
        back = sg > 0
        if q < 2 or paint: flatslope(g, fn, X0, X1, Lr, col, caps=q > 0 and not back)
        else: tiles(g, fn, xs, .02, Lr, col, m, cap=not back, tri=back, rw=.078 if sp < .45 else .09)
        ey = ym + sg * Lr * c; ez = zr - Lr * s; wy = ym + sg * (ym - y0); wz = ze + .10 - .13          # 檐板与檐底
        a, b = (X0, X1) if sg < 0 else (X1, X0)
        g.quad((a, ey - sg * .012, ez - .20), (b, ey - sg * .012, ez - .20), (b, ey - sg * .012, ez - .008), (a, ey - sg * .012, ez - .008), wood); g.quad((a, wy, wz), (b, wy, wz), (b, ey - sg * .012, ez - .20), (a, ey - sg * .012, ez - .20), D('soffit'), ao=.72)
        for a, b in ([(X0, X1)] if not wallS else [(X0, x0)] * (not hideL and oL > .08) + [(x1, X1)] * (not hideR and oR > .08)):     # 屋面底
            p = [(a, wy, wz), (b, wy, wz), (b, ym, zr - .10), (a, ym, zr - .10)]; g.quad(*(p[::-1] if sg < 0 else p), D('soffit'), ao=.74)
    ridge(g, (X0 - .02, ym, zr - .02), (X1 + .02, ym, zr - .02), col, ends=q > 1)
    for on, x, X, sx in ((not hideL, x0, X0, -1), (not hideR, x1, X1, 1)):
        if not on: continue
        if wallS:                                           # 山墙三角
            p = [(y0, ze - 6e-4), (y1, ze - 6e-4), (ym, zr - .10)] if sx > 0 else [(y1, ze - 6e-4), (y0, ze - 6e-4), (ym, zr - .10)]; tri = [(x, a, b) for a, b in p]; H = zr - ze; A = np.array([[0, y1 - y0, (y1 - y0) / 2]]); B = np.array([[0, 0, H]]); Sx = wallS
            uv = np.stack([A / Sx.ulen + .3, Sx.v0 + (Sx.v1 - Sx.v0) * (np.clip(B / (Sx.h if Sx.h > H else H), 0, 1) * .8 + .15)], -1); g.add(tri, [[0, 1, 2]], uv, Sx.mat)
        if vent and q > 0 and H_ok(zr - ze):                # 山花通风窗
            with g.at(x, ym, ze + (zr - ze) * .30, rz=math.pi / 2 if sx > 0 else -math.pi / 2): g.boxes([[-.24, -.05, 0, .24, .0, .34]], wood, 'yxXZz' if q > 1 else 'yZ'); g.boxes([[-.19, -.065, .05 + k * .09, .19, -.05, .09 + k * .09] for k in range(3)], D('beam_l'), 'yzZ' if q > 1 else 'y')
        for sg in (-1, 1):                                  # 博风板
            Lb = Lr + .02; p0 = V3(X + sx * (.005 if sg > 0 else 0), ym, zr + .038); d = V3(0, sg * c, -s); n = V3(0, sg * s, c); o = V3(sx * .035, 0, 0); a = p0 - n * .02; b = a + d * Lb; e, f = a - n * .20, b - n * .17
            q4 = [e + o, f + o, b + o, a + o]; q5 = [f - o, e - o, a - o, b - o]
            if sx * sg < 0: q4 = [f + o, e + o, a + o, b + o]; q5 = [e - o, f - o, b - o, a - o]
            g.quad(*q4, wood); g.quad(*q5, wood, ao=.8); u = [f - o, f + o, e + o, e - o]; g.quad(*(u if sx * sg > 0 else u[::-1]), wood, ao=.8)
            top = [a - o, b - o, b + o, a + o]; g.quad(*(top if sx * sg < 0 else top[::-1]), R(col + '_rib')); g.quad(*([f - o, f + o, b + o, b - o] if sx * sg < 0 else [f + o, f - o, b - o, b + o]), wood)
    return zr


def H_ok(h): return h > .9


def shed_roof(g, x0, x1, y0, y1, z0, z1, kind='tin_b', th=.05, wood=None, step=.32):
    """铁皮单坡：y0 处高 z0，y1 处高 z1（y0 在前）。波纹板 + 边框。"""
    S = D(kind); P4 = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z1), (x0, y1, z1)]; w = x1 - x0; n = max(3, int(w / step)); xs = np.linspace(x0, x1, n + 1)
    v, f, uv = [], [], []; off = g.rng.random()
    for i in range(n):                                      # 浅浅的折起，侧光下有起伏
        a, b = xs[i], xs[i + 1]; m = (a + b) / 2; k = len(v); v += [(a, y0, z0), (m, y0, z0 + .03), (b, y0, z0), (a, y1, z1), (m, y1, z1 + .03), (b, y1, z1)]
        for p, r in ((0, 1), (1, 2)): f.append([k + p, k + r, k + 3 + r, k + 3 + p]); ua, ub = (v[k + p][0]) / S.ulen + off, (v[k + r][0]) / S.ulen + off; uv.append([(ua, S.v0), (ub, S.v0), (ub, S.v1), (ua, S.v1)])
    if z1 < z0 and y1 < y0: f = [q[::-1] for q in f]; uv = [q[::-1] for q in uv]
    g.add(v, f, uv, S.mat); wd = wood or D('beam_d')
    g.quad((x0, y1, z1 - th), (x1, y1, z1 - th), (x1, y0, z0 - th), (x0, y0, z0 - th), D('soffit'), ao=.7)
    for a, b, za, zb, e in (((x0, y0), (x1, y0), z0, z0, .032), ((x1, y0), (x1, y1), z0, z1, .012), ((x1, y1), (x0, y1), z1, z1, .032), ((x0, y1), (x0, y0), z1, z0, .012)): g.quad((*a, za - th), (*b, zb - th), (*b, zb + e), (*a, za + e), wd)


def pent(g, x0, x1, z, depth=.95, drop=.38, col='grey', wood=None, sp=.34, q=2, brackets=True):
    """披檐：贴墙的单坡瓦檐，z 为贴墙处瓦面高。"""
    wood = wood or D('beam_d'); L_ = math.hypot(depth, drop); c, s = depth / L_, drop / L_; fn = lambda x, t: np.stack([x, -t * c, z - t * s], -1)
    if q > 1: tiles(g, fn, eave_xs(x0, x1, sp), .0, L_, col)
    else: flatslope(g, fn, x0, x1, L_, col, caps=q > 0)
    ey, ez = -depth, z - drop; g.quad((x0, ey + .012, ez - .16), (x1, ey + .012, ez - .16), (x1, ey + .012, ez - .008), (x0, ey + .012, ez - .008), wood); g.quad((x0, 0, z - .20), (x1, 0, z - .20), (x1, ey + .012, ez - .16), (x0, ey + .012, ez - .16), D('soffit'), ao=.68)
    for x, sg in ((x0, -1), (x1, 1)):                       # 端头封板
        p = [(x, 0, z - .2), (x, ey + .012, ez - .16), (x, ey + .006, ez), (x, 0, z)]; g.quad(*(p if sg < 0 else [p[1], p[0], p[3], p[2]]), wood)
    g.bx(x0, -.10, z - .02, x1, .0, z + .11, R(col + '_ridge'), skip='zY')
    if brackets and q > 0:
        n = max(2, int(round((x1 - x0) / (1.9 if q > 1 else 3.2))) + 1)
        for x in np.linspace(x0 + .12, x1 - .12, n): g.bx(x - .045, -depth * .78, ez - .14, x + .045, 0, ez - .04, wood, skip='YZ'); g.tube([(x, -depth * .62, ez - .10), (x, -.02, ez - .62)], .035, 4, wood)


def tin_awning(g, x0, x1, z, depth=1.0, drop=.28, kind='tin_b', q=2):
    shed_roof(g, x0, x1, -depth, 0, z - drop, z, kind, step=.32 if q > 1 else .7)
    for x in np.linspace(x0 + .1, x1 - .1, max(2, int((x1 - x0) / 2) + 1)): g.tube([(x, -depth * .85, z - drop * .9 - .06), (x, -.01, z - .62)], .016, 4, P('iron'))


def cloth_awning(g, x0, x1, z, depth=1.1, drop=.42, tex='st_red', val=.26, q=2):
    """布雨棚：两根支杆、弧形布面、波浪垂边。"""
    S = I(tex); w = x1 - x0; reps = max(1, int(round(w / 1.8)))
    for r in range(reps):
        a, b = x0 + w * r / reps, x0 + w * (r + 1) / reps
        g.sheet(lambda u, v: (a + (b - a) * u, -depth * (1 - v), z - drop * (1 - v) - .05 * math.sin(math.pi * v)), 2 if q > 1 else 1, 3 if q > 1 else 2, S, lambda u, v: .12 * math.sin(math.pi * v), W=1, H=1, two=.02)
        n = 8; h = (b - a) / n                              # 垂边：每条一片，下缘收圆
        Sx = S.r; v, f, uv = [], [], []
        for k in range(n):
            xa, xb = a + h * k, a + h * (k + 1); y = -depth - .004; zt = z - drop; pts = [(xa, zt), (xa, zt - val * .66), (xa + h * .22, zt - val * .93), (xa + h * .5, zt - val), (xb - h * .22, zt - val * .93), (xb, zt - val * .66), (xb, zt)] if q > 1 else [(xa, zt), (xa, zt - val * .7), (xa + h * .5, zt - val), (xb, zt - val * .7), (xb, zt)]; m = len(v); K = len(pts) - 1
            u0 = Sx[0] + (Sx[2] - Sx[0]) * (k + .1) / n; u1 = Sx[0] + (Sx[2] - Sx[0]) * (k + .9) / n; vv = (Sx[1] + Sx[3]) / 2
            v += [(p[0], y, p[1]) for p in pts]; f += [[m, m + i, m + i + 1] for i in range(1, K)]; uv += [[(u0 if v[j][0] < (xa + xb) / 2 else u1, vv) for j in (m, m + i, m + i + 1)] for i in range(1, K)]
        wd = np.array([max(0, (zt - p[2]) / val) * .5 for p in v]); g.add(v, f, uv, S.mat, False, .95, wd); g.add([(p[0], p[1] + .014, p[2]) for p in v], [q_[::-1] for q_ in f], [q_[::-1] for q_ in uv], S.mat, False, .8, wd)
    for x in (x0 + .03, x1 - .03): g.tube([(x, -depth, z - drop - .02), (x, 0, z - drop - .16)], .014, 4, P('steel2'))
    g.tube([(x0, -depth, z - drop), (x1, -depth, z - drop)], .016, 4, P('steel2')); g.bx(x0, -.136, z - .06, x1, 0, z + .084, P('steel2'), skip='Y')


# ---------------------------------------------------------------- 招牌、暖帘、灯
def sign_board(g, x, z, w, name, y=-.10, th=.07, S=None, h=None, tilt=0., r=None, back=False):
    """横招牌：木框或金属框包着图面，按图块比例定高。"""
    h = h or w / aspect(name); S = S or D('beam_d'); r = .85 + .14 * g.rng.random() if r is None else r
    with g.at(x, y, z, rx=tilt):
        g.boxes([[-w / 2 - .03, 0, -h / 2 - .03, w / 2 + .03, th, h / 2 + .03]], S, 'xXzZ'); g.quad((-w / 2 - .03, 0, -h / 2 - .03), (w / 2 + .03, 0, -h / 2 - .03), (w / 2 + .03, 0, h / 2 + .03), (-w / 2 - .03, 0, h / 2 + .03), S); back and g.quad((w / 2 + .03, th, -h / 2 - .03), (-w / 2 - .03, th, -h / 2 - .03), (-w / 2 - .03, th, h / 2 + .03), (w / 2 + .03, th, h / 2 + .03), S, ao=.85)
        g.quad((-w / 2, -.012, -h / 2), (w / 2, -.012, -h / 2), (w / 2, -.012, h / 2), (-w / 2, -.012, h / 2), SG(name), rnd=r)
    return h


def blade(g, x, z, name, w=.5, y0=-.16, S=None, r=None, arm=True):
    """挑出的竖招牌，两面有字。x 为墙上位置，z 为底边。"""
    h = w / aspect(name); S = S or P('iron'); t = .055; r = .85 + .14 * g.rng.random() if r is None else r; ya, yb = y0 - w, y0
    g.boxes([[x - t, ya - .02, z - .02, x + t, yb + .02, z + h + .02]], S, 'yYzZxX'); N = SG(name)
    g.quad((x + t + .008, ya, z), (x + t + .008, yb, z), (x + t + .008, yb, z + h), (x + t + .008, ya, z + h), N, rnd=r); g.quad((x - t - .008, yb, z), (x - t - .008, ya, z), (x - t - .008, ya, z + h), (x - t - .008, yb, z + h), N, rnd=r)
    if arm:
        for k in (.12, .88): g.boxes([[x - .018, yb, z + h * k - .018, x + .018, 0, z + h * k + .018]], S, 'xXzZ')
        g.tube([(x, ya + .05, z + h + .02), (x, 0, z + h + .32)], .010, 4, S)
    return h


def noren(g, x0, x1, z, h, name, panels=3, y=-.03, rod=True, wind=.5):
    """暖帘：开衩的几片布，轻微起伏。"""
    S = I(name); w = (x1 - x0) / panels; gap = .018
    for k in range(panels):
        a = x0 + w * k + gap / 2; b = a + w - gap; ph = g.rng.random() * 6; sub = S.sub(k / panels + .004, 0, (k + 1) / panels - .004, 1)
        g.sheet(lambda u, v: (a + (b - a) * u, y - .035 * math.sin(u * 5.2 + ph) * (1 - v) - .02 * (1 - v), z - h * (1 - v)), 3, 2, sub, lambda u, v: wind * (1 - v), W=1, H=1, two=.014)
    if rod: g.tube([(x0 - .08, y, z + .012), (x1 + .08, y, z + .012)], .016, 5, D('beam_w'), cap=True)


def lantern(g, x, y, z, r=.17, h=.42, name='ln_fu', n=10, cap='black', tassel=False, rnd=.95):
    """纸灯笼：z 为顶端吊点。"""
    S = L(name); p = [(r * .52, 0), (r * .86, h * .13), (r, h * .34), (r, h * .66), (r * .86, h * .87), (r * .52, h)] if n > 10 else [(r * .55, 0), (r * .92, h * .19), (r, h * .5), (r * .92, h * .81), (r * .55, h)] if n > 8 else [(r * .55, 0), (r * .96, h * .24), (r * .96, h * .76), (r * .55, h)]
    g.lathe(p, n, S, True, x, y, z - h - .05, rnd=rnd, a0=g.rng.random() * .4); c = P(cap); m = 8 if r > .2 else 6
    g.cyl(x, y, z - h - .085, r * .57, .04, m, c, cap='b') if n > 6 else g.disc(x, y, z - h - .052, r * .55, m, c, up=False); g.cyl(x, y, z - .055, r * .57, .045, m, c, cap='t'); g.tube([(x, y, z - .01), (x, y, z + .06)], .006, 3, P('iron'))
    if tassel: g.cyl(x, y, z - h - .30, .022, .21, 4, P('gold'), r2=.012, cap='')


def bulb(g, x, y, z, r=.045, col='bulb', drop=.0, top=None):
    """灯泡：z 为灯泡中心。"""
    if top is not None: g.tube([(x, y, z + r), (x, y, top)], .006, 3, P('black'))
    g.cyl(x, y, z + r * .75, r * .5, r * .9, 5, P('black'), cap='t'); g.lathe([(.001, -r), (r * .75, -r * .62), (r, 0), (r * .72, r * .62), (r * .45, r * .85)], 6, L(col), True, x, y, z, rnd=.95)


def cone_lamp(g, x, y, z, r=.17, col='black', top=None, lampc='warm', n=9):
    """搪瓷罩灯：z 为罩口。"""
    g.lathe([(r, 0), (r * .42, r * .62), (r * .24, r * .9)], n, P(col), True, x, y, z); g.lathe([(r * .24, r * .84), (r * .40, r * .58), (r * .97, .004)], n, P('white'), True, x, y, z, ao=.9); g.disc(x, y, z + r * .9, r * .24, n, P(col)); g.lathe([(.001, -.02), (r * .3, .03), (r * .34, r * .4)], 6 if n > 7 else 5, L(lampc), True, x, y, z, rnd=.95)
    if top is not None: g.tube([(x, y, z + r * .9), (x, y, top)], .007, 3, P('black'))


# ---------------------------------------------------------------- 门、铺面
def door(g, x, w, h, kind='wood', S=None, y=.10, z=0., step=True, handle='r', hinge=0.):
    """单扇门：框、门扇、把手、门槛石。"""
    S = S or D('beam_d'); a, b = x - w / 2, x + w / 2; rim(g, a - .07, b + .07, z, z + h + .07, .07, -.045, y, S, bottom=False)
    with g.at(a if handle == 'r' else b, y - .012, 0, rz=hinge): o = 0 if handle == 'r' else -w; g.quad((o, 0, z + .03), (o + w, 0, z + .03), (o + w, 0, z + h), (o, 0, z + h), I('dr_' + kind)); hx = o + (w - .10 if handle == 'r' else .10); g.boxes([[hx - .016, -.05, z + .92, hx + .016, 0, z + 1.12]], P('brass'), 'yxXzZ')
    if step: g.bx(a - .16, -.34, z - .02, b + .16, .02, z + .055, W('ashlar'), skip='zY')


def latticed(g, x0, x1, z0, z1, S, y=.10, leaf=.86, q=2, open_=None, lit=.9, sill=True):
    """木格推拉门一排。"""
    n = max(2, int(round((x1 - x0) / leaf))); w = (x1 - x0) / n; rim(g, x0 - .06, x1 + .06, z0, z1 + .06, .07, -.04, y + .05, S, bottom=False)
    for i in range(n):
        a = x0 + w * i; b = a + w; yy = y - .035 * (i % 2)
        if open_ is not None and i == open_: a += w * .55; b += w * .55; yy = y + .02; niche(g, x0 + w * i - .03, x0 + w * i + w * .55 + .03, z0 + .01, z1 - .01, .9, 'sh_jar', y=y + .055)
        zb = z0 + .74; rim(g, a, b, z0 + .03, z1, .055, yy - .02, yy + .02, S, out=None, thick=False); g.quad((a + .05, yy, z0 + .06), (b - .05, yy, z0 + .06), (b - .05, yy, zb), (a + .05, yy, zb), S, ao=.92); q > 1 and g.boxes([[a + .11, yy - .016, z0 + .15, b - .11, yy, zb - .10]], S, 'yxXZ')
        g.boxes([[a + .05, yy - .02, zb, b - .05, yy + .01, zb + .06]], S, 'yZz'); pane(g, a + .05, b - .05, zb + .06, z1 - .05, yy + .008, 2 if (i + n) % 3 else 12, lit)
        if q > 1: m = 3; bars(g, [[a + .05 + (w - .1) * k / (m + 1) - .012, yy - .016, zb + .06, a + .05 + (w - .1) * k / (m + 1) + .012, yy + .006, z1 - .05] for k in range(1, m + 1)], S); bars(g, [[a + .05, yy - .014, zb + .06 + (z1 - zb - .11) * k / 5 - .012, b - .05, yy + .006, zb + .06 + (z1 - zb - .11) * k / 5 + .012] for k in range(1, 5)], S, True)
        g.boxes([[(b - .10) if i % 2 == 0 else (a + .07), yy - .03, z0 + .92, (b - .07) if i % 2 == 0 else (a + .10), yy - .02, z0 + 1.10]], P('brass'), 'yxXZz')
    sill and g.bx(x0 - .10, -.22, z0 - .02, x1 + .10, .03, z0 + .05, W('ashlar'), bev=.012, skip='zY')


def glassfront(g, x0, x1, z0, z1, S, base='brick', shelf_='sh_jar', depth=.75, goods=None, y=.06, q=2, lampc='warm'):
    """玻璃橱窗：矮墙、窗台、棂条、里面有货架背板、搁板和灯。"""
    zb = z0 + .55; w = x1 - x0; wall(g, x0, x1, z0, zb, W(base), rows=False, t=0); g.bx(x0 - .03, -.10, zb - .02, x1 + .03, y + .02, zb + .05, S, bev=.012, skip='Y')
    r = float(.9); a = 1.4; h = z1 - zb; n = max(1, int(round(w / (h * a))))
    for i in range(n): g.quad((x0 + w * i / n, y + depth, zb), (x0 + w * (i + 1) / n, y + depth, zb), (x0 + w * (i + 1) / n, y + depth, z1), (x0 + w * i / n, y + depth, z1), I(shelf_).sub(0, 0, min(1, w / n / (h * a)), 1), ao=.92)
    g.quad((x0, y, zb + .047), (x1, y, zb + .047), (x1, y + depth, zb + .047), (x0, y + depth, zb + .047), D('beam_l'), ao=.86); g.quad((x0, y + depth, z1), (x1, y + depth, z1), (x1, y, z1), (x0, y, z1), P('offwhite'), ao=.75); g.quad((x0, y, zb), (x0, y + depth, zb), (x0, y + depth, z1), (x0, y, z1), P('offwhite'), ao=.8); g.quad((x1, y + depth, zb), (x1, y, zb), (x1, y, z1), (x1, y + depth, z1), P('offwhite'), ao=.8)
    g.boxes([[x0 + .2, y + depth * .3, z1 - .03, x1 - .2, y + depth * .3 + .07, z1 - .005]], L(lampc), 'yYzxX', rnd=.95)
    if goods: goods(g, x0 + .1, x1 - .1, y + .12, y + depth - .1, zb + .055)
    rim(g, x0, x1, zb + .05, z1, .055, -.03, y + .05, S); m = max(1, int(round(w / 1.15))); g.boxes([[x0 + w * k / m - .022, -.02, zb + .05, x0 + w * k / m + .022, y + .04, z1] for k in range(1, m)], S, 'yxX')
    g.quad((x0 + .05, y - .02, zb + .10), (x1 - .05, y - .02, zb + .10), (x1 - .05, y - .02, z1 - .05), (x0 + .05, y - .02, z1 - .05), glass())


def shutterfront(g, x0, x1, z0, z1, S, open_=0., art=None, y=.12):
    """卷帘门：帘片、导轨、卷轴箱、底杆把手；open_ 为拉起比例。"""
    zo = z0 + (z1 - z0) * open_; w = x1 - x0; Sh = D('shutter')
    if art: g.quad((x0, y, zo), (x1, y, zo), (x1, y, z1), (x0, y, z1), I(art).sub(0, 0, 1, 1), ao=.96)
    else:
        for za in np.arange(zo, z1, 1.2): zb = min(z1, za + 1.2); g.quad((x0, y, za), (x1, y, za), (x1, y, zb), (x0, y, zb), Strip(Sh.mat, Sh.v0, Sh.v0 + (Sh.v1 - Sh.v0) * (zb - za) / 1.2, zb - za, Sh.ulen))
    g.boxes([[x0, y - .03, zo, x1, y + .01, zo + .07]], P('steel2'), 'yzZ'); g.boxes([[(x0 + x1) / 2 - .12, y - .055, zo + .02, (x0 + x1) / 2 + .12, y - .03, zo + .05]], P('iron'), 'yxXzZ')
    g.boxes([[x0 - .05, -.02, z0, x0 + .02, y + .02, z1], [x1 - .02, -.02, z0, x1 + .05, y + .02, z1]], P('steel2'), 'yxX'); g.bx(x0 - .06, -.14, z1 - .02, x1 + .06, y, z1 + .26, P('steel'), bev=.02, skip='Y')
    if open_ > .05: niche(g, x0, x1, z0, zo, 1.0, 'sh_snack', y=y + .01)


def niche(g, x0, x1, z0, z1, depth, back='sh_jar', y=.0, side='warm', lampc='warm', floor='beam_w', rows=1):
    """敞开的铺面内里：后墙货架、侧墙、顶、地、吊灯。"""
    w = x1 - x0; h = z1 - z0; k = max(1, int(round(w / (h * 1.4)))); a = min(1, (w / k) / (h * 1.4))
    for i in range(k): g.quad((x0 + w * i / k, y + depth, z0), (x0 + w * (i + 1) / k, y + depth, z0), (x0 + w * (i + 1) / k, y + depth, z1), (x0 + w * i / k, y + depth, z1), I(back).sub(0, 0, a, 1), ao=.86)
    Sx = D(side); Sx = Strip(Sx.mat, Sx.v0, Sx.v1, Sx.h, Sx.ulen, False) if Sx.wrap else Sx
    for xx, s in ((x0, 1), (x1, -1)):
        zs = np.arange(z0, z1 - .01, 1.0)
        for za in zs: zb = min(z1, za + 1.0); p = [(xx, y, za), (xx, y + depth, za), (xx, y + depth, zb), (xx, y, zb)]; g.quad(*(p if s > 0 else [p[1], p[0], p[3], p[2]]), Sx, ao=(.95, .7, .7, .9) if s > 0 else (.7, .95, .9, .7))
    g.quad((x0, y, z0), (x1, y, z0), (x1, y + depth, z0), (x0, y + depth, z0), G('slab') if floor == 'slab' else D(floor), ao=(.95, .95, .7, .7)); g.quad((x0, y + depth, z1), (x1, y + depth, z1), (x1, y, z1), (x0, y, z1), D('soffit'), ao=.7)


def crate(g, x, y, z, w=.55, d=.4, h=.3, rz=0., label=None, col='crate', q=1, fill=None):
    """木条箱：四壁板条、角柱、底；fill 为 (色, 数量) 装一层圆果。"""
    S = D(col) if col in ('crate', 'warm', 'dark') else P(col)
    with g.at(x, y, z, rz=rz):
        t = .025; gr = 'x' if col in ('crate',) else None; g.boxes([[-w / 2, -d / 2, 0, w / 2, -d / 2 + t, h], [-w / 2, d / 2 - t, 0, w / 2, d / 2, h]], S, 'xXyYZ', grain=gr); g.boxes([[-w / 2, -d / 2 + t, 0, -w / 2 + t, d / 2 - t, h], [w / 2 - t, -d / 2 + t, 0, w / 2, d / 2 - t, h]], S, 'xXZ', grain=gr)
        g.quad((-w / 2 + t, -d / 2 + t, h * (.72 if fill else .15)), (w / 2 - t, -d / 2 + t, h * (.72 if fill else .15)), (w / 2 - t, d / 2 - t, h * (.72 if fill else .15)), (-w / 2 + t, d / 2 - t, h * (.72 if fill else .15)), P('wood3'), ao=.6)
        if label: g.quad((-w * .32, -d / 2 - .006, h * .2), (w * .32, -d / 2 - .006, h * .2), (w * .32, -d / 2 - .006, h * .85), (-w * .32, -d / 2 - .006, h * .85), I(label))
        if fill: balls(g, -w / 2 + .06, w / 2 - .06, -d / 2 + .06, d / 2 - .06, h * .72, *fill)


def ball(g, x, y, z, r, S, n=6, sq=1., ao=1.): g.lathe([(r * .55, r * .2 * sq), (r * .98, r * .75 * sq), (r * .9, r * 1.35 * sq), (r * .45, r * 1.86 * sq), (.001, r * 2 * sq)] if r > .03 else [(r * .8, r * .3 * sq), (r * .95, r * 1.2 * sq), (.001, r * 2 * sq)], n, S, True, x, y, z, ao=ao)


def balls(g, x0, x1, y0, y1, z, col, r=.05, jitter=.25, n=5):
    nx, ny = max(1, int((x1 - x0) / (r * 1.95))), max(1, int((y1 - y0) / (r * 1.95))); cs = col if isinstance(col, (list, tuple)) else [col]
    with g.record() as s: s.lathe([(r * .9, r * .5), (r, r * .95), (r * .72, r * 1.65), (.001, r * 1.95)], n, P(cs[0]), True)
    subs = [s]
    for c in cs[1:]:
        with g.record() as t: t.lathe([(r * .9, r * .5), (r, r * .95), (r * .72, r * 1.65), (.001, r * 1.95)], n, P(c), True)
        subs.append(t)
    ms = [[] for _ in subs]
    for i in range(nx):
        for j in range(ny): ms[int(g.rng.integers(len(subs)))].append(T(x0 + (i + .5) * (x1 - x0) / nx + g.rng.uniform(-1, 1) * r * jitter, y0 + (j + .5) * (y1 - y0) / ny + g.rng.uniform(-1, 1) * r * jitter, z + g.rng.uniform(-.3, .3) * r))
    for s, m in zip(subs, ms): g.stamp(s, m)


# ---------------------------------------------------------------- 墙上零碎
def downpipe(g, x, z0, z1, y=-.07, col='steel2', kick=True, r=.04, q=1):
    P_ = [(x, y, z1), (x, y, z0 + .26)] + ([(x, y - .13, z0 + .08)] if kick else [(x, y, z0)]) if kick else [(x, y, z1), (x, y, z0)]; g.tube(P_, r, 6 if q > 1 else 5, P(col))
    zs = np.arange(z0 + .7, z1 - .2, 1.5 if q > 1 else 2.4); len(zs) and g.boxes([[x - r - .02, y - r - .012, z, x + r + .02, 0, z + .04] for z in zs], P('iron'), 'yZ')


def gutter(g, x0, x1, y, z, col='steel2'):
    g.sweep([(.0, .07), (.0, 0), (.055, -.045), (.11, 0), (.11, .07)], [(x0, y, z), (x1, y, z)], P(col)); g.quad((x0, y - .11, z + .035), (x1, y - .11, z + .035), (x1, y, z + .035), (x0, y, z + .035), P(col), ao=.6)


def ac_bracket(g, x, z, w=.8, q=1):
    """空调外机架子和铜管套。"""
    g.boxes([[x + s * w * .32 - .015, -.42, z - .035, x + s * w * .32 + .015, 0, z] for s in (-1, 1)], P('iron'), 'xXyz')
    if q > 1: [g.tube([(x + s * w * .32, -.36, z - .02), (x + s * w * .32, 0, z - .30)], .01, 3, P('iron')) for s in (-1, 1)]
    g.tube([(x + w * .46, -.14, z + .14), (x + w * .60, -.05, z + .20), (x + w * .60, .0, z + .60)], .024, 4, P('offwhite'))


def meter(g, x, z, n=1):
    X = np.array([x + i * .30 for i in range(n)]); g.boxes([[a - .12, -.12, z, a + .12, 0, z + .34] for a in X], P('grey1'), 'yxXZ'); [g.quad((a - .09, -.123, z + .09), (a + .09, -.123, z + .09), (a + .09, -.123, z + .27), (a - .09, -.123, z + .27), I('meter')) for a in X]; g.boxes([[a - .012, -.035, z + .34, a + .012, 0, z + 1.0] for a in X], P('grey3'), 'yxX')


def mailbox(g, x, z, col='red2'): g.boxes([[x - .15, -.13, z, x + .15, 0, z + .24]], P(col), 'yxXz'); g.boxes([[x - .10, -.136, z + .15, x + .10, -.128, z + .175]], P('black'), 'y'); g.boxes([[x - .17, -.155, z + .24, x + .17, 0, z + .265]], P(col), 'yxXZz')


def vent_hood(g, x, z, w=.34): g.boxes([[x - w / 2, -.18, z, x + w / 2, 0, z + w * .8]], P('steel'), 'yxXZz'); g.boxes([[x - w * .4, -.185, z + .04 + k * .07, x + w * .4, -.17, z + .075 + k * .07] for k in range(3)], P('iron'), 'y')


def gaspipe(g, x, z0, z1, x2=None): g.tube([(x, -.045, z0), (x, -.045, z1)] + ([(x2, -.045, z1)] if x2 is not None else []), .018, 4, P('yolk'))


def cables(g, x0, x1, z, n=2, sag=.06, q=1):
    for k in range(n if q > 1 else 1): zz = z + k * .05; m = 4; g.tube([(x0 + (x1 - x0) * i / m, -.025 - .008 * k, zz - sag * (i % 2)) for i in range(m + 1)], .010, 3, P('black' if k != 1 else 'grey3'))


def clothes(g, x, y, z, kind, col, wind=.7, s=1.):
    """晾着的衣物：剪影双面片。z 为挂点高。"""
    sh = dict(tee=[(-.23, 0), (-.40, -.13), (-.33, -.27), (-.22, -.20), (-.22, -.62), (.22, -.62), (.22, -.20), (.33, -.27), (.40, -.13), (.23, 0), (.08, -.05), (-.08, -.05)], towel=[(-.2, 0), (-.2, -.72), (.2, -.72), (.2, 0)], pants=[(-.19, 0), (-.23, -.84), (-.05, -.84), (0, -.26), (.05, -.84), (.23, -.84), (.19, 0)], sheet=[(-.62, 0), (-.62, -.98), (.62, -.98), (.62, 0)], sock=[(-.05, 0), (-.05, -.18), (-.13, -.24), (-.10, -.29), (.05, -.26), (.05, 0)], dress=[(-.12, 0), (-.16, -.28), (-.34, -.86), (.34, -.86), (.16, -.28), (.12, 0)], apron=[(-.10, 0), (-.12, -.2), (-.26, -.28), (-.24, -.74), (.24, -.74), (.26, -.28), (.12, -.2), (.10, 0)])[kind]
    p = np.array(sh) * s; S = I(col) if col.startswith(('cl_', 'st_')) else P(col); f = np.array(earclip(p)); a, b = p[:, 0] - p[:, 0].min(), p[:, 1] - p[:, 1].min(); A, B = a.max(), b.max(); uv = S.uv(a[None], b[None], np.array([[A]]), np.array([[B]]), g.rng)[0]; bow = lambda q: .04 * np.sin(q[:, 0] * 7 + g.rng.random()) * (-q[:, 1] / B)
    if area2(p) < 0: f = f[:, ::-1]
    wd = -p[:, 1] / B * wind; yy = y + bow(p)
    g.add(np.column_stack([x + p[:, 0], yy - .008, z + p[:, 1]]), f, uv, S.mat, False, .97, wd); g.add(np.column_stack([x + p[:, 0], yy + .008, z + p[:, 1]]), f[:, ::-1], uv, S.mat, False, .9, wd)


CLO = [('tee', 'white'), ('tee', 'sky'), ('tee', 'pink'), ('towel', 'st_blue'), ('towel', 'st_pink'), ('pants', 'denim'), ('sheet', 'cl_flower'), ('sheet', 'white'), ('dress', 'mango'), ('tee', 'cl_wave'), ('sock', 'red'), ('sock', 'white'), ('towel', 'yellow'), ('pants', 'grey3'), ('apron', 'green'), ('dress', 'violet'), ('tee', 'coral'), ('sheet', 'st_green')]
CW = dict(tee=.82, towel=.46, pants=.50, sheet=1.30, sock=.22, dress=.72, apron=.58)


def laundry(g, x0, x1, y, z, pole=True, dens=.8):
    """晾衣杆 + 衣物。"""
    if pole: g.tube([(x0, y, z + .02), (x1, y, z + .02)], .015, 5, P('mustard' if g.rng.random() < .5 else 'steel'), cap=True)
    x = x0 + .12
    while x < x1 - .3:
        k, c = CLO[int(g.rng.integers(len(CLO)))]; w = CW[k]
        if x + w > x1 - .05: x += .15; k, c, w = 'towel', 'white', .46
        if x + w > x1: break
        if g.rng.random() < dens: clothes(g, x + w / 2, y, z, k, c)
        x += w + .06


def balcony(g, x0, x1, z, d=.95, kind='wood', S=None, q=2, lau=True, pots=2):
    """阳台：底板、挑梁、栏杆、晾衣杆、花盆。z 为楼板面。"""
    S = S or D('beam_d'); g.bx(x0, -d, z - .12, x1, 0, z, S, bev=.015, skip='Y')
    for x in np.linspace(x0 + .15, x1 - .15, max(2, int((x1 - x0) / 1.6) + 1)): g.bx(x - .05, -d + .08, z - .24, x + .05, 0, z - .12, S, skip='YZ'); q > 1 and g.tube([(x, -d * .7, z - .2), (x, 0, z - .72)], .03, 4, S)
    h = .95
    if kind == 'iron':
        SS_ = P('iron'); n = int((x1 - x0) / (.13 if q > 1 else .23)); bars(g, [[x - .011, -d + .016, z, x + .011, -d + .036, z + h] for x in np.linspace(x0 + .02, x1 - .02, n + 1)], SS_, back=True); g.boxes([[x0, -d + .005, z + h, x1, -d + .05, z + h + .035], [x0, -d + .012, z + .08, x1, -d + .04, z + .10]], SS_, 'yYzZxX' if q > 1 else 'yZz')
        for x in (x0, x1 - .03): g.boxes([[x, -d + .05, z + h, x + .03, 0, z + h + .035]], SS_, 'xXzZ'); m = max(3, int(d / (.16 if q > 1 else .3))); g.boxes([[x + .008, y, z, x + .022, y + .014, z + h] for y in np.linspace(-d + .1, -.1, m)], SS_, 'xXyY')
    else:
        g.boxes([[x0, -d, z + h, x1, -d + .07, z + h + .06], [x0, -d + .01, z + .10, x1, -d + .05, z + .15]], S, 'yYzZxX'); [g.boxes([[x, -d + .07, z + h, x + .07, 0, z + h + .06]], S, 'xXzZ') for x in (x0, x1 - .07)]
        n = max(3, int((x1 - x0) / (.16 if q > 1 else .34))); bars(g, [[x - .024, -d + .005, z, x + .024, -d + .045, z + h] for x in np.linspace(x0 + .1, x1 - .1, n)], S, back=True); g.boxes([[x - .008, -d - .008, z, x + .088, -d + .088, z + h + .12] for x in (x0, x1 - .08)], S, 'xXyYZ')
        for x in (x0 + .02, x1 - .05): g.boxes([[x, y, z, x + .03, y + .03, z + h] for y in np.linspace(-d + .16, -.12, max(2, int(d / .22)))], S, 'xXyY')
    if lau:
        yy = -d - .18 if g.rng.random() < .5 else -d + .3; zz = z + 2.0; [g.boxes([[x - .015, yy - .02, zz - .02, x + .015, 0, zz + .02]], P('iron'), 'xXzZy') for x in (x0 + .2, x1 - .2)]; laundry(g, x0 + .1, x1 - .1, yy, zz, dens=.8 if q > 1 else .5)
    for k in range(pots if q > 1 else min(pots, 1)): pot(g, x0 + .22 + g.rng.random() * (x1 - x0 - .44), -d + .22, z, .12, q=1)


# ---------------------------------------------------------------- 屋顶上的东西
def water_tank(g, x, y, z, kind='steel', r=.55, h=1.2):
    if kind == 'steel':
        for a in np.arange(4) * TAU / 4 + .78: g.boxes([[x + r * .75 * math.cos(a) - .03, y + r * .75 * math.sin(a) - .03, z, x + r * .75 * math.cos(a) + .03, y + r * .75 * math.sin(a) + .03, z + .55]], P('iron'), 'xXyY')
        g.lathe([(r * .9, .55), (r, .6), (r, .6 + h * .48), (r * 1.04, .6 + h * .5), (r, .6 + h * .52), (r, .6 + h), (r * .2, .6 + h * 1.24)], 10, P('steel'), True, x, y, z); g.cyl(x, y, z + .6 + h * 1.24, r * .2, .06, 8, P('steel2')); g.tube([(x + r, y, z + .75), (x + r + .15, y, z + .75), (x + r + .15, y, z)], .025, 5, P('steel2'))
    else: g.lathe([(r * .8, 0), (r, .06), (r * .98, h * .33), (r * 1.02, h * .36), (r, h * .8), (r * .5, h * .98)], 10, P('blue' if kind == 'blue' else 'tarp'), True, x, y, z, capt=True); g.cyl(x, y, z + h * .97, r * .32, .07, 8, P('navy'))


def antenna(g, x, y, z, h=1.7):
    g.tube([(x, y, z), (x, y, z + h)], .018, 3, P('steel2')); a = g.rng.random() * 3; c, s = math.cos(a), math.sin(a); g.tube([(x - .5 * c, y - .5 * s, z + h * .93), (x + .5 * c, y + .5 * s, z + h * .93)], .011, 4, P('steel2')); [g.tube([(x + k * c + w * s, y + k * s - w * c, z + h * .93), (x + k * c - w * s, y + k * s + w * c, z + h * .93)], .008, 3, P('steel2')) for k, w in ((-.45, .34), (-.2, .28), (.05, .24), (.28, .2), (.46, .16))]


def skylight(g, x, y, z, w=.7, d=.9): g.bx(x - w / 2, y - d / 2, z, x + w / 2, y + d / 2, z + .16, P('iron'), bev=.02, skip='z'); g.quad((x - w / 2 + .06, y - d / 2 + .06, z + .165), (x + w / 2 - .06, y - d / 2 + .06, z + .165), (x + w / 2 - .06, y + d / 2 - .06, z + .165), (x - w / 2 + .06, y + d / 2 - .06, z + .165), WN(15), rnd=.8)
