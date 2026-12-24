# -*- coding: utf-8 -*-
"""三点咖啡 3AM COFFEE：深绿加木，吧台、烘豆机、黑板菜单、停在三点的钟。"""
import math
import random

import food
import kit
from kit import (G, Tile, archpoly, arcpts, ball, bar, box, card, cyl, disc, floor, frame, lathe, lerp, loft, prism, rrect, sheet, slab, smooth_path, soft, text3d, tube, wall)
from paint import al, cool, fontpath, hx, mat, mix, rgb, tone
from props import (Kit, arcshell, board, books, bookstack, bottle, bulbs, casing, crate, cup, curtain, door_jamb, fluted, jar, leafcard, mat_rug, outside, pendant, pic, plant, pot, pothos, shell, spot, steam, swing_doors, track, trim, wainscot, window, wire, L_LONG)

sin, cos, pi, tau = math.sin, math.cos, math.pi, math.tau
GREEN, GREEN_D, GREEN_L = '#3B6350', '#274639', '#5B8A70'
CREAM, BRASS, LEATHER, INK, PAPER = '#F6EBD4', '#E0B45C', '#B96A3C', '#2B3432', '#F8F0DE'
X0, X1, D, H = -4.0, 8.0, 9.1, 3.5


def build():
    K = Kit('cafe', 'Cafe', '三点咖啡 3AM COFFEE', 303)
    kit.QS = .80
    food.Q = .80
    b, r, sw = K.b, K.r, K.sw
    mat('M_Cafe_Props', 'opaque', '#FFFFFF', '#C3B8DA', tex='cafe_atlas.png')
    mat('M_Cafe_Sign', 'sign', '#FFFFFF', '#EFE6F2', tex='cafe_glow.png', night=1.4)
    mat('M_Cafe_Lamp', 'lamp', '#FFF4DA', '#FBE3BC', tex='cafe_glow.png', night=2.2)
    mat('M_Cafe_Floor', 'ground', '#C2946C', '#97778A', tex='floor_herring.png')
    mat('M_Cafe_Walnut', 'opaque', '#94603F', '#754C54', tex='wood.png')
    mat('M_Cafe_Oak', 'opaque', '#D8A26C', '#B28586', tex='wood.png')
    mat('M_Cafe_Plaster', 'opaque', '#F7ECD6', '#E4D6D4', tex='plaster.png')
    mat('M_Cafe_Green', 'opaque', '#4A7863', '#426E64', tex='plaster.png')
    mat('M_Cafe_Tile', 'opaque', '#5F977B', '#4F7F7F', tex='tile_kit.png')
    WAL, OAK = Tile('M_Cafe_Walnut', 1.5, 1.5), Tile('M_Cafe_Oak', 1.4, 1.4)
    PLA = Tile('M_Cafe_Plaster', 2.4, 2.4, grain='none', jit=False)
    GRN = Tile('M_Cafe_Green', 2.4, 2.4, grain='none', jit=False)
    TIL = Tile('M_Cafe_Tile', .52, .52, grain='none', jit=False)
    FLO = Tile('M_Cafe_Floor', 1.15, 1.15, world=True, jit=False, ang=45)
    GLS = Tile('M_Glass', 1, 1, jit=False)
    brass, green, greend = sw(BRASS, hi='#FFF0B8'), sw(GREEN), sw(GREEN_D)
    LAMP = K.S.sw('#FFE9B0', k=.03, mat='M_Cafe_Lamp')
    K.GLO = K.S.sw('#FFEBB6', k=.03)  # 固定在墙上柜里的小灯，走招牌材质
    K.WAL, K.OAK, K.brass, K.GLS, K.LAMP, K.green = WAL, OAK, brass, GLS, LAMP, green

    # ---------------------------------------------------------------- 房子
    door, small, big = (-.86, .86, 0, 2.36), (-3.35, -1.55, 1.0, 2.6), (1.45, 7.55, .52, 2.8)

    def inner(n):
        up = PLA if n == 'right' else GRN
        return [(0, 1.1, green), (1.1, H, up)]
    with b.bright(0.25):
        shell(K, X0, X1, D, H, [door, small, big], inner, greend, floor_paint=FLO, fstep=.6, step=.6)
    pave = K.cell('pave', 300, 130, paving)
    outside(K, X0, X1, H, pave)
    fw = sw('#2F5245')
    casing(K, *door, fw, sill=False)
    casing(K, *small, fw, sillp=WAL)
    casing(K, *big, fw, sillp=WAL)
    door_jamb(K, door[0], door[1], door[3], fw, sill=brass)
    window(K, *small, fw, GLS, cols=2, rows=1, top=.36)
    window(K, *big, fw, GLS, cols=4, rows=1, top=.42)
    swing_doors(K, .81, 2.29, fw, GLS, hp=brass, kick=brass, panel=greend, bottom=.42, cols=1, stile=.10, mid=0)
    r.door('cafe', '出门', 0, 0, 180, 1.6)
    # 踢脚走通，腰线和墙裙芯板让开吧台和窗洞
    for p, q in (((X0, .1), (X0, D)), ((X0, D), (-1.05, D)), ((4.98, D), (X1, D)), ((X1, D), (X1, .1)), ((X1, .1), (.95, .1)), ((-.95, .1), (X0, .1))):
        trim(b, p, q, 0, .022, .13, WAL)
    pan = sw('#44705C')
    for p, q, z1 in (((X0, .1), (X0, D), .99), ((X0, D), (-1.05, D), .99), ((4.98, D), (X1, D), .99), ((X1, D), (X1, .1), .99), ((X1, .1), (big[1] + .10, .1), .99), ((big[0] - .10, .1), (.95, .1), .99),
                     ((-.95, .1), (small[1] + .10, .1), .99), ((small[0] - .10, .1), (X0, .1), .99)):
        trim(b, p, q, 1.08, .035, .05, WAL, .01)
        wainscot(b, p, q, .22, z1, pan, .66)
    with b.into('Ceiling'):
        ceiling(K, PLA, WAL, brass, LAMP)

    bar_area(K, TIL, WAL, OAK)
    roaster_nook(K)
    lounge(K)
    tables(K)
    entry(K)
    layout(K)
    return K


# ------------------------------------------------------------------ 贴图

def paving(c):
    c.rect(0, 0, c.w, c.h, '#B9B2BA')
    rg = random.Random(1)
    for j in range(5):
        x = -20 if j % 2 else 0
        while x < c.w:
            w = rg.uniform(38, 60)
            c.panel(x + 1, j * 26 + 1, x + w - 1, j * 26 + 25, tone('#D9D2D6', rg.uniform(-.04, .03)), 2)
            x += w


def chalk_bg(c, seed):
    c.rect(0, 0, c.w, c.h, '#2C3B37')
    rg = random.Random(seed)
    with c.soft(9):
        for _ in range(16):
            x, y = rg.uniform(0, c.w), rg.uniform(0, c.h)
            c.stroke([(x - 60, y + 10), (x, y), (x + 70, y - 12)], 6, 6, al('#9FB5A8', .16), 30)


CH, CHY, CHP, CHB = '#F6F1E2', '#FFE08A', '#FFB4AC', '#A8DCEB'


def chalk_menu(c, title, en, rows, seed, doodle):
    chalk_bg(c, seed)
    w, h = c.w, c.h
    c.text(w * .5, 27, title, 'kuaile', 32, CHY)
    c.text(w * .5, 51, en, 'kuaile', 13, al(CH, .8), sp=3)
    c.line([(26, 64), (w * .5 - 14, 65), (w - 26, 63)], al(CH, .8), 1.6)
    c.star(w * .5, 64, 6, CHY)
    y = 88
    dy = (h - 104) / len(rows)
    for i, (n, p) in enumerate(rows):
        yy = y + dy * i
        c.text(26, yy, n, 'kuaile', 21, CH, 'lm')
        c.text(w - 26, yy, p, 'kuaile', 21, CHY, 'rm')
        a, z = 34 + len(n) * 21.5, w - 34 - len(p) * 13
        x = a
        while x < z:
            c.ell(x, yy + 5, 1, 1, al(CH, .5))
            x += 8
    doodle(c)


def chalk_special(c):
    chalk_bg(c, 5)
    w, h = c.w, c.h
    c.rect(9, 9, w - 9, h - 9, None, 10, al(CH, .65), 1.6)
    c.text(w * .60, 48, '凌晨三点特调', 'kuaile', 45, CHY, maxw=w * .62)
    c.text(w * .60, 80, '3AM SPECIAL', 'kuaile', 18, CHP, sp=4)
    for i, t in enumerate(('冷萃打底 · 蝶豆花 · 海盐奶盖', '杯底沉着一颗小星星糖')):
        c.text(w * .60, 114 + i * 25, t, 'longcang', 23, CH, maxw=w * .62)
    c.text(w * .60, 182, '喝完，就不怕三点了', 'kuaile', 24, CHB, maxw=w * .60)
    c.line([(w * .33, 199), (w * .87, 198)], CHB, 1.6)
    c.text(w * .60, 232, '680', 'kuaile', 44, CHY)
    c.text(w * .75, 240, 'token', 'kuaile', 17, CH, 'lm')
    # 杯子：夜空渐变
    x, y = w * .16, h * .55
    c.poly([(x - 41, y - 66), (x + 41, y - 66), (x + 31, y + 84), (x - 31, y + 84)], CH)
    c.vgrad(x - 33, y - 30, x + 33, y + 20, '#5E6FC0', '#8FA8E8')
    c.vgrad(x - 32, y + 20, x + 32, y + 78, '#8FA8E8', '#39407E')
    c.poly([(x - 41, y - 66), (x - 38, y - 66), (x - 28, y + 82), (x - 32, y + 84)], '#2C3B37')
    c.poly([(x + 41, y - 66), (x + 38, y - 66), (x + 28, y + 82), (x + 32, y + 84)], '#2C3B37')
    c.ell(x, y - 40, 36, 13, '#FFFDF4')
    c.ell(x - 15, y - 46, 16, 9, '#FFFFFF')
    c.ell(x + 14, y - 45, 17, 9, '#FFFFFF')
    c.star(x + 3, y + 58, 11, CHY)
    c.star(x - 12, y + 6, 4, '#FFFFFF')
    c.star(x + 13, y + 30, 3.4, '#FFFFFF')
    c.line([(x + 14, y - 96), (x + 6, y - 40)], CHP, 5)
    c.moon(x - 34, y - 92, 14, CHY, '#30403B')
    c.star(x + 40, y - 98, 6, CH)
    c.star(x + 56, y - 76, 4, CHY)


def clockface(c, style, bg, ink, seed=0):
    w = c.w
    m = w / 2
    c.rect(0, 0, w, w, bg)
    c.ell(m, m, m * .97, m * .97, tone(bg, .02))
    with c.soft(3):
        c.ell(m, m + m * .15, m * .7, m * .7, al('#FFFFFF', .35))
    for i in range(60):
        a = tau * i / 60
        l = .10 if i % 5 == 0 else .045
        if style == 'dot':
            if i % 5 == 0:
                c.ell(m + sin(a) * m * .80, m - cos(a) * m * .80, 4 if i % 15 else 6, None, ink)
        elif style != 'num' or i % 5:
            c.line([(m + sin(a) * m * .90, m - cos(a) * m * .90), (m + sin(a) * m * (.90 - l), m - cos(a) * m * (.90 - l))], ink, 3 if i % 5 == 0 else 1.2)
    if style in ('num', 'roman'):
        lab = ['12', '1', '2', '3', '4', '5', '6', '7', '8', '9', '10', '11'] if style == 'num' else ['XII', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI']
        for i, t in enumerate(lab):
            a = tau * i / 12
            c.text(m + sin(a) * m * .70, m - cos(a) * m * .70, t, 'xiaowei', 15 if style == 'num' else 11, ink)
    if style == 'moon':
        c.moon(m, m + m * .36, 11, '#F2C75C', bg)
        c.star(m - 22, m + 18, 4, '#F2C75C')
        c.star(m + 20, m + 26, 3, '#F2C75C')


def poster(c, k):
    w, h = c.w, c.h
    if k == 0:
        c.vgrad(0, 0, w, h, '#22355F', '#6C6FB0')
        c.ell(w / 2, h * .33, 34, 34, '#FFE6A6')
        c.ell(w / 2 - 9, h * .30, 5, 5, '#F4CF86')
        c.ell(w / 2 + 12, h * .37, 7, 7, '#F4CF86')
        for i in range(16):
            c.star((i * 53) % w, (i * 37) % (h * .55), 2.4, '#FFFFFF')
        c.cup(w / 2, h * .66, 36, '#FFFFFF', al('#FFFFFF', .8))
        c.text(w / 2, h * .90, '醒着的人，都有一杯', 'kuaile', 15, '#FFF3D4', maxw=w - 16)
    elif k == 1:
        c.rect(0, 0, w, h, '#F4E6C8')
        for i, (cc, t) in enumerate((('#3A221B', '浓缩'), ('#7A4A30', '美式'), ('#B98458', '拿铁'), ('#E3C39C', '欧蕾'))):
            x, y = w * (.29 + .42 * (i % 2)), h * (.27 + .36 * (i // 2))
            c.ell(x, y, 25, 25, '#FFFFFF')
            c.ell(x, y, 20, 20, cc)
            c.arc(x + 25, y, 7, 8, -90, 90, '#FFFFFF', 4)
            c.text(x, y + 37, t, 'kuaile', 14, '#5A4032')
        c.text(w / 2, h * .925, '一图看懂苦到什么程度', 'kuaile', 13, '#8A5A3C', maxw=w - 14)
    elif k == 2:
        c.rect(0, 0, w, h, '#E9785C')
        c.rect(8, 8, w - 8, h - 8, '#F6EBD4', 3)
        c.text(w / 2, h * .16, '咖啡豆产地', 'xiaowei', 19, '#7A3E2C')
        for i, (x, y, rr) in enumerate(((.33, .42, 21), (.62, .36, 17), (.60, .62, 23), (.36, .70, 14))):
            c.ell(w * x, h * y, rr, rr * .72, ('#8FB59A', '#E8B45E', '#D98A6A', '#86A9C6')[i])
            c.ell(w * x, h * y, 7, 4.6, '#6A4030')
            c.arc(w * x, h * y, 5, 1.4, 10, 170, '#F6EBD4', 1)
        c.text(w / 2, h * .90, 'ORIGIN MAP', 'xiaowei', 12, '#7A3E2C', sp=2)
    else:
        c.rect(0, 0, w, h, '#DDE8D8')
        for i in range(5):
            c.leaf(w * .5, h * .72, h * .42, 24, -150 + i * 30, ('#4E8A66', '#6FA67C')[i % 2], '#CFE4C2')
        c.rect(w * .36, h * .70, w * .64, h * .84, '#C9745A', 5)
        c.text(w / 2, h * .92, '慢一点也没关系', 'longcang', 17, '#355446', maxw=w - 16)


def sleeve(c, k):
    w = c.w
    pal = [('#2B4C7E', '#F2C14E', '深夜电台'), ('#E46E5A', '#FFF0DC', '樱花 B 面'), ('#2F5A48', '#EBD9A8', '雨天录音'), ('#F2D06B', '#5A4632', '晒太阳'), ('#7A5BA6', '#F7C6DA', '潮汐'), ('#F4EFE6', '#33485F', '白噪音')][k]
    c.rect(0, 0, w, w, pal[0])
    if k == 0:
        c.ell(w * .5, w * .44, 26, 26, pal[1])
        for i in range(4):
            c.arc(w * .5, w * .44, 32 + i * 7, 32 + i * 7, 200, 340, al(pal[1], .8), 2)
    elif k == 1:
        for i in range(5):
            a = tau * i / 5 - pi / 2
            c.ell(w / 2 + cos(a) * 16, w * .42 + sin(a) * 16, 12, 12, pal[1])
        c.ell(w / 2, w * .42, 6, 6, '#F2C14E')
    elif k == 2:
        for i in range(16):
            x = 6 + (i * 29) % (w - 12)
            c.line([(x, 8 + (i * 17) % 40), (x - 5, 24 + (i * 17) % 40)], pal[1], 2)
    elif k == 3:
        c.ell(w * .5, w * .42, 20, 20, '#FFFFFF')
        for i in range(12):
            a = tau * i / 12
            c.line([(w / 2 + cos(a) * 25, w * .42 + sin(a) * 25), (w / 2 + cos(a) * 34, w * .42 + sin(a) * 34)], '#FFFFFF', 3)
    elif k == 4:
        for i in range(5):
            c.line(c.curve([(0, 20 + i * 11), (w * .3, 14 + i * 11), (w * .7, 28 + i * 11), (w, 20 + i * 11)]), pal[1], 3)
    else:
        for i in range(9):
            hh = [8, 20, 34, 18, 42, 26, 38, 14, 22][i]
            c.rect(12 + i * 8.6, w * .44 - hh / 2, 17 + i * 8.6, w * .44 + hh / 2, pal[1], 2)
    c.text(w / 2, w * .84, pal[2], 'xiaowei', 15, pal[1], maxw=w - 10)


def vinyl(c):
    w = c.w
    m = w / 2
    c.rect(0, 0, w, w, '#23222B')
    for i in range(9):
        c.ell(m, m, m * (.96 - i * .065), None, None, al('#5A586A', .7), 1)
    c.poly([(m, m), (m + m * .9, m - m * .35), (m + m * .75, m - m * .62)], al('#8F8CA8', .45))
    c.poly([(m, m), (m - m * .9, m + m * .35), (m - m * .75, m + m * .62)], al('#8F8CA8', .45))
    c.ell(m, m, m * .34, None, '#E9785C')
    c.text(m, m - 9, '三点', 'xiaowei', 13, '#FFF0DC')
    c.ell(m, m, 2.5, None, '#FFF0DC')


def beans(c):
    c.rect(0, 0, c.w, c.h, '#4A2C20')
    rg = random.Random(3)
    for i in range(150):
        x, y, a = rg.uniform(-4, c.w + 4), rg.uniform(-4, c.h + 4), rg.uniform(0, 3.14)
        col = rg.choice(['#6B4230', '#7B4D37', '#5C3727', '#8A5A40'])
        P = [(x + cos(t) * 6 * cos(a) - sin(t) * 4 * sin(a), y + cos(t) * 6 * sin(a) + sin(t) * 4 * cos(a)) for t in [tau * q / 14 for q in range(14)]]
        c.poly(P, col)
        c.line([(x - 5 * cos(a), y - 5 * sin(a)), (x + 5 * cos(a), y + 5 * sin(a))], '#38201A', 1.2)


def bag_label(c, k):
    col, n, en = [('#E9785C', '日出', 'SUNRISE'), ('#3B6350', '老街', 'OLD TOWN'), ('#E8B45E', '海雾', 'SEA MIST'), ('#5B6FA8', '三点', '3AM')][k]
    w, h = c.w, c.h
    c.rect(0, 0, w, h, '#D9B98C')
    c.mottle(k, .05, 12, (6, 20), '#FFFFFF', '#8A5A30')
    c.rect(w * .12, h * .22, w * .88, h * .82, PAPER, 3)
    c.rect(w * .12, h * .22, w * .88, h * .42, col, 3)
    c.text(w / 2, h * .32, en, 'xiaowei', 10, '#FFFFFF', maxw=w * .7)
    c.text(w / 2, h * .57, n, 'xiaowei', 22, INK)
    c.text(w / 2, h * .73, '中烘 · 200g', 'sans', 8, '#6A5A4E')


def latte(c, k):
    w = c.w
    c.rect(0, 0, w, w, '#9A6440')
    c.ell(w / 2, w / 2, w * .46, None, '#A9714A')
    m = w / 2
    if k == 0:
        c.heart(m, m - 1, 17, '#FFF3E0')
        c.arc(m, m, 22, 22, 20, 160, '#FFF3E0', 2.4)
    elif k == 1:
        for i in range(5):
            c.arc(m, m + 12 - i * 6, 18 - i * 3, 9 - i, 180, 360, '#FFF3E0', 3)
        c.line([(m, m - 20), (m, m + 18)], '#FFF3E0', 2)
    else:
        c.rect(0, 0, w, w, '#4A2A1E')
        c.ell(m, m, w * .44, None, '#5A3424')


def machine_panel(c):
    w, h = c.w, c.h
    c.vgrad(0, 0, w, h, '#F7F3EA', '#C9C3CF')
    c.rect(6, 6, w - 6, h - 6, None, 6, '#A79FB4', 1.4)
    for i, x in enumerate((w * .17, w * .83)):
        c.ell(x, h * .5, 19, None, '#5B5A6A')
        c.ell(x, h * .5, 16, None, '#FFFDF6')
        for q in range(9):
            a = math.radians(-220 + q * 32)
            c.line([(x + cos(a) * 14, h * .5 + sin(a) * 14), (x + cos(a) * 11, h * .5 + sin(a) * 11)], INK, 1)
        a = math.radians(-60 - i * 40)
        c.line([(x, h * .5), (x + cos(a) * 11, h * .5 + sin(a) * 11)], '#E4503E', 2)
    for g in range(2):
        for i in range(4):
            x = w * (.34 + g * .20) + i * 13
            c.ell(x, h * .5, 5, None, ('#6FC0A0', '#F2C14E', '#FFFFFF', '#E9785C')[i], '#8C8799', 1)
    c.text(w * .5, h * .20, '3AM', 'xiaowei', 13, GREEN)


def rug_round(c):
    w = c.w
    m = w / 2
    c.rect(0, 0, w, w, '#C96F4C')
    c.ell(m, m, m * .99, None, '#C96F4C')
    c.ell(m, m, m * .90, None, '#F0DDB8')
    c.ell(m, m, m * .83, None, '#3F6B57')
    for i in range(24):
        a = tau * i / 24
        c.leaf(m + cos(a) * m * .52, m + sin(a) * m * .52, m * .27, m * .10, math.degrees(a), '#E9C98E')
    c.ell(m, m, m * .47, None, '#F0DDB8')
    c.ell(m, m, m * .40, None, '#C96F4C')
    c.moon(m, m, m * .22, '#F6D98E', '#C96F4C')
    for i in range(6):
        a = tau * i / 6 + .3
        c.star(m + cos(a) * m * .30, m + sin(a) * m * .30, 5, '#F6E6C4')
    c.mottle(2, .05, 30, (8, 30))


def doormat(c):
    c.rect(0, 0, c.w, c.h, '#6D5646')
    c.rect(6, 6, c.w - 6, c.h - 6, None, 2, '#C9A877', 2.2)
    c.text(c.w / 2, c.h * .42, '请进', 'kuaile', 34, '#F0DDB8')
    c.text(c.w / 2, c.h * .74, '灯一直亮着', 'kuaile', 15, '#D9BC8A')


def tuft(c):
    w, h = c.w, c.h
    c.vgrad(0, 0, w, h, tone(LEATHER, .05), tone(LEATHER, -.05))
    nx, ny = 8, 3
    dx, dy = w / nx, h / ny
    for j in range(-1, ny + 1):
        for i in range(-1, nx + 1):
            x, y = (i + (.5 if j % 2 else 0)) * dx, (j + .5) * dy
            for s in (-1, 1):
                c.line(c.curve([(x, y), (x + s * dx * .25, y + dy * .54), (x + s * dx * .5, y + dy)], 4), al('#7E4222', .75), 2.2)
                c.line(c.curve([(x + 2, y + 2), (x + s * dx * .25 + 2, y + dy * .54), (x + s * dx * .5 + 2, y + dy)], 4), al('#E59A68', .5), 1.1)
    for j in range(ny):
        for i in range(-1, nx + 1):
            x, y = (i + (.5 if j % 2 else 0)) * dx, (j + .5) * dy
            c.ell(x, y, 3.4, None, '#8C4B28')
            c.ell(x - .8, y - .9, 1.4, None, '#E8A070')


def cane(c):
    c.rect(0, 0, c.w, c.h, '#E7C184')
    n = 8
    p = c.w / n
    for i in range(-n, 2 * n):
        c.line([(i * p, 0), (i * p + c.h, c.h)], '#C08E4E', 1.6)
        c.line([(i * p, c.h), (i * p + c.h, 0)], '#C08E4E', 1.6)
        c.line([(i * p + p / 2, 0), (i * p + p / 2, c.h)], '#F6DCA6', 1.4)
        c.line([(0, i * p + p / 2), (c.w, i * p + p / 2)], '#F6DCA6', 1.4)


def sack(c, k):
    """左半是印字的正面，右半是光麻布。"""
    c.rect(0, 0, c.w, c.h, '#CDAE82')
    for i in range(0, c.w, 4):
        c.line([(i, 0), (i, c.h)], al('#A98758', .35), .8)
    for i in range(0, c.h, 4):
        c.line([(0, i), (c.w, i)], al('#F0DCB4', .4), .8)
    t = (('埃塞俄比亚', '生豆 60 公斤'), ('云南保山', '生豆 30 公斤'), ('危地马拉', '生豆 60 公斤'))[k]
    col = ('#7A3E2C', '#2F5A48', '#33485F')[k]
    w = c.w / 2
    c.ell(w / 2, c.h * .30, 19, 13, col)
    c.arc(w / 2, c.h * .30, 13, 4, 200, 340, '#CDAE82', 2.4)
    c.text(w / 2, c.h * .56, t[0], 'sansk', 17, col, maxw=w * .7)
    c.text(w / 2, c.h * .72, t[1], 'sansb', 11, col, maxw=w * .7)


def neon(c):
    w, h = c.w, c.h
    c.vgrad(0, 0, w, h, '#1E3A30', '#17302A')
    P = '#FFC46B'
    Q = '#FFF6DE'
    with c.soft(8):
        c.ell(w * .17, h * .5, 42, 42, al('#FFB04A', .55))
        c.text(w * .62, h * .40, '醒着的人，', 'kuaile', 40, al('#FF9F6A', .9))
        c.text(w * .64, h * .72, '都有咖啡。', 'kuaile', 40, al('#FF9F6A', .9))
    c.moon(w * .17, h * .5, 32, P, '#1B352C')
    c.star(w * .245, h * .40, 9, Q)
    for col, st in ((P, 3.2), (Q, 0)):
        c.text(w * .62, h * .40, '醒着的人，', 'kuaile', 40, '#FFF1D0', st=st, sf='#FF9152')
        c.text(w * .64, h * .72, '都有咖啡。', 'kuaile', 40, '#FFF1D0', st=st, sf='#FF9152')
    c.rect(2, 2, w - 2, h - 2, None, 8, '#3F6B57', 2)


def pos_screen(c):
    c.vgrad(0, 0, c.w, c.h, '#E9F6EE', '#CFE9DA')
    c.rect(0, 0, c.w, 13, GREEN)
    c.text(c.w / 2, 7, '三点咖啡', 'sansb', 8, '#FFFFFF')
    for i in range(6):
        x, y = 5 + (i % 3) * 29, 18 + (i // 3) * 23
        c.rect(x, y, x + 25, y + 19, ('#F8D8C4', '#FBE6B4', '#D5E8C8')[i % 3], 3)
        c.cup(x + 11, y + 9, 7, ('#B96A3C', '#8A5A3E', '#3B6350')[i % 3])
    c.rect(5, c.h - 14, c.w - 5, c.h - 4, '#E9785C', 3)
    c.text(c.w / 2, c.h - 9, '合计 680', 'sansb', 7, '#FFFFFF')


# ------------------------------------------------------------------ 天花

def ceiling(K, PLA, WAL, brass, LAMP):
    b, sw = K.b, K.sw
    b.put(floor(X0, X1, .1, D, H, .6, up=False), Tile('M_Cafe_Plaster', 2.4, world=True, jit=False))
    for y in (1.7, 3.55, 5.4):
        b.put(box(X1 - X0, .16, .17, .012, 'tlr', n=(16, 1, 1)), WAL, (X0 + X1) / 2, y, H - .17)
    for p, q in (((X0, .1), (X0, D)), ((X0, D), (X1, D)), ((X1, D), (X1, .1)), ((X1, .1), (X0, .1))):
        trim(b, p, q, H - .10, .09, .10, sw('#2F5245'), .02, 'kt')
        trim(b, p, q, H - .15, .045, .05, sw('#2F5245'), 0, 'kt')
    dome = sw('#35604F')
    inn = sw('#FFE7A8')
    for x, y, z in ((2.4, 3.9, 1.92), (7.35, 4.6, 1.72), (-2.35, 4.6, 2.46)):
        pendant(K, x, y, z, H, dome, inn, LAMP, r=.23, h=.18, cap=brass)
    for x in (2.0, 3.25, 4.5):
        pendant(K, x, .62, 1.96, H, brass, inn, LAMP, r=.12, h=.17, style='cone', cap=brass, seg=14)
    pendant(K, 6.75, 1.55, 1.86, H, dome, inn, LAMP, r=.20, h=.17, cap=brass)
    # 吊扇
    with b.at(-.1, 4.5, 0, name='吊扇'):
        b.put(cyl(.07, .04, 12, .01, top=False, bottom=True), brass, z=H - .04)
        b.put(tube([(0, 0, H - .04), (0, 0, 3.08)], .016, 8, False), brass)
        with b.into('A_Fan', (0, 0, 3.0)):
            b.put(cyl(.10, .10, 14, .02, bottom=True), brass, z=2.98)
            b.put(ball(.075, .075, .06, 12, 5, z1=0), LAMP, z=2.985)
            for i in range(4):
                with b.at(0, 0, 3.02, face=180 + 90 * i):
                    b.put(box(.05, .12, .012, .003), brass, 0, -.14, 0)
                    b.put(slab(rrect(.13, .56, .05, 3), .012, .003, bottom=True), WAL, 0, -.45, 0, ry=9)
    K.r.mover('A_Fan', 'turn', [0, 1, 0], 360, 4.5, 'loop')
    # 吧台前的轨道灯
    track(K, -.6, 4.6, 6.1, H, sw('#2B2A33'))
    for x in (-.2, 1.0, 2.2, 3.4, 4.4):
        spot(K, x, 6.1, H - .02, sw('#2B2A33'), LAMP, yaw=0, tilt=48)


# ------------------------------------------------------------------ 吧台

def cup_simple(K, x, y, z, col, r=.036, h=.058, hang=0, seg=8):
    cup(K, x, y, z, col, r, h, hang=hang, lite=True)


def espresso(K, x, y, z, face=180):
    """双头意式咖啡机，正面是冲煮头。"""
    b, sw, brass = K.b, K.sw, K.brass
    st, dk, body = sw('#D9D6DF', hi='#FFFFFF'), sw('#3A3843'), sw('#F3EEE2')
    with b.at(x, y, z, face=face, name='咖啡机'):
        W = .98
        for sx in (-1, 1):
            for sy in (-1, 1):
                b.put(cyl(.022, .05, 8, 0, top=False), dk, sx * .40, sy * .2)
        b.put(box(W, .54, .085, .012), st, 0, 0, .05)
        b.put(box(W - .14, .30, .010, .002, 'b'), {'t': K.cell('grid', 120, 40, lambda c: [c.rect(0, 0, 120, 40, '#8E8A9A')] + [c.rect(3 + i * 6, 4, 6 + i * 6, 36, '#3A3843') for i in range(19)]), '*': dk}, 0, -.10, .134)
        b.put(box(W - .06, .24, .33, .02, 'b'), {'f': K.cell('espanel', 250, 86, machine_panel).part(0, 0, 1, 1), '*': body}, 0, .13, .134)
        b.put(box(W - .04, .30, .13, .03), {'f': K.cell('espanel', 250, 86, machine_panel), '*': body}, 0, .08, .335)
        for s in (-1, 1):
            P = [(-.27, 0), (.27, 0), (.27, .30), (.22, .44), (.10, .475), (-.12, .43), (-.20, .32), (-.27, .12)]
            with b.at(s * W / 2, 0, .05, face=90):
                g = prism(P, .035, .008, back=True)
                b.put(g, sw(GREEN), 0, -.0175, 0)
                for q in (-1, 1):
                    b.put(cyl(.05, .006, 14, .002), brass, .02, q * .0175, .22, rx=-90 if q > 0 else 90)
        # 杯架和杯子
        zt = .465
        b.put(box(W - .10, .28, .012, .003), st, 0, .09, zt)
        P = [(-W / 2 + .07, -.04, zt + .06), (W / 2 - .07, -.04, zt + .06), (W / 2 - .07, .22, zt + .06), (-W / 2 + .07, .22, zt + .06)]
        b.put(tube(P, .007, 6, closed=True, up=(0, 0, 1)), brass)
        for p in P:
            b.put(tube([(p[0], p[1], zt), p], .006, 5, False), brass)
        for i in range(8):
            for j in range(2):
                cup(K, -.36 + i * .102, .04 + j * .11, zt + .012, ('#FFFDF6', '#FFFDF6', '#5B8A70', '#FFFDF6', '#E9785C')[(i * 2 + j) % 5], .036, .05, hang=90, handle=False, lite=True)
        # 冲煮头和手柄
        for s in (-1, 1):
            gx = s * .21
            b.put(cyl(.052, .07, 14, .008, bottom=True), st, gx, -.10, .30)
            b.put(cyl(.045, .035, 14, .004, bottom=True), st, gx, -.10, .262)
            b.put(tube([(gx, -.13, .28), (gx, -.20, .272), (gx, -.31, .255)], [.012, .013, .017], 8), WALN(K))
            b.put(ball(.018, seg=8, rows=5), brass, gx, -.312, .255)
            b.put(tube([(gx, -.10, .262), (gx, -.10, .235), (gx - .02, -.10, .222)], .008, 6, False), st)
            b.put(tube([(gx, -.10, .235), (gx + .02, -.10, .222)], .008, 6, False), st)
        cup(K, .21, -.10, .146, '#FFFDF6', .032, .05, seg=9)
        for s in (-1, 1):
            wx = s * .42
            wire(b, [(wx, -.06, .36), (wx, -.17, .35), (wx + s * .01, -.19, .27), (wx + s * .015, -.18, .16)], .007, st)
            b.put(ball(.02, seg=8, rows=5), sw(GREEN_D), wx, -.075, .395)


def WALN(K):
    return K.sw('#7A4B34')


def grinder(K, x, y, z, col):
    b, sw = K.b, K.sw
    with b.at(x, y, z, name='磨豆机'):
        b.put(box(.17, .24, .05, .012), sw('#3A3843'))
        b.put(box(.14, .16, .30, .025), sw(col), 0, .03, .05)
        b.put(box(.10, .07, .05, .01), sw('#3A3843'), 0, -.08, .20)
        b.put(tube([(0, -.09, .20), (0, -.10, .15)], .014, 7), sw('#D9D6DF'))
        b.put(cyl(.05, .03, 12, .004), sw('#3A3843'), 0, .03, .35)
        b.put(lathe([(.045, 0), (.085, .15), (.085, .17)], 14, crease=60), K.cell('beans', 128, 128, beans).part(0, 0, 1, .6), 0, .03, .38)
        b.put(cyl(.088, .015, 14, .004), sw('#3A3843'), 0, .03, .55)


def pastry_case(K, x, y, z, w=.95, d=.42, h=.42):
    b, sw, GLS, brass = K.b, K.sw, K.GLS, K.brass
    with b.at(x, y, z, name='点心柜'):
        b.put(box(w, d, .035, .006), K.OAK)
        for sx in (-1, 1):
            for sy in (-1, 1):
                b.put(box(.014, .014, h - .06, 0, 'tb'), brass, sx * (w / 2 - .01), sy * (d / 2 - .01), .035)
        b.put(box(w, d, .025, .006), K.OAK, 0, 0, h - .025)
        b.put(box(w - .03, .004, h - .065, 0, 'lrbt'), GLS, 0, -d / 2 + .008, .035)
        for s in (-1, 1):
            b.put(box(.004, d - .03, h - .065, 0, 'fkbt'), GLS, s * (w / 2 - .008), 0, .035)
        b.put(box(w - .024, d - .024, .008, .002), sw('#EDE6D6'), 0, 0, .215)
        b.put(box(w - .06, .012, .012, 0, 't'), K.GLO, 0, -d / 2 + .03, h - .037)
        tray = sw('#FFFDF6')
        for i, f in enumerate((lambda: food.croissant(K, .95), lambda: food.cinnamon(K, 1), lambda: food.donut(K, 1, 'choco'))):
            xx = -w / 3 + i * w / 3
            b.put(box(.25, .28, .008, .003), tray, xx, 0, .035)
            for q in range(3):
                with b.at(xx + (-.06 if q == 0 else .06 if q == 1 else 0), (.05 if q < 2 else -.07), .043, face=180 + q * 25):
                    f()
        for i, kd in enumerate(('berry', 'choco', 'cheese', 'matcha')):
            xx = -.34 + i * .225
            b.put(cyl(.085, .008, 14, .002), tray, xx, .0, .223)
            with b.at(xx, 0, .231, face=205):
                food.cakeslice(K, kd, .95)


def bar_area(K, TIL, WAL, OAK):
    b, r, sw, brass, GLS = K.b, K.r, K.sw, K.brass, K.GLS
    x0, x1 = -1.05, 4.9
    L = x1 - x0
    cx = (x0 + x1) / 2
    yf, yb = 6.76, 7.42
    # 前吧台：木框夹绿色细条砖，黄铜脚踏
    with b.at(cx, (yf + yb) / 2, 0, name='吧台'):
        dd = yb - yf
        b.put(box(L - .06, dd - .16, .10, 0, 'bt'), sw(INK), 0, .02, 0)
        n = 5
        for i in range(n + 1):
            b.put(box(.10, dd - .06, .95, .010, 'bt'), WAL, -L / 2 + .05 + i * (L - .10) / n, .0, .08)
        for i in range(n):
            w = (L - .10) / n - .10
            px = -L / 2 + .05 + (i + .5) * (L - .10) / n
            b.put(box(w, dd - .12, .78, 0, 'lrbt', n=(3, 1, 2)), TIL, px, .0, .16)
            b.put(box(w, dd - .07, .08, .006, 'lrb'), WAL, px, 0, .08)
            b.put(box(w, dd - .07, .09, .006, 'lrt'), WAL, px, 0, .94)
        b.put(box(L + .08, dd + .10, .055, .014, n=(12, 2, 1)), WAL, 0, 0, 1.03)
        # 脚踏
        yr = -dd / 2 - .10
        b.put(tube([(-L / 2 + .15, yr, .17), (L / 2 - .15, yr, .17)], .021, 10), brass)
        for i in range(6):
            xx = -L / 2 + .2 + i * (L - .4) / 5
            b.put(tube([(xx, yr, .17), (xx, -dd / 2 + .06, .17)], .013, 7, False), brass)
        r.col(L + .06, dd + .22, 1.08, 0, -.05)
    # 左侧收口的侧台
    with b.at(x0 + .30, (yb + D) / 2, 0, name='侧台'):
        dy = D - yb
        b.put(box(.58, dy - .02, 1.0, .010, 'bk', n=(1, 3, 1)), {'l': TIL.but(grain='none'), '*': WAL}, 0, 0, .03)
        b.put(box(.66, dy - .01, .05, .012, 'k', n=(2, 5, 1)), WAL, 0, 0, 1.03)
        r.col(.62, dy, 1.08, 0, 0)
        with b.at(0, -.3, 1.08):
            for i, (q, c0) in enumerate((((-.12, .30), 0), ((.12, .30), 1), ((-.12, .08), 2), ((.12, .08), 3), ((-.12, -.14), 1), ((.12, -.14), 0))):
                K.b.put(box(.13, .08, .20, .008, 'b'), {'l': K.cell(f'bag{c0}', 88, 130, lambda c, k=c0: bag_label(c, k)), 'f': K.cell(f'bag{c0}', 88, 130, lambda c, k=c0: bag_label(c, k)), '*': sw('#D9B98C')}, q[0], q[1], 0, rz=-90 + (-6 if i % 2 else 5))
                K.b.put(box(.135, .02, .03, .004), sw('#C6A273'), q[0], q[1], .195, rz=-90 + (-6 if i % 2 else 5))
        plant(K, 'long', .0, .62, 1.08, .55, '#E9785C', 5, potr=.13, poth=.2, style='round')
    # 后操作台
    bx0, bx1 = x0 + .62, 4.95
    with b.at((bx0 + bx1) / 2, D, 0, name='后台'):
        L2 = bx1 - bx0
        b.put(box(L2, .52, .10, 0, 'bkt'), sw(INK), 0, -.26, 0)
        b.put(box(L2, .56, .76, .008, 'bkt', n=(8, 1, 1)), K.green, 0, -.28, .10)
        n = 8
        for i in range(n):
            xx = -L2 / 2 + (i + .5) * L2 / n
            b.put(box(L2 / n - .03, .018, .68, .008, 'k'), sw('#44705C'), xx, -.56 - .009, .14)
            b.put(box(L2 / n - .15, .010, .54, .006, 'k'), sw('#4D7B66'), xx, -.578 - .005, .21)
            b.put(ball(.013, seg=8, rows=5), brass, xx + (L2 / n / 2 - .06) * (1 if i % 2 == 0 else -1), -.592, .70)
        b.put(box(L2, .62, .04, .010, 'k', n=(10, 2, 1)), OAK, 0, -.31, .86)
        r.col(L2, .62, .90, 0, -.31)
    # 绿砖墙面、搁板
    with b.at(cx, D, 0, name='背墙'):
        b.put(box(L + .22, .015, 1.10, 0, 'kb', n=(12, 1, 3)), {'f': TIL, '*': brass}, .11, -.0075, .90)
    for z, a, c in ((1.42, -.92, 2.42), (1.74, -.92, 2.42), (1.42, 4.10, 4.98), (1.74, 4.10, 4.98)):
        with b.at((a + c) / 2, D - .015, z, name='搁板'):
            b.put(box(c - a, .22, .03, .008, 'k', n=(max(2, int((c - a) / .3)), 1, 1)), WAL, 0, -.11, 0)
            for s in ((-1, 0, 1) if c - a > 2 else (-1, 1)):
                b.put(prism([(0, 0), (.14, 0), (.14, .018), (.02, .10), (0, .10)], .014, 0, back=True).turn(rz=-90).move(0, 0, 0), brass, s * ((c - a) / 2 - .12), 0, 0, k=(1, 1, -1))
    rg = random.Random(12)
    cols = ['#FFFDF6', '#5B8A70', '#E9785C', '#F2D08A', '#FFFDF6', '#B9CBE0']
    x = -.84
    while x < .75:
        cup_simple(K, x, D - .13, 1.45, rg.choice(cols), hang=rg.uniform(60, 120))
        x += .108
    for i in range(6):
        jar(K, .92 + i * .145, D - .13, 1.45, K.cell('beans', 128, 128, beans).part(0, 0, .9, .8) if i % 3 != 2 else sw('#F6EBD4'), h=.18, r=.055, lid='#B98552', label=K.cell('jarlab', 60, 40, lambda c: [c.rect(0, 0, 60, 40, PAPER), c.text(30, 20, '豆', 'xiaowei', 22, '#7A3E2C')]) if i % 3 != 2 else K.cell('jarlab2', 60, 40, lambda c: [c.rect(0, 0, 60, 40, GREEN), c.text(30, 20, '糖', 'xiaowei', 22, '#F6EBD4')]))
    x = -.82
    for i, (c, l, s) in enumerate((('#4E7D4A', .27, 'wine'), ('#C98A3E', .25, 'jug'), ('#8A3E38', .27, 'wine'), ('#E8CB7A', .24, 'jug'), ('#5A86A8', .26, 'wine'), ('#B7553F', .25, 'jug'))):
        bottle(K, x + i * .10, D - .12, 1.77, c, l, .033, label=K.cell('btl%d' % (i % 3), 50, 40, lambda c, k=i % 3: [c.rect(0, 0, 50, 40, PAPER), c.text(25, 13, ('榛果', '焦糖', '香草')[k], 'xiaowei', 15, '#6A4032'), c.line([(8, 25), (42, 25)], '#C98A3E', 1.4), c.text(25, 33, 'SYRUP', 'sansb', 7, '#8A6A50')]), shape=s)
    with b.at(-.08, D - .10, 1.77):
        for i in range(4):
            b.put(box(.16, .012, .16, .003, 'b'), {'f': K.cell('sl%d' % (i % 6), 112, 112, lambda c, k=i % 6: sleeve(c, k)), '*': sw('#E8DCC4')}, .02 + i * .17, .02, 0, rx=-9)
    pothos(K, .92, D - .12, 1.77, 5, .42, 4, '#F4EFE6', .075)
    for i in range(5):
        b.put(lathe([(.034, .002), (.006, .012), (.006, .07), (.038, .115), (.034, .19)], 7, crease=50), GLS, 1.22 + i * .10, D - .12, 1.77)
    books(K, 1.80, D - .02, 1.77, .55, ['#E9785C', '#3B6350', '#F2D08A', '#5B6FA8', '#F6EBD4', '#8A3E38'], 9, (.15, .2), .14)
    for i in range(6):
        cup_simple(K, 4.18 + i * .135, D - .13, 1.45, cols[(i * 2) % 6], .042, .07, hang=80)
    jar(K, 4.26, D - .13, 1.77, sw('#E9785C'), .16, .06, '#8A5A3E')
    jar(K, 4.44, D - .13, 1.77, sw('#F6EBD4'), .16, .06, '#8A5A3E')
    plant(K, 'long', 4.78, D - .12, 1.77, .36, '#F2D08A', 8, potr=.14, poth=.2, style='round')
    # 设备
    espresso(K, 3.26, D - .33, .90)
    grinder(K, 2.50, D - .30, .90, '#3B6350')
    grinder(K, 2.24, D - .30, .90, '#F3EEE2')
    # 水槽
    with b.at(1.35, D - .30, .90, name='水槽'):
        b.put(box(.54, .40, .006, .002, 'b'), sw('#D9D6DF'), 0, 0, 0)
        b.put(box(.46, .32, .004, 0, 'b'), sw('#8E8A9A'), 0, 0, .006)
        wire(b, [(0, .16, 0), (0, .16, .22), (0, .10, .29), (0, .02, .27), (0, .01, .21)], .012, brass)
        for s in (-1, 1):
            b.put(cyl(.016, .05, 8, .004), brass, s * .09, .16, 0)
    # 台面上的手冲壶和一叠杯碟
    with b.at(.55, D - .32, .90, name='手冲壶'):
        b.put(lathe([(.075, 0), (.08, .01), (.062, .12), (.05, .14), (.02, .155), (.012, .17), (0, .172)], 14, crease=50), brass)
        wire(b, [(.07, 0, .03), (.13, 0, .06), (.12, 0, .13), (.17, 0, .155)], .008, brass)
        wire(b, [(-.055, 0, .13), (-.12, 0, .12), (-.12, 0, .05), (-.075, 0, .035)], .009, WALN(K))
    for i in range(5):
        b.put(lathe([(.03, 0), (.066, .008), (.07, .014), (.03, .008)], 12), sw('#FFFDF6' if i % 2 else '#5B8A70'), .22, D - .30, .90 + i * .010)
    for i in range(3):
        for j in range(2):
            cup_simple(K, -.10 + i * .09, D - .36 + j * .10, .90, '#FFFDF6', hang=70)
    # 前台上的东西
    zt = 1.085
    with b.at(.10, 7.10, zt, face=180, name='收银'):
        b.put(box(.20, .20, .02, .006), sw('#3A3843'))
        b.put(tube([(0, -.050, .015), (0, .004, .182)], .012, 6, False), sw('#3A3843'))
        # 屏幕朝店员
        with b.at(0, .04, .11, face=0, rx=-20):
            b.put(box(.27, .018, .19, .006), {'f': K.glow('pos', 96, 72, pos_screen), '*': sw('#F6EBD4')})
        with b.at(.24, -.05, 0, face=170):
            b.put(box(.075, .13, .025, .006), sw('#3A3843'), 0, 0, 0)
            b.put(card(.06, .05), K.glow('cardr', 48, 40, lambda c: [c.rect(0, 0, 48, 40, '#CFE9DA'), c.text(24, 14, '请刷卡', 'sansb', 11, GREEN), c.text(24, 29, '680', 'sansb', 12, '#E9785C')]), 0, -.002, .0262, rx=-90)
    with b.at(-.45, 7.02, zt, face=188, name='小费罐'):
        b.put(lathe([(.05, 0), (.056, .01), (.056, .13), (.045, .15), (.047, .16)], 12), GLS)
        b.put(cyl(.05, .05, 12, 0), brass, 0, 0, .006)
        b.put(lathe([(.058, .05), (.058, .10)], 12, a0=-60, a1=60), K.cell('tip', 80, 34, lambda c: [c.rect(0, 0, 80, 34, PAPER), c.text(40, 17, '买鱼干', 'kuaile', 18, '#7A3E2C')]))
    pastry_case(K, 1.36, 7.08, zt)
    with b.at(2.14, 6.98, zt, face=186, name='台卡'):
        b.put(prism([(-.11, 0), (.11, 0), (.11, .15), (-.11, .15)], .01, .002, back=True), {'f': K.cell('stand', 150, 100, lambda c: [c.rect(0, 0, 150, 100, GREEN), c.rect(5, 5, 145, 95, None, 3, BRASS, 1.4), c.text(75, 30, '请在这里点单', 'kuaile', 19, '#F6EBD4'), c.text(75, 56, '慢慢想，不着急', 'longcang', 18, '#F2D08A'), c.text(75, 80, '通宵营业至天亮', 'kuaile', 13, '#F6EBD4')]), '*': WAL}, 0, -.02, .004, rx=-10)
    # 手冲架
    with b.at(3.05, 7.08, zt, name='手冲架'):
        b.put(box(.74, .20, .018, .005), WAL)
        b.put(box(.74, .14, .018, .005), WAL, 0, 0, .23)
        for s in (-1, 1):
            b.put(tube([(s * .34, 0, .018), (s * .34, 0, .23)], .009, 6, False), brass)
        for i in (-1, 0, 1):
            b.put(lathe([(.018, 0), (.022, .008), (.058, .07), (.062, .072), (.05, .066), (.012, .01)], 12, crease=50), sw(('#FFFDF6', '#E9785C', '#FFFDF6')[i + 1]), i * .23, 0, .236)
            b.put(lathe([(.045, 0), (.056, .02), (.05, .08), (.03, .10), (.036, .12)], 12, crease=60), GLS, i * .23, 0, .018)
            b.put(cyl(.047, .035, 12, 0), sw('#6A3E2A'), i * .23, 0, .022)
    # 三杯待取
    for i in range(3):
        cup(K, 3.72 + i * .15, 7.02, zt, '#FFFDF6', .046, .062, saucer='#5B8A70' if i == 1 else '#FFFDF6', drink=K.cell('latte%d' % i, 64, 64, lambda c, k=i: latte(c, k)), hang=30)
    steam(K, 3.87, 7.02, zt + .08, .26, .14)
    with b.at(4.42, 7.08, zt, name='花瓶'):
        b.put(lathe([(.035, 0), (.05, .04), (.045, .09), (.02, .13), (.026, .15)], 12, crease=70), sw('#E8DCC4'))
        for i in range(6):
            a = i * 60 + 10
            leafcard(b, L_LONG, .22, .055, 0, 0, .13, yaw=a, up=62, droop=.35, fold=.1, sway=.5, nv=2)
    # 吊柜门头：立体店名，底下藏灯
    with b.at(cx, 7.04, 2.80, name='门头'):
        W = L + .06
        b.put(box(W, .46, .40, .012, 't', n=(8, 1, 1)), sw('#2F5245'), 0, 0, 0)
        for z, h in ((-.03, .05), (.38, .05)):
            b.put(box(W + .06, .52, h, .012, '', n=(8, 1, 1)), WAL, 0, 0, z)
        fp, fi = fontpath('xiaowei')
        t = text3d('三点咖啡', fp, .27, .022, steps=1, gap=.03, tol=.02)
        lit = K.S.sw('#FFE0A0', k=.04)  # 店名是发光字
        b.put(t, lit, -1.28, -.23 - .021, .075)
        t = text3d('3AM COFFEE', fp, .20, .022, steps=1, gap=.02, tol=.02)
        b.put(t, lit, 1.10, -.23 - .021, .10)
        for s in (-1, 1):
            b.put(ball(.035, seg=10, rows=6), brass, s * (W / 2 - .18), -.24, .20)
        with b.at(-.02, -.236, .20):
            b.put(prism([(.055 * (1 if i % 2 == 0 else .45) * sin(tau * i / 10), .055 * (1 if i % 2 == 0 else .45) * cos(tau * i / 10)) for i in range(10)][::-1], .016, 0), brass, 0, -.012, 0)
        for i in range(6):
            b.put(disc(.045, 12, 0, up=False), K.GLO, -W / 2 + .45 + i * (W - .9) / 5, 0, -.0312)
        for sx in (-1, -.33, .33, 1):
            b.put(tube([(sx * (W / 2 - .1), 0, .42), (sx * (W / 2 - .1), 0, H - 2.80)], .014, 7, False), brass)
        # 倒挂的高脚杯
        for i in range(9):
            b.put(lathe([(.034, -.002), (.005, -.012), (.005, -.075), (.036, -.115), (.033, -.185)][::-1], 7, crease=50), GLS, 1.75 + i * .115, .08, -.034)
        for y in (.045, .115):
            b.put(tube([(1.65, y, -.040), (2.78, y, -.040)], .005, 5), brass)
    # 三块黑板
    for x, w, key, fn in ((.30, 1.36, 'chL', lambda c: chalk_menu(c, '咖啡', 'COFFEE', [('浓缩', '320'), ('美式', '360'), ('拿铁', '460'), ('澳白', '460'), ('手冲（今日豆）', '580')], 2, lambda c: c.cup(40, 27, 15, CHP, CH))),
                          (2.13, 2.02, 'chC', chalk_special),
                          (3.96, 1.36, 'chR', lambda c: chalk_menu(c, '不喝咖啡', 'NOT COFFEE', [('可可', '420'), ('蜂蜜柚子茶', '420'), ('肉桂卷', '300'), ('巴斯克芝士', '480'), ('白米饭团', '200')], 8, lambda c: c.star(38, 27, 13, CHB)))):
        with b.at(x, D - .015, 1.93, name='黑板'):
            pic(K, K.cell(key, int(w * 270), 254, fn), w, .94, WAL, d=.035, f=.045)
    b.put(box(5.2, .05, .03, .006, 'k'), WAL, 2.13, D - .04, 1.89)
    for i, c in enumerate(('#FFFFFF', '#FFE08A', '#FFB4AC')):
        b.put(cyl(.006, .06, 6, 0, bottom=True), sw(c), 1.4 + i * .09, D - .05, 1.926, ry=90)


# ------------------------------------------------------------------ 烘豆机

def roaster_nook(K):
    b, r, sw, brass = K.b, K.r, K.sw, K.brass
    bk, gr = sw('#34333D'), sw('#3F6B57')
    BE = K.cell('beans', 128, 128, beans)
    with b.at(6.75, 8.28, 0, face=180, name='烘豆机'):
        # 机座
        for sx in (-1, 1):
            b.put(box(.10, .62, .60, .015, 'b'), bk, sx * .30, .10, .0)
            b.put(box(.16, .72, .05, .012, 'b'), bk, sx * .30, .10, 0)
        b.put(box(.62, .52, .10, .012), bk, 0, .10, .52)
        # 滚筒
        with b.at(0, 0, .98):
            b.put(cyl(.36, .72, 26, .02, bottom=True), gr, 0, .52, 0, rx=90)
            b.put(lathe([(.375, 0), (.375, .05), (.36, .06)], 26), brass, 0, -.14, 0, rx=90)
            b.put(cyl(.33, .05, 26, .015), bk, 0, -.18, 0, rx=90)
            b.put(cyl(.10, .02, 16, .005), brass, .0, -.232, .10, rx=90)
            b.put(disc(.082, 16, 0).turn(rx=90), BE.part(0, 0, .5, .5), 0, -.254, .10)
            for i in range(8):
                a = tau * i / 8
                b.put(ball(.014, seg=6, rows=4), brass, cos(a) * .285, -.232, sin(a) * .285)
            wire(b, [(-.14, -.235, -.06), (-.15, -.29, -.05), (-.05, -.31, -.03)], .012, brass)
            b.put(cyl(.02, .10, 8, .004), sw('#7A4B34'), -.05, -.31, -.03, ry=90)
        # 料斗
        b.put(tube([(0, .12, 1.28), (0, .12, 1.42)], .07, 12, False), gr)
        b.put(lathe([(.07, 0), (.24, .26), (.25, .30), (.232, .30), (.06, .02)], 18, crease=45), brass, 0, .12, 1.40)
        b.put(disc(.215, 16, .26), BE, 0, .12, 1.40)
        # 烟囱
        b.put(tube(smooth_path([(.0, .44, 1.28), (0, .46, 1.60), (0, .60, 1.86), (0, .62, 2.2), (0, .62, 3.5)], 3), .075, 14, False), bk)
        for z in (2.2, 2.9):
            b.put(lathe([(.082, 0), (.088, .01), (.088, .05), (.082, .06)], 14), brass, 0, .62, z)
        # 冷却盘
        with b.at(0, -.62, 0):
            b.put(cyl(.07, .52, 12, 0, top=False), bk, 0, 0, 0)
            b.put(cyl(.20, .03, 16, .01), bk)
            b.put(lathe([(.30, .52), (.40, .54), (.42, .56), (.42, .70), (.40, .70), (.395, .60), (0, .60)], 26, crease=40), {'*': gr})
            b.put(disc(.395, 26, .632), BE)
            b.put(lathe([(.425, .69), (.435, .70), (.425, .715), (.40, .715), (.395, .70)], 26), brass)
            with b.into('A_RoasterArm', (0, 0, .66)):
                b.put(cyl(.035, .10, 12, .008), brass, 0, 0, .632)
                for i in range(3):
                    with b.at(0, 0, .655, face=180 + 120 * i):
                        b.put(box(.018, .35, .018, .004), brass, 0, -.19, 0)
                        for q in (.14, .24, .34):
                            b.put(box(.035, .008, .045, 0), bk, 0, -q, -.022, rz=25)
            r.mover('A_RoasterArm', 'turn', [0, 1, 0], 360, 5.0, 'loop')
        # 出豆口
        b.put(prism([(-.09, 0), (.09, 0), (.06, .16), (-.06, .16)], .04, .004, back=True), brass, 0, -.27, .70, rx=28)
        # 控制箱
        with b.at(.52, .10, 0):
            b.put(tube([(0, 0, 0), (0, 0, 1.05)], .022, 8, False), bk)
            b.put(cyl(.12, .02, 12, .005), bk)
            b.put(box(.24, .12, .30, .015), {'f': K.glow('roastctl', 96, 120, roast_ctl), '*': gr}, 0, 0, 1.05)
        r.col(.92, 1.15, 1.7, 0, .12)
        r.col(.90, .86, .75, 0, -.62)
        r.col(.28, .28, 1.4, .52, .10)
    r.col(2.5, .60, .5, 6.75, D - .3)
    # 麻袋和木箱
    for i, (x, y, f, k) in enumerate(((7.60, 7.45, 262, .98), (5.82, 8.70, 170, 1.0), (5.70, 8.28, 150, .86))):
        with b.at(x, y, 0, face=f, k=k, name='麻袋'):
            c = K.cell('sack%d' % i, 280, 150, lambda c, q=i: sack(c, q))
            rings = []
            for z, w, d in ((0, .24, .17), (.06, .275, .20), (.22, .285, .21), (.38, .26, .19), (.46, .20, .15), (.50, .12, .09)):
                rings.append([(w * cos(t) * (1 + .04 * cos(3 * t)), d * sin(t), z + .012 * sin(4 * t)) for t in [tau * q / 14 - pi / 2 for q in range(14)]])
            g = loft(rings, crease=75)
            g.c = [[((0 if sum(g.v[q][1] for q in f_) < 0 else .5) + .25 + g.v[q][0] / 1.2, g.v[q][2] / .5, 0, 0) for q in f_] for f_ in g.f]
            b.put(g, {'side': c, '*': sw('#CDAE82')})
            if i != 1:
                b.put(lathe([(.12, 0), (.15, .035), (.10, .05), (.07, .036), (0, .030)], 12), sw('#BE9C6C'), z=.49, k=(1, .8, 1))
            else:
                b.put(disc(.12, 12, .002), BE.part(0, 0, .6, .6), z=.505, k=(1, .75, 1))
                b.put(tube([(cos(tau * q / 12) * .125, sin(tau * q / 12) * .095, .505) for q in range(12)], .018, 6, closed=True), sw('#BE9C6C'))
            r.col(.56, .42, .55)
    # 花槽隔断
    with b.at(6.78, 6.72, 0, name='花槽'):
        b.put(box(2.30, .30, .56, .012, 'b', n=(5, 1, 1)), K.WAL)
        for i in range(4):
            b.put(box(.50, .012, .40, .008, 'k'), sw(GREEN), -.855 + i * .57, -.156, .08)
        b.put(box(2.20, .20, .01, 0, 'b'), sw('#5C4034'), 0, 0, .555)
        b.put(box(2.36, .36, .03, .008, 'b'), K.WAL, 0, 0, .54)
        b.put(box(2.20, .20, .004, 0, 'b'), sw('#5C4034'), 0, 0, .571)
        rg = random.Random(4)
        for i in range(8):
            x = -.98 + i * .28
            for q in range(5):
                leafcard(b, L_LONG, rg.uniform(.30, .52), rg.uniform(.08, .11), x + rg.uniform(-.06, .06), rg.uniform(-.05, .05), .56, yaw=rg.uniform(0, 360), up=rg.uniform(58, 84), droop=rg.uniform(.3, .6), fold=.2, sway=.7)
        r.col(2.36, .36, .95)


def roast_ctl(c):
    c.rect(0, 0, c.w, c.h, '#2F5245')
    c.rect(10, 10, c.w - 10, 56, '#1E2B2A', 4)
    c.text(c.w / 2, 26, '203℃', 'pixel', 20, '#FFC46B')
    c.line([(16, 50), (30, 44), (46, 41), (62, 38), (80, 37)], '#7DE0A8', 2)
    for i in range(3):
        c.ell(24 + i * 24, 76, 8, None, ('#E4503E', '#F2C14E', '#7DE0A8')[i], '#17302A', 2)
    c.text(c.w / 2, 102, '烘焙中', 'sansb', 14, '#F6EBD4')


# ------------------------------------------------------------------ 沙发区、唱机、钟

def chesterfield(K, x, y, face, w=2.05):
    b, r, sw = K.b, K.r, K.sw
    le, ld = sw(LEATHER, hi='#EFA877'), sw(tone(LEATHER, -.07))
    tf = K.cell('tuft', 300, 96, tuft)
    with b.at(x, y, 0, face=face, name='皮沙发'):
        for sx in (-1, 1):
            for y_ in (-.36, .34):
                b.put(lathe([(.022, 0), (.036, .05), (.028, .11)], 8), WALN(K), sx * (w / 2 - .12), y_, 0)
        b.put(box(w - .10, .80, .18, .03, '', n=(4, 1, 1)), ld, 0, 0, .10)
        sx_ = (w - .44) / 2
        for s in (-1, 1):
            b.put(soft(sx_ - .008, .62, .17, .045, 2, .022), le, s * sx_ / 2, -.10, .275)
        b.put(box(w - .40, .17, .36, .04, 'b', n=(4, 1, 2)), {'f': tf, '*': le}, 0, .27, .30)
        rr = .10
        b.put(tube([(-w / 2 + .18, .30, .70), (w / 2 - .18, .30, .70)], rr, 12), le)
        for s in (-1, 1):
            ax = s * (w / 2 - .11)
            b.put(box(.17, .74, .36, .03, 'b'), le, ax, -.01, .26)
            b.put(tube([(ax, -.40, .62), (ax, .32, .62)], rr, 12), le)
            b.put(cyl(.082, .012, 14, .004), ld, ax, -.40, .62, rx=90)
            b.put(ball(.016, seg=8, rows=4), K.brass, ax, -.415, .62)
            for q in range(5):
                b.put(ball(.008, seg=5, rows=3), K.brass, ax - .06 + q * .03, -.383, .30)
        # 靠垫
        cu = K.cell('cushion', 96, 96, cushion_moon)
        for s, c, a in ((-1, cu, 14), (1, sw('#F2D08A'), -12)):
            g = soft(.40, .40, .13, .06, 2, .02, rb=.06)
            b.put(g, {'t': cu if s < 0 else c, '*': sw('#2F5A48') if s < 0 else c}, s * .60, .12, .46, rx=68, rz=a, k=1)
        r.col(w - .36, .70, .44, 0, -.10)
        r.col(w, .22, .80, 0, .30)
        for s in (-1, 1):
            r.col(.22, .82, .72, s * (w / 2 - .11), -.02)
        for i, q in enumerate((-.42, .42)):
            r.spot(f'cafe_sofa_{i + 1}', 'sit', '皮沙发', q, -.16, 180, .46)


def cushion_moon(c):
    c.rect(0, 0, c.w, c.h, '#2F5A48')
    c.moon(48, 46, 22, '#F6D98E', '#2F5A48')
    for x, y, q in ((22, 24, 5), (74, 66, 4), (26, 72, 4), (76, 24, 3)):
        c.star(x, y, q, '#F6EBD4')


def gramophone(K, x, y, z, face):
    b, r, sw, brass = K.b, K.r, K.sw, K.brass
    with b.at(x, y, z, face=face, name='唱机'):
        b.put(box(.46, .42, .035, .010), K.WAL)
        b.put(box(.42, .38, .14, .010, 'b'), K.WAL, 0, 0, .035)
        b.put(box(.46, .42, .025, .010), K.WAL, 0, 0, .17)
        b.put(box(.20, .006, .06, .002, 'k'), brass, 0, -.193, .075)
        b.put(cyl(.165, .012, 24, .003), sw('#34333D'), -.02, -.02, .195)
        with b.into('A_Record', (-.02, -.02, .21)):
            b.put(cyl(.155, .005, 24, .001), {'t': K.cell('vinyl', 128, 128, vinyl), '*': sw('#23222B')}, -.02, -.02, .207)
            b.put(cyl(.006, .02, 6, .001), brass, -.02, -.02, .212)
        r.mover('A_Record', 'turn', [0, 1, 0], 360, 1.8, 'loop')
        # 唱臂
        b.put(cyl(.02, .07, 10, .004), brass, .16, .13, .195)
        b.put(tube(smooth_path([(.16, .13, .262), (.14, .03, .268), (.08, -.03, .25), (.05, -.05, .222)], 3), .009, 7), brass)
        b.put(cyl(.022, .016, 10, .003, bottom=True), brass, .05, -.05, .212)
        # 摇把
        b.put(tube([(.21, 0, .10), (.27, 0, .10), (.27, 0, .16), (.31, 0, .16)], .007, 6), brass)
        # 喇叭：花瓣形
        b.put(tube(smooth_path([(.16, .13, .25), (.17, .20, .30), (.14, .24, .42), (.05, .20, .52)], 4), [lerp(.016, .034, i / 12) for i in range(13)], 9, False), brass)
        prof = [(.034, 0), (.042, .06), (.062, .12), (.10, .18), (.17, .235), (.25, .265), (.29, .262)]

        def pet(xx, yy, zz):
            a = math.atan2(yy, xx)
            q = math.hypot(xx, yy)
            k = max(0, (q - .06) / .23)
            return (xx * (1 + .07 * k * cos(a * 8)), yy * (1 + .07 * k * cos(a * 8)), zz + .018 * k * cos(a * 8))
        g = lathe(prof, 32, crease=70).warp(pet)
        with b.at(.05, .20, .52, face=180):
            m = dict(rx=62, ry=-14)
            b.put(g, sw(GREEN_L, hi='#CFE4C2'), **m)
            inn = lathe([(q * .985, z + .003) for q, z in prof][::-1], 32, crease=70).warp(pet)
            b.put(inn, brass, **m)


def lounge(K):
    b, r, sw, brass = K.b, K.r, K.sw, K.brass
    chesterfield(K, X0 + .52, 4.6, 90)
    # 茶几
    with b.at(-2.42, 4.6, 0, face=90, name='茶几'):
        b.put(slab(rrect(1.05, .56, .12, 4), .035, .010, bottom=True), K.WAL, 0, 0, .40)
        b.put(slab(rrect(.93, .46, .05, 3), .02, .006, bottom=True), K.WAL, 0, 0, .15)
        for sx in (-1, 1):
            for sy in (-1, 1):
                b.put(tube([(sx * .42, sy * .19, .40), (sx * .46, sy * .22, 0)], [.022, .013], 8), brass)
        r.col(1.05, .56, .44)
        cup(K, -.25, -.08, .435, '#FFFDF6', .045, .06, saucer='#FFFDF6', drink=K.cell('latte0', 64, 64, lambda c: latte(c, 0)))
        bookstack(K, .22, .06, .435, ['#5B6FA8', '#E9785C', '#F2D08A'], 3, 4)
        pot(K, .06, .09, '#E9785C', .02, .12, .435, 'round')
        for i in range(6):
            leafcard(b, L_LONG, .12, .035, .02, .12, .52, yaw=i * 60, up=60, droop=.4, nv=2)
        with b.at(-.05, -.14, .435, face=200):
            b.put(box(.20, .14, .004, 0, 'b'), {'t': K.cell('map', 140, 100, note_map), '*': sw(PAPER)})
    mat_rug(K, K.cell('rug2', 190, 130, rug_kilim), 2.6, 1.9, -2.72, 4.6, 0, .012, 90, '#8A3E38')
    # 唱机柜
    with b.at(X0 + .02, 7.42, 0, face=90, name='唱机柜'):
        w = 1.25
        for sx in (-1, 1):
            for y in (-.38, -.06):
                b.put(tube([(sx * (w / 2 - .10), y, .16), (sx * (w / 2 - .06), y + (-.02 if y < -.2 else .02), 0)], [.02, .011], 7), brass)
        b.put(box(w, .44, .52, .012, 'k'), K.WAL, 0, -.22, .16)
        for i in (-1, 1):
            b.put(box(w / 2 - .06, .012, .40, .006, 'k'), K.OAK, i * w / 4, -.446, .22)
            for q in range(9):
                b.put(box(.014, .012, .36, .003, 'kbt'), K.WAL, i * w / 4 - .22 + q * .055, -.457, .24)
        b.put(ball(.012, seg=7, rows=4), brass, -.05, -.465, .43)
        b.put(ball(.012, seg=7, rows=4), brass, .05, -.465, .43)
        r.col(w, .46, 1.3, 0, -.22)
        gramophone(K, .20, -.24, .68, 180)
        # 立着的唱片
        with b.at(-.40, -.22, .68):
            crate(K, .34, .36, .16, K.OAK, slats=2)
            for i in range(8):
                b.put(box(.29, .012, .29, 0, 'b'), {'f': K.cell('sl%d' % (i % 6), 112, 112, lambda c, k=i % 6: sleeve(c, k)), '*': sw('#E8DCC4')}, 0, -.12 + i * .034, .02, rx=-5 - i * .8)
        r.spot('cafe_record', 'look', '旧唱机', .20, -.95, 0)
    for i in range(3):
        with b.at(X0, 6.94 + i * .44, 1.86, face=90):
            pic(K, K.cell('sl%d' % (i + 1), 112, 112, lambda c, k=i + 1: sleeve(c, k)), .31, .31, '#2A2A30', f=.016, d=.02)
    # 单人椅
    armchair(K, -2.72, 6.42, 160, '#4F8A70')
    # 落地灯
    with b.at(-3.62, 3.10, 0, name='落地灯'):
        b.put(cyl(.15, .025, 18, .008), brass)
        b.put(tube(smooth_path([(0, 0, .02), (0, 0, 1.2), (.06, .04, 1.62), (.26, .16, 1.74), (.38, .24, 1.62)], 5), .012, 8, False), brass)
        with b.at(.38, .24, 1.40):
            b.put(lathe([(.17, 0), (.10, .20), (.03, .23)], 16, crease=40), sw(GREEN))
            b.put(lathe([(.095, .195), (.163, .004)], 16), sw('#FFE7A8'))
            b.put(ball(.035, seg=8, rows=5), K.GLO, z=.10)
        r.col(.30, .30, 1.7)
    for y in (3.42, 5.78):
        with b.at(X0, y, 1.56, face=90, name='壁灯'):
            b.put(cyl(.055, .02, 14, .006), brass, 0, 0, .0, rx=90)
            b.put(tube(smooth_path([(0, -.02, 0), (0, -.12, -.02), (0, -.15, .06)], 3), .009, 6, False), brass)
            b.put(cyl(.035, .03, 12, .004, bottom=True), brass, 0, -.15, .055)
            b.put(ball(.075, seg=14, rows=8), K.S.sw('#FFF0C4', k=.03), 0, -.15, .15)
    # 一排停在三点的钟
    faces = [('num', '#FBF4E2', INK, 'round', .20, '#7A4B34', '镜原'), ('line', '#33524A', '#F6EBD4', 'round', .155, BRASS, '东京'), ('roman', '#FFF9EC', '#4A3A34', 'oct', .19, '#3E2E2A', '巴黎'),
             ('dot', '#E9785C', '#FFF6E4', 'round', .15, '#F6EBD4', '纽约'), ('moon', '#2B3A66', '#FFF0C8', 'round', .215, BRASS, '月球'), ('num', '#CFE0D2', '#2F5245', 'square', .16, '#5B8A70', '海底'), ('line', '#FFFDF4', '#B9543C', 'round', .18, '#B9543C', '这里')]
    y = 2.0
    for i, (st, bg, ink, shp, rr, fc, city) in enumerate(faces):
        zc = 2.36 + (.05 if i % 2 else -.03)
        with b.at(X0, y + rr, zc, face=90, name='钟'):
            clock(K, st, bg, ink, shp, rr, fc, i)
            board(K, K.cell('city%d' % i, 100, 40, lambda c, t=city: [c.rect(0, 0, 100, 40, '#EBC983', 3), c.rect(2.5, 2.5, 97.5, 37.5, None, 2, '#9C7434', 1.2), c.text(50, 20, t, 'xiaowei', 27, '#4A3420', sp=5)]), .28, .112, 0, 0, -.42 + (-.05 if i % 2 else .03), t=.010, edge='#C99A4A')
        y += rr * 2 + .30
    r.spot('cafe_clocks', 'look', '停在三点的钟', -1.35, 3.0, 270)


def clock(K, st, bg, ink, shp, rr, fc, i):
    b, sw = K.b, K.sw
    fcell = K.cell('clk%d' % i, 128, 128, lambda c: clockface(c, st, bg, ink))
    n = {'round': 18, 'oct': 8, 'square': 4}[shp]
    off = {'round': 0, 'oct': pi / 8, 'square': pi / 4}[shp]
    k = {'round': 1, 'oct': 1.05, 'square': 1.32}[shp]
    P = [(sin(-tau * q / n + off) * rr * k, cos(-tau * q / n + off) * rr * k) for q in range(n)]
    Q = [(x * .84, z * .84) for x, z in P]
    b.put(frame(P, Q, .055, .010), sw(fc), 0, -.055, 0)
    g = prism(Q, .004, 0, side=False)
    b.put(g, fcell, 0, -.030, 0)
    hc = sw(ink)
    b.put(box(.012, .004, rr * .60, 0, 'k'), hc, 0, -.036, -rr * .08)
    b.put(box(.016, .004, rr * .44, 0, 'k'), hc, -rr * .06, -.041, 0, ry=90)
    b.put(cyl(.010, .010, 8, .002), sw(BRASS), 0, -.036, 0, rx=90)


def note_map(c):
    c.rect(0, 0, c.w, c.h, PAPER)
    c.text(c.w / 2, 16, '今天的豆子', 'kuaile', 15, '#7A3E2C')
    for i in range(4):
        c.line([(16, 36 + i * 15), (c.w - 16 - (i % 2) * 30, 36 + i * 15)], '#CBB79C', 1.6)
    c.ell(c.w - 28, 74, 12, 12, None, '#C98A5E', 2.2)


def beanmap(c):
    """豆子从哪里来：手绘世界图，咖啡带上插着小旗。"""
    w, h = c.w, c.h
    c.rect(0, 0, w, h, '#BFD8CF')
    for i in range(9):
        c.line(c.curve([(0, 26 + i * 24), (w * .3, 22 + i * 24), (w * .65, 30 + i * 24), (w, 25 + i * 24)]), al('#FFFFFF', .30), 1)
    c.rect(0, h * .40, w, h * .74, al('#F2D08A', .42))
    for y in (.40, .74):
        for i in range(27):
            c.line([(i * 15 + 3, h * y), (i * 15 + 10, h * y)], '#C98A5E', 1.6)
    land, edge = '#F6EBD4', '#A8784E'
    L = [[(26, 52), (48, 34), (86, 30), (112, 40), (104, 62), (90, 78), (82, 96), (96, 106), (92, 112), (74, 104), (58, 86), (44, 72)],
         [(98, 112), (122, 114), (140, 130), (132, 154), (118, 172), (110, 198), (102, 196), (100, 168), (90, 142), (90, 122)],
         [(176, 62), (190, 44), (214, 36), (232, 44), (228, 60), (214, 70), (196, 72), (184, 74)],
         [(178, 84), (204, 78), (232, 86), (246, 106), (238, 122), (230, 146), (218, 170), (208, 168), (202, 142), (194, 122), (176, 114), (170, 98)],
         [(236, 42), (274, 28), (322, 26), (362, 36), (372, 50), (352, 62), (344, 80), (326, 94), (316, 112), (304, 102), (290, 92), (280, 108), (268, 92), (248, 84), (238, 64)],
         [(318, 124), (334, 120), (346, 128), (338, 134), (324, 132)], [(336, 156), (360, 148), (380, 160), (376, 180), (354, 184), (338, 174)], [(372, 58), (380, 66), (374, 78), (368, 72)]]
    for p in L:
        c.poly(c.curve(p + [p[0]], 5), land, edge, 1.8)
    for x, y, t, col in ((112, 128, '哥伦比亚', '#E9785C'), (226, 108, '埃塞俄比亚', '#5B8A70'), (312, 84, '云南', '#E9785C'), (330, 128, '印尼', '#5B6FA8'), (122, 152, '巴西', '#5B6FA8')):
        c.line([(x, y), (x, y - 15)], '#6A4632', 1.8)
        c.poly([(x, y - 16), (x + 12, y - 12.5), (x, y - 9)], col)
        c.ell(x, y, 2.4, 2.4, '#6A4632')
        c.text(x + 5, y + 8, t, 'xiaowei', 13, '#5A3424', anchor='mm', st=1.8, sf='#F6EBD4')
    c.panel(w / 2 - 84, h - 34, w / 2 + 84, h - 10, '#2F5245', 5)
    c.text(w / 2, h - 21.5, '豆子从哪里来', 'kuaile', 18, '#F6D98E')
    c.ell(34, h - 36, 17, 17, '#F6EBD4', edge, 1.6)
    c.poly([(34, h - 52), (38, h - 36), (34, h - 20), (30, h - 36)], '#E9785C')
    c.text(34, h - 59, '北', 'xiaowei', 11, '#5A3424')


def rug_kilim(c):
    w, h = c.w, c.h
    c.rect(0, 0, w, h, '#A84C3E')
    c.rect(7, 7, w - 7, h - 7, '#F0DDB8')
    c.rect(12, 12, w - 12, h - 12, '#2F5A4C')
    for i in range(5):
        x = 32 + i * (w - 64) / 4
        c.poly([(x, 28), (x + 15, h / 2), (x, h - 28), (x - 15, h / 2)], ('#E9785C', '#F2D08A')[i % 2])
        c.poly([(x, 44), (x + 8, h / 2), (x, h - 44), (x - 8, h / 2)], '#F6EBD4')
    for i in range(14):
        x = 18 + i * (w - 36) / 13
        for y in (19, h - 19):
            c.poly([(x - 4, y), (x, y - 4), (x + 4, y), (x, y + 4)], '#F2D08A')
    c.mottle(3, .05, 20, (8, 26))


def armchair(K, x, y, face, col, sit=None, name='扶手椅'):
    b, r, sw = K.b, K.r, K.sw
    c, cd = sw(col), sw(tone(col, -.05))
    with b.at(x, y, 0, face=face, name='扶手椅'):
        for i in range(4):
            a = tau * (i + .5) / 4
            b.put(tube([(cos(a) * .22, sin(a) * .22, .20), (cos(a) * .29, sin(a) * .29, 0)], [.020, .011], 7), WALN(K))
        b.put(slab(rrect(.62, .60, .22, 5), .13, .03, bottom=True), cd, 0, 0, .18)
        g = soft(.50, .52, .13, .045, 3, .02, plan=.18)
        b.put(g, c, 0, -.035, .31)
        q = K.cell('chair' + col[1:], 256, 88, lambda c_, k=col: chairback(c_, k), ss=1)
        b.put(arcshell(.27, .37, .20, .76, 62, 298, 16, .045), {'o': q, 'i': q, '*': c}, 0, 0, 0)
        r.col(.56, .56, .43, 0, -.05)
        r.col(.74, .16, .74, 0, .29)
        for s in (-1, 1):
            r.col(.12, .50, .74, s * .31, .0)
        if sit:
            r.spot(sit, 'sit', name, 0, -.06, 180, .45)
        else:
            r.spot('cafe_armchair', 'sit', name, 0, -.06, 180, .45)


def chairback(c, col):
    """扶手椅的弧面：一道道竖褶，上下包边，一圈铜钉。"""
    w, h = c.w, c.h
    lo, hi = tone(col, -.055), tone(col, .05)
    c.vgrad(0, 0, w, h, tone(col, .02), tone(col, -.03))
    n = 16
    for i in range(n):
        x0, p = i * w / n, w / n
        c.vgrad(x0, 9, x0 + p * .34, h - 9, hi, tone(col, .015))
        c.rect(x0 + p * .80, 9, x0 + p * .93, h - 9, tone(col, -.03))
        c.rect(x0 + p * .93, 9, x0 + p, h - 9, lo)
    c.rect(0, 0, w, 9, tone(col, .035))
    c.rect(0, 8, w, 9.6, lo)
    c.rect(0, h - 9, w, h, tone(col, -.02))
    c.rect(0, h - 10, w, h - 8.6, lo)
    for i in range(n * 2):
        c.ell((i + .5) * w / n / 2, h - 4.4, 1.7, 1.7, '#E9C479', '#A8783C', .7)


# ------------------------------------------------------------------ 座位

def bentwood(K, x, y, face, sit, name):
    b, r, sw = K.b, K.r, K.sw
    w = sw('#6E4230', hi='#C58B62')
    with b.at(x, y, 0, face=face, name='曲木椅'):
        b.put(tube([(sin(tau * i / 16) * .205, -cos(tau * i / 16) * .205, .445) for i in range(16)], .019, 6, closed=True, up=(0, 0, 1)), w)
        b.put(disc(.198, 16, .452), K.cell('cane', 96, 96, cane))
        b.put(disc(.198, 16, .436, up=False), sw('#C79A5C'))
        for s in (-1, 1):
            b.put(tube([(s * .13, -.15, .44), (s * .155, -.185, .22), (s * .165, -.20, 0)], [.018, .016, .013], 7), w)
        hoop = smooth_path([(-.165, .225, 0), (-.15, .175, .30), (-.165, .175, .46), (-.185, .235, .70), (-.13, .275, .88), (0, .285, .925), (.13, .275, .88), (.185, .235, .70), (.165, .175, .46), (.15, .175, .30), (.165, .225, 0)], 2)
        b.put(tube(hoop, .0145, 6), w)
        inn = smooth_path([(-.09, .185, .46), (-.105, .235, .68), (0, .27, .81), (.105, .235, .68), (.09, .185, .46)], 3)
        b.put(tube(inn, .011, 5), w)
        b.put(tube([(sin(tau * i / 12) * .165, -cos(tau * i / 12) * .165, .24) for i in range(12)], .009, 4, closed=True, up=(0, 0, 1)), w)
        r.col(.44, .46, .44)
        r.col(.40, .08, .92, 0, .24)
        r.spot(sit, 'sit', name, 0, -.02, 180, .455)


def barstool(K, x, y, face, sit, col='#B96A3C', h=.74):
    b, r, sw, brass = K.b, K.r, K.sw, K.brass
    with b.at(x, y, 0, face=face, name='高脚凳'):
        b.put(lathe([(.10, h - .055), (.165, h - .05), (.178, h - .03), (.170, h - .008), (.12, h), (0, h + .004)], 18, crease=80), sw(col, hi='#EFA877'))
        b.put(lathe([(.150, h - .068), (.176, h - .066), (.176, h - .048), (.150, h - .05)], 18), brass)
        for i in range(4):
            a = tau * (i + .5) / 4
            b.put(tube([(cos(a) * .11, sin(a) * .11, h - .06), (cos(a) * .205, sin(a) * .205, 0)], [.017, .013], 7), K.WAL.but(grain='z'))
        b.put(tube([(sin(tau * i / 14) * .172, -cos(tau * i / 14) * .172, .24) for i in range(14)], .009, 5, closed=True, up=(0, 0, 1)), brass)
        r.col(.36, .36, h - .015)
        if sit:
            r.spot(sit, 'sit', '窗边高脚凳', 0, 0, 180, h)


def booth(K, x, y, face, sit):
    """高背卡座，竖褶绒面。"""
    b, r, sw = K.b, K.r, K.sw
    ve, vd = sw('#4B8A6C', hi='#8CC4A2'), sw('#35674F')
    with b.at(x, y, 0, face=face, name='卡座'):
        w = 1.16
        b.put(box(w - .014, .524, .30, .010, 'bk'), K.WAL, 0, .002, 0)
        b.put(soft(w - .06, .50, .15, .04, 2, .015), ve, 0, -.03, .30)
        b.put(box(w, .06, 1.24, .012, 'b', n=(1, 1, 3)), K.WAL, 0, .29, 0)
        b.put(box(w - .06, .05, .74, .010, 'kb'), vd, 0, .245, .44)
        b.put(fluted(w - .10, .70, 9, .045, 5), {'*': ve}, 0, .222, .46)
        b.put(box(w + .04, .11, .035, .010), K.WAL, 0, .29, 1.24)
        for s in (-1, 1):
            b.put(ball(.03, seg=10, rows=6), K.brass, s * (w / 2 - .04), .29, 1.30)
            b.put(cyl(.012, .02, 8, 0), K.brass, s * (w / 2 - .04), .29, 1.27)
        r.col(w, .62, .44, 0, 0)
        r.col(w + .04, .16, 1.3, 0, .27)
        r.spot(sit, 'sit', '绿绒卡座', .14 if face == 0 else -.14, -.06, 180, .455)  # 靠走道坐


def candle(K, x, y, z):
    b, sw = K.b, K.sw
    b.put(lathe([(.032, 0), (.036, .005), (.036, .06), (.031, .06), (.030, .02), (0, .02)], 10), sw('#F6EBD4'), x, y, z)
    b.put(ball(.008, .008, .018, 6, 5), K.S.sw('#FFC46B', k=.05), x, y, z + .05)


def tables(K):
    b, r, sw, brass, GLS = K.b, K.r, K.sw, K.brass, K.GLS
    mar = sw('#F7F2EC')
    # 一号：窗角大理石小圆桌
    with b.at(6.75, 1.55, 0, name='圆桌'):
        b.put(cyl(.34, .028, 28, .008, bottom=True), {'t': K.cell('marble', 170, 170, marble), '*': mar}, z=.72)
        b.put(lathe([(.335, .715), (.345, .72), (.345, .738), (.338, .738)], 28), brass)
        b.put(lathe([(.21, 0), (.215, .015), (.10, .035), (.032, .06), (.026, .12), (.036, .30), (.024, .42), (.024, .66), (.06, .71), (.16, .72)], 16, crease=45), sw('#34333D'))
        r.col(.62, .62, .75)
        cup(K, -.16, -.08, .748, '#FFFDF6', .045, .06, saucer='#FFFDF6', drink=K.cell('latte0', 64, 64, lambda c: latte(c, 0)), hang=20)
        cup(K, .17, .06, .748, '#5B8A70', .045, .06, saucer='#FFFDF6', drink=K.cell('latte1', 64, 64, lambda c: latte(c, 1)), hang=200)
        with b.at(0, .0, .748, face=30):
            b.put(cyl(.075, .008, 14, .002), sw('#FFFDF6'))
            with b.at(0, 0, .008, face=200):
                food.cakeslice(K, 'berry', .9)
        candle(K, .02, .19, .748)
    bentwood(K, 5.97, 1.55, 90, 'cafe_date1_a', '窗角圆桌')
    bentwood(K, 7.53, 1.55, 270, 'cafe_date1_b', '窗角圆桌')
    # 二号：绿绒卡座
    booth(K, 7.38, 3.68, 0, 'cafe_date2_a')
    booth(K, 7.38, 5.52, 180, 'cafe_date2_b')
    with b.at(7.52, 4.60, 0, name='卡座桌'):
        b.put(slab(rrect(.90, .66, .07, 4), .035, .010, bottom=True), K.WAL, 0, 0, .705)
        b.put(tube([(-.18, 0, .712), (-.18, 0, .022)], .032, 12, False), sw('#34333D'))
        b.put(slab(rrect(.42, .42, .1, 3), .03, .010), sw('#34333D'), -.18, 0, 0)
        r.col(.90, .66, .74)
        cup(K, -.20, -.17, .74, '#E9785C', .045, .06, saucer='#FFFDF6', drink=K.cell('latte1', 64, 64, lambda c: latte(c, 1)))
        cup(K, -.16, .18, .74, '#FFFDF6', .045, .06, saucer='#FFFDF6', drink=K.cell('latte2', 64, 64, lambda c: latte(c, 2)), hang=180)
        candle(K, .18, 0, .74)
        with b.at(.30, -.12, .74, face=200):
            b.put(prism([(-.05, 0), (.05, 0), (.05, .13), (-.05, .13)], .008, .002, back=True), {'f': K.cell('tcard', 80, 104, lambda c: [c.rect(0, 0, 80, 104, GREEN), c.text(40, 28, '预留', 'xiaowei', 24, '#F6EBD4'), c.moon(40, 62, 13, '#F2D08A', GREEN), c.text(40, 90, '两位', 'xiaowei', 13, '#F2D08A')]), '*': brass}, 0, 0, 0, rx=-12)
    # 三号：地毯上的两张扶手椅
    with b.at(2.4, 3.9, 0, name='圆地毯'):
        g = slab([(cos(tau * i / 36) * 1.28, sin(tau * i / 36) * 1.28) for i in range(36)], .012, .005)
        b.put(g, {'t': K.cell('rug', 236, 236, rug_round), '*': sw('#A84C3E')})
    with b.at(2.4, 3.9, 0, name='小圆桌'):
        b.put(cyl(.30, .03, 26, .010, bottom=True), K.OAK, z=.56)
        for i in range(3):
            a = tau * i / 3 + .5
            b.put(tube([(cos(a) * .10, sin(a) * .10, .56), (cos(a) * .27, sin(a) * .27, .012)], [.022, .013], 8), K.WAL.but(grain='z'))
        b.put(cyl(.13, .02, 14, .005, bottom=True), K.WAL, z=.54)
        r.col(.52, .52, .6)
        cup(K, -.13, -.08, .59, '#FFFDF6', .045, .06, saucer='#5B8A70', drink=K.cell('latte0', 64, 64, lambda c: latte(c, 0)))
        cup(K, .13, .07, .59, '#F2D08A', .045, .06, saucer='#FFFDF6', drink=K.cell('latte1', 64, 64, lambda c: latte(c, 1)), hang=180)
        with b.at(-.02, .13, .59, face=160):
            b.put(box(.13, .18, .016, .003, 'b'), {'t': K.cell('bookc', 80, 110, lambda c: [c.rect(0, 0, 80, 110, '#E9785C'), c.rect(8, 8, 72, 102, None, 2, '#F6EBD4', 1.4), c.text(40, 34, '夜航', 'xiaowei', 26, '#FFF6E4'), c.moon(40, 72, 13, '#F6D98E', '#E9785C')]), '*': sw(PAPER)})
    armchair(K, 1.50, 3.9, 90, '#C9744A', 'cafe_date3_a', '地毯边的扶手椅')
    armchair(K, 3.30, 3.9, 270, '#C9744A', 'cafe_date3_b', '地毯边的扶手椅')
    # 窗边长吧台
    with b.at(3.25, .34, 0, name='窗边吧台'):
        W = 3.40
        b.put(box(W, .44, .05, .014, '', n=(12, 2, 1)), K.WAL, 0, .02, 1.02)
        for i in range(4):
            x = -W / 2 + .15 + i * (W - .3) / 3
            b.put(box(.05, .36, .04, .006), sw('#34333D'), x, .0, .98)
            b.put(tube([(x, .15, .98), (x, .15, .0)], .020, 9, False), sw('#34333D'))
            b.put(cyl(.05, .014, 10, .004), sw('#34333D'), x, .15, 0)
            b.put(tube([(x, .15, .55), (x, -.12, .98)], .010, 6, False), brass)
        r.col(W, .46, 1.07, 0, .02)
        # 有人刚离开的电脑
        with b.at(-.72, .02, 1.07, face=0):
            b.put(box(.31, .21, .014, .005), {'t': K.cell('kbd', 130, 88, laptop_kb), '*': sw('#D9D6DF')})
            with b.at(0, .105, .012, rx=-18):
                b.put(box(.31, .010, .20, .004), {'f': K.glow('lap', 150, 98, laptop_scr), 'k': K.cell('lapb', 60, 40, lambda c: [c.rect(0, 0, 60, 40, '#C9C5D2'), c.whale(29, 21, 9, '#8E8A9A', '#B5B1C2')]), '*': sw('#D9D6DF')}, 0, -.005, 0)
        cup(K, -.42, -.02, 1.07, '#FFFDF6', .045, .06, saucer='#FFFDF6', drink=K.cell('latte2', 64, 64, lambda c: latte(c, 2)))
        for i, (c, hh) in enumerate((('#5C9A76', .2), ('#E9785C', .15), ('#F2D08A', .18))):
            with b.at(.95 + i * .19, .10, 1.07):
                pot(K, .055, .085, c, style='taper')
                for q in range(7):
                    leafcard(b, L_LONG, hh * .8, .04, 0, 0, .07, yaw=q * 51 + i * 20, up=58, droop=.45, nv=2)
        with b.at(.30, 0, 1.07, face=15):
            bookstack(K, 0, 0, 0, ['#5B6FA8', '#F2D08A'], 2, 6)
    for i, x in enumerate((2.05, 2.85, 3.65, 4.45)):
        barstool(K, x, .98, 180, f'cafe_window_{i + 1}')


def marble(c):
    c.rect(0, 0, c.w, c.h, '#F9F5F0')
    rg = random.Random(6)
    with c.soft(1.6):
        for i in range(9):
            y = rg.uniform(0, c.h)
            c.line(c.curve([(0, y), (c.w * .3, y + rg.uniform(-26, 26)), (c.w * .65, y + rg.uniform(-26, 26)), (c.w, y + rg.uniform(-30, 30))]), al('#B9B2C6', rg.uniform(.35, .8)), rg.uniform(1, 3))


def laptop_kb(c):
    c.rect(0, 0, c.w, c.h, '#D9D6DF')
    for j in range(4):
        for i in range(11):
            c.rect(9 + i * 10.3, 8 + j * 10, 17.5 + i * 10.3, 16.5 + j * 10, '#4A4856', 1.5)
    c.rect(44, 54, 86, 80, '#C5C1CF', 3)


def laptop_scr(c):
    c.vgrad(0, 0, c.w, c.h, '#FDFBF4', '#F1ECE2')
    c.rect(0, 0, c.w, 10, '#33485F')
    c.text(8, 28, '期中论文_最终版_真的最终.docx', 'sansb', 9, '#33485F', 'lm', maxw=134)
    for i in range(6):
        c.line([(9, 42 + i * 8), (c.w - 12 - (i * 23) % 50, 42 + i * 8)], '#A9B4C4', 1.8)
    c.line([(60, 82), (60, 90)], '#E9785C', 1.6)


# ------------------------------------------------------------------ 门口、右墙

def sleeping_cat(K, x, y, z, face):
    """蜷着睡的橘猫。"""
    b, r, sw = K.b, K.r, K.sw
    fur = K.cell('fur', 120, 60, lambda c: [c.vgrad(0, 0, 120, 60, '#F0A552', '#F9D9A4')] + [c.stroke([(8 + i * 14, 0), (11 + i * 14, 14), (9 + i * 14, 28)], 5, 1, '#D27F32') for i in range(8)])
    with b.at(x, y, z, face=face, name='猫'):
        b.put(ball(.17, .13, .085, 16, 7), fur, 0, 0, .075)
        b.put(ball(.10, .09, .075, 12, 6), fur, .07, .03, .085)
        b.put(tube(smooth_path([(.15, .03, .04), (.12, -.10, .035), (.0, -.145, .035), (-.10, -.12, .035)], 4), [lerp(.028, .018, i / 12) for i in range(13)], 7), sw('#E8973F'))
        with b.at(-.115, -.055, .085, face=196):
            b.put(ball(.062, .055, .050, 12, 7), K.cell('catface', 150, 72, catface))
            for s in (-1, 1):
                b.put(lathe([(.022, 0), (.0, .038)], 5), sw('#E8973F'), s * .033, .005, .038, ry=s * 14)
        b.put(ball(.028, .022, .016, 8, 5), sw('#FFF6E4'), -.10, -.115, .02)
        r.spot('cafe_cat', 'cat', '店猫 拿铁', 0, -.75, 0, z=-z)


def catface(c):
    c.vgrad(0, 0, c.w, c.h, '#EE9F49', '#F7CB8C')
    m = c.w / 2
    c.ell(m, c.h * .66, 17, 11, '#FFF6E4')
    for s in (-1, 1):
        c.arc(m + s * 15, c.h * .46, 6.5, 4.5, 10, 170, '#5A3424', 2.2)
        c.line([(m + s * 10, c.h * .64), (m + s * 27, c.h * .60)], '#FFF6E4', 1)
    c.poly([(m - 3.4, c.h * .56), (m + 3.4, c.h * .56), (m, c.h * .62)], '#E07A6A')
    c.arc(m - 4, c.h * .64, 4, 3.4, 10, 170, '#5A3424', 1.5)
    c.arc(m + 4, c.h * .64, 4, 3.4, 10, 170, '#5A3424', 1.5)
    for q in (-9, 0, 9):
        c.stroke([(m + q, 2), (m + q * .7, 16)], 4, 1, '#D27F32')


def entry(K):
    b, r, sw, brass, WAL = K.b, K.r, K.sw, K.brass, K.WAL
    mat_rug(K, K.cell('doormat', 190, 118, doormat), 1.25, .78, 0, .72, 0, .014, 180, '#4E3D33')
    # 小窗下的矮柜、绿植、书报
    with b.at(-2.45, .1, 0, face=0, name='矮柜'):
        b.put(box(1.9, .34, .06, 0, 'bkt'), sw(INK), 0, -.16, 0)
        hole = [[(x - .27, .08), (x - .27, .56), (x + .27, .56), (x + .27, .08)] for x in (-.62, 0, .62)]
        b.put(prism([(-.95, 0), (.95, 0), (.95, .62), (-.95, .62)], .335, .008, holes=hole), WAL, 0, -.36, .06)
        b.put(card(1.80, .54), sw('#4E3428'), 0, -.030, .10)
        b.put(box(1.96, .40, .035, .010, 'k', n=(6, 1, 1)), WAL, 0, -.20, .68)
        for i in range(3):
            x = -.62 + i * .62
            with b.at(x, -.19, .14, face=180):
                xx, q = -.255, 0
                while xx < .20:
                    wd = (.052, .085, .040, .070, .060)[(q * 2 + i) % 5]
                    b.put(box(wd - .004, .24, (.33, .38, .30, .35)[(q + i) % 4], .004, 'kb'), sw(['#E9785C', '#F2D08A', '#5B6FA8', '#F6EBD4', '#5C9A76', '#B9CBE0'][(q * 5 + i * 2) % 6]), xx + wd / 2, .012 * (q % 3), 0)
                    xx += wd
                    q += 1
        r.col(1.96, .42, .72, 0, -.20)
        plant(K, 'mons', .62, -.22, .715, .62, '#F4EFE6', 11, potr=.16, poth=.24, style='round')
        with b.at(-.55, -.2, .715):
            sleeping_cushion(K)
        # 面向房间时猫在窗台边
    sleeping_cat(K, -1.90, .31, .715 + .07, 0)
    # 雨伞桶、衣帽架
    with b.at(-1.22, .42, 0, name='伞桶'):
        b.put(lathe([(.12, 0), (.14, .02), (.15, .46), (.158, .47), (.146, .47), (.13, .06), (0, .06)], 16, crease=40), brass)
        for i, (c, a) in enumerate((('#E9785C', 12), ('#5B6FA8', -10), ('#F6EBD4', 4))):
            with b.at(-.05 + i * .05, .02 - i * .03, .07, rx=a * .5, ry=a):
                b.put(lathe([(.006, 0), (.03, .12), (.034, .40), (.012, .56)], 8, crease=60), sw(c))
                wire(b, [(0, 0, .56), (0, 0, .70), (.03, 0, .74), (.06, 0, .70)], .008, sw('#7A4B34'))
        r.col(.30, .30, .75)
    with b.at(-3.68, .62, 0, name='衣帽架'):
        b.put(tube([(0, 0, .02), (0, 0, 1.78)], .022, 10), WAL.but(grain='z'))
        for i in range(4):
            a = tau * i / 4 + .4
            wire(b, [(0, 0, .30), (cos(a) * .12, sin(a) * .12, .12), (cos(a) * .24, sin(a) * .24, .012)], .014, WALN(K))
            wire(b, [(0, 0, 1.55), (cos(a) * .10, sin(a) * .10, 1.56), (cos(a) * .15, sin(a) * .15, 1.66)], .010, brass)
        b.put(ball(.035, seg=10, rows=6), brass, 0, 0, 1.80)
        # 挂着的围巾和贝雷帽
        with b.at(.13, .05, 0, face=120):
            b.put(sheet(lambda u, v: ((u - .5) * .16, .03 * sin(u * 9) + .0, 1.02 + v * .62), 6, 4, two=True), K.cell('scarf', 64, 160, lambda c: [c.rect(0, 0, 64, 160, '#C94F43')] + [c.rect(0, 12 + i * 26, 64, 20 + i * 26, '#F2D08A' if i % 2 else '#F6EBD4') for i in range(6)]), sway=lambda a, q, c: (1.64 - c) * .8)
        b.put(ball(.13, .13, .05, 14, 6), sw('#5B6FA8'), -.10, -.10, 1.70, ry=18)
        r.col(.34, .34, 1.8)
    # 右墙：霓虹字、画、壁灯
    with b.at(X1, 4.6, 0, face=270, name='右墙'):
        with b.at(0, 0, 2.05):
            b.put(box(1.36, .035, .56, .012, 'k'), {'f': K.glow('neon', 340, 140, neon), '*': sw('#2F5245')}, 0, -.0175, 0)
        for i, (x, k) in enumerate(((-.42, 0), (.42, 3))):
            with b.at(x, 0, 1.24):
                pic(K, K.cell('poster%d' % k, 150, 200, lambda c, q=k: poster(c, q)), .36, .48, WAL, f=.03)
    with b.at(X1, 1.75, 1.30, face=270):
        pic(K, K.cell('poster1', 150, 200, lambda c: poster(c, 1)), .54, .72, WAL, x=0, f=.035)
    # 烘豆间的右墙：豆子产地图，上面一盏画灯；旁边一块搁板放样品罐
    with b.at(X1, 7.34, 1.42, face=270, name='产地图'):
        pic(K, K.cell('beanmap', 400, 232, beanmap), 1.62, .94, WAL, f=.045, d=.035)
        b.put(tube([(-.30, -.13, 1.16), (.30, -.13, 1.16)], .022, 8), brass)
        for s in (-1, 1):
            b.put(tube([(s * .16, 0, 1.13), (s * .16, -.13, 1.16)], .007, 5, False), brass)
        b.put(box(.52, .012, .006, 0, 't'), K.GLO, 0, -.13, 1.134)
    with b.at(X1, 8.62, 1.50, face=270, name='样品架'):
        for z in (0, .36):
            b.put(box(.62, .17, .028, .007, 'k'), WAL, 0, -.085, z)
            for i in range(4):
                jar(K, -.225 + i * .15, -.085, z + .028, K.cell('beans', 128, 128, beans).part(0, 0, .8, .8) if (i + (z > 0)) % 3 else sw('#B9CF9A'), .15, .05, '#D8AE5E', seg=8, knob=False,
                    label=K.cell('smp%d' % i, 50, 34, lambda c, q=i: [c.rect(0, 0, 50, 34, PAPER), c.text(25, 18, ('浅烘', '中烘', '深烘', '生豆')[q], 'xiaowei', 17, '#5A3424')]))
        for s in (-1, 1):
            b.put(box(.018, .10, .66, .004, 'k'), brass, s * .29, -.05, -.14)
    plant(K, 'ficus', 7.62, 2.72, 0, 1.12, '#E8DCC4', 6, potr=.20, poth=.36, style='round', band=GREEN)
    r.col(.42, .42, 1.2, 7.62, 2.72)
    # 后墙左段：书架
    with b.at(-2.62, D, 0, name='书架'):
        w, h, d = 1.80, 2.30, .34
        for s in (-1, 1):
            b.put(box(.04, d, h, .006, 'kb'), WAL, s * (w / 2 - .02), -d / 2, 0)
        b.put(box(w - .08, .016, h - .1, 0, 'kbtlr'), sw(GREEN_D), 0, -.010, .06)
        zs = (.06, .50, .92, 1.34, 1.76, h - .04)
        for i, z in enumerate(zs):
            b.put(box(w - .08, d - .02, .03, .004, 'k' + ('' if i else 'b'), n=(3, 1, 1)), WAL, 0, -d / 2 - .0 + .005, z)
        b.put(box(w + .06, d + .04, .05, .012, 'k'), WAL, 0, -d / 2 - .02, h)
        b.put(box(w - .06, d - .06, .06, 0, 'kbt'), sw(INK), 0, -d / 2 + .01, 0)
        pal = ['#E9785C', '#3B6350', '#F2D08A', '#5B6FA8', '#F6EBD4', '#8A3E38', '#8FB5C9', '#C98A5E', '#5C9A76']
        for i, (z, a, l) in enumerate(((.09, -.84, .92), (.53, -.84, .60), (.53, .14, .68), (.95, -.84, 1.0), (1.37, -.46, .62), (1.37, .52, .30), (1.79, -.84, .74))):
            books(K, a, -.05, z, l, pal, 40 + i, (.22, .34) if z < .5 else (.20, .32), .20)
        with b.at(.50, -.16, .09):
            for i in range(3):
                b.put(box(.30, .24, .075, .010), sw(('#D9B98C', '#5B8A70', '#F6EBD4')[i]), -.02 + .03 * i, 0, i * .076, rz=i * 6 - 5)
        with b.at(-.68, -.16, 1.37):
            b.put(lathe([(.05, 0), (.055, .01), (.016, .03), (.012, .08)], 12), brass)
            b.put(ball(.085, seg=14, rows=8), K.cell('globe', 120, 60, globe), z=.165)
            b.put(tube([(sin(math.radians(t)) * .10, 0, .165 - cos(math.radians(t)) * .10) for t in range(0, 181, 20)], .006, 5), brass)
        pothos(K, .72, -.17, 1.79, 6, .75, 9, '#F4EFE6', .085)
        with b.at(.30, -.14, .95, face=190):
            pic(K, K.cell('poster0', 150, 200, lambda c: poster(c, 0)), .17, .225, '#D8AE5E', f=.012, d=.02)
        with b.at(.62, -.15, .95):
            b.put(box(.18, .11, .12, .012), sw('#C94F43'), 0, 0, 0)
            b.put(cyl(.035, .012, 12, .003), sw('#F6EBD4'), 0, -.055, .06, rx=90)
        with b.at(.20, -.13, 1.79):
            clock_small(K)
        r.col(w + .04, d + .06, h + .05, 0, -d / 2)
        r.spot('cafe_bookshelf', 'item', '书架', 0, -.95, 0)


def sleeping_cushion(K):
    b, sw = K.b, K.sw
    b.put(soft(.44, .34, .075, .035, 3, .008, plan=.12), sw('#C94F43'), -.0, .01, 0)


def globe(c):
    c.rect(0, 0, c.w, c.h, '#7FB6D6')
    rg = random.Random(3)
    for i in range(9):
        x, y = rg.uniform(0, c.w), rg.uniform(12, c.h - 12)
        for q in range(4):
            c.ell(x + rg.uniform(-10, 10), y + rg.uniform(-6, 6), rg.uniform(5, 11), rg.uniform(3, 7), rg.choice(['#8FBF7A', '#E3C97E']))


def clock_small(K):
    b, sw = K.b, K.sw
    b.put(cyl(.06, .05, 18, .008, bottom=True), {'t': K.cell('clk0', 128, 128, lambda c: None), '*': sw('#C94F43')}, 0, .025, .075, rx=90)
    for s in (-1, 1):
        b.put(ball(.022, .022, .015, 8, 4, z0=0), K.brass, s * .035, 0, .13, ry=s * 25)
        b.put(cyl(.006, .03, 6, 0, top=False), K.brass, s * .035, 0, .0)
    b.put(box(.006, .003, .036, 0), sw(INK), 0, -.028, .075)
    b.put(box(.028, .003, .006, 0), sw(INK), .013, -.028, .073)


# ------------------------------------------------------------------ 布局

def layout(K):
    r = K.r
    r.spawn('main', 0, 1.35, 0)
    r.spot('cafe_order', 'shop', '吧台点单', .55, 6.12, 0)
    r.spot('cafe_menu', 'board', '黑板菜单', 2.1, 5.75, 0)
    r.spot('cafe_roaster', 'look', '烘豆机', 5.95, 6.15, 45)
    r.spot('cafe_neon', 'photo', '霓虹字', 5.6, 4.6, 90)
    r.spot('cafe_pickup', 'talk', '取餐处', 3.9, 6.12, 0)
    r.stand(.45, 7.95, 180, 'work', 'staff')
    r.stand(3.1, 7.90, 0, 'work', 'staff')
    r.stand(5.55, 7.62, 60, 'work', 'staff')
    r.stand(1.35, 5.55, 0, 'queue', 'student')
    r.stand(1.60, 4.98 + .05, 0, 'queue', 'adult')
    r.stand(-1.50, 7.4, 280, 'stand', 'any')
    r.stand(5.1, 2.6, 200, 'phone', 'student')
    r.stand(-1.35, 2.4, 300, 'chat', 'student')
    r.stand(-1.75, 1.85, 120, 'chat', 'student')
    r.stand(4.75, 5.4, 90, 'lean', 'adult')
    N = [(0, 0), (0, 1.35), (0, 3.0), (0, 4.9), (.5, 5.85), (-1.3, 3.2), (-1.42, 5.6), (-1.80, 7.75), (3.4, 5.78), (5.2, 5.65), (4.9, 4.4), (4.9, 2.4), (2.6, 2.1), (1.0, 1.75)]
    E = [(0, 1, 1.4), (1, 2, 1.6), (2, 3, 1.6), (3, 4, 1.4), (2, 5, 1.2), (5, 6, 1.2), (6, 7, 1.0), (3, 6, 1.2), (4, 8, 1.2), (8, 9, 1.2), (9, 10, 1.4), (10, 11, 1.4), (11, 12, 1.0), (12, 13, 1.0), (13, 1, 1.0)]
    r.walk(N, E)
    for x, y, z, rg in ((2.4, 3.9, 2.0, 4.2), (7.35, 4.6, 1.8, 3.6), (-2.35, 4.6, 2.1, 4.4), (.6, 7.3, 2.45, 4.0), (3.6, 7.3, 2.45, 4.0), (3.25, .8, 2.0, 3.6), (6.75, 1.55, 1.95, 3.4), (6.75, 7.6, 2.6, 3.8), (-2.6, 8.0, 2.3, 3.4)):
        r.lamp(x, y, z, '#FFD39A', rg, 'indoor')
    r.sound('indoor', 2, 5, 1.5, 9)
    r.area('吧台', 1.9, 7.6, 6.2, 3.0)
    r.area('沙发和旧唱机', -2.6, 5.6, 2.8, 5.0)
    r.area('窗边', 4.6, 1.3, 6.6, 2.2)
    r.area('卡座', 7.2, 4.6, 1.6, 2.6)
    r.area('烘豆间', 6.75, 8.0, 2.5, 2.2)
    r.cam('door', (0.0, .55, 1.6), (1.55, 6.6, 1.42), 72)
    r.cam('bar', (1.0, 4.55, 1.6), (2.0, 8.6, 1.62), 74)
    r.cam('lounge', (1.1, 6.1, 1.6), (-3.7, 4.9, 1.30), 70)
    r.cam('date', (4.6, 6.35, 1.6), (7.0, 2.4, 1.05), 70)
    r.cam('window', (-.9, 5.4, 1.6), (4.4, .6, 1.2), 70)
    r.cam('roaster', (4.55, 5.35, 1.6), (6.75, 8.4, 1.25), 66)
