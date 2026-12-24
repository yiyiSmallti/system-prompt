"""家具和摆设（上）：教室、走廊用的，加上几间房都会用到的植物、柜子、小物。
每件原点在底面中心、贴地，正面朝局部 -y。带 col 参数的会顺手放碰撞体。"""
from arch import *

BAGS = ('navy2', 'walnut', 'slate', 'redd', 'leather', 'deep')


# ---------------------------------------------------------------- 通用小件
def niche(g, x0, x1, z0, z1, y0, y1, mat, back=None, sides=True):
    """往里凹的格子：左右下上和背板五个朝里的面。"""
    t = .55
    if sides:
        g.quad((x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1), mat, n=(1, 0, 0))
        g.quad((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1), mat, n=(-1, 0, 0))
    g.quad((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), mat, n=(0, 0, 1))
    g.quad((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), mat, n=(0, 0, -1))
    g.quad((x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1), back or mat, n=(0, -1, 0))


def pull(g, x, z, y, w=.10, mat='steel', vert=False):
    """拉手：一根离开面板的小条。"""
    a, b = (.008, w / 2) if vert else (w / 2, .008)
    g.box(x - a, x + a, y - .024, y - .010, z - b, z + b, mat, b=.004)
    for q in (-1, 1):
        px, pz = (x, z + q * (w / 2 - .012)) if vert else (x + q * (w / 2 - .012), z)
        g.box(px - .005, px + .005, y - .012, y, pz - .005, pz + .005, mat, b=0, skip='fb')


def cab(g, w, d, h, mat, fronts, z0=0.0, plinth=.05, top=None, face=None, hd='steel', back=False, inner=None, topo=.012, col=True, b=.006, seam='slate'):
    """柜子。fronts = [(x0, x1, z0, z1, 种类, 拉手)]，坐标按 0–1 的比例给。种类 door/drawer/glass/open；拉手 l r t b c。"""
    x0, x1, y0, y1 = -w / 2, w / 2, -d / 2, d / 2
    zb, zt = z0 + plinth, z0 + h - (.024 if top else 0)
    if plinth:
        g.box(x0 + .015, x1 - .015, y0 + .03, y1, z0, zb, 'slate', b=0, skip='du' + ('' if back else 'b'))
    g.box(x0, x1, y0, y1, zb, zt, mat, b=b, skip='f' + ('' if back else 'b') + ('u' if top else '') + ('d' if not plinth else ''), cut=dict(z=[zb + .12]) if h > .5 else None)
    if top:
        g.box(x0 - topo, x1 + topo, y0 - topo - .006, y1, zt, zt + .024, top, b=.007, skip='' if back else 'b', grain='x')
    face, inner, t = face or mat, inner or mat, .016
    W, Z = x1 - x0, zt - zb
    for a, b_, c, e, kind, hs in fronts:
        p, q, lo, hi = x0 + W * a, x0 + W * b_, zb + Z * c, zb + Z * e
        if kind in ('door', 'drawer'):
            g.quad((p, y0 + .004, lo), (q, y0 + .004, lo), (q, y0 + .004, hi), (p, y0 + .004, hi), seam, t=.2)
            gp = .003
            g.box(p + gp, q - gp, y0 - .014, y0 + .004, lo + gp, hi - gp, face, b=.004, skip='b', grain='x' if kind == 'drawer' else 'z')
            y = y0 - .014
            if hs == 'c':
                pull(g, (p + q) / 2, (lo + hi) / 2, y, min(.12, (q - p) * .5), hd)
            elif hs == 't':
                pull(g, (p + q) / 2, hi - .05, y, min(.12, (q - p) * .5), hd)
            elif hs in 'lr':
                pull(g, p + .04 if hs == 'l' else q - .04, (lo + hi) / 2 if hi - lo < .9 else 1.0, y, .11, hd, True)
        else:
            n = .018
            g.frame(p, q, lo, hi, y0 - .002, y0 + .02, n, mat, b=.003, outer=False)
            with g.lit(.95 if kind == 'glass' else .58):
                niche(g, p + n, q - n, lo + n, hi - n, y0 + .018, y1 - .012, inner)
            if kind == 'glass':
                m = .035
                g.frame(p + .003, q - .003, lo + .003, hi - .003, y0 - .016, y0 - .003, m, face, b=.004)
                g.quad((p + m, y0 - .008, lo + m), (q - m, y0 - .008, lo + m), (q - m, y0 - .008, hi - m), (p + m, y0 - .008, hi - m), 'Glass')
                if hs in 'lr':
                    pull(g, p + .02 if hs == 'l' else q - .02, (lo + hi) / 2, y0 - .016, .09, hd, True)
    if col:
        g.solid(x0, x1, y0, y1, z0, z0 + h)


def rack(g, w, d, levels, mat, h=None, back=True, t=.022, fill=None, plinth=.06, sides=True, col=True, skipb='b', edge=.0, bk=None):
    """开放架：levels 是每层隔板的面高，h 是总高。fill(i, x0, x1, z, depth, 净高) 往每层摆东西，坐标系里 y=0 是前沿，往里是 +y。"""
    h = h or levels[-1]
    x0, x1, y0, y1 = -w / 2, w / 2, -d / 2, d / 2
    if sides:
        for a, b in ((x0, x0 + t), (x1 - t, x1)):
            g.box(a, b, y0, y1, 0, h, mat, b=.004, skip='d' + skipb, cut=dict(z=[.12]), grain='z')
    if back:
        g.quad((x0 + t, y1 - .008, plinth), (x1 - t, y1 - .008, plinth), (x1 - t, y1 - .008, h), (x0 + t, y1 - .008, h), bk or mat, n=(0, -1, 0))
    if plinth:
        g.quad((x0 + t, y0 + .02, 0), (x1 - t, y0 + .02, 0), (x1 - t, y0 + .02, plinth), (x0 + t, y0 + .02, plinth), mat, n=(0, -1, 0))
    for i, z in enumerate(levels):
        g.box(x0 + t, x1 - t, y0 + .004, y1 - (.008 if back else 0), z - t, z, mat, b=.003, skip='lr' + skipb, grain='x')
        nxt = levels[i + 1] - t if i + 1 < len(levels) else h if h > z + .05 else None
        if fill:
            with g.at(0, y0, 0):
                fill(i, x0 + t + .004, x1 - t - .004, z, d - .02, (nxt - z) if nxt else None)
    if col:
        g.solid(x0, x1, y0, y1, 0, h)


def pot(g, r, h, mat='terracotta', soil=True, rim=True, n=12, saucer=False):
    if saucer:
        g.lathe([(r * .7, 0), (r * 1.12, .012), (r * 1.12, .02), (0, .02)], mat, n=n)
    if rim:
        p = [(r * .70, 0), (r * .92, h * .78), (r * 1.02, h * .80), (r * 1.02, h * .99), (r * .90, h), (r * .88, h * .9)]
    else:
        p = [(r * .74, 0), (r * .92, h * .08), (r, h * .5), (r * .96, h), (r * .87, h), (r * .86, h * .9)]
    g.lathe(p, mat, n=n, smooth=38)
    if soil:
        g.lathe([(r * .88, h * .88), (0, h * .90)][::1], 'soil', n=n)


def bunch(g, name, n, w, h, z=0.0, tilt=(18, 62), bend=(20, 55), spread=.02, scale=(.8, 1.1), seg=2, rs=None, r0=.62, sway=.35, a0=0):
    """一丛叶子：n 片从中心往外张开。"""
    R = g.R
    names = (name,) if isinstance(name, str) else name
    for i in range(n):
        a = a0 + 360 * i / n + R.uniform(-14, 14)
        t = tilt[0] + (tilt[1] - tilt[0]) * ((i * .618) % 1)
        k = R.uniform(*scale)
        with g.at(0, 0, z, rz=a):
            with g.at(0, -spread, 0, rx=t):
                g.leaf(R.choice(names), w * k, h * k, seg=seg, bend=R.uniform(*bend), r=(r0, 1), sway=(0, sway), flip=R.random() < .5)


def pothos(g, r=.09, h=.13, mat='white', trails=3, L=.5, side=(-60, 60)):
    """垂下来的绿萝。"""
    pot(g, r, h, mat, rim=False)
    bunch(g, ('leaf1', 'leaf2', 'twig1'), 9, .13, .17, h * .9, tilt=(20, 75), bend=(20, 60))
    for i in range(trails):
        a = side[0] + (side[1] - side[0]) * (i + .5) / max(1, trails)
        with g.at(0, 0, h, rz=a):
            with g.at(0, -r * .98, .012, rx=180):
                g.leaf(('ivy1', 'ivy2')[i % 2], L * .30, L * g.R.uniform(.7, 1.1), seg=2, bend=-6, r=(1, .8), sway=(0, .4))


def fern(g, r=.12, h=.16, mat='terracotta', n=9, L=.36, name='fern', w=.20):
    pot(g, r, h, mat)
    bunch(g, name, n, w, L, h * .9, tilt=(14, 66), bend=(30, 70))


def grass_pot(g, r=.10, h=.13, mat='potw', L=.42, n=6):
    """虎尾兰一类直着长的。"""
    pot(g, r, h, mat, rim=False)
    bunch(g, 'grass', n, L * .8, L, h * .88, tilt=(2, 20), bend=(4, 16), scale=(.75, 1.05), sway=.12)


def ficus(g, H=1.7, r=.17, mat='potw', trunks=3, n=36, col=True, w=.42):
    """落地的大叶绿植：几根细干从盆里出来，枝叶从矮处一路长到顶，朝四面张开。"""
    R = g.R
    ph = r * 1.55
    pot(g, r, ph, mat, rim=False, n=16)
    tops = []
    for i in range(trunks):
        a = 360 * i / trunks + 30
        x, y = math.cos(math.radians(a)) * r * .34, math.sin(math.radians(a)) * r * .34
        q = H * (.80, .68, .74, .62)[i % 4]
        path = [(x, y, ph * .85), (x * 1.3, y * 1.3, ph + (q - ph) * .45), (x * 2.2, y * 2.2, q)]
        g.tube(path, [.013, .011, .006], 'brown', n=5, caps=(False, False))
        tops.append(path)
    for i in range(n):
        p = tops[i % trunks]
        t = (i + .5) / n
        z0 = ph + (p[2][2] - ph) * (.10 + .90 * t ** .8)
        k = min(1, max(0, (z0 - p[1][2]) / max(1e-3, p[2][2] - p[1][2])))
        bx, by = p[1][0] + (p[2][0] - p[1][0]) * k, p[1][1] + (p[2][1] - p[1][1]) * k
        with g.at(bx, by, z0, rz=137.5 * i + R.uniform(-14, 14)):
            with g.at(rx=(64 - 44 * t) + R.uniform(-8, 8)), g.at(rz=R.uniform(-48, 48)):
                k = R.uniform(.88, 1.10) * (.86 + .34 * math.sin(PI * min(1, t * 1.15))) * min(1, H / 1.5 + .12)
                g.leaf(('twig1', 'twig2')[i % 2], w * k, w * 1.08 * k, seg=2, bend=R.uniform(26, 58), r=(.70 + .14 * t, .86 + .14 * t), sway=(.1, .5), flip=i % 3 == 0)
    if col:
        g.solid(-r, r, -r, r, 0, 1.2)


def vase(g, kind='rose', n=3, mat='white', h=.16, r=.035, L=.20, s=None):
    g.lathe([(r * .72, 0), (r, h * .35), (r * .55, h * .82), (r * .72, h), (r * .60, h), (r * .45, h * .85), (0, h * .81)], mat, n=12)
    for i in range(n):
        a = 360 * i / n + 25
        t = 8 if n == 1 else g.R.uniform(10, 24)
        with g.at(0, 0, h * .8, rz=a):
            with g.at(rx=t):
                g.tube([(0, 0, 0), (0, .004, L * .6), (0, -.004, L)], .0034, 'leafg', n=4, caps=(False, False))
                with g.at(0, 0, L * .45, rz=70):
                    with g.at(rx=55):
                        g.leaf('leaf1', .045, .06, seg=1, r=(.8, 1))
                s = s or (.085 if kind == 'rose' else .095)
                for rz, rx in ((0, 62), (60, 62)):
                    with g.at(0, 0, L, rz=rz):
                        with g.at(0, 0, 0, rx=rx):
                            with g.at(0, 0, -s / 2):
                                g.leaf(kind, s, s, seg=1, r=(.95, 1), sway=(.2, .3))


def mug(g, mat='white', r=.038, h=.085, drink='brown', handle=1):
    g.lathe([(r * .86, 0), (r * .96, .006), (r, h * .5), (r, h), (r * .90, h), (r * .88, h * .85)], mat, n=12)
    g.lathe([(r * .885, h * .84), (0, h * .84)], drink, n=12)
    if handle:
        g.tube([(r * .95, 0, h * .80), (r * 1.55, 0, h * .74), (r * 1.65, 0, h * .48), (r * .95, 0, h * .25)], .0055, mat, n=5, caps=(False, False))


def pens(g, n=5, r=.032, h=.095, mat='lav'):
    g.lathe([(r * .92, 0), (r, .005), (r, h), (r * .88, h), (r * .86, .012), (0, .012)], mat, n=10)
    for i in range(n):
        with g.at(math.cos(i * 2.4) * r * .4, math.sin(i * 2.4) * r * .4, .014, rz=i * 137):
            with g.at(rx=g.R.uniform(6, 15)):
                c = ('coral', 'blue', 'amber', 'term', 'ink', 'rose')[i % 6]
                g.lathe([(.0040, 0), (.0042, .13), (.0015, .15), (0, .152)], c, n=5)


def phone(g, on=True):
    """手机，平放。"""
    g.slab(rrect(-.037, .037, -.077, .077, .010, 3), 0, .009, 'ink', b=.0025, bot=False)
    g.quad((-.033, -.071, .0108), (.033, -.071, .0108), (.033, .071, .0108), (-.033, .071, .0108), 'sign:phone' if on else 'screen')


def laptop(g, scr='sign:laptop', mat='silver'):
    g.slab(rrect(-.16, .16, -.11, .11, .012, 2), 0, .014, mat, b=.003, bot=False)
    g.quad((-.135, -.015, .0158), (.135, -.015, .0158), (.135, .085, .0158), (-.135, .085, .0158), 'slate', t=.4)
    g.quad((-.045, -.095, .0158), (.045, -.095, .0158), (.045, -.035, .0158), (-.045, -.035, .0158), 'grey2')
    with g.at(0, .108, .014, rx=-16):
        g.panel(rrect(-.16, .16, 0, .21, .010, 2), 0, .008, mat, b=.002)
        g.quad((-.150, -.002, .012), (.150, -.002, .012), (.150, -.002, .200), (-.150, -.002, .200), scr)


def monitor(g, scr, w=.50, mat='slate'):
    h = w * .62
    g.slab(rrect(-.11, .11, -.08, .08, .02, 3), 0, .014, mat, b=.004, bot=False)
    g.box(-.022, .022, .01, .03, .012, .18, mat, b=.004, skip='ud')
    with g.at(0, 0, .13, rx=-4):
        g.panel(rrect(-w / 2, w / 2, 0, h, .012, 2), -.012, .014, mat, b=.004)
        g.quad((-w / 2 + .014, -.0142, .016), (w / 2 - .014, -.0142, .016), (w / 2 - .014, -.0142, h - .014), (-w / 2 + .014, -.0142, h - .014), scr)


def keyboard(g, mat='grey1'):
    g.slab(rrect(-.19, .19, -.06, .06, .010, 2), 0, .012, mat, b=.003, bot=False)
    for i in range(4):
        y = -.045 + i * .026
        g.box(-.178, .178 if i else .06, y, y + .021, .0118, .0165, 'white', b=.002, skip='d')


def carton(g, w, d, h, name=None, tape='tan', mat='cardboard', open=False):
    """纸箱。"""
    g.cube(0, 0, 0, w, d, h, mat, b=.005)
    if tape and not open:
        g.box(-w / 2 - .0022, w / 2 + .0022, -.026, .026, h - .05, h + .0022, tape, b=0, skip='dfb')
    if name:
        g.art(name, 0, h * .5, -d / 2 - .002, h=h * .82)


def bag(g, mat='navy2', charm=None, w=.34, h=.27, d=.11, strap=True):
    """书包：圆角箱身、翻盖、扣带。原点在顶边中点往下挂。"""
    with g.at(0, 0, -h):
        with g.at(0, d / 2, 0, rx=90):
            g.slab(rrect(-w / 2, w / 2, 0, h, .05, 3), 0, d, mat, b=.016)
        with g.at(0, d / 2 - d, 0, rx=90):
            g.slab(rrect(-w / 2 - .003, w / 2 + .003, h * .36, h + .004, [.03, .03, .05, .05], 3), .0, .012, mat, b=.006, bot=False)
        for x in (-w * .26, w * .26):
            g.box(x - .013, x + .013, -d / 2 - .017, -d / 2 - .008, h * .22, h * .62, 'leather', b=.003, skip='b')
            g.box(x - .016, x + .016, -d / 2 - .021, -d / 2 - .010, h * .26, h * .36, 'brass', b=.003, skip='b')
        if strap:
            g.tube([(-w * .30, 0, h - .005), (-w * .24, 0, h + .045), (w * .24, 0, h + .045), (w * .30, 0, h - .005)], .010, mat, n=5, caps=(False, False))
        if charm:
            with g.at(w * .36, -d / 2 - .02, h * .40):
                g.tube([(0, 0, 0), (.004, -.004, .06)], .002, 'ink', n=3, caps=(False, False))
                with g.at(0, -.008, -.075):
                    g.leaf(charm, .085, .085, seg=1, r=(1, 1), sway=(.3, .3))


def whale(g, L=.6, body='whale', belly='whaleb', eye=True, sleepy=False, pal_='M'):
    """鲸鱼抱枕，头朝 -y，肚皮贴地。上半身和白肚皮共用一圈点，不会互相穿。"""
    k = L / 2
    #        y     半宽   半高   中心高
    prof = [(-1.00, .05, .04, .34), (-.97, .26, .20, .35), (-.86, .46, .35, .38), (-.62, .62, .46, .43), (-.30, .68, .50, .45), (.04, .62, .46, .43), (.36, .48, .37, .41), (.62, .32, .26, .42), (.84, .18, .16, .50), (1.02, .10, .09, .62)]
    A = np.radians([-20, 10, 40, 70, 90, 110, 140, 170, 200])              # 背
    B = np.radians([200, 222, 246, 270, 294, 318, 340])                    # 肚皮
    ring = lambda T, m: [[(math.cos(t) * rx * k, y * k, max(.0, (zc + math.sin(t) * rz) * k) + .001) for t in T] for y, rx, rz, zc in m]
    g.surf(ring(A, prof)[::-1], body)
    g.surf(ring(B, prof[:7])[::-1], belly)
    g.surf(ring(B, prof[6:])[::-1], body)
    for sx in (-1, 1):
        with g.at(sx * .56 * k, -.22 * k, .30 * k, rz=sx * 18, ry=sx * 24):   # 胸鳍
            g.slab([(0, -.17 * k), (sx * .26 * k, -.06 * k), (sx * .44 * k, .20 * k), (sx * .36 * k, .30 * k), (sx * .14 * k, .22 * k), (0, .14 * k)], -.034 * k, .034 * k, body, b=.016 * k)
        with g.at(0, .98 * k, .62 * k, rx=26):                                 # 尾鳍
            g.slab([(0, -.10 * k), (sx * .16 * k, -.06 * k), (sx * .44 * k, .12 * k), (sx * .58 * k, .38 * k), (sx * .46 * k, .44 * k), (sx * .22 * k, .36 * k), (0, .24 * k)], -.040 * k, .040 * k, body, b=.018 * k)
        if eye:
            with g.at(sx * .50 * k, -.78 * k, .47 * k, rz=sx * 48):
                if sleepy:
                    g.tube(arc3((0, -.006, .02 * k), .060 * k, 200, 340, 5), .013 * k, 'ink', n=4)
                else:
                    with g.at(0, .016 * k, 0, rx=90):
                        g.lathe([(.060 * k, 0), (.050 * k, .026 * k), (0, .038 * k)], 'ink', n=9)
                    with g.at(-.018 * k, -.020 * k, .022 * k, rx=90):
                        g.lathe([(.018 * k, 0), (0, .006 * k)], 'white', n=6)
            with g.at(sx * .585 * k, -.62 * k, .36 * k, rz=sx * 62):          # 腮红
                with g.at(0, .002 * k, 0, rx=90):
                    g.lathe([(.055 * k, .0), (.045 * k, .012 * k), (0, .016 * k)], 'rose', n=8)


def clock(g, x, z, y=0, r=.17, name='clock', rim='navy', prefix='A_Clock', at=(8, 20, 15), second=True):
    """圆钟。指针单独成对象，转轴在钟心；网格里摆的是 at 这个时刻，转角 0 就是它。"""
    with g.tag('钟'), g.at(x, y, z):
        with g.at(rx=90):
            g.lathe([(r * 1.02, 0), (r * 1.10, .012), (r * 1.10, .034), (r * 1.03, .042), (r * .97, .036), (r * .97, .024)], rim, n=28)
            c = circle(r * .985, 28)
            g.emit([(p[0], p[1], .022) for p in c], [(0, i, i + 1) for i in range(1, 27)], 'print:' + name, [(0, 0, 1)] * 28, UV=[(.5 + p[0] / r * .49, .5 + p[1] / r * .49) for p in c])
        h, m, s = at
        for nm, deg, L, w, back, yy, col, sec in (('H', (h % 12) * 30 + m * .5 + s / 120, .52, .052, .10, -.027, 'ink', 43200), ('M', m * 6 + s * .1, .78, .036, .12, -.031, 'ink', 3600), ('S', s * 6, .84, .012, .20, -.035, 'red', 60)):
            if nm == 'S' and not second:
                continue
            with g.into(prefix + nm, (0, yy, 0)), g.at(0, yy, 0, ry=deg):
                g.panel([(-w * r / 2, -back * r), (w * r / 2, -back * r), (w * r * .32, L * r), (-w * r * .32, L * r)], -.0018, .0008, col, b=.0006, back=False)
                if nm == 'S':
                    g.panel(circle(.045 * r, 8), -.0036, -.0014, 'red', b=.0006, back=False)
            g.mover(prefix + nm, 'turn', (0, -1, 0), 360, sec, 'loop')


def speaker(g, x, z, y=0, w=.36, h=.26, mat='beige'):
    with g.tag('喇叭'):
        g.box(x - w / 2, x + w / 2, y - .13, y, z - h / 2, z + h / 2, mat, b=.012, skip='b')
        g.box(x - w / 2 + .025, x + w / 2 - .025, y - .136, y - .128, z - h / 2 + .025, z + h / 2 - .025, 'bronze', b=.004, skip='b')
        for i in range(5):
            zz = z - h / 2 + .055 + i * (h - .11) / 4
            g.box(x - w / 2 + .04, x + w / 2 - .04, y - .1395, y - .135, zz - .005, zz + .005, 'brownd', b=0, skip='b')


def switch(g, x, z=1.2, y=0, n=2):
    with g.thin():
        g.box(x - .036 * n, x + .036 * n, y - .008, y, z - .058, z + .058, 'white', b=.004, skip='b')
        for i in range(n):
            q = x - .036 * n + .036 + i * .072
            g.box(q - .022, q + .022, y - .013, y - .006, z - .036, z + .036, 'grey1', b=.004, skip='b')


def outlet(g, x, z=.28, y=0):
    with g.thin():
        g.box(x - .036, x + .036, y - .007, y, z - .058, z + .058, 'white', b=.004, skip='b')
        for q in (-.02, .02):
            g.quad((x - .010, y - .0076, z + q - .006), (x + .010, y - .0076, z + q - .006), (x + .010, y - .0076, z + q + .006), (x - .010, y - .0076, z + q + .006), 'grey4')


# ---------------------------------------------------------------- 教室
def desk(g, w=.66, d=.46, h=.715, col=True):
    """课桌。人坐在 -y 那边，面朝 +y。"""
    with g.tag('课桌'):
        g.slab(rrect(-w / 2, w / 2, -d / 2, d / 2, .035, 3), h - .024, h, 'Honey', b=.006)
        x, y0, y1, z0, z1 = w / 2 - .055, -d / 2 + .02, d / 2 - .05, h - .175, h - .026
        g.box(-x, x, y0, y1, z0, z1, 'deskgrey', b=.006, skip='fu')
        niche(g, -x + .008, x - .008, z0 + .008, z1, y0, y1 - .01, 'slate')
        g.frame(-x, x, z0, z1 + .010, y0, y0 + .004, .0082, 'deskgrey', b=0, outer=False, inner=False)
        g.box(-x, x, y0 - .006, y0 + .004, z0 - .002, z0 + .016, 'deskblue', b=.004, skip='b')
        for sx in (-1, 1):
            q = sx * (w / 2 - .038)
            g.tube(fillet([(q, -d / 2 + .045, .03), (q, -d / 2 + .045, h - .045), (q, d / 2 - .045, h - .045), (q, d / 2 - .045, .03)], .05, 3), .0135, 'deskblue', n=6, caps=(False, False))
            g.tube([(q, -d / 2 + .045, .16), (q, d / 2 - .045, .16)], .010, 'deskblue', n=6, caps=(False, False))
            for y in (-d / 2 + .045, d / 2 - .045):
                with g.at(q, y):
                    g.lathe([(.020, 0), (.019, .034), (.0135, .038)], 'rubber', n=7)
        g.tube([(-w / 2 + .038, d / 2 - .045, .16), (w / 2 - .038, d / 2 - .045, .16)], .010, 'deskblue', n=6, caps=(False, False))
        g.tube([(w / 2 - .057, -.02, h - .10), (w / 2 + .008, -.02, h - .115), (w / 2 + .012, -.02, h - .095)], .005, 'steel', n=4)
    if col:
        g.solid(-w / 2, w / 2, -d / 2, d / 2, 0, h)


def seatcol(g, w, y0, y1, seat, back):
    """椅子的碰撞体：坐面一块，靠背一块，坐的点正好落在坐面上。"""
    g.solid(-w, w, y0, y1, 0, seat)
    g.solid(-w, w, y1, y1 + .06, 0, back)


def chair(g, mat='Honey', frame='deskblue', col=False, seat=.42):
    """学生椅，坐着面朝 -y。"""
    with g.tag('椅子'):
        w = .185
        g.tube(fillet([(-w, .215, .022), (-w, .180, seat), (-w, .232, .80), (w, .232, .80), (w, .180, seat), (w, .215, .022)], [0, .12, .055, .055, .12, 0], 2), .0115, frame, n=5, caps=(False, False))
        for q in (-w, w):
            g.tube(fillet([(q, -.185, .022), (q, -.165, seat - .022), (q, .178, seat - .012)], .045, 2), .0115, frame, n=5, caps=(False, False))
            g.tube([(q, -.177, .20), (q, .198, .20)], .009, frame, n=4, caps=(False, False))
            for y in (.215, -.185):
                with g.at(q, y):
                    g.lathe([(.018, 0), (.0165, .03), (.0115, .033)], 'rubber', n=6)
        g.tube([(-w, -.172, .32), (w, -.172, .32)], .009, frame, n=4, caps=(False, False))
        dish = lambda V: np.stack([V[:, 0], V[:, 1], V[:, 2] - .012 * (1 - np.clip(V[:, 0] / .19, -1, 1) ** 2) * np.clip((V[:, 1] + .2) / .3, 0, 1)], -1)
        with g.warp(dish):
            g.slab(rrect(-.195, .195, -.195, .165, [.05, .05, .03, .03], 2, sub=3), seat - .002, seat + .014, mat, b=.005, comb=True)
        curve = lambda V: np.stack([V[:, 0], V[:, 1], V[:, 2] - .022 * (1 - (V[:, 0] / .18) ** 2)], -1)
        with g.at(0, .2275, .70, rx=-7.8), g.at(rx=90), g.warp(curve):         # 靠背夹在两根立管之间，跟着管子往后仰
            g.slab(rrect(-.176, .176, -.10, .075, .035, 2, sub=3), .004, .018, mat, b=.004, comb=True)
    if col:
        seatcol(g, .2, -.2, .19, seat, .82)


def podium(g, w=1.0, d=.50, h=.98):
    """讲桌：木箱身，前面三块镶板，桌面往外挑。朝 -y 是学生那面。"""
    with g.tag('讲桌'):
        g.box(-w / 2 + .03, w / 2 - .03, -d / 2 + .03, d / 2 - .03, .06, h - .03, 'Honey', b=.006, skip='ub', grain='z', cut=dict(z=[.2]))
        g.box(-w / 2 + .045, w / 2 - .045, -d / 2 + .045, d / 2 - .045, 0, .06, 'walnut', b=0, skip='du')
        g.slab(rrect(-w / 2, w / 2, -d / 2, d / 2, .025, 3), h - .03, h, 'Honey', b=.008)
        g.frame(-w / 2 + .03, w / 2 - .03, .06, h - .03, -d / 2 + .018, -d / 2 + .031, .055, 'Honey', b=.004)
        for x in (-.15, .15):
            g.box(x * w - .022, x * w + .022, -d / 2 + .018, -d / 2 + .031, .11, h - .085, 'Honey', b=.004, skip='bud', grain='z')
        g.quad((w / 2 - .03, d / 2 - .03, .06), (-w / 2 + .03, d / 2 - .03, .06), (-w / 2 + .03, d / 2 - .03, h - .03), (w / 2 - .03, d / 2 - .03, h - .03), 'Honey', n=(0, 1, 0))
        with g.at(0, d / 2 - .03, 0, rz=180):
            g.box(-w / 2 + .08, w / 2 - .08, -.012, 0, .52, .80, 'Honey', b=.005, skip='b', grain='x')
            pull(g, 0, .66, -.012, .12, 'brass')
            g.box(-w / 2 + .08, -.006, -.012, 0, .10, .49, 'Honey', b=.005, skip='b', grain='z')
            g.box(.006, w / 2 - .08, -.012, 0, .10, .49, 'Honey', b=.005, skip='b', grain='z')
            pull(g, -.05, .30, -.012, .10, 'brass', True)
            pull(g, .05, .30, -.012, .10, 'brass', True)
    g.solid(-w / 2, w / 2, -d / 2, d / 2, 0, h)


def blackboard(g, x, z0, name='board', y=0):
    """黑板：铝框、粉笔槽、粉笔、板擦、磁铁。x 是中心，z0 板面下沿。"""
    w, h = g.size(name)
    with g.tag('黑板'):
        g.art(name, x, z0 + h / 2, y - .022)
        g.frame(x - w / 2 - .035, x + w / 2 + .035, z0 - .035, z0 + h + .035, y - .040, y, .037, 'alum', b=.006)
        g.box(x - w / 2 - .035, x + w / 2 + .035, y - .115, y - .034, z0 - .058, z0 - .036, 'alum', b=.004, skip='b')
        g.box(x - w / 2 - .035, x + w / 2 + .035, y - .118, y - .108, z0 - .040, z0 - .026, 'alumd', b=.003, skip='d')
        R = g.R
        for i in range(11):
            c = ('white', 'white', 'chalkp', 'chalky', 'chalkb', 'white')[i % 6]
            with g.at(x - w * .40 + i * .062 + R.uniform(-.012, .012), y - .072 + R.uniform(-.010, .010), z0 - .031, rz=R.uniform(-25, 25), ry=90):
                g.lathe([(.0048, 0), (.0048, R.uniform(.025, .065)), (0, .066)][:2] + [(0, .0655)][:0], c, n=6)
        for q, c in ((.18, 'blue'), (.30, 'rose')):
            with g.at(x + w * q, y - .072, z0 - .036, rz=R.uniform(-6, 6)):
                g.box(-.07, .07, -.028, .028, 0, .022, 'grey1', b=.004, skip='d')
                g.box(-.07, .07, -.028, .028, .022, .046, c, b=.008, skip='d')
        for q, zz, c in ((.468, .93, 'coral'), (.468, .84, 'term'), (.468, .75, 'amber')):
            with g.at(x - w * q, y - .022, z0 + h * zz, rx=90):
                g.lathe([(.016, 0), (.016, .007), (.012, .011), (0, .012)], c, n=10)


def cubbies(g, w, cols=12, rows=2, h=.95, d=.40, mat='Birch', fill=True):
    """后排的木格子柜，每格塞点东西。"""
    R = g.R
    t = .022
    with g.tag('格子柜'):
        g.box(-w / 2, -w / 2 + t, -d / 2, d / 2, 0, h, mat, b=.004, skip='db', grain='z')
        g.box(w / 2 - t, w / 2, -d / 2, d / 2, 0, h, mat, b=.004, skip='db', grain='z')
        g.box(-w / 2 - .012, w / 2 + .012, -d / 2 - .016, d / 2, h, h + .028, mat, b=.007, skip='b', grain='x', cut=dict(x=[-w / 4, 0, w / 4]))
        g.box(-w / 2 + t, w / 2 - t, -d / 2 + .02, d / 2, 0, .06, 'brownd', b=0, skip='lrdub')
        zs = [.06 + (h - .06) * i / rows for i in range(rows + 1)]
        g.quad((-w / 2 + t, d / 2 - .008, .06), (w / 2 - t, d / 2 - .008, .06), (w / 2 - t, d / 2 - .008, h), (-w / 2 + t, d / 2 - .008, h), mat, n=(0, -1, 0))
        for i, z in enumerate(zs[:-1]):
            g.box(-w / 2 + t, w / 2 - t, -d / 2 + .003, d / 2 - .008, z, z + t, mat, b=.003, skip='lrb', grain='x', cut=dict(x=[-w / 2 + w * k / cols for k in range(2, cols, 2)]))
        cw = w / cols
        for c in range(1, cols):
            x = -w / 2 + cw * c
            for i in range(rows):
                g.box(x - t / 2, x + t / 2, -d / 2 + .006, d / 2 - .008, zs[i] + t, zs[i + 1], mat, b=.003, skip='udb', grain='z')
        if fill:
            for i in range(rows):
                for c in range(cols):
                    cx, z, hh = -w / 2 + cw * (c + .5), zs[i] + t, zs[i + 1] - zs[i] - t
                    k = R.random()
                    with g.at(cx, -d / 2, z):
                        if k < .30:                                     # 书包横着塞
                            m = R.choice(BAGS)
                            with g.at(R.uniform(-.02, .02), .16, 0, rz=R.uniform(-6, 6)):
                                g.box(-.13, .13, -.10, .16, 0, .22, m, b=.03, skip='bd')
                                g.box(-.135, .135, -.108, -.06, .08, .228, m, b=.012, skip='b')
                                g.box(-.02, .02, -.114, -.104, .10, .15, 'brass', b=.004, skip='b')
                        elif k < .62:
                            g.bookrow(-cw / 2 + t, cw / 2 - t - R.uniform(0, .12), .05, 0, rows=(1, 4, 1), h=(.18, .25), depth=.18, maxh=hh - .02, gap=.3)
                        elif k < .76:
                            with g.at(0, .17):
                                m, bh = R.choice((('sakura', 'sakura2'), ('sky', 'sky2'), ('mint', 'mint2'), ('cheese', 'cream'), ('cardboard', 'cardboardd'))), R.uniform(.15, .22)
                                g.box(-.125, .125, -.12, .12, 0, bh, m[0], b=.006, skip='db')
                                g.box(-.131, .131, -.126, .118, bh - .045, bh + .004, m[1], b=.005, skip='db')     # 盒盖
                                g.box(-.038, .038, -.1228, -.119, bh * .28, bh * .52, 'paper', b=0, skip='b')     # 名字贴
                                g.box(-.026, .026, -.1254, -.1227, bh * .40, bh * .43, 'grey3', b=0, skip='b')
                        elif k < .84:
                            with g.at(0, .14, .11):
                                g.puff(.22, .22, .22, R.choice(('white', 'coral', 'sky')), e=1.0, nu=12, nv=8, z=-.11)
                        else:
                            continue
    g.solid(-w / 2, w / 2, -d / 2, d / 2, 0, h + .03)
    return h + .028


def steel_locker(g, w, d, h, n=1, rows=1, mat='lockg', tags=None, vents=True, col=True):
    """铁皮储物柜：n 列 rows 行，百叶、插销、名签。"""
    with g.tag('储物柜'):
        g.box(-w / 2, w / 2, -d / 2, d / 2, .06, h, mat, b=.006, skip='fdb')
        g.box(-w / 2 + .01, w / 2 - .01, -d / 2 + .02, d / 2, 0, .06, 'slate', b=0, skip='dub')
        g.quad((-w / 2, -d / 2 + .004, .06), (w / 2, -d / 2 + .004, .06), (w / 2, -d / 2 + .004, h), (-w / 2, -d / 2 + .004, h), 'grey5', t=.3)
        cw, rh = w / n, (h - .06) / rows
        k = 0
        for r in range(rows - 1, -1, -1):
            for c in range(n):
                x0, z0 = -w / 2 + cw * c, .06 + rh * r
                g.box(x0 + .004, x0 + cw - .004, -d / 2 - .014, -d / 2 + .004, z0 + .004, z0 + rh - .004, mat, b=.005, skip='b')
                y = -d / 2 - .014
                if vents:
                    for i in range(3):
                        zz = z0 + rh - .09 - i * .026
                        g.box(x0 + cw * .26, x0 + cw * .74, y - .004, y + .002, zz, zz + .009, 'lockgd', b=.002, skip='b')
                g.box(x0 + cw - .055, x0 + cw - .025, y - .014, y, z0 + rh * .46, z0 + rh * .46 + .085, 'steel', b=.004, skip='b')
                if tags and k < len(tags) and tags[k]:
                    g.art(tags[k], x0 + cw / 2 - .012, z0 + rh - .19, y - .0025, w=min(.13, cw * .62))
                k += 1
    if col:
        g.solid(-w / 2, w / 2, -d / 2, d / 2, 0, h)


def umbrella_stand(g, n=4, w=.42, cols=('blue', 'sakura', 'term', 'amber', 'white')):
    with g.tag('伞架'):
        for z in (.10, .46):
            g.tube(fillet([(-w / 2, -.11, z), (w / 2, -.11, z), (w / 2, .11, z), (-w / 2, .11, z)], .03, 2, closed=True), .008, 'grey4', n=5, closed=True)
        for x in (-w / 2, w / 2):
            for y in (-.11, .11):
                g.tube([(x * .97, y * .92, 0), (x * .97, y * .92, .46)], .008, 'grey4', n=5, caps=(False, False))
        g.box(-w / 2, w / 2, -.11, .11, .02, .04, 'grey3', b=.006, skip='d')
        for i in range(n):
            with g.at(-w / 2 + w * (i + .6) / (n + .2), g.R.uniform(-.05, .05), .045, rx=g.R.uniform(-8, 8), ry=g.R.uniform(-7, 7)):
                c = cols[i % len(cols)]
                g.lathe([(.004, 0), (.007, .05), (.030, .30), (.034, .52), (.016, .60), (.010, .62)], c, n=7)
                g.tube([(0, 0, .60), (0, 0, .74), (.012, 0, .785), (.036, 0, .79), (.05, 0, .765)], .009, 'walnut', n=5)
    g.solid(-w / 2, w / 2, -.12, .12, 0, .6)


def bin_(g, mat='sky', name=None, w=.34, d=.30, h=.62, lid=True):
    with g.tag('垃圾桶'):
        g.slab(rrect(-w / 2, w / 2, -d / 2, d / 2, .05, 3), 0, h, mat, b=.008, bot=False, top=not lid)
        if lid:
            g.slab(rrect(-w / 2 - .008, w / 2 + .008, -d / 2 - .008, d / 2 + .008, .055, 3), h, h + .035, 'white', b=.010, bot=True)
            g.slab(rrect(-w * .28, w * .28, -d * .20, d * .20, .05, 3), h + .0348, h + .037, 'slate', b=0, bot=False, side=False)
        if name:
            pw, ph = g.size(name)
            g.art(name, 0, h * .62, -d / 2 - .0025, w=min(pw, w * .84))
    g.solid(-w / 2, w / 2, -d / 2, d / 2, 0, h)


# ---------------------------------------------------------------- 走廊
def extinguisher(g, h=.52, r=.075, stand=True):
    with g.tag('灭火器'):
        if stand:
            g.slab(circle(r * 1.7, 14), 0, .025, 'slate', b=.006, bot=False)
        g.lathe([(r * .94, .025), (r, .04), (r, h * .74), (r * .84, h * .83), (r * .40, h * .88), (r * .34, h * .92), (0, h * .92)], 'red', n=16)
        g.box(-.020, .020, -.02, .02, h * .91, h * .99, 'steel', b=.004, skip='d')
        g.box(-.016, .016, -.105, .03, h * .985, h * 1.01, 'ink', b=.004)
        g.box(-.016, .016, -.095, .02, h * 1.045, h * 1.07, 'ink', b=.004)
        g.box(-.014, .014, .012, .03, h * 1.0, h * 1.06, 'ink', b=.003, skip='ud')
        g.tube([(0, -.02, h * .95), (r * .8, -.05, h * .93), (r * 1.22, -.02, h * .74), (r * 1.18, 0, h * .40)], .010, 'ink', n=6)
        g.lathe([(r * 1.025, h * .30), (r * 1.025, h * .56)], 'white', n=6, a0=-157.5, a1=-22.5)


def hydrant(g, y=0):
    """嵌在墙上的消火栓箱，x 居中。"""
    w, h = g.size('hydrant')
    with g.tag('消火栓'):
        g.box(-w / 2 - .02, w / 2 + .02, y - .09, y, .35, .35 + h + .04, 'red', b=.010, skip='b')
        g.art('hydrant', 0, .37 + h / 2, y - .0925)
        with g.at(0, y, .35 + h + .16, rx=90):
            g.lathe([(.055, 0), (.055, .012), (.045, .035), (0, .045)], 'red', n=14)
        pull(g, w * .40, .37 + h * .46, y - .092, .09, 'chrome', True)


def basin(g, w=2.0, taps=4, d=.46, h=.78):
    """洗手池：瓷砖台身（一条彩砖腰线）、不锈钢水槽、一排水龙头、肥皂和洗手液。靠墙，背在 +y。"""
    with g.tag('洗手池'):
        t = .07
        zb = (0, .10, .335, .435, h - .16)
        cols = ('slate', 'white', 'sky', 'white')
        for (z0, z1), c in zip(zip(zb, zb[1:]), cols):
            g.quad((-w / 2, -d / 2, z0), (w / 2, -d / 2, z0), (w / 2, -d / 2, z1), (-w / 2, -d / 2, z1), c, t=.8)
            for sx in (-1, 1):
                g.quad((sx * w / 2, -d / 2, z0), (sx * w / 2, d / 2, z0), (sx * w / 2, d / 2, z1), (sx * w / 2, -d / 2, z1), c, n=(sx, 0, 0), t=.7)
        n = int(w / .1175)
        for i in range(1, n):                                           # 瓷砖缝
            x = -w / 2 + w * i / n
            g.quad((x - .0022, -d / 2 - .0016, .10), (x + .0022, -d / 2 - .0016, .10), (x + .0022, -d / 2 - .0016, h - .16), (x - .0022, -d / 2 - .0016, h - .16), 'grey2', t=.55)
        for z in (.10, .2175, .335, .435, .5525):
            g.quad((-w / 2, -d / 2 - .0019, z - .0022), (w / 2, -d / 2 - .0019, z - .0022), (w / 2, -d / 2 - .0019, z + .0022), (-w / 2, -d / 2 - .0019, z + .0022), 'grey2', t=.55)
            for sx in (-1, 1):
                x = sx * (w / 2 + .0016)
                g.quad((x, -d / 2, z - .0022), (x, d / 2, z - .0022), (x, d / 2, z + .0022), (x, -d / 2, z + .0022), 'grey2', n=(sx, 0, 0), t=.55)
        for sx in (-1, 1):
            for j in (1, 2, 3):
                x, y = sx * (w / 2 + .0019), -d / 2 + d * j / 4
                g.quad((x, y - .0022, .10), (x, y + .0022, .10), (x, y + .0022, h - .16), (x, y - .0022, h - .16), 'grey2', n=(sx, 0, 0), t=.55)
        # 槽：外沿一圈，内壁和底
        x0, x1, y0, y1, z0, z1 = -w / 2 - .01, w / 2 + .01, -d / 2 - .02, d / 2, h - .16, h
        with g.lit(.80):
            g.box(x0, x1, y0, y0 + t * .5, z0, z1, 'steel', b=.008)
            g.box(x0, x0 + t * .5, y0 + t * .5, y1, z0, z1, 'steel', b=.008, skip='fb')
            g.box(x1 - t * .5, x1, y0 + t * .5, y1, z0, z1, 'steel', b=.008, skip='fb')
            g.box(x0 + t * .5, x1 - t * .5, y1 - .08, y1, z0, z1 + .02, 'steel', b=.008, skip='lrb')
            g.quad((x0 + .03, y0 + .03, z0 + .02), (x1 - .03, y0 + .03, z0 + .02), (x1 - .03, y1 - .07, z0 + .035), (x0 + .03, y1 - .07, z0 + .035), 'alum', n=(0, 0, 1))
            for x in (-w * .26, w * .26):                                # 下水口
                with g.at(x, y0 + .15, z0 + .026):
                    g.lathe([(.042, 0), (.034, .003), (0, .003)], 'alumd', n=12)
                    g.lathe([(.022, .0046), (0, .0046)], 'slate', n=10)
        for i in range(taps):
            x = -w / 2 + w * (i + .5) / taps
            with g.at(x, y1 - .04, h + .02):
                g.tube(fillet([(0, 0, .14), (0, -.13, .155), (0, -.145, .10)], .03, 3), .011, 'chrome', n=7)
                g.cyl(.013, -.002, .15, 'chrome', n=8)
                g.box(-.032, .032, -.007, .007, .155, .170, 'chrome', b=.004)
                g.box(-.007, .007, -.032, .032, .156, .169, 'chrome', b=.004)
            if i < taps - 1:
                with g.at(x + w / taps / 2, y1 - .035, h + .02):
                    if i % 2 == 0:                                       # 网兜里的肥皂，拴在水管上
                        g.tube([(0, -.012, .12), (0, -.030, -.01)], .0025, 'coral', n=3, caps=(False, False))
                        with g.at(0, -.036, -.065):
                            g.puff(.060, .046, .060, ('sakura', 'cheese')[i // 2 % 2], e=.8, nu=8, nv=5)
                    else:                                               # 洗手液
                        g.lathe([(.030, 0), (.032, .004), (.032, .085), (.014, .100), (.014, .112)], ('mint', 'sakura')[i // 2 % 2], n=10)
                        g.lathe([(.016, .112), (.016, .124), (.005, .126), (.005, .146), (.010, .147), (.010, .155), (0, .155)], 'white', n=8)
                        g.box(-.005, .005, -.040, 0, .147, .155, 'white', b=.002)
    g.solid(-w / 2, w / 2, -d / 2, d / 2, 0, h)


def cooler(g):
    """立式直饮水机。"""
    with g.tag('饮水机'):
        g.slab(rrect(-.17, .17, -.17, .17, .03, 3), .03, 1.02, 'white', b=.012, bot=False)
        g.slab(rrect(-.15, .15, -.15, .15, .03, 2), 0, .03, 'slate', b=0, bot=False, top=False)
        g.box(-.135, .135, -.184, -.166, .12, .60, 'sky2', b=.006, skip='b')
        g.art('water', 0, .75, -.1725, w=.24)
        g.slab(rrect(-.13, .13, -.12, .13, .04, 3), 1.02, 1.045, 'steel', b=.008, bot=False)
        g.slab(rrect(-.10, .10, -.09, .07, .03, 3), 1.0452, 1.0465, 'alumd', b=0, bot=False, side=False)
        g.tube(fillet([(0, .09, 1.04), (0, .09, 1.12), (0, .02, 1.12), (0, .0, 1.10)], .025, 3), .011, 'chrome', n=7)
        g.box(-.05, .05, -.190, -.166, .90, .925, 'blue', b=.005, skip='b')
        g.quad((.085, -.1712, .94), (.135, -.1712, .94), (.135, -.1712, .97), (.085, -.1712, .97), 'sign:term')
    g.solid(-.18, .18, -.18, .18, 0, 1.05)


def bench(g, w=1.5, d=.40, seat='Honey', leg='grey4', back=False, h=.43):
    with g.tag('长凳'):
        n = 4
        for i in range(n):
            y = -d / 2 + d * i / n
            g.box(-w / 2, w / 2, y + .005, y + d / n - .005, h - .035, h, seat, b=.008, grain='x')
        for x in (-w / 2 + .18, w / 2 - .18):
            g.tube(fillet([(x, -d / 2 + .04, 0), (x, -d / 2 + .06, h - .05), (x, d / 2 - .06, h - .05), (x, d / 2 - .04, 0)], .04, 3), .016, leg, n=6)
        g.box(-w / 2 + .18, w / 2 - .18, -.02, .02, h - .075, h - .045, leg, b=.005, skip='lr')
    g.solid(-w / 2, w / 2, -d / 2, d / 2, 0, h)


def cork(g, x, z, w, h, y=0, frame='Honey', mat='cork'):
    """软木布告栏底板。"""
    with g.tag('布告栏'):
        g.frame(x - w / 2 - .04, x + w / 2 + .04, z - h / 2 - .04, z + h / 2 + .04, y - .034, y, .045, frame, b=.007)
        nx, nz = max(2, int(w / .6)), max(2, int(h / .4))
        P = [[(x - w / 2 + w * i / nx, y - .012, z - h / 2 + h * j / nz) for i in range(nx + 1)] for j in range(nz + 1)]
        g.surf(P, mat, t=.6)


def trophy(g, kind=0, s=1.0, mat='gold'):
    """奖杯三种：双耳杯、星柱、球座。"""
    n = 9
    with g.at(k=s):
        g.cube(0, 0, 0, .10, .10, .045, 'walnut', b=.005)
        g.cube(0, -.0505, .012, .055, .002, .022, 'goldl', b=0, skip='bd')
        if kind == 0:
            g.lathe([(.030, .045), (.014, .062), (.011, .10), (.020, .115), (.048, .15), (.058, .20), (.060, .25), (.052, .25), (.046, .20), (0, .16)], mat, n=n)
            for q in (-1, 1):
                g.tube([(q * .052, 0, .235), (q * .088, 0, .235), (q * .092, 0, .195), (q * .050, 0, .165)], .0055, mat, n=4, caps=(False, False))
        elif kind == 1:
            g.lathe([(.022, .045), (.018, .06), (.013, .20), (.020, .21), (.007, .222), (.006, .246)], 'silver', n=n)
            pts = []
            for i in range(10):
                a, r = PI / 2 + i * PI / 5, .050 if i % 2 == 0 else .022
                pts.append((math.cos(a) * r, .262 + math.sin(a) * r))
            g.panel(pts, -.009, .009, mat, b=.004)
        else:
            g.lathe([(.026, .045), (.012, .06), (.012, .13), (.030, .15), (.024, .155)], mat, n=n)
            g.puff(.085, .085, .085, 'white' if mat == 'gold' else mat, e=1, nu=10, nv=7, z=.148)


def tub(g, w=.3, d=.2, h=.14, mat='sky2', label=None):
    """收纳盒。"""
    g.slab(rrect(-w / 2, w / 2, -d / 2, d / 2, .02, 2), 0, h, mat, b=.004, bot=False)
    g.slab(rrect(-w / 2 - .006, w / 2 + .006, -d / 2 - .006, d / 2 + .006, .022, 2), h - .002, h + .014, 'white', b=.004)
    if label:
        g.art(label, 0, h * .5, -d / 2 - .002, h=min(h * .6, g.size(label)[1]))


def cushion(g, w=.42, d=.40, h=.08, mat='orange', e=.42):
    g.puff(w, d, h, mat, e=e, nu=16, nv=6)


def petals(g, x0, x1, y0, y1, z, n, s=.022):
    """散落的花瓣，平铺一点点翘。"""
    with g.tag('花瓣'):
        for i in range(n):
            x, y = g.R.uniform(x0, x1), g.R.uniform(y0, y1)
            k = s * g.R.uniform(.8, 1.3)
            with g.at(x, y, z + .003 + i % 5 * .0004, rz=g.R.uniform(0, 360)):
                P = [(-k / 2, -k / 2, 0), (k / 2, -k / 2, .001), (k / 2, k / 2, .003), (-k / 2, k / 2, .001)]
                g.leafpart(P, [(0, 1, 2), (0, 2, 3)], 'leaf:petal%d' % (1 + i % 4), [(0, 0, 1)] * 4, [(0, 0), (1, 0), (1, 1), (0, 1)], [1] * 4, [0] * 4)


def radiator(g, n=15, h=.54, mat='trimw'):
    """柱式暖气片：一排圆头竖柱，上下两根横管，一头带阀门。靠墙，背在 +y=0。"""
    p, d = .080, .092
    w = n * p
    with g.tag('暖气片'):
        for i in range(n):
            x = -w / 2 + p * (i + .5)
            g.box(x - .031, x + .031, -d - .020, -.020, .09, .09 + h, mat, b=.017, cut=dict(z=[.09 + h * .5]))
        for z in (.09 + .075, .09 + h - .075):
            g.tube([(-w / 2 - .035, -.066, z), (w / 2 + .035, -.066, z)], .017, mat, n=8)
        x = w / 2 + .035
        g.tube(fillet([(x, -.066, .165), (x + .045, -.066, .165), (x + .045, -.066, 0)], .025, 3), .012, 'steel', n=7, caps=(False, False))
        with g.at(x + .020, -.066, .165, rx=90):
            g.lathe([(.008, .012), (.008, .036), (.026, .038), (.026, .056), (.018, .062), (0, .062)], 'coral', n=12)
        for sx in (-1, 1):                                               # 落地的脚和靠墙的卡子
            q = sx * (w / 2 - p * 1.5)
            g.box(q - .020, q + .020, -d - .010, -.030, 0, .10, 'grey3', b=.006, skip='du')
            g.box(q - .012, q + .012, -.030, 0, .09 + h - .12, .09 + h - .08, 'grey3', b=.004, skip='b')
    g.solid(-w / 2 - .04, w / 2 + .09, -d - .020, 0, 0, .09 + h)


def ragrack(g, w=1.0, cols=('cloth:ice', 'cloth:sakura2', 'cloth:mint2', 'cloth:cheese', 'cloth:sheet', 'cloth:sky2')):
    """窗下的抹布架：两根横杆，抹布对折搭着，夹子夹好。"""
    with g.tag('抹布架'):
        for sx in (-1, 1):
            g.box(sx * w / 2 - .0115, sx * w / 2 + .0115, -.16, 0, .575, .605, 'Honey', b=.006, skip='b', grain='y')
            g.box(sx * w / 2 - .014, sx * w / 2 + .014, -.012, 0, .42, .70, 'Honey', b=.004, skip='b', grain='z')
        for y in (-.055, -.135):
            g.tube([(-w / 2, y, .600), (w / 2, y, .600)], .0065, 'chrome', n=6, caps=(False, False))
        n = len(cols)
        for i, c in enumerate(cols):
            x = -w / 2 + w * (i + .5) / n + g.R.uniform(-.008, .008)
            y, L, q, e = (-.055, -.135)[i % 2], g.R.uniform(.17, .23), .062, .0088
            for s, l in ((-1, L), (1, L * .82)):                          # 搭在杆上：前面长、后面短
                P = [[(x + u * q * (1 + .06 * v), y + s * (e + .010 * v + .004 * math.sin(u * 2.4 + i)), .600 + e * (1 - v * 0) - l * v) for u in (-1, 0, 1)] for v in (0, .5, 1)]
                g.surf(P if s > 0 else [r[::-1] for r in P], c, t=np.array([[.8] * 3, [.66] * 3, [.5] * 3]), sway=[0, 0, 0, .06, .06, .06, .14, .14, .14])
            g.surf([[(x + u * q, y + s * e, .600 + e) for u in (-1, 0, 1)] for s in (-1, 1)], c, both=False, t=.85)
            for u in (-.6, .6):
                g.box(x + u * q - .006, x + u * q + .006, y - .014, y + .014, .596, .632, ('coral', 'sky', 'term')[i % 3], b=.003)
