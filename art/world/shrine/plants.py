"""植被：神木、背景林、竹林、蕨草落叶、藤蔓、树根、山石。叶子都是带自定义法线的贴图卡片（cutout）。"""
import math
import numpy as np
from scipy.spatial import cKDTree
import ground as G
from kit import Geo, catmull, frame, resample, smooth, unit
from parts import A3, BAMB, PI, PALE, ST, WARM, loop_rope, shide

BARK = 'trim:bark'


# ---------- 树冠 ----------
def crown(g, c, R, n, leaf, size, seed=0, ao0=.66, sway=.35, flat=0., zr=None, two=False):
    """一团叶子：卡片撒在椭球面上，法线朝外，下暗上亮。zr = 整棵树冠的高度范围（算明暗）。"""
    rng = np.random.default_rng(seed)
    c, R = np.asarray(c, float), np.asarray(R, float)
    i = np.arange(n) + .5
    z = 1 - 2 * i / n * (1 - flat * .5)
    a = i * 2.399963 + rng.random() * 6.28
    d = np.stack([np.sqrt(np.maximum(1 - z * z, 0)) * np.cos(a), np.sqrt(np.maximum(1 - z * z, 0)) * np.sin(a), z], 1)
    d = unit(d + rng.normal(size=(n, 3)) * .16)
    P = c + d * R * rng.uniform(.52, .86, (n, 1))
    f = unit(d + rng.normal(size=(n, 3)) * .42 + (0, 0, .12))             # 卡片朝向
    r = unit(np.cross(np.where(np.abs(f[:, 2:]) > .92, [[0, 1., 0]], [[0, 0, 1.]]), f))
    u = np.cross(f, r)
    t = rng.uniform(-.7, .7, n)[:, None]
    r, u = r * np.cos(t) + u * np.sin(t), u * np.cos(t) - r * np.sin(t)
    s = size * rng.uniform(.78, 1.18, (n, 1)) / 2
    V = np.stack([P - r * s - u * s, P + r * s - u * s, P + r * s + u * s, P - r * s + u * s], 1)
    N = unit((V - c) / R ** 1.2 + (0, 0, .22))
    z0, z1 = zr or (c[2] - R[2], c[2] + R[2])
    ao = np.clip(ao0 + (1.02 - ao0) * smooth((V[..., 2] - z0) / (z1 - z0) * 1.15), .55, 1)
    main, sub = 'leaf', leaf
    import kit
    u0, v0, u1, v1 = kit.RECTS['leaf:' + sub]
    UV = np.broadcast_to(np.array([(u0, v0), (u1, v0), (u1, v1), (u0, v1)]), (n, 4, 2))
    g.add(main, V, UV=UV.copy(), N=N, ao=ao, sway=np.full((n, 4), sway) * rng.uniform(.7, 1.1, (n, 1)), b=rng.random((n, 1)), bake=False, two=two)


def tree(kind='broad', h=8., r=2.6, seed=0, n=1.):
    """背景树：细干加 3–4 团叶。面数约 60–90。"""
    g = Geo(seed)
    q = np.random.default_rng(seed)
    lean = q.normal(size=2) * .28
    top = A3(lean[0], lean[1], h * .62)
    if kind == 'pine':
        P = catmull([(0, 0, -.4), (.25 * lean[0], .2, h * .3), (lean[0] * 1.6, lean[1], h * .62), (lean[0], lean[1] * 1.5, h * .93)], 2)
        g.tube(BARK, P, np.linspace(.21, .05, len(P)), 6, (False, False), sway=np.broadcast_to(np.linspace(0, .1, len(P))[:, None], (len(P), 6)).copy())
        for k in range(5):
            t = .42 + .125 * k
            a = q.random() * 6.28
            z = h * (t + .03)
            e = r * (1.05 - .15 * k) * q.uniform(.8, 1.05)
            m = A3(np.interp(t, [0, 1], [0, lean[0]]) + math.cos(a) * e * .42 * (k < 4), math.sin(a) * e * .42 * (k < 4), z)
            crown(g, m, (e * .78, e * .78, e * .30), int(9 * n), 'needle', e * .95, seed * 7 + k, .62, .22, zr=(h * .4, h))
        return g
    leaf = {'broad': 'broad0', 'light': 'broad1', 'ever': 'ever', 'sakura': 'sakura', 'maple': 'maple'}[kind]
    P = np.array([(0, 0, -.5), (lean[0] * .4, lean[1] * .3, h * .34), top])
    g.tube(BARK, P, [.24 * r / 2.6, .17 * r / 2.6, .08], 5, (False, False))
    k = 4 if r > 2.2 else 3
    zc = h - r * .92
    for i in range(k):
        a = i * 6.283 / k + q.random()
        o = A3(math.cos(a), math.sin(a), 0) * r * (.42 if i else .1)
        rr = r * q.uniform(.60, .74)
        cz = zc + (r * .28 if i == 0 else q.uniform(-.34, .05) * r)
        if i == 1:                                          # 其余的枝藏在叶子里看不见
            g.tube(BARK, [top * .82, (top * .5 + (o + A3(lean[0], lean[1], cz)) * .5), o + A3(lean[0], lean[1], cz)], [.08, .06, .02], 4, (False, False))
        crown(g, o + A3(lean[0], lean[1], cz), (rr, rr, rr * .82), int((11 if i else 13) * n), leaf, rr * (1.30 if leaf not in ('maple',) else 1.1), seed * 13 + i, .62, .32, zr=(zc - r * .8, zc + r))
    return g


def stalk(seed=0, h=7.5, near=True):
    """一根竹：带节的竹竿，上半截几簇叶。"""
    g = Geo(seed)
    q = np.random.default_rng(seed)
    a, k = q.random() * 6.28, q.uniform(.25, .75)
    t = np.linspace(0, 1, 6 if near else 5)
    b = k * t ** 2.4
    P = np.stack([math.cos(a) * b, math.sin(a) * b, -.3 + (h + .3) * t - .10 * k * t ** 3], 1)
    n = 6 if near else 4
    r = q.uniform(.044, .066)
    g.tube(BAMB, P, r * (1 - .72 * t ** 1.5), n, (False, False), sway=np.broadcast_to((t ** 2 * .32)[:, None], (len(t), n)).copy(), ao=np.broadcast_to(np.clip(.72 + t * .6, 0, 1)[:, None], (len(t), n)).copy())
    m = 8 if near else 5
    C, R, U, N = [], [], [], []
    for i in range(m):
        u = q.uniform(.48, 1.0) if i else 1.0
        p = np.array([np.interp(u, t, P[:, j]) for j in range(3)])
        v = q.random() * 6.28
        d = A3(math.cos(v), math.sin(v), 0)
        s = q.uniform(.55, .82) * (1.15 - .25 * u)
        C.append(p + d * s * .42 + (0, 0, -s * .18))
        R.append(A3(-d[1], d[0], 0) * s)
        U.append(unit(A3(d[0] * .45, d[1] * .45, .9)) * s)
        N.append(unit(d * .7 + (0, 0, .75)))
    g.cards('leaf:bamboo', C, R, U, N, ao=q.uniform(.8, 1, m), sway=(.4, .35))
    return g


# ---------- 神木 ----------
def sacred(g, x, y, z0, seed=9):
    """御神木（楠）：板根、粗干、六根大枝、三十来团叶，腰间粗注连绳。返回树干半径函数。"""
    q = np.random.default_rng(seed)
    with g.at(x, y, z0):
        ph = np.sort(q.random(7) * .5 + np.arange(7)) * 2 * PI / 7
        am = q.uniform(.7, 1.25, 7)
        lob = lambda a: sum(k * np.maximum(np.cos((a - p) / 1.0), 0) ** 14 for k, p in zip(am, ph))
        zs = np.array([-.5, 0, .22, .55, 1.0, 1.6, 2.3, 3.2, 4.2, 5.2, 6.2, 7.0])
        r0 = np.interp(zs, [-.5, 0, .5, 1.2, 2.5, 4.5, 7.0], [1.95, 1.72, 1.42, 1.24, 1.13, 1.05, .86])
        A = np.interp(zs, [0, .3, .8, 1.6, 3, 7], [1.0, .62, .32, .16, .10, .05])
        th = 2 * PI * np.arange(30) / 30
        tw = zs * .10
        rad = lambda i, a: r0[i] * (1 + A[i] * lob(a) * .62 + .05 * np.sin(5 * a + zs[i] * 1.4) + .03 * np.sin(11 * a + 2))
        cx = np.column_stack([.12 * np.sin(zs * .5), .10 * np.sin(zs * .4 + 1), zs])
        Gd = np.stack([cx[i] + np.stack([rad(i, th) * np.cos(th + tw[i]), rad(i, th) * np.sin(th + tw[i]), np.zeros(30)], 1) for i in range(len(zs))])
        g.grid(BARK, Gd, cv=True, flip=True, along='v', ao=np.broadcast_to(np.interp(zs, [0, 1.2, 5, 7], [.78, .95, 1, .8])[:, None], (12, 30)).copy())
        # 苔藓从根部往上爬
        for i in range(26):
            a = q.random() * 6.28
            z = q.uniform(.15, 2.6) ** 1.0
            r = float(np.interp(z, zs, [rad(k, a) for k in range(len(zs))]))
            p = A3(math.cos(a) * (r + .03), math.sin(a) * (r + .03), z)
            s = q.uniform(.22, .42)
            d = A3(math.cos(a), math.sin(a), .25)
            g.cards('leaf:ivy', [p], [A3(-math.sin(a), math.cos(a), 0) * s], [A3(d[0] * -.1, d[1] * -.1, s)], [unit(d)], ao=.9, sway=(.05, .05))
        # 地表根
        for k in range(9):
            a = ph[k % 7] + (q.normal() * .15 if k < 7 else .45)
            L = q.uniform(2.0, 4.2)
            m = 8
            t = np.linspace(0, 1, m)
            w = a + np.cumsum(q.normal(size=m) * .10)
            rr = 1.45 + t * L
            zz = .30 * (1 - t) ** 1.6 + .06 * np.sin(t * 9 + k) * (1 - t) + .02 - .10 * t
            C, rd = np.stack([rr * np.cos(w), rr * np.sin(w)], 1), .36 * (1 - t) ** 1.1 + .05
            g.tube(BARK, np.column_stack([C, zz]), rd, 7, (False, True), sq=.8)
            i = int((zz + rd * .8 > .17).sum())                # 高出脚面的一截挡人
            if i >= 2:
                n = np.stack([-np.sin(w), np.cos(w)], 1) * rd[:, None]
                g.solid(np.concatenate([(C - n)[:i], (C + n)[:i][::-1]]), -.3, .6, 'root')
        # 大枝与叶团
        cl = []
        for k in range(7):
            a = k * 2 * PI / 7 + q.normal() * .15
            z = 5.0 + .36 * k % 2.2 + (1.6 if k == 6 else 0)
            L = q.uniform(4.4, 5.8) * (.45 if k == 6 else 1)
            up = q.uniform(2.6, 4.0) * (1.7 if k == 6 else 1)
            P = catmull([(math.cos(a) * .4, math.sin(a) * .4, z), (math.cos(a) * (1.1 + L * .22), math.sin(a) * (1.1 + L * .22), z + up * .42), (math.cos(a + .18) * L * .68, math.sin(a + .18) * L * .68, z + up * .72), (math.cos(a + .1) * L, math.sin(a + .1) * L, z + up)], 3)
            g.tube(BARK, P, np.linspace(.50, .10, len(P)), 8, (False, False))
            cl.append((P[-1], q.uniform(1.9, 2.35)))
            for j in range(3):
                i = 4 + 2 * j
                b = a + (1 if j % 2 else -1) * q.uniform(.55, .95)
                e = P[i] + A3(math.cos(b), math.sin(b), q.uniform(.35, .8)) * q.uniform(1.7, 2.6)
                g.tube(BARK, [P[i], (P[i] + e) / 2 + (0, 0, .22), e], [.17, .11, .04], 5, (False, False))
                cl.append((e, q.uniform(1.55, 2.05)))
        for a, r, z in ((.5, 1.6, 11.6), (2.7, 1.8, 12.1), (4.6, 1.5, 11.8), (0, 0, 13.0)):
            cl.append((A3(math.cos(a) * r, math.sin(a) * r, z), 2.1))
        for k, (p, r) in enumerate(cl):
            crown(g, p + (0, 0, .35), (r, r, r * .74), 15, ['ever', 'broad0', 'ever', 'broad1'][k % 4] if p[2] > 9.3 else 'ever', r * 1.12, 400 + k, .60, .28, zr=(6.4, 14.4))
        wob = lambda a: float(np.interp(2.0, zs, [rad(k, a - .2) for k in range(len(zs))])) / 1.2 + .02
        loop_rope(g, (.10, .10), 1.2, 1.98, .17, 72, 8, .62, wob, True, .2)
        a = np.linspace(0, 2 * PI, 12, endpoint=False)
        g.solid(np.stack([1.95 * np.cos(a), 1.95 * np.sin(a)], 1), -.3, 4, 'tree')


# ---------- 撒点 ----------
def poisson(rng, n, r, ok, tries=9, box=(-72.3, 72.3), pre=None):
    """带最小间距的随机点；ok(P)->bool 数组。"""
    out = [np.asarray(p, float) for p in (pre if pre is not None else [])]
    m = len(out)
    for _ in range(tries):
        P = rng.uniform(*box, (n * 3, 2))
        P = P[ok(P)]
        for p in P:
            if len(out) - m >= n:
                return np.array(out[m:]).reshape(-1, 2)
            if all((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 > r * r for q in out):
                out.append(p)
    return np.array(out[m:]).reshape(-1, 2)


def dwalk(P):
    """到最近可走面/构筑物边界的距离（在里面为负）。"""
    P = np.asarray(P, float)
    d = G.SMP[0].query(P)[0]
    s = np.zeros(len(P), bool)
    for _, pl, _ in G.FEAT:
        s |= G.inside(pl, P)
    s |= G.inside(G.POND, P)
    return np.where(s, -d, d)


def normal_at(x, y, e=.25):
    h = lambda a, b: G.height(np.atleast_1d(a), np.atleast_1d(b))
    dx = (h(x + e, y) - h(x - e, y)) / (2 * e)
    dy = (h(x, y + e) - h(x, y - e)) / (2 * e)
    return unit(np.stack([-dx, -dy, np.ones_like(dx)], -1))


def place(g, lib, P, rng, sc=(.85, 1.18), dz=0., z=None):
    """按撒点复制现成的部件，随机转向和大小。"""
    H = G.land(P[:, 0], P[:, 1]) if z is None else z
    for i, (x, y) in enumerate(P):
        k = rng.uniform(*sc)
        g.put(lib[int(rng.integers(len(lib)))], x, y, float(H[i]) + dz, rng.uniform(0, 360), k, tilt=0)


def tufts(g, P, H, rng, kinds=('tuft0', 'tuft1'), s=(.20, .36), cross=2, lean=.12, ao=(.84, 1.), sway=.6):
    """草、蕨：每丛几张交叉卡片，法线朝上，根部不动。"""
    n = len(P)
    for k in kinds:
        m = rng.integers(len(kinds), size=n) == kinds.index(k)
        if not m.any():
            continue
        p, h = P[m], H[m]
        for c in range(cross):
            a = rng.random(len(p)) * PI + c * PI / cross
            w = rng.uniform(*s, len(p))
            R = np.stack([np.cos(a) * w, np.sin(a) * w, np.zeros(len(p))], 1)
            U = np.stack([-np.sin(a) * w * lean, np.cos(a) * w * lean, w], 1)
            C = np.column_stack([p, h - .03]) + U
            N = np.broadcast_to(unit(A3(.1, -.1, 1.)), (len(p), 3))
            o = rng.uniform(*ao, len(p))
            g.cards('leaf:' + k, C, R, U, N, ao=np.stack([o * .78, o * .78, o, o], 1), sway=(0, sway))


def ferns(g, P, H, rng, s=(.34, .56)):
    """蕨：三片斜出的叶。"""
    for c in range(3):
        a = rng.random(len(P)) * .7 + c * 2.094
        w = rng.uniform(*s, len(P))
        d = np.stack([np.cos(a), np.sin(a)], 1)
        R = np.column_stack([-d[:, 1] * w, d[:, 0] * w, np.zeros(len(P))])
        U = np.column_stack([d * w[:, None] * .62, w * .72])
        C = np.column_stack([P, H - .04]) + U
        N = unit(np.column_stack([d * .35, np.ones(len(P))]))
        o = rng.uniform(.84, 1, len(P))
        g.cards('leaf:fern', C, R, U, N, ao=np.stack([o * .72, o * .72, o, o], 1), sway=(0, .4))


def litter(g, P, H, N, rng, kind='litter0', s=(.5, .85), dz=.014):
    """贴地的落叶、花瓣。"""
    n = len(P)
    a = rng.random(n) * 6.28
    w = rng.uniform(*s, n)[:, None]
    t = np.column_stack([np.cos(a), np.sin(a), np.zeros(n)])
    r = unit(np.cross(np.cross(N, t), N))
    u = np.cross(N, r)
    C = np.column_stack([P, H]) + N * dz
    k = N[:, 2] > .8                                    # 陡壁上留不住落叶
    g.cards('leaf:' + kind, C[k], (r * w)[k], (u * w)[k], N[k], ao=rng.uniform(.88, 1, n)[k], sway=(0, 0))


def vines(g, a, b, z, rng, L=(.6, 1.5), out=(0, -1), step=.42, dens=.85, kind='hang'):
    """从檐口垂下来的藤：a→b 一线，朝 out 微微鼓出。"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    n = max(1, int(np.linalg.norm(b - a) / step))
    t = unit(b - a)
    C, R, U, N = [], [], [], []
    for i in range(n):
        if rng.random() > dens:
            continue
        p = a + (b - a) * (i + rng.uniform(.2, .8)) / n
        l = rng.uniform(*L)
        w = min(.5, l * .55)
        o = rng.uniform(.02, .10)
        C.append((p[0] + out[0] * o, p[1] + out[1] * o, z - l / 2 + .06))
        R.append((t[0] * w, t[1] * w, 0))
        U.append((0, 0, l / 2))
        N.append(unit(A3(out[0], out[1], .45)))
    if C:
        g.cards('leaf:' + kind, C, R, U, N, ao=rng.uniform(.8, 1, len(C)), sway=(.5, 0.))


def ivy_wall(g, a, b, z0, z1, rng, n=20, out=(0, -1), s=(.32, .62), low=1.6):
    """爬在墙上的常春藤，越往下越密。"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    t = unit(b - a)
    C, R, U, N = [], [], [], []
    for i in range(n):
        p = a + (b - a) * rng.random()
        z = z0 + (z1 - z0) * rng.random() ** low
        w = rng.uniform(*s)
        q = rng.normal() * .5
        r, u = A3(t[0], t[1], 0), A3(0, 0, 1)
        C.append((p[0] + out[0] * rng.uniform(.02, .07), p[1] + out[1] * rng.uniform(.02, .07), z))
        R.append((r * math.cos(q) + u * math.sin(q)) * w)
        U.append((u * math.cos(q) - r * math.sin(q)) * w)
        N.append(unit(A3(out[0], out[1], .4) + rng.normal(size=3) * .15))
    g.cards('leaf:ivy', C, R, U, N, ao=rng.uniform(.78, 1, n), sway=(.06, .06))


def root(g, p, q, r=.11, seed=0, n=7):
    """横过山路的树根，贴着地面起伏。p、q 平面端点。"""
    rng = np.random.default_rng(seed)
    t = np.linspace(0, 1, n)
    P = np.outer(1 - t, p) + np.outer(t, q)
    d = unit(np.asarray(q, float) - np.asarray(p, float))
    P += np.outer(np.cumsum(rng.normal(size=n) * .09), [-d[1], d[0]])
    z = []
    for a in P:
        w = G.walk_z(*a)
        z.append(w if w == w else float(G.land(*a)))
    z = np.array(z) + .02 + r * .35 * np.sin(t * 8 + seed)
    z[0] -= .18
    z[-1] -= .18
    g.tube(BARK, np.column_stack([P, z]), r * (.55 + .6 * np.sin(PI * np.clip(t, .06, .94))), 6, (False, False))
