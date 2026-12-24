"""总体布置：把地形、建筑、小品、植被按平面图摆好，同时登记碰撞体、点位、站位、灯、道具和路网。
坐标 Blender 局部：x 东、y 北、z 上。"""
import math
from contextlib import contextmanager
import numpy as np
from scipy.spatial import cKDTree
import ground as G
import halls as H
import kit
import parts as P
import plants as L
from kit import Geo, catmull, inset, resample, smooth, unit
from parts import (A3, BAMB, CLOTH, CONC, DARK, GOLD, GREEN, IRON, PALE, PI, PLANK, RED, ROPE, RUST, ST, VERD, WARM, WHITE, WOOD, framed)

ZA, ZB, ZC, ZL, ZP, ZR, Z0 = G.ZA, G.ZB, G.ZC, G.ZL, G.ZP, G.ZR, G.Z0
DECK = None                    # 瞭望台木平台外形，见 lookout()
STONES = [(55.75, 6.15), (56.45, 5.62), (57.15, 5.55), (57.85, 5.15), (58.45, 5.0)]


class Site(Geo):
    def __init__(s, seed=1):
        super().__init__(seed)
        s.log, s.walk, s.areas, s.spawns = {}, [], [], []
        s.back = []                              # 背景树，远景简模要用
        s.ramps = []                             # 屋门口的短台阶，碰撞里化成坡：(坡脚, 坡顶尽头, 半宽, [(离坡脚, 高)])
        s.coins = None                           # 后院石墙上的五十个坑

    @contextmanager
    def sec(s, name):
        n = len(s.b)
        yield
        s.log[name] = s.log.get(name, 0) + sum(len(b[2]) * (b[2].shape[1] - 2) for b in s.b[n:])

    def at_ground(s, id, kind, name, x, y, face):
        s.spot(id, kind, name, (x, y, top(s, x, y)), face)

    def who(s, x, y, face, pose='stand', who='any'):
        s.stand((x, y, top(s, x, y)), face, pose, who)

    def pr(s, id, x, y, face=(0, -1), scale=1., z=None):
        s.prop(id, (x, y, top(s, x, y) if z is None else z), face, scale)


def rot(dx, dy):
    """让部件正面（-y）朝向 (dx, dy) 的转角。"""
    return math.degrees(math.atan2(dx, -dy))


def gz(x, y):
    x, y = np.clip([x, y], -72.95, 72.95)
    w = G.walk_z(x, y)
    return w if w == w else float(G.land(x, y))


def top(g, x, y):
    """实际落脚的高度：铺石、石台优先，其次平台与山路。"""
    q = np.array([[x, y]])
    z = [f[1] for f in g.floors if G.inside(f[0], q)[0]]
    b = gz(x, y)
    z = [v for v in z if abs(v - b) < 1.2]
    return max(z) if z else b


def rect(x0, x1, y0, y1):
    return np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], float)


# ---------- 小品 ----------
def pillar(pr, w=.5, h=2.5, fb=.1, ft=.12, seed=0, steps=2):
    """石标柱：两级石座，正面内凹刻字，四坡顶。"""
    g = Geo(seed)
    z = -.2
    for k in range(steps):
        t = .42 if k == 0 else .2
        g.box(ST, (0, 0, z + t / 2), (w + .66 - .3 * k, w + .66 - .3 * k, t), bev=.03, skip='z')
        z += t
    g.box(ST, (0, 0, z + h / 2), (w, w, h), bev=.02, skip='yzZ')
    framed(g, ST, pr, (-w / 2, -w / 2), (w / 2, -w / 2), z, z + h, .035, .012, fb, ft)
    with g.at(0, 0, z + h):
        g.lathe(ST, [(w * .707, 0), (w * .70, .02), (0, w * .26)], 4, True, PI / 4)
    g.sbox(0, 0, w + .4, w + .4, -.3, z + h, tag='pillar')
    return g


def legend():
    """由来碑：一块立起来的天然石，磨平的一面刻着来历。"""
    g = Geo(61)
    o = [(-1.12, -.2), (1.14, -.2), (1.24, .8), (1.10, 1.70), (.55, 2.02), (-.35, 1.98), (-1.0, 1.72), (-1.22, .85)]
    g.extrude(ST, o, .42, .07, True)
    framed(g, ST, 'print:legend', (-.95, -.21), (.95, -.21), .38, 1.745, .025, .01, out=.02)
    for i, (x, y, r) in enumerate(((-1.25, -.12, .34), (1.22, .06, .40), (.1, -.38, .22), (-.6, .36, .3))):
        g.rock((x, y, 0), (r, r * .85, r * .8), 610 + i, 1, .35, sink=.3)
    g.sbox(0, 0, 2.7, .7, -.3, 2, tag='stele')
    return g


def andon(h=1.12, seed=0, color=WARM, rng=5.):
    """山路边的木脚行灯。"""
    g = Geo(seed)
    r = .105
    g.box(DARK, (0, 0, (h - .40) / 2 - .12), (.10, .10, h - .40 + .24), bev=0, skip='zZ')
    g.box(DARK, (0, 0, h - .385), (.27, .27, .04), bev=0)
    g.box('lamp:paper', (0, 0, h - .23), (2 * r - .016, 2 * r - .016, .27), bev=0, skip='zZ', bake=False)
    for sx in (-1, 1):
        for sy in (-1, 1):
            g.beam(DARK, (sx * r, sy * r, h - .37), (sx * r, sy * r, h - .09), .024, .024, bev=0, ends=False)
    with g.at(0, 0, h - .10):
        g.lathe('roof', [(.08, 0), (.225, 0), (.225, .025), (.03, .115), (0, .12)], 4, True, PI / 4)
    g.lamp((0, 0, h - .2), color, rng, 'lantern')
    g.scyl(0, 0, .12, -.2, h, 6, 'andon')
    return g


def pitch(i):
    """摊位：石条围出的空地、号牌。内侧 3 × 2.2 米全空，正面朝 -y。"""
    g = Geo(600 + i)
    w, d, k = 3.2, 2.3, .16
    for a in (rect(-w / 2, w / 2, -d / 2, -d / 2 + k), rect(-w / 2, w / 2, d / 2 - k, d / 2), rect(-w / 2, -w / 2 + k, -d / 2 + k, d / 2 - k), rect(w / 2 - k, w / 2, -d / 2 + k, d / 2 - k)):
        L_ = np.ptp(a, axis=0)
        n = max(1, int(round(L_.max() / 1.05)))
        ax = int(np.argmax(L_))
        for j in range(n):
            b = a.copy()
            lo, hi = a[:, ax].min(), a[:, ax].max()
            b[:, ax] = np.where(a[:, ax] == lo, lo + (hi - lo) * j / n + .005, lo + (hi - lo) * (j + 1) / n - .005)
            g.slab(ST, b, -.02, .035, bev=.015, sides=False)
    g.quad('dirt', *[(x, y, .008) for x, y in rect(-w / 2 + k, w / 2 - k, -d / 2 + k, d / 2 - k)], bake=False)
    with g.at(-w / 2 + .1, -d / 2 - .14, 0, 6):
        g.box(WOOD, (0, .02, .38), (.07, .05, 1.0), bev=0, skip='z')
        g.box(DARK, (0, -.02, .86), (.40, .04, .50), bev=.008, faces={'y': 'print:stall%d' % i})
        g.scyl(0, 0, .1, -.2, 1.0, 6, 'post')
    g.spot('stall_%d' % i, 'stall', '摊位 ' + '壹贰叁'[i - 1], (0, .1, 0), (0, -1))
    return g


def booth():
    """鲸鱼烧小摊：木架、红白条纹布棚、鲸纹幕、台面上的烤盘和食物。正面朝 -y。"""
    g = Geo(620)
    w, d = 2.5, 1.25
    for sx in (-1, 1):
        g.beam(WOOD, (sx * w / 2, -d / 2, -.1), (sx * w / 2, -d / 2, 2.10), .065, .065, bev=0)
        g.beam(WOOD, (sx * w / 2, d / 2, -.1), (sx * w / 2, d / 2, 2.42), .065, .065, bev=0)
        g.beam(WOOD, (sx * w / 2, -d / 2 - .55, 1.99), (sx * w / 2, d / 2 + .12, 2.45), .05, .06, bev=0)
        g.beam(WOOD, (sx * w / 2, -d / 2, .80), (sx * w / 2, d / 2, .80), .045, .06, bev=0, ends=False)
    for y, z in ((-d / 2, 2.07), (d / 2, 2.36)):
        g.beam(WOOD, (-w / 2 - .1, y, z), (w / 2 + .1, y, z), .05, .06, bev=0)
    n = 10
    x = np.linspace(-w / 2 - .14, w / 2 + .14, n + 1)
    ya, za, yb, zb = -d / 2 - .60, 2.02, d / 2 + .16, 2.50
    for i in range(n):
        m = CLOTH if i % 2 else WHITE
        a, b = x[i], x[i + 1]
        ym, zm = (ya + yb) / 2, (za + zb) / 2 - .035
        for q in ([(a, ya, za), (b, ya, za), (b, ym, zm), (a, ym, zm)], [(a, ym, zm), (b, ym, zm), (b, yb, zb), (a, yb, zb)]):
            g.quad(m, *q, sway=.05)
            g.quad(m, *[(p[0], p[1], p[2] - .008) for p in q[::-1]], sway=.05, ao=.72)
        v = [(a, ya, za - .16), ((a + b) / 2, ya, za - .22), (b, ya, za - .16), (b, ya, za), (a, ya, za)]
        g.poly(m, v, sway=.2)
        g.poly(m, [(p[0], p[1] + .008, p[2]) for p in v[::-1]], sway=.2, ao=.75)
    g.box(PLANK, (0, -d / 2 + .30, .86), (w + .16, .74, .055), bev=.01)
    framed(g, WOOD, PLANK, (-w / 2, -d / 2), (w / 2, -d / 2), .06, .82, .05, .02, n=(3, 1), bar=.05)
    with g.at(0, -d / 2 - .02, .83):
        g.sheet('print:maku', w - .1, .60, False, .15, (4, 2), .01)
    g.box('trim:iron', (-.55, -d / 2 + .30, .97), (.95, .46, .16), bev=.015)
    for i in range(10):
        with g.at(-.92 + .185 * (i % 5), -d / 2 + .20 + .19 * (i // 5), 1.05):
            g.lathe(GOLD, [(.055, 0), (.062, .02), (.035, .045), (0, .05)], 7, ang=60)
    framed(g, WOOD, 'print:food', (.10, -d / 2 + .05), (1.12, -d / 2 + .05), .888, 1.33, .025, .012)
    g.box(WOOD, (.61, -d / 2 + .10, 1.10), (1.02, .06, .44), bev=0, skip='y')
    for k, xx in enumerate((.35, .62, .90)):
        with g.at(xx, -d / 2 + .42, .888):
            g.lathe([VERD, RED, 'trim:navy'][k], [(.06, 0), (.065, .02), (.065, .17), (.04, .2), (.04, .23)], 8)
    for sx in (-1, 1):
        g.prop('lantern_red', (sx * (w / 2 - .02), -d / 2 - .52, 1.98), (0, -1))
        g.lamp((sx * (w / 2 - .02), -d / 2 - .52, 1.75), '#FFB27A', 4.5, 'lantern')
    g.sbox(0, -.05, w + .15, d + .1, -.2, 2.2, tag='booth')
    g.spot('booth', 'shop', '鲸鱼烧小摊', (0, -d / 2 - .95, 0), (0, 1))
    g.stand((.9, -d / 2 - 1.0, 0), (-.2, 1), 'queue', 'child')
    return g


def barrels(n=4):
    """奉献酒樽架：两层菰樽，木架铜檐。"""
    g = Geo(63)
    r, p = .30, .66
    W = n * p + .1
    for sx in (-1, 1):
        for y in (-.36, .36):
            g.box(DARK, (sx * (W / 2 + .06), y, 1.0), (.10, .10, 2.2), bev=.012, skip='zZ')
    g.box(ST, (0, 0, .02), (W + .5, 1.2, .2), bev=.025, skip='z')
    for z in (.30, 1.05):
        for y in (-.34, .34):
            g.beam(DARK, (-W / 2, y, z), (W / 2, y, z), .08, .09, bev=0, ends=False)
        for i in range(n):
            x = -W / 2 + .05 + p * (i + .5)
            with g.at(x, 0, z + .05, g.rng.uniform(-3, 3)):
                h = .60
                g.lathe(WHITE, [(r * .86, 0), (r, h * .22), (r, h * .78), (r * .86, h), (r * .7, h), (0, h * .97)], 10, ang=45)
                for k in (.21, .74):
                    g.lathe(ROPE, [(r * 1.0, h * k - .015), (r * 1.045, h * k + .015), (r * 1.0, h * k + .045)], 10)
                a = np.linspace(-.43, .43, 4)
                g.grid('print:crest', np.array([[(r * 1.03 * math.sin(v), -r * 1.03 * math.cos(v), zz) for zz in (h * .28, h * .72)] for v in a]))
    with g.at(0, 0, 2.18):
        P.gable(g, W / 2 + .4, .72, .72, .42, t=.07, raf=.5, rsz=(.045, .055), ridge=.14, ny=4)
    g.sbox(0, 0, W + .4, 1.0, -.2, 2.3, tag='barrels')
    return g


def azumaya():
    """瞭望台小亭：四柱、四坡铜顶、鲸尾宝顶、L 形坐凳。正面朝 -y。"""
    g = Geo(64)
    s = 1.45
    g.box(ST, (0, 0, .0), (3.7, 3.7, .24), bev=.03, skip='z')
    g.floor(rect(-1.85, 1.85, -1.85, 1.85), .12)
    for sx in (-1, 1):
        for sy in (-1, 1):
            g.box(ST, (sx * s, sy * s, .17), (.34, .34, .14), bev=.02, skip='z')
            g.box(WOOD, (sx * s, sy * s, 1.42), (.17, .17, 2.4), bev=.02, skip='zZ')
            g.scyl(sx * s, sy * s, .16, -.2, 2.6, 6, 'pillar')
            for d in ((sx, 0), (0, sy)):
                g.beam(WOOD, (sx * s - d[0] * .05, sy * s - d[1] * .05, 2.12), (sx * s - d[0] * .55, sy * s - d[1] * .55, 2.52), .07, .09, bev=0, ends=False)
    for a in range(4):
        with g.at(0, 0, 0, a * 90):
            g.beam(WOOD, (-s - .45, -s, 2.56), (s + .45, -s, 2.56), .14, .18, bev=.015)
            for x in np.linspace(-1.9, 1.9, 9):
                g.beam(DARK, (x * .16, -.35, 3.30), (x, -2.02, 2.70), .06, .08, bev=0, ends=False)
    P.hexroof(g, 'roof', 2.95, 2.68, 1.25, 4, PI / 4, .16, .10, .34, (1., .74, .44, .12))
    g.quad(PLANK, (-1.9, 1.9, 2.70), (1.9, 1.9, 2.70), (1.9, -1.9, 2.70), (-1.9, -1.9, 2.70), ao=.7)
    with g.at(0, 0, 4.02):
        g.lathe(VERD, [(.42, -.05), (.30, .06), (.14, .12), (.10, .2)], 8, ang=50)
        with g.at(0, 0, .17):
            g.extrude(VERD, H.tail(.42, .46), .07, .012, True)
    # 坐凳：北、西两边，带靠背
    for (cx, cy, r) in ((0, 1.28, 0), (-1.28, 0, 90)):
        with g.at(cx, cy, 0, r):
            for k in range(3):
                g.box(PLANK, (0, -.14 + .15 * k, .545), (2.5, .135, .045), bev=.008)
            for x in (-1.0, 0, 1.0):
                g.box(WOOD, (x, 0, .32), (.09, .34, .40), bev=0, skip='zZ')
            for z in (.80, .98):
                g.beam(WOOD, (-1.4, .20, z), (1.4, .20, z), .04, .09, bev=0)
            g.sbox(0, .02, 2.6, .5, -.2, 1.1, tag='bench')
    P.tsuri(g, (0, 0, 2.66), 1.3, WARM, 6)
    g.spot('azumaya', 'sit', '瞭望亭的长凳', (.2, 1.22, .57), (0, -1))
    g.stand((-1.18, -.4, .57), (1, 0), 'sit', 'elder')
    return g


def pano():
    """观景说明台：两根石脚托着斜面画板，读者站在 -y 一侧。"""
    g = Geo(65)
    for sx in (-1, 1):
        g.box(ST, (sx * 1.15, .08, .38), (.34, .30, .9), bev=.03, skip='z')
    with g.at(0, .05, .93, tilt=32):
        g.box(WOOD, (0, 0, 0), (3.2, .72, .08), bev=.015, skip='Z')
        g.quad('print:pano', (-1.55, -.30, .043), (1.55, -.30, .043), (1.55, .30, .043), (-1.55, .30, .043))
        g.poly(WOOD, [(-1.585, -.345, .04), (1.585, -.345, .04), (1.585, .345, .04), (-1.585, .345, .04)])
    g.sbox(0, .06, 3.2, .62, -.2, 1.2, tag='pano')
    return g


def east_gate():
    """东口冠木门：两根方柱、贯木、小铜檐，挂「东参道」。正面朝 -y，净宽 6.3 米。"""
    g = Geo(66)
    X = 3.36
    for sx in (-1, 1):
        g.box(ST, (sx * X, 0, .06), (.66, .66, .36), bev=.03, skip='z')
        g.box(DARK, (sx * X, 0, 2.05), (.34, .34, 3.7), bev=.025, skip='zZ')
        g.box(GOLD, (sx * X, 0, .36), (.37, .37, .24), bev=.01, skip='zZ')
        g.box(DARK, (sx * X, .72, 1.05), (.2, .2, 2.0), bev=.015, skip='z')            # 控柱
        g.beam(DARK, (sx * X, 0, 1.70), (sx * X, .74, 1.70), .09, .14, bev=0, ends=False)

        g.sbox(sx * X, .3, .6, 1.1, -.2, 3.8, tag='gate')
    g.beam(DARK, (-X - .95, 0, 3.42), (X + .95, 0, 3.42), .24, .34, bev=.025)
    g.beam(DARK, (-X - .2, 0, 2.92), (X + .2, 0, 2.92), .11, .18, bev=.012)
    for sx in (-1, 1):
        g.box(IRON, (sx * (X + .955), 0, 3.42), (.03, .27, .37), bev=0)
        g.box(GOLD, (sx * X, 0, 3.42), (.38, .28, .10), bev=.01)
    with g.at(0, 0, 4.12):
        P.gable(g, X + 1.35, .86, .86, .52, t=.08, raf=.46, rsz=(.05, .07), ridge=.18, ny=4)
    for sy, r in ((-1, 0), (1, 180)):
        with g.at(0, sy * .16, 2.80, r, tilt=6):
            g.box('trim:dark', (0, 0, .30), (1.66, .06, .74), bev=.012)
            g.quad('print:eastg', (-.77, -.034, -.03), (.77, -.034, -.03), (.77, -.034, .63), (-.77, -.034, .63))
        for sx in (-1, 1):
            P.tsuri(g, (sx * 2.2, sy * .0 + .0, 2.84), 1.25, WARM, 6, lamp=sy < 0) if sy < 0 else None
    return g


def chain_fence(g, pts, h=1.7, lean=0., seed=0):
    """旧铁丝网：铁管立柱、横杆、网片，有几格歪着。"""
    q = np.random.default_rng(seed)
    for a, b in zip(pts[:-1], pts[1:]):
        a, b = np.array(a, float), np.array(b, float)
        n = max(1, int(round(np.linalg.norm(b[:2] - a[:2]) / 1.65)))
        t = unit(b[:2] - a[:2])
        m = A3(-t[1], t[0], 0)
        for i in range(n):
            p, r = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
            k0, k1 = m * lean * q.uniform(0, 1), m * lean * q.uniform(0, 1)
            up = A3(0, 0, h)
            g.cyl(RUST, p - (0, 0, .3), p + up + k0, .032, .03, 6)
            g.cyl(RUST, p + up * .97 + k0, r + up * .97 + k1, .018, .018, 5, (False, False))
            V = [p + (0, 0, .04), r + (0, 0, .04), r + up * .97 + k1, p + up * .97 + k0]
            g.add('leaf:chain', np.array([V]), ao=.95, two=True, bake=False)
        if np.allclose(b, pts[-1]):
            g.cyl(RUST, b - (0, 0, .3), b + (0, 0, h), .032, .03, 6)


def koi_ring(g, k, c, R, n, secs, seed):
    """一圈锦鲤绕着 c 转（A_koi_ring*），背脊刚好露出水面。"""
    q = np.random.default_rng(seed)
    with g.obj('A_koi_ring%d' % k, (*c, G.WATER), 'turn', (0, 0, 1), 360, secs, 'loop'):
        a = q.random() * 6
        for i in range(n):
            a += 2 * PI / n + q.uniform(-.28, .28)
            r, S = R * q.uniform(.62, 1.08), q.uniform(.46, .72)
            with g.at(c[0] + r * math.cos(a), c[1] + r * math.sin(a), G.WATER - .012, math.degrees(a)):
                t = np.linspace(0, 1, 7)
                x = -.10 * S * np.sin(t * PI * 1.3 + q.uniform(-.4, .4))
                pts = np.column_stack([x, S * (.5 - t), np.zeros(7)])
                m = 'print:koi%d' % int(q.integers(3))
                g.tube(m, pts, S * np.array([.03, .085, .115, .108, .08, .048, .022]), 7, sq=.55, bake=False)
                e = pts[-1]
                g.quad(m, e + (0, .03, .006), e + (-.09 * S * 1.6, -.2 * S, .012), e + (0, -.13 * S, .010), e + (.11 * S * 1.6, -.22 * S, .012), bake=False, N=np.broadcast_to([0, 0, 1.], (1, 4, 3)))
                for sx in (-1, 1):
                    p = pts[2]
                    v = [p + (sx * .08 * S, .03, .004), p + (sx * .22 * S, -.05 * S, .006), p + (sx * .20 * S, -.14 * S, .006), p + (sx * .08 * S, -.05, .004)]
                    g.quad(m, *(v if sx < 0 else v[::-1]), bake=False)


def cascade(g):
    """西岸三叠小瀑布：石缝里冒出的泉水，从境内东坡一阶一阶落进鲸池。"""
    q = np.random.default_rng(67)
    y = lambda x: 6.1 + .11 * (40 - x)
    # 每叠：(水面起点 x, 水口 x, 水面高, 落点 x, 落点高, 半宽)
    S = [(31.9, 33.85, 8.05, 34.15, 6.62, .50), (34.15, 35.70, 6.60, 36.05, 4.76, .60), (36.05, 37.35, 4.74, 37.75, 2.52, .68), (37.75, 39.72, 2.50, 39.98, G.WATER - .04, .78)]
    for i, (x0, x1, z, x2, z2, w) in enumerate(S):
        zz = lambda t: z - (.0 if i < 3 else .72 * smooth(np.array(t)))           # 末段是浅滩
        rows = []
        for t in np.linspace(0, 1, 4):
            x = x0 + (x1 - x0) * t
            k = w * (1.25 - .25 * t + .12 * math.sin(t * 7 + i))
            rows.append([(x, y(x) + s * k, zz(t) + .012 * abs(s)) for s in (-1, 0, 1)])
        g.grid('water', np.array(rows), flip=False, bake=False)
        zl = float(zz(1))
        t = np.array([0, .10, .34, .68, 1.])                                      # 水帘：先外抛再直落
        px, pz = x1 + (x2 - x1) * np.sqrt(t), zl - (zl - z2) * t
        px[0], pz[1] = x1 - .06, zl - (zl - z2) * .05
        F = np.array([[(a_, y(a_) + s * w * (.96 + .14 * k), b_) for s in np.linspace(-1, 1, 4)] for a_, b_, k in zip(px, pz, t)])
        F[:, 1:3, 0] += .05 * np.sin(np.pi * t)[:, None]
        g.grid('print:fall', F, flip=False, bake=False, uv=_rect_uv('print:fall', 1 - t * (.98 if zl - z2 > 1 else .5), np.linspace(0, 1, 4)), ao=1.)
        # 水口下面和两侧的岩石，把台子托住
        d = zl - z2
        g.rock((x1 - .62, y(x1), z2 - .35), (.74, w + .75, d + .45), 670 + i, 1, .0, sink=.52, cuts=9, rot=0)
        for sg in (-1, 1):
            for j in range(3):
                r = q.uniform(.44, .74) * (1.12 if j == 0 else .85)
                xx = x1 + (-.10, -.95, -1.75)[j] * (1 if i < 3 else .8)
                yy = y(xx) + sg * (w + r * .62 + (.0, .12, .22)[j])
                h = float(G.land(xx, yy))
                top_ = zl + q.uniform(.12, .42)
                rz = max(.5, (top_ - h) * .78)
                g.rock((xx, yy, h - .25), (r, r * q.uniform(.85, 1.15), rz), 680 + i * 10 + j + (sg > 0) * 5, 1, .55, sink=.12)
        for j in range(4):                                                       # 落点溅起的白沫
            a_ = q.uniform(-1, 1)
            with g.at(x2 + q.uniform(.0, .16), y(x2) + a_ * w * .95, z2 + (.0 if i < 3 else .03), q.uniform(0, 90)):
                k = q.uniform(.12, .20)
                g.lathe('print:paper', [(k, -.03), (k * .86, .05), (k * .4, .10), (0, .115)], 7, ang=80, bake=False)
    g.rock((31.55, y(31.6), 8.1), (.85, 1.25, 1.15), 719, 1, .7, sink=.35)       # 泉眼的靠山石
    for i in range(6):                                                           # 池里的碎石
        a_ = -1.35 + 2.7 * i / 5 + q.normal() * .1
        r = q.uniform(.24, .42)
        g.rock((40.25 + .85 * math.cos(a_), y(40) + 1.65 * math.sin(a_), G.WATER - .25), (r, r, r * .9), 720 + i, 1 if r > .3 else 0, .3, sink=.2)
    for i in range(8):                                                           # 往外荡开的浮沫
        a_, r = q.uniform(-1.1, 1.1), q.uniform(.45, 1.5)
        with g.at(40.05 + r * math.cos(a_), y(40) + r * math.sin(a_), G.WATER + .003, q.uniform(0, 180)):
            k = q.uniform(.05, .12)
            g.lathe('print:paper', [(k, .0), (k * .6, .018), (0, .02)], 6, ang=80, bake=False, sx=1.5)


def _rect_uv(name, v, u):
    """把 (v, u) 网格铺满图集里的一块；v = 1 是图的上边。"""
    u0, v0, u1, v1 = kit.RECTS[name]
    U, V = np.meshgrid(u0 + (u1 - u0) * np.asarray(u), v0 + (v1 - v0) * np.asarray(v))
    return np.stack([U, V], -1)


def dry_garden(g, x0, x1, y0, y1, z):
    """鲸纹枯山水：耙出直纹的白砂，三处岛石外套着涟漪，石头是浮出海面的鲸背、鲸尾。"""
    G_ = []
    n = int((y1 - y0) / .27)
    for i in range(2 * n + 1):
        yy = y0 + (y1 - y0) * i / (2 * n)
        G_.append([(x, yy, z + (.052 if i % 2 else .014) * (1 if 0 < i < 2 * n else 0)) for x in (x0, (x0 + x1) / 2, x1)])
    ao = np.where(np.arange(2 * n + 1) % 2, 1., .76)                              # 耙沟用顶点色压暗，远看也有纹
    g.grid(WHITE, np.array(G_), su=False, sv=True, flip=True, bake=False, ao=np.repeat(ao[:, None], 3, 1))
    isl = [(x0 + 2.9, y0 + 3.1, 2.05, 6), (x1 - 2.2, y0 + 4.7, 1.45, 4), (x1 - 2.6, y0 + 1.6, 1.05, 3)]
    for cx, cy, r, k in isl:
        prof = [(r, .012)]
        for j in range(k):
            prof += [(r - .13 - .27 * j, .072), (r - .27 - .27 * j, .040)]
        prof.append((max(.05, r - .27 * k - .3), .045))
        with g.at(cx, cy, z):
            ra = np.array([.76] + [1., .76] * k + [.80])
            g.lathe(WHITE, [(p, h) for p, h in prof], 26, ang=1, bake=False, ao=np.repeat(ra[:, None], 26, 1))
    cx, cy, _, _ = isl[0]
    with g.at(cx, cy + .1, z - .42, 62):
        P.whale(g, ST, 3.0, [(-.44, .24), (-.28, .27), (-.08, .27), (.12, .22), (.27, .10), (.35, -.05), (.42, -.2)], 0, eye='print:plain_dark', ring=(8, 8), fluke=0, fin=0)
    cx, cy, _, _ = isl[1]
    with g.at(cx, cy, z - .1, 24):                        # 尾巴扬出“海面”
        P.flukes(g, ST, A3(0, .0, .92), A3(0, -.25, .97), A3(0, -.97, -.25), .78, .10, .14)
        g.tube(ST, [(0, .28, -.2), (0, .22, .25), (0, .10, .65), (0, -.01, 1.0)], [.34, .25, .15, .10], 9, (False, False))
    cx, cy, _, _ = isl[2]
    g.rock((cx, cy, z), (.46, .36, .34), 731, 1, .55, sink=.3)
    k = .2                                                 # 边石
    for a in (rect(x0 - k, x1 + k, y0 - k, y0), rect(x0 - k, x1 + k, y1, y1 + k), rect(x0 - k, x0, y0, y1), rect(x1, x1 + k, y0, y1)):
        s = np.ptp(a, axis=0)
        ax = int(np.argmax(s))
        m = max(1, int(round(s[ax] / 1.3)))
        lo = a[:, ax].min()
        for j in range(m):
            b = a.copy()
            b[:, ax] = np.where(a[:, ax] == lo, lo + s[ax] * j / m + .006, lo + s[ax] * (j + 1) / m - .006)
            g.slab(ST, b, z - .05, z + .13, bev=.025)
    g.sbox((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0 + .3, y1 - y0 + .3, z - .2, z + 1.2, tag='garden')


def chime_walk(g):
    """风铃廊：竹木花架顺着往竹林的缓坡走，挂满玻璃风铃。"""
    p = G.PATH['bam2']
    us = np.linspace(1.5, 9.3, 6)
    top_ = lambda u: float(p.z(u)) + 2.66
    pt = lambda u, o, z: A3(*p.at(u, o), z)
    W = 1.46
    for u in us:
        z = float(p.z(u))
        for sg in (-1, 1):
            a = p.at(u, sg * W)
            g.box(ST, (*a, z + .02), (.3, .3, .24), bev=.025, skip='z')
            g.beam(DARK, (*a, z + .1), (*a, top_(u) - .04), .12, .12, bev=.012, ends=False)
            g.beam(DARK, pt(u, sg * W, top_(u) - .48), pt(u, sg * (W - .42), top_(u) - .06), .06, .08, bev=0, ends=False)
            g.scyl(a[0], a[1], .1, z - .2, z + 2.5, 6, 'pillar')
        g.beam(DARK, pt(u, -W - .38, top_(u)), pt(u, W + .38, top_(u)), .11, .15, bev=.012)
    for o in (-W, -.5, .5, W):
        g.beam(DARK if abs(o) > 1 else BAMB, pt(us[0] - .45, o, top_(us[0] - .45) + .10), pt(us[-1] + .45, o, top_(us[-1] + .45) + .10), .08 if abs(o) > 1 else .05, .09 if abs(o) > 1 else .05, bev=0)
    k = 0
    for u in np.arange(us[0] + .28, us[-1], .52):
        for o in ((-.95, .05, .98) if k % 2 else (-.45, .52)):
            if g.rng.random() < .94:
                P.windchime(g, pt(u, o + g.rng.uniform(-.06, .06), top_(u) + (.05 if abs(o) < .6 else .0)), g.rng.uniform(.16, .30), int(g.rng.integers(12)), g.rng.uniform(0, 90))
        g.cyl(BAMB, pt(u, -W, top_(u) + .10), pt(u, W, top_(u) + .10), .014, .014, 4, (False, False))
        k += 1
    for sg in (-1, 1):                                       # 架脚的绣球和垂藤
        for u in np.arange(us[0] + .7, us[-1], 1.56):
            q = p.at(u, sg * (W + .42))
            L.crown(g, (*q, gz(*q) + .30), (.46, .46, .40), 9, 'hyd', .52, int(u * 10), .74, .25)
    g.at_ground('chimes', 'look', '风铃廊', *p.at(5.0, .0), (-1, .1))


# ---------- 各区 ----------
def south(g, q):
    z = Z0
    G.pave(g, -2.2, 2.2, -72.97, -57.05, z, 11)
    g.floor(rect(-2.2, 2.2, -73, -57.02), z + .035)
    G.ditch(g, (-6.5, -73), (-6.5, -57.02), z, 1)
    G.ditch(g, (6.5, -73), (6.5, -57.02), z, -1)
    g.put(P.torii_stone(), 0, -69.3, z)
    g.put(pillar('print:pname', .52, 2.48, .1, .12, 12), 5.35, -71.7, z, -4)
    g.put(P.board('print:map', 1.8, 1.35, .72), -5.2, -66.9, z, rot(1, -.12))
    g.at_ground('map', 'board', '镜原神社境内图', -4.0, -66.95, (-1, 0))
    for i, y in enumerate((-64.3, -61.3, -58.3)):
        for sx in (-1, 1):
            g.put(P.lantern(2.02 + q.uniform(-.05, .1), 20 + i * 2 + (sx > 0)), sx * 4.75, y, z, q.uniform(-4, 4))
    for i, y in enumerate((-62.8, -59.8)):
        g.put(P.nobori(i), -5.95, y, z)
        g.put(P.nobori(1 - i), 5.28, y, z)
    # 南缘石垣上的玉垣，刻捐赠人名
    zt = lambda x: Z0 + .55 + 1.05 * float(smooth(np.array((abs(x) - 8) / 9)))
    for sg in (-1, 1):
        e = [8.35, 10.6, 13.0, 15.6, 24.1, 32.5, 41.0]
        for a, b in zip(e[:-1], e[1:]):
            zz = zt((a + b) / 2) + .05
            x0, x1 = (a, b) if sg > 0 else (-b, -a)
            P.tamagaki(g, (x0, -71.16), (x1, -71.16), zz, 1.02, True, int(a * 3 + sg), .46, solid=False)
        for x in np.arange(42.3, 71 if sg > 0 else 72, 2.25):
            g.pr('hedge', sg * x, -70.95, (0, -1), 1., float(G.land(sg * x + np.array([-.9, -.4, .4, .9]), -71.1).min()))
    for x in (-52.4, 47.6):
        g.pr('bench_stone', x, -72.05, (0, -1))
    G.stairs(g, G.PATH['F1'], 3.2, 31)
    G.ears(g, G.PATH['F1'], 3.2, 32)
    g.walk.append(([(0, -73), (0, -66), (0, -57.02), (0, -47.5)], 4.4))
    g.spawns.append(('south', 0, -71.0, 0))
    g.areas.append(('参道', (0, -60), (15, 27)))
    for x, y, f, po, w in ((2.9, -67.2, (-.3, 1), 'phone', 'student'), (-3.4, -61.8, (.6, .8), 'stand', 'elder'), (1.2, -62.6, (1, .3), 'chat', 'student'), (2.2, -62.2, (-1, -.3), 'chat', 'student'), (-1.4, -58.4, (0, 1), 'stand', 'adult')):
        g.who(x, y, f, po, w)


def terrace(g, q):
    z = ZA
    G.pave(g, -2.2, 2.2, -47.44, -38.7, z, 41)
    g.floor(rect(-2.2, 2.2, -47.5, -38.7), z + .035)
    c = [(-2.3, -38.6), (2.3, -38.6), (7.1, -32.4), (7.1, -29.65), (1.9, -29.65), (1.5, -32.2)]
    G.crazy(g, c, z, 42, .82)
    g.floor(inset(kit.ccw(c), .25), z + .03)
    G.crazy(g, [(-2.4, -40.9), (-2.4, -38.8), (-7.0, -38.4), (-21.9, -36.7), (-21.9, -39.3), (-8, -40.9)], z, 43, .80, drop=.12)
    G.crazy(g, [(2.5, -38.9), (2.6, -41.6), (8.7, -41.6), (8.7, -39.4), (22.6, -37.6), (22.6, -35.4), (9.0, -36.4), (4.4, -37.0)], z, 44, .80, drop=.12)
    tz = Geo(0)
    tz.put(H.temizuya())
    g.put(tz, -8.3, -36.3, z, 24)
    g.put(H.teahouse(), 15.7, -42.4, z, -90)
    # 茶座
    for y in (-44.6, -41.2):
        P.bench_red(g, 9.9, y, z, 90)
    P.parasol(g, 9.05, -42.9, z)
    g.spot('tea_seat', 'sit', '茶屋缘台', (9.75, -44.3, z + .43), (-1, 0))
    for y, f, w in ((-44.9, (-1, 0), 'elder'), (-41.5, (-1, 0), 'student'), (-40.9, (-1, 0), 'student')):
        g.stand((9.75, y, z + .43), f, 'sit', w)
    g.put(P.nobori(0, 5), 11.7, -46.6, z, -90)
    g.put(P.nobori(1, 6), 11.7, -37.9, z, -90)
    # 摊位空地
    for i, x in enumerate((-12.3, -15.9, -19.5 + .1)):
        g.put(pitch(i + 1), x, -44.7, z, 180)
    g.put(booth(), -7.9, -44.7, z, 180)
    ps = [(-10.4, -46.35), (-14.1, -46.35), (-17.7, -46.35), (-21.1, -45.6)]
    for x, y in ps:
        g.box(ST, (x, y, z + .02), (.26, .26, .2), bev=.02, skip='z')
        g.beam(WOOD, (x, y, z), (x, y, z + 2.75), .09, .09, bev=.01)
        g.scyl(x, y, .1, z - .2, z + 2.7, 6, 'pole')
        g.prop('lantern_red', (x + .0, y + .22, z + 2.6), (0, 1))
        g.lamp((x, y + .22, z + 2.3), '#FFB27A', 5, 'lantern')
        g.beam(WOOD, (x, y, z + 2.62), (x, y + .3, z + 2.62), .04, .04, bev=0)
    for a, b in zip(ps[:-1], ps[1:]):
        g.prop('string_lights', (a[0] - .03, a[1], z + 2.66), (b[0] - a[0], b[1] - a[1]))
        g.lamp(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z + 2.4), '#FFE1A8', 5, 'lantern')
    for id, x, y, f in (('crates', -9.6, -46.5, (0, 1)), ('boxes', -5.9, -45.9, (.4, 1)), ('crates', -21.2, -42.6, (1, .1)), ('vending_a', 13.6, -30.35, (0, -1)), ('vending_b', 14.85, -30.35, (0, -1)), ('bins', 16.2, -30.2, (0, -1)),
                        ('notice_board', 10.6, -30.15, (0, -1)), ('bench_wood', -14.6, -35.0, (0, -1)), ('bench_wood', 18.9, -31.6, (-.75, -.66)), ('planter', 11.7, -35.0, (0, -1)), ('a_board', 12.45, -38.2, (-1, .35)), ('pots', 11.8, -46.0, (-1, 0))):
        g.pr(id, x, y, f)
    g.lamp((14.2, -31.0, z + 1.4), '#DDF0FF', 5, 'neon')
    g.spot('bench_sakura', 'sit', '樱树下的长椅', (-14.6, -35.05, z + .45), (0, -1))
    g.stand((-14.1, -35.05, z + .45), (0, -1), 'sit', 'elder')
    g.pr('sakura_b', -14.6, -32.6, scale=1.05)
    P.stones_ring(g, -14.6, -32.6, z, 1.15, 11, 45, .24)
    g.pr('maple', 21.0, -33.2, scale=.8)
    P.stones_ring(g, 21.0, -33.2, z, .8, 8, 46, .2)
    g.pr('sakura_young', -20.6, -34.4)
    # 南缘玉垣与东缘竹篱
    for a, b, s in (((-20.2, -47.2), (-4.45, -47.2), 1), ((4.45, -47.2), (20.2, -47.2), 2), ((20.35, -47.1), (22.7, -44.55), 3), ((-22.2, -44.9), (-20.35, -47.1), 4)):
        P.tamagaki(g, a, b, z, .92, True, 50 + s, .46)
    P.kakine(g, [(22.75, -44.4, z), (22.75, -38.1, z)], .95, 1.5, 55)
    P.kakine(g, [(22.75, -34.9, z), (22.75, -32.7, z)], .95, 1.5, 56)
    for x, y in ((-4.9, -45.9), (4.9, -45.9), (1.25, -30.5), (7.75, -30.5)):
        g.put(P.lantern(2.0, int(60 + x)), x, y, z, 0)
    g.at_ground('wifi', 'wifi', '参道信标', 6.6, -45.0, (0, 1))
    g.areas.append(('中段平台', (0, -38.5), (46, 18.5)))
    for x, y, f, po, w in ((-6.4, -42.6, (-.3, -1), 'queue', 'student'), (-12.0, -42.2, (.2, -1), 'chat', 'adult'), (-13.1, -42.4, (1, -.3), 'chat', 'adult'), (3.6, -43.0, (-.6, .8), 'phone', 'student'), (13.6, -31.5, (0, 1), 'queue', 'student'),
                           (10.5, -31.2, (0, 1), 'stand', 'elder'), (4.9, -33.6, (-.1, 1), 'stand', 'student'), (-17.6, -38.4, (1, 0), 'stand', 'adult')):
        g.who(x, y, f, po, w)
    g.walk += [([(0, -47.5), (0, -39.2), (3.4, -34.0), (4.5, -29.5)], 3.6), ([(0, -39.2), (-9.5, -39.8), (-22.5, -38.0)], 2.4), ([(0, -39.2), (8.5, -37.6), (23, -36.5)], 2.4), ([(0, -39.2), (6.4, -41.4), (8.0, -40.0), (11.6, -39.2)], 2.0)]
    g.sound('park', (0, -40, z + 2), 26)


def tunnel(g, q):
    """F2：十五座朱红鸟居排成的隧道。"""
    p = G.PATH['F2']
    G.stairs(g, p, 2.46, 71)
    G.curbs(g, p, 2.48, .34, .10, 72)
    n = 15
    us = np.linspace(.55, p.L - .45, n)
    for i, u in enumerate(us):
        t = unit(p.at(u + .2) - p.at(u - .2))
        g.put(P.torii_red(4.3 + q.uniform(-.05, .05), 4.35 + q.uniform(-.10, .12) + (.12 if i == 0 else 0), 80 + i, i % 12, (i * 5 + 3) % 12, lamp=i % 2 == 0, plaque=i == 0, back=((i * 7 + 2) % 12, (i * 3 + 6) % 12)),
              *p.at(u), float(p.z(u)), rot(*-t))
    g.at_ground('tunnel', 'photo', '听潮鸟居坡', 4.5, -31.6, (-.05, 1))
    g.areas.append(('鸟居坡', (2, -23.8), (12, 13)))
    g.walk.append(([tuple(p.at(u)) for u in np.linspace(0, p.L, 6)], 3.6))
    # 中段落脚平台 B
    z = ZB
    G.crazy(g, inset(G.PLAT['B'][0], .15), z, 73, .82, drop=.05)
    g.floor(inset(G.PLAT['B'][0], .4), z + .03)
    g.put(P.hokora(.95, 74), -6.0, -15.7, z, 90)
    g.pr('bench_stone', 5.95, -15.8, (-1, 0))
    g.spot('landing_seat', 'sit', '石阶半途的石凳', (5.95, -15.8, z + .45), (-1, 0))
    g.stand((5.95, -16.3, z + .45), (-1, 0), 'sit', 'elder')
    g.at_ground('hokora', 'look', '半山小祠', -3.9, -15.7, (-1, 0))
    G.stairs(g, G.PATH['F3'], 3.2, 75)
    G.ears(g, G.PATH['F3'], 3.2, 76)
    p3 = G.PATH['F3']
    for i, u in enumerate((1.6, 4.9, 8.2)):
        for sg in (-1, 1):
            a = p3.at(u, sg * 5.15)
            zz = float(G.land(*a))
            g.box(ST, (*a, zz - .1), (.9, .9, .7), bev=.04, skip='z')
            g.put(P.lantern(2.0, 90 + i * 2 + (sg > 0)), *a, zz + .25, 0)
    g.walk += [([(0, -18), (0, -13.5)], 3.6), ([(0, -13.5), (0, -3.64), (0, 1.5)], 4.4)]
    g.who(2.6, -15.2, (-.5, .8), 'phone', 'student')
    g.who(-3.2, -16.6, (-.9, .3), 'stand', 'elder')


def precinct(g, q):
    z = ZC
    # 石板路
    G.pave(g, -2.4, 2.4, -3.55, 9.6, z, 101)
    g.floor(rect(-2.4, 2.4, -3.64, 9.6), z + .035)
    G.pave(g, -23.9, -2.4, .55, 2.45, z, 102, 'x', kerb=False)
    g.floor(rect(-24, -2.4, .55, 2.45), z + .035)
    G.pave(g, 2.4, 23.9, 2.05, 3.95, z, 103, 'x', kerb=False)
    g.floor(rect(2.4, 24, 2.05, 3.95), z + .035)
    G.steppers(g, [(11.3 + .12 * math.sin(k), 4.6 + .78 * k) for k in range(24)], z, 104)
    G.steppers(g, [(-9.1 + .15 * math.sin(k * 1.3), 3.1 + .80 * k) for k in range(39) if 3.1 + .8 * k < 33.8], z, 105)
    # 注连柱
    for sx, pr in ((-1, 'print:shimeR'), (1, 'print:shimeL')):
        g.put(pillar(pr, .44, 3.25, .5, .82, 106 + sx), sx * 3.6, -2.45, z)
    P.shimenawa(g, (-3.6, -2.46, z + 3.42), (3.6, -2.46, z + 3.42), .42, .10, 20, 5, 4, s=.46)
    # 石鲸、灯笼
    g.put(P.guard_whale(26, 1), -4.2, 5.9, z, 14)
    g.put(P.guard_whale(0, 2), 4.2, 5.9, z, -14)
    for i, (x, y) in enumerate(((-4.6, -.8), (4.6, -.8), (-3.8, 9.0), (3.8, 9.0))):
        g.put(P.lantern(2.15 if i < 2 else 1.9, 110 + i), x, y, z)
    g.at_ground('guard_whale', 'look', '镇守石鲸', -2.7, 4.6, (-.8, .6))
    # 拜殿、币殿、本殿、瑞垣
    g.put(H.haiden(), 0, 18, z)
    g.put(H.corridor(5.0), 0, 22.1, z)
    g.put(H.honden(), 0, 30, z)
    H.fence_shrine(g, [(-2.0, 22.9, z), (-6.1, 22.9, z), (-6.1, 34.1, z), (6.1, 34.1, z), (6.1, 22.9, z), (2.0, 22.9, z)], 1.9, 107)
    g.at_ground('saisen', 'item', '赛钱箱', .75, 10.75, (0, 1))
    g.at_ground('altar', 'look', '拜殿 · 鲸神', -.75, 10.6, (0, 1))
    # 御神木
    L.sacred(g, -14.6, 10.8, z)
    g.put(P.board('print:treeb', .9, .63, .72, True, 108, post=.07), -11.0, 6.9, z, rot(.55, -.83))
    g.at_ground('sacred_tree', 'look', '御神木', -10.6, 5.6, (-.65, .76))
    g.at_ground('cat', 'cat', '大吉', -12.35, 7.35, (.4, -.9))
    g.pr('bench_wood', -20.6, 6.6, (.8, .6))
    g.spot('tree_seat', 'sit', '神木旁的长椅', (-20.6, 6.6, z + .45), (.8, .6))
    g.stand((-20.3, 6.2, z + .45), (.8, .6), 'sit', 'elder')
    g.put(legend(), -9.6, -1.75, z, 180)
    g.at_ground('legend', 'look', '由来碑', -9.6, -.1, (0, -1))
    # 绘马架、神签、授与所
    for i, x in enumerate((8.4, 12.05, 15.7)):
        g.put(P.ema_rack(2.7, 120 + i, i * 5, both=True), x, .05, z, 0)
    g.at_ground('ema', 'look', '绘马架', 11.3, -1.2, (.1, 1))
    g.put(H.kiosk(), 18.9, 7.0, z, -90)
    g.put(P.tie_rack(2.2, 123), 17.3, 9.75, z, 0)
    g.put(H.office(), 19.0, 15.3, z, -90)
    g.put(H.fuda_box(), 21.9, 22.2, z, -90)
    g.put(barrels(4), -10.9, 21.6, z, rot(.72, -.7))
    # 西北角小祠群
    for i, (x, y, r, s) in enumerate(((-20.0, 23.6, 78, .9), (-19.6, 27.0, 62, 1.0), (-17.6, 30.2, 40, .85))):
        g.put(P.hokora(s, 125 + i, offer=i != 1), x, y, z, r)
    g.at_ground('hokora_row', 'look', '三尊小祠', -16.0, 26.2, (-.95, .2))
    j_ = np.random.default_rng(77)
    for a, b, n in (((-9.9, 24.2), (-15.2, 25.6), 9), ((-15.9, 25.3), (-18.1, 24.0), 4), ((-15.9, 26.3), (-17.8, 26.5), 3), ((-15.5, 27.0), (-16.6, 28.9), 4)):      # 走到三座小祠的飞石
        G.steppers(g, [np.array(a) * (1 - t) + np.array(b) * t + j_.uniform(-.10, .10, 2) for t in np.linspace(0, 1, n)], z, 780 + n, (.27, .36), .035)
    # 枯山水
    dry_garden(g, 9.3, 19.4, 24.4, 31.0, z)
    g.at_ground('garden', 'look', '鲸纹枯山水', 12.6, 23.2, (0, 1))
    g.pr('bench_stone', 15.6, 22.9, (0, 1))
    g.spot('garden_seat', 'sit', '枯山水前的石凳', (15.6, 22.9, z + .45), (0, 1))
    g.stand((16.1, 22.9, z + .45), (0, 1), 'sit', 'adult')
    # 境内边界
    P.tamagaki(g, (-19.9, -3.38), (-4.55, -3.38), z, 1.0, True, 131, .46)
    P.tamagaki(g, (4.55, -3.38), (19.9, -3.38), z, 1.0, True, 132, .46)
    P.tamagaki(g, (20.05, -3.3), (23.7, -.1), z, 1.0, False, 133, .46)
    P.tamagaki(g, (-23.7, -.1), (-20.05, -3.3), z, 1.0, False, 134, .46)
    P.railing(g, [(23.75, 4.75, z), (23.75, 26.9, z), (20.35, 31.8, z)], .92, 1.85, WOOD, VERD, solid=True, rails=(.5,))
    P.kakine(g, [(-23.7, 3.4, z), (-23.7, 25.8, z), (-21.8, 30.8, z)], .95, 1.5, 135)
    # 往后山的口子：告示牌、断开的绳栏
    g.put(P.board('print:noentry', 1.15, .8, .78, True, 136), -11.6, 34.2, z, rot(-.35, -.94))
    P.ropefence(g, [(-16.4, 35.1, z), (-15.1, 35.45, z)], .85, 1.3, 137)
    g.tube(ROPE, [(-15.1, 35.45, z + .75), (-14.85, 35.3, z + .3), (-14.6, 35.2, z + .04), (-14.0, 35.0, z + .03), (-13.5, 35.2, z + .03)], .022, 5, (False, False))
    g.at_ground('noentry', 'board', '前方无信号区', -12.5, 32.8, (.3, .95))
    for id, x, y, f in (('bench_wood', 21.9, 5.6, (-1, 0)), ('maple', 20.9, 26.9, (0, -1)), ('sakura_young', 14.2, 21.3, (0, -1)), ('sakura_c', -20.9, 16.8, (0, -1)), ('pine', 7.6, 33.6, (0, -1)), ('pine', -8.2, 32.9, (0, -1)), ('pots', 22.6, 9.9, (-1, 0))):
        g.pr(id, x, y, f, .9 if id == 'maple' else 1.)
    P.stones_ring(g, 14.2, 21.3, z, .8, 9, 138, .2)
    P.stones_ring(g, -20.9, 16.8, z, 1.0, 10, 139, .22)
    g.at_ground('keeper', 'talk', '守山人', 5.9, 9.6, (-.6, -.8))
    g.spawns.append(('precinct', 0, .6, 0))
    g.areas.append(('境内', (0, 16), (48, 40)))
    for x, y, f, po, w in ((-.4, 9.9, (0, 1), 'queue', 'student'), (1.7, 9.4, (0, 1), 'queue', 'adult'), (9.0, -1.15, (-.1, 1), 'stand', 'student'), (15.2, -1.2, (.1, 1), 'stand', 'adult'), (13.4, 4.9, (.9, .3), 'chat', 'student'), (14.3, 5.3, (-.9, -.3), 'chat', 'student'),
                           (16.6, 8.6, (.1, 1), 'stand', 'child'), (-8.0, 7.6, (-.9, .4), 'phone', 'student'), (-17.5, 21.4, (-.6, .8), 'stand', 'elder'), (11.0, 22.6, (.3, 1), 'stand', 'adult'), (-3.0, .2, (.4, .9), 'phone', 'student'), (14.6, 17.6, (1, -.1), 'work', 'staff')):
        g.who(x, y, f, po, w)
    g.walk += [([(0, 1.5), (0, 3.0), (0, 7.85), (0, 9.0)], 4.0), ([(0, 1.5), (-9.1, 1.5), (-24, 1.5)], 2.0), ([(0, 3.0), (11.3, 3.0), (24, 3.0)], 2.0), ([(11.3, 3.0), (11.4, 12.0), (11.2, 22.4)], 2.0), ([(0, 7.85), (-5.9, 7.85), (-8.6, 9.6)], 1.6),
               ([(-9.1, 1.5), (-8.6, 9.6), (-8.7, 20), (-9.6, 28), (-13.6, 34.9), (-13.6, 35.7)], 2.0)]
    g.sound('shrine', (0, 12, z + 3), 28)


def bamboo_path(g, q):
    for n, seed in (('bam1', 141), ('bam2', 142), ('bam3', 143), ('east', 144), ('south', 145), ('relay', 146)):
        p = G.PATH[n]
        G.rough_steps(g, p, p.w / 2, seed)
        k = max(3, int(p.L / 4.2))
        us = sorted(set([0., p.L] + [v for a, d, h, m, z in p.fl for v in (a, a + m * d)] + list(np.linspace(0, p.L, k))))
        us = [u for i, u in enumerate(us) if i == 0 or u - us[i - 1] > .3 or u == p.L]
        g.walk.append(([tuple(p.at(u)) for u in us], 2.0))
    chime_walk(g)
    # 岔口 J：石灯笼与路标石
    g.put(P.lantern(1.8, 147), -39.2, 1.1, G.ZJ, 20)
    g.rock((-43.2, 3.9, G.ZJ), (.5, .4, .62), 148, 1, .5, sink=.2)
    g.scyl(-43.2, 3.9, .42, G.ZJ - .3, G.ZJ + .7, 6, 'rock')
    # 行灯
    for n, us, sg in (('bam1', (3.5, 10.5, 17.5, 24.5, 31.5, 38.5), 1), ('bam3', (4, 11.5, 19, 26.5, 34), -1), ('east', (5, 12, 19, 26, 33, 40), -1), ('south', (3.5, 11, 18.5, 26, 32), 1), ('relay', (2.5, 13.5), 1)):
        p = G.PATH[n]
        for i, u in enumerate(us):
            if u > p.L - .6:
                continue
            s = sg if i % 2 else -sg
            a = p.at(u, s * (p.half + .36))
            zz = max(gz(*a), float(p.z(u)) - .1)
            g.put(andon(1.12 + q.uniform(-.06, .08), 150 + i, GREEN if n == 'relay' and i == 0 else WARM), *a, zz, q.uniform(0, 90))
    # 栅栏：竹篱靠竹林，绳栏靠陡坡
    def side(n, sg, u0, u1, kind, seed):
        p = G.PATH[n]
        us = np.linspace(u0, min(u1, p.L), max(2, int((min(u1, p.L) - u0) / 1.5)))
        pts = [(*p.at(u, sg * (p.half + .10)), float(p.z(u)) + .06) for u in us]
        (P.kakine if kind == 'k' else P.ropefence)(g, pts, .78 if kind == 'k' else .82, 1.5 if kind == 'k' else 2.1, seed)
    side('bam1', 1, 1.2, 20, 'k', 161)
    side('bam1', -1, 13, 31, 'k', 162)
    side('bam1', 1, 27, 40, 'r', 163)
    side('bam3', -1, 1.5, 15, 'r', 164)
    side('bam3', 1, 13, 33, 'r', 165)
    side('east', 1, 2, 24, 'r', 166)
    side('east', -1, 26, 40, 'r', 167)
    side('south', -1, 2, 16, 'r', 168)
    side('south', 1, 17, 31, 'r', 169)
    # 横过路面的树根
    for n, u, w, r in (('bam1', 21.6, 2.0, .10), ('bam3', 9.8, 2.3, .13), ('bam3', 10.6, 2.0, .08), ('bam3', 24.3, 2.2, .11), ('east', 14.8, 2.2, .12), ('east', 15.6, 2.0, .07), ('east', 30.5, 2.2, .10), ('south', 12.6, 2.1, .11), ('relay', 8.4, 2.4, .14), ('relay', 9.3, 2.1, .09), ('relay', 14.6, 2.2, .11)):
        p = G.PATH[n]
        a, b = p.at(u - .35, w), p.at(u + .45, -w)
        L.root(g, a, b, r, int(u * 10))
    g.areas.append(('竹林', (-36, -17), (24, 40)))
    p = G.PATH['bam1']
    g.at_ground('bamboo', 'look', '竹林小径', *p.at(22.5), (-.2, 1))
    for u, o, f, po, w in ((8, .5, (.6, .8), 'stand', 'adult'), (23.6, -.5, (-.5, .9), 'phone', 'student')):
        g.who(*p.at(u, o), f, po, w)
    g.walk.append(([tuple(G.PATH['bam1'].c[-1]), (-40.9, 2.7), tuple(G.PATH['bam2'].c[-1])], 2.0))
    g.walk.append(([(-40.9, 2.7), tuple(G.PATH['bam3'].c[0])], 2.0))
    g.sound('park', (-36, -14, 14), 30)


def lookout(g, q):
    global DECK
    z = ZL
    c, d, p = np.array([-51.6, 3.4]), np.array([.7071, -.7071]), np.array([.7071, .7071])
    DECK = np.array([c + d * 3 - p * 3.5, c + d * 3 + p * 3.5, c - d * 2.2 + p * 3.5, c - d * 2.2 - p * 3.5])
    with g.at(*c, z, -45):                                # 局部 -y 朝东南…… rot(-45): -y → (-.707,-.707)
        pass
    a = rot(*d)                                           # 正面朝东南
    with g.at(*c, z, a):                                  # 局部 -y = 东南
        H.planks(g, -3.5, 3.5, -3.0, 2.2, .075, 'x', PLANK, .24)
        g.quad(DARK, (-3.5, 2.2, .0), (3.5, 2.2, .0), (3.5, -3.0, .0), (-3.5, -3.0, .0), ao=.6)
        for (x0, y0), (x1, y1) in (((-3.5, -3.0), (3.5, -3.0)), ((3.5, -3.0), (3.5, 2.2)), ((3.5, 2.2), (-3.5, 2.2)), ((-3.5, 2.2), (-3.5, -3.0))):
            g.beam(DARK, (x0, y0, -.02), (x1, y1, -.02), .14, .2, bev=.015)
        for x in np.linspace(-3.0, 3.0, 5):
            g.beam(DARK, (x, 1.8, -.14), (x, -2.95, -.14), .12, .16, bev=0)
        for x in (-3.1, 0, 3.1):                           # 斜撑落在山坡上
            for y in (-2.6, -.9):
                w = g.w((x, y, 0))
                h = float(G.land(w[0], w[1]))
                g.beam(DARK, (x, y, h - z - .4), (x, y, -.1), .17, .17, bev=.015, ends=False)
                g.box(ST, (x, y, h - z + .02), (.45, .45, .4), bev=.03, skip='z')
            g.beam(DARK, (x, -.9, -1.0), (x, -2.6, -.2), .09, .12, bev=0, ends=False)
    g.floor(DECK, z + .075)
    P.railing(g, [(-60.5, 3.0, z), (-58.0, 1.15, z), (-55.2, .72, z), (-53.88, .74, z), (*(DECK[0] + (.1, .16)), z + .06), (*(DECK[1] + (-.16, -.1)), z + .06), (-49.75, 6.42, z), (-49.75, 8.2, z), (-50.95, 11.7, z), (-53.4, 13.9, z)], .98, 1.6, WOOD, VERD, rails=(.36, .66))
    e = lambda s, t: c + d * s + p * t
    g.put(P.scope(1), *e(2.3, -2.2), z + .075, rot(*-d))
    g.put(P.scope(2), *e(2.3, 2.3), z + .075, rot(*-(d + p * .25)))
    g.put(pano(), *e(2.35, .05), z + .075, rot(*-d))
    s = e(1.15, -.1)
    g.at_ground('lookout', 'photo', '潮见台', s[0], s[1], d)
    s = e(1.35, -2.2)
    g.at_ground('scope', 'look', '投币望远镜', s[0], s[1], d)
    s = e(-1.75, -2.45)
    g.pr('bench_wood', s[0], s[1], tuple(d))
    for t in (-3.12, 3.12):
        s = e(.2, t)
        g.pr('planter', s[0], s[1], tuple(-p * np.sign(t)))
    g.put(azumaya(), -59.0, 8.6, z, rot(.8, -.6))
    g.put(P.whale_kite(5.8), -52.6, 11.0, z, 24)
    with g.at(*e(-3.0, 2.75), z, rot(*-d)):                # 标高柱
        g.box(ST, (0, 0, .06), (.62, .62, .30), bev=.05, skip='z')
        g.box(WOOD, (0, 0, .98), (.27, .27, 1.70), bev=.02, skip='zZ', faces={'y': 'print:elev'})
        g.lathe(DARK, [(.205, 1.80), (.205, 1.85), (0, 1.98)], 4, True, PI / 4)
    g.scyl(*e(-3.0, 2.75), .24, z - .2, z + 1.9, 6, 'pillar')
    for id, x, y in (('flowers_a', -50.45, 9.0), ('flowers_b', -51.5, 11.35), ('bush_round', -60.0, 11.6), ('flowers_a', -56.6, 1.75), ('grass', -54.7, 1.35)):
        g.pr(id, x, y)
    g.pr('bench_wood', -56.9, 4.0, tuple(d))
    g.stand((-57.2, 3.7, z + .45), d, 'sit', 'student')
    g.stand((-56.6, 4.3, z + .45), d, 'sit', 'student')
    G.crazy(g, [(-58.6, 14.6), (-55.8, 14.6), (-54.8, 9.6), (-53.6, 5.9), (-55.2, 4.6), (-56.7, 6.4), (-57.0, 10.6)], z, 172, .80, drop=.08)
    g.put(P.lantern(1.7, 173), -54.9, 14.0, z)
    for s, t, f, po, w in ((1.2, 1.5, d, 'phone', 'student'), (.6, 2.6, d, 'stand', 'adult')):
        a = e(s, t)
        g.who(a[0], a[1], f, po, w)
    g.spawns.append(('lookout', -55.6, 8.8, 135))
    g.areas.append(('瞭望台', (-55.5, 7), (17, 19)))
    g.walk.append(([tuple(G.PATH['bam3'].c[-1]), (-56.2, 10.4), (-54.6, 6.4), tuple(e(.4, 0))], 2.0))


def pond(g, q):
    z = ZP
    G.pond(g)
    # 东口
    g.put(east_gate(), 70.2, 0, Z0, 90)
    G.pave(g, 68.4, 72.97, -2.3, 2.3, Z0, 181, 'x')
    g.floor(rect(68.4, 73, -2.3, 2.3), Z0 + .035)
    p = G.PATH['gate']
    G.stairs(g, p, 2.78, 182)
    G.curbs(g, p, 2.8, .32, .16, 183)
    for sy in (-1, 1):
        P.kakine(g, [(72.6, sy * 4.2, Z0), (70.2, sy * 4.0, Z0), (68.6, sy * 3.9, Z0 + .1)], 1.25, 1.2, 184 + sy)
        g.put(P.lantern(1.9, 186 + sy), 62.55, sy * 3.55 + .3, z)
    # 朱桥
    a, b = np.array([49.4, 15.35]), np.array([52.55, 9.15])
    L_ = float(np.linalg.norm(b - a))
    br = P.bridge(L_, 2.1, .85, 0, .02, 188)
    ang = math.degrees(math.atan2(-(b - a)[0], (b - a)[1]))
    g.put(br, *a, z + .0, ang)
    g.bridge = (a, b, br.arch)
    # 岛
    g.put(P.hokora(.8, 189, torii=False), 51.75, 6.35, z + .02, rot(.72, .69))
    g.pr('pine', 53.4, 5.5, scale=.72, z=z)
    g.pr('grass', 54.0, 8.6)
    # 跳石
    for i, (x, y) in enumerate(STONES):
        n = 9
        r = np.random.default_rng(190 + i)
        t = np.arange(n) / n * 2 * PI
        o = np.stack([x + np.cos(t) * .43 * r.uniform(.9, 1.06, n), y + np.sin(t) * .40 * r.uniform(.9, 1.06, n)], 1)
        g.slab(ST, inset(kit.ccw(o), -.10), .30, 1.24, bev=.05)
        g.slab(ST, o, 1.18, z + .02, bev=.05)
    # 池边
    g.put(P.shishiodoshi(195), 46.2, -7.0, z, 160)
    for x, y, r in ((44.2, -5.9, 10), (57.9, 11.6, 200), (45.3, 15.6, 100)):
        g.put(P.yukimi(1.05, int(x)), x, y, z, r)
    koi_ring(g, 1, (46.4, 3.4), 2.7, 6, 70, 1)
    koi_ring(g, 2, (47.3, 9.6), 2.1, 5, 55, 2)
    koi_ring(g, 3, (54.8, 1.0), 2.4, 5, 62, 3)
    cascade(g)
    G.shore(g, G.POND, True, [(*a, 1.7), (40.0, 6.1, 1.9), (58.7, 4.9, 1.0), (46.2, -7.0, .5)], 1)
    G.shore(g, G.ISLE, False, [(*b, 1.6)], 2, .3)
    lp = [(42.2, -1.6), (42.9, -2.3), (43.6, -1.5), (42.8, -.8), (56.8, 9.6), (56.0, 10.3), (55.2, 11.0), (56.9, 8.7), (44.0, 11.4), (44.9, 12.3), (43.6, 10.5), (51.2, -3.0), (52.0, -2.5), (50.4, -3.4), (57.4, .4), (57.0, 1.2), (57.6, -.5), (50.0, 12.6), (49.0, 13.1)]
    for i, (x, y) in enumerate(lp):
        s, t = q.uniform(.24, .44), q.random() * 6.28
        g.cards('leaf:lily', [(x, y, G.WATER + .012 + .004 * (i % 3))], [(s * math.cos(t), s * math.sin(t), 0)], [(-s * math.sin(t), s * math.cos(t), 0)], [(0, 0, 1.)], ao=q.uniform(.9, 1), sway=(0, 0))
    for i, (x, y) in enumerate(((44.6, 1.2), (47.0, .2), (49.4, 4.6), (45.2, 6.4), (55.4, 3.0), (53.0, -.8), (48.0, 12.4), (50.9, 2.0))):      # 漂着的小纸灯
        P.float_lamp(g, x, y, G.WATER, i)
    e, o = G.outward(G.POND, .5)
    for i in range(len(e)):                                  # 芦苇、鸢尾贴着岸边一簇簇
        if G.vnoise(e[i, 0], e[i, 1], .22, 3) > .56 and np.linalg.norm(e[i] - a) > 2.2 and np.linalg.norm(e[i] - (58.7, 4.9)) > 1.7 and np.linalg.norm(e[i] - (40, 6.1)) > 1.8:
            w = e[i] - o[i] * q.uniform(.12, .5)
            L.tufts(g, w[None], np.array([G.WATER - .15]), q, ('reed',), (.52, .85), 2, .10, sway=.7)
    # 环池小路的碎石板
    ring = catmull(np.array([(62.6, 1.6), (61.6, 6.2), (59.9, 11.6), (56.0, 16.0), (51.6, 17.9), (47.6, 18.8)]), 6)
    l, r = [], []
    for i in range(len(ring)):
        t = unit(ring[min(i + 1, len(ring) - 1)] - ring[max(i - 1, 0)])
        l.append(ring[i] + np.array([-t[1], t[0]]) * .85)
        r.append(ring[i] - np.array([-t[1], t[0]]) * .85)
    G.crazy(g, np.array(r + l[::-1]), z, 196, .78, drop=.10)
    G.crazy(g, [(62.9, -.9), (62.9, 1.6), (60.8, 1.0), (59.6, -4.0), (54.5, -7.4), (47.0, -8.9), (47.4, -7.5), (54.6, -5.9), (59.9, -2.4)][::1], z, 197, .78, drop=.10)
    for id, x, y, f in (('bench_wood', 61.4, 8.9, (-.9, -.25)), ('bench_wood', 52.4, 19.0, (0, -1)), ('bench_stone', 56.6, -7.6, (-.5, .85)), ('sakura_a', 44.4, 19.2, (0, -1)), ('maple', 57.9, 14.9, (0, -1))):
        g.pr(id, x, y, f, .9 if id == 'maple' else 1.)
    g.spot('pond_seat', 'sit', '池边长椅', (61.35, 8.9, z + .45), (-.95, -.25))
    g.stand((61.35, 9.4, z + .45), (-.95, -.25), 'sit', 'adult')
    g.stand((52.0, 18.95, z + .45), (0, -1), 'sit', 'student')
    m = (a + b) / 2
    n_ = unit(b - a)
    g.spot('bridge', 'photo', '朱桥', (*(a - n_ * 1.1), z), tuple(n_))
    g.at_ground('koi', 'look', '锦鲤', 47.8, -6.3, (-.1, 1))
    for x, y, f, po, w in ((60.4, 3.6, (-1, .2), 'stand', 'child'), (60.8, 2.7, (-1, .3), 'stand', 'adult'), (54.6, 16.6, (-.5, -.8), 'phone', 'student'), (49.6, -7.2, (.1, 1), 'stand', 'elder'), (64.0, -.0 - .9, (-1, 0), 'stand', 'student')):
        g.who(x, y, f, po, w)
    P_ = G.PATH
    g.spawns.append(('east', 71.2, 0, 270))
    g.areas.append(('鲸池', (51, 5), (26, 32)))
    g.walk += [([(73, 0), (68.4, 0), tuple(P_['gate'].at(4.9)), (62.6, .4)], 4.4), ([(62.6, .4), (61.3, 3.2), (61.1, 6.6), (59.9, 11.6), (56.0, 16.0), (49.0, 16.9), (47.2, 19.6)], 2.0),
               ([(62.6, .4), (60.0, -3.6), (54.6, -6.7), (47.2, -8.2), (41.2, -7.6)], 2.0), ([(49.0, 16.9), tuple(a), tuple(b), (53.6, 7.6)], 1.6)]
    g.sound('river', (41, 6, z + 1), 16)
    g.sound('park', (53, 8, z + 2), 22)


def relay(g, q):
    """后山深处：第零基站。"""
    z = ZR
    g.put(H.hut(), 3.6, 57.6, z, -25)
    g.put(H.tower(), -3.6, 59.4, z, 14, roll=2.6)
    hx, hy, ha = 3.6, 57.6, math.radians(-25)
    W = lambda x, y: (hx + math.cos(ha) * x - math.sin(ha) * y, hy + math.sin(ha) * x + math.cos(ha) * y)
    with g.at(hx, hy, z, -25):                              # 藤蔓把小屋缠住
        L.vines(g, (-2.35, -1.99), (-1.75, -1.99), 2.98, q, (.5, 1.3), (0, -1), .30, .95)
        L.vines(g, (-.42, -1.99), (.55, -1.99), 2.98, q, (.35, .75), (0, -1), .34, .9)
        L.vines(g, (-2.39, 1.9), (-2.39, -1.9), 2.98, q, (.5, 1.5), (-1, 0), .36, .85)
        L.ivy_wall(g, (-2.1, 1.7), (-2.1, .9), .1, 2.9, q, 16, (-1, 0))
        L.ivy_wall(g, (-2.1, -1.0), (-2.1, -1.7), .1, 2.4, q, 13, (-1, 0))
        L.ivy_wall(g, (-2.05, -1.7), (-1.72, -1.7), .1, 2.7, q, 9, (0, -1), (.24, .42))
        L.ivy_wall(g, (1.3, -1.7), (2.05, -1.7), .1, 1.1, q, 9, (0, -1), (.26, .44))
        L.ivy_wall(g, (2.1, -1.7), (2.1, -.3), .1, 1.4, q, 13, (1, 0))
        for i in range(26):                                 # 屋顶上的草
            x, y = q.uniform(-2.2, 2.2), q.uniform(-1.8, 1.8)
            if not (x > .5 and y < -.1):
                L.tufts(g, np.array([[x, y]]), np.array([3.13]), q, ('tuft0', 'fern'), (.18, .34))
    # 塔脚：注连绳、封条，常春藤顺着塔腿爬
    with g.at(-3.6, 59.4, z, 14, roll=2.6):
        w = lambda h: 1.30 * (1 - h / 15) ** .85 + .24
        C = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        for i in range(4):
            a, b = C[i], C[(i + 1) % 4]
            n_ = unit(np.array([(b[1] - a[1]), -(b[0] - a[0])], float))
            k = w(1.65)
            P.shimenawa(g, (a[0] * k + n_[0] * .08, a[1] * k + n_[1] * .08, 1.68), (b[0] * k + n_[0] * .08, b[1] * k + n_[1] * .08, 1.68), .16, .075, 10, 3, 2, s=.34, rot=math.degrees(math.atan2(n_[0], -n_[1])), even=True)
            for h0, h1, n in ((.2, 3.4, 9), (3.4, 7.6, 6)):
                k0 = w((h0 + h1) / 2)
                for j in range(n):
                    h = q.uniform(h0, h1)
                    kk = w(h)
                    s = q.uniform(.26, .5) * (1.1 if h < 3 else .85)
                    dr = unit(A3(a[0], a[1], .15) + q.normal(size=3) * .5)
                    r_ = unit(np.cross([0, 0, 1.], dr))
                    g.cards('leaf:ivy', [A3(a[0] * kk, a[1] * kk, h) + dr * .08], [r_ * s], [np.cross(dr, r_) * s], [unit(dr + (0, 0, .4))], ao=q.uniform(.8, 1, 1), sway=(.05, .05), two=False)
            for j in range(2):
                fr = .28 + .44 * j
                x, y = (a[0] + (b[0] - a[0]) * fr) * w(1.2), (a[1] + (b[1] - a[1]) * fr) * w(1.2)
                with g.at(x + n_[0] * .1, y + n_[1] * .1, 1.42 - .04 * j, math.degrees(math.atan2(n_[0], -n_[1]))):
                    g.sheet('print:fuda%d' % ((i + j) % 3), .13, .36, True, .5, (1, 2))
        for h, s in ((9.36, 1.9), (9.36, 1.9)):
            for a, b, o in (((-1.2, -1.24), (1.2, -1.24), (0, -1)), ((1.24, -1.2), (1.24, 1.2), (1, 0)), ((-1.24, 1.2), (-1.24, -1.2), (-1, 0))):
                L.vines(g, a, b, h, q, (.8, s), o, .5, .55)
    P.cable(g, W(-1.9, 1.4) + (z + 3.2,), (-2.9, 59.0, z + 7.6), 1.0, .022, 10)
    P.cable(g, W(-1.9, 1.5) + (z + 3.2,), (-3.0, 59.6, z + 8.6), 1.6, .018, 10)
    P.cable(g, W(2.0, 1.5) + (z + 3.1,), (9.6, 60.9, z + 4.6), .5, .018, 8)
    # 供着饭团的小石鲸，一字排在小屋前
    for i, (x, y, s, r) in enumerate(((-.15, 53.3, .62, 12), (-1.2, 53.7, .5, -8), (-2.0, 54.5, .44, -30))):
        with g.at(x, y, z, r):
            g.box(ST, (0, 0, .05), (.62 * s / .5, .8 * s / .5, .22), bev=.02, skip='z')
            with g.at(0, 0, .13):
                P.whale(g, ST, s, P.GUARD, 0, ring=(7, 7), eye='print:plain_dark')
            g.scyl(0, 0, .5 * s / .5, -.2, .9 * s / .5, 6, 'rock')
            with g.at(.0, -.62 * s / .5 - .06, .0):
                g.lathe(WHITE, [(.05, 0), (.10, .05), (.085, .05)], 9)
                g.lathe('print:paper', [(.085, .045), (.08, .10), (.04, .15), (0, .16)], 8, ang=60)
    # 门前渗出的绿光裂纹
    for pts in ([(-.7, -2.5), (-1.0, -3.2), (-.5, -3.7), (-.8, -4.6)], [(-1.0, -3.2), (-1.7, -3.5), (-1.9, -4.1)], [(.4, -2.35), (.7, -3.1), (.45, -3.5), (1.0, -4.3)], [(.7, -3.1), (1.4, -3.3), (1.7, -3.9)]):
        a = catmull(np.array(pts), 1)
        r = np.linspace(.026, .005, len(a))
        g.tube('glow:crack', [(*W(*p), z + .008) for p in a], r, 4, bake=False, sq=.5)
    g.lamp((*W(-.2, -3.4), z + .3), GREEN, 4.5, 'neon')
    # 铁丝网围着半圈
    R = catmull(np.array([(-8.7, 52.2), (-9.0, 55.6), (-6.7, 59.9), (-1.0, 61.8), (5.6, 61.2), (8.7, 57.0), (8.1, 51.5), (3.6, 49.0)]), 3)
    chain_fence(g, [(x, y, gz(x, y)) for x, y in R], 1.75, .26, 201)
    for x, y, r, s in ((6.9, 53.4, .75, 202), (-7.7, 57.7, .6, 203), (7.6, 55.2, .5, 204), (.9, 60.9, .7, 205)):
        g.rock((x, y, z), (r, r * .8, r * .75), s, 1, .7, sink=.25)
        g.scyl(x, y, r * .8, z - .3, z + r, 6, 'rock')
    G.steppers(g, [(-6.6, 50.6), (-5.7, 51.4), (-4.7, 52.0), (-3.6, 52.6), (-2.4, 52.9), (-1.2, 52.6), (.0, 52.4), (1.0, 52.9), (1.9, 53.6)], z, 206, (.28, .4))
    g.ramps.append((np.array(W(H.HUT_DOOR, -3.0)), np.array(W(H.HUT_DOOR, -1.75)), .65, [(0, z), (.94, z + .48), (1.25, z + .48)]))
    s = W(H.HUT_DOOR, -2.64)
    g.spot('relay_steps', 'talk', '基站门口的石阶', (*s, z + .16), (-math.sin(ha), math.cos(ha)))
    g.at_ground('tower', 'look', '旧中继塔', -4.4, 56.2, (.2, 1))
    g.at_ground('rice', 'look', '石鲸与白米饭', -1.0, 52.2, (.0, 1))
    g.spawns.append(('relay', -5.4, 52.0, 60))
    g.areas.append(('后山 · 第零基站', (0, 55), (20, 16)))
    c = G.PATH['relay'].c
    s = W(.62, -2.75)
    g.walk.append(([tuple(c[0]), (-4.6, 52.2), (.6, 51.8), (2.4, 53.2), s], 2.0))
    g.who(-3.0, 55.8, (-.2, 1), 'stand', 'adult')
    g.sound('shrine', (0, 56, z + 2), 16)


# ---------- 植被 ----------
def forest(g, q):
    paths = {n: p.tree for n, p in G.PATH.items()}
    near = lambda n, X: paths[n].query(X)[0]
    # 已放构筑物的边界点，植被要避开
    sp = [resample(np.concatenate([s[0], s[0][:1]]), .4) for s in g.solids]
    st = cKDTree(np.concatenate(sp))
    pp = np.array([a['pos'][:2] for a in g.props if a['id'] not in ('hedge', 'grass')])
    pt = cKDTree(pp)
    free = lambda X, r: (st.query(X)[0] > r) & (pt.query(X)[0] > r)
    grove = lambda X: (near('bam1', X) < 7.4) & (X[:, 1] < -1.0) & (X[:, 1] > -36)
    casc = lambda X: (np.abs(X[:, 0] - 37.2) < 3.8) & (np.abs(X[:, 1] - 6.4) < 2.6)
    dk = np.array([-51, 2.6])

    def sight(X, h):
        """瞭望台东南扇面里，树梢不许高过平台。"""
        r = X - dk
        s = (r[:, 0] > -4) & (r[:, 1] < 6) & ((r ** 2).sum(1) < 46 ** 2) & (r[:, 0] - r[:, 1] > 1)
        return s & (G.height(X[:, 0], X[:, 1]) + h > ZL + .4)

    # 一、公共树：离路最近的一圈
    kinds = {'S': ['sakura_a', 'sakura_b', 'sakura_c', 'tree_green_a', 'sakura_a'], 'E': ['sakura_c', 'maple', 'tree_green_b', 'pine', 'sakura_b', 'ginkgo'], 'N': ['pine', 'tree_green_b', 'maple', 'tree_green_a', 'pine'], 'W': ['tree_green_a', 'maple', 'tree_green_b', 'pine', 'sakura_young'], 'M': ['pine', 'tree_green_a', 'maple', 'sakura_b', 'tree_green_b']}

    def zone(x, y):
        if y < -50:
            return 'S'
        if x > 27:
            return 'E'
        if y > 36:
            return 'N'
        if x < -26:
            return 'W'
        return 'M'
    fixed = [('sakura_a', -9.6, -65.6), ('sakura_c', 9.8, -66.2), ('sakura_b', -10.4, -59.0), ('sakura_a', 10.6, -58.6)]
    fixed += [(['sakura_a', 'tree_green_a', 'sakura_b', 'sakura_c'][i % 4], sg * x, -68.4 - .5 * (i % 2)) for i, x in enumerate((17.5, 25.5, 33, 41, 49.5, 58, 66)) for sg in (-1, 1)]
    fixed += [(['tree_green_b', 'sakura_c', 'ginkgo', 'tree_green_a'][i % 4], 69.0, y) for i, y in enumerate((-60, -51, -42, -33, -24, -14.5, 9.2, 18, 27, 36, 45, 54, 63))]
    for id, x, y in fixed:
        g.prop(id, (x, y, float(G.land(x, y)) - .05), (math.sin(x), math.cos(y)), float(q.uniform(.92, 1.08)))
    fx = np.array([(x, y) for _, x, y in fixed])
    ok = lambda X: (lambda D: (D > 1.7) & (D < 6.8) & free(X, 2.4) & ~grove(X) & ~casc(X) & ~sight(X, 7.0) & (near('bam2', X) > 3.2))(L.dwalk(X))
    T1 = L.poisson(q, 92, 5.0, ok, 12, pre=np.concatenate([fx, pp]))
    for x, y in T1:
        k = kinds[zone(x, y)]
        g.prop(k[int(q.integers(len(k)))], (x, y, float(G.land(x, y)) - .05), (math.cos(x * 3), math.sin(y * 5)), float(q.uniform(.86, 1.12)))
    allt = np.concatenate([fx, pp, T1])
    # 二、自带的背景林：远坡
    lib = {}
    for k, n in (('broad', 3), ('light', 2), ('ever', 3), ('pine', 3), ('sakura', 2), ('maple', 1)):
        lib[k] = [L.tree(k, 8.2 if k != 'pine' else 9.0, {'pine': 2.1, 'sakura': 2.7, 'maple': 2.3}.get(k, 2.75), 300 + 10 * j + len(k), .56 if k != 'pine' else .64) for j in range(n)]
    mix = {'S': (.25, .25, .15, .05, .28, .02), 'E': (.30, .30, .12, .08, .15, .05), 'N': (.22, .08, .42, .22, .0, .06), 'W': (.32, .22, .28, .12, .0, .06), 'M': (.25, .15, .34, .18, .04, .04)}
    names = ['broad', 'light', 'ever', 'pine', 'sakura', 'maple']
    ok2 = lambda X: (L.dwalk(X) > 4.6) & free(X, 2.6) & ~grove(X) & ~casc(X) & ~sight(X, 5.6)
    T2 = L.poisson(q, 176, 5.0, ok2, 14, pre=allt)
    HH = G.land(T2[:, 0], T2[:, 1])
    low = sight(T2, 8.6)
    with g.sec('背景林'):
        for i, (x, y) in enumerate(T2):
            k = names[int(q.choice(6, p=mix[zone(x, y)]))]
            v = lib[k]
            s_ = q.uniform(.62, .70) if low[i] else q.uniform(.86, 1.2)
            g.put(v[int(q.integers(len(v)))], x, y, HH[i] - .1, q.uniform(0, 360), s_)
            g.back.append((x, y, float(HH[i]) - .1, k, float(s_)))
    # 三、竹林
    ok3 = lambda X: (lambda D, a, b, c: (D > .42) & free(X, .55) & (((a < 7.2) & (X[:, 1] < -.4) & (X[:, 1] > -37)) | ((b < 5.4) & (b > 2.35) & (X[:, 0] < -25.5)) | ((c < 5.0) & (X[:, 0] < -41.5) & (X[:, 1] < 17))))(L.dwalk(X), near('bam1', X), near('bam2', X), near('bam3', X))
    B = L.poisson(q, 246, .72, ok3, 16, (-60, -20))
    B2 = L.poisson(q, 0, 1, ok3)
    dn = L.dwalk(B)
    HB = G.land(B[:, 0], B[:, 1])
    nl, fl = [L.stalk(i, 7.6 + .5 * (i % 3)) for i in range(6)], [L.stalk(20 + i, 7.8 + .6 * (i % 3), near=False) for i in range(6)]
    with g.sec('竹'):
        for i, (x, y) in enumerate(B):
            v = nl if dn[i] < 2.0 else fl
            g.put(v[int(q.integers(6))], x, y, HB[i], q.uniform(0, 360), q.uniform(.86, 1.14))
    ok3b = lambda X: ok3(X) & (L.dwalk(X) > 1.5)
    for x, y in L.poisson(q, 26, 3.4, ok3b, 12, (-60, -20), pre=B[:0]):
        g.prop('bamboo', (x, y, float(G.land(x, y)) - .05), (math.sin(x), math.cos(x)), float(q.uniform(.9, 1.2)))
    # 四、灌木、绣球
    with g.sec('灌木'):
        ok4 = lambda X: (lambda D: (D > .75) & (D < 7) & free(X, 1.0) & ~grove(X) & ~casc(X))(L.dwalk(X))
        S = L.poisson(q, 170, 1.9, ok4, 14)
        HS = G.land(S[:, 0], S[:, 1])
        for i, (x, y) in enumerate(S):
            r = q.uniform(.55, 1.0)
            k = ['ever', 'broad0', 'broad1', 'ever', 'hyd'][int(q.integers(5))]
            L.crown(g, (x, y, HS[i] + r * .22), (r, r, r * .62), int(7 + 4 * r), k, r * 1.25, 500 + i, .62, .22, flat=.7)
        for x, y in L.poisson(q, 46, 2.6, ok4, 10, pre=S):
            g.prop(['bush_round', 'bush_round', 'flowers_a', 'flowers_b'][int(q.integers(4))], (x, y, float(G.land(x, y)) - .03), (math.sin(x), math.cos(x)), float(q.uniform(.85, 1.25)))
    # 五、蕨、草、落叶
    with g.sec('草蕨'):
        G.fringe(g, 3)
        G.cliff_grass(g, 4)
        ok5 = lambda X: (lambda D: (D > .22) & (D < 3.4) & ~casc(X))(L.dwalk(X)) & (st.query(X)[0] > .3)
        F = L.poisson(q, 520, .62, ok5, 10)
        L.ferns(g, F, G.land(F[:, 0], F[:, 1]), q)
        ok6 = lambda X: (lambda D: (D > .16) & (D < 5.5) & ~casc(X))(L.dwalk(X)) & (st.query(X)[0] > .25)
        T = L.poisson(q, 1050, .42, ok6, 8)
        L.tufts(g, T, G.land(T[:, 0], T[:, 1]), q)
        # 坡上落叶
        Z = L.poisson(q, 330, .9, lambda X: (lambda D: (D > .7) & (D < 7))(L.dwalk(X)), 8)
        N = L.normal_at(Z[:, 0], Z[:, 1])
        L.litter(g, Z, G.land(Z[:, 0], Z[:, 1]), N, q, dz=.03)
        # 平台与小路上的落叶、花瓣：神木、枫树、樱树周围
        def drop(cx, cy, r, n, kind, s):
            pts, zs = [], []
            for _ in range(n * 3):
                a, k = q.random() * 6.28, r * math.sqrt(q.random())
                x, y = cx + k * math.cos(a), cy + k * math.sin(a)
                w = G.walk_z(x, y)
                if w == w and st.query([x, y])[0] > .15 and not any(G.inside(s_[0], np.array([[x, y]]))[0] for s_ in g.solids if abs(s_[0].mean(0) - (x, y)).max() < 8) and len(pts) < n:
                    pts.append((x, y))
                    zs.append(top(g, x, y) + .012)
            if pts:
                L.litter(g, np.array(pts), np.array(zs), np.broadcast_to([0, 0, 1.], (len(pts), 3)), q, kind, s, .004)
        drop(-14.6, 10.8, 7.5, 30, 'litter0', (.35, .7))
        drop(-13, 33, 4, 12, 'litter0', (.35, .7))
        drop(0, 55, 8, 26, 'litter0', (.35, .7))
        for a in g.props:
            if a['id'].startswith('sakura'):
                drop(a['pos'][0], a['pos'][1], 4.2, 7, 'petals', (.35, .75))
            elif a['id'] == 'maple':
                drop(a['pos'][0], a['pos'][1], 3.0, 4, 'litter0', (.3, .55))
        # 石阶踏面上的零星落叶
        for n, m in (('F1', 26), ('F3', 26), ('F2', 14), ('bam1', 40), ('bam3', 26), ('east', 34), ('south', 14), ('relay', 12)):
            p = G.PATH[n]
            pts, zs = [], []
            for _ in range(m):
                a, d, h, k, z0 = p.fl[int(q.integers(len(p.fl)))]
                i = int(q.integers(k))
                u = a + (i + .55) * d
                o = q.uniform(-1, 1) * (p.walk - .25)
                pts.append(p.at(u, o))
                zs.append(z0 + (i + 1) * h + .012)
            L.litter(g, np.array(pts), np.array(zs), np.broadcast_to([0, 0, 1.], (m, 3)), q, 'petals' if n in ('F1', 'east') else 'litter0', (.13, .18), .004)
    # 六、山石
    with g.sec('山石'):
        tk = cKDTree(np.concatenate([allt[:, :2], T2]))         # 石头躲开树干
        ok7 = lambda X: (lambda D: (D > .55) & (D < 5) & free(X, 1.1) & ~casc(X))(L.dwalk(X)) & (L.normal_at(X[:, 0], X[:, 1])[:, 2] < .93) & (tk.query(X)[0] > 1.25)
        K = L.poisson(q, 90, 2.7, ok7, 12)
        for i, (x, y) in enumerate(K):
            r = q.uniform(.32, .95)
            g.rock((x, y, float(G.land(x, y)) - .1), (r, r * q.uniform(.7, 1.05), r * q.uniform(.6, .95)), 800 + i, 1 if r > .5 else 0, .55, sink=.3)
        K2 = L.poisson(q, 16, 7, lambda X: (L.dwalk(X) > 3) & (L.normal_at(X[:, 0], X[:, 1])[:, 2] < .80) & free(X, 3) & (tk.query(X)[0] > 2.3), 16)
        for i, (x, y) in enumerate(K2):                      # 露头的大岩
            r = q.uniform(1.3, 2.4)
            g.rock((x, y, float(G.land(x, y)) - .4), (r, r * q.uniform(.7, 1.), r * q.uniform(.7, 1.1)), 950 + i, 1, .5, sink=.3, cuts=10)
    g.trees = (allt, T2, B)


def story(g):
    """剧情里要用到的几处。放在最后摆、自带随机数，不牵动别处。"""
    q = np.random.default_rng(606)
    # 两头石鲸之间的空底座，压着参道东沿的路缘石，参道正中 4 米不挡；坑底给点位
    x, y = 2.32, 5.9
    g.put(P.pit_base(301), x, y, ZC)
    g.spot('whale_base', 'item', '石鲸之间的底座', (x, y, ZC + P.PIT), (0, -1))          # 朝南，和两头大石鲸一致
    # 后院西边的矮石墙，面朝院子（东）
    wall, pits = P.coin_wall(302)
    x, y, a = -15.0, 29.6, rot(1, 0)
    g.put(wall, x, y, ZC, a)
    with g.at(x, y, ZC, a):
        g.coins = dict(yaw=g.yaw((0, -1)), points=[g.w(p) for p in pits])
        T = np.array([(-1.66, -.10), (-1.58, .28), (1.64, -.24), (1.70, .12), (-.35, .31), (.62, .30), (-1.12, -.30), (.98, -.29)])
        L.tufts(g, T, np.zeros(len(T)), q, s=(.14, .24))
    g.at_ground('coin_wall', 'look', '后院石墙', x + 1.5, y, (-1, 0))
    # 茶屋外的缘台底下；赛钱箱旁的猫
    g.spot('teahouse_bench', 'item', '缘台底下', (9.50, -44.6, ZA), (-1, 0))
    g.at_ground('cat_tofu', 'cat', '豆腐', -2.1, 10.0, (0, -1))


def compose():
    """全部摆好，返回 Site。"""
    g = Site(1)
    q = np.random.default_rng(2024)
    with g.sec('地面'):
        g.terrain = G.mesh(g)
    with g.sec('石垣'):
        G.plat_walls(g)
    for name, f in (('参道', south), ('平台A', terrace), ('鸟居坡', tunnel), ('境内', precinct), ('山路', bamboo_path), ('瞭望台', lookout), ('鲸池', pond), ('后山', relay)):
        with g.sec(name):
            f(g, q)
    with g.sec('植被合计'):
        forest(g, q)
    with g.sec('剧情'):
        story(g)
    return g
