"""2 年 C 班：9×8 米。后门是原点，黑板在东墙，面向黑板时窗在左手边（北）。"""
from furn import *

X0, X1, Y0, Y1, H = -1.7, 7.3, 0.0, 8.0, 3.2
WX, WZ = (-.9, 6.5), (.85, 2.85)
SUN = (-.46, .58, .67)
ROWS, COLS = (4.82, 3.62, 2.42, 1.22), (7.1, 5.5, 3.9, 2.3)
NAMES = ['程序', None, '温度', None, None, '向量', None, '权重', 'Claude', '你（陪伴生）', None, '常识', None, None, 'DeepSeek']
# 预览机位：(名字, 位置, 看向, 视角)
CAMS = [('后门进来', (-.35, .55, 1.6), (4.6, 5.4, 1.15), 78), ('窗边看黑板', (.1, 7.3, 1.6), (7.0, 3.6, 1.25), 74), ('讲台上看全班', (6.9, 2.6, 1.72), (.6, 5.6, .9), 78), ('Claude 的座位', (1.35, 6.05, 1.55), (3.0, 7.6, .85), 68),
        ('DeepSeek 的座位', (-.55, 3.15, 1.5), (1.9, 4.25, .75), 70), ('后墙学习园地', (2.0, 4.6, 1.6), (-1.7, 5.0, 1.35), 72), ('空着的桌子', (2.0, 1.2, 1.6), (3.9, 3.9, .65), 66), ('前排回头看窗', (5.35, 1.0, 1.6), (.8, 7.8, 1.45), 76)]
TOP = (2.8, 4.0)
WIDE = 16
DUSK = (0, 2)


def build(g):
    shell(g)
    front(g)
    back(g)
    south(g)
    for i, nm in enumerate(NAMES):
        seat(g, i, nm)
    layout(g)


def shell(g):
    with g.tag('地面'):
        g.patch((X0, Y0, 0), (1, 0, 0), (0, 1, 0), X1 - X0, Y1 - Y0, 'FloorWood', tol=.03, step=.085, cap=2600, uv0=(X0, Y0))
    g.solid(X0 - .2, X1 + .2, Y0 - .2, Y1 + .2, -.3, 0)
    with g.tag('墙'):
        with side(g, 'N', Y1) as w:
            wall(g, X0, X1, H, holes=[(*WX, *WZ)], low='birch', lowh=.76, lowt=.86)
            window(g, *WX, *WZ, bays=3, trans=.62, fy=.06)
            g.solid(*WX, -.02, .2, 0, H)
            # 窗帘盒
            g.box(X0 + .02, X1 - .02, -.24, -.0, 2.99, 3.10, 'trimw', b=.010, skip='b', cut=dict(x=[0, 2, 4, 6]))
            curtain_rail(g, -1.55, 7.15, -.17, 2.955, brackets=5)
            curtain(g, -1.32, -.36, .50, 2.95, -.185, tie='l', folds=7)
            curtain(g, 6.02, 7.08, .50, 2.95, -.185, tie='r', folds=7)
            curtain(g, 1.36, 1.78, .52, 2.95, -.185, folds=3, amp=.045)
            curtain(g, 3.82, 4.24, .52, 2.95, -.185, folds=3, amp=.045)
            for x in (2.80, 5.12):
                with g.at(x, 0, 0):
                    radiator(g)
            with g.at(.44, 0, 0):
                ragrack(g)
        with side(g, 'S', Y0) as w:
            holes = [(*w.r(-.9, .9), 0, 2.2), (*w.r(4.4, 6.0), 0, 2.2), (*w.r(1.5, 3.8), 2.35, 2.82)]
            wall(g, *w.r(X0, X1), H, holes=holes, low='wainw', lowh=.95)
            for a, b in ((-.9, .9), (4.4, 6.0)):
                threshold(g, *w.r(a, b))
                casing(g, *w.r(a, b), 0, 2.2, door=True)
            slide_door(g, *w.r(-.9, .9), 2.2, .21)
            slide_door(g, *w.r(4.4, 6.0), 2.2, .21, shut=True)
            lights(g, *w.r(1.5, 3.8), 2.35, 2.82, 3, out=True)
            switch(g, w.x(1.12), n=3)
        with side(g, 'E', X1) as w:
            wall(g, *w.r(Y0, Y1), H, low='wainw', lowh=.95)
            outlet(g, w.x(6.3))
        with side(g, 'W', X0) as w:
            wall(g, *w.r(Y0, Y1), H, low='wainw', lowh=.95)
            outlet(g, w.x(7.62), .62)
    ceiling(g, X0, X1, Y0, Y1, H)
    beam(g, X0, X1, 3.88, 4.12, H, .16, mat='Ceil')
    for x in (.3, 2.8, 5.0):
        for y in (2.05, 6.05):
            tube_light(g, x, y, H, L=1.3, rz=90, lamp=x != 2.8 or y > 3, rng=5.0)
    tube_light(g, 6.35, 4.0, H, L=1.9, rz=90, drop=.30, rng=4.5)
    cassette(g, 1.55, 5.0, H)
    with side(g, 'N', Y1) as w:
        backdrop(g, -1, 6.6, u0=.30)
        sakura_out(g, [(-.2, 2.4, 1.75, 4.4, 6, 'sakura1', False, 5), (2.5, 4.6, 2.55, 4.6, -6, 'sakura2', True, 6), (6.0, 2.7, 1.5, 4.4, -8, 'sakura1', True, -5), (3.4, 3.4, .1, 3.8, 8, 'sakura2', False, 14)])
        crowns(g, [(-4.5, 6, -2.4, 4.6, 4.4, 'crown'), (-.6, 7.4, -2.9, 4.8, 4.6, 'crown'), (3.0, 6.4, -3.0, 4.4, 4.2, 'crown'), (6.6, 7.0, -2.7, 4.8, 4.6, 'crown'), (10, 5.6, -2.4, 4.6, 4.4, 'crown')])
    porch(g, X0, 2.1, 'FloorHall', 2.75, deco=outside)


def outside(g, w):
    """后门外的走廊一角。"""
    g.paper('p_ai', w.x(1.35), 1.62, pins='coral')
    with g.thin():
        for a, b in ((-1.5, -.1),):
            g.frame(*w.r(a, b), 1.05, 2.35, -.02, 0, .05, 'alum', b=.004)
            g.quad((w.r(a, b)[0] + .05, -.006, 1.10), (w.r(a, b)[1] - .05, -.006, 1.10), (w.r(a, b)[1] - .05, -.006, 2.30), (w.r(a, b)[0] + .05, -.006, 2.30), 'View', uv=((.1, .32), (.21, .32), (.21, .72), (.1, .72)))
            g.box((w.r(a, b)[0] + w.r(a, b)[1]) / 2 - .02, (w.r(a, b)[0] + w.r(a, b)[1]) / 2 + .02, -.022, -.004, 1.10, 2.30, 'alum', b=.004, skip='bud')


def cassette(g, x, y, H, s=.92):
    """天花上的四面出风空调。"""
    with g.into('Ceiling'), g.tag('空调'), g.at(x, y, H):
        g.box(-s / 2, s / 2, -s / 2, s / 2, -.035, 0, 'white', b=.012, skip='u')
        for rz in range(4):
            with g.at(rz=90 * rz):
                g.box(-.30, .30, -s / 2 + .05, -s / 2 + .12, -.041, -.030, 'grey3', b=.004, skip='u')
                g.box(-.29, .29, -s / 2 + .075, -s / 2 + .105, -.047, -.038, 'white', b=.003, skip='u')
        for i in range(6):
            q = -.21 + i * .084
            g.box(-.25, .25, q - .012, q + .012, -.042, -.034, 'grey2', b=.002, skip='u')
        g.quad((.30, .335, -.0362), (.36, .335, -.0362), (.36, .322, -.0362), (.30, .322, -.0362), 'sign:term', n=(0, 0, -1))
    with g.into('Ceiling'), g.tag('空调'):
        for px, py in ((3.9, 1.2), (3.9, 6.9)):
            with g.at(px, py, 3.2, rx=180):
                g.lathe([(.055, 0), (.055, .012), (.04, .03), (0, .032)], 'white', n=14)


def front(g):
    """东墙：讲台、黑板、钟、课程表、窗边书架。"""
    with g.tag('讲台'):
        a, b, c, d, h = 5.95, X1, 1.6, 6.6, .15
        g.patch((a, c, h), (1, 0, 0), (0, 1, 0), b - a, d - c, 'FloorWood', tol=.035, step=.1, cap=420, uv0=(a, c + .37))
        g.box(a - .02, b, c - .02, d + .02, 0, h - .001, 'Walnut', b=.007, skip='dur', grain='y')
        for q0, q1, r0, r1 in ((a - .022, a + .03, c - .022, d + .022), (a + .03, b, c - .022, c + .03), (a + .03, b, d - .03, d + .022)):
            g.box(q0, q1, r0, r1, h - .028, h + .006, 'Honey', b=.006, skip='d')
        g.solid(a, b, c, d, -.1, h)
        g.hull([(a - .27, c - .27), (a, c - .27), (a, d + .27), (a - .27, d + .27)], -.1, [0, h, h, 0])
        g.hull([(a, c - .27), (b, c - .27), (b, c), (a, c)], -.1, [0, 0, h, h])
        g.hull([(a, d), (b, d), (b, d + .27), (a, d + .27)], -.1, [h, h, 0, 0])
    with g.at(6.42, 4.0, h, rz=-90):
        podium(g)
        with g.tag('讲桌上'):
            with g.at(-.32, .02, .98):
                vase(g, 'rose', 4, 'sky2', h=.17, r=.042, L=.22, s=.105)
            g.flat('note1', .05, .02, .98, rz=184, thick=.012)
            with g.at(.30, .06, .98, rz=8):
                g.box(-.08, .08, -.045, .045, 0, .05, 'cheese', b=.004, skip='d')
                for i in range(6):
                    with g.at(-.06 + i * .024, 0, .052, rz=g.R.uniform(-20, 20), rx=90):
                        g.lathe([(0, -.03), (.005, -.03), (.005, .03), (0, .03)], ('white', 'chalkp', 'chalky')[i % 3], n=6)
            with g.at(.30, -.13, .98):
                g.box(-.06, .06, -.02, .02, 0, .012, 'Walnut', b=.003, skip='d')
    with side(g, 'E', X1) as w:
        blackboard(g, w.x(4.0), .98)
        clock(g, w.x(4.0), 2.68)
        speaker(g, w.x(5.35), 2.70)
        g.framed('motto', w.x(2.55), 2.68, w=1.15, fw=.025, mat='Walnut')
        with g.tag('海报'):
            g.paper('timetable', w.x(1.05), 1.72, tape='sky')
        with g.tag('教具'):                                             # 挂着的大三角板和圆规
            with g.at(w.x(6.40), -.006, 1.52):
                for rot, c in ((0, 'amber'),):
                    pts = [(-.20, -.12), (.20, -.12), (-.20, .26)]
                    q = [(-.155, -.075), (.085, -.075), (-.155, .150)]
                    with g.thin():
                        for i in range(3):
                            a1, b1, c1, d1 = pts[i], pts[(i + 1) % 3], q[(i + 1) % 3], q[i]
                            g.panel([a1, b1, c1, d1], -.010, 0, c, b=.002, back=False)
        # 窗边书架，摆绿萝
        with g.at(w.x(7.22), -.17, 0):
            with g.tag('窗边书架'):
                rack(g, .86, .32, [.08, .43, .78], 'Birch', h=1.12, fill=lambda i, a, b, z, d_, hh: g.bookrow(a, b - (.0, .22, .05)[i], .02, z, rows=((1, 1, 3), (0, 4), (2, 1))[i], h=(.19, .27), depth=.2, maxh=hh - .02), skipb='b')
                g.box(-.45, .45, -.18, .16, 1.12, 1.148, 'Birch', b=.007, skip='b', grain='x')
                with g.at(.20, -.10, .43):
                    tub(g, .20, .20, .13, 'mint')
            with g.tag('植物'):
                with g.at(-.20, -.02, 1.148):
                    pothos(g, .105, .14, 'white', trails=3, L=.62)
                with g.at(.24, .0, 1.148):
                    g.bookstack(3, rows=(1, 3), w=.15, d=.21)


def back(g):
    """西墙：格子柜、学习园地、清洁柜、充电角。"""
    with side(g, 'W', X0) as w:
        with g.at(w.x(5.0), -.215, 0):
            top = cubbies(g, 4.8)
        with g.tag('柜顶'):
            Z = top
            with g.at(w.x(2.92), -.20, Z):
                fishbowl(g)
            g.quad((w.x(3.14), -.36, Z + .0015), (w.x(3.38), -.36, Z + .0015), (w.x(3.38), -.24, Z + .0015), (w.x(3.14), -.24, Z + .0015), 'print:fish')
            with g.at(w.x(3.78), -.20, Z):
                trophy(g, 0, 1.0)
            with g.at(w.x(3.98), -.16, Z):
                trophy(g, 2, .85, 'bronze')
            with g.at(w.x(4.55), -.21, Z, rz=6):
                g.bookstack(4, rows=(1, 2, 3))
            with g.at(w.x(5.55), -.2, Z):
                globe(g) if 'globe' in PRINTS['classroom_2c'] else fern(g, .10, .13, 'terracotta', 8, .30)
            with g.at(w.x(6.35), -.2, Z, rz=-4):
                carton(g, .40, .28, .22, tape='tan')
            with g.at(w.x(6.95), -.18, Z):
                grass_pot(g, .085, .12, 'sky2', .34, 5)
            with g.at(w.x(7.24), -.2, Z):
                with g.at(rx=-12):
                    g.framed('photo0', 0, .0145 + .08, 0, fw=.014, fd=.016, mat='Birch', w=.24)
                g.box(-.012, .012, -.004, .055, 0, .085, 'Birch', b=0, skip='d')
                g.box(-.05, .05, .0, .07, 0, .012, 'Birch', b=.002, skip='d')
        cz, ch = 1.735, 1.18
        cork(g, w.x(5.0), cz, 3.9, ch)
        with g.tag('学习园地'):
            Y = -.013
            g.art('head', w.x(5.0), cz + .43, Y - .001, w=1.30)
            for nm, y, z, k in (('duty', 3.42, 1.70, None), ('rules', 4.02, 1.62, None), ('birthday', 6.66, 1.70, None), ('calendar', 4.56, 1.58, None), ('p_ask', 6.08, 1.66, None)):
                g.paper(nm, w.x(y), z, Y, rot=g.R.uniform(-1.6, 1.6), pins=('coral', 'blue', 'term', 'amber', 'lavd'))
            g.paper('seats', w.x(5.12), 1.74, Y, rot=.8, pins='term')
            for i, (y, z) in enumerate(((3.44, 2.20), (3.86, 2.17), (6.02, 2.20), (6.44, 2.21), (5.02, 1.36))):
                g.paper(f'art{i}', w.x(y), z, Y, rot=g.R.uniform(-4, 4), w=.27, pins=('coral', 'blue', 'amber', 'rose'))
            g.paper('photo1', w.x(5.38), 1.37, Y, rot=-3, w=.27, tape='sakura')
        # 清洁柜
        with g.at(w.x(1.98), -.26, 0):
            steel_locker(g, .56, .48, 1.80, 1, 1, tags=None)
            g.art('clean', -.02, 1.36, -.2570, w=.26)
        with g.tag('清扫'):
            with g.at(w.x(1.50), -.10, 0, rx=6):
                g.cyl(.011, .06, 1.25, 'honey', n=6, b=0)
                g.box(-.15, .15, -.035, .035, 0, .07, 'sage', b=.01)
            with g.at(w.x(1.42), -.30, 0):
                g.lathe([(.10, 0), (.13, .22), (.138, .222), (.138, .235), (.125, .235), (.10, .02), (0, .02)], 'blue', n=14)
                g.tube(arc3((0, 0, .208), .132, 10, 170, 6), .005, 'grey4', n=4)
        # 充电角
        with g.tag('充电角'):
            with g.at(w.x(7.62), -.19, 0):
                cab(g, .50, .34, .56, 'Birch', [(0, 1, .52, 1, 'drawer', 'c'), (0, 1, 0, .52, 'open', '')], top='Birch', plinth=.04)
                with g.at(-.02, 0, .56):
                    for i, c in enumerate(('term', 'sky', 'sakura')):
                        with g.at(-.15 + i * .14, .05, 0, rx=-14):
                            g.box(-.05, .05, -.012, .012, .0, .10, 'white', b=.006, skip='d')
                            g.box(-.037, .037, -.022, -.013, .012, .135, 'ink', b=.004)
                            g.quad((-.032, -.0238, .018), (.032, -.0238, .018), (.032, -.0238, .128), (-.032, -.0238, .128), 'sign:phone')
                        g.tube([(-.15 + i * .14, .07, .01), (-.14 + i * .14, .12, .015), (-.05 + i * .05, .14, .01)], .004, c, n=4, caps=(False, False))
            with g.at(w.x(7.62), 0, 0):
                g.art('charge', 0, 1.22, -.006, w=.36)
                g.frame(-.19, .19, 1.09, 1.35, -.012, 0, .012, 'ink', b=.002)
                g.tube([(.0, -.012, .62), (.03, -.05, .60), (.05, -.10, .575)], .005, 'grey5', n=4, caps=(False, False))


def globe(g):
    pass


def fishbowl(g):
    """玻璃缸里的金鱼「缓存」。"""
    with g.tag('鱼缸'):
        g.lathe([(.06, 0), (.095, .02), (.125, .08), (.122, .13), (.095, .175)], 'Glass', n=16, UV=np.zeros((17 * 5, 2)))
        g.lathe([(.095, .172), (.101, .177), (.097, .182), (.091, .177)], 'ice', n=16)
        g.lathe([(.058, .004), (.092, .022), (.100, .035), (0, .040)], 'sand', n=14)
        g.lathe([(.108, .145), (0, .1455)], 'sky2', n=14, t=.8)
        for i in range(3):
            with g.at(-.03 + i * .03, .02, .035, rz=i * 50):
                g.leaf('grass', .06, .08, seg=1, r=(.8, 1))
        with g.at(.02, -.03, .088, rz=70):
            P = []
            for y, r, h in ((-.034, .002, .002), (-.026, .009, .010), (-.008, .013, .016), (.012, .009, .011), (.022, .003, .004)):
                P.append([(math.cos(t) * r, y, math.sin(t) * h) for t in np.linspace(0, 2 * PI, 9)[:-1]])
            g.surf(P, 'orange', closed=True, caps=True)
            g.slab([(-.002, .018), (.002, .018), (.004, .048), (-.004, .048)], -.018, .018, 'coral', b=.001)


def south(g):
    """南墙两扇门之间：矮书柜、作业盘、海报。"""
    with side(g, 'S', Y0) as w:
        with g.at(w.x(2.65), -.17, 0):
            cab(g, 2.0, .32, .78, 'Birch', [(0, .25, 0, 1, 'open', ''), (.25, .5, 0, 1, 'open', ''), (.5, .75, 0, 1, 'door', 'r'), (.75, 1, 0, 1, 'door', 'l')], top='Birch', plinth=.06, face='sky2')
            with g.tag('矮柜里'):
                for i in range(2):
                    x0 = -1 + .5 * i + .02
                    g.box(x0, x0 + .46, -.14, .14, .405, .423, 'Birch', b=.003, skip='lrb')
                    g.bookrow(x0 + .005, x0 + .455, -.10, .082, rows=((1, 4), (0, 1))[i], h=(.20, .27), depth=.19)
                    g.bookrow(x0 + .005, x0 + .40, -.10, .424, rows=((0, 0, 4), (2, 1))[i], h=(.18, .25), depth=.19)
            with g.tag('矮柜上'):
                for i, (c, x) in enumerate((('sakura', -.74), ('sky', -.40), ('term', -.06))):
                    with g.at(x, 0, .78):
                        for zz in (0, .075):
                            g.box(-.14, .14, -.11, .11, zz, zz + .010, c, b=.003)
                            g.box(-.14, -.132, -.11, .11, zz + .008, zz + .0755, c, b=.002, skip='d')
                            g.box(.132, .14, -.11, .11, zz + .008, zz + .0755, c, b=.002, skip='d')
                            g.box(-.12, .12, -.10, .10, zz + .0105, zz + .0105 + .010 * (i + 1), 'paper', b=.002, skip='d')
                with g.at(.42, .01, .78):
                    pens(g, 6, mat='amber')
                with g.at(.74, 0, .78):
                    pothos(g, .08, .11, 'potw', trails=1, L=.36, side=(-30, 30))
        with g.tag('海报'):
            g.paper('p_ai', w.x(1.98), 1.66, rot=-.8, pins='rose')
            g.paper('seats', w.x(2.62), 1.72, rot=.6, tape='amber')
            g.paper('p_ask', w.x(3.22), 1.66, rot=.7, pins='term')
            g.paper('photo0', w.x(3.72), 1.58, rot=-3, w=.30, tape='sky')
        with g.at(w.x(-1.32), -.18, 0):
            umbrella_stand(g, 4)
        with g.at(w.x(6.55), -.22, 0):
            bin_(g, 'sky', None)
        with g.at(w.x(6.95), -.22, 0):
            bin_(g, 'grey3', None)


# ---------------------------------------------------------------- 座位
def seat(g, i, nm):
    r, c = divmod(i, 4)
    x, y = ROWS[r], COLS[c]
    R = g.R
    empty = nm is None
    who = nm or ''
    ds = 5e-3
    x += R.uniform(-.015, .015)
    with g.at(x, y, 0, rz=-90 + R.uniform(-.8, .8)):                      # 局部：人在 -y，面朝 +y
        desk(g)
        Z = .715
        back = -.44 if empty else {'DeepSeek': -.56, 'Claude': -.53}.get(who, -.50)
        turn = 0 if empty else {'向量': 0, '程序': 7, '常识': -5, '你（陪伴生）': 10}.get(who, R.uniform(-4, 4))
        with g.at(0, back, 0, rz=180 + turn):
            chair(g, col=True)
            if empty and R.random() < .6:
                with g.at(0, .2275, .70, rx=-7.8), g.at(0, .0195, 0, rz=180):
                    g.art('debug', 0, .0, -.0, w=.12)
            g.spot(f'seat_{r + 1}{c + 1}', 'sit', f'{who}{" " if who.isascii() else ""}的座位' if who and who[0] != '你' else '你的座位' if who else f'空座位（第{c + 1}列第{r + 1}排，调试中）', (0, 0, .42), (0, -1, 0))
        with g.tag('名牌'):                                               # 三角立牌，两面都有名字
            with g.at(.17 if c < 3 else -.17, .165, Z + .0005):
                for rz in (0, 180):
                    with g.at(rz=rz), g.at(0, -.022, 0, rx=-15.6):
                        g.quad((-.12, 0, 0), (.12, 0, 0), (.12, 0, .08), (-.12, 0, .08), f'print:name{i}')
                for sx in (-1, 1):
                    g.quad((sx * .12, -.022, 0), (sx * .12, .022, 0), (sx * .12, .0008, .0766), (sx * .12, -.0008, .0766), 'white', n=(sx, 0, 0))
        with g.tag('桌面-' + (who or '空')):
            with g.at(0, 0, Z + .0003):
                props(g, who)


def openbook(g, x, y, rz=0, name=None, w=.34, c='paper'):
    """摊开的本子。"""
    with g.at(x, y, 0, rz=rz):
        for s in (-1, 1):
            P = [[(s * u * w / 2, v, .004 + .010 * math.sin(min(1, u * 1.6) * PI * .5) * (1 - u * .55)) for u in (0, .12, .45, 1)] for v in (-w * .33, w * .33)]
            if s < 0:
                P = [q[::-1] for q in P]
            g.surf(P, c, t=.7 if s > 0 else .62)
        g.box(-w / 2 - .004, w / 2 + .004, -w * .345, w * .345, 0, .0035, 'navy2', b=.001, skip='d')


def pencase(g, x, y, rz, mat):
    with g.at(x, y, 0, rz=rz):
        g.puff(.19, .062, .046, mat, e=.5, nu=12, nv=5)
        g.box(-.085, .085, -.003, .003, .043, .049, 'steel', b=.002)


def pencil(g, x, y, rz, c='amber'):
    with g.at(x, y, .0045, rz=rz, ry=90):
        g.lathe([(.0036, 0), (.0038, .14), (0, .158)], c, n=5)


def book(g, name, x, y, rz, th=.022, w=None):
    pw, ph = g.size(name)
    with g.at(x, y, 0, rz=rz):
        g.box(-pw / 2 + .004, pw / 2 - .004, -ph / 2 + .004, ph / 2 - .004, .003, th - .003, 'paper', b=0, skip='du')
        g.box(-pw / 2 - .001, -pw / 2 + .006, -ph / 2, ph / 2, 0, th - .002, 'brownd', b=.002, skip='r')
        g.box(-pw / 2, pw / 2, -ph / 2, ph / 2, 0, .003, 'brownd', b=0, skip='dl')
        g.box(-pw / 2, pw / 2, -ph / 2, ph / 2, th - .003, th - .0004, 'brownd', b=0, skip='ul')
        g.quad((-pw / 2, -ph / 2, th), (pw / 2, -ph / 2, th), (pw / 2, ph / 2, th), (-pw / 2, ph / 2, th), 'print:' + name)


def props(g, who):
    R = g.R
    if who == 'Claude':
        book(g, 'book_claude', -.13, -.02, 6, .042)
        for k, c in enumerate(('orange', 'cheese', 'sakura', 'orange', 'mint', 'amber', 'orange', 'sakura2')):   # 便签一条条露在书口
            with g.at(-.13, -.02, 0, rz=6):
                zz = .006 + (k * 5 % 8) * .0042
                g.box(.070, .096 + .004 * (k % 3), -.092 + k * .024, -.092 + k * .024 + .016, zz, zz + .0012, c, b=0, skip='l')
        g.flat('sticky', .10, -.12, 0, rz=-8)
        with g.at(-.27, .15):
            g.lathe([(.055, 0), (.072, .006), (.070, .010), (0, .008)], 'white', n=14)
            with g.at(z=.008):
                mug(g, 'white', .034, .06, 'amber')
        pencil(g, .03, -.16, 20, 'orange')
        with g.at(.392, -.02, -.105, rz=90):
            bag(g, 'walnut', 'mum', w=.32, h=.26, d=.09)
    elif who == 'DeepSeek':
        bento(g, .02, -.06)
        with g.at(-.22, .10, 0, rz=205):
            whale(g, .24, sleepy=True)
        g.flat('test', .21, -.13, 0, rz=-14, w=.15)
        with g.at(.392, -.02, -.105, rz=90):
            bag(g, 'whale', None, w=.34, h=.28, d=.10)
        with g.at(0, -.56, .421 - .715, rz=0):
            cushion(g, .36, .34, .055, 'whale')
    elif who.startswith('你'):
        g.flat('form', -.10, -.03, 0, rz=5)
        pencil(g, -.02, -.10, 60, 'term')
        with g.at(.16, -.10, 0, rz=-12):
            phone(g)
        with g.at(.392, -.02, -.105, rz=90):
            bag(g, 'navy2', None)
    elif who == '程序':
        with g.at(-.06, .01, 0, rz=0):
            laptop(g)
        with g.at(.24, -.05):
            mug(g, 'term', .036, .085, 'brown')
    elif who == '温度':
        book(g, 'note1', -.16, -.03, -4, .012)
        openbook(g, .10, -.06, 3)
        pencase(g, -.05, .14, 8, 'coral')
        with g.at(-.27, .15):
            g.lathe([(.030, 0), (.033, .01), (.033, .15), (.026, .16), (.028, .165), (.028, .195), (0, .20)], 'coral', n=12)
        with g.at(.392, -.02, -.105, rz=90):
            bag(g, 'redd', None)
    elif who == '向量':
        with g.at(-.20, .03, 0, rz=0):
            g.bookstack(3, rows=(1, 3), w=.16, d=.22, turn=1, cover='book_math')
        openbook(g, .09, -.07, 0)
        pencil(g, .09, .07, 0, 'blue')
        with g.at(.392, -.02, -.105, rz=90):
            bag(g, 'deep', None)
    elif who == '权重':
        with g.at(-.17, .03, 0, rz=4):
            g.bookstack(8, rows=(1, 2, 5), w=.18, d=.25, turn=3, cover='note0')
        with g.at(.14, .02, .042, rz=24):                               # 哑铃：名副其实
            with g.at(-.075, ry=90):
                g.lathe([(.012, 0), (.012, .15)], 'steel', n=8)
            for q in (-1, 1):
                with g.at(q * .075 - .026, 0, 0, ry=90):
                    g.lathe([(0, 0), (.036, 0), (.042, .008), (.042, .044), (.036, .052), (0, .052)], 'slate', n=8, smooth=20)
        with g.at(.392, -.02, -.105, rz=90):
            bag(g, 'slate', None)
    elif who == '常识':
        book(g, 'book_ai', -.14, -.02, -8, .05)
        with g.at(.24, .08):
            mug(g, 'sky2', .036, .085, 'tan')
        g.flat('news', .10, -.08, 0) if 'news' in PRINTS[g.room] else openbook(g, .10, -.09, 5, w=.30)
        pencase(g, .085, .165, -5, 'sage')
    else:
        if R.random() < .4:
            petals(g, -.28, .28, -.18, .10, 0, 3)


def bento(g, x, y):
    """DeepSeek 的特大号便当：一座米饭山，一颗梅干。"""
    with g.at(x, y, 0):
        g.slab(rrect(-.15, .15, -.105, .105, .035, 4), 0, .072, 'whale', b=.006, bot=False)
        g.slab(rrect(-.140, .140, -.095, .095, .030, 4), .0722, .0750, 'whaled', b=0, bot=False, side=False)
        g.art('lunch', 0, .036, -.1070, w=.11)
        g.puff(.262, .172, .165, 'rice', e=.95, nu=16, nv=8, z=.012, lo=0)
        with g.at(.0, -.012, .173):
            g.puff(.030, .030, .024, 'redd', e=1, nu=8, nv=5)
        with g.at(.17, -.05, .004, rz=6):
            for q in (0, .012):
                with g.at(q, -.06, 0, rx=-90):
                    g.lathe([(.0036, 0), (.0026, .21)], 'redd', n=5)


# ---------------------------------------------------------------- 点位
def layout(g):
    g.spawn('corridor_2f', (0, .75, 0), (0, 1, 0))
    g.door('corridor_2f', '2 楼走廊', (0, 0, 0), (0, -1, 0), 1.8)
    S = g.spot
    S('board', 'look', '黑板：阶段评测科目', (5.60, 4.0, 0), (1, 0, 0))
    S('podium', 'look', '讲桌上的花和点名册', (5.60, 3.2, 0), (1, .8, 0))
    S('clock', 'look', '教室的钟', (5.55, 5.0, 0), (1, -.4, 0))
    S('timetable', 'look', '课程表', (6.55, 1.05, 0), (1, 0, 0))
    S('duty', 'look', '值日表：提示词委员', (-.75, 3.42, 0), (-1, 0, 0))
    S('garden', 'look', '学习园地', (-.75, 5.0, 0), (-1, 0, 0))
    S('fish', 'look', '金鱼「缓存」', (-.75, 2.72, 0), (-1, .1, 0))
    S('charge', 'look', 'AI 同学充电处', (-.72, 7.35, 0), (-1, .3, 0))
    S('window', 'look', '窗外的樱花', (5.62, 7.45, 0), (0, 1, 0))
    S('plant', 'look', '窗边书架上的绿萝', (6.45, 7.25, 0), (1, 0, 0))
    S('poster', 'look', '与 AI 同学相处须知', (1.98, .95, 0), (0, -1, 0))
    S('seating', 'look', '座位表', (2.62, .95, 0), (0, -1, 0))
    S('homework', 'look', '收作业的托盘', (3.35, .95, 0), (-.2, -1, 0))
    S('talk_claude', 'talk', 'Claude', (1.98, 6.35, 0), (0, 1, 0))
    S('talk_deepseek', 'talk', 'DeepSeek', (.72, 4.72, 0), (0, -1, 0))
    S('talk_leader', 'talk', '班长温度', (4.35, 4.70, 0), (0, -1, 0))
    for p, f, ps in (((5.55, 2.9, 0), (0, 1, 0), 'chat'), ((5.55, 3.75, 0), (0, -1, 0), 'chat'), ((2.9, 6.3, 0), (0, 1, 0), 'lean'), ((-.6, 4.4, 0), (-1, 0, 0), 'stand'), ((1.4, 1.35, 0), (1, .3, 0), 'phone'), ((-.9, 6.6, 0), (0, 1, 0), 'phone')):
        g.stand(p, f, ps, 'student')
    g.stand((6.85, 3.2, .15), (-1, .1, 0), 'work', 'staff')
    for r, c in ((0, 0), (0, 2), (1, 1), (1, 3), (2, 3)):
        g.stand((ROWS[r] - .50, COLS[c], .42), (1, 0, 0), 'sit', 'student')
    g.walk({'porch': (0, -1.0), 'door': (0, .7), 'back': (-.45, 2.6), 'b2': (-.45, 4.7), 'b1': (-.45, 6.3), 's1': (2.4, 1.15), 's2': (5.5, 1.15), 'f3': (5.58, 3.1), 'f2': (5.58, 4.7), 'f1': (5.58, 6.3), 'a34': (2.4, 3.1), 'a23': (2.4, 4.7), 'a12': (2.4, 6.3)},
           [('porch', 'door', 1.6), ('door', 'back', 1.4), ('back', 'b2', 1.4), ('b2', 'b1', 1.4), ('door', 's1', 1.4), ('s1', 's2', 1.4), ('s2', 'f3', 1.0), ('f3', 'f2', .9), ('f2', 'f1', .9), ('back', 'a34', .9), ('a34', 'f3', .9), ('b2', 'a23', .9), ('a23', 'f2', .9), ('b1', 'a12', .9), ('a12', 'f1', .9)])
    g.sound((2.8, 4, 1.5), 9)
    g.area('2 年 C 班', X0, X1, Y0, Y1)
