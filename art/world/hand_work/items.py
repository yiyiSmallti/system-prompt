"""33 件家什的建模，贴图块就画在用它的那件旁边。

坐标照参照那套：z 朝上、正面朝 -y，进 Unity 是 (-x, z, -y)，所以 Unity 的 +x 在这里是 -x。原点就是手握的地方，不要挪。
hold 是放到三个人手里试出来的拿法（掌心坐标，见 art/motions/k/clip.py 的 Held）；fingers 是比现成手型更贴的手指弯度。
"""
from parts import *
import paint
from paint import art, mix, ramp, rgb, shift
from PIL import Image

KNOT = {'lot_box': '绳结'}          # 验收时放行的：故意自交的、故意悬空的
FLOAT = {'crystal_ball': '玻璃球里的星云', 'dripper_set': '玻璃壶里的咖啡'}

# ---------------------------------------------------------------- 图集

paint.PAL.update(matcha=('#B4D88C', 'G'), knot=('#F0697A', 'R'))          # 团子的浅绿、包袱布的底色
paint.REG = {n: paint.REG[n] for n in ('rope_red', 'rope_straw')}
art.__globals__['REG'] = paint.REG
COLORS = '''white white! paper grey1 navy! navy2 navy2! ink black red red! crimson crimson! vermil! coral! knot! pink pink! sky sky! blue! mint! leaf forest matcha! teal! yellow! butter amber caramel brown chestnut! tan sand kraft wood crust
 steel iron darksteel gold brass copper'''.split()
CELLS = [c for c in paint.cells() if c[0] in COLORS]
GLOWS = [(n,) for n in ('g_white', 'g_warm', 'g_gold')]
ROW = 30


def bars(c, stops):
    """一格一条竖着的渐变，下深上亮，头尾各留一截平的防串色。"""
    k = c.k
    t = np.clip((1 - (np.arange(paint.CH * k) + .5) / (paint.CH * k) - .09) / .82, 0, 1)
    A = np.zeros((c.h * k, c.w * k, 3), np.uint8)
    for i, st in enumerate(stops):
        q = np.stack([np.interp(t, [a for a, _ in st], [rgb(b)[j] for _, b in st]) for j in range(3)], -1)
        x, y = i % ROW * paint.CW * k, i // ROW * paint.CH * k
        A[y:y + paint.CH * k, x:x + paint.CW * k] = np.clip(np.round(q), 0, 255)[:, None]
    c.im = Image.fromarray(A)


art('_palette', paint.CW * ROW, paint.CH * -(-len(CELLS) // ROW), 'paint')(lambda c: bars(c, [ramp(col, f, g > .5) for _, col, f, g, _ in CELLS]))
art('_glows', paint.CW * len(GLOWS), paint.CH, 'glow')(lambda c: bars(c, [[(0, shift(q, .02, .22, -.10)), (.5, q), (1, mix(q, '#FFFFFF', .72))] for q in (paint.GLOW[n] for n, in GLOWS)]))


@art('woodl', 256, 64, 'paint')
def _(c):
    paint.grain(c, '#EBC38B', '#CF9A60', '#F9DFB4', 3, 9)


@art('woodd', 256, 64, 'paint')
def _(c):
    paint.grain(c, '#9C6544', '#75452F', '#BE8863', 5, 9)


@art('bamboo', 64, 192, 'paint')
def _(c):       # 一节竹子：两头深，挨着节有一圈白粉
    c.grad(0, 0, 64, 192, [(0, '#C2A654'), (.10, '#DDC577'), (.45, '#EDDA98'), (.88, '#DCC375'), (1, '#BC9E50')])
    q = np.random.default_rng(4)
    for _ in range(11):
        x, y, L, s = q.uniform(0, 64), q.uniform(0, 130), q.uniform(50, 130), q.choice(['#B9983F', '#FAF0C4'])
        c.glaze(lambda l: l.line([(x, y), (x + q.uniform(-1, 1), y + L)], s, q.uniform(1.2, 2.6)), .42)
    c.glaze(lambda l: l.rect(0, 0, 64, 8, '#FFF8E2'), .65)


# ---------------------------------------------------------------- 公用零件

def hold(hand, at, turn, grip, *fingers):
    """推荐拿法。grip 是最接近的现成手型；fingers 照 Grip 的次序，不写的张开算 0。"""
    d = dict(hand=hand, at=list(at), turn=list(turn), grip=grip)
    return {**d, 'fingers': [*fingers, 0][:7]} if fingers else d


def rows(p, tag, cuts):
    """贴图沿 z 按 cuts 分段，每段铺满一次。"""
    cuts = np.asarray(cuts, float)
    for i, t in enumerate(p.T):
        if t == tag:
            z = p.V[list(p.F[i]), 2]
            k = int(np.clip(np.searchsorted(cuts, z.mean()) - 1, 0, len(cuts) - 2))
            p.UV[i] = [(u, (v - cuts[k]) / (cuts[k + 1] - cuts[k])) for (u, _), v in zip(p.UV[i], z)]
    return p


def bamboo(r0, r1, z0, z1, nodes, n=10):
    """竹杆：沿 z，每节中间略收，节上鼓一圈，上口看得见是空心的。"""
    R = lambda z: r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    cut = [z0, *nodes, z1]
    prof = [(0, z0, 'bot')]
    for a, b in zip(cut, cut[1:]):
        prof += [(R(a) * 1.03, a + .0025, 'side'), (R(a) * .97, a + (b - a) * .3, 'side'), (R(b) * .97, b - (b - a) * .3, 'side')]
        prof += [(R(b) * 1.03, b - .0025, 'node'), (R(b) * 1.15, b, 'node')] if b < z1 else [(R(b), b, 'cut'), (R(b) * .72, b, 'in'), (R(b) * .66, b - .012, 'in'), (0, b - .012)]
    return rows(lathe(prof, n, 50), 'side', cut).col(X('bamboo'), node=C('tan', .2, .5, by='k'), cut=C('sand', .8, by='k'), bot=C('brown'), **{'in': C('brown', 0, .3)})


def hoop(r, z, ry=None, n=12):
    """水平的椭圆圈的点，给绳子、箍用。"""
    return np.c_[circle(r, n, ry), np.full(n, float(z))]


def dip(g, phi, R, y, z):
    """开口朝 +z 的碗放倒：开口朝前（-y），再往柄那边仰 phi-90 度；口沿（半径 R）靠柄的那点落在 (0, y, z)。"""
    return g.rx(phi).mv(0, y + R * math.cos(rad(phi)), z + R * math.sin(rad(phi)))


def disc(p, tag, r):
    """圆面贴图：把半径 r 的圆铺满整块区域。"""
    return planar(p, [tag], ((1, 0, 0), (0, 1, 0)), rect=(-r, -r, r, r))


def dee(P, w, d, n=3, m=8):
    """杯壶的把手：过点的弯条，在 xz 平面里。w 是沿 y 的半宽，d 是厚的一半。"""
    return sweep(circle(1, m), catmull([(x, 0, z) for x, z in P], n, False), scale=d, sy=w, up=(0, 1, 0), ang=60)


# ---------------------------------------------------------------- 竹扫帚

@art('twig', 256, 96, 'paint')
def _(c):       # 扫帚头里层：一根根细枝，扎口处深
    c.rect(0, 0, 256, 96, '#94663F')
    q = np.random.default_rng(9)
    for i in range(130):
        x, d = q.uniform(-4, 260), q.uniform(-5, 5)
        c.brush([(x, -6), (x + d * .2, 36), (x + d, 102)], q.choice(['#A9784C', '#C4945C', '#DDB67C', '#F0D3A0', '#7F5538'], p=[.24, .30, .24, .12, .10]), q.uniform(1.6, 3.0), tip=.02)
    c.glaze(lambda l: l.rect(0, 0, 256, 13, '#4F2F2B'), .35, 5)


@item('broom_bamboo', '竹扫帚', collider='none', yaw=20, pitch=12, pose=(('y', 38),), frac=.90, hold=hold('R', (0, -.026, .0155), (0, 0, 82), 'FIST', .78, .82, .79, .73, 1, 1))
def _():
    g = Grp()
    q = np.random.default_rng(8)
    g += bamboo(.0122, .0100, -.660, .320, (-.545, -.330, -.105, .105))

    def ring(z, a, b, k=0, u=0):          # 里层打成一圈褶：隔一个点往里收 k 成，往上提 u
        V = hoop(a, z, b, 16)
        V[1::2] = V[1::2] * [1 - k, 1 - k, 1] + [0, 0, u]
        return V
    lv = [ring(-.880, .046, .026), ring(-.960, .090, .054, .14, .055), ring(-.840, .070, .046, .12), ring(-.725, .045, .034, .06), ring(-.632, .0225, .0205), ring(-.575, .0152, .0152)]
    g += skin(lv, ['in'] + ['side'] * 4).smooth(30).col(X('twig'), **{'in': C('brown', 0, .2)}, bot=C('brown', 0, .1), top=C('brown', .3)).opt(ao=.5)
    # 一根根竹枝：从扎口散开，梢头长短不齐
    N = 28
    for k in range(N):
        a = k / N * TAU + q.uniform(-.07, .07)
        d = np.array([math.cos(a), math.sin(a)])
        e = np.array([d[0] * q.uniform(.104, .138), d[1] * q.uniform(.058, .078), -1.030 + (0 if k == 7 else .075 * q.uniform(0, 1) ** 1.4)])
        P = [(*d * .0160, -.572 + q.uniform(-.006, .006)), (*d * [.0250, .0228], -.632), (e[0] * .66, e[1] * .72, -.800), e]
        P = resample(catmull(P, 3, False), 5)
        nm = ('caramel', 'crust', 'sand', 'tan')[q.choice(4, p=[.28, .12, .26, .34])]
        g += tube(P, q.uniform(.0030, .0038), 4, scale=[.9, 1, 1, .8, .3]).col(C(nm, 1, .45)).opt(ao=.35)
        if k % 3 != 2:            # 梢上的小杈
            t = q.uniform(.2, .9)
            o = P[2] * (1 - t) + P[3] * t
            w = o + np.array([*(d * [.026, .020] + q.uniform(-.018, .018, 2)), -q.uniform(.075, .115)])
            w[2] = max(w[2], -1.026)
            g += tube([o, w], .0020, 3, scale=[1, .3]).col(C(nm, 1, .5)).opt(ao=.35)
    for z, a, b in ((-.594, .0208, .0204), (-.6035, .0218, .0212), (-.690, .0420, .0340), (-.6995, .0440, .0352)):
        g += cord(hoop(a, z, b), .0034, 'rope_red', 4, 4, 16, True).opt(ao=.3)
    return g


@item('broom_lying', '倒在地上的竹扫帚', collider='none', yaw=30, pitch=34, frac=.92, hold=ITEMS['broom_bamboo']['hold'])
def _():
    """同一把扫帚放平：扁的那面贴地，杆头也落在地上。原点在地面、水平居中，杆头朝前。"""
    best = None
    for t in np.arange(-6, 6.1, .25):
        g = ground(ITEMS['broom_bamboo']['fn']().rx(90 + t))
        tip = min(p.V[p.V[:, 1] < g.lo[1] + .25][:, 2].min() for p in g if (p.V[:, 1] < g.lo[1] + .25).any())
        gap = tip + min(p.V[p.V[:, 1] > g.hi[1] - .35][:, 2].min() for p in g if (p.V[:, 1] > g.hi[1] - .35).any())
        if best is None or gap < best[0]:
            best = gap, g
    return center(best[1])


# ---------------------------------------------------------------- 捞面漏勺

@art('basket', 256, 128, 'paint')
def _(c):       # 网壁：上半截透出里面的阴影，下半截透出面的黄
    c.grad(0, 0, 256, 128, [(0, '#8A93B8'), (.36, '#A5AECB'), (.43, '#EDBF5C'), (.75, '#F6D27C'), (1, '#CF9440')])
    for w, s, o in ((4.2, '#6A7399', .8), (2.8, '#DCE4F4', 0)):
        for x in range(0, 257, 8):
            c.line([(x + o, -4), (x + o, 132)], s, w, cap=False)
        for y in range(4, 128, 8):
            c.line([(-4, y + o), (260, y + o)], s, w, cap=False)


@art('noodle', 128, 128, 'paint')
def _(c):
    c.rect(0, 0, 128, 128, '#D9A146')
    q = np.random.default_rng(12)
    for _ in range(46):
        o, t = q.uniform(0, 128, 2), q.uniform(0, 6.28)
        P = [o + s * 26 * np.array([math.cos(t + s * .5), math.sin(t + s * .5)]) for s in (-1.4, -.6, .3, 1.3)]
        c.curve([p + [1.2, 1.8] for p in P], '#C0842F', 7.4).curve(P, q.choice(['#F6D488', '#FBE4AC', '#F0C76C']), 6.2)


@item('noodle_strainer', '捞面漏勺', collider='none', yaw=-60, pitch=30, pose=(('x', -104),), frac=.86, hold=hold('L', (0, -.026, .0155), (82, 90, 0), 'FIST', .78, .82, .80, .73, 1, 1))
def _():
    g = Grp()
    b = Grp()          # 网兜：开口朝上做，最后放倒
    R = .0600
    q = np.random.default_rng(8)
    p = lathe([(0, -.1080, 'base'), (.0300, -.1080, 'side'), (.0440, -.0990, 'side'), (.0505, -.0760, 'side'), (.0565, -.0360, 'side'), (R, 0, 'lip'), (R - .0018, .0004, 'in'), (.0548, -.0350, 'in'), (.0505, -.0560, 'in'), (0, -.0560)], 18, 60)
    b += rewrap(rows(rows(p, 'side', (-.108, 0)), 'in', (-.108, 0)), 'side', 2).col(X('basket'), base=C('iron', .4, by='k'), lip=M('steel'), **{'in': C('grey1', .1, .8)})
    b += torus(R - .0008, .0030, 22, 5).col(M('steel'))
    b += tube(hoop(.0478, -.0900, n=18), .0018, 3, True).col(M('steel'))
    for k in range(6):
        a = k / 6 * TAU + .26
        b += tube([(r * math.cos(a), r * math.sin(a), z) for r, z in ((.0612, -.002), (.0578, -.036), (.0518, -.076), (.0452, -.0995), (.0300, -.1094))], .0017, 3).col(M('steel'))
    # 半碗面：鼓起来的一团，上面盘着几根，还有两根挂在外面
    top = lambda x, y: np.interp(np.hypot(x, y), [0, .020, .040, .053], [-.0120, -.0150, -.0250, -.0420])
    b += disc(lathe([(0, -.0460, 'bot'), (.0536, -.0460, 'top'), (.0532, -.0420, 'top'), (.0400, -.0255, 'top'), (.0200, -.0155, 'top'), (0, -.0125)], 16, 80, planar_tags=()), 'top', .054).col(X('noodle'), bot=C('amber', .2)).opt(ao=.35)
    for k in range(10):
        a, o = k * 2.4 + q.uniform(-.3, .3), q.uniform(-.034, .034)
        t = np.linspace(-1, 1, 7)
        s, w = t * math.sqrt(.050 ** 2 - o ** 2), o + .006 * np.sin(t * 4 + k)
        x, y = s * math.cos(a) - w * math.sin(a), s * math.sin(a) + w * math.cos(a)
        b += tube(np.stack([x, y, top(x, y) + .0022 + .0022 * (k % 3) - .010 * np.abs(t) ** 6], 1), .0033, 4).col(C(('butter', 'yellow!')[k % 4 == 2], .45, 1)).opt(ao=.35)
    for a, L in ((-52, .048), (74, .034)):
        d = np.array([math.cos(rad(a)), math.sin(rad(a))])
        P = catmull([(*d * .034, -.030), (*d * .050, -.012), (*d * .0618, .0052), (*d * .0668, -.010), (*d * .0640, -L)], 2, False)
        b += tube(P, .0027, 5, round_ends=False).col(C('butter', .3, .95))
    z1 = .239
    g += dip(b, 118, R, .0030, z1)
    # 柄：两根钢丝并进木把里
    for s in (-1, 1):
        g += tube(catmull([(s * .0052, 0, .050), (s * .0058, 0, .120), (s * .0105, .0020, .190), (s * .0200, .0010, z1 + .0010), (s * .0290, -.0050, z1 + .0100)], 2, False), .0025, 5).col(M('steel'))
    g += sweep(rrect(.0030, .0060, .0010, 1), [(-.0105, .0024, .186), (0, .0030, .186), (.0105, .0024, .186)], up=(0, 1, 0)).col(M('steel'))
    g += lathe(fillet([(0, -.068, 0, 'bot'), (.0098, -.068, .003, 'side'), (.0112, -.050, .01), (.0100, -.002, .02), (.0108, .042, .01), (.0096, .056, .002), (0, .056)], 1), 12, 50).col(X('woodl', rot=1), bot=C('wood', .3))
    g += lathe(fillet([(0, .046, 0, 'bot'), (.0112, .046, 0), (.0104, .064, .002), (0, .0645)], 1), 12).col(M('steel'))
    g += torus(.0050, .0014, 12, 5).rx(90).mv(0, 0, -.0716).col(M('steel'))
    return g


# ---------------------------------------------------------------- 做菜的长筷子

@item('cook_chopsticks', '做菜的长筷子', collider='none', yaw=14, pitch=22, pose=(('x', 34), ('y', 32)), frac=.88, hold=hold('R', (-.008, .020, .051), (-53, -162, 20), 'PEN', .53, .38, .50, .72, .5, .9))
def _():
    g = Grp()
    for s in (-1, 1):          # 筷尖在上：手里拿着的样子，尖上张开两厘米多
        a, e = np.array([s * .0058, 0, -.130]), np.array([s * .0125, 0, .200])
        P = lambda *t: np.array([a + (e - a) * k for k in t])
        g += tube(P(.02, .30, .62, .90, .985, 1), 1, 8, scale=[.0041, .0040, .0034, .0024, .0019, .0011]).col(X('bamboo', box=(0, .1, 1, .8)), cap0=C('wood'), cap1=C('sand', .8))
        g += tube(P(0, .008, .165, .17), 1, 8, scale=[.0036, .0046, .0045, .0040]).col(C('crimson!', .25, .95))
        g += tube(P(.170, .174, .184, .188), 1, 8, scale=[.0040, .0046, .0046, .0040]).col(M('gold'))
        g += tube(P(.200, .203, .208, .211), 1, 8, scale=[.0040, .0045, .0045, .0040]).col(M('gold'))
    # 连着两根的棉线
    g += tube(catmull([(-.0060, -.0036, -.118), (-.0052, -.0060, -.130), (0, -.0040, -.150), (.0052, -.0060, -.130), (.0060, -.0036, -.118)], 3, False), .0011, 5).col(C('red', .4, .9))
    return g


# ---------------------------------------------------------------- 汤勺、锅铲

@item('ladle_soup', '汤勺', collider='none', yaw=-54, pitch=30, pose=(('x', -104),), frac=.86, hold=hold('R', (0, -.026, .0145), (82, -90, 0), 'FIST', .80, .83, .80, .77, 1, 1))
def _():
    g = Grp()
    R, z1 = .0450, .205
    b = lathe([(0, -.0345), (.0140, -.0335), (.0265, -.0285), (.0365, -.0190), (.0428, -.0075), (R, 0, 'rim'), (.0436, .0004, 'in'), (.0414, -.0070, 'in'), (.0352, -.0178, 'in'), (.0255, -.0268, 'in'), (.0135, -.0317, 'in'), (0, -.0326)], 26, 75)
    g += dip(grp(b.col(M('steel'), rim=C('white', .9, by='k'), **{'in': C('steel', .12, .84)})), 130, R, .0035, z1)
    # 勺柄：贴着碗壁往上，越往下越厚
    P = catmull([(0, .0140, z1 + .0188), (0, .0098, z1 + .0070), (0, .0052, z1 - .008), (0, .0022, z1 - .040), (0, 0, .110), (0, 0, .040)][::-1], 3, False)
    t = np.linspace(0, 1, len(P))
    g += sweep(circle(1, 10), P, scale=np.interp(t, [0, .35, .62, .82, 1], [.0072, .0052, .0062, .0086, .0060]), sy=np.interp(t, [0, .35, .62, 1], [.0050, .0032, .0022, .0014]), up=(0, -1, 0), ang=60).col(M('steel'))
    H = np.array([(0, 0, z) for z in (-.0800, -.0780, -.068, -.045, 0, .040, .0540, .0560)])
    g += sweep(circle(1, 12), H, scale=[.0060, .0088, .0104, .0100, .0092, .0098, .0086, .0062], sy=[.0055, .0080, .0094, .0090, .0083, .0086, .0074, .0050], up=(0, -1, 0), ang=60).col(C('navy!', .2, .95))
    for z in (-.0640, .0440):
        g += lathe([(.0060, z - .0030), (.0110, z - .0022), (.0110, z + .0022), (.0060, z + .0030)], 14).sc(1, .90, 1).col(C('coral!', .5, .9))
    g += tube(catmull([(-.0030, 0, -.077), (-.0072, 0, -.088), (0, 0, -.0980), (.0072, 0, -.088), (.0030, 0, -.077)], 4, False), .0018, 6).col(M('steel'))
    return g


@item('spatula', '锅铲', collider='none', yaw=56, pitch=34, pose=(('x', -96),), frac=.86, hold=hold('R', (0, -.026, .0155), (82, -90, 0), 'FIST', .78, .82, .78, .73, 1, 1))
def _():
    g = Grp()
    P = roundpoly([(-.0100, .1360), (.0100, .1360), (.0300, .1500), (.0400, .1740), (.0430, .2560), (-.0430, .2560), (-.0400, .1740), (-.0300, .1500)], [.004, .004, .014, .02, .010, .010, .02, .014], 3)
    b = prism(P, .0024, .0008, 1, holes=[rrect(.0070, h, .0034, 2) + [x, .2130] for x, h in ((-.0205, .044), (0, .056), (.0205, .044))])
    b = b.rx(90).col(C('steel', .45, .85), bot=C('steel', .35, .75), bev=C('white', .9, by='k'), hole=C('iron', .5, by='k'))
    b.warp(lambda V: np.c_[V[:, 0], V[:, 1] - .0075 * (np.abs(V[:, 0]) / .043) ** 3 - .0030 * np.clip((V[:, 2] - .2) / .05, 0, 2) ** 2, V[:, 2]])
    g += b.rx(17, (0, 0, .136)).mv(0, .0024, 0)
    P = catmull([(0, 0, .030), (0, 0, .070), (0, .0040, .108), (0, .0036, .138), (0, -.0018, .160)], 4, False)
    t = np.linspace(0, 1, len(P))
    g += sweep(circle(1, 8), P, scale=np.interp(t, [0, .5, .85, 1], [.0050, .0046, .0085, .0060]), sy=np.interp(t, [0, .5, .85, 1], [.0044, .0036, .0024, .0010]), up=(0, -1, 0), ang=60).col(M('steel'))
    g += lathe(fillet([(0, -.0880, 0, 'bot'), (.0100, -.0880, .003, 'side'), (.0122, -.0680, .012), (.0100, -.0020, .03), (.0110, .0340, .012), (.0094, .0480, .002), (0, .0480)], 1), 12, 50).col(X('woodd', rot=1), bot=C('brown', .3))
    g += lathe(fillet([(0, .0400, 0, 'bot'), (.0112, .0400, 0), (.0098, .0560, .002), (0, .0565)], 1), 12).col(M('copper'))
    g += cord(catmull([(0, -.0114, -.0740), (0, -.0150, -.0860), (.0030, -.0060, -.1080), (0, .0060, -.1120), (-.0030, .0130, -.0980), (0, .0114, -.0740)], 3, False), .0015, 'rope_red', 5, 4, 16)
    return g


# ---------------------------------------------------------------- 手冲细口壶、滤杯

@item('kettle_drip', '手冲细口壶', collider='none', yaw=-62, pitch=17, hold=hold('R', (0, -.026, .0145), (-84, 90, 0), 'FIST', .80, .82, .80, .77, 1, 1))
def _():
    b = Grp()          # 先以壶身的轴线为原点，最后把把手挪到原点
    b += lathe(fillet([(0, -.080, 0, 'bot'), (.0600, -.080, .003, 'side'), (.0690, -.074, .006), (.0650, -.046, .03), (.0480, .012, .03), (.0455, .0275, .0016, 'top'), (0, .0275)], 2), 26).col(C('black', .1, .82), bot=C('ink'), top=C('ink', .6, by='k'))
    b += lathe([(.0684, -.0735, 'side'), (.0704, -.0728), (.0700, -.0672), (.0676, -.0662)], 26).col(M('copper'))
    b += lathe(fillet([(0, .0268, 0, 'bot'), (.0432, .0268, 0), (.0436, .0318, .0018), (.0200, .0352, .006), (0, .0358)], 1), 24).col(C('black', .3, .95))
    b += lathe(fillet([(0, .034, 0, 'bot'), (.0062, .034, 0), (.0056, .0405, .002), (.0112, .0445, .003), (.0106, .0545, .004), (0, .0560)], 2), 12).col(X('woodl'), bot=C('wood'))
    # 细长的壶嘴：从壶底出来，绕一个弯
    S = catmull([(0, -.052, -.055), (0, -.080, -.051), (0, -.100, -.032), (0, -.1055, -.004), (0, -.110, .024), (0, -.124, .044), (0, -.146, .049), (0, -.160, .044)], 3, False)
    b += tube(S, .0118, 8, scale=np.interp(np.linspace(0, 1, len(S)), [0, .18, .5, 1], [1, .92, .64, .50]), up=(1, 0, 0)).col(C('black', .15, .95), cap1=C('ink', 0, .1))
    b += tube(S[-3:-1], .0070, 8, up=(1, 0, 0)).col(M('copper'))
    # 把手：上面一段金属臂连到壶肩，下面是木头
    y = .1130
    b += sweep(rrect(.0150, .0062, .0026, 2), catmull([(0, .040, .006), (0, .062, .031), (0, .088, .046), (0, y - .004, .0485), (0, y, .040)], 3, False), up=(1, 0, 0), roll=90).col(C('black', .2, .95))
    H = catmull([(0, y, .045), (0, y + .0008, .015), (0, y + .0022, -.018), (0, y + .0060, -.055)], 3, False)
    k = np.interp(np.linspace(0, 1, len(H)), [0, .1, .5, .9, 1], [.86, 1, 1.05, 1, .80])
    b += sweep(circle(1, 12), H, scale=.0092 * k, sy=.0104 * k, up=(0, -1, 0), ang=60).col(X('woodl', rot=1), cap0=C('wood'), cap1=C('wood', .3))
    b += lathe([(0, .0438, 'side'), (.0104, .0438), (.0108, .0470), (.0088, .0500), (0, .0504)], 12).mv(0, y, 0).col(M('copper'))
    b += lathe([(0, -.0590, 'side'), (.0070, -.0588), (.0098, -.0560), (.0096, -.0510), (0, -.0510)], 12).mv(0, y + .0060, 0).col(M('copper'))
    return b.mv(0, -y - .0010, 0)


@item('dripper_set', '滤杯和咖啡壶', collider='cylinder', yaw=-24, pitch=20, hold=hold('R', (.048, -.030, .104), (-84, 90, 0), 'FIST', .70, .82, .76, .88, .1, .85))
def _():
    g = Grp()
    g += lathe(fillet([(0, .0035, 0, 'bot'), (.0462, .0035, .006, 'side'), (.0492, .0280, .01), (.0470, .0450, 0, 'top'), (0, .0450)], 1), 22).col(C('chestnut!', .1, .75), top=C('brown', .6, by='k'), bot=C('chestnut!', .1))
    g += lathe([(.0425, .0452), (.0466, .0452), (.0466, .0460), (.0425, .0460), (.0425, .0452)], 22).col(C('caramel', .8, by='k'))
    glass = fillet([(0, 0, 0), (.0495, 0, .007), (.0525, .030, .02), (.0400, .078, .02), (.0335, .091, .004), (.0360, .1000, 0), (0, .1000)], 1)
    g += lathe(glass, 24, 60, planar_tags=()).col('M_HW_Glass')
    g += torus(.0466, .0014, 24, 4).mv(0, 0, .0016).col(C('white!', .7, 1))
    r = lambda z: np.interp(z, [.012, .030, .045, .060, .073], [.0512, .0522, .0490, .0452, .0418]) + .0006
    for a, w, z0, z1 in ((-128, 7, .014, .072), (-114, 2.6, .022, .060), (52, 7, .014, .072)):          # 玻璃上竖着的高光
        def shine(u, v, a=a, w=w, z0=z0, z1=z1):
            z, t = z0 + (z1 - z0) * v, rad(a + (u - .5) * w * np.sin(np.clip(v, .04, .96) * PI) ** .5)
            return r(z) * np.cos(t), r(z) * np.sin(t), z
        g += sheet(shine, 1, 6, .0005, ang=180).col(C('white', 1, by='k'))
    g += lathe([(.0330, .0830), (.0386, .0836), (.0372, .0940), (.0330, .0944), (.0330, .0830)], 22).col(X('woodl'))
    g += dee([(-.0372, .0890), (-.0600, .0900), (-.0790, .0800), (-.0840, .0520), (-.0770, .0240), (-.0600, .0130), (-.0500, .0140)], .0075, .0050, 2, 8).col(C('ink', .3, .95))
    # 陶瓷滤杯、滤纸、咖啡粉
    g += lathe(fillet([(0, .0995, 0, 'bot'), (.0455, .0995, 0, 'side'), (.0465, .1035, .0010), (.0270, .1070, .006), (.0245, .1130, .004), (.0580, .1700, 0), (.0600, .1740, .0015), (.0570, .1752, 0, 'in'), (.0540, .1700), (.0210, .1240), (0, .1240)], 1), 24).col(C('white!', .45, 1), bot=C('grey1'), **{'in': C('white', .4, .9)}).opt(ao=.6)
    g += lathe([(.0555, .1640), (.0580, .1652), (.0590, .1676), (.0568, .1690)], 24).col(C('sky!', .6, .9))
    g += dee([(-.0545, .1660), (-.0740, .1660), (-.0830, .1530), (-.0720, .1400), (-.0385, .1400)], .0070, .0042, 2, 8).col(C('white!', .2, .95))
    f = lathe([(.0490, .1600), (.0606, .1832), (.0592, .1838), (.0474, .1600), (.0490, .1600)], 24, 60).col(C('paper', .3, 1))
    g += f.warp(lambda V: V + np.c_[0 * V[:, :2], .0028 * np.sin(np.arctan2(V[:, 1], V[:, 0]) * 5) * (V[:, 2] > .175)])
    g += lathe([(0, .1560, 'bot'), (.0495, .1610, 'side'), (.0400, .1655), (.0320, .1662, 'foam'), (.0120, .1640), (0, .1632)], 18, 70).col(C('brown', .1, .7), foam=C('caramel', .7, .95), bot=C('brown'))
    return g


# ---------------------------------------------------------------- 托盘、纸杯、马克杯

@art('traytop', 192, 192, 'paint')
def _(c):       # 托盘面：细木纹，两圈深色镶线
    paint.grain(c, '#D9A56C', '#BC8149', '#EFC893', 6, 24)
    c.ell(96, 96, 89, None, None, '#8C5A3C', 4.4).ell(96, 96, 82, None, None, '#B87F4B', 1.8)


@art('latte', 160, 160, 'paint')
def _(c):       # 拉花：叶子叠一颗心
    c.rect(0, 0, 160, 160, '#A9683A').ell(80, 80, 72, None, '#C58A54')
    c.glaze(lambda l: l.ell(80, 84, 58, 60, '#D9A672'), .8, 5)
    milk = '#FFF4E2'
    for y, w in ((128, 46), (106, 52), (84, 46)):
        c.blob([(80 - w, y - 16), (80 - w * .55, y + 2), (80, y + 13), (80 + w * .55, y + 2), (80 + w, y - 16), (80 + w * .5, y - 9), (80, y + 1), (80 - w * .5, y - 9)], milk)
    c.poly([(80 + a * 62, 52 - b * 62) for a, b in catmull(heart(1, 20), 3)], milk)
    c.brush([(80, 30), (80, 90), (80, 150)], '#C58A54', 4.5, 2, tip=.3)



@art('cake', 256, 80, 'paint')
def _(c):       # 草莓蛋糕的断面
    c.rect(0, 0, 256, 80, '#FFF8EA').rect(0, 11, 256, 35, '#F6D591').rect(0, 51, 256, 80, '#F6D591')
    q = np.random.default_rng(3)
    for _ in range(90):
        x, y = q.uniform(0, 256), q.choice([q.uniform(14, 33), q.uniform(54, 78)])
        c.ell(x, y, q.uniform(1, 2.6), None, q.choice(['#E3B663', '#FBE6B4']))
    for x in range(10, 256, 25):
        c.blob([(x - 9, 43), (x, 34.5), (x + 9, 43), (x, 51.5)], '#EE4F55').ell(x, 43, 4.2, 3.4, '#FFD5CC')


@item('tray_round', '圆托盘', collider='none', yaw=18, pitch=32, frac=.88, hold=hold('R', (0, .030, .014), (-90, 180, 0), 'OPEN', .06, .06, .065, .07, 0, .35, .4))
def _():
    g = Grp()
    p = lathe(fillet([(0, 0, 0, 'bot'), (.1460, 0, .003, 'side'), (.1600, .0205, .002), (.1562, .0220, .0014), (.1450, .0075, .004, 'floor'), (0, .0075)], 1), 36)
    g += disc(p, 'floor', .147).col(C('caramel', .25, 1), floor=X('traytop'), bot=C('brown', .5))
    # 拿铁
    t = Grp()
    t += lathe(fillet([(0, 0, 0, 'bot'), (.0340, 0, .001, 'side'), (.0625, .0080, .002), (.0615, .0100, .001), (.0330, .0036, .003), (0, .0034)], 1), 24).col(C('white!', .1, .95))
    t += lathe([(.0565, .0083), (.0600, .0096), (.0600, .0103), (.0560, .0090), (.0565, .0083)], 24).col(C('sky!', .7, by='k'))
    k = lathe(fillet([(0, .0030, 0, 'bot'), (.0200, .0030, .001, 'side'), (.0225, .0065, .002), (.0390, .0270, .02), (.0432, .0540, .0010), (.0412, .0546, 0, 'in'), (.0398, .0470, 0, 'milk'), (0, .0470)], 1), 24)
    t += disc(k, 'milk', .0405).col(C('white!', .1, .95), milk=X('latte'), **{'in': C('white', .4, .8)})
    t += dee([(-.0395, .0450), (-.0540, .0480), (-.0610, .0380), (-.0540, .0260), (-.0340, .0210)], .0042, .0030, 3, 7).col(C('white!', .2, .95))
    g += t.rz(-34).mv(.0560, .0220, .0075)
    # 蛋糕
    k = Grp()
    k += lathe(fillet([(0, 0, 0, 'bot'), (.0360, 0, .001, 'side'), (.0560, .0070, .002), (.0550, .0088, .001), (.0350, .0034, .003), (0, .0032)], 1), 24).col(C('pink!', .2, .95))
    P = roundpoly([(0, -.0420), (.0270, .0270), (-.0270, .0270)], .0040, 2)
    k += prism(P, .0370, .0012, 1, z=.0032).col(X('cake'), top=C('white', .7, by='k'), bev=C('white', .8, 1), bot=C('sand'))
    k += lathe([(0, .0400, 'bot'), (.0125, .0400), (.0135, .0430), (.0100, .0460), (.0095, .0480), (.0050, .0515), (0, .0530)], 10, 70).mv(0, .0100, 0).col(C('white!', .3, 1))
    s = Grp()
    s += lathe([(0, 0, 'bot'), (.0070, .0010), (.0104, .0060), (.0092, .0125), (.0050, .0185), (0, .0205)], 12, 80).col(C('red!', .2, 1))
    s += prism(star(5, .0092, .0036), .0012, .0003, 1).rx(180).mv(0, 0, .0006).col(C('leaf', .3, .9))
    k += s.rx(-62).mv(0, -.0010, .0495)
    k += ell(.0042, .0042, .0042, 8, 6).mv(.0110, .0190, .0420).col(C('blue!', .1, .9))
    k += leaf3(.0190, .0110, 'leaf', .2, 4).rz(-54).mv(-.0050, .0170, .0405)
    g += k.rz(24).mv(-.0700, -.0240, .0075)
    # 小叉子
    f = Grp()
    f += sweep(rrect(1, 1, .3, 1), [(0, -.060, .0022), (0, -.040, .0024), (0, 0, .0050), (0, .030, .0038), (0, .042, .0028)], scale=[.0034, .0046, .0026, .0030, .0090], sy=.0014, up=(0, 0, 1), roll=-90).col(M('gold'))
    for x in (-.0036, 0, .0036):
        f += tube([(x, .040, .0028), (x, .052, .0030), (x, .060, .0044)], .0010, 4, scale=[1, 1, .5]).col(M('gold'))
    g += f.rz(-64).mv(-.0050, -.0960, .0070)
    return g


@art('sleeve', 256, 80, 'paint')
def _(c):       # 杯套：蓝底小鲸鱼
    c.rect(0, 0, 256, 80, '#4A78C8').rect(0, 0, 256, 6, '#F9FBFF').rect(0, 74, 256, 80, '#F9FBFF')
    P = [(x, 61 + 3.4 * math.sin(x / 256 * TAU * 8)) for x in range(-4, 262, 2)]
    c.poly(P + [(262, 70), (-4, 70)], '#8FC4F2')
    for x in (64, 192):
        c.whale(x, 36, 27, '#FFFFFF', '#CFE3FA', '#2C3155', spout='#FFFFFF')
    for x, y in ((14, 26), (120, 18), (136, 44), (248, 40)):
        c.ell(x, y, 2.6, None, '#8FC4F2')


@item('cup_paper', '纸咖啡杯', collider='none', yaw=-14, pitch=18, frac=.78, hold=hold('R', (-.004, -.006, .037), (-90, 90, 0), 'LOOSE', .20, .26, .25, .20, 0, .1))
def _():
    g = Grp()
    R = lambda z: .0280 + .0110 * (z + .056) / .104
    g += lathe(fillet([(0, -.0530, 0, 'bot'), (R(-.056) - .0016, -.0530, 0), (R(-.056) - .0008, -.0560, .0004, 'side'), (R(-.056), -.0560, .0004), (R(.048), .0480, 0), (0, .0480)], 1), 28).col(C('white', .55, 1), bot=C('grey1', .4)).opt(ao=.6)
    p = lathe([(R(-.032) - .001, -.0320, 'edge'), (R(-.032) + .0014, -.0320, 'wrap'), (R(.020) + .0014, .0200, 'edge'), (R(.020) - .001, .0200)], 28)
    g += p.col(X('sleeve'), edge=C('white', .8, by='k'))
    g += lathe(fillet([(0, .0440, 0, 'bot'), (.0402, .0440, .0008, 'side'), (.0416, .0462, .0010), (.0412, .0505, .0014), (.0372, .0520, .0020), (.0360, .0600, .0018), (.0330, .0602, .0012, 'top'), (.0318, .0570, .0012), (0, .0566)], 2), 28).col(C('navy!', .15, .95), top=C('navy!', .45, .6))
    g += prism(rrect(.0110, .0040, .0019, 3), .0010).mv(0, -.0268, .0566).col(C('ink', 0, .1))
    g += lathe([(0, .0560, 'bot'), (.0100, .0560), (.0095, .0584), (0, .0586)], 12).mv(0, .0060, 0).col(C('navy!', .6, .95))
    return g


@art('mugart', 256, 96, 'paint')
def _(c):       # 马克杯：上白下青的两截釉，釉边流下来
    c.rect(0, 0, 256, 96, '#FFFDF8')
    w = lambda x: 50 + 7 * math.sin(x / 256 * TAU * 4) + 4 * math.sin(x / 256 * TAU * 7 + 1)
    P = [(x, w(x)) for x in range(-4, 262, 2)]
    c.poly(P + [(262, 100), (-4, 100)], '#46B7BE').line([(x, y + 1) for x, y in P], '#7ED8D6', 5)
    c.grad(0, 82, 256, 96, ['#3FACB6', '#2F93A4'])
    for x, y, r in ((44, 26, 12), (172, 26, 12)):
        c.sakura(x, y, r, '#F9A9C2', rot=12).petals(2, '#F9C4D5', 3.5, 4.5, x, (x + 18, 14, x + 60, 36))


def mug(full):
    b = Grp()
    p = lathe(fillet([(0, -.0445, 0, 'bot'), (.0300, -.0445, 0), (.0315, -.0470, .0006, 'foot'), (.0345, -.0470, .001), (.0360, -.0440, .0006, 'side'), (.0400, -.0400, 0), (.0412, -.0345, 0), (.0412, .0440, .0012, 'rim'), (.0378, .0452, .0012, 'in'), *([(.0370, .0300, 0, 'tea'), (0, .0300)] if full else [(.0360, -.0360, .003, 'in'), (0, -.0400)])], 2), 28)
    p.retag(lambda c, n, k: 'foot' if k == 'bev' and c[2] < -.0425 else k)
    b += rows(p, 'side', (-.0440, .0440)).col(X('mugart'), bot=C('white'), foot=C('sand', .6), rim=C('white!', .9, by='k'), tea=C('brown', .6, by='k'), **{'in': C('white', .3, .8), 'bev': C('white!', .9, by='k')})
    if full: b += lathe([(.0325, .0301), (.0370, .0301), (.0370, .0310), (.0325, .0310), (.0325, .0301)], 28).col(C('caramel', .8, by='k'))
    b += dee([(-.0390, .0325), (-.0550, .0360), (-.0690, .0250), (-.0715, .0010), (-.0682, -.0230), (-.0545, -.0340), (-.0390, -.0315)], .0080, .0054, 3, 10).col(C('teal!', .15, .95))
    return b.mv(.0705, 0, 0)


MUG = dict(collider='none', yaw=-26, pitch=22, frac=.76, hold=hold('R', (-.006, -.026, .020), (-84, 90, 0), 'FIST', .72, .82, .72, .85, .1, .8))
item('mug', '马克杯', **MUG)(lambda: mug(True))
item('mug_empty', '空马克杯', **MUG)(lambda: mug(False))          # 擦杯子的人手里那只，歪过来也不会洒


# ---------------------------------------------------------------- 抹布

@art('cloth', 160, 192, 'paint')
def _(c):       # 左右两半是正反面：白布，两边各一道蓝条
    c.rect(0, 0, 160, 192, '#FBFBFF')
    for x in range(0, 160, 5):
        c.glaze(lambda l: l.line([(x, 0), (x, 192)], '#C9D2EA', 1.4), .5)
    for y in range(0, 192, 5):
        c.glaze(lambda l: l.line([(0, y), (160, y)], '#C9D2EA', 1.4), .5)
    for o in (0, 80):
        for x, w in ((9, 8), (18, 2.5), (62, 2.5), (71, 8)):
            c.line([(o + x, -2), (o + x, 194)], '#4F8AD8', w, cap=False)


@item('cloth_wipe', '叠好的抹布', collider='none', yaw=26, pitch=34, frac=.84, hold=hold('R', (0, .015, .006), (-90, 0, 0), 'OPEN', .03, .03, .035, .04, 0, .2, .2))
def _():
    g = Grp()
    h, f = .0058, lambda y, z, a0, a1: [(0, y + h / 2 * math.cos(rad(a)), z + h / 2 * math.sin(rad(a))) for a in np.linspace(a0, a1, 4)]
    line = lambda y0, y1, z: [(0, y, z) for y in np.linspace(y0, y1, 5)]
    P = line(-.0640, .0620, 0) + f(.0655, h / 2, -90, 90) + line(.0620, -.0620, h) + f(-.0655, h * 1.5, 270, 90) + line(-.0610, .0600, 2 * h)      # 三折
    p = sweep(rrects(.0042, .200, .0020, 2, 1, 6), P, up=(1, 0, 0), ang=60)

    def soft(V):
        x, y, z = V.T
        k = np.clip(z / (2 * h), 0, 1)
        z = z + k * (.0012 * np.sin(x * 46 + .8) * np.sin(y * 40 + .5) - .0024 * np.exp(-(x / .050) ** 2 - (y / .046) ** 2) + .0030 * (np.abs(x) / .1) ** 4)
        return np.c_[x * (1 + .018 * np.sin(y * 70 + z * 260)), y + x * .024 * np.sin(z * 420 + .6), z]          # 各层错开一点；两头的封口要保持平直
    p.warp(soft)
    c = p.V[(np.abs(p.V[:, 0]) < .02) & (np.abs(p.V[:, 1]) < .035), 2].max()
    g += p.mv(0, 0, -c).col(X('cloth'), cap0=C('white', .4), cap1=C('white', .5))
    g += tube(catmull([(-.0700, .0600, -.0025), (-.0720, .0720, .0010), (-.0780, .0740, -.0040), (-.0790, .0610, -.0045)], 3, False), .0012, 4).col(C('sky', .3, .8))
    return g


# ---------------------------------------------------------------- 钟表匠的家什

@item('tweezers', '镊子', collider='none', yaw=22, pitch=20, pose=(('x', 30), ('y', 40)), frac=.82, hold=hold('R', (-.0276, .0048, .0393), (-11, 105, 87), 'PINCH', .38, .40, .53, .63, .5, 1))
def _():
    g = Grp()
    for s in (-1, 1):
        P = catmull([(s * .0009, 0, -.0480), (s * .0030, 0, -.0340), (s * .0062, 0, -.0060), (s * .0068, 0, .0120), (s * .0052, 0, .0400), (s * .0026, 0, .0680), (s * .0017, 0, .0820)], 2, False)
        t = np.linspace(0, 1, len(P))
        a = sweep(rrect(1, 1, .32, 1), P, scale=np.interp(t, [0, .5, .8, 1], [.0016, .0016, .0016, .0011]), sy=np.interp(t, [0, .3, .52, .72, .9, 1], [.0086, .0096, .0096, .0062, .0024, .0013]), up=(0, 1, 0), ang=50)
        a.retag(lambda c, n, k: 'coat' if c[2] < -.0140 else k)
        g += a.col(M('steel'), coat=C('blue!', .2, .95))
        for z in np.arange(-.0060, .0201, .0052):          # 防滑的横纹
            g += rbox(.0014, .0084, .0020, 0, .0004, 1, 1).mv(s * (.0070 + .0006 * math.cos((z - .008) * 90)), 0, z).col(M('darksteel'))
    g += rbox(.0044, .0090, .0140, .0010, .0008, 1, 1).mv(0, 0, -.0490).col(C('blue!', .3, .9))
    for s in (-1, 1):
        g += stud(.0026, .0011, 'gold', 9).ry(90 * s).mv(s * .0032, 0, -.0420)
    return g


@art('lens', 96, 96, 'paint')
def _(c):       # 镀膜镜片：蓝紫底，一弯高光
    c.rect(0, 0, 96, 96, '#7FA6E8').ell(48, 48, 46, None, '#8FB9F2').ell(54, 56, 34, None, '#B9A6F0').ell(60, 63, 20, None, '#F0C3EA')
    c.glaze(lambda l: l.blob([(16, 44), (24, 22), (46, 12), (40, 22), (28, 32), (23, 46)], '#FFFFFF'), .92)
    c.ell(68, 72, 4, 3, '#FFFFFF')


@art('knurl', 64, 32, 'paint')
def _(c):       # 滚花：错开的小菱形
    c.rect(0, 0, 64, 32, '#262842')
    for y in range(0, 33, 8):
        for x in range(0, 65, 8):
            a = x + (y // 8 % 2) * 4
            c.poly([(a - 3.4, y), (a, y - 3.4), (a + 3.4, y), (a, y + 3.4)], '#4B5078').poly([(a - 2.4, y - .6), (a, y - 3), (a + 1.4, y - 1.6), (a - 1, y + .8)], '#6C739E')


@item('loupe_eye', '钟表匠的放大镜', collider='none', yaw=-34, pitch=16, frac=.80, hold=hold('R', (-.027, -.002, .022), (0, 90, 0), 'PHONE', .33, .62, .70, .75, .2, .3))
def _():
    b = Grp()          # 朝 +z 是镜片，最后转到正面
    p = lathe([(0, -.0040, 'eye'), (.0105, -.0040, 'in'), (.0156, -.0245, 'cup'), (.0172, -.0265, 'cup'), (.0186, -.0250, 'cup'), (.0158, -.0130, 'cup'), (.0142, -.0062, 'cup'), (.0150, -.0045, 'ring'), (.0166, -.0036, 'ring'), (.0166, .0036, 'ring'), (.0152, .0046, 'lip'), (.0140, .0046, 'glass'), (.0100, .0072, 'glass'), (.0052, .0086, 'glass'), (0, .0090)], 26, 50)
    disc(disc(p, 'eye', .0106), 'glass', .0142)
    b += p.col(C('ink', .15, .9), eye=X('lens'), glass=X('lens'), ring=M('brass'), lip=C('ink', .3, by='k'), cup=C('navy2!', .85, .1), **{'in': C('ink', 0, .4)})
    for k in range(13):          # 铜圈上的棱
        b += rbox(.0016, .0010, .0056, 0, .0003, 1, 1).mv(0, -.0168, -.0028).rz(k / 13 * 360 + 14).col(M('gold'))
    g = b.rx(90)
    # 圈底下拴一根短绳和一颗珠子
    g += torus(.0026, .0008, 10, 5).ry(90).mv(0, 0, -.0184).col(M('gold'))
    g += cord(catmull([(0, 0, -.0200), (-.0052, .0008, -.0340), (-.0034, .0014, -.0520), (0, .0010, -.0590), (.0036, 0, -.0520), (.0050, -.0008, -.0340)], 3), .0012, 'rope_red', 5, 4, 20, True)
    g += ell(.0040, .0040, .0044, 10, 6).mv(0, .0006, -.0590).col(C('teal!', .2, 1))
    return g


@art('dial', 128, 128, 'paint')
def _(c):       # 表盘：只有刻度，不写字
    c.rect(0, 0, 128, 128, '#FFFBEF').ell(64, 64, 61, None, None, '#D8C49A', 3)
    for k in range(60):
        a, L, w = k * 6 / 180 * math.pi, 12 if k % 15 == 0 else 8 if k % 5 == 0 else 3, 3.4 if k % 5 == 0 else 1.1
        c.line([(64 + 55 * math.sin(a), 64 - 55 * math.cos(a)), (64 + (55 - L) * math.sin(a), 64 - (55 - L) * math.cos(a))], '#2C3155', w)
    c.ell(64, 88, 13, None, '#F3E7CC', '#C9AF78', 1.6).line([(64, 88), (64, 79)], '#E8484F', 1.6)
    for a, L, w in ((-56, 30, 5), (50, 44, 3.6)):
        t = math.radians(a)
        c.line([(64, 64), (64 + L * math.sin(t), 64 - L * math.cos(t))], '#2C3155', w)
    c.ell(64, 64, 4.4, None, '#E8484F')


def gear(r, n, h, c):
    """小齿轮：尖齿的薄片，面上压一圈深的，中间一根轴。"""
    g = Grp()
    g += prism(star(n, r, r * .84), h).col(C(c, .72, by='k'), side=C(c, .3, by='k'), bot=C(c, .2, by='k'))
    g += lathe([(r * .66, h - .0002, 'ring'), (r * .66, h + .0002, 'ring'), (r * .46, h + .0002, 'face'), (0, h + .0002)], 10, 60, planar_tags=()).col(C(c, .95, by='k'), ring=C(c, .08, by='k'))
    g += lathe([(0, h, 'bot'), (r * .20, h), (r * .18, h * 1.9), (0, h * 2.1)], 6, 60).col(M('gold'))
    return g


@item('watch_open', '打开后盖的怀表', collider='none', yaw=-14, pitch=14, frac=.80, hold=hold('L', (.005, .006, .002), (8, 0, -10), 'FLAT', .17, .10, .12, .17, 1, .6))
def _():
    b = Grp()          # 平放着做：机芯朝 +z，表盘朝 -z，表冠朝 +y
    p = lathe(fillet([(0, .0006, 0, 'dial'), (.0212, .0006, 0, 'side'), (.0222, 0), (.0250, .0034, .002), (.0250, .0076, .002), (.0232, .0100, .0006, 'in'), (.0214, .0096), (.0212, .0050, 0, 'plate'), (0, .0050)], 1), 30)
    planar(disc(p, 'plate', .022), ['dial'], ((-1, 0, 0), (0, 1, 0)), rect=(-.0214, -.0214, .0214, .0214))
    b += p.col(M('gold'), plate=C('navy2', .45, by='k'), dial=X('dial'), **{'in': C('brass', .2, .8)})
    for x, y, r, n, c, z in ((-.0085, .0085, .0098, 14, 'brass', .0050), (.0082, .0108, .0076, 12, 'steel', .0056), (.0012, -.0012, .0066, 11, 'gold', .0064), (-.0112, -.0080, .0072, 12, 'copper', .0054)):
        b += gear(r, n, .0010, c).rz(x * 900).mv(x, y, z)
    w = Grp()          # 摆轮和游丝
    w += torus(.0074, .0009, 18, 4).col(M('gold'))
    w += prism([(-.0072, -.0008), (.0072, -.0008), (.0072, .0008), (-.0072, .0008)], .0006).col(M('gold'))
    w += tube(helix(.0008, 0, 2.4, 8, r2=.0048), .0004, 3).mv(0, 0, .0010).col(C('blue!', .6, .9))
    b += w.rz(35).mv(.0092, -.0098, .0078)
    # 夹板：压着轴的两片，边上一圈亮
    for P in ([(-.0196, .0010), (-.0142, .0044), (-.0060, .0084), (-.0044, .0142), (-.0050, .0196), (-.0128, .0160)], [(.0194, -.0040), (.0126, -.0072), (.0072, -.0088), (.0062, -.0118), (.0096, -.0172), (.0164, -.0118)]):
        b += prism(catmull(ccw(np.array(P)), 2), .0010, .0004, 1, z=.0086).col(C('gold', .50, by='k'), bev=C('butter', .95, by='k'), side=C('brass', .3, by='k'))
    b += tube([(-.0160, .0100, .0050), (-.0160, .0100, .0092)], .0014, 6).col(M('brass'))
    for x, y, z in ((-.0085, .0085, .0095), (.0092, -.0098, .0095), (.0012, -.0012, .0084), (-.0112, -.0080, .0074), (.0082, .0108, .0076)):
        b += lathe([(0, 0, 'bot'), (.0014, 0), (.0011, .0006), (0, .0008)], 7, 70).mv(x, y, z).col(C('crimson!', .5, 1))
    # 表冠和提环
    b += tube([(0, .0236, .0050), (0, .0282, .0050)], .0026, 8).col(M('gold'))
    b += lathe([(0, 0, 'bot'), (.0036, 0, 'side'), (.0043, .0008), (.0043, .0042), (.0034, .0051), (0, .0053)], 12, 20).rx(-90).mv(0, .0275, .0050).col(M('brass'))
    b += tube(catmull([(-.0034, .0262, .0050), (-.0088, .0310, .0050), (-.0070, .0400, .0050), (0, .0436, .0050), (.0070, .0400, .0050), (.0088, .0310, .0050), (.0034, .0262, .0050)], 2, False), .0012, 5).col(M('gold'))
    # 打开的后盖：铰在小指那一侧，往外翻开，里面刻一条小鲸鱼
    lid = Grp()
    lid += disc(lathe(fillet([(0, 0, 0, 'in'), (.0215, 0, 0, 'lip'), (.0225, -.0008, 0, 'lip'), (.0240, 0, 0, 'side'), (.0225, .0026, .001), (.0140, .0042, .004), (0, .0046)], 1), 28), 'in', .022).col(M('gold'), lip=M('brass'), **{'in': C('butter', .75, by='k')})
    lid += prism(whale2d(.0180, 2), .0004).rx(180).mv(0, .0004, -.0001).col(C('brass', .2, by='k'))
    b += lid.mv(0, 0, .0106).ry(138, (.0248, 0, .0106))
    b += tube([(.0254, -.0050, .0100), (.0254, .0050, .0100)], .0012, 6).col(M('brass'))
    return b.rx(90)


# ---------------------------------------------------------------- 签筒、签

@art('lot', 96, 208, 'paint')
def _(c):       # 签筒一面：红漆描金，中间一朵樱花
    c.grad(0, 0, 96, 208, ['#D23A48', '#B52540'])
    g = '#F6C65B'
    c.rect(6, 6, 90, 202, None, g, 2.4, 4)
    for y0 in (14, 162):          # 上下两条麻叶纹
        for i in range(3):
            for j in range(2):
                x, y = 24 + i * 24, y0 + 8 + j * 16
                for a in range(6):
                    t = math.radians(60 * a + 30)
                    c.line([(x, y), (x + 9.5 * math.cos(t), y + 7.6 * math.sin(t))], g, 1.7)
    c.rect(10, 48, 86, 50, g).rect(10, 157, 86, 159, g)
    c.ell(48, 104, 31, None, '#F6C65B').ell(48, 104, 28, None, '#B52540').sakura(48, 104, 25, '#FFE7A8', '#E0A23C')


@item('lot_box', '六角签筒', collider='none', yaw=16, pitch=24, frac=.88, hold=hold('R', (0, -.014, .047), (-66, 0, 90), 'LOOSE', .16, .25, .17, .10, .1, .2))
def _():
    g = Grp()
    b = lathe([(0, -.1100, 'bot'), (.0500, -.1100, 'side'), (.0500, .1100, 'top'), (0, .1100)], 6, 20)
    g += rewrap(b, 'side', 6).col(X('lot'), bot=C('crimson'), top=C('crimson')).opt(ao=.35)
    for k in range(6):
        a = k * PI / 3
        x, y = .0503 * math.cos(a), .0503 * math.sin(a)
        g += tube([(x, y, -.1040), (x, y, .1040)], .0017, 5).col(M('gold'))
    for s in (-1, 1):          # 上下两个盖
        z0, z1 = sorted((s * .1010, s * .1250))
        g += bevel(lathe([(0, z0), (.0560, z0), (.0560, z1), (0, z1)], 6, 20), .0030, 2).col(C('crimson!', .25, .62), bev=C('red!', .55, .9, by='k'))
        z = s * .1020
        g += bevel(lathe([(0, z - .0022), (.0576, z - .0022), (.0576, z + .0022), (0, z + .0022)], 6, 20), .0010, 1).col(M('gold'))
    # 顶上的小孔
    g += lathe([(0, .1246, 'bot'), (.0112, .1246), (.0118, .1262), (.0084, .1272), (.0070, .1262, 'in'), (0, .1256)], 16, 50).col(M('gold'), **{'in': C('ink', 0, .1)})
    # 脖子上系一圈绳，正面打个小结，坠一颗铃
    P = lathe([(.0515, .0920), (.0515, .0920)], 6).V[:6]
    P = np.vstack([P + (np.roll(P, -1, 0) - P) * t for t in (0, .5)]).reshape(2, 6, 3).transpose(1, 0, 2).reshape(-1, 3)
    g += cord(P, .0026, 'rope_straw', 6, 4, 24, True)
    y = -.0500
    g += ell(.0052, .0036, .0044, 9, 6).mv(0, y, .0920).col(C('sand', .3, .95))
    for s in (-1, 1):
        g += tube(catmull([(0, y - .0010, .0920), (s * .0110, y - .0030, .0990), (s * .0190, y - .0030, .0930), (s * .0110, y - .0030, .0880), (0, y - .0010, .0912)], 3, False), .0018, 5).col(C('sand', .3, .95))
    g += tube([(0, y - .0022, .0910), (0, y - .0050, .0800)], .0014, 5).col(C('sand', .4, .9))
    g += jingle(.0082, n=12, loop=False).mv(0, y - .0060, .0725)
    return g


@item('lot_stick', '竹签', collider='none', yaw=12, pitch=20, pose=(('x', 24), ('y', 40)), frac=.86, hold=hold('R', (-.024, -.022, .016), (0, 0, 80), 'FIST', .88, .90, .85, .82, .6, .9))
def _():
    g = Grp()
    g += rbox(.0094, .0036, .2350, .0012, .0010, 2, 2, z=-.0700).col(X('bamboo'), top=C('sand'), bot=C('wood', .4), bev=C('sand', .4, .9, by='k'))
    h = prism(np.vstack([[(-.0053, 0), (.0053, 0)], circle(.0053, 12)[0:7] + [0, .0420]]), .0044, .0011, 2).rx(90).mv(0, .0022, .1627)
    g += h.col(C('vermil!', .2, .95))
    g += rbox(.0114, .0052, .0030, .0010, .0008, 1, 1, z=.1600).col(M('gold'))
    for k in range(3):          # 三个点当签号
        g += prism(circle(.0014, 8), .0004).rx(90).mv(0, -.0018, .1480 - k * .0062).col(C('crimson', .5, by='k'))
        g += prism(circle(.0014, 8), .0004).rx(-90).mv(0, .0018, .1480 - k * .0062).col(C('crimson', .5, by='k'))
    return g


# ---------------------------------------------------------------- 手电、水晶球

@art('beam', 96, 96, 'glow')
def _(c):       # 手电的灯面
    c.rect(0, 0, 96, 96, '#FFB84D')
    for r, s in ((47, '#FFCB62'), (40, '#FFDE8C'), (31, '#FFEDB8'), (21, '#FFF8E0'), (12, '#FFFFFF')):
        c.ell(48, 48, r, None, s)


@item('flashlight', '手电筒', collider='none', yaw=-40, pitch=20, pose=(('x', 62), ('z', 10)), frac=.86, lamps=[((0, 0, .150), '#FFF1C8', 7)], hold=hold('R', (0, -.026, .017), (82, -90, 0), 'FIST', .73, .75, .73, .68, 1, 1))
def _():
    g = Grp()
    cut = np.linspace(-.0625, .0420, 6)
    p = lathe(fillet([(0, -.0850, 0, 'bot'), (.0118, -.0850, .002, 'cap'), (.0136, -.0790, .002), (.0136, -.0640, .001), *[(.0122, z, 0, 'grip') for z in cut[:-1]], (.0122, .0420, 0, 'neck'), (.0138, .0440), (.0138, .0560, .004), (.0205, .0760, .006), (.0222, .0860, .002), (.0222, .1090, .002), (.0205, .1146), (.0186, .1150, 0, 'in'), (.0176, .1080, 0, 'beam'), (0, .1080)], 1), 20)
    rewrap(rows(disc(p, 'beam', .0178), 'grip', cut), 'grip', 2)
    g += p.col(C('yellow!', .15, .95), grip=X('knurl'), beam=X('beam', mat='M_HW_Glow'), bot=C('amber'), **{'in': C('steel', .4, .9)})
    for z in (.0905, .0965, .1025):
        g += lathe([(.0215, z - .0016), (.0231, z - .0010), (.0231, z + .0010), (.0215, z + .0016)], 20).col(C('navy!', .5, .9))
    g += lathe([(.0130, -.0730), (.0142, -.0725), (.0142, -.0685), (.0130, -.0680)], 18).col(C('navy!', .5, .9))
    # 开关：拇指底下
    g += prism(rrect(.0110, .0230, .0050, 3), .0040, .0010, 1).rx(90).mv(0, -.0112, .0420).col(C('navy!', .3, .95))
    g += prism(rrect(.0070, .0110, .0032, 3), .0026, .0010, 1).rx(90).mv(0, -.0150, .0440).col(C('red!', .3, .95))
    g += torus(.0044, .0011, 12, 5).ry(90).mv(0, 0, -.0884).col(M('steel'))
    g += cord(catmull([(0, 0, -.0920), (.0060, .0020, -.1050), (.0040, .0030, -.1250), (-.0020, .0020, -.1330), (-.0070, 0, -.1230), (-.0060, -.0010, -.1050)], 3), .0013, 'rope_straw', 5, 4, 20, True)
    return g


@art('nebula', 384, 192, 'glow')
def _(c):       # 水晶球里的星云：斜着绕一圈的银河，直接在球面上算，转一圈接得上
    H, W = c.h * c.k, c.w * c.k
    a, b = np.meshgrid((np.arange(W) + .5) / W * TAU, PI / 2 - (np.arange(H) + .5) / H * PI)
    p = np.stack([np.cos(b) * np.cos(a), np.cos(b) * np.sin(a), np.sin(b)], -1)
    q = np.random.default_rng(21)

    def wave(p, f):
        return np.sin(p @ (unit(q.normal(0, 1, (7, 3))) * f).T + q.uniform(0, 6.28, 7)).sum(-1) / 3.2
    w = np.stack([wave(p, 3.2) for _ in range(3)], -1) * .28
    h = p @ unit(np.array([.42, .30, .86])) + .13 * wave(p, 2.6) + .05 * wave(p + w, 7)          # 离银河中线多远
    n = .62 * wave(p + w, 5) + .38 * wave(p + 2 * w, 11)
    m = np.exp(-(h / .34) ** 2) * (.80 + .42 * n)
    e = np.exp(-((h - .40) / .15) ** 2) * (.75 + .5 * n)
    A = np.array(rgb('#A690EE')) + (np.array(rgb('#7661D2')) - np.array(rgb('#A690EE'))) * np.clip(.5 - p[..., 2:] * .75, 0, 1)
    for col, v, t in (('#8E78E2', n * (m < .3), .34), ('#86C8F6', e, .62), ('#C9E9FF', e, .92), ('#C7A5F7', m, .34), ('#F3A9E6', m, .58), ('#FFD0EE', m, .80), ('#FFF6FC', m, 1.02)):
        k = np.clip((v - t) / .045 + .5, 0, 1)[..., None]          # 一层一层的平涂，边上只软一点点
        A = A * (1 - k) + np.array(rgb(col)) * k
    c.im = Image.fromarray(np.uint8(np.clip(A, 0, 255)))
    c.d = paint.ImageDraw.Draw(c.im)
    for i in range(86):
        x, z = q.uniform(0, 384), math.asin(q.uniform(-.93, .93))
        y, r, k = 96 - z / PI * 192, (4.6, 6.4)[i % 2] if i < 12 else q.uniform(.7, 1.5), 1 / math.cos(z)
        c.poly([(x + rr * math.cos(t) * k, y + rr * math.sin(t)) for rr, t in ((r * (1 if j % 2 == 0 else .24 if i < 12 else .8), j * PI / 4) for j in range(8))], '#FFFFFF')


@item('crystal_ball', '水晶球', collider='cylinder', yaw=16, pitch=16, frac=.82, lamps=[((0, 0, .088), '#C9A8FF', 1.8)], hold=hold('R', (0, 0, .003), (-90, 180, 0), 'OPEN', .05, .05, .03, .03, .1, .3, .3))
def _():
    g = Grp()
    zc, R = .0880, .0700
    g += ell(.0630, .0630, .0630, 22, 13).mv(0, 0, zc).col(X('nebula', mat='M_HW_Screen'))
    g += ell(R, R, R, 24, 14).mv(0, 0, zc).col('M_HW_GlassViolet')
    for yaw in (14, 194):          # 左上一弯高光、旁边一小点，前后各一份
        for a0, a1, d, w in ((106, 158, .74, .070), (170, 181, .74, .046)):
            def shine(u, v, a0=a0, a1=a1, d=d, w=w):
                t, e = rad(a0 + (a1 - a0) * u), d + (v - .5) * 2 * w * np.sin(np.clip(u, .03, .97) * PI) ** .7
                return (R + .0005) * np.sin(e) * np.cos(t), -(R + .0005) * np.cos(e), (R + .0005) * np.sin(e) * np.sin(t)
            g += sheet(shine, 8 if w > .06 else 4, 2, .0004, ang=180).col(C('white', 1, by='k')).rz(yaw).mv(0, 0, zc)
    # 铜座：三只爪子托着球
    g += lathe(fillet([(0, 0, 0, 'bot'), (.0480, 0, .002, 'side'), (.0500, .0060, .002), (.0400, .0100, .004), (.0300, .0140, .004), (.0330, .0200, .003), (.0300, .0250, 0, 'top'), (0, .0230)], 1), 24).col(M('copper'))
    g += torus(.0440, .0036, 24, 5).mv(0, 0, .0325).col(M('copper'))
    for k in range(3):
        a = 30 + k * 120
        P = catmull([(.0300, 0, .0120), (.0460, 0, .0170), (.0560, 0, .0330), (.0655, 0, .0540), (.0690, 0, .0680)], 2, False)
        g += tube(P, .0044, 6, scale=np.linspace(1.15, .45, len(P)), up=(0, 1, 0)).rz(a).col(M('copper'))
        g += ell(.0052, .0052, .0052, 8, 5).mv(.0700, 0, .0700).rz(a).col(M('gold'))
        g += ell(.0080, .0060, .0052, 8, 5).mv(.0440, 0, .0052).rz(a + 60).col(M('gold'))
    return g


# ---------------------------------------------------------------- 水管

@art('spray', 64, 64, 'paint')
def _(c):       # 花洒面
    c.rect(0, 0, 64, 64, '#E7ECF8')
    for r, n in ((0, 1), (10, 6), (20, 12), (28, 18)):
        for k in range(n):
            t = k / n * TAU
            c.ell(32 + r * math.cos(t), 32 + r * math.sin(t), 2.7, None, '#4A5276')


@art('hose', 64, 16, 'paint')
def _(c):       # 水管皮：绿底，两道黄线
    c.rect(0, 0, 64, 16, '#3FA866').rect(16, 0, 34, 16, '#57C07C').rect(48, 0, 64, 16, '#2F8C5E')
    c.rect(22, 0, 28, 16, '#FFE27A').rect(54, 0, 60, 16, '#F2C24E')


@item('watering_hose', '浇水的水管', collider='none', yaw=-56, pitch=12, frac=.90, hold=hold('R', (0, -.026, .016), (-84, 90, 0), 'FIST', .75, .80, .78, .70, 1, 1))
def _():
    g = Grp()
    H = np.array([(0, .0040, -.0600), (0, .0030, -.0560), (0, .0010, -.0280), (0, 0, 0), (0, -.0020, .0280), (0, -.0050, .0460)])
    g += sweep(circle(1, 12), H, scale=[.0090, .0108, .0106, .0098, .0104, .0110], sy=[.0100, .0122, .0120, .0112, .0120, .0130], up=(0, -1, 0), ang=60).col(C('navy2!', .15, .95))
    b = lathe(fillet([(0, -.0300, 0, 'bot'), (.0120, -.0300, .004, 'side'), (.0150, -.0180, .004), (.0145, .0140, .004), (.0125, .0360, .004), (.0135, .0440, .002), (.0250, .0740, .004, 'cone'), (.0262, .0860, .002), (.0235, .0880, .001, 'face'), (0, .0870)], 2), 22)
    g += disc(b, 'face', .0238).rx(90).mv(0, 0, .0540).col(C('yellow!', .15, .95), cone=C('navy2!', .2, .95), face=X('spray'), bot=C('amber'))
    g += lathe([(.0128, .0360), (.0152, .0368), (.0152, .0424), (.0130, .0432)], 20).rx(90).mv(0, 0, .0540).col(C('red!', .4, .95))
    g += prism(roundpoly([(-.0055, -.0140), (.0055, -.0140), (.0045, .0140), (-.0045, .0140)], .003, 2), .0050, .0014, 1).rx(-14).mv(0, .0130, .0680).col(C('red!', .3, .95))
    g += lathe(fillet([(0, -.0860, 0, 'bot'), (.0112, -.0860, .001), (.0128, -.0800, .001), (.0128, -.0640, .001), (.0100, -.0580, .001), (0, -.0570)], 1), 14).mv(0, .0040, 0).col(C('yellow!', .2, .95))
    # 水管：垂一米，拖在地上半米
    P = catmull([(0, .0040, -.080), (0, .0030, -.180), (.006, .0040, -.390), (.016, .0200, -.600), (.018, .0560, -.780), (.008, .1200, -.915), (-.014, .2060, -.980), (-.050, .3050, -.9915), (-.076, .4100, -.9915), (-.050, .5100, -.9915), (.026, .5700, -.9915)], 4, False)
    g += tube(P, .0085, 8).col(X('hose'), cap1=C('forest'))
    e = unit(P[-1] - P[-2])
    q = lathe(fillet([(0, -.0060, 0, 'bot'), (.0108, -.0060, .001), (.0108, .0140, .001), (.0088, .0150, 0), (.0088, .0220, .001), (0, .0220)], 1), 12)
    g += q.rx(-90).rz(math.degrees(math.atan2(e[1], e[0])) - 90).mv(*P[-1]).col(M('brass'))
    return g


# ---------------------------------------------------------------- 面团

@item('dough', '面团', collider='cylinder', yaw=20, pitch=26, frac=.86, hold=hold('R', (0, .044, .006), (-90, 180, 0), 'OPEN', .02, .03, .02, .02, .28, .35, .4))
def _():
    """揉到一半的面：底下塌开一圈，左后边折过来厚厚一片压在上面，折缝从正面斜着绕到右边；顶上有掌根按出来的浅坑。两块各自是整的，叠出来的缝才利落。"""
    wob = lambda P, k=.0026: P + k * np.sin(P[:, [1, 2, 0]] * [46, 58, 40] + [.4, 1.7, 2.6])
    dent = lambda P, d: smax(d, -s_ell(P, (-.010, .006, .1090), (.046, .032, .0240)), .022)
    base = lambda P: smax(dent(P, s_ell(wob(P), (.010, -.010, .030), (.090, .079, .0440))), -P[:, 2], .006)
    flap = lambda P: smax(dent(P, s_ell(s_rot(wob(P), rotm('z', 32) @ rotm('y', -13), (-.020, .013, .0500)), (0, 0, 0), (.084, .074, .0340))), .003 - P[:, 2], .006)
    dough = lambda f, n: sdf(f, (-.13, -.11, -.01), (.12, .12, .11), .0042, n, lambda c, m: 'bot' if c[2] < .0036 and m[2] < -.8 else 'top', uv='xy').col(C('sand', .46, 1, mat='M_HW_Paint'), bot=C('sand', .3, mat='M_HW_Paint'))
    return grp(dough(base, 900), dough(flap, 900)).opt(ao=.55)


# ---------------------------------------------------------------- 三色团子、冰淇淋、纸箱、便当

@item('dango_stick', '三色团子', collider='none', yaw=14, pitch=18, pose=(('y', 32),), frac=.84, hold=hold('R', (-.030, -.0206, .021), (0, 0, 80), 'FIST', .82, .85, .82, .80, .6, .9))
def _():
    g = Grp()
    g += tube([(0, 0, -.0650), (0, 0, -.0630), (0, 0, .1180), (0, 0, .1300)], .0021, 6, scale=[.7, 1, 1, .25]).col(X('bamboo', box=(0, .2, 1, .7)), cap0=C('wood'), cap1=C('wood'))
    q = np.random.default_rng(4)
    for k, c in enumerate(('matcha!', 'white!', 'pink!')):
        b = ell(.0178, .0178, .0164, 18, 11)
        b = lump(b, .025, k + 5, 2.)
        g += b.rz(k * 50).mv(q.uniform(-.0008, .0008), q.uniform(-.0008, .0008), .0370 + k * .0318).col(C(c, .1, 1))
    return g


@art('waffle', 128, 128, 'paint')
def _(c):       # 蛋筒：斜格子
    c.rect(0, 0, 128, 128, '#F2C27C')
    for o, s, w in ((2, '#C98A44', 8), (0, '#DFA35A', 6), (-2.4, '#FFE2AE', 2.6)):
        for i in range(-4, 9):
            c.line([(i * 32 + o, -4), (i * 32 + 132 + o, 128)], s, w, cap=False).line([(i * 32 + o, 132), (i * 32 + 132 + o, 0)], s, w, cap=False)


@art('conewrap', 128, 64, 'paint')
def _(c):       # 蛋筒外的纸套
    c.rect(0, 0, 128, 64, '#FFFFFF')
    for x in range(-64, 192, 32):
        c.poly([(x, 64), (x + 16, 64), (x + 48, 0), (x + 32, 0)], '#F98FB2')
    c.rect(0, 0, 128, 5, '#F06A97')


@item('icecream_cone', '双球冰淇淋', collider='none', yaw=16, pitch=16, frac=.86, hold=hold('R', (-.004, -.014, .018), (-90, 90, 0), 'SOFT', .33, .44, .50, .46, .5, 0))
def _():
    g = Grp()
    q = np.random.default_rng(2)
    R = lambda z: .0045 + .0215 * (z + .070) / .106
    p = lathe([(0, -.0715, 'bot'), (.0045, -.0700, 'side'), (R(-.02), -.0200, 'side'), (R(.036), .0360, 'rim'), (.0286, .0385, 'rim'), (.0286, .0445, 'rim'), (.0262, .0460, 'in'), (.0230, .0400, 'in'), (0, .0400)], 22, 50)
    g += rewrap(rows(p, 'side', (-.0700, -.0170, .0360)), 'side', 2).col(X('waffle'), rim=C('crust', .3, .95), bot=C('crust'), **{'in': C('caramel', .4)}).opt(ao=.5)
    a, b = np.array([.0050, -.0728]), np.array([R(.006) + .0012, .0060])
    w = lathe([(*(a + (b - a) * t), 'side') for t in (0, .14, .32, .60)] + [(*b, 'edge'), (R(.006) - .0004, .0062)], 22, 50)          # 分几段，斜条才不会锯齿
    g += w.warp(lambda V: V + np.c_[0 * V[:, :2], .0050 * np.cos(np.arctan2(V[:, 1], V[:, 0]) + .6) * (V[:, 2] > 0)]).col(X('conewrap'), edge=C('white', .9, by='k')).opt(ao=.6)
    g += lathe([(0, -.0744, 'bot'), (.0040, -.0740), (.0060, -.0712), (.0050, -.0700)], 12, 60).col(C('pink', .3, .9))
    # 两个球，底下各有一圈化开的裙边
    for z, r, c, k in ((.0600, .0315, 'pink!', 0), (.1020, .0275, 'mint!', 1)):
        p = lump(ell(r, r, r * .95, 18, 11), .035, k + 3, 2.6)
        ball = p.V.copy()
        g += p.mv(0, 0, z).col(C(c, .1, 1)).opt(ao=.35)          # 不然彩针底下是一块块黑斑
        s = lathe([(r * .55, z - r * .72), (r * .98, z - r * .74), (r * 1.10, z - r * .56), (r * 1.02, z - r * .36), (r * .80, z - r * .30)], 26, 80)

        def frill(V, z=z, r=r, k=k):
            a = np.arctan2(V[:, 1], V[:, 0])
            m = np.clip((np.hypot(V[:, 0], V[:, 1]) / r - .7) / .3, 0, 1)
            e = 1 + m * (.045 * np.sin(a * 5 + k) + .035 * np.sin(a * 3 + 2 * k))
            return np.c_[V[:, 0] * e, V[:, 1] * e, V[:, 2] - m * .0026 * (1 + np.sin(a * 4 + k))]
        g += s.warp(frill).col(C(c, .25, .95))
    for k in range(14):          # 彩针
        a, e = k * 2.4 + q.uniform(-.12, .12), math.asin(.06 + .82 * (k + .5) / 14)
        d = np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)])
        b = tube([(-.0036, 0, 0), (.0036, 0, 0)], .0014, 5).rz(q.uniform(0, 180))
        b.ry(90 - math.degrees(e)).rz(math.degrees(a))
        r = max(p @ d for p in ball)          # 这个方向上球面鼓到哪
        g += b.mv(*(d * (r + .0002) + [0, 0, .1020])).col(C(('red!', 'yellow!', 'blue!', 'white!')[k % 4], .55, 1)).opt(ao=.1)
    s = Grp()
    s += ell(.0088, .0088, .0082, 12, 8).col(C('crimson!', .1, 1))
    s += tube(catmull([(0, 0, .0066), (.0010, 0, .0150), (.0050, 0, .0220)], 3, False), .0009, 5).col(C('brown', .3, .9))
    g += s.mv(.0020, -.0020, .1330)
    return g.mv(0, 0, .0120)          # 手握纸套那一段，离上面的球远一点


def board(c, W, H, seed):
    """瓦楞纸面：淡淡的竖楞，四边压深。"""
    c.rect(0, 0, W, H, '#E2BE90').noise(.025, 70, seed)
    for x in range(0, W, 8):
        c.glaze(lambda l: l.rect(x, 0, x + 3, H, '#CFA473'), .20)
    c.edge('#C0905C', 7, .5)


@art('carton', 192, 160, 'paint')
def _(c):
    board(c, 192, 160, 4)


@art('cartonf', 256, 184, 'paint')
def _(c):       # 正面：两个朝上的箭头、一只酒杯、一把伞
    board(c, 256, 184, 5)
    s = '#A2453F'
    for x in (150, 178):
        c.poly([(x, 66), (x + 13, 86), (x + 5, 86), (x + 5, 112), (x - 5, 112), (x - 5, 86), (x - 13, 86)], s)
    c.rect(134, 117, 194, 121, s).rect(128, 58, 200, 128, None, s, 3, 5)
    c.rect(208, 58, 242, 90, None, s, 3, 5).poly([(217, 64), (233, 64), (230, 74), (226.5, 77), (226.5, 82), (231, 84.5), (219, 84.5), (223.5, 82), (223.5, 77), (220, 74)], s)
    c.rect(208, 96, 242, 128, None, s, 3, 5).poly([(212, 113), (215, 105), (225, 101), (235, 105), (238, 113)], s).line([(225, 111), (225, 122), (221, 123.5)], s, 2.6)


@art('label', 128, 96, 'paint')
def _(c):       # 快递单：没有字，只有线和条码
    c.rect(0, 0, 128, 96, '#FFFFFF').rect(0, 0, 128, 18, '#3FA7E0').rect(8, 6, 44, 12, '#FFFFFF')
    for y, w in ((28, 70), (37, 52), (46, 62)):
        c.rect(8, y, 8 + w, y + 4, '#B9C0D6')
    c.rect(88, 26, 120, 52, None, '#E8484F', 3, 3).line([(96, 39), (102, 45), (113, 33)], '#E8484F', 3.4)
    c.barcode(8, 60, 120, 88)


@item('parcel_box', '纸箱', collider='none', yaw=26, pitch=22, frac=.84, hold=hold('chest', (0, -.28, .16), (0, 0, 0), 'FLAT'))
def _():
    g = Grp()
    b = rbox(.36, .24, .26, .006, .004, 2, 2).mv(0, -.12, 0)
    g += b.col(C('kraft', .35, .8), front=X('cartonf'), back=X('carton'), left=X('carton'), right=X('carton', flip=True), top=X('carton', rot=1), bot=X('carton'), bev=C('kraft', .6, .9))
    y = -.12
    g += rbox(.3560, .0024, .0010, z=.2597).mv(0, y, 0).col(C('brown', .3, by='k'))          # 箱盖的缝
    tape = C('butter', .75, by='k')
    g += rbox(.3606, .0480, .0016, .0004, .0004, 1, 1, z=.2594).mv(0, y, 0).col(tape)
    for s in (-1, 1):
        g += rbox(.0016, .0480, .0640, .0004, .0004, 1, 1, z=.1965).mv(s * .1800, y, 0).col(tape)
        h = prism(rrect(.0780, .0240, .0118, 4), .0022, .0008, 1)          # 两头的扣手
        g += h.rx(90).rz(90 * s).mv(s * .1796, y, .165 - .005).col(C('brown', .1, .3), bev=C('kraft', .9, by='k'))
    l = rbox(.1120, .0840, .0012, .0020, .0004, 2, 1).rx(90).mv(-.0960, -.2396, .1660)
    g += l.col(C('white', .8, by='k'), top=X('label'))
    return g


@art('furoshiki', 224, 224, 'paint')
def _(c):       # 包袱布：珊瑚红底，樱花和小点，每两格重复一次
    c.rect(0, 0, 224, 224, '#F0697A')
    for i in range(5):
        for j in range(5):
            x, y = 22.4 + i * 44.8, 22.4 + j * 44.8
            if (i + j) % 2 == 0:
                c.sakura(x, y, 17, '#FFF3EE', '#F7A6B4', rot=36 * (i % 2))
            else:
                for a, b in ((-8, 0), (8, 0), (0, -8), (0, 8)):
                    c.ell(x + a, y + b, 3.2, None, '#FFD3D2')


@item('bento_wrapped', '布包便当', collider='none', yaw=20, pitch=24, frac=.84, hold=hold('R', (.006, -.014, .022), (180, 0, 0), 'FIST', 1, 1, 1, .85, 1, 1))
def _():
    g = Grp()

    def ring(z, a, b, r, k=0):
        P = rrects(2 * a, 2 * b, r, 2, 5, 3)
        t = np.arctan2(P[:, 1] / b, P[:, 0] / a)
        return np.c_[P * (1 + k * np.cos(4 * t + PI))[:, None], np.full(len(P), z)]
    lv = [(-.1140, .070, .046, .012), (-.1115, .0790, .0545, .016), (-.0980, .0830, .0580, .018), (-.0560, .0835, .0585, .018), (-.0440, .0800, .0555, .017), (-.0385, .0660, .0440, .014, .05), (-.0300, .0400, .0290, .010, .12), (-.0200, .0200, .0165, .007, .16), (-.0110, .0122, .0110, .005, .10), (-.0020, .0110, .0100, .005)]
    p = skin([ring(*v) for v in lv], ang=62)
    for i, f in enumerate(p.F):          # 花布从顶上翻过棱往四面垂，只在竖棱那里断开
        P, n = p.V[list(f)], newell(p.V[list(f)])
        x, y, d = P[:, 0], P[:, 1], np.clip(-.0440 - P[:, 2], 0, None)
        if -.7 < n[2] < .62 and P[:, 2].mean() < -.0440:
            d = d - .1408          # 往回挪四格，花样还接得上，又不出这块贴图
            x, y = (x, np.sign(n[1]) * (.0555 + d)) if abs(n[1]) * 1.2 > abs(n[0]) else (np.sign(n[0]) * (.0800 + d), y)
        p.UV[i] = [(.5 + a / .176, .5 + b / .176) for a, b in zip(x, y)]
        p.T[i] = 'side'
    g += p.col(X('furoshiki'))
    # 结：横着缠过来的一道布，两只耳朵从两边伸出去
    k = ell(.0118, .0150, .0118, 14, 9)

    def wrinkle(V):
        t = np.arctan2(V[:, 2], V[:, 1])
        x = V[:, 0] / .0118
        return V * (1 + .10 * np.cos(x * 7.5)[:, None] * [[0, 1, 1]] - .05 * np.cos(3 * t)[:, None] * [[0, 1, 1]])
    g += k.warp(wrinkle).rz(8).mv(0, 0, .0010).col(C('knot!', .1, .9))
    for s in (-1, 1):
        L = catmull([(s * .0040, 0, .0010), (s * .0190, -.0030, .0085), (s * .0400, -.0040, .0150), (s * .0600, -.0030, .0090), (s * .0740, -.0010, -.0060)], 3, False)

        def ear(u, v, L=L, s=s):
            k = np.clip(v, 0, 1) * (len(L) - 1)
            i = np.clip(np.floor(k).astype(int), 0, len(L) - 2)
            P = L[i] + (L[i + 1] - L[i]) * (k - i)[..., None]
            w = np.interp(v, [0, .18, .5, .8, 1], [.012, .018, .034, .026, .003]) * s
            return P[..., 0], P[..., 1] + (u - .5) * w, P[..., 2] - ((u - .5) * 2) ** 2 * np.abs(w) * .22 + .0016 * np.cos(u * 9.4) * np.clip(1 - v * 2.2, 0, 1)
        g += sheet(ear, 4, 10, .0018, ang=60).col(X('furoshiki', box=(.05, .1, .30, .62)), back=X('furoshiki', box=(.5, .1, .75, .62)), edge=C('knot!', .9, by='k'))
    return g


# ---------------------------------------------------------------- 大团扇

@art('goldfish', 416, 416, 'paint')
def _(c):
    c.grad(0, 0, 416, 416, [(0, '#FFFBF0'), (.45, '#F3F8FB'), (1, '#BFE3F6')])
    for i in range(15):            # 竹骨透出来的淡印子
        a = math.radians(90 + (i - 7) * 11.5)
        c.glaze(lambda l: l.line([(208 + 26 * math.cos(a), 408 - 26 * math.sin(a)), (208 + 420 * math.cos(a), 408 - 420 * math.sin(a))], '#D8C59A', 2.6), .34)
    for x, y, r in ((116, 330, 74), (322, 118, 46), (300, 352, 40)):          # 水纹
        for k in (1, .72, .46):
            c.glaze(lambda l: l.ell(x, y, r * k, r * k * .42, None, '#6FB9E6', 4.5 * k + 1), .85)
    for x, a, h in ((44, 1, 150), (66, .6, 112), (372, -1, 120), (350, -.5, 86)):      # 水草
        P = [(x, 416), (x + 10 * a, 416 - h * .35), (x - 6 * a, 416 - h * .7), (x + 12 * a, 416 - h)]
        c.brush(P, '#58B98C', 11, 5, tip=.3)
    o, s = np.array([196, 196]), 1.18
    R = rotm('z', -24)[:2, :2]
    B = lambda pts: [tuple(o + R @ (np.array(p) * s)) for p in pts]
    fin, body, lite = '#FF8E6E', '#EF4638', '#FFB59A'
    c.blob(B([(58, -6), (92, -52), (150, -84), (168, -66), (142, -30), (128, -6), (160, 26), (164, 58), (140, 74), (96, 46), (62, 14)]), fin)      # 尾巴
    for P in ([(66, -4), (104, -38), (152, -72)], [(68, 2), (112, -8), (134, -10)], [(68, 6), (106, 32), (146, 60)]):
        c.brush(B(P), lite, 7, 3)
    c.blob(B([(-30, -40), (-8, -78), (34, -84), (54, -62), (34, -34)]), fin).brush(B([(-6, -46), (12, -72), (36, -76)]), lite, 5, 3)
    c.blob(B([(-18, 34), (-26, 66), (-4, 82), (14, 62), (12, 36)]), fin).blob(B([(26, 28), (30, 54), (50, 62), (56, 38), (46, 22)]), fin)
    c.blob(B([(-92, 2), (-74, -28), (-34, -46), (20, -42), (62, -14), (72, 0), (60, 14), (18, 38), (-36, 42), (-76, 28)]), body)
    c.blob(B([(-86, 12), (-60, 14), (-10, 22), (44, 12), (18, 34), (-36, 39), (-72, 28)]), '#FFE3D2')
    for x in (-24, -2, 20, 42):
        for y in (-22, -4):
            c.glaze(lambda l: l.brush(B([(x - 6, y - 9), (x + 5, y), (x - 6, y + 9)]), '#C22B34', 4, 4), .75)
    c.blob(B([(-52, -40), (-44, -12), (-56, 18), (-40, 24), (-34, -8), (-40, -44)]), '#D83436')
    c.blob(B([(-40, 6), (-22, 2), (-4, 18), (-14, 32), (-34, 22)]), lite)
    c.ell(*B([(-69, -8)])[0], 13, None, '#FFFFFF').ell(*B([(-71, -8)])[0], 8, None, '#2B2747').ell(*B([(-74, -12)])[0], 3, None, '#FFFFFF')
    for x, y, r in ((74, 120, 13), (98, 92, 8), (62, 86, 5.5)):          # 气泡
        c.ell(x, y, r, None, '#EAF7FF', '#6FB9E6', 3.4)
    c.ell(208, 208, 205, None, None, '#E8484F', 15).ell(208, 208, 189, None, None, '#FFFFFF', 4)


@item('paper_fan_shop', '大团扇', collider='none', yaw=16, pitch=12, frac=.86, hold=hold('R', (0, -.026, .0145), (-80, 90, 0), 'FIST', .80, .82, .80, .75, 1, 1))
def _():
    g = Grp()
    zc, R = .172, .130
    d = prism(circle(R, 44, a0=-90), .0026, .0008, 1)
    disc(d, 'top', R)
    planar(d, ['bot'], ((-1, 0, 0), (0, 1, 0)), rect=(-R, -R, R, R))
    g += d.mv(0, 0, -.0013).rx(90).mv(0, 0, zc).col(C('crimson'), top=X('goldfish'), bot=X('goldfish')).opt(ao=.15)
    t = np.arange(44) / 44 * TAU
    g += tube(np.stack([R * np.cos(t), 0 * t, zc + R * np.sin(t)], 1), .0030, 5, True).col(C('crimson', .3, .9)).opt(ao=.5)
    # 柄：一段竹子，上头劈开夹住扇面，再穿一根弓形的竹片
    g += bamboo(.0098, .0092, -.076, .052, (-.030,), 12)
    for s in (-1, 1):
        g += prism(catmull([(0, .034), (.0088, .050), (.0052, .078), (0, .086), (-.0052, .078), (-.0088, .050)], 3), .0030, .0009, 1).rx(90).mv(0, s * .0030 + .0015, 0).col(C('sand', .3, .9))
    W = bez((-.092, 0, .102), (-.045, 0, .058), (0, 0, .053), (.045, 0, .058), (.092, 0, .102), n=12)
    g += tube(W, .0030, 6, up=(0, -1, 0), scale=np.interp(np.linspace(0, 1, 13), [0, .12, .5, .88, 1], [.4, .9, 1.25, .9, .4])).col(C('tan', .3, .95))
    g += cord(hoop(.0112, .0460, n=16), .0019, 'rope_red', 5, 4, 16, True)
    g += cord(catmull([(0, 0, -.074), (0, 0, -.086), (.001, 0, -.098)], 3, False), .0016, 'rope_red', 5, 4, 6)
    g += tassel(.034, .0052, 'crimson', 'gold', 9).mv(.001, 0, -.0950)
    return g

# ---------------------------------------------------------------- 雨伞（贴图单占 print1 这一页，别的件的图集才不会跟着变）

def cloth_panel(c, base, dark, light, hem=None, inside=False):
    """一片伞布：上头是伞顶，下头是伞边，左右两条是缝。inside 是从底下看的那面，布当中透一点光。"""
    c.grad(0, 0, c.w, c.h, [(0, dark), (.22, mix(base, dark, .35)), (.60, base), (1, base)])
    if inside:
        c.glaze(lambda l: l.blob([(c.w * .5, c.h * .16), (c.w * .80, c.h * .92), (c.w * .5, c.h * .99), (c.w * .20, c.h * .92)], light), .5, 9)
    else:
        c.glaze(lambda l: l.poly([(c.w * .26, c.h * .30), (c.w * .40, c.h * .30), (c.w * .36, c.h), (c.w * .12, c.h)], light), .34, 3)
    if hem:
        c.rect(0, c.h * hem[0], c.w, c.h, hem[1])
        if len(hem) > 2: c.rect(0, c.h * hem[0] - 5, c.w, c.h * hem[0] - 2, hem[2])
    for x, s in ((0, 1), (c.w, -1)):
        c.line([(x, 0), (x, c.h)], dark, 7, cap=False)
        c.line([(x + s * 6, 0), (x + s * 6, c.h)], mix(base, light, .6), 1.6, cap=False)


CLOTH = dict(navy=('#33406F', '#232B52', '#4C5C95'), rose=('#CE9DA6', '#AD7986', '#E6C2C7'), kid=('#FFD04A', '#EFA631', '#FFE68F'), wash=('#5A6A94', '#47547E', '#8493B8'))
art('nv_out', 128, 192, 'print1')(lambda c: cloth_panel(c, *CLOTH['navy'], (.955, '#4C5C95')))
art('nv_in', 128, 192, 'print1')(lambda c: cloth_panel(c, '#3B4980', '#28315C', '#5D70AE', inside=True))
art('rs_out', 128, 192, 'print1')(lambda c: cloth_panel(c, *CLOTH['rose'], (.885, '#FFFAF6', '#FFFAF6')))
art('rs_in', 128, 192, 'print1')(lambda c: cloth_panel(c, '#D9ABB3', '#B98591', '#F0D0D3', (.885, '#FFF6F1', '#FFF6F1'), True))
art('kd_out', 128, 192, 'print1')(lambda c: cloth_panel(c, *CLOTH['kid']))
art('kd_in', 128, 192, 'print1')(lambda c: cloth_panel(c, '#FFD65E', '#F0AE3C', '#FFEFA8', inside=True))


@art('kd_whale', 128, 240, 'print1')
def _(c):       # 小鲸鱼那几片；伞布越往上越窄，画在靠边的地方才不变形
    cloth_panel(c, *CLOTH['kid'])
    c.whale(66, 182, 42, '#4F8DD8', '#FFFFFF', '#2C3155', spout='#FFFFFF')


@art('st_out', 128, 192, 'print1')
def _(c):       # 洗旧了的藏青：一块一块发白，靠缝和伞边褪得最多
    cloth_panel(c, *CLOTH['wash'], (.955, '#8493B8'))
    c.noise(.05, 30, 7)
    q = np.random.default_rng(5)
    for _ in range(9):
        x, y, r = q.uniform(10, 118), q.uniform(70, 186), q.uniform(9, 24)
        c.glaze(lambda l: l.ell(x, y, r, r * 1.5, '#94A2C4'), .20, 6)


# 冬天的星星：赤经（时）、赤纬（度）、几等
SKY_STARS = dict(betel=(5.92, 7.4, .5), rigel=(5.24, -8.2, .1), bella=(5.42, 6.3, 1.6), saiph=(5.80, -9.7, 2.0), al1=(5.68, -1.9, 1.8), al2=(5.60, -1.2, 1.7), al3=(5.53, -.3, 2.2), meissa=(5.58, 9.9, 3.3),
                 sirius=(6.75, -16.7, -1.4), mirzam=(6.38, -18.0, 2.0), wezen=(7.14, -26.4, 1.8), adhara=(6.98, -29.0, 1.5), aludra=(7.40, -29.3, 2.4), procyon=(7.65, 5.2, .3), gomeisa=(7.45, 8.3, 2.9),
                 pollux=(7.76, 28.0, 1.1), castor=(7.58, 31.9, 1.6), alhena=(6.63, 16.4, 1.9), mebsuta=(6.73, 25.1, 3.0), tejat=(6.38, 22.5, 2.9), wasat=(7.34, 22.0, 3.5), mekbuda=(7.07, 20.6, 3.8),
                 aldeb=(4.60, 16.5, .9), elnath=(5.44, 28.6, 1.7), tianguan=(5.63, 21.1, 3.0), hya1=(4.33, 15.6, 3.6), hya2=(4.48, 19.2, 3.5), taulam=(4.01, 12.5, 3.4), alcy=(3.79, 24.1, 2.9),
                 capella=(5.28, 46.0, .1), menkal=(5.99, 44.9, 1.9), mahasim=(5.99, 37.2, 2.6), hassaleh=(4.95, 33.2, 2.7), almaaz=(5.03, 43.8, 3.0), arneb=(5.55, -17.8, 2.6), nihal=(5.47, -20.8, 2.8), lepmu=(5.22, -16.2, 3.3), lepep=(5.09, -22.4, 3.2),
                 mirfak=(3.41, 49.9, 1.8), algol=(3.14, 41.0, 2.1), adid=(3.96, 40.0, 2.9), atik=(3.90, 31.9, 2.9))
SKY_LINES = '''betel bella al3 al2 al1 betel|bella meissa betel|al1 saiph rigel al3|sirius mirzam|sirius wezen aludra|wezen adhara|procyon gomeisa|pollux castor mebsuta tejat|pollux wasat mekbuda alhena
 aldeb hya1 taulam|hya1 hya2 elnath|aldeb tianguan|capella menkal mahasim elnath hassaleh almaaz capella|arneb nihal lepep lepmu arneb|mirfak adid atik|mirfak algol'''


@art('starmap', 512, 512, 'print1')
def _(c):       # 里子：抬头看的那一片冬天的星空，东在北的左手边；橘色的那颗是参宿四。整张转 22.5 度，猎户座正好落在两根伞骨当中
    c.rect(0, 0, 512, 512, '#222C5C').ell(256, 256, 250, None, '#27336A').ell(256, 256, 178, None, '#2D3B79').ell(256, 256, 104, None, '#344488')
    r0, d0, S, w0 = 5.75 * PI / 12, rad(18), 256 / rad(50), rotm('z', 22.5)[:2, :2]

    def at(ra, de):          # 等距方位投影
        a, d = ra * PI / 12 - r0, rad(de)
        k = math.acos(math.sin(d0) * math.sin(d) + math.cos(d0) * math.cos(d) * math.cos(a))
        f = S * (k / math.sin(k) if k > 1e-6 else 1)
        return tuple(256 - f * w0 @ (math.cos(d) * math.sin(a), math.cos(d0) * math.sin(d) - math.sin(d0) * math.cos(d) * math.cos(a)))
    q = np.random.default_rng(17)
    for w in (92, 52):          # 冬天的银河，从东南往西北淡淡一条
        c.glaze(lambda l: l.curve([at(*v) for v in ((8.2, -44), (7.5, -22), (6.9, 0), (6.2, 18), (5.3, 34), (4.0, 48), (2.4, 58))], '#8FA6E6', w), .17, 9)
    for _ in range(150):
        x, y = q.uniform(8, 504, 2)
        c.ell(x, y, q.choice([.9, 1.2, 1.7], p=[.5, .35, .15]), None, q.choice(['#AEBEF0', '#DCE6FF', '#8CA0DE']))
    for L in SKY_LINES.replace('\n', '|').split('|'):
        Q = [np.array(at(*SKY_STARS[n][:2])) for n in L.split()]
        for a, b in zip(Q, Q[1:]):          # 连线两头离星星留一点空
            u = unit(b - a)
            c.line([a + u * 6, b - u * 6], '#CBD9FF', 2.8)
    for n, (ra, de, m) in SKY_STARS.items():
        x, y = at(ra, de)
        r = 8.4 - 1.4 * max(m, 0)
        s, g = ('#FF9A3C', '#FFB765') if n == 'betel' else ('#FFFBE8', '#9DB4F4')
        if n == 'betel': r = 11
        c.glaze(lambda l: l.ell(x, y, r * 1.9, None, g), .45, 2.5)
        if m < 1.3:
            c.poly([(x + rr * math.cos(t), y + rr * math.sin(t)) for rr, t in ((r * (1.75 if j % 2 == 0 else .62), j * PI / 4 + PI / 2) for j in range(8))], s)
        c.ell(x, y, max(r * .72, 2.3), None, s)
        if n == 'betel': c.ell(x, y, 3.4, None, '#FFE3B0')


@art('oil_out', 64, 256, 'print1')
def _(c):       # 油纸一格：朱红，当中一圈白，伞顶一圈深的；纸里透出竹骨的印子
    c.grad(0, 0, 64, 256, [(0, '#B32E2C'), (.14, '#CF3F33'), (.5, '#E04F3B'), (1, '#D94634')])
    c.rect(0, 128, 64, 178, '#FFF4E3').rect(0, 125, 64, 128, '#B8352F').rect(0, 178, 64, 181, '#B8352F')
    c.rect(0, 243, 64, 256, '#B02B2C')
    for x in (0, 64): c.glaze(lambda l: l.line([(x, 0), (x, 256)], '#7E1F28', 7, cap=False), .55)


@art('oil_in', 64, 256, 'print1')
def _(c):       # 从底下看：光透过来，比外头亮
    c.grad(0, 0, 64, 256, [(0, '#C23A30'), (.3, '#E8593F'), (.8, '#F4714E'), (1, '#E65A42')])
    c.rect(0, 128, 64, 178, '#FFF1D8').rect(0, 243, 64, 256, '#C23A32')
    c.glaze(lambda l: l.rect(20, 0, 44, 256, '#FFE2B8'), .22, 6)


@art('tape', 64, 32, 'print1')
def _(c):       # 橘色胶带，压着一道接口
    c.grad(0, 0, 64, 32, ['#FFB45E', '#FF9330', '#EF7A22']).line([(40, 0), (46, 32)], '#D9651B', 2.2, cap=False)


def canopy(R, H, z0, n=8, nu=4, nv=5, scallop=.05, hem=.013, th=.0016, hth=.0040, ang=13, win=(), pic=()):
    """撑开的伞面：里外两层加一圈包边，是一整个封闭的薄壳。伞骨在 0、360/n…度，两根骨头当中的布绷直了，伞边往里弯。
    返回 (伞面, 骨架上的点(角度, 从顶到边 0..1, 往里退多少))。标签 out in hem；win 是透明的那几片，pic 是印花的那几片。"""
    q = 2 * math.atan(H / R)
    S = R / math.sin(q)

    def rib(t, d=0.):
        return (S - d) * np.sin(q * t), z0 + H - S + (S - d) * np.cos(q * t)

    def bone(a, t, d):
        r, z = rib(t, d)
        return np.array([r * math.cos(a), r * math.sin(a), z])

    def ring(t, d):
        r, z = rib(t, d)
        A = np.arange(n) / n * TAU
        P = np.stack([r * np.cos(A), r * np.sin(A)], 1)
        Q = np.roll(P, -1, 0)
        u = (np.arange(nu) / nu)[None, :, None]
        k = 4 * u * (1 - u) * scallop * t ** 2.5
        V = (P[:, None] * (1 - u) + Q[:, None] * u) * (1 - k)
        return np.concatenate([V, z + np.broadcast_to(k, (n, nu, 1)) * r * math.tan(q * t) * .8], 2).reshape(-1, 3)
    e = 1 - hem / (S * q)
    m = e + (1 - e) * .35
    T = [.014 / (S * q), *(np.linspace(0, 1, nv + 1)[1:-1] ** .9 * e), e]
    lay = [(t, th, 'in') for t in T[:-1]] + [(e, th, 'hem'), (m, hth * .75, 'hem'), (1, hth * .25, 'hem'), (m, -hth * .25, 'hem'), (e, 0, 'out')] + [(t, 0, 'out') for t in T[-2::-1]]
    p = skin([ring(t, d) for t, d, _ in lay], [k for *_, k in lay[:-1]], 'cap', 'cap', ang=ang)
    N = n * nu
    for i, k in enumerate(p.T):
        if k not in ('in', 'out'): continue
        a, b = lay[i // N][0] / e, lay[i // N + 1][0] / e
        j = i % N
        s, u0, u1 = j // nu, (j % nu) / nu, (j % nu + 1) / nu
        if k == 'in': u0, u1 = 1 - u0, 1 - u1
        p.UV[i] = [(u0, 1 - a), (u1, 1 - a), (u1, 1 - b), (u0, 1 - b)]
        if s in win: p.T[i] = 'win'
        elif k == 'out' and s in pic: p.T[i] = 'pic'
    return p, bone


def jhandle(r=.0098, top=.080, low=-.088, R=.034):
    """J 形弯柄，弯头朝正面。原点在弯头往上一拳。"""
    a = np.radians(np.linspace(0, 188, 10))
    P = np.vstack([[(0, 0, top), (0, 0, .03), (0, 0, low + .03)], np.stack([0 * a, -R + R * np.cos(a), low - R * np.sin(a)], 1)])
    return tube(P, r, 8, up=(1, 0, 0), round_ends=True, scale=[.92, 1, .97, *np.linspace(1, 1.10, 10)])


def umbrella(R, H, z0, frame, tip, grip, shaft, ribs=.0021, thick=.0098, **k):
    """伞面以外的全部：杆、八根骨、八根撑条、滑套、伞尖、弯柄。frame tip grip shaft 是各处的颜色。返回 (整把, 伞面)。"""
    g = Grp()
    p, bone = canopy(R, H, z0, **k)
    g += p.opt(ao=.35)
    top = z0 + H
    g += tube([(0, 0, .070), (0, 0, top + .004)], .0046, 8).col(shaft)
    end = C('brown', .3) if isinstance(grip, X) else grip
    g += jhandle(thick).col(grip, cap0=end, cap1=end)
    g += lathe([(0, .076, 'bot'), (.0108, .076), (.0112, .080), (.0100, .088), (0, .089)], 8, 60).col(tip)
    zr = z0 + .012
    for i in range(8):
        a = i / 8 * TAU
        d = np.array([math.cos(a), math.sin(a), 0])
        g += tube([bone(a, t, .0016 + ribs * .8) for t in (.045, .30, .55, .80)] + [bone(a, .990, .0022)], ribs, 4).col(frame).opt(ao=.3)
        g += tube([bone(a, .985, .001), bone(a, 1, .001) + d * .002, bone(a, 1, .001) + d * .010, bone(a, 1, .001) + d * .015], .0044, 4, scale=[.7, 1, .85, .35]).col(tip).opt(ao=.3)
        g += tube([d * .011 + [0, 0, zr], bone(a, .50, .0016 + ribs * 1.8)], ribs * .9, 4).col(frame).opt(ao=.3)
    g += lathe([(.0040, zr - .036), (.0088, zr - .034), (.0084, zr - .010), (.0136, zr - .007), (.0136, zr + .006), (.0040, zr + .008)], 8).col(frame).opt(ao=.4)          # 滑套
    g += lathe([(.0040, top - .022), (.0136, top - .020), (.0136, top - .008), (.0040, top - .004)], 8).col(frame).opt(ao=.4)
    g += lathe([(0, top - .003, 'bot'), (.0200, top - .0035), (.0195, top + .0025), (.0066, top + .006), (.0058, top + .040), (.0040, top + .052), (0, top + .054)], 8, 50).col(tip)
    return g, p


UMB = dict(collider='none', yaw=24, pitch=6, frac=.88, hold=hold('R', (0, -.026, .0150), (-84, 90, 0), 'FIST', .79, .82, .80, .75, 1, 1))


@item('umbrella_clear', '透明长柄伞', **UMB)
def _():
    w = C('white!', .45, 1)
    g, p = umbrella(.510, .205, .620, w, C('white!', .6, 1), C('white!', .2, .95), C('white!', .4, 1))
    p.col('M_HW_Glass', hem=C('white', .92, by='k'), cap=C('white', .9, by='k'))
    return g


@item('umbrella_navy', '藏青布伞', **UMB)
def _():
    g, p = umbrella(.510, .185, .620, M('steel'), M('steel'), X('woodd', rot=1), M('steel'))
    p.col(X('nv_out'), **{'in': X('nv_in', mat='M_HW_Lining')}, hem=C('navy2', .62, by='k'), cap=C('navy2'))
    return g


@item('umbrella_rose', '灰粉色的伞', **UMB)
def _():
    g, p = umbrella(.510, .195, .620, C('white', .4, .95), M('gold'), X('woodl', rot=1), M('gold'))
    p.col(X('rs_out'), **{'in': X('rs_in', mat='M_HW_Lining')}, hem=C('white', .92, by='k'), cap=C('white', .8, by='k'))
    return g


@item('umbrella_kid', '小朋友的黄伞', **{**UMB, 'hold': hold('R', (0, -.025, .0138), (-84, 90, 0), 'FIST', .82, .85, .83, .78, 1, 1)})
def _():
    g, p = umbrella(.390, .170, .450, C('white', .4, .95), C('sky!', .4, .95), C('sky!', .15, .95), C('white!', .4, 1), thick=.0084, win=(5, 6), pic=(0, 2, 4, 7))
    p.col(X('kd_out'), pic=X('kd_whale'), win='M_HW_Glass', **{'in': X('kd_in', mat='M_HW_Lining')}, hem=C('white', .92, by='k'), cap=C('yellow!'))
    return g


@item('umbrella_stars', '里子是星空的伞', **{**UMB, 'pose': (('z', 20), ('x', -62))})
def _():
    g, p = umbrella(.510, .185, .620, C('white', .35, .9), M('steel'), X('woodd', rot=1), M('steel'))
    planar(p, ['in'], ((-1, 0, 0), (0, 1, 0)), rect=(-.51, -.51, .51, .51))          # 伞边朝正面的那头是南
    p.col(X('st_out'), **{'in': X('starmap', mat='M_HW_Lining')}, hem=C('navy2', .85, by='k'), cap=C('navy2'))
    g += lathe([(.0096, .0520, 'edge'), (.0110, .0525, 'side'), (.0110, .0685, 'edge'), (.0096, .0690)], 10).col(X('tape'), edge=C('amber', .3))
    return g


@item('umbrella_paper', '油纸伞', **UMB)
def _():
    g = Grp()
    R, H, z0, n = .510, .155, .620, 22
    p, bone = canopy(R, H, z0, n, 1, 4, 0, .010, .0014, .0030, 8)
    g += p.col(X('oil_out'), **{'in': X('oil_in', mat='M_HW_Lining')}, hem=C('crimson', .6, by='k'), cap=C('crimson')).opt(ao=.3)
    g += bamboo(.0104, .0082, -.150, z0 + H - .004, (-.100, .200, .440), 8)
    zr = z0 + .004
    for i in range(n):          # 竹骨一扁条一扁条的，撑条细一点
        a = i / n * TAU
        d, up = np.array([math.cos(a), math.sin(a), 0]), (0, 0, 1)
        g += tube([bone(a, .05, .0044), bone(a, .52, .0044), bone(a, .990, .0034)], .0026, 4, ry=.0032, up=up).col(C('sand', .3, .95)).opt(ao=.3)
        g += tube([d * .014 + [0, 0, zr], bone(a, .52, .0066)], .0022, 3, up=up).col(C('tan', .5, 1)).opt(ao=.3)
    g += lathe([(.0070, zr - .030), (.0125, zr - .028), (.0170, zr - .010), (.0170, zr + .006), (.0070, zr + .008)], 14).col(C('wood', .2, .9)).opt(ao=.4)
    g += lathe([(.0070, z0 + H - .030), (.0190, z0 + H - .026), (.0190, z0 + H - .008), (.0070, z0 + H - .004)], 14).col(C('wood', .2, .9)).opt(ao=.4)
    g += tube([bone(i / n * TAU, .52, .0095) for i in range(n)], .0016, 3, True).col(C('butter', .5, 1)).opt(ao=.2)          # 穿撑条的彩线
    g += lathe([(0, z0 + H - .002, 'bot'), (.0420, z0 + H - .0050), (.0410, z0 + H + .0030), (.0140, z0 + H + .0150), (.0125, z0 + H + .0360), (.0090, z0 + H + .0440), (0, z0 + H + .0460)], 14, 50).col(C('ink', .15, .95))
    for z in (.0560, .0615):          # 握手上头缠的藤
        g += torus(.0103, .0030, 10, 4).mv(0, 0, z).col(C('crimson!', .3, .95))
    return g


# ---------------------------------------------------------------- 站员的怀表

@art('raildial', 160, 160, 'print1')
def _(c):       # 表盘：白珐琅，只有刻度；下面的小秒盘
    c.rect(0, 0, 160, 160, '#FFFDF4').ell(80, 80, 77, None, None, '#D9C7A0', 3).ell(80, 80, 66, None, None, '#3A416C', 1.4)
    for k in range(60):
        a = rad(k * 6)
        r1, r0, w = (74, 66, 1.3) if k % 5 else (74, 48 if k % 15 == 0 else 54, 6.4 if k % 15 == 0 else 4.2)
        c.line([(80 + r * math.sin(a), 80 - r * math.cos(a)) for r in (r1, r0)], '#2C3155', w, cap=False)
    c.ell(80, 108, 15, None, '#F2E8D2', '#B9A172', 1.5).line([(80, 108), (80, 96)], '#E8484F', 2).ell(80, 108, 2.2, None, '#E8484F')


@art('link', 32, 48, 'print1')
def _(c):       # 链子一节，当中是孔
    c.rect(0, 0, 32, 48, '#E9B752').rect(9, 7, 23, 41, '#6E4526', r=7).rect(2, 3, 6, 45, '#FFEDB4').rect(26, 3, 30, 45, '#C48A3A')


@item('pocket_watch', '黄铜怀表', collider='none', yaw=-16, pitch=14, frac=.86, hold=hold('R', (-.004, .004, .002), (0, 0, 48), 'OPEN', .10, .10, .14, .18, .1, .3, .2))
def _():
    b = Grp()          # 平放着做：表盘朝 +z，十二点朝 +y；最后立起来
    p = lathe([(0, 0, 'side'), (.0150, .0003), (.0212, .0030), (.0230, .0058), (.0228, .0076, 'rim'), (.0208, .0096, 'rim'), (.0196, .0098, 'in'), (.0188, .0080, 'dial'), (0, .0080)], 22, 50)
    b += disc(p, 'dial', .0190).col(M('brass'), rim=M('gold'), dial=X('raildial'), **{'in': C('brass', .2, .8)}).opt(ao=.35)
    for P, z in (([(-.0011, -.0024), (.0011, -.0024), (.0015, .0066), (0, .0098), (-.0015, .0066)], .0085), ([(-.0008, -.0034), (.0008, -.0034), (.0010, .0100), (0, .0152), (-.0010, .0100)], .0091)):          # 二十三点五十八分，末班车的钟点
        h = prism(P, .0004).mv(0, 0, z - .0002).col(C('navy!', .3, by='k'))
        b += h.rz(1 if z < .009 else 12)
    b += lathe([(0, .0078, 'bot'), (.0014, .0078), (.0012, .0098), (0, .0101)], 7, 60).col(M('gold'))
    # 表冠、提环
    b += tube([(0, .0218, .0052), (0, .0262, .0052)], .0024, 6).col(M('brass'))
    b += lathe([(0, 0, 'bot'), (.0036, 0), (.0040, .0010), (.0038, .0044), (0, .0050)], 10, 30).rx(-90).mv(0, .0256, .0052).col(M('gold'))
    b += tube(catmull([(-.0030, .0250, .0052), (-.0078, .0300, .0052), (-.0048, .0374, .0052), (0, .0392, .0052), (.0048, .0374, .0052), (.0078, .0300, .0052), (.0030, .0250, .0052)], 1, False), .0011, 4).col(M('gold'))
    # 翻开的表盖：铰在九点那边
    lid = lathe([(0, .0008, 'in'), (.0208, 0, 'lip'), (.0226, -.0006, 'side'), (.0230, .0008), (.0205, .0030), (.0130, .0046), (0, .0052)], 22, 40)
    lid = grp(disc(lid, 'in', .0208).col(M('brass'), lip=M('gold'), **{'in': C('gold', .74, by='k')}))
    for r in (.0165, .0110):          # 盖里车出来的两圈
        z = .0008 * (1 - r / .0208)
        lid += torus(r, .0003, 22, 3).mv(0, 0, z).col(C('brass', .3, by='k'))
    b += lid.mv(0, 0, .0108).ry(-122, (-.0236, 0, .0100))
    b += tube([(-.0236, -.0048, .0096), (-.0236, .0048, .0096)], .0013, 6).col(M('gold'))
    # 链子：从提环翻过食指那边的手沿，照表盘朝自己仰十六度时的竖直方向垂下去
    d = np.array([0, -math.sin(rad(16)), -math.cos(rad(16))])
    a = np.array([0, .0640, -.0060])
    n = 27
    Q = resample(catmull([(0, .0392, .0052), (0, .0500, .0068), (0, .0600, .0030), a, *(a + d * t for t in (.03, .06, .09, .122))], 8, False), n * 10 + 1)
    P = Q[[i * 10 + j for i in range(n) for j in (1, 9)]]          # 一节两圈截面，扁的方向一节一换
    k = np.repeat(np.arange(n) % 2, 2)
    c = sweep(circle(1, 4, a0=45), P, up=(1, 0, 0), scale=np.where(k, .0025, .0009), sy=np.where(k, .0009, .0025), ang=30)
    for i, t in enumerate(c.T):
        if t == 'side' and i // 4 % 2 == 0:
            if np.linalg.norm(c.V[c.F[i][1]] - c.V[c.F[i][0]]) > .002: c.T[i], c.UV[i] = 'link', [(0, 0), (1, 0), (1, 1), (0, 1)]
    b += c.col(C('brass', .3, .8, by='n'), link=X('link'), cap0=C('brass'), cap1=C('brass')).opt(ao=.25)
    e = P[-1]
    b += lathe([(0, -.0030, 'bot'), (.0022, -.0018), (.0022, .0100), (.0010, .0118), (0, .0120)], 6, 50).mv(0, 0, -.0100).rx(-16).at(e).col(M('gold'))
    return b.rx(90)


# 「环线」里停住的那只表：同一只怀表，链子上套着一圈细影子，是条小蛇，咬着自己的尾巴
@item('pocket_watch_loop', '缠着影子的怀表', collider='none', yaw=-16, pitch=14, frac=.86, hold=hold('R', (-.004, .004, .002), (0, 0, 48), 'OPEN', .10, .10, .14, .18, .1, .3, .2))
def _():
    b = ITEMS['pocket_watch']['fn']()
    d = np.array([0, -math.sin(rad(16)), -math.cos(rad(16))])
    m = np.array([0, .0640, -.0060]) + d * .046          # 套在链子的这一处
    n = d + np.array([.35, 0, 0]); n /= np.linalg.norm(n)
    u = np.cross(n, (0, 1, 0)); u /= np.linalg.norm(u); v = np.cross(n, u)
    k = 48; s = np.linspace(0, 1, k + 1); w = s * (TAU + .22)          # 多转一点点：嘴叼住尾巴尖
    r = .0115 + .0006 * np.sin(w * 5)
    m = m + u * .0088          # 挂在链子上，不是悬空套着
    path = [m + (u * math.cos(q) + v * math.sin(q)) * g + n * (.0010 * max(0, e - .94) / .06) for q, g, e in zip(w, r, s)]
    c = sweep(circle(1, 6), path, up=n, scale=np.interp(s, [0, .15, .60, .88, .92, .96, 1], [.0004, .0012, .0021, .0019, .0033, .0030, .0016]))
    for i, t in enumerate(c.T):
        if t == 'side' and i // 6 % 6 == 0: c.T[i] = 'band'
    b += grp(c.col(C('ink', .15, .8), band=C('matcha!', .5, .95), cap0=C('ink'), cap1=C('ink'))).rx(90)
    return b


ORDER = '''broom_bamboo broom_lying noodle_strainer cook_chopsticks ladle_soup spatula kettle_drip dripper_set tray_round cup_paper mug mug_empty cloth_wipe tweezers loupe_eye watch_open lot_box lot_stick
 flashlight crystal_ball watering_hose dough dango_stick icecream_cone paper_fan_shop parcel_box bento_wrapped
 umbrella_clear umbrella_navy umbrella_rose umbrella_kid umbrella_paper umbrella_stars pocket_watch pocket_watch_loop'''.split()
