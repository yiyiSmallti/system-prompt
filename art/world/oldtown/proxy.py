"""预览里顶替公共道具的同尺寸简模（只用于出图，不进 FBX）。"""
from stalls import *
from layout import SIZE


def blob(g, x, y, z, rx, rz, S, n=8, k=0):
    r = np.random.default_rng(int(abs(x * 13 + y * 7 + z * 3) * 10) + k); V, F_ = [], []; m = 5
    for i in range(m + 1):
        a = math.pi * i / m
        for j in range(n): t = TAU * (j + .5 * (i % 2)) / n; q = 1 + r.uniform(-.10, .10); V.append((x + rx * math.sin(a) * math.cos(t) * q, y + rx * math.sin(a) * math.sin(t) * q, z - rz * math.cos(a) * q))
    for i in range(m):
        for j in range(n): a, b, c, d = i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j; F_.append([a, b, c, d])
    V = np.array(V); ao = np.clip(.72 + .30 * (V[:, 2] - (z - rz)) / (2 * rz), .7, 1); g.add(V, F_, np.full((len(V), 2), 0.) + [S.u, S.v0], S.mat, smooth=True, ao=ao)


def tree(g, id, h, w):
    r = np.random.default_rng(zlib.crc32(id.encode())); c, c2 = dict(sakura=('sakura', 'pink'), tree=('leaf', 'green'), ginkgo=('lemon', 'matcha'), pine=('dkgreen', 'green'), bamboo=('matcha', 'leaf')).get(id.split('_')[0], ('leaf', 'green'))
    if id == 'bamboo':
        for k in range(7): a = k * 2.4; x, y = .45 * math.cos(a), .45 * math.sin(a); g.tube([(x, y, 0), (x * 1.3, y * 1.3, h * .85)], .03, 5, P('matcha')); blob(g, x * 1.4, y * 1.4, h * (.62 + .05 * (k % 4)), .42, .75, P(c if k % 2 else c2), 6, k)
        return
    g.lathe([(w * .055, 0), (w * .035, h * .2), (w * .028, h * .45)], 7, P('wood3'), True)
    if id == 'pine': [g.lathe([(w * (.42 - .1 * k), h * (.28 + .2 * k)), (.02, h * (.56 + .2 * k))], 9, P(c if k % 2 else c2), True, capb=True) for k in range(3)]; return
    [g.tube([(0, 0, h * .3), (w * .2 * math.cos(a), w * .2 * math.sin(a), h * .55)], [w * .022, w * .012], 5, P('wood3')) for a in (.4, 2.5, 4.5)]
    blob(g, 0, 0, h * .74, w * .33, h * .25, P(c), 9)
    for k in range(6): a = k * TAU / 6 + r.uniform(-.2, .2); blob(g, w * .27 * math.cos(a), w * .27 * math.sin(a), h * (.60 + .07 * (k % 3)), w * .23, h * .165, P(c if k % 3 else c2), 8, k)


def one(g, id):
    w, d, h = SIZE[id]; x, y = w / 2, d / 2
    if id in ('sakura_a', 'sakura_b', 'sakura_c', 'sakura_young', 'tree_green_a', 'tree_green_b', 'pine', 'ginkgo', 'bamboo'): return tree(g, id, h, w)
    if id == 'lantern_red': g.lathe([(.05, -.03), (.13, -.06), (.175, -.17), (.175, -.29), (.13, -.40), (.07, -.42)][::-1], 10, L('lred'), True, rnd=.95); [g.lathe([(.075, z), (.075, z + .04)], 8, P('black'), True, capb=True, capt=True) for z in (-.05, -.45)]; g.tube([(0, 0, 0), (0, 0, -.03)], .01, 3, P('black')); g.lathe([(.02, -.50), (.012, -.44)], 5, P('gold'), True)
    elif id == 'string_lights': f = lambda t: (4 * t, 0, -.28 * 4 * t * (1 - t)); g.tube([f(t) for t in np.linspace(0, 1, 9)], .010, 3, P('black')); [g.lathe([(.001, -.13), (.045, -.08), (.02, -.02)], 6, L(('bulb', 'warm')[k % 2]), True, *f((k + .5) / 9), rnd=.95) for k in range(9)]
    elif id == 'ac_unit': g.bx(-x, -y, .04, x, y, h, P('offwhite'), bev=.03); m = g.at(-.12, -y - .004, h * .53, rx=math.pi / 2); m.__enter__(); g.disc(0, 0, 0, .21, 12, P('steel2')); g.disc(0, 0, .004, .07, 8, P('offwhite')); m.__exit__(None, None, None); g.boxes([[a, -y, 0, a + .08, y, .05] for a in (-.3, .22)], P('steel2'), 'xXyY'); g.boxes([[.18, -y - .006, .1 + .06 * k, .36, -y, .13 + .06 * k] for k in range(7)], P('steel'), 'y')
    elif id in ('bike_a', 'bike_b'):
        c = P('sky' if id[-1] == 'a' else 'coral')
        for yy in (-.55, .55):
            with g.at(0, yy, .33, ry=math.pi / 2): g.lathe([(.29, -.018), (.33, 0), (.29, .018)], 12, P('black'), True); g.boxes([[-.30, -.006, -.006, .30, .006, .006], [-.006, -.30, -.006, .006, .30, .006]], P('steel'), 'xXyYzZ')
        for a, b, r_ in (((0, .55, .33), (0, .22, .85), .018), ((0, .22, .85), (0, -.38, .80), .02), ((0, .10, .32), (0, .24, .92), .018), ((0, .10, .32), (0, -.38, .76), .02), ((0, .55, .33), (0, .10, .32), .014), ((0, -.55, .33), (0, -.38, 1.0), .018)): g.tube([a, b], r_, 5, c)
        g.tube([(-.26, -.30, 1.02), (0, -.40, 1.0), (.26, -.30, 1.02)], .015, 5, P('steel')); g.bx(-.07, .14, .92, .07, .42, .98, P('wood3'), bev=.02); g.boxes([[-.17, -.80, .72, .17, -.48, .96]], P('straw'), 'xXyYz')
    elif id == 'pots': pot(g, -.26, .03, 0, .17, 'bush2'); pot(g, .10, -.08, 0, .14, 'flowers'); pot(g, .34, .08, 0, .12, 'azalea')
    elif id == 'planter': planter(g, -x, x, -y, y, 0, 'azalea', D('beam_w'), .34)
    elif id == 'bench_wood': g.boxes([[-x, -y + .09 * k, .41, x, -y + .09 * k + .075, .45] for k in range(5)] + [[-x, y - .10, .52 + .13 * k, x, y - .06, .62 + .13 * k] for k in range(2)], D('beam_l'), 'xXyYzZ'); g.boxes([[a, -y + .03, 0, a + .07, y - .05, .41] for a in (-x + .15, x - .22)] + [[a, y - .06, .3, a + .07, y - .02, .8] for a in (-x + .15, x - .22)], P('iron'), 'xXyY')
    elif id in ('vending_a', 'vending_b'):
        c = P('red' if id[-1] == 'a' else 'sky'); g.bx(-x, -y, .05, x, y, h, c, bev=.04); g.boxes([[-x + .08, -y - .012, .78, x - .28, -y, h - .1]], P('offwhite'), 'yxXzZ'); g.quad((-x + .11, -y - .015, .81), (x - .31, -y - .015, .81), (x - .31, -y - .015, h - .13), (-x + .11, -y - .015, h - .13), L('white'), rnd=.95); cs = ['red', 'blue', 'green', 'orange', 'yellow', 'purple']
        g.boxes([[-x + .16 + .12 * i, -y - .03, .86 + .29 * j, -x + .24 + .12 * i, -y - .012, 1.05 + .29 * j] for i in range(5) for j in range(3)], P(cs[(ord(id[-1]) * 2) % 6]), 'yxXZ'); g.boxes([[x - .22, -y - .014, 1.0, x - .08, -y, 1.4]], P('steel'), 'yxXzZ'); g.boxes([[-x + .2, -y - .012, .25, x - .4, -y, .5]], P('dark'), 'yxXzZ')
    elif id == 'bins': [g.bx(a, -y, 0, a + .56, y, h - .06, P(c), bev=.03) or g.bx(a - .01, -y - .01, h - .06, a + .57, y + .01, h, P('dark'), bev=.02) or g.boxes([[a + .13, -y - .01, h - .3, a + .43, -y, h - .2]], P('black'), 'yxXzZ') for a, c in ((-x, 'steel2'), (x - .56, 'teal'))]
    elif id == 'mailbox': g.bx(-.06, -.06, 0, .06, .06, .7, P('red2')); g.bx(-x, -y, .62, x, y, h, P('red'), bev=.05); g.boxes([[-.16, -y - .01, 1.08, .16, -y, 1.13]], P('black'), 'y'); g.quad((-.12, -y - .006, .8), (.12, -y - .006, .8), (.12, -y - .006, .96), (-.12, -y - .006, .96), P('offwhite'))
    elif id == 'phone_booth': g.bx(-x, -y, 0, x, y, .1, P('red2')); g.boxes([[a, b, .1, a + .07, b + .07, h - .25] for a in (-x, x - .07) for b in (-y, y - .07)], P('red'), 'xXyY'); g.bx(-x, -y, h - .3, x, y, h, P('red'), bev=.05); g.boxes([[-.2, y - .2, .95, .2, y - .06, 1.5]], P('dark'), 'xXyzZ'); g.quad((-.4, -y - .006, h - .24), (.4, -y - .006, h - .24), (.4, -y - .006, h - .08), (-.4, -y - .006, h - .08), L('white'), rnd=.95); g.boxes([[-x + .02, y - .03, .1, x - .02, y - .02, h - .3]], P('ice'), 'yY')
    elif id == 'lamp_retro': g.lathe([(.18, 0), (.14, .12), (.06, .3)], 8, P('dark'), True); g.cyl(0, 0, .25, .045, 2.95, 7, P('dark')); g.lathe([(.05, 3.2), (.16, 3.25), (.20, 3.62)], 6, L('warm'), False, rnd=.95); g.lathe([(.24, 3.62), (.10, 3.74), (.02, 3.8)], 6, P('dark'))
    elif id == 'utility_pole': g.cyl(0, 0, 0, .15, h, 8, P('stone2'), r2=.10); g.boxes([[-.75, -.05, 8.25, .75, .05, 8.35], [-.55, -.05, 7.6, .55, .05, 7.7]], P('steel2'), 'xXyYzZ'); g.lathe([(.22, 6.6), (.22, 7.3)], 9, P('steel'), True, .32, 0, 0, capb=True, capt=True); g.boxes([[.10, -.05, 6.8, .2, .05, 7.1]], P('steel2'), 'yYzZ'); [g.lathe([(.04, 8.35), (.05, 8.42), (.03, 8.48)], 6, P('offwhite'), True, a, 0, 0) for a in (-.65, -.3, .3, .65)]
    elif id == 'crates': [g.boxes([[-x + .02, -y, .30 * k, x - .02, y, .30 * k + .27]], P(c), 'xXyYZ') for k, c in enumerate(('blue', 'yellow', 'blue'))]
    elif id == 'boxes': g.boxes([[-x, -y, 0, .05, .3, .45], [.1, -.35, 0, x, .3, .38]], P('card'), 'xXyYZ'); g.boxes([[-.42, -.3, .45, .12, .2, .8]], P('tan'), 'xXyYZ')
    elif id == 'flag': g.lathe([(.15, 0), (.12, .10)], 8, P('dark'), True, capt=True); g.tube([(0, 0, 0), (0, 0, 2.4)], .014, 5, P('offwhite')); g.tube([(0, 0, 2.36), (.46, 0, 2.36)], .010, 4, P('offwhite')); [g.quad(*q, P('coral')) for q in ([(.02, -.004, .75), (.45, -.004, .75), (.45, -.004, 2.34), (.02, -.004, 2.34)], [(.45, .004, .75), (.02, .004, .75), (.02, .004, 2.34), (.45, .004, 2.34)])]; g.quad((.12, -.008, 1.0), (.35, -.008, 1.0), (.35, -.008, 2.1), (.12, -.008, 2.1), P('offwhite'))
    elif id == 'cone': g.boxes([[-.17, -.17, 0, .17, .17, .04]], P('orange'), 'xXyYZ'); g.lathe([(.13, .04), (.02, .7)], 9, P('orange'), True); g.lathe([(.092, .30), (.066, .44)], 9, P('white'), True)
    elif id == 'cafe_set': g.cyl(0, 0, .70, .36, .04, 12, P('offwhite')); g.cyl(0, 0, 0, .03, .7, 6, P('dark')); [stool(g, .62 * math.cos(a), .62 * math.sin(a), 0, .45, .17, 'mint') for a in (.5, 2.6, 4.7)]
    elif id == 'parasol_set': g.cyl(0, 0, .70, .40, .04, 12, P('offwhite')); g.cyl(0, 0, 0, .03, 2.35, 6, P('steel2')); [g.lathe([(1.1, 1.95), (.5, 2.25), (.02, 2.4)], 10, P('sakura'), False)]; g.lathe([(.02, 2.38), (.5, 2.23), (1.1, 1.93)], 10, P('coral'), False, ao=.8); [stool(g, .75 * math.cos(a), .75 * math.sin(a), 0, .45, .17, 'sky') for a in (.5, 2.1, 3.7, 5.2)]
    elif id in ('gacha', 'claw_machine'): g.bx(-x, -y, 0, x, y, h * .45, P('pink' if id == 'claw_machine' else 'red'), bev=.03); g.boxes([[a, b, h * .45, a + .05, b + .05, h * .88] for a in (-x, x - .05) for b in (-y, y - .05)], P('offwhite'), 'xXyY'); g.quad((-x + .05, y - .03, h * .45), (x - .05, y - .03, h * .45), (x - .05, y - .03, h * .88), (-x + .05, y - .03, h * .88), L('pink'), rnd=.95); g.bx(-x, -y, h * .88, x, y, h, P('coral'), bev=.03); balls(g, -x + .1, x - .1, -y + .1, y - .1, h * .5, 'yellow', .06, .03, 14)
    elif id == 'notice_board': g.boxes([[s * .82 - .04, -.04, 0, s * .82 + .04, .04, 1.9] for s in (-1, 1)], D('beam_w'), 'xXyY'); g.bx(-x, -.05, .8, x, .05, 1.8, D('beam_w'), bev=.01); g.quad((-x + .07, -.055, .87), (x - .07, -.055, .87), (x - .07, -.055, 1.73), (-x + .07, -.055, 1.73), P('dkgreen')); g.boxes([[-x - .05, -.2, 1.85, x + .05, .2, 1.95]], D('beam_d'), 'xXyYzZ'); [g.quad((a, -.06, 1.0), (a + .3, -.06, 1.0), (a + .3, -.06, 1.42), (a, -.06, 1.42), P(c)) for a, c in ((-.75, 'paper'), (-.35, 'white'), (.05, 'lemon'), (.42, 'sakura'))]
    elif id == 'road_mirror': g.cyl(0, 0, 0, .04, h - .3, 6, P('orange')); m = g.at(0, -.05, h - .35, rx=math.pi / 2); m.__enter__(); g.lathe([(.34, -.02), (.36, .02), (.30, .05)], 14, P('orange'), True); g.disc(0, 0, .045, .30, 14, P('ice')); m.__exit__(None, None, None)
    elif id == 'bike_rack': [g.tube([(a, -.3, 0), (a, -.3, .75), (a, .3, .75), (a, .3, 0)], .025, 5, P('steel2')) for a in np.linspace(-1.1, 1.1, 5)]
    elif id == 'a_board': [g.quad((-.28, s * .26, 0), (.28, s * .26, 0), (.28, s * .03, .88), (-.28, s * .03, .88), P('dkgreen')) if s < 0 else g.quad((.28, .26, 0), (-.28, .26, 0), (-.28, .03, .88), (.28, .03, .88), P('dkgreen')) for s in (-1, 1)]; g.quad((-.22, -.225, .18), (.22, -.225, .18), (.22, -.08, .72), (-.22, -.08, .72), P('lemon'))
    elif id == 'bush_round': blob(g, 0, 0, .36, .44, .40, P('green'), 9); [blob(g, .26 * math.cos(t), .26 * math.sin(t), .30 + .05 * k, .24, .22, P('leaf'), 7, k) for k, t in enumerate((.4, 2.6, 4.6))]
    elif id == 'hedge': g.bx(-x, -y, 0, x, y, h - .06, P('green'), bev=.09); [blob(g, -x + .22 + .39 * k, (.10, -.12)[k % 2], h - .14, .25, .17, P('leaf' if k % 2 else 'green'), 7, k) for k in range(5)]
    elif id in ('flowers_a', 'flowers_b'): [cards(g, .30 * math.cos(t) * (k > 0), .30 * math.sin(t) * (k > 0), 0, .46, .34, 'flowers' if id == 'flowers_a' else 'azalea', 2) for k, t in enumerate((0, .3, 1.6, 2.8, 4.1, 5.3))]
    elif id == 'grass': [cards(g, .15 * math.cos(t), .15 * math.sin(t), 0, .38, .30, 'grass', 2) for t in (.4, 2.5, 4.6)]
    else: g.bx(-x, -y, 0, x, y, h, P('smoke'), bev=.03)


def build(L_, seed=8):
    """把 props 摆出来，返回 (几何, 夜灯列表)。同一种道具只建一次再复制。"""
    import mat; from geo import Geo
    g = Geo(mat.NAMES, seed); lamps = []; by = {}
    for p in L_.props: by.setdefault(p['id'], []).append(p)
    for id, ps in by.items():
        with g.record() as sub: one(sub, id) if sub is not None else one(g, id)
        M = []
        for p in ps: a = -math.radians(p['yaw']) + math.pi; s = p['scale']; M.append(np.array([[math.cos(a) * s, -math.sin(a) * s, 0, p['p'][0]], [math.sin(a) * s, math.cos(a) * s, 0, p['p'][1]], [0, 0, s, p['p'][2]], [0, 0, 0, 1.]]))
        g.stamp(sub, np.array(M))
        for p in ps:
            q = p['p']; id == 'lantern_red' and lamps.append((q - [0, 0, .75], '#FF9A5C', 3.4, .55)); id == 'lamp_retro' and lamps.append((q + [0, 0, 2.95], '#FFD9A0', 8.5, 1.)); a = math.radians(p['yaw']); f = np.array([math.sin(a), math.cos(a), 0])
            if id[:7] == 'vending' or id in ('claw_machine', 'gacha'): lamps.append((q + f * .8 + [0, 0, 1.3], '#E4F0FF', 2.8, 1.))
            if id == 'string_lights': u = np.array([-f[1], f[0], 0]); lamps.append((q + u * 2 * p['scale'] - [0, 0, .6], '#FFE6B4', 4.2, .8))
    k = mat.UV['ground']['slab']; walk_, road = P('stone1'), P('grey3')                     # 街区外的路归别人做，这里只垫一条示意
    for q, S in (([(73.0, -88, .12), (76, -88, .12), (76, 88, .12), (73.0, 88, .12)], walk_), ([(76, -88, 0), (84, -88, 0), (84, 88, 0), (76, 88, 0)], road), ([(84, -88, .12), (87, -88, .12), (87, 88, .12), (84, 88, .12)], walk_), ([(-73, 73.0, .12), (73.0, 73.0, .12), (73.0, 76, .12), (-73, 76, .12)], walk_), ([(-73, 76, 0), (76, 76, 0), (76, 84, 0), (-73, 84, 0)], road), ([(-73, 84, .12), (76, 84, .12), (76, 87, .12), (-73, 87, .12)], walk_)): g.quad(*q, S)
    [g.quad((76.3, y, .012), (83.7, y, .012), (83.7, y + .45, .012), (76.3, y + .45, .012), P('offwhite')) for y in np.arange(-3.4, 3.2, .9)]; [g.quad((x, 76.3, .012), (x + .45, 76.3, .012), (x + .45, 83.7, .012), (x, 83.7, .012), P('offwhite')) for x in np.arange(-3.4, 3.2, .9)]      # 两个口子外的斑马线
    return g, lamps
