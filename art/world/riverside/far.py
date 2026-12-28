"""远看用的简模（不超过 6000 面，一个网格 Far）：粗网格地形配一张从近景模型正上方抄下来的底色图，加上认得出轮廓的几样东西。"""
import math
import multiprocessing as mp

import numpy as np
from PIL import Image

import bake
import landmark as lm
import paint as tx
import plan as pl
import river as rv
from kit import A, PI, TAU, Part, arc, norm, rad, rx, rz

X0, X1, Y0, Y1 = -73., 88., -73., 73.
XS = [-73, -66, -58.5, -52, -45, -38, -31, -24, -17, -10, -4, 4, 10, 14, 18, 22, 26, 30, 33, 36.5, 40, 43.5, 47, 47.8, 51, 54.5, 58, 61.4, 64.7, 66.2, 69, 71.9, 72.2, 76, 80, 83.5, 83.8, 85.42]
YS = [-73, -67.5, -61.9, -61.2, -55, -49, -43, -37, -31, -25, -19, -13.5, -9.7, -9.2, -4.6, 0, 4.6, 9.2, 9.7, 13.5, 18.3, 18.7, 24, 29, 34.8, 35.2, 41, 47, 54, 61.2, 61.9, 67.5, 73]
_b = _l = None


def top(x, y):
    """地面或水面的高度。"""
    z = pl.height(x, y); return np.maximum(np.where(pl.pond(x, y) < -.3, np.maximum(z, -.22), z), pl.WATER)


def _row(js):
    out = []; n, m, zt = _row.a
    for j in js:
        y = Y1 - (j + .5) * (Y1 - Y0) / m; r = np.zeros((n, 7))
        for i in range(n):
            x = X0 + (i + .5) * (X1 - X0) / n; o = (x, y, zt[j, i]); h = _b.ray_cast(o, (0, 0, -1), 6.); r[i, 0] = -1
            if h[0] is None: h = _b.ray_cast((x, y, o[2] + 1.3), (0, 0, -1), 6.)        # 台阶、墙头比设计标高高的地方，抬高一点再看
            if h[0] is not None: r[i, :4] = h[2], *h[0]
            r[i, 4] = -1; k = _l.ray_cast(o, (0, 0, -1), 6.)
            if k[0] is not None and (h[0] is None or k[0].z > h[0].z): r[i, 4:] = k[2], k[0].x, k[0].y
        out.append((j, r))
    return out


def _bary(T, p):
    a, b, c = T[:, 0, :2], T[:, 1, :2], T[:, 2, :2]; v0, v1, v2 = b - a, c - a, p - a; d = v0[:, 0] * v1[:, 1] - v1[:, 0] * v0[:, 1]; d = np.where(np.abs(d) < 1e-9, 1e-9, d); v = (v2[:, 0] * v1[:, 1] - v1[:, 0] * v2[:, 1]) / d; w = (v0[:, 0] * v2[:, 1] - v2[:, 0] * v0[:, 1]) / d; return np.clip(np.stack([1 - v - w, v, w], 1), 0, 1)


def groundmap(d, tex, n=1024, m=1024):
    """从正上方往下看近景模型，把地面颜色抄成一张图。平铺贴图先缩到一格一像素再取，免得花。"""
    global _b, _l
    ks = {v[0]: (k, v[2]) for k, v in tx.MATS.items()}; mats = d['mats']; leaf = np.array([q.endswith('_leaf') for q in mats])[d['M']]; skip = np.array([q.endswith('_glass') for q in mats])[d['M']]; up = np.abs(np.cross(d['P'][:, 1] - d['P'][:, 0], d['P'][:, 2] - d['P'][:, 0])[:, 2]); up = up / np.maximum(np.linalg.norm(np.cross(d['P'][:, 1] - d['P'][:, 0], d['P'][:, 2] - d['P'][:, 0]), axis=1), 1e-9)
    from mathutils.bvhtree import BVHTree
    I, J = np.where(~leaf & ~skip & (up > .2))[0], np.where(leaf & (up > .8))[0]; mk = lambda P: BVHTree.FromPolygons(P.reshape(-1, 3).tolist(), np.arange(len(P) * 3).reshape(-1, 3).tolist(), all_triangles=True); _b, _l = mk(d['P'][I]), mk(d['P'][J])
    X, Y = np.meshgrid(X0 + (np.arange(n) + .5) * (X1 - X0) / n, Y1 - (np.arange(m) + .5) * (Y1 - Y0) / m); xc = np.minimum(X, pl.X_EDGE - .05); _row.a = (n, m, top(xc, Y) + .40)
    with mp.get_context('fork').Pool(4) as pool: R = [q for part in pool.imap_unordered(_row, [list(range(k, m, 32)) for k in range(32)]) for q in part]
    R = np.concatenate([r for _, r in sorted(R, key=lambda q: q[0])]); out = np.tile(A(tx.rgb('#8FC6DC'), float), (len(R), 1)); src = {}

    def sample(t, p, small):
        """t 是三角形下标，p 是落点。"""
        w = _bary(d['P'][t], p); uv = (d['UV'][t] * w[..., None]).sum(1); r = (d['R'][t] * w).sum(1); c = np.zeros((len(t), 4)); M = d['M'][t]
        for q in np.unique(M):
            k, f = ks[mats[q]]; s = M == q
            if k not in src: im = Image.open(tex / f).convert('RGBA'); z = {'brick': 4, 'sand': 16, 'water': 48}.get(k, 32); src[k] = np.asarray(im.resize((z, z), Image.BOX) if small and k in tx.TILE else im, float)
            im = src[k]; h, w_ = im.shape[:2]; c[s] = im[(np.floor((1 - uv[s, 1]) * h).astype(int)) % h, np.floor(uv[s, 0] * w_).astype(int) % w_]
        c[:, :3] *= np.clip(r, .5, 1)[:, None]; return c
    k = R[:, 0] >= 0; out[k] = sample(I[R[k, 0].astype(int)], R[k, 1:3], True)[:, :3]; k = np.where(R[:, 4] >= 0)[0]; c = sample(J[R[k, 4].astype(int)], R[k, 5:7], False); s = c[:, 3] > 127; out[k[s]] = c[s, :3]
    im = Image.fromarray(np.clip(out.reshape(m, n, 3) + .5, 0, 255).astype('uint8')).quantize(256, Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE); im.save(tex / 'far.png', optimize=True); return (tex / 'far.png').stat().st_size


def terrain(P):
    X, Y = np.meshgrid(A(XS, float), A(YS, float), indexing='ij'); Z = top(np.minimum(X, pl.X_EDGE - .05), Y); e = .7; f = lambda dx, dy: top(np.clip(X + dx, -73, pl.X_EDGE - .05), np.clip(Y + dy, -73, 73)); N = norm(np.stack([-(f(e, 0) - f(-e, 0)) / (2 * e), -(f(0, e) - f(0, -e)) / (2 * e), np.ones_like(X)], -1))
    V = np.stack([X, Y, Z], -1); U = np.stack([(X - X0) / (X1 - X0), (Y - Y0) / (Y1 - Y0)], -1); T = lambda a: np.concatenate([np.stack([a[:-1, :-1], a[1:, :-1], a[1:, 1:]], 2), np.stack([a[:-1, :-1], a[1:, 1:], a[:-1, 1:]], 2)], 0).reshape(-1, 3, a.shape[-1])
    P.emit('far', T(V), T(N), T(U), r=1.)
    # 临河的直墙和护坡
    y = A(YS, float); z = Z[-1]; w = np.full(len(y), X1 - 2.58)
    for (xa, za), (xb, zb), m in (((w, z), (w, np.full(len(y), -3.45)), 'paint.lgray'), ((w, np.full(len(y), -3.45)), (w + 2.58, np.full(len(y), -4.7)), 'paint.mgray')):
        P.quads(m, [[(xb[i], y[i], zb[i]), (xb[i + 1], y[i + 1], zb[i + 1]), (xa[i + 1], y[i + 1], za[i + 1]), (xa[i], y[i], za[i])] for i in range(len(y) - 1)])


def lighthouse(P):
    x, y = pl.LIGHT; L = lambda prof, m, s=14, a=40: P.lathe(prof, m, s, (x, y, pl.CREST), ang=a); r = lambda z: float(lm.radius(z))
    L([(3.34, -.1), (3.34, .16), (2.95, .16)], 'paint.lgray'); L([(2.95, .1), (2.87, .97), (3., 1.), (3., 1.12), (2.45, 1.12)], 'paint.stone'); L([(r(z), z) for z in (1.1, 2.4, 4.2, 6.6, 9.6)], 'paint.white')
    for z in lm.ZB[1:-1]: L([(r(z) + .06, z - .09), (r(z) + .06, z + .09)], 'paint.blue')
    L([(1.60, 9.42), (2.62, 9.93), (2.68, 10.10), (1.3, 10.12)], 'paint.lgray'); L([(2.55, 11.17), (2.55, 11.10), (2.50, 11.10), (2.50, 11.17)][::-1], 'paint.blue'); L([(2.545, 10.12), (2.545, 10.70)], 'paint.pale'); L([(1.36, 10.12), (1.42, 10.80)], 'paint.white', 10); L([(1.25, 10.80), (1.25, 12.27)], 'lamp.lwarm', 10); L([(1.40, 12.25), (1.62, 12.33), (1.62, 12.42), (1.52, 12.45)], 'paint.white'); L([(1.52, 12.42), (1.44, 12.82), (1.02, 13.10), (.26, 13.22), (.2, 13.44), (.02, 13.55), (.001, 14.0)], 'paint.blue')
    P.add(Part().box((0, -2.6, 0), (1.96, 1.4, 2.3), 'paint.white', 0, skip='bk').box((0, -2.6, 2.3), (2.2, 1.5, .55), 'paint.blue', 0, skip='bk').box((0, -3.31, .1), (1.08, .04, 2.1), 'paint.navy', 0, skip='bk').at(x, y, pl.CREST, 90))
    for phi, z in ((-90, 3.22), (24, 3.40), (150, 5.02), (-38, 5.10), (-128, 6.62), (72, 6.78), (-90, 8.16)): lm.stick(P, Part().box((0, 0, 0), (.62, .12, 1.0), 'paint.sky', 0, mid=True, skip='k'), phi, z)


def bank(P):
    """灯塔西侧的圆台、双跑台阶，东侧大台阶两旁的看台。"""
    c = lambda r, z, n=14: arc(r, rad(90), rad(270), n, pl.BAST_C, z); q = lambda r0, z0, r1, z1, m: P.grid(np.stack([c(r0, z0), c(r1, z1)], 1), m, ang=60, flip=True)
    q(8.9, 0, 8.9, 3.95, 'paint.stone'); q(9.05, 3.95, 9.05, 4.10, 'paint.lgray'); q(8.78, 4.1, 8.78, 4.58, 'paint.lgray'); [P.add(Part().box((0, 0, 0), (.62, .46, 4.8), 'paint.lgray', 0, skip='bk').tf(rz(rad(a) + PI / 2), (pl.BAST_C[0] + 8.98 * math.cos(rad(a)), 8.98 * math.sin(rad(a)), .06))) for a in (105, 135, 165, 195, 225, 255)]
    m = Part().quads('paint.sky', [[(-1.4, 0, .9), (1.4, 0, .9), (1.4, 0, 3.4), (-1.4, 0, 3.4)]]).quads('paint.blue', [[(-.8, -.01, 1.6), (.8, -.01, 1.6), (.8, -.01, 2.5), (-.8, -.01, 2.5)]]); P.add(m.at(pl.BAST_C[0] - 9.0, 0, 0, 270))
    for s in (1, -1):
        W = lambda x0, z0, x1, z1, yy, t, lo: [P.quads(k, [v if f > 0 else v[::-1]]) for f, k, v in ((-1, 'paint.stone', [(x0, yy + t, lo), (x1, yy + t, lo), (x1, yy + t, z1), (x0, yy + t, z0)]), (1, 'paint.stone', [(x0, yy - t, lo), (x1, yy - t, lo), (x1, yy - t, z1), (x0, yy - t, z0)]), (1, 'paint.lgray', [(x0, yy - t, z0), (x1, yy - t, z1), (x1, yy + t, z1), (x0, yy + t, z0)]))]
        W(17, .95, 29, 4.52, s * 13.83, .2, -.1); W(29, 4.52, 34, 4.52, s * 13.83, .2, 3.); W(17, .95, 29.2, 4.56, s * 9.52, .2, -.1)
        P.quads('paint.lgray', [[(17, y0, .12), (29, y0, 4.), (29, y1, 4.), (17, y1, .12)] for y0, y1 in [sorted((s * 9.7, s * 13.65))]])
        for k in range(1, 15, 2):
            xf, xb = float(pl.step_x(3 * k - 2)), float(pl.step_x(3 * k + 4)) if k < 13 else 47.7; zt = pl.PLAT + min(k + 1, 14) * 3 * pl.STEPS_E['rise']; P.box(((xf + xb) / 2, s * 6.2, zt - 1.1), (xf - xb, 6.0, 1.1), 'paint.lgray', 0, skip='bl', top='paint.stone')
        P.box((56.3, s * 9.36, -2.5), (17.4, .34, 2.0), 'paint.stone', 0, skip='b')


def bridge(P):
    yc = pl.BRIDGE_Y; hw = 1.8; X = np.linspace(47, pl.BRIDGE_X1, 13); z = rv.deck_z(X)
    for a, b, za, zb in zip(X[:-1], X[1:], z[:-1], z[1:]):
        P.quads('paint.tan', [[(a, yc - hw, za), (b, yc - hw, zb), (b, yc + hw, zb), (a, yc + hw, za)]]); P.quads('paint.lgray', [[(a, yc + hw, za - .62), (b, yc + hw, zb - .62), (b, yc - hw, zb - .62), (a, yc - hw, za - .62)]])
        for s in (1, -1):
            for y, h0, h1, m in ((yc + s * hw, -.62, .06, 'paint.white'), (yc + s * hw, 1.02, 1.16, 'paint.tan')): q = [(a, y, za + h0), (b, y, zb + h0), (b, y, zb + h1), (a, y, za + h1)]; P.quads(m, [q[::s] if s < 0 else q[::-1]]); P.quads(m, [q[::-1][::s] if s < 0 else q]) if h0 > 0 else None
    for x in (64., 82., 104.7, 127.3): zt = float(rv.deck_z(x)) - .6; P.box((x, yc, -5.5 if x > 66 else -.5), (.7, 3.2, zt + (5.5 if x > 66 else .5)), 'paint.white', 0, skip='bt'); P.box((x, yc, -5.5 if x > 66 else -.6), (1.5, 4.3, 2.4 if x > 85 else 3.4 if x > 66 else .9), 'paint.stone', 0, skip='b')
    P.box((49.5, yc, 1.2), (5.4, 4.4, 2.3), 'paint.stone', 0, skip='b'); P.box((152., yc, -5.), (7., 7.4, 8.9), 'paint.stone', 0, skip='b')
    t = np.linspace(0, 1, 13); ax = 82 + 45.3 * t; k = 4 * t * (1 - t)
    for s in (1, -1):
        q = np.stack([ax, yc + s * (hw + .24 - .75 * k), rv.deck_z(ax) + .05 + 8.6 * k], 1); P.tube(q, .2, 'paint.white', 4, caps=False, ang=20)
        for i in range(2, 11, 2): P.tube([q[i], (ax[i], yc + s * (hw + .2), float(rv.deck_z(ax[i])))], .035, 'paint.lgray', 3, caps=False)
    for i in (4, 6, 8): w = hw + .24 - .75 * k[i]; P.tube([(ax[i], yc - w, q[i, 2]), (ax[i], yc + w, q[i, 2])], .1, 'paint.white', 4, caps=False)


def park(P):
    G = pl.PERGOLA; xm, L = (G['x0'] + G['x1']) / 2, G['x1'] - G['x0']; P.box((xm, G['y'], 2.72), (L, 4.3, .34), 'paint.leafg', 0, top='paint.lilac'); P.box((xm, G['y'], 2.45), (L - .8, 3.2, .27), 'paint.lilac', 0, skip='t')
    for x in np.linspace(G['x0'] + .6, G['x1'] - .6, 7): [P.box((x, G['y'] + s * 1.62, .1), (.26, .26, 2.6), 'paint.white', 0, skip='bt') for s in (-1, 1)]
    cx, cy = pl.PAVILION; P.lathe([(2.8, -.3), (2.8, .2), (.001, .2)], 'paint.brown', 6, (cx, cy, 0), ang=5, a0=PI / 6, a1=TAU + PI / 6); P.lathe([(.001, 2.7), (3.35, 2.60)], 'paint.tan', 6, (cx, cy, 0), ang=5, a0=PI / 6, a1=TAU + PI / 6); P.lathe([(3.35, 2.60), (1.7, 3.2), (.2, 4.2), (.001, 4.7)], 'paint.navy', 6, (cx, cy, 0), ang=5, a0=PI / 6, a1=TAU + PI / 6)
    for q in arc(2.3, PI / 6, TAU + PI / 6, 6, (cx, cy))[:-1]: P.box((q[0], q[1], .2), (.16, .16, 2.4), 'paint.dbrown', 0, skip='bt')
    B = A(pl.BOARDWALK); P.sweep(np.c_[B[:, :2], np.full(len(B), .16)] if len(B) < 14 else np.c_[B[np.linspace(0, len(B) - 1, 12).astype(int)][:, :2], np.full(12, .16)], [(-1.05, -.3), (1.05, -.3), (1.05, 0), (-1.05, 0)], 'paint.tan', ang=20)
    # 小剧场
    T = pl.THEATRE; cx, cy = T['c']; h = T['half']
    for k in range(6):
        r = T['r0'] + k; z0, z1 = pl.G0 + k * .45, pl.G0 + (k + 1) * .45; P.lathe([(r + 1., z1), (r, z1)], 'paint.leafg' if k % 2 else 'paint.lgray', 10, (cx, cy, 0), a0=-h, a1=h, ang=20); P.lathe([(r, z1), (r, z0)], 'paint.stone', 10, (cx, cy, 0), a0=-h, a1=h, ang=20)
    P.lathe([(3.2, .1), (3.2, .5), (.001, .5)], 'paint.tan', 12, (8.6, cy, 0)); t = np.linspace(0, PI, 9); [P.tube(np.stack([np.full(9, 6.3 + e), cy + 3.2 * np.cos(t), .5 + 4.1 * np.sin(t) ** .7], 1), .11, 'paint.white', 4, caps=False, ang=20) for e in (0, .5)]
    # 公厕、咖啡车
    x, y, a = pl.TOILET; q = Part().box((0, 0, 0), (6.4, 4., 3.), 'paint.cream', 0, skip='b').box((0, 0, 0), (6.6, 4.2, 1.2), 'paint.stone', 0, skip='b'); r = [(-3.9, -2.9, 2.75), (3.9, -2.9, 2.75), (3.9, 0, 4.4), (-3.9, 0, 4.4)]; q.quads('paint.blue', [r, [(-u, -v, w) for u, v, w in r]]); [q.emit('paint.cream', [[(s * 3.2, -2.1, 3.), (s * 3.2, 2.1, 3.), (s * 3.2, 0, 4.2)][::s]], [(s, 0, 0)]) for s in (-1, 1)]; [q.box((u, -2.03, .15), (w, .04, 2.1), m, 0, skip='bk') for u, w, m in ((-2.25, 1., 'paint.blue'), (0, 1.24, 'paint.teal'), (2.25, 1., 'paint.rose'))]; P.add(q.at(x, y, .05, a))
    x, y, a = pl.TRUCK; q = Part().box((-.1, 0, .4), (3.7, 1.75, .7), 'paint.teal', 0, skip='t').box((-.1, 0, 1.1), (3.7, 1.75, 1.2), 'paint.cream', 0, skip='b', top='paint.white').box((-.17, -1.6, 2.2), (2.3, 1.5, .1), 'paint.coral', 0).box((-.17, -.9, 1.15), (1.8, .06, .9), 'paint.dbrown', 0, skip='k'); P.add(q.at(x, y, .12, a))
    # 游乐场：小灯塔滑梯、绳网、秋千
    x, y = -46.4, -25.2; [P.box((x + u * .92, y + v * .92, .12), (.14, .14, 3.1), 'paint.white', 0, skip='bt') for u in (-1, 1) for v in (-1, 1)]; P.box((x, y, 1.62), (2., 2., .9), 'paint.lemon', 0); P.box((x - .95, y, .12), (.1, 1.7, 1.6), 'paint.mint', 0, skip='b'); P.lathe([(.001, 3.2), (1.62, 3.14)], 'paint.pale', 8, (x, y, 0), ang=5); P.lathe([(1.62, 3.14), (1.05, 3.74), (.36, 4.05), (.36, 4.34), (.5, 4.38), (.001, 4.74)], 'paint.blue', 8, (x, y, 0), ang=5); P.quads('paint.yellow', [[(x - .33, y - 3.9, .36), (x + .33, y - 3.9, .36), (x + .33, y - .9, 1.75), (x - .33, y - .9, 1.75)], [(x + .33, y - 3.9, .33), (x - .33, y - 3.9, .33), (x - .33, y - .9, 1.72), (x + .33, y - .9, 1.72)]])


def rest(P):
    # 西门拱、南北口柱子、边界矮墙
    for s in (-1, 1): P.box((-70.4, s * 4.95, 0), (.86, .86, 1.1), 'paint.stone', 0, skip='b'); P.box((-70.4, s * 4.95, 1.1), (.56, .56, 2.2), 'paint.white', 0, skip='b'); P.box((-70.4, s * 4.95, 3.3), (.36, .36, .36), 'lamp.lwarm', 0, skip='b')
    t = np.linspace(0, 1, 11); yy = -4.95 + 9.9 * t; P.tube(np.stack([np.full(11, -70.4), yy, 2.95 + 1.7 * np.sin(PI * t) ** .8], 1), .28, 'paint.white', 4, caps=False, ang=20); q = [(-70.5, 1.65, 3.6), (-70.5, -1.65, 3.6), (-70.5, -1.65, 4.3), (-70.5, 1.65, 4.3)]; P.quads('paint.blue', [q, [(u + .2, v, w) for u, v, w in q[::-1]]])
    for s in (-1, 1):
        for x in (-4.4, 4.4): P.box((x, s * 71.2, 0), (.62, .62, 1.7), 'paint.stone', 0, skip='b')
    for a, b in (((-72.55, 8.9), (-72.55, 72.55)), ((-72.55, 72.55), (-4.75, 72.55)), ((4.75, 72.55), (33.8, 72.55)), ((-4.75, -72.55), (-72.55, -72.55)), ((-72.55, -72.55), (-72.55, -8.9)), ((33.8, -72.55), (4.75, -72.55))): c = (A(a, float) + A(b, float)) / 2; P.box((*c, 0), (abs(b[0] - a[0]) + .26, abs(b[1] - a[1]) + .26, .66), 'paint.stone', 0, skip='b')
    # 小码头、木船、拱桥、旗杆
    P.box((75.5, 26.6, -2.62), (7.4, 1.72, .25), 'paint.tan', 0)
    for n, (_, o) in rest.mov.items():
        if n.startswith('A_boat'): P.add(Part().prism([(-.66, 1.8), (-.7, .2), (-.45, -1.1), (0, -1.85), (.45, -1.1), (.7, .2), (.66, 1.8)][::-1], .5, 'paint.tan', 0, side='paint.navy', bot=False, ang=20).at(o[0], o[1], o[2] - .1, 88 if n.endswith('1') else 272))
    y = np.linspace(21.7, 31.7, 9); z = pl.PLAT + .02 + .98 * np.sin((y - 21.7) / 10 * PI) ** 1.15; P.sweep(np.stack([np.full(9, 84.42), y, z], 1), [(-1.15, -.24), (1.15, -.24), (1.15, 0), (-1.15, 0)], 'paint.white', ang=20, mats=['paint.white', 'paint.white', 'paint.tan', 'paint.white']); [P.tube(np.stack([np.full(9, 84.42 + s * 1.1), y, z + 1.02], 1), .05, 'paint.tan', 3, caps=False) for s in (-1, 1)]


def build(W, d, tex):
    """返回 (大数组, 面数, 底色图字节数)。d 是算好遮蔽的近景。"""
    size = groundmap(d, tex); rest.mov = W.mov; P = Part(); terrain(P); lighthouse(P); bank(P); bridge(P); park(P); rest(P); e = bake.flat(P); bake.occlusion(e); return e, len(e['P']), size
