# -*- coding: utf-8 -*-
"""每一家店的门面。函数在立面坐标系里画：x 从 0 到 W，z=0 是地面，-y 朝街。"""
import math
from math import cos, pi, sin, tau

from kit import *

STRIPE = dict(orange=('c:orange', 'c:white'), green=('c:green', 'c:white'), pink=('c:sakura', 'c:white'), coral=('c:coral', 'c:white'), blue=('c:sky', 'c:white'), red=('c:red', 'c:cream'),
              teal=('c:teal', 'c:white'), yellow=('c:yellow', 'c:white'), navy=('c:navy', 'c:cream'), violet=('c:violet', 'c:white'), cream=('c:cream', 'c:ivory'))


# ---------------------------------------------------------------- 通用件
def shell(W, hz, head, pt, pw=.38, plinth='c:gray2', ph=.32, top=H1, ret=.16, band_t='c:white'):
    """门楣墙、两侧壁柱、勒脚、楼层线。"""
    wall(0, W, hz, top, head)
    k.quad((0, 0, hz), (0, ret, hz), (W, ret, hz), (W, 0, hz), head if not k.reg[head].strip else 'c:cream')
    for a, b in ((0, pw), (W - pw, W)):
        k.quad((a, 0, 0), (b, 0, 0), (b, 0, hz), (a, 0, hz), pt, zr=(0, hz))
        k.box(a, -.035, 0, b, 0, ph, plinth, 'flrt', .012)
    rt = pt if not k.reg[pt].strip else 'c:cream'
    k.quad((pw, 0, 0), (pw, ret, 0), (pw, ret, hz), (pw, 0, hz), rt)
    k.quad((W - pw, ret, 0), (W - pw, 0, 0), (W - pw, 0, hz), (W - pw, ret, hz), rt)
    if band_t:
        band(-.02, W + .02, top - .1, .16, .1, band_t)


def undersoffit(W, y, z=3.76):
    """阳台底下的一道灯带，照亮门头。"""
    k.box(.35, -y - .06, z - .05, W - .35, -y, z, 'l:warm', 'fd')


def platform(x0, x1, z, y0=.24, y1=.85, t='sh:gwhite', steps=1, dz=.22):
    """橱窗里的展台，可以分级。"""
    for i in range(steps):
        a = lerp(y0, y1, i / steps)
        k.box(x0 + .03, a, z - .3 if i else z - .08, x1 - .03, y1, z + i * dz, t, 'flrt', .008)
    return [(lerp(y0, y1, (i + .5) / steps), z + i * dz) for i in range(steps)]


def shopfront(W, sign, show, head='pl:cream', pt='c:white', fr='c:white', rim='c:white', sw=None, sz=2.98, hz=2.72, pw=.38, door='r', dw=1.05, dt='c:brown', kickt='st:tile', sill=.45,
              depth=1.4, floor='d:floorwood', side='sh:gcream', n=3, awn=None, ad=.8, can=None, goods=None, lamps=0, neon=None, plinth='c:gray2', pill=False, col='c:brass', gap=.3, steps=1, cx=None, sy=0.):
    """一般店面：橱窗加一扇门。goods(x0,x1,层) 往展台上摆东西。"""
    shell(W, hz, head, pt, pw, plinth)
    a, b = pw, W - pw
    showbox(a, b, .015, hz, depth, show, floor, side)
    zone = dw + .22
    if door == 'r':
        wins, dc = [(a, b - zone)], b - zone / 2
    elif door == 'l':
        wins, dc = [(a + zone, b)], a + zone / 2
    else:
        m = (a + b) / 2
        wins, dc = [(a, m - zone / 2), (m + zone / 2, b)], m
    for x0, x1 in wins:
        kick(x0, x1, sill, kickt, .04)
        glazing(x0, x1, sill + .06, hz, .06, max(1, round((x1 - x0) / (W / n / 1.1))), fr)
        lv = platform(x0, x1, sill + .1, .2, .8, 'sh:gwhite', steps)
        if goods:
            goods(x0 + .12, x1 - .12, lv)
        for q in (x0, x1):
            if a < q < b:
                k.box(q - .05, .02, 0, q + .05, .16, hz, fr, 'flr')
    swing(dc, dw, 2.2, .1, dt, True, 1 if dc < W / 2 else -1)
    k.quad((dc - zone / 2 + .05, .1, 2.27), (dc + zone / 2 - .05, .1, 2.27), (dc + zone / 2 - .05, .1, hz), (dc - zone / 2 + .05, .1, hz), 'glass')
    sw = sw or min(W - .9, 6.4)
    if awn:
        awning(pw * .6, W - pw * .6, hz + .16, ad, .36, *STRIPE[awn])
    if can:
        canopy(.05, W - .05, hz + .04, ad, can)
    r = signbox(sign, cx or W / 2, sz + (.12 if awn else 0) + (.12 if can else 0), sw, .16, sy, rim, neon=neon, pill=pill)
    for i in range(lamps):
        gooseneck(lerp(r[0], r[1], (i + .5) / lamps), r[3] + .06, .5, col, col)
    k.lamp(W / 2, -.9, 2.4, '#FFE2B0', 6, 'street')
    return dc


def eave(x0, x1, z, d=.85, drop=.32, tile='d:rooftile', wood='c:brown', n=None):
    """披檐：瓦面、椽子、檐口。"""
    m = max(1, int((x1 - x0) / 1.6))
    for i in range(m):
        a, b = lerp(x0, x1, i / m), lerp(x0, x1, (i + 1) / m)
        k.quad((a, -d, z - drop), (b, -d, z - drop), (b, 0, z), (a, 0, z), tile)
    k.quad((x0, 0, z - .09), (x1, 0, z - .09), (x1, -d, z - drop - .09), (x0, -d, z - drop - .09), wood)
    k.box(x0, -d - .03, z - drop - .1, x1, -d, z - drop + .02, wood, 'flrtd', .01)
    for q, s in ((x0, 0), (x1, 1)):
        p = [(q, 0, z - .09), (q, -d, z - drop - .09), (q, -d, z - drop), (q, 0, z)]
        k.poly(p if not s else p[::-1], wood)
    for i in range(int((x1 - x0) / .42) + 1):
        x = lerp(x0 + .08, x1 - .08, i / max(1, int((x1 - x0) / .42)))
        k.bar((x, -d + .02, z - drop - .12), (x, 0, z - .12), .05, .06, wood, 'fbd')
    k.rod((x0 - .04, -.03, z + .05), (x1 + .04, -.03, z + .05), .07, 'c:roofblue', 7, '01')


def lattice(x0, x1, z0, z1, y, t='c:brown', step=.13, w=.035, rails=(.0, .5, 1.)):
    n = int((x1 - x0) / step)
    for i in range(n + 1):
        x = lerp(x0 + w / 2, x1 - w / 2, i / n)
        k.box(x - w / 2, y, z0, x + w / 2, y + .05, z1, t, 'flr')
    for f in rails:
        z = lerp(z0, z1 - .06, f)
        k.box(x0, y - .008, z, x1, y + .05, z + .06, t, 'ftd')


def table(x0, x1, y0, y1, z, t='c:wood', cloth=None):
    """外摆货台。"""
    k.box(x0, y0, z - .05, x1, y1, z, t, 'fblrtd', .012)
    for a in (x0 + .05, x1 - .1):
        for b in (y0 + .05, y1 - .1):
            k.box(a, b, 0, a + .05, b + .05, z - .05, t, 'fblr')
    if cloth:
        k.cloth(x0 + .02, x1 - .02, z - .3, z - .0, y0 - .02, cloth, max(1, int((x1 - x0) / .8)), 1, .25)
    k.solid(x0, y0, 0, x1, y1, z)


def tiers(x0, x1, y, z, n, d=.3, h=.28, t='c:wood'):
    """阶梯货架，前低后高。返回每级 (y 中线, 顶面高)。"""
    out = []
    for i in range(n):
        a = y + i * d
        k.box(x0, a, z if i == 0 else z + i * h - .04, x1, y + n * d if i == n - 1 else a + d, z + (i + 1) * h, t, 'flrt', .01)
        out.append((a + d / 2, z + (i + 1) * h))
    k.solid(x0, y, 0, x1, y + n * d, z + n * h)
    return out


def star3(x, z, r, y, t='l:yellow', side=None, d=.06, inner=.45, n=5, rot=90):
    k.plate(starpts(x, z, r, inner, n, rot), y - d, y, t, side or t)


def bulbs(x0, z0, x1, z1, y, t='l:warm', step=.34, r=.045):
    """招牌四周的灯泡。"""
    L = [((x0, z0), (x1, z0)), ((x1, z0), (x1, z1)), ((x1, z1), (x0, z1)), ((x0, z1), (x0, z0))]
    for (a, b), (c, d) in L:
        m = max(1, round(math.hypot(c - a, d - b) / step))
        for i in range(m):
            x, z = lerp(a, c, i / m), lerp(b, d, i / m)
            with k.at(x, y, z, rx=90):
                k.lathe(0, 0, [(r, 0), (r * .8, r * .7), (.004, r)], t, 6)


def ivy(x0, x1, z0, z1, y=-.03, kind='ivy1'):
    k.card((x0, y, z0), (x1, y, z0), (x1, y - .03, z1), (x0, y - .03, z1), 'lf:' + kind, (.15, .15, 0, 0), both=False)


def service_door(x, t='d:door_steel', w=.95):
    k.box(x - w / 2 - .07, -.05, 0, x + w / 2 + .07, 0, 2.24, {'f': 'c:gray2', '*': 'c:gray2'}, 'flrt')
    k.quad((x - w / 2, -.06, .03), (x + w / 2, -.06, .03), (x + w / 2, -.06, 2.16), (x - w / 2, -.06, 2.16), t)
    k.rod((x + w / 2 - .12, -.12, 1.0), (x + w / 2 - .12, -.12, 1.16), .014, 'c:steel', 5, '01')
    k.box(x - w / 2 - .05, -.32, .0, x + w / 2 + .05, 0, .035, 'c:gray3', 'flrt')


# ---------------------------------------------------------------- 可以进的七家店
def homeware(W, nf):
    shell(W, 2.78, 'pl:yellow', 'st:tilesand', .45, 'c:orange', band_t='c:orange')
    c = W / 2
    showbox(.45, W - .45, .015, 2.78, 2.3, 'sh:home', 'd:floortile', 'sh:gyellow')
    autodoor('homeware', '锅碗瓢盆生活馆', c, 1.7, 2.3, .16, 'c:orange', 'c:brown', 'c:yellow', matt='d:mat_brown')
    k.quad((c - .92, .16, 2.47), (c + .92, .16, 2.47), (c + .92, .16, 2.78), (c - .92, .16, 2.78), 'glass')
    for s, (a, b) in enumerate(((.45, c - .98), (c + .98, W - .45))):
        kick(a, b, .42, 'st:tilesand', .03, 'c:orange')
        glazing(a, b, .48, 2.76, .05, 3, 'c:orange')
        lv = platform(a, b, .55, .26, 1.15, 'sh:gcream', 3, .3)
        cols = ['sh:gred', 'sh:gteal', 'sh:gyellow', 'sh:gwhite', 'sh:gorange', 'sh:ggreen']
        for i in range(4):
            pot(lerp(a + .3, b - .3, i / 3), lv[0][0], lv[0][1], .15, cols[(i + s) % 6])
        for i in range(5):
            bowlstack(lerp(a + .25, b - .25, i / 4), lv[1][0], lv[1][1], .13, [cols[(i + 2 + s) % 6], 'sh:gwhite'])
        for i in range(4):
            pot(lerp(a + .35, b - .35, i / 3), lv[2][0], lv[2][1], .17, cols[(i + 3 + s) % 6], n=9)
        for q in (a, b):
            k.box(q - .06, 0, 0, q + .06, .15, 2.78, 'c:orange', 'flr')
    r = signbox('home_main', c, 3.12, 7.9, .2, 0, 'c:orange', neon='l:amber')
    awning(.55, W - .55, 2.98, .86, .4, 'c:orange', 'c:white', 20)
    # 篷下横杆上挂一排锅铲
    for a, b in ((.75, c - 1.15), (c + 1.15, W - .75)):
        k.rod((a, -.42, 2.44), (b, -.42, 2.44), .016, 'c:brass', 5, '01')
        for i in range(5):
            x = lerp(a + .2, b - .2, i / 4)
            pan(x, -.44, 2.02, .15 + .03 * (i % 2), ['c:red', 'c:teal', 'c:yellow', 'c:charcoal', 'c:sky'][i], 'c:charcoal', 90, 10)
            k.lamp(x, -.6, 2.1, '#FFE2B0', 3, 'street') if i == 2 else None
    # 外摆：左边叠碗，右边竹器和扫帚
    lv = tiers(.7, 3.3, -.84, 0, 2, .38, .36, 'c:wood')
    for i in range(6):
        bowlstack(.95 + i * .42, lv[0][0], lv[0][1], .16, [['c:sky', 'c:white'], ['c:red', 'c:cream'], ['c:teal', 'c:white']][i % 3], 4)
    for i in range(5):
        pot(1.0 + i * .5, lv[1][0], lv[1][1], .18, ['c:red', 'c:yellow', 'c:teal', 'c:orange', 'c:sky'][i])
    lv = tiers(W - 3.2, W - 1.2, -.84, 0, 2, .38, .36, 'c:wood')
    for i in range(5):
        cup(W - 3.0 + i * .4, lv[0][0], lv[0][1], .24, ['c:mint', 'c:sakura', 'c:sky', 'c:yellow', 'c:coral'][i], 'c:white')
    for i in range(4):
        k.lathe(W - 2.95 + i * .5, lv[1][0], [(.1, lv[1][1]), (.15, lv[1][1] + .06), (.13, lv[1][1] + .2), (.05, lv[1][1] + .27)], ['c:silver', 'c:red', 'c:sky', 'c:brass'][i], 9)
        k.tube([(W - 2.95 + i * .5 + .14 * cos(q), lv[1][0], lv[1][1] + .2 + .16 * sin(q)) for q in (0, .8, 1.57, 2.34, pi)], .012, 'c:charcoal', 4)
        k.rod((W - 2.95 + i * .5 + .12, lv[1][0], lv[1][1] + .12), (W - 2.95 + i * .5 + .24, lv[1][0], lv[1][1] + .22), .022, 'c:gray1', 5)
    for i in range(5):                                    # 扫帚桶
        x = W - .82 + .05 * (i - 2)
        k.rod((x, -.4 + .03 * (i % 2), .1), (x + .06 * (i - 2), -.38, 1.35 + .1 * (i % 3)), .012, 'c:wood', 4)
        k.box(x + .06 * (i - 2) - .07, -.42, 1.32 + .1 * (i % 3), x + .06 * (i - 2) + .07, -.34, 1.52 + .1 * (i % 3), ['c:yellow', 'c:red', 'c:teal', 'c:green', 'c:sky'][i], 'fblrt')
    k.lathe(W - .82, -.4, [(.17, 0), (.21, .42)], 'c:steel', 9)
    zt = upper(W, H1, nf, 'sash', 'pl:cream', 'c:ivory', 'c:white', 3, 1.5, 1.45, 1.0, ('cream', 'plants', 'sheer', 'kitty'), .5, 'flat', acs=0, bandd=.12)
    pan(W * .335, -.22, 5.35, .56, 'c:red', 'c:charcoal', 118, 18)          # 墙上的大锅
    pan(W * .665, -.22, 5.2, .48, 'c:teal', 'c:charcoal', 66, 18)
    plate2('b_pan', .35, 5.2, .6)
    aboard('ab_sale', c - 1.35, -1.25, -12, .55)
    spot('homeware_shop', 'shop', '锅碗瓢盆生活馆', c, -1.1)
    stand(1.9, -1.35, (0, 1), 'stand', 'adult')
    stand(W - 1.1, -1.2, (.4, -1), 'work', 'staff')
    return zt


def bookshop(W, nf):
    dk, wd = 'st:wooddark', 'c:darkwood'
    shell(W, 2.72, dk, dk, .42, 'c:charcoal', .4, band_t=None)
    c = 5.35
    showbox(.42, W - .42, .015, 2.72, 2.3, 'sh:books', 'd:floorwood', 'sh:gwood', 'sh:gwood')
    autodoor('bookshop', '断章书店', c, 1.6, 2.28, .16, wd, 'c:brass', 'c:cream', matt='d:mat_brown')
    k.quad((c - .86, .16, 2.45), (c + .86, .16, 2.45), (c + .86, .16, 2.72), (c - .86, .16, 2.72), 'glass')
    # 左：凸出来的木窗
    x0, x1, d, s = .62, c - 1.0, .46, .34
    p = [(x0, 0), (x0 + s, -d), (x1 - s, -d), (x1, 0)]
    q = [(a, b) for a, b in p]
    k.prism(q, .0, .5, 'c:darkwood', None)
    k.prism([(x0 - .04, 0), (x0 + s - .03, -d - .05), (x1 - s + .03, -d - .05), (x1 + .04, 0)], .5, .58, 'c:brown', 'c:brown', 'c:brown', .012)
    for (a, b) in zip(p, p[1:]):
        l = math.hypot(b[0] - a[0], b[1] - a[1])
        with k.at(a[0], a[1], 0, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))):
            glazing(.0, l, .58, 2.5, 0, 3 if l > 1.2 else 1, wd, .05, .05, transom=2.1)
            ring4(.22, .12, l - .22, .42, .03, -.02, 0, 'c:brown') if l > 1.2 else None
    k.prism([(x0 - .06, 0), (x0 + s - .05, -d - .1), (x1 - s + .05, -d - .1), (x1 + .06, 0)], 2.5, 2.66, wd, wd, wd, .02)
    lv = platform(x0 + .05, x1 - .05, .58, -.36, 1.05, 'sh:gwood', 3, .27)
    for i in range(7):
        bookface(lerp(x0 + .5, x1 - .5, i / 6), lv[0][0], lv[0][1], i, .24)
    books(x0 + .25, x0 + 1.5, lv[1][0], lv[1][1])
    for i in range(4):
        bookface(lerp(x0 + 1.8, x1 - .5, i / 3), lv[1][0], lv[1][1], i + 3, .24)
    for i in range(3):
        bookpile(x0 + .45 + i * .5, lv[2][0], lv[2][1], 4 + i)
    books(x0 + 2., x1 - .3, lv[2][0], lv[2][1])
    lantern(x0 + 1.0, .1, 2.22, .1, 'l:warm', 'c:brass', .22)
    lantern(x1 - 1.0, .1, 2.22, .1, 'l:warm', 'c:brass', .22)
    k.solid(x0, -d, 0, x1, 0, 2.6)
    # 右：平窗，书排满
    a, b = c + 1.0, W - .42
    kick(a, b, .5, dk, .03, 'c:brown')
    glazing(a, b, .56, 2.7, .05, 3, wd, transom=2.2)
    lv = platform(a, b, .62, .26, .95, 'sh:gwood', 2, .32)
    books(a + .1, b - .9, lv[1][0], lv[1][1])
    for i in range(6):
        bookface(lerp(a + .3, b - .3, i / 5), lv[0][0], lv[0][1], i + 2, .23)
    bookpile(b - .5, lv[1][0], lv[1][1], 6)
    for x in (.42, x1 + .06, c + .95, W - .42):
        pier(x - .11, x + .11, .4, 2.72, .07, wd, .015)
    # 齿饰檐口
    band(-.02, W + .02, 3.68, .1, .16, wd)
    band(-.05, W + .05, 3.78, .16, .24, wd, .025)
    for i in range(22):
        x = lerp(.2, W - .2, i / 21)
        k.box(x - .07, -.13, 3.58, x + .07, 0, 3.68, 'c:brown', 'flrd')
    r = signbox('book_main', W / 2, 2.8, 4.55, .12, 0, 'c:brass', .035)
    for i in range(4):
        gooseneck(lerp(r[0] + .4, r[1] - .4, i / 3), 3.98, .56)
    walllamp(c - 1.0, 2.0, 'c:brass')
    walllamp(c + 1.0, 2.0, 'c:brass')
    awning(c + 1.0, W - .3, 2.86, .8, .34, 'c:cream', 'c:ivory', 9)
    plate2('b_book', .32, 3.35, .58)
    # 书车
    with k.at(W - 1.5, -1.35):
        for z in (.28, .62):
            k.box(-.62, -.2, z, .62, .2, z + .04, 'c:brown', 'fblrtd', .01)
            books(-.56, .5, -.02, z + .04, .2, (.17, .25))
        for x in (-.62, .58):
            k.box(x, -.2, .12, x + .04, .2, .98, 'c:brown', 'fblrt', .01)
            for y in (-.16, .16):
                k.ball(x + .02, y, .06, .06, 'c:charcoal', 6, 3)
        k.box(-.62, -.2, .94, .62, .2, .98, 'c:brown', 'fblrtd', .01)
        for i in range(4):
            bookface(-.42 + i * .28, .02, .98, i + 1, .2, -8)
        k.solid(-.62, -.2, 0, .66, .2, 1.)
    aboard('ab_book', c - 1.6, -1.3, 10, .56, t='c:darkwood')
    flowerpot(c + 1.25, -.35, 0, .62, 'c:darkwood')
    zt = upper(W, H1, nf, 'arch', 'pl:cream', 'c:ivory', wd, 4, 1.15, 1.85, .7, ('books', 'tall_wood', 'books', 'cafe'), .55, acs=0, bandd=.13)
    ivy(W - 2.6, W - .1, 3.95, 8.2)
    ivy(.05, 1.7, 5.4, 8.0, kind='ivy2')
    spot('bookshop_shop', 'shop', '断章书店', c, -1.1)
    stand(2.6, -1.3, (0, 1), 'stand', 'student')
    stand(W - 2.3, -1.9, (.3, 1), 'stand', 'elder')
    return zt


def accessory(W, nf):
    wl, sv = 'pl:lavender', 'c:silver'
    c = W / 2
    holes = [(.7, .5, 2.5, 2.35, .2), (c - .86, .0, 1.72, 2.86, .2), (W - 3.2, .5, 2.5, 2.35, .2)]
    wall(0, W, 0, H1, wl, holes, 'c:white')
    for x, z, w, h, _ in holes:
        archopen(x, z, w, h, 'c:lavender', sv, .2, 14)
    k.box(0, -.05, 0, c - .98, 0, .34, 'c:white', 'flrt', .015)
    k.box(c + .98, -.05, 0, W, 0, .34, 'c:white', 'flrt', .015)
    showbox(.3, W - .3, .015, 2.95, 2.3, 'sh:acc', 'sh:gwhite', 'sh:gviolet', y0=.2)
    autodoor('accessory', '星屑饰品', c, 1.6, 2.24, .22, 'c:white', 'c:silver', 'c:lavender', matt=None)
    mat_(c, 1.4, .8, -.55, 'c:lavender')
    k.quad((c - .84, .22, 2.4), (c + .84, .22, 2.4), (c + .84, .22, 2.9), (c - .84, .22, 2.9), 'glass')
    star3(c, 2.62, .15, .2, 'l:yellow')
    for x, z, w, h, _ in (holes[0], holes[2]):
        k.box(x - .1, -.12, z - .1, x + w + .1, .18, z + .01, sv, 'flrtd', .02)
        k.quad((x, .19, z), (x + w, .19, z), (x + w, .19, z + h), (x, .19, z + h), 'glass')
        lv = platform(x - .1, x + w + .1, z + .1, .3, 1.0, 'sh:gviolet', 2, .26)
        for i in range(3):                                # 项链胸台
            q = x + w * (i + .5) / 3
            zz = lv[1][1]
            k.lathe(q, lv[1][0], [(.13, zz), (.1, zz + .05), (.15, zz + .22), (.07, zz + .36), (.055, zz + .46)], 'sh:gwhite', 9, 't')
            k.tube([(q + .1 * cos(a), lv[1][0] - .12 - .02 * sin(a), zz + .27 - .09 * sin(a)) for a in (0, .6, 1.2, 1.94, 2.54, pi)], .009, 'sh:ggold', 4)
            star3(q, zz + .15, .045, lv[1][0] - .14, 'sh:ggold', d=.015)
        for i in range(5):                                # 首饰盒
            q = x + w * (i + .5) / 5
            k.box(q - .07, lv[0][0] - .06, lv[0][1], q + .07, lv[0][0] + .06, lv[0][1] + .07, ['sh:gpink', 'sh:gwhite', 'sh:gsky'][i % 3], 'flrt', .008)
            k.lathe(q, lv[0][0], [(.01, lv[0][1] + .07), (.035, lv[0][1] + .11), (.004, lv[0][1] + .15)], ['sh:gcyan', 'sh:gpink', 'sh:gyellow'][i % 3], 5)
        for i in range(5):                                # 星星挂饰
            q, l = x + w * (i + .5) / 5, k.rng.uniform(.35, .95)
            if abs(q - x - w / 2) > w * .36:
                l = max(l, .8)
            k.rod((q, .34, z + h + .1), (q, .34, z + h - l), .004, 'sh:gsilver', 3)
            star3(q, z + h - l - .08, .085, .35, 'sh:ggold' if i % 2 else 'sh:gsilver', d=.02)
    r = signbox('acc_main', c, 3.0, 5.0, .16, 0, sv, pill=True)
    for s in (-1, 1):
        star3(c + s * 2.95, 3.5, .26, -.02, 'l:yellow' if s < 0 else 'l:sakura', sv, .1)
        star3(c + s * 3.55, 3.28, .15, -.02, 'l:violet', sv, .08)
        flowerpot(c + s * 1.2, -.4, 0, .66, 'c:white')
    band(-.02, W + .02, 3.82, .14, .14, sv, .02)
    zt = upper(W, H1, nf, 'arch', wl, 'c:white', 'c:white', 3, 1.3, 1.75, .8, ('sheer', 'pink', 'tall_cream', 'plants'), .8, acs=0, bandd=.12)
    # 月牙灯
    o, i = arcpts(.0, .0, .78, 62, 298, 16), arcpts(.36, .0, .72, 80, 280, 14)[::-1]
    with k.at(W - 1.0, 0, 5.75, ry=0):
        k.plate([(a, b) for a, b in o] + i, -.32, -.18, 'l:yellow', sv, sv)
        k.rod((-.7, 0, 0), (-.7, -.2, 0), .03, sv, 5)
        star3(.22, .1, .2, -.2, 'l:white', sv, .08)
        k.rod((.22, 0, .1), (.22, -.2, .1), .02, sv, 4)
    plate2('b_star', .4, 5.3, .6, col=sv)
    k.lamp(c, -.9, 2.5, '#E9D2FF', 6, 'street')
    k.lamp(W - .8, -.9, 5.7, '#FFE9A8', 5, 'neon')
    spot('accessory_shop', 'shop', '星屑饰品', c, -1.1)
    stand(1.9, -1.2, (0, 1), 'stand', 'student')
    stand(2.5, -1.3, (-.3, 1), 'chat', 'student')
    return zt


def phone_shop(W, nf):
    c = W / 2
    wall(0, W, 2.95, H1, 'c:sky')
    # 圆角白色大门框
    A = [(W - .12, 0)] + arcpts(W - .97, 3.85, .85, 0, 90, 7) + arcpts(.97, 3.85, .85, 90, 180, 7) + [(.12, 0)]
    B = [(W - .78, 0)] + arcpts(W - 1.38, 2.35, .6, 0, 90, 7) + arcpts(1.38, 2.35, .6, 90, 180, 7) + [(.78, 0)]
    for i in range(len(A) - 1):
        a, b, a2, b2 = A[i], A[i + 1], B[i], B[i + 1]
        k.quad((a2[0], -.36, a2[1]), (a[0], -.36, a[1]), (b[0], -.36, b[1]), (b2[0], -.36, b2[1]), 'c:white')
    k.rings([[(p[0], 0, p[1]) for p in A], [(p[0], -.36, p[1]) for p in A]], 'c:white', closed=False)
    k.rings([[(p[0], -.36, p[1]) for p in B], [(p[0], .16, p[1]) for p in B]], 'c:ivory', closed=False)
    k.tube([(p[0] + (.03 if p[0] < c else -.03), -.375, p[1] + (.03 if p[1] > 2 else 0)) for p in B], .022, 'l:cyan', 4)
    for a, b in ((.12, .8), (W - .8, W - .12)):
        k.solid(a, -.36, 0, b, 0, 3)
        k.box(a - .02, -.4, 0, b + .02, -.0, .2, 'c:blue', 'flrt', .02)
    for x0, x1 in ((0, .12), (W - .12, W)):
        k.quad((x0, 0, 0), (x1, 0, 0), (x1, 0, 2.95), (x0, 0, 2.95), 'c:sky')
    showbox(.78, W - .78, .015, 2.95, 2.4, 'sh:phone', 'sh:gwhite', 'sh:gwhite', y0=.16, led_='l:white')
    autodoor('phone_shop', '满格通讯', c, 1.8, 2.3, .22, 'c:white', 'c:sky', 'c:sky', matt=None)
    mat_(c, 1.6, .8, -.85, 'c:blue')
    k.quad((c - .96, .22, 2.47), (c + .96, .22, 2.47), (c + .96, .22, 2.95), (c - .96, .22, 2.95), 'glass')
    for a, b in ((.8, c - 1.0), (c + 1.0, W - .8)):
        glazing(a, b, .04, 2.95, .1, 2, 'c:white', .045)
        m = (a + b) / 2
        # 白色展台，一排手机
        k.box(m - 1.15, .5, .02, m + 1.15, 1.05, .86, 'sh:gwhite', 'flrt', .03)
        k.box(m - 1.2, .45, .86, m + 1.2, 1.1, .92, 'sh:gsky', 'fblrt', .015)
        for i in range(6):
            screen(m - .95 + i * .38, .72, .92, i, .14)
        k.box(m - 1.1, 1.5, .02, m + 1.1, 1.56, 2.0, 'sh:gsky', 'flrt', .02)
        for i in range(3):
            k.box(m - .82 + i * .62, 1.47, .8, m - .4 + i * .62, 1.5, 1.62, {'f': f'sh:screen{(i + 1) % 4}', '*': 'sh:gdark'}, 'flrtd')
    signbox('phone_main', c, 3.18, 6.9, .1, -.36, 'c:white', .02)
    # 楼上：左边方框窗，右边五根信号格
    wl = W * .6
    zt = H1 + nf * HU
    with k.at():
        upper(wl, H1, nf, 'grid', 'pl:white', 'c:white', 'c:white', 3, 1.25, 1.5, .85, ('office', 'sheer', 'blinds'), .3, accent='c:sky', bands=False, pip=False)
    with k.at(wl, 0, 0):
        w = W - wl
        wall(0, w, H1, zt + .75, 'c:blue', cutz=(H1 + .8, zt))
        band(0, w + .02, zt - .08, .2, .16, 'c:white', .02)
        for i in range(5):
            x, h = .42 + i * .66, .9 + i * 1.45
            k.box(x, -.34, 5.25, x + .46, 0, 5.25 + h, 'c:white', 'flrtd', .05)
            k.box(x + .09, -.355, 5.34, x + .37, -.34, 5.25 + h - .09, 'l:white', 'flrtd')
            k.farcard((x, -.4, 5.25), (x + .46, -.4, 5.25), (x + .46, -.4, 5.25 + h), (x, -.4, 5.25 + h), 'l:white')
    # 伸出来的大手机
    with k.at(.42, 0, 4.95):
        for sg in (-1, 1):
            with k.at(sg * .11, -.95, 0, 90 * sg), k.one():
                k.plate(rrect(-.62, 0, .62, 2.5, .16, 4), -.012, .11, 'c:navy', 'c:navy')
                k.plate(rrect(-.55, .09, .55, 2.41, .1, 3), -.024, -.012, 'sh:screen1', 'c:navy')
        for z in (.5, 1.9):
            k.box(-.04, -.4, z, .04, 0, z + .08, 'c:steel', 'lrtd')
    plate2('b_wifi', W - .42, 4.2, .66, col='c:sky')
    nobori('fl_phone', 1.1, -.75, 8)
    k.lamp(c, -1.2, 2.5, '#D6F0FF', 7, 'street')
    k.lamp(W - 1.6, -1.4, 7.5, '#BFE6FF', 7, 'neon')
    spot('phone_shop_shop', 'shop', '满格通讯', c, -1.3)
    stand(2.4, -1.3, (.2, -1), 'phone', 'student')
    return zt


def conbini_side(W, main=None, door=False, wide=True, doorx=None, mags=True, kind=0):
    """便利店的一段门面：绿白灯箱檐口、整面玻璃、杂志架。"""
    a, b, hz = .22, W - .22, 2.78
    k.quad((0, 0, hz), (0, .16, hz), (W, .16, hz), (W, 0, hz), 'c:white')
    for q in (0, W - .22):
        k.quad((q, 0, 0), (q + .22, 0, 0), (q + .22, 0, hz), (q, 0, hz), 'c:white')
        k.box(q, -.03, 0, q + .22, 0, .26, 'c:green', 'flrt', .01)
    k.quad((a, 0, 0), (a, .16, 0), (a, .16, hz), (a, 0, hz), 'c:white')
    k.quad((b, .16, 0), (b, 0, 0), (b, 0, hz), (b, .16, hz), 'c:white')
    wall(0, W, hz, H1, 'c:white')
    showbox(a, b, .015, hz, 2.2, 'sh:conbini', 'd:floortile', 'sh:gwhite', y0=.0, led_='l:white')
    k.box(a + .15, 1.1, hz - .05, b - .15, 1.2, hz, 'l:white', 'fbd')
    c = doorx or W / 2
    seg = [(a, c - 1.1), (c + 1.1, b)] if door else [(a, b)]
    if door:
        autodoor('conbini', '缓存便利店', c, 1.9, 2.3, .16, 'c:white', 'c:green', 'c:green')
        k.quad((c - 1.02, .16, 2.47), (c + 1.02, .16, 2.47), (c + 1.02, .16, hz), (c - 1.02, .16, hz), 'glass')
        for q in (c - 1.06, c + 1.06):
            k.box(q - .05, .03, 0, q + .05, .3, hz, 'c:white', 'flr')
    for x0, x1 in seg:
        kick(x0, x1, .3, 'c:green', .04, 'c:white')
        glazing(x0, x1, .36, hz, .06, max(2, round((x1 - x0) / 1.55)), 'c:white', .045)
        # 玻璃上的三色贴条
        for z, t in ((.98, 'c:green'), (1.05, 'c:white'), (1.09, 'c:sky')):
            k.quad((x0 + .05, .1, z), (x1 - .05, .1, z), (x1 - .05, .1, z + (.06 if t != 'c:white' else .03)), (x0 + .05, .1, z + (.06 if t != 'c:white' else .03)), t)
        if mags:                                          # 杂志架
            n = max(1, round((x1 - x0) / 1.7))
            for i in range(n):
                p, q = lerp(x0 + .12, x1 - .12, i / n) + .05, lerp(x0 + .12, x1 - .12, (i + 1) / n) - .05
                for j in range(2):
                    y, z = .32 + j * .16, .42 + j * .3
                    k.quad((p, y, z), (q, y, z), (q, y + .1, z + .4), (p, y + .1, z + .4), 'sh:mags')
                k.box(p, .5, .3, q, .56, 1.3, 'sh:gwhite', 'flrt')
                k.box(p, .3, .36, q, .52, .42, 'sh:gsilver', 'flrt')
    # 檐口灯箱
    k.box(-.03, -.5, 2.95, W + .03, 0, 3.98, {'f': 's:conbini_band', '*': 'c:white', 'e': 'c:white'}, 'ftd', .0)
    k.farcard((0, -.55, 2.95), (W, -.55, 2.95), (W, -.55, 3.98), (0, -.55, 3.98), 's:conbini_band')
    spots(.2, W - .2, 2.952, max(3, int(W / 1.6)), -.26, 'c:gray1')
    if main:
        w = 5.4 if wide else 4.6
        h = w / k.asp('s:conbini_main')
        z = 2.95 + (1.03 - h) / 2
        k.quad((W / 2 - w / 2, -.512, z), (W / 2 + w / 2, -.512, z), (W / 2 + w / 2, -.512, z + h), (W / 2 - w / 2, -.512, z + h), 's:conbini_main')
        farsign(W / 2 - w / 2, z, W / 2 + w / 2, z + h, 's:conbini_main', -.6)
    k.lamp(W / 2, -1.2, 2.6, '#EAFBF2', 8, 'street')


def boutique_bay(W, i, n, door=False):
    """弧面上的一段：玻璃橱窗、人台、珊瑚色圆顶篷。"""
    hz = 2.85
    c = W / 2
    k.quad((0, 0, hz), (0, .2, hz), (W, .2, hz), (W, 0, hz), 'c:cream')
    wall(0, W, hz, H1, 'pl:ivory')
    for q in (0, W - .13):
        k.quad((q, 0, 0), (q + .13, 0, 0), (q + .13, 0, hz), (q, 0, hz), 'c:ivory')
    k.box(-.02, -.06, 0, .15, 0, hz, 'c:ivory', 'flr', .02)
    k.box(W - .15, -.06, 0, W + .02, 0, hz, 'c:ivory', 'flr', .02)
    for q in (.13, W - .13):
        k.quad(*(((q, 0, 0), (q, .2, 0), (q, .2, hz), (q, 0, hz)) if q < c else ((q, .2, 0), (q, 0, 0), (q, 0, hz), (q, .2, hz))), 'c:ivory')
    part = ((i % 3) / 3, 0, (i % 3 + 1) / 3, 1)
    d = 1.5
    x0, x1 = .13, W - .13
    s = -.17                                              # 里面随弧收窄
    k.quad((x0, 0, .015), (x1, 0, .015), (x1 + s, d, .015), (x0 - s, d, .015), 'd:floorwood')
    k.quad((x0 - s, d, hz), (x1 + s, d, hz), (x1, 0, hz), (x0, 0, hz), 'sh:gceil')
    k.quad((x0, 0, 0), (x0 - s, d, 0), (x0 - s, d, hz), (x0, 0, hz), 'sh:gcream')
    k.quad((x1 + s, d, 0), (x1, 0, 0), (x1, 0, hz), (x1 + s, d, hz), 'sh:gcream')
    k.quad((x0 - s, d, 0), (x1 + s, d, 0), (x1 + s, d, hz), (x0 - s, d, hz), 'sh:bout', part)
    k.box(x0 + .2, .16, hz - .05, x1 - .2, .24, hz, 'l:warm', 'fbd')
    if door:
        autodoor('boutique', '换季 WARDROBE', c, 1.6, 2.32, .14, 'c:ivory', 'c:brass', 'c:coral', matt=None)
        mat_(c, 1.4, .8, -.6, 'c:coral')
        k.quad((c - .86, .14, 2.49), (c + .86, .14, 2.49), (c + .86, .14, hz), (c - .86, .14, hz), 'glass')
        flowerpot(.02, -.42, 0, .72, 'c:ivory', 'fl_pink')
        flowerpot(W - .02, -.42, 0, .72, 'c:ivory', 'fl_white')
    else:
        kick(x0, x1, .34, 'c:ivory', .03, 'c:coral')
        glazing(x0, x1, .4, hz, .05, 1, 'c:ivory', .05)
        k.box(x0 + .05, .22, .3, x1 - .05, 1.1, .46, 'sh:gcream', 'flrt', .015)
        sets = [('sh:gcoral', 'sh:gwhite', 'sh:gwood'), ('sh:gwhite', 'sh:gsky', None), ('sh:gyellow', 'sh:gcream', None), ('sh:gsky', 'sh:gwhite', 'sh:gcream'), ('sh:gpink', 'sh:gcoral', None), ('sh:gmint', 'sh:gwhite', 'sh:gwood'), ('sh:gcream', 'sh:gred', None)]
        a, b, h = sets[i % 7]
        mannequin(c - .42, .55, .46, a, b, 1.62, -12, 1, h)
        a, b, h = sets[(i + 3) % 7]
        mannequin(c + .42, .75, .46, a, b, 1.56, 14, -1, h)
    # 圆顶篷：四分之一球面，条纹
    r, zc = (W - .24) / 2, 2.72
    m, nn = 5, 10
    rows = []
    for u in range(m + 1):
        a = pi / 2 * u / m
        rows.append([(c - r * cos(pi * v / nn) * cos(a), -.92 * sin(pi * v / nn) * cos(a), zc + .72 * sin(a)) for v in range(nn + 1)])
    k.rings(rows, 'c:coral', closed=False, colour=lambda u, v: 'c:coral' if v % 2 == 0 else 'c:cream')
    low = [[(p[0], p[1], p[2] - .2) for p in rows[0]], rows[0]]
    k.rings(low, 'c:coral', closed=False, colour=lambda u, v: 'c:cream' if v % 2 == 0 else 'c:coral', gfun=lambda u: .35 * (1 - u))
    k.rings([[(p[0], p[1] + .015, p[2]) for p in q[::-1]] for q in [low[0]] + rows], 'c:cream', closed=False)
    k.lamp(c, -.9, 2.3, '#FFE1C9', 4.5, 'street')


def pixel_wall(W, z0, z1, rng, door=None):
    """电玩城楼上的墙：深紫底、像素块、横竖霓虹。"""
    nx, nz = int(W / .62), int((z1 - z0) / .62)
    for i in range(nx):
        for j in range(nz):
            q = rng.random()
            if q > .1:
                continue
            x, z = W * (i + .5) / nx, lerp(z0, z1, (j + .5) / nz)
            s = .2
            k.box(x - s, -.1 - q, z - s, x + s, 0, z + s, rng.choice(['c:magenta', 'c:cyan', 'c:violet', 'c:plum', 'c:magenta', 'c:cyan']), 'flrtd', .02)


def pixels3(bits, x, z, s, y, cols, d=.12):
    """立体像素画：每格一个小方块。bits 是行列表，'.' 为空。"""
    n = len(bits)
    for r, row in enumerate(bits):
        c = 0
        while c < len(row):
            if row[c] == '.':
                c += 1
                continue
            e = c
            while e < len(row) and row[e] == row[c]:
                e += 1
            k.box(x + c * s, y - d, z + (n - 1 - r) * s, x + e * s, y, z + (n - r) * s, cols[row[c]], 'flrtd')
            c = e


GHOST = ['..aaaa..', '.aaaaaa.', 'awwaawwa', 'awbaawba', 'aaaaaaaa', 'aaaaaaaa', 'aaaaaaaa', 'a.aa.aa.']
INVADER = ['..a.....a..', '...a...a...', '..aaaaaaa..', '.aa.aaa.aa.', 'aaaaaaaaaaa', 'a.aaaaaaa.a', 'a.a.....a.a', '...aa.aa...']
HEART = ['.aa.aa.', 'aaaaaaa', 'aaaaaaa', '.aaaaa.', '..aaa..', '...a...']


def arcade_front(W, nf):
    """像素乐园，斜角主立面。"""
    c = W / 2 - .7
    hz = 3.05
    nt = 'pl:navy'
    a, b = .5, W - 3.9
    zt = H1 + nf * HU
    # 台阶状像素门洞
    wall(0, W, 0, zt + .75, nt, [(a, .0, b - a, hz, .3)], 'c:plum', cutz=(H1, 6.2, 9.4), cutx=(c,))
    showbox(a, b, .015, hz, 3.0, 'sh:arcade', 'd:checker', 'sh:gnight', 'sh:gnight', y0=.3, led_='l:magenta')
    k.box(a + .4, 1.6, hz - .06, b - .4, 1.7, hz, 'l:cyan', 'fbd')
    autodoor('arcade', '像素乐园 PIXEL LAND', c, 2.0, 2.32, .34, 'c:charcoal', 'c:cyan', 'c:magenta', matt=None)
    mat_(c, 2.0, 1.0, -.7, 'c:plum')
    k.quad((c - 1.06, .34, 2.49), (c + 1.06, .34, 2.49), (c + 1.06, .34, hz), (c - 1.06, .34, hz), 'glass')
    for p, q in ((a, c - 1.12), (c + 1.12, b)):
        kick(p, q, .3, 'c:plum', .28, 'c:magenta')
        glazing(p, q, .36, hz, .3, 2, 'c:charcoal', .05)
        for x in (p, q):
            k.box(x - .05, .24, 0, x + .05, .4, hz, 'c:charcoal', 'flr')
    # 像素门框：一级一级往上收
    for s, (w, h0, h1, t) in enumerate(((2.25, 0, 2.45, 'c:magenta'), (1.95, 2.45, 2.8, 'c:magenta'), (1.6, 2.8, 3.15, 'c:magenta'))):
        for sg in (-1, 1):
            x0, x1 = sorted((c + sg * w, c + sg * (w - .34)))
            k.box(x0, -.42, h0, x1, .1, h1, t, 'flrtd', .02)
            x0, x1 = sorted((c + sg * (w - .36), c + sg * (w - .46)))
            k.box(x0, -.36, h0 + .02, x1, -.0, h1, 'l:cyan', 'flrtd')
    k.box(c - 1.28, -.42, 3.15, c + 1.28, .1, 3.45, 'c:magenta', 'flrtd', .02)
    k.box(c - 1.2, -.36, 3.05, c + 1.2, 0, 3.14, 'l:cyan', 'flrtd')
    # 主招牌
    r = signbox('px_main', c, 3.75, 9.0, .34, 0, 'c:charcoal', .07, neon='l:magenta')
    neonrect(r[0] - .16, r[2] - .16, r[1] + .16, r[3] + .16, -.2, 'l:cyan')
    signbox('px_cn', c, 6.35, 4.2, .22, 0, 'c:charcoal', .05, neon='l:cyan')
    s = .2
    pixels3(INVADER, c - 5.4, 6.55, s, 0, {'a': 'l:cyan'}, .26)
    pixels3(GHOST, c + 3.1, 6.6, s, 0, {'a': 'l:magenta', 'w': 'l:white', 'b': 'l:blue'}, .26)
    pixels3(HEART, c - 6.0, 9.3, .17, 0, {'a': 'l:pink'}, .22)
    pixels3(INVADER, c + 4.6, 9.4, .17, 0, {'a': 'l:yellow'}, .22)
    pixels3(INVADER, c - 1.3, 9.0, .24, 0, {'a': 'l:green'}, .26)
    # 竖向霓虹和墙上的方块
    for x in (.18, W - .18):
        k.box(x - .1, -.2, 0, x + .1, 0, zt + .3, 'c:plum', 'flr', .02)
        k.box(x - .03, -.23, .3, x + .03, -.2, zt + .1, 'l:magenta', 'flrt')
    for z in (6.12, 8.7, 11.5):
        if z < zt + .4:
            k.box(.3, -.09, z, W - .3, -.03, z + .05, 'l:blue' if z != 8.7 else 'l:violet', 'ftd')
    for x, z, w, h in ((.9, 9.4 + 1.6, 1.4, .9), (W - 3.4, 9.4 + 1.6, 1.4, .9)):
        if z + h < zt:
            neonrect(x, z, x + w, z + h, -.05, 'l:cyan')
    band(-.02, W + .02, zt - .06, .22, .26, 'c:magenta', .03)
    k.box(.0, -.3, zt - .1, W, -.24, zt - .05, 'l:cyan', 'fd')
    # 右侧三分之一：扭蛋机角
    g0, g1 = W - 3.72, W - .36
    k.box(g0, -.03, 0, g1, 0, 2.72, 'c:yellow', 'flrt', .01)
    for i in range(5):
        x = lerp(g0, g1, (i + .5) / 5)
        with k.at(x, -.03, 2.05, rx=90):
            k.lathe(0, 0, [(.26, 0), (.26, .06)], ['c:coral', 'c:sky', 'c:white', 'c:mint', 'c:violet'][i], 12, 't')
        with k.at(x, -.09, 2.05):
            k.box(-.26, -.012, -.03, .26, 0, .03, 'c:charcoal', 'flrtd')
            k.ball(0, 0, 0, .06, 'c:white', 8, 4)
    canopy(g0 - .05, g1 + .05, 2.74, 1.15, 'c:coral', lights=4)
    signbox('gacha_main', (g0 + g1) / 2, 2.9, 3.3, .12, -.75, 'c:white', neon='l:yellow')
    for i, x in enumerate((g0 + .56, (g0 + g1) / 2, g1 - .56)):
        prop('gacha', x, -.3)
    k.lamp((g0 + g1) / 2, -.8, 2.5, '#FFF1C2', 6, 'street')
    # 左侧抓娃娃机
    for i in range(3):
        prop('claw_machine', 1.1 + i * 1.12, -.62)
    k.lamp(c, -1.4, 3.0, '#FF6BD0', 9, 'neon')
    k.lamp(c - 4, -1.6, 5.4, '#5FE8FF', 9, 'neon')
    k.lamp(c + 4, -1.6, 5.4, '#FF6BD0', 9, 'neon')
    k.lamp(c, -1.8, 9.5, '#7CFFB4', 8, 'neon')
    spot('arcade_shop', 'shop', '像素乐园', c, -1.4)
    spot('gacha_corner', 'talk', '扭蛋机角', (g0 + g1) / 2, -1.5, face=(0, 1))
    stand((g0 + g1) / 2 - .8, -1.35, (0, 1), 'stand', 'child')
    stand((g0 + g1) / 2 + .5, -1.45, (0, 1), 'stand', 'student')
    stand(2.2, -2.0, (0, 1), 'stand', 'student')
    aboard('ab_px', c + 2.7, -1.5, 14, .6, t='c:charcoal')
    return zt


def arcade_side(W, nf, kind='W'):
    """像素乐园的两个侧立面：抓机橱窗、海报、霓虹格。"""
    hz = 3.0
    zt = H1 + nf * HU
    n = 3
    hs = []
    for i in range(n):
        x = .6 + (W - 1.2) * i / n
        hs.append((x + .12, .42, (W - 1.2) / n - .24, hz - .42, .22))
    wall(0, W, 0, zt + .75, 'pl:navy', hs, 'c:plum', cutz=(H1, 6.4))
    k.box(0, -.05, 0, W, 0, .3, 'c:plum', 'flrt', .015)
    for i, (x, z, w, h, _) in enumerate(hs):
        showbox(x - .08, x + w + .08, z - .05, hz, 1.1, 'sh:arcade', 'sh:gnight', 'sh:gviolet', 'sh:gnight', y0=.22, led_=('l:magenta', 'l:cyan')[i % 2])
        glazing(x, x + w, z, hz, .16, 1, 'c:charcoal', .05)
        m = int(w / .8)
        for j in range(m):
            plush(x + w * (j + .5) / m, .62, z, .6 + .1 * (j % 2), ['sh:gpink', 'sh:gyellow', 'sh:gsky', 'sh:gwhite', 'sh:gmint', 'sh:gorange'][(i * 2 + j) % 6])
        neonrect(x - .06, z - .06, x + w + .06, hz + .06, -.03, ('l:cyan', 'l:magenta')[i % 2])
        k.lamp(x + w / 2, -.9, 2.2, ('#5FE8FF', '#FF6BD0')[i % 2], 5, 'neon')
    band(-.02, W + .02, H1 - .1, .2, .2, 'c:magenta', .02)
    k.box(.05, -.24, H1 - .14, W - .05, -.2, H1 - .1, 'l:cyan', 'fd')
    for j in range(nf):
        z = H1 + j * HU + .9
        for i in range(4):
            x = .7 + (W - 1.4) * (i + .5) / 4
            if (i + j) % 2 == 0:
                neonrect(x - .75, z, x + .75, z + 1.4, -.05, ('l:cyan', 'l:magenta', 'l:violet')[(i + j) % 3])
                pixels3((INVADER, HEART, GHOST)[(i + j) // 2 % 3], x - .5, z + .28, .09, 0, {'a': ('l:cyan', 'l:pink', 'l:yellow')[(i * 2 + j) % 3], 'w': 'l:white', 'b': 'l:blue'}, .1)
            else:
                k.box(x - .75, -.12, z, x + .75, 0, z + 1.4, ('c:plum', 'c:violet')[j % 2], 'flrtd', .03)
                pane(x - .62, z + .12, x + .62, z + 1.28, -.13, 'ktv')
                ring4(x - .68, z + .06, x + .68, z + 1.34, .06, -.17, -.13, 'c:charcoal', outer=.05)
    band(-.02, W + .02, zt - .06, .22, .26, 'c:magenta', .03)
    k.box(.0, -.3, zt - .1, W, -.24, zt - .05, 'l:cyan', 'fd')
    downpipe(W - .3 if kind == 'W' else .3, H1, zt, 'c:plum')
    if kind == 'S':                                       # 巷口上方的竖招，从站前口就能看见
        vsign('px_v', W - .4, 4.7, 6.6, .32, .3, 'c:plum', 'l:magenta', .07)
        k.lamp(W - .4, -1.4, 7.6, '#FF6BD0', 8, 'neon')
    return zt


# ---------------------------------------------------------------- 其余门面
def drug(W, nf, main=True, ns=3):
    """药妆店：青绿加白，开放货架。"""
    shell(W, 2.8, 'c:white', 'c:teal', .35, 'c:gray2', band_t='c:teal')
    showbox(.35, W - .35, .015, 2.8, 2.0, 'sh:drug', 'd:floortile', 'sh:gwhite', led_='l:white')
    c = W / 2
    k.box(.35, -.0, 2.55, W - .35, .16, 2.8, 'c:white', 'fd')
    # 门口的促销货架
    for x0, x1 in ((.6, c - 1.2), (c + 1.2, W - .6)):
        lv = tiers(x0, x1, -.8, 0, 3, .3, .32, 'c:white')
        for j, (y, z) in enumerate(lv):
            (bottles if j % 2 == 0 else boxes)(x0 + .08, x1 - .08, y, z, ['c:teal', 'c:sakura', 'c:white', 'c:yellow', 'c:sky', 'c:coral'])
            k.quad((x0 + .03, y - .155, z - .1), (x1 - .03, y - .155, z - .1), (x1 - .03, y - .155, z - .02), (x0 + .03, y - .155, z - .02), 'd:pricetags')
        k.box(x0 + .1, .5, .02, x1 - .1, .95, 1.5, 'sh:gteal', 'flrt', .02)
        for z in (.45, .85, 1.25):
            boxes(x0 + .15, x1 - .15, .42, z, ['sh:gteal', 'sh:gpink', 'sh:gwhite', 'sh:gyellow'], .12, .24)
            k.box(x0 + .1, .32, z - .03, x1 - .1, .5, z, 'sh:gwhite', 'flrt')
    threshold(c - 1.1, c + 1.1, -.02, .14)
    mat_(c, 1.7, .8, -.5, 'c:teal')
    signbox('drug_main', c, 2.95, min(W - 1.6, 6.6), .2, 0, 'c:white', neon='l:green' if main else None)
    canopy(.1, W - .1, 2.8, .7, 'c:teal', .1)
    plate2('b_cross', W - .4, 4.9, .74, col='c:teal')
    k.lamp(c, -1., 2.6, '#E6FFF7', 7, 'street')
    return dict(cx=c)


def optician(W, nf):
    dc = shopfront(W, 'opt_main', 'sh:opt', 'c:white', 'c:navy', 'c:navy', 'c:navy', 5.2, door='l', dt='c:navy', kickt='st:tile', side='sh:gmint', plinth='c:navy', can='c:navy', ad=.6,
                   goods=lambda a, b, lv: [glasses3(lerp(a + .2, b - .2, i / 7), lv[0][0], lv[0][1], i) for i in range(8)])
    zt = upper(W, H1, nf, 'ribbon', 'pl:white', 'c:white', 'c:navy', 4, 0, 1.45, .95, ('office', 'sheer', 'blinds', 'mint'), .5, accent='c:navy')
    # 大眼镜
    with k.at(W / 2, -.42, 5.6):
        for s in (-1, 1):
            k.tube([(s * .82 + .62 * cos(a), 0, .5 * sin(a)) for a in [tau * i / 18 for i in range(18)]], .085, 'c:navy', 6, closed=True)
            k.plate([(s * .82 + .56 * cos(tau * i / 18), .44 * sin(tau * i / 18)) for i in range(18)], -.02, .02, 'l:ice', 'c:navy')
            k.tube([(s * 1.42, 0, .16), (s * 1.66, .02, .2), (s * 1.7, .42, .16)], .06, 'c:navy', 6)
            k.rod((s * .82, .42, 0), (s * .82, .02, 0), .03, 'c:steel', 5)
        k.tube([(-.24, 0, .12), (0, -.03, .2), (.24, 0, .12)], .06, 'c:navy', 6)
    k.lamp(W / 2, -1.2, 5.4, '#D8F2FF', 6, 'neon')
    vsign('v_opt', W - .4, 3.0, 3.1, .16, .18, 'c:navy', 'l:ice')
    stand(W * .7, -1.2, (0, 1), 'stand', 'elder')
    return zt


def glasses3(x, y, z, i):
    t = ['sh:gdark', 'sh:gred', 'sh:gteal', 'sh:gwood', 'sh:gblue', 'sh:gorange'][i % 6]
    k.lathe(x, y, [(.07, z), (.03, z + .03), (.025, z + .16 + .1 * (i % 2)), (.055, z + .2 + .1 * (i % 2))], 'sh:gwhite', 7, 't')
    h = z + .27 + .1 * (i % 2)
    for s in (-1, 1):
        k.tube([(x + s * .055 + .045 * cos(a), y - .05, h + .038 * sin(a)) for a in [tau * j / 8 for j in range(8)]], .008, t, 3, closed=True)
        k.rod((x + s * .1, y - .05, h + .01), (x + s * .1, y + .1, h + .01), .006, t, 3)


def sushi(W, nf):
    wd = 'st:woodlight'
    shell(W, 2.75, 'st:wooddark', 'st:wooddark', .4, 'c:gray3', .45, band_t='c:darkwood')
    showbox(.4, W - .4, .015, 2.75, 1.8, 'sh:sushi', 'd:floorwood', 'sh:gwood', 'sh:gwood')
    dx = W * .66
    kick(.4, dx - .75, .62, 'st:stone', .03, 'c:darkwood')
    lattice(.42, dx - .78, .7, 2.72, .02, 'c:brown')
    k.quad((.4, .09, .68), (dx - .75, .09, .68), (dx - .75, .09, 2.75), (.4, .09, 2.75), 'glass')
    # 木格推拉门（关着一扇）
    for x0, x1, y in ((dx - .7, dx + .06, .1), (dx - .02, dx + .7, .15)):
        ring4(x0, .02, x1, 2.2, .06, y - .03, y + .02, 'c:brown')
        for j in range(1, 6):
            x = lerp(x0, x1, j / 6)
            k.box(x - .012, y - .02, .5, x + .012, y + .01, 2.15, 'c:brown', 'flr')
        k.box(x0 + .05, y - .02, .06, x1 - .05, y + .01, .5, wd, 'ft')
        k.quad((x0 + .05, y + .012, .5), (x1 - .05, y + .012, .5), (x1 - .05, y + .012, 2.15), (x0 + .05, y + .012, 2.15), 'c:ivory')
    k.rod((dx + .0, .06, 1.0), (dx + .0, .06, 1.2), .014, 'c:brass', 5, '01')
    k.box(dx - .75, -.0, 2.2, dx + .75, .18, 2.3, 'c:brown', 'fd')
    k.quad((dx - .7, .1, 2.3), (dx + .7, .1, 2.3), (dx + .7, .1, 2.75), (dx - .7, .1, 2.75), 'c:ivory')
    threshold(dx - .75, dx + .75, -.02, .2, 'c:gray3')
    # 右侧菜单木格
    k.quad((dx + .75, .08, .0), (W - .4, .08, 0), (W - .4, .08, 2.75), (dx + .75, .08, 2.75), wd)
    for q in (dx - .75, dx + .75):
        k.box(q - .06, -.03, 0, q + .06, .12, 2.75, 'c:brown', 'flr', .01)
    noren('n_sushi', dx - .72, dx + .72, 2.18, -.14, 3)
    eave(.0, W, 3.02, .82, .3)
    r = signbox('sushi_main', W * .5, 3.12, 5.0, .14, 0, 'c:darkwood', .05)
    for x in (r[0] + .5, W / 2, r[1] - .5):
        gooseneck(x, r[3] + .05, .5, 'c:charcoal', 'c:charcoal')
    for x in (.7, dx - 1.0):
        lantern(x, -.52, 2.18, .17, 'l:white', 'c:charcoal', .25, True)
    # 冰柜里的鱼
    k.box(.7, -.72, 0, 2.7, -.12, .78, 'c:ivory', 'flrt', .03)
    k.box(.66, -.76, .78, 2.74, -.08, .86, 'c:steel', 'flrt', .01)
    k.quad((.76, -.7, .865), (2.64, -.7, .865), (2.64, -.14, .865), (.76, -.14, .865), 'c:ivory')
    for i in range(6):
        x = .98 + i * .29
        k.ball(x, -.42, .9, .1, ['c:coral', 'c:silver', 'c:red'][i % 3], 7, 4, .45, sy=2.2)
        k.box(x - .09, -.2, .87, x + .09, -.14, .95, ['c:coral', 'c:silver', 'c:red'][i % 3], 'flrt')
    k.solid(.66, -.76, 0, 2.74, 0, .9)
    flowerpot(W - .62, -.38, 0, .7, 'c:charcoal')
    plate2('b_sushi', W - .3, 5.05, .58)
    zt = upper(W, H1, nf, 'wood', 'pl:cream', 'c:brown', 'c:darkwood', 3, 1.45, 1.35, 1.0, ('cream', 'sheer', 'tall_wood'), .5, accent='c:brown', acs=0)
    stand(1.7, -1.35, (0, 1), 'stand', 'adult')
    stand(dx, -1.0, (0, -1), 'work', 'staff')
    return zt


def crepe(W, nf):
    """一楼可丽饼窗口，旁边楼梯口上二楼漫画咖啡。"""
    shell(W, 2.75, 'pl:pink', 'c:white', .35, 'c:sakura', band_t='c:white')
    m = W * .56
    showbox(.35, m, .015, 2.75, 1.5, 'sh:cafe', 'd:checker', 'sh:gpink')
    kick(.35, m, .92, 'st:tile', .02, 'c:sakura')
    k.box(.3, -.36, .98, m + .05, .06, 1.04, 'c:white', 'fblrtd', .015)
    ring4(.35, 1.04, m, 2.75, .06, .02, .1, 'c:sakura')
    for i in range(4):                                    # 台面上的样品可丽饼
        x = .85 + i * .5
        k.lathe(x, -.16, [(.02, 1.04), (.09, 1.3)], ['c:peach', 'c:sand', 'c:cream', 'c:peach'][i], 8)
        k.ball(x, -.16, 1.32, .09, 'c:white', 7, 3, .8)
        k.ball(x - .03, -.2, 1.38, .035, 'c:red', 5, 3)
        k.ball(x + .045, -.17, 1.38, .032, ['c:red', 'c:yellow', 'c:brown', 'c:blue'][i], 5, 3)
    k.box(m - 1.3, .1, 1.04, m - .5, .5, 1.12, 'sh:gdark', 'fblrt', .02)
    # 楼梯口
    s0, s1 = m + .28, W - .5
    k.box(m, 0, 0, s0, .12, 2.75, 'c:white', 'flr')
    k.box(s1, 0, 0, W - .35, .12, 2.75, 'c:white', 'flr')
    for i in range(9):
        k.box(s0, .2 + i * .28, i * .165, s1, .2 + (i + 1) * .28, (i + 1) * .165, {'f': 'c:gray1', '*': 'c:gray2'}, 'ft')
    k.quad((s0, 0, 0), (s1, 0, 0), (s1, .2, 0), (s0, .2, 0), 'd:floortile')
    k.quad((s0, .0, 0), (s0, 2.8, 0), (s0, 2.8, 3.8), (s0, 0, 2.75), 'c:peach')
    k.quad((s1, 2.8, 0), (s1, .0, 0), (s1, 0, 2.75), (s1, 2.8, 3.8), 'c:peach')
    k.quad((s0, 2.8, 3.8), (s1, 2.8, 3.8), (s1, 0, 2.75), (s0, 0, 2.75), 'sh:gceil')
    k.quad((s0, 2.72, 0), (s1, 2.72, 0), (s1, 2.72, 3.8), (s0, 2.72, 3.8), 'sh:gyellow')
    k.rod((s1 - .06, .2, .95), (s1 - .06, 2.6, 2.4), .025, 'c:wood', 5, '01')
    k.box(s0, -.0, 2.3, s1, .1, 2.75, 'c:brown', 'fd')
    awning(.25, m + .1, 2.9, .82, .36, 'c:sakura', 'c:white')
    signbox('crepe_main', (.35 + m) / 2, 3.05, 4.2, .16, 0, 'c:white', pill=True)
    signbox('manga_main', W * .5, 4.02, 5.0, .16, 0, 'c:brown', .05)
    vsign('v_manga', W - .5, 3.05, 3.2, .16, .18, 'c:brown')
    aboard('ab_manga', s1 + .1, -1.05, -10, .56)
    zt = upper(W, H1, nf, 'sash', 'pl:peach', 'c:white', 'c:brown', 3, 2.0, 1.5, 1.35, ('cafe', 'books', 'cafe', 'kitty'), .5, bandd=.12, acs=.2)
    plate2('b_crepe', .32, 3.4, .56)
    spot('crepe_stall', 'stall', '可丽饼窗口', 2.4, -.95, face=(0, -1))
    stand(2.4, -1.5, (0, 1), 'queue', 'student')
    stand(2.5, -2.3, (0, 1), 'queue', 'student')
    k.lamp((s0 + s1) / 2, .6, 2.4, '#FFE2B0', 4, 'street')
    return zt


def steam(x, y, z, s=1., t='c:white'):
    """立体的热气。"""
    for i in (-1, 0, 1):
        pts = [(x + i * .28 * s + .07 * s * sin(q * 2.2 + i), y, z + q * .22 * s) for q in range(6)]
        k.tube(pts, .035 * s, t, 5, cap=True)


def gyudon(W, nf):
    shell(W, 2.72, 'c:orange', 'c:brick', .4, 'c:darkwood', band_t='c:darkwood')
    showbox(.4, W - .4, .015, 2.72, 1.9, 'sh:gyu', 'd:floorwood', 'sh:gorange')
    d0 = W - 1.9
    kick(.4, d0, .8, 'st:wooddark', .02, 'c:brown')
    glazing(.4, d0, .86, 2.7, .05, 3, 'c:darkwood')
    swing(d0 + .78, 1.1, 2.2, .1, 'c:darkwood', True, -1)
    noren('n_gyu', d0 + .2, d0 + 1.36, 2.32, -.1, 3)
    for i in range(4):                                    # 吧台高凳
        x = .9 + i * .85
        k.lathe(x, .75, [(.16, .02), (.03, .06), (.03, .62)], 'sh:gsilver', 7)
        k.cyl(x, .75, .62, .7, .17, 'sh:gred', 9)
    signbox('menu_gyu', d0 * .42, .06, 2.2, .06, 0, 'c:darkwood', .03)
    r = signbox('gyu_main', W / 2, 2.92, W - .9, .2, 0, 'c:white', neon='l:amber')
    # 招牌上方的大碗
    with k.at(W * .5, -.72, r[3] + .1):
        k.box(-.7, -.5, -.12, .7, .72, -.0, 'c:darkwood', 'flrtd', .02)
        k.lathe(0, 0, [(.36, 0), (.4, .08), (.62, .3), (.82, .72), (.78, .74)], 'c:red', 16, colour=lambda i, j: 'c:cream' if i == 2 and j % 2 else 'c:red')
        k.lathe(0, 0, [(.79, .7), (.6, .86), (.3, .95), (.02, .97)], 'c:brown', 14)
        for i in range(7):
            a = tau * i / 7
            k.box(.45 * cos(a) - .14, .45 * sin(a) - .08, .84, .45 * cos(a) + .14, .45 * sin(a) + .08, .95, 'c:brick' if i % 2 else 'c:peach', 'fblrt', .03)
        k.ball(.05, -.1, .96, .17, 'c:yellow', 9, 4, .8)
        k.rod((-.5, -.55, .95), (.9, .1, 1.2), .025, 'c:darkwood', 5, '01')
        k.rod((-.45, -.65, .95), (.95, 0., 1.2), .025, 'c:darkwood', 5, '01')
        steam(0, .1, 1.1, 1.)
    k.lamp(W / 2, -1.0, 2.5, '#FFD08A', 7, 'street')
    zt = upper(W, H1, nf, 'sash', 'pl:sand', 'c:white', 'c:darkwood', 2, 1.8, 1.45, 1.3, ('cream', 'blinds', 'office', 'sheer'), .5, 'flat', wall2=None, acs=.5)
    vsign('v_gyu', W - .3, 7.6, 4.6, .2, .22, 'c:white', 'l:amber')
    aboard('ab_lunch', d0 + 1.7, -.62, -16, .56)
    stand(d0 + .7, -1.2, (0, -1), 'stand', 'adult')
    return zt


def record(W, nf):
    br = 'st:brickdark'
    shell(W, 2.72, br, br, .42, 'c:charcoal', band_t='c:charcoal')
    showbox(.42, W - .42, .015, 2.72, 1.7, 'sh:record', 'd:floorwood', 'sh:gdark', 'sh:gdark')
    d = 1.35
    swing(d, 1.1, 2.24, .1, 'c:charcoal', True, 1)
    k.box(.42, .06, 0, .78, .16, 2.72, 'c:charcoal', 'flr')
    k.box(d + .62, .06, 0, d + .8, .16, 2.72, 'c:charcoal', 'flr')
    k.quad((.42, .1, 2.31), (d + .7, .1, 2.31), (d + .7, .1, 2.72), (.42, .1, 2.72), 'glass')
    a, b = d + .8, W - .42
    kick(a, b, .5, br, .02, 'c:charcoal')
    glazing(a, b, .56, 2.7, .05, 4, 'c:charcoal')
    lv = platform(a, b, .62, .24, .95, 'sh:gdark', 2, .4)
    for j, (y, z) in enumerate(lv):
        n = 8
        for i in range(n):
            x = lerp(a + .35, b - .35, (i + .25 * j) / (n - .5))
            with k.at(x, y, z, rx=-12):
                k.box(-.17, -.012, 0, .17, .012, .34, {'f': f'sh:lp{(i + j * 2) % 5}', '*': 'sh:gdark'}, 'flrt')
    with k.at(b - 1.1, -.0, 0):                           # 转着的大唱片
        with k.obj('A_vinyl', 0, -.32, 5.25):
            with k.at(0, -.32, 5.25, rx=90):
                k.lathe(0, 0, [(.92, -.03), (.94, 0), (.92, .03), (.66, .035), (.34, .035)], 'c:charcoal', 28, colour=lambda i, j: 'c:gray3' if j % 7 == 0 and i > 1 else 'c:charcoal')
                k.lathe(0, 0, [(.34, .036), (.02, .05)], 'c:coral', 20, colour=lambda i, j: 'c:yellow' if j < 5 else 'c:coral')
        mover('A_vinyl', 'turn', (0, 1, 0), 360, 6, 'loop')
        k.rod((0, 0, 5.25), (0, -.3, 5.25), .05, 'c:steel', 6)
        k.lamp(0, -1.1, 5.2, '#FFB38A', 5, 'neon')
    r = signbox('record_main', W * .42, 2.95, 5.4, .14, 0, 'c:charcoal', neon='l:orange')
    vsign('v_record', .3, 3.0, 3.1, .16, .16, 'c:charcoal')
    # 门外的唱片箱。x 2.45 到 3.15 贴墙空着，游戏在这儿放落地唱机
    for i in range(3):
        x = 4.0 + i * 1.0
        crate(x, -.5, .42, .8, .42, .3, 'c:wood')
        k.box(x - .4, -.7, 0, x + .4, -.3, .42, 'c:darkwood', 'flrt', .015)
        for j in range(5):
            with k.at(x - .26 + j * .02, -.62 + j * .075, .52, rx=-10):
                k.box(-.0, -.006, 0, .3, .006, .3, {'f': f'sh:lp{(i + j) % 5}', '*': 'c:charcoal'}, 'flrt')
            with k.at(x + .06 + j * .02, -.62 + j * .075, .52, rx=-10):
                k.box(-.0, -.006, 0, .3, .006, .3, {'f': f'sh:lp{(i + j + 2) % 5}', '*': 'c:charcoal'}, 'flrt')
        k.solid(x - .4, -.72, 0, x + .4, -.28, .8)
    zt = upper(W, H1, nf, 'sash', br, 'c:ivory', 'c:charcoal', 4, 1.35, 1.6, .85, ('blinds', 'office', 'cream', 'kitty', 'books'), .5, 'flat', acs=.15, pip=True)
    plate2('b_disc', W - .3, 3.5, .56)
    stand(5.2, -1.2, (0, 1), 'stand', 'student')
    return zt


def florist(W, nf):
    shell(W, 2.75, 'pl:mint', 'c:white', .4, 'c:deepgreen', band_t='c:white')
    showbox(.4, W - .4, .015, 2.75, 1.8, 'sh:flower', 'd:floortile', 'sh:gmint')
    d = W * .5
    swing(d, 1.15, 2.24, .1, 'c:deepgreen', True, 1)
    k.quad((d - .75, .1, 2.31), (d + .75, .1, 2.31), (d + .75, .1, 2.75), (d - .75, .1, 2.75), 'glass')
    for a, b in ((.4, d - .75), (d + .75, W - .4)):
        kick(a, b, .45, 'c:deepgreen', .03, 'c:white')
        glazing(a, b, .51, 2.73, .05, 3, 'c:deepgreen', transom=2.25)
        for q in (a, b):
            k.box(q - .05, 0, 0, q + .05, .15, 2.75, 'c:deepgreen', 'flr')
        platform(a, b, .55, .25, .8)
        for i in range(4):
            bouquet(lerp(a + .35, b - .35, i / 3), .5, .56, ['fl_pink', 'fl_white', 'fl_violet', 'fl_yellow'][i], .62, 'sh:gwhite', .13, .3)
    # 台阶花架
    ks = ['fl_pink', 'fl_white', 'fl_yellow', 'fl_red', 'fl_violet']
    for s, (a, b) in enumerate(((.5, d - 1.0), (d + 1.0, W - .5))):
        lv = tiers(a, b, -.86, 0, 3, .29, .24, 'c:white')
        for j, (y, z) in enumerate(lv):
            n = 7 - (j % 2)
            for i in range(n):
                bouquet(lerp(a + .22, b - .22, (i + .5 * (j % 2)) / (n - .5)), y, z, ks[(i * 2 + j + s) % 5], .5, ['c:steel', 'c:white', 'c:terracotta', 'c:mint'][(i + j) % 4], .11, .22)
    awning(.3, W - .3, 2.95, .92, .38, 'c:green', 'c:white')
    signbox('flower_lit', W / 2, 3.12, 4.3, .16, 0, 'c:white', pill=True)
    for x in (.9, 2.6, W - 2.6, W - .9):
        hangbasket(x, -.62, 2.5, .5)
    zt = upper(W, H1, nf, 'bay', 'pl:mint', 'c:white', 'c:white', 2, 2.5, 1.5, .85, ('plants', 'cream', 'kitty', 'sheer'), .4, accent='c:deepgreen')
    ivy(.02, 1.9, 4.2, 9.2)
    ivy(W - 1.7, W - .02, 5.6, 9.0, kind='ivy2')
    plate2('b_flower', W - .28, 3.5, .6, col='c:deepgreen')
    nobori('fl_flower', d - 1.0, -1.35, 12)
    k.lamp(d, -1.0, 2.4, '#FFF0CC', 6, 'street')
    spot('florist_stall', 'stall', '花时花店', d, -1.3)
    stand(d - 2.2, -1.5, (0, 1), 'stand', 'elder')
    stand(d + .9, -1.2, (0, -1), 'work', 'staff')
    return zt


def wagashi(W, nf):
    shell(W, 2.7, 'pl:pink', 'st:woodlight', .4, 'c:gray3', .4, band_t='c:brown')
    showbox(.4, W - .4, .015, 2.7, 1.6, 'sh:cafe', 'd:floorwood', 'sh:gpink', 'sh:gwood')
    d = W - 1.45
    kick(.4, d - .75, .8, 'st:woodlight', .02, 'c:brown')
    lattice(.42, d - .78, .88, 2.68, .03, 'c:brown', .24, .035, (0, .72, 1))
    k.quad((.4, .1, .86), (d - .75, .1, .86), (d - .75, .1, 2.7), (.4, .1, 2.7), 'glass')
    lv = platform(.45, d - .8, .92, .22, .8, 'sh:gwood', 2, .2)
    for j, (y, z) in enumerate(lv):
        for i in range(7):
            x = lerp(.75, d - 1.05, i / 6)
            k.ball(x, y, z + .05, .085, ['sh:gpink', 'sh:gwhite', 'sh:ggreen'][(i + j) % 3], 8, 4, .7)
            k.box(x - .11, y - .09, z, x + .11, y + .09, z + .015, 'sh:gdark', 'flrt')
    swing(d, 1.05, 2.2, .1, 'c:brown', True, -1)
    noren('n_waga', d - .6, d + .6, 2.3, -.12, 3)
    eave(0, W, 3.0, .85, .32)
    signbox('w_waga', W / 2, 3.1, W - 1.3, .13, 0, 'c:brown', .04)
    for i in range(3):
        lantern(.8 + i * 1.2, -.55, 2.15, .16, 'l:sakura', 'c:charcoal', .25, i == 1)
    # 门口红毡长凳和红伞
    k.box(.7, -.8, .36, 2.5, -.4, .42, 'c:red', 'fblrtd', .015)
    for x in (.85, 2.25):
        k.box(x, -.76, 0, x + .08, -.44, .36, 'c:darkwood', 'fblr')
    k.solid(.7, -.8, 0, 2.5, -.4, .42)
    spot('waga_bench', 'sit', '红毡长凳', 1.6, -.6, .42)
    plate2('b_waga', .3, 4.95, .58)
    zt = upper(W, H1, nf, 'balc', 'pl:ivory', 'c:brown', 'c:darkwood', 2, 1.9, d=.8, rail='bars', accent='c:brown', m=.4)
    k.lamp(d, -.9, 2.3, '#FFD9C9', 5, 'street')
    return zt


def tea(W, nf):
    """云朵奶茶：外带窗口、云朵招牌、屋顶大杯。"""
    shell(W, 2.78, 'pl:sky', 'c:white', .4, 'c:sky', band_t='c:white')
    showbox(.4, W - .4, .015, 2.78, 1.5, 'sh:tea', 'd:checker', 'sh:gsky')
    a, b = .4, W * .68
    kick(a, b, .95, 'st:tileblue', .0, 'c:white')
    k.box(a - .08, -.42, 1.0, b + .08, .08, 1.07, 'c:white', 'fblrtd', .02)
    signbox('menu_tea', (a + b) / 2, .1, 2.55, .05, 0, 'c:white', .03)
    ring4(a, 1.07, b, 2.78, .07, .0, .1, 'c:white')
    for i in range(6):
        cup(.8 + i * .34, -.2, 1.07, .26, ['c:sand', 'c:sakura', 'c:mint', 'c:peach', 'c:lavender', 'c:brown'][i], 'c:white')
    k.box(b - 1.2, .25, 1.0, b - .7, .6, 1.42, 'sh:gsilver', 'fblrt', .02)
    ring4(b + .1, .4, W - .4, 2.78, .07, .02, .1, 'c:white')
    kick(b, W - .4, .4, 'st:tileblue', .0, 'c:white')
    k.box(b, 0, 0, b + .12, .14, 2.78, 'c:white', 'flr')
    k.quad((b + .15, .08, .46), (W - .45, .08, .46), (W - .45, .08, 2.72), (b + .15, .08, 2.72), 'glass')
    for i in range(3):
        cup(b + .45 + i * .55, .5, .46, 1.0 - .2 * (i % 2), ['sh:gpink', 'sh:gmint', 'sh:gyellow'][i], 'sh:gwhite')
    # 云朵檐：一串大圆
    blobs = [(.6, .5), (1.5, .72), (2.7, .62), (3.8, .82), (5.0, .66), (6.1, .76), (7.1, .55)]
    f = (W - .6) / 7.6
    for x, r in blobs:
        with k.at(.1 + x * f, -.05, 3.28):
            k.ball(0, 0, 0, r, 'c:white', 14, 7, .78, sy=.8)
    k.box(.2, -.5, 2.8, W - .2, 0, 3.05, 'c:white', 'flrtd', .06)
    signbox('tea_main', W * .5, 3.05, 4.7, .1, -.66, 'c:white', .02, pill=True)
    aboard('ab_tea', b + .6, -.75, -8, .56)
    zt = upper(W, H1, nf, 'sash', 'pl:sky', 'c:white', 'c:white', 3, 1.5, 1.35, 1.25, ('plants', 'pink', 'kitty'), .5, head='hood', acs=0)
    plate2('b_tea', .3, 5.0, .6, col='c:sky')
    # 屋顶大奶茶杯
    with k.at(W * .5, 2.6, zt):
        k.box(-1.1, -1.1, 0, 1.1, 1.1, .35, 'c:white', 'fblrt', .04)
        k.lathe(0, 0, [(.72, .35), (.98, 2.5)], 'c:sand', 18, colour=lambda i, j: 'c:sand')
        k.lathe(0, 0, [(.725, .4), (.8, .98)], 'c:sand', 18)
        for i in range(26):
            a, z = k.rng.uniform(0, tau), k.rng.uniform(.5, 1.1)
            q = lerp(.72, .98, (z - .35) / 2.15) + .0
            k.ball(q * cos(a), q * sin(a), z, .1, 'c:darkwood', 6, 3)
        k.lathe(0, 0, [(1.06, 2.5), (1.08, 2.62), (1.02, 2.66), (.8, 2.95), (.3, 3.1)], 'c:white', 18, 't')
        k.rod((.2, 0, 2.95), (.62, -.12, 4.2), .1, 'c:coral', 9, '1')
        k.plate(ngon(0, 1.75, .42, 20), -1.0, -.86, 'l:ice', 'c:sky')
        k.ball(-.13, -1.0, 1.8, .05, 'c:charcoal', 6, 3)
        k.ball(.13, -1.0, 1.8, .05, 'c:charcoal', 6, 3)
        k.tube([(-.1, -1.01, 1.64), (0, -1.02, 1.59), (.1, -1.01, 1.64)], .015, 'c:charcoal', 4)
        k.lamp(0, -1.8, 1.8, '#DDF3FF', 6, 'neon')
    k.lamp(W * .4, -1.0, 2.5, '#EAF6FF', 6, 'street')
    spot('tea_stall', 'stall', '云朵奶茶外带窗口', W * .36, -1.05)
    for i in range(3):
        stand(W * .36 - .1 * i, -1.6 - i * .8, (0, 1), 'queue', ['student', 'student', 'adult'][i])
    return zt


def karaoke(W, nf):
    shell(W, 2.95, 'c:plum', 'c:charcoal', .5, 'c:charcoal', band_t='c:gold')
    c = W * .5
    showbox(.5, W - .5, .015, 2.95, 2.4, 'w:ktv', 'd:checker', 'sh:gviolet', 'sh:gnight', led_='l:magenta', reps=3)
    # 金色门廊
    for s in (-1, 1):
        x = c + s * 2.0
        k.lathe(x, -.42, [(.24, 0), (.24, .14), (.16, .22), (.15, 2.7), (.24, 2.82), (.24, 2.95)], 'c:gold', 12)
        k.solid(x - .22, -.64, 0, x + .22, -.2, 3)
    k.box(c - 2.5, -.95, 2.95, c + 2.5, 0, 3.1, {'*': 'c:gold', 'd': 'c:plum'}, 'flrtd', .02)
    for i in range(12):
        x = lerp(c - 2.3, c + 2.3, i / 11)
        k.poly([(x + .06 * cos(-tau * j / 6), -.8 + .06 * sin(-tau * j / 6), 2.944) for j in range(6)], 'l:warm')
        k.poly([(x + .06 * cos(-tau * j / 6), -.3 + .06 * sin(-tau * j / 6), 2.944) for j in range(6)], 'l:warm')
    for a, b in ((.5, c - 1.05), (c + 1.05, W - .5)):
        kick(a, b, .35, 'c:charcoal', .03, 'c:gold')
        glazing(a, b, .41, 2.95, .05, 2, 'c:gold')
        k.box((a + b) / 2 - .5, .4, .3, (a + b) / 2 + .5, .9, .62, 'sh:gviolet', 'flrt', .05)
        plush((a + b) / 2 - .2, .62, .62, .7, 'sh:gyellow')
        plush((a + b) / 2 + .32, .62, .62, .6, 'sh:gpink')
    leaf(c - 1.0, c - .01, .025, 2.4, .1, 'c:gold', .05, .07, .14, 'c:brass', c - .12, both=False)
    leaf(c + .01, c + 1.0, .025, 2.4, .1, 'c:gold', .05, .07, .14, 'c:brass', c + .12, both=False)
    k.box(c - 1.05, .06, 2.4, c + 1.05, .16, 2.5, 'c:gold', 'fd')
    k.quad((c - 1.0, .1, 2.5), (c + 1.0, .1, 2.5), (c + 1.0, .1, 2.95), (c - 1.0, .1, 2.95), 'glass')
    threshold(c - 1.05, c + 1.05)
    mat_(c, 2.4, 1.3, -.72, 'c:red')
    r = signbox('ktv_main', c, 3.2, W - 1.6, .24, 0, 'c:gold', .06, neon='l:magenta')
    bulbs(r[0] - .12, r[2] - .12, r[1] + .12, r[3] + .12, -.1, 'l:warm', .36)
    zt = H1 + nf * HU
    with k.at():
        upper(W, H1, nf, 'curtain', 'pl:plum', 'c:gold', 'c:charcoal', 5, kinds=('ktv',), m=1.15, accent='c:violet', pip=False)
    # 上楼的霓虹：两侧竖线，层间横线
    for x in (.98, W - .98):
        k.box(x - .03, -.1, H1 + 1.1, x + .03, -.05, zt - .3, 'l:magenta', 'flrt')
    for j in range(1, nf):
        k.box(1.1, -.1, H1 + j * HU - .1, W - 1.1, -.055, H1 + j * HU - .05, ('l:cyan', 'l:magenta', 'l:yellow')[j % 3], 'ftd')
    vsign('v_ktv', .5, 5.1, 8.2, .3, .34, 'c:gold', 'l:magenta', .07)
    # 大话筒
    with k.at(W - 1.1, -.62, 6.3, 0, 0, 24):
        k.lathe(0, 0, [(.13, 0), (.2, 1.5), (.26, 1.62)], 'c:charcoal', 12, 'b')
        k.lathe(0, 0, [(.3, 1.62), (.3, 1.74)], 'l:cyan', 12)
        k.ball(0, 0, 2.06, .4, 'c:silver', 14, 8)
        k.lathe(0, 0, [(.415, 2.02), (.415, 2.1)], 'l:magenta', 14)
    k.rod((W - 1.0, -.55, 7.1), (W - 1.0, 0, 7.1), .05, 'c:steel', 6)
    star3(W - 1.9, 8.9, .3, -.1, 'l:yellow', 'c:gold', .1)
    star3(W - .7, 9.4, .2, -.1, 'l:cyan', 'c:gold', .1)
    star3(W - 1.2, 10.3, .24, -.1, 'l:pink', 'c:gold', .1)
    aboard('ab_ktv', c + 2.6, -.95, -12, .58, t='c:charcoal')
    k.lamp(c, -1.4, 2.7, '#FFC46B', 7, 'street')
    k.lamp(1.2, -1.6, 8.5, '#FF6BD0', 9, 'neon')
    k.lamp(W - 1.2, -1.6, 7.5, '#7FE9FF', 8, 'neon')
    stand(c - 1.6, -1.6, (.5, -1), 'chat', 'student')
    stand(c - .8, -1.9, (-.7, .5), 'chat', 'student')
    return zt


def stationery(W, nf):
    def goods(a, b, lv):
        for y, z in lv:
            n = int((b - a) / .5)
            for i in range(n):
                x = lerp(a + .2, b - .2, i / max(1, n - 1))
                if i % 2:
                    k.lathe(x, y, [(.06, z), (.07, z + .14)], ['sh:gblue', 'sh:gyellow', 'sh:gpink'][i % 3], 7)
                    for j in range(5):
                        k.rod((x + .03 * cos(j * 1.3), y + .03 * sin(j * 1.3), z + .08), (x + .06 * cos(j * 1.3), y + .05 * sin(j * 1.3), z + .3), .009, BR[j], 4, '1')
                else:
                    bookface(x, y, z, i, .22)
    dc = shopfront(W, 'w_station', 'sh:stat', 'pl:yellow', 'c:navy', 'c:navy', 'c:navy', 4.8, door='r', dt='c:navy', kickt='c:navy', awn='yellow', goods=goods, steps=2)
    # 门头上的大铅笔
    with k.at(.7, -.42, 4.68, 0, 0, 90):
        k.lathe(0, 0, [(.0, -.02), (.05, .12)], 'c:charcoal', 6)
        k.lathe(0, 0, [(.05, .12), (.17, .5)], 'c:sand', 6, smooth=False)
        k.lathe(0, 0, [(.17, .5), (.17, W - 2.2)], 'c:yellow', 6, smooth=False)
        k.lathe(0, 0, [(.18, W - 2.2), (.18, W - 1.95)], 'c:silver', 8)
        k.lathe(0, 0, [(.17, W - 1.95), (.17, W - 1.7), (.1, W - 1.62)], 'c:sakura', 8, 't')
    for x in (1.6, W - 1.6):
        k.rod((x, 0, 4.68), (x, -.42, 4.68), .025, 'c:steel', 5)
    zt = upper(W, H1, nf, 'sash', 'pl:yellow', 'c:white', 'c:navy', 3, 1.6, 1.45, 1.2, ('cream', 'books', 'cram2', 'sheer'), .5, 'flat', acs=.2)
    vsign('v_board', .32, 6.0, 3.6, .22, .2, 'c:white', 'l:orange')
    vsign('v_study', W - .32, 5.2, 3.4, .22, .2, 'c:white')
    stand(2.6, -1.3, (0, 1), 'stand', 'child')
    return zt


def seafood(W, nf):
    """海风食堂：蓝白，一层带屋顶露台。"""
    shell(W, 2.78, 'st:woodlight', 'c:white', .4, 'c:blue', band_t='c:white')
    showbox(.4, W - .4, .015, 2.78, 2.0, 'sh:sea', 'd:deck', 'sh:gsky')
    d = W * .5
    for a, b in ((.4, d - .8), (d + .8, W - .4)):
        kick(a, b, .7, 'c:blue', .03, 'c:white')
        glazing(a, b, .76, 2.76, .05, 2, 'c:white')
    swing(d, 1.2, 2.24, .1, 'c:blue', True, 1)
    for q in (d - .8, d + .8):
        k.box(q - .06, 0, 0, q + .06, .15, 2.78, 'c:white', 'flr')
    k.quad((d - .7, .1, 2.31), (d + .7, .1, 2.31), (d + .7, .1, 2.78), (d - .7, .1, 2.78), 'glass')
    awning(.3, W - .3, 2.96, .95, .4, 'c:blue', 'c:white')
    signbox('sea_main', W / 2, 3.14, min(6., W - 1.6), .16, 0, 'c:white', neon='l:blue')
    # 鱼形木牌、救生圈、桨
    with k.at(W - 1.0, -.1, 5.2):
        k.tube([(.42 * cos(tau * i / 16), 0, .42 * sin(tau * i / 16)) for i in range(16)], .11, 'c:white', 8, closed=True, colour=lambda i, j: 'c:red' if (i // 2) % 2 == 0 else 'c:white')
    for s in (-1, 1):
        k.rod((1.2 - .4 * s, -.08, 4.6), (1.2 + .4 * s, -.08, 5.9), .028, 'c:wood', 5, '01')
        k.box(1.2 + .4 * s - .1, -.1, 5.75, 1.2 + .4 * s + .1, -.05, 6.3, 'c:sky', 'fblrt', .02)
    zt = upper(W, H1, nf, 'ribbon', 'pl:white', 'c:white', 'c:white', 4, 0, 1.5, .95, ('cafe', 'sheer', 'cafe', 'plants'), 2.0, accent='c:sky', top=.35)
    # 屋顶露台：栏杆、木地面、遮阳伞
    with k.at(0, 0, zt):
        railing(.1, W - .1, .12, .3, .95, 'bars', 'c:white')
        k.box(.3, .35, .0, W - .3, 7.5, .06, {'t': 'd:deck', '*': 'c:wood'}, 'fblrt')
        for i in range(3):
            x, y = 1.7 + i * (W - 3.4) / 2, 2.2 + (i % 2) * 1.7
            k.rod((x, y, .06), (x, y, 2.35), .03, 'c:white', 6)
            k.lathe(x, y, [(1.25, 1.95), (.03, 2.42)], 'c:sky', 8, colour=lambda a, b: 'c:sky' if b % 2 else 'c:white', smooth=False)
            k.lathe(x, y, [(.03, 2.4), (1.25, 1.93)], 'c:cream', 8)
            k.cyl(x, y, .74, .79, .5, 'c:white', 12, cap='tb')
            for a in range(3):
                q = a * tau / 3 + .4
                k.box(x + .85 * cos(q) - .2, y + .85 * sin(q) - .2, .42, x + .85 * cos(q) + .2, y + .85 * sin(q) + .2, .48, 'c:wood', 'fblrtd')
                k.rod((x + .85 * cos(q), y + .85 * sin(q), .06), (x + .85 * cos(q), y + .85 * sin(q), .42), .03, 'c:white', 5)
        festoon((.2, .2, 2.6), (W - .2, .2, 2.6), 10, .35)
        for x in (.15, W - .15):
            k.rod((x, .2, .06), (x, .2, 2.7), .03, 'c:white', 5, '1')
    k.lamp(d, -1.1, 2.5, '#FFE8C2', 6, 'street')
    return zt


def barber(W, nf):
    dc = shopfront(W, 'barber_main', 'sh:barber', 'pl:mint', 'st:tileteal', 'c:white', 'c:white', 4.7, sz=3.56, sy=-.95, neon='l:red', door='l', dt='c:red', kickt='st:tileteal', side='sh:gmint', floor='d:checker', awn='red', lamps=0,
                   goods=lambda a, b, lv: bottles(a + .1, b - .1, lv[0][0], lv[0][1], step=.2))
    # 转灯
    x = W - .3
    k.box(x - .14, -.3, .98, x + .14, 0, 1.06, 'c:silver', 'flrtd', .02)
    k.box(x - .14, -.3, 2.3, x + .14, 0, 2.38, 'c:silver', 'flrtd', .02)
    k.lathe(x, -.3, [(.05, .86), (.19, .96), (.19, 1.08)], 'c:silver', 12, 'b')
    k.lathe(x, -.3, [(.19, 2.28), (.19, 2.4), (.1, 2.52), (.05, 2.6)], 'c:silver', 12, 't')
    with k.obj('A_barber_pole', x, -.3, 1.7), k.one(1.):
        cols = ['l:red', 'l:white', 'l:blue', 'l:white']
        k.lathe(x, -.3, [(.145, 1.08 + 1.2 * i / 12) for i in range(13)], 'l:white', 12, colour=lambda i, j: cols[((j + i) // 3) % 4])
    mover('A_barber_pole', 'turn', (0, 0, 1), 360, 3, 'loop')
    k.lamp(x, -.8, 1.7, '#FFE4E4', 4, 'neon')
    zt = upper(W, H1, nf, 'balc', 'pl:cream', 'c:white', 'c:white', 3, 1.7, d=.9, rail='panel', accent='c:mint', wall2='c:teal')
    aboard('ab_cut', dc + 1.0, -.75, -10, .56)
    undersoffit(W, .5)
    vsign('v_barber', .46, 5.15, 3.1, 1.02, .22, 'c:white', 'l:ice', root=-.94)
    stand(W * .55, -1.2, (0, -1), 'work', 'staff')
    return zt


def toy(W, nf):
    dc = shopfront(W, 'toy_main', 'sh:toy', 'pl:peach', 'c:red', 'c:yellow', 'c:red', 5.4, door='c', dt='c:blue', kickt='c:red', side='sh:gyellow', awn='red', plinth='c:navy',
                   goods=lambda a, b, lv: [plush(lerp(a + .25, b - .25, i / 3), lv[0][0] - .05, lv[0][1], .52 + .1 * (i % 2), ['sh:gpink', 'sh:gyellow', 'sh:gsky', 'sh:gorange', 'sh:gmint'][(i + int(a)) % 5]) for i in range(4)])
    zt = upper(W, H1, nf, 'grid', 'pl:peach', 'c:white', 'c:white', 3, 1.4, 1.4, 1.0, ('cream', 'kitty', 'pink', 'plants', 'sheer'), .45, accent='c:red', acs=.3)
    # 背后的大发条钥匙，屋顶上慢慢转
    with k.at(W * .5, .9, zt + .8):
        with k.obj('A_windup_key', 0, 0, 1.0):
            k.rod((0, 0, 0), (0, 0, 1.2), .12, 'c:brass', 10)
            for s in (-1, 1):
                k.tube([(s * (.62 + .46 * cos(a)), 0, 1.75 + .5 * sin(a)) for a in [tau * i / 14 for i in range(14)]], .13, 'c:brass', 8, closed=True)
            k.ball(0, 0, 1.5, .28, 'c:brass', 10, 6)
        k.lathe(0, 0, [(.5, -.8), (.5, -.1), (.3, .05), (.16, .1)], 'c:red', 14)
        mover('A_windup_key', 'turn', (0, 0, 1), 360, 8, 'loop')
    # 小火车沿橱窗上檐
    for i in range(4):
        x = 1.3 + i * .85
        k.box(x, -.3, 4.42, x + .68, -.06, 4.8, ['c:red', 'c:blue', 'c:yellow', 'c:green'][i], 'flrt', .03)
        for q in (.14, .54):
            with k.at(x + q, -.32, 4.42, rx=90):
                k.lathe(0, 0, [(.1, -.02), (.1, .03)], 'c:charcoal', 9, 't')
    k.cyl(1.45, -.18, 4.8, 5.02, .07, 'c:charcoal', 8, .1)
    k.box(1.0, -.36, 4.28, 5.0, 0, 4.33, 'c:wood', 'flrtd')
    stand(1.66, -.64, (0, 1), 'stand', 'child')
    return zt


def curry(W, nf):
    dc = shopfront(W, 'curry_main', 'sh:curry', 'st:tilesand', 'st:wooddark', 'c:darkwood', 'c:darkwood', 4.4, door='r', dt='c:darkwood', kickt='st:wooddark', side='sh:gorange', awn=None, can='c:darkwood', ad=.7, cx=3.0,
                   goods=lambda a, b, lv: [pot(lerp(a + .3, b - .3, i / 3), lv[0][0], lv[0][1], .2, ['sh:gorange', 'sh:gdark', 'sh:gred', 'sh:gyellow'][i]) for i in range(4)])
    # 大咖喱盘
    with k.at(W - 1.9, -.3, 3.62, rx=58):
        k.lathe(0, 0, [(.35, 0), (.78, .12), (.8, .16)], 'c:white', 18)
        k.lathe(0, 0, [(.76, .13), (.3, .1), (.01, .1)], 'c:orange', 18, colour=lambda i, j: 'c:white' if 3 < j < 11 else 'c:orange')
        k.ball(-.2, .24, .12, .28, 'c:ivory', 9, 4, .5)
        for x, y in ((.3, -.2), (.1, -.4), (-.25, -.35), (.42, .1)):
            k.box(x - .09, y - .09, .1, x + .09, y + .09, .2, 'c:brown' if x > 0 else 'c:orange', 'fblrt', .02)
    zt = upper(W, H1, nf, 'sash', 'pl:sand', 'c:ivory', 'c:darkwood', 3, 1.5, 1.45, 1.1, ('cream', 'blinds', 'kitty', 'sheer', 'plants'), .5, 'flat', acs=.6)
    vsign('v_izakaya', .36, 4.6, 3.9, .24, .22, 'c:charcoal', 'l:red')
    for i in range(3):
        lantern(.7 + i * .6, -.42, 2.35, .16, 'l:red', 'c:charcoal', .22, i == 1)
    aboard('ab_lunch', dc - 1.0, -.95, 12, .56)
    stand(dc - .2, -1.2, (0, -1), 'stand', 'adult')
    return zt


def shoes(W, nf):
    dc = shopfront(W, 'shoe_main', 'sh:shoe', 'c:white', 'c:charcoal', 'c:charcoal', 'c:charcoal', 5.0, door='c', dt='c:charcoal', kickt='c:red', side='sh:gwhite', floor='sh:gsilver', can='c:red', ad=.65, steps=2,
                   goods=lambda a, b, lv: [shoe(lerp(a + .2, b - .2, (i + .3 * j) / 4.6), y, z, ['sh:gred', 'sh:gblue', 'sh:ggreen', 'sh:gyellow', 'sh:gpink'][(i + j) % 5], .3, 8) for j, (y, z) in enumerate(lv) for i in range(5)])
    zt = upper(W, H1, nf, 'fin', 'pl:slate', 'c:white', 'c:charcoal', 4, 1.55, 1.55, .95, ('office', 'blinds', 'sheer', 'office'), .5, accent='c:sky', acs=0)
    # 大跑鞋
    with k.at(W * .5, -.62, 4.42, 6, 0, -8):
        shoe(0, 0, 0, 'c:red', 2.5)
        for i in range(4):
            k.rod((.05 + i * .17, -.4, .78 - i * .13), (.17 + i * .17, -.4, .68 - i * .13), .03, 'c:white', 5, '01')
        k.box(-.75, -.395, .3, .1, -.37, .42, 'c:white', 'flrtd')
    k.rod((W * .5, -.5, 4.5), (W * .5, 0, 4.6), .05, 'c:steel', 6)
    vsign('v_gym', W - .36, 6.4, 5.2, .26, .26, 'c:white', 'l:red')
    stand(2.4, -1.2, (0, 1), 'stand', 'student')
    return zt


def photo(W, nf):
    dc = shopfront(W, 'photo_main', 'sh:photo', 'pl:bluegray', 'c:white', 'c:white', 'c:navy', 4.6, door='r', dt='c:navy', kickt='st:tileblue', side='sh:gcream', awn='navy',
                   goods=lambda a, b, lv: [k.box(x - .2, lv[0][0], lv[0][1], x + .2, lv[0][0] + .04, lv[0][1] + .3 + .12 * (i % 2), {'f': f'sh:cover{i % 6}', '*': 'sh:ggold'}, 'flrt') for i, x in enumerate([lerp(a + .3, b - .3, j / 6) for j in range(7)])])
    zt = upper(W, H1, nf, 'grid', 'pl:bluegray', 'c:white', 'c:white', 3, 1.4, 1.45, .95, ('sheer', 'blinds', 'cream'), .5, accent='c:navy', acs=.3)
    # 大相机
    with k.at(1.4, -.5, 4.6):
        k.box(-.75, -.28, 0, .75, .5, .95, 'c:charcoal', 'flrtd', .06)
        k.box(-.75, -.29, .2, .75, -.28, .74, 'c:navy', 'flrtd')
        k.box(-.3, -.22, .95, .3, .3, 1.18, 'c:gray3', 'flrt', .04)
        with k.at(0, -.28, .47, rx=90):
            k.lathe(0, 0, [(.38, 0), (.38, .22), (.33, .25)], 'c:gray3', 16)
            k.lathe(0, 0, [(.33, .25), (.27, .16), (.01, .19)], 'c:blue', 16)
        k.box(.42, -.29, .76, .64, -.27, .9, 'l:warm', 'flrtd')
        k.cyl(-.5, .1, .95, 1.04, .1, 'c:red', 8)
    aboard('p_fes', dc - 1.1, -.9, 10, .52)
    stand(2.0, -1.2, (0, 1), 'stand', 'adult')
    return zt


def stallfront(W, nf, sign, wallp, tile, trim, show, cfg):
    """街边小吃窗口：柜台、篷、灯笼。cfg: 颜色与货物。"""
    shell(W, 2.75, wallp, tile, .4, 'c:gray3', band_t=trim)
    d = W - 1.03                                          # 从右往左：门、菜单板、柜台
    p = d - 1.5
    m = p - .14
    showbox(.4, W - .4, .015, 2.75, 1.6, show, 'd:floortile', 'sh:gorange')
    kick(.4, m, .92, tile, .0, trim)
    k.box(.34, -.4, .98, m + .06, .06, 1.05, 'c:steel', 'fblrtd', .015)
    ring4(.4, 1.05, m, 2.75, .06, .0, .1, trim)
    cfg['goods'](.6, m - .3)
    k.box(m, .0, 0, m + .14, .14, 2.75, trim, 'flr')
    swing(d, 1.0, 2.2, .1, cfg.get('door', 'c:brown'), True, -1)
    k.quad((m + .14, .1, 2.28), (W - .4, .1, 2.28), (W - .4, .1, 2.75), (m + .14, .1, 2.75), 'glass')
    kick(p, d - .55, .92, tile, .0, trim)
    k.quad((p, .04, .92), (d - .55, .04, .92), (d - .55, .04, 2.75), (p, .04, 2.75), trim)
    k.box(d - .57, .0, 0, d - .5, .16, 2.75, trim, 'flr')
    k.box(W - .5, .0, 0, W - .4, .16, 2.75, trim, 'fl')
    signbox(cfg['menu'], (p + d - .55) / 2, 1.02, .8, .06, .04, 'c:wood', .035)
    awning(.3, W - .3, 2.95, .9, .38, *STRIPE[cfg['awn']])
    signbox(sign, W / 2, cfg.get('sz', 3.12), min(W - 1.4, cfg.get('sw', 5.6)), .18, cfg.get('sy', 0), trim, neon=cfg.get('neon'))
    k.lamp(W * .35, -.8, 2.4, '#FFD9A0', 6, 'street')
    return d


def tako(W, nf):
    def goods(a, b):
        k.box(a, -.34, 1.05, a + 1.5, .0, 1.16, 'c:charcoal', 'fblrt', .015)
        for i in range(7):
            for j in range(2):
                k.ball(a + .16 + i * .195, -.24 + j * .15, 1.18, .062, 'c:brown' if (i + j) % 3 else 'c:orange', 6, 3)
        for i in range(3):
            k.box(a + 1.8 + i * .42, -.32, 1.05, a + 2.12 + i * .42, -.1, 1.1, 'c:wood', 'fblrt')
            for j in range(4):
                k.ball(a + 1.87 + i * .42 + (j % 2) * .16, -.27 + (j // 2) * .11, 1.13, .05, 'c:brown', 6, 3)
    stallfront(W, nf, 'tako_main', 'pl:peach', 'st:tilesand', 'c:red', 'sh:cafe', dict(goods=goods, awn='red', neon='l:red', menu='menu_tako'))
    # 大章鱼
    with k.at(W - 1.35, -.45, 4.75):
        k.ball(0, 0, .72, .62, 'c:coral', 14, 9, 1.05)
        for s in (-1, 1):
            k.ball(s * .24, -.5, .74, .13, 'c:white', 8, 5)
            k.ball(s * .24, -.6, .74, .07, 'c:charcoal', 7, 4)
        k.lathe(0, 0, [(.13, .3), (.15, .42)], 'c:coral', 8)
        for i in range(8):
            a = tau * i / 8 + .2
            r = [.35, .62, .82, .8]
            z = [.28, .06, .08, .26]
            k.tube([(q * cos(a), q * sin(a) * .8, h) for q, h in zip(r, z)], .12, 'c:coral', 6, cap=True)
        k.lathe(0, 0, [(.66, 1.12), (.64, 1.2)], 'c:white', 14)
        k.box(-.2, -.68, 1.06, .2, -.6, 1.24, 'c:red', 'flrtd', .02)
    k.box(W - 2.1, -.95, 4.56, W - .6, 0, 4.68, 'c:wood', 'flrtd', .02)
    zt = upper(W, H1, nf, 'sash', 'pl:peach', 'c:white', 'c:brown', 3, 1.4, 1.4, 1.15, ('cream', 'blinds', 'sheer', 'kitty'), .5, 'flat', acs=.5)
    nobori('fl_tako', .5, -1.05, 6)
    for i in range(4):
        lantern(W * .1 + i * 1.1, -.55, 2.2, .15, 'l:red', 'c:charcoal', .3)
    spot('tako_stall', 'stall', '丸子君章鱼烧', 2.0, -1.1)
    stand(2.0, -1.7, (0, 1), 'queue', 'student')
    stand(3.4, -1.9, (.2, 1), 'stand', 'child')
    return zt


def chicken(W, nf):
    def goods(a, b):
        for i in range(8):
            x = lerp(a + .1, b - .1, i / 7)
            k.ball(x, -.2, 1.13, .085, 'c:orange', 6, 4, .8)
            k.rod((x, -.2, 1.13), (x + .02, -.36, 1.17), .018, 'c:cream', 4, '1')
    d = stallfront(W, nf, 'chicken_main', 'pl:yellow', 'c:red', 'c:white', 'sh:chicken', dict(goods=goods, awn='yellow', neon='l:yellow', door='c:red', menu='menu_chick', sz=3.66, sy=-.95, sw=4.8))
    undersoffit(W, .5)
    vsign('v_chick', W - .5, 5.2, 3.3, 1.02, .22, 'c:white', 'l:amber', root=-.94)
    with k.at(1.35, -.42, 4.7, 0, 0, -18):                # 大鸡腿
        k.lathe(0, 0, [(.05, .0), (.36, .16), (.52, .55), (.42, .95), (.18, 1.3), (.1, 1.42)], 'c:orange', 14)
        k.lathe(0, 0, [(.09, 1.38), (.08, 1.8)], 'c:cream', 9)
        for s in (-1, 1):
            k.ball(s * .1, 0, 1.86, .13, 'c:cream', 8, 5)
    zt = upper(W, H1, nf, 'balc', 'pl:cream', 'c:white', 'c:white', 2, 2.0, d=.9, rail='bars', accent='c:red', m=.6)
    spot('chicken_stall', 'stall', '咔嚓炸鸡', 2.4, -1.1)
    stand(2.5, -1.7, (0, 1), 'queue', 'student')
    return zt


def travel(W, nf):
    dc = shopfront(W, 'travel_main', 'sh:travel', 'pl:white', 'st:tileblue', 'c:white', 'c:blue', 5.6, door='c', dt='c:blue', kickt='st:tileblue', side='sh:gsky', can='c:blue', ad=.6,
                   goods=lambda a, b, lv: [suitcase(lerp(a + .35, b - .35, i / 2), lv[0][0], lv[0][1], ['sh:gcoral', 'sh:gyellow', 'sh:gteal'][i]) for i in range(3)])
    zt = upper(W, H1, nf, 'ribbon', 'pl:white', 'c:white', 'c:white', 5, 0, 1.5, .95, ('sheer', 'blinds', 'office', 'mint'), .5, accent='c:sky')
    signbox('dental_main', W * .42, H1 + 2 * HU - .42, 4.4, .14, 0, 'c:white', neon='l:ice') if nf >= 3 else None
    vsign('v_dental', W - .4, H1 + .6, 4.2, .24, .22, 'c:white', 'l:ice')
    with k.at(W * .5, -.5, 4.5, 0, 0, 0):                 # 大飞机
        with k.at(0, 0, .55, 0, 0, 78):
            k.lathe(0, 0, [(.02, -1.3), (.2, -1.0), (.26, -.3), (.26, .6), (.14, 1.2), (.03, 1.5)], 'c:white', 12)
            k.box(-.05, -.22, .95, .62, -.16 + .08, 1.35, 'c:blue', 'fblrtd', .03)
        k.poly([(-.3, -.12, .5), (-.75, -1.05, .42), (-.35, -1.05, .42), (.35, -.12, .5)], 'c:sky')
        k.poly([(.35, -.12, .47), (-.35, -1.05, .39), (-.75, -1.05, .39), (-.3, -.12, .47)], 'c:blue')
        k.rod((0, 0, .5), (0, .5, .5), .04, 'c:steel', 5)
    stand(W * .3, -1.2, (0, 1), 'stand', 'adult')
    return zt


def suitcase(x, y, z, t):
    k.box(x - .16, y - .1, z + .03, x + .16, y + .1, z + .48, t, 'fblrt', .03)
    for q in (-.08, 0, .08):
        k.box(x + q - .012, y - .11, z + .07, x + q + .012, y - .1, z + .44, 'sh:gwhite', 'flr')
    k.tube([(x - .07, y, z + .48), (x - .07, y, z + .62), (x + .07, y, z + .62), (x + .07, y, z + .48)], .01, 'sh:gsilver', 4)


def elec(W, nf):
    dc = shopfront(W, 'elec_main', 'sh:elec', 'pl:bluegray', 'c:yellow', 'c:charcoal', 'c:yellow', 6.2, door='l', dt='c:charcoal', kickt='c:navy', side='sh:gsky', can='c:navy', ad=.7, neon='l:yellow',
                   goods=lambda a, b, lv: [tv(lerp(a + .5, b - .5, i / 3), lv[0][0], lv[0][1], i) for i in range(4)])
    zt = upper(W, H1, nf, 'grid', 'pl:bluegray', 'c:white', 'c:charcoal', 4, 1.35, 1.4, 1.0, ('office', 'blinds', 'cream', 'sheer'), .5, accent='c:navy', acs=.5)
    # 外摆电风扇
    for i in range(3):
        x = 3.2 + i * .8
        k.lathe(x, -.45, [(.17, 0), (.17, .04), (.03, .07), (.03, .9)], 'c:white', 9)
        with k.at(x, -.52, 1.08, rx=90):
            k.lathe(0, 0, [(.08, -.1), (.08, .02)], 'c:sky', 8, 'b')
            k.tube([(.24 * cos(tau * j / 14), .24 * sin(tau * j / 14), .06) for j in range(14)], .012, 'c:sky', 4, closed=True)
        with k.obj(f'A_deskfan_{i}', x, -.54, 1.08), k.at(x, -.54, 1.08, rx=90):
            for b in range(4):
                a = tau * b / 4
                k.poly([(.03 * cos(a - .5), .03 * sin(a - .5), .0), (.2 * cos(a - .3), .2 * sin(a - .3), .0), (.21 * cos(a + .3), .21 * sin(a + .3), .03), (.03 * cos(a + .5), .03 * sin(a + .5), .03)], ('c:sky', 'c:coral', 'c:mint')[i])
                k.poly([(.03 * cos(a + .5), .03 * sin(a + .5), .02), (.21 * cos(a + .3), .21 * sin(a + .3), .02), (.2 * cos(a - .3), .2 * sin(a - .3), -.01), (.03 * cos(a - .5), .03 * sin(a - .5), -.01)], ('c:sky', 'c:coral', 'c:mint')[i])
        mover(f'A_deskfan_{i}', 'turn', (0, 1, 0), 360, .7, 'loop')
        k.solid(x - .2, -.65, 0, x + .2, -.25, 1.3)
    stand(6.4, -1.2, (0, 1), 'stand', 'elder')
    return zt


def tv(x, y, z, i):
    k.box(x - .36, y, z + .1, x + .36, y + .07, z + .56, {'f': f'sh:cover{(i * 2) % 6}', '*': 'sh:gdark', 'e': 'sh:gdark'}, 'flrt', .015)
    k.box(x - .12, y - .05, z, x + .12, y + .12, z + .03, 'sh:gdark', 'flrt')
    k.box(x - .03, y + .02, z + .03, x + .03, y + .06, z + .1, 'sh:gdark', 'flr')


def hotel(W, nf):
    """站前旅馆：米黄石墙、金色雨篷、旋转感的门厅。"""
    shell(W, 3.05, 'pl:sand', 'st:stone', .55, 'c:gray3', .5, band_t='c:ivory')
    c = W * .5
    showbox(.55, W - .55, .015, 3.05, 2.6, 'w:cafe', 'd:checker', 'sh:gwood', 'sh:gcream', reps=5)
    for a, b in ((.55, c - 1.3), (c + 1.3, W - .55)):
        kick(a, b, .55, 'st:stone', .02, 'c:ivory')
        glazing(a, b, .61, 3.03, .05, 3, 'c:brass', transom=2.45)
        planter(a + .1, b - .1, -.34, 0, .4, .42, 'c:ivory', 'bush', .5, ('fl_white', 'fl_pink', 'fl_white'))
    for q in (c - 1.3, c + 1.3):
        k.box(q - .1, -.1, 0, q + .1, .15, 3.05, 'st:stone', 'flr')
    leaf(c - 1.15, c - .01, .025, 2.5, .1, 'c:brass', .05, .08, .16, 'c:brass', c - .12, both=False)
    leaf(c + .01, c + 1.15, .025, 2.5, .1, 'c:brass', .05, .08, .16, 'c:brass', c + .12, both=False)
    k.box(c - 1.2, .06, 2.5, c + 1.2, .16, 2.6, 'c:brass', 'fd')
    k.quad((c - 1.15, .1, 2.6), (c + 1.15, .1, 2.6), (c + 1.15, .1, 3.05), (c - 1.15, .1, 3.05), 'glass')
    threshold(c - 1.2, c + 1.2)
    mat_(c, 2.2, 1.0, -.6, 'c:red')
    canopy(c - 2.3, c + 2.3, 3.1, .85, 'c:ivory', .22, soffit='c:cream', lights=5)
    k.box(c - 2.32, -.87, 3.12, c + 2.32, -.85, 3.16, 'l:warm', 'f')
    signbox('hotel_main', c, 3.42, 5.6, .16, 0, 'c:brass', .04)
    for x in (.3, W - .3):
        walllamp(x, 2.3, 'c:brass')
    zt = upper(W, H1, nf, 'sash', 'pl:sand', 'c:ivory', 'c:brown', 5, 1.35, 1.65, .95, ('cream', 'tall_cream', 'pink', 'sheer', 'cream'), .7, 'flat', acs=0, corner=.4, bandd=.14)
    vsign('v_hotel', W - .5, 6.2, 7.0, .3, .3, 'c:brass', 'l:amber', .06)
    k.lamp(c, -.9, 2.8, '#FFE2B0', 7, 'street')
    stand(c + 1.9, -1.2, (0, -1), 'work', 'staff')
    return zt


def teahouse(W, nf):
    shell(W, 2.72, 'st:wooddark', 'st:wooddark', .4, 'c:gray3', .4, band_t='c:darkwood')
    showbox(.4, W - .4, .015, 2.72, 1.6, 'sh:cafe', 'd:floorwood', 'sh:gwood', 'sh:gwood')
    d = 1.4
    swing(d, 1.05, 2.2, .1, 'c:deepgreen', True, 1)
    k.box(.4, .04, 0, .8, .15, 2.72, 'c:darkwood', 'flr')
    k.box(d + .6, .04, 0, d + .78, .15, 2.72, 'c:darkwood', 'flr')
    a, b = d + .78, W - .4
    kick(a, b, .6, 'st:stone', .02, 'c:darkwood')
    glazing(a, b, .66, 2.7, .05, 4, 'c:darkwood')
    lattice(a + .05, b - .05, 2.05, 2.66, .02, 'c:brown', .16, .025, (0, 1))
    lv = platform(a, b, .72, .22, .85, 'sh:gwood', 2, .3)
    for i in range(7):                                    # 茶罐、茶壶
        x = lerp(a + .3, b - .3, i / 6)
        k.lathe(x, lv[1][0], [(.1, lv[1][1]), (.1, lv[1][1] + .24), (.08, lv[1][1] + .27)], ['sh:ggreen', 'sh:gred', 'sh:gteal', 'sh:ggold'][i % 4], 9, 't')
        k.ball(x + .1, lv[0][0], lv[0][1] + .09, .09, ['sh:gdark', 'sh:gwood', 'sh:gwhite'][i % 3], 9, 5, .9)
        k.rod((x + .17, lv[0][0], lv[0][1] + .08), (x + .25, lv[0][0], lv[0][1] + .16), .015, ['sh:gdark', 'sh:gwood', 'sh:gwhite'][i % 3], 4)
    eave(0, W, 3.0, .8, .3)
    signbox('w_tea', W / 2, 3.1, 5.0, .12, 0, 'c:darkwood', .04)
    zt = upper(W, H1, nf, 'wood', 'pl:ivory', 'c:brown', 'c:darkwood', 3, 1.5, 1.4, .95, ('cream', 'tall_wood', 'sheer'), .5, accent='c:brown', acs=.2)
    for x in (W - .7, W - 1.3):
        flowerpot(x, -.4, 0, .6, 'c:charcoal')
    lantern(.55, -.5, 2.1, .16, 'l:green', 'c:charcoal', .3, True)
    k.box(3.0, -.75, .38, 4.8, -.38, .44, 'c:brown', 'fblrtd', .015)
    for x in (3.12, 4.6):
        k.box(x, -.72, 0, x + .08, -.41, .38, 'c:darkwood', 'fblr')
    k.solid(3.0, -.75, 0, 4.8, -.38, .44)
    spot('tea_bench', 'sit', '茶铺门口的长凳', 3.9, -.56, .44)
    return zt


def laundry_shop(W, nf):
    dc = shopfront(W, 'laundry_main', 'sh:gwhite', 'pl:white', 'st:tileblue', 'c:sky', 'c:sky', 5.0, sz=3.56, sy=-1.0, door='l', dt='c:sky', kickt='c:sky', side='sh:gsky', floor='d:checker', can='c:sky', ad=.6, sill=.25, neon='l:ice')
    for i in range(7):                                    # 滚筒洗衣机，两层
        for j in range(2):
            x, z = 2.4 + i * .88, .05 + j * 1.12
            if x > W - .9:
                continue
            k.box(x - .4, .95, z, x + .4, 1.38, z + 1.06, 'sh:gwhite', 'flrt', .02)
            with k.at(x, .95, z + .5, rx=90):
                k.lathe(0, 0, [(.29, 0), (.29, .05), (.24, .06)], 'sh:gsilver', 14)
                k.poly([(.24 * cos(tau * q / 14), .24 * sin(tau * q / 14), .045) for q in range(14)], ['sh:gblue', 'sh:gteal', 'sh:gpink', 'sh:gsky'][(i + j) % 4])
            k.box(x - .32, .93, z + .88, x + .32, .95, z + .98, 'sh:gsky', 'flrtd')
    for i, (x, z, r) in enumerate(((W - 1.0, 4.6, .34), (W - .55, 5.1, .2), (W - 1.4, 5.15, .24), (W - .9, 5.55, .15), (.9, 4.55, .26), (1.35, 4.95, .17))):
        with k.at(x, -.1 - r * .3, z):                    # 泡泡
            k.ball(0, 0, 0, r, 'l:ice', 12, 7)
            k.ball(-r * .4, -r * .75, r * .45, r * .16, 'c:white', 6, 3)
    zt = upper(W, H1, nf, 'balc', 'pl:white', 'c:white', 'c:white', 3, 1.9, d=.95, rail='panel', accent='c:sky', wall2='c:white')
    undersoffit(W, .5)
    vsign('v_wash', W - .5, 5.2, 3.3, 1.07, .22, 'c:white', 'l:cyan', root=-.99)
    stand(W * .6, -1.0, (0, -1), 'phone', 'adult')
    return zt


def pet(W, nf):
    dc = shopfront(W, 'pet_main', 'sh:pet', 'pl:cream', 'c:white', 'c:orange', 'c:orange', 5.4, door='r', dt='c:orange', kickt='st:tilesand', side='sh:gcream', awn='orange', pill=True,
                   goods=lambda a, b, lv: [kitten(lerp(a + .4, b - .4, i / 3), lv[0][0] + .1, lv[0][1], ['sh:gdark', 'sh:gorange', 'sh:gwhite', 'sh:gwood'][i], 15 - 12 * i) for i in range(4)])
    zt = upper(W, H1, nf, 'sash', 'pl:cream', 'c:white', 'c:orange', 3, 1.5, 1.45, 1.1, ('kitty', 'cream', 'kitty', 'plants'), .5, 'hood', acs=.3)
    with k.at(W - 1.2, -.3, 4.62):                        # 大爪印
        k.ball(0, 0, .5, .42, 'c:brown', 12, 7, .8, sy=.45)
        for x, z in ((-.48, .95), (-.18, 1.2), (.18, 1.2), (.48, .95)):
            k.ball(x, 0, z, .17, 'c:brown', 9, 5, 1.15, sy=.6)
    aboard('p_cat', 1.2, -.9, 10, .5)
    stand(3.4, -1.2, (0, 1), 'stand', 'child')
    return zt


def kitten(x, y, z, t, face=0):
    """橱窗里坐着的小猫。"""
    with k.at(x, y, z, face):
        k.ball(0, .06, .14, .15, t, 9, 5, 1.05)
        k.ball(0, -.02, .36, .115, t, 9, 5)
        for s in (-1, 1):
            k.lathe(s * .065, -.02, [(.045, .43), (.002, .52)], t, 4)
            k.ball(s * .045, -.12, .37, .017, 'sh:gyellow' if t == 'sh:gdark' else 'sh:gdark', 5, 3)
            k.ball(s * .06, -.09, .03, .045, t, 5, 3)
        k.tube([(.12, .12, .05), (.22, .06, .05), (.24, -.05, .1)], .025, t, 5, cap=True)


def alleycat(x, y, z, face=0, t='c:charcoal', t2='c:white', pose='sit'):
    """后巷的猫：sit 坐着，loaf 揣着手，peek 只从洞里露个头。"""
    with k.at(x, y, z, face):
        hy, hz = {'sit': (-.04, .4), 'loaf': (-.19, .22), 'peek': (0, .24)}[pose]
        if pose == 'sit':
            k.lathe(0, .07, [(.13, 0), (.165, .06), (.15, .17), (.1, .3), (.02, .38)], t, 9, sy=1.1)
            k.ball(0, -.045, .2, .085, t2, 8, 4, 1.35)
            for s in (-1, 1):
                k.ball(s * .055, -.09, .025, .04, t2, 6, 3)
            k.tube([(.1, .16, .03), (.22, .1, .03), (.2, -.03, .035), (.1, -.1, .05)], .026, t, 5, cap=True)
        elif pose == 'loaf':
            k.ball(0, .04, .11, .15, t, 9, 5, .8, sy=1.5)
            k.tube([(.05, .26, .05), (.17, .2, .04), (.19, .04, .04), (.15, -.08, .05)], .026, t, 5, cap=True)
        k.ball(0, hy, hz, .115, t, 9, 5, .88)
        k.ball(0, hy - .085, hz - .035, .05, t2, 7, 3, .75)
        k.ball(0, hy - .132, hz - .02, .012, 'c:rose', 4, 2)
        for s in (-1, 1):
            k.lathe(s * .07, hy + .01, [(.045, hz + .06), (.002, hz + .16)], t, 4)
            k.ball(s * .047, hy - .096, hz + .02, .02, 'c:yellow', 6, 3)
            k.ball(s * .048, hy - .113, hz + .02, .009, 'c:black', 4, 2)


def udon(W, nf):
    shell(W, 2.72, 'st:woodlight', 'st:woodlight', .4, 'c:gray3', .4, band_t='c:brown')
    showbox(.4, W - .4, .015, 2.72, 1.6, 'sh:udon', 'd:floorwood', 'sh:gwood')
    d = W * .5
    for a, b in ((.4, d - .75), (d + .75, W - .4)):
        kick(a, b, .75, 'st:woodlight', .02, 'c:brown')
        lattice(a + .02, b - .02, .83, 2.7, .03, 'c:brown', .2, .035, (0, .6, 1))
        k.quad((a, .1, .8), (b, .1, .8), (b, .1, 2.72), (a, .1, 2.72), 'glass')
    swing(d, 1.1, 2.2, .1, 'c:brown', True, 1)
    noren('n_udon', d - .75, d + .75, 2.34, -.12, 3)
    eave(0, W, 3.0, .82, .3)
    signbox('udon_main', W / 2, 3.1, 4.6, .13, 0, 'c:brown', .04)
    with k.at(W * .5, -.45, 4.3):                         # 大碗乌冬
        k.lathe(0, 0, [(.3, 0), (.32, .07), (.6, .34), (.72, .6), (.68, .62)], 'c:navy', 16, colour=lambda i, j: 'c:cream' if i == 2 and j % 4 < 2 else 'c:navy')
        k.lathe(0, 0, [(.69, .58), (.02, .6)], 'c:sand', 14)
        for i in range(5):
            k.tube([(-.5 + i * .2, -.4, .6), (-.3 + i * .16, -.1, .67), (-.45 + i * .22, .25, .6)], .045, 'c:ivory', 6)
        k.tube([(.05, -.1, .66), (.05, -.2, 1.0), (.3, -.25, 1.35)], .04, 'c:ivory', 6)
        for s in (0, .08):
            k.rod((-.1 + s, -.22, 1.05), (1.0 + s, -.3, 1.62), .025, 'c:red', 5, '01')
    for x in (.7, W - .7):
        lantern(x, -.5, 2.12, .17, 'l:white', 'c:charcoal', .28, True)
    zt = upper(W, H1, nf, 'wood', 'pl:cream', 'c:brown', 'c:darkwood', 3, 1.3, 1.35, 1.35, ('cream', 'sheer'), .5, accent='c:brown', acs=.4)
    vsign('v_udon', .4, 4.5, 3.8, .24, .22, 'c:darkwood', 'l:amber')
    stand(d + 1.4, -2.34, (0, -1), 'stand', 'adult')
    return zt


def clockshop(W, nf):
    dc = shopfront(W, 'w_clock', 'sh:clock', 'st:brick', 'st:brick', 'c:darkwood', 'c:brass', 4.6, door='l', dt='c:darkwood', kickt='st:brick', side='sh:gwood', awn='navy', lamps=3,
                   goods=lambda a, b, lv: [clockface(lerp(a + .35, b - .35, i / 5), lv[0][0], lv[0][1] + .26, .15 + .06 * (i % 2), i) for i in range(6)])
    zt = upper(W, H1, nf, 'arch', 'st:brick', 'c:ivory', 'c:darkwood', 3, 1.3, 1.8, .75, ('tall_wood', 'cream', 'books'), .6, acs=0)
    # 墙上的大钟，指针会走
    with k.at(W * .5, 0, zt + .55):
        k.plate([(-1.3, -.9)] + [(1.3, -.9)] + arcpts(0, .25, 1.3, 0, 180, 14), -.16, .3, 'c:ivory', 'c:ivory', 'c:ivory', c=.03)
        bigclock('clockshop', 0, -.16, .28, .85)
    stand(W * .6, -1.15, (0, 1), 'stand', 'elder')
    return zt


def clockface(x, y, z, r, i):
    with k.at(x, y, z, rx=90):
        k.lathe(0, 0, [(r, -.05), (r, .03), (r * .88, .035)], ['sh:ggold', 'sh:gred', 'sh:gteal', 'sh:gwood'][i % 4], 14)
        k.poly([(r * .88 * cos(tau * j / 14), r * .88 * sin(tau * j / 14), .02) for j in range(14)], 'sh:gwhite')
    a = i * 1.9
    k.box(x - .012, y - .03, z - .01, x + .012, y - .024, z + r * .7, 'sh:gdark', 'f')
    k.quad((x, y - .031, z - .012), (x + r * .5 * cos(a * .2), y - .031, z - .012 + r * .5 * sin(a * .2)), (x + r * .5 * cos(a * .2), y - .031, z + .012 + r * .5 * sin(a * .2)), (x, y - .031, z + .012), 'sh:gdark')


def bigclock(name, x, y, z, r, face='l:ice', rim='c:brass', hand='c:navy', axis=(0, 1, 0)):
    """会走的大钟：盘面、刻度、时针分针（各自成对象）。"""
    k.tube([(x + r * cos(tau * i / 28), y - .02, z + r * sin(tau * i / 28)) for i in range(28)], r * .07, rim, 6, closed=True)
    k.plate(ngon(x, z, r * .97, 28), y - .03, y, face, None)
    for i in range(12):
        a = tau * i / 12
        w = .03 if i % 3 else .05
        with k.at(x, y - .036, z, ry=-math.degrees(a)):
            k.quad((r * (.78 if i % 3 else .7), 0, -w * r), (r * .88, 0, -w * r), (r * .88, 0, w * r), (r * (.78 if i % 3 else .7), 0, w * r), hand)
    for nm, l, w, ang, dy, sec in ((f'A_clock_{name}_min', .74, .045, 25, .075, 3600), (f'A_clock_{name}_hour', .5, .065, -55, .055, 43200)):
        with k.obj(nm, x, y - dy, z), k.at(x, y - dy, z, ry=ang):
            k.box(-w * r, -.012, -.12 * r, w * r, .006, l * r, hand, 'fblrtd')
        mover(nm, 'turn', (0, -1, 0), 360, sec, 'loop')     # Unity 是左手系：绕朝外的轴正转才是顺时针
    with k.at(x, y - .06, z, rx=90):
        k.lathe(0, 0, [(.07 * r, 0), (.07 * r, .03), (.03 * r, .045)], rim, 8, 't')


def fruit(W, nf):
    shell(W, 2.75, 'pl:cream', 'c:green', .35, 'c:deepgreen', band_t='c:white')
    showbox(.35, W - .35, .015, 2.75, 1.6, 'sh:fruit', 'd:floortile', 'sh:gyellow')
    c = W * .5
    cols = [('c:red', 'c:red'), ('c:orange', 'c:orange'), ('c:yellow', 'c:yellow'), ('c:green', 'c:green'), ('c:plum', 'c:plum'), ('c:coral', 'c:coral'), ('c:leaf', 'c:leaf'), ('c:peach', 'c:peach')]
    for s, (a, b) in enumerate(((.5, c - .7), (c + .7, W - .5))):
        for j in range(2):
            y, z = -.62 + j * .5, .34 + j * .34
            k.box(a, y - .24, 0, b, y + .24, z, 'c:wood', 'flrt', .015)
            n = 3
            for i in range(n):
                x = lerp(a, b, (i + .5) / n)
                w = (b - a) / n - .08
                with k.at(x, y, z, rx=14):
                    k.box(-w / 2, -.21, 0, w / 2, .21, .1, 'c:sand', 'fblr')
                    fruits(-w / 2 + .06, w / 2 - .06, -.17, .17, .1, cols[(i + j * 3 + s * 4) % 8][0], .08)
                    k.box(-.12, -.26, .06, .12, -.24, .2, 'c:white', 'flrt')
        k.solid(a, -.88, 0, b, .12, .9)
        k.box(a, .3, .02, b, .75, 1.3, 'sh:gwhite', 'flrt', .02)
        for i in range(3):
            k.ball(lerp(a + .4, b - .4, i / 2), .5, 1.46, .17, ['sh:ggreen', 'sh:gyellow', 'sh:gorange'][(i + s) % 3], 10, 6, .95)
    threshold(c - .62, c + .62)
    mat_(c, 1.0, .7, -.45, 'd:mat_brown')
    awning(.2, W - .2, 2.95, 1.0, .42, 'c:green', 'c:white')
    signbox('fruit_main', c, 3.14, 5.6, .16, 0, 'c:white', pill=True)
    with k.at(W - .95, -.42, 4.78):                       # 大草莓
        k.lathe(0, 0, [(.03, -.04), (.17, .06), (.32, .26), (.44, .52), (.49, .76), (.45, .95), (.3, 1.07), (.08, 1.1)], 'c:red', 16)
        for i in range(6):
            a = tau * i / 6
            k.poly([(0, 0, 1.14), (.3 * cos(a - .35), .3 * sin(a - .35), 1.06), (.52 * cos(a), .52 * sin(a), .98), (.3 * cos(a + .35), .3 * sin(a + .35), 1.06)], 'c:leaf')
        k.rod((0, 0, 1.1), (.08, 0, 1.38), .04, 'c:green', 5, '1')
        for i in range(14):
            a, z = i * 2.4, .2 + (i % 5) * .16
            q = [.27, .38, .46, .49, .47][i % 5]
            k.ball(q * cos(a), q * sin(a), z, .03, 'c:yellow', 4, 2)
    k.rod((W - .95, -.4, 5.4), (W - .95, 0, 5.4), .035, 'c:steel', 5)
    zt = upper(W, H1, nf, 'sash', 'pl:yellow', 'c:white', 'c:green', 3, 1.5, 1.45, 1.1, ('plants', 'cream', 'sheer', 'kitty'), .5, 'flat', acs=.3)
    k.lamp(c, -1.0, 2.4, '#FFF0C8', 6, 'street')
    spot('fruit_stall', 'stall', '甜度满分鲜果铺', c, -1.2)
    stand(c - 2, -1.6, (0, 1), 'stand', 'elder')
    stand(c + 1.0, -1.25, (0, -1), 'work', 'staff')
    return zt


def guitar(x, y, z, t, s=1.):
    with k.at(x, y, z, 0, -10, 0, s):
        out = arcpts(0, .2, .2, 180, 360, 8) + arcpts(0, .5, .15, 0, 180, 8)
        k.plate(out, -.05, .05, t, 'sh:gwood', t)
        k.plate(ngon(0, .33, .055, 10), -.056, -.05, 'sh:gdark')
        k.box(-.025, -.06, .5, .025, -.03, 1.1, 'sh:gdark', 'flrt')
        k.box(-.045, -.055, 1.1, .045, -.025, 1.26, 'sh:gwood', 'flrt')


def music(W, nf):
    dc = shopfront(W, 'music_main', 'sh:music', 'pl:green', 'c:darkwood', 'c:darkwood', 'c:brass', 5.8, door='r', dt='c:darkwood', kickt='st:wooddark', side='sh:gwood', can='c:darkwood', ad=.65, lamps=0,
                   goods=lambda a, b, lv: [guitar(lerp(a + .3, b - .3, i / 6), lv[0][0], lv[0][1], ['sh:gorange', 'sh:gred', 'sh:gblue', 'sh:gyellow', 'sh:gwood', 'sh:gteal', 'sh:gdark'][i]) for i in range(7)])
    zt = upper(W, H1, nf, 'sash', 'pl:green', 'c:ivory', 'c:darkwood', 4, 1.35, 1.5, 1.0, ('blinds', 'cream', 'office', 'sheer', 'books'), .5, 'flat', acs=.35)
    # 墙上的大音符
    for x, z, t in ((W * .28, 7.3, 'c:gold'), (W * .72, 10.2, 'c:gold')):
        k.ball(x, -.2, z, .26, t, 12, 7, .75, sy=.5)
        k.ball(x + .95, -.2, z + .2, .26, t, 12, 7, .75, sy=.5)
        k.box(x + .17, -.26, z, x + .25, -.14, z + 1.35, t, 'fblrt')
        k.box(x + 1.12, -.26, z + .2, x + 1.2, -.14, z + 1.55, t, 'fblrt')
        k.quad((x + .17, -.28, z + 1.15), (x + 1.2, -.28, z + 1.35), (x + 1.2, -.28, z + 1.6), (x + .17, -.28, z + 1.4), t)
        k.quad((x + 1.2, -.12, z + 1.35), (x + .17, -.12, z + 1.15), (x + .17, -.12, z + 1.4), (x + 1.2, -.12, z + 1.6), t)
        k.quad((x + .17, -.28, z + 1.4), (x + 1.2, -.28, z + 1.6), (x + 1.2, -.12, z + 1.6), (x + .17, -.12, z + 1.4), t)
        k.quad((x + .17, -.12, z + 1.15), (x + 1.2, -.12, z + 1.35), (x + 1.2, -.28, z + 1.35), (x + .17, -.28, z + 1.15), t)
        k.rod((x + .2, -.15, z + .6), (x + .2, 0, z + .6), .03, 'c:steel', 4)
        k.rod((x + 1.15, -.15, z + .8), (x + 1.15, 0, z + .8), .03, 'c:steel', 4)
    vsign('v_music', W - .38, 5.0, 4.4, .26, .24, 'c:brass', 'l:amber')
    aboard('p_live', dc - 1.2, -.9, 12, .5)
    stand(3.4, -1.2, (0, 1), 'stand', 'student')
    return zt


def bank(W, nf):
    """信用社：石柱、台阶感的基座、自动取款机。"""
    c = W * .42
    shell(W, 3.1, 'pl:white', 'st:stone', .6, 'c:gray3', .5, band_t='c:ivory')
    showbox(.6, W - .6, .015, 3.1, 2.0, 'w:office', 'd:checker', 'sh:gsky', reps=6)
    edges = [.6, 3.6, c - 1.2, c + 1.2, W * .66, W - .6]
    for i, (a, b) in enumerate(zip(edges, edges[1:])):
        if i == 2:
            continue
        kick(a + .12, b - .12, .6, 'st:stone', .02, 'c:ivory')
        glazing(a + .12, b - .12, .66, 3.08, .05, 2, 'c:navy', transom=2.5)
    for x in edges[1:-1]:
        k.box(x - .28, -.2, 0, x + .28, .16, .3, 'c:gray2', 'flrt', .02)
        k.lathe(x, -.02, [(.21, .3), (.19, .42), (.165, 2.75), (.21, 2.86), (.21, 2.95)], 'c:ivory', 12)
        k.box(x - .26, -.22, 2.95, x + .26, .16, 3.1, 'c:ivory', 'flrd', .02)
        k.solid(x - .24, -.22, 0, x + .24, 0, 3)
    leaf(c - 1.0, c - .01, .025, 2.4, .1, 'c:navy', .05, .08, .16, 'c:steel', c - .12, both=False)
    leaf(c + .01, c + 1.0, .025, 2.4, .1, 'c:navy', .05, .08, .16, 'c:steel', c + .12, both=False)
    k.box(c - 1.05, .06, 2.4, c + 1.05, .16, 2.5, 'c:navy', 'fd')
    k.quad((c - 1.0, .1, 2.5), (c + 1.0, .1, 2.5), (c + 1.0, .1, 3.1), (c - 1.0, .1, 3.1), 'glass')
    threshold(c - 1.05, c + 1.05)
    signbox('bank_main', c, 3.3, 6.2, .14, -.27, 'c:navy', .04)
    band(-.03, W + .03, 3.12, .12, .26, 'c:ivory', .03)
    zt = upper(W, H1, nf, 'fin', 'pl:white', 'c:ivory', 'c:navy', 7, 1.7, 1.75, .85, ('office', 'blinds', 'sheer', 'office'), .6, accent='c:navy', acs=0)
    k.lamp(c, -1.0, 2.7, '#EAF2FF', 7, 'street')
    k.lamp(W * .8, -1.0, 2.7, '#EAF2FF', 6, 'street')
    return zt


def fabric(W, nf):
    def goods(a, b, lv):
        n = int((b - a) / .26)
        for i in range(n):                                # 布卷
            x = lerp(a + .1, b - .1, i / max(1, n - 1))
            h = .75 + .25 * ((i * 7) % 4) / 3
            k.lathe(x, lv[0][0], [(.085, lv[0][1]), (.085, lv[0][1] + h)], BR[(i * 2) % 9], 8, 't')
            k.rod((x, lv[0][0], lv[0][1] + h), (x, lv[0][0], lv[0][1] + h + .05), .03, 'sh:gwood', 6, '1')
    dc = shopfront(W, 'w_fabric', 'sh:fabric', 'pl:pink', 'c:white', 'c:coral', 'c:coral', 4.6, door='l', dt='c:coral', kickt='c:coral', side='sh:gpink', awn='coral', goods=goods)
    with k.at(W / 2, -.3, 5.5, rx=90):                    # 大纽扣，挂在两扇凸窗中间
        k.lathe(0, 0, [(.5, -.06), (.54, 0), (.5, .07), (.4, .03)], 'c:violet', 18)
        k.poly([(.4 * cos(tau * i / 18), .4 * sin(tau * i / 18), .03) for i in range(18)], 'c:lavender')
        for x, y in ((-.13, -.13), (.13, -.13), (-.13, .13), (.13, .13)):
            k.poly([(x + .06 * cos(tau * i / 8), y + .06 * sin(tau * i / 8), .04) for i in range(8)], 'c:charcoal')
    k.rod((W / 2, -.25, 5.5), (W / 2, 0, 5.5), .04, 'c:steel', 5)
    zt = upper(W, H1, nf, 'bay', 'pl:pink', 'c:white', 'c:white', 2, 2.2, 1.45, .95, ('pink', 'sheer', 'plants'), .4, accent='c:coral')
    stand(W * .6, -1.1, (0, 1), 'stand', 'adult')
    return zt


def izakaya(W, nf):
    shell(W, 2.72, 'st:wooddark', 'st:wooddark', .4, 'c:charcoal', .4, band_t='c:darkwood')
    showbox(.4, W - .4, .015, 2.72, 1.6, 'sh:cafe', 'd:floorwood', 'sh:gwood', 'sh:gwood')
    d = W - 1.6
    kick(.4, d - .75, .7, 'st:wooddark', .02, 'c:brown')
    lattice(.42, d - .78, .78, 2.7, .03, 'c:brown', .17, .035, (0, .5, 1))
    k.quad((.4, .1, .76), (d - .75, .1, .76), (d - .75, .1, 2.72), (.4, .1, 2.72), 'c:cream')
    swing(d, 1.1, 2.2, .1, 'c:darkwood', True, -1)
    noren('n_izakaya', d - .75, d + .75, 2.34, -.12, 3)
    eave(0, W, 3.0, .85, .32)
    for i in range(6):
        lantern(.75 + i * .95, -.6, 2.2, .19, 'l:red', 'c:charcoal', .22, i in (1, 4))
    vsign('v_izakaya', .35, 4.4, 4.2, .24, .22, 'c:charcoal', 'l:red')
    # 酒桶
    for i, (x, z) in enumerate(((.9, 0), (1.5, 0), (1.2, .56))):
        k.lathe(x, -.42, [(.25, z), (.29, z + .1), (.29, z + .46), (.25, z + .55)], 'c:cream', 12, 't')
        k.lathe(x, -.42, [(.295, z + .12), (.295, z + .17)], 'c:brown', 12)
        k.lathe(x, -.42, [(.295, z + .4), (.295, z + .45)], 'c:brown', 12)
        k.plate(ngon(x, z + .28, .13, 10), -.725, -.7, 'c:red')
    k.solid(.6, -.72, 0, 1.8, -.12, 1.1)
    zt = upper(W, H1, nf, 'sash', 'pl:sand', 'c:brown', 'c:darkwood', 3, 1.4, 1.4, 1.1, ('cream', 'blinds', 'sheer', 'kitty'), .5, 'flat', acs=.7)
    k.lamp(d, -.9, 2.2, '#FFB37A', 6, 'lantern')
    stand(d + .2, -1.2, (-.4, -1), 'stand', 'adult')
    return zt


def closed(W, nf):
    """歇业的铺面：两樘卷帘门，涂鸦，海报；二楼瑜伽。"""
    shell(W, 2.75, 'pl:gray', 'st:ribgray', .4, 'c:gray3', band_t='c:gray1')
    k.quad((.4, .16, 0), (W - .4, .16, 0), (W - .4, .16, 2.75), (.4, .16, 2.75), 'c:gray2')
    m = W * .5
    shutter(.45, m - .12, 2.42, .08, 'graf_shutter')
    shutter(m + .12, W - .45, 2.42, .08)
    k.box(m - .12, .0, 0, m + .12, .1, 2.75, 'c:gray1', 'flr')
    for i, p in enumerate(('p_noise', 'p_movie', 'p_job')):
        poster(p, m + .75 + i * .85, 1.0 + .08 * (i % 2), .62, .07)
    awning(.3, W - .3, 2.98, .8, .34, 'c:teal', 'c:ivory')
    zt = upper(W, H1, nf, 'ribbon', 'pl:gray', 'c:white', 'c:white', 4, 0, 1.5, .95, ('mint', 'sheer', 'plants', 'mint'), .5, accent='c:mint', acs=.4)
    vsign('v_yoga', W - .4, 4.4, 3.4, .24, .2, 'c:white', 'l:green')
    return zt


def boardgame(W, nf):
    shell(W, 2.75, 'pl:lavender', 'c:violet', .38, 'c:plum', band_t='c:white')
    showbox(.38, W - .38, .015, 2.75, 1.5, 'sh:toy', 'd:floorwood', 'sh:gviolet')
    d = 1.35
    swing(d, 1.1, 2.2, .1, 'c:violet', True, 1)
    k.box(.38, .04, 0, .74, .15, 2.75, 'c:violet', 'flr')
    k.box(d + .62, .04, 0, d + .78, .15, 2.75, 'c:violet', 'flr')
    a, b = d + .78, W - .38
    kick(a, b, .45, 'c:violet', .03, 'c:white')
    glazing(a, b, .51, 2.73, .05, 3, 'c:white')
    platform(a, b, .56, .22, .85, 'sh:gwhite')
    for i in range(5):                                    # 大骰子
        s, x = .22 + .05 * (i % 2), lerp(a + .4, b - .4, i / 4)
        with k.at(x, .5, .56, k.rng.uniform(-25, 25)):
            k.box(-s / 2, -s / 2, 0, s / 2, s / 2, s, ['sh:gred', 'sh:gwhite', 'sh:gblue', 'sh:gyellow', 'sh:ggreen'][i], 'fblrt', .025)
            for u, v in ((-.25, -.25), (.25, .25), (0, 0))[:1 + i % 3]:
                k.quad((u * s - .02, -s / 2 - .004, s / 2 + v * s - .02), (u * s + .02, -s / 2 - .004, s / 2 + v * s - .02), (u * s + .02, -s / 2 - .004, s / 2 + v * s + .02), (u * s - .02, -s / 2 - .004, s / 2 + v * s + .02), 'sh:gdark')
    awning(.25, W - .25, 2.95, .85, .36, 'c:violet', 'c:white')
    with k.at(W * .5, -.5, 3.4, 20, 0, 12):               # 门头大骰子
        k.box(-.5, -.5, 0, .5, .5, 1.0, 'c:white', 'fblrtd', .09)
        for u, v in ((-.25, .25), (.25, .25), (0, .5), (-.25, .75), (.25, .75)):
            with k.at(u, -.5, v, rx=90):
                k.lathe(0, 0, [(.09, 0), (.001, .02)], 'c:red' if v == .5 else 'c:navy', 10)
    vsign('v_board', W - .4, 4.3, 3.6, .24, .22, 'c:white', 'l:orange')
    zt = upper(W, H1, nf, 'balc', 'pl:lavender', 'c:white', 'c:white', 2, 2.0, d=.9, rail='glass', m=.5)
    stand(d + 2, -1.2, (0, 1), 'stand', 'student')
    return zt


# ---------------------------------------------------------------- 外圈楼的底层
def lobby(W, nf, wallp='pl:cream', tile='st:tilesand', trim='c:white', style='sash', acc='c:navy', at=None, **kw):
    """公寓门厅：门斗、信报箱、自行车位、花坛。"""
    c = W * (at or k.rng.choice([.3, .5, .7]))
    hs = [(c - 1.1, 0, 2.2, 2.7, .9)]
    for x in (c - 3.4, c + 3.4):
        if .9 < x - .8 and x + .8 < W - .5:
            hs.append((x - .8, 1.1, 1.6, 1.5, .14))
    wall(0, W, 0, H1, tile, hs, 'c:cream', cutz=(.6,))
    for x, z, w, h, r in hs[1:]:
        win(x, z, w, h, k.rng.choice(['blinds', 'sheer', 'cream']), 'c:white', .14, trim)
        for i in range(8):
            q = x + w * (i + .5) / 8
            k.box(q - .012, -.05, z, q + .012, -.03, z + h, acc, 'flr')
        for zz in (z + .15, z + h - .2):
            k.box(x - .05, -.06, zz, x + w + .05, 0, zz + .04, acc, 'flrtd')
    k.quad((c - 1.1, 0, .012), (c + 1.1, 0, .012), (c + 1.1, .9, .012), (c - 1.1, .9, .012), 'd:floortile')
    k.quad((c - 1.1, .9, 0), (c + 1.1, .9, 0), (c + 1.1, .9, 2.7), (c - 1.1, .9, 2.7), 'sh:gcream')
    leaf(c - .1, c + .95, .03, 2.25, .84, acc, .05, .09, .2, 'c:steel', c + .02, both=False)
    k.box(c - .95, .74, .95, c - .22, .9, 1.65, {'f': 'd:meter', '*': 'c:steel'}, 'flrtd', .01)
    canopy(c - 1.5, c + 1.5, 2.78, .85, trim, .14)
    for s in (-1, 1):
        planter(c + s * 1.75 - .45, c + s * 1.75 + .45, -.36, 0, .4, .45, 'c:gray2', 'bush', .5)
    band(-.02, W + .02, H1 - .1, .16, .1, trim)
    k.lamp(c, -.5, 2.6, '#FFE9C8', 5, 'street')
    for s in (-1, 1):                                     # 住户的自行车和花盆，顺着墙停
        x = c + s * 5.2
        if 1.2 < x < W - 1.2:
            prop('bike_a' if s > 0 else 'pots', x, -.42, face=(1, 0) if s > 0 else (0, -1))
    return upper(W, H1, nf, style, wallp, trim, 'c:white', **kw)


def garage(W, nf, wallp='pl:bluegray', trim='c:white', style='ribbon', acc='c:teal', **kw):
    """卷帘车库加侧门。"""
    n = 2 if W > 12 else 1
    g = (W * .5 - .7 * (n - 1)) / n
    hs = [(.8 + i * (g + .7), 0, g, 2.7, .12) for i in range(n)]
    wall(0, W, 0, H1, wallp, hs, 'c:gray2')
    k.box(0, -.04, 0, .75, 0, .4, 'c:gray3', 'flrt', .012)
    k.box(.85 + W * .5, -.04, 0, W, 0, .4, 'c:gray3', 'flrt', .012)
    for a, _, w, _, _ in hs:
        shutter(a, a + w, 2.4, .1)
        k.box(a - .1, -.1, 2.72, a + w + .1, 0, 2.84, trim, 'flrtd', .015)
    if n == 2:                                            # 两扇门中间的墙垛：防撞条、壁灯
        a = .8 + g + .35
        k.box(a - .3, -.05, 0, a + .3, 0, .9, 'c:yellow', 'flrt', .015)
        walllamp(a, 1.95, rng=4)
    x = .8 + W * .5 + 1.1
    q = x + 2.75
    if q + 1.2 < W:
        prop(k.rng.choice(['vending_a', 'vending_b']), q + .6, -.46)
    if q + 2.9 < W:
        poster(k.rng.choice(['p_fes', 'p_job', 'p_movie', 'p_live']), q + 1.9, 1.1, .82)
        prop('planter', q + 1.95, -.32)
    if x < W - .7:
        k.box(x - .6, -.05, 0, x + .6, 0, 2.3, 'c:gray2', 'flrt', .01)
        k.quad((x - .48, -.06, .02), (x + .48, -.06, .02), (x + .48, -.06, 2.2), (x - .48, -.06, 2.2), 'd:door_steel')
        k.rod((x + .36, -.12, 1.0), (x + .36, -.12, 1.18), .014, 'c:steel', 5, '01')
        canopy(x - .8, x + .8, 2.5, .7, trim, .1, lights=1)
        walllamp(x + .85, 1.95, rng=4)
    if x + 1.8 < W:
        elecbox(x + 1.5, .7)
        meter(x + 2.1, 1.1) if x + 2.4 < W else None
    band(-.02, W + .02, H1 - .1, .16, .1, trim)
    return upper(W, H1, nf, style, wallp, trim, 'c:white', accent=acc, **kw)


def office(W, nf, wallp='pl:white', trim='c:white', style='curtain', acc='c:sky', **kw):
    """办公楼底层：柱廊、整面玻璃。"""
    n = max(2, int(W / 4.2))
    wall(0, W, 3.0, H1, wallp)
    k.quad((0, 0, 3.0), (0, .8, 3.0), (W, .8, 3.0), (W, 0, 3.0), 'c:cream')
    k.quad((0, 0, .012), (W, 0, .012), (W, .8, .012), (0, .8, .012), 'd:floortile')
    for i in range(n + 1):
        x = lerp(.25, W - .25, i / n)
        k.box(x - .25, 0, 0, x + .25, .5, 3.0, 'st:stone', 'fblr')
        k.box(x - .28, -.03, 0, x + .28, .5, .35, 'c:gray3', 'flrt', .015)
    for i in range(n):
        a, b = lerp(.25, W - .25, i / n) + .05, lerp(.25, W - .25, (i + 1) / n) - .05
        k.quad((a, .84, 0), (b, .84, 0), (b, .84, 3.0), (a, .84, 3.0), 'w:office' if i % 2 else 'w:blinds')
        ring4(a, .03, b, 2.98, .06, .72, .8, 'c:gray3')
        k.box((a + b) / 2 - .03, .72, .06, (a + b) / 2 + .03, .8, 2.95, 'c:gray3', 'flr')
    band(-.02, W + .02, H1 - .12, .2, .16, trim, .02)
    k.lamp(W * .5, -.4, 2.7, '#EAF2FF', 6, 'street')
    return upper(W, H1, nf, style, wallp, trim, 'c:gray3', accent=acc, **kw)
