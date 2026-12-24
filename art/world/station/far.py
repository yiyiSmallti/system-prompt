# -*- coding: utf-8 -*-
"""远看用的简模：体块手搭，窗和招牌直接从精模里挑大片的，贴到体块表面。一个对象 V_far，不超过 6000 三角面。"""
import math

import numpy as np

from kit import TAU, Ground, Kit, Raw, arc, circle, offset, rect, resample, rrect
from mats import MATS
from plaza import DINER, LAWN1, LAWN2, RING, STORE, Z, Ctx, lane_paths, lane_z
import hall

PICK = {'M_Window': .8, 'M_Sign': .45, 'M_Shop': .45, 'M_Print': .55, 'M_PrintB': .8}         # 单个三角形至少这么大才留


def massing(b, foot):
    k, P, T, S, W, F, G, m = b.k, b.P, b.T, b.S, b.W, b.F, b.G, b.m

    def B(x0, y0, z0, x1, y1, z1, sp, top=None, skip='B'):
        k.box(x0, y0, z0, x1, y1, z1, sp, 0, skip, top=top)

    def pole(x, y, z0, z1, r, sp): k.tube([(x, y, z0), (x, y, z1)], r, sp, 4, caps=False)

    def band(poly, z0, z1, d, sp):
        """一圈线脚：外立面、上沿、下沿。"""
        k.sweep(poly, [(0, z0), (d, z0), (d, z1), (0, z1)], sp, True)
    # ---- 地面
    k.tag = '地面'
    g = Ground()
    few = lambda q, n: q[::n]
    g.add(rect(-73, -60, 73, 73), m.paving)
    outer, inner = lane_paths(2)
    g.add(outer + inner, m.asphalt, lane_z)
    for q, h in ((few(LAWN1, 7), .1), (few(LAWN2, 7), .1), ([(20.5, 73)] + inner[::-1][1:-1] + [(33.5, 73)], .06), (rrect(49.5, 44.5, 71.6, 71.4, 3.5, 2), .05), (rrect(-72, 57, -46, 72, 2.5, 1), .05)):
        g.add(q, m.lawn, Z + h, skirt=P.leaf)
    g.add(rect(-62.6, 56, -55.4, 73), m.paving); g.add([(47, 56), (62, 57), (63.4, 73), (60.2, 73), (58.6, 60), (47, 60)], m.paving)
    g.build(k, P.curb)
    # ---- 花坛和绿篱
    k.tag = '花坛和绿篱'
    for i, q in enumerate(foot):
        n = max(1, len(q) // 6)
        k.prism(few(q, n), Z, .52, P.offwhite, P[('rose', 'white', 'lemon', 'pink')[i % 4]])
    for x0, y0, x1, y1, h in ((-43.6, 71.3, -30.4, 72.6, 1.), (-28.6, 71.3, -12.4, 72.6, 1.), (49.6, 71.6, 59.6, 72.5, .9), (64, 71.6, 72.4, 72.5, .9), (21.2, 34.6, 32.8, 35.6, .85), (21.2, 66.4, 32.8, 67.4, .85),
                              (-72.6, 6, -71.6, 11, 1.), (-72.6, -59, -71.6, -41, 1.), (50.6, -56.8, 71.6, -45.5, .45)):
        B(x0, y0, Z, x1, y1, Z + h, P.leaf)
    # ---- 镜原之镜
    k.tag = '镜原之镜'
    cx, cy = RING
    k.lathe([(7, Z), (7, .55), (6.5, .55), (6.5, .42), (2.3, .42), (2.3, .62), (1.8, .8), (1.8, .98), (0, .98)], cx, cy, [P.stone, P.offwhite, P.offwhite, P.aqua, P.offwhite, P.offwhite, P.offwhite, P.offwhite], 14, 30)
    z0, R, rings = 3.82, 3., []
    for i in range(21):
        a = TAU * i / 20 - math.pi / 2
        f = (1 - math.sin(a)) / 2
        t, d = .62 + .5 * f, .74 + .56 * f
        r, ca, sa = R - t / 2, math.cos(a), math.sin(a)
        rings.append([(cx + ca * (r + math.cos(q) * t / 2), cy + math.sin(q) * d / 2, z0 + sa * (r + math.cos(q) * t / 2)) for q in (TAU * j / 6 for j in range(6))])
    k.loft(rings, Raw('M_Mirror'), True, 60, uvfn=lambda p, n: (.5 + .30 * n[0] + (p[0] - cx) * .03, .47 + .49 * math.sin(min(max(n[2] * 1.2 + (p[2] - z0) * .05, -1.), 1.) * math.pi / 2)))
    # ---- 站房：主拱、门拱、两端山墙
    k.tag = '站房'
    with k.facing('N', 0, hall.HY, 0):
        t = [hall.D2 * i / 8 for i in range(9)]
        cr = [(v, hall.zm(v)) for v in t]
        X = hall.W2 - .1
        k.loft([[(X, y, z) for y, z in cr], [(-X, y, z) for y, z in cr]], m.glass, False, 60)
        for x in (-22, -16.5, -11, -5.5, 0, 5.5, 11, 16.5, 21.7):
            k.loft([[(x + .3, y, z + .06) for y, z in cr], [(x, y, z + .06) for y, z in cr]], P.white, False, 60)
        for s in (-1, 1):
            for e in (0, 1):
                q = [(s * (22 - .25 * e), y, z) for y, z in [(0, Z)] + cr + [(hall.D2, Z)]]
                k.new(); k.emit(q[::-1] if (s > 0) == (e == 0) else q, P.offwhite)
        for y, n in ((-.02, 9), (hall.D2 - .12, 9)):  # 前后玻璃幕墙和白色立梃
            k.new(); k.emit([(-22, y, .4), (22, y, .4), (22, y, hall.zm(0.)), (-22, y, hall.zm(0.))], m.glass)
            for i in range(n): B(-21.6 + i * 5.35, y - .16, Z, -21.2 + i * 5.35, y, hall.zm(0.), P.white, skip='BT')
            for z in (.2, 5.2, 9.6): B(-22, y - .12, z, 22, y, z + .3, P.white, skip='BEW')
        q = [(-7., Z)] + [(7. * math.cos(a), 8.4 + 7. * math.sin(a)) for a in (math.pi * (1 - i / 10) for i in range(11))] + [(7., Z)]
        k.loft([[((x * r), y, 8.4 + (z - 8.4) * r if z > 8.4 else z) for r, y in ((1.03, -2.9), (.90, -2.9), (.90, .3), (1.03, .3))] for x, z in q], P.white, True, 30)
        c = 11.05
        k.new(); k.emit([(2.05 * math.cos(TAU * i / 14), -3.0, c + 2.05 * math.sin(TAU * i / 14)) for i in range(14)], P.gold)
        k.emit([(1.82 * math.cos(TAU * i / 14), -3.05, c + 1.82 * math.sin(TAU * i / 14)) for i in range(14)], S.clock, [(1.82 + 1.82 * math.cos(TAU * i / 14), 1.82 + 1.82 * math.sin(TAU * i / 14)) for i in range(14)], (3.64, 3.64), nrm=(0., -1., 0.), rnd=.9)
        for a, L, w in ((302, 1.08, .15), (48, 1.56, .10)):
            u, v = math.sin(math.radians(a)), math.cos(math.radians(a))
            k.emit([(-v * w / 2, -3.09, c + u * w / 2), (v * w / 2, -3.09, c - u * w / 2), (u * L, -3.09, c + v * L)], P.navy, nrm=(0., -1., 0.))
        B(-6.2, -6.1, 3.2, 6.2, -2.9, 3.5, P.white, skip=''); B(-6.35, -2.95, 6.55, 6.35, -2.7, 8.65, P.navy, skip='EW'); k.pane(-6.2, 6.62, 6.2, 8.58, -2.97, S.far_name, .9)
    # ---- 东西翼、站台
    k.tag = '东西翼、站台'
    for s in (-1, 1):
        a, d = min(s * 22, s * 41.2), max(s * 22, s * 41.2)
        B(a, -60, Z, d, -46, 4.62, T.panel, skip='BT'); B(a, -60, 4.62, d, -46, 9.1, P.cream if s > 0 else P.pale, P.mgray)
        q = rect(a, -60, d, -46)
        band(q, 4.45, 4.75, .12, P.white); band(q, 8.1, 8.5, .24, P.white)
        with k.facing('N', s * 31.6, -46, 0):
            for i in range(4): k.pane(-8.2 + i * 4.2, .8, -4.4 + i * 4.2, 3.2, -.03, W[('s1', 's2', 's3', 's1')[i]], .3 + i * .15)
            for i in range(5): k.pane(-8.0 + i * 3.3, 5.3, -5.6 + i * 3.3, 7.4, -.03, W[('n1', 'n2')[i % 2]], .1 + i * .2)
            if s > 0:
                k.new(); k.emit([(-8.4, -1.1, 2.98), (8.4, -1.1, 2.98), (8.4, 0, 3.42), (-8.4, 0, 3.42)], P.peach); k.emit([(8.4, -1.1, 2.96), (-8.4, -1.1, 2.96), (-8.4, 0, 3.40), (8.4, 0, 3.40)], P.peach)
    B(-60, -73.4, -.05, 60, -60, 1.4, P.concrete, skip='BT'); k.new(); k.emit([(x, y, 1.4) for x, y in rect(-60, -73.4, 60, -60)], m.paving); k.emit([(x, y, 1.42) for x, y in rect(-60, -72.6, 60, -72.2)], P.yellow)
    for a, d in ((-41.2, -8.7), (8.7, 41.2)): B(a, -60.1, 1.4, d, -59.9, 9.1, T.panel, skip='NBT')
    B(-59.9, -73.2, 1.4, 59.9, -73.1, 2.6, P.offwhite)
    for y0, z0, y1, z1, sp in ((-72.7, 5.4, -68.2, 5.1, m.glass), (-68.2, 5.1, -65.0, 5.1, T.metal), (-65.0, 5.1, -61.35, 5.32, m.glass)):
        k.new(); k.emit([(-50, y0, z0), (50, y0, z0), (50, y1, z1), (-50, y1, z1)], sp); k.emit([(-50, y1, z1 - .05), (50, y1, z1 - .05), (50, y0, z0 - .05), (-50, y0, z0 - .05)], T.wood if sp is not m.glass else sp)
    for y, z in ((-72.75, 5.2), (-61.35, 5.12)): B(-50, y, z, 50, y + .1, z + .28, P.white, skip='')
    for x in range(-48, 49, 8):
        B(x - .2, -66.85, 1.4, x + .2, -66.35, 5.0, P.white, skip='BT')
    # ---- 铁轨
    k.tag = '铁轨'
    k.new(); k.emit([(x, y, .08) for x, y in rect(-73, -82.4, 73, -73.4)], P.mgray); k.emit([(x, y, 0.) for x, y in rect(-73, -85, 73, -82.4)], m.lawn)
    for s in (-1, 1): x0, x1 = (-73, -60) if s < 0 else (60, 73); k.new(); k.emit([(x, y, .1) for x, y in rect(x0, -73.4, x1, -60)], m.lawn)
    for y in (-75, -79):
        for e in (-.72, .72): B(-73, y + e - .04, .08, 73, y + e + .04, .3, P.rail)
    for z in (.55, 1.2, 1.85): B(-73, -84.6, z, 73, -84.5, z + .1, P.white, skip='')
    for x in range(-66, 67, 22):
        pole(x, -82.35, 0, 8.3, .22, P.gray)
        for z in (7.55, 8.05): k.tube([(x, -82.35, z), (x, -73.6, 7.6)], .08, P.gray, 3, caps=False)
    for y in (-75, -79):
        for z in (5.42, 6.5): B(-73, y - .02, z, 73, y + .02, z + .04, P.slate, skip='EW')
    # ---- 潜川百货
    k.tag = '潜川百货'
    q = arc(52, 35, 5, 90, 180, 4) + arc(52, -23, 5, 180, 270, 4) + [(72, -28), (72, 40)]
    k.prism(q, Z, .9, P.plinth, None); k.prism(q, .9, 5.8, T.stone, None); k.prism(q, 5.8, 22.4, P.cream, None)
    band(q, 5.55, 6.1, .45, P.offwhite); band(q, 22.0, 23.0, .7, P.offwhite)
    p = offset(q, -.5, True)
    k.prism(p, 23.0, 27.9, P.offwhite, P.mgray); band(p, 27.05, 28.3, .5, P.white)
    for i in range(8): y = 34 - 8 * i; B(46.45, y - .62, 5.98, 47, y + .62, 22., P.ivory, skip='BTE')
    for y, sp in ((35, P.navy), (-23, P.teal)):
        k.lathe([(4.9, 23.0), (4.1, 23.5), (4.1, 27.5), (4.6, 27.7), (4.4, 28.2), (3.7, 30.0), (2.5, 31.5), (1.1, 32.4), (.3, 33.), (0, 35.6)], 52, y, [P.white, P.offwhite, P.white, P.white, sp, sp, sp, P.gold, P.gold], 8, 40)
    B(44.2, 1.7, 5.1, 47, 10.4, 5.6, P.gold, P.white, skip=''); B(60.5, -18, 27.9, 69.5, -8, 31.5, P.ivory, P.white)
    for i in range(3): B(65.4, -6.2 + i * 3.7, 28.3, 68.6, -3.1 + i * 3.7, 30.7, P.lgray)
    with k.facing('W', *STORE):
        for a, d, sp in ((-28, -4, P.sky), (4, 28, P.rose)):
            k.new(); k.emit([(a, -1.3, 4.5), (d, -1.3, 4.5), (d, 0, 5.2), (a, 0, 5.2)], sp); k.emit([(d, -1.3, 4.48), (a, -1.3, 4.48), (a, 0, 5.18), (d, 0, 5.18)], sp)
        k.sign(-7.2, 28.5, 7.2, 30.9, 1.4, S.store, P.gold, .3, .0, .9)
    w = b.wheel
    for i in range(12):
        a = TAU * i / 12
        k.lathe([(0, -.62), (.6, 0), (0, .62)], w[0], w[1] + w[3] * math.cos(a), P[('coral', 'lemon', 'mint', 'sky', 'rose', 'white')[i % 6]], 4, 60, z=w[2] + w[3] * math.sin(a))
        if i % 2 == 0: k.tube([(w[0], w[1], w[2]), (w[0], w[1] + w[3] * math.cos(a), w[2] + w[3] * math.sin(a))], .07, P.white, 3, caps=False)
    k.tube([(w[0], w[1] + w[3] * math.cos(TAU * i / 20), w[2] + w[3] * math.sin(TAU * i / 20)) for i in range(20)], .14, P.white, 3, True)
    for s in (-1, 1): k.tube([(w[0], w[1] + s * 2.4, 27.9), (w[0], w[1], w[2])], .14, P.white, 3, caps=False)
    mx, my = STORE[0] + 13.4, STORE[1] + 2.6           # 旋转木马
    k.lathe([(3., 27.9), (3., 28.25), (.5, 28.25), (.5, 30.4), (3.2, 30.5), (3.2, 30.9), (0, 32.6)], mx, my, [P.rose, P.white, P.gold, P.white, P.white, P.rose], 10, 40)
    # ---- 办公楼
    k.tag = '办公楼'
    q = rect(-71, 12, -46, 54)
    k.prism(q, Z, 12.6, T.panel, None)
    for z in (5.5, 8.85): band(q, z, z + .25, .1, P.white)
    band(q, 12.3, 12.7, .12, P.white)
    B(-70.8, 12.2, 11.9, -46.2, 53.8, 12.44, P.white, P.sand, 'BNSEW'); B(-52, 18, 12.4, -47.5, 40, 12.6, P.wood)
    for x0, y0, x1, y1 in ((-46.9, 13, -46.1, 53), (-70, 12.4, -53, 13.4), (-70, 52.6, -53, 53.6), (-51.6, 44, -47.6, 52)): B(x0, y0, 12.4, x1, y1, 13.1, P.leaf)
    q = rect(-70, 17, -52.5, 47)
    k.prism(q, 12.4, 30.9, P.offwhite, P.lgray); band(q, 30.4, 31.4, .12, P.white)
    B(-52.8, 41, 12.4, -51.55, 47, 32.95, P.green, P.white)
    B(-66, 36, 30.9, -58, 44, 34, P.offwhite, P.lgray)
    for y in (24, 28.4): k.lathe([(1.5, 31.4), (1.5, 33.8), (0, 34.3)], -61, y, P.sky, 8, 40)
    # ---- 太阳蛋
    k.tag = '太阳蛋'
    k.prism(DINER, Z, 1.0, T.brick, None); k.prism(DINER, 1.0, 4.2, P.cream, None)
    k.sweep(DINER, [(0, 4.0), (.5, 4.2), (-.12, 5.18), (-1.3, 6.15), (-1.3, 5.95)], [P.white, T.roof, T.roof, P.white], True)
    k.new(); k.emit([(x, y, 5.95) for x, y in offset(DINER, -1.3, True)], P.mgray)
    with k.at(-50, -15, 0, 135):
        for s in (-1, 1): B(s * 1.75 - .2, -2.3, Z, s * 1.75 + .2, -1.9, 3.1, P.cream, skip='BT')
        k.new()
        for q in ([(-2.2, -2.6, 3.0), (2.2, -2.6, 3.0), (0, -2.6, 4.8)], [(2.2, -2.6, 3.), (2.2, 1.5, 3.), (0, 1.5, 4.8), (0, -2.6, 4.8)], [(-2.2, 1.5, 3.), (-2.2, -2.6, 3.), (0, -2.6, 4.8), (0, 1.5, 4.8)]): k.emit(q, P.brick if len(q) == 4 else P.white)
    pole(-46.2, -10.2, Z, 5.3, .12, P.white); B(-46.8, -10.8, Z, -45.6, -9.6, .55, P.brick)
    with k.at(-46.2, -10.2, 6.0, 60): k.lathe_y(0, 0, .5, [(1.35, -.12), (1.35, .12), (0, .2)], P.white, 9, 40); k.lathe_y(0, 0, .5, [(.6, -.34), (0, -.4)], P.amber, 8, 40); k.lathe_y(0, -.12, .5, [(1.35, 0), (0, -.06)], P.white, 9, 40)
    # ---- 广场上的棚子、旗杆、电车
    k.tag = '广场上的棚子、旗杆、电车'
    for path, w0, w1, h in (([(36, 21.4)] + arc(19, 32, 10.6, 270, 180, 3) + [(8.4, 65)], 1.9, -1.35, 2.78), ([(44.9, 45), (44.9, 59)], -1.5, 1.2, 2.7)):
        q = path
        for d0, d1, u0, u1 in ((max(w0, w1), .1, h + .3, h), (-.1, min(w0, w1), h, h + .3)):
            k.sweep(q, [(d0, u0), (d1, u1)][::1], m.glass); k.sweep(q, [(d1, u1 - .04), (d0, u0 - .04)], m.glass)
        k.sweep(q, [(.14, h - .2), (.14, h), (-.14, h), (-.14, h - .2), (.14, h - .2)], P.white)
        for d in (max(w0, w1), min(w0, w1)): k.sweep(q, [(d + .03, h + .24), (d + .03, h + .36), (d - .03, h + .36), (d - .03, h + .24), (d + .03, h + .24)], P.white)
    for x, y in ((35, 21.4), (25.8, 21.4), (11.5, 24.5), (8.4, 32), (8.4, 42.4), (8.4, 52.8), (8.4, 63.4), (44.9, 46), (44.9, 58)): pole(x, y, Z, 2.7, .11, P.white)
    for x, y in [(s * 5.75, y) for y in (24.6, 40.6, 54.6, 68.6) for s in (-1, 1)] + [(x, s * 5.75) for x in (-63.5, -49.5, -32.5) for s in (-1, 1)]: k.tube([(x, y, Z), (x, y, 4.95)], .06, P.white, 3, caps=False)
    for x, sp in ((-38.2, P.sky), (-33.4, P.rose), (-28.6, P.mint)):
        with k.at(x, -11.4, Z):
            B(-1.25, .15, 0, 1.25, .95, .8, P.cream); k.new()
            for s in (-1, 1):
                q = [(-1.46 * s, -1.2 * s, 2.3), (1.46 * s, -1.2 * s, 2.3), (1.46 * s, 0, 2.98), (-1.46 * s, 0, 2.98)]
                k.emit(q, sp); k.emit([(x_, y_, z_ - .02) for x_, y_, z_ in q[::-1]], sp)
    B(-69.6, -50.3, .9, -46.6, -47.7, 2.2, P.rose, skip='T'); B(-69.6, -50.3, 2.2, -46.6, -47.7, 3.3, P.cream, skip='BT'); B(-69.8, -50.45, 3.3, -46.4, -47.55, 3.9, P.lgray)
    B(-21.95, -21.7, .5, -21.05, -19.3, 1.05, P.mint); k.new(); k.emit([(-22.0, -21.85, 2.5), (-20.6, -21.85, 2.05), (-20.6, -19.15, 2.05), (-22.0, -19.15, 2.5)], P.rose)
    for y0, y1 in ((40.4, 72.4), (-59.6, -28.3)):
        for z in (.7, 1.2): B(72.56, y0, z, 72.64, y1, z + .08, P.white, skip='')


class Cat:
    pass


def merge(parts):
    o = Cat()
    for a in ('pos', 'uv', 'nrm', 'col', 'mat', 'side'):
        setattr(o, a, np.concatenate([getattr(p, a)[s] for p, s in parts]))
    n = 0
    pr, tg = [], []
    for p, s in parts:
        pr.append(p.prim[s] + n); n += int(p.prim.max()) + 1; tg.append(p.tag[s])
    o.prim, o.tag = np.concatenate(pr), np.concatenate(tg)
    o.name, o.pivot = 'V_far', np.zeros(3)
    return o


def build(b, T, mesh, bmats):
    from mathutils.bvhtree import BVHTree
    names = list(MATS)
    k = Kit(names)
    f = Ctx(k, None, None, b.mats)
    w = next(t for t in T if t.name == 'A_FerrisWheel')
    lo, hi = w.pos.reshape(-1, 3).min(0), w.pos.reshape(-1, 3).max(0)
    f.wheel = (*w.pivot, (hi[2] - lo[2]) / 2 - .62)
    massing(f, b.foot)
    M = mesh.Tris(k.soups['static'])
    if k.bad:
        print('  远景里法线和绕序相反的面：', k.bad)
    # 从精模里挑窗和招牌
    t = T[0]
    area = np.linalg.norm(np.cross(t.pos[:, 1] - t.pos[:, 0], t.pos[:, 2] - t.pos[:, 0]), axis=1) / 2
    need = np.array([PICK.get(n, 1e9) for n in names])[t.mat]
    inside = (np.abs(t.pos[:, :, 0]).max(1) < 21.8) & (t.pos[:, :, 1].min(1) > -59.7) & (t.pos[:, :, 1].max(1) < -45.3)          # 大厅里面的不要
    deep = np.isin(t.tag, ['售票处', '小店', '综合窗口', '闸机', '大厅', '太阳蛋露台'])
    sel = (area >= need) & ~inside & ~deep
    # 埋在体块里的往外提：沿法线找体块表面，同一片一起挪
    solid = ~np.isin(M.mat, [names.index(n) for n in ('M_Glass', 'M_Leaf')])
    bvh = BVHTree.FromPolygons(M.pos[solid].reshape(-1, 3).tolist(), np.arange(int(solid.sum()) * 3).reshape(-1, 3).tolist(), all_triangles=True)
    pos = t.pos.copy()
    ids = np.nonzero(sel)[0]
    for p in np.unique(t.prim[ids]):
        q = ids[t.prim[ids] == p]
        for n in {tuple(np.round(t.nrm[i, 0], 2)) for i in q}:
            r = [i for i in q if tuple(np.round(t.nrm[i, 0], 2)) == n]
            s = 0.
            for i in r:
                c = t.pos[i].mean(0)
                for u in np.concatenate([[c], c + (t.pos[i] - c) * .9]):
                    h = bvh.ray_cast((u - np.array(n) * .02).tolist(), n, 1.6)
                    if h[0] is not None and sum(a * d for a, d in zip(h[1], n)) > .3:           # 撞到的是背面：说明在体块里
                        s = max(s, h[3] + .02)
            pos[r] += np.array(n) * s
    t2 = Cat(); t2.__dict__.update(t.__dict__); t2.pos = pos
    mesh.bake_ao([M], names)
    M.col[:, :, 0] = np.maximum(M.col[:, :, 0], .7)
    o = merge([(M, np.ones(len(M.f), bool)), (t2, sel)])
    from collections import Counter
    print('  远景：体块 %d，挑出的窗和招牌 %d' % (len(M.f), int(sel.sum())), dict(Counter(M.tag.tolist())), dict(Counter(np.array(names)[t.mat[sel]].tolist())))
    return [mesh.make('V_far', o, np.ones(len(o.mat), bool), names, bmats)]
