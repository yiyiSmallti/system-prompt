"""多件道具共用的零件和登记表。"""
from kit import *

ITEMS = {}
FLAT = (('x', 57),)            # 平放的东西画图标时立起来对着镜头


def item(id, zh, collider='box', yaw=28, pitch=25, pose=(), frac=.80, lamps=(), sits=(), roll=0, fov=17, night=None, **kw):
    """登记一件道具。pose 只影响图标，不影响模型。lamps 的坐标写 Blender 坐标，导出时换成 Unity。"""
    def deco(fn):
        ITEMS[id] = dict(id=id, zh=zh, fn=fn, collider=collider, yaw=yaw, pitch=pitch, pose=tuple(pose), frac=frac, lamps=list(lamps),
                         sits=list(sits), roll=roll, fov=fov, **kw)
        return fn
    return deco


def M(n, **k):
    """金属：按法线朝向取色。"""
    return C(n, lo=0, hi=1, by='n', lift=0, **k)


def face4(p, w, d, z0, z1, eps=.995):
    """给侧面里朝四个正方向的面打上 front back left right 标签和参数坐标。"""
    for i, t in enumerate(p.T):
        if t != 'side':
            continue
        n = newell(p.V[list(p.F[i])])
        for name, v in (('front', (0, -1, 0)), ('back', (0, 1, 0)), ('left', (-1, 0, 0)), ('right', (1, 0, 0))):
            if n @ np.array(v) > eps:
                p.T[i] = name
    for name, ax in (('front', ((1, 0, 0), (0, 0, 1))), ('back', ((-1, 0, 0), (0, 0, 1))), ('left', ((0, -1, 0), (0, 0, 1))), ('right', ((0, 1, 0), (0, 0, 1)))):
        h = (w if name in ('front', 'back') else d) / 2
        planar(p, [name], ax, rect=(-h, z0, h, z1))
    return p


def tray(w, d, h, r=.01, t=.004, fl=None, b=.002, cs=4, taper=0., e=None):
    """开口的盒子：外壁 side(front…)、口沿 rim、内壁 in、内底 floor、外底 bot。"""
    fl = t if fl is None else fl
    e = min(b, t * .35) if e is None else e

    def rr(i, z):
        k = i + taper * (1 - z / h)
        return np.c_[rrect(w - 2 * k, d - 2 * k, max(r - i, 2e-4), cs), np.full(4 * (cs + 1), z)]
    R = [(b, 0, 'bev'), (b * .3, b * .3, 'bev'), (0, b, 'side'), (0, h - e, 'rim'), (e, h, 'rim'), (t - e, h, 'rim'), (t, h - e, 'in'), (t, fl + e * 2, 'in'), (t + e * 2, fl, None)]
    p = skin([rr(i, z) for i, z, _ in R], [q[2] for q in R[:-1]], 'bot', 'floor')
    planar(p, ['floor', 'bot'], ((1, 0, 0), (0, 1, 0)), rect=(-w / 2, -d / 2, w / 2, d / 2))
    return face4(p, w, d, 0, h, .99)


def retile(p, k):
    """扫掠体侧面的贴图沿路径每 k 段重复一次。"""
    v0, ring = p.UV[0][0][1], 0
    while ring < len(p.F) and p.T[ring] == 'side' and abs(p.UV[ring][0][1] - v0) < 1e-12:
        ring += 1
    for i, t in enumerate(p.T):
        if t == 'side':
            q = (i // ring) % k
            u = p.UV[i]
            p.UV[i] = [(u[0][0], q / k), (u[1][0], q / k), (u[2][0], (q + 1) / k), (u[3][0], (q + 1) / k)]
    return p


def rewrap(p, tag, k, u0=0, u1=1):
    """旋转体一圈的贴图改成重复 k 次，只用区域里 u0..u1 这一段。"""
    for i, t in enumerate(p.T):
        if t == tag:
            u = p.UV[i]
            b = math.floor(sum(a for a, _ in u) / len(u) * k)
            p.UV[i] = [(u0 + (u1 - u0) * min(max(a * k - b, 0), 1), v) for a, v in u]
    return p


def lump(p, a, seed, f=3.1):
    """让椭球表面凹凸不平（炸鸡、西兰花、灰团、面粉堆）。"""
    q = np.random.default_rng(seed)
    k = q.normal(0, 1, (4, 3)) * f
    ph = q.uniform(0, 6, 4)
    c = (p.lo + p.hi) / 2
    r = (p.hi - p.lo).max() / 2

    def w(V):
        n = (V - c) / r
        d = sum(np.sin(n @ k[i] + ph[i]) for i in range(4)) / 4
        return c + (V - c) * (1 + a * d)[:, None]
    return p.warp(w)


def cord(path, r, region='rope_red', m=6, k=4, seg=None, closed=False):
    """绳子：螺旋纹贴图沿长度重复。"""
    path = np.asarray(path, float)
    Q = np.vstack([path, path[:1]]) if closed else path
    L = np.linalg.norm(np.diff(Q, axis=0), axis=1).sum()
    n = seg or max(3, int(round(L / (r * 6))))
    if closed:
        n = max(k, int(round(n / k)) * k)
    P = resample(path, n if closed else n + 1, closed)
    p = tube(P, r, m, closed=closed)
    return retile(p, k).col(X(region, rot=1), cap0=X(region, box=(0, .3, .05, .7)), cap1=X(region, box=(0, .3, .05, .7)))


def page(w, h, nu, nv, th=.0005, z=None, notch=0, u1=.1):
    """平放的纸，正面朝上。z(x,y) 是起伏。notch 是左右两边中间的半圆缺口半径。标签 front back edge。"""
    def f(u, v):
        x, y = (u - .5) * w, (v - .5) * h
        if notch:
            c = np.sqrt(np.maximum(notch ** 2 - y ** 2, 0))
            k = np.clip(u / u1, 0, 1)
            x = np.where(u < u1, (-w / 2 + c) * (1 - k) + (-w / 2 + u1 * w) * k, x)
            k = np.clip((1 - u) / u1, 0, 1)
            x = np.where(u > 1 - u1, (w / 2 - c) * (1 - k) + (w / 2 - u1 * w) * k, x)
        return x, y, 0 * x
    p = sheet(f, nu, nv, th)
    planar(p, ['front'], ((1, 0, 0), (0, 1, 0)), rect=(-w / 2, -h / 2, w / 2, h / 2))
    planar(p, ['back'], ((-1, 0, 0), (0, 1, 0)), rect=(-w / 2, -h / 2, w / 2, h / 2))
    if z is not None:
        def bend(V):
            V[:, 2] += z(V[:, 0], V[:, 1])
            return V
        p.warp(bend)
    return p


def stand(g):
    """把平放（正面朝上、上边朝 +Y）的东西立起来朝 -Y。"""
    return g.rx(90)


def stud(r, h, c='gold', n=10):
    """铆钉、图钉帽：扁半球。"""
    return lathe([(0, 0, 'bot'), (r, 0), (r * .92, h * .5), (r * .6, h * .86), (0, h)], n, 80).col(M(c) if c in ('gold', 'steel', 'brass', 'iron', 'oldbrass', 'copper', 'darksteel') else C(c))


def ring(R, r, n=20, m=6, c='steel'):
    return torus(R, r, n, m).col(M(c))


def loop3(P, r, c='steel', m=6, n=6, closed=True):
    """过点的闭合金属丝。"""
    return tube(catmull(np.asarray(P, float), n, closed), r, m, closed=closed).col(M(c))


def tassel(L=.03, r=.005, c='crimson', cap='gold', n=8):
    """流苏，顶在原点，朝下。"""
    g = Grp()
    g += lathe([(0, -L, 'bot'), (r * 1.35, -L), (r * 1.15, -L * .55), (r * .8, -r * 1.6), (r * .5, -r * .8), (0, -r * .8)], n, 60).col(C(c, .1, .9), bot=C(c, .0, .1))
    g += lathe([(0, -r * 1.9, 'bot'), (r * .95, -r * 1.9), (r * 1.0, -r * 1.2), (r * .55, -r * .2), (0, 0)], n, 60).col(M(cap))
    return g


def whale_sdf(P, tail=1.0, fin=1.0):
    """小鲸鱼，头朝 -Y，体长约 1，肚子贴 z=0。"""
    b = s_ell(P, (0, -.13, .205), (.245, .37, .205))
    b = smin(b, s_ell(P, (0, -.22, .20), (.235, .27, .195)), .05)
    b = smin(b, s_cap(P, (0, .10, .20), (0, .36, .30), .145, .062), .09)
    b = smin(b, s_cap(P, (0, .36, .30), (0, .45, .43 * tail + .02), .062, .040), .05)
    for s in (-1, 1):
        m = rotm('z', s * 24) @ rotm('y', -s * 24) @ rotm('x', 38)
        b = smin(b, s_ell(s_rot(P, m, (s * .115, .505, .515 * tail)), (0, 0, 0), (.135, .072, .026)), .045)
        m = rotm('z', -s * 26) @ rotm('y', s * 30)
        b = smin(b, s_ell(s_rot(P, m, (s * .275, -.06, .095)), (0, 0, 0), (.125 * fin, .066, .024)), .03)
    return smax(b, .012 - P[:, 2], .03)


def whale3d(L, target=700, region='stonew', res=.026, **k):
    p = sdf(lambda P: whale_sdf(P, **k), (-.5, -.62, -.04), (.5, .74, .72), res, target, uv='yz')
    p.col(X(region))
    return p.sc(L / 1.05)


def screw(r, h=.0006, c='steel'):
    g = grp(cyl(r, h, h * .4, 8, 1).col(M(c)))
    g += rbox(r * 1.3, r * .3, h * .3, z=h * 1.0).col(C('ink', .1, .3))
    return g


def disc_sheet(R, nu, nv, th, f):
    """圆片，f 接收平面 (x,y) 返回三维坐标；中心在原点。"""
    def g(u, v):
        y = -np.cos(v * PI) * R * .9999          # 按角度均分，边缘才圆
        x = (u - .5) * 2 * np.sqrt(np.maximum(R * R - y * y, (R * .02) ** 2))
        return f(x, y)
    p = sheet(g, nu, nv, th)
    return p


def jingle(r, c='gold', n=14, loop=True):
    """铃铛：球身、腰线、朝前下方的开口和顶上的环。原点在球心。"""
    g = Grp()
    pt = lambda a: (r * math.cos(rad(a)), r * math.sin(rad(a)))
    g += lathe([(0, -r)] + [pt(a) for a in (-64, -40, -18, -6)] + [(r * 1.075, -.08 * r), (r * 1.075, .08 * r)] + [pt(a) for a in (6, 18, 40, 64)] + [(0, r)], n, 60).col(M(c))
    ph = lambda v: rad(-58 + 130 * v)
    g += sheet(lambda u, v: ((u - .5) * .16 * r, -r * 1.012 * np.sin(ph(v)), -r * 1.012 * np.cos(ph(v))), 1, 6, r * .03).col(C('ink', .05, .2))
    g += cyl(.18 * r, .05 * r, n=9).mv(0, 0, r * .985).rx(108).col(C('ink', .05, .2))
    if loop:
        g += ring(.25 * r, .08 * r, 10, 5, c).rx(90).mv(0, 0, r * 1.19)
    return g


def feather3(L, W, c, bend=.1, nv=9, arch=.10):
    """一根羽毛，根在原点，尖朝 +Y。"""
    def f(u, v):
        w = np.interp(v, [0, .10, .22, .50, .80, .94, 1], [.05, .08, .62, 1, .74, .40, .07])
        w = w * np.where(np.round(v * nv) % 3 == 2, .84, 1)
        s = u - .5
        return s * w * W + bend * L * v ** 2, v * L, arch * L * np.sin(v * PI) - (2 * s) ** 2 * w * W * .10
    p = sheet(f, 2, nv, .0009).col(C(c, .1, 1, by='v'), edge=C(c, .95, 1, by='k'))
    v = np.linspace(-.10, .86, 7)
    q = tube(np.stack([bend * L * v ** 2, v * L, arch * L * np.sin(np.clip(v, 0, 1) * PI) + .0006], 1), .0011, 4, scale=np.linspace(1, .5, 7)).col(C('cream', .5, 1))
    return grp(p, q)


def leaf3(L, W, c='leaf', bend=.25, nv=4, fold=.18):
    """叶片，根在原点，尖朝 +Y，朝上弯再垂下。"""
    def f(u, v):
        w = np.sin(np.clip(v * .96 + .04, 0, 1) * PI) ** .75
        s = u - .5
        return s * w * W, v * L, bend * L * np.sin(v * PI * .8) + np.abs(s) * w * W * fold * 2
    return grp(sheet(f, 2, nv, .0010).col(C(c, .15, .95, by='v'), edge=C(c, .8, 1, by='k')))


def onto(f, Q, d=(0, 1, 0), off=.001, far=1.):
    """把点沿 d 投到 SDF 表面，再退回 off。"""
    d = np.asarray(d, float)
    Q = np.asarray(Q, float).reshape(-1, 3) - d * far
    for _ in range(60):
        Q = Q + np.outer(f(Q), d) * .85
    if np.abs(f(Q)).max() > .002:
        raise ValueError('有点投不到表面上')
    return Q - d * off


def patch(f, sh, nu, nv, off=.0008, th=.0016, d=(0, 1, 0)):
    """贴在 SDF 表面的一块布：sh(u,v) 返回 (x, z)。"""
    def g(u, v):
        x, z = sh(u, v)
        P = onto(f, np.stack([x, 0 * x, z], -1), d, off)
        return tuple(P[:, i].reshape(np.shape(u)) for i in range(3))
    return sheet(g, nu, nv, th)


def band(w, h, r, bw, th, plane='yz', n=2):
    """套在矩形截面外的一圈带子（书的绑带、箱子的扎带）。w,h 是内孔尺寸，中心在原点。"""
    P = rrect(w + th, h + th, r + th / 2, n)
    o = np.zeros(len(P))
    path = np.stack([o, P[:, 0], P[:, 1]], 1) if plane == 'yz' else np.stack([P[:, 0], o, P[:, 1]], 1)
    up = (1, 0, 0) if plane == 'yz' else (0, 1, 0)
    return sweep(rrect(th, bw, th * .3, 1), path, True, up)


def rrects(w, h, r, n, sx, sy):
    """圆角矩形，直边再分 sx / sy 段（好让贴图按段重复）。"""
    A = rrect(w, h, r, n).reshape(4, n + 1, 2)
    out = []
    for i, k in enumerate((sy, sx, sy, sx)):
        a, b = A[i][-1], A[(i + 1) % 4][0]
        out += list(A[i]) + [a + (b - a) * j / k for j in range(1, k)]
    return np.array(out)


def ftile(p, tag, rot=False):
    """每个四边面都铺满整个区域。"""
    for i, t in enumerate(p.T):
        if t == tag and len(p.F[i]) == 4:
            p.UV[i] = [(0, 0), (1, 0), (1, 1), (0, 1)] if not rot else [(0, 0), (0, 1), (1, 1), (1, 0)]
    return p


def padlock(s, c='gold'):
    """心形小锁，平放，锁梁朝 +Y。"""
    g = Grp()
    g += prism(heart(s, 18), s * .30, s * .045, 1).col(M(c))
    P = np.vstack([[(-s * .24, s * .24, 0)], arc((0, s * .46, 0), s * .24, 180, 0, 7, 'xy'), [(s * .24, s * .24, 0)]])
    g += tube(P, s * .060, 6).mv(0, 0, s * .15).col(M('steel'))
    g += cyl(s * .085, s * .05, n=9).mv(0, s * .02, s * .275).col(C('ink', .05, .3))
    g += prism([(-s * .035, 0), (s * .035, 0), (s * .06, -s * .17), (-s * .06, -s * .17)][::-1], s * .046).mv(0, 0, s * .275).col(C('ink', .05, .3))
    return g


def minikey(L, c='gold'):
    """小钥匙，平放，沿 +X，匙柄在左。"""
    g = Grp()
    h = L * .055
    g += torus(L * .17, L * .055, 14, 6, ry=h).mv(-L * .33, 0, h).col(M(c))
    g += tube([(-L * .17, 0, h), (L * .5, 0, h)], L * .045, 7).col(M(c))
    for x in (.30, .43):
        g += rbox(L * .07, L * .17, h * 1.2, 0, h * .25, 1, 1).mv(L * x, -L * .10, h * .35).col(M(c))
    return g


def extx(P, w, b=0, seg=1, holes=(), ang=42):
    """(y, z) 平面里的轮廓沿 X 拉成 w 宽，水平居中。"""
    p = prism(P, w, b, seg, holes=holes, ang=ang)
    return p._lin(np.array([[0, 0, 1.], [1, 0, 0], [0, 1, 0]]), (-w / 2, 0, 0))


def reuv(p, tag, rot=False):
    """把某个标签的参数坐标拉伸到铺满 0..1。"""
    fs = [i for i, t in enumerate(p.T) if t == tag]
    q = np.array([w for i in fs for w in p.UV[i]])
    a, b = q.min(0), q.max(0)
    for i in fs:
        u = [((x - a[0]) / (b[0] - a[0] + 1e-12), (y - a[1]) / (b[1] - a[1] + 1e-12)) for x, y in p.UV[i]]
        p.UV[i] = [(y, 1 - x) for x, y in u] if rot else u
    return p


def settle(g, base, d=(0, 0, -1), sink=.0003):
    """沿 d 平移到刚好碰上 base，再陷进去 sink，保证贴住不悬空。"""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    def tree(ps):
        V, F = [], []
        for p in ps:
            F += [tuple(len(V) + k for k in f) for f in p.F]
            V += [Vector(v) for v in p.V]
        return BVHTree.FromPolygons(V, F), V
    ps = lambda q: [q] if isinstance(q, Part) else list(q)
    d = unit(np.asarray(d, float))
    (A, a), (B, b) = tree(ps(g)), tree(ps(base))
    u = Vector(d)
    hit = [h[3] for h in [B.ray_cast(v, u) for v in a] + [A.ray_cast(v, -u) for v in b] if h[0] is not None]
    if not hit:
        raise ValueError('沿这个方向碰不到东西')
    return g.mv(*(d * (min(hit) + sink)))
