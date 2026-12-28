"""西面：边界水渠、住宅区、继续西去的两条路、水塔、澡堂烟囱、摩天轮、水田和梯田、零星高楼。"""
from kit import *

LANES = (-239.8, -273.8, -307.8, -341.8, -375.8)
SPOTS = ((-330, 118, 15), (-290, -130, 17), (-268, 36, 0))    # 水塔、澡堂
MOUTHS = (-160.0, 0.0, 160.0)


def canal():
    """x -233.3 到 -237.3 的水渠：石墙、栏杆、五座小桥。"""
    g = []
    ms, cl = S('masonry'), P('conc_l')
    cuts = [(m - 3.5, m + 3.5) for m in MOUTHS] + [(s_ - 7.2, s_ + 7.2) for s_ in (-80, 80)]
    cuts.sort()
    ya, yb = -232.4, 239.0
    vz = lambda q: ms.r[1] + np.clip(q.P[..., 2] + 2.4, 0, 4) * (ms.r[3] - ms.r[1]) / 4
    for x, s_ in ((-233.3, -1), (-237.3, 1)):
        for u, v, zt in ((ya, -87.25, .1), (-87.25, -72.75, -.08), (-72.75, 72.75, .1), (72.75, 87.25, -.08), (87.25, yb, .1)):   # 大路底下压低，不顶出路面
            a, b = ((x, u), (x, v)) if s_ < 0 else ((x, v), (x, u))
            q = quads([((*a, -2.4), (*b, -2.4), (*b, zt), (*a, zt))], ms, (.62, .95))
            if q.N[0, 0, 0] * s_ < 0:
                q = q.flip()
            q.UV[..., 1] = vz(q)
            g.append(q)
    g.append(quads([((-237.4, ya, -1.55), (-233.2, ya, -1.55), (-233.2, yb, -1.55), (-237.4, yb, -1.55))], P('wet')))
    w = strip((-235.3, ya), (-235.3, yb), -2.05, 2.05, -1.5, Look('M_river', (0, .30, 1, .62), per=36.0), 4)
    g.append(w)
    for y, f in ((ya, 1), (yb, -1)):                          # 两头涵洞
        q = box(-237.3, -233.3, y - .01, y + .01, -2.4, .12, ms, 'n' if f > 0 else 's', (.6, .9))
        g += [q, box(-236.6, -234.0, y + f * .02 - .01, y + f * .02 + .01, -2.0, -.7, P('void'), 'n' if f > 0 else 's', .5)]
    seg = []
    y = ya
    for a, b in cuts:
        seg.append((y, a))
        y = b
    seg.append((y, yb))
    for a, b in seg:
        g.append(box(-233.42, -233.0, a, b, -.05, .24, cl, 'wet', (.85, 1)))
        g.append(box(-237.72, -237.24, a, b, -.05, .28, cl, 'wet', (.85, 1)))
        g.append(railing([(-233.24, a + .2, .24), (-233.24, b - .2, .24)], 0, .92, 2.6, 'white_m', False, (1.0, .52), .03, 2))
        g.append(railing([(-237.48, a + .2, .28), (-237.48, b - .2, .28)], 0, .88, 2.6, 'white_m', False, (1.0, .52), .03, 2))
        g.append(flower_row((-233.75, a + .5, -1.52), (-233.75, b - .5, -1.52), .8, 'tuft', 1))
    for m in MOUTHS:                                         # 小石桥
        g.append(box(-238.0, -232.9, m - 3.5, m + 3.5, -.5, .12, P('stone'), 'sn', (.7, .95)))
        g.append(quads([((-238.0, m - 3.1, .125), (-233.0, m - 3.1, .125), (-233.0, m + 3.1, .125), (-238.0, m + 3.1, .125))], Gd('walk')))
        for s_ in (-1, 1):
            y0, y1 = sorted((m + s_ * 3.08, m + s_ * 3.5))
            g.append(box(-237.9, -233.02, y0, y1, .1, .78, P('stone'), 'snwet', (.8, 1)))
            for x in (-237.75, -233.25):
                g.append(cbox(x, m + s_ * 3.29, .1, .56, .56, 1.05, .05, P('stone_d'), (.8, 1)))
    for s_ in (-80, 80):                                      # 两条大路过渠
        g.append(quads([((-242, s_ - 4, 0), (-233, s_ - 4, 0), (-233, s_ + 4, 0), (-242, s_ + 4, 0))], Gd('road')))
        for k in (-1, 1):
            a, b = sorted((s_ + k * 4, s_ + k * 7))
            g.append(quads([((-242, a, .12), (-233, a, .12), (-233, b, .12), (-242, b, .12))], Gd('walk')))
            g.append(quads([((-242, s_ + k * 4, 0), (-233, s_ + k * 4, 0), (-233, s_ + k * 4, .12), (-242, s_ + k * 4, .12)) if k > 0 else ((-233, s_ + k * 4, 0), (-242, s_ + k * 4, 0), (-242, s_ + k * 4, .12), (-233, s_ + k * 4, .12))], cl, .85))
            y0, y1 = sorted((s_ + k * 6.95, s_ + k * 7.25))
            g.append(box(-238.2, -233.0, y0, y1, -.6, .34, cl, 'snwet', (.75, 1)))
            g.append(railing([(-238.1, s_ + k * 7.1, .34), (-233.1, s_ + k * 7.1, .34)], 0, .9, 2.4, 'white_m', True, (1.0,), .035, 2))
    return join(g)


def streets():
    """渠边巷、纵巷、横街、两条大路。"""
    g, f = [], []
    rd, wk = Gd('road'), Gd('walk')
    ys = [(-229, -163.2), (-156.8, -87), (-73, -3.2), (3.2, 73), (87, 156.8), (163.2, 236)]
    for i, x in enumerate(LANES):
        for a, b in ys:
            (g if i < 2 else f).append(strip((x, a), (x, b), -2.0, 2.0, .03, P('asphalt', 0 if i < 2 else 1), 1))
            if i < 2:
                for s_ in (-1, 1):
                    g.append(strip((x + s_ * 1.72, a), (x + s_ * 1.72, b), -.07, .07, .045, P('white'), 1))
    for m in MOUTHS:
        g.append(strip((-273.8, m), (-238.0, m), -3.2, 3.2, .035, wk, 1))
        f.append(strip((-396, m), (-273.8, m), -3.2, 3.2, .035, P('asphalt', 1), 2))
    for s_ in (-80, 80):
        g.append(strip((-330, s_), (-242, s_), -4, 4, .0, rd, 3))
        f.append(strip((-640, s_), (-330, s_), -4, 4, .02, rd, 5))
        for a, b in ((-7, -4), (4, 7)):
            g.append(strip((-330, s_), (-242, s_), a, b, .12, wk, 3))
            f.append(strip((-470, s_), (-330, s_), a, b, .12, P('conc', 2), 1))
            e = a if a > 0 else b
            q = ((-330, s_ + e, 0), (-242, s_ + e, 0), (-242, s_ + e, .12), (-330, s_ + e, .12))
            g.append(quads([q if a > 0 else (q[1], q[0], q[3], q[2])], P('conc_l'), .85))
    # 地面
    g.append(quads([((-330, -229.5, 0 - .02), (-237.7, -229.5, -.02), (-237.7, 240, -.02), (-330, 240, -.02))], P('conc')))
    f.append(quads([((-400, -262, -.05), (-330, -262, -.05), (-330, 262, -.05), (-400, 262, -.05)), ((-330, -262, -.05), (-233, -262, -.05), (-233, -229.5, -.05), (-330, -229.5, -.05))], P('conc', 1)))
    f.append(quads([((-1000, -262, -.05), (-400, -262, -.05), (-400, 262, -.05), (-1000, 262, -.05))], P('grass', 2)))
    return join(g), join(f)


def blocks():
    """住宅：第一列细模，往外逐级省。"""
    r = rng(502)
    near, mid, far, tree = [], [], [], []
    L0 = [house(510 + i, r.uniform(8.6, 9.8), r.uniform(7.6, 8.4), 0, 0) for i in range(9)]
    L1 = [house(530 + i, r.uniform(8.6, 10), r.uniform(7.4, 8.4), 1, 0) for i in range(10)]
    L1b = [house(550 + i, r.uniform(8.6, 10), r.uniform(7.4, 8.4), 1, 1, back=False) for i in range(8)]
    L2 = [house_far(570 + i, r.uniform(8, 10), r.uniform(7, 8.4), 1) for i in range(12)]
    L3 = [house_far(590 + i, r.uniform(8, 10), r.uniform(7, 8.4), 2) for i in range(12)]
    GD = [garden(600 + i, 12.0, 13.6, 0, 0, r.choice((-3.2, 3.2))) for i in range(6)]
    cols = []
    for i, x in enumerate(LANES):
        if i:
            cols.append((x + 9.9, 270, i, 'e'))
        cols.append((x - 9.9, 90, i, 'w'))
    iv = [(-228, -165.5), (-154.5, -88.5), (-71.5, -5.5), (5.5, 71.5), (88.5, 154.5), (165.5, 232)]
    ax = (-160, -80, 0, 80, 160)
    k = 0
    for x, yaw, i, s_ in cols:
        for a, b in iv:
            n = int((b - a) // 12.6)
            w = (b - a) / n
            for j in range(n):
                y = a + w * (j + .5)
                k += 1
                if any(math.hypot(x - sx, y - sy) < sr for sx, sy, sr in SPOTS):
                    continue
                d = min(abs(y - m) for m in ax)
                u = r.random()
                if x > -252:                                  # 临渠第一列
                    if u < .07 and d > 20:
                        for q in range(3):
                            tree.append((sakura if q == 1 else broadleaf)(620 + k + q, 2.6, 6.0, 1, 0, (1, 0)).move(x + 3.5 * (q - 1), y + (q - 1) * 3.6, 0))
                        continue
                    h_ = L0[(k * 5) % 9] if d < 17 else L1[(k * 3) % 10]
                    near.append(h_.place(x - .4, y, 0, yaw))
                    near.append(GD[k % 6].place(x + .6, y, 0, yaw))
                    if u > .45:
                        tree.append((sakura if u > .80 else broadleaf)(640 + k, r.uniform(1.4, 1.9), r.uniform(3.6, 4.6), 1, 0, (1, 0)).move(x + 5.8, y + (4.6 if k % 2 else -4.6), 0))
                elif x > -290:
                    if u < .08:
                        continue
                    mid.append(L1b[(k * 3) % 8].place(x, y, 0, yaw)) if d < 24 or x > -270 else far.append(L2[(k * 5) % 12].place(x, y, 0, yaw))
                    if d < 17:
                        mid.append(garden(700 + k % 4, 12.0, 13.6, 1, 1, 0).place(x, y, 0, yaw))
                else:
                    if u < .16:
                        if u < .08:
                            tree.append((sakura if u < .035 else broadleaf)(660 + k, 3.2, 6.8, 2, 1, (1, 0)).move(x, y, 0))
                        continue
                    far.append((L2 if x > -335 else L3)[(k * 5) % 12].place(x + r.uniform(-.6, .6), y, 0, yaw + r.choice((0, 0, 90)), r.uniform(.94, 1.1)))
    return near, mid, far, tree


def poles():
    """路边电线杆和电线，把视线带向远处。"""
    g, f = [], []
    for s_ in (-80, 80):
        xs = [-246 - 27 * i for i in range(13)]
        y = s_ + 6.4
        for i, x in enumerate(xs):
            n = i < 3
            (g if n else f).append(util_pole(0 if n else 1 if i < 7 else 2, 9.2, i % 3 == 1, 0 if n else 1).place(x, y, .1, 90))
        for i, (a, b) in enumerate(zip(xs[:-1], xs[1:])):
            (g if i < 3 else f).append(pole_wires((a, y, .1), (b, y, .1), 90, 9.2, 0 if i < 3 else 1, .5, .018 if i < 3 else .04, 5 if i < 3 else 2))
    for m in MOUTHS:
        xs = [-243.4, -270, -302, -334]
        for i, x in enumerate(xs):
            (g if i < 2 else f).append(util_pole(0 if i < 2 else 1, 8.6, i == 1, 0 if i < 2 else 1).place(x, m + 3.7, 0, 90))
        for i, (a, b) in enumerate(zip(xs[:-1], xs[1:])):
            (g if i < 1 else f).append(pole_wires((a, m + 3.7, 0), (b, m + 3.7, 0), 90, 8.6, 0 if i < 1 else 1, .5, .018 if i < 1 else .03, 5 if i < 1 else 3))
    return join(g), join(f)


def dress():
    """口子和路头的小东西。"""
    r = rng(503)
    g = []
    for m, a, b in ((-160, 'v1', 'shop3'), (0, 'v2', 'shop5'), (160, 'v4', 'shop1')):
        g.append(traffic_mirror().place(-242.4, m - 4.2, 0, 70))
        g.append(vending(int(abs(m)) % 3).place(-243.4, m - 5.2 + .0, 0, 90))
    for s_, d in ((-80, 'dir_w'), (80, 'dir_w')):            # 售货机放在人行道外侧的平地上
        g.append(sign_post(d, 2.9, 1.25, 4.6, 0, False, True, 'steel', .07).place(-247.5, s_ - 6.6, .12, 90))
        g.append(sign_post('limit', .62, .62, 2.6, 0).place(-240.6, s_ + 6.5, .12, 90))
        g.append(vending(1).place(-243.6, s_ - 7.8, .02, 0))
        g.append(vending(2).place(-244.9, s_ - 7.8, .02, 0))
        for i, (x, yy, yaw, c, v) in enumerate(((-262, -2, 90, 'white', False), (-292, 2, 270, 'sky', True), (-318, 2, 270, 'yellow', False), (-356, -2, 90, 'red', False))):
            g.append(car(c, 0 if i < 2 else 1, van=v).place(x + (s_ > 0) * 9, s_ + yy, .02, yaw))
        for x in (-256, -278, -300, -322):
            g.append(sakura(505 + int(-x) % 7, 2.2, 5.2, 1, 0, (1, .2)).move(x, s_ - 6.0, .1))
    for y in np.arange(-222, 236, 13.0):                       # 渠边盆花、灌木
        if min(abs(y - m) for m in (-160, -80, 0, 80, 160)) > 9:
            g.append(bush(506 + int(r.integers(5)), .42, 0, Cr('sakura_d' if r.random() < .4 else 'green'), 6).move(-242.3, y, 0))
    for a in range(-332, -240, 23):                           # 铁路围栏内侧：油菜花、灌木、几棵树
        g.append(flower_row((a, -231.5, -.02), (a + 21, -231.5, -.02), .75, 'rape', 1))
        g.append(bush(508 + a % 5, .7, 0, Cr('sakura_d' if a % 2 else 'green'), 6).move(a + 22, -230.9, -.05))
    for x, k in ((-250, 1), (-268, 0), (-296, 1), (-318, 0)):
        g.append((sakura if k else broadleaf)(512 + k + int(-x) % 5, 2.4, 5.4, 1, 0, (1, .6)).move(x, -230.4, -.05))
    return join(g)


def landmarks():
    """水塔、澡堂、公寓高楼、工厂烟囱、游乐园。"""
    r = rng(504)
    m, f = [], []
    m.append(water_tower(1).move(-330, 118, 0))
    m.append(box(-342, -318, 107, 129, -.04, .3, P('conc_l', 1), 'snwet'))
    for a in range(0, 24, 4):
        m.append(mesh_panel((-342 + a, 129), (-338 + a, 129), .3, 1.7))
    # 澡堂：歇山大屋顶 + 门帘 + 烟囱
    w1, vm = P('ivory', 1), P('darkwood', 1)
    b = [box(-7, 7, -5.4, 5.4, 0, 4.2, w1, 'snwe', (.85, .8)), roof_hip(14, 10.8, 4.2, 30, 1.3, S('roof_navy'), P('navy', 1), P('cream', 1), 0),
         box(-2.7, 2.7, -7.4, -5.4, 0, 3.0, w1, 'swe', (.85, .8)), roof_gable(5.4, 4.6, 3.0, 34, .9, S('roof_navy'), P('navy', 1), 'y', P('cream', 1), 0).move(0, -6.2, 0), gable_wall(5.4, 4.6, 3.0, 34, w1, 'y').sel(np.array([1])).move(0, -5.1, 0),
         quads([((-1.6, -7.44, 1.3), (1.6, -7.44, 1.3), (1.6, -7.44, 2.5), (-1.6, -7.44, 2.5))], P('deepblue', 1)), quads([((-1.0, -7.42, 0), (1.0, -7.42, 0), (1.0, -7.42, 1.4), (-1.0, -7.42, 1.4))], vm)]
    for x in (-5.2, 5.2):
        b.append(put(window(2.2, 1.2, Wn('sq', 3), 0, vm, True, .9), 's', x, 1.4, 14, 10.8))
    for y in (-2.6, 2.4):
        b.append(put(window(2.0, 1.1, Wn('sq', 5), 1, vm, True, .8), 'e', y, 1.6, 14, 10.8))
    m.append(join(b).place(-291, -130, 0, 90))
    m.append(chimney(22, 1.15, 1, 'bath').rotz(150).move(-299.5, -122.5, 0))
    # 公寓高楼
    for i, (x, y, by, fl, yaw, h) in enumerate(((-352, -196, 5, 9, 95, 1), (-428, -176, 5, 14, 84, 2), (-468, -214, 5, 12, 100, 2), (-392, -40, 4, 10, 80, 1), (-436, -46, 4, 13, 96, 2), (-394, 196, 5, 8, 100, 1), (-520, -168, 4, 15, 88, 3))):
        f.append(apartment(720 + i, by, fl, 10.5, 1, h).place(x, y, 0, yaw))
    for i, (x, y, w, d, fl, yaw) in enumerate(((-404, -152, 14, 11, 6, 92), (-402, -118, 16, 12, 7, 86), (-300, 206, 13, 11, 5, 90))):
        f.append(office(740 + i, w, d, fl, 1, 3.3, sign='shop%d' % i).place(x, y, 0, yaw))
    # 工厂
    for x, y, H, r0 in ((-648, -205, 58, 3.4), (-668, -190, 50, 3.0)):
        f.append(chimney(H, r0, 3, 'stack').move(x, y, 0))
    for x, y, w, d, hh in ((-625, -214, 44, 20, 11), (-632, -186, 30, 16, 15)):
        f += [box(x - w / 2, x + w / 2, y - d / 2, y + d / 2, -.5, hh, P('bluegrey', 3), 'snwe', (.85, 1)), roof_gable(w, d, hh, 12, .5, S('corr', True), P('steel', 3), 'x', None, 2).move(x, y, 0), gable_wall(w, d, hh, 12, P('bluegrey', 3)).move(x, y, 0)]
    return m, f


def fairground():
    """游乐园：摩天轮（可转）、过山车、彩色帐篷、旋转木马。"""
    r = rng(505)
    wh, base, zc = ferris_wheel(25.0, 2, 16)
    cx, cy = -500.0, -96.0
    ya = 62
    R = rz(180 - ya)
    g = [base.xf(R, (cx, cy, 0)), coaster(2).rotz(76).move(-474, -20, 0)]
    for i, (x, y, s_) in enumerate(((-462, -112, 5), (-470, -78, 4.2), (-452, -92, 3.6), (-478, -128, 4.6))):
        c = ('awn_r', 'awn_b', 'yellow', 'awn_g')[i]
        g += [lathe([(s_, 0), (s_, 3.65)], 10, P('white', 2), (.85, .8), cx=x, cy=y), lathe([(s_ + .8, 3.0), (s_ * .5, 4.8), (.1, 6.6)], 10, P(c, 2), cx=x, cy=y), bar((x, y, 6.4), (x, y, 8.4), .08, 3, P('white', 2)), quads([((x, y, 7.4), (x + 1.4, y, 7.6), (x + 1.4, y, 8.2), (x, y, 8.3))], P(c, 2)).two(.02)]
    for i in range(12):
        t = r.random() * 6.28
        g.append((sakura if i % 3 == 0 else broadleaf)(730 + i, r.uniform(2.8, 3.8), r.uniform(6, 8), 2, 2, (1, 0)).move(-478 + 36 * math.cos(t) * r.uniform(.8, 1.1), -92 + 48 * math.sin(t), 0))
    return join(g), (wh.xf(R), (cx, cy, zc), 'turn', (math.sin(math.radians(ya)), 0, math.cos(math.radians(ya))), 360, 90.0)


def fields():
    """水田、梯田、农舍、远处零散的房子和树。"""
    r = rng(506)
    N_ = Noise(507)
    g, tree = [], []
    # 平地田块
    for x0, x1, y0, y1 in ((-452, -404, 92, 150), (-452, -404, 156, 226), (-456, -410, -72, -58), (-560, -528, -70, 60), (-600, -540, -160, -100), (-452, -404, 6, 70)):
        n = max(1, int((y1 - y0) / 22))
        for i in range(n):
            a, b = y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n
            g.append(strip((x0, a + .8), (x1, a + .8), 0, b - a - 1.6, .06, Pd(int(r.integers(4))), 1))
    # 梯田：三片山坳各自成组，级高、起点都错开，中间是长树的沟；田面往里微抬，城里能看见田
    ux = np.array((-452.0, -470, -500, -530, -560, -592, -624, -664))
    uy = np.linspace(-150, 256, 24)
    U, V = np.meshgrid(ux, uy, indexing='ij')
    uz = np.clip(-(U + 474) * .212, -.4, 33) * smooth01(-150, -112, V) * smooth01(256, 216, V) - 3.4 + 1.6 * N_(U / 38, V / 38) * (U < -480)
    st = np.stack([0 * U, np.where(np.arange(len(uy)) % 2, .96, .04) * np.ones_like(U)], -1)      # 贴图一格一折，花纹不拉长
    e = grid(np.stack([U, V, uz], -1), Mt('floor', 285), st=st)
    g.append(e if e.N[0, 0, 2] > 0 else e.flip())

    def gz(x, y):                                            # 底层坡地在 (x, y) 处的高度，沟里的树照着它种
        i, j = np.interp(-x, -ux, np.arange(len(ux))), np.interp(y, uy, np.arange(len(uy)))
        a, b = min(int(i), len(ux) - 2), min(int(j), len(uy) - 2)
        p, q = i - a, j - b
        return float((uz[a, b] * (1 - p) + uz[a + 1, b] * p) * (1 - q) + (uz[a, b + 1] * (1 - p) + uz[a + 1, b + 1] * p) * q)
    lobes = ((-132, -30, 9, 1.0, 2.75, 0.0, 21), (-19, 92, 12, 1.9, 2.55, -7.0, 47), (103, 232, 11, 1.4, 2.95, 5.0, 73))
    spots = []
    for q, (ya, yb, K, zb, st, xo, sd) in enumerate(lobes):
        ys = np.linspace(ya, yb, 13)
        t = (ys - (ya + yb) / 2) / ((yb - ya) / 2)

        def edge(k):                                         # 中间往城里鼓，两头往山里收
            return -472 + xo - 12.2 * k - 34 * np.abs(t) ** 2.4 + 11 * N_(ys / 30 + sd, ys * 0 + k * .07 + 1.5)
        E = [edge(0)]
        for k in range(1, K + 1):                            # 田面最窄 6.5 米
            E.append(np.minimum(edge(k), E[-1] - 6.5))
        zf = lambda k: zb + st * k
        zi = lambda k: zf(k) + 1.45
        for k in range(K):
            z0, z1, z2 = (-.6 if k == 0 else zi(k - 1) - .2), zf(k), zi(k)
            x0, x1 = E[k], E[k + 1]
            n0, n1 = (1 if k % 3 == 2 else 0), len(ys) - (2 if (k + q) % 4 == 1 else 1)
            for j in range(n0, n1):
                lk = S('masonry', True) if (k + q + j // 6) % 3 == 0 else P('grass', 2) if k % 2 else P('grass_d', 2)
                g.append(quads([((x0[j], ys[j], z0), (x0[j + 1], ys[j + 1], z0), (x0[j + 1], ys[j + 1], z1), (x0[j], ys[j], z1))], lk, (.78, 1)))
                c = (1, 0, 2, 1, 0, 2, 3, 1, 2, 0)[(int((j + k * 2) // 4) * 3 + k * 7 + q * 2) % 10]
                g.append(quads([((x0[j], ys[j], z1), (x0[j + 1], ys[j + 1], z1), (x1[j + 1], ys[j + 1], z2), (x1[j], ys[j], z2))], Pd(c), off=ys[j] / 64.0))
            for sg, j in ((-1, n0), (1, n1)):                # 两头的侧坡，伸进沟里
                a_, b_ = (x0[j], ys[j]), (x1[j], ys[j])
                f = ((*a_, z0 - 3.5), (*b_, z0 - 3.5), (*b_, z2), (*a_, z1))
                e = quads([f if sg > 0 else (f[1], f[0], f[3], f[2])], P('grass_d', 2), (.75, 1))
                g.append(e if e.N[0, 0, 1] * sg > 0 else e.flip())
        spots += [(ys, E, zf, K)]
        for k, u, s_ in (((2, .35, 1.1), (6, .7, 1.0)), ((3, .3, 1.1), (7, .62, 1.05), (10, .4, 1.0)), ((2, .6, 1.05), (6, .3, 1.1)))[q]:
            y = ya + (yb - ya) * u
            x = float(np.interp(y, ys, E[k])) - 6.5
            g.append(house_far(750 + k + q, 10, 8, 2).place(x, y, zf(k) - .2, 90 + r.uniform(-20, 20), s_ * 1.15))
            tree.append(sakura(760 + k + q, 4.2, 8, 2, 2, (1, 0)).move(x + 2, y + 9.5, zf(k)))
        for i in range(11):                                  # 田埂上零星的树
            y, k = r.uniform(ya + 8, yb - 8), int(r.integers(1, K))
            tree.append((sakura if r.random() < .45 else broadleaf)(770 + i % 7, r.uniform(2.2, 3.6), r.uniform(4.6, 7), 2, 2, (1, 0)).move(float(np.interp(y, ys, E[k])) - 1.5, y, zf(k) - .2))
    for yc, w in ((-25, 5), (97, 5), (-142, 10), (240, 9)):  # 沟里的树
        for i in range(9):
            x, y = -470 - i * 15 + r.uniform(-4, 4), yc + r.uniform(-w, w)
            z = gz(x, y) - .4
            tree.append((sakura if r.random() < .3 else broadleaf)(780 + i, r.uniform(3.4, 5.0), r.uniform(7, 10), 2, 2, (1, 0)).move(x, y, z))
    # 远处零散的低层住宅
    L3 = [house_far(780 + i, r.uniform(8, 11), r.uniform(7, 9), 2) for i in range(10)]
    for i in range(64):
        x, y = r.uniform(-600, -404), r.uniform(-236, -108)
        if min(math.hypot(x - a, y - b) for a, b in ((-428, -176), (-468, -214), (-520, -168), (-402, -118), (-500, -96), (-478, -128))) < 22 or abs(y + 80) < 12:
            continue
        g.append(L3[int(r.integers(10))].place(x, y, 0, r.choice((90, 180, 100, 80)), r.uniform(.95, 1.15)))
    for i in range(30):
        x, y = r.uniform(-470, -398), r.uniform(-236, 236)
        if min(abs(y - 80), abs(y + 80)) > 9:
            tree.append((sakura if r.random() < .3 else broadleaf)(790 + i % 9, r.uniform(2.8, 3.8), r.uniform(6, 8), 2, 1, (1, 0)).move(x, y, 0))
    return join(g), join(tree)


def build():
    O, A = {}, {}
    n, m, f, t = blocks()
    sn, sf = streets()
    pn, pf = poles()
    lm, lf = landmarks()
    fg, wheel = fairground()
    fl, ft = fields()
    O['W_near_street'] = join([canal(), sn, pn, dress()])
    O['W_near_roadblocks'] = join([roadblock(0, 8.0).place(-236.6, y, 0, 90) for y in (-80, 80)])   # 路头的围挡，单独成件，主工程不想要可以关掉
    O['W_near_houses'] = join(n)
    O['W_near_trees'] = join(t)
    O['W_mid_town'] = join(m + lm + [pf])
    O['W_far_town'] = join(f + lf + [sf])
    O['W_far_fields'] = join([fl, fg])
    O['W_far_trees'] = ft
    A['A_ferris_wheel'] = wheel
    return O, A
