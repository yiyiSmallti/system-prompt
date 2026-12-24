"""住宅立面的细碎：自动找空墙，先补窗，再挂花架、花盆、水管、煤气瓶、梯子、花牌、小鸟屋。"""
from furnish import *


def hit(f, u0, u1, v0, v1):
    return any(u0 < b and a < u1 and v0 < d and c < v1 for a, b, c, d in f.occ)


def rect_of(kind, a, kw):
    """还没造出来的件（阳台、雨水管……）先占好位置"""
    u = a[0]
    return {'balcony': lambda: (u - .1, a[1] + .1, a[2] - .7, a[2] + 2.5), 'pipe': lambda: (u - .14, u + .14, a[1], a[2]), 'ac': lambda: (u - .55, u + .75, a[1] - .4, a[1] + 1.12),
            'meter': lambda: (u - .1, u + .76, a[1] - .5, a[1] + 1.4), 'vent': lambda: (u - .1, u + .4, a[1] - .1, a[1] + .4), 'awning': lambda: (u, a[1], a[2] - .95, a[2] + .05),
            'walllamp': lambda: (u - .15, u + .15, a[1] - .25, a[1] + .25)}.get(kind, lambda: (0, 0, 0, 0))()


CAT, CALM = (7, 15), (0, 1, 2, 3, 4, 5, 6, 8, 9, 10, 11, 12, 13, 14)    # 窗里蹲着猫的，和别的


def windows(K, f, lv, r, trim, shut):
    """按开间补窗，和已有的门窗管线错开；款式、宽窄、窗板、花箱都换着来"""
    for j in range(len(lv) - 1):
        n = max(2, int(round(f.L / 3.0)))
        for k in range(n):
            w, h = r.choice([(1.2, 1.25), (1.35, 1.2), (.8, 1.25), (1.1, 1.05), (.7, .9)])
            v = lv[j] + (1.0 if j == 0 else .95) + (1.25 - h if h < 1. else 0)
            for d in (0, .3, -.3, .6, -.6, .9, -.9, 1.2, -1.2):
                u = f.L * (k + .5) / n + d - w / 2
                if u < .55 or u + w > f.L - .55 or hit(f, u - .45, u + w + .45, v - .3, v + h + .25):
                    continue
                kw = dict(trim=trim, i=r.choice(CAT if r.random() < .05 else CALM), nx=1 if w < 1. else 2, ny=1 if h > 1. else 2)
                if r.random() < .55 and w > 1. and not hit(f, u - .80, u + w + .80, v - .1, v + h + .1) and u > .85 and u + w < f.L - .85:
                    kw['shut'] = shut
                elif r.random() < .5:
                    kw['hood'] = r.choice(['flat', 'gable'])
                if r.random() < .4:
                    kw['box'] = r.choice(['fl_pink', 'fl_mix', 'fl_warm', 'fl_blue'])
                f.win(u, v, w, h, **kw)
                break


# ------------------------------------------------------------------ 靠墙放的
def trough(K, f, u0, u1, r, col=None):
    f.box(u0, u1, .06, .38, .06, .40, P(col or r.choice(['wood', 'wood_l', 'cafe_l', 'stone_l', 'brick'])), .015, 'c-')
    f.box(u0 + .03, u1 - .03, .38, .388, .09, .37, P('soil'), 0, 'b-')
    for u in (u0 + .06, u1 - .12):
        f.box(u, u + .06, 0, .06, .10, .36, P('wood_d'), 0, 'b+ b-')
    ks = r.choice([('hydr',), ('rose', 'fern'), ('fl_pink', 'fl_mix'), ('tu_pink', 'tu_yel'), ('azal',), ('fl_warm', 'daisy')])
    n = max(2, int(round((u1 - u0) / .40)))
    for i in range(n):
        p = f.p(u0 + (u1 - u0) * (i + .5) / n, .36, .23)
        K.tuft(*p, .66, r.uniform(.42, .56), leaf(ks[i % len(ks)]), r.uniform(20, 70), 2, g=(0, .2))
    K.solids.append(('poly', [f.p(a, 0, b)[:2] for a, b in ((u0, 0), (u0, .42), (u1, .42), (u1, 0))][::-1], 0, f.z + .6))


def trellis(K, f, u, r):
    lattice(K, f, u + .1, u + 1.3, .46, 2.42, r.choice(['rose', 'ivy_a', 'rose']))
    trough(K, f, u, u + 1.4, r)


def flowers_(K, f, u, r):
    trough(K, f, u, u + 1.25, r)


def tap(K, f, u, r):
    """水龙头、盘起来的水管、铁皮桶"""
    st = P('steel')
    K.tube([f.p(u + .16, .02, .05), f.p(u + .16, .74, .05), f.p(u + .16, .76, .13), f.p(u + .16, .68, .16)], .018, 5, st)
    f.box(u + .125, u + .195, .775, .80, .06, .12, P('red'), 0, '')
    f.box(u + .13, u + .19, .40, .44, 0, .07, st, 0, 'c-')
    c = f.p(u + .60, .80, 0)
    f.box(u + .57, u + .63, .93, 1.02, 0, .13, st, 0, 'c-')
    for q, nn, g in ((.20, .045, 'leaf'), (.175, .085, 'leaf_d')):
        K.tube([add(add(c, mul(f.f.A, q * math.cos(t))), add(mul(f.f.B, q * math.sin(t)), mul(f.f.C, nn))) for t in np.linspace(0, math.tau, 12)], .021, 4, P(g), caps=False)
    b = up(*f.p(u + .20, 0, .30))
    K.lathe(b, [(.10, .0), (.14, .26), (.15, .26), (.15, .285), (.125, .285), (.11, .20), (0, .20)], 9, P(r.choice(['sky_l', 'coral', 'steel'])), smooth=False)


def gas(K, f, u, r):
    c = P(r.choice(['ivory', 'sky_l', 'cream']))
    for i in (0, 1):
        g = up(*f.p(u + .24 + i * .38, 0, .22))
        K.lathe(g, [(.145, .0), (.155, .05), (.155, .80), (.10, .92), (.045, .95), (.045, .99), (.078, 1.0), (.078, 1.08), (0, 1.08)], 8, c, sharp=40)
    f.box(u + .04, u + .82, .60, .64, 0, .06, P('steel'), 0, 'c-')
    K.tube([f.p(u + .24, 1.05, .15), f.p(u + .24, 1.30, .05), f.p(u + .62, 1.30, .05), f.p(u + .62, 1.05, .15)], .013, 5, P('mgray'), caps=False)
    f.box(u + .36, u + .50, 1.24, 1.40, 0, .09, P('dgray'), .01, 'c-')
    K.solids.append(('poly', [f.p(a, 0, b)[:2] for a, b in ((u, 0), (u, .4), (u + .86, .4), (u + .86, 0))][::-1], 0, f.z + 1.))


def ladder(K, f, u, r):
    c = P(r.choice(['wood_l', 'steel', 'wood']))
    a = lambda x, t: f.p(u + x, 2.15 * t, .56 - .50 * t)
    for x in (.08, .50):
        K.bar(a(x, 0), a(x, 1), .035, .06, c, 0, 'a- a+')
    for i in range(6):
        t = .10 + i * .155
        K.bar(a(.09, t), a(.49, t), .03, .04, c, 0, 'a- a+')
    b = up(*f.p(u + .72, 0, .22))
    K.lathe(b, [(.12, 0), (.16, .24), (.175, .24), (.175, .28), (.14, .28), (.12, .20), (0, .20)], 8, P('brick'), smooth=False)
    K.tuft(*f.p(u + .72, .20, .22), .55, .5, leaf(r.choice(['hydr', 'fern', 'rose'])), r.uniform(0, 90), 2, g=(0, .2))
    K.solids.append(('poly', [f.p(q, 0, b)[:2] for q, b in ((u, 0), (u, .55), (u + .9, .55), (u + .9, 0))][::-1], 0, f.z + 1.))


def potshelf(K, f, u, r):
    c = P(r.choice(['wood_l', 'white', 'oak']))
    for v, n0, n1 in ((.30, .06, .50), (.62, .06, .28)):
        f.box(u, u + 1.15, v - .035, v, n0, n1, c, .006, '')
    for a in (u + .04, u + 1.07):
        f.box(a, a + .04, 0, .30, .10, .46, c, 0, 'b- b+')
        f.box(a, a + .04, .30, .59, .10, .25, c, 0, 'b- b+')
    for a, v, n in ((.18, .62, .17), (.55, .62, .17), (.95, .62, .17), (.32, .30, .39), (.80, .30, .39)):
        f.pot(u + a, v, n, r, r.uniform(.7, .85))
    K.solids.append(('poly', [f.p(q, 0, b)[:2] for q, b in ((u, 0), (u, .5), (u + 1.15, .5), (u + 1.15, 0))][::-1], 0, f.z + .7))


# ------------------------------------------------------------------ 挂墙上的
def wallpots(K, f, u, v, r):
    for a, b in ((.18, .05), (.62, .50), (1.06, .12)):
        K.bar(f.p(u + a, v + b - .01, 0), f.p(u + a, v + b - .01, .25), .05, .02, P('iron'), 0, 'a-')
        f.pot(u + a, v + b, .15, r, .92)


def sakura(K, f, u, v, r):
    """陶瓷花牌：一圈边、五片花瓣"""
    c = Frame(f.p(u + .36, v + .36, 0), f.f.A, f.f.B, f.f.C)
    K.lathe(c, [(.34, 0), (.34, .03), (.31, .045), (.29, .045), (.28, .018), (0, .018)], 14, P('white'), sharp=30, mats=[P('white')] * 4 + [P(r.choice(['sky', 'mint', 'cream', 'sky_l']))])
    for i in range(5):
        t = math.tau * i / 5 + math.pi / 2
        q = [(.035, -.028), (.12, -.082), (.205, -.075), (.235, -.022), (.205, 0), (.235, .022), (.205, .075), (.12, .082), (.035, .028)]
        g = Frame(c.o, c.d(math.cos(t), math.sin(t), 0), c.d(-math.sin(t), math.cos(t), 0), c.C)
        K.prism(g, q, .01, .036, P('sakura'))
    K.lathe(c, [(.045, .018), (.035, .05), (0, .056)], 8, P('sun'))


def basketh(K, f, u, v, r):
    """铁艺挂钩吊一篮花"""
    i = P('iron')
    f.box(u + .23, u + .27, v + .42, v + .86, 0, .02, i, 0, 'c-')
    K.bar(f.p(u + .25, v + .80, .01), f.p(u + .25, v + .80, .42), .022, .022, i)
    K.tube([f.p(u + .25, v + .46, .02), f.p(u + .25, v + .56, .20), f.p(u + .25, v + .79, .30)], .010, 4, i, caps=False)
    K.tube([f.p(u + .25, v + .80, .38), f.p(u + .25, v + .34, .38)], .007, 4, i, caps=False)
    g = Frame(f.p(u + .25, v + .18, .38))
    K.lathe(g, [(0, 0), (.10, .03), (.155, .13), (.16, .20), (0, .19)], 9, P('cork'))
    for k in range(2):
        K.tuft(*g.p(0, 0, .12 - k * .16), .56 - k * .06, .40 if k == 0 else .34, leaf(r.choice(['fl_pink', 'fl_mix', 'fern', 'rose'])), 20 + k * 45, 2, g=(.05, .25))


def dish(K, f, u, v, r):
    f.box(u + .33, u + .43, v + .10, v + .26, 0, .03, P('steel'), 0, 'c-')
    K.bar(f.p(u + .38, v + .18, .02), f.p(u + .38, v + .34, .20), .03, .03, P('steel'))
    a = unit((.25, .45, .86))
    c = mul(add(add(mul(f.f.A, a[0]), mul(f.f.B, a[1])), mul(f.f.C, a[2])), 1.)
    x = unit(cross((0., 0., 1.), c))
    g = Frame(f.p(u + .38, v + .36, .21), x, cross(c, x), c)
    K.lathe(g, [(0, -.02), (.18, .02), (.30, .09), (.31, .10), (.30, .105), (.17, .04), (0, .005)], 11, P('ivory'))
    K.bar(g.p(0, -.26, .08), g.p(0, -.03, .32), .016, .016, P('mgray'))
    K.box(g.at(0, 0, .30), -.03, .03, -.045, .03, 0, .07, P('dgray'), 0, '')


def nestbox(K, f, u, v, r):
    """小鸟屋"""
    c, t = P(r.choice(['sky', 'coral', 'mint', 'wheat'])), P(r.choice(['white', 'wood']))
    g = Frame(f.p(u + .20, v, 0), f.f.A, f.f.B, f.f.C)
    K.prism(g, [(-.12, 0), (.12, 0), (.12, .24), (0, .34), (-.12, .24)], 0, .20, c, .006)
    for s in (-1, 1):
        q = [(0, .345), (s * .17, .205), (s * .17, .235), (0, .38)]
        K.prism(g, q if s < 0 else q[::-1], 0, .25, t)
    K.disc(g, .036, 10, P('ink'), c=.204)
    K.bar(g.p(0, .085, .19), g.p(0, .085, .27), .016, .016, P('wood_d'), 0, 'a-')
    g_ = g.p(0, -.03, .10)
    K.box(up(*g_), -.13, .13, -.10, .10, 0, .03, t, 0, '')


GROUND = [(1.4, 2.6, trellis), (1.25, 1.0, flowers_), (.9, 1.1, tap), (.86, 1.5, gas), (.9, 2.25, ladder), (1.15, 1.0, potshelf), (1.4, 2.6, trellis), (1.25, 1.0, flowers_)]
WALL = [(1.25, .95, wallpots), (.72, .72, sakura), (.5, .95, basketh), (.78, .75, dish), (.40, .45, nestbox), (.5, .95, basketh)]


def dress(K, F, lv, r, yard=''):
    """每面墙按空位往里放，先地上的再墙上的。yard：墙前已有花坛的面，地上不再放"""
    once = set()                                               # 梯子、煤气瓶这些一栋楼只放一处
    for k in [k for k in 'SENW' if k in F]:
        f = F[k]
        bag = GROUND[:]
        r.shuffle(bag)
        want, got = 0 if k in yard else max(1, int(f.L / 4.2)), 0
        for w, h, fn in bag:
            if got >= want:
                break
            if fn in once:
                continue
            us = list(np.arange(.4, f.L - w - .4, .15))
            r.shuffle(us)
            for u in us:
                if not hit(f, u - .15, u + w + .15, 0, h):
                    fn(K, f, float(u), r)
                    f.occ.append((u - .5, u + w + .5, 0, h))
                    got += 1
                    if fn in (tap, gas, ladder, potshelf):
                        once.add(fn)
                    break
        bag = WALL[:]
        r.shuffle(bag)
        want, got, used = max(2, int(f.L / 3.1)), 0, set()
        for w, h, fn in bag:
            if got >= want or (fn in used and fn is not basketh):
                continue
            q = [(float(u), v) for u in np.arange(.45, f.L - w - .45, .2) for v in ([1.25, 1.5] + [lv[1] + .5, lv[1] + 1.1, lv[1] + 1.6] + [2.0] * (fn is nestbox)) if v + h < lv[-1] - .35 and not lv[1] - h - .15 < v < lv[1] + .2]
            r.shuffle(q)
            for u, v in q:
                e = .42 if fn is basketh else .16
                if not hit(f, u - e, u + w + e, v - .15, v + h + .1):
                    fn(K, f, u, v, r)
                    f.occ.append((u - .4, u + w + .4, v - .3, v + h + .3))
                    used.add(fn)
                    got += 1
                    break
