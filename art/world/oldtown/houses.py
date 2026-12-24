"""房屋：按地块和样式表逐栋生成。每栋用自己编号做随机种子，改一栋不影响别栋。"""
import math, zlib
from contextlib import contextmanager
import numpy as np
from bits import *
import plan as PL


@contextmanager
def seeded(g, key):
    old = g.rng; g.rng = np.random.default_rng(zlib.crc32(key.encode()))
    try: yield g.rng
    finally: g.rng = old


def surf(n): return D(n) if n in ('dark', 'warm', 'plank', 'bamboo', 'shutter', 'tin_b', 'tin_r', 'tin_g') else W(n)


BASE = dict(f=2, wall='cream', gw=None, base='ashlar', wood='beam_d', roof='gable', rc='grey', pitch=28, awn='pent', bays=[('lat', 3.2, {}), ('door', 1., {})], up=[[('grid', 1.2), ('grid', 1.2)]], sign=None, sr='pent', blade=None, lan=None, H=0., trim='post', ext=None, q=2, f1=3.1, noren=None, rtop=(), light='#FFC98A', post=None, mark=())
def ST(**k): d = dict(BASE); d.update(k); return d


# ---------------------------------------------------------------- 立面
HZ = dict(lat=(.05, 2.45), glass=(0, 2.5), door=(.05, 2.2), open=(.02, 2.5), shut=(.02, 2.45), win=(.95, 2.25), plank=(.05, 2.4), house=(.95, 2.2))


def bay(g, L_, k, a, b, o, wood, q):
    z0, z1 = HZ[k]; z1 = o.get('z1', z1); a, b, z0, z1 = a + .006, b - .006, z0 + .005, z1 - .006      # 比洞口小一圈，不和洞壁贴在同一平面
    if k == 'lat': latticed(g, a, b, z0, z1, wood, q=q, open_=o.get('open'), leaf=o.get('leaf', .86))
    elif k == 'glass': glassfront(g, a, b, z0, z1, wood, base=o.get('base', 'brick'), shelf_=o.get('shelf', 'sh_jar'), goods=o.get('goods'), depth=o.get('depth', .7), lampc=o.get('lamp', 'warm'))
    elif k == 'door': door(g, (a + b) / 2, b - a, z1 - .02, o.get('k', 'wood'), wood, handle=o.get('hd', 'r')); o.get('fu') and poster(g, (a + b) / 2, 1.35, 'fu', .34, y=.075)
    elif k == 'open':
        niche(g, a, b, z0, z1, o.get('depth', 1.5), o.get('back', 'sh_jar'), side=o.get('side', 'warm'), floor=o.get('floor', 'beam_w'))
        if o.get('ctr', True): counter(g, a + .05, b - .05, .10, .52, .86, S=surf(o.get('cs', 'warm')), z=z0, skirt=I(o['skirt']) if o.get('skirt') else None)
        if o.get('goods'): o['goods'](g, a + .15, b - .15, .14, .46, z0 + .86)
        cone_lamp(g, (a + b) / 2, .55, z1 - .52, .16, top=z1); L_ and L_.lamp(g, ((a + b) / 2, .2, z1 - .7), o.get('col', '#FFD39A'), 5.0, 'indoor')
    elif k == 'shut': shutterfront(g, a, b, z0, z1, wood, open_=o.get('open', 0.), art=o.get('art'))
    elif k in ('win', 'house'): window(g, a, b, z0, z1, o.get('st', 'lat'), wood, q=q, cell=o.get('cell')); o.get('cage') and cage(g, a - .08, b + .08, z0 - .12, z1 + .1, .34, step=.17 if q > 1 else .27)
    elif k == 'plank':                                      # 排门板
        n = max(3, int(round((b - a) / .36))); w = (b - a) / n; S = D('plank')
        for i in range(n): y = .05 + .015 * (i % 2); g.quad((a + w * i + .008, y, z0), (a + w * (i + 1) - .008, y, z0), (a + w * (i + 1) - .008, y, z1), (a + w * i + .008, y, z1), Strip(S.mat, S.v0, S.v0 + (S.v1 - S.v0) * w / 2, w, S.ulen, False), ao=.97 - .06 * (i % 2))
        g.quad((a, .09, z0), (b, .09, z0), (b, .09, z1), (a, .09, z1), P('dkwood'), ao=.5); rim(g, a - .06, b + .06, z0, z1 + .06, .06, -.04, .09, wood, bottom=False); g.boxes([[a, .02, z0 + .7, b, .05, z0 + .78]], wood, 'yzZ'); g.bx(a - .1, -.2, -.02, b + .1, .03, .05, W('ashlar'), bev=.012, skip='zY')


def spread(w, it, margin, mingap):
    """把一排开间摆进宽 w，返回 [(a,b)]，太挤就等比缩窄。"""
    n = len(it); tot = sum(i[1] for i in it); room = w - 2 * margin; k = min(1., (room - mingap * (n - 1)) / max(tot, 1e-6)); gap = max(0, (room - tot * k - mingap * (n - 1)) / (n + 1)); x = -w / 2 + margin + gap; o = []
    for i in it: o.append((x, x + i[1] * k)); x += i[1] * k + mingap + gap
    return o


def upfloor(g, L_, w, z0, z1, st, spec, q, wood, Sw):
    """上层立面。spec: [(样式, 宽[, 选项])]。"""
    spec = [s if len(s) > 2 else (*s, {}) for s in spec]; ab = spread(w, spec, .30, .22); hs = []; todo = []
    for (k, _, o), (a, b) in zip(spec, ab):
        if k == 'none': continue
        if k in ('balc', 'balci'): hs.append((a + .25, b - .25, z0 + .06, z0 + 2.05)); todo.append((k, a, b, o))
        else: h = (z0 + o.get('z', 1.0), z0 + o.get('z1', 2.18)); hs.append((a, b, *h)); todo.append((k, a, b, o))
    wall(g, -w / 2, w / 2, z0, z1, Sw, hs, fit=(z0, max(z1, z0 + 2.4)), rows=q > 1, t=0)
    for (k, a, b, o), h in zip(todo, hs):
        if k in ('balc', 'balci'):
            latticed(g, h[0], h[1], h[2], h[3], wood, q=max(q - 1, 0), lit=float(g.rng.random()), leaf=.8, sill=False); balcony(g, a, b, z0 + .05, o.get('d', .85), 'iron' if k == 'balci' else 'wood', wood if k == 'balc' else D('beam_n'), q=q, lau=o.get('lau', True), pots=o.get('pots', 2)); continue
        sty = 'plain' if k == 'cage' else k; window(g, h[0], h[1], h[2], h[3], sty, wood, q=q, cell=o.get('cell'), lit=o.get('lit'))
        if k == 'cage': cage(g, h[0] - .1, h[1] + .1, h[2] - .1, h[3] + .12, .36, step=.17 if q > 1 else .27)
        elif o.get('box'): planter(g, h[0] - .02, h[1] + .02, -.36, -.12, h[2] - .24, o['box'], h=.2)


def swin(g, x, z, w, h, sty, S, r=None, sill=True, y=0.):
    """贴墙小窗：侧面和背面用。"""
    a, b = x - w / 2, x + w / 2; pane(g, a, b, z, z + h, y - .008, CELLS[int(g.rng.integers(len(CELLS)))], g.rng.random() if r is None else r); rim(g, a - .06, b + .06, z - .05, z + h + .06, .065, y - .055, y - .008, S, out=y, thick=False)
    B = [[x - .018, y - .04, z, x + .018, y - .008, z + h]] if sty == 'plain' else [[a + w * k / 4 - .014, y - .045, z, a + w * k / 4 + .014, y - .012, z + h] for k in (1, 2, 3)]; bars(g, B, S)
    if sill: g.boxes([[a - .1, y - .13, z - .10, b + .1, y, z - .05]], S, 'yxXZ' if z < 2.4 else 'yxXzZ')


def sidewall(g, L_, ln, H, st, q, Sw, alley=2, zmin=0., mural=None):
    """山墙或后墙：墙面、勒脚、小窗、管线。立面坐标系，宽 ln，中点为原点。alley: 2 行人看得到，1 只在远处看得到，0 被邻居挡住。"""
    r = g.rng; wood = D(st['wood']); f1 = st['f1']
    if Sw.wrap: wall(g, -ln / 2, ln / 2, zmin, H, Sw, rows=alley > 1)
    else:
        z = zmin
        for zz in [f1] + [f1 + 2.7 * (k + 1) for k in range(st['f'] - 1)] + [H]:
            zz = min(zz, H) if zz < H - .6 else H
            if zz > z + .05: wall(g, -ln / 2, ln / 2, z, zz, Sw, rows=alley > 1, fit=(z, z + max(2.7, zz - z)))
            z = zz
            if z >= H: break
    if not alley: return
    nw = max(1, int(ln / 3.2)); xs = [(-ln / 2 + ln * (k + .5) / nw + r.uniform(-.3, .3)) for k in range(nw)]
    if alley == 1:                                          # 远处：贴片窗加一圈窄框
        Q = []
        for fl in range(st['f']):
            zf = 0 if fl == 0 else f1 + 2.7 * (fl - 1)
            for x in xs:
                if r.random() < (.35 if fl else .7) or zf + 2.4 > H + .2: continue
                z = zf + 1.05; w = .95; pane(g, x - w / 2, x + w / 2, z, z + 1., -.02, CELLS[int(r.integers(len(CELLS)))], r.random()); g.boxes([[x - w / 2 - .06, -.05, z - .07, x + w / 2 + .06, 0, z], [x - w / 2 - .06, -.05, z + 1., x + w / 2 + .06, 0, z + 1.06]], wood, 'yzZ')
        if st['trim'] == 'post': g.boxes([[-ln / 2, -.04, f1 - .08, ln / 2, 0, f1 + .08]], wood, 'yZz')
        return
    g.boxes([[-ln / 2 + .004, -.07, zmin, ln / 2 - .004, 0, zmin + .42]], W(st['base']), 'yxXZ')
    if st['trim'] == 'post': g.boxes([[-ln / 2, -.045, f1 - .09, ln / 2, 0, f1 + .09]], wood, 'yzZ'); g.boxes([[s * (ln / 2 - .08) - .08, -.055, .42, s * (ln / 2 - .08) + .08, 0, H] for s in (-1, 1)] + ([[-.06, -.05, .42, .06, 0, H]] if ln > 6.5 else []), wood, 'yxX')
    else: g.boxes([[-ln / 2, -.05, f1 - .06, ln / 2, 0, f1 + .06]], W('ashlar'), 'yzZ')
    busy, acs, wins = [], [], []
    for fl in range(st['f']):
        zf = 0 if fl == 0 else f1 + 2.7 * (fl - 1)
        for x in xs:
            u = r.random(); x = x if abs(x) > .75 or ln <= 6.5 else (.75 if x > 0 else -.75)
            if fl == 0 and u < .34: busy.append(x); continue
            if zf + 2.4 > H + .2: continue
            w = float(r.choice([.7, .9, 1.1]))
            if mural and abs(x - mural[1]) < mural[3] / 2 + .8 and zf > 0: continue
            swin(g, x, zf + 1.05, w, 1.0, 'plain' if r.random() < .5 else 'lat', wood); wins.append((fl, x))
            if fl == 0 and r.random() < .35: cage(g, x - w / 2 - .06, x + w / 2 + .06, zf + 1.0, zf + 2.1, .26, 'iron', False) if q > 1 else None
            if fl > 0 and u > .55: X = x + (1.05 if x < 0 else -1.05); abs(X) < ln / 2 - .5 and (acs.append((fl, X)), ac_bracket(g, X, zf + .55, .8, q), L_ and L_.prop(g, 'ac_unit', (X, -.22, zf + .55)))
    X = ln / 2 - .30 if r.random() < .5 else -ln / 2 + .30; downpipe(g, X, zmin, H - .15, kick=False, q=q)
    if not wins and busy: x = busy.pop(); swin(g, x, 1.05, .9, 1.0, 'lat', wood); wins.append((0, x))      # 再小的墙也有一扇窗
    if L_ and zmin == 0: dressup(g, L_, ln, H, st, wins, acs, busy, X, mural)
    for x in busy[:2]:                                      # 没窗的位置：海报、电表、花盆、旧物
        v = r.random()
        if v < .34: poster(g, x, 1.05, ['po_lamp', 'po_3am', 'po_rent', 'po_fix', 'po_story', 'po_ai', 'po_noodle', 'po_soda'][int(r.integers(8))], .46, y=-.012); r.random() < .5 and poster(g, x + .52, 1.22, ['nt0', 'nt1', 'po_cat', 'po_chip'][int(r.integers(4))], .38, y=-.014)
        elif v < .58: meter(g, x, 1.35, 1 + int(r.random() < .5))
        elif v < .80: [pot(g, x + .42 * k, -.24, zmin, .15 + .05 * r.random(), q=1) for k in (-.5, .5)]
        else: crate(g, x, -.32, zmin, .5, .36, .28); crate(g, x + .05, -.32, zmin + .28, .46, .34, .26, rz=.2)
    if r.random() < .6: vent_hood(g, xs[0] + (.8 if xs[0] < 0 else -.8), 2.35)
    if r.random() < .5: gaspipe(g, -X * .82, zmin, 2.4, -X * .82 + (.4 if X > 0 else -.4))
    if r.random() < .55 and not mural: cables(g, -ln / 2 + .1, ln / 2 - .1, f1 + .22, 2, q=q)
    if mural:                                               # 大幅手绘广告，上面三盏射灯
        n, mx, mz, mw = mural; h = sign_board(g, mx, mz, mw, n, y=-.15, th=.09, S=D('beam_d'), r=.97)
        for k in (-1, 0, 1): X = mx + k * mw * .32; cone_lamp(g, X, -.62, mz + h / 2 + .24, .12, 'dkgreen'); g.tube([(X, -.62, mz + h / 2 + .44), (X, -.40, mz + h / 2 + .54), (X, -.02, mz + h / 2 + .46)], .014, 4, P('iron'))
        L_.lamp(g, (mx, -1.1, mz + .4), '#FFE2B0', 7., 'neon')


ADS = ['ad_wash', 'ad_soda', 'ad_fix', 'ad_ctx', 'ad_fit']


def dressup(g, L_, ln, H, st, wins, acs, busy, pipe, mural):
    """大侧墙不留白：楼层之间刷老墙体广告，窗外伸晾衣杆，墙脚爬藤。用自己的随机数，不影响这栋别处。"""
    c0 = L_.w(g, (0, 0, 0)); r = np.random.default_rng(int(abs(c0[0]) * 977 + abs(c0[1]) * 331) + 5); f1, hf = st['f1'], ln / 2; old, g.rng = g.rng, r
    lo, hi = -hf + (.52 if pipe < 0 else .26), hf - (.52 if pipe > 0 else .26); w = 2.45; up = [x for f, x in wins if f == 1]; ad = None
    if st['f'] > 1 and H > f1 + 1.3 and ln >= 5.0 and not mural and all(np.linalg.norm(c0 - a) > 13 for a, _ in L_.__dict__.setdefault('ads', [])):
        C = [c for c in ((-hf / 2, hf / 2) if ln > 6.5 else (0., -.4, .4)) if c - w / 2 > lo and c + w / 2 < hi and (ln <= 6.5 or abs(c) - w / 2 > .08) and all(f != 1 or abs(x - c) > w / 2 + .46 for f, x in acs)]
        if C: ad = C[int(r.integers(len(C)))]; k = max(ADS, key=lambda n: (min([np.linalg.norm(c0 - a) for a, m in L_.ads if m == n] + [999]), -ADS.index(n))); L_.ads.append((c0, k)); poster(g, ad, f1 + .125, k, w, y=-.010)      # 同一块广告离得越远越好
    if up and H > f1 + 2.5 and r.random() < .24:            # 窗外的晾衣杆
        x = up[int(r.integers(len(up)))]; a, b = max(x - 1.0, -hf + .15), min(x + 1.0, hf - .15); z = f1 + 2.36
        [g.tube([(q, 0, z - .30), (q, -.58, z + .02)], .013, 4, P('steel2')) for q in (a + .18, b - .18)]; [g.tube([(q, 0, z + .02), (q, -.58, z + .02)], .013, 4, P('steel2')) for q in (a + .18, b - .18)]; laundry(g, a, b, -.58, z, dens=.9)
    X = np.linspace(-hf + .95, hf - .95, 9) if ln > 3.4 else []; low = [x for f, x in wins if f == 0] + busy[:2] + [pipe]
    if len(X) and r.random() < .5:                          # 从墙脚爬上来的藤
        m = [min(abs(x - q) for q in low) for x in X]; k = int(np.argmax(m))
        if m[k] > 1.0: x = float(X[k]); vine(g, x, .30, 1.5, min(2.5, f1 - .4)); vine(g, x + r.choice([-.45, .45]), .30, 1.1, 1.5, -.088)
    g.rng = old


def vine(g, x, z, w, h, y=-.078):
    """墙脚往上爬的一片藤：下宽上窄。要让开勒脚 (-.07) 和煤气管 (-.063)。"""
    S = F('ivy'); u0, v0, u1, v1 = S.r; g.add([(x - w / 2, y, z), (x + w / 2, y, z), (x + w / 2, y, z + h), (x - w / 2, y, z + h)], [[0, 1, 2, 3]], [[(u0, v1), (u1, v1), (u1, v0), (u0, v0)]], S.mat, False, 1., (0, 0, .2, .2))


def flatroof(g, L_, w, d, H, st, q, Sw, stuff=('tank', 'line'), front=True, gap=None):
    """平屋顶：女儿墙、压顶、屋面、水箱、晾衣绳。"""
    t, h = .14, .58; g.quad((-w / 2 + t, t, H + .02), (w / 2 - t, t, H + .02), (w / 2 - t, d - t, H + .02), (-w / 2 + t, d - t, H + .02), P('stone1'), ao=.9)
    back = [((w / 2, d), (-w / 2, d))] if not gap else [((w / 2, d), (gap[1], d)), ((gap[0], d), (-w / 2, d))]      # gap：后墙女儿墙留的口子
    for a, b in [((-w / 2, 0), (w / 2, 0)), ((w / 2, 0), (w / 2, d)), *back, ((-w / 2, d), (-w / 2, 0))]:
        a, b = np.array(a), np.array(b); u = (b - a) / np.linalg.norm(b - a); n = np.array([u[1], -u[0]]); i, j = a - n * t + u * t, b - n * t - u * t
        g.quad((*a, H), (*b, H), (*b, H + h), (*a, H + h), Sw); g.quad((*j, H), (*i, H), (*i, H + h), (*j, H + h), Sw, ao=.9)
    c = [(-w / 2, 0), (w / 2, 0), (w / 2, d), (-w / 2, d)]; pf = [(.04, h - .02), (.04, h + .07), (-t - .04, h + .07), (-t - .04, h - .02)]
    if not gap: g.sweep(pf, [(x, y, H) for x, y in c], W('ashlar'), closed=True, prof_closed=True)
    else:
        g.sweep(pf, [(x, y, H) for x, y in [(gap[0], d), c[3], c[0], c[1], c[2], (gap[1], d)]], W('ashlar'), prof_closed=True, cap=True)
        for x, s in ((gap[0], 1), (gap[1], -1)): p = [(x, d - t, H), (x, d, H), (x, d, H + h), (x, d - t, H + h)]; g.quad(*(p if s > 0 else p[::-1]), Sw)
    r = g.rng
    if 'tank' in stuff: water_tank(g, w * .22, d * .72, H + .02, 'steel' if r.random() < .6 else 'blue')
    if 'line' in stuff: x0, x1, y = -w / 2 + .5, w * .02, d * .45; g.tube([(x0, y, H), (x0, y, H + 1.9)], .02, 5, P('steel2')); g.tube([(x1, y, H), (x1, y, H + 1.9)], .02, 5, P('steel2')); laundry(g, x0, x1, y, H + 1.85, dens=.9)
    if 'vent' in stuff: g.cyl(-w * .3, d * .75, H, .16, .7, 8, P('steel')); g.cyl(-w * .3, d * .75, H + .7, .24, .10, 8, P('steel2'))
    if 'ant' in stuff: antenna(g, w * .36, d * .3, H + .5)


def house(g, L_, id, w, d, st, free=(True, True, True), nb=(0, 0)):
    """在局部坐标里盖一栋：正面 y=0，向 +Y 进深 d。free=(左,右,后) 是否露在外面。nb 预留。"""
    q = st['q']; wood = D(st['wood']); Sw = surf(st['wall']); Sg = surf(st['gw'] or st['wall']); f1 = st['f1']; r = g.rng; f = st['f']; H = f1 + 2.7 * (f - 1) + st['H']; masonry = st['trim'] != 'post'
    # —— 首层
    bays = [b if len(b) > 2 else (*b, {}) for b in st['bays']]; ab = spread(w, bays, .22 if not masonry else .34, .16 if not masonry else .30); hs = [(a, b, HZ[k][0] if k not in ('door', 'lat', 'plank') else 0, o.get('z1', HZ[k][1])) for (k, _, o), (a, b) in zip(bays, ab)]
    wall(g, -w / 2, w / 2, 0, f1, Sg, hs, fit=(0, max(f1, 3.)), rows=q > 1, t=.14 if any(b[0] in ('shut', 'plank', 'open') for b in bays) else 0)
    for (k, _, o), (a, b) in zip(bays, ab): bay(g, L_, k, a, b, o, wood, q)
    ed = [-w / 2] + [v for (k, _, o), (a, b) in zip(bays, ab) if HZ[k][0] < .5 for v in (a - .08, b + .08)] + [w / 2]
    for a, b in zip(ed[::2], ed[1::2]):                     # 勒脚
        if b - a > .10: g.bx(a + .0085, -.075, 0, b - .0085, .0, .40, W(st['base']), bev=.02 if q > 1 else 0, skip='zY')
    if not masonry:
        px = [-w / 2 + .09, w / 2 - .09] + ([(ab[i][1] + ab[i + 1][0]) / 2 for i in range(len(ab) - 1)] if q > 0 else [])
        for i, x in enumerate(px): t = .09 if i < 2 else .06; g.boxes([[x - t, -.09, 0, x + t, 0, H if i < 2 else f1]], wood, 'yxX')
        g.bx(-w / 2 - .006, -.12, f1 - .13, w / 2 + .006, 0, f1 + .11, wood, bev=.012 if q > 1 else 0, skip='Y'); g.boxes([[-w / 2, -.075, H - .17, w / 2, 0, H]], wood, 'yz')
    else:
        T_ = W('ashlar') if st['wall'] in ('brick', 'gbrick') else P('offwhite'); g.bx(-w / 2 - .006, -.10, f1 - .08, w / 2 + .006, 0, f1 + .10, T_, bev=.02 if q > 1 else 0, skip='Y'); g.bx(-w / 2 - .006, -.12, H - .20, w / 2 + .006, 0, H, T_, bev=.02 if q > 1 else 0, skip='Y')
        if q > 1:                                           # 转角隅石
            n = int(H / .84)
            for s in (-1, 1): g.boxes([[s * w / 2 - s * .22, -.03, .40, s * w / 2, 0, H - .2]], T_, 'yxX'); g.boxes([[s * w / 2 - s * .34, -.055, .84 * k + .06, s * w / 2, -.03, .84 * k + .46] for k in range(1, n + 1) if not (f1 - .55 < .84 * k < f1 + .12) and .84 * k + .46 < H - .2], T_, 'yxXZ')
    # —— 上层
    for k in range(f - 1): upfloor(g, L_, w, f1 + 2.7 * k, f1 + 2.7 * (k + 1) if k < f - 2 else H, st, st['up'][min(k, len(st['up']) - 1)], q, wood, Sw)
    # —— 侧墙、后墙
    for on, (x, y, rz, ln) in zip(free, ((-w / 2, d / 2, -math.pi / 2, d), (w / 2, d / 2, math.pi / 2, d), (0, d, math.pi, w))):
        with g.at(x, y, 0, rz=rz): sidewall(g, L_, ln, H, st, q, Sw, alley=int(on), mural=st['mural'] if 'mural' in st and x < 0 else None)
    # —— 屋顶
    ro = st['roof']; osl, osr = (.30 if free[0] else .05), (.30 if free[1] else .05); sp = .34 if q > 1 else .40
    if ro == 'gable': zr = gable(g, -w / 2, w / 2, 0, d, H, st['pitch'], ov=.52, os_=(osl, osr), col=st['rc'], wallS=Sw, wood=wood, q=q, sp=sp)
    elif ro == 'gfront':
        with g.at(0, d / 2, 0, rz=math.pi / 2): zr = gable(g, -d / 2, d / 2, -w / 2, w / 2, H, st['pitch'], ov=.34 if free[0] and free[1] else .10, os_=(.55, .2), col=st['rc'], wallS=Sw, wood=wood, q=q, sp=sp)
    elif ro == 'shed': shed_roof(g, -w / 2 - osl, w / 2 + osr, -.5, d + .2, H + .12, H + .12 + d * .16, st.get('tin', 'tin_b'), step=.32 if q > 1 else .7); zr = H + d * .16; Hb = H + .12 + d * .16 * .95; [g.add([(x, 0, H), (x, d, H), (x, d, Hb)] if s > 0 else [(x, d, H), (x, 0, H), (x, d, Hb)], [[0, 1, 2]], [[(.2, Sw.v0), (.6, Sw.v0), (.6, Sw.v0 + (Sw.v1 - Sw.v0) * .4)]], Sw.mat) for x, s in ((-w / 2, -1), (w / 2, 1))]; g.quad((w / 2, d, H), (-w / 2, d, H), (-w / 2, d, Hb), (w / 2, d, Hb), Sw)
    else: flatroof(g, L_, w, d, H, st, q, Sw, st['rtop'] or ('tank', 'line'), gap=st.get('gap')); zr = H + .6
    if ro in ('gable', 'gfront'):
        if 'ant' in st['rtop']: antenna(g, w * .2, d * .5, zr, 1.5)
        if 'sky' in st['rtop'] and ro == 'gable': a = rad(st['pitch']); y = d * .24; m = g.at(w * .15, y, H + .1 + y * math.tan(a) + .05, rx=a); m.__enter__(); skylight(g, 0, 0, 0); m.__exit__(None, None, None)
        if 'chim' in st['rtop']: g.bx(-w * .28 - .22, d * .62, H + .5, -w * .28 + .22, d * .62 + .44, zr + .55, W('brick'), bev=.02, skip='z'); g.bx(-w * .28 - .28, d * .62 - .06, zr + .55, -w * .28 + .28, d * .62 + .5, zr + .66, W('ashlar'), bev=.02); g.cyl(-w * .28, d * .62 + .22, zr + .66, .10, .28, 7, P('terra'))
    # —— 檐口与披檐
    aw = st['awn']; zt = f1 + .24; front_y = 0
    if aw == 'pent': pent(g, -w / 2 + .02, w / 2 - .02, zt, .92, .36, st['rc'], wood, sp=sp, q=q); front_y = -.92
    elif aw and aw.startswith('tin'): tin_awning(g, -w / 2 + .06, w / 2 - .06, f1 - .16, 1.05, .26, aw, q); front_y = -1.05
    elif aw and aw.startswith('st_'):
        op = [v for (k, _, o), v in zip(bays, ab) if k in ('glass', 'open', 'lat', 'shut')]; a, b = (min(v[0] for v in op) - .12, max(v[1] for v in op) + .12) if op else (-w / 2 + .2, w / 2 - .2); cloth_awning(g, a, b, f1 - .16, 1.05, .40, aw, q=q); front_y = -1.05
    # —— 招牌
    if st['sign']:
        n = st['sign']; asp = aspect(n); sw = min(w * .62, .62 * asp); h = sw / asp
        if aw == 'pent' and st['sr'] == 'pent':             # 立在披檐上，微微前倾
            z = f1 + .06 + h / 2; sign_board(g, 0, z + .02, sw, n, y=-.66, th=.07, S=wood, tilt=.10, back=True); [g.tube([(x, -.60, z + h * .3), (x, -.02, z + h * .55)], .014, 4, P('iron')) for x in (-sw * .35, sw * .35)]
        elif aw and aw != 'pent': sign_board(g, 0, f1 + .24 + h / 2, sw, n, y=-.15, S=wood, th=.08)
        else: sign_board(g, 0, f1 - .02, sw, n, y=-.17, S=wood, th=.08)
    if st['blade']:
        for b in (st['blade'] if isinstance(st['blade'], list) else [st['blade']]): n, sx, z = b; blade(g, sx * (w / 2 - .22), z, n, .5 if aspect(n) < .5 else .56, y0=-.18 if z > f1 + .3 else -1.0)
    if st['noren']:
        n, i = st['noren']; a, b = ab[i]; hh = .82; ww = min(b - a, hh * aspect(n, 'print')); c = (a + b) / 2; noren(g, c - ww / 2, c + ww / 2, 2.42, ww / aspect(n, 'print'), n, 3, y=-.13)
    if st['lan']:
        n, k = st['lan'][:2]; yy = -.74 if front_y < -.8 else -.40; zz = f1 - .30 if front_y < -.8 else f1 - .1; xs = [0] if k == 1 else np.linspace(-w / 2 + .45, w / 2 - .45, k)
        for x in xs: lantern(g, x, yy, zz, .15, .36, n, 9 if q > 1 else 7)
        L_ and L_.lamp(g, (0, yy - .25, zz - .35), st['light'], 5.6, 'lantern')
    if q > 0 and ro in ('gable', 'shed'): gutter(g, -w / 2 - osl + .1, w / 2 + osr - .1, -.60, H - .24 + (.0 if ro == 'gable' else .22)); downpipe(g, w / 2 - .30, 0 if aw != 'pent' else f1 + .28, H - .28, y=-.17, kick=aw != 'pent') if masonry else None
    if q > 0 and r.random() < .5: cables(g, -w / 2 + .2, w / 2 - .2, f1 + (.30 if aw != 'pent' else .42), 2, q=q)
    if st['ext']: st['ext'](g, L_, w, d, ab, H, zr)
    return H, zr
