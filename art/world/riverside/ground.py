"""地面、路缘、草丛，以及墙、台阶、栏杆这些反复用到的土建构件。

地面是一张带约束的三角网：铺装边线、图案线、水岸线和墙脚都是约束边，所以各种铺装严丝合缝，没有叠面。
"""
import math
import numpy as np
from scipy.spatial import cKDTree

import plan as pl
from kit import A, PI, TAU, Part, arc, boundary, cdt, contours, norm, rad, resample, simplify

H = lambda x, y: float(pl.height(np.array([x], float), np.array([y], float))[0])


class World:
    """收集器：静态模型、碰撞体、活动件。"""

    def __init__(s):
        s.main, s.soft, s.col, s.mov, s.count = Part(), Part(), Part(), {}, {}      # soft：不参与遮蔽的小件（路缘、草、花瓣）
        s.tags = []             # (是否软件, 到第几段为止, 标签)，体检时用来指回模块

    def add(s, part, x=0., y=0., z=0., yaw=None, k=1., tag='其他', soft=False):
        p = part if (x, y, z, yaw, k) == (0., 0., 0., None, 1.) else part.at(x, y, z, yaw, k)
        q = s.soft if soft else s.main; q.add(p); s.count[tag] = s.count.get(tag, 0) + p.tris(); s.tags.append((soft, len(q.b), tag)); return p

    def move(s, name, part, x, y, z, yaw=None):
        """活动件：几何留在自己的坐标里，原点就是转轴。"""
        s.mov[name] = (part.at(0, 0, 0, yaw), (x, y, z)); s.count['活动件'] = s.count.get('活动件', 0) + part.tris()

    # 碰撞体
    def cbox(s, c, size, yaw=None, R=None, mid=False):
        s.col.box(c, size, 'paint.white', 0, R=R, yaw=yaw, mid=mid, skip='' if mid else 'b')

    def ccyl(s, c, r, h, n=8, top=True):
        s.col.cyl(c, r, h, 'paint.white', n, bev=0, cap='t' if top else '')

    def cquad(s, *q):
        s.col.quads('paint.white', [q])

    def cwall(s, pts, zt, zb, t=.3, closed=False):
        wall(s.col, pts, zt, zb, t, 'paint.white', cope=None, closed=closed, dz=99, ds=1e9, top=True)


# ---------------------------------------------------------------- 土建构件
def miter(p, closed):
    d = norm(np.roll(p, -1, 0) - p)
    if not closed: d[-1] = d[-2]
    e = np.roll(d, 1, 0)
    if not closed: e[0] = d[0]
    r, q = np.stack([d[:, 1], -d[:, 0]], 1), np.stack([e[:, 1], -e[:, 0]], 1); m = norm(r + q)
    return d, m / np.maximum(np.einsum('ij,ij->i', m, r), .35)[:, None]


def wall(P, pts, zt, zb, t=.4, mat='stone.ashlar', cope=.06, ch=.12, closed=False, faces='lr', ends='ab', dz=.7, ds=1.6, zref=None, top=False, cmat='stone.cope', **k):
    """沿折线立的墙。zt / zb 是每个点的顶、底标高。右 r、左 l 是看着前进方向。cope 是压顶每边挑出多少。"""
    p = A(pts, float)[:, :2]; n = len(p); zt = np.broadcast_to(np.asarray(zt, float), n); zb = np.broadcast_to(np.asarray(zb, float), n)
    q = np.c_[p, zt, zb]; q = resample(q, ds, closed) if ds < 1e8 else q; p, zt, zb = q[:, :2], q[:, 2], q[:, 3]
    d, m = miter(p, closed); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    if closed: s = np.r_[s, s[-1] + np.linalg.norm(p[0] - p[-1])]
    rows = max(1, int(math.ceil((zt - zb).max() / dz))); v = np.linspace(0, 1, rows + 1); zref = zb.min() if zref is None else zref
    for sd, f in ((1, 'r'), (-1, 'l')):
        if f not in faces: continue
        b = p + m * sd * t / 2; z = zb[:, None] + (zt - zb)[:, None] * v
        G = np.stack([np.repeat(b[:, :1], rows + 1, 1), np.repeat(b[:, 1:], rows + 1, 1), z], -1); zz = np.concatenate([z, z[:1]]) if closed else z
        P.grid(G, mat, cu=closed, flip=sd < 0, ang=30, ST=np.stack([np.repeat(s[:, None], rows + 1, 1), zz - zref], -1), **k)
    L, R = p - m * t / 2, p + m * t / 2; c3 = lambda a, z: (a[0], a[1], z)
    if not closed:
        if 'a' in ends: P.quads(mat, [[c3(L[0], zb[0]), c3(R[0], zb[0]), c3(R[0], zt[0]), c3(L[0], zt[0])]], **k)
        if 'b' in ends: P.quads(mat, [[c3(R[-1], zb[-1]), c3(L[-1], zb[-1]), c3(L[-1], zt[-1]), c3(R[-1], zt[-1])]], **k)
    if top:
        G = np.stack([np.c_[R, zt], np.c_[L, zt]], 1); P.grid(G, mat, cu=closed, **k)
    if cope is not None:
        coping(P, np.c_[p, zt], t + 2 * cope, ch, closed, cmat, ext=0 if closed else cope)
    return P


def coping(P, pts, w, h, closed=False, mat='stone.cope', c=.022, ext=0., under=True):
    """压顶石：上沿倒角。"""
    p = A(pts, float)
    if ext and not closed:
        p = p.copy(); p[0] -= norm(p[1] - p[0]) * ext; p[-1] += norm(p[-1] - p[-2]) * ext
    a = w / 2; f = [(-a, 0), (a, 0), (a, h - c), (a - c, h), (c - a, h), (-a, h - c)]
    e = mat if mat.startswith('paint') else mat.split('.')[0] + '.edge'
    return P.sweep(p, f, mat, closed=closed, mats=[mat if under else None, mat, e, mat, e, mat])


def stairs(P, W, o, f, width, risers, rise, tread, land=0., nx=3, top=.3, tm='stone.slab', rm='stone.riser', nos=.018, ramp=True, cw=None, art=None):
    """往上走的台阶。o 是第一级踢面底边中点，f 是上行方向。返回 (顶端的 s, z)。"""
    o = A(o, float); f = norm(A([f[0], f[1], 0.])); z = A([0, 0, 1.]); r = np.cross(f, z); u = np.linspace(-width / 2, width / 2, nx + 1)
    pt = lambda a, s, h: o + r * a + f * s + z * h
    s = h = 0.; T, R, E, st, done = [], [], [], [], []
    for i, n in enumerate(risers):
        s0, h0 = s, h
        for j in range(n):
            last = j == n - 1; dp = tread if not last else (top if i == len(risers) - 1 else land)
            if art is not None:          # 踢面上的像素画：同色的连成一条
                row = art[len(done)]; w = width / len(row); k = 0; done.append(1)
                while k < len(row):
                    e = k
                    while e < len(row) and row[e] == row[k]: e += 1
                    a, b = -width / 2 + k * w, -width / 2 + e * w; P.quads(row[k], [[pt(a, s, h), pt(b, s, h), pt(b, s, h + rise - nos), pt(a, s, h + rise - nos)]], r=1.); k = e
            for a, b in zip(u[:-1], u[1:]):
                if art is None: R.append([pt(a, s, h), pt(b, s, h), pt(b, s, h + rise - nos), pt(a, s, h + rise - nos)])
                E.append([pt(a, s, h + rise - nos), pt(b, s, h + rise - nos), pt(b, s + nos, h + rise), pt(a, s + nos, h + rise)])
                T.append([pt(a, s + nos, h + rise), pt(b, s + nos, h + rise), pt(b, s + dp, h + rise), pt(a, s + dp, h + rise)])
                st.append([[a, 0], [b, 0], [b, dp], [a, dp]])
            s += dp; h += rise
        if ramp and W is not None:
            w = (cw or width) / 2; a, b = s0 - tread / 2, s - dp + tread / 2
            W.cquad(pt(-w, a, h0), pt(w, a, h0), pt(w, b, h), pt(-w, b, h))
            e = s - tread / 2 if i < len(risers) - 1 else s + .06; W.cquad(pt(-w, b, h), pt(w, b, h), pt(w, e, h), pt(-w, e, h))        # 歇脚平台和顶端平台
    if R: P.quads(rm, R, r=-.94 if W is None else .86)
    P.quads(rm.split('.')[0] + '.edge' if '.' in rm and not rm.startswith('paint') else rm + '!', E, r=1.); P.quads(tm, T, ST=A(st) + A([0, .03]), r=.97)     # 台阶用固定明暗，免得整片发灰
    return s, h


def along(pts, s):
    """折线上弧长 s 处的点。"""
    p = A(pts, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    return np.stack([np.interp(s, L, p[:, k]) for k in range(p.shape[1])], -1)


def length(pts):
    return float(np.linalg.norm(np.diff(A(pts, float), axis=0), axis=1).sum())


def railing(P, pts, h=1.05, post=2., style='plain', mat='paint.white', top='wood.honey', cap=True, low=None, seg=7, ends=(1, 1)):
    """栏杆：立柱、圆扶手和横杆；style=wave 时中间是两道波浪。pts 是脚下的三维折线。"""
    p = A(pts, float); L = length(p); n = max(1, int(round(L / post))); u = np.linspace(0, L, n + 1); q = along(p, u); up = A([0, 0, 1.])
    for i, c in enumerate(q):
        if (i == 0 and not ends[0]) or (i == n and not ends[1]): continue
        d = along(p, min(u[i] + .05, L)) - along(p, max(u[i] - .05, 0)); a = math.atan2(d[1], d[0])
        from kit import rz
        P.box(c, (.064, .064, h - .008), mat, .012, R=rz(a), skip='b' if not cap else 'bt')
        P.box(c, (.13, .13, .042), mat, 0, R=rz(a), skip='b')
    lift = lambda z: p + up * z
    P.tube(lift(h), .034, top, seg, caps=True)
    if style == 'plain':
        for z in (low or (.18, .46, .74)): P.tube(lift(z), .0145, mat, 5, caps=False)
    else:
        for z in (.14, .88): P.tube(lift(z), .017, mat, 5, caps=False)
        for i in range(n):
            t = np.linspace(0, 1, 9)
            for k, ph in ((.21, 0.), (.21, PI)):
                w = along(p, u[i] + (u[i + 1] - u[i]) * t) + np.outer(.51 + k * np.sin(t * TAU + ph), up); P.tube(w, .0125, 'paint.sky' if ph else mat, 3, caps=False)
    return P


def handrail(P, pts, h=.9, mat='paint.white', top='wood.honey', post=1.6, mid=True, sink=0.):
    """台阶扶手：两根横杆。"""
    p = A(pts, float); L = length(p); n = max(1, int(round(L / post))); up = A([0, 0, 1.])
    for c in along(p, np.linspace(0, L, n + 1)): P.cyl(c - up * sink, .022, h + sink, mat, 6, bev=0, cap='')
    q = p + up * h; d0, d1 = norm((q[0] - q[1]) * A([1, 1, 0])), norm((q[-1] - q[-2]) * A([1, 1, 0]))
    P.tube(np.vstack([q[0] + d0 * .28 - up * .06, q[0] + d0 * .22, q, q[-1] + d1 * .22, q[-1] + d1 * .28 - up * .06]), .026, top, 7)
    if mid: P.tube(p + up * h * .52, .014, mat, 5, caps=False)
    return P


# ---------------------------------------------------------------- 地面
def rect(x0, x1, y0, y1):
    return A([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], float), True


SW, BR, BC = pl.STAIR_W, pl.BAST_R, A(pl.BAST_C)
TH = pl.THEATRE; TC = A(TH['c'])
R17 = 17.6            # 小剧场翼墙的外端半径


def wing(sg):
    """小剧场翼墙的脚印（朝外偏 0..0.45 米）。"""
    a = sg * TH['half']; d = A([math.cos(a), math.sin(a)]); n = A([-d[1], d[0]]) * sg
    return d, n


def holes(x, y):
    ay = np.abs(y); r = np.hypot(x - BC[0], y - BC[1]); rt, at = pl.theatre_polar(x, y)
    h = (ay > 13.66) & (ay < 14.0) & (x > 14.2) & (x < 34.0)
    h |= (ay > 9.35) & (ay < 13.66) & (x > SW['x0']) & (x < SW['x1']); h |= (ay > 9.35) & (ay < 9.69) & (x > 16.6) & (x < SW['x1'])
    h |= (r > 8.3) & (r < 8.9) & (x < 29.0); h |= (x > 28.8) & (x < 29.2) & (ay > 8.5) & (ay < 9.5)
    h |= (x > 47.7) & (x < 65.1) & (ay < 9.62)
    h |= (rt > TH['r0']) & (rt < pl.THE_OUT) & (np.abs(at) < TH['half'])
    for sg in (1, -1):
        d, n = wing(sg); X, Y = x - TC[0], y - TC[1]; s, t = X * d[0] + Y * d[1], X * n[0] + Y * n[1]; h |= (s > 5.2) & (s < R17) & (t > 0) & (t < .45)
    B = pl.BASIN; M = pl.MOUTH; h |= (x > B['x0']) & (x < B['x1']) & (y > B['y0']) & (y < B['y1']); h |= (x > B['x1'] - .01) & (y > M[0]) & (y < M[1])
    h |= (ay > 61.3) & (ay < 61.7) & (x > 51.5); h |= (x > 67.0) & (x < 70.6) & (ay > 56.2) & (ay < 61.7)
    h |= (x > 84.05) & (ay < 5.0); h |= np.hypot(x - pl.LIGHT[0], y - pl.LIGHT[1]) < 3.05
    return h


def hole_lines():
    L = []
    for s in (1, -1):
        f = lambda x0, x1, a, b: rect(x0, x1, min(s * a, s * b), max(s * a, s * b))
        L += [f(14.2, 34.0, 13.66, 14.0), f(SW['x0'], SW['x1'], 9.35, 13.66), f(16.6, SW['x0'], 9.35, 9.69), f(28.8, 29.2, 8.5, 9.5), f(51.5, 85.4, 61.3, 61.7), f(67.0, 70.6, 56.2, 61.3)]
        d, n = wing(s); p = [TC + d * a + n * b for a, b in ((5.2, 0), (R17, 0), (R17, .45), (5.2, .45))]; L.append((A(p), True))
    L += [(arc(r, PI / 2, 1.5 * PI, 40, BC), False) for r in (8.3, 8.9)]
    h = TH['half']; L += [(arc(r, -h, h, n, TC), False) for r, n in ((TH['r0'], 26), (pl.THE_OUT, 40), (pl.THE_OUT + 1.4, 40))]
    B, M = pl.BASIN, pl.MOUTH
    L += [rect(47.7, 65.1, -9.62, 9.62), rect(47.0, 47.7, -9.62, 9.62), rect(B['x0'], B['x1'], B['y0'], B['y1']), rect(B['x1'], 85.4, *M), rect(84.05, 85.4, -5, 5), (arc(3.05, 0, TAU, 28, pl.LIGHT)[:-1], True)]
    return L


DASH = [(-72.99, -13.9), (-13.9, 13.9), (13.9, 72.99)]      # 步道和自行车道之间一道连续的白线
BIKES = [(38.5, y, 1.1, 2.2, 'bike') for y in (-52, -20.5, 19.5, 51)] + [(38.5, y, 1.1, 1.9, 'slow') for y in (-61.0, 60.0)]
BANDS_TOP = [(29.4, 37.4, y) for y in (-9.35, 9.35)] + [(42.6, 46.9, y) for y in (-9.35, -4.7, 4.7, 9.35)]
BANDS_LOW = [(66.4, 83.9, y) for y in (-9, -4.8, 4.8, 9)]
CROSS = np.arange(-64, -14, 8.)
# 亲水平台上的水纹镶嵌，从大台阶脚下流到河边，接住台阶上那头鲸：(中线 y, 宽, 颜色)
RIBBON = [(-2.95, .24, 'play.sky'), (-1.75, .50, 'play.blue'), (-.45, .20, 'play.sky'), (.75, .56, 'play.teal'), (2.10, .26, 'play.sky'), (3.05, .16, 'play.blue')]
RX = np.arange(66., 84.8, .55); RY = .62 * np.sin(.72 * (RX - 66.2) + .5)


def playground_mark(x, y):
    """游乐场地垫的配色分区，返回色名。"""
    c = np.full(x.shape, 'play.pale', object); X, Y = x + 39, y + 26.5
    w = Y - 2.6 * np.sin(X * .34 + .6); c[w > 3.6] = 'play.mint'; c[(w > 3.0) & (w <= 3.6)] = 'play.white'
    w2 = Y + 4.6 - 1.9 * np.sin(X * .42 + 2.1); c[w2 < 0] = 'play.sky'; c[(w2 >= 0) & (w2 < .55)] = 'play.white'
    for (cx, cy, r, col) in PLAY_SPOTS:
        q = np.hypot(x - cx, y - cy); c[q < r] = 'play.white'; c[q < r - .28] = col
    return c


PLAY_SPOTS = [(-31.2, -23.4, 4.5, 'play.pink'), (-46.4, -26.2, 5.2, 'play.lemon'), (-38.2, -33.4, 2.5, 'play.rose'), (-26.6, -31.6, 1.4, 'play.sky')]
FIT_SPOTS = [(-57.0, -53.4, 1.55, 'play.mint'), (-52.6, -53.2, 1.6, 'play.pink'), (-47.4, -53.4, 1.75, 'play.lemon'), (-57.0, -58.0, 1.5, 'play.lemon'), (-52.4, -58.2, 1.6, 'play.mint'), (-47.2, -58.0, 1.8, 'play.pink')]      # 健身器材脚下的色块
HOP = (-37.0, -21.2)


def play_lines():
    X = np.linspace(-17, 17, 60); L = []
    for f in (lambda t: 3.6 + 2.6 * np.sin(t * .34 + .6), lambda t: 3.0 + 2.6 * np.sin(t * .34 + .6), lambda t: -4.6 + 1.9 * np.sin(t * .42 + 2.1), lambda t: -4.05 + 1.9 * np.sin(t * .42 + 2.1)):
        P = np.stack([X - 39, f(X) - 26.5], 1); P = P[pl.play(P[:, 0], P[:, 1]) < .3]; L.append((P, False))
    for cx, cy, r, _ in PLAY_SPOTS + FIT_SPOTS: L += [(arc(q, 0, TAU, 28, (cx, cy))[:-1], True) for q in (r, r - .28)]
    return L


def classify(x, y):
    """三角形重心 → 地面材质，空串表示挖掉。"""
    f, m, lev = pl.paths(x, y, parts=True); ay = np.abs(y); c = np.full(x.shape, 'grass', object); fpo, fl, fi = pl.pond(x, y), pl.lagoon(x, y), pl.islet(x, y)
    c[f < 0] = 'brick'; c[(f < 0) & (m < -.55)] = 'pave'
    rb = np.hypot(x - BC[0], y - BC[1]); L = (f < 0) & (((x > 28.8) & (x < 47.2)) | (rb < BR)) & ((lev < .05) | (ay < 13.9)); c[L] = 'pave'; c[(rb < 8.35) & (rb > 7.5) & (x < 29.4)] = 'brick'
    c[L & (x > pl.PATH_X[0]) & (x < pl.PATH_X[1])] = 'bike'
    for y0, y1 in DASH: c[L & (x > 39.54) & (x < 39.66) & (y > y0) & (y < y1)] = 'play.white'
    for bx, by, w, h, n in BIKES: c[(np.abs(x - bx) < w / 2) & (np.abs(y - by) < h / 2)] = 'print.' + n
    top = L & (ay < 13.9); r = np.hypot(x - pl.LIGHT[0], y - pl.LIGHT[1])
    out = (x < pl.PATH_X[0]) | (x > pl.PATH_X[2]); c[top & out & ((ay > 13.05) | (x > 46.3) | ((r > 3.9) & (r < 4.5)))] = 'brick'
    for x0, x1, yy in BANDS_TOP: c[top & (x > x0) & (x < x1) & (np.abs(y - yy) < .2) & (r > 4.5)] = 'brick'
    lo = (x > 66) & (ay < 12) & (m < -.55)
    for x0, x1, yy in BANDS_LOW: c[lo & (x > x0) & (x < x1) & (np.abs(y - yy) < .2)] = 'brick'
    for yy, w, k in RIBBON: c[lo & (np.abs(y - yy - np.interp(x, RX, RY)) < w / 2)] = k
    c[top & (np.abs(x - 42.6) < .2) & (ay < 9.55)] = 'brick'
    for x0 in CROSS: c[(x > x0) & (x < x0 + .55) & (ay < 2.56)] = 'brick'
    r0 = np.hypot(x, y); c[r0 < 8.3] = 'brick'; c[r0 < 7.6] = 'pave'; c[r0 < 3.3] = 'brick'; c[r0 < 2.6] = 'print.mosaic'
    g = pl.play(x, y) < 0
    if g.any(): c[g] = playground_mark(x[g], y[g])
    rt, at = pl.theatre_polar(x, y); c[(rt > pl.THE_OUT) & (rt < pl.THE_OUT + 1.4) & (np.abs(at) < TH['half'])] = 'brick'
    c[(np.abs(x - HOP[0]) < .75) & (np.abs(y - HOP[1]) < 2.25)] = 'print.hop'
    g = pl.fitness(x, y); c[g < 0] = 'play.white'; c[g < -.3] = 'play.steel'; c[g < -.55] = 'play.pale'
    for cx, cy, r, col in FIT_SPOTS: q = np.hypot(x - cx, y - cy); c[q < r] = 'play.white'; c[q < r - .28] = col
    c[(fpo < -.55)] = 'sand'; c[(fl < -.45) & (x > 60) & (ay < 61)] = 'sand'; c[(fi < .8) & (x > 60)] = 'sand'
    c[(fi < -.75) & (x > 60)] = 'grass'
    c[(x > 46.9) & (x < 47.7) & (ay < 9.62)] = 'brick'; c[holes(x, y)] = ''; c[(x < pl.X_W) | (x > pl.X_EDGE) | (ay > pl.YB)] = ''
    return c


def build(W):
    step = .25; xs = np.arange(-74.5, 86.6, step); ys = np.arange(-74.5, 74.6, step); X, Y = np.meshgrid(xs, ys)
    f, m, lev = pl.paths(X, Y, parts=True); lines = []

    def iso(F, lv=0., tol=.012, seg=2.6, near=None):
        for P, c in contours(F, xs, ys, lv):
            if len(P) < 8: continue
            P = resample(simplify(P, tol, c), seg, c)
            lines.append((P, c))
    iso(f, tol=.018); iso(np.where((X > 28.8) & (X < 47.4), 9, m), -.55, .018)
    po, la, isl = pl.pond(X, Y), np.where((X > 60) & (np.abs(Y) < 61), pl.lagoon(X, Y), 9), np.where((X > 60) & (np.abs(Y) < 61), pl.islet(X, Y), 9)
    for v in (0, -.55, -1.1, -1.75): iso(po, v, .02)
    for v in (0, -.45, -1.0, -1.5, -2.05): iso(la, v, .02)
    for v in (.8, .1, -.75): iso(isl, v, .02)
    iso(pl.play(X, Y)); fit = pl.fitness(X, Y)
    for v in (0, -.3, -.55): iso(fit, v)
    d = np.where((X > 45) & (np.abs(Y) < 61), pl.polyline(X, Y, pl.RAMPS)[0], 9); iso(d, 1.35, .03); iso(d, 2.3, .04); iso(d, 3.3, .05)
    d = np.where((X > 6) & (X < 38), pl.polyline(X, Y, pl.PATHN)[0], 9); iso(d, 1.35, .03); iso(d, 2.3, .04); iso(d, 3.3, .05)
    lines += hole_lines() + play_lines()
    lines += [rect(39.54, 39.66, a, b) for a, b in DASH] + [rect(x - w / 2, x + w / 2, y - h / 2, y + h / 2) for x, y, w, h, _ in BIKES]
    lines += [rect(x0, x1, y - .2, y + .2) for x0, x1, y in BANDS_TOP + BANDS_LOW] + [rect(x0, x0 + .55, -2.56, 2.56) for x0 in CROSS] + [rect(42.4, 42.8, -9.55, 9.55)] + [(np.stack([RX, yy + RY + s * w / 2], 1), False) for yy, w, _ in RIBBON for s in (-1, 1)]
    lines += [(arc(r, 0, TAU, n, (0, 0))[:-1], True) for r, n in ((2.6, 32), (3.3, 32), (7.6, 48), (8.3, 48))] + [(arc(r, 0, TAU, 32, pl.LIGHT)[:-1], True) for r in (3.9, 4.5)] + [(np.vstack([[(29.4, 7.5)], arc(7.5, PI / 2, 1.5 * PI, 26, BC), [(29.4, -7.5)]]), False)]
    lines += [(A([(39.6 - 2.2, -73), (37.4, 73)], float), False), (A([(39.6, -73), (39.6, 73)], float), False), rect(29.0, 46.3, -13.05, 13.05), rect(HOP[0] - .75, HOP[0] + .75, HOP[1] - 2.25, HOP[1] + 2.25)]
    lines.append((resample(rect(pl.X_W, pl.X_EDGE, -pl.YB, pl.YB)[0], 2.6, True), True)); lines.append((resample(A([(47., -73), (47., 73)]), 2.4), False))
    lines = [(resample(P, 2.6, c), c) for P, c in lines]
    # 加密点：平地稀，坡面和土坎密
    near = cKDTree(np.concatenate([resample(P, .3, c) for P, c in lines]))
    U = []
    sx = [-73 + 2.5 * i for i in range(35)] + [15.4, 17, 18.7, 20.6, 22.6, 24.6, 26.6, 28.4, 30, 31.4, 32.8, 35, 45, 48.2, 49.4, 50.8, 52.6, 54.6, 56.6, 58.6, 60.6, 62.4, 63.8, 65, 66.2, 68.4, 70.8, 73.4, 76, 78.6, 81.2, 83.6]
    gx, gy = np.meshgrid(sx, np.arange(-71.8, 72, 2.3)); gx = gx + np.where(np.arange(gx.shape[0])[:, None] % 2, .5, 0) * (gx < 13); U.append(np.stack([gx.ravel(), gy.ravel()], 1))
    a, r = np.meshgrid(np.linspace(-1.36, 1.36, 34), [13.6, 14.9, 16.4, 18.0]); U.append(np.stack([TC[0] + r.ravel() * np.cos(a.ravel()), TC[1] + r.ravel() * np.sin(a.ravel())], 1))
    U = np.concatenate(U); dist = near.query(U)[0]
    ring = np.concatenate([resample(P, 1.1, c) for P, c in hole_lines()]); rk = cKDTree(np.concatenate([resample(P, .12, c) for P, c in hole_lines()])); ang = np.arange(8) * TAU / 8
    ring = (ring[:, None] + .5 * np.stack([np.cos(ang), np.sin(ang)], 1)[None]).reshape(-1, 2); rd = rk.query(ring)[0]; ring = ring[(rd > .42) & ~holes(ring[:, 0], ring[:, 1]) & (near.query(ring)[0] > .3)]     # 墙脚外半米加一圈点，遮蔽只压在墙根
    pick = []
    for q in ring:
        if all((q[0] - w[0]) ** 2 + (q[1] - w[1]) ** 2 > .5 for w in pick[-60:]): pick.append(q)
    ring = A(pick); paved = pl.paths(U[:, 0], U[:, 1]) < -.6
    keep = dist > np.where(paved, 1.5, .75); keep &= ~(paved & (np.round(U[:, 0] * 7) % 3 == 0) & (np.abs(U[:, 0]) < 13)); U = np.concatenate([U[keep & (cKDTree(ring).query(U)[0] > .8)], ring])
    V, F = cdt(lines, U); c = V[F].mean(1); mat = classify(c[:, 0], c[:, 1]); ok = mat != ''; F, mat = F[ok], mat[ok]
    z = pl.height(V[:, 0], V[:, 1]); V3 = np.c_[V, z]
    # 顶点法线（同一张网上平滑；挡墙两侧顶点本来就分开）
    p = V3[F]; fn = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); vn = np.zeros_like(V3)
    for k in range(3): np.add.at(vn, F[:, k], fn)
    vn = norm(vn)
    # 草地大块深浅（写进顶点色 R，打散贴图重复感）
    q = V3[F]; gx, gy = q[..., 0], q[..., 1]; tone = .955 + .045 * np.sin(gx * .21 + 1.3 * np.sin(gy * .13)) * np.sin(gy * .17 + 1.1 * np.sin(gx * .09 + 2)); tone = np.clip(tone, .90, 1)
    g = Part()
    for mm in sorted(set(mat)):
        i = mat == mm; P = p[i]; N = vn[F[i]]; cls = mm.split('.')[0]; UV = None
        if cls == 'print':
            import paint as tx
            n = mm.split('.')[1]; x0, y0, x1, y1 = dict(mosaic=(-2.6, -2.6, 2.6, 2.6), hop=(HOP[0] - .75, HOP[1] - 2.25, HOP[0] + .75, HOP[1] + 2.25)).get(n, (0, 0, 0, 0))
            u0, v0, u1, v1 = tx.atlas(mm, (0, 0, 1, 1)); UV = np.zeros(P.shape[:2] + (2,))
            for t in range(len(P)):
                cx, cy = P[t].mean(0)[:2]; bx = (x0, y0, x1, y1)
                if n in ('bike', 'slow'): e = min((b for b in BIKES if b[4] == n), key=lambda b: abs(b[1] - cy)); bx = (e[0] - e[2] / 2, e[1] - e[3] / 2, e[0] + e[2] / 2, e[1] + e[3] / 2)
                UV[t, :, 0] = u0 + (u1 - u0) * (P[t, :, 0] - bx[0]) / (bx[2] - bx[0]); UV[t, :, 1] = v0 + (v1 - v0) * (P[t, :, 1] - bx[1]) / (bx[3] - bx[1])
        elif cls not in ('play',):
            import paint as tx
            UV = P[..., :2] / tx.TILE[cls]
        g.emit(mm, P, N, UV, r=-tone[i] if mm == 'grass' else -1.)
    W.add(g, tag='地面')
    # 路缘石
    hard = np.array([not (mm in ('grass', 'sand')) for mm in mat]); k = Part(); kl = []
    for idx, closed in boundary(F, hard):
        P = V3[idx]; c2 = P[:, :2]
        if len(P) < 2: continue
        bad = holes_near(c2) | (pl.polyline(c2[:, 0], c2[:, 1], A(pl.BOARDWALK))[0] < 1.22) | (np.abs(c2[:, 1]) > pl.YB - .02) | (c2[:, 0] < pl.X_W + .02) | (c2[:, 0] > pl.X_EDGE - .02)
        run, runs = [], []
        for i in range(len(P)):
            if bad[i]:
                run.append(P[i]); runs.append(run); run = [P[i]]; continue
            run.append(P[i])
        runs.append(run)
        if closed and not bad.any(): kl.append((A(run), True)); continue
        if closed and len(runs) > 1: runs = [runs[-1] + runs[0]] + runs[1:-1]
        kl += [(A(q), False) for q in runs if len(q) > 1 and length(q) > .35]
    for P, closed in kl:
        P = P[np.r_[True, np.linalg.norm(np.diff(P, axis=0), axis=1) > .02]]
        for _ in range(20):          # 掐掉原路折回的尖刺
            d = norm(np.diff(P[:, :2], axis=0)); s = np.where((d[1:] * d[:-1]).sum(1) < -.4)[0]
            if not len(s) or len(P) < 4: break
            P = np.delete(P, s[0] + 1, 0); P = P[np.r_[True, np.linalg.norm(np.diff(P, axis=0), axis=1) > .02]]
        P[:, 1] = np.clip(P[:, 1], -72.92, 72.92)
        if len(P) < (4 if closed else 2): continue
        lp = pl.play(P[:, 0], P[:, 1]).mean() < .3; f = [(-.06, -.04), (.07, -.04), (.07, .029), (.05, .044), (-.06, .044)]
        k.sweep(P + A([0, 0, .0]), [(-b, a) for b, a in f[::-1]], 'paint.white' if lp else 'stone.edge', closed=closed, mats=['paint.coral', 'paint.coral!', 'paint.coral', None, 'paint.coral'] if lp else ['stone.edge', 'stone.edge', 'stone.cope', None, 'stone.cope'])
    W.add(k, tag='路缘石', soft=True)
    W.kerbs = kl; return V3, F, mat


def holes_near(p):
    e = .04; h = np.zeros(len(p), bool)
    for dx, dy in ((e, 0), (-e, 0), (0, e), (0, -e)): h |= holes(p[:, 0] + dx, p[:, 1] + dy)
    return h


# ---------------------------------------------------------------- 草丛和野花
def greenery(W):
    g = np.random.default_rng(77); P = Part(); T = {}
    for n, w, h in (('tuft1', .62, .34), ('tuft2', .7, .38), ('clover', .42, .25), ('tall', .55, .82)): T[n] = Part().card('leaf.' + n, (0, 0, -.03), w, h, cross=2, sway=.35, r=(.8, 1.))
    for n, w, h in (('daisy', .75, .46), ('bloom', .75, .46), ('rape1', .82, 1.0), ('rape2', .82, 1.04)): T[n] = Part().card('leaf.' + n, (0, 0, -.03), w, h, cross=2, sway=.5, r=(.76, 1.))

    def put(n, xy, k=(.8, 1.2)):
        xy = A(xy, float).reshape(-1, 2)
        if len(xy): P.scatter(T[n], np.c_[xy, pl.height(xy[:, 0], xy[:, 1])], g.uniform(0, TAU, len(xy)), g.uniform(*k, len(xy)))

    def free(xy, m=.12):
        x, y = xy[:, 0], xy[:, 1]; f = np.minimum(np.minimum(pl.paths(x, y), pl.play(x, y)), pl.fitness(x, y)); e = holes(x, y); rt, at = pl.theatre_polar(x, y); f = np.where((np.abs(at) < TH['half'] + .05) & (rt < pl.THE_OUT + 1.6), -1, f)
        for dx, dy in ((.35, 0), (-.35, 0), (0, .35), (0, -.35)): e |= holes(x + dx, y + dy)
        w = (pl.pond(x, y) > .1) & ((pl.lagoon(x, y) > .1) | (x < 60)); return (f > m) & ~e & w & (np.abs(y) < 72.2) & (x > -72.2) & (x < 85) & ~((x > 46.8) & (x < 48) & (np.abs(y) < 9.8))
    edge = []
    for p, closed in W.kerbs:
        q = np.vstack([p, p[:1]]) if closed else p; L = length(q); n = int(L / 1.5)
        if n < 1: continue
        s = np.sort(g.uniform(0, L, n)); c = along(q, s); d = norm(along(q, np.minimum(s + .05, L)) - along(q, np.maximum(s - .05, 0))); o = np.stack([d[:, 1], -d[:, 0]], 1)
        edge.append(c[:, :2] + o * g.uniform(.12, .36, n)[:, None])
    e = np.concatenate(edge); e = e[free(e, .05)]; k = g.random(len(e))
    put('tuft1', e[k < .42], (.6, 1.)); put('tuft2', e[(k >= .42) & (k < .8)], (.6, 1.)); put('clover', e[(k >= .8) & (k < .93)]); put('daisy', e[k >= .93], (.6, .85))
    r = np.stack([g.uniform(-72, 84, 1500), g.uniform(-72, 72, 1500)], 1); r = r[free(r, .3)]; slope = (r[:, 0] > 14); k = g.random(len(r))
    put('tuft1', r[(k < .36)]); put('tuft2', r[(k >= .36) & (k < .66)]); put('clover', r[(k >= .66) & (k < .78)]); put('tall', r[(k >= .93) & slope], (.55, .85))
    # 野花一簇一簇地长
    for cx, cy, s, n, kd in [(-12, 36, 3, 18, 'daisy'), (-52, 20.5, 3.4, 20, 'bloom'), (-61, 38, 2, 12, 'daisy'), (9, 31, 3, 22, 'daisy'), (21, 20, 3.4, 26, 'bloom'), (24.5, 44.8, 3, 20, 'daisy'), (30, -28, 2.8, 18, 'bloom'),
                             (22, -55, 3.6, 22, 'daisy'), (6, -14.8, 1.6, 10, 'bloom'), (-20, -36, 3, 18, 'daisy'), (-45, -45, 3, 16, 'bloom'), (-27, 5.6, 2.4, 10, 'bloom'), (-52, -6, 3, 12, 'daisy'), (31.5, 20, 2.4, 16, 'daisy'),
                             (12, 62, 4, 22, 'bloom'), (12, -64, 4, 22, 'daisy'), (74, 47, 2.4, 12, 'daisy'), (74, -17, 2, 10, 'bloom'), (57, 66, 2.8, 14, 'bloom'), (57, -66, 2.8, 14, 'daisy')]:
        q = A([cx, cy]) + g.normal(0, s, (n, 2)) * A([1, .7]); put(kd, q[free(q, .3)], (.75, 1.1))
    # 河堤上的油菜花：东坡下半截、西坡脚
    band = []
    for y0, y1, x0, x1, n in [(11, 38.4, 57.2, 65.4, 260), (43.6, 60, 57.5, 65.6, 120), (-57, -11, 50.5, 65.2, 330), (15, 26, 14.6, 20, 60), (-20, -15, 15, 24, 34), (54, 66, 14.5, 23, 60)]:
        c = np.stack([g.uniform(x0, x1, n), g.uniform(y0, y1, n)], 1); w = np.sin(c[:, 0] * .8 + c[:, 1] * .22) + np.sin(c[:, 1] * .43 + c[:, 0] * .2) + .5; band.append(c[w > g.uniform(-.5, .9, n)])
    c = np.concatenate(band); c = c[free(c, .45)]; k = g.random(len(c)); put('rape1', c[k < .5], (.75, 1.1)); put('rape2', c[k >= .5], (.75, 1.1))
    # 落花：贴地一两厘米，树下密，路面上零星几片
    def petals(cx, cy, w, k):
        b = g.uniform(0, TAU); q = A([(cx + w / 2 * (u * math.cos(b) - v * math.sin(b)), cy + w / 2 * (u * math.sin(b) + v * math.cos(b))) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); x, y = q.T
        if holes(x, y).any() or (np.abs(y) > 72.8).any() or (x < -72.8).any(): return
        z = pl.height(x, y); f = pl.paths(x, y)
        if abs(z[1] + z[3] - z[0] - z[2]) > .02 or np.ptp(z) > .7 or (f.min() < .12 and f.max() > -.12): return          # 坡上放不平的、跨路缘的不放
        P.rect('leaf.petals', np.c_[x, y, z + .010 + .004 * (k % 5)], N=(0, 0, 1), r=1.)
    for i, x, y, _, s in pl.trees():
        if not i.startswith('sakura'): continue
        for k in range(11): a, d = k * 2.4 + g.uniform(-.5, .5), .7 + 3.6 * ((k + .5) / 11) ** .8; petals(x + d * math.cos(a), y + d * math.sin(a), g.uniform(1.7, 2.6) * (1 if k % 3 else .5), k)
    for k in range(76): petals(-69.5 + 54 * (k * .618 % 1), (1 if k % 2 else -1) * (2.75 - 2.5 * (k * .381 % 1) ** 1.7), g.uniform(.9, 1.7), k)
    W.add(P, tag='草丛野花', soft=True)


# ---------------------------------------------------------------- 地面碰撞
def fence(W, F, xs, ys, level, gap, zt, zb, tol=.12, t=.08):
    """沿等值线立一圈看不见的矮墙（水边用），gap(x, y) 为真的地方留口。"""
    n = 0
    for P, c in contours(F, xs, ys, level):
        if len(P) < 8: continue
        P = resample(np.vstack([P, P[:1]]) if c else P, .25); g = gap(P[:, 0], P[:, 1]); run = []
        if c and g.any(): k = int(np.argmax(g)); P, g = np.roll(P[:-1], -k, 0), np.roll(g[:-1], -k)
        for p, q in list(zip(P, g)) + [(None, True)]:
            if q:
                if len(run) > 1: W.cwall(simplify(A(run), tol), zt, zb, t); n += 1
                run = []
            else: run.append(p)
    return n


def collision(W):
    """同一个高程函数，只留主要折线。"""
    L = [(simplify(P, .06, c), c) for P, c in hole_lines()]
    xs = np.arange(-74, 86.6, .5); ys = np.arange(-74, 74.1, .5); X, Y = np.meshgrid(xs, ys)
    for F, v, t in ((pl.pond(X, Y), 0, .12), (np.where((X > 60) & (np.abs(Y) < 61), pl.lagoon(X, Y), 9), 0, .12), (np.where((X > 60) & (np.abs(Y) < 61), pl.islet(X, Y), 9), .5, .1), (np.where((X > 60) & (np.abs(Y) < 61), pl.islet(X, Y), 9), -.7, .1),
                    (np.where((X > 45) & (np.abs(Y) < 61), pl.polyline(X, Y, pl.RAMPS)[0], 9), 1.3, .1), (np.where((X > 6) & (X < 38), pl.polyline(X, Y, pl.PATHN)[0], 9), 1.3, .1)):
        L += [(simplify(P, t, c), c) for P, c in contours(F, xs, ys, v) if len(P) > 6]
    L.append(rect(pl.X_W, pl.X_EDGE, -pl.YB, pl.YB)); L.append((A([(47., y) for y in (-73, -61, -45, -30, 0, 30, 45, 61, 73)]), False))
    U = [(x, y) for x in (15.8, 18, 22, 26, 29.5, 31.6, 33.2, 40, 48.6, 50.4, 54, 58, 62, 64.4, 66.2) for y in list(np.arange(-70, -44, 4.2)) + list(np.arange(-40, 41, 8)) + list(np.arange(45, 71, 4.2))]
    U += [(x, y) for x in np.arange(-68, 13, 5.5) for y in np.arange(-69, 70, 5.5)] + [(TC[0] + r * math.cos(a), TC[1] + r * math.sin(a)) for r in (15, 17.6) for a in np.linspace(-1.35, 1.35, 13)]
    U = A(U, float); near = cKDTree(np.concatenate([resample(P, .5, c) for P, c in L])); U = U[near.query(U)[0] > 1.0]
    def split(P, closed, tol=.03):
        """长边上高程不是直线的地方加点（两侧都看）。"""
        Q = np.vstack([P, P[:1]]) if closed else P; out = [Q[0]]
        for a, b in zip(Q[:-1], Q[1:]):
            n = max(1, int(np.linalg.norm(b - a) / .4)); t = np.linspace(0, 1, n + 1); d = norm(A([*(b - a), 0]))[:2]; keep = {0, n}
            for s in (-.03, .03):
                q = a + (b - a) * t[:, None] + A([-d[1], d[0]]) * s; z = pl.height(q[:, 0], q[:, 1]); st = [(0, n)]
                while st:
                    i, j = st.pop()
                    if j - i < 3: continue
                    e = np.abs(z[i + 1:j] - np.interp(t[i + 1:j], [t[i], t[j]], [z[i], z[j]])); k = int(e.argmax())
                    if e[k] > tol: k += i + 1; keep.add(k); st += [(i, k), (k, j)]
            out += [a + (b - a) * t[i] for i in sorted(keep)[1:]]
        return A(out[:-1] if closed else out)
    L = [(split(P, c), c) for P, c in L]
    for _ in range(4):          # 重心处误差大的三角形里再插点
        V, F = cdt(L, U); c = V[F].mean(1); x, y = c[:, 0], c[:, 1]
        ok = ~holes(x, y) & (x > pl.X_W) & (x < pl.X_EDGE) & (np.abs(y) < pl.YB) & (pl.pond(x, y) > 0) & ((pl.lagoon(x, y) > 0) | (x < 60) | (pl.islet(x, y) < .5))
        e = np.abs(pl.height(V[:, 0], V[:, 1])[F].mean(1) - pl.height(x, y)) * ok; bad = e > .07
        if not bad.any(): break
        U = np.concatenate([U, c[bad]])
    xs = np.arange(68, 85.2, .25); ys = np.arange(-55, -18, .25); X, Y = np.meshgrid(xs, ys); st = lambda x, y: (np.abs(y - pl.STONES_Y) < .95) & (x < 78.5)      # 芦苇塘和小滩的水边：跳桥两头留口
    fence(W, np.minimum(pl.lagoon(X, Y), 84.9 - X), xs, ys, .12, st, -1.1, -2.7, .14); fence(W, pl.islet(X, Y), xs, ys, -.12, st, -1.4, -3.3, .12)
    F = F[ok]; V3 = np.c_[V, pl.height(V[:, 0], V[:, 1])]; P = V3[F]; W.col.emit('paint.white', P, norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])))
    return len(F)
