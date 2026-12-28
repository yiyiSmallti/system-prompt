"""家具和摆设（下）：学生会室、图书馆、保健室用的。朝向约定同 furn.py：正面朝局部 -y，椅子坐着面朝 -y。"""
from furn import *


# ---------------------------------------------------------------- 椅子、沙发
def tubechair(g, pad='navy2', frame='silver', col=True, seat=.45):
    """钢管会议椅：弯管骨架，坐垫和靠背是软包。"""
    with g.tag('会议椅'):
        w = .222
        g.tube(fillet([(-w, .275, .015), (-w, .195, seat), (-w, .275, .87), (w, .275, .87), (w, .195, seat), (w, .275, .015)], [0, .10, .06, .06, .10, 0], 2), .012, frame, n=6, caps=(False, False))
        for q in (-w, w):
            g.tube(fillet([(q, -.245, .015), (q, -.212, seat - .028), (q, .195, seat - .014)], .05, 2), .012, frame, n=6, caps=(False, False))
            for y in (.275, -.245):
                with g.at(q, y):
                    g.lathe([(.019, 0), (.017, .028), (.012, .031)], 'rubber', n=6)
        g.tube([(-w, -.232, .20), (w, -.232, .20)], .009, frame, n=4, caps=(False, False))
        g.slab(rrect(-.212, .212, -.225, .195, .06, 3), seat - .018, seat + .036, pad, b=.020)
        bend = lambda V: np.stack([V[:, 0], V[:, 1] + .030 * (1 - (V[:, 0] / .2) ** 2), V[:, 2]], -1)
        with g.at(0, .243, .705, rx=-10), g.warp(bend):
            g.panel(rrect(-.205, .205, -.135, .135, .06, 3, sub=3), -.026, .012, pad, b=.014)
    if col:
        seatcol(g, .22, -.23, .20, seat + .03, .87)


def boss_chair(g, pad='plum', base='slate', col=True, seat=.48, high=.72, w=.54):
    """转椅：五星脚、扶手、高靠背。"""
    with g.tag('转椅'):
        for i in range(5):
            with g.at(rz=72 * i + 18):
                g.slab([(-.024, -.02), (-.017, -.30), (.017, -.30), (.024, -.02)], .062, .092, base, b=.008)
                g.box(-.016, .016, -.325, -.268, 0, .058, 'rubber', b=.012)
        g.lathe([(.036, .085), (.030, .13), (.022, .135), (.022, seat - .10)], 'chrome', n=10)
        g.box(-.13, .13, -.13, .13, seat - .115, seat - .072, base, b=.010)
        g.slab(rrect(-w / 2, w / 2, -.26, .24, .09, 4), seat - .075, seat + .015, pad, b=.034)
        for sx in (-1, 1):
            g.tube(fillet([(sx * (w / 2 - .02), .15, seat - .05), (sx * (w / 2 + .03), .15, seat + .20), (sx * (w / 2 + .03), -.13, seat + .20), (sx * (w / 2 - .02), -.11, seat - .05)], .05, 2), .012, 'chrome', n=6, caps=(False, False))
            g.slab(rrect(sx * (w / 2 + .03) - .028, sx * (w / 2 + .03) + .028, -.15, .17, .026, 2), seat + .205, seat + .232, base, b=.010)
        bend = lambda V: np.stack([V[:, 0], V[:, 1] - .05 * (V[:, 0] / .27) ** 2 - .035 * np.sin(np.clip(V[:, 2] / high, 0, 1) * PI) + .02, V[:, 2]], -1)
        with g.at(0, .235, seat - .01, rx=-9), g.warp(bend):
            g.panel(rrect(-w / 2 + .01, w / 2 - .01, 0, high, .09, 3, sub=3), -.045, .035, pad, b=.028)
            for z in (high * .36, high * .66):
                g.box(-w / 2 + .05, w / 2 - .05, -.0475, -.040, z - .004, z + .004, base, b=0, skip='blr', cut=dict(x=[-.12, 0, .12]))
    if col:
        seatcol(g, w / 2 + .05, -.26, .22, seat, 1.12)


def sofa(g, w=1.7, d=.82, mat='lav2', pad=None, n=2, seat=.42, back=.80, arm=.17, cush=(), col=True, legs='walnut'):
    """布沙发：圆扶手、鼓鼓的坐垫和靠垫。cush 是抱枕 [(x, 颜色)]。"""
    pad = pad or mat
    with g.tag('沙发'):
        g.soft(-w / 2 + .03, w / 2 - .03, -d / 2 + .04, d / 2 - .02, .096, seat - .10, .035, mat, k=1)
        for sx in (-1, 1):
            a, b = sorted((sx * w / 2, sx * (w / 2 - arm)))
            g.soft(a, b, -d / 2, d / 2 - .03, .09, .61, (.075, .07, .085), mat, k=3)
        g.soft(-w / 2 + .05, w / 2 - .05, d / 2 - .24, d / 2, .102, back, (.09, .09, .10), mat, k=3)
        cw = (w - 2 * arm) / n
        for i in range(n):
            x0 = -w / 2 + arm + cw * i
            g.soft(x0 - .004, x0 + cw + .004, -d / 2 - .015, d / 2 - .20, seat - .135, seat, (.055, .055, .050), pad, k=2, fat=.008)
            with g.at(0, d / 2 - .235, seat - .015, rx=-10):
                g.soft(x0 + .006, x0 + cw - .006, -.075, .060, 0, back - seat - .012, (.075, .060, .070), pad, k=2, fat=.012)
        for sx in (-1, 1):
            for sy in (-1, 1):
                with g.at(sx * (w / 2 - .10), sy * (d / 2 - .11)):
                    g.lathe([(.014, 0), (.023, .10)], legs, n=8)
        for i, (x, c) in enumerate(cush):
            with g.at(x, d / 2 - .39, seat + .175, rz=(-9, 12, -5)[i % 3], rx=74):
                g.puff(.37, .37, .13, c, e=.62, nu=20, nv=7, z=-.065)
    if col:
        g.solid(-w / 2 + arm, w / 2 - arm, -d / 2, d / 2 - .2, 0, seat)
        g.solid(-w / 2, w / 2, d / 2 - .2, d / 2, 0, back)
        for a, b in ((-w / 2, -w / 2 + arm), (w / 2 - arm, w / 2)):
            g.solid(a, b, -d / 2, d / 2, 0, .6)


def wood_chair(g, mat='Walnut', pad=None, seat=.44, col=True, lo=False):
    """图书馆的木椅：后腿和靠背一根料，弯靠背。lo：成排摆的，少几条倒角。"""
    if lo:
        with g.tag('木椅'):
            for sx in (-1, 1):
                x = sx * .185
                g.box(x - .017, x + .017, -.198, -.164, 0, seat - .02, mat, b=0, skip='ud', grain='z')
                g.box(x - .016, x + .016, .165, .198, 0, seat - .01, mat, b=0, skip='ud', grain='z')
                with g.at(x, .1815, seat - .012, rx=-10):
                    g.box(-.016, .016, -.0165, .0165, 0, .43, mat, b=0, skip='d', grain='z')
                g.box(x - .010, x + .010, -.165, .166, .17, .200, mat, b=0, skip='fbd', grain='y')
            g.box(-.170, .170, -.190, -.174, seat - .075, seat - .02, mat, b=0, skip='lrub', grain='x')
            g.slab([(-.180, -.215), (.180, -.215), (.212, -.180), (.205, .205), (-.205, .205), (-.212, -.180)], seat - .022, seat, mat, b=.007, bot=False)
            if pad:
                g.slab(rrect(-.190, .190, -.195, .175, .05, 1), seat - .002, seat + .026, pad, b=.012, bot=False)
            curve = lambda V: np.stack([V[:, 0], V[:, 1] + .024 * (1 - (V[:, 0] / .19) ** 2), V[:, 2]], -1)
            with g.at(0, .1815, seat - .012, rx=-10), g.warp(curve):
                for z0, z1 in ((.30, .425), (.17, .215)):
                    g.box(-.172, .172, -.010, .010, z0, z1, mat, b=0, skip='lr', grain='x', cut=dict(x=[0]))
        if col:
            seatcol(g, .2, -.2, .19, seat, .86)
        return
    with g.tag('木椅'):
        for sx in (-1, 1):
            x = sx * .185
            g.box(x - .018, x + .018, -.200, -.164, 0, seat - .02, mat, b=.004, skip='ud', grain='z')
            g.box(x - .016, x + .016, .165, .200, 0, seat - .01, mat, b=.004, skip='ud', grain='z')
            with g.at(x, .1825, seat - .012, rx=-10):
                g.box(-.016, .016, -.0175, .0175, 0, .43, mat, b=.004, skip='d', grain='z')
            g.box(x - .010, x + .010, -.165, .166, .17, .200, mat, b=.003, skip='fb', grain='y')
        g.box(-.170, .170, -.190, -.174, seat - .075, seat - .02, mat, b=.003, skip='lru', grain='x')
        g.slab(rrect(-.212, .212, -.215, .205, [.04, .04, .02, .02], 2), seat - .022, seat, mat, b=.006)
        if pad:
            g.slab(rrect(-.190, .190, -.195, .175, .05, 2), seat - .002, seat + .026, pad, b=.012, bot=False)
        curve = lambda V: np.stack([V[:, 0], V[:, 1] + .024 * (1 - (V[:, 0] / .19) ** 2), V[:, 2]], -1)
        with g.at(0, .1825, seat - .012, rx=-10), g.warp(curve):
            for z0, z1 in ((.31, .425), (.17, .215)):
                g.box(-.172, .172, -.010, .010, z0, z1, mat, b=.005, skip='lr', grain='x', cut=dict(x=[-.09, 0, .09]))
    if col:
        seatcol(g, .2, -.2, .19, seat, .86)


def stool(g, seat=.44, pad='sakura', leg='chrome', r=.17, col=True):
    with g.tag('圆凳'):
        g.lathe([(0, seat - .055), (r * .96, seat - .055), (r, seat - .045), (r, seat - .012), (r * .93, seat), (0, seat + .006)], pad, n=18)
        for i in range(4):
            a = math.radians(45 + 90 * i)
            c, q = math.cos(a), math.sin(a)
            g.tube([(c * r * 1.05, q * r * 1.05, 0), (c * r * .7, q * r * .7, seat - .05)], .010, leg, n=5, caps=(False, False))
        g.tube(circle3(r * .92, .16, 14), .006, leg, n=4, closed=True)
    if col:
        g.solid(-r, r, -r, r, 0, seat)


def circle3(r, z, n):
    return [(math.cos(2 * PI * i / n) * r, math.sin(2 * PI * i / n) * r, z) for i in range(n)]


# ---------------------------------------------------------------- 桌子
def longtable(g, w=3.6, d=1.2, h=.73, top='Honey', leg='silver', n=2, col=True):
    with g.tag('会议桌'):
        sw = w / n
        for i in range(n):
            a = -w / 2 + sw * i
            l, r = (.035 if i == 0 else .004), (.035 if i == n - 1 else .004)
            g.slab(rrect(a + .0015, a + sw - .0015, -d / 2, d / 2, [l, r, r, l], 2), h - .036, h, top, b=.007, grain='x')
        for y in (-d / 2 + .08, d / 2 - .08):
            g.box(-w / 2 + .09, w / 2 - .09, y - .013, y + .013, h - .11, h - .036, leg, b=.003, skip='lru')
        for x in (-w / 2 + .09, 0, w / 2 - .09):
            g.box(x - .013, x + .013, -d / 2 + .08, d / 2 - .08, h - .11, h - .036, leg, b=.003, skip='fbu')
            for y in (-d / 2 + .08, d / 2 - .08):
                g.box(x - .025, x + .025, y - .025, y + .025, .014, h - .036, leg, b=.005, skip='ud', cut=dict(z=[.12]))
                with g.at(x, y):
                    g.lathe([(.020, 0), (.020, .016)], 'rubber', n=8)
    if col:
        g.solid(-w / 2, w / 2, -d / 2, d / 2, 0, h)


def exec_desk(g, w=1.9, d=.86, h=.75, mat='Walnut', trim='brass', col=True):
    """会长桌：-y 是来客看到的正面，抽屉在 +y 那边。"""
    with g.tag('会长桌'):
        g.slab(rrect(-w / 2, w / 2, -d / 2, d / 2, .035, 3), h - .046, h, mat, b=.012)
        x0, x1, y0, y1 = -w / 2 + .07, w / 2 - .07, -d / 2 + .08, d / 2 - .06
        g.slab(rrect(x0 - .022, x1 + .022, y0 - .022, y1 + .012, .02, 2), h - .062, h - .046, trim, b=.003, bot=False, top=False)
        g.box(x0, x1, y0, y0 + .03, .06, h - .0465, mat, b=.004, skip='bud', grain='z', cut=dict(z=[.16]))
        for sx in (-1, 1):
            a, b = sorted((sx * (w / 2 - .07), sx * (w / 2 - .52)))
            g.box(a, b, y0 + .03, y1, .06, h - .0465, mat, b=.004, skip='fud', grain='z', cut=dict(z=[.16]))
            for i in range(3):                                          # 里侧抽屉
                z0 = .08 + i * .20
                with g.at((a + b) / 2, y1, 0, rz=180):
                    q = (b - a) / 2 - .02
                    g.box(-q, q, -.012, 0, z0, z0 + .19, mat, b=.004, skip='b', grain='x')
                    pull(g, 0, z0 + .10, -.012, .12, trim)
            with g.at(sx * (w / 2 - .07), (y0 + y1) / 2, 0, rz=sx * 90):   # 侧面镶板
                q = (y1 - y0) / 2
                g.frame(-q + .05, q - .05, .14, h - .13, -.012, 0, .030, mat, b=.005)
                g.box(-q + .11, q - .11, -.008, 0, .20, h - .19, mat, b=.006, skip='b', grain='z')
        n = 3
        for i in range(n):
            a = x0 + .05 + (x1 - x0 - .10) * i / n + .02
            b = x0 + .05 + (x1 - x0 - .10) * (i + 1) / n - .02
            g.frame(a, b, .14, h - .13, y0 - .012, y0, .030, mat, b=.005)
            g.box(a + .06, b - .06, y0 - .008, y0, .20, h - .19, mat, b=.006, skip='b', grain='z')
        for sx in (-1, 1):                                              # 踢脚：两个柜脚各一圈，中间膝洞只有前板
            a, b = sorted((sx * (w / 2 - .055), sx * (w / 2 - .52)))
            g.box(a, b, y0 - .015, y1 + .006, 0, .062, mat, b=.006, skip='du', grain='x')
        g.box(-w / 2 + .52, w / 2 - .52, y0 - .0148, y0 + .032, 0, .062, mat, b=.004, skip='dulr', grain='x')
    if col:
        g.solid(-w / 2, w / 2, -d / 2, d / 2, 0, h)


def coffee(g, w=1.05, d=.56, h=.40, mat='Walnut', shelf='birchd', col=True):
    with g.tag('茶几'):
        g.slab(rrect(-w / 2, w / 2, -d / 2, d / 2, .07, 4), h - .034, h, mat, b=.010)
        for sx in (-1, 1):
            for sy in (-1, 1):
                with g.at(sx * (w / 2 - .07), sy * (d / 2 - .07)):
                    g.lathe([(.013, 0), (.020, h - .034)], mat, n=8)
        if shelf:
            g.slab(rrect(-w / 2 + .07, w / 2 - .07, -d / 2 + .07, d / 2 - .07, .03, 2), .15, .166, mat, b=.004)
    if col:
        g.solid(-w / 2, w / 2, -d / 2, d / 2, 0, h)


def roundtable(g, r=.42, h=.70, mat='Walnut', col=True):
    with g.tag('圆桌'):
        g.lathe([(0, h - .032), (r * .92, h - .032), (r, h - .026), (r, h - .008), (r - .008, h), (0, h)], mat, n=28)
        z = h - .034
        g.lathe([(.055, .05), (.032, .13), (.045, .46), (.030, .56)], mat, n=12)
        g.lathe([(.030, .56), (.050, .56 + (z - .56) * 4 / 9)], mat, n=12)
        g.lathe([(.050, .56 + (z - .56) * 4 / 9), (.075, z)], mat, n=12)
        for i in range(4):
            with g.at(rz=45 + 90 * i):
                g.slab([(-.028, -.02), (-.018, -.30), (.018, -.30), (.028, -.02)], .022, .066, mat, b=.010 if g.q > .9 else 0, grain='y')
                g.box(-.020, .020, -.31, -.27, 0, .03, mat, b=.006 if g.q > .9 else 0, skip='d', grain='x')
    if col:
        g.solid(-r * .9, r * .9, -r * .9, r * .9, 0, h)


# ---------------------------------------------------------------- 桌上的东西
def cup(g, mat='white', drink='amber', band=None, s=1.0):
    with g.at(k=s):
        g.lathe([(.060, .004), (.074, .010), (.072, .014), (0, .010)], mat, n=14)
        g.lathe([(.020, .010), (.036, .028), (.043, .060), (.040, .060), (.032, .030)], mat, n=14)
        g.lathe([(.0385, .053), (0, .053)], drink, n=14)
        g.tube([(.040, 0, .050), (.062, 0, .050), (.060, 0, .028), (.034, 0, .024)], .0042, mat, n=4, caps=(False, False))
        if band:
            g.lathe([(.0425, .050), (.0438, .055)], band, n=14)


def teapot(g, mat='white', band='lavd', s=1.0):
    with g.at(k=s):
        g.lathe([(.042, 0), (.068, .018), (.078, .050), (.068, .086), (.042, .102), (.042, .106)], mat, n=16)
        g.lathe([(.044, .104), (.036, .116), (.013, .122), (.010, .130), (.016, .139), (0, .145)], mat, n=12)
        g.tube([(.066, 0, .042), (.100, 0, .058), (.120, 0, .102)], [.015, .011, .008], mat, n=6, caps=(False, False))
        g.tube([(-.064, 0, .088), (-.106, 0, .092), (-.118, 0, .056), (-.070, 0, .030)], .0072, mat, n=5, caps=(False, False))
        g.lathe([(.0785, .044), (.0795, .050), (.0785, .057)], band, n=16)


def tray(g, w=.42, d=.28, mat='Walnut'):
    g.slab(rrect(-w / 2, w / 2, -d / 2, d / 2, .04, 3), 0, .010, mat, b=.003, bot=False)
    for y0, y1, x0, x1 in ((-d / 2, -d / 2 + .012, -w / 2 + .03, w / 2 - .03), (d / 2 - .012, d / 2, -w / 2 + .03, w / 2 - .03), (-d / 2 + .03, d / 2 - .03, -w / 2, -w / 2 + .012), (-d / 2 + .03, d / 2 - .03, w / 2 - .012, w / 2)):
        g.box(x0, x1, y0, y1, .008, .028, mat, b=.003, skip='d')


def biscuits(g):
    """一碟小饼干。"""
    g.lathe([(.05, 0), (.085, .012), (.083, .017), (0, .010)], 'white', n=16)
    for i in range(6):
        a = i * 1.05
        with g.at(math.cos(a) * .042, math.sin(a) * .042, .013, rz=i * 40, rx=10 + (i % 3) * 5):
            g.lathe([(.020, 0), (.022, .004), (.020, .009), (0, .010)], ('honey', 'brown', 'sakura')[i % 3], n=8)


def papers(g, n=3, name=None, w=.21, h=.297, th=.004, turn=6, cover='paper'):
    """一摞纸，最上面可以是印好的。"""
    z = 0
    for i in range(n):
        t = th * g.R.uniform(.7, 1.6)
        with g.at(g.R.uniform(-.008, .008), g.R.uniform(-.008, .008), z, rz=g.R.uniform(-turn, turn)):
            g.box(-w / 2, w / 2, -h / 2, h / 2, 0, t, cover, b=.0008, skip='d')
            if i == n - 1 and name:
                g.quad((-w / 2, -h / 2, t + .0016), (w / 2, -h / 2, t + .0016), (w / 2, h / 2, t + .0016), (-w / 2, h / 2, t + .0016), 'print:' + name)
        z += t
    return z


def binders(g, x0, x1, y=0, z=0, maxh=.33, back=False):
    g.bookrow(x0, x1, y, z, rows=(5,), depth=.24, maxh=maxh, gap=.10, group=(3, 7), back=back, ends=True)


def tentcard(g, name, w=None):
    """三角立牌，两面都印。"""
    pw, ph = g.size(name)
    w = w or pw
    h = ph * w / pw
    for rz in (0, 180):
        with g.at(rz=rz), g.at(0, -h * .28, 0, rx=-15.8):
            g.quad((-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, 0, h), (-w / 2, 0, h), 'print:' + name)
    for sx in (-1, 1):
        g.quad((sx * w / 2, -h * .28, 0), (sx * w / 2, h * .28, 0), (sx * w / 2, h * .009, h * .96), (sx * w / 2, -h * .009, h * .96), 'white', n=(sx, 0, 0))


def nameblock(g, name):
    """木座的名牌，斜面朝 -y。"""
    w, h = g.size(name)
    g.box(-w / 2 - .02, w / 2 + .02, -.035, .035, 0, .018, 'walnut', b=.005, skip='d')
    with g.at(0, -.012, .016, rx=-14):
        g.box(-w / 2 - .006, w / 2 + .006, -.004, .006, 0, h + .012, 'brass', b=.002, skip='d')
        g.art(name, 0, h / 2 + .006, -.0062)


def banker(g, s=1.0):
    """绿罩台灯。"""
    with g.tag('绿罩台灯'), g.at(k=s):
        g.box(-.085, .085, -.052, .052, 0, .020, 'brass', b=.007 if g.q > .9 else 0, skip='d')
        g.lathe([(.018, .018), (.009, .036), (.009, .266), (.014, .292)], 'brass', n=8)
        P, UV = [], []
        for x, k in ((-.150, .72), (-.128, 1), (.128, 1), (.150, .72)):
            P.append([(x, math.cos(t) * .072 * k, .292 + math.sin(t) * .056 * k) for t in np.linspace(-.22, PI + .22, 7)])
            UV.append([(.5, .25 + .6 * abs(math.sin(t))) for t in np.linspace(0, PI, 7)])
        full = g.q > .9
        g.surf(P, 'sign:greenlamp', both=full, thick=.004, UV=UV)
        for e, sg in ((0, -1), (3, 1)):
            g.emit(P[e], [(0, i, i + 1) for i in range(1, 6)], 'sign:greenlamp', [(sg, 0, 0)] * 7)
        if full:
            g.box(-.120, .120, -.022, .022, .282, .296, 'sign:warm', b=0, skip='u')
        else:                                                           # 远看的：灯罩下口直接是一片亮
            g.quad((-.128, .070, .2805), (.128, .070, .2805), (.128, -.070, .2805), (-.128, -.070, .2805), 'sign:warm', n=(0, 0, -1))
        g.tube([(.055, -.02, .285), (.055, -.02, .195)], .0022, 'brass', n=3, caps=(False, False))


def globe(g, name='globe', r=.17, h=.10):
    """木座地球仪。"""
    with g.tag('地球仪'):
        g.lathe([(r * .75, 0), (r * .80, .012), (r * .55, .026), (.020, .040), (.014, h)], 'walnut', n=16)
        with g.at(0, 0, h + r * 1.06, ry=23):
            n = 12
            t = np.linspace(-PI / 2, PI / 2, 9)
            P = [[(math.cos(a) * math.cos(b) * r, math.cos(a) * math.sin(b) * r, math.sin(a) * r) for b in np.linspace(0, 2 * PI, n + 1)] for a in t]
            UV = [[(j / n, i / 8) for j in range(n + 1)] for i in range(9)]
            N = unit(np.array(P))
            N[0], N[-1] = (0, 0, -1), (0, 0, 1)
            g.surf(P, 'print:' + name, UV=UV, N=N)
            g.tube(arc3((0, 0, 0), r * 1.10, -92, 92, 12), .008, 'brass', n=5)
            g.tube([(0, 0, -r * 1.12), (0, 0, r * 1.12)], .005, 'brass', n=5)


# ---------------------------------------------------------------- 学生会室
def whiteboard(g, name='white', z0=.86):
    """带轮子的白板，正面朝 -y。"""
    w, h = g.size(name)
    with g.tag('白板'):
        g.art(name, 0, z0 + h / 2, -.0135)
        g.frame(-w / 2 - .03, w / 2 + .03, z0 - .03, z0 + h + .03, -.020, .016, .032, 'alum', b=.007, back=True)
        g.quad((w / 2, .012, z0), (-w / 2, .012, z0), (-w / 2, .012, z0 + h), (w / 2, .012, z0 + h), 'grey1')
        g.box(-w / 2 + .1, w / 2 - .1, -.105, -.0204, z0 - .037, z0 - .020, 'alumd', b=.005)
        g.box(-w / 2 + .1, w / 2 - .1, -.108, -.098, z0 - .035, z0 - .010, 'alumd', b=.003)
        for i, c in enumerate(('ink', 'red', 'blue', 'term')):
            with g.at(-w * .30 + i * .15, -.060, z0 - .0125, rz=g.R.uniform(-8, 8), ry=90):
                g.lathe([(0, -.062), (.0075, -.062), (.0075, .035), (.009, .036), (.009, .062), (0, .063)], c, n=7)
        with g.at(w * .22, -.060, z0 - .0205):
            g.box(-.065, .065, -.026, .026, 0, .020, 'grey1', b=.004, skip='d')
            g.box(-.065, .065, -.026, .026, .020, .042, 'lavd', b=.008, skip='d')
        for sx in (-1, 1):
            x = sx * (w / 2 + .055)
            g.box(x - .022, x + .022, -.018, .018, .10, z0 + h * .62, 'silver', b=.005, cut=dict(z=[.3]))
            g.box(x - .024, x + .024, -.30, .30, .070, .108, 'silver', b=.008)
            g.box(min(x, sx * (w / 2 + .02)), max(x, sx * (w / 2 + .02)), -.0105, .0095, z0 + h * .5 - .02, z0 + h * .5 + .02, 'silver', b=.003, skip='lr')
            for y in (-.27, .27):
                g.box(x - .012, x + .012, y - .030, y + .030, 0, .060, 'rubber', b=.014)
        g.box(-w / 2 - .055, w / 2 + .055, -.012, .012, .20, .235, 'silver', b=.004, skip='lr')
    g.solid(-w / 2 - .09, w / 2 + .09, -.12, .12, 0, z0 + h)


def flagstand(g, name='flag', h=2.10, side=1):
    """立在底座上的旗子，布垂下来。"""
    w, hh = g.size(name)
    with g.tag('旗子'):
        g.lathe([(.17, 0), (.17, .018), (.11, .040), (.045, .055), (.032, .12), (.018, .125)], 'gold', n=18)
        with g.at(0, 0, .06, ry=side * 3):
            g.lathe([(.013, 0), (.013, h - .06)], 'walnut', n=8)
            with g.at(z=h - .06):
                g.lathe([(.013, -.02), (.024, 0), (.013, .02), (.022, .045), (.010, .085), (0, .11)], 'gold', n=10)
            m, n = 8, 15
            P, UV, G = [], [], []
            for i in range(m):
                v = i / (m - 1)
                row = []
                for j in range(n):
                    u = j / (n - 1)
                    row.append((side * (.014 + w * .70 * u ** .9), -.055 * math.sin(u * PI * 4.2 + v * .9) * min(1, u * 2.2) * (.75 + .5 * v), h - .20 - hh * v - w * .30 * u ** 1.35))
                    UV.append((u if side > 0 else 1 - u, 1 - v))
                    G.append(.6 * u)
                P.append(row)
            g.surf(P, 'print:' + name, both=True, thick=.0008, UV=UV, sway=G)
    g.solid(-.15, .15, -.15, .15, 0, h)


def file_cab(g, w=.48, d=.60, h=1.32, n=4, mat='lockg', label=None):
    """铁皮文件柜，n 个抽屉，带标签框。"""
    with g.tag('文件柜'):
        cab(g, w, d, h, mat, [(0, 1, i / n, (i + 1) / n, 'drawer', '') for i in range(n)], plinth=.05, face=mat)
        for i in range(n):
            z = .05 + (h - .05) * (i + .5) / n
            g.box(-w * .22, w * .22, -d / 2 - .020, -d / 2 - .012, z + .030, z + .075, 'steel', b=.003, skip='b')
            g.quad((-w * .19, -d / 2 - .0218, z + .036), (w * .19, -d / 2 - .0218, z + .036), (w * .19, -d / 2 - .0218, z + .069), (-w * .19, -d / 2 - .0218, z + .069), 'paper')
            pull(g, 0, z - .035, -d / 2 - .014, .16, 'steel')
        g.box(w / 2 - .055, w / 2 - .035, -d / 2 - .020, -d / 2 - .012, h - .075, h - .055, 'chrome', b=.004, skip='b')


def shield(g, name=None, w=.20, mat='walnut'):
    """木盾奖牌，立在小架上。"""
    with g.at(rx=-12):
        pts = [(-w / 2, .02), (-w * .30, .0), (w * .30, .0), (w / 2, .02), (w / 2, w * 1.0), (w * .28, w * 1.14), (0, w * 1.22), (-w * .28, w * 1.14), (-w / 2, w * 1.0)]
        g.panel([(p[0], .001 + p[1]) for p in pts], -.010, .008, mat, b=.004)
        g.panel(circle(w * .30, 14, 0, w * .66), -.018, -.010, 'gold', b=.004, back=False)
        g.box(-w * .30, w * .30, -.015, -.010, .035, .070, 'goldl', b=.002, skip='b')


# ---------------------------------------------------------------- 图书馆
def stack(g, L, d=.62, h=2.35, n=None, levels=6, mat='Walnut', calls=(None, None), rows=((0, 1, 2, 3), (1, 3)), fine=()):
    """双面高书架，沿 x 长 L，居中。calls 是两头端板的分类牌。fine：哪些 (面, 层) 逐本做。"""
    n = n or max(1, round(L / .95))
    t, zb = .045, .11
    with g.tag('书架'):
        dz = (h - zb - .05) / levels
        zs = [zb + i * dz for i in range(levels)]
        for sx in (-1, 1):
            a, b = sorted((sx * L / 2, sx * (L / 2 - t)))
            g.box(a, b, -d / 2 - .008, d / 2 + .008, 0, h, mat, b=.006, skip='du', grain='z', cut=dict(z=[.12]))
            with g.at(sx * L / 2, 0, 0, rz=sx * 90):                     # 端板镶板
                for z0, z1 in (((.18, 1.05), (1.13, h - .12)) if g.q > .9 else ((.18, 1.42), (1.77, h - .12))):
                    g.frame(-d / 2 + .05, d / 2 - .05, z0, z1, -.012, 0, .030, mat, b=.005 if g.q > .9 else 0)
                nm = calls[0 if sx < 0 else 1]
                if nm:
                    g.box(-.245, .245, -.022, 0, 1.50, 1.69, 'brass', b=.004 if g.q > .9 else 0, skip='b')
                    g.art(nm, 0, 1.595, -.0242)
        g.box(-L / 2 - .035, L / 2 + .035, -d / 2 - .035, d / 2 + .035, h, h + .050, mat, b=.012, grain='x')
        g.box(-L / 2 - .015, L / 2 + .015, -d / 2 - .015, d / 2 + .015, h - .045, h + .001, mat, b=.006 if g.q > .9 else 0, skip='u', grain='x')
        g.box(-L / 2 + t, L / 2 - t, -d / 2 + .02, d / 2 - .02, 0, zb - .02, mat, b=0, skip='lrdu', grain='x')
        for z in zs:
            g.box(-L / 2 + t, L / 2 - t, -d / 2 + .004, d / 2 - .004, z - .024, z, mat, b=0, skip='lr', grain='x')
        bw = (L - 2 * t) / n
        for i in range(1, n):
            x = -L / 2 + t + bw * i
            g.box(x - .012, x + .012, -d / 2 + .006, d / 2 - .006, zb, h - .04, mat, b=0, skip='ud', grain='z')
        for f in (0, 1):
            with g.at(rz=180 * f):
                g.quad((-L / 2 + t, -.004, zb), (L / 2 - t, -.004, zb), (L / 2 - t, -.004, h - .045), (-L / 2 + t, -.004, h - .045), 'brownd', t=.3)
                for j, z in enumerate(zs):
                    for i in range(n):
                        x0 = -L / 2 + t + bw * i + .013
                        g.bookrow(x0, x0 + bw - .026, -d / 2 + .030, z, rows=rows[(i + j) % len(rows)] if (i * 7 + j * 3) % 5 else (4,), h=(.20, dz - .06), depth=min(.19, d / 2 - .045), maxh=dz - .035, top=z < 1.9, fine=(f, j) in fine, group=(6, 13), gap=.10, loose=.05 if (i + j * 2 + f) % 4 else .28)
    g.solid(-L / 2 - .02, L / 2 + .02, -d / 2 - .02, d / 2 + .02, 0, h)


def wallcase(g, L, d=.32, h=2.45, n=None, levels=6, mat='Walnut', rows=((0, 1, 2, 3), (1, 3)), low=0, base=.11, call=None, fine=(), crown=True, group=(6, 13), topmax=1.9, col=True):
    """靠墙书架，背在 +y。low：最下面 low 米是柜门。"""
    n = n or max(1, round(L / .95))
    t = .040
    with g.tag('壁架'):
        zb = low or base
        dz = (h - zb - .05) / levels
        y0, y1 = -d / 2, d / 2
        for a, b in ((-L / 2, -L / 2 + t), (L / 2 - t, L / 2)):
            g.box(a, b, y0, y1, 0, h, mat, b=.005 if g.q > .9 else 0, skip='dub', grain='z', cut=dict(z=[.12]))
        if crown:
            g.box(-L / 2 - .025, L / 2 + .025, y0 - .030, y1, h, h + .050, mat, b=.012, skip='b', grain='x')
            g.box(-L / 2 - .010, L / 2 + .010, y0 - .014, y1, h - .045, h + .001, mat, b=.006 if g.q > .9 else 0, skip='ub', grain='x')
        else:
            g.box(-L / 2 - .004, L / 2 + .004, y0 - .004, y1, h - .03, h + .002, mat, b=.005, skip='b', grain='x')
        g.box(-L / 2 + t, L / 2 - t, y0 + .02, y1, 0, .08, mat, b=0, skip='lrdub', grain='x')
        g.quad((-L / 2 + t, y1 - .012, zb), (L / 2 - t, y1 - .012, zb), (L / 2 - t, y1 - .012, h - .04), (-L / 2 + t, y1 - .012, h - .04), 'brownd', t=.3)
        bw = (L - 2 * t) / n
        for i in range(1, n):
            x = -L / 2 + t + bw * i
            g.box(x - .012, x + .012, y0 + .004, y1 - .006, zb, h - .04, mat, b=0, skip='udb', grain='z')
        for j in range(levels):
            z = zb + j * dz
            g.box(-L / 2 + t, L / 2 - t, y0 + .003, y1 - .006, z - .024, z, mat, b=0, skip='lrb', grain='x')
            for i in range(n):
                x0 = -L / 2 + t + bw * i + .013
                g.bookrow(x0, x0 + bw - .026, y0 + .030, z, rows=rows[(i + j) % len(rows)] if (i * 5 + j * 3) % 7 else (4,), h=(.20, dz - .06), depth=min(.19, d - .05), maxh=dz - .035, top=z < topmax, fine=(i, j) in fine, group=group, gap=.10, loose=.05 if (i + j * 2) % 4 else .28)
        if low:
            for i in range(n):
                x0 = -L / 2 + t + bw * i
                for q in (0, 1):
                    a = x0 + .006 + (bw / 2) * q
                    b = a + bw / 2 - .010
                    g.box(a, b, y0 - .004, y0 + .012, .085, low - .030, mat, b=.004, skip='b', grain='z')
                    g.box(a + .05, b - .05, y0 - .010, y0 - .004, .135, low - .080, mat, b=.005, skip='b', grain='z')
                    with g.at((b - .026) if q == 0 else (a + .026), y0 - .004, low * .62, rx=90):
                        g.lathe([(.006, 0), (.006, .010), (.011, .014), (.011, .020), (0, .023)], 'brass', n=8)
    if col:
        g.solid(-L / 2, L / 2, -d / 2 - .01, d / 2, 0, h)


def readtable(g, w=3.0, d=1.1, h=.74, mat='Honey', leg='Walnut', col=True):
    """阅览长桌：车圆的桌腿、束腰、踏脚横档。"""
    with g.tag('阅览桌'):
        g.slab(rrect(-w / 2, w / 2, -d / 2, d / 2, .06, 4 if g.q > .9 else 2), h - .042, h, mat, b=.011)
        g.box(-w / 2 + .10, w / 2 - .10, -d / 2 + .10, d / 2 - .10, h - .125, h - .040, leg, b=.004, skip='ud', grain='x')
        for x in (-w / 2 + .14, w / 2 - .14):
            for y in (-d / 2 + .14, d / 2 - .14):
                with g.at(x, y):
                    g.box(-.042, .042, -.042, .042, h - .150, h - .040, leg, b=0, skip='u', grain='z')
                    g.lathe([(.022, 0), (.036, .50), (.024, .545), (.036, .565), (.036, h - .148)], leg, n=10)
            g.box(x - .018, x + .018, -d / 2 + .16, d / 2 - .16, .16, .205, leg, b=.004, skip='fb', grain='y')
        g.box(-w / 2 + .15, w / 2 - .15, -.022, .022, .165, .200, leg, b=.004, skip='lr', grain='x')
    if col:
        g.solid(-w / 2, w / 2, -d / 2, d / 2, 0, h)


def railing(g, L, h=1.02, mat='Walnut', bal='noir', step=.23, posts=2.6, ends=(True, True), col=True):
    """回廊栏杆，沿 x 从 0 到 L，居中在 y=0。"""
    with g.tag('栏杆'):
        g.box(0, L, -.045, .045, h - .055, h, mat, b=.016, grain='x', skip='lr', cut=dict(x=[L * i / 4 for i in range(1, 4)]))
        g.box(0, L, -.025, .025, .070, .110, mat, b=.005, grain='x', skip='lr')
        k = max(1, round(L / posts))
        xs = [L * i / k for i in range(k + 1)]
        for i, x in enumerate(xs):
            if (i == 0 and not ends[0]) or (i == k and not ends[1]):
                continue
            g.box(x - .050, x + .050, -.050, .050, 0, h + .040, mat, b=.007 if g.q > .9 else 0, skip='ud', grain='z')
            g.box(x - .062, x + .062, -.062, .062, h + .040, h + .062, mat, b=.008 if g.q > .9 else 0, grain='x')
        for a, b in zip(xs, xs[1:]):
            m = max(1, round((b - a - .1) / step))
            for j in range(1, m):
                x = a + .05 + (b - a - .1) * j / m
                g.box(x - .008, x + .008, -.008, .008, .110, h - .055, bal, b=0, skip='ud')
                if j % (3 if g.q > .9 else 5) == 1:
                    g.box(x - .012, x + .012, -.012, .012, h * .60, h * .60 + .04, 'brass', b=0, skip='d')
    if col:
        g.solid(-.02, L + .02, -.07, .07, 0, 1.15)


def column(g, h, r=.17, mat='Stone', n=16, col=True):
    """石柱：方座、圆柱身、柱头。"""
    with g.tag('柱子'):
        g.box(-r * 1.55, r * 1.55, -r * 1.55, r * 1.55, 0, .16, mat, b=.015, skip='d')
        g.lathe([(r * 1.40, .16), (r * 1.02, .28), (r * .92, h - .40), (r * 1.10, h - .385), (r * 1.10, h - .345), (r * .96, h - .33), (r * 1.45, h - .13)], mat, n=n, smooth=40)
        g.box(-r * 1.6, r * 1.6, -r * 1.6, r * 1.6, h - .13, h, mat, b=.015, skip='u')
    if col:
        g.solid(-r * 1.35, r * 1.35, -r * 1.35, r * 1.35, 0, h)


def cardcab(g, w=2.4, d=.46, h=1.12, cols=10, rows=6, mat='Walnut'):
    """卡片柜：一格格小抽屉，铜标签框。"""
    with g.tag('卡片柜'):
        g.box(-w / 2, w / 2, -d / 2, d / 2, .16, h - .03, mat, b=.006, skip='bdu', grain='z')
        g.box(-w / 2 - .02, w / 2 + .02, -d / 2 - .02, d / 2, h - .03, h, mat, b=.010, skip='b', grain='x')
        g.box(-w / 2 - .012, w / 2 + .012, -d / 2 - .012, d / 2, .12, .165, mat, b=.008, skip='b', grain='x')
        for sx in (-1, 1):
            for sy in (-1, 1):
                with g.at(sx * (w / 2 - .06), sy * (d / 2 - .06)):
                    g.lathe([(.018, 0), (.032, .12)], mat, n=8)
        cw, rh = (w - .06) / cols, (h - .03 - .19) / rows
        for r in range(rows):
            for c in range(cols):
                x0, z0 = -w / 2 + .03 + cw * c, .19 + rh * r - .008
                g.box(x0 + .006, x0 + cw - .006, -d / 2 - .012, -d / 2, z0 + .006, z0 + rh - .006, 'Honey', b=.004 if g.q > .9 else 0, skip='b', grain='x')
                k = (r * 5 + c * 7) % 12
                g.art(f'drawer{k}', x0 + cw / 2, z0 + rh * .60, -d / 2 - .0140, w=min(.11, cw * .55))
                g.box(x0 + cw / 2 - .013, x0 + cw / 2 + .013, -d / 2 - .026, -d / 2 - .012, z0 + rh * .20, z0 + rh * .20 + .012, 'brass', b=0, skip='b')
    g.solid(-w / 2, w / 2, -d / 2, d / 2, 0, h)


def ladder(g, h=2.5, w=.46, lean=12):
    """书架梯。"""
    with g.tag('梯子'), g.at(rx=-lean):
        for x in (-w / 2, w / 2):
            g.box(x - .018, x + .018, -.032, .032, 0, h, 'Honey', b=.005, skip='d', grain='z')
        n = int(h / .28)
        for i in range(1, n + 1):
            z = i * .28 - .02
            g.box(-w / 2 + .018, w / 2 - .018, -.036, .036, z - .012, z + .012, 'Honey', b=.004, skip='lr', grain='x')


def cart(g, w=.86, d=.42, h=.98, mat='Honey'):
    """还书车。"""
    with g.tag('书车'):
        for sx in (-1, 1):
            g.panel(rrect(sx * w / 2 - .014, sx * w / 2 + .014, .10, h, .01, 1), -d / 2, d / 2, mat, b=.005)
            for y in (-d / 2 + .06, d / 2 - .06):
                g.box(sx * (w / 2 - .02) - .012, sx * (w / 2 - .02) + .012, y - .030, y + .030, 0, .104, 'rubber', b=.014)
        for z in (.16, .52):
            g.box(-w / 2 + .014, w / 2 - .014, -.006, .006, z, z + .30, mat, b=.003, skip='lrd', grain='x')
            g.box(-w / 2 + .014, w / 2 - .014, -d / 2, d / 2, z - .020, z, mat, b=.004, skip='lr', grain='x')
            for f in (0, 1):
                with g.at(rz=180 * f):
                    g.bookrow(-w / 2 + .02, w / 2 - .03, -d / 2 + .015, z, rows=(0, 1, 2, 3), h=(.19, .26), depth=.17, loose=.22, gap=.3)
        g.box(-w / 2 + .014, w / 2 - .014, -d / 2, d / 2, h - .10, h - .08, mat, b=.004, skip='lr', grain='x')
        with g.at(-.12, 0, h - .08):
            g.bookstack(3, rows=(1, 2, 3))
    g.solid(-w / 2, w / 2, -d / 2, d / 2, 0, h)


def ringlamp(g, x, y, z, H, r=.95, n=6, rng=8.0):
    """铁环吊灯，一圈小灯。"""
    with g.into('Ceiling'), g.tag('吊灯'), g.at(x, y, z):
        for rr, zz, w in ((r, 0, .022), (r * .55, .30, .016)):
            m = 24 if g.q > .9 else 20
            sec = [(rr - w * .5, zz - w * 1.6), (rr + w * .5, zz - w * 1.6), (rr + w * .5, zz + w * 1.6), (rr - w * .5, zz + w * 1.6), (rr - w * .5, zz - w * 1.6)]
            g.lathe(sec, 'bronze', n=m, smooth=10)
        for i in range(n):
            a = 2 * PI * i / n
            for rr, zz, on in ((r, 0, True), (r * .55, .30, i % 2 == 0)):
                if on:
                    with g.at(math.cos(a) * rr, math.sin(a) * rr, zz + .035):
                        g.lathe([(.012, 0), (.036, .014), (.016, .024)] if g.q > .9 else [(.010, 0), (.036, .022)], 'brass', n=7)
                        g.lathe([(.017, .024), (.017, .085)], 'ivory', n=6)
                        g.lathe([(.008, .085), (.020, .112), (0, .165)], 'Lamp', n=6)
        for i in range(4):
            a = PI / 4 + PI / 2 * i
            g.tube([(math.cos(a) * r, math.sin(a) * r, .03), (math.cos(a) * r * .55, math.sin(a) * r * .55, .34), (0, 0, .95)], .007, 'bronze', n=4, caps=(False, False))
        g.lathe([(.007, .93), (.035, .95), (.012, .99), (.009, H - z - .04)], 'bronze', n=8)
        with g.at(z=H - z, rx=180):
            g.lathe([(.075, 0), (.070, .020), (.030, .040), (0, .045)], 'bronze', n=12)
    g.lamp((x, y, z - .1), '#FFE3B0', rng)


def kiosk(g, scr='sign:search', head=None):
    """检索机：斜面屏幕的立式台子。"""
    with g.tag('检索机'):
        g.slab(rrect(-.22, .22, -.17, .17, .04, 3), 0, .03, 'slate', b=.008, bot=False)
        g.box(-.15, .15, -.08, .12, .03, .98, 'Walnut', b=.010, skip='d', grain='z')
        with g.at(0, -.02, 1.00, rx=-28):
            g.panel(rrect(-.24, .24, 0, .32, .02, 2), -.02, .02, 'ink', b=.006)
            g.quad((-.225, -.0218, .015), (.225, -.0218, .015), (.225, -.0218, .305), (-.225, -.0218, .305), scr)
        g.box(-.20, .20, -.22, -.04, .955, .985, 'Walnut', b=.006, grain='x')
        with g.at(0, -.13, .986):
            with g.at(k=.85):
                keyboard(g)
        if head:
            w, h = g.size(head)
            g.box(-w / 2 - .01, w / 2 + .01, .06, .085, 1.42, 1.42 + h + .02, 'walnut', b=.005)
            g.art(head, 0, 1.43 + h / 2, .0585)
            g.box(-.015, .015, .065, .080, .97, 1.42, 'walnut', b=.003, skip='ud')
    g.solid(-.22, .22, -.22, .17, 0, 1.3)


# ---------------------------------------------------------------- 保健室
def bed(g, blanket='cloth:blanket', fold='cloth:sheet', L=2.0, w=.96, h=.52, tuck=.62, tag=None, seed=0):
    """病床：头在 +y。白铁管床架、床垫、被子叠着翻开一角。"""
    with g.tag('病床'):
        for y, hh in ((L / 2, 1.02), (-L / 2, .80)):
            g.tube(fillet([(-w / 2, y, .08), (-w / 2, y, hh), (w / 2, y, hh), (w / 2, y, .08)], .10, 4), .018, 'white', n=8, caps=(False, False))
            for z in (.38, hh - .16):
                g.tube([(-w / 2, y, z), (w / 2, y, z)], .011, 'white', n=6, caps=(False, False))
            for i in range(5):
                x = -w / 2 + w * (i + 1) / 6
                g.tube([(x, y, .38), (x, y, hh - .16)], .007, 'white', n=5, caps=(False, False))
            for x in (-w / 2, w / 2):
                g.box(x - .014, x + .014, y - .032, y + .032, 0, .075, 'grey4', b=.014)
        g.box(-w / 2, w / 2, -L / 2, L / 2, .30, .36, 'grey1', b=.008)
        g.slab(rrect(-w / 2 + .01, w / 2 - .01, -L / 2 + .03, L / 2 - .03, .06, 4), .36, h, 'cloth:sheet', b=.035)
        with g.at(0, L / 2 - .27, h - .006, rx=5):
            g.puff(.62, .38, .13, 'cloth:pillow', e=.55, nu=20, nv=7)
        # 被子：铺到胸口，两边垂下
        y0, y1 = -L / 2 + .02, L / 2 - tuck
        P, m = [], 9
        prof = [(-w / 2 - .035, h - .20), (-w / 2 - .038, h - .05), (-w / 2 - .005, h + .022), (-w / 2 + .10, h + .040), (0, h + .048), (w / 2 - .10, h + .040), (w / 2 + .005, h + .022), (w / 2 + .038, h - .05), (w / 2 + .035, h - .20)]
        for i in range(m):
            v = i / (m - 1)
            y = y0 + (y1 - y0) * v
            row = []
            for j, (x, z) in enumerate(prof):
                wob = .010 * math.sin(v * 9 + j * 1.3 + seed) if 1 < j < 7 else .012 * math.sin(v * 14 + j + seed)
                row.append((x + (wob if j in (0, 1, 7, 8) else 0), y, z + (wob if 1 < j < 7 else -.02 * math.sin(v * 7 + j))))
            P.append(row)
        g.surf(P, blanket, both=False, t=np.tile([.35, .5, .7, .72, .74, .72, .7, .5, .35], (m, 1)))
        Q = []                                                          # 翻折边：厚厚一条，露出白里子
        for y, dz in ((y1 - .16, .002), (y1 - .155, .026), (y1 - .06, .034), (y1 + .006, .026), (y1 + .016, .0), (y1 + .004, -.03)):
            Q.append([(x * 1.022, y, z + dz + .003) for x, z in prof])
        g.surf(Q, fold)
        P0 = [(p[0], y0 - .004, p[2]) for p in P[0]]                       # 床尾垂下来的一截
        g.surf([[(p[0] * .99, y0 - .012, min(p[2], h) - .17) for p in P0], P0], blanket, t=np.array([[.4] * 9, [.68] * 9]))
        if tag:
            g.box(-.09, .09, -L / 2 - .024, -L / 2 - .012, .54, .64, 'white', b=.003)
            g.art(tag, 0, .59, -L / 2 - .0262)
    g.solid(-w / 2 - .02, w / 2 + .02, -L / 2 - .03, L / 2 + .03, 0, h + .04)


def medbox(g, i, s=1.0, back=False):
    w, h, d = .15 * s, .10 * s, .065 * s
    g.box(-w / 2, w / 2, -d / 2, d / 2, 0, h, 'white', b=0, skip='d' if back else 'db')
    g.art(f'med{i % 18}', 0, h / 2, -d / 2 - .0016, w=w - .002)


def bottle(g, mat='amber', r=.028, h=.12, cap='white', label=True):
    g.lathe([(r * .92, 0), (r, .006), (r, h * .62), (r * .45, h * .76), (r * .45, h * .82)], mat, n=10)
    g.lathe([(r * .55, h * .82), (r * .55, h), (0, h)], cap, n=8)
    if label:
        g.lathe([(r * 1.07, h * .16), (r * 1.07, h * .52)], 'paper', n=10)


def basin_unit(g, w=.80, d=.50, h=.80, mat='white', top='ice'):
    """洗手台：柜子、陶瓷盆、龙头。"""
    cab(g, w, d, h, mat, [(0, .5, 0, 1, 'door', 'r'), (.5, 1, 0, 1, 'door', 'l')], top=top, plinth=.08, face=mat)
    with g.tag('洗手台'):
        n = 20
        P = []
        for r, z in ((1.0, .0), (1.02, .020), (.97, .024), (.88, .010), (.80, -.05), (.45, -.10), (.08, -.11)):
            P.append([(math.cos(2 * PI * i / n) * .23 * r, -.03 + math.sin(2 * PI * i / n) * .17 * r, h + .001 + max(z, -.0) if r > .9 else h + .024 + z * .20) for i in range(n)])
        g.surf(P, 'white', closed=True)
        with g.at(0, -.03, h + .0035):
            g.lathe([(.020, 0), (.018, .002), (0, .002)], 'chrome', n=10)
        with g.at(0, d / 2 - .085, h):
            g.tube(fillet([(0, 0, 0), (0, 0, .17), (0, -.13, .19), (0, -.14, .14)], .04, 3), .012, 'chrome', n=8)
            for sx, c in ((-1, 'blue'), (1, 'coral')):
                with g.at(sx * .10, 0, 0):
                    g.lathe([(.018, 0), (.014, .03), (.022, .036), (.022, .054), (0, .058)], 'chrome', n=10)
                    g.lathe([(.008, .058), (0, .060)], c, n=8)
        with g.at(.28, .08, h):
            g.lathe([(.030, 0), (.032, .01), (.032, .11), (.012, .13), (.012, .15)], 'mint', n=12)
            g.tube([(0, 0, .148), (0, 0, .170), (0, -.035, .170)], .005, 'white', n=5)


def mirror(g, x, z, w, h, y=0, mat='white'):
    with g.tag('镜子'):
        g.frame(x - w / 2 - .02, x + w / 2 + .02, z - h / 2 - .02, z + h / 2 + .02, y - .026, y, .022, mat, b=.005)
        g.quad((x - w / 2, y - .014, z - h / 2), (x + w / 2, y - .014, z - h / 2), (x + w / 2, y - .014, z + h / 2), (x - w / 2, y - .014, z + h / 2), 'mirror', t=(.2, .5, .95, .6))
        for a in (.10, .34):                                            # 两道斜的高光
            k = h * .30
            q = x - w / 2 + w * a
            g.quad((q, y - .0156, z - h * .34), (q + w * .10, y - .0156, z - h * .34), (min(q + w * .10 + k, x + w / 2 - .01), y - .0156, z + h * .36), (min(q + k, x + w / 2 - .02), y - .0156, z + h * .36), 'white', t=.9)


def scale(g):
    """体重秤：台面、立柱、大表盘。正面朝 -y。"""
    with g.tag('体重秤'):
        g.slab(rrect(-.20, .20, -.26, .24, .04, 3), 0, .075, 'white', b=.012, bot=False)
        g.slab(rrect(-.165, .165, -.225, .12, .03, 3), .075, .082, 'slate', b=.003, bot=False)
        for i in range(5):
            g.box(-.14, .14, -.19 + i * .062, -.182 + i * .062, .0815, .0845, 'grey4', b=0, skip='d')
        g.box(-.035, .035, .16, .22, .075, 1.12, 'white', b=.010, skip='d')
        with g.at(0, .19, 1.26, rx=90):
            g.lathe([(0, -.045), (.150, -.045), (.158, -.03), (.158, .030), (.146, .042), (.140, .034)], 'term', n=28)
            c = circle(.140, 28)
            g.emit([(p[0], p[1], .0345) for p in c], [(0, i, i + 1) for i in range(1, 27)], 'print:dial', [(0, 0, 1)] * 28, UV=[(.5 + p[0] / .28, .5 + p[1] / .28) for p in c])
            with g.at(z=.037, rz=62):
                g.slab([(-.006, -.02), (.006, -.02), (.002, .095), (-.002, .095)], 0, .003, 'red', b=.001)
            g.lathe([(.012, .034), (.012, .044), (0, .046)], 'slate', n=10)
    g.solid(-.2, .2, -.26, .24, 0, .08)
    g.solid(-.06, .06, .14, .24, 0, 1.4)


def height_gauge(g):
    """量身高的立尺，正面朝 -y。"""
    w, h = g.size('height')
    with g.tag('身高尺'):
        g.slab(rrect(-.20, .20, -.36, .06, .03, 3), 0, .045, 'white', b=.010, bot=False)
        g.slab(rrect(-.17, .17, -.33, -.02, .02, 2), .045, .050, 'mint', b=.002, bot=False)
        g.box(-w / 2 - .02, w / 2 + .02, 0, .045, .04, .55 + h + .06, 'Birch', b=.008, skip='d', grain='z')
        g.art('height', 0, .57 + h / 2, -.0022)
        g.box(-w / 2 - .032, w / 2 + .032, -.02, .055, 1.72, 1.78, 'term', b=.008)
        g.box(-.05, .05, -.26, -.01, 1.735, 1.760, 'white', b=.006)
    g.solid(-.2, .2, -.36, .06, 0, .05)
    g.solid(-.1, .1, -.02, .06, 0, 2.1)


def trolley(g, w=.62, d=.42, h=.86):
    """护理推车。"""
    with g.tag('推车'):
        for x in (-w / 2, w / 2):
            for y in (-d / 2, d / 2):
                g.tube([(x, y, .045), (x, y, h)], .011, 'chrome', n=6, caps=(False, True))
                g.box(x - .012, x + .012, y - .026, y + .026, 0, .062, 'rubber', b=.012)
        for z in (.24, .80):
            g.slab(rrect(-w / 2, w / 2, -d / 2, d / 2, .02, 2), z - .014, z, 'steel', b=.004)
            g.tube(fillet([(-w / 2, -d / 2, z + .05), (w / 2, -d / 2, z + .05), (w / 2, d / 2, z + .05), (-w / 2, d / 2, z + .05)], .03, 2, closed=True), .005, 'chrome', n=4, closed=True)
        with g.at(-.16, .02, .80):
            g.slab(rrect(-.11, .11, -.08, .08, .02, 2), 0, .025, 'silver', b=.006, bot=False)
            for i in range(4):
                with g.at(-.06 + i * .04, 0, .030, rz=20 * i, rx=90):
                    g.lathe([(0, -.03), (.012, -.03), (.012, .03), (0, .03)], 'white', n=8)
        for i, c in enumerate(('amber', 'sky', 'brown')):
            with g.at(.05 + i * .075, .05, .80):
                bottle(g, c, .026, .11)
        with g.at(.10, -.10, .80, rz=8):
            medbox(g, 0, back=True)
        with g.at(-.10, 0, .24):
            medbox(g, 6, back=True)
        with g.at(.10, .02, .24):
            carton(g, .24, .20, .15, tape='sky', mat='white')
    g.solid(-w / 2 - .02, w / 2 + .02, -d / 2 - .02, d / 2 + .02, 0, h)


# ---------------------------------------------------------------- 窗外的院子（一楼用）
def garden(g, a, b, y=.2, trees=(), hedge=2.2, depth=13.0, path=(4.0, 6.0)):
    """一楼窗外：草地、小路、绿篱、樱花树。局部坐标，+y 是窗外。trees=[(x, y, 冠径, 高)]"""
    with g.into('V_0_1'), g.tag('院子'):
        ys = [y, path[0], path[1], depth]
        for (p, q), c in zip(zip(ys, ys[1:]), ('lawn', 'path', 'lawnd')):
            g.quad((a - 10, p, .02), (b + 10, p, .02), (b + 10, q, .02), (a - 10, q, .02), c, t=(.8, .8, .55, .55))
        for p in path:
            g.box(a - 10, b + 10, p - .06, p + .06, 0, .10, 'stone1', b=.02, skip='dlr')
        for k in range(int((b - a + 14) / 1.5)):
            x = a - 7 + k * 1.5
            with g.at(x, path[1] + 1.0 + g.R.uniform(-.15, .15), 0):
                for rz in (-24, 26):
                    with g.at(rz=rz):
                        P = [(q * .95, 0, v * 1.15) for v in (0, 1) for q in (-1, 1)]
                        g.leafpart(P, [(0, 1, 3), (0, 3, 2)], 'leaf:bush', np.tile((0, -.12, .99), (4, 1)), [(0, 0), (1, 0), (0, 1), (1, 1)], [.7, .7, 1, 1], [0, 0, .2, .2])
        for x, yy, w, h in trees:
            with g.at(x, yy, 0):
                R = g.R
                bend = R.uniform(-.25, .25)
                g.tube([(0, 0, 0), (bend * .4, 0, h * .22), (bend, .05, h * .46)], [.19, .13, .10], 'brown', n=8, caps=(False, False), t=.35)
                for q in (-1, 1):
                    g.tube([(bend * .8, .03, h * .38), (bend + q * w * .16, -.1, h * .56), (bend + q * w * .28, -.15, h * .72)], [.085, .055, .03], 'brown', n=6, caps=(False, False), t=.35)
                for i, (cx, cy, cz, k) in enumerate(((0, .25, .40, 1.0), (-.30, -.15, .38, .72), (.30, -.12, .42, .72), (0, -.35, .52, .66))):
                    for rz in (-30, 28):
                        with g.at(bend + cx * w, cy * w * .5, cz * h, rz=rz + R.uniform(-8, 8)):
                            s = w * k * .62
                            P = [(q * s, -.10 * s * (1 - abs(q)), v * s * 1.55) for v in (0, 1) for q in (-1, 0, 1)]
                            g.leafpart(P, [(m, d, c) for m, c, d in quads(np.arange(6).reshape(2, 3))], 'leaf:crown', np.tile((0, -.12, .99), (6, 1)), [((q + 1) / 2, v) for v in (0, 1) for q in (-1, 0, 1)], [.93] * 3 + [1] * 3, [.05] * 3 + [.3] * 3)
