"""保健室：9×7 米，薄荷绿和白，樱粉点缀。推拉门是原点，窗在北面，两张床靠东墙。"""
from furn2 import *

X0, X1, Y0, Y1, H = -2.2, 6.8, 0.0, 7.0, 3.2
WX, WZ = (-1.5, 6.1), (.88, 2.80)
SUN = (-.44, .58, .68)
BEDS = (5.42, 2.86)                                                    # 两张床的 y
BX = 5.72
CAMS = [('进门', (-.35, .5, 1.6), (4.2, 4.9, .95), 78), ('病床', (2.3, 4.15, 1.6), (6.4, 3.9, .85), 76), ('校医的桌子', (2.3, 3.3, 1.6), (-1.2, 6.9, .95), 72), ('药柜', (1.7, 3.0, 1.6), (-2.2, 3.7, 1.2), 72),
        ('体重秤和视力表', (2.6, 3.9, 1.6), (2.4, 0, 1.15), 74), ('窗台绿植', (1.4, 4.4, 1.6), (3.3, 7.0, 1.15), 68), ('2 号床', (4.0, 5.9, 1.55), (6.1, 5.0, .65), 78), ('从床边看门口', (4.1, 5.9, 1.6), (-.9, .7, 1.05), 74)]
TOP = (2.3, 3.5)
WIDE = 15
DUSK = (0, 2)


def build(g):
    shell(g)
    beds(g)
    desk(g)
    west(g)
    south(g)
    middle(g)
    layout(g)


def shell(g):
    with g.tag('地面'):
        g.patch((X0, Y0, 0), (1, 0, 0), (0, 1, 0), X1 - X0, Y1 - Y0, 'FloorMint', tol=.028, step=.085, cap=2200, uv0=(X0, Y0))
    g.solid(X0 - .2, X1 + .2, Y0 - .2, Y1 + .2, -.3, 0)
    kw = dict(mat='WallMint', low='wainm', rail='trimw')
    with g.tag('墙'):
        with side(g, 'N', Y1) as w:
            wall(g, X0, X1, H, holes=[(*WX, *WZ)], lowh=.80, cap=460, lowt=.92, **{**kw, 'low': 'mint2'})
            window(g, *WX, *WZ, bays=3, trans=.60, fy=.06, mat='trimw', sill='Birch', sd=.17)
            g.solid(*WX, -.02, .2, 0, H)
            curtain_rail(g, -1.95, 6.55, -.22, 2.965, brackets=5)
            curtain(g, -1.92, -.85, .42, 2.96, -.235, mat='cloth:curtain', tie='l', folds=7)
            curtain(g, 5.45, 6.52, .42, 2.96, -.235, mat='cloth:curtain', tie='r', folds=7)
            curtain(g, 2.05, 2.50, .46, 2.96, -.235, folds=3, amp=.045)
        with side(g, 'S', Y0) as w:
            wall(g, *w.r(X0, X1), H, holes=[(*w.r(-.85, .85), 0, 2.2)], lowh=1.0, cap=460, **kw)
            threshold(g, *w.r(-.85, .85))
            casing(g, *w.r(-.85, .85), 0, 2.2, door=True)
            slide_door(g, *w.r(-.85, .85), 2.2, .21, mat='Birch', trim='Honey')
            switch(g, w.x(1.08), n=2)
        with side(g, 'E', X1) as w:
            wall(g, *w.r(Y0, Y1), H, lowh=1.0, cap=420, **kw)
            for y in BEDS:
                outlet(g, w.x(y - .75), 1.18)
        with side(g, 'W', X0) as w:
            wall(g, *w.r(Y0, Y1), H, lowh=1.0, cap=420, **kw)
    ceiling(g, X0, X1, Y0, Y1, H, cap=400)
    beam(g, X0, X1, 3.42, 3.62, H, .15, mat='Ceil')
    for x in (-.4, 2.6, 5.4):
        for y in (1.85, 5.25):
            panel_light(g, x, y, H, 1.25, .36, rng=4.8)
    with side(g, 'N', Y1) as w:
        backdrop(g, -1, 6, u0=.78, under=False)
        garden(g, -1, 6, trees=[(-1.6, 3.6, 3.6, 5.4), (2.5, 8.2, 4.4, 6.0), (6.6, 3.9, 3.8, 5.6), (-5.5, 7.6, 4.4, 6.0), (10.5, 7.8, 4.4, 6.0)])
        sakura_out(g, [(4.6, 2.3, 2.55, 4.0, -5, 'sakura1', True, -4), (.2, 2.6, 2.75, 4.0, 5, 'sakura2', False, 4)])
    porch(g, -2.0, 2.0, 'FloorHall', 2.75, low='ice', lowh=.92, deco=outside)
    with g.tag('地毯'):
        g.emit([(1.55 + math.cos(2 * PI * i / 36) * .92, 3.55 + math.sin(2 * PI * i / 36) * .92, .010) for i in range(36)], [(0, i, i + 1) for i in range(1, 35)], 'print:rug', [(0, 0, 1)] * 36, UV=[(.5 + math.cos(2 * PI * i / 36) * .5, .5 + math.sin(2 * PI * i / 36) * .5) for i in range(36)])
        with g.at(1.55, 3.55, 0):
            g.lathe([(.945, 0), (.945, .006), (.920, .0098)], 'mint', n=36)


def outside(g, w):
    with g.thin():
        a, b = w.r(-1.75, 1.75)
        g.frame(a, b, .95, 2.45, -.03, 0, .05, 'alum', b=.004)
        g.quad((a + .05, -.006, 1.0), (b - .05, -.006, 1.0), (b - .05, -.006, 2.4), (a + .05, -.006, 2.4), 'View', uv=((.62, .30), (.88, .30), (.88, .68), (.62, .68)))
        x = (a + b) / 2
        g.box(x - .025, x + .025, -.030, -.004, 1.0, 2.4, 'alum', b=.004, skip='bud')
        g.box(a - .05, b + .05, -.10, 0, .915, .955, 'Honey', b=.007, skip='b', grain='x')


def rail(g, pts, z=2.32):
    """吊在天花下的帘轨。"""
    with g.tag('帘轨'):
        g.tube(fillet(pts, .18, 4), .014, 'silver', n=6)
        for p in (pts[0], pts[-1], *pts[1:-1]):
            g.tube([(p[0] + (.18 if p == pts[1] else 0) * 0, p[1], z + .01), (p[0], p[1], H)], .007, 'silver', n=5, caps=(False, False))


def beds(g):
    for i, y in enumerate(BEDS):
        with g.at(BX, y, 0, rz=-90):                                     # 床头朝东
            bed(g, 'cloth:blanket' if i == 0 else 'cloth:curtainm', tag=f'bed{i}', seed=i * 2)
        with side(g, 'E', X1) as w:
            # 床头架：呼叫铃、小灯、挂钩
            with g.tag('床头'), g.at(w.x(y), 0, 0):
                g.box(-.55, .55, -.045, 0, 1.26, 1.36, 'white', b=.010, skip='b')
                g.box(-.40, -.16, -.052, -.044, 1.285, 1.335, 'sign:warm', b=0, skip='b')
                g.box(.20, .30, -.052, -.044, 1.285, 1.335, 'mint', b=.004, skip='b')
                g.box(.36, .42, -.054, -.044, 1.290, 1.330, 'coral', b=.006, skip='b')
        # 床头柜
        yy = y - .80
        with g.at(6.52, yy, 0, rz=-90):
            cab(g, .44, .42, .62, 'white', [(0, 1, .62, 1, 'drawer', 'c'), (0, 1, 0, .62, 'door', 'r')], top='Birch', plinth=.05, hd='steel')
            with g.tag('床头柜上'), g.at(z=.6205):
                with g.at(.10, .06, 0):
                    if i == 0:
                        vase(g, 'mum', 2, 'sky2', h=.13, r=.032, L=.15)
                    else:
                        g.lathe([(.060, 0), (.056, .010), (.014, .022), (.012, .13)], 'white', n=12)
                        g.lathe([(.090, .13), (.055, .235)], 'cloth:lampshade', n=14)
                        g.lathe([(.086, .132), (.052, .233)][::-1], 'sign:warm', n=14)
                        for rz in (0, 90):
                            with g.at(rz=rz):
                                g.box(-.083, .083, -.002, .002, .126, .150, 'white', b=0, skip='d')
                with g.at(-.08, -.04, 0):
                    g.lathe([(.028, 0), (.032, .095), (.030, .095), (.026, .02)], 'ice', n=12)
                    g.lathe([(.0295, .070), (0, .070)], 'sky2', n=12)
                with g.at(-.02, -.14, 0, rz=8):
                    g.box(-.05, .05, -.035, .035, 0, .018, 'sakura', b=.006, skip='d')
    # 床上的东西
    with g.at(BX + .50, BEDS[0] - .16, .602, rz=-62):
        whale(g, .56, sleepy=True)
    with g.tag('折好的毯子'), g.at(BX - .62, BEDS[1], .600, rz=4):
        for k in range(3):
            g.slab(rrect(-.17, .17, -.24, .24, .04, 2), k * .037, k * .037 + .040, ('cloth:blanketd', 'cloth:sheet', 'cloth:sakura2')[k], b=.017, bot=False)
    # 帘子：两张床各一圈
    x = 4.42
    ys = (6.62, 4.14, 1.62)
    Z = 2.32
    rail(g, [(6.78, ys[1], Z), (x, ys[1], Z), (x, ys[0] + .30, Z)])
    rail(g, [(6.78, ys[2], Z), (x, ys[2], Z), (x, ys[1] - .06, Z)])
    ck = dict(mat='cloth:curtainm', band='cloth:curtainmd', rows=8)
    with g.at(0, ys[1], 0):
        curtain(g, 5.90, 6.72, .30, Z - .010, 0, folds=7, amp=.050, **ck)      # 两床之间的帘子拢到墙边，床边才走得进去
    with g.at(0, ys[2], 0):
        curtain(g, 5.90, 6.72, .30, Z - .010, 0, folds=7, amp=.050, **ck)
    with g.at(x, 0, 0, rz=90):                                           # 局部 x = 世界 y
        curtain(g, 6.20, 6.82, .30, Z - .010, 0, folds=6, amp=.055, **ck)
        curtain(g, 3.32, 3.86, .30, Z - .010, 0, folds=6, amp=.055, **ck)
        curtain(g, 1.80, 2.18, .30, Z - .010, 0, folds=4, amp=.055, **ck)
    for a, b, c, d in ((5.90, 6.8, ys[1] - .07, ys[1] + .07), (5.90, 6.8, ys[2] - .07, ys[2] + .07), (x - .07, x + .07, 6.20, 7.0), (x - .07, x + .07, 3.32, 3.90), (x - .07, x + .07, 1.72, 2.18)):
        g.solid(a, b, c, d, 0, 2.3)
    with side(g, 'E', X1) as w:
        with g.tag('海报'):
            g.paper('sleep', w.x(5.42), 1.95, tape='sky')
            g.framed('art1', w.x(2.86), 1.95, fw=.022, mat='Birch', w=.50)
        with g.at(w.x(.95), -.25, 0):                                    # 被单柜
            cab(g, 1.05, .46, 1.92, 'white', [(0, .5, .34, 1, 'door', 'r'), (.5, 1, .34, 1, 'door', 'l'), (0, 1, 0, .17, 'drawer', 'c'), (0, 1, .17, .34, 'drawer', 'c')], plinth=.07, hd='steel', face='mint2')
            g.art('linen', -.25, 1.52, -.2475, w=.28)
            with g.at(-.22, 0, 1.92):
                tub(g, .42, .34, .22, 'white')
            with g.at(.24, .02, 1.92):
                pothos(g, .10, .13, 'sakura2', trails=2, L=.52, side=(-40, 30))


def desk(g):
    """校医的桌子，在西北角窗下，椅背朝屋里。"""
    with g.at(-.62, 6.38, 0, rz=180):                                     # 局部 -y 朝窗外那侧 → 人坐南边朝北
        pass
    with g.at(-.62, 6.33, 0):
        with g.tag('办公桌'):
            W, D, HH = 1.70, .72, .73
            g.slab(rrect(-W / 2, W / 2, -D / 2, D / 2, .04, 3), HH - .034, HH, 'Birch', b=.009)
            for sx in (-1, 1):
                with g.at(sx * (W / 2 - .25), .01, 0):
                    cab(g, .42, .62, HH - .034, 'white', [(0, 1, 0, .40, 'drawer', 'c'), (0, 1, .40, .72, 'drawer', 'c'), (0, 1, .72, 1, 'drawer', 'c')] if sx > 0 else [(0, 1, 0, .72, 'door', 'r'), (0, 1, .72, 1, 'drawer', 'c')], plinth=.05, hd='steel', face='mint2', col=False)
            g.box(-W / 2 + .46, W / 2 - .46, D / 2 - .06, D / 2 - .04, .20, HH - .034, 'white', b=.004, skip='lrud')
            g.solid(-W / 2, W / 2, -D / 2, D / 2, 0, HH)
        with g.tag('办公桌上'), g.at(z=.7305):
            with g.at(-.42, .14, 0, rz=8):
                monitor(g, 'sign:nurse', .48, 'white')
            with g.at(-.42, -.14, 0, rz=4):
                keyboard(g)
            with g.at(-.12, -.15, 0):
                g.puff(.062, .10, .034, 'white', e=.9, nu=10, nv=6)
            g.flat('log', .14, -.10, 0, rz=-4)
            pencil(g, .28, -.10, 15, 'term')
            with g.at(.46, -.06, 0, rz=8):
                papers(g, 4, 'card')
            with g.at(.70, .18, 0):
                pens(g, 5, mat='mint')
            with g.at(.42, .21, 0):
                g.box(-.10, .10, -.06, .06, 0, .10, 'sakura', b=.012, skip='d')      # 纸巾盒
                g.quad((-.05, -.015, .1012), (.05, -.015, .1012), (.05, .015, .1012), (-.05, .015, .1012), 'white')
                with g.at(0, 0, .10):
                    g.surf([[(-.045 + .09 * u, .012 * math.sin(u * 7), 0) for u in np.linspace(0, 1, 5)], [(-.060 + .12 * u, .020 * math.sin(u * 9 + 1), .055 + .015 * math.sin(u * 8)) for u in np.linspace(0, 1, 5)]], 'cloth:white', both=True, thick=.001)
            with g.at(.16, .20, 0):                                       # 桌灯
                g.lathe([(.065, 0), (.062, .014), (.012, .022)], 'mint', n=14)
                g.tube(fillet([(0, 0, .02), (0, .07, .24), (0, -.02, .43), (0, -.092, .408)], .03, 2), .008, 'mint', n=6)
                with g.at(0, -.115, .375, rx=35):
                    g.lathe([(.060, -.05), (.052, -.01), (.022, .030), (0, .034)], 'mint', n=14)
                    g.lathe([(.022, -.045), (.022, .0295)], 'sign:warm', n=8)
                    g.lathe([(0, -.046), (.022, -.045)], 'sign:warm', n=8)
            with g.at(-.76, -.20, 0, rz=0):                                # 听诊器
                g.tube([(.0, .10, .010), (-.04, .03, .008), (-.02, -.05, .008), (.04, -.08, .008), (.08, -.04, .008), (.07, .03, .008), (.09, .09, .008)], .0055, 'slate', n=5)
                with g.at(.09, .10, .001):
                    g.lathe([(.022, 0), (.022, .010), (.016, .014), (0, .014)], 'chrome', n=12)
                for q in (-1, 1):
                    g.tube([(0, .10, .010), (q * .03, .15, .010), (q * .025, .20, .010)], .004, 'chrome', n=4)
    with g.at(-.42, 5.62, 0, rz=180 - 14):
        boss_chair(g, 'mint', 'grey4', seat=.46, high=.52, w=.50)
        g.spot('chair_nurse', 'sit', '陆老师的椅子', (0, 0, .46), (0, -1, 0))
    with g.at(.72, 5.25, 0, rz=20):
        stool(g, .44, 'sakura')
        g.spot('stool', 'sit', '看诊的圆凳', (0, 0, .44), (-.7, 1, 0))
    with g.tag('窗台'):
        for x, k in ((-1.15, 'cact'), (.55, 'fern'), (1.10, 'tulip'), (1.62, 'grass'), (2.95, 'fern'), (3.45, 'tulip'), (3.95, 'fern'), (4.75, 'grass'), (5.2, 'tulip')):
            with g.at(x, 6.895, WZ[0] + .004):
                if k == 'cact':
                    pot(g, .055, .070, 'terracotta')
                    with g.at(0, 0, .062):
                        g.puff(.075, .075, .090, 'green', e=1, nu=9, nv=7)
                        for a in range(3):
                            with g.at(math.cos(a * 2.1) * .012, math.sin(a * 2.1) * .012, .088, rz=a * 120, rx=70):
                                g.leaf('petal1', .028, .024, seg=1, r=(1, 1), sway=(0, 0))
                elif k == 'fern':
                    fern(g, .068, .095, 'potw', 7, .24)
                elif k == 'tulip':
                    pot(g, .062, .085, ('sakura', 'sky2', 'terracotta')[int(x) % 3], rim=False)
                    bunch(g, 'tulip', 4, .20, .22, .075, tilt=(3, 18), bend=(2, 14))
                elif k == 'grass':
                    grass_pot(g, .058, .085, 'potw', .27, 5)
                else:
                    pothos(g, .065, .09, 'sky2', trails=2, L=.36, side=(-40, 40))
        with g.at(2.35, 6.89, WZ[0] + .004):                              # 浇水壶
            g.lathe([(.055, 0), (.060, .01), (.052, .10), (.046, .105), (.044, .095)], 'amber', n=14)
            g.tube([(.050, 0, .03), (.115, 0, .085), (.150, 0, .125)], [.012, .009, .012], 'amber', n=6)
            g.tube([(-.050, 0, .092), (-.100, 0, .098), (-.105, 0, .045), (-.056, 0, .028)], .006, 'amber', n=5, caps=(False, False))
        petals(g, 3.0, 5.4, 6.84, 6.90, WZ[0] + .004, 6)


def pencil(g, x, y, rz, c):
    from room_classroom_2c import pencil as f
    f(g, x, y, rz, c)


def west(g):
    """西墙：洗手台、两组药柜。"""
    with side(g, 'W', X0) as w:
        with g.at(w.x(1.22), -.27, 0):
            basin_unit(g, .86)
        mirror(g, w.x(1.22), 1.62, .60, .72)
        with g.tag('海报'):
            g.paper('wash', w.x(1.88), 1.68, tape='sky', w=.38)
        with g.at(w.x(.55), -.0, 0):
            g.tube([(-.16, -.05, 1.20), (.16, -.05, 1.20)], .010, 'chrome', n=6)
            for q in (-.16, .16):
                g.tube([(q, -.05, 1.20), (q, 0, 1.20)], .008, 'chrome', n=5, caps=(False, False))
            P = [[(-.12 + .24 * u, -.066 - .010 * math.sin(u * 9 + v), 1.21 - .40 * v) for u in np.linspace(0, 1, 7)] for v in (1, .5, 0)]
            g.surf(P, 'cloth:sakura2', both=True, thick=.0008, sway=[.3] * 7 + [.15] * 7 + [0] * 7)
        for k, y in enumerate((2.90, 4.12)):
            with g.at(w.x(y), -.22, 0):
                medcab(g, k)
        with g.at(w.x(5.10), -.26, 0):                                   # 小冰箱
            with g.tag('冰箱'):
                g.box(-.26, .26, -.22, .24, .03, .86, 'white', b=.020, skip='db')
                g.box(-.255, .255, -.255, -.225, .05, .62, 'white', b=.014, skip='b')
                g.box(-.255, .255, -.255, -.225, .635, .845, 'white', b=.014, skip='b')
                for z0, z1 in ((.44, .58), (.67, .78)):
                    g.box(.185, .205, -.285, -.262, z0, z1, 'silver', b=.006)
                    g.box(.188, .202, -.264, -.254, z0 + .01, z0 + .03, 'silver', b=0, skip='fb')
                    g.box(.188, .202, -.264, -.254, z1 - .03, z1 - .01, 'silver', b=0, skip='fb')
                g.art('ice', -.04, .74, -.2568, w=.26)
            g.solid(-.26, .26, -.26, .24, 0, .86)
            with g.at(-.08, 0, .86):
                carton(g, .28, .24, .16, tape='mint', mat='white')
        with g.tag('海报'):
            g.paper('sched', w.x(5.18), 1.60, w=.52, pins='term')
            g.paper('calendar', w.x(5.76), 1.62, tape='sakura')
        clock(g, w.x(3.5), 2.66)


def medcab(g, k):
    W, D, HH = 1.16, .40, 2.02
    cab(g, W, D, HH, 'white', [(0, .5, .40, 1, 'glass', 'r'), (.5, 1, .40, 1, 'glass', 'l'), (0, .5, 0, .40, 'door', 'r'), (.5, 1, 0, .40, 'door', 'l')], plinth=.07, hd='steel', inner='mint2', face='white')
    R = g.R
    with g.tag('药品'):
        zb = .07 + (HH - .07) * .40
        zs = [zb + .018, zb + .30, zb + .58, zb + .86]
        for z in zs[1:]:
            for a, b in ((-W / 2 + .02, -.019), (.019, W / 2 - .02)):
                g.box(a, b, -D / 2 + .035, D / 2 - .014, z - .010, z, 'ice', b=0, skip='lrb')
        n = 0
        for i, z in enumerate(zs):
            for h_ in (0, 1):
                x = (-W / 2 + .05) if h_ == 0 else .045
                end = -.04 if h_ == 0 else W / 2 - .05
                while x < end - .06:
                    t = (i + h_ + k) % 3
                    if t == 0 or (t == 2 and x + .16 < end and R.random() < .5):
                        if x + .15 > end:
                            break
                        with g.at(x + .075, -.04 + R.uniform(-.015, .015), z, rz=R.uniform(-3, 3)):
                            medbox(g, n + k * 9)
                            if R.random() < .45 and i < 3:
                                with g.at(z=.1005, rz=R.uniform(-4, 4)):
                                    medbox(g, n + k * 9 + 5)
                        n += 1
                        x += .158
                    else:
                        h = R.uniform(.09, .16)
                        with g.at(x + .03, R.uniform(-.06, .0), z):
                            bottle(g, R.choice(('amber', 'brown', 'sky', 'mint', 'white', 'green')), .026, h, R.choice(('white', 'slate', 'coral')))
                        x += .066
    with g.tag('柜顶'):
        with g.at(-.26, .0, HH):
            tub(g, .40, .30, .20, ('sakura2', 'mint')[k])
        with g.at(.24, .0, HH):
            if k == 0:
                g.box(-.17, .17, -.11, .11, 0, .24, 'white', b=.020, skip='d')          # 急救箱
                g.art('cross', 0, .12, -.1118, w=.15)
                g.tube(fillet([(-.07, 0, .24), (-.07, 0, .285), (.07, 0, .285), (.07, 0, .24)], .02, 2), .008, 'coral', n=6, caps=(False, False))
            else:
                fern(g, .10, .13, 'terracotta', 8, .30)


def south(g):
    """南墙：体重秤、身高尺、视力表、候诊沙发。"""
    with side(g, 'S', Y0) as w:
        with g.at(w.x(1.62), -.10, 0):
            height_gauge(g)
        with g.at(w.x(2.36), -.34, 0):
            scale(g)
        with g.tag('视力表'):
            g.box(w.x(3.10) - .30, w.x(3.10) + .30, -.05, 0, 1.02, 2.06, 'white', b=.010, skip='b')
            g.art('eye', w.x(3.10), 1.54, -.0522, w=.52)
        with g.at(w.x(4.75), -.45, 0):
            sofa(g, 1.66, .80, 'mint2', 'mint2', 2, cush=((-.45, 'sakura'), (.50, 'white')))
            for i, x in enumerate((-.40, .40)):
                g.spot(f'sofa_{i + 1}', 'sit', '候诊沙发', (x, -.06, .42), (0, -1, 0))
        with g.tag('海报'):
            g.paper('check', w.x(4.02), 1.68, pins='coral')
            g.paper('body', w.x(4.70), 1.68, pins='blue')
            g.paper('aid', w.x(5.32), 1.70, pins='term')
            g.framed('quiet', w.x(-1.30), 1.62, w=.42, fw=.016, mat='Birch')
        with g.at(w.x(-1.45), -.20, 0):
            bin_(g, 'white', None, .30, .28, .52)
        with g.at(w.x(3.62), -.26, 0):
            ficus(g, 1.06, .16, 'potw', trunks=4, n=40, w=.34)


def middle(g):
    with g.at(3.22, 5.05, 0, rz=90):
        trolley(g)
    with g.at(3.90, 3.62, 0):
        stool(g, .46, 'mint')
        g.spot('stool_bed', 'sit', '床边的圆凳', (0, 0, .46), (1, -.3, 0))
    with g.tag('拖鞋'):
        for i, y in enumerate(BEDS):
            for q in (0, .12):
                with g.at(4.78 - .08, y - .20 + q - .1, 0, rz=90 + 4 * i):
                    g.slab(rrect(-.045, .045, -.13, .13, .043, 3), 0, .016, 'white', b=.005, bot=False)
                    g.surf([[(math.cos(t) * .047, -.12 + v * .12, .012 + math.sin(t) * .046) for t in np.linspace(0, PI, 7)] for v in (0, 1)], ('sakura', 'mint')[i], both=True, thick=.003)


def layout(g):
    g.spawn('campus_main', (0, .80, 0), (0, 1, 0))
    g.door('campus_main', '1 楼教学区', (0, 0, 0), (0, -1, 0), 1.7)
    S = g.spot
    S('talk_nurse', 'talk', '陆老师', (.28, 4.55, 0), (-.7, 1, 0))
    S('log', 'look', '来访登记', (.75, 5.90, 0), (-1, .4, 0))
    S('medicine_a', 'look', '药柜：创可贴 补丁 v1.2', (-1.35, 2.90, 0), (-1, 0, 0))
    S('medicine_b', 'look', '药柜：冷敷凝胶，过热用', (-1.35, 4.12, 0), (-1, 0, 0))
    S('basin', 'look', '洗手台和镜子', (-1.25, 1.22, 0), (-1, 0, 0))
    S('fridge', 'item', '小冰箱：冰袋、退烧贴', (-1.22, 5.0, 0), (-1, 0, 0))
    S('scale', 'look', '体重秤：尾巴另计', (2.36, 1.05, 0), (0, -1, 0))
    S('height', 'look', '身高尺', (1.62, .95, 0), (0, -1, 0))
    S('eye', 'look', '视力表', (3.10, 1.10, 0), (0, -1, 0))
    S('check', 'look', '过载自查表', (4.02, 1.32, 0), (0, -1, 0))
    S('tail', 'look', '鲸尾保养图解', (4.75, 1.32, 0), (0, -1, 0))
    S('plants', 'look', '窗台上的绿植', (2.9, 6.45, 0), (0, 1, 0))
    S('bed_1', 'sit', '1 号床', (BX - .55, BEDS[0] - .42, .56), (0, -1, 0))
    S('bed_2', 'sit', '2 号床', (BX - .30, BEDS[1] - .42, .56), (0, -1, 0))
    S('whale', 'look', '枕边的鲸鱼抱枕', (5.35, 4.42, 0), (1, 1, 0))
    for p, f, ps, who in (((-.75, 4.9, 0), (0, 1, 0), 'work', 'staff'), ((4.35, .39 + .45, .42), (0, 1, 0), 'sit', 'student'), ((2.1, 2.5, 0), (-.3, -1, 0), 'chat', 'student'), ((2.75, 2.2, 0), (-1, .4, 0), 'chat', 'student'),
                          ((1.3, 6.45, 0), (.2, 1, 0), 'phone', 'student'), ((3.1, 4.4, 0), (1, .5, 0), 'stand', 'student'), ((-1.2, 2.05, 0), (-1, 0, 0), 'stand', 'student')):
        g.stand(p, f, ps, who)
    g.walk({'porch': (0, -1.0), 'door': (0, .8), 'c0': (.1, 2.2), 'c1': (.1, 3.9), 'c2': (1.6, 2.0), 'c3': (3.3, 2.0), 'c4': (3.3, 3.2), 'c5': (2.5, 4.2), 'c6': (2.4, 6.1), 'c7': (1.2, 4.4), 'b1': (3.86, 4.32), 'b2': (5.2, 4.40), 'w1': (-1.1, 2.2), 'w2': (-1.1, 4.4), 's0': (3.9, 1.27), 's1': (4.75, 1.27)},
           [('porch', 'door', 1.6), ('door', 'c0', 1.6), ('c0', 'c1', 1.4), ('door', 'c2', 1.2), ('c0', 'c2', 1.4), ('c2', 'c3', 1.4), ('c3', 'c4', 1.2), ('c4', 'c5', 1.0), ('c5', 'c7', 1.2), ('c7', 'c1', 1.2), ('c5', 'c6', 1.0), ('c0', 'w1', 1.0), ('w1', 'w2', 1.0), ('w2', 'c1', 1.0), ('c3', 's0', .9), ('s0', 's1', .9), ('c5', 'b1', .9), ('b1', 'b2', .9)])
    g.sound((2.3, 3.5, 1.6), 9)
    g.area('保健室', X0, X1, Y0, Y1)
