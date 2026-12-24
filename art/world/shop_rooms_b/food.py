# -*- coding: utf-8 -*-
"""面包、蛋糕、碗面：每种一个造型和一格手绘贴图。原点在底面中心。"""
import contextlib
import math
import random

from kit import (G, ball, box, card, cyl, disc, lathe, lerp, loft, prism, rrect, sheet, slab, smooth_path, soft, tube)
from paint import al, hx, mix, rgb, tone

sin, cos, pi, tau = math.sin, math.cos, math.pi, math.tau

GOLD, BROWN, PALE, SHINE = '#E9A94F', '#C4742E', '#F7D596', '#FFEDBF'
Q = 1.0                                            # 分段倍率：成堆摆的货架上用低档


@contextlib.contextmanager
def quality(q):
    global Q
    old, Q = Q, q
    yield
    Q = old


def S(n, lo=5):
    return max(lo, int(round(n * Q)))


def planar(g):
    """顶视投影贴图坐标，圆面包顶上的花纹不会拧成星形。"""
    xs = [v[0] for v in g.v]
    ys = [v[1] for v in g.v]
    x0, y0 = min(xs), min(ys)
    w, d = max(xs) - x0, max(ys) - y0
    g.c = [[((g.v[i][0] - x0) / w, (g.v[i][1] - y0) / d, c[2], c[3]) for i, c in zip(f, cc)] for f, cc in zip(g.f, g.c)]
    return g


def _crust(c, top=BROWN, mid=GOLD, low=PALE, hi=True):
    """v 从下到上：浅底、金黄、焦顶。"""
    w, h = c.w, c.h
    c.vgrad(0, 0, w, h * .45, top, mid)
    c.vgrad(0, h * .45, w, h, mid, low)
    if hi:
        with c.soft(1.6):
            c.ell(w * .3, h * .2, w * .16, h * .07, al(SHINE, .75))
            c.ell(w * .72, h * .26, w * .10, h * .05, al(SHINE, .5))


def _round(c, top=BROWN, mid=GOLD, low=PALE):
    """俯视的圆面包：外圈浅、中间焦，一点高光。"""
    w, h = c.w, c.h
    c.rect(0, 0, w, h, low)
    with c.soft(2.4):
        c.ell(w / 2, h / 2, w * .48, h * .48, mix(low, mid, .75))
        c.ell(w / 2, h / 2, w * .42, h * .42, mid)
        c.ell(w * .5, h * .5, w * .32, h * .32, mix(mid, top, .75))
    with c.soft(1.2):
        c.ell(w * .36, h * .34, w * .11, h * .06, al(SHINE, .85))


def _croissant(c):
    w, h = c.w, c.h
    c.vgrad(0, 0, w, h, GOLD, GOLD)
    n = 9
    for i in range(n):
        x0, x1 = w * i / n, w * (i + 1) / n
        c.vgrad(x0, 0, x1, h, PALE, BROWN, horiz=True)
        c.line([(x0 + 1, 0), (x0 + 1, h)], al('#A85C22', .9), 1.6)
        for k in range(3):
            c.line([(lerp(x0, x1, .3 + k * .2), h * .1), (lerp(x0, x1, .36 + k * .2), h * .9)], al('#FFE7B0', .55), .9)
    with c.soft(3):
        c.rect(0, h * .60, w, h, al('#FCE3AE', .8))
        c.rect(0, h * .10, w, h * .26, al('#B9682A', .45))


def _cell(K, key, w, h, fn):
    return K.cell('food_' + key, w, h, fn)


def croissant(K, k=1.0):
    n, m = S(14, 10), S(8)
    L = .17 * k
    rings = []
    for i in range(n + 1):
        t = i / n
        a = lerp(-1.15, 1.15, t)
        R = L * .52
        cx, cy = R * sin(a), R * .9 * (1 - cos(a))
        env = max(.16, sin(pi * t) ** .75)
        bump = 1 + .13 * abs(sin(t * pi * 4.5 + pi / 2))
        r = .036 * k * env * bump
        T = (cos(a), sin(a))
        ring = []
        for j in range(m):
            b = tau * j / m
            # 截面圆：法向 (T.y,-T.x) 与 z
            ring.append((cx - T[1] * cos(b) * r, cy + T[0] * cos(b) * r, .034 * k * env + sin(b) * r * .92))
        rings.append(ring)
    g = loft(rings, crease=52)
    c = _cell(K, 'croissant', 150, 48, _croissant).spin(1)
    K.b.put(g.move(0, -L * .2, .0), c)


def baguette(K, k=1.0, L=.52):
    def p(c):
        _crust(c, '#B9682A', GOLD, PALE, False)
        for i in range(5):
            x = c.w * (.14 + i * .18)
            c.poly(c.curve([(x - 9, c.h * .34), (x, c.h * .16), (x + 13, c.h * .06), (x + 6, c.h * .22), (x - 9, c.h * .34)], 6), '#FBE3B0')
            c.line(c.curve([(x - 9, c.h * .34), (x, c.h * .15), (x + 13, c.h * .05)], 6), '#9C5320', 1.3)
    m, n = S(9, 7), S(9, 6)
    rings = []
    for i in range(n + 1):
        t = .5 - .5 * cos(pi * i / n)  # 两头加密，收成圆头
        e = max(.10, (1 - abs(2 * t - 1) ** 3.2)) ** .5
        r = .036 * k * e
        rings.append([((t - .5) * L * k, -cos(tau * j / m - pi / 2) * r * 1.15 * -1, .030 * k + sin(tau * j / m - pi / 2) * r * .85) for j in range(m)])
    g = loft(rings, crease=70)
    # u 绕截面、v 沿长度 → 改成 u 沿长度、v 看高度
    zz = [v[2] for v in g.v]
    lo, hi = min(zz), max(zz)
    g.c = [[((g.v[i][0] / (L * k) + .5), (g.v[i][2] - lo) / (hi - lo), 0, 0) for i in f] for f in g.f]
    K.b.put(g, _cell(K, 'baguette', 170, 46, p))


def _dome(rx, ry, h, seg=12, rows=5, flat=.25):
    """圆面包。贴图从顶心按弧长往下铺，侧面不拉长。"""
    zb = -.42
    g = ball(1, seg=S(seg, 8), rows=S(rows, 3), z0=zb)
    hz, r = h / (1 - zb), (rx + ry) / 2
    top = math.acos(zb)
    arc = [0]
    for i in range(64):
        a = top * (i + .5) / 64
        arc.append(arc[-1] + math.hypot(r * cos(a), hz * sin(a)))

    def uv(p):
        a = math.acos(max(-1, min(1, p[2])))
        t = min(63.999, a / top * 64)
        s = lerp(arc[int(t)], arc[int(t) + 1], t % 1) / arc[-1] * .5
        q = math.hypot(p[0], p[1]) or 1
        return .5 + p[0] / q * s, .5 + p[1] / q * s
    g.c = [[(*uv(g.v[i]), c[2], c[3]) for i, c in zip(f, cc)] for f, cc in zip(g.f, g.c)]
    return g.move(0, 0, -zb).scale(rx, ry, hz)


def melon(K, k=1.0):
    def p(c):
        _round(c, '#E7A63E', '#F3C262', '#F8DFA0')
        for i in range(-4, 9):
            c.line(c.curve([(i * 17, -4), (i * 17 + 40, c.h * .5), (i * 17 + 52, c.h + 4)]), '#C98431', 1.8)
            c.line(c.curve([(c.w - i * 17, -4), (c.w - i * 17 - 40, c.h * .5), (c.w - i * 17 - 52, c.h + 4)]), '#C98431', 1.8)
    K.b.put(_dome(.056 * k, .056 * k, .062 * k), _cell(K, 'melon', 100, 100, p))


def anpan(K, k=1.0, kind='sesame'):
    def p(c):
        _round(c, '#B9652A', '#DE9440', '#F2C98A')
        rg = random.Random(4)
        for i in range(34):
            a, r = rg.uniform(0, tau), rg.uniform(0, 14)
            c.ell(c.w / 2 + cos(a) * r, c.h / 2 + sin(a) * r, 1.5, 1.0, '#2E2430')
    K.b.put(_dome(.052 * k, .052 * k, .052 * k), _cell(K, 'anpan', 90, 90, p))


def raisin(K, k=1.0):
    def p(c):
        _round(c, '#C77C34', '#E6A851', '#F6D79C')
        rg = random.Random(9)
        for i in range(17):
            a, r = rg.uniform(0, tau), rg.uniform(4, 38)
            x, y = c.w / 2 + cos(a) * r, c.h / 2 + sin(a) * r
            c.ell(x, y, 3.6, 2.8, '#6A3550')
            c.ell(x - .8, y - .9, 1, .7, '#B98AA0')
    K.b.put(_dome(.058 * k, .046 * k, .056 * k), _cell(K, 'raisin', 100, 90, p))


def curry(K, k=1.0):
    def p(c):
        _round(c, '#B5611F', '#D4842F', '#E9AE58')
        rg = random.Random(2)
        for i in range(150):
            c.ell(rg.uniform(0, c.w), rg.uniform(0, c.h), rg.uniform(.8, 1.8), rg.uniform(.7, 1.3), rg.choice(['#F5CB7C', '#A8571C', '#FFE2A4']))
    K.b.put(_dome(.068 * k, .042 * k, .05 * k), _cell(K, 'curry', 100, 80, p))


def campagne(K, k=1.0):
    def p(c):
        _round(c, '#9C5B2C', '#C07C42', '#DDB078')
        with c.soft(1.5):
            for i in range(5):
                c.arc(c.w / 2, c.h / 2, 10 + i * 9, 10 + i * 9, 0, 360, al('#FFF3DC', .55), 2.4, 40)
        for a in (45, 135):
            r = math.radians(a)
            c.stroke([(c.w / 2 + cos(r) * t * 42, c.h / 2 + sin(r) * t * 42) for t in (-1, -.5, 0, .5, 1)], 1, 1, '#FCE9C2', 7)
    K.b.put(_dome(.10 * k, .10 * k, .085 * k, 14, 6), _cell(K, 'campagne', 120, 120, p))


def cinnamon(K, k=1.0):
    def top(c):
        c.rect(0, 0, c.w, c.h, '#E3A254')
        pts = []
        for i in range(120):
            t = i / 119
            a = t * tau * 3.1
            r = 3 + t * 40
            pts.append((c.w / 2 + cos(a) * r, c.h / 2 + sin(a) * r))
        c.line(pts, '#8E4A20', 4.6)
        c.line([(x + 1.5, y - 2.6) for x, y in pts], '#F6CF8E', 1.6)
        rg = random.Random(1)
        for i in range(6):
            x, y = rg.uniform(14, 70), rg.uniform(14, 40)
            c.stroke(c.curve([(x - 16, y), (x, y + 6), (x + 14, y + 26)]), 2, 3, al('#FFFDF5', .95), 6)

    def side(c):
        _crust(c, '#CC8238', '#DE9C4C', '#F0C684', False)
        for i in range(3):
            c.line([(0, 8 + i * 9), (c.w, 11 + i * 9)], al('#A65E28', .6), 1.4)
    b = K.b
    pr = [(.046 * k, 0), (.054 * k, .012 * k), (.054 * k, .03 * k), (.045 * k, .042 * k)] if Q > .7 else [(.050 * k, 0), (.054 * k, .026 * k), (.045 * k, .042 * k)]
    g = lathe(pr, S(12, 9), crease=70)
    b.put(g, _cell(K, 'cinside', 80, 32, side))
    b.put(disc(.045 * k, S(12, 9), .042 * k), _cell(K, 'cintop', 90, 90, top))


def bagel(K, k=1.0, kind='plain'):
    def p(c):
        c.vgrad(0, 0, c.w, c.h * .5, '#C2702E', PALE)
        c.vgrad(0, c.h * .5, c.w, c.h, PALE, '#C2702E')
        c.rect(0, c.h * .10, c.w, c.h * .15, al(SHINE, .55))
        rg = random.Random(3)
        if kind == 'sesame':
            for i in range(80):
                y = rg.uniform(-.22, .22)
                c.ell(rg.uniform(0, c.w), c.h * (y % 1), 1.9, 1.1, '#FFF1CF')
    r = .038 * k
    n = S(14, 8)
    P = [(sin(tau * i / n) * r, -cos(tau * i / n) * r, .021 * k) for i in range(n)]
    g = tube(P, .021 * k, S(7, 5), closed=True, up=(0, 0, 1))
    K.b.put(g, _cell(K, 'bagel_' + kind, 110, 52, p).spin(1))


def donut(K, k=1.0, kind='pink'):
    ic = {'pink': '#F7A6BA', 'choco': '#7A4632', 'white': '#FFF6EA', 'matcha': '#A9C77A'}[kind]

    def p(c):
        c.rect(0, 0, c.w, c.h, '#E6A957')
        c.rect(0, c.h * .44, c.w, c.h * .58, '#F6CE8C')
        c.poly([(0, 0)] + [(c.w * i / 24, c.h * (.27 + .045 * sin(i * 2.1))) for i in range(25)] + [(c.w, 0)], ic)
        c.poly([(0, c.h)] + [(c.w * i / 24, c.h * (.72 + .045 * sin(i * 1.7))) for i in range(25)] + [(c.w, c.h)], ic)
        c.rect(0, c.h * .09, c.w, c.h * .14, al('#FFFFFF', .45))
        rg = random.Random(5)
        for i in range(36):
            x, y, a = rg.uniform(0, c.w), c.h * (rg.uniform(-.2, .2) % 1), rg.uniform(0, 3)
            c.line([(x, y), (x + 4 * cos(a), y + 4 * sin(a))], rg.choice(['#FFFFFF', '#FFE071', '#8ED1F2', '#FF7F92', '#B9E08C']), 1.6)
    r = .034 * k
    n = S(14, 8)
    P = [(sin(tau * i / n) * r, -cos(tau * i / n) * r, .019 * k) for i in range(n)]
    K.b.put(tube(P, .020 * k, S(7, 5), closed=True, up=(0, 0, 1)), _cell(K, 'donut_' + kind, 110, 60, p).spin(1))


def pretzel(K, k=1.0):
    def p(c):
        c.vgrad(0, 0, c.w, c.h * .5, '#8E4A20', '#D08A42')
        c.vgrad(0, c.h * .5, c.w, c.h, '#D08A42', '#8E4A20')
        rg = random.Random(7)
        for i in range(30):
            x, y = rg.uniform(0, c.w), c.h * (rg.uniform(-.2, .2) % 1)
            c.rect(x, y, x + 2.6, y + 3.4, '#FFF8E8')
    q = [(-.018, -.052), (.045, -.03), (.066, .018), (.036, .046), (.008, .022), (-.022, -.022), (-.045, -.048), (-.02, -.056)]
    path = [(.046, -.052, .012), (.022, -.018, .017), (-.012, .024, .021), (-.044, .044, .014), (-.068, .012, .012), (-.05, -.034, .012), (0, -.052, .012), (.05, -.034, .012), (.068, .012, .012), (.044, .044, .014), (.012, .024, .010), (-.022, -.018, .017), (-.046, -.052, .012)]
    P = smooth_path([(x * k, y * k, z * k) for x, y, z in path], 3 if Q > .9 else 2)
    n = len(P)
    K.b.put(tube(P, [.0125 * k * (.72 + .28 * sin(pi * i / (n - 1))) for i in range(n)], S(6)), _cell(K, 'pretzel', 170, 40, p).spin(1))


def loaf(K, k=1.0, L=.24):
    """山形吐司。"""
    def side(c):
        w, h = c.w, c.h
        c.vgrad(0, 0, w, h * .5, '#B86A2C', '#E5A856')
        c.vgrad(0, h * .5, w, h, '#EDB968', '#F6D79B')
        for i in range(1, 3):
            c.line([(w * i / 3, 0), (w * i / 3, h * .42)], '#9C5522', 2)
        with c.soft(2):
            for i in range(3):
                c.ell(w * (i + .38) / 3, h * .12, w * .08, h * .05, al(SHINE, .8))

    def end(c):
        _crust(c, '#B86A2C', '#E0A050', '#F3CF90', False)
    w, h = .105 * k, .12 * k
    n = 12 if Q > .9 else 6
    rings = []
    L *= k
    for i in range(n + 1):
        t = i / n
        hump = abs(sin(t * pi * 3)) ** .6 * .018 * k
        e = .93 if i in (0, n) else 1
        prof = [(-.5, 0), (.5, 0), (.5, .62), (.56, .74), (.50, .90), (.30, 1.0), (0, 1.03), (-.30, 1.0), (-.50, .90), (-.56, .74), (-.5, .62)]
        rings.append([((t - .5) * L, x * w * e, z * (h - .018 * k + (hump if z > .6 else 0)) * e) for x, z in prof])
    g = loft(rings, crease=50, tag='side')
    lo, hi = 0, h * 1.05
    g.c = [[((g.v[i][0] / L + .5), min(1, g.v[i][2] / hi), 0, 0) if t == 'side' else ((g.v[i][1] / w / 1.15 + .5), min(1, g.v[i][2] / hi), 0, 0) for i in f] for f, t in zip(g.f, g.t)]
    K.b.put(g, {'side': _cell(K, 'loaf', 160, 80, side), '*': _cell(K, 'loafend', 64, 72, end)})


def toastslice(K, k=1.0):
    def f(c):
        w, h = c.w, c.h
        c.rect(0, 0, w, h, '#C07A36')
        c.rect(5, 5, w - 5, h - 5, '#FBE8C2', 10)
        c.mottle(3, .05, 14, (4, 12), '#FFFFFF', '#E9C68C')
    prof = [(-.5, 0), (.5, 0), (.5, .62), (.56, .74), (.50, .90), (.30, 1.0), (0, 1.03), (-.30, 1.0), (-.50, .90), (-.56, .74), (-.5, .62)]
    g = prism([(x * .10 * k, z * .11 * k) for x, z in prof], .016 * k, .002, back=True)
    K.b.put(g, {'f': _cell(K, 'slice', 80, 84, f), 'k': _cell(K, 'slice', 80, 84, f), '*': K.sw('#C98A44')})


def cornet(K, k=1.0):
    """巧克力螺。横躺，口朝正面。"""
    def p(c):
        c.vgrad(0, 0, c.w, c.h, '#C67B35', '#E7AE5C')
        for i in range(-2, 9):
            c.line([(0, i * 13), (c.w, i * 13 + 13)], '#9E5A25', 2.4)
            c.line([(0, i * 13 + 4), (c.w, i * 13 + 17)], al('#FFE6AE', .8), 1.6)
    b = K.b
    g = lathe([(.036, 0), (.038, .012), (.032, .035), (.026, .06), (.018, .088), (.009, .112), (0, .122)], S(11, 7), crease=70)
    b.put(g, _cell(K, 'cornet', 80, 90, p), z=.036 * k, rx=-90, k=k)
    b.put(ball(.031, .031, .016, S(10, 7), S(5, 3), z0=0 if Q < .9 else -1), K.sw('#6B3B2A'), z=.036 * k, y=.001, rx=90, k=k)


def scone(K, k=1.0):
    def p(c):
        _crust(c, '#D08A3E', '#EBB968', '#F7DCA6', False)
        rg = random.Random(8)
        for i in range(5):
            y = c.h * (.25 + i * .15)
            c.line([(c.w * t / 12, y + rg.uniform(-2, 2)) for t in range(13)], al('#B87434', .55), 1.5)
    pr = [(.036, 0), (.040, .008), (.037, .02), (.042, .03), (.038, .046), (.022, .053), (0, .054)] if Q > .7 else [(.037, 0), (.042, .028), (.034, .049), (0, .054)]
    g = lathe(pr, S(10, 8), crease=60)
    K.b.put(g, _cell(K, 'scone', 90, 56, p), k=k)


def sausage(K, k=1.0):
    def p(c):
        c.vgrad(0, 0, c.w, c.h, '#D58E3E', '#F2C982')
        for i in range(6):
            x = c.w * (i + .5) / 6
            c.line([(x - 5, 0), (x + 5, c.h)], '#A4602A', 1.8)
        c.stroke(c.curve([(6, c.h * .3), (c.w * .3, c.h * .22), (c.w * .6, c.h * .34), (c.w - 8, c.h * .24)]), 2, 2, '#D9402F', 3.2)
    b = K.b
    b.put(tube([(-.075 * k, 0, .032 * k), (.075 * k, 0, .032 * k)], .017 * k, S(8, 6)), K.sw('#C4553A'))
    b.put(ball(.017 * k, seg=S(8, 6), rows=S(4, 3)), K.sw('#C4553A'), x=-.075 * k, z=.032 * k)
    b.put(ball(.017 * k, seg=S(8, 6), rows=S(4, 3)), K.sw('#C4553A'), x=.075 * k, z=.032 * k)
    g = ball(.062, .030, .028, S(12, 9), S(6, 4), z0=-.9)
    zz = [v[2] for v in g.v]
    lo, hi = min(zz), max(zz)
    g.c = [[(g.v[i][0] / .124 + .5, (g.v[i][2] - lo) / (hi - lo), 0, 0) for i in f] for f in g.f]
    b.put(g, _cell(K, 'sausage', 110, 50, p), z=.026 * k, k=k)


def tart(K, k=1.0, fill='egg'):
    def p(c):
        _round(c, '#E7992A', '#F9C540', '#FFDC70')
        rg = random.Random(6)
        with c.soft(1):
            for i in range(5):
                c.ell(rg.uniform(14, 50), rg.uniform(14, 50), rg.uniform(3, 7), rg.uniform(2, 5), al('#9C4F1C', .8))
    b = K.b
    n = S(20, 10)
    g = lathe([(.024, 0), (.036, .024), (.031, .024), (.029, .02)] if Q > .7 else [(.024, 0), (.036, .024), (.030, .0205)], n, crease=30)
    g = g.warp(lambda x, y, z: (x * (1 + .05 * cos(math.atan2(y, x) * 10)), y * (1 + .05 * cos(math.atan2(y, x) * 10)), z))
    b.put(g, K.sw('#DDA052'), k=k)
    b.put(disc(.031, S(14, 9), .0205), _cell(K, 'tart_' + fill, 64, 64, p), k=k)


def creambun(K, k=1.0):
    def p(c):
        _crust(c, '#C9793A', '#E8AC5C', '#F8DCA2')
    b = K.b
    b.put(ball(.055, .032, .030, S(12, 9), S(5, 3), z0=-.8, z1=.35), _cell(K, 'bun', 100, 60, p), z=.024 * k, k=k)
    b.put(ball(.052, .030, .022, S(12, 9), S(4, 3), z0=0), _cell(K, 'bun', 100, 60, p), z=.046 * k, k=k, rx=16)
    b.put(ball(.046, .014, .014, S(10, 7), S(5, 3)), K.sw('#FFF9EE'), y=-.018 * k, z=.042 * k, k=k)
    for i in (-1, 0, 1):
        b.put(ball(.0085, .0085, .011, S(7, 5), S(5, 3)), K.sw('#E8483F'), x=i * .028 * k, y=-.024 * k, z=.050 * k, k=k)


def sandwich(K, k=1.0, up=False):
    """三角三明治。up=True 时立着放，切面斜朝前上方，夹心一层层看得清。"""
    def p(c):
        w, h = c.w, c.h
        bands = [('#FBEBCB', .22), ('#8CC063', .10), ('#F7D25C', .10), ('#F0A48C', .12), ('#E45A46', .10), ('#8CC063', .08), ('#FBEBCB', .28)]
        y = 0
        for col, t in bands:
            c.rect(0, y, w, y + h * t + 1, col)
            if col == '#8CC063':
                for i in range(12):
                    c.ell(w * i / 11, y + h * t * .5, 7, h * t * .7, tone(col, .04 if i % 2 else -.03))
            y += h * t
        c.line([(0, 1), (w, 1)], '#E7C48A', 2.5)
        c.line([(0, h - 1), (w, h - 1)], '#E7C48A', 2.5)
    s, t = .10 * k, .055 * k
    cell = _cell(K, 'sandwich', 110, 64, p)
    b = K.b
    if up:
        L, w = .088 * k, .066 * k
        a, c, d = (-L / 2, 0), (L / 2, 0), (L / 2, L)  # 侧面的直角三角：前下、后下、后上
        g = G(30)
        g.dim = (w, L, L)
        q = [(-w / 2, *a), (w / 2, *a), (w / 2, *d), (-w / 2, *d)]
        g.face([g.p(*e) for e in q], [(0, 0, 0, 0), (0, 1, 0, 1), (1, 1, 1, 1), (1, 0, 1, 0)], 'f')
        for sx in (-1, 1):
            tri = [(sx * w / 2, *e) for e in ((c, a, d) if sx < 0 else (a, c, d))]
            g.face([g.p(*e) for e in tri], [(.2, .3, 0, 0), (.2, .3, 0, 0), (.2, .97, 0, 0)], 'side')
        q = [(w / 2, *c), (-w / 2, *c), (-w / 2, *d), (w / 2, *d)]
        g.face([g.p(*e) for e in q], [(0, 0, 0, 0), (1, 0, 1, 0), (1, 1, 1, 1), (0, 1, 0, 1)], 'k')
        b.put(g, {'f': cell, '*': K.sw('#FBEBCB')})
        return
    P = [(-s * .6, -.03 * k), (s * .6, -.03 * k), (0, .035 * k)]
    g = G(30)
    for (a, q, m) in ((P[0], P[1], cell), (P[1], P[2], None), (P[2], P[0], None)):
        g.face([g.p(a[0], a[1], 0), g.p(q[0], q[1], 0), g.p(q[0], q[1], t), g.p(a[0], a[1], t)], [(0, 0, 0, 0), (1, 0, 1, 0), (1, 1, 1, 1), (0, 1, 0, 1)], 'f' if m else 'side')
    g.face([g.p(p[0], p[1], t) for p in P], [(.2, .97, 0, 0)] * 3, 't', 'xy')
    b.put(g, {'f': cell, '*': K.sw('#FBEBCB')})


def focaccia(K, k=1.0):
    def p(c):
        c.rect(0, 0, c.w, c.h, '#E9B45C')
        c.mottle(5, .22, 24, (6, 18), '#FCDD94', '#BE7630')
        rg = random.Random(4)
        for i in range(9):
            x, y = rg.uniform(12, c.w - 12), rg.uniform(10, c.h - 10)
            c.ell(x, y, 5.5, 5.5, '#DB4D3C')
            c.ell(x - 1.4, y - 1.6, 1.8, 1.4, '#FF9C84')
        for i in range(16):
            x, y, a = rg.uniform(8, c.w - 8), rg.uniform(8, c.h - 8), rg.uniform(0, 3.1)
            c.line([(x, y), (x + 9 * cos(a), y + 9 * sin(a))], '#5E8A4C', 1.8)
    g = soft(.15, .11, .032, .012, 2 if Q > .7 else 1)
    K.b.put(planar(g), _cell(K, 'focaccia', 130, 96, p), k=k)


def madeleine(K, k=1.0):
    def p(c):
        c.vgrad(0, 0, c.w, c.h, '#D98F40', '#F5CB7E')
        for i in range(7):
            c.line([(c.w * .5, c.h * 1.02), (c.w * (.02 + i * .16), 0)], al('#A9642B', .7), 2)
    g = ball(1, seg=S(12, 8), rows=S(4, 2), z0=0)
    g = planar(g.warp(lambda x, y, z: (x * (.022 + .012 * (y + 1) / 2), y * .038, z * .018)))
    K.b.put(g, _cell(K, 'madeleine', 56, 72, p), k=k)


BREADS = {
    'croissant': (croissant, '可颂', 260), 'baguette': (baguette, '法棍', 380), 'melon': (melon, '菠萝包', 220), 'anpan': (anpan, '红豆包', 200),
    'raisin': (raisin, '提子面包', 240), 'curry': (curry, '咖喱面包', 280), 'campagne': (campagne, '乡村面包', 520), 'cinnamon': (cinnamon, '肉桂卷', 300),
    'bagel': (bagel, '原味贝果', 260), 'donut': (donut, '草莓甜甜圈', 240), 'pretzel': (pretzel, '碱水结', 260), 'loaf': (loaf, '山形吐司', 480),
    'cornet': (cornet, '巧克力螺', 280), 'scone': (scone, '司康', 220), 'sausage': (sausage, '香肠面包', 300), 'tart': (tart, '蛋挞', 180),
    'creambun': (creambun, '草莓奶油包', 320), 'sandwich': (sandwich, '蔬菜三明治', 360), 'focaccia': (focaccia, '番茄佛卡夏', 340), 'madeleine': (madeleine, '玛德琳', 160),
}

SHOWN = set()  # 这间房里真正摆出来的品种，验收时数一数


def _track(key, fn):
    def f(K, *a, **k):
        SHOWN.add(BREADS[key][1])
        return fn(K, *a, **k)
    return f


for _k, (_f, _n, _p) in list(BREADS.items()):
    BREADS[_k] = (_track(_k, _f), _n, _p)
    globals()[_f.__name__] = BREADS[_k][0]


# ------------------------------------------------------------------ 蛋糕

def cakeslice(K, kind='berry', k=1.0):
    col = {'berry': ('#FFF8F0', '#F8DFA8', '#EE6A66'), 'choco': ('#6A3D2C', '#8A5238', '#F3D9B8'), 'cheese': ('#F7D27E', '#F9DF9E', '#E8B95C'), 'matcha': ('#A6C274', '#C5D79A', '#FFF8EA'), 'taro': ('#C9B2E2', '#E4D8F2', '#FFF8F0')}[kind]

    def side(c):
        w, h = c.w, c.h
        c.rect(0, 0, w, h, col[1])
        for i in range(3):
            y = h * (.1 + i * .3)
            c.rect(0, y, w, y + h * .1, col[0] if kind != 'cheese' else '#F2C866')
            if kind == 'berry':
                for q in range(4):
                    c.ell(w * (q + .5) / 4, y + h * .05, 4.4, 3.2, col[2])
        c.rect(0, 0, w, h * .12, col[0])
        c.rect(0, h * .9, w, h, tone(col[1], -.08))
    cell = _cell(K, 'cake_' + kind, 96, 60, side)
    b = K.b
    a = .42
    R, h = .105, .062
    P = [(0, -R * .5), (sin(a) * R, cos(a) * R - R * .5), (0, R * .5), (-sin(a) * R, cos(a) * R - R * .5)]
    g = G(30)
    for i in range(4):
        p, q = P[i], P[(i + 1) % 4]
        g.face([g.p(p[0], p[1], 0), g.p(q[0], q[1], 0), g.p(q[0], q[1], h), g.p(p[0], p[1], h)], [(0, 0, 0, 0), (1, 0, 0, 0), (1, 1, 0, 0), (0, 1, 0, 0)], 'side' if i in (0, 3) else 'back')
    g.face([g.p(x, y, h) for x, y in P], [(.5, .9, 0, 0)] * 4, 't', 'xy')
    b.put(g, {'side': cell, 'back': K.sw(col[0]), 't': K.sw(col[0])}, k=k)
    if kind == 'berry':
        b.put(ball(.013, .013, .017, S(8, 6), S(5, 3)), K.sw('#E8433E'), 0, .018 * k, (h + .012) * k, k=k)
        b.put(ball(.018, .018, .009, S(8, 6), S(4, 2), z0=0), K.sw('#FFFDF8'), 0, .018 * k, h * k, k=k)
    elif kind in ('choco', 'taro', 'matcha'):
        b.put(ball(.016, .016, .013, S(8, 6), S(4, 3), z0=0), K.sw(col[2]), 0, .02 * k, h * k, k=k)


def wholecake(K, kind='berry', r=.10, h=.075):
    col = {'berry': '#FFF8F0', 'choco': '#6B3E2D', 'mont': '#D9B48A', 'fruit': '#FFF3D2'}[kind]
    b = K.b
    q = r / .10

    def top(c):
        w = c.w
        c.rect(0, 0, w, w, col)
        if kind == 'choco':
            for i in range(9):
                c.line(c.curve([(0, i * 14 - 10), (w * .3, i * 14 + 4), (w * .7, i * 14 - 14), (w, i * 14)]), '#8D5A40', 2.2)
        elif kind == 'mont':
            for i in range(30):
                c.arc(w / 2, w / 2, 3 + i * 1.6, 3 + i * 1.6, i * 50, i * 50 + 200, ('#B98556', '#F0D6B0')[i % 2], 1.6)
        elif kind == 'fruit':
            rg = random.Random(3)
            for i in range(42):
                a, t = rg.uniform(0, tau), rg.uniform(0, .56) ** .7 * w * .5
                c.ell(w / 2 + cos(a) * t, w / 2 + sin(a) * t, 6, 5, ('#F4A93C', '#8DC25A', '#E8433E', '#6F7FC8', '#F8D85C')[i % 5])
                c.ell(w / 2 + cos(a) * t - 1.6, w / 2 + sin(a) * t - 1.8, 1.8, 1.2, al('#FFFFFF', .8))
        else:
            c.ell(w / 2, w / 2, w * .30, None, '#FFE3E6')
            c.heart(w / 2, w / 2, 15, '#EE6A66')

    def side(c):
        c.rect(0, 0, c.w, c.h, col)
        for i in range(16):
            c.arc((i + .5) * c.w / 16, 0, c.w / 32, c.h * .30, 0, 180, {'berry': '#F6BFCB', 'choco': '#8D5A40', 'mont': '#F3DCC0', 'fruit': '#F9DC90'}[kind], 3)
        c.rect(0, c.h - 5, c.w, c.h, {'berry': '#F3A3AE', 'choco': '#4E2A1E', 'mont': '#B98556', 'fruit': '#F2B84B'}[kind])
    b.put(cyl(r, h, S(20, 14), .008 * q), {'t': _cell(K, 'wt_' + kind, 110, 110, top), 'side': _cell(K, 'ws_' + kind, 170, 40, side), '*': K.sw(col)})
    n = 8
    for i in range(n):
        a = tau * i / n
        x, y = sin(a) * r * .78, -cos(a) * r * .78
        b.put(ball(.018 * q, .018 * q, .015 * q, 6, 2, z0=0), K.sw('#FFFFFF' if kind != 'choco' else '#A26A4C'), x, y, h)
        if i % 2 == 0 or kind == 'berry':
            b.put(ball(.012 * q, .012 * q, .016 * q, 5, 3), K.sw({'berry': '#E8433E', 'choco': '#E8433E', 'mont': '#8A5232', 'fruit': '#F4A93C'}[kind]), x, y, h + .018 * q)


def pudding(K, k=1.0):
    b = K.b
    b.put(lathe([(.022, 0), (.030, .046), (.032, .050)], 9), K.sw('#F7CB66'), k=k)
    b.put(disc(.0315, 9, .0495), K.sw('#A5602C'), k=k)
    b.put(ball(.012, .012, .010, 6, 2, z0=0), K.sw('#FFFDF8'), z=.0495 * k, k=k)


def macaron(K, col, k=1.0):
    b = K.b
    for z, f in ((0, 0), (.017, 1)):
        g = ball(.02, .02, .012, S(10, 8), 4 if Q > .9 else 2, z0=0)
        b.put(g if f else g.turn(rx=180).move(0, 0, .012), K.sw(col), z=z * k, k=k)
    b.put(cyl(.0185, .006, S(10, 8), 0, top=False), K.sw('#FFF6EA'), z=.0115 * k, k=k)


def mousse(K, col, top, k=1.0):
    b = K.b
    b.put(ball(.036, .036, .042, S(12, 9), S(5, 3), z0=0), K.sw(col), z=.004 * k, k=k)
    b.put(ball(.010, .010, .012, 6, 3), K.sw(top), z=.050 * k, k=k)
    b.put(cyl(.04, .006, S(12, 9), 0), K.sw('#E3B06A'), k=k)


def rollcake(K, col, cream='#FFF9EE', k=1.0):
    def p(c):
        c.rect(0, 0, c.w, c.h, col)
        pts = []
        for i in range(70):
            t = i / 69
            a = t * tau * 1.7
            r = 2 + t * 24
            pts.append((c.w / 2 + cos(a) * r, c.h / 2 + sin(a) * r))
        c.line(pts, cream, 7)
    b = K.b
    g = cyl(.036, .055, S(14, 11), .004, bottom=True)
    q = _cell(K, 'roll_' + col, 64, 64, p)
    b.put(g, {'t': q, 'b': q, '*': K.sw(col)}, z=.036 * k, y=.0275 * k, rx=90, k=k)


# ------------------------------------------------------------------ 拉面

def _noodles(c, broth, kind):
    w, h = c.w, c.h
    c.rect(0, 0, w, h, broth)
    with c.soft(2):
        c.ell(w * .5, h * .5, w * .42, h * .42, al(tone(broth, .08), .9))
    rg = random.Random(len(kind) * 7)
    for i in range(9):
        for k in range(3):
            y = h * (.30 + i * .055) + k * 1.0
            c.line(c.curve([(w * .14, y + rg.uniform(-3, 3)), (w * .36, y - 7), (w * .62, y + 6), (w * .86, y - 2)]), ('#F7D98A', '#FBE6A8', '#E9BE62')[k], 1.7)
    # 叉烧
    n = 3 if kind != 'big' else 5
    for i in range(n):
        x, y = w * (.30 + .13 * i * (3 / n)), h * (.30 + .02 * i)
        c.ell(x, y, w * .14, h * .11, '#C98C72')
        c.ell(x, y, w * .115, h * .088, '#EDBFA6')
        c.arc(x, y, w * .07, h * .05, 20, 250, '#FFF0E2', 3)
    # 溏心蛋
    for i in range(1 if kind != 'big' else 2):
        x, y = w * (.70 - .24 * i), h * (.60 + .10 * i)
        c.ell(x, y, w * .115, h * .095, '#FFF9EE')
        c.ell(x, y, w * .066, h * .056, '#F39A2E')
        c.ell(x - 2, y - 2, w * .025, h * .018, '#FFD27A')
    # 葱花、笋
    for i in range(6):
        x = w * (.20 + .035 * i)
        c.line([(x, h * .60), (x + 9, h * .74)], '#D9A860', 4.4)
    for i in range(34):
        x, y = rg.gauss(w * .52, w * .10), rg.gauss(h * .50, h * .07)
        c.ell(x, y, 2.8, 2.4, rg.choice(['#7DB954', '#A9D67C', '#5E9C45']))
    c.poly([(w * .72, h * .16), (w * .93, h * .26), (w * .86, h * .46), (w * .66, h * .36)], '#263A34')
    x, y = w * .42, h * .80
    c.star(x, y, w * .07, '#FFFFFF', .82, 8)
    c.arc(x, y, w * .032, h * .032, 0, 290, '#F08BA4', 2.6)


def ramenbowl(K, x, y, z, kind='soy', r=.105, col='#24385C', band='#F2E7CF', full=True, seg=18):
    b = K.b
    broth = {'soy': '#A8622E', 'tonk': '#EBCF9E', 'miso': '#C98238', 'big': '#B06A32'}[kind]
    with b.at(x, y, z, face=180 + K.rng.uniform(-40, 40), name='面碗'):
        h = r * .72
        b.put(lathe([(r * .40, 0), (r * .42, r * .08), (r * .78, h * .52), (r, h), (r * .95, h), (r * .90, h * .86)], seg, crease=50), K.sw(col))
        b.put(lathe([(r * .9, h * .70), (r * .985, h * .90)], seg), K.sw(band), k=(1.012, 1.012, 1))
        if full:
            b.put(disc(r * .915, seg, h * .885), _cell(K, 'ramen_' + kind, 150, 150, lambda c: _noodles(c, broth, kind)))
            b.put(box(.05, .003, .06, 0), K.sw('#223830'), r * .55, r * .35, h * .80, rx=-14, rz=-28)
        else:
            b.put(lathe([(r * .90, h * .86), (r * .5, h * .3), (0, h * .2)], seg, crease=60), K.sw(band))
