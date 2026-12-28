# -*- coding: utf-8 -*-
"""社团楼（三层旧木楼、外廊、外楼梯）和楼前的招新广场。"""
from world import *

FL = (.57, 3.77, 6.97)
YF, YB, YP = 26., 33., 23.85                                         # 前墙、后墙、廊柱中线
RS = .569
RID = 28.4


def zroof(y): return 12.85 - abs(y - RID) * RS


ROOMS = {(0, 0): 'garden', (0, 1): 'news', (0, 3): 'music', (0, 4): 'store', (1, 0): 'craft', (1, 3): 'ai', (1, 1): 'store', (2, 0): 'ghost', (2, 4): 'astro', (2, 2): 'craft'}
CELL = dict(garden='club_e', news='club_a', music='club_b', store='club_c', craft='club_c', ai='club_f', ghost='club_d', astro='club_a')


def plaque(K, kind, x, y, z):
    """伸出墙面的木门牌，两面都有字。局部坐标：墙在 y，牌子朝 -y 伸。"""
    K.beam((x, y, z + .16), (x, y - .82, z + .16), .03, .03, 'p:iron'); K.tube([(x, y - .02, z - .02), (x, y - .22, z + .14)], .012, 4, 'p:iron', caps=False)
    for q in (.14, .72): K.beam((x, y - q, z + .16), (x, y - q, z + .1), .012, .012, 'p:iron', caps=False)
    with K.at(x, y - .43, 0, 90): K.sign(-.36, z - .1, .36, z + .104, 'prop/pl_' + kind, -.0, .02, 'p:woodd', b=0)
    with K.at(x, y - .43, 0, -90): K.sign(-.36, z - .1, .36, z + .104, 'prop/pl_' + kind, -.0, .02, 'p:woodd', b=0)


def slide_door(K, x0, z, kind, w=1.6, h=2.15, y=.1):
    """两扇木格玻璃推拉门。"""
    x1 = x0 + w; m = (x0 + x1) / 2
    K.box(x0 - .02, -.06, z - .02, x1 + .02, y + .1, z + .025, 'p:woodd', .008, 'nb')
    for a, b in ((x0 - .09, x0), (x1, x1 + .09)): K.box(a, -.055, z, b, 0, z + h + .1, 'p:wood3', .012, 'nb')
    K.box(x0 - .12, -.07, z + h, x1 + .12, 0, z + h + .11, 'p:wood3', .012, 'n')
    for i, (a, b, yy) in enumerate(((x0, m + .04, y), (m - .04, x1, y - .045))):
        f = .075; sk = 'p:wood2'
        K.bar(a, z + .025, a + f, z + h, yy, .04, sk); K.bar(b - f, z + .025, b, z + h, yy, .04, sk); K.bar(a + f, z + .025, b - f, z + .12, yy, .04, sk); K.bar(a + f, z + h - .08, b - f, z + h, yy, .04, sk); K.bar(a + f, z + .78, b - f, z + .87, yy, .04, sk)
        K.poly([(a + f, yy + .02, z + .12), (b - f, yy + .02, z + .12), (b - f, yy + .02, z + .78), (a + f, yy + .02, z + .78)], 's:vboard', uvm=[(0, .0), (.66, .0), (.66, .66), (0, .66)])
        K.poly([(a + f, yy + .028, z + .87), (b - f, yy + .028, z + .87), (b - f, yy + .028, z + h - .08), (a + f, yy + .028, z + h - .08)], 'c:window/door', b=K.rnd.random())
        c = (a + b) / 2; K.bar(c - .015, z + .87, c + .015, z + h - .08, yy + .006, .03, sk)
        for q in (1.25, 1.66): K.bar(a + f, z + q, b - f, z + q + .03, yy + .011, .025, sk)
        hx = b - .038 if i else a + .038
        K.box(hx - .018, yy - .012, z + .93, hx + .018, yy, z + 1.11, 'p:gold2', 0, 'n')


def bay(K, L, f, i, y=0.):
    """一间：推拉门、三联窗、气窗、护墙板。局部 x 从本间左端起 0..5.4，墙面 y=0。"""
    z = FL[f]; kind = ROOMS.get((f, i)); mir = (i + f) % 2; H = 3.2 if f < 2 else zroof(YF) - .3 - z
    fx = (lambda a, b: (5.4 - b, 5.4 - a)) if mir else (lambda a, b: (a, b))
    d0, d1 = fx(.42, 2.02); w0, w1 = fx(2.42, 4.98)
    zc = z + min(H, 3.2) - .28
    holes = [(d0, d1, z, z + 2.15), (w0, w1, z + .98, z + 2.15), (d0, d1, z + 2.32, zc - .12), (w0, w1, z + 2.32, zc - .12)]
    K.wall(0, 5.4, z, z + .9, 's:vboard', [(d0, d1, z, z + .9)], 0, 0, vo=z)
    K.wall(0, 5.4, z + .9, z + H, 's:siding', [(a, b, max(c, z + .9), d) for a, b, c, d in holes], 0, .0, vo=z)
    for a, b, c, d in holes[1:]: K.wall(a, b, c, d, 'p:wood3', [(a, b, c, d)], 0, .1)
    K.wall(d0, d1, z, z + 2.15, 'p:wood3', [(d0, d1, z, z + 2.15)], 0, .1, door=[(d0, d1, z, z + 2.15)])
    K.box(.02, -.045, z + .9, d0 - .1, 0, z + .97, 'p:wood3', .01, 'n'); K.box(d1 + .1, -.045, z + .9, 5.38, 0, z + .97, 'p:wood3', .01, 'n'); K.box(.02, -.05, z + 2.2, 5.38, 0, z + 2.29, 'p:wood3', .01, 'new')
    slide_door(K, d0, z, kind)
    cell = CELL.get(kind, ['club_c', 'club_a', 'club_e'][(i * 2 + f) % 3])
    n = 3; q = (w1 - w0) / n; b0 = K.rnd.random()
    for k in range(n):                                               # 三扇窗，前后错开像推拉窗
        a, b = w0 + q * k, w0 + q * (k + 1); K.window(a, z + .98, b, z + 2.15, cell if k != 1 or kind in ('ai', 'music', 'ghost') else ['club_a', 'club_e', 'club_c'][(i + f) % 3], 2, 2, .05 + .035 * (k % 2), .055, .05, .028, 'p:offwhite', None, b=b0)
    K.box(w0 - .08, -.09, z + .92, w1 + .08, .06, z + .987, 'p:wood3', .015, 'n')
    for a, b in ((d0, d1), (w0, w1)):
        m = max(2, round((b - a) / .65))
        K.poly([(a, .08, z + 2.32), (b, .08, z + 2.32), (b, .08, zc - .12), (a, .08, zc - .12)], 'c:window/frost', b=b0)
        for k in range(m + 1): x = a + (b - a) * k / m; K.bar(max(a, x - .02), z + 2.32, min(b, x + .02), zc - .12, .05, .03, 'p:offwhite')
    for x in (0, 5.4): K.box(max(0, x - .08) if x else 0, -.06, z, x + .08 if not x else 5.4, 0, z + H, 'p:wood3', .012, 'nbt') if i in (0,) or x else None
    if kind: plaque(K, kind, d1 + .18 if not mir else d0 - .18, 0, z + 2.42)
    lx = 2.7; K.cyl((lx, -1.05, zc + .02 if f < 2 else z + 2.9), (lx, -1.05, zc + .1 if f < 2 else z + 2.98), .17, .13, 10, 'M_lamp', '0'); K.cyl((lx, -1.05, zc + .1 if f < 2 else z + 2.98), (lx, -1.05, zc + .16 if f < 2 else z + 3.4), .06, n=6, skin='p:iron', caps='')
    if L: L.lamp(*K.w((lx, -1.05, zc - .15 if f < 2 else z + 2.75)), range=6.5, kind='lantern' if kind in ('music', 'ghost') else 'indoor')
    return dict(d=(d0, d1), w=(w0, w1), z=z, kind=kind)


def rail_wood(K, x0, x1, z, y, h=1.05, cross=True, skin='p:wood2'):
    """木栏杆：上下横档、竖条，中间一格打叉。"""
    K.box(x0, y - .05, z + h - .06, x1, y + .05, z + h, 'p:wood3', .012); K.box(x0, y - .03, z + .8, x1, y + .03, z + .85, skin, 0, 'ew'); K.box(x0, y - .03, z + .1, x1, y + .03, z + .16, skin, 0, 'ew')
    n = max(3, round((x1 - x0) / .165)); m = (x0 + x1) / 2
    for i in range(n):
        x = x0 + (x1 - x0) * (i + .5) / n
        if cross and abs(x - m) < .52: continue
        K.bars((x - .001, y), (x + .001, y), 1, z + .16, z + .8, .016, skin)
    if cross:
        for s in (-1, 1): K.beam((m - .5 * s, y + .008 * s, z + .16), (m + .5 * s, y + .008 * s, z + .8), .04, .035, skin, False)
        for q in (-.52, .52): K.box(m + q - .025, y - .025, z + .16, m + q + .025, y + .025, z + .8, skin, 0, 'tb')


def whale(o):
    """鲸鱼风向标，朝局部 +x。原点在转轴。"""
    o.cyl((0, 0, -.5), (0, 0, .62), .022, n=6, skin='p:iron', caps='')
    body = [(.95, .78), (.98, .95), (.85, 1.1), (.5, 1.18), (.1, 1.12), (-.35, .98), (-.72, .98), (-.95, 1.2), (-1.12, 1.22), (-1.02, 1.0), (-1.14, .8), (-.95, .84), (-.66, .78), (-.2, .66), (.35, .6), (.75, .64)]
    for t in fill([body]):
        o.poly([(p[0], -.03, p[1]) for p in t], 'p:navy2'); o.poly([(p[0], .03, p[1]) for p in t[::-1]], 'p:navy2')
    for a, b in zip(body, body[1:] + body[:1]): o.poly([(b[0], -.03, b[1]), (a[0], -.03, a[1]), (a[0], .03, a[1]), (b[0], .03, b[1])], 'p:navyd')
    o.ball(.72, 0, .93, .045, 'p:gold2', 6, 4); o.tube([(.45, 0, 1.17), (.46, 0, 1.36), (.34, 0, 1.44)], .02, 4, 'p:sky'); o.tube([(.46, 0, 1.34), (.6, 0, 1.44)], .02, 4, 'p:sky')
    o.beam((-.7, 0, .5), (.7, 0, .5), .03, .03, 'p:iron'); o.cyl((.7, 0, .5), (.88, 0, .5), .07, 0, 4, 'p:gold', '0')


def club(K, C, L, A_):
    X0, X1 = -27., 0.; B = 5.4
    # 基座和一层地面
    K.box(X0 - .15, YP - .2, G0 - .05, 4.15, YB + .12, FL[0] - .07, 's:stone', .02, 'bt', vo=G0 - .05); K.box(X0 - .2, YP - .25, FL[0] - .07, 4.2, YB + .16, FL[0], 's:stone_s', .02, 'bt', vo='min')
    K.poly([(X0 - .2, YP - .25, FL[0]), (4.2, YP - .25, FL[0]), (4.2, YB + .16, FL[0]), (X0 - .2, YB + .16, FL[0])], 's:wdeck')
    for x0, x1 in ((-15.6, -11.4), (.3, 3.7), (-25.9, -23.)):
        K.steps(x0, x1, YP - .25 - .64, G0, FL[0] - .15, 2, .32, 's:stone_s'); C.ramp(x0, x1, YP - 1.35, YP - .25, G0, FL[0])
    P = [(X0 - 3.6, 24.05, G0 + .005), (X0 - .2, 24.05, FL[0]), (X0 - .2, 25.75, FL[0]), (X0 - 3.6, 25.75, G0 + .005)]
    K.poly(P, 's:conc'); K.poly([(X0 - 3.6, 24.05, G0 - .02), (X0 - .2, 24.05, G0 - .02), (X0 - .2, 24.05, FL[0]), (X0 - 3.6, 24.05, G0 + .005)], 's:stone_s', vo='min'); K.poly([(X0 - .2, 25.75, G0 - .02), (X0 - 3.6, 25.75, G0 - .02), (X0 - 3.6, 25.75, G0 + .005), (X0 - .2, 25.75, FL[0])], 's:stone_s', vo='min')
    for y in (24.1, 25.7): K.rail([(X0 - 3.5, y, G0 + .02), (X0 - .25, y, FL[0])], .92, 'p:iron', 1.6, .02, 1)
    with C.at(X0 - 3.6, 25.75, 0, -90): C.ramp(0, 1.7, 0, 3.4, G0, FL[0])
    for y in (24.08, 25.72): C.box(X0 - 3.5, y - .05, 0, X0 - .2, y + .05, 1.5)
    # 前墙五间三层
    for f in range(3):
        for i in range(5):
            with K.at(X0 + B * i, YF, 0): bay(K, L if (f, i) in ROOMS else None, f, i)
    # 二三层楼板、梁、栏杆
    for f in (1, 2):
        z = FL[f]
        K.box(X0 - .15, YP - .15, z - .1, 4.1, YF, z, 'p:wood3', 0, 'nb', top='s:wdeck'); K.poly([(X0 - .15, YF, z - .1), (4.1, YF, z - .1), (4.1, YP - .15, z - .1), (X0 - .15, YP - .15, z - .1)], 's:wdeck', uo=2); K.poly([(4.1, YF, z - .1), (0, YF, z - .1), (0, YF, z), (4.1, YF, z)], 'p:wood3')
        K.box(X0 - .15, YP - .1, z - .34, 4.1, YP + .06, z - .1, 'p:wood3', .015, 't')
        for i in range(16): x = X0 + .9 + i * 1.8; K.box(x - .05, YP + .06, z - .24, x + .05, YF, z - .1, 'p:woodd', 0, 'tn')
        for i in range(5): rail_wood(K, X0 + B * i + .1, X0 + B * (i + 1) - .1, z, YP)
        rail_wood(K, .1, 3.75, z, YP, cross=False)
        with K.at(X0 - .02, YF, 0, -90): rail_wood(K, 0.02, YF - YP - .1, z, 0, cross=False)
    # 柱子、斜撑
    xs = [X0 + .02] + [X0 + B * i for i in range(1, 5)] + [X1, 3.87]
    for x in xs:
        K.cbox(x, YP, FL[0], .2, .2, zroof(YP) - .22 - FL[0], 'p:wood3', .02, 'bt'); K.cbox(x, YP, FL[0], .3, .3, .2, 's:stone_s', .02, 'b', vo='min')
        for f in range(3):
            zt = FL[f] + 3.2 - .34 if f < 2 else zroof(YP) - .5
            for s in (-1, 1):
                if (x == xs[0] and s < 0) or (x == xs[-1] and s > 0): continue
                K.beam((x + s * .05, YP, zt - .668), (x + s * .62, YP, zt + .02), .07, .08, 'p:wood3', False)
    K.box(X0 - .1, YP - .08, zroof(YP) - .5, 4., YP + .08, zroof(YP) - .26, 'p:wood3', .015)
    # 屋顶
    xa, xb, ye, yb = X0 - .75, 4.75, 22.9, 33.9; zt = zroof
    for ya, y1 in ((ye, RID), (yb, RID)):
        P = [(xa, ya, zt(ya)), (xb, ya, zt(ya)), (xb, y1, zt(y1)), (xa, y1, zt(y1))]
        L_ = hypot(y1 - ya, zt(y1) - zt(ya)); W = xb - xa; m = 6
        for q in range(m):                                           # 瓦面分六条，每条略微搭接出影子
            t0, t1 = q / m, (q + 1) / m; p = lambda x, t, dz: (x, ya + (y1 - ya) * t, zt(ya) + (zt(y1) - zt(ya)) * t + dz); R = [p(xa, t0, .035), p(xb, t0, .035), p(xb, t1, .0), p(xa, t1, .0)]
            uv = [(0, L_ * t0), (W, L_ * t0), (W, L_ * t1), (0, L_ * t1)]; K.poly(R if ya < y1 else R[::-1], 's:tileroof', uvm=uv if ya < y1 else uv[::-1])
            E = [p(xa, t0, -.02 if q else 0), p(xb, t0, -.02 if q else 0), p(xb, t0, .035), p(xa, t0, .035)]; K.poly(E if ya < y1 else E[::-1], 'p:navyd', zr=(9, 13.5))
        U = [(xa, ya, zt(ya) - .2), (xb, ya, zt(ya) - .2), (xb, y1, zt(y1) - .2), (xa, y1, zt(y1) - .2)]; K.poly(U[::-1] if ya < y1 else U, 's:wdeck')
        F = [(xa, ya, zt(ya) - .2), (xb, ya, zt(ya) - .2), (xb, ya, zt(ya)), (xa, ya, zt(ya))]; K.poly(F if ya < y1 else F[::-1], 'p:wood3')
        for i in range(34):                                          # 椽子头
            x = xa + .35 + i * (W - .7) / 33; yy = YP if ya < y1 else YB; K.beam((x, ya + (.06 if ya < y1 else -.06), zt(ya) - .235), (x, yy, zt(yy) - .235), .07, .08, 'p:wood2', skip='t')
        s = -1 if ya < y1 else 1; g = ya + s * .09
        K.sweep([(-.08, .05), (-.08, -.04), (-.03, -.09), (.03, -.09), (.08, -.04), (.08, .05), (.055, .05), (.045, -.03), (-.045, -.03), (-.055, .05), (-.08, .05)], [(xa, g, zt(ya) - .1), (xb, g, zt(ya) - .1)], 'p:rust')
    K.slab([(RID - .2, zt(RID) - .06), (RID + .2, zt(RID) - .06), (RID + .16, zt(RID) + .12), (RID + .07, zt(RID) + .22), (RID - .07, zt(RID) + .22), (RID - .16, zt(RID) + .12)], xa - .05, xb + .05, 'p:navyd')
    for x, s in ((xa, -1), (xb, 1)):                                  # 山墙封檐板：白板，外加藏青压条
        for y0, y1, e in ((ye, RID, 1), (RID, yb, 3)):                # e 是屋脊接缝那条边，不要面
            Y0, Y1 = (y0 - .015, y1) if e == 1 else (y0, y1 + .015)      # 檐口一头比瓦面和檐板探出一点
            pf = lambda a, b: [(Y0, zt(y0) + a), (Y1, zt(y1) + a), (Y1, zt(y1) + b), (Y0, zt(y0) + b)]
            for u, v, a, b, sk, sp in ((.02, -.08, -.3, .02, 'p:offwhite', (e, 2)), (.055, .015, -.09, .06, 'p:navyd', (e,)), (.03, -.1, .02, .052, 'p:navyd', (e, 0))): K.slab(pf(a, b), *sorted((x + s * u, x + s * v)), sk, skip=sp, zr=(9, 13.2))
    # 中央小山花：钟、楼名
    gx, gw, gy, gz, gh = -13.5, 3.1, 22.72, 9.86, 2.2
    front = [(gx - 2.87, gz + .02), (gx + 2.87, gz + .02), (gx, gz + gh - .145)]      # 三边都插进屋面板里
    for t in fill([front], [[(gx - 3, z), (gx + 3, z)] for z in (10.5, 11.1)]): K.poly([(p[0], gy + .42, p[1]) for p in t], 's:siding')
    for s in (-1, 1):
        a, b, c, d = (gx + s * gw, gy, gz), (gx, gy, gz + gh), (gx, RID - (12.85 - gz - gh) / RS + .1, gz + gh), (gx + s * gw, RID - (12.85 - gz) / RS + .1, gz)
        P = [a, d, c, b] if s > 0 else [a, b, c, d]; l = hypot(gw, gh); uv = [(0, 0), (d[1] - a[1], 0), (c[1] - a[1], l), (0, l)] if s > 0 else [(9, 0), (9, l), (9 - c[1] + a[1], l), (9 - d[1] + a[1], 0)]
        K.poly(P, 's:tileroof', uvm=uv); dn = lambda p, k: (p[0], p[1], p[2] - k); U = [dn(q, .16) for q in ((a[0], gy - .02, a[2]), (b[0], gy - .02, b[2]), (gx, gy + .42, gz + gh), (gx + s * gw, gy + .42, gz))]; K.poly(U if s > 0 else U[::-1], 'p:wood2')
        F = [dn(a, .2), a, b, dn(b, .2)]; K.poly([(q[0], q[1] - .02, q[2] + .03 * (i in (1, 2))) for i, q in enumerate(F)][::s], 'p:offwhite', zr=(9.6, 12.2)); K.poly([(q[0], gy - .04, q[2] + (.07 if i in (1, 2) else .125)) for i, q in enumerate(F)][::s], 'p:navyd', zr=(9.6, 12.2))
        K.poly([(a[0], gy - .04, a[2] + .07), (b[0], gy - .04, b[2] + .07), (b[0], gy + .1, b[2] + .07), (a[0], gy + .1, a[2] + .07)][::-s], 'p:navyd'); K.poly([(a[0], gy - .04, a[2] - .075), (b[0], gy - .04, b[2] - .075), (b[0], gy - .02, b[2] - .075), (a[0], gy - .02, a[2] - .075)][::s], 'p:navyd')
    K.slab([(gy - .06, gz + gh - .02), (gy - .06, gz + gh + .12), (RID - 1.4, gz + gh + .12), (RID - 1.4, gz + gh - .02)][::-1], gx - .1, gx + .1, 'p:navyd')
    K.box(gx - 2.86, gy + .3, gz - .12, gx + 2.86, gy + .5, gz + .06, 'p:wood3', .02)
    with K.at(gx, gy + .42, gz + 1.0, 0, 90):
        K.lathe([(.62, 0), (.62, .07), (.56, .1), (.5, .1), (.5, .05)], 24, 'p:wood3', smooth=False); K.poly([(.51 * cos(2 * pi * i / 24), .51 * sin(2 * pi * i / 24), .055) for i in range(24)], 'c:sign/clock', uvm=[(.5 + .5 * cos(2 * pi * i / 24), .5 + .5 * sin(2 * pi * i / 24)) for i in range(24)], b=.8)
        for ang, l, w, h in ((-135, .27, .045, .068), (-180, .4, .03, .084)): d = radians(90 + ang); K.beam((-.06 * cos(d), -.06 * sin(d), h), (l * cos(d), l * sin(d), h), w, .012, 'p:navyd')      # 四点半
        K.cyl((0, 0, .06), (0, 0, .1), .035, n=8, skin='p:gold')
    K.sign(gx - 1.05, 9.1, gx + 1.05, 9.87, 'sign/club', YP - .24, .07, 'p:woodd', b=.6, frame=.05, back=True); K.beam((gx - .8, YP - .2, 9.92), (gx - .8, YP, 9.96), .03, .03, 'p:iron'); K.beam((gx + .8, YP - .2, 9.92), (gx + .8, YP, 9.96), .03, .03, 'p:iron')
    L.lamp(gx, YP - 1., 9.6, range=6, kind='neon')
    o = A_.new('A_vane', (gx, gy + .55, 13.05)); whale(o); L.mover('A_vane', 'turn', [0, 1, 0], 360, 46, 'loop'); K.lathe([(.17, 0), (.17, .08), (.06, .22), (.034, .5)], 8, 'p:navyd', gx, gy + .55, gz + gh + .08)
    # 屋顶杂件：烟囱、天线、水箱
    for x, y in ((-3.6, 30.2),): K.box(x - .3, y - .3, zt(y) - .3, x + .3, y + .3, 13.5, 's:stone', .02, 'b'); K.box(x - .38, y - .38, 13.5, x + .38, y + .38, 13.62, 's:stone_s', .02); K.cyl((x, y, 13.62), (x, y, 14.), .12, .1, 8, 'p:terra')
    K.cyl((-22., 29.4, zt(29.4) - .1), (-22., 29.4, 15.), .025, n=5, skin='p:grey3'); K.beam((-22.9, 29.4, 14.7), (-21.1, 29.4, 14.7), .025, .025, 'p:grey3'); [K.beam((-22.8 + i * .22, 29.05 + i * .02, 14.72), (-22.8 + i * .22, 29.75 - i * .02, 14.72), .015, .015, 'p:grey3') for i in range(8)]
    # 山墙
    for side in (0, 1):
        with K.at(*((X0, YB, 0, -90) if side == 0 else (X1, YF, 0, 90))):
            f = (lambda u: YB - u) if side == 0 else (lambda u: YF + u)
            hs = []
            if side == 0: hs = [(a, a + 1.5, FL[q] + .95, FL[q] + 2.2) for q in range(3) for a in (1.1, 4.3)]
            top = [(0, zt(f(0)) - .25), *([(YB - RID, 12.55)] if side == 0 else [(RID - YF, 12.55)]), (7., zt(f(7.)) - .25)]
            outl = [(0, FL[0]), (7., FL[0]), top[2], top[1], top[0]]
            for t in fill([outl] + [[(h[0], h[2]), (h[1], h[2]), (h[1], h[3]), (h[0], h[3])] for h in hs], [[(-1, z), (8, z)] for z in (2.2, 3.4, 5.2, 6.6, 8.6, 10.2)] + [[(3.5, 0), (3.5, 13)]]): K.poly([(p[0], 0, p[1]) for p in t], 's:siding')
            for k, h in enumerate(hs):
                K.wall(h[0], h[1], h[2], h[3], 'p:wood3', [h], 0, .1); K.window(h[0], h[2], h[1], h[3], ['club_c', 'club_a', 'club_e', 'club_c', 'club_d', 'club_a'][k], 2, 2, .05, skin='p:offwhite', sill='p:wood3')
                K.box(h[0] - .1, -.05, h[3], h[1] + .1, 0, h[3] + .1, 'p:wood3', .015, 'n')
            for z in (FL[1] - .15, FL[2] - .15): K.box(-.02, -.06, z - .1, 7.02, 0, z + .1, 'p:wood3', .015, 'n')
            for u in (0, 6.86): K.box(u, -.07, FL[0], u + .14, 0, min(zt(f(u)), zt(f(u + .14))) - .3, 'p:wood3', .012, 'nbt')
            c = 3.5 + (.9 if side == 0 else -1.1)
            with K.at(YB - RID if side == 0 else RID - YF, 0, 11.45, 0, 90): K.lathe([(.42, 0), (.42, .06), (.34, .08), (.34, .03)], 16, 'p:offwhite', smooth=False); K.poly([(.35 * cos(2 * pi * i / 16), .35 * sin(2 * pi * i / 16), .03) for i in range(16)], 'p:woodd'); [K.beam((-.33, q, .05), (.33, q, .05), .05, .02, 'p:wood2') for q in (-.18, 0, .18)]
            if side == 0:
                downpipe(K, .35, G0, zt(YB) - .3, -.02, 'p:rust'); acunit(K, 3.45, FL[1] + .55, -.02, pipe=FL[1] + 1.9); acunit(K, 3.5, FL[2] + .5, -.02, pipe=FL[2] + 1.6, cover='p:cream'); meterbox(K, 3.5, 1.3)
                for q in range(26):                                  # 爬山虎
                    u, v = 6.6 - abs(K.rnd.gauss(0, 1.1)), .6 + abs(K.rnd.gauss(0, 2.6)); s = K.rnd.uniform(.9, 1.35)
                    if 0.2 < u < 6.7 and v < 8 and not any(h[0] - .3 < u < h[1] + .3 and h[2] - .3 < v < h[3] + .3 for h in hs): K.card(u, -.12 - .012 * (q % 5), max(v - s * .4, FL[0] + .03), s, s, 'ivy', (q * 7 % 13 - 6) * 1.6, 1 + (q * 23 % 7) * .9, (.0, .15), two=False)
    # 背面
    with K.at(X1, YB, 0, 180):
        W = 27.; hs = []
        for f in range(3):
            for i in range(5):
                if (f, i) == (0, 2): continue
                for a in (.7, 3.): hs.append((i * B + a, i * B + a + 1.6, FL[f] + .95, FL[f] + 2.2))
        door = (12.7, 13.8, FL[0], FL[0] + 2.1); H = zt(YB) - .25
        K.wall(0, W, FL[0], H, 's:siding', hs + [door], 0, .1, 'p:wood3', [i * B for i in range(1, 5)], (2.2, 3.5, 5.4, 6.7), door=[door])
        for k, h in enumerate(hs): K.window(h[0], h[2], h[1], h[3], ['club_c', 'club_a', 'club_e', 'club_c', 'club_f', 'club_a', 'club_d'][k * 5 % 7], 2, 2, .05, skin='p:offwhite', sill='p:wood3'); K.box(h[0] - .1, -.05, h[3], h[1] + .1, 0, h[3] + .1, 'p:wood3', .015, 'n')
        for i in range(6): K.box(max(0, i * B - .08), -.07, FL[0], min(W, i * B + .08), 0, H, 'p:wood3', .012, 'nbt')
        for z in (FL[1] - .15, FL[2] - .15): K.box(.02, -.06, z - .1, W - .02, 0, z + .1, 'p:wood3', .015, 'new')
        K.box(12.7, .04, FL[0], 13.8, .09, FL[0] + 2.1, 'p:wood2', .012, 'nb'); K.poly([(12.95, .03, 1.75), (13.55, .03, 1.75), (13.55, .03, 2.45), (12.95, .03, 2.45)], 'c:window/door', b=.7); K.box(12.8, -.03, 1.5, 12.84, .04, 1.7, 'p:gold2', 0, 'n')
        K.steps(12.4, 14.1, -.96, G0, FL[0] - .012, 3, .32, 's:stone_s'); K.slab([(0, 3.15), (-1.1, 2.86), (-1.1, 2.94), (0, 3.24)], 12.2, 14.3, 'p:navy'); lampwall(K, L, 14.5, 2.4)
        for x, z in ((4.9, FL[1] + .3), (10.3, FL[2] + .3), (15.7, FL[1] + .3), (21.1, FL[0] + .25), (26.3, FL[2] + .3)): acunit(K, x, z, -.02, pipe=z + 1.9, cover=['p:offwhite', 'p:cream', 'p:grey1'][int(x) % 3])
        for x in (.4, 11.6, 26.75): downpipe(K, x, G0, H, -.02, 'p:rust', top=.6)
        meterbox(K, 15.3, 1.3); K.tube([(9., -.08, G0), (9., -.08, 3.4), (12.3, -.08, 3.4)], .03, 5, 'p:grey2'); K.box(17.4, -.5, G0 - .02, 18.7, 0, 1.15, 'p:teal', .03, 'nb'); K.box(17.36, -.56, 1.15, 18.74, 0, 1.2, 'p:dark', .01, 'n')
    stairs(K, C, L)
    dress(K, L)
    # 碰撞
    C.box(X0 - .2, YP - .25, -.2, 4.2, YB + .15, FL[0]); C.box(X0, YF, 0, X1, YB, 10.); C.box(-14.1, YB, -.2, -12.4, YB + 1., FL[0])
    for f in (1, 2):
        z = FL[f]; C.box(X0 - .15, YP - .15, z - .24, 4.1, YF, z, True)
        C.box(X0 - .15, YP - .1, z, 4.1, YP + .06, z + 1.15); C.box(X0 - .15, YP, z, X0 + .05, YF, z + 1.15)
    for x in xs: C.cbox(x, YP, FL[0], .26, .26, 9.2)
    C.box(X0 - .7, 22.95, 9.8, 4.7, 33.8, 12.6)
    L.door('club_music', '轻音部', *_door(0, 3)); L.door('club_ai', '电脑部', *_door(1, 3))


def _door(f, i):
    mir = (i + f) % 2; a = 5.4 - 1.22 if mir else 1.22
    return -27 + 5.4 * i + a, YF, FL[f], 180, 1.6


def flight(K, x0, x1, y, z, s):
    """十级木楼梯：从 (y,z) 往 s 方向升 1.6 米。"""
    xm = (x0 + x1) / 2
    with K.at(xm, y, z, 0 if s > 0 else 180):
        w = (x1 - x0) / 2
        for i in range(10):
            K.box(-w + .05, i * .28 - .03, (i + 1) * .16 - .045, w - .05, (i + 1) * .28 + (.012 if i == 9 else 0), (i + 1) * .16 + (.008 if i == 9 else 0), 'p:wood1', .012, '' if i < 9 else 'n'); K.poly([(-w + .05, i * .28, i * .16 - .02), (w - .05, i * .28, i * .16 - .02), (w - .05, i * .28, (i + 1) * .16 - .045), (-w + .05, i * .28, (i + 1) * .16 - .045)], 'p:wood3', zr=(0, 1.6))
        for q in (-w, w - .06):
            K.slab([(-.02, -.02), (.1, -.14), (2.82, 1.415), (2.82, 1.66), (2.7, 1.66), (-.02, .13)], q, q + .06, 'p:wood3')
        K.poly([(-w + .06, 2.8, 1.44), (w - .06, 2.8, 1.44), (w - .06, .1, -.1), (-w + .06, .1, -.1)], 's:wdeck'); K.poly([(-w + .05, .1, -.1), (w - .05, .1, -.1), (w - .05, 0, -.02), (-w + .05, 0, -.02)], 's:wdeck'); K.poly([(w - .06, 2.8, 1.44), (-w + .06, 2.8, 1.44), (-w + .06, 2.8, 1.502), (w - .06, 2.8, 1.502)], 'p:wood3')


def stairs(K, C, L):
    A0, A1, B0, B1, YS, YT, YE = 2.06, 3.8, .12, 1.94, 25.9, 28.7, 30.75
    for f in (0, 1):
        z = FL[f]; m = z + 1.6
        flight(K, A0, A1, YS, z, 1); flight(K, B0, B1, YT, m, -1)
        K.box(.02, YT, m - .1, 3.98, YE, m, 'p:wood3', 0, '', top='s:wdeck'); K.box(.02, YT, m - .28, 3.98, YT + .12, m - .1, 'p:wood3', 0, 't'); K.box(.02, YE - .12, m - .28, 3.98, YE, m - .1, 'p:wood3', 0, 't')
        C.ramp(1.99, 3.95, YS, YT, z, m, .25)
        with C.at(.97, YT, 0, 180): C.ramp(-.98, .98, 0, YT - YS, m, z + 3.2, .25)
        C.box(0, YT, m - .25, 4., YE, m, True); C.box(0, YE - .06, m, 4., YE + .06, m + 1.2)
        # 扶手
        for a, b, x in (((YS, z), (YT, m), A0 - .02), ((YS, z), (YT, m), A1 + .05), ((YT, m), (YS, z + 3.2), B1 + .0)):
            K.beam((x, a[0], a[1] + .98), (x, b[0], b[1] + .98), .06, .07, 'p:wood3'); K.beam((x, a[0], a[1] + .28), (x, b[0], b[1] + .28), .035, .05, 'p:wood2', False)
            for i in range(12): t = (i + .5) / 12; q = lerp(a, b, t); K.bars((x, q[0] - .001), (x, q[0] + .001), 1, q[1] + .28, q[1] + .96, .015, 'p:wood2')
        with K.at(0, YE - .06, 0, 180): rail_wood(K, -3.86, -.06, m, 0, cross=True)
        with K.at(3.9, 0, 0, 90): rail_wood(K, YT + .1, YE - .14, m, 0, cross=False)
        L.lamp(2., YT + .6, m + 2.2, range=5.5, kind='indoor'); K.cyl((2., YT + 1., m + 2.4), (2., YT + 1., m + 2.5), .15, .12, 8, 'M_lamp', '01'); K.beam((2., YT + 1., m + 2.5), (2., YT + 1., m + 2.9 if f == 0 else 11.8), .02, .02, 'p:iron', False)
    for f in (0, 1, 2):
        z = FL[f]
        with K.at(3.9, 0, 0, 90): rail_wood(K, YP + .12, YS - .02, z, 0, cross=False)
    with K.at(0, YS, 0): rail_wood(K, 2.02, 3.84, FL[2], 0, cross=False)
    C.box(1.98, YS - .05, FL[2], 3.95, YS + .05, FL[2] + 1.15)
    for x, y in ((3.87, YS), (3.87, YT + .06), (3.87, YE - .095), (.12, YE - .095), (2.0, YE - .095), (2.0, YS), (2., YT + .06)):
        zt = zroof(y) - .24; K.cbox(x, y, FL[0], .16, .16, zt - FL[0], 'p:wood3', .015, 'bt')
    C.box(3.88, YP, 0, 4.1, YE, 11.); C.box(1.95, YS, 0, 2.05, YT, 11.)
    # 楼梯间东侧山墙：高处木格栅，低处透空
    top = [(YP, zroof(YP) - .24), (RID, 12.6), (YE, zroof(YE) - .24)]
    with K.at(3.98, 0, 0, 90):
        for t in fill([[(YP, 9.9), (YE, 9.9), top[2], top[1], top[0]]], [[(20, 11), (35, 11)]]): K.poly([(p[0], 0, p[1]) for p in t], 's:siding')
        K.box(YP, -.05, 9.78, YE, .116, 9.95, 'p:wood3', .015); K.sign(27.9, 10.5, 28.9, 11.5, 'prop/crest', 0, .04, 'p:gold2')
    with K.at(3.98, 0, 0, -90):
        for t in fill([[(-YE, 9.9), (-YP, 9.9), (-YP, top[0][1]), (-RID, 12.6), (-YE, top[2][1])]]): K.poly([(p[0], -.1, p[1]) for p in t], 's:siding')
    K.poly([(3.98, YE, 9.94), (3.88, YE, 9.94), (3.88, YE, top[2][1]), (3.98, YE, top[2][1])], 'p:wood3')
    # 楼梯底下的储物间
    K.wall(.1, 1.95, FL[0], 2.86, 's:vboard', [(.5, 1.45, FL[0], FL[0] + 2.0)], 27.0, .05, 'p:wood3', vo=FL[0], door=[(.5, 1.45, FL[0], FL[0] + 2.0)]); K.box(.5, 27.03, FL[0], 1.45, 27.058, FL[0] + 2., 'p:wood2', .012, 'nb'); K.box(.52, 26.99, 1.45, .56, 27.03, 1.62, 'p:gold2', 0, 'n'); K.sign(.66, 1.95, 1.29, 2.13, 'prop/pl_store', 27.03, .015, 'p:woodd')
    with K.at(1.95, 27.0, 0, 90): K.wall(0, 1.74, FL[0], 1.45, 's:vboard', vo=FL[0]); K.poly([(0, 0, 1.45), (1.74, 0, 1.45), (1.74, 0, 1.92), (.06, 0, 2.86), (0, 0, 2.86)], 's:vboard', vo=FL[0])
    K.poly([(.1, 27., 2.86), (1.95, 27., 2.86), (1.95, 27.06, 2.86), (.1, 27.06, 2.86)], 'p:wood3')
    C.box(0, 26.95, 0, 2.05, YE, FL[0] + 1.35); C.box(2., YT, 0, 4., YE, FL[0] + 1.35)
    with K.at(2., YT + .02, 0): K.wall(-.06, 1.9, FL[0], 1.9, 's:vboard', vo=FL[0])
    with K.at(3.92, YT, 0, 90): K.wall(0, YE - YT, FL[0], 1.9, 's:vboard', vo=FL[0])
    with K.at(4., YE - .02, 0, 180): K.wall(.08, 4., FL[0], 1.9, 's:vboard', vo=FL[0])
    K.wall(0, 3.92, FL[0], 1.9, 's:vboard', y=YE - .07, vo=FL[0]); K.poly([(1.95, 27.06, FL[0]), (.1, 27.06, FL[0]), (.1, 27.06, 2.86), (1.95, 27.06, 2.86)], 'p:wood3')


def bunting(K, p0, p1, sag, n, cols=('p:pink2', 'p:sky2', 'p:yellow', 'p:term', 'p:cloth'), s=.24):
    """三角小彩旗串。"""
    P = [lerp(p0, p1, i / n) for i in range(n + 1)]; P = [(p[0], p[1], p[2] - sag * 4 * (i / n) * (1 - i / n)) for i, p in enumerate(P)]
    K.tube(P[::2] if n % 2 == 0 else P, .008, 3, 'p:cloth', caps=False)
    d = unit(sub(p1, p0))
    for i in range(1, n): p = P[i]; K.sheet([(p[0] - d[0] * s * .42, p[1] - d[1] * s * .42, p[2]), (p[0], p[1], p[2] - s * 1.15), (p[0] + d[0] * s * .42, p[1] + d[1] * s * .42, p[2])], cols[i % len(cols)], .015, [0, .6, 0])


def telescope(K, x, y, z, yaw, k=1., c='p:cloth'):
    with K.at(x, y, z, yaw, k=k):
        for i in range(3): a = 2 * pi * i / 3 + .5; K.beam((0, 0, 1.05), (.42 * cos(a), .42 * sin(a), 0), .045, .03, 'p:wood2')
        K.cyl((0, 0, 1.02), (0, 0, 1.2), .05, n=8, skin='p:dark'); d = (0, -cos(radians(38)), sin(radians(38))); p = lambda t: (0, d[1] * t, 1.28 + d[2] * t)
        K.cyl(p(-.45), p(.6), .075, .085, 10, c, '01'); K.cyl(p(.6), p(.74), .105, .105, 10, 'p:navy', '01'); K.cyl(p(-.58), p(-.45), .04, .05, 8, 'p:dark', '0'); K.cyl((.09, d[1] * -.3, 1.28 + d[2] * -.3 + .07), (.09, d[1] * .05, 1.28 + d[2] * .05 + .07), .022, n=6, skin='p:dark', caps='01')


def guitar(K, x, y, z, yaw, tilt=-12, c='p:red', stand=True):
    with K.at(x, y, z, yaw, tilt):
        b = [(.0, .0), (.17, .03), (.2, .14), (.13, .24), (.15, .36), (.1, .45), (-.1, .45), (-.15, .36), (-.13, .24), (-.2, .14), (-.17, .03)]
        with K.at(0, 0, .12, 0, 90): K.prism(b, -.03, .03, c, bev=.012, bot=True); K.cbox(0, .1, .03, .14, .03, .012, 'p:ink'); K.cyl((0, .24, .03), (0, .24, .036), .045, n=8, skin='p:ink')
        K.box(-.026, -.045, .5, .026, -.01, 1.12, 'p:woodd'); K.box(-.04, -.04, 1.12, .045, -.012, 1.28, c); [K.box(s * .05 - .012, -.035, 1.15 + i * .045, s * .05 + .012, -.02, 1.17 + i * .045, 'p:silver') for s in (-1, 1) for i in range(3)]
        if stand: K.tube([(-.16, -.09, .02), (-.05, .12, .5), (.05, .12, .5), (.16, -.09, .02)], .012, 4, 'p:dark')


def dress(K, L):
    """社团楼外廊上的生活痕迹：横幅、彩旗、盆栽、望远镜、纸箱、海报。"""
    X0 = -27.; B = 5.4
    def hang(x, z, w, cell, h, y=YP - .075): K.sheet([(x - w / 2, y, z - h), (x + w / 2, y, z - h), (x + w / 2, y, z), (x - w / 2, y, z)], 'c:prop/' + cell, .012, [.18, .18, 0, 0]); K.tube([(x - w / 2, y, z + .01), (x + w / 2, y, z + .01)], .014, 4, 'p:wood2')
    hang(-13.5, FL[1] + .98, 4.7, 'hang_a', 1.07); hang(-24.2, FL[2] + .98, 3.3, 'hang_b', 1.05); hang(-2.9, FL[1] + .98, 3.3, 'hang_c', 1.05)
    for i in range(5): bunting(K, (X0 + B * i + .1, YP - .16, FL[1] - .38), (X0 + B * (i + 1) - .1, YP - .16, FL[1] - .38), .32, 14)
    telescope(K, -3.2, 24.55, FL[2], 24); telescope(K, -1.4, 24.7, FL[2], -20, .82, 'p:navy2')
    with K.at(-4.6, 25.72, FL[2]): K.cbox(0, 0, 0, .9, .4, .72, 'p:wood2', .015); [K.box(-.4 + i * .13, -.1, .72, -.3 + i * .13, .12, .72 + .18 + .05 * (i % 3), ['p:navy', 'p:red', 'p:teal', 'p:lav', 'p:yellow'][i % 5]) for i in range(6)]
    guitar(K, -8.62, 25.62, FL[0], 0); K.box(-8.2, 25.4, FL[0], -7.6, 25.86, FL[0] + .62, 'p:dark', .03); K.poly([(-8.14, 25.395, FL[0] + .06), (-7.66, 25.395, FL[0] + .06), (-7.66, 25.395, FL[0] + .46), (-8.14, 25.395, FL[0] + .46)], 'p:grey3'); K.box(-8.12, 25.39, FL[0] + .5, -7.68, 25.4, FL[0] + .57, 'p:gold2', 0, 'n')
    with K.at(-8., 25.6, FL[1]):                                      # 电脑部门口的旧显示器和小机器人
        K.cbox(0, 0, 0, .95, .42, .7, 'p:wood2', .015); K.box(-.4, -.16, .7, .1, .2, 1.12, 'p:cream', .03); K.poly([(-.35, -.165, .76), (.05, -.165, .76), (.05, -.165, 1.07), (-.35, -.165, 1.07)], 'c:prop/crt'); bot(K, .33, 0, .7, .32)
    for x, y, f, c, s in ((-26.2, 25.6, 0, 'leaf1', .7), (-25.5, 25.72, 0, 'tulip', .5), (-22.2, 25.65, 0, 'fern', .75), (-11.2, 25.6, 0, 'leaf2', .6), (-16.7, 25.65, 1, 'leaf1', .55), (-21.9, 25.6, 1, 'tulip', .5), (-.5, 25.6, 1, 'fern', .7), (-10.4, 25.7, 2, 'leaf2', .55), (-5.8, 25.7, 0, 'rape', .6)):
        plant_pot(K, x, y, FL[f], .15 + .03 * (int(-x) % 3), .24, c, s, ['p:terra', 'p:sky', 'p:cream', 'p:pink2'][int(-x) % 4])
    for x, y, f, w, h in ((-18.6, 25.6, 0, .5, .4), (-18.05, 25.66, 0, .42, .32), (-12., 25.6, 1, .55, .42), (-19.4, 25.62, 2, .5, .4)): K.cbox(x, y, FL[f], w, .42, h, 'p:tan', .012); K.box(x - w / 2 - .004, y - .04, FL[f] + h * .3, x + w / 2 + .004, y + .04, FL[f] + h + .004, 'p:paper', 0, 'b')
    for x, f in ((-20.2, 0), (-14.9, 0), (-9.3, 1), (-14.8, 1), (-4.2, 1)): K.tube([(x, 25.88, FL[f] + .05), (x + .06, 25.95, FL[f] + 1.35)], .014, 5, 'p:wood1'); K.cbox(x, 25.86, FL[f], .26, .1, .22, 'p:straw', .02)
    for x, z, c in ((-20.86, FL[0] + 1.2, 'ps_a'), (-15.48, FL[0] + 1.25, 'ps_b'), (-10.12, FL[0] + 1.2, 'ps_d'), (-15.5, FL[1] + 1.25, 'ps_c'), (-26.3, FL[1] + 1.2, 'ps_e'), (-20.86, FL[2] + 1.2, 'ps_f')): K.sign(x - .15, z, x + .15, z + .42, 'prop/' + c, YF, .008, 'p:paper')
    with K.at(-25.7, 24.35, FL[2]):                                   # 怪谈研究会门口：蜡烛和布幽灵
        for i, (a, b, h) in enumerate(((0, 0, .16), (.18, .1, .1), (-.16, .12, .12), (.05, .26, .2))): K.cyl((a, b, 0), (a, b, h), .035, n=6, skin='p:cloth'); K.cyl((a, b, h), (a, b, h + .07), .015, 0, 4, 'M_lamp', '')
        ghost(K, .75, 1.1, .9, .5)


def bot(K, x, y, z, k=1.):
    """巴掌大的迎新机器人。"""
    with K.at(x, y, z, 12, k=k):
        K.box(-.3, -.22, .12, .3, .22, .52, 'p:mint', .06); K.box(-.36, -.26, .58, .36, .26, 1.08, 'p:cloth', .08); K.box(-.28, -.272, .66, .28, -.255, 1.0, 'p:navyd', 0, 'n')
        for s in (-1, 1): K.ball(s * .12, -.275, .86, .045, 'p:term', 6, 4); K.cyl((s * .16, 0, 0), (s * .16, 0, .14), .07, n=8, skin='p:dark'); K.tube([(s * .3, 0, .42), (s * .44, -.06, .34), (s * .44, -.2, .3 if s > 0 else .5)], .04, 5, 'p:term')
        K.tube([(-.06, -.272, .74), (0, -.272, .715), (.06, -.272, .74)], .012, 4, 'p:term', caps=False); K.cyl((0, 0, 1.08), (0, 0, 1.26), .015, n=4, skin='p:grey3'); K.ball(0, 0, 1.3, .05, 'p:pink2', 8, 5)


def ghost(K, x, y, z, k=1., sw=.35):
    """白布幽灵。"""
    with K.at(x, y, z, 10, k=k):
        n = 14; pr = [(.42, 0), (.36, .3), (.32, .7), (.29, .95), (.18, 1.14), (0, 1.2)]; g = K.sg()
        for (r0, z0), (r1, z1) in zip(pr, pr[1:]):
            for i in range(n):
                q = lambda r, zz, j: (r * (1 + (.1 * sin(j * 2 * pi * 4 / n) if zz < .4 else 0)) * cos(2 * pi * j / n), r * (1 + (.1 * sin(j * 2 * pi * 4 / n) if zz < .4 else 0)) * sin(2 * pi * j / n), zz)
                P = [q(r0, z0, i), q(r0, z0, i + 1)] + ([q(r1, z1, i + 1), q(r1, z1, i)] if r1 else [(0, 0, z1)]); K.poly(P, 'p:cloth', g, [sw * max(0, 1 - p[2]) for p in P])
        for s in (-1, 1): K.ball(s * .1, -.27, .86, .04, 'p:ink', 6, 4, 1.4)
        K.ball(0, -.315, .7, .035, 'p:ink', 6, 4)


# ===================== 招新广场 =====================
def chair(K, x, y, yaw, c='p:sky2'):
    with K.at(x, y, 0, yaw):
        K.box(-.2, -.2, .42, .2, .18, .45, c, .01); K.box(-.2, .16, .6, .2, .19, .82, c, .01)
        for s in (-1, 1): K.beam((s * .19, -.18, 0), (s * .19, .2, .84), .025, .02, 'p:silver'); K.beam((s * .19, .2, 0), (s * .19, -.16, .43), .018, .02, 'p:silver', False)


def easel(K, x, y, yaw, cell, k=1.):
    """画架看板，倾斜 9 度。"""
    with K.at(x, y, 0, yaw, k=k):
        with K.at(0, 0, 0, 0, -9):
            K.sign(-.44, .38, .44, 1.9, 'prop/' + cell, 0, .03, 'p:wood3', back=True, frame=.035, fskin='p:wood2'); K.box(-.4, -.07, .3, .4, .02, .35, 'p:wood2')
            for s in (-1, 1): K.box(s * .3 - .022, .0, 0, s * .3 + .022, .035, 2.02, 'p:wood2', 0, 'b')
        K.beam((0, .33, 1.72), (0, .92, 0), .04, .03, 'p:wood2'); K.beam((0, .1, .33), (0, .8, .33), .02, .02, 'p:wood2')


def crate(K, x0, y0, z0, x1, y1, z1, skin, fill, t=.02, fz=.06):
    """敞口箱：外壁、箱口、内壁和里面的填料面（低于箱口 fz）。"""
    K.box(x0, y0, z0, x1, y1, z1, skin, 0, 't'); f = z1 - fz; O, I = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], [(x0 + t, y0 + t), (x1 - t, y0 + t), (x1 - t, y1 - t), (x0 + t, y1 - t)]
    for i in range(4): j = (i + 1) % 4; K.poly([(*O[i], z1), (*O[j], z1), (*I[j], z1), (*I[i], z1)], skin); K.poly([(*I[j], f), (*I[i], f), (*I[i], z1), (*I[j], z1)], skin)
    K.poly([(*p, f) for p in I], fill)


def table(K, kind, w=1.8, cloth='p:cloth'):
    """长桌加正面布招。局部原点在桌子正中落地，正面 -y。"""
    d = .6; h = .74
    K.box(-w / 2, -d / 2, h - .035, w / 2, d / 2, h, 'p:wood1', .01)
    for s in (-1, 1): K.tube([(s * (w / 2 - .12), -d / 2 + .08, 0), (s * (w / 2 - .12), -d / 2 + .08, h - .04)], .016, 5, 'p:grey3', caps=False); K.tube([(s * (w / 2 - .12), d / 2 - .06, 0), (s * (w / 2 - .12), d / 2 - .06, h - .04)], .016, 5, 'p:grey3', caps=False); K.beam((s * (w / 2 - .12), -d / 2 + .08, .2), (s * (w / 2 - .12), d / 2 - .06, .2), .02, .02, 'p:grey3', False)
    a = w / 2 + .012; b = d / 2 + .012; q = .012
    K.poly([(-a, -b, h + q), (a, -b, h + q), (a, b, h + q), (-a, b, h + q)], cloth); K.poly([(-a, -b, h - .58), (a, -b, h - .58), (a, -b, h + q), (-a, -b, h + q)], 'c:prop/bn_' + kind, sw=[.12, .12, 0, 0])
    for s in (-1, 1):
        P = [(s * a, -b, h - .3), (s * a, b, h - .3), (s * a, b, h + q), (s * a, -b, h + q)]; W_ = [.1, .1, 0, 0]; K.poly(P[::s], cloth, sw=W_[::s]); Q = [(p[0] - s * .006, p[1], p[2]) for p in P]; K.poly(Q[::-s], cloth, sw=W_[::-s])
        for i in (0, 1): K.poly([Q[i], Q[i + 1], P[i + 1], P[i]][::s], cloth, sw=[W_[i], W_[i + 1], W_[i + 1], W_[i]][::s])
        P = [(s * a, -b, h - .58), (s * a, -b + .006, h - .58), (s * a, -b + .006, h - .3), (s * a, -b, h - .3)]; K.poly(P[::s], cloth, sw=.12)
    K.poly([(-a, -b + .006, h - .58), (a, -b + .006, h - .58), (a, -b, h - .58), (-a, -b, h - .58)], cloth, sw=.12)
    K.poly([(a, -b + .006, h - .58), (-a, -b + .006, h - .58), (-a, -b + .006, h + q), (a, -b + .006, h + q)], cloth)
    return h + q


def flyers(K, x, y, z, n=3, cells=('ps_a', 'ps_b', 'ps_d')):
    for i in range(n):
        with K.at(x + i * .27, y, z, K.rnd.uniform(-14, 14)): K.box(-.1, -.14, 0, .1, .14, .012 + .012 * (i % 2), 'p:paper', 0, 'bt'); q = .0125 + .012 * (i % 2); K.poly([(-.1, -.14, q), (.1, -.14, q), (.1, .14, q), (-.1, .14, q)], 'c:prop/' + cells[i % len(cells)])


def clipboard(K, x, y, z, yaw):
    with K.at(x, y, z, yaw): K.box(-.12, -.17, 0, .12, .17, .034, 'p:wood2', 0, 'b'); K.box(-.1, -.15, .034, .1, .12, .039, 'p:cloth', 0, 'b'); K.box(-.04, .11, .034, .04, .16, .052, 'p:silver', 0, 'b'); K.beam((.14, -.1, .008), (.18, .05, .008), .014, .014, 'p:blue')


def candle(K, x, y, z, h): K.cyl((x, y, z), (x, y, z + h), .03, n=6, skin='p:cloth'); K.cyl((x, y, z + h), (x, y, z + h + .06), .014, 0, 4, 'M_lamp', '')


def tent(K, w, d, h, c1, c2):
    """方顶布篷：四根杆、尖顶、荷叶边。"""
    for s in (-1, 1):
        for t in (-1, 1): K.cyl((s * w / 2, t * d / 2, 0), (s * w / 2, t * d / 2, h), .025, n=6, skin='p:silver'); K.cbox(s * w / 2, t * d / 2, 0, .3, .3, .09, 'p:grey3', .02, 'b')
    top = (0, 0, h + .95); a, b = w / 2 + .1, d / 2 + .1; C4 = [(-a, -b), (a, -b), (a, b), (-a, b)]
    for i in range(4):
        p, q = C4[i], C4[(i + 1) % 4]; n = 8
        for k in range(n):
            u, v = lerp(p, q, k / n), lerp(p, q, (k + 1) / n); m = lerp(u, v, .5); c = c1 if (k + i) % 2 else c2
            mid = lambda r: (r[0] * .42, r[1] * .42, h + .42)
            K.poly([(*u, h), (*v, h), mid(v), mid(u)], c); K.poly([mid(u), mid(v), top], c); K.poly([(*v, h), (*u, h), (mid(u)[0], mid(u)[1], h + .4), (mid(v)[0], mid(v)[1], h + .4)], 'p:offwhite'); K.poly([(mid(v)[0], mid(v)[1], h + .4), (mid(u)[0], mid(u)[1], h + .4), (0, 0, h + .92)], 'p:offwhite')
            K.sheet([(*u, h - .2), (*m, h - .3), (*v, h - .2), (*v, h), (*u, h)], c, .01, [.25, .3, .25, 0, 0], rim=(0, 1, 3) + (2,) * (k == n - 1) + (4,) * (k == 0))    # 转角两头也收口
    K.ball(0, 0, h + .98, .06, 'p:gold', 6, 4)


def stall(K, C, L, kind, x, y, yaw, side=1, tentc=None, no_table=False):
    """一个社团的摊位。朝向 yaw（kit 角：0 朝南，180 朝北）。"""
    with K.at(x, y, G0, yaw), C.at(x, y, G0, yaw):
        z = table(K, kind, cloth=dict(music='p:pink', ai='p:navyd', astro='p:navy', garden='p:mint', news='p:yellow', ghost='p:purple', run='p:sky', soccer='p:cloth')[kind])
        C.box(-.92, -.33, 0, .92, .33, .9); easel(K, side * 1.45, -.12, -8 * side, 'bd_' + kind); C.box(side * 1.45 - .45, -.25, 0, side * 1.45 + .45, .5, 1.8)
        for i, s in enumerate((-.45, .45)): chair(K, s, .72 + .06 * i, 180 + 12 * s, ['p:sky2', 'p:pink2', 'p:cloth'][(i + len(kind)) % 3])
        flyers(K, -.62 * side if side > 0 else .1, -.12, z, 2); clipboard(K, .1, .02, z, 10)
        if tentc: tent(K, 3.4, 2.6, 2.35, *tentc); [C.cbox(a * 1.7, b * 1.3, 0, .16, .16, 2.4) for a in (-1, 1) for b in (-1, 1)]
        if kind == 'ai':
            K.box(.38, -.12, z, .8, .14, z + .02, 'p:grey2', .005); K.box(.38, .12, z + .02, .8, .14, z + .3, 'p:dark', .005); K.poly([(.4, .117, z + .035), (.78, .117, z + .035), (.78, .117, z + .285), (.4, .117, z + .285)], 'c:prop/screen'); bot(K, -.1, .1, z, .3)
        if kind == 'astro':
            telescope(K, -side * 1.5, -.1, 0, 15 * side); K.cyl((.55, .02, z), (.55, .02, z + .22), .012, n=5, skin='p:gold'); K.ball(.55, .02, z + .33, .12, 'p:gold2', 10, 6)
            for a, r, c in ((.3, .2, 'p:sky2'), (2.2, .27, 'p:red'), (4., .34, 'p:aqua')): K.ball(.55 + r * cos(a), .02 + r * sin(a), z + .33, .035, c, 6, 4)
            with K.at(.55, .02, z + .33, 0, 24): K.lathe([(.18, -.004), (.23, 0), (.18, .004)], 14, 'p:tan', smooth=False)
        if kind == 'garden':
            for i, c in enumerate(('leaf1', 'tulip', 'tomato')): plant_pot(K, .1 + i * .28, .1, z, .08, .13, c, .34, ['p:terra', 'p:sky', 'p:cream'][i])
            crate(K, -side * 1.6 - .3, -.2, .28, -side * 1.6 + .3, .2, .5, 'p:wood1', 'p:leaf'); K.cbox(-side * 1.6, 0, 0, .5, .34, .28, 'p:wood2', .015)
            for i in range(16): K.ball(-side * 1.6 - .22 + (i % 6) * .088, -.12 + i // 6 * .12, .46, .042, 'p:berry', 6, 4, 1.2)
            with K.at(-side * 1.05, .1, 0, 30): K.cyl((0, 0, 0), (0, 0, .24), .11, .1, 9, 'p:sky2'); K.tube([(.1, 0, .06), (.3, 0, .26)], .022, 5, 'p:sky2'); K.cyl((.28, 0, .25), (.34, 0, .3), .03, .055, 6, 'p:sky2'); K.tube([(-.1, 0, .08), (-.22, 0, .2), (-.06, 0, .32), (.06, 0, .25)], .014, 5, 'p:sky2')
        if kind == 'news':
            for i in range(3): K.box(.3, -.18, z + i * .035, .62, .22, z + .03 + i * .035, 'p:paper', .003, 'b')
            K.poly([(.302, -.178, z + .104), (.618, -.178, z + .104), (.618, .218, z + .104), (.302, .218, z + .104)], 'c:prop/paperpile')
            with K.at(-side * 1.5, -.2, 0, 20 * side):
                for i in range(3): a = 2.1 * i + .4; K.beam((0, 0, 1.2), (.34 * cos(a), .34 * sin(a), 0), .025, .025, 'p:dark')
                K.box(-.11, -.06, 1.2, .11, .06, 1.35, 'p:dark', .015); K.cyl((0, -.06, 1.27), (0, -.2, 1.27), .055, .06, 10, 'p:ink'); K.box(-.05, -.04, 1.35, .05, .04, 1.4, 'p:dark')
        if kind == 'ghost':
            K.ball(.42, 0, z + .16, .12, 'p:lav', 10, 7); K.lathe([(.1, 0), (.08, .05)], 8, 'p:gold', .42, 0, z); candle(K, .7, .1, z, .14); candle(K, .78, -.06, z, .1); candle(K, -.76, .12, z, .18); ghost(K, -side * 1.6, .1, .55, .95); K.cyl((-side * 1.6, .1, 0), (-side * 1.6, .1, .7), .02, n=5, skin='p:woodd')
        if kind == 'run':
            for i, c in enumerate(('p:gold', 'p:silver', 'p:rust')): K.cyl((.3 + i * .2, 0, z), (.3 + i * .2, 0, z + .015), .055, n=10, skin=c); K.box(.3 + i * .2 - .012, .04, z, .3 + i * .2 + .012, .24, z + .006, ['p:red', 'p:blue', 'p:term'][i], 0, 'b')
            hurdle(K, -side * 1.65, .1, 0, 90, .76); [K.beam((-.75 + i * .09, .1, z + .02), (-.72 + i * .09, .26, z + .02), .03, .03, c) for i, c in enumerate(('p:red', 'p:yellow', 'p:sky2'))]
        if kind == 'soccer':
            for i, (a, b, c) in enumerate(((0, 0, 0), (.24, .02, 0), (.12, .2, 0), (.12, .08, .19))): ball3(K, -side * 1.5 + a, -.1 + b, c, .11, 'soccer')
            ball3(K, .5, .02, z, .11, 'soccer'); K.cyl((.5, .02, z), (.5, .02, z + .02), .06, n=8, skin='p:grey3')
        if kind == 'music':
            guitar(K, -side * 1.35, .0, 0, 10 * side, c='p:red'); guitar(K, -side * 1.85, .1, 0, -8 * side, c='p:sky2')
            K.box(-side * 2.6 - .3, -.1, 0, -side * 2.6 + .3, .28, .66, 'p:dark', .03); K.poly([(-side * 2.6 - .24, -.105, .06), (-side * 2.6 + .24, -.105, .06), (-side * 2.6 + .24, -.105, .48), (-side * 2.6 - .24, -.105, .48)], 'p:grey3'); K.box(-side * 2.6 - .24, -.112, .52, -side * 2.6 + .24, -.1, .6, 'p:gold2', 0, 'n'); C.box(-side * 2.95, -.2, 0, -side * 1.1, .35, 1.)


def hurdle(K, x, y, z, yaw, h=.84):
    with K.at(x, y, z, yaw):
        K.box(-.6, -.02, h - .07, .6, .02, h, 'p:cloth', .008)
        for i in range(3): K.box(-.42 + i * .36, -.024, h - .068, -.3 + i * .36, .024, h - .002, 'p:red', 0, 'tb')
        for s in (-1, 1): K.box(s * .5 - .02, -.02, .03, s * .5 + .02, .02, h - .07, 'p:silver'); K.box(s * .5 - .025, -.02, 0, s * .5 + .025, .68, .035, 'p:silver', .005)


def ring_bench(K, C, L, x, y, r0=1.75, r1=2.2, name='', n=12, gap=()):
    """绕树一圈的木长椅。"""
    for i in range(n):
        if i in gap: continue
        a0, a1 = 2 * pi * i / n + .015, 2 * pi * (i + 1) / n - .015
        for k in range(3):
            q0, q1 = r0 + (r1 - r0) * k / 3 + .012, r0 + (r1 - r0) * (k + 1) / 3 - .012
            K.prism([(x + q0 * cos(a0), y + q0 * sin(a0)), (x + q1 * cos(a0), y + q1 * sin(a0)), (x + q1 * cos(a1), y + q1 * sin(a1)), (x + q0 * cos(a1), y + q0 * sin(a1))], G0 + .4, G0 + .445, 'p:wood1', bot=True)
        am = 2 * pi * i / n; K.beam((x + r0 * cos(am), y + r0 * sin(am), G0 + .37), (x + r1 * cos(am), y + r1 * sin(am), G0 + .37), .06, .06, 'p:iron'); [K.cbox(x + q * cos(am), y + q * sin(am), G0 - .02, .045, .045, .38, 'p:iron', 0, 'bt') for q in (r0 + .06, r1 - .06)]
    C.prism(circle(x, y, r1 + .02, 12), 0, G0 + .45)


def plaza(K, C, L):
    y1, y0 = 20.3, 6.4
    stall(K, C, L, 'ghost', -23.4, y1, 6, 1, ('p:purple', 'p:lav')); stall(K, C, L, 'news', -18.4, y1 + .1, -4, -1)
    stall(K, C, L, 'astro', -8.2, y1, 4, 1, ('p:navy2', 'p:cloth')); stall(K, C, L, 'ai', -3.2, y1 + .2, -5, -1)
    stall(K, C, L, 'soccer', -22.2, y0, 176, -1); stall(K, C, L, 'run', -17.4, y0 - .1, 184, 1); stall(K, C, L, 'garden', -7.6, y0, 177, 1); stall(K, C, L, 'music', -1.2, y0, 184, -1, ('p:pink2', 'p:cloth'))
    ring_bench(K, C, L, -13, 13)
    for x, y in ((-20.2, 13.2), (-5.8, 13.)):                          # 拉灯串和彩旗的木杆
        K.cyl((x, y, G0), (x, y, 4.3), .055, .045, 8, 'p:wood2'); K.cbox(x, y, G0, .5, .5, .3, 'p:cream', .03, 'b'); K.ball(x, y, 4.34, .07, 'p:gold', 6, 4); C.cbox(x, y, 0, .5, .5, 3.)
    top = (-13., 13., 4.9)
    for p in ((-20.2, 13.2, 4.2), (-5.8, 13., 4.2)): bunting(K, p, (top[0] + (p[0] - top[0]) * .3, top[1] + (p[1] - top[1]) * .3, 4.35), .45, 16)
    bunting(K, (-20.2, 13.2, 4.2), (-27., 23.8, 6.2), .6, 26); bunting(K, (-5.8, 13., 4.2), (0., 23.8, 6.2), .6, 26)
    # 粉笔画在地上的箭头（贴着地面的薄片）和散落的传单
    for x, y, a, c in ((-15.8, 9.4, 20, 'ps_a'), (-10.3, 16.6, -35, 'ps_d'), (-4.4, 10.8, 70, 'ps_b'), (-24.8, 15.1, 130, 'ps_c')):
        with K.at(x, y, G0 + .008, a): K.poly([(-.12, -.17, 0), (.12, -.17, .012), (.12, .17, .004), (-.12, .17, 0)], 'c:prop/' + c, sw=.05)
