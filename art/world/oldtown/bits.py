"""小物件：凳子、桌子、坛子、蒸笼、锅、价签、旗子、灯串……店铺和摊位共用。局部坐标，正面朝 -Y。"""
import math
from arch import *
from mat import water


def stool(g, x, y, z=0., h=.44, r=.165, col='red', legs='steel2'):
    g.lathe([(r * .92, h - .05), (r, h - .03), (r, h - .01), (r * .9, h)], 8, P(col), True, x, y, z, capt=True); g.disc(x, y, z + h - .05, r * .92, 8, P(col), up=False, ao=.7)
    for a in (.785, 2.356, 3.927, 5.498): c, s = math.cos(a), math.sin(a); g.tube([(x + c * r * .62, y + s * r * .62, z + h - .05), (x + c * r * 1.05, y + s * r * 1.05, z)], .013, 4, P(legs))


def bench(g, x, y, z=0., w=1.4, d=.30, h=.43, rz=0., S=None):
    S = S or D('beam_w')
    with g.at(x, y, z, rz=rz):
        g.bx(-w / 2, -d / 2, h - .05, w / 2, d / 2, h, S, bev=.012)
        for s in (-1, 1): X = s * (w / 2 - .16); g.boxes([[X - .025, -d / 2 + .02, 0, X + .025, -d / 2 + .07, h - .05], [X - .025, d / 2 - .07, 0, X + .025, d / 2 - .02, h - .05], [X - .02, -d / 2 + .05, .12, X + .02, d / 2 - .05, .16]], S, 'xXyYZz')


def table(g, x, y, z=0., w=.8, d=.8, h=.72, rz=0., S=None, top=None):
    S = S or D('beam_w')
    with g.at(x, y, z, rz=rz):
        g.bx(-w / 2, -d / 2, h - .045, w / 2, d / 2, h, top or S, bev=.012); g.boxes([[sx * (w / 2 - .06) - .025, sy * (d / 2 - .06) - .025, 0, sx * (w / 2 - .06) + .025, sy * (d / 2 - .06) + .025, h - .045] for sx in (-1, 1) for sy in (-1, 1)], S, 'xXyY')
        g.boxes([[-w / 2 + .07, sy * (d / 2 - .06) - .012, h - .13, w / 2 - .07, sy * (d / 2 - .06) + .012, h - .045] for sy in (-1, 1)], S, 'yYz')


def counter(g, x0, x1, y0, y1, h, S=None, top=None, z=0., over=.05, skirt=None):
    """柜台：板面外挑，柜身可贴布裙。"""
    S = S or D('warm'); g.bx(x0, y0, z, x1, y1, z + h - .05, S, bev=.01, skip='zZ'); g.bx(x0 - over, y0 - over, z + h - .05, x1 + over, y1 + over * .5, z + h, top or D('beam_l'), bev=.014)
    if skirt: g.quad((x0, y0 - .008, z + .06), (x1, y0 - .008, z + .06), (x1, y0 - .008, z + h - .06), (x0, y0 - .008, z + h - .06), skirt)


def bowl(g, x, y, z, r=.085, col='white', fill=None, n=8):
    g.lathe([(r * .42, 0), (r * .46, r * .12), (r * .85, r * .55), (r, r * .95), (r * .93, r * .95), (r * .80, r * .62)], n, P(col), True, x, y, z)
    if fill: g.disc(x, y, z + r * .78, r * .88, n, P(fill) if isinstance(fill, str) else fill)


def cup(g, x, y, z, r=.04, h=.10, col='white', fill=None): g.cyl(x, y, z, r * .8, h, 7, P(col), r2=r, cap=''); g.disc(x, y, z + h * .88, r * .97, 7, P(fill or 'broth'))


def bottle(g, x, y, z, h=.26, col='green', cap='red', r=None): r = r or h * .15; g.lathe([(r, 0), (r, h * .58), (r * .42, h * .78), (r * .42, h * .95)], 6, P(col), True, x, y, z); g.cyl(x, y, z + h * .95, r * .46, h * .06, 6, P(cap))


def jar(g, x, y, z=0., r=.24, col='clay', lb='lb3', top='red2'):
    """封泥酒坛：红布口，方斗字条。"""
    g.lathe([(r * .55, 0), (r * .86, r * .35), (r, r * .95), (r * .86, r * 1.45), (r * .50, r * 1.75), (r * .50, r * 1.85)], 10, P(col), True, x, y, z); g.lathe([(r * .62, r * 1.72), (r * .60, r * 1.90), (r * .30, r * 2.05), (.001, r * 2.08)], 9, P(top), True, x, y, z)
    if lb: s = r * .46; yy = y - r * 1.04; zz = z + r * .92; g.add([(x, yy, zz - s), (x + s, yy + .012, zz), (x, yy, zz + s), (x - s, yy + .012, zz)], [[0, 1, 2, 3]], I('fu').uv(np.array([[.5, 1, .5, 0]]), np.array([[0, .5, 1, .5]]), np.array([[1.]]), np.array([[1.]]), g.rng), 'M_OT_Print')


def sack(g, x, y, z=0., r=.24, h=.44, col='card', fill='offwhite'):
    g.lathe([(r * .82, 0), (r, h * .22), (r * .98, h * .62), (r * .90, h * .86), (r * 1.02, h), (r * .86, h * 1.02), (r * .80, h * .90)], 9, P(col), True, x, y, z); g.lathe([(r * .82, h * .90), (r * .5, h * .98), (.001, h * 1.05)], 9, P(fill), True, x, y, z)


def basket(g, x, y, z=0., r=.24, h=.18, S=None, fill=None, n=9, br=.055):
    S = S or P('straw'); g.lathe([(r * .74, 0), (r, h), (r * 1.05, h + .015), (r * .94, h + .012), (r * .78, h * .35)], n, S, True, x, y, z); g.disc(x, y, z + h * .5, r * .84, n, P('wood3'), ao=.7)
    if fill: balls(g, x - r * .62, x + r * .62, y - r * .62, y + r * .62, z + h * .5, *(fill if isinstance(fill, tuple) else (fill, br)))


def bucket(g, x, y, z=0., r=.15, h=.28, col='steel', fill=None): g.lathe([(r * .78, 0), (r, h), (r * 1.06, h), (r * .95, h * .98), (r * .86, h * .6)], 9, P(col), True, x, y, z); fill and g.disc(x, y, z + h * .82, r * .93, 9, fill if not isinstance(fill, str) else P(fill))


def tub(g, x, y, z=0., r=.42, h=.26, fill=None, S=None, n=12):
    """木盆：箍了两道铜圈。"""
    S = S or P('tan'); g.lathe([(r * .94, 0), (r, h), (r * .94, h), (r * .90, h * .3)], n, S, True, x, y, z)
    for k in ((.22, .74) if n > 9 else (.5,)): g.lathe([(r * (.94 + .06 * k) + .006, h * k), (r * (.94 + .06 * k) + .010, h * k + .03)], n, P('copper'), True, x, y, z)
    fill is not None and g.disc(x, y, z + h * .8, r * .93, n, fill)


def steamer(g, x, y, z=0., r=.24, n=3, lid=True, h=.13):
    for k in range(n): zz = z + k * h; g.lathe([(r, 0), (r, h - .02), (r * .93, h - .015)], 12, P('straw' if k % 2 else 'tan'), True, x, y, zz); g.lathe([(r * 1.03, h * .30), (r * 1.03, h * .42)], 12, P('wood2'), True, x, y, zz)
    if lid: g.lathe([(r * 1.02, 0), (r * 1.02, .05), (r * .6, .10), (.001, .12)], 12, P('straw'), True, x, y, z + n * h); g.cyl(x, y, z + n * h + .115, .03, .035, 6, P('wood2'))


def pan(g, x, y, z, r=.3, h=.07, col='iron', fill=None, handle=None):
    g.lathe([(r * .82, 0), (r, h), (r * .95, h), (r * .80, h * .25)], 12, P(col), True, x, y, z); g.disc(x, y, z + h * .3, r * .80, 12, fill if fill is not None else P('black'))
    if handle is not None: c, s = math.cos(handle), math.sin(handle); g.tube([(x + c * r * .96, y + s * r * .96, z + h * .8), (x + c * (r + .28), y + s * (r + .28), z + h * 1.3)], .016, 5, P('wood2'), cap=True)


def cookpot(g, x, y, z, r=.25, h=.34, col='steel', fill='broth', lid=False):
    g.lathe([(r * .96, 0), (r, .03), (r, h), (r * 1.05, h + .012), (r * .94, h + .006), (r * .94, h * .6)], 12, P(col), True, x, y, z); g.disc(x, y, z + h * .86, r * .95, 12, P(fill) if isinstance(fill, str) else fill)
    for s in (-1, 1): g.tube([(x + s * r, y - .06, z + h * .78), (x + s * (r + .06), y - .05, z + h * .80), (x + s * (r + .06), y + .05, z + h * .80), (x + s * r, y + .06, z + h * .78)], .011, 4, P('steel2'))
    if lid: g.lathe([(r * 1.04, 0), (r * .8, .05), (.001, .08)], 12, P(col), True, x, y, z + h + .01); g.cyl(x, y, z + h + .085, .035, .03, 6, P('black'))


def stove(g, x, y, z=0., w=.5, d=.5, h=.26, flame=True):
    g.bx(x - w / 2, y - d / 2, z, x + w / 2, y + d / 2, z + h, P('steel'), bev=.015, skip='z'); g.cyl(x, y, z + h, min(w, d) * .34, .03, 8, P('iron')); g.boxes([[x - .10 + k * .16, y - d / 2 - .03, z + h * .45, x - .05 + k * .16, y - d / 2, z + h * .45 + .05] for k in range(2)], P('black'), 'yxXzZ')
    if flame: g.lathe([(min(w, d) * .30, h + .032), (min(w, d) * .26, h + .055)], 8, L('ember'), True, x, y, z, rnd=.95)


def gas(g, x, y, z=0., col='steel2'): g.lathe([(.15, 0), (.16, .04), (.16, .46), (.10, .56), (.05, .58)], 9, P(col), True, x, y, z); g.cyl(x, y, z + .58, .03, .06, 6, P('brass')); g.lathe([(.10, .58), (.10, .68)], 8, P(col), True, x, y, z); g.lathe([(.165, .20), (.165, .27)], 9, P('red'), True, x, y, z)


def tag(g, x, y, z, name, w=.17, rz=0., tilt=-.28, pole=.0):
    """价签：立在货前，略后仰。"""
    h = w / aspect(name, 'print')
    with g.at(x, y, z + pole, rz=rz, rx=tilt): g.quad((-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, 0, h), (-w / 2, 0, h), I(name)); g.quad((w / 2, .006, 0), (-w / 2, .006, 0), (-w / 2, .006, h), (w / 2, .006, h), P('offwhite'))
    if pole: g.tube([(x, y + .004, z), (x, y + .004, z + pole + .02)], .006, 3, P('steel2'))


def board(g, x, y, z, w, name, S=None, rz=0., tilt=0., kind='print', legs=0., t=.03, r=.9):
    """带框的牌子（菜单、海报、告示）。z 为底边。"""
    h = w / aspect(name, kind); S = S or D('beam_w'); N = I(name) if kind == 'print' else SG(name)
    with g.at(x, y, z, rz=rz, rx=tilt):
        g.boxes([[-w / 2 - .025, 0, -.025, w / 2 + .025, t, h + .025]], S, 'xXzZyY'); g.quad((-w / 2, -.007, 0), (w / 2, -.007, 0), (w / 2, -.007, h), (-w / 2, -.007, h), N, rnd=r)
        if legs: g.boxes([[s * (w / 2 - .03) - .018, .004, -legs, s * (w / 2 - .03) + .018, t - .004, 0] for s in (-1, 1)], S, 'xXyY')
    return h


def poster(g, x, z, name, w=.42, y=-.006, rz=0., kind='print'): h = w / aspect(name, kind); N = I(name) if kind == 'print' else SG(name); g.quad((x - w / 2, y, z), (x + w / 2, y, z), (x + w / 2, y, z + h), (x - w / 2, y, z + h), N, rnd=.9)


def flag(g, x, y, z=0., name='fl_market', w=.44, h=None, rz=0., pole=2.5, base=True):
    """竖旗：杆、横担、布面随风。"""
    h = h or w / aspect(name, 'print')
    with g.at(x, y, z, rz=rz):
        g.tube([(0, 0, 0), (0, 0, pole)], .014, 5, P('offwhite'), cap=True); g.tube([(0, 0, pole - .06), (w + .02, 0, pole - .06)], .009, 4, P('offwhite')); ph = g.rng.random() * 6
        g.sheet(lambda u, v: (.02 + w * u, .05 * math.sin(v * 5 + ph + u) * u, pole - .08 - h * (1 - v)), 2, 5, I(name), lambda u, v: u * .8, W=1, H=1, two=.012)
        if base: g.lathe([(.17, 0), (.18, .05), (.10, .11), (.03, .12)], 9, P('grey3'), True)


def umbrella(g, x, y, z, r=.5, col='coral', n=10, rx=0., ry=0., pole=True, col2=None):
    """油纸伞，撑开。z 为伞尖。"""
    with g.at(x, y, z, rx=rx, ry=ry):
        a = np.arange(n) * TAU / n; h = r * .42; rim_ = np.stack([np.cos(a) * r, np.sin(a) * r, np.full(n, -h)], 1); mid = np.stack([np.cos(a) * r * .55, np.sin(a) * r * .55, np.full(n, -h * .42)], 1); V = np.vstack([[[0, 0, 0]], mid, rim_]); C, C2 = P(col), P(col2 or col)
        for k in range(n):
            j = (k + 1) % n; S = C if k % 2 else C2
            for f in ([[0, 1 + k, 1 + j]], [[1 + k, 1 + n + k, 1 + n + j], [1 + k, 1 + n + j, 1 + j]]): f = np.array(f); uv = S.uv(np.zeros((len(f), 3)), np.array([[.9, .3, .3]] * len(f)), np.ones((len(f), 1)), np.ones((len(f), 1)), g.rng); g.add(V, f, uv, S.mat, False, 1.); g.add(V - [0, 0, .008], f[:, ::-1], uv, S.mat, False, .78)
        g.cyl(0, 0, -.01, .025, .06, 6, P('wood2'))
        if pole: g.tube([(0, 0, -.01), (0, 0, -r * 1.55)], .011, 4, P('wood2')); g.tube([(0, 0, -r * 1.55), (.05, 0, -r * 1.66)], .013, 4, P('dkwood'))


def crt(g, x, y, z, s=.5, scr='crt0', col='offwhite', rz=0.):
    """老显像管电视/显示器。"""
    with g.at(x, y, z, rz=rz):
        w, h, d = s, s * .80, s * .72; g.bx(-w / 2, -d * .45, .04, w / 2, 0, h, P(col), bev=.022); g.add([(-w * .40, 0, .08), (w * .40, 0, .08), (w * .40, 0, h * .92), (-w * .40, 0, h * .92), (-w * .22, d * .55, .14), (w * .22, d * .55, .14), (w * .22, d * .55, h * .72), (-w * .22, d * .55, h * .72)], [[5, 4, 7, 6], [1, 5, 6, 2], [4, 0, 3, 7], [3, 2, 6, 7]], np.full((8, 2), 0) + [P(col).u, P(col).v0 + .01], 'M_OT_Paint')
        S = I(scr); g.quad((-w * .41, -d * .45 - .006, h * .20), (w * .41, -d * .45 - .006, h * .20), (w * .41, -d * .45 - .006, h * .92), (-w * .41, -d * .45 - .006, h * .92), S, rnd=.9); g.boxes([[w * (.10 + .10 * k), -d * .45 - .012, h * .09, w * (.10 + .10 * k) + .03, -d * .45, h * .09 + .025] for k in range(3)], P('dark'), 'y'); g.boxes([[-w * .3, -d * .3, 0, -w * .2, -.05, .04], [w * .2, -d * .3, 0, w * .3, -.05, .04]], P('dark'), 'xXyY')


def wirebulbs(g, a, b, n=7, sag=.25, cols=('bulb',), r=.04, wire=True):
    """两点之间一串灯泡。"""
    a, b = np.array(a, float), np.array(b, float); f = lambda t: a + (b - a) * t - np.array([0, 0, sag * 4 * t * (1 - t)])
    if wire: g.tube([f(t) for t in np.linspace(0, 1, 7)], .007, 3, P('black'))
    for k in range(n): p = f((k + .5) / n); g.cyl(p[0], p[1], p[2] - .05, .018, .05, 5, P('black'), cap=''); g.lathe([(.001, -r * 2), (r * .8, -r * 1.55), (r, -r * .9), (r * .5, 0)], 6, L(cols[k % len(cols)]), True, p[0], p[1], p[2] - .04, rnd=.95)


def books(g, x0, x1, y, z, h=.22, rnd=None, sp=None):
    """一排立着的书。"""
    n = sp if sp is not None else int(g.rng.integers(4)); S = I(f'sp{n}'); a = 7.35; w = x1 - x0; k = max(1, int(round(w / (h * a)))); d = .15
    for i in range(k): xa, xb = x0 + w * i / k, x0 + w * (i + 1) / k; f = min(1, (xb - xa) / (h * a)); g.quad((xa, y, z), (xb, y, z), (xb, y, z + h * .94), (xa, y, z + h * .94), S.sub(0, 0, f, .94))
    g.quad((x0, y, z + h * .86), (x1, y, z + h * .86), (x1, y + d, z + h * .86), (x0, y + d, z + h * .86), P('paper'), ao=.9); g.quad((x1, y, z), (x1, y + d, z), (x1, y + d, z + h * .86), (x1, y, z + h * .86), P('crimson')); g.quad((x0, y + d, z), (x0, y, z), (x0, y, z + h * .86), (x0, y + d, z + h * .86), P('navy'))


def bookpile(g, x, y, z, n=5, w=.2, d=.27, rz=0.):
    cs = ['crimson', 'navy', 'dkgreen', 'mustard', 'plum', 'teal', 'offwhite', 'terra']; h = 0
    for k in range(n):
        t = .025 + .025 * g.rng.random(); s = .85 + .2 * g.rng.random()
        with g.at(x, y, z + h, rz=rz + g.rng.uniform(-.25, .25)): c = P(cs[int(g.rng.integers(len(cs)))]); g.boxes([[-w / 2 * s, -d / 2 * s, 0, w / 2 * s, d / 2 * s, t]], c, 'Zxy'); g.boxes([[-w / 2 * s + .006, -d / 2 * s + .006, .004, w / 2 * s, d / 2 * s, t - .004]], P('paper'), 'XY')
        h += t
    return h


def fancoil(g, x, y, z, r=.2, rz=0.):
    """落地小风扇（扇叶不动）。"""
    with g.at(x, y, z, rz=rz): g.cyl(0, 0, 0, r * .6, .03, 8, P('mint')); g.tube([(0, 0, .03), (0, 0, r * 1.5)], .015, 5, P('mint'))
