"""远看用的简模：同一套贴图，只留轮廓、大色块和窗的节奏。"""
import math
import numpy as np
from kit import *
from parts import *
from ground import REGIONS, POND, FX, FY, SAK, rect, _classify, X0, Y0, X1, Y1
from block import OUT, FL, R, X
from data import G0


def flat_ground(g, L):
    from mathutils import Vector
    from mathutils.geometry import delaunay_2d_cdt
    big = [(k, p if len(p) < 9 else p[::3]) for k, p, _ in REGIONS if k != 'hole']; V, E = [], []
    for poly in [rect(X0, Y0, X1, Y1), POND[::4]]+[p for _, p in big]:
        i, n = len(V), len(poly); V += [Vector((min(max(p[0], X0), X1), min(max(p[1], Y0), Y1))) for p in poly]; E += [(i+k, i+(k+1) % n) for k in range(n)]
    v, _, f, *_ = delaunay_2d_cdt(V, E, [], 0, 1e-3, False); v = np.array([tuple(p) for p in v]); f = np.array(f); a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]; ar = (b[:, 0]-a[:, 0])*(c[:, 1]-a[:, 1])-(b[:, 1]-a[:, 1])*(c[:, 0]-a[:, 0]); f[ar < 0] = f[ar < 0][:, ::-1]; f = f[abs(ar) > 1e-4]; k = _classify(v[f].mean(1)); kind = np.array([r[0] for r in REGIONS]+['grass'])[k]; pond = np.array([inside(q[None], POND)[0] for q in v[f].mean(1)])
    kind[kind == 'hole'] = 'pave2'; kind[pond] = 'water'; hall_ = (abs(v[f].mean(1)[:, 0]) < 33) & (abs(v[f].mean(1)[:, 1]-.8) < 13.2); kind[hall_] = 'hole'
    for n, s in (('pave', L.pave), ('pave2', L.pave2), ('deck', L.deck), ('grass', L.grass), ('water', L.water)): m = kind == n; g.tris(np.concatenate([v[f[m]], np.full((m.sum(), 3, 1), G0)], 2), s)


def front(g, L, o, n, hw, h, surf, wins, zr=None):
    """一面墙加几排窗贴片。wins: (x, y, 半宽, 高, 图, 随机数)"""
    w = Geo(up=1); w.quads([[(-hw, 0, 0), (hw, 0, 0), (hw, h, 0), (-hw, h, 0)]], surf)
    for x, y, a, b, art, r in wins: w.quad((x-a, y, .06), (x+a, y, .06), (x+a, y+b, .06), (x-a, y+b, .06), L.w(art), b=r)
    g.add(w, wall(o, n))


def hall(g, L, rng):
    T = .6; st = L.stone; tr = L.t('plain', 3); g.box((-33, -12.4, 0), (33, 14, T), L.t('blocks', 3), skip='zZ'); g.quad((-33, -12.4, T), (33, -12.4, T), (33, 14, T), (-33, 14, T), L.pave2)
    W = lambda xs: [(x, T+z, .95, 2.3, 'goth%d' % (i % 4), float(rng.random())) for i, x in enumerate(xs) for z in (1.2, 4.7)]+[(x, T+7.85, .8, 1.3, 'lanc0', float(rng.random())) for x in xs]; e = T+9.6
    for s in (-1, 1): xs = [s*x for x in (6.6, 10.1, 20.9, 24.3)]; front(g, L, (0, -5, 0), (0, -1), 30, e+.9, st, W(xs)) if s < 0 else front(g, L, (0, -5.01, 0), (0, -1), .01, .01, st, W(xs))
    front(g, L, (0, 11, 0), (0, 1), 30, e+.9, st, W([s*x for s in (-1, 1) for x in (6.9, 10.3, 13.7, 17.1, 20.5, 23.9, 27.3)]))
    for s in (-1, 1):
        front(g, L, (s*30, 3, 0), (s, 0), 8, e+.4, st, [(y, T+1.2, .95, 2.4, 'goth1', .3) for y in (-4, 4)]+[(y, T+4.7, 1.35, 4, 'tall0', .8) for y in (-4, 4)]); q = lambda *p: g.tris([p if s > 0 else p[::-1]], st); q((s*30, -5, e+.4), (s*30, 3, e+.4), (s*30, -1, T+14.2)); q((s*30, 3, e+.4), (s*30, 11, e+.4), (s*30, 7, T+14.2))
        loft(g, [ngon(s*29.35, -4.35, 0, 1.5, 6), ngon(s*29.35, -4.35, T+12.4, 1.5, 6), ngon(s*29.35, -4.35, T+16.4, .05, 6)], [st, L.slate]); cx = s*15.5; g.box((cx-3.7, -6.3, 0), (cx+3.7, -5, e+.4), st, skip='zYZ'); g.tris([[(cx-3.7, -6.3, e+.4), (cx+3.7, -6.3, e+.4), (cx, -6.3, T+14.1)]], st); g.quads([[(cx-3.8, -6.35, e+.3), (cx, -6.35, T+14.2), (cx, -1, T+14.0), (cx-3.8, -1, e+.3)], [(cx, -6.35, T+14.2), (cx+3.8, -6.35, e+.3), (cx+3.8, -1, e+.3), (cx, -1, T+14.0)]], L.slate); w = Geo(up=1); w.quad((-1.05, 0, .06), (1.05, 0, .06), (1.05, 3.3, .06), (-1.05, 3.3, .06), L.p('door_oak')); w.quad((-1.5, 4.8, .06), (1.5, 4.8, .06), (1.5, 8.6, .06), (-1.5, 8.6, .06), L.w('tall1'), b=.7); g.add(w, wall((cx, -6.3, T), (0, -1)))
    z0, z1 = T+9.97, T+13.95
    for yr, ya, yb in ((-1, -5.1, 3), (7, 3, 11.1)): g.quads([[(-29.9, ya, z0), (29.9, ya, z0), (29.9, yr, z1), (-29.9, yr, z1)], [(29.9, yb, z0), (-29.9, yb, z0), (-29.9, yr, z1), (29.9, yr, z1)]], L.slate)
    for x, y in ((-26.9, -1), (26.9, -1), (-14.2, 7), (14.2, 7)): g.box((x-.8, y-.4, z1-1), (x+.8, y+.4, z1+2), st, skip='z')
    for y, d in ((-4.0, -1), (10.0, 1)): [g.tris([[(x-.8*-d, y+d*.7, z0+1.0), (x+.8*-d, y+d*.7, z0+1.0), (x, y+d*.7, z0+2.4)]], st) for x in (-24.3, -20.9, -10.1, -6.7, 6.7, 10.1, 20.9, 24.3)]
    # 钟楼
    yc = -2.4; h = 21.5; g.box((-4.6, -7, 0), (4.6, 2.2, h), st, skip='zZ'); g.quad((-4.6, -7, h), (4.6, -7, h), (4.6, 2.2, h), (-4.6, 2.2, h), L.slate)
    for z in (T+7.0, 17.0, 21.0): g.box((-4.8, -7.2, z), (4.8, 2.4, z+.3), tr)
    loft(g, [sq(0, yc, h+.1, 3.7), sq(0, yc, 28.4, .1)], L.slate); g.bar((0, yc, 28.2), (0, yc, 30), .12, L.c('gold'))
    for sx in (-1, 1):
        for sy in (-7, 2.2): loft(g, [ngon(sx*4.6, sy, 0, .95, 6), ngon(sx*4.6, sy, h+1.6, .95, 6), ngon(sx*4.6, sy, h+5.2, .05, 6)], [st, L.slate])
    dial = L.g('dial')
    for n, o in (((0, -1), (0, -7, 0)), ((0, 1), (0, 2.2, 0)), ((1, 0), (4.6, yc, 0)), ((-1, 0), (-4.6, yc, 0))):
        w = Geo(up=1); w.poly(circle(0, 19.0, 1.6, 14), .08, dial, pic=(-1.6, 17.4, 1.6, 20.6), b=.98); [w.quad((x-.55, 13.6, .06), (x+.55, 13.6, .06), (x+.55, 16.2, .06), (x-.55, 16.2, .06), L.c('dim')) for x in (-1.1, 1.1)]
        if n[1] < 0: w.poly(circle(0, 10.6, 1.9, 16), .08, L.w('rose'), pic=(-1.9, 8.7, 1.9, 12.5), b=.9)
        if n[1]: w.poly([(-2.7, T), (2.7, T)]+arch(0, 2.7, T+2.9, 2.75, 5), .07, L.c('dim'))
        g.add(w, wall(o, n))


def block(g, L, rng):
    cl = [f'class{i}' for i in range(5)]; tr = L.t('plain', 3); r = lambda: float(rng.random()); c = L.conc
    for s in (-1, 1): front(g, L, (s*24.5+s*1.375, 42, 0), (0, -1), 19.125, R, c, [(q, z+1.0, 1.86, 2.1, cl[int(rng.integers(5))], r()) for z in FL for q in np.linspace(-16.9, 14.6, 8)*1.0])
    front(g, L, (0, 40.6, 0), (0, -1), 6.75, R, c, [(0, 4.7, 2.0, 8.6, 'stair', .9)]+[(q, z+1.0, 1.5, 2.1, cl[1], r()) for z in FL[1:] for q in (-4.55, 4.55)]); w = Geo(up=1); w.quad((-5.9, .2, .07), (5.9, .2, .07), (5.9, 3.3, .07), (-5.9, 3.3, .07), L.w('genkan'), b=.95); g.add(w, wall((0, 40.6, 0), (0, -1))); g.box((-8.6, 36.9, 3.46), (8.6, 40.6, 3.86), c, skip='Y')
    front(g, L, (0, 56, 0), (0, 1), 45, R, c, [(q, z+1.1, 1.72, 1.3, 'corr%d' % (i % 3), r()) for z in FL for i, q in enumerate(np.linspace(-42.7, 42.7, 20)) if i % 5 != 3]); g.box((-13.5, 56, 0), (-9, 57.1, R+3), c, skip='zy')
    for s in (-1, 1): front(g, L, (s*45, 49, 0), (s, 0), 7, R, c, [(q, z+1, .8, 1.5, 'corr0', r()) for z in FL[1:] for q in (-3.9, 3.9)]); g.quads([[(s*6.75, 40.6, 0), (s*6.75, 42, 0), (s*6.75, 42, R), (s*6.75, 40.6, R)][::s]], c)
    w = Geo(up=1); w.quad((-4.8, .6, .08), (4.8, .6, .08), (4.8, 3.5, .08), (-4.8, 3.5, .08), L.p('mural')); g.add(w, wall((45, 49, 0), (1, 0)))
    for z in FL[1:]: g.sweep([(x, y, z) for x, y in OUT], (0, 0, 1), [(0, -.14), (.72, -.12), (.72, .06), (0, .10)], tr, closed=True)
    g.sweep([(x, y, R) for x, y in OUT], (0, 0, 1), [(0, -.4), (.9, -.2), (.9, .24), (-.36, .5), (-.38, 0)], c, closed=True); g.poly(OUT, R+.02, L.deck)
    a = X-.55; m = L.c('green')
    for p, q in (((-a, 42.55), (a, 42.55)), ((a, 42.55), (a, 55.45)), ((a, 55.45), (-a, 55.45)), ((-a, 55.45), (-a, 42.55))): [g.bar((*p, R+z), (*q, R+z), .06, m) for z in (2.12, .62)]; n = 12 if abs(p[0]-q[0]) > 1 else 3; [g.bar((p[0]+(q[0]-p[0])*i/n, p[1]+(q[1]-p[1])*i/n, R), (p[0]+(q[0]-p[0])*i/n, p[1]+(q[1]-p[1])*i/n, R+2.3), .07, m) for i in range(n)]
    g.box((11.7, 43, R), (16.3, 47.5, R+1.15), c, skip='z'); g.lathe([(1.62, R+2.2), (1.62, R+5.4), (0, R+5.8)], (14, 45.3, 0), 10, L.c('alu')); [g.bar((14+x, 45.3+y, R+1.1), (14+x, 45.3+y, R+2.3), .16, L.c('steel_d')) for x in (-1.1, 1.1) for y in (-1.1, 1.1)]; g.box((-14.5, 49.7, R), (-7.5, 56.6, R+3.6), c, skip='z')
    for y in (44.3, 47.3): g.quad((28.3, y-.8, R+.5), (42.2, y-.8, R+.5), (42.2, y+.8, R+1.2), (28.3, y+.8, R+1.2), L.c('navy'))
    for z in (R, 11.6, 7.8, 4.0): g.box((-43.7, 56.1, z-.12), (-36.2, 60.3, z), L.c('green_d'))
    for x in (-43.7, -36.2): g.box((x-.08, 60.2, 0), (x+.08, 60.36, R+1), L.c('steel_d'), skip='zZ')


def rest(g, L, rng):
    tr = L.t('plain', 3); st = L.stone
    def run(a, b, step=10.8):
        a, b = np.array(a, float), np.array(b, float); d = b-a; l = np.linalg.norm(d); d /= l; n = np.array([d[1], -d[0]]); [g.quads([[(*(a+n*s*.2), 0), (*(b+n*s*.2), 0), (*(b+n*s*.2), .95), (*(a+n*s*.2), .95)][::s]], st) for s in (1, -1)]; g.quads([[(*(a+n*.2), .95), (*(b+n*.2), .95), (*(b-n*.2), .95), (*(a-n*.2), .95)]], tr); g.bar((*a, 2.0), (*b, 2.0), .05, L.c('iron')); m = max(1, round(l/step))
        for i in range(m+1): c = a+d*l*i/m; g.box((c[0]-.4, c[1]-.4, 0), (c[0]+.4, c[1]+.4, 2.9), st, skip='z')
    for a, b in (((-79.6, -72.5), (-12.6, -72.5)), ((12.6, -72.5), (86.5, -72.5)), ((86.5, -72.5), (86.5, -33.4)), ((86.5, -26.6), (86.5, -3.4)), ((86.5, 3.4), (86.5, 36.5)), ((86.5, 43.5), (86.5, 72.5)), ((86.5, 72.5), (-79.6, 72.5))): run(a, b)
    ys = np.linspace(-72.5, 72.5, 9); P = [(-79.6, 0), (-79.6, 1.85), (-83.2, 3.4), (-84.4, 3.4), (-87, .12)]; g.quads([[(P[i][0], a, P[i][1]), (P[i+1][0], a, P[i+1][1]), (P[i+1][0], b, P[i+1][1]), (P[i][0], b, P[i][1])][::-1] for a, b in zip(ys, ys[1:]) for i in range(1, 4)], L.grass); g.quads([[(-79.6, a, 0), (-79.6, b, 0), (-79.6, b, 1.85), (-79.6, a, 1.85)] for a, b in zip(ys, ys[1:])], st)
    for s in (-1, 1): g.box((s*4.65-.9, -71.8, 0), (s*4.65+.9, -70.0, 4.4), st, skip='z'); loft(g, [sq(s*4.65, -70.9, 4.4, .95), sq(s*4.65, -70.9, 5.1, .4)], tr, cap_top=tr); g.box((s*4.65-.3, -71.2, 5.1), (s*4.65+.3, -70.6, 6.3), L.lamp)
    w = Geo(up=1); w.quad((-3.55, 0, 0), (3.55, 0, 0), (3.55, 1, 0), (-3.55, 1, 0), L.p('banner')); w.quad((3.55, 0, -.02), (-3.55, 0, -.02), (-3.55, 1, -.02), (3.55, 1, -.02), L.c('white')); g.add(w, wall((0, -71.5, 3.18), (0, -1)))
    def hut(x0, x1, y0, y1, h, rf, s, rh=1.2, open_=False):
        g.box((x0, y0, 0), (x1, y1, h), s, skip='zZ') if not open_ else [g.box((x-.08, y-.08, 0), (x+.08, y+.08, h), s, skip='zZ') for x in (x0+.1, x1-.1) for y in (y0+.1, y1-.1)]; e = .4; A = [(x0-e, y0-e, h), (x1+e, y0-e, h), (x1+e, y1+e, h), (x0-e, y1+e, h)]; c = ((x0+x1)/2, (y0+y1)/2, h+rh); g.tris([[A[i], A[(i+1) % 4], c] for i in range(4)], rf); g.quads([A[::-1]], tr)
    hut(8.6, 12.2, -68.2, -65, 3, L.slate, L.conc); hut(73.4, 78.6, 61.3, 64.7, 2.7, L.c('redroof'), L.c('sky'), .8); hut(-26.5, -23.7, 24.4, 32.8, 2.9, L.c('roofnavy'), L.c('oak'), .3, True); hut(58.4, 66.6, -15.4, -9.2, 2.9, L.c('leaf'), L.c('oak'), .4, True); hut(-60.4, -55, 20.4, 29.4, 2.5, L.c('sky'), L.c('white'), 1.3, True)
    for k, x in enumerate((17.0, 21.4, 25.8, 30.2)): hut(x-1.35, x+1.35, -26.85, -24.15, 2.3, L.c(('pink', 'green', 'sky_d', 'yellow')[k]), L.c('white'), .8, True); g.box((x-1, -26.6, 0), (x+1, -25.9, .85), L.c(('pink', 'green', 'sky_d', 'yellow')[k]), skip='z')
    for x0, x1 in ((-57, -40.2), (-37.8, -21)): g.quads([[(x0, -70.4, 2.3), (x1, -70.4, 2.3), (x1, -67.4, 2.7), (x0, -67.4, 2.7)]], L.c('alu')); g.quads([[(x0, -67.4, 2.68), (x1, -67.4, 2.68), (x1, -70.4, 2.28), (x0, -70.4, 2.28)]], L.c('alu')); [g.bar((x, -70.1, 0), (x, -70.1, 2.3), .1, L.c('steel')) for x in np.linspace(x0+.3, x1-.3, 4)]
    pt = [(-17.1, 12.3), (-17.1, 38.4), (-7.9, 38.4)]; q = [(x, y, 2.96) for x, y in pt]; g.sweep(q, (0, 0, 1), [(-1.75, 0), (1.75, 0), (1.75, .24), (-1.75, .24), (-1.75, 0)], L.c('white')); [g.bar((x, y, 0), (x, y, 2.96), .13, L.c('white')) for y in np.linspace(15, 36, 5) for x in (-18.6, -15.6)]
    g.lathe([(4.35, 0), (4.35, .6), (3.8, .6), (3.8, .45), (0, .45)], (FX, FY, 0), 16, tr); g.lathe([(.4, .4), (.4, 1.1), (1.6, 1.5), (.3, 1.55), (.2, 2.0), (.8, 2.2), (0, 2.7)], (FX, FY, 0), 10, tr); g.lathe([(1.85, .47), (1.66, 1.55)], (FX, FY, 0), 10, L.glass)
    cx, cy = SAK; g.lathe([(3.3, 0), (3.3, .55), (2.6, .55), (2.6, .75), (0, .8)], (cx, cy, 0), 16, tr); g.tube([(cx, cy, .6), (cx+.3, cy, 3.2), (cx+.2, cy, 6)], [.8, .55, .4], 6, L.c('bark')); [g.ball((cx+6.0*q*math.cos(a), cy+6.0*q*math.sin(a), .7+9.6*z), 6.0*r, L.c('pink' if i % 3 else 'pink_d'), 8, 5, .74) for i, (q, a, z, r) in enumerate([(.72, k*TAU/6, .58, .34) for k in range(6)]+[(.4, k*TAU/4+.5, .76, .36) for k in range(4)]+[(0, 0, .87, .34)])]
    for x, y in ((-65.4, 66.6),): g.box((x-1.15, y-1, 0), (x+1.15, y+1, 1.6), L.b('brick', 10.5), skip='z'); g.box((x-.4, y-.4, 1.6), (x+.4, y+.4, 5.4), L.b('brick', 10.5), skip='z')
    for k in range(3): x = -26.8+2.3*k; g.bar((x, -21.8, 0), (x, -21.8, 10), .1, L.c('alu')); w = Geo(up=1); p = L.p(f'flag{k}'); w.quad((0, 0, 0), (2.25, 0, 0), (2.25, 1.5, 0), (0, 1.5, 0), p); g.add(w, wall((x, -21.8, 8.2), (0, -1))); w = Geo(up=1); w.quad((-2.25, 0, .01), (0, 0, .01), (0, 1.5, .01), (-2.25, 1.5, .01), Pic(p.mat, (p.rect[2], p.rect[1], p.rect[0], p.rect[3]))); g.add(w, wall((x, -21.8, 8.2), (0, 1)))


def build(L):
    g = Geo(); rng = np.random.default_rng(41); flat_ground(g, L); hall(g, L, rng); block(g, L, rng); rest(g, L, rng); return g
