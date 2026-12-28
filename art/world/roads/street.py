"""街道设施：信号灯杆、路牌、标志、消防栓、箱体、树池、井盖、电线。

每个函数在局部坐标里建一件，正面朝 -y，原点在落地点。w.k 是可见模型，w.c 是碰撞体。
"""
import math
from contextlib import contextmanager

import numpy as np

from kit import Kit, ngon, rrect, rtri


class World:
    def __init__(self, atlas, seed=7):
        self.k, self.c = Kit(atlas), Kit(atlas)
        self.rng = np.random.default_rng(seed)
        self.notes = []          # 件数统计

    @contextmanager
    def item(self, x, y, z=0.12, rot=0.0, tag=None, name=None, flat=False):
        b = float(self.rng.random())
        with self.k.item(x, y, z, rot, tag, b), self.c.item(x, y, z, rot):
            if flat:             # 贴地的薄件不加接地暗角
                self.k.base = None
            if name:
                p = self.k.M[:3, 3]
                self.notes.append((name, round(float(p[0]), 3), round(float(p[1]), 3), round(float(p[2]), 3), rot))
            yield self

    @contextmanager
    def at(self, x=0.0, y=0.0, z=0.0, rot=0.0, rx=0.0, ry=0.0):
        with self.k.at(x, y, z, rot, rx, ry), self.c.at(x, y, z, rot, rx, ry):
            yield self

    @contextmanager
    def frame(self, fr):
        with self.k.frame(fr), self.c.frame(fr):
            yield self

    def box(self, w, d, h, cx=0.0, cy=0.0, cz=0.0):
        """碰撞盒（没有底面）。"""
        self.c.box(cx, cy, cz, w, d, h, sw=(0, 0, 1, 1), bev=0, skip=('-z',), mat='col')

    def pole(self, r, h, x=0.0, y=0.0, z=0.0, n=6):
        with self.c.at(x, y, z):
            self.c.lathe([(r, 0), (r, h)], n, (0, 0, 1, 1), 'col', caps=(False, True))


# ================================================================ 贴地件
def plate_flat(w, sx, sy, rect, z=.008, mat='M_detail', R=1.0):
    k = w.k
    a, b = sx / 2, sy / 2
    e = .012
    k.quad([(-a, -b, z), (a, -b, z), (a, b, z), (-a, b, z)], rect, mat, R=[R] * 4)
    u0, v0, u1, v1 = rect
    s = (u0 + (u1 - u0) * .02, v0 + (v1 - v0) * .02)
    for p, q in (((-a, -b), (a, -b)), ((a, -b), (a, b)), ((a, b), (-a, b)), ((-a, b), (-a, -b))):
        o = lambda t: (t[0] + math.copysign(e, t[0]), t[1] + math.copysign(e, t[1]))
        P, Q = o(p), o(q)
        k.quads([(P[0], P[1], 0), (Q[0], Q[1], 0), (q[0], q[1], z), (p[0], p[1], z)], [[0, 1, 2, 3]], [[s] * 4], mat, R=[[.75, .75, 1, 1]], ao=False, th=1.0)


def manhole(w, kind='mh_rain', r=.37):
    rc = w.k.rect(kind, 'detail')
    n = 16
    ang = [2 * math.pi * i / n for i in range(n)]
    V = [(r * math.cos(a), r * math.sin(a), .009) for a in ang] + [((r + .016) * math.cos(a), (r + .016) * math.sin(a), 0) for a in ang]
    uv = lambda i: (rc[0] + (rc[2] - rc[0]) * (.5 + .497 * math.cos(ang[i])), rc[1] + (rc[3] - rc[1]) * (.5 + .497 * math.sin(ang[i])))
    F = [(0, i, i + 1) for i in range(1, n - 1)]
    w.k.add(V, F, [[uv(j) for j in f] for f in F], 'M_detail', ao=False, th=1.0)
    Q = [[n + i, n + (i + 1) % n, (i + 1) % n, i] for i in range(n)]
    w.k.quads(V, Q, [[uv(i), uv((i + 1) % n), uv((i + 1) % n), uv(i)] for i in range(n)], 'M_detail', R=[[.75, .75, 1, 1]] * n, ao=False, th=1.0)


def drain(w):
    """雨水篦子：铸铁框，嵌在平石上。局部 x 沿路。"""
    plate_flat(w, .75, .40, w.k.rect('drain', 'detail'), .010)


def cover(w, kind, s=.6):
    plate_flat(w, s, s, w.k.rect(kind, 'detail'), .007)


def tree_pit(w, kind='tg_iron', tufts=0):
    """树池：花岗岩围边高 4.5 厘米，里面是盖板。"""
    k = w.k
    h, a, b, e = .045, .45, .365, .012
    prof = [(a, -.005, 0.0, .62), (a, h - e, .34, .95), (a - e, h, .46, 1), (b + e, h, .85, 1), (b, h - e, .9, .9), (b, .015, 1.0, .58)]
    u0, v0, u1, v1 = k.rect('curb', 'trim')
    off = float(w.rng.random())
    for side in range(4):
        with k.at(rot=90 * side):
            for (r0, z0, t0, R0), (r1, z1, t1, R1) in zip(prof[:-1], prof[1:]):
                P = [(-r0, -r0, z0), (r0, -r0, z0), (r1, -r1, z1), (-r1, -r1, z1)]
                f = lambda t: v1 - (v1 - v0) * t
                o = off + side * .1
                k.quads(P, [[0, 1, 2, 3]], [[(o - r0 / 10, f(t0)), (o + r0 / 10, f(t0)), (o + r1 / 10, f(t1)), (o - r1 / 10, f(t1))]], 'M_trim', R=[[R0, R0, R1, R1]], ao=False, th=1.0)
    rc = k.rect(kind, 'detail')
    k.quad([(-b, -b, .015), (b, -b, .015), (b, b, .015), (-b, b, .015)], rc, 'M_detail', R=[.82] * 4)
    for i in range(tufts):
        an = w.rng.uniform(0, 360)
        q = w.rng.uniform(.22, .30)
        with k.at(q * math.cos(math.radians(an)), q * math.sin(math.radians(an)), .012, w.rng.uniform(0, 180)):
            tuft(w, ('tuft_a', 'tuft_b', 'tuft_c')[int(w.rng.integers(3))], w.rng.uniform(.20, .30))


def tuft(w, kind, h=.25):
    rc = w.k.rect(kind, 'cut')
    x = h * .62
    for rot in (0, 90):
        with w.k.at(rot=rot):
            w.k.card([(-x, 0, 0), (x, 0, 0), (x, 0, h), (-x, 0, h)], rc, G=[0, 0, .55, .55], R=[.75, .75, 1, 1])


def petals(w, kind, sx, sy, z=.006):
    rc = w.k.rect(kind, 'cut')
    w.k.card([(-sx / 2, -sy / 2, z), (sx / 2, -sy / 2, z), (sx / 2, sy / 2, z), (-sx / 2, sy / 2, z)], rc)


# ================================================================ 杆件通用
def flange(w, r=.11, sw='slate', bolts=4):
    """落地法兰盘。"""
    k = w.k
    k.lathe([(r, 0), (r, .022)], 10, sw, caps=(False, True))
    for i in range(bolts):
        a = math.radians(45 + 360 * i / bolts)
        k.box((r - .032) * math.cos(a), (r - .032) * math.sin(a), .02, .024, .024, .018, 'metal_l', 0, skip=('-z',))


def clamp(w, z, r, sw='gray_d', y=-.05):
    """抱箍：包住杆的一道扁箍，前面顶住牌子。"""
    y0, y1 = y, r + .012
    w.k.box(0, (y0 + y1) / 2, z - .018, 2 * r + .026, y1 - y0, .036, sw, 0)


SHAPES = {
    'circle': lambda s: ngon(s / 2, 22),
    'tri': lambda s: rtri(s, .045),
    'square': lambda s: rrect(s, s, .045),
    'oct': lambda s: ngon(s / 2 / math.cos(math.radians(22.5)), 8, start=22.5),
}


def sign_plate(w, shape, size, rect, z, r=.034, back='gray_m'):
    """标志板：1.6 厘米厚铝板，背后两道抱箍。"""
    k = w.k
    poly = SHAPES[shape](size) if isinstance(shape, str) else rrect(shape[0], shape[1], .04)
    h = size if isinstance(shape, str) else shape[1]
    y = -(r + .05)
    ub = None
    if shape == 'tri':
        q = size * math.sqrt(3) / 2
        # 贴图里的三角形占 8%–92% 宽、10%–90.5% 高，外沿的黑边刚好露出来
        ub = ((-size / 2 / .86, -q / 3 - q * .105), (size / 2 / .86, 2 * q / 3 + q * .13))
    with k.at(z=z):
        k.plate(poly, y - .016, y, front=k.rect(rect, 'sign'), sw='gray_l', bev=.004, uvbox=ub, bsw=back)
    for dz in ((-.18 * h, .20 * h) if shape != 'tri' else (-.18 * h, .12 * h)):
        clamp(w, z + dz, r, y=y)


def sign_post(w, h, plates, r=.034, sw='gray_l'):
    """plates: [(形状, 尺寸, 贴图, 中心高, 转角)]"""
    k = w.k
    flange(w, .10, 'gray_d')
    k.cyl(0, 0, .02, h, r, n=8, sw=sw, bev=.0)
    with k.at(z=h):
        k.lathe([(r + .007, -.03), (r + .007, .012)], 8, 'gray_d', caps=(True, True))
    for shape, size, rect, z, rot in plates:
        with k.at(rot=rot):
            sign_plate(w, shape, size, rect, z, r)
    w.pole(.06, min(h, 2.6))


# ================================================================ 路口灯杆
RED, YEL, GRN = 'M_signal_red', 'M_signal_yellow', 'M_signal_green'


def lens(w, x, z, y, r, mat, tag, b):
    """灯面：微凸的圆盘，单独成对象，方便按路口、按方向切换亮灭。"""
    k = w.k
    rc = k.rect('lens', 'signal')
    old, og = k.tag, k.b
    k.tag, k.b = tag, b
    n = 14
    uv = lambda q, a: (rc[0] + (rc[2] - rc[0]) * (.5 + .5 * q * math.cos(a)), rc[1] + (rc[3] - rc[1]) * (.5 + .5 * q * math.sin(a)))
    ang = [2 * math.pi * i / n for i in range(n)]
    V = [(x, y - .018, z)] + [(x + r * .62 * math.cos(a), y - .013, z + r * .62 * math.sin(a)) for a in ang] + [(x + r * math.cos(a), y, z + r * math.sin(a)) for a in ang]
    F, U = [], []
    for i in range(n):
        j = (i + 1) % n
        F.append((0, 1 + i, 1 + j))
        U.append([uv(0, 0), uv(.62, ang[i]), uv(.62, ang[j])])
        for t, tu in (((1 + i, 1 + n + i, 1 + n + j), ((.62, i), (1, i), (1, j))), ((1 + i, 1 + n + j, 1 + j), ((.62, i), (1, j), (.62, j)))):
            F.append(t)
            U.append([uv(q, ang[m]) for q, m in tu])
    k.add(V, F, U, mat, ao=False)
    k.tag, k.b = old, og


def visor(w, x, z, y, r, depth=.19):
    """遮光罩：上方 230 度的薄圆筒，前端斜切。"""
    k = w.k
    n = 10
    a0, a1 = math.radians(-25), math.radians(205)
    ang = [a0 + (a1 - a0) * i / n for i in range(n + 1)]
    dep = [depth * (.35 + .65 * max(0, math.sin(a)) ** .8) for a in ang]
    s = k.sw('black')
    u, v = (s[0] + s[2]) / 2, (s[1] + s[3]) / 2
    ro, ri = r + .022, r + .008
    V = []
    for a, d in zip(ang, dep):
        c_, s_ = math.cos(a), math.sin(a)
        V += [(x + ro * c_, y, z + ro * s_), (x + ro * c_, y - d, z + ro * s_), (x + ri * c_, y - d, z + ri * s_), (x + ri * c_, y, z + ri * s_)]
    Q = []
    for i in range(n):
        a, b = 4 * i, 4 * (i + 1)
        Q += [[a, a + 1, b + 1, b], [a + 1, a + 2, b + 2, b + 1], [a + 2, a + 3, b + 3, b + 2]]
    Q += [[0, 3, 2, 1], [4 * n, 4 * n + 1, 4 * n + 2, 4 * n + 3]]
    RR = [[1, 1, 1, 1], [1, 1, 1, 1], [.8, .55, .55, .8]] * n + [[1] * 4] * 2
    k.quads(V, Q, [[(u, v)] * 4] * len(Q), 'M_props', R=RR, ao=False)


def car_head(w, tag, b):
    """横式三灯：面朝 -y，红在左。原点是灯箱中心。"""
    k = w.k
    k.plate(rrect(1.42, .62, .16, 3), -.055, -.03, sw='navy_d', bsw='gray_d')
    k.plate(rrect(1.46, .66, .18, 3), -.034, -.022, sw='white', bsw='gray_m')
    k.plate(rrect(1.20, .42, .20, 4), -.13, .10, sw='black', bev=.02)
    for x, m in ((-.38, RED), (0, YEL), (.38, GRN)):
        visor(w, x, 0, -.128, .15)
        lens(w, x, 0, -.133, .147, m, tag, b)
    for x in (-.30, .30):          # 背面的固定座，贴着灯箱
        k.box(x, .118, -.12, .07, .05, .26, 'slate', .008)


def ped_head(w, tag, b):
    """行人灯：上红下绿，面朝 -y，原点是灯箱中心。"""
    k = w.k
    k.box(0, 0, -.34, .34, .15, .68, 'black', .022)
    for z, m, rc in ((.165, RED, 'man_stand'), (-.165, GRN, 'man_walk')):
        old, og = k.tag, k.b
        k.tag, k.b = tag, b
        q = .118
        y = -.0785
        k.quad([(-q, y, z - .135), (q, y, z - .135), (q, y, z + .135), (-q, y, z + .135)], k.rect(rc, 'signal'), m)
        k.tag, k.b = old, og
        # 三面遮光檐
        k.box(0, -.125, z + .140, .29, .10, .012, 'black', 0)
        for sx in (-1, 1):
            k.box(sx * .139, -.115, z - .10, .012, .08, .24, 'black', 0)
    k.box(0, 0, .34, .24, .11, .016, 'slate', .004)


def name_blade(w, rect, L=1.36, H=.42):
    """路名牌：双面，沿 +x 伸出，原点在杆心。"""
    k = w.k
    rc = k.rect(rect, 'sign')
    with k.at(.12 + L / 2, 0, 0):
        k.plate(rrect(L, H, .05), -.014, .014, front=rc, back=rc, sw='white', bev=.004)
    for z in (-.12, .12):
        k.rod((0, 0, z), (.15, 0, z), .011, 5, 'gray_d', caps=False)
        k.box(0, 0, z - .022, .19, .19, .044, 'gray_d', 0)


def corner_pole(w, blade_x, blade_y, car=None, ped_y=None, ped_x=None, reach=4.65):
    """路口转角的合杆：信号灯横臂、行人灯、过街按钮、两块路名牌。

    按东北角建：横臂伸向 -x，车灯面朝 -y；ped_y 面朝 -y，ped_x 面朝 -x。
    car / ped_* 是 (对象名, 相位编码)；reach 是灯箱中心离杆的距离。
    """
    k = w.k
    sw = 'navy'
    with k.at():
        k.lathe([(.21, -.01), (.21, .05), (.19, .07)], 12, 'concrete', caps=(False, True))
        k.lathe([(.135, .07), (.135, .13), (.118, .15), (.118, .62), (.092, .70)], 12, 'navy_d', caps=(False, False))
        k.lathe([(.092, .70), (.088, 1.15), (.066, 6.28)], 12, sw, caps=(False, False))
        k.lathe([(.080, 6.27), (.080, 6.36), (.02, 6.46)], 10, 'navy_d', caps=(True, True))
        for z in (.86, 2.12):
            k.lathe([(.102, z - .02), (.102, z + .02)], 12, 'green', caps=(True, True))
    if car:
        e = -reach - .30
        pts = [(0, 0, 5.62), (-.30, 0, 5.96), (-.75, 0, 6.12), (-1.6, 0, 6.19), (e, 0, 6.22)]
        k.tube(pts, .055, 8, sw, r1=.036)
        with k.at(e, 0, 6.22, ry=-90):
            k.lathe([(.045, -.01), (.045, .035)], 8, 'navy_d', caps=(True, True))
        k.rod((0, 0, 6.20), (-1.62, 0, 6.215), .018, 6, sw, caps=False)
        for x in (e + .02, e + .62):
            k.box(x, .03, 5.92, .05, .09, .34, 'slate', .006)
        with k.at(-reach, .02, 5.80):
            car_head(w, *car)
    # 顶上的照明灯头，斜着伸向路口中心
    with k.at(rot=45):
        k.tube([(0, 0, 6.32), (-.09, 0, 6.64), (-.40, 0, 6.85), (-.96, 0, 6.94)], .036, 8, sw, r1=.026, caps=False)
        k.box(-1.22, 0, 6.905, .66, .25, .075, 'navy_d', .022)
        k.quad([(-1.50, -.095, 6.901), (-1.50, .095, 6.901), (-.96, .095, 6.901), (-.96, -.095, 6.901)], lens_center(k), 'M_lamp', ao=False)
    for spec, rot in ((ped_y, 0), (ped_x, -90)):
        if not spec:
            continue
        with k.at(rot=rot):
            for z in (2.46, 2.86):
                k.rod((0, 0, z), (0, -.22, z), .017, 6, 'slate', caps=False)
            with k.at(0, -.27, 2.66):
                ped_head(w, *spec)
            k.box(0, -.105, .98, .125, .055, .20, 'yellow_d', .012, faces={'-y': k.rect('btn')})
            k.box(0, -.11, 1.185, .13, .085, .014, 'slate', .004)
    with k.at(z=3.42):
        name_blade(w, blade_x)
    with k.at(z=3.92, rot=90):
        name_blade(w, blade_y)
    w.pole(.17, 3.2, n=8)


def direction_board(w, rect):
    """悬臂指路牌：杆在行进方向右侧，牌面朝 -y，横臂伸向 -x。"""
    k = w.k
    sw = 'gray_m'
    k.lathe([(.30, -.01), (.30, .09), (.27, .12)], 8, 'concrete', caps=(False, True))
    k.lathe([(.20, .12), (.20, .145), (.125, .16), (.122, .60), (.088, 6.82)], 12, sw, caps=(True, False))
    for i in range(4):
        with k.at(rot=45 + 90 * i):
            k.prism([(.10, .14), (.19, .14), (.10, .42)], -.008, .008, 'gray_d')
    k.lathe([(.096, 6.82), (.096, 6.86), (.04, 6.92)], 12, 'gray_d', caps=(True, True))
    W_, H_ = 3.34, 1.84
    cx, cz = -2.62, 5.86
    for z in (cz - .48, cz + .48):
        k.rod((0, .02, z), (cx - W_ / 2 + .25, .02, z), .048, 8, sw)
        with k.at(0, 0, z - .07):
            k.lathe([(.125, 0), (.125, .14)], 12, 'gray_d', caps=(True, True))
    for x in np.linspace(cx - W_ / 2 + .35, cx + W_ / 2 - .35, 4):
        k.box(x, -.045, cz - H_ / 2 + .06, .05, .05, H_ - .12, 'gray_d', .005)
    with k.at(cx, 0, cz):
        k.plate(rrect(W_, H_, .13, 4), -.10, -.075, front=k.rect(rect, 'sign'), sw='white', bev=.006, bsw='gray_m')
    w.pole(.22, 3.2, n=8)


# ================================================================ 箱体与消防栓
def hydrant(w):
    """地上式消火栓，高约 0.95 米。"""
    k = w.k
    R, C = 'red', 'yellow'
    k.lathe([(.17, -.01), (.17, .035), (.155, .05)], 12, 'gray_d', caps=(False, True))
    for i in range(4):
        a = math.radians(45 + 90 * i)
        k.box(.135 * math.cos(a), .135 * math.sin(a), .046, .028, .028, .022, 'metal', 0, skip=('-z',))
    k.lathe([(.10, .05), (.10, .60), (.126, .615), (.126, .65), (.116, .665), (.128, .70), (.128, .78), (.10, .845), (.03, .892)], 12, R, caps=(False, True))
    k.lathe([(.106, .27), (.106, .35)], 12, 'white', caps=(True, True))
    k.lathe([(.03, .888), (.03, .935)], 5, C, caps=(False, True))
    # 出水口：正面一大、两侧各一小
    for rot, r, L, z in ((0, .066, .175, .55), (90, .048, .165, .70), (-90, .048, .165, .70)):
        with k.at(0, 0, z, rot):
            with k.at(rx=90):
                k.lathe([(r * .82, .06), (r * .82, L - .05), (r, L - .048), (r, L)], 10, R if r < .05 else C, caps=(False, True))
                k.lathe([(.018, L), (.018, L + .028)], 5, 'metal', caps=(False, True))
    k.tube([(.05, -.17, .54), (.085, -.155, .47), (.09, -.11, .42)], .006, 4, 'metal', caps=False)
    w.box(.36, .36, .95)


def transformer(w, art, sx=1.70):
    """变电箱：基座、箱体、出檐顶、彩绘门、侧面百叶。正面（-y）朝人行道。"""
    k = w.k
    D, H = .56, 1.22
    k.box(0, 0, -.01, sx + .14, D + .12, .13, 'concrete', .02, skip=('-z',))
    k.box(0, 0, .12, sx, D, H, 'sage', .025, skip=('-z',), faces={'-y': k.rect(art), '-x': k.rect('louver'), '+x': k.rect('louver')})
    k.box(0, 0, .12 + H - .005, sx + .10, D + .10, .045, 'gray_l', .012)
    with k.at(0, 0, .12 + H + .04):
        k.prism([(-D / 2 - .02, 0), (D / 2 + .02, 0), (D / 2 - .10, .075), (-D / 2 + .10, .075)], -sx / 2 - .02, sx / 2 + .02, 'gray_m', bev=.01)
    for x in (-.03, .03):
        k.box(x * 1.7, -D / 2 - .018, .12 + H * .44, .026, .03, .17, 'metal_l', .006)
    for x in (-sx / 2 + .02, sx / 2 - .02):
        for z in (.30, 1.10):
            k.rod((x, -D / 2 - .012, z), (x, -D / 2 - .012, z + .10), .012, 6, 'gray_d')
    k.box(0, D / 2 + .008, .30, sx * .62, .016, .72, 'sage', .006, faces={'+y': k.rect('louver')})
    k.box(sx * .36, D / 2 + .008, .92, .20, .014, .20, 'gray_l', .004)
    w.box(sx + .14, D + .12, .12 + H + .1)


def cabinet(w, kind='cab_door', size=(.62, .36, 1.28)):
    """信号控制箱 / 光缆交接箱。"""
    k = w.k
    sx, sy, H = size
    sw = 'gray_l' if kind == 'cab_door' else 'sage'
    k.box(0, 0, -.01, sx + .08, sy + .08, .14, 'concrete', .015, skip=('-z',))
    k.box(0, 0, .13, sx, sy, H, sw, .02, skip=('-z',), faces={'-y': k.rect(kind)})
    k.box(0, 0, .13 + H - .004, sx + .07, sy + .07, .035, sw, .01)
    with k.at(0, 0, .13 + H + .031):
        k.prism([(-sy / 2 - .02, 0), (sy / 2 + .02, 0), (sy / 2 - .06, .05), (-sy / 2 + .06, .05)], -sx / 2 - .02, sx / 2 + .02, 'gray_m', bev=.008)
    k.box(sx * .33, -sy / 2 - .012, .13 + H * .33, .03, .024, .13, 'metal_l', .006)
    for x in (-sx / 2, sx / 2):
        k.box(x + math.copysign(.007, x), 0, .13 + H * .62, .014, sy * .6, .24, 'gray_d', .004, faces={'+x' if x > 0 else '-x': k.rect('louver')})
    w.box(sx + .08, sy + .08, .13 + H + .08)


def map_board(w):
    """导览图立牌：两根立柱、坡顶、灯条。"""
    k = w.k
    L, H = 1.72, 1.265
    for x in (-L / 2 - .05, L / 2 + .05):
        k.box(x, 0, -.01, .17, .17, .10, 'concrete', .015, skip=('-z',))
        k.box(x, 0, .09, .085, .085, 2.02, 'navy', .012, skip=('-z',))
        k.box(x, 0, 2.11, .11, .11, .03, 'navy_d', .008)
    k.box(0, 0, .80, L, .07, .05, 'navy_d', .01)
    with k.at(0, 0, .85 + H / 2):
        k.plate(rrect(L - .01, H, .02, 1), -.035, .03, front=k.rect('map', 'sign'), sw='gray_l', bev=.006, back=k.rect('map', 'sign'))
    k.box(0, 0, .85 + H, L + .04, .10, .045, 'navy_d', .01)
    with k.at(0, 0, .85 + H + .045):
        k.prism([(-.20, 0), (.20, 0), (.03, .11), (-.03, .11)], -L / 2 - .16, L / 2 + .16, 'green', bev=.012)
    w.box(L + .28, .2, 2.2)


def banner_pole(w, a, b):
    """道旗杆：4.6 米，两侧各一面布旗，顶端圆球。旗面带随风摆动量。"""
    k = w.k
    k.lathe([(.12, -.01), (.12, .04)], 10, 'concrete', caps=(False, True))
    k.lathe([(.060, .04), (.058, .42), (.047, .46), (.040, 4.52)], 8, 'navy', caps=(False, False))
    k.lathe([(.032, 4.51), (.060, 4.60), (.060, 4.68), (.02, 4.73)], 8, 'brass', caps=(True, True))
    for sgn, rc in ((-1, a), (1, b)):
        if rc is None:
            continue
        for z in (4.30, 2.72):
            k.rod((0, 0, z), (sgn * .76, 0, z), .013, 6, 'navy_d')
            if sgn < 0 or a is None:
                k.box(0, 0, z - .025, .105, .105, .05, 'navy_d', 0)
        r = k.rect(rc)
        x0, x1 = sgn * .10, sgn * .69
        if x0 > x1:
            x0, x1 = x1, x0
        n = 6
        top, bot = 4.285, 2.735
        for side in (-1, 1):
            V, Q, U, G = [], [], [], []
            for i in range(n + 1):
                t = i / n
                z = top + (bot - top) * t
                bow = .035 * math.sin(math.pi * t) + side * .004
                V += [(x0, bow, z), (x1, bow, z)]
            for i in range(n):
                q = [2 * (i + 1), 2 * (i + 1) + 1, 2 * i + 1, 2 * i]
                t0, t1 = i / n, (i + 1) / n
                uv = [(r[0], r[3] + (r[1] - r[3]) * t1), (r[2], r[3] + (r[1] - r[3]) * t1), (r[2], r[3] + (r[1] - r[3]) * t0), (r[0], r[3] + (r[1] - r[3]) * t0)]
                g = [.5 * math.sin(math.pi * t) for t in (t1, t1, t0, t0)]
                if side > 0:
                    q = q[::-1]
                    uv = [(r[0] + r[2] - u, v) for u, v in uv][::-1]
                    g = g[::-1]
                Q.append(q)
                U.append(uv)
                G.append(g)
            k.quads(V, Q, U, 'M_props', G=G, ao=False)
    w.pole(.08, 3.0)


def totem(w):
    """校门前立牌：粉色立牌加琥珀色警示灯。正面朝 -y，背面同图。"""
    k = w.k
    k.box(0, 0, -.01, .86, .40, .16, 'concrete', .02, skip=('-z',))
    k.box(0, 0, .15, .72, .22, .12, 'pink_d', .015, skip=('-z',))
    rc = k.rect('totem', 'sign')
    with k.at(0, 0, .27 + 1.21):
        k.plate(rrect(.66, 2.42, .09, 4), -.08, .08, front=rc, back=rc, sw='pink_d', bev=.012)
    k.box(0, 0, 2.685, .30, .14, .05, 'gray_d', .012)
    for x in (-.075, .075):
        beacon(w, x, 0, 2.735, .045)
    w.box(.86, .4, 2.7)


def lens_center(k):
    """灯面贴图正中一小块，整片亮的灯用。"""
    s = k.rect('lens', 'signal')
    cx, cy, q = (s[0] + s[2]) / 2, (s[1] + s[3]) / 2, (s[2] - s[0]) * .04
    return (cx - q, cy - q, cx + q, cy + q)


def beacon(w, x, y, z, r=.055, sw='yellow_d'):
    """琥珀色警示灯：灯座加半球灯罩。"""
    k = w.k
    with k.at(x, y, z):
        k.lathe([(r * 1.12, 0), (r * 1.12, .018)], 10, 'gray_d', caps=(True, True))
        base, k.base = k.base, None
        s = k.rect('lens', 'signal')
        q = ((s[0] * .5 + s[2] * .5) - .02, s[1] * .45 + s[3] * .55, (s[0] * .5 + s[2] * .5) + .02, s[1] * .4 + s[3] * .6)
        k.lathe([(r, .018), (r, .018 + r * .7), (r * .72, .018 + r * 1.35), (r * .25, .018 + r * 1.62)], 10, q, 'M_beacon', caps=(False, True))
        k.base = base


# ================================================================ 电线
def wire(k, a, b, sag, r, seg=10, n=3, sw='wire'):
    a, b = np.array(a, float), np.array(b, float)
    pts = []
    for i in range(seg + 1):
        t = i / seg
        p = a + (b - a) * t
        p[2] -= 4 * sag * t * (1 - t)
        pts.append(p)
    k.tube(pts, r, n, sw, caps=False, ao=False)


def pole_line(w, pts, dirs, sag=.55, tight=None):
    """电线杆之间的垂线。pts 是杆位 (x,y)，dirs 是横担方向（与走线垂直的单位向量）。

    按公共道具 utility_pole 高 9 米估的挂点：顶横担 8.62 米三根、中横担 7.75 米两根、弱电束 6.5 米一根。
    tight 给个别档距指定弧垂（跨路口的一档要拉紧，免得碰到信号灯横臂）。
    """
    k = w.k
    for i in range(len(pts) - 1):
        p, q, d0, d1 = np.array(pts[i]), np.array(pts[i + 1]), np.array(dirs[i]), np.array(dirs[i + 1])
        L = float(np.hypot(*(q - p)))
        s = (tight or {}).get(i, sag * (L / 28) ** 2)
        with k.item((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, 0):
            k.base = None
            c, e = (p + q) / 2, (q - p) / L * .004        # 相邻两档在瓷瓶处留 8 毫米，端面不叠在一起
            loc = lambda a, off, d, z: (*(a[:2] + d * off - c + (e if a is p else -e)), z)
            for off in (-.66, 0.0, .66):
                wire(k, loc(p, off, d0, 8.62), loc(q, off, d1, 8.62), s * (1 + .06 * off), .013)
            for off in (-.42, .42):
                wire(k, loc(p, off, d0, 7.75), loc(q, off, d1, 7.75), s * (1.12 + .08 * off), .012)
            wire(k, loc(p, .13, d0, 6.55), loc(q, .13, d1, 6.55), s * 1.05, .030, n=4)
            wire(k, loc(p, .13, d0, 6.62), loc(q, .13, d1, 6.62), s * .82, .008)
            # 弱电束上的吊扣
            for t in np.linspace(.1, .9, 9):
                a = np.array(loc(p, .13, d0, 0)) * (1 - t) + np.array(loc(q, .13, d1, 0)) * t
                z0, z1 = 6.55 - 4 * s * 1.05 * t * (1 - t), 6.62 - 4 * s * .82 * t * (1 - t)
                k.rod((a[0], a[1], z0), (a[0], a[1], z1), .006, 3, 'wire', caps=False)
