"""远看用的简模 V_far：地形粗三角、石垣、建筑大轮廓、鸟居、卡片树，不超过 6000 面。
公共道具（樱、松、枫）不在里面，它们有自己的远景版。"""
import math
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
import ground as G
import kit
import scene as SC
from kit import RECTS, Geo, resample, unit
from parts import DARK, GOLD, PALE, RED, ST, VERD, WHITE, WOOD

NAVY, RUST = 'trim:navy', 'trim:rust'


def terrain(g):
    """粗地形：平台边线照原样保留，两侧高差处补石垣。"""
    V, E, pid = [], [], {}

    def vid(p):
        k = (round(p[0] * 5), round(p[1] * 5))
        if k not in pid:
            pid[k] = len(V)
            V.append(tuple(map(float, p)))
        return pid[k]

    def loop(P):
        k = [vid(p) for p in P]
        E.extend((a, b) for a, b in zip(k, k[1:] + k[:1]) if a != b)
    R0 = G.R0
    plats = {}
    for n in ('sando', 'A', 'B', 'C', 'L', 'R', 'P', 'SW', 'SE', 'ES', 'EN', 'E'):
        p = kit.ccw(G.PLAT[n][0])
        if len(p) > 9:
            p = resample(np.concatenate([p, p[:1]]), 4.6)[:-1]
        plats[n] = (p, G.PLAT[n][1])
    for n in ('F1', 'F2', 'F3', 'gate'):
        p = G.PATH[n]
        us = np.linspace(0, p.L, 2 if n != 'F2' else 4)
        plats[n] = (np.array([p.at(u, -p.half) for u in us] + [p.at(u, p.half) for u in us[::-1]]), None)
    pond = resample(np.concatenate([G.POND, G.POND[:1]]), 4.6)[:-1]
    loop([(-R0, -R0), (R0, -R0), (R0, R0), (-R0, R0)])
    for a in np.linspace(-R0, R0, 17)[1:-1]:
        for p in ((a, R0), (-R0, a), (a, -R0), (R0, a)):
            vid(p)
    for p, z in plats.values():
        loop(p)
    loop(pond)
    B = np.array(V)
    rng = np.random.default_rng(5)
    st = 6.4
    a = np.stack(np.meshgrid(np.arange(-R0 + 3, R0, st), np.arange(-R0 + 3, R0, st)), -1)
    a[1::2, :, 0] += st / 2
    a = a.reshape(-1, 2) + (rng.random((a.size // 2, 2)) - .5) * 1.6
    a = a[(np.abs(a) < R0 - 1.5).all(1)]
    from scipy.spatial import cKDTree
    d = cKDTree(np.concatenate([resample(np.concatenate([p, p[:1]]), 1.) for p, _ in plats.values()] + [resample(np.concatenate([pond, pond[:1]]), 1.)])).query(a)[0]
    ins = np.zeros(len(a), bool)
    for p, z in plats.values():
        ins |= G.inside(p, a)
    V += [tuple(p) for p in a[(d > 2.4) & ~ins & ~G.inside(pond, a)]]
    P, _, F, *_ = delaunay_2d_cdt([Vector(p) for p in V], E, [], 0, 1e-5)
    P = np.array([tuple(p) for p in P])
    T = np.array([f for f in F if len(f) == 3])
    c = P[T].mean(1)
    H = G.height(P[:, 0], P[:, 1])
    lab = np.zeros(len(T), int) - 1
    names = list(plats)
    Z = H[T]
    for i, n in enumerate(names):
        p, z = plats[n]
        m = (lab < 0) & G.inside(p, c)
        lab[m] = i
        Z[m] = z if z is not None else G.PATH[n].z(G.PATH[n].near(P[T[m]].reshape(-1, 2))[0]).reshape(-1, 3)
    w = G.inside(pond, c)
    lab[w] = 99
    Z[w] = G.WATER
    Q = np.concatenate([P[T], Z[..., None]], 2)
    f = np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0])
    s = f[:, 2] < 0
    Q[s] = Q[s][:, ::-1]
    T[s] = T[s][:, ::-1]
    N = unit(np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0]))
    stone = np.isin(lab, [names.index(n) for n in ('F1', 'F2', 'F3', 'gate')])
    pl = (lab >= 0) & (lab < 99) & ~stone
    rock = (lab < 0) & (N[:, 2] < .60)
    moss = (lab < 0) & ~rock
    vn = np.zeros((len(P), 3))                                # 草坡平滑
    np.add.at(vn, T[moss].ravel(), np.repeat(N[moss], 3, 0))
    g.add('moss', Q[moss], N=unit(vn)[T[moss]], ao=.95)
    for m, k in (('rock', rock), ('stone', stone), ('gravel', pl), ('water', w)):
        if k.any():
            g.add(m, Q[k])
    # 两侧高差 → 石垣；街区北、西断面 → 裙边
    side = {}
    for i, t in enumerate(T):
        for a_, b_ in ((0, 1), (1, 2), (2, 0)):
            side.setdefault((min(t[a_], t[b_]), max(t[a_], t[b_])), []).append((i, a_, b_))
    for v in side.values():
        if len(v) == 2:
            (i, a_, b_), (j, c_, d_) = v
            lo, hi = (i, j) if Q[i].mean(0)[2] < Q[j].mean(0)[2] else (j, i)
            za = {T[i][a_]: Q[i][a_][2], T[i][b_]: Q[i][b_][2]}
            zb = {T[j][c_]: Q[j][c_][2], T[j][d_]: Q[j][d_][2]}
            if max(abs(za[k] - zb[k]) for k in za) < .3:
                continue
            p, q = T[i][a_], T[i][b_]
            A, B_ = P[p], P[q]
            quad = [(*A, za[p]), (*B_, za[q]), (*B_, zb[q]), (*A, zb[p])]
            n = unit(np.cross(np.subtract(quad[1], quad[0]), np.subtract(quad[2], quad[0])) + 1e-9)
            to = Q[lo].mean(0) - np.array([*(A + B_) / 2, 0])
            if n[0] * to[0] + n[1] * to[1] < 0:
                quad = quad[::-1]
            g.quad('stone', *quad, ao=.86)
        else:
            i, a_, b_ = v[0]
            p, q = Q[i][a_], Q[i][b_]
            if max(p[2], q[2]) > .5:
                g.quad('moss', (*q[:2], q[2]), (*p[:2], p[2]), (*p[:2], -.1), (*q[:2], -.1), ao=.7)


def hip(g, ex, dy, gx, h, z, mat='roof', over=.5, gab=WHITE):
    """入母屋顶的大轮廓。"""
    Z = lambda e: z + h * (.6 * e / dy + .4 * (e / dy) ** 2)
    a = ex - gx
    r0, r1 = [(-ex, -dy), (ex, -dy), (ex, dy), (-ex, dy)], [(-gx, -(dy - a)), (gx, -(dy - a)), (gx, dy - a), (-gx, dy - a)]
    for i in range(4):
        j = (i + 1) % 4
        g.quad(mat, (*r0[i], z + .18), (*r0[j], z + .18), (*r1[j], Z(a)), (*r1[i], Z(a)))
        g.quad(VERD if mat == 'roof' else mat, (*r0[i], z - .12), (*r0[j], z - .12), (*r0[j], z + .18), (*r0[i], z + .18))
    g.quad(DARK, (-ex, dy, z - .1), (ex, dy, z - .1), (ex, -dy, z - .1), (-ex, -dy, z - .1), ao=.7)
    X, m = gx + over, (dy - a) * .5
    for s in (-1, 1):
        for y0, z0, y1, z1 in ((dy - a, Z(a), m, Z(dy - m)), (m, Z(dy - m), 0, Z(dy))):
            q = [(-X, s * y0, z0), (X, s * y0, z0), (X, s * y1, z1), (-X, s * y1, z1)]
            g.quad(mat, *(q if s < 0 else q[::-1]))
        t = [(s * (gx - .1), -(dy - a), Z(a)), (s * (gx - .1), dy - a, Z(a)), (s * (gx - .1), m, Z(dy - m) - .1), (s * (gx - .1), 0, Z(dy) - .15), (s * (gx - .1), -m, Z(dy - m) - .1)]
        g.poly(gab, t if s > 0 else t[::-1], ao=.86)
    g.box(VERD if mat == 'roof' else mat, (0, 0, Z(dy) + .15), (2 * X, .42, .5), bev=0, skip='z')


def saddle(g, hx, yf, yb, zr, zf, zb, mat, t=.18, gab=WHITE):
    """切妻顶。"""
    for y, z, s in ((-yf, zf, -1), (yb, zb, 1)):
        q = [(-hx, y, z), (hx, y, z), (hx, 0, zr), (-hx, 0, zr)]
        g.quad(mat, *(q if s < 0 else q[::-1]))
        e = [(-hx, y, z - t), (hx, y, z - t), (hx, y, z), (-hx, y, z)]
        g.quad(DARK, *(e if s < 0 else e[::-1]))
        g.quad(DARK, *[(a, b, c - t) for a, b, c in (q[::-1] if s < 0 else q)], ao=.7)
    for s in (-1, 1):
        x = s * (hx - .35)
        k = [(x, -yf * .8, zf + (zr - zf) * .2 - t), (x, yb * .8, zb + (zr - zb) * .2 - t), (x, 0, zr - t)]
        g.poly(gab, k if s > 0 else k[::-1], ao=.86)


def bx(g, m, x, y, z0, z1, w, d, skip='zZ', **k):
    g.box(m, (x, y, (z0 + z1) / 2), (w, d, z1 - z0), bev=0, skip=skip, **k)


def buildings(g):
    z = G.ZC
    with g.at(0, 18, z):                                       # 拜殿
        bx(g, ST, 0, -.3, -.3, .32, 12.1, 9.2, 'z')
        bx(g, DARK, 0, -.35, .32, 1.1, 10.4, 7.2)
        bx(g, 'trim:plank', 0, -.35, 1.0, 1.14, 10.7, 7.4, '')
        bx(g, RED, 0, -.35, 1.72, 1.9, 10.5, 7.2)
        bx(g, WOOD, 0, 0, 1.1, 4.3, 8.4, 5.8)
        for x in (-2.9, 2.9):
            g.quad('window:lattice', (x - 1.2, -2.93, 1.2), (x + 1.2, -2.93, 1.2), (x + 1.2, -2.93, 3.3), (x - 1.2, -2.93, 3.3), b=.2)
        hip(g, 6.3, 5.0, 4.15, 3.95, 4.2)
        a = np.linspace(-1, 1, 7)
        K = .6 * np.cos(a * 1.45) ** 2
        G_ = np.stack([np.column_stack([a * 2.85, np.full(7, y), h + K * k]) for y, h, k in ((-3.6, 4.9, 0), (-6.2, 3.95, .8), (-8.35, 3.25, 1.))], 1)
        g.grid('roof', G_, flip=True)
        e = G_[:, -1]
        g.grid(DARK, np.stack([e - (0, 0, .34), e], 1), su=True, sv=False)
        for x in (-2.3, 2.3):
            bx(g, WOOD, x, -7.45, 0, 3.0, .4, .4)
        bx(g, 'trim:rope', 0, -7.6, 2.2, 2.6, 4.2, .36, '')
        bx(g, WOOD, 0, -6.28, .1, .9, 1.9, .9, 'z')
    with g.at(0, 25, z):
        bx(g, WHITE, 0, 0, .2, 2.6, 2.6, 5.4)
        saddle(g, 2.8, 1.95, 1.95, 3.75, 2.7, 2.7, 'roof') if False else None
        g.quad('roof', (-1.9, -2.6, 2.6), (0, -2.6, 3.6), (0, 2.6, 3.6), (-1.9, 2.6, 2.6))
        g.quad('roof', (0, -2.6, 3.6), (1.9, -2.6, 2.6), (1.9, 2.6, 2.6), (0, 2.6, 3.6))
    with g.at(0, 30, z):                                       # 本殿
        bx(g, ST, 0, 0, -.3, .6, 5.6, 5.6, 'z')
        bx(g, DARK, 0, 0, .6, 1.42, 4.3, 3.5)
        bx(g, WHITE, 0, .05, 1.42, 4.3, 3.3, 2.5)
        with g.at(0, .15, 0):
            saddle(g, 2.75, 3.55, 2.5, 6.42, 4.07, 4.42, 'roof')
            for x in (-1, 1):
                for d in (-1, 1):
                    g.beam(WOOD, (x * 2.55, d * -.62, 6.08), (x * 2.58, d * .72, 7.44), .12, .18, bev=0, ends=False)
    for a, b in (((-2.0, 22.9), (-6.1, 22.9)), ((-6.1, 22.9), (-6.1, 34.1)), ((-6.1, 34.1), (6.1, 34.1)), ((6.1, 34.1), (6.1, 22.9)), ((6.1, 22.9), (2.0, 22.9))):
        for m, z0, z1 in ((WOOD, 0, 1.9), (VERD, 1.9, 2.15)):
            q = [(*a, z + z0), (*b, z + z0), (*b, z + z1), (*a, z + z1)]
            g.quad(m, *q)
            g.quad(m, *q[::-1])
    with g.at(19.0, 15.3, z, -90):                             # 社务所
        bx(g, WHITE, 0, 0, -.2, 3.7, 9.0, 4.6)
        bx(g, WOOD, 0, 0, -.2, 1.0, 9.1, 4.7)
        g.quad('window:shoji', (-2.6, -2.36, .4), (4.3, -2.36, .4), (4.3, -2.36, 2.5), (-2.6, -2.36, 2.5), b=.2)
        g.quad('roof', (-4.85, -3.8, 2.72), (4.85, -3.8, 2.72), (4.85, -2.3, 3.3), (-4.85, -2.3, 3.3))
        hip(g, 5.5, 3.3, 3.9, 2.15, 3.78, over=.4)
    with g.at(18.9, 7.0, z, -90):                              # 神签处
        bx(g, WOOD, 0, .3, 0, 2.4, 2.3, .8)
        for x in (-1.18, 1.18):
            bx(g, RED, x, -.78, 0, 2.5, .16, .16)
        saddle(g, 1.85, 1.62, 1.45, 3.32, 2.34, 2.44, 'roof')
    with g.at(15.7, -42.4, G.ZA, -90):                         # 茶屋
        bx(g, WOOD, 0, .4, -.2, 3.0, 8.0, 4.6)
        bx(g, WHITE, 0, .4, 2.2, 3.2, 8.02, 4.62)
        saddle(g, 4.62, 3.05, 3.05, 4.75, 2.83, 2.83, NAVY)
    with g.at(-8.3, -36.3, G.ZA, 24):                          # 手水舍
        for x in (-1, 1):
            for y in (-1, 1):
                bx(g, WOOD, x * 1.5, y * 1.0, 0, 2.6, .2, .2)
        bx(g, ST, 0, 0, 0, .8, 2.4, 1.3, 'z')
        saddle(g, 2.6, 2.05, 2.05, 3.75, 2.67, 2.67, 'roof')
    with g.at(-59.0, 8.6, G.ZL, math.degrees(math.atan2(.8, .6))):   # 四阿
        for x in (-1, 1):
            for y in (-1, 1):
                bx(g, WOOD, x * 1.4, y * 1.4, 0, 2.5, .2, .2)
        r = [(-2.3, -2.3, 2.45), (2.3, -2.3, 2.45), (2.3, 2.3, 2.45), (-2.3, 2.3, 2.45)]
        g.add('roof', np.array([[r[i], r[(i + 1) % 4], (0, 0, 3.9)] for i in range(4)]))
    with g.at(70.2, 0, G.Z0, 90):                              # 东门
        for x in (-2.6, 2.6):
            bx(g, WOOD, x, 0, 0, 3.3, .34, .34)
        saddle(g, 3.6, 1.2, 1.2, 4.3, 3.5, 3.5, 'roof')
    import place
    c = np.array([-51.6, 3.4])                                 # 瞭望台
    with g.at(*c, G.ZL, place.rot(.7071, -.7071)):
        bx(g, 'trim:plank', 0, -.4, -.25, .08, 7.0, 5.2, '')
        for x in (-3.1, 3.1):
            bx(g, DARK, x, -2.7, -3.2, -.2, .18, .18)
        for z_ in (.45, 1.0):
            g.beam(WOOD, (-3.5, -3.0, z_), (3.5, -3.0, z_), .09, .11, bev=0, ends=False)
    with g.at(3.6, 57.6, G.ZR, -25):                           # 小屋
        bx(g, 'trim:conc', 0, 0, -.2, 3.1, 4.2, 3.4, 'z')
        g.quad('print:door', (-1.5, -1.73, .1), (-.6, -1.73, .1), (-.6, -1.73, 2.2), (-1.5, -1.73, 2.2))
        g.quad('glow:screen', (.5, -1.74, 1.1), (1.4, -1.74, 1.1), (1.4, -1.74, 1.8), (.5, -1.74, 1.8))
    with g.at(-3.6, 59.4, G.ZR, 14, roll=2.6):                 # 中继塔
        w = lambda h: 1.30 * (1 - h / 15) ** .85 + .24
        C = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        for h0, h1, m in ((0, 5, RUST), (5, 10, WHITE), (10, 15, RUST)):
            for a, b in C:
                g.beam(m, (a * w(h0), b * w(h0), h0), (a * w(h1), b * w(h1), h1), .17, .17, bev=0, ends=False)
            for i in range(4):
                a, b = C[i], C[(i + 1) % 4]
                g.beam(m, (a[0] * w(h0), a[1] * w(h0), h0), (b[0] * w(h1), b[1] * w(h1), h1), .10, .10, bev=0, ends=False)
        with g.at(0, -1.0, 11, tilt=78):
            g.lathe(WHITE, [(0, 0), (.9, .28)], 8, bake=False)
            g.lathe(WHITE, [(.9, .28), (0, .02)], 8, bake=False)


def gates(g, site):
    def post(m, x, r, z0, z1):
        g.cyl(m, (x, 0, z0), (x * .985, 0, z1), r, n=5, cap=(False, False))
    with g.at(0, -69.3, G.Z0):                                 # 石鸟居
        for x in (-3.55, 3.55):
            post(ST, x, .42, 0, 5.6)
        g.beam(ST, (-4.6, 0, 4.7), (4.6, 0, 4.7), .4, .5, bev=0)
        g.beam(ST, (-5.2, 0, 6.0), (5.2, 0, 6.0), .62, .7, bev=0)
    p = G.PATH['F2']
    import place
    for u in np.linspace(.55, p.L - .45, 15):
        t = unit(p.at(u + .2) - p.at(u - .2))
        with g.at(*p.at(u), float(p.z(u)), place.rot(*-t)):
            for x in (-2.15, 2.15):
                g.cyl(RED, (x, 0, -.2), (x, 0, 3.9), .16, n=4, cap=(False, False), ph=math.pi / 4)
            g.beam(RED, (-2.55, 0, 3.4), (2.55, 0, 3.4), .13, .27, bev=0, ends=False)
            g.beam(RED, (-2.8, 0, 4.2), (2.8, 0, 4.2), .34, .34, bev=0)
    b0, b1, arch = site.bridge
    L = np.linalg.norm(b1 - b0)
    t = (b1 - b0) / L
    n = np.array([-t[1], t[0]])
    us = np.linspace(0, L, 6)
    zz = G.ZP + arch(us / L)
    rail = lambda o, a, b: np.array([[(*(b0 + t * u + n * o), z + a), (*(b0 + t * u + n * o), z + b)] for u, z in zip(us, zz)])
    g.grid('trim:plank', np.array([[(*(b0 + t * u - n), z), (*(b0 + t * u + n), z)] for u, z in zip(us, zz)]))
    for o in (-1.05, 1.05):
        for f in (False, True):
            g.grid(RED, rail(o, -.3, .06), flip=f)
            g.grid(RED, rail(o, .72, .84), flip=f)
    for p_, c, r, k in site.lamps:                             # 石灯笼：夜里远远一串光点
        if k == 'lantern' and r > 6.5:
            x, y, z = p_
            base = z - 1.33
            g.box(ST, (x, y, base + .55), (.34, .34, 1.1), bev=0, skip='zZ')
            g.box('lamp:paper', (x, y, base + 1.33), (.36, .36, .34), bev=0, skip='zZ')
            g.add(ST, np.array([[(x + a * .5, y + b * .5, base + 1.5), (x + c_ * .5, y + d * .5, base + 1.5), (x, y, base + 1.9)] for (a, b), (c_, d) in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1)))]))


def trees(g, site):
    """每棵树三到四张大卡片，法线朝外；竹林合成一丛丛。"""
    q = np.random.default_rng(12)
    leaf = {'broad': 'broad0', 'light': 'broad1', 'ever': 'ever', 'pine': 'needle', 'sakura': 'sakura', 'maple': 'maple'}
    V, UV, N, A = [], [], [], []

    def puff(c, r, name, ao):
        u0, v0, u1, v1 = RECTS['leaf:' + name]
        a = q.uniform(0, math.pi)
        for k in range(3):
            if k < 2:
                R_, U_ = np.array([math.cos(a + k * 1.571), math.sin(a + k * 1.571), 0]), np.array([0, 0, .86])
            else:
                R_, U_ = np.array([math.cos(a), math.sin(a), .1]), np.array([-math.sin(a), math.cos(a), .25])
            v = np.array([c - R_ * r - U_ * r, c + R_ * r - U_ * r, c + R_ * r + U_ * r, c - R_ * r + U_ * r])
            V.append(v)
            UV.append([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
            N.append(unit(v - c + (0, 0, r * .55)))
            A.append([ao - .16, ao - .16, ao, ao])
    for x, y, z, k, s in site.back:
        h = (9.0 if k == 'pine' else 8.2) * s
        r = {'pine': 1.9, 'sakura': 2.7, 'maple': 2.3}.get(k, 2.75) * s
        c = np.array([x, y, z + h - r * 1.0])
        puff(c, r * 1.12, leaf[k], q.uniform(.86, 1.))
    for x, y in kit_cluster(site.trees[2], 3.0):
        z = float(G.height(x, y))
        puff(np.array([x, y, z + 5.6]), 2.1, 'bamboo', q.uniform(.86, 1.))
    c0 = np.array([-14.6, 10.8, G.ZC])                         # 御神木
    g.cyl('trim:bark', c0 - (0, 0, .4), c0 + (0, 0, 8.5), 1.5, .6, 7, (False, False), rings=2)
    for a, r, z, s in ((0, 0, 11.8, 3.3), (.6, 4.0, 9.2, 2.9), (1.9, 4.2, 9.6, 2.9), (3.1, 4.0, 9.0, 3.0), (4.3, 4.2, 9.5, 2.9), (5.4, 4.0, 9.1, 2.9)):
        puff(c0 + (r * math.cos(a), r * math.sin(a), z), s, 'ever', .95)
    g.add('leaf', np.array(V), UV=np.array(UV), N=np.array(N), ao=np.array(A), sway=.2, bake=False)


def kit_cluster(P, r):
    """点集抽稀成一丛一个中心。"""
    out = []
    for p in P:
        if all((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 > r * r for q in out):
            out.append(p)
    return out


def build(site, col, log=print):
    g = Geo(77)
    n = [0]
    tag = []
    for name, f in (('地形', lambda: terrain(g)), ('建筑', lambda: buildings(g)), ('鸟居桥灯', lambda: gates(g, site)), ('树', lambda: trees(g, site))):
        f()
        t = kit.triangles(g.b)
        k = sum(len(v[0]) for v in t.values())
        tag.append('%s %d' % (name, k - n[-1]))
        n.append(k)
    log('远景 %d 面（%s）' % (n[-1], '，'.join(tag)))
    return [SC.to_mesh('V_far', {m: (np.round(P, 4), N, np.round(U, 5), C) for (o, m), (P, N, U, C, _) in t.items()}, col)]
