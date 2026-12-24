"""公园区（二）：游乐场、流动咖啡车、公厕、健身区、饮水台、野餐草坪、西门、围墙和小道具。"""
import math
import numpy as np

import bits
import ground as gr
import plan as pl
from ground import H, along, length, wall
from kit import A, PI, TAU, Part, arc, inset, norm, rad, rrect, rx, ry, rz

YZ = A([[0, 0, 1.], [1, 0, 0], [0, 1, 0]])       # 把 (y, z) 轮廓沿 X 拉伸
FLAT = rx(PI / 2)                                 # 把 (x, z) 轮廓沿 -Y 方向拉伸
G0 = pl.G0


# ---------------------------------------------------------------- 游乐场
def net_pyramid(W, x, y):
    P = Part(); h = 4.35; R = 3.35; n = 8; P.lathe([(.24, 0), (.24, .06), (.11, .12), (.085, .2)], 'paint.navy', 12, ang=30); P.cyl((0, 0, .1), .075, h, 'paint.white', 10, bev=0, cap=''); P.ball((0, 0, h + .16), .17, 'paint.coral', 12, 8); P.ball((0, 0, h - .06), .12, 'paint.navy', 10, 6)
    an = arc(R, 0, TAU, n)[:-1]; top = A([0, 0, h - .1]); ft = np.c_[an, np.full(n, .10)]
    for i, q in enumerate(ft): P.lathe([(.17, 0), (.17, .06), (.08, .13), (.001, .15)], 'paint.lemon' if i % 2 else 'paint.sky', 10, (q[0], q[1], 0), ang=30); P.tube([q, top], .021, 'paint.coral', 5, caps=False)
    for k, t in enumerate((.13, .27, .41, .55, .69, .83)):
        r = [ft[i] + (top - ft[i]) * t for i in range(n)]
        for i in range(n): a, b = r[i], r[(i + 1) % n]; m = (a + b) / 2 - A([0, 0, .05 * (1 - t)]); P.tube([a, m, b], .015, 'paint.sky' if k % 2 else 'paint.lemon', 4, caps=False)
        if k < 5:
            for i in range(n): a, b = r[i], r[(i + 1) % n]; t2 = (.27, .41, .55, .69, .83)[k]; c, d = ft[i] + (top - ft[i]) * t2, ft[(i + 1) % n] + (top - ft[(i + 1) % n]) * t2; P.tube([(a + b) / 2 - A([0, 0, .05 * (1 - t)]), (c + d) / 2 - A([0, 0, .05 * (1 - t2)])], .013, 'paint.white', 4, caps=False)
        for q in r: P.ball(q, .034, 'paint.navy', 6, 4)
    W.add(P, x, y, G0, tag='游乐场'); W.col.lathe([(R + .1, G0), (R * .62, G0 + 1.5), (.1, G0 + h)], 'paint.white', 8, (x, y, 0))


def tower_slide(W, x, y):
    """小灯塔滑梯：白塔身、蓝屋顶，一面爬梯、一面滑梯、一面攀爬墙。"""
    P = Part(); zp = 1.62; s = .92
    for a in (-1, 1):
        for b in (-1, 1): P.cyl((a * s, b * s, 0), .07, 3.15, 'paint.white', 10, bev=0, cap=''); P.lathe([(.12, 0), (.12, .05), (.065, .095)], 'paint.navy', 10, (a * s, b * s, 0), ang=30); W.ccyl((x + a * s, y + b * s, G0), .10, 3, 6)
    P.box((0, 0, zp - .12), (2.06, 2.06, .12), 'paint.sky', .02, top='wood.honey'); W.cbox((x, y, G0 + zp - .2), (2.06, 2.06, .2))
    # 八角小屋顶
    L = Part(); L.lathe([(1.62, 3.02), (1.62, 3.10), (1.05, 3.62), (.62, 3.86), (.34, 3.93)], 'paint.blue', 8, ang=5); L.lathe([(1.62, 3.02), (.001, 3.36)], 'paint.pale', 8, ang=5, flip=True); L.lathe([(.36, 3.80), (.36, 4.22)], 'paint.white', 8, ang=5); L.lathe([(.365, 3.92), (.365, 4.12)], 'lamp.lwarm', 8, ang=5); L.lathe([(.30, 4.20), (.50, 4.20), (.50, 4.26), (.05, 4.62), (.001, 4.62)], 'paint.coral', 8, ang=5); P.add(L.tf(rz(PI / 8))); P.ball((0, 0, 4.68), .08, 'paint.yellow', 8, 5)
    # 护板：北面圆洞窗，西面攀爬墙，南面滑梯，东面爬梯
    o = rrect(1.68, .86, .10, 3); hole = arc(.26, 0, TAU, 16)[:-1]; P.prism(o, .06, 'paint.lemon', .012, M=FLAT, t=(0, s + .03, zp + .47), holes=[hole]); P.lathe([(.26, -.04), (.31, -.04), (.31, .04), (.26, .04), (.26, -.04)], 'paint.coral', 16, (0, s, zp + .47), R=rx(PI / 2), ang=30)
    P.prism(rrect(1.70, 1.60, .08, 2), .07, 'paint.mint', .014, M=YZ @ np.diag([1, 1, 1]), t=(-s - .07, 0, zp - .82)); g = np.random.default_rng(3)
    for i in range(13): P.ball((-s - .10, -.62 + .41 * (i % 4) + .12 * (i // 4 % 2) + g.uniform(-.04, .04), .24 + .38 * (i // 4) + g.uniform(-.05, .05)), .07, ('paint.coral', 'paint.sky', 'paint.yellow', 'paint.violet')[i * 3 % 4], 7, 4, (.6, 1.1, .9))
    P.prism(rrect(1.68, .80, .10, 3), .06, 'paint.sky', .012, M=YZ, t=(-s - .03, 0, zp + .44)) if True else None
    for b in (-1, 1): P.prism(rrect(.50, .80, .10, 3), .06, 'paint.pink', .012, M=YZ, t=(s - .03, b * .60, zp + .44)); P.prism(rrect(.48, .80, .10, 3), .06, 'paint.mint', .012, M=FLAT, t=(b * .60, -s + .03, zp + .44))
    # 爬梯（东）
    for b in (-1, 1): P.tube([(s + .08, b * .31, zp + .9), (s + .14, b * .31, zp + .75), (s + .18, b * .31, zp), (s + .92, b * .31, .0)], .026, 'paint.coral', 7)
    for i in range(7): t = (i + 1) / 8; P.box((s + .92 - .74 * t, 0, zp * t), (.17, .62, .035), 'wood.honey', .008, mid=True)
    W.cquad((x + s + 1.0, y - .36, G0), (x + s + 1.0, y + .36, G0), (x + s + .1, y + .36, G0 + zp), (x + s + .1, y - .36, G0 + zp))
    # 滑梯（南）
    t = np.linspace(0, 1, 12); yy = -s - .02 - 3.0 * t; zz = np.interp(t, [0, .10, .80, .92, 1], [zp, zp - .06, .34, .24, .22]); c = np.stack([np.zeros(12), yy, zz], 1); w = .29
    P.sweep(c, [(-w, 0), (w, 0), (w + .02, .20), (w + .055, .20), (w + .05, -.045), (-w - .05, -.045), (-w - .055, .20), (-w - .02, .20)][::1], 'paint.yellow', mats=['paint.yellow!', 'paint.yellow', 'paint.coral', 'paint.yellow', 'paint.yellow', 'paint.yellow', 'paint.coral', 'paint.yellow'], caps=False) if False else None
    prof = [(w + .06, -.05), (w + .06, .21), (w + .02, .21), (w, .0), (-w, .0), (-w - .02, .21), (-w - .06, .21), (-w - .06, -.05)]; P.sweep(c, prof, 'paint.yellow', mats=['paint.yellow', 'paint.coral', 'paint.yellow', 'paint.yellow!', 'paint.yellow', 'paint.coral', 'paint.yellow', 'paint.yellow'], caps=True)
    for yy_ in (-2.3,): P.tube([(-.25, yy_, .0), (-.25, yy_, .66)], .03, 'paint.white', 6); P.tube([(.25, yy_, .0), (.25, yy_, .66)], .03, 'paint.white', 6)
    P.tube([(-.42, -s, zp + .81), (.42, -s, zp + .81)], .028, 'paint.coral', 7); W.cquad((x - .32, y - s - 3.0, G0 + .2), (x + .32, y - s - 3.0, G0 + .2), (x + .32, y - s, G0 + zp), (x - .32, y - s, G0 + zp)); [W.cwall([(x + b * .36, y - s), (x + b * .36, y - s - 3.0)][::b], [G0 + zp + .3, G0 + .45][::b], G0 - .1, .06) for b in (-1, 1)]
    W.cwall([(x - s, y + s), (x + s, y + s)], G0 + zp + 1., G0 + zp - .2, .1); W.cwall([(x - s, y - s), (x - s, y + s)], G0 + zp + 1., G0 - .1, .1)
    W.add(P, x, y, G0, tag='游乐场')


def spring(P):
    t = np.linspace(0, 1, 34); a = t * TAU * 4.2; P.tube(np.stack([.10 * np.cos(a), .10 * np.sin(a), .05 + .34 * t], 1), .018, 'paint.dgray', 5); P.cyl((0, 0, 0), .20, .05, 'paint.navy', 12); P.cyl((0, 0, .38), .13, .035, 'paint.navy', 10); P.box((0, 0, .40), (.22, .13, .16), 'paint.navy', .01, skip='b')


def riders(W, x, y):
    for i, (dx, dy, yaw) in enumerate(((-1.0, .55, 150), (1.05, .35, 205), (.1, -1.25, 0))):
        P = Part(); spring(P)
        if i == 0:       # 木马
            o = A([(-.40, .44), (-.30, .40), (-.10, .46), (.14, .46), (.30, .40), (.36, .46), (.33, .62), (.30, .74), (.36, .82), (.52, .80), (.57, .86), (.55, .95), (.42, 1.06), (.34, 1.16), (.29, 1.06), (.17, .92), (.08, .78), (-.12, .74), (-.30, .78), (-.42, .72), (-.52, .78), (-.55, .62), (-.46, .56)]); P.prism(o, .20, 'paint.lwhite', .025, M=FLAT, t=(0, .10, 0)); m = A([(.34, 1.16), (.27, 1.13), (.10, .95), (.02, .82), (.10, .80), (.18, .92), (.29, 1.06)]); P.prism(m, .24, 'paint.coral', .012, M=FLAT, t=(0, .12, 0)); P.prism(A([(-.40, .74), (-.52, .80), (-.66, .72), (-.70, .52), (-.60, .58), (-.54, .60)]), .16, 'paint.coral', .012, M=FLAT, t=(0, .08, 0))
        elif i == 1:     # 小鲸鱼
            from landmark import whale_outline
            o = whale_outline(1.38) + A([0, .66]); P.prism(o, .30, 'paint.blue', .035, M=FLAT, t=(0, .15, 0)); b = A([(-.12, .51), (.10, .428), (.39, .462), (.545, .60), (.36, .60), (.10, .57)]); P.prism(b, .325, 'paint.white', .012, M=FLAT, t=(0, .1625, 0))
        else:            # 饭团
            o = np.vstack([arc(.13, rad(-150), rad(-90), 3, (-.30, .57)), arc(.13, rad(-90), rad(-30), 3, (.30, .57)), arc(.13, rad(-30), rad(90), 5, (.02 + .0, .98)) if False else arc(.14, rad(-10), rad(190), 7, (0, .98))]); P.prism(o, .30, 'paint.white', .04, M=FLAT, t=(0, .15, 0)); P.prism([(-.17, .42), (.17, .42), (.17, .66), (-.17, .66)], .325, 'paint.ink', .01, M=FLAT, t=(0, .1625, 0))
        zs = (.76, .782, 1.12)[i]; xs = (-.12, -.18, 0)[i]
        if i < 2: P.box((xs, 0, zs), (.26, .27, .05), 'wood.honey', .02)
        hx, hz = ((.20, .92), (.26, .86), (.0, .86))[i]; P.tube([(hx, -.26, hz), (hx, .26, hz)], .017, 'paint.yellow', 6); P.tube([((.10, .02, 0)[i], -.25, .52), ((.10, .02, 0)[i], .25, .52)], .017, 'paint.yellow', 6)
        for s in (-1, 1): ex, ez = ((.43, .955), (.40, .69), (.11, .80))[i]; P.ball((ex, s * (.10, .155, .152)[i], ez), .024, 'paint.ink', 7, 4, (1, .5, 1)); P.ball((-.11, s * .152, .80), .024, 'paint.ink', 7, 4, (1, .5, 1)) if i == 2 else None
        W.add(P.tf(rz(PI / 2)), x + dx, y + dy, G0, yaw, tag='游乐场'); W.ccyl((x + dx, y + dy, G0), .40, 1.0, 6)


def swings(W, x, y):
    P = Part(); h = 2.35; L = 1.95
    for s in (-1, 1):
        for b in (-1, 1): P.tube([(s * (L + .18), b * .82, 0), (s * L, 0, h)], .042, 'paint.teal', 8); P.lathe([(.09, 0), (.09, .04), (.036, .075)], 'paint.navy', 8, (s * (L + .18), b * .82, 0), ang=30)
        P.tube([(s * (L + .09), -.42, h * .48), (s * (L + .09), .42, h * .48)], .024, 'paint.teal', 6, caps=False); W.cbox((x + s * (L + .1), y, G0), (.22, 1.7, 1.2))
    P.tube([(-L - .1, 0, h), (L + .1, 0, h)], .05, 'paint.lemon', 9)
    for i, (c, a) in enumerate(((-.95, .20), (.95, -.10))):
        B = Part()
        for s in (-1, 1): B.tube([(s * .24, 0, 0), (s * .24, 0, -1.86)], .010, 'paint.lgray', 4, caps=False); B.box((s * .24, 0, -.02), (.05, .05, .05), 'paint.navy', .01, mid=True)
        B.box((0, 0, -1.88), (.56, .24, .045), 'paint.coral' if i else 'paint.sky', .016, mid=True); P.add(B.tf(rx(a), (c, 0, h - .04)))
    W.add(P, x, y, G0, tag='游乐场'); W.cbox((x - .95, y, G0), (.7, .8, .44)); W.cbox((x + .95, y, G0), (.7, .8, .44))


def sandpit(W, x, y):
    P = Part(); n = 10; r = 1.22; ring = arc(r, 0, TAU, n)[:-1]
    for i in range(n): a = (i + .5) * TAU / n; P.box((r * math.cos(a), r * math.sin(a), -.02), (.24, .80, .28), 'wood.honey', .03, R=rz(a), skip='b')
    t = np.linspace(0, 1, 5); G = np.stack([np.stack([(r - .10) * k * np.cos(np.arange(14) / 14 * TAU), (r - .10) * k * np.sin(np.arange(14) / 14 * TAU), np.full(14, .16 + .05 * math.cos(k * 5))], 1) for k in t[::-1]], 1); P.grid(G, 'sand', cu=True, ang=80, ST=np.concatenate([G[..., :2], G[:1, :, :2]]))
    P.lathe([(.30, .16), (.24, .34), (.15, .345)], 'paint.sand', 10, (.2, .25, 0)); P.lathe([(.20, .34), (.16, .50), (.001, .50)], 'paint.sand', 9, (.2, .25, 0), ang=30); [P.lathe([(.07, .30), (.055, .42), (.001, .50)], 'paint.sand', 7, (.2 + .26 * math.cos(a), .25 + .26 * math.sin(a), 0), ang=30) for a in (.3, 1.9, 3.5, 5.1)]; P.tube([(.2, .25, .5), (.2, .25, .68)], .006, 'paint.white', 4); P.emit('paint.coral', [[(.2, .25, .68), (.2, .25, .58), (.34, .25, .63)], [(.2, .25, .58), (.2, .25, .68), (.34, .25, .63)]], [(0, 1, 0), (0, -1, 0)], g=.4)
    P.lathe([(.07, .11), (.10, .27), (.112, .272), (.112, .282), (.098, .284), (.088, .23), (.001, .21)], 'paint.sky', 10, (-.45, -.2, 0), ang=30, bot=True); P.box((-.15, -.55, .105), (.05, .30, .025), 'paint.coral', .004, yaw=60); P.box((-.30, -.62, .098), (.11, .13, .04), 'paint.coral', .01, yaw=60); W.add(P, x, y, G0, tag='游乐场'); W.ccyl((x, y, G0 - .05), r + .08, .28, 10)


def pencils(W):
    """铅笔栅栏：沿场地北缘和东缘，路口留空。"""
    from kit import contours, resample
    xs = np.arange(-58, -20, .25); ys = np.arange(-41, -12, .25); X, Y = np.meshgrid(xs, ys); C = max(contours(pl.play(X, Y), xs, ys, .42), key=lambda c: len(c[0]))[0]; Q = resample(np.vstack([C, C[:1]]), .06); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; P = Part(); cols = ['paint.coral', 'paint.yellow', 'paint.sky', 'paint.mint', 'paint.violet', 'paint.pink']; runs = [[]]; k = 0
    for s in np.arange(0, L[-1], .40):
        p = A([np.interp(s, L, Q[:, 0]), np.interp(s, L, Q[:, 1])])
        if (pl.paths(A([p[0]]), A([p[1]]))[0] < .30) or not (p[1] > -16.2 or p[0] > -24.6): runs.append([]) if runs[-1] else None; continue
        h = .62 + .10 * math.sin(k * 1.1) + (.05 if k % 3 == 0 else 0); m = cols[k * 5 % 6]; z = H(*p); P.cyl((p[0], p[1], z - .05), .062, h, m, 6, bev=0, cap=''); P.lathe([(.062, h - .05), (.022, h + .065)], 'paint.tan', 6, (p[0], p[1], z)); P.lathe([(.024, h + .062), (.001, h + .11)], m, 6, (p[0], p[1], z)); P.lathe([(.066, .10), (.066, .13)], 'paint.white', 6, (p[0], p[1], z)); runs[-1].append((*p, z)); k += 1
    for r in runs:
        if len(r) < 2: continue
        r = A(r); P.tube(r + A([0, 0, .34]), .018, 'paint.white', 4); W.cwall(r[::3] if len(r) > 6 else r, 1.0, -.1, .1)
    W.add(P, tag='游乐场')


def playground(W):
    S = gr.PLAY_SPOTS; net_pyramid(W, *S[0][:2]); tower_slide(W, S[1][0], S[1][1] + 1.0); riders(W, *S[2][:2]); sandpit(W, *S[3][:2]); swings(W, -44.6, -18.4); pencils(W)
    x, y = -36.2, -16.4; W.add(bits.boardstand('playrule', .60, .77, .62), x, y, G0, 180, tag='游乐场'); W.cbox((x, y, 0), (.9, .2, 1.7))


# ---------------------------------------------------------------- 流动咖啡车
def truck(W):
    P = Part(); U, D_, ST = 'paint.cream', 'paint.teal', 'paint.white'
    pf = [(.80, .40), (.875, .50), (.875, 1.02), (.875, 1.08), (.875, 1.12), (.875, 2.02), (.875, 2.10), (.80, 2.27), (.62, 2.37), (-.62, 2.37), (-.80, 2.27), (-.875, 2.10), (-.875, 1.08), (-.875, 1.02), (-.875, .50), (-.80, .40)]
    mt = [D_, D_, ST, U, U, U, U, 'paint.white', 'paint.white', 'paint.white', U, U, ST, D_, D_, 'paint.char']; X = [-1.84, -1.08, .74, 1.74]; mid = list(mt); mid[4] = None
    for a, b, m in ((X[0], X[1], mt), (X[1], X[2], mid), (X[2], X[3], mt)): P.sweep([(a, 0, 0), (b, 0, 0)], pf, U, mats=m, caps=False, ang=50)
    # 两头收圆
    def end(x, sg, steps):
        pr = A(pf); c = A([0, 1.38]); R = [np.c_[np.full(16, x), -pr[:, 0], pr[:, 1]]]
        for dx, k in steps: q = c + (pr - c) * A([1 - k, 1 - k * .9]); R.append(np.c_[np.full(16, x + sg * dx), -q[:, 0], q[:, 1]])
        G = np.stack(R, 1); Gc = np.concatenate([G, G[:1]], 0)
        for j in range(16): P.grid(Gc[j:j + 2], mt[j], ang=60, flip=sg > 0)
        last = R[-1]; lo = [i for i in range(16) if last[i, 2] < 1.06]; up = [i for i in range(16) if last[i, 2] >= 1.01]
        for idx, m in ((lo, D_), (up, U)):
            q = last[sorted(idx, key=lambda i: math.atan2(last[i, 2] - (last[idx, 2].mean()), last[i, 1] - 0))]; P.poly(q, m, flip=sg < 0)
        return x + sg * steps[-1][0]
    e1 = end(X[3], 1, ((.09, .035), (.14, .10))); e0 = end(X[0], -1, ((.05, .03), (.08, .08)))
    # 车头：风挡、灯、保险杠
    M = lambda q: q.tf(rz(PI / 2)); F = Part(); w = rrect(1.30, .66, .12, 4, (0, 1.68)); bits.loop_frame(F, w, .045, .04, 'paint.char', y=.01, c=.01); bits.decal(F, 'print.wtile', w, y=-.012) if False else None
    from mathutils import geometry
    f = A(geometry.tessellate_polygon([[(p[0], p[1], 0) for p in w]])); q = w[f]; ar = (q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 1, 1] - q[:, 0, 1]) * (q[:, 2, 0] - q[:, 0, 0]); f[ar < 0] = f[ar < 0][:, ::-1]; q = w[f]; F.emit('window', np.stack([q[..., 0], np.full(q.shape[:2], -.006), q[..., 1]], -1), np.broadcast_to(A([0, -1., 0]), (len(q), 3, 3)), np.stack([q[..., 0] / 1.3 + .5, (q[..., 1] - 1.35) / .66], -1), b=0.)
    for s in (-1, 1): F.lathe([(.125, 0), (.13, .03), (.10, .05)], 'paint.lgray', 14, (s * .56, 0, .84), R=rx(PI / 2), ang=30); F.lathe([(.103, .046), (.06, .066), (.001, .070)], 'lamp.lwarm', 14, (s * .56, 0, .84), R=rx(PI / 2), ang=50); F.box((s * .56, -.03, .62), (.16, .03, .06), 'lamp.lamber', .008); F.tube([(s * .80, .05, 1.52), (s * .95, -.06, 1.58), (s * .95, -.06, 1.70)], .010, 'paint.char', 4); F.box((s * .96, -.07, 1.62), (.13, .04, .20), 'paint.char', .015)
    F.box((0, -.07, .44), (1.62, .14, .13), 'paint.white', .04); F.add(bits.panel(.38, .114, 'print.plate', 'paint.char', .012, .02).tf(None, (0, -.155, .505))); F.lathe([(.13, 0), (.14, .02), (.11, .03), (.105, .012), (.001, .012)], 'paint.brass', 16, (0, 0, .90), R=rx(PI / 2), ang=30); [F.box((0, -.012, .70 + i * .05), (.62, .02, .022), 'paint.lgray', .005) for i in range(3)]; P.add(F.tf(rz(PI / 2), (e1 + .005, 0, 0)))
    B = Part(); B.box((0, -.05, .44), (1.6, .10, .12), 'paint.white', .035); [B.box((s * .66, -.02, .74), (.13, .04, .22), 'paint.coral', .012) for s in (-1, 1)]; B.box((0, -.012, 1.55), (1.1, .03, .60), 'paint.pale', .02); B.box((.42, -.04, 1.15), (.05, .05, .16), 'paint.dgray', .01); B.add(bits.panel(.36, .108, 'print.plate', 'paint.char', .012, .02).tf(None, (0, -.03, .72))); P.add(B.tf(rz(-PI / 2), (e0 - .005, 0, 0)))
    # 轮子
    for x in (-1.18, 1.16):
        for s in (-1, 1):
            R = rx(PI / 2 * -s) ; q = Part().lathe([(.001, -.085), (.18, -.09), (.29, -.09), (.31, -.06), (.31, .06), (.29, .09), (.20, .09), (.195, .075)], 'paint.rubber', 18, ang=30); q.lathe([(.20, .085), (.17, .06), (.08, .06), (.07, .10), (.001, .105)], 'paint.lgray', 14, ang=30); P.add(q.tf(rx(PI / 2) if s < 0 else rx(-PI / 2), (x, s * .80, .31))); a = np.linspace(rad(8), rad(172), 11); P.tube([(x + .37 * math.cos(t), s * .882, .36 + .37 * math.sin(t)) for t in a], .024, 'paint.char', 5); d = np.stack([x + .36 * np.cos(a), np.full(11, s * .879), .36 + .36 * np.sin(a)], 1); P.poly(d if s < 0 else d[::-1], 'paint.ink')
    # 车内
    a, b, y0, y1, z0, z1 = X[1] + .02, X[2] - .02, -.82, .80, .60, 2.26; q = lambda *v: [v]
    P.quads('paint.pale', [[(b, y1, z0), (a, y1, z0), (a, y1, z1), (b, y1, z1)][::-1]][:0] + [[(a, y1, z0), (b, y1, z0), (b, y1, z1), (a, y1, z1)]]); yw = -.873; P.quads('paint.cream', [[(a, yw, z0), (a, y1, z0), (a, y1, z1), (a, yw, z1)], [(b, y1, z0), (b, yw, z0), (b, yw, z1), (b, y1, z1)]]); P.quads('wood.honey', [[(a, y0, z0), (b, y0, z0), (b, y1, z0), (a, y1, z0)]]); P.quads('paint.white', [[(a, y1, z1), (b, y1, z1), (b, y0, z1), (a, y0, z1)]])
    c = (a + b) / 2; P.box((c, .56, z0), (1.76, .44, .86), 'wood.dark', .015, skip='bk', top='paint.white'); P.box((c, -.66, z0), (1.76, .28, .49), 'wood.dark', .01, skip='bf')
    m = Part().box((0, 0, 0), (.62, .34, .10), 'paint.dgray', .015); m.box((0, .05, .10), (.62, .24, .22), 'paint.lgray', .015); m.box((0, 0, .32), (.64, .36, .10), 'paint.coral', .02); [m.cyl((s * .16, -.10, .22), .035, .10, 'paint.char', 8) for s in (-1, 1)]; [m.tube([(s * .16, -.13, .235), (s * .16, -.25, .225)], .013, 'paint.char', 5) for s in (-1, 1)]; [m.cyl((s * .16, -.10, .102), .032, .06, 'paint.white', 8) for s in (-1, 1)]; [m.cyl((-.24 + i * .12, .02, .42), .034, .06, 'paint.white', 8) for i in range(5)]; m.tube([(.29, -.12, .30), (.32, -.16, .22), (.32, -.15, .12)], .008, 'paint.lgray', 4); P.add(m.tf(None, (c + .34, .54, z0 + .86)))
    m = Part().box((0, 0, 0), (.18, .22, .26), 'paint.char', .02); m.lathe([(.05, .26), (.10, .44), (.10, .46), (.001, .47)], 'paint.brown', 10, ang=30); P.add(m.tf(None, (c - .16, .56, z0 + .86)))
    P.box((c, .69, 1.86), (1.60, .20, .03), 'wood.honey', .006); [P.lathe([(.035, 1.89), (.042, 1.98), (.036, 1.98)], ('paint.white', 'paint.pink', 'paint.sky')[i % 3], 8, (c - .72 + i * .115, .69, 0), ang=30) if i < 7 else P.box((c - .72 + i * .115 + .06, .69, 1.89), (.10, .09, .17), ('paint.tan', 'paint.coral', 'paint.teal')[i % 3], .012) for i in range(12)]
    P.add(bits.panel(.54, .54 * 465 / 320 * .62, 'print.logo', 'wood.honey', .02, .03).tf(None, (c - .44, .775, 1.50))) if False else None
    for s in (-1, 1): P.tube([(c + s * .46, -.30, 2.26), (c + s * .46, -.30, 2.10)], .006, 'paint.char', 4, caps=False); P.lathe([(.09, 1.99), (.02, 2.11)], 'paint.char', 10, (c + s * .46, -.30, 0), ang=20); P.ball((c + s * .46, -.30, 1.985), .05, 'lamp.lwarm', 8, 5)
    # 窗框、台面、台面上的东西
    fr = [(a - .02, -.875, 1.12), (b + .02, -.875, 1.12), (b + .02, -.875, 2.02), (a - .02, -.875, 2.02)]; P.sweep(fr, [(-.02, -.05), (.045, -.05), (.045, .02), (-.02, .02)], 'paint.white', closed=True, up=(0, -1, 0)); P.box((c, -1.055, 1.070), (1.98, .39, .050), 'wood.honey', .012); [P.tube([(c + s * .80, -.88, .90), (c + s * .80, -1.18, 1.07)], .014, 'paint.char', 5) for s in (-1, 1)]
    P.lathe([(.13, 1.12), (.13, 1.135), (.001, 1.14)], 'wood.edge' if False else 'paint.white', 14, (c - .55, -1.05, 0), ang=20); [P.ball((c - .55 + dx, -1.05 + dy, 1.155), .045, m_, 8, 4, (1.2, .8, .7)) for dx, dy, m_ in ((-.05, .02, 'paint.tan'), (.05, .03, 'paint.brown'), (0, -.05, 'paint.tan'))]; P.ball((c - .55, -1.05, 1.14), .135, 'glass', 14, 6, (1, 1, 1.05), z0=0.)
    [P.lathe([(.034, 1.12), (.045, 1.23), (.047, 1.235), (.001, 1.245)], 'paint.white', 9, (c + dx, -1.07 + dy, 0), ang=30) for dx, dy in ((.10, 0), (.24, .05))]; P.lathe([(.047, 1.16), (.049, 1.20)], 'paint.tan', 9, (c + .10, -1.07, 0)); P.lathe([(.05, 1.12), (.055, 1.24)], 'glass', 9, (c + .56, -1.02, 0)); P.cyl((c + .56, -1.02, 1.12), .042, .05, 'paint.brass', 8); bits.pot(P, (c + .80, -1.06, 1.12), .065, .09, 'paint.brick', ('clover', 'clover'))
    # 条纹雨棚
    n = 11; Xs = np.linspace(a - .16, b + .16, n + 1); ya, za, yb, zb = -.88, 2.13, -1.72, 1.90
    for i in range(n):
        m = 'paint.coral' if i % 2 == 0 else 'paint.white'; p, r = Xs[i], Xs[i + 1]; v = [(p, yb, zb), (r, yb, zb), (r, ya, za), (p, ya, za)]; P.quads(m, [v], g=.0); P.quads(m, [v[::-1]]); xm = (p + r) / 2; w2 = (r - p) / 2
        k = [(p, yb, zb), (p, yb, zb - .09)] + [(xm - w2 * math.cos(t), yb, zb - .09 - .07 * math.sin(t)) for t in (.6, PI / 2, PI - .6)] + [(r, yb, zb - .09), (r, yb, zb)]; P.poly(k, m, g=.22); P.poly(k[::-1], m, g=.22)
    for s in (a - .15, b + .15): P.quads('paint.coral', [[(s, yb, zb - .09), (s, ya, za - .3), (s, ya, za), (s, yb, zb)]][:0]); P.tube([(s, -.89, 1.86), (s, yb + .03, zb - .015)], .012, 'paint.char', 5); P.tube([(s, ya, za), (s, yb, zb)], .014, 'paint.char', 5)
    P.tube([(a - .16, yb, zb), (b + .16, yb, zb)], .014, 'paint.char', 5)
    # 招牌、车顶大咖啡杯、菜单
    P.add(bits.panel(1.62, .54, 'sign.logo', 'wood.dark', .04, .07, 'wood.dark').tf(rx(-.08), (c, -.50, 2.72))); [P.tube([(c + s * .6, -.42, 2.36), (c + s * .6, -.46, 2.62)], .018, 'paint.char', 5) for s in (-1, 1)]
    P.lathe([(.23, 2.36), (.31, 2.86), (.32, 2.87), (.32, 2.92), (.27, 2.95), (.26, 2.99), (.001, 3.0)], 'paint.white', 18, (1.12, .10, 0), ang=30); P.lathe([(.262, 2.52), (.296, 2.74)], 'paint.tan', 18, (1.12, .10, 0)); P.tube([(1.12, .10, 2.98), (1.18, .06, 3.26)], .016, 'paint.coral', 6)
    P.add(bits.panel(.50, .7266, 'print.menu', 'wood.dark', .025, .035).tf(None, (1.22, -.895, 1.62))); W.add(P, *pl.TRUCK[:2], G0, pl.TRUCK[2], tag='咖啡车'); C = Part(); [C.box(c_, s_, 'paint.white', 0, skip='b') for c_, s_ in (((0, 0, 0), (3.95, 1.85, .60)), ((0, .90, .6), (3.95, .06, 2.0)), ((0, -.90, .6), (3.95, .06, .52)), ((1.35, 0, .6), (1.25, 1.85, 2.0)), ((-1.53, 0, .6), (.88, 1.85, 2.0)), ((-.17, .60, .6), (1.9, .52, .86)), ((-.17, -.68, .6), (1.9, .40, .52)))]; C.box((0, 0, 2.27), (3.95, 1.85, .2), 'paint.white', 0); W.col.add(C.at(*pl.TRUCK[:2], G0, pl.TRUCK[2]))
    tk = lambda lx, ly: tuple(A(pl.TRUCK[:2]) + A([-math.cos(rad(pl.TRUCK[2])), math.sin(rad(pl.TRUCK[2]))]) * lx - A([math.sin(rad(pl.TRUCK[2])), math.cos(rad(pl.TRUCK[2]))]) * ly); W.cbox((*tk(-.17, -1.06), G0 + 1.0), (2.0, .34, .16), pl.TRUCK[2])
    q = Part()                               # 立着的黑板菜单
    for s in (-1, 1): f = bits.panel(.50, .7266, 'print.menu', 'wood.honey', .03, .03, 'paint.char'); [f.box((e * .27, 0, -.475), (.044, .046, .90), 'wood.honey', .008) for e in (-1, 1)]; q.add(f.tf((rz(PI) if s > 0 else np.eye(3)) @ rx(-.16), (0, s * .13, .47)))
    x, y = tk(2.55, -1.55); W.add(q, x, y, G0, 292, tag='咖啡车'); W.cbox((x, y, G0), (.6, .5, .9), 292)


# ---------------------------------------------------------------- 公厕小屋
def toilet(W):
    P = Part(); w, d, h = 3.2, 2.0, 2.80; b = .15; P.box((0, -.35, -.05), (2 * w + .7, 2 * d + 1.3, b + .05), 'stone.plain', .02, skip='b', top='stone.slab'); P.prism([(-3.10, 0), (-2.30, 0), (-2.30, b), (-2.32, b)], 1.6, 'stone.slab', 0, M=YZ, t=(-.8, -.0, 0)) if False else None
    P.quads('stone.slab', [[(-.8, -4.0, -.0), (.8, -4.0, 0), (.8, -2.98, b), (-.8, -2.98, b)]]); [P.emit('stone.plain', [[(s * .8, -4.0, 0), (s * .8, -2.98, 0), (s * .8, -2.98, b)][::s]], [(s, 0, 0)]) for s in (-1, 1)]
    D = [(-2.75, -1.75, 2.12, 'paint.blue'), (-.62, .62, 2.12, 'paint.teal'), (1.75, 2.75, 2.12, 'paint.rose')]
    ring = [(-w, 0)]
    for x0, x1, z, _ in D: ring += [(x0, 0), (x0, z), (x1, z), (x1, 0)]
    ring += [(w, 0), (w, h), (-w, h)]; P.poly([(x, -d, b + z) for x, z in ring], 'paint.cream'); P.quads('paint.cream', [[(w, -d, b), (w, d, b), (w, d, b + h), (w, -d, b + h)], [(w, d, b), (-w, d, b), (-w, d, b + h), (w, d, b + h)], [(-w, d, b), (-w, -d, b), (-w, -d, b + h), (-w, d, b + h)]])
    # 墙裙、腰线、角柱
    for x0, x1 in ((-w - .03, -2.75 - .05), (-1.75 + .05, -.62 - .05), (.62 + .05, 1.75 - .05), (2.75 + .05, w + .03)): P.box(((x0 + x1) / 2, -d - .03, b), (x1 - x0, .08, 1.05), 'stone.plain', .015, skip='bk'); P.box(((x0 + x1) / 2, -d - .045, b + 1.05), (x1 - x0, .11, .06), 'stone.cope', .012, skip='k')
    for s in (-1, 1): P.box((s * (w + .03), 0, b), (.08, 2 * d + .1, 1.05), 'stone.plain', .015, skip='b' + ('l' if s > 0 else 'r')); P.box((s * (w + .045), 0, b + 1.05), (.11, 2 * d + .14, .06), 'stone.cope', .012)
    P.box((0, d + .03, b), (2 * w, .08, 1.05), 'stone.plain', .015, skip='bf'); P.box((0, d + .045, b + 1.05), (2 * w + .1, .11, .06), 'stone.cope', .012); P.box((0, -d - .03, b + 2.30), (2 * w + .10, .08, .09), 'wood.honey', .012, skip='k'); [P.box((s * (w - .04), -d - .035, b + 1.11), (.20, .09, h - 1.2), 'wood.honey', .015, skip='b') for s in (-1, 1)]
    # 门
    for i, (x0, x1, z, m) in enumerate(D):
        xm, ww = (x0 + x1) / 2, x1 - x0; P.quads('paint.white', [[(x0, -d, b), (x0, -d + .22, b), (x0, -d + .22, b + z), (x0, -d, b + z)], [(x1, -d + .22, b), (x1, -d, b), (x1, -d, b + z), (x1, -d + .22, b + z)], [(x0, -d + .22, b + z), (x1, -d + .22, b + z), (x1, -d, b + z), (x0, -d, b + z)][::1]]); P.box((xm, -d + .17, b), (ww, .06, z), m, .008, skip='bk'); P.sweep([(x0, -d, b), (x0, -d, b + z), (x1, -d, b + z), (x1, -d, b)], [(-.07, -.02), (.004, -.02), (.004, .035), (-.07, .035)], 'paint.white', up=(0, -1, 0))
        P.box((xm, -d + .125, b + .16), (ww - .24, .03, .70), m + '!', .012, skip='k'); P.box((xm, -d + .125, b + 1.02), (ww - .24, .03, .80), m + '!', .012, skip='k'); hx = x1 - .13 if i != 2 else x0 + .13; P.tube([(hx, -d + .12, b + .86), (hx, -d + .05, b + .89), (hx, -d + .05, b + 1.14), (hx, -d + .12, b + 1.17)], .013, 'paint.lgray', 6); P.box((xm, -d + .03, b), (ww + .02, .30, .025), 'stone.cope', .006)
        P.add(bits.panel(.32, .4114, 'sign.' + ('men', 'access', 'women')[i], 'paint.navy', .02, .04).tf(None, (xm, -d + .085, b + 1.50)))
    # 屋顶
    ez, rz_ = b + h - .12, b + h + 1.02; ov = .55; yf, yk = -d - 1.05, d + .45; sl = (rz_ - ez) / (d + .6)
    for y0, y1, s in ((yf, 0, -1), (yk, 0, 1)):
        z0 = rz_ - abs(y0) * sl; q = [(-w - ov, y0, z0), (w + ov, y0, z0), (w + ov, 0, rz_), (-w - ov, 0, rz_)]; q = q if s < 0 else [q[1], q[0], q[3], q[2]]; e = A([0, 0, .10]); P.quads('paint.blue', [A(q) + e]); P.quads('wood.honey', [A(q)[::-1]]); P.quads('paint.white', [[q[0], q[1], A(q[1]) + e, A(q[0]) + e]])
        for x in np.linspace(-w - ov + .12, w + ov - .12, 17): P.bar((x, y0, z0 + .115), (x, 0, rz_ + .115), .035, 'paint.blue', .035, .006)
    for s in (-1, 1):
        for y0 in (yf, yk): z0 = rz_ - abs(y0) * sl; q = [(s * (w + ov), y0, z0), (s * (w + ov), 0, rz_), (s * (w + ov), 0, rz_ + .10), (s * (w + ov), y0, z0 + .10)]; P.quads('paint.white', [q if (s > 0) == (y0 < 0) else q[::-1]])
        g = [(s * w, -d, b + h), (s * w, d, b + h), (s * w, d, rz_ - d * sl), (s * w, 0, rz_), (s * w, -d, rz_ - d * sl)]; P.poly(g if s > 0 else g[::-1], 'wood.honey'); P.lathe([(.24, 0), (.30, 0), (.30, .05), (.24, .05), (.24, 0)], 'paint.white', 16, (s * w, 0, b + h + .42), R=ry(PI / 2 * s), ang=30); P.fan(np.stack([np.full(14, s * (w + .012)), .245 * np.cos(np.arange(14) / 14 * TAU) * s, b + h + .42 + .245 * np.sin(np.arange(14) / 14 * TAU)], 1), 'window')
    P.box((0, 0, rz_ + .09), (2 * (w + ov) + .06, .22, .09), 'paint.navy', .025); zf = rz_ - abs(yf) * sl; P.tube([(-w - ov, yf - .05, zf + .03), (w + ov, yf - .05, zf + .01)], .055, 'paint.white', 7); P.tube([(w + ov - .15, yf - .05, zf), (w + ov - .2, yf + .25, zf - .25), (w + .10, -d - .10, zf - .42), (w + .10, -d - .10, b)], .035, 'paint.white', 6)
    P.add(bits.panel(1.76, .56, 'sign.wc', 'paint.navy', .035, .07).tf(None, (0, yf - .16, zf + .22))); [P.box((s * .6, yf - .07, zf + .02), (.05, .14, .34), 'paint.navy', .006) for s in (-1, 1)]
    for x in (-2.9, 2.9): P.box((x, yf + .22, b), (.13, .13, zf - b + .08), 'wood.dark', .015, skip='bt'); P.tube([(x, yf + .22, zf - .55), (x, yf + .75, zf + .10)], .035, 'wood.dark', 5)
    for i, x in enumerate((-1.5, -.42)): P.box((x, .92, rz_ - .92 * sl + .16), (1.0, 1.25, .05), 'paint.navy', .012, R=rx(-math.atan(sl)), mid=True); [P.box((x + (j - .5) * .48, .92, rz_ - .92 * sl + .19), (.014, 1.22, .006), 'paint.lgray', 0, R=rx(-math.atan(sl)), mid=True) for j in range(2)]
    P.cyl((1.7, .8, rz_ - .8 * sl), .10, .62, 'paint.lgray', 10, cap=''); P.lathe([(.09, .60), (.18, .60), (.18, .65), (.001, .80)], 'paint.lgray', 10, (1.7, .8, rz_ - .8 * sl), ang=20)
    # 侧窗、背面设备
    for s in (-1, 1): P.add(bits.window(1.0, .46, (1, 0), 'paint.white', 'paint.white', top=False, fr=.06, t=.12).tf(rz(s * PI / 2), (s * w, -.4, b + 1.72)))
    for x in (-2.2, 0, 2.2): P.add(bits.window(1.0, .46, (1, 0), 'paint.white', 'paint.white', top=False, fr=.06, t=.12).tf(rz(PI), (x, d, b + 1.72)))
    P.box((-1.1, d + .28, b), (.82, .34, .60), 'paint.white', .03); P.lathe([(.22, 0), (.24, .015), (.20, .02), (.19, .0)], 'paint.lgray', 14, (-1.2, d + .45, b + .30), R=rx(-PI / 2), ang=30); P.tube([(-.75, d + .2, b + .5), (-.62, d + .08, b + .7), (-.62, d + .08, b + 2.5)], .025, 'paint.white', 5); P.box((1.2, d + .09, b + 1.2), (.42, .17, .56), 'paint.lgray', .015); P.tube([(1.2, d + .07, b + 1.76), (1.2, d + .07, b + 2.7)], .022, 'paint.lgray', 5); P.box((1.2, d + .18, b + 1.32), (.30, .02, .28), 'paint.pale', .006)
    # 洗手台和镜子、花箱
    q = Part().box((0, -.18, .70), (.78, .42, .14), 'paint.white', .035); q.box((0, -.18, .842), (.50, .26, .004), 'paint.pale', 0, skip='b'); q.box((0, -.10, 0), (.16, .16, .70), 'stone.plain', .015, skip='b'); q.tube([(0, -.04, .84), (0, -.04, 1.02), (0, -.14, 1.05), (0, -.17, .99)], .014, 'paint.lgray', 6); q.add(bits.panel(.50, .0001 + .60, 'print.wtile', 'paint.white', .03, .03).tf(None, (0, .055, 1.45))) if False else q.box((0, .06, 1.12), (.58, .03, .66), 'paint.white', .012); q.box((0, .044, 1.16), (.50, .012, .58), 'glass', 0, skip='kb'); q.box((0, .047, 1.16), (.50, .010, .58), 'paint.aqua', 0, skip='k') if False else None; P.add(q.tf(None, (-1.18, -d - .16, b)))
    for x in (-2.25, 2.25):
        P.box((x, yf + .24, b), (.95, .30, .32), 'wood.honey', .015); [P.card('leaf.' + ('bloom', 'daisy', 'tuft2')[i % 3], (x - .32 + i * .16, yf + .24, b + .30), .40, .30, yaw=.4 * i, cross=2, sway=.25) for i in range(5)]
    X, Y, yaw = pl.TOILET; W.add(P, X, Y, G0, yaw, tag='公厕'); a = rad(90 - yaw); c, s = math.cos(a), math.sin(a); L = lambda lx, ly: (X + c * -ly + s * lx, Y + s * -ly - c * lx)
    W.cbox((X, Y, 0), (2 * w + .1, 2 * d + .1, 3.4), yaw); W.cbox((*L(0, -2.35 + .02), 0), (6.9, 1.3, G0 + b), yaw); p = [L(-3.45, -3.35), L(3.45, -3.35), L(3.45, -3.0), L(-3.45, -3.0)]; W.cquad((*p[0], G0 - .02), (*p[1], G0 - .02), (*p[2], G0 + b), (*p[3], G0 + b)); p = [L(-.8, -4.0), L(.8, -4.0), L(.8, -2.9), L(-.8, -2.9)]; W.cquad((*p[0], G0), (*p[1], G0), (*p[2], G0 + b), (*p[3], G0 + b))
    for lx in (-2.25, 2.25): W.cbox((*L(lx, yf + .24), 0), (1.5, .34, .8), yaw)
    W.cbox((*L(-1.18, -d - .34), 0), (.8, .45, 1.2), yaw)


# ---------------------------------------------------------------- 健身区
def fitness(W):
    P = Part(); B, Yc, C, N = 'paint.blue', 'paint.yellow', 'paint.coral', 'paint.navy'; z = G0

    def post(x, y, h, r=.055, m=B): P.cyl((x, y, z), r, h, m, 10, bev=0, cap=''); P.ball((x, y, z + h), r * 1.12, Yc, 8, 5, z0=0.); P.lathe([(.12, 0), (.12, .035), (r - .005, .075)], N, 10, (x, y, z), ang=30)
    # 漫步机
    x, y = -57.0, -53.4; [post(x + s * .62, y, 1.32) for s in (-1, 1)]; P.tube([(x - .62, y, z + 1.12), (x + .62, y, z + 1.12)], .036, B, 8); P.tube([(x - .30, y - .42, z + 1.24), (x - .30, y - .12, z + 1.30), (x - .30, y, z + 1.12)], .02, Yc, 6); P.tube([(x + .30, y - .42, z + 1.24), (x + .30, y - .12, z + 1.30), (x + .30, y, z + 1.12)], .02, Yc, 6)
    for s in (-1, 1): e = s * .20; P.tube([(x + s * .20, y, z + 1.12), (x + s * .20, y + e, z + .20)], .024, B, 6); P.box((x + s * .20, y + e, z + .19), (.17, .36, .035), N, .012, mid=True)
    W.cbox((x, y, 0), (1.5, .9, 1.4))
    # 扭腰盘
    x, y = -52.6, -53.2; post(x, y, 1.18, .06, C); t = np.linspace(0, TAU, 25)[:-1]; P.tube(np.stack([x + .34 * np.cos(t), y + .34 * np.sin(t), np.full(24, z + 1.10)], 1), .022, Yc, 6, closed=True); [P.tube([(x, y, z + 1.10), (x + .34 * math.cos(a), y + .34 * math.sin(a), z + 1.10)], .018, Yc, 5, caps=False) for a in (.5, 2.6, 4.7)]
    for a in (.5, 2.6, 4.7): q = (x + .78 * math.cos(a), y + .78 * math.sin(a)); P.tube([(x, y, z + .10), (q[0], q[1], z + .08)], .03, C, 6, caps=False); P.lathe([(.10, 0), (.10, .10), (.22, .11), (.23, .13), (.22, .15), (.001, .155)], N, 14, (q[0], q[1], z), ang=30); P.lathe([(.16, .152), (.16, .158), (.10, .158), (.10, .156)], Yc, 14, (q[0], q[1], z))
    W.ccyl((x, y, 0), .95, 1.2, 8)
    # 双杠
    x, y = -47.4, -53.4; [post(x + a * .95, y + b * .30, 1.34) for a in (-1, 1) for b in (-1, 1)]; [P.tube([(x - 1.25, y + b * .30, z + 1.30), (x + 1.25, y + b * .30, z + 1.30)], .028, Yc, 8) for b in (-1, 1)]; W.cbox((x, y, 0), (2.4, .8, 1.4))
    # 太极轮
    x, y = -57.0, -58.0; post(x, y, 1.5, .06, B); P.tube([(x, y, z + 1.38), (x + .0, y, z + 1.38)], .02, B, 5) if False else None
    for s in (-1, 1):
        c = A([x, y + s * .30, z + 1.12]); M = rx(-s * PI / 2 + s * .30); P.tube([(x, y, z + 1.12), c], .03, B, 6); q = Part().lathe([(.30, 0), (.34, .012), (.34, .03), (.30, .04), (.001, .045)], C if s > 0 else Yc, 20, ang=30); q.lathe([(.001, -.005), (.30, 0)], N, 20, flip=False) if False else q.fan(arc(.30, 0, TAU, 20, z=-.0)[:-1], N, flip=True); [q.ball((.22 * math.cos(a), .22 * math.sin(a), .075), .045, 'paint.white', 8, 5) for a in (0, PI)]; P.add(q.tf(M, c))
    W.cbox((x, y, 0), (.8, .9, 1.5))
    # 仰卧板
    x, y = -52.4, -58.2; P.box((x, y, z + .44), (1.35, .44, .06), 'paint.teal', .02, R=ry(.14), mid=True); [P.tube([(x - .55, y + s * .18, z), (x - .55, y + s * .18, z + .50)], .028, B, 6) for s in (-1, 1)]; [P.tube([(x + .55, y + s * .18, z), (x + .55, y + s * .18, z + .34)], .028, B, 6) for s in (-1, 1)]; P.tube([(x - .72, y - .26, z + .74), (x - .72, y + .26, z + .74)], .04, C, 8); P.tube([(x - .60, y, z + .50), (x - .72, y, z + .74)], .024, B, 6); W.cbox((x, y, 0), (1.7, .6, .7))
    # 单杠
    x, y = -47.2, -58.0; post(x - 1.0, y, 2.30, .05, C); post(x, y, 2.05, .05, C); post(x + 1.0, y, 1.75, .05, C); P.tube([(x - 1.0, y, z + 2.24), (x, y, z + 2.24)][:0] + [(x - 1., y, z + 2.18), (x, y, z + 1.98)][:0] + [(x - 1.0, y, z + 1.98), (x, y, z + 1.98)], .022, 'paint.lgray', 7); P.tube([(x, y, z + 1.66), (x + 1.0, y, z + 1.66)], .022, 'paint.lgray', 7); [W.ccyl((x + d, y, 0), .10, 2., 6) for d in (-1, 0, 1)]
    P.add(bits.boardstand('fit', .60, .77, .62).at(-44.6, -51.0, H(-44.6, -51.0), 200)); W.cbox((-44.6, -51.0, 0), (.9, .2, 1.7), 200); W.add(P, tag='健身区')


# ---------------------------------------------------------------- 饮水台
def drink(W, x=-7.5, y=7.5, yaw=135):
    P = Part(); P.box((0, .06, 0), (1.70, .62, .07), 'stone.cope', .015, skip='b'); P.box((-.36, .06, .06), (.72, .42, .80), 'stone.plain', .03, skip='b'); P.box((.42, .06, .06), (.62, .42, .52), 'stone.plain', .03, skip='b')
    P.box((0, .32, .06), (1.60, .12, 1.28), 'paint.white', .03, skip='b')
    for i in range(6):
        for j in range(2): u, v = -.72 + i * .24, .94 + j * .20; P.rect('print.wtile', [(u, .256, v - .09), (u + .24, .256, v - .09), (u + .24, .256, v + .11), (u, .256, v + .11)])
    P.box((0, .32, 1.34), (1.70, .20, .06), 'wood.honey', .015)
    for cx, h in ((-.36, .86), (.42, .58)):
        P.lathe([(.15, h - .02), (.235, h - .01), (.24, h + .03), (.225, h + .03), (.20, h + .005), (.13, h - .03)], 'paint.aqua', 18, (cx, .02, 0), ang=40); P.fan(arc(.135, 0, TAU, 12, (cx, .02), h - .012)[:-1], 'paint.pale'); P.tube([(cx + .15, .14, h), (cx + .15, .14, h + .15), (cx + .10, .08, h + .20), (cx + .04, .04, h + .17)], .015, 'paint.brass', 6); P.ball((cx + .15, .14, h + .17), .028, 'paint.coral', 8, 5)
    P.add(bits.panel(.62, .2114, 'print.drink', 'paint.navy', .02, .03).tf(None, (0, .32, 1.55))); [P.box((s * .24, .32, 1.40), (.03, .03, .10), 'paint.navy', 0, skip='bt') for s in (-1, 1)]; P.box((0, -.42, .0), (1.1, .30, .012), 'paint.dgray', 0, skip='b'); [P.box((-.48 + i * .12, -.42, .012), (.05, .26, .008), 'paint.lgray', 0, skip='b') for i in range(9)]
    W.add(P, x, y, G0, yaw, tag='饮水台'); W.cbox((x, y, 0), (1.7, .75, 1.6), yaw)


# ---------------------------------------------------------------- 野餐
def picnic(W, x, y, yaw, key, seed, size=1.9):
    P = Part(); g = np.random.default_rng(seed); n = 4; a = rad(90 - yaw); u, v = A([math.cos(a), math.sin(a)]), A([-math.sin(a), math.cos(a)]); t = np.linspace(-size / 2, size / 2, n + 1); z = lambda p: H(*p) + .035
    for i in range(n):
        for j in range(n): q = [A([x, y]) + u * t[a_] + v * t[b_] for a_, b_ in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]; Q = A([(*p, z(p)) for p in q]); P.rect('print.' + key, Q, N=norm(np.cross(Q[1] - Q[0], Q[3] - Q[0])), r=1.)
    E = [(*(A([x, y]) + u * a_ * size / 2 + v * b_ * size / 2),) for a_, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; E = resample3([(*p, z(p) - .008) for p in E]); P.tube(E, .018, 'paint.white', 4, closed=True)
    at = lambda q, du, dv, yw=0: P.add(q.tf(rz(a + yw), (*(A([x, y]) + u * du + v * dv), z(A([x, y]) + u * du + v * dv))))
    b = Part().prism(rrect(.46, .30, .08, 3), .22, 'wood.honey', .015); b.prism(rrect(.49, .33, .08, 3), .04, 'wood.dark', .008, t=(0, 0, .192)); b.tube([(-.20, 0, .2), (-.17, 0, .38), (0, 0, .45), (.17, 0, .38), (.20, 0, .2)], .014, 'wood.dark', 5); b.box((.05, 0, .228), (.30, .24, .016), 'paint.white', .006); at(b, -.55, .5, .3)
    c = Part().cyl((0, 0, 0), .05, .24, 'paint.coral' if seed % 2 else 'paint.teal', 10); c.cyl((0, 0, .24), .042, .05, 'paint.white', 10); at(c, .62, .62)
    o = Part().prism(rrect(.34, .24, .04, 2), .06, 'paint.navy', .01)
    for i in range(3): r = Part().prism(np.vstack([arc(.022, rad(-150), rad(-90), 2, (-.042, -.03)), arc(.022, rad(-90), rad(-30), 2, (.042, -.03)), arc(.024, rad(0), rad(180), 4, (0, .035))]), .045, 'paint.white', .008); r.box((0, -.038, -.002), (.045, .035, .049), 'paint.ink', 0); o.add(r.tf(rx(PI / 2) @ rz(0), (-.10 + i * .10, .03, .115)))
    at(o, .1, .1, .2); p = Part().lathe([(.10, 0), (.128, .018), (.122, .022), (.09, .008), (.001, .008)], 'paint.white', 12, ang=40); at(p, -.35, -.2); at(p, .55, -.05); [at(Part().lathe([(.03, 0), (.038, .09), (.03, .09), (.028, .02), (.001, .02)], m, 9, ang=30), du, dv) for du, dv, m in ((.35, .45, 'paint.sky'), (.2, -.45, 'paint.lemon'))]
    k = Part().prism(rrect(.22, .30, .01, 1), .028, 'paint.white', 0, bot=False); k.prism(rrect(.235, .315, .01, 1), .012, 'paint.blue', 0, bot=False); at(k, -.45, -.62, .5) if seed != 2 else at(Part().lathe([(.24, .01), (.22, .02), (.12, .03), (.11, .11), (.08, .13), (.001, .135)], 'paint.lemon', 14, ang=40).lathe([(.122, .03), (.116, .055)], 'paint.coral', 14), -.45, -.62)
    W.add(P, tag='野餐')


def resample3(E):
    E = A(E); out = []
    for a, b in zip(E, np.roll(E, -1, 0)): out += [a + (b - a) * t for t in (0, .25, .5, .75)]
    q = A(out); q[:, 2] = pl.height(q[:, 0], q[:, 1]) + .028; return q


# ---------------------------------------------------------------- 西门、围墙、路牌
def gates(W):
    P = Part(); x = -70.4; hy = 4.95
    for s in (-1, 1):
        y = s * hy; P.box((x, y, .0), (.86, .86, 1.0), 'stone.ashlar', .03, skip='b'); P.box((x, y, 1.0), (.98, .98, .11), 'stone.cope', .025); P.box((x, y, 1.11), (.56, .56, 2.10), 'paint.white', .03, skip='b'); P.box((x, y, 1.45), (.60, .60, .05), 'paint.blue', .01); P.box((x, y, 3.0), (.60, .60, .05), 'paint.blue', .01); P.box((x, y, 3.21), (.74, .74, .10), 'paint.white', .02); bits.globe(P, (x, y, 3.31), .20); W.cbox((x, y, 0), (.9, .9, 3.4))
        P.add(bits.sconce().tf(rz(PI / 2), (x + .28, y, 2.45))); P.add(bits.sconce().tf(rz(-PI / 2), (x - .28, y, 2.45)))
        q = [(x - .1, s * (hy + .43)), (x - .7, s * (hy + 2.0)), (x - 1.7, s * (hy + 3.4))]; wall(P, q[::s], .92, -.1, .30, 'stone.ashlar', cope=.05, ch=.09, dz=1., zref=0); W.cwall(q[::s], 1.1, -.1, .34)
    t = np.linspace(0, 1, 25); yy = -hy + 2 * hy * t; arcz = lambda r: 3.05 + r * np.sin(PI * t) ** .8
    for xx in (-.13, .13): P.tube(np.stack([np.full(25, x + xx), yy, arcz(1.95)], 1), .042, 'paint.white', 7); P.tube(np.stack([np.full(25, x + xx), yy, arcz(1.38)], 1), .034, 'paint.white', 6)
    A1, A2 = np.stack([np.full(25, x), yy, arcz(1.95)], 1), np.stack([np.full(25, x), yy, arcz(1.38)], 1)
    for i in range(2, 23): [P.tube([A2[i] + A([e, 0, 0]), A1[i + (1 if i % 2 else -1) * (1 if 2 < i < 22 else 0)] + A([e, 0, 0])], .014, 'paint.blue', 4, caps=False) for e in (-.13, .13)]; P.tube([A1[i] - A([.13, 0, 0]), A1[i] + A([.13, 0, 0])], .014, 'paint.white', 4, caps=False) if i % 3 == 0 else None
    P.add(bits.panel(3.3, .7219, 'sign.parkname', 'paint.blue', .05, .08, two=True).tf(rz(-PI / 2), (x, 0, 3.94))); [P.tube([(x, s * 1.4, 4.29), (x, s * 1.4, 4.36)], .016, 'paint.white', 5, caps=False) for s in (-1, 1)]; [P.tube([(x - .13, s * 1.4, 4.34), (x + .13, s * 1.4, 4.34)], .020, 'paint.white', 5) for s in (-1, 1)]
    for s in (-1, 1):       # 门两侧花坛
        o = [(x + .7, s * 6.0), (x + 3.4, s * 6.0), (x + 3.4, s * 7.7), (x + .7, s * 7.7)] if s > 0 else [(x + .7, -7.7), (x + 3.4, -7.7), (x + 3.4, -6.0), (x + .7, -6.0)]; tr = [q for q in pl.trees() if abs(q[1] - (x + 2)) < 2.2 and abs(q[2] - s * 6.8) < 1.6]; (not tr) and (bits.bed(P, o, .08, .40, .16, fl=('bloom', 'daisy', 'rape1', 'tuft2'), n=20, seed=5 + s), W.cbox((x + 2.05, s * 6.85, 0), (3.0, 2.0, .5)))
    # 南北口：两根矮柱
    for s in (-1, 1):
        for a in (-1, 1): xx, y = a * 4.4, s * 71.2; P.box((xx, y, 0), (.62, .62, 1.5), 'stone.plain', .03, skip='b'); P.box((xx, y, 1.5), (.76, .76, .11), 'stone.cope', .02); bits.globe(P, (xx, y, 1.61), .18); W.cbox((xx, y, 0), (.66, .66, 1.8))
        P.add(bits.panel(1.30, .2844, 'print.parkname', 'paint.blue', .03, .05).at(4.4 if False else -4.4, s * 71.2 + s * .345, 1.05, 0 if s > 0 else 180, .42)) if False else None
    # 围墙（东到坡脚为止）和压顶
    for q in ([(-72.55, 8.9), (-72.55, 72.55), (-4.75, 72.55)], [(4.75, 72.55), (33.8, 72.55)], [(-4.75, -72.55), (-72.55, -72.55), (-72.55, -8.9)], [(33.8, -72.55), (4.75, -72.55)]):
        z = [H(*p) for p in q]; wall(P, q, .58, -.1, .26, 'stone.plain', cope=.05, ch=.08, dz=1., ds=6., zref=0); W.cwall(q, 1.15, -.1, .3)
    for q in ([(46.6, 72.55), (51.4, 72.55)], [(51.4, -72.55), (46.6, -72.55)]): wall(P, q, .70, -.1, .26, 'stone.plain', cope=.05, ch=.08, dz=1., ds=6., zref=0); W.cwall(q, 1.15, -.1, .3)
    for s in (1, -1):       # 两端平台的外沿：接不上人行道的那一段用栏杆封住
        q = [(73.3, s * 72.7, G0), (85.05, s * 72.7, G0)][::-s]; gr.railing(P, q, post=2.35); W.cwall([(x_, y_) for x_, y_, _ in q], 1.4, -.1, .1)
    # 导览图、指路牌
    x, y = -59.9, -4.95; P.add(bits.boardstand('map', 1.86, 1.24, .62).at(x, y, H(x, y), 330)); W.cbox((x, y, 0), (2.3, .22, 2.1), 330)
    for x, y, arms in ((7.9, -8.1, [('dir_light', 90, 2.20), ('dir_stage', 170, 1.96), ('dir_wc', 200, 1.72), ('dir_play', 252, 1.48)]), (-7.4, -8.3, [('dir_play', 246, 2.20), ('dir_pond', 318, 1.96), ('dir_light', 90, 1.72)]), (-26.4, 4.3, [('dir_pond', 10, 2.20), ('dir_light', 90, 1.96)]), (71.2, 11.6, [('dir_pier', 20, 2.2), ('dir_light', 270, 1.96), ('dir_bridge', 340, 1.72)])):
        P.add(bits.signpost(arms).at(x, y, H(x, y))); W.ccyl((x, y, H(x, y) - .1), .12, 2.6, 6)
    # 寻猫启事贴在路牌柱上；林荫道上的小包地标，一路指向灯塔
    P.add(bits.panel(.30, .3818, 'print.cat', 'paint.white', .008, .012).at(-7.4, -8.24, 1.35, 20)); [P.rect('print.packet', [(x0 + .10, .17, .135), (x0 + .10, -.17, .135), (x0 + .44, -.17, .135), (x0 + .44, .17, .135)][::1], N=(0, 0, 1), r=1.) for x0 in gr.CROSS]
    # 灯塔打卡章台
    q = Part().box((0, 0, 0), (.44, .36, .92), 'wood.honey', .02, skip='b'); q.box((0, 0, .92), (.54, .46, .05), 'paint.blue', .015); q.add(bits.panel(.30, .30, 'print.stamp', 'paint.white', .012, .02).tf(None, (0, -.19, .60))); q.cyl((-.10, .02, .97), .035, .09, 'wood.dark', 8); q.ball((-.10, .02, 1.08), .038, 'wood.dark', 8, 5); q.box((.10, .02, .97), (.16, .12, .025), 'paint.coral', .006); P.add(q.at(33.0, 5.2, pl.CREST, 115)); W.cbox((33.0, 5.2, pl.CREST), (.5, .45, 1.), 115); W.add(P, tag='大门围墙路牌')


PICNIC = [(-10.6, 10.6, 20, 'ging1', 1), (-6.3, 14.2, 65, 'ging2', 2), (-13.6, 6.6, 100, 'ging2', 3), (22.6, 19.6, 270, 'ging1', 4)]


def build(W):
    playground(W); truck(W); toilet(W); fitness(W); drink(W); [picnic(W, *p) for p in PICNIC]; gates(W)
