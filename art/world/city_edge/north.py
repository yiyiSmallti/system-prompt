"""北面：山脚小路和石挡墙、奥宫参道、缆车站、镜见隧道、近山树冠、半山观览电塔、第二层林山。"""
from kit import *

N1, N2, N3 = Noise(401), Noise(402), Noise(403)
STAIR_X, STAIR_Y0, STAIR_K = -160.0, 237.4, .16 / .42
TOWER = (-95.0, 470.0)
PLAZA = (-4.0, 252.0)


def stair_z(y):
    y = np.asarray(y, float)
    return .12 + np.clip(y - STAIR_Y0, 0, 62) * STAIR_K


def crest_y(x):
    return 343 + 13 * N1(np.asarray(x) / 85, np.asarray(x) * 0 + 2.2)


def hill(x, y):
    """近山地形高度。"""
    x, y = np.asarray(x, float), np.asarray(y, float)
    yc = crest_y(x)
    c = 30 + 8 * N2(x / 72, x * 0 + 5.1) - 8 * np.exp(-((x + 62) / 44) ** 2) + 7 * np.exp(-((x + 190) / 50) ** 2) + 4 * np.exp(-((x - 120) / 40) ** 2)
    e = smooth01(236, 150, x) * smooth01(-452, -330, x)
    t = np.clip((y - 241) / (yc - 241), 0, None)
    up = 2.6 + (c - 2.6) * smooth01(0, 1, t) ** .92
    dn = c - (c - 14) * smooth01(0, 105, y - yc)
    z = np.where(t < 1, up, dn) * e + (1 - e) * .8 * smooth01(238, 262, y)
    z = z + 2.4 * N3(x / 27, y / 27) * smooth01(0, .3, t) * e
    w = np.exp(-((x - STAIR_X) / 8.5) ** 4) * (y < 302)       # 参道
    z = z * (1 - w) + (stair_z(y) - .25) * w
    w = smooth01(19, 13, np.abs(x - PLAZA[0])) * smooth01(266, 261.5, y)       # 缆车站前的平地
    z = z * (1 - w) + .10 * w
    w = smooth01(15, 8.4, np.abs(x - 160)) * (y > 242.9) * smooth01(300, 262, y)    # 隧道口上方
    z = z * (1 - w) + np.maximum(z, 7.0) * w
    w = smooth01(228, 238.8, x)                              # 东头落到河岸护坡的坡顶
    return z * (1 - w) + .12 * w


def terrain():
    xs = np.unique(np.concatenate([np.arange(-452, 240, 19.0), (-176, -169, -164.5, -155.5, -151, -144, -23.5, -17.5, 9.5, 15.5, 143, 150.6, 151.6, 168.4, 169.4, 177, 233, 239.3)]))
    rows = np.array((241.0, 243.4, 249, 257, 262, 267, 276, 288, 302, 318, 334))
    yc = crest_y(xs)
    Y = np.concatenate([np.broadcast_to(rows, (len(xs), len(rows))), np.stack([yc + 4, yc + 34, yc + 72, yc + 112], 1)], 1)
    X = np.broadcast_to(xs[:, None], Y.shape)
    Pg = np.stack([X, Y, hill(X, Y)], -1)
    lk = Mt('floor', 70)
    g = []
    for j in range(Y.shape[1] - 1):
        g.append(grid(Pg[:, j:j + 2], lk if j % 2 else flipv(lk), .9))
    g = join(g)
    m = g.P.mean(1)                                          # 台阶、站前平地下面不留地形
    cut = (np.abs(m[:, 0] - PLAZA[0]) < 13.4) & (m[:, 1] < 262)
    cut |= (np.abs(m[:, 0] - 160) < 8.6) & (m[:, 1] < 243.4)
    return g.sel(~cut)


def foot():
    """山脚：小路、水沟、石挡墙、墙顶绿篱。"""
    r = rng(411)
    g = []
    cl, ms = P('conc_l'), S('masonry')
    g.append(strip((-233, 233), (238.8, 233), 0, 6.2, .12, Gd('prom'), 10))
    for a, b, ca, cb in ((-233, STAIR_X - 2.4, 0, 0), (STAIR_X + 2.4, PLAZA[0] - 13.4, 0, 1), (PLAZA[0] + 13.4, 160 - 8.9, 1, 1), (160 + 8.9, 238.8, 1, 0)):   # 路缘和水沟，三个口子处断开
        g.append(strip((a, 239.2), (b, 239.2), 0, .28, .20, cl, 1))
        g.append(box(a, b, 239.2, 239.48, .0, .2, cl, 's' + 'w' * ca + 'e' * cb, .85))
        g.append(strip((a, 239.48), (b, 239.48), 0, 1.5, -.18, P('stone_d'), 1, .7))
        g.append(quads([((b, 239.48, -.2), (a, 239.48, -.2), (a, 239.48, .2), (b, 239.48, .2))], cl, (.6, .8)))
        if ca:
            g.append(quads([((a, 241.0, -.2), (a, 239.48, -.2), (a, 239.48, .12), (a, 241.0, .12))][::1], cl, .7).flip())
        if cb:
            g.append(quads([((b, 241.0, -.2), (b, 239.48, -.2), (b, 239.48, .12), (b, 241.0, .12))], cl, .7))
    g.append(quads([((238.8, 241.0, -.2), (238.8, 239.48, -.2), (238.8, 239.48, .12), (238.8, 241.0, .12))], cl, .7))   # 水沟到河岸收口
    for x, y5 in ((PLAZA[0] - 13.4, -.3), (PLAZA[0] + 13.4, .3), (160 - 8.9, -.35), (160 + 8.9, .35)):   # 挡墙断口的端柱
        zt = max(float(hill(x + y5 * 1.5, 241.0)) + .5, 1.05)
        g += [cbox(x + y5, 241.05, -.2, .92, .95, zt + .2, .05, P('stone'), (.75, 1)), cbox(x + y5, 241.05, zt, 1.1, 1.13, .16, .04, cl, bottom=True)]
    # 挡墙：高度跟着地形走，三个口子处断开，断口用短墙往里接
    runs = ((-238.0, STAIR_X - 4.75), (STAIR_X + 4.75, PLAZA[0] - 13.4), (PLAZA[0] + 13.4, 160 - 8.9), (160 + 8.9, 238.8))
    uv = lambda q: ms.r[1] + np.clip(q.P[..., 2] + .2, 0, 4) * (ms.r[3] - ms.r[1]) / 4
    for a0, a1 in runs:
        n = max(1, int(round((a1 - a0) / 6.0)))
        xs = np.linspace(a0, a1, n + 1)
        zs = hill(xs, 241.0) + .12
        for a, b, za, zb in zip(xs[:-1], xs[1:], zs[:-1], zs[1:]):
            q = quads([((a, 240.82, -.2), (b, 240.82, -.2), (b, 241.0, zb), (a, 241.0, za))], ms, (.74, 1), off=a / 8.0)
            q.UV[..., 1] = uv(q)
            g.append(q)
            g.append(quads([((a, 240.86, za - .02), (b, 240.86, zb - .02), (b, 240.86, zb + .16), (a, 240.86, za + .16)), ((a, 240.86, za + .16), (b, 240.86, zb + .16), (b, 241.45, zb + .16), (a, 241.45, za + .16)), ((b, 240.86, zb - .02), (a, 240.86, za - .02), (a, 241.05, za - .02), (b, 241.05, zb - .02))], cl))
    for x, s_ in ((160 - 8.9, 1), (160 + 8.9, -1)):          # 隧道口两侧的回墙
        z, z1 = float(hill(x - s_ * .3, 241.0)) + .12, float(hill(x - s_ * .3, 243.4)) + .2
        q = quads([((x, 240.82, -.2), (x, 243.4, -.2), (x, 243.4, z1), (x, 240.82, z)) if s_ > 0 else ((x, 243.4, -.2), (x, 240.82, -.2), (x, 240.82, z), (x, 243.4, z1))], ms, (.7, .95))
        q.UV[..., 1] = uv(q)
        a, b = sorted((x, x - s_ * .5))
        g += [q, quads([((a, 240.86, z + .04), (b, 240.86, z + .04), (b, 243.4, z1 + .04), (a, 243.4, z1 + .04))], cl), quads([((x, 240.86, z), (x, 243.4, z1), (x, 243.4, z1 + .04), (x, 240.86, z + .04)) if s_ > 0 else ((x, 243.4, z1), (x, 240.86, z), (x, 240.86, z + .04), (x, 243.4, z1 + .04))], cl)]
    g.append(quads([((-238.0, 238.9, .10), (-233, 238.9, .10), (-233, 240.95, .10), (-238.0, 240.95, .10))], P('stone')))
    xs = np.linspace(-452, -238, 18)                         # 水渠以西没有挡墙，草坡直接接到山脚
    zs = hill(xs, 241.0)
    sl = np.stack([np.column_stack([xs, np.full(18, 235.6), np.full(18, -.08)]), np.column_stack([xs, np.full(18, 238.2), zs * .42]), np.column_stack([xs, np.full(18, 241.0), zs])], 1)
    g.append(grid(sl, Gd('grass')))
    zt = float(zs[-1])                                       # 石墙西头的收口：和正面一样是砌石，上沿一道压顶
    g.append(quads([((-238, 235.6, -.08), (-238, 241.0, -.08), (-238, 241.0, zt), (-238, 235.6, -.04))], S('masonry'), .88, st=((0, 0), (1, 0), (1, (zt + .08) / 4), (0, .01))))
    g.append(quads([((-238.06, 235.5, -.02), (-237.86, 235.5, -.02), (-237.86, 241.0, zt + .10), (-238.06, 241.0, zt + .10)), ((-237.86, 235.5, -.14), (-237.86, 241.0, zt - .06), (-237.86, 241.0, zt + .10), (-237.86, 235.5, -.02))], P('conc_l')))
    gap = lambda x: abs(x - STAIR_X) < 4.6 or abs(x - PLAZA[0]) < 15.0 or abs(x - 160) < 9.6
    for x in np.arange(-226, 230, 24.0):
        if not gap(x) and not gap(x + 5):
            g.append(lamp_post(0, 0, 5.4, 1.3).move(x, 239.0, .12))
    for x in (-207, -120, -64, 58, 112, 205):
        g.append(bench().move(x, 238.3, .12))
    for a, b in ((-231, -172), (-148, -24), (18, 146), (174, 231)):
        g.append(flower_row((a, 240.3, -.18), (b, 240.3, -.18), .62, 'tuft', 1))
    return join(g)


def shrine_path():
    """(-160,233) 口：石鸟居、石阶、鸟居群、石灯笼，尽头一座小社。"""
    g = []
    st, sd = P('stone'), P('stone_d')
    n = 147
    for i in range(n):
        y = STAIR_Y0 + i * .42
        z = .12 + i * .16
        g.append(quads([((-162.0, y, z), (-158.0, y, z), (-158.0, y, z + .16), (-162.0, y, z + .16)), ((-162.0, y, z + .16), (-158.0, y, z + .16), (-158.0, y + .42, z + .16), (-162.0, y + .42, z + .16))], st, np.array(((.72, .72, .86, .86), (1, 1, .86, .86)))))
    ye, ze = STAIR_Y0 + n * .42, .12 + n * .16
    for s_ in (-1, 1):                                       # 两侧垂带石和石挡
        x0, x1 = sorted((STAIR_X + s_ * 2.0, STAIR_X + s_ * 2.5))
        a, b = (STAIR_Y0 - .4, .12), (ye, ze)
        g.append(quads([((x0, a[0], a[1] + .34), (x1, a[0], a[1] + .34), (x1, b[0], b[1] + .34), (x0, b[0], b[1] + .34))], P('conc_l')))
        for x, f in ((x0, -1), (x1, 1)):
            q = ((x, a[0], a[1] - 1.2), (x, b[0], b[1] - 1.2), (x, b[0], b[1] + .34), (x, a[0], a[1] + .34))
            g.append(quads([q if f > 0 else (q[1], q[0], q[3], q[2])], sd, (.7, 1)))
        g.append(quads([((x0, a[0], a[1] - .3), (x1, a[0], a[1] - .3), (x1, a[0], a[1] + .34), (x0, a[0], a[1] + .34))], sd, .9))
        for sx, w in ((s_ * 3.55, 2.1),):                    # 口子两侧的石墙段
            xa, xb = sorted((STAIR_X + s_ * 2.5, STAIR_X + s_ * 4.75))
            z = float(hill(xb if s_ > 0 else xa, 241.0)) + .12
            q = quads([((xa, 240.82, -.2), (xb, 240.82, -.2), (xb, 241.0, z), (xa, 241.0, z))], S('masonry'), (.74, 1), off=xa / 8.0)
            ms = S('masonry')
            q.UV[..., 1] = ms.r[1] + np.clip(q.P[..., 2] + .2, 0, 4) * (ms.r[3] - ms.r[1]) / 4
            g.append(q)
            g.append(box(xa, xb, 240.86, 241.45, z - .02, z + .16, P('conc_l'), 'sntb'))
    g.append(torii(5.0, 5.6, 0, True).move(STAIR_X, 235.9, .12))
    for i in range(15):
        y = STAIR_Y0 + 3.4 + i * 3.6
        g.append(torii(3.3, 3.5, 0, False, 0 if i < 4 else 1).move(STAIR_X, y, float(stair_z(y)) + .1))
    for y in (236.6, 245.0, 256.0):
        for s_ in (-1, 1):
            z = float(stair_z(y)) if y > 240 else .12
            g.append(stone_lantern().scale(1.12).move(STAIR_X + s_ * (3.35 if y > 240 else 3.5), y, z - (.0 if y < 240 else .2)))
    # 奥宫小社
    w = P('ivory', 1)
    vm, rf = P('vermilion', 1), P('greygreen', 1)
    s = [box(-4, 4, -3, 3, -2.5, .5, P('stone', 1), 'snwet', (.75, 1)), box(-2.9, 2.9, -2, 2, .5, 3.6, w, 'snwe', (.9, .7)), roof_hip(5.8, 4.0, 3.5, 36, 1.5, S('roof_green'), rf, vm, 1)]
    for x in (-2.9, -1.0, 1.0, 2.9):
        s.append(box(x - .13, x + .13, -2.14, -1.9, .5, 3.6, vm, 'swe', (1, .7)))
    s += [box(-1.0, 1.0, -2.06, -2.0, .5, 2.8, P('darkwood', 1), 's', .8), box(-3.0, 3.0, -2.1, -2.0, 3.1, 3.4, vm, 'sb')]
    g.append(join(s).scale(1.25).move(STAIR_X, ye + 7.5, ze + .4))
    g.append(sign_post('okumiya', 1.5, .5, 2.4, 0).move(STAIR_X + 4.3, 236.4, .12))
    return join(g)


def ropeway():
    """(0,233) 口：缆车下站、站前小广场、索道和吊厢，过近山脊接到电塔。"""
    g = []
    cl = P('conc_l')
    px, py = PLAZA
    g.append(paving(px - 13.4, px + 13.4, 240.9, 262, .12, Gd('prom')))
    g.append(quads([((px - 13.4, 239.2, .121), (px + 13.4, 239.2, .12), (px + 13.4, 240.9, .12), (px - 13.4, 240.9, .12))], P('stone')))
    g.append(ropeway_station(0).move(px, py + 1.5, .1))
    ms = S('masonry')
    for (x0, y0), (x1, y1) in (((px - 13.4, 262), (px + 13.4, 262)), ((px - 13.4, 240.9), (px - 13.4, 262)), ((px + 13.4, 262), (px + 13.4, 240.9))):
        n = 4                                                # 广场三面的石挡墙
        for i in range(n):
            a = np.array((x0, y0)) + (np.array((x1, y1)) - (x0, y0)) * i / n
            b = np.array((x0, y0)) + (np.array((x1, y1)) - (x0, y0)) * (i + 1) / n
            o = np.array(((b - a)[1], -(b - a)[0]))
            o = o / np.linalg.norm(o) * -.7                   # 向外取地形高
            za, zb = (max(.5, float(hill(*(p + o * (5 if p[1] > 241.5 else .5))))) + .15 for p in (a, b))   # 靠路的一头和山脚挡墙等高
            q = quads([((*a, -.2), (*b, -.2), (*b, zb), (*a, za))], ms, (.74, 1))
            q.UV[..., 1] = ms.r[1] + np.clip(q.P[..., 2] + .2, 0, 6) * (ms.r[3] - ms.r[1]) / 6
            g.append(q)
            g.append(quads([((*a, za), (*b, zb), (*(b + o), zb), (*(a + o), za))], cl))
            q = quads([((*(b + o), -.2), (*(a + o), -.2), (*(a + o), za), (*(b + o), zb))], ms, (.74, 1))   # 墙背：地势低的地方看得见
            q.UV[..., 1] = ms.r[1] + np.clip(q.P[..., 2] + .2, 0, 6) * (ms.r[3] - ms.r[1]) / 6
            g.append(q)
    for x in (px - 9.5, px + 9.5):
        g.append(join([cbox(0, 0, 0, 3.0, 1.6, .5, .06, cl, (.8, 1)), quads([((-1.35, -.65, .505), (1.35, -.65, .505), (1.35, .65, .505), (-1.35, .65, .505))], P('soil')), flower_row((-1.3, -.1, .5), (1.3, -.1, .5), .6, 'rape', 1)]).move(x, 243.6, .12))
    g.append(vending(2).move(px + 6.6, 250.4, .12))
    g.append(bench().move(px - 7.6, 249.6, .12))
    # 索道
    p0 = np.array((px - 1.6, py + 6.0, 7.4))
    yc = float(crest_y(-42.0))
    p1 = np.array((-42.0, yc, float(hill(-42.0, yc)) + 13.0))
    p2 = np.array((TOWER[0] + 6, TOWER[1] - 12, 73.0))
    c = P('dark_m', 1)
    far = []
    for a, b, sg in ((p0, p1, 1.6), (p1, p2, 3.4)):
        d = (b - a)[:2] / np.linalg.norm((b - a)[:2])
        l_ = np.array((-d[1], d[0], 0)) * 1.7
        for s_ in (-1, 1):
            far.append(wires(a + l_ * s_, b + l_ * s_, sg, .05, 1, 8, 'dark_m'))
        for i, t in enumerate((.28, .74) if sg < 2 else (.22, .58)):
            s_ = 1 if i % 2 else -1
            p = a + (b - a) * t + l_ * s_
            p[2] -= sg * 4 * t * (1 - t)
            far.append(gondola(1, i * 2 + (sg > 2)).rotz(math.degrees(math.atan2(d[1], d[0]))).move(*p))
    x, y, z = p1
    s = P('steel', 1)                                         # 山脊上的支架
    for a, b in (((x - 2.6, y - 2, z - 18), (x - .5, y, z)), ((x + 2.6, y - 2, z - 18), (x + .5, y, z)), ((x, y + 3, z - 18), (x, y, z))):
        far.append(beam(a, b, .5, .5, s))
    far.append(beam((x - 2.3, y, z), (x + 2.3, y, z), .4, .5, s, ends=True))
    # 上站
    far.append(join([box(-6, 6, -4, 4, -8, 0, P('conc_l', 2), 'snwe', (.8, 1)), box(-5, 5, -3, 3, 0, 5, P('white_m', 2), 'snwe'), roof_gable(10, 6, 5, 26, 1.0, S('roof_red', True), P('brickred', 2), 'x', None, 1),
                     quads([((-4.2, -3.06, 1), (4.2, -3.06, 1), (4.2, -3.06, 3.8), (-4.2, -3.06, 3.8))], Wn('band', 1, True), B=.95)]).move(TOWER[0] + 7.8, TOWER[1] - 8, 68))
    return join(g), join(far)


def tunnel():
    """(160,233) 口：石砌隧道口，路面从口子进去。"""
    g = [portal(7.0, 5.0, 0, 'tunnel', 9.0, 'masonry', 5.4, 7.0).move(160, 243.2, .10)]
    g.append(quads([((151.1, 239.2, .12), (168.9, 239.2, .12), (168.9, 243.3, .12), (151.1, 243.3, .12))], Gd('prom')))
    g.append(quads([((156.4, 239.2, .125), (163.6, 239.2, .125), (163.6, 252.2, .125), (156.4, 252.2, .125))], P('asphalt'), np.array(((1, 1, .45, .45),))))
    for x in (155.2, 164.8):
        g.append(lamp_post(1, 0, 4.2).move(x, 241.4, .12))
    for x in (151.4, 168.6):
        g.append(cbox(x, 241.7, -.2, 4.6, 1.8, .75, .06, P('conc_l'), (.75, 1)))
        g.append(flower_row((x - 2.1, 241.7, .5), (x + 2.1, 241.7, .5), .7, 'rape', 1))
    g.append(sign_post('noentry', .7, .7, 2.6, 0).move(154.0, 239.0, .12))
    return join(g)


def forest():
    """近山：前排一棵棵的树，后面是连成片的树冠；樱花成簇。"""
    r = rng(431)
    front, dom, card = [], [], []
    bad = lambda x, y, d=0: (abs(x - STAIR_X) < 4.4 + d and y < 318) or (abs(x - PLAZA[0]) < 14.8 + d and y < 264 + d) or (abs(x - 160) < 9.4 and y < 245.0)
    v = (0, -1)
    bl = [broadleaf(440 + i, r.uniform(2.7, 3.4), r.uniform(6.4, 8.2), 1, 0, v, i % 2 == 1) for i in range(5)]
    sk = [sakura(450 + i, r.uniform(2.9, 3.5), r.uniform(6.0, 7.2), 1, 0, v) for i in range(4)]
    x = -231.0
    i = 0
    while x < 233:
        y = 244.2 + r.uniform(0, 3.0)
        if not bad(x, y, 1.2):
            z = float(hill(x, y)) - .15
            k = r.random()
            if abs(x - STAIR_X) < 14 or abs(x - PLAZA[0]) < 24 or abs(x - 160) < 18:
                k = .1 if i % 2 else .5
            if k < .34:
                front.append(sk[int(r.integers(4))].place(x, y, z, 180 + r.uniform(-20, 20), r.uniform(.9, 1.12)))
            elif k < .72:
                front.append(bl[int(r.integers(5))].place(x, y, z, 180 + r.uniform(-20, 20), r.uniform(.85, 1.1)))
            else:
                for q in range(2):
                    front.append(cedar(460 + i * 3 + q, r.uniform(8, 11.5), 0, v).move(x + q * 3.2 - 1.4, y + r.uniform(0, 3), z))
        x += r.uniform(6.6, 8.6)
        i += 1
    for x in np.arange(-229, 233, 5.2):                      # 墙顶灌木
        if not bad(x, 242, 1.0) and r.random() < .62:
            front.append(bush(470 + int(r.integers(6)), r.uniform(.6, .95), 0, Cr('green_d' if r.random() < .6 else 'green'), 6).move(x + r.uniform(-1, 1), 242.3, float(hill(x, 242.3)) - .1))
    M = Noise(77)
    y, row = 249.0, 0
    while y < 372:
        near = y < 286
        step = 7.0 if near else 8.4
        for x in np.arange(-424 + (row % 2) * step / 2, 236, step):
            px, py = x + r.uniform(-1.5, 1.5), y + r.uniform(-1.4, 1.4)
            if bad(px, py, 1.8) or (px > 205 and py > 300 and r.random() < .5):
                continue
            z = float(hill(px, py))
            if z < 1.4 or py > crest_y(px) + 13:
                continue
            s_ = step * r.uniform(.56, .72)
            q_ = np.arange(6) * math.pi / 3
            dz = np.clip(z - float(hill(px + np.cos(q_) * s_ * .8, py + np.sin(q_) * s_ * .8).min()) - .6, 0, 4.0)   # 坡陡的地方往下埋，底面不露
            n = float(M(px / 34 + 3, py / 26))
            sk_ = n > .26 or r.random() < .035
            dk = r.random() < .5
            v_ = (-px * .5, -(py - 60) * 1.0)               # 片子朝向城里
            v_ = np.array(v_) / math.hypot(*v_)
            if not sk_ and r.random() < (.12 if near else .09):
                card.append(cedar(480 + len(card), r.uniform(9.5, 13.5), 0 if near else 1, v_, False).move(px, py, z - .8))
                continue
            nm = ('sakura%d' % r.integers(3) if sk_ else 'green%d' % (2 + r.integers(2) if dk else r.integers(2))) if near else (('sakuraf%d' if sk_ else 'greenf%d') % r.integers(2))
            lk = Cr(('sakura' if sk_ else 'green_d' if dk else 'green') if near else ('sakura_m' if sk_ else 'green_m'))
            H_ = s_ * r.uniform(1.75, 2.15)
            H_ *= .86 if y < 264 else 1
            dom.append(dome(px, py, z - .4 - dz, s_ * .90, H_ * .88 + dz, lk, r, 6, .34 if y < 264 else .50, 1))
            card.append(crown_card((px + v_[0] * s_ * .52, py + v_[1] * s_ * .52, z - .7 - dz * .6), s_ * 2.5, H_ * 1.12 + dz * .6, nm, v_, r.uniform(12, 24)))
            if y < 264:                                      # 离人近的两三排再补两片，近看不露切面
                for u in (-1, 1):
                    f = v_ * .74 + np.array((-v_[1], v_[0])) * u * .72
                    card.append(crown_card((px + f[0] * s_ * .72, py + f[1] * s_ * .72, z - .45 + H_ * r.uniform(.10, .22)), s_ * 1.7, H_ * .80, nm, f + v_ * .4, r.uniform(4, 18)))
                    card.append(crown_card((px + f[0] * s_ * .96, py + f[1] * s_ * .96, z - .9), s_ * 1.6, H_ * .62, nm, f + v_ * .6, r.uniform(0, 10), (.5, .9)))
        y += step * .84
        row += 1
    for x in np.arange(-412, 232, 5.6):                      # 山脊线上的树冠轮廓
        yc = float(crest_y(x)) + r.uniform(-2, 5)
        z = float(hill(x, yc))
        if z > 5:
            sk_ = float(M(x / 34 + 3, yc / 26)) > .26
            q = r.uniform(6.5, 10.0)
            if r.random() < .20 and not sk_:
                card.append(cedar(900 + len(card), q * 1.4, 1, (-x * .5, -(yc - 60)), False).move(x, yc, z - .8))
            else:
                card.append(crown_card((x, yc, z - 1.1), q * 1.12, q, ('sakuraf%d' if sk_ else 'greenf%d') % r.integers(2), (-x * .5, -(yc - 60)), 4))
    return join(front), join(dom), join(card)


def spurs(az, H, R, wid, seed, look, line, step, amp, fr, at, lh, per, flat=None, vv=(.02, .17, .35, .52, .70, .86, .985, .9)):
    """一道林山。az/H/R 是方位角、峰高、峰线半径的控制点；坡上有一条条往下伸的山脊和沟；at 里的行上压一排树梢片。"""
    N_ = Noise(seed)
    n = int(round((az[-1] - az[0]) / step))
    a = np.linspace(az[0], az[-1], n + 1)
    cr = np.interp(a, az, H) * (1 + .20 * N_(a / 8.5, a * 0 + .3) + .10 * N_(a / 3.1, a * 0 + 5.1))
    r0 = np.interp(a, az, R)
    t = np.array((0, .16, .34, .52, .70, .86, 1.0, 1.10))
    rise = np.array((.0, .12, .30, .51, .72, .90, 1.0, .94))
    w = np.array((.25, .7, 1.0, 1.0, .8, .45, .18, 0))
    ph = a / fr + .55 * N_(a / (2.3 * fr), a * 0 + 9.1)
    q = ph[:, None] + .10 * N_(a[:, None] / 6, t[None] * 2.2)
    s = 1 - np.abs(2 * (q - np.floor(q)) - 1)
    k = (np.clip(cr, 8, None) / 100)[:, None]
    Z = cr[:, None] * rise[None] + amp * (s - .42) * w[None] * k
    rr = r0[:, None] - wid * (1 - t[None]) * (1 + .22 * (s - .5))
    A = np.radians(a)[:, None]
    X, Y = rr * np.sin(A), rr * np.cos(A)
    if flat:
        x, y, z, sg = flat
        f = np.exp(-((X - x) ** 2 + (Y - y) ** 2) / (2 * sg * sg))
        Z = Z * (1 - f) + z * f
    Z = np.maximum(Z, -2.0)
    Pg = np.stack([X, Y, Z], -1)
    st = np.stack([np.zeros_like(X), np.broadcast_to(np.array(vv), X.shape)], -1)
    g = [grid(Pg, look, np.broadcast_to(np.array((.94, .95, .96, .98, 1, 1, 1, 1)), X.shape), st=st)]
    du, dv = np.gradient(Pg, axis=0), np.gradient(Pg, axis=1)
    nn = np.cross(du, dv)
    nn /= np.maximum(np.linalg.norm(nn, axis=-1, keepdims=True), 1e-9)
    for m, j in enumerate(at):
        c, nj = Pg[:, j], nn[:, j] * .8 + (0, 0, .42)
        nj = nj / np.linalg.norm(nj, axis=1, keepdims=True)
        u = m * .31
        for i in range(n):
            a_, b_ = c[i], c[i + 1]
            L_ = float(np.linalg.norm(b_ - a_))
            if min(a_[2], b_[2]) > 9:
                e = quads([(a_ + (0, 0, -lh * .30), b_ + (0, 0, -lh * .30), b_ + (0, 0, lh * .70), a_ + (0, 0, lh * .70))], LfS(line, per), 1.0, off=u, N=np.stack([nj[i], nj[i + 1], nj[i + 1], nj[i]])[None])
                g.append(e)
            u += L_ / per
    return join(g)


def mid_ridge():
    """第二层山，两道：前一道绿里带蓝，后一道更淡，从西南绕过北面到东北河谷；电塔立在前一道伸出来的支脉上。"""
    a = spurs((-124, -110, -96, -80, -60, -40, -20, -6, 6, 14, 21), (20, 44, 58, 66, 76, 82, 86, 80, 68, 42, 6), (930, 870, 790, 745, 700, 648, 612, 592, 580, 574, 570),
              196, 405, Mt('mid', 1310), 'line', 1.45, 27, 8.2, (3, 5, 6), 9.6, 190.0, (*TOWER, 64.0, 30.0))
    b = spurs((-132, -114, -94, -72, -50, -28, -8, 6, 16, 27), (36, 88, 122, 142, 158, 172, 164, 140, 96, 30), (1190, 1100, 1030, 985, 945, 905, 872, 858, 852, 850),
              250, 407, Mt('midb', 1850), 'lineb', 1.6, 44, 9.6, (4, 6), 12.5, 290.0, vv=(.55, .29, .04, .22, .50, .77, .985, .84))    # 下半截大多被前一道挡住，贴图折回去用，露出来的上半截花纹不拉长
    base = 66.0
    g2 = [view_tower(2).move(TOWER[0], TOWER[1], base)]
    g2.append(cbox(TOWER[0], TOWER[1], base - 14, 26, 26, 14.2, .5, P('conc_l', 2), (.8, 1)))
    return join([a, b]), join(g2)


def build():
    O = {}
    rp, rf = ropeway()
    fr, dm, cd = forest()
    mr, tw = mid_ridge()
    O['N_near_foot'] = join([foot(), rp, tunnel()])
    O['N_near_shrine'] = shrine_path()
    O['N_near_trees'] = fr
    O['N_near_hill'] = join([terrain(), dm, cd])
    y0 = 322.0
    O['N_mid_landmarks'] = join([tw, rf, pagoda(1).move(-222, y0, float(hill(-222, y0)) + 1.5)])
    O['N_mid_ridge'] = mr
    return O, {}
