"""跟剧情对位的小件：小码头边倒扣的旧船和马灯、灯塔背风面压唱片的扁石头。位置都写在最上面，layout.py 的点位和灯从这里取。"""
import math
import numpy as np
from scipy.interpolate import PchipInterpolator as Pch
from scipy.spatial import ConvexHull

import paint as tx
import plan as pl
from kit import A, PI, TAU, Part, norm, rad, rz, yaw_m
from landmark import ZT

PZ = pl.PLAT
BOAT = (70.80, 22.95, 176)              # 旧船：中心和船头朝向（船头朝南，离驳岸石 20 厘米）
POST = (70.13, 24.64, 178)              # 挂马灯的矮木桩，挑钩朝南
STONE = (25.4, 1.5); STONE_H = .46; STONE_YAW = 295      # 扁石头：石面高度、朝外的方向（背对灯塔）
L = 2.9                                 # 船长


def at(x, y):
    """船身上的点（自己的坐标）→ 平面坐标。"""
    p = yaw_m(BOAT[2]) @ A([x, y, 0.]); return float(BOAT[0] + p[0]), float(BOAT[1] + p[1])


SEAT_Z = PZ + .497                      # 船底板面
SEAT = at(.18, .60)                     # 坐在船底板靠水的一边
MARK = .80                              # 铅笔印离船中多远（朝船尾）
LAMP = (POST[0] + .25 * math.sin(rad(POST[2])), POST[1] + .25 * math.cos(rad(POST[2])), PZ + .74)      # 马灯灯芯


# ---------------------------------------------------------------- 掉漆
def worn(s, w, g):
    """木板上的磨损：s 顺着木板，w 横着，单位米。大块顺着木纹拉长，边上带碎的。"""
    v = np.zeros((len(s), len(w))); q = lambda t: t * t * (3 - 2 * t)
    for fs, fw, k in ((1.9, 6.5, 1.), (5.2, 17., .62), (15., 39., .36)):
        T = g.uniform(-1, 1, (int(s.max() * fs) + 3, int(w.max() * fw) + 3)); a, b = s * fs + g.random(), w * fw + g.random() * .9; i, j = a.astype(int), b.astype(int); a, b = q(a - i)[:, None], q(b - j)[None]
        v += k * ((T[np.ix_(i, j)] * (1 - a) + T[np.ix_(i + 1, j)] * a) * (1 - b) + (T[np.ix_(i, j + 1)] * (1 - a) + T[np.ix_(i + 1, j + 1)] * a) * b)
    return v


def clip(q, k, lo, hi):
    """凸多边形按第 k 列的值截出 lo..hi 之间的一条。"""
    for t, sg in ((lo, 1), (hi, -1)):
        r = []
        for a, b in zip(q, q[1:] + q[:1]):
            da, db = sg * (a[k] - t), sg * (b[k] - t)
            if da >= 0: r.append(a)
            if (da > 0 > db) or (da < 0 < db): r.append(a + (b - a) * (da / (da - db)))
        q = r
        if len(q) < 3: return []
    return q


def plank(P, G, N, s, wd, val, cut, coat, under, wood, rim=.0075):
    """一块旧木板：G、N 是 (顺, 横, 3) 的位置和法线，wd 是板宽。val 高于 cut 还有漆，往里 rim 米宽一圈是底漆，再里面露木头。边界是等值线，不叠面。"""
    nu, nv = val.shape; w = np.linspace(0, 1, nv); gs, gw = np.gradient(val, s, w * wd); gr = np.hypot(gs, gw); d = (val - cut) / np.maximum(gr, .5 * np.median(gr)); q = np.pad(d > 0, 1); near = np.any([q[i:i + nu, j:j + nv] for i in range(3) for j in range(3)], 0); d = np.where((d > -rim) & ~near, -2 * rim, d)          # 旁边没有漆的零星底漆去掉
    X = np.concatenate([G, N, np.repeat(s[:, None, None], nv, 1), np.repeat(w[None, :, None], nu, 0), d[..., None]], -1)
    for mat, lo, hi in ((wood, -99., -rim), (under, -rim, 0.), (coat, 0., 99.)):
        T = []
        for i in range(nu - 1):
            for j in range(nv - 1):
                c = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)); e = [X[k][8] for k in c]; saddle = any((e[0] > t) == (e[2] > t) != (e[1] > t) == (e[3] > t) for t in (-rim, 0.))
                for t in ((c[:3], (c[0], *c[2:])) if saddle else (c,)):
                    q = clip([X[k] for k in t], 8, lo, hi); T += [(q[0], q[m], q[m + 1]) for m in range(1, len(q) - 1)]
        if not T: continue
        T = A(T); p, n = T[..., :3], norm(T[..., 3:6]); f = (np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]) * n.mean(1)).sum(1) < 0; T[f] = T[f][:, ::-1]; p, n = T[..., :3], norm(T[..., 3:6])
        if mat.startswith('wood'): v0, v1, _, ul, _ = tx.STRIP['wood'][mat[5:]]; U = np.stack([T[..., 6] / ul + .37 * w.sum(), v0 + (v1 - v0) * T[..., 7]], -1)
        else: u, v0, v1 = tx.swatch(mat[6:]); U = np.stack([np.full(p.shape[:2], u), v0 + (v1 - v0) * np.clip(p[..., 2] / .5, 0, 1)], -1)
        P.emit(mat, p, n, U)


# ---------------------------------------------------------------- 倒扣的旧船
def old_boat():
    """2.9 米的平底小木船，船底朝上架在两根垫木上，漆掉了一半。船头朝 -Y，西侧（-X）船帮上有两道铅笔印。"""
    P = Part(); g = np.random.default_rng(77); n = 73; m = 5; u = np.linspace(0, 1, n); f = lambda x, y: Pch(x, y)(u); K = (0, .1, .35, .6, .8, .93, 1); D = (0, .2, .5, .8, 1)
    hg, hb = f(K, (.43, .485, .56, .555, .42, .205, .036)), f(K, (.28, .315, .36, .35, .245, .10, .018)); zg, zb = f(D, (.085, .115, .135, .105, .045)), f(D, (.472, .494, .50, .472, .405))
    yg, yb = L / 2 - u * L, L / 2 - .05 - u * (L - .25); fade = np.interp(u, [0, .8, 1], [1, 1, .2])

    def skin(sd, v):
        """船侧 v：0 是船底边，1 是船舷。"""
        return np.stack([sd * (hb + (hg - hb) * v ** .85), yb + (yg - yb) * v, zb + (zg - zb) * v], -1)
    s = u * L; e = skin(1, 1.) - skin(1, 0.); nr = norm(np.cross(np.gradient(skin(1, .5), axis=0), e)); nr *= np.sign(nr[:, :1]); V = (.027, .35, .68, 1.); W3 = np.linspace(0, 1, m); far = np.interp(u, [0, .05, .82, 1], [.35, 0, 0, .55]); planks = []; lines = {}
    for sd in (1, -1):
        nn = nr * A([sd, 1, 1])
        for k in range(3):
            G = np.stack([skin(sd, V[k] + (V[k + 1] - V[k]) * w) + nn * (.012 * k * fade)[:, None] for w in W3], 1); lines[sd, k] = G; val = worn(s, W3 * .14, g) - far[:, None]
            val -= .30 * (np.abs(W3 - .5) * 2) ** 4; planks.append([G, np.repeat(nn[:, None], m, 1), s, .14, val, *(('paint.cream', 'paint.stone') if k == 2 else ('paint.teal', 'paint.warm')), 'wood.deck1' if k != 1 else 'wood.deck2'])
            if sd < 0 and k == 2: val += 2.2 * np.exp(-((G[:, 1, 1] - MARK) / .22) ** 4)[:, None]        # 有铅笔印的那一段漆还在
    for k in range(3):          # 船尾板，三块横板，和船侧的搭接对齐
        a, b = lines[-1, k][0], lines[1, k][0]; t = np.linspace(0, 1, 25)[:, None, None]; G = a[None] + (b - a)[None] * t; nt = norm(np.cross(b[0] - a[0], a[-1] - a[0])); nt = nt * np.sign(nt[1]); x = np.linalg.norm(b[0] - a[0]) * t[:, 0, 0]
        planks.append([G, np.broadcast_to(nt, G.shape), x, .13, worn(x, W3 * .14, g) + .2, *(('paint.cream', 'paint.stone') if k == 2 else ('paint.teal', 'paint.warm')), 'wood.deck2'])
    hw = hb + (hg - hb) * V[0] ** .85 - .012; edge = (-1, -1 / 3, 1 / 3, 1)
    for k in range(3):          # 船底三块长板，板缝是浅槽；常坐的地方漆磨得最干净
        i0, i1 = (0 if k == 0 else 1), (0 if k == 2 else 1); gp = np.minimum(.004, hw * .12); X = np.stack([hw * edge[k] + gp * i0 + (hw * (edge[k + 1] - edge[k]) - gp * (i0 + i1)) * w for w in W3], 1); G = np.stack([X, np.repeat(yb[:, None], m, 1), np.repeat(zb[:, None], m, 1)], -1)
        val = worn(s, W3 * .24, g) - far[:, None] - 1.3 * np.exp(-((X - .16) / .24) ** 2 - ((G[..., 1] - .60) / .34) ** 2); up = norm(np.stack([0 * u, -np.gradient(zb, yb), 1 + 0 * u], 1)); planks.append([G, np.repeat(up[:, None], m, 1), s, .22, val, 'paint.teal', 'paint.warm', 'wood.deck2' if k == 1 else 'wood.deck1'])
        if k < 2: x = hw * edge[k + 1]; P.grid(np.stack([np.stack([x + d * gp, yb, zb - q], 1) for d, q in ((-1, 0.), (0, .011), (1, 0.))], 1), 'wood.dark', ang=10)
    cut = float(np.median(np.concatenate([q[4].ravel() for q in planks])))
    for G, N, x, wd, val, *c in planks: plank(P, G, N, x, wd, val, cut, *c)
    for sd in (1, -1):
        q = np.stack([sd * hw, yb, zb], 1); P.grid(np.stack([q, lines[sd, 0][:, 0]], 1), 'wood.edge', ang=60, flip=sd < 0)          # 船底棱，磨得发白
        for k in (0, 1): P.grid(np.stack([lines[sd, k][:, -1], lines[sd, k + 1][:, 0]], 1), 'wood.edge', ang=60, flip=sd < 0)         # 船板搭接的窄沿
        r = lines[sd, 2][::4, -1]; o = norm(nr[::4] * A([sd, 1, 0])); P.loft(np.stack([r + o * a + A([0, 0, b]) for a, b in ((-.008, .020), (.024, .020), (.024, -.016), (-.008, -.016))[::-sd]], 1), 'wood.dark', ang=30)          # 舷木
    P.bar((0, yb[-1] + .01, zb[-1] - .004), (0, yg[-1] - .012, zg[-1] - .012), .072, 'wood.dark', .058, .010)          # 船头柱
    y1 = float(yb[0]) + .012; y0 = .70; P.prism([(y0, float(np.interp(-y0, -yb, zb)) - .01), (y1, zb[0] - .01), (y1, zb[0] + .085)], .030, 'wood.deck2', .004, M=A([[0, 0, 1.], [1, 0, 0], [0, 1, 0]]), t=(-.015, 0, 0))          # 船尾的小龙骨
    c = A([-.07, -.42]); z = float(np.interp(.42, -yb, zb)); a = rad(5); at_ = lambda x, y: (c[0] + x * math.cos(a) - y * math.sin(a), c[1] + x * math.sin(a) + y * math.cos(a)); P.box((*c, z - .004), (.20, .31, .020), 'wood.honey', .005, yaw=180 - 5, skip='b')          # 补过的一块
    for x in (-.075, .075):
        for y in (-.125, 0, .125): P.lathe([(.0085, z + .014), (.007, z + .019), (.001, z + .020)], 'paint.char', 6, (*at_(x, y), 0), ang=60)
    for y, d in ((.78, 2), (-.66, -3)): h = float(np.interp(-y, -yg, zg)) - .014; P.box((0, y, -.01), (2 * float(np.interp(-y, -yg, hg)) + .20, .12, h + .01), 'wood.dark', .012, yaw=180 + d, skip='b')          # 垫木
    # 铆钉：每块侧板沿着肋骨的位置一颗
    for sd in (1, -1):
        nn = nr * A([sd, 1, 1])
        for i in range(6, n - 8, 10):
            for k in range(3): c = lines[sd, k][i, m - 1] * .82 + lines[sd, k][i, 0] * .18 + nn[i] * .0022; e1 = norm(np.cross(nn[i], A([0, 0, 1.]))); e2 = np.cross(nn[i], e1); t = np.arange(6) / 6 * TAU; P.fan(c + np.outer(np.cos(t), e1) * .0062 + np.outer(np.sin(t), e2) * .0062, 'paint.dbrown')
    # 两道铅笔印：上面一道淡，磨得断断续续；下面一道新，来回描了两笔
    G = lines[-1, 2]; nn = nr * A([-1, 1, 1])

    def on(y, w):
        i = np.interp(-y, -(G[:, 0, 1] * (1 - w) + G[:, -1, 1] * w), np.arange(n)); k = int(i); t = i - k; q = G[k] * (1 - t) + G[min(k + 1, n - 1)] * t; j = min(int(w * (m - 1)), m - 2); r = w * (m - 1) - j
        return q[j] * (1 - r) + q[j + 1] * r + nn[k] * .0016

    def stroke(y0, w0, y1, w1, h, mat, sd, cuts=((0, 1),)):
        q = np.random.default_rng(sd)
        for a, b in cuts: t = np.linspace(a, b, max(4, int((b - a) * 14))); y = y0 + (y1 - y0) * t; w = w0 + (w1 - w0) * t + .010 * np.sin(t * 5 + sd) + q.uniform(-.004, .004, len(t)); th = h / .125 * q.uniform(.72, 1., len(t)); th[0] *= .7; th[-1] *= .35; P.grid(np.stack([np.stack([on(i, j + k), on(i, j - k)]) for i, j, k in zip(y, w, th / 2)]), mat, ang=60)
    stroke(MARK + .070, .30, MARK - .062, .25, .0040, 'paint.mgray', 1, ((0, .34), (.39, .71), (.78, 1.))); stroke(MARK + .064, .62, MARK - .072, .55, .0050, 'paint.char', 2); stroke(MARK + .058, .645, MARK - .020, .59, .0034, 'paint.char', 3)
    return P


# ---------------------------------------------------------------- 马灯
def storm_lantern():
    """马灯，原点在提梁顶上（挂点），全高 36 厘米。"""
    P = Part(); z = -.36; c = (0, 0, z); red = 'paint.brick'
    P.lathe([(.058, 0), (.070, .008), (.073, .040), (.066, .056), (.038, .064)], red, 14, c, ang=35, bot=True); P.lathe([(.038, .064), (.032, .076), (.037, .092), (.030, .096)], 'paint.brass', 12, c, ang=30); P.lathe([(.030, .094), (.050, .114), (.056, .144), (.048, .178), (.034, .197)], 'lamp.lwarm', 14, c, ang=70)
    P.lathe([(.030, .194), (.050, .198), (.053, .210), (.036, .222), (.036, .244), (.050, .249), (.046, .262), (.012, .276), (.001, .277)], red, 14, c, ang=30)
    for s in (-1, 1): P.tube([(s * .060, 0, z + .050), (s * .084, 0, z + .082), (s * .088, 0, z + .14), (s * .082, 0, z + .196), (s * .058, 0, z + .232), (s * .034, 0, z + .236)], .0075, red, 6, caps=False)
    for a in (PI / 4, 3 * PI / 4): t = np.linspace(-1, 1, 9); r = .060 - .016 * np.abs(t) ** 2.4; [P.tube(np.stack([d * r * math.cos(a), d * r * math.sin(a), z + .146 + .050 * t], 1), .0026, 'paint.char', 4, caps=False) for d in (-1, 1)]
    t = np.linspace(0, PI, 13); P.tube(np.stack([.088 * np.cos(t), 0 * t, z + .176 + .184 * np.sin(t)], 1), .0036, 'paint.char', 5); return P


def lamp_post():
    """1 米高的旧木桩，顶上一只铁钩，马灯挂在钩上。钩子朝 -Y。"""
    P = Part(); P.box((0, 0, -.02), (.24, .24, .075), 'stone.plain', .018, skip='b'); P.box((0, 0, .04), (.086, .086, .94), 'wood.dark', .012, skip='b'); P.lathe([(.058, .98), (.001, 1.022)], 'wood.dark', 4, a0=PI / 4, a1=PI / 4 + TAU, ang=20)
    P.box((0, 0, .875), (.096, .096, .030), 'paint.char', .004); P.tube([(0, -.040, .80), (0, -.062, .90), (0, -.120, .978), (0, -.196, .990), (0, -.240, .966), (0, -.250, .9445), (0, -.262, .950), (0, -.270, .966)], .0085, 'paint.char', 6)
    return P.add(storm_lantern().at(0, -.25, .9565, 178))


# ---------------------------------------------------------------- 扁石头
def layer(P, g, z0, z1, a, y0, y1, turn, dark):
    """一层扁岩：上下几圈点取凸包，每个面明暗差一点点。a 是半长，y0..y1 是进深。"""
    V = []
    for z, k, j in ((z0, .95, .05), ((z0 + z1) / 2 - .02, 1.02, .05), (z1 - .028, .99, .02), (z1, .93, 0.)):
        if j != .02 and j: t = (np.arange(9) + g.uniform(-.32, .32, 9)) / 9 * TAU; r = 1 + g.uniform(-j, j, 9); zz = g.uniform(-.02, .02, 9) * (z > z0)
        elif j: t = (np.arange(10) + g.uniform(-.30, .30, 10)) / 10 * TAU; r = (1 + g.uniform(-.05, .05, 10)); zz = np.zeros(10)          # 石面的边棱和它下面一圈对着
        c, s = np.cos(t), np.sin(t); q = (np.abs(c) ** 2.6 + np.abs(s) ** 2.6) ** (-1 / 2.6); V.append(np.stack([a * k * r * q * c, np.where(s < 0, -y0, y1) * k * r * q * s, z + zz], 1))
    V = np.concatenate(V) @ rz(rad(turn)).T; h = ConvexHull(V); F = h.simplices.copy(); nr = h.equations[:, :3]; f = (np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]) * nr).sum(1) < 0; F[f] = F[f][:, ::-1]; k = nr[:, 2] > -.9; F, nr = F[k], nr[k]
    p = V[F]; v0, v1 = tx.STRIP['stone']['plain'][:2]; top = nr[:, 2] > .8; t = np.where(top[:, None], .2 + .6 * (p[..., 1] - y0) / (y1 - y0), .15 + .7 * (p[..., 2] - z0) / (z1 - z0)); U = np.stack([(p[..., 0] + .37 * p[..., 1]) / 8 + .3 * z1, v0 + (v1 - v0) * t], -1)
    face = np.where(top, 1., .90 + .07 * np.sin(nr[:, 0] * 5 + nr[:, 1] * 3)); P.emit('stone.plain', p, nr, U, r=(face * dark)[:, None] * np.clip(.80 + .20 * (p[..., 2] - max(z0, 0)) / .12, .80, 1.))


def flat_stone():
    """齐膝高的扁石头，两层叠着，石面平，放得下一张唱片。背靠灯塔的石阶，-Y 朝外，原点在石面中心的正下方。"""
    P = Part(); g = np.random.default_rng(12); layer(P, g, -.05, .235, .51, -.46, .20, 0, .94); layer(P, g, .215, STONE_H, .40, -.33, .19, -5, 1.)
    for x, y, r, s in ((-.56, -.26, .085, 3), (-.46, -.46, .055, 4), (.58, -.20, .062, 6)): P.rock((x, y, r * .35), r, 'stone.plain', s, k3=(1.1, 1, .7))
    for i, (x, y) in enumerate(((-.53, -.02), (-.20, -.50), (.27, -.49), (.55, -.03))): P.card('leaf.tuft' + str(1 + i % 2), (x, y, -.01), .30, .15 + .02 * i, yaw=i * 1.1, cross=2, sway=.3)
    P.card('leaf.daisy', (.46, -.40, -.01), .30, .19, yaw=.6, cross=2, sway=.35); return P


def build(W):
    W.add(old_boat(), BOAT[0], BOAT[1], PZ, BOAT[2], tag='旧船'); W.cbox((BOAT[0], BOAT[1], PZ), (1.02, 2.62, SEAT_Z - PZ), BOAT[2])
    W.add(lamp_post(), POST[0], POST[1], PZ, POST[2], tag='马灯'); W.ccyl((POST[0], POST[1], PZ), .13, 1.05, 6)
    W.add(flat_stone(), *STONE, ZT, STONE_YAW, tag='扁石头'); d = rad(STONE_YAW); W.cbox((STONE[0] + .10 * math.sin(d), STONE[1] + .10 * math.cos(d), ZT - .05), (.86, .56, STONE_H + .05), STONE_YAW)
