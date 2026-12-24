"""房屋：拜殿、本殿、社务所、神签处、手水舍、鲸见茶屋、第零基站小屋和天线塔。局部坐标，正面朝 -y。"""
import math
import numpy as np
from kit import Geo, catmull, frame, resample, smooth, unit
from paint import FLUKE_H, WHALE
from parts import (A3, BAMB, CLOTH, CONC, DARK, GOLD, GREEN, IRON, PALE, PI, PLANK, RED, ROPE, RUST, ST, VERD, WARM, WHITE, WOOD, ac_box, barrel, bench_red, board, broom,
                   bucket, cable, fluke_o, flukes, framed, gable, giboshi, ladle, lampbox, lintel, meter, parasol, pipe, railing, shide, shimenawa, tail, tassel, tsuri, twisted, wavebase, whale, loop_rope)


def whale_shape(L):
    p = catmull(WHALE, 1 if L < 1 else 2, True)
    return np.column_stack([p[:, 0] * L / 2, -p[:, 1] * L / 2])


def kibana(g, s=1.):
    """木鼻：梁头雕成鲸首的侧影，圆额、合着嘴、下巴带喉纹，朝 -y 伸出。"""
    o = np.array([(-.04, .19), (.14, .225), (.32, .235), (.46, .205), (.56, .135), (.61, .035), (.60, -.065), (.545, -.155), (.44, -.225), (.30, -.262), (.12, -.262), (-.04, -.19)]) * s
    m = np.array([(.592, -.075), (.46, -.052), (.34, -.075), (.25, -.030)]) * s                 # 嘴线
    with g.at(0, 0, 0, -90):
        g.extrude(PALE, o, .19 * s, .028, True)
        for sy in (-1, 1):
            y = sy * .098 * s
            for p, q in zip(m[:-1], m[1:]):
                g.beam(DARK, (p[0], y, p[1]), (q[0], y, q[1]), .014, .022, bev=0, ends=False)
            disc(g, 'print:plain_dark', (.255 * s, y, .045 * s), .026 * s, (0, sy), 7, .012)
            for k in range(3):                                                              # 喉纹
                p, q = A3(.47 * s, y, (-.125 - .040 * k) * s), A3((.04 + .03 * k) * s, y, (-.105 - .045 * k) * s)
                g.beam(DARK, p, q, .010, .014, bev=0, ends=False)
            disc(g, GOLD, (.05 * s, y, .075 * s), .052 * s, (0, sy), 8, .012)


def disc(g, mat, c, r, face=(0, -1), n=12, t=.03, rim=GOLD):
    """贴在立面上的圆徽，face 是平面朝向。"""
    f = unit(A3(face[0], face[1], 0))
    x = A3(-f[1], f[0], 0)
    a = 2 * PI * np.arange(n) / n
    P = lambda q, d: np.asarray(c, float) + f * d + q * (np.cos(a)[:, None] * x + np.sin(a)[:, None] * A3(0, 0, 1))
    F, B = P(r * .9, t), P(r, 0)
    g.poly(mat, F)
    k = np.arange(n)
    g.add(rim, np.stack([B[k], B[(k + 1) % n], F[(k + 1) % n], F[k]], 1))


def planks(g, x0, x1, y0, y1, z, along='x', mat=PLANK, w=.5, ao=1.):
    """木地板：每条贴图带是四块板。"""
    lo, hi = (y0, y1) if along == 'x' else (x0, x1)
    n = max(1, int(round((hi - lo) / w)))
    e = np.linspace(lo, hi, n + 1)
    q = []
    for a, b in zip(e[:-1], e[1:]):
        q.append([(x0, a, z), (x1, a, z), (x1, b, z), (x0, b, z)] if along == 'x' else [(a, y0, z), (b, y0, z), (b, y1, z), (a, y1, z)])
    g.add(mat, np.array(q), ao=ao * np.random.default_rng(n * 7 + int(abs(x0 * 10))).uniform(.84, 1., (len(q), 1)))      # 一条一条深浅不同


def rafts(g, A, B, w, h, mat=DARK, ao=.85):
    """一批椽子：只做两侧、底面和外端。A 外端，B 里端（顶面中心）。"""
    A, B = np.asarray(A, float), np.asarray(B, float)
    d = unit(B - A)
    s = unit(np.cross(d, A3(0, 0, 1)))                    # 右侧
    s = s * w / 2
    v = A3(0, 0, -h)
    q = [np.stack([A + s, B + s, B + s + v, A + s + v], 1), np.stack([B - s, A - s, A - s + v, B - s + v], 1), np.stack([A + s + v, B + s + v, B - s + v, A - s + v], 1), np.stack([A - s, A + s, A + s + v, A - s + v], 1)]
    q = np.concatenate(q)
    n = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
    k = len(A)
    want = np.concatenate([s, -s, np.repeat(v[None], k, 0), -d])
    bad = (n * want).sum(1) < 0
    q[bad] = q[bad][:, ::-1]
    g.add(mat, q, ao=ao)


def bracket(g, x, y, z, along=(1, 0), mat=WOOD, s=1.):
    """斗栱：大斗、肘木、三个小斗。"""
    a = math.degrees(math.atan2(along[1], along[0]))
    with g.at(x, y, z, a, sc=s):
        g.lathe(mat, [(.15, 0), (.21, .08), (.21, .17)], 4, True, PI / 4)
        o = [(-.42, .28), (-.42, .2), (-.3, .11), (.3, .11), (.42, .2), (.42, .28)]
        g.extrude(mat, o, .11, 0, True)
        with g.at(0, 0, 0, 90):
            g.extrude(mat, [(v * .8, w) for v, w in o], .11, 0, True)
        for u in (-.34, 0, .34):
            g.box(mat, (u, 0, .34), (.17, .17, .12), bev=0, skip='zZ')


def irimoya(g, Ex, Dy, Gx, H, wx, wy, over=.5, lift=.36, raf=.3, ridge=.44, soff=.15, crest=3, gab=WHITE, barge=DARK):
    """入母屋顶（z=0 为檐口上沿中段）：曲面坡、翼角起翘、两层椽、山花格子、鲸尾悬鱼、脊。"""
    Z = lambda e: H * (.6 * e / Dy + .4 * (e / Dy) ** 2)
    a = Ex - Gx
    LF = lambda x, y: lift * (np.abs(x) / Ex) ** 7 * (np.abs(y) / Dy) ** 7
    s = np.sin(PI / 2 * np.linspace(-1, 1, 15))

    def P(side, s, e, dz):
        s, e, dz = np.broadcast_arrays(np.asarray(s, float), np.asarray(e, float), np.asarray(dz, float))
        if side in 'FB':
            x, y = s * (Ex - e), (Dy - e) * (-1 if side == 'F' else 1)
        else:
            x, y = (Ex - e) * (1 if side == 'R' else -1), s * (Dy - e)
        return np.stack([x, y, dz + LF(x, y)], -1)
    ln = lambda e: np.concatenate([[0], np.cumsum(np.hypot(np.diff(e), np.diff(Z(e))))])
    for side, fl in (('F', False), ('B', True), ('R', False), ('L', True)):
        e = np.linspace(0, a + .12, 6)                   # 四面都伸到上段底下，折线处不漏天光
        G = P(side, s[:, None], e[None], Z(e)[None])
        L = ln(e)
        run = G[..., 0] if side in 'FB' else G[..., 1]
        g.grid('roof', G, flip=fl, uv=np.stack([run / 2.4, np.broadcast_to(L / 2.4, run.shape)], -1))
        f = P(side, s[:, None], np.array([0, 0, .07, .07])[None], np.array([0, -.075, -.075, -.19])[None])
        g.grid(VERD, f[:, :3], su=True, sv=False, flip=not fl, ao=np.broadcast_to([1, .95, .75], (15, 3)).copy())
        g.grid(barge, f[:, 2:], su=True, sv=False, flip=not fl, ao=.85)
        ew = (Dy - wy) if side in 'FB' else (Ex - wx)
        q = P(side, s[:, None], np.array([.07, ew])[None], np.array([-.19, -.19 + soff * ew])[None])
        g.grid(PLANK, q, su=True, sv=True, flip=not fl, ao=np.broadcast_to([.85, .66], (15, 2)).copy())
        M, R_ = (Ex, Dy) if side in 'FB' else (Dy, Ex)
        u = np.arange(-M + .22, M - .2, raf)
        for e0, e1, dz, w, h in ((.10, 1.0, -.19, .06, .075), (.78, 9., -.265, .072, .09)):
            em = np.minimum(np.minimum(e1, ew), M - np.abs(u) - .04)
            ok = em > e0 + .15
            sA, sB = u / (M - e0), u / np.maximum(M - em, .01)
            A = P(side, np.clip(sA, -1, 1), np.full(len(u), e0), dz + soff * e0)[ok]
            B = P(side, np.clip(sB, -1, 1), em, dz + soff * em)[ok]
            rafts(g, A, B, w, h, WOOD if e0 > .5 else barge)
    # 上段（到脊）
    e = np.linspace(a - .02, Dy, 6)
    X = Gx + over
    L = ln(np.linspace(0, a, 6))[-1] + ln(e)
    for side, sg in (('F', -1), ('B', 1)):
        G = np.stack([np.stack([np.full(6, x), sg * (Dy - e), Z(e) + .012], 1) for x in (-X, X)])
        g.grid('roof', G, flip=sg > 0, uv=np.stack([G[..., 0] / 2.4, np.broadcast_to(L / 2.4, (2, 6))], -1))
        for x in (-1, 1):
            zz = Z(e) + .012
            y = sg * (Dy - e)
            top, bot = np.stack([np.full(6, x * X), y, zz], 1), np.stack([np.full(6, x * X), y, zz - .15], 1)
            g.grid(VERD, np.stack([bot, top], 1), su=True, sv=False, flip=(x * sg > 0) == True)
            inn = np.stack([np.full(6, x * (Gx - .12)), y, zz - .15], 1)
            g.grid(PLANK, np.stack([inn, bot], 1), flip=(x * sg) > 0, ao=.72)
            k = np.linspace(0, 5, 4).astype(int)      # 博风板 + 金具
            pth = np.stack([np.full(4, x * (X - .09)), y[k], zz[k] - .30], 1)
            g.sweep(barge, pth, [(-.04, -.17), (.04, -.17), (.04, .16), (-.04, .16)], closed=True)
            g.sweep(RED, pth + A3(x * .045, 0, .10), [(-.012, -.035), (.012, -.035), (.012, .035), (-.012, .035)], closed=True)
            g.box(GOLD, (x * (X - .085), y[0] - sg * .02, zz[0] - .30), (.115, .2, .36), bev=.01)
            # 垂脊
            q = np.linspace(a + .12, Dy - .12, 5)
            g.sweep(VERD, np.stack([np.full(5, x * (X - .5)), sg * (Dy - q), Z(q) + .02], 1), [(-.13, 0), (.13, 0), (.13, .12), (.07, .2), (-.07, .2), (-.13, .12)], closed=True)
            disc(g, 'print:crest', (x * (X - .5), sg * (Dy - a - .10), Z(a + .12) + .10), .13, (0, sg), 10, .03)
            # 戗脊（翼角）
            q = np.array([.12, .45, .9, 1.4, a])
            xx, yy = Ex - q, Dy - q
            g.sweep(VERD, np.stack([x * xx, sg * yy, Z(q) + LF(xx, yy) + .01], 1), [(-.12, 0), (.12, 0), (.12, .11), (.06, .18), (-.06, .18), (-.12, .11)], closed=True)
            c = A3(x * (Ex - .10), sg * (Dy - .10), LF(Ex - .1, Dy - .1) + .06)
            with g.at(*c, math.degrees(math.atan2(sg, x)) + 90, tilt=-14):
                g.extrude(VERD, tail(.17, .2), .05, 0, True)
            # 角梁、风铎
            p0, p1 = A3(x * (Ex - .16), sg * (Dy - .16), LF(Ex - .1, Dy - .1) - .32), A3(x * wx, sg * wy, -.36 + soff * min(Dy - wy, Ex - wx))
            g.beam(barge, p0, p1, .13, .19, bev=.012)
            d = unit(p0 - p1)
            g.beam(GOLD, p0 - d * .02, p0 + d * .03, .15, .21, bev=0)
            bell(g, p0 - d * .12 - (0, 0, .10), .95)
    # 山花
    for x in (-1, 1):
        xg = x * (Gx - .1)
        y = np.linspace(-(Dy - a), Dy - a, 13)
        z = Z(Dy - np.abs(y)) - .14
        poly = np.concatenate([np.stack([np.full(13, xg), y, z], 1), [[xg, Dy - a, Z(a) - .2], [xg, -(Dy - a), Z(a) - .2]]])
        g.poly(gab, poly if x < 0 else poly[::-1], ao=.86)
        f = lambda v: float(np.interp(v, y, z))
        b0 = Z(a) - .05
        for v in np.arange(-(Dy - a) + .32, Dy - a - .25, .24):
            if f(v) - .12 > b0 + .15:
                g.beam(barge, (xg + x * .02, v, b0), (xg + x * .02, v, f(v) - .10), .05, .045, bev=0, ends=False, up=(1, 0, 0))
        for zz in (b0 + .05, b0 + (Z(Dy) - b0) * .30, b0 + (Z(Dy) - b0) * .52):
            v = max(abs(t) for t in np.linspace(-(Dy - a), Dy - a, 200) if f(t) > zz + .05)
            g.beam(WOOD, (xg + x * .045, -v, zz), (xg + x * .045, v, zz), .07, .14 if zz < b0 + .1 else .09, bev=0, ends=False)
        with g.at(x * (X - .02), 0, Z(Dy) - .30, 90 * x):   # 悬鱼：鲸尾
            g.extrude(GOLD, tail(.46, .5) * (1, -1), .05, .008, True)
            disc(g, GOLD, (0, -.03, -.13), .10, (0, -1), 6, .05)
    # 大脊
    zr = Z(Dy)
    w = ridge
    for (ww, z0, hh) in ((w, -.06, .20), (w * .74, .14, .24), (w, .38, .08)):
        g.box(VERD, (0, 0, zr + z0 + hh / 2), (2 * X + (.10 if ww == w else 0), ww, hh), bev=.02, skip='z')
    g.tube(VERD, [(-X - .06, 0, zr + .5), (X + .06, 0, zr + .5)], w * .30, 8)
    for i in range(crest):
        xx = (i - (crest - 1) / 2) * X * 1.15 / max(crest - 1, 1) * 1.25
        for sg in (-1, 1):
            disc(g, 'print:crest', (xx, sg * w * .37, zr + .26), .115, (0, sg), 12, .03)
    for x in (-1, 1):
        with g.at(x * (X + .10), 0, zr - .04, 90 * x):
            g.extrude(VERD, tail(.62, .98), .12, .02, True)
            disc(g, 'print:crest', (0, -.06, .30), .15, (0, -1), 12, .035)
    return Z


def bell(g, p, s=1.):
    """檐角风铎。"""
    with g.at(*p, sc=s):
        g.beam(IRON, (0, 0, .02), (0, 0, -.10), .012, .012, bev=0, ends=False)
        g.lathe(VERD, [(.075, -.27), (.062, -.2), (.05, -.13), (.02, -.095), (0, -.09)], 8, ang=70)
        g.lathe(VERD, [(0, -.24), (.062, -.262)], 8)
        g.beam(IRON, (0, 0, -.2), (0, 0, -.36), .008, .008, bev=0, ends=False)
        with g.at(0, 0, -.5, 30):
            g.extrude(GOLD, tail(.07, .15), .01, 0, True)


def stage(g, x0, x1, y0, y1, z, base=.32, post=1.3, dark=.55):
    """高床：檐廊地板、边框、地板下的短柱和暗处。"""
    planks(g, x0, x1, y0, y1, z)
    for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        a, b = np.array(a, float), np.array(b, float)
        t = unit(b - a)
        n = np.array([t[1], -t[0]])
        g.beam(WOOD, (*(a + n * -.045), z - .09), (*(b + n * -.045), z - .09), .09, .19, bev=.012, ends=True)
        L = np.linalg.norm(b - a)
        m = max(1, int(round(L / post)))
        for i in range(m + 1):
            p = a + t * L * i / m - n * .16 + t * (.16 if i == 0 else -.16 if i == m else 0)
            g.box(WOOD, (p[0], p[1], (z - .18 + base) / 2), (.15, .15, z - .18 - base), bev=.012, skip='zZ')
            g.box(ST, (p[0], p[1], base + .02), (.28, .28, .08), bev=.015, skip='z')
        q0, q1 = a - n * dark + t * dark, b - n * dark - t * dark
        g.quad(DARK, (*q0, base), (*q1, base), (*q1, z - .02), (*q0, z - .02), ao=.62)
        g.beam(WOOD, (*(a - n * .16), base + (z - base) * .45), (*(b - n * .16), base + (z - base) * .45), .05, .09, bev=0, ends=False)


def haiden():
    """拜殿：两级石基、檐廊勾栏、三间敞面、向拜唐破风、赛钱箱、铃绳。中心在身舍正中。"""
    g = Geo(41)
    fz, ez = 1.12, 4.2                       # 地板高、檐口高
    wx, wy = 4.2, 2.9
    # 基坛两级
    for k, (h0, h1) in enumerate(((-.3, .16), (.16, .32))):
        e = .30 * (1 - k)
        x1, y0, y1 = 5.75 + e, -4.55 - e, 4.0 + e
        g.box(ST, (0, (y0 + y1) / 2, (h0 + h1) / 2), (2 * x1, y1 - y0, h1 - h0), bev=.025, skip='z')
    stage(g, -5.3, 5.3, -4.0, 3.3, fz)
    # 柱、梁
    xs, ys = (-4.2, -1.62, 1.62, 4.2), (-2.9, 0, 2.9)
    posts = [(x, y) for x in xs for y in ys if not (abs(x) < 4 and y == 0)]
    for x, y in posts:
        g.cyl(WOOD, (x, y, fz), (x, y, 3.98), .155, .148, 12, (False, False))
        with g.at(x, y, fz):
            g.lathe(GOLD, [(.17, 0), (.17, .14), (.158, .15)], 10)
        with g.at(x, y, 3.42):
            g.lathe(GOLD, [(.158, 0), (.166, .01), (.166, .13)], 10)
    ring = [(-wx, -wy), (wx, -wy), (wx, wy), (-wx, wy), (-wx, -wy)]
    for (a, b) in zip(ring[:-1], ring[1:]):
        for z, w, h, m in ((3.49, .36, .16, WOOD), (3.86, .2, .24, WOOD), (4.02, .34, .09, DARK)):
            g.beam(m, (*a, z), (*b, z), w, h, bev=.012, ends=False)
    for x, y in posts:
        bracket(g, x, y, 4.06, (1, 0) if abs(y) > 2 else (0, 1), WOOD, .92)
    for x in (-2.9, 0, 2.9):                   # 补间：蟇股
        for y in (-wy, wy):
            with g.at(x, y, 4.07):
                g.extrude(WOOD, [(-.36, 0), (.36, 0), (.2, .14), (.13, .33), (-.13, .33), (-.2, .14)], .09, .01, True)
    for (a, b) in zip(ring[:-1], ring[1:]):   # 檐下白壁
        d = unit(np.array([b[1] - a[1], -(b[0] - a[0])])) * -.03
        g.quad(WHITE, (a[0] + d[0], a[1] + d[1], 4.02), (b[0] + d[0], b[1] + d[1], 4.02), (b[0] + d[0], b[1] + d[1], 4.62), (a[0] + d[0], a[1] + d[1], 4.62), ao=.75)
        g.beam(WOOD, (*a, 4.52), (*b, 4.52), .16, .14, bev=0, ends=False)
    # 侧墙与背墙：下段板壁、上段连子窗
    def bay(a, b, kind):
        a, b = np.array(a, float), np.array(b, float)
        t = unit(b - a)
        n = np.array([t[1], -t[0]])
        a, b = a + t * .13, b - t * .13
        W = lambda p, z, d=0: (*(p + n * d), z)
        if kind == 'win':
            framed(g, WOOD, WHITE, a, b, fz, 1.92, .07, .05)
            framed(g, DARK, 'window:lattice', a, b, 1.92, 3.41, .08, .07, b=g.rng.random())
            g.beam(WOOD, W(a, 1.93, .03), W(b, 1.93, .03), .14, .08, bev=.01, ends=False)
        elif kind == 'door':
            m = (a + b) / 2
            framed(g, DARK, 'window:lattice', a, m, fz + .04, 3.41, .08, .06, fb=.75, b=g.rng.random())
            framed(g, DARK, 'window:lattice', m, b, fz + .04, 3.41, .08, .09, fb=.75, b=g.rng.random())
            for p in (a + (m - a) * .9, m + (b - m) * .12):
                g.box(GOLD, W(p, 2.0, .015), (.07, .05, .12), bev=.01)
            g.beam(WOOD, W(a, fz + .03, .05), W(b, fz + .03, .05), .12, .07, bev=.01, ends=False)
        else:
            g.quad(WHITE, W(a, fz), W(b, fz), W(b, 3.41), W(a, 3.41), ao=.95)
            g.beam(WOOD, W(a, 2.2, .02), W(b, 2.2, .02), .1, .12, bev=.01, ends=False)
        i0, i1 = b - n * .12, a - n * .12                      # 里侧
        g.quad(PALE, (*i0, fz), (*i1, fz), (*i1, 3.45), (*i0, 3.45), ao=.8)
    bay((4.2, -2.9), (4.2, 0), 'win')
    bay((4.2, 0), (4.2, 2.9), 'door')
    bay((-4.2, 2.9), (-4.2, 0), 'door')
    bay((-4.2, 0), (-4.2, -2.9), 'win')
    for a, b in ((4.2, 1.62), (1.62, -1.62), (-1.62, -4.2)):
        bay((a, 2.9), (b, 2.9), 'wall')
    # 正面：两侧蔀户（下格窗 + 上翻的格窗），中间卷起的帘
    for x0, x1 in ((-4.2, -1.62), (1.62, 4.2)):
        framed(g, DARK, 'window:lattice', (x0 + .15, -2.9), (x1 - .15, -2.9), fz + .02, 1.96, .07, .05)
        g.quad(PALE, (x1 - .15, -2.82, fz), (x0 + .15, -2.82, fz), (x0 + .15, -2.82, 1.96), (x1 - .15, -2.82, 1.96), ao=.8)
        g.beam(DARK, (x0 + .1, -2.86, 1.99), (x1 - .1, -2.86, 1.99), .16, .07, bev=.01, ends=False)
        with g.at((x0 + x1) / 2, -2.98, 3.36, tilt=-78):
            w = x1 - x0 - .3
            framed(g, DARK, 'window:lattice', (-w / 2, 0), (w / 2, 0), -1.3, 0, .07, .03)
            framed(g, DARK, 'window:lattice', (w / 2, .05), (-w / 2, .05), -1.3, 0, .07, .03)
            g.box(DARK, (0, .025, -1.3), (w, .06, .05), bev=0)
        for x in (x0 + .5, x1 - .5):
            g.beam(IRON, (x, -4.2, 3.12), (x, -3.6, 4.0), .018, .018, bev=0, ends=False)
    for x in (-.8, .8):                        # 御帘
        g.box(BAMB, (x, -2.8, 3.32), (1.5, .03, .32), bev=0)
        g.tube(BAMB, [(x - .77, -2.86, 3.12), (x + .77, -2.86, 3.12)], .085, 8)
        for u in (-.5, .5):
            g.box(CLOTH, (x + u, -2.87, 3.24), (.07, .19, .36), bev=.01)
            tassel(g, (x + u, -2.96, 3.06), .3, .035)
    # 内部
    for i in range(6):
        for j in range(4):
            x, y = -3.3 + i * 1.32, -2.05 + j * 1.35
            g.quad('print:tatami', (x - .655, y - .67, fz + .03), (x + .655, y - .67, fz + .03), (x + .655, y + .67, fz + .03), (x - .655, y + .67, fz + .03), ao=.95)
    g.quad(PLANK, (-4.1, 2.8, 3.72), (4.1, 2.8, 3.72), (4.1, -2.8, 3.72), (-4.1, -2.8, 3.72), ao=.75)
    for x in np.linspace(-3.5, 3.5, 8):
        g.beam(WOOD, (x, -2.8, 3.68), (x, 2.8, 3.68), .06, .07, bev=0, ends=False)
    g.box(DARK, (0, 2.45, fz + .30), (3.3, .8, .6), bev=.02, skip='zY')
    g.box(PALE, (0, 1.85, fz + .18), (3.3, .5, .36), bev=.02, skip='zY')
    framed(g, GOLD, 'print:altar', (-1.72, 2.74), (1.72, 2.74), fz + .62, fz + 2.16, .06, .03)
    with g.at(0, 2.36, fz + .60):               # 神镜
        g.extrude(DARK, [(-.2, 0), (.2, 0), (.13, .12), (.05, .2), (-.05, .2), (-.13, .12)], .1, .01)
        disc(g, 'print:mirror', (0, -.03, .42), .26, (0, -1), 16, .04)
        flukes(g, GOLD, (0, .02, .62), (0, 0, 1), (0, -1, 0), .26, .02, 0)
    for sx in (-1, 1):                          # 三方、瓶子、烛台、供品
        with g.at(sx * .75, 1.85, fz + .36):
            g.box(PALE, (0, 0, .11), (.22, .22, .22), bev=.01, skip='z')
            g.box(PALE, (0, 0, .235), (.34, .34, .035), bev=.008)
            if sx < 0:
                for k in range(3):
                    with g.at(-.08 + .08 * k, .02 - .03 * (k % 2), .25):
                        g.lathe('print:paper', [(.055, 0), (.075, .035), (.055, .09), (0, .125)], 8, ang=60)
            else:
                for k in range(3):
                    with g.at(-.08 + .08 * k, .02, .25):
                        g.lathe(RED, [(.03, 0), (.055, .03), (.05, .08), (0, .1)], 7, ang=60)
        with g.at(sx * 1.32, 1.9, fz + .36):
            g.lathe(GOLD, [(.09, 0), (.09, .03), (.025, .06), (.02, .5), (.07, .54)], 8)
            lampbox(g, DARK, 'lamp:bulb', .085, .54, .78, 6, 0, .012, .008)
        with g.at(sx * 1.25, 2.4, fz + .6):
            g.lathe(WHITE, [(.05, 0), (.1, .1), (.09, .2), (.04, .28), (.05, .32)], 9)
            a = np.arange(5) * 1.257
            g.cards('leaf:broad0', np.column_stack([.05 * np.cos(a), .05 * np.sin(a), np.full(5, .52)]), np.column_stack([.17 * np.cos(a + 1.57), .17 * np.sin(a + 1.57), np.zeros(5)]), np.tile([0, 0, .24], (5, 1)), two=True)
    with g.at(3.1, .7, fz + .03, -60):          # 太鼓
        g.box(DARK, (0, 0, .16), (.9, .5, .1), bev=.015)
        for sx in (-1, 1):
            g.beam(DARK, (sx * .38, 0, 0), (sx * .38, 0, .75), .08, .1)
        with g.at(0, 0, .92, tilt=90):
            g.lathe(RED, [(.36, -.42), (.44, -.2), (.46, 0), (.44, .2), (.36, .42)], 16, ang=40)
            for k in (-1, 1):
                a = 2 * PI * np.arange(16) / 16
                c = np.column_stack([.355 * np.cos(a), .355 * np.sin(a), np.full(16, k * .425)])
                g.poly(WHITE, c if k > 0 else c[::-1])
    for x in (-2.9, 2.9):
        tsuri(g, (x, -1.2, 3.7), 1.5, WARM, 6)
    g.lamp((0, .8, 2.9), WARM, 7, 'indoor')
    # 屋顶
    with g.at(0, 0, ez):
        Z = irimoya(g, 6.3, 5.0, 4.15, 3.95, wx + .1, wy + .1, raf=.34)
    # 向拜（唐破风）
    ky = -5.0
    w, D = 2.85, 3.35
    X = np.linspace(-w, w, 17)
    K = .60 * (.5 * (1 + np.cos(PI * np.clip(np.abs(X) / 2.05, 0, 1)))) ** 1.25 + .13 * np.clip((np.abs(X) - 2.05) / .8, 0, 1) ** 2
    d = np.array([-.35, 0, .5, 1.0, 1.6, 2.2, 2.8, D])
    zb = np.where(d < 0, Z(-np.minimum(d, 0)) + .02, -(.47 * d - .052 * d * d) + .02)
    kw = smooth(d / 2.3)
    G = np.stack([np.stack([np.full(8, x), ky - d, ez + zb + k * kw], 1) for x, k in zip(X, K)])
    ln = np.concatenate([[0], np.cumsum(np.hypot(np.diff(d), np.diff(zb)))])
    g.grid('roof', G, flip=True, uv=np.stack(np.meshgrid(X / 2.4, -ln / 2.4, indexing='ij'), -1))
    Bt = G - (0, 0, .17)
    g.grid(PLANK, Bt, flip=False, ao=.74)
    E = np.stack([Bt[:, -1], G[:, -1]], 1)
    g.grid(VERD, E, su=True, sv=False)
    for k, sg in ((0, -1), (-1, 1)):
        g.grid(VERD, np.stack([Bt[k], G[k]], 1), su=True, sv=False, flip=sg > 0)
    P = G[:, -1] + A3(0, .07, -.31)
    g.sweep(DARK, P, [(-.04, -.15), (.04, -.15), (.04, .15), (-.04, .15)], closed=True)
    g.sweep(RED, P + A3(0, -.05, .09), [(-.014, -.035), (.014, -.035), (.014, .035), (-.014, .035)], closed=True)
    for i in (0, -1):
        g.box(GOLD, P[i] + A3(.09 if i == 0 else -.09, 0, 0), (.24, .10, .33), bev=.01)
    for x in np.linspace(-w + .15, w - .15, 13):
        k = float(np.interp(x, X, K))
        q = np.array([.1, 1.2, 2.2, 3.25])
        zz = -(.47 * q - .052 * q * q) + .02 + k * smooth(q / 2.3) - .17
        A = np.column_stack([np.full(3, x), ky - q[1:], ez + zz[1:]])
        B = np.column_stack([np.full(3, x), ky - q[:-1], ez + zz[:-1]])
        rafts(g, A, B, .06, .08, WOOD)
    with g.at(0, ky - D - .01, ez + zb[-1] + .60 - .20):
        g.extrude(GOLD, tail(.27, .27) * (1, -1), .05, .008, True)
        disc(g, 'print:crest', (0, -.03, .0), .13, (0, -1), 12, .04)
    q = np.array([.7, 1.4, 2.2, 2.9, D + .06])
    zz = -(.47 * q - .052 * q * q) + .02 + .60 * smooth(q / 2.3)
    g.sweep(VERD, np.column_stack([np.zeros(5), ky - q, ez + zz]), [(-.12, -.02), (.12, -.02), (.12, .12), (.06, .2), (-.06, .2), (-.12, .12)], closed=True)
    with g.at(0, ky - D - .08, ez + zz[-1]):
        g.extrude(GOLD, tail(.34, .52), .07, .012, True)
    # 向拜柱、虹梁、木鼻、海老虹梁
    py = ky - 2.45
    for sx in (-1, 1):
        x = sx * 2.3
        with g.at(x, py, 0):
            g.lathe(ST, [(.36, -.2), (.36, .08), (.31, .12)], 8, True, PI / 8)
            g.lathe(GOLD, [(.225, .12), (.225, .34), (.21, .36)], 8, True, PI / 8)
        g.cyl(WOOD, (x, py, .12), (x, py, 2.86), .20, .195, 8, (False, False), ph=PI / 8, flat=True)
        bracket(g, x, py, 2.86, (1, 0), WOOD, .62)
        t = np.linspace(0, 1, 9)
        ax, ay = sx * 1.62, -2.9
        c = np.column_stack([x + (ax - x) * t, py + .1 + (ay - py - .1) * t, 2.62 + 1.12 * smooth(t) + .10 * np.sin(PI * t)])
        g.sweep(WOOD, c, [(-.10, -.15), (.10, -.15), (.10, .13), (-.10, .13)], closed=True)
        for rot, dx, dy in ((0, 0, -.12), (90 * sx, sx * .12, 0)):   # 木鼻：鲸首
            with g.at(x + dx, py + dy, 2.38, rot):
                kibana(g)
    P = np.array([(x, py, 2.60 + .12 * math.sin(PI * (x + 2.3) / 4.6)) for x in np.linspace(-2.3, 2.3, 11)])
    g.sweep(WOOD, P, [(-.11, -.17), (.11, -.17), (.11, .17), (-.11, .17)], closed=True)
    g.sweep(RED, P + A3(0, -.112, .06), [(-.008, -.02), (.008, -.02), (.008, .02), (-.008, .02)], closed=True)
    xx = np.linspace(-1.62, 1.62, 15)             # 梁上：青绿底板，白鲸破浪
    top = np.interp(xx, X, K) * float(smooth(np.array(2.45 / 2.3))) + ez - (.47 * 2.45 - .052 * 2.45 ** 2) - .27
    low = 2.60 + .12 * np.sin(PI * (xx + 2.3) / 4.6) + .15
    with g.at(0, py + .05, 0):
        g.poly('trim:verd', [(x, 0, z) for x, z in zip(xx, low)] + [(x, 0, max(z, l + .02)) for x, z, l in zip(xx[::-1], top[::-1], low[::-1])], ao=.95)
    with g.at(.0, py - .02, 3.20):
        g.extrude(WHITE, whale_shape(1.42), .10, .015, True)
        g.extrude(GOLD, whale_shape(1.52), .05, .008, True)
        for k in range(3):
            xx = np.linspace(-1.1, 1.1, 17)
            g.tube(WHITE if k == 1 else 'trim:navy', np.column_stack([xx, np.full(17, -.05 - .02 * k), -.25 - k * .05 + .045 * np.sin(xx * 9 + k * 1.3)]), .026, 4)
        disc(g, 'print:plain_dark', (-.50, -.05, .01), .036, (0, -1), 7, .015)
    # 注连绳（粗，拧股）
    shimenawa(g, (-2.12, py - .16, 2.46), (2.12, py - .16, 2.46), .20, .185, 52, 4, 3, True, .54)
    # 木阶五级
    for i in range(5):
        z = .32 + .16 * (i + 1)
        y0 = -5.5 + .3 * i
        if i < 4:
            g.box(WOOD, (0, y0 + .165, z - .03), (3.1, .37, .06), bev=.01)
        g.quad(PLANK, (-1.5, y0 + .03, z - .16), (1.5, y0 + .03, z - .16), (1.5, y0 + .03, z - .05), (-1.5, y0 + .03, z - .05), ao=.8)
        for x in (-1.0, 0, 1.0):
            g.box(GOLD, (x, y0 - .022, z - .03), (.1, .012, .05), bev=0)
    for sx in (-1, 1):
        o = [(-5.55, .32), (-4.0, .32), (-4.0, 1.12), (-5.55, .36)]
        with g.at(sx * 1.6, 0, 0, 90):
            g.extrude(WOOD, [(y, z + .1) for y, z in o] if sx > 0 else [(y, z + .1) for y, z in o], .12, .01, True)
        a, b = A3(sx * 1.6, -5.5, .40), A3(sx * 1.6, -4.05, 1.12)
        giboshi(g, a[0], a[1] - .02, .3, 1.38, .075, RED, GOLD)
        for k in (.42, .72, .95):
            g.beam(RED, a + (0, 0, k), b + (0, 0, k), .055, .055, bev=0, ends=False)
    railing(g, [(-1.6, -3.94, fz), (-5.22, -3.94, fz), (-5.22, 3.2, fz)], .82, 1.25, solid=False)
    railing(g, [(1.6, -3.94, fz), (5.22, -3.94, fz), (5.22, 3.2, fz)], .82, 1.25, solid=False)
    # 赛钱箱
    with g.at(0, -6.28, 0):
        for sx in (-1, 1):
            g.box(ST, (sx * .72, 0, .07), (.22, .86, .16), bev=.02, skip='z')
        g.box(WOOD, (0, 0, .50), (1.84, .84, .70), bev=.02, skip='zZ')
        framed(g, DARK, 'print:saisen', (-.8, -.42), (.8, -.42), .19, .82, .04, .02, out=.03)
        for sx in (-1, 1):
            g.box(GOLD, (sx * .915, -.415, .5), (.07, .05, .66), bev=.008)
            g.box(GOLD, (sx * .915, .415, .5), (.07, .05, .66), bev=.008)
        g.box(DARK, (0, 0, .72), (1.70, .7, .06), bev=0, skip='z', ao=.6)
        for x, y, w_, d_ in ((0, -.40, 1.92, .10), (0, .40, 1.92, .10), (-.91, 0, .10, .74), (.91, 0, .10, .74)):
            g.box(WOOD, (x, y, .88), (w_, d_, .09), bev=.015)
        for y in np.linspace(-.29, .29, 8):
            g.beam(WOOD, (-.86, y, .84), (.86, y, .84), .034, .05, bev=0, ends=False)
        framed(g, IRON, 'print:pay', (.92, -.34), (.92, -.02), .3, .72, .015, .01, out=.02)
    # 铃与铃绳
    with g.obj('A_bell_rope', (0, -6.78, 2.98), 'turn', (1, 0, 0), 11, 1.1, 'switch'):
        with g.at(0, -6.78, 2.98):
            g.lathe(GOLD, [(0, -.34), (.13, -.30), (.185, -.2), (.185, -.13), (.13, -.04), (.04, 0), (.04, .05)], 12, ang=40)
            g.box('print:plain_dark', (0, 0, -.31), (.25, .04, .05), bev=0)
            t = np.linspace(0, 1, 20)
            twisted(g, np.column_stack([np.zeros(20), np.zeros(20), -.3 - 1.42 * t]), .052, 3, 5, 6., CLOTH)
            for k in (0, 1, 2):
                with g.at(0, 0, -1.62 + .0 * k, 120 * k):
                    g.sheet([CLOTH, WHITE, 'trim:verd'][k], .10, .44, True, .5, (1, 3), .04)
    g.sbox(0, -.28, 12.1, 9.2, -.3, 4.4, tag='haiden')
    g.sbox(0, -5.75, 3.5, 2.0, -.3, 1.4, tag='haiden')
    for sx in (-1, 1):
        g.scyl(sx * 2.3, py, .34, -.3, 3.0, 8, 'pillar')
    return g


def honden():
    """本殿：高床流造，千木五根坚鱼木，正面木阶和铜饰门。"""
    g = Geo(43)
    fz = 1.42
    g.box(ST, (0, 0, .13), (5.6, 5.6, .56), bev=.03, skip='z')
    g.box(ST, (0, .1, .5), (4.9, 4.9, .2), bev=.025, skip='z')
    stage(g, -2.25, 2.25, -1.9, 1.75, fz, .6, 1.1, .35)
    for x in (-1.6, 1.6):
        for y in (-1.15, 1.3):
            g.cyl(WOOD, (x, y, fz), (x, y, 3.95), .13, .125, 10, (False, False))
            with g.at(x, y, fz):
                g.lathe(GOLD, [(.145, 0), (.145, .12), (.133, .13)], 10)
    for y in (-1.15, 1.3):
        for z, h in ((3.42, .16), (3.86, .2)):
            g.beam(WOOD, (-1.95, y, z), (1.95, y, z), .2, h, bev=.012)
    for x in (-1.6, 1.6):
        for z, h in ((3.42, .16), (3.86, .2)):
            g.beam(WOOD, (x, -1.45, z), (x, 1.6, z), .2, h, bev=.012)
    f = lambda a, b, m, z0, z1, **k: framed(g, WOOD, m, a, b, z0, z1, **k)
    f((1.6, -1.05), (1.6, 1.2), WHITE, fz, 3.36, fw=.09, dp=.05, n=(2, 1), bar=.08)
    f((-1.6, 1.2), (-1.6, -1.05), WHITE, fz, 3.36, fw=.09, dp=.05, n=(2, 1), bar=.08)
    f((1.5, 1.3), (-1.5, 1.3), WHITE, fz, 3.36, fw=.09, dp=.05, n=(3, 1), bar=.08)
    for x0, x1 in ((-1.48, -.72), (.72, 1.48)):
        f((x0, -1.15), (x1, -1.15), 'window:lattice', fz, 3.36, fw=.07, dp=.05)
    for x0, x1 in ((-.70, 0), (0, .70)):
        framed(g, RED, RED, (x0, -1.18), (x1, -1.18), fz + .02, 3.3, .07, .03, n=(1, 3), bar=.07)
        for z in (fz + .12, 2.35, 3.2):
            g.box(GOLD, ((x0 + x1) / 2, -1.185, z), (.62, .012, .07), bev=0)
    g.box(GOLD, (0, -1.21, 2.3), (.16, .04, .2), bev=.01)
    for x in (-1.6, 1.6):
        bracket(g, x, -1.15, 3.94, (1, 0), WOOD, .7)
        bracket(g, x, 1.3, 3.94, (1, 0), WOOD, .7)
    zr = 6.42
    with g.at(0, .15, zr):
        gable(g, 2.75, 3.55, 2.5, 2.35, 2.0, c=.28, t=.17, raf=.34, rsz=(.065, .085), ridge=.36, ny=8, lift=.10)
        for x in np.linspace(-1.9, 1.9, 5):          # 坚鱼木
            g.cyl(WOOD, (x, -.62, .46), (x, .62, .46), .085, .085, 8, (False, False))
            for y in (-.62, .62):
                disc(g, GOLD, (x, y, .46), .088, (0, math.copysign(1, y)), 8, .02)
        for x in (-1, 1):                              # 千木
            for d in (-1, 1):
                p0, p1 = A3(x * 2.55, d * -.62, -.34), A3(x * 2.55 + x * .03, d * .72, 1.02)
                g.beam(WOOD, p0, p1, .10, .16, bev=.012)
                g.beam(GOLD, p1 - unit(p1 - p0) * .14, p1 + unit(p1 - p0) * .02, .115, .175, bev=0)
    for x in (-1, 1):                                  # 向拜柱
        g.box(WOOD, (x * 1.55, -2.62, 2.06), (.2, .2, 3.0), bev=.03, skip='zZ')
        g.box(ST, (x * 1.55, -2.62, .56), (.36, .36, .14), bev=.02, skip='z')
    g.beam(WOOD, (-1.95, -2.62, 3.44), (1.95, -2.62, 3.44), .16, .24, bev=.015)
    shimenawa(g, (-1.45, -2.74, 3.3), (1.45, -2.74, 3.3), .12, .10, 14, 4, 3, s=.4)
    for i in range(5):                                 # 木阶
        z = .6 + (fz - .6) * (i + 1) / 5
        g.box(WOOD, (0, -2.95 + .24 * i, z - .04), (1.9, .30, .08), bev=.012)
    for x in (-1, 1):
        with g.at(x * .98, 0, 0, 90):
            g.extrude(WOOD, [(-3.12, .6), (-1.9, .6), (-1.9, fz + .04), (-3.12, .72)], .1, .01, True)
    railing(g, [(-1.0, -1.85, fz), (-2.18, -1.85, fz), (-2.18, 1.68, fz)], .72, 1.1, solid=False)
    railing(g, [(1.0, -1.85, fz), (2.18, -1.85, fz), (2.18, 1.68, fz)], .72, 1.1, solid=False)
    for sx in (-1, 1):                                 # 山墙白壁与叉手
        P = [(sx * 1.63, -1.15, 3.94), (sx * 1.63, 1.3, 3.94), (sx * 1.63, .15, zr - .28)]
        g.poly(WHITE, P if sx > 0 else P[::-1], ao=.8)
        g.beam(WOOD, (sx * 1.66, .1, 3.94), (sx * 1.66, .1, zr - .3), .14, .1, bev=0, ends=False, up=(1, 0, 0))
        g.beam(WOOD, (sx * 1.66, -.62, 4.62), (sx * 1.66, .78, 4.62), .1, .12, bev=0, ends=False)
    for sx in (-1, 1):
        g.put(_lan(1.7, 7), sx * 2.1, -3.55, 0)
    g.sbox(0, 0, 5.7, 5.7, -.3, 5, tag='honden')
    return g


def _lan(h, s):
    from parts import lantern
    return lantern(h, s)


def corridor(L=5.4):
    """币殿：拜殿通本殿的廊子。y 从 0 到 L。"""
    g = Geo(44)
    fz = 1.12
    g.box(ST, (0, L / 2, .1), (3.4, L, .44), bev=.025, skip='zyY')
    stage(g, -1.35, 1.35, 0, L, fz, .32, 1.3, .3)
    ys = np.linspace(.2, L - .2, 4)
    for sx in (-1, 1):
        for y in ys:
            g.box(WOOD, (sx * 1.25, y, 2.2), (.16, .16, 2.2), bev=.015, skip='zZ')
        for a, b in zip(ys[:-1], ys[1:]):
            p, q = ((1.25, a + .08), (1.25, b - .08)) if sx > 0 else ((-1.25, b - .08), (-1.25, a + .08))
            framed(g, WOOD, WHITE, p, q, fz, 1.75, .05, .04)
            framed(g, DARK, 'window:shoji', p, q, 1.75, 3.05, .06, .05, n=(3, 2), bar=.025, b=g.rng.random())
        g.beam(WOOD, (sx * 1.25, -.05, 3.16), (sx * 1.25, L + .05, 3.16), .16, .22, bev=0, ends=False)
    with g.at(0, L / 2, 4.35, 90):
        gable(g, L / 2 + .1, 1.95, 1.95, 1.05, t=.12, raf=.36, ridge=.24, ends=False, ny=5)
    g.sbox(0, L / 2, 3.4, L, -.3, 4, tag='haiden')
    return g


def fence_shrine(g, pts, h=2.0, seed=0):
    """瑞垣：本殿四周的格子木栅，顶上铜檐。"""
    P = np.asarray(pts, float)
    for a, b in zip(P[:-1], P[1:]):
        L = np.linalg.norm(b - a)
        t = unit(b - a)
        ang = math.degrees(math.atan2(t[1], t[0]))
        with g.at(a[0], a[1], a[2], ang):
            g.box(ST, (L / 2, 0, .08), (L, .42, .36), bev=.025, skip='zxX')
            n = max(1, int(round(L / 1.9)))
            for i in range(n + 1):
                x = L * i / n
                g.box(WOOD, (x, 0, .26 + h / 2), (.15, .15, h), bev=.015, skip='zZ')
            for z in (.36, .95, h + .05):
                g.beam(WOOD, (0, 0, z), (L, 0, z), .1, .12, bev=0, ends=False)
            for x in np.arange(.17, L - .08, .18):
                g.beam(DARK, (x, 0, .4), (x, 0, h), .05, .035, bev=0, ends=False, up=(0, 1, 0))
            with g.at(L / 2, 0, h + .44):
                gable(g, L / 2 + .1, .42, .42, .20, t=.05, raf=0, ridge=.10, gegyo=False, ny=2, c=.05, ends=False)
            g.sbox(L / 2, 0, L, .4, -.3, h + .5, tag='fence')


def temizuya():
    """手水舍：四根内倾柱、铜皮顶，石盆上卧一头吐水的铜鲸。"""
    g = Geo(45)
    g.box(ST, (0, 0, .03), (4.4, 3.6, .22), bev=.03, skip='z')
    g.floor([(-2.2, -1.8), (2.2, -1.8), (2.2, 1.8), (-2.2, 1.8)], .14)
    hx, hy = 1.55, 1.15
    for sx in (-1, 1):
        for sy in (-1, 1):
            a, b = A3(sx * (hx + .13), sy * (hy + .1), .3), A3(sx * hx, sy * hy, 2.62)
            g.box(ST, (a[0], a[1], .2), (.42, .42, .2), bev=.03, skip='z')
            g.beam(WOOD, a, b, .19, .19, bev=.03, up=(0, 1, 0))
            g.beam(GOLD, a + (b - a) * .0, a + (b - a) * .06, .205, .205, bev=0, up=(0, 1, 0))
            g.scyl(a[0], a[1], .2, -.2, 2.6, 6, 'pillar')
    for sy in (-1, 1):
        g.beam(WOOD, (-hx - .5, sy * hy, 2.5), (hx + .5, sy * hy, 2.5), .13, .2, bev=.02)
        g.beam(WOOD, (-hx - .7, sy * hy, 2.76), (hx + .7, sy * hy, 2.76), .16, .16, bev=.015)
    for sx in (-1, 1):
        g.beam(WOOD, (sx * hx, -hy - .45, 2.56), (sx * hx, hy + .45, 2.56), .13, .2, bev=.02)
        with g.at(sx * hx, 0, 2.64, 90):
            g.extrude(WOOD, [(-.42, 0), (.42, 0), (.24, .2), (.15, .62), (-.15, .62), (-.24, .2)], .1, .012, True)
        with g.at(sx * (hx + .06), 0, 2.86, 90 * sx):
            g.extrude('trim:navy', whale_shape(.52), .03, .005, True)
    g.beam(WOOD, (-hx - .72, 0, 3.32), (hx + .72, 0, 3.32), .16, .18, bev=.015)
    with g.at(0, 0, 3.72):
        gable(g, 2.6, 2.05, 2.05, 1.08, c=.3, t=.14, raf=.29, ridge=.3, ny=7, lift=.10)
    # 石盆：整块石头掏出水面
    W, Dp, z0, z1 = 2.05, .98, .14, .92
    g.box(ST, (0, 0, .2), (W + .28, Dp + .28, .2), bev=.03, skip='z')
    o = np.array([(-W / 2, -Dp / 2), (W / 2, -Dp / 2), (W / 2, Dp / 2), (-W / 2, Dp / 2)])
    inn = o * [(W - .30) / W, (Dp - .30) / Dp]
    R = lambda p, z: np.column_stack([p, np.full(4, z)])
    k = np.arange(4)
    j = (k + 1) % 4
    rows = [R(o * .97, .28), R(o, .40), R(o, z1 - .03), R(o * .985, z1), R(inn * 1.02, z1), R(inn, z1 - .03), R(inn * .94, z1 - .3)]
    for a, b, ao in zip(rows[:-1], rows[1:], (.8, .95, 1, 1, 1, .7)):
        g.add(ST, np.stack([a[k], a[j], b[j], b[k]], 1), ao=ao)
    g.poly('water', R(inn * .99, z1 - .08), bake=False)
    framed(g, ST, 'print:houken', (-.13, -Dp / 2), (.13, -Dp / 2), .42, .84, .015, .012, out=.02)
    for y in (-.13, .13):                              # 搁勺的竹架
        g.cyl(BAMB, (-W / 2 - .06, y, z1 + .035), (W / 2 - .42, y, z1 + .035), .02, .02, 6)
    for i, x in enumerate(np.linspace(-.86, .28, 6)):
        ladle(g, (x, -.24, z1 + .06), g.rng.uniform(-7, 7))
    # 吐水的铜鲸，趴在盆右端的石头上
    g.rock((1.34, .02, .10), (.44, .52, .74), 77, 1, .35, sink=.1)
    with g.at(1.22, 0, 1.06, -90, tilt=0):
        whale(g, VERD, .92, [(-.48, .22), (-.32, .25), (-.12, .25), (.08, .27), (.24, .38), (.30, .55), (.24, .72)], 24, eye=GOLD, ring=(9, 11), inner=VERD)
    G = np.array([[(.76 - .26 * t, y, 1.27 - .02 * t - .40 * t * t) for y in (-.035, .035)] for t in np.linspace(0, 1, 7)])
    g.grid('water', G, bake=False)
    g.grid('water', G - (.012, 0, 0), flip=True, bake=False)
    with g.at(.5, 0, z1 - .07):
        for r in (.10, .19):
            a = np.linspace(0, 2 * PI, 15)
            g.tube('print:paper', np.column_stack([r * np.cos(a), r * .8 * np.sin(a), np.zeros(15)]), .006, 3, (False, False))
    shimenawa(g, (-hx, -hy - .08, 2.38), (hx, -hy - .08, 2.38), .10, .065, 12, 2, 1, s=.30)
    for i in range(5):
        with g.at(-.9 + .42 * i, hy + .02, 2.38):
            g.sheet([WHITE, 'print:noren1', WHITE, 'trim:navy', WHITE][i], .32, .52, True, .7, (2, 3), .03)
    g.beam(BAMB, (-1.3, hy + .02, 2.39), (1.3, hy + .02, 2.39), .022, .022, bev=0)
    with g.at(-1.92, -1.1, .14, -24):
        g.put(board('print:temizu', 1.0, .52, .72, True, 3, post=.07), 0, 0, 0)
    bucket(g, 1.72, .95, .14, .16, .26)
    tsuri(g, (0, 0, 3.2), 1.25, WARM, 6)
    # 排水沟：一圈卵石
    for i in range(16):
        x = -1.2 + i * .16
        g.rock((x, -.78 - .03 * (i % 2), .13), (.085, .075, .05), 300 + i, 0, 0, sink=.2)
    g.sbox(.1, 0, W + .75, Dp + .3, -.2, 1.5, tag='basin')
    g.spot('temizuya', 'item', '手水舍', (-.5, -1.42, .14), (0, 1))
    g.stand((.35, -1.38, .14), (0, 1), 'stand', 'any')
    return g


def teahouse():
    """鲸见茶屋：藏青瓦、两层檐、外带窗、暖帘门、格子窗，门前红毡缘台和野点伞。"""
    g = Geo(46)
    q = g.rng
    X, Y = 4.0, 2.4
    g.box(ST, (0, 0, .02), (2 * X + .3, 2 * Y + .3, .36), bev=.03, skip='z')
    fz = .20
    # 骨架
    xs = (-4.0, -1.35, 1.35, 4.0)
    for x in xs:
        for y in (-Y, Y):
            g.box(DARK, (x, y, 1.72), (.18, .18, 3.1), bev=.02, skip='zZ')
    for x in (-X, X):
        g.box(DARK, (x, 0, 1.72), (.18, .18, 3.1), bev=.02, skip='zZ')
    for z, h in ((2.42, .16), (3.22, .2)):
        for y in (-Y, Y):
            g.beam(DARK, (-X, y, z), (X, y, z), .15, h, bev=.012, ends=False)
        for x in (-X, X):
            g.beam(DARK, (x, -Y, z), (x, Y, z), .15, h, bev=.012, ends=False)
    # 墙：上段白灰，腰下竖板
    for a, b in (((X, -Y), (X, 0)), ((X, 0), (X, Y)), ((-X, Y), (-X, 0)), ((-X, 0), (-X, -Y)), ((X, Y), (1.35, Y)), ((1.35, Y), (-1.35, Y)), ((-1.35, Y), (-X, Y))):
        a, b = np.array(a, float), np.array(b, float)
        t = unit(b - a)
        n = np.array([t[1], -t[0]])
        a, b = a + t * .08, b - t * .08
        g.quad(WHITE, (*a, 1.12), (*b, 1.12), (*b, 3.2), (*a, 3.2))
        c = (a + b) / 2 + n * .03
        L = np.linalg.norm(b - a)
        R = np.stack([A3(*t, 0), A3(-n[0], -n[1], 0), A3(0, 0, 1)], 1)
        g.box(PLANK, (c[0], c[1], (fz + 1.1) / 2), (.0 + L, .06, 1.1 - fz), bev=0, R=R, skip='zxXY')
        for u in np.arange(.22, L - .1, .44):
            p = a + t * u + n * .075
            g.beam(DARK, (*p, fz), (*p, 1.1), .045, .03, bev=0, ends=False, up=(*n, 0))
        g.beam(DARK, (*(a + n * .05), 1.13), (*(b + n * .05), 1.13), .14, .07, bev=.01, ends=False)
    # 上层白壁
    for y, s in ((-Y, 1), (Y, -1)):
        p = [(-X, y, 2.4), (X, y, 2.4), (X, y, 3.3), (-X, y, 3.3)]
        g.quad(WHITE, *(p if s > 0 else [p[1], p[0], p[3], p[2]]), ao=.9)
    for x in np.linspace(-3.4, 3.4, 6):                 # 上层小格窗
        if abs(x) > .9:
            framed(g, DARK, 'window:shoji', (x - .42, -Y), (x + .42, -Y), 2.62, 3.08, .05, .04, n=(4, 1), bar=.02, b=q.random(), out=.05)
    for sx in (-1, 1):                                  # 山墙
        P = [(sx * X, -Y, 3.3), (sx * X, Y, 3.3), (sx * X, 0, 5.06)]
        g.poly(WHITE, P if sx > 0 else P[::-1], ao=.9)
        for y, z in ((0, 4.9), (-1.2, 4.06), (1.2, 4.06)):
            g.beam(DARK, (sx * (X + .03), y, 3.3), (sx * (X + .03), y, z), .12, .07, bev=0, ends=False, up=(1, 0, 0))
        g.beam(DARK, (sx * (X + .04), -1.5, 3.98), (sx * (X + .04), 1.5, 3.98), .07, .13, bev=0, ends=False)
        disc(g, 'print:crest', (sx * (X + .08), 0, 4.42), .24, (sx, 0), 16, .04)
    with g.at(0, 0, 5.30):
        gable(g, 4.62, 3.05, 3.05, 1.92, c=.12, t=.15, tiles=True, raf=.36, ridge=.30, ny=6)
    # 下檐（正面）
    d0, d1, z0, z1 = -Y - .05, -Y - 1.45, 2.98, 2.46
    m = 5
    for i in range(m):
        a, b = i / m, (i + 1) / m
        ya, yb, za, zb = d0 + (d1 - d0) * a, d0 + (d1 - d0) * b, z0 + (z1 - z0) * a, z0 + (z1 - z0) * b + .03
        g.quad('trim:navy', (-4.3, yb, zb), (4.3, yb, zb), (4.3, ya, za), (-4.3, ya, za))
        g.quad('trim:navy', (-4.3, yb, zb - .045), (4.3, yb, zb - .045), (4.3, yb, zb), (-4.3, yb, zb), ao=.75)
    for x in np.arange(-4.1, 4.2, .38):
        g.tube('trim:navy', [(x, d0, z0 + .03), (x, d1 - .01, z1 + .045)], .05, 5, (False, True))
    g.quad(PLANK, (4.3, d1, z1 - .06), (-4.3, d1, z1 - .06), (-4.3, d0, z0 - .06), (4.3, d0, z0 - .06), ao=.72)
    for x in (-4.3, 4.3):
        p = [(x, d1, z1 - .06), (x, d0, z0 - .06), (x, d0, z0), (x, d1, z1 + .03)]
        g.quad(DARK, *(p if x > 0 else p[::-1]))
    g.box(DARK, (0, d1 - .01, z1 - .03), (8.62, .05, .12), bev=.01)
    rafts(g, np.array([(x, d1 + .03, z1 - .06) for x in np.arange(-4.15, 4.2, .42)]), np.array([(x, d0, z0 - .06) for x in np.arange(-4.15, 4.2, .42)]), .06, .08)
    for x in (-4.05, -1.35, 1.35, 4.05):
        g.box(DARK, (x, -Y - 1.18, 1.32), (.12, .12, 2.36), bev=.015, skip='zZ')
        g.box(ST, (x, -Y - 1.18, .06), (.3, .3, .2), bev=.025, skip='z')
        g.scyl(x, -Y - 1.18, .12, -.2, 2.4, 6, 'pillar')
    g.beam(DARK, (-4.3, -Y - 1.18, 2.42), (4.3, -Y - 1.18, 2.42), .12, .14, bev=.012)
    # 正面左：外带窗
    framed(g, DARK, None, (-3.92, -Y), (-1.43, -Y), 1.02, 2.34, .09, .55)
    g.quad('print:goods', (-3.83, -Y + .55, 1.62), (-1.52, -Y + .55, 1.62), (-1.52, -Y + .55, 2.25), (-3.83, -Y + .55, 2.25), ao=.8)
    g.quad(PALE, (-3.83, -Y + .55, 1.11), (-1.52, -Y + .55, 1.11), (-1.52, -Y + .55, 1.62), (-3.83, -Y + .55, 1.62), ao=.75)
    framed(g, DARK, PLANK, (-3.92, -Y), (-1.43, -Y), fz, 1.02, .07, .03, n=(4, 1), bar=.05)
    g.box(WOOD, (-2.68, -Y - .2, 1.04), (2.66, .52, .07), bev=.015)
    for x in (-3.7, -2.68, -1.66):
        g.beam(DARK, (x, -Y - .02, .78), (x, -Y - .38, .99), .05, .06, bev=0)
    g.box('trim:iron', (-3.28, -Y + .05, 1.19), (.86, .42, .24), bev=.02)      # 烤盘
    for i in range(6):
        with g.at(-3.58 + .12 * i, -Y - .02 + .16 * (i % 2), 1.315):
            g.lathe(GOLD, [(.045, 0), (.05, .02), (.03, .04), (0, .045)], 7, ang=60)
    framed(g, WOOD, 'print:food', (-2.62, -Y - .14), (-1.62, -Y - .14), 1.08, 1.50, .02, .015)
    g.box('window:glass', (-2.12, -Y + .06, 1.30), (1.0, .36, .42), bev=0, skip='yz')
    for sx in (0, 1):                                    # 御神酒大小的茶罐
        with g.at(-1.72 + .0 * sx, -Y - .3 + .16 * sx, 1.075):
            g.lathe([VERD, RED][sx], [(.05, 0), (.055, .02), (.055, .12), (.035, .14), (.035, .16)], 8)
    # 正面中：门与暖帘
    for i, (x0, x1) in enumerate(((-1.24, .02), (-.02, 1.24))):
        framed(g, DARK, 'window:lattice', (x0, -Y - .02 + .05 * i), (x1, -Y - .02 + .05 * i), fz + .03, 2.32, .08, .04, fb=.55, b=.3)
        g.box(GOLD, (x0 + 1.12 if i == 0 else x0 + .14, -Y - .03 + .05 * i, 1.2), (.05, .02, .16), bev=.006)
    g.box(ST, (0, -Y - .28, .12), (2.5, .5, .2), bev=.03, skip='z')
    g.cyl(BAMB, (-1.3, -Y - .16, 2.28), (1.3, -Y - .16, 2.28), .022, .022, 6)
    for i in range(3):
        with g.at(-.80 + .80 * i, -Y - .16, 2.26):
            g.sheet('print:noren%d' % i, .77, 1.0, True, .6, (3, 4), .035)
    # 正面右：格子窗、窗台花箱
    framed(g, DARK, 'window:shoji', (1.5, -Y), (3.85, -Y), 1.02, 2.34, .08, .07, n=(6, 2), bar=.03, b=.2)
    framed(g, DARK, PLANK, (1.5, -Y), (3.85, -Y), fz, 1.02, .07, .03, n=(4, 1), bar=.05)
    g.box(DARK, (2.68, -Y - .1, 1.0), (2.46, .26, .06), bev=.012)
    g.box(WOOD, (2.68, -Y - .17, .82), (1.9, .24, .24), bev=.015)
    for i in range(9):
        a = q.random() * 3
        g.cards('leaf:hyd', [(1.86 + .2 * i, -Y - .18, 1.08)], [(.2 * math.cos(a), .2 * math.sin(a) * .5, 0)], [(0, -.03, .2)], N=[(0, -.6, .8)], sway=(0, .4), two=True)
    # 招牌、灯
    with g.at(0, -Y - 1.30, 2.98, tilt=8):
        g.box(DARK, (0, 0, 0), (2.5, .07, .66), bev=.015)
        g.quad('print:stea', (-1.19, -.04, -.27), (1.19, -.04, -.27), (1.19, -.04, .27), (-1.19, -.04, .27), b=.1)
        for x in (-1.0, 1.0):
            g.beam(IRON, (x, .03, -.1), (x, .5, -.18), .03, .03, bev=0)
    for x in (-3.4, -2.0, 2.0, 3.4):
        g.prop('lantern_red', (x, -Y - 1.26, 2.36), (0, -1))
        g.lamp((x, -Y - 1.26, 2.1), '#FFB27A', 4.5, 'lantern')
    g.lamp((-2.7, -Y + .2, 2.1), WARM, 5, 'indoor')
    with g.at(4.28, -Y - .62, 1.62, 90):
        g.put(board('print:menu', .72, .92, 0, False, 5, legs=False))
    # 山墙侧：空调、电表、管线、雨水管
    ac_box(g, 4.36, .9, 1.5, 90)
    meter(g, 4.16, 1.95, 1.62, 90)
    pipe(g, [(4.16, .52, 1.62), (4.16, .52, 1.2), (4.16, .30, 1.1), (4.16, .30, .2)], .03, WHITE)
    for x in (-4.15, 4.15):
        pipe(g, [(x, 2.66, 3.2), (x, 2.60, 2.95), (x, 2.56, 2.7), (x, 2.56, .16), (x * 1.02, 2.72, .06)], .042, 'trim:iron', 7, [((x, 2.56, 2.2), 0), ((x, 2.56, 1.1), 0)])
    g.box(WHITE, (0, 2.46, 2.0), (.5, .12, .4), bev=.02)                       # 排风罩
    g.box(CONC, (0, 2.56, 2.0), (.44, .1, .34), bev=.02)
    framed(g, DARK, 'window:dirty', (-1.7, Y), (-3.2, Y), 1.3, 2.1, .06, .04, n=(2, 1), b=.6, out=.06)
    framed(g, DARK, PLANK, (3.2, Y + .06), (2.3, Y + .06), fz, 2.2, .08, .04, out=.05)   # 后门
    g.box(GOLD, (2.42, Y + .09, 1.15), (.05, .05, .12), bev=.01)
    for i in range(2):                                                          # 煤气罐
        with g.at(-3.4 + .42 * i, 2.8, 0):
            g.lathe(CONC, [(.16, 0), (.18, .05), (.18, .95), (.13, 1.08), (.06, 1.12), (.06, 1.2)], 10, ang=50)
    g.sbox(0, 0, 8.3, 5.1, -.3, 4.2, tag='teahouse')
    g.sbox(-2.68, -Y - .24, 2.7, .55, -.2, 1.2, tag='teahouse')
    g.sbox(2.68, -Y - .15, 2.5, .3, -.2, 1.2, tag='teahouse')
    g.sbox(4.45, .9, .5, .95, -.2, 2.2, tag='teahouse')
    g.sbox(-3.2, 2.85, 1.0, .5, -.2, 1.3, tag='teahouse')
    g.spot('teahouse', 'shop', '鲸见茶屋', (-2.68, -Y - 1.0, 0), (0, 1))
    g.stand((-2.2, -Y - .95, 0), (0, 1), 'queue', 'student')
    g.stand((-3.2, -Y - 1.75, 0), (.3, 1), 'chat', 'adult')
    return g


def office():
    """社务所：铜顶白壁，授与所大窗口摆满御守，侧边玄关。"""
    g = Geo(47)
    X, Y = 4.5, 2.3
    fz = .34
    g.box(ST, (0, 0, .06), (2 * X + .5, 2 * Y + .5, .56), bev=.03, skip='z')
    xs = (-4.5, -2.7, -.55, 2.35, 4.5)
    for x in xs:
        for y in (-Y, Y):
            g.box(WOOD, (x, y, 1.95), (.18, .18, 3.3), bev=.02, skip='zZ')
    for x in (-X, X):
        g.box(WOOD, (x, 0, 1.95), (.18, .18, 3.3), bev=.02, skip='zZ')
    for z, h in ((2.66, .17), (3.46, .2)):
        for y in (-Y, Y):
            g.beam(WOOD, (-X, y, z), (X, y, z), .15, h, bev=.012, ends=False)
        for x in (-X, X):
            g.beam(WOOD, (x, -Y, z), (x, Y, z), .15, h, bev=.012, ends=False)
    for a, b in (((X, -Y), (X, 0)), ((X, 0), (X, Y)), ((-X, Y), (-X, 0)), ((-X, 0), (-X, -Y))):
        framed(g, WOOD, WHITE, a, b, fz, 2.6, .09, .03)
    for a, b in ((4.5, 2.35), (2.35, -.55), (-.55, -2.7), (-2.7, -4.5)):
        framed(g, WOOD, WHITE, (a, Y), (b, Y), fz, 2.6, .09, .03)
    framed(g, DARK, 'window:shoji', (4.5, -1.75), (4.5, -.5), 1.2, 2.3, .07, .05, n=(3, 2), bar=.025, b=.35, out=.06)
    framed(g, DARK, 'window:glass', (-4.5, 1.75), (-4.5, .5), 1.2, 2.3, .07, .05, n=(2, 1), bar=.03, b=.75, out=.06)
    for y, s in ((-Y, 1), (Y, -1)):
        p = [(-X, y, 2.6), (X, y, 2.6), (X, y, 3.9), (-X, y, 3.9)]
        g.quad(WHITE, *(p if s > 0 else [p[1], p[0], p[3], p[2]]), ao=.88)
    for x in (-X, X):
        p = [(x, -Y, 2.6), (x, Y, 2.6), (x, Y, 3.9), (x, -Y, 3.9)]
        g.quad(WHITE, *(p if x > 0 else [p[1], p[0], p[3], p[2]]), ao=.88)
    # 授与所窗口（大）
    a, b = -.46, 2.26
    framed(g, WOOD, None, (a, -Y), (b, -Y), 1.0, 2.58, .07, 1.1)
    ax, bx = a + .07, b - .07
    g.quad('print:charms', (ax, -Y + 1.1, 1.30), (bx, -Y + 1.1, 1.30), (bx, -Y + 1.1, 2.51), (ax, -Y + 1.1, 2.51), ao=.92)
    g.quad(PALE, (ax, -Y + 1.1, 1.0), (bx, -Y + 1.1, 1.0), (bx, -Y + 1.1, 1.3), (ax, -Y + 1.1, 1.3), ao=.8)
    framed(g, WOOD, PLANK, (a, -Y), (b, -Y), fz, 1.0, .07, .03, n=(5, 1), bar=.05)
    g.box(PALE, (.9, -Y - .16, 1.03), (2.9, .62, .07), bev=.015)
    for i in range(4):                                   # 柜台上的御守木盘
        x = -.05 + i * .62
        with g.at(x, -Y - .2, 1.07, tilt=14):
            g.box(WOOD, (0, 0, .02), (.52, .36, .05), bev=.008, skip='z')
            for k in range(8):
                c = [RED, 'trim:navy', GOLD, VERD, WHITE, CLOTH][(i * 3 + k) % 6]
                g.box(c, (-.19 + (k % 4) * .125, -.09 + (k // 4) * .17, .055), (.07, .11, .018), bev=0, skip='z')
    with g.at(2.12, -Y - .16, 1.07):                     # 小香炉大小的铃和告示牌
        g.lathe(GOLD, [(.05, 0), (.065, .03), (.05, .07), (0, .08)], 8, ang=60)
    framed(g, WOOD, 'print:pay', (1.88, -Y - .40), (2.14, -Y - .40), 1.07, 1.40, .012, .008)
    with g.at(.9, -Y - 1.33, 2.63, tilt=5):                 # 招牌挂在前檐梁外侧，远处也看得见
        g.box(DARK, (0, 0, 0), (1.52, .06, .50), bev=.015)
        g.quad('print:sjuyo', (-.70, -.035, -.21), (.70, -.035, -.21), (.70, -.035, .21), (-.70, -.035, .21), b=.2)
    g.quad('print:maku', (ax, -Y + .02, 2.24), (bx, -Y + .02, 2.24), (bx, -Y + .02, 2.51), (ax, -Y + .02, 2.51), sway=.12, bake=False)
    # 玄关
    for i, (x0, x1) in enumerate(((-2.6, -1.60), (-1.64, -.64))):
        framed(g, DARK, 'window:lattice', (x0, -Y + .05 * i), (x1, -Y + .05 * i), fz + .02, 2.58, .08, .04, fb=.5, ft=.12, b=.4)
        g.box(IRON, (x1 - .12 if i == 0 else x0 + .12, -Y - .012 + .05 * i, 1.35), (.05, .02, .16), bev=.005)
    g.box(ST, (-1.62, -Y - .5, .09), (2.1, .62, .18), bev=.03, skip='z')
    # 右侧格窗与公告
    framed(g, DARK, 'window:shoji', (2.44, -Y), (4.41, -Y), 1.10, 2.58, .10, .06, n=(4, 2), bar=.028, b=.15)
    g.box(WOOD, (3.43, -Y - .08, 1.12), (1.8, .2, .07), bev=.012)
    framed(g, WOOD, PLANK, (2.44, -Y), (4.41, -Y), fz, 1.02, .07, .03, n=(4, 1), bar=.05)
    # 左侧白壁 + 竖牌 + 海报
    framed(g, WOOD, WHITE, (-4.41, -Y), (-2.79, -Y), fz, 2.58, .07, .03)
    g.box(PALE, (-2.7, -Y - .13, 1.72), (.34, .05, 1.0), bev=.012, faces={'y': 'print:soffice'})
    g.quad('print:poster1', (-4.18, -Y + .02, 1.18), (-3.62, -Y + .02, 1.18), (-3.62, -Y + .02, 1.94), (-4.18, -Y + .02, 1.94))
    g.quad('print:poster0', (-3.52, -Y + .02, 1.30), (-3.08, -Y + .02, 1.30), (-3.08, -Y + .02, 1.90), (-3.52, -Y + .02, 1.90))
    # 前披檐
    with g.at(0, -Y - .02, 3.30):
        G = np.array([[(x, -1.5 * t, -.62 * t + .14 * t * t) for t in np.linspace(0, 1, 5)] for x in (-4.85, 4.85)])
        ln = np.linspace(0, 1.6, 5)
        g.grid('roof', G, flip=True, uv=np.stack(np.meshgrid(np.array([-4.85, 4.85]) / 2.4, -ln / 2.4, indexing='ij'), -1))
        g.grid(PLANK, G - (0, 0, .09), ao=.72)
        e = G[:, -1]
        g.quad(VERD, e[0] - (0, 0, .09), e[1] - (0, 0, .09), e[1], e[0])
        for k, x in ((0, -1), (1, 1)):
            g.grid(VERD, np.stack([G[k] - (0, 0, .09), G[k]], 1), su=True, sv=False, flip=x > 0)
        x = np.arange(-4.7, 4.75, .38)
        A, B = np.column_stack([x, np.full(len(x), -1.46), np.full(len(x), -.555)]), np.column_stack([x, np.zeros(len(x)), np.full(len(x), -.11)])
        rafts(g, A, B, .06, .08)
    for x in (-4.5, -.55, 2.35, 4.5):
        g.box(WOOD, (x, -Y - 1.2, 1.42), (.13, .13, 2.68), bev=.015, skip='zZ')
        g.box(ST, (x, -Y - 1.2, .06), (.32, .32, .2), bev=.025, skip='z')
        g.scyl(x, -Y - 1.2, .13, -.2, 2.6, 6, 'pillar')
    g.beam(WOOD, (-4.8, -Y - 1.2, 2.72), (4.8, -Y - 1.2, 2.72), .13, .16, bev=.012)
    for x in (-3.5, -1.6, 3.4):
        tsuri(g, (x, -Y - 1.2, 2.62), 1.2, WARM, 5)
    g.lamp((.9, -Y + .4, 2.3), WARM, 5, 'indoor')
    # 主屋顶
    with g.at(0, 0, 3.78):
        irimoya(g, 5.5, 3.3, 3.9, 2.15, X + .1, Y + .1, .4, .22, .43, .34, .16, 1)
    # 杂物：伞架、扫帚、消防桶、空调、电表、雨水管、旧符箱
    with g.at(-4.1, -Y - .75, 0):
        g.box(DARK, (0, 0, .3), (.5, .28, .06), bev=.01)
        for sx in (-1, 1):
            g.box(DARK, (sx * .22, 0, .3), (.05, .26, .6), bev=.008, skip='z')
        for k, c in enumerate((CLOTH, 'trim:navy', WHITE)):
            g.cyl(c, (-.13 + .13 * k, 0, .06), (-.10 + .13 * k, .02, .84), .03, .014, 6)
    broom(g, (4.72, -.9, 0), (4.74, -.62, 1.62))
    broom(g, (4.74, -.45, 0), (4.72, -.30, 1.5), .1)
    ac_box(g, 4.78, 1.0, .5, 90)
    meter(g, -4.66, -.9, 1.75, -90)
    for x in (-4.72, 4.72):
        pipe(g, [(x, 2.95, 3.5), (x, 2.7, 3.2), (x, 2.45, 3.0), (x, 2.45, .3), (x * 1.02, 2.62, .16)], .042, VERD, 7, [((x, 2.45, 2.3), 0), ((x, 2.45, 1.2), 0)])
    for k in range(5):
        bucket(g, 3.0 + .36 * (k % 3) + .18 * (k // 3), -Y - .62, 0 + .27 * (k // 3), .15, .25, RED, None if k > 2 else 'water')
    g.sbox(0, 0, 9.5, 5.1, -.3, 4.2, tag='office')
    g.sbox(.9, -Y - .3, 3.0, .6, -.2, 1.3, tag='office')
    g.sbox(3.35, -Y - .55, 1.2, .5, -.2, .9, tag='office')
    g.sbox(-4.1, -Y - .75, .6, .35, -.2, .9, tag='office')
    g.sbox(4.9, .3, .5, 2.6, -.2, 1.6, tag='office')
    g.spot('juyosho', 'shop', '授与所', (.9, -Y - 1.0, 0), (0, 1))
    g.stand((.35, -Y - 1.05, 0), (0, 1), 'queue', 'student')
    g.stand((1.6, -Y - 1.75, 0), (-.2, 1), 'chat', 'adult')
    return g


def kiosk():
    """神签处：小亭，抽屉柜、签筒、告示。"""
    g = Geo(48)
    g.box(ST, (0, 0, .02), (3.0, 2.3, .24), bev=.03, skip='z')
    g.floor([(-1.5, -1.15), (1.5, -1.15), (1.5, 1.15), (-1.5, 1.15)], .14)
    for sx in (-1, 1):
        for y in (-.78, .72):
            g.box(RED, (sx * 1.18, y, 1.38), (.14, .14, 2.5), bev=.018, skip='zZ')
            g.box(IRON, (sx * 1.18, y, .24), (.16, .16, .22), bev=0, skip='zZ')
    for y in (-.78, .72):
        g.beam(RED, (-1.5, y, 2.56), (1.5, y, 2.56), .12, .17, bev=.015)
    for sx in (-1, 1):
        g.beam(RED, (sx * 1.18, -1.08, 2.44), (sx * 1.18, 1.0, 2.44), .11, .15, bev=.012)
        P = [(sx * 1.18, -.78, 2.6), (sx * 1.18, .72, 2.6), (sx * 1.18, 0, 3.16)]
        g.poly(WHITE, P if sx > 0 else P[::-1], ao=.85)
        framed(g, WOOD, WHITE, *(((1.18, -.12), (1.18, .68)) if sx > 0 else ((-1.18, .68), (-1.18, -.12))), .14, 2.36, .06, .03)
    framed(g, WOOD, WHITE, (1.12, .74), (-1.12, .74), .14, 2.44, .07, .03)
    # 签柜
    g.box(WOOD, (0, .34, 1.12), (2.1, .62, 1.96), bev=.02, skip='z')
    framed(g, DARK, 'print:drawers', (-.98, .03), (.98, .03), .66, 2.02, .03, .02, out=.035)
    g.box(WOOD, (0, -.12, .56), (2.2, .66, .08), bev=.015)
    g.box(PLANK, (0, -.05, .33), (2.0, .44, .4), bev=0, skip='zZ')
    with g.at(-.62, -.2, .60):                              # 签筒
        g.lathe(DARK, [(.12, 0), (.12, .34), (.10, .36), (.02, .36)], 6, True)
        g.box(GOLD, (0, 0, .2), (.215, .19, .05), bev=0)
        with g.at(.34, .02, .1, 20, tilt=80):
            g.lathe(RED, [(.085, -.16), (.085, .16), (.02, .165)], 6, True)
    g.box(PALE, (.62, -.22, .68), (.5, .3, .16), bev=.012)
    g.box('print:plain_dark', (.62, -.22, .762), (.16, .03, .01), bev=0)
    with g.at(1.36, -.96, 0, -14):
        g.put(board('print:somikuji', .56, .66, .78, True, 7, post=.06))
    with g.at(0, 0, 3.32):
        gable(g, 1.85, 1.62, 1.45, .98, .88, c=.24, t=.11, raf=.28, ridge=.24, ny=6, lift=.08)
    tsuri(g, (0, -.55, 2.5), 1.15, WARM, 4.5)
    shimenawa(g, (-1.1, -.9, 2.42), (1.1, -.9, 2.42), .08, .05, 10, 3, 2, s=.26)
    g.sbox(0, .22, 2.7, 1.3, -.2, 2.8, tag='kiosk')
    for sx in (-1, 1):
        g.scyl(sx * 1.18, -.78, .14, -.2, 2.6, 6, 'pillar')
    g.spot('omikuji', 'shop', '神签处', (0, -.98, .14), (0, 1))
    return g


def fuda_box():
    """古札纳所：还旧御守的木箱。"""
    g = Geo(49)
    g.box(ST, (0, 0, .03), (1.5, 1.1, .2), bev=.025, skip='z')
    g.box(WOOD, (0, 0, .72), (1.2, .8, 1.2), bev=.02, skip='z')
    framed(g, DARK, 'print:plain_dark', (-.42, -.4), (.42, -.4), .92, 1.16, .04, .03, out=.04)
    framed(g, DARK, PLANK, (-.52, -.4), (.52, -.4), .18, .86, .05, .02, n=(3, 1), bar=.04, out=.03)
    with g.at(0, 0, 1.72):
        gable(g, .86, .72, .72, .42, t=.07, raf=.22, rsz=(.04, .05), ridge=.14, ny=4)
    g.sbox(0, 0, 1.4, 1.0, -.2, 1.8, tag='box')
    return g


HUT_DOOR = -1.14                # 小屋门中线
HUT_STEPS = ((1.16, 1.36, .012), (.72, 1.31, -.010), (.40, 1.26, 0.))      # 三级石阶：离墙多远、多宽、左右错一点


def hut():
    """第零基站：水泥小屋，铁门，墙上终端亮着绿光标；一角正化成方块。"""
    g = Geo(50)
    q = g.rng
    X, Y, H = 2.1, 1.7, 2.95
    vx = .24                                             # 方块边长
    g.box(CONC, (0, 0, .02), (2 * X + .6, 2 * Y + .6, .24), bev=.03, skip='z')
    # 墙：正面右上角被啃掉，留出方块状缺口（终端雨罩以下保留）
    nx, ny, nz = 6, 6, 6
    def missing(i, j, k):                                # 离右前上角越近越缺
        d = i + j + k
        if j < 2 and i > 2 and k > 2:
            return False
        return d < 5 or (d < 7 and (i * 7 + j * 13 + k * 5) % 3 == 0)
    xc, yc, zc = X - nx * vx, -Y + ny * vx, H - nz * vx
    g.poly('print:hut', [(-X, -Y, .14), (X, -Y, .14), (X, -Y, zc), (xc, -Y, zc), (xc, -Y, H), (-X, -Y, H)])
    g.quad('print:hut', (-X, Y, .14), (-X, -Y, .14), (-X, -Y, H), (-X, Y, H))
    g.poly('print:hut', [(X, -Y, .14), (X, Y, .14), (X, Y, H), (X, yc, H), (X, yc, zc), (X, -Y, zc)])
    g.quad(CONC, (X, Y, .14), (-X, Y, .14), (-X, Y, H), (X, Y, H))
    inb = lambda i, j, k: 0 <= i < nx and 0 <= j < ny and 0 <= k < nz
    solid = lambda i, j, k: inb(i, j, k) and not missing(i, j, k)
    F, G_ = [], []
    h = vx / 2
    for i in range(nx):
        for j in range(ny):
            for k in range(nz):
                c = A3(X - (i + .5) * vx, -Y + (j + .5) * vx, H - (k + .5) * vx)
                for ax, s, (di, dj, dk) in ((0, 1, (-1, 0, 0)), (1, -1, (0, -1, 0)), (2, 1, (0, 0, -1)), (0, -1, (1, 0, 0)), (1, 1, (0, 1, 0)), (2, -1, (0, 0, 1))):
                    n = (i + di, j + dj, k + dk)
                    deep = n[0] >= nx or n[1] >= ny or n[2] >= nz
                    if solid(i, j, k):
                        if solid(*n) or deep:
                            continue
                        sg = s                            # 实心格朝空处的面
                    elif deep:
                        sg = -s                           # 空格挨着块外：补里墙，朝空格这边
                    else:
                        continue
                    a, b = [(1, 2), (2, 0), (0, 1)][ax]
                    v = []
                    for u, w in ((-h, -h), (h, -h), (h, h), (-h, h)):
                        p = c.copy()
                        p[ax] += s * h
                        p[a] += u
                        p[b] += w
                        v.append(p)
                    v = np.array(v if sg > 0 else v[::-1])
                    outer = n[0] < 0 or n[1] < 0 or n[2] < 0
                    (F if outer or q.random() < .62 else G_).append(v)
    g.add(CONC, np.array(F), ao=.92)
    g.add('glow:crack', np.array(G_), bake=False)
    # 屋檐板（缺角处不盖）
    for (x0, x1, y0, y1) in ((-X - .28, xc, -Y - .28, Y + .28), (xc, X + .28, yc, Y + .28)):
        g.box(CONC, ((x0 + x1) / 2, (y0 + y1) / 2, H + .09), (x1 - x0, y1 - y0, .2), bev=.02, faces={'Z': 'moss'})
    # 散开的方块：越远越小
    with g.obj('A_relay_bits', (X - .4, -Y + .4, H + .2), 'turn', (0, 0, 1), 360, 40, 'loop'):
        for i in range(19):
            a, r = i * 2.4 + q.random(), q.uniform(.30, .75) * (1 + .05 * i)
            z = H - .05 + i * .15
            s = .22 * (1 - i / 24)
            g.box(CONC if i % 3 else 'glow:led', (X - .4 + r * math.cos(a), -Y + .4 + r * math.sin(a), z), (s, s, s), bev=0, bake=False)
    # 铁门
    u = .34                                              # 门槛在三级石阶顶上
    framed(g, IRON, 'print:door', (-1.66, -Y), (-.62, -Y), .14 + u, 2.24 + u, .07, .05, out=.08)
    g.cyl(IRON, (-.80, -Y - .05, 1.12 + u), (-.80, -Y + .05, 1.12 + u), .035, .035, 8)
    g.box(IRON, (-.86, -Y - .06, 1.12 + u), (.16, .025, .03), bev=0)
    for z in (.5 + u, 1.9 + u):
        g.cyl(IRON, (-1.64, -Y - .03, z), (-1.64, -Y - .03, z + .16), .022, .022, 6)
    g.box(CONC, (-1.14, -Y - .16, 2.40 + u), (1.4, .36, .08), bev=.015)
    with g.at(-1.14, -Y - .10, 2.29 + u):
        g.box('glow:bulb', (0, 0, -.05), (.22, .1, .07), bev=.01, bake=False)
    g.lamp((-1.14, -Y - .3, 2.1 + u), GREEN, 3.5, 'neon')
    for (f, w, dx), z0, z1 in zip(HUT_STEPS, (-.10, .15, .31), (.16, .32, .48)):      # 石阶三级，最下一级宽，站得住人
        g.box(ST, (HUT_DOOR + dx, -Y + (.02 - f) / 2, (z0 + z1) / 2), (w, f + .02, z1 - z0), bev=.022, skip='zY')
    # 刷卡器：面板、雨檐、刷卡槽、状态灯、走线
    rx, rz = -.44, 1.83
    g.box(IRON, (rx, -Y - .03, rz), (.15, .062, .212), bev=.009, skip='Y', faces={'y': 'print:reader'})
    g.box(CONC, (rx, -Y - .05, rz + .125), (.20, .11, .022), bev=0)
    g.box('print:plain_dark', (rx + .078, -Y - .034, rz - .02), (.010, .026, .13), bev=0)
    g.box('glow:led', (rx, -Y - .0625, rz + .078), (.088, .006, .011), bev=0, bake=False)
    g.tube(IRON, [(rx, -Y - .018, rz + .13), (rx, -Y - .018, H)], .011, 5, (False, False))
    # 终端：遮雨罩、机柜、屏幕、键盘、听筒
    tx = .62
    g.box(IRON, (tx, -Y - .12, 1.42), (1.12, .26, 1.02), bev=.025, skip='Y')
    framed(g, 'trim:rust', 'glow:screen', (tx - .50, -Y - .25), (tx + .34, -Y - .25), 1.20, 1.86, .035, .03, out=.04)
    g.box(CONC, (tx, -Y - .22, 1.99), (1.26, .5, .05), bev=.012)
    for sx in (-1, 1):
        g.beam(IRON, (tx + sx * .55, -Y, 1.8), (tx + sx * .55, -Y - .42, 1.98), .03, .03, bev=0)
    with g.at(tx - .08, -Y - .36, 1.04, tilt=16):
        g.box(IRON, (0, 0, 0), (.80, .34, .05), bev=.01)
        for r in range(4):
            for c in range(10 - r % 2):
                g.box(CONC, (-.335 + c * .074 + .02 * (r % 2), -.115 + r * .072, .034), (.056, .054, .02), bev=0, skip='z')
    for i, m in enumerate(('glow:led', 'glow:bulb', 'glow:led')):
        g.box(m, (tx + .45, -Y - .256, 1.78 - i * .09), (.045, .02, .045), bev=0, bake=False)
    g.box(IRON, (tx + .45, -Y - .28, 1.36), (.14, .08, .34), bev=.015)                          # 听筒座
    g.tube(RED, [(tx + .45, -Y - .33, 1.24), (tx + .45, -Y - .375, 1.28), (tx + .45, -Y - .375, 1.46), (tx + .45, -Y - .33, 1.50)], [.036, .026, .026, .036], 7)
    t = np.linspace(0, 1, 40)
    g.tube(IRON, np.column_stack([tx + .45 + .022 * np.cos(t * 75) - .05 * np.sin(PI * t), -Y - .34 + .022 * np.sin(t * 75), 1.22 - .42 * np.sin(PI * t) ** .8 + .0 * t]), .007, 3)
    with g.obj('A_relay_cursor', (tx - .108, -Y - .262, 1.292), 'slide', (0, 1, 0), .03, 1.0, 'loop'):
        g.box('glow:cursor', (tx - .108, -Y - .262, 1.292), (.030, .008, .046), bev=0, bake=False)
    g.lamp((tx, -Y - .55, 1.5), GREEN, 5.5, 'neon')
    # 门边告示、壁画、破窗
    g.box(IRON, (1.62, -Y - .02, 1.22), (.56, .03, .42), bev=0, faces={'y': 'print:warn'})
    g.quad('print:rnote', (-.50, -Y - .01, 1.28), (-.24, -Y - .01, 1.30), (-.245, -Y - .01, 1.64), (-.505, -Y - .01, 1.62))
    g.quad('print:mural', (-X - .008, 1.35, .75), (-X - .008, -1.35, .75), (-X - .008, -1.35, 2.10), (-X - .008, 1.35, 2.10))
    framed(g, IRON, 'window:dirty', (X, .05), (X, 1.25), 1.48, 2.2, .05, .05, n=(3, 1), bar=.03, b=.99, out=.06)
    for k, a in ((1.64, 6), (1.98, -9)):
        with g.at(X + .085, .65, k, 90, roll=a):
            g.box(WOOD, (0, 0, 0), (1.34, .03, .16), bev=0)
    # 换气扇
    with g.at(X, .62, .98, 90):
        g.box(IRON, (0, 0, 0), (.62, .14, .62), bev=.015, skip='Yy')
        g.quad('print:plain_dark', (-.29, .06, -.29), (.29, .06, -.29), (.29, .06, .29), (-.29, .06, .29), ao=.7)
        with g.obj('A_relay_fan', (0, 0, 0), 'turn', (0, -1, 0), 360, 7.0, 'loop'):
            g.cyl(IRON, (0, -.03, 0), (0, .03, 0), .06, .06, 8)
            for k in range(4):
                a = k * PI / 2 + .3
                r, u = A3(math.cos(a), 0, math.sin(a)), A3(-math.sin(a), 0, math.cos(a))
                v = np.array([r * .05 - u * .05 + (0, -.02, 0), r * .26 - u * .10 + (0, -.035, 0), r * .26 + u * .10 + (0, .035, 0), r * .05 + u * .05 + (0, .02, 0)])
                for w in (v, v[::-1]):
                    g.add('trim:rust', w[None])
        for k in np.linspace(-.2, .2, 4):
            g.beam(IRON, (-.3, -.07, k), (.3, -.07, k), .012, .012, bev=0, ends=False)
    # 裂缝里的绿光（往左上爬）
    for pts in (((-X - .012, -.4, .2), (-X - .012, -.55, .5), (-X - .012, -.42, .72)),):
        g.tube('glow:crack', pts, [.02, .012, .003], 4, bake=False)
    c = [(xc + .05, -Y - .006, 2.36), (xc - .2, -Y - .006, 2.52), (xc - .34, -Y - .006, 2.38), (xc - .72, -Y - .006, 2.60)]
    g.tube('glow:crack', c, [.018, .012, .010, .002], 4, bake=False)
    # 管线、电箱、油桶
    pipe(g, [(X + .06, 1.5, 2.9), (X + .06, 1.5, .5), (X + .06, 1.5, .16)], .05, RUST)
    pipe(g, [(-X - .06, 1.5, .3), (-X - .06, 1.5, 3.1), (-X + .3, 1.5, 3.25)], .035, IRON)
    g.box(CONC, (X + .55, 1.1, .52), (.7, .9, .9), bev=.03, skip='z')
    g.quad('print:warn', (X + .905, .82, .5), (X + .905, 1.38, .5), (X + .905, 1.38, .86), (X + .905, .82, .86))
    for x, y, r in ((X + .55, -.55, 0), (X + .95, .12, 40)):
        with g.at(x, y, .1, r):
            g.lathe(RUST, [(.27, 0), (.285, .03), (.27, .06), (.27, .28), (.285, .3), (.27, .32), (.27, .56), (.285, .58), (.285, .82), (.25, .82), (.25, .79), (0, .79)], 11, ang=20)
    g.sbox(0, 0, 2 * X + .1, 2 * Y + .1, -.3, 3.2, tag='hut')
    g.sbox(.62, -Y - .2, 1.2, .55, -.2, 2.1, tag='hut')
    g.sbox(X + .62, .3, 1.2, 2.7, -.2, 1.2, tag='hut')
    g.spot('relay', 'phone', '第零基站 · 旧终端', (tx, -Y - 1.05, .0), (0, 1))
    return g


def tower(H=15.0):
    """旧中继天线塔：四腿格构，红白相间，锈；中段平台、两只碟形天线、顶灯。"""
    g = Geo(51)
    q = g.rng
    zs = np.array([0, 2.1, 4.1, 6.0, 7.8, 9.4, 10.9, 12.3, 13.6])
    w = lambda z: 1.30 * (1 - z / H) ** .85 + .24
    C = lambda i, z: A3([-1, 1, 1, -1][i % 4] * w(z), [-1, -1, 1, 1][i % 4] * w(z), z)
    for i in range(4):
        g.box(CONC, (*C(i, 0)[:2], .08), (.62, .62, .4), bev=.04, skip='z')
        g.box(IRON, (*C(i, 0)[:2], .30), (.34, .34, .04), bev=0)
    for k in range(len(zs) - 1):
        a, b = zs[k], zs[k + 1]
        m = RUST if k % 2 == 0 else WHITE
        for i in range(4):
            up = unit(A3(*(C(i, a)[:2]), 0))
            g.beam(m, C(i, a) + (0, 0, .2 if k == 0 else 0), C(i, b), .105 - .004 * k, .105 - .004 * k, bev=0, ends=False, up=up)
            j = i + 1
            g.beam(m, C(i, b), C(j, b), .06, .06, bev=0, ends=False)
            if not (k == 1 and i == 2):                    # 缺一根斜撑
                g.beam(m, C(i, a), C(j, b), .042, .042, bev=0, ends=False)
            g.beam(m, C(j, a), C(i, b), .042, .042, bev=0, ends=False)
    # 梯子
    for sx in (-.18, .18):
        g.beam(IRON, (sx, -w(.2) - .06, .2), (sx, -w(9.3) - .06, 9.3), .03, .03, bev=0, ends=False)
    for z in np.arange(.4, 9.2, .34):
        g.beam(IRON, (-.18, -w(z) - .06, z), (.18, -w(z) - .06, z), .022, .022, bev=0, ends=False)
    # 平台
    z = 9.4
    r = w(z) + .52
    planks(g, -r, r, -r, r, z + .05, 'x', RUST, .3)
    g.quad(IRON, (-r, r, z), (r, r, z), (r, -r, z), (-r, -r, z), ao=.6)
    P = [(-r, -r), (r, -r), (r, r), (-r, r)]
    for i in range(4):
        a, b = P[i], P[(i + 1) % 4]
        g.beam(IRON, (*a, z + .02), (*b, z + .02), .05, .09, bev=0)
        for h in (.5, .95):
            g.beam(IRON, (*a, z + h), (*b, z + h), .028, .028, bev=0, ends=False)
        for t in (0, .5):
            p = np.array(a) + (np.array(b) - a) * t
            g.beam(IRON, (*p, z), (*p, z + .97), .035, .035, bev=0, ends=False)
    # 碟形天线
    for (x, y, z, rot, tilt, R) in ((-.4, -.95, 10.6, -28, -12, .95), (.75, -.2, 8.3, 52, 8, .68), (.35, .55, 12.2, 170, -4, .5)):
        with g.at(x, y, z, rot, tilt=90 + tilt):
            pr = [(0, 0), (R * .3, R * .035), (R * .6, R * .13), (R * .85, R * .27), (R, R * .38)]
            g.lathe(WHITE, pr, 16, ang=60)
            g.lathe(CONC, [(p_, b + .02) for p_, b in pr], 16, ang=60, ao=.9)
            g.cyl(IRON, (0, 0, .02), (0, 0, R * .62), .02, .02, 5)
            with g.at(0, 0, R * .62):
                g.lathe(RED, [(.0, 0), (.06, .01), (.06, .08), (0, .1)], 8)
            for k in range(3):
                a = k * 2.094
                g.beam(IRON, (R * .9 * math.cos(a), R * .9 * math.sin(a), R * .33), (0, 0, R * .62), .018, .018, bev=0, ends=False)
            g.beam(IRON, (0, 0, 0), (0, 0, -.5), .07, .07, bev=0)
    for k in range(3):                                     # 板状天线
        a = k * 2.094 + .5
        d = A3(math.cos(a), math.sin(a), 0)
        g.box(WHITE, d * .52 + (0, 0, 13.0), (.13, .22, 1.3), bev=.02, R=np.stack([d, np.cross([0, 0, 1.], d), [0, 0, 1.]], 1))
        g.beam(IRON, A3(0, 0, 13.3), d * .5 + (0, 0, 13.3), .04, .04, bev=0, ends=False)
    g.cyl(RUST, (0, 0, 13.4), (0, 0, H), .055, .03, 7)
    for i in range(4):
        g.beam(RUST, C(i, 13.6), (0, 0, 14.1), .04, .04, bev=0, ends=False)
    with g.at(0, 0, H):
        g.lathe(IRON, [(.05, 0), (.09, .02), (.09, .06)], 8)
        g.lathe('glow:red', [(.075, .06), (.085, .12), (.06, .2), (0, .23)], 8, ang=60, bake=False)
    g.lamp((0, 0, H + .15), '#FF6A5A', 5, 'neon')
    # 垂下来的旧线缆
    cable(g, (-.5, -.5, 10.2), (-1.35, -1.6, 3.2), .2, .018, 9)
    g.sbox(0, 0, 3.0, 3.0, -.3, 4, tag='tower')
    return g
