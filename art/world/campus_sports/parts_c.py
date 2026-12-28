# -*- coding: utf-8 -*-
"""田径场一带：看台、计分板、球门、器材小屋、跳远、泛光灯、号码背心。"""
from world import *
from parts_b import hurdle, bunting

TI = [(12.6, 13.6, .57), (11.6, 12.6, 1.02), (10.6, 11.6, 1.47)]     # 三级：x 前后、顶面高
AISLE = [(-17.6, -16.4), (-8.6, -7.4), (7.4, 8.6), (16.4, 17.6)]


def seat(K, y, x, z, c):
    """看台座椅，面朝东。x 是椅背一侧。"""
    K.box(x + .06, y - .215, z + .38, x + .46, y + .215, z + .425, c, .018)
    P = [(x + .07, z + .4), (x + .02, z + .4), (x - .05, z + .8), (x - .012, z + .81)]
    with K.at(0, 0, 0, 90):                                          # 局部 y = -x
        K.slab([(-p[0], p[1]) for p in P], y - .215, y + .215, c)
    K.box(x + .18, y - .03, z, x + .28, y + .03, z + .38, 'p:grey3', 0, 'tb')


def stands(K, C, L):
    xb, xw = 7.4, 10.6; r = K.rnd
    for s in (-1, 1):                                                 # 南北两段
        y0, y1 = (-19., -2.75) if s < 0 else (2.75, 19.)
        ais = [a for a in AISLE if y0 < a[0] < y1]
        pf = [(-13.6, G0 - .05), (-10.6, G0 - .05), (-10.6, TI[2][2])]    # 三级连成一个截面挤出，侧面没有拼缝
        for a, b, z in TI[::-1]: pf += [(.02 - b, z), (-b, z - .02)] + ([(-b, z - .45)] if b < 13.6 else [])
        with K.at(0, 0, 0, 90): K.slab(pf, y0, y1, 's:conc', skip=(0, 1))
        for a, b, z in TI: K.box(b - .1, y0 + .02, z, b - .02, y1 - .02, z + .006, 'p:yellow', 0, 'b')
        K.box(xb + .3, y0, G0, xw, y1, TI[2][2], 's:conc', 0, 'bewns', top='s:conc')
        # 走道的半级台阶
        for a0, a1 in ais:
            for a, b, z in TI:
                for q in (1, 2): K.box(b, a0, z - .45 + .15 * (q - 1), b + .333 * (3 - q), a1, z - .45 + .15 * q, 's:stone_s', .012, 'wb', vo='min')
            with C.at(0, 0, 0, 90):
                for a, b, z in TI: C.ramp(a0, a1, -b - 1., -b, z - .45, z)
        # 座椅
        n = int((y1 - y0 - .3) / .54)
        for j, (a, b, z) in enumerate(TI):
            for i in range(n):
                y = y0 + .42 + i * .54
                if any(q[0] - .24 < y < q[1] + .24 for q in ais) or y > y1 - .3: continue
                t = (i + j * 2) % 9; c = 'p:seatp' if t in (0, 1) else 'p:seatw' if t == 4 else 'p:seatb'
                seat(K, y, a + .12, z, c)
        # 后墙：下段混凝土带壁画，上段白墙，压顶
        K.box(xb, y0, G0 - .05, xb + .3, y1, 2.75, 's:plaster', 0, 'b'); K.box(xb - .06, y0 - .06, G0 - .05, xb + .36, y1 + .06, .62, 's:stone', .02, 'b', vo=G0 - .05); K.box(xb - .07, y0 - .07, 2.75, xb + .37, y1 + .07, 2.88, 'p:navy', .02)
        for y in (y0, y1):                                           # 端墙
            q = y - .28 if y == y1 else y; K.box(xb + .3, q, G0 - .05, xw, q + .28, 2.75, 's:plaster', 0, 'bw'); K.box(xb + .3, q - .04, 2.75, xw + .06, q + .32, 2.88, 'p:navy', .02)
            for a, b, z in TI: K.box(a, q, z, b, q + .28, z + .5, 's:plaster', 0, 'bwt'); K.box(a - .01, q - .03, z + .5, b + .02, q + .31, z + .57, 'p:navy', .012)
        with K.at(xb, y1, 0, -90):                                   # 西背面，局部 x 从北到南
            W = y1 - y0
            for i in range(5): u = W * i / 4; K.box(max(0, u - .2), -.12, G0 - .05, min(W, u + .2), 0, 2.75, 's:stone_s', .02, 'nbt', vo=0)
            cells = ('swim', '', 'racket', '') if s > 0 else ('', 'run', '', 'ball')
            for i, c in enumerate(cells):
                if (s > 0 and i in (1, 3)) or (s < 0 and i in (0, 2)): continue
                u0, u1 = W * i / 4 + .36, W * (i + 1) / 4 - .36; h = (u1 - u0) * 220 / 300; z1 = 2.62; z0 = max(.72, z1 - h); K.poly([(u0, -.008, z0), (u1, -.008, z0), (u1, -.008, z1), (u0, -.008, z1)], 'c:prop/mural_' + c, uvm=[(0, 1 - (z1 - z0) / h), (1, 1 - (z1 - z0) / h), (1, 1), (0, 1)])
            i = 1 if s > 0 else 2; u0, u1 = W * i / 4 + .5, W * (i + 1) / 4 - .5       # 器材库卷帘门
            K.box(u0 - .1, -.09, G0, u1 + .1, 0, 2.55, 'p:navyd', .02, 'nb'); K.poly([(u0, -.095, G0 + .02), (u1, -.095, G0 + .02), (u1, -.095, 2.4), (u0, -.095, 2.4)], 's:corr', ud=(0, 0, 1)); K.box((u0 + u1) / 2 - .2, -.13, G0 + .12, (u0 + u1) / 2 + .2, -.09, G0 + .18, 'p:silver', .01, 'n'); K.sign((u0 + u1) / 2 - .52, 2.02, (u0 + u1) / 2 + .52, 2.36, 'prop/hut', -.095, .02, 'p:white')
            lampwall(K, L, W / 2 + .01, 2.3, -.12)
        C.box(xb, y0, -.2, xb + .3, y1, 4.); C.box(xb + .3, y0, -.2, xw, y1, TI[2][2])
        for a, b, z in TI: C.box(a, y0, -.2, b, y1, z)
        for y in (y0, y1 - .28): C.box(xb + .3, y, 0, xw, y + .28, 3.6); [C.box(a, y, 0, b, y + .28, z + 1.1) for a, b, z in TI]
        # 后排平台前的栏杆和长条桌板
        # 走道两侧扶手
        for a0, a1 in ais:
            y = a0 - .02; K.tube([(13.75, y, G0), (13.75, y, 1.05), (10.75, y, 2.4)], .024, 6, 'p:pink2'); K.cyl((10.75, y, 1.46), (10.75, y, 2.42), .024, n=6, skin='p:pink2', caps='1')
    # 中央通道
    for s in (-1, 1):
        with K.at(xb, 2.75 * s, 0, 0 if s > 0 else 180):
            f = 0 if s > 0 else -(xw - xb)
            K.box(f + (.36 if s > 0 else 0), -.06, G0 - .05, f + xw - xb - (0 if s > 0 else .36), 0, .62, 's:stone', .0, 'nb', vo=G0 - .05)
            u = f + (xw - xb) / 2; K.sign(u - .68, 1.25, u + .68, 2.1, 'prop/bracket' if s > 0 else 'prop/chalkside', 0, .04, 'p:wood3'); K.sign(u + .9, 1.3, u + 1.24, 1.78, 'prop/ps_b', 0, .012); K.sign(u - 1.24, 1.3, u - .9, 1.78, 'prop/ps_f', 0, .012)
    # 雨棚
    zf = lambda x: 3.86 + (x - 6.4) * .098; xa, xe = 6.2, 14.7; Y0, Y1 = -19.6, 19.6
    ys = [-18.6, -13.6, -9.4, -3.42, 3.42, 9.4, 13.6, 18.6]
    for y in ys:
        zb = TI[2][2]
        for q in (-.09, .09): K.cyl((8.3, y + q * 1.6, zb), (8.3, y + q * 1.6, zf(8.3) - .3), .065, n=8, skin='p:white', caps='')
        K.cbox(8.3, y, zb, .34, .5, .06, 'p:grey3', .012, 'b')
        P = [(xa + .1, zf(xa + .1) - .12), (8.0, zf(8.) - .4), (8.6, zf(8.6) - .42), (xe - .15, zf(xe - .15) - .1), (xe - .15, zf(xe - .15) - .02), (xa + .1, zf(xa + .1) - .02)]
        with K.at(0, 0, 0, 90): K.slab([(-p[0], p[1]) for p in P], y - .05, y + .05, 'p:white')
        for x in (9.2,): K.beam((8.3, y, zb + 1.4 if zb > 1 else 2.6), (10.6, y, zf(10.6) - .3), .05, .06, 'p:white', False)
        C.cbox(8.3, y, 0, .4, .5, 4.2)
    m = 14
    for i in range(m):                                                # 棚面折板
        a, b = Y0 + (Y1 - Y0) * i / m, Y0 + (Y1 - Y0) * (i + 1) / m
        K.poly([(xa, a, zf(xa)), (xe, a, zf(xe)), (xe, b, zf(xe)), (xa, b, zf(xa))], 's:metal', uvm=[(a, 0), (a, 1), (b, 1), (b, 0)]); K.poly([(xa, b, zf(xa) - .05), (xe, b, zf(xe) - .05), (xe, a, zf(xe) - .05), (xa, a, zf(xa) - .05)], 'p:cloth')
        for d in (a,): K.beam((xa, d + .02, zf(xa) + .03), (xe, d + .02, zf(xe) + .03), .05, .06, 'p:navy2', False)
    for x, o in ((xa, -1), (xe, 1)): K.box(x - .06, Y0 - .06, zf(x) - .16, x + .06, Y1 + .06, zf(x) + .1, 'p:navy', .02)
    for y in (Y0, Y1): K.beam((xa, y, zf(xa) - .03), (xe, y, zf(xe) - .03), .1, .24, 'p:navy')
    for x in (7.2, 9.6, 12., 14.2): K.box(x - .03, Y0 + .05, zf(x) - .13, x + .03, Y1 - .05, zf(x) - .05, 'p:grey2', 0, 'tns')
    for y in (-12.6, 12.6):
        K.box(10.9, y - .55, zf(11) - .3, 11.05, y + .55, zf(11) - .2, 'M_lamp', 0); K.box(10.84, y - .6, zf(11) - .22, 11.11, y + .6, zf(11) - .12, 'p:white', .01); L.lamp(11., y, 3.9, range=9, kind='street')
    with K.at(xa - .02, 0, 0, -90):                                   # 通道上方的门头
        K.sign(-2.3, 2.95, 2.3, 3.94, 'sign/field', 0, .12, 'p:white', b=.4, back=True); [K.beam((q, .05, 3.8), (q, 1.2, zf(7.4) - .1), .05, .05, 'p:navy') for q in (-2., 2.)]
    L.lamp(5.6, 0, 3.2, '#CFE6FF', 8, 'neon'); L.lamp(9.5, 0, 3., range=7, kind='indoor'); K.cyl((9.5, 0, 3.86), (9.5, 0, 3.98), .2, .16, 10, 'M_lamp', '0')
    C.box(xa, Y0, 3.7, xe, Y1, 4.7, True)
    # 座位上落下的东西：毛巾、水壶、应援旗、加油棒
    K.box(11.98 + .2, -5.2, 1.445, 12.1 + .3, -4.8, 1.46, 'p:pink2', .005); water_bottle(K, 11.9, -4.4, 1.02); water_bottle(K, 12.9, 5.1, .57, 'p:pink2'); water_bottle(K, 10.95, 13.2, 1.47)
    for y0, y1 in ((-18.4, -13.8), (-13.8, -9.2), (9.2, 13.8), (13.8, 18.4)): bunting(K, (14.6, y0, 4.5), (14.6, y1, 4.5), .35, 12)


def water_bottle(K, x, y, z, c='p:sky2'): K.cyl((x, y, z), (x, y, z + .17), .035, n=8, skin=c, caps='1'); K.cyl((x, y, z + .17), (x, y, z + .21), .02, n=6, skin='p:white')


def goal(K, C, x, y, yaw, w=5., h=2.05, d=1.35):
    """足球门：白管门柱、后支架、菱形网。开口朝局部 -y。"""
    with K.at(x, y, G0, yaw), C.at(x, y, G0, yaw):
        a = w / 2; r = .05; b = .75
        K.tube([(-a, 0, 0), (-a, 0, h), (a, 0, h), (a, 0, 0)], r, 8, 'p:cloth', caps=False)
        for s in (-1, 1): K.tube([(s * a, 0, h), (s * a, b, h - .06), (s * a, d, .03), (s * a, 0, .03)], .025, 5, 'p:grey2', caps=False)
        K.beam((-a, d, .03), (a, d, .03), .045, .045, 'p:grey2', False); K.beam((-a, b, h - .06), (a, b, h - .06), .03, .03, 'p:grey2', False)
        l1 = hypot(b, .06); l2 = hypot(d - b, h - .09)
        K.sheet([(a, d - .02, .05), (-a, d - .02, .05), (-a, b, h - .08), (a, b, h - .08)], 'k:net', .02, [.1, .1, .05, .05], uvm=[(0, 0), (w, 0), (w, l2), (0, l2)]); K.sheet([(a, b, h - .07), (-a, b, h - .07), (-a, .03, h - .02), (a, .03, h - .02)], 'k:net', .02, uvm=[(0, 0), (w, 0), (w, l1), (0, l1)])
        for s in (-1, 1):
            P = [(s * a, .03, .05), (s * a, d - .04, .05), (s * a, b, h - .08), (s * a, .03, h - .03)]; K.sheet(P, 'k:net', .02, uvm=[(0, 0), (d, 0), (b, h), (0, h)])
        for q in (-1.2, 1.2): K.box(q - .3, d - .06, 0, q + .3, d + .16, .1, 'p:straw', .03, 'b')
        for s in (-1, 1): C.cbox(s * a, 0, -.2, .12, .12, h + .2); C.box(s * a - .05, 0, 0, s * a + .05, d, h)
        C.box(-a, d - .1, 0, a, d, h); C.box(-a, 0, h, a, b, h + .05, True)


def floodlight(K, C, L, x, y, face, h=11.5):
    """泛光灯杆：混凝土墩、收分钢杆、六头灯架、检修平台。"""
    with K.at(x, y, G0, face), C.at(x, y, G0, face):
        K.cbox(0, 0, -.05, .9, .9, .45, 's:conc', .04, 'b'); K.cyl((0, 0, .4), (0, 0, h), .15, .09, 10, 'p:grey1', ''); K.box(-.16, -.2, 1.0, .16, -.1, 1.6, 'p:grey2', .015); K.cyl((0, 0, .4), (0, 0, .5), .24, .2, 8, 'p:grey3', '1')
        for i in range(18): K.beam((-.24, .02, 2.4 + i * .42), (.24, .02, 2.4 + i * .42), .02, .02, 'p:grey3', True)
        K.box(-.75, -.1, h - .75, .75, .5, h - .7, 'p:grey3', .01); K.rail([(-.72, .46, h - .7), (.72, .46, h - .7)], .75, 'p:grey3', .75, .014, 1, 5)
        K.box(-1.35, -.06, h - .02, 1.35, .06, h + .1, 'p:grey3', .01); K.box(-1.35, -.06, h + .68, 1.35, .06, h + .8, 'p:grey3', .01); K.box(-.05, -.05, h - .1, .05, .05, h + .79, 'p:grey3', 0, 't')
        for i in range(3):
            for j in (0, 1):
                with K.at(-.95 + i * .95, -.12, h + .14 + j * .7, 0, 24): K.box(-.32, -.3, -.24, .32, 0, .24, 'p:dark', .04); K.box(-.27, -.33, -.19, .27, -.3, .19, 'M_lamp', 0, 'n')
        C.cbox(0, 0, -.2, .9, .9, 4.)
        for d in (7., 15.): p = K.w((0, -d, 5. - d * .12)); L.lamp(*p, '#E8F1FF', 17, 'street')


def scoreboard(K, C, L, A_):
    with K.at(68.6, 0, 0, -90), C.at(68.6, 0, 0, -90):                 # 正面朝西
        z0, z1, w = 2.7, 6.74, 4.5
        for s in (-1, 1):
            u = s * 3.1; K.cbox(u, .35, G0 - .05, 1.1, 1.5, .55, 's:stone', .04, 'b', vo=G0 - .05); K.cbox(u, .35, G0 + .5, .7, 1.1, .1, 's:stone_s', .02, 'b')
            for q in (0, .7): K.cbox(u, q, G0 + .6, .16, .16, z1 - .3 - G0, 'p:navyd', .015, 'b')
            for i in range(5): zz = 1. + i * 1.12; K.beam((u, 0, zz), (u, .7, zz + 1.12 if i % 2 else zz), .06, .06, 'p:navyd', False); K.beam((u, 0, zz), (u, .7, zz), .05, .05, 'p:navyd', False)
            C.cbox(u, .35, -.2, 1.2, 1.6, 4.)
        K.box(-w - .22, -.12, z0 - .22, w + .22, .3, z1 + .22, 'p:navy', .04); K.box(-w - .3, -.24, z1 + .22, w + .3, .42, z1 + .36, 'p:cloth', .03); K.box(-w - .3, -.2, z0 - .34, w + .3, .36, z0 - .22, 'p:cloth', .03)
        K.poly([(-w, -.126, z0), (w, -.126, z0), (w, -.126, z1), (-w, -.126, z1)], 'c:sign/score', b=.6)
        for q in ((-w - .06, z0 - .06, w + .06, z0), (-w - .06, z1, w + .06, z1 + .06), (-w - .06, z0, -w, z1), (w, z0, w + .06, z1)): K.box(q[0], -.17, q[1], q[2], -.12, q[3], 'p:pink2', .01, 'n')
        for i in range(9): u = -4.2 + i * 1.05; K.box(u - .03, .3, z0 - .1, u + .03, .4, z1 + .1, 'p:navyd', 0, 'sb')
        for q in (z0 + .8, z0 + 2.4): K.box(-w, .38, q, w, .46, q + .08, 'p:navyd', 0)
        # 顶上的钟和喇叭
        K.box(-1.25, -.16, z1 + .36, 1.25, .34, z1 + .5, 'p:navy', .03); K.cyl((0, -.2, z1 + 1.32), (0, .28, z1 + 1.32), .98, n=28, skin='p:navy', caps='01'); K.cyl((0, -.26, z1 + 1.32), (0, -.2, z1 + 1.32), .98, .98, 28, 'p:gold2', ''); K.box(-.5, -.1, z1 + .45, .5, .24, z1 + .8, 'p:navy')
        c = [(.9 * cos(2 * pi * i / 28), -.262, z1 + 1.32 + .9 * sin(2 * pi * i / 28)) for i in range(28)]; K.poly(c, 'c:sign/clock', uvm=[(.5 + .5 * cos(2 * pi * i / 28), .5 + .5 * sin(2 * pi * i / 28)) for i in range(28)], b=.9)
        ro = [(.98 * cos(2 * pi * i / 28), -.261, z1 + 1.32 + .98 * sin(2 * pi * i / 28)) for i in range(28)]; [K.poly([ro[i], ro[(i + 1) % 28], c[(i + 1) % 28], c[i]], 'p:gold2') for i in range(28)]
        ctr = K.w((0, -.27, z1 + 1.32))
        for name, l, wd, ang, sec, d in (('A_clock_h', .46, .09, 135, 43200, 0.), ('A_clock_m', .72, .06, 180, 3600, .02)):    # 16:30
            o = A_.new(name, ctr); a = radians(90 - ang)
            with o.at(0, 0, 0, -90):
                u, v = (cos(a), sin(a)), (-sin(a), cos(a)); P = [(u[0] * t + v[0] * q * wd / 2, u[1] * t + v[1] * q * wd / 2) for t, q in ((-.14, -1), (l - .08, -1), (l, 0), (l - .08, 1), (-.14, 1))]
                f = [(p[0], -d - .014, p[1]) for p in P]; o.poly(f, 'p:navyd'); g = [(p[0], -d, p[1]) for p in P]; [o.poly([g[i], g[(i + 1) % 5], f[(i + 1) % 5], f[i]], 'p:navyd') for i in range(5)]
            L.mover(name, 'turn', [-1, 0, 0], 360, sec, 'loop')
        K.cyl((0, -.27, z1 + 1.32), (0, -.32, z1 + 1.32), .05, n=8, skin='p:pink2', caps='1')
        for s in (-1, 1):
            K.cyl((s * 3.5, 0, z1 + .36), (s * 3.5, 0, z1 + 1.1), .035, n=6, skin='p:grey3', caps='')
            for t in (-28, 28):
                with K.at(s * 3.5 + t * .006, 0, z1 + 1.1, t, 90): K.cyl((0, 0, -.1), (0, 0, .34), .06, .23, 12, 'p:cloth', '0'); K.lathe([(.222, .338), (.04, .12)], 12, 'p:grey2')
        for i in range(13): K.bush(-3.9 + i * .65, -.72, G0 + .03, .62, .5, 'rape' if i % 3 else 'tulip', 2, .3)
        K.box(-4.5, -1.1, G0 - .02, 4.5, -.35, G0 + .16, 's:stone_s', .03, 'b', top='p:soil'); C.box(-4.6, -1.15, -.1, 4.6, -.3, .6)
        L.lamp(*K.w((0, -2.5, 4.)), '#BFE8D2', 10, 'neon')


def hut(K, C, L):
    """器材小屋：石基、白墙、藏青双坡顶、推拉门半开，里面看得见球车和栏架。"""
    x0, x1, y0, y1 = 7.7, 13.3, -30.8, -26.7; zt = 2.75; ym = (y0 + y1) / 2; F = G0 + .08
    K.box(x0 - .12, y0 - .12, G0 - .05, x1 + .12, y1 + .12, F, 's:conc', .02, 'b')
    dx = (1.5, 3.9)                                                   # 门在北面（朝百米起点的路）
    for yaw, ox, oy, w, holes in ((180, x1, y1, 5.6, [(*dx, F, 2.3)]), (0, x0, y0, 5.6, [(1.4, 2.6, 1.35, 2.15), (3.2, 4.4, 1.35, 2.15)]), (90, x1, y0, 4.1, [(1.35, 2.75, 1.3, 2.1)]), (-90, x0, y1, 4.1, [])):
        with K.at(ox, oy, 0, yaw):
            K.wall(-.05, w + .05, F, .95, 's:stone', [(h[0], h[1], h[2], .95) for h in holes if h[2] < .9], -.05, 0, vo=G0 - .05)
            segs = [(0, w)] if not holes or holes[0][2] > .9 else [(0, dx[0]), (dx[1], w)]
            for a, b in segs: K.poly([(a - .05 * (a == 0), -.05, .95), (b + .05 * (b == w), -.05, .95), (b, 0, 1.), (a, 0, 1.)], 's:stone_s', vo='min')
            K.wall(0, w, .95, zt, 's:plaster', [(h[0], h[1], max(.95, h[2]), h[3]) for h in holes], 0, .12, 'p:white', door=[(*dx, .95, 2.3)])
            for h in holes:
                if h[2] > .9: K.window(h[0], h[2], h[1], h[3], 'club_c', 2, 1, .08, sill='s:stone_s')
            if yaw in (90, -90):
                K.poly([(0, 0, zt), (w, 0, zt), (w / 2, 0, zt + 1.25)], 's:siding'); K.box(0, -.04, zt - .06, w, 0, zt + .06, 'p:navy', .01, 'n'); K.sign(w / 2 - .52, 2.95, w / 2 + .52, 3.29, 'prop/hut', 0, .03, 'p:white') if yaw == 90 else K.box(w / 2 - .3, -.04, 2.98, w / 2 + .3, 0, 3.4, 'p:navy', .01, 'n')
    with K.at(x1, y1, 0, 180):
        K.box(dx[0] - 2.1, -.16, 2.32, dx[1] + .2, -.02, 2.42, 'p:grey3', .01); K.box(dx[0] - 2.0, -.13, F, dx[0] - .0 + .5, -.07, 2.32, 'p:navy2', .015, 'b'); K.box(dx[0] - 1.8, -.145, F + .2, dx[0] + .3, -.13, 1.0, 'p:navy', 0, 'n'); K.box(dx[0] + .32, -.18, 1.05, dx[0] + .36, -.13, 1.35, 'p:silver', 0); K.sign(dx[0] - 1.35, 1.5, dx[0] - .31, 1.84, 'prop/hut', -.13, .012, 'p:white')
        K.poly([(.05, .0, F + .008), (5.55, .0, F + .008), (5.55, 2.6, F + .008), (.05, 2.6, F + .008)], 'p:cream', zr=(0, .5)); K.wall(.1, 5.5, F, zt, 'p:cream', y=2.6); [K.poly([(u, .12, F), (u, 2.6, F), (u, 2.6, zt), (u, .12, zt)][::s], 'p:cream') for u, s in ((.2, 1), (5.4, -1))]; K.box(1.2, 2.1, 1.1, 5.4, 2.6, 1.14, 'p:wood1', 0); K.box(1.2, 2.1, 1.75, 5.4, 2.6, 1.79, 'p:wood1', 0)
        for i in range(11): ball3(K, 1.45 + i * .36, 2.35, 1.14 if i % 2 else 1.79, .11, ['soccer', 'basket', 'volley'][i % 3])
        for i in range(4): hurdle(K, 2.6 + i * .1, 1.7 - i * .16, F, 180, .84)
        basket_cart(K, 4.6, 1.1, F)
        for u, s in ((dx[0], 1), (dx[1], -1)): K.poly([(u, -.05, F), (u, .14, F), (u, .14, .95), (u, -.05, .95)][::s], 'p:white'); K.poly([(u, -.05, .95), (u, 0, .95), (u, 0, 1.)][::s], 'p:white')
        lampwall(K, L, 4.5, 2.35)
    zr = lambda y: zt + 1.35 - abs(y - ym) * .609
    for ya, yb_ in ((y0 - .5, ym), (y1 + .5, ym)):
        P = [(x0 - .5, ya, zr(ya)), (x1 + .5, ya, zr(ya)), (x1 + .5, yb_, zr(yb_)), (x0 - .5, yb_, zr(yb_))]; U = [(p[0], p[1], p[2] - .12) for p in P]; f = ya < yb_; l = hypot(ym - ya, zr(ym) - zr(ya)); uv = [(0, 0), (6.6, 0), (6.6, abs(l)), (0, abs(l))]
        K.poly(P if f else P[::-1], 's:tileroof', uvm=uv if f else uv[::-1]); K.poly(U[::-1] if f else U, 'p:wood2'); Q = [U[0], U[1], P[1], P[0]]; K.poly(Q if f else Q[::-1], 'p:white')
        for x, s in ((x0 - .5, -1), (x1 + .5, 1)): Q = [(x, ya, zr(ya) - .16), (x, yb_, zr(yb_) - .16), (x, yb_, zr(yb_) + .03), (x, ya, zr(ya) + .03)]; K.poly(Q if (s > 0) == f else Q[::-1], 'p:white'); T_ = [Q[3], Q[2], (x - s * .1, yb_, zr(yb_) + .004), (x - s * .1, ya, zr(ya) + .004)]; K.poly(T_ if (s > 0) == f else T_[::-1], 'p:white')
    K.slab([(ym - .14, zr(ym) - .05), (ym + .14, zr(ym) - .05), (ym + .05, zr(ym) + .13), (ym - .05, zr(ym) + .13)], x0 - .54, x1 + .54, 'p:navyd')
    with K.at(x0, y1, 0, -90): meterbox(K, 3.3, 1.3); K.sign(.7, 1.2, 1.3, 1.98, 'prop/rule', 0, .02, 'p:grey1')
    with K.at(x0, y0, 0): downpipe(K, .2, G0, 2.7, -.05); K.tube([(5.2, -.09, G0 + .4), (5.2, -.09, 1.1), (5.2, -.22, 1.1), (5.2, -.24, 1.0)], .02, 5, 'p:silver'); K.cbox(5.2, -.4, G0 - .02, .5, .5, .18, 's:conc', .02, 'b')
    C.box(x0 - .1, y0 - .1, -.2, x1 + .1, y1 + .1, 3.2)


def basket_cart(K, x, y, z):
    """球车：铁框、网篮、一车球。"""
    with K.at(x, y, z):
        for a in (-.38, .38):
            for b in (-.28, .28): K.cyl((a, b, .06), (a, b, .86), .014, n=4, skin='p:silver', caps=''); K.cyl((a - .02, b, .04), (a + .02, b, .04), .04, n=8, skin='p:dark', caps='01')
        for q in (.25, .55, .86): K.tube([(-.38, -.28, q), (.38, -.28, q), (.38, .28, q), (-.38, .28, q)], .012, 4, 'p:silver', closed=True)
        for i in range(12): ball3(K, -.25 + (i % 3) * .25, -.15 + (i // 3 % 2) * .27, .26 + (i // 6) * .22 + .01 * (i % 2), .115, ['basket', 'soccer', 'volley', 'basket'][i % 4])


def bibs(K, C, L):
    """晾着的号码背心：三根竹竿架，两排绳子，背心正反晾。"""
    X0, X1 = 5.9, 12.9; r = K.rnd
    for j, y in enumerate((-24.9, -22.6)):
        for x in (X0, (X0 + X1) / 2, X1):
            K.cyl((x, y, G0 - .02), (x, y, 1.98), .032, .026, 7, 'p:straw'); K.cbox(x, y, G0 - .02, .34, .34, .16, 's:conc', .03, 'b'); K.beam((x, y - .3, 1.86), (x, y + .3, 1.86), .03, .03, 'p:straw'); C.cbox(x, y, 0, .3, .3, 1.9)
        for o in (-.24, .24):
            pts = lambda x: 1.87 - .07 * (1 - (2 * ((x - X0) % 3.5) / 3.5 - 1) ** 2)
            K.tube([(X0 + 3.5 * i / 6, y + o, pts(X0 + 3.5 * i / 6 + (1e-6 if i < 6 else -1e-6))) for i in range(13)], .008, 4, 'p:cloth', caps=False)
            for i in range(11):
                x = X0 + .36 + i * .625 + r.uniform(-.05, .05)
                if abs(((x - X0) % 3.5) - 0) < .3 or abs(((x - X0) % 3.5) - 3.5) < .3 or (j == 1 and i in (4, 9) and o > 0) or (o < 0 and i % 5 == 3): continue
                n = (i * 5 + j * 3 + (6 if o > 0 else 0)) % 12 + 1; vest(K, x, y + o, pts(x), n, r.uniform(-9, 9))
    for i, (x, c) in enumerate(((7.2, 'towel1'), (11.0, 'towel2'))): K.sheet([(x - .2, -22.6, 1.2), (x + .2, -22.6, 1.2), (x + .2, -22.6, 1.875), (x - .2, -22.6, 1.875)], 'c:prop/' + c, .012, [.35, .35, 0, 0]); K.beam((x - .4, -22.6, 1.88), (x + .4, -22.6, 1.88), .022, .015, 'p:straw', False)
    with K.at(8.3, -23.7, G0): K.lathe([(.24, 0), (.3, .26), (.32, .27), (.3, .28), (.27, .24), (0, .2)], 12, 'p:sky2'); [K.box(-.15 + i * .09, -.12, .2, -.08 + i * .09, .12, .29 + .02 * (i % 2), ['p:biby', 'p:bibb', 'p:bibp', 'p:biby'][i], .015) for i in range(4)]
    C.cbox(8.3, -23.7, 0, .5, .5, .5)


def vest(K, x, y, z, n, yaw=0.):
    """一件分组背心，夹子夹着肩，下摆随风。n 是号码。"""
    c = ('p:biby', 'p:bibb', 'p:bibp')[n % 3]                      # 与贴图里号码底色一致：1 蓝 2 粉 3 黄
    with K.at(x, y, z, yaw):
        wave = lambda h: float(np.interp(h, [-.6, -.3, -.25, -.17, -.1, 0], [.03 * sin(-p * 5) for p in (-.6, -.3, -.25, -.17, -.1, 0)]))
        L_ = [(-.21, -.6), (.21, -.6), (.225, -.25), (.17, -.17), (.15, 0), (.075, 0), (.05, -.1), (-.05, -.1), (-.075, 0), (-.15, 0), (-.17, -.17), (-.225, -.25)]
        for t in fill([L_], [[(-.3, -.3), (.3, -.3)]]):
            sw = [min(1, max(0, -q[1] / .6)) * .55 for q in t]; [K.poly([(q[0], wave(q[1]) - .006 * e, q[1]) for q in t][::e], c, sw=sw[::e]) for e in (1, -1)]      # 前后两片整体错开，折线处才不裂缝
        E = L_[:2] + [(.2229, -.3)] + L_[2:] + [(-.2229, -.3)]        # 布边收口
        for p, q in zip(E, E[1:] + E[:1]): a, b = wave(p[1]), wave(q[1]); w = [min(1, max(0, -k[1] / .6)) * .55 for k in (p, q, q, p)]; K.poly([(p[0], a + .006, p[1]), (q[0], b + .006, q[1]), (q[0], b - .006, q[1]), (p[0], a - .006, p[1])], c, sw=w)
        q = (-.13, -.5, .13, -.2)
        for s in (-1, 1):                                             # 号码跟着布面的折线走，离布面 5 毫米
            for za, zb, ta, tb in ((-.5, -.3, 0., 2 / 3), (-.3, -.2, 2 / 3, 1.)):
                a, b = wave(za) - .0115 * s, wave(zb) - .0115 * s; P = [(q[0], a, za), (q[2], a, za), (q[2], b, zb), (q[0], b, zb)]; U = [(0, ta), (1, ta), (1, tb), (0, tb)]; w = [min(1, -za / .6) * .55] * 2 + [min(1, -zb / .6) * .55] * 2
                K.poly(P if s > 0 else P[::-1], 'c:prop/bib%d' % n, sw=w if s > 0 else w[::-1], uvm=U if s > 0 else [(1 - u, v) for u, v in U[::-1]])
        for s in (-.11, .11): K.box(s - .012, -.018, -.045, s + .012, .018, .03, ['p:red', 'p:term', 'p:blue'][n % 3], 0)


def field(K, C, L, A_):
    cx = TR['cx']
    goal(K, C, cx, 33.05, 0); goal(K, C, cx, -33.05, 180)
    for s in (-1, 1):
        for t in (-1, 1):
            x, y = cx + 13.5 * s, 33 * t; K.cyl((x, y, G0), (x, y, 1.62), .016, n=5, skin='p:yellow'); K.sheet([(x + .01, y, 1.28), (x + .4, y, 1.42), (x + .01, y, 1.6)], 'p:redd', .012, [0, .7, 0])
    # 一场踢到一半的球：两件外套当球门、散着的球和书包
    for x, y, k in ((38.2, 4.6, 'soccer'), (31.8, -7.5, 'soccer'), (52.2, -20.4, 'soccer')): ball3(K, x, y, G0, .11, k)
    for x, y, a, c in ((29.4, 9.8, 20, 'p:navy'), (29.9, 10.4, -35, 'p:redd'), (28.9, 10.6, 70, 'p:teal')): bag(K, x, y, G0, a, c)
    # 起跑器和栏架
    x1 = cx - TR['r0']
    for k in range(6):
        x = x1 - .6 - 1.2 * k
        if k in (1, 2, 4): startblock(K, x, 62.45, G0, 0)
        if k in (0, 3, 4):
            for q in range(4): hurdle(K, x, 40. - q * 8.5, G0, 180)
    for i in range(5): hurdle(K, 15.36 + (i % 3) * .06, 31. + i * .24, G0, 180)
    # 百米终点：计时台、终点线带
    with K.at(15.6, -38, G0):
        for q in range(3): K.box(-.45, -.6 + q * .4, .35 * q, .45, .6, .35 * (q + 1), ['p:sky2', 'p:cloth', 'p:sky2'][q], .012, 'b')
        K.cbox(0, .32, 1.05, .36, .36, .04, 'p:wood1', .01); [K.beam((a, .32 + b, 1.05), (a, .32 + b, 1.05), .03, .03, 'p:iron') for a in () for b in ()]
    C.box(15.1, -38.6, 0, 16.1, -37.3, 1.2)
    # 跳高垫
    with K.at(47.2, -36.9, G0, 18), C.at(47.2, -36.9, G0, 18):
        K.box(-2.3, -.9, 0, 2.3, 1.5, .62, 'p:sky2', .08, 'b'); K.box(-2.2, -.86, .62, 2.2, 1.46, .68, 'p:cloth', .03, 'b'); [K.box(q - .02, -.92, .06, q + .02, -.895, .58, 'p:cloth', 0, 'n') for q in (-.8, .8)]
        for s in (-1, 1): K.cyl((s * 2.55, -1.15, 0), (s * 2.55, -1.15, 1.9), .03, n=7, skin='p:cloth'); K.cbox(s * 2.55, -1.15, 0, .5, .5, .06, 'p:grey3', .01, 'b'); K.box(s * 2.55 - .05, -1.22, 1.38, s * 2.55 + .05, -1.08, 1.42, 'p:red')
        K.cyl((-2.6, -1.18, 1.445), (2.6, -1.18, 1.445), .016, n=6, skin='p:redd', caps='01'); C.box(-2.3, -.9, 0, 2.3, 1.5, .7); C.box(-2.65, -1.25, 0, 2.65, -1.05, 1.5)
    # 跳远
    for i in range(12): K.box(58.3 + i * .7, 55.28, G0, 58.34 + i * .7, 55.44, G0 + .012, 'p:navy', 0, 'b')
    K.tube([(60.2, 59.35, G0 + .02), (62.4, 59.42, G0 + .02)], .018, 5, 'p:wood1'); K.cbox(62.5, 59.42, G0, .62, .08, .1, 'p:silver', .01)   # 平沙耙
    ruler(K, 64.4, 59.2)
    # 泛光灯
    for x, y, f in ((15.3, 31.8, 58), (15.3, -31.2, 122), (66.4, 31.8, -58), (66.4, -31.2, -122)): floodlight(K, C, L, x, y, f)
    # 内场边的替补席、水桶
    for y in (-12.5, 12.5): dugout(K, C, 68.0, y, -90, 'p:sky2' if y > 0 else 'p:pink2')
    water_cooler(K, C, 67.9, 15.4, -90)


def bag(K, x, y, z, yaw, c):
    with K.at(x, y, z, yaw): K.box(-.2, -.13, 0, .2, .13, .34, c, .05, 'b'); K.box(-.15, -.17, .05, .15, -.12, .2, c, .03); K.tube([(-.08, .02, .33), (-.06, .02, .42), (.06, .02, .42), (.08, .02, .33)], .012, 4, 'p:dark', caps=False); K.ball(.2, -.1, .3, .03, 'p:pink2', 6, 4)


def startblock(K, x, y, z, yaw):
    with K.at(x, y, z, yaw):
        K.box(-.03, -.35, 0, .03, .45, .035, 'p:silver', .005, 'b')
        for s, o in ((-1, -.1), (1, .16)): K.slab([(o, .03), (o + .22, .03), (o + .2, .2)], s * .14 - .07, s * .14 + .07, 'p:red')


def ruler(K, x, y): K.cbox(x, y, G0, .5, .3, .3, 'p:orange', .03, 'b')


def lowbench(K, C, x, y, yaw):
    """场边的长条凳，带毛巾和包。"""
    with K.at(x, y, G0, yaw), C.at(x, y, G0, yaw):
        for i in range(3): K.box(-1.5, -.2 + i * .14, .4, 1.5, -.08 + i * .14, .44, 'p:sky2', .008)
        for s in (-1.2, 0, 1.2): K.box(s - .03, -.18, 0, s + .03, .2, .4, 'p:cloth', .005, 'b')
        C.box(-1.5, -.22, 0, 1.5, .24, .45); K.sheet([(-.9, -.215, .16), (-.5, -.215, .16), (-.5, -.215, .45), (-.9, -.215, .45)], 'c:prop/towel1', .012, [.15, .15, 0, 0]); K.box(-.9, -.21, .44, -.5, .2, .455, 'p:cloth', 0, 'b'); water_bottle(K, .5, .05, .44); bag(K, 1.1, .5, 0, 20, 'p:navy')


def dugout(K, C, x, y, yaw, c):
    """替补席：白管骨架、弧形透明棚、长条凳、队色腰带。"""
    lowbench(K, C, x, y, yaw)
    with K.at(x, y, G0, yaw), C.at(x, y, G0, yaw):
        w = 2.1; P = [(.62, 0), (.66, 1.3), (.5, 1.75), (.12, 2.08), (-.4, 2.2), (-.95, 2.16)]
        for s in (-w, 0, w): K.tube([(s, a, b) for a, b in P], .035, 6, 'p:cloth', caps=True); K.cbox(s, .62, -.02, .22, .3, .08, 'p:grey3', .01, 'b')
        for (a, b), (a1, b1) in zip(P[1:], P[2:]):
            for u, v in ((-w, 0), (0, w)): q = [(u + .035, a, b), (v - .035, a, b), (v - .035, a1, b1), (u + .035, a1, b1)]; K.poly(q, 'M_glass'); K.poly(q[::-1], 'M_glass')
        K.box(-w, .62, .1, w, .66, .62, c, .01); K.poly([(-w, .64, .62), (w, .64, .62), (w, .65, 1.3), (-w, .65, 1.3)], 'M_glass'); K.poly([(w, .64, .62), (-w, .64, .62), (-w, .65, 1.3), (w, .65, 1.3)], 'M_glass')
        for a, b in (P[1], P[3], P[5]): K.beam((-w, a, b), (w, a, b), .05, .05, 'p:cloth' if b < 2.1 else c)
        C.box(-w - .05, .55, 0, w + .05, .75, 2.1); C.box(-w - .05, -.95, 2.0, w + .05, .7, 2.3, True)


def water_cooler(K, C, x, y, yaw):
    with K.at(x, y, G0, yaw): K.cbox(0, 0, 0, .7, .5, .5, 'p:wood1', .015, 'b'); K.cyl((0, 0, .5), (0, 0, .95), .21, n=14, skin='p:orange', caps=''); K.cyl((0, 0, .95), (0, 0, 1.03), .225, n=14, skin='p:cloth', caps='1'); K.box(-.03, -.27, .55, .03, -.2, .6, 'p:cloth', .005); [K.cyl((.27, -.1 + i * .13, .5), (.27, -.1 + i * .13, .6), .035, .042, 7, 'p:cloth') for i in range(2)]
    C.cbox(x, y, 0, .7, .7, 1.1)
