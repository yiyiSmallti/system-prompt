"""河岸一侧：临河大台阶、亲水平台、船湾和木船、芦苇塘跳桥、南北挡墙、人行桥。"""
import math
import numpy as np

import bits
import plan as pl
from ground import H, along, coping, handrail, length, railing, stairs, wall
from kit import A, PI, TAU, Part, arc, norm, rad, rx, ry, rz

PZ, WZ = pl.PLAT, pl.WATER; S = pl.STEPS_E; B = pl.BASIN; M0, M1 = pl.MOUTH; YS = pl.STONES_Y


def quad_grid(P, mat, x0, x1, y0, y1, z, step=4.):
    X, Y = np.linspace(x0, x1, max(2, int((x1 - x0) / step) + 2)), np.linspace(y0, y1, max(2, int((y1 - y0) / step) + 2)); q = [[(a, c, z), (b, c, z), (b, d, z), (a, d, z)] for a, b in zip(X[:-1], X[1:]) for c, d in zip(Y[:-1], Y[1:])]; q = A(q, float)
    return P.quads(mat, q, ST=q[..., :2], r=1.)


# ---------------------------------------------------------------- 临河大台阶
def stair_art(n=40, m=42):
    """中间台阶踢面上的像素画：鲸鱼跃出潜川。返回 m 行（从下往上）n 列的色名。
    站在平台上往上看，竖向会被两个歇脚平台压扁，所以画得比正常高三成；下面几级离人近、显得大，水面压低一些。"""
    from PIL import Image, ImageDraw
    K = 8; C = ['paint.sky', 'paint.white', 'paint.navy', 'paint.blue', 'paint.teal', 'paint.lpink', 'paint.pink', 'paint.lemon', 'paint.ink']; q = lambda x, y: (x * K, (m - y) * K)

    def lay(draw):
        i = Image.new('L', (n * K, m * K)); draw(ImageDraw.Draw(i)); return (np.array(i)[K // 2::K, K // 2::K] > 0)[::-1]
    wave = lambda y0, a, w, p: lay(lambda d: d.polygon([q(-1, -1)] + [q(x, y0 + a * math.sin(x * w + p)) for x in np.arange(-1, n + 2, .5)] + [q(n + 1, -1)], fill=255))
    c, s = math.cos(rad(40)), math.sin(rad(40)); cx, cy = 22.0, 19.5; el = lambda a, b, ox=0, oy=0: [q(cx + (a * math.cos(t) + ox) * c - (b * math.sin(t) + oy) * s, cy + ((a * math.cos(t) + ox) * s + (b * math.sin(t) + oy) * c) * 1.25) for t in np.linspace(0, TAU, 60)]
    px = np.zeros((m, n), int); g = np.random.default_rng(12); px[lay(lambda d: d.ellipse([*q(2.6, 41.0), *q(12.4, 29.2)], fill=255))] = 7
    for _ in range(70):              # 花瓣
        y, x = int(g.integers(14, m)), int(g.integers(0, n))
        if px[y, x] == 0: px[y, x] = 5 + int(g.random() < .55)
    body = lay(lambda d: d.polygon(el(15.6, 8.2), fill=255)); belly = lay(lambda d: d.polygon(el(15.0, 6.6, 1.2, -5.2), fill=255)) & body; px[body] = 2; px[belly] = 1
    for k in (-3.6, -5.2): px[lay(lambda d: d.line([q(cx + u * c - k * s, cy + (u * s + k * c) * 1.25) for u in np.linspace(-7, 10.5, 9)], fill=255, width=5)) & belly] = 0
    px[lay(lambda d: d.polygon([q(3.0, 10), q(4.4, 17.6), q(.2, 24.0), q(3.4, 25.0), q(5.8, 21.6), q(9.2, 25.4), q(12.0, 23.6), q(7.0, 17.0), q(7.8, 10)], fill=255))] = 2      # 尾鳍
    ex, ey = 30, 29; px[ey:ey + 2, ex] = 1; px[ey, ex + 1] = 8
    bx = 26; top = np.where(body[:, bx])[0].max()
    for y, x in ((1, 0), (2, 0), (3, 0), (4, -1), (4, 1), (5, -2), (5, 2), (5, -1), (5, 1), (4, -3), (4, 3), (3, -3), (3, 3)):       # 喷水
        if top + y < m: px[top + y, bx + x] = 1
    px[lay(lambda d: d.polygon([q(20.5, 17.5), q(12.6, 11.0), q(16.0, 9.6), q(26.0, 13.4)], fill=255))] = 3                                   # 胸鳍
    w1, w2, w3 = wave(11.2, 1.3, .44, .4), wave(7.0, 1.0, .50, 2.2), wave(3.2, .8, .46, 4.0); px[w1] = 4
    edge = w1 & ~np.vstack([w1[1:], np.zeros((1, n), bool)]); px[edge] = 1; px[w2] = 3; px[w3] = 2
    return [[C[v] for v in row] for row in px]


def grand_steps(W):
    P = Part(); r = S['rise']; sx = lambda j: float(pl.step_x(j)); half, out = S['half'], S['outer']
    stairs(P, W, (S['x1'], 0, PZ), (-1, 0), 2 * half + .044, [15, 15, 12], r, S['tread'], S['land'], 5, sx(42) - 47.7, art=stair_art())
    P.quads('stone.slab', [[(sx(1), a, PZ), (65.1, a, PZ), (65.1, b, PZ), (sx(1), b, PZ)] for a, b in zip(np.linspace(-out, out, 9)[:-1], np.linspace(-out, out, 9)[1:])]); W.cquad((sx(1) - .3, -out, PZ), (65.1, -out, PZ), (65.1, out, PZ), (sx(1) - .3, out, PZ))
    for s in (1, -1):
        for k in range(1, 15):
            xf = sx(3 * k - 2); xb = sx(3 * k + 1) if k < 14 else 47.7; zt = PZ + k * 3 * r; yc = s * (half + out) / 2; e = .05 if k < 14 else 0
            P.box(((xf + xb - e) / 2, yc, zt - 3 * r), (xf - xb + e, out - half, 3 * r), 'stone.cope', .022, skip='bl' + ('k' if s > 0 else 'f'), top='stone.slab', R=None); W.cbox(((xf + xb) / 2, yc, zt - 3 * r - .3), (xf - xb + .1, out - half, 3 * r + .3))
            if k in (2, 3, 7, 8, 12, 13):
                for y0 in (4.05, 6.55) if k % 2 else (4.55, 7.05):
                    for i in range(3): P.box((xf - .13 - i * .155, s * (y0 + .9), zt), (.142, 1.8, .045), 'wood.honey', .012, skip='b')
            if k in (1, 4, 6, 9, 11, 14):
                for y in (half + .35, out - .35): P.box((xf + .004, s * y, zt - .26), (.02, .26, .055), 'lamp.lwarm', .004, skip='l')
            if k in (5, 10):
                x0, x1 = xb + .32, xb + 1.22; bits.bed(P, [(x0, min(s * 4.0, s * 8.5)), (x1, min(s * 4.0, s * 8.5)), (x1, max(s * 4.0, s * 8.5)), (x0, max(s * 4.0, s * 8.5))], zt, .42, .12, fl=('bloom', 'daisy', 'tuft1', 'rape1', 'bloom'), n=17, seed=k + s, k=(.75, 1.05)); W.cbox(((x0 + x1) / 2, s * 6.25, zt), (1.14, 4.74, .5))
        # 两侧斜墙
        L = [(65.1, PZ), (sx(1), PZ + r), (sx(15), PZ + 15 * r), (sx(16) + .32, PZ + 15 * r), (sx(30), PZ + 30 * r), (sx(31) + .32, PZ + 30 * r), (sx(42), PZ + 42 * r), (47.7, PZ + 42 * r)]; p = [(x, s * 9.41) for x, _ in L]; zt = A([z for _, z in L]) + .72; o = 1 if s < 0 else -1
        wall(P, p[::o], zt[::o], (A([z for _, z in L]) - .9)[::o], .40, 'stone.ashlar', cope=.05, ch=.10, dz=.9, zref=-4); W.cwall(p[::o], (zt + .5)[::o], (zt - 1.9)[::o], .42)
        for x, z in ((65.1, PZ), (47.7, 4.0)): P.box((x, s * 9.41, z - .1), (.62, .62, 1.12), 'stone.plain', .025, skip='b'); P.box((x, s * 9.41, z + 1.02), (.74, .74, .10), 'stone.cope', .02); bits.globe(P, (x, s * 9.41, z + 1.12), .16); W.cbox((x, s * 9.41, z - .2), (.66, .66, 1.5))
        q = [(sx(j), s * (half - .16), PZ + j * r) for j in (1, 15, 16, 30, 31, 42)]; handrail(P, q, .88, post=1.5, sink=.22); W.cwall([(a, b) for a, b, _ in q], [z + .95 for *_, z in q], [z - .1 for *_, z in q], .06)
    W.add(P, tag='临河台阶')


# ---------------------------------------------------------------- 岸线
FISH = [(12.5, 0), (46.5, 1), (-14.5, 2)]


def rope_fence(P, y0, y1, x=85.12, z=PZ + .1):
    n = max(1, int(round((y1 - y0) / 2.4))); Y = np.linspace(y0, y1, n + 1)
    for y in Y: P.cyl((x, y, z - .05), .055, .86, 'paint.white', 8, bev=0, cap=''); P.lathe([(.07, z + .72), (.07, z + .80), (.045, z + .86), (.001, z + .875)], 'paint.navy', 8, (x, y, 0), ang=30); P.lathe([(.075, z - .0), (.075, z + .05), (.055, z + .06)], 'paint.navy', 8, (x, y, 0), ang=30)
    for a, b in zip(Y[:-1], Y[1:]):
        t = np.linspace(0, 1, 6)
        for h, sag in ((.70, .16), (.40, .13)): P.tube(np.stack([np.full(6, x), a + (b - a) * t, z + h - 4 * sag * t * (1 - t)], 1), .019, 'paint.rope', 4, caps=False)


def mooring(P, x, y, z=PZ + .1, k=1.):
    q = Part(); q.lathe([(.20, 0), (.20, .05), (.12, .10), (.105, .34), (.175, .41), (.185, .47), (.15, .52), (.001, .54)], 'paint.char', 14, ang=35); q.lathe([(.116, .165), (.122, .17), (.119, .26), (.110, .265)], 'paint.yellow', 14)
    for i in range(3): t = np.arange(12) / 12 * TAU; q.tube(np.stack([(.135 + .008 * i) * np.cos(t), (.135 + .008 * i) * np.sin(t), np.full(12, .125 + .0 + i * .032)], 1), .017, 'paint.rope', 4, closed=True)
    P.add(q.at(x, y, z, None, k))


def shore(W):
    P = Part(); X = pl.X_EDGE
    cuts = [(-61.5, -5.0), (5.0, 21.9), (31.5, 61.5)]
    for y0, y1 in cuts:
        Y = np.arange(y0, y1 + .01, (y1 - y0) / max(1, round((y1 - y0) / 6))); p = [(85.24, y, PZ - .02) for y in Y]; P.sweep(p, [(-.28, 0), (.28, 0), (.28, .10), (.26, .12), (-.26, .12), (-.28, .10)], 'stone.cope', mats=['stone.cope', 'stone.cope', 'stone.edge', 'stone.cope', 'stone.edge', 'stone.cope'])
    # 直墙和护坡：一直接到 x=88
    for y0, y1, zt in ((-73, -61.5, .12), (-61.5, -5.0, PZ), (-5.0, 5.0, -3.2), (5.0, M0, PZ), (M1, 61.5, PZ), (61.5, 73, .12)):
        Y = np.linspace(y0, y1, max(2, int((y1 - y0) / 3) + 1)); Z = np.linspace(zt, -3.42, 4 if zt > 0 else 2 if zt > -3 else 1 + 1); x = 85.42; T = np.meshgrid(Y, Z, indexing='ij')
        P.grid(np.stack([np.full(T[0].shape, x), T[0], T[1]], -1), 'stone.ashlar', ST=np.stack([T[0], T[1] + 4], -1))
    Y = np.linspace(-73, 73, 50); G = np.stack([np.stack([np.full(50, a), Y, np.full(50, b)], 1) for a, b in ((85.40, -3.40), (86.7, -4.0), (88.0, -4.7))], 1); P.grid(G, 'stone.revet', flip=True, ST=np.stack(np.broadcast_arrays(Y[:, None], A([0, 1., 1.95])[None]), -1))
    for s in (1, -1): q = [(85.40, s * 73, -3.40), (88, s * 73, -4.7), (85.40, s * 73, -4.7)]; P.emit('stone.plain', [q if s < 0 else q[::-1]], [(0, s, 0)])
    # 水边三级小台阶
    for i, x in enumerate((84.05, 84.5, 84.95)): z = PZ - .16 * (i + 1); P.box((x + .225 if i < 2 else x + .24, 0, z - .30), (.47 if i < 2 else .50, 10.0, .30), 'stone.plain', .018, skip='blfk', top='stone.slab')
    P.quads('stone.riser', [[(84.05, 5, PZ), (84.05, -5, PZ), (84.05, -5, PZ - .17), (84.05, 5, PZ - .17)]]); [P.quads('stone.riser', [[(x, 5, z), (x, -5, z), (x, -5, z - .17), (x, 5, z - .17)]]) for x, z in ((84.5, PZ - .16), (84.95, PZ - .32))]
    for s in (1, -1): q = [(84.03, s * 5, PZ), (85.45, s * 5, PZ), (85.45, s * 5, -3.4), (84.03, s * 5, -3.4)]; P.quads('stone.plain', [q if s < 0 else q[::-1]]); P.box((84.76, s * 5.16, PZ - .02), (1.5, .34, .14), 'stone.cope', .018, skip='b')
    W.cquad((84.05, -5, PZ), (85.6, -5, -2.95), (85.6, 5, -2.95), (84.05, 5, PZ))
    # 护绳：钓鱼位、水阶、小桥留空
    for y0, y1 in ((-60.9, -16.4), (-12.6, -5.5), (5.5, 10.6), (14.4, 21.6), (31.8, 44.6), (48.4, 60.9)): rope_fence(P, y0, y1)
    for y in (-4.6, 4.6, 9.9, -20, 36.6, 45.2): mooring(P, 84.72 if abs(y) > 5 else 83.7, y, PZ + (.0 if abs(y) < 5 else .0)); W.ccyl((84.72 if abs(y) > 5 else 83.7, y, PZ), .2, .55, 6)
    # 南北端平台临河的栏杆
    for s in (1, -1):
        q = [(85.05, s * 61.75, .12), (85.05, s * 72.9, .12)]; railing(P, q[::s], post=2.2); W.cwall([(85.15, s * 61.5), (85.15, s * 73)][::s], 1.4, -.1, .1)
        P.sweep(A([(85.24, s * 61.6, .10), (85.24, s * 73, .10)])[::s], [(-.24, 0), (.26, 0), (.26, .06), (.24, .08), (-.22, .08), (-.24, .06)], 'stone.cope')
    # 看不见的水边护栏
    for y0, y1 in ((-61.5, 21.9), (31.5, 61.5)): W.cwall([(85.28, y0), (85.28, y1)], 1.0, -3.6, .1)
    W.add(P, tag='岸线')
    # 水尺
    q = Part().box((0, 0, 0), (.24, .06, 2.3), 'paint.white', .008)
    for i in range(10): q.box((.03 if i % 2 else -.03, -.031, .12 + i * .21), (.14, .012, .09), 'paint.coral' if i > 6 else 'paint.navy', 0, skip='k')
    W.add(q, 85.50, -8.0, -4.3, 90, tag='岸线')


# ---------------------------------------------------------------- 船湾
def basin(W):
    P = Part(); x0, x1, y0, y1 = B['x0'], B['x1'], B['y0'], B['y1']; J = pl_jetty = 26.6
    quad_grid(P, 'water', x0, x1, y0, y1, WZ); quad_grid(P, 'water', x1, 85.0, M0, M1, WZ); quad_grid(P, 'sand', x0, 85.42, y0, y1, -4.45, 6.)
    p = [(85.42, M1), (x1, M1), (x1, y1), (x0, y1), (x0, y0), (x1, y0), (x1, M0), (85.42, M0)]; wall(P, p, PZ, -4.5, 0., 'stone.ashlar', cope=None, faces='l', ends='', dz=.8, ds=2.4, zref=-6)
    f = [(-.07, -.03), (.40, -.03), (.40, .08), (.38, .10), (-.05, .10), (-.07, .08)]; mt = ['stone.cope', 'stone.cope', 'stone.edge', 'stone.cope', 'stone.edge', 'stone.cope']
    for q in ([(x1, 31.6), (x1, y1), (x0, y1), (x0, J + 1.0)], [(x0, J - 1.0), (x0, y0), (x1, y0), (x1, 21.8)]): P.sweep(np.c_[A(q), np.full(len(q), PZ)], f, 'stone.cope', mats=mt)
    for q in ([(x1 + .1, 31.5), (x1 + .1, y1 + .1), (x0 - .1, y1 + .1), (x0 - .1, J + .85)], [(x0 - .1, J - .85), (x0 - .1, y0 - .1), (x1 + .1, y0 - .1), (x1 + .1, 21.9)]): W.cwall(q, -.9, -3.4, .1)
    # 栈桥
    n = 38; L = 7.4
    for i in range(n): P.box((x0 - .22 + (i + .5) * L / n, J, PZ - .01), (L / n - .012, 1.72, .055), 'wood.deck', .010, skip='b')
    for s in (-1, 1):
        P.box((x0 + L / 2 - .2, J + s * .66, PZ - .17), (L - .1, .10, .16), 'wood.dark', .01, skip='t')
        for i, x in enumerate((73.6, 75.9, 78.6)):
            top = PZ + (.62 if i != 1 else .10); P.cyl((x, J + s * .93, -4.4), .10, top + 4.4, 'wood.dark', 10, bev=0, cap=''); P.lathe([(.12, top - .05), (.12, top + .03), (.001, top + .07)], 'paint.white', 10, (x, J + s * .93, 0), ang=30)
            if (s, i) in ((-1, 0), (1, 2)): bits.globe(P, (x, J + s * .93, top + .05), .11)          # 另外两根柱头站着鸥
            if i != 1:
                for k in range(3): t = np.arange(10) / 10 * TAU; P.tube(np.stack([x + .115 * np.cos(t), J + s * .93 + .115 * np.sin(t), np.full(10, top - .30 + k * .036)], 1), .019, 'paint.rope', 4, closed=True)
    e = x0 + L - .22; W.cbox((x0 + L / 2 - .2, J, PZ - .3), (L + .2, 1.76, .34)); W.cwall([(x0, J - .85), (e, J - .85), (e, J + .85), (x0, J + .85)], -.9, -3.4, .08)
    for s in (-1, 1): P.tube([(e - .06, J + s * .22, PZ + .35), (e + .05, J + s * .22, PZ + .42), (e + .06, J + s * .22, PZ + .1), (e + .06, J + s * .22, -3.5)], .022, 'paint.lgray', 6)
    for z in (-2.62, -2.9, -3.2): P.tube([(e + .06, J - .22, z), (e + .06, J + .22, z)], .016, 'paint.lgray', 5, caps=False)
    q = Part()
    for s in (-1, 1): q.box((s * .62, 0, 0), (.09, .09, 1.72), 'wood.dark', .012); q.lathe([(.07, 1.72), (.001, 1.80)], 'paint.blue', 4, (s * .62, 0, 0))
    q.add(bits.panel(1.1, .3025, 'print.pier', 'wood.honey', .04, .06, two=True).tf(None, (0, 0, 1.40))); W.add(q, 70.9, J + 1.75, PZ, 270, tag='船湾'); W.cbox((70.9, J + 1.75, PZ), (1.4, .16, 1.8), 270)
    st = Part(); st.box((0, 0, 0), (.09, .09, 1.35), 'paint.white', .012); st.box((0, 0, 0), (.26, .26, .05), 'paint.navy', .01); st.add(bits.ringbuoy(.30, .055).tf(None, (0, -.05, 1.02))); W.add(st, 70.9, J + 3.05, PZ, 270, tag='船湾'); W.ccyl((70.9, J + 3.05, PZ), .3, 1.4, 6)          # 救生圈在桥板北侧，南侧留给旧船
    W.add(P, tag='船湾')
    arch_bridge(W)
    for i, (bx, by, yaw, key, cols) in enumerate(((75.7, J - 1.85, 88, 'boat1', ('paint.blue', 'paint.white', 'paint.navy')), (76.2, J + 1.88, 93, 'boat2', ('paint.lwhite', 'paint.pink', 'paint.coral')))):
        W.move(f'A_boat_{i + 1}', boat(key, cols), bx, by, WZ, yaw); q = Part(); s = 1 if i == 0 else -1
        for tx_, sag in ((73.6, .28), (78.6, .30)):
            a = A([tx_, J - s * .93, PZ + .40]); b = A([bx + (-1.45 if tx_ < 75 else 1.42), by + s * .34, WZ + .42]); t = np.linspace(0, 1, 7)[:, None]; c = a + (b - a) * t; c[:, 2] -= 4 * sag * (t * (1 - t))[:, 0]; q.tube(c, .015, 'paint.rope', 4, caps=False)
        W.add(q, tag='船湾')


def boat(key, cols):
    """3.7 米长的小木船，船头朝 -Y，原点在水面。"""
    P = Part(); hull, band, trim = cols; n = 13; u = np.linspace(0, 1, n); L = 3.7
    b = .70 * np.interp(u, [0, .10, .35, .6, .82, .94, 1], [.62, .74, .97, 1., .74, .38, .03]); kz = np.interp(u, [0, .15, .6, .85, 1], [-.10, -.16, -.16, -.06, .20]); sh = np.interp(u, [0, .2, .55, .8, 1], [.42, .37, .34, .43, .60]); y = L / 2 - u * L
    v = np.linspace(-1, 1, 11); prof = lambda t: np.sin(t * PI / 2)
    X = b[:, None] * prof(v)[None]; Z = kz[:, None] + (sh - kz)[:, None] * np.abs(v)[None] ** 2.2; G = np.stack([X, np.repeat(y[:, None], 11, 1), Z], -1)
    P.grid(G[:, 1:10], hull, ang=60, flip=True); P.grid(G[:, :2], band, ang=60, flip=True); P.grid(G[:, 9:], band, ang=60, flip=True)
    inn = G * A([.93, .985, 1]) + A([0, 0, .05]); inn[..., 2] = np.maximum(inn[..., 2], .045); P.grid(inn, 'paint.tan', ang=60)
    P.poly(G[0], hull, flip=True); P.poly((inn[0] - A([0, .02, 0])) * A([1.05, 1, 1]) - A([0, 0, .01]), 'paint.tan'); P.tube([(0, -L / 2 + .012, kz[-1] - .03), (0, -L / 2 - .006, .42), (0, -L / 2 - .02, sh[-1] + .07)], .034, trim, 6)       # 船头柱
    for s in (0, 10): q = G[:, s] + A([0, 0, .012]); P.tube(q, .034, trim, 6); e = np.stack([q + A([0, 0, .012]), inn[:, s]], 1); P.grid(e, trim, ang=60, flip=s != 0)
    P.box((0, L / 2 - .025, sh[0] + .012), (2 * b[0] + .03, .11, .05), trim, .015, mid=True)
    for yy, w in ((1.15, .98), (.18, 1.26), (-.78, 1.04)): P.box((0, yy, .20), (w, .27, .04), 'wood.honey', .01)
    for i in range(5): P.box((-.36 + i * .18, .15, .046), (.165, 2.3, .02), 'wood.deck', .004, skip='b')
    for s in (-1, 1): a, c = A([s * .28, 1.35, .30]), A([s * .40, -1.05, .30]); P.tube([a, c], .02, 'wood.honey', 6); P.box((c + A([s * .02, -.20, 0])), (.13, .46, .022), 'wood.honey', .008, mid=True); P.box((s * .69, .55, .37), (.05, .10, .08), 'paint.dbrass', .008)
    P.box((-.02, 1.16, .24), (.42, .24, .07), 'paint.rose' if key == 'boat2' else 'paint.sky', .03); P.cyl((0, -1.34, .30), .05, .10, 'paint.navy', 8); P.cyl((0, -1.34, .40), .055, .13, 'lamp.lwarm', 8, bev=0); P.lathe([(.075, .53), (.02, .60), (.001, .60)], 'paint.navy', 8, (0, -1.34, 0), ang=20)
    for s in (-1, 1): P.add(bits.panel(.70, .175, 'print.' + key, 'wood.edge', .018, .03).tf(rz(s * PI / 2) @ rx(-.20) @ rz(0), (s * .735, -.32, .205)))
    return P


def arch_bridge(W):
    """船湾出口上的小拱桥。"""
    P = Part(); xc, hw = 84.42, 1.12; Y0, Y1 = 21.7, 31.7; zf = lambda y: PZ + .02 + .98 * np.sin(np.clip((y - Y0) / (Y1 - Y0), 0, 1) * PI) ** 1.15; n = 44; Y = np.linspace(Y0, Y1, n + 1); Z = zf(Y)
    for i in range(n):
        a, b = A([Y[i], Z[i]]), A([Y[i + 1], Z[i + 1]]); d = b - a; an = math.atan2(d[1], d[0]); c = (a + b) / 2; P.box((xc, c[0], c[1] - .0), (2 * hw, np.hypot(*d) - .012, .05), 'wood.deck', .010, R=rx(an), mid=True)
    for s in (-1, 1):
        q = np.stack([np.full(23, xc + s * (hw - .05)), Y[::2], Z[::2] - .02], 1); P.sweep(q, [(-.06, -.24), (.06, -.24), (.06, -.01), (-.06, -.01)], 'paint.white'); r = np.stack([np.full(12, xc + s * (hw - .02)), Y[::4], Z[::4] + .02], 1); railing(P, r, 1.0, 1.9, 'wave', ends=(1, 1))
        for y in (Y0, Y1): bits.globe(P, (xc + s * (hw - .02), y, zf(y) + 1.03), .10)
        W.cwall(r[:, :2][::(1 if s < 0 else -1)], (r[:, 2] + 1.2)[::(1 if s < 0 else -1)], (r[:, 2] - .4)[::(1 if s < 0 else -1)], .1)
        P.box((xc, (M0 - .50) if s < 0 else (M1 + .50), -3.6), (2.30, 1.1, 1.24), 'stone.ashlar', .02, skip='bt')
    q = np.stack([Y[::4], Z[::4] + .03], 1)
    for a, b in zip(q[:-1], q[1:]): W.cquad((xc - hw, a[0], a[1]), (xc + hw, a[0], a[1]), (xc + hw, b[0], b[1]), (xc - hw, b[0], b[1]))
    W.add(P, tag='小拱桥')


# ---------------------------------------------------------------- 钓鱼位
def fishing(W):
    for y, k in FISH:
        P = Part(); g = np.random.default_rng(40 + k); x = 84.35
        if k == 0: P.box((0, 0, 0), (.52, .36, .30), 'paint.sky', .03); P.box((0, 0, .30), (.54, .38, .07), 'paint.white', .02); P.box((0, 0, .37), (.44, .30, .05), 'paint.coral', .02)
        elif k == 1:
            for s in (-1, 1): P.tube([(-.2 * s, -.16, 0), (.2 * s, -.16, .38)], .016, 'paint.steel', 5); P.tube([(-.2 * s, .16, 0), (.2 * s, .16, .38)], .016, 'paint.steel', 5)
            P.box((0, 0, .38), (.46, .38, .035), 'paint.teal', .015)
        else:
            for i in range(4): P.box((0, 0, .02 + i * .10), (.46, .36, .085), 'wood.honey', .008)
            P.box((0, 0, .41), (.42, .32, .04), 'paint.lemon', .018)
        # 鱼竿：竿架、竿、线、浮漂
        P.tube([(.36, -.42, 0), (.36, -.42, .46)], .014, 'paint.steel', 5); P.tube([(.31, -.42, .54), (.33, -.42, .47), (.36, -.42, .455), (.39, -.42, .47), (.41, -.42, .54)], .010, 'paint.steel', 5)
        t = np.linspace(0, 1, 8); rod = np.stack([np.full(8, .36), .22 - 3.5 * t, .222 + 1.42 * t - .22 * t ** 3], 1); P.tube(rod, .017 - .0135 * t, 'paint.char', 5); P.tube(rod[:2], .021, 'paint.coral', 6); P.cyl((.36, -.06, .285), .045, .05, 'paint.brass', 8, R=ry(PI / 2))
        e = rod[-1]; P.tube([e, (e[0], e[1] - .10, -.70)], .004, 'paint.white', 3, caps=False); P.ball((e[0], e[1] - .10, -.68), .045, 'paint.coral', 8, 5); P.cyl((e[0], e[1] - .10, -.62), .010, .12, 'paint.white', 5, bev=0)
        # 水桶、饵盒
        P.lathe([(.12, 0), (.155, .28), (.165, .29), (.165, .31), (.145, .31), (.135, .20)], 'paint.teal' if k else 'paint.lemon', 12, (-.52, -.08, 0), ang=30, bot=True); P.fan(arc(.137, 0, TAU, 12, (-.52, -.08), .205)[:-1], 'paint.aqua'); P.tube([(-.52 + .155 * math.cos(a), -.08, .29 + .13 * math.sin(a)) for a in np.linspace(0, PI, 7)], .007, 'paint.lgray', 4)
        P.box((-.44, .40, 0), (.40, .24, .17), 'paint.coral' if k else 'paint.navy', .02); P.box((-.44, .40, .17), (.41, .25, .05), 'paint.white', .015); P.tube([(-.54, .40, .22), (-.53, .40, .28), (-.35, .40, .28), (-.34, .40, .22)], .010, 'paint.navy', 4)
        if k == 1:           # 一把大伞
            P.cyl((-.1, .52, 0), .03, 2.35, 'paint.white', 8, bev=0); n = 8
            for i in range(n):
                a0, a1 = i * TAU / n, (i + 1) * TAU / n; c = A([-.1, .52, 2.36]); m = 'paint.sky' if i % 2 else 'paint.white'; r = [A([-.1 + 1.12 * math.cos(a), .52 + 1.12 * math.sin(a), 1.98]) for a in (a0, a1)]; h = [A([-.1 + .6 * math.cos(a), .52 + .6 * math.sin(a), 2.24]) for a in (a0, a1)]
                P.quads(m, [[r[0], r[1], h[1], h[0]]]); nn = norm(np.cross(h[1] - h[0], c - h[0])); P.emit(m, [[h[0], h[1], c]], [nn]); P.emit(m, [[h[1], h[0], c]], [-nn]); P.quads(m, [[h[0], h[1], r[1], r[0]]]); P.quads(m + '!', [[r[0] - A([0, 0, .12]), r[1] - A([0, 0, .12]), r[1], r[0]], [r[1] - A([0, 0, .12]), r[0] - A([0, 0, .12]), r[0], r[1]]], g=.25)
            P.ball((-.1, .52, 2.38), .04, 'paint.navy', 6, 4)
        W.add(P, x, y, PZ + .0, 90, tag='钓鱼位'); W.cbox((x - .45, y - .52, PZ), (.7, .4, .4)); W.cbox((x + .1, y, PZ), (.5, .55, (.42, .415, .45)[k]))


# ---------------------------------------------------------------- 芦苇塘
STONES = [(72.35, .06), (73.17, -.12), (73.98, .10), (74.80, -.08), (75.62, .05)]


def lagoon(W):
    P = Part(); quad_grid(P, 'water', 70.2, 84.0, -52.6, -20.6, WZ, 5.); g = np.random.default_rng(9)
    for i, (x, dy) in enumerate(STONES):
        r = .40 + .03 * (i % 2); a = np.sort(np.arange(9) / 9 * TAU + g.uniform(-.12, .12, 9)); q = np.stack([r * np.cos(a), r * np.sin(a)], 1) * g.uniform(.93, 1.05, 9)[:, None]
        P.prism(q, 1.22, 'stone.slab', .035, side='stone.plain', t=(x, YS + dy, -3.85), bot=False, ang=50); P.prism(q * 1.02, .10, 'paint.moss', 0, t=(x, YS + dy, -3.04), bot=False, ang=50)
    # 芦苇：岸边浅水里一丛一丛
    c = np.stack([g.uniform(70, 84.4, 2600), g.uniform(-53, -20.5, 2600)], 1); x, y = c.T; fl, fi = pl.lagoon(x, y), pl.islet(x, y); clump = np.sin(x * 1.1 + 2 * np.sin(y * .5)) + np.sin(y * .83 + x * .3) + .25
    ok = (((fl < .1) & (fl > -1.35)) | ((fi > -.35) & (fi < 1.15))) & ((np.abs(y - YS) > 1.35) | (x > 77.2)) & (clump > g.uniform(-.6, 1.0, len(x))) & (x < 82.4); ok &= ~((np.abs(y - YS - .2) < .9) & (x > 77) & (x < 80.6)); c = c[ok]; keep = []
    for p in c:
        if all((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 > .30 for q in keep[-160:]): keep.append(p)
    c = A(keep)[:215]; z = pl.height(c[:, 0], c[:, 1])
    for i, (p, zz) in enumerate(zip(c, z)):
        k = ('reed1', 'reed2', 'cattail', 'reed2', 'reed1')[i % 5]; s = g.uniform(.74, 1.12); w, h = dict(reed1=(.70, 2.28), reed2=(.70, 2.28), cattail=(.56, 2.05))[k]; P.card('leaf.' + k, (p[0], p[1], max(zz, -3.45) - .04), w * s, h * s, yaw=g.uniform(0, PI), cross=2, sway=.8, rows=3, bend=g.uniform(-.03, .03), r=(.70, 1.))
    for i in range(26):          # 小滩上的草和野花
        a, r = i * 2.4, .28 + .66 * (i * .618 % 1); x, y = ISX + 2.7 * r * math.cos(a), ISY + 1.95 * r * math.sin(a)
        if math.hypot(x - ITEM[0], y - ITEM[1]) < .62 or (abs(y - YS) < .55 and x < ISX): continue
        k, w, h = (('tuft1', .66, .38), ('daisy', .62, .40), ('tuft2', .66, .38), ('tall', .52, .90))[i % 4]; P.card('leaf.' + k, (x, y, H(x, y) - .03), w, h, yaw=i * .9, cross=2, sway=.35, rows=1, r=(.74, 1.))
    # 浮萍荷叶几片，漂流瓶藏在芦苇后
    for i in range(16): a = g.uniform(0, TAU); px, py = 77 + g.uniform(-4.4, 4.6), -44 + g.uniform(-5, 4); (pl.lagoon(A([px]), A([py]))[0] < -1.3) and P.rect('leaf.lotus', [(px + .42 * math.cos(a + b), py + .42 * math.sin(a + b), WZ + .02 + .004 * i) for b in (-2.356, -.785, .785, 2.356)], N=(0, 0, 1), r=1.)
    q = Part(); q.lathe([(.001, 0), (.05, .0), (.055, .02), (.055, .17), (.022, .22), (.022, .28), (.028, .285), (.028, .30)], 'glass', 12, ang=40); q.cyl((0, 0, .27), .02, .06, 'wood.end', 8); q.cyl((0, 0, .03), .026, .15, 'paint.cream', 8); q.lathe([(.028, .09), (.028, .105)], 'paint.coral', 8); ix, iy = ITEM; P.add(q.tf(rz(.6) @ rx(1.15), (ix, iy + .05, H(ix, iy) + .06)))
    for s in range(9): a = s * 2.4; P.rock((ISX + 2.35 * math.cos(a) * (1 + .1 * math.sin(s)), ISY + 1.75 * math.sin(a), -2.98), .20 + .10 * (s % 3), 'stone.plain', s, sub=1) if abs(1.75 * math.sin(a) + ISY - YS) > .95 or math.cos(a) > 0 else None
    W.add(P, tag='芦苇塘')
    x0, x1 = 71.2, 76.1; W.cquad((x0, YS - .8, -2.52), (x1, YS - .8, -2.60), (x1, YS + .8, -2.60), (x0, YS + .8, -2.52)); W.cquad((x0 - .6, YS - .8, PZ), (x0, YS - .8, -2.52), (x0, YS + .8, -2.52), (x0 - .6, YS + .8, PZ)); [W.cwall([(x0 - .2, YS + s * .8), (x1 - .1, YS + s * .8)][::s], -1.2, -3.4, .08) for s in (1, -1)]


ISX, ISY = pl.ISLET; ITEM = (80.35, -36.2)


# ---------------------------------------------------------------- 南北端挡墙和下平台的台阶
def terraces(W):
    P = Part()
    for s in (1, -1):
        for xa, xb in ((51.5, 67.15), (70.45, 85.42)):
            X = np.linspace(xa, xb, 9); top = pl.height(X, np.full(9, s * 61.75)); lo = np.minimum(pl.height(X, np.full(9, s * 61.25)), top) - .5; p = [(x, s * 61.5) for x in X]; o = 1 if s > 0 else -1
            wall(P, p[::o], (top + .02)[::o], lo[::o], .36, 'stone.ashlar', cope=.05, ch=.10, dz=.7, ds=99, zref=-4); q = np.stack([X, np.full(9, s * 61.5), top + .12], 1); q[0, 0] += .2; railing(P, q[::o], .96, 2.1); W.cwall(p[::o], (top + 1.25)[::o], lo[::o], .36)
            for x in np.arange(xa + 2.6, xb - 1, 5.2): zt, zb = np.interp(x, X, top), np.interp(x, X, lo); P.box((x, s * 61.28, zb), (.5, .16, zt - zb - .02), 'stone.plain', .02, skip='b')
        o = (68.8, s * 56.2, PZ); stairs(P, W, o, (0, s), 3.0, [16], .1575, .32, 0, 3, .70, cw=3.2)
        for x in (67.15, 70.45): p = [(x, s * 55.9), (x, s * 56.2), (x, s * 61.0), (x, s * 61.7)]; z = [PZ + .5, PZ + .62, .12 + .62, .12 + .62]; wall(P, p, z, -3., .28, 'stone.ashlar', cope=.05, ch=.10, dz=.9, zref=-4); W.cwall(p, A(z) + .5, -3., .3)
        for x in (67.38, 70.22): handrail(P, [(x, s * 56.2, PZ + .1575), (x, s * 61.0, .12)], .88, sink=.2)
        for x in (67.15, 70.45): P.box((x, s * 61.72, .1), (.40, .40, .82), 'stone.plain', .02, skip='b'); P.box((x, s * 61.72, .92), (.50, .50, .09), 'stone.cope', .02); bits.globe(P, (x, s * 61.72, 1.01), .14)
    W.add(P, tag='端头挡墙')


# ---------------------------------------------------------------- 人行桥
def deck_z(x): return 4.0 + 1.9 * np.sin(PI * (np.asarray(x, float) - 47) / 103)


def footbridge(W):
    P = Part(); yc = pl.BRIDGE_Y; hw = 1.7; x0, x1 = 47.0, pl.BRIDGE_X1
    X = np.arange(x0, x1 + .01, .4); Z = deck_z(X) + .012; q = [[(a, yc - hw, za), (b - .02, yc - hw, zb), (b - .02, yc + hw, zb), (a, yc + hw, za)] for a, b, za, zb in zip(X[:-1], X[1:], Z[:-1], Z[1:])]; st = [[[0, 0], [0, .38], [2 * hw, .38], [2 * hw, 0]]] * len(q); P.quads('wood.deck', q, ST=A(st))
    U = np.r_[np.arange(x0, 88, 3.), np.arange(88, x1 + .01, 62 / 14)]; c = lambda dy, dz=0: np.stack([U, np.full(len(U), yc + dy), deck_z(U) + dz], 1)
    for s in (1, -1):
        P.sweep(c(s * (hw + .10)), [(-.12, -.62), (.12, -.62), (.12, .10), (-.12, .10)], 'paint.white'); P.sweep(c(s * (hw + .235)), [(-.02, -.30), (.02, -.30), (.02, -.18), (-.02, -.18)], 'paint.blue')
        near = np.arange(49.6, 88, 2.4); far = np.arange(88.6, 150, 4.4); [P.box((x, yc + s * (hw + .10), float(deck_z(x)) + .08), (.07, .07, 1.0), 'paint.white', .010 if x < 88 else 0, skip='bt') for x in np.r_[near, far]]
        for h, r, m, sg in ((1.12, .036, 'wood.honey', 6), (.80, .015, 'paint.white', 4), (.50, .015, 'paint.white', 4), (.26, .015, 'paint.white', 4)): P.tube(c(s * (hw + .10), h)[1:], r, m, sg, caps=False)
        [bits.globe(P, (x, yc + s * (hw + .10), float(deck_z(x)) + 1.13), .11) for x in list(near[2::5]) + list(far[1::4])]
    P.quads('wood.dark', [[(a, yc - hw, deck_z(a) - .06), (b, yc - hw, deck_z(b) - .06), (b, yc + hw, deck_z(b) - .06), (a, yc + hw, deck_z(a) - .06)] for a, b in zip(U[:-2], U[1:-1])], r=.6)       # 板缝里看见的是龙骨
    P.quads('paint.lgray', [[(a, yc + hw, deck_z(a) - .30), (b, yc + hw, deck_z(b) - .30), (b, yc - hw, deck_z(b) - .30), (a, yc - hw, deck_z(a) - .30)] for a, b in zip(U[:-1], U[1:])])
    # 桥墩
    for x in (64.0, 82.0, 104.7, 127.3):
        zt = float(deck_z(x)) - .62; zb = (H(x, yc) if x < 85 else -5.2) - .3
        for s in (1, -1): P.lathe([(.46, zb), (.46, zb + .5), (.34, zb + .7), (.30, zt - .9), (.42, zt - .42)], 'paint.white', 14, (x, yc + s * 1.15, 0), ang=30)
        P.box((x, yc, zt - .44), (.95, 4.1, .44), 'paint.white', .05); P.box((x, yc, zb), (1.5, 4.3, .55 if x < 85 else 1.9), 'stone.plain', .05, skip='b')
        if x < 85: W.cbox((x, yc, zb), (1.5, 4.3, zt - zb))
    # 中跨的系杆拱
    a0, a1 = 82.0, 127.3; t = np.linspace(0, 1, 27); ax = a0 + (a1 - a0) * t; rise = 8.6 * 4 * t * (1 - t)
    for s in (1, -1):
        lean = .75 * 4 * t * (1 - t); q = np.stack([ax, yc + s * (hw + .34 - lean), deck_z(ax) + .05 + rise], 1); P.tube(q, .20, 'paint.white', 8); P.tube(q + A([0, s * .19, 0]), .035, 'paint.blue', 4, caps=False)
        for i in range(2, 25, 2): P.tube([q[i] - A([0, 0, .1]), (ax[i], yc + s * (hw + .30), float(deck_z(ax[i])) + .02)], .022, 'paint.lgray', 4, caps=False)
    for i in (8, 11, 13, 15, 18): k = float(4 * t[i] * (1 - t[i])); w = hw + .34 - .75 * k; z = float(deck_z(ax[i])) + .05 + rise[i]; P.tube([(ax[i], yc - w, z), (ax[i], yc + w, z)], .10, 'paint.white', 7, caps=False)
    for xa, xb in ((64.0, 82.0),):                 # 岸跨下的拉弧
        t = np.linspace(0, 1, 13); ax = xa + (xb - xa) * t
        for s in (1, -1): P.tube(np.stack([ax, np.full(13, yc + s * 1.55), deck_z(ax) - .75 - 1.7 * (1 - 4 * t * (1 - t)) ** 1.4], 1), .11, 'paint.white', 7)
    # 桥台：这一头和对岸
    P.box((48.3, yc, 1.4), (3.0, 4.3, 1.98), 'stone.ashlar', .04, skip='b'); P.box((50.9, yc, 1.2), (2.6, 4.5, 2.32), 'stone.ashlar', .04, skip='b', top='stone.slab'); g = np.random.default_rng(31); [P.rock((52.9 + .62 * (i % 3) + g.uniform(-.15, .15), yc - 2.0 + 4.0 * i / 11 + g.uniform(-.1, .1), H(52.9 + .62 * (i % 3), yc) - .05), g.uniform(.30, .46), 'stone.plain', 60 + i, sub=1) for i in range(12)]; W.cbox((50.4, yc, .6), (7.4, 4.4, 3.0)); P.box((152.0, yc, -5), (7.0, 7.4, 8.86), 'stone.ashlar', .05, skip='b', top='stone.slab'); P.box((152.0, yc, 3.86), (7.4, 7.8, .11), 'stone.cope', .03)
    # 桥头：石柱、桥名、围栏
    for s in (1, -1):
        y = yc + s * 2.20; z = H(47.2, y); P.box((47.25, y, z - .5), (.56, .56, 2.05), 'stone.plain', .025, skip='b'); P.box((47.25, y, z + 1.55), (.70, .70, .11), 'stone.cope', .02); bits.globe(P, (47.25, y, z + 1.66), .17); P.add(bits.panel(.88, .242, 'print.bridge', 'paint.brass', .025, .04).tf(rz(-PI / 2), (46.955, y, z + 1.05)).tf(None, (0, 0, 0))) if s < 0 else None; W.cbox((47.25, y, z - .5), (.6, .6, 2.4))
    x = 49.15; z = float(deck_z(x)); q = Part()
    for s in (-1, 1):
        for d in (-.80, .80): q.box((s * .86 + d * .98, 0, 0), (.05, .05, 1.72), 'paint.orange', .008); q.box((s * .86 + d * .98, 0, 0), (.07, .52, .05), 'paint.char', .008)
        for h in (.14, 1.66): q.box((s * .86, 0, h), (1.58, .04, .05), 'paint.orange', .008, skip='lr')
        for i in range(9): q.box((s * .86 - .70 + i * .175, 0, .18), (.022, .022, 1.49), 'paint.orange', 0, skip='bt')
        for i in range(6): e = .26; X0 = s * .86 - .78 + i * e; q.box((X0 + e / 2, 0, .22), (e, .09, .22), 'paint.coral' if i % 2 else 'paint.white', 0, skip=('' if i == 0 else 'l') + ('' if i == 5 else 'r'))
        q.cyl((s * 1.62, 0, 1.72), .05, .04, 'paint.char', 8); q.ball((s * 1.62, 0, 1.80), .07, 'lamp.lamber', 8, 5)
    q.add(bits.panel(1.24, .848, 'print.maint', 'paint.yellow', .035, .04).tf(None, (0, -.038, 1.05))); P.add(q.at(x, yc, z, 270)); W.cwall([(x, yc - 2.2), (x, yc + 2.2)], z + 2.6, z - .6, .3)
    q = Part().box((0, 0, 0), (1.0, .42, .30), 'paint.lemon', .02); q.box((0, 0, .30), (1.04, .46, .04), 'paint.orange', .01); [q.cyl((-.3 + i * .3, 0, .34), .07, .22, ('paint.white', 'paint.sky', 'paint.white')[i], 10) for i in range(3)]; P.add(q.at(51.0, yc + .9, float(deck_z(51.0)), 200)); [P.box((52.6 + .02 * i, yc - .75 + .03 * i, float(deck_z(52.6)) + i * .05), (2.0, .2, .045), 'wood.honey', .006, yaw=88 + 3 * i) for i in range(4)]
    W.add(P, tag='人行桥'); W.cquad((46.9, yc - 1.9, 4.0), (49.3, yc - 1.9, z), (49.3, yc + 1.9, z), (46.9, yc + 1.9, 4.0)); [W.cwall([(47.2, yc + s * 1.82), (49.2, yc + s * 1.82)][::s], 5.4, 3.0, .1) for s in (1, -1)]


# ---------------------------------------------------------------- 平台上的花坛坐凳和皮艇架
def bulbs(P, a, b, sag=.35, gap=.62):
    """一根灯串：垂线加小灯泡。"""
    a, b = A(a, float), A(b, float); L = np.linalg.norm(b - a); f = lambda t: a + (b - a) * t - A([0, 0, sag * 4 * t * (1 - t)]); P.tube(A([f(t) for t in np.linspace(0, 1, max(6, int(L / 1.1)) + 1)]), .011, 'paint.char', 3, caps=False)
    for t in np.arange(gap * .5, L, gap) / L: P.lathe([(.001, -.13), (.044, -.08), (.017, -.018), (.012, .006)], 'lamp.lwarm', 6, tuple(f(t)))


def plaza(W):
    P = Part()
    for s in (1, -1):
        for x0, x1, k in ((69.7, 74.1, 0), (75.3, 79.7, 1)):
            y0, y1 = sorted((s * 10.75, s * 12.15)); r = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; bits.bed(P, r, PZ, .46, .18, fl=('bloom', 'daisy', 'tall', 'bloom', 'rape1', 'tuft2'), n=30, seed=90 + k + s, k=(.8, 1.1))
            for i in range(3): P.box(((x0 + x1) / 2, s * (10.66 - i * .15), PZ + .40), (x1 - x0 - .1, .138, .05), 'wood.honey', .012)
            for x in (x0 + .5, (x0 + x1) / 2, x1 - .5): P.box((x, s * 10.56, PZ), (.09, .34, .40), 'paint.navy', .01, skip='b')
            P.box(((x0 + x1) / 2, s * 10.72, PZ + .30), (x1 - x0 - .5, .03, .035), 'lamp.lwarm', 0, skip='kbt' if s > 0 else 'fbt'); W.cbox(((x0 + x1) / 2, s * 11.31, PZ), (x1 - x0 + .1, 1.9, .47))
    # 露天座位的灯串：外侧两根立在花箱里，内侧两根立在平台上
    top = PZ + 3.35
    for s in (1, -1):
        c = [(70.2, s * 5.2), (79.6, s * 5.2), (79.4, s * 11.86), (70.0, s * 11.86)]
        for i, (x, y) in enumerate(c):
            z = PZ if i < 2 else PZ + .36; P.cyl((x, y, z), .042, top + .06 - z, 'paint.navy', 8, bev=0); P.cyl((x, y, z), .11 if i < 2 else .07, .07, 'paint.navy', 10); P.ball((x, y, top + .10), .062, 'paint.brass', 8, 5); i < 2 and W.ccyl((x, y, PZ), .1, 2.4, 6)
        for i, j, h in ((0, 1, .34), (1, 2, .26), (2, 3, .34), (3, 0, .26), (0, 2, .46), (1, 3, .52)): bulbs(P, (*c[i], top), (*c[j], top), h)
    bulbs(P, (79.6, 5.2, top), (79.6, -5.2, top), .42)
    W.add(P, tag='平台小品')
    # 皮艇架：两层，三条小艇，桨靠在一头
    P = Part(); cx, cy = 77.2, 37.75
    for x in (-1.25, 1.25):
        for y in (-.36, .36): P.tube([(x, y, 0), (x, y * .8, 1.55)], .035, 'wood.dark', 6)
        for z in (.36, .94, 1.50): P.box((x, 0, z), (.07, .98, .07), 'wood.dark', .01, mid=True)
    P.tube([(-1.25, .30, 1.5), (1.25, .30, 1.5)], .03, 'wood.dark', 6)

    def kayak(m, m2, z, y, L=3.5):
        t = np.linspace(-1, 1, 15); w = .33 * (1 - np.abs(t) ** 2.6) ** .75 + .004; ang = np.linspace(0, TAU, 13)[:-1]; G = np.stack([np.stack([np.full(12, L / 2 * u), y + k * np.cos(ang), z + .17 + (.15 * k / .33 + .02) * np.sin(ang) + .09 * abs(u) ** 3], 1) for u, k in zip(t, w)])
        P.grid(G, m, cv=True, ang=70, flip=True); P.poly(G[0], m, flip=True); P.poly(G[-1], m); a = np.linspace(0, TAU, 17)[:-1]; o = np.stack([.52 * np.cos(a), y + .20 * np.sin(a), z + .18 + .17 * np.sqrt(1 - (.20 * np.sin(a) / .33) ** 2)], 1); P.tube(o, .025, m2, 5, closed=True); ce = A([0, y, z + .362]); lid = np.stack([np.broadcast_to(ce, (16, 3)), o, np.roll(o, -1, 0)], 1); P.emit('paint.ink', lid, np.broadcast_to(A([0, 0, 1.]), lid.shape))
    kayak('paint.lemon', 'paint.char', .40, -.02); kayak('paint.sky', 'paint.navy', .98, .02); kayak('paint.coral', 'paint.char', 1.54, 0., 3.2)
    for i, m in enumerate(('paint.yellow', 'paint.aqua')):
        a, b = A([1.62 + .10 * i, -.30 + .22 * i, .02]), A([1.36 + .08 * i, -.24 + .2 * i, 2.02]); P.tube([a, b], .017, 'paint.lgray', 6); d = norm(b - a)
        for e, s in ((a, 1), (b, -1)): c = e + d * s * .16; P.ball(c, .21, m, 9, 5, (.30, .10, 1.))
    W.add(P, cx, cy, PZ, 0, tag='平台小品'); W.cbox((cx, cy, PZ), (3.5, .95, 1.9)); W.cbox((cx - 1.55, cy, PZ), (.5, .7, 1.9))


def birds(W):
    """站在缆桩和栏杆上的鸥，芦苇塘里一只白鹭。"""
    P = Part()
    def gull(x, y, z, yaw, k=1., up=False):
        q = Part(); q.ball((0, .02, .15), .075, 'paint.white', 10, 6, (.85, 1.55, .85)); q.ball((0, -.10, .245), .048, 'paint.white', 8, 5); q.lathe([(.014, 0), (.001, .055)], 'paint.orange', 5, (0, -.142, .24), R=rx(PI / 2)); q.prism([(-.028, 0), (.028, 0), (.012, .15), (-.012, .15)], .012, 'paint.char', 0, t=(0, .10, .155))
        for s in (-1, 1): q.ball((s * .060, .045, .165), .062, 'paint.mgray', 8, 4, (.35, 1.65, .75)); q.ball((s * .034, -.125, .258), .008, 'paint.ink', 5, 3); q.tube([(s * .025, .0, .09), (s * .025, -.005, 0)], .006, 'paint.orange', 4)
        P.add(q.at(x, y, z, yaw, k))
    J = 26.6
    for a in ((73.6, J + .93, PZ + .68, 60), (78.6, J - .93, PZ + .68, 110), (85.12, 8.05, PZ + .97, 95), (85.12, -7.87, PZ + .97, 40), (85.12, 36.92, PZ + .97, 130), (85.12, -44.51, PZ + .97, 80), (83.7, -4.6, PZ + .52, 20)): gull(*a, 1.05)
    q = Part(); q.ball((0, .06, .62), .12, 'paint.white', 12, 7, (.8, 1.8, .95)); q.tube([(0, -.08, .68), (0, -.17, .80), (0, -.10, .94), (0, -.12, 1.04)], [.05, .032, .026, .03], 'paint.white', 8); q.ball((0, -.13, 1.06), .042, 'paint.white', 8, 5, (.9, 1.3, .9)); q.lathe([(.013, 0), (.001, .16)], 'paint.yellow', 5, (0, -.175, 1.055), R=rx(PI / 2)); q.tube([(.03, .04, .52), (.03, .03, .26), (.03, .05, 0)], .009, 'paint.char', 4); q.tube([(-.03, .04, .52), (-.03, -.03, .34), (-.03, .06, .20)], .009, 'paint.char', 4)
    for s in (-1, 1): q.ball((s * .034, -.145, 1.07), .006, 'paint.ink', 5, 3)
    P.add(q.at(76.2, -30.4, -3.16, 235, 1.1)); W.add(P, tag='水鸟')


def build(W):
    birds(W); plaza(W); grand_steps(W); shore(W); basin(W); fishing(W); lagoon(W); terraces(W); footbridge(W)
