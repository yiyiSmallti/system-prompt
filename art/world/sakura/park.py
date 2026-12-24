"""公园、草坡、田地、口袋花园、围边和各家的前院。"""
from furnish import *
from plan import *
import green
import street
from street import curbbed, flowers, lantern, rail_run


# ------------------------------------------------------------------ 地面分区
PLAY = (48., 42., 12.6)
WIFI = (-17.4, -8.6)
PARK_PATHS = [                                                 # (折线, 半宽)
    ([(16.4, 41.25), (22, 41.25), (32.5, 41.25), (36.5, 41.6)], 1.5),
    (smooth([(46.5, 18.6), (46.2, 23.5), (47.6, 28.0), (48.0, 30.4)], 4), 1.5),
    (smooth([(16.4, 60.0), (24, 61.0), (33, 60.2), (41, 56.4), (44.2, 53.4)], 4), 1.2),
    (smooth([(57.6, 50.4), (63.5, 52.5), (66.6, 46), (66.8, 36), (62.5, 27.5), (54, 23.6), (47.2, 24.6)], 4), 1.2),
    (smooth([(34.6, 41.4), (31.4, 34), (32.0, 27.0), (38.5, 23.4), (46.0, 24.2)], 4), 1.2),
]
LAWN_PATHS = [
    (smooth([(16.2, -21.4), (22.5, -22.4), (30, -21.4), (38, -20.0), (47, -21.0), (50.2, -16.5), (50.4, -10), (50.4, -3.4)], 4), 1.5),
    (smooth([(16.2, -60.5), (21.5, -62.0), (27, -66.2), (36, -69.4), (47, -70.0), (58, -68.6), (66.4, -62.6), (69.4, -52), (68.6, -40), (63.6, -29), (56, -23), (48.4, -20.6)], 4), 1.2),
    (smooth([(24.6, -63.8), (22.2, -55), (21.6, -45), (22.6, -33.5), (25.0, -21.8)], 4), 1.2),
]
FIELD_PATHS = [
    ([(-42.2, 3.4), (-42.2, 18.4), (-42.2, 43.6)], 1.2),
    ([(-42.2, 46.4), (-42.2, 71.8)], 1.2),
    ([(-43.0, -3.4), (-43.0, -18.6), (-43.0, -43.6)], 1.2),
    ([(-45.6, -46.4), (-45.6, -50.4)], 1.2),
    ([(-72.8, 45), (-10.4, 45)], 1.5),
    ([(-72.8, -45), (-10.4, -45)], 1.5),
    (smooth([(-44.2, -30.4), (-48.6, -31.7), (-54.4, -30.6)], 4), 1.0),
]
WHEAT = [(-40.8, -26.6, 51.4, 66.4), (-70.4, -51.4, 51.0, 68.6)]     # 两块麦田


def path_uv(name, L):
    def f(x, y):
        d, s = L.st(x, y)
        w = PAVE_COLS[name][2]
        return pave_uv(name, max(0., min(w, (L.h - d) * w / L.h)), s)
    return Ground('M_Pave', f)


def flat_paint(name): return P(name)


def park_zones(Z, H, L):
    """往街区地面里加：小路、铺地、游乐场软垫、田垄"""
    for pts, h in PARK_PATHS + LAWN_PATHS:
        q = Line(pts, h)
        Z.append((q.poly(), path_uv('park', q)))
        L += list(zip(q.p[:-1], q.p[1:]))
    for pts, h in FIELD_PATHS:
        q = Line(pts, h)
        Z.append((q.poly(), path_uv('lane' if h > 1.3 else 'park', q)))
        L += list(zip(q.p[:-1], q.p[1:]))
    # 店前、口袋花园的铺地
    def fw(x0, x1, y0, y1, kind='flagw'):
        Z.append((rect(x0, x1, y0, y1), kind))
        k = math.ceil((-SW - x1) / 1.5)
        while -SW - 1.5 * k > x0:
            if -SW - 1.5 * k < x1:
                L.append(((-SW - 1.5 * k, y0), (-SW - 1.5 * k, y1)))
            k += 1
    fw(-24.6, -SW, -E_, -47.0)                                 # 咖啡店四周
    fw(-22.0, -SW, 47.0, E_)                                   # 面包房四周
    fw(-24.2, -SW, CROSS, 17.0)                                # 花铺
    fw(-23.4, -SW, -18.2, -CROSS)                              # 口袋花园

    def fe(x0, x1, y0, y1):
        Z.append((rect(x0, x1, y0, y1), 'flag'))
        k = math.ceil((x0 - ST) / 1.5)
        while ST + 1.5 * k < x1:
            L.append(((ST + 1.5 * k, y0), (ST + 1.5 * k, y1)))
            k += 1
    fe(19.2, 32.0, CROSS, 17.0)
    fe(19.2, 32.0, -17.0, -CROSS)
    # 游乐场
    cx, cy, r = PLAY
    blob = lambda k, a=0., w=.08: [(cx + r * k * (1 + w * math.sin(3 * t + a)) * math.cos(t), cy + r * k * (1 + w * math.sin(3 * t + a)) * math.sin(t)) for t in np.linspace(0, math.tau, 49)[:-1]]
    Z.append((blob(1.0, .4), P('rub_g')))
    Z.append((blob(.955, .4), P('rub_b')))
    Z.append(([(cx + 5.2 + (5.6 * (1 + .1 * math.sin(2 * t)) + .16 * math.sin(9 * t)) * math.cos(t), cy + 4.0 + (5.0 + .16 * math.sin(9 * t)) * math.sin(t)) for t in np.linspace(0, math.tau, 55)[:-1]], P('sky_l')))
    Z.append(([(cx + 5.2 + 5.0 * math.cos(t) * (1 + .1 * math.sin(2 * t)), cy + 4.0 + 4.4 * math.sin(t)) for t in np.linspace(0, math.tau, 33)[:-1]], P('rub_y')))
    Z.append(([(cx - 4.6 + 4.6 * math.cos(t), cy + 6.0 + 3.6 * math.sin(t) * (1 + .12 * math.sin(3 * t))) for t in np.linspace(0, math.tau, 33)[:-1]], P('rub_p')))
    # 田
    pv = Ground('M_Pave', lambda x, y: pave_uv('soil', street.tri_wave(y, .72), x))
    for i in range(6):
        y = -66.6 + i * 2.5
        Z.append((rect(-60.5, -30.5, y - .55, y + .55), pv))
        L += [((-60.5, .72 * k), (-30.5, .72 * k)) for k in range(int((y - .55) / .72), int((y + .55) / .72) + 1) if y - .55 < .72 * k < y + .55]
    for x0, x1, y0, y1 in WHEAT:
        Z.append((rect(x0, x1, y0, y1), 'soil'))
        L += [((-.72 * k, y0), (-.72 * k, y1)) for k in range(int(-x1 / .72) + 1, int(-x0 / .72) + 1)]
    x, y = green.GAZEBO
    Z.append((circle(x, y, 2.90, 8, math.pi / 8), Ground('M_Pave', lambda a, b: pave_uv('bank', street.tri_wave(a, 3.), b))))
    L += [((a, y - 3.), (a, y + 3.)) for a in (-60., -57., -54.)]


# ------------------------------------------------------------------ 围边
def fence(K, a, b, bay=4.2, h0=.42, ends=(True, True)):
    """石基座 + 铁花栏 + 石柱"""
    L = math.dist(a, b)
    n = max(1, int(round(L / bay)))
    ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    m, cap, ir = W('plinth'), P('stone_l'), P('cafe_d')
    pic = leaf('rail')
    for i in range(n):
        p, q = lerp(a, b, i / n), lerp(a, b, (i + 1) / n)
        K.hold(*lerp(p, q, .5))
        f = up(p[0], p[1], 0, ang)
        l = L / n
        K.box(f, .16, l - .16, -.11, .11, -.02, G + h0, m, 0, 'a- a+ c- c+')
        K.box(f, .16, l - .16, -.15, .15, G + h0, G + h0 + .07, cap, .015, 'a- a+')
        z0, z1 = G + h0 + .13, G + h0 + .80
        for z in (z0, z1):
            K.box(f, .16, l - .16, -.018, .018, z - .018, z + .018, ir, 0, 'a- a+')
        k = max(1, round((l - .32) / 2.))
        for j in range(k):
            u0, u1 = .16 + (l - .32) * j / k, .16 + (l - .32) * (j + 1) / k
            K.face([f.p(u0, 0, z0), f.p(u1, 0, z0), f.p(u1, 0, z1), f.p(u0, 0, z1)], pic, [(0., 0., 1.)] * 4)
    for i in range(n + 1):
        if (i == 0 and not ends[0]) or (i == n and not ends[1]):
            continue
        p = lerp(a, b, i / n)
        K.hold(*p)
        f = up(p[0], p[1], 0, ang)
        K.box(f, -.17, .17, -.17, .17, -.02, G + 1.32, m, .02, 'c- c+')
        K.box(f, -.21, .21, -.21, .21, G + 1.32, G + 1.40, cap, .015, '')
        K.lathe(f, [(.13, G + 1.40), (.10, G + 1.46), (0, G + 1.52)], 4, cap, smooth=False, a0=math.pi / 4)
    K.solids.append(('wall', [a, b], 0, G + 1.7, .34))
    K.hold()


def gatepost(K, x, y, face, pic='st_sakura', h=2.7):
    """入口石柱：石座、铜牌、顶灯。face 是牌子朝向"""
    K.hold(x, y)
    m, cap = W('trim'), P('stone_l')
    f = up(x, y)
    K.box(f, -.42, .42, -.42, .42, 0, .36, m, .03, 'c-')
    K.box(f, -.33, .33, -.33, .33, .36, h - .32, W('canal'), .025, 'c-')
    K.box(f, -.37, .37, -.37, .37, .98, 1.06, cap, .012, '')
    K.box(f, -.40, .40, -.40, .40, h - .32, h - .20, cap, .02, '')
    K.box(f, -.46, .46, -.46, .46, h - .20, h - .10, cap, .02, '')
    K.lathe(f, [(.20, h - .10), (.20, h - .02), (.14, h + .025), (0, h + .025)], 10, P('cafe_d'))
    K.lathe(f, [(.12, h + .02), (.19, h + .12), (.21, h + .28), (.17, h + .42), (.12, h + .48)], 10, lampic('glass'), uvw=(lampic('glass'), 1))
    K.lathe(f, [(.09, h + .47), (.23, h + .46), (.17, h + .54), (.05, h + .64), (.03, h + .72), (0, h + .74)], 10, P('cafe_d'))
    F = Fac(K, (x + face[1] * -.5 + face[0] * .33, y + face[0] * .5 + face[1] * .33), (x + face[1] * .5 + face[0] * .33 - face[1] * 0, y - face[0] * .5 + face[1] * .33))
    F = F if F.nx * face[0] + F.ny * face[1] > 0 else Fac(K, F.b, F.a)
    K.b = .5
    F.board(.5 - .27, .5 + .27, 1.45, 1.45 + .54 * .3, 0, sign(pic), 'brass', .03, .006, .03)
    K.b = 0.
    K.lamp((x, y, G + h + .3), '#FFE2B4', 8, 'lantern')
    K.solids.append(('poly', rect(x - .42, x + .42, y - .42, y + .42), 0, G + h))
    K.hold()


def perimeter(K):
    q = 72.75
    for s in (-1, 1):
        fence(K, (-q, s * q), (-11.0, s * q))
        fence(K, (7.0, s * q), (q, s * q))
        fence(K, (s * q, -q), (s * q, -4.1), ends=(False, True))
        fence(K, (s * q, 4.1), (s * q, q), ends=(True, False))
        for x in (-5.35, 5.35):
            gatepost(K, x, s * 71.7, (0, s))
        gatepost(K, s * 71.9, 4.35, (s, 0), 'st_sakura', 2.3)
        gatepost(K, s * 71.9, -4.35, (s, 0), 'st_sakura', 2.3)
    r = rnd('per')
    # 围栏里侧种绿篱和灌木，远处看不到街区边线
    for a, b in (((-72.0, 71.7), (-46, 71.7)), ((-40, 71.7), (-23.4, 71.7)), ((19, 71.7), (70, 71.7)), ((-72.0, -71.7), (-25.4, -71.7)), ((60, -71.8), (71, -71.8)), ((19, -71.8), (24, -71.8)),
                 ((71.6, 5.8), (71.6, 24)), ((71.6, 40), (71.6, 70)), ((71.6, -24), (71.6, -5.8)), ((71.6, -70), (71.6, -58)),
                 ((-71.6, 5.8), (-71.6, 24)), ((-71.6, 47.5), (-71.6, 70)), ((-71.6, -24), (-71.6, -5.8)), ((-71.6, -70), (-71.6, -48))):
        n = max(1, int(math.dist(a, b) // 9))
        for i in range(n):
            p, w = lerp(a, b, (i + .04) / n), lerp(a, b, (i + .96) / n)
            K.hold(*lerp(p, w, .5))
            hedge_row(K, p, w, .75, r.uniform(1.15, 1.45), solid=False)
    K.hold()


# ------------------------------------------------------------------ 公园
def pergola(K):
    """紫藤架：桥头进公园的那段路，下面两排长椅"""
    x0, x1, yc, hw = 20.2, 32.2, 41.25, 1.95
    K.hold(26, 41)
    wd = P('wood_d')
    n = 5
    H = 2.72
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        for s in (-1, 1):
            f = up(x, yc + s * hw)
            K.box(f, -.19, .19, -.19, .19, 0, .42, W('trim'), .02, 'c-')
            K.box(f, -.075, .075, -.075, .075, .42, H, P('wood'), .012, 'c-')
            K.bar(f.p(0, 0, H - .55), f.p(0, -s * .52, H - .02), .08, .08, P('wood'), 0, 'a- a+')
            K.solids.append(('poly', rect(x - .19, x + .19, yc + s * hw - .19, yc + s * hw + .19), 0, G + 2.8))
        K.box(up(x, yc, G), -.055, .055, -hw - .55, hw + .55, H + .13, H + .29, P('wood'), .012, '')
    for s in (-1, 1):
        K.box(up(0, yc + s * hw, G), x0 - .55, x1 + .55, -.06, .06, H, H + .14, P('wood'), .012, '')
    for t in (-1., -.5, 0., .5, 1.):                           # 纵梁架在横梁上，细椽再搭在纵梁上
        K.box(up(0, yc + t * (hw + .12), G), x0 - .45, x1 + .45, -.035, .035, H + .28, H + .36, P('wood'), .008, '')
    m = 26
    for i in range(m):
        x = x0 - .3 + (x1 - x0 + .6) * i / (m - 1)
        K.box(up(x, yc, G), -.022, .022, -hw - .42, hw + .42, H + .352, H + .41, wd, 0, '')
    r = rnd('wist')
    K.r = 1.
    for i in range(18):                                        # 顶上的叶
        for j in range(4):
            x, y = x0 - .3 + (x1 - x0 + .6) * (i + .5) / 18 + r.uniform(-.2, .2), yc - hw - .2 + (2 * hw + .4) * (j + .5) / 4 + r.uniform(-.2, .2)
            f = up(x, y, G + H + .46 + .02 * ((i * 3 + j) % 5), r.uniform(0, 360)).tilt(r.uniform(-22, 22))
            s = r.uniform(.55, .75)
            K.face([f.p(-s, -s), f.p(s, -s), f.p(s, s), f.p(-s, s)], leaf('wist_l'), [(0., 0., 1.)] * 4, None, [.05] * 4)
            if (i + j) % 2 == 0:
                K.face([f.p(-s, s, -.10), f.p(s, s, -.10), f.p(s, -s, -.10), f.p(-s, -s, -.10)], leaf('wist_l'), [(0., 0., -1.)] * 4, None, [.05] * 4)
    for i in range(24):                                        # 垂下来的花穗：人走在两排花中间
        for j in range(6):
            x = x0 - .1 + (x1 - x0 + .2) * (i + .5) / 24 + r.uniform(-.14, .14)
            y = yc + (-hw - .25 + (2 * hw + .5) * (j + .5) / 6) + r.uniform(-.14, .14)
            edge = abs(y - yc) > 1.15
            h = r.uniform(.72, 1.02) if edge else r.uniform(.38, .58)
            w = .15 + h * .11
            a = r.uniform(0, math.pi)
            for k in (0, 1):
                t = a + k * math.pi / 2
                ax = (math.cos(t) * w, math.sin(t) * w, 0.)
                top, bot = (x, y, G + H + .22), (x, y, G + H + .22 - h)
                K.face([sub(bot, ax), add(bot, ax), add(top, ax), sub(top, ax)], leaf('wist_a' if (i + j) % 3 else 'wist_b'), [(0., 0., 1.)] * 4, None, [.3, .3, 0., 0.])
    K.r = -1.
    for i in range(3):
        lantern(K, x0 + 2.4 + i * 3.6, yc, G + H + .29, 'paper' if i % 2 else 'pinkl', 1.1)
        K.lamp((x0 + 2.4 + i * 3.6, yc, G + H - .3), '#FFD9A0', 5, 'lantern')
    for x in (x0 + 1.2, x0 + 6.0, x0 + 10.8):                  # 藤干
        for s in (-1, 1):
            if (x + s) % 2 > .9:
                continue
            p = (x, yc + s * (hw + .18))
            K.tube([(p[0], p[1], G - .05), (p[0] + .12, p[1] - s * .05, G + .8), (p[0] - .10, p[1] - s * .12, G + 1.7), (p[0] + .15, p[1] - s * .25, G + H + .2)], .055, 6, P('bark'), caps=False, r1=.035)
    K.hold()


def slide(K):
    """鲸鱼滑梯：两块鲸鱼侧板夹着平台，南边滑道，北边楼梯"""
    x, y = 53.2, 46.6
    K.hold(x, y)
    f = up(x, y, G, 0)                                         # B 朝北
    wh, wd = P('whale'), P('whale_d')
    H = 1.55
    prof = [(-1.15, 0), (1.9, 0), (2.25, .18), (2.45, .62), (2.35, 1.0), (2.75, 1.45), (3.15, 1.95), (3.0, 2.10), (2.55, 1.86), (2.28, 2.12), (2.0, 2.06), (2.05, 1.55), (1.72, 1.36), (1.0, 2.02), (.1, 2.36), (-.75, 2.30), (-1.35, 1.92), (-1.72, 1.30), (-1.70, .62), (-1.48, .2)]
    n = len(prof)
    prof = [q for i in range(n) for q in smooth([prof[i - 1], prof[i], prof[(i + 1) % n], prof[(i + 2) % n]], 3)[3:6]]
    for s in (-1, 1):                                          # 侧板（A 轴为厚度）
        F = Frame(f.p(s * .62, 0, 0), f.d(0, 1, 0), (0., 0., 1.), f.d(1, 0, 0))
        p = prof
        V, T = cdt([p])
        c0, c1 = (-.0, .10) if s > 0 else (-.10, 0.)
        for t in T[inside(p, V[T].mean(1))]:
            q = [V[i] for i in t]
            K.face([F.p(*v, c1) for v in q], wh, uv=[(wh.u, wh.v0 + (wh.v1 - wh.v0) * min(1, v[1] / 2.4)) for v in q])
            K.face([F.p(*v, c0) for v in q][::-1], wh, uv=[(wh.u, wh.v0 + (wh.v1 - wh.v0) * min(1, v[1] / 2.4)) for v in q][::-1])
        for a, b in zip(p, p[1:] + p[:1]):
            K.face([F.p(*a, c0), F.p(*b, c0), F.p(*b, c1), F.p(*a, c1)], wd)
        o = c1 if s > 0 else c0
        g = Frame(F.p(0, 0, o), mul(F.A, 1), F.B, F.C) if s > 0 else Frame(F.p(0, 0, o), mul(F.A, -1), F.B, mul(F.C, -1))
        X = (lambda v: v) if s > 0 else (lambda v: -v)
        belly = [(-1.6, .55), (-1.38, .24), (-1.05, .04), (1.7, .04), (1.95, .16), (1.2, .40), (0, .66), (-1.0, .74)]
        q = [g.p(X(a), b, .008) for a, b in belly]
        K.face(q if dot(newell(q), g.C) > 0 else q[::-1], P('sky_l'))
        K.disc(g.at(X(-.98), 1.34), .13, 12, P('white'), c=.010)
        K.disc(g.at(X(-1.01), 1.34), .075, 10, P('ink'), c=.016)
        K.disc(g.at(X(-1.04), 1.375), .028, 8, P('white'), c=.021)
        K.disc(g.at(X(-.72), 1.06), .11, 10, P('sakura'), c=.010, ry=.07)
        fin = [(-.1, .72), (.75, .34), (.95, .58), (.45, .92)]
        q = smooth([(X(a), b) for a, b in fin + fin[:1]], 3)[:-1]
        K.prism(g, q if area2(q) > 0 else q[::-1], -.01, .055, wd, .014)
    K.box(f, -.52, .52, -.55, .62, H - .08, H, P('wheat_l'), .015, '')   # 平台
    for a in (-.42, .42):
        for b in (-.42, .5):
            K.box(f.at(a, b, 0), -.045, .045, -.045, .045, 0, H - .08, P('white'), 0, 'c- c+')
    n = 9                                                      # 滑道朝南
    pts = [(-.55 - 2.75 * t, H - (H - .30) * (3 * t * t - 2 * t ** 3) if t < 1 else .30) for t in np.linspace(0, 1, n)] + [(-3.75, .27)]
    yel, ed = P('sun'), P('coral')
    for (b0, z0), (b1, z1) in zip(pts[:-1], pts[1:]):
        for a0, a1, d0, d1 in ((-.30, .30, 0, 0), (-.40, -.30, .16, 0), (.30, .40, 0, .16)):
            q = [f.p(a0, b1, z1 + d0), f.p(a1, b1, z1 + d1), f.p(a1, b0, z0 + d1), f.p(a0, b0, z0 + d0)]
            K.face(q, yel)
            K.face([sub(v, (0, 0, .035)) for v in q[::-1]], ed)
        for s in (-1, 1):
            K.bar(f.p(s * .41, b0, z0 + .17), f.p(s * .41, b1, z1 + .17), .05, .05, ed, 0, 'a- a+')
    for b in (-2.2, -3.55):
        z = np.interp(-b, [-q[0] for q in pts], [q[1] for q in pts])
        for a in (-.32, .32):
            K.box(f.at(a, b, 0), -.03, .03, -.03, .03, 0, float(z) - .03, P('white'), 0, 'c- c+')
    m = 8                                                      # 楼梯朝北
    for i in range(m):
        z = H * (i + 1) / (m + 1)
        b = .62 + .24 * (m - i)
        K.box(f, -.44, .44, b - .24, b + .02, z - .045, z, P('wheat_l'), .008, '')
    for s in (-1, 1):
        K.bar(f.p(s * .47, .62, H - .1), f.p(s * .47, .62 + .24 * m + .1, .03), .05, .14, ed, 0, 'a-')
        K.bar(f.p(s * .47, .60, H + .72), f.p(s * .47, .62 + .24 * m, .80), .04, .04, P('white'), 0, '')
        for i in (2, 5, 8):
            b = .62 + .24 * i
            z = H - (H - .03) * (i * .24) / (.24 * m + .1)
            K.box(f.at(s * .47, b, 0), -.02, .02, -.02, .02, z - .05, z + .72, P('white'), 0, 'c- c+')
    K.solids.append(('poly', [f.p(a, b)[:2] for a, b in ((-.75, -3.8), (.75, -3.8), (.75, 3.2), (-.75, 3.2))], 0, G + 2.2))
    K.hold()


def swings(K):
    """双人秋千：座板是 A_ 活动件，转轴在横梁"""
    x, y = 43.2, 49.2
    K.hold(x, y)
    f = up(x, y, G, 0)
    H, L = 2.35, 1.75
    fr, br = P('white'), P('coral')
    for s in (-1, 1):
        for t in (-1, 1):
            K.tube([f.p(s * 1.95, t * .95, 0), f.p(s * 1.72, 0, H)], .045, 8, fr)
            K.lathe(up(*f.p(s * 1.95, t * .95)[:2]), [(.10, 0), (.10, .05), (.05, .08)], 8, br)
        K.tube([f.p(s * 1.87, -.62, .82), f.p(s * 1.87, .62, .82)], .028, 6, br)
    K.tube([f.p(-1.86, 0, H), f.p(1.86, 0, H)], .055, 8, fr)
    for s in (-1, 1):
        K.lathe(Frame(f.p(s * 1.86, 0, H), (0, 1, 0), (0, 0, 1), (1, 0, 0)) if s > 0 else Frame(f.p(s * 1.86, 0, H), (0, -1, 0), (0, 0, 1), (-1, 0, 0)), [(.045, -.06), (.075, -.055), (.075, .03), (0, .05)], 8, br)
    for i, s in enumerate((-1, 1)):
        c = s * .82
        K.begin(f'A_swing_{i + 1}', f.p(c, 0, H - .05))
        K.box(f, c - .25, c + .25, -.10, .10, H - L - .05, H - L, P(['sky_d', 'sun'][i]), .012, '')
        for a in (-.21, .21):
            K.tube([f.p(c + a, 0, H - .05), f.p(c + a, 0, H - L)], .012, 5, P('steel'), caps=False)
            K.box(f.at(c + a, 0, 0), -.022, .022, -.05, .05, H - .11, H - .02, P('steel'), 0, '')
        K.end()
        K.movers.append(dict(object=f'A_swing_{i + 1}', kind='turn', axis=[1, 0, 0], amount=14 if i else -11, seconds=2.6 if i else 2.4, on='loop'))
    K.solids.append(('poly', [f.p(a, b)[:2] for a, b in ((-2.05, -1.0), (-1.7, -1.0), (-1.7, 1.0), (-2.05, 1.0))], 0, G + 2.3))
    K.solids.append(('poly', [f.p(a, b)[:2] for a, b in ((1.7, -1.0), (2.05, -1.0), (2.05, 1.0), (1.7, 1.0))], 0, G + 2.3))
    for x_, y_ in ((-2.6, -1.8), (2.6, -1.8), (2.6, 1.8), (-2.6, 1.8)):   # 四角的软围桩
        K.lathe(up(*f.p(x_, y_)[:2]), [(.13, 0), (.13, .42), (.09, .50), (0, .53)], 10, P('mint'))
    K.hold()


def sandbox(K):
    x, y = 42.0, 36.6
    K.hold(x, y)
    p = rrect(x - 2.1, x + 2.1, y - 1.7, y + 1.7, .7, 5)
    cols = ['coral', 'sun', 'mint', 'sky']
    n = len(p)
    q = offset_poly(p, -.26)
    for i in range(n):
        j = (i + 1) % n
        m = P(cols[(i // 3) % 4])
        K.face([(*p[i], G), (*p[j], G), (*p[j], G + .26), (*p[i], G + .26)], m)
        a, b = lerp(p[i], q[i], .12), lerp(p[j], q[j], .12)
        K.face([(*p[i], G + .26), (*p[j], G + .26), (*b, G + .30), (*a, G + .30)], m)
        K.face([(*a, G + .30), (*b, G + .30), (*q[j], G + .30), (*q[i], G + .30)], m)
        K.face([(*q[i], G + .30), (*q[j], G + .30), (*q[j], G + .10), (*q[i], G + .10)], m)
    sd = Ground('M_Pave', lambda a, b: pave_uv('sand', street.tri_wave(a, 1.0), b))
    g = [(x + a, y + b) for a in (-1.3, -.45, .4, 1.25) for b in (-.95, 0., .95)]
    V, F = cdt([q], [], g)
    hh = lambda a, b: .16 + .16 * math.exp(-((a - x - .5) ** 2 + (b - y - .3) ** 2) * 1.6) + .04 * math.sin(a * 3) * math.cos(b * 2.3)
    e = .03
    for t in F[inside(q, V[F].mean(1))]:
        K.face([(*V[i], G + hh(*V[i])) for i in t], sd, [unit((-(hh(V[i][0] + e, V[i][1]) - hh(V[i][0] - e, V[i][1])) / (2 * e), -(hh(V[i][0], V[i][1] + e) - hh(V[i][0], V[i][1] - e)) / (2 * e), 1.)) for i in t])
    c = up(x + .5, y + .3, G + .30)                            # 沙堡、小桶、铲
    for a, b, s in ((0, 0, 1.), (.32, .10, .7), (-.28, .16, .7)):
        K.lathe(c.at(a, b, -.06), [(.17 * s, 0), (.13 * s, .24 * s), (.15 * s, .26 * s), (.15 * s, .30 * s), (0, .30 * s)], 8, P('sand_d'), smooth=False)
    zs = lambda a, b: G + hh(a, b)
    K.lathe(up(x - .9, y - .6, zs(x - .9, y - .6) - .025), [(.09, 0), (.13, .22), (.14, .22), (.115, .20), (0, .12)], 9, P('red'), smooth=False)
    K.tube([(x - 1.03, y - .6, zs(x - .9, y - .6) + .19), (x - .98, y - .6, zs(x - .9, y - .6) + .33), (x - .82, y - .6, zs(x - .9, y - .6) + .33), (x - .77, y - .6, zs(x - .9, y - .6) + .19)], .009, 4, P('white'), caps=False)
    K.bar((x - .56, y - .78, zs(x - .56, y - .78) + .012), (x - .14, y - .62, zs(x - .14, y - .62) + .016), .035, .03, P('sun'))
    K.box(up(x - .62, y - .80, zs(x - .62, y - .80) - .006, 21), -.13, .05, -.075, .075, 0, .024, P('sun'), .006, 'c-')
    K.solids.append(('poly', p[::1], 0, G + .30))
    K.hold()


def riders(K):
    """弹簧摇摇乐：小鸭、小兔"""
    for i, (x, y, deg) in enumerate(((49.6, 35.4, 25), (52.4, 36.8, -20))):
        K.hold(x, y)
        f = up(x, y, G, deg)
        K.lathe(f, [(.20, 0), (.20, .03), (.05, .05)], 10, P('steel'))
        for k in range(4):
            K.lathe(f, [(.075, .06 + k * .075), (.105, .095 + k * .075), (.075, .13 + k * .075)], 8, P('mgray'), smooth=False)
        c = P(['sun', 'pink'][i])
        g = f.at(0, 0, .38)
        prof = [(.0, -.02), (.17, .02), (.23, .14), (.20, .27), (.0, .34)]
        K.lathe(Frame(g.p(0, -.10, 0), g.A, g.B, g.C), prof, 10, c)
        K.lathe(Frame(g.p(0, .12, .02), g.A, g.B, g.C), prof, 10, c)
        K.lathe(g.at(0, .30, .24), [(0, 0), (.13, .05), (.165, .16), (.12, .27), (0, .32)], 10, c)
        if i == 0:
            K.lathe(Frame(g.p(0, .44, .38), mul(g.A, -1), g.C, g.B), [(.065, 0), (.045, .10), (0, .12)], 6, P('orange'))
        else:
            for s in (-1, 1):
                K.tube([g.p(s * .06, .28, .50), g.p(s * .09, .24, .68), g.p(s * .08, .20, .82)], .045, 6, c)
        for s in (-1, 1):
            K.lathe(Frame(g.p(s * .12, .40, .43), g.d(0, s, 0), g.C, g.d(s, 0, 0)), [(.025, 0), (0, .015)], 6, P('ink'))
        K.tube([g.p(-.20, .18, .40), g.p(.20, .18, .40)], .02, 6, P('red'))
        K.box(g, -.15, .15, -.20, .06, .30, .35, P('white'), .02, '')
        K.solids.append(('poly', circle(x, y, .34, 8), 0, G + .9))
    K.hold()


def climber(K):
    """攀爬半球"""
    x, y, R = 57.0, 40.0, 1.75
    K.hold(x, y)
    f = up(x, y)
    rings = [(1.0, 0.), (.86, .50), (.52, .86), (0, 1.0)]
    n = 8
    cols = ['coral', 'sun', 'sky_d', 'leaf']
    pt = lambda k, i: f.p(R * rings[k][0] * math.cos((i + .5 * (k % 2)) * math.tau / n), R * rings[k][0] * math.sin((i + .5 * (k % 2)) * math.tau / n), R * rings[k][1] * .92 + .02)
    for k in range(3):
        for i in range(n):
            if k < 2:
                K.tube([pt(k, i), pt(k + 1, i)], .024, 5, P(cols[k]), caps=False)
                K.tube([pt(k, i), pt(k + 1, i - 1 if k % 2 == 0 else i + 1)], .024, 5, P(cols[k]), caps=False)
            else:
                K.tube([pt(2, i), pt(3, 0)], .024, 5, P(cols[2]), caps=False)
            if k:
                K.tube([pt(k, i), pt(k, i + 1)], .024, 5, P(cols[3]), caps=False)
    K.lathe(f, [(.06, R * .92), (0, R * .92 + .07)], 8, P('white'))
    K.solids.append(('poly', circle(x, y, R + .05, 12), 0, G + 1.7))
    K.hold()


def marks(K):
    """软垫上的画线：黄圈粉圈的白边、鲸鱼岛外的浪线、小鱼海星、跳格子、一排跳跳丘、皮球"""
    cx, cy, r = PLAY
    K.hold(cx, cy)
    wh = P('paper')

    def flat(p, m, z=.0045):
        K.face([(x, y, G + z) for x, y in (p if area2(p) > 0 else p[::-1])], m)

    def line(p, m, w=.09, z=.0045):
        o = offset_poly(p, -w)
        n = len(p)
        for i in range(n):
            j = (i + 1) % n
            flat([p[i], p[j], o[j], o[i]], m, z)
    K.r = 1.
    line([(cx + 5.2 + 5.25 * math.cos(t) * (1 + .1 * math.sin(2 * t)), cy + 4.0 + 4.65 * math.sin(t)) for t in np.linspace(0, math.tau, 45)[:-1]], wh)
    line([(cx - 4.6 + 4.85 * math.cos(t), cy + 6.0 + 3.85 * math.sin(t) * (1 + .12 * math.sin(3 * t))) for t in np.linspace(0, math.tau, 45)[:-1]], wh)
    x0, y0, a = 44.6, 34.6, math.radians(28)                   # 跳格子
    c, s = math.cos(a), math.sin(a)
    q = lambda u, v: (x0 + u * c - v * s, y0 + u * s + v * c)
    cell = [(0, 0), (1, 0), (2, -.5), (2, .5), (3, 0), (4, -.5), (4, .5), (5, 0), (6, -.5), (6, .5), (7, 0)]
    for i, (u, v) in enumerate(cell):
        p = [q((u + e) * .56, (v + g) * .56 - .28) for e, g in ((.03, .03), (.97, .03), (.97, .97), (.03, .97))]
        flat(p, P(['sun', 'coral', 'mint', 'pink', 'paper'][i % 5]))
        line(p, wh, .045, .008)

    ix, iy = cx + 5.2, cy + 4.0                                # 鲸鱼岛外一圈圈的浪，两头收尖
    hop = [q(-.5, -1.2), q(4.9, -1.2), q(4.9, 1.2), q(-.5, 1.2)]
    for off, w, amp, fr, ph in ((1.15, .16, .16, 13, 0.), (2.35, .13, .20, 11, 1.2), (3.70, .11, .24, 11, 2.6), (5.20, .10, .26, 10, .4), (6.80, .09, .28, 9, 2.), (8.50, .09, .28, 9, 3.2)):
        T = np.linspace(0, math.tau, 181)
        pts = []
        for t in T:
            e = off + amp * math.sin(fr * t + ph)
            pts.append((ix + (5.0 * (1 + .1 * math.sin(2 * t)) + e) * math.cos(t), iy + (4.4 + e) * math.sin(t)))
        ok = []
        for x, y in pts:
            a = math.atan2(y - cy, x - cx)
            d = math.hypot((x - cx + 4.6) / 5.5, (y - cy - 6.0) / 4.5)
            in_ = math.hypot(x - cx, y - cy) < r * .955 * (1 + .08 * math.sin(3 * a + .4)) - .45
            u, v = (x - x0) * c + (y - y0) * s, -(x - x0) * s + (y - y0) * c
            ok.append(in_ and d > 1. and not (-.45 < u < 4.75 and -1.05 < v < 1.05))
        k = 0
        while k < len(ok):
            if not ok[k]:
                k += 1
                continue
            e = k
            while e + 1 < len(ok) and ok[e + 1]:
                e += 1
            m_ = e - k
            if m_ >= 10:
                for a in range(k, e):
                    wa, wb = (w * min(1., .12 + (g - k) / 5, .12 + (e - g) / 5) for g in (a, a + 1))
                    A, B = pts[a], pts[a + 1]
                    na, nb = (unit((p[0] - ix, p[1] - iy)) for p in (A, B))
                    flat([(A[0] - na[0] * wa / 2, A[1] - na[1] * wa / 2), (A[0] + na[0] * wa / 2, A[1] + na[1] * wa / 2), (B[0] + nb[0] * wb / 2, B[1] + nb[1] * wb / 2), (B[0] - nb[0] * wb / 2, B[1] - nb[1] * wb / 2)], wh)
            k = e + 1

    def fish(x, y, R, m, turn):
        """小鱼：身子、尾巴、白肚条、眼睛"""
        ca, sa = math.cos(turn), math.sin(turn)
        T_ = lambda a, b: (x + (a * ca - b * sa) * R, y + (a * sa + b * ca) * R)
        flat([T_(-.72, 0), T_(-1.25, .42), T_(-1.10, 0), T_(-1.25, -.42)][:2] + [T_(-1.10, 0)], m, .009)
        flat([T_(-.72, 0), T_(-1.10, 0), T_(-1.25, -.42)], m, .009)
        flat([T_(.9 * math.cos(t), .48 * math.sin(t)) for t in np.linspace(0, math.tau, 17)[:-1]], m, .012)
        for a in (-.28, .10):
            flat([T_(a, -.40), T_(a + .13, -.40), T_(a + .13, .40), T_(a, .40)], wh, .016)
        flat([T_(.56 + .09 * math.cos(t), .12 + .09 * math.sin(t)) for t in np.linspace(0, math.tau, 9)[:-1]], P('ink'), .016)

    def star(x, y, R, m, turn=0.):
        """海星：凹多边形，绕着中心一瓣一瓣铺"""
        p = [(x + R * (1. if i % 2 == 0 else .5) * math.cos(turn + math.pi * i / 5), y + R * (1. if i % 2 == 0 else .5) * math.sin(turn + math.pi * i / 5)) for i in range(10)]
        for i in range(10):
            flat([(x, y), p[i], p[(i + 1) % 10]], m, .009)
    for x, y, R, m, t in ((42.6, 40.6, .62, 'coral', .5), (50.6, 36.0, .56, 'sun', 2.7), (57.0, 36.6, .66, 'pink_d', .3), (45.6, 52.3, .50, 'sun', 3.3), (59.2, 40.0, .44, 'coral', 2.2)):
        fish(x, y, R, P(m), t)
    for x, y, R, m, t in ((50.4, 47.6, .40, 'coral', .3), (55.7, 43.2, .34, 'pink_d', 1.), (48.0, 40.4, .30, 'coral', .1), (54.6, 34.0, .36, 'sun', .5)):
        star(x, y, R, P(m), t)
    K.r = -1.
    for i in range(6):                                         # 跳跳丘
        t = math.radians(200 + i * 17)
        x, y, R = 50.0 + 5.4 * math.cos(t), 40.6 + 5.4 * math.sin(t) - 1.2, .30 + .05 * (i % 2)
        K.lathe(up(x, y), [(R * 1.12, 0), (R * 1.06, .035), (R, .05), (R * .80, .17), (R * .42, .25), (0, .27)], 12, P(['coral', 'sun', 'mint', 'pink', 'violet', 'sky_l'][i]), sharp=60)
    b = Frame((47.9, 46.8, G + .19), unit((.8, .3, .52)), unit(cross((-.5, .1, .86), unit((.8, .3, .52)))), unit(cross(unit((.8, .3, .52)), unit(cross((-.5, .1, .86), unit((.8, .3, .52)))))))
    for i in range(6):                                         # 六瓣皮球
        a0, a1 = math.tau * i / 6, math.tau * (i + 1) / 6
        m = P(['red', 'paper', 'sun', 'paper', 'sky_d', 'paper'][i])
        h = np.linspace(0, math.pi, 6)
        pt = lambda t, a: b.p(.2 * math.sin(t) * math.cos(a), .2 * math.sin(t) * math.sin(a), -.2 * math.cos(t))
        for u, v in zip(h[:-1], h[1:]):
            am = (a0 + a1) / 2
            for e, g in ((a0, am), (am, a1)):
                p = [pt(u, e), pt(u, g), pt(v, g), pt(v, e)]
                p = p[1:] if u < 1e-6 else p[:3] if v > math.pi - 1e-6 else p
                K.face(p, m, [unit(sub(w, b.o)) for w in p])
    K.hold()


def park(K):
    pergola(K)
    slide(K)
    swings(K)
    sandbox(K)
    riders(K)
    climber(K)
    marks(K)
    # 园名牌
    K.hold(19, 44)
    f = Fac(K, (18.9, 45.2), (18.9, 43.6))                     # 朝西
    for u in (.10, 1.50):
        f.box(u - .05, u + .05, 0, 1.75, -.05, .05, P('wood_d'), .012, skip='b-')
    K.b = .5
    f.board(.2, 1.4, .95, 1.55, -.02, sign('parksign'), 'wood', .05, .01, .05, back=True)
    K.b = 0.
    f.box(-.05, 1.65, 1.70, 1.76, -.16, .16, P('wood'), .012, skip='')
    K.solids.append(('wall', [(18.9, 45.2), (18.9, 43.6)], 0, G + 1.8, .16))
    for i in range(4):
        shrub(K, 18.95, 43.3 + i * .75, G, .42, 'daisy' if i % 2 else 'fl_pink', 2)
    r = rnd('park')
    P_ = K.prop
    P_('fountain_drink', 35.6, 38.4, 200)
    P_('bins', 36.8, 44.6, 180)
    for x, y, yaw in ((41.0, 45.6, 100), (40.0, 42.4, 90), (46.2, 53.4, 180), (56.2, 33.4, 320), (28.0, 58.6, 0), (62.0, 54.8, 200), (68.6, 40.0, 270), (38.4, 25.3, 0), (58.8, 23.6, 330)):
        P_('bench_wood', x, y, yaw)
    for x, y, id, s in ((21.5, 50.5, 'sakura_b', 1.1), (27.5, 66.6, 'sakura_a', 1.12), (39.6, 64.0, 'sakura_c', 1.05), (50.0, 62.5, 'sakura_a', 1.1), (60.0, 63.5, 'tree_green_b', 1.05), (68.0, 60.0, 'tree_green_a', 1.0),
                        (33.4, 51.2, 'tree_green_a', .95), (23.6, 31.0, 'sakura_c', 1.05), (24.0, 22.5, 'tree_green_b', 1.0), (38.6, 30.4, 'sakura_young', 1.1), (57.6, 28.6, 'sakura_b', 1.1), (68.4, 24.0, 'tree_green_a', 1.05), (63.6, 38.2, 'sakura_young', 1.1), (37.2, 20.6, 'tree_green_a', .9), (69.6, 50.0, 'tree_green_b', .95), (19.8, 66.0, 'sakura_a', 1.0)):
        P_(id, x, y, r.uniform(0, 360), G - .03, s)
    for x, y in ((19.6, 38.6), (36.6, 47.0), (44.8, 21.8), (24.4, 57.2), (63.4, 48.6), (35.0, 33.0)):
        P_('lamp_retro', x, y, r.choice([0, 90]))
    for x, y in ((21.0, 47.4), (23.2, 47.0), (33.8, 46.8), (31.0, 49.0), (29.4, 36.6), (34.6, 29.8), (43.0, 27.6), (52.0, 27.6), (61.4, 32.4), (39.4, 60.6), (45.8, 58.6), (55.0, 58.4), (28.4, 22.0), (62.0, 20.6)):
        P_('bush_round', x, y, r.uniform(0, 360), G, round(r.uniform(.9, 1.35), 2))
    for i in range(34):                                        # 草里的小花
        x, y = r.uniform(19, 70), r.uniform(20, 70)
        if clear(x, y, .8):
            P_(r.choice(['flowers_a', 'flowers_b', 'grass', 'grass']), x, y, r.uniform(0, 360), G, round(r.uniform(.8, 1.2), 2))
    hedge_row(K, (18.0, 20.0), (18.0, 37.2), .7, .75)
    hedge_row(K, (18.0, 46.4), (18.0, 57.8), .7, .75)
    hedge_row(K, (18.0, 62.2), (18.0, 69.6), .7, .75)
    hedge_row(K, (18.6, 18.3), (43.6, 18.3), .7, .85)
    hedge_row(K, (49.2, 18.3), (70.8, 18.3), .7, .85)
    meadow(K, 'park', 19, 70, 20, 70, 150)
    K.hold()


_PATHS = None


def clear(x, y, d):
    """离小路、游乐场、楼至少 d 米"""
    global _PATHS
    if _PATHS is None:
        _PATHS = [Line(p, h) for p, h in PARK_PATHS + LAWN_PATHS + FIELD_PATHS]
    if any(q.st(x, y)[0] < q.h + d for q in _PATHS):
        return False
    if math.hypot(x - PLAY[0], y - PLAY[1]) < PLAY[2] * 1.09 + d:
        return False
    for a, b, c, e in ((20, 32.5, 39, 43.6), (35, 46.4, 6.4, 16.4), (35.6, 46.9, -16.6, -6.6), (-39.2, -28, 6.4, 16.2), (-59.6, -48, 6.9, 16.6), (-37.6, -26.6, -16.2, -6.4), (-58.6, -47, -16.6, -6.9),
                       (-41.5, -32.5, -44.4, -33.6), (-41, -26.4, 51.2, 66.6), (-45.4, -25.6, 21.6, 42.4), (-61, -30, -68, -53)):
        if a - d < x < b + d and c - d < y < e + d:
            return False
    return True


def meadow(K, seed, x0, x1, y0, y1, n, big=False):
    """草地上的小草小花（片），避开路"""
    r = rnd('meadow', seed)
    k = 0
    while k < n:
        k += 1
        x, y = r.uniform(x0, x1), r.uniform(y0, y1)
        if not clear(x, y, .5):
            continue
        z = ground_z(x, y)
        q = r.random()
        pic, w, h = ('grass_a', .8, .36) if q < .34 else ('grass_b', .8, .36) if q < .62 else ('daisy', .5, .34) if q < .74 else ('clover', .5, .30) if q < .84 else ('dandy', .5, .34) if q < .93 else ('violet', .5, .30)
        for j in range(3 if q > .62 else 1):
            a, b = x + r.uniform(-.7, .7) * (j > 0), y + r.uniform(-.7, .7) * (j > 0)
            K.tuft(a, b, ground_z(a, b) - .02, w * r.uniform(.8, 1.15), h * r.uniform(.85, 1.2), leaf(pic), r.uniform(0, 90), 2, g=(0., .3))


# ------------------------------------------------------------------ 草坡
def blanket(K, x, y, deg, cols, w=2.0, d=1.6):
    f = green.lay(x, y, deg, .035)
    k, m = 6, 5
    for i in range(k):
        for j in range(m):
            a0, a1, b0, b1 = -w / 2 + w * i / k, -w / 2 + w * (i + 1) / k, -d / 2 + d * j / m, -d / 2 + d * (j + 1) / m
            K.face([f.p(a0, b0), f.p(a1, b0), f.p(a1, b1), f.p(a0, b1)], P(cols[0] if (i + j) % 2 else (cols[1] if i % 2 else cols[2])))
    e = rect(-w / 2, w / 2, -d / 2, d / 2)
    for a, b in zip(e, e[1:] + e[:1]):
        K.face([f.p(*a, -.04), f.p(*b, -.04), f.p(*b, 0), f.p(*a, 0)], P(cols[1]))
    return f


def picnic(K, f, k):
    basket(K, f.at(.45, .30, 0).turn(20), .42, .30, .22, 'cork')
    K.tube([f.p(.28, .24, .22), f.p(.34, .30, .42), f.p(.56, .40, .42), f.p(.62, .36, .22)], .014, 5, P('wood'), caps=False)
    for a, b in ((-.3, -.2), (.1, -.35), (-.45, .3)):
        K.lathe(f.at(a, b, 0), [(.10, 0), (.11, .012), (.05, .015)], 9, P('paper'), smooth=False)
        if k % 2:
            bun(K, f.at(a, b, .015), .045, .045, 'bread', None)
        else:
            K.prism(f.at(a, b, .015).turn(40 * a * 10), [(-.05, -.04), (.05, -.04), (0, .05)], 0, .04, P('paper'), 0)
    K.lathe(f.at(.05, .25, 0), [(.045, 0), (.045, .20), (.03, .23), (.03, .28), (0, .29)], 9, P(['sky_d', 'coral', 'leaf'][k % 3]))
    for a, b in ((.18, .1), (-.1, .05)):
        K.lathe(f.at(a, b, 0), [(.025, 0), (.034, .07), (.028, .065), (0, .06)], 7, P('white'), smooth=False)


def lawn(K):
    K.hold(46, -47)
    pr = K.prop
    r = rnd('lawn')
    tx, ty = green.TREE
    pr('sakura_c', tx, ty, 40, ground_z(tx, ty) - .05, 1.42)   # 坡顶大樱花
    for i in range(14):                                        # 树下的落花
        a, d = r.uniform(0, math.tau), r.uniform(.8, 4.8)
        x, y, s = tx + math.cos(a) * d, ty + math.sin(a) * d, r.uniform(1.1, 1.5)
        f = green.lay(x, y, r.uniform(0, 360), .05 + .004 * (i % 4))
        K.r = 1.
        K.face([f.p(-s, -s), f.p(s, -s), f.p(s, s), f.p(-s, s)], leaf('drift_a' if i % 2 else 'drift_b'), [f.C] * 4)
        K.r = -1.
    for i, (x, y, d, c) in enumerate(((43.4, -50.6, 15, ('white', 'coral', 'sakura')), (51.6, -50.4, -30, ('white', 'sky_d', 'sky_l')), (41.8, -43.0, 60, ('cream', 'leaf', 'mint')), (53.0, -41.4, 100, ('white', 'wheat', 'wheat_l')))):
        K.hold(x, y)
        picnic(K, blanket(K, x, y, d, c), i)
    K.hold()
    for x, y, id, s in ((21.0, -26.5, 'sakura_b', 1.0), (28.2, -28.6, 'tree_green_a', 1.0), (34.0, -26.0, 'sakura_young', 1.15), (58.6, -27.6, 'sakura_a', 1.1), (65.6, -23.0, 'tree_green_b', 1.05), (69.6, -33.0, 'tree_green_a', 1.),
                        (69.2, -66.4, 'tree_green_b', 1.05), (61.4, -66.0, 'sakura_b', 1.05), (30.0, -63.4, 'sakura_c', 1.0), (19.4, -67.4, 'tree_green_a', .95), (26.2, -50.0, 'sakura_young', 1.1), (42.0, -66.0, 'tree_green_a', .9), (64.6, -47.0, 'sakura_young', 1.15), (18.9, -49.4, 'tree_green_b', .9)):
        pr(id, x, y, r.uniform(0, 360), ground_z(x, y) - .03, s)
    for x, y, yaw in ((23.9, -40.0, 90), (33.6, -23.2, 180), (54.0, -25.6, 210), (66.6, -52.0, 270), (50.8, -67.8, 0), (24.5, -28.4, 80)):
        pr('bench_wood', x, y, yaw, ground_z(x, y))
    for x, y in ((23.6, -24.0), (23.9, -46.8), (40.0, -22.0), (66.6, -58.0), (52.4, -14.0), (35.8, -67.6)):
        pr('lamp_retro', x, y, r.choice([0, 90]))
    pr('bins', 26.8, -23.4, 180)
    for x, y in ((27.6, -36.6), (29.0, -57.4), (62.0, -35.4), (57.8, -61.8), (36.0, -31.0), (20.0, -38.0), (20.2, -57.0), (57.6, -31.4), (45.2, -23.2)):
        pr('bush_round', x, y, r.uniform(0, 360), ground_z(x, y), round(r.uniform(.9, 1.4), 2))
    for i in range(30):
        x, y = r.uniform(19, 70), r.uniform(-70, -20)
        if clear(x, y, .8):
            pr(r.choice(['flowers_a', 'flowers_b', 'grass']), x, y, r.uniform(0, 360), ground_z(x, y), round(r.uniform(.8, 1.2), 2))
    hedge_row(K, (18.0, -37.4), (18.0, -23.8), .7, .7)
    hedge_row(K, (18.0, -58.6), (18.0, -45.2), .7, .7)
    hedge_row(K, (18.6, -18.3), (47.6, -18.3), .7, .85)
    hedge_row(K, (53.0, -18.3), (70.8, -18.3), .7, .85)
    meadow(K, 'lawn', 19, 70, -70, -20, 230)
    green.knoll(K)
    # 风筝挂在小树上
    K.hold(26, -50)
    f = Frame((26.9, -50.3, G + 3.55), unit((.7, .5, .1)), unit((-.2, .1, .97)), unit(cross(unit((.7, .5, .1)), unit((-.2, .1, .97)))))
    q = [(0, -.55), (.38, .1), (0, .40), (-.38, .1)]
    for i, c in enumerate(('coral', 'sun', 'sky_d', 'mint')):
        K.dface([f.p(0, .1), f.p(*q[i]), f.p(*q[(i + 1) % 4])], P(c), .012)
    pts = [f.p(0, -.55), f.p(.05, -.9, .06), f.p(-.08, -1.25, .10), f.p(.06, -1.6, .02)]
    K.tube(pts, .008, 4, P('white'), caps=False)
    K.hold()


# ------------------------------------------------------------------ 西边的田
def fields(K):
    r = rnd('field')
    K.hold(-45, -60)
    for i in range(6):                                         # 郁金香田
        y = -66.6 + i * 2.5
        pic = ['tu_pink', 'tu_wht', 'tu_red', 'tu_yel', 'tu_pink', 'tu_wht'][i]
        n = 34
        for j in range(n):
            x = -60.2 + 29.4 * (j + .5) / n
            K.tuft(x, y + r.uniform(-.08, .08), G - .02, 1.04, r.uniform(.52, .62), leaf(pic), 45 + r.uniform(-12, 12), 2, g=(0., .3), splay=.24)
    greenhouse(K)
    for x0, x1, y0, y1 in WHEAT:
        K.hold((x0 + x1) / 2, (y0 + y1) / 2)
        green.wheat(K, x0 + .2, x1 - .2, y0 + .2, y1 - .2, 1.12 if x0 > -50 else 1.4)
    x0, x1, y0, y1 = WHEAT[1]
    green.rails(K, [(x0 - .4, y0 - .5), (x1 + .4, y0 - .5), (x1 + .4, y1 + .5), (x0 - .4, y1 + .5), (x0 - .4, y0 - .5)])
    K.hold(-47, 58)
    for x, y, a in ((-46.6, 57.0, 12), (-46.4, 58.6, -8), (-48.4, 63.2, 75)):
        green.bale(K, x, y, a)
    green.gazebo(K)
    K.hold(-34, 59)
    scarecrow(K, -33.6, 58.8)
    picket(K, [(-41.0, 51.0), (-26.3, 51.0), (-26.3, 66.8), (-41.0, 66.8)], c='wood_l', step=.34)
    K.solids.append(('wall', [(-41.0, 66.8), (-41.0, 51.0)], 0, G + 1., .1))
    for i, (a, b) in enumerate(((24.0, 'lettuce'), (27.4, 'fern'), (30.8, 'lettuce'), (34.2, 'fl_warm'), (37.6, 'hydr'))):    # 菜畦
        for x0 in (-39.6, -32.9):
            K.hold(x0 + 3, a)
            p = rrect(x0, x0 + 5.6, a, a + 1.9, .12, 1)
            curbbed(K, p, .30, .09, 'plank')
            k = b if x0 < -36 else ['fern', 'lettuce', 'tu_yel', 'lettuce', 'daisy'][i]
            for u in range(7):
                for v in range(2):
                    K.tuft(x0 + .5 + u * .77, a + .52 + v * .86, G + .23, .80, .42 if k in ('lettuce', 'fern', 'fl_warm', 'daisy') else .58, leaf(k), r.uniform(20, 70), 2, g=(0., .25), splay=.16)
    shed(K)
    P_ = K.prop
    for x, y, id, s in ((-65.0, 30.0, 'tree_green_a', 1.05), (-54.0, 24.0, 'tree_green_b', 1.0), (-62.0, 40.0, 'sakura_a', 1.05), (-50.0, 38.6, 'sakura_young', 1.1), (-67.0, 20.6, 'tree_green_b', .95), (-46.8, 52.6, 'sakura_c', 1.05), (-46.8, 67.6, 'tree_green_b', 1.0), (-23.8, 25.6, 'tree_green_a', .85), (-23.8, 37.6, 'tree_green_b', .85),
                        (-65.0, -28.0, 'sakura_b', 1.08), (-52.0, -21.6, 'tree_green_a', 1.0), (-67.2, -38.6, 'tree_green_b', 1.05), (-61.6, -38.8, 'sakura_b', 1.0), (-49.0, -33.0, 'sakura_young', 1.1), (-28.6, -25.0, 'sakura_c', 1.05), (-35.0, -24.0, 'tree_green_a', .9), (-28.0, -38.0, 'tree_green_b', .9), (-67.4, -52.0, 'sakura_a', 1.0), (-66.6, -64.0, 'tree_green_a', 1.0), (-26.4, -60.0, 'tree_green_b', .9),
                        (-64.6, 11.8, 'sakura_young', 1.2), (-66.0, -11.6, 'sakura_young', 1.2), (-44.6 - .8, 20.4, 'sakura_young', 1.1), (52.4, 11.6, 'tree_green_a', .95), (64.4, 12.6, 'sakura_a', 1.05), (58.8, -11.6, 'sakura_c', 1.05), (67.6, -12.6, 'tree_green_b', .95)):
        P_(id, x, y, r.uniform(0, 360), G - .03, s)
    for x, y, yaw in ((-50.5, 47.6, 180), (-60.0, -47.8, 0), (-44.8, 26.0, 270)):
        P_('bench_wood', x, y, yaw)
    for x, y in ((-24.6, 43.0), (-40.0, 47.4), (-58.0, 43.0), (-25.4, -43.0), (-47.6, -43.0), (-62.0, -47.0), (-40.4, 19.6), (-41.2, -20.6)):
        P_('lamp_retro', x, y, r.choice([0, 90]))
    P_('crates', -31.2, 21.6, 10)
    P_('crates', -29.8, 50.2, 0)
    P_('boxes', -42.4 + 2.6, -33.2 + .6, 5)
    meadow(K, 'nw', -71, -24, 18, 70, 150)
    meadow(K, 'sw', -71, -24, -70, -18, 150)
    K.hold()


def greenhouse(K):
    """玻璃花房"""
    x0, x1, y0, y1 = -40.8, -33.2, -43.0, -34.4
    K.hold(-37, -39)
    F, foot = {}, None
    from town import sides
    F, foot = sides(K, x0, x1, y0, y1)
    w, g = P('white'), One('M_Glass')
    H, pk = 2.3, 3.9
    for k, f in F.items():
        L = f.L
        door = (3.2, 4.4) if k == 'N' else None
        for a, b in ([(0, door[0]), (door[1], L)] if door else [(0, L)]):
            f.box(a, b, 0, .52, -.10, .04, W('brick'), 0, skip='c-')
            f.box(a, b, .52, .58, -.12, .07, w, 0, skip='c-')
        n = max(4, int(round(L / 1.25)))
        for i in range(n + 1):
            u = L * i / n
            f.box(u - .025, u + .025, .58, H, -.05, .0, w, 0, skip='b- b+ c-')
        f.box(0, L, H - .05, H + .05, -.06, .03, w, 0, skip='c-')
        f.box(0, L, 1.45, 1.49, -.045, .005, w, 0, skip='c- a- a+')
        K.face([f.p(0, .58, -.02), f.p(L, .58, -.02), f.p(L, H, -.02), f.p(0, H, -.02)], g)
        if k in 'SN':
            K.face([f.p(0, H, -.02), f.p(L, H, -.02), f.p(L / 2, pk, -.02)], g)
            for s in (-1, 1):
                K.bar(f.p(L / 2 + s * L / 2, H, 0), f.p(L / 2, pk, 0), .06, .08, w)
            f.box(L / 2 - .025, L / 2 + .025, H, pk, -.05, 0, w, 0, skip='c-')
        if door:
            for u in door:
                f.box(u - .04, u + .04, 0, H, -.06, .03, w, 0, skip='c-')
            f.box(door[0], door[1], 0, .5, -.05, -.02, w, 0, skip='c-')
            mid = (door[0] + door[1]) / 2
            for a, b in ((door[0] + .04, door[0] + .10), (mid - .06, mid - .005), (mid + .005, mid + .06), (door[1] - .10, door[1] - .04)):
                f.box(a, b, .50, H - .05, -.05, .0, w, 0, skip='c- b- b+')
            f.box(door[0] + .10, door[1] - .10, .98, 1.05, -.048, -.004, w, 0, skip='c- a- a+')
            for a in (mid - .045, mid + .025):
                f.box(a, a + .02, 1.12, 1.34, -.005, .045, P('brass'), 0)
    xm = (x0 + x1) / 2
    n = 7
    for s in (-1, 1):
        a = x0 if s < 0 else x1
        q = [(a, y0, G + H), (a, y1, G + H), (xm, y1, G + pk), (xm, y0, G + pk)]
        K.face(q if newell(q)[2] > 0 else q[::-1], g)
        for i in range(n + 1):
            y = y0 + (y1 - y0) * i / n
            K.bar((a, y, G + H), (xm, y, G + pk), .045, .05, w, 0, 'a- a+')
        K.bar(((a + xm) / 2, y0, G + (H + pk) / 2), ((a + xm) / 2, y1, G + (H + pk) / 2), .04, .04, w, 0, 'a- a+')
    K.bar((xm, y0 - .1, G + pk + .03), (xm, y1 + .1, G + pk + .03), .08, .10, w)
    r = rnd('gh')
    for x in (x0 + 1.0, x1 - 1.0):                             # 花架
        K.box(Frame((0, 0, 0)), x - .55, x + .55, y0 + .5, y1 - .6, G + .72, G + .78, P('oak'), 0, '')
        for y in np.linspace(y0 + .8, y1 - .9, 4):
            K.box(up(x, y), -.45, .45, -.03, .03, 0, .72, P('wood'), 0, 'c- c+')
        for i in range(8):
            bucket(K, x + r.uniform(-.2, .2), y0 + .95 + i * .92, G + .78, r.randrange(30), .85)
    K.solids.append(('poly', foot, 0, G + 3.2))
    K.hold()


def scarecrow(K, x, y):
    K.hold(x, y)
    f = up(x, y, G, 150)
    K.tube([f.p(0, 0, 0), f.p(0, 0, 1.75)], .04, 6, P('wood'))
    K.tube([f.p(-.78, 0, 1.32), f.p(.78, 0, 1.36)], .032, 6, P('wood'))
    K.lathe(f, [(.30, .78), (.24, 1.05), (.17, 1.42), (.08, 1.50)], 9, P('denim'))
    for s in (-1, 1):
        K.tube([f.p(s * .12, 0, 1.36), f.p(s * .62, 0, 1.34)], .085, 7, P('denim'), r1=.10)
        K.lathe(Frame(f.p(s * .62, 0, 1.34), f.d(0, s, 0), f.C, f.d(s, 0, 0)), [(.07, 0), (.10, .14), (0, .12)], 7, P('wheat'), smooth=False)
    K.lathe(f, [(0, 1.50), (.12, 1.54), (.155, 1.66), (.12, 1.80), (0, 1.84)], 10, P('cream'))
    K.lathe(f, [(.10, 1.775), (.34, 1.77), (.33, 1.79), (.15, 1.83), (.12, 1.98), (0, 2.03)], 12, P('wheat_d'))
    K.lathe(f, [(.160, 1.825), (.150, 1.87)], 10, P('red'))
    for s in (-1, 1):
        K.lathe(Frame(f.p(s * .055, -.143, 1.70), f.d(1, 0, 0), f.C, f.d(0, -1, 0)), [(.018, 0), (0, .012)], 6, P('ink'))
    K.bar(f.p(-.05, -.145, 1.62), f.p(.05, -.145, 1.62), .012, .012, P('red'))
    q = [f.p(-.20, -.16, 1.44), f.p(.20, -.16, 1.44), f.p(.02, -.22, 1.14)]
    K.dface(q[::-1], P('red'), .012)
    K.hold()


def shed(K):
    """工具棚"""
    from town import sides
    x0, x1, y0, y1 = -31.6, -28.2, 17.6, 20.2
    K.hold(-30, 19)
    F, foot = sides(K, x0, x1, y0, y1)
    N, S = F['N'], F['S']
    N.door(1.1, .05, 1.1, 1.95, leafc='wood', trim='wood_l', glass=0, step=False, hood=False, lamp=False, number=False, knob='iron')
    F['W'].win(.7, .9, 1.1, .8, i=2, trim='wood_l')
    for k, f in F.items():
        f.wall(0, 2.3, W('siding'), rm=P('wood_l'), lines=[]) if k in 'EW' else f.wall(0, 2.3, W('siding'), poly=[(0, 0), (3.4, 0), (3.4, 2.28), (1.7, 3.25), (0, 2.28)], rm=P('wood_l'), lines=[])
        f.box(-.03, f.L + .03 if k != 'N' else 1.0, 0, .14, 0, .04, P('stone_d'), 0, skip='c- b-')
    for i in range(4):
        corner(K, foot, i, 0, 2.24, .10, .03, P('wood_l'))
    roof(K, foot, G + 2.3, .58, 'red', over=.30, rake=.25, gables={0, 2}, trim='wood_l', gutter=False)
    apron(K, foot, .30, skip=())
    K.solids.append(('poly', foot, 0, G + 3.2))
    f = up(-27.7, 19.6)                                        # 雨水桶
    K.lathe(f, [(.28, 0), (.33, .35), (.33, .55), (.28, .88), (.25, .88), (.24, .80), (0, .80)], 12, P('wood'), sharp=40)
    for z in (.16, .72):
        K.lathe(f, [(.295, z), (.314, z), (.314, z + .05), (.295, z + .05)], 12, P('iron'))
    K.solids.append(('poly', circle(-27.7, 19.6, .33, 8), 0, G + .9))
    for i, (a, c) in enumerate(((.0, 'wood_l'), (.22, 'wood_l'), (.42, 'wood_l'))):      # 靠墙的农具
        p, q = N.p(2.55 + a, .02, .22), N.p(2.6 + a, 1.45, .05)
        K.tube([p, q], .016, 5, P(c))
        K.box(Frame(p, N.f.A, N.f.B, N.f.C), -.09, .09, 0, .22 if i != 1 else .06, -.01, .01, P('steel'), 0, '')
    K.hold()


# ------------------------------------------------------------------ 口袋花园、前院
def pocket(K):
    """横街南侧的口袋花园：贩卖机、电话亭、布告栏，中间空出信标的位置"""
    K.hold(-17, -11)
    pr = K.prop
    pr('vending_a', -22.75, -14.6, 90)
    pr('vending_b', -22.75, -13.2, 90)
    pr('bins', -22.8, -11.7, 90)
    pr('phone_booth', -22.6, -5.2, 90)
    pr('mailbox', -14.7, -7.0, 40)
    pr('notice_board', -19.6, -17.2, 0)
    pr('sakura_young', -21.6, -8.6, 30, G, 1.15)
    pr('bench_stone', -20.0, -10.8, 60)
    pr('bench_stone', -14.2, -12.6, 330)
    pr('bike_rack', -14.6, -17.0, 0)
    for i, (id, x) in enumerate((('bike_a', -15.4), ('bike_b', -14.5), ('bike_a', -13.7))):
        pr(id, x, -16.7, 180 if i == 1 else 0)
    p = [(-23.2, -18.0), (-12.3, -18.0), (-12.3, -18.45), (-23.2, -18.45)]
    curbbed(K, rrect(-23.3, -12.0, -19.5, -18.2, .2), .36, .14)
    flowers(K, -22.9, -12.4, -19.3, -18.4, G + .31, ['fl_pink', 'hydr', 'rose', 'fl_mix'], 'pocket', .68, .95, .55)
    curbbed(K, rrect(-24.2, -23.5, -18.0, -5.9, .2), .36, .14)
    flowers(K, -24.05, -23.65, -17.8, -6.1, G + .31, ['bush_a', 'hydr', 'bush_b'], 'pocket2', .7, .9, .8)
    q = sector(-17.4, -8.6, 2.75, 3.65, 200, 320, 9)           # 弧形花坛围着信标位
    curbbed(K, q, .40, .14)
    r = rnd('pk')
    for i in range(11):
        a = math.radians(204 + 112 * i / 10)
        K.tuft(-17.4 + math.cos(a) * 3.2, -8.6 + math.sin(a) * 3.2, G + .33, .8, .55, leaf(['tu_wht', 'tu_pink', 'violet'][i % 3]), math.degrees(a) + 45, 2, g=(0., .25))
    K.ring(circle(-17.4, -8.6, 1.0, 28), [(.0, G + .004), (-.10, G + .006)], P('term'))      # 信标位的地面圈
    K.ring(circle(-17.4, -8.6, .55, 28), [(.0, G + .004), (-.05, G + .006)], P('term'))
    K.hold()


def frontyard(K, F, door, dep=1.05, kinds=('hydr', 'fl_pink'), h=.20):
    """贴着门面的一条矮花坛，门口断开"""
    segs = [(0.15, door[0] - .35), (door[1] + .35, F.L - .15)]
    r = rnd('fy', F.a[0], F.a[1])
    for a, b in segs:
        if b - a < .8:
            continue
        q = [F.p(a, 0, .46)[:2], F.p(a, 0, .46 + dep)[:2], F.p(b, 0, .46 + dep)[:2], F.p(b, 0, .46)[:2]]
        q = q if area2(q) > 0 else q[::-1]
        c = [sum(p[0] for p in q) / 4, sum(p[1] for p in q) / 4]
        K.hold(*c)
        curbbed(K, q, h, .10)
        n = max(1, int(round((b - a - .3) / .66)))
        for i in range(n):
            u = a + .15 + (b - a - .3) * (i + .5) / n
            k = kinds[i % len(kinds)]
            big = k in ('hydr', 'rose', 'bush_a', 'bush_b')
            p = F.p(u, 0, .46 + dep * (.36 if big else .60))
            K.tuft(p[0], p[1], G + h - .06, .86 if big else .95, .62 if big else .42, leaf(k), r.uniform(20, 70), 2, g=(0., .22))
            if big:
                p = F.p(u + .3, 0, .46 + dep * .80)
                K.tuft(p[0], p[1], G + h - .06, .55, .30, leaf(r.choice(['daisy', 'violet', 'clover'])), r.uniform(0, 90), 2, g=(0., .25))
    K.hold()


def yards(K):
    """大道西侧四栋住宅贴街的花坛，横街两侧住宅的小院"""
    E = lambda x, y0, y1: Fac(K, (x, y0), (x, y1))
    frontyard(K, E(-12.0, -42.4, -32.8), (7.3, 8.5), 1.0, ('rose', 'fl_warm'))
    frontyard(K, E(-11.8, -30.2, -20.6), (.9, 2.2), .85, ('fl_pink', 'hydr'))
    frontyard(K, E(-11.9, 20.4, 30.0), (4.2, 5.5), .95, ('hydr', 'fl_blue'))
    frontyard(K, E(-12.1, 32.6, 42.2), (7.2, 8.5), 1.1, ('rose', 'fl_pink'))
    pr = K.prop
    pr('bike_b', -11.0, -31.5, 90)
    pr('pots', -10.95, 31.3, 90)
    r = rnd('yards')
    for i, (x0, x1, y0, s, dx) in enumerate(((-39.6, -27.6, 7.0, 1, -33.6), (-60.0, -47.4, 7.5, 1, -57.3), (-38.0, -26.2, -7.0, -1, -28.9), (-59.0, -46.8, -7.5, -1, -53.2), (34.6, 46.6, 7.0, 1, 43.7), (35.2, 47.2, -7.2, -1, 41.2))):
        ye = s * 4.15
        K.hold((x0 + x1) / 2, ye)
        c = ['white', 'wheat_l', 'white', 'wood_l', 'white', 'sky_l'][i]
        picket(K, [(x0, ye), (dx - .75, ye)], c=c)
        picket(K, [(dx + .75, ye), (x1, ye)], c=c)
        for sx in (-.75, .75):
            f = up(dx + sx, ye)
            K.box(f, -.09, .09, -.09, .09, 0, 1.08, P(c), .012, 'c-')
            K.lathe(f, [(.07, 1.08), (.09, 1.15), (0, 1.24)], 8, P('brass'))
        n = int((x1 - x0) / 1.5)
        for k in range(n):
            x = x0 + .7 + (x1 - x0 - 1.4) * k / max(1, n - 1)
            if abs(x - dx) < 1.25:
                continue
            K.tuft(x, ye + s * .55, G - .02, .9, r.uniform(.45, .62), leaf(r.choice(['rose', 'hydr', 'fl_mix', 'tu_pink', 'fl_warm'])), r.uniform(20, 70), 2, g=(0., .25))
        for x in (x0, x1):
            hedge_row(K, (x, s * 4.5), (x, s * (abs(y0) + 3.5)), .6, 1.05)
        f = up(dx + .95, ye - s * .02)                         # 信箱
        K.box(f, -.03, .03, -.03, .03, 0, 1.0, P('iron'), 0, 'c-')
        K.box(f, -.14, .14, -.17, .17, 1.0, 1.20, P(['red', 'sky_d', 'leaf_d', 'coral', 'pink_d', 'sun'][i]), .03, '')
    pr('bike_a', -36.8, 5.6, 70)
    pr('pots', -31.8, 6.3, 0)
    pr('pots', -30.8, -6.2, 180)
    pr('bike_a', 38.2, -5.7, 100)
    pr('pots', 41.6, 6.3, 0)
    for x, y, yaw in ((-24.9, 4.4, 180), (-46.0, 4.5, 180), (-45.6, -4.5, 0), (33.4, 4.5, 180), (33.6, -4.5, 0), (62.0, 4.6, 180), (62.0, -4.6, 0), (-66.0, 4.6, 180), (-66.0, -4.6, 0)):
        pr('lamp_retro', x, y, 90)
    for x, y, yaw in ((55.6, 4.7, 180), (56.4, -4.7, 0), (-63.0, 4.7, 180), (-24.8, -4.7 + .0, 0)):
        pr('bench_wood', x, y, yaw)
    for x, y in ((49.0, 5.2), (59.6, 5.4), (66.0, 5.6), (48.8, -5.4), (60.4, -5.4), (66.4, -5.2), (-62.6, -5.4), (-68.6, 5.4), (-69.0, -5.4)):
        pr(r.choice(['bush_round', 'flowers_a', 'flowers_b']), x, y, r.uniform(0, 360), G, 1.2)
    meadow(K, 'e1', 47.5, 70, 6, 17.4, 40)
    meadow(K, 'e2', 47.5, 70, -17.4, -6, 40)
    meadow(K, 'w1', -70, -61, 6, 17, 16)
    meadow(K, 'w2', -70, -60, -17, -6, 16)
    K.hold()
