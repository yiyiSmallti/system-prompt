# -*- coding: utf-8 -*-
"""像素乐园 PIXEL LAND：暗场、品红加青的霓虹，十一种机台，发光的地面线条。"""
import math
import random

import pixels as X
from kit import (G, Tile, archpoly, arcpts, ball, box, card, cyl, disc, floor, frame, lathe, lerp, loft, prism, rrect, sheet, slab, smooth_path, soft, text3d, tube, wall)
from paint import al, fontpath, hx, mat, mix, rgb, tone
from props import (Kit, L_NET, arcshell, board, cabinet, casing, curtain, door_jamb, extr, mat_rug, outside, pic, shell, sidepanel, slide_doors, trim, window, wire)

sin, cos, pi, tau = math.sin, math.cos, math.pi, math.tau
MG, CY, YL, VI, GR, OR = X.MG, X.CY, X.YL, X.VI, X.GR, X.OR
DK, DK2, DK3, WH = '#1D1638', '#2A1F55', '#3E2F80', '#F2EEFC'
X0, X1, D, H = -7.0, 7.0, 10.0, 3.8
LOOK = {'day': dict(Ambient=(.90, .88, .98), LampAmt=.30), 'night': dict(Ambient=(.30, .26, .46), LampAmt=.80, Glow=.70), 'bloom': dict(k=.42, thr=196, r=12)}


def px(K, key, k, im):
    """低分辨率像素图登记成一格，放大 k 倍，边缘保持锐利。"""
    return K.glow(key, im.width * k, im.height * k, lambda c: c.paste(im, 0, 0, c.w, c.h, True), ss=1)


def build():
    K = Kit('arcade', 'Arcade', '像素乐园 PIXEL LAND', 90, ah=1024, gw=2048, gh=1024)
    b, r, sw = K.b, K.r, K.sw
    mat('M_Arcade_Props', 'opaque', '#FFFFFF', '#B3A6E2', tex='arcade_atlas.png')
    mat('M_Arcade_Sign', 'sign', '#FFFFFF', '#F1EAFF', tex='arcade_glow.png', night=1.8)
    mat('M_Arcade_Lamp', 'lamp', '#FFFFFF', '#F1EAFF', tex='arcade_glow.png', night=2.4)
    mat('M_Arcade_Floor', 'ground', '#E6DEFF', '#B3A6E2', tex='carpet.png')
    mat('M_Arcade_Wall', 'opaque', '#352A74', '#2C2266', tex='pixwall.png')
    mat('M_Arcade_Ceil', 'opaque', '#211A48', '#201945', tex='plaster.png')
    K.N = {c: K.light(c) for c in (MG, CY, YL, VI, GR, OR, '#FFFFFF')}
    K.WLT = K.S.sw('#FFFFFF', k=.05, mat='M_Arcade_Lamp')
    K.LM = {c: K.S.sw(c, k=.05, mat='M_Arcade_Lamp') for c in (MG, CY, YL, VI)}
    K.dk, K.dk2, K.dk3, K.wh = sw(DK, hi='#6A5AB8'), sw(DK2, hi='#7E6CD0'), sw(DK3, hi='#9C8AEC'), sw(WH)
    K.ch = sw('#B9B6D2', hi='#FFFFFF')
    mat('M_Arcade_Glass', 'glass', '#9FE8FF', '#8FC8F4', alpha=.09)
    K.GLS = Tile('M_Arcade_Glass', 1, 1, jit=False)
    house(K)
    big_sign(K)
    claws(K)
    ringbeat(K, -4.30, 9.28, 180, 1)
    ringbeat(K, -3.02, 9.28, 180, 2)
    photobooth(K)
    prize(K)
    dance(K)
    race(K, 5.95, 1.95, 1)
    race(K, 5.95, 3.35, 2)
    hoop(K, 5.72, 4.92, 1)
    hoop(K, 5.72, 6.06, 2)
    drum(K, 3.55, .72)
    hockey(K, -2.75, 4.35)
    fight(K, 2.55, 5.15)
    shooter(K, -2.30, .52, '星际快递', 'STAR COURIER', 'shoot', '#3C6CF0', CY)
    whack(K, -3.72, .62)
    gacha(K)
    lights(K)
    layout(K)
    return K


# ------------------------------------------------------------------ 画法

def neon(c, x, y, t, f, size, col, core='#FFFFFF', blur=6, st=2.6, sp=0, maxw=None, ga=.95):
    """霓虹字：外圈柔光、彩色描边、白芯。"""
    with c.soft(blur):
        c.text(x, y, t, f, size, al(col, ga), st=st + 2.4, sf=al(col, ga), sp=sp, maxw=maxw)
    c.text(x, y, t, f, size, core, st=st, sf=col, sp=sp, maxw=maxw)


def marquee(c, zh, en, col, col2, f='huangyou', dark='#1A1140', icon=None):
    w, h = c.w, c.h
    c.vgrad(0, 0, w, h, mix(col, dark, .30), mix(col2, dark, .45), horiz=True)
    for i in range(-2, 14):
        c.poly([(i * w / 10, h), (i * w / 10 + w * .05, h), (i * w / 10 + w * .05 + h * .6, 0), (i * w / 10 + h * .6, 0)], al('#FFFFFF', .07))
    c.rect(2, 2, w - 2, h - 2, None, 4, al('#FFFFFF', .85), 1.6)
    c.text(w / 2, h * .40, zh, f, h * .50, '#FFFFFF', st=2.4, sf=hx(mix(col, '#200A40', .55)), maxw=w * .84)
    c.text(w / 2, h * .80, en, 'pixel', max(9, h * .20), YL, sp=1.5, maxw=w * .8)
    if icon:
        icon(c)


def stripes(col, col2, bg):
    def f(c):
        c.vgrad(0, 0, c.w, c.h, tone(bg, .04), tone(bg, -.04))
        for i, (cc, a) in enumerate(((col, .2), (col2, .30), (YL, .37))):
            c.poly([(0, c.h * (a + .42)), (c.w, c.h * (a - .02)), (c.w, c.h * (a + .05)), (0, c.h * (a + .49))], cc)
        for x, y, q in ((.25, .22, 10), (.72, .78, 14), (.35, .88, 7)):
            c.star(c.w * x, c.h * y, q, al('#FFFFFF', .9))
    return f


def coindoor(c):
    w, h = c.w, c.h
    c.vgrad(0, 0, w, h, '#3A3068', '#2A2150')
    c.panel(w * .18, h * .18, w * .82, h * .86, '#4A4278', 4)
    for s in (.34, .66):
        c.rect(w * s - 9, h * .26, w * s + 9, h * .46, '#17122C', 2)
        c.rect(w * s - 6, h * .30, w * s + 6, h * .40, '#FF7A4A', 1.5)
        c.rect(w * s - 1, h * .28, w * s + 1, h * .42, '#FFE9B0')
        c.rect(w * s - 9, h * .62, w * s + 9, h * .78, '#17122C', 3)
    c.text(w / 2, h * .54, '1 币 1 局', 'sansb', 9, WH)
    c.ell(w * .5, h * .35, 2.6, None, '#C9C6DE')


def buttons6(c, side=1):
    w, h = c.w, c.h
    c.vgrad(0, 0, w, h, '#5A4AA0', '#2E2460')
    c.poly([(0, h * .75), (w, h * .25), (w, h * .42), (0, h * .92)], al(MG, .8))
    c.rect(3, 3, w - 3, h - 3, None, 4, al('#FFFFFF', .5), 1.2)


# ------------------------------------------------------------------ 房子

def house(K):
    b, r, sw = K.b, K.r, K.sw
    door, w1, w2 = (-1.02, 1.02, 0, 2.42), (-5.9, -4.75, .9, 2.7), (4.9, 6.05, .9, 2.7)
    WAL = Tile('M_Arcade_Wall', 1.6, grain='none', jit=False)
    base = sw('#241A4C')

    def inner(n):
        return [(0, .95, base), (.95, H, WAL)]
    shell(K, X0, X1, D, H, [door, w1, w2], inner, sw('#2A1F55'), floor_paint=Tile('M_Arcade_Floor', 2.6, world=True, jit=False), fstep=.5, step=.55)
    outside(K, X0, X1, H, K.cell('pave', 240, 90, paving))
    fr = sw('#3A2C78')
    for q in (door, w1, w2):
        casing(K, *q, fr, sill=q is not door)
    door_jamb(K, *door[:2], door[3], fr, sill=K.ch)
    slide_doors(K, .955, 2.35, fr, K.GLS, bottom=.16, stile=.07, handle='none', travel=.86, y=-.02, hp=K.ch)
    r.door('arcade', '出门', 0, 0, 180, 1.9)
    for q, k in ((w1, 0), (w2, 1)):
        window(K, *q, fr, K.GLS, cols=1)
        # 贴膜：下面大半截是像素图案，外面的光从上面漏进来
        with b.at((q[0] + q[1]) / 2, .035, q[2] + .06, face=0):
            b.put(card(1.02, 1.05), K.glow('film%d' % k, 104, 106, lambda c, k=k: film(c, k)))
    # 墙裙：竖棱板，压一条发光线
    segs = [((X0, .1), (X0, D)), ((X0, D), (X1, D)), ((X1, D), (X1, .1)), ((X1, .1), (1.13, .1)), ((-1.13, .1), (X0, .1))]
    for i, (p, q) in enumerate(segs):
        trim(b, p, q, 0, .02, .10, K.dk)
        trim(b, p, q, .93, .045, .05, K.dk3, .01)
        trim(b, p, q, .905, .022, .018, K.N[(CY, MG)[i % 2]], 0)
        L = math.dist(p, q)
        n = int(L / .56)
        dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        yaw = math.degrees(math.atan2(dy, -dx))
        for j in range(n):
            t = (j + .5) * L / n
            with b.at(p[0] + dx * t, p[1] + dy * t, .15, face=yaw):
                b.put(box(L / n - .07, .018, .70, .010, 'k'), sw('#30256A'), 0, -.009, 0)
    # 壁画
    ma, mb = px(K, 'mural0', 2, X.mural(0)), px(K, 'mural1', 2, X.mural(1))
    with b.at(X0, 4.0, 2.38, face=90, name='壁画'):
        neonframe(K, ma, 6.2, 1.085, CY)
    with b.at(X1, 3.9, 2.62, face=270, name='壁画'):
        neonframe(K, mb, 5.4, .945, MG)


def neonframe(K, cell, w, h, col, d=.05):
    b = K.b
    b.put(box(w + .10, .03, h + .10, .008, 'k'), K.dk, 0, -.015, 0)
    b.put(card(w, h), cell, 0, -.0325, .05)
    P = [(-w / 2, -.045, .05), (w / 2, -.045, .05), (w / 2, -.045, h + .05), (-w / 2, -.045, h + .05)]
    b.put(tube(P, .014, 5, closed=True, up=(0, 1, 0)), K.N[col])


def paving(c):
    c.rect(0, 0, c.w, c.h, '#B4ADBE')
    rg = random.Random(1)
    for j in range(4):
        x = -20 if j % 2 else 0
        while x < c.w:
            w = rg.uniform(34, 52)
            c.panel(x + 1, j * 23 + 1, x + w - 1, j * 23 + 22, tone('#D3CCDA', rg.uniform(-.04, .03)), 2)
            x += w


def film(c, k):
    w, h = c.w, c.h
    c.vgrad(0, 0, w, h, '#4C2C9C', '#1D1346')
    c.im.paste(_nearest((X.fight() if k else X.shooter()).crop((22, 30, 100, 86) if k else (0, 14, 84, 74)), c.im.size))
    c.vgrad(0, 0, w, 10, '#FF3EA5', '#8C5BFF')
    c.text(w / 2, h - 16, ('PLAY!', 'VS!')[k], 'pixel', 22, YL, st=2, sf='#200A40')


def _nearest(im, size):
    from PIL import Image
    return im.resize(size, Image.NEAREST)


def big_sign(K):
    """后墙大招牌，进门第一眼。"""
    b, r = K.b, K.r

    def art(c):
        w, h = c.w, c.h
        c.vgrad(0, 0, w, h, '#1C1244', '#241656')
        for i in range(0, w, 12):
            c.line([(i, 0), (i, h)], al('#5A44B0', .25), .8)
        for i in range(0, h, 12):
            c.line([(0, i), (w, i)], al('#5A44B0', .25), .8)
        neon(c, w * .385, h * .47, '像素乐园', 'huangyou', 78, MG, blur=9, st=3.4)
        neon(c, w * .79, h * .36, 'PIXEL', 'pixel', 44, CY, blur=7, st=2.4, sp=2)
        neon(c, w * .79, h * .72, 'LAND', 'pixel', 44, CY, blur=7, st=2.4, sp=2)
    with b.at(.05, D, 2.42, name='大招牌'):
        w, h = 5.6, 1.06
        b.put(box(w, .09, h, .02, 'k', n=(4, 1, 1)), {'f': K.glow('bigsign', 560, 106, art), '*': K.dk2}, 0, -.045, 0)
        P = [(x, -.10, z) for x, z in rrect(w - .06, h - .06, .12, 3, 0, h / 2)]
        b.put(tube(P, .017, 6, closed=True, up=(0, 1, 0)), K.N[MG])
        P = [(x, -.098, z) for x, z in rrect(w - .17, h - .17, .10, 3, 0, h / 2)]
        b.put(tube(P, .010, 5, closed=True, up=(0, 1, 0)), K.N[CY])
        for s in (-1, 1):
            with b.at(s * (w / 2 + .42), 0, .30):
                pixheart(K, .075, MG if s < 0 else CY)


def pixheart(K, u, col, rows=X.HEART, back=False):
    """立体像素块拼的小图案。"""
    b = K.b
    n, m = len(rows[0]), len(rows)
    for j, row in enumerate(rows):
        i = 0
        while i < n:
            if row[i] == '.':
                i += 1
                continue
            e = i
            while e < n and row[e] == row[i]:
                e += 1
            b.put(box((e - i) * u - .004, .06, u - .004, .006, '' if back else 'k'), K.N['#FFFFFF' if row[i] == 'b' else col], ((i + e) / 2 - n / 2) * u, -.03, (m - 1 - j) * u)
            i = e


# ------------------------------------------------------------------ 娃娃

def plush(K, kind, x, y, z, s=1.0, yaw=180, rx=0, seg=9):
    """毛绒玩偶：鲸鱼、熊、兔、星星、布丁、噪声体。"""
    b, sw = K.b, K.sw

    def face(key, bg, eye=DK, blush='#FF9CB0', mouth=True):
        def f(c):
            w, h = c.w, c.h
            c.vgrad(0, 0, w, h, tone(bg, .04), tone(bg, -.04))
            for q in (-1, 1):
                c.ell(w / 2 + q * w * .085, h * .52, w * .026, h * .075, eye)
                c.ell(w / 2 + q * w * .085 - 1, h * .49, w * .009, h * .022, '#FFFFFF')
                c.ell(w / 2 + q * w * .135, h * .64, w * .028, h * .035, blush)
            if mouth:
                c.arc(w / 2, h * .60, w * .022, h * .05, 20, 160, eye, 1.6)
        return K.cell('pf_' + key, 120, 56, f)
    with b.at(x, y, z, face=yaw, k=s, rx=rx, name='玩偶'):
        if kind == 'whale':
            b.put(ball(.13, .15, .11, seg, 6), face('whale', '#5B9CF0'), 0, 0, .105)
            b.put(ball(.115, .13, .06, seg, 4, z1=.2), sw('#EAF6FF'), 0, -.022, .062)
            for q in (-1, 1):
                b.put(ball(.055, .03, .018, 6, 3), sw('#4A86DC'), q * .05, .19, .19, ry=q * -28, rx=-20)
                b.put(ball(.05, .025, .014, 6, 3), sw('#4A86DC'), q * .135, .02, .06, ry=q * 32)
            b.put(tube([(0, .12, .12), (0, .18, .18)], [.05, .02], 6, False), sw('#5B9CF0'))
        elif kind in ('bear', 'bunny', 'cat', 'glitch'):
            c = {'bear': '#D9A066', 'bunny': '#FFD3E2', 'cat': '#FFF3DE', 'glitch': '#5A3AA8'}[kind]
            b.put(ball(.10, .085, .10, seg, 5), sw(c), 0, 0, .09)
            b.put(ball(.115, .10, .095, seg, 6), face(kind, c, eye=DK if kind != 'glitch' else YL, blush='#FF9CB0' if kind != 'glitch' else MG), 0, -.012, .235)
            for q in (-1, 1):
                if kind == 'bunny':
                    b.put(ball(.028, .018, .085, 6, 4), sw(c), q * .045, 0, .37, ry=q * 9)
                elif kind == 'bear':
                    b.put(ball(.038, .025, .038, 6, 4), sw(tone(c, -.05)), q * .08, 0, .315)
                else:
                    b.put(lathe([(.038, 0), (0, .07)], 4), sw(tone(c, -.03)), q * .065, 0, .295, ry=q * 14)
                b.put(ball(.04, .05, .034, 6, 3), sw(tone(c, -.03)), q * .06, -.07, .035)
                b.put(ball(.032, .032, .05, 6, 3), sw(tone(c, -.03)), q * .105, -.02, .12, ry=q * -28)
        elif kind == 'star':
            P = [((.17 if i % 2 == 0 else .085) * sin(-tau * i / 10), .136 + (.17 if i % 2 == 0 else .085) * cos(-tau * i / 10)) for i in range(10)]
            b.put(prism(P, .10, .035, back=True), {'f': K.cell('pf_star', 90, 90, lambda c: [c.rect(0, 0, 90, 90, '#FFD968'), c.ell(35, 48, 4, 6, DK), c.ell(55, 48, 4, 6, DK), c.ell(27, 57, 5, 3.4, '#FF9C7A'), c.ell(63, 57, 5, 3.4, '#FF9C7A'), c.arc(45, 53, 5, 5, 20, 160, DK, 2)]), '*': sw('#FFC94A')}, 0, -.05, 0)
        else:
            b.put(lathe([(.13, 0), (.14, .02), (.10, .15), (.085, .165), (0, .17)], seg, crease=45), face('pudding', '#FFE08A'))
            b.put(lathe([(.105, .135), (.102, .155), (.088, .172), (0, .178)], seg, crease=70), sw('#B4672E'))


# ------------------------------------------------------------------ 机台

def shadowbase(K, w, d, y=0):
    K.b.put(box(w, d, .05, 0, 'bt'), K.sw('#0F0B20'), 0, y, 0)


def stool(K, x, y, col=MG, h=.46):
    b, sw = K.b, K.sw
    with b.at(x, y, 0, name='圆凳'):
        b.put(lathe([(.17, 0), (.17, .012), (.05, .035), (.032, .06), (.032, h - .09)], 12, crease=45), K.ch)
        b.put(lathe([(.15, h - .10), (.175, h - .085), (.18, h - .03), (.15, h), (0, h + .006)], 14, crease=60), sw(col))
        K.r.col(.34, .34, h, 0, 0)


def claw(K, x, y, i, col, kinds):
    b, r, sw = K.b, K.r, K.sw
    W, DD = 1.02, .92
    with b.at(x, y, 0, face=90, name='抓娃娃机'):
        shadowbase(K, W - .06, DD - .06)
        body, trimc = sw(col), K.N[(MG, CY, YL, VI)[i % 4]]
        b.put(box(W, DD, .74, .03, 'b'), {'f': K.cell('clawfront%d' % (i % 2), 150, 108, lambda c, k=i % 2: clawfront(c, k)), '*': body}, 0, 0, .05)
        # 取物口
        b.put(frame([(-.16, 0), (.16, 0), (.16, .27), (-.16, .27)], [(-.125, .035), (.125, .035), (.125, .235), (-.125, .235)], .05, .01), K.wh, -.24, -DD / 2 - .03, .13)
        b.put(card(.26, .21), sw('#0F0B20').flat(.3), -.24, -DD / 2 - .004, .16)
        # 操作台
        b.put(extr([(-.60, .78), (-.62, .80), (-.62, .855), (-.44, .90)], W - .13, ['b', 'f', 't']), {'f': trimc, 't': K.cell('btn6', 96, 40, buttons6), 'b': K.dk})
        for s in (-1, 1):
            b.put(prism([(-.62, .80), (-.44, .80), (-.44, .90), (-.62, .855)], .02, .003, back=True), body, s * (W / 2 - .055) + .01, 0, 0, rz=90)
        b.put(tube([(-.20, -.535, .875), (-.20, -.545, .965)], .009, 6, False), K.ch)
        b.put(ball(.028, seg=8, rows=5), sw('#F0384C'), -.20, -.547, .985)
        for q, c in ((.10, YL), (.22, MG)):
            b.put(cyl(.034, .022, 10, .006), K.N[c], q, -.53, .872, rx=14)
        # 玻璃仓
        z0, z1 = .82, 1.72
        b.put(box(W - .04, DD - .04, .03, 0, 'b'), sw('#F2EEFC'), 0, 0, .79)
        for sx in (-1, 1):
            for sy in (-1, 1):
                b.put(box(.05, .05, z1 - .79, .008, 'bt'), K.ch, sx * (W / 2 - .025), sy * (DD / 2 - .025), .79)
        b.put(card(W - .10, z1 - z0), K.glow('clawback', 90, 84, clawback), 0, DD / 2 - .03, z0)
        b.put(card(W - .10, z1 - z0), K.dk, 0, DD / 2 - .01, z0, rz=180)
        b.put(card(W - .10, z1 - z0), K.GLS, 0, -DD / 2 + .012, z0)
        for s in (-1, 1):
            b.put(card(DD - .10, z1 - z0), K.GLS, s * (W / 2 - .012), 0, z0, rz=s * 90)
        # 顶
        b.put(box(W + .04, DD + .04, .30, .035), {'f': K.glow('clawtop%d' % (i % 2), 200, 62, lambda c, k=i % 2: clawtop(c, k)), '*': body}, 0, 0, z1)
        b.put(box(W - .10, .03, .02, 0, 't'), K.N['#FFFFFF'], 0, -DD / 2 + .07, z1 - .02)
        for z in (z1 + .004, z1 + .296):  # 灯带卡在上下倒角的棱上
            P = [(q[0], q[1], z) for q in rrect(W, DD, .05, 2)]
            b.put(tube(P, .011, 4, closed=True, up=(0, 0, 1)), trimc)
        # 天车和爪子
        b.put(box(W - .10, .04, .035, .004), K.ch, 0, .06, z1 - .06)
        with b.into(f'A_Claw{i + 1}', (-.26, .06, z1 - .07)):
            b.put(box(.13, .13, .07, .01), sw('#F0384C'), -.26, .06, z1 - .13)
            b.put(tube([(-.26, .06, z1 - .13), (-.26, .06, z1 - .33)], .006, 5, False), K.ch)
            b.put(cyl(.035, .06, 10, .01, bottom=True), K.ch, -.26, .06, z1 - .38)
            for q in range(3):
                a = tau * q / 3 + .4
                wire(b, [(-.26 + cos(a) * .02, .06 + sin(a) * .02, z1 - .37), (-.26 + cos(a) * .085, .06 + sin(a) * .085, z1 - .42), (-.26 + cos(a) * .035, .06 + sin(a) * .035, z1 - .50)], .007, K.ch, n=2, seg=4)
        r.mover(f'A_Claw{i + 1}', 'slide', [0, 0, 1], .5, 3.2 + i * .7, 'loop')
        # 娃娃堆
        rg = random.Random(40 + i)
        spots = [(-.02, .20, 0), (.28, .22, 0), (-.30, .24, 0), (.14, -.04, 0), (.36, -.12, 0), (-.08, -.24, 0), (.18, -.27, 0), (.16, .16, .16), (-.18, .10, .12)]
        for q, (px_, py, pz) in enumerate(spots):
            plush(K, kinds[q % len(kinds)], px_, py, z0 + pz, rg.uniform(.80, 1.0), 180 + rg.uniform(-40, 40), rx=rg.uniform(-14, 14), seg=8)
        b.put(box(.24, .24, .16, 0, 'bt'), K.GLS, -.34, -.28, z0)
        r.col(W + .04, DD + .18, 2.05, 0, -.08)
        r.spot(f'arcade_claw_{i + 1}', 'look', '鲸喜抓抓（抓娃娃机）', 0, -1.02, 0)


def claws(K):
    for i, (c, ks) in enumerate((('#FF6FB4', ['whale', 'bunny', 'star']), ('#3CB8D8', ['bear', 'whale', 'pudding']), ('#8C6CF0', ['whale', 'cat', 'glitch']), ('#FF6FB4', ['bunny', 'star', 'bear']))):
        claw(K, -6.46, 2.05 + i * 1.13, i, c, ks)


def clawfront(c, k):
    w, h = c.w, c.h
    a, z = (('#FF8FC6', '#F0509C'), ('#58D0E8', '#2A9CC4'))[k]
    c.vgrad(0, 0, w, h, a, z)
    for i in range(7):
        c.ell(8 + i * 24, h - 4, 15, 9, al('#FFFFFF', .28))
    c.whale(w * .72, h * .56, 25, '#4F8FE8', '#EAF6FF', spout='#FFFFFF')
    c.text(w * .70, h * .20, '1 币 1 抓', 'huangyou', 15, '#FFFFFF', st=1.4, sf=hx(mix(z, '#200A40', .5)))
    c.star(w * .94, h * .36, 7, YL)
    c.star(w * .48, h * .40, 5, '#FFFFFF')


def clawtop(c, k):
    marquee(c, '鲸喜抓抓', 'WHALE CATCH', (MG, CY)[k], (VI, '#3C6CF0')[k], icon=lambda c: c.whale(24, 34, 13, '#6FB4FF', '#EAF6FF', spout='#FFFFFF'))


def clawback(c):
    c.vgrad(0, 0, c.w, c.h, '#FFF4C8', '#FFC4E0')
    for i in range(14):
        c.star((i * 37) % c.w, (i * 23) % c.h, 4 + i % 3, al('#FFFFFF', .85))
    for i in range(5):
        c.ell(i * 24, c.h + 4, 18, 14, al('#FF9CCB', .7))


def ringbeat(K, x, y, yaw, i):
    """音环：圆屏、八个拍键，像一台立起来的滚筒洗衣机。"""
    b, r, sw = K.b, K.r, K.sw
    with b.at(x, y, 0, face=yaw, name='音游机'):
        W = 1.06
        shadowbase(K, W - .1, .74)
        b.put(box(W, .82, .30, .03, 'b'), {'f': K.cell('ringfoot', 120, 34, lambda c: [c.vgrad(0, 0, 120, 34, '#EDE8FA', '#C9C0E6'), c.text(60, 17, '1 币 3 曲', 'huangyou', 15, '#6A4AC0')]), '*': K.wh}, 0, 0, .05)
        P = rrect(1.02, 1.42, .20, 4, 0, .71)
        b.put(prism(P, .52, .035, back=True), {'f': K.cell('ringbody', 130, 180, ringbody), '*': K.wh}, 0, -.30, .35)
        cz = .35 + .74
        # 圆屏、发光圈、八个拍键
        b.put(prism([(cos(tau * q / 32) * .43, sin(tau * q / 32) * .43) for q in range(32)], .05, .012), sw('#2A2050', hi='#A99CF0'), 0, -.345, cz)
        b.put(disc(.325, 28, 0).turn(rx=90), px(K, 'ringscr', 2, X.ring()), 0, -.349, cz)
        P = [(cos(tau * q / 32) * .338, -.352, cz + sin(tau * q / 32) * .338) for q in range(32)]
        b.put(tube(P, .010, 5, closed=True, up=(0, 1, 0)), K.N[CY])
        for q in range(8):
            a = tau * (q + .5) / 8
            seg = [(a - .30 + .60 * t / 4) for t in range(5)]
            Q = [(cos(t) * .418, sin(t) * .418) for t in seg] + [(cos(t) * .356, sin(t) * .356) for t in seg[::-1]]
            b.put(prism(Q, .03, .006), K.N[(MG, YL, CY, VI)[q % 4]], 0, -.372, cz)
        # 顶屏
        b.put(box(1.02, .34, .37, .03), {'f': K.glow('ringtop', 190, 64, lambda c: marquee(c, '音环', 'RING BEAT', VI, CY)), '*': K.wh}, 0, -.12, 1.76)
        for s in (-1, 1):
            b.put(box(.05, .05, 1.30, .012), K.N[(MG, CY)[s > 0]], s * .525, -.27, .42)
            b.put(cyl(.085, .03, 14, .008), K.dk2, s * .36, -.284, 1.945, rx=90)
        r.col(W + .04, .90, 2.1, 0, -.02)
        r.spot(f'arcade_ring_{i}', 'look', '音环 RING BEAT（音游机）', 0, -1.05, 0)


def ringbody(c):
    w, h = c.w, c.h
    c.vgrad(0, 0, w, h, '#FBF9FF', '#D9D0F2')
    for i, col in enumerate((MG, YL, CY, VI)):
        c.arc(w / 2, h * .48, 62 + i * 9, 62 + i * 9, 20, 160, mix(col, '#F2EDFC', .12), 5)
        c.arc(w / 2, h * .48, 62 + i * 9, 62 + i * 9, 200, 340, mix(col, '#F2EDFC', .45), 5)


def photobooth(K):
    b, r, sw = K.b, K.r, K.sw
    with b.at(-5.98, 8.72, 0, face=135, name='大头贴机'):
        W, DD, HH = 1.70, 1.05, 2.18
        shadowbase(K, W - .06, DD - .06)
        pk, pd = sw('#FF9CC8'), sw('#F274AE')
        b.put(box(W, DD, .10, .02, 'b'), K.wh, 0, 0, .05)
        # 左半拍照间（布帘），右半机身
        b.put(box(.62, DD - .06, HH - .15, .03, 'b'), {'f': K.cell('boothface', 100, 330, boothface), '*': pk}, .52, 0, .15)
        b.put(box(.05, DD - .06, HH - .15, .012, 'b'), pk, -W / 2 + .025, 0, .15)
        b.put(box(W - .66, .04, HH - .15, 0, 'b'), pd, -.28, DD / 2 - .05, .15)
        b.put(box(W + .06, DD + .06, .30, .04), {'f': K.glow('boothtop', 230, 44, lambda c: marquee(c, '大头贴', 'PHOTO', '#FF6FB4', '#FFB14A')), '*': pk}, 0, 0, HH)
        P = [(q[0], q[1], HH - .01) for q in rrect(W + .08, DD + .08, .05, 2)]
        b.put(tube(P, .012, 4, closed=True, up=(0, 0, 1)), K.N['#FFFFFF'])
        curtain(K, 1.02, 1.38, K.cell('boothcurt', 130, 150, boothcurt), folds=8, amp=.03, x=-.27, y=-DD / 2 + .06, z=.74, rows=4, seg=4)
        b.put(tube([(-.82, -DD / 2 + .06, 2.13), (.24, -DD / 2 + .06, 2.13)], .012, 6, False), K.ch)
        b.put(card(.98, .56), sw('#5A2A60').flat(.4), -.27, -DD / 2 + .10, .15)
        b.put(card(.40, .30), px(K, 'photoscr', 2, X.photo()), .52, -DD / 2 + .024, 1.36)
        b.put(frame([(-.23, 0), (.23, 0), (.23, .36), (-.23, .36)], [(-.20, .03), (.20, .03), (.20, .33), (-.20, .33)], .03, .008), K.wh, .52, -DD / 2 + .0, 1.33)
        for i in range(3):
            b.put(box(.10, .006, .14, 0, 'kb'), K.cell('sticker%d' % i, 40, 56, lambda c, k=i: sticker(c, k)), .38 + i * .14, -DD / 2 + .026, .72, ry=(i - 1) * 8)
        b.put(box(.30, .05, .10, .01), K.dk2, .52, -DD / 2 + .02, .98)
        r.col(W + .04, DD + .04, 2.3, 0, 0)
        r.spot('arcade_photo', 'photo', '大头贴机', 0, -1.15, 0)


def boothface(c):
    w, h = c.w, c.h
    c.vgrad(0, 0, w, h, '#FFB4D6', '#FF84BC')
    for i in range(22):
        c.heart((i * 41) % w, 16 + (i * 57) % h, 6 + i % 4, al('#FFFFFF', .55))


def boothcurt(c):
    c.vgrad(0, 0, c.w, c.h, '#FFFFFF', '#FFE3F0')
    for i in range(8):
        for j in range(8):
            c.star(9 + i * 18 + (9 if j % 2 else 0), 10 + j * 19, 5, (MG, '#FFB14A', CY)[(i + j) % 3])


def sticker(c, k):
    c.rect(0, 0, c.w, c.h, '#FFFFFF')
    c.rect(3, 3, c.w - 3, c.h * .72, ('#BDE6FF', '#FFE6A0', '#E2D0FF')[k])
    for q in (-1, 1):
        c.ell(c.w / 2 + q * 8, c.h * .42, 7, 8, '#FFE0CC')
        c.rect(c.w / 2 + q * 8 - 8, c.h * .22, c.w / 2 + q * 8 + 8, c.h * .36, ('#4F8FE8', '#8A5A3E', '#F0709A')[(k + (q > 0)) % 3], 5)
    c.heart(c.w / 2, c.h * .86, 5, MG)


def prize(K):
    """兑奖柜台和身后的玩偶墙。"""
    b, r, sw, GLS = K.b, K.r, K.sw, K.GLS
    with b.at(.05, 8.15, 0, name='兑奖柜台'):
        W, DD = 4.0, .62
        shadowbase(K, W - .1, DD - .06)
        b.put(box(W, DD, .34, .02, 'b', n=(5, 1, 1)), {'f': K.cell('prizefront', 420, 38, prizefront), '*': K.dk2}, 0, 0, .05)
        b.put(box(W - .04, .02, .02, 0, 'k'), K.N[CY], 0, -DD / 2 - .008, .39)
        for s in (-1, 1):
            b.put(box(.05, DD, .66, .01, 'b'), K.dk3, s * (W / 2 - .025), 0, .39)
        for i in range(1, 4):
            b.put(box(.025, DD - .04, .60, .004, 'bt'), K.ch, -W / 2 + i * W / 4, 0, .39)
        b.put(box(W - .1, DD - .04, .012, .002), GLS, 0, 0, .70)
        b.put(box(W - .1, .006, .60, 0, 'lrbtk'), GLS, 0, -DD / 2 + .01, .40)
        b.put(card(W - .1, .62), K.glow('prizeback', 200, 40, lambda c: [c.vgrad(0, 0, 200, 40, '#FFE9F6', '#C8B4FF'), [c.star((i * 31) % 200, (i * 17) % 40, 3, al('#FFFFFF', .9)) for i in range(20)]]), 0, DD / 2 - .02, .40)
        b.put(card(W - .1, .62), K.dk2, 0, DD / 2 - .005, .40, rz=180)
        b.put(box(W + .06, DD + .06, .05, .014, n=(6, 1, 1)), K.dk3, 0, 0, 1.01)
        P = [(q[0], q[1], 1.035) for q in rrect(W + .075, DD + .075, .02, 1)]
        b.put(tube(P, .010, 4, closed=True, up=(0, 0, 1)), K.N[MG])
        rg = random.Random(9)
        cnt = [0] * 5
        # 柜里的小奖品
        for i in range(4):
            cx = -W / 2 + (i + .5) * W / 4
            for q in range(4):
                xx = cx - .33 + q * .22
                if (i + q) % 3 == 0:
                    b.put(box(.13, .10, .16, .008, 'b'), {'f': K.cell('toybox%d' % (q % 3), 60, 74, lambda c, k=q % 3: toybox(c, k)), '*': sw((MG, CY, YL)[q % 3])}, xx, -.04, .39, rz=rg.uniform(-14, 14))
                elif (i + q) % 3 == 1:
                    capsule(K, .05, ('#FF5FA8', '#2FA8D8', '#FFC23C')[i % 3], xx, -.04, .39, rg.uniform(-60, 20))
                else:
                    plush(K, ('star', 'pudding', 'whale', 'cat')[i], xx, -.03, .39, .55, seg=7)
                k = (0, 1, 3, 4, 2, 0, 4, 1, 3, 4, 0, 2, 1, 3, 2, 0)[i * 4 + q]
                trinket(K, k, cnt[k], xx, -.02, .712, rg.uniform(-10, 10))
                cnt[k] += 1
        # 台面：票机、铃、立牌
        with b.at(-1.35, 0, 1.06, face=170, name='数票机'):
            b.put(box(.34, .28, .30, .025), {'f': K.glow('ticket', 90, 80, lambda c: [c.im.paste(_nearest(X.led('888', 45, 40, GR, '彩票', YL), c.im.size))], ss=1), '*': K.wh})
            b.put(box(.20, .07, .006, 0, ''), sw('#FFD54A'), 0, -.165, .022, rx=18)
        with b.at(.10, -.08, 1.06, name='铃'):
            b.put(cyl(.05, .015, 12, .004), K.dk)
            b.put(ball(.045, .045, .04, 12, 4, z0=0), sw('#F2C14E', hi='#FFF3C0'), z=.015)
            b.put(cyl(.008, .015, 6, .002), K.ch, z=.054)
        with b.at(1.15, -.05, 1.06, face=188, name='价目牌'):
            b.put(prism([(-.24, 0), (.24, 0), (.24, .30), (-.24, .30)], .02, .004, back=True), {'f': K.cell('pricecard', 170, 106, pricecard), '*': K.wh}, 0, -.01, 0, rx=-12)
        plush(K, 'whale', 1.70, .02, 1.06, 1.15, 200)
        r.col(W + .06, DD + .08, 1.07)
        r.spot('arcade_prize', 'shop', '兑奖处', 0, -.92, 0)
    # 身后的架子
    with b.at(.05, D, 0, name='奖品架'):
        W = 4.3
        b.put(box(W - .06, .02, 1.95, 0, 'kb', n=(4, 1, 2)), sw('#30256A'), 0, -.01, .35)
        for s in (-1, -.34, .34, 1):
            b.put(box(.04, .40, 2.26, .008, 'kb'), K.dk3, s * (W / 2 - .02), -.20, 0)
        for j, z in enumerate((.52, 1.06, 1.60)):
            b.put(box(W - .04, .38, .03, .006, 'k', n=(4, 1, 1)), K.dk3, 0, -.20, z)
            b.put(box(W - .06, .014, .014, 0, 'k'), K.N[(VI, CY, MG)[j]], 0, -.395, z + .008)
        b.put(box(W - .04, .36, .42, .01, 'kb'), K.dk2, 0, -.19, .05)
        order = ['whale', 'bear', 'bunny', 'star', 'cat', 'pudding', 'glitch']
        rg = random.Random(2)
        for j, z in enumerate((.55, 1.09, 1.63)):
            n = (7, 8, 7)[j]
            for i in range(n):
                xx = -W / 2 + (i + .5) * W / n
                if (i * 3 + j) % 7 == 2:
                    b.put(box(.32, .24, .30, .012, 'b'), {'f': K.cell('bigbox%d' % (j % 3), 100, 94, lambda c, k=j % 3: bigbox(c, k)), '*': sw((MG, '#3C6CF0', '#FFB14A')[j])}, xx, -.18, z, rz=rg.uniform(-8, 8))
                else:
                    k = order[(i * 2 + j * 3) % 7]
                    plush(K, k, xx, -.20, z, rg.uniform(1.12, 1.28) * (1.05 if k in ('whale', 'pudding', 'star') else .98), 180 + rg.uniform(-16, 16), seg=9)
        r.col(W, .42, 2.3, 0, -.21)
        with b.at(0, -.42, 2.14, name='兑奖处'):
            b.put(box(1.5, .05, .27, .012), {'f': K.glow('prizesign', 220, 40, lambda c: [c.vgrad(0, 0, 220, 40, '#2A1656', '#1C1244'), neon(c, 110, 20, '★ 兑奖处 ★', 'huangyou', 25, YL, blur=4, st=1.6)]), '*': K.dk})


def prizefront(c):
    c.vgrad(0, 0, c.w, c.h, '#4A3796', '#2C2062')
    for i in range(14):
        x = 15 + i * 30
        col = (MG, CY, YL)[i % 3]
        rows = (X.HEART, X.STAR, X.WHALE)[i % 3]
        u = 2.4 if i % 3 < 2 else 1.5
        for j, row in enumerate(rows):
            for k, ch in enumerate(row):
                if ch != '.':
                    c.rect(x - len(row) * u / 2 + k * u, 19 - len(rows) * u / 2 + j * u, x - len(row) * u / 2 + (k + 1) * u, 19 - len(rows) * u / 2 + (j + 1) * u, col)


GIFT = ((MG, '#FFF3C0'), ('#3C6CF0', '#FFE08A'), ('#8CE0F0', '#FF5FA8'), ('#FFD86A', '#F0384C'))


def giftwrap(c, k, top=False):
    """包装纸：底色加小花样，正中一条丝带；顶面是十字丝带。"""
    w, h = c.w, c.h
    col, rib = GIFT[k]
    c.rect(0, 0, w, h, col)
    lt = tone(col, .15)
    for i in range(-5, 9):
        if k % 2:
            c.line([(i * 9, 0), (i * 9 + h, h)], lt, 2.6)
        else:
            for j in range(7):
                c.ell(i * 10 + (j % 2) * 5, j * 8 + 3, 2, None, lt)
    c.rect(w * .42, 0, w * .58, h, rib)
    if top:
        c.rect(0, h * .40, w, h * .60, rib)


def handheld(c, k):
    w, h = c.w, c.h
    col = ('#F4F0FF', '#8CE0F0', '#FFB6DA')[k]
    c.vgrad(0, 0, w, h, tone(col, .04), tone(col, -.07))
    c.rect(w * .23, h * .10, w * .77, h * .84, '#241A48', 3)
    c.vgrad(w * .27, h * .17, w * .73, h * .74, ('#2A4A9A', '#3A2A78', '#2C7A6A')[k], ('#8CD0FF', '#FF8FC0', '#C8F08A')[k])
    c.rect(w * .27, h * .62, w * .73, h * .74, ('#3FA868', '#5A3AA8', '#3A6A3A')[k])
    [lambda: c.whale(w * .48, h * .44, 7, '#4F8FE8', '#EAF6FF'), lambda: c.star(w * .5, h * .42, 7, YL), lambda: c.heart(w * .5, h * .42, 6, MG)][k]()
    c.rect(w * .055, h * .40, w * .185, h * .54, '#3A2A68', 1)
    c.rect(w * .095, h * .31, w * .145, h * .63, '#3A2A68', 1)
    for x, y, q in ((.88, .33, MG), (.94, .48, YL), (.82, .48, '#2FA8D8'), (.88, .63, '#3FB868')):
        c.ell(w * x, h * y, 2.5, None, q)


def cubeface(c):
    c.rect(0, 0, c.w, c.h, '#2A1E50')
    P = ('#F0384C', YL, '#3FB868', CY, '#FFFFFF', OR)
    for i in range(9):
        x, y = i % 3, i // 3
        c.rect(2 + x * 14, 2 + y * 14, 14 + x * 14, 14 + y * 14, P[(i * 5 + y) % 6], 2)


def blister(c, k):
    """吸塑挂卡：卡纸、挂孔、泡壳里的小挂件。"""
    w, h = c.w, c.h
    col = (VI, '#FF7A3C', '#2C9A8C')[k]
    c.vgrad(0, 0, w, h, tone(col, .12), tone(col, -.06))
    c.rect(w / 2 - 6, 4, w / 2 + 6, 7.5, '#1E1440', 1.6)
    c.text(w / 2, 17, ('鲸鱼挂件', '星星挂件', '爱心挂件')[k], 'huangyou', 11, '#FFFFFF')
    c.rect(7, 27, w - 7, h - 7, '#F6F2FF', 8)
    [lambda: c.whale(w * .47, h * .64, 13, '#4F8FE8', '#EAF6FF', spout='#8CD0FF'), lambda: c.star(w / 2, h * .63, 15, '#FFC23C'), lambda: c.heart(w / 2, h * .62, 12, MG)][k]()
    c.line([(12, 34), (12, h - 20)], '#FFFFFF', 2.2)


def capsule(K, r, col, x, y, z, rx):
    """扭蛋：半边彩色半边白，中间一圈扣边。"""
    b, sw = K.b, K.sw
    with b.at(x, y, z + r, rx=rx):
        b.put(ball(r, seg=12, rows=4, z1=0), sw(col, hi=tone(col, .2)))
        b.put(ball(r, seg=12, rows=4, z0=0), sw('#EEF2FF', hi='#FFFFFF'))
        b.put(lathe([(r * .99, -.005), (r * 1.05, -.003), (r * 1.05, .003), (r * .99, .005)], 12), sw(tone(col, -.12)))


def trinket(K, k, i, x, y, z, rz):
    """兑奖柜上层的小东西：礼盒、掌机、魔方、扭蛋、吸塑挂卡。"""
    b, sw = K.b, K.sw
    with b.at(x, y, z, face=180 + rz):
        if k == 0:
            j = i % 4
            H = (.055, .080, .065, .090)[j]
            b.put(box(.125, .095, H, .004, 'b'), {'t': K.cell('giftt%d' % j, 56, 44, lambda c: giftwrap(c, j, True)), '*': K.cell('gift%d' % j, 56, 40, lambda c: giftwrap(c, j))})
            rib = sw(GIFT[j][1], hi='#FFFFFF')
            for s in (-1, 1):
                b.put(tube([(0, 0, H), (s * .020, -.008, H + .028), (s * .044, 0, H + .022), (s * .028, .008, H + .002)], .0055, 4, closed=True), rib)
            b.put(ball(.009, seg=6, rows=4), rib, 0, 0, H + .007)
        elif k == 1:
            j = i % 3
            b.put(box(.155, .020, .088, .008), {'f': K.cell('handheld%d' % j, 76, 43, lambda c: handheld(c, j)), '*': sw(('#D8D0F0', '#6CC8DC', '#F092C0')[j])}, 0, 0, .004, rx=-16)
            b.put(box(.07, .05, .020, .004, 'b'), K.dk3, 0, .026, 0)
        elif k == 2:
            b.put(box(.080, .080, .080, .006, 'b'), K.cell('cubeface', 44, 44, cubeface), rz=24)
        elif k == 3:
            capsule(K, .046, (MG, '#2FA8D8', YL, '#3FB868')[i % 4], 0, 0, 0, -35)
        else:
            j = i % 3
            b.put(box(.105, .010, .146, .002), {'f': K.cell('blister%d' % j, 56, 78, lambda c: blister(c, j)), '*': sw('#F6F2FF')}, 0, .010, .001, rx=-9)


def toybox(c, k):
    w, h = c.w, c.h
    col = (MG, CY, YL)[k]
    c.vgrad(0, 0, w, h, tone(col, .12), col)
    c.rect(8, 22, w - 8, h - 10, '#FFFFFF', 4)
    c.star(w / 2, h * .58, 14, ('#FFB14A', MG, '#3C6CF0')[k])
    c.text(w / 2, 12, ('扭蛋', '积木', '陀螺')[k], 'huangyou', 13, '#FFFFFF', st=1, sf='#3A1A60')


def bigbox(c, k):
    w, h = c.w, c.h
    col = (MG, '#3C6CF0', '#FFB14A')[k]
    c.vgrad(0, 0, w, h, tone(col, .10), tone(col, -.06))
    c.rect(9, 28, w - 9, h - 9, '#FFFFFF', 5)
    if k == 0:
        c.whale(w * .47, h * .62, 23, '#4F8FE8', '#EAF6FF', spout='#8CD0FF')
    elif k == 1:
        c.rect(28, 42, 72, 74, '#2A2050', 6)
        c.rect(34, 47, 66, 64, CY, 2)
        c.ell(40, 69, 3, None, MG)
        c.ell(60, 69, 3, None, YL)
    else:
        for i in range(3):
            c.ell(32 + i * 18, 58, 9, None, (MG, CY, GR)[i])
    c.text(w / 2, 15, ('大号鲸鱼', '掌上游戏机', '彩色弹珠')[k], 'huangyou', 15, '#FFFFFF', st=1.2, sf='#2A1450', maxw=w - 10)


def pricecard(c):
    w, h = c.w, c.h
    c.rect(0, 0, w, h, '#2A1656')
    c.rect(4, 4, w - 4, h - 4, None, 4, MG, 1.6)
    c.text(w / 2, 18, '彩票兑换', 'huangyou', 19, YL)
    for i, (a, n) in enumerate((('小玩偶', '80 张'), ('大号鲸鱼', '600 张'), ('掌上游戏机', '3000 张'))):
        c.text(16, 42 + i * 21, a, 'sansb', 13, '#FFFFFF', 'lm')
        c.text(w - 16, 42 + i * 21, n, 'sansb', 13, CY, 'rm')


def dance(K):
    b, r, sw = K.b, K.r, K.sw
    with b.at(5.25, 8.42, 0, face=205, name='跳舞机'):
        W = 1.86
        b.put(box(W, 1.10, .17, .03, 'b'), {'f': K.cell('dstep', 220, 22, lambda c: [c.rect(0, 0, 220, 22, '#2A1E52'), [c.poly([(i * 22, 22), (i * 22 + 11, 22), (i * 22 + 22, 0), (i * 22 + 11, 0)], YL) for i in range(-1, 11)]]), '*': K.dk2}, 0, -.45, 0)
        P = [(q[0], q[1] - .45, .172) for q in rrect(W - .02, 1.08, .04, 2)]
        b.put(tube(P, .012, 4, closed=True, up=(0, 0, 1)), K.N[MG])
        for s in (-1, 1):
            for i in range(3):
                for j in range(3):
                    xx, yy = s * .455 + (i - 1) * .285, -.45 + (j - 1) * .285
                    k = {(1, 2): (0, MG), (0, 1): (3, CY), (2, 1): (1, CY), (1, 0): (2, MG)}.get((i, j))
                    if k:
                        b.put(box(.27, .27, .012, .004, 'b'), {'t': K.glow('pad%d' % k[0], 54, 54, lambda c, k=k: pad(c, k)), '*': K.ch}, xx, yy, .17)
                    else:
                        b.put(box(.27, .27, .012, .004, 'b'), sw('#8E88B4' if (i, j) != (1, 1) else '#5A4C98'), xx, yy, .17)
            xx = s * .455
            wire(b, [(xx - .36, .02, .17), (xx - .36, .02, .95), (xx - .30, .02, 1.08), (xx + .30, .02, 1.08), (xx + .36, .02, .95), (xx + .36, .02, .17)], .024, K.ch, n=3, seg=7)
        # 机身
        b.put(box(W, .50, .95, .03, 'b'), {'f': K.cell('dbody', 230, 116, stripes(MG, CY, '#4A2C9C')), '*': K.dk3}, 0, .40, 0)
        b.put(box(1.20, .34, .97, .03), K.dk2, 0, .42, .93)
        b.put(card(1.04, .624), px(K, 'dancescr', 2, X.dance()), 0, .245, 1.02)
        b.put(frame([(-.56, 0), (.56, 0), (.56, .70), (-.56, .70)], [(-.52, .038), (.52, .038), (.52, .662), (-.52, .662)], .02, .006), K.dk, 0, .235, .98)
        for s in (-1, 1):
            b.put(box(.34, .40, .97, .03, 'b'), K.dk3, s * .76, .42, .93)
            for z in (1.18, 1.62):
                b.put(cyl(.135, .03, 18, .012), K.dk, s * .76, .235, z, rx=90)
                b.put(lathe([(.10, .0), (.05, -.03), (0, -.02)][::-1], 14, crease=60), sw('#6A5CB0'), s * .76, .20, z, rx=90)
                P = [(s * .76 + cos(tau * q / 18) * .125, .203, z + sin(tau * q / 18) * .125) for q in range(18)]
                b.put(tube(P, .009, 4, closed=True, up=(0, 1, 0)), K.N[(MG, CY)[z > 1.4]])
        b.put(box(W + .04, .44, .34, .04), {'f': K.glow('dancetop', 260, 48, lambda c: marquee(c, '节拍方阵', 'STEP UP', MG, OR)), '*': K.dk2}, 0, .40, 1.86)
        r.col(W, .56, 2.2, 0, .40)
        r.col(W, 1.10, .17, 0, -.45)
        for s in (-1, 1):
            r.col(.78, .06, 1.1, s * .455, .02)
        r.spot('arcade_dance', 'look', '节拍方阵 STEP UP（跳舞机）', 0, -1.36, 0)


def pad(c, k):
    c.vgrad(0, 0, c.w, c.h, mix(k[1], '#1D1638', .55), mix(k[1], '#1D1638', .70))
    c.rect(2, 2, c.w - 2, c.h - 2, None, 3, k[1], 2)
    A = [(0, -18), (17, 0), (7, 0), (7, 17), (-7, 17), (-7, 0), (-17, 0)]
    q = k[0] * 90
    ca, sa = cos(math.radians(q)), sin(math.radians(q))
    c.poly([(27 + x * ca - y * sa, 27 + x * sa + y * ca) for x, y in A], k[1])
    c.poly([(27 + (x * ca - y * sa) * .62, 27 + (x * sa + y * ca) * .62) for x, y in A], '#FFFFFF')


def race(K, x, y, i):
    """海岸线 90：带斗形座椅的赛车机，车身像一截跑车。"""
    b, r, sw = K.b, K.r, K.sw
    col = ('#F0384C', '#23B8E8')[i - 1]
    with b.at(x, y, 0, face=270, name='赛车机'):
        W = 1.06
        body, dark = sw(col, hi='#FFD0D0' if i == 1 else '#D0F4FF'), sw('#251C48')
        # 底盘：侧面是跑车轮廓
        P = [(-.98, .06), (-1.0, .22), (-.86, .34), (-.30, .36), (-.10, .46), (.10, .50), (.42, .50), (.95, .52), (.95, .06)]
        for s in (-1, 1):
            sidepanel(b, P, s * (W / 2 - .05), .10, {'f': K.cell('car%d' % i, 230, 62, lambda c, k=col: carside(c, k)), 'k': K.cell('car%d' % i, 230, 62, lambda c, k=col: carside(c, k)), '*': body}, .015, 0)
            for yy in (-.66, .62):
                b.put(cyl(.17, .05, 18, .02), sw('#1A1430', hi='#7A6CC0'), s * (W / 2 - .02), yy, .17, ry=s * 90)
                b.put(cyl(.10, .06, 12, .02), K.ch, s * (W / 2 - .015), yy, .17, ry=s * 90)
            b.put(tube([(s * (W / 2 + .004), a, z) for a, z in P[1:7]], .010, 4, False, up=(1, 0, 0)), K.N[(MG, CY)[i - 1]])
        b.put(box(W - .20, 1.85, .10, 0, 'b'), dark, 0, 0, .06)
        b.put(extr([(-.98, .06), (-1.0, .22), (-.86, .32), (-.82, .16)], W - .20), body)
        # 座椅
        with b.at(0, -.52, .16):
            b.put(soft(.50, .48, .16, .05, 2, .012), sw('#3A2E70'))
            # 靠背：背壳朝后（走近时先看到的就是它），软垫朝方向盘
            H_ = [(-.23, 0), (.23, 0), (.265, .26), (.265, .48), (.20, .60), (.17, .78), (.10, .84), (-.10, .84), (-.17, .78), (-.20, .60), (-.265, .48), (-.265, .26)]
            b.put(prism(H_, .05, .012, back=True), {'f': K.cell('seatback%d' % i, 106, 168, lambda c, k=col, n=i: seatback(c, k, n)), '*': sw('#2A2050')}, 0, -.26, 0, rx=14)
            b.put(soft(.40, .54, .10, .04, 2, .012, plan=.07), {'t': K.cell('seat%d' % i, 80, 108, lambda c, k=col: seat(c, k)), '*': sw('#2A2050')}, 0, -.29, .313, rx=76, rz=180)
            b.put(soft(.27, .18, .08, .03, 1, .010), body, 0, -.383, .701, rx=76, rz=180)
            for s in (-1, 1):
                b.put(soft(.09, .42, .14, .04, 1), body, s * .26, -.01, .10)
                b.put(soft(.08, .44, .16, .035, 1), body, s * .235, -.295, .332, rx=76, rz=180)
        # 仪表台、方向盘、屏幕
        b.put(extr([(.06, .16), (.10, .74), (.16, .86), (.36, .94), (.42, .94)], W - .36, ['f', 'f', 't', 't']), {'f': dark, '*': sw('#3A2E70')})
        for s in (-1, 1):
            b.put(prism([(.06, .16), (.42, .16), (.42, .94), (.36, .94), (.16, .86), (.10, .74)], .03, .006, back=True), body, s * (W / 2 - .165) + .015, 0, 0, rz=90)
        with b.at(0, .055, .80, rx=-28):
            b.put(tube([(cos(tau * q / 20) * .165, 0, sin(tau * q / 20) * .165) for q in range(20)], .019, 7, closed=True, up=(0, 1, 0)), sw('#1D1638', hi='#8A7CE0'))
            for a in (0, 180, 270):
                q = math.radians(a)
                b.put(tube([(0, .02, 0), (cos(q) * .16, 0, sin(q) * .16)], .016, 5, False), K.ch)
            b.put(cyl(.045, .04, 12, .01), K.N[YL], 0, .02, 0, rx=90)
            b.put(cyl(.03, .12, 8, 0, top=False), dark, 0, .14, 0, rx=90)
        b.put(box(.16, .05, .10, .01), K.ch, .11, .02, .19, rx=-50)
        b.put(box(.10, .05, .08, .01), K.ch, -.08, .02, .19, rx=-50)
        b.put(box(W - .06, .46, 1.46, .04, 'b'), dark, 0, .70, .42)  # 一直落到底盘上
        b.put(card(.90, .534), px(K, 'race%d' % i, 2, X.race(i - 1)), 0, .458, 1.143)
        b.put(frame([(-.49, 0), (.49, 0), (.49, .62), (-.49, .62)], [(-.45, .043), (.45, .043), (.45, .577), (-.45, .577)], .03, .008), sw('#3A2E70'), 0, .440, 1.10)
        b.put(box(W + .02, .50, .30, .05), {'f': K.glow('racetop', 210, 60, lambda c: marquee(c, '海岸线 90', 'COASTLINE', OR, MG)), '*': body}, 0, .68, 1.86)
        b.put(tube([(q[0], q[1] + .68, 1.855) for q in rrect(W - .03, .45, .05, 2)], .012, 4, closed=True, up=(0, 0, 1)), K.N[(MG, CY)[i - 1]])
        r.col(W, .50, 2.16, 0, .70)
        r.col(W, .55, .92, 0, .25)
        r.col(W, .98, .34, 0, -.49)
        r.col(.52, .16, .92, 0, -.78)
        r.spot(f'arcade_race_{i}', 'look', '海岸线 90（赛车机）', 0, -1.38, 0)
        r.spot(f'arcade_race_{i}_seat', 'sit', '赛车座椅', 0, -.50, 0, .345)


def carside(c, col):
    w, h = c.w, c.h
    c.vgrad(0, 0, w, h, tone(col, .06), tone(col, -.08))
    c.poly([(0, h * .62), (w, h * .30), (w, h * .42), (0, h * .74)], '#FFFFFF')
    c.poly([(0, h * .78), (w, h * .46), (w, h * .50), (0, h * .82)], YL)
    c.ell(w * .30, h * .40, 15, None, '#FFFFFF')
    c.text(w * .30, h * .40, '90', 'pixel', 18, '#2A1450')


def seatback(c, col, n):
    """赛车座椅的背面：跑近时先看到它。"""
    w, h = c.w, c.h
    c.vgrad(0, 0, w, h, tone(col, .05), tone(col, -.10))
    c.poly([(0, h * .70), (w, h * .56), (w, h * .64), (0, h * .78)], '#FFFFFF')
    c.poly([(0, h * .80), (w, h * .66), (w, h * .70), (0, h * .84)], YL)
    c.ell(w / 2, h * .40, 27, None, '#FFFFFF')
    c.text(w / 2, h * .405, ('90', '07')[n - 1], 'pixel', 34, '#2A1450')
    c.rect(w * .34, h * .10, w * .66, h * .15, tone(col, -.22), 3)


def seat(c, col):
    c.vgrad(0, 0, c.w, c.h, '#4A3C8C', '#32286A')
    c.rect(c.w * .36, 0, c.w * .64, c.h, col)
    for i in range(5):
        c.line([(6, 20 + i * 19), (c.w - 6, 20 + i * 19)], al('#1D1638', .5), 1.4)
    c.star(c.w / 2, c.h * .22, 9, '#FFFFFF')


def hoop(K, x, y, i):
    b, r, sw = K.b, K.r, K.sw
    with b.at(x, y, 0, face=270, name='投篮机'):
        W = 1.0
        L = 1.12                                       # 半长
        side = sw(('#FF7A3C', '#8C5BFF')[i - 1])
        shadowbase(K, W - .08, 2 * L - .2)
        b.put(box(W, .60, .74, .03, 'b'), {'f': K.cell('hoopfront%d' % i, 130, 98, lambda c, k=i: hoopfront(c, k)), '*': side}, 0, -L + .30, .05)
        b.put(extr([(-L + .60, .05), (-L + .60, .80), (.98, 1.28), (L, 1.28), (L, .05)], W - .08, ['f', 't', 'end', 'k']), {'t': K.cell('lane', 100, 180, lane), '*': K.dk2})
        for s in (-1, 1):
            b.put(prism([(-L + .60, .05), (L, .05), (L, 1.36), (.95, 1.36), (-L + .60, .90)], .04, .01, back=True), side, s * (W / 2 - .02) + .02, 0, 0, rz=90)
        # 接球槽和篮球
        b.put(box(W - .08, .44, .012, 0, 'b'), K.dk, 0, -L + .30, .792)
        b.put(box(W, .05, .13, .012, 'b'), K.wh, 0, -L + .03, .78)
        for q, (bx, by) in enumerate(((-.27, -.80), (.0, -.86), (.27, -.78))):
            b.put(ball(.115, seg=18, rows=10), K.cell('bball', 96, 60, bball), bx, by, .91, rz=q * 70, rx=q * 40)
        # 护网架
        for s in (-1, 1):
            xx = s * (W / 2 - .03)
            wire(b, [(xx, -L + .06, .88), (xx, -L + .10, 1.70), (xx, -L + .34, 2.12), (xx, -L + .66, 2.34)], .018, K.ch, n=2, seg=6)
            b.put(tube([(xx, -L + .66, 2.34), (xx, L - .06, 2.34), (xx, L - .06, 1.30)], .018, 6, False), K.ch)
            g = G()
            P = [(-.50, .92), (.95, 1.36), (1.04, 1.36), (1.04, 2.33), (-.46, 2.33)]
            for two in (0, 1):
                ids = [g.p(xx, a, z, two) for a, z in P]
                uvs = [(a / .34, z / .34, a, z) for a, z in P]
                g.face(ids[::-1] if (s > 0) == bool(two) else ids, uvs[::-1] if (s > 0) == bool(two) else uvs, 'f', 'yz')
            net(b, g)
        # 篮板、篮筐
        b.put(box(W - .05, .05, .62, .01), {'f': K.cell('backboard', 100, 66, backboard), '*': K.wh}, 0, L - .10, 1.62)
        with b.into(f'A_Hoop{i}', (-.12, L - .14, 1.72)):
            P = [(-.12 + cos(tau * q / 18) * .165, L - .36 + sin(tau * q / 18) * .165, 1.74) for q in range(18)]
            b.put(tube(P, .014, 6, closed=True, up=(0, 0, 1)), K.N[OR])
            b.put(box(.10, .10, .05, .01), sw('#F0384C'), -.12, L - .155, 1.70)
            g = lathe([(.095, 0), (.16, .20)], 12)
            net(b, g, -.12, L - .36, 1.535, .20)
        r.mover(f'A_Hoop{i}', 'slide', [0, 0, 1], .24, 2.2 + i * .6, 'loop')
        b.put(box(W + .04, .34, .40, .03), {'f': K.glow('hoopled%d' % i, 160, 80, lambda c, k=i - 1: c.paste(X.hoops(k), 0, 0, c.w, c.h, True), ss=1).part(0, .06, 1, .94), '*': K.dk}, 0, L - .20, 2.35)
        b.put(box(W + .04, .06, .26, .02), {'f': K.glow('hooptop', 200, 54, lambda c: marquee(c, '百发百中', 'HOOPS', OR, '#F0384C')), '*': side}, 0, -L + .70, 2.32)
        r.col(W, 2 * L, 2.5)
        r.spot(f'arcade_hoops_{i}', 'look', '百发百中 HOOPS（投篮机）', 0, -L - .52, 0)


def net(b, g, x=0, y=0, z=0, cell=.34):
    """球网：整张镂空贴图连续平铺会串到图集外，改成每片取一格。"""
    lo = [min(v[k] for v in g.v) for k in range(3)]
    hi = [max(v[k] for v in g.v) for k in range(3)]
    # 细分成一格一格，让每格正好取整张网格贴图
    out = G(80)
    for n, (f, c, t, ax) in enumerate(zip(g.f, g.c, g.t, g.ax)):
        P = [g.v[i] for i in f]
        u0, u1 = n % 3 / 3, (n % 3 + 1) / 3
        if len(P) == 4 and lo[2] >= 0 and hi[2] < .5:
            q = [(u0, 0, 0, 0), (u1, 0, 0, 0), (u1, 1, 0, 0), (u0, 1, 0, 0)]
            out.face([out.p(*p) for p in P], q, 'f')
            out.face([out.p(*p, 1) for p in P][::-1], q[::-1], 'f')
            continue
        # 平面大片：按 (y,z) 网格切
        ys, zs = [p[1] for p in P], [p[2] for p in P]
        x_ = P[0][0]
        ny, nz = max(1, round((max(ys) - min(ys)) / cell)), max(1, round((max(zs) - min(zs)) / cell))
        poly = [(p[1], p[2]) for p in P]
        for i in range(ny):
            for j in range(nz):
                a0, a1 = lerp(min(ys), max(ys), i / ny), lerp(min(ys), max(ys), (i + 1) / ny)
                b0, b1 = lerp(min(zs), max(zs), j / nz), lerp(min(zs), max(zs), (j + 1) / nz)
                q = _clip(poly, a0, a1, b0, b1)
                if len(q) < 3:
                    continue
                uv = [((u - a0) / (a1 - a0), (v - b0) / (b1 - b0), 0, 0) for u, v in q]
                lay = 0 if g.k.get((round(P[0][0], 5), round(P[0][1], 5), round(P[0][2], 5), 0)) in f else 1
                out.face([out.p(x_, u, v, lay) for u, v in q], uv, 'f')
    b.put(out, L_NET, x, y, z)


def _clip(poly, x0, x1, y0, y1):
    def cut(P, k, v, keep):
        o = []
        for i in range(len(P)):
            a, c = P[i - 1], P[i]
            ia, ic = keep(a[k]), keep(c[k])
            if ia != ic:
                t = (v - a[k]) / (c[k] - a[k])
                o.append((lerp(a[0], c[0], t), lerp(a[1], c[1], t)))
            if ic:
                o.append(c)
        return o
    for k, v, f in ((0, x0, lambda q: q >= x0 - 1e-9), (0, x1, lambda q: q <= x1 + 1e-9), (1, y0, lambda q: q >= y0 - 1e-9), (1, y1, lambda q: q <= y1 + 1e-9)):
        poly = cut(poly, k, v, f)
        if len(poly) < 3:
            return []
    out = []
    for p in poly:
        if not out or math.dist(p, out[-1]) > 1e-5:
            out.append(p)
    return out


def hoopfront(c, k):
    col = ('#FF7A3C', '#8C5BFF')[k - 1]
    c.vgrad(0, 0, c.w, c.h, tone(col, .08), tone(col, -.08))
    c.ell(c.w / 2, c.h * .50, 30, None, '#FFFFFF')
    c.ell(c.w / 2, c.h * .50, 26, None, '#F08A3C')
    for q in (-1, 1):
        c.arc(c.w / 2 + q * 30, c.h * .5, 18, 26, 90 if q > 0 else -90, 270 if q > 0 else 90, '#5A2A1E', 2)
    c.line([(c.w / 2 - 26, c.h * .5), (c.w / 2 + 26, c.h * .5)], '#5A2A1E', 2)
    c.line([(c.w / 2, c.h * .5 - 26), (c.w / 2, c.h * .5 + 26)], '#5A2A1E', 2)
    c.text(c.w / 2, c.h * .90, '60 秒投进 40 分送彩票', 'sansb', 9, '#FFFFFF')


def lane(c):
    c.vgrad(0, 0, c.w, c.h, '#F2B46A', '#D98E44')
    for i in range(1, 6):
        c.line([(i * c.w / 6, 0), (i * c.w / 6, c.h)], al('#A8642C', .6), 1)
    c.rect(c.w * .2, 0, c.w * .8, c.h * .45, None, 0, '#FFFFFF', 2.4)
    c.arc(c.w / 2, c.h * .45, c.w * .3, c.w * .3, 0, 180, '#FFFFFF', 2.4)


def bball(c):
    c.vgrad(0, 0, c.w, c.h, '#F59A4C', '#D9702C')
    c.line([(0, c.h / 2), (c.w, c.h / 2)], '#4A241C', 1.8)
    for i in range(4):
        c.line([(i * c.w / 4, 0), (i * c.w / 4, c.h)], '#4A241C', 1.8)


def backboard(c):
    c.rect(0, 0, c.w, c.h, '#F6F3FF')
    c.rect(2, 2, c.w - 2, c.h - 2, None, 0, '#F0384C', 3)
    c.rect(c.w * .32, c.h * .30, c.w * .68, c.h * .82, None, 0, '#F0384C', 3)


def drum(K, x, y):
    """咚锵鼓王：红漆大鼓加狮头招牌。"""
    b, r, sw = K.b, K.r, K.sw
    red, gold = sw('#D2283C', hi='#FF9C8C'), sw('#F2C14E', hi='#FFF3C0')
    with b.at(x, y, 0, face=0, name='打鼓机'):
        W = 1.30
        shadowbase(K, W - .08, .98)
        b.put(box(W, 1.02, .72, .03, 'b'), {'f': K.cell('drumfront', 180, 98, drumfront), '*': red}, 0, 0, .05)
        b.put(box(W + .02, .44, 1.26, .03, 'b'), {'*': red}, 0, .28, .76)
        b.put(card(.92, .52), px(K, 'drumscr', 2, X.drum()), 0, .055, 1.36)
        b.put(frame([(-.51, 0), (.51, 0), (.51, .62), (-.51, .62)], [(-.46, .05), (.46, .05), (.46, .57), (-.46, .57)], .03, .008), gold, 0, .035, 1.31)
        b.put(box(W + .10, .52, .34, .04), {'f': K.glow('drumtop', 250, 60, lambda c: marquee(c, '咚锵鼓王', 'DRUM KING', '#F0384C', OR, f='kuaile')), '*': red}, 0, .26, 2.02)
        P = [(q[0], q[1] + .26, 2.016) for q in rrect(W + .12, .54, .05, 2)]
        b.put(tube(P, .012, 4, closed=True, up=(0, 0, 1)), K.N[YL])
        # 大鼓
        with b.at(0, -.19, .97, rx=48):
            g = lathe([(.27, -.17), (.312, -.11), (.330, -.04), (.330, .04), (.312, .11), (.27, .17)], 32, crease=70)
            b.put(g, red)
            for z in (-.165, .165):
                b.put(lathe([(.285, z - .022), (.292, z), (.285, z + .022)], 32, crease=70), gold)
            for i in range(16):
                a = tau * i / 16
                b.put(ball(.013, seg=5, rows=3), gold, cos(a) * .305, sin(a) * .305, .135)
            b.put(disc(.272, 32, .172), K.cell('drumskin', 130, 130, drumskin))
            for s, q in ((-1, 0), (1, .016)):
                b.put(tube([(s * .25, -.29, .206 + q), (s * -.02, .09, .187 + q)], [.014, .010], 6), sw('#E0B070'))
        for s in (-1, 1):
            wire(b, [(s * .36, .05, .78), (s * .34, -.06, .86), (s * .30, -.10, .90)], .028, gold, n=2, seg=6)
            # 小灯笼
            b.put(ball(.075, .075, .085, 9, 6), K.N[OR], s * .60, -.02, 1.86)
            for z in (1.775, 1.935):
                b.put(cyl(.035, .018, 8, 0, bottom=True), gold, s * .60, -.02, z)
            b.put(tube([(s * .60, -.02, 1.95), (s * .60, -.02, 2.03)], .005, 4, False), gold)
        r.col(W, .50, 2.36, 0, .27)
        r.col(W, 1.02, .80)
        r.col(.66, .60, 1.2, 0, -.16)
        r.spot('arcade_drum', 'look', '咚锵鼓王（打鼓机）', 0, -1.0, 0)


def drumfront(c):
    w, h = c.w, c.h
    c.vgrad(0, 0, w, h, '#E23A4A', '#A81C30')
    for i in range(-1, 8):
        c.arc(i * 26 + 13, h + 2, 20, 20, 180, 360, '#F2C14E', 2.4)
        c.arc(i * 26 + 13, h + 2, 12, 12, 180, 360, '#F2C14E', 1.8)
    im = X.Px(12, 9, '#C42C40')
    X.lion(im, 0, 0)
    c.paste(im.im, w / 2 - 30, 10, 60, 45, True)
    c.text(w * .16, h * .34, '咚', 'kuaile', 34, YL)
    c.text(w * .84, h * .34, '锵', 'kuaile', 34, YL)


def drumskin(c):
    m = c.w / 2
    c.rect(0, 0, c.w, c.h, '#F0DDB8')
    c.ell(m, m, m * .92, None, '#FFF4DC')
    c.ell(m, m, m * .52, None, '#F0384C')
    c.text(m, m, '咚', 'kuaile', 54, '#FFF4DC')


def hockey(K, x, y):
    b, r, sw = K.b, K.r, K.sw
    with b.at(x, y, 0, face=180, name='冰球桌'):
        W, L = 1.22, 2.30
        b.put(box(W - .34, L - .5, .50, .03, 'b'), K.dk2, 0, 0, 0)
        for s in (-1, 1):
            b.put(box(W - .30, .012, .05, 0, 'k'), K.N[CY], 0, s * (L / 2 - .244), .20, rz=0 if s < 0 else 180)
        b.put(slab(rrect(W, L, .20, 5), .20, .025, bottom=True), sw('#3C6CF0', hi='#BCD4FF'), 0, 0, .56)
        b.put(box(W - .24, L - .30, .10, .0, 'bt'), K.dk, 0, 0, .48)
        # 台面和护栏
        b.put(slab(rrect(W - .16, L - .16, .14, 5), .006), {'t': K.glow('rink', 128, 250, rink), '*': K.wh}, 0, 0, .76)
        o, i = rrect(W, L, .20, 5), rrect(W - .16, L - .16, .14, 5)
        rail = frame(o, i, .055, .014)
        b.put(rail.turn(rx=-90), K.wh, 0, 0, .815)
        b.put(tube([(a, c, .655) for a, c in rrect(W + .012, L + .012, .205, 4)], .012, 4, closed=True, up=(0, 0, 1)), K.N[MG])
        for s in (-1, 1):
            b.put(box(.40, .088, .05, .008), K.dk, 0, s * (L / 2 - .05), .775)
        # 记分拱门
        for s in (-1, 1):
            b.put(tube(smooth_path([(s * (W / 2 + .02), 0, .60), (s * (W / 2 + .03), 0, 1.25), (s * (W / 2 - .10), 0, 1.62), (s * .22, 0, 1.70)], 3), .026, 7, False), K.ch)
        b.put(box(.62, .16, .26, .03), {'f': px(K, 'hockled', 2, X.led('3 : 5', 72, 30, YL, None)), 'k': px(K, 'hockled', 2, X.led('3 : 5', 72, 30, YL, None)), '*': K.dk2}, 0, 0, 1.58)
        for q, (a, c, cc) in enumerate(((-.12, -.72, '#F0384C'), (.18, .66, GR))):
            b.put(lathe([(.075, 0), (.078, .022), (.07, .03), (.032, .036), (.028, .075), (0, .085)], 14, crease=60), sw(cc), a, c, .766)
        b.put(cyl(.045, .012, 14, .003), K.N[YL], .20, .10, .767)
        r.col(W + .04, L + .02, .82)
        r.col(.08, .08, 1.7, -W / 2 - .02, 0)
        r.col(.08, .08, 1.7, W / 2 + .02, 0)
        r.spot('arcade_hockey', 'look', '冰上弹弹（空气冰球）', 0, -L / 2 - .55, 0)


def rink(c):
    w, h = c.w, c.h
    c.vgrad(0, 0, w, h, '#EAF8FF', '#D2EEFF')
    for i in range(1, 9):
        for j in range(1, 17):
            c.ell(i * w / 9, j * h / 17, 1.1, None, '#A9D4F0')
    c.line([(0, h / 2), (w, h / 2)], MG, 3)
    c.ell(w / 2, h / 2, 24, None, None, MG, 3)
    c.whale(w / 2 - 2, h / 2, 13, '#4F8FE8', '#FFFFFF')
    for s in (0, h):
        c.arc(w / 2, s, 30, 26, 0, 360, '#3C6CF0', 3, 40)
    for y in (h * .28, h * .72):
        c.line([(0, y), (w, y)], '#3C6CF0', 2)


def fightcab(K, col, neonc, k):
    b, r, sw = K.b, K.r, K.sw
    W = .84
    P = [(-.34, .02), (-.34, .60), (-.52, .70), (-.53, .765), (-.18, .83), (-.14, .87), (.06, 1.40), (-.10, 1.47), (-.12, 1.70), (.30, 1.74), (.34, .02)]
    tags = ['front', 'under', 'lip', 'ctrl', 'sill', 'scr', 'soff', 'marq', 'top', 'back']
    white = sw('#F4F0FF')
    cabinet(K, P, W, {'front': K.cell('coin', 90, 78, coindoor), 'ctrl': K.cell('btn6', 96, 40, buttons6), 'lip': K.N[neonc], 'scr': px(K, 'fightscr', 2, X.fight()), 'marq': K.glow('fighttop', 210, 60, lambda c: marquee(c, '算力斗士', 'GIGAFIGHTER', '#3C8CF0', MG)), 'sill': K.dk, 'soff': K.dk, '*': K.dk2},
            {'f': K.cell('fside%d' % k, 100, 170, stripes(col, neonc, '#F4F0FF')), 'k': K.cell('fside%d' % k, 100, 170, stripes(col, neonc, '#F4F0FF')), '*': white}, K.N[neonc], tags=tags, upto=9)
    b.put(tube([(-.22, -.37, .80), (-.22, -.38, .885)], .008, 5, False), K.ch)
    b.put(ball(.026, seg=8, rows=5), sw('#F0384C'), -.22, -.382, .90)
    for i in range(6):
        b.put(cyl(.021, .018, 8, .004), sw((MG, YL, CY)[i % 3]), .02 + (i % 3) * .075, -.33 - (i // 3) * .07 + (.012 if i % 3 == 1 else 0), .805 - (i // 3) * .014, rx=10)


def fight(K, x, y):
    b, r = K.b, K.r
    with b.at(x, y, 0, face=180, name='格斗机'):
        for k, (f, col, n) in enumerate(((180, '#3C8CF0', CY), (0, '#F0508C', MG))):
            with b.at(0, -.37 if k == 0 else .37, 0, face=f):
                shadowbase(K, .782, .675)
                fightcab(K, col, n, k)
                stool(K, 0, -.98, ('#3C8CF0', '#F0508C')[k])
                r.spot(f'arcade_fight_{k + 1}', 'look', f'算力斗士（格斗机 {k + 1}P 位）', .62, -1.05, 0)
        # 两台中间的对战灯牌
        b.put(box(.16, .16, .54, .012), K.dk2, 0, 0, 1.69)
        with b.at(0, 0, 2.20):
            b.put(box(.86, .12, .34, .03), {'f': K.glow('vs', 130, 52, lambda c: [c.vgrad(0, 0, 130, 52, '#1E3C9C', '#A81C6C', horiz=True), c.text(65, 27, 'VS', 'pixel', 38, '#FFFFFF', st=2, sf='#200A40'), c.text(22, 27, '1P', 'pixel', 17, CY), c.text(108, 27, '2P', 'pixel', 17, YL)]), 'k': K.glow('vs', 130, 52, None), '*': K.dk})
        r.col(.86, 1.44, 2.3)


def shooter(K, x, y, zh, en, key, col, neonc):
    b, r, sw = K.b, K.r, K.sw
    with b.at(x, y, 0, face=0, name='射击机'):
        W = .72
        P = [(-.34, .02), (-.34, .74), (-.44, .82), (-.45, .88), (-.17, .95), (-.13, .99), (.05, 1.55), (-.22, 1.60), (-.24, 1.86), (.28, 1.90), (.34, .02)]
        tags = ['front', 'under', 'lip', 'ctrl', 'sill', 'scr', 'soff', 'marq', 'top', 'back']
        side = K.cell('side_' + key, 100, 200, stripes(neonc, YL, col))
        shadowbase(K, W - .062, .675)
        cabinet(K, P, W, {'front': K.cell('coin', 90, 78, coindoor), 'ctrl': K.cell('btn6', 96, 40, buttons6), 'lip': K.N[neonc], 'scr': px(K, 'shootscr', 2, X.shooter()), 'marq': K.glow('shoottop', 180, 64, lambda c: marquee(c, zh, en, col, VI)), 'sill': K.dk, 'soff': K.dk, '*': K.dk2}, {'f': side, 'k': side, '*': sw(col)}, K.N[neonc], tags=tags, upto=9)
        b.put(tube([(-.13, -.31, .915), (-.13, -.32, 1.0)], .009, 5, False), K.ch)
        b.put(ball(.028, seg=8, rows=5), K.N[YL], -.13, -.322, 1.02)
        for i in range(2):
            b.put(cyl(.026, .02, 9, .005), sw((MG, YL)[i]), .08 + i * .085, -.30, .915, rx=10)
        r.col(W, .82, 1.95, 0, -.04)
        r.spot('arcade_shooter', 'look', f'{zh}（射击机）', 0, -.98, 0)


def whack(K, x, y):
    """敲敲乱码：六个洞，乱码小影子冒头。"""
    b, r, sw = K.b, K.r, K.sw
    with b.at(x, y, 0, face=0, name='敲敲乱码'):
        W = 1.10
        shadowbase(K, W - .08, .84)
        P = [(-.46, .02), (-.46, .68), (.12, .90), (.44, .90), (.44, .02)]
        cabinet(K, P, W, {'s0': K.cell('whackfront', 150, 90, whackfront), 's1': K.cell('whacktop', 150, 88, whacktop), '*': K.dk3}, sw('#2FA08C', hi='#B0F4E4'), K.N[GR], upto=4)
        tilt = math.degrees(math.atan2(.22, .58))
        holes = [(-.32, .16), (0, .16), (.32, .16), (-.32, .44), (0, .44), (.32, .44)]
        with b.at(0, -.46, .68, rx=tilt):
            for i, (hx_, hy) in enumerate(holes):
                b.put(lathe([(.105, 0), (.112, .012), (.095, .018), (.085, .006)], 14, crease=60), K.wh, hx_, hy, .002)
                b.put(disc(.088, 14, .006), sw('#120C28').flat(.4), hx_, hy, 0)
                if i in (0, 2, 4):
                    with b.into(f'A_Mole{i // 2 + 1}', (hx_, hy, .0)):
                        b.put(lathe([(.075, .008), (.078, .07), (.06, .12), (.025, .145), (0, .15)], 10, crease=70), K.cell('mole%d' % (i % 3), 110, 60, lambda c, k=i % 3: mole(c, k)), hx_, hy, 0)
                        for s in (-1, 1):
                            b.put(box(.024, .02, .04, .003), sw((MG, '#5A3AA8', '#5A3AA8')[i % 3]), hx_ + s * .04, hy, .125)
                    r.mover(f'A_Mole{i // 2 + 1}', 'slide', [0, -1, 0], .13, .9 + i * .22, 'loop')
            # 软锤
            with b.at(.30, .02, .035, face=140):
                b.put(cyl(.05, .15, 12, .015, bottom=True), sw('#F0384C'), 0, -.12, .05, ry=90, k=1)
                b.put(tube([(.075, -.12, .05), (.075, .16, .04)], .013, 6), sw('#FFD54A'))
        b.put(box(W, .20, .84, .03, 'b'), {'f': K.cell('whackback', 130, 98, lambda c: [c.vgrad(0, 0, 130, 98, '#2FA08C', '#1C6A74'), [c.star((i * 43) % 130, (i * 29) % 98, 5, al('#FFFFFF', .5)) for i in range(12)]]), '*': sw('#2FA08C')}, 0, .34, .90)
        b.put(card(.86, .36), px(K, 'whackscr', 2, X.whack()), 0, .235, 1.14)
        b.put(frame([(-.47, 0), (.47, 0), (.47, .44), (-.47, .44)], [(-.43, .04), (.43, .04), (.43, .40), (-.43, .40)], .025, .006), K.wh, 0, .218, 1.10)
        r.col(W, .94, .86)
        r.col(W, .22, 1.76, 0, .34)
        r.spot('arcade_whack', 'look', '敲敲乱码（打地鼠）', 0, -1.0, 0)


def whackfront(c):
    c.vgrad(0, 0, c.w, c.h, '#38B49C', '#1C7A74')
    im = X.Px(10, 8, '#2A9484')
    im.sp(0, 0, X.GLITCH, {'a': '#5A3AA8', 'b': YL, 'w': '#FFFFFF'})
    c.paste(im.im, c.w * .5 - 25, 14, 50, 40, True)
    c.text(c.w / 2, 72, '看到乱码就敲！', 'huangyou', 16, '#FFFFFF', st=1.4, sf='#0E4A50')


def whacktop(c):
    c.vgrad(0, 0, c.w, c.h, '#8CE6C0', '#4CC4A0')
    for i in range(10):
        for j in range(6):
            if (i + j) % 2:
                c.rect(i * 15, j * 15, i * 15 + 15, j * 15 + 15, al('#FFFFFF', .20))


def mole(c, k):
    bg = (MG, '#5A3AA8', '#5A3AA8')[k]
    c.vgrad(0, 0, c.w, c.h, tone(bg, .08), tone(bg, -.08))
    for q in (-1, 1):
        c.rect(c.w / 2 + q * 11 - 4, c.h * .34, c.w / 2 + q * 11 + 4, c.h * .52, '#FFFFFF')
        c.rect(c.w / 2 + q * 11 - 1, c.h * .40, c.w / 2 + q * 11 + 3, c.h * .52, DK)
    c.rect(c.w / 2 - 8, c.h * .64, c.w / 2 + 8, c.h * .70, YL)
    for i in range(5):
        c.rect(6 + i * 21, c.h * (.8 + .1 * (i % 2)), 14 + i * 21, c.h * (.88 + .1 * (i % 2)), tone(bg, .16))


def gacha(K):
    b, r, sw = K.b, K.r, K.sw
    with b.at(3.05, 9.70, 0, face=180, name='扭蛋机'):
        for i in range(2):
            for j in range(3):
                c = (('#F0384C', '#3CB8D8'), ('#FFB14A', '#8C6CF0'), ('#3CB8D8', '#FF6FB4'))[j][i]
                with b.at(-.23 + i * .46, 0, j * .54):
                    b.put(box(.44, .44, .26, .015), {'f': K.cell('gacha%d' % ((i + j) % 2), 84, 46, lambda c_, k=(i + j) % 2: gachafront(c_, k)), '*': sw(c)}, 0, 0, 0)
                    b.put(cyl(.05, .035, 12, .008), K.wh, 0, -.222, .15, rx=90)
                    b.put(box(.07, .03, .018, .004), K.ch, 0, -.262, .141, ry=25)
                    b.put(box(.42, .42, .26, .01, 'b'), K.GLS, 0, 0, .26)
                    b.put(box(.44, .44, .025, .008), sw(c), 0, 0, .515)
                    rg = random.Random(i * 5 + j)
                    pile = [(-.135, -.13, 0), (-.01, -.14, 0), (.12, -.125, 0), (-.07, -.02, 0), (.06, -.03, 0), (.14, .06, 0), (-.13, .09, 0), (0, .09, 0), (-.06, -.085, .085), (.07, -.085, .088), (.0, .02, .092)]
                    for q, (gx, gy, gz) in enumerate(pile):
                        b.put(ball(.055, seg=7, rows=4), sw((MG, CY, YL, GR, '#FFFFFF')[(q * 2 + i + j) % 5]), gx + rg.uniform(-.008, .008), gy, .318 + gz, rx=rg.uniform(0, 90))
        r.col(.94, .48, 1.62)
        r.spot('arcade_gacha', 'look', '扭蛋机', 0, -.85, 0)


def gachafront(c, k):
    c.vgrad(0, 0, c.w, c.h, ('#FF5A6A', '#58D0E8')[k], ('#C8283C', '#2A8CB4')[k])
    c.rect(6, 6, 34, 40, '#FFFFFF', 3)
    c.star(20, 22, 10, (YL, MG)[k])
    c.rect(56, 24, 78, 42, '#17122C', 3)
    c.text(66, 12, '200', 'pixel', 12, '#FFFFFF')


# ------------------------------------------------------------------ 天花、灯、地面线

def lights(K):
    b, r, sw = K.b, K.r, K.sw
    with b.into('Ceiling'):
        b.put(floor(X0, X1, .1, D, H, .8, up=False), Tile('M_Arcade_Ceil', 2.4, world=True, jit=False))
        for p, q in (((X0, .1), (X0, D)), ((X0, D), (X1, D)), ((X1, D), (X1, .1)), ((X1, .1), (X0, .1))):
            trim(b, p, q, H - .14, .10, .14, K.dk2, .02, 'kt')
        # 三道横梁，下沿嵌灯条
        for i, y in enumerate((2.3, 4.9, 7.5)):
            b.put(box(X1 - X0, .22, .20, .02, 'tlr', n=(8, 1, 1)), K.dk2, 0, y, H - .20)
            b.put(box(X1 - X0 - .5, .05, .02, 0, 't', n=(6, 1, 1)), K.LM[(CY, MG, CY)[i]], 0, y, H - .218)
        # 六边形灯管阵
        for i, (x, y, c) in enumerate(((-2.75, 3.55, CY), (-1.40, 2.80, MG), (-2.75, 5.95, VI), (2.55, 3.55, MG), (2.55, 6.10, CY), (1.2, 1.2, YL), (-1.2, 1.2, VI))):
            R = .62 if i < 5 else .42
            P = [(x + cos(tau * q / 6) * R, y + sin(tau * q / 6) * R, H - .42) for q in range(6)]
            b.put(tube(P, .024, 5, closed=True, up=(0, 0, 1)), K.LM[c])
            for q in (0, 2, 4):
                b.put(tube([P[q], (P[q][0], P[q][1], H)], .004, 4, False), K.ch)
        # 镜球
        with b.at(4.2, 7.0, 0, name='镜球'):
            b.put(tube([(0, 0, H), (0, 0, 3.20)], .008, 5, False), K.ch)
            with b.into('A_Mirrorball', (0, 0, 3.0)):
                b.put(ball(.21, seg=18, rows=11), K.glow('mirror', 180, 110, mirrorball), 0, 0, 3.0)
                b.put(cyl(.05, .04, 10, .005), K.ch, 0, 0, 3.19)
        r.mover('A_Mirrorball', 'turn', [0, 1, 0], 360, 9, 'loop')
        # 吊着的像素招牌：挂在门厅两侧，回头能看到
        for x, y, rows, c in ((-3.30, 1.95, X.STAR, YL), (3.10, 2.15, X.HEART, MG)):
            with b.at(x, y, 2.62, face=0, name='吊牌'):
                pixheart(K, .075, c, rows, back=True)  # 吊在半空，背面也看得到
                for s in ((0,) if rows is X.STAR else (-.15, .15)):
                    b.put(tube([(s, -.03, len(rows) * .075 - .02), (s, -.03, H - 2.62)], .004, 4, False), K.ch)
    wallplay(K)
    # 地面发光线：从门口一路领到兑奖处，再把各区框出来
    def line(x0, y0, x1, y1, c, w=.045):
        L = math.dist((x0, y0), (x1, y1))
        b.put(box(L, w, .007, 0, 'b', n=(max(1, round(L / 1.5)), 1, 1)), K.N[c], (x0 + x1) / 2, (y0 + y1) / 2, 0, rz=math.degrees(math.atan2(y1 - y0, x1 - x0)))
    for s, c in ((-1, CY), (1, MG)):
        line(s * 1.05, .42, s * 1.05, 6.0, c)
        line(s * 1.05, 6.0, s * 1.75, 6.7, c)
        line(s * 1.75, 6.7, s * 1.75, 7.35, c)
        line(s * 1.22, .42, s * 1.22, 5.92, (MG, CY)[s > 0], .02)
    for i in range(5):
        y = 1.15 + i * 1.1
        for s in (-1, 1):
            line(0, y + .22, s * .22, y, (YL, MG, CY, VI, YL)[i], .05)
    P = [(-2.75 + cos(tau * q / 6 + pi / 6) * 1.62, 4.35 + sin(tau * q / 6 + pi / 6) * 1.95) for q in range(6)]
    for i in range(6):
        line(*P[i], *P[(i + 1) % 6], VI, .04)
    P = [(1.55, 3.05), (3.55, 3.05), (3.85, 3.35), (3.85, 6.95), (3.55, 7.25), (2.30, 7.25)]
    for i in range(len(P) - 1):
        line(*P[i], *P[i + 1], CY, .04)
    line(-5.72, 1.35, -5.72, 6.15, MG, .05)
    line(-5.58, 1.35, -5.58, 6.15, CY, .02)
    # 地上的字
    b.put(box(1.5, .5, .007, 0, 'b'), {'t': K.glow('welcome', 210, 70, lambda c: [c.vgrad(0, 0, 210, 70, '#2A1656', '#1C1244'), neon(c, 105, 35, '开始游戏', 'huangyou', 38, CY, blur=5, st=2)]), '*': K.N[CY]}, 0, .72, 0)


def wallplay(K):
    """跳舞机背后的大均衡器、后墙的「再来一局」、门上的安全出口灯。"""
    b = K.b
    with b.at(X1, 8.32, 2.36, face=270, name='均衡器'):
        neonframe(K, px(K, 'eqwall', 2, X.equalizer()), 2.60, 1.04, CY)

    def again(c):
        w, h = c.w, c.h
        c.vgrad(0, 0, w, h, '#1B1242', '#2A1450')
        for i in range(-3, 16):
            c.poly([(i * 18, h), (i * 18 + 9, h), (i * 18 + 9 + h * .5, 0), (i * 18 + h * .5, 0)], al('#FF3EA5', .05))
        neon(c, w * .5, h * .42, '再来一局', 'huangyou', 47, YL, blur=7, st=2.6, sp=3)
        neon(c, w * .5, h * .82, 'ONE MORE GAME', 'pixel', 17, CY, blur=4, st=1.4, sp=1.5)
    def newpost(c):
        """跳舞机旁边墙上的新机台海报：放射光、四个方向键。"""
        w, h = c.w, c.h
        c.vgrad(0, 0, w, h, '#33186E', '#B52A80')
        x, y = w * .5, h * .475
        for i in range(12):
            a = tau * i / 12
            c.poly([(x, y), (x + cos(a) * h, y + sin(a) * h), (x + cos(a + .26) * h, y + sin(a + .26) * h)], al('#FF7AC0', .17))
        for dx, dy, col in ((0, -1, CY), (1, 0, YL), (0, 1, MG), (-1, 0, GR)):
            px_, py = x + dx * w * .205, y + dy * w * .205
            q = w * .095
            c.rect(px_ - q, py - q, px_ + q, py + q, '#1B1242', 5)
            c.rect(px_ - q, py - q, px_ + q, py + q, None, 5, col, 2.6)
            P = [(0, -.66), (.66, .06), (.28, .06), (.28, .62), (-.28, .62), (-.28, .06), (-.66, .06)]    # 朝上的箭头，按方向转
            c.poly([(px_ + q * (-dy * u - dx * v), py + q * (dx * u - dy * v)) for u, v in P], col)
        c.star(x, y, w * .06, '#FFFFFF')
        neon(c, x, h * .135, '新到', 'huangyou', w * .25, YL, blur=5, st=2.2, sp=4)
        c.text(x, h * .815, '节拍方阵', 'huangyou', w * .185, '#FFFFFF', st=2.4, sf='#33186E')
        c.text(x, h * .915, '跳满三首，送一枚扭蛋币', 'sansb', w * .074, '#FFE6F4')
    with b.at(4.34, D, 1.22, name='新机台海报'):
        neonframe(K, K.glow('newpost', 190, 256, newpost), .92, 1.24, CY)
    with b.at(-4.80, D, 2.44, name='再来一局'):       # 右边会被对战灯牌挡住，挂左边
        neonframe(K, K.glow('again', 236, 96, again), 2.26, .92, MG)

    def way(c):
        c.vgrad(0, 0, c.w, c.h, '#23B26A', '#159A58')
        c.rect(3, 3, c.w - 3, c.h - 3, None, 3, '#DFFFEA', 1.6)
        c.text(c.w * .62, c.h * .52, '安全出口', 'sansb', 22, '#FFFFFF')
        # 往门外跑的小人
        x, y, q = 28, 24, '#FFFFFF'
        c.ell(x + 3, y - 12, 3.6, 3.6, q)
        c.stroke([(x + 1, y - 7), (x - 2, y + 2)], 5.4, 4.6, q)
        c.stroke([(x, y - 6), (x + 8, y - 3), (x + 11, y - 8)], 2.6, 2.2, q)
        c.stroke([(x - 1, y - 6), (x - 8, y - 2), (x - 7, y + 3)], 2.6, 2.2, q)
        c.stroke([(x - 2, y + 1), (x + 5, y + 6), (x + 3, y + 14)], 3.2, 2.6, q)
        c.stroke([(x - 3, y + 1), (x - 5, y + 9), (x - 13, y + 11)], 3.2, 2.6, q)
    with b.at(0, .1, 2.70, face=0, name='出口灯'):
        b.put(box(.74, .055, .27, .012, 'k'), {'f': K.glow('exitway', 148, 54, way), '*': K.dk2}, 0, -.0275, 0)


def mirrorball(c):
    rg = random.Random(4)
    for i in range(18):
        for j in range(11):
            t = rg.random()
            c.rect(i * 10, j * 10, i * 10 + 10, j * 10 + 10, '#6A60A0')
            c.rect(i * 10 + .8, j * 10 + .8, i * 10 + 9.2, j * 10 + 9.2, '#FFFFFF' if t > .8 else rg.choice(['#C9C4EC', '#A79CE0', '#E3B4E8', '#9CE0F0', '#8C80CC']))


def layout(K):
    r = K.r
    r.spawn('main', 0, 1.35, 0)
    r.stand(.05, 8.95, 180, 'work', 'staff')
    r.stand(-1.65, 6.95, 20, 'stand', 'staff')
    r.stand(-5.35, 3.18, 270, 'stand', 'student')
    r.stand(-5.35, 5.44, 270, 'lean', 'child')
    r.stand(-2.75, 6.10, 180, 'stand', 'student')
    r.stand(-4.30, 8.15, 0, 'stand', 'student')
    r.stand(4.85, 7.10, 25, 'stand', 'student')
    r.stand(1.55, 3.65, 60, 'chat', 'student')
    r.stand(1.75, 2.95, 330, 'chat', 'student')
    r.stand(.9, 7.10, 0, 'queue', 'child')
    r.stand(3.95, 4.92, 90, 'phone', 'adult')
    r.stand(-4.9, 1.65, 200, 'phone', 'student')
    N = [(0, 0), (0, 1.35), (0, 3.0), (0, 4.9), (0, 6.7), (-1.1, 7.2), (-3.4, 7.0), (-4.75, 6.4), (-4.85, 4.2), (-4.6, 2.3), (-2.4, 2.0), (1.6, 7.2), (3.9, 7.35), (4.15, 5.6), (4.2, 3.0), (2.3, 2.2)]
    E = [(0, 1, 1.6), (1, 2, 1.8), (2, 3, 1.8), (3, 4, 1.8), (4, 5, 1.2), (5, 6, 1.2), (6, 7, 1.2), (7, 8, 1.2), (8, 9, 1.2), (9, 10, 1.2), (10, 1, 1.2), (4, 11, 1.2), (11, 12, 1.0), (12, 13, .8), (13, 14, .8), (14, 15, 1.2), (15, 1, 1.2)]
    r.walk(N, E)
    for x, y, z, c, g in ((-5.6, 3.2, 2.6, '#FF7AC0', 4.2), (-5.4, 7.6, 2.8, '#FF9CD0', 3.8), (0, 8.7, 2.8, '#FF6FB8', 4.6), (0, 4.2, 3.2, '#8C8CFF', 5.0), (-2.75, 4.35, 3.2, '#5CE0F4', 4.4), (2.55, 5.15, 3.2, '#5CE0F4', 4.4), (5.6, 3.0, 2.8, '#FF8A6A', 4.2), (5.2, 7.8, 2.9, '#C08CFF', 4.4), (0, 1.0, 3.2, '#8CB4FF', 4.2), (3.6, 1.2, 2.8, '#FFB06A', 3.4)):
        r.lamp(x, y, z, c, g, 'neon')
    r.sound('indoor', 0, 5, 1.5, 11)
    r.area('抓娃娃机', -5.9, 3.7, 2.2, 5.2)
    r.area('兑奖处', 0, 8.6, 4.6, 2.8)
    r.area('跳舞机', 5.2, 8.3, 2.6, 2.8)
    r.area('赛车和投篮', 5.6, 4.0, 2.8, 5.2)
    r.area('对战区', 2.55, 5.15, 2.6, 3.8)
    r.area('门口', 0, 1.2, 4.0, 2.2)
    r.cam('door', (0.0, .60, 1.6), (.10, 8.4, 1.50), 76)
    r.cam('claw', (-2.2, 6.45, 1.6), (-6.6, 3.2, 1.25), 70)
    r.cam('race', (1.2, 3.25, 1.6), (6.6, 4.1, 1.15), 72)
    r.cam('prize', (-1.0, 5.75, 1.6), (.55, 9.6, 1.45), 72)
    r.cam('back', (2.0, 7.55, 1.6), (-1.8, 1.0, 1.05), 74)
    r.cam('dance', (1.6, 6.55, 1.6), (5.4, 8.9, 1.25), 72)
