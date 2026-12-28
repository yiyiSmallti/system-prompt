# -*- coding: utf-8 -*-
"""换季 WARDROBE：米白、珊瑚、浅粉、黄铜；成衣挂了一圈，头顶飘着四季的花瓣和叶子。"""
import math
import random

import clothes as C
from kit import (G, Tile, archpoly, arcpts, ball, box, card, cyl, disc, floor, frame, lathe, lerp, loft, prism, rrect, sheet, rpanel, slab, smooth_path, soft, text3d, tube, wall)
from paint import al, cool, fontpath, hx, mat, mix, rgb, tone
from props import (Kit, L_FLOWER, L_LONG, L_OLIVE, board, casing, curtain, door_jamb, jar, leafcard, outside, pic, plant, pothos, shell, slide_doors, spot, track, trim, window)

sin, cos, pi, tau = math.sin, math.cos, math.pi, math.tau
CREAM, CORAL, CORAL_D, BLUSH, BRASS, INK = '#FFF8EE', '#F28B78', '#DF6F5E', '#FBD5C9', '#E0B870', '#5E4650'
# 布料色
CO, PK, CR, SA, SK, BT, LV, DN, CM, NV, WH, RS, MT = '#F08C7A', '#F9C3BC', '#FFF3E0', '#A9C4A0', '#A9CBE6', '#FBDD8E', '#C9B8E4', '#7D9CC6', '#D9B084', '#55648F', '#FFFDF8', '#E46A62', '#BFE0D2'
X0, X1, D, H = -5.5, 5.5, 8.0, 3.4
LOOK = {'day': dict(Ambient=(1.0, .985, .975), LampAmt=.16), 'night': dict(Ambient=(.21, .17, .25), LampAmt=1.0, Glow=.6)}


def build():
    K = Kit('boutique', 'Boutique', '换季 WARDROBE', 909)
    b, r, sw = K.b, K.r, K.sw
    mat('M_Boutique_Props', 'opaque', '#FFFFFF', '#E3CDD3', tex='boutique_atlas.png')
    mat('M_Boutique_Sign', 'sign', '#FFFFFF', '#FBEEEA', tex='boutique_glow.png', night=1.0)
    mat('M_Boutique_Lamp', 'lamp', '#FFF9EC', '#FBEBDE', tex='boutique_glow.png', night=2.0)
    mat('M_Boutique_Floor', 'ground', '#FFFBF4', '#DCC8CE', tex='terrazzo.png')
    mat('M_Boutique_Oak', 'opaque', '#EFD0A4', '#D2AC94', tex='wood.png')
    mat('M_Boutique_Plaster', 'opaque', '#FFF7EB', '#F1DFD6', tex='plaster.png')
    mat('M_Boutique_Blush', 'opaque', '#FCD8CB', '#F0BFB3', tex='plaster.png')
    mat('M_Boutique_Coral', 'opaque', '#F3917D', '#DE7C70', tex='plaster.png')
    K.WO = Tile('M_Boutique_Oak', 1.4)
    K.PL = Tile('M_Boutique_Plaster', 3.0, grain='none', jit=False)
    K.BL = Tile('M_Boutique_Blush', 3.0, grain='none', jit=False)
    K.CL = Tile('M_Boutique_Coral', 3.0, grain='none', jit=False)
    K.GLS = Tile('M_Glass', 1, 1, jit=False)
    K.cr, K.bl, K.co, K.cod = sw(CREAM), sw(BLUSH, hi='#FFF0EA'), sw(CORAL, hi='#FFD0C4'), sw(CORAL_D, hi='#F7A898')
    K.brass, K.ink = sw(BRASS, hi='#FFF3CC'), sw(INK, hi='#9A7E88')
    K.BULB = K.S.sw('#FFF4DC', k=.03, mat='M_Boutique_Lamp')
    K.LED = K.S.sw('#FFEBD2', k=.02)
    house(K)
    fitting(K)
    counter(K)
    railwall(K)
    nichewall(K)
    centre(K)
    racks(K)
    corner(K)
    fronts(K)
    above(K)
    layout(K)
    return K


# ------------------------------------------------------------------ 房子

def house(K):
    b, r = K.b, K.r
    door, w1, w2 = (-1.0, 1.0, 0, 2.52), (-4.90, -1.46, .25, 2.62), (1.46, 4.90, .25, 2.62)
    with b.bright(0.55):
        shell(K, X0, X1, D, H, [door, w1, w2], lambda n: [(0, H, K.PL)], K.BL, floor_paint=Tile('M_Boutique_Floor', 1.7, world=True, jit=False), fstep=.62, step=.8)
    outside(K, X0, X1, H, K.cell('pave', 200, 90, paving))
    for q in (door, w1, w2):
        casing(K, *q, K.WO, w=.07, sill=False)
    door_jamb(K, door[0], door[1], door[3], K.WO, sill=K.brass)
    b.put(box(1.90, .11, .10, .010), K.brass, 0, 0, 2.37)
    slide_doors(K, .949, 2.37, K.brass, K.GLS, bottom=.11, top=.09, stile=.055, handle='bar', hp=K.brass, sec=.8, travel=.86)
    sk = K.cell('autodoor', 96, 96, autodoor)
    for n, s in (('A_DoorL', -1), ('A_DoorR', 1)):
        with b.into(n):
            c = arcpts(0, 0, .085, 0, 360, 16)[:-1]
            b.put(prism(c, .018, 0, back=True), {'f': sk, 'k': sk, '*': K.cr}, s * .47, -.009, 1.50)
    r.door('boutique', '出门', 0, 0, 180, 1.8)
    for q in (w1, w2):
        window(K, *q, K.brass, K.GLS, cols=3, t=.045)
    for p, q in (((X0, .1), (X0, 6.62)), ((X1, D), (X1, .1)), ((X1, .1), (4.97, .1)), ((1.39, .1), (1.07, .1)), ((-1.07, .1), (-1.39, .1)), ((-4.97, .1), (X0, .1)), ((-2.54, D), (X1, D))):
        trim(b, p, q, 0, .018, .12, K.WO, .006)


def paving(c):
    c.rect(0, 0, c.w, c.h, '#CDBFC0')
    rg = random.Random(5)
    for j in range(5):
        for i in range(-1, 9):
            x = i * 25 + (12 if j % 2 else 0)
            c.panel(x + 1, j * 18 + 1, x + 24, j * 18 + 17, tone(rg.choice(['#EFE3DA', '#E7D8D2', '#F2E9E0']), rg.uniform(-.02, .02)), 2)


def autodoor(c):
    w = c.w
    c.rect(0, 0, w, w, CORAL)
    c.ell(w / 2, w / 2, w * .42, None, None, '#FFFFFF', 2)
    c.text(w / 2, w * .44, '自动门', 'kuaile', 21, '#FFFFFF')
    for k in (-1, 1):
        c.poly([(w * (.5 + k * .30), w * .68), (w * (.5 + k * .17), w * .60), (w * (.5 + k * .17), w * .76)], '#FFFFFF')


# ------------------------------------------------------------------ 试衣间

def comb(W, z0, z1, arches, n=10):
    """一面墙，下边开几个拱：arches = [(中心, 宽, 高)]，返回逆时针轮廓。"""
    P = [(-W / 2, z0)]
    for cx, w, h in arches:
        a = arcpts(cx, z0 + h - w / 2, w / 2, 180, 0, n)
        P += [(cx - w / 2, z0)] + a + [(cx + w / 2, z0)]
    return P + [(W / 2, z0), (W / 2, z1), (-W / 2, z1)]


def fitting(K):
    b, r, sw, WO = K.b, K.r, K.sw, K.WO
    W, dp = 2.95, .12
    with b.at(-4.02, 6.62, 0, face=180, name='试衣间'):
        A = [(-.72, 1.06, 2.34), (.72, 1.06, 2.34)]
        with b.bright(.6):
            b.put(prism(comb(W, 0, H, A, 10), dp, .012), {'f': K.PL, 'bev': K.PL, '*': K.BL})
        # 拱口描一圈黄铜细边
        for cx, w, h in A:
            P = [(cx - w / 2 + .004, -.004, .01)] + [(x, -.004, z) for x, z in arcpts(cx, h - w / 2, w / 2 - .004, 180, 0, 12)] + [(cx + w / 2 - .004, -.004, .01)]
            b.put(tube(P, .011, 5, False, up=(0, 1, 0)), K.brass)
        yb = D - 6.62
        b.put(box(.10, yb - dp, H, 0, 'bt', n=(1, 2, 4)), {'r': K.PL, '*': K.BL}, W / 2 - .05, (yb + dp) / 2, 0)
        b.put(box(.06, yb - dp, H, 0, 'btk', n=(1, 2, 4)), K.BL, 0, (yb + dp) / 2, 0)
        for s in (-1, 1):
            b.put(box(1.34, .008, H, 0, 'kbtlr', n=(2, 1, 4)), K.BL, s * .70, yb - .005, 0)
        # 帘杆和珊瑚布帘
        cl = K.cell('curtain', 150, 190, curtainart)
        for s in (-1, 1):
            b.put(tube([(s * .04, dp + .10, 2.46), (s * 1.36, dp + .10, 2.46)], .013, 6, False), K.brass)
        curtain(K, 1.20, 2.415, cl, 9, .036, -.72, dp + .10, .04, rows=4, gather=.8, seg=4, two=False)
        # 右间：帘子收到一边，用黄铜钩拦住
        with b.at(.20, dp + .10, .05):
            def f(u, v):
                z = v * 2.40
                k = .26 + .20 * abs(z - 1.05) ** .8 if z > 1.05 else .26 + .12 * (1.05 - z)
                a = u * 5 * tau
                return ((u - .5) * k + .02, (.030 + .03 * k) * sin(a), z)
            b.put(sheet(f, 20, 5, two=True), cl, sway=lambda x, y, z: (1 - z / 2.4) * .5)
            b.put(tube([(sin(tau * i / 10) * .125 + .02, -cos(tau * i / 10) * .050, 1.05) for i in range(10)], .012, 5, closed=True, up=(0, 0, 1)), K.brass)
        # 右间里：镜子、灯、圆凳、挂钩上的裙子
        with b.at(.76, yb - .010, 0):
            archmirror(K, .52, 1.62, .34, 'mirror_s')
            b.put(ball(.055, seg=10, rows=6), K.BULB, 0, -.085, 2.16)
            b.put(cyl(.030, .055, 9, .004), K.brass, 0, 0, 2.16, rx=90)
        with b.at(1.12, .98, 0, name='圆凳'):
            stool(K, .17, .43)
        b.put(tube([(0, 0, 0), (0, -.05, 0), (0, -.07, .025)], .006, 5), K.brass, .031, .72, 1.88, rz=90)
        with b.at(.075, .72, 1.82, face=90):
            C.garment(K, 'dress', CO, CR, 'floral', lod=True)
        # 字、门牌、须知
        fp = fontpath('xiaowei')
        b.put(text3d('试衣间', fp[0], .21, .028, num=fp[1], steps=1, gap=.05, tol=.022), K.co, 0, -.028, 2.73)
        fs = fontpath('sansb')
        b.put(text3d('FITTING ROOM', fs[0], .062, .010, num=fs[1], steps=1, gap=.018, tol=.03), K.brass, 0, -.010, 2.60)
        for i, s in enumerate((-1, 1)):
            q = K.cell(f'no{i}', 60, 60, lambda c, i=i: [c.rect(0, 0, 60, 60, CORAL), c.text(30, 29, '一二'[i], 'xiaowei', 34, '#FFFFFF')])
            b.put(prism(arcpts(0, 0, .072, 0, 360, 14)[:-1], .014, .003), {'f': q, '*': K.brass}, s * 1.362, -.014, 1.66)
        b.put(box(.27, .012, .36, .004, 'k'), {'f': K.cell('fitnote', 118, 158, fitnote), '*': K.brass}, 0, -.006, 1.30)
        with b.at(W / 2, (yb + dp) / 2 - .05, 0, face=90, name='搭配卡'):
            for i, (x, z, w, h) in enumerate(((-.30, 1.62, .40, .54), (.18, 1.78, .34, .34), (.18, 1.36, .34, .34))):
                pic(K, K.cell('look%d' % i, int(w * 400), int(h * 400), lambda c, i=i: lookcard(c, i)), w, h, K.brass, x, z, 0, f=.016, d=.022)
        for x, w in ((-1.363, .225), (0, .38), (1.363, .225)):
            r.col(w, dp, H, x, dp / 2)
        r.col(1.06, .06, 2.4, -.72, dp + .06)
        r.col(.10, yb - dp, H, W / 2 - .05, (yb + dp) / 2)
        r.col(.06, yb - dp, H, 0, (yb + dp) / 2)
        r.col(.34, .34, .44, 1.12, .98)
        r.spot('boutique_fitting', 'look', '试衣间', .72, -.55, 0)
        r.lamp(.76, yb - .35, 2.1, '#FFE6CE', 2.2, 'indoor')


def stool(K, rr, h):
    b = K.b
    b.put(lathe([(rr * .80, 0), (rr * .82, .02), (rr * .62, .04), (rr * .62, h - .11), (rr * .92, h - .09)], 16, crease=40), K.brass)
    b.put(lathe([(rr * .95, h - .09), (rr * 1.02, h - .06), (rr, h - .02), (rr * .88, h), (0, h + .004)], 16, crease=80), K.co)


def curtainart(c):
    w, h = c.w, c.h
    c.vgrad(0, 0, w, h, '#F6A08E', '#EE8370')
    with c.soft(2.5):
        for i in range(15):
            c.rect(i * w / 15, 0, i * w / 15 + 3, h, al('#C95A50', .26))
    c.rect(0, h * .93, w, h * .945, al('#FFE6DC', .9))
    c.rect(0, h * .955, w, h * .96, al('#FFE6DC', .7))


def fitnote(c):
    w, h = c.w, c.h
    c.rect(0, 0, w, h, CREAM)
    c.rect(4, 4, w - 4, h - 4, None, 2, CORAL, 1.4)
    hangermark(c, w / 2, 28, 22, CORAL)
    for i, t in enumerate(('一次最多带五件', '帘子拉到头', '尺码不对喊一声')):
        c.text(w / 2, 62 + i * 27, t, 'kuaile', 14.5, INK, maxw=w - 16)
    c.text(w / 2, h - 13, 'TRY IT ON', 'sansb', 7.5, CORAL)


def hangermark(c, x, y, s, col, w=2.6):
    c.line(c.curve([(x - s * .10, y - s * .42), (x + s * .10, y - s * .52), (x + s * .12, y - s * .28), (x, y - s * .14)]), col, w)
    c.line([(x, y - s * .14), (x + s * .8, y + s * .32), (x - s * .8, y + s * .32), (x, y - s * .14)], col, w)


def archmirror(K, w, h, z, key):
    """拱形镜：黄铜圆管边，镜面是手绘的店内倒影。"""
    b = K.b
    b.put(prism(archpoly(w, h, 14), .012, 0), {'f': K.cell(key, int(200 * w / .9), int(200 * h / .9), mirrorart), '*': K.brass}, 0, -.012, z)
    P = [(x, -.014, zz + z) for x, zz in archpoly(w, h, 14)]
    b.put(tube(P, .016, 6, closed=True, up=(0, 1, 0)), K.brass)


def mirrorart(c):
    """镜里的店：门窗、挂衣杆、圆桌、球灯，外加两道斜光。"""
    w, h = c.w, c.h
    hz = h * .56
    c.vgrad(0, 0, w, hz + h * .10, '#FFF6EA', '#F6E6DC')
    c.vgrad(0, hz + h * .10, w, h, '#EADAD2', '#F7ECE2')
    c.poly([(0, 0), (w * .16, h * .10), (w * .84, h * .10), (w, 0)], '#F4E3DC')
    rg = random.Random(3)
    for i in range(46):
        y = hz + h * (.11 + .33 * rg.random() ** .7)
        c.ell(rg.uniform(0, w), y, 1 + (y - hz) / h * 6, .6 + (y - hz) / h * 3, rg.choice(['#F2A493', '#E8C98E', '#C9BFC6', '#F7CFC3']))
    # 门和两扇窗
    for x0, x1 in ((.02, .30), (.36, .64), (.70, .98)):
        c.rect(w * x0, h * .24, w * x1, hz + h * .10, '#E0B870', 1)
        c.vgrad(w * x0 + 3, h * .24 + 3, w * x1 - 3, hz + h * .09, '#CBE6F6', '#FBE3E8')
        c.line([(w * (x0 + x1) / 2, h * .24), (w * (x0 + x1) / 2, hz + h * .10)], '#E0B870', 2)
    # 左边挂衣墙、右边拱龛
    for i, col in enumerate((CO, BT, SK, PK, SA, LV)):
        x = w * (.015 + i * .034)
        c.poly([(x, h * .40), (x + 7, h * .40), (x + 9, h * (.60 + .01 * i)), (x - 2, h * (.61 + .01 * i))], col)
    c.line([(0, h * .39), (w * .22, h * .405)], '#D9AE62', 2)
    for i in range(2):
        x = w * (.80 + i * .12)
        c.rect(x, h * .40, x + w * .09, h * .66, '#F4B9AA', 6)
        for k in range(3):
            c.line([(x, h * (.46 + k * .06)), (x + w * .09, h * (.46 + k * .06))], '#E8C598', 2)
            c.ell(x + w * .045, h * (.45 + k * .06), 4, 3, (CO, SA, BT)[(i + k) % 3])
    # 圆桌
    c.ell(w * .5, h * .74, w * .20, h * .022, '#D9B383')
    c.ell(w * .5, h * .735, w * .20, h * .021, '#F1D6AC')
    c.rect(w * .47, h * .74, w * .53, h * .82, '#F6CDC0')
    for i, col in enumerate((CO, CR, SK, PK, BT)):
        c.rect(w * (.36 + (i % 3) * .10), h * (.722 - (i // 3) * .012), w * (.44 + (i % 3) * .10), h * (.735 - (i // 3) * .012), col, 2)
    for x, y, q in ((.24, .15, 7), (.50, .19, 5), (.76, .15, 7)):
        c.line([(w * x, 0), (w * x, h * y)], '#D8B98A', 1.2)
        c.ell(w * x, h * y + q, q, None, '#FFFBE8')
    with c.soft(1.2):
        for x, ww in ((.04, .13), (.24, .04), (.66, .09)):
            c.poly([(w * x, h), (w * (x + ww), h), (w * (x + ww + .55), 0), (w * (x + .55), 0)], al('#FFFFFF', .30))
    c.vgrad(0, 0, w * .03, h, '#FFFFFF', '#F3DCD6')


def lookcard(c, i):
    """搭配卡：色块底加一件衣服的剪影。"""
    w, h = c.w, c.h
    bg, fg, ac = ((BLUSH, CORAL, '#FFF8EE'), ('#CFE0D0', '#FFF3E0', CORAL), ('#FBE7B4', '#7D9CC6', '#FFF8EE'))[i]
    c.rect(0, 0, w, h, bg)
    c.ell(w * .5, h * .50, w * .36, None, ac)
    x, y = w * .5, h * .5
    s_ = min(w, h) / 136
    if i == 0:
        P = [(-12, -56), (12, -56), (18, -34), (11, -10), (34, 52), (0, 58), (-34, 52), (-11, -10), (-18, -34)]
    elif i == 1:
        P = [(-14, -38), (14, -38), (40, -18), (32, 2), (22, -6), (22, 40), (-22, 40), (-22, -6), (-32, 2), (-40, -18)]
    else:
        P = [(-20, -42), (20, -42), (26, 42), (5, 42), (0, -10), (-5, 42), (-26, 42)]
    c.poly([(x + p * s_, y + q * s_) for p, q in P], fg)
    c.poly([(x + p * s_ * .2, y + q * s_ * .2 - 30 * s_) for p, q in P], al('#FFFFFF', .35))


# ------------------------------------------------------------------ 收银台和标志墙

def fluted_plan(w, d, r, pitch, amp):
    """台面轮廓：正面和两个圆角起竖棱，背面平直。返回逆时针点列。"""
    base = arcpts(-w / 2 + r, -d / 2 + r, r, 180, 270, 24)[:-1] + [(lerp(-w / 2 + r, w / 2 - r, i / 80), -d / 2) for i in range(81)][:-1] + arcpts(w / 2 - r, -d / 2 + r, r, 270, 360, 24)
    ln = [0]
    for i in range(1, len(base)):
        ln.append(ln[-1] + math.dist(base[i], base[i - 1]))
    n = round(ln[-1] / pitch)
    out = []
    j = 0
    for i in range(n * 3 + 1):
        s = ln[-1] * i / (n * 3)
        while j < len(ln) - 2 and ln[j + 1] < s:
            j += 1
        t = (s - ln[j]) / max(1e-9, ln[j + 1] - ln[j])
        p = [lerp(base[j][k], base[j + 1][k], t) for k in (0, 1)]
        q0, q1 = base[max(0, j - 1)], base[min(len(base) - 1, j + 2)]
        tx, ty = q1[0] - q0[0], q1[1] - q0[1]
        l = math.hypot(tx, ty)
        a = 0 if i % 3 == 0 else amp
        out.append((p[0] + ty / l * a, p[1] - tx / l * a))
    return out + [(w / 2, d / 2), (-w / 2, d / 2)]


def counter(K):
    b, r, sw, WO = K.b, K.r, K.sw, K.WO
    fp, fs = fontpath('xiaowei'), fontpath('sansb')
    # 珊瑚拱：标志和两层搁板
    with b.at(.30, D, 0, name='标志墙'):
        Wa, Ha = 3.5, 3.12
        b.put(prism(archpoly(Wa, Ha, 20), .05, .010), K.CL, 0, -.05, 0)
        P = [(-Wa / 2 - .035, -.012, .12)] + [(x, -.012, z) for x, z in arcpts(0, Ha - Wa / 2, Wa / 2 + .035, 180, 0, 20)] + [(Wa / 2 + .035, -.012, .12)]
        b.put(tube(P, .012, 5, False, up=(0, 1, 0)), K.brass)
        b.put(text3d('换季', fp[0], .62, .055, num=fp[1], steps=2, gap=.06, tol=.014), {'f': K.S.sw('#FFFBF2', k=.02), '*': K.brass}, 0, -.103, 2.14)
        b.put(text3d('WARDROBE', fs[0], .135, .025, num=fs[1], steps=2, gap=.10, tol=.03), {'f': K.S.sw('#FFFBF2', k=.02), '*': K.brass}, 0, -.080, 1.94)
        for j, z in enumerate((1.12, 1.56)):
            b.put(box(2.9, .26, .032, .008, 'k', n=(4, 1, 1)), WO, 0, -.18, z)
            b.put(box(2.7, .018, .008, 0, 't'), K.LED, 0, -.27, z - .008)
            for s in (-1, 1):
                b.put(tube([(s * 1.1, -.05, z - .10), (s * 1.1, -.20, z)], .008, 5), K.brass)
        z = 1.152
        for i, (x, h, col) in enumerate(((-1.22, .30, CREAM), (-.96, .24, CORAL), (-.72, .30, BLUSH), (.98, .26, CREAM), (1.24, .32, CORAL))):
            with b.at(x, -.18, z, face=180 + (i % 3 - 1) * 9):
                paperbag(K, .20, h, .10, col)
        for i in range(3):
            shoebox(K, -.32, -.18, z + i * .115, (CREAM, BLUSH, '#CFE0D0')[i], 3 - i * 4)
        for i in range(2):
            shoebox(K, .06, -.18, z + i * .115, (CORAL, CREAM)[i], -4 + i * 7)
        with b.at(.46, -.18, z):
            C.folded(K, [PK, CR, SA, BT], .30, .22, .046, 3)
        z = 1.592
        shoebox(K, -1.16, -.18, z, '#CFE0D0', 2)
        shoebox(K, -1.16, -.18, z + .115, CREAM, -5)
        ribbon(K, -.80, -.18, z)
        with b.at(-.38, -.18, z):
            C.folded(K, [SK, CR, CO], .30, .22, .046, 5)
        ribbon(K, .02, -.17, z, BT)
        ribbon(K, .20, -.19, z, CO)
        shoebox(K, .62, -.18, z, BLUSH, 4)
        shoebox(K, .62, -.18, z + .115, CORAL, -3)
        pothos(K, 1.16, -.18, z, n=5, L=.5, seed=6, potc='#FFF8EE', r=.075)
        r.col(3.0, .34, 2.4, 0, -.17)
    # 竖棱收银台
    with b.at(.30, 6.28, 0, name='收银台'):
        W, dd = 3.0, .62
        b.put(slab(fluted_plan(W - .06, dd - .05, .26, .072, .018), .90, 0, crease=30), {'t': False, '*': K.bl}, 0, 0, .09)
        b.put(slab(rrect(W - .16, dd - .14, .22, 5), .09, 0), {'t': False, '*': K.brass})
        b.put(slab(rrect(W + .04, dd + .05, .30, 6), .045, .010, bottom=True), {'t': WO, '*': WO}, 0, 0, .99)
        b.put(tube([(x, y, .985) for x, y in rrect(W + .01, dd + .02, .29, 5)], .010, 5, closed=True, up=(0, 0, 1)), K.brass)
        z = 1.035
        r.col(W + .04, dd + .05, 1.06)
        # 收银平板、刷卡器
        with b.at(-.30, .06, z, face=0, name='收银平板'):
            b.put(slab(rrect(.20, .16, .03, 3), .014, .003), K.cr)
            b.put(tube([(0, .02, .01), (0, .03, .12)], .014, 8, False), K.brass)
            with b.at(0, .0, .08, rx=-22):
                b.put(box(.30, .016, .21, .006), {'f': K.glow('pos', 150, 104, posart), '*': K.cr})
        with b.at(.10, -.12, z, face=180, name='刷卡器'):
            b.put(prism([(-.045, 0), (.045, 0), (.045, .13), (-.045, .13)], .028, .005, back=True), {'f': K.cell('reader', 60, 86, reader), '*': K.ink}, 0, 0, 0, rx=-52)
        with b.at(1.14, .05, z, name='郁金香'):
            tulips(K)
        with b.at(.58, -.06, z, face=172, name='饰品盘'):
            b.put(slab(rrect(.30, .17, .05, 4), .014, .004), K.bl)
            for i, (x, y) in enumerate(((-.09, .02), (.0, -.03), (.08, .03))):
                b.put(tube([(sin(tau * q / 8) * .020, -cos(tau * q / 8) * .020, .003) for q in range(8)], .0035, 3, closed=True, up=(0, 0, 1)), K.brass, x, y, .016)
            b.put(ball(.010, seg=6, rows=4), sw('#FFFDF8'), .02, .045, .024)
            b.put(ball(.010, seg=6, rows=4), sw('#A9D4E8'), -.03, .045, .024)
        with b.at(-1.08, -.02, z, face=195, name='纸袋'):
            paperbag(K, .24, .30, .12, CORAL)
        with b.at(-.72, -.13, z, face=186, name='立牌'):
            b.put(prism([(-.11, 0), (.11, 0), (.11, .15), (-.11, .15)], .008, .002, back=True), {'f': K.cell('altercard', 132, 90, altercard), '*': K.cr}, rx=-12)
    r.spot('boutique_counter', 'shop', '收银台', .30, 5.45, 0)
    r.stand(.42, 7.05, 180, 'work', 'staff')
    r.lamp(.30, 7.3, 2.35, '#FFE3C8', 3.6, 'indoor')


def paperbag(K, w, h, d, col):
    b, sw = K.b, K.sw
    light = sum(rgb(col)[:3]) > 600
    t = CORAL_D if light else '#FFFFFF'

    def art(c):
        c.vgrad(0, 0, c.w, c.h, tone(col, .02), tone(col, -.02))
        hangermark(c, c.w / 2, c.h * .36, 24, t, 2.4)
        c.text(c.w / 2, c.h * .66, '换季', 'xiaowei', 22, t)
        c.text(c.w / 2, c.h * .84, 'WARDROBE', 'sansb', 7, t)
    q = K.cell('pbag_' + col, 84, 104, art)
    b.put(box(w, d, h, .004, 'b'), {'f': q, 'k': q, 't': sw(tone(col, -.16)).flat(.4), '*': sw(tone(col, -.03))})
    for y in (-d * .32, d * .32):
        b.put(tube(smooth_path([(-w * .24, y, h - .01), (-w * .20, y, h + .075), (0, y, h + .10), (w * .20, y, h + .075), (w * .24, y, h - .01)], 2), .0042, 3, False), sw(t))


def shoebox(K, x, y, z, col, rz=0):
    b, sw = K.b, K.sw

    def art(c):
        c.rect(0, 0, c.w, c.h, tone(col, -.01))
        c.rect(c.w * .28, c.h * .28, c.w * .72, c.h * .74, CREAM, 2)
        c.text(c.w / 2, c.h * .51, '换季', 'xiaowei', 13, CORAL_D)
    b.put(box(.30, .19, .080, .003, 'bt'), {'f': K.cell('sbox_' + col, 80, 26, art), '*': sw(col)}, x, y, z, rz=rz)
    b.put(box(.31, .20, .032, .004, 'b'), sw(tone(col, .03)), x, y, z + .078, rz=rz)


def ribbon(K, x, y, z, col=CORAL):
    b = K.b
    b.put(lathe([(.062, 0), (.062, .008), (.046, .010), (.046, .060), (.062, .062), (.062, .070), (.018, .070)], 14, crease=30, tags=['side', 'side', 'r', 'side', 'side', 'side']), {'r': K.sw(col), '*': K.cr}, x, y, z)


def posart(c):
    w, h = c.w, c.h
    c.rect(0, 0, w, h, '#FFF6EE')
    c.rect(0, 0, w, 20, CORAL)
    c.text(8, 10, '换季 · 收银', 'sansb', 10, '#FFFFFF', 'lm')
    for i, (n, p) in enumerate((('碎花连衣裙', 680), ('棉质衬衫', 420), ('草编帽', 260))):
        y = 32 + i * 14
        c.text(8, y, n, 'sansb', 9, INK, 'lm')
        c.text(w - 8, y, str(p), 'sansb', 9, INK, 'rm')
    c.line([(8, 72), (w - 8, 72)], '#E9CFC6', 1)
    c.text(8, 87, '合计', 'sansb', 11, INK, 'lm')
    c.text(w - 8, 87, '1360 token', 'sansb', 12, CORAL_D, 'rm')


def reader(c):
    w, h = c.w, c.h
    c.rect(0, 0, w, h, '#5A4A58')
    c.rect(7, 7, w - 7, 30, '#DDF3E6', 2)
    c.text(w / 2, 18.5, '请刷卡', 'sansb', 9, '#3E5A4C')
    for i in range(12):
        c.rect(9 + (i % 3) * 15, 37 + (i // 3) * 11, 20 + (i % 3) * 15, 45 + (i // 3) * 11, ('#EDE3E8', '#EDE3E8', '#EDE3E8')[i % 3] if i < 9 else ('#F28B78', '#FBDD8E', '#A9D9B0')[i % 3], 2)


def altercard(c):
    w, h = c.w, c.h
    c.rect(0, 0, w, h, CREAM)
    c.rect(4, 4, w - 4, h - 4, None, 3, CORAL, 1.6)
    c.text(w / 2, 27, '改衣服务', 'kuaile', 22, CORAL_D)
    c.text(w / 2, 51, '裤脚 30 · 腰身 60', 'sansb', 10.5, INK)
    c.text(w / 2, 69, '当天取，不加急费', 'sansb', 9, '#9A7E88')


def tulips(K):
    b, sw = K.b, K.sw
    b.put(lathe([(.040, 0), (.058, .02), (.060, .10), (.040, .17), (.046, .19), (.034, .19)], 14, crease=55), sw('#FFFDF8', hi='#FFFFFF'))
    b.put(lathe([(.0605, .055), (.0615, .070)], 14), K.co)
    rg = random.Random(3)
    for i in range(7):
        a = tau * i / 7 + .3
        q = .03 if i % 2 else .11
        x, y, z = sin(a) * q * 1.15, -cos(a) * q * 1.15, .36 + rg.uniform(-.03, .05) - q * .4
        b.put(tube([(sin(a) * .015, -cos(a) * .015, .15), (x * .55, y * .55, .15 + (z - .15) * .6), (x, y, z)], .0048, 4, False), sw('#8DB37A'))
        col = (CORAL, '#F9C3BC', '#FBDD8E', '#F7A08F')[i % 4]
        b.put(lathe([(.006, 0), (.028, .020), (.022, .058), (.004, .050)], 6, crease=80), sw(col, hi='#FFF0E8'), x, y, z, rx=sin(i) * 8, ry=x * 90)
    for i in range(6):
        leafcard(b, L_LONG, .26, .055, 0, 0, .15, yaw=i * 60 + 20, up=66, droop=.5, sway=.4, nv=2)


# ------------------------------------------------------------------ 左墙：挂衣墙

LONGS = [('dress', CO, '#FFE9DF', 'floral'), ('dress', BT, CR, 'plain', 'buttons'), ('coat', CM, CR), ('dress', SK, '#FFFFFF', 'dot'), ('blazer', PK, WH), ('dress', WH, CO, 'dot'),
         ('coat', '#F6DCC2', CR), ('dress', SA, CR, 'plain', 'buttons'), ('blazer', DN, WH, 'pin')]
TOPS = [('tee', WH, NV, 'plain', 'whale'), ('shirt', SK, '#FFFFFF', 'pin'), ('knit', CO, CR, 'knit'), ('tee', WH, NV, 'stripe'), ('shirt', PK, WH), ('knit', CR, CR, 'knit', 'cardigan'),
        ('shirt', WH, CO, 'plaid'), ('tee', BT, CR, 'plain', 'sun'), ('hoodie', SA, WH, 'plain', '春'), ('knit', LV, CR, 'knit')]
SKIRTS = [('skirt', CO, '#FFFFFF', 'plaid'), ('skirt', CR), ('skirt', DN), ('skirt', SA, WH, 'plaid'), ('skirt', PK), ('skirt', BT), ('skirt', LV)]


def hangrow(K, items, x0, x1, y, z, face=270, tw=(6, 20), seed=1, lod=True, zoom=1.0):
    """沿局部 x 的横杆挂一排，衣服正面朝 face。"""
    rg = random.Random(seed)
    n = len(items)
    old, K.b.label = K.b.label, '成衣'
    for i, it in enumerate(items):
        x = lerp(x0, x1, (i + .5) / n) + rg.uniform(-.012, .012)
        with K.b.at(x, y, z - C.HOOK, face=face + rg.uniform(*tw)):
            C.garment(K, *it, lod=lod, zoom=zoom)
    K.b.label = old


def railwall(K):
    b, r, sw, WO = K.b, K.r, K.sw, K.WO
    with b.at(X0, 3.92, 0, face=90, name='挂衣墙'):
        W = 4.7
        o, i_ = rrect(W, 2.62, .34, 4, 0, 1.45), rrect(W - .11, 2.51, .285, 4, 0, 1.45)
        b.put(frame(o, i_, .055, .010), WO, 0, -.055, 0)
        with b.bright(.6):
            b.put(rpanel(W - .105, 2.515, .285, 10, 6), K.BL, 0, -.014, .1925)
        # 黄铜立杆、横杆
        for x in (-2.2, 0, 2.2):
            b.put(tube([(x, -.040, .22), (x, -.040, 2.66)], .012, 6, False), K.brass)
        for x0, x1, z in ((-2.2, 0, 1.84), (0, 2.2, 1.94), (0, 2.2, 1.06)):
            b.put(tube([(x0 + .01, -.36, z), (x1 - .01, -.36, z)], .012, 6), K.brass)
            for x in (x0, x1):
                k = .014 if x == x0 else -.014
                b.put(tube([(x + k, -.040, z - .10), (x + k, -.36, z)], .008, 5), K.brass)
                b.put(tube([(x + k, -.040, z), (x + k, -.36, z)], .008, 5), K.brass)
        hangrow(K, LONGS, -2.10, -.10, -.36, 1.84, seed=4, lod=2)
        hangrow(K, TOPS, .10, 2.10, -.36, 1.94, seed=5, lod=2)
        hangrow(K, SKIRTS, .12, 2.08, -.36, 1.06, seed=6, tw=(8, 24), lod=2)
        # 顶层搁板
        b.put(box(4.44, .38, .030, .008, 'k', n=(5, 1, 1)), WO, 0, -.21, 2.12)
        b.put(box(4.3, .018, .008, 0, 't'), K.LED, 0, -.37, 2.112)
        z = 2.15
        for x, cols, s in ((-1.90, [CO, PK, CR], 11), (-1.52, [SK, WH, NV], 12), (.36, [BT, CR, CM], 13), (1.88, [SA, MT, CR], 14)):
            with b.at(x, -.22, z):
                C.folded(K, cols, .32, .25, .055, s)
        for x, rr, h, col in ((-.98, .16, .17, BLUSH), (-.62, .135, .14, CREAM), (1.42, .15, .19, CORAL)):
            hatbox(K, x, -.21, z, rr, h, col)
        with b.at(-.24, -.21, z, face=192):
            C.bag(K, 'box', SA)
        with b.at(.88, -.21, z, face=172):
            C.bag(K, 'bucket', CO)
        # 矮地台
        b.put(box(4.42, .50, .20, .012, 'b', n=(6, 1, 1)), {'t': WO, '*': K.cr}, 0, -.28, 0)
        for i in range(4):
            x = -1.62 + i * 1.08
            b.put(box(.98, .012, .13, .006, 'k'), K.bl, x, -.536, .035)
            b.put(ball(.016, seg=6, rows=4), K.brass, x, -.552, .10)
        for i, (kind, col, x) in enumerate((('boot', '#B9805E', -1.90), ('sneaker', '#FFFDF8', -1.40), ('loafer', '#7A5246', -.90), ('pump', CO, -.40))):
            C.pair(K, kind, col, x, -.30, .20, 180 + (i % 3 - 1) * 7, alt=(None, CORAL, '#F2D08A', None)[i])
        for x, c1, c2 in ((.45, CREAM, CORAL), (1.10, BLUSH, CREAM), (1.75, '#CFE0D0', BLUSH)):
            shoebox(K, x, -.24, .20, c1, 3)
        # 说明牌
        for x, t, s, k in ((-1.1, '连衣裙 · 外套', 'DRESSES & COATS', 'rail1'), (1.1, '上衣 · 半裙', 'TOPS & SKIRTS', 'rail2')):
            b.put(box(.50, .010, .095, .003, 'k'), {'f': K.cell(k, 170, 32, lambda c, t=t, s=s: railsign(c, t, s)), '*': K.brass}, x, -.405, 2.075)
        r.col(W, .66, 2.76, 0, -.33)
    r.spot('boutique_rail_long', 'look', '连衣裙和外套', -4.25, 2.8, 270)
    r.spot('boutique_rail_tops', 'look', '上衣和半裙', -4.25, 5.0, 270)
    r.stand(-4.20, 3.5, 270, 'stand', 'adult')


def railsign(c, t, s):
    c.rect(0, 0, c.w, c.h, CREAM)
    c.text(8, c.h / 2, t, 'kuaile', 18, CORAL_D, 'lm')
    c.text(c.w - 6, c.h / 2 + 2, s, 'sansb', 6, '#B08E92', 'rm')


def hatbox(K, x, y, z, rr, h, col):
    b, sw = K.b, K.sw

    def art(c):
        c.rect(0, 0, c.w, c.h, col)
        for i in range(0, 24, 2):
            c.rect(i * c.w / 24, 0, (i + 1) * c.w / 24, c.h, al('#FFFFFF', .42))
    b.put(lathe([(rr, 0), (rr, h * .74)], 16), K.cell('hbox_' + col, 180, 30, art), x, y, z)
    b.put(cyl(rr * 1.04, h * .28, 16), sw(tone(col, .02)), x, y, z + h * .72)
    for s in (-1, 1):
        b.put(ball(.045, .020, .022, 7, 4), sw(CORAL_D if col != CORAL else CREAM), x + s * .036, y, z + h + .014, ry=s * 18)


# ------------------------------------------------------------------ 右墙：帽子、鞋、包

def nichewall(K):
    b, r, sw, WO = K.b, K.r, K.sw, K.WO
    W, dp, aw, ah, zb = 4.74, .40, 1.26, 2.34, .42
    cs = (-1.52, 0, 1.52)
    with b.at(X1, 4.05, 0, face=270, name='拱龛墙'), b.bright(.55):
        b.put(prism(comb(W, zb, H, [(c, aw, ah) for c in cs], 12), dp, .012), {'f': K.PL, 'bev': K.PL, '*': K.BL}, 0, -dp, 0)
        for c in cs:
            b.put(box(aw + .02, .006, ah + .01, 0, 'kblrt', n=(4, 1, 6)), K.BL, c, -.008, zb)
            P = [(c - aw / 2 + .004, -dp - .004, zb + .01)] + [(x, -dp - .004, z) for x, z in arcpts(c, zb + ah - aw / 2, aw / 2 - .004, 180, 0, 12)] + [(c + aw / 2 - .004, -dp - .004, zb + .01)]
            b.put(tube(P, .011, 5, False, up=(0, 1, 0)), K.brass)
        # 底柜
        b.put(box(W, dp + .04, .07, 0, 'bkt'), K.brass, 0, -(dp + .04) / 2 + .02, 0)
        b.put(box(W + .02, dp + .05, .325, .010, 'bk', n=(6, 1, 1)), {'t': WO, '*': K.cr}, 0, -(dp + .05) / 2, .07)
        b.put(box(W + .05, dp + .08, .028, .008, 'k', n=(6, 1, 1)), WO, 0, -(dp + .08) / 2, .394)
        for i in range(6):
            x = -W / 2 + (i + .5) * W / 6
            b.put(prism(rrect(W / 6 - .06, .235, .05, 3, 0, .118), .012), K.bl, x, -(dp + .05) - .012, .115)
            b.put(ball(.018, seg=6, rows=4), K.brass, x, -(dp + .05) - .022, .295)
        Z = (.95, 1.42, 1.89)
        for c in cs:
            for z in Z:
                w = aw - .006 if z < zb + ah - aw / 2 else 2 * math.sqrt((aw / 2) ** 2 - (z - (zb + ah - aw / 2)) ** 2) - .006
                b.put(box(w, dp - .05, .026, .005, 'k'), WO, c, -(dp - .05) / 2 - .01, z)
                b.put(box(w - .10, .016, .008, 0, 't'), K.LED, c, -dp + .075, z - .008)
        LV_ = (zb + .003, .976, 1.446, 1.916)
        ym = -.20
        # 帽子（靠门的一龛）
        C_ = cs[2]
        for z, row in ((LV_[3], (('wide', '#F3DDB0', CORAL), ('beret', CO, CREAM))), (LV_[2], (('bucket', SA, CREAM), ('boater', '#F6E3BC', NV), ('cap', PK, CORAL_D))),
                       (LV_[1], (('beret', NV, CREAM), ('cap', '#FFFDF8', CORAL), ('bucket', BT, CREAM)))):
            n = len(row)
            for i, (k, col, band) in enumerate(row):
                with b.at(C_ + (i - (n - 1) / 2) * (.40 if n == 3 else .52), ym, z, face=180 + (i - 1) * 8, name='帽子'):
                    h = C.hatstand(K, .10 if z > 1.9 else .13)
                    with b.at(0, 0, h + (.0 if k != 'cap' else -.015), k=.96 if n == 3 else 1.05):
                        C.hat(K, k, col, band)
        hatbox(K, C_ - .36, ym, LV_[0], .17, .19, CORAL)
        hatbox(K, C_ + .02, ym, LV_[0], .15, .16, CREAM)
        hatbox(K, C_ + .02, ym, LV_[0] + .185, .125, .13, BLUSH)
        hatbox(K, C_ + .38, ym, LV_[0], .165, .21, '#CFE0D0')
        # 鞋（中间）
        S_ = ((('sneaker', '#FFFDF8', CORAL), ('sneaker', BT, '#FFFFFF'), ('sneaker', SK, '#FFFFFF')), (('loafer', '#8A5A48', '#F2D08A'), ('loafer', CO, '#F2D08A'), ('loafer', NV, '#F2D08A')),
              (('pump', CO, CREAM), ('pump', '#F5D9C0', CORAL), ('sandal', SA, None)), (('boot', '#C08A62', CREAM), ('boot', '#5E4650', '#E0B870')))
        for z, row in zip(LV_, S_):
            n = len(row)
            for i, (k, col, alt) in enumerate(row):
                C.pair(K, k, col, (i - (n - 1) / 2) * .37, ym - .01, z, 180 + (i - 1) * 12 + (6 if z > 1 else -4), alt=alt)
        # 包（里面一龛）
        B_ = ((('tote', '#FFF3E0'), ('tote', CO)), (('box', CO), ('bucket', CM), ('box', '#FFF3E0')), (('bucket', SA), ('box', NV), ('bucket', PK)), (('tote', SA),))
        for z, row in zip(LV_, B_):
            n = len(row)
            for i, (k, col) in enumerate(row):
                with b.at(cs[0] + (i - (n - 1) / 2) * (.38 if n == 3 else .52), ym, z, face=180 + (i - 1) * 9, name='包'):
                    C.bag(K, k, col, k=1.0 if k != 'tote' else 1.05)
        for c, t, s in ((cs[2], '帽子', 'HATS'), (0, '鞋履', 'SHOES'), (cs[0], '包袋', 'BAGS')):
            b.put(prism(rrect(.56, .15, .074, 5), .016), {'f': K.cell('ns_' + s, 176, 47, lambda q, t=t, s=s: nichesign(q, t, s)), '*': K.brass}, c, -dp - .016, 2.93)
        r.col(W + .05, dp + .08, H, 0, -(dp + .08) / 2)
    r.spot('boutique_hats', 'look', '帽子', 4.35, 2.53, 90)
    r.spot('boutique_shoes', 'look', '鞋子', 4.45, 4.05, 90)
    r.spot('boutique_bags', 'look', '包', 4.35, 5.57, 90)
    r.lamp(4.7, 4.05, 1.9, '#FFE6CE', 3.0, 'indoor')


def nichesign(c, t, s):
    c.rect(0, 0, c.w, c.h, CORAL)
    c.text(c.w * .36, c.h * .48, t, 'xiaowei', 27, '#FFFFFF')
    c.text(c.w * .72, c.h * .53, s, 'sansb', 11, '#FFE9E0')


# ------------------------------------------------------------------ 中间：圆桌、人台、换鞋凳

def roundcol(r, rr, h, x=0, y=0, z=0):
    for i in range(4):
        r.col(rr * 2, rr * .828, h, x, y, z, rz=45 * i)


def rugart(c):
    w = c.w
    c.rect(0, 0, w, w, '#F9D9CC')
    for i, (t, col) in enumerate(((.49, '#F4B6A6'), (.45, '#FCE8DE'), (.33, '#F6C6B8'), (.31, '#FBE1D6'))):
        c.ell(w / 2, w / 2, w * t, None, col)
    for i in range(24):
        a = tau * i / 24
        c.ell(w / 2 + cos(a) * w * .39, w / 2 + sin(a) * w * .39, 6, None, ('#F28B78', '#FBDD8E', '#A9C4A0', '#FFFFFF')[i % 4])
    c.mottle(4, .03, 60, (3, 9), '#FFFFFF', '#D98E80')


def roundrug(K, rr, z=0):
    b = K.b
    b.put(lathe([(rr, 0), (rr - .012, .014)], 40), K.co)
    b.put(disc(rr - .012, 40, .014), K.cell('rug', 256, 256, rugart))


def centre(K):
    b, r, sw, WO = K.b, K.r, K.sw, K.WO
    with b.at(0, 3.62, 0, name='圆桌'):
        roundrug(K, 1.52)
        b.put(lathe([(.42, .014), (.42, .05), (.30, .07)], 28, crease=30), K.brass)
        P = [((.24 + .012 * (i % 2)) * cos(tau * i / 44), (.24 + .012 * (i % 2)) * sin(tau * i / 44)) for i in range(44)]
        b.put(slab(P, .70, 0, crease=20), {'t': False, '*': K.bl}, 0, 0, .06)
        for rr, z in ((.82, .42), (.50, .76)):
            b.put(cyl(rr, .036, 32), {'t': WO, '*': K.cr}, 0, 0, z)
            b.put(lathe([(rr + .001, .004), (rr + .008, .016), (rr + .001, .036)], 32), K.brass, 0, 0, z)
        z = .796
        for i, cols in enumerate(([CO, PK, CR], [SK, WH, NV], [SA, CR, CM])):
            a = tau * i / 3 + .35
            with b.at(sin(a) * .30, -cos(a) * .30, z, face=180 - math.degrees(a)):
                C.folded(K, cols, .29, .23, .050, 20 + i, k=2)
        with b.at(0, 0, z):
            h = C.hatstand(K, .30)
            with b.at(0, 0, h, rx=6):
                C.hat(K, 'wide', '#F3DDB0', CORAL, 18)
        z = .456
        for a, cols, s in ((20, [LV, WH, LV], 31), (140, [BT, CO, BT], 32), (262, [PK, CR, PK], 33)):
            with b.at(sin(math.radians(a)) * .64, -cos(math.radians(a)) * .64, z, face=180 - a):
                C.folded(K, cols, .30, .24, .050, s)
        for a, k, col in ((80, 'box', CO), (322, 'bucket', CM)):
            with b.at(sin(math.radians(a)) * .65, -cos(math.radians(a)) * .65, z, face=180 - a):
                C.bag(K, k, col)
        a = math.radians(-10)
        with b.at(sin(a) * .70, -cos(a) * .70, z, face=180, name='立牌'):
            b.put(prism([(-.12, 0), (.12, 0), (.12, .16), (-.12, .16)], .010, .002, back=True), {'f': K.cell('knitcard', 144, 96, knitcard), '*': K.cr}, rx=-14)
        with b.at(sin(math.radians(200)) * .66, -cos(math.radians(200)) * .66, z, face=340):
            C.pair(K, 'loafer', CO, 0, 0, 0, 180, alt='#F2D08A')
        roundcol(r, .80, .46)
        r.col(.8, .8, .9)
    r.spot('boutique_table', 'look', '叠好的针织', 0, 2.42, 0)
    # 人台
    for x, y, yaw, fit in ((-2.02, 4.88, 158, [('longskirt', '#FBE3C8', CO, 'plain'), ('knit', CO, CR, 'knit')]), (2.42, 4.85, 204, [('skirt', DN, WH, 'plaid'), ('shirt', WH, SK, 'pin')])):
        with b.at(x, y, 0, name='人台'):
            b.put(cyl(.34, .10, 28, .012), {'t': WO, '*': K.cr})
            b.put(lathe([(.341, .012), (.348, .020), (.341, .030)], 28), K.brass)
        C.mannequin(K, x, y, .10, yaw, fit)
        r.col(.62, .5, 1.75, x, y)
    # 换鞋长凳
    with b.at(3.52, 4.05, 0, face=90, name='换鞋凳'):
        with b.bright(.5):
            b.put(slab(rrect(1.10, .34, .165, 5), .30, 0), {'t': False, '*': sw('#F6D3C6')}, 0, 0, 0)
        b.put(tube([(x, y, .30) for x, y in rrect(1.12, .36, .175, 4)], .010, 4, closed=True, up=(0, 0, 1)), K.brass)
        b.put(soft(1.30, .52, .13, .05, 4, .012, plan=.25), K.cod, 0, 0, .30)
        r.col(1.30, .52, .43)
        r.spot('boutique_bench_1', 'sit', '换鞋凳', -.30, 0, 180, z=.44)
        r.spot('boutique_bench_2', 'sit', '换鞋凳', .30, 0, 180, z=.44)
        C.pair(K, 'sneaker', PK, -.02, -.44, 0, 195, alt='#FFFFFF')
    # 斜放的试鞋镜
    with b.at(4.80, 3.30, 0, face=262, name='试鞋镜'):
        b.put(prism(rrect(.42, .46, .06, 3, 0, .23), .022, .004, back=True), {'f': K.cell('mirror_f', 100, 110, footmirror), '*': K.brass}, 0, .05, .012, rx=-16)
        b.put(tube([(0, .22, .30), (0, .34, .006)], .008, 5), K.brass)
        r.col(.42, .30, .46, 0, .14)


def footmirror(c):
    w, h = c.w, c.h
    c.vgrad(0, 0, w, h, '#EADCD6', '#FBF3EC')
    for x, ww in ((.05, .22), (.42, .08)):
        c.poly([(w * x, h), (w * (x + ww), h), (w * (x + ww + .45), 0), (w * (x + .45), 0)], al('#FFFFFF', .55))
    c.rect(0, 0, w, h, None, 6, '#E0B870', 5)


def knitcard(c):
    w, h = c.w, c.h
    c.rect(0, 0, w, h, CREAM)
    c.rect(3, 3, w - 3, h - 3, None, 3, CORAL, 1.6)
    c.text(w / 2, 26, '软软的针织', 'kuaile', 22, CORAL_D)
    c.text(w / 2, 53, '320 token', 'sansb', 17, INK)
    c.text(w / 2, 75, '摸一下再决定', 'kuaile', 14, '#A98A90')


# ------------------------------------------------------------------ 两组落地衣架

RACK_L = [('coat', SA, CR), ('shirt', WH, CO, 'plaid'), ('knit', BT, CR, 'knit'), ('dress', PK, '#FFFFFF', 'floral'), ('blazer', CO, WH), ('hoodie', LV, WH, 'plain', '换季')]
RACK_R = [('blazer', '#F6E3CC', WH), ('tee', CO, '#FFFFFF', 'plain', 'text'), ('knit', SK, CR, 'knit'), ('jeans', DN), ('shirt', BT, WH, 'pin'), ('hoodie', CO, WH, 'plain', '春')]


def rack(K, x, y, face, items, gface, sign, seed):
    b, r, sw, WO = K.b, K.r, K.sw, K.WO
    with b.at(x, y, 0, face=face, name='落地衣架'):
        W, Hr = 1.56, 1.62
        P = [(px, 0, pz) for px, pz in rrect(W, Hr - .074, .12, 4, 0, (Hr + .074) / 2)]
        b.put(tube(P, .0135, 6, closed=True, up=(0, 1, 0)), K.brass)
        for s in (-1, 1):
            b.put(tube([(s * (W / 2 - .14), -.25, .055), (s * (W / 2 - .14), .25, .055)], .0135, 6), K.brass)
            for t in (-1, 1):
                b.put(ball(.028, seg=7, rows=4), K.co, s * (W / 2 - .14), t * .235, .028)
        b.put(box(W - .34, .36, .024, .006, n=(2, 1, 1)), WO, 0, 0, .086)
        hangrow(K, items, -W / 2 + .13, W / 2 - .13, 0, Hr, gface, seed=seed, tw=(-8, 8), zoom=1.3)
        shoebox(K, -.34, .0, .110, BLUSH, 8)
        C.pair(K, 'sneaker' if seed % 2 else 'loafer', (WH, CO)[seed % 2], .20, 0, .110, 180 + 12, alt=CORAL)
        k, t, s = sign
        with b.at(0, 0, Hr + .015):
            q = K.cell(k, 150, 62, lambda c: racksign(c, t, s))
            b.put(prism(rrect(.42, .17, .05, 4, 0, .10), .014, .003, back=True), {'f': q, 'k': q, '*': K.brass}, 0, -.007, 0)
            b.put(cyl(.012, .02, 8, 0), K.brass, 0, 0, -.004)
        r.col(W + .10, .56, 1.75)


def racksign(c, t, s):
    c.rect(0, 0, c.w, c.h, CORAL)
    c.rect(4, 4, c.w - 4, c.h - 4, None, 8, al('#FFFFFF', .8), 1.4)
    c.text(c.w / 2, c.h * .40, t, 'kuaile', 24, '#FFFFFF')
    c.text(c.w / 2, c.h * .74, s, 'sansb', 10.5, '#FFF0E8')


def racks(K):
    r = K.r
    rack(K, -2.72, 3.10, 68, RACK_L, 270, ('racka', '春装上新', '买两件送一只纸鹤'), 7)
    rack(K, 2.54, 2.90, 292, RACK_R, 90, ('rackb', '冬衣减价', '两件八八折'), 8)
    r.spot('boutique_rack_new', 'look', '春装上新', -1.75, 2.55, 290)
    r.spot('boutique_rack_sale', 'look', '冬衣减价', 1.62, 2.30, 75)


# ------------------------------------------------------------------ 右后角：落地镜

def corner(K):
    b, r, sw, WO = K.b, K.r, K.sw, K.WO
    with b.at(3.72, 6.95, 0, name='圆毯'):
        b.put(lathe([(.86, 0), (.85, .014)], 32), K.brass)
        b.put(disc(.85, 32, .014), K.cell('rug2', 200, 200, rug2))
    with b.at(3.72, D - .10, 0, name='落地镜'):
        with b.at(0, 0, .02, rx=-3):
            b.put(prism(archpoly(1.06, 2.36, 16), .035, .004, back=True), {'f': K.cell('mirror_l', 230, 512, mirrorart), '*': K.brass}, 0, -.02, 0)
            b.put(tube([(x, -.022, z) for x, z in archpoly(1.08, 2.37, 16)], .024, 6, closed=True, up=(0, 1, 0)), K.brass)
        for s in (-1, 1):
            b.put(ball(.03, seg=8, rows=5), K.brass, s * .42, -.05, .028)
        r.col(1.14, .24, 2.4, 0, 0)
    for s in (-1, 1):
        with b.at(3.72 + s * .74, D, 1.86, name='壁灯'):
            b.put(cyl(.05, .02, 14, .004), K.brass, 0, 0, 0, rx=90)
            b.put(tube([(0, -.02, 0), (0, -.10, 0), (0, -.115, .02)], .010, 6, False), K.brass)
            b.put(ball(.075, seg=9, rows=5), K.BULB, 0, -.115, .10)
            b.put(cyl(.035, .025, 10, .004), K.brass, 0, -.115, .018)
    with b.at(4.78, 6.98, 0, name='绒凳'):
        b.put(lathe([(.30, 0), (.33, .03), (.345, .12), (.335, .34), (.29, .40), (0, .415)], 24, crease=80), K.co)
        b.put(lathe([(.328, .032), (.347, .038), (.347, .054), (.332, .062)], 24, crease=45), K.brass)
        roundcol(r, .33, .41)
        r.spot('boutique_pouf', 'sit', '绒凳', 0, 0, 262, z=.42)
    plant(K, 'olive', 5.02, 7.62, 0, 1.02, CREAM, seed=5, potr=.19, poth=.36, band=CORAL)
    r.col(.44, .44, 1.2, 5.02, 7.62)
    r.spot('boutique_mirror', 'photo', '落地镜', 3.72, 6.72, 0)
    with b.at(-2.02, D, .98, name='海报'):
        pic(K, K.cell('lookbook', 214, 400, lookbook), .66, 1.234, K.brass, 0, 0, 0, f=.022, d=.026)
    with b.at(2.52, D, 1.32, name='海报'):
        pic(K, K.cell('poster1', 220, 310, poster1), .62, .875, K.brass, 0, 0, 0, f=.022, d=.026)
    with b.at(X1, 7.35, 1.35, face=270, name='海报'):
        pic(K, K.cell('poster2', 180, 240, poster2), .54, .72, K.brass, 0, 0, 0, f=.022, d=.026)
    r.lamp(3.72, 7.4, 2.0, '#FFE9D2', 2.8, 'indoor')


def rug2(c):
    w = c.w
    c.rect(0, 0, w, w, '#FFF4EA')
    for i in range(12):
        a = tau * i / 12
        c.ell(w / 2 + cos(a) * w * .30, w / 2 + sin(a) * w * .30, w * .125, w * .125, None, '#F4B6A6', 2.4)
    c.ell(w / 2, w / 2, w * .16, None, '#F9D3C6')
    c.ell(w / 2, w / 2, w * .47, None, None, '#F28B78', 4)


def petalpoly(kind, s):
    """四季的小片：樱瓣、叶子、银杏、雪花。"""
    if kind == 0:
        return [(0, -s), (s * .62, -s * .15), (s * .58, s * .62), (s * .22, s * .95), (0, s * .66), (-s * .22, s * .95), (-s * .58, s * .62), (-s * .62, -s * .15)]
    if kind == 1:
        return [(0, -s * 1.1), (s * .42, -s * .35), (s * .40, s * .40), (0, s * 1.15), (-s * .40, s * .40), (-s * .42, -s * .35)]
    if kind == 2:
        return [(0, -s), (s * .30, -s * .25), (s * 1.02, s * .28), (s * .62, s * .74), (s * .10, s * .86), (0, s * .52), (-s * .10, s * .86), (-s * .62, s * .74), (-s * 1.02, s * .28), (-s * .30, -s * .25)]
    return [(cos(tau * i / 12) * s * (.95 if i % 2 == 0 else .52), sin(tau * i / 12) * s * (.95 if i % 2 == 0 else .52)) for i in range(12)]


SEASON = (('#F9B9C0', '#FBD3D3', '#F59AA6'), ('#9CC48C', '#BCD9A4', '#7FB07A'), ('#F6BE5C', '#F0935A', '#FBD98A'), ('#FFFFFF', '#DCEBF6', '#C5DDF0'))


def lookbook(c):
    """试衣间旁边的穿搭海报：拱门色块里一只人台，米白开衫配珊瑚长裙。"""
    w, h = c.w, c.h
    c.vgrad(0, 0, w, h, '#FFF9F1', '#FCE6DA')
    c.rect(w * .15, h * .27, w * .85, h * .765, '#F8C3B4')
    c.ell(w * .5, h * .27, w * .35, None, '#F8C3B4')
    c.ell(w * .735, h * .205, w * .075, None, '#FFF0C0')
    x, wood = w * .5, '#B9804F'
    # 立杆、底座、颈和木顶
    c.rect(x - 2.4, h * .66, x + 2.4, h * .745, wood)
    c.ell(x, h * .747, w * .15, h * .010, wood)
    c.rect(x - 8, h * .148, x + 8, h * .215, '#F1E4D2', 3)
    c.ell(x, h * .147, 10, 4, wood)
    c.ell(x, h * .134, 3.4, None, wood)
    # 长裙
    yk = lambda t: h * (.385 + .275 * t)
    P = [(x - 23, yk(0)), (x + 23, yk(0)), (x + 38, yk(.45)), (x + 57, yk(.96)), (x + 30, yk(1.02)), (x, yk(1.04)), (x - 30, yk(1.02)), (x - 57, yk(.96)), (x - 38, yk(.45))]
    c.poly(c.curve(P + P[:1], 6), CORAL)
    for i in range(6):
        t = i / 5 - .5
        c.line(c.curve([(x + t * 34, yk(.03)), (x + t * 62, yk(.5)), (x + t * 96, yk(.99))], 5), al(CORAL_D, .55), 1.5)
    for i in range(17):                               # 裙上的小白花：错开的几排
        q = (0, 1, 2, 0, 1, 2, 3, 0, 1, 2, 0, 1, 2, 3, 4, 1, 3)[i]
        lv = (0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 3, 3, 3, 3, 3, 2, 2)[i]
        t = .16 + lv * .235 + .045 * (q % 2)
        m = (3, 4, 5, 5)[lv]
        px = x + ((q + .5) / m - .5) * (50 + 56 * t)
        for a in range(5):
            c.ell(px + cos(tau * a / 5) * 2.4, yk(t) + sin(tau * a / 5) * 2.4, 1.8, None, '#FFF4EA')
        c.ell(px, yk(t), 1.3, None, '#F2C14E')
    # 开衫：两只袖子、衣身、罗纹、门襟扣子
    kn, sh = '#FFFAF0', '#E3CDBB'
    for s in (-1, 1):
        A = c.curve([(x + s * 27, h * .232), (x + s * 41, h * .30), (x + s * 43, h * .372), (x + s * 38, h * .432)], 8)
        c.stroke(A, 9.6, 6.6, sh, 8.8)
        c.stroke(A, 8.6, 5.8, kn, 7.8)
        c.stroke([A[-3], A[-1]], 6.0, 5.6, '#F0DDCB', 5.8)
    B = [(x - 13, h * .212), (x + 13, h * .212), (x + 31, h * .226), (x + 31, h * .30), (x + 28, h * .405), (x, h * .412), (x - 28, h * .405), (x - 31, h * .30), (x - 31, h * .226)]
    c.poly(c.curve(B + B[:1], 5), kn, sh, 1.2)
    for i in range(12):
        c.line([(x - 26 + i * 4.7, h * .390), (x - 26 + i * 4.7, h * .406)], sh, 1.2)
    c.poly([(x - 11, h * .211), (x + 11, h * .211), (x, h * .272)], '#F8D7C6')
    c.line([(x - 11, h * .211), (x, h * .272), (x + 11, h * .211)], sh, 1.6)
    c.line([(x, h * .272), (x, h * .410)], sh, 1.6)
    for i in range(4):
        c.ell(x + 4.4, h * (.288 + i * .030), 2, None, '#E8806A')
    rg = random.Random(8)
    for i in range(18):                               # 飘着的花瓣
        k, t = i % 2, rg.uniform(0, tau)
        q = petalpoly(k, rg.uniform(4, 7))
        px, py = rg.uniform(.06, .94) * w, rg.uniform(.05, .76) * h
        if abs(px - x) > 58:
            c.poly([(px + u * cos(t) - v * sin(t), py + u * sin(t) + v * cos(t)) for u, v in q], SEASON[k][i % 3])
    c.text(w / 2, h * .826, '春天的第一件', 'xiaowei', 29, CORAL_D)
    c.text(w / 2, h * .884, '米白开衫 配 珊瑚长裙', 'sansb', 12.5, '#8A6A66')
    c.line([(w * .38, h * .916), (w * .62, h * .916)], '#E9B8A8', 1.4)
    c.text(w / 2, h * .945, 'LOOK 01', 'sansb', 10, '#B98A86')


def poster1(c):
    w, h = c.w, c.h
    c.vgrad(0, 0, w, h, '#FFF3EA', '#FCD9CE')
    c.ell(w * .5, h * .40, w * .34, None, CORAL)
    c.ell(w * .5, h * .40, w * .30, None, None, '#FFFFFF', 1.4)
    hangermark(c, w * .5, h * .30, 74, '#FFFFFF', 4.4)
    rg = random.Random(12)
    for i in range(26):
        a, q = rg.uniform(0, tau), rg.uniform(.22, .52)
        k = i % 4
        P = petalpoly(k, rg.uniform(6, 10))
        t = rg.uniform(0, tau)
        x, y = w * .5 + cos(a) * w * q, h * .42 + sin(a) * w * q * 1.1
        c.poly([(x + p * cos(t) - z * sin(t), y + p * sin(t) + z * cos(t)) for p, z in P], SEASON[k][i % 3])
    c.text(w / 2, h * .775, '把冬天叠好', 'xiaowei', 28, CORAL_D)
    c.text(w / 2, h * .875, '把春天挂起来', 'xiaowei', 28, CORAL_D)
    c.text(w / 2, h * .95, 'WARDROBE SPRING', 'sansb', 8.5, '#B98A86')


def poster2(c):
    w, h = c.w, c.h
    c.rect(0, 0, w, h, '#CFE0D0')
    c.rect(w * .12, h * .60, w * .88, h * .78, '#FFF3E0', 6)
    c.ell(w * .66, h * .28, w * .17, None, '#FBDD8E')
    # 一条连衣裙的剪影
    x, y = w * .45, h * .22
    c.poly(c.curve([(x - 16, y), (x + 16, y), (x + 22, y + 22), (x + 14, y + 52), (x + 44, y + 128), (x, y + 136), (x - 44, y + 128), (x - 14, y + 52), (x - 22, y + 22), (x - 16, y)], 4), CORAL)
    for i in range(12):
        c.ell(x - 26 + (i * 17) % 54, y + 62 + (i * 23) % 66, 3, None, '#FFF3E0')
    c.text(w / 2, h * .89, '一件就够', 'xiaowei', 24, '#5C7A63')


# ------------------------------------------------------------------ 橱窗

def strings(K, pts, z1, seed, zmin, n=(2, 3), scale=1.0):
    """从 z1 垂下的细线，串着四季的小片。pts = [(x, y, 季节)]。"""
    b, sw = K.b, K.sw
    rg = random.Random(seed)
    old, b.label = b.label, '花瓣吊饰'
    for x, y, k in pts:
        L = rg.uniform(.35, 1) * (z1 - zmin)
        m = rg.randint(*n)
        b.put(tube([(x, y, z1), (x, y, z1 - L)], .0022, 3, False), sw('#E9D9C6'))
        for i in range(m):
            z = z1 - L * (1 - i / m * .72)
            s = rg.uniform(.052, .075) * scale
            col = sw(SEASON[k][rg.randrange(3)], hi='#FFFFFF').flat(rg.uniform(.35, .8))
            P, fo = petalpoly(k, s), rg.uniform(.22, .55)
            i0, i1 = [i for i, p in enumerate(P) if abs(p[0]) < 1e-6]
            if P[i0][1] > P[i1][1]:
                i0, i1 = i1, i0
            n_ = len(P)
            g = G(10)
            for a, c in ((i0, i1), (i1, i0)):
                half = [P[(a + j) % n_] for j in range((c - a) % n_ + 1)]
                g.join(prism(half, .0016, 0, back=True, side=False))
            g = g.warp(lambda X, Y, Z: (X, Y - fo * abs(X), Z))
            b.put(g, col, x, y - .0036, z, rx=rg.uniform(-28, 28), ry=rg.uniform(-40, 40), rz=rg.uniform(0, 360), sway=.8)
    b.label = old


def plinth(K, x, y, z, rr, h, col, box_=False):
    b = K.b
    if box_:
        b.put(box(rr * 2, rr * 2, h, .012, 'b'), K.sw(col), x, y, z)
    else:
        b.put(cyl(rr, h, 22, .010), K.sw(col), x, y, z)
    return z + h


def fronts(K):
    b, r, sw, WO = K.b, K.r, K.sw, K.WO
    for cx, n in ((-3.18, 0), (3.18, 1)):
        with b.at(cx, .54, 0, name='橱窗台'):
            b.put(box(3.44, .86, .25, .014, 'b', n=(4, 1, 1)), {'t': WO, '*': K.cr})
            b.put(box(3.30, .010, .13, .004, 'f'), K.bl, 0, .434, .06)
            r.col(3.46, .88, 1.7)
    z = .25
    # 左窗：外套和碎花裙
    C.mannequin(K, -4.15, .56, z, 196, [('coat', CM, CR)], base='wood')
    C.mannequin(K, -2.75, .60, z, 330, [('dress', CO, '#FFE9DF', 'floral')])
    q = plinth(K, -3.46, .58, z, .19, .34, BLUSH)
    with b.at(-3.46, .58, q, face=20, name='包'):
        C.bag(K, 'box', CO)
    q = plinth(K, -2.04, .52, z, .15, .20, CORAL)
    C.pair(K, 'pump', CO, -2.04, .52, q, 20, alt=CREAM)
    # 右窗：西装和海魂衫
    C.mannequin(K, 2.72, .60, z, 28, [('longskirt', '#FFF3E0', CO), ('blazer', CO, WH)])
    C.mannequin(K, 4.18, .56, z, 164, [('skirt', NV, CR, 'plaid'), ('tee', WH, NV, 'stripe')], base='wood')
    q = plinth(K, 3.46, .58, z, .18, .42, '#CFE0D0')
    with b.at(3.46, .58, q, face=350, name='帽子'):
        h = C.hatstand(K, .14)
        with b.at(0, 0, h, rx=5):
            C.hat(K, 'boater', '#F6E3BC', CORAL, 16)
    q = plinth(K, 2.00, .54, z, .17, .16, BLUSH, True)
    hatbox(K, 2.00, .54, q, .15, .17, CORAL)
    # 旧衣回收箱
    with b.at(-5.14, .98, 0, face=90, name='回收箱'):
        b.put(box(.52, .46, .05, 0, 'bt'), K.brass, 0, -.01, 0)
        b.put(box(.56, .50, .82, .020, 'b'), {'f': K.cell('recycle', 180, 264, recycle), '*': sw('#CFE0D0')}, 0, 0, .05)
        b.put(soft(.60, .54, .07, .03, 3, plan=.04), K.cr, 0, 0, .87)
        b.put(box(.32, .02, .030, .004, 'k'), K.ink, 0, -.252, .80)
        b.put(sheet(lambda u, v: (-.09 + u * .16, -.264 - .012 * sin(v * 3) + .022 * v ** 6, .62 + v * .19), 2, 3, two=True), K.co, sway=.2)
        r.col(.58, .52, .94)
    r.spot('boutique_recycle', 'look', '旧衣回收箱', -4.40, 1.42, 240)
    plant(K, 'ficus', 5.14, 1.12, 0, .92, CORAL, seed=9, potr=.18, poth=.34)
    r.col(.42, .42, 1.3, 5.14, 1.12)


def recycle(c):
    w, h = c.w, c.h
    c.rect(0, 0, w, h, '#CFE0D0')
    c.rect(10, 10, w - 10, h - 10, None, 8, '#FFFFFF', 2)
    c.text(w / 2, 92, '旧衣回收', 'kuaile', 34, '#4E7058')
    # 三个首尾相接的衣架当循环标
    for i in range(3):
        a = tau * i / 3 - pi / 2
        hangermark(c, w / 2 + cos(a) * 25, 150 + sin(a) * 22, 26, ('#F28B78', '#FFFFFF', '#6F9A7A')[i], 3)
    c.text(w / 2, 206, '一件换 50 token', 'sansb', 15.5, '#4E7058')
    c.text(w / 2, 230, '洗干净再来', 'kuaile', 17, '#6F8E78')


# ------------------------------------------------------------------ 天花板

def above(K):
    b, r, sw = K.b, K.r, K.sw
    with b.into('Ceiling'):
        b.put(floor(X0, X1, .1, D, H, .8, up=False), Tile('M_Boutique_Plaster', 2.4, world=True, jit=False))
        for p, q in (((X0, .1), (X0, 6.62)), ((-2.54, D), (X1, D)), ((X1, D), (X1, 6.42)), ((X1, 1.68), (X1, .1)), ((X1, .1), (X0, .1))):
            trim(b, p, q, H - .09, .075, .09, K.cr, .020, 'kt')
        # 圆形灯槽和黄铜圈
        with b.at(0, 3.62, 0, name='灯槽'):
            b.put(lathe([(1.19, H - .012), (1.20, H - .10), (1.30, H - .115), (1.40, H - .10), (1.42, H - .001)], 40, crease=50), K.cr)
            b.put(disc(1.195, 40, H - .014, up=False), K.S.cell('halo', 128, 128, halo).on('M_Boutique_Lamp'))
            Pts = [(sin(tau * i / 32) * .92, -cos(tau * i / 32) * .92, 3.10) for i in range(32)]
            b.put(tube(Pts, .013, 6, closed=True, up=(0, 0, 1)), K.brass)
            for i in range(4):
                a = tau * (i + .5) / 4
                b.put(tube([(sin(a) * .92, -cos(a) * .92, 3.10), (sin(a) * .92, -cos(a) * .92, H - .012)], .004, 4, False), K.brass)
            rg = random.Random(17)
            pts = [(sin(tau * i / 28) * .92, -cos(tau * i / 28) * .92, int(i / 7)) for i in range(28)]
            for i in range(16):
                a, q = tau * (i + .5) / 16, (.30, .60)[i % 2]
                pts.append((sin(a) * q, -cos(a) * q, int(i / 4)))
            strings(K, pts[:28], 3.10, 18, 2.34, (2, 3), 1.1)
            for s in (0, 1):
                b.put(tube([(-.92 if s == 0 else 0, 0 if s == 0 else -.92, 3.10), (.92 if s == 0 else 0, 0 if s == 0 else .92, 3.10)], .007, 5, False), K.brass)
            for i in range(9):
                t = -.62 + i * .155
                strings(K, [((t, 0) if i % 2 else (0, t)) + (i % 4,)], 3.10, 40 + i, 2.42, (2, 3), 1.1)
        lens = K.S.sw('#FFF6E2', k=.02, mat='M_Boutique_Lamp')
        for y, xs in ((1.75, (-4.2, -2.6, 2.4, 4.2)), (5.35, (-3.9, -2.1, 2.3, 3.9))):
            for x0, x1 in ((-4.8, -1.75), (1.75, 4.8)):
                track(K, x0, x1, y, H, K.brass)
            for x in xs:
                spot(K, x, y, H, K.cr, lens, yaw=270 if x < 0 else 90, tilt=40)
        # 收银台两侧的球灯
        for x, y, z, rr in ((-.98, 6.28, 2.20, .15), (1.58, 6.28, 2.20, .15), (-4.75, 5.95, 2.42, .12), (2.52, 6.95, 2.34, .13)):
            with b.at(x, y, 0, name='球灯'):
                b.put(ball(rr, seg=11, rows=6), K.BULB, 0, 0, z + rr)
                b.put(cyl(rr * .34, .045, 8, 0), K.brass, 0, 0, z + 2 * rr - .014)
                b.put(tube([(0, 0, z + 2 * rr + .03), (0, 0, H - .02)], .005, 5, False), K.brass)
                b.put(cyl(.05, .024, 12, 0, top=False, bottom=True), K.brass, 0, 0, H - .024)
        # 橱窗里垂下的花瓣
        rg = random.Random(23)
        for cx, ks in ((-3.18, (0, 1)), (3.18, (2, 3))):
            strings(K, [(cx + rg.uniform(-1.5, 1.5), rg.uniform(.30, .82), ks[i % 2]) for i in range(7)], H - .002, 50 + ks[0], 2.02, (2, 3))


def halo(c):
    w = c.w
    c.rect(0, 0, w, w, '#FFF3E0')
    with c.soft(6):
        c.ell(w / 2, w / 2, w * .44, None, '#FFFDF6')
        c.ell(w / 2, w / 2, w * .26, None, '#FFFFFF')


def layout(K):
    r = K.r
    r.spawn('main', 0, 1.25, 0)
    r.stand(-3.35, 4.70, 300, 'stand', 'staff')
    r.stand(3.05, 6.35, 20, 'phone', 'student')
    r.stand(-.85, 5.35, 350, 'queue', 'adult')
    r.stand(4.30, 2.15, 90, 'stand', 'student')
    r.stand(1.35, 3.35, 270, 'chat', 'student')
    r.stand(1.25, 4.25, 235, 'chat', 'adult')
    r.stand(-3.95, 1.75, 330, 'stand', 'any')
    N = [(0, 0), (0, 1.45), (-1.50, 1.65), (-3.70, 1.64), (-4.05, 3.75), (-3.80, 5.55), (-2.55, 5.85), (-.95, 5.32), (.30, 5.34), (1.48, 5.30), (3.05, 5.75), (4.30, 5.30), (4.25, 3.05), (3.95, 1.70), (1.50, 1.62), (-1.40, 4.10), (1.40, 4.10), (2.56, 1.50), (-1.47, 5.53), (1.96, 5.52)]
    E = [(0, 1, 1.6), (1, 2, 1.2), (2, 3, 1.0), (3, 4, 1.2), (4, 5, 1.2), (5, 6, 1.0), (6, 18, .9), (18, 7, .9), (7, 8, 1.0), (8, 9, 1.0), (9, 19, .85), (19, 10, .85), (10, 11, .9), (11, 12, .9), (12, 13, .9), (13, 17, 1.0), (17, 14, 1.0), (14, 1, 1.2), (2, 15, .9), (15, 7, .9), (14, 16, .9), (16, 9, .9)]
    r.walk(N, E)
    for x, y, z, g in ((0, 3.62, 3.0, 5.2), (-3.6, 3.4, 2.9, 4.2), (3.6, 3.4, 2.9, 4.2), (-3.2, .8, 2.7, 3.0), (3.2, .8, 2.7, 3.0)):
        r.lamp(x, y, z, '#FFF0DC', g, 'indoor')
    r.sound('indoor', 0, 4, 1.5, 9)
    r.area('挂衣墙', -4.4, 3.9, 2.0, 4.8)
    r.area('帽鞋包', 4.3, 4.0, 2.0, 4.8)
    r.area('收银台', .3, 6.4, 3.4, 2.2)
    r.area('试衣间', -4.0, 6.9, 3.0, 2.2)
    r.area('落地镜', 3.8, 7.0, 2.6, 1.8)
    r.cam('door', (.10, .42, 1.6), (.05, 6.0, 1.45), 80)
    r.cam('left', (-3.60, 1.62, 1.6), (-5.0, 5.4, 1.20), 80)
    r.cam('right', (2.05, 4.35, 1.6), (5.4, 3.75, 1.40), 80)
    r.cam('fitting', (-2.75, 4.35, 1.6), (-3.6, 7.4, 1.50), 80)
    r.cam('mirror', (1.95, 5.05, 1.6), (4.1, 7.8, 1.35), 76)
    r.cam('window', (-.9, 3.9, 1.6), (-3.6, .3, 1.35), 76)
