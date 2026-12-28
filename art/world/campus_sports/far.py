# -*- coding: utf-8 -*-
"""远看用的简模（不超过 6000 面）：大形、大色块、屋顶轮廓、窗带。材质和正式模型共用。"""
from world import *
import parts_c

ZT = lambda y: 12.85 - abs(y - 28.4) * .569


def gable(K, x0, x1, y0, y1, z, rise, skin, wall='p:cream'):
    """双坡顶，屋脊沿 x。"""
    m = (y0 + y1) / 2; K.poly([(x0, y0, z), (x1, y0, z), (x1, m, z + rise), (x0, m, z + rise)], skin); K.poly([(x1, y1, z), (x0, y1, z), (x0, m, z + rise), (x1, m, z + rise)], skin)
    K.poly([(x1, y0, z), (x1, y1, z), (x1, m, z + rise)], wall); K.poly([(x0, y1, z), (x0, y0, z), (x0, m, z + rise)], wall)


def quad(K, x0, z0, x1, z1, skin, y=0., b=None):
    """墙面上的一块贴片。窗户没给 b 时，取主模里最近那扇窗的。"""
    if b is None: c = K.w(((x0 + x1) / 2, y, (z0 + z1) / 2)); b = min(K.win, key=lambda q: sum((q[i] - c[i]) ** 2 for i in range(3)))[3] if skin.startswith('c:window') else .5
    K.poly([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], skin, b=b, **({} if skin[0] != 'c' else dict(uvm=[(0, 0), (1, 0), (1, 1), (0, 1)])))


def build(K, G):
    H = simple(G, {'lawn', 'pave', 'conc', 'track', 'turf', 'turf2', 'tgreen', 'tblue', 'bbase', 'bkey', 'gravel', 'none'}, .75); H.emit(K, G0)
    # 围墙、栅栏、树篱
    K.box(-73, 72.2, 0, 73, 73, 2.4, 's:plaster', 0, 'b'); K.box(-73, 72., 2.4, 73, 73, 2.7, 'p:navy', 0, 'b')        # 墙脚一直做到边线，盖住底下的草
    for a, b in ((-72.6, -33.4), (-26.6, -3.4), (3.4, 36.6), (43.4, 72.3)): K.box(-73, a, 0, -72.25, b, .75, 's:stone', 0, 'b'); K.box(-72.95, a, .75, -72.2, b, 1.5, 'p:leafd', 0, 'b')
    for p0, p1 in (((-72.7, -72.65), (-5.2, -72.65)), ((5.2, -72.65), (72.65, -72.65)), ((72.65, -72.65), (72.65, 72.5))):
        l = hypot(p1[0] - p0[0], p1[1] - p0[1]); K.beam((*p0, .42), (*p1, .42), .68, .7, 's:stone'); K.beam((*p0, 1.95), (*p1, 1.95), .06, .08, 'p:iron', False); n = round(l / 14.4)
        for i in range(n + 1): x, y = lerp(p0, p1, i / n); K.cbox(x, y, .77, .66, .66, 1.73, 's:stone', 0, 'b')
        for i in range(0, n, 2): x, y = lerp(p0, p1, (i + .5) / n); K.beam((x, y, .7), (x, y, 1.95), .07, .07, 'p:iron', False)
    for s in (-1, 1): K.cbox(4.35 * s, -72.2, 0, 1.3, 1.3, 3.1, 's:stone', 0, 'b'); K.cbox(4.35 * s, -72.2, 3.1, 1.6, 1.6, .25, 's:stone_s'); K.cbox(4.35 * s, -72.2, 3.35, .4, .4, .5, 'M_lamp', 0, 'b')
    gym(K); canteen(K); club(K); stands(K); rest(K)


def gym(K):
    x0, x1, y0, y1, a, ze, rise, yc = -66., -30., -24.5, -5.5, 9.5, 8.3, 3.7, -15.; R = (a * a + rise * rise) / (2 * rise); zz = lambda t: ze + rise - R + sqrt(max(0, R * R - t * t))
    T = np.linspace(-(a + .8), a + .8, 9)
    for side, (ox, oy, yaw) in enumerate(((x0, y0, 0), (x1, y1, 180))):
        with K.at(ox, oy, 0, yaw):
            K.wall(0, 36, 0, 1.25, 's:stone', y=-.1); K.wall(0, 36, 1.25, 8.3, 's:plaster'); quad(K, 0, 2.42, 36, 2.74, 'p:navy', -.03)
            for i in range(8): quad(K, i * 4.5 + .72, 3.3, i * 4.5 + 3.78, 7.05, 'c:window/gym', -.04)
            for i in range(9): u = min(35.7, max(.3, i * 4.5)); K.slab([(0, 0), (-.78, 0), (-.66, 4.1), (0, 7.7)], u - .3, u + .3, 's:stone', skip=(0, 3))
    for ox, yaw in ((x0, -90), (x1, 90)):
        with K.at(ox, y1 if yaw < 0 else y0, 0, yaw):
            P = [(0, 0), (19, 0)] + [(9.5 - t, zz(t)) for t in np.linspace(-9.5, 9.5, 9)]; K.poly([(p[0], 0, p[1]) for p in P], 's:plaster'); quad(K, 0, 0, 19, 1.25, 's:stone', -.05)
            W = [(9.5 + 4.3, 4.75), *arc(9.5, 5.5, 4.3, 0, 180, 10), (5.2, 4.75)]; K.poly([(p[0], -.06, p[1]) for p in W], 'c:window/arch', uvm=[((p[0] - 5.2) / 8.6, (p[1] - 4.75) / 5.05) for p in W], b=.76)
    for t0, t1 in zip(T, T[1:]):
        K.poly([(x0 - .74, yc + t0, zz(t0) + .05), (x1 + .74, yc + t0, zz(t0) + .05), (x1 + .74, yc + t1, zz(t1) + .05), (x0 - .74, yc + t1, zz(t1) + .05)], 's:metal', 91)
        for x, f in ((x0 - .74, 1), (x1 + .74, -1)): K.poly([(x, yc + t1, zz(t1) - .32), (x, yc + t0, zz(t0) - .32), (x, yc + t0, zz(t0) + .06), (x, yc + t1, zz(t1) + .06)][::f], 'p:white')
    K.box(-59, yc - 1.3, 11.7, -37, yc + 1.3, 12.9, 'p:navy2', 0, 'b')
    K.box(-30.1, -20.5, 0, -24.5, -9.5, 4.72, 's:plaster', 0, 'bw', top='p:grey1'); K.box(-30, -20.6, 4.72, -24.4, -9.4, 4.85, 'p:navy', 0, 'b'); K.box(-24.5, -18.9, 3.56, -20.8, -11.1, 3.88, 'p:navy', 0, 'w')
    for y in (-18.3, -11.7): K.cyl((-21.3, y, .4), (-21.3, y, 3.56), .14, n=6, skin='p:white', caps='')
    with K.at(-24.5, -20.5, 0, 90): quad(K, 3.45, .42, 7.55, 3., 'c:window/lobby', -.03, .8); quad(K, 8.1, 1.05, 10.3, 2.75, 'c:window/lobby', -.03, .7); quad(K, .7, 1.05, 3., 2.75, 'p:gold2', -.03)
    K.box(-24.5, -20.3, 0, -20.6, -9.7, .42, 's:stone_s', 0, 'bw')


def canteen(K):
    X0, X1, Y0, Y1 = -66., -38., 14.6, 28.; z = lambda y: 4.4 - (y - Y0) * .07
    K.box(X0, 5.5, 0, X1, Y0, .46, 'p:wood3', 0, 'b', top='s:wdeck'); K.box(X0, Y0 + .1, 0, X1, Y1, 3.4, 's:plaster', 0, 'bt')
    with K.at(X0, Y0, 0): quad(K, .4, .5, 27.6, 4.35, 'p:sky', .05); [K.bar(.46 + i * 3., .46, .54 + i * 3., 4.35, -.02, .1, 'p:white') for i in range(0, 10, 3)]; K.bar(0, 2.75, 28, 2.9, -.03, .1, 'p:navy'); K.sign(18.6, 2.98, 21.4, 3.73, 'sign/canteen', -.08, .1, 'p:white', b=.9)
    with K.at(X1, Y1, 0, 180): quad(K, 0, 0, 28, 1., 's:stone', -.04); [quad(K, u, 1.7, u + 2.2, 2.6, 'c:window/kitchen', -.03) for u in (2.2, 6.2, 10.2, 21.)]
    P = [(X0 - 1.2, Y0 - 3.), (X1 + 1.2, Y0 - 3.), (X1 + 1.2, Y1 + 1.), (X0 - 1.2, Y1 + 1.)]; K.poly([(*p, z(p[1]) + .4) for p in P], 's:metal'); K.poly([(*p, z(p[1])) for p in P[::-1]], 's:wdeck')
    for a, b in zip(P, P[1:] + P[:1]): K.poly([(*a, z(a[1])), (*b, z(b[1])), (*b, z(b[1]) + .4), (*a, z(a[1]) + .4)], 'p:white')
    for i in range(7): x = X0 + 1.2 + i * 4.27; K.cyl((x, Y0 - 2.4, .46), (x, Y0 - 2.4, 4.6), .08, n=3, skin='p:white', caps='')
    for j in range(2): K.poly([(X0 + 1.2, 23.4 + j * 2.3, z(23.4 + j * 2.3) + .5), (X0 + 25., 23.4 + j * 2.3, z(23.4 + j * 2.3) + .5), (X0 + 25., 25. + j * 2.3, z(25. + j * 2.3) + .95), (X0 + 1.2, 25. + j * 2.3, z(25. + j * 2.3) + .95)], 'p:blue')
    K.box(X0 + 18., Y0 + 7., 4.2, X0 + 20.2, Y0 + 8.6, 5.3, 'p:offwhite', 0, 'b')
    for x in (-63.4, -59., -54.6, -50.6, -41.6): tent(K, x, 8.4, .46, 1.1, 2., 2.4, 'p:cloth', 5)


def tent(K, x, y, z, r, h0, h1, c, n=6):
    K.cyl((x, y, z), (x, y, z + h0), .05, n=3, skin='p:white', caps='')
    for i in range(n): a, b = 2 * pi * i / n, 2 * pi * (i + 1) / n; P = [(x + r * cos(a), y + r * sin(a), z + h0), (x + r * cos(b), y + r * sin(b), z + h0), (x, y, z + h1)]; K.poly(P, c if i % 2 else 'p:cloth')


def club(K):
    X0, X1 = -27., 0.; FL = (.57, 3.77, 6.97)
    K.box(X0, 23.7, 0, 4., 33., FL[0], 's:stone', 0, 'b', top='s:wdeck'); K.mul = .84; K.box(X0, 26., FL[0], X1, 33., 10.2, 's:siding', 0, 'bt'); K.mul = 1.
    with K.at(X0, 26., 0): [(quad(K, i * 5.4 + .4, z + .9, i * 5.4 + 3.2, z + 2.5, 'c:window/club_' + 'eabcd'[(i + int(z)) % 5], -.03), quad(K, i * 5.4 + 3.4, z, i * 5.4 + 5., z + 2.1, 'c:window/door', -.03)) for i in range(5) for z in FL]
    with K.at(X1, 33., 0, 180): [quad(K, i * 5.4 + q, z + .95, i * 5.4 + q + 1.6, z + 2.2, 'c:window/club_' + 'cade'[(i + int(z) + int(q)) % 4], -.03) for i in range(5) for z in FL for q in (.7, 3.1)]; [quad(K, 0, z - .26, 27., z - .06, 'p:wood3', -.04) for z in FL[1:]]; [quad(K, i * 5.4 - .1, FL[0], i * 5.4 + .1, 10.2, 'p:wood3', -.02) for i in range(1, 5)]
    for z in FL[1:]: K.box(X0, 23.7, z - .3, 4., 26., z, 'p:wood3', 0, 'n', top='s:wdeck')
    for z in FL[1:]: K.beam((X0, 23.85, z + 1.), (4., 23.85, z + 1.), .08, .08, 'p:wood3', False); K.poly([(X0, 23.86, z + .1), (4., 23.86, z + .1), (4., 23.86, z + .5), (X0, 23.86, z + .5)], 'p:wood2')
    for x in (-27., -21.6, -16.2, -10.8, -5.4, 0., 3.9): K.cbox(x, 23.85, .57, .18, .18, ZT(23.85) - .8, 'p:wood3', 0, 'bt')
    for f in (0, 1): z = FL[f]; K.slab([(25.9, z), (28.7, z + 1.6), (28.7, z + 1.35), (25.9, z - .25)][::-1], 2., 3.9, 'p:wood3'); K.box(0, 28.7, z + 1.35, 4., 30.8, z + 1.6, 'p:wood3')
    for x, y in ((3.9, 26.), (3.9, 30.7), (.1, 30.7)): K.cbox(x, y, .57, .18, .18, ZT(y) - .8, 'p:wood3', 0, 'bt')
    ye, yb = 22.55, 34.2
    K.poly([(X0 - .7, ye, ZT(ye)), (4.7, ye, ZT(ye)), (4.7, 28.4, 12.85), (X0 - .7, 28.4, 12.85)], 's:tileroof'); K.poly([(4.7, yb, ZT(yb)), (X0 - .7, yb, ZT(yb)), (X0 - .7, 28.4, 12.85), (4.7, 28.4, 12.85)], 's:tileroof')
    K.poly([(X0 - .7, 28.4, 12.6), (4.7, 28.4, 12.6), (4.7, ye, ZT(ye) - .22), (X0 - .7, ye, ZT(ye) - .22)], 'p:wood2'); K.poly([(4.7, 28.4, 12.6), (X0 - .7, 28.4, 12.6), (X0 - .7, yb, ZT(yb) - .22), (4.7, yb, ZT(yb) - .22)], 'p:wood2')
    for x, f in ((X0, -1), (3.98, 1)): K.poly([(x, 24., ZT(24.) - .2), (x, 33., ZT(33.) - .2), (x, 28.4, 12.7)][::f], 's:siding')
    gx, gy = -13.5, 22.72; K.poly([(gx - 2.8, gy + .4, 9.86), (gx + 2.8, gy + .4, 9.86), (gx, gy + .4, 11.85)], 's:siding'); c = arc(gx, 10.86, .56, 0, 360, 12)[:-1]; K.poly([(p[0], gy + .3, p[1]) for p in c], 'c:sign/clock', uvm=[(.5 + (p[0] - gx) / 1.12, .5 + (p[1] - 10.86) / 1.12) for p in c], b=.8)
    for s in (-1, 1): P = [(gx + s * 3.1, gy, 9.86), (gx, gy, 12.06), (gx, 26.9, 12.06), (gx + s * 3.1, 23.2, 9.86)]; K.poly(P[::-1] if s > 0 else P, 's:tileroof'); K.poly([(p[0], p[1], p[2] - .1) for p in (P if s > 0 else P[::-1])], 'p:wood2')
    K.cbox(-3.6, 30.2, 11., .6, .6, 2.6, 's:stone', 0, 'b')
    with K.at(X0, 23.7, 0): K.sign(10.6, 4.0, 16.4, 4.98, 'prop/hang_a', -.05, .03, 'p:navy')


def stands(K):
    for y0, y1 in ((-19., -2.75), (2.75, 19.)):
        for a, b, z in parts_c.TI:
            K.box(a, y0, 0, b, y1, z, 's:conc', 0, 'bw'); K.box(a + .1, y0 + .4, z + .36, a + .5, y1 - .4, z + .42, 'p:seatb', 0, 'b'); K.box(a + .04, y0 + .4, z + .4, a + .1, y1 - .4, z + .8, 'p:seatb' if z != 1.02 else 'p:seatp', 0, 'bns')
        K.box(7.4, y0, 0, 7.7, y1, 2.8, 's:plaster', 0, 'b'); K.box(7.35, y0, 2.8, 7.75, y1, 2.92, 'p:navy', 0, 'b'); K.box(7.7, y0, 0, 10.6, y1, 1.47, 's:conc', 0, 'bw')
        for y in (y0, y1 - .28): K.box(7.7, y, 0, 10.6, y + .28, 2.85, 's:plaster', 0, 'bw')
        with K.at(7.4, y1, 0, -90): quad(K, 0, 0, 16.25, .62, 's:stone', -.04); [quad(K, 4.3 + i * 8., .7, 7.3 + i * 8., 2.6, 'c:prop/mural_' + ('swim' if y0 > 0 else 'run') if i else 'c:prop/mural_' + ('racket' if y0 > 0 else 'ball'), -.03) for i in (0, 1)]
    zf = lambda x: 3.86 + (x - 6.4) * .098
    P = [(6.2, -19.6), (14.7, -19.6), (14.7, 19.6), (6.2, 19.6)]; K.poly([(*p, zf(p[0]) + .03) for p in P], 's:metal'); K.poly([(*p, zf(p[0]) - .1) for p in P[::-1]], 'p:cloth')
    for a, b in zip(P, P[1:] + P[:1]): K.poly([(*a, zf(a[0]) - .16), (*b, zf(b[0]) - .16), (*b, zf(b[0]) + .08), (*a, zf(a[0]) + .08)], 'p:navy')
    for y in (-18.6, -13.6, -9.4, -3.42, 3.42, 9.4, 13.6, 18.6): K.cyl((8.3, y, 1.47), (8.3, y, 3.95), .1, n=3, skin='p:white', caps='')
    with K.at(6.15, 0, 0, -90): K.sign(-2.3, 2.95, 2.3, 3.94, 'sign/field', 0, .1, 'p:white', b=.4)


def rest(K):
    # 计分板、泛光灯、球门、跳远沙坑边
    with K.at(68.6, 0, 0, -90):
        for s in (-1, 1): K.cbox(s * 3.1, .3, 0, .5, .8, 2.6, 'p:navyd', 0, 'b')
        K.box(-4.7, -.12, 2.5, 4.7, .3, 6.95, 'p:navy', 0); K.poly([(-4.5, -.13, 2.7), (4.5, -.13, 2.7), (4.5, -.13, 6.74), (-4.5, -.13, 6.74)], 'c:sign/score', b=.6); K.cyl((0, -.2, 8.06), (0, .28, 8.06), .98, n=14, skin='p:navy', caps='01')
        c = arc(0, 8.06, .9, 0, 360, 14)[:-1]; K.poly([(p[0], -.22, p[1]) for p in c], 'c:sign/clock', uvm=[(.5 + p[0] / 1.8, .5 + (p[1] - 8.06) / 1.8) for p in c], b=.9)
    for x, y, f in ((15.3, 31.8, 58), (15.3, -31.2, 122), (66.4, 31.8, -58), (66.4, -31.2, -122)):
        with K.at(x, y, 0, f): K.cyl((0, 0, 0), (0, 0, 12.3), .16, .1, 5, 'p:grey1', ''); K.cbox(0, 0, 0, .9, .9, .55, 's:conc', 0, 'b'); [(K.box(-1.3, -.3, 11.45 + j * .72, 1.3, 0, 11.98 + j * .72, 'p:dark', 0, 'n'), quad(K, -1.26, 11.5 + j * .72, 1.26, 11.93 + j * .72, 'M_lamp', -.3)) for j in (0, 1)]
    for y, yaw in ((33.05, 0), (-33.05, 180)):
        with K.at(40, y, .12, yaw):
            for s in (-1, 1): K.beam((s * 2.5, 0, 0), (s * 2.5, 0, 2.05), .1, .1, 'p:cloth'); K.sheet([(s * 2.5, 0, 0), (s * 2.5, 1.35, 0), (s * 2.5, .7, 2.), (s * 2.5, 0, 2.05)], 'k:net', .02, uvm=[(0, 0), (1.35, 0), (.7, 2), (0, 2)])
            K.beam((-2.5, 0, 2.05), (2.5, 0, 2.05), .1, .1, 'p:cloth'); K.sheet([(-2.5, 1.35, 0), (2.5, 1.35, 0), (2.5, .7, 2.), (-2.5, .7, 2.)], 'k:net', .02, uvm=[(0, 0), (5, 0), (5, 2), (0, 2)])
    K.box(45., -37.7, .12, 49.4, -35.3, .8, 'p:sky2', 0, 'b')
    # 器材小屋
    K.box(7.7, -30.8, 0, 13.3, -26.7, 2.75, 's:plaster', 0, 'bt'); gable(K, 7.2, 13.8, -31.3, -26.2, 2.75, 1.4, 's:tileroof', 's:plaster'); K.box(9.4, -26.7, .2, 11.8, -26.64, 2.5, 'p:navyd', 0, 's')
    for y in (-24.9, -22.6):                                          # 背心晾绳：远看是几块颜色
        for i in range(6): x = 6.4 + i * 1.08; K.sheet([(x, y, 1.25), (x + .62, y, 1.25), (x + .62, y, 1.85), (x, y, 1.85)], ('p:biby', 'p:bibb', 'p:bibp')[i % 3], .02, rim=())
    # 泳池
    zd = G0 + .32; K.box(-70.6, 45.9, 0, -31.9, 71.1, zd, 's:tile', 0, 'bt'); K.mul = 1.7; K.poly([(-70.6, 45.9, zd), (-31.9, 45.9, zd), (-31.9, 71.1, zd), (-70.6, 71.1, zd)], 'g:pooldeck'); K.mul = 1.; K.poly([(-64.5, 50.5, zd + .02), (-39.5, 50.5, zd + .02), (-39.5, 63., zd + .02), (-64.5, 63., zd + .02)], 'M_water')
    K.box(-66., 67., zd, -46., 70.9, 3.29, 's:plaster', 0, 'bt'); K.box(-66.5, 66.4, 3.29, -45.5, 71., 3.65, 'p:navy', 0, 'b', top='p:navy2'); K.box(-67.9, 56.05, zd, -66.2, 57.45, 3.4, 's:conc', 0, 'b'); K.box(-68.2, 55.8, 3.4, -63.5, 57.7, 3.55, 'p:sky2'); K.cyl((-62.6, 69.3, 3.65), (-62.6, 69.3, 5.5), .8, n=8, skin='p:aqua', caps='1')
    with K.at(-66., 67., 0): [quad(K, a, zd + 1.9, a + 3.2, zd + 2.45, 'c:window/frost', -.03, .4) for a in (.8, 6., 10.7, 16.)]; quad(K, 4.2, zd, 5.2, zd + 2.1, 'p:sky2', -.03); quad(K, 14.8, zd, 15.8, zd + 2.1, 'p:pink2', -.03)
    def net(P, h, z=G0, c='p:teal'):
        for a, b in zip(P, P[1:]): l = hypot(b[0] - a[0], b[1] - a[1]); K.sheet([(*a, z), (*b, z), (*b, z + h), (*a, z + h)], 'k:chain', .02, uvm=[(0, 0), (l, 0), (l, h), (0, h)]); K.beam((*a, z + h), (*b, z + h), .07, .07, c, False); n = max(1, round(l / 18)); [K.beam((*lerp(a, b, i / n), z), (*lerp(a, b, i / n), z + h), .08, .08, c, False) for i in range(n)]
    net([(-70.5, 71.), (-70.5, 46.), (-32., 46.), (-32., 71.)], 1.8, G0 + .6, 'p:sky2'); [K.beam((*a, G0 + .3), (*b, G0 + .3), .28, .6, 's:tile') for a, b in (((-70.5, 71.), (-70.5, 46.)), ((-70.5, 46.), (-32., 46.)), ((-32., 46.), (-32., 71.)))]
    net([(-69.5, -54.5), (-35.5, -54.5), (-35.5, -37.), (-69.5, -37.), (-69.5, -54.5)], 3.4); net([(8.2, -59.4), (8.2, -71.2), (25.8, -71.2), (25.8, -59.4)], 3.6, G0, 'p:navy2')
    K.sheet([(-52.5, -52.15, .16), (-52.5, -39.35, .16), (-52.5, -39.35, 1.05), (-52.5, -52.15, 1.05)], 'k:net', .02, uvm=[(0, 0), (12.8, 0), (12.8, .9), (0, .9)])
    K.cyl((17., -69.8, 0), (17., -69.8, 3.4), .12, n=6, skin='p:navy', caps=''); K.box(16.1, -68.05, 2.92, 17.9, -68., 3.98, 'p:cloth')
    # 园艺部
    for x0, y0, x1, y1, c, h in ((-25.6, 47.4, -15.2, 49.6, 'rape', .75), (-25.6, 51., -15.2, 53.2, 'p:mint', .24), (-9.6, 47.4, 1.6, 49.6, 'tomato', 1.25), (-9.6, 51., 1.6, 53.2, 'corn', 1.5), (-9.6, 54.6, -1.2, 56.4, 'p:leaf', .22), (-25.6, 54.6, -15.2, 56.4, 'p:leaf2', .22)):
        z = GL + .24; K.box(x0, y0, 0, x1, y1, z, 'p:wood2', 0, 'b', top='p:soil')
        if c[1] != ':':                                              # 高的作物：和主模同一套插片，拉宽
            w = (x1 - x0 - .6) / 4; [K.card(x0 + .3 + w * (i + .5), y, z, w, h, c) for i in range(4) for y in (y0 + .65, y1 - .65)]
            continue
        n = 3 if c == 'p:mint' else 2; g = (y1 - y0 - .24) / n; a, b = x0 + .4, x1 - .4
        for i in range(n):                                           # 矮的：细窄的垄，两边露出土
            y = y0 + .12 + g * (i + .5); K.poly([(a, y - .14, z), (b, y - .14, z), (b, y, z + h), (a, y, z + h)], c); K.poly([(b, y + .14, z), (a, y + .14, z), (a, y, z + h), (b, y, z + h)], c)
    K.box(-26., 62., 0, -16., 67.4, .8, 's:stone', 0, 'b', top='p:leaf'); gable(K, -26., -16., 62., 67.4, 2.35, 1.4, 'M_glass', 'M_glass'); K.poly([(-26., 62., .8), (-16., 62., .8), (-16., 62., 2.35), (-26., 62., 2.35)], 'M_glass'); K.poly([(-16., 67.4, .8), (-26., 67.4, .8), (-26., 67.4, 2.35), (-16., 67.4, 2.35)], 'M_glass')
    for x in np.linspace(-26, -16, 3): K.beam((x, 62., .8), (x, 62., 2.35), .07, .07, 'p:cloth', False); K.beam((x, 67.4, .8), (x, 67.4, 2.35), .07, .07, 'p:cloth', False); K.beam((x, 62., 2.35), (x, 64.7, 3.75), .07, .07, 'p:cloth', False); K.beam((x, 67.4, 2.35), (x, 64.7, 3.75), .07, .07, 'p:cloth', False)
    K.beam((-26., 64.7, 3.76), (-16., 64.7, 3.76), .1, .1, 'p:cloth'); K.box(-7.8, 65.6, 0, -4.6, 67.6, 2.3, 's:vboard', 0, 'bt'); gable(K, -8.1, -4.3, 65.2, 67.9, 2.3, .5, 's:tileroof', 'p:wood2')
    # 紫藤架、饮水台、摊位、大树下的长椅
    for x in np.linspace(-21, -8, 4): [K.cbox(x, y, 0, .24, .24, 2.6, 'p:cloth', 0, 'bt') for y in (-24.6, -19.6)]
    K.box(-21.8, -25.2, 2.65, -7.2, -19., 2.95, 'p:leaf2', 0, 'b'); K.poly([(-21.8, -19., 2.64), (-7.2, -19., 2.64), (-7.2, -25.2, 2.64), (-21.8, -25.2, 2.64)], 'p:lav')
    K.box(-16.7, -8.7, 0, -11.9, -8.1, 1.4, 's:tile', 0, 'b'); K.box(-16.7, -9.3, .54, -11.9, -7.5, .94, 'p:cloth'); K.box(-17.2, -9.6, 2.7, -11.4, -7.2, 2.88, 'p:navy')
    for x, y, c in ((-23.4, 20.3, 'p:purple'), (-8.2, 20.3, 'p:navy2'), (-1.2, 6.4, 'p:pink2')): tent(K, x, y, G0, 1.7, 2.1, 2.9, c)
    for x, y, c in ((-18.4, 20.4, 'p:yellow'), (-3.2, 20.5, 'p:term'), (-22.2, 6.4, 'p:leaf'), (-17.4, 6.3, 'p:red'), (-7.6, 6.4, 'p:mint'), (-23.4, 20.3, 'p:purple'), (-8.2, 20.3, 'p:navy')): K.box(x - .9, y - .35, G0, x + .9, y + .35, .9, c, 0, 'b')
    K.lathe([(1.7, G0 + .44), (2.2, G0 + .45), (2.2, G0 + .1)], 10, 'p:wood1', -13, 13)
    # 车棚、单杠
    z = lambda y: 2.41 + (y + 70.2) * .09; P = [(-29., -70.2), (-9.5, -70.2), (-9.5, -66.2), (-29., -66.2)]; K.poly([(*p, z(p[1])) for p in P], 's:corr'); K.poly([(*p, z(p[1]) - .06) for p in P[::-1]], 'p:offwhite'); [K.beam((*a, z(a[1])), (*b, z(b[1])), .08, .2, 'p:navy') for a, b in zip(P, P[1:] + P[:1])]
    for i in range(4): x = -28.5 + 18.5 * i / 3; K.beam((x, -69.85, 0), (x, -69.85, 2.4), .11, .11, 'p:cloth', False)
    for i in range(4): K.box(32.7 + i * 1.5, -67.3, G0, 33.9 + i * 1.5, -67.1, .5, ['p:red', 'p:yellow', 'p:sky2', 'p:pink2'][i], 0, 'b')
    for x, h in ((31.6, 1.2), (34.6, 1.6), (37.6, 1.9)): K.beam((x, -63.4, G0), (x, -63.4, h), .08, .08, 'p:red', False)
    K.beam((31.6, -63.4, 1.2), (37.6, -63.4, 1.9), .05, .05, 'p:silver', False)
    for x in (39.6, 44.4): [K.beam((x, -63.4 + s, 0), (x, -63.4 + s, 2.35), .08, .08, 'p:term', False) for s in (-.45, .45)]
    [K.beam((39.6, -63.4 + s, 2.33), (44.4, -63.4 + s, 2.33), .07, .07, 'p:term') for s in (-.45, .45)]
    for y in (-12.5, 12.5): K.box(67.4, y - 2.1, .5, 68.2, y + 2.1, .56, 'p:sky2'); K.box(68.6, y - 2.1, 0, 68.7, y + 2.1, .7, 'p:sky2' if y > 0 else 'p:pink2', 0, 'b'); K.poly([(68.65, y - 2.1, 1.7), (68.65, y + 2.1, 1.7), (67.1, y + 2.1, 2.3), (67.1, y - 2.1, 2.3)][::-1], 'M_glass')
