"""全区布置：树、绿篱、长椅、路灯这些公共道具的位置，路人的路网，站位，分区，还有草坪上的雕塑和野餐布。"""
import math
import numpy as np
from kit import *
from parts import *
from trees import bush, tufts, petals, scatter
from ground import RING, FX, FY, SAK, kind_at
from data import G0
from gate import planter

T = 0.60
AVENUE = [(s*x, y) for s in (-1, 1) for x, y in ((8.3, -56.4), (8.3, -47.2), (9.0, -42.0))]
CHERRY = AVENUE+[(s*x, y) for s in (-1, 1) for x, y in ((15.4, -56.6), (16.4, -49.6), (18.6, -42.4), (12.7, -21.3))]+[
    (-32.0, -22.2), (79.6, -36.6), (69.0, -37.0), (79.2, -22.6), (53.4, -12.4), (56.8, 21.4), (77.6, 30.4), (79.4, 8.0), (-31.2, 19.4), (31.2, 18.4), (57.6, 50.4), (67.0, 57.0), (56.4, 67.0), (-48.0, 66.2), (-74.6, 43.4), (-25.4, -49.4), (-36.4, -40.2)]
GREEN = [(-75.0, -47.0), (-71.6, -37.4), (-60.0, -47.0), (-40.6, -51.6), (-75.2, 6.0), (-75.0, 54.0), (-56.2, 4.6), (-56.4, -11.0), (30.0, -49.0), (52.6, -55.0), (61.0, -45.4), (73.0, -54.0), (81.4, -46.4), (46.8, -20.4), (80.6, -11.6), (47.0, 21.0), (47.2, -8.4), (80.2, 51.0), (81.4, 67.6), (-36.0, 67.2), (-22.0, 67.6), (-75.4, -20.0)]
GINKGO = [(-7.5, 67.4), (8.0, 67.2), (23.0, 67.6), (38.4, 67.2), (24.0, -66.8), (57.6, -66.6)]


def sculpture(g, col, L, rng, lay):
    """「共生之环」：两个环套在一起，一粉一绿，底座是圆石台。"""
    x, y = RING; tr = L.t('plain', 3); c = (x, y, 0); g.lathe([(1.75, 0), (1.75, .30), (1.68, .36), (1.35, .36), (1.35, .62), (1.28, .68), (0, .70)], c, 32, tr); g.lathe([(1.36, .40), (1.36, .58)], c, 32, L.c('navy'))
    for k, (nm, a, tilt, off, r) in enumerate((('pink', .28, .16, -.62, 1.12), ('term', 1.16, -.20, .62, 1.0))):
        u = np.array([math.cos(a), math.sin(a), 0]); v = np.array([-math.sin(a)*math.sin(tilt), math.cos(a)*math.sin(tilt), math.cos(tilt)]); o = np.array([x, y, .66+r+.05])+u*off*.6; th = np.linspace(0, TAU, 37)[:-1]; g.tube([o+(u*math.cos(t)+v*math.sin(t))*r for t in th], .105+.045*np.cos(th+math.pi/2), 10, L.c(nm), closed=True)
    g.tube([(x, y, .66), (x, y, 1.10), (x, y, 1.78)], [.075, .035, .03], 8, L.c('gold')); g.ball((x, y, 1.92), .20, L.c('gold'), 12, 8); w = Geo(up=1); w.box((-.36, .06, 0), (.36, .30, .03), L.c('bronze'), bevel=.01, skip='z'); picture(w, L.p('emblem_s'), 0, .18, .034, .2, .2); g.add(w, wall((x, y-1.74, 0), (0, -1))); col.prism(circle(x, y, 1.76, 14), 0, 3.2)
    for k in range(9):
        a = k*TAU/9+.2
        if any(abs((a-b+math.pi) % TAU-math.pi) < .42 for b in (math.atan2(-2.5, -2.0), math.atan2(2.5, 1.6))): continue
        bush(g, L, rng, x+5.0*math.cos(a), y+5.0*math.sin(a), G0, .52, .8, 12)
    lay.spot('symbiosis', 'photo', '共生之环', (x-1.2, y-3.4), 20); lay.stand((x+3.3, y+.5), 262, 'phone', 'student'); lay.stand((x+2.7, y-1.7), 302, 'stand', 'adult')


def picnic(g, col, L, rng, x, y, a, lay):
    """樱花下的野餐布：格子布、便当、保温壶、书包。"""
    g.push(rotz(a, (x, y, G0+.035))); w, h = 2.4, 1.8; n, m = 8, 6
    for i in range(n):
        for j in range(m): x0, y0 = -w/2+w*i/n, -h/2+h*j/m; g.quad((x0, y0, .008), (x0+w/n, y0, .008), (x0+w/n, y0+h/m, .008), (x0, y0+h/m, .008), L.c(('white', 'pink', 'red')[(i % 2)+(j % 2)]))
    for bx, by, c in ((-.2, .1, 'navy'), (.25, -.15, 'red')): g.box((bx-.14, by-.1, .01), (bx+.14, by+.1, .085), L.c(c), bevel=.015, skip='z'); g.quad((bx-.115, by-.075, .087), (bx-.0, by-.075, .087), (bx-.0, by+.075, .087), (bx-.115, by+.075, .087), L.c('white')); g.quad((bx+.01, by-.075, .087), (bx+.115, by-.075, .087), (bx+.115, by+.075, .087), (bx+.01, by+.075, .087), L.c('leaf_l' if c == 'navy' else 'orange'))
    g.lathe([(.05, 0), (.05, .22), (.035, .25), (.04, .26), (.04, .31), (0, .32)], (.55, .35, .01), 9, L.c('term')); [g.lathe([(.028, 0), (.036, .075), (.028, .07)], (.42+.12*i, .1+.05*i, .01), 7, L.c('white')) for i in range(2)]
    for bx, by, c, r in ((-.95, .62, 'bark_d', .4), (.98, -.60, 'navy', 2.2)): g.push(rotz(r, (bx, by, .01))); g.box((-.19, -.07, 0), (.19, .07, .28), L.c(c), bevel=.03, skip='z'); g.box((-.19, .07, .02), (.19, .095, .17), L.c(c), bevel=.015); g.tube([(-.08, 0, .27), (-.07, 0, .34), (.07, 0, .34), (.08, 0, .27)], .012, 5, L.c('bark_d')); g.pop()
    g.pop(); c, s = math.cos(a), math.sin(a); f = lambda u, v: (x+u*c-v*s, y+u*s+v*c, G0+.045)
    lay.stand(f(-.75, -.25), 90-math.degrees(a), 'sit', 'student'); lay.stand(f(.72, .3), 270-math.degrees(a), 'sit', 'student'); lay.stand(f(.1, .72), 180-math.degrees(a), 'sit', 'student'); lay.spot('picnic', 'talk', '樱花下野餐', f(-.4, -1.7), -math.degrees(a))


def furniture(lay, slope_z):
    """公共道具：只写 id 和位置。"""
    r = np.random.default_rng(77); G = G0+.03
    for i, (x, y) in enumerate(CHERRY): lay.prop('sakura_'+'abc'[(i*2+i//3) % 3], x, y, r.uniform(0, 360), G, r.uniform(.92, 1.12))
    for i, (x, y) in enumerate(GREEN): lay.prop('tree_green_'+'ab'[i % 2], x, y, r.uniform(0, 360), G, r.uniform(.88, 1.12))
    for x, y in GINKGO: lay.prop('ginkgo', x, y, r.uniform(0, 360), G, r.uniform(.9, 1.1))
    for i, y in enumerate(np.linspace(-65, 65, 11)): x, y = -81.8+r.uniform(-.2, .2), y+r.uniform(-1.6, 1.6); lay.prop('pine', x, y, r.uniform(0, 360), slope_z(x, y)-.05, r.uniform(.86, 1.18))
    for s in (-1, 1):
        for y in (-57.4, -55.35, -47.8, -45.75): lay.prop('hedge', s*5.45, y, 90, G)
        for y in (-59.2, -53.9, -49.35, -44.6): lay.prop('lamp_retro', s*5.35, y, 90 if s < 0 else 270, G)
    for x in (24.6, 40.6-6, 56.4, 72.4, -24.6, -40.0, -58.6): lay.prop('lamp_retro', x, -33.3, 0, G)
    for x, y in ((41.0, -6.2), (41.0, 9.6), (41.0, 25.2), (-41.0, -6.2), (-41.0, 9.6), (-41.0, 25.2), (56.2, 3.9), (74.6, 3.9), (14.2, 35.7), (29.0, 35.7), (60.0, 35.8), (76.0, 35.8), (-27.6, 35.8), (-31.5, 62.7), (-1.5, 62.7), (28.5, 62.7), (52.7, 52.0), (-66.0, 8.8), (-59.8, -22.0), (-53.0, 48.4), (-30.0, -14.2), (30.0, -14.2)): lay.prop('lamp_retro', x, y, 0, G if kind_at(x, y) == 'grass' else G0)
    for x, y, a in ((30.4, -33.6, 0), (52.4, -33.6, 0), (66.0, -33.6, 0), (-30.4, -33.6, 0), (-54.0, -33.6, 0), (44.0, -26.6, 180), (72.0, -26.6, 180), (41.2, -14.0, 270), (41.2, 14.4, 270), (-41.2, 2.0, 90), (-41.2, 17.0, 90), (22.0, 35.6, 0), (71.6, 35.6, 0), (-59.8, 2.0, 270), (-59.8, -8.0, 270), (12.0, 62.8, 180), (-18.0, 62.8, 180)): lay.prop('bench_wood', x, y, a, G if kind_at(x, y) == 'grass' else G0)
    for x, y in ((-34.0, -9.2), (34.0, -9.2)): lay.prop('bins', x, y, 90 if x < 0 else 270)
    for x, y in ((20.4, -22.4), (28.6, -21.8), (-17.6, -24.6), (-30.4, -25.4), (43.4, -34.8), (62.0, -35.0), (44.0, 6.2), (44.0, 30.8), (70.0, 6.0), (-44.0, 12.6), (-44.4, 30.4), (50.8, -26.0), (-20.4, -34.6), (-45.0, -34.8), (20.6, -34.8), (-54.6, 14.6)): lay.prop(('flowers_a', 'flowers_b')[int(r.integers(2))], x, y, r.uniform(0, 360), G, r.uniform(.9, 1.25))
    for x, y in ((-20.0, -19.6), (20.0, -19.6), (-33.4, -26.2), (43.2, -25.2), (42.6, -4.4), (42.6, 4.4), (57.6, 5.4), (76.6, 5.0), (-43.6, 6.0), (-43.6, 22.0), (-28.6, 16.2), (28.8, 16.0), (43.0, 18.0), (55.4, -20.4), (69.6, -14.2), (-60.0, 13.4), (55.6, 30.4), (72.0, 44.6), (54.8, 60.6), (-46.0, 64.4)): lay.prop('bush_round', x, y, r.uniform(0, 360), G, r.uniform(.9, 1.3))
    for x in (-68.0, -30.0, -14.4, 14.4, 46.0): lay.prop('hedge', x, 64.4, 0, G)
    for x, y, a in ((9.0, -14.0, 180), (-9.0, -14.0, 180)): lay.prop('a_board', x, y, a)
    for i, x in enumerate((-56.2, -41.2, -32.6, -24.4)): lay.prop('sakura_young', x, -61.3, r.uniform(0, 360), G, r.uniform(.94, 1.08))          # 自行车区北沿的绿带
    for x in (-58.6, -56.5, -54.4, -45.6, -43.5, -36.4, -34.3, -28.4, -26.3, -22.0): lay.prop('hedge', x, -62.22, 0, G)
    for x in (-53.2, -45.0, -38.9, -30.4): lay.prop('flowers_b', x, -61.3, r.uniform(0, 360), G, r.uniform(.9, 1.2))
    lay.prop('bench_stone', 59.2, -44.4, 295, G); lay.spot('lawn_bench', 'sit', '草坪石凳', (59.2, -44.4, G+.45), 295); lay.prop('bench_wood', -61.9, -49.6, 80, G); lay.stand((-61.9, -49.6, G+.45), 80, 'sit', 'student')
    lay.prop('mailbox', 47.2, 40.9, 180); lay.prop('fountain_drink', 34.4, 3.4, 90); lay.prop('fountain_drink', -34.4, 3.4, 270)


def pads(g, L):
    """草地上的信标底盘：石圈、绿色细环。"""
    g.lathe([(1.16, 0), (1.16, G0+.035), (1.13, G0+.05), (.94, G0+.05)], (52.0, -4.55, 0), 32, L.t('plain', 3)); g.lathe([(.94, G0+.05), (.86, G0+.05)], (52.0, -4.55, 0), 32, L.c('term')); g.lathe([(.86, G0+.05), (0, G0+.05)], (52.0, -4.55, 0), 32, L.c('stone'))


def beds(g, col, L, rng):
    """教学楼南墙根的花坛，台阶和门前留开。"""
    for x0, x1 in ((-44.2, -34.4), (-28.2, -20.4), (-18.8, -9.9), (9.9, 20.2), (21.6, 31.6), (33.0, 44.2)): planter(g, col, L, rng, x0, x1, 40.95, 41.86, .50, 0, None, True, .15)
    for x0, x1 in ((-29.8, -20.0), (-14.4, -8.6), (8.6, 20.0), (21.2, 29.8)): planter(g, col, L, rng, x0, x1, 11.75, 12.65, .42, T-.02, None, True, .15)


def walk(lay):
    """路人的路网。除了保健室门口那两段，边都落在净宽两米以上的路面上。"""
    n, e = lay.node, lay.edge
    n('gate', 0, -73); n('g1', 0, -66); n('g2', 0, -58); n('g3', 0, -50); n('g4', 0, -43.6); e('gate', 'g1', 5.5); n('gx', 0, -61.7); e('g1', 'gx', 5); e('gx', 'g2', 5); e('g2', 'g3', 5); e('g3', 'g4', 5); n('gx', 0, -61.7); n('guard', 6.6, -62.4); e('gx', 'guard', 3); n('bike0', -13.0, -61.7); e('gx', 'bike0', 2.8); n('bike3', -18.0, -63.8); n('bike1', -30.0, -65.0); n('bike2', -49.6, -65.0); e('bike0', 'bike3', 3); e('bike3', 'bike1', 3); e('bike1', 'bike2', 3)
    for k in range(8): a = -math.pi/2+k*TAU/8; n(f'f{k}', FX+7.8*math.cos(a), FY+7.8*math.sin(a))
    for k in range(8): e(f'f{k}', f'f{(k+1) % 8}', 3)
    e('g4', 'f0', 5); n('fe', 15.5, -30); n('fw', -15.5, -30); e('f2', 'fe', 4); e('f6', 'fw', 4); n('fn', 0, -15.6); e('f4', 'fn', 4)
    n('e1', 37.2, -30); n('e2', 62.4, -30); n('eg1', 87, -30); e('fe', 'e1', 4.5); e('e1', 'e2', 4.5); e('e2', 'eg1', 4.5); n('w1', -37.2, -30); n('w2', -49.4, -30); n('w3', -62.9, -30); e('fw', 'w1', 4.5); e('w1', 'w2', 4.5); e('w2', 'w3', 4.5)
    n('se', 37.2, -15.4); n('sw', -37.2, -15.4); e('fn', 'se', 4); e('fn', 'sw', 4); e('e1', 'se', 4); e('w1', 'sw', 4); n('e3', 37.2, 0); n('w4', -37.2, 0); e('se', 'e3', 4); e('sw', 'w4', 4); n('eg2', 87, 0); n('e4', 67, 0); e('e3', 'e4', 4.5); e('e4', 'eg2', 4.5); n('e5', 37.2, 27); n('w5', -37.2, 27); e('e3', 'e5', 4); e('w4', 'w5', 4)
    n('h0', 0, -14.0); n('h1', 0, -11.0, T); n('h2', 0, -7.4, T); n('h3', 0, 3.0, T); n('h4', 0, 13.0, T); n('c0', 0, 16.2); e('fn', 'h0', 4); [e(a, b, 3) for a, b in (('h0', 'h1'), ('h1', 'h2'), ('h2', 'h3'), ('h3', 'h4'), ('h4', 'c0'))]; n('lib', -15.5, -9.6, T); e('h1', 'lib', 2.5)
    for k in range(8): a = -math.pi/2+k*TAU/8; n(f'c{k+1}', SAK[0]+6.0*math.cos(a), SAK[1]+6.0*math.sin(a))
    for k in range(8): e(f'c{k+1}', f'c{(k+1) % 8+1}', 2.5)
    e('c0', 'c1', 4); n('n0', 0, 35.6); e('c5', 'n0', 4); n('gk0', 0, 39.2); n('gk1', 0, 43.5, .27); e('n0', 'gk0', 4); e('gk0', 'gk1', 2.5); n('wk0', -17.1, 17.0); n('wk1', -17.1, 27.0); n('wk2', -17.1, 38.4); e('wk0', 'wk1', 2.4); e('wk1', 'wk2', 2.4); e('c7', 'wk1', 2.4); n('n1', -8.6, 38.6); e('wk2', 'n1', 2.4); e('n1', 'gk0', 2.4); n('rest', -22.6, 28.4); e('wk1', 'rest', 2.6); n('pond', 12.0, 27.0); e('c3', 'pond', 2.4)
    n('ne', 37.2, 38.8); n('nw', -37.2, 38.8); e('e5', 'ne', 4); e('w5', 'nw', 4); n('s1', 18.6, 38.8); e('gk0', 's1', 4); e('s1', 'ne', 4); n('s2', -29.6, 38.8); e('wk2', 's2', 3); e('s2', 'nw', 4); n('e6', 67, 38.8); n('eg3', 87, 40); e('ne', 'e6', 4.5); e('e6', 'eg3', 4.5); n('lunch0', 67, 9.0); n('lunch1', 67, 19); n('lunch2', 67, 30); e('e4', 'lunch0', 2.4); e('lunch0', 'lunch1', 2.4); e('lunch1', 'lunch2', 2.4); e('lunch2', 'e6', 2.4)
    n('wi0', 62.5, -22.0); n('wi1', 62.5, -12.2); n('wi2', 62.5, -4.6); e('e2', 'wi0', 2.6); e('wi0', 'wi1', 2.6); e('wi1', 'wi2', 2.6); e('wi2', 'e4', 2.6); n('be', 48.5, 39.4); n('b1', 48.6, 48.0); n('b2', 48.6, 59.2); e('ne', 'be', 4); e('be', 'b1', 4); e('b1', 'b2', 4); n('b3', 18.0, 60.4); n('b4', -14.0, 60.4); n('b5', -33.0, 61.3); n('b6', -49.4, 61.5); e('b2', 'b3', 2.6); e('b3', 'b4', 2.6); e('b4', 'b5', 2.6); e('b5', 'b6', 2.4)
    n('b7', -49.3, 39.0); e('b6', 'b7', 3.5); e('b7', 'nw', 4); n('b8', -49.3, 5.0); e('b7', 'b8', 4); e('b8', 'w2', 4); n('q1', -57.0, 64.2); e('b6', 'q1', 3); n('g_1', -62.9, 38.0); n('g_2', -62.9, 24.0); n('g_3', -62.9, 5.0); e('b7', 'g_1', 2.8); e('g_1', 'g_2', 2.6); e('g_2', 'g_3', 2.8); e('g_3', 'w3', 2.8)
    n('r1', 28.0, -62.4); n('r2', 35.4, -56.0); n('r3', 39.2, -50.0); n('r4', 44.6, -43.2); n('r5', 47.6, -39.0); n('r6', 49.0, -31.6); e('guard', 'r1', 2.4); e('r1', 'r2', 2.4); e('r2', 'r3', 2.4); [n(f'ro{k}', RING[0]+3.2*math.cos(math.radians(a)), RING[1]+3.2*math.sin(math.radians(a))) for k, a in enumerate((-133, -178, 140, 98))]; e('r3', 'ro0', 2.0); e('ro0', 'ro1', 2.0); e('ro1', 'ro2', 2.0); e('ro2', 'ro3', 2.0); e('ro3', 'r4', 2.0); e('r4', 'r5', 2.4); e('r5', 'r6', 2.4); e('r6', 'e2', 2.4)
    n('bw1', -52.2, -49.0); n('bw2', -48.8, -40.0); e('bike2', 'bw1', 2.4); e('bw1', 'bw2', 2.4); e('bw2', 'w2', 2.4)
    n('inf0', -31.3, 39.1); n('inf1', -32.1, 40.9, .2); e('s2', 'inf0', 1.4); e('inf0', 'inf1', 1.4)      # 绕开坡道扶手走到保健室门口


def people(lay):
    """还缺的站位、兴趣点、灯光、分区。"""
    s = lay.stand
    for x, y, a, p, w in ((-1.4, -68.0, 180, 'stand', 'student'), (1.8, -63.6, 200, 'chat', 'student'), (1.2, -64.6, 20, 'chat', 'student'), (-2.6, -55.0, 0, 'phone', 'student'), (3.0, -46.0, 215, 'stand', 'adult'), (-3.4, -18.4, 10, 'stand', 'elder'), (14.8, -29.2, 250, 'chat', 'student'), (14.0, -30.4, 60, 'chat', 'student'), (36.0, -9.0, 180, 'phone', 'student'), (36.2, 12.0, 0, 'stand', 'staff'), (-36.4, 6.0, 90, 'phone', 'student'), (60.0, -28.6, 180, 'chat', 'student'), (60.8, -29.8, 330, 'chat', 'student'), (80.0, 1.2, 270, 'stand', 'student'), (78.0, 38.6, 200, 'chat', 'student'), (77.0, 37.6, 30, 'chat', 'student'), (48.0, 46.0, 0, 'phone', 'adult'), (-48.6, 20.0, 180, 'phone', 'student'), (-62.6, -10.0, 90, 'phone', 'student'), (-1.9, 1.0, 90, 'lean', 'student'), (1.7, 6.0, 200, 'chat', 'student'), (.8, 5.2, 40, 'chat', 'student'), (-12.6, -9.0, 200, 'stand', 'student'), (12.0, -9.4, 170, 'work', 'staff')): s((x, y, T if abs(x) < 33 and -12.4 < y < 14 else G0), a, p, w)
    lay.spot('wifi_front', 'wifi', '前庭信标', (-10.6, -25.4), 115); lay.prop('wifi_beacon', -10.6, -25.4, 115); lay.spot('wifi_east', 'wifi', '东路信标', (52.0, -4.55), 0); lay.prop('wifi_beacon', 52.0, -4.55, 0, G0+.05)
    lay.spot('clock_view', 'photo', '仰望钟楼', (0, -41.6), 0); lay.spot('hall_arch', 'look', '穿堂', (0, -4.0, T), 0); lay.spot('lost_item', 'item', '草丛里的钥匙扣', (-52.6, 31.0), 0); lay.spot('notebook', 'item', '长椅上的笔记本', (41.0, 18.8), 300); lay.spot('phone_corner', 'phone', '安静的转角', (50.4, 58.6), 200)
    lay.spawn('gate', (0, -66.0), 0); lay.spawn('courtyard', (0, 17.6), 0); lay.spawn('east', (83.0, 0.0), 270); lay.spawn('library', (-15.5, -9.4, T), 180); lay.spawn('corridor_2f', (0, 38.4), 180); lay.spawn('infirmary', (-32.1, 38.8), 180)
    lay.sound('school', (0, -52, 2), 26); lay.sound('park', (-40, -44, 2), 26); lay.sound('park', (60, -44, 2), 26); lay.sound('school', (37, 0, 2), 24); lay.sound('park', (64, 16, 2), 20); lay.sound('school', (0, 50, 17), 34); lay.sound('indoor', (0, 3, 2), 8)
    for nm, c, w in (('校门', (0, -66), (30, 14)), ('樱花大道', (0, -52), (34, 14)), ('喷泉广场', (0, -30), (30, 24)), ('东南草坪', (52, -48), (62, 32)), ('西南草坪', (-44, -45), (60, 24)), ('自行车棚', (-39, -66), (46, 14)), ('正楼', (0, 1), (66, 28)), ('中庭', (0, 27), (68, 26)), ('教学楼', (0, 47), (92, 20)), ('天台', (0, 49), (90, 14)), ('紫藤架', (62, -12), (14, 14)), ('午餐草坪', (67, 19), (18, 18)), ('温室和菜园', (-64, 24), (20, 22)), ('后院', (-62, 65), (28, 14)), ('校舍背面', (4, 63), (96, 14))): lay.area(nm, c, w)


def build(g, col, L, rng, lay, slope_z):
    sculpture(g, col, L, rng, lay); picnic(g, col, L, rng, -22.2, -45.4, .35, lay)
    pads(g, L); beds(g, col, L, rng); furniture(lay, slope_z); walk(lay); people(lay)
    for p in list(lay.d['props']):
        if p['id'] == 'lamp_retro': x, z, y = p['pos']; lay.lamp((x, y, z+3.35), '#FFD9A0', 9, 'street')
    P = []
    for x, y in CHERRY:
        for k in range(5): a, q = rng.uniform(0, TAU), 3.4*math.sqrt(rng.random()); P.append((x+q*math.cos(a), y+q*math.sin(a)))
    P = np.array(P); k = np.array([kind_at(*p) for p in P]); [petals(g, L, rng, P[k == a], z, (1.1, 2.2)) for a, z in (('grass', G0+.03), ('pave', G0), ('pave2', G0), ('deck', G0))]
    Q = scatter(rng, 26, lambda: (rng.uniform(-4.3, 4.3), rng.uniform(-69, -42)), 1.9); petals(g, L, rng, Q, G0, (1.2, 2.2))
