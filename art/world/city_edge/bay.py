"""海湾：海面、跨海斜拉桥「镜海大桥」、灯塔、岛、岬角和风机、船、防波堤、渔港。"""
from kit import *

SEA_Y = -255.0


def sea():
    """极坐标海面，中心在城南；V 按俯角铺，近处浪大、远处细密。"""
    cx, cy = 0.0, -120.0
    az = np.arange(98.0, 266.1, 4.0)
    d0 = cy - SEA_Y
    f = np.array((0, .06, .14, .25, .40, .58, .78, .89, 1.0))
    Pg = np.empty((len(az), len(f), 3))
    st = np.empty((len(az), len(f), 2))
    for i, a in enumerate(az):
        c = -math.cos(math.radians(a))
        r0 = min(d0 / max(c, 1e-3), 1500.0)
        rr = r0 * (2600.0 / r0) ** (f ** .92)
        Pg[i] = np.column_stack([cx + rr * math.sin(math.radians(a)), cy + rr * math.cos(math.radians(a)), np.where(f < 1, -3.0, 9.0)])   # 最远一圈抬到眼睛的高度，和天的地平线接上
        st[i, :, 0] = (a - 90) / 36.0
        st[i, :, 1] = np.clip((1 - 128.0 / rr) / (1 - 128.0 / 2600), 0, 1)
    g = grid(Pg, Look('M_sea', (0, .004, 1, .996)), st=st, smooth=False)
    return g if g.N[0, 0, 2] > 0 else g.flip()


def bridge():
    p = [(-150, -820, 32), (-230, -820, 32), (-320, -824, 32), (-420, -836, 32.5), (-520, -860, 33), (-610, -894, 33), (-690, -930, 32), (-745, -952, 30)]
    q = [(490, -820, 32), (560, -822, 31), (640, -830, 29), (730, -842, 26), (820, -856, 22)]
    pts = np.array(p[::-1] + q, float)                       # 桥面朝城里一侧的路灯：白天看不出，夜里是一串光点
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    t = np.arange(20, s[-1], 31.0)
    x, y, z = (np.interp(t, s, pts[:, k]) for k in range(3))
    y = y + 13.4
    lamps = quads(np.stack([np.stack([x + a, y, z + b], 1) for a, b in ((.95, 1.0), (-.95, 1.0), (-.95, 2.3), (.95, 2.3))], 1), LAMP_W)
    return join([cable_bridge(3).move(0, -820, 0), viaduct(p, 26, 32, 3, 62), viaduct(q, 26, 32, 3, 62), lamps])


def islands():
    g = [islet(21, 46, 27, 3, 1.3).move(-520, -560, -3), islet(23, 58, 30, 4, 1.0).move(-318, -930, -3), islet(24, 74, 38, 4, .7).move(170, -1270, -3), islet(25, 95, 46, 5, .4, 22).move(-90, -1620, -3),
         islet(26, 40, 17, 4, .8, 20).move(300, -1180, -3)]
    g.append(torii(2.6, 3.2, 3, False, 1).scale(3.4).move(-498, -508, -4.6))
    g.append(box(-540, -534, -556, -550, 20, 27, P('white', 3), 'nwe'))
    return join(g)


def cape():
    g = [islet(31, 172, 64, 4, .75, 40).move(-930, -905, -3)]
    mv = []
    for i, (x, y, z) in enumerate(((-760, -850, 24), (-845, -905, 50), (-930, -870, 56), (-1015, -910, 50), (-1090, -870, 26))):
        t, b, zh = wind_turbine(46, 4)
        g.append(t.place(x, y, z, 180))
        mv.append((b, (x, y + 1.6, z + zh), i))
    return join(g), mv


def breakwater():
    """离岸防波堤：混凝土堤身、胸墙、两侧消波块、堤头红白灯。"""
    r = rng(60)
    x = np.linspace(-214, -38, 12)
    y = -334 - 9 * np.sin((x + 214) / 176 * math.pi) + 4
    pth = np.column_stack([x, y])
    sw, sd = P('seawall', 1), P('seawall_d', 1)
    g = [section(pth, [(-4.2, -4, sd, .8), (-3.2, .9, sw, 1), (-2.4, .9, sw, 1), (-2.4, -.3, sw, .85), (2.6, -.3, sd, 1), (3.4, -3.9, None, .75)])]
    for e in (0, -1):
        g.append(cbox(x[e], y[e], -4, 9.5, 9.5, 4.0, .3, sw, (.8, 1)))
    tl = [tetra_lo(1, 1.5).xf(rz(a) @ rx(b)) for a, b in ((0, 0), (40, 50), (100, 110), (170, 30), (220, 80))]
    for i in range(64):
        t = r.random()
        px = -212 + 172 * t
        py = np.interp(px, x, y)
        row = r.random()
        g.append(tl[int(r.integers(5))].move(px, py + 4.2 + row * 3.0, -2.2 - row * 1.0))
    for i in range(14):
        a = r.uniform(-1.9, 1.9)
        g.append(tl[int(r.integers(5))].move(x[-1] + 6.2 * math.cos(a), y[-1] + 6.4 * math.sin(a), -2.6))
    g.append(harbor_light('red', 1).move(x[-1], y[-1], 0))
    g.append(harbor_light('green', 1).move(x[0], y[0], 0))
    return join(g)


def harbor():
    """渔港：码头、鱼市棚、小渔船。"""
    r = rng(61)
    sw = P('seawall', 1)
    x0, x1, y1 = -432.0, -262.0, -292.0
    g = [box(x0, x1, y1, -261.8, -4, -.9, sw, 'swe', (.75, 1)), paving(x0, x1, y1, -262, -.9, Gd('prom'), 6.0)]
    g.append(box(-366, -360, -338, y1, -4, -1.2, sw, 'snwet', (.75, 1)))
    g.append(box(-296, -290, -338, y1, -4, -1.2, sw, 'snwet', (.75, 1)))
    for x, w in ((-398, 34), (-330, 40)):                    # 鱼市棚
        for px in np.linspace(x - w / 2 + 1, x + w / 2 - 1, 6):
            for py in (-284, -272):
                g.append(beam((px, py, -.9), (px, py, 4.0), .24, .24, P('white_m', 1)))
        g += [roof_gable(w, 13, 4.0, 17, 1.0, S('corr'), P('skyroof', 1), 'x', P('conc_l', 1), 1).move(x, -278, 0)]
        g.append(box(x - w / 2 + 2, x + w / 2 - 2, -283.6, -280, -.9, 2.6, P('bluegrey', 1), 'snwet', (.8, 1)))
        for i in range(8):
            g.append(cbox(x - w / 2 + 3 + r.random() * (w - 6), -275 + r.uniform(-1, 1), -.9, 1.1, .8, r.choice((.45, .9)), .04, P(('blue', 'yellow', 'green', 'red')[int(r.integers(4))], 1)))
    g.append(join([box(-3.4, 3.4, -.1, .1, 0, 1.6, P('white_m', 1), 'snwetb'), quads([((3.4, .11, 0), (-3.4, .11, 0), (-3.4, .11, 1.6), (3.4, .11, 1.6))], Sg('harbor', False))]).move(-330, -270.8, 4.4))
    g += [beam((-330 + s_, -270.85, 3.7), (-330 + s_, -270.85, 4.45), .12, .12, P('steel', 1)) for s_ in (-2.4, 2.4)]
    vs = [fishing_boat(70 + i, 1) for i in range(5)]
    for i, (x, y, yaw) in enumerate(((-372, -304, 90), (-372, -318, 92), (-354, -309, 268), (-354, -324, 272), (-302, -306, 90), (-302, -321, 88), (-284, -311, 270), (-340, -298, 4), (-322, -297.6, 178))):
        g.append(vs[i % 5].rotz(yaw).move(x, y, -3))
    # 晒网架
    for i in range(3):
        x = -420 + i * 5
        g.append(quads([((x, -270, -.7), (x + 4, -270, -.7), (x + 4, -270, 1.6), (x, -270, 1.6))], P('net', 1)).two(.02))
        g += [bar((q, -270, -.9), (q, -270, 1.75), .05, 3, P('wood', 1)) for q in (x, x + 4)]
    return join(g)


def ships():
    g = [ship_container(41, 140, 3, 'ship_navy').rotz(-168).move(196, -1010, -3), ship_container(43, 120, 5, 'ship_teal').rotz(14).move(-430, -1420, -3)]
    g.append(ferry(2).rotz(16).move(-96, -560, -3))
    for i, (x, y, a) in enumerate(((60, -470, 20), (118, -505, -160), (-20, -640, 35), (240, -610, 200), (-190, -700, 10), (30, -430, 160))):
        g.append(sailboat(50 + i, 2 if y > -600 else 3).rotz(a).scale(1.25).move(x, y, -3))
    for i, (x, y) in enumerate(((-150, -400), (40, -360), (190, -420))):
        g.append(harbor_light(('red', 'green', 'red')[i], 2).scale(.62).move(x, y, -3.4))
    g.append(fishing_boat(81, 2).rotz(150).scale(1.3).move(-60, -392, -3))
    g.append(fishing_boat(82, 2).rotz(20).scale(1.3).move(96, -352, -3))
    return join(g)


def build():
    O, A = {}, {}
    O['Sea'] = sea()
    O['S_far_bridge'] = bridge()
    c, mv = cape()
    lh, lamp, zl = lighthouse(2)
    O['S_far_islands'] = join([islands(), c])
    O['S_mid_lighthouse'] = lh.move(-250, -470, -3)
    O['S_mid_harbor'] = join([breakwater(), harbor()])
    O['S_far_ships'] = ships()
    A['A_lighthouse_lamp'] = (lamp, (-250, -470, -3 + zl), 'turn', (0, 0, 1), 360, 9.0)
    for b, p, i in mv:
        A['A_turbine_%d' % i] = (b, p, 'turn', (0, 1, 0), 360, 7.0 + i * .9)
    return O, A
