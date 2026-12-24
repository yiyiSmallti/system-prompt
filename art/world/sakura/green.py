"""草地上的东西：路缘草边、野花斑、杜鹃丛、麦田、草坡上的汀步和石墙、树下环椅、彩旗、凉亭、草垛。"""
from furnish import *
from plan import *
from street import smooth3

UP = (0., 0., 1.)
_G = {}
BLOCK = [(-40.4, -26.9, 23.4, 40.2), (-41.4, -32.6, -44.0, -33.8), (-32.2, -26.8, 17.2, 21.0), (17.6, 18.4, -70, 70)]   # 菜畦、花房、工具棚、东岸绿篱


def survey(Z, H):
    """把铺地、楼、水渠刷黑，剩下的就是草。之后 grass(x, y) 给出离最近的非草地还有几米"""
    from PIL import Image, ImageDraw
    from scipy import ndimage
    N = 1460
    im = Image.new('L', (N, N), 255)
    d = ImageDraw.Draw(im)
    for q in [z[0] for z in Z] + list(H) + [rect(*b) for b in BLOCK]:
        d.polygon([((x + 73) * 10, (y + 73) * 10) for x, y in q], fill=0)
    d.rectangle([0, 0, N - 1, N - 1], outline=0, width=4)
    _G['d'] = ndimage.distance_transform_edt(np.asarray(im) > 0) / 10


def grass(x, y):
    i, j = int((x + 73) * 10), int((y + 73) * 10)
    return float(_G['d'][j, i]) if 0 <= i < 1460 and 0 <= j < 1460 else 0.


def lay(x, y, deg=0., dz=0.):
    """贴着地形的坐标架：C 是地面法线"""
    n = ground_n(x, y)
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    A = unit(sub((c, s, 0.), mul(n, n[0] * c + n[1] * s)))
    return Frame((x, y, ground_z(x, y) + dz), A, cross(n, A), n)


# ------------------------------------------------------------------ 铺在草上的
def fringe(K, pts, h=.26, fl=.3, step=2.6):
    """沿折线长一溜草，打散硬直的边线；碰到路口、铺地自动断开"""
    r = rnd('草边', round(pts[0][0], 2), round(pts[0][1], 2), len(pts))
    K.r = 1.

    def put(a, b):
        L = math.dist(a, b)
        if L < .25:
            return
        ok = all(grass(*lerp(a, b, t)) > .01 for t in (.04, .27, .5, .73, .96))
        if L > step or (not ok and L > .8):
            m = lerp(a, b, .5)
            put(a, m)
            put(m, b)
            return
        if not ok:
            return
        w = L / (h * 16)
        u, hh = r.random() * max(0., 1 - w), h * r.uniform(.85, 1.2)
        za, zb = ground_z(*a) - .015, ground_z(*b) - .015
        pic = leaf('fringe_fl' if r.random() < fl else 'fringe')
        K.face([(*a, za), (*b, zb), (*b, zb + hh), (*a, za + hh)], pic, [UP] * 4, pic.quad(u, 0, u + w, 1), [0., 0., .25, .25])
    for a, b in zip(pts[:-1], pts[1:]):
        put(tuple(a[:2]), tuple(b[:2]))
    K.r = -1.


def drifts(K, seed, x0, x1, y0, y1, n, k=9):
    """野花成片：贴地的花斑加几丛立着的花"""
    r = rnd('花斑', seed)
    for i in range(n):
        cx, cy = r.uniform(x0, x1), r.uniform(y0, y1)
        if grass(cx, cy) < .9:
            continue
        kind, R = r.randrange(2), r.uniform(1.5, 3.2)
        for j in range(k):
            a, q = r.uniform(0, math.tau), R * math.sqrt(r.random())
            x, y, s = cx + math.cos(a) * q * 1.35, cy + math.sin(a) * q, r.uniform(.75, 1.1)
            if grass(x, y) < s * .7 or max(abs(x), abs(y)) + s * 1.42 > 72.6:
                continue
            f = lay(x, y, r.uniform(0, 360), .022 + .004 * (j % 5))
            K.r = 1.
            K.face([f.p(-s, -s), f.p(s, -s), f.p(s, s), f.p(-s, s)], leaf('mead_b' if kind else 'mead_a'), [f.C] * 4)
            K.r = -1.
            if j % 2:
                for _ in range(2):
                    u, v = x + r.uniform(-.6, .6), y + r.uniform(-.6, .6)
                    K.tuft(u, v, ground_z(u, v) - .02, r.uniform(.42, .58), r.uniform(.28, .38), leaf(r.choice(['violet', 'clover'] if kind else ['daisy', 'daisy', 'dandy'])), r.uniform(0, 90), 2, g=(0., .3), splay=.06)


def azaleas(K, spots, s=1.):
    """杜鹃丛：三五团挤在一起，前低后高"""
    for x, y, n in spots:
        r = rnd('杜鹃', x, y)
        for i in range(n):
            a, q = i * 2.4 + r.random(), .38 * math.sqrt(i) * s
            u, v = x + math.cos(a) * q, y + math.sin(a) * q
            if grass(u, v) < .25:
                continue
            k = s * r.uniform(.8, 1.1)
            K.tuft(u, v, ground_z(u, v) - .06, 1.0 * k, .82 * k, leaf(r.choice(['azal', 'azal', 'azal', 'bush_a', 'rose'])), r.uniform(0, 60), 3, g=(0., .1), splay=.10)


def wheat(K, x0, x1, y0, y1, step=1.12):
    """麦田：每丛两张斜着长的片，从上往下看也铺得满"""
    r = rnd('麦', x0, y0)
    nx, ny = int(round((x1 - x0) / step)), int(round((y1 - y0) / step))
    for i in range(nx):
        for j in range(ny):
            x, y = x0 + (x1 - x0) * (i + .5) / nx + r.uniform(-.2, .2), y0 + (y1 - y0) * (j + .5) / ny + r.uniform(-.2, .2)
            K.tuft(x, y, G - .02, 1.42 * step, r.uniform(.84, 1.04), leaf('wheat'), 45 + r.uniform(-24, 24), 2, g=(0., .45), splay=.34)


def rails(K, pts, c='wood_l', h=.95, step=2.3, solid=True):
    """两道横木的木栏"""
    for a, b in zip(pts[:-1], pts[1:]):
        n = max(1, int(round(math.dist(a, b) / step)))
        for i in range(n):
            p, q = lerp(a, b, i / n), lerp(a, b, (i + 1) / n)
            K.box(up(*p), -.055, .055, -.055, .055, 0, h + .06, P(c), .012, 'c-')
            for z in (h * .46, h * .88):
                K.bar((*p, G + z), (*q, G + z), .035, .10, P(c), 0, 'a- a+')
    K.box(up(*pts[-1]), -.055, .055, -.055, .055, 0, h + .06, P(c), .012, 'c-')
    if solid:
        K.solids.append(('wall', pts, 0, G + h + .1, .1))


def bale(K, x, y, deg, r=.62, w=1.05):
    """圆草捆"""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    f = Frame((x, y, G + r - .015), (-s, c, 0.), UP, (c, s, 0.))
    m, d = P('wheat'), P('wheat_d')
    K.lathe(f, [(0, -w / 2), (r * .93, -w / 2), (r, -w / 2 + .06), (r, w / 2 - .06), (r * .93, w / 2), (0, w / 2)], 16, m, sharp=30)
    for t in (-.26, .22):
        K.lathe(f, [(r, t), (r + .008, t + .005), (r + .008, t + .035), (r, t + .04)], 16, d, smooth=False)
    for sg in (-1, 1):                                         # 端面上一圈圈的草
        g = Frame(f.p(0, 0, sg * w / 2), mul(f.A, sg), f.B, mul(f.C, sg))
        for q in (.24, .46, .70):
            K.lathe(g, [(r * q + .03, 0), (r * q + .03, .007), (r * q, .007), (r * q, 0)], 14, d, smooth=False)
    K.solids.append(('poly', [f.p(a, 0, b)[:2] for a, b in ((-r * .8, -w / 2), (r * .8, -w / 2), (r * .8, w / 2), (-r * .8, w / 2))], 0, G + 2 * r - .1))


# ------------------------------------------------------------------ 草坡
TREE = (46.5, -46.7)                                           # 坡顶大樱花
TRAIL = smooth([(47.4, -68.4), (45.4, -63.4), (46.4, -58.4), (44.7, -54.0), (46.2, -50.0), (46.4, -48.4)], 6)
STONE = [(201., 259.), (279., 326.)]                           # 矮石墙的两段圆弧
RW = 12.6


def trail(K):
    """汀步：不规则石板，左右错着往坡顶走"""
    r = rnd('汀步')
    q, acc = [], 0.
    for a, b in zip(TRAIL[:-1], TRAIL[1:]):
        L = math.dist(a, b)
        while acc < L:
            q.append((lerp(a, b, acc / L), math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))))
            acc += .66
        acc -= L
    for i, ((x, y), deg) in enumerate(q):
        s = .15 * (1 if i % 2 else -1)
        x, y = x - math.sin(math.radians(deg)) * s, y + math.cos(math.radians(deg)) * s
        n = 7
        p = [((.31 if k % 3 else .26) * r.uniform(.88, 1.12) * math.cos(math.tau * k / n), .27 * r.uniform(.88, 1.12) * math.sin(math.tau * k / n)) for k in range(n)]
        K.prism(lay(x, y, deg + 90 + r.uniform(-14, 14)), p, -.06, .035, P(r.choice(['stone_l', 'stone', 'stone_l'])), .018)


def drywall(K):
    """坡腰的干垒石墙，上沿种花，能坐"""
    r = rnd('石墙')
    cx, cy = HILL[:2]
    zb = ground_z(cx + RW, cy)
    cs = ['stone_l', 'stone', 'stone_l', 'stone_d']
    for a0, a1 in STONE:
        for lo, hi, dep, bev, off in ((-.12, .24, .44, 0, 0.), (.245, .46, .40, .035, .5)):
            a = a0 + off * 1.4
            while a < a1:
                w = r.uniform(.46, .80)
                b = min(a1, a + math.degrees(w / RW))
                if a1 - b < 1.6:
                    b = a1
                t = math.radians((a + b) / 2)
                w = math.radians(b - a) * RW
                f = Frame((cx + math.cos(t) * RW, cy + math.sin(t) * RW, zb), (-math.sin(t), math.cos(t), 0.), (-math.cos(t), -math.sin(t), 0.), UP)
                e = r.uniform(-.02, .03)
                K.box(f, -w / 2 + .008, w / 2 - .008, -dep / 2 - e, dep / 2 + e, lo, hi + (r.uniform(-.02, .02) if bev else 0.), P(r.choice(cs)), bev, 'c-')
                a = b
        n = int(math.radians(a1 - a0) * RW / .72)
        for i in range(n):                                     # 墙后一排花
            t = math.radians(a0 + (a1 - a0) * (i + .5) / n)
            q = RW - .52 - r.uniform(0, .2)
            x, y = cx + math.cos(t) * q, cy + math.sin(t) * q
            K.tuft(x, y, ground_z(x, y) - .04, .92, r.uniform(.58, .78), leaf(['azal', 'fern', 'rose', 'fl_mix', 'azal', 'hydr'][i % 6]), math.degrees(t) + r.uniform(30, 60), 2, g=(0., .2), splay=.10)
        arc_ = [(cx + math.cos(math.radians(t)) * (RW + .28), cy + math.sin(math.radians(t)) * (RW + .28)) for t in np.linspace(a0 - .6, a1 + .6, 12)]
        fringe(K, arc_, .30, .5)
        K.solids.append(('wall', [(cx + math.cos(math.radians(t)) * RW, cy + math.sin(math.radians(t)) * RW) for t in np.linspace(a0, a1, 9)], 0, zb + .46, .46))


def ringbench(K, x, y, r0=.74, r1=1.24, z=.44):
    """绕树一圈的八角木椅"""
    f = up(x, y, ground_z(x, y))
    n = 8
    pt = lambda q, i, e=0.: (q * math.cos(math.tau * i / n + e), q * math.sin(math.tau * i / n + e))
    for i in range(n):
        g = .016
        for a, b in ((r0, (r0 + r1) / 2 - .012), ((r0 + r1) / 2 + .012, r1)):
            K.prism(f, [pt(a, i, g / a), pt(b, i, g / b), pt(b, i + 1, -g / b), pt(a, i + 1, -g / a)], z - .045, z, P('oak'), .008, bottom=True)
        for q in (r0 + .06, r1 - .07):
            h = up(*f.p(*pt(q, i))[:2], ground_z(*f.p(*pt(q, i))[:2]) - .06, math.degrees(math.tau * i / n))
            K.box(h, -.035, .035, -.035, .035, 0, f.o[2] + z - .045 - h.o[2], P('wood_d'), 0, 'c- c+')
        K.bar(f.p(*pt(r0 + .06, i), z - .085), f.p(*pt(r1 - .07, i), z - .085), .05, .08, P('wood_d'))
    K.solids.append(('poly', [f.p(*pt(r1, i))[:2] for i in range(n)], 0, f.o[2] + z))


def bunting(K, a, b, sag=.5, n=15, seed=0):
    """一串三角彩旗"""
    pts = [(*lerp(a[:2], b[:2], t), a[2] + (b[2] - a[2]) * t - sag * 4 * t * (1 - t)) for t in np.linspace(0, 1, 11)]
    K.tube(pts, .008, 4, P('white'), caps=False)
    cs = ['coral', 'sun', 'sky_d', 'mint', 'sakura', 'white']
    at = lambda t: tuple(pts[min(9, int(t * 10))][i] + (pts[min(9, int(t * 10)) + 1][i] - pts[min(9, int(t * 10))][i]) * (t * 10 - min(9, int(t * 10))) for i in range(3))
    for i in range(n):
        t = (i + .5) / n
        w = .115 / math.dist(a, b)
        p, q = at(t - w), at(t + w)
        m = lerp(p, q, .5)
        K.dface([p, (m[0], m[1], m[2] - .27), q], P(cs[(i + seed) % 6]), .012, g=[.0, .5, .0])


def pole(K, x, y, h=3.3):
    K.lathe(up(x, y, ground_z(x, y) - .05), [(.05, 0), (.038, h)], 8, P('white'))
    K.lathe(up(x, y, ground_z(x, y) - .05), [(0, h - .02), (.065, h + .03), (.07, h + .08), (0, h + .15)], 8, P('sun'))
    K.solids.append(('poly', circle(x, y, .10, 6), 0, ground_z(x, y) + 2.2))


def ptable(K, x, y, deg, k=0):
    """连椅野餐桌"""
    f = up(x, y, ground_z(x, y), deg)
    top, leg = P('oak'), P('wood_d')
    for i in range(5):
        K.box(f, -.86, .86, -.37 + i * .15, -.235 + i * .15, .70, .74, top, .008, '')
    for s in (-1, 1):
        for i in range(2):
            b = s * (.62 + i * .14)
            K.box(f, -.86, .86, b - .062, b + .062, .41, .45, top, .008, '')
        a = s * .60
        K.bar(f.p(a, -.72, .38), f.p(a, .72, .38), .05, .07, leg)
        K.bar(f.p(a, -.30, .67), f.p(a, .30, .67), .05, .06, leg)
        for t in (-1, 1):
            K.bar(f.p(a + s * .04, t * .60, 0), f.p(a + s * .04, t * .24, .67), .045, .08, leg, 0, 'a-')
    g = f.at(0, 0, .74)
    basket(K, g.at(-.48, .10, 0).turn(12), .40, .28, .20, 'cork')
    for u, v in ((-.06, -.18), (.30, .16), (.58, -.14)):
        cupset(K, *g.p(u, v), .06, ['white', 'sky_l', 'coral'][k % 3])
    K.lathe(g.at(.14, .02, 0), [(.05, 0), (.055, .16), (.045, .20), (.05, .21), (.0, .19)], 9, P('sky_l'), smooth=False)
    K.tuft(*g.p(.14, .02, .17), .30, .26, leaf('boq_a' if k else 'boq_b'), 20, 2, g=(0., .1))
    K.solids.append(('poly', [f.p(a, b)[:2] for a, b in ((-.88, -.84), (.88, -.84), (.88, .84), (-.88, .84))], 0, ground_z(x, y) + .74))


def knoll(K):
    """坡顶一棵大樱花，绕树环椅；汀步从南边小路上来，穿过两段矮石墙"""
    K.hold(46, -47)
    trail(K)
    drywall(K)
    ringbench(K, *TREE)
    x, y = TREE
    for i, (a, b) in enumerate((((39.8, -51.4), 3.3), ((53.8, -52.2), 3.3))):
        pole(K, *a, b)
        bunting(K, (*a, ground_z(*a) + b - .1), (x + (a[0] - x) * .14, y + (a[1] - y) * .14, ground_z(x, y) + 3.0), .55, 16, i * 2)
    for i, (x, y, d) in enumerate(((25.7, -41.6, 82), (58.6, -58.6, 38), (33.4, -61.6, 100))):
        K.hold(x, y)
        ptable(K, x, y, d, i)
    K.hold()


# ------------------------------------------------------------------ 凉亭
GAZEBO = (-57., -30.6)


def gazebo(K):
    """八角凉亭：石地台、木柱、藤花檐、三面坐凳"""
    x, y = GAZEBO
    K.hold(x, y)
    f = up(x, y)
    n = 8
    R = 2.45
    e = math.pi / n
    pt = lambda q, i, z=0.: f.p(q * math.cos(math.tau * i / n + e), q * math.sin(math.tau * i / n + e), z)
    wh, wd = P('white'), P('wood')
    K.ring([pt(R + .42, i)[:2] for i in range(n)], [(0, G - .02), (0, G + .035), (-.05, G + .05), (-.20, G + .05), (-.22, G + .004)], W('trim'))
    H = 2.55
    for i in range(n):
        a = pt(R, i)
        deg = math.degrees(math.tau * i / n + e)
        g = up(a[0], a[1], G, deg)
        K.box(g, -.11, .11, -.11, .11, 0, .30, W('trim'), .02, 'c-')
        K.box(g, -.065, .065, -.065, .065, .30, H, wh, .012, 'c-')
        K.box(g, -.10, .10, -.10, .10, H - .16, H, wh, .012, 'c-')
        b = pt(R, i + 1)
        K.bar((*a[:2], G + H + .08), (*b[:2], G + H + .08), .10, .16, wh, 0, 'a- a+')
        m, d = lerp(a, b, .5), unit((b[0] - a[0], b[1] - a[1]))
        for p, s in ((a, 1), (b, -1)):                         # 花牙子
            q = [(p[0] + s * d[0] * .06, p[1] + s * d[1] * .06, G + H - .52), (p[0] + s * d[0] * .50, p[1] + s * d[1] * .50, G + H + .0), (p[0] + s * d[0] * .06, p[1] + s * d[1] * .06, G + H + .0)]
            K.dface(q, wh, .035)
        if i in (3, 7):                                        # 东西两面进出
            continue
        for z in (.86, .20):
            K.bar((*a[:2], G + z), (*b[:2], G + z), .055, .05, wh, 0, 'a- a+')
        pic = leaf('rail')
        K.face([(*a[:2], G + .22), (*b[:2], G + .22), (*b[:2], G + .84), (*a[:2], G + .84)], pic, uv=pic.quad(0, 0, .98, 1))
        K.solids.append(('wall', [a[:2], b[:2]], 0, G + .95, .12))
        if i in (0, 1, 2, 4, 5, 6):                            # 坐凳
            p = [pt(R - .12, i), pt(R - .12, i + 1), pt(R - .56, i + 1), pt(R - .56, i)]
            K.prism(f, [(q[0] - x, q[1] - y) for q in p][::-1] if area2([q[:2] for q in p]) < 0 else [(q[0] - x, q[1] - y) for q in p], .40, .45, P('oak'), .01, bottom=True)
            for t in (.14, .86):
                u, v = lerp(p[0], p[1], t), lerp(p[3], p[2], t)
                K.box(up((u[0] + v[0]) / 2, (u[1] + v[1]) / 2, G, math.degrees(math.atan2(d[1], d[0]))), -.03, .03, -.17, .17, 0, .40, wd, 0, 'c- c+')
    for i in range(n):
        K.solids.append(('poly', [(pt(R, i)[0] + a, pt(R, i)[1] + b) for a, b in ((-.12, -.12), (.12, -.12), (.12, .12), (-.12, .12))], 0, G + H))
    m = W('siding')
    g = Frame((x, y, G + H), (math.cos(e), math.sin(e), 0.), (-math.sin(e), math.cos(e), 0.), UP)
    K.lathe(g, [(R + .50, .02), (R + .55, .06), (R * .66, .80), (.42, 1.52), (.30, 1.62)], n, P('navy'), smooth=False, mats=[P('white'), P('navy'), P('navy'), P('navy')])
    K.lathe(g, [(0, .50), (R * .60, .42), (R + .50, .02)][::-1], n, P('cream'), smooth=False)
    for i in range(n):                                         # 八条戗脊
        t = math.tau * i / n
        K.tube([g.p(q * math.cos(t), q * math.sin(t), z) for q, z in ((R + .57, .08), (R * .66, .82), (.40, 1.56))], .042, 5, P('navy_d'))
    K.lathe(g, [(.36, 1.52), (.36, 1.70), (.40, 1.72), (.40, 1.78), (.16, 1.88), (.10, 2.04), (.13, 2.10), (0, 2.36)], n, P('white'), sharp=30)
    r = rnd('亭')
    for i in range(n):                                         # 檐下垂几串紫藤
        a, b = pt(R + .30, i), pt(R + .30, i + 1)
        for t in (.18, .5, .82):
            p = lerp(a, b, t)
            h, w = r.uniform(.36, .62), .15
            q = r.uniform(0, math.pi)
            K.r = 1.
            for k in (0, 1):
                ax = (math.cos(q + k * 1.57) * w, math.sin(q + k * 1.57) * w, 0.)
                zt = G + H + .08
                K.face([(p[0] - ax[0], p[1] - ax[1], zt - h), (p[0] + ax[0], p[1] + ax[1], zt - h), (p[0] + ax[0], p[1] + ax[1], zt), (p[0] - ax[0], p[1] - ax[1], zt)], leaf('wist_a' if i % 2 else 'wist_b'), [UP] * 4, None, [.3, .3, 0., 0.])
            K.r = -1.
    pendant(K, x, y, G + H + .52, G + H - .34, 'brass', .20)
    K.lamp((x, y, G + H - .35), '#FFD9A0', 7, 'lantern')
    for a in (22, 68, 112, 158, 202, 248, 292, 338):
        q = math.radians(a)
        K.tuft(x + math.cos(q) * (R + .85), y + math.sin(q) * (R + .85), G - .02, .95, .62, leaf(r.choice(['hydr', 'rose', 'azal', 'fern'])), a + 45, 2, g=(0., .2), splay=.1)
    K.hold()


# ------------------------------------------------------------------ 收尾：所有草地统一长草边、铺花斑
def dress(K, H, paths):
    K.section('草木')
    for pts, h in paths:
        q = Line(pts, h)
        for s in (-1, 1):
            fringe(K, q.side(s * (h + .05)))
    for s in (-1, 1):                                          # 横街、大道人行道外沿、东岸
        for a, b in ((-72.4, -10.5), (17.7, 72.4)):
            fringe(K, [(a, s * (CROSS + .05)), (b, s * (CROSS + .05))])
        fringe(K, [(-SW - .05, s * 17.2), (-SW - .05, s * 47.)])
    fringe(K, [cp(y, 7.36) for y in np.linspace(-70, 70, 48)])
    for q in H[2:]:                                            # 墙根
        if abs(area2(q)) < 260:
            e = offset_poly(q, .05) if area2(q) > 0 else offset_poly(q[::-1], .05)
            fringe(K, e + e[:1], .28, .4)
    for a, b, w in K.hedges:                                   # 绿篱脚下
        n = unit((-(b[1] - a[1]), b[0] - a[0]))
        for s in (-1, 1):
            o = s * (w / 2 + .03)
            fringe(K, [(a[0] + n[0] * o, a[1] + n[1] * o), (b[0] + n[0] * o, b[1] + n[1] * o)], .24, .2)
    for s in (-1, 1):                                          # 围栏脚下
        for x0, x1 in ((-72., -23.), (19., 72.)):
            fringe(K, [(x0, s * 72.42), (x1, s * 72.42)])
        for y0, y1 in ((-72., -5.), (5., 72.)):
            fringe(K, [(s * 72.42, y0), (s * 72.42, y1)])
    drifts(K, 'se', 19, 70, -70, -20, 92)
    drifts(K, 'ne', 19, 70, 20, 70, 74)
    drifts(K, 'nw', -71, -24, 18, 70, 66)
    drifts(K, 'sw', -71, -24, -70, -18, 72)
    drifts(K, 'e', 47, 70, -18, 18, 22, 6)
    drifts(K, 'w', -71, -60, -18, 18, 14, 6)
    drifts(K, 'b', -24, -10, -56, 56, 16, 5)
    azaleas(K, [(42.6, -38.6, 5), (52.8, -40.0, 4), (56.0, -50.4, 5), (37.4, -46.2, 5), (30.4, -45.4, 4), (28.2, -33.0, 5), (60.2, -44.6, 4), (52.6, -63.8, 5), (38.4, -64.0, 4), (65.2, -30.6, 5), (22.8, -69.2, 4), (68.8, -44.0, 4), (33.0, -52.8, 4),
                (20.4, 48.6, 4), (30.4, 47.4, 5), (33.0, 37.4, 5), (28.6, 30.0, 5), (40.4, 27.4, 4), (57.4, 25.6, 4), (64.4, 42.0, 4), (62.6, 57.2, 5), (47.4, 59.4, 5), (34.8, 57.2, 4), (22.0, 63.6, 4), (69.8, 32.0, 4), (30.6, 64.4, 4),
                (-58.6, 24.6, 5), (-48.0, 30.4, 5), (-66.4, 34.2, 4), (-46.0, 49.2, 4), (-24.8, 48.6, 4), (-24.6, 21.4, 4), (-69.6, 14.0, 4), (-62.0, -21.6, 4), (-50.6, -38.8, 5), (-66.0, -41.6, 4), (-27.0, -30.8, 5), (-38.8, -26.8, 4), (-70.4, -58.6, 4), (-46.8, -52.0, 4), (-26.8, -66.6, 4),
                (50.2, 9.4, 4), (62.4, 15.0, 4), (49.4, -13.0, 4), (63.8, -14.8, 5)])
