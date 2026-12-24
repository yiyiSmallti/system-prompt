# -*- coding: utf-8 -*-
"""深夜拉面 鲸：藏青和木，L 形吧台围着开放厨房，暖黄灯和热气。"""
import math
import random

import food
from kit import (G, Tile, ball, box, card, cyl, disc, floor, frame, lathe, lerp, loft, prism, rrect, sheet, slab, smooth_path, soft, text3d, tube, wall)
from paint import al, cool, fontpath, hx, mat, mix, rgb, tone
from props import (Kit, beam, board, bottle, casing, crate, cup, curtain, door_jamb, extr, jar, mat_rug, outside, pendant, pic, shell, sidepanel, slide_doors, steam, trim, wainscot, window, wire)

sin, cos, pi, tau = math.sin, math.cos, math.pi, math.tau
NAVY, NAVY_D, WARM, PAPER, RED, INK = '#2C4470', '#1C2B4C', '#FFD27A', '#F8EACB', '#D9483B', '#2A2A3C'
X0, X1, D, H = -2.9, 5.1, 7.0, 3.2
LOOK = {'day': dict(Ambient=(.97, .93, .90), LampAmt=.34), 'night': dict(Ambient=(.20, .17, .27), LampAmt=1.0, Glow=.7)}


def build():
    K = Kit('ramen', 'Ramen', '深夜拉面 鲸', 808)
    b, r, sw = K.b, K.r, K.sw
    mat('M_Ramen_Props', 'opaque', '#FFFFFF', '#C4B6D8', tex='ramen_atlas.png')
    mat('M_Ramen_Sign', 'sign', '#FFFFFF', '#F2E6EC', tex='ramen_glow.png', night=1.2)
    mat('M_Ramen_Lamp', 'lamp', '#FFF0CC', '#FBDDAC', tex='ramen_glow.png', night=2.3)
    mat('M_Ramen_Beam', 'glass', '#FFE2A0', '#FFDDA0', tex='beam.png', alpha=.17)
    mat('M_Ramen_Floor', 'ground', '#7C86A2', '#646A92', tex='tile_square.png')
    mat('M_Ramen_WoodD', 'opaque', '#7E5236', '#654650', tex='wood.png')
    mat('M_Ramen_WoodL', 'opaque', '#DDA562', '#B88880', tex='wood.png')
    mat('M_Ramen_Plaster', 'opaque', '#EFCF92', '#D6B48E', tex='plaster.png')
    mat('M_Ramen_Navy', 'opaque', '#35507F', '#2E3F72', tex='floor_planks.png')
    mat('M_Ramen_Tile', 'opaque', '#F1F0EA', '#C6C6DE', tex='tile_kit.png')
    K.WD, K.WL = Tile('M_Ramen_WoodD', 1.5), Tile('M_Ramen_WoodL', 1.5)
    K.NV = Tile('M_Ramen_Navy', 1.5, grain='z', jit=False)
    K.PL = Tile('M_Ramen_Plaster', 2.4, grain='none', jit=False)
    K.TL = Tile('M_Ramen_Tile', .46, grain='none', jit=False)
    K.GLS = Tile('M_Glass', 1, 1, jit=False)
    K.st, K.sd, K.ink = sw('#C3C6D2', hi='#FFFFFF'), sw('#8C90A4', hi='#D6DAE8'), sw('#2C2E3E', hi='#7A7E98')
    K.brass, K.nv, K.nvd, K.red = sw('#D9A955', hi='#FFEBB0'), sw(NAVY, hi='#6E8CC4'), sw(NAVY_D, hi='#5470A8'), sw(RED, hi='#FF9E8C')
    K.BULB = K.S.sw('#FFE6A8', k=.03, mat='M_Ramen_Lamp')
    house(K)
    counter(K)
    kitchen(K)
    left_wall(K)
    front(K)
    above(K)
    layout(K)
    return K


# ------------------------------------------------------------------ 房子

def house(K):
    b, r, sw = K.b, K.r, K.sw
    door, win = (-.98, .98, 0, 2.26), (1.75, 4.55, 1.0, 2.2)

    def inner(n):
        if n == 'back':
            return [(0, 2.12, K.TL), (2.12, H, K.PL)]
        return [(0, 1.15, K.NV), (1.15, H, K.PL)]
    shell(K, X0, X1, D, H, [door, win], inner, K.WD, floor_paint=Tile('M_Ramen_Floor', 2.0, world=True, jit=False), fstep=.4)
    outside(K, X0, X1, H, K.cell('pave', 200, 90, paving))
    casing(K, *door, K.WD, sill=False, w=.10)
    casing(K, *win, K.WD, w=.10)
    door_jamb(K, door[0], door[1], door[3], K.WD, sill=K.WL)
    slide_doors(K, .925, 2.20, K.WL, K.GLS, bottom=.62, stile=.06, top=.07, cols=3, handle='none', travel=.84, y=0, hp=K.ink, panel=K.WD)
    for n, s in (('A_DoorL', -1), ('A_DoorR', 1)):
        with b.into(n):
            for z in (1.02, 1.40, 1.78):
                b.put(box(.80, .030, .020, .003, 'lr'), K.WL, s * .4625, 0, z)
            b.put(box(.022, .060, .22, .006), K.ink, s * .075, 0, .95)
    r.door('ramen', '出门', 0, 0, 180, 1.8)
    # 木格窗，里面糊纸
    with b.at((win[0] + win[1]) / 2, 0, win[2], face=180, name='格子窗'):
        W, HH = win[1] - win[0], win[3] - win[2]
        for s in (-1, 1):
            b.put(box(.06, .09, HH, .008, 'b'), K.WD, s * (W / 2 - .03), 0, 0)
        for z in (0, HH - .06):
            b.put(box(W - .12, .09, .06, .008, 'lr'), K.WD, 0, 0, z)
        b.put(box(W - .12, .010, HH - .12, 0, 'lrbt'), K.glow('shoji', 200, 86, shoji), 0, -.01, .06)
        for i in range(1, 14):
            b.put(box(.020, .035, HH - .12, .003, 'bt'), K.WL, -W / 2 + .06 + i * (W - .12) / 14, .015, .06)
        for i in range(1, 4):
            b.put(box(W - .12, .028, .020, .003, 'lr'), K.WL, 0, .015, .06 + i * (HH - .12) / 4)
    # 踢脚、腰线、顶线
    segs = [((X0, .1), (X0, D)), ((X1, 3.0), (X1, .1)), ((X1, .1), (1.09, .1)), ((-1.09, .1), (X0, .1))]
    for p, q in segs:
        trim(b, p, q, 0, .025, .12, K.WD)
        trim(b, p, q, 1.13, .045, .06, K.WD, .012)
    trim(b, (X0, D), (X1, D), 2.10, .04, .07, K.WD, .01)
    # 立柱
    for x, y, f in ((X0, 3.0, 90), (X0, D - .06, 90), (X1, 3.05, 270), (X0, .16, 90), (X1, .16, 270)):
        with b.at(x, y, 0, face=f):
            b.put(box(.14, .09, H, .012, 'kbt', n=(1, 1, 3)), K.WD, 0, -.045, 0)


def paving(c):
    c.rect(0, 0, c.w, c.h, '#A7A2B2')
    rg = random.Random(4)
    for j in range(4):
        x = -16 if j % 2 else 0
        while x < c.w:
            w = rg.uniform(28, 46)
            c.panel(x + 1, j * 23 + 1, x + w - 1, j * 23 + 22, tone('#C4BFCC', rg.uniform(-.05, .03)), 4)
            x += w


def shoji(c):
    c.vgrad(0, 0, c.w, c.h, '#FFF6DE', '#FFE9BE')
    c.mottle(4, .08, 18, (10, 40), '#FFFFFF', '#E9C68C')
    with c.soft(3):
        for i in range(4):
            c.leaf(-6, 20 + i * 9, 60, 10, -20 + i * 14, al('#C9B27A', .55))


# ------------------------------------------------------------------ L 形吧台

def counter(K):
    b, r, sw, WD, WL = K.b, K.r, K.sw, K.WD, K.WL
    # 长边台体：藏青竖板、木压条、脚踏
    with b.at(2.0, 3.46, 0, name='吧台'):
        L, dd = 6.2, .56
        b.put(box(L, dd, .10, 0, 'bt'), K.ink, 0, .02, 0)
        b.put(box(L, dd, .86, 0, 'b', n=(12, 1, 2)), {'k': K.sd, 't': K.sd, '*': K.NV}, 0, 0, .10)
        b.put(box(L + .02, .03, .10, .008, 'k', n=(6, 1, 1)), WD, 0, -dd / 2 - .015, .10)
        b.put(box(L + .02, .03, .08, .008, 'k', n=(6, 1, 1)), WD, 0, -dd / 2 - .015, .88)
        for i in range(9):
            b.put(box(.055, .026, .70, .006, 'kbt'), WD, -L / 2 + .06 + i * (L - .12) / 8, -dd / 2 - .013, .19)
        b.put(tube([(-L / 2 + .1, -dd / 2 - .15, .22), (L / 2 - .02, -dd / 2 - .15, .22)], .022, 9), K.brass)
        for i in range(6):
            xx = -L / 2 + .25 + i * (L - .4) / 5
            b.put(tube([(xx, -dd / 2 - .15, .22), (xx, -dd / 2 + .04, .22)], .013, 6, False), K.brass)
    b.put(box(6.34, .52, .055, .014, '', n=(16, 2, 1)), WL, 1.93, 3.27, .96)
    b.put(box(5.86, .30, .045, .012, '', n=(14, 1, 1)), WL, 2.17, 3.64, 1.20)
    b.put(box(5.80, .035, .19, 0, 'bt', n=(12, 1, 1)), WD, 2.18, 3.535, 1.013)
    r.col(6.36, .78, 1.24, 1.92, 3.40)
    # 短边
    with b.at(-.80, 4.68, 0, face=270, name='吧台'):
        L, dd = 1.90, .56
        b.put(box(L, dd, .10, 0, 'bt'), K.ink, 0, .02, 0)
        b.put(box(L, dd, .86, 0, 'b', n=(4, 1, 2)), {'k': K.sd, 't': K.sd, '*': K.NV}, 0, 0, .10)
        b.put(box(L + .02, .03, .10, .008, 'k'), WD, 0, -dd / 2 - .015, .10)
        b.put(box(L + .02, .03, .08, .008, 'k'), WD, 0, -dd / 2 - .015, .88)
        for i in range(3):
            b.put(box(.055, .026, .70, .006, 'kbt'), WD, -L / 2 + .06 + i * (L - .12) / 2, -dd / 2 - .013, .19)
        b.put(tube([(-L / 2 + .06, -dd / 2 - .15, .22), (L / 2 - .1, -dd / 2 - .15, .22)], .022, 9), K.brass)
        for xx in (-L / 2 + .16, L / 2 - .2):
            b.put(tube([(xx, -dd / 2 - .15, .22), (xx, -dd / 2 + .04, .22)], .013, 6, False), K.brass)
    b.put(box(.52, 2.12, .055, .014, '', n=(2, 6, 1)), WL, -.98, 4.592, .96)
    b.put(box(.30, 1.90, .045, .012, '', n=(1, 5, 1)), WL, -.61, 4.742, 1.20)
    b.put(box(.035, 2.13, .19, 0, 'bt', n=(1, 4, 1)), WD, -.715, 4.605, 1.013)
    r.col(.80, 2.14, 1.24, -.86, 4.60)
    # 半高的员工门
    with b.at(-.86, 5.66, 0, face=270, name='员工门'):
        b.put(box(.09, .10, 1.08, .012, 'b'), WD, -.05, 0, 0)
        b.put(box(.09, .10, 1.08, .012, 'b'), WD, -1.24, 0, 0)
        for i in range(2):
            b.put(box(.55, .035, .62, .008), WL, -.37 - i * .56, 0, .34)
            b.put(box(.40, .045, .44, .006), K.nv, -.37 - i * .56, 0, .43)
        r.col(1.40, .12, 1.1, -.66, 0)
    # 高脚凳：长边六个、短边两个
    xs = (.02, .78, 1.54, 2.86, 3.62, 4.38)
    for i, x in enumerate(xs):
        stool(K, x, 2.66, 0, f'ramen_seat_{i + 1}', (0, 12, -20, 8, 0, 30)[i])
    for i, y in enumerate((4.14, 4.88)):
        stool(K, -1.66, y, 90, f'ramen_seat_{i + 7}', (0, 16)[i])
    # 台上：调料、水壶、碗面
    for x in (.40, 2.20, 4.02):
        condiments(K, x, 3.43, 1.015, 180)
    condiments(K, -.86, 4.60, 1.015, 270)
    food.ramenbowl(K, .78, 3.22, 1.015, 'soy')
    steam(K, .78, 3.22, 1.12, .42, .20)
    with b.at(.96, 3.13, 1.015, face=175, name='勺子'):
        chopsticks(K)
    food.ramenbowl(K, 3.62, 3.22, 1.015, 'tonk', .112)
    steam(K, 3.62, 3.22, 1.12, .44, .20)
    with b.at(3.86, 3.16, 1.015, name='小碟'):
        gyoza(K)
    food.ramenbowl(K, -1.02, 5.02, 1.015, 'miso', full=False)
    for x, y in ((.48, 3.16), (3.30, 3.16), (-1.06, 4.82)):
        glass(K, x, y, 1.015)
    # 出餐台上等着端走的一碗
    food.ramenbowl(K, 2.02, 3.66, 1.245, 'big', .125, RED)
    steam(K, 2.02, 3.66, 1.35, .50, .26)
    for i in range(3):
        for q in range(3):
            glass(K, 4.55 + i * .10, 3.60 + (q % 2) * .10, 1.245 + (0 if q < 2 else .0905), empty=True)
    with b.at(3.02, 3.66, 1.245, face=180, name='招财鲸'):
        luckywhale(K)


def stool(K, x, y, face_to, sid, turn=0, h=.70):
    b, r, sw = K.b, K.r, K.sw
    with b.at(x, y, 0, face=180 + face_to + 180, name='高脚凳'):
        b.put(lathe([(.19, 0), (.20, .012), (.06, .035), (.034, .06), (.030, h - .10), (.09, h - .085)], 16, crease=45), K.ink)
        b.put(cyl(.170, .040, 18, .008, bottom=True), K.WL.but(grain='none'), z=h - .092)
        b.put(lathe([(.160, h - .055), (.176, h - .040), (.172, h - .012), (.13, h), (0, h + .004)], 18, crease=80), K.nv)
        b.put(tube([(sin(tau * i / 18) * .150, -cos(tau * i / 18) * .150, .25) for i in range(18)], .010, 5, closed=True, up=(0, 0, 1)), K.st)
        for i in range(3):
            a = tau * i / 3
            b.put(tube([(0, 0, .25), (sin(a) * .15, -cos(a) * .15, .25)], .007, 4, False), K.st)
        r.col(.36, .36, h - .01)
        r.spot(sid, 'sit', '吧台高脚凳', 0, 0, 180, h)


def condiments(K, x, y, z, face):
    """筷筒、酱油、醋、辣油、蒜罐、纸巾。"""
    b, sw = K.b, K.sw
    with b.at(x, y, z, face=face, name='调料'):
        b.put(box(.40, .13, .012, .004, 'b'), K.WD)
        b.put(box(.075, .075, .13, .006, 'b'), K.WL.but(grain='z'), -.155, 0, .012)
        for i in range(6):
            a = i * 1.05
            b.put(box(.006, .006, .10, 0, 'b'), sw(('#C94A3A', '#7A4B34')[i % 2]), -.155 + cos(a) * .02, sin(a) * .02, .10, rx=sin(a) * 7, ry=cos(a) * 7)
        for i, (c, cap) in enumerate((('#3A2320', '#D9483B'), ('#C98A3E', '#F6E7C4'), ('#C8402E', '#2C2E3E'))):
            b.put(lathe([(.021, 0), (.023, .008), (.021, .062), (.010, .082), (.009, .096)], 8, crease=55), sw(c), -.075 + i * .058, 0, .012)
            b.put(cyl(.012, .014, 7, .003), sw(cap), -.075 + i * .058, 0, .106)
        b.put(lathe([(.026, 0), (.030, .01), (.030, .052), (.024, .06)], 10), sw('#F4EEDF'), .115, 0, .012)
        b.put(ball(.024, .024, .012, 8, 3, z0=0), sw('#F4EEDF'), .115, 0, .072)
        b.put(tube([(.115, -.01, .07), (.135, -.045, .115)], .004, 4), K.st)
        b.put(box(.055, .10, .05, .006, 'b'), {'t': K.cell('tissue', 30, 56, lambda c: [c.rect(0, 0, 30, 56, NAVY), c.rect(11, 8, 19, 48, '#FFFFFF', 3)]), '*': K.nv}, .175, 0, .012)


def chopsticks(K):
    b, sw = K.b, K.sw
    for s in (-1, 1):
        b.put(box(.007, .22, .006, 0, 'b'), sw('#C98A4E'), s * .007, .04, .012, rz=s * 1.5)
    b.put(box(.05, .016, .012, .003), sw('#4F86C6'), 0, -.05, 0)


def gyoza(K):
    b, sw = K.b, K.sw
    b.put(lathe([(.05, 0), (.095, .010), (.10, .016), (.05, .010), (0, .010)], 16), sw('#F4EEDF'))
    for i in range(5):
        with b.at(-.055 + i * .027, 0, .012, face=180 + 78):
            b.put(ball(.052, .018, .026, 8, 4, z0=-.3), K.cell('gyoza', 60, 30, lambda c: [c.vgrad(0, 0, 60, 30, '#FBEFD2', '#D9964C')]), 0, 0, .006)


def glass(K, x, y, z, empty=False):
    b = K.b
    with b.at(x, y, z, name='水杯'):
        b.put(lathe([(.026, 0), (.033, .09)], 9), K.GLS)
        b.put(lathe([(.0335, .084), (.034, .090), (.0315, .090), (.031, .084)], 9), K.sw('#E6F2F8'))
        if not empty:
            b.put(disc(.029, 9, .066), K.sw('#BFE0EE').flat(.8))
        b.put(disc(.026, 9, .004), K.sw('#D6E6F0').flat(.7))


def luckywhale(K):
    """招财鲸：圆滚滚的陶瓷小鲸，抬一只鳍，胸前挂着金币。"""
    b, sw = K.b, K.sw
    blue = '#3E67A8'

    def face(c):
        w, h = c.w, c.h
        c.vgrad(0, 0, w, h, tone(blue, .06), blue)
        c.ell(w / 2, h * 1.02, w * .27, h * .62, '#FFFDF6')
        for q in (-1, 1):
            c.arc(w / 2 + q * w * .115, h * .50, 6.5, 6, 200, 340, INK, 2.4)
            c.ell(w / 2 + q * w * .165, h * .60, 6, 3.6, '#FFA99C')
        c.arc(w / 2, h * .57, 5, 4.6, 20, 160, INK, 2)
    b.put(cyl(.100, .022, 18, .006), K.red)
    b.put(ball(.105, .100, .098, 18, 10), K.cell('lwface', 220, 100, face), 0, 0, .108)
    # 尾鳍从背后翘起来
    b.put(tube([(0, .075, .13), (0, .115, .19), (0, .105, .235)], [.036, .024, .016], 8), sw(blue))
    for s in (-1, 1):
        b.put(ball(.052, .024, .015, 8, 4), sw(blue), s * .040, .105, .255, ry=s * -26)
    b.put(ball(.020, .034, .058, 8, 5), sw(blue), .112, -.01, .175, ry=24)
    b.put(ball(.018, .034, .046, 8, 5), sw(blue), -.106, -.01, .080, ry=36)
    b.put(tube([(sin(a) * .082, -cos(a) * .080 - .012, .066 + .004 * cos(a)) for a in [(-1.15 + 2.3 * i / 8) for i in range(9)]], .008, 6), K.red)
    b.put(cyl(.026, .010, 14, .003), sw('#F2C14E', hi='#FFF3C0'), 0, -.098, .046, rx=90)
    for k in (-1, 1):
        b.put(tube(smooth_path([(0, 0, .20), (k * .018, 0, .235), (k * .044, 0, .238), (k * .052, 0, .216)], 2), .006, 5), sw('#A9D4F4'), z=.0)


# ------------------------------------------------------------------ 厨房

def bowltower(K, x, y, z, n, r=.095, cols=('#2C4470', '#F4EEDF'), seg=12):
    b, sw = K.b, K.sw
    with b.at(x, y, z, name='碗塔'):
        b.put(lathe([(0, 0), (r * .42, 0), (r * .8, r * .34), (r, r * .62)], seg, crease=70), sw(cols[0]))
        for i in range(1, n):
            z1 = i * r * .24
            b.put(lathe([(r * .86, r * .35 + z1), (r, r * .62 + z1)], seg), sw(cols[i % len(cols)]))
        zt = (n - 1) * r * .24 + r * .62
        b.put(lathe([(r, zt), (r * .93, zt), (r * .5, zt - r * .40), (0, zt - r * .46)], seg, crease=60), sw('#F4EEDF' if cols[(n - 1) % len(cols)] != '#F4EEDF' else '#E2DCE4'))


def pot_big(K, x, y, z, rr, h, broth, ladle=0):
    b, sw = K.b, K.sw
    with b.at(x, y, z, name='汤锅'):
        b.put(lathe([(rr * .97, 0), (rr, .02), (rr, h * .70), (rr * 1.03, h * .71), (rr * 1.03, h * .76), (rr, h * .77), (rr, h), (rr * 1.05, h + .008), (rr * 1.05, h + .022), (rr * .95, h + .02), (rr * .94, h - .05)], 24, crease=40), K.st)
        b.put(disc(rr * .95, 24, h - .05), K.cell('broth' + broth, 130, 130, lambda c, k=broth: soup(c, k)))
        for s in (-1, 1):
            wire(b, [(s * rr * .94, -.07, h * .82), (s * (rr + .06), -.07, h * .84), (s * (rr + .06), .07, h * .84), (s * rr * .94, .07, h * .82)], .012, K.ink, n=2)
        if ladle:
            wire(b, [(rr * .3, -.02, h - .06), (rr * .55, .02, h + .10), (rr * .95, .08, h + .30)], .009, K.sd, n=2)


def soup(c, k):
    base, hi, bit = {'a': ('#DDAF6E', '#F2D49A', '#C98A44'), 'b': ('#F0E0BC', '#FFF6DE', '#E2C48C')}[k]
    c.rect(0, 0, c.w, c.h, base)
    rg = random.Random(3)
    with c.soft(3):
        for i in range(20):
            c.ell(rg.uniform(0, c.w), rg.uniform(0, c.h), rg.uniform(6, 20), rg.uniform(5, 14), al(rg.choice([hi, bit]), .55))
    for i in range(26):
        x, y, q = rg.uniform(10, 120), rg.uniform(10, 120), rg.uniform(2, 6)
        c.ell(x, y, q, q, None, al('#FFFFFF', .9), 1.4)
    c.rect(34, 50, 78, 62, '#E9A05C' if k == 'a' else '#F6EBD8', 5)
    c.leaf(66, 92, 40, 12, -30, '#7FAE62')


def noodle_boiler(K, x, y):
    b, r, sw = K.b, K.r, K.sw
    with b.at(x, y, 0, name='煮面炉'):
        b.put(box(.74, .62, .80, .012, 'bk'), K.st, 0, 0, .06)
        b.put(box(.70, .58, .06, 0, 'bt'), K.ink)
        b.put(box(.60, .010, .30, .004, 'k'), K.sd, 0, -.314, .42)
        for i in range(3):
            b.put(cyl(.026, .03, 10, .005), K.ink, -.2 + i * .2, -.31, .28, rx=90)
        b.put(frame([(-.37, -.31), (.37, -.31), (.37, .31), (-.37, .31)], [(-.31, -.25), (.31, -.25), (.31, .22), (-.31, .22)], .05, .008).turn(rx=-90), K.st, 0, 0, .91)
        b.put(box(.62, .47, .004, 0, 'b'), sw('#E8EEF0').flat(.8), 0, -.015, .865)
        for i in range(3):
            for j in range(2):
                xx, yy = -.20 + i * .20, -.13 + j * .23
                up = .10 if (i, j) == (1, 0) else 0
                b.put(lathe([(.045, .80 + up), (.082, .84 + up), (.086, .96 + up)], 12, crease=50), K.cell('mesh', 80, 40, mesh), xx, yy, 0)
                b.put(lathe([(.079, .955 + up), (.07, .87 + up), (0, .865 + up)], 12, crease=50), K.cell('ndl', 60, 60, noodles) if (i + j) % 2 == 0 else K.sd, xx, yy, 0)
                b.put(tube([(xx + sin(tau * q / 12) * .087, yy - cos(tau * q / 12) * .087, .96 + up) for q in range(12)], .006, 4, closed=True, up=(0, 0, 1)), K.st)
                b.put(tube([(xx, yy - .085, .955 + up), (xx, yy - .20, 1.02 + up), (xx, yy - .31, 1.06 + up)], [.007, .009, .013], 6), K.WL if j == 0 else K.ink)
        r.col(.76, .64, .95)


def mesh(c):
    c.rect(0, 0, c.w, c.h, '#A7ABBC')
    for i in range(-8, 22):
        c.line([(i * 6, 0), (i * 6 + 40, 40)], '#E6E9F2', 1.2)
        c.line([(i * 6, 40), (i * 6 + 40, 0)], '#7C8096', 1)


def noodles(c):
    c.rect(0, 0, c.w, c.h, '#F2D07C')
    rg = random.Random(1)
    for i in range(26):
        y = rg.uniform(0, c.h)
        c.line(c.curve([(0, y), (18, y + rg.uniform(-9, 9)), (40, y + rg.uniform(-9, 9)), (60, y)]), rg.choice(['#FBE6A8', '#E5B95A', '#F8DC92']), 2)


def kitchen(K):
    b, r, sw = K.b, K.r, K.sw
    # 灶台
    with b.at(3.08, 6.62, 0, name='灶台'):
        b.put(box(1.50, .70, .52, .012, 'bk'), K.st, 0, 0, .08)
        b.put(box(1.44, .64, .08, 0, 'bt'), K.ink)
        for i in range(2):
            b.put(box(.60, .010, .26, .006, 'k'), K.ink, -.36 + i * .72, -.355, .26)
            for q in range(6):
                b.put(ball(.013, .013, .035, 6, 4), K.S.sw('#5CC8FF', k=.1), -.56 + i * .72 + q * .08, -.362, .34)
            b.put(cyl(.028, .03, 10, .006), K.red, -.36 + i * .72, -.355, .17, rx=90)
            b.put(lathe([(.22, .60), (.25, .60), (.25, .635), (.22, .635)], 16, crease=40), K.ink, -.36 + i * .72, 0, 0)
        r.col(1.52, .72, 1.12)
    pot_big(K, 2.72, 6.60, .635, .27, .46, 'b', 1)
    pot_big(K, 3.44, 6.60, .635, .30, .50, 'a', 1)
    steam(K, 2.72, 6.55, 1.08, .85, .44, n=3)
    steam(K, 3.44, 6.55, 1.12, .85, .50, n=3)
    noodle_boiler(K, 4.40, 6.66)
    steam(K, 4.40, 6.55, 1.0, .75, .50, n=2)
    # 抽风罩
    with b.at(3.62, D, 0, name='抽风罩'):
        W = 2.75
        P = [(-.86, 2.04), (-.86, 2.16), (-.42, 2.56), (0, 2.56), (0, 2.04)]
        b.put(extr(P, W - .024, ['lip', 'face', 'top', 'k'], nx=4), {'k': False, 'lip': K.sd, '*': K.st})
        for s in (-1, 1):
            b.put(prism(P[::-1], .012, 0, back=True), K.st, s * (W / 2 - .006) + .006, 0, 0, rz=90)
        b.put(box(W - .04, .80, .03, 0, 'kt'), K.ink, 0, -.42, 2.045)
        for i in range(3):
            b.put(box(.55, .10, .018, 0, 't'), K.S.sw('#FFE6A8', k=.03), -.85 + i * .85, -.55, 2.03)
        b.put(box(.44, .36, .70, .01, 'bt'), K.st, .3, -.20, 2.55)
        b.put(tube([(-W / 2 + .08, -.90, 2.00), (W / 2 - .08, -.90, 2.00)], .009, 6), K.sd)
        for s in (-1, 0, 1):
            b.put(tube([(s * (W / 2 - .1), -.90, 2.0), (s * (W / 2 - .1), -.86, 2.06)], .007, 4, False), K.sd)
        for i in range(7):
            xx = -1.1 + i * .28
            k = i % 3
            b.put(tube([(xx, -.90, 1.995), (xx, -.90, 1.74)], .006, 5), K.WL if k == 1 else K.sd)
            if k == 0:
                b.put(ball(.045, .045, .03, 10, 4, z1=0), K.st, xx, -.90, 1.735)
            elif k == 1:
                b.put(cyl(.055, .008, 12, .002, bottom=True), K.cell('mesh', 80, 40, mesh), xx, -.90, 1.70, rx=90)
            else:
                b.put(box(.05, .004, .09, 0), K.st, xx, -.90, 1.65)
        b.put(box(W + .02, .012, .09, .002, 'k'), {'f': K.cell('hoodtag', 420, 14, lambda c: [c.rect(0, 0, 420, 14, NAVY), [c.arc(i * 14, 16, 8, 8, 180, 360, '#F8EACB', 1.4) for i in range(31)]]), '*': K.nv}, 0, -.866, 2.055)
    # 左段：备餐台、卤蛋锅、水槽、碗塔架
    with b.at(.85, D, 0, name='备餐台'):
        W = 2.86
        b.put(box(W, .50, .08, 0, 'bkt'), K.ink, 0, -.25, 0)
        b.put(box(W, .56, .78, .010, 'bkt', n=(5, 1, 1)), K.st, 0, -.28, .08)
        for i in range(4):
            b.put(box(W / 4 - .04, .012, .62, .006, 'k'), K.sd, -W / 2 + (i + .5) * W / 4, -.566, .15)
            b.put(box(.16, .02, .018, .004, 'k'), K.ink, -W / 2 + (i + .5) * W / 4, -.58, .68)
        b.put(box(W + .02, .62, .035, .008, 'k', n=(6, 2, 1)), K.st, 0, -.31, .86)
        r.col(W, .62, .90, 0, -.31)
        # 卤蛋锅（这家店从来不卖米饭，牌子写清楚，别让人当成电饭煲）
        with b.at(-1.08, -.30, .895, name='卤蛋锅'):
            b.put(lathe([(.17, 0), (.185, .02), (.185, .24), (.175, .26)], 18, crease=40), K.red)
            b.put(lathe([(.18, .26), (.17, .31), (.09, .345), (0, .35)], 18, crease=70), K.st)
            b.put(ball(.025, seg=8, rows=4), K.ink, 0, 0, .36)
            b.put(card(.15, .12), K.cell('eggpot', 75, 60, eggpot, zoom=1.6), 0, -.190, .07)
        steam(K, -1.08, -.30, 1.28, .5, .24)
        # 水槽
        b.put(box(.52, .40, .006, .002, 'b'), K.sd, -.42, -.32, .894)
        b.put(box(.46, .34, .004, 0, 'b'), sw('#6E738A'), -.42, -.32, .899)
        wire(b, [(-.42, -.10, .895), (-.42, -.10, 1.16), (-.42, -.18, 1.22), (-.42, -.28, 1.17)], .013, K.st)
        # 配料盘：葱花、笋、叉烧、溏心蛋
        for i, k in enumerate(('scal', 'bamb', 'pork', 'egg')):
            with b.at(.18 + i * .27, -.34, .895, name='配料盘'):
                b.put(box(.24, .30, .055, .006, 'b'), {'t': K.cell('tray_' + k, 72, 90, lambda c, q=k: tray(c, q)), '*': K.sd})
        # 碗架
        for z, n in ((1.34, 0), (1.70, 1)):
            b.put(box(W - .10, .28, .03, .006, 'k', n=(6, 1, 1)), K.WL, 0, -.14, z)
            for s in (-1, 0, 1):
                b.put(prism([(0, 0), (.20, 0), (.20, .02), (.02, .14), (0, .14)], .016, 0, back=True).turn(rz=-90), K.WD, s * (W / 2 - .15), 0, z, k=(1, 1, -1))
        rg = random.Random(6)
        for i in range(8):
            bowltower(K, -1.22 + i * .215, -.14, 1.37, (4, 6, 5, 7, 3, 6, 5, 4)[i], .092, (('#2C4470', '#F4EEDF'), ('#F4EEDF', '#2C4470'), ('#D9483B', '#F4EEDF'), ('#2C4470', '#4F74B0'))[i % 4])
        for i in range(4):
            jar(K, .60 + i * .19, -.14, 1.37, (sw('#C8402E'), sw('#F4EEDF'), sw('#4A2F2A'), sw('#D9A955'))[i], .19, .070, '#2C2E3E', label=K.cell('spice%d' % i, 66, 44, lambda c, q=i: [c.rect(0, 0, 66, 44, PAPER), c.text(33, 22, ('辣酱', '蒜泥', '八角', '芝麻')[q], 'brush', 24, INK)]))
        for i in range(6):
            bowltower(K, -1.22 + i * .20, -.14, 1.73, (3, 5, 4, 3, 5, 4)[i], .082, (('#F4EEDF', '#2C4470'), ('#4F74B0', '#F4EEDF'))[i % 2])
        for i in range(9):
            b.put(lathe([(.026, 0), (.034, .07), (.036, .085)], 9), sw(('#2C4470', '#F4EEDF', '#6E8CC4')[i % 3]), .10 + i * .082, -.14, 1.73)
            b.put(disc(.034, 9, .075), sw('#1C2440').flat(.4), .10 + i * .082, -.14, 1.73)
        for i in range(3):
            b.put(box(.20, .20, .10, .006, 'b'), sw(('#D9A562', '#C98A4E', '#E6B876')[i]), 1.06, -.14, 1.73 + i * .102, rz=i * 5 - 4)
    # 后墙圆招牌
    with b.at(1.62, D, 2.60, name='鲸字圆牌'):
        b.put(cyl(.50, .05, 36, .014), K.WD, 0, 0, 0, rx=90)
        b.put(disc(.445, 36, 0).turn(rx=90), K.glow('whalesign', 210, 210, whalesign), 0, -.0512, 0)
        for s in (-1, 1):
            b.put(tube([(s * .26, -.02, .42), (s * .20, -.02, .60)], .006, 4, False), K.ink)
    # 内侧操作台（吧台背面）
    with b.at(2.3, 4.06, 0, face=0, name='操作台'):
        W = 4.6
        b.put(box(W - .06, .35, .05, 0, 'bt', n=(4, 1, 1)), K.ink)
        b.put(box(W, .40, .80, .010, 'bkt', n=(6, 1, 1)), K.sd, 0, 0, .04)
        b.put(box(W + .02, .46, .035, .008, '', n=(8, 1, 1)), K.st, 0, 0, .84)
        r.col(W + .02, .48, .88)
        with b.at(.55, 0, .875, face=200, name='砧板'):
            b.put(box(.46, .30, .03, .006), K.WL)
            for i in range(6):
                b.put(cyl(.052, .010, 12, .003), {'t': K.cell('pork', 60, 60, pork), '*': sw('#A8603C')}, -.14 + i * .026, .02, .034 + i * .006, rx=10, ry=8)
            b.put(cyl(.055, .14, 12, .01, bottom=True), {'*': sw('#9C5434'), 't': K.cell('pork', 60, 60, pork), 'b': K.cell('pork', 60, 60, pork)}, .07, .02, .085, ry=90)
            b.put(box(.20, .045, .003, 0), K.st, .10, -.10, .032, rz=12)
            b.put(box(.11, .024, .018, .004), K.ink, .24, -.07, .030, rz=12)
        for i in range(3):
            bowltower(K, -.55 - i * .26, .02, .875, (5, 4, 6)[i], .105)
        with b.at(1.55, 0, .875):
            for i in range(2):
                b.put(lathe([(.07, 0), (.075, .01), (.075, .14), (.068, .15)], 12), (sw('#4A2F2A'), sw('#F4EEDF'))[i], -.10 + i * .2, 0, 0)
                b.put(tube([(-.10 + i * .2, 0, .12), (-.07 + i * .2, .03, .24)], .006, 5), K.st)
    # 面箱
    with b.at(4.72, 5.05, 0, face=270, name='面箱'):
        for i in range(6):
            with b.at(0, 0, .10 + i * .125, face=180 + (i % 3 - 1) * 2):
                b.put(box(.62, .44, .035, .005, 'b' if i else ''), K.WL)
                for s in (-1, 1):
                    b.put(box(.62, .016, .085, .003, 'b'), {'f': K.cell('nbox', 200, 28, lambda c: [c.rect(0, 0, 200, 28, '#E2AF6C'), c.text(100, 14, '鲸 · 手打面', 'brush', 20, '#7A4326')]), '*': K.WL}, 0, s * .212, .035)
                    b.put(box(.016, .41, .085, .003, 'bfk'), K.WL, s * .302, 0, .035)
        for i in range(8):
            b.put(ball(.062, .05, .035, 9, 4, z0=-.4), K.cell('ndl', 60, 60, noodles), -.20 + (i % 4) * .135, -.10 + (i // 4) * .19, .10 + 5 * .125 + .047)
        b.put(box(.54, .36, .10, .008, 'b'), K.ink)
        r.col(.64, .46, .92)
    with b.at(X1, 5.90, 0, face=270, name='围裙'):
        b.put(box(.60, .02, .07, .006, 'k'), K.WD, 0, -.01, 1.78)
        for i in (-1, 1):
            b.put(ball(.014, seg=6, rows=4), K.brass, i * .16, -.035, 1.80)
        b.put(tube([(-.27, -.040, 1.775), (-.172, -.040, 1.813), (-.148, -.040, 1.813), (-.05, -.040, 1.775)], .006, 4, False), sw('#2C4470'))
        b.put(sheet(lambda u, v: ((u - .5) * (.40 + .10 * (1 - v)), -.037 - .02 * sin(u * 11) * (1 - v * .6), 1.02 + v * .76), 8, 4, two=True), K.cell('apron', 90, 140, apron), -.16, 0, 0, sway=lambda a, q, c: (1.78 - c) * .5)
    # 防滑垫
    with b.at(2.1, 5.35, 0, name='防滑垫'):
        b.put(box(3.6, .80, .014, .004, 'b', n=(6, 2, 1)), {'t': K.cell('drain', 200, 46, drain), '*': K.ink})


def tray(c, k):
    w, h = c.w, c.h
    c.rect(0, 0, w, h, '#C3C6D2')
    c.rect(5, 5, w - 5, h - 5, {'scal': '#6DA54E', 'bamb': '#C9964E', 'pork': '#B0704E', 'egg': '#E9D9B8'}[k], 4)
    rg = random.Random(len(k) + ord(k[0]))
    if k == 'scal':
        for i in range(150):
            x, y = rg.uniform(7, w - 7), rg.uniform(7, h - 7)
            c.ell(x, y, 3, 2.6, None, rg.choice(['#A9D67C', '#DDF0B0', '#5E9C45']), 1.4)
    elif k == 'bamb':
        for i in range(44):
            x, y = rg.uniform(10, w - 20), rg.uniform(8, h - 12)
            c.rect(x, y, x + 13, y + 4, rg.choice(['#E2B36C', '#D6A258', '#F0CB8C']), 1)
    elif k == 'pork':
        for i in range(6):
            c.ell(20 + (i % 2) * 30, 17 + (i // 2) * 27, 15, 12, '#C98C72')
            c.ell(20 + (i % 2) * 30, 17 + (i // 2) * 27, 11, 8.5, '#EDBFA6')
            c.arc(20 + (i % 2) * 30, 17 + (i // 2) * 27, 6, 4.5, 20, 250, '#FFF0E2', 2.4)
    else:
        for i in range(6):
            c.ell(20 + (i % 2) * 30, 17 + (i // 2) * 27, 13, 11, '#FFF9EE')
            c.ell(20 + (i % 2) * 30, 17 + (i // 2) * 27, 7, 6.4, '#F39A2E')


def pork(c):
    m = c.w / 2
    c.ell(m, m, m, None, '#B0704E')
    c.rect(0, 0, c.w, c.h, '#B0704E')
    c.ell(m, m, m * .82, None, '#EDBFA6')
    for i in range(50):
        t = i / 49
        a = t * tau * 1.4
        c.ell(m + cos(a) * m * .66 * t, m + sin(a) * m * .66 * t, 2.6, None, '#FFF0E2')


def drain(c):
    c.rect(0, 0, c.w, c.h, '#3A3E52')
    for i in range(29):
        for j in range(7):
            c.ell(4 + i * 7, 3.6 + j * 6.5, 2.3, None, '#24273A')


def apron(c):
    c.vgrad(0, 0, c.w, c.h, '#35507F', '#22345A')
    c.whale(c.w * .47, c.h * .40, 21, '#F8EACB', '#FFFFFF', eye=NAVY)
    c.rect(c.w * .24, c.h * .60, c.w * .76, c.h * .82, None, 3, al('#F8EACB', .7), 1.4)


def whalesign(c):
    w = c.w
    m = w / 2
    c.rect(0, 0, w, w, NAVY_D)
    with c.soft(14):
        c.ell(m, m, m * .86, None, '#35588F')
    c.ell(m, m, m * .95, None, None, WARM, 2.4)
    for i in range(3):
        for k in range(9):
            c.arc(14 + k * 24 + (12 if i % 2 else 0), w * .86 + i * 11, 13, 11, 180, 360, al('#9CC0EE', .85 - .2 * i), 2)
    c.text(m, m * .94, '鲸', 'brush', 142, '#FFF2CF')


# ------------------------------------------------------------------ 左墙：大画、签名板、收音机

def left_wall(K):
    b, r, sw = K.b, K.r, K.sw
    with b.at(X0, 4.62, 1.50, face=90, name='鲸鱼大画'):
        pic(K, K.cell('bigwhale', 520, 205, bigwhale), 2.55, 1.005, K.WD, f=.05, d=.04)
    r.spot('ramen_painting', 'look', '鲸鱼大画', -2.15, 3.62, 270)
    # 签名板
    rg = random.Random(5)
    for i in range(10):
        c, q = i % 5, i // 5
        with b.at(X0, 1.02 + c * .355, 1.50 + (1 - q) * .40, face=90, name='签名板'):
            b.put(box(.27, .012, .30, .003, 'k'), {'f': K.cell('sign%d' % i, 84, 94, lambda c_, k=i: autograph(c_, k), zoom=1.7), '*': sw('#D9B45C')}, 0, -.006, 0, ry=rg.uniform(-3, 3))
    r.spot('ramen_autographs', 'look', '签名板', -2.15, 1.75, 270)
    # 收音机搁架
    with b.at(X0, 6.38, 1.34, face=90, name='收音机'):
        b.put(box(.86, .28, .035, .008, 'k'), K.WL, 0, -.14, 0)
        for s in (-1, 1):
            b.put(prism([(0, 0), (.20, 0), (.20, .02), (.02, .14), (0, .14)], .018, 0, back=True).turn(rz=-90), K.WD, s * .32, 0, 0, k=(1, 1, -1))
        with b.at(-.08, -.15, .035):
            b.put(box(.42, .17, .25, .025), {'f': K.cell('radio', 150, 90, radio), '*': K.WD})
            for s in (-1, 1):
                b.put(cyl(.022, .02, 12, .004), K.brass, .115 + s * .035, -.085, .055, rx=90)
            wire(b, [(-.13, .05, .245), (-.13, .05, .30), (.13, .05, .30), (.13, .05, .245)], .008, K.brass, n=3)
            b.put(tube([(.17, .05, .245), (.29, .05, .52)], .003, 4), K.st)
        with b.at(.30, -.14, .035):
            b.put(lathe([(.04, 0), (.055, .02), (.05, .10), (.03, .13), (.034, .15)], 12, crease=60), sw('#4F74B0'))
            for i in range(3):
                b.put(tube([(0, 0, .12), (-.05 + i * .05, -.02, .30 + .03 * (i % 2))], .003, 4), sw('#7A5A40'))
                for q in range(3):
                    b.put(ball(.013, seg=6, rows=4), sw('#F6BFCB'), (-.05 + i * .05) * (1 - q * .19) + (q - 1) * .010, -.02 + q * .004, .30 + .03 * (i % 2) - q * .035)
    r.spot('ramen_radio', 'look', '收音机', -1.95, 6.38, 270)
    # 通往后间的门洞和暖帘
    with b.at(-1.90, D, 0, name='后间门'):
        b.put(card(.96, 2.04), sw('#2A2238').flat(.25), 0, -.012, 0)
        for s in (-1, 1):
            b.put(box(.09, .06, 2.12, .010, 'kb'), K.WD, s * .52, -.03, 0)
        b.put(box(1.22, .07, .10, .010, 'k'), K.WD, 0, -.035, 2.04)
        b.put(tube([(-.54, -.07, 1.98), (.54, -.07, 1.98)], .014, 7), K.WL)
        for i in range(3):
            noren(K, -.325 + i * .325, -.07, 1.18, .315, .80, K.cell('noren%d' % i, 96, 240, lambda c, k=i: norenart(c, k, ('后', None, '厨'))), i)
    # 冰柜旁的啤酒箱换成汽水箱
    for i in range(3):
        with b.at(-2.70, 6.73 - .01 * i, i * .25, face=90 + i * 3, name='汽水箱'):
            crate(K, .42, .32, .25, sw(('#D9483B', '#2C4470', '#D9A955')[i]), slats=2)
            for q in range(6):
                b.put(cyl(.032, .18, 8, .01), sw(('#8FD0C0', '#F2C66C', '#B8DCF0')[(i + q) % 3]), -.12 + (q % 3) * .12, -.07 + (q // 3) * .14, .02)
    r.col(.36, .46, .82, -2.70, 6.73)


def eggpot(c):
    """卤蛋锅正面的牌子：两个大字，边上一颗切开的溏心蛋。"""
    w, h = c.w, c.h
    c.rect(0, 0, w, h, '#C23C30')
    c.rect(2, 2, w - 2, h - 2, '#F8EACB', 5)
    c.text(w * .35, h * .40, '卤蛋', 'brush', 22, INK)
    c.ell(w * .81, h * .40, 9, 11.5, '#A8603C')
    c.ell(w * .81, h * .40, 7.4, 9.8, '#FFF9EE')
    c.ell(w * .81, h * .44, 4.2, 4.6, '#F39A2E')
    c.text(w * .5, h * .81, '一直温着', 'kuaile', 12, '#8A5A3A')


def noren(K, x, y, z, w, h, cell, k):
    """一片暖帘：上沿固定，下摆微微鼓。"""
    ph = k * 1.3
    K.b.put(sheet(lambda u, v: ((u - .5) * w, -.018 - .028 * (1 - v) * sin(u * pi * 1.5 + ph), v * h), 6, 4, two=True), cell, x, y, z, sway=lambda a, q, c: (1 - c / h) * .8)


def norenart(c, k, chars):
    c.vgrad(0, 0, c.w, c.h, '#30497A', '#22345C')
    c.rect(0, 0, c.w, 9, '#1C2B4C')
    if chars[k]:
        c.text(c.w / 2, c.h * .44, chars[k], 'brush', 78, '#FBF1D8')
    else:
        c.whale(c.w * .47, c.h * .44, 33, '#FBF1D8', '#FFFFFF', eye=NAVY)
    for i in range(6):
        for j in range(2):
            c.arc(i * 20 + (10 if j else 0) - 4, c.h - 4 - j * 11, 11, 10, 180, 360, al('#9CC0EE', .8), 1.8)


def bigwhale(c):
    """水墨味的大鲸：夜海、满月、浪花。"""
    w, h = c.w, c.h
    c.vgrad(0, 0, w, h, '#F6E3B4', '#EBCB8E')
    c.ell(w * .80, h * .30, 33, None, '#FFF6DC')
    with c.soft(8):
        c.ell(w * .80, h * .30, 40, None, al('#FFF6DC', .5))
    c.whale(w * .46, h * .50, 104, '#2C4470', '#F4ECDA', eye='#FFF6DC', spout='#5C80BC')
    for i in range(7):
        a = w * .46 - 88 + i * 15
        c.line(c.curve([(a, h * .60 + i * 1.8), (a + 14, h * .68 + i * .9), (a + 34, h * .74)]), al('#2C4470', .7), 1.6)
    for j in range(4):
        for i in range(-1, 14):
            x = i * 44 + (22 if j % 2 else 0)
            y = h * .80 + j * 15
            col = ('#5C80BC', '#3E5E98', '#2C4470', '#22345C')[j]
            c.ell(x, y + 14, 24, 20, col)
            c.arc(x, y + 14, 24, 20, 180, 360, '#F6E3B4', 1.8)
            c.arc(x, y + 14, 16, 13, 180, 360, al('#F6E3B4', .7), 1.4)
    for x, y, q in ((60, 40, 5), (120, 26, 3.4), (250, 22, 4), (340, 44, 3), (478, 98, 3.4)):
        c.star(x, y, q, '#D9843C', .4, 4)
    c.rect(w - 34, h * .56, w - 14, h * .56 + 40, RED, 3)
    c.vtext(w - 24, h * .56 + 2, '深夜', 'brush', 17, '#FBF1D8')
    c.vtext(26, 40, '吞下一整片夜色', 'zhimang', 19, '#2C4470')


SIGN = (('阿深', '好吃！'), ('小数', '九分九'), ('小满', '想了很久，还是大份'), ('晚风', '闻着味来的'), ('山田', '加面三次！'),
        ('七月', '冬天也来'), ('老周', '二十年老客'), ('鲸太', '同名打折吗'), ('阿橘', '要两个溏心蛋'), ('月半', '半夜三点见'))


def signdoodle(c, k, x, y):
    """签名旁边随手画的小东西，每人一样。"""
    if k == 0:
        c.star(x, y, 9, '#E9A03C')
        c.star(x - 12, y + 6, 4, '#E9A03C')
    elif k == 1:
        for i, t in enumerate((5, 9, 13)):
            c.rect(x - 9 + i * 7, y + 7 - t, x - 4 + i * 7, y + 7, ('#8CC0E8', '#4F74B0', RED)[i], 1)
    elif k == 2:
        c.poly(c.curve([(x - 11, y - 1), (x + 11, y - 1), (x + 6, y + 8), (x - 6, y + 8), (x - 11, y - 1)], 4), RED)
        for i in (-5, 0, 5):
            c.line(c.curve([(x + i, y - 4), (x + i + 2, y - 7), (x + i, y - 11)], 4), '#B9A79C', 1.3)
    elif k == 3:
        for i in range(3):
            c.line(c.curve([(x - 12, y - 5 + i * 5), (x + 2, y - 7 + i * 5), (x + 8 - i, y - 9 + i * 5), (x + 3, y - 11 + i * 5)], 5), '#6FA8C8', 1.5)
    elif k == 4:
        c.ell(x + 5, y - 7, 4.4, None, RED)
        c.poly([(x - 13, y + 7), (x - 4, y - 6), (x + 1, y), (x + 5, y - 3), (x + 13, y + 7)], '#4F74B0')
    elif k == 5:
        c.ell(x, y, 5, None, '#F2A03C')
        for i in range(8):
            t = tau * i / 8
            c.line([(x + cos(t) * 7.5, y + sin(t) * 7.5), (x + cos(t) * 11, y + sin(t) * 11)], '#F2A03C', 1.6)
    elif k == 6:
        for i in (-1, 1):
            c.line([(x - 9, y + i * 3 - 3), (x + 11, y + i * 1.5 + 3)], '#9C5B34', 2)
        c.heart(x - 2, y - 7, 4.4, RED)
    elif k == 7:
        c.whale(x - 2, y, 9, '#4F74B0', '#FFFFFF', spout='#8CC0E8')
    elif k == 8:
        for i in (-1, 1):
            c.ell(x + i * 7, y, 6, 7.4, '#FFFFFF', '#B9A79C', 1)
            c.ell(x + i * 7, y + 1, 3.2, None, '#F08A2C')
    else:
        c.moon(x, y, 8.5, '#E9B94C', '#F7FAFD')
        c.star(x + 9, y - 8, 3, '#E9B94C')


def autograph(c, k):
    """色纸：名字签满，底下一句话和一个小涂鸦。双数斜签，单数竖签。"""
    w, h = c.w, c.h
    nm, say = SIGN[k]
    pen = (INK, INK, '#2C4470', INK, '#8E2C2A')[k % 5]
    c.rect(0, 0, w, h, ('#F7FAFD' if k == 9 else ('#FFFDF6', '#FFF6F0', '#F5F9F4')[k % 3]))
    c.rect(1.5, 1.5, w - 1.5, h - 1.5, None, 0, '#E2BD62', 2)
    rg = random.Random(k * 13 + 2)
    if k % 2 == 0:
        with c.tilt(rg.uniform(7, 13), w * .5, h * .40):
            c.text(w * .48, h * .37, nm, 'zhimang', 45, pen)
            c.stroke(c.curve([(w * .12, h * .665), (w * .42, h * .60), (w * .80, h * .615), (w * .93, h * .56), (w * .66, h * .70)], 8), .8, .3, pen, 2.4)
        c.text(w * .37, h * .875, say, 'zhimang', 13, '#6B5C58', maxw=w * .62)
        signdoodle(c, k, w * .82, h * .83)
    else:
        with c.tilt(rg.uniform(-4, 4), w * .6, h * .45):
            c.vtext(w * .63, h * .06, nm, 'zhimang', 40, pen, gap=.96)
            c.stroke(c.curve([(w * .86, h * .16), (w * .92, h * .48), (w * .84, h * .80), (w * .60, h * .92), (w * .74, h * .80)], 8), .7, .3, pen, 2.2)
        c.vtext(w * .20, h * .09, say, 'zhimang', 11.5, '#6B5C58')
        signdoodle(c, k, w * .235, h * .845)


SODA = (('橘子', '#E9783C'), ('薄荷', '#4FAF8C'), ('柠檬', '#F2C14E'), ('莓果', '#D9483B'), ('海盐', '#7FB6E4'), ('葡萄', '#B98ADC'))


def sodalabel(c, k):
    """瓶身一圈的标签：三面都有字，转到哪面都看得到。"""
    n, col = SODA[k]
    c.rect(0, 0, c.w, c.h, '#FFF8E6')
    c.rect(0, 0, c.w, 5, tone(col, -.12))
    c.rect(0, c.h - 5, c.w, c.h, tone(col, -.12))
    for i in range(3):
        x = c.w * (i + .5) / 3
        c.text(x, c.h * .51, n, 'kuaile', 17, tone(mix(col, '#5A2F4A', .35), -.10))
        c.star(x + c.w / 6, c.h * .5, 4, col)


def soda(K, k, x, y, z, e, rz):
    b, sw = K.b, K.sw
    col = SODA[k][1]
    with b.at(x, y, z, face=180 + rz):
        b.put(lathe([(.029, 0), (.0325, .008), (.0325, .135 + e), (.025, .165 + e), (.0125, .192 + e), (.0125, .224 + e)], 10, crease=55), sw(col, hi=tone(col, .22)))
        b.put(lathe([(.0325, .033), (.0352, .035), (.0352, .101), (.0325, .103)], 10, crease=50), K.cell('soda%d' % k, 138, 42, lambda c: sodalabel(c, k)))
        b.put(cyl(.0155, .014, 8, .003), sw('#F2D08A', hi='#FFF6DA'), z=.222 + e)


def radio(c):
    w, h = c.w, c.h
    c.rect(0, 0, w, h, '#8A5636')
    c.rect(7, 8, w * .58, h - 8, '#E9D3A4', 4)
    for i in range(12):
        c.line([(11 + i * 6.6, 11), (11 + i * 6.6, h - 11)], '#C9A86E', 1.6)
    c.rect(w * .63, 10, w - 8, h * .46, '#FFF3CC', 3)
    for i in range(9):
        c.line([(w * .66 + i * 5, 15), (w * .66 + i * 5, 21 if i % 2 else 25)], INK, 1)
    c.line([(w * .80, 13), (w * .80, h * .43)], RED, 1.8)
    c.text(w * .80, h * .37, 'FM 03.0', 'sansb', 7, INK)
    c.whale(w * .285, h * .5, 15, '#B98A50', '#D9B87C', eye='#8A5636')


# ------------------------------------------------------------------ 门边：食券机、冰柜、暖帘

def front(K):
    b, r, sw = K.b, K.r, K.sw
    with b.at(-2.0, .34, 0, face=0, name='食券机'):
        W, dd, HH = .72, .42, 1.62
        b.put(box(W - .06, dd - .04, .08, 0, 'bt'), K.ink)
        b.put(box(W, dd, HH - .08, .025, 'b'), {'f': K.cell('ticketface', 190, 400, ticketface), '*': K.red}, 0, 0, .08)
        b.put(box(W + .03, dd + .02, .16, .02), {'f': K.glow('tickettop', 190, 42, lambda c: [c.rect(0, 0, 190, 42, '#FFF0C8'), c.rect(2, 2, 188, 40, None, 4, RED, 2), c.text(95, 21, '先买券，再入座', 'kuaile', 21, RED)]), '*': K.red}, 0, 0, HH)
        b.put(box(.30, .05, .035, .006), K.st, 0, -dd / 2 - .02, .44)
        b.put(frame([(-.18, 0), (.18, 0), (.18, .15), (-.18, .15)], [(-.155, .025), (.155, .025), (.155, .125), (-.155, .125)], .025, .005), K.st, 0, -dd / 2 - .02, .29)
        r.col(W, dd, 1.75)
        r.spot('ramen_ticket', 'look', '食券机', 0, -.88, 0)
    # 门上方的暖帘，朝店里
    with b.at(0, .13, 0, face=0, name='暖帘'):
        b.put(tube([(-1.02, -.06, 2.20), (1.02, -.06, 2.20)], .016, 8), K.WL)
        for s in (-1, 1):
            b.put(box(.03, .08, .04, .006), K.WD, s * .99, -.03, 2.18)
        for i in range(4):
            noren(K, -.735 + i * .49, -.06, 1.80, .475, .41, K.cell('norenw%d' % i, 124, 108, lambda c, k=i: norenwide(c, k)), i)
    # 冷柜
    with b.at(4.76, .72, 0, face=270, name='冰柜'):
        W, dd, HH = .66, .56, 1.72
        b.put(box(W, dd, .30, .02, 'b'), {'f': K.cell('coolerfoot', 110, 46, lambda c: [c.vgrad(0, 0, 110, 46, NAVY, NAVY_D), c.text(55, 23, '冰的在这里', 'kuaile', 17, '#F8EACB')]), '*': K.nv})
        for s in (-1, 1):
            b.put(box(.035, dd, HH - .30, .008, 'bt'), K.nv, s * (W / 2 - .0175), 0, .30)
        b.put(box(W - .07, .03, HH - .30, 0, 'bt'), K.nv, 0, dd / 2 - .015, .30)
        b.put(card(W - .08, HH - .34), K.glow('coolback', 60, 120, lambda c: c.vgrad(0, 0, 60, 120, '#F2FBFF', '#CFE8F6')), 0, dd / 2 - .034, .31)
        b.put(box(W, dd, .22, .02), {'f': K.glow('cooltop', 150, 46, lambda c: [c.vgrad(0, 0, 150, 46, '#5CA8E8', '#2C62B0'), c.text(75, 23, '冰汽水', 'kuaile', 26, '#FFFFFF')]), '*': K.nv}, 0, 0, HH)
        b.put(card(W - .07, HH - .32), K.GLS, 0, -dd / 2 + .012, .31)
        b.put(tube([(W / 2 - .07, -dd / 2 - .02, .72), (W / 2 - .07, -dd / 2 - .02, 1.18)], .010, 6), K.st)
        for z in (.75, 1.15):
            b.put(tube([(W / 2 - .07, -dd / 2 - .02, z), (W / 2 - .07, -dd / 2 + .02, z)], .007, 5, False), K.st)
        cool_ = K.glow('coolback', 60, 120, None)
        for s in (-1, 1):                              # 冰柜内壁也是亮的
            b.put(card(dd - .06, HH - .34), cool_, s * (W / 2 - .041), 0, .31, rz=-s * 90)
        rg = random.Random(31)
        for j, z in enumerate((.32, .68, 1.03, 1.38)):
            if j:
                b.put(box(W - .08, dd - .10, .010, 0), K.st, 0, .02, z - .010)
            for i in range(5):
                for q in range(2):
                    soda(K, (j * 2 + i // 2 + q) % 6, -.24 + i * .12, -.15 + q * .20, z, .03 * (j % 2), rg.uniform(-30, 30))
        r.col(W, dd, 1.95)
        r.spot('ramen_cooler', 'item', '冰汽水柜', 0, -.82, 0)
    # 右墙：海报和挂钩
    with b.at(X1, 1.98, 1.42, face=270, name='海报'):
        b.put(box(.86, .014, 1.16, .003, 'k'), {'f': K.cell('freenoodle', 210, 284, freenoodle), '*': sw(PAPER)}, 0, -.007, 0)
    newdish(K)
    # 门口地垫、伞架
    mat_rug(K, K.cell('mat', 180, 104, lambda c: [c.rect(0, 0, 180, 104, '#3A4F7C'), c.rect(6, 6, 174, 98, None, 2, '#C9D6EC', 2), c.text(66, 52, '欢迎', 'brush', 44, '#F8EACB'), c.whale(138, 54, 21, '#F8EACB', '#FFFFFF', eye=NAVY)]), 1.4, .80, 0, .78, 0, .014, 180, NAVY_D)
    with b.at(1.36, .34, 0, name='伞架'):
        for s in (-1, 1):
            b.put(box(.04, .24, .56, .006, 'b'), K.WD, s * .16, 0, 0)
        for z in (.10, .50):
            for y in (-.10, .10):
                b.put(box(.30, .022, .03, .004, 'lr'), K.WL, 0, y, z)
        b.put(box(.30, .20, .02, 0, 'b'), K.ink, 0, 0, .03)
        for i, c in enumerate((RED, '#8CC0E8', '#F4EEDF')):
            with b.at(-.09 + i * .09, 0, .05, rx=(i - 1) * 4, ry=(1 - i) * 5):
                b.put(lathe([(.005, 0), (.024, .12), (.028, .42), (.010, .55)], 8, crease=60), sw(c))
                wire(b, [(0, 0, .55), (0, 0, .68), (.03, 0, .72), (.055, 0, .68)], .008, K.WL, n=2)
        r.col(.36, .26, .78)


def ticketface(c):
    w, h = c.w, c.h
    c.vgrad(0, 0, w, h, '#E25A4A', '#C23C30')
    c.rect(10, 10, w - 10, h * .70, '#FFF6E0', 6)
    it = [('鲸吞', '980'), ('酱油', '780'), ('豚骨', '820'), ('味噌', '820'), ('叉烧小碟', '460'), ('煎饺', '320'), ('溏心蛋', '120'), ('海带丝', '150'), ('加面', '100'), ('汽水', '200'), ('乌龙茶', '180'), ('售罄', '—')]
    for i, (n, p) in enumerate(it):
        x, y = 17 + (i % 3) * 53, 18 + (i // 3) * 64
        off = n == '售罄'
        c.rect(x, y, x + 49, y + 58, '#D8D0CC' if off else ('#FFE2A8', '#FFD0BC', '#D5E6F6', '#DDEBC8')[i // 3], 5)
        cx, cy = x + 24.5, y + 19
        if i < 4:
            c.ell(cx, cy, 16, 11, NAVY)
            c.ell(cx, cy - 2, 13, 8, ('#B06A32', '#A8622E', '#EBCF9E', '#C98238')[i])
            c.ell(cx - 4, cy - 3, 4, 3, '#FFF9EE')
            c.ell(cx - 4, cy - 3, 2, 1.6, '#F39A2E')
            c.ell(cx + 5, cy - 2, 5, 3, '#EDBFA6')
        elif i == 6:
            c.ell(cx, cy, 10, 12, '#FFF9EE')
            c.ell(cx, cy + 1, 5, 6, '#F39A2E')
        elif i == 4:                                      # 一小碟叉烧
            c.ell(cx, cy + 5, 17, 7, '#C9D0E2')
            c.ell(cx, cy + 3.6, 17, 7, '#FFFFFF')
            for q in range(3):
                c.ell(cx - 7 + q * 7, cy - 1, 7, 7.6, '#A8603C')
                c.ell(cx - 7 + q * 7, cy - 1, 5.6, 6.2, '#EDBFA6')
                c.arc(cx - 7 + q * 7, cy - 1, 3, 3.4, 20, 250, '#C98468', 1.3)
        elif i == 7:                                      # 凉拌海带丝
            for q in range(7):
                c.line(c.curve([(cx - 12 + q * 1.6, cy + 1), (cx - 9 + q * 2.6, cy - 9 - (q % 3) * 2), (cx - 3 + q * 2.2, cy - 5), (cx + 1 + q * 1.9, cy + 1)], 5), ('#2F6B4A', '#1F4F3A', '#46875C')[q % 3], 2.2)
            c.ell(cx - 3, cy - 7, 1.1, None, '#F4E3B0')
            c.ell(cx + 5, cy - 6, 1.1, None, '#F4E3B0')
            c.poly([(cx - 15, cy), (cx + 15, cy), (cx + 8, cy + 12), (cx - 8, cy + 12)], NAVY)
        elif i == 5:
            for q in range(3):
                c.ell(cx - 9 + q * 9, cy, 7, 9, '#F2CE92')
        elif i in (9, 10):
            c.rect(cx - 6, cy - 12, cx + 6, cy + 13, ('#5CA8E8', '#C98A3E')[i - 9], 4)
        else:
            c.line(c.curve([(cx - 12, cy), (cx - 4, cy - 8), (cx + 4, cy + 6), (cx + 12, cy - 4)]), '#E9BE62', 4)
        c.text(cx, y + 39, n, 'sansb', 12, INK, maxw=45)
        c.text(cx, y + 51, p, 'sansb', 9.5, RED)
    c.rect(20, h * .73, 70, h * .79, '#2A2A3C', 3)
    c.text(45, h * .76, '投币', 'sansb', 11, WARM)
    c.rect(w - 82, h * .73, w - 20, h * .79, '#2A2A3C', 3)
    c.text(w - 51, h * .76, '刷卡 ))', 'sansb', 11, '#8CE0B0')
    c.text(w / 2, h * .955, '找零在下面', 'kuaile', 15, '#FFF0C8')


def norenwide(c, k):
    c.vgrad(0, 0, c.w, c.h, '#30497A', '#22345C')
    c.rect(0, 0, c.w, 8, '#1C2B4C')
    c.text(c.w / 2, c.h * .53, '深夜拉面'[k], 'brush', 72, '#FBF1D8')


def freenoodle(c):
    w, h = c.w, c.h
    c.rect(0, 0, w, h, '#D9483B')
    for i in range(24):
        a = tau * i / 24
        c.poly([(w / 2, h * .46), (w / 2 + 300 * cos(a), h * .46 + 300 * sin(a)), (w / 2 + 300 * cos(a + .13), h * .46 + 300 * sin(a + .13))], '#E4604E')
    c.text(w / 2, 34, '凌晨三点以后', 'brush', 31, '#FFF2CF')
    c.ell(w / 2, h * .47, 70, 48, NAVY)
    c.ell(w / 2, h * .435, 62, 34, '#C07A3C')
    for i in range(9):
        y = h * .40 + i * 3.6
        c.line(c.curve([(w / 2 - 44, y), (w / 2 - 14, y - 6), (w / 2 + 16, y + 6), (w / 2 + 44, y - 2)]), ('#F7D98A', '#FBE6A8')[i % 2], 2.4)
    c.ell(w / 2 - 24, h * .42, 14, 10, '#FFF9EE')
    c.ell(w / 2 - 24, h * .42, 7, 5.4, '#F39A2E')
    c.ell(w / 2 + 24, h * .445, 17, 11, '#EDBFA6')
    for k in (-1, 0, 1):
        c.stroke(c.curve([(w / 2 + k * 28, h * .30), (w / 2 + k * 28 + 7, h * .26), (w / 2 + k * 28 - 5, h * .22), (w / 2 + k * 28 + 3, h * .18)]), 5, 1, al('#FFFFFF', .9))
    c.text(w / 2, h * .755, '加面免费', 'brush', 52, '#FFF2CF', st=2, sf='#8A2A24')
    c.text(w / 2, h * .92, '（反正也睡不着）', 'kuaile', 20, '#FFE6B4')


BOARD = dict(y=2.70, z=1.42, w=.38, h=.475, f=.022)     # 小黑板：沿墙位置、画框下沿、板面宽高、框宽
# 剧情要在小黑板前面贴一块写好菜名的板子（Unity 坐标，yaw 270 朝西；验收会核对板面真在这里，改了要同步 README）
SLOTS = {'new_dish_board': dict(pos=(X1 - .010, round(BOARD['z'] + BOARD['f'] + BOARD['h'] / 2, 4), BOARD['y']), yaw=270, size=(BOARD['w'], BOARD['h']))}


def newdish(K):
    """东墙的小黑板：老板只写了「今晚的新菜：」，后面空了两个礼拜，粉笔槽里落了一层粉。"""
    b, sw = K.b, K.sw
    q = BOARD
    with b.at(X1, q['y'], q['z'], face=270, name='小黑板'):
        pic(K, K.cell('newdish', 120, 150, newdishart, zoom=2), q['w'], q['h'], K.WD, f=q['f'])
        W = q['w'] + 2 * q['f']
        b.put(box(W, .052, .010, .002, 'k'), K.WD, 0, -.026, -.007)                 # 槽底
        b.put(box(W + .006, .007, .019, .002), K.WD, 0, -.0535, -.010)               # 前沿
        for s in (-1, 1):
            b.put(box(.007, .046, .012, .001, 'kb'), K.WD, s * (W / 2 - .0075), -.024, .001)
        rg = random.Random(21)
        hh = [[rg.uniform(.0120, .0185) + .0035 * sin(i * .9) - .010 * abs(i / 14 - .5) - (.006 if j == 1 else 0) for j in range(5)] for i in range(15)]   # 靠着框堆得高，前沿外也看得见

        def heap(u, v):
            i, j = round(u * 14), round(v * 4)
            edge = i in (0, 14) or j in (0, 4)
            return (u - .5) * (W - .026), -.0495 + v * .0465, .0005 if edge else hh[i][j]
        b.put(sheet(heap, 14, 4), K.cell('chalkdust', 160, 18, chalkdust))
        for x, y, a, c in ((-.105, -.030, 14, '#FBF7EC'), (-.055, -.020, -22, '#F6D98E'), (.120, -.026, 6, '#FBF7EC')):
            b.put(cyl(.0052, .030, 7, .0012, bottom=True), sw(c), x, y - .006, .0150, ry=90, rz=a)      # 半埋着的粉笔头


def newdishart(c):
    w, h = c.w, c.h
    c.rect(0, 0, w, h, '#2C3B37')
    with c.soft(5):                                       # 擦了又擦，留下几道灰印子，但一个字都没有
        for i in range(8):
            y = h * (.30 + i * .088)
            c.stroke([(w * .08, y + 5 * (i % 2)), (w * .5, y - 3), (w * .93, y + 4 - 5 * (i % 2))], 6, 6, al('#C4D2C8', .13), 12)
    with c.soft(2.5):                                     # 底边沾的粉
        c.rect(0, h - 5, w, h, al('#F4F1E8', .42))
        for i in range(9):
            c.ell(w * (i + .5) / 9, h - 3, 7 + 3 * (i % 3), 4 + 1.5 * (i % 2), al('#F4F1E8', .30))
    c.text(9, 20, '今晚的新菜：', 'kuaile', 18.5, '#FBF3DC', 'lm')


def chalkdust(c):
    w, h = c.w, c.h
    c.vgrad(0, 0, w, h, '#FCFAF4', '#EDE8E2')
    rg = random.Random(9)
    for _ in range(90):
        c.ell(rg.uniform(0, w), rg.uniform(0, h), rg.uniform(.5, 1.5), rg.uniform(.4, 1.0), rg.choice(('#FFFFFF', '#E2DCDA', '#F6E7B8', '#F3D3CE')))


# ------------------------------------------------------------------ 吧台上方：木檐、手写菜单、吊灯

MENU = [('鲸吞大碗', '九百八', RED), ('深夜酱油拉面', '七百八', INK), ('豚骨拉面', '八百二', INK), ('味噌拉面', '八百二', INK), ('溏心蛋', '一百二', INK), ('叉烧小碟', '四百六', INK),
        ('煎饺五只', '三百二', INK), ('凉拌海带丝', '一百五', RED), ('加面', '一百', INK), ('凉拌黄瓜', '二百四', INK), ('冰汽水', '二百', INK), ('热乌龙茶', '一百八', INK)]


def slip(c, i):
    n, p, col = MENU[i]
    w, h = c.w, c.h
    c.rect(0, 0, w, h, ('#FBF0D2', '#F6E6C0', '#FFF6E0')[i % 3])
    c.mottle(i, .05, 8, (8, 24), '#FFFFFF', '#C9A060')
    c.rect(0, 0, w, 6, RED if col == RED else NAVY)
    s = min(27, (h * .66) / len(n) / 1.05)
    c.vtext(w / 2, 14, n, 'brush' if i % 2 == 0 else 'zhimang', s if i % 2 == 0 else s * 1.12, col, 1.02 if i % 2 == 0 else .94)
    c.vtext(w / 2, h * .76, p, 'brush', 13, '#8A5A3A', 1.02)


def above(K):
    b, r, sw = K.b, K.r, K.sw
    with b.into('Ceiling'):
        b.put(floor(X0, X1, .1, D, H, .6, up=False), Tile('M_Ramen_WoodD', 1.8, world=True, jit=False))
        for y in (1.2, 2.3, 4.4, 5.6):
            b.put(box(X1 - X0, .14, .16, .012, 'tlr', n=(10, 1, 1)), K.WD, (X0 + X1) / 2, y, H - .16)
        for i in range(13):
            b.put(box(.05, D - .1, .05, .006, 'tfk', n=(1, 8, 1)), K.WD, X0 + .35 + i * (X1 - X0 - .7) / 12, D / 2, H - .055)
        for p, q in (((X0, .1), (X0, D)), ((X0, D), (X1, D)), ((X1, D), (X1, .1)), ((X1, .1), (X0, .1))):
            trim(b, p, q, H - .13, .07, .13, K.WD, .012, 'kt')
        inn = sw('#FFE3A0')
        for i, x in enumerate((.40, 1.60, 2.80, 4.00)):
            pendant(K, x, 3.02, 1.92, H, K.nv, inn, K.BULB, r=.20, h=.17, style='cone', cap=K.ink, seg=18)
            beam(K, x, 3.02, 1.02, 1.925, .60, 'M_Ramen_Beam')
        # 短边和入口：纸灯笼
        for x, y, z, k in ((-1.36, 4.60, 1.98, 1.0), (-1.55, 1.75, 2.12, 1.25), (2.6, 1.35, 2.18, 1.25)):
            with b.at(x, y, z, k=k, name='纸灯笼'):
                b.put(lathe([(.09, 0), (.15, .05), (.185, .14), (.185, .24), (.15, .33), (.09, .38)], 16, crease=80), K.S.cell('lantern', 200, 100, lantern).on('M_Ramen_Lamp'))
                for zz in (-.02, .375):
                    b.put(cyl(.095, .03, 14, .004, bottom=True), K.ink, 0, 0, zz)
                b.put(tube([(0, 0, .40), (0, 0, (H - z) / k)], .005, 4, False), K.ink)
    # 木檐：挂一排手写菜单条
    with b.at(2.0, 3.92, 0, name='木檐'):
        W, z0 = 6.18, 2.40
        b.put(box(W, .10, .10, .014, 'r', n=(10, 1, 1)), K.WD, 0, 0, z0)
        b.put(box(W, .05, .05, .010, 'r', n=(10, 1, 1)), K.WD, 0, 0, 3.06)
        for i in range(5):
            b.put(box(.08, .08, H - z0, .010, 'bt'), K.WD, -W / 2 + .06 + i * (W - .12) / 4, 0, z0)
        rg = random.Random(3)
        n = len(MENU)
        for i in range(n):
            x = -W / 2 + .36 + i * (W - .72) / (n - 1)
            if any(abs(x - (-W / 2 + .06 + q * (W - .12) / 4)) < .13 for q in range(5)):
                x += .16 if i < n / 2 else -.16
            b.put(box(.185, .006, .58, 0, ''), {'f': K.cell('slip%d' % i, 46, 148, lambda c, k=i: slip(c, k)), '*': sw(PAPER)}, x, -.056, 2.475, ry=rg.uniform(-1.6, 1.6))


def lantern(c):
    c.vgrad(0, 0, c.w, c.h, '#FFEFC0', '#FFD68A')
    for i in range(1, 9):
        c.line([(0, i * c.h / 9), (c.w, i * c.h / 9)], '#E9A85C', 1.4)
    for x in (.0, .5, 1.0):
        c.text(c.w * x, c.h / 2, '鲸', 'brush', 46, '#B8382C')


def layout(K):
    r = K.r
    r.spawn('main', 0, 1.30, 0)
    r.spot('ramen_order', 'shop', '吧台点单', 2.20, 2.62, 0)
    r.spot('ramen_menu', 'board', '手写菜单', 2.20, 1.85, 0)
    r.stand(2.20, 4.62, 180, 'work', 'staff')
    r.stand(3.30, 5.85, 0, 'work', 'staff')
    r.stand(-2.05, 1.30, 180, 'queue', 'student')
    r.stand(3.30, 1.35, 300, 'chat', 'adult')
    r.stand(2.70, 1.05, 60, 'chat', 'adult')
    r.stand(-2.30, 2.75, 90, 'phone', 'student')
    r.stand(4.55, 1.75, 270, 'stand', 'any')
    N = [(0, 0), (0, 1.30), (1.3, 1.75), (2.9, 1.75), (4.2, 1.70), (-1.6, 1.75), (-2.25, 3.2), (-2.28, 4.8), (-2.05, 6.0), (-2.30, 5.45)]
    E = [(0, 1, 1.4), (1, 2, 1.4), (2, 3, 1.4), (3, 4, 1.2), (1, 5, 1.4), (5, 6, 1.0), (6, 7, .8), (7, 9, .8), (9, 8, .8)]
    r.walk(N, E)
    for x in (.40, 1.60, 2.80, 4.00):
        r.lamp(x, 3.02, 1.90, '#FFCB74', 3.2, 'indoor')
    for x, y, z, g in ((-1.36, 4.60, 2.1, 3.0), (-1.55, 1.75, 2.3, 3.0), (2.6, 1.35, 2.35, 3.2), (3.4, 6.2, 1.95, 3.0), (.9, 6.3, 2.2, 3.0)):
        r.lamp(x, y, z, '#FFCB74', g, 'lantern' if x < 0 or y < 2 else 'indoor')
    r.sound('indoor', 1.5, 4.0, 1.4, 8)
    r.area('吧台', 2.0, 2.7, 6.2, 1.2)
    r.area('开放厨房', 2.2, 5.4, 5.6, 3.0)
    r.area('墙边两座', -1.9, 4.6, 1.8, 2.2)
    r.area('门口', 0, .9, 4.0, 1.6)
    r.cam('door', (.35, .50, 1.6), (1.75, 5.6, 1.62), 76)
    r.cam('bar', (4.55, 1.55, 1.6), (.2, 5.3, 1.35), 74)
    r.cam('seat', (-2.35, 2.55, 1.6), (3.0, 5.6, 1.35), 74)
    r.cam('wall', (1.05, 1.45, 1.6), (-3.0, 3.8, 1.50), 72)
    r.cam('entry', (-1.95, 5.35, 1.6), (.8, .2, 1.15), 74)
    r.cam('kitchen', (2.2, 2.55, 1.6), (3.0, 7.0, 1.35), 72)
