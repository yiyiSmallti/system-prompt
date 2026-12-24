"""学生会室：10×7 米，淡紫。双开门是原点，正对窗前会长的大桌。"""
from furn2 import *

X0, X1, Y0, Y1, H = -3.5, 3.5, 0.0, 10.0, 3.3
WX, WZ = (-2.6, 2.6), (.80, 2.95)
SUN = (.48, .56, .68)
TX, TY = -1.15, 4.4                                                     # 会议桌中心，长边顺着 y
CAMS = [('进门', (.55, .45, 1.6), (-.25, 8.0, 1.1), 74), ('会长桌', (1.9, 5.5, 1.6), (-.2, 9.0, .95), 70), ('白板和书架', (1.9, 2.4, 1.6), (-3.5, 5.6, 1.25), 74), ('沙发区', (-.55, 6.9, 1.6), (3.2, 3.7, .75), 72),
        ('奖杯柜', (.2, 5.1, 1.6), (3.5, 7.3, 1.25), 70), ('从会长桌看门口', (.75, 8.95, 1.6), (-.5, .6, 1.1), 74), ('会议桌', (.5, 1.7, 1.55), (-1.5, 5.4, .75), 68), ('茶水柜', (.9, 3.5, 1.6), (-3.2, .7, 1.05), 70)]
TOP = (0, 5.0)


def build(g):
    shell(g)
    desk_area(g)
    table_area(g)
    left(g)
    right(g)
    entrance(g)
    layout(g)


def shell(g):
    with g.tag('地面'):
        g.patch((X0, Y0, 0), (1, 0, 0), (0, 1, 0), X1 - X0, Y1 - Y0, 'FloorLilac', tol=.028, step=.085, cap=2200, uv0=(X0, Y0))
        g.quad((.12, 2.92, .0035), (3.02, 2.92, .0035), (3.02, 5.10, .0035), (.12, 5.10, .0035), 'print:rug', n=(0, 0, 1), uv=((0, 1), (0, 0), (1, 0), (1, 1))) if False else None
    g.solid(X0 - .2, X1 + .2, Y0 - .2, Y1 + .2, -.3, 0)
    low = dict(low='wainl', lowh=.92)
    with g.tag('墙'):
        with side(g, 'N', Y1) as w:
            wall(g, X0, X1, H, holes=[(*WX, *WZ)], mat='WallLilac', low='wainl', lowh=.74, cap=420, lowt=.82)
            window(g, *WX, *WZ, bays=2, trans=.66, fy=.07, mat='trimw', sill='Birch', sd=.15)
            g.solid(*WX, -.02, .2, 0, H)
            g.box(X0 + .35, X1 - .35, -.27, -.02, 3.07, 3.17, 'trimw', b=.012, skip='b', cut=dict(x=[-1.6, 0, 1.6]))
            for a in (-3.0, 3.0):
                g.box(a - .02, a + .02, -.02, 0, 3.0, 3.2, 'trimw', b=.004)
            curtain_rail(g, -3.02, 3.02, -.20, 3.03, brackets=4)
            curtain(g, -3.0, -1.72, .06, 3.02, -.215, mat='cloth:curtainl', band='cloth:curtainld', tie='l', zt=1.15, folds=8)
            curtain(g, 1.72, 3.0, .06, 3.02, -.215, mat='cloth:curtainl', band='cloth:curtainld', tie='r', zt=1.15, folds=8)
            for s in (-1, 1):                                           # 墙裙镶板
                pass
            for i in range(5):
                a = -2.5 + i * 1.02
                panelm(g, a, a + .92, .17, .66)
        with side(g, 'S', Y0) as w:
            wall(g, *w.r(X0, X1), H, holes=[(*w.r(-.95, .95), 0, 2.25)], mat='WallLilac', cap=420, **low)
            threshold(g, *w.r(-.95, .95), H=2.25)
            casing(g, *w.r(-.95, .95), 0, 2.25, w=.10, d=.032, mat='Walnut', door=True)
            g.box(w.x(0) - 1.13, w.x(0) + 1.13, -.055, 0, 2.35, 2.41, 'Walnut', b=.010, skip='b', grain='x')
            doors(g, w)
            switch(g, w.x(1.28), n=3)
            for a, b in ((-3.35, -2.35), (-2.25, -1.15), (1.55, 2.45), (2.55, 3.35)):
                panelm(g, *w.r(a, b), .17, .84)
        for k, x in (('E', X1), ('W', X0)):
            with side(g, k, x) as w:
                wall(g, *w.r(Y0, Y1), H, mat='WallLilac', cap=460, **low)
                for i in range(10):
                    panelm(g, *w.r(i + .06, i + .94), .17, .84)
        # 顶角线
        with g.into('Ceiling'), g.tag('顶角线'), g.lit(.88):
            for k, pos, a, b in (('N', Y1, X0, X1), ('S', Y0, X0, X1), ('E', X1, Y0, Y1), ('W', X0, Y0, Y1)):
                with side(g, k, pos) as w:
                    r = w.r(a, b)
                    g.emit([(r[0], 0, H - .13), (r[1], 0, H - .13), (r[1], -.035, H - .11), (r[0], -.035, H - .11), (r[1], -.09, H - .02), (r[0], -.09, H - .02), (r[1], -.09, H), (r[0], -.09, H)],
                           [(0, 1, 2), (0, 2, 3), (3, 2, 4), (3, 4, 5), (5, 4, 6), (5, 6, 7)], 'trimw', [(0, -.4, -.9)] * 2 + [(0, -.8, -.6)] * 2 + [(0, -.9, -.4)] * 2 + [(0, -1, 0)] * 2)
    ceiling(g, X0, X1, Y0, Y1, H, cap=380)
    for y in (3.33, 6.67):
        beam(g, X0, X1, y - .13, y + .13, H, .20, mat='Ceil')
    for y in (1.7, 5.0, 8.3):
        for x in (-1.75, 1.75):
            panel_light(g, x, y, H, 1.3, .34, rng=4.6)
    with side(g, 'N', Y1) as w:
        backdrop(g, -2, 2, u0=.55)
        sakura_out(g, [(-2.0, 2.6, 1.95, 4.4, 5, 'sakura2', False, 6), (2.5, 2.9, 1.35, 4.4, -8, 'sakura1', True, -6), (.6, 4.2, .15, 4.2, 5, 'sakura1', False, 10)])
        crowns(g, [(-4.6, 6.4, -2.5, 4.8, 4.6, 'crown'), (-1.2, 7.2, -2.9, 4.8, 4.6, 'crown'), (2.6, 6.6, -2.8, 4.8, 4.6, 'crown'), (6.0, 6.2, -2.4, 4.8, 4.6, 'crown')])
    porch(g, -1.9, 1.9, 'FloorHall', 2.9, low='ice', lowh=.92, deco=outside)


def outside(g, w):
    with g.thin():
        a, b = w.r(-1.7, 1.7)
        g.frame(a, b, .95, 2.65, -.03, 0, .05, 'alum', b=.004)
        g.quad((a + .05, -.006, 1.0), (b - .05, -.006, 1.0), (b - .05, -.006, 2.6), (a + .05, -.006, 2.6), 'View', uv=((.10, .30), (.34, .30), (.34, .74), (.10, .74)))
        for x in ((a + b) / 2,):
            g.box(x - .025, x + .025, -.030, -.004, 1.0, 2.6, 'alum', b=.004, skip='bud')
        g.box(a, b, -.032, -.004, 2.05, 2.10, 'alum', b=.004, skip='blr')
        g.box(a - .05, b + .05, -.10, 0, .915, .955, 'Honey', b=.007, skip='b', grain='x')


def doors(g, w):
    a, b = w.r(-.95, .95)
    HD, y = 2.25, .10
    with g.tag('双开门'):
        for x, sg, nm in ((a + .012, 1, 'A_DoorL'), (b - .012, -1, 'A_DoorR')):
            with g.into(nm, (x, y, 0)), g.at(x, y, 0):
                swing_leaf(g, (b - a) / 2 - .016, HD - .012, .046, sg, 'Walnut', 'Walnut', 'frost', handle='brass')
            c = 'C_' + nm[2:]
            g.colpivot[c] = g.world((x, y, 0))
            p, q = sorted((x, x + sg * ((b - a) / 2 - .016)))
            g.solid(p, q, y - .04, y + .04, 0, HD, c)
            g.mover(nm, 'turn', (0, 0, 1), -100 * sg, .8, 'near', c)


def desk_area(g):
    """窗前：会长的大桌、转椅、校徽。"""
    with g.tag('地毯'):
        g.slab(rrect(-1.75, 1.75, 6.95, 9.55, .05, 2), 0, .008, 'lav', b=.003, bot=False)
        g.slab(rrect(-1.63, 1.63, 7.07, 9.43, .03, 2), .008, .0105, 'lav2', b=0, bot=False, side=False)
        g.slab(rrect(-1.57, 1.57, 7.13, 9.37, .03, 2), .0105, .0125, 'lav', b=0, bot=False, side=False)
    with g.at(0, 8.15, .0125):
        exec_desk(g)
        Z = .7505
        with g.tag('会长桌上'), g.at(z=Z):
            with g.at(0, -.32, 0):
                nameblock(g, 'president')
            with g.at(.02, .10, 0, rz=180):
                laptop(g)
            with g.at(-.66, -.18, 0):
                vase(g, 'rose', 1, 'white', h=.20, r=.040, L=.24)
            g.flat('eval', .50, .12, 0, rz=186)
            with g.at(.52, -.20, 0, rz=-6):
                papers(g, 5, None, th=.010)
                with g.at(0, 0, .058, rz=5):
                    g.box(-.12, .12, -.16, .16, 0, .010, 'cardboard', b=.002, skip='d')
                    g.quad((-.12, -.16, .0118), (.12, -.16, .0118), (.12, .16, .0118), (-.12, .16, .0118), 'print:file')
            with g.at(-.36, .22, 0):
                pens(g, 5, mat='lavd')
            with g.at(.80, .22, 0, rz=150):
                g.panel([(-.12, 0), (.12, 0), (.12, .18), (-.12, .18)], -.004, .004, 'white', b=.002) if False else None
            with g.at(-.62, .18, 0, rz=195):
                cup(g, 'white', 'amber', 'lavd')
            with g.at(.28, -.30, 0, rz=0):
                g.panel(rrect(-.125, .125, .004, .194, .006, 2), -.004, .006, 'white', b=.002)
                g.art('calendar', 0, .098, -.0056, w=.236)
                g.box(-.10, .10, .006, .07, 0, .010, 'white', b=.002, skip='d')
    with g.at(0, 9.02, .0125, rz=0):
        boss_chair(g, 'plum')
        g.spot('chair_president', 'sit', '会长的椅子', (0, 0, .48), (0, -1, 0))
    for x, k in ((-2.95, 'l'), (3.02, 'r')):
        if k == 'l':
            with g.at(-2.95, 9.35, 0):
                flagstand(g, side=1)
        else:
            with g.at(2.88, 9.30, 0):
                ficus(g, 2.05, .19, 'potw', trunks=3, n=32, w=.36)
    with g.tag('窗台'):
        for x, k in ((-1.9, 0), (-1.45, 1), (1.45, 1), (1.95, 2)):
            with g.at(x, 9.925, WZ[0] + .004):
                if k == 0:
                    fern(g, .065, .09, 'potw', 7, .22)
                elif k == 1:
                    vase(g, 'rose', 3, 'lav', h=.14, r=.035, L=.16)
                else:
                    grass_pot(g, .06, .085, 'potw', .26, 5)
        petals(g, -1.2, 1.2, 9.90, 9.97, WZ[0] + .004, 6)


def table_area(g):
    """会议长桌和八把椅子，桌上是没收拾完的活。"""
    with g.at(TX, TY, 0, rz=90):
        longtable(g, 3.6, 1.15)
    with g.tag('会议桌上'):
        Z = .7305
        def on(x, y, rz=0):
            return g.at(TX + x, TY + y, Z, rz=rz)
        with on(-.05, .05):
            pot(g, .085, .115, 'potw', rim=False)
            bunch(g, ('twig1', 'twig2', 'leaf1'), 11, .20, .26, .10, tilt=(8, 58), bend=(14, 48))
        with on(.02, .52, 90):
            binders(g, -.16, .16, -.12)
            g.box(-.175, -.165, -.125, .12, 0, .20, 'silver', b=.002, skip='d')
            g.box(.165, .175, -.125, .12, 0, .20, 'silver', b=.002, skip='d')
        with on(.24, -.60, 90):
            papers(g, 9, 'paper0', th=.012)
        with on(-.26, -.62, -84):
            papers(g, 5, 'paper1', th=.010)
        with on(.24, -1.30, 94):
            papers(g, 2, 'paper2')
        with on(-.28, -1.28, -90):
            openbook(g, 0, 0, 0)
            pencil(g, .20, -.02, 70, 'lavd')
        with on(-.27, .62, -90):
            laptop(g, 'sign:laptop')
        with on(.30, .72, 82):
            papers(g, 3, 'paper1')
        with on(.05, -.28, 20):
            pens(g, 6, mat='sky')
        with on(.02, -.98, 0):
            with g.at(0, 0, 0, rz=30):
                g.bookstack(5, rows=(1, 3), w=.18, d=.25, cover='rulebook', turn=5)
        with on(.34, .20, 100):
            mug(g, 'lav', .037, .086, 'brown')
        with on(-.36, 1.22, -90):
            openbook(g, 0, 0, 4)
        with on(-.38, .16, -80):
            mug(g, 'white', .037, .086, 'tan')
        with on(.26, 1.35, 90):
            papers(g, 14, None, th=.014, turn=4)
        with on(0, 1.52, 10):
            tub(g, .22, .30, .10, 'lav2')
    for i, y in enumerate((-1.25, -.42, .42, 1.25)):
        for s in (-1, 1):
            tuck = (.02, -.05, .10, .0)[(i + (s > 0)) % 4]
            with g.at(TX + s * (.80 + tuck), TY + y, 0, rz=-90 * s + (3, -5, 7, -2)[(i * 2 + (s > 0)) % 4]):
                tubechair(g)
                who = {(-1, 3): '书记沈知行的座位', (1, 3): '会计林小满的座位', (-1, 1): '风纪委员周野的座位', (1, 1): '广报许一诺的座位'}.get((s, i), '会议桌旁的空椅子')
                g.spot(f'seat_{"w" if s < 0 else "e"}{i + 1}', 'sit', who, (0, 0, .48), (0, -1, 0))


def openbook(g, x, y, rz=0, w=.34, c='paper'):
    from room_classroom_2c import openbook as f
    f(g, x, y, rz, w=w, c=c)


def pencil(g, x, y, rz, c):
    from room_classroom_2c import pencil as f
    f(g, x, y, rz, c)


def left(g):
    """西墙：茶水矮柜、白板、开放架。"""
    with side(g, 'W', X0) as w:
        with g.at(w.x(1.38), -.235, 0):                                  # 茶水柜
            cab(g, 1.90, .44, .86, 'white', [(i / 4, (i + 1) / 4, 0, .74, 'door', 'r' if i % 2 == 0 else 'l') for i in range(4)] + [(i / 2, (i + 1) / 2, .74, 1, 'drawer', 'c') for i in range(2)], top='Birch', plinth=.07, face='white', hd='slate')
            with g.tag('茶水柜上'), g.at(z=.8605):
                with g.at(-.52, -.02, 0):
                    tray(g, .46, .30)
                    with g.at(-.08, .03, .010, rz=20):
                        teapot(g)
                    for x, y in ((.10, .07), (.13, -.06), (.02, -.09)):
                        with g.at(x, y, .010, rz=x * 900):
                            cup(g, 'white', 'amber', 'lavd', s=.88)
                with g.at(-.02, .06, 0):                                # 电热水壶
                    g.lathe([(.075, 0), (.080, .02), (.080, .025)], 'slate', n=14)
                    g.lathe([(.072, .025), (.070, .10), (.055, .19), (.050, .205), (.018, .215), (.014, .235), (0, .238)], 'silver', n=14)
                    g.tube([(.055, 0, .185), (.112, 0, .170), (.112, 0, .075), (.074, 0, .06)], .009, 'ink', n=5, caps=(False, False))
                    g.tube([(-.055, 0, .165), (-.088, 0, .195)], [.016, .010], 'silver', n=6)
                for i, (x, c) in enumerate(((.20, 'lav'), (.31, 'sakura'), (.42, 'mint'))):   # 茶叶罐
                    with g.at(x, .08, 0):
                        g.lathe([(.042, 0), (.044, .004), (.044, .092), (.046, .094), (.046, .122), (0, .124)], c, n=14)
                        g.lathe([(.0450, .030), (.0450, .068)], 'paper', n=10, a0=-150, a1=-30)
                with g.at(.31, -.10, 0):
                    tentcard(g, 'tea', .18)
                with g.at(.72, .02, 0):
                    biscuits(g)
                with g.at(.86, .14, 0) if False else g.at(.70, .15, 0):
                    pass
            g.framed('org', 0, 1.72, .218, fw=.024, mat='Birch', w=.92)
        with g.at(w.x(3.72), -.30, 0, rz=2):
            whiteboard(g)
        # 开放架：蓝白文件夹、纸箱、奖杯、垂藤
        for k, y in enumerate((6.02, 7.32)):
            with g.at(w.x(y), -.205, 0):
                with g.tag('开放架'):
                    cab(g, 1.28, .40, .82, 'white', [(0, .5, 0, 1, 'door', 'r'), (.5, 1, 0, 1, 'door', 'l')], plinth=.07, face='white', hd='slate', col=False)
                    with g.at(z=.82):
                        rack(g, 1.28, .38, [.022, .42, .80, 1.18], 'white', h=1.52, plinth=0, fill=lambda i, a, b, z, d, hh, k=k: shelf(g, k, i, a, b, z, d, hh), bk='grey1')
                        g.box(-.64, .64, -.19, .19, 1.52, 1.545, 'white', b=.005, skip='b')
                    g.solid(-.64, .64, -.20, .20, 0, 2.34)
        with g.tag('架顶'):
            with g.at(w.x(5.72), -.18, 2.365):
                pothos(g, .10, .14, 'potw', trails=4, L=.80, side=(-50, 70))
            with g.at(w.x(6.32), -.20, 2.365, rz=3):
                tub(g, .40, .32, .22, 'lav2', 'box0')
            with g.at(w.x(7.10), -.20, 2.365):
                tub(g, .40, .32, .22, 'white', 'box1')
            with g.at(w.x(7.62), -.20, 2.365):
                tub(g, .40, .32, .22, 'lav2', 'box2')
        with g.tag('挂画'):
            g.framed('cert0', w.x(8.52), 1.95, w=.44, fw=.022, mat='Walnut', mount='ivory')
            g.framed('cert1', w.x(8.52), 1.50, w=.44, fw=.022, mat='Walnut', mount='ivory')
        with g.at(w.x(8.52), -.22, 0):
            cab(g, .62, .38, .62, 'Walnut', [(0, 1, .55, 1, 'drawer', 'c'), (0, 1, 0, .55, 'door', 'r')], plinth=.05, hd='brass')
            with g.at(0, 0, .622):
                g.lathe([(.075, 0), (.070, .012), (.020, .026), (.016, .16), (.030, .175)], 'brass', n=12)      # 台灯
                g.lathe([(.125, .20), (.075, .34)], 'cloth:lampshade', n=16)
                g.lathe([(.120, .202), (.072, .338)][::-1], 'sign:warm', n=16)
                g.lathe([(.016, .17), (.016, .28)], 'sign:warm', n=6)
            g.lamp((0, -.1, .95), '#FFE3B8', 2.6)


def shelf(g, k, i, a, b, z, d, hh):
    """开放架每一层放什么。"""
    m = (a + b) / 2
    if (k, i) in ((0, 0), (0, 2), (1, 1), (1, 3)):
        binders(g, a + .01, b - (.02 if (k + i) % 3 else .22), .035, z, hh - .02)
        if (k + i) % 3 == 0:
            with g.at(b - .11, .17, z):
                trophy(g, 0, 1.0)
    elif (k, i) in ((0, 1), (1, 2)):
        binders(g, a + .01, m - .04, .035, z, hh - .02)
        for j in range(2):
            with g.at(m + .15 + j * .0, .18, z + j * .135, rz=j * 4):
                tub(g, .34, .26, .115, ('lav2', 'sky2')[j], None)
    elif (k, i) == (1, 0):
        for j in range(2):
            with g.at(a + .24, .18, z + j * .135):
                tub(g, .36, .27, .115, ('sky2', 'white')[j])
        with g.at(b - .26, .17, z, rz=3):
            papers(g, 12, None, th=.012)
    else:
        with g.at(a + .20, .16, z):
            trophy(g, 1, 1.05)
        with g.at(a + .42, .17, z):
            trophy(g, 2, 1.0, 'bronze')
        binders(g, m + .02, b - .02, .035, z, hh - .02)


def right(g):
    """东墙：文件柜、沙发角、奖杯柜。"""
    with side(g, 'E', X1) as w:
        for i in range(3):
            with g.at(w.x(.62 + i * .50), -.315, 0):
                file_cab(g)
        with g.tag('文件柜上'):
            with g.at(w.x(.62), -.30, 1.32, rz=-4):
                carton(g, .40, .32, .24)
            with g.at(w.x(1.12), -.30, 1.32):
                binders(g, -.20, .14, -.12, 0, .32)
            with g.at(w.x(1.64), -.28, 1.32):
                fern(g, .11, .15, 'lav', 9, .34)
        with g.tag('挂画'):
            g.framed('cert2', w.x(.80), 2.18, w=.46, fw=.022, mat='Walnut', mount='ivory')
            g.framed('photo1', w.x(1.45), 2.18, w=.46, fw=.020, mat='Birch', mount='white')
        # 沙发角
        with g.at(w.x(4.0), -.46, 0):
            sofa(g, 1.90, .84, 'lav2', 'lav2', 2, cush=((-.52, 'lavd'), (.55, 'sakura')))
            for i, x in enumerate((-.45, .45)):
                g.spot(f'sofa_{i + 1}', 'sit', '会客沙发', (x, -.06, .42), (0, -1, 0))
        with g.tag('挂画'):
            g.framed('motto', w.x(4.0), 1.92, w=1.46, fw=.028, mat='Walnut')
            g.framed('photo0', w.x(2.66), 1.72, w=.44, fw=.020, mat='Birch', mount='white')
    with g.tag('地毯'):
        with g.at(1.93, 4.0, 0, rz=90):
            g.box(-1.20, 1.20, -.90, .90, 0, .007, 'lavd', b=.002, skip='d')
            g.quad((-1.20, -.90, .0092), (1.20, -.90, .0092), (1.20, .90, .0092), (-1.20, .90, .0092), 'print:rug')
    with g.at(1.92, 4.0, .009, rz=90):
        coffee(g, 1.10, .56)
        with g.tag('茶几上'), g.at(z=.4005):
            with g.at(-.20, .02, 0, rz=8):
                tray(g, .40, .27, 'Birch')
                with g.at(-.07, .03, .010, rz=200):
                    teapot(g, 'lav', 'white', .92)
                for x, y in ((.10, .06), (.11, -.07)):
                    with g.at(x, y, .010, rz=x * 700):
                        cup(g, 'white', 'amber', 'lavd', .88)
            with g.at(.20, -.06, 0):
                biscuits(g)
            with g.at(.38, .08, 0):
                vase(g, 'rose', 3, 'ice', h=.13, r=.032, L=.15)
            with g.at(.12, .16, 0, rz=12):
                papers(g, 2, None, .18, .25)
    with g.at(.86, 5.02, 0, rz=205 - 90 + 20) if False else g.at(.74, 4.0, 0, rz=90):    # 对面的单人沙发
        sofa(g, .86, .78, 'plum', 'lavd', 1, arm=.13, back=.78)
        g.spot('armchair', 'sit', '单人沙发', (0, -.06, .42), (0, -1, 0))
    with side(g, 'E', X1) as w:
        # 奖杯柜
        with g.at(w.x(7.05), -.23, 0):
            W, D, HH = 2.10, .42, 2.20
            cab(g, W, D, HH, 'Walnut', [(0, .5, .30, 1, 'glass', 'r'), (.5, 1, .30, 1, 'glass', 'l')] + [(i / 4, (i + 1) / 4, 0, .30, 'door', 'r' if i % 2 == 0 else 'l') for i in range(4)], plinth=.07, hd='brass', inner='ivory', b=.008)
            with g.tag('奖杯柜里'):
                zb = .07 + (HH - .07) * .30
                g.box(-W / 2 - .03, W / 2 + .03, -D / 2 - .035, D / 2, HH, HH + .055, 'Walnut', b=.012, skip='b', grain='x')
                zs = [zb + .018, zb + .50, zb + .97]
                for z in zs[1:]:
                    for a, b in ((-W / 2 + .02, -.020), (.020, W / 2 - .02)):
                        g.box(a, b, -D / 2 + .035, D / 2 - .014, z - .012, z, 'ice', b=.002, skip='lrb')
                g.box(-W / 2 + .05, W / 2 - .05, -.05, .05, HH - .040, HH - .022, 'sign:warm', b=0, skip='u')
                rows = ((0, 's', 'c0', 2, 1, 0), (1, 'p0', 0, 2, 's', 0), (2, 0, 1, 's', 0, 2))
                for z, row in zip(zs, rows):
                    for i, k in enumerate(row):
                        x = -W / 2 + .20 + i * (W - .40) / 5
                        with g.at(x, .03, z):
                            if isinstance(k, int):
                                trophy(g, k, 1.0 + .22 * ((i * 7 + k) % 3) / 2, 'gold' if (i + k) % 4 else 'silver')
                            elif k == 's':
                                shield(g, w=.20)
                            else:
                                nm, ww = {'c0': ('cert2', .30), 'p0': ('photo0', .28)}[k]
                                with g.at(rx=-12):
                                    g.framed(nm, 0, .03 + g.size(nm)[1] * ww / g.size(nm)[0] / 2, 0, fw=.014, fd=.014, mat='Birch', w=ww)
            g.lamp((0, -.6, 1.9), '#FFE9C8', 2.8)
        with g.tag('校徽'):
            g.framed('map', w.x(8.75) if False else w.x(5.52), 1.74, w=.62, fw=.020, mat='Birch')


def entrance(g):
    """南墙：校徽、钟、来访须知、伞、饮水。"""
    with side(g, 'S', Y0) as w:
        with g.tag('校徽'):
            with g.at(w.x(0), 0, 2.76):
                g.art('emblem', 0, 0, -.030, w=.44)
                with g.at(rx=90):
                    g.lathe([(.235, 0), (.250, .012), (.246, .036), (.222, .040)], 'gold', n=28) if False else None
                g.frame(-.24, .24, -.24, .24, -.036, 0, .020, 'gold', b=.005)
        clock(g, w.x(-1.75), 2.62)
        with g.tag('海报'):
            g.paper('list', w.x(-1.42), 1.62, tape='lav')
            g.paper('map', w.x(-2.20), 1.70, w=.62, pins='lavd') if False else None
        with g.at(w.x(-2.55), -.22, 0) if False else g.at(w.x(2.35), -.20, 0):
            umbrella_stand(g, 3, .42, ('lavd', 'white', 'navy2'))
        with g.at(w.x(1.62), -.22, 0):
            bin_(g, 'lav', None, .30, .28, .50)
        with g.at(w.x(-1.98) if False else w.x(-2.72), -.0, 0):
            pass
    speaker(g.at(0, 0, 0) and g, 0, 0) if False else None


def layout(g):
    g.spawn('corridor_2f', (0, .85, 0), (0, 1, 0))
    g.door('corridor_2f', '2 楼走廊', (0, 0, 0), (0, -1, 0), 1.9)
    S = g.spot
    S('talk_president', 'talk', '会长 ChatGPT', (.15, 7.25, 0), (0, 1, 0))
    S('eval', 'look', '桌上的评测日程表', (.75, 7.25, 0), (0, 1, 0))
    S('rose', 'look', '一枝白玫瑰', (-.72, 7.25, 0), (0, 1, 0))
    S('whiteboard', 'board', '白板：四月日程', (-2.52, 2.55, 0) if False else (-2.62, 3.10, 0), (-1, .5, 0))
    S('org', 'look', '学生会组织图', (-2.55, 1.38, 0), (-1, 0, 0))
    S('tea', 'item', '茶水柜：自取，杯子请洗', (-2.55, .82, 0), (-1, 0, 0))
    S('binders', 'look', '历届会议记录', (-2.72, 6.75, 0), (-1, 0, 0))
    S('trophies', 'look', '奖杯柜', (2.55, 7.0, 0), (1, 0, 0))
    S('files', 'look', '文件柜：意见箱来信', (2.35, 1.12, 0), (1, 0, 0))
    S('motto', 'look', '题字「百川归海」', (2.25, 2.55, 0), (1, .6, 0))
    S('window', 'look', '窗外的校园', (1.62, 9.45, 0), (0, 1, 0))
    S('flag', 'look', '学生会会旗', (-2.35, 8.85, 0), (-1, .8, 0))
    S('list', 'look', '来访须知', (-1.42, .75, 0), (0, -1, 0))
    S('talk_secretary', 'talk', '书记沈知行', (-2.55, 5.0, 0), (1, .3, 0))
    for p, f, ps, who in (((.55, 6.35, 0), (-.2, 1, 0), 'stand', 'student'), ((-2.75, 2.2, 0), (-1, 1.4, 0), 'work', 'student'), ((2.55, 6.1, 0), (1, .3, 0), 'stand', 'student'), ((.30, 1.75, 0), (-1, .6, 0), 'chat', 'student'),
                          ((TX - .80, TY + .42, .48), (1, 0, 0), 'sit', 'student'), ((TX + .85, TY - .42, .48), (-1, 0, 0), 'sit', 'student'), ((-2.70, 7.6, 0), (-1, 0, 0), 'work', 'student'), ((1.9, 9.40, 0), (0, 1, 0), 'phone', 'student')):
        g.stand(p, f, ps, who)
    g.walk({'porch': (0, -1.0), 'door': (0, .8), 'm1': (.25, 2.3), 'e1': (1.6, 2.3), 'e2': (1.6, 1.3), 'm2': (.12, 3.0), 'm3': (.12, 5.2), 'm4': (.3, 6.55), 'e3': (2.3, 6.2), 'e4': (2.35, 7.6), 'n1': (2.3, 9.0), 'w0': (-1.5, 1.7), 'w1': (-2.55, 2.0), 'w3': (-2.70, 5.0), 'w4': (-2.55, 7.0), 'w5': (-2.2, 8.2)},
           [('porch', 'door', 1.8), ('door', 'm1', 1.6), ('m1', 'e1', 1.0), ('e1', 'e2', 1.0), ('m1', 'm2', 1.0), ('m2', 'm3', .8), ('m3', 'm4', 1.0), ('m4', 'e3', 1.0), ('e3', 'e4', .9), ('e4', 'n1', .9), ('door', 'w0', 1.2), ('w0', 'w1', 1.0), ('w3', 'w4', .8), ('w4', 'w5', .8), ('m4', 'w4', 1.0)])
    g.sound((0, 5, 1.6), 9)
    g.area('学生会室', X0, X1, Y0, Y1)
