"""只给预览用：公共道具和树的替身（按规格尺寸做的简化模型），以及校外的城市、海湾、山。不进 FBX。"""
import math
import numpy as np
from kit import *
from parts import *
from trees import *
from data import G0


def _bench(g, L):
    w, s = L.c('wood'), L.c('iron_l')
    for i in range(3): g.box((-.8, -.18+.17*i, .42), (.8, -.03+.17*i, .455), w, bevel=.01)
    for i in range(2): g.box((-.8, -.26, .54+.14*i), (.8, -.225, .65+.14*i), w, bevel=.01)
    for x in (-.62, .62): g.bar((x, -.2, 0), (x, -.2, .42), .05, s); g.bar((x, .25, 0), (x, .25, .42), .05, s); g.bar((x, -.2, .40), (x, .3, .40), .05, s); g.bar((x, -.2, .40), (x, -.27, .8), .04, s); g.bar((x, -.24, .62), (x, .24, .62), .04, s); g.bar((x, .24, .42), (x, .24, .62), .04, s)


def _vend(g, L, c):
    g.box((-.575, -.375, .06), (.575, .36, 1.83), L.c(c), bevel=.03); g.box((-.5, -.3, 0), (.5, .3, .06), L.c('dim')); g.box((-.5, .36, .92), (.32, .37, 1.72), L.lamp, skip='y')
    for r in range(3): [g.lathe([(.033, 0), (.033, .13), (.02, .16), (0, .16)], (-.43+.115*i, .385, .98+.25*r), 6, L.c(('red', 'sky', 'lime', 'orange', 'white', 'plum', 'yellow')[(i*2+r*3) % 7])) for i in range(7)]; g.box((-.5, .36, .95+.25*r), (.32, .43, .97+.25*r), L.c('white'))
    g.box((.37, .36, 1.05), (.52, .375, 1.6), L.c('alu')); g.box((-.4, .355, .22), (.3, .372, .48), L.c('dim')); g.box((-.5, .355, .58), (.5, .37, .84), L.c('white'))


def _bike(g, L, c):
    for y in (-.53, .53): g.tube([(0, y+.33*math.cos(t), .33+.33*math.sin(t)) for t in np.linspace(0, TAU, 17)[:-1]], .022, 5, L.c('rubber'), closed=True); [g.bar((0, y, .33), (0, y+.32*math.cos(t), .33+.32*math.sin(t)), .006, L.c('steel')) for t in np.linspace(0, TAU, 9)[:-1]]; g.tube([(0, y+.37*math.cos(t), .33+.37*math.sin(t)) for t in np.linspace(.3, 2.6, 7)], .02, 4, L.c(c))
    s = L.c(c)
    for a, b in (((0, -.53, .33), (0, -.2, .66)), ((0, -.53, .33), (0, -.08, .30)), ((0, -.08, .30), (0, -.22, .80)), ((0, -.08, .30), (0, .40, .72)), ((0, -.20, .66), (0, .38, .78)), ((0, .53, .33), (0, .37, .95))): g.tube([a, b], .018, 5, s)
    g.box((-.07, -.36, .80), (.07, -.10, .86), L.c('bark_d'), bevel=.02); g.tube([(-.27, .24, .98), (-.1, .36, 1.0), (.1, .36, 1.0), (.27, .24, .98)], .013, 5, L.c('steel'))
    g.box((-.16, .42, .66), (.16, .70, .90), L.c('oak_d'), bevel=.02, skip='Z')


def _lamp(g, L):
    ir = L.c('iron_l'); g.lathe([(.20, 0), (.20, .12), (.14, .2), (.10, .5), (.07, .58), (.05, .7), (.042, 2.9), (.07, 2.95), (.07, 3.02), (.03, 3.06)], (0, 0, 0), 9, ir); g.add(lantern(L, .82), shift(0, 0, 3.02))


def _parasol(g, L, k):
    g.lathe([(.42, .70), (.44, .72), (.44, .74), (0, .75)], (0, 0, 0), 14, L.c('white')); g.cyl((0, 0, 0), .03, 2.3, 6, L.c('white')); g.cyl((0, 0, 0), .26, .06, 12, L.c('steel_d')); n = 8
    for i in range(n): a, b = i*TAU/n, (i+1)*TAU/n; p = [(1.1*math.cos(a), 1.1*math.sin(a), 1.98), (1.1*math.cos(b), 1.1*math.sin(b), 1.98), (0, 0, 2.4)]; g.tris([p, p[::-1]], L.c(('pink', 'sky', 'term')[k % 3] if i % 2 else 'white'))
    for i in range(3): a = i*TAU/3+.5; x, y = .78*math.cos(a), .78*math.sin(a); g.box((x-.19, y-.19, .42), (x+.19, y+.19, .46), L.c('white'), bevel=.01); g.push(rotz(a, (x, y, 0))); g.box((.17, -.19, .46), (.20, .19, .82), L.c('white'), bevel=.01); g.pop(); [g.bar((x+u*.16, y+v*.16, 0), (x+u*.16, y+v*.16, .42), .02, L.c('steel')) for u in (-1, 1) for v in (-1, 1)]


def model(id, L, rng, v=0):
    g = Geo()
    if id == 'bench_wood': _bench(g, L)
    elif id == 'bench_stone': g.box((-.9, -.25, .34), (.9, .25, .45), L.t('plain', 3), bevel=.03); [g.box((x-.13, -.2, 0), (x+.13, .2, .34), L.c('stone'), bevel=.02) for x in (-.6, .6)]
    elif id.startswith('vending'): _vend(g, L, 'white' if id[-1] == 'a' else 'red')
    elif id == 'bins': [(g.box((x-.28, -.25, 0), (x+.28, .25, .92), L.c(c), bevel=.03), g.box((x-.3, -.27, .92), (x+.3, .27, 1.0), L.c('alu_d'), bevel=.03), g.box((x-.16, .24, .72), (x+.16, .256, .80), L.c('dim'))) for x, c in ((-.3, 'sky_d'), (.3, 'green'))]
    elif id == 'mailbox': g.lathe([(.22, 0), (.22, .08), (.18, .12), (.18, .9), (.25, .95), (.25, 1.22), (.2, 1.32), (0, 1.35)], (0, 0, 0), 14, L.c('red')); g.box((-.13, .22, 1.08), (.13, .26, 1.13), L.c('dim'))
    elif id.startswith('bike_') and id != 'bike_rack': _bike(g, L, ('sky', 'white', 'red', 'term', 'navy')[v % 5])
    elif id == 'bike_rack': [g.tube([(x-.12, -.3, 0), (x-.12, -.3, .5), (x-.05, -.3, .6), (x+.05, -.3, .6), (x+.12, -.3, .5), (x+.12, -.3, 0)], .018, 5, L.c('steel')) for x in np.linspace(-1.0, 1.0, 5)]; g.bar((-1.2, -.3, .03), (1.2, -.3, .03), .05, L.c('steel')); g.bar((-1.2, .3, .03), (1.2, .3, .03), .05, L.c('steel'))
    elif id == 'lamp_retro': _lamp(g, L)
    elif id == 'road_mirror': g.cyl((0, 0, 0), .04, 2.4, 6, L.c('orange')); g.lathe([(.0, .0), (.32, .02), (.34, .08), (0, .10)], (0, .02, 2.45), 16, L.c('orange'), axis=1); g.lathe([(.29, 0), (0, .03)], (0, .12, 2.45), 16, L.c('sky'), axis=1)
    elif id == 'planter': g.box((-.6, -.225, 0), (.6, .225, .34), L.b('plank', 5), bevel=0); g.box((-.62, -.245, .30), (.62, .245, .36), L.c('oak'), bevel=.015); [bush(g, L, rng, x, 0, .33, .24, .9, 9, ('bush', 'flora')) for x in (-.36, 0, .36)]
    elif id == 'pots': [(g.lathe([(r*.7, 0), (r, h), (r*.8, h)], (x, y, 0), 9, L.c(c)), bush(g, L, rng, x, y, h, r*1.3, 1.0, 8, ('leaf0', 'flora'))) for x, y, r, h, c in ((-.25, 0, .16, .3, 'terra'), (.12, .08, .13, .22, 'white'), (.32, -.1, .1, .18, 'terra'))]
    elif id == 'a_board': [g.quads([[(-.3, s*.25, 0), (.3, s*.25, 0), (.3, 0, .9), (-.3, 0, .9)][::s]], L.c('oak_d')) for s in (-1, 1)]; [g.quads([[(-.25, s*.236, .12), (.25, s*.236, .12), (.25, s*.04, .82), (-.25, s*.04, .82)][::s]], L.c('green_d')) for s in (-1, 1)]
    elif id == 'cone': g.box((-.18, -.18, 0), (.18, .18, .04), L.c('orange')); g.lathe([(.13, .04), (.03, .7), (0, .7)], (0, 0, 0), 10, L.c('orange')); g.lathe([(.098, .28), (.072, .44)], (0, 0, 0), 10, L.c('white'))
    elif id == 'fountain_drink': g.box((-.16, -.16, 0), (.16, .16, .82), L.c('alu'), bevel=.03); g.box((-.2, -.2, .82), (.2, .2, .95), L.c('steel'), bevel=.04)
    elif id == 'crates': [g.box((x-.21, y-.28, z), (x+.21, y+.28, z+.28), L.c(c), bevel=.02) for x, y, z, c in ((-.22, 0, 0, 'term'), (.23, 0, 0, 'yellow'), (-.2, 0, .29, 'sky'), (.2, .02, .29, 'term'), (-.02, 0, .58, 'yellow'))]
    elif id == 'boxes': [g.box((x-w/2, y-w/2, z), (x+w/2, y+w/2, z+w*.8), L.c('crate'), bevel=.01) for x, y, z, w in ((-.22, 0, 0, .52), (.26, .05, 0, .42), (-.15, 0, .42, .4))]
    elif id == 'parasol_set': _parasol(g, L, v)
    elif id == 'wifi_beacon': g.lathe([(.4, 0), (.4, .16), (.28, .24), (.14, .4), (.10, 2.3), (.2, 2.5), (.2, 2.62), (.05, 2.8), (.03, 3.2), (0, 3.2)], (0, 0, 0), 14, L.c('white')); g.lathe([(.205, 2.52), (.205, 2.60)], (0, 0, 0), 14, L.c('term')); [g.tube([(q*math.cos(t), 0, 2.66+q*math.sin(t)) for t in np.linspace(.6, math.pi-.6, 7)], .022, 5, L.c('term')) for q in (.28, .42)]
    elif id == 'sakura_young': cherry(g, L, rng, 4.0, 1.7, 4, 20, .72, .13, False)
    elif id.startswith('sakura'): cherry(g, L, rng, 6.7, 3.45, 5, 26, 1.02, .30, False)
    elif id.startswith('tree_green'): green_tree(g, L, rng, 7.0, 2.7, 24, 1.25, ('leaf0', 'leaf1') if id[-1] == 'a' else ('leaf1', 'leaf0'))
    elif id == 'ginkgo': green_tree(g, L, rng, 7.2, 2.0, 24, 1.15, ('leaf0',), 'leaf')
    elif id == 'pine': conifer(g, L, rng, 8.0, 1.9)
    elif id == 'hedge': g.box((-1, -.3, 0), (1, .3, .82), L.c('leaf_d'), bevel=.08); C = np.array([(x, y, z) for x in np.linspace(-.9, .9, 7) for y, z in ((-.3, .22), (-.3, .6), (.3, .22), (.3, .6), (-.15, .86), (.15, .86))]); N = np.array([(0, -.8 if z < .8 and y < 0 else .8 if z < .8 else 0, .6 if z < .8 else 1) for x, y, z in C], float); N /= np.linalg.norm(N, axis=1, keepdims=True); cards(g, C, N, .55, L.k('bush'), rng, .1, .25)
    elif id == 'bush_round': bush(g, L, rng, 0, 0, 0, .55, .95, 18)
    elif id.startswith('flowers'): g.push(np.eye(4)); tufts(g, L, rng, rng.uniform(-.42, .42, (12, 2)), 'flora', .36, .4, .02); g.pop()
    elif id == 'grass': tufts(g, L, rng, rng.uniform(-.25, .25, (5, 2)), 'tuft', .34, .4, .02)
    else: g.box((-.4, -.4, 0), (.4, .4, 1), L.c('mint'))
    return g


def props(L, lst, seed=3):
    """按 layout 的 props 摆替身。每种做几个变体。"""
    rng = np.random.default_rng(seed); cache = {}; g = Geo(); nv = dict(sakura_young=2, sakura_a=2, sakura_b=2, sakura_c=2, tree_green_a=2, tree_green_b=2, bike_a=5, bike_b=5, parasol_set=3)
    for i, p in enumerate(lst):
        k = (p['id'], i % nv.get(p['id'], 1))
        if k not in cache: cache[k] = model(p['id'], L, rng, k[1]+(2 if p['id'] == 'bike_b' else 0))
        x, z, y = p['pos']; m = rotz(-math.radians(p['yaw']), (x, y, z)); s = p['scale']; m[:3, :3] *= s; g.add(cache[k], m)
    return g


def gym(g, L):
    """体育馆替身：拱顶、墙柱、高窗。"""
    x0, x1, y0, y1, h = 160, 214, -40, 8, 9.0; g.box((x0, y0, 0), (x1, y1, h), L.c('cream'), skip='z'); m = (y0+y1)/2; hw = (y1-y0)/2+1.2; th = np.linspace(0, math.pi, 13); pr = [(m+hw*math.cos(t), h+5.6*math.sin(t)) for t in th]
    for (a, za), (b, zb) in zip(pr, pr[1:]): g.quads([[(x0-1.2, a, za), (x1+1.2, a, za), (x1+1.2, b, zb), (x0-1.2, b, zb)]], L.c('sky'))
    for X, s in ((x0-1.0, 1), (x1+1.0, -1)): [g.tris([[(X, m, h), (X, a, za), (X, b, zb)][::s], [(X, m, h), (X, a, za), (X, b, zb)][::-s]], L.c('white')) for (a, za), (b, zb) in zip(pr, pr[1:])]
    for k in range(9): y = y0+(y1-y0)*k/8; g.box((x0-.7, y-.45, 0), (x0, y+.45, h), L.c('white'), skip='z')
    w = Geo(up=1); W = (y1-y0)/2; n = 8
    for k in range(n): c = -W+(k+.5)*2*W/n; w.quad((c-2.0, 4.6, .06), (c+2.0, 4.6, .06), (c+2.0, 7.8, .06), (c-2.0, 7.8, .06), L.w('corr0'), b=.3); w.box((c-2.2, 3.4, 0), (c+2.2, 3.7, .2), L.c('sky'), skip='z')
    g.add(w, wall((x0, m, 0), (-1, 0)))


def city(L, seed=11):
    """校外：马路、街区里的房子、高楼、海湾、岛和山。只求轮廓和色块对。"""
    rng = np.random.default_rng(seed); g = Geo(); sea = Geo(); pave, asp = L.c('sand'), L.c('gravel'); wins = [f'class{i}' for i in range(5)]+['corr0', 'corr1', 'corr2']
    g.quad((-900, -420, -.03), (900, -420, -.03), (900, 700, -.03), (-900, 700, -.03), L.c('leaf_l')); g.quad((-245, -393, -.01), (245, -393, -.01), (245, 86, -.01), (-245, 86, -.01), asp); mats = {}
    for cx in (-160, 0, 160):
        for cy in (0, -160, -320):
            if cx == 0 and cy == 0: continue
            e = 73 if cy or cx else 0; x0 = cx-73-(0 if not (cy == 0 and cx == 160) else -14); x0 = 87 if (cy == 0 and cx == 160) else -233 if cx == -160 else cx-73; x1 = -87 if (cy == 0 and cx == -160) else cx+73; g.box((x0, cy-73, -.02), (x1, cy+73, .12), pave if (cx, cy) != (0, -160) else L.c('leaf_l'), skip='z')
    for x in (-80, 80): [g.quad((x-.12, y, .004), (x+.12, y, .004), (x+.12, y+3, .004), (x-.12, y+3, .004), L.c('white')) for y in np.arange(-390, -84, 7)]
    for y in (-80, -240): [g.quad((x, y-.12, .004), (x+3, y-.12, .004), (x+3, y+.12, .004), (x, y+.12, .004), L.c('white')) for x in np.arange(-230, 230, 7)]
    for i in range(7): x = -2.7+.9*i; g.quad((x-.24, -82.0, .006), (x+.24, -82.0, .006), (x+.24, -76.2, .006), (x-.24, -76.2, .006), L.c('white'))
    walls = ('white', 'cream', 'lav', 'mint', 'sand', 'peach', 'sky'); roofs = ('redroof', 'roofnavy', 'green', 'roofgray', 'navy')
    def house(x, y, w, d, h, flat):
        c, r = walls[int(rng.integers(7))], roofs[int(rng.integers(5))]; g.box((x-w/2, y-d/2, 0), (x+w/2, y+d/2, h), L.c(c), skip='z'); nf = max(1, round(h/3.3))
        for n, hw in (((0, -1), w/2), ((0, 1), w/2), ((1, 0), d/2), ((-1, 0), d/2)):
            q = Geo(up=1); k = max(1, round(hw*2/4)); step = hw*2/k
            for f in range(nf):
                z = h/nf*f
                for i in range(k): u = -hw+step*(i+.5); ww = step*.33; q.quad((u-ww, z+1.0, .06), (u+ww, z+1.0, .06), (u+ww, z+2.5, .06), (u-ww, z+2.5, .06), L.w(wins[int(rng.integers(8))]), b=float(rng.random()))
                if f: q.box((-hw-.05, z-.1, 0), (hw+.05, z+.08, .16), L.c('white'), skip='z')
            g.add(q, wall((x+n[0]*w/2, y+n[1]*d/2, 0), n))
        if flat: g.box((x-w/2-.2, y-d/2-.2, h), (x+w/2+.2, y+d/2+.2, h+.7), L.c('white'), skip='z'); g.box((x-1.4, y-1.4, h+.7), (x+1.4, y+1.4, h+2.6), L.c('alu')); g.cyl((x+w*.28, y, h+.7), .9, 1.7, 8, L.c('steel'))
        else:
            e = .5; zz = h+min(w, d)*.34; A = [(x-w/2-e, y-d/2-e, h), (x+w/2+e, y-d/2-e, h), (x+w/2+e, y+d/2+e, h), (x-w/2-e, y+d/2+e, h)]; s = L.c(r); i = max(0, (w-d)/2); a, b = (x-i, y, zz), (x+i, y, zz); g.quads([[A[0], A[1], b, a], [A[2], A[3], a, b]], s); g.tris([[A[1], A[2], b], [A[3], A[0], a]], s)
    for cx in (-160, 0, 160):
        for cy in (-160, -320, 0):
            if (cx, cy) in ((0, 0), (160, 0)): continue
            tall = cy == -320 and cx >= 0; n = 5
            for i in range(n):
                for j in range(n):
                    if (cx, cy) == (0, -160) and (abs(i-2) < 1 or rng.random() < .45): continue
                    x, y = cx+(i-(n-1)/2)*27+rng.uniform(-3, 3), cy+(j-(n-1)/2)*27+rng.uniform(-3, 3); w, d = rng.uniform(11, 19), rng.uniform(10, 17)
                    if cx == -160 and cy == 0 and x+w/2 > -89: continue
                    h = (rng.uniform(16, 26) if cx > 0 and x > 195 else rng.uniform(6.5, 9.5)) if tall else rng.uniform(5.5, 8.5); house(x, y, w, d, h, tall or rng.random() < .35)
    trees_ = [model(f'tree_green_{k}', L, rng) for k in 'ab']+[model('sakura_a', L, rng)]
    for i in range(26): y = -92-5.6*i; [g.add(trees_[2], shift(sx*9.5+rng.uniform(-.6, .6), y, .1)) for sx in (-1, 1)]
    for k in range(20): g.add(trees_[k % 2], shift(rng.uniform(-70, 70), rng.uniform(-230, -90), .1))
    # 运动区：草地、跑道、体育馆
    g.quad((100, -60, .14), (150, -60, .14), (150, 50, .14), (100, 50, .14), L.c('leaf')); gym(g, L); [g.add(trees_[k % 3], shift(92+rng.uniform(-1, 1), y, .1)) for k, y in enumerate(np.arange(-68, 72, 11)) if min(abs(y+30), abs(y), abs(y-40)) > 5]
    # 海、岛、山
    sea.quad((-3000, -3200, -3), (3000, -3200, -3), (3000, -404, -3), (-3000, -404, -3), L.c('white')); sea.quad((245, -404, -2.9), (310, -404, -2.9), (310, 700, -2.9), (245, 700, -2.9), L.c('white')); g.box((-900, -404, -3), (900, -396, .8), L.c('conc'))
    def hills(cx, cy, r, h, n, s, sy=1.0):
        m = 26; a = np.linspace(0, TAU, m, endpoint=False); lv = np.linspace(0, 1, 7); ph = rng.uniform(0, 6, 4); R = [r*(1-t)**.75*(1+.12*np.sin(3*a+ph[0])+.07*np.sin(5*a+ph[1])+.04*np.sin(9*a+ph[2])) for t in lv]; V = np.stack([np.stack([cx+q*np.cos(a), cy+q*np.sin(a)*sy, np.full(m, -4+h*t)], 1) for q, t in zip(R, lv)]); W = np.roll(V, -1, 1); Q = np.stack([V[:-1], W[:-1], W[1:], V[1:]], 2).reshape(-1, 4, 3); C = np.array([cx, cy, -h*.3]); N = Q-C; N[..., 2] *= r/h*.8; N /= np.linalg.norm(N, axis=2, keepdims=True); g.quads(Q, L.c(s), N=N)
    for cx, cy, r, h, s in ((-900, -900, 330, 130, 'leaf'), (-520, -1500, 420, 150, 'sky_d'), (700, -1700, 520, 190, 'sky_d'), (150, -2300, 480, 120, 'sky'), (1100, -900, 380, 150, 'leaf'), (260, -1050, 90, 34, 'leaf_d')): hills(cx, cy, r, h, 0, s, .5)
    for cx, cy, r, h, s in ((-420, 60, 190, 85, 'leaf'), (-520, -260, 230, 95, 'leaf_d'), (-330, 330, 230, 110, 'leaf_d'), (0, 420, 260, 120, 'leaf'), (330, 420, 250, 105, 'leaf_d'), (620, 100, 260, 90, 'leaf'), (-650, -700, 260, 90, 'leaf'), (720, -420, 220, 70, 'leaf_d')): hills(cx, cy, r, h, 0, s)
    x, y = 215, -520; g.lathe([(5, -3), (4.2, 2), (3.2, 2.2), (2.3, 24), (3.2, 24.6), (3.2, 26), (1.9, 26), (1.9, 30), (2.6, 30.4), (0, 34)], (x, y, 0), 14, L.c('white')); g.lathe([(1.95, 26.2), (1.95, 29.8)], (x, y, 0), 14, L.lamp)
    return g, sea
