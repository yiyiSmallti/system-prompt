# -*- coding: utf-8 -*-
"""广场东西两侧的楼：潜川百货、带屋顶花园的站前大厦、家庭餐厅「太阳蛋」。"""
import math
import random

from hall import ball, curtain, goods, rod, spread, vplane, win
from kit import TAU, arc, circle, offset, rect, resample, rrect
from plaza import DINER, OFFICE, STORE, Z, ac, adframe, bench, flowers, hedge, meter, pipe, planter, shrub, telescope, tree_ring, vent


def ring_z(b, poly, z0, z1, sp, thr=30.):
    """一圈竖墙（外面朝外）。"""
    b.k.sweep(poly, [(0, z0), (0, z1)], sp, True, thr)


def scallop(b, x0, x1, y0, y1, z0, z1, c1, c2, n, drop=.16, cheeks=True):
    """波浪边条纹布棚：从墙 (y1, z1) 伸到前沿 (y0, z0)。"""
    k = b.k
    w = (x1 - x0) / n
    zf = z0 + drop
    for i in range(n):
        u, sp = x0 + i * w, (c1 if i % 2 == 0 else c2)
        k.loft([[(u, y0, z0), (u + w, y0, z0)], [(u, y0 + .02, zf), (u + w, y0 + .02, zf)], [(u, y1, z1), (u + w, y1, z1)]], sp, False, 30, sway=lambda p: .3 if p[2] < zf - .01 else 0.)
        k.loft([[(u + w, y0 + .012, z0), (u, y0 + .012, z0)], [(u + w, y0 + .03, zf - .01), (u, y0 + .03, zf - .01)], [(u + w, y1, z1 - .02), (u, y1, z1 - .02)]], sp, False, 30)
        q = [(u + w * (.5 + .5 * math.cos(math.radians(180 + 30 * t))), y0, z0 + w * .42 * math.sin(math.radians(180 + 30 * t))) for t in range(7)]
        k.emit(q, sp, sway=[.35] * 7); k.emit([(x, y + .012, z) for x, y, z in q[::-1]], sp, sway=[.35] * 7)
    if cheeks:
        for u in (x0, x1):
            q = [(u, y0 + .02, zf), (u, y1, z1), (u, y1, zf)]
            q = q if u == x0 else q[::-1]
            k.new(); k.emit(q, c2); k.emit([(u + (.006 if u == x0 else -.006), y, z) for u, y, z in q[::-1]], c2)
    for u in (x0 + .1, x1 - .1):
        k.bar([(u, y1, zf - .02), (u, y0 + .05, zf - .02)], .03, .03, b.P.silver)


def figure(b, x, y, z, c, kind=0, yaw=0):
    """橱窗里的无头人台。"""
    k, P = b.k, b.P
    with k.at(x, y, z, yaw):
        k.cyl(0, 0, 0, .03, .20, P.gold, 14); k.cyl(0, 0, .02, 1.5, .018, P.gold, 6)
        if kind == 0:                                # 连衣裙
            k.lathe([(.40, .46), (.37, .62), (.27, .86), (.145, 1.06), (.165, 1.24), (.17, 1.38), (.10, 1.46), (.05, 1.49)], 0, 0, [c, c, c, P.white, c, c, P.milk], 14, 60); k.cyl(0, 0, 1.47, 1.60, .045, P.milk, 8)
        else:                                        # 上衣 + 裤/百褶裙
            k.lathe([(.27, .62), (.24, .78), (.17, .98), (.16, 1.0)], 0, 0, [P.navy, P.navy, P.navy], 12, 24); k.lathe([(.19, .96), (.18, 1.12), (.20, 1.36), (.11, 1.46), (.05, 1.49)], 0, 0, [c, c, c, P.milk], 12, 60); k.cyl(0, 0, 1.47, 1.60, .045, P.milk, 8)
            k.box(-.03, -.205, 1.14, .03, -.17, 1.40, P.red, .005)
            for s in (-1, 1):
                k.tube([(s * .19, 0, 1.38), (s * .25, -.02, 1.16), (s * .24, -.08, .96)], .05, c, 7)


def window_set(b, theme, w):
    """六个主题橱窗的陈设，原点在橱窗地台中央，进深 1.2。"""
    k, P, S, F = b.k, b.P, b.S, b.F
    def cube(x, y, s, h, c): k.bx(x, y, 0, s, s, h, P[c], .015)
    if theme == 'spring':
        for x, c, y in ((-1.7, 'rose', .62), (0, 'sky', .5), (1.7, 'lemon', .62)): figure(b, x, y, 0, P[c])
        for x in (-2.6, 2.6):
            k.cyl(x, .7, 0, .36, .20, P.white, 12, .24)
            for a in (0, 60, 120): k.card(x, .7, .30, .9, 1.0, a, F.f_pink)
    elif theme == 'bags':
        for i, (x, h, c) in enumerate(((-2.3, .5, 'white'), (-1.2, .95, 'pink'), (0, .6, 'white'), (1.2, 1.1, 'aqua'), (2.3, .5, 'white'))):
            cube(x, .62, .72, h, c)
            q = P[('coral', 'mint', 'amber', 'navy', 'rose')[i]]
            k.loft([[(x - a, .62 - d, h + z), (x + a, .62 - d, h + z), (x + a, .62 + d, h + z), (x - a, .62 + d, h + z)] for a, d, z in ((.24, .10, 0), (.25, .11, .06), (.20, .07, .34))], q, True, 20); k.box(x - .205, .545, h + .33, x + .205, .695, h + .35, q)
            k.tube([(x + .13 * math.cos(math.radians(t)), .62, h + .34 + .20 * math.sin(math.radians(t))) for t in range(0, 181, 30)], .014, P.gold, 5); k.box(x - .05, .50, h + .16, x + .05, .53, h + .24, P.gold, .005)
    elif theme == 'school':
        figure(b, -1.8, .55, 0, P.white, 1); figure(b, 1.8, .55, 0, P.sky, 1)
        cube(0, .6, 1.1, .5, 'navy')
        for i in range(4): k.box(-.42 + .03 * i, .40, .5 + i * .09, .10 + .03 * i, .78, .585 + i * .09, P[('coral', 'cream', 'mint', 'sky')[i]], .008)
        k.box(.16, .42, .5, .50, .74, .96, P.red, .06); k.box(.20, .37, .56, .46, .43, .74, P.maroon, .03); k.tube([(.26, .58, .95), (.33, .58, 1.03), (.40, .58, .95)], .014, P.maroon, 5)
    elif theme == 'gift':
        rng = random.Random(3)
        for i, (x, y, s, z) in enumerate(((-2.2, .6, .8, 0), (-1.2, .75, .6, 0), (0, .6, 1.0, 0), (1.25, .7, .7, 0), (2.3, .6, .85, 0), (-2.2, .6, .5, .66), (0, .6, .62, .82), (2.25, .6, .55, .7))):
            h = s * .82; c, r = (('rose', 'white'), ('mint', 'gold'), ('sky', 'white'), ('amber', 'coral'), ('white', 'red'), ('lilac', 'white'), ('coral', 'gold'), ('pink', 'mint'))[i]
            k.bx(x, y, z, s, s, h, P[c], .02); k.box(x - .05, y - s / 2 - .008, z, x + .05, y + s / 2 + .008, z + h + .008, P[r], 0, 'B'); k.box(x - s / 2 - .008, y - .05, z, x + s / 2 + .008, y + .05, z + h + .006, P[r], 0, 'B')
            for t in (-1, 1): k.loft([[(x + t * u, y - d, z + h + v), (x + t * u, y + d, z + h + v)][::t] for u, d, v in ((.0, .02, .01), (.14, .06, .13), (.22, .06, .10), (.12, .05, .02), (0, .02, .01))], P[r], False, 60)
    elif theme == 'toy':
        for x, s, c in ((-1.5, 1.0, 'tan'), (1.9, .72, 'pink')):       # 小熊
            with k.at(x, .62, 0):
                for (u, y, z, r) in ((0, 0, .34, .33), (0, -.02, .86, .27), (-.2, 0, 1.08, .10), (.2, 0, 1.08, .10), (-.30, -.1, .42, .12), (.30, -.1, .42, .12), (-.18, -.3, .12, .13), (.18, -.3, .12, .13)):
                    ball(b, u * s, y * s, z * s, r * s, P[c], 12, 6)
                ball(b, 0, -.24 * s, .80 * s, .11 * s, P.cream, 8, 4); ball(b, 0, -.33 * s, .84 * s, .035 * s, P.dbrown, 6, 4)
                for t in (-1, 1): ball(b, t * .1 * s, -.25 * s, .93 * s, .026 * s, P.ink, 6, 4)
                k.box(-.10 * s, -.30 * s, .60 * s, .10 * s, -.20 * s, .68 * s, P.red, .02)
        for i, (x, c) in enumerate(((-.3, 'red'), (.18, 'sky'), (.66, 'amber'))):                 # 小火车
            k.box(x - .2, .30, .10, x + .2, .62, .32 + .12 * (i == 0), P[c], .03)
            for u in (-.12, .12): k.cyl_y(x + u, .29, .08, .08, .36, P.ink, P.gold, 10)
        for i, (x, z, c) in enumerate(((-2.7, 0, 'mint'), (-2.7, .36, 'coral'), (.95, 0, 'lemon'), (2.75, 0, 'sky'), (2.75, .36, 'amber'))): k.bx(x, .75, z, .34, .34, .34, P[c], .03, '')
    else:
        for i, (x, w_, h, c) in enumerate(((-2.2, .62, 1.0, 'sky'), (-1.4, .5, .74, 'coral'), (1.5, .62, 1.0, 'mint'), (2.35, .52, .8, 'lemon'))):   # 旅行箱
            k.box(x - w_ / 2, .42, .08, x + w_ / 2, .72, h, P[c], .07, ''); [k.cyl_y(x + u * w_ * .32, .47, .05, .05, .20, P.ink, P.ink, 8, back=True) for u in (-1, 1)]
            for t in range(4): k.box(x - w_ * .36 + t * w_ * .24, .405, .18, x - w_ * .36 + t * w_ * .24 + .03, .425, h - .1, P.white, 0, 'N')
            k.tube([(x - .13, .60, h - .02), (x - .13, .60, h + .3), (x + .13, .60, h + .3), (x + .13, .60, h - .02)], .014, P.silver, 5)
        k.cyl(0, .6, 0, .5, .30, P.white, 16); ball(b, 0, .6, .98, .40, P.blue, 16, 8); k.lathe([(.405, .93), (.415, .98), (.405, 1.03)], 0, .6, P.leaf, 16); k.cyl(0, .6, .5, .6, .12, P.gold, 10)


# ================================================================ 潜川百货
def store(b):
    k, P, T, S, W, m, c, L, F = b.k, b.P, b.T, b.S, b.W, b.m, b.c, b.L, b.F
    HW, D, R = 34., 25., 5.
    out = [(-HW, D)] + arc(-HW + R, R, R, 180, 270, 5) + arc(HW - R, R, R, 270, 360, 5) + [(HW, D)]
    ROWS = [(6.95, 9.55), (11.05, 13.65), (15.15, 17.75)]
    SP, RISE, TOP = 19.35, 2.3, 22.4
    pic = lambda i: W[('s1', 'n1', 's2', 'h1', 'n2', 's3', 'h2')[i % 7]]
    with k.part('百货外墙'), k.facing('W', *STORE):
        cx7 = [-24 + 8 * i for i in range(7)]
        for i, cx in enumerate(cx7):
            x0, x1, a, d = cx - 3.4, cx + 3.4, cx - 3., cx + 3.
            ar = [(cx + 3 * math.cos(math.radians(t)), SP + RISE * math.sin(math.radians(t))) for t in range(0, 181, 12)]
            k.wall(x0, x1, 5.9, SP, T.panel, [(a, 6.4, d, SP + 1, .5)], reveal=P.offwhite, zref=6.4 - 1.5)
            k.new()
            for (u0, v0), (u1, v1) in zip(ar, ar[1:]):                       # 拱肩
                k.emit([(u1, 0, v1), (u0, 0, v0), (u0, 0, TOP), (u1, 0, TOP)], P.ivory, nrm=(0., -1., 0.)); k.emit([(u1, 0, v1), (u1, .70, v1), (u0, .70, v0), (u0, 0, v0)], P.offwhite, chk=False)
            for u0, u1 in ((x0, a), (d, x1)):
                k.emit([(u0, 0, SP), (u1, 0, SP), (u1, 0, TOP), (u0, 0, TOP)], P.ivory)
            with vplane(b, 0):
                k.sweep([(d, 6.4), (d, SP)] + ar[1:-1] + [(a, SP), (a, 6.4)], [(.26, -.01), (.26, .09), (.05, .12), (-.012, .07), (-.012, -.02)], [P.white, P.white, P.white, P.gold], thr=26)
            ops = [(cx + (j - 1) * 1.94 - .84, z0, cx + (j - 1) * 1.94 + .84, z1, .20) for z0, z1 in ROWS for j in range(3)]
            k.wall(a, d, 6.4, SP, P.cream, ops, y=.5, reveal=P.white)
            for j, o in enumerate(ops):
                win(b, *o[:4], pic(i * 5 + j * 3 + j // 3), 2, 1, y=.5, dep=.2, zs=[o[1] + 1.85], fw=.08)
            for z in (10.0, 14.1, 18.2):                                      # 层间波纹板
                k.box(a, .40, z - .26, d, .5, z + .44, P.white, .03, 'NEW'); k.wall(a + .12, d - .12, z - .16, z + .34, T.wave, y=.392, zref=z - .16)
            fan = [(cx + 2.95 * math.cos(math.radians(t)), SP + (RISE - .05) * math.sin(math.radians(t))) for t in range(0, 181, 12)]
            k.new(); k.emit([(u, .66, v) for u, v in fan], W.n2 if i % 2 else W.n1, [(u - cx + 3, v - SP) for u, v in fan], (6, RISE), nrm=(0., -1., 0.), rnd=k.r())
            k.box(a, .42, SP - .09, d, .68, SP + .07, P.white, .02, 'NEW')
            for t in (36, 63, 90, 117, 144):
                k.bar([(cx + .6 * math.cos(math.radians(t)), .60, SP + .55 * math.sin(math.radians(t))), (cx + 2.95 * math.cos(math.radians(t)), .60, SP + RISE * .985 * math.sin(math.radians(t)))], .11, .07, P.white, up=(-math.sin(math.radians(t)), 0, math.cos(math.radians(t))), caps=False)
            with vplane(b, .64):
                k.sweep([(cx + .62 * math.cos(math.radians(t)), SP + .56 * math.sin(math.radians(t))) for t in range(0, 181, 20)], [(.05, 0), (.05, .1), (-.05, .1), (-.05, 0)], P.gold)
                k.new(); k.emit([(cx + .56 * math.cos(math.radians(t)), SP + .50 * math.sin(math.radians(t)), .02) for t in range(0, 181, 20)], P.sky)
            k.loft([[(cx - w, -.16, z), (cx + w, -.16, z), (cx + w, .02, z), (cx - w, .02, z)] for w, z in ((.20, SP + RISE - .15), (.30, SP + RISE + .5))], P.white, True, 20); k.emit([(cx - .20, .02, SP + RISE - .15), (cx + .20, .02, SP + RISE - .15), (cx + .20, -.16, SP + RISE - .15), (cx - .20, -.16, SP + RISE - .15)], P.white, chk=False); k.box(cx - .32, -.19, SP + RISE + .5, cx + .32, .02, SP + RISE + .6, P.gold, .02, 'N')
        for s in (-1, 1): k.wall(min(s * 28.5, s * 29.003), max(s * 28.5, s * 29.003), Z - .06, TOP, P.ivory)      # 巨柱和圆楼之间的一窄条
        for i in range(8):                                                    # 巨柱
            px = -28 + 8 * i
            k.box(px - .62, -.50, 5.98, px + .62, .02, 21.7, P.cream, .05, 'NTB'); k.box(px - .34, -.57, 6.9, px + .34, -.49, 21.0, P.ivory, .03, 'N')
            k.box(px - .74, -.62, 5.96, px + .74, .02, 6.5, P.offwhite, .04, 'N'); k.box(px - .74, -.62, 21.5, px + .74, .02, 22.05, P.offwhite, .04, 'N'); k.box(px - .80, -.70, 22.0, px + .80, .02, 22.42, P.white, .04, 'NT')
            k.box(px - .66, -.56, Z - .05, px + .66, .3, 5.62, T.stone, .05, 'NTB'); k.box(px - .76, -.66, Z - .05, px + .76, .3, .72, P.plinth, .05, 'NB'); k.box(px - .74, -.64, 5.0, px + .74, .02, 5.2, P.gold, .02, 'N')
            k.box(px - .10, -.80, 4.0, px + .10, -.56, 4.08, P.gold, .02); k.lathe([(.10, 3.20), (.17, 3.32), (.19, 3.78), (.12, 3.92), (.05, 4.0)], px, -.80, [P.gold, m.lamp, P.gold, P.gold], 10, 40)
            c.box(px - .76, -.66, 0, px + .76, .05, 5.6)
            if i in (0, 2, 5, 7): L.lamp((px, -1.0, 3.5), '#FFE2A8', 7, 'lantern')
        # 转角圆楼
        for s in (-1, 1):
            n, da = 5, 18
            wd, dd = 2 * R * math.sin(math.radians(da / 2)), R * math.cos(math.radians(da / 2))
            for i in range(n):
                t = (180 if s < 0 else 270) + (i + .5) * da
                with k.at(s * (HW - R) + dd * math.cos(math.radians(t)), R + dd * math.sin(math.radians(t)), 0, t + 90):
                    h = wd / 2 + .002
                    ops = [(-.56, z0, .56, z1, .26) for z0, z1 in ROWS + [(19.0, 21.4)]]
                    k.wall(-h, h, 5.9, TOP, P.ivory, ops, reveal=P.white)
                    for j, o in enumerate(ops):
                        win(b, *o[:4], pic(i + j * 2 + s), 1, 1, dep=.26, zs=[o[1] + 1.8]); k.box(-.64, -.10, o[3] + .004, .64, .02, o[3] + .16, P.white, .02, 'N')
                    k.wall(-h, h, Z - .06, 5.62, P.ivory, [(-.62, .7, .62, 4.4, .3)], reveal=P.gold)
                    win(b, -.62, .7, .62, 4.4, W[('s1', 's2')[i % 2]], 1, 1, dep=.3, zs=[1.5, 2.9], cellsz=3, f=P.gold)
                    k.box(-h, -.10, Z - .05, h, .02, .62, P.plinth, .02, 'NBEW')
                    if i in (1, 3): scallop(b, -.74, .74, -1.0, -.02, 4.42, 5.2, P.pink, P.white, 4, .14)
            for a in (0, 1, 2, 3, 4, 5):                                       # 转角竖棱
                t = math.radians((180 if s < 0 else 270) + a * da)
                k.cyl(s * (HW - R) + R * math.cos(t), R + R * math.sin(t), 5.98, 22.42, .11, P.white, 6, top=False)
        # 腰线、檐口（一圈）
        k.sweep(out, [(0, 5.55), (.16, 5.60), (.16, 5.78), (.30, 5.86), (.30, 6.0), (-.05, 6.04)], [P.white, P.white, P.white, P.gold, P.white], True, 24)
        k.sweep(out, [(0, 22.38), (.18, 22.42), (.22, 22.66), (.62, 22.86), (.62, 23.12), (.50, 23.16), (-1.2, 23.10)], [P.white, P.white, P.white, P.white, P.offwhite, P.lgray], True, 24)
        k.sweep(out, [(.20, 22.70), (.56, 22.70)], P.offwhite, True, 24)
        # 六层：退台
        o6 = offset(out, -.9, True)
        k.sweep(o6, [(0, 27.0), (.14, 27.05), (.42, 27.35), (.42, 27.62), (.1, 27.66), (.1, 28.45), (.2, 28.45), (.2, 28.62), (-.2, 28.62), (-.2, 27.8)], [P.white, P.white, P.white, P.white, P.ivory, P.white, P.white, P.white, P.ivory], True, 24)
        k.new(); k.emit([(x, y, 27.86) for x, y in offset(o6, -.15, True)], P.mgray)
        ops = [(-28.4 + j * 2.0 + .22, 23.7, -28.4 + (j + 1) * 2.0 - .22, 26.4, .22) for j in range(28)]
        k.wall(-29, 29, 23.0, 27.05, P.offwhite, ops, y=.9, reveal=P.white)
        for j, o in enumerate(ops):
            win(b, *o[:4], pic(j * 3 + 1), 1, 1, y=.9, dep=.22, zs=[25.6], sill=j % 4 == 0)
        for j in range(29):
            if j % 2 == 0: k.box(-28.4 + j * 2 - .13, .74, 23.1, -28.4 + j * 2 + .13, .92, 27.0, P.white, .02, 'NTB')
        for s in (-1, 1):                            # 六层两侧和背面
            with k.at(s * (HW - .9), 0, 0, 90 * s):
                ox = [(min(s * (6.6 + q * 3.2), s * (8.6 + q * 3.2)), 23.8, max(s * (6.6 + q * 3.2), s * (8.6 + q * 3.2)), 26.2, .22) for q in range(6)]
                k.wall(min(s * 4.9, s * 24.12), max(s * 4.9, s * 24.12), 23.0, 27.05, P.offwhite, ox, reveal=P.white)
                for j, o in enumerate(ox): win(b, *o[:4], pic(j * 2 + s + 1), 2, 1, dep=.22, zs=[25.5])
        with k.at(0, D - .9, 0, 180):
            ox = [(-30 + q * 7.5, 23.9, -26.4 + q * 7.5, 26.0, .22) for q in range(8)]
            k.wall(-HW + .88, HW - .88, 23.0, 27.05, P.offwhite, ox, reveal=P.white)
            for j, o in enumerate(ox): win(b, *o[:4], W[('o5', 'n1', 'n2')[j % 3]], 3, 1, dep=.22)
        for x0, x1 in zip(spread(-29, 29, 6)[:-1], spread(-29, 29, 6)[1:]):     # 退台上的绿篱和栏杆
            k.box(x0, -.36, 23.1, x1, -.30, 23.16, P.gold, 0, 'EW'); k.box(x0, -.37, 23.88, x1, -.29, 23.95, P.gold, 0, 'EW')
            for u in spread(x0, x1, .75)[:-1]: k.box(u - .015, -.345, 23.1, u + .015, -.315, 23.9, P.gold, 0, 'TB')
        # 两侧墙
        for s in (-1, 1):
            with k.at(s * HW, 0, 0, 90 * s):
                f = lambda u, v: (min(s * u, s * v), max(s * u, s * v))
                lo, hi = f(5, 25)
                ops = [(*[f(6.0 + q * 3.2, 7.9 + q * 3.2)[0], z0, f(6.0 + q * 3.2, 7.9 + q * 3.2)[1], z1], .24) for q in range(6) for z0, z1 in ROWS + [(19.2, 21.6)]]
                k.wall(lo, hi, 5.9, 22.42, T.panel, ops, reveal=P.white, zref=5.9)
                for j, o in enumerate(ops): win(b, *o[:4], pic(j * 2 + s), 2, 1, dep=.24, zs=[o[1] + 1.8])
                for q in range(7):
                    u = s * (5.35 + q * 3.2 + (0 if q else .1)); k.box(u - .26, -.30, 5.98, u + .26, .02, 22.42, P.cream, .04, 'NTB')
                g = [(*[f(6.4, 9.2)[0], .8, f(6.4, 9.2)[1], 4.2], .3), (*[f(10.4, 13.2)[0], .8, f(10.4, 13.2)[1], 4.2], .3), (*[f(15, 19.6)[0], .12, f(15, 19.6)[1], 3.9], .35), (*[f(21.2, 22.3)[0], .12, f(21.2, 22.3)[1], 2.3], .3)]
                k.wall(lo, hi, Z - .06, 5.62, T.stone, g, reveal=P.offwhite, zref=.12)
                for j in (0, 1): win(b, *g[j][:4], [W.s2, W.s3][j], 2, 1, dep=.3, zs=[3.2], f=P.gold)
                q = g[2]; k.wall(q[0], q[2], Z, 3.9, T.louver, y=.3, zref=.12); k.box(q[0], .2, Z, q[2], .34, .34, P.hazard, 0, 'NBEW'); k.box(q[0] - .1, -.35, 3.9, q[2] + .1, .02, 4.25, P.slate, .03, 'N')
                q = g[3]; k.box(q[0], .2, Z, q[2], .3, 2.3, P.teal, 0, 'NBT'); k.box(q[0] + .08, .165, .3, q[2] - .08, .2, 2.2, P.teal, .015, 'N'); k.box(q[2] - .22, .12, 1.0, q[2] - .17, .17, 1.3, P.silver); k.box(q[0] - .2, -.7, 2.45, q[2] + .2, .02, 2.55, P.white, .02, 'N')
                k.box(lo, -.09, Z - .05, f(5, 15)[1] if s > 0 else hi, .0, .62, P.plinth, .02, 'NB') if s > 0 else k.box(f(5, 15)[0], -.09, Z - .05, hi, .0, .62, P.plinth, .02, 'NB')
                pipe(b, s * 24.4, 0, Z, 22.3, .06); pipe(b, s * 14.1, 0, Z, 5.5, .05); ac(b, s * 23.4, -.02, 3.0); ac(b, s * 23.4, -.02, 4.2); meter(b, s * 20.4, 1.3); meter(b, s * 20.8, 1.3, 'lgray'); vent(b, s * 23.4, 2.0, .7, .5)
                adframe(b, s * 14.1 - .8 * s, .95, 1.1, 1.55, S.po_soda if s < 0 else S.po_firework, P.gold, .07, lamp=True)
        with k.at(0, D, 0, 180):                                             # 背面朝河
            ops = [(-32 + q * 6.4 + .8, z0, -32 + q * 6.4 + 5.0, z1, .24) for q in range(10) for z0, z1 in ((7.2, 9.4), (11.3, 13.5), (15.4, 17.6), (19.4, 21.4))]
            k.wall(-HW, HW, Z - .06, 22.42, T.panel, ops, reveal=P.white, zref=.12)
            for j, o in enumerate(ops): win(b, *o[:4], [pic(j), W[('o5', 'n1', 'n2')[j % 3]]], 4, 1, dep=.24, cellsx=2)
            for q in range(11): k.box(-32.2 + q * 6.4 - .3, -.25, Z, -32.2 + q * 6.4 + .3, .02, 22.42, P.cream, .04, 'NTB')
            for q in range(5): ac(b, -26 + q * 12, -.02, 3.4, 1.1, .4, .9); pipe(b, -28.8 + q * 12.8, 0, Z, 22.3, .06)
            k.wall(-8, 8, .9, 3.8, T.louver, y=-.04, zref=.9)
        c.prism(out, 0, 28.6)
    showcases(b); entrance(b); signs(b); roof(b)


def showcases(b):
    """六个有进深的主题橱窗 + 波浪边布棚。"""
    k, P, T, S, m, c, L = b.k, b.P, b.T, b.S, b.m, b.c, b.L
    with k.part('百货橱窗'), k.facing('W', *STORE):
        for i, (cx, t) in enumerate(((-24, 'spring'), (-16, 'gift'), (-8, 'bags'), (8, 'school'), (16, 'toy'), (24, 'trip'))):
            a, d = cx - 2.95, cx + 2.95
            k.wall(cx - 3.4, cx + 3.4, Z - .06, 5.62, P.ivory, [(a, .62, d, 4.36, .21)], reveal=P.gold)
            k.box(a - .3, -.16, Z - .05, d + .3, .02, .56, P.plinth, .03, 'NB'); k.box(a - .1, -.24, .54, d + .1, .16, .64, P.stone, .02, 'N')
            k.frame(a, .62, d, 4.36, .10, .07, .10, P.gold, 3, 1, mw=.045, zs=[3.62], back=False); k.glass(a + .05, .66, d - .05, 4.32, .16, m.glass, .012)
            k.new()                                  # 盒子里面
            k.emit([(a, .2, .64), (d, .2, .64), (d, 1.6, .64), (a, 1.6, .64)], P.lwood); k.emit([(a, 1.6, 4.36), (d, 1.6, 4.36), (d, .2, 4.36), (a, .2, 4.36)], P.white)
            k.emit([(a, .2, .64), (a, 1.6, .64), (a, 1.6, 4.36), (a, .2, 4.36)], P.cream); k.emit([(d, 1.6, .64), (d, .2, .64), (d, .2, 4.36), (d, 1.6, 4.36)], P.cream)
            k.pane(a, .64, d, 4.36, 1.6, S['bd_' + t], .8)
            for u in spread(a + .6, d - .6, 1.5):    # 射灯
                k.cyl(u, .6, 4.22, 4.36, .07, P.slate, 8, top=False); k.lathe([(0, 4.215), (.065, 4.22)], u, .6, m.lamp, 8)
            with k.at(cx, .25, .64):
                window_set(b, t, 5.9)
            scallop(b, a - .25, d + .25, -1.35, -.03, 4.32, 5.28, P.rose if i % 2 == 0 else P.sky, P.white, 14, .18)
            L.lamp((cx, -.9, 3.4), '#FFE9C4', 6, 'indoor')
            c.box(cx - 3.4, -.24, 0, cx + 3.4, .3, 5)
            if i in (0, 2, 4): L.spot('show_window_%d' % (i // 2 + 1), 'look', ('春装橱窗', '包袋橱窗', '玩具橱窗')[i // 2], (cx, -1.5, Z), (0, 1))
        L.stand((-23.2, -1.7, Z), (0, 1), 'stand', 'student'); L.stand((-9.0, -1.8, Z), (0, 1), 'phone', 'adult'); L.stand((16.6, -1.6, Z), (0, 1), 'stand', 'child'); L.stand((17.5, -1.9, Z), (-.2, 1), 'stand', 'adult')


def entrance(b):
    k, P, T, S, W, m, c, L, F = b.k, b.P, b.T, b.S, b.W, b.m, b.c, b.L, b.F
    with k.part('百货入口'), k.facing('W', *STORE):
        a, d = -3.0, 3.0
        k.wall(-3.4, 3.4, Z - .06, 5.62, P.ivory, [(a, .06, d, 4.5, 2.2)], reveal=P.cream)
        k.new(); k.emit([(a, -.02, Z + .004), (d, -.02, Z + .004), (d, 2.2, Z + .004), (a, 2.2, Z + .004)], P.ivory)
        k.prism(rrect(-2.62, .12, 2.62, 1.98, .1, 3), Z, Z + .010, P.gold, P.gold); k.prism(rrect(-2.52, .22, 2.52, 1.88, .1, 3), Z, Z + .016, P.ivory, P.cream); k.prism(rrect(-2.1, .45, 2.1, 1.70, .15, 3), Z + .004, Z + .024, P.maroon, P.maroon); k.pane(-3, .12, 3, 4.5, 3.4, S.bd_hall, .9)
        k.new(); k.emit([(a, 2.2, .1), (a, 3.4, .1), (a, 3.4, 4.5), (a, 2.2, 4.5)], P.cream); k.emit([(d, 3.4, .1), (d, 2.2, .1), (d, 2.2, 4.5), (d, 3.4, 4.5)], P.cream); k.emit([(a, 2.2, Z + .004), (d, 2.2, Z + .004), (d, 3.4, Z + .004), (a, 3.4, Z + .004)], P.sand); k.emit([(a, 3.4, 4.5), (d, 3.4, 4.5), (d, 2.2, 4.5), (a, 2.2, 4.5)], P.white)
        curtain(b, a, d, Z, 4.5, 2.05, [a + .05, -1.5, 1.5, d - .05], [2.55, 4.44], .09, .12, P.gold)
        for x in (-2.25, 0, 2.25):                   # 门扇：金框、拉手、门槛
            for s in ((-1, 1) if x == 0 else (0,)):
                u0, u1 = (x - .68, x + .68) if not s else (x + min(s * .02, s * 1.4), x + max(s * .02, s * 1.4))
                k.frame(u0, Z + .02, u1, 2.48, 2.07, .075, .06, P.gold, 1, 1, back=False); k.box(u0 + .08, 2.09, .3, u1 - .08, 2.12, .5, P.gold, 0, 'N')
                h = (x + s * .16) if s else x + .5
                k.box(h - .02, 1.99, .95, h + .02, 2.03, 1.75, P.brass, .008); [k.box(h - .012, 2.02, z, h + .012, 2.09, z + .03, P.brass, 0, 'SN') for z in (1.05, 1.62)]
        k.box(a, 2.0, Z, d, 2.2, Z + .03, P.brass, .01, 'B')
        # 弧形门楣雨棚：白金两色，底下一排灯泡
        path = [(3.75, .0), (3.75, -1.2)] + arc(0, -1.2, 3.75, 0, -180, 20)[1:] + [(-3.75, 0.)]
        path = [(x, y if y > -1.2 else -1.2 + (y + 1.2) * .42) for x, y in path]
        k.sweep(path[::-1], [(0, 4.62), (.06, 4.62), (.06, 4.72), (0, 4.78), (0, 5.28), (.08, 5.34), (.08, 5.46), (0, 5.5)], [P.gold, P.gold, P.gold, P.white, P.gold, P.gold, P.gold], thr=30)
        k.new(); k.emit([(x, y, 4.62) for x, y in path], P.offwhite, nrm=(0., 0., -1.), chk=False); k.emit([(x, y, 5.5) for x, y in path[::-1]], P.lgray, nrm=(0., 0., 1.), chk=False)
        for x, y in resample(path, .55):
            q = .93
            if y < -.2: k.lathe([(0, 4.54), (.045, 4.56), (.05, 4.60), (.03, 4.63)], x * q, y * q + .05, m.lamp, 6)
        # 店名灯箱顺着雨棚前沿弯，走到门口抬头也看得全
        F = [(u, -1.2 - 1.44 * math.sqrt(1 - (u / 3.6) ** 2)) for u in (-2.7 + 5.4 * i / 16 for i in range(17))]
        k.new()
        for i, ((x0, y0), (x1, y1)) in enumerate(zip(F, F[1:])): k.emit([(x0, y0, 5.58), (x1, y1, 5.58), (x1, y1, 6.525), (x0, y0, 6.525)], S.store, [(i / 16, 0), ((i + 1) / 16, 0), ((i + 1) / 16, 1), (i / 16, 1)], (1, 1), rnd=.9)
        k.sweep(F, [(-.16, 5.50), (.045, 5.50), (.045, 5.58), (0, 5.58)], P.gold); k.sweep(F, [(0, 6.525), (.045, 6.525), (.045, 6.61), (-.16, 6.61), (-.16, 5.50)], P.gold)
        for e in (0, -1):
            a, d = offset(F, .045)[e], offset(F, -.16)[e]
            q = [(*d, 5.5), (*a, 5.5), (*a, 6.61), (*d, 6.61)]; k.emit(q if e == 0 else q[::-1], P.gold)
        for i in (3, 8, 13): k.box(F[i][0] - .04, F[i][1] + .15, 5.45, F[i][0] + .04, F[i][1] + .27, 6.4, P.gold)
        for s in (-1, 1): rod(b, (s * 3.0, -.5, 7.0), (s * 3.0, -2.2, 5.45), .03, P.gold, 6)
        for s in (-1, 1):                            # 门口盆景
            k.cyl(s * 4.0, -1.35, Z, Z + .62, .30, P.white, 14, .40, .03); k.cyl(s * 4.0, -1.35, Z + .56, Z + .57, .36, P.soil, 14)
            [shrub(b, s * 4.0, -1.35, Z + .58 + q * .55, .46 - q * .1, .74 - q * .12, 'bush', 5, q) for q in range(3)]
            c.box(s * 4.0 - .4, -1.75, 0, s * 4.0 + .4, -.95, 1.4)
        c.box(-3, 2.0, 0, 3, 2.3, 5)
        L.spot('store_entrance', 'look', '潜川百货 正门', (0, -2.9, Z), (0, 1)); L.spot('store_guide', 'talk', '百货迎宾', (2.0, -2.6, Z), (0, 1)); L.stand((2.3, -1.2, Z), (0, -1), 'work', 'staff'); L.stand((-1.2, -3.6, Z), (.3, 1), 'chat', 'student'); L.stand((-.5, -3.2, Z), (-1, -.4), 'chat', 'student')
        L.lamp((0, -1.8, 4.2), '#FFE2A8', 9, 'indoor'); L.lamp((0, 1.2, 3.8), '#FFF1D8', 6, 'indoor'); L.sound('indoor', (0, 1, 2), 9)


def signs(b):
    """大屏、垂幅、竖招牌、屋顶大字。"""
    k, P, S, m, c, L = b.k, b.P, b.S, b.m, b.c, b.L
    with k.part('百货招牌'), k.facing('W', *STORE):
        k.box(-3.55, -.80, 7.0, 3.55, -.02, 11.05, P.slate, .06); k.box(-3.62, -.86, 6.9, 3.62, -.5, 7.06, P.gold, .02); k.box(-3.62, -.86, 10.98, 3.62, -.5, 11.14, P.gold, .02)
        k.pane(-3.3, 7.17, 3.3, 7.17 + 3.71, -.806, S.screen, .97)
        for s in (-1, 1):
            for z in (7.8, 10.2): k.bar([(s * 3.5, -.4, z), (s * 3.9, .0, z)], .08, .08, P.slate)
        for cx, n, w, z0, z1 in ((-16, 1, 3.3, 7.3, 20.5), (16, 2, 3.3, 7.3, 20.5), (-24, 3, 2.3, 9.0, 18.2), (24, 4, 2.3, 9.0, 18.2)):
            q = S['ban%d' % n]
            y = -.52
            for z in (z0, z1):
                k.tube([(cx - w / 2 - .15, y, z), (cx + w / 2 + .15, y, z)], .05, P.gold, 7)
                for s in (-1, 1): k.tube([(cx + s * .97, y, z), (cx + s * .97, .68 if z > 19 else .52, z)], .03, P.gold, 5); ball(b, cx + s * (w / 2 + .2), y, z, .08, P.gold, 8, 5)
            N = 10
            for f in (1, -1):
                for i in range(N):
                    a, d = i / N, (i + 1) / N
                    dy = lambda t: y - .10 * math.sin(math.pi * t) * (1 + .25 * math.sin(t * 9))
                    p = [(cx - w / 2, dy(a) - f * .006, z0 + (z1 - z0) * a), (cx + w / 2, dy(a) - f * .006, z0 + (z1 - z0) * a), (cx + w / 2, dy(d) - f * .006, z0 + (z1 - z0) * d), (cx - w / 2, dy(d) - f * .006, z0 + (z1 - z0) * d)]
                    sw = [.22 * math.sin(math.pi * t) for t in (a, a, d, d)]
                    if f > 0: k.emit(p, q, [(0, a), (1, a), (1, d), (0, d)], (1, 1), rnd=.2, sway=sw)
                    else: k.emit(p[::-1], P.offwhite, sway=sw[::-1])
        # 竖招牌：伸出墙外、两面有字
        x = 28.0
        for f, o in ((90, 1), (-90, -1)):
            with k.at(x + o * .22, -1.75, 0, f):
                k.pane(-1.0, 8.2, 1.0, 8.2 + 11.63, 0, S.blade, .9)
        k.box(x - .205, -2.86, 8.08, x + .205, -.64, 19.95, P.white, .05); k.box(x - .24, -2.92, 19.9, x + .24, -.62, 20.12, P.gold, .02); k.box(x - .24, -2.92, 7.94, x + .24, -.62, 8.12, P.gold, .02)
        for z in (9.4, 14, 18.6): k.box(x - .09, -.7, z - .1, x + .09, -.45, z + .1, P.slate)
        L.lamp((x, -2.4, 13), '#BFE6FF', 9, 'neon'); L.lamp((0, -3, 8.6), '#BFD9FF', 10, 'neon')
        # 屋顶大字
        X = 9.5
        for u in spread(X - 7.6, X + 7.6, 1.9):
            k.box(u - .06, 1.55, 27.84, u + .06, 1.67, 31.9, P.lgray, 0, 'B'); k.bar([(u, 1.62, 31.0), (u, 3.6, 27.85)], .07, .07, P.lgray, caps=False)
        for z in (28.9, 30.2, 31.7): k.box(X - 7.8, 1.52, z - .05, X + 7.8, 1.62, z + .05, P.lgray, 0)
        k.text('潜川百货', 2.9, .32, S.g_white, P.blue, X, 28.86, 1.5, gap=.78)
        for s, t in ((-1, '潜'),):
            k.cyl_y(X - 9.9, 1.32, 30.3, 1.25, .30, P.white, P.white, 28, back=True); k.cyl_y(X - 9.9, 1.26, 30.3, 1.05, .08, P.blue, P.blue, 28); k.text(t, 1.35, .10, S.g_white, P.white, X - 9.9, 29.62, 1.26)
            k.box(X - 9.96, 1.4, 27.84, X - 9.84, 1.55, 29.2, P.lgray, 0, 'B')


def roof(b):
    """屋顶乐园：摩天轮、旋转木马、水箱、冷却塔，两个转角穹顶。"""
    k, P, T, G, S, W, m, c, L, F = b.k, b.P, b.T, b.G, b.S, b.W, b.m, b.c, b.L, b.F
    z0 = 27.86
    with k.part('转角穹顶'), k.facing('W', *STORE):
        for s, h in ((-1, 4.6), (1, 3.2)):
            with k.at(s * 29., 5., 0):
                n = 20
                k.lathe([(4.25, 23.05), (4.25, 23.4), (4.05, 23.5), (4.05, 23.5 + h - .55), (4.35, 23.5 + h - .4), (4.62, 23.5 + h - .1), (4.62, 23.5 + h + .12), (4.3, 23.5 + h + .2)], 0, 0, [P.white, P.white, P.offwhite, P.white, P.white, P.gold, P.white], n, 24)
                zt = 23.5 + h + .2
                k.lathe([(4.2 * math.cos(math.radians(t)), zt + 3.5 * math.sin(math.radians(t))) for t in (0, 14, 28, 42, 56, 70, 81)], 0, 0, P.deep if s < 0 else P.teal, n, 50)
                for i in range(n // 2):
                    a = TAU * i * 2 / n
                    k.tube([(4.24 * math.cos(math.radians(t)) * math.cos(a), 4.24 * math.cos(math.radians(t)) * math.sin(a), zt + 3.54 * math.sin(math.radians(t))) for t in (0, 20, 40, 60, 81)], .06, P.gold, 4, caps=False)
                k.lathe([(.70, zt + 3.42), (.70, zt + 3.62), (.5, zt + 3.7), (.5, zt + 4.5), (.66, zt + 4.56), (.6, zt + 4.7), (.12, zt + 5.3), (.05, zt + 5.4), (.035, zt + 7.2), (0, zt + 7.25)], 0, 0, [P.gold, P.white, P.sky, P.gold, P.gold, P.gold, P.gold, P.silver, P.silver], 12, 40)
                for i in range(n):
                    a = 360 * (i + .5) / n
                    if 20 < (a - (45 if s < 0 else 135)) % 360 < 340:
                        with k.at(yaw=a + 90):
                            r = 4.05 * math.cos(math.pi / n)
                            k.frame(-.42, 23.95, .42, 23.5 + h - .85, -r - .05, .06, .06, P.white, 1, 1, zs=[23.5 + h - 1.6]); k.pane(-.38, 23.99, .38, 23.5 + h - .89, -r - .012, W[('n1', 'n2')[i % 2]])
    with k.part('屋顶乐园'), k.facing('W', *STORE):
        # 摩天轮：轴沿世界东西向，从广场看是正圆。局部 lx=-16 → 世界 y=22
        cx, cy, cz, R = -16., 9.6, 35.4, 6.1
        k.prism(rrect(cx - 6.6, cy - 3.4, cx + 6.6, cy + 3.4, .6, 4), z0 - .02, z0 + .30, P.white, P.sky, .04); k.box(cx - 2, cy - 4.2, z0, cx + 2, cy - 3.4, z0 + .15, P.white, .02, 'B')
        for s in (-1, 1):
            y = cy + s * 1.15
            for t in (-1, 1): k.bar([(cx + t * 4.6, y + s * .5, z0 + .28), (cx, y, cz)], .22, .22, P.white, up=(0, 1, 0))
            k.bar([(cx - 2.8, y + s * .30, z0 + 3.2), (cx + 2.8, y + s * .30, z0 + 3.2)], .12, .12, P.white); k.cyl_y(cx, y - .25 if s < 0 else y - .15, cz, .42, .4, P.rose, P.gold, 16, back=True)
        with k.mover('A_FerrisWheel', (cx, cy, cz)):
            with k.at(cx, cy, cz):
                for s in (-1, 1):
                    y = s * .55
                    for r, q in ((R, .085), (R * .62, .05)):
                        k.tube([(r * math.cos(TAU * i / 32), y, r * math.sin(TAU * i / 32)) for i in range(32)], q, P.white, 6, True)
                    for i in range(16):
                        a = TAU * i / 16; k.tube([(0, y * .8, 0), (R * math.cos(a), y, R * math.sin(a))], .035, P.pink if i % 2 else P.white, 5, caps=False)
                    k.cyl_y(0, (y - .06) if s < 0 else (y - .04), 0, .75, .10, P.rose, P.rose, 20, back=True)
                    for i in range(32):
                        a = TAU * (i + .5) / 32
                        if i % 2: k.box(R * math.cos(a) - .05, y + s * .10 - .03, R * math.sin(a) - .05, R * math.cos(a) + .05, y + s * .10 + .03, R * math.sin(a) + .05, m.lamp)
                k.cyl_y(0, -1.3, 0, .16, 2.6, P.silver, P.silver, 10, back=True)
                for i in range(12):                  # 球形吊舱，转起来也不会头朝下
                    a = TAU * i / 12
                    x, z = R * math.cos(a), R * math.sin(a)
                    k.tube([(x, -.56, z), (x, .56, z)], .05, P.silver, 5)
                    sp = P[('coral', 'lemon', 'mint', 'sky', 'rose', 'white')[i % 6]]
                    prof = [(.0, -.62), (.34, -.52), (.55, -.30), (.62, -.12), (.62, .12), (.55, .30), (.34, .52), (0, .62)]
                    with k.at(x, 0, z):
                        k.lathe_y(0, 0, 0, prof, [sp, sp, P.white, P.panelblue, P.white, sp, sp], 12, 50)
        with k.at(cx, cy, cz):
            L.mover('A_FerrisWheel', 'turn', (0, -1, 0), 360, 80, 'loop')
        k.box(cx + 7.4, cy - 2.2, z0, cx + 9.2, cy - .4, z0 + 2.3, P.pink, .04, 'B', top=P.white); k.box(cx + 7.2, cy - 2.4, z0 + 2.3, cx + 9.4, cy - .2, z0 + 2.5, P.rose, .03); k.pane(cx + 7.6, z0 + 1.0, cx + 9.0, z0 + 2.0, cy - 2.206, W.h1, .9)
        # 旋转木马
        mx, my = -2.6, 13.4
        k.cyl(mx, my, z0, z0 + .35, 3.0, P.rose, 24, bev=.04); k.cyl(mx, my, z0 + .3, z0 + 3.1, .5, P.gold, 12)
        n = 16
        for i in range(n):
            a, d = TAU * i / n, TAU * (i + 1) / n
            sp = P.rose if i % 2 else P.white
            p = lambda t, r, z: (mx + r * math.cos(t), my + r * math.sin(t), z0 + z)
            k.new(); k.emit([p(a, 3.3, 3.0), p(d, 3.3, 3.0), p(d, .3, 4.5), p(a, .3, 4.5)], sp); k.emit([p(a, 3.3, 2.55), p(d, 3.3, 2.55), p(d, 3.3, 3.0), p(a, 3.3, 3.0)], P.white if i % 2 else P.gold); k.emit([p(d, 3.3, 2.9), p(a, 3.3, 2.9), p(a, .3, 3.0), p(d, .3, 3.0)], P.cream, chk=False)
            if i % 2 == 0:
                u = p(a, 2.3, 0); k.tube([(u[0], u[1], z0 + .3), (u[0], u[1], z0 + 2.95)], .03, P.gold, 5)
                h = 1.0 + .3 * ((i // 2) % 2)
                with k.at(u[0], u[1], z0 + h, math.degrees(a) + 90):
                    k.box(-.42, -.13, -.16, .42, .13, .16, P[('white', 'sky', 'pink', 'lemon')[(i // 2) % 4]], .07); k.box(.28, -.09, .05, .52, .09, .48, P.white, .05); k.box(.40, -.08, .30, .74, .08, .50, P.white, .05)
                    for t in ((-.32, -.1), (.30, .12)): k.box(t[0] - .05, -.08, -.55, t[0] + .05, .08, -.12, P.white, .02)
        k.lathe([(.3, z0 + 4.45), (.3, z0 + 4.7), (.05, z0 + 5.2), (0, z0 + 5.25)], mx, my, P.gold, 10)
        # 设备间、水箱、冷却塔、管线
        k.box(14, 13.5, z0, 24, 22.5, z0 + 3.4, P.ivory, .04, 'B', top=P.mgray); k.box(13.8, 13.3, z0 + 3.4, 24.2, 22.7, z0 + 3.7, P.white, .04); k.box(17, 13.44, z0 + .1, 18.1, 13.5, z0 + 2.3, P.teal, .02, 'N'); k.wall(19.2, 23, z0 + 1.2, z0 + 2.7, T.louver, y=13.488, zref=z0 + 1.2)
        for x in (15.6, 18.6): k.cyl(x, 18, z0 + 3.7, z0 + 6.2, 1.2, P.aqua, 18, bev=.15); k.lathe([(1.23, z0 + 4.7), (1.23, z0 + 4.8), (1.2, z0 + 4.8)], x, 18, P.lgray, 18)
        k.tube([(16.4, 17.2, z0 + 4.1), (16.4, 13.1, z0 + 4.1), (16.4, 13.1, z0 + .3), (10, 13.1, z0 + .3)], .09, P.silver, 7); [k.box(x - .08, 13.02, z0 - .01, x + .08, 13.18, z0 + .24, P.gray, 0, 'B') for x in (10.4, 12.4, 14.6)]
        for x in (1.6, 5.4, 9.2):
            k.box(x, 18.4, z0 + .4, x + 3.2, 21.6, z0 + 2.9, P.lgray, .05, ''); [k.box(x + u - .1, y - .1, z0 - .01, x + u + .1, y + .1, z0 + .44, P.gray, 0, 'BT') for u in (.3, 2.9) for y in (18.7, 21.3)]; k.wall(x + .2, x + 3.0, z0 + .9, z0 + 1.9, T.louver, y=18.388, zref=z0 + .9); k.cyl(x + 1.6, 20, z0 + 2.9, z0 + 3.4, 1.15, P.gray, 16, top=False); k.lathe([(1.13, z0 + 3.05), (0, z0 + 3.05)], x + 1.6, 20, P.grille, 16)
        for i in range(5): ac(b, -26 + i * 1.7, 21.5, z0, 1.2, .5, 1.1)
        for x, y in ((-30, 12), (-31.4, 14.4), (24.8, 9.2)): k.cyl(x, y, z0, z0 + 1.0, .2, P.silver, 10); k.lathe([(0, z0 + .95), (.36, z0 + .95), (.36, z0 + 1.05), (0, z0 + 1.3)], x, y, P.silver, 10, 60)
        for x in (-6, -1.5, 3): L.lamp((x, 6, z0 + 3), '#FFD0E0', 8, 'neon')
        for x in (21, 24.5, 28):                     # 旗杆
            k.lathe([(.07, z0), (.045, z0 + 5.6), (.09, z0 + 5.62), (0, z0 + 5.8)], x, 2.6, [P.white, P.gold, P.gold], 7)
            q = P[('rose', 'white', 'sky')[int((x - 21) / 3.5)]]
            for f in (1, -1):
                p = [(x + .05, 2.6, z0 + 4.4), (x + 1.7, 2.75, z0 + 4.35), (x + 1.7, 2.75, z0 + 5.45), (x + .05, 2.6, z0 + 5.5)]
                k.new(); k.emit(p if f > 0 else [(u, v + .012, z) for u, v, z in p[::-1]], q, sway=[0, .7, .7, 0] if f > 0 else [0, .7, .7, 0][::-1], chk=False)


# ================================================================ 站前大厦（办公楼 + 屋顶花园）
def office(b):
    k, P, T, S, W, m, c, L, F = b.k, b.P, b.T, b.S, b.W, b.m, b.c, b.L, b.F
    HW, D, H1, HP = 21., 25., 4.7, 11.6
    of = lambda i: W['o%d' % (i % 6 + 1)]
    out = rrect(-HW, 0, HW, D, (1.6, 1.6, 0, 0), 4)
    with k.part('大厦裙楼'), k.facing('E', *OFFICE):
        # 二三层：横向长窗 + 遮阳格栅，南北转角也开窗
        def band(x0, x1, y0f, n, seed, grille=True):
            """一面墙的二三层：n 组长窗。"""
            w = (x1 - x0) / n
            ops = [(x0 + i * w + .35, z, x0 + (i + 1) * w - .35, z + 2.1, .26) for i in range(n) for z in (5.65, 9.0)]
            k.wall(x0, x1, H1, HP - .1, T.panel, ops, y=0., reveal=P.white, zref=H1)
            for i, o in enumerate(ops):
                q = max(2, round((o[2] - o[0]) / 1.5)); win(b, *o[:4], [of(i * 5 + j * 2 + seed) for j in range(q)], q, 1, dep=.26, cellsx=q, f=P.slate)
            if grille:
                for i in range(n):
                    for z in (7.9, 11.22): k.box(x0 + i * w + .15, -.62, z - .04, x0 + (i + 1) * w - .15, .0, z + .03, P.white, .01, 'N')
        band(-19.4, 19.4, 0, 6, 0)
        for x in spread(-19.4, 19.4, 38.8 / 6): k.box(x - .22, -.22, H1, x + .22, .02, HP - .1, P.lgray if abs(x) > 1 else P.lgray, .03, 'NTB')
        for s in (-1, 1):                            # 圆角
            q = arc(s * (HW - 1.6), 1.6, 1.6, 180 if s < 0 else 270, 270 if s < 0 else 360, 4)
            k.sweep(q, [(0, Z - .05), (0, .62), (-.02, .62), (-.02, H1), (0, H1), (0, HP)], [P.plinth, P.plinth, P.offwhite, P.offwhite, P.offwhite], thr=30)
            with k.at(s * HW, 0, 0, 90 * s):
                f = lambda u, v: (min(s * u, s * v), max(s * u, s * v))
                lo, hi = f(1.6, 25); band(lo, hi, 0, 4, 7 + s)
                if s < 0:                            # 南侧：咖啡店延伸过来
                    g = [(*[f(2.4, 7.0)[0], .7, f(2.4, 7.0)[1], 3.5], .3), (*[f(8.0, 12.6)[0], .7, f(8.0, 12.6)[1], 3.5], .3), (*[f(15.2, 16.4)[0], .12, f(15.2, 16.4)[1], 2.35], .3), (*[f(18.6, 22.8)[0], 1.2, f(18.6, 22.8)[1], 3.0], .25)]
                else:
                    g = [(*[f(2.4, 7.0)[0], .7, f(2.4, 7.0)[1], 3.5], .3), (*[f(9.0, 13.6)[0], 1.2, f(9.0, 13.6)[1], 3.0], .25), (*[f(15.6, 16.8)[0], .12, f(15.6, 16.8)[1], 2.35], .3), (*[f(18.6, 22.8)[0], 1.2, f(18.6, 22.8)[1], 3.0], .25)]
                k.wall(lo, hi, Z - .06, H1, T.wood if s < 0 and False else T.panel, g, reveal=P.white, zref=.12)
                for i, o in enumerate(g):
                    if o[1] < .5:
                        k.box(o[0], .2, Z, o[2], .3, o[3], P.teal, 0, 'NBT'); k.box(o[0] + .08, .165, .3, o[2] - .08, .2, 2.25, P.teal, .015, 'N'); k.box(o[2] - .24, .12, 1.0, o[2] - .19, .17, 1.3, P.silver); k.box(o[0] - .25, -.75, 2.5, o[2] + .25, .02, 2.6, P.white, .02, 'N')
                    else:
                        win(b, *o[:4], [W.r1, W.r2, W.h2] if s < 0 and i < 2 else [of(i + 2), of(i + 4), of(i)], 3, 1, dep=o[4], cellsx=3, zs=[o[3] - .6], f=P.choco if s < 0 and i < 2 else P.white)
                a, d = f(1.6, 15.2 if s < 0 else 15.6); k.box(a, -.08, Z - .05, d, .0, .60, P.plinth, .02, 'NB'); a, d = f(16.4 if s < 0 else 16.8, 25); k.box(a, -.08, Z - .05, d, .0, .60, P.plinth, .02, 'NB')
                if s < 0:
                    for i in (0, 1): scallop(b, g[i][0] - .2, g[i][2] + .2, -1.1, -.02, 3.42, 4.15, P.choco, P.cream, 12, .14)
                pipe(b, s * 24.5, 0, Z, HP, .05); pipe(b, s * 14.4, 0, Z, HP, .05); ac(b, s * 17.6, -.02, 3.1); ac(b, s * 13.9 if s > 0 else s * 13.7, -.02, 3.2) if s > 0 else None; meter(b, s * 17.3, 1.3); meter(b, s * 17.7, 1.3, 'lgray'); vent(b, s * 17.5, 2.2)
        with k.at(0, D, 0, 180):                     # 背面朝马路
            band(-HW, HW, 0, 7, 3, False)
            g = [(-18 + i * 6, 1.1, -14 + i * 6, 3.2, .25) for i in range(6)]
            k.wall(-HW, HW, Z - .06, H1, T.panel, g, reveal=P.white, zref=.12); k.box(-HW, -.08, Z - .05, HW, .0, .6, P.plinth, .02, 'NB')
            for i, o in enumerate(g): win(b, *o[:4], [of(i), of(i + 3)], 3, 1, dep=.25, cellsx=2)
            for x in (-20.3, -6.9, 7.1, 20.3): pipe(b, x, 0, Z, HP, .05)
            for x in (-12.9, -.9, 11.1): ac(b, x, -.02, 3.0); ac(b, x, -.02, 7.9)
        # 楼层线、女儿墙
        k.sweep(out, [(0, H1 - .1), (.10, H1 - .08), (.10, H1 + .28), (0, H1 + .30)], P.white, True, 24)
        k.sweep(out, [(0, HP - .12), (.16, HP - .08), (.16, HP + .16), (.04, HP + .2), (.04, HP + .95), (.10, HP + .97), (.10, HP + 1.08), (-.30, HP + 1.08), (-.30, HP + .3)], [P.white, P.white, P.white, P.offwhite, P.white, P.white, P.white, P.offwhite], True, 24)
        q = rrect(-HW, 0, HW, D, (1.6, 1.6, 0, 0), 2)
        i = next(i for i in range(len(q)) if abs(q[i][1]) < 1e-6 and q[i][0] < 0 and q[(i + 1) % len(q)][0] > 0)
        c.prism(q[:i + 1] + [(-5.6, 0), (-5.6, 2.3), (5.6, 2.3), (5.6, 0)] + q[i + 1:], 0, 4.2, False)      # 门厅是凹进去的，站得进人
        c.prism(q, 4.2, HP + 1.1); c.poly([(-5.6, 0, 4.2), (-5.6, 2.3, 4.2), (5.6, 2.3, 4.2), (5.6, 0, 4.2)])
        # 一层：咖啡店 | 门厅 | 终端服务中心
        gl = [(-19.2, .55, -14.6, 3.5, .3), (-13.9, .12, -11.9, 2.7, .5), (-11.2, .55, -7.6, 3.5, .3), (-5.6, .06, 5.6, 4.2, 2.6), (7.6, .55, 11.6, 3.5, .3), (12.3, .12, 14.5, 2.7, .5), (15.2, .55, 19.2, 3.5, .3)]
        k.wall(-19.4, 19.4, Z - .06, H1, P.offwhite, gl, reveal=P.white)
        for x0, x1 in ((-19.4, -13.9), (-11.9, -5.6), (5.6, 12.3), (14.5, 19.4)): k.box(x0, -.09, Z - .05, x1, .0, .5, T.wood if x0 < 0 else P.plinth, .02, 'NB', top=P.offwhite)
    with k.part('咖啡店豆与云'), k.facing('E', *OFFICE):
        k.box(-19.6, -.16, 3.62, -7.0, .02, 4.62, T.wood, .03, 'N'); k.box(-19.7, -.24, 4.58, -6.9, .02, 4.70, P.choco, .02, 'N'); k.sign(-15.9, 3.72, -11.9 + 0, 3.72 + .80, -.24, S.coffee, P.choco, .08, .02, .85, frame=.05)
        for o, q in ((gl[0], (W.r1, W.r2, W.r1)), (gl[2], (W.r2, W.r1))): win(b, *o[:4], list(q), len(q), 1, dep=.3, cellsx=len(q), zs=[2.85], f=P.choco)
        door2(b, -12.9, 1.0, .42, 2.7, P.choco, W.s3, P.gold, S.open)
        for x in (-19.0, -14.25, -11.55, -7.4): k.box(x - .05, -.42, 4.08, x + .05, -.15, 4.13, P.ink); k.lathe([(.10, 3.80), (.14, 3.80), (.13, 3.84), (.05, 3.98), (.015, 4.0), (.015, 4.10)], x, -.42, P.ink, 8); k.lathe([(0, 3.805), (.1, 3.81)], x, -.42, m.lamp, 8)
        scallop(b, -19.4, -14.4, -1.25, -.17, 3.36, 4.0, P.choco, P.cream, 14, .15)
        for i in range(3): shrub(b, -18.6 + i * 1.6, -.42, Z + .34, .4, .6, 'bush' if i % 2 else 'fern', 4, i)
        k.box(-19.2, -.72, Z, -14.8, -.14, Z + .40, P.wood, .02, 'BN', top=P.soil)
        with k.at(-10.0, -.52, Z): bench(b, 1.7, .44, .43, False)
        c.box(-19.3, -.75, 0, -14.7, 0, .9); c.box(-10.9, -.75, 0, -9.1, -.28, .43)
        L.prop('a_board', (-11.4, -1.5, Z), (0, -1)); L.prop('cafe_set', (-16.4, -2.4, Z), (0, -1)); L.prop('parasol_set', (-19.4, -2.9, Z), (0, -1))
        L.spot('coffee', 'shop', '咖啡店「豆与云」', (-12.9, -1.2, Z), (0, 1)); L.spot('coffee_bench', 'sit', '咖啡店门口的长凳', (-10.3, -.52, Z + .43), (0, -1)); L.stand((-9.5, -.52, Z + .43), (0, -1), 'sit', 'adult'); L.stand((-13.6, -2.0, Z), (.4, 1), 'queue', 'student'); L.stand((-14.9, -2.2, Z), (.5, -1), 'chat', 'adult'); L.stand((-14.5, -3.2, Z), (-.5, 1), 'chat', 'adult')
        L.lamp((-16.9, -.8, 3.0), '#FFD9A0', 6, 'indoor'); L.lamp((-9.4, -.8, 3.2), '#FFD9A0', 6, 'indoor')
    with k.part('终端服务中心'), k.facing('E', *OFFICE):
        k.box(7.0, -.16, 3.62, 19.6, .02, 4.62, P.white, .03, 'N'); k.box(6.9, -.24, 4.58, 19.7, .02, 4.70, P.green, .02, 'N'); k.sign(10.1, 3.70, 16.7, 3.70 + .88, -.22, S.care, None, rnd=.9)
        for o, q in ((gl[4], (W.h1, W.h2)), (gl[6], (W.h2, W.h1))): win(b, *o[:4], list(q), 2, 1, dep=.3, cellsx=2, zs=[2.85], f=P.white)
        door2(b, 13.4, 1.1, .42, 2.7, P.white, W.h2, P.silver, S.g_mint)
        k.box(7.3, -1.25, 3.42, 19.5, -.02, 3.56, P.white, .03, 'N'); k.box(7.3, -1.265, 3.46, 19.5, -1.24, 3.50, P.green, 0, 'N'); k.box(7.8, -1.1, 3.385, 19.0, -.95, 3.42, m.lamp, 0, 'T')
        k.cyl(18.9, -.95, Z, Z + 1.25, .05, P.silver, 8); k.box(18.62, -1.02, Z + 1.2, 19.18, -.88, Z + 2.0, P.green, .05); k.pane(18.67, Z + 1.27, 19.13, Z + 1.93, -1.026, S.po_coexist, .4); c.box(18.6, -1.05, 0, 19.2, -.85, 2)
        L.spot('care_center', 'look', '终端服务中心（免费检测）', (13.4, -1.3, Z), (0, 1)); L.stand((11.4, -1.7, Z), (0, -1), 'work', 'staff'); L.stand((15.6, -1.9, Z), (-.5, 1), 'stand', 'any'); L.lamp((13.4, -.7, 3.1), '#DFFBEF', 7, 'indoor')
    with k.part('大厦门厅'), k.facing('E', *OFFICE):
        a, d = -5.6, 5.6
        k.new(); k.emit([(a, 0, Z + .004), (d, 0, Z + .004), (d, 2.6, Z + .004), (a, 2.6, Z + .004)], m.floor, [(a, 0), (d, 0), (d, 2.6), (a, 2.6)], (1, 1)); k.wall(a, d, Z, 4.2, T.panel, y=4.4, zref=.12)
        # 电梯厅：木墙加名牌，两边各一部电梯
        k.box(-1.75, 4.31, Z, 1.75, 4.41, 4.2, P.wood, .02, 'BNT'); k.sign(-1.5, 3.62, 1.5, 3.62 + .375, 4.27, S.tower, P.white, .05, .01, .9, frame=.04)
        for s in (-1, 1):
            x = s * 3.55
            k.box(x - .98, 4.33, Z, x - .78, 4.41, 2.62, P.silver, .015, 'BN'); k.box(x + .78, 4.33, Z, x + .98, 4.41, 2.62, P.silver, .015, 'BN'); k.box(x - .785, 4.336, 2.42, x + .785, 4.41, 2.61, P.silver, 0, 'NEW')
            for g in (-1, 1): k.box(x + (g - 1) * .39 + .006, 4.365, Z + .02, x + (g + 1) * .39 - .006, 4.39, 2.42, P.lgray, .008, 'NT'); k.box(x + g * .06 - .012, 4.352, Z + .1, x + g * .06 + .012, 4.366, 2.36, P.white, 0, 'N')
            k.box(x - .34, 4.30, 2.70, x + .34, 4.41, 2.90, P.ink, .015, 'N'); k.text('1' if s < 0 else '3', .16, .008, P.amber, P.amber, x + .14, 2.725, 4.30); k.loft([[(x - .22, 4.296, 2.75), (x - .10, 4.296, 2.75)], [(x - .165, 4.296, 2.85), (x - .155, 4.296, 2.85)]], P.amber, False)
            k.box(x - s * 1.24 - .06, 4.36, 1.02, x - s * 1.24 + .06, 4.41, 1.32, P.silver, .01, 'N'); k.box(x - s * 1.24 - .025, 4.35, 1.14, x - s * 1.24 + .025, 4.36, 1.19, m.lamp, 0, 'N')
            k.cyl(s * 5.05, 3.85, Z, Z + .55, .27, P.white, 14, .36, .03); k.cyl(s * 5.05, 3.85, Z + .49, Z + .5, .32, P.soil, 14); [shrub(b, s * 5.05, 3.85, Z + .5 + q * .42, .42 - q * .06, .7, 'bush' if q else 'fern', 5, q + 9) for q in range(3)]
            k.box(s * 3.4 - 1.5, 3.25, 4.16, s * 3.4 + 1.5, 3.40, 4.2, m.lamp, 0, 'T')
        k.new(); k.emit([(a, 2.6, .1), (a, 4.4, .1), (a, 4.4, 4.2), (a, 2.6, 4.2)], P.offwhite); k.emit([(d, 4.4, .1), (d, 2.6, .1), (d, 2.6, 4.2), (d, 4.4, 4.2)], P.offwhite); k.emit([(a, 4.4, 4.2), (d, 4.4, 4.2), (d, 2.6, 4.2), (a, 2.6, 4.2)], P.white); k.emit([(a, 2.6, Z), (d, 2.6, Z), (d, 4.4, Z), (a, 4.4, Z)], m.floor, [(a, 2.6), (d, 2.6), (d, 4.4), (a, 4.4)], (1, 1))
        curtain(b, a, -1.5, Z, 4.2, 2.5, spread(a + .05, -1.5, 1.35), [Z + .05, 2.6, 4.14], .07, .12); curtain(b, 1.5, d, Z, 4.2, 2.5, spread(1.5, d - .05, 1.35), [Z + .05, 2.6, 4.14], .07, .12)
        # 旋转门：圆筒凸在玻璃外面，碰撞体也跟着凸出来
        c.prism(circle(0, 2.5, 1.5, 12), 0, 2.72)
        for s in (-1, 1):
            q = arc(0, 2.5, 1.45, 270 + s * 38, 270 + s * 90, 5) if s > 0 else arc(0, 2.5, 1.45, 180, 232, 5)
            k.sweep(q, [(0, Z + .05), (0, 2.42)], m.glass); k.sweep(q[::-1], [(.03, Z + .05), (.03, 2.42)], m.glass); k.sweep(q, [(.03, Z), (.03, Z + .12), (-.05, Z + .12), (-.05, Z)], P.silver)
        k.cyl(0, 2.5, 2.42, 2.72, 1.56, P.white, 24, bev=.04, bot=True); k.lathe([(1.575, 2.5), (1.575, 2.58)], 0, 2.5, P.green, 24); k.cyl(0, 2.5, Z, Z + .02, 1.5, P.silver, 24); k.cyl(0, 2.5, Z, 2.42, .05, P.silver, 8, top=False)
        for t in range(4):
            with k.at(0, 2.5, 0, 35 + 90 * t): k.frame(.05, Z + .05, 1.36, 2.38, -.025, .06, .05, P.silver, 1, 1, back=True, outer=True); k.glass(.1, Z + .1, 1.32, 2.33, -.01, m.glass, .01)
        k.box(a, 2.46, 2.72, d, 2.7, 2.85, P.white, 0, 'EW')
        for x in (-5.0, 5.0): k.cyl(x, .25, Z, 4.25, .27, P.white, 18, top=False); k.cyl(x, .25, Z - .02, .42, .33, P.lgray, 18, bev=.03); k.lathe([(.28, 3.6), (.285, 3.7), (.28, 3.8)], x, .25, P.green, 18); c.box(x - .28, 0, 0, x + .28, .55, 4.3)
        k.box(-6.4, -2.2, 4.28, 6.4, .02, 4.60, P.white, .05, 'N'); k.box(-6.3, -2.215, 4.36, 6.3, -2.19, 4.42, P.green, 0, 'N'); k.sign(-4.0, 4.66, 4.0, 4.66 + 1.0, -2.0, S.tower, P.slate, .14, .02, .9, frame=.05)
        for x in (-3, 0, 3): k.box(x - .7, -1.4, 4.255, x + .7, -1.2, 4.285, m.lamp, 0, 'T')
        with k.at(5.58, 1.3, 0, -90):                # 门厅侧墙上的楼层索引
            k.box(-1.0, -.05, 1.0, 1.0, 0, 3.0, P.slate, .02, 'N')
            for i in range(4): k.pane(-.86, 2.5 - i * .44, .86, 2.5 - i * .44 + .358, -.056, S['of%d' % i], .7)
        for s in (-1, 1): planter_box(b, s * 7.0 - .0, -.9, 1.4, .7, .55, s)
        L.spot('office_lobby', 'look', '站前大厦 楼层索引', (4.0, 1.1, Z), (1, 0)); L.stand((-2.6, -1.6, Z), (.3, -1), 'phone', 'adult'); L.stand((3.4, -2.6, Z), (0, -1), 'stand', 'adult'); L.lamp((0, .6, 3.8), '#FFF6E8', 8, 'indoor'); L.lamp((0, 3.4, 3.8), '#FFF1D8', 7, 'indoor')
    tower(b, of)


def door2(b, x, hw, y, zt, fr, pic, metal, sgn=None):
    """双开门：框、门扇、拉手、门槛、门楣小牌。"""
    k, P = b.k, b.P
    k.box(x - hw, y - .04, 2.28, x + hw, y + .1, zt + .02, fr, 0, 'NEWT')
    if sgn is not None: k.pane(x - .42, 2.34, x + .42, 2.34 + .315, y - .05, sgn, .8)
    for s in (-1, 1):
        a, d = (x - hw + .01, x - .005) if s < 0 else (x + .005, x + hw - .01)
        k.frame(a, Z + .02, d, 2.28, y, .09, .06, fr, 1, 1, zs=[.66], back=False); k.pane(a + .07, .7, d - .07, 2.22, y + .05, pic, .8); k.pane(a + .07, .2, d - .07, .64, y + .04, fr, 0.); k.box(x + s * .11 - .018, y - .07, 1.0, x + s * .11 + .018, y - .03, 1.55, metal, 0)
    k.box(x - .05, y + .062, Z, x + .05, y + .075, 2.28, P.ink, 0, 'BT')      # 门缝后的挡条
    k.box(x - hw, -.05, Z - .02, x + hw, y + .1, Z + .02, P.silver, 0, 'BN')


def planter_box(b, x, y, w, d, h, seed=0, kinds=('f_white', 'f_pink')):
    k, P = b.k, b.P
    q = rect(x - w / 2, y - d / 2, x + w / 2, y + d / 2)
    k.sweep(q, [(0, Z - .02), (0, Z + h), (-.07, Z + h), (-.07, Z + h - .09)], [P.white, P.white, P.offwhite], True); k.new(); k.emit([(u, v, Z + h - .08) for u, v in q], P.soil)
    flowers(b, q, Z + h - .1, kinds, .36, .42, 50 + int(seed), .05); b.c.box(x - w / 2, y - d / 2, 0, x + w / 2, y + d / 2, Z + h + .2)


def tower(b, of):
    k, P, T, S, W, m, c, L, F = b.k, b.P, b.T, b.S, b.W, b.m, b.c, b.L, b.F
    HP, X0, X1, Y0, Y1, FH, N = 11.6, -16., 14., 6.5, 24., 3.7, 5
    ZT = HP + .3 + FH * N
    with k.part('大厦塔楼'), k.facing('E', *OFFICE):
        z0 = HP + .3
        k.new(); k.emit([(-20.7, .3, z0), (20.7, .3, z0), (20.7, 24.7, z0), (-20.7, 24.7, z0)], P.stone)
        def face(x0, x1, n, seed, blinds=True, core=None):
            w = (x1 - x0) / n
            ops = [(x0 + i * w + (.46 if i == 0 else .16), z0 + j * FH + .75, x0 + (i + 1) * w - (.46 if i == n - 1 else .16), z0 + j * FH + 3.25, .3) for i in range(n) for j in range(N)]
            k.wall(x0, x1, z0, ZT, P.offwhite, ops, reveal=P.white)
            for q, o in enumerate(ops): win(b, *o[:4], of(q * 7 + seed + q // N), 2, 1, dep=.3, zs=[o[1] + 1.85], f=P.slate, sill=False)
            for j in range(N):
                z = z0 + j * FH
                k.box(x0 - .02, -.14, z + .20, x1 + .02, .02, z + .60, P.white, .02, 'N')
                if blinds: k.box(x0 + .1, -.80, z + 3.36, x1 - .1, .0, z + 3.44, P.white, .01, 'N'); [k.box(x0 + .1, -.80, z + 3.36 - .16 * t, x1 - .1, -.74, z + 3.36 - .16 * t + .05, P.lgray, 0, 'N') for t in (1, 2)]
            for i in range(n + 1):
                if blinds and i % 2 == 0: k.box(x0 + i * w - .07, -.72, z0, x0 + i * w + .07, .02, ZT, P.white, .015, 'NTB')
        with k.at(0, Y0, 0): face(X0, X1 - 6., 8, 0)
        with k.at(X0, 0, 0, -90): face(-Y1, -Y0, 6, 2)
        with k.at(X1, 0, 0, 90): face(Y0, Y1, 6, 5)
        with k.at(0, Y1, 0, 180): face(-X1, -X0, 10, 9, False); [ac(b, -10 + i * 7.5, -.02, z0 + 3.7 * j + .02) for i in range(3) for j in (1, 3)]
        # 绿色竖带：电梯厅，藤蔓墙
        a = X1 - 6.
        with k.at(0, Y0 - .9, 0):
            k.box(a, 0, z0, X1 + .03, 1.2, ZT + 2.6, P.green, .05, 'B'); k.box(a + .45, -.05, z0 + .4, a + 2.6, .02, ZT + 2.2, P.navy, .02, 'N')
            for j in range(N): win(b, a + 3.2, z0 + j * FH + .9, X1 - .6, z0 + j * FH + 3.0, W.n1 if j % 2 else W.n2, 2, 1, y=-.32, dep=.3, f=P.white, sill=False); k.box(a + 3.1, -.10, z0 + j * FH + .8, X1 - .5, .0, z0 + j * FH + 3.1, P.white, .02, 'N')
            k.text('站前大厦', 1.45, .10, S.g_white, P.lgray, a + 1.52, ZT - .8, -.05, vertical=True, gap=.4)
        # 檐口、屋顶花园
        q = rect(X0, Y0, X1, Y1)
        k.sweep(q, [(0, ZT - .1), (.5, ZT + .05), (.5, ZT + .35), (.1, ZT + .40), (.1, ZT + 1.35), (.18, ZT + 1.35), (.18, ZT + 1.48), (-.22, ZT + 1.48), (-.22, ZT + .5)], [P.white, P.white, P.white, P.offwhite, P.white, P.white, P.white, P.offwhite], True, 24)
        k.new(); k.emit([(x, y, ZT + .5) for x, y in q], P.sand)
        zr = ZT + .5
        for x in (-13, -9, -5):                      # 花架
            for y in (9, 13): k.box(x - .12, y - .12, zr, x + .12, y + .12, zr + 2.7, P.white, .02, 'B')
        for y in (9, 13): k.box(-13.8, y - .08, zr + 2.62, -4.2, y + .08, zr + 2.84, P.white, .02)
        for i in range(12): k.box(-13.5 + i * .82, 8.0, zr + 2.84, -13.42 + i * .82, 14.0, zr + 2.98, P.wood, 0)
        for i in range(7): k.card(-13 + i * 1.3, 8.9 - .015 * (i % 3), zr + 1.3, 1.7, 1.6, 0, F.ivy, sway=(.4, 0), ao=(1., .85))
        for i, (x, y, w, d) in enumerate(((-9, 7.6, 12, 1.2), (5, 16, 1.2, 8), (-12, 21, 6, 1.4), (-1, 21.6, 8, 1.2))):
            q = rect(x - w / 2, y - d / 2, x + w / 2, y + d / 2)
            k.sweep(q, [(0, zr), (0, zr + .55), (-.08, zr + .55), (-.08, zr + .4)], [P.wood, P.wood, P.wood], True); k.new(); k.emit([(u, v, zr + .45) for u, v in q], P.soil); flowers(b, q, zr + .43, ('f_pink', 'f_yellow', 'f_white', 'bush'), .7, .7, 70 + i, .1)
        for x, y in ((1.2, 9.6), (1.4, 13), (-1.6, 18)): L.prop('sakura_young', (x, y, zr), 'E')
        k.box(8.6, 12, zr - .1, 13.4, 22, zr + 3.2, P.offwhite, .04, 'B', top=P.mgray); k.box(8.4, 11.8, zr + 3.1, 13.6, 22.2, zr + 3.4, P.white, .04)
        for y in (14, 18.4): k.cyl(11, y, zr + 3.4, zr + 5.6, 1.1, P.aqua, 18, bev=.12); k.lathe([(1.13, zr + 4.4), (1.13, zr + 4.5), (1.1, zr + 4.5)], 11, y, P.lgray, 18)
        k.tube([(11, 12.9, zr + 3.8), (11, 11.4, zr + 3.8), (11, 11.4, zr + .3), (6.5, 11.4, zr + .3)], .08, P.silver, 7)
        k.tube([(12.6, 21, zr + 3.4), (12.6, 21, zr + 8.6)], [.07, .03], P.silver, 6)
        for z in (5.2, 6.4, 7.4): k.box(12.0, 20.97, zr + z, 13.2, 21.03, zr + z + .05, P.silver)
        ball(b, 12.6, 21, zr + 8.7, .13, P.red, 8, 5)
        # 裙楼露台：花坛、木甲板、垂下来的常春藤
        z = z0
        k.box(-15.6, 1.0, z, 7.4, 4.4, z + .08, T.deck, 0, 'B')
        for i, (x0, x1) in enumerate(((-20.2, -8), (-7, 6), (8, 20.2))):
            q = rect(x0, .45, x1, 1.35); k.sweep(q, [(0, z), (0, z + .62), (-.08, z + .62), (-.08, z + .5)], P.white, True); k.new(); k.emit([(u, v, z + .54) for u, v in q], P.soil); flowers(b, q, z + .52, ('bush', 'f_white', 'f_pink', 'fern'), .75, .8, 80 + i, .1)
            x = x0 + .4
            rng = random.Random(i)
            while x < x1 - .4:
                h = rng.uniform(1.0, 2.6); k.card(x, -.235 - rng.random() * .05, HP + 1.12 - h, 1.25, h, 0, F.ivy, sway=(.35, 0), ao=(1., .9)); k.card(x + .5, .08, HP + 1.06, 1.1, .5, 78, F.bush, tilt=20); x += rng.uniform(.8, 1.7)
        q = rect(16.2, 3, 20.2, 22); k.sweep(q, [(0, z), (0, z + .55), (-.08, z + .55), (-.08, z + .4)], P.white, True); k.new(); k.emit([(u, v, z + .46) for u, v in q], P.soil); flowers(b, q, z + .44, ('bush', 'fern', 'f_yellow', 'grass'), 1.1, .9, 88, .2)
        for x, y in ((18.2, 6), (18.2, 12), (18.2, 18)): L.prop('sakura_young', (x, y, z + .46), 'E')
        for i, x in enumerate((-13, -8.5, -4)):       # 露台座
            k.cyl(x, 2.9, z + .08, z + .80, .04, P.white, 6); k.cyl(x, 2.9, z + .78, z + .82, .5, P.white, 14, bot=True)
            for s in (-1, 1): k.box(x + s * .85 - .2, 2.7, z + .08, x + s * .85 + .2, 3.1, z + .5, P.wood, .02, 'B')
            k.tube([(x, 2.9, z + .8), (x, 2.9, z + 2.62)], .03, P.white, 6); k.lathe([(1.2, z + 2.1), (.06, z + 2.55), (0, z + 2.6)], x, 2.9, P.mint if i % 2 else P.white, 10, 20); k.lathe([(0, z + 2.53), (1.2, z + 2.09)], x, 2.9, P.lgray, 10, 60)


# ================================================================ 家庭餐厅「太阳蛋」
def diner(b):
    k, P, T, S, W, m, c, L, F = b.k, b.P, b.T, b.S, b.W, b.m, b.c, b.L, b.F
    H = 4.0
    q = 4 * math.sqrt(2)
    # 每面墙：(起点, 终点)，外面在行进方向右侧
    D = DINER
    with k.part('太阳蛋外墙'):
        for i in range(5):
            (ax, ay), (bx, by) = D[i], D[(i + 1) % 5]
            n = math.hypot(bx - ax, by - ay)
            yaw = math.degrees(math.atan2(by - ay, bx - ax))
            with k.at(ax, ay, 0, yaw):               # 局部 x 沿墙走，-y 朝外
                if i == 0:                           # 南：后勤
                    ops = [(3, 1.2, 5.6, 2.6, .2), (8, .12, 9.1, 2.3, .25), (11, 1.2, 13.6, 2.6, .2), (16, 1.2, 18.6, 2.6, .2)]
                elif i == 1:                         # 东：露台
                    ops = [(1.0 + j * 5.2, 1.05, 5.0 + j * 5.2, 3.05, .24) for j in range(4)]
                elif i == 2:                         # 东北切角：大门
                    ops = [(q / 2 - 1.5, .12, q / 2 + 1.5, 3.0, .7)]
                elif i == 3:                         # 北：对着西口步道
                    ops = [(1.0 + j * 4.5, 1.05, 4.6 + j * 4.5, 3.05, .24) for j in range(4)]
                else:                                # 西：朝马路
                    ops = [(1.4 + j * 5.0, 1.05, 5.0 + j * 5.0, 3.05, .24) for j in range(5)]
                k.wall(0, n, Z - .06, 1.0, T.brick, [o for o in ops if o[1] < 1.0], zref=.0, reveal=P.cream); k.wall(0, n, 1.0, H + .1, P.cream, ops, reveal=P.white)
                last = 0
                for o in [o for o in ops if o[1] < .5] + [(n, 0, n, 0)]:
                    k.box(last, -.10, Z - .05, o[0], .0, .34, P.plinth, .02, 'NB'); k.box(last, -.085, .96, o[0], .0, 1.045, P.offwhite, .02, 'N'); last = o[2]
                for j, o in enumerate(ops):
                    if i == 2: continue
                    if o[1] < .5:
                        k.box(o[0], .15, Z, o[2], .25, 2.3, P.olive, 0, 'NBTEW'); k.box(o[0] + .08, .115, .3, o[2] - .08, .15, 2.2, P.olive, .015, 'N'); k.box(o[2] - .22, .07, 1.0, o[2] - .17, .12, 1.3, P.silver); k.box(o[0] - .2, -.7, 2.5, o[2] + .2, .02, 2.6, P.brick, .02, 'N')
                        continue
                    if i in (1, 3):                  # 看得到里面的卡座
                        k.frame(o[0], o[1], o[2], o[3], .12, .08, .09, P.choco, 3, 1, zs=[2.56], back=False); k.glass(o[0] + .06, o[1] + .06, o[2] - .06, o[3] - .06, .17, m.glass, .012); k.box(o[0] - .08, -.13, o[1] - .08, o[2] + .08, .12, o[1] + .006, P.offwhite, .015, 'N')
                        cx = (o[0] + o[2]) / 2
                        for s in (-1, 1):            # 卡座
                            k.box(cx + s * 1.02 - .28, .36, .15, cx + s * 1.02 + .28, 1.6, .58, P.red, .06, 'B'); k.box(cx + s * 1.42 - .13, .32, .15, cx + s * 1.42 + .13, 1.64, 1.28, P.red, .06, 'B'); k.box(cx + s * 1.42 - .15, .30, 1.24, cx + s * 1.42 + .15, 1.66, 1.32, P.wood, .02)
                        k.box(cx - .42, .40, .82, cx + .42, 1.56, .87, P.lwood, .02); k.cyl(cx, .98, .13, .82, .05, P.slate, 8, top=False)
                        k.cyl(cx - .12, .74, .87, .885, .13, P.white, 12); k.lathe([(.05, .885), (.05, .90), (.02, .92), (0, .92)], cx - .12, .74, P.yellow, 8, 60); k.cyl(cx + .16, .62, .87, .99, .035, P.sky, 7); k.box(cx + .2, 1.36, .87, cx + .34, 1.42, 1.08, P.coral, .01)
                        k.tube([(cx, .98, 2.3), (cx, .98, 3.6)], .012, P.ink, 4); k.lathe([(.24, 2.02), (.10, 2.24), (.03, 2.32)], cx, .98, P.orange, 12, 50); k.lathe([(0, 2.06), (.21, 2.04)], cx, .98, m.lamp, 12)
                    else:
                        win(b, *o[:4], [W.r1, W.r2, W.r1] if i == 4 else [W.o5, W.n1], 3, 1, dep=o[4], cellsx=3 if i == 4 else 2, zs=[o[3] - .5], f=P.choco)
                    if i in (1, 3, 4): scallop(b, o[0] - .15, o[2] + .15, -1.05, -.02, 2.98, 3.72, P.orange, P.white, 12, .15)
                if i == 0: ac(b, 7, -.02, 2.7); ac(b, 14.6, -.02, 1.6); ac(b, 14.6, -.02, 2.5); pipe(b, .5, 0, Z, H); pipe(b, n - .5, 0, Z, H); meter(b, 10, 1.3); vent(b, 6.6, 1.8, .6, .5); k.box(19.6, -.7, Z, 21.4, -.1, 1.2, P.teal, .04, 'B', top=P.slate); b.c.box(19.6, -.7, 0, 21.4, 0, 1.2)
                if i == 4: pipe(b, .4, 0, Z, H); pipe(b, n - .4, 0, Z, H)
                if i == 1: adframe(b, 21.5, 1.35, .62, .465, S.menu_egg, P.choco, .05)
                if i == 3: pipe(b, n - .35, 0, Z, H); adframe(b, .5, 1.35, .62, .465, S.menu_egg, P.choco, .05)
        c.prism(D, 0, 6.6)
        # 室内：地面、里墙、天花
        k.new(); k.emit([(x, y, .13) for x, y in offset(D, -.1, True)], P.lwood); k.emit([(x, y, 3.5) for x, y in offset(D, -.2, True)][::-1], P.cream)
        inner = offset(D, -3.4, True); k.sweep(inner, [(0, .13), (0, 3.5)], P.peach, True)
        for (x0, y0), (x1, y1) in zip(offset(D, -.02, True), inner):                      # 每个转角一道隔断，从窗里看不到外墙背面
            k.new(); k.emit([(x0, y0, .13), (x1, y1, .13), (x1, y1, 3.5), (x0, y0, 3.5)], P.cream, chk=False); L_ = math.hypot(x1 - x0, y1 - y0); ox, oy = (y1 - y0) / L_ * .05, -(x1 - x0) / L_ * .05; k.emit([(x1 - ox, y1 - oy, .13), (x0 - ox, y0 - oy, .13), (x0 - ox, y0 - oy, 3.5), (x1 - ox, y1 - oy, 3.5)], P.cream, chk=False)
        for i, (x, y, f, s) in enumerate(((-51.42, -34, 'E', 'po_soda'), (-51.42, -27, 'E', 'po_read'), (-51.42, -21, 'E', 'menu'), (-58, -16.42, 'N', 'po_sakura'), (-64, -16.42, 'N', 'menu'))):
            with k.facing(f, x, y): adframe(b, 0, 1.4, 1.2, 1.5 if s != 'menu' else .9, S[s], P.wood, .04)
        L.lamp((-49.6, -28, 2.6), '#FFC98A', 9, 'indoor'); L.lamp((-60, -14.6, 2.6), '#FFC98A', 9, 'indoor')
    with k.part('太阳蛋屋顶'):
        eave, top = offset(D, .55, True), offset(D, -1.05, True)
        # 双折屋顶
        k.sweep(D, [(-.05, H), (.52, H), (.58, H + .04), (.58, H + .20), (.48, H + .22)], [P.white, P.white, P.brick, P.brick], True, 20)
        n = len(D)
        lo, md, hi = [offset(D, d, True) for d in (.50, -.12, -1.3)]
        for i in range(n):
            j = (i + 1) % n
            for (pa, za), (pb, zb) in (((lo, H + .20), (md, H + 1.18)), ((md, H + 1.18), (hi, H + 2.15))):
                A, B, C, E = (*pa[i], za), (*pa[j], za), (*pb[j], zb), (*pb[i], zb)
                ux, uy = B[0] - A[0], B[1] - A[1]; q_ = math.hypot(ux, uy); ux, uy = ux / q_, uy / q_
                s_ = lambda p: (p[0] - A[0]) * ux + (p[1] - A[1]) * uy
                hgt = math.dist(((B[0] + A[0]) / 2, (B[1] + A[1]) / 2, za), ((C[0] + E[0]) / 2, (C[1] + E[1]) / 2, zb))
                k.new(); k.emit([A, B, C, E], T.roof, [(s_(A), 0), (s_(B), 0), (s_(C), 1), (s_(E), 1)], (q_, 1.0))
            for pa, za, pb, zb in ((lo, H + .22, md, H + 1.2), (md, H + 1.2, hi, H + 2.17)): k.tube([(*pa[i], za), (*pb[i], zb)], .09, P.brick, 6)
        k.sweep(hi, [(-.02, H + 2.10), (.10, H + 2.10), (.10, H + 2.26), (-.2, H + 2.26), (-.2, H + 1.9)], P.white, True, 20); k.new(); k.emit([(x, y, H + 1.95) for x, y in hi], P.mgray)
        zr = H + 1.95
        k.box(-66, -34, zr, -62, -31, zr + 1.5, P.lgray, .05, 'B'); k.wall(-65.8, -62.2, zr + .3, zr + 1.2, T.louver, y=-34.012, zref=zr + .3)
        for x, y in ((-56, -33), (-54, -33), (-56, -31)): k.cyl(x, y, zr, zr + .9, .22, P.silver, 10); k.lathe([(0, zr + .85), (.4, zr + .85), (.4, zr + .95), (0, zr + 1.25)], x, y, P.silver, 10, 60)
        k.box(-60.6, -24.6, zr - .3, -59.2, -23.4, zr + 2.0, T.brick, .03, 'B'); k.box(-60.8, -24.8, zr + 1.95, -59.0, -23.2, zr + 2.15, P.white, .03); k.cyl(-59.9, -24, zr + 2.1, zr + 2.6, .22, P.brick, 10)
        for i in range(3): ac(b, -67 + i * 1.6, -26, zr, 1.1, .45, 1.0)
        # 屋顶招牌两块
        for f, x, y in (('E', -48.2, -27.8), ('N', -62.0, -13.2)):
            with k.facing(f, x, y):
                w = 8.0; h = w * 232 / 1024
                k.sign(-w / 2, H + .86, w / 2, H + .86 + h, -.42, S.egg_sign, P.white, .22, .04, .95, frame=.08)
                for u in (-3.2, 0, 3.2): k.box(u - .06, -.2, H + .3, u + .06, .5, H + 1.2, P.slate, 0, 'B'); k.tube([(u, -.36, H + 2.66), (u, -.36, H + 2.9), (u, -1.0, H + 3.02), (u, -1.06, H + 2.90)], .02, P.slate, 5); k.box(u - .16, -1.16, H + 2.82, u + .16, -.96, H + 2.92, P.slate, .02)
    with k.part('太阳蛋门廊'), k.at(-50, -15, 0, 135):                       # 切角朝东北
        hw = q / 2
        fr = P.choco
        door2(b, 0, 1.0, .5, 2.75, fr, W.r1, P.gold, S.open)
        for s in (-1, 1):
            a, d = (-1.5, -1.0) if s < 0 else (1.0, 1.5)
            k.frame(a, Z, d, 2.75, .5, .06, .06, fr, 1, 1); k.pane(a + .04, Z + .04, d - .04, 2.72, .55, W.r2.sub(.2, 0, .5, 1), .8)
        k.box(-1.5, .46, 2.74, 1.5, .6, 3.0, fr, 0, 'NEWT')
        for s in (-1, 1):                            # 门廊柱 + 山花
            k.box(s * 2.0 - .16, -1.7, Z, s * 2.0 + .16, -1.38, 3.1, P.white, .03, 'TB'); k.box(s * 2.0 - .24, -1.78, Z - .02, s * 2.0 + .24, -1.30, .95, T.brick, .03, 'B', top=P.offwhite); c.box(s * 2.0 - .24, -1.78, 0, s * 2.0 + .24, -1.3, 3)
            q1 = [(s * 2.75, 3.12), (0, 4.75)]
            A = [(s * 2.75, -2.0, 3.12), (0, -2.0, 4.85), (0, .8, 4.85), (s * 2.75, .8, 3.12)]
            A = A[::-1] if s > 0 else A
            k.new(); k.emit(A, T.roof, [(p[1], 0 if abs(p[0]) > 1 else 1) for p in A], (2.8, 1.)); k.emit([(x, y, z - .12) for x, y, z in A[::-1]], P.white)
            k.bar([(s * 2.75, -2.02, 3.08), (0, -2.02, 4.81)], .10, .22, P.white, up=(-s * 1.73, 0, 2.75), caps=False)
        k.box(-2.3, -1.72, 2.92, 2.3, -1.40, 3.14, P.white, .03); k.new(); k.emit([(-2.55, -1.9, 3.12), (2.55, -1.9, 3.12), (0, -1.9, 4.72)], P.cream)
        k.cyl_y(0, -2.12, 3.78, .52, .24, P.white, S.egg_round, 26, rnd=.9)
        k.prism(rrect(-1.2, -1.5, 1.2, -.1, .1, 2), Z - .005, Z + .015, P.orange)
        L.spot('diner', 'shop', '家庭餐厅「太阳蛋」', (0, -2.6, Z), (0, 1)); L.lamp((0, -.8, 2.7), '#FFC98A', 7, 'indoor'); L.stand((1.0, -3.4, Z), (-.3, 1), 'queue', 'adult'); L.stand((1.7, -3.2, Z), (-.5, 1), 'queue', 'child'); L.stand((-2.9, -2.6, Z), (.4, -1), 'work', 'staff')
    with k.part('太阳蛋露台'):
        # 东侧木平台、矮绿篱、招牌杆
        q = rrect(-47.9, -38.2, -43.4, -20.4, .3, 3)
        k.prism(q, Z - .02, Z + .10, P.dbrown, None, 0) ; k.new(); c.prism(q, 0, Z + .125)
        n = 22
        for i in range(n):
            y0 = -38.1 + i * 17.6 / n
            k.box(-47.86, y0, Z + .06, -43.44, y0 + 17.6 / n - .02, Z + .125, P.wood if i % 3 else P.lwood, 0, 'B')
        for y0, y1 in ((-38, -31.6), (-29.4, -20.6)):
            planter_line(b, -43.72, y0, y1)
        for i, y in enumerate((-35.6, -25.6)): L.prop('parasol_set', (-45.9, y, Z + .125), 'E')
        L.prop('cafe_set', (-45.9, -31.6, Z + .125), 'E'); L.prop('a_board', (-46.0, -16.4, Z), (1, 1)); L.prop('bike_a', (-55.5, -11.4, Z), 'N')
        with k.facing('E', -47.50, -28.6, Z + .125):   # 靠墙的长椅
            bench(b, 1.9, .46, .43, True); c.box(-.95, -.23, 0, .95, .33, .43)
            L.spot('diner_terrace', 'sit', '太阳蛋露台长椅', (.45, 0, .43), (0, -1)); L.stand((-.45, 0, .43), (0, -1), 'sit', 'adult')
        L.stand((-46.4, -29.6, Z + .125), (-1, .8), 'chat', 'child')
        for i, x in enumerate((-69.4, -65.2, -60.8, -56.4)):   # 北窗下的花箱
            with k.at(x + .6, -12.55, 0): planter_box(b, 0, 0, 2.4, .5, .42, i + 5, ('f_yellow', 'f_white', 't_red'))
        # 旋转大招牌：一只煎蛋
        px, py = -46.2, -10.2
        with k.at(px, py, Z):
            k.prism(rrect(-.7, -.7, .7, .7, .2, 3), -.02, .45, T.brick, P.offwhite, .03); k.cyl(0, 0, .42, 5.3, .11, P.white, 12); k.lathe([(.13, 1.2), (.14, 1.3), (.14, 1.9), (.13, 2.0)], 0, 0, P.orange, 12)
            c.box(-.7, -.7, 0, .7, .7, 3)
            for f in (0, 180):
                with k.at(yaw=f + 60): k.pane(-.62, 2.3, .62, 2.3 + 1.94, -.139, S.egg_pole, .9)
            with k.at(yaw=60): k.box(-.68, -.135, 2.24, .68, .135, 4.30, P.orange, .04)
            with k.mover('A_EggSign', (0, 0, 5.3)):
                n = 28
                def blob(r): return [(math.cos(TAU * i / n) * r * (1 + .10 * math.sin(3 * TAU * i / n + .6) + .05 * math.sin(5 * TAU * i / n)), math.sin(TAU * i / n) * r * .92 * (1 + .10 * math.sin(3 * TAU * i / n + .6))) for i in range(n)]
                k.cyl(0, 0, 5.26, 5.42, .16, P.silver, 10)
                k.loft([[(x, y, 6.55 + z) for x, z in blob(r)] for r, y in ((1.0, .20), (1.20, .13), (1.26, 0), (1.20, -.13), (1.0, -.20))], P.white, True, 60)
                k.emit([(x, -.20, 6.55 + z) for x, z in blob(1.0)], P.white, chk=False); k.emit([(x, .20, 6.55 + z) for x, z in blob(1.0)][::-1], P.white, chk=False)
                for f in (0, 180):
                    with k.at(0, 0, 6.6, f):
                        k.lathe_y(0, -.19, 0, [(.56, 0), (.50, .14), (.36, .24), (.18, .29), (0, .30)], P.yellow, 20, 60)
                        for s in (-1, 1): k.lathe_y(s * .17, -.42, .08, [(.05, 0), (.045, .035), (0, .045)], P.dbrown, 8, 60)
                        k.tube([(-.13, -.455, -.08), (-.06, -.475, -.13), (.06, -.475, -.13), (.13, -.455, -.08)], .018, P.dbrown, 5)
        with k.at(px, py, Z): L.mover('A_EggSign', 'turn', (0, 0, 1), 360, 14, 'loop'); L.lamp((0, 0, 4.6), '#FFD27A', 8, 'neon')


def planter_line(b, x, y0, y1):
    """露台边的木花箱。"""
    k, P = b.k, b.P
    q = rect(x - .26, y0, x + .26, y1)
    k.sweep(q, [(0, Z + .06), (0, Z + .68), (-.06, Z + .68), (-.06, Z + .56)], P.white, True); k.new(); k.emit([(u, v, Z + .60) for u, v in q], P.soil)
    flowers(b, q, Z + .58, ('bush', 'f_yellow', 'f_white', 'bush'), .5, .5, 33 + int(y0), .02); b.c.box(x - .26, y0, 0, x + .26, y1, 1.1)


# ================================================================ 站房两侧的角落
def corners(b):
    """东南：看电车的小花园；西南：退役电车 1 号纪念角。"""
    k, P, T, G, S, W, m, c, L, F = b.k, b.P, b.T, b.G, b.S, b.W, b.m, b.c, b.L, b.F
    with k.part('看电车的小花园'):
        q = rrect(50.5, -56.8, 71.6, -46.6, 2.2, 5)
        inner, z = planter(b, q, .30, .14, col=False, top=m.lawn)
        c.prism(offset(q, 0, True), 0, Z + .30)
        for i, (x, y) in enumerate(((54, -53.6), (61.4, -50.2), (68.4, -53.6))): L.prop(('sakura_b', 'sakura_a', 'tree_green_b')[i], (x, y, z), 'N')
        for r in (rect(51.4, -49.0, 58.4, -47.2), rect(63.4, -49.2, 70.8, -47.2)): flowers(b, r, z, ('f_pink', 'f_white', 'f_yellow'), .48, .42, int(r[0][0]))
        for x, y, u, v, q2 in ((61.2, -53.4, 3.4, 1.2, ('f_blue', 'f_white')), (56.4, -51.2, 1.5, .9, ('f_white', 't_pink')), (66.6, -51.6, 1.6, .9, ('t_red', 'f_yellow'))): flowers(b, [(x + u * math.cos(TAU * i / 16), y + v * math.sin(TAU * i / 16)) for i in range(16)], z, q2, .46, .4, int(x), 0.)
        for i in range(6): shrub(b, 52.5 + i * 3.5, -55.8, z, .8, .9, 'bush' if i % 2 else 'bush2', 4, i)
        for i, x in enumerate((55, 66)):
            with k.facing('N', x, -45.7, Z): bench(b, 1.9, .46, .43, True); c.box(-.95, -.23, 0, .95, .33, .43); L.spot('garden_bench_%d' % (i + 1), 'sit', '小花园长椅', (-.4, 0, .43), (0, -1))
        L.prop('lamp_retro', (60.5, -44.8, Z), 'N'); L.spot('train_view', 'photo', '看电车的好位置', (46.6, -57.0, Z), 'S'); L.stand((47.8, -57.2, Z), 'S', 'stand', 'child'); L.stand((48.6, -56.8, Z), 'S', 'stand', 'adult')
    with k.part('河边小平台'):                       # 百货南侧到河边栏杆
        tree_ring(b, 55.4, -37.6, 'sakura_c', ('f_white', 'f_blue', 'f_pink'), 71); tree_ring(b, 62.4, -37.6, 'tree_green_b', ('f_yellow', 'f_white', 't_red'), 72)
        for i, (x, a) in enumerate(((55.4, 200), (55.4, 75), (62.4, -60), (62.4, 110))):
            d = (math.cos(math.radians(a)), math.sin(math.radians(a))); p = (x + 1.84 * d[0], -37.6 + 1.84 * d[1], Z + .42)
            L.spot('river_ring_%d' % (i // 2 + 1), 'sit', '环形树凳', p, d) if i % 2 else L.stand(p, d, 'sit', ('elder', 'student')[i // 2])
        for i, y in enumerate((-34.2, -40.8)):
            telescope(b, 'E', 71.75, y); L.spot('telescope_%d' % (i + 1), 'look', '投币望远镜', (70.95, y, Z), 'E')
        for i, y in enumerate((-31.4, -37.5)):
            with k.facing('E', 70.0, y, Z):
                bench(b, 1.8, .46, .43, True); c.box(-.9, -.23, 0, .9, .33, .43)
                L.spot('river_bench', 'sit', '看河的长椅', (.42, 0, .43), (0, -1)) if i else L.stand((-.4, 0, .43), (0, -1), 'sit', 'adult')
        for i, x in enumerate((54.8, 58.9)): planter_box(b, x, -28.75, 2.4, .56, .46, 61 + i, (('f_pink', 'f_white'), ('f_blue', 'f_white'))[i])
        L.prop('crates', (61.2, -28.7, Z), 'S'); L.prop('boxes', (67.5, -28.75, Z), 'S'); L.prop('cone', (61.75, -31.2, Z), 'S'); L.prop('cone', (66.85, -31.2, Z), 'S')
        L.prop('lamp_retro', (50.6, -37.6, Z), 'E'); L.prop('lamp_retro', (69.9, -44.2, Z), 'N'); L.prop('bins', (58.9, -40.9, Z), 'N')
        L.stand((71.0, -41.7, Z), 'E', 'stand', 'child'); L.stand((52.4, -34.6, Z), (1, -.6), 'phone', 'student'); L.stand((59.4, -31.0, Z), (.3, 1), 'work', 'staff')
        L.sound('river', (72, -38, 1), 18)
    with k.part('电车 1 号'):
        ox, oy = -58.6, -51.0                        # 一节圆头的老路面电车，奶油色加樱花色腰线
        with k.at(ox, oy, 0):
            pad = rrect(-9.6, -3.0, 9.6, 3.0, .4, 3)
            k.sweep(pad, [(0, Z - .02), (0, Z + .09), (-.02, Z + .11), (-.22, Z + .11), (-.22, Z + .03)], [P.plinth, P.stone, P.stone, P.stone], True, 24)      # 石边里铺道砟
            for i in range(12):
                for j in range(4):
                    q = rect(-9.4 + i * 18.8 / 12, -2.8 + j * 1.4, -9.4 + (i + 1) * 18.8 / 12, -1.4 + j * 1.4)
                    k.emit([(x, y, Z + .06) for x, y in q], m.gravel, q, (1, 1))
            for s in (-1, 1): k.box(-9.3, s * .717 - .035, Z + .10, 9.3, s * .717 + .035, Z + .22, P.rail, .01, 'B')
            for i in range(24): k.box(-9.1 + i * .79 - .1, -1.15, Z + .04, -9.1 + i * .79 + .1, 1.15, Z + .125, P.brown, 0, 'B')
            z = Z + .22
            for x in (-4.4, 4.4):                    # 转向架
                k.box(x - 1.3, -.95, z + .22, x + 1.3, .95, z + .55, P.slate, .04)
                for u in (-.8, .8):
                    for s in (-1, 1):
                        with k.at(x + u, s * .80, z + .33, 0 if s < 0 else 180): k.lathe_y(0, 0, 0, [(.33, -.1), (.33, .02), (.27, .05), (.10, .05), (.10, .09), (0, .09)], [P.rust, P.rail, P.slate, P.gray, P.gray], 14)
            zb = z + .60
            n = 7
            hull = arc(5.9, 0, 1.22, 90, -90, n)
            def body(d): return [(-6.1, -1.22 - d), (6.1, -1.22 - d)] + [(6.1 + (1.35 + d) * math.cos(math.radians(a)), (1.22 + d) * math.sin(math.radians(a))) for a in range(-75, 76, 25)] + [(6.1, 1.22 + d), (-6.1, 1.22 + d)] + [(-6.1 - (1.35 + d) * math.cos(math.radians(a)), (1.22 + d) * math.sin(math.radians(a))) for a in range(75, -76, -25)]
            B = body(0)
            k.sweep(B, [(-.12, zb - .22), (.0, zb - .16), (0, zb + .52), (.025, zb + .55), (.025, zb + .68), (0, zb + .71), (0, zb + .86)], [P.slate, P.rose, P.white, P.white, P.white, P.cream], True, 40)
            k.sweep(B, [(0, zb + 1.72), (0, zb + 1.98), (.05, zb + 2.02), (.05, zb + 2.10), (-.18, zb + 2.36), (-.55, zb + 2.52)], [P.cream, P.white, P.white, P.lgray, P.lgray], True, 50)
            k.new(); k.emit([(x, y, zb + 2.52) for x, y in offset(B, -.55, True)], P.lgray); k.new(); k.emit([(x, y, zb - .2) for x, y in offset(B, -.08, True)][::-1], P.slate)
            k.sweep(offset(B, -.05, True), [(0, zb + .84), (0, zb + 1.74)], P.panelblue, True, 60)
            for (x0, y0), (x1, y1) in zip(B, B[1:] + B[:1]):      # 窗柱
                n_ = max(1, round(math.hypot(x1 - x0, y1 - y0) / 1.2))
                for i in range(n_):
                    x, y = x0 + (x1 - x0) * i / n_, y0 + (y1 - y0) * i / n_
                    k.cyl(x, y, zb + .84, zb + 1.74, .055, P.cream, 6, top=False)
            for s in (-1, 1):
                with k.at(0, 0, 0, 0 if s < 0 else 180):
                    for x in (-4.7, 4.7): k.box(x - .5, -1.27, zb - .12, x + .5, -1.20, zb + 1.86, P.rose, .03, 'N'); k.pane(x - .38, zb + .75, x + .38, zb + 1.72, -1.276, W.n1, 0.); k.box(x - .55, -1.6, zb - .27, x + .55, -1.1, zb - .21, P.slate, .01)
                    k.text('镜原电车', .30, .015, P.gold, P.gold, 0, zb + .13, -1.22, gap=.06)
                with k.at(s * 7.45, 0, 0, 90 * s):
                    k.cyl_y(0, -.02, zb + 2.08, .17, .10, P.silver, m.lamp, 14); k.box(-.34, -.06, zb + 1.78, .34, .1, zb + 2.0, P.ink, .02); k.pane(-.30, zb + 1.80, .30, zb + 1.98, -.065, S.g_warm, .8); k.text('1', .34, .02, P.white, P.white, 0, zb + .14, -.0)
                    k.box(-.75, -.22, zb - .30, .75, .1, zb - .16, P.slate, .03)
            k.box(-1.6, -.4, zb + 2.5, 1.6, .4, zb + 2.62, P.gray, .02); k.bar([(-1.1, 0, zb + 2.62), (.1, 0, zb + 3.2), (-.9, 0, zb + 3.75)], .08, .05, P.slate, up=(0, 1, 0)); k.box(-1.0, -.7, zb + 3.74, -.8, .7, zb + 3.8, P.silver, .02)
            c.prism(rrect(-7.6, -1.35, 7.6, 1.35, .8, 2), 0, 4)
            for x in (-4.7, 4.7): c.box(x - .55, -1.6, 0, x + .55, 1.6, zb - .2)      # 车门踏板
        with k.facing('N', ox, oy + 4.0, Z):
            k.box(-.9, -.1, 0, .9, .1, .62, P.stone, .03, 'B'); k.box(-.8, -.16, .55, .8, .12, 1.0, P.navy, .02); k.text('电车 1 号', .20, .015, P.gold, P.gold, 0, .72, -.16, gap=.03); k.text('1962 – 2019', .12, .01, P.white, P.white, 0, .59, -.16)
            c.box(-.9, -.16, 0, .9, .12, 1.0); L.spot('old_tram', 'look', '退役电车「1 号」', (0, -1.2, 0), (0, 1)); L.stand((1.4, -1.6, 0), (-.2, 1), 'stand', 'elder')
        for x0, x1 in ((-70.8, -65.8), (-51.4, -45.4)): hedge(b, x0, -47.2, x1, -46.3, Z, Z + .8); c.box(x0, -47.2, 0, x1, -46.3, 1)
        for i, (x, y) in enumerate(((-69.6, -43.2), (-47.0, -52.6), (-69.4, -56.6))): L.prop(('sakura_c', 'sakura_a', 'tree_green_a')[i], (x, y, Z), 'N')
        with k.facing('N', -46.8, -44.2, Z): bench(b, 1.7, .46, .43, True); c.box(-.85, -.23, 0, .85, .33, .43); L.stand((-.3, 0, .43), (0, -1), 'sit', 'elder')
        L.d['areas'] += [dict(name='电车纪念角', center=[-58, -50], size=[28, 18]), dict(name='看电车的小花园', center=[60, -45], size=[26, 30]), dict(name='潜川百货门前', center=[41, 6], size=[12, 68])]


def edges_west(b):
    """西边界（临马路）：矮花台围合，只留西口。"""
    k, P, T, c = b.k, b.P, b.T, b.c
    with k.part('西侧花台'):
        for y0, y1 in ((-59.4, -40.2), (54.6, 56.6)):
            q = rrect(-72.7, y0, -71.6, y1, .25, 2)
            k.sweep(q, [(0, Z - .04), (0, Z + .38), (-.03, Z + .42), (-.14, Z + .42), (-.14, Z + .3)], [T.bluep, P.offwhite, P.offwhite, P.offwhite], True); k.new(); k.emit([(x, y, Z + .36) for x, y in offset(q, -.1, True)], P.soil); hedge(b, -72.55, y0 + .15, -71.75, y1 - .15, Z + .3, Z + .95); c.box(-72.7, y0, 0, -71.6, y1, 1.3)
        for y0, y1 in ((-12.4, -7.0), (7.0, 11.4)):
            q = rrect(-72.7, y0, -71.6, y1, .25, 2)
            k.sweep(q, [(0, Z - .04), (0, Z + .38), (-.03, Z + .42), (-.14, Z + .42), (-.14, Z + .3)], [T.bluep, P.offwhite, P.offwhite, P.offwhite], True); k.new(); k.emit([(x, y, Z + .36) for x, y in offset(q, -.1, True)], P.soil); hedge(b, -72.55, y0 + .15, -71.75, y1 - .15, Z + .3, Z + .95); c.box(-72.7, y0, 0, -71.6, y1, 1.3)


def build(b):
    store(b); office(b); diner(b); corners(b); edges_west(b)
