"""陈设：横街的灯笼串和灯串、电线杆与电线、街道家具、树、旗子、井盖、路网、声音、分区。"""
import collections
from layout import SIZE, WALKTHRU, TRUNK
from houses import spread
from marks import *

AA, BB, bs = PL.AA, PL.BB, PL.bs
LOCK = {'door', 'open', 'lat', 'plank', 'glass'}             # 不能挡的开间


class Grid:
    """街面层的占位图：墙、摊位、货架、已放的道具都算占住。"""

    def __init__(s, U, cell=.125):
        s.c = cell; s.n = int(146 / cell); s.ax = -73 + (np.arange(s.n) + .5) * cell; X, Y = np.meshgrid(s.ax, s.ax); s.Q = np.column_stack([X.ravel(), Y.ravel()]); s.m = {h: np.zeros((s.n, s.n), bool) for h in (H0, H1, H2)}
        for u in U: s.poly(PL.rect(*u[1], u[2], u[3], u[4]), u[5])
        wet = PL.inside(PL.CANAL.poly(1.95, 1.95), s.Q).reshape(s.n, s.n); s.m[H0] |= wet | PL.inside(PL.HILL, s.Q).reshape(s.n, s.n)

    def box(s, p): lo = np.clip(((np.min(p, 0) + 73) / s.c - 1).astype(int), 0, s.n); hi = np.clip(((np.max(p, 0) + 73) / s.c + 2).astype(int), 0, s.n); return slice(lo[1], hi[1]), slice(lo[0], hi[0])

    def cells(s, p):
        b = s.box(p); X, Y = np.meshgrid(s.ax[b[1]], s.ax[b[0]]); return b, PL.inside(p, np.column_stack([X.ravel(), Y.ravel()])).reshape(X.shape)

    def poly(s, p, h): b, m = s.cells(np.asarray(p, float)); s.m[h][b] |= m

    def cols(s, col):
        """把碰撞体的竖面和箱子投下来。"""
        for n, V, F in col:
            for f in F:
                p = V[f]; z0, z1 = p[:, 2].min(), p[:, 2].max()
                for h in s.m:
                    if z1 < h + .30 or z0 > h + 1.7 or (z1 - z0 < .05 and z1 - h < .3): continue
                    e = max(np.linalg.norm(p[1] - p[0]), np.linalg.norm(p[2] - p[0]), np.linalg.norm(p[2] - p[1])); k = min(60, max(2, int(e / .1))); a, b = np.meshgrid(np.linspace(0, 1, k + 1), np.linspace(0, 1, k + 1)); w = a + b <= 1.0001; a, b = a[w][:, None], b[w][:, None]; q = p[0] + (p[1] - p[0]) * a + (p[2] - p[0]) * b; q = q[(q[:, 2] > h + .30) & (q[:, 2] < h + 1.7)]
                    i = ((q[:, :2] + 73) / s.c).astype(int); i = i[((i >= 0) & (i < s.n)).all(1)]; s.m[h][i[:, 1], i[:, 0]] = True

    def disc(s, p, r, h): s.poly([(p[0] + r * math.cos(t), p[1] + r * math.sin(t)) for t in np.arange(10) * TAU / 10], h)

    def hit(s, p, h): b, m = s.cells(np.asarray(p, float)); return int((s.m[h][b] & m).sum())

    def dist(s, h):
        from scipy import ndimage as nd
        return nd.distance_transform_edt(~s.m[h]) * s.c

    def at(s, D_, p): i = np.clip(((np.asarray(p, float)[..., :2] + 73) / s.c).astype(int), 0, s.n - 1); return D_[i[..., 1], i[..., 0]]


def yaw_of(d): return math.degrees(math.atan2(d[0], d[1])) % 360


def hitwall(I, p, d, h=H0, lim=26., need=5.2):
    """从 p 沿 d 平着看出去的第一面墙：(距离, 地块信息)。墙不够高就算没有。"""
    p, d = np.asarray(p, float), np.asarray(d, float); best = (lim, None)
    for i in I['info']:
        if abs(i['h'] - h) > .1: continue
        q = i['poly']
        for a, b in zip(q, np.roll(q, -1, 0)):
            e = b - a; det = d[0] * -e[1] + e[0] * d[1]
            if abs(det) < 1e-9: continue
            w = a - p; t = (w[0] * -e[1] + e[0] * w[1]) / det; u = (d[0] * w[1] - d[1] * w[0]) / det
            if .05 < t < best[0] and -.001 <= u <= 1.001: best = (t, i)
    return best if best[1] is not None and best[1]['H'] >= need else (best[0], None)


def cable(g, a, b, sag, n=8, r=.011, col='black'):
    a, b = np.array(a, float), np.array(b, float); f = lambda t: a + (b - a) * t - np.array([0, 0, sag * 4 * t * (1 - t)]); g.tube([f(t) for t in np.linspace(0, 1, n)], r, 3, P(col)); return f


def hook(g, p, d):
    """墙上的挂钩：小铁板和圆环。d 为离墙方向。"""
    with g.at(p[0], p[1], p[2], rz=math.atan2(d[0], -d[1])): g.boxes([[-.05, -.03, -.09, .05, .02, .09]], P('steel2'), 'xXyzZ')


def light_pair(L_, a, b):
    """string_lights 两根对接：都从中点出发、朝向相反，这样不管道具往左伸还是往右伸都铺满。"""
    a, b = np.asarray(a, float), np.asarray(b, float); m = (a + b) / 2; d = (b - a)[:2]; L = np.linalg.norm(d); y = yaw_of(d / L) + 90; [L_.prop(None, 'string_lights', m, yaw=y + k, scale=round(L / 8, 3)) for k in (0, 180)]


def across(g, L_, I, c, t, kind, skew, i, lim=7.2):
    """横在街上的一道。"""
    n = np.array([-t[1], t[0]]); A = []
    for s in (1, -1):
        p = c + t * skew * s; r, w = hitwall(I, p, n * s)
        if w is None or r > lim: return False
        A.append((p + n * s * r, r, w))
    z = H0 + 4.75 + .12 * (i % 3); a, b = (np.array([*q[0], z]) for q in A); L = np.linalg.norm(b - a); u = (b - a) / L; [hook(g, q[0].tolist() + [z], -n * s) for q, s in zip(A, (1, -1))]
    if kind == 'S': m = (a + b) / 2 - [0, 0, .30]; cable(g, a, m, .05, 4); cable(g, m, b, .05, 4); light_pair(L_, a - [0, 0, .32], b - [0, 0, .32]); return True
    f = cable(g, a, b, .042 * L + .05, 9)
    if kind == 'L':
        k = max(3, int((L - 1.6) / 1.35) + 1); T_ = [.5 + (j - (k - 1) / 2) * 1.35 / L for j in range(k)]; [L_.prop(None, 'lantern_red', f(x) - [0, 0, .01], yaw=yaw_of(t)) for x in T_]
    if kind == 'B':
        cs = ['red', 'yellow', 'sky', 'offwhite', 'mint', 'pink']; k = int((L - .8) / .34)
        for j in range(k):
            x = .5 + (j - (k - 1) / 2) * .34 / L; p, q = f(x - .12 / L), f(x + .12 / L); v = (p + q) / 2 - [0, 0, .27]; C = P(cs[(j + i) % 6]); uv = [[(C.u, C.v0)] * 3]
            g.add([p, q, v], [[0, 1, 2]], uv, C.mat, wind=[0, 0, .8]); g.add([q, p, v], [[0, 1, 2]], uv, C.mat, wind=[0, 0, .8])
    return True


RADIAL = [('wall', 8, 'L'), ('wall', 58, 'L'), ('wall', 98, 'B'), ('wall', 134, 'L'), ('pole', (-11.0, 11.4), 'B'), ('hill', 200, 'L'), ('hill', 223, 'B'), ('hill', 246, 'L'), ('pole', (12.4, -12.6), 'B'), ('pole', (19.0, -8.6), 'L'), ('wall', 344, 'L')]


def lantern_pole(g, L_, p, d, i):
    """广场边上的竹灯杆：石座、竹竿、横担上挂两只大灯笼。"""
    with g.at(p[0], p[1], H0, rz=math.atan2(d[0], -d[1])):
        g.prism([(.30 * math.cos(t), .30 * math.sin(t)) for t in np.arange(6) * TAU / 6], 0, .34, W('ashlar'), top=W('ashlar')); g.lathe([(.10, .30), (.13, .36), (.075, .46)], 7, P('stone2'), True); g.cyl(0, 0, .34, .065, 5.4, 7, P('straw'), r2=.045); g.lathe([(.075, 2.0), (.085, 2.05), (.07, 2.10)], 7, P('tan'), True); g.lathe([(.07, 3.7), (.08, 3.75), (.065, 3.80)], 7, P('tan'), True)
        g.tube([(-.72, 0, 4.72), (.72, 0, 4.72)], .035, 5, P('straw'), cap=True); g.tube([(-.62, 0, 4.72), (0, 0, 5.2), (.62, 0, 4.72)], .010, 3, P('rust')); [lantern(g, s * .56, 0, 4.66, .21, .52, ('ln_market', 'ln_fu', 'ln_plain')[(i + (s > 0)) % 3], 10, tassel=True) for s in (-1, 1)]
        g.cbox(-.28, -.28, 0, .28, .28, 3); g.quad((-.14, -.075, 1.25), (.14, -.075, 1.25), (.14, -.075, 1.55), (-.14, -.075, 1.55), I('fu')) if i % 2 else None; L_.lamp(g, (0, 0, 4.0), '#FFA45C', 6.5, 'lantern')


def strings(g, L_, I, top):
    """横街的灯串，和从灯亭屋檐撒出去的八方灯。"""
    M = PL.MAIN; k = 0; seq = 'LSLSLBLSLLSL'
    for s in list(np.arange(8.0, 55, 6.4)) + list(np.arange(92.0, 137, 6.4)):
        c, t = M.at(s)
        for sk, ds in [(sk, ds) for sk in (.55, -.55, 1.5, -1.5, 2.4, -2.4) for ds in (0, .9, -.9, 1.8, -1.8, 2.6, -2.6)]:      # 正对着没有墙就斜着找
            c, t = M.at(s + ds)
            if across(g, L_, I, c, t, seq[k % 12], sk * (-1) ** k, k, 8.4): k += 1; break
    for n, S in (('west', (30, 42)), ('south', (14, 30)), ('lamp', (9, 16)), ('nw', (12, 26)), ('bath', (14, 34)), ('inner', (30, 52, 70))):
        for j, s in enumerate(S): any(across(g, L_, I, *PL.LANES[n].at(s + ds), 'LBS'[j % 3], sk, j + 1) for sk in (.3, -.3, 1.2, -1.2) for ds in (0, 1., -1., 2., -2.))
    C0 = np.array(top[:2]); done = 0
    for i, (kind, a, lit) in enumerate(RADIAL):
        if kind == 'pole': e = np.array(a, float); r = np.linalg.norm(e - C0); d = (e - C0) / r; z = 5.35; lantern_pole(g, L_, e, d, i)
        else:
            d = np.array([math.cos(math.radians(a)), math.sin(math.radians(a))])
            if kind == 'wall':
                r, w = hitwall(I, C0, d, lim=26.); z = H0 + 4.95
                if w is None: print('灯绳没有墙', a); continue
            else:                                           # 西南面没有房子，拉过水道系在山坡栏杆上
                r = 99
                for p, q in zip(PL.HILL[:-1], PL.HILL[1:]):
                    e = q - p; det = d[0] * -e[1] + e[0] * d[1]
                    if abs(det) < 1e-9: continue
                    v = p - C0; t = (v[0] * -e[1] + e[0] * v[1]) / det; u = (d[0] * v[1] - d[1] * v[0]) / det
                    if 0 < t < r and 0 <= u <= 1: r = t
                r += .12; z = (H2 if PL.inside(PL.TOP, (C0 + d * (r + .5))[None])[0] else H1) + .98
        L = r - 2.3; p0 = np.array([*(C0 + d * 2.3), 5.62]); p1 = np.array([*(C0 + d * r), z]); f = cable(g, p0, p1, .048 * L, 10); kind == 'wall' and hook(g, p1, -d); done += 1
        if lit == 'L': n = int((L - 2.2) / 2.0) + 1; [L_.prop(None, 'lantern_red', f(x) - [0, 0, .01], yaw=yaw_of(d) + 90) for x in (1.3 / L + (1 - 2.2 / L) * j / max(1, n - 1) for j in range(n))]
        else: n = int((L - 1.) / 1.0); bulbs(g, [f((j + .7) / n) - [0, 0, .05] for j in range(n)], ['bulb', 'warm', 'orange'][i % 3], .055)
    return k, done


def fronts(I): return {i['id']: i for i in I['info']}


def bays_of(i):
    """正面各开间的 (种类, 左, 右)。"""
    st = i['st']
    if 'bays' not in st: return []
    b = [x if len(x) > 2 else (*x, {}) for x in st['bays']]; m = st['trim'] == 'post'; return [(k, a, c) for (k, _, o), (a, c) in zip(b, spread(i['w'], b, .22 if m else .34, .16 if m else .30))]


def foot_(id, p, yaw, scale=1., pad=0.):
    w, d, _ = SIZE[id]; a = math.radians(yaw); n = np.array([math.sin(a), math.cos(a)]); u = np.array([-n[1], n[0]]); w, d = w * scale / 2 + pad, d * scale / 2 + pad; p = np.asarray(p[:2], float); return np.array([p - u * w - n * d, p + u * w - n * d, p + u * w + n * d, p - u * w + n * d])


def put_front(L_, G, i, id, side=0., log=None, scale=1.):
    """靠墙放一件：避开门和敞开的铺面，挑离 side 最近的空位。"""
    w, d, _ = SIZE[id]; bike = id[:4] == 'bike' and id != 'bike_rack'; a = math.radians(i['yaw']); n = np.array([math.sin(a), math.cos(a)]); u = np.array([-n[1], n[0]]); c = np.array(i['c']); bw, bd = (d, w) if bike else (w, d); W_ = i['w']; lock = [(x0 - .12, x1 + .12) for k, x0, x1 in bays_of(i) if k in LOCK]
    X = np.arange(-W_ / 2 + bw / 2 + .12, W_ / 2 - bw / 2 - .11, .1); X = X[np.argsort(np.abs(X - side * W_ / 2))]
    for x in X:
        if any(x + bw / 2 > p and x - bw / 2 < q for p, q in lock): continue
        for off in (.12, .22, .34):
            p = c + u * x + n * (bd / 2 + off); y = i['yaw'] + ((90 if x > 0 else -90) if bike else 0); f = foot_(id, p, y, scale, .03)
            if G.hit(f, i['h']) == 0: L_.prop(None, id, (*p, i['h']), yaw=y, scale=scale); G.poly(f, i['h']); return p
    log is not None and log.append(f'{i["id"]}:{id}'); return None


def put_free(L_, G, id, P_, log=None, pad=.05, scale=1., **kw):
    """P_ 里第一处放得下的位置。"""
    for x, y, z, yaw in P_:
        f = foot_(id, (x, y), yaw, scale, pad) if id not in TRUNK else None; h = min((H0, H1, H2), key=lambda t: abs(t - z))
        if f is None: r = TRUNK[id] * scale; f = np.array([(x + r * math.cos(t), y + r * math.sin(t)) for t in np.arange(8) * TAU / 8])
        if G.hit(f, h) == 0: L_.prop(None, id, (x, y, z), yaw=yaw, scale=scale, **kw); G.poly(f, h); return np.array([x, y, z])
    log is not None and log.append(f'{id}@{P_[0][0]:.0f},{P_[0][1]:.0f}'); return None


FRONT = dict(r1=[('planter', .9)], r2=[('vending_a', -1), ('bins', 1)], r3=[('bike_a', 1)], r4=[('pots', -1), ('pots', 1)], r6=[('bike_b', 1), ('pots', -1)], r7=[('planter', 0)], c1=[('mailbox', 1)], c2=[('pots', 1), ('bins', -1)], m3=[('vending_b', -1), ('pots', 1)], m4=[('bike_a', 1), ('bike_b', .4), ('bins', -1)], p1=[('pots', 1)], p3=[('claw_machine', -1), ('bike_b', 0)], p4=[('planter', 1), ('pots', -1)],
             n1=[('pots', 1)], n2=[('vending_b', 1), ('bins', -1)], n3=[('pots', 0)], n4=[('bike_a', 1)], n5=[('planter', 0)], n6=[('mailbox', 1), ('pots', -1)], w2=[('pots', -1)], w3=[('vending_a', 1), ('pots', -1)], w4=[('crates', 1), ('bike_b', -1)], w5=[('bins', 1)], w6=[('planter', 0)], w7=[('pots', -1), ('pots', 1)], bath=[('bike_a', -1), ('pots', 1)],
             k2=[('pots', 1), ('bike_b', -1)], k1=[('boxes', -1), ('pots', 1)], i1=[('bike_a', 0), ('pots', -1)], i2=[('vending_b', 0)], i3=[('pots', 1), ('crates', -1)], i4=[('bike_b', 0)], i5=[('pots', 0), ('bins', 1)], i6=[('planter', 0)], i7=[('bike_a', 0)], i8=[('pots', 1), ('boxes', -1)], j1=[('pots', 0)], j2=[('crates', 0)], j3=[('pots', 1), ('bike_a', -1)], j4=[('pots', 0)],
             h1=[('pots', 1), ('bike_b', -1)], h2=[('vending_a', 0)], h3=[('pots', 0)], v1=[('boxes', 0)], v2=[('pots', 0)], v3=[('planter', 0), ('bike_a', 1)], v4=[('pots', 0)], v5=[('crates', 0), ('pots', 1)], u1=[('pots', 0)], u2=[('planter', 0)], u3=[('bins', 0)], u4=[('pots', 0)], q1=[('pots', 0), ('crates', 1)], q2=[('planter', 0)], t1=[('pots', 1), ('bike_b', -1)], t2=[('vending_b', -1), ('pots', 1)],
             o1=[('pots', 1)], o2=[('pots', 0), ('crates', 1)], o3=[('planter', 0)], l1=[('pots', 1), ('boxes', -1)], l2=[('bike_a', 0)], l3=[('pots', 0)], l4=[('planter', 0)], z1=[('pots', 0)], z2=[('bike_b', 0)], z3=[('pots', 0)], y2=[('pots', 0), ('bike_a', 1)], y3=[('vending_a', 0)], y4=[('planter', 0), ('pots', 1)], x1=[('pots', 0)], x2=[('crates', 0)], x3=[('pots', 0)],
             a1=[('pots', 0)], a2=[('planter', 0)], a3a=[('pots', 0)], a3b=[('pots', 0)], b1a=[('pots', 0)], b1b=[('bike_a', 0)], b2a=[('planter', 0)], b2b=[('pots', 0)], b3=[('pots', 0)], b4a=[('crates', 0)], b4b=[('pots', 0)], b5a=[('pots', 0)], b5b=[('planter', 0)], d1=[('pots', 0), ('bike_b', 1)], d2=[('planter', 0)], d3a=[('pots', 0)], d3b=[('vending_a', 0)], d4=[('pots', 0)], d5=[('pots', 0), ('boxes', 1)])


def lane_pt(n, s, side, off=.30, main=False):
    """小巷边上的点：side 1 左 -1 右，离边 off。"""
    L = PL.MAIN if main else PL.LANES[n]; c, t = L.at(s); q = np.array([-t[1], t[0]]) * side; p = c + q * (L.w / 2 - off); h = H2 if n in ('hillW', 'hillS', 'stairE') else H1 if n == 'half' else H0; return (*p, h, yaw_of(-q))


def furniture(g, L_, I, G):
    F_ = fronts(I); log = []; n0 = len(L_.props)
    for k, it in FRONT.items():
        for id, side in it: put_front(L_, G, F_[k], id, side, log)
    # —— 水边：长椅、复古灯
    sb = PL.CANAL.near(PL.B0)
    def bank(ds, back):
        c, t = PL.CANAL.at(sb + ds); n = np.array([-t[1], t[0]]); return (*(c + n * (1.9 + back)), H0, yaw_of(-n))
    for ds in (16.4, 19.6, -14.2): put_free(L_, G, 'bench_wood', [bank(ds + e, .75) for e in (0, .6, -.6, 1.2, -1.2)], log)
    for ds in (4.5, 14.9, 22.5, -4.7, -12.4, -20): put_free(L_, G, 'lamp_retro', [bank(ds + e, .35) for e in (0, .4, -.4, .8, -.8)], log)
    # —— 巷子里的灯
    for n, S in dict(west=(8, 22, 38), south=(8, 22, 36), bankN=(20, 33), bankE=(12, 26, 40), nw=(34, 52, 70, 88), bath=(24, 42), inner=(12, 38, 62), hillW=(8, 22, 38), hillS=(14, 32), half=(20, 40, 54)).items():
        for j, s in enumerate(S): put_free(L_, G, 'lamp_retro', [lane_pt(n, s + e, sg, .28) for e in (0, .5, -.5, 1., -1., 1.6, -1.6, 2.2, -2.2) for sg in ((1, -1) if j % 2 else (-1, 1))], log)
    # —— 南小场和石板桥东头：灯杆、矮灯
    for i, P_ in enumerate((((7.2, -35.4), (7.8, -34.6), (6.4, -36.4), (8.6, -35.8)), ((26.0, -19.8), (25.4, -20.8), (26.8, -18.6), (19.0, -16.4)))):
        for p in P_:
            f = np.array(p) + .42 * np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)])
            if G.hit(f, H0) == 0: lantern_pole(g, L_, np.array(p, float), np.array([math.cos(.6 + 2 * i), math.sin(.6 + 2 * i)]), i); G.poly(f, H0); break
        else: log.append(f'灯杆{i}')
    for P_ in ([(-1.9, -31.6), (-2.4, -30.4), (-1.6, -33.0)], [(9.6, -38.4), (8.6, -39.0), (10.4, -37.4)], [(12.6, -34.4), (12.2, -33.4), (12.9, -35.4)]): put_free(L_, G, 'lamp_retro', [(*p, H0, 45) for p in P_], log)
    # —— 广场与街口
    for id, P_ in (('notice_board', [(20.9, 5.0, H0, 262), (20.6, 3.6, H0, 262), (19.9, -5.6, H0, 318)]), ('phone_booth', [(49.4, -9.9, H0, 8), (49.8, -10.4, H0, 8), (48.9, -10.6, H0, 8), (34.7, -12.8, H0, 6)]), ('cafe_set', [(17.0, -10.6, H0, 20), (17.2, -11.2, H0, 20)]), ('parasol_set', [(12.6, -4.9, H0, 0), (13.2, -5.4, H0, 0)]), ('parasol_set', [(-3.6, 11.6, H0, 0), (-4.4, 11.0, H0, 0), (-4.0, 12.6, H0, 0)]), ('cafe_set', [(-6.0, 13.6, H0, 40), (-5.4, 14.2, H0, 40)]),
                   ('bike_rack', [(66.6, 4.0, H0, 180), (62.0, 4.2, H0, 180), (57.5, 4.0, H0, 190)]), ('gacha', [(17.6, 15.9, H0, 216), (13.2, 19.2, H0, 216)]), ('road_mirror', [(17.5, 11.9, H0, 230), (18.6, 12.4, H0, 230), (19.6, 12.6, H0, 230)]), ('cone', [(-70.2, 1.5, H0, 90)]), ('cone', [(-70.2, -1.5, H0, 90)]), ('cone', [(1.3, -70.4, H0, 0)]), ('cone', [(-1.3, -70.4, H0, 0)]), ('bins', [(1.6, 18.6, H0, 300), (2.4, 19.4, H0, 300)]), ('boxes', [(5.2, -33.6, H0, 40), (4.4, -34.6, H0, 40)])): put_free(L_, G, id, P_, log)
    # —— 摊位旁的立旗
    import market as K
    for k in ('skewer', 'tako', 'chick', 'ice', 'syrup', 'iron', 'fish', 'ring', 'potato', 'oden'):
        x, y, yaw, z = K.POS[k]; l, r, f, b = K.FOOT[k]; a = math.radians(yaw); n = np.array([math.sin(a), math.cos(a)]); u = np.array([-n[1], n[0]]); put_free(L_, G, 'flag', [(*(np.array([x, y]) + u * q - n * v), H0, yaw) for v in (f + .5, f + .2, f + .9, b * .5) for q in (l - .35, r + .35, l - .6, r + .6)], log)
    # —— 山上：炮台望台
    for t in (5.2, 9.0, 12.8): put_free(L_, G, 'bench_wood', [(*bs(7.0 + e, t), H2, yaw_of(-AA)) for e in (0, .3, .6)], log)
    for s, t in ((6.6, 3.3), (6.6, 15.4), (13.2, 3.4)): put_free(L_, G, 'lamp_retro', [(*bs(s, t + e), H2, yaw_of(-AA)) for e in (0, .4, -.4, .8)], log)
    put_free(L_, G, 'planter', [(*bs(6.3, 7.1), H2, yaw_of(-AA))], log); put_free(L_, G, 'planter', [(*bs(6.3, 10.9), H2, yaw_of(-AA))], log); put_free(L_, G, 'vending_b', [(*bs(16.2, 16.2), H2, yaw_of(-BB)), (*bs(15.0, 16.0), H2, yaw_of(-BB))], log); put_free(L_, G, 'bins', [(*bs(14.6, 16.4), H2, yaw_of(-BB)), (*bs(13.4, 16.2), H2, yaw_of(-BB))], log)
    return len(L_.props) - n0, log


def trees(L_, I, G):
    """樱花镇住几个角，院子里的树从屋顶后面冒出来。"""
    log = []; n0 = len(L_.props); A = [('sakura_b', [(*bs(9.6, 14.6), H2, 30), (*bs(10.2, 14.0), H2, 30)], 1.), ('sakura_a', [(*bs(11.0, 5.0), H2, 120), (*bs(11.6, 5.6), H2, 120)], .95), ('sakura_c', [(-9.2, 13.6, H0, 0), (-8.6, 13.0, H0, 0), (-8.0, 14.4, H0, 0)], .9), ('ginkgo', [(2.2, -34.6, H0, 0), (7.0, -33.8, H0, 0), (5.8, -36.0, H0, 0)], 1.), ('sakura_c', [(*bs(24.4, -7.4), H2, 0), (*bs(25.4, -7.8), H2, 0)], 1.), ('sakura_young', [(47.6, -2.6, H0, 0), (48.4, -2.2, H0, 0)], .9), ('sakura_b', [(-46.0, 6.6, H0, 0), (-45.0, 7.4, H0, 0), (-48.0, 7.6, H0, 0)], .95), ('pine', [(-59.6, -21.6, H2, 0), (-57.4, -21.2, H2, 0)], .9), ('sakura_a', [(-22.0, -66.6, H2, 0), (-24.4, -67.4, H2, 0)], 1.)]
    [put_free(L_, G, k, P_, log, scale=s) for k, P_, s in A]
    from scipy import ndimage as nd
    fl = np.kron(nd.binary_dilation(I['flood'], iterations=5), np.ones((2, 2), bool)); D = G.dist(H0); D = np.where(fl, 0, D); r = np.random.default_rng(17); sp = ['tree_green_a', 'sakura_b', 'ginkgo', 'tree_green_b', 'pine', 'sakura_a', 'tree_green_a', 'bamboo', 'tree_green_b', 'sakura_c']; got = []; ys, xs = np.nonzero(D > 1.5); o = np.argsort(-(D[ys, xs] + r.random(len(ys)) * .8))
    for k in o:
        p = np.array([G.ax[xs[k]], G.ax[ys[k]]])
        if abs(p).max() > 69 or any(np.linalg.norm(p - q) < 9.5 for q in got): continue
        got.append(p); id = sp[len(got) % 10]; L_.prop(None, id, (*p, H0), yaw=float(r.integers(360)), scale=round(float(min(1.15, .75 + .12 * D[ys[k], xs[k]])), 2)); G.disc(p, .5, H0)
        if len(got) >= 17: break
    return len(L_.props) - n0, log


CHAINS = [(3, [('r1', 'r2'), ('r3', 'r4'), ('r5', 'r6'), ('r7', None)]), (3, [('n1', 'n2'), ('n3', None), ('n5', 'n6')]), (2, [('i1', 'i2'), ('i3', 'i4'), ('i5', 'i6'), ('i7', 'i8')]), (2, [('l1', 'l2'), ('l2', 'l3')]), (2, [('h1', 'h2'), ('h2', 'h3'), ('v1', 'v2'), ('v3', 'v4')]), (2, [('b1a', 'b1b'), ('b2a', 'b2b')]), (2, [('d1', 'd2'), ('d3a', 'd3b')]), (2, [('y3', 'y4'), ('y2', 'y3')])]


def poles(g, L_, I, G):
    """电线杆立在两家之间，电线一路牵过去，再分一根进屋。"""
    F_ = fronts(I); log = []; cnt = 0
    for nw, ch in CHAINS:
        Q = []
        for a, b in ch:
            i = F_[a]; q = i['poly'][:2]; yaw = i['yaw']; n = np.array([math.sin(math.radians(yaw)), math.cos(math.radians(yaw))])
            if b: r = F_[b]['poly'][:2]; k = min(((np.linalg.norm(x - y), tuple((x + y) / 2)) for x in q for y in r)); m = np.array(k[1])
            else: m = q[1] if abs(q[1][0]) + abs(q[1][1]) < abs(q[0][0]) + abs(q[0][1]) else q[0]
            u = np.array([-n[1], n[0]]); p = put_free(L_, G, 'utility_pole', [(*(m + n * o + u * e), i['h'], yaw) for o in (.30, .42) for e in (0, .3, -.3, .6, -.6, .9, -.9, 1.3, -1.3)], log, pad=.02)
            if p is not None: Q.append((p, n, i)); cnt += 1
        for (p, n, i), (q, m, j) in zip(Q[:-1], Q[1:]):
            L = np.linalg.norm(q - p); d = (q - p)[:2] / L; s = np.array([-d[1], d[0]])
            for k in range(nw): z = 8.35 - .32 * k; o = (.36 if k % 2 else -.36) * (k < 2); cable(g, (*(p[:2] + s * o), p[2] + z), (*(q[:2] + s * o), q[2] + z), .028 * L + .05 * k, 7, .012)
        for p, n, i in Q[::2]: r = np.array(i['c']); e = (r - p[:2]) / max(np.linalg.norm(r - p[:2]), .1); w = p[:2] + e * min(2.2, np.linalg.norm(r - p[:2])) - n * .3; cable(g, (*p[:2], p[2] + 7.4), (*w, i['h'] + min(i['H'] - .3, 5.4)), .22, 5, .010)
    return cnt, log


def decals(g):
    """井盖。"""
    for n, S in (('main', (12, 33, 50, 97, 121)), ('west', (18,)), ('south', (30,)), ('inner', (24, 60)), ('nw', (45, 90)), ('bath', (30,))):
        for s in S:
            L = PL.MAIN if n == 'main' else PL.LANES[n]; c, t = L.at(s); a = math.atan2(t[1], t[0]) + .2; r = .34
            with g.at(*c, H0 + .012, rz=a): g.quad((-r, -r, 0), (r, -r, 0), (r, r, 0), (-r, r, 0), I('manhole'))


def well(g, L_, G, c, yaw):
    """老井：石井圈、小瓦顶、辘轳，旁边是洗衣盆、晾衣绳和长凳。"""
    ring = lambda r, n=8: [(r * math.cos(t), r * math.sin(t)) for t in np.arange(n) * TAU / n + TAU / (2 * n)]
    with g.yaw(*c, H0, yaw), g.tagged('well'):
        A, wd = W('ashlar'), D('beam_w'); g.prism(ring(1.5), -.02, .08, A, top=P('stone1')); g.lathe([(.76, .08), (.74, .64)], 12, W('rubble'), False); g.lathe([(.82, .62), (.82, .78), (.48, .78), (.48, .16)], 12, A, False); g.disc(0, 0, .34, .48, 12, P('navy'), ao=.75)
        for x in (-.94, .94): g.bx(x - .06, -.06, .08, x + .06, .06, 2.1, wd, bev=.012, skip='zZ'); g.boxes([[x - .045, -.60, 2.02, x + .045, .60, 2.11]], wd, 'xXyYz')
        gable(g, -1.12, 1.12, -.60, .60, 2.12, 32, ov=.16, os_=.10, col='grey', wood=wd, q=1, vent=False); g.tube([(-1.0, 0, 1.70), (1.0, 0, 1.70)], .055, 8, D('beam_l'), cap=True); g.tube([(1.0, 0, 1.70), (1.14, 0, 1.70), (1.14, 0, 1.46), (1.27, 0, 1.46)], .018, 5, P('iron'))
        g.tube([(.04, 0, 1.70), (.04, 0, 1.12)], .012, 4, P('straw')); bucket(g, .04, 0, .86, .14, .22, 'wood2', 'sky'); [g.lathe([(.062, 0), (.075, .02), (.075, .07), (.062, .09)], 8, P('straw'), True, 0, 0, 0) for _ in ()]
        lantern(g, 0, -.62, 1.98, .15, .36, 'ln_plain', 9, tassel=True); L_.lamp(g, (0, -1.0, 1.75), '#FFBE78', 7., 'lantern')
        tub(g, -1.42, -1.35, 0, .42, .24, fill=P('sky')); bucket(g, -.80, -1.52, 0, .15, .28, 'steel', 'sky'); stool(g, -1.95, -.90, 0, .26, .17, 'wood2', 'wood2')
        with g.at(-1.36, -1.28, .10, rx=-.45): g.boxes([[-.15, -.012, 0, .15, .012, .52]], D('beam_l'), 'xXyYZ'); g.boxes([[-.12, -.022, .08 + .05 * k, .12, -.012, .10 + .05 * k] for k in range(7)], D('beam_l'), 'yZ')
        for x in (-1.75, 1.75): g.cyl(x, 1.62, 0, .04, 2.05, 6, wd); g.cbox(x - .08, 1.54, 0, x + .08, 1.70, 2)
        laundry(g, -1.70, 1.70, 1.62, 1.96, dens=.85); bench(g, 1.72, -1.30, 0, 1.3, .34, .43, rz=.55); [pot(g, x, y, 0, r, k, q=2) for x, y, r, k in ((1.35, .85, .19, 'azalea'), (1.72, .55, .14, 'flowers'), (-1.55, .70, .17, 'bush2'))]
        g.cprism(ring(.82), 0, .8); g.cprism([(-1.42 + x, -1.35 + y) for x, y in ring(.44)], 0, .3)
        with g.at(1.72, -1.30, 0, rz=.55): g.cbox(-.65, -.17, 0, .65, .17, .43); L_.stand(g, (-.25, 0, .43), 0, 'sit', 'elder')
        L_.spot(g, 'old_well', 'look', '老井', (.35, -1.95, 0), math.pi); L_.stand(g, (-1.42, -2.10, 0), math.pi, 'work', 'elder')
    G.disc(c, 2.35, H0)


def ringtree(g, L_, G, c):
    """石板桥东头的大樱花树，树下一圈木凳。"""
    with g.at(*c, H0), g.tagged('ringtree'):
        n = 12; ang = np.arange(n) * TAU / n + TAU / (2 * n); S = D('plank')
        for r0, r1 in ((.66, .83), (.86, 1.03), (1.06, 1.23)): g.lathe([(r1, .385), (r1, .43), (r0, .43), (r0, .385)], n, S, False, a0=ang[0])
        for t in ang[::2]:
            with g.at(rz=t): g.boxes([[.70, -.035, 0, .76, .035, .385], [1.12, -.035, 0, 1.18, .035, .385], [.76, -.03, .32, 1.12, .03, .385]], D('beam_d'), 'yYz')
        g.lathe([(.60, 0), (.60, .10), (.50, .12), (.46, .05)], n, W('ashlar'), False, a0=ang[0]); g.cprism([(1.23 * math.cos(t), 1.23 * math.sin(t)) for t in ang], 0, .43)
        for t, w in ((3.6, 'student'), (4.15, 'student'), (1.9, 'elder')): L_.stand(g, (.98 * math.cos(t), .98 * math.sin(t), .43), t + math.pi / 2, 'sit', w)
        L_.spot(g, 'sakura_ring', 'sit', '樱花树下的圈凳', (.98 * math.cos(2.9), .98 * math.sin(2.9), .43), 2.9 + math.pi / 2)
    L_.prop(None, 'sakura_a', (*c, H0), yaw=60., scale=1.05); G.disc(c, 1.7, H0)


def fall(P_, z, p, R_): return np.clip(1 - np.sqrt(((P_ - p[:2]) ** 2).sum(1) + (p[2] - z - 1.) ** 2) / R_, 0, 1) ** 1.5


def field(L_, P_, z):
    """P_ 各点离地 1 米处的照度。"""
    return sum((fall(P_, z, p, R_) for p, R_ in [(l['p'], l['range']) for l in L_.lamps] + [(p['p'] + np.array([0, 0, 2.95]), 8.5) for p in L_.props if p['id'] == 'lamp_retro']), np.zeros(len(P_)))


def armlamp(g, L_, z, col):
    """墙上伸出来的搪瓷弯臂灯。"""
    g.boxes([[-.05, -.03, z - .02, .05, 0, z + .20]], P('iron'), 'xXyzZ'); g.tube([(0, -.02, z + .10), (0, -.24, z + .30), (0, -.50, z + .30), (0, -.60, z + .16)], .016, 3, P('iron')); cone_lamp(g, 0, -.60, z, .18, col, n=7); L_.lamp(g, (0, -.62, z - .15), '#FFCB8C', 7.4, 'street')


def lanelamps(g, L_, I, G):
    """还黑着的路段：就近找墙。侧墙挂弯臂灯，门面在檐下吊一盏；山上没有墙，立一根矮灯。"""
    from scipy.spatial import cKDTree
    n = 0; log = []
    for nm in ('hillW', 'hillS', 'half', 'stairE'):
        l = PL.LANES[nm]
        for s in np.arange(3., l.len - 1, 2.):
            c, t = l.at(s); h = H1 if nm == 'half' else H2
            if field(L_, c[None], h)[0] < .10 and put_free(L_, G, 'lamp_retro', [lane_pt(nm, float(np.clip(s + e, .5, l.len - .5)), sg, o) for o in (-.32, .28) for e in (0, .8, -.8, 1.6, -1.6) for sg in (1, -1)], log) is not None: n += 1
    ys, xs = np.nonzero(I['flood']); P_ = np.stack([I['ax'][xs], I['ax'][ys]], 1); k = np.unique(np.round(P_ / .9).astype(int), axis=0, return_index=True)[1]; C = P_[np.sort(k)]; C = C[np.abs(C).max(1) < 70]; nb = cKDTree(C).query_ball_point(C, 2.6); no = np.zeros(len(C), bool); W_ = []; m = 0; lum = field(L_, C, H0)
    for i in I['info']:
        q = i['poly']; cen = q.mean(0)
        if abs(i['h'] - H0) > .1 or i['id'] in ('bath', 'ramen', 'k1'): continue
        for e, (a, b) in enumerate(zip(q, np.roll(q, -1, 0))):
            u = (b - a) / np.linalg.norm(b - a); v = np.array([u[1], -u[0]]); v = v if (a - cen) @ v > 0 else -v; front = ((a + b) / 2 - i['c']) @ np.array([math.sin(math.radians(i['yaw'])), math.cos(math.radians(i['yaw']))]) > .4 * i['d']; W_.append((a, u, float(np.linalg.norm(b - a)), v, front, i))
    while m < 44:
        E = lum < .055; sc = np.array([E[q].sum() for q in nb]) * ~no; j = int(sc.argmax()); best = None
        if sc[j] < 10: break
        for a, u, ln, v, front, i in W_:
            d = (C[j] - a) @ v; awn = i['st'].get('awn')
            if not .3 < d < 4.8 or ln < 2.2 or (front and (not awn or i['st'].get('lan') or 'f1' not in i['st'])): continue
            t = float(np.clip((C[j] - a) @ u, .9, ln - .9)); q = a + u * t; D_ = float(np.linalg.norm(q - C[j]))
            if D_ < 5. and (best is None or D_ < best[0]) and abs(hitwall(I, C[j], (q - C[j]) / D_, lim=D_ + 1., need=0)[0] - D_) < .12: best = (D_, q, v, front, i, awn)
        if best is None: no[nb[j]] = True; continue
        _, q, v, front, i, awn = best; col = ['dkgreen', 'navy', 'red2', 'dkgreen'][m % 4]; m += 1
        with g.yaw(q[0], q[1], H0, yaw_of(v)):
            if front: f1 = i['st']['f1']; z1 = f1 + (-.03 if awn == 'pent' else -.27 if awn.startswith('tin') else -.33); cone_lamp(g, 0, -.55, f1 - .74, .16, col, top=z1, n=7); L_.lamp(g, (0, -.58, f1 - .86), '#FFCB8C', 6.6, 'street')
            else: armlamp(g, L_, min(3.42, i['H'] - .55), col)
        lum += fall(C, H0, L_.lamps[-1]['p'], L_.lamps[-1]['range'])
    return n, m, log


def green(L_, I, G):
    """山上的草地和水边空地：树、树篱、灌木、花草。全是公共道具，不占本块面数。"""
    r = np.random.default_rng(23); n0 = len(L_.props); Ls = [PL.LANES[n] for n in ('hillW', 'hillS', 'half', 'stairE')]; pts = np.vstack([l.p for l in Ls]); hw = np.concatenate([np.full(len(l.p), l.w / 2) for l in Ls]); log = []
    gap = lambda q: float((np.linalg.norm(pts - q, axis=1) - hw).min()); foot = [np.array(p) for a, b, *_ in PL.STAIRS.values() for p in (a, b)]; tree = [p['p'][:2] for p in L_.props if p['id'] in TRUNK]
    def plat(q): s, t = (q - PL.B0) @ AA, (q - PL.B0) @ BB; return 4.8 < s < 18.6 and 1.8 < t < 18.
    X = np.stack(np.meshgrid(np.arange(-71, 2, .75), np.arange(-71, 4, .75)), -1).reshape(-1, 2) + r.uniform(-.3, .3, (100 * 98, 2))[:len(np.arange(-71, 2, .75)) * len(np.arange(-71, 4, .75))]
    X = X[PL.inside(PL.HILL, X)]; X = X[r.permutation(len(X))]; X = [(q, H2 if PL.inside(PL.TOP, q[None])[0] else H1) for q in X if not plat(q) and min(np.linalg.norm(q - f) for f in foot) > 3.2]
    D_ = {h: G.dist(h) for h in (H0, H1, H2)}; k = 0; sp = ['sakura_c', 'tree_green_a', 'sakura_a', 'ginkgo', 'sakura_b', 'tree_green_b']
    for q, h in X:                                          # 树：离房子两米半，离别的树七米
        if k < 10 and gap(q) > .9 and G.at(D_[h], q) > 2.5 and all(np.linalg.norm(q - t) > 7. for t in tree): L_.prop(None, sp[k % 6], (*q, h), yaw=float(r.integers(360)), scale=round(float(r.uniform(.72, .95)), 2)); tree.append(q); G.disc(q, .5, h); k += 1
    c = 0
    for nm in ('hillW', 'hillS', 'half'):                   # 路边的树篱，三五段一组
        l = PL.LANES[nm]
        for sg in (1, -1):
            for s in np.arange(2.5, l.len - 2, 2.08):
                if math.sin(s * .33 + sg * 1.3 + l.len) < .15: continue
                x, y, h, yaw = lane_pt(nm, s, sg, -.62)[:4]; q = np.array([x, y]); a = math.radians(yaw); o = -np.array([math.sin(a), math.cos(a)])
                if gap(q) > .45 and not plat(q) and min(np.linalg.norm(q - f) for f in foot) > 3. and G.at(D_[h], q + o * 1.7) > .5 and put_free(L_, G, 'hedge', [(x, y, h, yaw)], log, pad=.04) is not None: c += 1
    D_ = {h: G.dist(h) for h in (H0, H1, H2)}; got = []; m = 0; ids = ['bush_round', 'flowers_a', 'grass', 'flowers_b', 'bush_round', 'grass', 'flowers_a']
    for q, h in X:                                          # 花草成丛：贴着墙脚、树根和路边
        if m >= 64: break
        e = float(G.at(D_[h], q)); f = gap(q)
        if e < .62 or f < .55 or (e > 1.25 and f > 1.3 and min(np.linalg.norm(q - t) for t in tree) > 1.6) or any(np.linalg.norm(q - w) < 1.15 for w in got): continue
        L_.prop(None, ids[m % 7], (*q, h), yaw=float(r.integers(360)), scale=round(float(r.uniform(.75, 1.1)), 2)); got.append(q); m += 1
    from scipy import ndimage as nd                         # 平地上走不进去的空院、水边
    fl = np.kron(nd.binary_dilation(I['flood'], iterations=2), np.ones((2, 2), bool)); near = nd.distance_transform_edt(~fl) * G.c; ys, xs = np.nonzero(~fl & (D_[H0] > .6) & (near < 7.)); u = 0
    for i in r.permutation(len(ys)):
        q = np.array([G.ax[xs[i]], G.ax[ys[i]]])
        if u >= 40: break
        if np.abs(q).max() > 70 or any(np.linalg.norm(q - w) < 1.7 for w in got): continue
        L_.prop(None, ids[u % 7], (*q, H0), yaw=float(r.integers(360)), scale=round(float(r.uniform(.8, 1.15)), 2)); got.append(q); u += 1
    return len(L_.props) - n0, dict(tree=k, hedge=c, plants=m, yard=u)


def petals(g, L_, G):
    """樱花树下落了一地，靠水的漂在水道上。"""
    r = np.random.default_rng(23); S = F('petals'); u0, v0, u1, v1 = S.r; C = PL.CANAL; n = 0
    def patch(q, z, w):
        with g.at(*q, z, rz=r.random() * TAU): g.add([(-w, -w, 0), (w, -w, 0), (w, w, 0), (-w, w, 0)], [[0, 1, 2, 3]], [[(u0, v0), (u1, v0), (u1, v1), (u0, v1)]], S.mat)
    for p in L_.props:
        if p['id'][:6] != 'sakura': continue
        c = p['p']; R = (3.1 if p['id'] != 'sakura_young' else 1.7) * p['scale']
        for k in range(8):
            a, w = 2.4 * k + .8 * r.random(), .55 + .3 * r.random(); q = c[:2] + R * (.42 + .75 * r.random()) * np.array([math.cos(a), math.sin(a)]); f = q + np.array([(-w, -w), (w, -w), (w, w), (-w, w)])
            if abs(q).max() < 72 and G.hit(f, min((H0, H1, H2), key=lambda t: abs(t - c[2]))) == 0: patch(q, c[2] + .006 + .002 * (n % 7), w); n += 1
        s, d = (float(v[0]) for v in C.project(c[None, :2]))
        if abs(d) < 6.5 and c[2] < 1:
            for e in (-4.2, -1.9, -.2, 1.6, 3.9, 6.8): m, t = C.at(min(max(s + e + r.random(), 1), C.len - 1)); patch(m + np.array([-t[1], t[0]]) * r.uniform(-.75, .75), PL.WATER + .012 + .0025 * (n % 9), .55 + .15 * r.random()); n += 1
    return n


def people(L_):
    """补几个站位和点。"""
    A = lambda p, y, pose, who, z=H0: L_.stand(None, (*p, z), pose=pose, who=who, yaw=y); ya = yaw_of(-AA)
    A(bs(6.35, 8.2), ya, 'lean', 'student', H2); A(bs(6.35, 8.95), ya, 'lean', 'student', H2); A(bs(7.0, 5.0), ya, 'sit', 'elder', H2 + .44); A((57.9, -20.5), 270, 'phone', 'adult'); A((44.6, 12.2), 90, 'stand', 'elder'); A((-30.5, 45.6), 200, 'chat', 'adult'); A((-31.4, 44.9), 60, 'chat', 'elder'); A((-15.4, 39.2), 180, 'stand', 'child'); A((.9, -44.0), 0, 'phone', 'student'); A((-40.0, .9), 80, 'stand', 'elder'); A((24.0, 44.4), 120, 'stand', 'child'); A((17.9, -4.6), 300, 'stand', 'student')
    L_.spot(None, 'wifi_hill', 'wifi', '望台信标', (*bs(12.6, 10.0), H2), yaw=ya); L_.spot(None, 'night_view', 'photo', '俯瞰夜市', (*bs(6.4, 11.9), H2), yaw=ya); L_.spot(None, 'hill_bench', 'sit', '望台长椅', (*bs(7.0, 8.7), H2 + .44), yaw=ya)
    for id, k, nm, pid, d in (('notice', 'board', '夜市告示栏', 'notice_board', .95), ('phone', 'phone', '老街电话亭', 'phone_booth', 1.0)):
        p = next((q for q in L_.props if q['id'] == pid), None)
        if p: a = math.radians(p['yaw']); L_.spot(None, id, k, nm, p['p'] + [d * math.sin(a), d * math.cos(a), 0], yaw=p['yaw'] + 180)
    L_.spot(None, 'talk_elder', 'talk', '巷口乘凉的老人', (44.6, 12.2, H0), yaw=90); L_.spot(None, 'talk_kid', 'talk', '追猫的小孩', (__import__('catpath').FR @ np.array([3.3, 2.3, 0., 1.]))[:3], yaw=200)
    for i, p, y in (('east', (69.4, 0, H0), 270), ('north', (0, 69.4, H0), 180), ('west', (-69.4, 0, H0), 90), ('south', (0, -69.0, H0), 0), ('plaza', (17.8, -3.0, H0), 308), ('hill', (*bs(21.6, 1.0), H2), yaw_of(-AA)), ('ramen', (-5.6, 16.9, H0), 330)): L_.spawns.append(dict(id=i, p=np.array(p, float), yaw=y))
    for k, p, r in (('street', (6.6, 6.2, 1.6), 24), ('street', (45, -7, 1.6), 22), ('street', (-3, 46, 1.6), 22), ('river', (*PL.B0, .2), 14), ('river', (*PL.CANAL.at(30)[0], .2), 14), ('river', (*PL.CANAL.at(105)[0], .2), 14), ('park', (-38, -40, 7), 24), ('shrine', (*bs(26.2, 0), 6.1), 12)):
        if not (k == 'shrine' and any(s['kind'] == 'shrine' for s in L_.sounds)): L_.sound(k, p, r)
    L_.areas = [dict(name=n, center=list(c), size=list(s)) for n, c, s in (('夜市广场', (5, 6), (34, 30)), ('老街东段', (47, -6), (52, 22)), ('老街北段', (-2, 47), (20, 52)), ('镜汤前庭', (42, -14), (16, 9)), ('猫院', (17, 32), (22, 16)), ('水边小广场', (6, -31), (17, 20)), ('内巷', (30, 30), (34, 34)), ('半山', (-45, -7), (50, 12)), ('土地庙', (-26, -19), (12, 12)), ('海湾望台', (-14, -68), (24, 9)), ('长屋坡', (-42, -40), (58, 46)))]


def mouths(L_):
    """四个口子往里 4 米，中间 6 米不放东西。"""
    keep = []
    for p in L_.props:
        x, y = p['p'][:2]; w = max(SIZE[p['id']][:2]) / 2 * p.get('scale', 1); lat, dep = (abs(y), 73 - abs(x)) if abs(x) > abs(y) else (abs(x), 73 - abs(y))
        if not (dep < 4.2 and lat - w < 3.05 and p['id'] not in WALKTHRU): keep.append(p)
    n = len(L_.props) - len(keep); L_.props[:] = keep; return n


def merge_lamps(L_, r=1.7):
    """挨得太近的灯合成一盏。"""
    out = []
    for l in L_.lamps:
        for o in out:
            if o['kind'] == l['kind'] and np.linalg.norm(o['p'] - l['p']) < r: o['p'] = (o['p'] + l['p']) / 2; o['range'] = max(o['range'], l['range']); break
        else: out.append(l)
    n = len(L_.lamps); L_.lamps = out; return n, len(out)


def build(g, L_, I):
    G = Grid(I['U']); G.cols(g.col); rep = {}
    for s in L_.stands: h = min((H0, H1, H2), key=lambda t: abs(t - s['p'][2])); G.disc(s['p'], .34, h)
    for s in L_.spots: h = min((H0, H1, H2), key=lambda t: abs(t - s['p'][2])); G.disc(s['p'], .45, h)
    for d in L_.doors: a = math.radians(d['yaw']); G.disc(d['p'][:2] + 1.0 * np.array([math.sin(a), math.cos(a)]), .9, H0)
    for p in L_.props: p['id'] not in WALKTHRU and G.poly(foot_(p['id'], p['p'], p['yaw'], p['scale'], .02), min((H0, H1, H2), key=lambda t: abs(t - p['p'][2])))
    G.disc(bs(12.6, 10.0), 1.35, H2); G.disc(bs(6.35, 8.5), .8, H2); G.disc(bs(6.4, 11.9), .5, H2)
    for p in ((17.8, -3.0), (69.4, 0), (0, 69.4)): G.disc(p, .8, H0)
    with g.tagged('dress'):
        well(g, L_, G, (-29.4, 40.4), 330); ringtree(g, L_, G, (22.8, -17.6))
        with g.yaw(*bs(4.55, -3.05), H0, yaw_of(-AA)): board(g, 0, 0, 1.02, 1.0, 'rd_god', D('beam_d'), legs=1.02); g.cbox(-.5, -.05, 0, .5, .05, 1.4)
        rep['strings'] = strings(g, L_, I, I['top']); rep['poles'] = poles(g, L_, I, G); rep['furniture'] = furniture(g, L_, I, G); rep['trees'] = trees(L_, I, G); rep['lanelamps'] = lanelamps(g, L_, I, G); rep['green'] = green(L_, I, G); decals(g); rep['petals'] = petals(g, L_, G)
    rep['mouths'] = mouths(L_); people(L_); rep['lamps'] = merge_lamps(L_); I['grid'] = G; rep['props'] = dict(collections.Counter(p['id'] for p in L_.props)); return rep
