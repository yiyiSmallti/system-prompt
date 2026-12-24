# -*- coding: utf-8 -*-
"""镜原站：站房大厅、两翼、检票口、站台、铁轨。

站房用「面朝北」的局部坐标：lx 向观察者右手（= 世界 -x），ly 往站房里（= 世界 -y），z 向上。
"""
import math
import random

from kit import TAU, Ground, Raw, arc, circle, offset, rect, resample, rrect
from plaza import Z, ac, adframe, bench, cells, flowers, hedge, meter, pipe, planter, seats, shrub, vent

HY = -45.                                            # 站房正面
R1, C1, W2, D2 = 10.39, 3.01, 22., 15.               # 主拱半径、圆心高，半长，进深
PR, PC = 7., 8.4                                     # 门拱半径、起拱高
PZ = 1.4                                             # 站台面


def zm(t): return C1 + math.sqrt(max(R1 * R1 - (t - 7.5) ** 2, 0.))
def zin(t, d):
    """主拱面沿法线往里退 d 的点 (ly, z)。"""
    z = zm(t)
    return t - (t - 7.5) / R1 * d, z - (z - C1) / R1 * d
def xclip(t): return math.sqrt(max(PR * PR - (zm(t) - PC) ** 2, 0.))


def ball(b, x, y, z, r, m, seg=12, rows=7, sq=1., **kw):
    b.k.lathe([(r * math.cos(math.radians(-90 + 180 * i / rows)), z + sq * r * math.sin(math.radians(-90 + 180 * i / rows))) for i in range(rows + 1)], x, y, m, seg, 60, **kw)


def rod(b, p, q, r, m, n=6): b.k.tube([p, q], r, m, n)


def win(b, x0, z0, x1, z1, sp, nx=2, nz=1, y=0., dep=.2, fw=.07, f=None, sill=True, zs=None, head=None, cellsx=1, cellsz=1, rnd=None, sc=None):
    """凹进去的窗：框、分格、玻璃画面、窗台。sp 可以是一串，逐格换。"""
    k, P = b.k, b.P
    f = f or P.white
    sp = sp if isinstance(sp, (list, tuple)) else [sp]
    k.frame(x0, z0, x1, z1, y + dep - .09, fw, .075, f, nx, nz, zs=zs)
    a, c, w, h = x0 + fw * .4, z0 + fw * .4, (x1 - x0 - fw * .8) / cellsx, (z1 - z0 - fw * .8) / cellsz
    i = 0
    for u in range(cellsx):
        for v in range(cellsz):
            k.pane(a + u * w, c + v * h, a + (u + 1) * w, c + (v + 1) * h, y + dep - .015, sp[i % len(sp)], rnd)
            i += 1
    if sill:
        k.box(x0 - .07, y - .10, z0 - .075, x1 + .07, y + dep - .09, z0 + .004, sc or P.offwhite, .014, 'N')
    if head:
        k.box(x0 - .10, y - .07, z1 - .004, x1 + .10, y + .02, z1 + .16, head, .014, 'N')


def curtain(b, x0, x1, z0, z1, y, xs, zs, mw=.07, md=.15, m=None, glass=True):
    """玻璃幕墙：竖梃 xs、横梃 zs、双面玻璃。"""
    k = b.k
    sp = m or b.P.white
    k.new()
    for x in xs:
        k.box(x - mw / 2, y, z0, x + mw / 2, y + md, z1, sp, 0, 'TB', keep=True)
    for z in zs:
        k.box(x0, y + .025, z - mw / 2, x1, y + md - .025, z + mw / 2, sp, 0, 'EW', keep=True)
    if glass:
        k.glass(x0, z0, x1, z1, y + md / 2 - .01, b.m.glass)


def vplane(b, y):
    """把平面图上的轮廓立起来：局部 (x, y) 变成 (x, z)，高度朝观察者。"""
    return b.k.at(0, y, 0, tilt=90)


def spread(a, c, step):
    n = max(1, round((c - a) / step))
    return [a + (c - a) * i / n for i in range(n + 1)]


# ================================================================ 站房外壳
def shell(b):
    k, P, T, S, m, c = b.k, b.P, b.T, b.S, b.m, b.c
    ts = [7.5 - R1 * math.cos(math.radians(43.8 + 92.4 * i / 12)) for i in range(13)]         # 主拱上的 ly 站点
    ts[0], ts[-1] = 0., 15.
    with k.part('站房外壳'), k.facing('N', 0, HY):
        for mir in (False, True):
            with k.at(mirror=mir):
                # 正面两层幕墙
                k.box(7.1, -.07, Z - .04, W2, .24, .44, T.bluep, .02, 'B', top=P.offwhite)
                xs = [x for x in spread(7, 22, 1.25) if abs((x - 7) % 5) > .1]
                curtain(b, 7.1, 21.9, .44, 4.12, 0, xs, [.47, 1.12, 3.1, 4.09])
                k.box(6.9, -.12, 4.1, 22.24, .30, 4.8, P.white, .03, 'E')
                k.box(6.9, -.145, 4.36, 22.24, -.1, 4.47, P.sky, 0, 'NE'); k.box(6.9, -.145, 4.50, 22.24, -.1, 4.53, P.rose, 0, 'NE')
                curtain(b, 7.1, 21.9, 4.8, 9.72, 0, xs, [4.83, 6.42, 8.05, 9.69])
                for x in (12, 17, 22):
                    k.box(x - .17, -.24, Z - .02, x + .17, .36, 9.75, P.white, .03, 'TB')
                    k.box(x - .24, -.31, Z - .03, x + .24, .43, .34, P.lgray, .03, 'B')
                    k.box(x - .22, -.29, 9.42, x + .22, .41, 9.72, P.white, .03, 'T')
                # 檐口和天沟
                k.sweep([(6.6, 0), (22.32, 0)], [(-.30, 9.72), (.16, 9.72), (.36, 9.90), (.36, 10.02), (.60, 10.02), (.60, 10.30), (.40, 10.30), (.36, 10.14), (.10, 10.14), (-.12, 10.26), (-.30, 10.26), (-.30, 9.72)], [P.lgray, P.white, P.white, P.white, P.silver, P.silver, P.mgray, P.mgray, P.white, P.white, P.white], caps=True)
                for x in (12.32, 17.32, 21.6):
                    k.tube([(x, -.46, 10.05), (x, -.46, 9.72), (x, -.34, 9.5), (x, -.34, 4.9)], .05, P.lgray, 6)
                # 檐下雨棚：玻璃翼 + 钢肋 + 拉杆
                for x in spread(7.6, 22, 2.4):
                    k.bar([(x, -.1, 4.30), (x, -2.5, 4.52)], .07, .15, P.white)
                for x in (12, 17, 21.75):
                    rod(b, (x, -.22, 6.1), (x, -2.1, 4.56), .022, P.silver, 5)
                    k.box(x - .07, -.30, 6.0, x + .07, -.2, 6.2, P.silver, .01, 'N')
                k.box(7.2, -2.64, 4.44, 22.2, -2.5, 4.64, P.white, .02)
                k.quad2([(7.2, -2.5, 4.62), (22.2, -2.5, 4.62), (22.2, -.12, 4.40), (7.2, -.12, 4.40)], m.glass, .02)
                k.box(7.4, -2.47, 4.40, 22.0, -2.38, 4.435, m.lamp, 0, 'T')
                # 门拱侧墙
                with k.at(7., 0, 0, 90):             # 朝外（局部 -y → +lx）
                    curtain(b, -2.6, -.05, .44, 8.42, -.02, [-1.3], [.47, 2.6, 4.45, 6.42, 8.39])
                    k.box(-3.0, -.08, Z - .04, .04, .20, .44, T.bluep, .02, 'B', top=P.offwhite)
                # 山墙
                with k.at(W2 + .02, 0, 0, 90):
                    pts = [(t, zm(t)) for t in ts]
                    k.emit([(0, 0, 8.6), (15, 0, 8.6)] + [(t, 0, z) for t, z in pts[::-1]], P.offwhite, nrm=(0., -1., 0.))
                    k.new(); k.emit([(0, 0, Z - .05), (1.06, 0, Z - .05), (1.06, 0, 8.6), (0, 0, 8.6)], P.offwhite); k.box(0, -.07, Z - .04, 1.04, .02, .44, T.bluep, .02, 'NBE', top=P.offwhite)
                    k.emit([(t, .30, z) for t, z in [(0, Z)] + pts + [(15, Z)]], P.cream, nrm=(0., 1., 0.))
                    with k.at(0, 0, 0, tilt=90):
                        q = offset([(t, z) for t, z in pts], -.18)
                        k.sweep(q[::-1], [(.20, -.34), (.20, .14), (-.20, .14), (-.20, -.34), (.20, -.34)], P.white, thr=30)
                    curtain(b, 3.4, 11.6, 9.2, 10.9, -.06, spread(3.4, 11.6, 1.64), [9.23, 10.87], md=.1)
                    k.pane(3.4, 9.2, 11.6, 10.9, .035, P.sky, 0.)
                    k.new()
                    k.cyl_y(7.5, -.05, 12.1, 1.05, .08, P.white, P.sky, 24)
                    k.text('镜', 1.15, .05, P.white, P.white, 7.5, 11.52, -.05)
        # ---- 主拱屋面
        for mir in (False, True):
            with k.at(mirror=mir):
                for i in range(12):                  # 玻璃：肋间一格一片
                    t0, t1, z0, z1 = ts[i], ts[i + 1], zm(ts[i]), zm(ts[i + 1])
                    x0, x1 = xclip(t0), xclip(t1)
                    k.new()
                    for a, c0 in ((7., 12.), (12., 17.), (17., 22.)):
                        p = [(c0, t0, z0), (a if a > 7 else x0, t0, z0), (a if a > 7 else x1, t1, z1), (c0, t1, z1)]
                        k.quad2(p[::-1] if not mir else p[::-1], m.glass, .02)
                for x in (7., 9.5, 12, 14.5, 17, 19.5, 21.75):
                    big = x in (7., 12, 17, 21.75)
                    k.bar([(x, *zin(t, .19 if big else .13)) for t in ts], .16 if big else .08, .30 if big else .16, P.white, up=lambda p: (0, p[1] - 7.5, p[2] + .17 - C1), caps=False)
                    if big and x > 7:                # 拉杆和吊杆，肋底一道灯带
                        k.bar([(x, *zin(t, .357)) for t in ts], .07, .03, m.lamp, up=lambda p: (0, p[1] - 7.5, p[2] + .17 - C1), caps=False)
                        rod(b, (x, .3, 9.95), (x, 14.7, 9.95), .028, P.silver, 6)
                        for t in (4., 7.5, 11.):
                            rod(b, (x, t, 9.95), (x, t, zm(t) - .3), .02, P.silver, 5)
                for i in range(1, 12):
                    k.bar([(max(xclip(ts[i]), 0) + .05, *zin(ts[i], .10)), (22, *zin(ts[i], .10))], .06, .11, P.white, up=(0, ts[i] - 7.5, zm(ts[i]) - C1), caps=False)
                k.bar([(xclip(t), t, zm(t) - .10) for t in ts], .20, .26, P.white, caps=False)      # 斜沟梁
                k.box(6.9, 7.38, 13.36, 22.1, 7.62, 13.52, P.white, .03, 'W')                         # 屋脊
                for x in (14, 20):                                                                   # 屋脊通风器
                    k.box(x - 1.2, 7.1, 13.5, x + 1.2, 7.9, 13.78, P.lgray, .03); k.box(x - 1.3, 6.95, 13.78, x + 1.3, 8.05, 13.88, P.white, .03)
        # ---- 门拱屋面
        def arcp(r, a0, a1, n): return [(r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), PC + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
        N = 16
        rows = [(-2.6, 0.), (0., 0.)] + [(t, math.degrees(math.asin(min(max((zm(t) - PC) / PR, 0), 1)))) for t in ts]
        for (t0, a0), (t1, a1) in zip(rows, rows[1:]):
            if t1 - t0 < 1e-6:
                continue
            p, q = arcp(PR, a0, 180 - a0, N), arcp(PR, a1, 180 - a1, N)
            for g, rev in ((0., False), (-.02, True)):
                r0, r1 = [(x * (1 + g / PR), t0, z) for x, z in p], [(x * (1 + g / PR), t1, z) for x, z in q]
                k.loft([r0, r1] if not rev else [r1, r0], m.glass, False, 60)
        for t, a in [(0., 0.)] + rows[2:][2:-1:2] + [rows[-1]]:
            k.bar([(x * .985, t, PC + (z - PC) * .985) for x, z in arcp(PR, a + 1, 179 - a, 18)], .10, .24, P.white, up=lambda p: (p[0], 0, p[2] - PC), caps=False)
        for a in (30, 60, 90, 120, 150):
            x, z = PR * .979 * math.cos(math.radians(a)), PC + PR * .979 * math.sin(math.radians(a))
            t0 = -2.6
            t1 = 15.0 if z > 13.45 else 7.5 - math.sqrt(max(R1 * R1 - (z - C1) ** 2, 0))
            k.bar([(x, t0, z), (x, t1, z)], .07, .12, P.white, up=(x, 0, z - PC), caps=False)
            if t1 < 15:
                k.bar([(x, 15 - t1, z), (x, 15, z)], .07, .12, P.white, up=(x, 0, z - PC), caps=False)
        # ---- 门拱正面
        path = [(6.65, Z - .02), (6.65, 4.), (6.65, PC)] + arc(0, PC, 6.65, 0, 180, 36)[1:] + [(-6.65, 4.), (-6.65, Z - .02)]
        with vplane(b, -3.):
            k.sweep(path, [(.36, -.55), (.36, .16), (.32, .20), (.14, .20), (.14, .12), (-.02, .12), (-.02, .20), (-.31, .20), (-.35, .16), (-.35, -.55), (.36, -.55)],
                    [P.white, P.white, P.white, P.sky, P.sky, P.rose, P.white, P.white, P.white, P.white], thr=24)
            k.sweep(arc(0, PC, 6.65, 1, 179, 32), [(-.35, .07), (-.372, .07), (-.372, -.01), (-.35, -.01)], m.lamp, thr=24)          # 拱内缘灯带
            k.sweep(path[2:-2], [(.36, -.42), (.62, -.42), (.62, -.06), (.36, -.06)], P.white, thr=30, caps=True)       # 拱顶外缘
        for s in (-1, 1):
            k.box(s * 6.65 - .46, -3.36, Z - .03, s * 6.65 + .46, -2.4, .52, P.stone, .04, 'B')
        # 南端拱面
        south = [(x, z) for x, z in arcp(6.98, rows[-1][1], 180 - rows[-1][1], 20)]
        zb = zm(15)
        k.new()
        k.emit([(x, 14.93, z) for x, z in [(6.9, 4.9)] + south + [(-6.9, 4.9)]][::-1], m.glass, nrm=(0., 1., 0.)); k.emit([(x, 14.91, z) for x, z in [(6.9, 4.9)] + south + [(-6.9, 4.9)]], m.glass, nrm=(0., -1., 0.))
        # 玻璃扇面 + 放射形窗棂
        fan = [(6.3, 7.9)] + arcp(6.32, 0, 180, 32) + [(-6.3, 7.9)]
        k.new()
        k.emit([(x, -2.86, z) for x, z in fan], m.glass, nrm=(0., -1., 0.)); k.emit([(x, -2.84, z) for x, z in fan[::-1]], m.glass, nrm=(0., 1., 0.))
        cz = 11.05
        for i in range(24):
            a = math.radians(i * 15 + 7.5)
            dx, dz = math.cos(a), math.sin(a)
            h = cz - PC                              # 和拱内缘、招牌顶相交
            B = dz * h
            t = -B + math.sqrt(B * B - (h * h - 6.34 ** 2))
            if dz < 0:
                t = min(t, (7.92 - cz) / dz)
            k.bar([(dx * 2.02, -2.9, cz + dz * 2.02), (dx * t, -2.9, cz + dz * t)], .13, .06 if i % 3 else .10, P.white, up=(-dz, 0, dx), caps=False)
        with vplane(b, -2.86):
            for r, w in ((3.0, .05), ):
                k.sweep(circle(0, cz, r, 48), [(w, -.08), (w, .12), (-w, .12), (-w, -.08), (w, -.08)], P.white, True, 30)
        # 招牌带
        k.box(-6.32, -3.06, 5.72, 6.32, -2.62, 7.94, P.navy, .03)
        for z in (5.86, 7.74):
            k.box(-6.3, -3.085, z, 6.3, -3.05, z + .05, P.gold, 0, 'NEW')
        k.text('镜原站', 1.18, .14, S.g_white, P.lgray, 0, 6.42, -3.06, gap=.42)
        k.text('KAGAMIHARA', .42, .08, S.g_white, P.lgray, 0, 5.94, -3.06, gap=.13)
        for s in (-1, 1):
            k.cyl_y(s * 4.35, -3.13, 6.84, .66, .08, P.white, P.white, 28)
            k.cyl_y(s * 4.35, -3.17, 6.84, .46, .05, P.sky, P.sky, 24)
            k.cyl_y(s * 4.35, -3.20, 6.84, .20, .05, P.rose, P.rose, 16)
        with k.at(0, -2.62, 0, 180):                 # 背面：大厅里看到的横幅
            k.pane(-3.2, 6.35, 3.2, 7.2, -.03, S.w_north, .5)
        # 门带
        for x0, x1 in ((-6.3, -4.4), (-1.4, 1.4), (4.4, 6.3)):
            curtain(b, x0, x1, .30, 2.42, -2.95, spread(x0, x1, .95), [.33, 2.39])
            k.box(x0, -3.0, Z - .03, x1, -2.72, .30, P.stone, .02, 'B')
        k.box(-6.3, -3.08, 2.42, 6.3, -2.55, 2.86, P.white, .03)
        k.box(-6.3, -3.10, 2.50, 6.3, -3.07, 2.55, P.green, 0, 'NEW')
        curtain(b, -6.3, 6.3, 2.86, 5.72, -2.95, spread(-6.3, 6.3, 1.4), [2.89, 4.3, 5.69])
        for s in (-1, 1):
            k.pane(s * 2.9 - .62, 2.58, s * 2.9 + .62, 2.58 + .2, -3.085, S.w_wait if s > 0 else S.w_gate, .5)
            k.cyl_y(s * 2.9, -3.12, 2.47, .035, .04, P.ink, P.ink, 8)
            k.box(s * 2.9 - 1.5, -3.02, Z - .02, s * 2.9 + 1.5, -2.6, Z + .012, P.silver, 0, 'B')
        doors(b)
        clock(b, cz)
        # 入口雨棚
        prof = [(-2.92, 3.42), (-2.92, 3.52), (-6.0, 3.46), (-6.18, 3.36), (-6.0, 3.27), (-2.92, 3.18), (-2.92, 3.42)]
        k.loft([[(-6.1, y, z), (6.1, y, z)] for y, z in prof[1:] + prof[1:2]][::-1], P.white, False, 50)
        for s in (-1, 1):
            q = [(s * 6.1, y, z) for y, z in prof[1:-1]]
            k.emit(q if s < 0 else q[::-1], P.white, chk=False)
        for x in (-4.6, 0, 4.6):
            rod(b, (x, -3.2, 5.2 if x else 5.2), (x, -5.7, 3.5), .03, P.silver, 6); k.box(x - .1, -3.32, 5.08, x + .1, -2.90, 5.32, P.silver, .02)
        for y in (-3.9, -4.7, -5.5):
            k.box(-5.6, y - .06, 3.225 + (y + 6) * -.03, 5.6, y + .06, 3.27, m.lamp, 0, 'T')
        k.box(-6.12, -6.2, 3.33, 6.12, -6.17, 3.39, P.green, 0, 'N')
        # ---- 碰撞
        for s in (-1, 1):
            c.box(s * 7, -.1, 0, s * 22.2, .3, 10); c.box(s * 6.3, -3.3, 0, s * 7.05, 0.2, 9); c.box(s * 21.7, 0, 0, s * 22.2, 15, 10)
            c.box(s * 4.4, -3.05, 0, s * 6.4, -2.6, 3); c.box(s * 8.6, 14.6, 0, s * 22, 15, 10)
        c.box(-1.4, -3.05, 0, 1.4, -2.6, 3); c.box(-6.4, -3.1, 2.42, 6.4, -2.6, 9, '')
        c.box(-22.2, -.2, 9.7, 22.2, 15.2, 13.5, '')


def doors(b):
    """四扇自动门：两两对开，感应滑开 1.36 米。"""
    k, P, c, L, m, S = b.k, b.P, b.c, b.L, b.m, b.S
    n = 0
    for cx in (-2.9, 2.9):
        for s in (-1, 1):
            n += 1
            x0, x1 = (cx - 1.5, cx - .004) if s < 0 else (cx + .004, cx + 1.5)
            name = 'HallDoor_%d' % n
            piv = (cx + s * .75, -2.80, Z)
            with k.mover('A_' + name, piv), k.part('自动门'):
                k.frame(x0, Z + .02, x1, 2.40, -2.83, .055, .05, P.white, 1, 1, zs=[Z + .92], outer=True, back=True)
                k.glass(x0 + .05, Z + .07, x1 - .05, 2.35, -2.812, m.glass, .012)
                h = cx + s * .10
                for y in (-2.87, -2.745):
                    k.box(h - .015, y - .015, Z + .95, h + .015, y + .015, Z + 1.55, P.silver, 0)
                q = cx + s * .75
                k.new()
                k.pane(q - .11, Z + 1.22, q + .11, Z + 1.44, -2.835, S.g_mint, 0.)
                for t in range(4):                   # 防撞花瓣贴
                    a = q - .5 + t * .33
                    k.emit([(a + .035 * math.cos(TAU * i / 8), -2.834, Z + 1.05 + .035 * math.sin(TAU * i / 8)) for i in range(8)], P.rose, nrm=(0., -1., 0.))
            with c.obj('C_' + name, piv):
                c.box(x0, -2.86, 0, x1, -2.72, 2.42, '')
            L.mover('A_' + name, 'slide', (s, 0, 0), 1.36, .7, 'near', collider='C_' + name)


def clock(b, cz):
    k, P, S, L = b.k, b.P, b.S, b.L
    with k.part('大钟'):
        k.lathe_y(0, -2.75, cz, [(2.05, 0), (2.12, .10), (2.12, .42), (2.02, .50), (1.86, .50), (1.80, .44)], [P.white, P.white, P.gold, P.white, P.white], 48, 30)
        k.emit([(1.82 * math.cos(TAU * i / 48), -3.185, cz + 1.82 * math.sin(TAU * i / 48)) for i in range(48)], S.clock, [(1.82 + 1.82 * math.cos(TAU * i / 48), 1.82 + 1.82 * math.sin(TAU * i / 48)) for i in range(48)], (3.64, 3.64), nrm=(0., -1., 0.), rnd=.9)
        with k.at(0, -2.75, cz, 180):                # 朝大厅的一面
            k.lathe_y(0, 0, 0, [(2.05, 0), (2.05, .14), (1.9, .18), (1.62, .18), (1.58, .12), (0, .12)], [P.white, P.white, P.sky, P.white, P.white], 40, 30)
            for i in range(12):
                a = TAU * i / 12
                with k.at(math.sin(a) * 1.3, 0, math.cos(a) * 1.3, 0, roll=math.degrees(a)):
                    k.box(-.04, -.14, -.16, .04, -.12, .16, P.navy, 0, 'N')
        for nm, l, w, y, sec in (('Hour', 1.08, .15, -3.23, 43200), ('Minute', 1.56, .10, -3.28, 3600)):
            with k.mover('A_Clock' + nm, (0, y, cz)):
                q = [(-w * .5, -.30), (w * .5, -.30), (w * .62, 0), (w * .40, l * .86), (0, l), (-w * .40, l * .86), (-w * .62, 0)]
                k.new()
                k.emit([(x, y - .03, cz + z) for x, z in q], P.navy, nrm=(0., -1., 0.))
                k.loft([[(x, y + .0, cz + z) for x, z in q], [(x, y - .03, cz + z) for x, z in q]], P.ink, True, 20)
                k.cyl_y(0, y - .045, cz, .13 if nm == 'Hour' else .10, .05, P.navy, P.gold if nm == 'Minute' else P.navy, 14)
            L.mover('A_Clock' + nm, 'turn', (0, -1, 0), 360, sec, 'loop', clock=nm.lower())


# ================================================================ 大厅内部
def interior(b):
    k, P, T, G, S, W, m, c, L, F = b.k, b.P, b.T, b.G, b.S, b.W, b.m, b.c, b.L, b.F
    with k.part('大厅'), k.facing('N', 0, HY):
        # 南墙：实墙 + 高窗；中间开口通站台
        for mir in (False, True):
            with k.at(mirror=mir):
                with k.at(0, 14.7, 0):
                    k.wall(8.6, 21.7, 4.9, 9.9, T.panel, [(9.4, 5.6, 14.6, 9.1, .15), (15.6, 5.6, 20.8, 9.1, .15)], reveal=P.white, zref=4.9)
                    for x0 in (9.4, 15.6):
                        curtain(b, x0, x0 + 5.2, 5.6, 9.1, .06, spread(x0, x0 + 5.2, 1.3), [5.63, 7.35, 9.07])
                k.box(8.3, 14.45, Z, 8.9, 15.1, 9.75, P.white, .04, 'TB')                       # 开口两侧大柱
                k.box(8.2, 14.35, Z, 9.0, 15.2, .5, P.lgray, .03, 'B')
                k.wall(8.6, 21.7, 9.9, 10.22, P.white, y=14.7)
        k.box(-8.6, 14.5, 4.55, 8.6, 15.06, 4.95, P.white, .04)
        curtain(b, -8.3, 8.3, 4.95, 9.7, 14.86, spread(-8.3, 8.3, 1.38), [4.98, 6.6, 8.2, 9.67], md=.12, glass=False)
        k.box(-8.6, 14.62, 9.68, 8.6, 15.02, 10.0, P.white, .03)
        # 台阶 8 级，每级 0.16 × 0.30
        for i in range(8):
            y = 12.9 + i * .3
            k.box(-8.25, y, Z + i * .16, 8.25, 15.0, Z + (i + 1) * .16, P.stone, .0, 'BN' if i else 'BN', top=P.offwhite)
            k.box(-8.24, y - .012, Z + (i + 1) * .16 - .05, 8.24, y + .05, Z + (i + 1) * .16 + .004, P.yellow if i in (0, 7) else P.sky, 0, 'NBEW')
        for s in (-1, 1):                            # 楼梯两侧的墙
            k.box(s * 8.25, 11.4 if s > 0 else 8.4, Z, s * 8.62, 15.0, 4.9, P.offwhite, .03, 'B')
        for s in (-1, 1):                            # 墙上三色导向带顺着台阶往上走，再挂几张海报
            with k.at(s * 8.25, 0, 0, -90 * s):
                o, y0 = (-1, 11.46) if s > 0 else (1, 8.46)
                for h, sp in ((.60, P.sky), (.78, P.rose), (.96, P.green)):
                    k.new()
                    for (a, za), (d, zd) in (((y0, 0.), (12.75, 0.)), ((12.75, 0.), (14.96, 1.18))):
                        q = [(o * a, -.012, Z + h + za), (o * d, -.012, Z + h + zd), (o * d, -.012, Z + h + zd + .13), (o * a, -.012, Z + h + za + .13)]
                        k.emit(q if o > 0 else q[::-1], sp)
                for y, z, q in (((12.05, 1.52, 'po_read'), (13.75, 2.42, 'po_coexist')) if s > 0 else ((9.35, 1.52, 'po_soda'), (10.95, 1.52, 'po_sakura'), (13.45, 2.32, 'po_firework'))):
                    adframe(b, o * y, z, 1.24, 1.74, S[q], P.white, .05)
        def hand(x, s=0):
            q = [(x, 12.3, Z + .92), (x, 12.8, Z + .92), (x, 15.0, PZ + .92), (x, 15.5, PZ + .92)]
            for dz in (0, -.3):
                k.tube([(a, u, z + dz) for a, u, z in q], .026, P.silver, 7)
            for u, z in ((12.4, Z), (13.6, Z + .16 * 3), (14.8, Z + .16 * 7), (15.4, PZ)):
                k.tube([(x, u, z), (x, u, z + (.92 if u < 12.8 or u > 15 else 1.0 if u < 14 else .93))], .024, P.silver, 6)
        for x in (-7.95, -2.75, 2.75, 7.95):
            hand(x); c.box(x - .04, 12.3, 0, x + .04, 15.5, PZ + .95)
        c.poly([(-8.3, 12.6, Z), (8.3, 12.6, Z), (8.3, 15.02, PZ), (-8.3, 15.02, PZ)])      # 台阶在碰撞体里是一道坡
        for s in (-1, 1):
            c.box(s * 8.25, 11.4 if s > 0 else 8.4, 0, s * 8.62, 15.0, 4.9)
        # 顶灯：玻璃球串
        for i, x in enumerate((-19.5, -14.5, -9.5, 9.5, 14.5, 19.5)):
            for j, y in enumerate((3.6, 5.4)):
                z = 6.6 + ((i * 3 + j * 2) % 4) * .42
                k.tube([(x, y, z + .3), (x, y, zm(y) - .2)], .012, P.silver, 4)
                ball(b, x, y, z, .34, m.lamp, 14, 7); k.lathe([(.12, z + .28), (.12, z + .36), (0, z + .36)], x, y, P.gold, 8)
            L.lamp((x, 4.5, 6.8), '#FFE9C4', 9, 'indoor')
        L.lamp((0, 2.5, 8.5), '#FFF1D8', 13, 'indoor'); L.lamp((0, 10.5, 4.2), '#FFF1D8', 10, 'indoor')
        # 侧墙：樱花壁画 + 海报
        for s in (-1, 1):
            with k.at(s * 21.72, 0, 0, -90 * s):
                o = -1 if s > 0 else 1
                for i, q in enumerate(('po_sakura', 'po_read', 'po_lost') if s > 0 else ('po_firework', 'po_soda', 'po_coexist')):
                    adframe(b, o * (2.2 + i * 1.75), 1.0, 1.24, 1.74, S[q], P.white, .05)
                mural(b, o)
        for s in (-1, 1): k.box(s * 21.86 - .12, .55, Z, s * 21.86 + .12, .85, 9.8, P.white, 0, 'BTS')      # 转角空腔塞实
        for a, d in ((-21.95, -8.55), (8.55, 21.95)): k.box(a, 14.68, 10.19, d, 15.02, 10.26, P.white, .02)      # 后墙压顶
        kiosk(b); tickets(b); gates(b); booth(b)
        # 绿岛坐凳
        for s in (-1, 1):
            q = [(s * 13.6 + math.copysign(abs(math.cos(t)) ** .7, math.cos(t)) * 2.3, 3.9 + math.copysign(abs(math.sin(t)) ** .7, math.sin(t)) * .78) for t in (TAU * i / 24 for i in range(24))]
            inner = [(s * 13.6 + (x - s * 13.6) * .72, 3.9 + (y - 3.9) * .46) for x, y in q]
            k.prism(q, Z + .10, Z + .43, P.offwhite, P.wood, .03, P.slate); k.prism(offset(q, -.08, True), Z - .02, Z + .12, P.slate, P.slate)
            k.prism(inner, Z + .40, Z + .72, P.white, P.soil, .03)
            for i in range(5):
                x = s * 13.6 - 1.2 + i * .6
                shrub(b, x, 3.9, Z + .68, .42, .74 + .2 * (i % 2), 'fern' if i % 2 else 'bush', 4, i)
            flowers(b, inner, Z + .7, ('f_white', 'f_pink'), .4, .34, 90 + s, .06)
            c.prism(q, 0, Z + .43); c.prism(inner, 0, 1.2)
            L.spot('hall_seat_%s' % 'ew'[s > 0], 'sit', '大厅的长凳', (s * 13.6 + 1.0, 3.28, Z + .43), (0, -1))
            L.stand((s * 13.6 - 1.1, 3.28, Z + .43), (0, -1), 'sit', 'adult'); L.stand((s * 13.6 - .4, 4.55, Z + .43), (0, 1), 'sit', 'student' if s > 0 else 'elder')
        # 门厅一侧的立式信息屏
        for x, sp in ((-7.9, S.po_coexist), (7.9, S.po_firework)):
            with k.at(x, 1.2, Z, 0):
                k.box(-.52, -.10, 0, .52, .14, 2.2, P.white, .05, 'B'); k.pane(-.44, .55, .44, 1.80, -.106, sp, .4); k.box(-.44, -.108, .38, .44, -.1, .42, P.green, 0, 'N')
                c.box(-.52, -.1, 0, .52, .14, 2.2)
        L.sound('station', (0, 5, 2), 24); L.sound('indoor', (0, 9, 2), 14)
        L.stand((-3.4, 3.2, Z), (0, 1), 'stand', 'adult'); L.stand((-13.9, 7.2, Z), (0, 1), 'work', 'adult'); L.stand((-12.4, 6.8, Z), (0, 1), 'queue', 'student'); L.stand((-12.3, 5.9, Z), (0, 1), 'queue', 'elder')
        L.stand((4.0, 5.2, Z), (-.6, 1), 'phone', 'student'); L.stand((1.2, 4.2, Z), (-.2, 1), 'stand', 'elder'); L.stand((9.6, 6.6, Z), (0, 1), 'stand', 'student')


def mural(b, o):
    """大厅山墙上的剪纸浮雕：山、海、环线小电车。局部 x = o·t，t 从正门往里。"""
    k, P = b.k, b.P
    def lay(p, h0, h1, sp, side=None):
        q = [(o * t, z) for t, z in p]
        if sum(a[0] * c[1] - c[0] * a[1] for a, c in zip(q, q[1:] + q[:1])) < 0: q = q[::-1]
        k.prism(q, h0, h1, side or sp, sp)
    A, B, z0, z1 = .5, 14.4, 3.85, 9.3
    disc = lambda t, z, r, n=20: [(t + r * math.cos(TAU * i / n), z + r * math.sin(TAU * i / n)) for i in range(n)]
    def hill(f, n=22, e=0.): return [(A + e, z0 - e)] + [(A + e + (B - A - 2 * e) * i / n, f((B - A) * i / n)) for i in range(n + 1)] + [(B - e, z0 - e)]
    k.wall(min(o * .1, o * 14.9), max(o * .1, o * 14.9), Z, .92, b.T.wood, y=-.02, zref=Z); k.box(min(o * .1, o * 14.9), -.06, .90, max(o * .1, o * 14.9), 0, .97, P.white, 0, 'NEW'); k.box(min(o * .1, o * 14.9), -.05, Z - .02, max(o * .1, o * 14.9), 0, .26, P.white, 0, 'NEWB')
    with vplane(b, 0):
        lay([(A, z0), (B, z0), (B, z1), (A, z1)], 0, .03, P.sky, P.white)
        lay(disc(10.4, 7.55, 1.18, 28), .02, .05, P.lemon); lay(disc(10.4, 7.55, .92, 28), .04, .07, P.white)
        for t, z, s in ((2.9, 8.2, 1.), (12.9, 8.55, .7), (6.6, 8.6, .6)):
            for u, v, r in ((-.75, 0, .38), (0, .18, .56), (.72, .02, .42)): lay(disc(t + u * s, z + v * s, r * s, 16), .02, .085 + (u + .75) * .006, P.white)
        lay(hill(lambda u: 6.15 + .85 * math.sin(u * .62 + .4) + .35 * math.sin(u * 1.7), e=.01), .03, .10, P.lilac, P.white)
        lay(hill(lambda u: 5.55 + .55 * math.sin(u * .8 + 2.4) + .18 * math.sin(u * 2.1 + 1), e=.015), .08, .14, P.mint, P.white)
        lay(hill(lambda u: 4.92 + .20 * math.sin(u * .9 + 4.), e=.02), .12, .17, P.aqua, P.white)
        lay(hill(lambda u: 4.62 + .10 * math.sin(u * 1.1), e=.025), .16, .20, P.blue, P.white)
        lay([(A + .03, 5.02), (B - .03, 5.02), (B - .03, 5.12), (A + .03, 5.12)], .16, .233, P.white)
        for i in range(12): lay([(A + .5 + i * 1.2 - .05, z0), (A + .5 + i * 1.2 + .05, z0), (A + .5 + i * 1.2 + .05, 5.03), (A + .5 + i * 1.2 - .05, 5.03)], .16, .22, P.white)
        for i in range(3):                           # 小电车过桥
            t = 5.1 + i * 1.62
            lay(rrect(t, 5.15, t + 1.54, 5.80, .12, 3), .06, .27, P.white); lay([(t - .005, 5.26), (t + 1.545, 5.26), (t + 1.545, 5.38), (t - .005, 5.38)], .22, .276, P.green)
            for j in range(4): lay([(t + .16 + j * .33, 5.48), (t + .40 + j * .33, 5.48), (t + .40 + j * .33, 5.70), (t + .16 + j * .33, 5.70)], .22, .278, P.navy)
        for t, z, s in ((1.5, 4.5, 1.), (3.6, 4.2, .8), (12.2, 4.35, 1.), (13.6, 4.6, .75), (10.9, 4.1, .7)):    # 樱花树
            lay([(t - .05, z0 - .03), (t + .05, z0 - .03), (t + .04, z + .5 * s), (t - .04, z + .5 * s)], .14, .23, P.brown)
            for i, (u, v, r) in enumerate(((-.36, .5, .36), (.36, .52, .36), (0, .85, .46), (0, .42, .34))): lay(disc(t + u * s, z + v * s, r * s, 14), .08, .24 + .012 * i, P.pink if i % 2 else P.rose)
        q = [(o * t, z) for t, z in ((A, z0), (B, z0), (B, z1), (A, z1))]
        k.sweep(q if o > 0 else q[::-1], [(.10, 0), (.10, .28), (-.06, .28), (-.06, 0)], P.white, True)


def goods(b, x0, x1, z0, z1, y, sp, rows=3, d=.42, wood=None, pic=3):
    """货架：侧板、层板，层板后面贴货品图。pic 是图里有几行货。"""
    k, P = b.k, b.P
    w = wood or P.white
    k.box(x0, y, z0, x0 + .04, y + d, z1, w, 0, 'B'); k.box(x1 - .04, y, z0, x1, y + d, z1, w, 0, 'B'); k.box(x0 + .03, y + d - .02, z0, x1 - .03, y + d - .004, z1 - .004, w, 0, 'BEW')
    h = (z1 - z0 - .10) / rows
    for i in range(rows + 1):
        z = z0 + .08 + i * h
        k.box(x0 + .04, y + .015, z - .03, x1 - .04, y + d - .02, z, w, 0, 'EW')
        if i < rows:
            n = max(1, round((x1 - x0) / 1.5))       # 按行取用，宽货架横着多贴几份，不拉长
            for j in range(n):
                r, u0, u1 = (i + j * 2) % pic, x0 + .04 + (x1 - x0 - .08) * j / n, x0 + .04 + (x1 - x0 - .08) * (j + 1) / n
                k.new(); k.emit([(u0, y + .10, z), (u1, y + .10, z), (u1, y + .16, z + h * .84), (u0, y + .16, z + h * .84)], sp.sub(0, 1 - (r + 1) / pic, 1, 1 - r / pic), [(0, 0), (1, 0), (1, 1), (0, 1)], (1, 1))
            k.box(x0 + .04, y - .004, z - .034, x1 - .04, y + .014, z + .012, P.coral if i % 2 else P.sky, 0, 'EWN')


def kiosk(b):
    """便利小店「小镜便利」：3 米进深的敞开门面。"""
    k, P, T, S, m, c, L, F = b.k, b.P, b.T, b.S, b.m, b.c, b.L, b.F
    x0, x1, y0, y1 = 8.6, 21.7, 8.4, 11.4
    with k.part('小店'):
        k.box(x0, y0 - .1, Z - .02, x0 + .36, y1, 3.25, P.white, .03, 'BT'); k.box(x1 - .36, y0 - .1, Z - .02, x1, y1, 3.25, P.white, .03, 'BTE')
        k.wall(x0 + .3, x1 - .3, Z, 3.3, P.cream, y=y1)
        k.box(x0 - .02, y0 - .25, 3.25, x1, 14.7, 3.45, P.white, .02, 'NE', bot=P.offwhite)
        k.box(x0 - .02, y0 - .28, 3.42, x1, y0 + .2, 4.86, P.white, .03, 'EB')
        k.box(x0 - .02, y0 + .15, 4.7, x1, 14.7, 4.86, P.offwhite, 0, 'NE'); k.box(x0, y0 + .18, 3.43, x0 + .1, 14.7, 4.72, P.cream, 0, 'BTSN')
        k.sign(x0 + 1.45, 3.62, x1 - 1.35, 3.62 + 1.21, y0 - .36, S.kiosk, P.white, .1, .02, .9, frame=.05)
        for i in range(3):
            k.box(x0 + 1.4 + i * 4.1, y0 + .5, 3.215, x0 + 3.9 + i * 4.1, y0 + .72, 3.25, m.lamp, 0, 'T'); k.box(x0 + 1.4 + i * 4.1, y0 + 1.8, 3.215, x0 + 3.9 + i * 4.1, y0 + 2.02, 3.25, m.lamp, 0, 'T')
        n = 26                                       # 波浪边条纹棚
        w = (x1 - x0 - .1) / n
        for i in range(n):
            a = x0 + .03 + i * w
            sp = P.coral if i % 2 else P.white
            k.loft([[(a, y0 - .98, 2.78), (a + w, y0 - .98, 2.78)], [(a, y0 - .96, 2.92), (a + w, y0 - .96, 2.92)], [(a, y0 - .24, 3.36), (a + w, y0 - .24, 3.36)]], sp, False, 30, sway=lambda p: .25 if p[2] < 2.8 else 0.)
            k.loft([[(a + w, y0 - .97, 2.78), (a, y0 - .97, 2.78)], [(a + w, y0 - .95, 2.91), (a, y0 - .95, 2.91)], [(a + w, y0 - .24, 3.34), (a, y0 - .24, 3.34)]], sp, False, 30)
            q = [(a + w * (.5 + .5 * math.cos(math.radians(180 + 180 * t / 6))), y0 - .98, 2.78 + w * .5 * math.sin(math.radians(180 + 180 * t / 6))) for t in range(7)]
            k.emit(q, sp, sway=[.3] * 7); k.emit([(u, v + .01, z) for u, v, z in q[::-1]], sp, sway=[.3] * 7)
        # 冰柜、货架
        for i in range(2):
            a = x0 + .5 + i * 2.5
            k.box(a, y1 - .62, Z, a + 2.42, y1 - .02, 2.45, P.white, .02, 'NB'); k.pane(a + .06, Z + .28, a + 2.36, Z + .28 + 1.72, y1 - .626, S.fridge, .9)
            k.box(a + .06, y1 - .64, 2.15, a + 2.36, y1 - .61, 2.40, P.sky, 0, 'N')
        goods(b, x0 + 5.6, x0 + 8.0, Z, 2.4, y1 - .46, S.gd_snack, 5, pic=4); goods(b, x0 + 8.0, x0 + 10.4, Z, 2.4, y1 - .46, S.gd_food, 5)
        goods(b, x0 + 10.45, x1 - .4, Z, 1.7, y1 - .46, S.gd_mag, 3, pic=2)
        k.pane(x0 + 10.6, 1.95, x0 + 12.4, 2.9, y1 - .02, S.menu, .4)
        for i, (a, sp) in enumerate(((x0 + 5.0, S.gd_food), (x0 + 7.4, S.gd_snack))):         # 门口矮货架
            for f in (0, 180):
                with k.at(a + .8, y0 + .75, 0, f):
                    goods(b, -.8, .8, Z, 1.38, -.30, sp, 3, .3, pic=3 + i)
            c.box(a, y0 + .42, 0, a + 1.6, y0 + 1.08, 1.38)
        # 收银台
        a = x1 - 3.4
        k.box(a, y0 + .15, Z, a + 2.6, y0 + .75, Z + .96, P.white, .03, 'B', top=P.wood); k.box(a - .02, y0 + .13, Z + .30, a + 2.62, y0 + .2, Z + .62, P.green, 0, 'NB')
        k.box(a + 1.5, y0 + .28, Z + .96, a + 1.95, y0 + .60, Z + 1.12, P.slate, .02, 'B')
        with k.at(a + 1.72, y0 + .5, Z + 1.12, tilt=-14):
            k.box(-.22, -.03, 0, .22, .02, .30, P.ink, .01); k.pane(-.19, .03, .19, .27, -.034, S.g_sky, .9)
        for i in range(5):                           # 糖果罐
            k.cyl(a + .2 + i * .22, y0 + .30, Z + .96, Z + 1.16, .075, P[('rose', 'lemon', 'mint', 'sky', 'peach')[i]], 9); k.cyl(a + .2 + i * .22, y0 + .30, Z + 1.16, Z + 1.20, .08, P.white, 9)
        c.box(a, y0 + .1, 0, a + 2.6, y0 + .8, 1.1)
        c.box(x0 - .02, y0 - .1, 0, x0 + .4, y1, 5); c.box(x1 - .36, y0 - .1, 0, x1, y1, 5); c.box(x0, y1 - .62, 0, x1, y1 + .3, 5); c.box(x0 - .02, y0 - .3, 3.2, x1, 15, 4.9, '')
        for i in range(9):                           # 顶上的绿植槽
            shrub(b, x0 + .9 + i * 1.45, y0 + .55, 4.95, .55, .62 + .12 * (i % 3), 'bush' if i % 3 else 'fern', 3, i)
        k.box(x0 + .2, y0 + .28, 4.84, x1 - .2, y0 + .86, 5.06, P.wood, .02, 'BE')
        for i in range(7):
            a = x0 + 1.0 + i * 1.9
            k.card(a, y0 + .22, 4.0, 1.2, 1.02, 0, F.ivy.sub(.1, .55, .9, 1.), ao=(.9, .9), sway=(.4, 0.))
        L.spot('kiosk', 'shop', '便利小店「小镜便利」', (x1 - 2.1, y0 - .75, Z), (0, 1)); L.stand((x1 - 1.8, y0 + 1.25, Z), (0, -1), 'work', 'staff'); L.stand((x0 + 3.4, y0 + 1.3, Z), (0, 1), 'stand', 'student')
        L.lamp((x0 + 6.5, y0 + 1, 2.9), '#FFF6E0', 7, 'indoor')


def tickets(b):
    """售票处：五台售票机、线路图、储物柜。"""
    k, P, T, S, m, c, L, F = b.k, b.P, b.T, b.S, b.m, b.c, b.L, b.F
    x0, x1, y = -21.7, -8.6, 8.4
    with k.part('售票处'):
        op = [(-14 + (i - 2) * 1.5 - .56, .80, -14 + (i - 2) * 1.5 + .56, 2.36, .16) for i in range(5)]
        k.wall(x0, x1, Z, 4.84, T.panel, op, y=y, reveal=P.lgray, zref=.12)
        k.new(); k.emit([(x0 + 3, y + .19, .6), (x1 - 2.4, y + .19, .6), (x1 - 2.4, y + .19, 2.6), (x0 + 3, y + .19, 2.6)], P.slate)      # 售票机背板
        k.box(x0, y - .10, Z - .02, x1, y + .02, .30, T.stone, .02, 'NBE', top=P.offwhite)
        k.box(x1 - .3, y - .12, Z - .02, x1 + .34, y + .3, 4.95, P.white, .03, 'BT')
        for i in range(5):
            cx = -14 + (i - 2) * 1.5
            k.box(cx - .54, y + .02, .82, cx + .54, y + .16, 2.34, P[('mint', 'sky', 'sky', 'sky', 'rose')[i]], .02, 'N')
            k.pane(cx - .47, .92, cx + .47, .92 + 1.29, y + .014, S.machine, .9)
            k.box(cx - .60, y - .30, .74, cx + .60, y + .02, .80, P.offwhite, .02, 'N'); k.box(cx - .52, y - .2, .52, cx + .52, y, .74, P.lgray, .02, 'NT')
            k.cyl_y(cx, y - .16, 2.56, .15, .16, P.navy, P.white, 16); k.text('%d' % (i + 1), .22, .02, P.navy, P.navy, cx - .01, 2.45, y - .165)
            if i:
                k.box(cx - .765, y - .34, 1.02, cx - .735, y, 1.72, P.white, .01, 'N')
        k.sign(-18.75, 2.86, -9.25, 2.86 + 1.98, y - .10, S.routemap, P.navy, .1, .02, .8, frame=.07)
        k.box(-18.6, y - .52, 4.96, -9.4, y + .06, 5.03, P.white, .02); k.box(-18.2, y - .46, 4.935, -9.8, y - .34, 4.965, m.lamp, 0, 'T')
        k.sign(-21.2, 3.3, -19.1, 3.3 + .444, y - .06, S.w_locker, P.navy, .06, .01, .6)
        # 储物柜
        for i in range(5):
            for j in range(4):
                a, z = -21.55 + i * .56, .32 + j * .62
                k.box(a, y - .34, z, a + .54, y - .02, z + .60, P[('white', 'aqua', 'white', 'milk')[(i * 3 + j * 2) % 4]], .012, 'NB' if j else 'N')
                k.box(a + .42, y - .352, z + .26, a + .47, y - .335, z + .38, P.coral if (i * 5 + j * 3) % 7 < 2 else P.green, 0, 'N')
        k.box(-21.6, y - .36, 2.80, -18.74, y, 2.90, P.navy, .02, 'N'); k.box(-21.6, y - .32, Z, -18.74, y, .32, P.slate, 0, 'NBT')
        c.box(-21.7, y - .36, 0, -18.7, y + .3, 5); c.box(x0, y - .1, 0, x1 + .3, y + .4, 5); c.box(-17.6, y - .3, 0, -10.4, y, .85)
        k.box(x0, y, 4.84, x1 + .32, 14.7, 4.96, P.offwhite, .02, 'WN'); k.box(x0 + .2, y + .2, 4.94, x1, y + .8, 5.16, P.wood, .02, 'BW')
        for i in range(9):
            shrub(b, x0 + .9 + i * 1.4, y + .5, 5.05, .55, .62 + .12 * (i % 3), 'fern' if i % 3 else 'bush', 3, i + 20)
        L.spot('ticket_machine', 'shop', '售票机', (-14, y - 1.0, Z), (0, 1)); L.spot('route_map', 'board', '镜原环线线路图', (-15.6, y - 2.4, Z), (0, 1)); L.spot('lockers', 'item', '储物柜', (-20.2, y - 1.1, Z), (0, 1))
        L.lamp((-14, y - 1.2, 3.4), '#FFF6E0', 7, 'indoor')


def gates(b):
    """六条检票通道，翻板感应打开。"""
    k, P, S, m, c, L = b.k, b.P, b.S, b.m, b.c, b.L
    lanes = [(-4.7, -3.7), (-3.4, -2.4), (-2.1, -1.1), (-.8, .2), (.5, 1.5), (1.8, 3.3)]
    cab = [(-5., -4.7)] + [(a[1], q[0]) for a, q in zip(lanes, lanes[1:])] + [(3.3, 3.6)]
    y0, y1 = 7.7, 9.5
    with k.part('闸机'):
        for i, (a, d) in enumerate(cab):
            q = rrect(a + .015, y0, d - .015, y1, .13, 4)
            k.prism(q, Z - .01, Z + .86, P.white, None, 0); k.prism(offset(q, .012, True), Z + .86, Z + .98, P.navy, P.slate, .025)
            k.prism(offset(q, .006, True), Z - .005, Z + .10, P.slate, P.slate)
            x = (a + d) / 2
            for f, u in ((0, y0), (180, y1)):
                with k.at(x, u, 0, f):
                    k.pane(-.10, Z + .52, .10, Z + .72, -.004, S.g_mint if (i + (f > 0)) % 2 else S.g_red, .9)
                    with k.at(0, .30, Z + .99, tilt=-66):
                        k.box(-.115, -.02, -.17, .115, .02, .17, P.ink, .01); k.pane(-.10, -.15, .10, .15, -.024, S.reader, .9)
            [k.box(u, y0 + .5, Z + .60, u + .014, y1 - .5, Z + .64, P.sky, 0) for u in (a + .006, d - .02)]
            c.box(a, y0, 0, d, y1, 1.15)
        n = 0
        for a, d in lanes:
            n += 1
            w = (d - a) / 2 - .03
            for s, x in (('L', a), ('R', d)):
                e = 1 if s == 'L' else -1
                nm = 'Flap_%d%s' % (n, s)
                piv = (x, 8.6, Z)
                q = [(x + e * u, z) for u, z in ((.0, .40), (w * .82, .40), (w, .50), (w, .84), (w * .82, .92), (.0, .92))]
                q = q if e > 0 else q[::-1]
                with k.mover('A_' + nm, piv):
                    k.new()
                    k.loft([[(u, 8.6 + t, Z + z) for u, z in q] for t in (.022, -.022)], P.white, True, 20)
                    k.emit([(u, 8.578, Z + z) for u, z in q], P.pink, nrm=(0., -1., 0.)); k.emit([(u, 8.622, Z + z) for u, z in q[::-1]], P.pink, nrm=(0., 1., 0.))
                with c.obj('C_' + nm, piv):
                    c.box(min(x, x + e * w), 8.56, .3, max(x, x + e * w), 8.64, 1.15, '')
                L.mover('A_' + nm, 'turn', (0, 0, 1), -84 * e, .35, 'near', collider='C_' + nm)
        # 玻璃围栏和工作人员通道
        for x0, x1 in ((-8.3, -5.05), (3.62, 4.42)):
            k.box(x0, 8.52, Z - .01, x1, 8.68, Z + .10, P.slate, .02, 'B'); k.box(x0, 8.55, Z + 1.12, x1, 8.65, Z + 1.18, P.silver, .015)
            k.glass(x0, Z + .10, x1, Z + 1.12, 8.59, m.glass)
            for x in spread(x0 + .05, x1 - .05, 1.05):
                k.box(x - .03, 8.55, Z + .08, x + .03, 8.65, Z + 1.13, P.silver, 0, 'TB')
            c.box(x0 - .1, 8.5, 0, x1 + .1, 8.7, 1.4)
        # 门架
        for s in (-1, 1):
            k.box(s * 8.45 - .14, 8.0, Z, s * 8.45 + .14, 8.4, 4.8, P.white, .03, 'B'); c.box(s * 8.45 - .14, 8.0, 0, s * 8.45 + .14, 8.4, 4.8)
        k.box(-8.6, 7.95, 4.36, 8.6, 8.45, 4.82, P.white, .03); k.box(-8.4, 7.93, 4.42, 8.4, 7.96, 4.47, P.green, 0, 'N')
        k.sign(-3.2, 4.885, 3.2, 5.685, 8.02, S.led_maint, P.ink, .22, .02, .95, frame=.07); k.sign(-3.0, 2.92, 1.8, 4.12, 8.0, S.depart, P.ink, .24, .02, .95, frame=.07)
        with k.at(0, 8.24, 0, 180): k.text('欢迎来到镜原', .48, .03, S.g_white, P.lgray, 0, 5.06, -.002, gap=.24)      # 背面：下了站台迎面看到
        for x in (-2.4, 1.2):
            k.box(x - .03, 8.1, 4.1, x + .03, 8.16, 4.4, P.silver)
        k.sign(-7.6, 3.3, -5.0, 3.85, 8.06, S.w_inner, P.white, .14, .02, .7); k.sign(4.6, 3.3, 7.2, 3.85, 8.06, S.w_outer, P.white, .14, .02, .7)
        for x in (-7.2, -5.4, 5.0, 6.8):
            k.box(x - .02, 8.1, 3.85, x + .02, 8.14, 4.4, P.silver)
        with k.at(0, 8.3, 0, 180):                   # 出站方向
            k.sign(-1.72, 3.28, .52, 3.28 + .474, .02, S.w_exit, P.white, .05, .01, .7); k.sign(.66, 3.28, 2.90, 3.28 + .474, .02, S.w_bus, P.white, .05, .01, .7)
            k.sign(-7.2, 3.3, -4.6, 3.85, .096, S.w_exit, None, rnd=.7); k.sign(5.0, 3.3, 7.6, 3.85, .096, S.w_bus, None, rnd=.7)
        L.spot('gates', 'look', '检票口', (-1.6, 6.6, Z), (0, 1)); L.spot('depart_board', 'look', '出发时刻屏', (1.6, 5.4, Z), (0, 1))
        L.stand((-4.8, 10.9, Z), (0, 1), 'stand', 'adult'); L.stand((6.4, 11.7, Z), (0, -1), 'phone', 'student')


def booth(b):
    """综合窗口：玻璃岗亭，里面有工作人员。"""
    k, P, S, m, c, L = b.k, b.P, b.S, b.m, b.c, b.L
    x0, x1, y0, y1 = 4.45, 8.2, 7.2, 10.6
    with k.part('综合窗口'):
        q = rrect(x0, y0, x1, y1, (.5, .36, .36, .5), 4)
        k.prism(q, Z - .01, Z + .92, P.white, P.wood, .02); k.prism(offset(q, .012, True), Z + .30, Z + .48, P.green, P.green, 0, side=True); k.prism(offset(q, .02, True), Z - .005, Z + .1, P.slate, P.slate)
        k.sweep(offset(q, .16, True), [(0, Z + .90), (0, Z + .97), (-.32, Z + .97), (-.32, Z + .90), (0, Z + .90)], P.lwood, True)
        g = q + q[:1]
        k.sweep(g, [(-.05, Z + .97), (-.05, 2.42)], m.glass); k.sweep(g[::-1], [(.07, Z + .97), (.07, 2.42)], m.glass)
        for x, y in ((x0 + .06, 8.0), (x0 + .06, 9.3), (5.4, y0 + .06), (6.8, y0 + .06), (x1 - .13, y0 + .13), (x1 - .13, y1 - .13), (6.2, y1 - .06)):
            k.box(x - .035, y - .035, Z + .96, x + .035, y + .035, 2.44, P.white, 0, 'TB')
        k.prism(offset(q, .14, True), 2.40, 2.86, P.white, P.offwhite, .04, True)
        k.box(x0 + .5, y0 - .165, 2.46, x1 - .4, y0 - .13, 2.50, P.green, 0, 'N')
        k.sign(4.92, 2.54, 4.92 + 1.42, 2.54 + .30, y0 - .146, S.w_office, None, rnd=.7); k.sign(6.38, 2.54, 6.38 + 1.42, 2.54 + .30, y0 - .146, S.w_lost, None, rnd=.7)
        k.box(5.3, 8.1, Z + .92, 5.9, 8.4, Z + .95, P.slate); k.box(5.35, 8.3, Z + .95, 5.85, 8.34, Z + 1.32, P.ink, .01); k.box(6.8, 9.6, Z + .92, 7.7, 10.2, Z + 1.5, P.sand, .02, 'B'); k.box(6.9, 9.58, Z + 1.0, 7.6, 9.61, Z + 1.42, P.books1, 0, 'N')
        k.box(5.0, 7.6, 2.36, 7.8, 10.2, 2.40, m.lamp, 0, 'T')
        c.path(rrect(x0 - .06, y0 - .06, x1 + .2, y1 + .06, .4, 2), .2, 0, 2.86, True); c.box(x0 - .1, y0 - .1, 2.42, x1 + .2, y1 + .1, 2.86, '')
        L.spot('station_office', 'talk', '综合窗口', (6.2, y0 - .95, Z), (0, 1)); L.stand((6.3, 8.7, Z), (0, -1), 'work', 'staff'); L.stand((7.4, 5.9, Z), (0, 1), 'queue', 'adult')
        L.lamp((6.3, 8.6, 2.2), '#FFF6E0', 5, 'indoor')


# ================================================================ 两翼
def wings(b):
    k, P, T, S, W, m, c, L, F = b.k, b.P, b.T, b.S, b.W, b.m, b.c, b.L, b.F
    for east in (True, False):
        with k.part('东翼面包房' if east else '西翼咨询处'), k.facing('N', 31.6 if east else -31.6, -46):
            X = 9.55
            if east:
                op1 = [(-8.2, .72, -2.3, 3.2, .3), (-1.2, .12, 1.2, 2.75, .5), (2.3, .72, 8.2, 3.2, .3)]
            else:
                op1 = [(-8.2, .72, -3.6, 3.2, .3), (-2.7, .12, -.5, 2.75, .5), (.6, 1.05, 4.2, 3.2, .3), (5.3, .12, 8.3, 2.9, 1.6)]
            op2 = [(-8.3, 5.45, -5.3, 7.45, .22), (-4.1, 5.45, -1.1, 7.45, .22), (1.1, 5.45, 4.1, 7.45, .22), (5.3, 5.45, 8.3, 7.45, .22)]
            k.wall(-X, X, Z - .06, 4.62, T.panel, op1, reveal=P.offwhite, zref=.12)
            k.wall(-X, X, 4.62, 8.12, P.cream if east else P.pale, op2, reveal=P.white)
            xs = [-X] + [v for o in sorted(op1) if o[1] < .2 for v in (o[0], o[2])] + [X]
            for a, d in zip(xs[::2], xs[1::2]):
                k.box(a, -.07, Z - .05, d, .0, .58, T.stone, .02, 'NB', top=P.offwhite)
            # 店招带
            k.box(-X - .02, -.18, 3.52, X + .02, .02, 4.62, P.choco if east else P.navy, .03, 'N'); k.box(-X - .05, -.30, 4.60, X + .05, .0, 4.76, P.white, .03, 'N')
            k.sign(-3.1, 3.63, 3.1, 3.63 + .90, -.25, S.bakery if east else S.info, P.white, .07, .02, .8, frame=.05)
            for s in (-1, 1):                        # 射灯
                for x in (4.2, 6.2, 8.2):
                    k.tube([(s * x, -.18, 4.42), (s * x, -.42, 4.46), (s * x, -.46, 4.38)], .016, P.ink, 5); k.lathe([(.075, 4.26), (.05, 4.38), (0, 4.38)], s * x, -.46, P.ink, 8); k.lathe([(0, 4.262), (.07, 4.262)], s * x, -.46, m.lamp, 8)
            # 二层
            for i, o in enumerate(op2):
                win(b, *o[:4], [W[('n1', 'o3', 'o4', 'n2')[(i + east) % 4]], W[('o4', 'n1', 'n2', 'o2')[(i + east) % 4]]], 4, 1, dep=.22, cellsx=2, zs=[6.9], f=P.white if not east else P.choco)
                if east:
                    q = rect(o[0] + .1, -.42, o[2] - .1, -.10)
                    k.sweep(q, [(0, 5.05), (.03, 5.36), (-.05, 5.36), (-.05, 5.28)], P.wood, True); k.new(); k.emit([(x, y, 5.05) for x, y in q[::-1]], P.wood); k.new(); k.emit([(x, y, 5.30) for x, y in q], P.soil)
                    flowers(b, q, 5.28, ('f_pink', 'f_white', 't_red'), .32, .36, i, .0)
                else:
                    for x in spread(o[0], o[2], .5):
                        k.box(x - .02, -.30, 5.35, x + .02, .0, 7.55, P.white, 0, 'N')
                    k.box(o[0] - .06, -.32, 7.55, o[2] + .06, 0, 7.61, P.white, .01, 'N')
            for x in (-4.7, 0., 4.7):
                k.box(x - .16, -.09, 4.76, x + .16, .02, 8.12, P.white, .02, 'NTB')
            # 檐口、女儿墙
            k.sweep([(X, 14.), (X, 0), (-X, 0), (-X, 14.)][::-1], [(0, 8.10), (.10, 8.10), (.24, 8.26), (.24, 8.44), (.02, 8.50), (.02, 9.02), (.08, 9.02), (.08, 9.14), (-.22, 9.14), (-.22, 8.6)], P.white, thr=24)
            k.new(); k.emit([(-X, 0, 8.62), (X, 0, 8.62), (X, 14, 8.62), (-X, 14, 8.62)], P.mgray)
            if east:                                 # 面包房：橱窗里真有面包架
                for a, d in ((-8.2, -2.3), (2.3, 8.2)):
                    k.frame(a, .72, d, 3.2, .12, .08, .10, P.choco, 4, 1, zs=[2.55], back=False)
                    k.glass(a + .06, .78, d - .06, 3.14, .17, m.glass)
                    k.box(a, .3, .66, d, 1.5, .80, P.wood, 0, 'NEWB'); k.wall(a, d, .78, 3.2, P.peach, y=1.5); k.new(); k.emit([(a, .3, 3.2), (a, 1.5, 3.2), (d, 1.5, 3.2), (d, .3, 3.2)][::1], P.cream, chk=False)
                    for e, u in ((a, 90), (d, -90)):
                        with k.at(e, 0, 0, u):
                            k.new(); k.emit([(.3, 0, .78), (1.5, 0, .78), (1.5, 0, 3.2), (.3, 0, 3.2)] if e == a else [(-1.5, 0, .78), (-.3, 0, .78), (-.3, 0, 3.2), (-1.5, 0, 3.2)], P.cream, chk=False)
                    for z in (.80, 1.50, 2.1):
                        k.box(a + .02, .62 + z * .22, z - .02, d - .02, 1.49, z + .02, P.lwood, 0, 'NBEW' if z < 1 else 'NEW')
                        x, i = a + .55, 0
                        while x < d - .4:            # 面包：法棍、圆包、吐司
                            y, q = .86 + z * .16, (int(x * 7) + int(z * 5)) % 3
                            if q == 0: k.box(x - .16, y - .12, z + .02, x + .16, y + .12, z + .22, P.tan, .05, 'B', top=P.sand)
                            elif q == 1: k.lathe([(.15, z + .02), (.17, z + .08), (.11, z + .16), (0, z + .18)], x, y, P.orange if i % 2 else P.lwood, 9, 60)
                            else: k.tube([(x - .10, y - .2, z + .07), (x, y, z + .10), (x + .10, y + .2, z + .07)], [.05, .075, .05], P.lwood, 6)
                            x += .42; i += 1
                    L.lamp(((a + d) / 2, -.2, 2.9), '#FFDDA0', 5, 'indoor')
                    n = 14                           # 条纹雨棚
                    w = (d - a + .4) / n
                    for i in range(n):
                        u = a - .2 + i * w
                        sp = P.orange if i % 2 else P.cream
                        k.loft([[(u, -1.12, 2.80), (u + w, -1.12, 2.80)], [(u, -1.10, 2.98), (u + w, -1.10, 2.98)], [(u, -.02, 3.44), (u + w, -.02, 3.44)]], sp, False, 30, sway=lambda p: .3 if p[2] < 2.9 else 0.)
                        k.loft([[(u + w, -1.11, 2.80), (u, -1.11, 2.80)], [(u + w, -1.09, 2.97), (u, -1.09, 2.97)], [(u + w, -.02, 3.42), (u, -.02, 3.42)]], sp, False, 30)
                    for u in (a - .2, d + .2):
                        q = [(u, -1.10, 2.98), (u, -.02, 3.44), (u, -.02, 2.98)]
                        k.emit(q if u < a else q[::-1], P.cream); k.emit([(x + (.006 if u < a else -.006), y, z) for x, y, z in (q[::-1] if u < a else q)], P.cream)
            else:
                win(b, -8.2, .72, -3.6, 3.2, [W.h1, W.h2], 3, 1, dep=.3, cellsx=2, zs=[2.6])
                win(b, .6, 1.05, 4.2, 3.2, [W.s3, W.h2], 2, 1, dep=.3, cellsx=2, sill=False); k.box(.4, -.42, .98, 4.4, .22, 1.06, P.wood, .02, 'N'); c.box(.4, -.42, 0, 4.4, 0, 1.06)
                for x in (.9, 3.9):
                    k.box(x - .03, -.34, .72, x + .03, -.02, .98, P.white, 0, 'NT')
                # 洗手间入口
                k.wall(5.3, 8.3, Z, 2.9, P.aqua, y=1.6); k.new()
                for a, sg in ((5.6, 1), (7.2, -1)):
                    k.box(a, 1.50, Z, a + .84, 1.6, 2.2, P.white, .02, 'NB'); k.box(a + (.70 if sg > 0 else .10), 1.44, 1.05, a + (.74 if sg > 0 else .14), 1.5, 1.35, P.silver, .01)
                k.sign(5.75, 2.36, 5.75 + 2.1, 2.36 + .444, 1.594, S.w_wc, None, rnd=.6); k.box(5.5, -.2, 2.95, 8.1, .0, 3.42, P.white, .03, 'N'); k.pane(5.75, 2.98, 7.85, 2.98 + .41, -.206, S.w_wc, .6)
                k.box(5.3, .1, Z - .02, 8.3, 1.6, Z + .006, P.pale, 0, 'BSEWN')
                k.box(-8.6, -1.3, 3.36, 4.7, .0, 3.50, P.white, .03, 'N'); k.box(-8.4, -1.22, 3.33, 4.5, -1.1, 3.36, m.lamp, 0, 'T')     # 平雨棚
                L.lamp((-6, -.6, 3.0), '#FFF1D8', 5, 'indoor'); L.lamp((6.8, .6, 2.6), '#E8F4FF', 4, 'indoor')
            # 门
            dx = 0 if east else -1.6
            hw = 1.2 if east else 1.1
            fr = P.choco if east else P.white
            k.box(dx - hw, .30, 2.24, dx + hw, .50, 2.75, fr, 0, 'NEW'); k.pane(dx - hw + .1, 2.32, dx + hw - .1, 2.68, .29, S.open if east else S.g_sky, .8) if not east else k.pane(dx - .46, 2.33, dx + .46, 2.675, .29, S.open, .8)
            for s in (-1, 1):
                a, d = (dx - hw, dx) if s < 0 else (dx, dx + hw)
                k.frame(a + .01, Z + .02, d - .01, 2.24, .36, .09, .06, fr, 1, 1, zs=[.62], back=False); k.pane(a + .08, .66, d - .08, 2.18, .405, W.s2 if east else W.h2, .8); k.pane(a + .08, .2, d - .08, .60, .39, fr, 0.)
                k.box(dx + s * .10 - .018, .29, 1.0, dx + s * .10 + .018, .33, 1.5, P.gold if east else P.silver, 0)
            k.box(dx - .05, .422, Z, dx + .05, .435, 2.24, P.ink, 0, 'BT')      # 门缝后的挡条
            k.box(dx - hw, -.06, Z - .02, dx + hw, .5, Z + .02, P.silver, 0, 'BN')
            if east:
                k.prism(rrect(-1.3, -1.2, 1.3, -.12, .1, 2), Z, Z + .015, P.brick)         # 门垫
            # 外侧端墙
            with k.at(-X if east else X, 0, 0, -90 if east else 90):
                o = -1 if east else 1
                q = lambda a, d: (min(o * a, o * d), max(o * a, o * d))
                lo, hi = q(0, 14)
                ops = [(*[q(2, 4.6)[0], 1.2, q(2, 4.6)[1], 2.9], .2), (*[q(6.4, 7.4)[0], .12, q(6.4, 7.4)[1], 2.3], .3), (*[q(2, 4.6)[0], 5.45, q(2, 4.6)[1], 7.3], .2), (*[q(8.6, 11.2)[0], 5.45, q(8.6, 11.2)[1], 7.3], .2)]
                k.wall(lo, hi, Z - .06, 4.62, T.panel, ops[:2], reveal=P.offwhite, zref=.12); k.wall(lo, hi, 4.62, 8.12, P.cream if east else P.pale, ops[2:], reveal=P.white)
                for i, g in enumerate((ops[0], ops[2], ops[3])):
                    win(b, *g[:4], [W.o1, W.o3, W.o5][i], 3, 1, dep=.2)
                g = ops[1]
                k.box(g[0], .2, Z, g[2], .3, 2.3, P.teal, .0, 'NB'); k.box(g[0] + .08, .17, .3, g[2] - .08, .2, 2.2, P.teal, .015, 'N'); k.box(g[0] + .16, .12, 1.05, g[0] + .20, .17, 1.3, P.silver, 0); k.pane(g[0] + .3, 1.5, g[2] - .3, 1.9, .165, P.offwhite, 0.)
                k.box(g[0] - .2, -.6, 2.42, g[2] + .2, 0, 2.5, P.white, .02, 'N')
                a, d = q(0, 6.4); k.box(a, -.07, Z - .05, d, .0, .58, T.stone, .02, 'NB', top=P.offwhite); a, d = q(7.4, 14); k.box(a, -.07, Z - .05, d, .0, .58, T.stone, .02, 'NB', top=P.offwhite)
                k.box(lo - (0 if east else .05), -.10, 4.60, hi + (.05 if east else 0), .0, 4.76, P.white, .03, 'N')
                ac(b, o * 9.4, -.02, 3.0); ac(b, o * 10.6, -.02, 3.0); ac(b, o * 6.4, -.02, 5.0) ; pipe(b, o * 13.2, 0, Z, 8.1); pipe(b, o * 5.5, 0, Z, 8.1); meter(b, o * 8.2, 1.25); meter(b, o * 8.65, 1.25, 'lgray'); vent(b, o * 11.8, 2.6)
                for i, g in enumerate((9.4, 10.6)):
                    k.tube([(o * g + .3, -.05, 3.2), (o * g + .5, -.05, 3.0), (o * g + .5, -.05, 1.8 + i * .3), (o * (11.7 + i * .06), -.05, 1.8 + i * .3), (o * (11.7 + i * .06), -.03, .7)], .022, P.offwhite, 5)
                adframe(b, o * 12.4, .95, 1.0, 1.4, S.po_soda if east else S.po_sakura, P.slate, .06)
            c.box(-X - .05, -.05, 0, X + .05, 14, 9.2)
            # 屋顶设备
            for i in range(4):
                ac(b, -6.6 + i * 1.5, 9.4, 8.62, 1.1, .44, .9)
            k.box(-7.6, 9.6, 8.62, -.9, 9.7, 9.9, P.white, .02, 'B')
            for i in range(9):
                k.box(-7.5 + i * .74, 9.52, 8.7, -7.0 + i * .74, 9.6, 9.8, P.vent, 0, 'NB')
            k.cyl(5.4, 9.2, 9.2, 11.0, 1.15, P.aqua if east else P.white, 20, bev=.12, bot=True); k.lathe([(1.18, 9.9), (1.18, 9.98), (1.15, 9.98)], 5.4, 9.2, P.mgray, 20)
            for a in (45, 135, 225, 315):
                k.cyl(5.4 + .8 * math.cos(math.radians(a)), 9.2 + .8 * math.sin(math.radians(a)), 8.6, 9.2, .07, P.slate, 6)
            k.tube([(4.3, 9.2, 9.4), (3.4, 9.2, 9.4), (3.4, 9.2, 8.85), (3.4, 3.0, 8.85), (-3, 3.0, 8.85)], .06, P.silver, 6)
            k.box(6.4, 2.6, 8.62, 8.2, 4.6, 10.7, P.offwhite, .03, 'B', top=P.navy); k.box(6.9, 2.56, 8.7, 7.7, 2.62, 10.5, P.teal, .01, 'N')
            for u in ((-5.4, 4.6), (-3.4, 5.6), (.6, 5.0)):
                k.cyl(*u, 8.6, 9.3, .16, P.silver, 10); k.lathe([(0, 9.24), (.28, 9.24), (.28, 9.32), (0, 9.5)], *u, P.silver, 10, 60)
            if east:
                L.spot('bakery_window', 'look', '「车票面包房」橱窗', (-5, -1.4, Z), (0, 1)); L.prop('a_board', (1.9, -1.0, Z), (0, -1)); L.stand((-4.2, -1.5, Z), (0, 1), 'stand', 'child'); L.stand((3.4, -1.6, Z), (0, 1), 'stand', 'student')
                L.spot('bakery_door', 'shop', '车票面包房', (0, -1.0, Z), (0, 1))
            else:
                L.spot('tour_info', 'talk', '观光咨询处', (2.4, -1.1, Z), (0, 1)); L.stand((-1.6, -2.2, Z), (.4, -1), 'stand', 'adult'); L.stand((3.2, -1.2, Z), (0, 1), 'chat', 'adult')


# ================================================================ 站台
def platform(b):
    k, P, T, G, S, W, m, c, L, F = b.k, b.P, b.T, b.G, b.S, b.W, b.m, b.c, b.L, b.F
    with k.part('站台'):
        g = Ground()
        g.add(rect(-60, -73.4, 60, -60), m.paving, PZ)
        def st(x0, y0, x1, y1, w, sp):
            L_ = math.hypot(x1 - x0, y1 - y0); dx, dy = (x1 - x0) / L_, (y1 - y0) / L_
            ox, oy = x0 + dy * w / 2, y0 - dx * w / 2
            g.add([(ox, oy), (ox + dx * L_, oy + dy * L_), (ox + dx * L_ - dy * w, oy + dy * L_ + dx * w), (ox - dy * w, oy + dx * w)], sp, PZ, ('strip', ox, oy, dx, dy, w))
        for x in range(-56, 57, 8):
            st(x, -72.0, x, -60, .4, G.band2)
        st(-60, -73.25, 60, -73.25, .3, G.kerb); st(-60, -72.92, 60, -72.92, .1, G.white); st(-60, -72.45, 60, -72.45, .4, G.tac_dot); st(-60, -71.9, 60, -71.9, .1, G.yellow)
        st(2.2, -61.1, 2.2, -72.25, .4, G.tac_bar); st(-52, -64.8, 52, -64.8, .4, G.tac_bar)
        g.add(rect(1.8, -65.2, 2.6, -64.4), G.tac_dot, PZ, ('strip', 1.8, -65.2, 1., 0., .4)); st(-7.9, -60.9, 7.9, -60.9, .4, G.tac_dot)      # 楼梯顶一整条提示盲道，和大厅那段在同一侧
        g.scatter([(x + .3 * (i % 3), y) for i, (x, y) in enumerate((x, y) for x in range(-58, 60, 4) for y in (-61, -63.4, -65.8, -68.2, -70.6))])
        g.build(k, P.curb)
        # 站台边墙：面向轨道
        with k.facing('S', 0, -73.4):
            for a in range(-60, 60, 12):
                k.wall(a, a + 12, -.05, 1.32, P.concrete, [(x, .35, x + 1.8, .95, .25) for x in (a + 1, a + 4, a + 7, a + 10 - .2)], reveal=P.dgray)
                k.new()
                for x in (a + 1, a + 4, a + 7, a + 10 - .2):
                    k.pane(x, .35, x + 1.8, .95, .25, P.slate, 0.)
                k.box(a, -.06, 1.24, a + 12, .0, 1.398, P.offwhite, 0, 'NEW'); k.box(a, -.07, 1.28, a + 12, -.055, 1.33, P.yellow, 0, 'NEW')
        # 两端和北侧挡墙
        for s, f in ((-1, 'W'), (1, 'E')):
            with k.facing(f, s * 60, -66.7):
                k.wall(-6.7, 6.7, -.05, 1.4, T.stone, zref=-.1)
                k.box(-6.65, -.04, 1.36, 6.65, .3, 1.46, P.offwhite, .02, 'B')
                for x in spread(-6.5, 6.5, 1.1):
                    k.box(x - .03, .1, 1.45, x + .03, .16, 2.65, P.white, 0, 'B')
                for z in (1.62, 1.88, 2.14, 2.40, 2.62):
                    k.box(-6.6, .11, z - .02, 6.6, .15, z + .02, P.white, 0, 'EW')
            c.box(s * 59.6, -73.4, 0, s * 60, -60, 3.4)
            with k.facing('N', s * 50.4, -60):
                k.wall(-9.6, 9.6, -.02, 1.4, T.stone, zref=0.)
                k.box(-9.57, -.05, 1.34, 9.57, .3, 1.46, P.offwhite, .02, 'B')
                for x in spread(-9.4, 9.4, 1.175):
                    k.box(x - .03, .08, 1.45, x + .03, .14, 2.65, P.white, 0, 'B')
                for z in (1.62, 1.88, 2.14, 2.40, 2.62):
                    k.box(-9.5, .09, z - .02, 9.5, .13, z + .02, P.white, 0, 'EW')
                c.box(-9.7, 0, 0, 9.7, .35, 3.4)
            hedge(b, s * 50.4 - 9.2, -59.85, s * 50.4 + 9.2, -58.95, Z, Z + .95)
            c.box(s * 50.4 - 9.4, -60, 0, s * 50.4 + 9.4, -58.9, 1.4)
        c.box(-60, -73.4, 0, 60, -60.0, PZ)
        # 站房背面：两翼和大厅朝站台的墙
        with k.facing('S', 0, -60.0):
            for s in (-1, 1):
                a, d = (-22., -8.6) if s < 0 else (8.6, 22.)
                k.wall(a, d, PZ - .05, 5.2, T.panel, y=.0, zref=PZ); k.wall(a, d, 5.2, 10.22, P.offwhite, [(min(s * u, s * v), 5.6, max(s * u, s * v), 9.1, .15) for u, v in ((9.4, 14.6), (15.6, 20.8))], y=.0, reveal=P.white)
                k.box(a, -.08, PZ - .02, d, .0, PZ + .26, P.stone, .02, 'NB')
                for i, q in enumerate((('po_read', 'po_coexist', 'po_soda'), ('po_sakura', 'po_firework', 'po_lost'))[s > 0]):
                    adframe(b, (a + d) / 2 + (i - 1) * 2.1, PZ + .75, 1.3, 1.83, S[q], P.white, .07, lamp=True)
                a, d = (-41.15, -22.) if s < 0 else (22., 41.15)
                ow = [(a + 1.6 + i * 4.4, 3.2, a + 4.0 + i * 4.4, 4.3, .2) for i in range(4)]
                ow2 = [(a + 1.6 + i * 4.4, 5.5, a + 4.0 + i * 4.4, 7.4, .2) for i in range(4)]
                k.wall(a, d, PZ - .05, 4.7, T.panel, ow, zref=PZ, reveal=P.white); k.wall(a, d, 4.7, 8.12, P.cream if s > 0 else P.pale, ow2, reveal=P.white)
                for i, o in enumerate(ow + ow2):
                    win(b, *o[:4], W[('o3', 'o1', 'n1', 'o5', 'o4', 'n2', 'o2', 'o6')[(i * 3 + (s > 0)) % 8]], 2, 1, dep=.2)
                k.box(a, -.08, PZ - .02, d, .0, PZ + .26, P.stone, .02, 'NB'); k.box(a, -.06, 4.62, d, .0, 4.78, P.white, .02, 'N')
                k.sweep([(a, 0), (d, 0)], [(0, 8.10), (.10, 8.10), (.24, 8.26), (.24, 8.44), (.02, 8.50), (.02, 9.02), (.08, 9.02), (.08, 9.14), (-.22, 9.14), (-.22, 8.6)], P.white, thr=24)
                pipe(b, a + .5, 0, PZ, 8.1); pipe(b, d - .5, 0, PZ, 8.1); ac(b, a + 5.0, -.02, 2.0); ac(b, a + 13.8, -.02, 2.0); vent(b, a + 9.6, 2.6)
            c.box(-42, -.0, 0, -8.6, .3, 9); c.box(8.6, 0, 0, 42, .3, 9)
        canopy(b); furniture(b); gates2(b); tracks(b)


def canopy(b):
    """站台雨棚：Y 形钢柱、中间白板两边玻璃。"""
    k, P, T, S, m, c, L = b.k, b.P, b.T, b.S, b.m, b.c, b.L
    Y0 = -66.6
    prof = lambda u: 4.98 + .062 * abs(u)            # 向两边微微翘起，u 是离中线的距离
    with k.part('站台雨棚'):
        for i, x in enumerate(range(-48, 49, 8)):
            with k.at(x, Y0, PZ):
                k.box(-.34, -.34, 0, .34, .34, .14, P.lgray, .03, 'B')
                k.loft([[(-a, -d, z), (a, -d, z), (a, d, z), (-a, d, z)] for a, d, z in ((.17, .22, .12), (.14, .17, 2.6), (.13, .22, 3.05))], P.white, True, 30)
                k.box(-.20, -.25, .9, .20, .25, 1.06, P.sky, .02); k.box(-.19, -.24, 1.06, .19, .24, 1.10, P.rose, .01)
            for s, r in ((-1, 6.0), (1, 5.2)):
                k.bar([(x, Y0, 4.44), (x, Y0 + s * 1.2, 4.78), (x, Y0 + s * r, prof(r) - .12)], .13, .20, P.white)
            c.box(x - .2, Y0 - .25, 0, x + .2, Y0 + .25, 5)
        for a in range(-50, 50, 4):                  # 小肋和屋面板
            x0, x1 = a, a + 4
            for s, r in ((-1, 6.0), (1, 5.2)):
                if (a + 50) % 8 != 2:
                    k.bar([(x0, Y0, prof(0) - .05), (x0, Y0 + s * r, prof(r) - .07)], .07, .10, P.white)
                q = [(x0, Y0, prof(0)), (x1, Y0, prof(0)), (x1, Y0 + s * 1.5, prof(1.5)), (x0, Y0 + s * 1.5, prof(1.5))]
                q = q if s > 0 else q[::-1]
                k.new(); k.emit(q, T.metal); k.emit([(x, y, z - .035) for x, y, z in q[::-1]], T.wood, [(p[0] / 4, abs(p[1] - Y0) / 1.5) for p in q[::-1]], (4., 1.5))
                q = [(x0, Y0 + s * 1.5, prof(1.5)), (x1, Y0 + s * 1.5, prof(1.5)), (x1, Y0 + s * r, prof(r)), (x0, Y0 + s * r, prof(r))]
                k.quad2(q if s > 0 else q[::-1], m.glass, .02)
        for s, r in ((-1, 6.0), (1, 5.2)):
            for u in (1.5, 3.7):
                k.box(-50, Y0 + s * u - .04, prof(u) - .14, 50, Y0 + s * u + .04, prof(u) + (.03 if u < 2 else -.035), P.white, 0, 'EW')
            y = Y0 + s * r
            for a in range(-50, 50, 20):
                k.box(a, y - .07, prof(r) - .16, a + 20, y + .07, prof(r) + .08, P.white, .02, 'EW'); k.box(a, y + s * .075 - .006, prof(r) - .07, a + 20, y + s * .075 + .006, prof(r) - .01, P.sky, 0, 'EW')
        for s in (-1, 1):
            k.box(s * 50 - .07, Y0 - 6.09, prof(6) - .2, s * 50 + .07, Y0 - 5.9, prof(6) + .11, P.white)
            k.bar([(s * 50, Y0 - 6, prof(6) - .02), (s * 50, Y0, prof(0) - .02), (s * 50, Y0 + 5.2, prof(5.2) - .02)], .10, .24, P.white)
        k.box(-50, Y0 - .09, prof(0) - .20, 50, Y0 + .09, prof(0) - .04, P.white, 0, 'TEW')
        for a in range(-46, 47, 8):                  # 灯带、喇叭
            for y in (Y0 - 1.5, Y0 + 1.5):
                k.box(a - 3.3, y - .07, 4.92, a + 3.3, y + .07, 5.0, P.white, 0, 'T'); k.box(a - 3.2, y - .05, 4.905, a + 3.2, y + .05, 4.92, m.lamp, 0, 'T')
            if a % 16 == 2:
                k.cyl_y(a + 2.2, Y0 - .30, 4.62, .11, .16, P.lgray, P.grille, 10, back=True); k.box(a + 2.16, Y0 - .2, 4.7, a + 2.24, Y0 - .1, 4.9, P.lgray)
            if (a + 46) % 16 == 0:
                L.lamp((a, Y0, 4.4), '#F2F6FF', 9, 'indoor')


def furniture(b):
    k, P, T, G, S, W, m, c, L, F = b.k, b.P, b.T, b.G, b.S, b.W, b.m, b.c, b.L, b.F
    Y0 = -66.6
    with k.part('站台设施'):
        for x in (-19.6, 20.4):                      # 吊挂电子屏（双面）
            for f in ('W', 'E'):
                with k.facing(f, x, Y0 - 2.3):
                    k.sign(-1.92, 3.96, 1.92, 4.44, -.16, S.led_maint, None, rnd=.95); k.sign(-1.92, 3.42, 1.92, 3.90, -.16, S.led_next, None, rnd=.95)
            k.box(x - .148, Y0 - 4.3, 3.34, x + .148, Y0 - .30, 4.52, P.ink, .03)
            for y in (Y0 - 3.9, Y0 - .8):
                k.box(x - .03, y - .03, 4.5, x + .03, y + .03, 5.05, P.white)
        with k.facing('N', -9.2, -69.2):             # 面向楼梯口的一块大屏
            k.sign(-3.2, 3.5, 3.2, 4.3, 0, S.led_maint, P.ink, .2, .02, .95, frame=.08)
            for x in (-2.6, 2.6):
                k.box(x - .03, .08, 4.3, x + .03, .14, 5.2, P.white)
        for x, f in ((-30.5, 0), (8.6, 0), (30.5, 0)):         # 站名牌
            with k.at(x, Y0 + 2.9, PZ):
                for t in (0, 180):
                    with k.at(yaw=t):
                        k.pane(-1.2, 1.12, 1.2, 2.02, -.062, S.board, .7)
                k.box(-1.26, -.058, 1.06, 1.26, .058, 2.08, P.white, .015)
                for s in (-1.05, 1.05):
                    k.box(s - .05, -.05, 0, s + .05, .05, 1.08, P.slate, .01, 'BT')
                c.box(-1.25, -.08, 0, 1.25, .08, 2)
        for i, x in enumerate((-43.4, -35.6, -12.4, 12.2, 36.4, 44.0)):   # 塑料椅
            with k.at(x, Y0 + .75, PZ, 180):
                seats(b, 4, *(('sky', 'white'), ('mint', 'white'), ('rose', 'white'))[i % 3])
                c.box(-1.05, -.25, 0, 1.05, .3, .42)
                if i in (2, 3): L.spot('platform_seat_%d' % (i - 1), 'sit', '站台座椅', (-.26, 0, .42), (0, -1))
                L.stand((.78, 0, .42), (0, -1), 'sit', ('student', 'elder', 'adult')[i % 3])
            if i % 2 == 0:
                with k.at(x, Y0 - .75, PZ):
                    seats(b, 4, *(('sky', 'white'), ('mint', 'white'), ('rose', 'white'))[i % 3])
                    c.box(-1.05, -.25, 0, 1.05, .3, .42); L.stand((-.26, 0, .42), (0, -1), 'sit', ('any', 'student', 'adult')[i % 3])
        for i, x in enumerate((-40, -32, -8, 8, 24, 40)):            # 柱上的海报
            for t in (0, 180):
                with k.at(x, Y0, PZ, t):
                    k.box(-.36, -.30, 1.25, .36, -.24, 2.2, P.white, .015); k.box(-.12, -.25, 1.5, .12, -.12, 1.95, P.silver, 0, 'NS'); k.pane(-.32, 1.29, .32, 2.16, -.304, S[('po_lost', 'po_sakura', 'po_coexist', 'po_read', 'po_soda', 'po_firework')[(i + (t > 0) * 2) % 6]], 0.)
        # 玻璃候车室
        x0, x1, y0, y1 = 14.6 + 10.4, 32.0, -65.0 + 1.0, -61.2
        with k.part('候车室'):
            k.box(x0 + .02, y0 + .02, PZ - .01, x1 - .02, y1 - .01, PZ + .02, P.lwood, 0, 'B'); xm = (x0 + x1) / 2
            for q in ((x0, y0, xm - .7, y0 + .09), (xm + .7, y0, x1, y0 + .09), (x0, y0 + .09, x0 + .09, y1), (x1 - .09, y0 + .09, x1, y1)): k.box(q[0], q[1], PZ - .01, q[2], q[3], PZ + .15, P.offwhite, .01, 'B')
            k.box(x0 - .25, y0 - .25, PZ + 2.55, x1 + .25, y1 + .1, PZ + 2.75, P.white, .04); k.box(x0 - .26, y0 - .262, PZ + 2.62, x1 + .26, y0 - .24, PZ + 2.68, P.green, 0, 'N')
            k.box(x0 + .5, y0 + .6, PZ + 2.52, x1 - .5, y0 + .8, PZ + 2.55, m.lamp, 0, 'T')
            with k.facing('S', (x0 + x1) / 2, y0):
                h = (x1 - x0) / 2
                curtain(b, -h, -.7, PZ + .14, PZ + 2.55, 0, spread(-h + .04, -.7, 1.4), [PZ + .17, PZ + 1.0, PZ + 2.5], .06, .08); curtain(b, .7, h, PZ + .14, PZ + 2.55, 0, spread(.7, h - .04, 1.4), [PZ + .17, PZ + 1.0, PZ + 2.5], .06, .08)
                k.box(-.7, 0, PZ + 2.2, .7, .08, PZ + 2.55, P.white, 0, 'EWT'); k.pane(-.62, PZ + 2.26, .62, PZ + 2.26 + .262, -.004, S.w_wait, .6)
            for f, x in (('W', x0), ('E', x1)):
                with k.facing(f, x, (y0 + y1) / 2):
                    h = (y1 - y0) / 2
                    curtain(b, -h, h, PZ + .14, PZ + 2.55, 0, spread(-h + .04, h - .04, 1.35), [PZ + .17, PZ + 1.0, PZ + 2.5], .06, .08)
            with k.facing('S', (x0 + x1) / 2, y1 - .5, PZ + .02):
                seats(b, 8, 'amber', 'white'); c.box(-2.1, -.25, 0, 2.1, .5, .42)
                L.spot('waiting_room', 'sit', '候车室', (.26, 0, .42), (0, -1)); L.stand((-1.8, 0, .42), (0, -1), 'sit', 'elder')
            q = ((x0, y0, x0 + .1, y1), (x1 - .1, y0, x1, y1), (x0, y0, (x0 + x1) / 2 - .7, y0 + .1), ((x0 + x1) / 2 + .7, y0, x1, y0 + .1))
            for a in q:
                c.box(a[0], a[1], 0, a[2], a[3], 4)
            L.lamp(((x0 + x1) / 2, y0 + 1.4, PZ + 2.2), '#FFE9C4', 5, 'indoor')
        L.prop('vending_a', (-26.4, -61.0, PZ), 'S'); L.prop('vending_b', (-25.1, -61.0, PZ), 'S'); L.prop('bins', (-27.9, -61.0, PZ), 'S'); L.prop('fountain_drink', (-11.4, -61.0, PZ), 'S'); L.prop('bins', (12.4, -61.0, PZ), 'S')
        for x in (-46, -38.6, 38.6, 46): L.prop('planter', (x, -60.9, PZ), 'S')
        # 站长的小盆栽和发车铃
        with k.at(-5.2, -71.0, PZ):
            k.cyl(0, 0, 0, 1.05, .05, P.slate, 8); k.box(-.16, -.12, 1.05, .16, .12, 1.45, P.green, .03); k.cyl_y(0, -.13, 1.26, .07, .03, P.red, P.red, 10); c.box(-.16, -.12, 0, .16, .12, 1.5)
        L.d['doors'].append(dict(id='train_inside', name='镜原环线 电车', pos=[2.5, PZ, -73.2], yaw=0, width=2.0))
        L.spot('train_stop', 'look', '列车停靠点', (0, -71.6, PZ), 'S'); L.spot('platform_photo', 'photo', '站台尽头的海', (-52, -70.6, PZ), (-.6, -1)); L.spot('platform_led', 'look', '电子屏「维护时刻」', (-8.4, -66.9 + 1.0, PZ), 'S')
        L.spot('vending_platform', 'shop', '站台自动贩卖机', (-25.8, -62.3, PZ), 'N'); L.spot('cat_platform', 'cat', '站长猫', (13.6, -61.6, PZ), 'S')
        for p, d, q, w in (((3.4, -71.2, PZ), 'S', 'queue', 'student'), ((3.6, -70.3, PZ), 'S', 'queue', 'adult'), ((-7.4, -71.3, PZ), 'S', 'phone', 'student'), ((17.6, -71.2, PZ), 'S', 'queue', 'adult'), ((-22.2, -71.2, PZ), 'S', 'stand', 'student'), ((-23.2, -71.0, PZ), 'E', 'chat', 'student'),
                           ((40.2, -70.8, PZ), 'S', 'phone', 'adult'), ((-3.0, -70.0, PZ), 'N', 'work', 'staff')):
            L.stand(p, d, q, w)
        b.extra = dict(train_stops=[dict(pos=[0., .3, -75.], yaw=90), dict(pos=[0., .3, -79.], yaw=270)])
        L.d['areas'] += [dict(name='镜原站大厅', center=[0, -52.5], size=[44, 15]), dict(name='镜原站站台', center=[0, -66.7], size=[120, 13.4])]


def gates2(b):
    """站台安全门：5 米一组，左扇、右扇各并成一个活动件，列车进站时一起开。"""
    k, P, S, m, c, L = b.k, b.P, b.S, b.m, b.c, b.L
    with k.part('安全门'), k.facing('N', 0, -73.0, PZ):
        doors = [2.5 + 5 * i for i in range(-11, 11)]
        for i, x in enumerate(doors):
            a, d = x + 1.02, x + 3.98
            k.box(a, -.06, 0, a + .16, .10, 1.32, P.white, .02, 'B'); k.box(d - .16, -.06, 0, d, .10, 1.32, P.white, .02, 'B')
            k.box(a + .15, -.02, 0, d - .15, .06, .42, P.white, 0, 'BEW'); k.box(a + .15, -.03, 1.24, d - .15, .07, 1.32, P.white, .015, 'EW')
            k.box(a + .15, -.028, .30, d - .15, -.018, .36, P.sky, 0, 'NEW'); k.glass(a + .15, .42, d - .15, 1.25, .01, m.glass)
            k.box((a + d) / 2 - .03, -.015, .42, (a + d) / 2 + .03, .05, 1.25, P.white, 0, 'TB')
            k.pane(a + .03, .86, a + .13, 1.14, -.065, S.g_mint if i % 3 else S.g_red, .9)
            if i % 2 == 0:
                k.pane((a + d) / 2 - 1.1, .06, (a + d) / 2 - .4, .24, -.025, S.g_warm, .3)
        # 边上两小段
        for a, d in ((-53.52 - 6.4, -53.52), (56.48, 59.9)):
            k.box(a, -.03, 0, d, .06, 1.3, P.white, .02, 'B'); k.box(a, -.036, .3, d, -.028, .36, P.sky, 0, 'NEW')
        for s, nm in ((-1, 'L'), (1, 'R')):
            with k.mover('A_PSD_' + nm, (0, 0, 0)):
                for x in doors:
                    a, d = (x - 1.02, x - .01) if s < 0 else (x + .01, x + 1.02)
                    k.box(a, .10, .03, d, .15, .40, P.offwhite, 0, ''); k.box(a, .10, 1.18, d, .15, 1.25, P.offwhite, 0, ''); k.box(x + s * .03 - .02, .095, .40, x + s * .03 + .02, .155, 1.18, P.navy, 0, 'TB'); k.box(x + s * .98 - .02, .10, .40, x + s * .98 + .02, .15, 1.18, P.offwhite, 0, 'TB')
                    k.glass(a + .03, .40, d - .03, 1.18, .118, m.glass, .012); k.pane(a + .30, .10, d - .30, .30, .094, P.hazard, 0.)
            L.mover('A_PSD_' + nm, 'slide', (s, 0, 0), .98, 1.4, 'switch')
        c.box(-60, -.05, -.2, 60, .16, 2.6)          # 永久的看不见的墙，开门时也掉不下去


def tracks(b):
    k, P, T, G, S, m, c, L, F = b.k, b.P, b.T, b.G, b.S, b.m, b.c, b.L, b.F
    XS = [-73, -60.5, -48.5, -36.4, -24.3, -12, 0, 12, 24.3, 36.4, 48.5, 60.5, 73]
    with k.part('铁轨'):
        rows = [(-73.4, .0), (-73.8, .06), (-76.5, .10), (-77.0, .02), (-77.5, .10), (-80.5, .10), (-81.7, -.12), (-82.0, -.14)]
        for x0, x1 in zip(XS, XS[1:]):
            k.new()
            for (y0, z0), (y1, z1) in zip(rows, rows[1:]):
                q = [(x0, y1, z1), (x1, y1, z1), (x1, y0, z0), (x0, y0, z0)]
                k.emit(q, m.gravel, [(p[0], p[1]) for p in q], (1, 1))
            for cy in (-75., -79.):
                for s in (-1, 1):
                    y = cy + s * .717
                    k.loft([[(x0, y + u, z), (x1, y + u, z)] for u, z in ((-.07, .10), (-.07, .125), (-.012, .15), (-.012, .245), (-.036, .255), (-.036, .30), (.036, .30), (.036, .255), (.012, .245), (.012, .15), (.07, .125), (.07, .10))],
                           [P.rust, P.rust, P.rust, P.rust, P.rail, P.chrome, P.rail, P.rust, P.rust, P.rust, P.rust], False, 20)
            # 电缆槽、草坡
            k.box(x0, -82.5, -.16, x1, -82.0, .0, P.concrete, .0, 'BEW'); k.box(x0, -82.46, .0, x1, -82.04, .05, P.lgray, 0, 'BEW')
            q = [(x0, -85, .02), (x1, -85, .02), (x1, -82.5, -.08), (x0, -82.5, -.08)]
            k.new(); k.emit(q, m.lawn, [(p[0], p[1]) for p in q], (1, 1))
        for cy in (-75., -79.):
            n = 224
            for i in range(n):
                x = -73 + (i + .5) * 146 / n
                k.box(x - .12, cy - 1.22, .02, x + .12, cy + 1.22, .135, P.offwhite if i % 17 == 3 else P.concrete, 0, 'B')
                if i % 2 == 0:
                    for s in (-1, 1):
                        k.box(x - .09, cy + s * .717 - .14, .135, x + .09, cy + s * .717 + .14, .155, P.slate, 0, 'B')
        # 站台外两端的绿地
        for s in (-1, 1):
            a, d = sorted((s * 60, s * 73))
            k.new(); q = [(a, -73.4, .0), (d, -73.4, .0), (d, -60, Z), (a, -60, Z)]
            k.emit(q, m.lawn, [(p[0], p[1]) for p in q], (1, 1))
            for i in range(5):
                shrub(b, s * 66 + (i - 2) * 2.2, -62.4 - (i % 2) * 1.6, .06, .8, 1.0, 'bush2' if i % 2 else 'bush', 4, i)
            c.box(a, -73.4, -.2, d, -60, .1)
            with k.facing('N', s * 66.5, -60.1, Z):  # 挡住去铁路的口子
                for x in spread(-6.4, 6.4, 1.6):
                    k.box(x - .04, -.04, 0, x + .04, .04, 1.5, P.white, 0, 'B')
                for z in (.2, .55, .9, 1.25, 1.44):
                    k.box(-6.4, -.02, z - .02, 6.4, .02, z + .02, P.white, 0, 'EW')
                k.box(-.8, -.06, .62, .8, -.03, 1.12, P.yellow, .01); k.text('禁止进入', .28, .01, P.red, P.red, 0, .73, -.06, gap=.04)
                c.box(-6.5, -.1, 0, 6.5, .1, 3)
        # 接触网
        PY = -82.35
        for i, x in enumerate(range(-66, 67, 22)):
            with k.at(x, PY):
                k.box(-.45, -.45, -.1, .45, .45, .28, P.concrete, .04, 'B')
                for s in (-1, 1):
                    k.box(-.16, s * .15 - .025, .28, .16, s * .15 + .025, 8.3, P.gray, 0, 'B')
                for j in range(12):
                    z = .5 + j * .64; s = 1 if j % 2 else -1
                    k.bar([(0, -.13 * s, z), (0, .13 * s, z + .62)], .10, .035, P.mgray, caps=False)
                k.bar([(0, 0, 7.55), (0, 8.7, 7.55)], .09, .11, P.gray); k.bar([(0, 0, 8.15), (0, 8.7, 7.62)], .06, .07, P.gray)
                for j in range(5):
                    y = .7 + j * 1.35; k.bar([(0, y, 7.55), (0, y + .65, 8.15 - (y + .65) * .061)], .04, .04, P.mgray, caps=False); k.bar([(0, y + 1.35, 7.55), (0, y + .65, 8.15 - (y + .65) * .061)], .04, .04, P.mgray, caps=False)
                for ty in (-75., -79.):
                    u = ty - PY; w = .22 * (1 if i % 2 else -1)
                    k.tube([(0, u - 1.5, 7.5), (0, u - 1.5, 6.9)], .035, P.gray, 5); k.lathe([(.05, 6.5), (.10, 6.55), (.05, 6.6), (.10, 6.65), (.05, 6.7), (.10, 6.75), (.05, 6.8), (.05, 6.9)], 0, u - 1.5, P.brown, 8)
                    k.tube([(0, u - 1.5, 6.5), (0, u + w, 6.48)], .024, P.gray, 5); k.tube([(0, u - 1.5, 6.5), (0, u - 1.3, 5.62), (0, u + w, 5.42)], .022, P.gray, 5)
                k.cyl_y(0, -.205, 5.2, .22, .04, P.yellow, P.yellow, 4, back=True)
                if i in (1, 5):
                    k.box(-.30, .2, 2.0, .30, .55, 3.0, P.lgray, .02)
        for ty in (-75., -79.):                      # 承力索下垂、吊弦
            xs = [-73 + j * 146 / 80 for j in range(81)]
            for j, (u, v) in enumerate(zip(xs[::4], xs[4::4])):
                def sag(x):
                    q = ((x + 66) / 22) % 1.
                    return 6.48 - 2.2 * q * (1 - q)
                def zig(x):
                    q = (x + 66) / 22; f = math.floor(q); a = -.22 if f % 2 == 0 else .22
                    return ty + a * (1 - 2 * (q - f))
                p = [u + (v - u) * t / 4 for t in range(5)]
                k.tube([(x, zig(x), sag(x)) for x in p], .014, P.slate, 3, caps=False); k.tube([(u, zig(u), 5.40), (v, zig(v), 5.40)], .013, P.slate, 3, caps=False)
                for x in p[:4:2]:
                    k.tube([(x, zig(x), 5.40), (x, zig(x), sag(x))], .007, P.slate, 3, caps=False)
        # 信号机、公里标
        with k.at(41.5, -81.2, 0):
            k.cyl(0, 0, -.1, 3.4, .06, P.gray, 8); k.box(-.24, -.12, 3.0, .24, .12, 4.3, P.ink, .05)
            for f in (90, -90):
                with k.at(yaw=f):
                    for z, q in ((4.05, 'red'), (3.65, 'amber'), (3.25, 'green')):
                        k.cyl_y(0, -.27, z, .10, .03, P.ink, P[q] if q != 'green' else S.g_mint, 12, rnd=.9)
        for x in (-60, -20, 20, 60):
            with k.at(x, -81.75, -.1):
                k.box(-.11, -.06, 0, .11, .06, .62, P.white, .02, 'B'); k.box(-.115, -.065, .42, .115, .065, .50, P.green, 0, 'TB')
        # 对侧围栏 + 广告牌 + 花带
        with k.facing('N', 0, -84.6, 0):
            for x0, x1 in zip(XS, XS[1:]):
                k.box(x0, -.10, -.05, x1, .10, .55, T.bluep, 0, 'BEW', top=P.offwhite)
                n = 5
                for i in range(n):
                    x = x0 + (i + .5) * (x1 - x0) / n
                    k.box(x - .05, -.05, .55, x + .05, .05, 1.95, P.white, 0, 'B'); 
                for z in (.72, .98, 1.24, 1.50, 1.76, 1.92):
                    k.box(x0, -.025, z - .02, x1, .025, z + .02, P.white if z < 1.9 else P.sky, 0, 'EW')
            for i, x in enumerate((-49, -27, -8.2, 8.8, 28, 50)):
                q = S['bb%d' % (i % 3)]
                k.sign(-2.9 + x, 1.05, 2.9 + x, 1.05 + 2.32, -.22, q, P.white, .14, .02, .3, frame=.08)
                for s in (-2.2, 2.2):
                    k.box(x + s - .06, -.09, 0, x + s + .06, .03, 1.1, P.slate, 0, 'B'); k.tube([(x + s * .7, -.15, 3.44), (x + s * .7, -.55, 3.62), (x + s * .7, -.62, 3.54)], .018, P.slate, 5)
                    k.box(x + s * .7 - .16, -.70, 3.46, x + s * .7 + .16, -.55, 3.54, P.slate, .01); k.box(x + s * .7 - .14, -.69, 3.45, x + s * .7 + .14, -.56, 3.46, m.lamp, 0, 'T')
            c.box(-73, -.15, -.2, 73, .15, 4)
        rng = random.Random(4)
        x = -72.4
        while x < 72.6:                              # 围栏脚下的油菜花和灌木
            n = rng.choice(('f_yellow', 'f_yellow', 'f_white', 'grass', 'bush'))
            y, q = -83.6 + rng.uniform(-.5, .5), rng.uniform(.7, 1.0)
            for a in (rng.uniform(0, 40), rng.uniform(80, 120)):
                k.card(x, y, -.06, q * 1.2, q * (.8 if n != 'grass' else .55), a, F[n], ao=(.75, 1.))
            x += rng.uniform(.5, 1.15)
        c.box(-73, -85, -1, 73, -73.4, .0)
        for s in (-1, 1):
            c.box(s * 73, -85, 0, s * 73.2, -60, 4)


def build(b):
    shell(b); interior(b); wings(b); platform(b)
