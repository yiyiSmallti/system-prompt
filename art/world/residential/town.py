"""住宅区总装：街道、石阶、坡道、中轴、观景平台、社区小设施、坡边栏杆、电线。"""
from places import *
from homes import homes

UW, UN, UE, US = (-1., 0.), (0., 1.), (1., 0.), (0., -1.)


def mix(a, b, t):
    return tuple(p + (q - p) * t for p, q in zip(a, b))


def gutterline(k, pts, z=Z0):
    """路边带盖板的水沟，每隔一段换一块铁箅子。"""
    P = [(x, y, z) for x, y in pts]
    for a, b in zip(P, P[1:]):
        L = dist(a, b)
        n = max(1, round(L / 7.))
        for i in range(n):
            s0, s1 = i / n, (i + 1) / n
            m = s1 - .8 / L
            strip(k, mix(a, b, s0), mix(a, b, m), .425, 'g_cover')
            strip(k, mix(a, b, m), mix(a, b, s1), .425, 'g_grate')


def zhi(k, x, y, d, w=1.8, L=2.7, z=Z0):
    """路面的「止」字。(x, y) 是字底边中点，d 是车行方向；沿行车方向拉长。"""
    G = Fr((x, y, z + .014), (d[1], -d[0], 0.), (d[0], d[1], 0.), UP)
    for x0, y0, x1, y1 in ((-.48, 0, .48, .115), (-.045, .115, .085, 1.), (.085, .52, .42, .635), (-.33, .115, -.2, .64)):
        k.rect(G.p(x0 * w, y0 * L, 0), G.x, G.y, (x1 - x0) * w, (y1 - y0) * L, 'g_white')


def slowbars(k, x, y, d, half, n=4, z=Z0):
    """减速标线：一组横条，越往前越密。"""
    t = 0.
    for i in range(n):
        p = (x + d[0] * t, y + d[1] * t, z)
        strip(k, add(p, (-d[1], d[0], 0), -half), add(p, (-d[1], d[0], 0), half), .3, 'g_white', .012)
        t += 1.05 - .13 * i


# ================================================================ 街道
def streets(k):
    k.mark('街道')
    p = k.paint
    A = 'g_asphalt'
    p.append((A, [(2.4, -2.7), (66., -2.7), (73., -3.8), (73., 3.8), (66., 2.7), (2.4, 2.7)], Z0))
    p.append((A, rc(-3.1, -73., 2.4, 73.), Z0))
    p.append((A, rc(2.4, 46., 71.4, 49.2), Z0))
    p.append((A, [(2.4, -38.8), (41.65, -38.8), (50.05, -45.8), (71.6, -45.8), (71.6, -42.2), (51.85, -42.2), (43.35, -35.2), (2.4, -35.2)], Z0))
    p.append((A, [(43.35, -35.2), (51.85, -42.2), (54.2, -42.2), (54.2, -34.7), (44.6, -34.7), (44.6, -35.2)], Z0))
    p.append(('g_conc', [(41.6, -39.65), (49.8, -46.5), (49.8, -45.8), (41.6, -38.8)], Z0))
    # 小路
    p.append(('g_flag', rc(32.1, -21.2, 34.1, -3.1), Z0))
    p.append(('g_grass', rc(31.6, -20.4, 32.1, -4.), Z0))
    p.append(('g_grass', rc(34.1, -20.4, 34.6, -4.), Z0))
    p.append(('g_flag', rc(33.2, -56.6, 35.2, -39.2), Z0))
    p.append(('g_brick', rc(38.1, 3.1, 40.3, 45.9), Z0))
    # 边沟
    for s in (1, -1):
        gutterline(k, [(3., 2.91 * s), (66., 2.91 * s)])
    for a, b in ((3.2, 45.8), (49.4, 72.9), (-34.9, -3.2), (-72.9, -39.2)):
        gutterline(k, [(2.61, a), (2.61, b)])
    for a, b in ((2.5, 66.), (-67.3, -2.5), (70.9, 72.9), (-72.9, -70.9)):
        gutterline(k, [(-3.33, a), (-3.33, b)])
    gutterline(k, [(2.9, -39.02), (41.5, -39.02)])
    gutterline(k, [(41.75, -39.13), (49.9, -45.95)])
    gutterline(k, [(50.15, -46.02), (71.6, -46.02)])
    gutterline(k, [(3., 45.78), (71.4, 45.78)])
    # 白边线、通学路的绿带
    W = 'g_white'
    for y, L in ((2.12, ((4.4, 37.7), (40.7, 52.4), (57.6, 65.6))), (-2.12, ((4.4, 31.6), (34.6, 65.6)))):
        for a, b in L:
            strip(k, (a, y, Z0), (b, y, Z0), .12, W, .012)
    for a, b in ((4.4, 31.6), (34.6, 65.6)):
        strip(k, (a, -2.42, Z0), (b, -2.42, Z0), .46, 'tgreen', .008)
    for x, L in ((-2.62, ((-66.6, -3.), (3., 65.4))), (1.92, ((-71.6, -40.2), (-33.8, -4.2), (4.2, 44.6), (50.6, 71.6)))):
        for a, b in L:
            strip(k, (x, a, Z0), (x, b, Z0), .12, W, .012)
    # 「止」和停止线
    strip(k, (5.2, .1, Z0), (5.2, 2.04, Z0), .42, W, .012)
    zhi(k, 8.7, 1.08, UW, 1.7, 2.7)
    strip(k, (4.5, -38.6, Z0), (4.5, -35.4, Z0), .42, W, .012)
    zhi(k, 8., -37., UW)
    strip(k, (4.5, 46.2, Z0), (4.5, 49., Z0), .42, W, .012)
    zhi(k, 8., 47.6, UW)
    # 减速标线
    slowbars(k, 47., 0, UE, 2.0)
    slowbars(k, 63.2, 0, UW, 2.0)
    slowbars(k, 22., 0, UW, 2.0, 3)
    slowbars(k, -.35, 14.6, US, 2.15)
    slowbars(k, -.35, -14.6, UN, 2.15)
    slowbars(k, -.35, -58., UN, 2.15, 3)
    slowbars(k, 34.6, -37., UE, 1.55, 3)
    slowbars(k, 60.6, -44., UW, 1.55, 3)
    # 公园门口的斑马线
    for i in range(6):
        y = -2.25 + i * .9
        strip(k, (53.4, y, Z0), (56.6, y, Z0), .45, W, .013)
    for y in (3.5, -3.5):
        strip(k, (53.4, y, Z0), (56.6, y, Z0), .3, 'g_tactile', .012)
    for x, y in ((18., .7), (39.6, -.9), (59.2, .5), (-.6, -17.6), (.5, 29.4), (-1.3, 57.6), (20.2, -37.3), (57.6, -44.4), (30.4, 47.5), (-.4, -48.6)):
        k.decal(F0, x, y, .7, .7, 'manhole', Z0 + .011, 40 * h01(x))
    for x, y in ((12.4, 1.4), (30.2, -1.5), (44.4, 1.2), (1.2, 20.6), (-2.1, -30.4), (14.6, 48.4), (30., -36.2), (.8, -62.4), (66.4, -43.1)):
        k.decal(F0, x, y, .3, .3, 'valve', Z0 + .011)
    for x, y in ((9.8, 3.35), (31., .6), (58.8, 1.6), (36.4, -1.2), (-2.4, 7.4), (1.4, 38.6), (39.2, 9.2), (-1.8, -9.2), (.6, 66.2), (43.8, 46.6)):
        k.decal(F0, x, y, 2., 2., 'l_petals', Z0 + .016, 90 * h01(x, y))
    # 两头的车挡
    for y in (46.4, 47.65, 48.9):
        k.prop('bollard', (72.1, y, Z0), (1, 0))
    for y in (-45.3, -44., -42.7):
        k.prop('bollard', (72.3, y, Z0), (1, 0))
    # 路灯
    for x in (11.4, 30.1, 49., 65.2):
        k.prop('lamp_street', (x, 3.4, Z0), (0, -1))
    for y in (13., 34., 58., -13.4, -29., -46.2, -61.6):
        k.prop('lamp_street', (3.2, y, Z0), (-1, 0))
    for x in (26.4, 43.4, 59.):
        k.prop('lamp_street', (x, 49.62, Z0), (0, -1))
    for x, y in ((13.6, -39.36), (25.4, -39.3), (53.4, -46.3)):
        k.prop('lamp_street', (x, y, Z0), (0, 1))
    for x, y in ((34.36, -5.2), (31.84, -19.6), (39.9, 16.4), (38.34, 31.8), (34.7, -44.3)):
        k.prop('lamp_retro', (x, y, Z0), (0, -1))
    # 小路两边的草和盆花
    P = [(31.85 + .1 * (i % 2), -5.4 - i * 1.15, Z0) for i in range(12)] + [(34.38 - .08 * (i % 2), -6.6 - i * 1.2, Z0) for i in range(11)]
    k.tufts(P, 'l_tuft', .42, 11)
    k.tufts([(31.86, -8., Z0), (34.36, -10.8, Z0), (31.84, -14.4, Z0), (34.36, -16.8, Z0)], 'l_fwhite', .4, 12)
    for i, (x, y) in enumerate(((34.38, -4.5), (31.82, -4.7), (31.8, -11.6), (34.4, -13.8))):
        k.pot((x, y, Z0), .13, .22, ('terra', 'white', 'skyl')[i % 3], 'l_f' + ('pink', 'yellow', 'lilac', 'red')[i], .44)
    # 路牌
    polesign(k, 3.28, 6.6, Z0, 'S', 'pr_kids', 2.5)
    polesign(k, 3.28, -33.6, Z0, 'N', 'pr_kids', 2.5)
    polesign(k, 41.6, 3.42, Z0, 'E', 'pr_kids', 2.5)


# ================================================================ 石阶和坡道
def flank(k, S, d=0., cap=True, tex='s_rubble', ends=(0, 1)):
    """踏步外侧的矮护墙。S 是墙外皮线上一串 (x, y, 底, 顶)，从外面看从左到右；墙厚 .24 往里。"""
    n = len(S) - 1
    for i in range(n):
        a, b = S[i], S[i + 1]
        W, L = F0.wall(a[0], a[1], b[0], b[1], 0)
        us = cuts(L, 0, 4.)
        lo = min(a[2], b[2])
        for u0, u1 in zip(us, us[1:]):
            q = [(u, a[2] + (b[2] - a[2]) * u / L, a[3] + (b[3] - a[3]) * u / L) for u in (u0, u1)]
            k.poly(W, dedupe([(q[0][0], q[0][1]), (q[1][0], q[1][1]), (q[1][0], q[1][2]), (q[0][0], q[0][2])]), tex, a[0] + a[1] + 200., -lo + 0., z=.008)
            k.quad(W.p(u1, q[1][2] - .55, -.24), W.p(u0, q[0][2] - .55, -.24), W.p(u0, q[0][2], -.24), W.p(u1, q[1][2], -.24), 'conc')
        for e, on in ((0, ends[0]), (1, ends[1])):
            if on and i == (n - 1 if e else 0):
                s = b if e else a
                u = L if e else 0.
                q = [W.p(u, s[2], 0), W.p(u, s[2], -.24), W.p(u, s[3], -.24), W.p(u, s[3], 0)]
                k.quad(*(q if e else q[::-1]), 'conc')
        k.quad(*(W.p(u, v, 0) for u, v in ((0, a[2]), (L, b[2]), (L, b[3]), (0, a[3]))), 'conc', sink=k.far)
    if cap:
        capline(k, [(s[0], s[1], s[3]) for s in S], False, .36, .06, .08, .05)
    for a, b in zip(S, S[1:]):
        W, L = F0.wall(a[0], a[1], b[0], b[1], 0)
        k.cquad(W.p(0, a[2] - .1, 0), W.p(L, b[2] - .1, 0), W.p(L, b[3] + .95, 0), W.p(0, a[3] + .95, 0))
        k.cquad(W.p(L, b[3] - .6, -.24), W.p(0, a[3] - .6, -.24), W.p(0, a[3] + .95, -.24), W.p(L, b[3] + .95, -.24))


def railon(k, S, h=.9, tex='white', style='pipe', off=.12, up=.08, **kw):
    """护墙顶上再加一道栏杆。"""
    P = []
    for i, s in enumerate(S):
        a, b = (S[i], S[i + 1]) if i < len(S) - 1 else (S[i - 1], S[i])
        W, _ = F0.wall(a[0], a[1], b[0], b[1], 0)
        q = add((s[0], s[1], s[3] + up), W.z, -off)
        P.append(q)
    k.rail(P, h, tex, style, **kw)


def stairs(k):
    k.mark('石阶坡道')
    for o, w, n in (((-4., 2.2, Z0), 4.4, 16), ((-26., 2.2, Z1), 4.4, 17), ((-33.6, 2.2, Z2), 4.4, 17), ((-4., -67.6, Z0), 3., 16), ((-26., 69.4, Z1), 3., 17)):
        G = steps(k, o, UW, w, n)
        far = n == 17 and w > 4
        handrail(k, G, .2 if not (far and o[0] == -33.6) else .42, n, 'white')
        handrail(k, G, w - (.2 if not (far and o[0] == -26.) else .42), n, 'white')
        if w > 4:
            for x, z in ((o[0] + .3, o[2]), (o[0] - TREAD * n - .3, o[2] + RISE * n)):
                strip(k, (x, -1.9, z), (x, 1.9, z), .3, 'g_tactile', .012)
    zz = Z0
    for y, n in ((5., 17), (11.1, 17), (17.2, 16)):
        G = steps(k, (-68., y, zz), UN, 3.5, n)
        handrail(k, G, .18, n, 'white')
        zz += RISE * n
    # 凹口、小广场、西侧三处踏步高出邻地，补护墙
    nose = lambda z0, n: z0 + RISE * n
    S = [(-29.4, -2.2, Z1, nose(Z1, 12.3) + .15), (-26., -2.2, Z1, nose(Z1, 1) + .15)]
    flank(k, S)
    railon(k, S, .82)
    S = [(-33.6, 2.2, Z2, nose(Z2, 1) + .15), (-38.4, 2.2, Z2, Z3 + .15), (-38.7, 2.2, Z2, Z3 + .15)]
    flank(k, S, ends=(1, 0))
    railon(k, S, .82)
    za, zb = Z0 + 2.72, Z0 + 5.44
    S = [(-71.5, 22., Z0, Z3 + .15), (-71.5, 21.7, Z0, Z3 + .15), (-71.5, 17.2, Z0, zb + .31), (-71.5, 16.9, Z0, zb + .15), (-71.5, 15.9, Z0, zb + .15), (-71.5, 11.1, Z0, za + .31), (-71.5, 10.8, Z0, za + .15), (-71.5, 9.8, Z0, za + .15), (-71.5, 5., Z0, Z0 + .31)]
    flank(k, S, tex='s_diag', ends=(0, 1))
    railon(k, S, .82)
    # 坡道：靠墙一侧的扶手、防滑横线
    def zr(id, y):
        return ground(*({'ra': (-27., y), 'rb': (-32., y)}[id]))
    k.rail([(-29.2, y, zr('ra', y)) for y in (-4.7, -21.1)], .85, 'white', 'pipe', post=2.4, far=False)
    k.rail([(-33.4, y, zr('rb', y)) for y in (-21.1, -4.7)], .85, 'white', 'pipe', post=2.4, far=False)
    for i in range(18):
        y = -5.2 - i * .9
        strip(k, (-29., y, zr('ra', y)), (-26.4, y, zr('ra', y)), .05, 'mgray', .006)
        strip(k, (-33.2, y, zr('rb', y)), (-31., y, zr('rb', y)), .05, 'mgray', .006)
    for i in range(18):
        x = -4.6 - i * .95
        strip(k, (x, 66.7, ground(x, 68.)), (x, 70.2, ground(x, 68.)), .05, 'mgray', .006)
    for x, y, z in ((-27.7, -4.1, Z1), (-32.1, -4.3, Z3)):
        strip(k, (x - 1.3, y, z), (x + 1.3, y, z), .3, 'g_tactile', .012)
    # 两跑坡道之间的花台
    k.tufts([(-30.2 + .4 * (i % 2), -5.6 - i * .92, Z2 + .02) for i in range(17)], 'l_bush', .8, 21)
    for i in range(5):
        k.prop('flowers_a' if i % 2 else 'flowers_b', (-30., -6.6 - i * 3.1, Z2 + .02), (1, 0))


# ================================================================ 中轴
def bedbox(k, x0, y0, x1, y1, z, h=.32, tex='s_rubble', cap='conc', col=True):
    """砌边的花坛。"""
    k.box(F0, x0, y0, z - .05, x1, y1, z + h, tex, skip='zZ')
    k.box(F0, x0 - .04, y0 - .04, z + h, x1 + .04, y1 + .04, z + h + .06, cap, .015, skip='zZ')
    for a, b, c, d in ((x0 - .025, y0 - .025, x1 + .025, y0 + .16), (x0 - .025, y1 - .16, x1 + .025, y1 + .025), (x0 - .025, y0 + .16, x0 + .16, y1 - .16), (x1 - .16, y0 + .16, x1 + .025, y1 - .16)):
        k.rect((a, b, z + h + .06), (1, 0, 0), (0, 1, 0), c - a, d - b, cap)
    k.rect((x0 + .1, y0 + .1, z + h + .046), (1, 0, 0), (0, 1, 0), x1 - x0 - .2, y1 - y0 - .2, 'g_soil', x0 % 4, y0 % 4)
    if col:
        k.cbox(F0, x0 - .04, y0 - .04, z - .1, x1 + .04, y1 + .04, z + max(h, .5) + .1)


def trees(k, L):
    for id, x, y, *s in L:
        k.prop(id, (x, y, ground(x, y)), (h01(x) - .5, h01(y) - .5), s[0] if s else 1.)


def bench(k, x, y, d, z=None, id='bench_wood'):
    k.prop(id, (x, y, ground(x, y) if z is None else z), d)


def axis(k):
    k.mark('中轴')
    p = k.paint
    # 一层：石板路和两侧花坛
    p.append(('g_flag', rc(-21.5, -2.2, -8.8, 2.2), Z1))
    p.append(('g_asphalt_b', rc(-25.5, -70.6, -21.5, 71.), Z1))
    p.append(('g_flag', rc(-21.5, -70.6, -8.8, -67.6), Z1))
    p.append(('g_step', rc(-29.4, -4.6, -25.5, -2.2), Z1))
    p.append(('g_step', rc(-26., -2.2, -25.5, 2.2), Z1))
    for s in (1, -1):
        a, b = (2.42, 4.5) if s > 0 else (-4.36, -2.42)
        bedbox(k, -21.1, a, -9.2, b, Z1, .3)
        z = Z1 + .345
        y = (a + b) / 2
        for i, x in enumerate((-19.4, -15.1, -10.9)):
            k.prop('sakura_young', (x + .3 * s, y + .1 * s, z), (1, 0), .92 + .1 * (i % 2))
        for i in range(9):
            x = -20.5 + i * 1.32
            if min(abs(x - q) for q in (-19.4 + .3 * s, -15.1 + .3 * s, -10.9 + .3 * s)) > .5:
                k.prop(('flowers_a', 'flowers_b', 'bush_round')[i % 3], (x, y - .35 * s, z), (0, -1), .9)
        k.tufts([(-20.8 + i * .82, y + (.55 if i % 2 else -.6) * s, z) for i in range(14)], 'l_fwhite' if s > 0 else 'l_fyellow', .42, 31 + s)
    for x, y in ((-8.95, 2.62), (-8.95, -2.62), (-21.32, 2.6), (-21.32, -2.6)):
        k.prop('lamp_retro', (x, y, Z1), (0, -1))
    trees(k, [('bush_round', -7.6, 3.4), ('bush_round', -5.6, 3.6, .85), ('flowers_a', -6.6, 3.1), ('bush_round', -7.4, -3.4, .9), ('flowers_b', -5.8, -3.4), ('flowers_a', -8., -3.8)])
    # 一层巷子：水沟、边线、院墙根的草
    gutterline(k, [(-25.2, -70.2), (-25.2, -21.6)], Z1)
    gutterline(k, [(-25.2, 2.6), (-25.2, 66.2)], Z1)
    for a, b in ((-66., -5.), (5., 65.)):
        strip(k, (-22., a, Z1), (-22., b, Z1), .1, 'g_white', .012)
    zhi(k, -23.4, 10.2, US, 1.6, 2.4, Z1)
    strip(k, (-24.8, 6.9, Z1), (-22.2, 6.9, Z1), .36, 'g_white', .012)
    slowbars(k, -23.5, 36., US, 1.3, 3, Z1)
    slowbars(k, -23.5, -38., UN, 1.3, 3, Z1)
    for x, y in ((-23.8, 21.), (-23.2, -13.), (-23.7, -52.)):
        k.decal(F0, x, y, .7, .7, 'manhole', Z1 + .011, 30 * h01(y))
    for y in (13.4, 27.2, 40.6, 57., -12., -30.6, -47., -61.4):
        k.prop('lamp_retro', (-21.74, y, Z1), (-1, 0))
    # 二层：休息平台、小广场、手压水泵
    p.append(('g_flag', [(-33.6, -2.2), (-31.1, -2.2), (-31.1, 2.2), (-26.5, 2.2), (-26.5, 6.7), (-38.7, 6.7), (-38.7, 2.2), (-33.6, 2.2)], Z2))
    p.append(('g_brick', [(-30.2, 6.7), (-26.9, 6.7), (-26.9, 65.9), (-34.4, 65.9), (-34.4, 62.4), (-30.2, 62.4)], Z2))
    p.append(('g_flag', rc(-34.4, 65.9, -31.1, 69.8), Z2))
    pump(k, -36.9, 5.5)
    k.rail([(-30.55, -21.1, Z2), (-29.45, -21.1, Z2)], .98, 'white', 'pipe', post=2.2)      # 两段坡道中间的灌木带不让进
    k.cbox(F0, -30.6, -21.2, Z2 - .6, -29.4, -4.6, Z2 + 1.15)
    bench(k, -33.9, 6.1, (0, -1))
    bench(k, -31.9, 6.1, (0, -1))
    trees(k, [('sakura_young', -38., 6., 1.05), ('bush_round', -38., 4.6, .8)])
    k.prop('lamp_retro', (-30.7, 6.3, Z2), (0, -1))
    k.prop('lamp_retro', (-33.2, 2.5, Z2), (0, -1))
    k.prop('planter', (-28.8, 2.72, Z2), (0, 1))
    for i in range(12):                                      # 二层巷子靠栏杆一侧
        y = 9.4 + i * 4.45
        if y > 61:
            break
        k.prop(('bush_round', 'flowers_a', 'bush_round', 'flowers_b')[i % 4], (-26.62, y, Z2), (1, 0), .7 if i % 2 == 0 else .75)
    for y in (12.8, 30.6, 47.4, 60.2):
        k.prop('lamp_retro', (-26.62, y, Z2), (-1, 0))
    for y in (18.6, 43.):
        bench(k, -27.4, y, (1, 0))
    k.tufts([(-26.6, 8. + i * 2.05, Z2) for i in range(27)], 'l_tuft', .4, 41)
    # 二层北头的竹林
    r = random.Random(12)
    for i in range(20):
        x, y = r.uniform(-46.6, -32.), r.uniform(52.6, 61.4)
        k.prop('bamboo', (x, y, Z2), (r.random() - .5, r.random() - .5), r.uniform(.85, 1.15))
    for i in range(8):
        k.prop('bush_round', (-46.4 + i * 2., 61.9, Z2), (0, 1), .8 + .3 * h01('bb', i))
    trees(k, [('tree_green_b', -42., 67.), ('tree_green_a', -36.8, 68.4), ('bush_round', -38.6, 64.4), ('sakura_c', -46.2, 66.4)])
    # 二层南巷和花田
    p.append(('g_flag', [(-31.8, -24.4), (-28.2, -24.4), (-28.2, -54.6), (-26.9, -56.), (-26.9, -60.4), (-33., -60.4), (-33., -56.), (-31.8, -54.6)], Z2))
    C = ('l_fyellow', 'l_fpink', 'l_fwhite', 'l_flilac', 'l_fred', 'l_fblue')
    for j in range(10):
        y = -42.1 - j * 1.55
        p.append(('g_soil', rc(-47., y - .5, -34.6, y + .5), Z2))
        for i in range(15):
            q = h01('field', i, j)
            G = Fr((-46.7 + i * .85 + q * .2, y + (q - .5) * .3, Z2)).at(0, 0, 0, 180 * q)
            for t in (0, 90):
                k.card(G.at(0, 0, 0, t), .66, .52, C[(j // 2) % 6], g=(0, 0, .35, .35))
    trees(k, [('sakura_a', -44.6, -61.4), ('tree_green_a', -38.6, -63.2), ('sakura_b', -31.4, -65.4), ('tree_green_b', -45.8, -68.4), ('ginkgo', -36.4, -68.6), ('bush_round', -34.4, -61.4), ('bush_round', -28., -62.4), ('tree_green_a', -28.4, -68.6),
              ('bush_round', -33.2, -42.), ('flowers_a', -27., -28.6), ('flowers_b', -27., -36.), ('flowers_a', -27., -47.6), ('sakura_young', -33., -51.4)])
    bench(k, -27.9, -57.4, (1, 0))
    bench(k, -27.9, -59.4, (1, 0))
    for y in (-29.4, -45.4):
        k.prop('lamp_retro', (-26.7, y, Z2), (-1, 0))
        k.prop('planter', (-26.75, y - 3.4, Z2), (1, 0), 1.)
    # 三层：巷子、广场、日晷
    p.append(('g_flag', circle(-43.5, 0., 1.95, 24), Z3))       # 日晷外面一圈红砖，两条砖带通到大台阶和观测所
    p.append(('g_brick', circle(-43.5, 0., 2.75, 24), Z3))
    for y in (-2.2, 1.75):
        p.append(('g_brick', rc(-52.2, y, -39.1, y + .45), Z3))
    p.append(('g_brick', rc(-51.7, 6.5, -48.9, 71.), Z3))
    p.append(('g_flag', rc(-71.5, 22.1, -51.7, 25.5), Z3))
    p.append(('g_brick', rc(-51.7, -43., -48.9, -24.4), Z3))
    p.append(('g_grass', rc(-38.4, -12.5, -33.9, -5.2), Z3))
    p.append(('g_grass', rc(-48.9, -24.4, -45., -7.4), Z3))
    p.append(('g_brick', rc(-51.7, -24.4, -48.9, -6.), Z3))
    p.append(('g_grass', rc(-41.9, -13., -38.4, -11.6), Z3))
    sundial(k, -43.5, 0.)
    trees(k, [('sakura_b', -36., -9.2, 1.06), ('sakura_a', -48.3, -19.6), ('sakura_c', -47.9, -8.3, .9), ('tree_green_a', -47.2, -13.2, .9), ('bush_round', -45.6, -14.6), ('bush_round', -45.6, -15.7, .85), ('flowers_a', -45.7, -11.9), ('flowers_b', -34.6, -6.4), ('flowers_a', -38., -6.2), ('bush_round', -34.6, -11.8), ('bush_round', -46.2, -23.4), ('bush_round', -48.3, -20.9, .85), ('bush_round', -41., -12.4, .8), ('flowers_b', -39.8, -12.4, .9)])
    for x, y, d in ((-40.4, 5.7, (0, -1)), (-46.8, 5.7, (0, -1)), (-46.6, -5.6, (0, 1)), (-40.6, -5.9, (0, 1))):
        bench(k, x, y, d)
    for x, y in ((-39.2, 6.1), (-51.2, 6.1), (-47.6, -6.2), (-39.2, -5.2)):
        k.prop('lamp_retro', (x, y, Z3), (0, -1))
    for x, y in ((-43.6, 6.05),):
        k.prop('planter', (x, y, Z3), (0, -1 if y > 0 else 1))
    for y in (15.6, 33., 46.6, 62.):
        k.prop('lamp_retro', (-48.56, y, Z3), (-1, 0))
    for i in range(14):
        y = 10. + i * 4.3
        k.prop(('bush_round', 'flowers_b', 'bush_round', 'flowers_a')[i % 4], (-48.5, y, Z3), (1, 0), .72)
    k.tufts([(-48.5, 8. + i * 2.2, Z3) for i in range(28)], 'l_tuft', .4, 42)
    bench(k, -49.3, 20.2, (1, 0))
    bench(k, -49.3, 52.4, (1, 0))
    trees(k, [('tree_green_b', -57., 11.4), ('tree_green_a', -62.4, 12.6), ('pine', -66., 10.8), ('sakura_b', -56.2, 18.4), ('tree_green_b', -62.6, 19.), ('sakura_young', -53.8, 13.4), ('bush_round', -54., 20.4), ('bush_round', -59.4, 20.8), ('bush_round', -65.6, 20.6), ('bush_round', -66.4, 15.8), ('flowers_a', -55.6, 21.2), ('bush_round', -53.4, 10.2),
              ('tree_green_a', -56.2, -13.), ('sakura_a', -62.4, -14.4), ('tree_green_b', -67.4, -18.6), ('pine', -69.2, -11.2), ('tree_green_a', -58.4, -20.4), ('bush_round', -54.2, -17.6), ('bush_round', -60.6, -22.6), ('bush_round', -65., -23.4), ('ginkgo', -69., -24.),
              ('sakura_c', -56., -46.4), ('tree_green_b', -62.2, -45.6), ('tree_green_a', -68.4, -48.4), ('tree_green_a', -52.4, -52.6), ('pine', -59.4, -54.), ('tree_green_b', -66.4, -57.4), ('ginkgo', -53.4, -61.), ('tree_green_b', -59.6, -64.), ('sakura_b', -67.6, -66.), ('tree_green_a', -52.2, -68.), ('bush_round', -57.2, -50.2), ('bush_round', -64., -51.2), ('bush_round', -55.8, -57.4), ('bush_round', -62.8, -60.), ('bush_round', -49.6, -47.2), ('bush_round', -56., -68.8)])
    bench(k, -50.3, -44.6, (0, 1))
    # 三层北头的小树林
    trees(k, [('tree_green_a', -55.4, 58.6), ('pine', -62.2, 57.6), ('tree_green_b', -68.4, 59.4), ('sakura_b', -54.6, 65.4), ('tree_green_b', -61.6, 64.2), ('tree_green_a', -68.6, 66.6), ('pine', -57.8, 69.6), ('tree_green_a', -64.2, 70.2), ('bush_round', -58.6, 56.9), ('bush_round', -65.4, 56.8), ('bush_round', -52.8, 61.6), ('bush_round', -58.4, 62.2), ('bush_round', -65.2, 62.4), ('bush_round', -52.9, 69.2), ('flowers_b', -53.2, 57.4), ('flowers_a', -56.6, 66.8)])
    bench(k, -53.1, 63.4, (1, 0))
    k.gwall(F0.at(0, 0, Z3), -52.2, -45.2, -48.4, -45.2, 'wood', 1.15)
    k.gwall(F0.at(0, 0, Z3), -52.3, -41.1, -52.3, -45.2, 'wood', 1.15)
    polesign(k, -52.3, 21.6, Z3, 'E', 'pr_trail', 2.35)


def pump(k, x, y):
    """手压水泵和石槽。"""
    G = F0.at(x, y, Z2)
    k.box(G, -.62, -.42, -.05, .62, .3, .46, 's_rubble', skip='zZ')
    for a, b, c, d in ((-.66, -.46, .66, -.3), (-.66, .18, .66, .34), (-.66, -.3, -.5, .18), (.5, -.3, .66, .18)):
        k.box(G, a, b, .44, c, d, .52, 'conc', .012, skip='z')
    k.quad(G.p(-.5, -.3, .4), G.p(.5, -.3, .4), G.p(.5, .18, .4), G.p(-.5, .18, .4), 'skyl')
    P = G.at(0, .62, 0)
    k.box(P, -.2, -.2, -.05, .2, .2, .3, 'conc', .02, skip='z')
    k.lathe(P, [(.1, .3), (.085, .36), (.075, .95), (.12, .98), (.12, 1.22), (.09, 1.27), (.03, 1.3), (.03, 1.5), (0, 1.5)], 12, 'dgreen')
    k.tube([P.p(0, 0, 1.08), P.p(0, -.28, 1.08), P.p(0, -.36, 1.04), P.p(0, -.38, .94)], [.05, .045, .045, .05], 8, 'dgreen')
    k.tube([P.p(0, 0, 1.46), P.p(.16, .1, 1.5), P.p(.5, .3, 1.28), P.p(.62, .37, 1.06)], [.018, .022, .02, .026], 6, 'dgreen')
    k.bucket(G.p(.24, -.06, .4), .13, .2, 'alu')
    k.cbox(G, -.66, -.46, -.1, .66, .85, 1.3)
    k.tufts([G.p(-.8, .1, 0), G.p(.85, .4, 0)], 'l_tuft', .4, 5)


def sundial(k, x, y):
    """广场中间的日晷花坛。"""
    G = F0.at(x, y, Z3)
    k.lathe(G, [(1.3, -.05), (1.3, .34), (1.35, .35), (1.35, .43), (1.12, .43), (1.12, .33), (0, .35)], 24, 'conc', False, texs=['concd', 'conc', 'conc', 'conc', 'conc', 'soil'])
    k.lathe(G, [(.36, .33), (.32, .44), (.2, .54), (.17, .98), (.2, 1.02), (.32, 1.1), (.34, 1.17), (0, 1.17)], 14, 'offwhite')
    D = G.at(0, 0, 1.17).pitch(8)
    k.lathe(D, [(.3, 0), (.3, .025), (.27, .03), (0, .03)], 20, 'brass')
    for i in range(12):
        q = D.at(0, 0, .031, 30 * i)
        k.quad(q.p(.2, -.008, 0), q.p(.25, -.008, 0), q.p(.25, .008, 0), q.p(.2, .008, 0), 'dark')
    for s in (1, -1):
        Q = Fr(D.p(.006 * s, 0, .03), D.d(0, s, 0), D.z, D.d(s, 0, 0))
        k.flat(Q, [(-.14 * s, 0), (.2 * s, 0), (.2 * s, .2)], 'brass')
    C = ('pink', 'white', 'yellow', 'pink', 'lilac', 'white')
    for i in range(14):
        a = TAU * i / 14
        k.bouquet(G.p(.74 * math.cos(a), .74 * math.sin(a), .33), C[i % 6], 2, .5, .42, 40 * i)
    k.cprism(G, circle(0, 0, 1.36, 10), -.1, 1.)


# ================================================================ 观景平台
LZ = Z3 + 18 * RISE                                        # 台面高 11 米，眼睛能越过一、二层台地的屋顶
LX0, LX1, LY0, LY1 = -42.5, -35., -23., -13.               # 主台面
LW, LS = -44.9, -16.7                                      # 西侧接楼梯的一条


def lookout(k):
    k.mark('观景平台')
    z = LZ
    H = z - Z3
    P = [(LW, LY0), (LX1, LY0), (LX1, LY1), (LX0, LY1), (LX0, LS), (LW, LS)]
    k.solid.append(inset(P, .36))                             # 木板墙退进去一截，地面铺到板脚
    for r in (rc(LX0, LY0, LX1, LY1), rc(LW, LY0, LX0, LS)):
        (x0, y0), (x1, y1) = r[0], r[2]
        k.rect((x0, y0, z), (1, 0, 0), (0, 1, 0), x1 - x0, y1 - y0, 'g_deck', x0 % 4, y0 % 4)
        k.rect((x0, y1, z - .12), (1, 0, 0), (0, -1, 0), x1 - x0, y1 - y0, 'fg_deck', a=.7)
        k.rect((x0, y0, z), (1, 0, 0), (0, 1, 0), x1 - x0, y1 - y0, 'fg_deck', sink=k.far)
        k.cbox(F0, x0, y0, Z3 - .1, x1, y1, z)
    for a, b in loop(P):                                      # 台边梁、立柱、斜撑，里面退进去一层木板
        W, L = F0.wall(*a, *b, Z3)
        k.box(W, -.05, H - .24, -.02, L + .05, H + .02, .06, 'wm', .014)
        n = max(1, round(L / 2.5))
        for i in range(n + 1):
            u = L * i / n
            k.box(W, u - .08, -.05, -.12, u + .08, H - .2, .035, 'wm', skip='yY')
            k.box(W, u - .16, -.05, -.18, u + .16, .14, .1, 'conc', .02, skip='z')
        for i in range(n):
            u0, u1 = L * i / n + .08, L * (i + 1) / n - .08
            for v0, v1, d in ((.2, H - .3, -.03), (H - .3, .2, -.075)):
                k.beam(W.p(u0, v0, d), W.p(u1, v1, d), .035, .11, 'wl', skip='xX')
        k.quad(W.p(0, 0, 0), W.p(L, 0, 0), W.p(L, H, 0), W.p(0, H, 0), 'wm', sink=k.far)
    for a, b in loop(inset(P, .34)):                          # 退进去的木板墙
        W, L = F0.wall(*a, *b, Z3)
        k.poly(W, [(0, 0), (L, 0), (L, H - .1), (0, H - .1)], 'w_wood_d', a[0] + a[1] + 80., 0., a=.8)
    # 楼梯：从广场这边往南上，十八级
    n = 17
    y0 = LS + n * TREAD
    xe = LX0 - .1
    steps(k, (LW, y0, Z3), (0., -1.), xe - LW, n, 'g_deck', 'wm')
    L = y0 - LS
    for W in (F0.wall(LW, y0, LW, LS, Z3)[0], F0.wall(xe, LS, xe, y0, Z3)[0]):
        q = [(0, 0), (L, 0), (L, H - .06), (0, .12)] if W.x[1] < 0 else [(0, 0), (L, 0), (L, .12), (0, H - .06)]
        k.poly(W, q, 'w_wood_d', 0., 0., a=.9)
        k.flat(W, q, 'conc', sink=k.col)
        k.flat(W, q, 'wm', sink=k.far)
    for x in (LW - .02, xe + .02):
        k.beam((x, y0 + .12, Z3 + .07), (x, LS, z - .12), .07, .27, 'wm', .012)
    k.rail([(LW + .04, y0 - .04, Z3 + RISE), (LW + .04, LS - .02, z)], 1., 'white', 'bars', .14, 2.2, .1, far=False, col=1.15)
    yb = LY1 + .05
    k.rail([(xe - .02, y0 - .04, Z3 + RISE), (xe - .02, yb, Z3 + RISE + (y0 - yb) * RISE / TREAD)], 1., 'white', 'bars', .14, 2.2, .1, far=False, col=1.15)
    e = .07
    k.rail([(LX0 + e, LS - .02, z), (LX0 + e, LY1 - e, z), (LX1 - e, LY1 - e, z), (LX1 - e, LY0 + e, z), (LW + e, LY0 + e, z), (LW + e, LS - .02, z)], 1.08, 'white', 'bars', .14, 1.95, .08, col=1.2)
    # 望远镜
    G = F0.at(-35.75, -15.2, z)
    k.lathe(G, [(.2, 0), (.2, .03), (.06, .06), (.05, 1.05), (.08, 1.1), (0, 1.1)], 12, 'teal')
    D = Fr(G.p(0, 0, 1.24), (0, 1, 0), (0, 0, 1), (1, 0, 0)).pitch(-6)
    k.box(D, -.13, -.1, -.22, .13, .1, .2, 'teal', .03)
    for s in (-.065, .065):
        k.lathe(D.at(s, 0, .2), [(.05, 0), (.062, .16), (.062, .2), (.045, .2), (.045, .1), (0, .1)], 10, 'dgray')
        k.lathe(Fr(D.p(s, 0, -.22), D.x, D.d(0, -1, 0), D.d(0, 0, -1)), [(.035, 0), (.04, .06), (0, .05)], 8, 'dark')
    k.cbox(G, -.2, -.2, -.1, .2, .2, 1.35)
    # 全景图：斜面说明板
    G = yaw_fr(-35.42, -18.6, z, 'W')                         # x 右（朝东看时的右手是南）、y 往东
    for s in (-.6, .6):
        k.box(G, s - .035, -.1, 0, s + .035, -.03, .92, 'wm', .008, skip='z')
    c, s = math.cos(math.radians(38)), math.sin(math.radians(38))
    B = Fr(G.p(0, -.32, .8), G.x, G.d(0, c, s), G.d(0, -s, c))
    k.box(B, -.82, -.03, -.05, .82, .55, 0., 'wm', .012)
    k.quad(B.p(-.75, .01, .004), B.p(.75, .01, .004), B.p(.75, .51, .004), B.p(-.75, .51, .004), 'pr_pano')
    k.cbox(G, -.8, -.35, -.1, .8, 0., 1.2)
    # 楼梯口的名牌
    G = F0.at(-46.9, y0 + .1, Z3)
    for x in (.05, 1.55):
        k.box(G, x - .055, -.05, -.05, x + .055, .05, 1.65, 'wm', .012, skip='z')
    W = Fr(G.p(1.55, .055, 0), (-1, 0, 0), (0, 0, 1), (0, 1, 0))
    sign(k, W, 0, .8, 'pr_view', .035, 'wd', back=True)
    k.box(G, -.06, -.12, 1.62, 1.66, .14, 1.7, 'wd', .012)
    k.cbox(G, 0, -.07, 0, 1.6, .07, 1.7)
    for x, y, d in ((-37., -20.9, (1, 0)), (-37., -16.6, (1, 0)), (-39.4, -13.75, (0, -1)), (-40.4, -22.3, (0, 1))):
        bench(k, x, y, d, z)
    for x, y in ((-41.9, -13.7), (-35.7, -22.3), (-44.3, -22.4)):
        k.prop('pots', (x, y, z), (1, 0))
    k.prop('lamp_retro', (-42.05, y0 - .5, Z3), (0, 1))
    k.prop('lamp_retro', (-41.95, -14.5, z), (1, 0))
    k.decal(F0, -39.6, -15.6, 2., 2., 'l_petals', z + .012, 30)
    k.decal(F0, -36.6, -13.95, 1.8, 1.8, 'l_petals', z + .012, 70)
    for x, y in ((-37.2, -8.4), (-35.4, -10.8), (-46.2, -18.2), (-41., -3.4), (-46., 2.2)):
        k.decal(F0, x, y, 2., 2., 'l_petals', Z3 + .014, 70 * h01(x))


# ================================================================ 社区小设施
def public(k):
    k.mark('社区设施')
    # 告示栏
    F = yaw_fr(6.2, 3.5, Z0, 'S')
    for x in (.05, 2.55):
        k.box(F, x - .055, -.055, -.05, x + .055, .055, 2.32, 'wm', .012, skip='z')
        k.box(F, x - .11, -.11, -.05, x + .11, .11, .12, 'conc', .02, skip='z')
    k.box(F, .1, -.04, .72, 2.5, .05, 1.92, 'wm', .012)
    W = Fr(F.p(0, -.045, 0), F.x, F.z, tuple(-c for c in F.y))
    k.quad(W.p(.17, .79, 0), W.p(2.43, .79, 0), W.p(2.43, 1.85, 0), W.p(.17, 1.85, 0), 'tgreen', ao=.95)
    N = ('nt_maint', 'nt_fes', 'nt_cat', 'nt_ai', 'nt_clean', 'nt_piano', 'nt_kid', 'nt_fire')
    for i, n in enumerate(N):
        c, r = i % 4, i // 4
        G = W.at(.29 + c * .54 + .05 * h01(n), 1.37 - r * .51 + .02 * h01(n, 1), .004 + .001 * r, 5 * (h01(n, 2) - .5))
        k.quad(G.p(0, 0, 0), G.p(.33, 0, 0), G.p(.33, .444, 0), G.p(0, .444, 0), n)
        k.lathe(G.at(.165, .42, 0), [(.013, 0), (.013, .012), (0, .016)], 6, ('red', 'yellow', 'sky')[i % 3])
    sign(k, W.at(0, 0, .02), .175, 1.99, 'pr_board', .03, 'wd', back=True)
    for s in (1, -1):                                         # 小坡顶
        S = Fr(F.p(-.2 if s > 0 else 2.8, -.38 * s, 2.32), F.d(s, 0, 0), unit(F.d(0, .4 * s, .17)))
        S.z = cross(S.x, S.y)
        k.box(S, 0, 0, 0, 3., .44, .035, 'rs_green', .008)
    k.beam(F.p(-.22, 0, 2.525), F.p(2.82, 0, 2.525), .1, .06, 'rs_green', .012)
    k.box(F, 0, -.05, .7, 2.6, .05, 2.3, 'wm', skip='z', sink=k.far)
    k.cbox(F, 0, -.12, -.1, 2.6, .12, 2.3)
    k.bucket(F.p(2.95, .05, 0), .13, .2, 'terra', 'soil')
    k.bouquet(F.p(2.95, .05, .18), 'pink', 3, .5, .42)
    # 垃圾投放点
    F = yaw_fr(34.1, 3.98, Z0, 'S')
    k.paint.insert(0, ('g_conc', rc(34.0, 3.6, 36.5, 5.3), Z0))
    k.gwall(F, 0, 1.15, 0, .02, 'cb', 1.05)
    k.gwall(F, 2.3, .02, 2.3, 1.15, 'cb', 1.05)
    k.gwall(F, 2.37, 1.15, -.07, 1.15, 'cb', 1.05)
    k.box(F, .12, 1.0, .0, 2.18, 1.06, .02, 'conc', skip='z')
    r = random.Random(5)
    for i in range(7):
        x, y = .42 + (i % 4) * .46 + .08 * r.random(), .42 + (i // 4) * .36
        s = .23 + .05 * r.random()
        G = F.at(x, y, 0, 360 * r.random()).pitch(9 * r.random() - 4).roll(9 * r.random() - 4)
        k.lathe(G, [(s * .7, -.02), (s * .96, s * .3), (s, s * .8), (s * .84, s * 1.3), (s * .42, s * 1.72), (.04, s * 1.92), (.06, s * 2.02), (.1, s * 2.34), (0, s * 2.26)], 11, ('offwhite', 'skyl', 'offwhite', 'white')[i % 4])
    N_ = [[F.p(.12 + 2.06 * u, .2 + .82 * v, .1 + .52 * math.sin(min(1., v * 1.35 + .12) * 1.5) + .04 * math.sin(u * 9 + v * 4)) for u in (0, .2, .4, .6, .8, 1.)] for v in (0, .25, .5, .75, 1.)]
    for j in range(4):
        for i in range(5):
            k.quad(N_[j][i], N_[j][i + 1], N_[j + 1][i + 1], N_[j + 1][i], 'l_net')
    k.cbox(F, 0, .1, -.1, 2.3, 1.2, 1.2)
    polesign(k, 36.62, 4.1, Z0, 'S', 'pr_trash', 2.35)
    # 弯道的凸面镜和三角岛
    k.prism(F0, [(44.3, -34.82), (44.3, -35.5), (45.6, -36.3), (46.9, -34.82)], Z0 - .05, Z0 + .13, 'conc', b=.02)
    k.prop('road_mirror', (45.75, -35.62, Z0 + .13), (-.72, -.69))
    k.prop('road_mirror', (-3.74, 3.0, Z0), (1., -.28))
    k.tufts([(44.9, -35.1, Z0 + .13), (46.2, -35.2, Z0 + .13)], 'l_tuft', .4, 6)
    for x, y, d in ((47.0, -44.55, (.64, .77)), (45.4, -43.2, (.64, .77))):
        k.prop('guard_rail', (x - .42, y + .1, Z0), d)
    # 电话亭
    k.prop('phone_booth', (45.4, -26.3, Z0), (1, 0))
    # 坡脚的挡土墙：常春藤和垂下来的藤
    W = F0.wall(-4., -66., -4., 66., Z0)[0]
    for u, w, h in ((3., 3.6, 1.9), (13.4, 2.4, 1.3), (22.6, 4.8, 2.3), (39.6, 2.4, 1.2), (47., 3.6, 2.0), (75.2, 4.8, 2.2), (92., 2.4, 1.4), (101.4, 3.6, 2.2), (118.6, 4.8, 1.8)):
        k.ivy(W, u, .0, w, h, seed=u)
    for u, w in ((8., 2.4), (31., 3.6), (56.4, 2.4), (71.2, 2.4), (84.4, 3.6), (110.4, 3.6), (126., 2.4)):
        k.ivy(W, u, 1.5, w, 1.06, True, .1, u)
    k.tufts([(-3.86, -65. + i * 2.13 + h01(i), Z0) for i in range(62) if abs(-65. + i * 2.13 + h01(i)) > 3.4], 'l_tuft', .38, 61)
    W = F0.wall(-26., -60., -26., 66., Z1)[0]
    for u, w, h in ((4., 3.6, 2.), (17., 2.4, 1.4), (27., 3.6, 2.2), (70., 3.6, 1.8), (83., 4.8, 2.3), (98., 2.4, 1.3), (109., 3.6, 2.)):
        k.ivy(W, u, 0., w, h, seed=u)
    for u, w in ((11., 2.4), (22., 2.4), (76., 3.6), (92., 3.6), (104., 2.4)):
        k.ivy(W, u, 1.66, w, 1.06, True, .1, u)
    k.tufts([(-25.84, -58. + i * 2.6 + h01(i, 1), Z1) for i in range(14)] + [(-25.84, 4. + i * 2.5 + h01(i, 1), Z1) for i in range(24)], 'l_tuft', .36, 62)
    # 西口：旧水渠的拱口、步道牌、长椅
    W, L = F0.wall(-66.5, 5., -66.5, -4.6, Z0)
    c, R0, R1, sp = 4.6, 1.15, 1.6, 1.25
    k.poly(W, [(c - R0, 0), (c + R0, 0), (c + R0, sp)] + [(c + R0 * math.cos(math.pi * i / 10), sp + R0 * math.sin(math.pi * i / 10)) for i in range(1, 10)] + [(c - R0, sp)], 'dark', z=.012)
    n = 11
    for i in range(n):
        a0, a1 = math.pi * i / n + .012, math.pi * (i + 1) / n - .012
        k.prism(W, [(c + R0 * math.cos(a0), sp + R0 * math.sin(a0)), (c + R1 * math.cos(a0), sp + R1 * math.sin(a0)), (c + R1 * math.cos(a1), sp + R1 * math.sin(a1)), (c + R0 * math.cos(a1), sp + R0 * math.sin(a1))], .0, .2 if i != n // 2 else .28, 'offwhite' if i % 2 else 'conc', b=.02)
    for s in (-1, 1):
        for j in range(3):
            a, b = sorted((c + s * R0, c + s * (R1 + (.08 if j % 2 else 0))))
            k.box(W, a, sp * j / 3 + .006, 0, b, sp * (j + 1) / 3 - .006, .2, 'conc' if j % 2 else 'offwhite', .02, skip='z')
    for i in range(8):
        u = c - R0 + 2 * R0 * (i + .5) / 8
        t = sp + math.sqrt(max(0., R0 ** 2 - (u - c) ** 2)) - .02
        k.box(W, u - .016, .1, .05, u + .016, t, .082, 'steel', skip='yY')
    for v in (.35, 1.25):
        k.box(W, c - R0, v, .045, c + R0, v + .05, .09, 'steel', skip='xX')
    x = -66.5
    k.paint.append(('g_flag', rc(-73., -2.2, -66.5, 5.), Z0))
    k.box(F0, x - 1.7, .4 - 1.25, -.05, x, .4 - 1.05, Z0 + .26, 'conc', .02, skip='z')
    k.box(F0, x - 1.7, .4 + 1.05, -.05, x, .4 + 1.25, Z0 + .26, 'conc', .02, skip='z')
    k.box(F0, x - 1.7, .4 - 1.05, -.05, x - 1.5, .4 + 1.05, Z0 + .26, 'conc', .02, skip='zyY')
    k.quad((x - 1.5, .4 - 1.05, Z0 + .16), (x, .4 - 1.05, Z0 + .16), (x, .4 + 1.05, Z0 + .16), (x - 1.5, .4 + 1.05, Z0 + .16), 'skyl')
    k.cbox(F0, x - 1.72, .4 - 1.27, -.1, x, .4 + 1.27, 1.)
    k.ivy(W, .4, .0, 2.4, 3.4, seed=71)
    k.ivy(W, 7., .0, 2.4, 2.2, seed=72)
    k.ivy(W, 5.6, 5.4, 3.6, 2.2, True, .1, 73)
    polesign(k, -69.2, -3.9, Z0, 'W', 'pr_trail', 2.35)
    bench(k, -67.2, -3.2, (-1, 0))
    k.prop('lamp_retro', (-67.4, 4.2, Z0), (-1, 0))
    trees(k, [('bush_round', -70.6, -3.9), ('flowers_a', -68.35, -4.1, .7)])
    # 东南角的小绿地：从外圈马路进来歇脚
    k.paint.insert(0, ('g_flag', [(60.4, -73.), (62.4, -73.), (62.4, -69.4), (66.6, -69.4), (66.6, -65.6), (56.2, -65.6), (56.2, -69.4), (60.4, -69.4)], Z0))
    k.paint.append(('g_grass', rc(49.8, -73., 73., -61.4), Z0))
    trees(k, [('sakura_a', 53.6, -66.4), ('sakura_b', 69.4, -66.6), ('tree_green_b', 52.6, -71.), ('tree_green_a', 70.4, -71.4), ('sakura_young', 57.6, -63.4), ('sakura_young', 65.4, -63.4), ('bush_round', 59.4, -72.2), ('bush_round', 63.4, -72.2), ('bush_round', 58.2, -72.3, .85), ('bush_round', 64.6, -72.3, .85), ('flowers_a', 55.4, -69.2), ('flowers_b', 67.4, -69.2), ('flowers_b', 55.4, -65.4), ('flowers_a', 67.4, -65.4)])
    bench(k, 59.4, -66.2, (0, -1))
    bench(k, 63.4, -66.2, (0, -1))
    k.prop('lamp_retro', (61.4, -66., Z0), (0, -1))
    k.gwall(F0.at(0, 0, Z0), 72.4, -61.5, 50., -61.5, 'wood', 1.2)
    # 坡上和外圈的绿化
    trees(k, [('tree_green_a', -14.4, -67.6 + 1.1 - .3, .7), ('bush_round', -10., 64.9), ('bush_round', -14.6, 64.9), ('bush_round', -19., 64.9, .9), ('flowers_a', -12.2, 64.8), ('flowers_b', -17., 64.8), ('sakura_young', -7., 64.8)])


# ================================================================ 坡边栏杆
T1EDGE = ((-66., -50., 'rail'), (-50., -34.6, 'mesh'), (-34.6, -19.7, 'slat'), (-19.7, -4.5, 'wood'), (4.7, 18.9, 'wood'), (18.9, 33.6, 'rail'), (33.6, 48.4, 'wood'), (48.4, 63.4, 'mesh'))


def edge_style(p, u, sloped):
    """压顶上装什么：('bars'|'pipe'|'mesh', 颜色) 或 ('院墙样式',)。"""
    nx, ny = -u[1], u[0]
    hi, lo = zone_at(p[0] + nx * .6, p[1] + ny * .6)[0], zone_at(p[0] - nx * .7, p[1] - ny * .7)[0]
    if hi == 'bed':
        return None
    if sloped or hi in ('ra', 'rb', 'rn'):
        return ('pipe', 'white')
    if lo in ('ow', 'on', 'os') or lo.startswith('w'):
        return ('mesh', 'dgreen')
    if hi in ('plat', 'top', 'turn') or lo in ('s1', 's2', 's3'):
        return ('bars', 'white')
    if hi == 't1' and lo == 'l0':
        for a, b, s in T1EDGE:
            if a <= p[1] < b:
                return (s,)
        return ('bars', 'white') if abs(p[1]) < 5 else ('pipe', 'white')
    if hi == 't2' and -3 < p[1] < 15:
        return ('bars', 'white')
    return ('pipe', 'white')


def guard(k):
    k.mark('坡边栏杆')
    for P, closed in k.caps:
        C = offset(P, closed, .11)
        n = len(C)
        for i in range(n if closed else n - 1):
            a, b = C[i], C[(i + 1) % n]
            L = math.dist(a[:2], b[:2])
            if L < .3:
                continue
            u = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
            m = max(1, round(L / .5))
            st = [edge_style(mix(a, b, (j + .5) / m), u, abs(a[2] - b[2]) > .05) for j in range(m)]
            j = 0
            while j < m:
                q = j
                while q + 1 < m and st[q + 1] == st[j]:
                    q += 1
                s = st[j]
                p0, p1 = (add(mix(a, b, t), UP, .1) for t in (j / m, (q + 1) / m))
                j = q + 1
                if not s or math.dist(p0[:2], p1[:2]) < .25:
                    continue
                if len(s) == 1:
                    k.gwall(Fr((0., 0., p0[2])), p0[0], p0[1], p1[0], p1[1], s[0], 1.12, under=True)
                elif s[0] == 'bars':
                    k.rail([p0, p1], 1.02, s[1], 'bars', .165, 1.98, .08, col=1.2)
                elif s[0] == 'mesh':
                    k.rail([p0, p1], 1.2, s[1], 'mesh', col=1.3)
                else:
                    k.rail([p0, p1], .98, s[1], 'pipe', post=2.2, col=1.2)


# ================================================================ 电线
POLES = dict(
    m1=(71., -3.5), m2=(45.65, -3.55), m3=(17.5, -3.55), m4=(3.35, -3.5),
    a1=(-3.72, -66.4), a2=(-3.72, -50.), a3=(-3.72, -33.7), a4=(-3.72, -17.4), a5=(-3.72, 3.9), a6=(-3.72, 20.4), a7=(-3.72, 37.), a8=(-3.72, 54.), a9=(-3.72, 65.4),
    b1=(17.5, -35.), b2=(44.75, -35.15), b3=(58.2, -41.95), b4=(71.9, -41.9),
    n1=(19., 49.64), n2=(35.2, 45.62), n3=(50., 49.72), n4=(71.8, 49.7),
    s1=(-25.74, -62.), s2=(-25.74, -43.6), s3=(-25.74, -25.6), s4=(-25.74, -7.6), s5=(-25.74, 5.4), s6=(-25.74, 24.6), s7=(-25.74, 43.4), s8=(-25.74, 62.4),
    p1=(-30.36, 22.), p2=(-30.36, 37.2), p3=(-30.5, 51.7), p4=(-33.8, -24.9),
    t1=(-48.4, 8.4), t2=(-48.4, 25.9), t3=(-48.4, 48.), t4=(-48.4, 68.6), t5=(-48.4, -25.2), t6=(-48.4, -42.6),
    c1=(19.1, -72.), c2=(34.4, -72.), c3=(49.3, -72.))
SPANS = 'm1 m2,m2 m3,m3 m4,m4 a5,a1 a2,a2 a3,a3 a4,a4 a5,a5 a6,a6 a7,a7 a8,a8 a9,a3 b1,b1 b2,b2 b3,b3 b4,a8 n1,n1 n2,n2 n3,n3 n4,a5 s5,s1 s2,s2 s3,s3 s4,s4 s5,s5 s6,s6 s7,s7 s8,s6 p1,p1 p2,p2 p3,s3 p4,p1 t1,t1 t2,t2 t3,t3 t4,p4 t5,t5 t6,a1 c1,c1 c2,c2 c3'
TRANSF = ('m3', 'a3', 'a7', 'b2', 'n3', 's6', 't2', 's2')


def hang(k, a, b, sag, r=.013, n=5):
    k.tube([add(mix(a, b, i / n), UP, -4 * sag * (i / n) * (1 - i / n)) for i in range(n + 1)], r, 3, 'dgray', caps=False, smooth=False)


def wires(k):
    k.mark('电线')
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromPolygons(k.hi.V, [f[2] for f in k.hi.F])

    def blocked(a, b, sag, skip=1, n=8):
        """垂线 a→b 碰到建筑的段数，靠进户端 b 的最后半米不算。"""
        q = [Vector(add(mix(a, b, i / n), UP, -4 * sag * (i / n) * (1 - i / n))) for i in range(n + 1)]
        c = 0
        for i in range(n):
            d = q[i + 1] - q[i]
            L = d.length - (.5 if i == n - 1 else 0.)
            o = q[i] + d.normalized() * (.5 if i == 0 else 0.)
            h = tree.ray_cast(o, d.normalized(), L - (.5 if i == 0 else 0.))[0] if L > .5 else None
            if h:
                c += 1
                k.hits.append(tuple(round(e, 2) for e in h))
        return c
    SP = [s.split() for s in SPANS.split(',')]
    base = {n: (x, y, ground(x, y)) for n, (x, y) in POLES.items()}
    base['b2'] = add(base['b2'], UP, .13)
    arm = {}
    for n, p in base.items():
        ax = [0., 0.]
        for a, b in SP:
            if n in (a, b):
                q = base[b if a == n else a]
                d = unit((q[0] - p[0], q[1] - p[1], 0))
                s = 1 if d[0] * ax[0] + d[1] * ax[1] >= 0 else -1
                ax[0] += d[0] * s
                ax[1] += d[1] * s
        d = unit((ax[0], ax[1], 0))
        arm[n] = (-d[1], d[0], 0.)
        k.prop('utility_pole', p, d[:2])
        G = Fr(add(p, UP, 7.9), arm[n], (-arm[n][1], arm[n][0], 0.), UP)
        k.box(G, -.78, .12, -.05, .78, .2, .04, 'steel', .008)
        k.beam(G.p(-.45, .16, -.02), G.p(0, .14, -.5), .03, .03, 'steel')
        for o in (-.68, -.02, .68):
            k.lathe(G.at(o, .16, .04), [(.03, 0), (.052, .03), (.03, .07), (0, .14)], 5, 'white')
        k.box(G, -.24, .1, -1.42, .24, .16, -1.34, 'steel', skip='')
        k.lathe(G.at(0, .15, -1.34), [(.03, 0), (.045, .04), (0, .1)], 6, 'white')
        if n in TRANSF:
            for o in (-.42, .42):
                Q = G.at(o, .42, -1.1)
                k.lathe(Q, [(.2, 0), (.24, .03), (.24, .62), (.2, .68), (0, .7)], 12, 'lgray', caps='z')
                k.tube([Q.p(.08, 0, .68), Q.p(.08, 0, .8)], .03, 6, 'white')
            k.box(G, -.7, .12, -1.16, .7, .5, -1.1, 'steel')
        if h01(n) < .5:                                       # 杆上的门牌
            f = (-1., 0., 0.) if p[0] > 0 and abs(p[1]) > 4 else (1., 0., 0.) if p[0] < 0 else (0., 1., 0.)
            Q = Fr(add(add(p, f, .158), UP, 1.75), cross(UP, f), UP, f)
            k.box(Q, -.115, 0, 0, .115, .81, .015, 'offwhite')
            k.quad(Q.p(-.1, .02, .018), Q.p(.1, .02, .018), Q.p(.1, .793, .018), Q.p(-.1, .793, .018), 'pr_addr%d' % (int(h01(n, 1) * 4)))

    def top(n, o):
        G = Fr(add(base[n], UP, 7.9), arm[n], (-arm[n][1], arm[n][0], 0.), UP)
        return G.p(o, .16, .17)

    def low(n):
        G = Fr(add(base[n], UP, 7.9), arm[n], (-arm[n][1], arm[n][0], 0.), UP)
        return G.p(0, .15, -1.25)
    for a, b in SP:
        s = 1 if dot(arm[a], arm[b]) >= 0 else -1
        L = math.dist(base[a][:2], base[b][:2])
        for o in (-.68, -.02, .68):
            hang(k, top(a, o), top(b, o * s), L * .017)
        hang(k, low(a), low(b), L * .024, .018)
    k.drops, k.hits = [], []
    k.crossed = [(a, b) for a, b in SP if blocked(low(a), low(b), math.dist(base[a][:2], base[b][:2]) * .024, 3)]
    for P, N in k.service:                                    # 进户线：挑最近又不穿过别人家的电线杆
        best = None
        for n, p in base.items():
            q = low(n)
            v = (q[0] - P[0], q[1] - P[1])
            d = math.hypot(*v)
            c = (v[0] * N[0] + v[1] * N[1]) / (d + 1e-9)
            if d > 34 or c < -.35 or q[2] < P[2] - 3.4:
                continue
            k.hits = []
            hit = blocked(q, P, max(.12, d * .028))
            cost = d + hit * 60 + (0 if c > .15 else 12)
            if best is None or cost < best[0]:
                best = (cost, n, q, d, hit, k.hits)
        if best is None:
            print('  没找到电线杆', [round(c, 1) for c in P])
            continue
        hang(k, best[2], P, max(.12, best[3] * .028), .012, 4)
        k.drops.append((tuple(round(c, 2) for c in P), best[1], round(best[3], 1), best[4], best[5]))


def far_paint():
    A = 'g_asphalt'
    return [(A, rc(-3.1, -2.7, 73., 2.7)), (A, rc(-3.1, -73., 2.4, 73.)), (A, rc(2.4, 46., 71.4, 49.2)),
            (A, [(2.4, -38.8), (41.65, -38.8), (50.05, -45.8), (71.6, -45.8), (71.6, -42.2), (51.85, -42.2), (43.35, -35.2), (2.4, -35.2)]),
            (A, [(44.6, -34.7), (54.2, -41.6), (66.4, -41.6), (72.5, -36.), (72.5, -20.6), (44.6, -20.6)]),
            ('g_dirt', rc(43., 8.2, 66., 25.6)), ('g_grass', rc(40.4, 3.95, 72.5, 45.3)), ('g_brick', rc(24., 4., 30.2, 45.4)), ('g_grass', rc(3.6, 3.85, 38., 45.4)),
            ('g_dirt', rc(18.6, -72.4, 49.8, -58.4)), ('g_dirt', rc(28.6, -34.7, 44.6, -20.4)), ('g_flag', rc(-21.5, -2.2, -8.8, 2.2)),
            ('g_conc', rc(-25.5, -70.6, -21.5, 71.)), ('g_brick', rc(-30.2, 6.7, -26.9, 65.9)), ('g_brick', rc(-51.7, 6.5, -48.9, 71.)),
            ('g_grass', rc(3.6, -72.6, 72.6, -4.)), ('g_grass', rc(3.6, 50., 72.6, 72.6))]


def town(reg, quiet=False):
    """建完整个街区，返回装着所有几何和布局数据的 Parts。"""
    k = Parts(reg)
    k.lots, k.paint, k.solid = [], [], []
    streets(k)
    stairs(k)
    axis(k)
    lookout(k)
    public(k)
    for f in (apartment, park, laundry, clinic, flower, observatory, catlot, parking, garden):
        f(k)
    k.H = homes(k)
    k.service.append((k.bracket((14.2, AY0, 9.4), F0.wall(AX0, AY0, AX1, AY0)[0]), (0., -1., 0.)))
    k.mark('地面挡土墙')
    rings = []
    for l in k.lots:
        q = inset(rc(*l['rect']), .5)
        rings.append(q + q[:1])
    k.runs = build(k, rings, far_paint())
    guard(k)
    wires(k)
    k.mark('')
    return k
