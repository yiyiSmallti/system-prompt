"""地面分区、路缘、围墙铁栅栏、西侧土坡。"""
import math
from collections import defaultdict
import numpy as np
from kit import *
from parts import *
from trees import bush, tufts, scatter

G0 = 0.12


def rect(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


# ---------------------------------------------------------------- 分区：从上往下优先级递减
POND = [(20+6.0*math.cos(t)*(1+.10*math.cos(2*t+.6)+.05*math.sin(3*t)), 27+5.0*math.sin(t)*(1+.08*math.sin(2*t)+.05*math.cos(3*t+1))) for t in np.linspace(0, TAU, 37)[:-1]]
FX, FY, FR = 0.0, -30.0, 12.5           # 喷泉广场
SAK = (0.0, 27.0)                        # 中庭大樱花
HALL_X, HALL_Y0, HALL_Y1 = 33.0, -12.4, 14.0      # 正楼平台


def ribbon(pts, w, n=22):
    """过这些点的样条带子，当弯路的平面轮廓。"""
    p = np.asarray(pts, float); q = np.vstack([2*p[0]-p[1], p, 2*p[-1]-p[-2]]); out = []
    for i in range(len(p)-1):
        a, b, c, d = q[i:i+4]
        for t in np.linspace(0, 1, n//(len(p)-1)+1)[:-1 if i < len(p)-2 else None]: out.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    o = np.array(out); d = np.gradient(o, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); m = np.stack([-d[:, 1], d[:, 0]], 1)*w/2; return [tuple(v) for v in np.vstack([o-m, (o+m)[::-1]])]


RING = (42.0, -47.0)                     # 东南草坪上的「共生之环」
REGIONS = [
    ('hole', POND, None),
    ('hole', rect(-HALL_X, HALL_Y0, HALL_X, HALL_Y1), None),
    ('hole', rect(-45, 42, 45, 56), None),
    ('hole', rect(-6.75, 40.6, 6.75, 42), None),
    ('hole', circle(*SAK, 2.6, 28), None),
    ('hole', circle(FX, FY, 4.35, 32), None),
    ('pave2', circle(FX, FY, 6.2, 40), 'pave2'),
    ('pave', circle(FX, FY, FR, 56), 'pave'),
    ('pave2', circle(*SAK, 5.4, 36), 'pave2'),
    ('pave', circle(*SAK, 8.4, 48), 'pave'),
    ('pave', rect(-4.6, -73, 4.6, -12.4), 'pave'),
    ('pave', rect(-12.6, -73, 12.6, -71.0), 'pave'),
    ('pave', rect(-70, -32.6, 87, -27.4), 'pave'),
    ('pave', rect(-35, -18.2, 35, -12.4), 'pave'),
    ('pave', rect(34.5, -18.2, 40, 42), 'pave'), ('pave', rect(-40, -18.2, -34.5, 42), 'pave'),
    ('pave', rect(33, -12.4, 34.5, 14), 'pave'), ('pave', rect(-34.5, -12.4, -33, 14), 'pave'),
    ('pave', rect(40, -3.1, 87, 3.1), 'pave'),
    ('pave', rect(-10, 14, 10, 42), 'pave'),
    ('pave', rect(-19.4, 14, -14.8, 40.2), 'pave'),
    ('pave2', rect(-27.0, 23.6, -19.4, 33.6), 'pave2'),
    ('pave', rect(-14.8, 25.3, -8, 28.7), 'pave'), ('pave', rect(8, 25.4, 13.6, 28.6), 'pave'),
    ('pave', rect(-52, 36.4, 87, 42), 'pave'), ('pave', rect(47, 42, 87, 43.2), 'pave'),
    ('pave', rect(45, 42, 52, 62), 'pave'), ('pave', rect(-52, -27.4, -46.6, 62), 'pave'),
    ('deck', rect(-70, 56, 52, 62), 'deck'),
    ('deck', rect(-69.4, 58.6, -54.4, 70.6), 'deck'),
    ('deck', rect(-46.6, 42, -45, 56), 'deck'),
    ('pave2', rect(-65.2, -28, -60.6, 40), 'pave2'),
    ('pave2', rect(-70.5, 16.0, -55, 34.0), 'pave2'),
    ('pave', rect(-60.6, 36.4, -52, 40), 'pave'),
    ('deck', rect(-60, -70.6, -16, -62.7), 'deck'), ('deck', rect(-20, -62.7, -16, -60.2), 'deck'),
    ('pave', rect(-16, -63.2, -4.6, -60.2), 'pave'),
    ('pave', rect(4.6, -70.8, 20.4, -60), 'pave'),
    ('pave2', circle(*RING, 4.4, 36), 'pave2'), ('pave2', ribbon([(19.5, -64.6), (28, -62.6), (35.5, -56), (40, -49.5)], 2.6), 'pave2'), ('pave2', ribbon([(43.6, -44.5), (47.5, -39.6), (49.0, -31.8)], 2.6), 'pave2'),
    ('pave2', ribbon([(-49.6, -63.4), (-52.4, -49), (-48.6, -40), (-49.3, -31.8)], 2.8), 'pave2'),
    ('pave2', rect(57, -17.4, 68, -6.6), 'pave2'), ('pave2', rect(61, -27.4, 64, -17.4), 'pave2'), ('pave2', rect(61, -6.6, 64, -3.1), 'pave2'),
    ('pave2', rect(60, 12, 74, 26), 'pave2'), ('pave2', rect(65.6, 3.1, 68.4, 12), 'pave2'), ('pave2', rect(65.6, 26, 68.4, 36.4), 'pave2'),
]
X0, Y0, X1, Y1 = -79.6, -73.0, 87.0, 73.0
# 草坪上的汀步石：从小路拐出去，通到树下的长椅
STEPS = [[(47.0, -47.9), (50.6, -48.8), (54.6, -47.9), (57.6, -45.5)], [(-54.2, -49.9), (-57.2, -51.3), (-60.3, -50.6)]]
STONES = [p for q in STEPS for p in (lambda q: [tuple(q[0]+(q[1]-q[0])*0)]+[tuple(a+(b-a)*t) for a, b in zip(q, q[1:]) for t in np.arange(1, max(2, round(np.linalg.norm(b-a)/.84)+1))/max(1, round(np.linalg.norm(b-a)/.84))])(np.array(q, float))]
# 成片的小花：(x, y, 长半轴, 短半轴, 角度, 种类)
DRIFTS = [(33.6, -42.8, 2.9, 1.1, .5, 'nemo'), (36.4, -51.2, 2.3, 1.0, 2.0, 'nemo'), (48.6, -53.0, 2.6, 1.1, -.5, 'nemo'), (55.4, -38.0, 3.2, 1.1, -.1, 'daisy'), (70.4, -43.6, 2.9, 1.3, .5, 'nemo'), (49.0, -61.8, 3.2, 1.1, .1, 'flora'), (66.8, -63.4, 3.3, 1.1, 0, 'daisy'), (28.6, -57.2, 2.4, 1.0, .6, 'flora'),
          (-33.6, -56.2, 3.0, 1.1, .2, 'nemo'), (-66.4, -42.6, 2.6, 1.2, 1.2, 'daisy'), (-43.8, -45.8, 2.6, 1.1, .9, 'nemo'), (-71.2, -57.4, 2.4, 1.1, 1.4, 'flora'), (-56.6, -57.2, 2.6, 1.0, .2, 'daisy'), (-27.4, -37.8, 2.8, 1.0, .1, 'flora'),
          (48.0, 13.6, 2.7, 1.1, .7, 'nemo'), (76.4, -18.4, 2.6, 1.1, .1, 'daisy'), (53.8, 32.2, 2.8, 1.0, .1, 'daisy'), (81.0, 21.0, 2.3, 1.0, 1.5, 'nemo'), (60.4, 62.0, 2.9, 1.1, .4, 'nemo'), (72.6, 50.6, 3.0, 1.1, .1, 'flora'), (-71.6, -9.0, 2.5, 1.1, 1.5, 'nemo'), (-70.6, 46.0, 2.3, 1.1, 1.3, 'daisy'), (-56.2, -5.4, 2.2, .9, 1.5, 'flora'), (30.0, 21.4, 1.5, .8, 1.5, 'nemo')]
KERB = []                                # 路缘的草地一侧，verge 沿着它种草


def _classify(c):
    out = np.full(len(c), len(REGIONS)); todo = np.ones(len(c), bool)
    for i, (k, poly, s) in enumerate(REGIONS):
        m = todo & inside(c, poly); out[m] = i; todo &= ~m
    return out


def ground(g, L, rng, feet):
    """feet 是楼脚线：沿着它加密顶点，让 AO 有地方落。返回一个查询函数 kind(x,y)。"""
    extra = []; polys = [r[1] for r in REGIONS]; d1 = 2.6
    for x in np.arange(X0+1.2, X1, d1):
        for y in np.arange(Y0+1.2, Y1, d1): extra.append((x+rng.uniform(-.3, .3), y+rng.uniform(-.3, .3)))
    near = []
    for poly in feet:
        p = np.asarray(poly, float); q = np.roll(p, -1, 0); ar = (p[:, 0]*q[:, 1]-q[:, 0]*p[:, 1]).sum(); sg = 1 if ar > 0 else -1
        for a, b in zip(p, q):
            v = b-a; l = np.linalg.norm(v)
            if l < .3: continue
            v = v/l; n = np.array([v[1], -v[0]])*sg
            for off, st in ((.45, 1.1), (1.3, 1.7)):
                for t in np.arange(st/2, l, st): near.append(tuple(a+v*t+n*off))
    extra = np.array(extra); near = np.array(near) if near else np.zeros((0, 2))
    if len(near): dd = ((extra[:, None]-near[None])**2).sum(2).min(1); extra = extra[dd > .8]
    pts = np.vstack([extra, near]); pts = pts[(pts[:, 0] > X0+.05) & (pts[:, 0] < X1-.05) & (pts[:, 1] > Y0+.05) & (pts[:, 1] < Y1-.05)]
    # 所有分区边线都当约束边
    from mathutils import Vector
    from mathutils.geometry import delaunay_2d_cdt
    V, E = [], []
    for poly in [rect(X0, Y0, X1, Y1)]+polys:
        i = len(V); n = len(poly); V += [Vector((min(max(p[0], X0), X1), min(max(p[1], Y0), Y1))) for p in poly]; E += [(i+k, i+(k+1) % n) for k in range(n)]
    V += [Vector(p) for p in pts]; v, _, f, *_ = delaunay_2d_cdt(V, E, [], 0, 1e-4, False); v = np.array([tuple(p) for p in v]); f = np.array(f); a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]; ar = (b[:, 0]-a[:, 0])*(c[:, 1]-a[:, 1])-(b[:, 1]-a[:, 1])*(c[:, 0]-a[:, 0]); f[ar < 0] = f[ar < 0][:, ::-1]; f = f[abs(ar) > 1e-6]; cen = v[f].mean(1); k = _classify(cen); kind = np.array([r[0] for r in REGIONS]+['grass'])[k]
    for name, z, s in (('pave', G0, L.pave), ('pave2', G0, L.pave2), ('deck', G0, L.deck), ('grass', G0+.03, L.grass)):
        m = kind == name; P = np.concatenate([v[f[m]], np.full((m.sum(), 3, 1), z)], 2); g.tris(P, s)
    KERB.clear()                             # 软硬交界的路缘
    soft = kind == 'grass'; ed = defaultdict(list)
    for t, tri in enumerate(f):
        for i in range(3): p, q = tri[i], tri[(i+1) % 3]; ed[min(p, q), max(p, q)].append((t, p, q))
    nxt = defaultdict(list)
    for es in ed.values():
        if len(es) == 2 and soft[es[0][0]] != soft[es[1][0]] and 'hole' not in (kind[es[0][0]], kind[es[1][0]]):
            t, p, q = es[0] if soft[es[0][0]] else es[1]; nxt[p].append(q)          # 草在左手
    indeg = defaultdict(int)
    for p, qs in nxt.items():
        for q in qs: indeg[q] += 1
    starts = [p for p in nxt if indeg[p] == 0]+list(nxt); st = L.t('plain', 3); chains = []
    for s0 in starts:
        while nxt[s0]:
            ch = [s0]
            while nxt[ch[-1]]: ch.append(nxt[ch[-1]].pop(0))
            chains.append(ch)
    for ch in chains:
        closed = ch[0] == ch[-1] and len(ch) > 3; p = v[ch[:-1] if closed else ch]
        # 去掉直线上的多余点
        n = len(p); keep = []
        for i in range(n):
            if not closed and i in (0, n-1): keep.append(i); continue
            u, w = p[i]-p[i-1], p[(i+1) % n]-p[i]
            if abs(u[0]*w[1]-u[1]*w[0]) > 1e-4*np.linalg.norm(u)*np.linalg.norm(w)+1e-7: keep.append(i)
        p = p[keep]
        if len(p) < 2: continue
        KERB.append(np.vstack([p, p[:1]]) if closed else p); path = np.concatenate([p, np.zeros((len(p), 1))], 1); g.sweep(path, (0, 0, 1), [(.0, G0-.01), (.0, G0+.045), (-.02, G0+.062), (-.13, G0+.062), (-.15, G0+.02)], st, closed=closed, caps=True)
    return lambda x, y: kind_at(x, y)


def kind_at(x, y): i = _classify(np.array([[x, y]], float))[0]; return REGIONS[i][0] if i < len(REGIONS) else 'grass'


def border_strip(g, L, a, b, w=.32, z=G0+.004, surf=None):
    """路面上嵌的一道浅色石带。"""
    a, b = np.asarray(a, float), np.asarray(b, float); d = b-a; l = np.linalg.norm(d); d /= l; n = np.array([-d[1], d[0]])*w/2; q = [a-n, b-n, b+n, a+n]; q = [q[0], q[1], q[2], q[3]]; m = max(1, round(l/2.4)); s = surf or L.t('blocks', 2.4)
    for i in range(m):
        p0, p1 = a+d*l*i/m, a+d*l*(i+1)/m; g.quads([[(*(p0-n), z), (*(p1-n), z), (*(p1+n), z), (*(p0+n), z)]], s, U=[[(l*i/m/2.4, s.v0), (l*(i+1)/m/2.4, s.v0), (l*(i+1)/m/2.4, s.v1), (l*i/m/2.4, s.v1)]] if hasattr(s, 'v0') else None)


def ring_strip(g, L, c, r, w=.34, seg=48, z=G0+.008, name='blocks', period=2.4, a0=0, a1=TAU):
    s = L.t(name, period); th = np.linspace(a0, a1, seg+1); u = th*r/period
    for i in range(seg):
        p = [(c[0]+q*math.cos(t), c[1]+q*math.sin(t), z) for q, t in ((r-w/2, th[i]), (r+w/2, th[i]), (r+w/2, th[i+1]), (r-w/2, th[i+1]))]; g.quads([p], s, U=[[(u[i], s.v0), (u[i], s.v1), (u[i+1], s.v1), (u[i+1], s.v0)]])


def ground_details(g, L, rng):
    for s in (-1, 1): border_strip(g, L, (s*4.1, -72.9), (s*4.1, -41.2)); border_strip(g, L, (s*3.2, -72.9), (s*3.2, -41.9), .10, surf=L.t('plain', 3)); border_strip(g, L, (s*4.1, -17.4), (s*4.1, -14.0))
    ring_strip(g, L, (FX, FY), 6.2); ring_strip(g, L, (FX, FY), 11.9, .36, 64); ring_strip(g, L, (FX, FY), 9.0, .14, 56, name='plain'); ring_strip(g, L, SAK, 5.4, .34, 40); ring_strip(g, L, SAK, 8.0, .30, 52)
    for k in range(12): a = k*TAU/12+TAU/24; border_strip(g, L, (FX+6.45*math.cos(a), FY+6.45*math.sin(a)), (FX+11.65*math.cos(a), FY+11.65*math.sin(a)), .16, surf=L.t('plain', 3))
    for y in (-31.9, -28.1): border_strip(g, L, (13.2, y), (86.6, y), .2, surf=L.t('plain', 3)); border_strip(g, L, (-13.2, y), (-69.6, y), .2, surf=L.t('plain', 3))
    border_strip(g, L, (-34.4, -17.8), (34.4, -17.8), .26)
    for x in (-9.6, 9.6): border_strip(g, L, (x, 14.4), (x, 21.6), .24); border_strip(g, L, (x, 32.4), (x, 36.2), .24)
    for y in (37.0,): border_strip(g, L, (-51.4, y), (86.6, y), .22, surf=L.t('plain', 3))
    # 雨水篦子、井盖
    for x, y in ((-4.9+.55, -52.0), (4.35, -52), (-4.35, -64), (4.35, -64), (33.6, -14.6), (-33.6, -14.6), (46.4, 41.4), (-46.0, 37.6)): drain(g, L, x, y)
    for x, y in ((18.4, -29.0), (-26.0, -31.2), (38.6, 20.0), (-49.6, 12.0), (58.0, 39.6), (20.0, 60.4)): g.cyl((x, y, G0-.01), .36, .018, 16, L.c('steel_d'), bevel=.006); g.tube([(x+.25*math.cos(t), y+.25*math.sin(t), G0+.01) for t in np.linspace(0, TAU, 13)[:-1]], .012, 4, L.c('steel'), closed=True)


def drain(g, L, x, y, w=.5, d=.32, z=G0):
    g.box((x-w/2, y-d/2, z-.02), (x+w/2, y+d/2, z+.006), L.c('dim'), skip='z')
    for i in range(7): c = x-w/2+w*(i+.5)/7; g.box((c-.018, y-d/2+.02, z), (c+.018, y+d/2-.02, z+.014), L.c('steel_d'), skip='z')
    for s in (-1, 1): g.box((x-w/2-.03, y+s*(d/2)-.02, z-.01), (x+w/2+.03, y+s*(d/2)+.02, z+.014), L.c('steel'), skip='z')


# ---------------------------------------------------------------- 围墙
def pier(g, L, x, y, w=.72, h=2.75, z=0.0, ball=True):
    """围墙石墩：勒脚、墩身、出檐压顶、石球。"""
    a = w/2; tr = L.t('plain', 3); loft(g, [sq(x, y, z, a+.09), sq(x, y, z+.42, a+.09), sq(x, y, z+.52, a), sq(x, y, z+h-.34, a), sq(x, y, z+h-.28, a+.07), sq(x, y, z+h-.20, a+.07), sq(x, y, z+h-.10, a+.16), sq(x, y, z+h+.02, a+.16), sq(x, y, z+h+.16, a*.42)], [L.t('plinth', 3), tr, L.stone, tr, tr, tr, tr, tr], cap_top=tr)
    if ball: g.lathe([(a*.40, 0), (a*.30, .05), (a*.30, .09)], (x, y, z+h+.15), 10, tr); g.ball((x, y, z+h+.15+.09+a*.52), a*.60, tr, 10, 7)


def low_wall(g, L, a, b, h=.92, t=.42, z=0.0):
    """石基：勒脚、墙身、压顶，两面都看得到。"""
    a, b = np.asarray(a[:2], float), np.asarray(b[:2], float); tr = L.t('plain', 3); P = [(*a, z), (*b, z)]
    for sg, p in ((1, P), (-1, P[::-1])): g.sweep(p, (0, 0, 1), [(t/2+.05, 0), (t/2+.05, .30), (t/2, .36)], L.t('plinth', 3)); g.sweep(p, (0, 0, 1), [(t/2, .36), (t/2, h-.12)], L.stone); g.sweep(p, (0, 0, 1), [(t/2, h-.12), (t/2+.07, h-.09), (t/2+.07, h-.02), (t/2+.03, h+.02), (0, h+.05)], tr)


def railings(g, L, a, b, z0, z1, gap=.16, sides=4, r=.0135, tip=.20, tall=0, rails=(.10, -.22), flare=1.9):
    """两墩之间的铁栅栏：上下横杆、竖杆、矛尖，隔几根高一截。"""
    a, b = np.asarray(a[:2], float), np.asarray(b[:2], float); v = b-a; l = np.linalg.norm(v); n = max(1, round(l/gap)); t = (np.arange(n)+.5)/n; C = a+v*t[:, None]; ir = L.c('iron'); top = np.full(n, z1)
    if tall: top[(np.arange(n) % tall) == tall//2] += .16
    g.bars(C, r, z0, top, ir, sides, tip, ir, flare)
    for q in rails: z = z0+q if q > 0 else z1+q; g.bar((*a, z), (*b, z), .036, ir, h=.03)


def fence(g, col, L, a, b, step=7.2, gap=.16, sides=4, ends=(True, True), h=2.45, first=None, ball=2, surf=None):
    """一段围墙：石墩、石基、铁栅栏。ends 决定两头要不要墩子。"""
    a, b = np.asarray(a, float), np.asarray(b, float); v = b-a; l = np.linalg.norm(v); n = max(1, round(l/step)); d = v/l
    for i in range(n+1):
        p = a+v*i/n
        if (i == 0 and not ends[0]) or (i == n and not ends[1]): continue
        pier(g, L, *p, ball=(i % ball == 0))
    for i in range(n): p, q = a+v*i/n+d*.3, a+v*(i+1)/n-d*.3; low_wall(g, L, p, q); railings(g, L, p, q, .95, h-.22, gap, sides, tall=0)
    col.wall(a, b, 6.0, t=.72)


def slope(g, col, L, rng):
    """西侧：石挡土墙、草坡、坡顶铁丝网，坡背再落回邻区地面高度。"""
    xs = np.array([-80.05, -81.2, -82.5, -83.5, -84.3, -85.3, -86.3, -87.0]); zs = np.array([1.80, 2.30, 3.0, 3.38, 3.38, 2.45, 1.15, 0.12]); ys = np.linspace(-72.3, 72.3, 61); P = np.zeros((len(ys), len(xs), 3))
    for j, y in enumerate(ys):
        k = 1+.13*math.sin(y*.11)+.08*math.sin(y*.29+1); P[j] = np.stack([xs+np.where((xs > -86.9) & (xs < -80.2), .22*math.sin(y*.23+2), 0), np.full(len(xs), y), np.where((xs > -86.9) & (xs < -80.2), .12+(zs-.12)*k, zs)], 1)
    P[..., 2] += np.where((P[..., 0] > -86.9) & (P[..., 0] < -80.2), rng.uniform(-.06, .06, P.shape[:2]), 0); du, dv = np.gradient(P, axis=0), np.gradient(P, axis=1); N = np.cross(dv, du); N *= np.sign(N[..., 2:3]); N /= np.linalg.norm(N, axis=2, keepdims=True); q = lambda A: np.stack([A[:-1, 1:], A[:-1, :-1], A[1:, :-1], A[1:, 1:]], 2).reshape(-1, 4, 3); g.quads(q(P), L.grass, N=q(N))
    # 挡土墙：大块石、压顶、泄水孔
    tr = L.t('plain', 3); w = Geo(up=1); n = 41; e = np.linspace(-72.6, 72.6, n)
    for a, b in zip(e, e[1:]): w.grid((a, 0, 0), (b, 0, 0), (b, 1.72, 0), (a, 1.72, 0), 1, 1, L.stone)
    for y in np.arange(-68, 70, 6.8):
        w.box((y-.34, 0, 0), (y+.34, 1.62, .20), L.stone, bevel=.04, skip='zyY'); w.box((y-.4, 1.62, 0), (y+.4, 1.74, .27), tr, bevel=.03, skip='z')
        w.lathe([(.07, 0), (.07, .05), (.05, .05), (.05, .0)], (y+3.4, .42, 0), 10, L.c('conc_d'), axis=2)
    g.add(w, wall((-79.6, 0, 0), (1, 0)))
    g.sweep([(-79.6, -72.6, 1.70), (-79.6, 72.6, 1.70)], (0, 0, 1), [(0, 0), (.08, .02), (.08, .15), (.03, .19), (-.52, .19), (-.52, .02)], tr); g.sweep([(-79.6, -72.6, 0), (-79.6, 72.6, 0)], (0, 0, 1), [(.10, 0), (.10, .22), (0, .30)], L.t('plinth', 3))
    # 坡顶绿色铁丝网
    for y in np.arange(-70, 70.1, 3.5): z = np.interp(y, ys, P[:, 3, 2]); g.box((-83.93, y-.03, z-.25), (-83.87, y+.03, z+1.9), L.c('green_d'), skip='z')
    yy = np.arange(-70, 70.1, 3.5); zz = np.interp(yy, ys, P[:, 3, 2])
    for i in range(len(yy)-1): mesh_panel(g, L, (-83.9, yy[i], zz[i]+.1), (-83.9, yy[i+1], zz[i+1]+.1), 1.7); g.bar((-83.9, yy[i], zz[i]+1.82), (-83.9, yy[i+1], zz[i+1]+1.82), .04, L.c('green_d'))
    col.box((-87, -73, 0), (-79.4, 73, 6.5)); return lambda x, y: float(np.interp(-x, -P[int(np.clip(np.searchsorted(ys, y), 0, len(ys)-1)), :, 0], P[int(np.clip(np.searchsorted(ys, y), 0, len(ys)-1)), :, 2]))


def mesh_panel(g, L, a, b, h, lean=None, wob=0.0):
    """铁丝网片：1 米一格的四方连续贴图，双面。lean=(dx,dy,dz) 是顶边相对 h 处的偏移。"""
    a, b = np.asarray(a, float), np.asarray(b, float); r = L.k('mesh').rect; l = np.linalg.norm((b-a)[:2]); nx, ny = max(1, round(l)), max(1, round(h)); up = np.array([0, 0, 1.0]) if lean is None else np.asarray(lean, float)
    for i in range(nx):
        for j in range(ny): p = lambda u, v: a+(b-a)*u/nx+up*h*v/ny; g.quads([[p(i, j), p(i+1, j), p(i+1, j+1), p(i, j+1)]], L.k('mesh'))


def boundary(g, col, L, rng):
    y0, x1, y1 = -72.45, 86.36, 72.45; W = -79.6
    # 南：西段到校门、校门到东角。门柱本身在 gate 里
    fence(g, col, L, (W, y0), (-12.6, y0), gap=.150, ends=(False, False)); fence(g, col, L, (12.6, y0), (x1, y0), gap=.150, ends=(False, True))
    # 东：三处 6 米口子
    for a, b, e in ((y0, -33.45, (False, True)), (-26.55, -3.45, (True, True)), (3.45, 36.55, (True, True)), (43.45, y1, (True, True))): fence(g, col, L, (x1, a), (x1, b), gap=.175, sides=3, ends=e)
    fence(g, col, L, (x1, y1), (W, y1), gap=.21, sides=3, ends=(False, False))
    # 三个口子两边的高墩和灯
    for c in (-30, 0, 40):
        for s in (-1, 1):
            y = c+s*3.45; pier(g, L, x1, y, .95, 3.15, ball=False); g.add(lantern(L, .8), shift(x1, y, 3.30)); w = Geo(up=1); w.box((-.44, 1.62, 0), (.44, 1.98, .05), L.c('bronze'), bevel=.012, skip='z'); picture(w, L.p('plate_sport'), 0, 1.80, .055, .80, .26); g.add(w, wall((x1-.475, y, 0), (-1, 0)))
    # 西南、西北角：把土坡的断面封住
    for y, n in ((-72.66, -1), (72.66, 1)):
        g.box((-87, y-.24, 0), (W+.3, y+.24, 3.95), L.stone, skip='zZ'); g.box((-87, y-.33, 3.95), (W+.38, y+.33, 4.12), L.t('plain', 3), bevel=.03); pier(g, L, W+.35, y-.27*n, .9, 4.2)
    col.box((-87, -73, 0), (-79.2, -72.2, 7)); col.box((-87, 72.2, 0), (-79.2, 73, 7))


def verge(g, L, rng, avoid, trunks=()):
    """草丛和野花：一层均匀的打底，沿路缘和树根再密一些，另有几片成团的野花。avoid(x,y) 为真就不种。"""
    SQ = np.array(STONES); ok = lambda x, y: ((SQ-[x, y])**2).sum(1).min() > .33 and -79.3 < x < 85.7 and abs(y) < 71.8 and kind_at(x, y) == 'grass' and not avoid(x, y); z = G0+.03
    def cand(): x, y = rng.uniform(-79, 86), rng.uniform(-71.5, 71.5); return (x, y) if ok(x, y) else None
    P = scatter(rng, 420, cand, 1.9, 14); tufts(g, L, rng, P[:330], 'tuft', .36, .5, z); tufts(g, L, rng, P[330:], 'flora', .38, .45, z); E = []
    for p in KERB:
        for a, b in zip(p, p[1:]):
            d = b-a; l = np.linalg.norm(d); d = d/max(l, 1e-6); n = np.array([-d[1], d[0]])
            for t in np.arange(rng.uniform(0, 1.6), l, 1.25):
                if rng.random() < .52: q = a+d*(t+rng.uniform(-.4, .4))+n*rng.uniform(.26, .5); E.append(q) if ok(*q) else None
    E = np.array(E); m = rng.random(len(E)) < .30; tufts(g, L, rng, E[~m], 'tuft', .30, .5, z); tufts(g, L, rng, E[m], 'flora', .34, .45, z)
    for x, y, a, b, t, k in DRIFTS:
        Q = np.array([x, y])+(rng.normal(0, .5, (46, 2))*[a, b]) @ np.array([[math.cos(t), math.sin(t)], [-math.sin(t), math.cos(t)]]); Q = [q for q in Q if ok(*q)]; tufts(g, L, rng, Q[:40], k, .44, .45, z); tufts(g, L, rng, Q[40:], 'tuft', .40, .5, z)
    for k, (x, y) in enumerate(STONES): r = rng.uniform(.33, .41); a0 = rng.uniform(0, 1); R = [(r*rng.uniform(.88, 1.08), r*rng.uniform(.74, .90)) for _ in range(9)]; S = [[(x+u*q*math.cos(a0+i*TAU/9), y+v*q*math.sin(a0+i*TAU/9), zz) for i, (u, v) in enumerate(R)] for q, zz in ((1, G0), (1, G0+.055), (.93, G0+.072))]; loft(g, S, L.c('stone'), cap_top=L.c('stone' if k % 3 else 'sand'))
    T = [(x+.62*math.cos(a), y+.62*math.sin(a)) for x, y in trunks for a in np.arange(5)*TAU/5+rng.uniform(0, 1)]; tufts(g, L, rng, [q for q in T if ok(*q)], 'tuft', .34, .4, z)
    for x, y in scatter(rng, 30, cand, 11.0, 30):
        Q = np.array([x, y])+rng.normal(0, 1, (17, 2))*[1.5, .85] @ np.array([[math.cos(x), math.sin(x)], [-math.sin(x), math.cos(x)]]); Q = [q for q in Q if ok(*q)]; tufts(g, L, rng, Q[:12], 'flora', .40, .45, z); tufts(g, L, rng, Q[12:], 'tuft', .42, .5, z)


def flower_arc(g, L, rng, c, r0, r1, a, half):
    """弧形花坛：石沿、土、三排花，中间一排矮灌木。"""
    th = np.linspace(a-half, a+half, 13); at = lambda r, t: (c[0]+r*math.cos(t), c[1]+r*math.sin(t)); O = [at(r1, t) for t in th]+[at(r0, t) for t in th[::-1]]; g.poly(O, G0+.10, L.c('soil')); O = O if sum(p[0]*q[1]-q[0]*p[1] for p, q in zip(O, O[1:]+O[:1])) > 0 else O[::-1]
    g.sweep([(*p, 0) for p in O], (0, 0, 1), [(.09, 0), (.09, G0+.17), (.06, G0+.20), (-.06, G0+.20), (-.09, G0+.17), (-.09, G0+.08)], L.t('plain', 3), closed=True); L_ = (r0+r1)/2*2*half
    for r, kd, s, st in ((r0+.32, 'flora', .40, .34), (r0+.72, 'flora', .46, .34), (r1-.32, 'flora', .42, .34)): n = int(L_/st); tufts(g, L, rng, [at(r+rng.uniform(-.1, .1), a-half+.05+(2*half-.1)*(i+.5)/n) for i in range(n)], kd, s, .4, G0+.10)
    m = (r0+r1)/2+.18
    for i in range(5): t = a-half*.78+half*1.56*i/4; bush(g, L, rng, *at(m, t), G0+.10, .42 if i % 2 else .50, .85, 11)
