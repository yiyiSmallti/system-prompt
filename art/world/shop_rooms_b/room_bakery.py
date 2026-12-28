# -*- coding: utf-8 -*-
"""麦田面包房：奶油黄、蜂蜜木、白砖、鼠尾草绿；一面面包墙，一座烧着火的砖炉。"""
import math
import random

import food
from kit import (G, Tile, archpoly, arcpts, ball, box, card, cyl, disc, floor, frame, lathe, lerp, loft, prism, rrect, sheet, slab, smooth_path, soft, text3d, tube, wall)
from paint import al, cool, fontpath, hx, mat, mix, rgb, tone
from props import (Kit, L_WHEAT, _Full, bar, basket, board, casing, cup, curtain, door_jamb, extr, jar, leafcard, mat_rug, outside, pendant, pic, plant, pothos, rope, shell, steam, swing_doors, trim, wainscot, window, wire)

sin, cos, pi, tau = math.sin, math.cos, math.pi, math.tau
CREAM, BUTTER, HONEY, SAGE, SAGE_D, TERRA, BROWN, INK = '#FFF7E4', '#FFE59C', '#F2B84B', '#97B585', '#6F9068', '#D77A52', '#7A4A2C', '#4A3630'
X0, X1, D, H = -4.5, 4.5, 7.0, 3.3
LOOK = {'day': dict(Ambient=(1.0, .985, .95), LampAmt=.16), 'night': dict(Ambient=(.17, .14, .22), LampAmt=1.0, Glow=.65)}


def build():
    K = Kit('bakery', 'Bakery', '麦田面包房', 515)
    food.Q = .62
    b, r, sw = K.b, K.r, K.sw
    mat('M_Bakery_Props', 'opaque', '#FFFFFF', '#E0CAC6', tex='bakery_atlas.png')
    mat('M_Bakery_Sign', 'sign', '#FFFFFF', '#FBEDE4', tex='bakery_glow.png', night=1.0)
    mat('M_Bakery_Lamp', 'lamp', '#FFF6DE', '#FBE6C4', tex='bakery_glow.png', night=2.0)
    mat('M_Bakery_Floor', 'ground', '#F1CB92', '#C9A293', tex='floor_planks.png')
    mat('M_Bakery_Wood', 'opaque', '#E3AE68', '#C8967A', tex='wood.png')
    mat('M_Bakery_Plaster', 'opaque', '#FFEBB4', '#EDD4A4', tex='plaster.png')
    mat('M_Bakery_Brick', 'opaque', '#FFF8EA', '#DDD0DC', tex='brick.png')
    mat('M_Bakery_Terra', 'opaque', '#E08E63', '#B4706C', tex='brick.png')
    K.WO = Tile('M_Bakery_Wood', 1.4)
    K.PL = Tile('M_Bakery_Plaster', 2.4, grain='none', jit=False)
    K.BR = Tile('M_Bakery_Brick', .96, grain='none', jit=False)
    K.TR = Tile('M_Bakery_Terra', .80, grain='none', jit=False)
    K.GLS = Tile('M_Glass', 1, 1, jit=False)
    K.cr, K.sg, K.sgd, K.bw = sw(CREAM), sw(SAGE, hi='#D9EACB'), sw(SAGE_D, hi='#B4CDA6'), sw(BROWN, hi='#C48F63')
    K.st, K.brass, K.ink = sw('#C9CAD4', hi='#FFFFFF'), sw('#DDB05E', hi='#FFF0BE'), sw(INK, hi='#8E7468')
    K.dado = sw('#FFF0CE').flat(.86)  # 墙裙和柜背板：暖奶油色，不带冷底
    K.WV = K.cell('weave', 150, 66, weave)
    K.WV2 = K.cell('weave2', 150, 66, lambda c: weave(c, '#B9824A', '#D9A867', '#8E5C30'))
    K.GY = K.cell('gingham_y', 128, 128, lambda c: gingham(c, HONEY))
    K.GG = K.cell('gingham_g', 128, 128, lambda c: gingham(c, SAGE))
    K.PA = K.cell('paper', 120, 60, parchment)
    K.BULB = K.S.sw('#FFEFC4', k=.03, mat='M_Bakery_Lamp')
    house(K)
    breadwall(K)
    island(K)
    cakecase(K)
    cashier(K)
    slicer(K)
    oven(K)
    kitchen(K)
    right_wall(K)
    front(K)
    above(K)
    layout(K)
    return K


# ------------------------------------------------------------------ 花纹

def weave(c, base='#D9A760', hi='#F0CB8C', lo='#A8753C'):
    c.rect(0, 0, c.w, c.h, lo)
    n, m = 12, 6
    w, h = c.w / n, c.h / m
    for i in range(n):
        for j in range(m):
            if (i + j) % 2:
                c.rect(i * w - 1, j * h + 1.4, (i + 1) * w + 1, (j + 1) * h - 1.4, base, 3)
                c.line([(i * w + 1, j * h + 3.4), ((i + 1) * w - 1, j * h + 3.4)], hi, 1.6)
            else:
                c.rect(i * w + 2.4, j * h - 1, (i + 1) * w - 2.4, (j + 1) * h + 1, tone(base, -.05), 3)
                c.line([(i * w + 4.4, j * h + 1), (i * w + 4.4, (j + 1) * h - 1)], hi, 1.2)


def gingham(c, col, n=8):
    c.rect(0, 0, c.w, c.h, '#FFFDF4')
    p = c.w / n
    for i in range(0, n, 2):
        c.rect(i * p, 0, (i + 1) * p, c.h, al(col, .42))
    for j in range(0, n, 2):
        c.rect(0, j * p, c.w, (j + 1) * p, al(col, .42))
    for i in range(0, n, 2):
        for j in range(0, n, 2):
            c.rect(i * p, j * p, (i + 1) * p, (j + 1) * p, al(col, .55))


def parchment(c):
    c.rect(0, 0, c.w, c.h, '#F2E2BE')
    c.rect(3, 3, c.w - 3, c.h - 3, '#FBF1D6', 2)
    c.mottle(2, .06, 10, (6, 22), '#FFFFFF', '#D9B87C')


def pricecard(c, name, price, col=SAGE_D, new=False):
    w, h = c.w, c.h
    c.rect(0, 0, w, h, CREAM)
    c.rect(1.5, 1.5, w - 1.5, h - 1.5, None, 3, col, 1.6)
    c.wheat(10, h - 5, 27, -78, '#E0AE4A', '#C08A34')
    c.text(w * .56, h * .36, name, 'kuaile', 17, INK, maxw=w * .74)
    c.text(w * .50, h * .76, str(price), 'sansb', 13, '#C8502E')
    c.text(w * .62 + len(str(price)) * 1.6, h * .78, 'token', 'sansb', 7.5, '#9A7C68', 'lm')
    if new:
        c.star(w - 13, 11, 10, '#E8604A', .6, 9)
        c.text(w - 13, 11, '新', 'sansb', 9, '#FFFFFF')


def tag(K, key, w=.15, h=.066, x=0, y=0, z=0, rx=-16, col=SAGE_D, new=False, name=None, price=None):
    n, p = (name, price) if name else food.BREADS[key][1:3]
    b = K.b
    b.put(box(w, .008, h, .0015), {'f': K.cell('tag_' + key, 124, 54, lambda c: pricecard(c, n, p, col, new)), '*': K.cr}, x, y, z, rx=rx)


# ------------------------------------------------------------------ 房子

def house(K):
    b, r, sw = K.b, K.r, K.sw
    door, w1, w2 = (-.95, .95, 0, 2.30), (-4.05, -1.55, .92, 2.42), (1.55, 4.05, .72, 2.42)

    def inner(n):
        if n == 'back':
            return [(0, H, K.BR)]
        return [(0, .92, K.dado), (.92, H, K.PL)]
    hole = (4.5 + 1.62, 4.5 + 4.02, 1.06, 2.16)
    with b.bright(0.4):
        shell(K, X0, X1, D, H, [door, w1, w2], inner, K.BR, floor_paint=Tile('M_Bakery_Floor', 2.0, world=True, jit=False), fstep=.5, step=.55, back=[hole])
    outside(K, X0, X1, H, K.cell('pave', 200, 90, paving))
    for q in (door, w1, w2):
        casing(K, *q, K.sg, sill=q is not door, sillp=K.WO)
    door_jamb(K, door[0], door[1], door[3], K.sg, sill=K.brass)
    swing_doors(K, .895, 2.24, K.sgd, K.GLS, bottom=.62, top=.12, stile=.10, cols=2, mid=1.52, handle='bar', hp=K.brass, panel=K.sg, kick=K.brass)
    r.door('bakery', '出门', 0, 0, 180, 1.75)
    for q in (w1, w2):
        window(K, *q, K.sg, K.GLS, cols=4, rows=1, top=.42)
    # 墙裙、腰线、踢脚、顶线
    segs = [((X0, .1), (X0, D)), ((X1, D), (X1, .1)), ((X1, .1), (1.04, .1)), ((-1.04, .1), (X0, .1))]
    for p, q in segs:
        trim(b, p, q, 0, .022, .11, K.sg)
    for x0, x1 in ((X1, w2[1] + .10), (w2[0] - .10, 1.04), (-1.04, w1[1] + .10), (w1[0] - .10, X0)):
        segs.append(((x0, .1), (x1, .1)))
    for p, q in segs[:2] + segs[4:]:
        trim(b, p, q, .90, .040, .045, K.WO, .010)
        wainscot(b, p, q, .17, .84, K.dado, .70, .11)
    wainscot(b, (w1[1], .1), (w1[0], .1), .50, .80, K.dado, .62, .09)
    trim(b, (X0, D), (X1, D), 0, .022, .11, K.sg)


def paving(c):
    c.rect(0, 0, c.w, c.h, '#C3B4AE')
    rg = random.Random(8)
    for j in range(5):
        x = -20 if j % 2 else 0
        while x < c.w:
            w = rg.uniform(26, 40)
            c.panel(x + 1, j * 18 + 1, x + w - 1, j * 18 + 17, tone(rg.choice(['#E6D3C2', '#DDC6B4', '#EADCCB']), rg.uniform(-.03, .03)), 3)
            x += w


# ------------------------------------------------------------------ 面包墙

WALLSET = [
    # 每层三格：(种类, 每排个数（从里到外）, 放大, 转角, 垫子)
    [('croissant', (4, 4), 1.36, 12, 'PA'), ('melon', (6, 5), 1.38, 0, 'GY'), ('bagel', (5, 6), 1.42, 0, 'WO')],
    [('cinnamon', (6, 5), 1.50, 0, 'PA'), ('donut', (6, 6), 1.46, 0, 'GG'), ('curry', (5, 5), 1.32, 80, 'PA')],
    [('anpan', (6, 6), 1.40, 0, 'GG'), ('sausage', (7,), 1.55, 84, 'PA'), ('raisin', (5, 6), 1.38, 0, 'GY')],
    [('scone', (7, 6), 1.50, 0, 'WO'), ('tart', (7, 7), 1.55, 0, 'PA'), ('madeleine', (9, 8), 1.55, 6, 'GY')],
]


def breadwall(K):
    b, r, sw, WO = K.b, K.r, K.sw, K.WO
    rg = random.Random(21)
    W, n = 3.24, 3
    with b.bright(.62), b.at(X0, 3.34, 0, face=90, name='面包墙'):
        bw = W / n
        b.put(box(W - .03, .024, 1.90, 0, 'kb', n=(4, 1, 3)), WO.but(grain='z'), 0, -.012, .44)
        # 下柜
        b.put(box(W, .50, .07, 0, 'bkt'), K.bw, 0, -.27, 0)
        b.put(box(W, .54, .36, .010, 'bk', n=(4, 1, 1)), K.sg, 0, -.27, .07)
        for i in range(n):
            x = -W / 2 + (i + .5) * bw
            b.put(box(bw - .08, .016, .27, .008, 'k'), K.sgd, x, -.547, .115)
            b.put(box(.20, .02, .022, .006, 'k'), K.brass, x, -.562, .30)
        b.put(box(W + .04, .57, .035, .010, 'k', n=(6, 1, 1)), WO, 0, -.285, .43)
        for i in range(n + 1):
            x = -W / 2 + i * bw
            P = [(0, .452), (0, 2.36), (-.32, 2.36), (-.50, .452)]
            b.put(prism(P, .045, .006, back=True), K.sg, (x if 0 < i < n else x - math.copysign(.0225, x)) + .0225, 0, 0, rz=90)
        led = K.S.sw('#FFEDBE', k=.03)
        # 四层斜板，板底藏灯条
        for j, z in enumerate((1.90, 1.46, 1.02, .58)):
            dep = lerp(.36, .46, j / 3)
            for i, (key, rows, k, rot, liner) in enumerate(WALLSET[j]):
                x = -W / 2 + (i + .5) * bw
                iw = bw - .05
                with b.at(x, -.02, z, rx=13):
                    b.put(box(iw, dep, .020, .004, 'k'), WO, 0, -dep / 2, 0)
                    b.put(box(iw, .018, .046, .005, 'b'), K.cr, 0, -dep + .009, .018)
                    if j:
                        b.put(box(iw - .06, .020, .014, 0, 't'), led, 0, -.24, .416)
                    lin = {'PA': K.PA, 'GY': K.GY, 'GG': K.GG, 'WO': None}[liner]
                    if lin is not None:
                        b.put(box(iw - .04, dep - .04, .004, 0, 'b'), {'t': lin.part(0, 0, 1, min(1, (dep - .04) / (iw - .04) * lin.w / lin.h)), '*': K.cr}, 0, -dep / 2 + .012, .020)
                    f = food.BREADS[key][0]
                    b.label = '面包'
                    with food.quality(.62):
                        for p, nx in enumerate(rows):
                            yy0 = -dep / 2 + .012 if len(rows) == 1 else (-.095 if p == 0 else -dep + .115)
                            for q in range(nx):
                                if (q * 7 + p * 5 + i * 3 + j * 2) % 17 == 5:
                                    continue
                                xx = (q + .5 - nx / 2) * (iw - .05) / nx + rg.uniform(-.005, .005)
                                with b.at(xx, yy0 + rg.uniform(-.006, .006), .024, face=180 + rot + rg.uniform(-8, 8)):
                                    f(K, k * rg.uniform(.96, 1.04))
                    b.label = '面包墙'
                    tag(K, key, w=.19, h=.082, x=-.30 if (i + j) % 2 else .28, y=-dep - .010, z=-.004, rx=-6, new=key in ('melon', 'cinnamon'))
        # 条纹布篷
        awning(K, W + .22, .62, 2.36, 2.72, 18)
        r.col(W + .05, .56, 2.45, 0, -.28)
    r.spot('bakery_breadwall', 'look', '面包墙', -3.25, 3.34, 270)


def awning(K, W, d, z0, z1, n):
    """店里也支一条布篷：斜面加扇贝边，黄白相间。"""
    b = K.b
    p = W / n
    cols = (K.sw(HONEY, hi='#FFE6A6').flat(.7), K.sw('#FFFBEF').flat(.7))
    for i in range(n):
        x0, x1 = -W / 2 + i * p, -W / 2 + (i + 1) * p
        g = G(60)
        A = [(x0, -d, z0), (x1, -d, z0), (x1, -.001, z1), (x0, -.001, z1)]
        g.face([g.p(*q) for q in A], [(0, 0, 0, 0), (1, 0, 0, 0), (1, 1, 0, 0), (0, 1, 0, 0)], 'f')
        g.face([g.p(*q, 1) for q in A][::-1], [(0, 0, 0, 0)] * 4, 'k')
        S = [(x0, z0), (x0, z0 - .06)] + [(lerp(x0, x1, .5) - cos(pi * t / 4) * p / 2, z0 - .06 - sin(pi * t / 4) * .055) for t in range(1, 4)] + [(x1, z0 - .06), (x1, z0)]
        g.face([g.p(x, -d, z, 2) for x, z in S], [(.5, .5, 0, 0)] * len(S), 'f')
        g.face([g.p(x, -d, z, 3) for x, z in S][::-1], [(.5, .5, 0, 0)] * len(S), 'k')
        g.dim = (p, d, z1 - z0)
        b.put(g, cols[i % 2], sway=lambda a, q, c: max(0, (z0 - c) / .12) * .5)
    for s in (-1, 1):
        b.put(tube([(s * (W / 2 - .02), -d + .01, z0 + .005), (s * (W / 2 - .02), -.001, z0 + .02)], .012, 6), K.brass)
    b.put(tube([(-W / 2, -d + .004, z0 + .002), (W / 2, -d + .004, z0 + .002)], .011, 6), K.brass)


# ------------------------------------------------------------------ 中央岛台

def island(K):
    b, r, sw, WO = K.b, K.r, K.sw, K.WO
    rg = random.Random(5)
    B = lambda key: food.BREADS[key][0]

    def lay(key, pts, k=1.2, rot=0, z=0.0, jit=10):
        for x, y in pts:
            with b.at(x, y, z, face=180 + rot + rg.uniform(-jit, jit), name='面包'):
                B(key)(K, k * rg.uniform(.96, 1.04))
    with b.at(0, 3.36, 0, name='岛台'):
        W, dd = 2.16, 1.16
        for sx in (-1, 1):
            for sy in (-1, 1):
                b.put(lathe([(.034, 0), (.040, .02), (.030, .05), (.046, .10), (.030, .16), (.040, .30), (.046, .42), (.034, .50), (.050, .54), (.050, .56)], 12, crease=60), WO.but(grain='z'), sx * (W / 2 - .10), sy * (dd / 2 - .10), 0)
                b.put(box(.10, .10, .17, .010, 'bt'), WO, sx * (W / 2 - .10), sy * (dd / 2 - .10), .56)
        b.put(box(W - .12, dd - .16, .12, .008, 'b', n=(4, 2, 1)), K.sg, 0, 0, .60)
        b.put(box(W, dd, .045, .014, '', n=(6, 3, 1)), WO, 0, 0, .73)
        b.put(box(W - .24, dd - .24, .028, .008), WO, 0, 0, .19)
        # 下层：面粉袋、木箱、篮子
        with b.at(-.62, -.02, .218, face=172, name='面粉袋'):
            flour(K, .36, .26, .34)
        with b.at(-.18, .10, .218, face=195, name='面粉袋'):
            flour(K, .34, .25, .32)
        basket(K, .20, .16, .20, K.WV2, .30, -.12, .218, rim=K.bw)
        b.put(disc(.92, 12, .150), K.cell('straw', 160, 80, straw), .30, -.12, .218, k=(.20 * 1.14, .16 * 1.14, 1))
        for i in range(9):
            a, q = tau * i / 6 + .3, (.62 if i < 6 else .24)
            b.put(ball(.036, .036, .046, 7, 5), sw(('#F6DDBE', '#FFF6EA', '#E9BE94')[i % 3]), .30 + cos(a) * q * .20, -.12 + sin(a) * q * .16, .218 + (.178 if i < 6 else .205), rx=(i * 37) % 50 - 25, ry=(i * 53) % 60 - 30)
        for i in range(2):
            b.put(box(.30, .34, .13, .008, 'b'), (K.WV, K.WV2)[i], .72, 0, .218 + i * .135, rz=(-4, 6)[i])
        # 台布：一头铺黄格子
        for s in (-1, 1):
            b.put(box(.66, dd / 2 + .006, .006, 0, 'b', n=(2, 2, 1)), {'t': K.GY.part(0, 0, 1, .89), '*': K.cr}, -.62, s * (dd / 4 + .003), .7755)
            with b.at(-.62, s * (dd / 2 + .001), 0, face=180 if s < 0 else 0):
                b.put(sheet(lambda u, v: ((u - .5) * .66, -.004 - .012 * abs(sin(u * pi * 3)) * (1 - v), .775 - .17 * (1 - v)), 9, 2, two=True), K.GY.part(0, 0, 1, .26), sway=lambda a, q, c: (.775 - c) * 1.5)
        z = .776
        # 前排
        basket(K, .22, .15, .085, K.WV, -.76, -.36, z + .006, rim=K.WV2, inside=K.GY)
        lay('cornet', [(-.90 + i * .068, -.44 + .02 * (i % 2)) for i in range(5)], 1.15, 180, z + .05, 6)
        with b.at(-.30, -.36, z, name='木托盘'):
            b.put(slab(rrect(.40, .30, .04, 3), .018, .005), WO)
            b.label = '面包'
            for i in range(4):
                with b.at(-.105 + (i % 2) * .20, -.062 + (i // 2) * .135, .018, face=180 + rg.uniform(-8, 8)):
                    food.creambun(K, 1.18)
        with b.at(.18, -.36, z, name='大理石板'):
            b.put(slab(rrect(.42, .30, .05, 4), .016, .005), sw('#F7F2F0'))
            b.label = '面包'
            for i in range(8):
                with b.at(-.150 + (i % 4) * .100, -.075 + (i // 4) * .14, .016, face=180 + rg.uniform(-5, 5)):
                    food.sandwich(K, 1.10, up=True)
        with b.at(.72, -.34, z, name='烤盘'):
            b.put(frame([(-.25, -.17), (.25, -.17), (.25, .17), (-.25, .17)], [(-.235, -.155), (.235, -.155), (.235, .155), (-.235, .155)], .022, .003).turn(rx=-90), K.st, 0, 0, .022)
            b.put(box(.47, .31, .006, 0, 'b'), {'t': K.PA, '*': K.cr})
            b.label = '面包'
            for i in range(6):
                with b.at(-.155 + (i % 3) * .155, -.075 + (i // 3) * .15, .006, face=180 + rg.uniform(-5, 5)):
                    food.focaccia(K, .92)
        for key, x, dx in (('cornet', -.76, 0), ('creambun', -.30, 0), ('sandwich', .18, 0), ('focaccia', .72, 0)):
            tag(K, key, x=x, y=-.548, z=z + .001, rx=-20, new=key == 'creambun')
        # 上层台阶
        b.put(box(1.50, .46, .30, .010, 'b', n=(3, 1, 1)), {'f': K.cell('islandfront', 300, 62, islandfront), '*': K.sg}, .06, .20, z)
        b.put(box(1.58, .54, .030, .010, '', n=(4, 2, 1)), WO, .06, .20, z + .30)
        zt = z + .33
        # 法棍桶
        with b.at(-.50, .20, zt, name='法棍桶'):
            basket(K, .135, .135, .30, K.WV, 0, 0, 0, flare=1.12, rim=K.WV2)
            b.label = '面包'
            with food.quality(1.0):
                for i in range(7):
                    a = tau * i / 6 + .2
                    rr = .078 if i < 6 else 0
                    with b.at(cos(a) * rr, sin(a) * rr, .285 + .03 * (i % 3), face=180 - math.degrees(a), ry=99):
                        food.baguette(K, 1.12)
        tag(K, 'baguette', x=-.50, y=-.052, z=zt, rx=-18)
        # 乡村面包堆
        with b.at(.02, .20, zt, name='面包板'):
            b.put(slab(rrect(.50, .40, .06, 4), .022, .006), WO)
            b.label = '面包'
            for x, y, zz, k in ((-.12, -.07, .022, 1.12), (.13, -.06, .022, 1.08), (0, .10, .022, 1.12), (.01, .0, .105, 1.05)):
                with b.at(x, y, zz, face=180 + rg.uniform(-60, 60)):
                    food.campagne(K, k)
        tag(K, 'campagne', x=.02, y=-.052, z=zt, rx=-18)
        # 碱水结挂架
        with b.at(.53, .20, zt, name='碱水结架'):
            b.put(cyl(.11, .022, 18, .006), WO)
            b.put(tube([(0, 0, .02), (0, 0, .50)], .013, 8), WO)
            b.put(ball(.022, seg=8, rows=5), K.brass, 0, 0, .51)
            for i, (a, zz) in enumerate(((0, .42), (180, .42), (90, .27), (270, .27))):
                with b.at(0, 0, zz, face=180 + a):
                    b.put(tube([(0, 0, 0), (0, -.10, .018)], .007, 6), WO)
                    b.label = '面包'
                    with b.at(0, -.072, -.028, rx=84):
                        food.pretzel(K, 1.12)
                    b.label = '碱水结架'
        tag(K, 'pretzel', x=.55, y=-.052, z=zt, rx=-18)
        # 麦子插瓶：岛台的制高点
        with b.at(-.93, .32, z + .006, name='麦子插瓶'):
            wheatjug(K, 1.0, 9)
        # 背面一排
        for i in range(2):
            basket(K, .20, .14, .075, (K.WV2, K.WV)[i], .90, .02 + i * .33, z, rim=K.WV, inside=K.GG, seg=12)
        lay('scone', [(.83, .0), (.95, .06), (.90, -.06)], 1.2, 0, z + .03)
        lay('raisin', [(.84, .33), (.96, .38)], 1.15, 0, z + .03)
        r.col(W, dd, 1.14)
        r.spot('bakery_island', 'look', '中央岛台', 0, -1.02, 0)


def islandfront(c):
    w, h = c.w, c.h
    c.vgrad(0, 0, w, h, tone(SAGE, .03), SAGE)
    c.rect(5, 5, w - 5, h - 5, None, 5, '#F6F0DA', 1.8)
    c.text(w / 2, h * .53, '今 日 出 炉', 'kuaile', 34, '#FFFBEC')
    for s in (-1, 1):
        for q in range(3):
            c.wheat(w / 2 + s * (98 + q * 14), h - 10, 38, -90 + s * (10 + q * 8), '#F6DE98', '#E3BE62')


def flour(K, w, d, h):
    b = K.b
    g = soft(w, d, h, .05, 2, .02)
    b.put(g.warp(lambda x, y, z: (x * (1 + .08 * sin(z / h * pi)), y * (1 + .10 * sin(z / h * pi)), z)), {'side': K.cell('flour', 260, 92, flourart), '*': K.sw('#F4EBD8')})


def flourart(c):
    w, h = c.w, c.h
    c.vgrad(0, 0, w, h, '#FFFAEC', '#EFE3C8')
    # 一圈四面：正面居中的位置随圆角平面的展开方向，四面都印
    for i in range(4):
        x = w * (i + .5) / 4
        c.rect(x - 26, h * .20, x + 26, h * .82, None, 3, '#C8502E', 1.6)
        c.text(x, h * .37, '面粉', 'kuaile', 17, '#C8502E')
        c.wheat(x - 9, h * .78, 22, -100, '#E0AE4A', '#C08A34')
        c.wheat(x + 9, h * .78, 22, -80, '#E0AE4A', '#C08A34')


def wheatjug(K, k=1.0, n=9, col='#FFF6E0'):
    b, sw = K.b, K.sw
    with b.at(0, 0, 0, k=k):
        b.put(lathe([(.055, 0), (.085, .03), (.095, .09), (.075, .16), (.050, .20), (.060, .235), (.052, .235), (.045, .20)], 14, crease=60), {'*': K.cell('jug', 120, 80, lambda c: [c.vgrad(0, 0, 120, 80, tone(col, .02), tone(col, -.06)), c.rect(0, 44, 120, 50, SAGE), c.rect(0, 53, 120, 55, SAGE)])})
        wire(b, [(.085, 0, .06), (.135, 0, .10), (.125, 0, .18), (.055, 0, .205)], .009, sw(col), n=2)
        for i in range(n):
            a = i * 137.5
            leafcard(b, L_WHEAT, .50, .22, 0, 0, .17, yaw=a, up=lerp(80, 58, i / n), droop=.10, fold=.0, sway=.8, nv=2)


# ------------------------------------------------------------------ 蛋糕冷柜

def cakecase(K):
    b, r, sw, GLS, WO = K.b, K.r, K.sw, K.GLS, K.WO
    with b.at(-2.62, 5.30, 0, name='蛋糕柜'):
        W = 3.0
        b.put(box(W - .04, .58, .08, 0, 'bt'), K.bw, 0, .02, 0)
        b.put(box(W, .64, .34, .012, 'b', n=(6, 1, 1)), K.cr, 0, 0, .08)
        n = 6
        for i in range(n):
            b.put(box(W / n - .07, .016, .24, .008, 'k'), K.sg, -W / 2 + (i + .5) * W / n, -.326, .13)
        b.put(box(W + .02, .66, .025, .006, '', n=(6, 1, 1)), K.brass, 0, 0, .42)
        # 弧面玻璃
        P = [(-.315, .445)] + [(-.315 + .20 * (1 - cos(a)), 1.02 + .20 * sin(a)) for a in [pi / 2 * i / 5 for i in range(6)]]
        g = extr(P, W - .05, None, 60)
        b.put(g, GLS)
        g = extr([(-.311, .447)] + [(p + .004, q - .003) for p, q in P[1:]], W - .05, None, 60)
        for s in (-1, 1):
            Q = P + [(.30, 1.22), (.30, .445)]
            b.put(prism(Q[::-1], .014, 0, back=True), GLS, s * (W / 2 - .012) + .007, 0, 0, rz=90)
            b.put(tube([(s * (W / 2 - .012), y - .004, z + .003) for y, z in P + [(.30, 1.22)]], .010, 5, up=(1, 0, 0)), K.brass)
        b.put(box(W, .46, .030, .010, '', n=(6, 1, 1)), WO, 0, .10, 1.222)
        b.put(card(W, .79), K.glow('caseback', 220, 60, caseback), 0, .29, .435)
        b.put(box(W, .02, .80, 0, 'fbt'), K.cr, 0, .31, .43)
        b.put(box(W - .10, .03, .018, 0, 't'), K.S.sw('#FFF4D0', k=.03), 0, -.06, 1.20)
        b.put(box(W - .05, .40, .010, .002), GLS, 0, .08, .83)
        for i in range(4):
            b.put(tube([(-W / 2 + .06 + i * (W - .12) / 3, .20, .445), (-W / 2 + .06 + i * (W - .12) / 3, .20, 1.21)], .008, 6, False), K.brass)
        for i in range(4):
            b.put(tube([(-W / 2 + .06 + i * (W - .12) / 3, -.10, .826), (-W / 2 + .06 + i * (W - .12) / 3, .28, .826)], .006, 5, False), K.brass)
        b.put(box(W - .06, .56, .008, 0, 'b'), sw('#FFFDF6'), 0, .0, .445)

        def stand(x, y, z, rr=.125, h=.06):
            b.put(lathe([(rr * .5, 0), (rr * .2, h * .3), (rr * .2, h * .75), (rr, h), (rr, h + .010), (0, h + .010)], 18, crease=45), sw('#FFFDF6'), x, y, z)
            return z + h + .010
        # 下层：整只蛋糕，中间插两块切件
        with food.quality(.7):
            for i, (kind, h) in enumerate((('berry', .085), ('choco', .03), ('fruit', .085), ('mont', .03), ('cheese', .085))):
                x = -1.18 + i * .59
                z = stand(x, .02, .453, .165, h)
                with b.at(x, .02, z, face=180 + i * 17, name='蛋糕'):
                    if kind == 'cheese':
                        for q in range(6):
                            with b.at(0, 0, 0, face=q * 60):
                                with b.at(0, .080, 0):       # 尖朝里拼成一整只
                                    food.cakeslice(K, 'cheese', 1.40)
                    else:
                        food.wholecake(K, kind, .145, .098)
                nm = {'berry': ('草莓奶油蛋糕', 1680), 'choco': ('浓巧克力', 1580), 'fruit': ('水果花园', 1880), 'mont': ('栗子山', 1760), 'cheese': ('巴斯克芝士', 1520)}[kind]
                tag(K, 'cake_' + kind, w=.17, h=.074, x=x + .02, y=-.262, z=.454, rx=-24, col='#C8502E', name=nm[0], price=nm[1])
                if i < 4:
                    with b.at(x + .295, -.10, .453, face=180 + 80, name='蛋糕'):
                        food.cakeslice(K, ('matcha', 'berry', 'taro', 'choco')[i], 1.15)
            # 上层：切件、布丁、慕斯、马卡龙、蛋挞
            z = .841
            for i, kind in enumerate(('berry', 'matcha', 'choco', 'taro')):
                for q in range(2):
                    with b.at(-1.36 + i * .165, .14 - q * .16, z, face=180 + 78, name='蛋糕'):
                        food.cakeslice(K, kind, 1.22)
            for q in range(6):
                with b.at(-.66 + (q % 3) * .105, .17 - (q // 3) * .15, z, name='布丁'):
                    food.pudding(K, 1.32)
            for q in range(6):
                c, t = (('#F6BFCB', '#EE6A66'), ('#C5D79A', '#6F9068'), ('#FFE08A', '#F2A03C'))[q % 3]
                with b.at(-.27 + (q % 3) * .125, .17 - (q // 3) * .15, z, name='慕斯'):
                    food.mousse(K, c, t, 1.35)
            for q in range(4):
                with b.at(.15 + (q % 2) * .14, .15 - (q // 2) * .15, z, face=180 + 14, name='蛋糕'):
                    food.rollcake(K, ('#F2D49A', '#A6C274', '#8A5238', '#F6BFCB')[q], k=1.35)
            with b.at(.62, .07, z, name='马卡龙塔'):
                b.put(cyl(.135, .010, 16, .003), sw('#FFFDF6'))
                for lv, (m, rr) in enumerate(((7, .095), (5, .062), (3, .032), (1, 0))):
                    for q in range(m):
                        a = tau * q / m + lv * .4
                        with b.at(cos(a) * rr, sin(a) * rr, .005 + lv * .031):
                            food.macaron(K, ('#F6BFCB', '#C5D79A', '#FFE08A', '#C9B2E2', '#A9D4E8')[(q + lv) % 5], 1.3)
            b.put(slab(rrect(.56, .30, .03, 2), .010, .002), sw('#FFFDF6'), 1.13, .07, z)
            b.label = '蛋挞碟'
            for q in range(10):
                with b.at(.92 + (q % 5) * .105, .13 - (q // 5) * .12, z + .010):
                    food.tart(K, 1.35)
            b.label = '蛋糕柜'
        # 台面
        with b.at(-1.18, .12, 1.252, face=170, name='台面花瓶'):
            b.put(lathe([(.035, 0), (.05, .03), (.045, .09), (.026, .12), (.030, .14)], 12, crease=60), sw('#FFFDF6'))
            for i in range(5):
                leafcard(b, L_WHEAT, .30, .13, 0, 0, .10, yaw=i * 72, up=70, droop=.12, fold=0, sway=.7, nv=2)
        with b.at(.95, .10, 1.252, face=188, name='小黑板'):
            b.put(prism([(-.17, 0), (.17, 0), (.17, .22), (-.17, .22)], .016, .004, back=True), {'f': K.cell('cakeboard', 150, 98, cakeboard), '*': WO}, 0, 0, 0, rx=-13)
        r.col(W + .02, .66, 1.27)
        r.col(.42, .60, .9, -1.68, .02)
        # 靠墙的窄柜补缺口
        b.put(box(.36, .60, .905, .012, 'bk'), K.sg, -1.69, .02, 0)
        b.put(box(.38, .64, .032, .010, 'k'), WO, -1.69, .02, .904)
        with b.at(-1.69, .02, .935):
            pothos(K, 0, 0, 0, 5, .55, 4, '#FFFDF6', .085, 180, 160)
    r.spot('bakery_cakes', 'look', '蛋糕冷柜', -2.62, 4.45, 0)


def caseback(c):
    w, h = c.w, c.h
    c.vgrad(0, 0, w, h, '#DDEBCB', '#BFD8B0')
    for i in range(23):
        for j in range(6):
            c.ell(i * 10 + (5 if j % 2 else 0), j * 11 + 4, 1.5, None, '#F4FAE8')


def cakeboard(c):
    c.rect(0, 0, c.w, c.h, '#3E4A40')
    c.text(c.w / 2, 26, '整只要提前一天', 'kuaile', 17, '#FFFBEC')
    c.text(c.w / 2, 51, '现在订，明早拿', 'kuaile', 15, '#F6DE98')
    c.cup(c.w * .30, 78, 11, '#FFFBEC')
    c.heart(c.w * .52, 77, 8, '#F2A493')
    c.star(c.w * .72, 77, 8, '#F6DE98')


# ------------------------------------------------------------------ 收银和切片台

def cashier(K):
    b, r, sw, WO = K.b, K.r, K.sw, K.WO
    with b.at(0, 5.30, 0, name='收银台'):
        W = 2.10
        b.put(box(W - .04, .58, .08, 0, 'bt'), K.bw, 0, .02, 0)
        b.put(box(W, .60, .88, .010, 'bt', n=(4, 1, 2)), {'f': WO.but(grain='z'), '*': K.sg}, 0, .02, .08)
        n = 11
        for i in range(n):
            b.put(box(W / n - .012, .014, .80, .005, 'kb'), WO.but(grain='z'), -W / 2 + (i + .5) * W / n, -.287, .12)
        b.put(box(W + .02, .68, .045, .014, '', n=(5, 1, 1)), sw('#F8F1EA'), 0, 0, .96)
        with b.at(0, -.293, .28, name='店标'):
            b.put(cyl(.20, .022, 28, .006), K.sg, 0, 0, .22, rx=90)
            b.put(disc(.178, 28, 0).turn(rx=90), K.cell('emblem', 180, 180, emblem), 0, -.0242, .22)
        z = 1.005
        with b.at(.46, .04, z, face=0, name='收银机'):
            b.put(extr([(-.14, 0), (-.16, .05), (-.05, .16), (.05, .30), (.12, .30), (.14, 0)], .34, ['f0', 'key', 'scr', 'top', 'back']), {'key': K.cell('keys', 80, 44, keys), 'scr': K.sg, '*': K.sg})
            for s in (-1, 1):
                b.put(prism([(-.14, 0), (.14, 0), (.12, .30), (.05, .30), (-.05, .16), (-.16, .05)], .012, .002, back=True), K.sgd, s * .1765 + .006, 0, 0, rz=90)
            b.put(box(.27, .008, .17, .003), {'k': K.cell('tillback', 130, 82, tillback), '*': K.cr}, 0, .136, .035, rx=3.8)
            b.put(box(.05, .03, .06, 0, 'bt'), K.sgd, 0, .08, .28)
            tl = K.glow('till', 90, 44, lambda c: [c.rect(0, 0, 90, 44, '#23352E'), c.text(45, 24, '1,240', 'pixel', 24, '#B8F0A8')])
            b.put(box(.26, .03, .13, .008), {'f': tl, 'k': tl, '*': K.cr}, 0, .08, .33)
        with b.at(-.66, .06, z, face=186, name='礼盒堆'):
            for i, (w, c) in enumerate(((.26, HONEY), (.22, SAGE), (.17, TERRA))):
                b.put(box(w, w * .8, .09, .006, 'b'), {'t': K.GY if i == 0 else sw('#FFF7E4'), '*': sw(c)}, 0, 0, i * .092, rz=i * 9)
                b.put(box(w + .006, .022, .092, .002, 'b'), sw('#FFFDF6'), 0, 0, i * .092, rz=i * 9)
        with b.at(-.28, -.10, z, face=172, name='集点卡'):
            b.put(prism([(-.10, 0), (.10, 0), (.10, .15), (-.10, .15)], .010, .002, back=True), {'f': K.cell('points', 110, 84, points), '*': K.cr}, 0, 0, 0, rx=-14)
        with b.at(.10, -.12, z, name='收银碟'):
            b.put(slab(rrect(.22, .15, .03, 3), .012, .004), WO)
            for i in range(3):
                b.put(cyl(.012, .003, 10, 0), K.brass, -.04 + i * .035, .01 * (i % 2), .012)
        with b.at(.84, .02, z, name='棒棒糖罐'):
            b.put(lathe([(.05, 0), (.06, .02), (.055, .11), (.045, .13)], 12), K.GLS)
            for i in range(7):
                a = i * 2.4
                b.put(tube([(0, 0, .02), (cos(a) * .05, sin(a) * .05, .19)], .003, 4), K.cr)
                b.put(ball(.020, seg=8, rows=5), sw(('#F2A493', '#FFE08A', '#C5D79A', '#A9D4E8')[i % 4]), cos(a) * .054, sin(a) * .054, .205)
        r.col(W + .02, .68, 1.01)
    # 半高门
    with b.at(1.405, 5.36, 0, name='员工门'):
        b.put(box(.05, .06, .98, .008, 'b'), K.sgd, -.355, 0, 0)
        b.put(box(.05, .06, .98, .008, 'b'), K.sgd, .355, 0, 0)
        b.put(prism([(-.32, .22), (.32, .22), (.32, .86), (.20, .92), (0, .95), (-.20, .92), (-.32, .86)], .035, .006, back=True), K.sg, 0, -.018, 0)
        q = K.cell('staffdoor', 190, 166, staffdoor)
        b.put(box(.46, .046, .40, .008), {'f': q, 'k': q, '*': K.cr}, 0, 0, .34)
        for z_ in (.34, .74):
            b.put(cyl(.014, .07, 8, .003, bottom=True), K.brass, -.326, -.020, z_)
        b.put(box(.060, .016, .030, .004), K.brass, .322, -.024, .60)
        r.col(.76, .10, .98)


def tillback(c):
    w, h = c.w, c.h
    c.rect(0, 0, w, h, CREAM)
    c.rect(4, 4, w - 4, h - 4, None, 5, SAGE_D, 1.8)
    for s in (-1, 1):
        for i in range(2):
            c.wheat(w / 2 + s * 5, 40, 30, -90 + s * (22 + i * 26), '#E9BE62', '#C08A34')
    c.text(w / 2, 56, '麦田面包房', 'kuaile', 21, BROWN)
    c.text(w / 2, 71, '谢谢惠顾', 'kuaile', 10.5, SAGE_D)


def staffdoor(c):
    w, h = c.w, c.h
    c.rect(0, 0, w, h, CREAM)
    c.rect(6, 6, w - 6, h - 6, None, 8, SAGE_D, 2.4)
    for s in (-1, 1):
        for i in range(3):
            c.wheat(w / 2 + s * 6, 84, 58 - i * 6, -90 + s * (14 + i * 20), '#E9BE62', '#C08A34')
    c.text(w / 2, 109, '工作间', 'kuaile', 40, BROWN)
    c.text(w / 2, 140, '面粉多，小心滑', 'kuaile', 16, SAGE_D)


def emblem(c):
    m = c.w / 2
    c.rect(0, 0, c.w, c.h, CREAM)
    c.ell(m, m, m * .94, None, None, SAGE_D, 2.4)
    for s in (-1, 1):
        for i in range(3):
            c.wheat(m + s * 4, c.h * .60, 84 - i * 9, -90 + s * (16 + i * 24), '#E9BE62', '#C08A34')
    c.text(m, c.h * .70, '麦田', 'kuaile', 62, BROWN, st=4, sf=CREAM)


def keys(c):
    c.rect(0, 0, c.w, c.h, SAGE_D)
    for i in range(6):
        for j in range(3):
            c.rect(6 + i * 11.6, 5 + j * 12.4, 15 + i * 11.6, 14 + j * 12.4, ('#FFFBEC', '#F6DE98', '#E8806A')[2 if i == 5 else (1 if i == 4 else 0)], 2)


def points(c):
    c.rect(0, 0, c.w, c.h, '#FFF1CC')
    c.rect(4, 4, c.w - 4, c.h - 4, None, 3, HONEY, 1.6)
    c.text(c.w / 2, 19, '集十个送一个', 'kuaile', 14, BROWN)
    for i in range(10):
        x, y = 19 + (i % 5) * 18, 41 + (i // 5) * 19
        c.ell(x, y, 7, None, '#FFFFFF' if i > 5 else HONEY, '#C08A34', 1)
        if i <= 5:
            c.star(x, y, 4.5, '#FFFFFF')


def slicer(K):
    b, r, sw, WO = K.b, K.r, K.sw, K.WO
    with b.at(3.12, 5.32, 0, name='切片台'):
        W = 2.76
        b.put(box(W - .04, .56, .08, 0, 'bt'), K.bw, 0, .02, 0)
        b.put(box(W, .60, .80, .010, 'bt', n=(5, 1, 2)), K.sg, 0, .02, .08)
        for i in range(4):
            b.put(box(W / 4 - .08, .016, .62, .008, 'k'), K.sgd, -W / 2 + (i + .5) * W / 4, -.286, .17)
        b.put(box(W + .02, .66, .045, .014, '', n=(6, 1, 1)), WO, 0, 0, .88)
        z = .925
        with b.at(-.66, .06, z, name='切片机'):
            b.put(box(.46, .40, .10, .020, 'b'), K.st)
            b.put(box(.46, .10, .34, .020), K.st, 0, .15, .09)
            b.put(frame([(-.21, 0), (.21, 0), (.21, .24), (-.21, .24)], [(-.18, .03), (.18, .03), (.18, .21), (-.18, .21)], .03, .005), K.st, 0, -.06, .10)
            for i in range(13):
                b.put(box(.003, .012, .19, 0, 'kbt'), sw('#8E90A0'), -.168 + i * .028, -.05, .125)
            b.put(ball(.028, seg=8, rows=5), sw(TERRA), .20, -.12, .13)
            b.label = '面包'
            with b.at(0, .045, .102, face=270):
                food.loaf(K, 1.0)
        for i in range(4):
            with b.at(-.12 + i * .185, .04 + .02 * (i % 2), z, face=180 + 90 + (i * 5 - 6), name='面包'):
                food.loaf(K, 1.05)
        with b.at(.80, .10, z, name='吐司袋'):
            for i in range(3):
                with b.at(.0 + i * .17, 0, 0, face=180 + 90 + (i - 1) * 7):
                    loafbag(K, i)
        with b.at(.72, -.20, z, face=176, name='告示'):
            b.put(prism([(-.16, 0), (.16, 0), (.16, .17), (-.16, .17)], .012, .003, back=True), {'f': K.cell('slicecard', 130, 70, slicecard), '*': WO}, 0, 0, 0, rx=-14)
        tag(K, 'loaf', x=.10, y=-.28, z=z, rx=-18)
        r.col(W + .02, .66, .93)


def loafbag(K, i):
    """透明纸袋里的吐司，袋口扎蝴蝶结。"""
    b, sw = K.b, K.sw
    b.put(box(.22, .115, .12, .02, 'b'), K.cell('bagloaf', 110, 60, lambda c: [c.vgrad(0, 0, 110, 60, '#F6E0B0', '#E9BE80'), c.rect(0, 0, 110, 12, '#C9813E'), c.rect(30, 18, 80, 48, '#FFFBEC', 3), c.text(55, 33, '山形吐司', 'kuaile', 11, BROWN), [c.line([(q * 11, 0), (q * 11 - 6, 60)], al('#FFFFFF', .35), 1.4) for q in range(12)]]))
    c = ('#D9705A', '#97B585', '#F2B84B')[i]
    b.put(loft([[(x * .5, y * .5, .118) for x, y in rrect(.22, .115, .02, 2)], [(x * .16, y * .2, .158) for x, y in rrect(.22, .115, .02, 2)]], caps=(False, False)), sw('#FBF1D6'))
    b.put(loft([[(x * .16, y * .2, .158) for x, y in rrect(.22, .115, .02, 2)], [(x * .42, y * .34, .196) for x, y in rrect(.22, .115, .02, 2)]], caps=(False, True)), sw('#FBF1D6'))
    for s in (-1, 1):
        b.put(ball(.024, .010, .014, 7, 4), sw(c), s * .026, -.012, .160, ry=s * -18)


def slicecard(c):
    c.rect(0, 0, c.w, c.h, '#FFFBEC')
    c.text(c.w / 2, 21, '吐司可以切片', 'kuaile', 18, BROWN)
    for i, t in enumerate(('厚', '中', '薄')):
        c.rect(14 + i * 38, 38, 42 + i * 38, 60, (HONEY, '#F6DE98', '#FBEFC8')[i], 4, '#C08A34', 1)
        c.text(28 + i * 38, 49, t, 'kuaile', 15, BROWN)


# ------------------------------------------------------------------ 砖炉

def oven(K):
    b, r, sw, TR, WO = K.b, K.r, K.sw, K.TR, K.WO
    with b.at(0, D, 0, name='砖炉'):
        W, dd = 2.30, .62
        ar = [(x, z + .96) for x, z in archpoly(1.16, .62, 10)]
        nic = [(x, z + .14) for x, z in archpoly(.92, .50, 8)]
        body = [(-W / 2, 0), (W / 2, 0), (W / 2, 2.02), (-W / 2, 2.02)]
        b.put(prism(body, dd, .012, holes=[ar[::-1], nic[::-1]]), TR, 0, -dd, 0)
        # 炉膛：背板发光，里面三个面包的剪影
        b.put(prism(ar, .01, 0, side=False), K.glow('fire', 220, 118, fire), 0, -dd + .36, 0)
        b.put(prism(nic, .01, 0, side=False), sw('#5A3630').flat(.3), 0, -dd + .40, 0)
        # 石拱圈
        n = 13
        for i in range(n):
            a0, a1 = pi * i / n + .012, pi * (i + 1) / n - .012
            R0, R1 = .585, .745
            cz = .96 + .62 - .58
            P = [(cos(a0) * R0, cz + sin(a0) * R0), (cos(a0) * R1, cz + sin(a0) * R1), (cos(a1) * R1, cz + sin(a1) * R1), (cos(a1) * R0, cz + sin(a1) * R0)]
            b.put(prism(P, .05, .010), sw(('#F3E6D2', '#EADBC6', '#F8EEDD')[i % 3]), 0, -dd - .038, 0)
        b.put(box(1.64, .20, .07, .012, 'k'), sw('#F3E6D2'), 0, -dd - .06, .89)
        # 炉台上的面包和掉的面粉
        b.label = '面包'
        for x, k in ((-.30, 1.1), (.02, 1.18), (.33, 1.08)):
            with b.at(x, -dd + .10, .965):
                food.campagne(K, k)
        b.label = '砖炉'
        # 炉门敞开靠在一边
        with b.at(-.60, -dd - .02, .97, face=180 - 62):
            b.put(prism([(-.0, 0), (.44, 0), (.44, .30), (.36, .44), (.22, .52), (.08, .54), (0, .54)], .022, .005, back=True), K.ink, -.44, 0, 0)
            b.put(tube([(-.10, .002, .19), (-.10, -.03, .20), (-.10, -.03, .32), (-.10, .002, .33)], .010, 6, False), K.brass)
        # 柴火
        rg = random.Random(3)
        for i, (x, z, q) in enumerate(((-.30, .20, .062), (-.16, .205, .068), (-.02, .20, .060), (.13, .205, .066), (.28, .20, .062), (-.23, .315, .060), (-.08, .32, .064), (.07, .315, .058), (.21, .32, .062), (-.14, .425, .056), (.02, .43, .060), (.15, .42, .054))):
            b.put(cyl(q, .34, 9, .006), {'t': K.cell('log', 60, 60, logend), '*': sw(('#A8744A', '#96653E', '#B98556')[i % 3])}, x, -dd + .37, z, rx=90)
        # 收腰的炉罩和招牌
        P = [(-W / 2 + .05, 2.05), (W / 2 - .05, 2.05), (W / 2 - .36, 2.34), (W / 2 - .36, H), (-W / 2 + .36, H), (-W / 2 + .36, 2.34)]
        b.put(prism(P, dd - .12, .010), K.BR, 0, -dd + .12, 0)
        b.put(box(W + .12, dd + .10, .065, .014, 'k', n=(3, 1, 1)), WO, 0, -(dd + .10) / 2, 2.02)
        # 台沿：铜锅、罐子、麦束
        z = 2.085
        for x, q in ((-1.0, .085), (.98, .075)):
            with b.at(x, -.52, z, name='铜锅'):
                b.put(lathe([(q * .9, 0), (q, .012), (q, q * 1.2), (q * 1.06, q * 1.25), (q * .94, q * 1.2), (q * .9, .02), (0, .02)], 16, crease=50), sw('#D98A52', hi='#FFD9AE'))
                b.put(tube([(q, 0, q * .9), (q + .15, 0, q * 1.05)], [.010, .008], 6), K.ink)
        # 招牌
        with b.at(0, -dd - .02, 2.36, name='店招'):
            S = rrect(2.16, .62, .16, 5, 0, .31)
            b.put(prism(S, .06, .014), WO, 0, -.06, 0)
            b.put(prism(rrect(2.02, .48, .11, 5, 0, .31), .012, .004), sw(SAGE), 0, -.066, 0)
            fp = fontpath('kuaile')
            t = text3d('麦田面包房', fp[0], .315, .024, num=fp[1], steps=2, gap=.030)
            b.put(t, {'f': K.S.sw('#FFF6DA', k=.04), '*': sw('#E9C98C')}, 0, -.088, .225)
            b.put(prism(rrect(1.20, .104, .052, 5, 0, .144), .010, .002), {'f': K.cell('en', 276, 24, lambda c: [c.rect(0, 0, 276, 24, SAGE_D), c.text(138, 12.5, 'WHEATFIELD BAKERY', 'serifb', 15, '#FFF3CC', sp=2.4)]), '*': sw(SAGE_D)}, 0, -.0745, 0)
            for s in (-1, 1):
                b.put(tube([(s * .80, -.02, .60), (s * .80, .03, .945)], .008, 5, False), K.brass)
        # 长柄木铲
        with b.at(1.02, -dd - .05, .02, rx=-7, ry=4, name='木铲'):
            b.put(tube([(0, 0, 0), (0, 0, 1.45)], .014, 8), WO)
            b.put(slab(rrect(.26, .34, .06, 3), .014, .004, bottom=True).turn(rx=90), WO, 0, .007, 1.58)
        r.col(W + .06, dd + .06, 2.3, 0, -(dd + .06) / 2)


def fire(c):
    w, h = c.w, c.h
    c.vgrad(0, 0, w, h, '#7A2E1E', '#F08A34')
    with c.soft(12):
        c.ell(w / 2, h * .92, w * .46, h * .50, '#FFB64C')
        c.ell(w / 2, h * .98, w * .34, h * .36, '#FFE07A')
    rg = random.Random(4)
    for i in range(13):
        x = w * (.12 + .76 * i / 12)
        hh = h * (.28 + .34 * sin(pi * i / 12)) * rg.uniform(.8, 1.15)
        c.poly(c.curve([(x - 11, h), (x - 9, h - hh * .45), (x + rg.uniform(-3, 5), h - hh), (x + 9, h - hh * .4), (x + 11, h)], 6), ('#FF9A3C', '#FFC24E', '#F2742E')[i % 3])
    for i in range(8):
        x = w * (.18 + .64 * i / 7)
        hh = h * (.16 + .16 * sin(pi * i / 7))
        c.poly(c.curve([(x - 7, h), (x - 5, h - hh * .45), (x + 2, h - hh), (x + 6, h - hh * .4), (x + 7, h)], 6), '#FFF0B0')
    for i in range(16):
        c.ell(rg.uniform(20, w - 20), rg.uniform(8, h * .55), 1.5, None, '#FFD27A')


def logend(c):
    c.rect(0, 0, c.w, c.h, '#B98556')
    m = c.w / 2
    for i, q in enumerate((.92, .72, .52, .32, .14)):
        c.ell(m, m, m * q, None, ('#EBC592', '#DDB27A')[i % 2])
    c.line([(m, m), (m + 16, m - 11)], '#A8744A', 1.4)


# ------------------------------------------------------------------ 后厨：烤炉窗口和操作台

def kitchen(K):
    b, r, sw, WO, st = K.b, K.r, K.sw, K.WO, K.st
    x0, x1, z0, z1 = 1.62, 4.02, 1.06, 2.16
    cx, W, HH = (x0 + x1) / 2, x1 - x0, z1 - z0
    # 窗口后面的小景：暖墙、三层烤炉、面包车
    with b.loose(), b.at(cx, D, 0, name='烤炉间'):
        dp = 1.15
        b.put(card(W + 1.2, 2.2), K.glow('bkroom', 216, 132, bkroom), 0, dp, .5)
        for s in (-1, 1):
            b.put(card(dp, 2.2), K.glow('bkroom', 216, 132, None).part(0, 0, .32, 1), s * (W / 2 + .55), dp / 2, .5, rz=s * -90)
        b.put(floor(-W / 2 - .6, W / 2 + .6, 0, dp, 0, 4), sw('#D9A878'), 0, 0, .9)
        b.put(floor(-W / 2 - .6, W / 2 + .6, 0, dp, 0, 4, up=False), sw('#E9C79A'), 0, 0, 2.62)
        with b.at(-.38, .82, .62, name='层炉'):
            b.put(box(1.50, .60, 1.86, .02, 'bk'), st)
            for j in range(3):
                z = .42 + j * .48
                b.put(box(1.34, .02, .40, .008, 'k'), sw('#9A9CAC', hi='#E6E8F2'), 0, -.306, z)
                b.put(box(.86, .010, .23, .003, 'k'), K.glow('deck%d' % j, 150, 42, lambda c, k=j: deck(c, k)), -.14, -.320, z + .09)
                b.put(tube([(-.56, -.35, z + .355), (.28, -.35, z + .355)], .011, 6), K.brass)
                for q in range(2):
                    b.put(cyl(.030, .02, 10, .004), sw((TERRA, '#F2B84B')[q]), .46 + q * .10, -.316, z + .22, rx=90)
                b.put(box(.16, .006, .055, 0, 'k'), K.glow('temp%d' % j, 40, 14, lambda c, k=j: [c.rect(0, 0, 40, 14, '#3A1C14'), c.text(20, 7.6, ('220', '190', '180')[k], 'pixel', 11, '#FFB64C')]), .51, -.319, z + .30)
        with b.at(.86, .60, .62, name='面包车'):
            for sx in (-1, 1):
                for sy in (-1, 1):
                    b.put(box(.03, .03, 1.75, .003, 'bt'), st, sx * .30, sy * .24, 0)
            for j in range(6):
                b.put(box(.58, .50, .018, .003), st, 0, 0, .46 + j * .23)
                b.put(box(.54, .46, .05, .012, 'b'), {'t': K.cell('traybread', 100, 84, traybread), 'f': K.cell('traybread', 100, 84, traybread).part(0, 0, 1, .22), '*': sw('#D98E44')}, 0, 0, .478 + j * .23)
    # 窗套和窗台
    with b.at(cx, D, z0, name='烤炉窗口'):
        for s in (-1, 1):
            b.put(box(.10, .14, HH + .03, .010, 'bt'), K.sg, s * (W / 2 + .03), -.02, 0)
        b.put(box(W + .32, .16, .10, .012, ''), K.sg, 0, -.02, HH)
        b.put(box(W + .36, .40, .045, .012, ''), WO, 0, -.10, -.045)
        for i in (-1, 1):
            b.put(box(.045, .07, HH, .006, 'bt'), K.sg, i * W / 6, 0, 0)
        b.put(box(1.10, .012, .17, .003, 'k'), {'f': K.cell('ovensign', 230, 35, lambda c: [c.rect(0, 0, 230, 35, '#3E4A40'), c.text(115, 18, '烤箱在这里，烫！', 'kuaile', 22, '#F6DE98')]), '*': WO}, 0, -.105, HH - .035)
        # 晾架上刚出炉的
        for i in range(2):
            with b.at(-.78 + i * 1.56, -.13, .0, name='晾架'):
                b.put(box(.56, .24, .008, 0), st, 0, 0, .035)
                for sx in (-1, 1):
                    b.put(tube([(sx * .26, -.10, 0), (sx * .26, -.10, .035)], .005, 4, False), st)
                    b.put(tube([(sx * .26, .10, 0), (sx * .26, .10, .035)], .005, 4, False), st)
                b.label = '面包'
                for q in range(3):
                    with b.at(-.18 + q * .18, 0, .044, face=180 + (90 if i else 0) + q * 6):
                        (food.campagne if i else food.croissant)(K, .85 if i else .95)
            steam(K, -.78 + i * 1.56, -.13, .13, .34, .30, n=2)
    # 操作台
    with b.at(2.86, D, 0, name='操作台'):
        W2 = 3.20
        b.put(box(W2, .50, .08, 0, 'bkt'), K.bw, 0, -.27, 0)
        b.put(box(W2, .52, .74, .010, 'bkt', n=(6, 1, 1)), K.cr, 0, -.27, .08)
        for i in range(6):
            b.put(box(W2 / 6 - .05, .014, .60, .008, 'k'), K.sg, -W2 / 2 + (i + .5) * W2 / 6, -.537, .15)
            b.put(ball(.014, seg=7, rows=4), K.brass, -W2 / 2 + (i + .5) * W2 / 6 + (.2 if i % 2 == 0 else -.2), -.555, .60)
        b.put(box(W2 + .02, .58, .04, .012, 'k', n=(7, 1, 1)), WO, 0, -.29, .82)
        r.col(W2, .58, .86, 0, -.29)
        z = .86
        with b.at(-.95, -.30, z, name='揉面台'):
            b.put(box(.66, .42, .022, .006, 'b'), sw('#F8F1EA'))
            b.put(disc(.17, 16, .0236), sw('#FFFFFF').flat(.9), .05, -.02, 0)
            b.put(ball(.095, .085, .055, 12, 6, z0=-.3), sw('#FBEBC8'), .05, -.02, .036)
            for i in range(3):
                b.put(ball(.040, .038, .028, 9, 5, z0=-.3), sw('#FBEBC8'), -.20 + (i % 2) * .09, -.10 + i * .08, .032)
            b.put(tube([(-.05, .13, .046), (.23, .16, .046)], .024, 10), WO)
            for s in (0, 1):
                b.put(tube([[(-.05, .13, .046), (-.11, .124, .046)], [(.23, .16, .046), (.29, .166, .046)]][s], .010, 7), K.bw)
        with b.at(-.28, -.28, z, face=248, name='厨师机'):
            c = sw('#E8806A')
            b.put(slab(rrect(.20, .32, .06, 4), .035, .010), c)
            b.put(box(.10, .09, .24, .025, 'b'), c, 0, .10, .03)
            b.put(soft(.13, .36, .12, .05, 2, .01), c, 0, 0, .25)
            b.put(lathe([(.05, .035), (.085, .06), (.10, .15), (.103, .16), (.094, .155), (.08, .07)], 14, crease=50), st, 0, -.07, 0)
            b.put(cyl(.018, .08, 8, .003), st, 0, -.08, .18)
            b.put(cyl(.020, .014, 8, 0), st, .064, .06, .31, ry=90)   # 调速钮
        with b.at(.20, -.30, z, face=190, name='面粉袋'):
            flour(K, .26, .18, .32)
        for i, (n, c) in enumerate((('糖', '#FFFDF6'), ('盐', '#FFFDF6'), ('酵母', '#FFFDF6'))):
            jar(K, .52 + i * .15, -.22, z, sw(c), .17, .058, '#B98552', label=K.cell('kjar%d' % i, 60, 40, lambda c_, t=n: [c_.rect(0, 0, 60, 40, SAGE), c_.text(30, 21, t, 'kuaile', 21, '#FFFBEC')]))
        with b.at(1.20, -.28, z, name='秤'):
            b.put(box(.24, .22, .06, .015, 'b'), K.sg)
            b.put(box(.10, .004, .035, 0, 'k'), K.glow('scale', 40, 14, lambda c: [c.rect(0, 0, 40, 14, '#23352E'), c.text(20, 7.6, '250g', 'pixel', 9, '#B8F0A8')]), 0, -.112, .013)
            b.put(cyl(.10, .010, 16, .003), st, 0, 0, .062)
    backwall(K)
    # 左后角：醒发架
    with b.at(-3.72, 6.62, 0, face=180, name='醒发架'):
        for sx in (-1, 1):
            for sy in (-1, 1):
                b.put(box(.035, .035, 1.95, .004, 'b'), st, sx * .34, sy * .24, 0)
        for j in range(7):
            z = .22 + j * .26
            b.put(box(.66, .50, .016, .003), st, 0, 0, z)
            if j % 3 != 1:
                b.put(box(.60, .46, .045, .012, 'b'), {'t': K.cell('dough', 100, 84, dough), 'f': K.cell('dough', 100, 84, dough).part(0, 0, 1, .2), '*': sw('#F3DDB0')}, 0, 0, z + .016)
            else:
                b.put(box(.60, .46, .05, .012, 'b'), {'t': K.cell('traybread', 100, 84, traybread), 'f': K.cell('traybread', 100, 84, traybread).part(0, 0, 1, .22), '*': sw('#D98E44')}, 0, 0, z + .016)
        b.put(box(.74, .56, .03, .006), st, 0, 0, 1.95)
        r.col(.74, .56, 1.98)


def backwall(K):
    """蛋糕柜背后的白砖墙：两层搁板、铜模具、麦穗圈。"""
    b, r, sw, WO = K.b, K.r, K.sw, K.WO
    with b.at(-2.30, D, 1.28, name='搁板'):
        for j, z in enumerate((0, .46)):
            b.put(box(1.70, .24, .032, .008, 'k', n=(3, 1, 1)), WO, 0, -.12, z)
            for s in (-1, 1):
                b.put(prism([(0, 0), (.18, 0), (.18, .02), (.02, .13), (0, .13)], .018, 0, back=True).turn(rz=-90), K.sgd, s * .62, 0, z, k=(1, 1, -1))
        fl = ('面粉', '砂糖', '可可', '核桃', '燕麦')
        for i in range(5):
            jar(K, -.68 + i * .20, -.12, .032, sw(('#FFFDF6', '#F6E3C8', '#8A5A40', '#C9935C', '#EBD3A2')[i]), .22, .075, '#B98552', seg=11, label=K.cell('bjar%d' % i, 70, 48, lambda c, q=i: [c.rect(0, 0, 70, 48, '#FFFBEC'), c.rect(3, 3, 67, 45, None, 2, SAGE_D, 1.6), c.text(35, 25, fl[q], 'kuaile', 23, BROWN)]))
        for i in range(3):
            with b.at(.46 + i * .15, -.12, .032, name='铜模具'):
                b.put(lathe([(.030, 0), (.055, .05), (.058, .075), (.048, .06), (.022, .01)], 10, crease=40), sw('#D98A52', hi='#FFD9AE'), z=i % 2 * .0)
        for i in range(4):
            with b.at(-.66 + i * .23, -.12, .492, face=180 + i * 9, name='点心盒'):
                biscuit(K, i)
        with b.at(.50, -.13, .492, name='麦子插瓶'):
            wheatjug(K, .72, 7, '#F2D49A')
    with b.at(-3.86, D + .014, 2.42, name='麦穗圈'):
        g = tube([(cos(tau * i / 20) * .24, -.045, sin(tau * i / 20) * .24) for i in range(20)], .030, 6, closed=True, up=(0, 1, 0))
        for n, cs in enumerate(g.c):                  # 一圈铺四段稻草，不拉长
            lo = math.floor(min(q[1] for q in cs) * 4 + 1e-6)
            g.c[n] = [(q[0], q[1] * 4 - lo, *q[2:]) for q in cs]
        b.put(g, K.cell('straw', 160, 80, straw).part(0, 0, .5, 1))
        for i in range(14):
            a = 360 * i / 14
            with b.at(cos(math.radians(a)) * .24, -.055, sin(math.radians(a)) * .24, ry=-a):
                b.put(card(.12, .27, two=True), L_WHEAT, 0, -.012, -.04, ry=-24, rx=6)
        for s in (-1, 1):
            b.put(ball(.055, .016, .028, 8, 5), sw('#E8806A'), s * .05, -.085, -.25, ry=s * 24)


def bkroom(c):
    """烤炉间的暖色小方砖，越往下炉火映得越暖。"""
    w, h = c.w, c.h
    c.vgrad(0, 0, w, h, '#FFEFCB', '#F4C486')
    p = 12
    for j in range(int(h // p)):
        for i in range(int(w // p) + 1):
            t = j * p / h
            c.panel(i * p + .7, j * p + .7, (i + 1) * p - .7, (j + 1) * p - .7, mix(mix('#FFF6DE', '#FBD79C', t), '#FFFFFF' if (i * 7 + j * 5) % 4 else '#F0B874', .22), 1.6)


def deck(c, k):
    w, h = c.w, c.h
    c.vgrad(0, 0, w, h, '#C8602C', '#FFB650')
    with c.soft(5):
        c.rect(0, h * .72, w, h, '#FFE28C')
    for i in range(6):
        x = w * (i + .5) / 6
        if k == 0:
            c.ell(x, h * .70, 10, 9, '#A85A26')
            c.ell(x, h * .64, 8, 5, '#D98E44')
        elif k == 1:
            c.rect(x - 11, h * .42, x + 11, h * .84, '#B5682E', 5)
            c.rect(x - 8, h * .46, x + 8, h * .60, '#E0994E', 4)
        else:
            c.ell(x, h * .70, 11, 6, '#B5682E')
            c.arc(x, h * .72, 8, 6, 190, 350, '#F2C070', 2)
    c.line([(0, h * .86), (w, h * .86)], '#5A2A1C', 2.4)
    c.poly([(8, 0), (30, 0), (10, h), (-12, h)], al('#FFFFFF', .22))


def traybread(c):
    c.rect(0, 0, c.w, c.h, '#8A8C9C')
    for i in range(5):
        for j in range(4):
            x, y = 10 + i * 20, 11 + j * 21
            c.ell(x, y, 8.6, 8, '#C97F38')
            c.ell(x, y - 1, 6.4, 5.4, '#EDB565')


def dough(c):
    c.rect(0, 0, c.w, c.h, '#A9ABB8')
    for i in range(5):
        for j in range(4):
            x, y = 10 + i * 20, 11 + j * 21
            c.ell(x, y, 8.4, 7.8, '#E9D2A2')
            c.ell(x, y - 1, 6.8, 6, '#FBEBC8')


# ------------------------------------------------------------------ 右墙：托盘夹子、果酱架、黑板

def right_wall(K):
    b, r, sw, WO = K.b, K.r, K.sw, K.WO
    with b.at(X1, 1.86, 0, face=270, name='托盘台'):
        W = 1.10
        b.put(box(W, .44, .74, .012, 'bk'), K.sg, 0, -.23, .06)
        b.put(box(W - .06, .40, .06, 0, 'bkt'), K.bw, 0, -.22, 0)
        for s in (-1, 1):
            b.put(box(W / 2 - .08, .016, .56, .008, 'k'), K.sgd, s * W / 4, -.457, .15)
            b.put(ball(.014, seg=7, rows=4), K.brass, s * .05, -.475, .50)
        b.put(box(W + .04, .50, .040, .012, 'k', n=(3, 1, 1)), WO, 0, -.25, .80)
        z = .84
        for q, x in enumerate((-.29, .20)):
            for i in range((6, 4)[q]):
                with b.at(x, -.26, z + i * .021, face=180 + (i % 3 - 1) * 1.6):
                    if i < (5, 3)[q]:
                        b.put(box(.42, .31, .0205, 0, 'b'), sw('#B9824A'))
                        continue
                    b.put(slab(rrect(.42, .31, .05, 2), .012, .003), {'t': WO, '*': sw('#B9824A')})
                    if i == (5, 3)[q]:
                        b.put(frame([(x_, y_) for x_, y_ in rrect(.42, .31, .05, 2)], [(x_, y_) for x_, y_ in rrect(.385, .275, .035, 2)], .014, .003).turn(rx=-90), WO, 0, 0, .024)
                        b.put(box(.33, .22, .002, 0, 'b'), {'t': K.PA, '*': K.cr}, 0, 0, .012)
        # 夹子架
        b.put(box(W - .1, .025, .10, .006, 'k'), WO, 0, -.013, 1.36)
        for i in range(7):
            x = -.42 + i * .14
            b.put(tube([(x, -.02, 1.39), (x, -.06, 1.40)], .006, 5), K.brass)
            tongs(K, x, -.055, 1.40, i)
        b.put(box(.72, .012, .26, .003, 'k'), {'f': K.cell('traysign', 230, 83, traysign), '*': WO}, 0, -.006, 1.56)
        r.col(W + .04, .50, .90, 0, -.25)
        r.spot('bakery_tray', 'item', '托盘和夹子', 0, -.98, 0)
    # 果酱架
    with b.bright(.55), b.at(X1, 3.66, 0, face=270, name='果酱架'):
        W = 1.96
        for s in (-1, 0, 1):
            P = [(0, 0), (0, 1.72), (-.26, 1.72), (-.38, .02), (-.38, 0)]
            b.put(prism(P, .04, .005, back=True), WO.but(grain='z'), s * (W / 2 - .02) + .02, 0, 0, rz=90)
        b.put(box(W - .04, .012, 1.66, 0, 'kb', n=(2, 1, 2)), sw('#F9E2B4').flat(.8), 0, -.026, .04)   # 盖住后面凸出来的墙裙
        cols = ['#D9483B', '#F2A03C', '#8C4A7C', '#F2C84B', '#C8385A', '#7FA04E']
        nm = ['草莓酱', '橘子酱', '蓝莓酱', '蜂蜜', '树莓酱', '抹茶酱']
        for j, (z, dep) in enumerate(((.10, .36), (.50, .34), (.912, .31), (1.30, .28))):
            b.put(box(W - .04, dep, .024, .005, 'k', n=(4, 1, 1)), WO, 0, -dep / 2, z)
            for s in (-1, 1):
                cx = s * W / 4
                if j in (1, 2):
                    for i in range(6):
                        k = (i // 2 + j * 2 + (s > 0) * 3) % 6
                        jar(K, cx - .33 + i * .132, -dep / 2 - .02, z + .024, sw(cols[k], hi='#FFE3D0'), .135, .050, '#FFF6E0' if k % 2 else '#E8806A', seg=7, knob=False, label=K.cell('jam%d' % k, 66, 38, lambda c, q=k: [c.rect(0, 0, 66, 38, '#FFFBEC'), c.text(33, 20, nm[q], 'kuaile', 16, BROWN)]))
                elif j == 3:
                    for i in range(3):
                        with b.at(cx - .27 + i * .27, -dep / 2, z + .024, face=180 + (i - 1) * 5):
                            biscuit(K, (i + (s > 0) * 2) % 4)
                else:
                    basket(K, .20, .13, .17, (K.WV, K.WV2)[s > 0], cx - .2, -.19, z + .024, rim=K.bw, inside=K.GY, seg=12)
                    with b.at(cx + .22, -.19, z + .024, face=180 + 8 * s):
                        flour(K, .27, .20, .29)
        r.col(W + .02, .38, 1.74, 0, -.19)
        r.spot('bakery_jam', 'item', '果酱架', 0, -.98, 0)
    # 出炉时间黑板
    with b.at(X1, 3.66, 1.92, face=270, name='出炉黑板'):
        pic(K, K.cell('bakeboard', 420, 190, bakeboard), 1.66, .75, WO, f=.045, d=.035)
    r.spot('bakery_times', 'board', '出炉时间表', 2.75, 4.55, 60)


def tongs(K, x, y, z, i):
    b = K.b
    c = (K.st, K.brass)[i % 3 == 1]
    for s in (-1, 1):
        P = [(-.007, 0), (.007, 0), (.009, .10), (.006, .20), (-.006, .20), (-.009, .10)]
        b.put(prism([(p + s * .004, q) for p, q in P], .005, 0, back=True), c, x, y + s * .006, z - .20, ry=s * 3)
        b.put(prism([(cos(a) * .016 + s * .012, sin(a) * .026 - .012) for a in [tau * t / 7 for t in range(7)]], .0074, 0, back=True), c, x, y + s * .006 - .0012, z - .20)


def traysign(c):
    c.rect(0, 0, c.w, c.h, SAGE)
    c.rect(4, 4, c.w - 4, c.h - 4, None, 4, '#FFF7E4', 1.8)
    c.text(c.w / 2, 30, '先拿托盘和夹子', 'kuaile', 26, '#FFFBEC')
    c.text(c.w / 2, 60, '喜欢哪个夹哪个', 'kuaile', 19, '#FFF0B8')


def biscuit(K, k):
    """曲奇铁盒：圆的方的。"""
    b, sw = K.b, K.sw
    c = ('#E8806A', '#97B585', '#F2B84B', '#8FB4CC')[k]
    lab = K.cell('tin%d' % k, 120, 54, lambda c_: [c_.vgrad(0, 0, 120, 54, tone(c, .05), c), c_.rect(26, 9, 94, 45, '#FFFBEC', 8), c_.text(60, 28, ('黄油曲奇', '手指饼干', '杏仁脆', '牛轧糖')[k], 'kuaile', 16, BROWN)])
    if k % 2:
        b.put(box(.22, .16, .15, .010, 'b'), {'f': lab, '*': sw(c)})
        b.put(box(.23, .17, .035, .008, 'b'), sw(tone(c, -.08)), 0, 0, .145)
    else:
        b.put(lathe([(.10, 0), (.10, .13)], 13), sw(c))
        b.put(lathe([(.1025, .02), (.1025, .118)], 6, a0=-69, a1=69), lab)
        b.put(cyl(.106, .035, 13, .008), sw(tone(c, -.08)), 0, 0, .125)


def bakeboard(c):
    w, h = c.w, c.h
    c.rect(0, 0, w, h, '#46534A')
    c.mottle(6, .10, 14, (20, 70), '#7A8A7C', '#2C362F')
    c.text(w / 2, 27, '出 炉 时 间', 'kuaile', 32, '#F6DE98')
    for s in (-1, 1):
        for q in range(3):
            c.wheat(w / 2 + s * (112 + q * 13), 42, 32, -90 + s * (12 + q * 10), '#F6DE98', '#D9B45C')
    c.line([(26, 48), (w - 26, 48)], '#FFFBEC', 1.6)
    it = [('07:00', '可颂、法棍', '#FFFBEC'), ('09:30', '菠萝包、红豆包', '#FFFBEC'), ('11:00', '咖喱面包（会排队）', '#F2A493'), ('14:30', '山形吐司', '#FFFBEC'), ('17:00', '肉桂卷', '#FFFBEC'), ('19:30', '全场八折，先到先得', '#F6DE98')]
    for i, (t, n, col) in enumerate(it):
        x, y = 30 + (i // 3) * 196, 71 + (i % 3) * 32
        c.text(x, y, t, 'sansb', 17, '#A9D4A0', 'lm')
        c.text(x + 56, y, n, 'kuaile', 17 if len(n) < 9 else 15, col, 'lm')
    c.text(w - 26, h - 12, '老板娘手写', 'kuaile', 11, '#C9D3C4', 'rm')


# ------------------------------------------------------------------ 窗边：两张小桌和橱窗

def chair(K, x, y, yaw, sid, name, col):
    """农舍椅：圆角坐面、梯形靠背、格子坐垫。"""
    b, r, sw, WO = K.b, K.r, K.sw, K.WO
    with b.at(x, y, 0, face=yaw, name='椅子'):
        P = [(-.18, .17), (-.20, -.19), (.20, -.19), (.18, .17)]
        b.put(slab([(p[0], p[1]) for p in rrect(.40, .38, .06, 3)], .028, .008, bottom=True), WO, 0, 0, .415)
        b.put(soft(.35, .33, .035, .016, 2, .006), {'t': col, '*': sw('#F2C56E' if col is K.GY else SAGE)}, 0, -.005, .438)
        for sx in (-1, 1):
            b.put(tube([(sx * .155, -.15, .42), (sx * .18, -.18, 0)], [.018, .013], 7), WO.but(grain='z'))
            b.put(tube([(sx * .175, .215, 0), (sx * .160, .155, .42), (sx * .165, .185, .70), (sx * .160, .225, .90)], [.013, .018, .016, .013], 7), WO.but(grain='z'))
            b.put(tube([(sx * .168, -.165, .20), (sx * .168, .185, .20)], .009, 5, False), WO)
        for z, h in ((.56, .05), (.68, .05), (.81, .075)):
            yy = lerp(.166, .212, (z - .5) / .35)
            b.put(sheet(lambda u, v: ((u - .5) * .315, .014 * (1 - (2 * u - 1) ** 2) * 1.6, v * h), 5, 1, two=True), WO, 0, yy, z, rx=-9)
        r.col(.40, .38, .44)
        r.col(.40, .06, .92, 0, .20)
        r.spot(sid, 'sit', name, 0, 0, 180, .475)


def front(K):
    b, r, sw, WO = K.b, K.r, K.sw, K.WO
    # 左窗下的长凳和两张小圆桌
    with b.at(-2.80, .1, 0, face=0, name='窗边长凳'):
        W = 2.62
        b.put(box(W, .40, .06, 0, 'bkt'), K.bw, 0, -.20, 0)
        b.put(box(W, .42, .34, .010, 'bk', n=(4, 1, 1)), K.cr, 0, -.21, .06)
        for i in range(4):
            b.put(box(W / 4 - .08, .014, .24, .008, 'k'), K.sg, -W / 2 + (i + .5) * W / 4, -.427, .11)
        b.put(box(W + .02, .46, .035, .010, 'k', n=(5, 1, 1)), WO, 0, -.23, .40)
        for i in range(3):
            b.put(soft(W / 3 - .03, .40, .055, .024, 2, .008), {'t': (K.GY, K.GG, K.GY)[i], '*': sw(('#F2C56E', SAGE, '#F2C56E')[i])}, -W / 3 + i * W / 3, -.235, .435)
        r.col(W, .46, .47, 0, -.23)
        for i, (x, c, a) in enumerate(((1.02, '#E8806A', 10), (-.10, HONEY, -8), (-1.08, SAGE, 14))):
            with b.at(x, -.10, .50, face=180 + a, rx=-14):
                g = soft(.34, .34, .11, .05, 2, .02, plan=.05)
                b.put(g, {'t': K.cell('cush%d' % i, 100, 100, lambda c_, k=i: cushion(c_, k)), '*': sw(c)}, 0, .02, .16, rx=90)
                b.put(slab(rrect(.325, .325, .05, 2), .004), sw(c), 0, .018, .16, rx=-90)
        for i, x in enumerate((.72, -.72)):
            r.spot(f'bakery_seat_{i + 1}a', 'sit', '窗边长凳', x, -.30, 180, .49)
    for i, x in enumerate((-3.52, -2.08)):
        with b.at(x, .98, 0, name='小圆桌'):
            b.put(slab([(cos(tau * q / 20) * .31, sin(tau * q / 20) * .31) for q in range(20)], .028, .009, bottom=True), WO, 0, 0, .70)
            b.put(lathe([(.19, 0), (.20, .014), (.06, .04), (.028, .07), (.034, .30), (.024, .40), (.030, .62), (.09, .70)], 14, crease=50), K.sgd)
            r.col(.56, .56, .73)
            z = .728
            b.put(slab([(cos(tau * q / 14) * .13, sin(tau * q / 14) * .13) for q in range(14)], .003), (K.GG, K.GY)[i], .02, .02, z)
            with b.at(.02, .02, z + .003):
                b.put(cyl(.095, .008, 18, .003), sw('#FFFDF6'))
                b.label = '面包'
                with b.at(0, 0, .008, face=200):
                    (food.croissant if i == 0 else food.creambun)(K, .95)
            cup(K, -.17, -.09, z, '#FFFDF6', .040, .062, saucer='#FFFDF6', drink=sw('#8A5238').flat(.7), seg=8)
            cup(K, .17, .15, z, SAGE, .040, .062, saucer='#FFFDF6', drink=sw('#E9C79A').flat(.7), hang=160, seg=8)
            with b.at(-.10, .17, z, name='桌花'):
                b.put(lathe([(.020, 0), (.028, .02), (.022, .06), (.016, .075)], 9, crease=60), sw('#FFFDF6'))
                for q in range(3):
                    leafcard(b, L_WHEAT, .17, .075, 0, 0, .05, yaw=q * 120, up=72, droop=.1, fold=0, sway=.6, nv=1)
        chair(K, x, 1.56, 180, f'bakery_seat_{i + 1}b', '窗边小椅', (K.GG, K.GY)[i])
    # 右窗橱窗：阶梯台上摆给街上看的面包
    with b.at(2.80, .1, 0, face=0, name='橱窗台'):
        W = 2.62
        b.put(box(W, .56, .06, 0, 'bkt'), K.bw, 0, -.28, 0)
        b.put(box(W, .58, .56, .010, 'bk', n=(4, 1, 1)), K.cr, 0, -.29, .06)
        for i in range(4):
            b.put(box(W / 4 - .08, .014, .44, .008, 'k'), K.sg, -W / 2 + (i + .5) * W / 4, -.587, .12)
        b.put(box(W + .02, .62, .035, .010, 'k', n=(5, 1, 1)), WO, 0, -.31, .62)
        r.col(W, .62, .90, 0, -.31)
        z = .655
        b.put(box(1.2, .24, .16, .008, 'b'), WO, -.55, -.16, z)
        for i, (x, zz, k, f) in enumerate(((-.92, z + .16, 'melon', 0), (-.36, z + .16, 'anpan', 1), (-1.02, z, 'croissant', 1))):
            yy = -.16 if i < 2 else -.44
            basket(K, .20, .12, .09, (K.WV, K.WV2)[f], x, yy, zz, rim=K.bw, inside=(K.GY, K.GG)[f], seg=12)
            b.label = '面包'
            for q in range(3):
                with b.at(x - .12 + q * .12, yy + (.02 if q % 2 else -.02), zz + .035, face=180 + q * 25):
                    food.BREADS[k][0](K, 1.05)
            b.label = '橱窗台'
        with b.at(-.52, -.44, z, name='木板'):
            b.put(slab(rrect(.46, .24, .05, 3), .018, .005), WO)
            b.label = '面包'
            for q in range(2):
                with b.at(-.11 + q * .22, 0, .018, face=180 + 90 - 8 + q * 14):
                    food.loaf(K, 1.0)
        # 大麦束和小熊面包师
        with b.at(.72, -.28, z, name='麦束'):
            sheaf(K)
        with b.at(.16, -.36, z, face=14 + 180, name='面包熊'):
            bearbaker(K)
        r.spot('bakery_window', 'look', '橱窗', 0, -1.18, 0)
    mat_rug(K, K.cell('mat', 190, 118, doormat), 1.3, .80, 0, .74, 0, .014, 180, SAGE_D)
    plant(K, 'olive', 1.30, .42, 0, .92, '#FFF6E0', 4, potr=.16, poth=.30, band=SAGE)
    r.col(.34, .34, .9, 1.30, .42)
    # 左墙窗边空处：小画
    with b.at(X0, 1.02, 1.42, face=90, name='画'):
        pic(K, K.cell('fieldpic', 150, 190, fieldpic), .62, .785, WO, f=.03)


def sheaf(K):
    """一大把麦束，腰上扎丝带。"""
    b, sw = K.b, K.sw
    P = [(.12, 0), (.085, .10), (.055, .22), (.060, .27), (.10, .38)]
    b.put(lathe(P, 14, crease=80), K.cell('straw', 160, 80, straw))
    b.put(lathe([(.060, .205), (.066, .22), (.066, .262), (.062, .275)], 14, crease=60), sw('#E8806A'))
    for s in (-1, 1):
        b.put(ball(.055, .016, .028, 8, 5), sw('#E8806A'), s * .052, -.066, .245, ry=s * -20)
    for i in range(15):
        a = i * 137.5
        leafcard(b, L_WHEAT, .46, .20, sin(math.radians(a)) * .03, -cos(math.radians(a)) * .03, .30, yaw=a, up=lerp(86, 50, i / 14), droop=.14, fold=0, sway=.8, nv=2)


def straw(c):
    c.rect(0, 0, c.w, c.h, '#E3B658')
    rg = random.Random(2)
    for i in range(60):
        x = rg.uniform(0, c.w)
        c.line([(x, 0), (x + rg.uniform(-5, 5), c.h)], rg.choice(['#F2CD78', '#C99A48', '#D9AC50', '#F6DA94']), 1.8)


def bearbaker(K):
    """戴厨师帽的小熊玩偶。"""
    b, sw = K.b, K.sw
    fur = '#D9A066'

    def face(c):
        c.vgrad(0, 0, c.w, c.h, tone(fur, .04), tone(fur, -.03))
        m = c.w / 2
        c.ell(m, c.h * .66, 15, 11, '#FBE6C4')
        for q in (-1, 1):
            c.ell(m + q * 16, c.h * .48, 3.4, 4.6, INK)
            c.ell(m + q * 25, c.h * .64, 5, 3.4, '#FF9C8A')
        c.ell(m, c.h * .59, 4.4, 3.2, INK)
        c.arc(m, c.h * .66, 5, 5, 20, 160, INK, 1.8)
    b.put(ball(.105, .09, .115, 11, 5), sw('#FFFDF6'), 0, 0, .105)
    b.put(ball(.115, .10, .10, 13, 7), K.cell('bearface', 170, 90, face), 0, -.008, .285)
    for s in (-1, 1):
        b.put(ball(.040, .026, .040, 7, 4), sw(tone(fur, -.05)), s * .085, .01, .365)
        b.put(ball(.040, .055, .036, 7, 3), sw(tone(fur, -.05)), s * .062, -.085, .036)
        b.put(ball(.034, .034, .058, 7, 4), sw(fur), s * .108, -.035, .150, ry=s * -34, rx=24)
    b.put(box(.10, .012, .09, .004), K.sg, 0, -.090, .06, rx=-8)
    b.put(lathe([(.070, .355), (.072, .405), (.098, .435), (.092, .475), (.05, .492), (0, .494)], 12, crease=75), sw('#FFFDF6'))
    with b.at(0, -.098, .100, face=180):
        food.croissant(K, .62)


def cushion(c, k):
    c.rect(0, 0, c.w, c.h, ('#E8806A', HONEY, SAGE)[k])
    if k == 0:
        for i in range(5):
            c.ell(22 + (i % 3) * 28, 28 + (i // 3) * 44, 9, None, '#FFF3CC')
    elif k == 1:
        for i in range(3):
            c.wheat(32 + i * 18, 84, 64, -96 + i * 6, '#FFF6DC', '#E0A030')
    else:
        for i in range(6):
            c.line([(0, 8 + i * 17), (c.w, 8 + i * 17)], '#FFF7E4', 4)


def doormat(c):
    c.rect(0, 0, c.w, c.h, '#C99A5C')
    c.mottle(3, .10, 30, (4, 16), '#E3BC82', '#A87840')
    c.rect(7, 7, c.w - 7, c.h - 7, None, 4, '#7A5230', 2.6)
    c.text(c.w / 2, c.h * .42, '你好呀', 'kuaile', 42, '#6B4428')
    c.text(c.w / 2, c.h * .76, '面包刚出炉', 'kuaile', 19, '#6B4428')


def fieldpic(c):
    """麦田小画。"""
    w, h = c.w, c.h
    c.vgrad(0, 0, w, h * .6, '#A9DCEB', '#FFF1C8')
    c.ell(w * .74, h * .22, 17, None, '#FFF9E0')
    c.ell(w * .22, h * .60, 60, 26, '#9CC08A')
    c.ell(w * .82, h * .62, 70, 24, '#86AE78')
    c.vgrad(0, h * .62, w, h, '#F6D070', '#D99C3C')
    for i in range(26):
        c.wheat(4 + i * 6, h + 6, 60 + (i * 17) % 28, -90 + ((i * 7) % 11 - 5) * 2, ('#F2C458', '#FBDC88', '#E3AC40')[i % 3], '#C08A34')
    c.rect(w * .30, h * .44, w * .50, h * .60, '#FFF7E4')
    c.poly([(w * .26, h * .45), (w * .40, h * .34), (w * .54, h * .45)], TERRA)
    c.rect(w * .37, h * .51, w * .43, h * .60, BROWN)


# ------------------------------------------------------------------ 天花

def above(K):
    b, r, sw, WO = K.b, K.r, K.sw, K.WO
    with b.into('Ceiling'):
        b.put(floor(X0, X1, .1, D, H, .6, up=False), Tile('M_Bakery_Plaster', 2.4, world=True, jit=False))
        for y in (1.55, 3.36, 5.15):
            b.put(box(X1 - X0, .16, .17, .014, 'tlr', n=(9, 1, 1)), WO, 0, y, H - .17)
        for p, q in (((X0, .1), (X0, D)), ((X0, D), (X1, D)), ((X1, D), (X1, .1)), ((X1, .1), (X0, .1))):
            trim(b, p, q, H - .10, .07, .10, K.sg, .014, 'kt')
        shade = K.S.cell('rattan', 220, 90, rattan).on('M_Bakery_Lamp')
        for x, y, z, k in ((-.98, 3.36, 2.10, 1.25), (.98, 3.36, 2.10, 1.25), (-3.3, 5.15, 2.16, 1.0), (-1.75, 5.15, 2.16, 1.0), (1.75, 5.15, 2.16, 1.0), (3.3, 5.15, 2.16, 1.0), (-2.80, 1.55, 1.98, 1.1), (3.4, 2.7, 2.2, 1.1)):
            with b.at(x, y, z, k=k, name='藤灯'):
                b.put(lathe([(.17, 0), (.215, .05), (.205, .13), (.13, .21), (.05, .245)], 13, crease=80), shade)
                b.put(lathe([(.045, .235), (.195, .128), (.204, .05), (.162, .004)], 13, crease=80), K.S.sw('#FFE2A6', k=.04, mat='M_Bakery_Lamp'))
                b.put(lathe([(.160, .005), (.166, -.004), (.176, .006)], 13), K.bw)
                b.put(ball(.042, seg=6, rows=4), K.BULB, 0, 0, .11)
                b.put(cyl(.05, .03, 10, .006, bottom=True), K.bw, 0, 0, .24)
                b.put(tube([(0, 0, .26), (0, 0, (H - z) / k)], .006, 5, False), K.bw)
        # 梁上倒挂的干花麦束
        for i, x in enumerate((-3.6, -2.2, 1.7, 2.7, 3.9)):
            with b.at(x, 3.36, H - .168, rx=180, k=.9, name='干麦束'):
                b.put(lathe([(.020, 0), (.030, .10), (.022, .17)], 8), K.cell('straw', 160, 80, straw))
                b.put(cyl(.027, .025, 8, .003), sw(('#E8806A', SAGE_D)[i % 2]), 0, 0, .10)
                for q in range(5):
                    leafcard(b, L_WHEAT, .34, .16, 0, 0, .14, yaw=q * 72, up=74, droop=.1, fold=0, sway=.5, nv=1)
        # 三角彩旗
        for p0, p1 in (((-4.4, 1.55, 3.05), (-1.0, 1.55, 3.05)), ((1.0, 1.55, 3.05), (4.4, 1.55, 3.05))):
            flags(K, p0, p1, 9)


def flags(K, p0, p1, n):
    b, sw = K.b, K.sw
    pt = lambda t: (lerp(p0[0], p1[0], t), lerp(p0[1], p1[1], t), lerp(p0[2], p1[2], t) - .22 * 4 * t * (1 - t))
    with b.at(0, 0, 0, name='彩旗'):
        b.put(tube([pt(i / (n * 2)) for i in range(n * 2 + 1)], .005, 4, False), K.cr)
        for p in (p0, p1):                            # 两头的钩子拧在梁底
            b.put(tube([p, (p[0], p[1], H - .165)], .006, 5, False), K.brass)
        for i in range(n):
            a, c = pt((i + .14) / n), pt((i + .86) / n)
            m = ((a[0] + c[0]) / 2, a[1] - .02, (a[2] + c[2]) / 2 - .24)
            g = G(60)
            g.dim = (.3, .02, .24)
            g.face([g.p(*a), g.p(*m), g.p(*c)], [(0, 1, 0, 0), (.5, 0, 0, 0), (1, 1, 0, 0)], 'f')
            g.face([g.p(*c, 1), g.p(*m, 1), g.p(*a, 1)], [(1, 1, 0, 0), (.5, 0, 0, 0), (0, 1, 0, 0)], 'k')
            b.put(g, (K.GY, sw('#E8806A').flat(.7), K.GG, sw('#FFF7E4').flat(.7))[i % 4], sway=lambda x, y, z, t=a[2]: max(0, t - z) * 2)


def rattan(c):
    w, h = c.w, c.h
    c.vgrad(0, 0, w, h, '#FFE9B4', '#FFD98C')
    for i in range(22):
        x = i * w / 22
        c.line([(x, 0), (x + w / 22, h)], '#C48A46', 2.0)
        c.line([(x + w / 22, 0), (x, h)], '#D9A35C', 2.0)
    for j in range(5):
        c.rect(0, j * h / 4.6, w, j * h / 4.6 + 4.6, '#B97C3A')
        c.rect(0, j * h / 4.6, w, j * h / 4.6 + 1.6, '#E3B06A')


def layout(K):
    r = K.r
    r.spawn('main', 0, 1.35, 0)
    r.spot('bakery_cashier', 'shop', '收银台', 0, 4.55, 0)
    r.spot('bakery_oven', 'look', '砖炉', .75, 4.55, 345)
    r.stand(.20, 5.96, 180, 'work', 'staff')
    r.stand(-2.30, 6.02, 180, 'work', 'staff')
    r.stand(2.40, 6.02, 0, 'work', 'staff')
    r.stand(-3.20, 2.55, 270, 'stand', 'student')
    r.stand(-3.10, 4.10, 285, 'stand', 'adult')
    r.stand(-.10, 4.36, 0, 'queue', 'elder')
    r.stand(1.75, 3.75, 285, 'stand', 'student')
    r.stand(1.85, 3.05, 250, 'chat', 'student')
    r.stand(3.10, 1.30, 180, 'stand', 'child')
    r.stand(3.10, 4.55, 0, 'phone', 'adult')
    r.stand(-1.55, 2.30, 60, 'stand', 'any')
    N = [(0, 0), (0, 1.35), (-1.6, 2.35), (-2.7, 2.55), (-2.7, 3.5), (-2.65, 4.36), (-1.5, 4.42), (0, 4.45), (1.65, 4.45), (2.6, 3.7), (2.6, 2.4), (1.6, 1.75)]
    E = [(0, 1, 1.4), (1, 2, 1.2), (2, 3, 1.2), (3, 4, 1.4), (4, 5, 1.2), (5, 6, .9), (6, 7, .9), (7, 8, .9), (8, 9, 1.0), (9, 10, 1.2), (10, 11, 1.2), (11, 1, 1.2), (2, 11, .9)]
    r.walk(N, E)
    for x, y, z, g in ((-.98, 3.36, 2.05, 3.6), (.98, 3.36, 2.05, 3.6), (-2.5, 5.0, 2.1, 3.4), (2.5, 5.0, 2.1, 3.4), (-2.80, 1.5, 1.95, 3.4), (3.4, 2.7, 2.15, 3.4), (2.8, 6.7, 1.7, 2.6)):
        r.lamp(x, y, z, '#FFD592', g, 'indoor')
    r.lamp(0, 6.10, 1.25, '#FF9A48', 2.8, 'indoor')
    r.sound('indoor', 0, 4, 1.5, 8)
    r.area('面包墙', -3.6, 3.3, 1.8, 3.6)
    r.area('岛台', 0, 3.36, 3.6, 2.6)
    r.area('收银和蛋糕柜', -1.4, 4.7, 5.2, 1.2)
    r.area('窗边小桌', -2.8, 1.0, 2.8, 1.8)
    r.area('烤炉', 1.2, 6.2, 5.6, 1.4)
    r.cam('door', (.15, .50, 1.6), (-.10, 5.6, 1.45), 76)
    r.cam('wall', (-1.35, 1.75, 1.6), (-4.4, 4.2, 1.15), 74)
    r.cam('cake', (-1.35, 4.02, 1.6), (-2.75, 6.6, 1.02), 74)
    r.cam('right', (-1.3, 4.30, 1.6), (4.4, 2.9, 1.20), 72)
    r.cam('window', (-1.55, 3.1, 1.6), (-3.1, .2, .95), 74)
    r.cam('oven', (.95, 4.35, 1.6), (1.35, 7.2, 1.50), 80)
