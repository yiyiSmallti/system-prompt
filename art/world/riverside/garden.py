"""公园区（一）：荷花池、木栈桥、水亭、紫藤长廊、露天小剧场。"""
import math
import numpy as np

import bits
import ground as gr
import paint as tx
import plan as pl
from ground import H, along, coping, length, miter, railing, wall
from kit import A, PI, TAU, Part, arc, norm, rad, rx, ry, rz

ZD = .178           # 栈桥板面


def plank(P, c, u, hl, hw, z, mat='wood.deck', ch=.012):
    """一块板：u 是板长方向（XY 单位向量），顶面加两道长边倒角。"""
    c, u = A(c, float), A(u, float); v = A([-u[1], u[0]]); q = lambda a, b, h: (*(c + u * a + v * b), h); w = hw - ch
    P.quads(mat, [[q(-hl, -w, z), q(hl, -w, z), q(hl, w, z), q(-hl, w, z)]], ST=A([[[0, 0], [2 * hl, 0], [2 * hl, 1], [0, 1]]]))
    P.quads('wood.edge', [[q(-hl, -hw, z - .02), q(hl, -hw, z - .02), q(hl, -w, z), q(-hl, -w, z)], [q(hl, hw, z - .02), q(-hl, hw, z - .02), q(-hl, w, z), q(hl, w, z)]])


def deck_poly(P, ring, z, step=.2, along_y=True, mat='wood.deck'):
    """凸多边形平台铺板。"""
    r = A(ring, float); k = 0 if along_y else 1; lo, hi = r[:, k].min(), r[:, k].max(); n = int(round((hi - lo) / step)); w = (hi - lo) / n
    for i in range(n):
        m = lo + (i + .5) * w; ext = []
        for t in (m - w / 2 + .004, m + w / 2 - .004):
            a, b = r, np.roll(r, -1, 0); s = (a[:, k] - t) * (b[:, k] - t) < 0; e = a[s, 1 - k] + (t - a[s, k]) / (b[s, k] - a[s, k]) * (b[s, 1 - k] - a[s, 1 - k]); ext.append((e.min(), e.max()) if len(e) else (0, 0))
        a, b = min(ext[0][0], ext[1][0]), max(ext[0][1], ext[1][1])
        if b - a < .1: continue
        c = (m, (a + b) / 2) if along_y else ((a + b) / 2, m); plank(P, c, (0, 1) if along_y else (1, 0), (b - a) / 2, w / 2 - .005, z, mat)


# ---------------------------------------------------------------- 荷花池
def flower(P, x, y, z, k, col, seed):
    """荷花：三层花瓣加花心。"""
    g = np.random.default_rng(seed); P.tube([(x + .03, y, -.5), (x + .01, y, (z - .5) / 2), (x, y, z)], .012, 'paint.leafg', 4, caps=False)
    for n, L, tilt, a0 in ((8, .19, .42, 0), (7, .165, .80, .4), (5, .12, 1.12, .2)):
        for i in range(n):
            a = a0 + i * TAU / n + g.uniform(-.08, .08); d = A([math.cos(a), math.sin(a), 0]); s = A([-d[1], d[0], 0]); up = A([0, 0, 1.]); c = A([x, y, z]); f = lambda r, h, w: c + (d * (r * math.cos(tilt) + .015) + up * (r * math.sin(tilt) + h)) * k + s * w * k
            q = [f(0, 0, 0), f(L * .62, .0, -.062), f(L, .03, 0), f(L * .62, .0, .062)]; m = f(L * .6, -.022, 0); nn = norm(-d * math.sin(tilt) + up * math.cos(tilt) + up * .35)
            for T in ((q[0], q[1], m), (q[1], q[2], m), (q[2], q[3], m), (q[3], q[0], m)):
                t = A(T); c_ = np.cross(t[1] - t[0], t[2] - t[0]) @ nn; t = t if c_ > 0 else t[::-1]; P.emit(col, [t], [nn], r=.96, g=.12); P.emit(col, [t[::-1]], [norm(nn + d * .6)], r=.86, g=.12)
    P.lathe([(.001, z + .0), (.034 * k, z + .03 * k), (.040 * k, z + .065 * k), (.001, z + .07 * k)], 'paint.yellow', 8, (x, y, 0))


def cup(r, tone):
    """挺出水面的荷叶：浅碗形，贴荷叶图（绕开贴图上的缺口），法线朝上，正反面都透着光。"""
    q = Part().lathe([(.012, -.27 * r), (r * .45, -.16 * r), (r * .86, .0), (r, .05)], 'paint.lotus1', 10, ang=60, r=tone, g=.15, flip=True); u0, v0, u1, v1 = tx.atlas('leaf.lotus', (0, 0, 1, 1))
    for e in q.b:
        x, y = e[1][..., 0], e[1][..., 1]; c = np.arctan2(y.mean(1), x.mean(1))[:, None]; a = c % TAU + (np.arctan2(y, x) - c + PI) % TAU - PI; t = .20 + a / TAU * (TAU - .40); d = np.hypot(x, y) / r * .455
        e[0] = 'leaf.lotus'; e[3] = np.stack([u0 + (u1 - u0) * (.5 + d * np.cos(t)), v0 + (v1 - v0) * (.5 + d * np.sin(t))], -1)
    return q


def pond(W):
    P = Part(); from river import quad_grid
    quad_grid(P, 'water', -58.2, -15.6, 22.0, 50.2, -.22, 6.); g = np.random.default_rng(21); BW = A(pl.BOARDWALK)
    c = np.stack([g.uniform(-58, -16, 5200), g.uniform(23, 49.5, 5200)], 1); f = pl.pond(c[:, 0], c[:, 1]); d = pl.polyline(c[:, 0], c[:, 1], BW)[0]; dp = np.hypot(c[:, 0] - pl.PAVILION[0], c[:, 1] - pl.PAVILION[1])
    # 岸石
    k = np.where((f < -.12) & (f > -.75) & (d > 1.75))[0]; keep = []
    for i in k:
        if all(np.hypot(*(c[i] - c[j])) > 1.05 for j in keep): keep.append(i)
    keep = [i for i in keep if math.sin(c[i, 0] * .7) + math.sin(c[i, 1] * .9 + 1) > -.55][:46]
    for n, i in enumerate(keep): r = g.uniform(.2, .52); P.rock((c[i, 0], c[i, 1], -.24 + r * .12), r, 'stone.plain', n, k3=(1.15, 1, .72))
    # 荷叶：贴水的一层和挺出来的一层
    ok = np.where((f < -1.25) & (d > 1.62) & (dp > 3.15) & (np.sin(c[:, 0] * .42 + 1.2 * np.sin(c[:, 1] * .31)) + np.sin(c[:, 1] * .5 + 1.1) > -.35))[0]; pads = []; R = g.uniform(.26, .52, len(c))
    for i in ok:
        if len(pads) >= 175: break
        if all(np.hypot(*(c[i] - c[j])) > (R[i] + R[j]) * .98 for j in pads): pads.append(i)
    for n, i in enumerate(pads):
        a = g.uniform(0, TAU); r = R[i] * 1.18; q = [(c[i, 0] + r * math.cos(a + b), c[i, 1] + r * math.sin(a + b), -.205) for b in (-2.356, -.785, .785, 2.356)]; P.rect('leaf.lotus', q, N=(0, 0, 1), r=1.)
    # 四片荷叶田：叶子叠着叶子，中间留出水面和鸭子游的地方
    F = np.min([np.hypot(c[:, 0] - x, c[:, 1] - y) / r for x, y, r in ((-51.6, 41.0, 4.2), (-23.6, 31.4, 4.0), (-27.6, 43.8, 3.8), (-48.6, 26.8, 3.0))], 0); field = np.where((F < 1 + .16 * np.sin(c[:, 0] * 2.1) * np.sin(c[:, 1] * 1.7)) & (f < -.95) & (d > 1.6) & (dp > 3.1))[0]
    more, top = [], [i for i in ok if i not in set(pads)][:400:14][:26]
    for i in field:
        if i not in set(pads) and all(np.hypot(*(c[i] - c[j])) > (R[i] + R[j]) * .74 for j in pads + more): more.append(i)
    for n, i in enumerate(more): a = g.uniform(0, TAU); r = R[i] * 1.18; P.rect('leaf.lotus', [(c[i, 0] + r * math.cos(a + b), c[i, 1] + r * math.sin(a + b), -.201 + .004 * (n % 4)) for b in (-2.356, -.785, .785, 2.356)], N=(0, 0, 1), r=1.)
    tall = []
    for i in field[::-1]:
        if len(tall) < 74 and all(np.hypot(*(c[i] - c[j])) > .62 for j in tall): tall.append(i)
    for n, i in enumerate(top + tall):
        x, y = c[i]; big = n >= len(top); h = g.uniform(.22, .78) if big else g.uniform(.10, .42); r = g.uniform(.30, .50) if big else g.uniform(.24, .40); al, be = g.uniform(-.30, .30, 2)
        P.add(cup(r, g.uniform(.86, 1.)).tf(rx(al) @ ry(be) @ rz(g.uniform(0, TAU)), (x, y, h))); P.tube([(x + .04, y, -.5), (x, y, h - .26 * r)], .011, 'paint.leafg', 4, caps=False)
    bloom = [i for i in field if all(np.hypot(*(c[i] - c[j])) > .34 for j in tall)][::7][:18]
    for n, i in enumerate(list(ok[5::max(1, len(ok) // 34)][:26]) + bloom):
        x, y = c[i]; z = g.uniform(.12, .52) if n < 26 else g.uniform(.45, .95); col = ('paint.lpink', 'paint.lwhite', 'paint.lpink', 'paint.pink')[n % 4]
        if n % 4 == 3: P.tube([(x + .03, y, -.5), (x, y, z)], .011, 'paint.leafg', 4, caps=False); P.lathe([(.012, z - .02), (.055, z + .04), (.045, z + .11), (.002, z + .18)], 'paint.rose', 7, (x, y, 0), ang=50, g=.12)
        else: flower(P, x, y, z, g.uniform(.95, 1.35), col, n)
    # 水边的菖蒲
    k = np.where((f < -.1) & (f > -.9) & (d > 2.2) & (np.sin(c[:, 0] * .9 + 2) + np.sin(c[:, 1] * .8) > .75))[0][:46]
    for i in k: s = g.uniform(.5, .85); P.card('leaf.' + ('reed1', 'tall', 'cattail')[i % 3], (c[i, 0], c[i, 1], -.40), (.62, .72, .5)[i % 3] * s, (1.9, 1.1, 1.8)[i % 3] * s, yaw=g.uniform(0, PI), cross=2, sway=.6, rows=2, r=(.7, 1.))
    W.add(P, tag='荷花池')
    # 一家子鸭：绕着水心慢慢游（原点在圆心）
    q = Part()
    for i, (r, a, k_, b, w) in enumerate(((2.3, 0, 1., 'paint.white', 'paint.lwhite'), (2.35, -.36, .5, 'paint.lemon', 'paint.yellow'), (2.15, -.58, .5, 'paint.lemon', 'paint.yellow'), (2.4, -.80, .46, 'paint.lemon', 'paint.yellow'))):
        D = Part(); D.ball((0, .02, .07), .2, b, 12, 7, (.78, 1.25, .62)); D.ball((0, -.22, .30), .095, b, 10, 6); D.tube([(0, -.14, .12), (0, -.21, .22), (0, -.22, .30)], [.085, .065, .06], b, 8); D.prism([(-.035, 0), (.035, 0), (.028, .10), (-.028, .10)], .022, 'paint.orange', 0, M=rz(PI), t=(0, -.30, .27)); D.lathe([(.001, 0), (.09, 0), (.001, .16)], b, 7, (0, .22, .12), R=rx(-.9))
        for s in (-1, 1): D.ball((s * .13, .05, .11), .13, w, 8, 5, (.35, 1.15, .55)); D.ball((s * .07, -.265, .335), .014, 'paint.ink', 6, 4)
        q.add(D.tf(rz(a + PI), (r * math.cos(a), r * math.sin(a), 0), k_))
    W.move('A_ducks', q, -46.6, 33.4, -.22)
    xs = np.arange(-62, -12, .5); ys = np.arange(18, 55, .5); X, Y = np.meshgrid(xs, ys); gr.fence(W, pl.pond(X, Y), xs, ys, .08, lambda x, y: pl.polyline(x, y, BW)[0] < 1.12, 1.3, -.4)


def boardwalk(W):
    P = Part(); B = A(pl.BOARDWALK); hw = 1.2
    for k, (a, b) in enumerate(zip(B[:-1], B[1:])):
        L = np.linalg.norm(b - a); d = (b - a) / L; n = int(round(L / .205)); u = A([-d[1], d[0]])
        for i in range(n):
            if (k and i * L / n < .82) or (k < len(B) - 2 and L - (i + 1) * L / n < .82): continue
            plank(P, a + d * (i + .5) * L / n, u, hw, L / n / 2 - .005, ZD)
    for v in B[1:-1]: ring = arc(1.66, PI / 8, TAU + PI / 8, 8, v)[:-1]; deck_poly(P, ring, ZD + .014, .205); P.sweep(np.c_[ring, np.full(8, ZD - .13)], [(-.06, 0), (.04, 0), (.04, .15), (-.06, .15)], 'wood.dark', closed=True)
    _, m = miter(B, False)
    for s in (-1, 1): e = B + m * s * hw; P.sweep(np.c_[e, np.full(len(e), ZD - .16)], [(-.05, 0), (.05, 0), (.05, .15), (-.05, .15)], 'wood.dark')
    for s in np.arange(.8, length(B), 2.05):
        c = along(B, s); d = norm(along(B, min(s + .1, length(B))) - along(B, max(s - .1, 0))); u = A([-d[1], d[0]])
        for q in (-1, 1): p = c + u * q * .98; P.cyl((p[0], p[1], -1.15), .085, 1.31, 'wood.dark', 7, bev=0, cap='')
    # 矮栏杆：通亭子的那一段留口
    k = 1.12; L, R = B + m * -k, B + m * k; z3 = lambda q: np.c_[q, np.full(len(q), ZD)]; runs = [L, np.vstack([R[:2], R[2:3], [(R[2, 0], 33.30)]]), np.vstack([[(R[3, 0], 35.90)], R[3:]])]
    for q in runs: railing(P, z3(A(q)), .74, 1.75, mat='wood.dark', top='wood.honey', low=(.38,)); W.cwall(q, 1.35, -.4, .08)
    for y in (B[0][1] + .25, B[-1][1] - .25):
        for s in (-1, 1): x = (B[0][0] if y < 30 else B[-1][0]) + s * 1.12; P.box((x, y, .0), (.15, .15, 1.16), 'wood.dark', .015); bits.globe(P, (x, y, 1.16), .10)
    W.add(P, tag='木栈桥')
    for a, b in zip(B[:-1], B[1:]):
        c = (a + b) / 2; L = np.linalg.norm(b - a); d = (b - a) / L; W.col.box((c[0], c[1], ZD - .15), (L + .9, 2.4, .3), 'paint.white', 0, R=np.stack([[d[0], d[1], 0], [-d[1], d[0], 0], [0, 0, 1.]], 1), mid=True, skip='b')


def pavilion(W):
    """六角水亭：蓝瓦顶、木柱、三面坐凳，西面接栈桥。"""
    P = Part(); cx, cy = pl.PAVILION; hx = lambda r, z, c=(0, 0): np.c_[arc(r, PI / 6, TAU + PI / 6, 6, c)[:-1], np.full(6, z)]
    ring = hx(2.8, 0)[:, :2]; deck_poly(P, ring, ZD + .028, .21); P.sweep(np.c_[ring, np.full(6, ZD - .168)], [(-.07, 0), (.05, 0), (.05, .20), (-.07, .20)], 'wood.dark', closed=True)
    for q in hx(2.3, 0): P.cyl((q[0], q[1], -1.2), .13, 1.25, 'stone.plain', 8, bev=0, cap=''); P.lathe([(.17, ZD + .02), (.17, ZD + .14), (.12, ZD + .18), (.08, ZD + .185)], 'stone.cope', 10, (q[0], q[1], 0), ang=30); P.cyl((q[0], q[1], ZD + .16), .09, 2.42, 'wood.dark', 10, bev=0, cap='')
    P.sweep(hx(2.3, 2.52), [(-.07, 0), (.07, 0), (.07, .2), (-.07, .2)], 'wood.dark', closed=True); P.sweep(hx(2.3, 2.12), [(-.03, 0), (.03, 0), (.03, .07), (-.03, .07)], 'wood.honey', closed=True)
    for a, b in zip(hx(2.3, 0), np.roll(hx(2.3, 0), -1, 0)):
        for t in np.linspace(.12, .88, 6): p = a + (b - a) * t; P.box((p[0], p[1], 2.18), (.03, .03, .35), 'wood.honey', 0, skip='bt', R=rz(math.atan2(*(b - a)[[1, 0]])))
    prof = []
    for i in range(7): t0, t1 = i / 7, (i + 1) / 7; f = lambda t: (3.35 * (1 - t) + .16 * t, 2.60 + 1.62 * (t * .55 + .45 * t * t)); a, b = f(t0), f(t1); prof += [(a[0], a[1]), (a[0] - .012, a[1] + .055), (b[0] + .02, b[1] + .035)]
    L = Part(); M = rz(PI / 6)
    for i in range(7): L.lathe(prof[i * 3:i * 3 + 2], 'paint.navy', 6, ang=5); L.lathe(prof[i * 3 + 1:i * 3 + 3], 'paint.blue', 6, ang=5)
    L.lathe([(3.35, 2.60), (.001, 2.89)], 'wood.honey', 6, ang=5, flip=True); P.add(L.tf(M))
    for q in hx(1, 0):
        a = math.atan2(q[1], q[0]); t = np.linspace(0, 1, 6); P.tube(np.stack([(3.43 * (1 - t) + .14 * t) * math.cos(a), (3.43 * (1 - t) + .14 * t) * math.sin(a), 2.68 + 1.62 * (t * .55 + .45 * t * t) + .05 * (1 - t) ** 4], 1), .055, 'paint.navy', 6)
        P.ball((3.45 * math.cos(a), 3.45 * math.sin(a), 2.76), .075, 'paint.white', 8, 5)
    P.lathe([(.24, 4.14), (.26, 4.22), (.12, 4.28), (.12, 4.34), (.17, 4.42), (.12, 4.52), (.001, 4.70)], 'paint.brass', 12, ang=35)
    # 坐凳靠栏（留西口）
    V = hx(2.3, 0); V2 = hx(1.88, 0)
    for i in range(6):
        a, b = V[i], V[(i + 1) % 6]; mid = (a + b) / 2
        if mid[0] < -1.5: continue
        an = math.atan2(*(b - a)[[1, 0]]); c, u = (V2[i] + V2[(i + 1) % 6]) / 2, norm(b - a); Lb = np.linalg.norm(V2[i] - V2[(i + 1) % 6]) - .10; inn = -norm(mid)
        for j in range(3): P.box(c + inn * (-.14 + j * .14) + A([0, 0, ZD + .43]), (Lb - .08 * j, .128, .04), 'wood.honey', .01, R=rz(an))
        for s in (-1, 1): P.box(c + u * s * (Lb / 2 - .22) + A([0, 0, ZD]), (.08, .34, .43), 'wood.dark', .01, R=rz(an), skip='b')
        for h in (.78, .98): P.tube([a + A([0, 0, ZD + h]), b + A([0, 0, ZD + h])], .022 if h > .9 else .016, 'wood.honey', 5, caps=False)
        for t in np.linspace(.14, .86, 6): p = a + (b - a) * t; P.box((p[0], p[1], ZD + .62), (.028, .028, .36), 'wood.dark', 0, R=rz(an), skip='bt')
        W.cwall([(cx + a[0], cy + a[1]), (cx + b[0], cy + b[1])], 1.4, -.3, .1); p = c + inn * 0; W.col.box((cx + p[0], cy + p[1], ZD), (Lb, .42, .45), 'paint.white', 0, R=rz(an), skip='b')
    # 吊灯和风铃
    P.tube([(0, 0, 2.90), (0, 0, 2.42)], .010, 'paint.navy', 4, caps=False); P.lathe([(.05, 2.16), (.13, 2.20), (.15, 2.30), (.11, 2.40), (.03, 2.43)], 'lamp.lwarm', 10, ang=60, bot=True); P.lathe([(.12, 2.395), (.16, 2.39), (.03, 2.47)], 'paint.navy', 10, ang=20)
    q = hx(3.0, 0)[1]; P.tube([(q[0] * .98, q[1] * .98, 2.66), (q[0] * .98, q[1] * .98, 2.42)], .005, 'paint.white', 3, caps=False); P.lathe([(.055, 2.30), (.055, 2.37), (.02, 2.42), (.001, 2.42)], 'paint.aqua', 9, (q[0] * .98, q[1] * .98, 0), ang=40); P.tube([(q[0] * .98, q[1] * .98, 2.42), (q[0] * .98, q[1] * .98, 2.20)], .003, 'paint.white', 3, caps=False); P.box((q[0] * .98, q[1] * .98, 2.06), (.05, .006, .16), 'paint.lpink', 0)
    W.add(P, cx, cy, 0, tag='水亭'); W.col.prism([(cx + a, cy + b) for a, b, _ in hx(2.8, 0)], .3, 'paint.white', t=(0, 0, ZD - .28), bot=False)
    for q in hx(2.3, 0): W.ccyl((cx + q[0], cy + q[1], 0), .16, 2.8, 6)


# ---------------------------------------------------------------- 紫藤长廊
def pergola(W):
    P = Part(); G = pl.PERGOLA; x0, x1, yc = G['x0'], G['x1'], G['y']; g = np.random.default_rng(31); X = np.linspace(x0 + .6, x1 - .6, 7); hy = 1.62; zg = .12
    for i, x in enumerate(X):
        for s in (-1, 1):
            y = yc + s * hy; P.box((x, y, zg - .05), (.46, .46, .62), 'stone.plain', .025, skip='b'); P.box((x, y, zg + .57), (.54, .54, .07), 'stone.cope', .015); P.box((x, y, zg + .64), (.17, .17, 2.0), 'paint.white', .02, skip='bt'); W.cbox((x, y, 0), (.5, .5, 2.9))
            for d in (-1, 1): P.tube([(x, y, 2.18), (x + d * .20, y, 2.42), (x + d * .48, y, 2.62)], .035, 'paint.white', 5, caps=False)
            if (i + (s > 0)) % 2 == 0:      # 老藤绕柱
                t = np.linspace(0, 1, 18); a = t * TAU * 1.7 + i; P.tube(np.stack([x + (.17 + .02 * np.sin(a * 2)) * np.cos(a) + (1 - t) ** 3 * .28 * s, y + (.17 + .02 * np.cos(a * 3)) * np.sin(a) + (1 - t) ** 3 * .22 * s, .0 + t * 2.85 + .02], 1), .055 - .022 * t, 'paint.bark', 6)
    for s in (-1, 1): P.box(((x0 + x1) / 2, yc + s * hy, 2.62), (x1 - x0 + .5, .13, .18), 'paint.white', .02)
    n = 35
    for i in range(n):
        x = x0 + .1 + (x1 - x0 - .2) * i / (n - 1); e = 2.25; P.prism([(-e, .12), (-e + .05, .05), (-e + .22, 0), (e - .22, 0), (e - .05, .05), (e, .12), (e, .16), (-e, .16)], .07, 'wood.honey', 0, M=A([[0, 0, 1.], [1, 0, 0], [0, 1, 0]]), t=(x - .035, yc, 2.80))
    for y in np.linspace(yc - 1.95, yc + 1.95, 6): P.box(((x0 + x1) / 2, y, 2.96), (x1 - x0 + .3, .045, .045), 'wood.honey', 0)
    # 顶上的叶子、垂下的花穗
    for i in range(210):
        x, y = g.uniform(x0 - .2, x1 + .2), yc + g.uniform(-2.25, 2.25); z = 3.03 + g.uniform(0, .26); a = g.uniform(0, TAU); w, h = g.uniform(1.0, 1.5), g.uniform(.75, 1.1); t1, t2 = g.uniform(-.30, .30, 2); M = rz(a) @ rx(t1) @ ry(t2); q = A([(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)]) @ M.T + A([x, y, z]); P.rect('leaf.wistleaf', q, N=norm(A([math.cos(a) * .25, math.sin(a) * .25, 1.])), r=1., g=.12)
    for s in (-1, 1):
        for i in range(40): x = x0 + (x1 - x0) * (i + g.uniform(.2, .8)) / 40; bits.hang(P, 'wistleaf', (x, yc + s * (2.28 + g.uniform(-.06, .1)), 3.16 + g.uniform(0, .12)), g.uniform(.9, 1.3), g.uniform(.5, .8), out=(0, s, .6), sway=.18, rows=1)
    m = 0
    for i in range(330):
        x = g.uniform(x0, x1); e = g.random() < .52; y = yc + (math.copysign(g.uniform(1.72, 2.2), g.random() - .5) if e else g.uniform(-1.6, 1.6)); L = g.uniform(.65, 1.25) if e else g.uniform(.40, .72)
        if abs(x + 41) < 1.35: L = min(L, .5)
        if e or i % 3: x = x0 + .1 + (x1 - x0 - .2) * round((x - x0 - .1) / (x1 - x0 - .2) * (n - 1)) / (n - 1) + g.uniform(-.03, .03); z = 2.84
        else: y = yc - 1.95 + .78 * round((y - yc + 1.95) / .78); z = 3.0
        bits.hang(P, 'wist1' if i % 2 else 'wist2', (x, y, z + g.uniform(-.02, .06)), .30 * (.8 + .35 * L), L, yaw=g.uniform(0, PI), out=(0, .5 * (1 if y > yc else -1), .9), sway=.42, rows=2, cross=2, r=(.86, 1.)); m += 1
    for x in pl.PERG_LAMP: P.tube([(x, yc, 2.84), (x, yc, 2.40)], .008, 'paint.navy', 4, caps=False); P.lathe([(.055, 2.12), (.095, 2.16), (.095, 2.34), (.03, 2.40)], 'lamp.lwarm', 8, (x, yc, 0), ang=30, bot=True); P.lathe([(.10, 2.335), (.125, 2.34), (.03, 2.43)], 'paint.navy', 8, (x, yc, 0), ang=20)
    # 柱间的石条凳
    for i in (0, 1, 2, 4, 5):
        xm = (X[i] + X[i + 1]) / 2; s = 1 if i % 2 == 0 else -1
        if abs(xm + 41) < 1.6: continue
        y = yc + s * 1.62; P.box((xm, y, zg + .32), (2.3, .44, .10), 'wood.honey', .018)
        for d in (-.85, .85): P.box((xm + d, y, zg - .02), (.26, .36, .34), 'stone.plain', .02, skip='b')
        W.cbox((xm, y, 0), (2.3, .46, .55))
    W.add(P, tag='紫藤长廊')


# ---------------------------------------------------------------- 露天小剧场
def theatre(W):
    T = pl.THEATRE; cx, cy = T['c']; h = T['half']; r0, rise = T['r0'], T['rise']; P = Part(); G0 = pl.G0; AI = [rad(-50), 0., rad(50)]
    for k in range(T['rows']):
        r = r0 + k; z0 = G0 + k * rise; z1 = z0 + rise; n = 26 + 2 * k; L = lambda prof, m, a0=-h, a1=h, nn=n, **q: P.lathe(prof, m, nn, (cx, cy, 0), a0=a0, a1=a1, ang=20, **q)
        L([(r + 1.0, z1 - .035), (r + .50, z1 - .035)], 'grass', r=-1.) if k < 5 else L([(r + 1.09, z1 - .03), (r + 1.09, z1 + .006), (r + .485, z1)], 'stone.slab', r=1.); L([(r + .50, z1 - .035), (r + .485, z1)], 'stone.edge') if k < 5 else None; L([(r + .485, z1), (r - .005, z1)], 'stone.slab', r=1.); L([(r - .005, z1), (r - .03, z1 - .025)], 'stone.edge', r=1.); L([(r - .03, z1 - .025), (r - .03, z1 - .10), (r, z1 - .10)], 'stone.cope'); L([(r, z1 - .10), (r, z0 - .04)], 'stone.plain')
        # 木坐面
        for a0, a1 in ((-h + .10, AI[0] - .13), (AI[0] + .14, -.14), (.14, AI[2] - .14), (AI[2] + .13, h - .10)):
            if (k + (a0 > -.5) + (a0 > .5)) % 2: continue
            for j in range(3): b = r + .05 + j * .135; P.lathe([(b + .122, z1), (b + .122, z1 + .035), (b, z1 + .035), (b, z1)], 'wood.honey', 7, (cx, cy, 0), a0=a0, a1=a1, ang=20); [P.quads('wood.honey', [[(cx + v * math.cos(a), cy + v * math.sin(a), z) for v, z in ((b, z1), (b + .122, z1), (b + .122, z1 + .035), (b, z1 + .035))][::o]]) for a, o in ((a0, 1), (a1, -1))]
        # 过道小台阶
        for a in AI:
            d = A([math.cos(a), math.sin(a)]); M = rz(a)
            for j in (0, 1): rc = r - .5 + j * .333; P.box((cx + d[0] * rc, cy + d[1] * rc, z0 - .03), (.333 + (.0 if j else 0), 1.24, .03 + .15 * (j + 1)), 'stone.plain', .014, R=M, skip='br', top='stone.slab')
    col = lambda *q: W.col.lathe(*q[:-1], 'paint.white', q[-1], (cx, cy, 0), a0=-h, a1=h)
    for k in range(T['rows']): r = r0 + k; z0 = G0 + k * rise; col([(r + (1.02 if k < 5 else 1.16), z0 + rise), (r, z0 + rise), (r, z0 - .05)], 13)
    for a in AI:
        d, u = A([math.cos(a), math.sin(a), 0]), A([-math.sin(a), math.cos(a), 0]); c = A([cx, cy, 0]); q = lambda r, s, z: c + d * r + u * s * .66 + A([0, 0, z]); W.cquad(q(4.4, -1, G0), q(10.4, -1, G0 + 2.7), q(10.4, 1, G0 + 2.7), q(4.4, 1, G0))
        for s in (-1, 1): e = [q(4.4, s, G0 - .1), q(10.4, s, G0 + 2.6), q(10.4, s, G0 + 2.7), q(4.4, s, G0)]; W.cquad(*(e if s < 0 else e[::-1]))
    # 翼墙
    for sg in (1, -1):
        d, nn = gr.wing(sg); s = [5.2, 5.5, 11.3, 12.9, 17.6]; z = [.98, 1.12, 3.40, 3.40, .78]; p = [gr.TC + d * v + nn * .225 for v in s]; o = 1 if sg > 0 else -1; wall(P, p[::o], z[::o], -.15, .41, 'stone.ashlar', cope=.05, ch=.10, dz=.9, zref=0); W.cwall(p[::o], (A(z) + .4)[::o], -.3, .45); e = p[0]; P.box((e[0], e[1], -.1), (.62, .62, 1.24), 'stone.plain', .025, skip='b', yaw=90 - math.degrees(sg * h)); P.box((e[0], e[1], 1.14), (.74, .74, .10), 'stone.cope', .02, yaw=90 - math.degrees(sg * h)); bits.globe(P, (e[0], e[1], 1.24), .16); W.cbox((e[0], e[1], 0), (.66, .66, 1.6), 90 - math.degrees(sg * h))
    # 舞台
    sx, sy = 8.2, cy; ring = arc(2.95, 0, TAU, 28, (sx, sy))[:-1]; deck_poly(P, ring, G0 + .32, .21, along_y=True, mat='wood.honey'); P.sweep(np.c_[ring, np.full(28, G0 - .04)], [(-.17, 0), (.06, 0), (.06, .345), (.03, .39), (-.17, .39)], 'paint.white', closed=True, mats=[None, 'paint.white', 'paint.white!', 'paint.white', 'paint.white']); P.sweep(np.c_[ring, np.full(28, G0 + .10)], [(.055, 0), (.075, 0), (.075, .035), (.055, .035)], 'lamp.lwarm', closed=True, mats=['lamp.lwarm', 'lamp.lwarm', 'lamp.lwarm', None])
    P.box((sx - 3.12, sy, G0 - .03), (.42, 2.2, .19), 'wood.dark', .015, skip='b', top='wood.honey'); W.col.cyl((sx, sy, G0 - .1), 2.98, .42, 'paint.white', 16, bev=0, cap='t'); W.cquad((sx - 3.75, sy - 1.1, G0), (sx - 2.7, sy - 1.1, G0 + .32), (sx - 2.7, sy + 1.1, G0 + .32), (sx - 3.75, sy + 1.1, G0))
    for s in (-1, 1):
        x, y = sx - 1.9, sy + s * 3.15; P.box((x, y, G0 - .05), (.5, .5, .2), 'paint.navy', .02, skip='b'); W.cbox((x, y, 0), (.5, .5, 4.))
        for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)): P.tube([(x + a * .13, y + b * .13, G0 + .1), (x + a * .13, y + b * .13, G0 + 4.05)], .024, 'paint.white', 5)
        for i in range(8): z = G0 + .3 + i * .47; P.tube([(x - .13, y - .13, z), (x + .13, y - .13, z + .235), (x + .13, y + .13, z + .47), (x - .13, y + .13, z + .235), (x - .13, y - .13, z)], .010, 'paint.lgray', 3, caps=False)
        B = Part().box((0, 0, 0), (.46, .40, .74), 'paint.char', .025); [B.lathe([(r + .02, 0), (r + .015, .035), (r, .03), (r * .5, .012), (.001, .008)], 'paint.dgray', 12, (0, -.198, z), R=rx(PI / 2), ang=40) for r, z in ((.16, .27), (.08, .55))]; P.add(B.at(sx + 1.0, sy + s * 2.25, G0 + .32, 90 - s * 22))
    x = sx - 1.9; P.box((x, sy, G0 + 3.92), (.30, 6.5, .055), 'paint.white', .01); P.box((x, sy, G0 + 4.22), (.30, 6.5, .055), 'paint.white', .01)
    for i in range(13): y = sy - 3.1 + i * 6.2 / 12; P.tube([(x + .12, y, G0 + 3.96), (x + .12, y + .258, G0 + 4.24), (x + .12, y + .516, G0 + 3.96)], .012, 'paint.lgray', 4, caps=False) if i < 12 else None
    P.add(bits.panel(4.9, .674, 'sign.banner', 'paint.navy', .04, .06, 'paint.navy', two=True).at(x, sy, G0 + 3.555, 90))
    for y in (-2.6, -1.0, 1.0, 2.6): q = Part().lathe([(.05, -.16), (.075, -.10), (.09, .12), (.08, .12)], 'paint.char', 10, ang=30, bot=True); q.lathe([(.08, .10), (.001, .10)], 'lamp.lwarm', 10); P.add(q.tf(ry(PI / 2 + .75), (x + .24, sy + y, G0 + 4.02)))
    m = (sx + 1.2, sy); P.cyl((m[0], m[1], G0 + .32), .14, .03, 'paint.char', 12); P.tube([(m[0], m[1], G0 + .34), (m[0], m[1], G0 + 1.62)], .011, 'paint.dgray', 5); P.tube([(m[0], m[1], G0 + 1.60), (m[0] - .07, m[1], G0 + 1.70)], .016, 'paint.char', 6); P.ball((m[0] - .09, m[1], G0 + 1.73), .035, 'paint.lgray', 8, 5)
    q = Part().prism(np.vstack([arc(.19, rad(150), rad(390), 9), arc(.145, rad(-20), rad(200), 8, (0, .27))]), .10, 'paint.dbrown', .015, bot=False); q.box((0, .72, .0), (.10, .66, .07), 'paint.dbrown', .012, skip='b'); P.add(q.tf(rz(.9), (sx - .7, sy - 1.5, G0 + .325))); P.lathe([(.15, .44), (.17, .47), (.15, .50), (.001, .50)], 'paint.rose', 12, (sx + .2, sy + .95, G0 + .32), bot=True); [P.tube([(sx + .2 + .17 * math.cos(a), sy + .95 + .17 * math.sin(a), G0 + .32), (sx + .2 + .10 * math.cos(a), sy + .95 + .10 * math.sin(a), G0 + .80)], .012, 'wood.dark', 4) for a in (.4, 2.0, 3.5, 5.1)]
    P.add(bits.boardstand('theatre', .56, .76, .55).at(1.9 + 1.4, cy + 3.0, H(3.3, cy + 3.0), 285)); W.cbox((3.3, cy + 3.0, 0), (.95, .22, 1.7), 285)
    W.add(P, tag='小剧场')


def build(W):
    pond(W); boardwalk(W); pavilion(W); pergola(W); theatre(W)
