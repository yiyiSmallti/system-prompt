"""南面：铁路双线、接触网、信号机、两处道口、滨海路、滨海步道、海堤、铁路桁架桥、西头隧道岬角。"""
from kit import *

TY = (-235.0, -239.0)
GA = .5335
RZ, BZ = .30, .12                                           # 轨面、道床面
Z_ROAD, Z_PROM = -.75, -.60
AXES = (-80.0, 80.0)


def off_axis(x, d):
    return min(abs(x - a) for a in AXES) > d


def track():
    """道床（贴图里已画枕木）、钢轨、路肩；x 在 87–233 归 station，只垫一层低的底。"""
    near, far = [], []
    tk = Look('M_track', (0, .004, 1, .996), per=7.2)
    for a, b, st in ((-500, 87, 36.0), (233, 512, 36.0)):
        for u, v in (((-500, -87), (-73, 73)) if a < 0 else ((233, 512),)):   # 道口铺面底下不铺道床
            (near if a < 0 else far).append(strip((u, -240.8), (v, -240.8), 0, 7.4, BZ, tk, int(math.ceil((v - u) / st))))
        for t in TY:
            for s_ in (-1, 1):
                if a < 0:
                    near.append(rail_line(-250, b, t + s_ * GA, RZ, 0, True, 60))
                    far.append(rail_line(a, -250, t + s_ * GA, RZ, 1, False, 125))
                else:
                    far.append(rail_line(a, b, t + s_ * GA, RZ, 1, False, 140))
    g1, gs = Gd('grass'), P('stone')
    for a, b in ((-500, -87), (-73, 73)):
        near.append(strip((a, -240.8), (b, -240.8), -.9, 0, -.26, gs, 2, .9, z1=BZ))
        near.append(strip((a, -241.7), (b, -241.7), -.9, 0, -.32, g1, 4, z1=-.26))
        near += [strip((a, -242.6), (b, -242.6), -6.0, -3.0, Z_ROAD + .1, g1, 2, z1=-.485), strip((a + 5, -242.6), (b + 5, -242.6), -3.0, 0, -.485, g1, 2, z1=-.32).move(-5, 0, 0)]
        near.append(strip((a, -233.4), (b, -233.4), 0, .4, BZ, g1, 4, .95, z1=.10))
    near.append(strip((87, -240.8), (233, -240.8), 0, 7.8, -.42, gs, 1, .8))
    near.append(strip((87, -241.7), (233, -241.7), -.9, .9, -.32, g1, 1, z1=-.42))
    near += [strip((87, -242.6), (233, -242.6), -6.0, -3.0, Z_ROAD + .1, g1, 1, z1=-.485), strip((92, -242.6), (238, -242.6), -3.0, 0, -.485, g1, 1, z1=-.32).move(-5, 0, 0)]
    near.append(quads([((233, -233.4, -.5), (233, -240.8, -.5), (233, -240.8, BZ), (233, -233.4, BZ)), ((87, -240.8, -.5), (87, -233.4, -.5), (87, -233.4, -.19), (87, -240.8, -.19))], gs, .8))   # 和站内轨道相接处的端面
    near.append(quads([((233, -233.4, BZ), (239.6, -233.4, BZ), (239.6, -233, .11), (233, -233, .11))], g1))
    for y0, y1, z0, z1, lk in ((-240.8, -241.7, BZ, -.26, gs), (-241.7, -242.6, -.26, -.32, g1), (-242.6, -248.6, -.32, Z_ROAD + .1, g1)):   # 站东头到河边：断面和西段一样，河边收一道石墙
        near.append(quads([((233, y1, z1), (241.0, y1, z1), (241.0, y0, z0), (233, y0, z0))], P('grass') if lk is g1 else gs))
        near.append(quads([((241.0, y1, -1.7), (241.0, y0, -1.7), (241.0, y0, z0), (241.0, y1, z1))], P('stone'), (.7, .95)))
    near.append(quads([((233, -240.8, -.5), (233, -241.7, -.5), (233, -241.7, -.26), (233, -240.8, BZ))], gs, .8))
    far.append(strip((-500, -233), (-233, -233), 0, .9, .10, Gd('grass'), 2, z1=.02))
    far.append(strip((312, -240.8), (512, -240.8), -1.2, 0, 0, gs, 1, .9, z1=BZ))
    return join(near), join(far)


def fences():
    g = []
    for a, b in ((-233, -88.2), (-71.8, 71.8), (88.2, 232)):
        g.append(railing([(a, -242.25, -.34), (b, -242.25, -.34)], 0, .98, 2.6, 'white_m', False, (1.0, .55), .032, 2))
    for a, b in ((-480, -233),):
        g.append(railing([(a, -242.25, -.34), (b - .09, -242.25, -.34)], 1, .98, 5.2, 'white_m', False, (1.0, .55), .04, 2))
        g.append(railing([(a, -232.3, .05), (b, -232.3, .05)], 1, 1.1, 5.2, 'net', False, (1.0, .55), .04, 2))
        for y, z in ((-232.3, .1),):
            g.append(mesh_panel((a, y), (b, y), z, z + 1.0))
    return join(g)


def catenary():
    """单侧立柱的双线接触网，柱在 y=-241.0。"""
    xs = [-492, -447, -402, -357, -312, -267, -222, -177, -134, -97, -60, -20, 22, 62, 88.6]
    xe = [231.4, 242.5, 277.5, 312.5, 357, 402, 447, 492]
    g, f = [], []
    for q in (xs, xe):
        for x in q:
            n = -240 < x < 243
            m = catenary_mast(0 if n else 1, 8.3, 7.7, 0 if n else 1)
            (g if n else f).append(m.move(x, -241.0, 0))
        for a, b in zip(q[:-1], q[1:]):
            n = a > -240 and b < 243
            for t in TY:
                (g if n else f).append(catenary_wires(a, b, t, 0 if n else 1, .02 if n else .035, 8 if n else 4, 6 if n else 1))
            (g if n else f).append(wires((a, -241.42, 8.28), (b, -241.42, 8.28), .8, .018 if n else .035, 0 if n else 1, 5, 'dark_m'))
    for x, yaw, gr in ((-108, 270, True), (-52, 90, False), (50, 270, False), (-205, 90, True), (237, 270, True)):
        g.append(rail_signal(0, gr).place(x, -241.75, -.28, yaw))
    return join(g), join(f)


def crossing(cx, name, arrow):
    """一处道口：钢轨间铺面、绿色人行带、四台放下的栏木、警报机、标牌。"""
    g, mv = [], {}
    rd = Gd('road')
    rails = sorted([t + s_ * GA for t in TY for s_ in (-1, 1)], reverse=True)
    N0 = -233.0
    ed = [(N0, 0.0, .12)]                                   # (y, 车道高, 人行道高)
    for i, r_ in enumerate(rails):
        inner = -1 if i % 2 == 0 else 1                      # 轮缘槽在两轨之间那一侧
        a = r_ + (.045 if inner < 0 else .115)
        b = r_ - (.115 if inner < 0 else .045)
        ed += [(a, RZ, RZ), (b, RZ, RZ)]
        g.append(quads([((cx - 7.4, b, RZ - .07), (cx + 7.4, b, RZ - .07), (cx + 7.4, a, RZ - .07), (cx - 7.4, a, RZ - .07))], P('charcoal'), .7))
        g.append(quads([((cx + 7, b, RZ - .07), (cx - 7, b, RZ - .07), (cx - 7, b, RZ), (cx + 7, b, RZ)), ((cx - 7, a, RZ - .07), (cx + 7, a, RZ - .07), (cx + 7, a, RZ), (cx - 7, a, RZ))], P('conc_d'), .7))   # 铺面板的侧边
        for s_ in (-1, 1):                                   # 轮缘槽两头
            o = cx + s_ * 7
            g.append(quads([((o, b, -.2), (o, a, -.2), (o, a, RZ - .07), (o, b, RZ - .07)) if s_ > 0 else ((o, a, -.2), (o, b, -.2), (o, b, RZ - .07), (o, a, RZ - .07))], P('conc_d'), .75))
    ed += [(-241.3, RZ, RZ), (-241.3, RZ, RZ), (-249.5, Z_ROAD, Z_ROAD + .12)]
    gn, wl = P('greygreen'), P('white')
    for i in range(0, len(ed), 2):
        (y1, l1, w1), (y0, l0, w0) = ed[i], ed[i + 1]
        g.append(quads([((cx - 4, y0, l0), (cx + 4, y0, l0), (cx + 4, y1, l1), (cx - 4, y1, l1))], P('asphalt') if y0 > -241 else rd, 1.0) if y0 > -241 else
                 strip((cx, y1), (cx, y0), -4, 4, 0, rd).ao(lambda p: np.ones(p.shape[:2])))
        if y0 < -241:                                        # 下到滨海路的坡：按 y 改高
            q = g[-1]
            q.P[..., 2] = l1 + (l0 - l1) * (y1 - q.P[..., 1]) / (y1 - y0)
        for s_ in (-1, 1):
            a, b = sorted((cx + s_ * 4, cx + s_ * 7))
            if y0 > -241:
                g.append(quads([((a, y0, w0), (b, y0, w0), (b, y1, w1), (a, y1, w1))], gn))
            else:
                q = strip((cx, y1), (cx, y0), a - cx, b - cx, 0, Gd('walk'))
                q.P[..., 2] = w1 + (w0 - w1) * (y1 - q.P[..., 1]) / (y1 - y0)
                g.append(q)
            e = cx + s_ * 4
            if y0 > -242:
                g.append(quads([((e - .07, y0, l0 + .012), (e + .07, y0, l0 + .012), (e + .07, y1, l1 + .012), (e - .07, y1, l1 + .012))], wl))
            if abs(w1 - l1) + abs(w0 - l0) > .01:
                g.append(quads([((e, y1, l1), (e, y0, l0), (e, y0, w0), (e, y1, w1)) if s_ > 0 else ((e, y0, l0), (e, y1, l1), (e, y1, w1), (e, y0, w0))], P('conc_l'), .85))
            o = cx + s_ * 7                                  # 外沿黄色边线、侧边
            g.append(quads([((o - .16 if s_ > 0 else o, y0, w0 + .012), (o if s_ > 0 else o + .16, y0, w0 + .012), (o if s_ > 0 else o + .16, y1, w1 + .012), (o - .16 if s_ > 0 else o, y1, w1 + .012))], P('yellow')))
            q = ((o, y0, w0 - .5), (o, y1, w1 - .5), (o, y1, w1), (o, y0, w0))
            g.append(quads([q if s_ > 0 else (q[1], q[0], q[3], q[2])], P('conc_d'), (.75, 1)))
    # 机箱、栏木、警报机：北侧朝城里，南侧朝滨海路
    for s_ in (-1, 1):
        x = cx + s_ * 7.55
        xn, xp = (x, cx + s_ * 8.55) if cx + s_ * 8 < 87 else (cx + s_ * 5.45, cx + s_ * 6.3)   # x>87 是车站的站台，东北角这一套收进人行道里
        g.append(gate_machine().scale((1, .6, 1)).move(xn, -233.18, .10))
        g.append(gate_machine().rotz(180).move(x, -241.55, .28))
        an, as_ = (gate_arm(abs(q - cx) - .2).rotz(0 if s_ < 0 else 180) for q in (xn, x))
        mv['A_xing_%s_n%d' % (name, 1 if s_ < 0 else 2)] = (an, (xn, -233.40, 1.08), 'turn', (0, 1, 0), 80 * s_, 4.0)
        mv['A_xing_%s_s%d' % (name, 1 if s_ < 0 else 2)] = (as_, (x, -241.20, 1.26), 'turn', (0, 1, 0), 80 * s_, 4.0)
        g.append(xing_post(0, arrow, 'xing' if s_ < 0 else 'xing2').place(xp, -233.26, .08, 0))
        g.append(xing_post(0, arrow, 'xing2' if s_ < 0 else 'xing').place(cx + s_ * 8.55, -242.0, -.2, 180))
    g.append(sign_post('stop', .72, .72, 2.7, 0).place(cx - 8.6, -248.4, -.7, 180))
    g.append(join([cbox(0, 0, 0, .9, .5, 1.45, .05, P('steel'), (.8, 1)), quads([((-.36, -.255, .25), (.36, -.255, .25), (.36, -.255, 1.3), (-.36, -.255, 1.3))], D('cabinet'))]).place(cx + 11.2, -241.9, -.38, 180))
    g.append(join([bar((0, 0, 0), (0, 0, 1.25), .06, 6, P('yellow')), box(-.17, .17, -.15, .1, 1.2, 1.72, P('red'), 'snwetb'), quads([((-.14, -.155, 1.27), (.14, -.155, 1.27), (.14, -.155, 1.66), (-.14, -.155, 1.66))], Sg('sos'))]).place(cx - 10.6, -241.95, -.3, 180))
    return join(g), mv


def kiosk():
    """海风小铺：白木板小屋、蓝白遮阳棚、台面、菜单板、遮阳伞。正面朝 -Y。"""
    w, bl = P('white_m'), P('awn_b')
    g = [box(-2.6, 2.6, -1.6, 1.6, 0, .25, P('conc'), 'snwet', (.8, 1)), box(-2.4, 2.4, -1.3, 1.4, .25, 1.05, S('lap_blue'), 'snwet', top=P('wood')), box(-2.4, -2.2, -1.3, 1.4, 1.05, 2.75, w, 'snwe'), box(2.2, 2.4, -1.3, 1.4, 1.05, 2.75, w, 'snwe'),
         box(-2.2, 2.2, 1.2, 1.4, 1.05, 2.75, S('lap_blue'), 'sn', .8), quads([((-2.2, 1.18, 1.05), (2.2, 1.18, 1.05), (2.2, 1.18, 2.6), (-2.2, 1.18, 2.6))], Wn('shop', 2), .8, B=.95),
         box(-2.6, 2.6, -1.62, -1.1, 1.05, 1.14, P('wood'), 'snwetb'), box(-2.55, 2.55, -1.45, 1.55, 2.75, 2.95, w, 'snwetb')]
    g.append(quads([((-2.5, -2.5, 2.25), (2.5, -2.5, 2.25), (2.5, -1.4, 2.85), (-2.5, -1.4, 2.85))], D('awn', 1)))
    g.append(quads([((2.5, -2.5, 2.23), (-2.5, -2.5, 2.23), (-2.5, -1.4, 2.83), (2.5, -1.4, 2.83))], w, .65))
    g.append(quads([((-2.5, -2.5, 2.02), (2.5, -2.5, 2.02), (2.5, -2.5, 2.25), (-2.5, -2.5, 2.25))], bl))
    g.append(join([box(-1.7, 1.7, -.1, .1, 0, .8, w, 'snwetb'), quads([((-1.62, -.11, .05), (1.62, -.11, .05), (1.62, -.11, .75), (-1.62, -.11, .75))], Sg('kiosk'))]).move(0, -1.2, 2.94))
    for x in (-1.5, -.5, .5, 1.5):                           # 冰箱、杯子
        g.append(box(x - .16, x + .16, -1.5, -1.25, 1.14, 1.42, P(('sakura', 'yellow', 'mint', 'sky')[int(x + 1.5)]), 'snwet'))
    for x, c in ((-4.4, 'awn_r'), (4.6, 'awn_b')):
        g += [bar((x, -1.2, 0), (x, -1.2, 2.74), .035, 5, w), lathe([(1.35, 2.05), (.05, 2.65)], 8, P(c), cx=x, cy=-1.2), lathe([(1.33, 2.03), (.05, 2.62)], 8, w, .7, cx=x, cy=-1.2).flip(),
              cbox(x, -1.2, .66, 1.1, 1.1, .06, .02, w, bottom=True), bar((x, -1.2, 0), (x, -1.2, .66), .05, 5, P('steel'))]
        for a in (30, 150, 270):
            g.append(cbox(x + .95 * math.cos(math.radians(a)), -1.2 + .95 * math.sin(math.radians(a)), 0, .36, .36, .45, .03, P('wood'), (.8, 1)))
    return join(g)


def coast():
    """滨海路、步道、护栏、松树、灯、长椅、油菜花坡。"""
    r = rng(207)
    g, tree = [], []
    cl = P('conc_l')
    X0_, X1_ = -486.0, 243.0
    n = 12
    g.append(strip((X0_, -253.5), (X1_, -253.5), -4, 4, Z_ROAD, Gd('road'), n))
    for a, b in ((-486, -87), (-73, 73), (87, 243)):
        g.append(box(a, b, -249.5, -249.1, Z_ROAD - .1, Z_ROAD + .15, cl, 'st', (.8, 1)))
        g.append(strip((a, -249.1), (b, -249.1), 0, .8, Z_ROAD + .15, cl, 1, z1=Z_ROAD + .04))
    for a, b in ((-262, 243), (-486, -432)):
        m = max(2, int((b - a) / 48))
        g.append(box(a, b, -257.9, -257.5, Z_ROAD - .1, Z_PROM, cl, 'nt', (.8, 1)))
        g.append(strip((a, -257.9), (b, -257.9), -3.9, 0, Z_PROM, Gd('prom'), m))
        g.append(box(a, b, -262.3, -261.8, -1.2, Z_PROM + .42, cl, 'snt', (.8, 1)))
        g.append(railing([(a, -262.05, Z_PROM + .42), (b, -262.05, Z_PROM + .42)], 0 if a > -300 else 1, .72, 3.2 if a > -300 else 6.0, 'white_m', a > -300, (1.0, .5), .035, 2))
    g.append(strip((-432, -257.5), (-262, -257.5), -4.4, 0, -.9, Gd('walk'), 3, z1=Z_ROAD))
    # 步道上的树、灯、椅、花池
    for i, x in enumerate((-228, -203, -186, -152, -136, -108, -48, -30, 33, 50, 108, 131, 152, 184, 206, 229)):
        if i % 4 == 2:
            tree.append(sakura(210 + i, 2.9, 6.0, 1, 0, (0, 1)).move(x, -259.4, Z_PROM))
        else:
            tree.append(pine(210 + i, r.uniform(6.4, 8.4), 1, 0, (0, 1)).move(x, -259.6 + r.uniform(-.3, .3), Z_PROM))
        g.append(join([cbox(0, 0, 0, 2.0, 1.8, .38, .06, cl, (.8, 1)), quads([((-.85, -.75, .385), (.85, -.75, .385), (.85, .75, .385), (-.85, .75, .385))], P('grass'))]).move(x, -259.6, Z_PROM))
    for x in np.arange(-226, 236, 22.0):
        if off_axis(x, 5):
            g.append(lamp_post(0, 0, 6.2, 1.7).rotz(180).move(x, -258.3, Z_PROM))
    for x in (-214, -168, -120, -92, -66, -16, 14, 64, 94, 142, 170, 218):
        g.append(bench().move(x, -260.7, Z_PROM))
    # 铁路坡面：油菜花一片一片，不挡道口和街口的轴线
    for a, b in ((-226, -176), (-166, -122), (-112, -93), (-66, -26), (-18, 14), (24, 64), (96, 150), (168, 226)):
        for k in range(4):
            y = -243.4 - k * 1.05
            g.append(flower_row((a + r.uniform(0, 3), y, -.37 - k * .07), (b - r.uniform(0, 3), y, -.37 - k * .07), r.uniform(.85, 1.1), 'rape', 1))
    for a, b in ((-233, -89.5), (-70.5, -4.5), (4.5, 70.5)):
        g.append(flower_row((a, -233.22, .08), (b, -233.22, .08), .62, 'rape', 1))
    g.append(flower_row((-4.5, -233.22, .08), (4.5, -233.22, .08), .28, 'tuft', 1))
    for x, s_ in ((-196, 3.2), (-144, 3.0), (116, 3.1), (160, 3.3), (205, 3.0)):
        tree.append(sakura(230 + int(abs(x)) % 11, s_, s_ * 1.95, 1, 0, (0, 1)).move(x, -246.9, -.6))
    for x in np.arange(-230, 232, 6.5):
        if off_axis(x, 10.5) and r.random() < .75:
            tree.append(bush(240 + int(x) % 5, r.uniform(.45, .7), 0, Cr('green_d' if r.random() < .6 else 'sakura_d'), 6).move(x + r.uniform(-1.5, 1.5), -248.3, -.72))
    # 路上的车
    for x, y, yaw, c, v in ((-196, -251.5, 90, 'white', False), (-131, -255.6, 270, 'sky', True), (-44, -251.4, 90, 'yellow', False), (21, -255.6, 270, 'sakura', False), (57, -255.5, 270, 'white', True), (133, -251.4, 90, 'mint', False), (196, -255.6, 270, 'red', False)):
        g.append(car(c, 0, van=v).place(x, y, Z_ROAD, yaw))
    # 道口旁：小铺、镜子、路牌、自动售货机
    g.append(kiosk().place(101, -259.9, Z_PROM, 0))
    g += [vending(0).place(-95.4, -260.9, Z_PROM, 0), vending(1).place(-96.7, -260.9, Z_PROM, 0)]
    g.append(traffic_mirror().place(-73.5, -258.5, Z_PROM, 25))
    g.append(sign_post('harbor', 2.6, .62, 3.1, 0).place(-90.2, -258.4, Z_PROM, 0))
    g.append(sign_post('coast', 1.9, .5, 2.8, 0).place(70.2, -258.4, Z_PROM, 0))
    for a, b in ((-72, -40), (40, 72), (-120, -88)):
        g.append(guard_rail([(b, -249.35, Z_ROAD + .15), (a, -249.35, Z_ROAD + .15)], 0))
    # 海堤外坡（城里看不到，远处看得见的部分留着）
    g.append(strip((-486, -262.3), (-432, -262.3), -3.6, 0, -3.4, Gd('seawall'), 2, z1=-.9))
    return join(g), join(tree)


def rail_bridge():
    """潜川上的铁路桁架桥和滨海路桥。"""
    g = [truss(65.4, 9.8, 7.4, 10, 0, 'skyroof').move(244.8, -237, 0)]
    c = P('conc_d')
    g.append(box(243, 312, -241.0, -233.2, -.75, .10, P('steel_d'), 'snb', (.7, .9)))
    for y in (-241.0, -233.2):
        g.append(box(243, 312, y - .12, y + .12, .0, .42, P('conc_l'), 'snt'))
    for x in (266.5, 288.5):
        g.append(extrude(oval(2.4, 10.6, 10, x, -237, 3), -4.2, -.75, c, ao=(.75, 1)))
    for a, b in ((239.5, 244.9), (310.1, 318.6)):
        g.append(box(a, b, -241.4, -232.8, -4.0, .08, P('stone'), 'snwet', (.75, 1)))
    g.append(box(240.9, 243.1, -262.3, -248.35, -4.0, -.82, P('stone'), 'snet', (.75, 1)))   # 滨海路桥西桥台
    # 滨海路桥
    A = [(243.0, Z_ROAD), (266, -.42), (289, -.12), (312.5, .02)]
    for (xa, za), (xb, zb) in zip(A[:-1], A[1:]):
        g.append(quads([((xa, -257.5, za), (xb, -257.5, zb), (xb, -249.5, zb), (xa, -249.5, za))], Gd('road')))
        for y0, y1 in ((-261.5, -257.5), (-249.5, -248.4)):
            g.append(quads([((xa, y0, za + .15), (xb, y0, zb + .15), (xb, y1, zb + .15), (xa, y1, za + .15))], Gd('walk')))
        for y, s_ in ((-248.4, 1), (-261.5, -1)):
            q = ((xb, y, zb - 1.0), (xa, y, za - 1.0), (xa, y, za + .3), (xb, y, zb + .3))
            g.append(quads([q if s_ > 0 else (q[1], q[0], q[3], q[2])], P('conc_l'), (.8, 1)))
            v = y - s_ * .3                                  # 护栏底座的顶面和内侧
            w0, w1 = sorted((v, y))
            q = ((xa, v, za + .1), (xb, v, zb + .1), (xb, v, zb + .3), (xa, v, za + .3))
            g.append(quads([((xa, w0, za + .3), (xb, w0, zb + .3), (xb, w1, zb + .3), (xa, w1, za + .3)), q if s_ > 0 else (q[1], q[0], q[3], q[2])], P('conc_l'), .95))
        g.append(quads([((xa, -248.4, za - 1.0), (xb, -248.4, zb - 1.0), (xb, -261.5, zb - 1.0), (xa, -261.5, za - 1.0))], c, .65))
    for y in (-248.55, -261.35):
        g.append(railing([(243, y, Z_ROAD + .3), (266, y, -.12), (289, y, .18), (312.5, y, .32)], 1, 1.0, 5.0, 'white_m', True, (1.0,), .05, 2))
    for x in (266, 289):
        g.append(box(x - .7, x + .7, -260.5, -249.4, -4, -1.3, c, 'snwe', (.75, 1)))
    g.append(strip((312.5, -253.5), (520, -253.5), -4, 4, .02, Gd('road'), 4))
    return join(g)


def headland():
    """西头岬角：铁路和滨海路钻进去的两个隧道口，上面是林子。"""
    r = rng(290)
    N_ = Noise(29)
    X = np.array((-486.0, -500, -518, -540, -566, -596, -630, -668, -710))
    Y = np.array((-318.0, -304, -290, -276, -262, -248, -234, -220, -205, -188, -168, -145))

    def hh(x, y):
        d = np.sqrt(((x + 588) / 150) ** 2 + ((y + 246) / 78) ** 2)
        z = 50 * (1 - smooth01(.10, 1.0, d)) + 4 * N_(np.asarray(x) / 30, np.asarray(y) / 30) * (d < .95)
        e = smooth01(-560, -486, x)                          # 东端切平成洞口上方的 11 米平台
        flat = 11.6 * np.clip(1 - smooth01(10, 34, np.abs(np.asarray(y) + 246)), 0, 1)
        return np.where(y < -300, -4, z * (1 - e) + flat * e)
    XX, YY = np.meshgrid(X, Y, indexing='ij')
    Z = hh(XX, YY) - (.0)
    Z[:, 0] = -4.2
    Pg = np.stack([XX, YY, Z], -1)
    lk = Mt('floor', 90)
    g = []
    for j in range(len(Y) - 1):
        e = grid(Pg[::-1, j:j + 2], P('rock', 2) if j == 0 else lk if j % 2 else flipv(lk), smooth=True)
        g.append(e if e.N[0, 0, 2] > 0 else e.flip())
    ms = S('masonry', True)
    zt = Z[0]
    for j in range(len(Y) - 1):                              # 东端切面
        if zt[j] < .2 and zt[j + 1] < .2:
            continue
        za, zb = (np.linspace(-1.2, max(zt[k], -1.1), 4) for k in (j, j + 1))
        g.append(quads([((-486, Y[j], za[q]), (-486, Y[j + 1], zb[q]), (-486, Y[j + 1], zb[q + 1]), (-486, Y[j], za[q + 1])) for q in range(3)], ms, np.array([(.8 + .066 * q, .8 + .066 * q, .866 + .066 * q, .866 + .066 * q) for q in range(3)]), off=j * .37))
    g.append(portal(9.6, 7.6, 2, 'tunnel', 8, 'masonry', 1.4).place(-485.7, -237, .0, 90))
    g.append(portal(8.4, 6.2, 2, 'coast', 8, 'masonry', 1.4).place(-485.7, -253.5, Z_ROAD, 90))
    for _ in range(150):
        x, y = r.uniform(-660, -492), r.uniform(-296, -170)
        z = float(hh(x, y))
        if z > 5:
            s_ = r.uniform(4.2, 6.6)
            g.append(dome(x, y, z - 1.2, s_, s_ * 1.35, Cr(('green_m', 'pine_m', 'green_m', 'sakura_m')[int(r.integers(4)) if r.random() < .6 else 0]), r, 6, .55, 1))
    return join(g)


def build():
    O, A = {}, {}
    tn, tf = track()
    cn, cf = catenary()
    co, ct = coast()
    xw, m1 = crossing(-80.0, 'w', 'arrow_l')
    xe, m2 = crossing(80.0, 'e', 'arrow_r')
    O['S_near_rail'] = join([tn, cn, fences()])
    O['S_near_crossing_w'] = xw
    O['S_near_crossing_e'] = xe
    O['S_near_coast'] = co
    O['S_near_trees'] = ct
    O['S_mid_rail'] = join([tf, cf])
    O['S_mid_bridge'] = rail_bridge()
    O['S_mid_headland'] = headland()
    A.update(m1)
    A.update(m2)
    return O, A
