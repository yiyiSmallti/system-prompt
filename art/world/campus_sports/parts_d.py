# -*- coding: utf-8 -*-
"""泳池、网球场、篮球半场、园艺部、前庭、车棚、单杠角、散落小件。"""
from world import *
from parts_b import bunting, guitar, chair, ring_bench, hurdle
from parts_c import water_bottle, bag, basket_cart


def chain(K, C, P, h=3.0, post=2.4, skin='p:teal', closed=False, sway=0.):
    """铁丝网围栏：圆管立柱、上下横杆、网面、混凝土脚。"""
    P = list(P) + ([P[0]] if closed else [])
    for a, b in zip(P, P[1:]):
        l = hypot(b[0] - a[0], b[1] - a[1]); n = max(1, round(l / post)); q = lambda t, z: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, z)
        for i in range(n): K.cyl(q(i / n, G0 - .02), q(i / n, G0 + h + .06), .038, n=6, skin=skin, caps='1')
        for z in (.08, h): K.cyl(q(0, G0 + z), q(1, G0 + z), .026, n=5, skin=skin, caps='')
        m = max(1, round(l / 7.68))
        for i in range(m): u0, u1 = l * i / m, l * (i + 1) / m; K.sheet([q(i / m, G0 + .08), q((i + 1) / m, G0 + .08), q((i + 1) / m, G0 + h), q(i / m, G0 + h)], 'k:chain', .012, uvm=[(u0, 0), (u1, 0), (u1, h - .08), (u0, h - .08)])
        d = ((b[1] - a[1]) / l * .06, -(b[0] - a[0]) / l * .06); C.prism([(a[0] + d[0], a[1] + d[1]), (a[0] - d[0], a[1] - d[1]), (b[0] - d[0], b[1] - d[1]), (b[0] + d[0], b[1] + d[1])], -.2, G0 + max(h, 3.))
    K.cyl((*P[-1], G0 - .02), (*P[-1], G0 + h + .06), .038, n=6, skin=skin, caps='1')


# ===================== 泳池 =====================
def pool(K, C, L, A_):
    X0, Y0, X1, Y1 = -70.5, 46., -32., 71.; px0, px1, py0, py1 = -64.5, -39.5, 50.5, 63.; zd = G0 + .32; zw = zd - .16
    # 台面：带池子的洞
    D = Ground(); D.add('pooldeck', rect(X0 - .1, Y0 - .1, X1 + .1, Y1 + .1)); D.add('sky', rect(px0 - 1.1, py0 - 1.1, px1 + 1.1, py1 + 1.1)); D.add('pooldeck', rect(px0 - .95, py0 - .95, px1 + .95, py1 + .95))
    for i in range(1, 16): x = X0 + (X1 - X0) * i / 16; D.add('conc', rect(x - .014, Y0, x + .014, Y1))
    for i in range(1, 11): y = Y0 + (Y1 - Y0) * i / 11; D.add('conc', rect(X0, y - .014, X1, y + .014))
    for x in (px0 - 1.32, px1 + 1.2): D.add('conc', rect(x, py0 - 1.2, x + .12, py1 + 1.2)); [D.add('navy', rect(x + .03, py0 - 1.1 + k * .3, x + .09, py0 - .94 + k * .3)) for k in range(49)]
    def word(t, x, y, k, tag, turn=0):
        c, s_ = cos(radians(turn)), sin(radians(turn))
        for loops, dx in [g for g in glyphs(t) if g[0]]: D.add(tag, *[[(x + ((p[0] + dx) * c - p[1] * s_) * k, y + ((p[0] + dx) * s_ + p[1] * c) * k) for p in l] for l in loops])
    word('池边慢走', -56.2, 47.9, .62, 'poolline'); word('水深 1.2 米', -44.8, 47.9, .5, 'poolline'); word('先热身再下水', -56.4, 64.5, .5, 'poolline')
    for i in range(6): word(str(i + 1), px1 + 1.9, py0 + (py1 - py0) / 6 * (i + .5) + .0, .8, 'poolline', 90)
    D.add('none', rect(px0, py0, px1, py1)); D.ring(rect(px0 - .3, py0 - .3, px1 + .3, py1 + .3)); D.ring(rect(-66.8, 66.3, -45.2, 71)); D.ring(rect(X0 + .6, Y0 + .6, X1 - .6, Y1 - .6)); D.solve(); D.emit(K, zd)
    for (a, b) in (((X0 - .1, Y0 - .1), (X1 + .1, Y0 - .1)), ((X1 + .1, Y0 - .1), (X1 + .1, Y1 + .1)), ((X0 - .1, Y1 + .1), (X0 - .1, Y0 - .1))):
        l = hypot(b[0] - a[0], b[1] - a[1]); n = max(1, round(l / 5)); [K.poly([(*lerp(a, b, i / n), G0 - .05), (*lerp(a, b, (i + 1) / n), G0 - .05), (*lerp(a, b, (i + 1) / n), zd), (*lerp(a, b, i / n), zd)], 's:tile', vo=G0 - .05) for i in range(n)]
    zb = zd - 1.5
    for a, b in (((px0, py0), (px0, py1)), ((px0, py1), (px1, py1)), ((px1, py1), (px1, py0)), ((px1, py0), (px0, py0))): K.poly([(*a, zb), (*b, zb), (*b, zd), (*a, zd)], 's:tile', vo=zb)
    K.poly([(px0, py0, zb), (px1, py0, zb), (px1, py1, zb), (px0, py1, zb)], 'g:poolin')
    lane = (py1 - py0) / 6
    for i in range(6): y = py0 + lane * (i + .5); K.poly([(px0 + 1.6, y - .12, zb + .006), (px1 - 1.6, y - .12, zb + .006), (px1 - 1.6, y + .12, zb + .006), (px0 + 1.6, y + .12, zb + .006)], 'g:poolline')
    nx = 5; [K.poly([(px0 + (px1 - px0) * i / nx, py0, zw), (px0 + (px1 - px0) * (i + 1) / nx, py0, zw), (px0 + (px1 - px0) * (i + 1) / nx, py1, zw), (px0 + (px1 - px0) * i / nx, py1, zw)], 'M_water') for i in range(nx)]
    K.sweep([(-.04, -.08), (.0, -.08), (.0, .0), (.34, .0), (.34, .04), (.31, .06), (-.01, .06), (-.04, .04), (-.04, -.08)][::-1][::-1], [(px0, py0, zd), (px0, py1, zd), (px1, py1, zd), (px1, py0, zd)][::-1], 'p:cloth', True)
    for i in range(1, 6):                                             # 泳道绳
        y = py0 + lane * i; n = 50; c = ['p:sky2', 'p:cloth', 'p:pink2', 'p:cloth', 'p:sky2'][i - 1]
        for k in range(n): a, b = px0 + .1 + (px1 - px0 - .2) * k / n, px0 + .1 + (px1 - px0 - .2) * (k + 1) / n; K.cyl((a, y, zw + .02), (b, y, zw + .02), .05, n=5, skin=c if k % 3 else 'p:cloth', caps='') if k % 2 == 0 or True else None
    for i in range(6):                                                # 出发台
        y = py0 + lane * (i + .5)
        with K.at(px1 + .62, y, zd, 90): K.box(-.26, -.34, 0, .26, .3, .34, 'p:cloth', .02, 'b'); K.slab([(-.36, .34), (.3, .34), (.3, .5), (-.36, .4)], -.27, .27, 'p:sky2'); K.poly([(-.18, .305, .06), (.18, .305, .06), (.18, .305, .3), (-.18, .305, .3)][::-1], 'p:navy')
        C.cbox(px1 + .62, y, 0, .7, .6, zd + .5)
    for x, y, a in ((px0 + 3., py0, 0), (px1 - 3., py0, 0), (px0 + 3., py1, 180), (px1 - 3., py1, 180)):      # 扶梯
        with K.at(x, y, zd, a):
            for s in (-.25, .25): K.tube([(s, -.45, .06), (s, -.45, .62), (s, -.3, .78), (s, -.05, .78), (s, .1, .62), (s, .1, -.9)], .024, 7, 'p:silver', caps=False)
            for q in (.0, -.3, -.6): K.box(-.25, .07, -.14 + q, .25, .13, -.1 + q, 'p:cloth', 0)
    # 跳台：两级高的混凝土台子，跳板伸到水上
    with K.at(px0 - 2.9, (py0 + py1) / 2, zd), C.at(px0 - 2.9, (py0 + py1) / 2, 0):
        K.box(-.5, -.7, 0, 1.2, .7, 2.9, 's:conc', .04, 'b'); K.box(-.8, -.95, 2.9, 2.1, .95, 3.05, 'p:cloth', .03); K.box(-.4, -.32, 3.05, 3.9, .32, 3.12, 'p:sky2', .012); K.box(3.5, -.3, 3.12, 3.88, .3, 3.126, 'p:cloth', 0, 'b'); K.cbox(1.75, 0, 3.05, .16, .7, .09, 'p:grey3', .01, 'b')
        for s in (-1, 1): K.rail([(-.72, s * .88, 3.05), (1.95, s * .88, 3.05)], .95, 'p:pink2', 1.3, .022, 1)
        for s in (-.26, .26): K.tube([(-1.95, s, 0), (-.78, s, 3.05), (-.78, s, 4.)], .026, 6, 'p:silver', caps=False)
        for i in range(10): t = (i + .7) / 10.4; K.beam((-1.95 + 1.17 * t, -.26, 3.05 * t), (-1.95 + 1.17 * t, .26, 3.05 * t), .09, .03, 'p:silver', False)
        K.sign(-.25, .5, .95, 1.6, 'prop/mural_swim', -.7, .012); C.box(-2.2, -.95, 0, 1.3, .95, 4.)
    changing(K, C, L, zd)
    # 围栏：矮砖墙加铁丝网，门锁着
    gx0, gx1 = -36.9, -34.9
    for path in ([(X0, 72.2), (X0, Y0), (gx0, Y0)], [(gx1, Y0), (X1, Y0), (X1, 72.2)]):          # 东西两边一直接到北墙
        K.sweep([(.13, 0), (.13, .5), (.17, .52), (.17, .6), (-.17, .6), (-.17, .52), (-.13, .5), (-.13, 0)], [(*p, G0) for p in path], 's:tile')
        for i, (a, b) in enumerate(zip(path, path[1:])): chain_top(K, a, b, G0 + .6, 1.75, i)
    for a, b in (((X0, Y0), (X1, Y0)), ((X1, Y0), (X1, 72.4)), ((X0, 72.4), (X0, Y0))): d = .2; C.box(min(a[0], b[0]) - d, min(a[1], b[1]) - d, -.3, max(a[0], b[0]) + d, max(a[1], b[1]) + d, 4.)
    for x in (gx0, gx1): K.cbox(x, Y0, G0 - .02, .34, .34, 2.6, 's:stone', .025, 'b'); K.cbox(x, Y0, G0 + 2.58, .46, .46, .12, 's:stone_s', .025); K.ball(x, Y0, G0 + 2.8, .1, 's:stone_s', 8, 5)
    for s in (0, 1):                                                  # 双开铁栅门、链子和大挂锁
        a = gx0 + .17 + s * .84; b = a + .82; K.box(a, Y0 - .03, G0 + .08, a + .05, Y0 + .03, G0 + 2.2, 'p:sky2', .008); K.box(b - .05, Y0 - .03, G0 + .08, b, Y0 + .03, G0 + 2.2, 'p:sky2', .008)
        for z in (.08, .62, 2.14): K.box(a + .05, Y0 - .03, G0 + z, b - .05, Y0 + .03, G0 + z + .06, 'p:sky2', .008, 'ew')
        K.bars((a + .05, Y0), (b - .05, Y0), 6, G0 + .14, G0 + 2.14, .011, 'p:sky2')
    m = (gx0 + gx1) / 2; K.tube([(m + .09 * cos(t), Y0 + .07 * sin(t), G0 + 1.12 + .03 * sin(2 * t)) for t in np.linspace(0, 2 * pi, 11)[:-1]], .014, 5, 'p:silver', closed=True); K.cbox(m, Y0 - .1, G0 + .86, .15, .06, .16, 'p:gold', .015); K.tube([(m - .045, Y0 - .1, G0 + 1.02), (m - .045, Y0 - .1, G0 + 1.09), (m + .045, Y0 - .1, G0 + 1.09), (m + .045, Y0 - .1, G0 + 1.02)], .012, 5, 'p:silver', caps=False)
    K.sign(-39.35, G0 + .95, -37.65, G0 + 2.14, 'prop/poolsign', Y0 - .16, .03, 'p:cloth', back=True); K.sign(-34.2, G0 + .95, -33.35, G0 + 2.43, 'prop/bd_swim', Y0 - .16, .03, 'p:cloth', back=True)
    K.box(gx0, Y0 - .5, G0 - .02, gx1, Y0 - .1, G0 + .16, 's:stone_s', .015, 'b', vo='min'); C.box(gx0, Y0 - .5, -.1, gx1, Y0, G0 + .16)
    # 池边：躺椅、浮板、救生圈、救生椅
    for i, x in enumerate((-60., -57.6, -46., -43.6)):
        with K.at(x, 48.1, zd, 180 + (i % 2) * 6): lounger(K, ['p:sky', 'p:pink', 'p:cloth', 'p:sky'][i])
    with K.at(-52., 64.6, zd, 0):
        for s in (-1, 1): K.beam((s * .42, -.5, 0), (s * .3, -.1, 1.7), .06, .06, 'p:cloth'); K.beam((s * .42, .6, 0), (s * .3, .2, 1.7), .06, .06, 'p:cloth')
        for z in (.4, .8, 1.2): K.beam((-.4 + z * .07, -.5 + z * .235, z), (.4 - z * .07, -.5 + z * .235, z), .05, .04, 'p:cloth')
        K.box(-.34, -.16, 1.7, .34, .3, 1.75, 'p:sky2', .012); K.box(-.34, .26, 1.75, .34, .31, 2.4, 'p:sky2', .012); K.cyl((0, .1, 1.75), (0, .1, 3.3), .02, n=5, skin='p:silver')
        for i in range(8): a, b = pi / 4 * i, pi / 4 * (i + 1); A3, B3 = (.95 * cos(a), .1 + .95 * sin(a), 2.95), (.95 * cos(b), .1 + .95 * sin(b), 2.95); K.poly([A3, B3, (0, .1, 3.3)], 'p:pink2' if i % 2 else 'p:cloth'); K.poly([B3, A3, (0, .1, 3.28)], 'p:offwhite')
    for x in (-68.2, -34.4):                                          # 救生圈架
        with K.at(x, 56.7, zd, 90 if x < -50 else -90):
            K.box(-.03, .02, 0, .03, .08, 1.5, 'p:cloth', .008, 'b')
            with K.at(0, -.04, 1.15, 0, 90): prof = [(.3 + .075 * cos(t), .075 * sin(t)) for t in np.linspace(-pi / 2, 1.5 * pi, 9)]; ring(K, prof, 20)
    for i in range(6): K.box(-41.2 + i * .06, 65., zd, -41.16 + i * .06, 65.35, zd + .5, ['p:sky2', 'p:pink2', 'p:yellow'][i % 3], .012, 'b')
    for x in (-66.4, -51., -36.): L.lamp(x, 56.7 if x != -51. else 65.6, zd + 2.6, '#CFE9FF', 9, 'street')


def ring(K, prof, n, cols=('p:cloth', 'p:red')):
    g = K.sg(); c = [(cos(2 * pi * i / n), sin(2 * pi * i / n)) for i in range(n + 1)]
    for i in range(n):
        for (r0, z0), (r1, z1) in zip(prof, prof[1:]): K.poly([(r0 * c[i][0], r0 * c[i][1], z0), (r0 * c[i + 1][0], r0 * c[i + 1][1], z0), (r1 * c[i + 1][0], r1 * c[i + 1][1], z1), (r1 * c[i][0], r1 * c[i][1], z1)], cols[(i * 8 // n) % 2], g)


def lounger(K, c):
    for s in (-.3, .3): K.beam((s, -.8, .3), (s, .3, .3), .04, .04, 'p:cloth'); K.beam((s, .25, .3), (s, .8, .78), .04, .04, 'p:cloth'); [K.cbox(s, q, 0, .04, .04, .3, 'p:cloth', 0, 'tb') for q in (-.7, .2)]
    K.box(-.28, -.8, .31, .28, .28, .335, c, .006); K.slab([(.27, .315), (.8, .775), (.79, .8), (.26, .335)], -.28, .28, c)


def chain_top(K, a, b, z, h, first=0):
    l = hypot(b[0] - a[0], b[1] - a[1]); n = max(1, round(l / 2.6)); q = lambda t, zz: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, zz)
    for i in range(first, n + 1): K.cyl(q(i / n, z), q(i / n, z + h), .034, n=6, skin='p:sky2', caps='1')
    for zz in (z + .06, z + h - .03): K.cyl(q(0, zz), q(1, zz), .022, n=5, skin='p:sky2', caps='')
    m = max(1, round(l / 7.68)); [K.sheet([q(i / m, z + .04), q((i + 1) / m, z + .04), q((i + 1) / m, z + h - .03), q(i / m, z + h - .03)], 'k:chain', .012, uvm=[(l * i / m, 0), (l * (i + 1) / m, 0), (l * (i + 1) / m, h - .07), (l * i / m, h - .07)]) for i in range(m)]


def changing(K, C, L, zd):
    """更衣室：白墙、水蓝腰线、高窗、男女门、藏青平顶、水箱、淋浴。"""
    x0, x1, y0, y1 = -66., -46., 67., 70.9; zt = zd + 2.85
    with K.at(x0, y0, 0):
        W = x1 - x0; doors = [(4.2, 5.2), (14.8, 15.8)]; hs = [(a, a + 1.5, zd + 1.9, zd + 2.45) for a in (.8, 2.5, 6., 7.8, 10.7, 12.6, 16.5, 18.2)]
        K.wall(0, W, zd, zt, 's:plaster', [(a, b, zd, zd + 2.12) for a, b in doors] + hs, 0, .16, 'p:white', (2.4, 7.65, 10., 12.4, 14.4, 18.1), (zd + .5, zd + 1.3, zd + 1.72, zd + 2.58), door=[(a, b, zd, zd + 2.12) for a, b in doors])
        for a, b in ((0, 4.2), (5.2, 14.8), (15.8, W)): K.box(a, -.02, zd, b, 0, zd + .5, 's:tile', 0, 'nb', vo='min'); K.box(a, -.03, zd + 1.3, b, 0, zd + 1.46, 'p:sky2', 0, 'n'); K.box(a, -.03, zd + 1.5, b, 0, zd + 1.54, 'p:pink2', 0, 'n')
        for h in hs: K.window(h[0], h[2], h[1], h[3], 'frost', 3, 1, .1, .05, .05, .03)
        for (a, b), c, sg in zip(doors, ('p:sky2', 'p:pink2'), ('changing_m', 'changing_f')):
            K.box(a, .06, zd, b, .11, zd + 2.12, c, .015, 'nb'); K.box(a + .82, .02, zd + .95, a + .86, .06, zd + 1.15, 'p:silver', 0, 'n'); K.sign(a + .3, zd + 1.45, a + .7, zd + 1.85, 'prop/' + sg, .06, .012); K.box(a - .1, -.6, zd - .0, b + .1, -.05, zd + .012, 'p:mint', 0, 'b'); K.slab([(0, zd + 2.42), (-.9, zd + 2.3), (-.9, zd + 2.38), (0, zd + 2.56)], a - .25, b + .25, 'p:navy')
        lampwall(K, L, 10., zd + 2.2)
        for i in range(3):                                            # 露天淋浴
            u = 17.0 + i * .95; K.tube([(u, -.05, zd + .9), (u, -.05, zd + 2.15), (u, -.3, zd + 2.2)], .02, 5, 'p:silver'); K.cyl((u, -.3, zd + 2.2), (u, -.34, zd + 2.1), .02, .08, 8, 'p:silver', '1'); K.cbox(u, -.08, zd + 1.0, .09, .05, .09, 'p:red' if i % 2 else 'p:blue')
        K.box(6.2, -.5, zd + .38, 9.4, -.12, zd + .43, 'p:wood1', .01); [K.cbox(u, -.31, zd, .06, .3, .38, 'p:cloth') for u in (6.5, 7.8, 9.1)]; [K.sheet([(u, -.52, zd + .1), (u + .36, -.52, zd + .1), (u + .36, -.52, zd + .44), (u, -.52, zd + .44)], 'c:prop/' + c, .012, [.15, .15, 0, 0]) for u, c in ((6.9, 'towel2'), (8.3, 'towel1'))]
    for yaw, ox, oy, w in ((90, x1, y0, y1 - y0), (-90, x0, y1, y1 - y0)):
        with K.at(ox, oy, 0, yaw): K.wall(0, w, zd, zt, 's:plaster', [(1.2, 2.7, zd + 1.7, zd + 2.4)], 0, .14, 'p:white'); K.window(1.2, zd + 1.7, 2.7, zd + 2.4, 'frost', 2, 1, .1, .05, .05, .03); downpipe(K, .4, zd, zt); acunit(K, 3.2, zd + .1, bracket=False)
    K.box(x0 - .5, y0 - .55, zt, x1 + .5, y1 + .1, zt + .3, 'p:cloth', .03, 't'); K.box(x0 - .56, y0 - .61, zt + .3, x1 + .56, y1 + .1, zt + .38, 'p:navy', .02, '', top='p:navy2')
    K.cyl((x0 + 3.4, y1 - 1.6, zt + .8), (x0 + 3.4, y1 - 1.6, zt + 2.2), .8, n=16, skin='p:aqua', caps='1'); K.cyl((x0 + 3.4, y1 - 1.6, zt + 2.2), (x0 + 3.4, y1 - 1.6, zt + 2.35), .5, .4, 12, 'p:sky2'); [K.cbox(x0 + 3.4 + a * .5, y1 - 1.6 + b * .5, zt + .36, .1, .1, .46, 'p:grey3', 0, 'b') for a in (-1, 1) for b in (-1, 1)]
    K.box(x0 + 10., y1 - 2.2, zt + .38, x0 + 11.6, y1 - 1., zt + 1.2, 'p:offwhite', .03, 'b'); K.cyl((x0 + 14, y1 - 1.4, zt + .3), (x0 + 14, y1 - 1.4, zt + 1.), .1, n=8, skin='p:grey2')
    with K.at(x1, y1, 0, 180): K.wall(0, W, G0 - .05, zt, 's:plaster')


# ===================== 网球场 =====================
def tennis(K, C, L):
    x0, y0, x1, y1 = -69.5, -54.5, -35.5, -37.; g0, g1 = -46.6, -44.4
    chain(K, C, [(g1, y1), (x1, y1), (x1, y0), (x0, y0), (x0, y1), (g0, y1)], 3.4, 2.5)
    with K.at(g0, y1, G0, 100):                                       # 推开的门
        for u in (.04, 1.06): K.cyl((u, 0, .06), (u, 0, 2.1), .026, n=6, skin='p:teal')
        for z in (.08, 1.05, 2.1): K.beam((.04, 0, z), (1.06, 0, z), .04, .04, 'p:teal', False)
        K.sheet([(.04, 0, .08), (1.06, 0, .08), (1.06, 0, 2.1), (.04, 0, 2.1)], 'k:chain', .012, uvm=[(0, 0), (1.02, 0), (1.02, 2.02), (0, 2.02)])
    with C.at(g0, y1, 0, 100): C.box(0, -.05, 0, 1.1, .05, 3.)
    K.cyl((g0, y1, G0 + 2.5), (g1, y1, G0 + 2.5), .026, n=5, skin='p:teal', caps=''); K.cyl((g0, y1, G0 + 3.4), (g1, y1, G0 + 3.4), .026, n=5, skin='p:teal', caps=''); K.sheet([(g0, y1, G0 + 2.5), (g1, y1, G0 + 2.5), (g1, y1, G0 + 3.4), (g0, y1, G0 + 3.4)], 'k:chain', .012, uvm=[(0, 0), (2.2, 0), (2.2, .9), (0, .9)])
    K.sheet([(-36.2, y1 + .06, G0 + 1.3), (-42.7, y1 + .06, G0 + 1.3), (-42.7, y1 + .06, G0 + 2.36), (-36.2, y1 + .06, G0 + 2.36)], 'c:prop/wind', .014)
    cx, cy = -52.5, -45.75
    for s in (-1, 1): y = cy + s * 6.4; K.cyl((cx, y, G0), (cx, y, G0 + 1.1), .045, n=8, skin='p:teal'); K.ball(cx, y, G0 + 1.12, .05, 'p:gold', 6, 4); K.cyl((cx - .06, y, G0 + .7), (cx + .1, y, G0 + .7), .03, n=6, skin='p:silver', caps='01'); C.cbox(cx, y, 0, .15, .15, 1.2)
    n = 8; zz = lambda t: G0 + .92 + .14 * (2 * t - 1) ** 2
    for i in range(n):
        a, b = i / n, (i + 1) / n; ya, yb = cy - 6.4 + 12.8 * a, cy - 6.4 + 12.8 * b
        K.sheet([(cx, ya, G0 + .04), (cx, yb, G0 + .04), (cx, yb, zz(b) - .05), (cx, ya, zz(a) - .05)], 'k:net', .02, [.03, .03, 0, 0], uvm=[(ya, 0), (yb, 0), (yb, zz(b) - .16), (ya, zz(a) - .16)]); K.sheet([(cx, ya, zz(a) - .07), (cx, yb, zz(b) - .07), (cx, yb, zz(b)), (cx, ya, zz(a))], 'p:cloth', .026, rim=[0, 2] + [1] * (i == n - 1) + [3] * (i == 0))
    K.box(cx - .015, cy - .025, G0, cx + .015, cy + .025, G0 + .93, 'p:cloth', 0, 'b'); C.box(cx - .05, cy - 6.4, 0, cx + .05, cy + 6.4, 1.1)
    with K.at(cx, cy + 7.55, G0, 0), C.at(cx, cy + 7.55, G0, 0):         # 裁判椅
        for s in (-1, 1): K.beam((s * .4, -.4, 0), (s * .28, -.12, 1.5), .05, .05, 'p:cloth'); K.beam((s * .4, .55, 0), (s * .28, .2, 1.5), .05, .05, 'p:cloth')
        for z in (.35, .75, 1.15): K.beam((-.38 + z * .07, -.4 + z * .19, z), (.38 - z * .07, -.4 + z * .19, z), .06, .035, 'p:cloth')
        K.box(-.3, -.16, 1.5, .3, .28, 1.55, 'p:navy2', .012); K.box(-.3, .25, 1.55, .3, .3, 2.1, 'p:navy2', .012); C.cbox(0, 0, 0, .9, 1., 2.)
    r = K.rnd
    for i in range(22): ball3(K, r.uniform(-67, -38), r.uniform(-53.6, -38.), G0, .036, 'tennis')
    with K.at(-37.6, -40.5, G0): basket(K)
    C.cbox(-37.6, -40.5, 0, .6, .6, .9)
    with K.at(-37., -47., G0, -90), C.at(-37., -47., G0, -90): bench(K); C.box(-.9, -.3, 0, .9, .3, .45); racket(K, .3, 0, .47, 20); racket(K, .7, -.28, .02, 80, 70); water_bottle(K, -.4, 0, .46, 'p:lime'); K.sheet([(-.75, -.262, .16), (-.4, -.262, .16), (-.4, -.262, .47), (-.75, -.262, .47)], 'c:prop/towel1', .012, [.2, .2, 0, 0])


def bench(K, w=1.8):
    for i in range(3): K.box(-w / 2, -.24 + i * .165, .41, w / 2, -.1 + i * .165, .45, 'p:wood1', .01)
    for i in range(2): K.box(-w / 2, .27, .56 + i * .16, w / 2, .305, .68 + i * .16, 'p:wood1', .01)
    for s in (-1, 1): K.tube([(s * (w / 2 - .25), -.22, 0), (s * (w / 2 - .25), -.2, .4), (s * (w / 2 - .25), .26, .4), (s * (w / 2 - .25), .31, .86)], .024, 5, 'p:iron'); K.beam((s * (w / 2 - .25), .26, .4), (s * (w / 2 - .25), .3, 0), .04, .04, 'p:iron')


def basket(K):
    for a in (-.2, .2):
        for b in (-.2, .2): K.cyl((a, b, 0), (a * .8, b * .8, .85), .012, n=4, skin='p:silver', caps='')
    for z, k in ((.4, .9), (.62, .85), (.85, .8)): K.tube([(-.2 * k, -.2 * k, z), (.2 * k, -.2 * k, z), (.2 * k, .2 * k, z), (-.2 * k, .2 * k, z)], .01, 4, 'p:silver', closed=True)
    for i in range(18): ball3(K, -.1 + (i % 3) * .1, -.1 + (i // 3 % 3) * .1, .42 + (i // 9) * .075, .036, 'tennis')


def racket(K, x, y, z, yaw=0., tilt=0.):
    with K.at(x, y, z, yaw, tilt):
        K.tube([(.13 * cos(t), .46 + .17 * sin(t), .012) for t in np.linspace(0, 2 * pi, 15)[:-1]], .012, 5, 'p:red', closed=True); K.tube([(-.05, .31, .012), (0, .2, .012), (.05, .31, .012)], .01, 4, 'p:red', caps=False); K.cyl((0, -.06, .012), (0, .21, .012), .017, n=6, skin='p:ink')
        K.sheet([(-.115, .32, .012), (.115, .32, .012), (.115, .6, .012), (-.115, .6, .012)], 'k:net', .004, uvm=[(0, 0), (.6, 0), (.6, .8), (0, .8)])


# ===================== 篮球半场 =====================
def basketball(K, C, L):
    x, y = 17., -69.2
    chain(K, C, [(8.2, -59.4), (8.2, -71.2), (25.8, -71.2), (25.8, -59.4)], 3.6, 2.6, 'p:navy2')
    K.cbox(x, y - .55, G0 - .02, 1.1, .9, .4, 's:conc', .04, 'b'); K.cyl((x, y - .6, G0 + .35), (x, y - .6, 3.35), .1, .085, 10, 'p:navy'); K.beam((x, y - .6, 3.2), (x, y + 1.1, 3.62), .1, .12, 'p:navy'); K.beam((x, y - .6, 2.5), (x, y + .9, 3.4), .06, .06, 'p:navy'); K.cyl((x, y - .6, .9), (x, y - .6, 2.4), .2, n=10, skin='p:pink2', caps='01')
    with K.at(x, y + 1.2, 0, 180):
        K.sign(-.9, 2.92, .9, 3.98, 'prop/backboard', 0, .05, 'p:navy', back=True); K.box(-.6, .0, 3.1, .6, .06, 3.2, 'p:navyd'); K.box(-.6, 0, 3.7, .6, .06, 3.8, 'p:navyd'); K.box(-.12, -.18, 3.1, .12, -.05, 3.18, 'p:red', .01)
        K.tube([(.225 * cos(t), -.42 + .225 * sin(t), 3.17) for t in np.linspace(0, 2 * pi, 17)[:-1]], .012, 6, 'p:orange', closed=True)
        for i in range(8):
            a, b = 2 * pi * i / 8, 2 * pi * (i + 1) / 8; P = [(.13 * cos(a), -.42 + .13 * sin(a), 2.76), (.13 * cos(b), -.42 + .13 * sin(b), 2.76), (.222 * cos(b), -.42 + .222 * sin(b), 3.165), (.222 * cos(a), -.42 + .222 * sin(a), 3.165)]; K.sheet(P, 'c:cut/hoopnet', .006, [.5, .5, 0, 0], uvm=[(i / 4 % 1, 0), (i / 4 % 1 + .25, 0), (i / 4 % 1 + .25, 1), (i / 4 % 1, 1)])
    C.cbox(x, y - .55, 0, 1.1, .9, 3.4)
    ball3(K, 18.9, -62.4, G0, .12, 'basket'); ball3(K, 24.9, -58.2, G0, .12, 'basket')
    with K.at(24.7, -66.4, G0, -90), C.at(24.7, -66.4, G0, -90): bench(K); C.box(-.9, -.3, 0, .9, .3, .45); bag(K, .5, 0, .45, 10, 'p:redd'); water_bottle(K, -.3, .05, .45); K.sheet([(-.75, -.262, .12), (-.42, -.262, .12), (-.42, -.262, .47), (-.75, -.262, .47)], 'c:prop/towel2', .012, [.2, .2, 0, 0])
    with K.at(8.2 + .05, -64.4, 0, 90): K.sign(-.45, G0 + 1.1, .45, G0 + 2.66, 'prop/bd_basket', 0, .03, 'p:wood3', back=True)
    L.lamp(17, -64, 4., range=9)


# ===================== 园艺部 =====================
def garden(K, C, L, A_):
    greenhouse(K, C, L, A_)
    beds = [(-25.6, 47.4, -15.2, 49.6, 'rape'), (-25.6, 51., -15.2, 53.2, 'cabbage'), (-9.6, 47.4, 1.6, 49.6, 'tomato'), (-9.6, 51., 1.6, 53.2, 'corn'), (-9.6, 54.6, -1.2, 56.4, 'carrot'), (-25.6, 54.6, -15.2, 56.4, 'berry')]
    r = K.rnd
    for x0, y0, x1, y1, kind in beds:
        for q in ((x0, y0, x1, y0 + .12), (x0, y1 - .12, x1, y1), (x0, y0 + .12, x0 + .12, y1 - .12), (x1 - .12, y0 + .12, x1, y1 - .12)): K.box(q[0], q[1], GL - .05, q[2], q[3], GL + .24, 'p:wood2', .015, 'b')
        nr = 3 if y1 - y0 > 2 else 2; w = (y1 - y0 - .24) / nr
        for i in range(nr):                                          # 垄
            a = y0 + .12 + w * i; prof = [(0, .08), (.12 * w, .1), (.32 * w, .22), (.68 * w, .22), (.88 * w, .1), (w, .08)]
            for (u0, z0), (u1, z1) in zip(prof, prof[1:]):
                n = 5; [K.poly([(x0 + .12 + (x1 - x0 - .24) * k / n, a + u0, GL + z0), (x0 + .12 + (x1 - x0 - .24) * (k + 1) / n, a + u0, GL + z0), (x0 + .12 + (x1 - x0 - .24) * (k + 1) / n, a + u1, GL + z1), (x0 + .12 + (x1 - x0 - .24) * k / n, a + u1, GL + z1)], 'c:court/soil', uvm=[(.05, u0 / w), (.95, u0 / w), (.95, u1 / w), (.05, u1 / w)]) for k in range(n)]
            sp = dict(rape=.55, cabbage=.62, tomato=.8, corn=.7, carrot=.42, berry=.55)[kind]; n = int((x1 - x0 - .6) / sp)
            for k in range(n):
                x = x0 + .42 + k * sp + r.uniform(-.05, .05); y = a + w / 2 + r.uniform(-.04, .04); z = GL + .2
                if r.random() < .06: continue
                if kind == 'cabbage':
                    K.lathe([(.1, 0), (.17, .08), (.15, .2), (0, .26)], 7, 'p:mint' if (k + i) % 4 else 'p:lav', x, y, z)
                    for q in range(3): K.card(x, y, z - .01, .5, .3, 'cabbage', r.uniform(0, 180), 35, (0, .2)) if q == 0 else K.card(x, y, z - .01, .46, .28, 'cabbage', 60 * q + r.uniform(0, 30), 20, (0, .2))
                elif kind == 'tomato': K.cyl((x, y, z), (x, y, z + 1.45), .012, n=4, skin='p:straw', caps='1'); K.bush(x, y, z, .62, 1.2 + r.uniform(-.1, .1), 'tomato', 2, .3)
                elif kind == 'corn': K.bush(x, y, z, .8, 1.5 + r.uniform(-.2, .15), 'corn', 2, .5)
                elif kind == 'rape': K.bush(x, y, z, .62, .72 + r.uniform(-.06, .1), 'rape', 2, .5)
                elif kind == 'carrot': K.bush(x, y, z, .36, .34, 'carrot', 2, .4)
                else: K.bush(x, y, z, .6, .34, 'berry', 2, .2)
        C.box(x0, y0, -.1, x1, y1, GL + .55)
    for x, y, c, a in ((-15.0, 47.0, 'gd2', 4), (-9.9, 54.2, 'gd4', -6), (-15., 54.2, 'gd3', 6), (-10., 47., 'gd4', 8)):
        c = {'gd2': 'gd2', 'gd3': 'gd3', 'gd4': 'gd4'}[c]
        with K.at(x, y, GL, a): K.box(-.025, 0, 0, .025, .03, .82, 'p:wood2', 0, 'b'); K.sign(-.3, .5, .3, .79, 'prop/' + c, 0, .025, 'p:wood3', back=True)
    # 入口小木拱门和部牌
    with K.at(-12.5, 43.9, GL), C.at(-12.5, 43.9, GL):
        for s in (-1, 1): K.cbox(s * 1.25, 0, -.05, .12, .12, 2.35, 'p:wood2', .015, 'b'); C.cbox(s * 1.25, 0, -.2, .2, .2, 2.4)
        K.box(-1.6, -.05, 2.22, 1.6, .05, 2.34, 'p:wood3', .015); K.box(-1.45, -.04, 1.98, 1.45, .04, 2.06, 'p:wood2', .01); K.sign(-.72, 2.42, .72, 3.0, 'prop/gd1', .0, .04, 'p:wood3', back=True); [K.box(s * .5 - .02, -.035, 2.33, s * .5 + .02, -.006, 2.43, 'p:wood3', 0, 'tb') for s in (-1, 1)]
        for i in range(9): K.card(-1.3 + i * .32, -.07 - .014 * i, 1.75 + .1 * (i % 3), .5, .6, 'ivy', 0, 0, (.0, .25))
    # 矮木篱
    for (a, b), (c, d) in (((-27.4, 44.3), (-13.75, 44.3)), ((-11.25, 44.3), (3.4, 44.3)), ((-27.4, 71.), (-27.4, 44.3)), ((3.4, 44.3), (3.4, 71.))):
        l = hypot(c - a, d - b); n = max(1, round(l / 1.6)); u = ((c - a) / l, (d - b) / l)
        for i in range(n + 1):
            if (i, a, b) in ((n, -27.4, 71.), (0, 3.4, 44.3)): continue        # 转角的立柱只立一根
            K.cbox(a + u[0] * l * i / n, b + u[1] * l * i / n, GL - .03, .09, .09, .82, 'p:cloth', .012, 'b')
        for z in (.3, .6): K.beam((a, b, GL + z), (c, d, GL + z), .03, .07, 'p:cloth', False)
        K.bars((a + u[0] * .1, b + u[1] * .1), (c - u[0] * .1, d - u[1] * .1), int(l / .27), GL + .08, GL + .72, .024, 'p:cloth', .05); q = .06; C.box(min(a, c) - q, min(b, d) - q, -.2, max(a, c) + q, max(b, d) + q, 1.1)
    # 工具棚
    with K.at(-6.2, 66.6, GL), C.at(-6.2, 66.6, GL):
        K.box(-1.7, -1.1, -.05, 1.7, 1.1, .1, 's:stone', .02, 'b'); K.box(-1.6, -1., .1, 1.6, 1., 2.15, 's:vboard', 0, 'bt', vo=0); [K.box(a - .06, b - .06, .1, a + .06, b + .06, 2.2, 'p:wood3', .012, 'b') for a in (-1.6, 1.6) for b in (-1., 1.)]
        P = [(-1.25, 2.2), (1.35, 2.62), (1.35, 2.72), (-1.25, 2.3)]; K.slab(P, -1.95, 1.95, 's:tileroof', cap='p:wood3'); K.slab([(-.985, 2.1), (.985, 2.1), (.985, 2.56), (-.985, 2.23)], -1.58, 1.58, 'p:wood2', caps=True)
        K.box(-.9, -1.05, .1, .1, -1., 1.98, 'p:term', .012, 'nb'); K.box(-.02, -1.09, 1., .03, -1.05, 1.16, 'p:gold2', 0, 'n'); K.window(.5, 1.1, 1.3, 1.7, 'club_e', 2, 1, -1.06, sill=None); K.sign(-.75, 1.4, -.05, 1.6, 'prop/pl_garden', -1.05, .012, 'p:woodd'); K.box(.42, -1.24, .9, 1.38, -1.02, 1.04, 'p:wood3', .015); [K.bush(.56 + i * .22, -1.13, 1.0, .3, .3, 'tulip' if i % 2 else 'leaf2', 2, .3) for i in range(4)]
        for i, (h, c) in enumerate(((1.5, 'p:silver'), (1.4, 'p:rust'), (1.55, 'p:silver'))): K.tube([(1.75, -.7 + i * .35, .12), (1.68, -.7 + i * .35, h)], .016, 5, 'p:wood1'); K.cbox(1.76, -.7 + i * .35, .1, .05, .2, .24, c, .01)
        C.box(-1.9, -1.2, -.2, 1.95, 1.2, 2.8)
    scarecrow(K, -4.9, 58.9 - 5.2 - .35, GL)
    # 堆肥箱、水桶、独轮车、胶皮管
    for i in range(2):
        with K.at(-1.7 + i * 1.5, 67.6, GL), C.at(-1.7 + i * 1.5, 67.6, GL):
            for k in range(4): K.box(-.65, -.55, .06 + k * .2, .65, -.5, .22 + k * .2, 'p:wood2', .008); K.box(-.65, .5, .06 + k * .2, .65, .55, .22 + k * .2, 'p:wood2', .008); K.box(-.65, -.5, .06 + k * .2, -.6, .5, .22 + k * .2, 'p:wood2', .008); K.box(.6, -.5, .06 + k * .2, .65, .5, .22 + k * .2, 'p:wood2', .008)
            K.lathe([(.62, .5), (.4, .72 + .1 * i), (0, .8 + .1 * i)], 9, 'p:soil', smooth=False); C.box(-.7, -.6, -.1, .7, .6, 1.)
    with K.at(-10.4, 60.9, GL, 40), C.at(-10.4, 60.9, GL, 40):
        K.cyl((-.05, -.62, .2), (.05, -.62, .2), .2, n=12, skin='p:dark', caps='01'); K.slab([(-.55, .3), (.35, .34), (.55, .62), (-.75, .66)], -.32, .32, 'p:term'); K.lathe([(.34, .62), (.2, .74), (0, .8)], 8, 'p:soil', 0, -.1, 0, smooth=False); [K.beam((s * .26, -.5, .3), (s * .3, 1.0, .58), .04, .04, 'p:wood2') for s in (-1, 1)]; [K.beam((s * .28, .3, .38), (s * .28, .36, 0), .035, .035, 'p:iron') for s in (-1, 1)]; C.box(-.4, -.8, -.1, .4, .6, .8)
    K.tube([(-14.2 + .3 * cos(t), 60.6 + .3 * sin(t), GL + .03 + .012 * t) for t in np.linspace(0, 12.5, 30)] + [(-14.9, 60.9, GL + .03), (-15.6, 61.4, GL + .03)], .02, 4, 'p:term', caps=False)
    K.cbox(-15.8, 61.45, GL - .02, .18, .18, .85, 's:stone_s', .02, 'b'); K.tube([(-15.8, 61.36, GL + .7), (-15.8, 61.22, GL + .7), (-15.8, 61.2, GL + .6)], .02, 5, 'p:gold'); C.cbox(-15.8, 61.45, 0, .3, .3, 1.)


def scarecrow(K, x, y, z):
    """穿旧校服的稻草人，戴着草帽，胸口别着 AI 同学借的徽章。"""
    with K.at(x, y, z, -14):
        K.cyl((0, 0, 0), (0, 0, 1.7), .035, n=6, skin='p:wood2'); K.beam((-.75, 0, 1.36), (.75, 0, 1.36), .05, .05, 'p:wood2')
        K.lathe([(.24, .72), (.2, 1.0), (.22, 1.36), (.1, 1.48)], 9, 'p:navy'); K.lathe([(.27, .52), (.23, .74)], 9, 'p:navyd')
        for s in (-1, 1): K.cyl((s * .16, 0, 1.37), (s * .62, 0, 1.33), .09, .085, 7, 'p:navy', '1'); [K.beam((s * .6, 0, 1.33 + .02 * i), (s * .84, .02 * i - .02, 1.24 + .06 * i), .02, .02, 'p:straw') for i in range(3)]
        K.poly([(-.05, -.226, 1.36), (.0, -.232, 1.12), (.05, -.226, 1.36)], 'p:red'); K.ball(0, 0, 1.66, .17, 'p:straw', 10, 7); [K.ball(s * .06, -.155, 1.69, .02, 'p:ink', 5, 3) for s in (-1, 1)]; K.tube([(-.06, -.162, 1.6), (0, -.17, 1.575), (.06, -.162, 1.6)], .008, 4, 'p:redd', caps=False)
        K.lathe([(0, 1.715), (.36, 1.72), (.37, 1.735), (.2, 1.77), (.17, 1.9), (.08, 1.94), (0, 1.94)], 12, 'p:gold2'); K.lathe([(.213, 1.764), (.202, 1.825), (.185, 1.83)], 12, 'p:redd'); K.cbox(.1, -.225, 1.2, .06, .02, .06, 'p:term', .005)


def greenhouse(K, C, L, A_):
    x0, x1, y0, y1 = -26., -16., 62., 67.4; zb = .72; ze = 2.35; zt = 3.75; ym = (y0 + y1) / 2; w = y1 - y0; fr = 'p:cloth'
    d0, d1 = 4.4, 5.6                                                 # 南面门，局部 x
    post = lambda a, z0, b, z1, y, d, c: K.box(a, y, z0, b, y + d, z1, c, 0, 'tb' if z1 - z0 > b - a else 'ew')      # 隔着玻璃能看到背面，所以四面都要
    for yaw, ox, oy, l, door in ((0, x0, y0, 10., True), (180, x1, y1, 10., False), (90, x1, y0, w, False), (-90, x0, y1, w, False)):
        with K.at(ox, oy, 0, yaw):
            hs = [(d0, d1, G0, zb)] if door else []; K.wall(-.08, l + .08, G0 - .05, zb, 's:stone', hs, -.08, 0, vo=G0 - .05); e = .14 if abs(yaw) != 90 else -.1      # 四角合拢：前后两面的窗台通长，两侧的插在中间
            for a, b in ([(-e, d0), (d1, l + e)] if door else [(-e, l + e)]): K.box(a, -.14, zb, b, .1, zb + .08, 's:stone_s', .015 if e > 0 else 0, 'n' if e > 0 else 'new', vo='min')
            for a, b in ([(.1, d0), (d1, l - .1)] if door else [(.1, l - .1)]): K.poly([(b, .1, G0), (a, .1, G0), (a, .1, zb + .078), (b, .1, zb + .078)], 'p:stone')
            for u, s in ((d0, -1), (d1, 1)) if door else (): K.poly([(u, -.08, G0), (u, .1, G0), (u, .1, zb + .02), (u, -.08, zb + .02)][::-s], 's:stone_s', vo='min')
            n = round(l / 1.1); xs = [l * i / n for i in range(n + 1)]
            if door: xs = sorted([q for q in xs if not d0 - .3 < q < d1 + .3] + [d0, d1])
            for q in xs[1:-1]: post(q - .03, zb + .08, q + .03, ze, -.03, .06, fr)
            K.box(-.04, -.04, zb + .08, .04, .04, ze, fr, 0, 'tb'); m = .05 if e > 0 else -.05      # 转角一根方柱；圈梁前后两面通长，两侧的插在中间
            K.box(-m, -.05, ze - .06, l + m, .05, ze + .04, fr, 0, '' if e > 0 else 'ew'); post(.04, 1.6, d0 if door else l - .04, 1.65, -.02, .04, fr); post(d1, 1.6, l - .04, 1.65, -.02, .04, fr) if door else None
            for a, b in zip(xs, xs[1:]):
                if door and a == d0: continue
                K.poly([(a + .03, 0, zb + .08), (b - .03, 0, zb + .08), (b - .03, 0, ze - .06), (a + .03, 0, ze - .06)], 'M_glass')
            if door:
                post(d0, 2.2, d1, ze - .06, -.04, .08, fr)
                K.box(d0, -.12, G0 - .02, d1, .1, G0 + .03, 's:conc', 0, 'nb')
                for a, b in ((d0 + .02, d0 + .598), (d0 + .602, d1 - .02)): post(a, G0 + .04, a + .06, 2.2, .02, .04, 'p:term'); post(b - .06, G0 + .04, b, 2.2, .02, .04, 'p:term'); post(a + .06, G0 + .04, b - .06, G0 + .4, .02, .04, 'p:term'); post(a + .06, 2.12, b - .06, 2.2, .02, .04, 'p:term'); post(a + .06, 1.2, b - .06, 1.26, .025, .035, 'p:term'); K.poly([(a + .06, .04, G0 + .4), (b - .06, .04, G0 + .4), (b - .06, .04, 2.12), (a + .06, .04, 2.12)], 'M_glass')
                K.box(d0 + .52, -.02, 1.02, d0 + .56, .02, 1.2, 'p:gold2', 0, 'n'); K.sign(6.1, 1.72, 7.5, 2.12, 'prop/pl_garden', -.03, .02, 'p:woodd')
            if yaw in (90, -90):
                P = [(0, 0, ze + .04), (l, 0, ze + .04), (l / 2, 0, zt)]; K.poly(P, 'M_glass')
                for a, b in (((0, ze), (l / 2, zt)), ((l, ze), (l / 2, zt)), ((l / 2, ze), (l / 2, zt)), ((l / 4, ze), (l / 4, (ze + zt) / 2)), ((l * .75, ze), (l * .75, (ze + zt) / 2))): K.beam((a[0], 0, a[1]), (b[0], 0, b[1]), .06, .06, fr, False, (0, 1, 0))
    for s in (0, 1):                                                  # 玻璃屋面
        a, b = (y0 - .12, ym) if s == 0 else (y1 + .12, ym); z0 = ze - .06; n = 9
        for i in range(n):
            u, v = x0 - .1 + 10.2 * i / n, x0 - .1 + 10.2 * (i + 1) / n
            if (s, i) == (0, 6):                                      # 一扇撑开的天窗
                P = [(u + .05, a + (b - a) * .55, z0 + (zt - z0) * .55 + .45), (v - .05, a + (b - a) * .55, z0 + (zt - z0) * .55 + .45), (v - .05, b, zt + .03), (u + .05, b, zt + .03)]; K.poly(P, 'M_glass'); K.poly(P[::-1], 'M_glass'); K.beam(P[0], P[1], .05, .05, fr); K.beam(P[0], P[3], .05, .05, fr); K.beam(P[1], P[2], .05, .05, fr); m = .55
            else: m = 1.
            P = [(u + .02, a, z0), (v - .02, a, z0), (v - .02, a + (b - a) * m, z0 + (zt - z0) * m), (u + .02, a + (b - a) * m, z0 + (zt - z0) * m)]; K.poly(P if s == 0 else P[::-1], 'M_glass')
        for i in range(n + 1): u = x0 - .1 + 10.2 * i / n; K.beam((u, a, z0 + .02), (u, b, zt + .02), .05, .06, fr, False)
        K.beam((x0 - .12, a, z0), (x1 + .12, a, z0), .07, .08, fr)
    K.beam((x0 - .14, ym, zt + .04), (x1 + .14, ym, zt + .04), .1, .1, fr)
    # 里面的花架、花盆、挂篮
    K.poly([(x0, y0, G0 + .02), (x1, y0, G0 + .02), (x1, y1, G0 + .02), (x0, y1, G0 + .02)], 's:conc'); r = K.rnd
    for x_0, x_1, y in ((x0 + .4, x0 + 4., y0 + .75), (x1 - 4., x1 - .4, y0 + .75), (x0 + .4, x1 - .4, y1 - .8)):
        K.box(x_0, y - .4, .84, x_1, y + .4, .89, 'p:wood1', .01); [K.box(q - .03, y - .35, G0, q + .03, y + .35, .84, 'p:cloth', 0, 'tb') for q in np.linspace(x_0 + .2, x_1 - .2, max(2, int((x_1 - x_0) / 1.6)))]
        n = int((x_1 - x_0) / .5)
        for i in range(n): plant_pot(K, x_0 + .3 + i * .5, y + r.uniform(-.14, .14), .89, r.uniform(.09, .13), .18, r.choice(['tulip', 'leaf1', 'fern', 'leaf2', 'berry', 'tomato']), r.uniform(.4, .62), r.choice(['p:terra', 'p:cream', 'p:sky', 'p:pink']))
    for x in np.linspace(x0 + 1.4, x1 - 1.4, 5): K.cyl((x, ym, 2.75), (x, ym, zt), .006, n=3, skin='p:dark', caps=''); K.lathe([(0, 2.5), (.08, 2.5), (.17, 2.62), (.18, 2.72), (.16, 2.7), (0, 2.7)], 8, 'p:wood2', x, ym, 0); K.bush(x, ym, 2.52, .62, .42, 'fern' if int(x) % 2 else 'berry', 2, .3)
    with K.at(x1, y0, 0, 90):                                         # 东山墙排风扇
        with K.at(w / 2, -.02, 2.95, 0, 90): prof = [(.31, 0), (.36, 0), (.36, .12), (.31, .12), (.31, 0)]; K.lathe(prof, 14, 'p:grey1', smooth=False); [K.beam((-.33 * cos(t), -.33 * sin(t), .11), (.33 * cos(t), .33 * sin(t), .11), .014, .01, 'p:grey3', False) for t in (.4, 1.45, 2.5)]
    o = A_.new('A_fan', (x1 + .08, ym, 2.95))
    for k in range(4):
        a = pi / 2 * k; P = [(0, .06 * cos(a) - .03 * sin(a), .06 * sin(a) + .03 * cos(a)), (.03, .28 * cos(a) - .09 * sin(a), .28 * sin(a) + .09 * cos(a)), (-.02, .28 * cos(a) + .07 * sin(a), .28 * sin(a) - .07 * cos(a)), (-.02, .06 * cos(a) + .03 * sin(a), .06 * sin(a) - .03 * cos(a))]; o.sheet(P, 'p:sky2', .012)
    o.cyl((-.03, 0, 0), (.04, 0, 0), .065, n=8, skin='p:grey3', caps='01'); L.mover('A_fan', 'turn', [1, 0, 0], 360, 1.6, 'loop')
    C.box(x0 - .15, y0 - .15, -.2, x1 + .15, y1 + .15, 3.2); L.lamp((x0 + x1) / 2, ym, 2.4, '#FFE3B0', 8, 'indoor')


# ===================== 前庭：紫藤架、饮水洗手台、对阵表 =====================
def forecourt(K, C, L):
    # 紫藤架 x -21..-8, y -24.6..-19.4
    x0, x1, y0, y1 = -21., -8., -24.6, -19.6; r = K.rnd
    for x in np.linspace(x0, x1, 5):
        for y in (y0, y1): K.cbox(x, y, G0 - .02, .42, .42, .5, 's:stone', .03, 'b', vo=0); K.cbox(x, y, G0 + .48, .2, .2, 2.12, 'p:cloth', .02, 'b'); K.cbox(x, y, G0 + 2.43, .3, .3, .12, 'p:cloth', .015); C.cbox(x, y, -.2, .42, .42, 2.8)
        K.beam((x, y0 - .5, 2.78), (x, y1 + .5, 2.78), .09, .16, 'p:cloth')
    for y in (y0, y1): K.beam((x0 - .6, y, 2.64), (x1 + .6, y, 2.64), .1, .14, 'p:cloth')
    for i in range(23): x = x0 - .4 + i * (x1 - x0 + .8) / 22; K.beam((x, y0 - .7, 2.9), (x, y1 + .7, 2.9), .05, .08, 'p:wood1')
    for i in range(96): x, y = x0 - .4 + (x1 - x0 + .8) * ((i * .618) % 1), r.uniform(y0 - .6, y1 + .6); s = r.uniform(1.2, 1.9); K.card(x, y, 2.9 + r.uniform(0, .1), s, s * .8, r.choice(['leaf2', 'leaf1', 'leaf2']), r.uniform(0, 180), r.choice([-74, 74, -60, 62]), (.02, .15))
    for i in range(78): x, y = r.uniform(x0 - .3, x1 + .3), r.uniform(y0 - .4, y1 + .4); h = r.uniform(.5, .95); K.card(x, y, 2.88 - h, h * .36, h, 'wist', r.uniform(0, 180), 0, (.5, 0))
    K.tube([(x0 + .1, y0 + .1, G0 + .3), (x0 + .16, y0 - .02, 1.1), (x0 + .02, y0 + .16, 1.9), (x0 + .5, y0 + .5, 2.86), (x0 + 1.9, y0 + 1.4, 2.98)], .07, 6, 'p:brown', caps=False); K.tube([(x1 - .1, y1 - .1, G0 + .3), (x1 - .2, y1 + .04, 1.3), (x1 - .02, y1 - .2, 2.1), (x1 - .7, y1 - .7, 2.9)], .06, 6, 'p:brown', caps=False)
    for x, y, a in ((-18.4, -23.7, 180), (-14.5, -23.7, 180), (-10.6, -23.7, 180), (-16.4, -20.4, 0), (-12.6, -20.4, 0)):
        with K.at(x, y, G0, a), C.at(x, y, G0, a): bench(K, 2.0); C.box(-1., -.28, 0, 1., .33, .45)
    guitar(K, -13.7, -24.15, G0, 180, -14, 'p:sky2', False); bag(K, -9.5, -23.6, G0 + .45, 0, 'p:teal'); bag(K, -17.0, -20.2, G0, 200, 'p:navy')
    for x in (-17.7, -11.3): K.cyl((x, -22.1, 2.45), (x, -22.1, 2.6), .14, .11, 8, 'M_lamp', '0'); K.beam((x, -22.1, 2.6), (x, -22.1, 2.8), .02, .02, 'p:iron', False); L.lamp(x, -22.1, 2.3, range=7, kind='lantern')
    wash(K, C, L)
    # 对阵表大木板：立在体育馆前庭路口
    with K.at(-6.2, -13.2, G0, 62), C.at(-6.2, -13.2, G0, 62):
        for s in (-1, 1): K.cbox(s * 1.28, .06, -.02, .13, .13, 2.55, 'p:wood3', .015, 'b'); K.cbox(s * 1.28, .06, -.02, .3, .3, .22, 's:stone_s', .02, 'b')
        K.sign(-1.18, .82, 1.18, 2.42, 'prop/bracket', 0, .05, 'p:wood3', back=True); K.slab([(-.32, 2.5), (.44, 2.5), (.06, 2.82)], -1.6, 1.6, 's:tileroof', cap='p:wood3')
        for z in (.95, 2.26): K.box(-1.17, 0, z - .05, 1.17, .045, z + .05, 'p:wood2', .012, 's')      # 背面：两道横档，中间贴海报
        with K.at(0, 0, 0, 180):
            for u, z, c in ((-.92, 1.2, 'a'), (-.28, 1.24, 'b'), (.36, 1.18, 'f')): K.sign(u, z, u + .54, z + .77, 'prop/ps_' + c, 0, .012)
        for i, (u, z, c) in enumerate(((-1.0, .98, 'p:pink'), (1.04, 2.2, 'p:yellow'), (.98, 1.0, 'p:mint'))): K.box(u - .07, -.062, z - .07, u + .07, -.05, z + .07, c, 0, 'n')
        C.box(-1.45, -.1, 0, 1.45, .25, 2.6)


def wash(K, C, L):
    """饮水洗手台：两面用，瓷砖水槽、六个水龙头、两个饮水嘴、网兜里的柠檬肥皂。"""
    with K.at(-14.3, -8.4, G0), C.at(-14.3, -8.4, G0):
        w = 2.4
        K.box(-w - .3, -1.05, -.02, w + .3, 1.05, .1, 's:conc', .02, 'b'); K.box(-w, -.28, .1, w, .28, 1.32, 's:tile', 0, 'b', vo=.1); K.box(-w - .05, -.33, 1.32, w + .05, .33, 1.4, 'p:cloth', .02)
        for s in (-1, 1):
            with K.at(0, 0, 0, 0 if s < 0 else 180):
                K.box(-w, -.8, .42, w, -.28, .5, 'p:cloth', 0, 'ns'); K.box(-w, -.9, .42, w, -.8, .82, 'p:cloth', .02); [K.box(q - .046, -.84, .5, q + .046, -.28, .816, 'p:cloth', 0, 'nb') for q in (-w + .05, w - .05)]; K.poly([(-w + .1, -.8, .505), (w - .1, -.8, .505), (w - .1, -.28, .505), (-w + .1, -.28, .505)], 'p:aqua')
                for q in (-1.7, 0, 1.7): K.box(q - .16, -.78, .1, q + .16, -.3, .42, 's:tile', 0, 'tbn', vo=.1)
                for i in range(4):
                    u = -1.8 + i * 1.2; K.tube([(u, -.28, 1.06), (u, -.42, 1.06), (u, -.46, 1.02), (u, -.46, .95)], .02, 6, 'p:silver'); K.beam((u - .05, -.38, 1.11), (u + .05, -.38, 1.11), .02, .02, 'p:silver'); K.cyl((u, -.38, 1.06), (u, -.38, 1.1), .012, n=5, skin='p:silver')
                    if i in (0, 2): K.ball(u + .28, -.36, .84, .035, 'p:yellow', 7, 5, 1.3); K.tube([(u + .28, -.36, .88), (u + .28, -.36, 1.06), (u + .1, -.33, 1.1)], .006, 3, 'p:pink2', caps=False)
        for u in (-1.2, 1.2): K.lathe([(.05, 1.4), (.04, 1.46), (.12, 1.5), (.16, 1.55), (.14, 1.56), (.02, 1.52)], 10, 'p:silver', u, 0, 0); K.tube([(u - .02, 0, 1.52), (u - .02, 0, 1.6), (u + .02, 0, 1.62)], .012, 5, 'p:silver')
        for s in (-1, 1): K.cyl((s * w * .92, 0, 1.4), (s * w * .92, 0, 2.6), .045, n=8, skin='p:cloth', caps='')
        K.slab([(-1.2, 2.55), (1.2, 2.55), (1.2, 2.62), (0, 2.86), (-1.2, 2.62)], -w - .5, w + .5, 'p:navy', cap='p:cloth'); K.sign(-.62, 2.02, .62, 2.49, 'sign/wash', 0, .04, 'p:white')
        with K.at(0, 0, 0, 180): K.sign(-.62, 2.02, .62, 2.49, 'sign/wash', 0, .04, 'p:white')
        for u in (-.58, .58): K.beam((u, 0, 2.45), (u, 0, 2.6), .03, .03, 'p:iron', False)
        K.beam((-w * .92, 0, 2.47), (w * .92, 0, 2.47), .05, .05, 'p:cloth', False)
        water_bottle(K, 1.7, .1, 1.4, 'p:pink2'); water_bottle(K, 1.95, -.05, 1.4); C.box(-w, -.9, -.1, w, .9, 1.4); L.lamp(*K.w((0, -.8, 2.4)), '#D8F0FF', 6, 'neon')


# ===================== 车棚、单杠角、其它 =====================
def bikeshed(K, C, L):
    x0, x1, y0, y1 = -29., -9.5, -70.2, -66.2; n = 6; z = lambda y: 2.35 + (y - y0) * .09
    for i in range(n + 1):
        x = x0 + .5 + (x1 - x0 - 1.) * i / n; K.cyl((x, y0 + .35, G0), (x, y0 + .35, z(y0 + .35)), .055, n=8, skin='p:cloth', caps=''); K.cbox(x, y0 + .35, G0 - .02, .3, .3, .14, 's:conc', .02, 'b')
        with K.at(0, 0, 0, 0): K.slab([(y0 + .1, z(y0 + .1) - .1), (y0 + .5, z(y0 + .5) - .28), (y1 - .1, z(y1 - .1) - .08), (y1 - .1, z(y1 - .1)), (y0 + .1, z(y0 + .1))], x - .04, x + .04, 'p:cloth')
        K.beam((x, y0 + .35, 1.6), (x, y0 + 1.5, z(y0 + 1.5) - .15), .05, .05, 'p:cloth', False); C.cbox(x, y0 + .35, -.1, .3, .3, 2.6)
    K.poly([(x0, y0, z(y0) + .06), (x1, y0, z(y0) + .06), (x1, y1, z(y1) + .06), (x0, y1, z(y1) + .06)], 's:corr'); K.poly([(x0, y1, z(y1)), (x1, y1, z(y1)), (x1, y0, z(y0)), (x0, y0, z(y0))], 'p:offwhite')
    for y in (y0, y1): K.box(x0 - .055, y - .05, z(y) - .064, x1 + .055, y + .05, z(y) + .124, 'p:navy', .015)
    for x in (x0, x1): K.beam((x, y0, z(y0) + .03), (x, y1, z(y1) + .03), .08, .18, 'p:navy')
    K.tube([(x0 + .7, y0 + 1.1, .55), (x1 - .7, y0 + 1.1, .55)], .03, 6, 'p:silver'); m = 27
    for i in range(m): x = x0 + .9 + (x1 - x0 - 1.8) * i / (m - 1); K.tube([(x, y0 + 1.1, .55), (x, y0 + .8, .5), (x, y0 + .8, G0)], .014, 4, 'p:silver', caps=False)
    for i in range(3): K.box(x0 + 5.6 + i * 6., y1 - 1.4, z(y1) - .16, x0 + 6.8 + i * 6., y1 - 1.25, z(y1) - .1, 'M_lamp', 0, 't'); L.lamp(x0 + 6.2 + i * 6., y1 - 1.3, 2.3, range=6)


def playground(K, C, L):
    """单杠、云梯、半埋轮胎。"""
    y = -63.4
    for i, h in enumerate((1.1, 1.45, 1.8)):
        x = 31.6 + i * 2.1; K.cyl((x, y, h + G0), (x + 1.8, y, h + G0), .02, n=8, skin='p:silver', caps='')
        for u in (x, x + 1.8): K.cyl((u, y, G0 - .02), (u, y, G0 + h + .06), .045, n=8, skin=['p:red', 'p:yellow', 'p:sky2'][i]); K.cbox(u, y, G0 - .02, .3, .3, .1, 's:conc', .02, 'b'); C.cbox(u, y, 0, .18, .18, 2.)
        C.box(x, y - .04, h - .05, x + 1.8, y + .04, h + .2, True)
    x0, x1 = 39.6, 44.4
    for x in (x0, x1):
        for s in (-.45, .45): K.cyl((x, y + s, G0 - .02), (x, y + s, 2.35), .04, n=8, skin='p:term'); C.cbox(x, y + s, 0, .16, .16, 2.3)
        for q in (.6, 1.1, 1.6): K.cyl((x, y - .45, q), (x, y + .45, q), .018, n=6, skin='p:silver', caps='')
    for s in (-.45, .45): K.cyl((x0, y + s, 2.33), (x1, y + s, 2.33), .032, n=8, skin='p:term')
    for i in range(12): x = x0 + .35 + i * (x1 - x0 - .7) / 11; K.cyl((x, y - .45, 2.33), (x, y + .45, 2.33), .018, n=6, skin='p:silver', caps='')
    for i in range(7):                                                # 半埋的彩色轮胎
        x = 33. + i * .85; c = ['p:red', 'p:yellow', 'p:sky2', 'p:term', 'p:pink2', 'p:orange', 'p:lav'][i]
        with K.at(x, -67.2, G0 + .02, 0, 90): ring(K, [(.27, -.09), (.4, -.1), (.42, -.06), (.42, .06), (.4, .1), (.27, .09), (.27, -.09)], 16, (c, c))
        C.cbox(x, -67.2, 0, .8, .26, .5)


def grove(K, C, L):
    """西南小树林：踏石、横木、鸟屋、园艺部给猫做的木窝。"""
    r = K.rnd
    for i in range(13):                                               # 从网球场北侧绕进来的踏石
        t = i / 12; x, y = -33.6 - 20 * t + 1.1 * sin(t * 9), -57.2 - 6.4 * t * t - .8 * sin(t * 7); n = 8; q = r.uniform(.3, .42); P = [(x + q * (1 + .12 * sin(3 * a + i)) * cos(a), y + q * .8 * (1 + .1 * cos(2 * a + i)) * sin(a)) for a in [2 * pi * k / n for k in range(n)]]
        K.poly([(p[0], p[1], GL + .035) for p in P], 'p:stone2' if i % 3 else 'p:stone'); [K.poly([(*a, GL - .02), (*b, GL - .02), (*b, GL + .035), (*a, GL + .035)], 'p:stone') for a, b in zip(P, P[1:] + P[:1])]
    with K.at(-56.0, -65.4, GL, 24), C.at(-56.0, -65.4, GL, 24):         # 横倒的木头当凳子
        K.cyl((-1.1, 0, .22), (1.1, 0, .22), .24, .22, 10, 'p:brown', ''); [K.cyl((s * 1.1, 0, .22), (s * 1.102, 0, .22), .24 if s < 0 else .22, n=10, skin='p:wood1', caps='1') for s in (-1, 1)]; K.cyl((.4, .1, .4), (.62, .16, .72), .05, .03, 5, 'p:brown', '1'); C.box(-1.1, -.22, 0, 1.1, .22, .44)
        for a, b, k in ((-.6, -.3, .9), (-.45, -.38, .6), (.8, .3, .8)): K.cyl((a, b, 0), (a, b, .09 * k), .02 * k, n=6, skin='p:cream', caps=''); K.lathe([(.07 * k, .08 * k), (.05 * k, .12 * k), (0, .14 * k)], 8, 'p:redd', a, b)
    with K.at(-59.6, -62.6, GL, -28), C.at(-59.6, -62.6, GL, -28):       # 猫窝
        K.box(-.42, -.3, .1, .42, .32, .52, 's:vboard', 0, 't', vo=0); [K.cbox(a, b, 0, .07, .07, .12, 'p:wood3', 0, 'tb') for a in (-.36, .36) for b in (-.24, .26)]; K.cyl((-.1, -.307, .3), (-.1, -.29, .3), .15, n=14, skin='p:dark', caps='0')
        K.slab([(-.42, .445), (0, .725), (0, .76), (-.42, .48)], -.52, .52, 'p:redd', skip=(1,)); K.slab([(0, .725), (.42, .445), (.42, .48), (0, .76)], -.52, .52, 'p:redd', skip=(3,))
        for x in (-.42, .42): T_ = [(x, -.3, .52), (x, .32, .52), (x, .01, .74)]; K.poly(T_ if x > 0 else T_[::-1], 'p:wood1')
        K.sign(.1, .3, .4, .48, 'prop/pl_garden', -.3, .012, 'p:woodd'); K.lathe([(.1, 0), (.13, .06), (.11, .06), (.08, .02), (0, .02)], 10, 'p:sky2', .05, -.62); K.lathe([(.1, 0), (.13, .06), (.11, .06), (.08, .045), (0, .045)], 10, 'p:pink2', -.3, -.58); K.box(-.4, -.27, .1, .4, .28, .16, 'p:pink', .02, 'b'); C.box(-.45, -.35, 0, .45, .4, .7)
    for x, y, z, a in ((-54.36, -60.75, 2.35, 200), (-38.6, -61.1, 2.2, 160)):      # 树干上的鸟屋
        with K.at(x, y, z, a): K.box(-.11, -.12, 0, .11, .1, .26, 'p:sky' if a > 180 else 'p:cream', .01); K.slab([(-.2, .24), (.16, .24), (-.02, .4)], -.16, .16, 'p:navy2'); K.cyl((0, -.125, .15), (0, -.11, .15), .035, n=10, skin='p:dark', caps='0'); K.beam((0, -.12, .07), (0, -.2, .07), .015, .015, 'p:wood2')


def petals(K, trees):
    """树下的落花：贴地薄片，叠层高度错开。"""
    r = K.rnd; done = []
    for x, y, z, n in trees:
        for i in range(n):
            a, d = r.uniform(0, 2 * pi), r.uniform(.6, 3.6); s = r.uniform(1.1, 1.9); q = r.uniform(0, 360); px, py = x + d * cos(a), y + d * sin(a)
            used = {l for u, v, w, l in done if hypot(u - px, v - py) < (w + s) * .71}; l = next(k for k in range(99) if k not in used); done.append((px, py, s, l))      # 互相压着的两片不在同一层
            with K.at(px, py, z + .005 + .0028 * l, q): K.poly([(-s / 2, -s / 2, 0), (s / 2, -s / 2, 0), (s / 2, s / 2, 0), (-s / 2, s / 2, 0)], 'c:cut/' + ('petals' if i % 2 else 'petals2'))
