"""夜市摊位：每个摊位一个函数，搭法、招牌、锅具、吃食都不同。局部坐标：柜台正面 y=0 朝 -Y，摊主站在 +Y 一侧。"""
from marks import *
from shops import whale3d

TEXN = lambda n: I(n)


def valance(g, x0, x1, y, z, tex, h=.24, n=8):
    """垂边：n 个圆角小片，双面。"""
    S = I(tex); r = S.r; v, f, uv = [], [], []; k = (x1 - x0) / n
    for i in range(n):
        a, b = x0 + k * i, x0 + k * (i + 1); m = len(v); pts = [(a, z), (a, z - h * .68), ((a + b) / 2, z - h), (b, z - h * .68), (b, z)]; u = r[0] + (r[2] - r[0]) * (i % 8 + .5) / 8; vv = (r[1] + r[3]) / 2; v += [(p[0], y, p[1]) for p in pts]; f += [[m, m + j, m + j + 1] for j in (1, 2, 3)]
    uv = [[(r[0] + (r[2] - r[0]) * ((t[0] // 5) % 8 + .5) / 8, vv)] * 3 for t in f]; w = np.array([max(0., (z - p[2]) / h) * .5 for p in v]); g.add(v, f, uv, S.mat, False, .96, w); g.add([(p[0], p[1] + .012, p[2]) for p in v], [t[::-1] for t in f], uv, S.mat, False, .8, w)


def canopy(g, x0, x1, y0, y1, z0, z1, tex, val=.24, sag=.06, side=True):
    """布棚：前沿 (y0,z0) 到后沿 (y1,z1)，前沿带垂边。"""
    S = I(tex); n = max(1, int(round((x1 - x0) / 1.9)))
    for i in range(n):
        a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n; g.sheet(lambda u, v: (a + (b - a) * u, y0 + (y1 - y0) * v, z0 + (z1 - z0) * v - sag * math.sin(math.pi * v)), 1, 3, S, lambda u, v: .1 * math.sin(math.pi * v), W=1, H=1, two=.02)
        if val: valance(g, a, b, y0 - .004, z0, tex, val)


_board = sign_board
def sign_board(*a, **k): return _board(*a, **{'back': True, **k})      # 摊位招牌都是立着的，带背面

def post(g, x, y, z0, z1, S=None, r=.035): g.boxes([[x - r, y - r, z0, x + r, y + r, z1]], S or D('beam_w'), 'xXyY')


def frame4(g, x0, x1, y0, y1, h0, h1, S=None, r=.035, mid=False):
    S = S or D('beam_w')
    for x in (x0, x1): post(g, x, y0, 0, h0, S, r); post(g, x, y1, 0, h1, S, r)
    g.boxes([[x0, y0 - r, h0 - .06, x1, y0 + r, h0], [x0, y1 - r, h1 - .06, x1, y1 + r, h1]], S, 'yYzZ'); [g.quad((x - r, y0, h0 - .05), (x + r, y0, h0 - .05), (x + r, y1, h1 - .05), (x - r, y1, h1 - .05), S) for x in (x0, x1)]


def bulbline(g, a, b, n=6, sag=.14, cols=('bulb',), r=.05):
    """沿檐口一串灯泡，便宜版。"""
    a, b = np.array(a, float), np.array(b, float); f = lambda t: a + (b - a) * t - np.array([0, 0, sag * 4 * t * (1 - t)]); g.tube([f(t) for t in np.linspace(0, 1, 5)], .008, 3, P('black'))
    for k in range(n): p = f((k + .5) / n); g.lathe([(.001, -r * 2.1), (r, -r * 1.1), (r * .42, -.004)], 5, L(cols[k % len(cols)]), True, *p, rnd=.95)


def topsign(g, x, z, w, name, y, S, post=None, r=.96, tilt=0., px=.38):
    """招牌底边落在 z；post 给出两根撑杆的脚高。"""
    h = w / aspect(name); sign_board(g, x, z + .03 + h / 2, w, name, y=y, S=S, r=r, tilt=tilt)
    if post is not None: g.boxes([[x + s * w * px - .02, y + .075, post, x + s * w * px + .02, y + .115, z + h * .8] for s in (-1, 1)], P('steel2'), 'xXyY')
    return h


def dome(g, x, y, z, r, S, n=5, k=.8): g.lathe([(r, 0), (r * .72, r * .62 * k), (.001, r * k)], n, S, True, x, y, z)


def wheel(g, x, y, r=.30, w=.06, col='black', hub='steel', n=12, axis='x', sp=0):
    with g.at(x, y, r, ry=math.pi / 2 if axis == 'x' else 0, rx=math.pi / 2 if axis == 'y' else 0):
        g.lathe([(r * .80, -w / 2), (r, -w / 2 + .01), (r, w / 2 - .01), (r * .80, w / 2)], n, P(col), True)
        if sp:                                              # 辐条轮：轮圈、花鼓、辐条
            g.lathe([(r * .81, w * .40), (r * .71, w * .40), (r * .71, -w * .40), (r * .81, -w * .40)], n, P(hub), False); g.cyl(0, 0, -w * .75, r * .17, w * 1.5, 8, P('steel'), cap='tb')
            for k in range(sp // 2):
                with g.at(rz=math.pi * k / (sp // 2) + .2): g.boxes([[-r * .74, -r * .04, -w * .2, r * .74, r * .04, w * .2]], P(hub), 'yYzZ')
        else: g.disc(0, 0, w * .3, r * .82, n, P(hub)); g.disc(0, 0, -w * .3, r * .82, n, P(hub), up=False)


def stack(g, x, y, z, r=.045, h=.22, col='white'): g.lathe([(r * .8, 0), (r, h), (r * .8, h)], 7, P(col), True, x, y, z); g.lathe([(r * 1.01, h * .3), (r * 1.01, h * .55)], 7, P('red2'), True, x, y, z)


def menu(g, x, z, name, w=.74, y=-.03, tilt=0.): return board(g, x, y, z, w, name, P('steel2') if name in ('m_chip',) else D('beam_w'), tilt=tilt)


def front(g, L_, id, name, x=0., keep=(0., 1.0), d=1.05, who='staff', cust=None):
    L_.spot(g, id, 'stall', name, (x, -d, 0), math.pi); L_.stand(g, (keep[0], keep[1], 0), 0, 'work', who)
    for cx, cy, rz, pose, w in cust or (): L_.stand(g, (cx, cy, 0), rz, pose, w)


# ---------------------------------------------------------------- 1 烤串
def st_skewer(g, L_):
    """红白条布棚，前面一条长炭火槽，肉串一排排架着。"""
    w, d = 3.4, 2.1; frame4(g, -1.62, 1.62, .55, 2.05, 2.55, 2.85, P('steel2'), .028); canopy(g, -1.75, 1.75, -.25, 2.2, 2.42, 2.92, 'st_red')
    g.boxes([[-1.35, 0, .62, 1.0, .46, .90]], P('steel'), 'xXyYz'); g.boxes([[x - .02, y - .02, 0, x + .02, y + .02, .62] for x in (-1.3, .95) for y in (.05, .41)], P('steel2'), 'xXyY'); g.quad((-1.31, .04, .84), (.96, .04, .84), (.96, .42, .84), (-1.31, .42, .84), L('ember'), rnd=.95); g.boxes([[-1.38, -.03, .88, 1.03, .03, .92], [-1.38, .43, .88, 1.03, .49, .92]], P('steel'), 'yYzZ')
    with g.record() as s:                                   # 一串
        s.tube([(0, -.24, .955), (0, .40, .945)], .006, 3, P('straw')); cs = ['meat', 'char', 'meat2', 'meat']; [s.boxes([[-.026, .02 + .085 * k, .930, .026, .02 + .085 * k + .072, .978]], P(cs[k]), 'xXZ') for k in range(4)]
    with g.record() as t:
        t.tube([(0, -.24, .955), (0, .40, .945)], .006, 3, P('straw')); cs = ['scallion', 'chicken', 'scallion', 'chicken']; [t.boxes([[-.026, .02 + .085 * k, .930, .026, .02 + .085 * k + .072, .978]], P(cs[k]), 'xXZ') for k in range(4)]
    X = np.linspace(-1.22, .86, 19); g.stamp(s, [T(x, 0, 0) @ Rz(g.rng.uniform(-.05, .05)) for i, x in enumerate(X) if i % 3]); g.stamp(t, [T(x, 0, 0) for i, x in enumerate(X) if i % 3 == 0])
    counter(g, 1.12, 1.66, 0, .62, .90, S=D('dark')); [g.boxes([[1.18, .06 + .17 * k, .905, 1.60, .20 + .17 * k, .93]], P('white'), 'xXyZ') for k in range(3)]; [g.boxes([[1.2 + .05 * j, .07 + .17 * k, .93, 1.235 + .05 * j, .19 + .17 * k, .955] for j in range(8)], P(['meat', 'shrimp', 'scallion'][k]), 'xXyZ') for k in range(3)]
    jar(g, -1.52, .32, .0, .20, 'clay', None); g.cyl(-1.12, .62, .90, .07, .13, 8, P('white')); g.tube([(-1.12, .62, 1.0), (-1.05, .66, 1.20)], .009, 3, P('wood2'))
    table(g, -.2, 1.62, 0, 2.2, .5, .80, S=P('steel2'), top=P('steel')); [crate(g, x, 1.60, .80, .5, .36, .16, col=c, fill=f) for x, c, f in ((-.9, 'yellow', (['meat', 'meat2'], .08)), (-.3, 'red2', (['green', 'scallion'], .075)), (.3, 'yellow', (['chicken', 'tan'], .08)))]; crate(g, 1.35, 1.55, 0, .52, .38, .30, col='red', label='lb0'); crate(g, 1.35, 1.55, .31, .52, .38, .30, col='yellow', label='lb1')
    g.tube([(-1.75, -.24, 2.40), (1.75, -.24, 2.40)], .018, 4, P('steel2')); [g.tube([(x, -.24, 2.40), (x, .55, 2.52)], .014, 3, P('steel2')) for x in (-1.62, 1.62)]; topsign(g, 0, 2.52, 2.7, 's_skewer', -.31, P('crimson'), 2.40); flag(g, -1.98, .10, 0, 'fl_skewer', rz=.2); menu(g, .55, .28, 'm_skewer', .62, y=-.02); bulbline(g, (-1.7, -.2, 2.30), (1.7, -.2, 2.30), 6, .10)
    [stool(g, x, -.62, 0, .42, col='red') for x in (-.95, -.30)]; L_.stand(g, (-.95, -.62, .42), math.pi, 'sit', 'adult'); g.cbox(-1.4, 0, 0, 1.7, 2.1, 2.2); front(g, L_, 'stall_skewer', '火候炭烤串', .5, (-.2, 1.0)); L_.lamp(g, (0, .1, 2.1), '#FFB46A', 6, 'lantern')


# ---------------------------------------------------------------- 2 章鱼烧
def octopus(g, x, y, z, s=1.):
    with g.at(x, y, z, s=s):
        S = P('coral'); g.lathe([(.30, .10), (.42, .24), (.47, .46), (.40, .72), (.24, .88), (.001, .93)], 12, S, True)
        for k in range(8): a = TAU * k / 8 + .2; c, q = math.cos(a), math.sin(a); g.tube([(c * .26, q * .26, .20), (c * .50, q * .50, .07), (c * .74, q * .74, .06), (c * .90 - q * .07, q * .90 + c * .07, .17), (c * .84 - q * .15, q * .84 + c * .15, .24)], [.10, .085, .065, .045, .02], 5, S)
        g.lathe([(.478, .58), (.425, .70)], 12, P('white'), True); g.add([(.02, -.46, .62), (.24, -.50, .55), (.20, -.50, .74)], [[0, 1, 2]], [[(P('white').u, P('white').v0)] * 3], 'M_OT_Paint')
        for sx in (-1, 1): ball(g, sx * .15, -.415, .34, .055, P('white'), 6); ball(g, sx * .15, -.462, .37, .028, P('black'), 5)
        with g.at(0, -.43, .30, rx=math.pi / 2): g.lathe([(.055, 0), (.075, .05), (.05, .10)], 8, P('crimson'), True); g.disc(0, 0, .085, .052, 8, P('black'))


def st_tako(g, L_):
    """木箱式摊车，屋顶趴着一只大章鱼，三面短帘。"""
    S = D('warm'); wd = D('beam_r'); g.boxes([[-1.5, 0, .10, 1.5, 1.9, .92]], S, 'xXyY'); g.quad((-1.42, -.012, .20), (1.42, -.012, .20), (1.42, -.012, .84), (-1.42, -.012, .84), I('cl_wave')); g.bx(-1.58, -.22, .92, 1.58, .62, .98, D('beam_l'), bev=.012)
    for x in (-1.45, 1.45): post(g, x, .06, .98, 2.42, wd, .045); post(g, x, 1.84, .92, 2.42, wd, .045)
    g.boxes([[-1.62, -.32, 2.42, 1.62, 2.0, 2.52]], wd, 'xXyYzZ'); h = topsign(g, 0, 2.50, 2.5, 's_tako', -.36, wd); g.boxes([[-.62, -.26, 2.52, .62, .62, 2.54 + h]], wd, 'xXYZ'); octopus(g, 0, .10, 2.50 + h, 1.0)
    for x in (-.72, .02):                                   # 铸铁烤盘
        g.boxes([[x - .34, .02, .98, x + .34, .52, 1.06]], P('iron'), 'xXyYZ'); g.quad((x - .31, .05, 1.066), (x + .31, .05, 1.066), (x + .31, .49, 1.066), (x - .31, .49, 1.066), I('tako'))
        for i in range(4): j = int(g.rng.integers(3)); dome(g, x - .23 + .155 * i, .12 + .15 * j, 1.064, .058, P('amber' if g.rng.random() < .6 else 'tan'))
    [g.tube([(.42 + .05 * k, .28, 1.0), (.44 + .06 * k, .20, 1.30)], .007, 3, P('wood2')) for k in range(3)]; g.cyl(.48, .28, .98, .06, .14, 8, P('white')); [bottle(g, .66 + .1 * k, .40, .98, .24, c, c2) for k, (c, c2) in enumerate((('sauce', 'red'), ('offwhite', 'red'), ('matcha', 'white')))]
    for k, (x, y) in enumerate(((.72, .06), (1.02, .10), (1.28, .04))): g.boxes([[x - .11, y - .08, .98, x + .11, y + .08, 1.01]], P('tan'), 'xXyYZ'); [dome(g, x - .06 + .06 * j, y + (.03 if j % 2 else -.03), 1.01, .038, P('amber'), 5) for j in range(3)]
    noren(g, -1.40, 1.40, 2.42, .42, 'cl_wave', 5, y=.0); menu(g, -1.02, .24, 'm_tako', .66, y=-.03); [tag(g, x, -.18, .98, n, .15) for x, n in ((.72, 'tag12'), (1.02, 'tag15'), (1.28, 'tag18'))]
    g.quad((-1.42, 1.80, .30), (1.42, 1.80, .30), (1.42, 1.80, 2.42), (-1.42, 1.80, 2.42), P('red2'), ao=.8); g.quad((1.42, 1.889, .92), (-1.42, 1.889, .92), (-1.42, 1.889, 2.42), (1.42, 1.889, 2.42), P('red2'), ao=.9); m = g.at(0, 1.889, 0, rz=math.pi); m.__enter__(); poster(g, -.80, 1.66, 'po_noodle', .50, y=-.012); poster(g, -.18, 1.60, 'po_lamp', .54, y=-.012); poster(g, .62, 1.68, 'po_ai', .62, y=-.012); m.__exit__(None, None, None); g.quad((-1.46, .0, .30), (1.46, .0, .30), (1.46, 1.80, .30), (-1.46, 1.80, .30), S, ao=.7); [g.quad(*(q if s > 0 else q[::-1]), S, ao=.7) for s in (-1, 1) for q in [[(-1.46 * s, .02, .30), (-1.46 * s, .02, .92), (-1.46 * s, 1.82, .92), (-1.46 * s, 1.82, .30)][::-1]]]; g.quad((1.46, .60, .30), (-1.46, .60, .30), (-1.46, .60, .92), (1.46, .60, .92), S, ao=.7); bucket(g, 1.2, 1.3, .92, .14, .2, 'white', 'noodle'); flag(g, 1.92, .2, 0, 'fl_tako', rz=-.3); [lantern(g, s * 1.50, -.24, 2.40, .15, .36, 'ln_yel', 9) for s in (-1, 1)]
    g.boxes([[-1.4, .3, 2.36, 1.4, .36, 2.41]], L('warm'), 'yYz', rnd=.95); wheel(g, -1.56, .5, .24, n=10); wheel(g, 1.56, .5, .24, n=10); g.cbox(-1.6, -.1, 0, 1.6, 1.9, 2.5); front(g, L_, 'stall_tako', '八爪章鱼烧', .3, (-.35, 1.15)); L_.lamp(g, (0, -.1, 2.0), '#FFC27A', 6, 'lantern'); L_.solid


# ---------------------------------------------------------------- 3 铁板面：三轮餐车
def st_iron(g, L_):
    """改装三轮餐车：车头在左，侧板掀起来当雨棚，铁板朝外。"""
    b, c = P('teal'), P('cream'); g.bx(-1.05, .10, .42, 1.85, 1.65, 1.02, b, bev=.05, skip='z'); g.boxes([[-1.05, 1.58, 1.02, 1.85, 1.65, 2.18], [1.78, .10, 1.02, 1.85, 1.58, 2.18], [-1.05, .10, 1.02, -.98, 1.58, 2.18]], c, 'xXyY'); g.bx(-1.12, .04, 2.18, 1.92, 1.72, 2.30, b, bev=.05); g.quad((-.98, 1.57, 1.02), (1.78, 1.57, 1.02), (1.78, 1.57, 2.18), (-.98, 1.57, 2.18), P('steel'), ao=.8)
    pr = [(-1.12, .42), (-1.12, 2.02), (-1.42, 2.02), (-1.86, 1.42), (-2.06, 1.18), (-2.10, .42)]                       # 车头侧影
    with g.at(0, .22, 0): g.plate(pr, 0, 1.30, b, back=True); g.quad((-1.40, -.008, 1.28), (-1.20, -.008, 1.28), (-1.20, -.008, 1.90), (-1.42, -.008, 1.90), P('sky')); g.quad((-1.76, -.008, 1.28), (-1.46, -.008, 1.28), (-1.46, -.008, 1.90), (-1.50, -.008, 1.84), P('sky'))
    n = np.array([-(2.02 - 1.42), 0, -(-1.42 + 1.86)]); k = .012; q = [(-1.86 - k, 1.44, 1.44), (-1.86 - k, .30, 1.44), (-1.44 - k, .30, 2.0), (-1.44 - k, 1.44, 2.0)]; g.quad(*q, P('sky')); [ball(g, -2.10, y, .78, .085, L('lcream'), 8) for y in (.42, 1.30)]; g.boxes([[-2.18, .22, .36, -2.02, 1.52, .50]], P('steel'), 'xyYZz')
    wheel(g, -1.62, .87, .30, .14); wheel(g, 1.15, .14, .32, .14, axis='y'); wheel(g, 1.15, 1.60, .32, .14, axis='y')
    with g.at(0, .05, 2.20, rx=-.12): g.bx(-1.02, -1.15, 0, 1.80, .0, .045, c, bev=.012); [g.boxes([[-1.02 + .47 * j, -1.155, -.012, -1.02 + .47 * j + .235, 0, 0]], P('coral'), 'zy') for j in range(6)]
    [g.tube([(x, .08, 1.5), (x, -.80, 2.06)], .014, 4, P('steel2')) for x in (-.96, 1.74)]; g.bx(-1.0, -.20, .98, 1.80, .16, 1.03, P('steel'), bev=.012)
    g.boxes([[-.85, .22, 1.02, .85, .95, 1.10]], P('iron'), 'xXyYZ'); g.quad((-.72, .30, 1.108), (-.02, .30, 1.108), (-.02, .80, 1.108), (-.72, .80, 1.108), I('noodles')); g.lathe([(.26, 0), (.18, .07), (.001, .11)], 9, P('noodle'), True, .36, .55, 1.10); [g.lathe([(.075, 0), (.06, .008), (.001, .012)], 8, P('white'), True, x, y, 1.105) for x, y in ((.70, .40), (.66, .76))]; [dome(g, x, y, 1.115, .030, P('yolk'), 6) for x, y in ((.70, .40), (.66, .76))]
    [g.boxes([[x - .045, .22 + y, 1.12, x + .045, .30 + y, 1.128]], P('steel'), 'xXyYZz') or g.tube([(x, .30 + y, 1.13), (x, .50 + y, 1.24)], .012, 4, P('wood2')) for x, y in ((.12, .0), (-.80, .10))]; [bottle(g, 1.10 + .11 * k, .34, 1.02, .25, c_, 'white') for k, c_ in enumerate(('red', 'yolk', 'sauce', 'green'))]; [bowl(g, 1.20 + .24 * k, -.04, 1.03, .10, 'navy', I('noodles').sub(.2, .2, .7, .7)) for k in range(2)]
    topsign(g, .40, 2.40, 2.5, 's_iron', .02, P('yellow'), 2.28); menu(g, -1.72, .52, 'm_iron', .62, y=.02); g.cyl(-.6, 1.3, 2.3, .09, .42, 8, P('steel')); g.lathe([(.14, .42), (.02, .54)], 8, P('steel2'), True, -.6, 1.3, 2.3); gas(g, 2.12, 1.2)
    bulbline(g, (-1.0, -1.05, 2.05), (1.78, -1.05, 2.05), 6, .06, ('bulb', 'orange')); [tag(g, x, -.18, 1.03, n, .15) for x, n in ((-.55, 'tag14'), (.1, 'tag18'))]; g.cbox(-2.15, .1, 0, 1.95, 1.7, 2.4); front(g, L_, 'stall_iron', '滋啦铁板面', .1, (.05, 1.98), 1.35); L_.lamp(g, (.4, -.5, 2.0), '#FFC890', 6, 'lantern')


# ---------------------------------------------------------------- 4 炸鸡
def st_chick(g, L_):
    """圆角亭子，顶上一只大鸡头，玻璃保温柜里堆着炸鸡。"""
    Y, W_ = P('yellow'), P('white'); a = np.linspace(-1.05, 1.05, 7); R0 = 1.42; Pf = [(R0 * math.sin(t), 1.05 - R0 * math.cos(t)) for t in a]; n = len(Pf)
    for i in range(n - 1):
        (x0, y0), (x1, y1) = Pf[i], Pf[i + 1]; S = Y if i % 2 else P('red'); g.quad((x0, y0, .08), (x1, y1, .08), (x1, y1, .92), (x0, y0, .92), S); k = 1.09; q = [(x * k, 1.05 + (y - 1.05) * k) for x, y in (Pf[i], Pf[i + 1])]; g.quad((*q[0], .92), (*q[1], .92), (*q[1], .98), (*q[0], .98), W_); g.quad((*q[0], .98), (*q[1], .98), (x1 * .62, 1.05 + (y1 - 1.05) * .62, .98), (x0 * .62, 1.05 + (y0 - 1.05) * .62, .98), W_)
        k = 1.14; q = [(x * k, 1.05 + (y - 1.05) * k) for x, y in (Pf[i], Pf[i + 1])]; g.quad((*q[0], 2.36), (*q[1], 2.36), (*q[1], 2.60), (*q[0], 2.60), S); g.add([(*q[0], 2.60), (*q[1], 2.60), (0, 1.05, 3.02)], [[0, 1, 2]], [[(P('coral').u, P('coral').v0)] * 3], 'M_OT_Paint'); g.quad((*q[1], 2.352), (*q[0], 2.352), (0, 1.05, 2.352), (0, 1.05, 2.352), W_, ao=.8)
    x0, y0 = Pf[0]; x1, y1 = Pf[-1]; g.boxes([[x0, y0 - .03, .08, x0 + .06, 2.1, 2.36], [x1 - .06, y0 - .03, .08, x1, 2.1, 2.36]], Y, 'xXyY'); g.quad((x0, 2.05, .08), (x1, 2.05, .08), (x1, 2.05, 2.36), (x0, 2.05, 2.36), P('cream'), ao=.8); g.quad((x1, 2.075, .08), (x0, 2.075, .08), (x0, 2.075, 2.36), (x1, 2.075, 2.36), Y, ao=.92)
    with g.at((x0 + x1) / 2, 2.075, 0, rz=math.pi): poster(g, -.62, 1.30, 'po_soda', .56, y=-.012); poster(g, .06, 1.36, 'po_3am', .46, y=-.012); poster(g, .66, 1.24, 'po_cat', .50, y=-.012); g.boxes([[-(x1 - x0) / 2, -.03, .62, (x1 - x0) / 2, 0, .74]], P('red2'), 'yzZxX'); g.add([(x0 * 1.14, y0, 2.6), (x0 * 1.14, 2.1, 2.6), (0, 1.05, 3.02), (x1 * 1.14, 2.1, 2.6), (x1 * 1.14, y0, 2.6)], [[1, 0, 2], [3, 1, 2], [4, 3, 2]], [[(P('coral').u, P('coral').v0)] * 3] * 3, 'M_OT_Paint'); g.boxes([[x0 * 1.14, y0, 2.36, x1 * 1.14, 2.1, 2.6]], Y, 'xXYz')
    for i in range(1, n - 1, 2): x, y = Pf[i]; post(g, x * .98, 1.05 + (y - 1.05) * .98, .98, 2.36, W_, .025)
    with g.at(0, .95, 2.92):                                # 鸡头
        g.lathe([(.36, 0), (.46, .20), (.44, .46), (.28, .68), (.001, .76)], 12, W_, True); [ball(g, 0, -.12 + .15 * k, .68 + .05 * (k == 1), .115 - .015 * abs(k - 1), P('red'), 7, 1.3) for k in range(3)]
        with g.at(0, -.42, .36, rx=math.pi / 2): g.lathe([(.12, 0), (.07, .10), (.001, .22)], 6, P('orange'), True)
        ball(g, 0, -.45, .12, .07, P('red'), 6, 1.4); [ball(g, s * .20, -.385, .40, .045, P('black'), 6) for s in (-1, 1)]
    g.boxes([[-.86, .22, .98, .30, .70, 1.04]], P('steel'), 'xXyYZ'); g.quad((-.84, .24, 1.10), (.28, .24, 1.10), (.28, .68, 1.10), (-.84, .68, 1.10), I('fry')); balls(g, -.78, .22, .28, .64, 1.09, ['amber', 'orange', 'tan'], .068, .5, 5); g.boxes([[-.90, .20, 1.46, .34, .72, 1.52]], P('steel'), 'xXyYzZ'); [post(g, x, y, 1.0, 1.48, P('steel'), .014) for x in (-.88, .32) for y in (.22, .70)]; g.quad((-.88, .20, 1.04), (.32, .20, 1.04), (.32, .20, 1.46), (-.88, .20, 1.46), glass()); g.boxes([[-.8, .4, 1.43, .24, .46, 1.46]], L('orange'), 'yYz', rnd=.95)
    g.boxes([[.42, .50, .98, 1.02, 1.0, 1.10]], P('steel'), 'xXyYZ'); g.quad((.48, .56, 1.105), (.96, .56, 1.105), (.96, .94, 1.105), (.48, .94, 1.105), P('egg')); g.boxes([[.52, .60, 1.12, .74, .90, 1.20]], P('steel2'), 'xXyYz'); g.tube([(.63, .60, 1.19), (.63, .36, 1.30)], .012, 4, P('red')); [stack(g, .50 + .12 * k, .24, .98, .05, .20 + .05 * k) for k in range(3)]
    sign_board(g, 0, 2.52, 2.0, 's_chick', y=-.62, S=P('red'), r=.96); menu(g, -.62, 1.52, 'm_chick', .52, y=.02); board(g, .52, -.36, .22, .56, 'm_chick', D('beam_w'), rz=.36); [tag(g, x, .02, .99, n, .15) for x, n in ((-.5, 'tag15'), (.0, 'tag20'))]; flag(g, -1.72, .35, 0, 'fl_chick', rz=.35)
    g.cbox(-1.25, -.2, 0, 1.25, 2.1, 2.4); front(g, L_, 'stall_chick', '咔嚓炸鸡', 0, (.0, 1.35), 1.35, cust=[(1.25, -1.0, math.pi - .5, 'queue', 'student')]); L_.lamp(g, (0, -.4, 2.1), '#FFC46E', 6, 'lantern')


# ---------------------------------------------------------------- 5 糖水
def st_syrup(g, L_):
    """瓦顶小木亭，柜面一排青瓷缸，檐下挂满木牌。"""
    S = D('beam_d'); frame4(g, -1.45, 1.45, .06, 1.65, 2.32, 2.32, S, .05); gable(g, -1.5, 1.5, 0, 1.7, 2.36, 30, ov=.42, os_=.28, col='green', wood=D('beam_d'), q=1, vent=False); g.quad((-1.5, 1.7, 2.36), (-1.5, 0, 2.36), (-1.5, .85, 2.95), (-1.5, .85, 2.95), P('cream')); g.quad((1.5, 0, 2.36), (1.5, 1.7, 2.36), (1.5, .85, 2.95), (1.5, .85, 2.95), P('cream'))
    counter(g, -1.40, 1.40, .02, .60, .90, S=D('warm'), top=D('beam_d')); g.boxes([[-1.32 + .67 * k, -.012, .16, -1.32 + .67 * k + .59, .02, .74] for k in range(4)], D('beam_l'), 'yxXZz')
    cs = [('jade', 'berry'), ('teal', 'green'), ('blue', 'mango'), ('jade', 'chip'), ('teal', 'offwhite')]
    for k, (c, f) in enumerate(cs):
        x = -1.12 + .46 * k; g.lathe([(.13, 0), (.19, .10), (.19, .22), (.155, .27), (.17, .29), (.14, .29)], 11, P(c), True, x, .32, .90); g.disc(x, .32, 1.165, .15, 11, P(f)); g.quad((x - .07, .118, .97), (x + .07, .118, .97), (x + .07, .118, 1.11), (x - .07, .118, 1.11), I('fu')) if k % 2 == 0 else None
        if k in (1, 3): g.tube([(x + .02, .34, 1.14), (x + .10, .44, 1.40)], .010, 4, P('steel'))
    [bowl(g, 1.0 + .20 * (k % 2), .12 + .18 * (k // 2), .90 + .0, .085, 'white', ['berry', 'mango', 'offwhite', 'matcha'][k]) for k in range(4)]; g.lathe([(.09, 0), (.10, .16), (.09, .16)], 8, P('white'), True, 1.12, .50, .90)
    for k in range(7):                                      # 木牌
        x = -1.2 + .4 * k; h = .34 + .06 * (k % 2); g.boxes([[x - .06, -.10, 2.20 - h, x + .06, -.085, 2.20]], D('beam_l'), 'yYxXz'); g.boxes([[x - .02, -.103, 2.16 - .075 * j - .045, x + .02, -.10, 2.16 - .075 * j] for j in range(int(h / .09))], P('dkwood'), 'y')
    sign_board(g, 0, 2.62, 1.9, 's_syrup', y=-.40, S=D('beam_d'), r=.96); g.quad((1.4, 1.628, 0), (-1.4, 1.628, 0), (-1.4, 1.628, 2.3), (1.4, 1.628, 2.3), D('bamboo'), ao=.85); g.quad((-1.4, 1.606, 0), (1.4, 1.606, 0), (1.4, 1.606, 2.3), (-1.4, 1.606, 2.3), D('bamboo'), ao=.8); g.boxes([[-1.35, 1.36, 1.30, 1.35, 1.6, 1.34]], S, 'yzZ'); [jar(g, x, 1.48, 1.34, .10, c, None, 'white') for x, c in ((-1.1, 'clay'), (-.7, 'jade'), (.3, 'navy'), (.75, 'clay'), (1.15, 'jade'))]
    menu(g, -.62, .22, 'm_syrup', .70, y=-.05); [lantern(g, s * 1.62, -.30, 2.20, .15, .36, 'ln_green', 9, tassel=True) for s in (-1, 1)]; [tag(g, x, .06, .90, n, .14) for x, n in ((-.9, 'tag6'), (.02, 'tag8'), (.48, 'tag10'))]; cone_lamp(g, 0, .7, 1.86, .16, 'dkgreen', 2.3)
    g.cbox(-1.5, 0, 0, 1.5, 1.7, 2.4); front(g, L_, 'stall_syrup', '三分糖水铺', .3, (-.1, 1.05), cust=[(-.75, -.85, math.pi, 'stand', 'student')]); L_.lamp(g, (0, .3, 1.8), '#FFD08A', 5.5, 'lantern')


# ---------------------------------------------------------------- 6 水果冰
def st_ice(g, L_):
    """两轮推车撑一把西瓜大伞，手摇刨冰机，水果堆成塔。"""
    g.bx(-1.15, .05, .52, 1.15, .85, .92, P('white'), bev=.03, skip='z'); g.boxes([[-1.15 + .23 * k, .038, .52, -1.15 + .23 * k + .115, .05, .92] for k in range(10)], P('mint'), 'yz'); g.bx(-1.24, -.08, .92, 1.24, .92, .97, P('ice'), bev=.012); wheel(g, -.72, .02, .36, .07, 'dark', 'red', 14, 'y', 10); wheel(g, .72, .02, .36, .07, 'dark', 'red', 14, 'y', 10); g.tube([(1.15, .15, .80), (1.72, .15, .92), (1.72, .75, .92), (1.15, .75, .80)], .022, 5, P('steel2')); g.boxes([[-1.0, .3, 0, -.94, .6, .52]], P('steel2'), 'xXyY')
    g.tube([(.05, .95, 0), (.05, .95, 2.95)], .03, 6, P('white')); with_ = g.at(.05, .95, 0); with_.__enter__(); n = 10; a = np.arange(n) * TAU / n; r = 1.72; V = [[0, 0, 2.98]] + [[r * .6 * math.cos(t), r * .6 * math.sin(t), 2.72] for t in a] + [[r * math.cos(t), r * math.sin(t), 2.32] for t in a]
    for k in range(n):                                      # 西瓜伞：外圈绿皮，里面红瓤
        j = (k + 1) % n; f = np.array([[1 + k, 1 + n + k, 1 + n + j], [1 + k, 1 + n + j, 1 + j]]); t = np.array([[0, 1 + k, 1 + j]]); G1 = P('green' if k % 2 else 'dkgreen'); R1 = P('melon'); c = lambda S, m: [[(S.u, (S.v0 + S.v1) / 2)] * 3] * m
        g.add(V, t, c(G1, 1), 'M_OT_Paint'); g.add(V, f, c(G1, 2), 'M_OT_Paint'); U_ = [[p[0], p[1], p[2] - .02] for p in V]; g.add(U_, t[:, ::-1], c(R1, 1), 'M_OT_Paint', ao=.9); g.add(U_, f[:, ::-1], c(R1, 2), 'M_OT_Paint', ao=.9)
        x0, y0, z0 = V[1 + n + k]; x1, y1, z1 = V[1 + n + j]; g.add([(x0, y0, z0), (x1, y1, z1), ((x0 + x1) / 2, (y0 + y1) / 2, z0 - .20)], [[1, 0, 2]], c(P('white'), 1), 'M_OT_Paint', wind=(0, 0, .5)); g.add([(x0, y0, z0), (x1, y1, z1), ((x0 + x1) / 2 * .99, (y0 + y1) / 2 * .99, z0 - .20)], [[0, 1, 2]], c(P('white'), 1), 'M_OT_Paint', ao=.85, wind=(0, 0, .5))
    [g.boxes([[.0 + .30 * math.cos(t) - .02, .30 * math.sin(t) - .02, 2.66, .30 * math.cos(t) + .02, .30 * math.sin(t) + .02, 2.72]], P('black'), 'z') for t in a[::2]]; with_.__exit__(None, None, None)
    # 刨冰机
    g.bx(-.98, .30, .97, -.62, .70, 1.03, P('red'), bev=.015, skip='z'); g.tube([(-.80, .66, 1.0), (-.80, .66, 1.52), (-.80, .46, 1.60)], .035, 6, P('red')); g.lathe([(.12, 1.42), (.13, 1.50), (.13, 1.62), (.05, 1.70)], 9, P('red'), True, -.80, .44, 0); g.lathe([(.10, 1.26), (.105, 1.42)], 8, P('ice'), True, -.80, .44, 0); g.disc(-.80, .44, 1.26, .10, 8, P('ice'), up=False); g.tube([(-.67, .44, 1.56), (-.58, .44, 1.56), (-.58, .44, 1.74)], .012, 4, P('steel')); bowl(g, -.80, .44, 1.03, .11, 'sky'); g.lathe([(.09, .09), (.06, .17), (.001, .22)], 7, P('white'), True, -.80, .44, 1.03)
    for x, y, S, r in ((-.30, .30, 'fr_melon', .20), (.02, .22, 'fr_kiwi', .10), (.02, .48, 'fr_orangeS', .11)): g.lathe([(r * .5, 0), (r * .92, r * .35), (r, r * .75)], 10, P('green' if 'melon' in S else 'wood3' if 'kiwi' in S else 'orange'), True, x, y, .97); g.disc(x, y, .97 + r * .75, r, 10, I(S))
    for k, (x, col) in enumerate(((.36, ['orange', 'amber']), (.70, ['mango', 'yellow']), (1.02, ['berry', 'plum']))):
        r = .052; [ball(g, x - .10 + .10 * (i % 3) + .05 * (lv % 2), .28 + .10 * (i // 3) + .05 * (lv % 2), .97 + .082 * lv, r, P(col[(i + lv) % 2]), 5) for lv, m in ((0, 6), (1, 2)) for i in range(m)]
    for k, (x, c) in enumerate(((.25, 'pink'), (.52, 'mango'), (.80, 'matcha'))): g.lathe([(.035, 0), (.012, .05), (.065, .14)], 7, P('ice'), True, x, .06, .97); g.lathe([(.06, .14), (.045, .21), (.001, .26)], 7, P(c), True, x, .06, .97); ball(g, x + .02, .06, 1.20, .016, P('red'), 5)
    board(g, -.05, .03, 1.62, 1.35, 's_ice', P('mint'), kind='sign', tilt=-.06, r=.96); [post(g, x, .06, .97, 1.62, P('mint'), .016) for x in (-.62, .52)]; menu(g, 0, .56, 'm_ice', .46, y=.0); [tag(g, x, -.02, .97, n, .14) for x, n in ((-.3, 'tag10'), (1.02, 'tag12'))]; flag(g, 1.62, .95, 0, 'fl_ice', rz=-.2); bulbline(g, (-1.2, .1, 2.24), (1.3, .1, 2.24), 5, .08, ('bulb', 'pink', 'cyan')); g.cbox(-1.25, -.05, 0, 1.75, 1.0, 2.0); front(g, L_, 'stall_ice', '雪山水果冰', .2, (.05, 1.45), cust=[(1.0, -.9, math.pi + .3, 'chat', 'child')]); L_.lamp(g, (.1, -.1, 2.0), '#FFE2C2', 6, 'lantern')


# ---------------------------------------------------------------- 7 豆花：挑担
def st_tofu(g, L_):
    """竹竿撑一块旧白布，一副挑担两只木桶，几张矮桌矮凳。"""
    B = P('straw'); [g.tube([(s * 1.55, y, 0), (s * 1.42, y + (.0), 2.3), (s * 1.36, y, 2.62)], .03, 5, B) for s in (-1, 1) for y in (.2, 1.75)]; g.tube([(-1.6, .95, 2.62), (1.6, .95, 2.62)], .028, 5, B); S = I('st_navy')
    for y0, z0, y1, z1 in ((-.35, 2.10, .95, 2.64), (.95, 2.64, 2.15, 2.12)): g.sheet(lambda u, v: (-1.7 + 3.4 * u, y0 + (y1 - y0) * v, z0 + (z1 - z0) * v - .07 * math.sin(math.pi * v)), 2, 3, P('offwhite'), lambda u, v: .15, two=.014, W=1, H=1)
    noren(g, -1.05, 1.05, 2.12, .62, 'noren_tofu', 4, y=-.36, rod=True)
    for s in (-1, 1):                                       # 桶担
        x = s * .82; tub(g, x, .55, .16, .32, .56, None, P('tan')); g.disc(x, .55, .66, .29, 12, P('tofu') if s < 0 else P('syrup')); g.boxes([[x - .30, .25, .06, x + .30, .85, .16]], D('beam_w'), 'xXyYZ'); [g.tube([(x + a * .33, .55, .60), (x, .55, 1.36)], .010, 3, P('straw')) for a in (-1, 1)]
    g.tube([(-1.35, .55, 1.30), (-.82, .55, 1.37), (0, .55, 1.42), (.82, .55, 1.37), (1.35, .55, 1.30)], .032, 5, D('beam_l')); g.tube([(-.72, .50, .66), (-.60, .42, .98)], .012, 4, P('copper')); g.lathe([(.001, 0), (.08, .01), (.10, .03)], 8, P('copper'), True, -.74, .52, .665)
    table(g, 0, .50, 0, .84, .46, .60, S=D('beam_l')); [bowl(g, x, y, .60, .075, 'white', f) for x, y, f in ((-.28, .42, 'tofu'), (-.06, .40, 'tofu'), (.16, .43, 'berry'), (-.17, .60, 'tofu'))]; [g.lathe([(.05, 0), (.06, .09), (.05, .11)], 7, P(c), True, x, .60, .60) for x, c in ((.12, 'red'), (.27, 'jade'))]; bottle(g, .34, .44, .60, .2, 'sauce', 'black')
    for x, y in ((-1.05, -.95), (1.15, -1.0)):              # 客人的矮桌
        table(g, x, y, 0, .62, .52, .46, S=D('beam_w')); [stool(g, x + dx, y + dy, 0, .27, .13, c, 'wood2') for dx, dy, c in ((-.50, 0, 'blue'), (.50, .05, 'green'))]; bowl(g, x - .1, y + .05, .46, .07, 'white', 'tofu'); bowl(g, x + .14, y - .08, .46, .07, 'navy', 'berry'); g.cyl(x, y + .17, .46, .032, .09, 6, P('red2'))
    L_.stand(g, (-1.55, -.95, .27), math.pi / 2, 'sit', 'elder'); L_.stand(g, (1.65, -.95, .27), -math.pi / 2, 'sit', 'student'); L_.spot(g, 'sit_tofu', 'sit', '豆花摊的矮凳', (.65, -1.0, .27), math.pi / 2)
    board(g, 0, 1.0, 2.62, 1.5, 's_tofu', D('beam_l'), kind='sign', r=.96); menu(g, 0, .10, 'm_tofu', .54, y=.24); [lantern(g, s * 1.42, -.30, 2.05, .16, .38, 'ln_white', 9) for s in (-1, 1)]; g.cbox(-1.2, .2, 0, 1.2, .9, 1.4); [g.cbox(x - .32, y - .27, 0, x + .32, y + .27, .5) for x, y in ((-1.05, -.95), (1.15, -1.0))]; front(g, L_, 'stall_tofu', '阿婆豆花', 0, (-.1, 1.25), .75); L_.lamp(g, (0, -.1, 1.9), '#FFD8A0', 5.5, 'lantern')


# ---------------------------------------------------------------- 8 捞金鱼
def st_fish(g, L_):
    """一大池浅水，金鱼一片红，头顶吊着装鱼的小水袋。"""
    frame4(g, -1.62, 1.62, .10, 1.72, 2.42, 2.42, P('white'), .035); canopy(g, -1.8, 1.8, -.30, .90, 2.42, 2.78, 'st_blue', .20); canopy(g, 1.8, -1.8, 2.1, .90, 2.42, 2.78, 'st_blue', 0)
    w, h = 1.45, .40; g.boxes([[-w, .10, 0, w, .16, h], [-w, 1.24, 0, w, 1.30, h], [-w, .16, 0, -w + .06, 1.24, h], [w - .06, .16, 0, w, 1.24, h]], P('blue'), 'xXyYZ'); g.boxes([[-w - .02, .085, h, w + .02, .175, h + .035], [-w - .02, 1.225, h, w + .02, 1.315, h + .035], [-w - .02, .175, h, -w + .075, 1.225, h + .035], [w - .075, .175, h, w + .02, 1.225, h + .035]], P('white'), 'xXyYZ'); g.quad((-w, .097, .06), (w, .097, .06), (w, .097, .34), (-w, .097, .34), I('cl_wave'))
    g.add([(-w + .06, .16, .30), (w - .06, .16, .30), (w - .06, 1.24, .30), (-w + .06, 1.24, .30)], [[0, 1, 2, 3]], [[(0, 0), (.55, 0), (.55, .22), (0, .22)]], 'M_OT_Water')
    for k in range(17):                                     # 金鱼
        x, y = g.rng.uniform(-1.25, 1.25), g.rng.uniform(.28, 1.12); s = .10 + .05 * g.rng.random(); a = g.rng.random() * TAU; c, q = math.cos(a) * s, math.sin(a) * s; S = F(f'gold{1 + k % 3}'); u0, v0, u1, v1 = S.r; z = .306 + .0015 * k; g.add([(x - c + q * .6, y - q - c * .6, z), (x + c + q * .6, y + q - c * .6, z), (x + c - q * .6, y + q + c * .6, z), (x - c - q * .6, y - q + c * .6, z)], [[0, 1, 2, 3]], [[(u0, v0), (u1, v0), (u1, v1), (u0, v1)]], S.mat)
    for k in range(6):                                      # 水袋
        x = -1.25 + .5 * k; z = 1.86 - .07 * (k % 2); g.lathe([(.001, 0), (.085, .05), (.095, .13), (.03, .21), (.05, .25)], 7, glass(), True, x, .10, z); g.lathe([(.001, .008), (.08, .052), (.086, .105), (.001, .108)], 7, P('ice'), True, x, .10, z); S = F(f'gold{1 + k % 3}'); u0, v0, u1, v1 = S.r; [g.add([(x - .06 * f, .085 + .003 * f, z + .05), (x + .06 * f, .085 + .003 * f, z + .05), (x + .06 * f, .085 + .003 * f, z + .12), (x - .06 * f, .085 + .003 * f, z + .12)], [[0, 1, 2, 3]], [[(u0, v0), (u1, v0), (u1, v1), (u0, v1)]], S.mat) for f in (1,)]; g.tube([(x, .10, z + .24), (x, .10, 2.38)], .005, 3, P('red'))
    [g.lathe([(.12, 0), (.15, .10), (.14, .10)], 9, P(c), True, x, y, h + .035) or g.disc(x, y, h + .10, .135, 9, P('ice')) for x, y, c in ((-1.0, .13, 'white'), (.2, .13, 'pink'), (.9, 1.27, 'white'))]
    for x, y in ((-.55, .13), (.62, .13), (-.2, 1.27)): g.tube([(x, y, h + .045), (x + .10, y - .02, h + .05)], .008, 3, P('wood2')); g.lathe([(.055, 0), (.055, .012)], 8, P('coral'), True, x - .05, y, h + .036, capt=True)
    g.tube([(-1.8, -.29, 2.40), (1.8, -.29, 2.40)], .018, 4, P('white')); [g.tube([(x, -.29, 2.40), (x, .10, 2.40)], .014, 3, P('white')) for x in (-1.62, 1.62)]; topsign(g, 0, 2.50, 2.2, 's_fish', -.36, P('blue'), 2.38); menu(g, 1.22, 1.30, 'm_fish', .60, y=1.66); [g.boxes([[x - .16, -.62, 0, x + .16, -.36, .22]], D('beam_l'), 'xXyYZ') for x in (-.9, -.1, .7)]; L_.stand(g, (-.9, -.49, .22), math.pi, 'sit', 'child'); L_.stand(g, (.7, -.49, .22), math.pi, 'sit', 'child')
    [lantern(g, x, -.32, 2.20, .15, .34, n, 9) for x, n in ((-1.5, 'ln_navy'), (-.5, 'ln_white'), (.5, 'ln_navy'), (1.5, 'ln_white'))]; g.cbox(-1.5, .08, 0, 1.5, 1.32, .9); [g.cbox(s * 1.62 - .05, y - .05, 0, s * 1.62 + .05, y + .05, 2.2) for s in (-1, 1) for y in (.1, 1.72)]; front(g, L_, 'stall_fish', '捞金鱼', -.5, (.4, 1.62), .85); L_.lamp(g, (0, .4, 1.9), '#CFE6FF', 6, 'lantern')


# ---------------------------------------------------------------- 9 糖画
def st_sugar(g, L_):
    """小柜子、石板、铜锅、转盘，草靶上插着糖龙糖鱼，后面打一盏灯，糖就透亮。"""
    g.boxes([[-.80, .06, .10, .80, .66, .84]], D('beam_r'), 'xXyY'); g.boxes([[-.74 + .50 * k, .045, .18, -.74 + .5 * k + .46, .06, .76] for k in range(3)], D('beam_w'), 'yxXzZ'); g.boxes([[-.52 + .5 * k - .03, .03, .45, -.52 + .5 * k + .03, .045, .49] for k in range(3)], P('brass'), 'yxXzZ'); g.bx(-.86, .0, .84, .86, .72, .90, W('ashlar'), bev=.015); [g.boxes([[x - .03, y - .03, 0, x + .03, y + .03, .12]], D('beam_d'), 'xXyY') for x in (-.74, .74) for y in (.12, .60)]
    q = lambda n, x, y, z, w, rz=0, rx=-math.pi / 2 + .02: None
    def leaf(n, x, y, z, w, flat=False, rz=0.):
        S = F(n); u0, v0, u1, v1 = S.r; h = w * (v1 - v0) / (u1 - u0)
        with g.at(x, y, z, rz=rz, rx=-math.pi / 2 if flat else 0): v = [(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)]; t = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]; g.add(v, [[0, 1, 2, 3]], [t], S.mat); flat or g.add([(a, b + .006, c) for a, b, c in v], [[3, 2, 1, 0]], [t[::-1]], S.mat, ao=.92)
    leaf('sg_dragon', -.12, .33, .906, .62, True); cookpot(g, .60, .40, .90, .13, .14, 'copper', 'amber'); g.tube([(.52, .36, 1.0), (.34, .30, 1.16)], .010, 4, P('wood2')); g.lathe([(.001, 0), (.045, .012), (.05, .03)], 7, P('copper'), True, .52, .36, .98)
    with g.at(-.62, .20, .94, rx=-.5):                      # 转盘
        with g.at(rx=math.pi / 2):
            g.cyl(0, 0, -.02, .21, .03, 12, P('cream'))
            for k in range(12): a0, a1 = TAU * k / 12, TAU * (k + 1) / 12; g.add([(0, 0, .0115), (.20 * math.cos(a0), .20 * math.sin(a0), .0115), (.20 * math.cos(a1), .20 * math.sin(a1), .0115)], [[0, 1, 2]], [[(P(['red', 'yellow', 'mint', 'sky'][k % 4]).u, P('red').v0 if k % 4 == 0 else P(['red', 'yellow', 'mint', 'sky'][k % 4]).v0)] * 3], 'M_OT_Paint')
            with g.anim('A_sugar_arrow', (0, 0, .02)): g.boxes([[-.012, -.03, .018, .012, .15, .028]], P('black'), 'xXyYZ'); g.add([(-.035, .14, .028), (.035, .14, .028), (0, .195, .028)], [[0, 1, 2]], [[(P('black').u, P('black').v0)] * 3], 'M_OT_Paint'); g.cyl(0, 0, .018, .025, .025, 6, P('gold'))
    L_.turn(g, 'A_sugar_arrow', (0, -math.cos(.5), math.sin(.5)), 360, 5.0)
    # 草靶
    x = 1.28; g.tube([(x, .55, 0), (x, .55, 1.0)], .03, 6, P('wood2')); g.lathe([(.20, 0), (.22, .05), (.05, .10)], 8, D('beam_d'), True, x, .55, 0); g.lathe([(.12, .98), (.15, 1.06), (.15, 1.62), (.08, 1.72)], 10, P('straw'), True, x, .55, 0); g.lathe([(.155, 1.14), (.155, 1.18)], 10, P('red'), True, x, .55, 0); g.lathe([(.155, 1.50), (.155, 1.54)], 10, P('red'), True, x, .55, 0)
    for k, n in enumerate(('sg_fish', 'sg_butterfly', 'sg_rabbit', 'sg_whale', 'sg_butterfly', 'sg_fish')): a = -math.pi / 2 + (k - 2.5) * .55; z = 1.20 + .30 * (k % 2); px, py = x + math.cos(a) * .36, .55 + math.sin(a) * .36; g.tube([(x + math.cos(a) * .13, .55 + math.sin(a) * .13, z - .12), (px, py, z)], .006, 3, P('straw')); leaf(n, px, py - .01, z + .10, .27)
    leaf('sg_dragon', 0, .10, 1.61, .88); [g.tube([(s * .55, .11, .90), (s * .55, .11, 1.95)], .012, 4, P('brass')) for s in (-1, 1)]; g.tube([(-.55, .11, 1.95), (.55, .11, 1.95)], .012, 4, P('brass')); g.quad((-.52, .16, 1.30), (.52, .16, 1.30), (.52, .16, 1.93), (-.52, .16, 1.93), L('lcream'), rnd=.95); g.quad((.52, .17, 1.30), (-.52, .17, 1.30), (-.52, .17, 1.93), (.52, .17, 1.93), P('cream'))
    umbrella(g, .25, 1.15, 3.30, 1.45, 'coral', 10, pole=False, col2='red'); g.tube([(.25, 1.15, 0), (.25, 1.15, 3.28)], .028, 6, P('wood2')); board(g, .0, .10, 2.02, 1.35, 's_sugar', D('beam_r'), kind='sign', r=.96); menu(g, -1.12, .62, 'm_sugar', .56, y=.20); [post(g, -1.12 + s * .22, .215, 0, .62, D('beam_w'), .016) for s in (-1, 1)]
    stool(g, .15, 1.25, 0, .44, .16, 'wood3', 'wood2'); lantern(g, 1.28, .55, 2.40, .13, .32, 'ln_yel', 9); g.tube([(1.28, .55, 1.7), (1.28, .55, 2.0)], .008, 3, P('iron')); g.cbox(-.86, 0, 0, .86, .72, 1.6); g.cbox(1.08, .35, 0, 1.48, .75, 1.7); front(g, L_, 'stall_sugar', '一笔糖画', 0, (.0, 1.05), .85, 'elder', cust=[(-.7, -.8, math.pi, 'stand', 'child')]); L_.lamp(g, (0, -.05, 1.7), '#FFC04E', 5, 'lantern')


# ---------------------------------------------------------------- 10 面具
def st_mask(g, L_):
    """木格架子上挂满面具，每张脸底下一盏小灯。"""
    S = D('beam_d'); w, h = 2.7, 2.62
    for x in (-w / 2, w / 2): post(g, x, .55, 0, h, S, .05); g.tube([(x, .58, 1.9), (x, 1.45, 0)], .03, 4, S)
    g.boxes([[-w / 2 - .12, .50, h, w / 2 + .12, .60, h + .09]] + [[-w / 2, .52, .58 + .60 * k, w / 2, .58, .62 + .60 * k] for k in range(4)], S, 'yYzZxX'); bars(g, [[-w / 2 + w * k / 9 - .016, .545, .6, -w / 2 + w * k / 9 + .016, .575, h] for k in range(1, 9)], S, back=True); g.quad((w / 2, .607, .60), (-w / 2, .607, .60), (-w / 2, .607, h), (w / 2, .607, h), P('indigo')); g.quad((-w / 2, .598, .60), (w / 2, .598, .60), (w / 2, .598, h), (-w / 2, .598, h), P('indigo'), ao=.8)
    N = ['mk_fox', 'mk_cat', 'mk_robot', 'mk_oni', 'mk_whale', 'mk_panda', 'mk_girl', 'mk_moon', 'mk_blank', 'mk_cat', 'mk_fox', 'mk_robot', 'mk_whale', 'mk_oni', 'mk_moon']; T_ = {}
    for k in range(15):                                     # 微微鼓起的脸
        i, j = k % 5, k // 5; x, z = -1.06 + .53 * i, 2.30 - .58 * j; n = N[(k * 4 + j) % 15]; Sx = I(n); hh = .22; ww = hh * aspect(n, 'print'); r = Sx.r; V, UV_ = [(x, .40, z)], [((r[0] + r[2]) / 2, (r[1] + r[3]) / 2)]
        for t in np.arange(10) * TAU / 10: c, s = math.cos(t), math.sin(t); m = 1 / max(abs(c), abs(s), .82 * (abs(c) + abs(s))) ; V.append((x + ww * c * m, .47, z + hh * s * m)); UV_.append((r[0] + (r[2] - r[0]) * (.5 + c * m / 2), r[1] + (r[3] - r[1]) * (.5 + s * m / 2)))
        f = [[0, 1 + a, 1 + (a + 1) % 10] for a in range(10)]; g.add(V, f, [[UV_[a] for a in t] for t in f], Sx.mat, True)
    for j in range(3): bulbs(g, [(-1.32 + .53 * i, .44, 2.60 - .58 * j) for i in range(6)], ['orange', 'bulb', 'pink'][j], .035)
    topsign(g, 0, h + .09, 2.3, 's_mask', .44, S); g.bx(-1.2, .02, 0, .55, .42, .46, D('warm'), bev=.012, skip='z'); g.quad((-1.2, .012, .06), (.55, .012, .06), (.55, .012, .42), (-1.2, .012, .42), I('cl_star')); [g.lathe([(.05, 0), (.06, .10), (.02, .13), (.055, .16), (.045, .22), (.001, .25)], 7, P(c), True, x, .20, .46) for x, c in ((-1.0, 'red'), (-.8, 'gold'), (-.6, 'jade'), (.1, 'violet'), (.32, 'red'))]; menu(g, -.26, .48, 'm_mask', .50, y=.26, tilt=-.15); crate(g, .98, .24, 0, .52, .40, .34); [g.quad((.98 - .14 + .05 * k, .08 + .08 * k, .30), (.98 + .10 + .05 * k, .08 + .08 * k, .30), (.98 + .10 + .05 * k, .11 + .08 * k, .58), (.98 - .14 + .05 * k, .11 + .08 * k, .58), I(n)) for k, n in enumerate(('mk_fox', 'mk_panda', 'mk_moon'))]
    [lantern(g, s * 1.62, .40, 2.46, .16, .38, 'ln_pink', 9, tassel=True) for s in (-1, 1)]; [g.tube([(s * 1.35, .55, 2.55), (s * 1.62, .40, 2.52)], .014, 4, S) for s in (-1, 1)]; g.cbox(-1.4, 0, 0, 1.4, .7, 2.6); front(g, L_, 'stall_mask', '千面面具', 0, (1.75, .15), .85, cust=[(-.95, -.9, math.pi, 'stand', 'child')]); L_.lamp(g, (0, -.2, 1.8), '#FFA9B8', 6, 'lantern')


# ---------------------------------------------------------------- 11 烤红薯
def st_potato(g, L_):
    """三轮车驮一只铁皮桶炉，烟囱冒热气，炉口烤得红通通。"""
    bl, r = P('dkgreen'), .33; [wheel(g, s * .52, .95, r, .05, 'dark', 'steel', 12) for s in (-1, 1)]; wheel(g, 0, 2.55, r, .05, 'dark', 'steel', 12); g.tube([(0, 2.55, r), (0, 2.42, .95), (-.26, 2.40, 1.02), (.26, 2.40, 1.02)], .022, 5, bl); g.tube([(0, 2.44, .75), (0, 1.75, .42), (0, .95, .42)], .028, 5, bl); g.tube([(0, 1.75, .42), (0, 1.72, .82)], .02, 5, bl); g.lathe([(.12, 0), (.13, .05), (.05, .08)], 8, P('black'), True, 0, 1.72, .80); g.bx(-.50, .25, .52, .50, 1.45, .60, D('beam_w'), bev=.015); g.boxes([[-.5, 1.38, .60, .5, 1.44, .84], [-.5, .25, .60, -.46, 1.44, .76], [.46, .25, .60, .5, 1.44, .76]], D('beam_w'), 'xXyYZ')
    g.lathe([(.38, 0), (.40, .03), (.40, .36), (.415, .38), (.40, .40), (.40, .78), (.36, .84), (.10, .86)], 14, P('rust'), True, 0, .72, .60); g.lathe([(.09, .0), (.09, .30)], 8, P('steel2'), True, .20, .92, 1.44); g.lathe([(.15, .29), (.02, .38)], 8, P('steel2'), True, .20, .92, 1.44)
    with g.at(0, .72, .60): g.quad((-.16, -.408, .10), (.16, -.408, .10), (.16, -.408, .30), (-.16, -.408, .30), L('ember'), rnd=.95); g.boxes([[-.19, -.425, .07, .19, -.40, .10], [-.19, -.425, .30, .19, -.40, .33], [-.19, -.425, .10, -.16, -.40, .30], [.16, -.425, .10, .19, -.40, .30]], P('iron'), 'yxXzZ')
    for k in range(9): a = TAU * k / 9; q = .27; px, py = math.cos(a) * q, .72 + math.sin(a) * q; k % 9 in (2,) or g.lathe([(.001, 0), (.045, .03), (.052, .09), (.035, .15), (.001, .18)], 6, P('potato' if k % 3 else 'plum'), True, px, py, 1.455) if k not in (1, 2) else None
    for x in (-.30, .02): g.lathe([(.001, -.09), (.05, -.05), (.055, .03), (.001, .10)], 6, P('potato'), True, x, .28, .64); g.disc(x, .22, .70, .045, 6, P('potatoin'))
    board(g, 0, 1.44, 1.90, 1.40, 's_potato', D('beam_w'), kind='sign', r=.96, tilt=.0); [post(g, x, 1.46, .8, 1.92, D('beam_w'), .02) for x in (-.55, .55)]; umbrella(g, -.05, 1.10, 3.05, 1.30, 'navy', 8, pole=False, col2='offwhite'); g.tube([(-.05, 1.50, .8), (-.05, 1.50, 2.4), (-.05, 1.10, 3.03)], .022, 5, P('steel2')); menu(g, -.98, .52, 'm_potato', .50, y=.10); [post(g, -.98 + s * .2, .115, 0, .52, D('beam_w'), .015) for s in (-1, 1)]
    sack(g, .85, .55, 0, .24, .42, 'card', 'potato'); basket(g, .80, .02, 0, .24, .16, fill=(['potato', 'plum'], .07)); g.lathe([(.12, 0), (.12, .02), (.03, .04), (.03, .14), (.13, .16)], 8, P('mint'), True, .34, .34, .60); lantern(g, -.72, .55, 2.28, .15, .36, 'ln_plain', 9); g.tube([(-.72, .55, 2.30), (-.60, .75, 2.62)], .008, 3, P('iron')); board(g, 0, .215, .34, .84, 's_potato', D('beam_w'), kind='sign', t=.03); g.cbox(-.6, .2, 0, .6, 2.8, 1.8); g.cbox(.6, -.2, 0, 1.1, .8, .6); front(g, L_, 'stall_potato', '炉边红薯', 0, (-1.0, 1.0), .75, 'elder', cust=[(.95, -.75, math.pi + .4, 'queue', 'student')]); L_.lamp(g, (0, .0, 1.5), '#FF9A48', 5, 'lantern')


# ---------------------------------------------------------------- 12 风车
def st_wheel(g, L_):
    """竹拱门插满风车，中间一只大的自己转。"""
    B = P('straw'); t = np.linspace(0, math.pi, 13); Q = [(1.35 * math.cos(a), .5, .9 + 1.55 * math.sin(a)) for a in t]; Q = [(1.35, .5, 0)] + Q + [(-1.35, .5, 0)]
    for y in (.5, 1.0): g.tube([(a, y, c) for a, _, c in Q], .032, 5, B)
    [g.tube([(Q[k][0], .5, Q[k][2]), (Q[k][0], 1.0, Q[k][2])], .018, 4, B) for k in range(1, len(Q) - 1, 2)]; [g.tube([(-1.35 * s, .5, z), (1.35 * s, .5, z)], .018, 4, B) for z, s in ((1.0, 1.0), (1.62, .90), (2.10, .62))]
    S = F('pinwheel'); u0, v0, u1, v1 = S.r
    pc = [0]
    def pin(x, y, z, r, back=True): pc[0] += 1; y -= .0025 * (pc[0] % 5); V = [(x - r, y, z - r), (x + r, y, z - r), (x + r, y, z + r), (x - r, y, z + r)]; t_ = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]; g.add(V, [[0, 1, 2, 3]], [t_], S.mat); back and g.add([(a, b + .008, c) for a, b, c in V], [[3, 2, 1, 0]], [t_[::-1]], S.mat, ao=.9)
    for k in range(1, len(Q) - 1): a = (k - 1) / 12 * math.pi; pin(1.58 * math.cos(a), .46, .9 + 1.78 * math.sin(a), .19 + .03 * (k % 2)); g.tube([(1.35 * math.cos(a), .5, .9 + 1.55 * math.sin(a)), (1.58 * math.cos(a), .48, .9 + 1.78 * math.sin(a))], .008, 3, P('white'))
    for z, xs in ((1.02, (-1.05, -.63, -.21, .21, .63, 1.05)), (1.64, (-1.0, 1.0)), (2.12, (-.42, .42))): [pin(x, .46, z + .08, .17) for x in xs]
    with g.anim('A_pinwheel', (0, .44, 1.66)): pin(0, .44, 1.66, .42)
    L_.turn(g, 'A_pinwheel', (0, -1, 0), 360, 3.2)
    counter(g, -1.2, 1.2, .45, .95, .72, S=D('warm'), skirt=I('cl_flower')); [g.lathe([(.07, 0), (.09, .20), (.08, .20)], 8, P(c), True, x, .70, .72) or [pin(x + dx, .66, 1.18 + dz - .28, .11) for dx, dz in ((-.06, 0), (.07, .08))] for x, c in ((-.85, 'mint'), (.0, 'pink'), (.85, 'sky'))]
    for x, z, c in ((-1.62, 2.4, 'coral'), (-1.42, 2.75, 'yellow'), (1.62, 2.45, 'sky'), (1.45, 2.85, 'pink')): g.lathe([(.001, 0), (.10, .08), (.14, .20), (.11, .32), (.001, .38)], 8, P(c), True, x, .78, z); g.tube([(x, .78, z), (x * .86, .78, 1.4)], .004, 3, P('white'))
    sign_board(g, 0, 2.94, 1.7, 's_wheel', y=.42, S=D('beam_l'), r=.96); menu(g, -.78, .14, 'm_wheel', .50, y=.40); bulbline(g, (-1.2, .46, 1.94), (1.2, .46, 1.94), 5, .10, ('bulb', 'cyan')); g.cbox(-1.42, .4, 0, 1.42, 1.05, 2.0); front(g, L_, 'stall_wheel', '呼呼风车', .2, (.1, 1.4), .6, 'elder'); L_.lamp(g, (0, .1, 2.0), '#FFE6B8', 5.5, 'lantern')


# ---------------------------------------------------------------- 13 糖葫芦
def st_haw(g, L_):
    """玻璃柜推车加一根草靶，糖葫芦红得发亮。"""
    g.bx(-.72, .10, .34, .72, .62, .86, D('beam_r'), bev=.015, skip='z'); wheel(g, -.42, .08, .24, .05, 'dark', 'yellow', 12, 'y', 8); wheel(g, .42, .08, .24, .05, 'dark', 'yellow', 12, 'y', 8); g.quad((-.66, .092, .42), (.66, .092, .42), (.66, .092, .80), (-.66, .092, .80), I('cl_flower')); g.boxes([[x - .02, y - .02, .86, x + .02, y + .02, 1.52] for x in (-.68, .68) for y in (.14, .58)], P('gold'), 'xXyY'); g.bx(-.74, .08, 1.52, .74, .64, 1.60, D('beam_r'), bev=.012); g.quad((-.68, .14, .86), (.68, .14, .86), (.68, .14, 1.52), (-.68, .14, 1.52), glass()); g.quad((-.70, .12, .865), (.70, .12, .865), (.70, .6, .865), (-.70, .6, .865), P('white')); g.boxes([[-.6, .34, 1.49, .6, .40, 1.52]], L('warm'), 'yYz', rnd=.95)
    def haws(c):
        with g.record() as s:
            z = 0; pr = [(.006, -.12), (.006, 0)]
            for k in range(4): pr += [(.031, .030 + .060 * k), (.010, .060 + .060 * k)]
            s.lathe(pr, 4, P(c), True)
        return s
    H = [haws(c) for c in ('red', 'crimson', 'mango')]
    for j, s in enumerate(H): g.stamp(s, [T(-.55 + .12 * i + .03 * (j % 2), .24 + .13 * j, 1.02) @ Rx(.10) for i in range(10) if (i + j) % (2 if j else 1) == 0])
    x = 1.12; g.tube([(x, .40, 0), (x, .40, 1.2)], .028, 6, P('wood2')); g.lathe([(.18, 0), (.20, .05), (.05, .10)], 8, D('beam_d'), True, x, .40, 0); g.lathe([(.13, 1.12), (.16, 1.20), (.16, 1.86), (.10, 1.98)], 10, P('straw'), True, x, .40, 0); [g.lathe([(.165, z), (.165, z + .04)], 10, P('red'), True, x, .40, 0) for z in (1.28, 1.74)]
    M_ = [[], [], []]
    for k in range(15): a = k * 2.4; z = 1.24 + .041 * k; M_[k % 3].append(T(x + math.cos(a) * .27, .40 + math.sin(a) * .27, z + .05) @ Rz(a) @ Ry(.95))
    for s, m in zip(H, M_): g.stamp(s, m)
    board(g, 0, .14, 1.66, 1.35, 's_haw', D('beam_r'), kind='sign', r=.96); [tag(g, xx, .10, .87, n, .13) for xx, n in ((-.4, 'tag5'), (.3, 'tag8'))]; lantern(g, -.86, .30, 1.62, .14, .34, 'ln_fu', 9); g.tube([(-.74, .36, 1.56), (-.86, .30, 1.66)], .012, 4, P('iron')); lantern(g, x, .40, 2.52, .13, .30, 'ln_plain', 8); g.tube([(x, .40, 1.95), (x, .40, 2.2)], .010, 3, P('iron')); g.cbox(-.76, .06, 0, .76, .66, 1.7); g.cbox(x - .2, .2, 0, x + .2, .6, 1.9); front(g, L_, 'stall_haw', '冰糖葫芦', 0, (.1, 1.05), .8, 'elder', cust=[(-.95, -.7, math.pi - .3, 'stand', 'student')]); L_.lamp(g, (.1, .0, 1.7), '#FFB47A', 4.5, 'lantern')


# ---------------------------------------------------------------- 14 套圈
def st_ring(g, L_):
    """地上一大块毯子，奖品由近到远越摆越贵，绳子一拦就是赛场。"""
    w, d = 3.9, 3.1; g.quad((-w / 2, .35, .015), (w / 2, .35, .015), (w / 2, .35 + d, .015), (-w / 2, .35 + d, .015), I('cl_check')); g.boxes([[-w / 2 - .04, .31, 0, w / 2 + .04, .35, .03], [-w / 2 - .04, .35 + d, 0, w / 2 + .04, .39 + d, .03], [-w / 2 - .04, .31, 0, -w / 2, .39 + d, .03], [w / 2, .31, 0, w / 2 + .04, .39 + d, .03]], P('crimson'), 'xXyYZ'); r = g.rng
    def doll(c, e):                                         # 圆滚滚的小玩偶
        with g.record() as s: s.lathe([(.08, 0), (.10, .08), (.05, .175), (.088, .25), (.075, .325), (.001, .36)], 6, P(c), True); [s.add([(k * .02, -.02, .33), (k * .085, -.02, .33), (k * .062, 0, .42), (k * .05, .03, .33)], [[0, 1, 2], [1, 3, 2], [3, 0, 2]] if k > 0 else [[1, 0, 2], [3, 1, 2], [0, 3, 2]], [[(P(c).u, P(c).v0)] * 3] * 3, 'M_OT_Paint') for k in (-1, 1)]; [s.boxes([[k * .035 - .009, -.088, .255, k * .035 + .009, -.080, .275]], P('black'), 'y') for k in (-1, 1)]; e and s.lathe([(.07, .185), (.075, .20)], 7, P(e), True)
        return s
    D_ = [doll(c, e) for c, e in (('pink', 'red'), ('sky', 'yellow'), ('yellow', 'green'), ('offwhite', 'red'))]
    for j in range(5):
        for i in range(5):
            x, y = -w / 2 + .42 + (w - .84) * i / 4 + (.14 if j % 2 else -.10), .72 + .60 * j; k = int(r.integers(6))
            if j >= 3 or k < 2: g.stamp(D_[(i + j) % 4], [T(x, y, .015) @ Rz(r.uniform(-.4, .4)) @ Sc(1 + .22 * (j - 2) if j > 2 else .9)])
            elif k == 2: bottle(g, x, y, .015, .30, ['green', 'amber', 'sky'][i % 3], 'gold')
            elif k == 3: g.lathe([(.06, 0), (.09, .06), (.05, .13), (.06, .15)], 7, P(['jade', 'clay', 'navy'][i % 3]), True, x, y, .015)
            elif k == 4: g.boxes([[x - .08, y - .06, .015, x + .08, y + .06, .13]], P(['coral', 'mint', 'yellow'][i % 3]), 'xXyYZ'); g.boxes([[x - .012, y - .064, .015, x + .012, y + .064, .135]], P('white'), 'yYZ')
            else: g.lathe([(.05, 0), (.055, .10), (.05, .10)], 7, P(['red', 'white', 'sky'][i % 3]), True, x, y, .015)
    for x in (-w / 2 - .1, w / 2 + .1): g.boxes([[x - .03, 3.55, 0, x + .03, 3.62, 2.45]], D('beam_w'), 'xXyY'); g.lathe([(.12, 0), (.03, .05), (.03, .62), (.045, .66)], 7, P('brass'), True, x, .18, 0)
    g.tube([(-w / 2 - .1, .18, .60), (-w / 4, .18, .48), (0, .18, .60)], .02, 5, P('crimson')); g.tube([(0, .18, .60), (w / 4, .18, .48), (w / 2 + .1, .18, .60)], .02, 5, P('crimson')); g.lathe([(.12, 0), (.03, .05), (.03, .62), (.045, .66)], 7, P('brass'), True, 0, .18, 0)
    g.boxes([[-w / 2 - .1, 3.56, 2.40, w / 2 + .1, 3.61, 2.46]], D('beam_w'), 'yYzZ'); g.sheet(lambda u, v: (-w / 2 + w * u, 3.55 + .03 * math.sin(u * 9), 1.0 + 1.40 * v), 6, 1, I('st_pink'), lambda u, v: .3 * (1 - v), W=1, H=1, two=.014); topsign(g, 0, 2.47, 2.3, 's_ring', 3.50, P('violet')); [g.quad((x - .28, 3.50, 1.35), (x + .28, 3.50, 1.35), (x + .28, 3.50, 1.35 + .56 / aspect(n, 'print')), (x - .28, 3.50, 1.35 + .56 / aspect(n, 'print')), I(n)) for x, n in ((-1.35, 'po_cat'), (1.35, 'po_soda'))]
    x = -w / 2 - .1; [g.lathe([(.10, .30 + .022 * k), (.115, .311 + .022 * k), (.10, .322 + .022 * k)], 9, P(['red', 'yellow', 'sky'][k % 3]), True, x, .18, 0) for k in range(8)]; menu(g, .0, 1.15, 'm_ring', .92, y=3.48); bulbline(g, (-w / 2 - .1, 3.52, 2.36), (w / 2 + .1, 3.52, 2.36), 7, .12, ('bulb', 'pink', 'yellow')); [lantern(g, s * (w / 2 + .1), 3.50, 2.34, .15, .36, 'ln_market', 8) for s in (-1, 1)]
    g.cbox(-w / 2 - .15, .15, 0, w / 2 + .15, 3.65, 1.0); g.cbox(-w / 2 - .15, 3.5, 0, w / 2 + .15, 3.65, 2.5); front(g, L_, 'stall_ring', '百发一中套圈', 0, (-w / 2 - .55, 1.4), .75, cust=[(-1.2, -.55, math.pi, 'stand', 'student'), (1.15, -.6, math.pi, 'stand', 'adult')]); L_.lamp(g, (0, 2.6, 2.2), '#FFC2DA', 6.5, 'lantern')


# ---------------------------------------------------------------- 15 二手电子
def st_chip(g, L_):
    """蓝油布棚下的旧货山：显卡、内存条堆成小山，背后一墙老显示器都亮着。"""
    M_ = P('steel2'); frame4(g, -2.1, 2.1, .30, 2.55, 2.30, 2.75, M_, .025); S = P('tarp'); g.sheet(lambda u, v: (-2.3 + 4.6 * u, -.15 + 2.9 * v, 2.24 + .52 * v - .10 * math.sin(math.pi * v) * (1 + .5 * math.sin(u * 7)) - .03 * math.cos(u * 12)), 6, 3, S, lambda u, v: .15, two=.014, W=1, H=1)
    # 显示器墙
    g.boxes([[-2.0, 1.95, z, 2.0, 2.5, z + .04] for z in (.75, 1.32)] , D('plank'), 'yzZ'); [post(g, x, y, 0, 1.36, M_, .022) for x in (-1.98, 0, 1.98) for y in (1.97, 2.48)]
    for k, (x, z, s, sc) in enumerate(((-1.62, .79, .56, 'crt0'), (-1.0, .79, .50, 'prompt'), (-.42, .79, .54, 'crt1'), (.20, .79, .50, 'crt0'), (.86, .79, .60, 'prompt'), (1.55, .79, .54, 'crt1'), (-1.45, 1.36, .54, 'prompt'), (-.80, 1.36, .58, 'crt1'), (.62, 1.36, .56, 'crt0'), (1.28, 1.36, .52, 'prompt'))): crt(g, x, 2.18, z, s, sc, ['offwhite', 'grey2', 'tan', 'dark'][k % 4], g.rng.uniform(-.10, .10))
    # 长桌 + 小山。两堆之间、桌沿往里空出 0.6×0.45 米 (x -.80..-.20, y .26 到 .71)：游戏在那儿铺红布、供一张显卡
    gx, gy, GR, rx, ry, RR = -1.38, .77, .43, .25, .74, .36
    table(g, -.62, .72, 0, 2.7, 1.0, .74, S=M_, top=D('plank')); mound = lambda x, y, cx, cy, h, r: h * max(0, 1 - ((x - cx) ** 2 + (y - cy) ** 2) / r ** 2)
    with g.record() as gp:                                  # 显卡：散热罩印在贴图上
        gp.boxes([[-.17, -.068, 0, .17, .068, .045]], P('dark'), 'xXyY'); gp.quad((-.17, -.068, .0452), (.17, -.068, .0452), (.17, .068, .0452), (-.17, .068, .0452), I('gpu0'))
    with g.record() as gq: gq.boxes([[-.16, -.064, 0, .16, .064, .045]], P('steel2'), 'xXyY'); gq.quad((-.16, -.064, .0452), (.16, -.064, .0452), (.16, .064, .0452), (-.16, .064, .0452), I('gpu1'))
    with g.record() as gr: gr.boxes([[-.17, -.068, 0, .17, .068, .045]], P('white'), 'xXyY'); gr.quad((-.17, -.068, .0452), (.17, -.068, .0452), (.17, .068, .0452), (-.17, .068, .0452), I('gpu2'))
    ms = [[], [], []]
    pile = lambda cx, cy, z0, R_, h, a, q, dz: T(cx + math.cos(a) * q * R_, cy + math.sin(a) * q * R_, z0 + h * (1 - q ** 1.5) + dz) @ Rz(a) @ Ry(math.atan(1.5 * h / R_ * math.sqrt(q))); k = 0
    for q, m in ((.96, 12), (.80, 10), (.62, 8), (.44, 6), (.26, 5), (.08, 2)):
        for j in range(m): a = TAU * (j + .37 * k) / m + g.rng.uniform(-.12, .12); ms[k % 3].append(pile(gx, gy, .745, GR, .52, a, q, .012 + .02 * g.rng.random()) @ Rz(math.pi / 2 + g.rng.uniform(-.5, .5)) @ Rx(g.rng.uniform(-.12, .12)) @ Ry(g.rng.uniform(-.14, .14))); k += 1
    for s, m in zip((gp, gq, gr), ms): g.stamp(s, m)
    g.lathe([(GR, 0), (GR * .72, .20), (GR * .36, .40), (.001, .50)], 9, P('grey3'), True, gx, gy, .74, ao=.6); rs = []
    for n in range(3):
        with g.record() as s: q = I(f'ram{n}'); s.quad((-.066, 0, 0), (.066, 0, 0), (.066, 0, .024), (-.066, 0, .024), q); s.quad((.066, .003, 0), (-.066, .003, 0), (-.066, .003, .024), (.066, .003, .024), q)
        rs.append(s)
    ms = [[], [], []]; g.lathe([(RR * .95, 0), (RR * .69, .15), (RR * .333, .29), (.001, .35)], 9, P('pcb2'), True, rx, ry, .735, ao=.7); k = 0
    for q, m in ((1.0, 24), (.86, 22), (.72, 18), (.58, 16), (.44, 12), (.30, 8), (.14, 5)):
        for j in range(m): a = TAU * (j + .37 * k) / m; ms[k % 3].append(pile(rx, ry, .74, RR, .37, a, q, .010 + .016 * g.rng.random()) @ Rz(math.pi / 2 + g.rng.uniform(-.9, .9)) @ Rx(-math.pi / 2 + g.rng.uniform(-.25, .5)) @ T(0, 0, -.015) @ Sc(1.3)); k += 1
    for s, m in zip(rs, ms): g.stamp(s, m)
    board(g, -2.02, .26, 1.18, .62, 'm_chip', M_, rz=-.35); [tag(g, x, .235, .745, n, .17) for x, n in ((-1.64, 'tag30'), (-1.08, 'tag48'), (rx, 'tag5'))]
    # 右边：机箱、主板、线材筐
    for x, y, rz in ((.98, .62, .1), (1.30, .58, -.08), (1.66, .70, .2)):
        with g.at(x, y, 0, rz=rz): g.boxes([[-.10, -.22, .02, .10, .24, .48]], P('dark' if x < 1.2 else 'offwhite'), 'xXyYZ'); g.quad((-.10, -.226, .02), (.10, -.226, .02), (.10, -.226, .48), (-.10, -.226, .48), I('tower'))
    for x, y, a in ((1.03, .60, .12), (1.49, .63, -.09)):   # 两块主板平放在机箱顶上
        with g.at(x, y, .481, rz=a): g.boxes([[-.19, -.17, 0, .19, .17, .010]], P('pcb2'), 'xXyY'); g.quad((-.19, -.17, .0105), (.19, -.17, .0105), (.19, .17, .0105), (-.19, .17, .0105), I('mobo'))
    crate(g, 1.86, .10, 0, .46, .40, .28, col='blue'); [g.tube([(1.86 + .13 * math.cos(t + k), .10 + .10 * math.sin(t + k), .24 + .03 * k + .015 * t) for t in np.linspace(0, 5, 7)], .014, 4, P(c)) for k, c in enumerate(('black', 'yellow', 'grey2'))]
    with g.at(1.75, .195, .03, rz=.22, rx=-.20): g.boxes([[-.08, 0, 0, .08, .025, .44]], P('dark'), 'xXyYZ'); g.quad((.075, -.0015, .010), (.075, -.0015, .430), (-.075, -.0015, .430), (-.075, -.0015, .010), I('kbd'))      # 筐里竖插一把键盘
    sign_board(g, 0, 2.56, 3.1, 's_chip', y=-.16, S=P('dark'), r=.98); g.boxes([[-1.5, .5, 2.20, -.2, .56, 2.24], [.3, .5, 2.20, 1.6, .56, 2.24]], L('cyan'), 'yYz', rnd=.95); stool(g, .75, 1.35, 0, .44, .16, 'blue'); g.cbox(-2.1, .2, 0, .8, 1.25, 1.2); g.cbox(.8, .0, 0, 2.15, .95, .8); g.cbox(-2.05, 1.9, 0, 2.05, 2.6, 2.0); front(g, L_, 'stall_chip', '二手算力', -.5, (.75, 1.55), .75, cust=[(-1.75, -.65, math.pi - .3, 'phone', 'student'), (.65, -.6, math.pi, 'stand', 'adult')]); L_.lamp(g, (0, .6, 1.9), '#8FE9FF', 6.5, 'neon'); L_.lamp(g, (0, 1.7, 1.3), '#7FD0FF', 4, 'neon')


# ---------------------------------------------------------------- 16 提示词占卜
def st_oracle(g, L_):
    """紫色尖顶帐篷，门帘掀开一半。桌上没有水晶球，只有一部架在三脚架上的旧手机，屏幕亮着；手机前摊着塔罗牌。"""
    n = 10; a = TAU * np.arange(n) / n - math.pi / 2 + TAU / n / 2; R0, zt, za = 1.55, 1.95, 3.35; c = (0, 1.55); pt = lambda k, r, z: (c[0] + r * math.cos(a[k % n]), c[1] + r * math.sin(a[k % n]), z); Sp, Si = I('cl_star'), P('violet'); k_ = lambda S, m: [[(S.u, (S.v0 + S.v1) / 2)] * 3] * m
    for k in range(n):
        front_ = k == n - 1; S = P('violet' if k % 2 else 'indigo'); q0, q1, q2, q3, top = pt(k, R0, 0), pt(k + 1, R0, 0), pt(k + 1, R0 * .92, zt), pt(k, R0 * .92, zt), (c[0], c[1], za); m0, m1 = pt(k, R0 * .38, 2.62), pt(k + 1, R0 * .38, 2.62)
        inn = lambda p: (c[0] + (p[0] - c[0]) * .982, c[1] + (p[1] - c[1]) * .982, p[2])
        if not front_: g.quad(q0, q1, q2, q3, Sp if k % 2 else S); g.quad(*map(inn, (q1, q0, q3, q2)), P('plum'), ao=.7)
        e0, e1 = pt(k, R0 * 1.04, zt + .02), pt(k + 1, R0 * 1.04, zt + .02); g.quad(e0, e1, m1, m0, S); g.quad(m0, m1, top, top, S); g.quad(*[(p[0], p[1], p[2] - .025) for p in (e1, e0, m0, m1)], P('plum'), ao=.7); g.quad(*[(p[0], p[1], p[2] - .025) for p in (m1, m0, top, top)], P('plum'), ao=.6); d0, d1 = pt(k, R0 * 1.05, zt - .16), pt(k + 1, R0 * 1.05, zt - .16); md = ((d0[0] + d1[0]) / 2, (d0[1] + d1[1]) / 2, zt - .28); g.add([e0, d0, md, d1, e1], [[0, 1, 2], [0, 2, 4], [2, 3, 4]], k_(P('gold'), 3), 'M_OT_Paint', wind=(0, .2, .4, .2, 0)); g.add([inn(p) for p in (e0, d0, md, d1, e1)], [[2, 1, 0], [4, 2, 0], [4, 3, 2]], k_(P('gold'), 3), 'M_OT_Paint', ao=.8, wind=(0, .2, .4, .2, 0))
    p, q = pt(n - 1, R0 * .99, 0), pt(n, R0 * .99, 0)       # 两边束起来的门帘
    for s, e in ((1, p), (-1, q)):
        x0 = e[0]; y0 = e[1]; g.sheet(lambda u, v: (x0 + s * (.06 + (.34 - .22 * math.sin(math.pi * min(1, v * 1.2))) * u), y0 - .03 - .03 * math.sin(u * 9), zt * v), 3, 4, Sp, lambda u, v: .2 * (1 - v) * u, two=.012, W=1, H=1)
    g.lathe([(.05, za), (.10, za + .08), (.05, za + .16), (.02, za + .30)], 8, P('gold'), True, *c, 0); g.lathe([(.001, za + .28), (.13, za + .40), (.13, za + .48), (.001, za + .60)], 8, L('yellow'), True, *c, 0, rnd=.95)
    g.lathe([(.60, 0), (.55, .30), (.50, .70), (.52, .72), (.001, .725)], 12, P('plum'), True, 0, .72, 0); g.lathe([(.525, .60), (.535, .66), (.525, .72)], 12, P('gold'), True, 0, .72, 0)
    # 小三脚架：三条两节的腿、云台、夹子；手机略后仰，屏幕朝客人，充电线垂到桌后
    x, y, zb = 0, .82, .726; B_, M_ = P('dark'), P('steel2'); hub = zb + .185
    for t in (-math.pi / 2, math.pi / 6, math.pi * 5 / 6): ex, ey = math.cos(t), math.sin(t); q = lambda r_, z: (x + ex * r_, y + ey * r_, z); g.tube([q(.016, hub), q(.075, zb + .085)], .0095, 5, B_); g.tube([q(.070, zb + .093), q(.125, zb + .010)], .0065, 5, M_); g.lathe([(.011, 0), (.013, .008), (.006, .018)], 5, B_, True, *q(.125, zb))
    g.lathe([(.013, -.020), (.024, -.006), (.024, .020), (.011, .030)], 8, B_, True, x, y, hub); g.tube([(x, y, hub + .02), (x, y, hub + .115)], .0075, 6, M_); g.tube([(x + .020, y, hub + .006), (x + .058, y - .004, hub + .012)], .006, 5, B_, cap=True); g.lathe([(.008, 0), (.018, .010), (.018, .022), (.008, .034)], 7, B_, True, x, y, hub + .105)
    with g.at(x, y - .012, hub + .128, rx=-.16):
        w, h = .104, .208; g.bx(-w / 2, 0, 0, w / 2, .015, h, P('offwhite'), bev=.005); g.quad((-w / 2 + .002, -.0015, .002), (w / 2 - .002, -.0015, .002), (w / 2 - .002, -.0015, h - .002), (-w / 2 + .002, -.0015, h - .002), SG('ph_ask'), rnd=.99)
        g.boxes([[-w / 2 - .012, .016, .060, w / 2 + .012, .028, .098], [-w / 2 - .013, -.007, .064, -w / 2 - .001, .017, .094], [w / 2 + .001, -.007, .064, w / 2 + .013, .017, .094]], B_, 'xXyYzZ'); g.boxes([[-.014, .010, -.012, .014, .028, .062]], B_, 'xXyYz')
    g.tube([(x, y + .004, hub + .124), (.016, .858, hub + .045), (.050, .915, zb + .070), (.095, .968, zb + .018), (.160, 1.020, zb + .009), (.250, 1.082, zb + .007), (.330, 1.140, zb + .005), (.358, 1.180, .655), (.385, 1.235, .44), (.425, 1.330, .20), (.470, 1.485, .012)], .0042, 3, P('white'))
    for k in range(5):                                      # 摊开的提示词牌
        t = -.62 + .31 * k
        with g.at(math.sin(t) * .36, .72 - math.cos(t) * .36 + .02, .732 + .002 * k, rz=t, rx=-math.pi / 2): g.quad((-.052, 0, -.075), (.052, 0, -.075), (.052, 0, .075), (-.052, 0, .075), I(f'cd{k}'))
    crt(g, .02, 1.75, .74, .56, 'prompt', 'violet'); g.boxes([[-.5, 1.5, .0, .5, 2.0, .74]], P('indigo'), 'xXyZ'); [g.cyl(s * .40, 1.62, .74, .03, .12 + .05 * (s > 0), 6, P('offwhite')) or bulbs(g, [(s * .40, 1.62, .89 + .05 * (s > 0))], 'yellow', .028) for s in (-1, 1)]; stool(g, 0, -.12, 0, .44, .17, 'violet', 'gold'); L_.stand(g, (0, -.12, .44), math.pi, 'sit', 'student')
    board(g, 0, -.03, 2.18, 1.9, 's_oracle', P('gold'), kind='sign', r=.98, tilt=-.0); [g.tube([(s * .72, -.0, 2.2), (s * .72, .35, 2.25)], .012, 4, P('gold')) for s in (-1, 1)]; board(g, -1.42, -.05, .42, .56, 'm_oracle', P('gold'), rz=-.25, legs=.42); flag(g, 1.62, .30, 0, 'fl_oracle', rz=-.3); [lantern(g, s * 1.12, -.10, 2.18, .14, .34, 'ln_pink' if s < 0 else 'ln_navy', 9, tassel=True) for s in (-1, 1)]
    [g.lathe([(.001, 0), (.05, .05), (.001, .10)], 4, L('yellow'), False, x, y, z, rnd=.95) for x, y, z in ((-.5, .7, 1.72), (.45, .9, 1.62), (.1, 1.2, 1.85), (-.25, 1.3, 1.60))]; w = [pt(k, R0, 0)[:2] for k in range(n)]; g.cwall([(*q_, 0) for q_ in w], 2.2); g.cbox(-.55, .2, 0, .55, 1.25, 1.0); front(g, L_, 'stall_oracle', '提示词占卜', .0, (0, 1.42), .95); L_.lamp(g, (0, .6, 1.5), '#C79BFF', 5.5, 'neon'); L_.lamp(g, (0, -.4, 1.9), '#FFB0E0', 4.5, 'lantern')


# ---------------------------------------------------------------- 17 关东煮
def st_oden(g, L_):
    """木屋台：两只大木轮、人字木顶、三面短帘，客人坐在长凳上吃。"""
    S, B = D('dark'), D('beam_d'); g.boxes([[-1.15, .10, .42, 1.15, 1.10, .86]], S, 'xXyYz'); g.bx(-1.30, -.18, .86, 1.30, 1.18, .92, D('beam_w'), bev=.015); [post(g, x, y, .92, 2.10, B, .04) for x in (-1.12, 1.12) for y in (.14, 1.06)]; [post(g, x, y, 0, .44, B, .035) for x in (-1.05, 1.05) for y in (.2,)]
    for s in (-1, 1):                                       # 木轮
        with g.at(s * 1.26, .82, .46, ry=math.pi / 2): g.lathe([(.38, -.035), (.46, -.035), (.46, .035), (.38, .035), (.38, -.035)], 14, B, True); [g.boxes([[-.38, -.022, -.018, .38, .022, .018]], B, 'yYzZ') if j == 0 else None for j in range(1)]; g.lathe([(.08, -.05), (.08, .05)], 8, P('brass'), True, capt=True, capb=True)
        with g.at(s * 1.26, .82, .46): [g.tube([(0, .39 * math.cos(t), .39 * math.sin(t)), (0, -.39 * math.cos(t), -.39 * math.sin(t))], .02, 4, B) for t in (.3, 1.35, 2.4)]
    for sg in (-1, 1):                                      # 木板人字顶
        y0, y1 = (.60, -.42) if sg < 0 else (.60, 1.62); q = [(-1.5, y1, 2.14), (1.5, y1, 2.14), (1.5, .60, 2.62), (-1.5, .60, 2.62)]; q = q if sg < 0 else q[::-1]; g.quad(*q, D('plank')); u = [(p[0], p[1], p[2] - .05) for p in q][::-1]; g.quad(*u, D('soffit'), ao=.8); e = [(-1.5, y1, 2.09), (1.5, y1, 2.09), (1.5, y1, 2.14), (-1.5, y1, 2.14)]; g.quad(*(e if sg < 0 else [(-p[0], *p[1:]) for p in e]), B)
    g.boxes([[-1.54, .54, 2.58, 1.54, .66, 2.68]], B, 'xXyYzZ'); [g.quad(*(p if s > 0 else p[::-1]), D('plank'), ao=.95) for s in (-1, 1) for p in [[(x, .10, 2.10), (x, 1.10, 2.10), (x, .60, 2.56), (x, .60, 2.56)] for x in (s * 1.14,)]]; [g.quad(*(p if s < 0 else p[::-1]), D('plank'), ao=.8) for s in (-1, 1) for p in [[(x, .10, 2.10), (x, 1.10, 2.10), (x, .60, 2.56), (x, .60, 2.56)] for x in (s * 1.137,)]]
    noren(g, -1.08, 1.08, 2.08, .46, 'noren_izaka', 4, y=.08); g.boxes([[-.95, .22, .92, .55, .80, 1.02]], P('steel'), 'xXyYZ'); W_ = [(-.92, 'broth'), (-.42, 'broth2'), (.08, 'broth')]
    for x, f in W_: g.quad((x, .25, 1.025), (x + .46, .25, 1.025), (x + .46, .77, 1.025), (x, .77, 1.025), P(f)); [g.boxes([[x + .06 + .13 * i, .30 + .15 * j, 1.02, x + .15 + .13 * i, .40 + .15 * j, 1.05]], P(['tofu', 'egg', 'tan', 'nori', 'meat', 'shrimp'][int(g.rng.integers(6))]), 'xXyYZ') for i in range(3) for j in range(3) if g.rng.random() < .8]
    [g.tube([(x + .2, .35, 1.03), (x + .24, .12, 1.22)], .006, 3, P('straw')) for x, _ in W_]; [bottle(g, .70 + .12 * k, .60, .92, .30, c, 'offwhite') for k, c in enumerate(('green', 'amber', 'green', 'sky'))]; [cup(g, .72 + .13 * k, .30, .92, .035, .08) for k in range(3)]; [bowl(g, x, .0, .92, .085, 'dkwood', 'broth') for x in (-.75, .15)]; stack(g, .95, .10, .92, .05, .16, 'offwhite')
    bench(g, 0, -.62, 0, 2.3, .30, .44); L_.stand(g, (-.7, -.62, .44), math.pi, 'sit', 'adult'); L_.spot(g, 'sit_oden', 'sit', '关东煮的长凳', (.1, -.62, .44), math.pi); L_.stand(g, (.85, -.62, .44), math.pi, 'sit', 'elder'); sign_board(g, 0, 2.42, 1.7, 's_oden', y=-.50, S=B, r=.96, tilt=.0); board(g, 1.21, .60, 1.20, .60, 'm_oden', B, rz=math.pi / 2); [lantern(g, s * 1.34, -.36, 2.08, .19, .46, 'ln_wine' if s < 0 else 'ln_plain', 10) for s in (-1, 1)]; cone_lamp(g, 0, .60, 1.92, .16, 'black', 2.5); gas(g, 1.45, 1.35)
    g.cbox(-1.32, .0, 0, 1.32, 1.3, 2.2); g.cbox(-1.15, -.78, 0, 1.15, -.46, .46); front(g, L_, 'stall_oden', '咕嘟关东煮', -1.55, (0, 1.55), .55); L_.lamp(g, (0, .2, 1.7), '#FFB75E', 6, 'lantern')


# ---------------------------------------------------------------- 18 灯笼摊
def st_lamp(g, L_):
    """一整面灯笼墙，夜里就是一堵光。"""
    S = D('beam_r'); w, h = 3.4, 2.7; [post(g, x, y, 0, h, S, .045) for x in (-w / 2, w / 2) for y in (.35, 1.25)]; g.boxes([[-w / 2 - .1, y - .04, z - .04, w / 2 + .1, y + .04, z + .04] for y, z in ((.35, h), (.35, 1.92), (1.25, h), (1.25, 1.75))], S, 'yYzZxX'); g.boxes([[x - .035, .35, h - .035, x + .035, 1.25, h + .035] for x in (-w / 2, 0, w / 2)], S, 'xXzZ')
    N = ['ln_fu', 'ln_yel', 'ln_market', 'ln_green', 'ln_pink', 'ln_white', 'ln_plain', 'ln_navy']; k = 0
    for x in np.linspace(-1.38, 1.38, 6): lantern(g, x, .35, h - .06, .19 + .03 * (k % 2), .44 + .06 * (k % 2), N[k % 8], 9, tassel=k % 2 == 0); k += 1
    for x in np.linspace(-1.42, 1.42, 6): lantern(g, x, .35, 1.86, .17, .40, N[(k * 3) % 8], 8); k += 1
    for x in np.linspace(-1.2, 1.2, 4): lantern(g, x, 1.25, 2.6, .24, .56, N[(k * 3 + 1) % 8], 8); k += 1
    counter(g, -1.5, 1.5, .30, .85, .70, S=D('warm'), skirt=I('cl_flower')); [umbrella(g, x, .58, .98, .30, c, 8, pole=False, col2=c2) for x, c, c2 in ((-1.05, 'jade', 'offwhite'), (.95, 'coral', 'pink'))]; [g.lathe([(.05, 0), (.06, .10), (.05, .10)], 7, P(c), True, x, .45, .70) for x, c in ((-.45, 'red'), (-.25, 'gold'), (.40, 'navy'))]; g.boxes([[-.12, .40, .70, .24, .66, .73]], P('paper'), 'xXyYZ'); g.tube([(.05, .46, .74), (.20, .60, .78)], .008, 3, P('dkwood')); menu(g, -.1, .12, 'm_lamp', .56, y=.24)
    topsign(g, 0, h + .04, 2.1, 's_lamp', .26, S); g.cbox(-1.75, .25, 0, 1.75, 1.3, 2.4); front(g, L_, 'stall_lamp', '千盏花灯', 0, (1.95, .8), .8, 'elder', cust=[(-1.1, -.75, math.pi, 'stand', 'adult')]); L_.lamp(g, (-.8, .0, 1.9), '#FFB070', 6, 'lantern'); L_.lamp(g, (.9, .0, 1.9), '#FF9C8A', 6, 'lantern')


# ---------------------------------------------------------------- 旧书摊
def st_book(g, L_):
    """旧书摊：靠墙一座木书亭，板门翻下来就是台面，书从地上一直码到檐口。"""
    S, B = D('dark'), D('beam_w'); w, d, h = 3.6, 1.15, 2.35; g.boxes([[-w / 2 + .07, d - .06, 0, w / 2 - .07, d, h], [-w / 2, 0, 0, -w / 2 + .07, d, h], [w / 2 - .07, 0, 0, w / 2, d, h]], S, 'xXyY'); gable(g, -w / 2 - .02, w / 2 + .02, -.05, d + .05, h, 26, ov=.34, os_=.20, col='grey', wood=B, q=1, vent=False); [g.quad(*(p if s > 0 else p[::-1]), S) for s in (-1, 1) for p in [[(s * w / 2, 0, h), (s * w / 2, d, h), (s * w / 2, d / 2, h + .36), (s * w / 2, d / 2, h + .36)]]]
    g.boxes([[-w / 2 + .07, .55, z, w / 2 - .07, d - .06, z + .035] for z in (.70, 1.10, 1.50, 1.90)] + [[x - .02, .562, .712, x + .02, d - .06, h] for x in (-.60, .60)], B, 'yzZxX'); xs = [-w / 2 + .09, -.62, .62, w / 2 - .09]
    for i, z in enumerate((.735, 1.135, 1.535, 1.935)):
        for j in range(3): a, b = xs[j] + (.0 if j == 0 else .01), xs[j + 1] - (.02 if j < 2 else 0); f = g.rng.uniform(.72, 1.); books(g, a + .02, a + .02 + (b - a - .04) * f, .60, z, .27 + .03 * g.rng.random()); f < .86 and bookpile(g, b - .13, .75, z, 3, .17, .22)
    g.bx(-w / 2 + .073, -.62, .62, w / 2 - .073, .52, .68, D('plank'), bev=.012); [post(g, x, -.55, 0, .62, B, .03) for x in (-w / 2 + .13, 0, w / 2 - .13)]
    for k in range(9): x = -1.55 + .388 * k; y = -.36 + .32 * (k % 2); n = f'bk{k % 6}'; ww = .20; hh = ww / aspect(n, 'print'); pz = .68 + bookpile(g, x, y, .68, 1 + int(g.rng.integers(5)), .21, .27, .08); rz = g.rng.uniform(-.15, .15); m = g.at(x, y, pz + .004, rz=rz, rx=-math.pi / 2); m.__enter__(); g.quad((-ww / 2, 0, -hh / 2), (ww / 2, 0, -hh / 2), (ww / 2, 0, hh / 2), (-ww / 2, 0, hh / 2), I(n)); m.__exit__(None, None, None)
    for x, y, q in ((-1.5, -.85, 9), (-1.2, -.92, 5), (1.35, -.88, 11)): bookpile(g, x, y, 0, q, .24, .30, .2)
    crate(g, .75, -.92, 0, .56, .40, .30); books(g, .52, .98, -.98, .10, .28); sign_board(g, 0, h + .22, 1.9, 'book_h', y=-.44, S=B, r=.95); flag(g, 2.08, -.35, 0, 'fl_book', rz=-.2); [cone_lamp(g, x, -.12, 2.02, .15, 'dkgreen', 2.3) for x in (-.9, .9)]; [tag(g, x, -.60, .68, n, .15) for x, n in ((-1.2, 'tag2'), (.3, 'tag5'), (1.3, 'tag10'))]; stool(g, 2.15, .55, 0, .42, .16, 'wood3', 'wood2')
    g.cbox(-w / 2, -.62, 0, w / 2, d, 2.4); g.cbox(-1.7, -1.1, 0, -1.05, -.62, .5); g.cbox(.45, -1.15, 0, 1.55, -.62, .5); L_.spot(g, 'book_stall', 'shop', '旧书摊「缓存」', (-.25, -1.35, 0), math.pi); L_.stand(g, (2.15, .55, .42), 0, 'sit', 'elder'); L_.stand(g, (-.85, -1.35, 0), math.pi, 'stand', 'student'); L_.lamp(g, (-.9, -.3, 1.9), '#FFD49A', 5, 'lantern'); L_.lamp(g, (.9, -.3, 1.9), '#FFD49A', 5, 'lantern')


FN = dict(skewer=st_skewer, tako=st_tako, iron=st_iron, chick=st_chick, syrup=st_syrup, ice=st_ice, tofu=st_tofu, fish=st_fish, sugar=st_sugar, mask=st_mask, potato=st_potato, wheel=st_wheel, haw=st_haw, ring=st_ring, chip=st_chip, oracle=st_oracle, oden=st_oden, lamp=st_lamp, book=st_book)


def place(g, L_, id, x, y, yaw, z=H0):
    n = g.tris()
    with g.yaw(x, y, z, yaw), seeded(g, 'stall_' + id), g.tagged('stall_' + id): FN[id](g, L_)
    return g.tris() - n
