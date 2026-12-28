"""地面、水道、山坡、石阶、挡墙、围墙。世界坐标：x 东，y 北，z 上。"""
import bpy                                                  # mathutils 随 bpy 一起加载
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
from houses import *
import seal

H0, H1, H2, WATER, BED = PL.H0, PL.H1, PL.H2, PL.WATER, PL.BED
bs = PL.bs
right = lambda d: np.array([d[1], -d[0]])


def frame(o, ax, z=0.):
    """局部 x 沿 ax、y 在其左手、原点 o 的矩阵。"""
    a = np.asarray(ax, float) / np.linalg.norm(ax); M = np.eye(4); M[:3, 0] = (a[0], a[1], 0); M[:3, 1] = (-a[1], a[0], 0); M[:3, 3] = (o[0], o[1], z); return M


def cutS(S, a, b, h=None):
    """取条带的一段高度（米）。"""
    k = (S.v1 - S.v0) / S.h; return Strip(S.mat, S.v0 + k * a, S.v0 + k * b, h or b - a, S.ulen, False)


# ---------------------------------------------------------------- 地面三角网
class Net:
    def __init__(s): s.P, s.E = [], []
    def line(s, P, closed=False, step=None):
        P = [np.asarray(p, float) for p in P]
        if step:
            q = []
            for i in range(len(P) if closed else len(P) - 1): a, b = P[i], P[(i + 1) % len(P)]; n = max(1, int(math.ceil(np.linalg.norm(b - a) / step))); q += [a + (b - a) * k / n for k in range(n)]
            P = q + ([] if closed else [P[-1]])
        i0 = len(s.P); n = len(P); s.P += P; s.E += [(i0 + k, i0 + (k + 1) % n) for k in range(n if closed else n - 1)]
    def clipped(s, P, ok, closed=False):
        """只留 ok(中点) 为真的线段。"""
        P = np.asarray(P, float); Q = np.vstack([P, P[:1]]) if closed else P; m = ok((Q[:-1] + Q[1:]) / 2); run = []
        for k in range(len(Q) - 1):
            if m[k]: run = run or [Q[k]]; run.append(Q[k + 1])
            elif run: s.line(run); run = []
        if run: s.line(run)
    def mesh(s):
        v, _, f, *_ = delaunay_2d_cdt([Vector((float(p[0]), float(p[1]))) for p in s.P], s.E, [], 0, 2e-3); v = np.clip(np.array([(a.x, a.y) for a in v]), -73., 73.); f = np.array([t for t in f if len(t) == 3], int)
        a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]; ar = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]); f[ar < 0] = f[ar < 0][:, ::-1]; k = np.abs(ar) > 2e-4; return v, f[k]


def stair_rect(n, lo=0., hi=0., pad=.25):
    a, b, w, *_ = PL.STAIRS[n]; u = (b - a) / np.linalg.norm(b - a); r = right(u) * (w / 2 + pad); a = a - u * lo; b = b + u * hi; return np.array([a - r, a + r, b + r, b - r])


NOTCH = np.array([(-5.6, -52.6), (-2.2, -52.6), (-2.2, -50.4), (-5.6, -50.4)]); EDGE_E = np.array([(-3.05, -52.6), (1.0, -52.6), (1.0, -38.36), (-3.05, -38.36)])     # 东石阶外侧到护墙之间没有地面                     # 东石阶脚下凹进去的小平地
APPR = {'grand1': stair_rect('grand1', .5, 0, 0)[[0, 1]], }
ACC1 = [np.vstack([stair_rect('grand1', .6, 0, .25)[:2], stair_rect('grand1', 0, 0, .25)[:2][::-1]]), np.array([(-51.75, -3.2), (-48.25, -3.2), (-48.25, -1.2), (-51.75, -1.2)]), NOTCH]     # 山脚凹进来的街面


def ground(g, U, reach, foots=()):
    """reach: 每层 (栅格, 轴)；foots: 街面上大件的占地（多边形），用来加密接地处的阴影。"""
    P0 = lambda poly: (lambda q: PL.inside(poly, q)); house = {h: [PL.rect(*u[1], u[2] - .06, u[3] - .06, u[4]) for u in U if u[5] == h] for h in (H0, H1, H2)}
    canal = PL.CANAL.poly(2.0, 2.0); plaza = PL.PLAZA; main = PL.MAIN.poly(); inh = lambda q, h: np.any([PL.inside(p, q) for p in house[h]], 0)
    Gs, Gp, Ga, Gb, So = G('street'), G('plaza'), G('alley'), G('slab'), G('soil')
    def add(v, f, z, uv, S): used, inv = np.unique(f, return_inverse=True); g.add(np.column_stack([v[used], np.full(len(used), z)]), inv.reshape(-1, 3), uv, S.mat)
    def strip_uv(S, u, k): return np.stack([u, S.v0 + (S.v1 - S.v0) * np.clip(k, 0, 1)], -1)
    def lanes_uv(v, f, L):
        s, d = L.project(v[f].reshape(-1, 2)); k = L.w / 2.7; return strip_uv(Ga, (s / (12 * k)).reshape(-1, 3), (d / L.w + .5).reshape(-1, 3))
    def bands(v, f, S, h, ul, mirror, ox=0., oy=0.):
        q = v[f]; b = np.floor((q[..., 1].mean(1) - oy) / h); k = (q[..., 1] - oy) / h - b[:, None]
        if mirror: k = np.where((b % 2 == 0)[:, None], k, 1 - k)
        return strip_uv(S, (q[..., 0] - ox) / ul + ((b * .37) % 1)[:, None] * (0 if mirror else 1), k)
    def hatch(N, lo, hi, h, oy, ok, x0=-73., x1=73., st=.5):
        y = oy + h * math.ceil((lo - oy) / h)
        while y < hi: xs = np.arange(x0, x1 + st / 2, st); N.clipped2 = None; Q = np.column_stack([xs, np.full(len(xs), y)]); m = ok((Q[:-1] + Q[1:]) / 2); k = 0; n = len(m); y += h; k = 0; run(N, Q, m)
    def run(N, Q, m):
        k = 0
        while k < len(m):
            if not m[k]: k += 1; continue
            j = k
            while j < len(m) and m[j]: j += 1
            N.line([Q[k], Q[j]]); k = j
    def rmask(h, grow=0):
        from scipy import ndimage as nd
        f, ax = reach[h]; f = nd.binary_dilation(f, iterations=grow) if grow else f; c = ax[1] - ax[0]
        return lambda q: f[np.clip(((q[:, 1] - ax[0]) / c + .5).astype(int), 0, len(ax) - 1), np.clip(((q[:, 0] - ax[0]) / c + .5).astype(int), 0, len(ax) - 1)]
    # —— 街面
    N = Net(); N.line([(-73, -73), (73, -73), (73, 73), (-73, 73)], True, 9.0); L0 = [PL.LANES[k] for k in seal.LV0]; lp = [l.poly() for l in L0]; hill = PL.HILL; acc = lambda q: np.any([PL.inside(p, q) for p in ACC1], 0); inhill = lambda q: PL.inside(hill, q) & ~acc(q)
    N.line(hill, True, 5.0); [N.line(p, True) for p in ACC1]; N.line(canal[::1], True); N.line(plaza, True, 3.0)
    for k in range(1, 9):
        a = np.linspace(0, TAU, max(12, int(k * 2.4 * TAU / 2.6)) + 1); C = PL.PLAZA_C + 2.4 * k * np.column_stack([np.cos(a), np.sin(a)]); N.clipped(C, P0(plaza))
    ok = lambda q: ~PL.inside(plaza, q)
    for d in (2.8, -2.8, 0.): N.clipped(PL.MAIN.offset(d), ok)
    for i, l in enumerate(L0):
        ok = lambda q, i=i: ~(PL.inside(plaza, q) | PL.inside(main, q) | inhill(q) | PL.inside(canal, q) | np.any([PL.inside(p, q) for p in lp[:i]] or [np.zeros(len(q), bool)], 0)); N.clipped(l.poly(), ok, True)
    for p in house[H0]: N.line(p, True)
    for p in foots: N.line(p, True); c = np.mean(p, 0); N.line(c + (np.asarray(p) - c) * (1 + .55 / np.linalg.norm(np.asarray(p) - c, axis=1)[:, None]), True)
    R0 = rmask(H0, 2); lane_any = lambda q: PL.inside(plaza, q) | PL.inside(main, q) | np.any([PL.inside(p, q) for p in lp], 0)
    hatch(N, -73, 73, 2.0, 0., lambda q: R0(q) & ~lane_any(q) & ~inhill(q) & ~PL.inside(canal, q) & ~inh(q, H0))
    v, f = N.mesh(); c = v[f].mean(1); left = ~(inhill(c) | PL.inside(canal, c) | inh(c, H0))
    def take(m):
        nonlocal left
        k = left & m; left = left & ~m; return f[k]
    q = take(PL.inside(plaza, c))
    if len(q):                                              # 广场：同心环
        d = v[q] - PL.PLAZA_C; r = np.linalg.norm(d, axis=2); cc = v[q].mean(1) - PL.PLAZA_C; ring = np.floor(np.linalg.norm(cc, axis=1) / 2.4); a0 = np.arctan2(cc[:, 1], cc[:, 0]); a = np.arctan2(d[..., 1], d[..., 0]); a = a0[:, None] + (a - a0[:, None] + math.pi) % TAU - math.pi
        k = np.maximum(np.round(TAU * (ring + .5) * 2.4 / 2.4), 1) * 2.4 / TAU / 12; add(v, q, H0, strip_uv(Gp, a * k[:, None] + (ring * .31)[:, None], r / 2.4 - ring[:, None]), Gp)
    q = take(PL.inside(main, c)); s, d = PL.MAIN.project(v[q].reshape(-1, 2)); add(v, q, H0, strip_uv(Gs, (s / 12).reshape(-1, 3), (np.abs(d) / 2.8).reshape(-1, 3)), Gs)
    for l, p in zip(L0, lp): q = take(PL.inside(p, c)); len(q) and add(v, q, H0, lanes_uv(v, q, l), Ga)
    q = take(R0(c)); add(v, q, H0, bands(v, q, Gb, 2.0, 12, False), Gb)
    q = f[left]; S = P('sand'); add(v, q, H0, S.uv(np.zeros((len(q), 3)), np.full((len(q), 3), .5), 1., 1., g.rng), S)
    # —— 半山与山顶
    Nc = Net()                                              # 碰撞用的简化面
    for h, own, lanes, paved in ((H1, lambda q: inhill(q) & ~PL.inside(PL.TOP, q), ['half'], [np.array([bs(11, -6), bs(11, 2.35), bs(15, 2.35), bs(15, -6)])]), (H2, lambda q: PL.inside(PL.TOP, q), ['hillW', 'hillS', 'stairE'], PAVE2)):
        N = Net(); N.line(PL.TOP, True, 5.0); h == H1 and N.line(hill, True, 5.0); rs = [stair_rect(k) for k in PL.STAIRS]; [N.line(r, True) for r in rs]; N.line(NOTCH, True); N.line(EDGE_E, True); L_ = [PL.LANES[k] for k in lanes]; lp = [l.poly() for l in L_]; cut = lambda q: np.any([PL.inside(r, q) for r in rs + [NOTCH, EDGE_E]], 0)
        if h == H1: [N.line(p, True) for p in ACC1]
        good = lambda q, own=own, cut=cut, h=h: own(q) & ~cut(q) & ~inh(q, h)
        for i, l in enumerate(L_): N.clipped(l.poly(), lambda q, i=i: good(q) & ~np.any([PL.inside(p, q) for p in lp[:i]] or [np.zeros(len(q), bool)], 0), True)
        for p in house[h] + paved: N.line(p, True)
        inl = lambda q: np.any([PL.inside(p, q) for p in lp], 0); inp = lambda q: np.any([PL.inside(p, q) for p in paved], 0)
        for p in paved: hatch(N, p[:, 1].min(), p[:, 1].max(), 2.0, 0., lambda q, p=p: PL.inside(p, q) & good(q) & ~inl(q), p[:, 0].min(), p[:, 0].max(), .4)
        hatch(N, -73, 6, 3.0, 0., lambda q: good(q) & ~inl(q) & ~inp(q), -73, 6)
        v, f = N.mesh(); c = v[f].mean(1); left = good(c)
        for l, p in zip(L_, lp): q = take(PL.inside(p, c)); len(q) and add(v, q, h, lanes_uv(v, q, l), Ga)
        q = take(inp(c)); len(q) and add(v, q, h, bands(v, q, Gb, 2.0, 12, False), Gb)
        q = f[left]; add(v, q, h, bands(v, q, So, 3.0, 30, True), So)


PAVE2 = [np.array([bs(5.3, 2.35), bs(20.6, 2.35), bs(20.6, 17.6), bs(5.3, 17.0)]), np.array([bs(20.4, -5.2), bs(29.5, -5.2), bs(29.5, 5.6), bs(20.4, 5.6)]), np.array([(-24.2, -72.6), (-3.4, -72.6), (-3.0, -63.0), (-24.2, -63.0)])]


def ground_col(g):
    """地面碰撞：街面一整片，山上按台地分层。"""
    g.cquad((-73.3, -73.3, H0), (73.3, -73.3, H0), (73.3, 73.3, H0), (-73.3, 73.3, H0)); rs = [stair_rect(k) for k in PL.STAIRS]; N = Net(); N.line(PL.HILL, True); N.line(PL.TOP, True); [N.line(r, True) for r in rs + ACC1 + [EDGE_E]]
    v, f = N.mesh(); c = v[f].mean(1); cut = np.any([PL.inside(r, c) for r in rs + ACC1 + [EDGE_E]], 0); top = PL.inside(PL.TOP, c)
    for h, m in ((H1, PL.inside(PL.HILL, c) & ~top & ~cut), (H2, top & ~cut)): g.col.append(('C_static', np.column_stack([v, np.full(len(v), h)]), f[m]))


# ---------------------------------------------------------------- 栏杆
def railing(g, P_, h=.95, kind='stone', step=2.4, col=True, lan=0, cold=1.2):
    """沿三维折线的栏杆。stone 石柱加铁横杆；iron 细铁栏；wood 木栏。lan>0 时每隔 lan 根柱子挂一只小灯笼。"""
    P_ = np.asarray(P_, float); d = np.linalg.norm(np.diff(P_, axis=0), axis=1); s = np.concatenate([[0], np.cumsum(d)]); n = max(1, int(round(s[-1] / step))); q = np.linspace(0, s[-1], n + 1); X = np.stack([np.interp(q, s, P_[:, k]) for k in range(3)], 1); lamps = []
    for i, p in enumerate(X):
        t = X[min(i + 1, n)] - X[max(i - 1, 0)]
        with g.at(*p, rz=math.atan2(t[1], t[0])):
            if kind == 'stone': g.boxes([[-.09, -.09, 0, .09, .09, h]], W('ashlar'), 'xXyY'); g.lathe([(.127, h - .035), (.152, h), (.015, h + .13)], 4, W('ashlar'), False, a0=math.pi / 4)
            else: g.boxes([[-.045, -.045, 0, .045, .045, h + .06]], P('iron') if kind == 'iron' else D('beam_d'), 'xXyYZ')
            if lan and i % lan == 0: lamps.append(g.world((0, 0, h)))
    S = P('iron') if kind != 'wood' else D('beam_d'); Q = np.asarray(P_); keep = [0]
    for z, r in ((h - .10, .036), (h * .45, .028)) if kind != 'iron' else ((h - .03, .030), (.12, .022)): g.tube(Q + [0, 0, z], r, 3, S)
    if kind == 'iron': m = max(2, int(s[-1] / .22)); q = np.linspace(0, s[-1], m + 1)[1:-1]; Y = np.stack([np.interp(q, s, P_[:, k]) for k in range(3)], 1); bars(g, [[p[0] - .010, p[1] - .010, p[2] + .12, p[0] + .010, p[1] + .010, p[2] + h - .03] for p in Y], S, back=True)
    if col: g.cwall(P_, cold)
    return lamps


# ---------------------------------------------------------------- 挡土墙
def rwall(g, P_, zb, zt, par='stone', ivy=.35, pil=5.5, belt=True, weep=True, seg=4.0, col=True, cope=True):
    """挡土墙：外侧在行进方向右手。zb/zt 可为逐点数组。par: stone/iron/wood/solid/None。"""
    P_ = np.asarray(P_, float); n0 = len(P_); zb = np.broadcast_to(np.asarray(zb, float), n0); zt = np.broadcast_to(np.asarray(zt, float), n0); X, B, T_ = [], [], []
    for i in range(n0 - 1):
        m = max(1, int(math.ceil(np.linalg.norm(P_[i + 1] - P_[i]) / seg)))
        for k in range(m): t = k / m; X.append(P_[i] * (1 - t) + P_[i + 1] * t); B.append(zb[i] * (1 - t) + zb[i + 1] * t); T_.append(zt[i] * (1 - t) + zt[i + 1] * t)
    X.append(P_[-1]); B.append(zb[-1]); T_.append(zt[-1]); X, B, T_ = np.array(X), np.array(B), np.array(T_); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))]); S = W('rubble'); o = g.rng.random(); r = g.rng
    lo = T_.min() - 2.5 * math.ceil((T_.min() - B.min() - .05) / 2.5); nb = int(round((T_.max() - lo) / 2.5 + .49)); Q, UV_, A_ = [], [], []
    for b in range(max(nb, 1)):
        z0, z1 = lo + 2.5 * b, lo + 2.5 * (b + 1)
        for i in range(len(X) - 1):
            a0, a1, b0, b1 = np.clip([B[i], B[i + 1], T_[i], T_[i + 1]], z0, z1)
            if b0 - a0 < .01 and b1 - a1 < .01: continue
            Q.append([(*X[i], a0), (*X[i + 1], a1), (*X[i + 1], b1), (*X[i], b0)]); k = lambda z: S.v0 + (S.v1 - S.v0) * (z - z0) / 2.5; UV_.append([(L[i] / 16 + o, k(a0)), (L[i + 1] / 16 + o, k(a1)), (L[i + 1] / 16 + o, k(b1)), (L[i] / 16 + o, k(b0))])
    if Q: Q = np.array(Q); g.add(Q.reshape(-1, 3), np.arange(len(Q) * 4).reshape(-1, 4), UV_, S.mat); col and g.col.append(('C_static', Q.reshape(-1, 3), np.concatenate([np.arange(len(Q))[:, None] * 4 + [0, 1, 2], np.arange(len(Q))[:, None] * 4 + [0, 2, 3]])))
    P3 = np.column_stack([P_, zt]); A = W('ashlar')
    e = g.__dict__['nwall'] = (g.__dict__.get('nwall', 0) + 3) % 7; e *= .004      # 压顶逐段错几毫米，拐角相接处不打架
    if cope: g.sweep([(-.01, -.05), (.07 + e, -.05), (.07 + e, .13 + e), (-.40, .13 + e), (-.40, -.05)], P3, A, cap=True)
    if belt and (T_ - B).max() > 3.4: g.sweep([(0, -.10), (.055, -.07), (.055, .07), (0, .10)], np.column_stack([P_, zt - 2.5]), A)
    for i in range(n0 - 1):                                 # 壁柱、泄水管、爬藤
        d = P_[i + 1] - P_[i]; ln = np.linalg.norm(d); u = d / ln; m = int(ln / pil)
        for k in range(m + 1):
            t = (k + .5) / (m + 1); p = P_[i] + d * t; za, zz = zb[i] * (1 - t) + zb[i + 1] * t, zt[i] * (1 - t) + zt[i + 1] * t
            if zz - za < 1.2: continue
            with g.at(m=frame(p, u, 0)):
                if ln > 2.4 and pil < 90: g.boxes([[-.24, -.10, za, .24, 0, zz - .05]], A, 'yxX')
                if weep: [g.tube([(x, .0, za + .75), (x, -.14, za + .72)], .055, 5, P('clay')) for x in (1.3,)]
                if r.random() < ivy: w = 1.5 + r.random() * 1.2; h = min(zz - za - .3, w * (.8 + .5 * r.random())); x = r.uniform(-1.4, 1.4); zl = min(zt[i], zt[i + 1], zz) if abs(zt[i + 1] - zt[i]) > .3 else zz; leafcard(g, x, -.13 - .007 * ((i + k) % 3), zl + .16 - h, w, h, 'ivy', flip=True)
    if par == 'solid': g.sweep([(-.02, .10), (-.02, .92), (-.28, .92), (-.28, .10)], P3, W('cream'), cap=True); g.sweep([(.05, .90), (.05, 1.02), (-.35, 1.02), (-.35, .90)], P3, A, cap=True)
    elif par:
        u = np.diff(P_, axis=0); u = u / np.linalg.norm(u, axis=1)[:, None]; pr = np.vstack([u[:1], u]); nx = np.vstack([u, u[-1:]]); m = pr + nx; m = m / np.linalg.norm(m, axis=1)[:, None]; o_ = np.stack([m[:, 1], -m[:, 0]], 1) / np.clip((m * nx).sum(1), .4, 1)[:, None]; railing(g, np.column_stack([P_ - o_ * .17, zt + .13]), .86, par, col=False)
    if col: g.cwall(np.column_stack([P_, zt]), 1.25)


def leafcard(g, x, y, z, w, h, name, flip=False, wind=.35):
    """贴墙的单面叶片。"""
    S = F(name); u0, v0, u1, v1 = S.r; k = (v1, v0) if flip and name != 'ivy' else (v0, v1); g.add([(x - w / 2, y, z), (x + w / 2, y, z), (x + w / 2, y, z + h), (x - w / 2, y, z + h)], [[0, 1, 2, 3]], [[(u0, k[0]), (u1, k[0]), (u1, k[1]), (u0, k[1])]], S.mat, False, 1., (wind, wind, 0, 0) if flip else (0, 0, wind, wind))


# ---------------------------------------------------------------- 石阶
def stair(g, name, rails=(1, 1), cheek=(1, 1), lamps=False, L_=None, rk='iron'):
    """整条石阶：踏步、侧帮、扶手。局部 +Y 上坡，x 向右。"""
    a, b, w, z0, z1 = PL.STAIRS[name]; d = b - a; ln = np.linalg.norm(d); u = d / ln; n = int(round((z1 - z0) / .1563)); tr, rs = ln / n, (z1 - z0) / n; S = G('step'); y = np.arange(n) * tr; z = z0 + np.arange(n) * rs
    with g.at(m=frame(a, right(u), 0)):
        h = w / 2; O = np.zeros(n); Sr = cutS(S, .60 - rs, .60); St = cutS(S, .60 - tr, .60)
        g.quads(np.stack([np.stack([O - h, y, z], 1), np.stack([O + h, y, z], 1), np.stack([O + h, y, z + rs], 1), np.stack([O - h, y, z + rs], 1)], 1), Sr, ao=.86); g.quads(np.stack([np.stack([O + h, y + tr, z + rs], 1), np.stack([O - h, y + tr, z + rs], 1), np.stack([O - h, y - .015, z + rs], 1), np.stack([O + h, y - .015, z + rs], 1)], 1), St)
        k = (z1 - z0) / ln; A = W('ashlar')
        for s, on, ch in zip((-1, 1), rails, cheek):
            x = s * (h + .125)
            if ch:                                          # 斜帮：两头方石收口
                P3 = np.array([(x, -.10, z0 + .10), (x, ln + .10, z1 + .26 + .10 * k)]); B = .125
                for xx, sg in ((x + B + (.014 if s > 0 else .012), 1), (x - B - (.014 if s < 0 else .012), -1)):
                    q = [(xx, -.12, z0 - .03), (xx, ln + .12, z0 - .03 if ch > 1 else z1 - .5), (xx, ln + .12, z1 + .30), (xx, -.12, z0 + .30)]; g.quad(*(q if sg > 0 else q[::-1]), A, ao=.95)
                l_, r_ = x - B - (.014 if s < 0 else .012), x + B + (.014 if s > 0 else .012); t = [(l_, -.12, z0 + .30), (r_, -.12, z0 + .30), (r_, ln + .12, z1 + .30), (l_, ln + .12, z1 + .30)]; g.quad(*t, A)
                for yy, zz in ((-.24, z0), (ln + .24, z1)): g.bx(x - .19, yy - .19, zz - .03, x + .19, yy + .19, zz + .78, A, bev=.03, skip='z'); g.lathe([(.30, .78), (.30, .84), (.02, 1.02)], 4, A, False, x, yy, zz, a0=math.pi / 4)
                if lamps and L_: pass
            if on:
                xx = x if ch else s * (h - .10); m = max(2, int(round(ln / 1.7))); ys = np.linspace(.1, ln - .1, m + 1); zb = z0 + ys * k + (.30 if ch else .05)
                g.boxes([[xx - .022, yy - .022, zz, xx + .022, yy + .022, z0 + yy * k + 1.0] for yy, zz in zip(ys, zb)], P('iron'), 'xXyY'); g.tube([(xx, -.05, z0 + .98), (xx, .1, z0 + 1.02), (xx, ln - .1, z1 + 1.0), (xx, ln + .15, z1 + .98)], .032, 5, P('iron')); g.tube([(xx, .1, z0 + .66), (xx, ln - .1, z1 + .64)], .02, 4, P('iron'))
        # 碰撞：斜面 + 两侧
        g.cquad((-h - .02, -tr, z0), (h + .02, -tr, z0), (h + .02, ln - tr, z1), (-h - .02, ln - tr, z1)); g.cquad((-h - .02, ln - tr, z1), (h + .02, ln - tr, z1), (h + .02, ln + .02, z1), (-h - .02, ln + .02, z1))
        for s in (-1, 1): g.cwall([(s * h, -.4, z0), (s * h, 0, z0), (s * h, ln, z1), (s * h, ln + .4, z1)], 1.15)


# ---------------------------------------------------------------- 围墙
def gapwall(g, p, q, h, n, kind=None, tall=None):
    """两栋房子之间的围墙，n 是朝街方向。"""
    d = q - p
    if right(d) @ n < 0: p, q = q, p; d = -d
    L = float(np.linalg.norm(d)); r = g.rng; jz = .003 * (int(abs(p[0] * 3 + q[1] * 5)) % 4)      # 相邻两段的压顶错开几毫米，拐角处不贴在同一平面
    with g.at(m=frame((p + q) / 2, d, h)):
        a = L / 2 + .02; g.cbox(-a, -.02, 0, a, .16, 2.8)
        if L < .62:                                         # 窄缝：一条砖缝墙加落水管
            H = tall or 2.7 + r.random() * .5; g.quad((-a, .02, 0), (a, .02, 0), (a, .02, H), (-a, .02, H), W('gbrick' if r.random() < .5 else 'brick'), ao=.72); g.quad((-a, .02, H), (a, .02, H), (a, .3, H), (-a, .3, H), P('stone3')); L > .26 and downpipe(g, 0, .05, H + 2.0, y=-.02, kick=False); return
        k = kind or ('door' if 1.15 < L < 3.4 and r.random() < .55 else ['plaster', 'brick', 'bamboo', 'tin'][int(r.integers(4))])
        if k == 'bamboo':
            H = 1.95; S = D('bamboo'); m = max(1, int(round(L / 1.9)))
            for i in range(m): x0, x1 = -a + 2 * a * i / m, -a + 2 * a * (i + 1) / m; g.quad((x0, .05, .06), (x1, .05, .06), (x1, .05, H), (x0, .05, H), S); g.quad((x1, .07, .06), (x0, .07, .06), (x0, .07, H), (x1, .07, H), S)
            g.boxes([[-a + 2 * a * i / m - .05, .0, 0, -a + 2 * a * i / m + .05, .12, H + .10] for i in range(m + 1)], D('beam_d'), 'yYxXZ'); g.boxes([[-a, .015, z, a, .05, z + .06] for z in (.5, 1.55)], D('beam_w'), 'yzZ'); g.boxes([[-a, -.02, H, a, .14, H + .05]], D('beam_d'), 'yYzZ')
        elif k == 'tin':
            H = 2.1; S = D('tin_b' if r.random() < .5 else 'tin_g'); g.quad((-a, .05, .05), (a, .05, .05), (a, .05, H), (-a, .05, H), S); g.quad((a, .08, .05), (-a, .08, .05), (-a, .08, H), (a, .08, H), S, ao=.8); g.boxes([[-a, .02, H - .02, a, .11, H + .05]], P('steel2'), 'yYzZ'); g.boxes([[-a, .01, 0, a, .12, .12]], W('concrete'), 'yYZ')
        elif k == 'door':                                   # 小院门
            w = min(1.0, L - .30); H = 2.62; S = W('cream' if r.random() < .5 else 'white'); wall(g, -a, a, 0, H, S, [(-w / 2, w / 2, 0, 2.12)], t=.1, fit=(0, 3.0), rows=False); g.quad((a, .2, 0), (-a, .2, 0), (-a, .2, H), (a, .2, H), S, ao=.8); g.boxes([[-a, 0, 0, a, .2, H - .022]], S, 'xX'); door(g, 0, w - .012, 2.10, ['wood', 'green', 'red', 'plank', 'blue'][int(r.integers(5))], D('beam_d'))
            g.sweep([(.30, 0), (.0, .20), (-.30, 0)], [(-a, .1, H - .02 + jz), (a, .1, H - .02 + jz)], R('grey_ridge'), cap=True, prof_closed=True); r.random() < .6 and pot(g, w / 2 + .3, -.22, 0, .15, q=1)
        else:
            H = 2.25 if k == 'plaster' else 2.1; S = W('cream') if k == 'plaster' else W('brick'); wall(g, -a, a, 0, H, S, rows=False, fit=(0, 2.6)); g.quad((a, .18, 0), (-a, .18, 0), (-a, .18, H), (a, .18, H), S, ao=.8); g.boxes([[-a, 0, 0, a, .18, H - .022]], S, 'xX')
            if k == 'plaster':
                g.boxes([[-a, -.06, 0, a, 0, .40]], W('rubble'), 'yZ'); g.sweep([(.24, 0), (.0, .20), (-.24, 0)], [(-a, .09, H - .02 + jz), (a, .09, H - .02 + jz)], R('grey_ridge'), cap=True, prof_closed=True)
                for x in ([0] if 2.6 < L < 5.5 else [-L / 4, L / 4] if L >= 5.5 else []): rim(g, x - .45, x + .45, 1.05, 1.80, .06, -.03, .03, W('ashlar')); g.quad((x - .4, -.008, 1.10), (x + .4, -.008, 1.10), (x + .4, -.008, 1.75), (x - .4, -.008, 1.75), P('dkwood'), ao=.55); bars(g, [[x - .39 + .13 * j - .02, -.03, 1.1, x - .39 + .13 * j + .02, .0, 1.75] for j in range(1, 6)], W('ashlar')); bars(g, [[x - .4, -.028, zz - .02, x + .4, .0, zz + .02] for zz in (1.32, 1.54)], W('ashlar'), True)
            else: g.sweep([(.06, 0), (.06, .10), (-.24, .10), (-.24, 0)], [(-a, 0, H - .02 + jz), (a, 0, H - .02 + jz)], W('ashlar'), cap=True, prof_closed=True); L > 1.6 and r.random() < .7 and poster(g, r.uniform(-.4, .4) * L * .5, 1.0, ['po_lamp', 'po_cat', 'po_story', 'po_3am', 'po_soda'][int(r.integers(5))], .5, y=-.014)
        if L > 1.4 and r.random() < .5: w = 1.0 + r.random() * .6; leafcard(g, r.uniform(-.3, .3) * L, -.068, H - .03 - w * .8, w, w * .8, 'ivy', True)


# ---------------------------------------------------------------- 水道
def canal(g, L_):
    C = PL.CANAL; n = int(round(C.len / 2.5)); s = np.linspace(0, C.len, n + 1); X = np.array([np.concatenate(C.at(v)) for v in s]); c, t = X[:, :2], X[:, 2:]; N = np.stack([-t[:, 1], t[:, 0]], 1); off = lambda d, z: np.column_stack([c + N * d, np.full(n + 1, z)]); S = W('rubble'); A = W('ashlar')
    def ribbon(a, b, S, v, ao=1.):                          # a 下沿 b 上沿（行进方向右手为正面）
        uv = np.stack([np.stack([s[:-1], s[1:], s[1:], s[:-1]], 1) / S.ulen, np.broadcast_to([v[0], v[0], v[1], v[1]], (n, 4))], -1); i = np.arange(n); g.add(np.vstack([a, b]), np.stack([i, i + 1, i + n + 2, i + n + 1], 1), uv, S.mat, False, np.concatenate([np.full(n + 1, ao), np.ones(n + 1)]))
    zm = WATER + .34; k = lambda z: S.v0 + (S.v1 - S.v0) * (z - BED) / 2.5
    for sg in (1, -1):
        r = slice(None) if sg > 0 else slice(None, None, -1); ribbon(off(1.5 * sg, BED)[r], off(1.5 * sg, zm)[r], S, (k(BED), k(zm)), .62); ribbon(off(1.5 * sg, zm)[r], off(1.5 * sg, H0)[r], S, (k(zm), k(H0)), .82)
        g.sweep([(.275, -.10), (.275, .13), (-.315, .13), (-.315, -.10)] if sg < 0 else [(.315, -.10), (.315, .13), (-.275, .13), (-.275, -.10)], np.column_stack([c + N * 1.775 * sg, np.full(n + 1, H0)]), A)
    i = np.arange(n); a, b = off(1.5, BED), off(-1.5, BED); S2 = P('soil'); g.add(np.vstack([a, b]), np.stack([i + n + 1, i + n + 2, i + 1, i], 1), S2.uv(np.zeros((n, 4)), np.full((n, 4), .3), 1., 1., g.rng), S2.mat, False, .6)
    a, b = off(1.5, WATER), off(-1.5, WATER); sv = s / 5.0; g.add(np.vstack([a, b]), np.stack([i + n + 1, i + n + 2, i + 1, i], 1), np.stack([np.broadcast_to([0, 0, .6, .6], (n, 4)), np.stack([sv[:-1], sv[1:], sv[1:], sv[:-1]], 1)], -1), 'M_OT_Water')
    # 两头：涵洞口
    for e, sg in ((0, 1), (n, -1)):
        with g.at(m=frame(c[e], -N[e] * sg, 0)):            # 局部 -Y 顺着水流出的方向
            pass
        ax = N[e] * (1 if sg < 0 else -1)
        with g.at(m=frame(c[e], (-N[e] if sg > 0 else N[e]) * -1, 0)):
            wall(g, -2.05, 2.05, BED, H0 + .02, W('rubble'), rows=False, t=0, fit=(BED, BED + 2.5)); arch = [(1.05 * math.cos(q), max(WATER - .3, WATER + .05) + .80 * math.sin(q)) for q in np.linspace(0, math.pi, 9)]; g.polyf([(x, -.02, z) for x, z in [(1.05, BED), *arch, (-1.05, BED)]], P('night'), ao=.6)
            V = [(x, -.05, z) for x, z in arch] + [(x * 1.24, -.05, (z - WATER) * 1.22 + WATER) for x, z in arch]; m = len(arch); g.add(V, [[j + m, j + m + 1, j + 1, j] for j in range(m - 1)], A.uv(np.array([[j * .4, j * .4 + .4, j * .4 + .4, j * .4] for j in range(m - 1)]), np.array([[.25, .25, 0, 0]] * (m - 1)), np.full((m - 1, 1), 4.), np.full((m - 1, 1), .3), g.rng, off=.2), A.mat)
            bars(g, [[x - .02, -.045, WATER - .2, x + .02, -.02, WATER + .72 * math.sqrt(max(.05, 1 - (x / 1.05) ** 2)) + .05] for x in np.linspace(-.75, .75, 5)], P('iron')); g.boxes([[-2.05, -.10, H0 - .02, 2.05, .40, H0 + .137]], A, 'yYzZxX'); railing(g, [(-2.0, .10, H0 + .13), (2.0, .10, H0 + .13)], .86, 'stone', 1.33)
    # 栏杆：桥口留空
    sb = C.near(PL.B0); sl = C.near((PL.SLAB[0] + PL.SLAB[1]) / 2); lamps = []
    def rl(d, a, b, lan=0):
        q = np.append(np.arange(a, b - 1.2, 2.5), b); Y = np.array([np.concatenate(C.at(v)) for v in q]); lamps.extend(railing(g, np.column_stack([Y[:, :2] + np.stack([-Y[:, 3], Y[:, 2]], 1) * d, np.full(len(q), H0 + .13)]), .86, 'stone', 2.5, lan=lan))
    rl(1.78, .3, sb - 1.95, 3); rl(1.78, sb + 1.95, sl - 1.55, 3); rl(1.78, sl + 1.55, C.len - .3, 3); s0 = C.near((-20.0, 13.4)); rl(-1.78, s0, sb - 1.95, 3); rl(-1.78, sb + 1.95, sl - 1.55, 3); s1 = C.near((17.8, -29.0)); rl(-1.78, sl + 1.55, s1, 0); lamps[:] = [p for p in lamps if np.linalg.norm(p[:2] - PL.B0) < 17]
    # 碰撞：水道两侧各一道看不见的高墙，防止翻进水里
    for d, a, b in ((1.78, 0, sb - 1.62), (1.78, sb + 1.62, sl - 1.3), (1.78, sl + 1.3, C.len), (-1.78, 0, sb - 1.62), (-1.78, sb + 1.62, sl - 1.3), (-1.78, sl + 1.3, C.len)):
        q = np.append(np.arange(a, b, 3.4), b); Y = np.array([np.concatenate(C.at(v)) for v in q]); g.cwall(np.column_stack([Y[:, :2] + np.stack([-Y[:, 3], Y[:, 2]], 1) * d, np.full(len(q), H0)]), 3.0)
    for i, p in enumerate(lamps):                           # 栏杆柱头的小灯笼，照着水面
        g.tube([p + [0, 0, .12], p + [0, 0, .62], p + [N[0][0] * 0, 0, .66]], .016, 4, P('iron')); lantern(g, p[0], p[1], p[2] + .60, .13, .30, ['ln_plain', 'ln_yel', 'ln_market'][i % 3], 7); L_.lamp(None, (p[0], p[1], p[2] + .35), '#FFB86B', 4.2, 'lantern')
    return lamps


# ---------------------------------------------------------------- 山的边墙
def hill(g, L_):
    Hh = PL.HILL; T_ = PL.TOP; y1 = lambda x: np.interp(x, [-72.6, -60, -46], [-3.0, -3.0, -1.8]); a, b = -51.75, -48.25
    rwall(g, [bs(5.3, -2.35), bs(5.3, -15.5), Hh[4], Hh[3], Hh[2], (b, y1(b))], H0, H1, 'stone'); rwall(g, [(a, y1(a)), Hh[1], Hh[0]], H0, H1, 'stone')
    yt = lambda x: np.interp(x, [-72.6, -50, -36], [-17.0, -16.4, -14.0]); rwall(g, [T_[4], T_[3], T_[2], (b, yt(b))], H1, H2, 'wood', ivy=.5); rwall(g, [(a, yt(a)), T_[0]], H1, H2, 'wood', ivy=.5)
    # 东墙：南口到石阶凹口，绕进去，再到望台
    ex = lambda y: float(np.interp(-y, [28, 36, 48, 60, 72.6], [.2, -1.8, -2.6, -2.8, -3.4])); rwall(g, [(ex(-72.6), -72.6), (ex(-60), -60), (ex(-52.6), -52.6)], H0, H2, 'stone'); rwall(g, [(ex(-52.6), -52.6), (-5.6, -52.6)], H0, H2, 'stone', pil=99, weep=False)
    rwall(g, [(-5.6, -52.6), (-5.6, -50.4), (-5.6, -38.6)], [H0, H0, H2 - .05], H2, 'stone', pil=4.5)
    # 石阶外侧的护墙，顶面随石阶爬升
    ya, yb = -50.55, -38.4; za, zb = H0 + .95, H2 + .95; P_ = [(ex(ya), ya), (ex(-44.5), -44.5), (ex(yb), yb)]; zz = lambda y: za + (zb - za) * (y - ya) / (yb - ya); q = np.array(P_, float); rwall(g, q, H0, [zz(p[1]) for p in P_], None, pil=4.0, cope=False)
    A = W('ashlar'); S = W('rubble')
    for i in range(2): (x0, y0), (x1, y_1) = P_[i], P_[i + 1]; g.quad((-3.0, y_1, zz(y_1) - .95 - .2), (-3.0, y0, zz(y0) - .95 - .1), (-3.0, y0, zz(y0)), (-3.0, y_1, zz(y_1)), S, ao=.9); g.quad((-3.04, y0, zz(y0) + .03), (x0 + .06, y0, zz(y0) + .03), (x1 + .06, y_1, zz(y_1) + .03), (-3.04, y_1, zz(y_1) + .03), A); g.quad((x0 + .06, y0, zz(y0) - .08), (x1 + .06, y_1, zz(y_1) - .08), (x1 + .06, y_1, zz(y_1) + .03), (x0 + .06, y0, zz(y0) + .03), A)
    g.quad((-3.04, ya, H0), (ex(ya) + .05, ya, H0), (ex(ya) + .05, ya, za + .03), (-3.04, ya, za + .03), A); g.quad((ex(yb), yb, H2), (-3.0, yb, H2), (-3.0, yb, zb + .03), (ex(yb), yb, zb + .03), A)
    rwall(g, [(ex(yb), yb), (ex(-36), -36), (.2, -28), bs(5.3, 17.0), bs(5.3, 2.35)], H0, H2, 'stone', ivy=.6)
    # 望台与主石阶之间
    s = np.array([5.3, 5.6, 11.2, 14.8, 20.2]); rwall(g, [bs(v, 2.35) for v in s], [H0, H0, H1 - .1, H1 - .1, H2 - .1], H2, 'stone', ivy=.2, pil=99, weep=False)
    # 主石阶西侧（半山一侧）与西石阶两侧
    rwall(g, [bs(11.2, -2.35), bs(5.6, -2.35), bs(5.3, -2.35)], [H1 - .1, H0, H0], H1, 'stone', ivy=.2, pil=99, weep=False)
    for x, up in ((a, 1), (b, 0)):
        P_ = [(x, -8.8), (x, -3.2), (x, y1(x))] ; zv = [H1 - .1, H0, H0]; rwall(g, P_ if up else P_[::-1], zv if up else zv[::-1], H1, 'stone', ivy=0, pil=99, weep=False)
        P_ = [(x, -17.2), (x, yt(x))]; rwall(g, P_ if up else P_[::-1], H2 - .5, H2, 'wood', ivy=0, pil=99, weep=False)
    # 街区外缘：南面临海、西面临郊
    rwall(g, [(-72.6, -72.6), (-24.4, -72.6), (ex(-72.6), -72.6)], H0, H2, 'solid', ivy=.3, seg=6); rwall(g, [(-72.6, -17.0), (-72.6, -72.6)], H0, H2, 'solid', ivy=.3, seg=6); rwall(g, [(-72.6, -3.0), (-72.6, -17.0)], H0, H1, 'solid', ivy=.3, seg=6)
    stair(g, 'grand1', rk='iron'); stair(g, 'grand2'); stair(g, 'west1'); stair(g, 'west2', cheek=(2, 2)); stair(g, 'east', rails=(1, 0), cheek=(1, 0))
    gapwall(g, np.array([-52.72, -18.44]), np.array([-52.62, -17.0]), H2, np.array([1., 0.]), 'plaster')      # 西石阶顶到屋后空地的缺口


def border(g):
    """西北段外墙：封住西边界。"""
    P_ = [(-72.6, 72.3), (-72.6, 3.6)]; r = g.rng
    with g.at(m=frame((-72.6, 37.95), (0, -1), H0)): a = 34.35; wall(g, -a, a, 0, 2.6, W('brick'), rows=False); wall_b = [(a, .2, 0), (-a, .2, 0), (-a, .2, 2.6), (a, .2, 2.6)]; g.quad(*wall_b, W('gbrick'), ao=.9); g.sweep([(.08, 0), (.08, .12), (-.28, .12), (-.28, 0)], [(-a, 0, 2.58), (a, 0, 2.58)], W('ashlar'), cap=True, prof_closed=True); g.boxes([[x - .22, -.10, 0, x + .22, 0, 2.6] for x in np.linspace(-a + .3, a - .3, 13)], W('ashlar'), 'yxX'); g.cbox(-a, 0, 0, a, .2, 4.0)


def build(g, L_, U, foots=()):
    from scipy import ndimage as nd
    W_ = seal.walls(U); m, ax = seal.raster(U, W_); f, _ = seal.flood(m, [(40, -8.8)], ax); up = np.ones_like(f); reach = {H0: (nd.binary_dilation(f, iterations=2), ax), H1: (up, ax), H2: (up, ax)}
    n = g.tris(); rep = {}
    def tick(k): nonlocal n; rep[k] = g.tris() - n; n = g.tris()
    with seeded(g, 'ground'): ground(g, U, reach, foots); ground_col(g); tick('ground')
    with seeded(g, 'canal'): canal(g, L_); tick('canal')
    with seeded(g, 'hill'): hill(g, L_); border(g); tick('hill')
    for i, (p, q, h, nn, k) in enumerate(W_):
        with seeded(g, f'gap{i}'): gapwall(g, p, q, h, nn, k)
    tick('gaps'); return rep, f, ax
