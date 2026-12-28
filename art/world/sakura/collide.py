"""碰撞体 C_static（≤8000 面）和远景简模（≤6000 面）。"""
from town import *
from plan import *


class Tris:
    """只有位置的三角面堆"""
    def __init__(s): s.p = []

    def face(s, q):
        for i in range(1, len(q) - 1):
            t = (q[0], q[i], q[i + 1])
            n = cross(sub(t[1], t[0]), sub(t[2], t[0]))
            if dot(n, n) > 1e-10:
                s.p.append(t)

    def poly(s, p, z0, z1, cap=True):
        p = p if area2(p) > 0 else p[::-1]
        for a, b in zip(p, p[1:] + p[:1]):
            s.face([(*a, z0), (*b, z0), (*b, z1), (*a, z1)])
        if not cap:
            return
        if is_convex(p):
            s.face([(*a, z1) for a in p])
        else:
            V, F = cdt([p])
            for t in F[inside(p, V[F].mean(1))]:
                s.face([(*V[i], z1) for i in t])

    def wall(s, pts, z0, z1, t):
        pts = [q for i, q in enumerate(pts) if not i or math.dist(q, pts[i - 1]) > 1e-4]
        q = simplify(pts, .02)
        a, b = offset_line(q, t / 2), offset_line(q, -t / 2)
        s.poly(b + a[::-1], z0, z1, cap=False)
        for i in range(len(q) - 1):
            f = [(*a[i], z1), (*b[i], z1), (*b[i + 1], z1), (*a[i + 1], z1)]
            s.face(f if newell(f)[2] > 0 else f[::-1])


def simplify(p, e):
    """去掉偏离不到 e 的中间点"""
    if len(p) < 3:
        return list(p)
    a, b = p[0], p[-1]
    L = math.dist(a, b)
    if L < 1e-6:
        k = max(range(len(p)), key=lambda i: math.dist(a, p[i]))
        return simplify(p[:k + 1], e)[:-1] + simplify(p[k:], e)
    d = [abs((q[0] - a[0]) * (b[1] - a[1]) - (q[1] - a[1]) * (b[0] - a[0])) / L for q in p]
    k = max(range(len(p)), key=lambda i: d[i])
    if d[k] <= e:
        return [a, b]
    return simplify(p[:k + 1], e)[:-1] + simplify(p[k:], e)


def offset_line(p, d):
    out = []
    n = len(p)
    for i in range(n):
        e0 = unit((p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1])) if i else None
        e1 = unit((p[i + 1][0] - p[i][0], p[i + 1][1] - p[i][1])) if i < n - 1 else None
        e0, e1 = e0 or e1, e1 or e0
        a, b = (e0[1], -e0[0]), (e1[1], -e1[0])
        k = d / max(.3, 1 + a[0] * b[0] + a[1] * b[1])
        out.append((p[i][0] + (a[0] + b[0]) * k, p[i][1] + (a[1] + b[1]) * k))
    return out


OFF = 2.2                                                      # 渠壁碰撞面离中心线


def static(K):
    C = Tris()
    ys = [y for y in canal_ys()]
    keep = {-YB, YB, *STEPS_W, *STEPS_E}
    ys = [y for i, y in enumerate(ys) if abs(y) <= 18 or y in keep or i in (0, len(ys) - 1)]
    canal_ = [cp(y, OFF) for y in ys] + [cp(y, -OFF) for y in ys[::-1]]
    sw, se = rect(5.2, 7.25, *STEPS_W), rect(11.35, 13.4, *STEPS_E)
    hx, hy, hr, hh = HILL
    segs, pts = [], [(hx, hy)]
    for k, n in ((1., 40), (.82, 32), (.62, 26), (.42, 18), (.22, 10)):
        c = circle(hx, hy, hr * k, n)
        segs += list(zip(c, c[1:] + c[:1]))
    V, F = cdt([rect(-E_, E_, -E_, E_), canal_, sw, se], segs, pts)
    c = V[F].mean(1)
    ok = ~(inside(canal_, c) | inside(sw, c) | inside(se, c))
    for t in F[ok]:
        C.face([(*V[i], ground_z(*V[i])) for i in t])
    for sd in (-1, 1):                                         # 渠壁、渠底
        for a, b in zip(ys[:-1], ys[1:]):
            m = (a + b) / 2
            if (sd < 0 and STEPS_W[0] < m < STEPS_W[1]) or (sd > 0 and STEPS_E[0] < m < STEPS_E[1]):
                continue
            q = [(*cp(a, sd * OFF), BED), (*cp(b, sd * OFF), BED), (*cp(b, sd * OFF), G), (*cp(a, sd * OFF), G)]
            C.face(q[::-1] if sd < 0 else q)
    for a, b in zip(ys[:-1], ys[1:]):
        C.face([(*cp(a, -OFF), BED), (*cp(a, OFF), BED), (*cp(b, OFF), BED), (*cp(b, -OFF), BED)])
    for s in (-1, 1):                                          # 暗渠口
        q = [(*cp(s * YB, -OFF), BED), (*cp(s * YB, OFF), BED), (*cp(s * YB, OFF), G), (*cp(s * YB, -OFF), G)]
        C.face(q if s > 0 else q[::-1])
    for k in K.solids:
        if k[0] == 'poly':
            p = simplify(list(k[1]) + [k[1][0]], .03)[:-1]
            if len(p) >= 3:
                C.poly(p, max(0., k[2]), k[3])
        elif k[0] == 'wall':
            C.wall(k[1], k[2], k[3], k[4])
        else:
            q = [tuple(v) for v in k[1]]
            C.face(q if newell(q)[2] > 0 else q[::-1])
    return np.array(C.p, np.float64)


# ------------------------------------------------------------------ 简模
def far(K):
    """远看：分区地面、水面、桥、带窗和招牌的楼体、绿篱、几件大设施"""
    import park
    D = Sink()
    D.r = 1.
    Z = [(rect(-E_, E_, -E_, E_), None)]
    av = Paint('stone_l')
    ys = [y for y in canal_ys() if abs(y) <= 18 and round(abs(y) * 2) % 6 == 0 or abs(y) == YB]
    can = [cp(y, 2.45) for y in ys] + [cp(y, -2.45) for y in ys[::-1]]
    Zc = [(rect(-SW, -ST, -E_, E_), P('stone')), (rect(-ST, ST, -E_, E_), P('stone_l')), (rect(-AV, AV, -E_, E_), 'avenue'), ([(ST, -E_)] + [cp(y, -2.3) for y in ys] + [(ST, E_)], P('stone_l')),
          ([cp(y, 7.3) for y in ys] + [cp(y, 2.3) for y in ys[::-1]], P('sand_d')), (rect(-E_, -8, -CROSS, CROSS), P('stone')), (rect(17.6, E_, -CROSS, CROSS), P('stone')), (circle(0, 0, PLAZA, 24), P('stone_l'))]
    for s in (-1, 1):
        q = [(ST, s * YB), (17.6, s * YB), (17.6, s * E_), (ST, s * E_)]
        Zc.append((q if s > 0 else q[::-1], P('stone')))
    for a in (rect(-24.6, -SW, -E_, -47), rect(-22, -SW, 47, E_), rect(-24.2, -SW, CROSS, 17), rect(-23.4, -SW, -18.2, -CROSS), rect(19.2, 32, CROSS, 17), rect(19.2, 32, -17, -CROSS)):
        Zc.append((a, P('stone')))
    dec = lambda p, k: p[::k] + ([p[-1]] if (len(p) - 1) % k else [])
    for pts_, h in park.PARK_PATHS + park.LAWN_PATHS:
        Zc.append((Line(dec(pts_, 3), h).poly(), P('sand')))
    for pts_, h in park.FIELD_PATHS:
        Zc.append((Line(pts_, h).poly(), P('sand')))
    cx, cy, r = park.PLAY
    Zc.append((circle(cx, cy, r, 18), P('rub_b')))
    for w in park.WHEAT:
        Zc.append((rect(*w), P('wheat')))
    for i in range(6):
        Zc.append((rect(-60.5, -30.5, -66.6 + i * 2.5 - .5, -66.6 + i * 2.5 + .5), P(['pink', 'paper', 'coral', 'sun', 'sakura', 'paper'][i])))
    hx, hy, hr, _ = HILL
    segs = []
    for k, n in ((1., 20), (.66, 14), (.33, 8)):
        c = circle(hx, hy, hr * k, n)
        segs += list(zip(c, c[1:] + c[:1]))
    grid = [(x, y) for x in range(-60, 73, 24) for y in range(-60, 73, 24)]
    V, F = cdt([z for z, _ in [(rect(-E_, E_, -E_, E_), 0)] + Zc] + [can], segs, [(hx, hy)] + grid)
    c = V[F].mean(1)
    own = np.full(len(F), -1)
    for i, (z, _) in enumerate(Zc):
        own[inside(z, c)] = i
    hole = inside(can, c)
    from atlas import GRASS_M
    grass = Ground('M_Grass', lambda x, y: (x / GRASS_M, y / GRASS_M))
    ave = Ground('M_Avenue', lambda x, y: ((x + AV) / (2 * AV), y / AVENUE_M))
    for t, o, h in zip(F, own, hole):
        if h:
            continue
        m = grass if o < 0 else ave if Zc[o][1] == 'avenue' else Zc[o][1]
        p = [(*V[i], ground_z(*V[i]) - .03) for i in t]
        D.face(p if newell(p)[2] > 0 else p[::-1], m)
    wt = Ground('M_Water', lambda x, y: (x / 4., y / 8.))
    for a, b in zip(ys[:-1], ys[1:]):
        D.face([(*cp(a, -2.45), WATER), (*cp(a, 2.45), WATER), (*cp(b, 2.45), WATER), (*cp(b, -2.45), WATER)], wt)
        for sd in (-1, 1):
            q = [(*cp(a, sd * 2.45), WATER - .1), (*cp(b, sd * 2.45), WATER - .1), (*cp(b, sd * 2.45), COP), (*cp(a, sd * 2.45), COP)]
            D.face(q[::-1] if sd < 0 else q, W('canal'))
    for n, (y, hw, x0, x1, rise) in BRIDGES.items():           # 桥
        X = [x0 + (x1 - x0) * i / 6 for i in range(7)]
        m = {'south': P('stone_l'), 'center': P('stone'), 'north': P('red')}[n]
        for a, b in zip(X[:-1], X[1:]):
            D.face([(a, y - hw, deck_z(n, a)), (b, y - hw, deck_z(n, b)), (b, y + hw, deck_z(n, b)), (a, y + hw, deck_z(n, a))], m)
            for s in (-1, 1):
                q = [(a, y + s * hw, deck_z(n, a) - .2), (b, y + s * hw, deck_z(n, b) - .2), (b, y + s * hw, deck_z(n, b) + .9), (a, y + s * hw, deck_z(n, a) + .9)]
                D.dface(q if s < 0 else q[::-1], m, .05)
    for h in K.fard:                                           # 楼
        building(D, h)
    for q, m, b in K.farq:
        D.b = b
        D.face(q, m)
    D.b = 0.
    for k in K.solids:                                         # 绿篱、围墙、大件
        if k[0] == 'wall' and k[4] >= .3 and k[3] < 2.2:
            for a, b in zip(k[1][:-1], k[1][1:]):
                L = math.dist(a, b)
                if L < 1.5:
                    continue
                f = up(a[0], a[1], 0, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])))
                if abs(k[4] - .34) < 1e-6:
                    D.box(f, 0, L, -.12, .12, 0, G + .5, W('plinth'), 0, 'c-')
                else:
                    D.box(f, 0, L, -k[4] / 2, k[4] / 2, G, k[3] - .1, P('leaf_d'), 0, 'c-')
    for s in (-1, 1):                                          # 紫藤架、滑梯、钟柱、秋千
        D.box(up(26.2, 41.25 + s * 1.95), -6., 6., -.08, .08, 0, 2.7, P('wood'), 0, 'c-')
    D.box(up(26.2, 41.25), -6.4, 6.4, -2.3, 2.3, 2.3, 3.1, P('violet'), 0, '')
    D.box(up(53.2, 46.6), -.65, .65, -1.4, 1.2, 0, 2.2, P('whale'), 0, 'c-')
    D.bar((53.2, 46.0, G + 1.5), (53.2, 42.9, G + .3), .7, .1, P('sun'))
    D.bar((41.4, 49.2, G + 2.35), (45.0, 49.2, G + 2.35), .1, .1, P('white'))
    for x in (41.4, 45.0):
        D.box(up(x, 49.2), -.05, .05, -.7, .7, 0, 2.3, P('white'), 0, 'c-')
    D.lathe(up(0, 0), [(2.4, 0), (2.4, 1.0), (.55, 1.1), (.42, 3.9), (.72, 4.0), (.72, 5.2), (0, 5.9)], 8, P('cafe_l'), smooth=False)
    D.box(up(-37., -38.7), -3.8, 3.8, -4.3, 4.3, 0, 2.3, P('sky_l'), 0, 'c-')
    D.prism(Frame((-37., -34.4, G + 2.3), (1., 0., 0.), (0., 0., 1.), (0., -1., 0.)), [(-3.8, 0), (3.8, 0), (0, 1.6)], 0, 8.6, P('sky_l'), bottom=True)
    gx, gy = park.green.GAZEBO
    D.lathe(up(gx, gy), [(2.95, 2.6), (1.6, 3.4), (.35, 4.1), (0, 4.9)], 8, P('navy'), smooth=False, a0=math.pi / 8)
    D.lathe(up(gx, gy), [(2.4, 0), (2.4, 2.6)], 8, P('white'), smooth=False, a0=math.pi / 8)
    D.box(up(-16.95, -52.1), -5.9, 5.9, -4.4, 4.4, -.04, .02, W('deck'), 0, 'c-')
    return D


def building(D, h):
    foot, lv = h['foot'], h['lv']
    n = len(foot)
    top = lv[-1]
    sl, gb = h.get('slope', 0.), h.get('gables', set())
    for i in range(n):
        f = Fac(D, foot[i], foot[(i + 1) % n])
        for j, w in enumerate(h['walls']):
            m = P(w[1:]) if w[0] == '@' else W(w)
            v0, v1 = lv[j], lv[j + 1]
            q = [(0, v0), (f.L, v0), (f.L, v1), (0, v1)]
            if j == len(h['walls']) - 1 and i in gb:
                q = [(0, v0), (f.L, v0), (f.L, v1), (f.L / 2, v1 + sl * f.L / 2), (0, v1)]
            D.face([f.p(*v, 0) for v in q], m, zr=(G + v0, G + v1))
    if h.get('mansard'):
        lo, z0, hi, z1 = h['mansard']
        for i in range(n):
            j = (i + 1) % n
            D.face([(*lo[i], G + z0), (*lo[j], G + z0), (*hi[j], G + z1), (*hi[i], G + z1)], P({'teal': 'teal'}.get(h['roof'], 'navy')))
        D.face([(*p, G + z1) for p in hi], P('slate'))
        D.face([(*p, G + z0) for p in lo[::-1]], P('white'))
    elif h['roof']:
        flat_roof(D, foot, G + top, sl, h['roof'], h['over'], gb)
    else:
        D.face([(*p, G + top - .5) for p in foot], P('concrete'))


def flat_roof(D, foot, z, slope, col, over, gables):
    """大块坡面，不铺瓦"""
    n = len(foot)
    eav = offset_edges(foot, [.35 if i in gables else over for i in range(n)])
    ze = z - slope * over
    m = P({'navy': 'navy', 'red': 'brick', 'green': 'sage', 'teal': 'teal'}[col])
    E = []
    for i in range(n):
        a, b = eav[i], eav[(i + 1) % n]
        e = unit((b[0] - a[0], b[1] - a[1]))
        E.append((a, (-e[1], e[0])))
    dist = lambda i, q: (q[0] - E[i][0][0]) * E[i][1][0] + (q[1] - E[i][0][1]) * E[i][1][1]
    S = [i for i in range(n) if i not in gables]
    for i in S:
        p = list(eav)
        for j in S:
            if j != i and len(p) >= 3:
                (a, u), (b, v) = E[i], E[j]
                p = clip(p, u[0] - v[0], u[1] - v[1], -(a[0] * u[0] + a[1] * u[1]) + (b[0] * v[0] + b[1] * v[1]))
        if len(p) >= 3:
            q = [(*w, ze + slope * dist(i, w)) for w in p]
            D.face(q, m)
            D.face([(a, b, c - .12) for a, b, c in q[::-1]], P('cream'))
