# -*- coding: utf-8 -*-
"""公共小件 + 站前广场：地面、镜原之镜、花坛、公交环道、出租车、导览图、口袋公园。"""
import math
import random

from kit import TAU, Ground, Raw, arc, circle, offset, rect, resample, rrect, _nrm
from tex import smooth

Z = .12                                             # 广场地面


class Ctx:
    """k 网格、c 碰撞、L 布置、P 调色板、T 墙面条带、G 地面条带、W 窗、S 招牌、F 花叶、m 其余材质。"""
    def __init__(s, k, c, L, m):
        s.k, s.c, s.L, s.m = k, c, L, m
        s.mats = m
        s.P, s.T, s.G, s.W, s.S, s.F = m.P, m.T, m.G, m.W, m.S, m.L
        s.rng = random.Random(77)
        s.foot = []                                 # 压在地面上的花坛轮廓：地面在这里挖空、周围加密


def inside(poly, x, y):
    r = False
    j = len(poly) - 1
    for i in range(len(poly)):
        a, b = poly[i], poly[j]
        if (a[1] > y) != (b[1] > y) and x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0]:
            r = not r
        j = i
    return r


# ================================================================ 小件（局部坐标，正面朝 -Y，底面在 z=0）
def bench(b, w=1.8, d=.46, h=.42, back=False, leg=None):
    k, P = b.k, b.P
    n = 4
    for i in range(n):
        y = -d / 2 + i * d / n
        k.box(-w / 2, y + .008, h - .045, w / 2, y + d / n - .008, h, P.wood, .01, 'B')
    for x in (-w * .36, w * .36):
        k.box(x - .03, -d / 2 + .03, 0, x + .03, d / 2 - .03, h - .045, leg or P.slate, 0, 'BT')
    if back:
        for i in range(3):
            k.box(-w / 2, d / 2 - .03 + i * .02, h + .14 + i * .11, w / 2, d / 2 + .005 + i * .02, h + .225 + i * .11, P.wood, .008)
        for x in (-w * .36, w * .36):
            k.box(x - .025, d / 2 - .02, h - .05, x + .025, d / 2 + .05, h + .45, leg or P.slate, 0, 'B')


def seats(b, n=4, c='sky', c2='rose'):
    """站台座椅：一排塑料椅，坐面高 0.42。"""
    k, P = b.k, b.P
    w = .52
    k.box(-n * w / 2 + .1, -.04, .31, n * w / 2 - .1, .04, .388, P.gray)
    for x in (-n * w / 2 + .3, n * w / 2 - .3):
        k.box(x - .035, -.035, 0, x + .035, .035, .32, P.gray, 0, 'BT')
        k.box(x - .06, -.2, 0, x + .06, .2, .04, P.gray, .01)
    for i in range(n):
        x = (i - (n - 1) / 2) * w
        sp = P[c if i % 2 == 0 else c2]
        prof = [(-.21, .40), (-.19, .43), (-.02, .405), (.14, .415), (.20, .47), (.245, .80), (.215, .825)]
        lo = [(-.20, .375), (-.17, .395), (-.02, .37), (.15, .38), (.225, .45), (.275, .79), (.25, .84)]
        q = .23
        k.loft([[(x + s * q, y, z) for y, z in prof + lo[::-1]] for s in (1, -1)], sp, True, 50)
        for s in (-1, 1):
            r = [[(x + s * q, y, z), (x + s * q, u, v)] for (y, z), (u, v) in zip(prof, lo)]
            k.loft(r if s > 0 else r[::-1], sp, False, 50, keep=True)


def ac(b, x, y, z, w=.86, d=.34, h=.62):
    """空调外机，正面朝 -Y。"""
    k, P = b.k, b.P
    k.box(x - w / 2, y - d, z + .06, x + w / 2, y, z + .06 + h, P.white, .02)
    k.lathe_y(x - w * .14, y - d, z + .06 + h * .5, [(h * .40, .0), (h * .40, .02), (h * .34, .02), (h * .32, .006), (0, .006)], [P.lgray, P.lgray, P.mgray, P.grille], 14)
    k.box(x + w * .30, y - d - .004, z + .12, x + w * .44, y - d + .01, z + h - .02, P.vent, 0, 'N')
    for s in (-.34, .34):
        k.box(x + s * w - .03, y - d + .02, z, x + s * w + .03, y - .02, z + .06, P.dgray, 0, 'BT')
    if z < 2.2: b.c.box(x - w / 2, y - d, 0, x + w / 2, y, z + h + .1)         # 低处的外机人会撞到


def pipe(b, x, y, z0, z1, r=.045, sp=None, shoe=True):
    """贴墙雨水管。"""
    k = b.k
    sp = sp or b.P.lgray
    y -= r + .03
    p = [(x, y, z1), (x, y, z0 + (.18 if shoe else 0))]
    if shoe:
        p += [(x, y - .03, z0 + .08), (x, y - .16, z0 + .03)]
    k.tube(p, r, sp, 6)
    z = z0 + 1.
    while z < z1:
        k.box(x - r - .015, y - r - .012, z, x + r + .015, y + r + .03, z + .04, b.P.mgray, 0, 'N')
        z += 2.4


def meter(b, x, z, c='offwhite'):
    k, P = b.k, b.P
    k.box(x - .16, -.13, z, x + .16, 0, z + .46, P[c], .015, 'N')
    k.pane(x - .10, z + .24, x + .10, z + .39, -.134, P.sky, 0)
    k.box(x - .02, -.06, z - .5, x + .02, -.02, z, P.mgray, 0, 'BT')


def vent(b, x, z, w=.5, h=.4):
    k, P = b.k, b.P
    k.box(x - w / 2, -.05, z, x + w / 2, 0, z + h, P.lgray, .012, 'N')
    k.pane(x - w / 2 + .04, z + .04, x + w / 2 - .04, z + h - .04, -.054, P.grille, 0)


def adframe(b, x, z, w, h, sp, body=None, d=.07, y=0., lamp=False):
    """贴墙的海报框。"""
    k, P = b.k, b.P
    k.box(x - w / 2 - .05, y - d, z - .05, x + w / 2 + .05, y, z + h + .05, body or P.steel, .015, 'N')
    k.pane(x - w / 2, z, x + w / 2, z + h, y - d - .004, sp)
    if lamp:
        k.box(x - w * .4, y - d - .14, z + h + .1, x + w * .4, y - d - .06, z + h + .15, P.slate, .01); k.box(x - .02, y - d - .10, z + h + .02, x + .02, y - d + .03, z + h + .12, P.slate, 0)
        k.box(x - w * .38, y - d - .13, z + h + .088, x + w * .38, y - d - .07, z + h + .1, b.m.lamp, 0, 'T')


def flowers(b, poly, z, kinds, step=.42, h=.42, seed=1, margin=.16, k2=None):
    """花坛里的花：抖动网格上种十字片。"""
    k, F = b.k, b.F
    rng = random.Random(seed)
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    k.new()
    y = min(ys) + step * .5
    while y < max(ys):
        x = min(xs) + step * .5
        while x < max(xs):
            u, v = x + rng.uniform(-.3, .3) * step, y + rng.uniform(-.3, .3) * step
            if all(inside(poly, u + a * margin, v + c * margin) for a, c in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                n = kinds[int((rng.random() * .35 + .65 * (.5 + .5 * math.sin(u * .55 + v * .4 + seed))) * len(kinds)) % len(kinds)]
                g, w, a = h * rng.uniform(.82, 1.2), step * rng.uniform(1.15, 1.45), rng.uniform(0, 180)
                k.card(u, v, z - .02, w, g, a, F[n]); k.card(u, v, z - .02, w, g, a + 90, F[n])
            x += step
        y += step


def shrub(b, x, y, z, r, h, kind='bush', n=5, seed=0):
    """一丛灌木：几片叶球。"""
    k, F = b.k, b.F
    rng = random.Random(seed + int(x * 91 + y * 37))
    k.new()
    for i in range(n):
        a = 180 * i / n + rng.uniform(-9, 9)
        k.card(x, y, z - .03, r * 2 * rng.uniform(.92, 1.08), h * rng.uniform(.92, 1.08), a, F[kind], ao=(.66, 1.))
    k.card(x, y + r * .7, z + h * .55, r * 1.7, r * 1.5, 0, F[kind], tilt=-88, sway=(.6, .6), ao=(.95, 1.))


def cells(b, o, u, v, nu, nv, sp, nrm, sway=None, ao=None):
    """把一个矩形面按格铺图集里可重复的一格。o 原点，u、v 是整边向量。"""
    k = b.k
    for i in range(nu):
        for j in range(nv):
            p = []
            for a, c in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                p.append(tuple(o[t] + u[t] * a / nu + v[t] * c / nv for t in range(3)))
            k.emit(p, sp, [(0, 0), (1, 0), (1, 1), (0, 1)], (1, 1), nrm=nrm, sway=[sway(q) for q in p] if sway else None, ao=ao or 1.)


def hedge(b, x0, y0, x1, y1, z0, z1, tufts=True):
    """修剪过的绿篱：叶面盒子 + 顶上探出的叶片。"""
    k, F = b.k, b.F
    k.new()
    e = .05
    nx, ny, nz = max(1, round((x1 - x0) / .8)), max(1, round((y1 - y0) / .8)), max(1, round((z1 - z0) / .8))
    w, d, h = x1 - x0, y1 - y0, z1 - z0
    sw = lambda p: .25 if p[2] > z1 - .05 else 0.
    cells(b, (x0 + e, y0 + e, z1), (w - 2 * e, 0, 0), (0, d - 2 * e, 0), nx, ny, F.hedge, (0., 0., 1.), sw)
    cells(b, (x0, y0, z0), (w, 0, 0), (0, e, h), nx, nz, F.hedge, (0., -.94, .34), sw)
    cells(b, (x1, y1, z0), (-w, 0, 0), (0, -e, h), nx, nz, F.hedge, (0., .94, .34), sw)
    cells(b, (x1, y0, z0), (0, d, 0), (-e, 0, h), ny, nz, F.hedge, (.94, 0., .34), sw)
    cells(b, (x0, y1, z0), (0, -d, 0), (e, 0, h), ny, nz, F.hedge, (-.94, 0., .34), sw)
    if tufts:
        rng = random.Random(int(x0 * 10 + y0 * 7))
        n = max(2, int(w * d / .30))
        for i in range(min(n, 60)):
            k.card(rng.uniform(x0 + .1, x1 - .1), rng.uniform(y0 + .06, y1 - .06), z1 - .10, .46, .26, rng.uniform(0, 180), F.bush, sway=(.2, .5), ao=(.85, 1.))


def planter(b, poly, h=.45, cap=.16, sp=None, soil=.07, z=Z, col=True, top=None):
    """石砌花坛：外壁带圆角压顶，里面是土。返回土面轮廓和高度。"""
    k, P = b.k, b.P
    sp = sp or P.stone
    b.foot.append([k.w((x, y, 0.))[:2] for x, y in poly])
    k.sweep(poly, [(0, z - .04), (0, z + .07), (-.025, z + .09), (-.025, z + h - .09), (.02, z + h - .075), (.02, z + h - .025), (-.005, z + h), (-cap + .02, z + h), (-cap, z + h - .02), (-cap, z + h - soil - .03)],
            [P.plinth, P.plinth, sp, P.offwhite, P.offwhite, P.offwhite, P.offwhite, P.offwhite, P.offwhite], True, 24)
    inner = offset(poly, -cap, True)
    k.new()
    k.emit([(x, y, z + h - soil) for x, y in inner], top or P.soil, [(x, y) for x, y in inner] if top else None, (1, 1) if top else None)
    if col:
        b.c.prism(poly, z - .1, z + h)
    return inner, z + h - soil


def tree_ring(b, x, y, tree, kinds, seed):
    """圆树池外面套一圈木坐凳。"""
    k, P = b.k, b.P
    inner, z = planter(b, circle(x, y, 1.55, 24), .48)
    flowers(b, inner, z, kinds, .42, .4, seed)
    b.L.prop(tree, (x, y, z), 'S')
    for r0, r1 in ((1.64, 1.75), (1.77, 1.88), (1.90, 2.01)):
        k.sweep(circle(x, y, r1, 28), [(0, Z + .37), (0, Z + .42), (r0 - r1, Z + .42), (r0 - r1, Z + .37)], P.wood, True)
    for i in range(8):
        with k.at(x, y, 0, i * 45 + 20):
            k.box(-.03, 1.50, Z, .03, 1.97, Z + .372, P.slate, 0, 'BTS')
    b.c.prism(circle(x, y, 2.01, 12), 0, Z + .42)


def telescope(b, f, x, y):
    """投币望远镜，f 是朝向。"""
    k, P, S = b.k, b.P, b.S
    with k.facing(f, x, y, Z):
        k.cyl(0, 0, -.01, .05, .21, P.slate, 14, bev=.015); k.cyl(0, 0, .04, 1.10, .055, P.white, 10, top=False)
        k.box(-.11, -.02, .66, .11, .15, 1.0, P.sky, .025); k.box(-.05, .14, .86, .05, .165, .90, P.ink, 0); k.box(-.06, .14, .72, .06, .165, .80, P.silver, .008)
        k.box(-.13, -.07, 1.08, .13, .07, 1.12, P.slate, .01)
        for s in (-1, 1): k.box(s * .13 - .02, -.05, 1.08, s * .13 + .02, .05, 1.34, P.slate, .008)
        for u in (-.045, .045): k.lathe_y(u, 0, 1.30, [(0, -.30), (.030, -.30), (.030, -.20), (.045, -.18), (.050, .10), (.062, .14), (.062, .34), (.052, .35), (.045, .32), (0, .32)], [P.ink, P.ink, P.white, P.white, P.white, P.sky, P.slate, P.slate, P.blue], 12)
        b.c.box(-.2, -.2, 0, .2, .2, 1.4)


def arcpoly(cx, cy, r0, r1, a0, a1, n=10, rd=.35):
    """圆环段（逆时针），两端小圆角。"""
    e0, e1 = math.degrees(rd / r0), math.degrees(rd / r1)
    o = arc(cx, cy, r1, a0 + e1, a1 - e1, n)
    i = arc(cx, cy, r0, a1 - e0, a0 + e0, n)
    def pt(r, a): return (cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)))
    return o + [pt(r1 - rd * .3, a1 - e1 * .3), pt(r1 - rd, a1), pt(r0 + rd, a1), pt(r0 + rd * .3, a1 - e0 * .3)] + i + [pt(r0 + rd * .3, a0 + e0 * .3), pt(r0 + rd, a0), pt(r1 - rd, a0), pt(r1 - rd * .3, a0 + e1 * .3)]


# ================================================================ 环道轮廓
def lane_paths(n=8):
    """环道外缘、内缘。"""
    outer = arc(8, 70, 3, 90, 0, n // 2) + arc(19, 32, 8, 180, 270, n) + arc(35, 32, 8, 270, 360, n) + arc(46, 70, 3, 180, 90, n // 2)
    inner = arc(33.5, 70, 3, 90, 0, n // 2) + arc(32, 35, 4.5, 0, -90, n) + arc(22, 35, 4.5, 270, 180, n) + arc(20.5, 70, 3, 180, 90, n // 2)
    return outer, inner                              # outer 逆时针绕，inner 接着绕回来，合起来就是车道面


def lane_z(x, y):
    t = min(max((y - 70.4) / 2.4, 0.), 1.)
    return round(Z * t * t * (3 - 2 * t), 5)


STORE = (47., 6.)                                    # 百货正面中点
OFFICE = (-46., 33.)
def store_plan(d=0.):
    """百货的占地：朝广场的两个角是半径 5 米的圆角，d 往里缩多少。"""
    return [(72 - d, 40 - d)] + arc(52, 35, 5 - d, 90, 180, 8) + arc(52, -23, 5 - d, 180, 270, 8) + [(72 - d, -28 + d)]


DINER = [(-71., -39.), (-48., -39.), (-48., -17.), (-52., -13.), (-71., -13.)]
RING = (0., 6.)
LAWN1 = smooth([(-9.4, 31), (-9.4, 48), (-9.6, 65), (-24, 66.4), (-38.4, 66), (-31, 55.5), (-23, 45), (-15.5, 34)], 9)
LAWN2 = smooth([(-14.4, 27.2), (-28, 26.8), (-41, 27.4), (-41.5, 41), (-41.3, 57.8), (-35, 50), (-27.4, 40), (-19.8, 30)], 9)


def ground(b):
    k, G, P, m = b.k, b.G, b.P, b.m
    g = Ground()
    g.add(rect(-73, -60, 73, 73), m.paving)
    # 大块铺装：主轴、西口、站前横带
    def strip(x0, y0, x1, y1, w, sp, z=Z):
        """沿 (x0,y0)→(x1,y1) 的一条，宽 w，贴图沿长度走。"""
        L = math.hypot(x1 - x0, y1 - y0)
        dx, dy = (x1 - x0) / L, (y1 - y0) / L
        nx, ny = -dy, dx
        ox, oy = x0 - nx * w / 2, y0 - ny * w / 2
        g.add([(ox, oy), (ox + dx * L, oy + dy * L), (ox + dx * L + nx * w, oy + dy * L + ny * w), (ox + nx * w, oy + ny * w)], sp, z, ('strip', ox, oy, dx, dy, w))
    for x in (-5., 5.):
        strip(x, 20, x, 73, .4, G.band2)
    for y in range(26, 73, 6):
        strip(-4.8, y, 4.8, y, .6, G.band)
    for y in (-5., 5.):
        strip(-73, y, -14, y, .4, G.band2)
    for x in range(-68, -16, 6):
        strip(x, -4.8, x, 4.8, .6, G.band)
    strip(-46, -37.4, 46, -37.4, .3, G.drain)
    strip(-46, -38.0, 46, -38.0, .6, G.band)
    for x in range(-40, 45, 10):
        strip(x, -37.2, x, -12, .4, G.band2)
    strip(43.7, 22, 43.7, 73, .4, G.band2)
    strip(46.2, -34, 46.2, 41, .5, G.band)
    # 环形广场
    cx, cy = RING
    g.add(circle(cx, cy, 17, 72), m.paving, proj=('polar', cx, cy, 18))
    g.add(circle(cx, cy, 16.9, 72), G.band, proj=('ring', cx, cy, 16.3, .6))
    g.add(circle(cx, cy, 16.3, 72), m.paving, proj=('polar', cx, cy, 16))
    g.add(circle(cx, cy, 11.4, 64), G.pinkband, proj=('ring', cx, cy, 11.2, .2))
    g.add(circle(cx, cy, 11.2, 64), m.paving, proj=('polar', cx, cy, 11))
    for i in range(16):                              # 罗盘星芒
        a = TAU * i / 16
        r1, w = (11.0, .62) if i % 4 == 0 else (10.4, .46) if i % 2 == 0 else (9.4, .3)
        ca, sa = math.cos(a), math.sin(a)
        pt = lambda r, q: (cx + r * ca - q * sa, cy + r * sa + q * ca)
        sp = G.band if i % 2 == 0 else G.pinkband
        g.add([pt(7.3, 0), pt(8.6, -w), pt(r1, 0), pt(8.6, w)], sp, proj=('strip', *pt(7.3, -w), ca, sa, w * 2))
    g.add(circle(cx, cy, 8.0, 56), G.band2, proj=('ring', cx, cy, 7.55, .4))
    g.add(circle(cx, cy, 6.8, 48), None)
    # 车道
    outer, inner = lane_paths()
    lane = outer + inner
    g.add(offset(outer, .2) + offset(inner, .2), None)           # 路缘石的位置挖空
    g.add([p for p in lane], m.asphalt, lane_z)
    g.lines = lane
    W = G.white
    lz = 0.
    for y0, y1 in ((36, 40), (43, 47), (50, 54), (57, 61), (64, 68)):
        strip(14.75, y0, 14.75, y1, .14, W, lz)
    for y0, y1 in ((34, 36), (39, 41), (44, 46), (49, 51), (54, 56), (59, 61), (64, 66)):
        strip(39.6, y0, 39.6, y1, .14, W, lz)
    def box_(x0, y0, x1, y1, t=.12):
        for q in ((x0, y0 + t / 2, x1, y0 + t / 2), (x0, y1 - t / 2, x1, y1 - t / 2)):
            strip(*q, t, W, lz)
        for q in ((x0 + t / 2, y0 + t, x0 + t / 2, y1 - t), (x1 - t / 2, y0 + t, x1 - t / 2, y1 - t)):
            strip(*q, t, W, lz)
    for y in (35.2, 50.4):                           # 泊位 2、3
        box_(11.35, y, 14.3, y + 12.6)
        for i in range(4):
            strip(11.6, y + 1.0 + i * .5, 14.05, y + 1.0 + i * .5, .12, G.yellow, lz)
            strip(11.6, y + 10.2 + i * .5, 14.05, y + 10.2 + i * .5, .12, G.yellow, lz)
    box_(20.6, 24.35, 33.2, 27.3)                    # 泊位 1
    for i in range(4):
        strip(21.6 + i * .5, 24.6, 21.6 + i * .5, 27.05, .12, G.yellow, lz)
        strip(30.8 + i * .5, 24.6, 30.8 + i * .5, 27.05, .12, G.yellow, lz)
    for i in range(4):                               # 出租车位
        box_(40.35, 36.5 + i * 6.4, 42.75, 36.5 + i * 6.4 + 5.6)
    def arrow(x, y, a, s=1.):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        q = [(-.09, -1.6), (.09, -1.6), (.09, .4), (.42, .4), (0, 1.6), (-.42, .4), (-.09, .4)]
        g.add([(x + (u * ca - v * sa) * s, y + (u * sa + v * ca) * s) for u, v in q], W, lz, ('strip', x, y, 1., 0., 4.))
    arrow(38.1, 64.5, 0); arrow(38.1, 46, 0); arrow(27, 29.0, -90); arrow(16.1, 48.7, 180); arrow(16.1, 66, 180)
    strip(36.7, 69.6, 42.8, 69.6, .3, W, lz)          # 出口停车线
    for q in ((62.0, -31.0, 66.6, -31.0), (62.06, -30.94, 62.06, -28.15), (66.54, -30.94, 66.54, -28.15)):      # 百货卸货口
        strip(*q, .12, G.yellow)
    for i in range(5):
        strip(62.35 + i * .86, -30.85, 63.35 + i * .86, -28.9, .12, G.yellow)
    # 安全岛
    isl = [(20.5, 73)] + inner[::-1][1:-1] + [(33.5, 73)]
    isl = isl[::-1]
    # 盲道
    T = .4
    def tac(p, w=T):
        for (x0, y0), (x1, y1) in zip(p, p[1:]):
            L = math.hypot(x1 - x0, y1 - y0)
            ex, ey = (x1 - x0) / L * T, (y1 - y0) / L * T
            strip(x0 + ex, y0 + ey, x1 - ex, y1 - ey, w, G.tac_bar)
        for i, (x, y) in enumerate(p):
            g.add(rect(x - T, y - T, x + T, y + T), G.tac_dot, Z, ('strip', x - T, y - T, 1., 0., T))
    tac([(2.6, 72.2), (2.6, 26.4), (12.0, 17.0), (17.6, 10), (17.6, -8), (2.9, -30), (2.9, -41.4), (2.9, -51.2)])
    tac([(-72.2, 2.6), (-17.6, 2.6), (-17.6, -7.6), (-2.6, -30), (2.9, -30)])
    tac([(2.6, 38.6), (10.0, 38.6)]); tac([(17.6, 10), (17.6, 19.2), (28.2, 19.2), (28.2, 22.8)])
    tac([(17.6, -8), (41.4, 6), (45.4, 6)])
    # 草坪
    for q in (LAWN1, LAWN2):
        g.add(offset(q, .16, True), G.kerb, Z + .07, ('strip', 0, 0, 1., 0., .2), skirt=P.lgray)
        g.add(q, m.lawn, Z + .10, skirt=P.leaf)
    g.add(isl, m.lawn, Z + .06, skirt=P.leaf)
    g.add(offset(inner[::-1], -.2)[::-1] + inner[::-1], None)
    pk = rrect(49.5, 44.5, 71.6, 71.4, 3.5, 5)       # 口袋公园
    g.add(pk, m.lawn, Z + .05, skirt=P.leaf)
    path = [(x, min(y, 73.)) for x, y in smooth([(47, 56), (53, 54.6), (58, 57), (62.4, 62), (63.4, 73), (60.2, 73), (59.6, 64), (56, 60.2), (52, 58.4), (47, 60)], 9)]          # 样条会冲出北边界，压回来
    g.add(path, m.paving, Z)
    g.add([(57, 56.4)] + [(64.6 + 4 * math.cos(math.radians(a)), 54 + 4 * math.sin(math.radians(a))) for a in (198, 177, 156)] + [(58.6, 58.4)], m.paving, Z); g.add(circle(64.6, 54, 4.2, 36), G.band, Z, ('ring', 64.6, 54, 3.85, .35)); g.add(circle(64.6, 54, 3.85, 36), m.paving, Z, ('polar', 64.6, 54, 5))
    g.add(rrect(-72, 57, -46, 72, 2.5, 5), m.lawn, Z + .05, skirt=P.leaf)
    g.add(rect(-62.6, 56, -55.4, 73), m.paving, Z)
    # 站房大厅地面和入口
    g.add(rect(-22, -60, 22, -45), m.floor)
    g.add(rect(-6.4, -45, 6.4, -41.9), m.floor)
    for y in (-46.0, -52.0):
        strip(-21.8, y, 21.8, y, .4, G.band2)
    for x in (-17, -12, 12, 17):
        strip(x, -51.8, x, -46.2, .2, G.pinkband)
    g.add(circle(0, -48.9, 2.7, 48), G.band, proj=('ring', 0, -48.9, 2.1, .6)); g.add(circle(0, -48.9, 2.3, 48), m.floor)
    for i in range(5):                               # 樱花嵌纹
        a = TAU * i / 5 + math.pi / 2
        q = smooth([(u * 2.0, v * 2.0) for u, v in ((0, .06), (.30, .22), (.43, .52), (.38, .82), (.14, 1.0), (0, .86), (-.14, 1.0), (-.38, .82), (-.43, .52), (-.30, .22))], 2)
        ca, sa = math.cos(a - math.pi / 2), math.sin(a - math.pi / 2)
        g.add([(u * ca - v * sa, -48.9 + u * sa + v * ca) for u, v in q], G.pinkband, Z, ('strip', 0, -48.9, ca, sa, 2.))
    tac([(2.9, -41.4), (2.9, -55.2), (2.2, -57.0)]); strip(-7.9, -57.0, 7.9, -57.0, .4, G.tac_dot)      # 穿过闸机，到楼梯口的扶手旁；整个楼梯口一条提示盲道
    for y in (-42.44, -42.11): strip(-6.2, y, 6.2, y, .33, G.drain)
    # 楼体底下挖空（比外墙缩进 0.15 米）
    for q in (rect(-41.05, -60, -22.1, -46.15), rect(22.1, -60, 41.05, -46.15), rect(-21.8, -60, -8.75, -56.4), rect(8.75, -60, 21.8, -53.55), rect(-8.76, -60, 8.76, -57.9),
              rrect(-70.85, 12.15, -46.15, 53.85, (0, 1.45, 1.45, 0), 4), offset(DINER, -.15, True), store_plan(.4)):
        g.add(q, None)
    for r, n in ((.4, 12), (1.0, 18), (1.8, 24), (2.6, 30), (3.4, 36)): g.scatter(circle(64.6, 54, r, n))      # 放射铺装要够密，不然贴图会扭
    for q in b.foot:
        g.add(offset(q, -.12, True), None)
        for d, st in ((.06, 1.1), (.5, 1.3), (1.2, 1.9)):
            p = offset(q, d, True)
            g.scatter([c for c in resample(p + p[:1], st) if -72.9 < c[0] < 72.9 and -59.9 < c[1] < 72.9])
    g.scatter([(x + .13 * ((i * 7) % 5), y + .11 * ((i * 3) % 7)) for i, (x, y) in enumerate((x, y) for x in range(-72, 73, 4) for y in range(-58, 73, 4))])
    for q in (rect(-41.2, -61, 41.2, -45), rrect(-71, 12, -46, 54, (0, 1.6, 1.6, 0), 4), DINER, store_plan()):       # 墙脚加密，让接地的暗边干净
        for d, st in ((.0, 1.6), (.5, 1.6), (1.6, 2.4)):
            p = offset(q, d, True)
            g.scatter([c for c in resample(p + p[:1], st) if -72.9 < c[0] < 72.9 and -59.9 < c[1] < 72.9])
    with k.part('地面'):
        g.build(k, P.curb)
        # 路缘石
        prof = [(.0, -.04), (0., .085), (-.035, Z + .003), (-.206, Z + .003), (-.206, Z - .02)]
        k.sweep(resample(outer[::-1], 2.5), prof, G.kerb)
        k.sweep(resample(inner[::-1], 2.5), prof[:3] + [(-.17, Z + .003), (-.225, Z + .055)], [G.kerb, G.kerb, G.kerb, P.leaf])      # 岛上草皮高出一点，背后要封到草面
    # 碰撞：地面
    c = b.c
    h = Ground()
    o2, i2 = lane_paths(4)
    h.add(rect(-73, -60, 73, 73), 1)
    h.add(o2 + i2, 1, 0.)
    kc = type('KC', (), {'new': lambda s: None, 'emit': lambda s, p, m, *a, **q: c.poly(p)})()
    h.build(kc, 1)


# ================================================================ 镜原之镜 + 喷泉
def mirror_ring(b):
    k, P, T, m, L = b.k, b.P, b.T, b.m, b.L
    cx, cy = RING
    with k.part('镜原之镜'), k.at(cx, cy, 0):
        N = 56
        # 池壁：坐得下的石沿
        k.sweep(circle(0, 0, 7., N), [(0, Z - .04), (0, Z + .06), (-.03, Z + .08), (-.03, Z + .33), (.03, Z + .35), (.03, Z + .40), (0, Z + .43), (-.46, Z + .43), (-.49, Z + .40), (-.49, Z + .12)],
                [P.plinth, P.plinth, T.bluep, P.offwhite, P.offwhite, P.offwhite, P.offwhite, P.offwhite, P.panelblue], True, 24)
        k.new()
        w = circle(0, 0, 6.53, N)
        for r0, r1 in ((6.53, 4.2), (4.2, 2.3)):     # 水面分两圈，水纹沿世界平铺
            a, d = circle(0, 0, r0, N), circle(0, 0, r1, N)
            for i in range(N):
                j = (i + 1) % N
                q = [(*a[i], Z + .27), (*a[j], Z + .27), (*d[j], Z + .27), (*d[i], Z + .27)]
                k.emit(q, m.water, [(p[0], p[1]) for p in q], (1, 1))
        # 石台两层
        k.lathe([(2.36, Z + .05), (2.36, .56), (2.30, .62), (1.86, .62), (1.86, .70), (1.80, .76), (1.80, .92), (1.72, .98), (0, .98)], 0, 0,
                [T.bluep, P.offwhite, P.offwhite, P.plinth, P.plinth, P.stone, P.offwhite, P.offwhite], 40, 30)
        # 圆环：下粗上细，正面朝南北
        R, z0, n1, n2 = 3.0, .98 + 3.0 - .16, 88, 20
        rings, cen = [], []
        for i in range(n1 + 1):
            a = TAU * i / n1 - math.pi / 2           # 从最低点开始
            f = (1 - math.sin(a)) / 2                # 1 在底，0 在顶
            t, d = .62 + .50 * f, .74 + .56 * f
            ca, sa = math.cos(a), math.sin(a)
            r = R - t / 2
            c0 = (ca * r, 0., z0 + sa * r)
            row = []
            for j in range(n2):
                q = TAU * j / n2
                cq, sq = math.cos(q), math.sin(q)
                e = .86                              # 超椭圆，正面略平，边缘圆
                u, v = math.copysign(abs(cq) ** e, cq) * t / 2, math.copysign(abs(sq) ** e, sq) * d / 2
                row.append((c0[0] + ca * u, v, c0[2] + sa * u))
            rings.append(row)
        def env(p, n):                               # 以法线查手绘天空：正面映地平线，朝上映天，朝下映地
            a = min(max(n[2] * 1.2 + (p[2] - z0) * .05, -1.), 1.)
            return (.5 + .30 * n[0] + p[0] * .03, .47 + .49 * math.sin(a * math.pi / 2))
        k.loft(rings, Raw('M_Mirror'), True, 60, uvfn=env)
        for s, f in ((180, 1), (0, 0)):              # 铭牌
            with k.at(yaw=s):
                k.box(-.52, -1.905, .655, .52, -1.62, .945, P.silver, .012, 'N')
                k.pane(-.47, .68, .47, .92, -1.909, b.S.plaque, 0.)
        # 水柱：从池边射向石台
        for i in range(16):
            a = TAU * (i + .5) / 16
            ca, sa = math.cos(a), math.sin(a)
            pts, rad = [], []
            for t in range(9):
                u = t / 8
                r = 6.05 - 2.75 * u
                pts.append((ca * r, sa * r, Z + .30 + 4 * 1.12 * u * (1 - u)))
                rad.append(.026 + .030 * u)
            k.tube(pts, rad, m.jet, 5, caps=False)
            k.cyl(ca * 6.06, sa * 6.06, Z + .2, Z + .34, .06, P.mgray, 8)
            k.lathe([(.30, Z + .285), (.17, Z + .31), (.06, Z + .36), (0, Z + .37)], ca * 3.3, sa * 3.3, m.jet, 8)
        for i in range(8):                           # 水下灯
            a = TAU * i / 8
            k.cyl(math.cos(a) * 2.75, math.sin(a) * 2.75, Z + .2, Z + .30, .10, P.silver, 10, top=False)
            k.lathe([(.10, Z + .30), (0, Z + .31)], math.cos(a) * 2.75, math.sin(a) * 2.75, m.lamp, 10)
            if i % 2 == 0:
                L.lamp((math.cos(a) * 2.9, math.sin(a) * 2.9, .8), '#CFE8FF', 6, 'neon')
        c = b.c
        c.prism(circle(0, 0, 7., 20), 0, Z + .43)
        c.prism(circle(0, 0, 2.36, 12), 0, 1.0, True)
        c.box(-3.0, -.46, .9, 3.0, .46, 6.8)
        L.spot('mirror_photo', 'photo', '镜原之镜', (0, 9.4, Z), 'S')
        L.spot('mirror_plaque', 'look', '镜原之镜的铭牌', (-2.2, 7.7, Z), (.27, -1))
        L.spot('fountain_sit_e', 'sit', '池边石沿', (6.8, 0, Z + .43), 'E'); L.spot('fountain_sit_w', 'sit', '池边石沿', (-6.55, 1.8, Z + .43), 'W')
        L.stand((6.8 * .94, 6.8 * -.34, Z + .43), (.94, -.34), 'sit', 'student'); L.stand((-6.4, -2.3, Z + .43), (-.94, -.34), 'sit', 'adult')
        L.stand((1.4, 10.6, Z), 'S', 'phone', 'any'); L.stand((-1.2, 11.4, Z), 'S', 'stand', 'student'); L.stand((8.6, 3.4, Z), 'W', 'stand', 'child'); L.stand((9.2, 2.6, Z), 'W', 'stand', 'adult')
        L.sound('river', (0, 0, 1), 11)


# ================================================================ 花坛和坐凳
def planters(b):
    k, P, G, m, L = b.k, b.P, b.G, b.m, b.L
    cx, cy = RING
    kinds = (('f_pink', 'f_white', 't_pink'), ('f_blue', 'f_white', 'f_pink'), ('t_red', 'f_yellow', 'f_white'), ('f_white', 'f_blue', 't_pink'))
    with k.part('花坛'):
        for i, a in enumerate((45, 135, 225, 315)):
            poly = arcpoly(cx, cy, 12.7, 14.9, a - 23, a + 23, 12)
            inner, z = planter(b, poly)
            flowers(b, inner, z, kinds[i], .46, .42, i + 3)
            # 内侧木坐凳：贴着花坛弧形走
            for r0, r1 in ((12.18, 12.29), (12.31, 12.42), (12.44, 12.55), (12.57, 12.68)):
                q = arc(cx, cy, r1, a - 20, a + 20, 12)
                k.sweep(q, [(0, Z + .37), (0, Z + .42), (-(r1 - r0), Z + .42), (-(r1 - r0), Z + .37)], P.wood, caps=True)
            for t in range(-18, 19, 9):
                with k.at(cx, cy, 0, a + t - 90):
                    k.box(-.03, 12.22, Z, .03, 12.69, Z + .37, P.slate, 0, 'BNT')
            b.c.prism(arc(cx, cy, 12.7, a - 20, a + 20, 5) + arc(cx, cy, 12.18, a + 20, a - 20, 5), 0, Z + .42)
            t = math.radians(a)
            L.prop('sakura_' + 'abca'[i], (cx + 13.8 * math.cos(t), cy + 13.8 * math.sin(t), z), (math.cos(t * 3), math.sin(t * 3)))
            for j, da in enumerate((-11, 9)):
                t = math.radians(a + da)
                p = (cx + 12.42 * math.cos(t), cy + 12.42 * math.sin(t), Z + .42)
                if j == 0:
                    L.spot('ring_bench_%d' % (i + 1), 'sit', '环形花坛的长凳', p, (-math.cos(t), -math.sin(t)))
                else:
                    L.stand(p, (-math.cos(t), -math.sin(t)), 'sit', ('student', 'elder', 'adult', 'any')[i])
        # 主轴西侧树池
        for i, y in enumerate((33.6, 47.6, 61.6)):
            inner, z = planter(b, rrect(-8.2, y - 3.1, -6.2, y + 3.1, .5, 3))
            flowers(b, inner, z, kinds[(i + 1) % 4], .44, .4, 20 + i)
            L.prop('sakura_' + 'bca'[i], (-7.2, y, z), 'E')
        # 百货前的树池，两边带木凳
        for i, (x, y) in enumerate(((36.5, -21), (36.5, -8.6), (30, 15.4))):
            inner, z = planter(b, rrect(x - 1.1, y - 3.4, x + 1.1, y + 3.4, .55, 3))
            flowers(b, inner, z, kinds[(i + 2) % 4], .44, .4, 30 + i)
            L.prop('sakura_' + 'cab'[i], (x, y, z), 'W')
            for s in (-1, 1):
                with k.at(x + s * 1.42, y, Z, 90 * s):
                    bench(b, 2.6, .44)
                b.c.box(x + s * 1.2 - .22 * s, y - 1.3, 0, x + s * 1.66, y + 1.3, Z + .42)
            L.spot('store_bench_%d' % (i + 1), 'sit', '树下长凳', (x - 1.42, y + .5, Z + .42), 'W'); L.stand((x + 1.42, y - .6, Z + .42), 'E', 'sit', ('adult', 'elder', 'student')[i])
        # 站前两条低花台
        for i, x in enumerate((-27, 25)):
            inner, z = planter(b, rrect(x - 6, -35.2, x + 6, -33.4, .5, 3), .36)
            flowers(b, inner, z, kinds[i * 2], .44, .4, 40 + i)
            L.prop('bush_round', (x - 4.6, -34.3, z), 'N'); L.prop('bush_round', (x + 4.6, -34.3, z), 'N')


def banners(b):
    """主轴和西口两侧的旗杆。"""
    k, P, S, L = b.k, b.P, b.S, b.L
    n = 0
    with k.part('旗杆'):
        for ps in ([(s * 5.75, y, 0, s) for s in (-1, 1)] for y in (24.6, 40.6, 54.6, 68.6)), ([(x, s * 5.75, 90, s) for s in (-1, 1)] for x in (-63.5, -49.5, -32.5)):
            for x, y, yaw, s in (q for p in ps for q in p):
                with k.at(x, y, Z, yaw):
                    k.lathe([(.17, 0), (.17, .10), (.10, .16), (.055, .22), (.045, 4.7), (.075, 4.72), (.075, 4.78), (0, 4.86)], 0, 0, [P.slate, P.slate, P.slate, P.white, P.silver, P.silver, P.silver], 10, 30)
                    d = -s
                    for z in (4.45, 2.42):
                        k.tube([(0, 0, z), (d * .98, 0, z)], .018, P.silver, 5)
                    q = S['flag%d' % (n % 3)]
                    p = [(d * .10 if d > 0 else d * .92, 0, 2.44), (d * .92 if d > 0 else d * .10, 0, 2.44), (d * .92 if d > 0 else d * .10, 0, 4.43), (d * .10 if d > 0 else d * .92, 0, 4.43)]
                    k.new()
                    for t in (-1, 1):                # 两面都是正着的字
                        a = [(u, t * .008, v) for u, _, v in (p if t < 0 else p[::-1])]
                        a = a if t < 0 else [a[2], a[3], a[0], a[1]]
                        a = a if t < 0 else [(p[1][0], .008, 2.44), (p[0][0], .008, 2.44), (p[0][0], .008, 4.43), (p[1][0], .008, 4.43)]
                        k.emit(a, q, [(0, 0), (1, 0), (1, 1), (0, 1)], (1, 1), nrm=(0., float(t), 0.), sway=[.25, .25, .05, .05])
                    n += 1
                b.c.box(x - .1, y - .1, 0, x + .1, y + .1, 3)


# ================================================================ 公交和出租车
def canopy(b, path, w0, w1, posts, z=2.78, col=True, rib=1.25):
    """沿路缘的蝶形雨棚：白色主脊、玻璃翼。path 右侧是车道一侧。"""
    k, P, m = b.k, b.P, b.m
    q = resample(path, rib)
    k.sweep(q, [(.14, z - .22), (.14, z), (-.14, z), (-.14, z - .22), (.14, z - .22)], P.white, caps=True)
    k.sweep(q, [(-.05, z - .223), (.05, z - .223)], m.lamp)
    hi = z + .30
    for w in (w0, w1):
        s = 1 if w > 0 else -1
        a, o = .14 * s, w
        p = [(o, hi - .05), (o, hi + .06), (o - .05 * s, hi + .06), (o - .05 * s, hi - .05), (o, hi - .05)]
        k.sweep(q, p if s > 0 else p[::-1], P.white, caps=True)
        g = [(o - .05 * s, hi + .028), (a, z - .03)]
        k.sweep(q, g if s > 0 else g[::-1], m.glass)
        g = [(a, z - .055), (o - .05 * s, hi + .003)]
        k.sweep(q, g if s > 0 else g[::-1], m.glass)
    e0, e1 = offset(q, w0), offset(q, w1)
    for i in range(len(q)):
        if i % 2 == 0 or i == len(q) - 1:
            for e, w in ((e0, w0), (e1, w1)):
                x, y = q[i]
                u, v = e[i]
                L_ = math.hypot(u - x, v - y)
                f = .14 / L_
                k.bar([(x + (u - x) * f, y + (v - y) * f, z - .09), (x + (u - x) * .985, y + (v - y) * .985, hi - .035)], .05, .07, P.white, caps=False)
    for x, y in posts:
        with k.at(x, y, Z):
            k.box(-.16, -.16, 0, .16, .16, .10, P.slate, .02)
            k.loft([[(-r, -r, h), (r, -r, h), (r, r, h), (-r, r, h)] for r, h in ((.095, .10), (.075, z - Z - .20))], P.white, True)
        if col:
            b.c.box(x - .1, y - .1, 0, x + .1, y + .1, 3)


def bus_stop_pole(b, n):
    """泊位牌，正面朝 -Y。"""
    k, P, S = b.k, b.P, b.S
    k.box(-.20, -.20, 0, .20, .20, .12, P.slate, .03)
    k.cyl(0, 0, .12, 2.75, .035, P.white, 8)
    for t in (0, 180):
        with k.at(yaw=t):
            k.cyl_y(0, -.045, 2.42, .30, .045, P.white, S['bay%d' % n], 24)
            k.pane(-.24, 1.18, .24, 1.62, -.04, S.timetable, 0.)
    k.box(-.27, -.036, 1.15, .27, .036, 1.65, P.green, .01)


def rotary(b):
    k, P, S, L, G, m, c = b.k, b.P, b.S, b.L, b.G, b.m, b.c
    with k.part('公交总站'):
        # 雨棚沿外缘：西边直段 → 弧 → 南边直段。路径走向让车道在右侧
        p = [(36, 21.4)] + arc(19, 32, 10.6, 270, 180, 9) + [(8.4, 65)]
        canopy(b, p, 1.9, -1.35, [(35, 21.4), (30.4, 21.4), (25.8, 21.4), (21.2, 21.4), (11.5, 24.5), (8.4, 32), (8.4, 37.2), (8.4, 42.4), (8.4, 47.6), (8.4, 52.8), (8.4, 58), (8.4, 63.4)])
        for n, (x, y, f) in enumerate(((30.0, 23.0, 'S'), (10.0, 37.4, 'W'), (10.0, 53.6, 'W'))):
            with k.facing(f, x, y, Z):
                bus_stop_pole(b, n + 1)
            c.box(x - .2, y - .2, 0, x + .2, y + .2, 2.6)
        # 棚下长凳（自带），留出轮椅位
        for i, (x, y, f) in enumerate(((23.4, 20.75, 'N'), (32.6, 20.75, 'N'), (7.7, 35.6, 'E'), (7.7, 45, 'E'), (7.7, 50.2, 'E'), (7.7, 60.7, 'E'))):
            with k.facing(f, x, y, Z):
                bench(b, 2.2, .44, .43, True)
                c.box(-1.1, -.22, 0, 1.1, .32, .43)
                L.spot('bus_bench_%d' % (i + 1), 'sit', '公交站长椅', (-.5, 0, .43), (0, -1)) if i in (1, 3, 5) else L.stand((.4, 0, .43), (0, -1), 'sit', ('student', 'adult', 'elder')[i % 3])
        # 时刻总表
        with k.facing('N', 17.2, 20.4, Z):
            for x in (-.92, .92):
                k.box(x - .05, -.05, 0, x + .05, .05, 2.3, P.slate, .012)
            k.sign(-.85, .85, .85, 2.05, -.07, S.busboard, P.white, .14, .02, 0.)
            with k.at(yaw=180): k.pane(-.85, .85, 0, 2.05, -.076, S.po_sakura, 0.); k.pane(0, .85, .85, 2.05, -.076, S.po_read, 0.)      # 背面朝广场，贴两张海报
            k.box(-1.0, -.16, 2.3, 1.0, .16, 2.37, P.green, .02)
            c.box(-1, -.1, 0, 1, .1, 2.3)
            L.spot('bus_board', 'look', '公交时刻表', (0, -1.1, 0), (0, 1))
        L.stand((9.3, 39.8, Z), 'S', 'queue', 'student'); L.stand((9.3, 40.8, Z), 'S', 'queue', 'student'); L.stand((9.3, 54.8, Z), 'S', 'queue', 'adult'); L.stand((9.3, 55.8, Z), 'S', 'queue', 'elder')
        L.stand((27.0, 22.7, Z), 'E', 'queue', 'any'); L.stand((26.0, 22.7, Z), 'E', 'phone', 'any')
        for x, y in ((8.4, 36), (8.4, 48), (8.4, 60), (28, 21.4)):
            L.lamp((x, y, 2.55), '#FFF1D2', 7, 'indoor')
        # 护栏：车道边不该上下客的地方
        with k.part('护栏'):
            for q in (resample(arc(19, 32, 8.35, 196, 254, 6), 1.6), resample(arc(35, 32, 8.35, 286, 344, 6), 1.6)):
                for x, y in q:
                    k.cyl(x, y, Z, Z + .80, .035, P.white, 7, top=False)
                for z in (.42, .80):
                    k.tube([(x, y, Z + z) for x, y in q], .024, P.white, 6)
                c.path(q, .08, 0, 1.1)
        # 安全岛绿化
        isl = rrect(20.3, 33.6, 33.7, 68.2, 3, 5)
        for x0, y0, x1, y1 in ((21.2, 34.6, 32.8, 35.6), (21.2, 66.4, 32.8, 67.4)):
            hedge(b, x0, y0, x1, y1, Z + .05, Z + .82)
        for i, (x, y) in enumerate(((24, 40), (30.2, 44.6), (23.8, 50), (30, 56), (24.4, 61.4))):
            L.prop(('sakura_a', 'tree_green_a', 'sakura_c', 'tree_green_b', 'sakura_b')[i], (x, y, Z + .06), 'W')
        for i, (x, y, rx, ry) in enumerate(((27, 38.2, 3.6, 1.2), (26.8, 64.2, 3.8, 1.1), (30.8, 50.2, 1.3, 2.4), (23.4, 45, 1.2, 2.2), (23.2, 56, 1.2, 2.4))):
            q = [(x + math.cos(t * TAU / 18) * rx, y + math.sin(t * TAU / 18) * ry) for t in range(18)]
            flowers(b, q, Z + .05, (('f_pink', 'f_white'), ('f_yellow', 't_red'), ('f_blue', 'f_white'), ('t_pink', 'f_white'), ('f_pink', 'f_blue'))[i], .5, .4, 60 + i, .0)
        c.box(20.3, 33.6, 0, 33.7, 68.2, .9)
    with k.part('出租车候车处'):
        canopy(b, [(44.9, 45), (44.9, 59)], -1.5, 1.2, [(44.9, 46), (44.9, 50), (44.9, 54), (44.9, 58)], 2.7)
        with k.facing('W', 44.6, 60.6, Z):
            k.box(-.24, -.24, 0, .24, .24, .12, P.slate, .03); k.cyl(0, 0, .12, 2.1, .045, P.white, 8)
            k.box(-.40, -.09, 2.05, .40, .09, 2.85, P.amber, .03)
            k.pane(-.36, 2.09, .36, 2.81, -.094, S.taxi, .5)
            with k.at(yaw=180):
                k.new(); k.pane(-.36, 2.09, .36, 2.81, -.094, S.taxi, .5)
            c.box(-.24, -.24, 0, .24, .24, 2.6)
        with k.facing('W', 45.9, 52, Z):
            bench(b, 2.2, .44, .43, True); c.box(-1.1, -.22, 0, 1.1, .32, .43)
            L.spot('taxi_bench', 'sit', '出租车候车椅', (-.4, 0, .43), (0, -1))
        L.stand((44.0, 56.6, Z), 'N', 'queue', 'adult'); L.stand((44.0, 55.6, Z), 'N', 'phone', 'adult')
        L.spot('taxi_stand', 'talk', '出租车候车处', (44.0, 59.2, Z), 'W'); L.lamp((44.9, 52, 2.5), '#FFF1D2', 7, 'indoor')
    # 车位：路网是右侧通行，环道从西侧口进、逆时针绕、东侧口出，车门都朝外圈站台
    b.bus_bays = [dict(pos=[27., 0., 25.8], yaw=90), dict(pos=[12.8, 0., 41.5], yaw=180), dict(pos=[12.8, 0., 56.7], yaw=180)]
    b.taxi_bays = [dict(pos=[41.55, 0., round(36.5 + i * 6.4 + 2.8, 2)], yaw=0) for i in range(4)]


# ================================================================ 导览图、路牌、零碎
def guide_map(b):
    k, P, S, L, c, m = b.k, b.P, b.S, b.L, b.c, b.m
    with k.part('导览图'), k.facing('E', -9.6, 69.2, Z):
        k.box(-1.95, -.34, 0, 1.95, .34, .16, P.plinth, .03)
        for x in (-1.75, 1.75):
            k.box(x - .09, -.09, .16, x + .09, .09, 3.12, P.navy, .02)
        k.box(-1.70, -.075, .72, 1.70, .075, 2.92, P.white, .02)
        k.pane(-1.56, .775, 1.56, 2.865, -.08, S.map, 0.)
        with k.at(yaw=180):
            k.pane(-1.5, .82, -.5, 2.2, -.08, S.po_coexist, 0.); k.pane(-.42, .82, .50, 2.2, -.08, S.po_sakura, 0.); k.pane(.58, .82, 1.5, 2.2, -.08, S.po_firework, 0.)
            k.pane(-1.5, 2.32, .1, 2.66, -.08, S.w_north, 0.)
        k.loft([[(-2.1, y, z), (2.1, y, z)] for y, z in ((-.52, 3.10), (-.52, 3.16), (0, 3.34), (.40, 3.20), (.40, 3.14))], [P.navy, P.navy, P.navy, P.navy], False, 10)
        k.loft([[(2.1, y, z), (-2.1, y, z)] for y, z in ((-.52, 3.10), (.40, 3.14))], P.lgray, False)
        for s in (-1, 1):
            q = [(s * 2.1, y, z) for y, z in ((-.52, 3.10), (.40, 3.14), (.40, 3.20), (0, 3.34), (-.52, 3.16))]
            k.emit(q if s > 0 else q[::-1], P.navy)
        k.box(-1.5, -.44, 3.06, 1.5, -.36, 3.10, m.lamp, 0)
        c.box(-1.95, -.3, 0, 1.95, .3, 3.2)
        L.spot('city_map', 'board', '镜原市城市导览图', (0, -1.5, 0), (0, 1)); L.stand((1.1, -1.7, 0), (0, 1), 'stand', 'adult'); L.stand((1.9, -1.5, 0), (-.3, 1), 'phone', 'adult')
        L.lamp((0, -.8, 2.8), '#FFF1D2', 5, 'neon')


def signpost(b, x, y, arms, h=3.3):
    """多向路牌：arms = [(文字用的招牌格, 世界方向角)]。"""
    k, P, c = b.k, b.P, b.c
    with k.at(x, y, Z):
        k.lathe([(.2, 0), (.2, .08), (.12, .14), (.055, .2), (.05, h), (.085, h + .03), (.06, h + .12), (0, h + .16)], 0, 0, [P.slate] * 3 + [P.navy] + [P.brass] * 3, 12, 30)
        for i, (sp, a) in enumerate(arms):
            z = h - .36 - i * .36
            with k.at(yaw=a):
                k.box(.07, -.03, z, 1.72, .03, z + .30, P.white, .01)
                k.pane(.10, z + .02, 1.52, z + .28, -.034, sp, 0.)
                with k.at(yaw=180):
                    k.new(); k.pane(-1.52, z + .02, -.10, z + .28, -.034, sp, 0.)
        c.box(-.15, -.15, 0, .15, .15, 3)


def stall(b):
    """站前的花车：轮子、条纹棚、花桶。"""
    k, P, S, F, L, c = b.k, b.P, b.S, b.F, b.L, b.c
    with k.part('花车'), k.facing('E', -21.5, -20.5, Z):
        k.box(-1.2, -.45, .42, 1.2, .45, .95, P.mint, .03, top=P.wood)
        for z in (.50, .72):
            k.box(-1.14, -.465, z, 1.14, -.44, z + .16, P.cream, .008, 'N')
        for x in (-.78, .78):
            for y in (-.5, .5):
                with k.at(x, y, .30):
                    k.lathe_y(0, 0 if y < 0 else 0, 0, [(.30, -.03), (.30, .03), (.25, .03), (.24, -.0), (0, 0)], [P.choco, P.choco, P.choco, P.cream], 16)
                    with k.at(yaw=180):
                        k.lathe_y(0, -.005, 0, [(.30, .025), (.25, .025), (.24, 0.), (0, 0)], [P.choco, P.choco, P.cream], 16)
        for x in (-1.12, 1.12):
            for y in (-.38, .38):
                k.box(x - .03, y - .03, .95, x + .03, y + .03, 2.25 if y > 0 else 2.05, P.wood, .006)
        n = 9
        for i in range(n):                           # 条纹布棚
            x0, x1 = -1.35 + i * 2.7 / n, -1.35 + (i + 1) * 2.7 / n
            sp = P.rose if i % 2 == 0 else P.white
            q = [(-.86, 1.83), (-.84, 2.02), (0, 2.34), (.62, 2.26)]
            k.loft([[(x0, y, z), (x1, y, z)] for y, z in q], sp, False, 30, sway=lambda p: .3 if p[2] < 1.9 else 0.)
            k.loft([[(x1, y + .01, z - (.02 if z > 1.9 else 0)), (x0, y + .01, z - (.02 if z > 1.9 else 0))] for y, z in q], sp, False, 30)
        rng = random.Random(5)
        for i in range(7):
            x = -1.0 + i * .33
            k.cyl(x, -.22 + .28 * (i % 2), .95, 1.18, .10, P[('steel', 'peach', 'sky', 'lemon')[i % 4]], 10, .12)
            for a in (20, 110):
                k.card(x, -.22 + .28 * (i % 2), 1.12, .42, .42, a, F[('t_red', 'f_pink', 'f_yellow', 'f_blue', 't_pink', 'f_white', 't_red')[i]])
        for i, (x, y) in enumerate(((-1.55, -.55), (-1.65, .1), (1.55, -.5), (1.7, .15), (-.4, -.78), (.35, -.8))):
            k.cyl(x, y, 0, .30, .14, P[('silver', 'teal', 'coral', 'silver', 'amber', 'silver')[i]], 12, .17)
            for a in (10, 100):
                k.card(x, y, .22, .52, .5, a + i * 17, F[('f_pink', 't_red', 'f_blue', 't_pink', 'f_yellow', 'f_white')[i]])
        k.box(-.62, -.92, 1.80, .62, -.875, 2.06, P.cream, .01)
        k.text('花时间', .2, .02, P.maroon, P.maroon, 0, 1.83, -.92)
        c.box(-1.25, -.55, 0, 1.25, .55, 2.0)
        L.spot('flower_stall', 'stall', '花车「花时间」', (0, -1.7, 0), (0, 1)); L.stand((.2, .95, 0), (0, -1), 'work', 'staff'); L.stand((-1.0, -1.6, 0), (.1, 1), 'stand', 'adult')


def market(b):
    """春日市集：西口南边三顶条纹帐篷，卖旧书、手作、果酱。"""
    k, P, F, L, c = b.k, b.P, b.F, b.L, b.c
    rng = random.Random(12)
    X, HX, T = (-38.2, -33.4, -28.6), 1.46, .81
    Y = -11.4
    gay = [P[n] for n in ('coral', 'sky', 'lemon', 'mint', 'lilac', 'peach', 'cobalt', 'rose', 'teal', 'amber')]

    def tent(sp, cloth, band, name):
        for x in (-1.34, 1.34):
            for y in (-1., 1.):
                k.box(x - .035, y - .035, .04, x + .035, y + .035, 2.46, P.white, .008, 'TB'); k.box(x - .11, y - .11, 0, x + .11, y + .11, .05, P.slate, .012, 'B')
                c.box(x - .06, y - .06, 0, x + .06, y + .06, 2.2)
            k.bar([(x, -1., 2.44), (x, 0, 2.925), (x, 1., 2.44)], .045, .045, P.white); k.bar([(x, -1., 2.40), (x, 1., 2.40)], .04, .04, P.white)
        for y in (-1., 1.):
            k.bar([(-1.34, y, 2.40), (1.34, y, 2.40)], .04, .04, P.white)
        q = [(-1.20, 2.13), (-1.17, 2.44), (0, 2.98), (1.17, 2.44), (1.20, 2.13)]
        u = [(y * .984, z - .022) for y, z in q]
        ring = lambda x: [(x, y, z) for y, z in q + u[::-1]]
        for i in range(8):
            x0, x1 = -HX + i * HX / 4, -HX + (i + 1) * HX / 4
            k.loft([ring(x1), ring(x0)], sp if i % 2 == 0 else P.white, True, 30, sway=lambda p: .22 if p[2] < 2.3 else 0.)
        k.new()
        for x, s, m in ((-HX, -1, sp), (HX, 1, P.white)):
            for j in range(4):
                e = [(x, *q[j + 1]), (x, *q[j]), (x, *u[j]), (x, *u[j + 1])]
                k.emit(e if s > 0 else e[::-1], m, nrm=(float(s), 0., 0.))
        k.box(-1.28, -.98, T - .04, 1.28, -.12, T, P.wood, .01)                       # 桌面和垂下来的桌布
        r = rect(-1.25, -.95, 1.25, -.15)
        k.sweep(r, [(.055, .08), (.012, T - .035)], cloth, True); k.sweep(r, [(.039, .50), (.027, .70)], band, True)
        k.box(-.60, -1.262, 2.08, .60, -1.186, 2.38, P.cream, .012)
        w = k.text(name, .20, .02, P.maroon, P.maroon, 0, 2.13, -1.262, gap=.05)
        c.box(-1.28, -.98, 0, 1.28, -.12, 1.0)
    with k.part('春日市集'):
        with k.facing('N', X[0], Y, Z):              # 旧书
            tent(P.sky, P.cream, P.sky, '旧书摊')
            for i, (x, y, h) in enumerate(((-.92, -.62, .15), (-.30, -.70, .12), (.34, -.62, .15), (.96, -.72, .12))):
                k.box(x - .27, y - .17, T, x + .27, y + .17, T + h, P.lwood, .01, 'B')
                for j in range(10):
                    v = x - .235 + j * .048
                    k.box(v, y - .135, T + h - .005, v + .039, y + .135 - rng.random() * .04, T + h + .05 + rng.random() * .07, gay[rng.randrange(10)], 0, 'B')
            for x, y, n in ((-.62, -.28, 5), (.05, -.30, 7), (.66, -.27, 4)):
                for j in range(n):
                    with k.at(x, y, T + j * .034, rng.uniform(-14, 14)): k.box(-.10, -.075, 0, .10, .075, .0335, gay[rng.randrange(10)], 0, 'B', sides=None)
            L.spot('market_books', 'stall', '春日市集 旧书摊', (0, -1.8, 0), (0, 1)); L.stand((.2, .35, 0), (0, -1), 'work', 'elder'); L.stand((-.8, -1.5, 0), (0, 1), 'stand', 'student'); L.stand((.75, -1.6, 0), (-.1, 1), 'lean', 'student')
        with k.facing('N', X[1], Y, Z):              # 手作
            tent(P.rose, P.white, P.rose, '手作铺')
            k.bar([(-1.34, .97, 1.92), (1.34, .97, 1.92)], .03, .03, P.lwood); c.box(-1.3, .92, 0, 1.3, 1.02, 2.)
            for i in range(5):                       # 布袋挂在后杆上
                x = -.92 + i * .46
                k.box(x - .17, .945, 1.22 + .05 * (i % 2), x + .17, .995, 1.62, gay[(i * 3) % 10], .012, sway=lambda p: .2)
                for s in (-1, 1): k.bar([(x + s * .09, .97, 1.61), (x + s * .04, .97, 1.93)], .018, .012, P.cream)
            for i in range(7):                       # 陶杯
                k.cyl(-1.12 + i * .15, -.80 + .13 * (i % 2), T, T + .10, .044, (P.cream, P.aqua, P.peach, P.sky)[i % 4], 8, .05)
            for i, (x, s) in enumerate(((.16, 1.), (.42, .82), (.66, 1.08), (.92, .9))):          # 布偶
                with k.at(x, -.74 + .1 * (i % 2), T, (i * 37) % 30 - 15):
                    m = (P.white, P.peach, P.sky, P.lilac)[i]
                    k.lathe([(.075 * s, 0), (.095 * s, .07 * s), (.060 * s, .13 * s), (.082 * s, .19 * s), (.055 * s, .26 * s), (0, .28 * s)], 0, 0, m, 9, 60)
                    for e in (-1, 1): k.lathe([(.026 * s, .23 * s), (.022 * s, .31 * s), (0, .34 * s)], e * .045 * s, 0, m, 6, 60)
            for i, x in enumerate((-.9, -.55, -.2)):
                k.cyl(x, -.36, T, T + .15, .045, (P.teal, P.white, P.coral)[i], 8, .06)
                for a in (20, 110): k.card(x, -.36, T + .12, .30, .30, a, F[('f_yellow', 't_pink', 'f_blue')[i]])
            k.box(.30, -.42, T, 1.08, -.20, T + .06, P.lwood, .01, 'B')
            for i in range(5): k.box(.34 + i * .148, -.39, T + .055, .44 + i * .148, -.23, T + .085, gay[(i * 7 + 2) % 10], .008, 'B')
            L.spot('market_craft', 'stall', '春日市集 手作铺', (0, -1.8, 0), (0, 1)); L.stand((-.3, .35, 0), (0, -1), 'work', 'adult'); L.stand((.7, -1.5, 0), (-.2, 1), 'chat', 'student')
        with k.facing('N', X[2], Y, Z):              # 果酱
            tent(P.mint, P.lemon, P.white, '果酱屋')
            for i, (y0, h) in enumerate(((-.92, .0), (-.74, .13), (-.56, .26))):
                if h: k.box(-1.16, y0, T, .10, y0 + .18, T + h, P.lwood, .008, 'B')
                for j in range(7):
                    x, m = -1.06 + j * .175, (P.red, P.amber, P.pink, P.orange, P.purple)[(j // 2 + i) % 5]
                    k.cyl(x, y0 + .09, T + h, T + h + .10, .052, m, 8); k.cyl(x, y0 + .09, T + h + .10, T + h + .128, .056, (P.white, P.cream, P.mint)[i], 8)
            for x, m in ((.42, P.orange), (.92, P.coral)):
                k.lathe([(.15, T), (.20, T + .12), (.21, T + .14), (.19, T + .14), (.16, T + .06), (0, T + .06)], x, -.66, P.wicker, 12, 40)
                for a in range(6):
                    q = (.10 * math.cos(a * 1.257), .10 * math.sin(a * 1.257), .13) if a < 5 else (0, 0, .19)
                    k.lathe([(0, q[2] - .062), (.054, q[2] - .031), (.062, q[2]), (.044, q[2] + .044), (0, q[2] + .062)], x + q[0], -.66 + q[1], m, 7, 60, z=T)
            for i in range(4): k.box(.34 + i * .20, -.38, T, .49 + i * .20, -.26, T + .085, (P.amber, P.bronze)[i % 2], .03, 'B')
            L.spot('market_jam', 'stall', '春日市集 果酱屋', (0, -1.8, 0), (0, 1)); L.stand((.2, .35, 0), (0, -1), 'work', 'adult'); L.stand((-.7, -1.55, 0), (.1, 1), 'stand', 'adult'); L.stand((.5, -1.6, 0), (0, 1), 'stand', 'child')
        for i in range(2):                           # 帐篷之间的三角旗
            a, d = X[i] + HX - .01, X[i + 1] - X[i] - 2 * HX + .02
            f = lambda t: (a + d * t, Y, Z + 2.95 - 1.1 * t * (1 - t))
            k.tube([f(t / 6) for t in range(7)], .010, P.white, 4)
            for t in range(6):
                p, q = f((t + .12) / 6), f((t + .88) / 6)
                e = ((p[0] + q[0]) / 2, Y, min(p[2], q[2]) - .24)
                for s in (-1, 1):
                    o = [(v[0], v[1] + s * .004, v[2]) for v in ((p, e, q) if s < 0 else (q, e, p))]
                    k.new(); k.emit(o, gay[(t * 3 + i) % 10], nrm=(0., float(s), 0.), sway=[0., .5, 0.])
    L.prop('crates', (-40.6, -12.2, Z), 'N'); L.prop('boxes', (-26.0, -12.4, Z), 'E'); L.prop('a_board', (-30.9, -9.4, Z), 'N')


def edges(b):
    """北边界绿篱、西北角、东边界栏杆、口袋公园。"""
    k, P, G, S, L, c, T, F, m = b.k, b.P, b.G, b.S, b.L, b.c, b.T, b.F, b.m
    with k.part('边界绿化'):
        for x0, x1 in ((-43.6, -30.4), (-28.6, -12.4)):           # 北边：矮墙 + 绿篱，中间留一个缝
            k.sweep(rrect(x0, 71.3, x1, 72.6, .25, 2), [(0, Z - .04), (0, Z + .38), (-.03, Z + .42), (-.14, Z + .42), (-.14, Z + .3)], [T.bluep, P.offwhite, P.offwhite, P.offwhite], True)
            hedge(b, x0 + .15, 71.45, x1 - .15, 72.45, Z + .3, Z + .95); k.new(); k.emit([(x, y, Z + .36) for x, y in rect(x0 + .1, 71.4, x1 - .1, 72.5)], P.soil)
            c.box(x0, 71.3, 0, x1, 72.6, 1.2)
        x0, x1 = 49.6, 59.6
        for x0, x1 in ((49.6, 59.6), (64.0, 72.4)):
            hedge(b, x0, 71.6, x1, 72.5, Z, Z + .9)
            c.box(x0, 71.6, 0, x1, 72.5, 1.2)
    def rail(p, h=1.1, z=Z):
        """河边栏杆：白立柱、天蓝横杆。"""
        q = resample(p, 2.)
        for x, y in q:
            k.box(x - .04, y - .04, z, x + .04, y + .04, z + h, P.white, .01, 'B'); k.box(x - .055, y - .055, z + h, x + .055, y + .055, z + h + .05, P.sky, .012, 'B')
        for t, r in ((h - .06, .032), (h * .62, .016), (h * .40, .016), (h * .18, .016)):
            k.tube([(x, y, z + t) for x, y in p], r, P.white, 6)
        c.path(p, .1, 0, 2.2)
    with k.part('栏杆'):
        rail([(71.95, 40.12), (72.6, 40.12), (72.6, 72.94)]); rail([(72.6, -59.94), (72.6, -28.12), (71.95, -28.12)])        # 两头拐到百货的墙上，楼背后那条窄缝进不去
    with k.part('口袋公园'):
        for i, (x, y) in enumerate(((52.6, 49), (69, 47.6), (69.4, 60.4), (55, 66), (67.4, 68.2))):
            L.prop(('tree_green_a', 'sakura_b', 'tree_green_b', 'sakura_c', 'ginkgo')[i], (x, y, Z + .05), 'W')
        for x, y, f, i in ((64.6, 50.4, 'N', 1), (68.2, 54, 'W', 2)):
            with k.facing(f, x, y, Z):
                bench(b, 1.8, .46, .43, True); c.box(-.9, -.23, 0, .9, .33, .43)
                L.spot('park_bench_%d' % i, 'sit', '口袋公园的长椅', (0, 0, .43), (0, -1)); L.stand((.55, 0, .43), (0, -1), 'sit', 'elder')
        k.lathe([(.62, Z), (.62, Z + .08), (.5, Z + .12), (.20, Z + .30), (.14, Z + .62), (.20, Z + .78), (.52, Z + .88), (.55, Z + .93), (.50, Z + .95), (.40, Z + .90), (0, Z + .88)], 64.6, 54, [P.stone] * 9 + [m.water], 18, 30)
        c.prism(circle(64.6, 54, .6, 8), 0, 1.1)
        L.spot('birdbath', 'look', '鸟浴盆', (63.2, 54.6, Z), (1, -.4)); L.spot('cat_park', 'cat', '口袋公园的猫', (57.6, 64.8, Z), 'S')
        for i, (x, y) in enumerate(((50.6, 53), (56.6, 51.6), (61.6, 47.2), (57.2, 47.4), (70.6, 65), (66, 64.4))):
            L.prop('bush_round' if i % 2 else 'flowers_a', (x, y, Z + .05), 'S')
        for q in ([(52, 62), (55.6, 63), (56, 69), (51.6, 69.4)], [(61.8, 45.6), (71, 45.6), (71, 46.6), (61.8, 46.6)]):
            flowers(b, q, Z + .05, ('f_pink', 'f_white', 'f_blue'), .5, .4, int(q[0][0]))
        L.prop('vending_a', (48.0, 62.6, Z), 'W'); L.prop('vending_b', (48.0, 63.9, Z), 'W'); L.prop('bins', (48.1, 65.3, Z), 'W'); L.prop('lamp_retro', (60.4, 50.4, Z), 'W'); L.prop('lamp_retro', (58.6, 69.6, Z), 'S')
        L.spot('vending_park', 'shop', '自动贩卖机', (46.8, 63.2, Z), 'E')
    with k.part('西北角'):
        for i, (x, y) in enumerate(((-68.6, 61), (-66.4, 69), (-51, 68.6), (-49.4, 61))):
            L.prop(('tree_green_b', 'sakura_a', 'sakura_b', 'tree_green_a')[i], (x, y, Z + .05), 'E')
        for i, y in enumerate((58.6, 62.6, 66.6)):
            L.prop('bike_rack', (-56.6, y, Z), 'W'); L.prop('bike_a' if i % 2 else 'bike_b', (-56.7, y - .7, Z), 'W'); L.prop('bike_b' if i % 2 else 'bike_a', (-56.7, y + .5, Z), 'W')
        # 石碑「站前广场」
        with k.facing('N', -27.2 - 2.3, 70.4, Z):
            k.prism(smooth([(-1.55, -.28), (1.45, -.30), (1.62, .1), (1.3, .34), (-1.4, .32), (-1.66, .05)], 3), 0, 1.02, P.stone, P.offwhite, .05)
            k.text('镜原站前广场', .30, .03, P.navy, P.navy, 0, .40, -.33, gap=.05)
            c.box(-1.6, -.3, 0, 1.6, .33, 1.1)


def scatter(b):
    """广场上的公共道具、出生点、站位。"""
    L, k = b.L, b.k
    P = L.prop
    with k.part('路牌'): signpost(b, -8.6, 24.8, [(b.S.w_bus, 0), (b.S.w_gate, -90), (b.S.w_taxi, 8), (b.S.w_ticket, -82)])
    for i, (x, y) in enumerate(((-14, 40.6), (-13.4, 57), (-24, 60.6), (-31, 63.4))):          # 草坪一
        P(('sakura_c', 'sakura_a', 'tree_green_a', 'sakura_b')[i], (x, y, Z + .1), 'E')
    for i, (x, y) in enumerate(((-39, 31), (-29, 30.6), (-39, 42), (-39.4, 52))):               # 草坪二
        P(('tree_green_b', 'sakura_a', 'sakura_c', 'tree_green_a')[i], (x, y, Z + .1), 'E')
    for x, y in ((-20.4, 49.4), (-27.2, 58.6), (-33.4, 47.4), (-24.8, 36)):
        P('bush_round', (x, y, Z + .1), 'S')
    for i, (x, y, d) in enumerate(((-21.4, 40.8, (1, .7)), (-30.6, 52.8, (1, .7)), (-26.6, 48.6, (-1, -.7)))):
        P('bench_wood', (x + (.9 if i == 2 else 0), y, Z), d)
    L.spot('lawn_bench', 'sit', '草坪边的长椅', (-21.4, 40.8, Z + .43), (1, .7)); L.stand((-30.6, 52.8, Z + .43), (1, .7), 'sit', 'student')
    for x, y, d in ((-5.9, 32.4, 'E'), (5.9, 32.4, 'W'), (-5.9, 47.6, 'E'), (5.9, 47.6, 'W'), (-5.9, 62, 'E'), (5.9, 62, 'W'), (-17.8, 13.4, 'E'), (-19.2, -6.0, 'E'), (18.6, -4.4, 'W'), (12, -36.2, 'N'), (-12, -36.2, 'N'),
                    (-40, 8.4, 'S'), (-58, 8.6, 'S'), (-40, -8.4, 'N'), (40.6, -30.4, 'N'), (40.4, 13.2, 'W'), (-40, -30, 'E'), (36.5, -14.8, 'E')):
        P('lamp_street', (x, y, Z), d)
    L.spot('wifi_station', 'wifi', '站前信标', (-31.5, -22, Z), 'E')
    P('mailbox', (-14.6, -39.8, Z), 'N'); P('phone_booth', (-17.2, -40.2, Z), 'N'); L.spot('phone_booth', 'phone', '电话亭', (-17.2, -38.8, Z), 'S'); P('bins', (13.6, -40, Z), 'N')
    P('notice_board', (-20.4, -40.2, Z), 'N'); L.spot('notice', 'board', '站前公告栏', (-20.4, -38.9, Z), 'S')
    P('vending_a', (18.0, -40.4, Z), 'N'); P('vending_b', (19.3, -40.4, Z), 'N'); P('gacha', (21.2, -40.3, Z), 'N'); L.spot('gacha_station', 'look', '扭蛋机', (21.2, -39.2, Z), 'S')
    for i in range(4):
        P('bike_rack', (28.4 + i * 3.1, -40.8, Z), 'N')
        P('bike_a' if i % 2 else 'bike_b', (27.8 + i * 3.1, -40.7, Z), 'N')
        if i != 2: P('bike_b' if i % 2 else 'bike_a', (28.9 + i * 3.1, -40.7, Z), 'N')
    for x in (-11.1, -8.6, -6.1, -3.6, 3.6, 6.1): P('bollard', (x, 72.4, Z), 'N')              # 中间 7 米不设柱，斑马线上路网那边另有两根
    for y in (-6.1, -3.6, 3.6, 6.1): P('bollard', (-72.4, y, Z), 'W')
    P('parasol_set', (31.6, -5.6, Z), 'W'); P('parasol_set', (28.4, -9.8, Z), 'W'); P('parasol_set', (23.8, -14.6, Z), 'W'); P('a_board', (30.6, -3.2, Z), 'W')
    L.stand((25.2, -6.0, Z), (1, -.3), 'chat', 'adult'); L.stand((26.3, -6.3, Z), (-1, .3), 'chat', 'adult'); L.stand((26.5, -12.4, Z), (-.6, -.5), 'phone', 'student')
    P('planter', (-14.6, 9.6, Z), 'E')
    P('fountain_drink', (-20.4, 9.2, Z), 'S'); P('bench_stone', (-24, 9.6, Z), 'S'); P('bench_stone', (-32, 9.6, Z), 'S')
    L.spot('stone_bench', 'sit', '石凳', (-24, 9.6, Z + .45), 'S')
    L.d['spawns'] += [dict(id='from_shopping', pos=[-68., Z, 0.], yaw=90), dict(id='from_riverside', pos=[0., Z, 68.], yaw=180), dict(id='station_exit', pos=[0., Z, -37.], yaw=0), dict(id='platform', pos=[0., 1.4, -63.5], yaw=0)]
    for p, d, q, w in (((-2.2, 52, Z), 'S', 'stand', 'student'), ((-1.4, 52.6, Z), 'S', 'chat', 'student'), ((-34, -3.6, Z), 'E', 'stand', 'adult'), ((-33.2, -2.8, Z), 'S', 'chat', 'student'), ((-34.0, -2.2, Z), (1, -1), 'chat', 'student'),
                       ((10, -30.5, Z), 'S', 'phone', 'adult'), ((-9, -30, Z), 'N', 'stand', 'adult'), ((-24, -9.4, Z), 'E', 'phone', 'student'), ((19.8, 14, Z), 'S', 'stand', 'elder'), ((-26.5, 21, Z), 'E', 'chat', 'elder'), ((-25.6, 21, Z), 'W', 'chat', 'elder'),
                       ((-20.4, -38.6, Z), 'S', 'stand', 'elder'), ((33.4, 4.2, Z), 'E', 'phone', 'adult')):
        L.stand(p, d, q, w)
    L.spot('info_talk', 'talk', '举着小旗的导游', (-10.6, -26, Z), 'N'); L.spot('item_plaza', 'item', '花坛边的闪光', (-15.4, 19.2, Z), 'E'); L.spot('cat_plaza', 'cat', '晒太阳的猫', (-26, 24.6, Z), 'S')
    L.sound('street', (28, 50, 1), 26); L.sound('street', (0, 72, 1), 25); L.sound('park', (-26, 46, 1), 20); L.sound('park', (62, 56, 1), 14)
    L.d['areas'] += [dict(name='站前广场', center=[0, 6], size=[92, 60]), dict(name='公交总站', center=[27, 47], size=[40, 52]), dict(name='站前草坪', center=[-26, 46], size=[36, 42]), dict(name='口袋公园', center=[60, 57], size=[26, 32])]


def walk(b):
    """路人路网。线到两侧障碍的净宽由 verify.py 逐条量，不够就挪节点或改宽度。"""
    N = {}
    for key, x, y in (('north', 0, 73), ('n1', 0, 56.3), ('n2', 0, 39), ('n3', 0, 27.4), ('west', -73, 0), ('w1', -56, 0), ('w2', -40, 0), ('w3', -23, 0),
                      ('rn', 0, 23.6), ('rne', 12.4, 18.4), ('re', 17.6, 6), ('rse', 12.4, -6.4), ('rs', 0, -11.6), ('rsw', -12.4, -6.4), ('rw', -17.6, 6), ('rnw', -12.4, 18.4),
                      ('s0', 0, -24), ('s1', 0, -37.6), ('do_e', 2.9, -40.4), ('do_w', -2.9, -40.4), ('di_e', 2.9, -44.6), ('di_w', -2.9, -44.6), ('hall', 0, -47.4), ('hall_e', 12.6, -51.3), ('hall_w', -13.2, -51.2),
                      ('g_in', -2.55, -51.4), ('g_out', -2.55, -55.7), ('st_b', 0, -57.2), ('bus1', 26.6, 19.0), ('bus2', 9.9, 39), ('bus3', 9.9, 56.3),
                      ('store', 43.6, 6), ('st_s', 43.6, -16), ('st_n', 43.6, 22), ('taxi', 45, 36), ('taxi2', 48, 45), ('park1', 48.4, 58), ('park2', 57, 58), ('park3', 61.8, 71),
                      ('se', 26, -26), ('se2', 43.2, -34), ('se3', 43.2, -43.4), ('se4', 24.6, -43.4), ('se5', 10.8, -42), ('rv1', 51, -32.2), ('rv2', 67.2, -32.2), ('rv3', 67.2, -42.9), ('rv4', 51, -42.9), ('sw', -25, -29.6), ('sw3', -41.6, -41.6), ('sw4', -26, -43.2), ('sw5', -10.8, -42), ('stall', -17.6, -21),
                      ('path1', -12.4, 27.6), ('path1b', -18.6, 33.6), ('path2', -28.2, 45), ('path2b', -35.2, 54), ('path3', -41.6, 63.4), ('nw', -45, 69), ('of0', -43.3, 56), ('of', -43.3, 33), ('of1', -40.5, 19), ('of2', -40.6, 12), ('of3', -42, 8.4),
                      ('diner', -43.2, -10), ('dn1', -41.8, -17), ('dn2', -41.8, -28)):
        N[key] = b.L.node(x, y, Z)
    for key, x, y in (('stair', 0, -61), ('pf', 0, -63.4), ('pf_x', 4, -66.5), ('pf_c', 4, -69.4), ('pf_e', 24, -69.4), ('pf_w', -22, -69.4), ('pf_e2', 48, -69.4), ('pf_w2', -48, -69.4)):
        N[key] = b.L.node(x, y, 1.4)
    for a, c, w in (('north', 'n1', 6), ('n1', 'n2', 6), ('n2', 'n3', 6), ('n3', 'rn', 6), ('west', 'w1', 6), ('w1', 'w2', 6), ('w2', 'w3', 6), ('w3', 'rw', 4),
                    ('rn', 'rnw', 2.6), ('rnw', 'rw', 2), ('rw', 'rsw', 2.6), ('rsw', 'rs', 2.6), ('rs', 'rse', 2.6), ('rse', 're', 2.6), ('re', 'rne', 2.6), ('rne', 'rn', 2.6),
                    ('rs', 's0', 6), ('s0', 's1', 6), ('s1', 'do_e', 2.6), ('s1', 'do_w', 2.6), ('do_e', 'di_e', 2.6), ('do_w', 'di_w', 2.6), ('di_e', 'hall', 2.6), ('di_w', 'hall', 2.6), ('hall', 'hall_e', 2.4), ('hall', 'hall_w', 2.4),
                    ('hall', 'g_in', 2.4), ('g_in', 'g_out', 1), ('g_out', 'st_b', 2), ('st_b', 'stair', 4), ('stair', 'pf', 4), ('pf', 'pf_x', 3), ('pf_x', 'pf_c', 3), ('pf_c', 'pf_e', 2.4), ('pf_c', 'pf_w', 2.4), ('pf_e', 'pf_e2', 2.4), ('pf_w', 'pf_w2', 2.4),
                    ('rne', 'bus1', 3), ('n2', 'bus2', 2.4), ('n1', 'bus3', 2.4), ('re', 'store', 6), ('store', 'st_s', 3), ('store', 'st_n', 3), ('st_n', 'taxi', 2.4), ('taxi', 'taxi2', 2), ('taxi2', 'park1', 2), ('park1', 'park2', 2.4), ('park2', 'park3', 2.4),
                    ('s1', 'se', 4), ('se', 'se2', 4), ('se2', 'st_s', 3), ('se', 'rse', 4), ('se2', 'se3', 3), ('se2', 'rv1', 2.4), ('rv1', 'rv2', 2.4), ('rv2', 'rv3', 2.4), ('rv3', 'rv4', 2.4), ('rv4', 'se3', 2.4), ('se3', 'se4', 2.4), ('se4', 'se5', 2.4), ('se5', 's1', 2.4), ('s1', 'sw', 3.6), ('sw', 'stall', 3), ('stall', 'rsw', 3),
                    ('n3', 'path1', 3), ('rnw', 'path1', 3), ('path1', 'path1b', 2.4), ('path1b', 'path2', 3), ('path2', 'path2b', 3), ('path2b', 'path3', 3), ('path3', 'nw', 3), ('nw', 'of0', 2.4), ('of0', 'of', 2.4), ('of', 'of1', 2.4), ('of1', 'of2', 2.4), ('of2', 'of3', 2.4), ('of3', 'w2', 3),
                    ('w2', 'diner', 3), ('diner', 'dn1', 2.4), ('dn1', 'dn2', 2.4), ('dn2', 'sw', 3), ('dn2', 'sw3', 2.4), ('sw3', 'sw4', 2.4), ('sw4', 'sw5', 2.4), ('sw5', 's1', 2.4)):
        b.L.edge(N[a], N[c], w)


def build(b):
    mirror_ring(b); planters(b); banners(b); rotary(b); guide_map(b); stall(b); market(b); edges(b); scatter(b); walk(b)
    ground(b)                                        # 放在最后：要先知道花坛都摆在哪
