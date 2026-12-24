"""陈设部件：石灯笼、鸟居、注连绳、石鲸、绘马架、告示牌、栅栏、桥……
全部局部坐标：正面朝 -y，原点在地面中心，1 单位 = 1 米。返回 Geo 或直接画进 g。"""
import math
import numpy as np
import kit
from kit import Geo, catmull, frame, resample, smooth, unit
from paint import FLUKE_H, WHALE

ST, RED, WOOD, DARK, PALE, WHITE = 'stone', 'trim:red', 'trim:wood', 'trim:dark', 'trim:pale', 'trim:white'
PLANK, IRON, GOLD, CLOTH, BAMB, VERD, ROPE, CONC, RUST = ('trim:' + n for n in ('plank', 'iron', 'gold', 'cloth', 'bamboo', 'verd', 'rope', 'conc', 'rust'))
WARM, GREEN = '#FFB35E', '#6DF2AE'
PI = math.pi
A3 = lambda *a: np.array(a, float)


# ---------- 小工具 ----------
def framed(g, mat, panel, pa, pb, z0, z1, fw=.05, dp=.03, fb=None, ft=None, n=(1, 1), bar=.03, bmat=None, out=0., **kw):
    """墙面上一块带框内缩的板（窗、灯面、嵌板）。pa、pb 是从外面看的左右下角；n = 格数，bar = 格条宽；
    out > 0 时整框从墙面凸出 out（补上外侧面），板面留在墙外 4 毫米以上。"""
    a, b = np.asarray(pa, float), np.asarray(pb, float)
    L = np.linalg.norm(b - a)
    t = (b - a) / L
    m = np.array([t[1], -t[0]])
    fb, ft = fw if fb is None else fb, fw if ft is None else ft
    if out:
        a, b, dp = a + m * out, b + m * out, min(dp, out - .004)
    O = lambda u, z, d: np.array([*(a + t * u - m * d), z])
    o = [O(0, z0, 0), O(L, z0, 0), O(L, z1, 0), O(0, z1, 0)]
    i0 = [O(fw, z0 + fb, 0), O(L - fw, z0 + fb, 0), O(L - fw, z1 - ft, 0), O(fw, z1 - ft, 0)]
    i1 = [O(fw, z0 + fb, dp), O(L - fw, z0 + fb, dp), O(L - fw, z1 - ft, dp), O(fw, z1 - ft, dp)]
    kw.setdefault('b', g.rng.random())
    if fw > 0:
        g.add(mat, np.array([[o[k], o[(k + 1) % 4], i0[(k + 1) % 4], i0[k]] for k in range(4)]), **kw)
    g.add(mat, np.array([[i0[k], i0[(k + 1) % 4], i1[(k + 1) % 4], i1[k]] for k in range(4)]), **kw)
    if out:
        e = [O(0, z0, out), O(L, z0, out), O(L, z1, out), O(0, z1, out)]
        g.add(mat, np.array([[e[k], e[(k + 1) % 4], o[(k + 1) % 4], o[k]] for k in range(4)]), **kw)
    if panel:
        g.quad(panel, *i1, **kw)
    w, h = L - 2 * fw, z1 - z0 - fb - ft
    for k in range(1, n[0]):                         # 竖格条
        u = fw + w * k / n[0]
        g.beam(bmat or mat, O(u, z0 + fb, dp - bar * .4), O(u, z1 - ft, dp - bar * .4), bar, bar * .8, bev=0, ends=False, up=(*m, 0), b=kw['b'])
    for k in range(1, n[1]):
        z = z0 + fb + h * k / n[1]
        g.beam(bmat or mat, O(fw, z, dp - bar * .4), O(L - fw, z, dp - bar * .4), bar * .8, bar, bev=0, ends=False, b=kw['b'])


def lampbox(g, mat, win, r, z0, z1, n=6, ph=0., fw=.03, dp=.018):
    """多棱灯室：每面石框加内缩的纸面。"""
    a = ph + 2 * PI * np.arange(n + 1) / n
    for i in range(n):
        framed(g, mat, win, (r * math.cos(a[i]), r * math.sin(a[i])), (r * math.cos(a[i + 1]), r * math.sin(a[i + 1])), z0, z1, fw, dp)


def hexroof(g, mat, r, z, h, n=6, ph=0., lift=.06, t=.05, inner=.12, ks=(1., .72, .42, .16), top=None):
    """多角小屋顶：翼角起翘，檐口有厚度，底面朝下。"""
    m = 2 * n
    a = ph + PI * np.arange(m) / n
    ev = np.arange(m) % 2 == 0
    cs = np.where(ev, 1., math.cos(PI / n))
    c, s = np.cos(a) * cs, np.sin(a) * cs
    ri = lambda k, zz: np.stack([r * k * c, r * k * s, zz], 1)
    L = lift * ev * 1.
    rows = [np.stack([inner * c, inner * s, np.full(m, z)], 1), ri(1., z + L), ri(1., z + t + L)]
    for k in ks[1:]:
        e = (1 - k) / (1 - ks[-1])
        rows.append(ri(k, z + t + h * e ** 1.3 + L * max(0., (k - .5) / .5) ** 2))
    G = np.array(rows)
    ao = np.ones(G.shape[:2])
    ao[0] = .6
    g.grid(top or mat, G, su=[False, False, False] + [True] * (len(ks) - 1), sv=~ev, cv=True, flip=True, along='v', ao=ao)


def lantern(h=2.0, seed=0, win='lamp:paper', rng=7):
    """春日灯笼：基坛、莲座、竿、中台、火袋、笠、宝珠。"""
    g = Geo(seed)
    P = PI / 6
    with g.at(sc=h / 2.0):
        g.lathe(ST, [(.44, -.15), (.44, .1), (.40, .14), (.28, .14)], 6, True, P)
        g.lathe(ST, [(.32, .14), (.32, .2), (.26, .27), (.15, .31), (.12, .31)], 6, True, P)
        g.lathe(ST, [(.135, .3), (.115, .40), (.115, .61), (.145, .648), (.115, .69), (.135, .95)], 7)
        g.lathe(ST, [(.15, .94), (.30, 1.05), (.315, 1.14), (.285, 1.165), (.1, 1.165)], 6, True, P)
        lampbox(g, ST, win, .205, 1.165, 1.5, 6, P)
        hexroof(g, ST, .47, 1.49, .25, 6, P, .075, .055, .17)
        g.lathe(ST, [(.105, 1.78), (.07, 1.84), (.1, 1.91), (0, 2.04)], 6)
    g.lamp((0, 0, .665 * h), WARM, rng, 'lantern')
    g.scyl(0, 0, .22 * h, -.3, h, 6, 'lantern')
    return g


def yukimi(h=1.05, seed=0):
    """雪见灯笼：四条弯腿、宽笠，放在水边。"""
    g = Geo(seed)
    with g.at(sc=h):
        for k in range(4):
            a = PI / 4 + k * PI / 2
            c, s = math.cos(a), math.sin(a)
            g.tube(ST, [(c * .34, s * .34, -.06), (c * .33, s * .33, .1), (c * .25, s * .25, .26), (c * .12, s * .12, .36)], [.055, .05, .06, .08], 5)
        g.lathe(ST, [(.08, .32), (.24, .37), (.27, .39), (.27, .44), (.2, .455), (.05, .455)], 6, True, PI / 6)
        lampbox(g, ST, 'lamp:paper', .17, .455, .68, 6, PI / 6, .026, .015)
        hexroof(g, ST, .56, .67, .2, 6, PI / 6, .05, .045, .14, (1., .75, .45, .13))
        g.lathe(ST, [(.06, .89), (.085, .93), (.06, .99), (0, 1.05)], 7)
    g.lamp((0, 0, .57 * h), WARM, 5, 'lantern')
    g.scyl(0, 0, .38 * h, -.3, h, 6, 'lantern')
    return g


def float_lamp(g, x, y, z, seed=0):
    """水面上漂的小纸灯：木底、四面糊纸、敞口。"""
    a = seed * 1.7
    with g.at(x, y, z, math.degrees(a)):
        g.box(PLANK, (0, 0, .02), (.40, .40, .06), bev=0, skip='z')
        q = [(-.13, -.13), (.13, -.13), (.13, .13), (-.13, .13)]
        for i in range(4):
            u, v = q[i], q[(i + 1) % 4]
            g.quad('lamp:paper', (*u, .05), (*v, .05), (v[0] * 1.12, v[1] * 1.12, .33), (u[0] * 1.12, u[1] * 1.12, .33))
        g.frame(DARK, (0, 0, .335), .33, .33, .035, .03) if hasattr(g, 'frame') else g.box(DARK, (0, 0, .335), (.32, .32, .025), bev=0)
        g.lamp((0, 0, .3), WARM, 3.2, 'lantern')


def tsuri(g, p, s=1., color=WARM, rng=4, lamp=True):
    """吊灯笼：铁框六角纸灯，p 是挂点（顶）。"""
    with g.at(*p, sc=s):
        g.beam(IRON, (0, 0, 0), (0, 0, -.14), .012, .012, ends=False)
        hexroof(g, 'trim:verd', .17, -.21, .06, 6, 0, .02, .015, .09, (1., .5, .12))
        lampbox(g, IRON, 'lamp:bulb', .105, -.4, -.2, 6, 0, .014, .008)
        g.lathe(IRON, [(0, -.47), (.05, -.45), (.12, -.42), (.12, -.4), (.05, -.4)], 6, True)
        if lamp:
            g.lamp((0, 0, -.3), color, rng, 'lantern')


# ---------- 纸垂与注连绳 ----------
def shide(g, p, s=.42, rot=0., sway=.5, side=1):
    """斜切闪电形的白纸垂，四折，每折往一侧错开。p 是上端，side 决定往哪边走。"""
    w, h, d = s * .27, s * .30, s * .10
    V, S = [], []
    for k in range(4):
        x = side * (k - 1.3) * w * .52
        zt, zb = -k * h * .80, -k * h * .80 - h
        y0, y1 = (.12 if k % 2 else -.08) * w, (-.08 if k % 2 else .12) * w
        V.append([(x - w / 2, y0, zb - d * side * .5), (x + w / 2, y0, zb + d * side * .5), (x + w / 2, y1, zt + d * side * .5), (x - w / 2, y1, zt - d * side * .5)])
        S.append([-zb, -zb, -zt, -zt])
    S = np.array(S) / (h * 3.4) * sway
    with g.at(*p, rot):
        g.add('print:paper', np.array(V), sway=S, two=True, bake=False, ao=np.array([1., .9, 1., .9])[:, None])


def tassel(g, p, L=.4, r=.07):
    """稻草穗。"""
    x, y, z = p
    with g.at(x, y, z):
        g.lathe(ROPE, [(0, -L), (r, -L), (r * .8, -L * .5), (r * .45, -.07), (r * .55, -.03), (.0, 0)], 7, ang=50)


def twisted(g, P, R, k=3, n=6, pitch=5.4, mat=PALE):
    """几股拧成的粗绳。"""
    P = np.asarray(P, float)
    R = np.broadcast_to(np.asarray(R, float), (len(P),))
    T = unit(np.gradient(P, axis=0))
    y = frame(T[0])[:, 1]
    Y = []
    for t in T:
        y = unit(y - t * (y @ t))
        Y.append(y)
    Y = np.array(Y)
    Z = np.cross(T, Y)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    for j in range(k):
        f = (2 * PI * (s / (pitch * R.mean()) + j / k))[:, None]
        g.tube(mat, P + .5 * R[:, None] * (np.cos(f) * Y + np.sin(f) * Z), .62 * R, n)


def shimenawa(g, a, b, sag=.3, r=.09, seg=14, shides=4, tassels=3, twist=False, s=.42, rot=0., even=False):
    """a→b 垂着的注连绳，中间粗两头细，挂纸垂和草穗。"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    t = np.linspace(0, 1, seg + 1)
    P = a + (b - a) * t[:, None]
    P[:, 2] -= sag * 4 * t * (1 - t)
    R = np.full(len(t), r) if even else r * (.42 + .58 * np.sin(PI * np.clip(t, .02, .98)) ** .7)
    twisted(g, P, R) if twist else g.tube(ROPE, P, R, 7)
    at = lambda u: np.array([np.interp(u, t, P[:, i]) for i in range(3)])
    rr = lambda u: float(np.interp(u, t, R))
    for i in range(shides):
        u = (i + .5) / shides
        shide(g, at(u) - (0, 0, rr(u) * .55), s, rot + g.rng.uniform(-9, 9), side=1 if u > .5 else -1)
    for i in range(tassels):
        u = (i + 1) / (tassels + 1)
        tassel(g, at(u) - (0, 0, rr(u) * .5), s * .95, s * .17)


def loop_rope(g, c, r, z, rope=.12, n=44, shides=7, s=.5, wob=None, twist=True, ph=0., a0=0., a1=2 * PI):
    """绕着树干、石头一圈的注连绳。wob(a) 给半径倍率。"""
    a = np.linspace(a0, a1, n)
    q = r * (np.ones(n) if wob is None else np.array([wob(v) for v in a]))
    P = np.stack([c[0] + q * np.cos(a), c[1] + q * np.sin(a), np.full(n, z)], 1)
    twisted(g, P, rope) if twist else g.tube(ROPE, P, rope, 6)
    for i in range(shides):
        v = ph + a0 + (a1 - a0) * (i + .5) / shides
        k = r * (1 if wob is None else wob(v)) + rope * 1.05
        shide(g, (c[0] + k * math.cos(v), c[1] + k * math.sin(v), z - rope * .4), s, math.degrees(v) + 90)
        if i % 2 == 0:
            v += (a1 - a0) / shides / 2
            k = r * (1 if wob is None else wob(v)) + rope * .9
            tassel(g, (c[0] + k * math.cos(v), c[1] + k * math.sin(v), z - rope * .5), s * .9, s * .15)


# ---------- 鲸 ----------
WT = [0, .012, .035, .075, .125, .185, .25, .32, .39, .46, .53, .60, .68, .76, .84, .92, 1.]
_wt = [0, .03, .09, .18, .3, .42, .54, .66, .78, .89, 1.]
_ww = [.13, .205, .27, .32, .335, .315, .27, .205, .138, .085, .056]
_wu = [.10, .175, .235, .285, .30, .28, .235, .18, .128, .09, .062]
_wd = [.12, .20, .265, .31, .315, .285, .22, .155, .105, .075, .055]


def whale(g, mat, L, spine, open_=0., upto=1., fin=1., fluke=1., inner=CLOTH, eye='print:plain_dark', sweep=1., fat=1., curl=.12, ring=(9, 13)):
    """石鲸：沿 spine[(y, z)]（头在前，朝 -y，单位 L）放样；open_ = 张嘴角度（度）。返回尾根位置。"""
    c = catmull(np.asarray(spine, float), 10)
    c = resample(c, n=200) * L
    ts = np.array([t for t in WT if t <= upto + 1e-6])
    f = lambda v: np.interp(ts, _wt, v) * L * fat
    W, U, D = f(_ww), f(_wu), f(_wd)
    W[0] = U[0] = D[0] = 0
    C2 = np.stack([np.interp(ts, np.linspace(0, 1, 200), c[:, i]) for i in (0, 1)], 1)
    d2 = np.stack([np.interp(ts, np.linspace(0, 1, 200), np.gradient(c[:, i])) for i in (0, 1)], 1)
    T = unit(np.column_stack([np.zeros(len(ts)), d2]))
    N = np.stack([np.zeros(len(ts)), -T[:, 2], T[:, 1]], 1)
    C = np.column_stack([np.zeros(len(ts)), C2])
    dl = math.radians(9)
    au, al = np.linspace(-dl, PI + dl, ring[0]), np.linspace(PI + dl, 2 * PI - dl, ring[1])

    def rows(a, pinch):
        R = C[:, None] + np.cos(a)[None, :, None] * W[:, None, None] * A3(1, 0, 0) \
            + (np.maximum(np.sin(a), 0)[None] * U[:, None] + np.minimum(np.sin(a), 0)[None] * D[:, None])[..., None] * N[:, None]
        ao = np.ones(R.shape[:2])
        if pinch:                                    # 喉部纵沟
            k = np.arange(len(a)) % 2 == 1
            m = (ts < .58) & (ts > .03)
            fade = (np.clip((.58 - ts) / .16, 0, 1) * np.clip((ts - .05) / .12, 0, 1))[:, None] * k * m[:, None]      # 吻端留光，不然脸像揉皱的纸
            R = R + (C[:, None] - R) * .06 * fade[..., None]
            ao -= .34 * fade
        return R, ao
    Gu, Au = rows(au, False)
    Gl, Al = rows(al, True)
    th = 6                                           # 嘴角所在截面
    m = np.arange(len(ts)) < th
    if open_:
        h = C[th] - N[th] * D[th] * .12
        q = math.radians(open_) * smooth((ts[th] - ts) / ts[th] * 1.7)
        for i in np.where(m)[0]:
            ca, sa = math.cos(q[i]), math.sin(q[i])
            r = Gl[i] - h
            Gl[i] = h + np.stack([r[:, 0], r[:, 1] * ca - r[:, 2] * sa, r[:, 1] * sa + r[:, 2] * ca], 1)
        for G, fl, arch in (((Gu[:th + 1, -1], Gu[:th + 1, 0]), False, .32), ((Gl[:th + 1, 0], Gl[:th + 1, -1]), True, .10)):
            l, r_ = G
            v = np.linspace(0, 1, 6)[None, :, None]
            S = l[:, None] * (1 - v) + r_[:, None] * v
            bump = (np.sin(np.linspace(0, PI, 6))[None] * arch * W[:th + 1, None] * (1 - np.linspace(0, 1, th + 1)[:, None] ** 3))[..., None] * N[:th + 1, None]      # 嘴角处上下颚并拢，不透光
            g.soft(inner, [(S + bump, fl, np.linspace(.8, .5, th + 1)[:, None])])
    else:                                            # 闭嘴：嘴线压一道深色
        for G, A, i in ((Gu, Au, 0), (Gu, Au, -1), (Gl, Al, 0), (Gl, Al, -1)):
            G[1:th, i] += (C[1:th] - G[1:th, i]) * .07
            A[1:th + 1, i] = .56
        P = np.concatenate([Gl[1:th + 2, 0][::-1], Gl[:th + 2, -1]])          # 刻一道嘴线，从左嘴角绕到右嘴角
        g.tube(mat, P, np.interp(np.abs(np.arange(len(P)) - th - 1), [0, th - 1, th + 1], [.013, .013, .004]) * L, 4, (False, False), ao=.40)
    g.soft(mat, [(Gu, False, Au), (Gl, False, Al)])
    if upto < 1:
        e = np.concatenate([Gu[-1], Gl[-1][1:-1]])
        g.poly(mat, e)
    # 眼
    i, a = 5, math.radians(12)
    for sx in (1, -1):
        p = C[i] + A3(sx, 0, 0) * math.cos(a) * W[i] * .955 + N[i] * math.sin(a) * U[i]
        with g.at(*p):
            g.lathe(mat, [(0, -.040 * L), (.030 * L, -.030 * L), (.040 * L, 0), (.032 * L, .030 * L), (0, .040 * L)], 8, ang=70)
        with g.at(*(p + A3(sx * .0135 * L, -.010 * L, -.002 * L))):
            g.lathe(eye, [(0, -.029 * L), (.023 * L, -.018 * L), (.029 * L, 0), (.023 * L, .018 * L), (0, .029 * L)], 7, ang=70, ao=.50 if eye == mat else 1.)
    # 胸鳍
    if fin:
        i = min(8, len(ts) - 2)
        for sx in (1, -1):
            a = math.radians(-24)
            p = C[i] + A3(sx, 0, 0) * math.cos(a) * W[i] * .93 + N[i] * math.sin(a) * D[i]
            X, Tn, Nn = A3(sx, 0, 0), T[i], N[i]
            k = np.array([(0, 0, 0), (.09, .05, -.05), (.17, .14, -.10), (.215, .26, -.13), (.225, .38, -.125)]) * L * fin
            cen = p + k[:, :1] * X + k[:, 1:2] * Tn + k[:, 2:] * Nn
            wd = np.array([.075, .092, .085, .058, .012]) * L * fin
            tk = np.array([.034, .028, .02, .013, .004]) * L * fin
            sd = unit(np.gradient(cen, axis=0))
            ch = unit(Tn - sd * (sd @ Tn)[:, None])
            up = np.cross(sd, ch)
            r = 2 * PI * np.arange(7) / 6
            G = cen[:, None] + (np.cos(r)[None, :, None] * ch[:, None] * wd[:, None, None]) + (np.sin(r)[None, :, None] * up[:, None] * tk[:, None, None])
            g.soft(mat, [(G, True, None)])
    # 背鳍
    if upto > .75:
        p, t_, n_ = C[12], T[12], N[12]
        o = [(-.075, 0), (-.02, .075), (.045, .10), (.03, .05), (.05, 0)]
        q = [p + n_ * (U[12] * .8 + z * L) + t_ * y * L for y, z in o]
        s_ = A3(.016 * L, 0, 0)
        g.poly(mat, [v + s_ for v in q][::-1])
        g.poly(mat, [v - s_ for v in q])
        g.add(mat, np.array([[q[k] + s_, q[k + 1] + s_, q[k + 1] - s_, q[k] - s_] for k in range(4)]))
    if fluke and upto >= 1:
        flukes(g, mat, C[-1] - T[-1] * .03 * L, T[-1], N[-1], .40 * L * fluke, .05 * L, curl)
    return C[-1], T[-1], N[-1]


def flukes(g, mat, p, T, U, F, th=.03, curl=.12):
    """尾鳍：左右两片，中间有缺口。p 尾根，T 尾巴指向，U 背侧。"""
    p, T, U = (np.asarray(v, float) for v in (p, T, U))
    X = unit(np.cross(T, U))
    s = np.array([0, .2, .42, .66, .86, 1.])
    lead = np.array([(.10, -.10), (.24, .10), (.45, .24), (.70, .42), (.90, .62), (1.02, .84)])
    trail = np.array([(0, .40), (.18, .56), (.42, .62), (.68, .70), (.88, .78), (1.0, .88)])
    tk = th * np.array([1., .8, .58, .36, .18, .04])
    for sx in (1, -1):
        Q = lambda v, h: p + sx * X * (v[:, :1] * F) + T * (v[:, 1:] * F) + U * h[:, None]
        cu = curl * F * s ** 2
        mid = lead * .55 + trail * .45
        G = np.stack([Q(lead, cu), Q(mid, cu + tk), Q(trail, cu), Q(mid, cu - tk), Q(lead, cu)], 1)
        g.grid(mat, G, su=True, sv=[False, True, False, True, False], flip=sx < 0)


GUARD = [(-.44, .30), (-.28, .30), (-.08, .29), (.12, .33), (.27, .47), (.325, .66), (.27, .86)]     # 俯卧翘尾
LEAP = [(-.46, .42), (-.30, .44), (-.10, .42), (.10, .36), (.26, .33), (.38, .42), (.42, .60)]


def wavebase(g, r, z, h=.13, seed=0, mat=ST, k=5):
    """两层水波形的石座。"""
    for i in range(2):
        a = np.linspace(0, 2 * PI, 30, endpoint=False)
        q = (1 - .14 * i) * (1 + .055 * np.cos(k * a + seed + i * 1.6) + .02 * np.cos(11 * a))
        g.slab(mat, np.stack([r[0] * q * np.cos(a), r[1] * q * np.sin(a)], 1), z + i * h * .8 - .02, z + (i + 1) * h * .8, bev=.03)


def guard_whale(open_=0., seed=0):
    """代替狛犬的石鲸：三层石座，上面卧着翘尾的鲸，尾根系注连绳。"""
    g = Geo(seed)
    for w, d, z0, z1 in ((1.62, 2.16, -.2, .22), (1.34, 1.86, .22, .40)):
        g.box(ST, (0, 0, (z0 + z1) / 2), (w, d, z1 - z0), bev=.03, skip='z')
    g.box(ST, (0, 0, .72), (1.10, 1.6, .64), bev=.03, skip='zZ', faces={'y': ST})
    framed(g, ST, 'print:houken', (-.17, -.8), (.17, -.8), .43, 1.01, .02, .015, out=.024)
    for sx in (-1, 1):                               # 侧面浮雕波纹
        for k in range(3):
            y = np.linspace(-.62, .62, 15)
            g.tube(ST, np.column_stack([np.full(15, sx * .555), y, .56 + k * .15 + .035 * np.sin(y * 9 + k * 1.4)]), .02, 4, (False, False))
    g.box(ST, (0, 0, 1.12), (1.36, 1.86, .16), bev=.03)
    wavebase(g, (.60, .80), 1.2, .11, seed)
    with g.at(0, .02, 1.28):
        L = 1.62
        whale(g, ST, L, GUARD, open_, inner=ST, ring=(9, 11), eye=ST)
        c = resample(catmull(np.array(GUARD), 10), n=200) * L
        i = 168                                       # 尾根的绳
        t = unit(np.array([0, *(c[i + 2] - c[i - 2])]))
        u = np.array([0, -t[2], t[1]])
        a = np.linspace(0, 2 * PI, 22)
        P = np.array([0, *c[i]]) + .205 * np.cos(a)[:, None] * A3(1, 0, 0) + .185 * np.sin(a)[:, None] * u
        g.tube(ROPE, P, .034, 6, (False, False))
        for q in (-1.15, -PI / 2, -1.99):
            shide(g, np.array([0, *c[i]]) + .22 * math.cos(q) * A3(1, 0, 0) + .2 * math.sin(q) * u + (0, -.03, 0), .24, math.degrees(q) + 90)
    g.sbox(0, 0, 1.62, 2.16, -.3, 2.6, tag='whale')
    return g


def pitted(g, mat, cells, y, r, dep, n=12, ao=1.):
    """朝 -y 的平面上凿圆坑。cells = [(x0, x1, z0, z1, 坑心x, 坑心z)]；r = (坑口, 坑底) 半径。返回坑底中心。"""
    a = 2 * PI * np.arange(n) / n
    cs = np.stack([np.cos(a), np.sin(a)], 1)
    m = n // 4
    F, B, S, SN, out = [], [], [], [], []
    for x0, x1, z0, z1, cx, cz in cells:
        A = np.column_stack([cx + r[0] * cs[:, 0], np.full(n, y), cz + r[0] * cs[:, 1]])
        D = np.column_stack([cx + r[1] * cs[:, 0], np.full(n, y + dep), cz + r[1] * cs[:, 1]])
        K = [A3(x1, y, z1), A3(x0, y, z1), A3(x0, y, z0), A3(x1, y, z0)]
        for q in range(4):
            F += [(K[q], A[(m * q + s + 1) % n], A[m * q + s]) for s in range(m)]
            F.append((K[q], K[(q + 1) % 4], A[m * (q + 1) % n]))
        B += [(D[0], D[i], D[i + 1]) for i in range(1, n - 1)]
        j = np.roll(np.arange(n), -1)
        S.append(np.stack([A, A[j], D[j], D], 1))
        nn = unit(np.column_stack([-cs[:, 0], np.full(n, -.25), -cs[:, 1]]))
        SN.append(np.stack([nn, nn[j], nn[j], nn], 1))
        out.append((cx, y + dep, cz))
    g.add(mat, np.array(F), ao=ao)
    g.add(mat, np.concatenate(S), N=np.concatenate(SN), ao=np.broadcast_to([.84, .84, .54, .54], (len(cells) * n, 4)).copy() * ao, bake=False)
    g.add(mat, np.array(B), ao=.80 * ao, bake=False)
    return out


PIT = .655                      # 空底座的坑底离地


def pit_base(seed=0):
    """两头石鲸之间的空底座：顶面正中一个手心大的凹坑，磨得很滑。"""
    g = Geo(seed)
    g.box(ST, (0, 0, .045), (.60, .60, .21), bev=.026, skip='z')
    g.box(ST, (0, 0, .345), (.43, .43, .40), bev=.022, skip='zZ')
    g.box(ST, (0, 0, .615), (.55, .55, .17), bev=.030, hole='Z')
    n, e = 16, .275 - .030
    a = 2 * PI * np.arange(n) / n
    R = np.array([(.067, .700), (.060, .6925), (.047, .675), (.027, .6595), (0, PIT)])
    G = np.stack([np.column_stack([r_ * np.cos(a), r_ * np.sin(a), np.full(n, z)]) for r_, z in R], 1)
    K = [A3(e, e, .70), A3(-e, e, .70), A3(-e, -e, .70), A3(e, -e, .70)]
    F = []
    for q in range(4):
        F += [(K[q], G[(4 * q + s + 1) % n, 0], G[4 * q + s, 0]) for s in range(4)]
        F.append((K[q], K[(q + 1) % 4], G[4 * (q + 1) % n, 0]))
    g.add(ST, np.array(F)[:, ::-1] if np.cross(F[0][1] - F[0][0], F[0][2] - F[0][0])[2] < 0 else np.array(F))
    g.grid(ST, G, su=True, sv=True, cu=True, flip=np.cross(G[1, 0] - G[0, 0], G[0, 1] - G[0, 0])[2] < 0, ao=np.broadcast_to([1., .92, .76, .64, .60], (n, 5)).copy(), bake=False)
    o = fluke_o(1) * (.150, -.128) + (0, .128)
    for f in (0, -90):                               # 朝南、朝参道两面：刻着鲸尾
        with g.at(0, 0, .205, f):
            with g.at(0, -.219, 0):
                g.extrude(ST, o, .016, 0, False, ao=.66, bake=False)
    g.sbox(0, 0, .60, .60, -.3, .70, tag='box')
    return g


def coin_wall(seed=0):
    """后院的矮石墙：正面（-y）三行五十个硬币大小的浅圆坑，17、16、17 错开半格。返回 (部件, 坑底中心，从左到右、从上到下)。"""
    g = Geo(seed)
    q = g.rng
    D, st, h, z0 = .36, .176, .22, .28
    for zc, hh, d, cut, bev in ((.06, .44, .50, (-1.60, -.60, .52, 1.60), .030), (1.02, .16, .48, (-1.60, -.30, .78, 1.60), .030)):      # 墙基、压顶
        for i, (a, b) in enumerate(zip(cut[:-1], cut[1:])):
            g.box(ST, ((a + b) / 2, 0, zc), (b - a, d + q.uniform(-.012, .012), hh), bev=bev, skip='z' if zc < .5 else '', hole=('x' if i else '') + ('X' if i < 2 else ''), ao=q.uniform(.90, 1.))
    for w_, d_, a, b, k in ((3.12, .42, -.10, .245, 'z'), (3.06, .326, .24, .96, 'zZ'), (3.12, .40, .945, 1.065, '')):          # 内芯：砌缝交角看不穿
        g.box(ST, (0, 0, (a + b) / 2), (w_, d_, b - a), bev=0, skip=k, ao=.5, bake=False)
    out = []
    for r, (n, cut) in enumerate(((17, (4, 9, 13)), (16, (3, 8, 12)), (17, (5, 9, 14)))):
        zc = z0 + h * (2.5 - r)
        xs = (np.arange(n) - (n - 1) / 2) * st
        e = [-1.55] + [(xs[c - 1] + xs[c]) / 2 for c in cut] + [1.55]
        for i, (a, b) in enumerate(zip(e[:-1], e[1:])):
            ao, bv = q.uniform(.90, 1.), .013
            g.box(ST, ((a + b) / 2, 0, zc), (b - a, D, h), bev=bv, hole='yzZ' + ('x' if i else '') + ('X' if i < len(e) - 2 else ''), ao=ao)
            x = xs[(xs > a) & (xs < b)]
            k = np.concatenate([[a + bv], (x[1:] + x[:-1]) / 2, [b - bv]])
            out += pitted(g, ST, [(k[j], k[j + 1], zc - h / 2 + bv, zc + h / 2 - bv, x[j], zc) for j in range(len(x))], -D / 2, (.032, .0296), .012, 12, ao)
    for (x, y, w_, d_, s_) in ((-1.22, .06, .30, .15, 1), (.98, .10, .22, .11, 2)):                   # 压顶上的苔
        a = np.linspace(0, 2 * PI, 9, endpoint=False)
        k = 1 + .22 * np.sin(a * 3 + s_) + .10 * np.sin(a * 5 + 2 * s_)
        g.slab('moss', np.stack([x + w_ * k * np.cos(a), y + d_ * k * np.sin(a)], 1), 1.09, 1.112, bev=.012)
    g.sbox(0, 0, 3.2, .50, -.3, 1.1, tag='stele')
    return g, out


# ---------- 鸟居 ----------
def lintel(g, W, H, dep, h, lift, mat, over=0., cap=None, n=11, seg_ao=1.):
    """反翘的横梁：截面 dep×h，两端上翘 lift；cap 给顶面换材质。"""
    x = np.linspace(-W / 2, W / 2, n)
    z = H + lift * np.abs(x / (W / 2)) ** 3
    P = np.column_stack([x, np.zeros(n), z])
    a, b, e = dep / 2, h / 2, min(.03, h * .12)
    if cap is None:
        sec = [(-a + e, -b), (a - e, -b), (a, -b + e), (a, b - e), (a - e, b), (-a + e, b), (-a, b - e), (-a, -b + e)]
        g.sweep(mat, P, sec, up=(0, 0, 1), closed=True, ao=seg_ao)
    else:
        sec = [(-a, -b), (a, -b), (a, b * .3), (-a, b * .3)]
        g.sweep(mat, P, sec, closed=True, ao=seg_ao)
        sec = [(-a - .03, b * .3 - .01), (a + .03, b * .3 - .01), (a + .03, b * .62), (0, b), (-a - .03, b * .62)]
        P2 = P * [1 + .06 / W, 1, 1]
        g.sweep(cap, P2, sec, closed=True)


def torii_stone(W=7.4, H=6.4, seed=0):
    """一之鸟居：明神样式，石柱收分、内倾，贯出头带楔，额束挂匾。"""
    g = Geo(seed)
    r0, r1 = .36, .30
    zt = H - .92
    for sx in (-1, 1):
        x0, x1 = sx * W / 2, sx * (W / 2 - .14)
        with g.at(x0, 0, 0):
            g.lathe(ST, [(.66, -.2), (.66, .13), (.62, .18), (.56, .2), (.5, .34), (.41, .42), (.36, .43)], 14)
        g.tube(ST, [(x0 + (x1 - x0) * t, 0, .4 + (zt - .4) * t) for t in (0, .3, .6, .85, 1)], [r0, r0 * .985, .33, .312, r1], 16, (False, False))
        with g.at(x1, 0, zt - .1):                    # 台轮
            g.lathe(ST, [(.30, 0), (.37, .02), (.37, .1), (.33, .12)], 16)
        g.scyl(x0, 0, .5, -.3, H, 8, 'torii')
        xn = sx * (W / 2 - .1)
        for d in (-1, 1):                             # 楔
            g.box(ST, (xn + d * .36, 0, zt * .765 + .24), (.1, .3, .12), bev=.015, skip='')
    zn = zt * .765
    g.beam(ST, (-W / 2 - .72, 0, zn), (W / 2 + .72, 0, zn), .27, .4, bev=.03)
    g.box(ST, (0, 0, (zn + .2 + zt) / 2), (.34, .24, zt - zn - .2), bev=.02, skip='zZ')
    lintel(g, W + 1.75, zt + .2, .44, .4, .22, ST)
    x = np.linspace(-1, 1, 11) * (W / 2 + 1.12)
    P = np.column_stack([x, np.zeros(11), zt + .4 + .25 * np.abs(x / x[-1]) ** 3])
    g.sweep(ST, P, [(-.33, 0), (.33, 0), (.36, .04), (.36, .24), (.30, .30), (0, .40), (-.30, .30), (-.36, .24), (-.36, .04)], closed=True)
    # 匾：微微前倾
    for sy, rot in ((-1, 0), (1, 180)):
        with g.at(0, sy * .2, zn + .13, rot, tilt=7):
            g.box('trim:gold', (0, -.05, .56), (.78, .1, 1.24), bev=.025, faces={'y': 'print:gaku'})
            g.box('trim:navy', (0, 0, .56), (.92, .06, 1.38), bev=.02)
    return g


def torii_red(W=4.3, H=4.4, seed=0, left=0, right=1, lamp=False, plaque=False, back=(2, 3), rope=False):
    """朱红鸟居：黑漆根、反翘笠木带黑顶、贯和楔；柱上写奉纳人。"""
    g = Geo(seed)
    q = g.rng
    r = .155 * q.uniform(.94, 1.06)
    zt = H - .52
    zn = zt - .5
    for sx, who, wb in ((-1, left, back[0]), (1, right, back[1])):
        x0, x1 = sx * W / 2, sx * (W / 2 - .05)
        with g.at(x0, 0, 0):
            g.lathe(ST, [(.30, -.35), (.30, .05), (.26, .09), (.15, .09)], 8)
            g.lathe('trim:iron', [(r + .012, .07), (r + .012, .60), (r + .002, .615)], 9)
        g.tube(RED, [(x0, 0, .58), (x0 + (x1 - x0) * .5, 0, zt * .5), (x1, 0, zt)], [r, r * .97, r * .9], 9, (False, False))
        for face, w in ((-1, who), (1, wb)):          # 贴在柱面上的字条（微弧）
            u = np.linspace(-1, 1, 3) * .80
            zz = (1.02, 3.02) if zn > 3.2 else (.8, 2.7)
            G = np.array([[(x0 - face * (r + .004) * math.sin(a), face * (r + .004) * math.cos(a), z) for z in zz] for a in u])
            G[..., 0] += (x1 - x0) * np.array(zz)[None] / zt
            g.grid('print:donor%d' % (w % 12), G)
        for d in (-1, 1):
            g.box('trim:iron', (sx * (W / 2 - .045) + d * (r + .045), 0, zn + .17), (.07, .17, .07), bev=0, skip='')
        g.scyl(x0, 0, .24, -.4, H, 6, 'torii')
    g.beam(RED, (-W / 2 - .42, 0, zn), (W / 2 + .42, 0, zn), .13, .27, bev=.015)
    for sx in (-1, 1):
        g.box('trim:iron', (sx * (W / 2 + .425), 0, zn), (.03, .15, .29), bev=0)
    g.box(RED, (0, 0, (zn + zt) / 2 + .06), (.16, .1, zt - zn - .1), bev=.012, skip='zZ')
    lintel(g, W + .95, zt + .11, .25, .22, .13, RED, n=5)
    lintel(g, W + 1.35, zt + .32, .34, .24, .16, RED, cap='trim:iron', n=7)
    if plaque:
        with g.at(0, -.13, zn - .02, tilt=6):
            g.box('trim:gold', (0, 0, .28), (1.24, .06, .5), bev=.015, faces={'y': 'print:gakuh'})
    if rope:
        shimenawa(g, (-W / 2 + .1, -.02, zn - .16), (W / 2 - .1, -.02, zn - .16), .28, .07, 12, 5, 0, s=.36)
    if lamp:
        tsuri(g, (0, 0, zn - .13), 1.25, WARM, 5)
    return g


# ---------- 木作 ----------
def giboshi(g, x, y, z0, z1, r=.07, mat=RED, cap=GOLD, n=8):
    """带宝珠头的望柱。"""
    g.cyl(mat, (x, y, z0), (x, y, z1), r, r, n, (False, False))
    with g.at(x, y, z1):
        g.lathe(cap, [(r * 1.12, -.09), (r * .82, 0), (r * 1.14, .065), (r * .72, .145), (0, .21)], n, ang=50)


def railing(g, pts, h=.85, post=1.3, mat=RED, cap=GOLD, z=None, solid=True, rails=(.42, .72), w=.065):
    """勾栏：望柱、三道横杆。pts 是地面折线（三维）。"""
    P = np.asarray(pts, float)
    for a, b in zip(P[:-1], P[1:]):
        L = np.linalg.norm(b - a)
        n = max(1, int(round(L / post)))
        for i in range(n + 1):
            if i == n and not np.allclose(b, P[-1]):
                continue
            q = a + (b - a) * i / n
            giboshi(g, q[0], q[1], q[2], q[2] + h + .06, .055, mat, cap, 6)
        up = A3(0, 0, 1)
        g.beam(mat, a + up * h * .97, b + up * h * .97, w * 1.25, w, bev=.01)
        for k in rails:
            g.beam(mat, a + up * h * k, b + up * h * k, w * .7, w * .8, bev=0, ends=False)
        g.beam(mat, a + up * .05, b + up * .05, w * 1.4, .1, bev=.01, ends=False)
        if solid:
            c, d = (a + b) / 2, b - a
            g.sbox(c[0], c[1], L, .16, min(a[2], b[2]) - .2, max(a[2], b[2]) + h, math.degrees(math.atan2(d[1], d[0])), 'rail')


def fluke_o(k=1):
    """鲸尾剪影（左右对称）：k=0 最简 12 点，k=1 控制点，k>1 细分。"""
    h = FLUKE_H[[0, 2, 4, 5, 6, 8, 10]] if k == 0 else FLUKE_H if k == 1 else catmull(FLUKE_H, k)
    return np.concatenate([h, (h * (-1, 1))[::-1][1:-1]])


def tail(w, h=None):
    """鲸尾剪影，原点在尾根中间，向上开；越小越省点。"""
    p = fluke_o(0 if w < .25 else 1 if w < .5 else 2)
    return np.column_stack([p[:, 0] * w, (1 - p[:, 1]) * (h or w)])


def gable(g, hx, yf, yb, H, Hb=None, c=.22, t=.12, mat='roof', und=PLANK, raf=.36, rsz=(.055, .08), barge=DARK, cap=GOLD, ridge=.26, tiles=False, ny=6, lift=0., gegyo=True, ends=True, rmat=None):
    """双坡（可前后不对称）屋顶：脊沿 x，z=0 是脊顶。带檐口厚度、椽子、博风板、脊。"""
    Hb = H if Hb is None else Hb
    nx = 9 if lift else 2
    xs = np.linspace(-hx, hx, nx)
    LF = lambda s: lift * np.abs(xs / hx) ** 4 * smooth((s - .3) / .7)
    ed = DARK if tiles else {'roof': VERD}.get(mat, mat)
    for sg, D, Hh in ((-1, yf, H), (1, yb, Hb)):
        s = np.linspace(0, 1, ny + 1)
        y, z = sg * D * s, -Hh * ((1 + c) * s - c * s * s)
        ln = np.concatenate([[0], np.cumsum(np.hypot(np.diff(y), np.diff(z)))])
        G = np.stack([np.stack([xs, np.full(nx, y[k]), z[k] + LF(s[k])], 1) for k in range(ny + 1)], 1)
        fl = sg < 0
        if tiles:                                    # 瓦：一层压一层 + 筒瓦
            m = max(5, int(ln[-1] / .30))
            sk = np.interp(np.linspace(0, ln[-1], m + 1), ln, s)
            zk = lambda v: -Hh * ((1 + c) * v - c * v * v)
            nrm = unit(A3(0, sg * Hh, D))
            for i in range(m):
                a, b = sk[i], sk[i + 1]
                A, B = A3(0, sg * D * a, zk(a)), A3(0, sg * D * b, zk(b)) + nrm * .035
                q = [(-hx, *B[1:]), (hx, *B[1:]), (hx, *A[1:]), (-hx, *A[1:])]
                r = [(-hx, B[1] - nrm[1] * .04, B[2] - nrm[2] * .04), (hx, B[1] - nrm[1] * .04, B[2] - nrm[2] * .04), (hx, *B[1:]), (-hx, *B[1:])]
                for v, ao in ((q, 1.), (r, .7)):
                    v = np.array(v)
                    g.add('trim:navy', v[None] if fl else v[None, ::-1], ao=ao)
            for x in np.arange(-hx + .12, hx - .05, .38):
                mid = [A3(x, y[k], z[k]) + nrm * .02 for k in range(0, ny + 1, 2)]
                g.tube('trim:navy', mid, .055, 5, (False, True), flat=False)
        else:
            uv = np.stack(np.meshgrid(xs / 2.4, -ln / 2.4, indexing='ij'), -1) + g.rng.integers(0, 4) * np.array([.25, 0])
            g.grid(mat, G, su=True, sv=True, flip=fl, uv=uv)
        B = G - (0, 0, t)
        g.grid(und, B, su=True, sv=True, flip=not fl, ao=.72, along='u')
        e0, e1 = G[:, -1], B[:, -1]
        E = np.stack([e1, e0], 1)
        g.grid(ed, E, su=True, sv=False, flip=sg > 0)
        for k, x in ((0, -1), (-1, 1)):              # 山面厚度
            V = np.stack([B[k], G[k]], 1)
            g.grid(ed, V, su=True, sv=False, flip=(x * sg) < 0)
        if raf:
            n = max(2, int(2 * hx / raf))
            for x in np.linspace(-hx + .1, hx - .1, n):
                for a, b in ((.06, .52), (.52, .985)):
                    za, zb = (-Hh * ((1 + c) * v - c * v * v) - t - rsz[1] / 2 + lift * abs(x / hx) ** 4 * float(smooth((v - .3) / .7)) for v in (a, b))
                    g.beam(barge, (x, sg * D * a, za), (x, sg * D * b, zb), *rsz, bev=0, ends=b > .9, ao=.85)
        if ends:
            for x in (-1, 1):                         # 博风板
                k = np.linspace(0, ny, 5).astype(int)
                P = np.column_stack([np.full(5, x * (hx + .015)), y[k], z[k] + LF(1)[0] * (s[k] ** 3) - t * .62])
                g.sweep(barge, P, [(-.03, -.13), (.03, -.13), (.03, .12), (-.03, .12)], closed=True, up=(0, 0, 1))
                g.box(cap, (x * (hx + .02), y[-1] - sg * .07, z[-1] - t * .62 + LF(1)[0]), (.075, .16, .26), bev=0, R=None)
    if ends and gegyo:
        for x in (-1, 1):
            o = fluke_o(0 if hx < 1.9 else 1) * (.24, -.2)
            with g.at(x * (hx + .055), 0, -t - .16, 90 * x):
                g.extrude(cap, o, .035, 0, True)
    if ridge:
        rm = rmat or ('trim:navy' if tiles else VERD)
        w = ridge
        g.box(rm, (0, 0, .03), (2 * hx + .06, w, .12), bev=.012, skip='z')
        g.box(WHITE if tiles else rm, (0, 0, .03 + .06 + .03), (2 * hx, w * .72, .06), bev=0, skip='zZ')
        g.box(rm, (0, 0, .03 + .06 + .06 + w * .16), (2 * hx + .08, w * .86, w * .32), bev=w * .12, skip='z')
        for x in (-1, 1):                             # 脊端：鲸尾
            o = fluke_o(0 if hx < 1.9 else 1) * (1, -1) * w * 1.05
            with g.at(x * (hx + .07), 0, w * 1.05 + .02, 90 * x):
                g.extrude(rm, o, .07, .01, True)


def board(pr, w, h, z=.75, roof=True, seed=0, back=None, legs=True, mat=WOOD, post=.09, thick=.05):
    """木牌：两根腿、边框、内缩画面，顶上一个小披檐。"""
    g = Geo(seed)
    if legs:
        for sx in (-1, 1):
            g.box(mat, (sx * (w / 2 + .06), 0, (z + h + (.18 if roof else .1)) / 2 - .1), (post, post, z + h + (.18 if roof else .1) + .2), bev=.01, skip='z')
            g.box(ST, (sx * (w / 2 + .06), 0, .0), (post + .12, post + .12, .16), bev=.02, skip='z')
        g.beam(mat, (-w / 2, 0, z - .28), (w / 2, 0, z - .28), .045, .07, bev=0, ends=False)
    framed(g, mat, pr, (-w / 2, -.04), (w / 2, -.04), z, z + h, .0 if w < .6 else .045, .02)
    if back:
        framed(g, mat, back, (w / 2, .04), (-w / 2, .04), z, z + h, .045, .02)
    else:
        g.quad(PLANK, (w / 2, .04, z), (-w / 2, .04, z), (-w / 2, .04, z + h), (w / 2, .04, z + h))
    g.add(mat, np.array([[(-w / 2, .04, z), (w / 2, .04, z), (w / 2, -.04, z), (-w / 2, -.04, z)], [(-w / 2, -.04, z + h), (w / 2, -.04, z + h), (w / 2, .04, z + h), (-w / 2, .04, z + h)]]))
    if not legs:
        g.add(mat, np.array([[(-w / 2, .04, z), (-w / 2, -.04, z), (-w / 2, -.04, z + h), (-w / 2, .04, z + h)], [(w / 2, -.04, z), (w / 2, .04, z), (w / 2, .04, z + h), (w / 2, -.04, z + h)]]))
    if roof:
        with g.at(0, 0, z + h + .32):
            gable(g, w / 2 + .26, .3, .3, .19, t=.05, raf=0, ridge=.09, gegyo=False, ny=3, c=.1)
    if legs:
        g.sbox(0, 0, w + .3, .24, -.2, z + h, tag='board')
    return g


def ema_rack(w=2.7, seed=0, k0=0, both=True):
    """绘马架：四道横杆，绘马叠着挂，顶上小铜檐。"""
    g = Geo(seed)
    q = g.rng
    for sx in (-1, 1):
        g.box(DARK, (sx * w / 2, 0, 1.06), (.12, .12, 2.5), bev=.015, skip='z')
        g.box(ST, (sx * w / 2, 0, .02), (.3, .3, .2), bev=.025, skip='z')
        g.beam(DARK, (sx * w / 2, -.42, 2.02), (sx * w / 2, .42, 2.02), .08, .1)
    zs = (.88, 1.2, 1.52, 1.84)
    for z in zs:
        g.beam(WOOD, (-w / 2 - .1, 0, z), (w / 2 + .1, 0, z), .05, .06)
    for x in np.arange(-w / 2 + .2, w / 2 - .1, .24):
        g.beam(WOOD, (x, 0, .56), (x, 0, 2.05), .024, .02, bev=0, ends=False, up=(0, 1, 0))
    g.beam(DARK, (-w / 2, 0, .56), (w / 2, 0, .56), .06, .08, ends=False)
    k = k0
    out = np.array([(-.5, 0), (.5, 0), (.5, .70), (0, 1.), (-.5, .70)]) * (.252, .187)
    for side in ((-1, 1) if both else (-1,)):
        for z in zs:
            x = -w / 2 + .12 + q.uniform(0, .1)
            while x < w / 2 - .2:
                for lay in range(1 + int(q.random() < .5)):
                    a = q.normal() * 5
                    y = side * (.045 + .02 * lay + q.uniform(0, .008))
                    dx = lay * q.uniform(-.06, .06)
                    with g.at(x + .1 + dx, y, z - .03, 0 if side < 0 else 180, roll=a, tilt=-3):
                        with g.at(0, 0, -.235 - lay * .012):
                            g.extrude(PALE, out, .013, 0, False, 'print:ema%d' % (k % 16))
                        g.quad(CLOTH, (-.013, -.01, -.075), (.013, -.01, -.075), (.004, -.004, .035), (-.004, -.004, .035))
                    k += int(q.integers(1, 6))
                x += q.uniform(.235, .36)
    with g.at(0, 0, 2.52):
        gable(g, w / 2 + .38, .62, .62, .36, t=.07, raf=.42, rsz=(.04, .05), ridge=.14, ny=4)
    g.sbox(0, 0, w + .2, .3, -.2, 2.2, tag='rack')
    return g


def tie_rack(w=2.2, seed=0):
    """系签架：横绳上绑满白签。"""
    g = Geo(seed)
    q = g.rng
    for sx in (-1, 1):
        g.box(RED, (sx * w / 2, 0, .72), (.085, .085, 1.7), bev=.012, skip='z')
        g.box(ST, (sx * w / 2, 0, .02), (.24, .24, .18), bev=.02, skip='z')
        g.box(GOLD, (sx * w / 2, 0, 1.59), (.1, .1, .05), bev=.01)
    V, S = [], []
    for z in np.linspace(.42, 1.42, 6):
        g.beam(ROPE, (-w / 2, 0, z), (w / 2, 0, z), .014, .014, bev=0, ends=False)
        x = -w / 2 + .1
        while x < w / 2 - .08:
            if q.random() < .88:
                for d in (-1, 1):                     # 绳结两侧垂下的两条纸
                    a, L = d * q.uniform(.25, .6), q.uniform(.07, .115)
                    ux, uz = math.sin(a), -math.cos(a)
                    y = -.012 * d
                    V.append([(x + ux * L - .013, y, z + uz * L), (x + ux * L + .013, y, z + uz * L), (x + .013, y, z + .012), (x - .013, y, z + .012)])
                    S.append([.25, .25, 0, 0])
            x += q.uniform(.055, .09)
    g.add('print:paper', np.array(V), sway=np.array(S), two=True, bake=False)
    g.sbox(0, 0, w + .15, .2, -.2, 1.6, tag='rack')
    return g


def hokora(s=1., seed=0, fence=False, torii=True, offer=True):
    """小祠：石座、木身、铜檐，门前摆供品。"""
    g = Geo(seed)
    with g.at(sc=s):
        g.box(ST, (0, 0, .14), (1.3, 1.25, .5), bev=.03, skip='z')
        g.box(ST, (0, .05, .5), (.98, .95, .26), bev=.025, skip='z')
        g.box(WOOD, (0, .1, .68), (.8, .74, .08), bev=.012)
        for sx in (-1, 1):
            for y in (-.16, .38):
                g.box(DARK, (sx * .28, y, 1.0), (.065, .065, .62), bev=.008, skip='zZ')
        g.box(PALE, (0, .12, 1.0), (.5, .48, .6), bev=0, skip='yzZ')
        framed(g, DARK, 'window:lattice', (-.245, -.13), (0, -.13), .74, 1.28, .03, .02)
        framed(g, DARK, 'window:lattice', (0, -.13), (.245, -.13), .74, 1.28, .03, .02)
        g.box(GOLD, (0, -.145, 1.0), (.05, .02, .07), bev=0)
        g.beam(DARK, (-.42, -.16, 1.33), (.42, -.16, 1.33), .06, .08)
        for sx in (-1, 1):
            g.box(RED, (sx * .33, -.42, .97), (.05, .05, .52), bev=.006, skip='zZ')
        with g.at(0, .1, 1.78):
            gable(g, .62, .78, .5, .44, .34, t=.07, raf=.2, rsz=(.035, .045), ridge=.12, ny=4)
        shimenawa(g, (-.33, -.44, 1.2), (.33, -.44, 1.2), .05, .035, 8, 3, 0, s=.17)
        for i in range(2):                            # 供桌的杯和饭团
            g.box(ST, (0, -.62 - .22 * i, .22 - .16 * i), (.86, .26, .32), bev=.02, skip='z')
        if offer:
            for x in (-.2, .2):
                with g.at(x, -.6, .38):
                    g.lathe(WHITE, [(.03, 0), (.05, .02), (.045, .1), (.02, .13), (.02, .16)], 7)
            with g.at(0, -.6, .38):
                g.lathe(WHITE, [(.07, 0), (.085, .02), (.05, .02)], 8)
                g.lathe('print:paper', [(.055, .02), (.06, .06), (.03, .11), (0, .12)], 7, ang=60)
    if torii:
        with g.at(0, -1.45 * s, 0, sc=.42 * s):
            g.put(torii_red(3.2, 4.0, seed + 3, seed, seed + 1))
    g.sbox(0, 0, 1.35 * s, 1.3 * s, -.3, 1.8 * s, tag='hokora')
    return g


def nobori(i=0, seed=0, h=2.9):
    """奉纳旗：竹竿加长旗，旗面随风。"""
    g = Geo(seed)
    g.lathe(CONC, [(.2, -.02), (.2, .07), (.15, .12), (.04, .12)], 10)
    g.cyl(BAMB, (0, 0, .05), (0, 0, h), .022, .017, 6)
    g.cyl(BAMB, (-.03, 0, h - .1), (.62, 0, h - .1), .012, .012, 5)
    with g.at(.31, 0, h - .13):
        g.sheet('print:nobori%d' % (i % 2), .58, 2.16, True, .55, (3, 6), .05)
    g.scyl(0, 0, .1, -.2, h, 6, 'pole')
    return g


# ---------- 栅栏 ----------
def kakine(g, P, h=.95, post=1.5, seed=0, solid=False):
    """四目篱：竹桩、横竹、竖竹，黑绳扎结。P 是带高度的折线。"""
    rng = np.random.default_rng(seed)
    P = np.asarray(P, float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, :2], axis=0), axis=1))])
    at = lambda u: np.array([np.interp(u, s, P[:, i]) for i in range(3)])
    n = max(1, int(round(s[-1] / post)))
    us = np.linspace(0, s[-1], n + 1)
    for u in us:
        p = at(u)
        g.cyl(DARK, p - (0, 0, .3), p + (0, 0, h * rng.uniform(.98, 1.06)), .045, .042, 6, (False, True))
    for a, b in zip(us[:-1], us[1:]):
        A, B = at(a), at(b)
        for k in (.32, .8):
            g.cyl(BAMB, A + (0, 0, h * k), B + (0, 0, h * k), .02, .02, 5, (False, False))
        m = max(2, int((b - a) / .3))
        for i in range(1, m):
            p = A + (B - A) * i / m
            o = .03 * (1 if i % 2 else -1)
            d = unit(B - A)
            p = p + A3(-d[1], d[0], 0) * o
            g.cyl(BAMB, p - (0, 0, .12), p + (0, 0, h * rng.uniform(.93, 1.0)), .018, .017, 4, (False, True))
            for k in (.32, .8):                           # 绳结
                c, e, u = p + (0, 0, h * k), d * .030, A3(0, 0, .022)
                w = A3(-d[1], d[0], 0) * (.021 if o > 0 else -.021)
                f = [c + w - e - u, c + w + e - u, c + w + e + u, c + w - e + u]
                g.add('trim:iron', np.array([f if o < 0 else f[::-1]]), ao=.9)


def ropefence(g, P, h=.8, post=1.9, seed=0, ropes=(.92, .55)):
    """木桩麻绳栏。"""
    rng = np.random.default_rng(seed)
    P = np.asarray(P, float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, :2], axis=0), axis=1))])
    at = lambda u: np.array([np.interp(u, s, P[:, i]) for i in range(3)])
    n = max(1, int(round(s[-1] / post)))
    us = np.linspace(0, s[-1], n + 1)
    for u in us:
        p = at(u)
        k = h * rng.uniform(.96, 1.08)
        g.cyl(WOOD, p - (0, 0, .3), p + (rng.normal() * .015, rng.normal() * .015, k), .062, .055, 6, (False, True))
    for a, b in zip(us[:-1], us[1:]):
        A, B = at(a), at(b)
        for k in ropes:
            t = np.linspace(0, 1, 5)
            Q = (A + (B - A) * t[:, None]) + np.column_stack([np.zeros((5, 2)), h * k - .3 * t * (1 - t)])
            g.tube(ROPE, Q, .02, 4, (False, False))


def tamagaki(g, a, b, z, h=1.12, names=True, seed=0, step=.34, solid=True):
    """石玉垣：刻着捐赠人名字的石柱一根根排开。从外侧看 a 左 b 右。"""
    rng = np.random.default_rng(seed)
    a, b = np.array(a, float), np.array(b, float)
    L = np.linalg.norm(b - a)
    t = (b - a) / L
    m = np.array([t[1], -t[0]])
    R = np.stack([A3(*t, 0), A3(-m[0], -m[1], 0), A3(0, 0, 1)], 1)
    n = max(2, int(round(L / step)))
    u0, v0, u1, v1 = kit.RECTS['print:names']
    c = (a + b) / 2
    g.box(ST, (c[0], c[1], z + .06), (L, .34, .26), bev=.02, R=R, skip='z')
    for i in range(n + 1):
        big = i % 8 == 0
        w, hh = (.24, h + .16) if big else (.165, h + rng.uniform(-.01, .01))
        p = a + t * L * i / n
        if big:
            g.box(ST, (p[0], p[1], z + .15 + hh / 2), (w, w, hh), bev=.02, R=R, skip='z')
            g.box(ST, (p[0], p[1], z + .15 + hh + .03), (w + .06, w + .06, .07), bev=.02, R=R)
            continue
        top = z + .15 + hh
        x, y = w / 2, w / 2
        lo, e = z + .15, .03
        P = lambda sx, sy, zz: A3(p[0], p[1], zz) + R @ A3(sx * x, sy * y, 0)
        ao = rng.uniform(.9, 1)
        k = rng.integers(16)
        q = np.array([P(-1, -1, lo), P(1, -1, lo), P(1, -1, top - e), P(-1, -1, top - e)])
        if names:
            uv = np.array([[(u0 + (u1 - u0) * k / 16, v0), (u0 + (u1 - u0) * (k + 1) / 16, v0), (u0 + (u1 - u0) * (k + 1) / 16, v1), (u0 + (u1 - u0) * k / 16, v1)]])
            g.add('print:names', q[None], UV=uv, ao=ao)
        else:
            g.add(ST, q[None], ao=ao)
        side = [[P(1, -1, lo), P(1, 1, lo), P(1, 1, top - e), P(1, -1, top - e)], [P(1, 1, lo), P(-1, 1, lo), P(-1, 1, top - e), P(1, 1, top - e)], [P(-1, 1, lo), P(-1, -1, lo), P(-1, -1, top - e), P(-1, 1, top - e)]]
        g.add(ST, np.array(side), ao=ao)
        A = A3(p[0], p[1], top)
        cr = [P(-1, -1, top - e), P(1, -1, top - e), P(1, 1, top - e), P(-1, 1, top - e)]
        g.add(ST, np.array([[cr[j], cr[(j + 1) % 4], A] for j in range(4)]), ao=ao)
    g.beam(ST, (*(a), z + .15 + h * .66), (*(b), z + .15 + h * .66), .07, .11, bev=0, ends=False)
    if solid:
        g.sbox(c[0], c[1], L, .34, z - .3, z + h + .2, math.degrees(math.atan2(t[1], t[0])), 'tamagaki')


# ---------- 桥 ----------
def bridge(L=6.8, W=2.1, rise=.85, z0=0., z1=0., seed=0):
    """朱漆拱桥：弧梁、横铺桥板、勾栏带宝珠柱。局部 y 从 0 到 L。"""
    g = Geo(seed)
    f = lambda y: z0 + (z1 - z0) * y / L + rise * np.maximum(np.sin(PI * np.clip(np.asarray(y, float) / L, 0, 1)), 0) ** .92
    y = np.linspace(-.12, L + .12, 19)
    Z = np.array([f(v) for v in y])
    for sx in (-1, 1):
        g.sweep(RED, np.column_stack([np.full(19, sx * (W / 2 - .02)), y, Z - .13]), [(-.07, -.17), (.07, -.17), (.07, .15), (-.07, .15)], closed=True)
    g.sweep(DARK, np.column_stack([np.zeros(19), y, Z - .17]), [(-.06, -.09), (.06, -.09), (.06, .09), (-.06, .09)], closed=True)
    n = int(L / .235)
    e = np.linspace(-.1, L + .1, n + 1)
    for i in range(n):
        a, b = e[i] + .008, e[i + 1] - .008
        za, zb = f(a) + .035, f(b) + .035
        w = W / 2 + .07
        T = [(-w, a, za), (w, a, za), (w, b, zb), (-w, b, zb)]
        B = [(x, v, z - .06) for x, v, z in T]
        ao = g.rng.uniform(.9, 1)
        g.add('trim:wood', np.array([T]), ao=ao)
        g.add('trim:wood', np.array([[B[0], B[1], T[1], T[0]], [B[1], B[2], T[2], T[1]], [B[2], B[3], T[3], T[2]], [B[3], B[0], T[0], T[3]]]), ao=ao * .92)
    for sx in (-1, 1):
        x = sx * (W / 2 - .02)
        py = np.linspace(.12, L - .12, 6)
        for i, v in enumerate(py):
            giboshi(g, x, v, f(v) - .05, f(v) + (1.08 if i in (0, 5) else .98), .078 if i in (0, 5) else .062, RED, GOLD)
        ry = np.linspace(.12, L - .12, 17)
        rz = np.array([f(v) for v in ry])
        g.tube(RED, np.column_stack([np.full(17, x), ry, rz + .9]), .045, 7)
        for k in (.32, .62):
            g.tube(RED, np.column_stack([np.full(17, x), ry, rz + k]), .028, 5, (False, False))
        for v in np.arange(.5, L - .3, .42):
            if np.abs(py - v).min() > .12:
                g.beam(RED, (x, v, f(v) + .02), (x, v, f(v) + .88), .035, .035, bev=0, ends=False)
    g.arch = f
    return g


def shishiodoshi(seed=0):
    """添水：竹筒接水，满了就磕一下石头。A_shishi 绕横轴转。"""
    g = Geo(seed)
    g.rock((.52, .02, 0), (.26, .3, .22), 5, 1, .3)
    for y in (-.13, .13):
        g.cyl(BAMB, (0, y, -.1), (0, y, .52), .028, .026, 6)
    g.cyl(BAMB, (0, -.17, .42), (0, .17, .42), .012, .012, 5)
    with g.obj('A_shishiodoshi', (0, 0, .42), 'turn', (0, 1, 0), 26, 5.0, 'loop'):
        a = math.radians(-16)
        d = A3(math.cos(a), 0, math.sin(a))
        g.cyl(BAMB, A3(0, 0, .42) - d * .42, A3(0, 0, .42) + d * .54, .047, .047, 8, (False, True), rings=3)
        g.cyl('trim:dark', A3(0, 0, .42) - d * .418, A3(0, 0, .42) - d * .30, .038, .038, 8, (False, False))
    g.cyl(BAMB, (-1.0, 0, -.1), (-1.0, 0, .86), .035, .033, 7)
    g.cyl(BAMB, (-1.08, 0, .82), (-.44, 0, .66), .026, .024, 7, (True, False))
    g.quad('water', (-.455, -.012, .46), (-.435, .012, .46), (-.435, .012, .665), (-.455, -.012, .665), bake=False)
    g.quad('water', (-.435, .012, .46), (-.455, -.012, .46), (-.455, -.012, .665), (-.435, .012, .665), bake=False)
    return g


# ---------- 杂件 ----------
def ladle(g, p, rot=0, tilt=0):
    """竹勺。"""
    with g.at(*p, rot, tilt):
        g.cyl(BAMB, (0, -.02, .015), (0, .40, .03), .009, .008, 5)
        with g.at(0, -.06, 0):
            g.lathe(BAMB, [(.038, -.025), (.042, .035)], 8)
            g.lathe(BAMB, [(.034, .035), (.032, -.015), (0, -.018)], 8)


def bucket(g, x, y, z, r=.15, h=.24, mat=WOOD, fill='water'):
    with g.at(x, y, z):
        g.lathe(mat, [(r * .86, 0), (r, h), (r * .9, h), (r * .84, h * .72)], 10, ang=20)
        for k in (.18, .74):
            g.lathe(IRON, [(r * (.87 + .14 * k), h * k), (r * (.88 + .14 * k), h * (k + .09))], 10)
        if fill:
            g.poly(fill, [(r * .86 * math.cos(a), r * .86 * math.sin(a), h * .74) for a in np.linspace(0, 2 * PI, 10, endpoint=False)], bake=False)


def broom(g, p0, p1, r=.12):
    """靠着的竹扫帚。p0 着地端，p1 柄端。"""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = p1 - p0
    g.cyl(BAMB, p0 + d * .3, p1, .014, .013, 5)
    g.tube(DARK, [p0, p0 + d * .16, p0 + d * .34], [r, r * .62, .024], 7, (True, True), flat=True)


def barrel(g, x, y, z, pr='print:crest', r=.29, h=.56, rot=0):
    """菰樽：裹草席的酒桶，正面圆徽。"""
    with g.at(x, y, z, rot):
        g.lathe(WHITE, [(r * .86, 0), (r, h * .16), (r * 1.03, h * .5), (r, h * .84), (r * .86, h), (r * .7, h), (r * .7, h * .96), (0, h * .96)], 12, ang=40)
        for k in (.2, .8):
            g.tube(ROPE, [(r * 1.02 * math.cos(a), r * 1.02 * math.sin(a), h * k) for a in np.linspace(0, 2 * PI, 13)], .016, 4, (False, False))
        a = np.linspace(-.62, .62, 5)
        G = np.array([[(r * 1.045 * math.sin(v), -r * 1.045 * math.cos(v), zz) for zz in (h * .26, h * .74)] for v in a])
        g.grid(pr, G)


def windchime(g, p, L=.3, k=0, rot=0., col=None):
    """玻璃风铃：线、碗、纸签；p 是挂点。"""
    with g.at(*p, rot):
        g.beam('trim:cloth', (0, 0, 0), (0, 0, -L - .1), .006, .006, bev=0, ends=False)
        with g.at(0, 0, -L):
            r = .062
            g.lathe('glass', [(r * .84, -.092), (r, -.04), (r * .72, .012), (0, .032)], 8, ang=75, bake=False, b=k % 6 / 6)
            g.lathe(['trim:cloth', 'trim:navy', 'trim:gold', 'trim:verd'][k % 4], [(r * .86, -.094), (r * 1.01, -.062)], 8, ang=70, bake=False)
        with g.at(0, 0, -L - .12):
            g.sheet('print:tan%d' % (k % 6), .062, .21, True, .8, (1, 2))


def cable(g, a, b, sag=.4, r=.014, n=8, mat=IRON):
    t = np.linspace(0, 1, n)
    P = np.asarray(a, float) + (np.asarray(b, float) - np.asarray(a, float)) * t[:, None]
    P[:, 2] -= sag * 4 * t * (1 - t)
    g.tube(mat, P, r, 4, (False, False))


def pipe(g, pts, r=.035, mat=WHITE, n=7, clips=()):
    g.tube(mat, pts, r, n)
    for p, d in clips:
        g.box(IRON, p, (.1, .1, .03), bev=0)


def ac_box(g, x, y, z, rot=0):
    """壁挂架上的空调外机（自带，不占公共道具）。"""
    with g.at(x, y, z, rot):
        g.box(WHITE, (0, 0, .31), (.82, .32, .58), bev=.025)
        a = np.linspace(0, 2 * PI, 14, endpoint=False)
        g.poly('trim:iron', [(-.14 + .21 * math.cos(v), -.163, .32 + .21 * math.sin(v)) for v in a], ao=.75)
        for r in (.21, .13, .05):
            g.tube(WHITE, [(-.14 + r * math.cos(v), -.172, .32 + r * math.sin(v)) for v in np.linspace(0, 2 * PI, 13)], .008, 3, (False, False))
        for k in range(4):
            g.beam(WHITE, (-.14 + .21 * math.cos(k * PI / 4), -.175, .32 + .21 * math.sin(k * PI / 4)), (-.14 - .21 * math.cos(k * PI / 4), -.175, .32 - .21 * math.sin(k * PI / 4)), .01, .01, bev=0, ends=False)
        for k in range(5):
            g.box('trim:iron', (.25, -.163, .16 + k * .07), (.2, .006, .025), bev=0, skip='Y')
        for sx in (-.28, .28):
            g.beam(IRON, (sx, .16, -.02), (sx, -.17, -.02), .04, .04, bev=0)


def meter(g, x, y, z, rot=0):
    """电表箱和一段套管。"""
    with g.at(x, y, z, rot):
        g.box(CONC, (0, 0, 0), (.26, .12, .36), bev=.015)
        framed(g, IRON, 'window:glass', (-.085, -.064), (.085, -.064), -.02, .13, .02, -.004)
        g.cyl(WHITE, (0, 0, -.18), (0, 0, -1.0), .018, .018, 6)


def bench_red(g, x, y, z=0, rot=0, w=1.8, d=.9, h=.42):
    """茶屋缘台：竹面木架，铺红毡。"""
    with g.at(x, y, z, rot):
        for sx in (-1, 1):
            for sy in (-1, 1):
                g.box(DARK, (sx * (w / 2 - .1), sy * (d / 2 - .1), (h - .08) / 2), (.08, .08, h - .08), bev=.01, skip='z')
        g.box(WOOD, (0, 0, h - .05), (w, d, .07), bev=.012)
        g.box(CLOTH, (0, 0, h - .005), (w * .82, d + .02, .03), bev=.006, skip='z')
        for sy in (-1, 1):
            a, b = sy * (d / 2 + .012), h - .02
            q = [(-w * .41, a, b - .17), (w * .41, a, b - .17), (w * .41, a, b), (-w * .41, a, b)]
            g.quad(CLOTH, *(q if sy < 0 else [q[1], q[0], q[3], q[2]]))
        g.sbox(0, 0, w, d, -.2, h, tag='bench')


def parasol(g, x, y, z=0, r=1.25, h=2.5):
    """野点伞：朱红大纸伞，竹骨，微微斜着。"""
    with g.at(x, y, z):
        g.lathe(ST, [(.24, -.02), (.24, .12), (.18, .17), (.05, .17)], 10)
        with g.at(0, 0, .1, 20, tilt=6):
            g.cyl(DARK, (0, 0, 0), (0, 0, h), .03, .026, 7)
            n = 16
            a = 2 * PI * np.arange(n) / n
            ev = np.arange(n) % 2
            rows = []
            for k in (1., .7, .38, .06):
                rr = r * k * (1 - .025 * ev * k)
                rows.append(np.stack([rr * np.cos(a), rr * np.sin(a), h - .02 - .42 * k ** 1.35 + .012 * ev * k], 1))
            G = np.array(rows)
            g.grid(CLOTH, G, su=True, sv=False, cv=True, flip=True, sway=.08, along='v')
            g.grid(CLOTH, G - (0, 0, .012), su=True, sv=False, cv=True, flip=False, ao=.72, sway=.08, along='v')
            for i in range(0, n, 2):
                g.beam(BAMB, (.03 * math.cos(a[i]), .03 * math.sin(a[i]), h - .5), (r * .62 * math.cos(a[i]), r * .62 * math.sin(a[i]), h - .28), .012, .012, bev=0, ends=False)
            with g.at(0, 0, h):
                g.lathe(GOLD, [(.05, -.03), (.055, .02), (.02, .06), (0, .07)], 7)
        g.scyl(0, 0, .2, -.2, 2.4, 6, 'pole')


def stones_ring(g, x, y, z, r, n=12, seed=0, s=.2):
    rng = np.random.default_rng(seed)
    n = max(6, int(n * .75))
    s = s * 1.25
    for i in range(n):
        a = 2 * PI * (i + rng.uniform(-.2, .2)) / n
        k = s * rng.uniform(.8, 1.25)
        g.rock((x + r * math.cos(a), y + r * math.sin(a), z), (k, k * .8, k * .7), seed * 50 + i, 1, .4, rot=math.degrees(a) + 90)
    g.scyl(x, y, r + s, z - .2, z + .6, 8, 'ring')


def scope(seed=0):
    """投币望远镜。"""
    g = Geo(seed)
    g.lathe(CONC, [(.26, -.05), (.26, .06), (.2, .1), (.07, .12)], 10)
    g.cyl('trim:navy', (0, 0, .1), (0, 0, 1.12), .06, .052, 9)
    g.box('trim:navy', (0, .02, 1.02), (.2, .16, .26), bev=.02, faces={'Y': 'print:scope'})
    with g.at(0, 0, 1.3, tilt=-6):
        g.box('trim:navy', (0, 0, -.02), (.1, .1, .22), bev=.015)
        for sx in (-.075, .075):
            g.tube('trim:navy', [(sx, .24, .1), (sx, .16, .1), (sx, .12, .1), (sx, -.16, .1), (sx, -.18, .1), (sx, -.30, .1)], [.035, .035, .062, .066, .08, .084], 10)
            g.poly('window:glass', [(sx + .07 * math.cos(a), -.302, .1 + .07 * math.sin(a)) for a in np.linspace(0, 2 * PI, 10, endpoint=False)])
        g.box(GOLD, (0, -.02, .1), (.1, .2, .05), bev=.008)
    g.scyl(0, 0, .24, -.2, 1.5, 8, 'scope')
    return g


def whale_kite(h=5.6, seed=0):
    """鲸鱼旗：像鲤鱼旗那样的风筒，头圈张着嘴，越往尾越随风。"""
    g = Geo(seed)
    g.lathe(CONC, [(.3, -.05), (.3, .1), (.2, .16), (.08, .18)], 10)
    g.cyl(WHITE, (0, 0, .1), (0, 0, h), .055, .035, 8)
    with g.at(0, 0, h):
        g.lathe(GOLD, [(.06, -.02), (.1, .06), (.06, .16), (0, .19)], 8)
    L = 2.6
    n, m = 13, 12
    s = np.linspace(0, 1, n)
    R = np.interp(s, [0, .08, .3, .6, .85, 1], [.27, .33, .36, .25, .11, .07])
    a = 2 * PI * np.arange(m + 1) / m
    cx = .22 + s * L
    cz = h - .55 - .28 * s ** 1.6 + .10 * np.sin(s * 7)
    cy = .12 * np.sin(s * 5.5)
    G = np.stack([np.repeat(cx[:, None], m + 1, 1), cy[:, None] + np.cos(a)[None] * R[:, None] * .8, cz[:, None] + np.sin(a)[None] * R[:, None]], -1)
    k = m // 2
    sw = np.repeat((s ** 1.3 * .9)[:, None], m + 1, 1)
    for mat, sl in (('trim:navy', slice(0, k + 1)), (WHITE, slice(k, m + 1))):
        for fl in (False, True):
            g.grid(mat, G[:, sl], flip=fl, sway=sw[:, sl], ao=1. if not fl else .7)
    g.tube(GOLD, G[0], .018, 5, (False, False))
    for sy in (-1, 1):
        g.beam(ROPE, (0, 0, h - .12), (.22, sy * .2, h - .5), .01, .01, bev=0, ends=False)
        a0 = 1.02 if sy > 0 else PI - 1.02
        i = 3
        p = A3(cx[i], cy[i] + math.cos(a0) * R[i] * .82 * 1.0, cz[i] + math.sin(a0) * R[i] * .3)
        with g.at(*p):
            g.lathe(WHITE, [(0, -.06), (.045, -.04), (.06, 0), (.045, .04), (0, .06)], 8, ang=70)
            g.lathe('print:plain_dark', [(0, -.035), (.05, -.022), (.066, 0), (.05, .022), (0, .035)], 7, ang=70)
        q = A3(cx[5], cy[5] + sy * R[5] * .75, cz[5] - R[5] * .35)        # 胸鳍
        F = [q, q + (.32, sy * .16, -.06), q + (.62, sy * .3, -.22), q + (.36, sy * .1, -.16)]
        F = np.array(F)
        for v in (F, F[::-1]):
            g.add('trim:navy', v[None], sway=.5)
    e = A3(cx[-1], cy[-1], cz[-1])
    sx = A3(1, 0, 0)
    o = catmull(FLUKE_H, 4)
    for sy in (1, -1):                                                    # 尾鳍布片（水平）
        p = [e + (y_, sy * x_ * .5, .0) for x_, y_ in zip(o[:, 0], (1.0 - o[:, 1]) * .42 - .05)]
        for v in (p, p[::-1]):
            g.poly('trim:navy', v, sway=.95)
    g.scyl(0, 0, .2, -.2, h, 6, 'pole')
    return g
