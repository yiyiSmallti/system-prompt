"""东面：潜川河、潜川桥（z=-80 白色系杆拱）、镜见桥（z=80 石墩连续梁）、z=73 的人行斜拉桥、两岸护岸、樱花带、对岸住宅。"""
from kit import *

X0, X1 = 245.0, 310.0                                       # 水面两岸


def river_path(y):
    """河中线和半宽：城段笔直，往上游向西弯、收窄。"""
    y = np.asarray(y, float)
    q = np.clip(y - 233, 0, None)
    return 277.5 - .00022 * q ** 2, 32.5 - 10.5 * np.clip(q / 590, 0, 1)


def water():
    ys = np.concatenate([[-255, -160, -80, 0, 80, 160, 233], np.arange(275, 840, 38.0)])
    c, w = river_path(ys)
    return section(np.column_stack([c, ys, np.full(len(ys), -3.0)]), [((lambda p: -(river_path(p[:, 1])[1] + 1.2)), 0, Look('M_river', (0, 1, 1, 0), per=60.0)), (lambda p: river_path(p[:, 1])[1] + 1.2, 0, None)])


def _bank(ys, side, sec, smooth=False):
    """side=1 东岸、-1 西岸；sec 里横向是离水边的距离，由远到近给东岸、由近到远给西岸。"""
    c, w = river_path(ys)
    pth = np.column_stack([c, ys])
    f = lambda o: (lambda p: -side * (river_path(p[:, 1])[1] + o))
    return section(pth, [(f(o), z, lk, ao) for o, z, lk, ao in sec], smooth)


def west_bank():
    """西岸：z 在 ±73 以外、城市边界 x=233 到水边。"""
    near, tree = [], []
    r = rng(301)
    c0, cl, cd = P('conc'), P('conc_l'), P('conc_d')
    rev, prom = Gd('revet'), Gd('prom')
    for lo, hi, top in ((-262.3, -241.2, 2), (-241.2, -233, 0), (-233, -87.05, 1), (-87.05, -73, 0), (73, 87.05, 0), (87.05, 262, 1)):   # 桥和铁路底下的护坡矮一截，不顶出路面
        ys = np.array((lo, hi), float)
        near.append(_bank(ys, -1, [(-.55, -3.9, cd, .7), (-.55, -2.55, cl, 1), (.25, -2.55, rev, (.86)), *(([(5.1, -.56, cd, .7), (7.2, -.56, None, .6)], [(6.2, .12, None, 1)], [(4.1, -1.2, None, .8)])[top])]))
    for lo, hi in ((-233, -87.05), (87.05, 233)):
        ys = np.array((lo, hi), float)
        near.append(_bank(ys, -1, [(5.95, .10, cl, 1), (5.95, .30, cl, 1), (6.5, .30, cl, 1), (6.5, .12, prom, .9), (12.0, .12, None, 1)]))
        m_ = (lo + hi) / 2
        for u, v in ((lo + .3, m_ - 1.7), (m_ + 1.7, hi - .3)):
            near.append(railing([(X0 - 6.22, u, .30), (X0 - 6.22, v, .30)], 0, 1.0, 2.9, 'white_m', True, (1.0,), .035, 2))
        a = lo + 6
        ys_ = [v for v in np.arange(a, hi - 4, 10.4) if abs(abs(v) - 160) > 6.2]
        for i, y in enumerate(ys_):                          # 岸边樱花：离边界不到 4 米，近处的用细模
            mid = abs(abs(y) - 160) < 14 or abs(abs(y) - 94) < 9
            tree.append(sakura(400 + int(y) % 97 + i, r.uniform(3.0, 3.5), r.uniform(6.2, 7.2), 0 if mid else 1, 0, (-1, r.uniform(-.25, .25)), low=False).move(236.3 + r.uniform(-.2, .2), y, .1))
            near.append(join([cbox(0, 0, 0, 1.7, 1.7, .16, .05, cl), quads([((-.7, -.7, .165), (.7, -.7, .165), (.7, .7, .165), (-.7, .7, .165))], P('soil'))]).move(236.3, y, .1))
            if i % 2 == 0:
                near.append(lamp_post(1, 0, 3.9).move(238.0, y + 5.6, .12))
            elif i % 4 == 1:
                near.append(bench().rotz(-90).move(237.6, y + 5.6, .12))
        near.append(flower_row((X0 - 5.6, lo + 1, .02), (X0 - 5.6, hi - 1, .02), .55, 'tuft', 1))
        if lo > 0:                                           # 护栏接着往北拐到山脚
            near.append(_bank(np.array((233, 241.2)), -1, [(5.95, .10, cl, 1), (5.95, .30, cl, 1), (6.55, .30, cl, 1), (6.55, -.2, None, .9)]))
            near.append(railing([(X0 - 6.24, 233.2, .30), (X0 - 6.24, 241.0, .30)], 0, 1.0, 2.6, 'white_m', True, (1.0,), .035, 2))
        # 下到水边的石阶
        for y in (((lo + hi) / 2),):
            for k in range(9):
                near.append(box(X0 - 5.9 + k * .66, X0 - 5.9 + (k + 1) * .66, y - 1.6, y + 1.6, -3.2, .02 - k * .29, cl, 'snet', .9))
    return join(near), join(tree)


def bridge_south():
    """潜川桥：65 米跨白色系杆拱。"""
    y = -80.0
    g = [deck(233, 321, y, 0, seg=5), tied_arch(X1 - X0, 7.62, 12.0).move(X0, y, 0)]
    for sy in (-1, 1):                                       # 系梁
        g.append(box(X0 - 1.0, X1 + 1.0, y + sy * 7.62 - .45, y + sy * 7.62 + .45, -.95, .34, P('white_m'), 'snwetb', (.8, 1)))
    g.append(box(X0, X1, y - 6.6, y + 6.6, -1.25, -.4, P('conc_d'), 'snb', (.6, .75)))
    for x in np.linspace(X0 + 5, X1 - 5, 11):
        g.append(box(x - .25, x + .25, y - 7.2, y + 7.2, -1.5, -.6, P('conc'), 'snweb', .7))
    for x, s_ in ((X0 - .9, 1), (X1 + .9, -1)):              # 桥台
        g.append(box(min(x, x + s_ * 2.6), max(x, x + s_ * 2.6), y - 8.4, y + (6.96 if s_ > 0 else 8.4), -4, -.52, P('stone'), 'snwet', (.7, .95)))   # 西岸不越过 z=-73
    for sy in (-1, 1):
        a, b = 236.2, 319.0
        g.append(railing([(a, y + sy * 6.86, .30), (b, y + sy * 6.86, .30)], 0, .95, 3.1, 'white_m', True, (1.0,), .04, 2))
        for x in (239.5, 262, 293, 316):
            g.append(lamp_post(0, 0, 6.6, 1.9).rotz(180 if sy < 0 else 0).move(x, y + sy * 6.45, .14)) if x > 240 else None
        if sy < 0:
            g.append(name_pillar('bridge_s').rotz(-90).move(234.6, y - 9.5, .12))
        g.append(end_post(0, 'white_m').move(235.95, y + sy * 6.86, .30))
        g.append(name_pillar('bridge_s').rotz(90).move(320.4, y + sy * 9.8, .28))
    return join(g)


def bridge_north():
    """镜见桥：两座石墩、三跨变截面梁，复古双头灯。"""
    y = 80.0
    st, sd = P('cream'), P('stone')
    g = [deck(233, 321, y, 0, seg=5, fascia='cream', gap=(-1, 247.6, 252.2))]
    px = (X0, 262.0, 293.0, X1)
    xs, zs = [], []
    for a, b in zip(px[:-1], px[1:]):
        t = np.linspace(0, 1, 9)
        xs += list(a + (b - a) * t[:-1])
        zs += list(-2.35 + 1.6 * np.sin(t[:-1] * math.pi) ** .85)
    xs.append(px[-1]), zs.append(-2.35)
    xs, zs = np.array(xs), np.array(zs)
    for sy in (-1, 1):
        yy = y + sy * 6.55
        A = np.stack([np.column_stack([xs, np.full(len(xs), yy), zs]), np.column_stack([xs, np.full(len(xs), yy), np.full(len(xs), -.4)])], 1)
        e = grid(A, st, np.broadcast_to(np.array((.82, .7)), (len(xs), 2)), smooth=False)
        g.append(e if sy < 0 else e.flip())
        B = np.stack([np.column_stack([xs, np.full(len(xs), yy - .22), zs]), np.column_stack([xs, np.full(len(xs), yy + .22), zs])], 1)
        A2 = np.stack([np.column_stack([xs, np.full(len(xs), yy + sy * .14), zs - .12]), np.column_stack([xs, np.full(len(xs), yy + sy * .14), zs + .28])], 1)
        e = grid(A2, P('conc_l'), smooth=False)                 # 沿拱线的一道线脚
        g.append(e if sy < 0 else e.flip())
        Tp = np.stack([np.column_stack([xs, np.full(len(xs), yy), zs + .28]), np.column_stack([xs, np.full(len(xs), yy + sy * .14), zs + .28])], 1)
        e = grid(Tp, P('conc_l'), smooth=False)
        g.append(e if e.N[0, 0, 2] > 0 else e.flip())
    S_ = np.stack([np.column_stack([xs, np.full(len(xs), y + 6.69), zs - .02]), np.column_stack([xs, np.full(len(xs), y - 6.69), zs - .02])], 1)
    e = grid(S_, sd, .6)
    g.append(e if e.N[0, 0, 2] < 0 else e.flip())
    for x in px[1:3]:                                        # 桥墩：上下游都是尖的分水
        hexa = np.array(((x - 1.5, y - 7.2), (x, y - 9.4), (x + 1.5, y - 7.2), (x + 1.5, y + 7.2), (x, y + 9.4), (x - 1.5, y + 7.2)))
        g.append(extrude(hexa, -4.2, -1.75, sd, ao=(.72, 1)))
        g.append(extrude(np.array((x, y)) + (hexa - (x, y)) * (1.18, 1.05), -4.2, -2.55, P('stone_d'), ao=(.8, .95)))
    for x, s_ in ((X0 - .4, -1), (X1 + .4, 1)):
        g.append(box(min(x, x + s_ * 2.6), max(x, x + s_ * 2.6), y - (6.96 if s_ < 0 else 7.9), y + 7.9, -4, -.42, sd, 'snwet', (.7, .95)))
    for sy in (-1, 1):
        seg = ((236.2, 319.0),) if sy > 0 else ((236.2, 247.6), (252.2, 319.0))
        for a, b in seg:
            g.append(railing([(a, y + sy * 6.86, .30), (b, y + sy * 6.86, .30)], 0, .95, 2.8, 'dark_m', True, (1.0,), .045, 2))
        for x in (238.6, 262, 277.5, 293, 316.5):
            g.append(lamp_post(1, 0, 4.6, lite=x > 270).move(x, y + sy * 6.35, .14)) if x > 239 else None
        if sy > 0:
            g.append(name_pillar('bridge_n').rotz(-90).move(234.6, y + 9.5, .12))
        g.append(end_post(0, 'dark_m').move(235.95, y + sy * 6.86, .30))
        g.append(name_pillar('bridge_n').rotz(90).move(320.4, y + sy * 9.8, .28))
    return join(g)


def east_bank():
    """东岸：水边步道、护坡、草坡、堤顶步道、堤后路。"""
    P1 = lambda n: P(n, 1)
    g = []
    gr, rev = Gd('grass'), flipv(Gd('revet'))
    full = [(26.8, .0, P1('conc_l'), 1), (26.8, .24, P1('conc_l'), 1), (25.6, .24, P1('conc_l'), 1), (25.6, .12, Gd('road'), 1), (18.6, .12, P1('conc_l'), 1), (18.6, .30, gr, 1), (14.8, .34, Gd('walk'), 1), (11.0, .34, gr, 1), (9.4, .30, gr, .95),
            (6.2, -.80, rev, 1), (3.2, -2.30, Gd('prom'), .85), (0, -2.35, P1('conc'), .85), (0, -3.9, None, .7)]
    cut = [(9.4, -.62, rev, .7), (3.2, -2.30, Gd('prom'), .8), (0, -2.35, P1('conc'), .8), (0, -3.9, None, .7)]
    Yc = np.concatenate([[233], np.arange(275, 840, 38.0)])
    for a, b in ((-231, -87.2), (-72.8, 72.8)):
        g.append(_bank(np.array((a, b)), 1, full))
    g.append(_bank(np.array((-262.0, -231.0)), 1, cut))
    g.append(quads([((318.6, -262, 0), (336.9, -262, 0), (336.9, -231, 0), (318.6, -231, 0))], P1('conc')))
    g.append(_bank(np.concatenate([[87.2], Yc]), 1, full))
    for y in (-80, 80):
        g.append(_bank(np.array((y - 7.2, y + 7.2)), 1, cut))
        for s_ in (-1, 1):
            g.append(box(318.6, 328.8, y + s_ * 7.45 - .25, y + s_ * 7.45 + .25, -.7, .46, P1('conc_l'), 'snwet', (.8, 1)))
    # 上游西岸：草坡
    g.append(_bank(np.concatenate([[262], Yc[2:]]), -1, [(-1.0, -3.6, P1('rock'), .7), (-.2, -2.6, gr, .9), (6.5, .2, gr, 1), (16, .8, None, 1)]))
    return join(g)


def town():
    """对岸住宅：临河一排两层住宅，往后公寓和写字楼渐高，正东留低，让远山露出来。"""
    r = rng(77)
    near, mid, far, tree = [], [], [], []
    # 地面、道路
    gz = 0.0
    far.append(quads([((336.8, -262, gz), (740, -262, gz), (740, 330, gz), (336.8, 330, gz))], P('conc', 2)))
    far.append(quads([((738, -262, -.4), (1400, -262, -.4), (1400, 1150, -.4), (738, 1150, -.4))], P('grass', 4)))   # 一直铺到远山脚下
    for y in (-80, 80):
        near.append(quads([((321, y - 4, 0), (328.6, y - 4, .12), (328.6, y + 4, .12), (321, y + 4, 0))], Gd('road')))
        for s_ in (-1, 1):
            a, b = sorted((y + s_ * 4, y + s_ * 7))
            near.append(quads([((321, a, .14), (328.6, a, .26), (328.6, b, .26), (321, b, .14))], Gd('walk')))
        mid.append(strip((328.6, y), (700, y), -4, 4, .12, Gd('road'), 6))
        for s_ in (-1, 1):
            a, b = sorted((y + s_ * 4, y + s_ * 7.3))
            near.append(quads([((328.6, a, .12), (335.6, a, .12), (335.6, b, .12), (328.6, b, .12))], P('asphalt', 1)))
            near.append(box(335.6, 336.9, a, b, -.1, .21, P('conc_l', 1), 'snwt', .9))
        mid.append(strip((335.4, y), (700, y), 4, 7, .24, Gd('walk'), 6))
        mid.append(strip((335.4, y), (700, y), -7, -4, .24, Gd('walk'), 6))
    houses = [house(500 + i, r.uniform(8.6, 10.2), r.uniform(7.4, 8.6), 1, 1) for i in range(14)]
    hfar = [house_far(540 + i, r.uniform(8, 10), r.uniform(7, 8.4), 2) for i in range(14)]
    gd = [garden(560 + i, 12.2, 14.5, 1, 1, r.choice((-3, 3))) for i in range(6)]
    k = 0
    for y in np.arange(-222, 226, 12.6):                      # 临河第一排，正面朝西
        if min(abs(y - 80), abs(y + 80)) < 13.5:
            continue
        if k % 9 == 4:                                       # 隔几户空一块小公园
            for q in range(3):
                tree.append(broadleaf(600 + k + q, r.uniform(2.4, 3.2), r.uniform(5.5, 7.2), 1, 1, (-1, 0)).move(342 + q * 3.2, y - 3.6 + q * 3.4, 0))
        else:
            near.append(houses[k % 14].place(344.2, y, .02, 270 + r.uniform(-1.5, 1.5)))
            near.append(gd[k % 6].place(343.6, y, .02, 270))
            if r.random() < .5:
                tree.append(broadleaf(630 + k, 1.7, 3.9, 2, 1, (-1, 0)).move(338.9, y + 4.4, 0))
        k += 1
    for y in np.arange(-216, 222, 25.0):
        if min(abs(y - 80), abs(y + 80)) > 9:
            near.append(util_pole(1, 9, k % 2 == 0, 2).place(336.4, y, .1, 0))
    pp = [y for y in np.arange(-216, 222, 25.0) if min(abs(y - 80), abs(y + 80)) > 9]
    for a, b in zip(pp[:-1], pp[1:]):
        near.append(pole_wires((336.4, a, .1), (336.4, b, .1), 0, 9, 1, .5, .03, 2))
    # 第二、三排：低面数住宅
    for x in (361.0, 377.0, 398, 414, 436, 452, 474, 490):
        for y in np.arange(-225 + r.uniform(0, 5), 300, 12.4):
            if min(abs(y - 80), abs(y + 80)) < 12.5 or r.random() < (.12 if x < 390 else .34) or (x > 430 and int(y * 7 + x) % 4 == 0):
                continue
            far.append(hfar[int(r.integers(14))].place(x + r.uniform(-1, 1), y + r.uniform(-.8, .8), 0, r.choice((90, 270, 180)), r.uniform(.95, 1.1)))
    # 公寓：离河 40 米以后，层数往后加
    ap = [(372, -196, 5, 5, 262), (373, -128, 5, 6, 272), (369, -40, 6, 5, 268), (374, 34, 5, 7, 274), (371, 128, 6, 5, 262), (375, 196, 5, 6, 276), (408, -164, 6, 8, 250), (406, -104, 5, 7, 270), (410, 6, 6, 8, 280), (404, 106, 5, 8, 262), (409, 172, 6, 7, 285)]
    for i, (x, y, b, f, yw) in enumerate(ap):
        q = apartment(700 + i, b, f, 9.5, 1, 1 if x < 380 else 2, col=('peach', 'cream', 'mint', 'white', 'sandwall', 'lightblue', 'pinkwall', 'ivory')[i % 8])
        # 腾地方：盖住的小房子去掉
        near.append(q.place(x, y, 0, yw)) if x < 380 else mid.append(q.place(x, y, 0, yw))
    of = [(446, -178, 15, 12, 9, 2), (440, -58, 14, 13, 8, 2), (452, 60, 13, 12, 7, 2), (444, 150, 16, 12, 9, 2), (505, -210, 18, 14, 13, 2), (512, -130, 15, 15, 12, 2), (520, -30, 16, 13, 8, 2), (516, 48, 14, 14, 9, 2), (508, 120, 17, 14, 12, 2), (514, 214, 16, 16, 14, 2),
          (585, -240, 18, 16, 17, 3), (596, -160, 16, 16, 15, 3), (600, -70, 18, 14, 10, 3), (610, 10, 16, 15, 9, 3), (598, 96, 17, 15, 12, 3), (590, 180, 18, 16, 16, 3), (585, 262, 16, 18, 19, 3)]
    for i, (x, y, w, d, f, h) in enumerate(of):
        q = office(760 + i, w, d, f, h, 3.3, col=('lightblue', 'cream', 'tan', 'white', 'peach', 'mint', 'sandwall')[i % 7]) if i % 3 else apartment(790 + i, 5, f, 11, 1, h, col=('pinkwall', 'cream', 'lightblue', 'brick', 'white', 'mint')[i // 3 % 6])
        far.append(q.place(x, y, 0, 270 + r.uniform(-14, 14)))
    return near, mid, far, tree


def sakura_belt():
    """东岸堤顶两排樱花，前排实、后排疏。"""
    r = rng(88)
    vs = [sakura(900 + i, r.uniform(3.9, 4.5), r.uniform(7.2, 8.4), 1, 1, (-1, 0), lite=True) for i in range(7)]
    v2 = [sakura(930 + i, r.uniform(3.9, 4.6), r.uniform(7.0, 8.2), 2, 1, (-1, 0)) for i in range(5)]
    a, b = [], []
    for y in np.arange(-229, 330, 8.8):
        c, w = river_path(y)
        x = float(c + w)
        if min(abs(y - 80), abs(y + 80)) > 10.5 and abs(y - 60) > 5.0:
            a.append(vs[int(r.integers(7))].place(x + 10.3 + r.uniform(-.3, .3), y + r.uniform(-1, 1), .3, 180 + r.uniform(-14, 14), r.uniform(.88, 1.1)))
        yy = y + 4.4
        c, w = river_path(yy)
        if min(abs(yy - 80), abs(yy + 80)) > 10.5:
            b.append(v2[int(r.integers(5))].place(float(c + w) + 16.4, yy + r.uniform(-1, 1), .3, 180 + r.uniform(-14, 14), r.uniform(.92, 1.15)))
    lamps = []
    for y in np.arange(-220, 226, 26.0):
        free = lambda q, m: min(abs(q - 80), abs(q + 80)) > m and abs(q - 60) > 3
        if free(y + 4.4, 11):                                # 桥头的路上不放
            lamps.append(lamp_post(1, 1, 4.0).move(X1 + 12.0, y + 4.4, .32))
        if free(y + 9, 12):
            lamps.append(bench(1).rotz(-90).move(X1 + 10.9, y + 9, .32))
    return join(a), join(b), join(lamps)


def upstream():
    """上游：红色小拱桥、堰、田、树丛，把河道收住。"""
    r = rng(99)
    g, tree = [], []
    y0 = 392.0
    c, w = (float(v) for v in river_path(y0))
    x0, x1 = c - w - 7, c + w + 7
    n = 14
    t = np.linspace(0, 1, n + 1)
    z = .4 + 3.2 * np.sin(t * math.pi)
    xs = x0 + (x1 - x0) * t
    vm, wd = P('vermilion', 2), P('wood', 2)
    for s_ in (-1, 1):                                       # 红拱桥
        q = np.column_stack([xs, np.full(n + 1, y0 + s_ * 2.0), z])
        g.append(tube(q + (0, 0, -.35), .34, 4, vm, a0=45, flat=True))
        g.append(tube(q + (0, 0, 1.1), .12, 4, vm, a0=45, flat=True))
        for i in range(0, n + 1, 1):
            g.append(box(xs[i] - .1, xs[i] + .1, y0 + s_ * 2.0 - .1, y0 + s_ * 2.0 + .1, z[i], z[i] + 1.35, vm, 'swet'))
    g.append(grid(np.stack([np.column_stack([xs, np.full(n + 1, y0 - 2), z]), np.column_stack([xs, np.full(n + 1, y0 + 2), z])], 1), wd))
    g.append(grid(np.stack([np.column_stack([xs, np.full(n + 1, y0 + 2), z - .5]), np.column_stack([xs, np.full(n + 1, y0 - 2), z - .5])], 1), vm, .7))
    for f in (.28, .5, .72):
        x = x0 + (x1 - x0) * f
        zz = .4 + 3.2 * math.sin(f * math.pi) - .4
        for s_ in (-1, 1):
            g.append(beam((x, y0 + s_ * 1.9, -3.6), (x, y0 + s_ * 1.7, zz), .45, .45, vm))
        g.append(beam((x, y0 - 2, -1.2), (x, y0 + 2, -1.2), .3, .3, vm))
    # 田：油菜花、水田
    for i, (a, b, y1, y2) in enumerate(((345, 470, 338, 372), (345, 470, 376, 410), (330, 460, 436, 480), (320, 450, 484, 530), (480, 600, 338, 400), (300, 430, 536, 590))):
        g.append(quads([((a, y1, .25), (b, y1, .25), (b, y2, .25), (a, y2, .25))], Pd((2, 0, 2, 1, 0, 2)[i])))
    g.append(quads([((250, 330, 0), (900, 330, 0), (900, 900, 0), (236, 900, 0)), ((60, 440, 0), (236, 440, 0), (236, 900, 0), (60, 900, 0))], P('grass', 2)))
    for i in range(26):
        x, y = r.uniform(300, 620), r.uniform(330, 640)
        if x > river_path(y)[0] + 60:
            tree.append((sakura if r.random() < .3 else broadleaf)(950 + i, r.uniform(3.5, 5), r.uniform(7, 10), 2, 2, (-.5, -1)).move(x, y, 0))
    return join(g), join(tree)


def build():
    O = {}
    wb, wt = west_bank()
    O['River'] = water()
    O['E_near_bank'] = wb
    O['E_near_trees'] = wt
    O['E_near_bridge_s'] = bridge_south()
    O['E_near_roadblocks'] = join([roadblock(0, 8.0).place(236.6, y, 0, 270) for y in (-80, 80)])   # 路头的围挡，单独成件，主工程不想要可以关掉
    O['E_near_bridge_n'] = join([bridge_north(), footbridge((248.7, 74.35), (272, 48), (321.6, 60.2), 3.2, 0, 24, .128, 1.35, .33, 73.0)])
    a, b, l_ = sakura_belt()
    n, m, f, t = town()
    ug, ut = upstream()
    O['E_mid_bank'] = join([east_bank(), l_])
    O['E_mid_sakura'] = join([a, b])
    O['E_mid_town'] = join(n)
    O['E_mid_trees'] = join(t)
    O['E_far_town'] = join(m + f)
    O['E_far_fields'] = join([ug, ut])
    return O, {}
