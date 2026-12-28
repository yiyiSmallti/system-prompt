"""地形：四层台地、石阶、折返坡道；挡土墙和压顶按相邻两块的高差自动生成，所以不会漏缝。"""
from collections import defaultdict
from mathutils.geometry import delaunay_2d_cdt
from parts import *

Z0, Z1, Z2, Z3 = .12, 2.68, 5.40, 8.12          # 东边平地、第一、二、三层台地
RISE, TREAD = .16, .30


def flat(z):
    return lambda x, y: z


def slope(ax, a, za, b, zb):
    i = 0 if ax == 'x' else 1
    return lambda x, y: za + (zb - za) * min(1., max(0., ((x, y)[i] - a) / (b - a)))


def stair(ax, a, b, z0, n):
    """踏步鼻端的连线，a 是第一级的位置。"""
    i, s = (0 if ax == 'x' else 1), (1 if b > a else -1)
    return lambda x, y: z0 + RISE * min(n, max(0., ((x, y)[i] - a) * s / TREAD + 1))


# 名字、范围、高度、类别；靠前的优先
ZONES = [
    ('s1', rc(-8.8, -2.2, -4, 2.2), stair('x', -4, -8.8, Z0, 16), 'stair'),
    ('s2', rc(-31.1, -2.2, -26, 2.2), stair('x', -26, -31.1, Z1, 17), 'stair'),
    ('s3', rc(-38.7, -2.2, -33.6, 2.2), stair('x', -33.6, -38.7, Z2, 17), 'stair'),
    ('ss', rc(-8.8, -70.6, -4, -67.6), stair('x', -4, -8.8, Z0, 16), 'stair'),
    ('sn', rc(-31.1, 66.4, -26, 69.4), stair('x', -26, -31.1, Z1, 17), 'stair'),
    ('w1', rc(-71.5, 5, -68, 10.1), stair('y', 5, 10.1, Z0, 17), 'stair'),
    ('w2', rc(-71.5, 10.1, -68, 11.1), flat(Z0 + 2.72), 'land'),
    ('w3', rc(-71.5, 11.1, -68, 16.2), stair('y', 11.1, 16.2, Z0 + 2.72, 17), 'stair'),
    ('w4', rc(-71.5, 16.2, -68, 17.2), flat(Z0 + 5.44), 'land'),
    ('w5', rc(-71.5, 17.2, -68, 22), stair('y', 17.2, 22, Z0 + 5.44, 16), 'stair'),
    ('rn', rc(-21.5, 66.3, -4, 70.6), slope('x', -4, Z0, -21.5, Z1), 'ramp'),
    ('ra', rc(-29.4, -21.2, -26, -4.6), slope('y', -4.6, Z1, -21.2, Z2), 'ramp'),
    ('rb', rc(-33.6, -21.2, -30.6, -4.6), slope('y', -21.2, Z2, -4.6, Z3), 'ramp'),
    ('bed', rc(-30.6, -21.2, -29.4, -4.6), flat(Z2 + .02), 'bed'),
    ('pocket', rc(-29.4, -4.6, -26, -2.2), flat(Z1), 'pub'),
    ('top', rc(-38.7, -4.6, -29.4, -2.2), flat(Z3), 'pub'),
    ('turn', rc(-33.6, -24.4, -26, -21.2), flat(Z2), 'pub'),
    ('plat', [(-52, -24.4), (-33.6, -24.4), (-33.6, -4.6), (-38.7, -4.6), (-38.7, 6.5), (-52, 6.5)], flat(Z3), 'pub'),
    ('west', rc(-73, -4.6, -66.5, 5), flat(Z0), 'pub'),
    ('ow', rc(-73, -73, -71.5, 73), flat(Z0), 'out'),
    ('on', rc(-73, 71.5, -4, 73), flat(Z0), 'out'),
    ('os', rc(-73, -73, -4, -71.5), flat(Z0), 'out'),
    ('t3', rc(-71.5, -71.5, -48, 71.5), flat(Z3), 'plain'),
    ('t2', rc(-48, -71.5, -26, 71.5), flat(Z2), 'plain'),
    ('t1', rc(-26, -71.5, -4, 71.5), flat(Z1), 'plain'),
    ('l0', rc(-4, -73, 73, 73), flat(Z0), 'plain'),
]
BASE = dict(l0='g_conc', t1='g_grass', t2='g_grass', t3='g_grass', ow='g_conc', on='g_conc', os='g_conc', west='g_conc', plat='g_flag', top='g_flag', turn='g_step', pocket='g_step',
            bed='g_soil', ra='g_conc', rb='g_conc', rn='g_conc', w2='g_step', w4='g_step')


def inside(p, q):
    """点在多边形里（含边）。"""
    x, y = p
    c = False
    n = len(q)
    for i in range(n):
        (x0, y0), (x1, y1) = q[i - 1], q[i]
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            c = not c
    return c


def zone_at(x, y):
    for z in ZONES:
        xs, ys = [p[0] for p in z[1]], [p[1] for p in z[1]]
        if min(xs) - 1e-9 <= x <= max(xs) + 1e-9 and min(ys) - 1e-9 <= y <= max(ys) + 1e-9 and (len(z[1]) == 4 or inside((x, y), z[1])):
            return z
    return ZONES[-1]


def ground(x, y):
    return zone_at(x, y)[2](x, y)


def cdt(faces, lines):
    """约束三角剖分。返回 (点, 三角形, 每个三角形属于哪些输入多边形)。"""
    V, E, F = [], [], []
    ids = {}

    def vid(p):
        q = (round(p[0], 4), round(p[1], 4))
        if q not in ids:
            ids[q] = len(V)
            V.append(Vector(q))
        return ids[q]
    for f in faces:
        q = []
        for p in f:
            i = vid(p)
            if not q or q[-1] != i:
                q.append(i)
        F.append(q if signed(f) > 0 else q[::-1])
    for a, b in lines:
        a, b = vid(a), vid(b)
        if a != b:
            E.append((a, b))
    v, _, f, _, _, of = delaunay_2d_cdt(V, E, F, 1, 1e-4, True)
    return [(p[0], p[1]) for p in v], [tuple(t) for t in f], of


def loop(p):
    return [(p[i], p[(i + 1) % len(p)]) for i in range(len(p))]


def runs(P, T, zid):
    """相邻三角形高差处的边，合并成直段：[(起点, 终点, 高侧分区, 低侧分区)]，高的一侧在左手。"""
    own = {}
    for t, z in zip(T, zid):
        for i in range(3):
            own[t[i], t[(i + 1) % 3]] = z
    seg = defaultdict(dict)
    for (i, j), za in own.items():
        zb = own.get((j, i))
        if zb is None or za == zb:
            continue
        fa, fb = ZONES[za][2], ZONES[zb][2]
        d0, d1 = fa(*P[i]) - fb(*P[i]), fa(*P[j]) - fb(*P[j])
        if d0 + d1 > .03 and min(d0, d1) > -.02:
            seg[za, zb][i] = j
    out = []
    for (za, zb), nx in seg.items():
        fa, fb = ZONES[za][2], ZONES[zb][2]
        starts = [i for i in nx if i not in set(nx.values())] or [min(nx)]
        for s in sorted(starts):
            a = s
            chain = [s]
            while a in nx:
                a = nx.pop(a)
                chain.append(a)
            i = 0
            while i < len(chain) - 1:                          # 直线且高差线性的一段合成一条
                j = i + 1
                while j + 1 < len(chain):
                    p, q, r = P[chain[i]], P[chain[j]], P[chain[j + 1]]
                    L = math.dist(p, r)
                    t = math.dist(p, q) / L
                    cr = (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
                    if abs(cr) > 1e-3 or any(abs(f(*p) + (f(*r) - f(*p)) * t - f(*q)) > 2e-3 for f in (fa, fb)):
                        break
                    j += 1
                out.append((P[chain[i]], P[chain[j]], za, zb))
                i = j
    return out


def build(k, rings=(), far_paint=()):
    nz = len(ZONES)
    zp = [z[1] for z in ZONES]
    solid = [inset(p, .06) for p in (q if signed(q) > 0 else q[::-1] for q in k.solid)]
    paint = [(t, p) for t, p, *_ in k.paint]
    assert all(area2(p) > .01 for _, p in paint), [q for q in paint if area2(q[1]) <= .01]      # 面积为零的多边形会把整张地都染上
    paint += [(l['ground'], rc(*l['rect'])) for l in k.lots]
    lines = [((-73., y * 4.), (73., y * 4.)) for y in range(-18, 19)] + [((x * 4., -73.), (x * 4., 73.)) for x in range(-18, 19)]
    for q in k.solid:
        q = q if signed(q) > 0 else q[::-1]
        lines += loop(inset(q, -.55))
    for r in rings:
        lines += [(r[i], r[i + 1]) for i in range(len(r) - 1)]
    P, T, of = cdt(zp + solid + [p for _, p in paint], lines)
    zid, keep = [], []
    ns = len(solid)
    base = {i: BASE.get(z[0]) for i, z in enumerate(ZONES)}
    for t, o in zip(T, of):
        z = min(i for i in o if i < nz)
        zid.append(z)
    n0 = k.hi.tris()
    for t, o, z in zip(T, of, zid):
        if ZONES[z][3] == 'stair' or any(nz <= i < nz + ns for i in o):
            continue
        m = [i for i in o if i >= nz + ns]
        tex = paint[min(m) - nz - ns][0] if m else base[z]
        f = ZONES[z][2]
        q = [P[i] for i in t]
        cx, cy = sum(p[0] for p in q) / 3, sum(p[1] for p in q) / 3
        i, j = math.floor(cx / 4), math.floor(cy / 4)
        if tex == 'g_asphalt' and h01('patch', i, j) > .88:
            tex = 'g_asphalt_b'
        r = k.R[tex]
        du, dv = r['u1'] - r['u0'], r['v1'] - r['v0']
        k.hi.face(r['mat'], tuple((p[0], p[1], f(*p)) for p in q), tuple((r['u0'] + du * min(1., max(0., p[0] / 4 - i)), r['v0'] + dv * min(1., max(0., p[1] / 4 - j))) for p in q))
    print('  地面三角形', k.hi.tris() - n0)
    # 挡土墙
    R = runs(P, T, zid)
    walls(k, R)
    coping(k, R)
    # 碰撞地面和远景地面：只按分区剖分
    P2, T2, of2 = cdt(zp, [])
    z2 = [min(o) for o in of2]
    for t, z in zip(T2, z2):
        if ZONES[z][3] == 'stair':
            continue
        f = ZONES[z][2]
        a, b, c = ((*P2[i], f(*P2[i])) for i in t)
        k.col.face('M_paint', (a, b, c), ((0, 0),) * 3)
    for a, b, za, zb in runs(P2, T2, z2):
        A, B = _z(a, b, za, zb)
        W, L = Fr().wall(*a, *b, 0)
        pts = dedupe([(0, A[1]), (L, B[1]), (L, B[0]), (0, A[0])])
        if len(pts) >= 3 and area2(pts) > .01:
            k.flat(W, pts, 'conc', sink=k.col)
            t = 's_diag' if max(A[0] - A[1], B[0] - B[1]) > 1.5 else 's_rubble'
            r = k.R[t]
            base_z = min(A[1], B[1])
            k.far.face(r['mat'], tuple(W.p(u, v, 0) for u, v in pts), tuple((u / 16, r['v0'] + (r['v1'] - r['v0']) * min(1., (v - base_z) / max(r['h'], max(A[0], B[0]) - base_z))) for u, v in pts))
    fp = list(far_paint)
    P3, T3, of3 = cdt(zp + [p for _, p in fp], [])
    for t, o in zip(T3, of3):
        z = min(i for i in o if i < nz)
        f = ZONES[z][2]
        m = [i for i in o if i >= nz]
        tex = fp[min(m) - nz][0] if m else (base[z] or 'g_step')
        k.tri(*((*P3[i], f(*P3[i])) for i in t), 'fg_' + tex[2:], sink=k.far)
    return R


def _z(a, b, za, zb):
    """两端的 (高侧, 低侧) 高度；低侧是踏步时往下多埋一截。"""
    out = []
    for p in (a, b):
        hi, lo = ZONES[za][2](*p), ZONES[zb][2](*p)
        if ZONES[zb][3] == 'stair':
            lo = max(lo - .4, min(ZONES[zb][2](*a), ZONES[zb][2](*b)) - .1)
        out.append((hi, min(lo, hi)))
    return out


WTEX = {('t1', 'l0'): 's_diag', ('t2', 't1'): 's_rubble', ('t3', 't2'): 's_diag', ('plat', 't2'): 's_diag', ('ra', 'bed'): 's_conc', ('bed', 'ra'): 's_conc', ('rb', 'bed'): 's_conc', ('plat', 'rb'): 's_diag', ('top', 'pocket'): 's_diag', ('top', 't2'): 's_diag', ('ra', 't1'): 's_rubble'}


def walls(k, R):
    for a, b, za, zb in R:
        if ZONES[za][3] == 'stair':
            continue
        A, B = _z(a, b, za, zb)
        W, L = Fr().wall(*a, *b, 0)
        H = max(A[0] - A[1], B[0] - B[1])
        na, nb = ZONES[za][0], ZONES[zb][0]
        tex = WTEX.get((na, nb)) or ('s_diag' if H > 1.4 else 's_rubble')
        if H < .3:
            tex = 's_cap'
        h = k.R[tex]['h']
        base = min(A[1], B[1])
        uo = a[0] * 1.3 + a[1] * .7
        uo -= math.floor(uo / 16) * 16
        if abs(A[0] - B[0]) < .01 and abs(A[1] - B[1]) < .01:
            H = A[0] - A[1]
            rows = [0.]
            m = max(1, round(H / h)) if H > h * .6 else 1
            sc = H / m                                       # 每层石块略微拉伸到刚好铺满
            for r in range(m):
                z0 = A[1] + r * sc
                f0, f1 = 0., min(1., sc / h) if m == 1 else 1.
                cut = [0.] + ([.55] if r == 0 and sc > 1.6 else []) + ([sc - .4] if r == m - 1 and sc > 1.3 else []) + [sc]
                us = cuts(L, 0, 4.)
                R_ = k.R[tex]
                for i in range(len(us) - 1):
                    for j in range(len(cut) - 1):
                        v = [R_['v0'] + (R_['v1'] - R_['v0']) * (f0 + (f1 - f0) * c / sc) for c in (cut[j], cut[j + 1])]
                        k.hi.face(R_['mat'], (W.p(us[i], z0 + cut[j], 0), W.p(us[i + 1], z0 + cut[j], 0), W.p(us[i + 1], z0 + cut[j + 1], 0), W.p(us[i], z0 + cut[j + 1], 0)),
                                  (((us[i] + uo) / 16, v[0]), ((us[i + 1] + uo) / 16, v[0]), ((us[i + 1] + uo) / 16, v[1]), ((us[i] + uo) / 16, v[1])))
                if r and H > 3:
                    k.box(W, 0, z0 - .09, 0, L, z0 + .07, .09, 's_cap', skip='z')
            if H > 2. and L > 3 and nb in ('l0', 't1', 'ow', 'on', 'os', 't2'):      # 泄水孔
                n = int(L / 4.6)
                for i in range(n):
                    u = L * (i + .5) / n
                    for v in (.62, 1.55) if H < 3 else (.62, 3.3, 6.):
                        if v < H - .6:
                            x = u + (.8 if v == 1.55 else 0.)
                            if x < L - .3:
                                G = W.at(x, A[1] + v, 0)
                                k.lathe(G, [(.075, 0), (.052, .04)], 6, 'lgray', False)
                                k.disc(G, .053, 6, 'dark', .039)
        else:
            us = cuts(L, 0, 4.)
            for i in range(len(us) - 1):
                q = []
                for u in (us[i], us[i + 1]):
                    t = u / L
                    q.append((u, A[1] + (B[1] - A[1]) * t, A[0] + (B[0] - A[0]) * t))
                pts = dedupe([(q[0][0], q[0][1]), (q[1][0], q[1][1]), (q[1][0], q[1][2]), (q[0][0], q[0][2])])
                if len(pts) >= 3 and area2(pts) > 1e-3:
                    k.poly(W, pts, tex, uo, -base)


NOCAP = {('west', 'ow')}


def coping(k, R, w=.34, out=.06, up=.1, dn=.07):
    """挡土墙顶的压顶石：把首尾相接的段连成折线，转角斜接。"""
    S = []
    for a, b, za, zb in R:
        if ZONES[za][3] == 'stair':
            continue
        A, B = _z(a, b, za, zb)
        if max(A[0] - A[1], B[0] - B[1]) < .35:
            continue
        S.append(((*a, A[0]), (*b, B[0]), za))
    key = lambda p: (round(p[0], 2), round(p[1], 2), round(p[2], 2))
    st = defaultdict(list)
    for i, s in enumerate(S):
        st[key(s[0])].append(i)
    ends = {key(s[1]) for s in S}
    used = set()
    k.caps = []
    order = [i for i in range(len(S)) if key(S[i][0]) not in ends] + list(range(len(S)))
    for i in order:
        if i in used:
            continue
        P = [S[i][0]]
        j = i
        while j is not None and j not in used:
            used.add(j)
            P.append(S[j][1])
            j = next((m for m in st[key(S[j][1])] if m not in used), None)
        closed = key(P[0]) == key(P[-1]) and len(P) > 3
        if closed:
            P.pop()
        Q = []
        for m, p in enumerate(P):                            # 去掉共线的中间点
            if (closed or 0 < m < len(P) - 1):
                a, b = P[m - 1], P[(m + 1) % len(P)]
                if abs((p[0] - a[0]) * (b[1] - a[1]) - (p[1] - a[1]) * (b[0] - a[0])) < 1e-3:
                    t = math.dist(p[:2], a[:2]) / max(math.dist(a[:2], b[:2]), 1e-6)
                    if abs(a[2] + (b[2] - a[2]) * t - p[2]) < 5e-3:
                        continue
            Q.append(p)
        capline(k, Q, closed, w, out, up, dn)
        k.caps.append((Q, closed))


def offset(P, closed, d):
    """折线往左手方向平移 d（高侧在左）。"""
    n = len(P)
    o = []
    for i in range(n):
        a = P[i - 1] if closed or i else None
        c = P[(i + 1) % n] if closed or i < n - 1 else None
        b = P[i]
        N = []
        for p, q in ((a, b), (b, c)):
            if p is None or q is None:
                continue
            l = math.hypot(q[0] - p[0], q[1] - p[1]) or 1.
            N.append((-(q[1] - p[1]) / l, (q[0] - p[0]) / l))
        if len(N) == 1:
            m = N[0]
            f = 1.
        else:
            m = (N[0][0] + N[1][0], N[0][1] + N[1][1])
            f = 1 / max(.3, 1 + N[0][0] * N[1][0] + N[0][1] * N[1][1])
        o.append((b[0] + m[0] * f * d, b[1] + m[1] * f * d, b[2]))
    return o


def capline(k, P, closed, w=.34, out=.06, up=.1, dn=.07, tex='s_cap'):
    O, I = offset(P, closed, -out), offset(P, closed, w - out)
    B = offset(P, closed, 0.)
    n = len(P)
    r = k.R[tex]
    b = .025
    O2, I2 = offset(P, closed, -out + b), offset(P, closed, w - out - b)
    u = 0.

    def z(p, d):
        return (p[0], p[1], p[2] + d)
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        L = math.dist(P[i], P[j])
        m = max(1, round(L / 4))
        for q in range(m):
            t0, t1 = q / m, (q + 1) / m

            def lp(X, t, d):
                return tuple(X[i][c] + (X[j][c] - X[i][c]) * t + (d if c == 2 else 0) for c in range(3))
            for (X, dx), (Y, dy), v0, v1 in (((O, -dn), (O, up - b), .0, .45), ((O, up - b), (O2, up), .45, .55), ((O2, up), (I2, up), .55, 1.), ((I2, up), (I, up - b), .5, .55), ((I, up - b), (I, -.03), .2, .5), ((B, -dn), (O, -dn), 0., .1)):
                a0, a1, b1, b0 = lp(X, t0, dx), lp(X, t1, dx), lp(Y, t1, dy), lp(Y, t0, dy)
                vv = [r['v0'] + (r['v1'] - r['v0']) * v for v in (v0, v1)]
                us = [(u + L * t) / 16 for t in (t0, t1)]
                k.hi.face(r['mat'], (a0, a1, b1, b0), ((us[0], vv[0]), (us[1], vv[0]), (us[1], vv[1]), (us[0], vv[1])))
        u += L
    if not closed:
        for i, s in ((0, 1), (n - 1, 0)):
            q = [z(O[i], -dn), z(O[i], up - b), z(O2[i], up), z(I2[i], up), z(I[i], up - b), z(I[i], -dn)]
            if not s:
                q.reverse()
            k.ngon(q, 'conc')


def steps(k, o, asc, width, n, tex='g_step', nose='conc', lines=True):
    """一跑石阶。o：第一级踢面右脚（面朝上坡方向时的右侧）的地面点，asc：上行方向，width 往左。附带斜坡碰撞。"""
    x = (asc[0], asc[1], 0.)
    G = Fr(o, x, cross(UP, x), UP)
    r, t, w = RISE, TREAD, width
    for i in range(n):
        z = r * (i + 1)
        k.rect(G.p(i * t, w, z - r), G.d(0, -1, 0), G.z, w, r - .045, 'conc', a=.9)
        k.box(G, i * t - .025, 0, z - .045, i * t + .05, w, z, nose, .012, skip='yYXz')
        k.rect(G.p(i * t + .05, 0, z), G.x, G.y, t - .05, w, tex, i * t + .05 + (o[0] % 4), i * .73 % 4)
    # 碰撞用斜坡
    k.cquad(G.p(-t, 0, 0), G.p((n - 1) * t, 0, n * r), G.p((n - 1) * t, w, n * r), G.p(-t, w, 0))
    k.cquad(G.p((n - 1) * t, 0, n * r), G.p(n * t, 0, n * r), G.p(n * t, w, n * r), G.p((n - 1) * t, w, n * r))
    k.quad(G.p(-t, 0, 0), G.p((n - 1) * t, 0, n * r), G.p((n - 1) * t, w, n * r), G.p(-t, w, 0), 'fg_step', sink=k.far)
    return G


def handrail(k, G, y, n, tex='steel', h=.86, col=False, z0=0.):
    """石阶扶手：G 是 steps 返回的架，y 离右侧多远。"""
    r, t = RISE, TREAD
    a, b = 0, n - 1
    pts = [G.p(a * t - .3, y, h - .3), G.p(a * t - .3, y, h + .02), G.p(a * t + .1, y, h + r), G.p(b * t + .15, y, h + n * r), G.p(b * t + .55, y, h + n * r), G.p(b * t + .55, y, h + n * r - .3)]
    k.tube(pts, .024, 7, tex)
    m = max(2, round(n / 4.5))
    for i in range(m + 1):
        s = round(a + (b - a) * i / m)
        x = s * t + .16
        zt = h + r * (s + 1) + (.06 / t * r)
        k.tube([G.p(x, y, r * (s + 1)), G.p(x, y, zt)], .02, 6, tex, caps=False)
        k.box(Fr(G.p(x, y, r * (s + 1)), G.x, G.y, G.z), -.045, -.045, 0, .045, .045, .015, tex, skip='z')
    q = [G.p(a * t + .1, y, h * .55 + r), G.p(b * t + .15, y, h * .55 + n * r)]
    k.tube(q, .015, 6, tex, caps=False)
    if col:
        k.crail(G.p(-.3, y, .1), G.p((n - 1) * t, y, n * r), 1.0, .08)


def strip(k, a, b, w, tex, lift=.01):
    """a→b（世界点，可以带坡）铺一条宽 w 的带子。"""
    d = sub(b, a)
    U = unit(d)
    h = math.hypot(d[0], d[1])
    V = (-d[1] / h, d[0] / h, 0.)
    k.rect(add(add(a, V, -w / 2), cross(U, V), lift), U, V, math.sqrt(dot(d, d)), w, tex)
