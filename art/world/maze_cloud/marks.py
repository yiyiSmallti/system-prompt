"""地标和造景：巨钟、回复单瀑布、石膏手臂、石膏顾客、碑林、树篱、紫藤架、裂缝、云、总服务台。"""
import math
import random
import numpy as np
from geo import *
from parts import *

PL = 'M_Plaster'


def rot3(ax, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg)); return np.array(dict(x=[[1, 0, 0], [0, c, -s], [0, s, c]], y=[[c, 0, s], [0, 1, 0], [-s, 0, c]], z=[[c, -s, 0], [s, c, 0], [0, 0, 1]])[ax])


def lathe_y(g, prof, n=24, sts='white', mat='M_Arch', cx=0., cz=0., **k):
    """绕水平轴（朝前 -y）转一圈。prof = [(r, 朝前的距离)]。"""
    q = Geo(); lathe(q, prof, n, sts, mat, **k)
    for V, F, T, M, S, G, B in [q.arrays()]:
        W = np.stack([V[:, 0] + cx, -V[:, 2], V[:, 1] + cz], 1)
        for m in np.unique(M): i = M == m; g.V.append(W); g.F.append(F[i] + g.nv); g.T.append(T[i]); g.M.append(M[i]); g.S.append(S[i]); g.G.append(G); g.B.append(B[i]); g.nv += len(W); g.nf += int(i.sum()); g._d = None


def star_loop(cx, cz, r, k=.45, a=0.): return [(cx + (r if i % 2 == 0 else r * k) * math.sin(a + i * math.pi / 5), cz + (r if i % 2 == 0 else r * k) * math.cos(a + i * math.pi / 5)) for i in range(10)][::-1]


def star(g, cx, cz, r, y=0., d=.2, hollow=False, st='gold'):
    """立体五角星；hollow 是那颗空心的。"""
    l = star_loop(cx, cz, r)
    if not hollow:
        for s in (-1, 1):                                               # 两面起棱
            V = [(x, y + s * d * .35, z) for x, z in l] + [(cx, y + s * d, cz)]; F = [(i, (i + 1) % 10, 10) for i in range(10)]; F = F if s < 0 else [f[::-1] for f in F]; v0, v1 = TRIM[st]; g.add(V, F, [[(0, v0 + (v1 - v0) * (.25 + .5 * (i % 2)))] * 3 for i in range(10)], 'M_Arch')
        reveal(g, l[::-1], y - d * .35, y + d * .35, st, closed=True, inward=False)
    else:
        q = star_loop(cx, cz, r * .72)
        face(g, l, y - d * .5, uv_trim(st, cz - r, cz + r), holes=[q]); face(g, l, y + d * .5, uv_trim(st, cz - r, cz + r), holes=[q], back=True); reveal(g, l[::-1], y - d * .5, y + d * .5, st, closed=True, inward=False); reveal(g, q[::-1], y - d * .5, y + d * .5, st, closed=True, inward=True)


# ---------------------------------------------------------------- 巨钟
CLOCK_R = 4.45


@part
def clock():
    """戴着客服耳麦的巨钟。原点在钟心，正反两面都有钟面（背面的时间是倒着走的）。下挂「当前等待人数 ∞」。"""
    g = Geo(); R = CLOCK_R; r = R * .93
    pr = [(r, .52), (r + .10, .72), (R + .02, .72), (R + .16, .60), (R + .16, .40), (R + .02, .30), (R + .02, -.30), (R + .16, -.40), (R + .16, -.60), (R + .02, -.72), (r + .10, -.72), (r, -.52)][::-1]
    lathe_y(g, pr, 48, ['gold', 'white', 'gold', 'white', 'pearl', 'lilac', 'pearl', 'white', 'gold', 'white', 'gold'])
    c = circle(0, 0, r + .01, 48); u = lambda x, z: (x / 2 / r + .5, z / 2 / r + .5); face(g, c, -.52, u, 'M_Clock', b=1); face(g, c, .52, lambda x, z: u(-x, z), 'M_Clock', back=True, b=2)
    for i in range(12):
        a = i / 12 * math.tau; x, z = (R - .10) * math.sin(a), (R - .10) * math.cos(a)
        for y in (-.74, .74): ball(g, x, y, z, .13 if i % 3 else .19, 'gold', 8, 4)
    # 耳麦：头带、两只耳罩、话筒
    an = np.linspace(math.radians(188), math.radians(-8), 33); O = np.stack([np.cos(an) * (R + .42), an * 0, np.sin(an) * (R + .42)], 1); Z = np.stack([np.cos(an), an * 0, np.sin(an)], 1); Y = np.tile((0., 1., 0.), (33, 1))
    sweep(g, [(-.52, .0), (-.60, .10), (-.52, .30), (.52, .30), (.60, .10), (.52, .0), (-.52, .0)], O, Y, Z, ['silver', 'silver', 'white', 'silver', 'silver', 'lilac'], smooth=False)
    for s in (-1, 1):
        q = Geo(); lathe(q, [(.0, .0), (.95, .0), (1.12, .14), (1.12, .34), (.95, .44)], 24, ['pearl', 'lilac', 'lilac', 'lilac']); lathe(q, [(.95, .44), (1.02, .50), (1.02, .74), (.82, .92), (.0, .98)], 24, ['silver', 'white', 'white', 'white']); lathe(q, [(.52, .93), (.52, 1.02), (.40, 1.06), (0, 1.06)], 20, ['gold', 'gold', 'lilac'])
        V = q.arrays()[0]; W = np.stack([V[:, 2] + R + .20, V[:, 0], V[:, 1]], 1); d = q.arrays()
        if s > 0: g.V.append(W); F = d[1]; T = d[2]
        else: g.V.append(W * (-1, 1, 1)); F = d[1][:, ::-1]; T = d[2][:, ::-1]
        g.F.append(F + g.nv); g.T.append(T); g.M.append(d[3]); g.S.append(d[4]); g.G.append(d[5]); g.B.append(d[6]); g.nv += len(V); g.nf += len(F); g._d = None
    bz = [(-R - .75, 0, -.2), (-R - .95, -.5, -1.4), (-R - .3, -1.25, -2.9), (-R + 1.3, -1.45, -3.75), (-R + 2.5, -1.40, -3.85)]; k = np.linspace(0, 1, 17); b = np.array(bz); from_ = lambda t: sum(math.comb(4, i) * (1 - t) ** (4 - i) * t ** i * b[i] for i in range(5)); tube(g, [from_(t) for t in k], .10, 8, 'silver', caps=True); e = from_(1.); q = Geo(); lathe(q, [(0, -.42), (.20, -.36), (.27, -.18), (.27, .18), (.20, .36), (0, .42)], 12, ['ink', 'ink', 'lilac', 'ink', 'ink']); V, F, T, M, S, G, B = q.arrays(); g.add(np.stack([V[:, 2], V[:, 0], V[:, 1]], 1) + e, F, T, 'M_Arch', smooth=True)
    # 下挂的牌子
    w, h = 6.1, 1.21; zt = -R - .62; zb = zt - h; box(g, -w / 2 - .14, w / 2 + .14, -.26, .26, zb - .14, zt + .14, 'gold', bev=.08, skip='')
    for f in (0, 180): q = Geo(); rquad(q, (-w / 2, -.27, zb), (w / 2, -.27, zb), (w / 2, -.27, zt), (-w / 2, -.27, zt), 'signs', 'wait', 'M_Sign', b=3 + f / 180); g.put(q, rot=f)
    for s in (-1, 1): bar(g, s * 2.2 - .07, s * 2.2 + .07, -.07, .07, zt + .1, -math.sqrt((R + .1) ** 2 - 2.2 ** 2) + .1, 'silver', skip='bt'); ball(g, s * 2.2, 0, zt + .32, .15, 'gold', 8, 5)
    return g


@part
def clock_hand(L, w, sun=True):
    """钟针（A_ 对象）：原点在钟轴，指向 12 点；正反两面各一根，绕 y 轴转。"""
    g = Geo(); l = [(-w * .55, -L * .16), (w * .55, -L * .16), (w * .5, L * .50), (w * 1.15, L * .60), (0, L), (-w * 1.15, L * .60), (-w * .5, L * .50)]
    for s in (0, 180): q = Geo(); plate(q, l, -.66 if L < 3 else -.72, -.60 if L < 3 else -.67, uv_trim('ink' if L > 3 else 'lilac', -L * .2, L), side='gold', bev=.015); lathe_y(q, [(.34 if L < 3 else .24, .58), (.34 if L < 3 else .24, .74 if L < 3 else .78), (0, .84)], 16, ['gold', 'gold']) if sun else None; g.put(q, rot=s, mirror=bool(s))
    return g


@part
def clock_gantry(h=14.6, r=6.6):
    """挂钟的大拱：两根立在云里的白塔柱，拱顶垂下银链。原点在路面中心，z=0 是路面。"""
    g = Geo()
    for s in (-1, 1):
        x = s * r; a = .62; box(g, x - a - .16, x + a + .16, -a - .16, a + .16, -7, .0, 'white', bev=.06, skip='b'); box(g, x - a - .10, x + a + .10, -a - .10, a + .10, 0, .7, 'marble', bev=.05, skip='b'); box(g, x - a, x + a, -a, a, .7, h - .5, 'white', bev=.08, skip='bt')
        for z in (.7, 5.7, 10.3): box(g, x - a - .07, x + a + .07, -a - .07, a + .07, z, z + .22, 'gold', bev=.04, skip='')
        for f in (0, 90, 180, 270):
            q = Geo()
            for z0, z1 in ((1.3, 5.3), (6.3, 9.9), (10.9, h - .9)): face(q, rrect(-.20, .20, z0, z1, .19, 3), -a - .014, uv_trim('lilac' if z0 < 6 else 'mist', z0, z1))
            g.put(q, x=x, rot=f)
        box(g, x - a - .20, x + a + .20, -a - .20, a + .20, h - .5, h, 'white', bev=.07, skip='b')
    g.put(rib(2 * r, r, .95, 1.0, 28), z=h)
    lathe(g, [(.55, h + r + .92), (.55, h + r + 1.25), (.30, h + r + 1.45), (.14, h + r + 2.1)], 14, ['white', 'gold', 'gold']); star(g, 0, h + r + 3.0, 1.0, 0, .26)
    for i in range(1, 8):
        for s in (-1, 1): a = math.pi / 2 + s * i * .19; ball(g, (r + .95) * math.cos(a), 0, h + (r + .95) * math.sin(a) + .12, .17, 'gold', 8, 5)
    return g


@part
def chain(L):
    g = Geo(); n = int(L / .34)
    for i in range(n): z = -L * (i + .5) / n; r = .11; p = [(r * math.cos(t), 0, z + .21 * math.sin(t)) for t in np.linspace(0, math.tau, 9)[:-1]]; tube(g, p if i % 2 else [(0, x, zz) for x, _, zz in p], .032, 4, 'silver', closed=True)
    return g


# ---------------------------------------------------------------- 石膏手臂
def _hand(P_):
    """手（手腕在原点，掌心朝天）。五根指头张得很开，从托盘边沿外面弯上来扣住。"""
    c = np.array([.04, 0, .09]); d = sd_ell(P_, c, (.205, .215, .080)); d = smin(d, sd_cap(P_, (-.02, 0, -.10), (.0, 0, .05), .100, .118), .08)
    for deg, L, r in ((-47, .43, .060), (-15.5, .50, .064), (15.5, .49, .063), (46, .42, .055), (-113, .43, .068), ):
        a = math.radians(deg); u = np.array([math.cos(a), math.sin(a), 0.]); b0 = c + u * .15 + (0, 0, -.012); b1 = b0 + u * L * .48 + (0, 0, -.045); b2 = b1 + u * L * .33 + (0, 0, .045); b3 = b2 + u * L * .07 + (0, 0, .135)
        q = sd_cap(P_, b0, b1, r * 1.12, r); q = smin(q, sd_cap(P_, b1, b2, r * 1.02, r * .94), .02); q = smin(q, sd_cap(P_, b2, b3, r * .94, r * .80), .03); d = smin(d, q, .034)
    return d


def tray(g, x, y, z, r=.62, item='bell', n=20):
    """银托盘和上面的东西。"""
    lathe(g, [(r * .30, z - .02), (r * .94, z), (r, z + .055), (r * .96, z + .06), (r * .90, z + .022), (0, z + .02)], n, ['lilac', 'lilac', 'gold', 'silver', 'white'], x=x, y=y); q = z + .02; m = max(10, n * 2 // 3)
    if item == 'bell': lathe(g, [(r * .46, q), (r * .46, q + .05), (r * .40, q + .06)], m, 'lilac', x=x, y=y); ball(g, x, y, q + .06, r * .37, 'gold', m, 5, half=True); lathe(g, [(.035, q + .05 + r * .36), (.05, q + .10 + r * .36), (0, q + .13 + r * .36)], 8, 'gold', x=x, y=y)
    elif item == 'slips':
        rs = random.Random(4)
        for i in range(7): w = .13; h = w * 1.58; c, s = math.cos(a := rs.uniform(-.6, .6)), math.sin(a); o = (x + rs.uniform(-.05, .05), y + rs.uniform(-.04, .04)); p = [(o[0] + c * u - s * v, o[1] + s * u + c * v, q + .012 + i * .016) for u, v in ((-w, -h), (w, -h), (w, h), (-w, h))]; rquad(g, *p, 'slips', 'slip%d' % (i % 12), 'M_Paper')
    elif item == 'star': k = Geo(); star(k, 0, .30, .30, 0, .10); g.put(k, x, y, q, rot=90); lathe(g, [(.16, q), (.16, q + .04), (.06, q + .07)], 10, 'white', x=x, y=y)
    elif item == 'cup':
        lathe(g, [(.26, q), (.30, q + .03), (.10, q + .035)], m, ['white', 'gold'], x=x, y=y); lathe(g, [(.11, q + .035), (.20, q + .14), (.235, q + .30), (.215, q + .30), (.0, q + .26)], m, ['white', 'white', 'gold', 'lilac'], x=x, y=y); tube(g, [(x + .21, y, q + .25), (x + .32, y, q + .24), (x + .32, y, q + .14), (x + .19, y, q + .12)], .022, 5, 'white')
    elif item == 'none_star': k = Geo(); star(k, 0, .31, .31, 0, .10, hollow=True); g.put(k, x, y, q, rot=90)


def cuff(g, p, d, r, n=14):
    """袖口：白衬衫折边、金袖扣、淡紫袖筒。p 位置，d 朝手肘方向。"""
    d = np.asarray(d, float); d /= np.linalg.norm(d); q = Geo(); lathe(q, [(r * 1.02, 0), (r * 1.30, .02), (r * 1.34, .20), (r * 1.42, .20), (r * 1.46, .62), (r * 1.40, .66), (0, .66)], n, ['white', 'white', 'gold', 'lilac', 'gold', 'lilac']); V, F, T, M, S, G, B = q.arrays()
    a = np.cross((0, 1., 0), d); a /= np.linalg.norm(a); b = np.cross(d, a); g.add(V[:, :1] * a + V[:, 1:2] * b + V[:, 2:] * d + np.asarray(p, float), F, T, 'M_Arch', smooth=True)


@part
def arm(pose='waiter', item='bell', n=500):
    """石膏手臂。waiter：小臂竖直，手掌向后折平托盘；offer：斜着递出来。约等于真人两倍，摆放时再放大。"""
    g = Geo(); k = 12 if n < 900 else 20
    if pose == 'waiter':
        f = lambda P_: smin(_hand(P_ - np.array([0, 0, 1.52])), sd_cap(P_, (-.01, 0, 1.46), (-.04, 0, .30), .098, .165), .07)
        sculpt(g, f, (-.72, -.72, .24), (.86, .72, 1.96), .026, n, PL); cuff(g, (-.045, 0, .42), (-.05, 0, -1), .165, k - 2)
        if item: tray(g, .04, 0, 1.705, .47, item, k)
    else:
        w = np.array([0, 0, 1.0]); e = np.array([-1.05, 0, .10]); f = lambda P_: smin(_hand(P_ - w), sd_cap(P_, w + (-.05, 0, -.06), e, .10, .165), .08)
        sculpt(g, f, (-1.35, -.72, -.10), (.86, .72, 1.44), .026, n, PL); cuff(g, e + (w - e) * .16, e - w, .165, k - 2)
        if item: tray(g, .04, 0, 1.185, .47, item, k)
    return g


def _cloth(g, fn, lo, hi, h, n, st):
    """一块素色的雕塑（衣服、头发），贴饰条里的一条。"""
    V, F = decimate(*surface(fn, lo, hi, h), n); v0, v1 = TRIM[st]; k = (V[:, 2] - V[:, 2].min()) / max(1e-6, np.ptp(V[:, 2])); g.add(V, F, np.stack([V[:, 0] / U, v0 + (v1 - v0) * (.12 + .76 * k)], 1)[F], 'M_Arch', smooth=True)


@part
def client(kind='a'):
    """石膏顾客，闭着眼微笑，手里攥着号票。1.66 米，正面 -y。a 裙装短发，b 西装，s 坐着、盘发。"""
    g = Geo(); sit = kind == 's'; o = np.array([0, 0, -.42 if sit else 0.]); lo = np.array([-.36, -.70 if sit else -.36, -.03]); hi = np.array([.36, .28, 1.80]) + o
    def body(P_):
        Q = P_ - o; d = sd_ell(Q, (0, -.012, 1.535), (.103, .112, .130)); d = smin(d, sd_ell(Q, (0, -.045, 1.455), (.062, .062, .050)), .04); d = smin(d, sd_cap(Q, (0, 0, 1.28), (0, -.005, 1.44), .046, .042), .02)
        for s in (-1, 1): d = np.minimum(d, sd_cap(Q, (s * .150, -.105, 1.055), (s * .032, -.225, 1.115), .034, .030)); d = smin(d, sd_ell(Q, (s * .022, -.240, 1.130), (.034, .036, .046)), .02)
        if sit:
            for s in (-1, 1): d = np.minimum(d, sd_cap(Q, (s * .10, -.45, .86), (s * .10, -.455, .50), .058, .040)); d = smin(d, sd_ell(Q, (s * .10, -.51, .457), (.047, .112, .040)), .03)
        elif kind == 'a':
            for s in (-1, 1): d = np.minimum(d, sd_cap(Q, (s * .078, 0, .10), (s * .082, 0, .62), .042, .066)); d = smin(d, sd_ell(Q, (s * .08, -.045, .038), (.045, .110, .040)), .03)
        return d
    def wear(P_):
        Q = P_ - o; d = sd_cap(Q, (0, 0, 1.00), (0, 0, 1.20), .112, .128); d = smin(d, sd_cap(Q, (-.135, .0, 1.275), (.135, .0, 1.275), .054, .054), .06)
        for s in (-1, 1): d = smin(d, sd_cap(Q, (s * .178, .005, 1.265), (s * .212, .02, 1.05), .050, .046), .02); d = smin(d, sd_cap(Q, (s * .212, .02, 1.05), (s * .128, -.13, 1.062), .046, .048), .015)
        if sit:
            for s in (-1, 1): d = smin(d, sd_cap(Q, (s * .085, .01, .925), (s * .10, -.43, .905), .108, .088), .06)
        elif kind == 'a':
            z = Q[..., 2]; ph = np.arctan2(Q[..., 1], Q[..., 0]); k = np.clip((1.02 - z) / .48, 0, 1); r = .108 + .175 * k ** .9 + .014 * k * np.cos(9 * ph); sk = (np.hypot(Q[..., 0], Q[..., 1] * 1.12) - r) * .92; sk = np.maximum(np.maximum(sk, .54 - z), z - 1.05); d = smin(d, sk, .03)
        else:
            z = Q[..., 2]; k = np.clip((1.06 - z) / .38, 0, 1); co = (np.hypot(Q[..., 0], Q[..., 1] * 1.15) - .120 - .058 * k) * .95; co = np.maximum(np.maximum(co, .68 - z), z - 1.10); d = smin(d, co, .03)      # 长外套，下摆是平的
        return d
    def legs(P_):
        d = None
        for s in (-1, 1): q = smin(sd_cap(P_, (s * .078, 0, .10), (s * .085, 0, .84), .056, .088), sd_ell(P_, (s * .08, -.045, .038), (.050, .118, .042)), .03); d = q if d is None else np.minimum(d, q)
        return d
    def hair(P_):
        Q = P_ - o; d = sd_ell(Q, (0, .018, 1.572), (.130, .132, .132)); face_ = sd_ell(Q, (0, -.150, 1.488), (.088 if kind != 'b' else .100, .112, .098))
        if kind == 'a': d = smin(d, sd_ell(Q, (0, .045, 1.455), (.140, .100, .125)), .05); d = np.maximum(d, 1.385 - Q[..., 2]); return np.maximum(d, -face_)
        d = np.maximum(d, -face_); d = np.maximum(d, (1.500 if kind == 's' else 1.485) - Q[..., 2] - np.clip(Q[..., 1], -.1, .1) * .55)
        return smin(d, sd_ell(Q, (0, .085, 1.715), (.066, .066, .058)), .02) if kind == 's' else d
    sculpt(g, body, lo, hi, .021, 204, PL); _cloth(g, wear, lo, hi, .022, 160, 'pearl' if kind == 'a' else 'mist'); _cloth(g, hair, np.array([-.2, -.2, 1.3]) + o, np.array([.2, .2, 1.82]) + o, .018, 112, 'lilac')
    if kind == 'b': _cloth(g, legs, (-.24, -.24, -.03), (.24, .16, .96), .022, 96, 'silver')
    for s in (-1, 1): tube(g, [(s * .043 + x, -.1235 + (s * .043 + x) ** 2 * 4.6, 1.532 + o[2] + .013 * (1 - (x / .023) ** 2)) for x in np.linspace(-.023, .023, 4)], .0055, 3, 'ink')
    tube(g, [(x, -.1200 + x * x * 5, 1.468 + o[2] - .015 * (1 - (x / .030) ** 2)) for x in np.linspace(-.030, .030, 5)], .0052, 3, 'ink')
    r = RECT['props']['forms']; e = (r[2] - r[0]) / 3; i = dict(a=0, b=1, s=2)[kind]; z = 1.13 + o[2]; uv = [(r[0] + e * i, r[1]), (r[0] + e * (i + 1), r[1]), (r[0] + e * (i + 1), r[3]), (r[0] + e * i, r[3])]
    for y, back in ((-.284, False), (-.280, True)): p = [(-.060, y, z), (.060, y, z), (.060, y + .02, z + .165), (-.060, y + .02, z + .165)]; quad(g, *([p[1], p[0], p[3], p[2]] if back else p), mat='M_Prop', uv=uv)
    return g


# ---------------------------------------------------------------- 云
@part
def cloud(v=0, n=12, m=8, whole=False):
    """一团云，约 8×5×3.4 米，底平顶鼓，原点在底面中心。圆球拼成，埋在里面的面都删掉。"""
    rs = np.random.RandomState(100 + v); sp = [(0, 0, 1.0, 1.75)]; q = 5 + v % 2
    for i in range(q): a = i / q * math.tau + rs.uniform(-.2, .2); sp.append((math.cos(a) * rs.uniform(2.0, 2.7) * 1.15, math.sin(a) * rs.uniform(1.0, 1.5), rs.uniform(.35, .80), rs.uniform(.95, 1.35)))
    for i in range(2): sp.append(((i * 2 - 1) * rs.uniform(.6, 1.6), rs.uniform(-.6, .6), rs.uniform(1.7, 2.3), rs.uniform(.85, 1.10)))
    g = Geo()
    for i, (x, y, z, r) in enumerate(sp):
        k = Geo(); ball(k, 0, 0, 0, r, 'white', n, m, 'M_Cloud'); V, F = k.arrays()[:2]; a = rs.uniform(0, 1); c, d = math.cos(a), math.sin(a); V = V @ np.array([[c, d, 0], [-d, c, 0], [0, 0, 1]]) + (x, y, z); hid = V[:, 2] < (-9 if whole else .02)
        for j, (X, Y, Z, R) in enumerate(sp):
            if j != i: hid |= ((V - (X, Y, Z)) ** 2).sum(1) < (R * .97) ** 2
        F = F[~hid[F].all(1)]; V[:, 2] = np.maximum(V[:, 2], -.6 if whole else 0); T = np.stack([.52 + V[:, 0] * .003, .47 + V[:, 2] * .003], 1); g.add(V, F, T[F], 'M_Cloud', smooth=True)
    return g


# ---------------------------------------------------------------- 三区：树篱、花、碑、紫藤
def _wave(x, z, s): return .5 * math.sin(x * 1.7 + s) * math.cos(z * 1.3 + s * 2.1) + .35 * math.sin(x * 3.1 + z * 2.3 + s * 1.7) + .25 * math.cos(x * 4.7 - z * 3.4 + s)


@part
def hedge_wall(v=0, dead=False, h=4.55, t=.46, flowers=True, L=P):
    """修剪过的树篱：石座、起伏的叶面、顶上探出来的枝叶。dead 是三区东边枯掉的样子。"""
    g = Geo(); rs = random.Random(v * 13 + 7 + dead * 500); a = L / 2; nm = 'hedge_x' if dead else 'hedge'; r = RECT['leaf'][nm]; e = lambda x: min(1, (a - abs(x)) / .7); extrude(g, [(-t - .14, 0), (-t - .14, .30), (-t - .08, .37), (-t + .10, .37)], -a, a, ['marble', 'white', 'white'])
    def f(x, z): k = max(0, (z - h * .80) / (h * .20)); return (x, -t - .11 * _wave(x, z, v + 1) * e(x) - .03 + .20 * k * k, z + (.10 * _wave(x, 9, v) * e(x) if z > h * .9 else 0))
    nx, nz = max(1, round(L / 3.3)), 1; q = 2; zs = [.37, 1.15, 2.0, 2.85, 3.67, h]          # 3.3 米一幅，竖向正好接着重复
    for i in range(nx):
        X_ = lambda c: -a + L * (i + c / q) / nx
        for lo_, hi_ in ((0, 4), (4, 5)): V = [[f(X_(c), z) for c in range(q + 1)] for z in zs[lo_:hi_ + 1]]; uv = [[(r[0] + (r[2] - r[0]) * c / q, r[1] + (r[3] - r[1]) * ((z - zs[lo_]) / 3.3)) for c in range(q + 1)] for z in zs[lo_:hi_ + 1]]; sheet(g, V, uv, 'M_Leaf')
        V = [[f(X_(c), h) for c in range(q + 1)], [(lambda p: (p[0], 0, p[2] + .06))(f(X_(c), h)) for c in range(q + 1)]]; sheet(g, V, [[(r[0] + (r[2] - r[0]) * c / q, r[1] + (r[3] - r[1]) * (.27 + b * .15)) for c in range(q + 1)] for b in (0, 1)], 'M_Leaf')
    nt = max(3, round(7 * L / P))
    for i in range(nt): x = -a + .3 + (L - .6) * (i + rs.uniform(.25, .75)) / nt; w = rs.uniform(1.15, 1.55); card(g, (x, -t + .26, h - w * .52), w, w * .86, rs.uniform(-20, 20), 'leaf', 'tuft_x' if dead else 'tuft2' if i % 3 else 'tuft', sway=(0, .35), two=i % 2 == 0)
    for i in range(max(1, round(4 * L / P))): x = rs.uniform(-a + .7, a - .7); z = rs.uniform(.6, h - 1.9); w = rs.uniform(.8, 1.1); p = f(x, z); card(g, (x, p[1] - .02, z), w, w, rs.uniform(-20, 20), 'leaf', 'tuft_x' if dead else 'tuft2', tilt=-14, sway=(0, .3), two=False)
    if flowers and not dead:
        for k in range(max(1, round(3 * L / P))):
            X, Z = rs.uniform(-a + .8, a - .8), rs.uniform(1.0, h - .9)
            for i in range(4): x = X + rs.uniform(-.55, .55); z = Z + rs.uniform(-.5, .5); p = f(x, z); w = rs.uniform(.34, .56); ro = RECT['leaf']['rose']; y = p[1] - .06 - .012 * i; quad(g, (x - w / 2, y - .05, z - w / 2), (x + w / 2, y, z - w / 2), (x + w / 2, y - .02, z + w / 2), (x - w / 2, y - .07, z + w / 2), mat='M_Leaf', uv=[(ro[0], ro[1]), (ro[2], ro[1]), (ro[2], ro[3]), (ro[0], ro[3])], sway=.12)
    return g


@part
def stone_pier(h=5.0, top='ball', w=1.12):
    """花园的石墩：白石、嵌一颗星，顶上石球或瓮里一丛花。"""
    g = Geo(); a = w / 2; collar(g, a, a, [(.09, 0), (.09, .37), (0, .45)], ['marble', 'pearl']); column(g, a, a, .44, h - .40, ch=.06)
    for f in (0, 90, 180, 270): q = Geo(); face(q, rrect(-.24, .24, 1.0, h - 1.0, .22, 1), -a - .012, uv_trim('pearl', .5, h)); face(q, star_loop(0, h * .56, .20), -a - .03, uv_trim('gold', h * .56 - .25, h * .56 + .25)); g.put(q, rot=f)
    collar(g, a, a, [(0, h - .48), (.05, h - .44), (.05, h - .36), (.14, h - .29), (.14, h - .02), (None, 0)], ['pearl', 'gold', 'pearl', 'white', 'white'])
    if top == 'ball': lathe(g, [(.26, h), (.12, h + .14)], 7, 'white'); ball(g, 0, 0, h + .46, .34, 'white', 8, 5)
    elif top: urn(g, 0, 0, h, .8, top)
    return g


def urn(g, x, y, z, s=1., plant='rose', st='white'):
    """石瓮和里面的花。"""
    lathe(g, [(.26 * s, z), (.26 * s, z + .06 * s), (.11 * s, z + .14 * s), (.13 * s, z + .24 * s), (.36 * s, z + .46 * s), (.42 * s, z + .66 * s), (.46 * s, z + .70 * s), (.40 * s, z + .70 * s), (0, z + .62 * s)], 12, [st, st, 'gold', st, st, 'gold', st, 'pearl'], x=x, y=y)
    if plant: 
        for i in range(3): card(g, (x, y, z + .55 * s), 1.15 * s, 1.05 * s, i * 60 + 10, 'leaf', 'tuft' if plant == 'rose' else 'tuft_x', sway=(0, .4))


@part
def stele_wall(v=0, broken=False, t=.52):
    """五星评价碑林：五块竖碑，背后是一层矮树篱。"""
    g = Geo(); rs = random.Random(v * 3 + 1 + 40 * broken); extrude(g, [(-t - .20, 0), (-t - .20, .26), (-t - .14, .32), (0, .32)], -A, A, ['marble', 'white', 'white'])
    r = RECT['leaf']['hedge_x' if broken else 'hedge']
    for i in range(3): x0 = -A + 2.2 * i; V = [[(x0 + 1.1 * c, -.10 - .05 * _wave(x0 + 1.1 * c, z, v), z) for c in range(3)] for z in (.32, 2.5, 4.55)]; sheet(g, V, [[(r[0] + (r[2] - r[0]) * c / 2, r[1] + (r[3] - r[1]) * b / 2) for c in range(3)] for b in range(3)], 'M_Leaf'); quad(g, (x0, -.10, 4.55), (x0 + 2.2, -.10, 4.55), (x0 + 2.2, 0, 4.6), (x0, 0, 4.6), mat='M_Leaf', uv=[(r[0], r[1]), (r[2], r[1]), (r[2], r[1] + .02), (r[0], r[1] + .02)])
    for i in range(5):
        x = (i - 2) * 1.27; h = 3.98 + (.28 if i % 2 == 0 else 0); w = 1.02; k = Geo(); nm = 'st%d' % ((v * 3 + i) % 8)
        collar(k, w / 2, .20, [(.07, 0), (.07, .18), (.03, .22), (-.05, .23)], ['marble', 'pearl', 'pearl']); column(k, w / 2, .17, .22, .22 + h, 'pearl', ch=.035); rquad(k, (-w / 2 + .05, -.174, .27), (w / 2 - .05, -.174, .27), (w / 2 - .05, -.174, .22 + h - .05), (-w / 2 + .05, -.174, .22 + h - .05), 'stele', nm, 'M_Stele')
        extrude(k, [(-.24, .22 + h), (-.24, .30 + h), (0, .50 + h), (.24, .30 + h), (.24, .22 + h)], -w / 2 - .09, w / 2 + .09, ['gold', 'white', 'white', 'gold'], caps=True); ro = 0
        g.put(k, x=x, y=-t + .13, z=.32)
        if broken and i in (1, 3): crack_decal(g, x, 2.6, .55, 2.6, -t - .055, v * 7 + i, .20, 2, 6)
    return g


@part
def pergola(v=0, L=P, dead=False, base=(5.0, 6.95)):
    """紫藤花架，跨在路上，两根短柱立在两边石墩顶上（base 是墩顶高度）。净高 7 米以上，路上没有柱子。"""
    g = Geo(); rs = random.Random(v + 3); z = 8.05
    for s, b in zip((-1, 1), base): x = s * A; box(g, x - .30, x + .30, -.30, .30, b - .02, b + .16, 'marble', bev=.04, skip='b'); lathe(g, [(.20, b + .16), (.165, z - .42)], 10, 'white', x=x); lathe(g, [(.165, z - .42), (.27, z - .32), (.27, z - .18), (.32, z - .14), (.32, z)], 10, ['gold', 'white', 'white', 'white'], x=x)
    for y in (-.20, .20): box(g, -A - .42, A + .42, y - .09, y + .09, z, z + .34, 'white', bev=.03, skip='')
    for i in range(6): x = -A + .55 + i * 1.1; box(g, x - .07, x + .07, -L / 2, L / 2, z + .34, z + .56, 'white' if i % 2 else 'mist', bev=0, skip='')
    nm = 'wisteria_x' if dead else 'wisteria'
    for i in range(15): x = rs.uniform(-A + .3, A - .3); y = rs.uniform(-L / 2 + .3, L / 2 - .3); w = rs.uniform(.95, 1.35); card(g, (x, y, z + .42 - w * 1.02), w, w * 1.02, rs.uniform(0, 180), 'leaf', nm, sway=(.6, 0))
    for i in range(9): x = -A + .7 + (i % 3) * 2.6 + rs.uniform(-.4, .4); y = -L / 2 + 1.0 + (i // 3) * L * .33 + rs.uniform(-.4, .4); w = rs.uniform(1.9, 2.5); q = Geo(); card(q, (0, 0, -w / 2), w, w, 0, 'leaf', 'tuft_x' if dead else 'tuft2', two=True, sway=(.2, .2)); g.put(q, x, y, z + .62 + i * .02, tilt=-90 + rs.uniform(-24, 24), rot=rs.uniform(0, 360))
    return g


@part
def topiary(kind='ball'):
    """瓮里修成球、或三层球塔的树。叶面和树篱同一个比例，轮廓上再贴一圈叶丛。"""
    g = Geo(); urn(g, 0, 0, 0, 1.15, None); r = RECT['leaf']['hedge']; z0 = .80
    B_ = [(.80, z0 + .92, 2, 1., 12, 7, 11)] if kind == 'ball' else [(.68, z0 + .76, 2, 1., 12, 6, 9), (.50, z0 + 1.70, 2, 1., 10, 5, 7), (.33, z0 + 2.37, 1, .5, 8, 5, 4)]
    tube(g, [(0, 0, .7), (0, 0, B_[-1][1])], .05, 6, 'pearl')
    for k, (R, zc, wrap, vf, n, m, leaves) in enumerate(B_):
        V = [(R * math.sin(math.pi * j / m) * math.cos(i * math.tau / n) * (1 + .035 * math.sin(3 * i + 2 * j)), R * math.sin(math.pi * j / m) * math.sin(i * math.tau / n) * (1 + .035 * math.sin(3 * i + 2 * j)), zc - R * .94 * math.cos(math.pi * j / m)) for j in range(m + 1) for i in range(n)]; F = []; T = []; q = n // wrap
        for j in range(m):
            for i in range(n):
                a, b, c, d = j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i; u0, u1 = [r[0] + (r[2] - r[0]) * t / q for t in (i % q, i % q + 1)]; v0, v1 = [r[1] + (r[3] - r[1]) * vf * t / m for t in (j, j + 1)]
                if j: F.append((a, b, c)); T.append([(u0, v0), (u1, v0), (u1, v1)])
                if j < m - 1: F.append((a, c, d)); T.append([(u0, v0), (u1, v1), (u0, v1)])
        g.add(V, F, T, 'M_Leaf', smooth=True)
        for i in range(leaves): a = i * 2.39996 + k; e = math.radians(-18 + 74 * i / leaves); w = R * .92; h = Geo(); card(h, (0, -.03, -w * .46), w, w * .92, 0, 'leaf', 'tuft2', two=False, sway=(0, .2)); g.put(h, R * .97 * math.cos(e) * math.cos(a), R * .97 * math.cos(e) * math.sin(a), zc + R * .91 * math.sin(e), rot=math.degrees(a) + 90, tilt=-math.degrees(e) - 8)
    return g


@part
def flower_bed(w, d, v=0, dead=False):
    """矮绿篱围着的花床。原点在中心。"""
    g = Geo(); rs = random.Random(v); r = RECT['leaf']['hedge_x' if dead else 'hedge']; b = .34; h = .52
    for x0, x1, y0, y1 in ((-w / 2, w / 2, -d / 2, -d / 2 + b), (-w / 2, w / 2, d / 2 - b, d / 2), (-w / 2, -w / 2 + b, -d / 2 + b, d / 2 - b), (w / 2 - b, w / 2, -d / 2 + b, d / 2 - b)):
        L = max(x1 - x0, y1 - y0); k = min(1, L / 3.3); u = lambda a, c: (r[0] + (r[2] - r[0]) * a * k, r[1] + (r[3] - r[1]) * c); e = .06
        P0 = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; P1 = [(x0 + e, y0 + e), (x1 - e, y0 + e), (x1 - e, y1 - e), (x0 + e, y1 - e)]
        for i in range(4): a, c = P0[i], P0[(i + 1) % 4]; e0, e1 = P1[i], P1[(i + 1) % 4]; quad(g, (*a, 0), (*c, 0), (*e1, h), (*e0, h), mat='M_Leaf', uv=[u(0, 0), u(1 if math.dist(a, c) > 1 else .1, 0), u(1 if math.dist(a, c) > 1 else .1, .16), u(0, .16)])
        quad(g, *[(*p, h) for p in P1], mat='M_Leaf', uv=[u(0, .2), u(1, .2), u(1, .3), u(0, .3)] if x1 - x0 > y1 - y0 else [u(0, .2), u(0, .3), u(1, .3), u(1, .2)])
    q = RECT['props']['gravel']; quad(g, (-w / 2 + b, -d / 2 + b, .16), (w / 2 - b, -d / 2 + b, .16), (w / 2 - b, d / 2 - b, .16), (-w / 2 + b, d / 2 - b, .16), mat='M_Prop', uv=[(q[0], q[1]), (q[2], q[1]), (q[2], q[3]), (q[0], q[3])])
    for i in range(int(w * d * .9)): card(g, (rs.uniform(-w / 2 + .6, w / 2 - .6), rs.uniform(-d / 2 + .6, d / 2 - .6), .14), .85, .85, rs.uniform(0, 180), 'leaf', 'tuft_x' if dead else 'flowers', sway=(0, .7))
    return g


# ---------------------------------------------------------------- 裂缝
def _jag(p0, p1, n, amp, rs):
    p0, p1 = np.array(p0, float), np.array(p1, float); d = p1 - p0; m = np.array([-d[1], d[0]]) / (np.linalg.norm(d) + 1e-9); return [p0 + d * t + m * (rs.uniform(-amp, amp) if 0 < i < n else 0) for i, t in enumerate(np.linspace(0, 1, n + 1))]


def crack_decal(g, cx, cz, w, h, y, seed=0, wide=.42, branches=6, n=11):
    """墙上的裂缝：黑底白字，外面一圈翘起来的白边。墙面在 y，贴在它前面几毫米到两厘米。"""
    rs = random.Random(seed); uv = lambda x, z: (x / 3.0 + seed * .37, z / 3.0 + seed * .21); z_ = [0]
    def strip_(pts, ww, tail=False):
        n = len(pts) - 1; L, R_, Lo, Ro = [], [], [], []
        for i, p in enumerate(pts):
            d = pts[min(n, i + 1)] - pts[max(0, i - 1)]; m = np.array([-d[1], d[0]]) / (np.linalg.norm(d) + 1e-9); t = i / n; k = (1 - t) ** .8 + .02 if tail else math.sin(math.pi * (i + .06) / (n + .12)) ** .65; a, b = (ww * k * rs.uniform(.30, .72) for _ in (0, 1)); e = .035 + .02 * k; L.append(tuple(p + m * a)); R_.append(tuple(p - m * b)); Lo.append(tuple(p + m * (a + e))); Ro.append(tuple(p - m * (b + e)))
        o = z_[0] * .0022; z_[0] += 1; top = TRIM['white'][1] - .012
        for i in range(n):
            for lo_, hi_, mat, k in ((Ro, Lo, 'M_Arch', .004), (R_, L, 'M_Crack', .012)):
                q = [lo_[i], lo_[i + 1], hi_[i + 1], hi_[i]]; q = q if area2(q) > 0 else q[::-1]; quad(g, *[(p[0], y - k - o * (mat == 'M_Crack'), p[1]) for p in q], mat=mat, uv=[uv(*p) for p in q] if mat == 'M_Crack' else [(p[0] / U, top) for p in q])
    main = _jag((cx + rs.uniform(-.15, .15) * w, cz - h / 2), (cx + rs.uniform(-.15, .15) * w, cz + h / 2), n, w * .13, rs); strip_(main, wide)
    for i in range(branches):
        p = main[1 + (i * 2) % (n - 2)]; s = 1 if i % 2 else -1; e = p + (s * rs.uniform(.30, .62) * w, rs.uniform(-.06, .20) * h); b = _jag(p, e, 6, .055 * w, rs); strip_(b, wide * .42, True)
        if i % 2 == 0: q = b[3]; strip_(_jag(q, q + (s * rs.uniform(.12, .3) * w, -rs.uniform(.05, .15) * h), 4, .03 * w, rs), wide * .2, True)


@part
def void_wall(v=0, h=5.4, t=.24):
    """白墙整块剥落后露出来的黑：全是没说出口的话。"""
    g = Geo(); rs = random.Random(v * 17 + 3); n = 9; top = [(-A + P * i / n, h + rs.uniform(-.75, .55) * (0 < i < n)) for i in range(n + 1)]; uv = lambda x, z: (x / 5.2 + v * .31, z / 5.2 + v * .13); lp = [(-A, 0), (A, 0)] + top[::-1]; face(g, lp, -t, uv, 'M_Crack', b=1)
    for i in range(n): a, b = top[i], top[i + 1]; quad(g, (a[0], -t, a[1]), (b[0], -t, b[1]), (b[0], 0, b[1]), (a[0], 0, a[1]), 'pearl')
    for i in range(6):                                                  # 还挂在上面的碎墙皮
        x = rs.uniform(-A + .7, A - .7); z = rs.choice((rs.uniform(.3, 1.0), rs.uniform(3.6, 4.8))); r = rs.uniform(.35, .8); l = [(x + r * rs.uniform(.6, 1.1) * math.cos(a), z + r * rs.uniform(.6, 1.1) * math.sin(a)) for a in np.linspace(0, math.tau, 7)[:-1]]; plate(g, l, -t - .10, -t, uv_trim('white', z - 1, z + 1), side='pearl', bev=.025)
    return g


def shard(g, x, y, z, r, rs, th=.10, rot=None):
    """一块碎石板。"""
    l = [(r * rs.uniform(.6, 1.1) * math.cos(a), r * rs.uniform(.6, 1.1) * math.sin(a)) for a in np.linspace(0, math.tau, 6)[:-1]]; k = Geo(); plate(k, l, -th / 2, th / 2, uv_trim('white', -r, r), side='pearl', bev=.02, back=(uv_trim('pearl', -r, r), 'M_Arch')); g.put(k, x, y, z, rot=rs.uniform(0, 360), tilt=rs.uniform(0, 360) if rot is None else rot)


# ---------------------------------------------------------------- 回复单瀑布
@part
def slip_fall(w=5.4, h=26., v=0, out=2.6, rows=14):
    """瀑布的一股：从高处的投递口涌出来，往前拱一下，再直落进云里。原点在顶端中心，向 -y 涌出、向 -z 落下。"""
    g = Geo(); r = RECT['slips']['fall']; rs = random.Random(v); cols = 8; ph = rs.uniform(0, 6)
    s = np.linspace(0, 1, rows + 1); V = []; uv = []; tile = w * 2; L = 0; prev = None
    pts = [(-out * (1 - math.exp(-4.2 * k)) - .25 * k, -h * (k ** 1.35)) for k in s]; segs = [0] + [math.dist(a, b) for a, b in zip(pts, pts[1:])]; cum = np.cumsum(segs); cum = cum / tile; tot = max(1, round(cum[-1])); cum = cum / cum[-1] * tot
    # 贴图竖向循环，但只占图集左半列；竖向可以直接重复
    for i, (y, z) in enumerate(pts):
        q = i / rows; ww = w * (.86 + .22 * q); row = []; ru = []
        for c in range(cols + 1): k = c / cols; x = (k - .5) * ww + .20 * math.sin(q * 9 + ph + k * 2) * q; row.append((x, y - .45 * math.sin(k * math.pi) - (.30 + .42 * q) * math.sin(k * 12.5 + 1.8 * math.sin(q * 5 + ph)), z)); ru.append((r[0] + (r[2] - r[0]) * k, -cum[i] + v * .23))
        V.append(row); uv.append(ru)
    V = np.array(V)[::-1]; uv = np.array(uv)[::-1]; sw = np.tile(np.linspace(.9, 0, rows + 1)[:, None], (1, cols + 1)); sheet(g, V, uv, 'M_Paper', two=True, sway=sw); return g


@part
def slip_cloud(n=60, sx=3., sy=3., sz=3., v=0, size=.42):
    """飘着的零散回复单。"""
    g = Geo(); rs = random.Random(v + 11)
    for i in range(n):
        w = size * rs.uniform(.7, 1.25); h = w * 1.58; a = rot3('z', rs.uniform(0, 360)) @ rot3('x', rs.uniform(0, 360)) @ rot3('y', rs.uniform(-40, 40)); c = np.array([rs.gauss(0, .45) * sx, rs.gauss(0, .45) * sy, rs.uniform(0, 1) * sz]); r = RECT['slips']['slip%d' % rs.randrange(12)]; p = [c + a @ np.array(q) for q in ((-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2))]; uv = [(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])]; quad(g, *p, mat='M_Paper', uv=uv, sway=.5); quad(g, p[1], p[0], p[3], p[2], mat='M_Paper', uv=uv, sway=.5)
    return g


@part
def letter_slot(w=6.0, h=1.5):
    """高墙上的巨大投递口：金框、淡紫唇板。"""
    g = Geo(); p = rrect(-w / 2, w / 2, 0, h, .5, 4); O, Y, Z = path_frames((p + [p[0]])[::-1], 0.); sweep(g, [(0, 0), (-.34, .0), (-.42, .10), (-.42, .34), (-.30, .46), (0, .50)], O, Y, Z, ['gold', 'gold', 'gold', 'white', 'pearl']); face(g, p, -.02, uv_trim('ink', 0, h)); box(g, -w / 2 - .3, w / 2 + .3, -.95, -.02, -.34, -.14, 'white', bev=.05, skip='k')
    q = Geo(); a, b = 4.0, .713; box(q, -a / 2 - .1, a / 2 + .1, -.20, 0, h + .75, h + .95 + b, 'gold', bev=.04, skip='k'); rquad(q, (-a / 2, -.205, h + .85), (a / 2, -.205, h + .85), (a / 2, -.205, h + .85 + b), (-a / 2, -.205, h + .85 + b), 'signs', 'way10', 'M_Sign', b=1); g.put(q); return g


# ---------------------------------------------------------------- 头目厅：总服务台
def ring_bays(g, n, r, z, sc, pics, signs, lod, skip=(), base=False, a0=-90., inward=True, bfn=None):
    """把单窗开间围成一圈。inward：窗朝圆心（看台）；否则朝外（塔身）。"""
    for i in range(n):
        if i in skip: continue
        a = a0 + 360 * i / n; pc = pics[(i * 7 + i // 3) % len(pics)]; sg = signs[i % len(signs)]; q = bay(pc, sg, lod, base); x, y = r * math.cos(math.radians(a)), r * math.sin(math.radians(a)); w = 2 * (r if inward else r + .30 * sc) * math.tan(math.pi / n) / A
        g.put(q, x, y, z, rot=a - 90 if inward else a + 90, sc=(w, sc, sc), b=bfn)


@part
def service_tower():
    """总服务台：环形台面、三层塔身的窗口、伸出来的手臂、塔顶一只巨大的金铃和一圈五星。原点在地面中心，高约 25 米。"""
    g = Geo(); rs = random.Random(8); bf = rs.random; n = 20
    lathe(g, [(4.35, 0), (4.35, .20), (4.22, .28), (4.05, .30), (3.98, .98), (4.32, 1.06), (4.40, 1.10), (4.40, 1.18), (4.32, 1.22), (3.0, 1.22)], n, ['marble', 'gold', 'white', 'lilac', 'white', 'gold', 'gold', 'white', 'white'], smooth=False)
    for i in range(n): a = 360 * (i + .5) / n; q = Geo(); rect_mould(q, -.48, .48, .42, .90, -3.985, .03, .05, 'gold'); g.put(q, rot=a + 90 - 180)
    for i in range(8): a = math.radians(45 * i + 22.5); tray_bell(g, 3.72 * math.cos(a), 3.72 * math.sin(a), 1.22, .30)
    z = 1.22
    for k, (m, r, sc, st, pics, signs) in enumerate(((12, 2.95, .60, 2, ('w_a', 'w_b', 'w_wide', 'w_c', 'w_d'), ('help', 'help2', 'help3')), (10, 2.38, .56, 2, ('w_wide', 'w_wide2', 'w_look', 'w_blank'), ('help', 'helpx', 'help2')), (8, 1.80, .50, 2, ('w_blank', 'w_dark', 'w_wide2', 'w_dark2'), ('helpx', 'helpn', 'help')))):
        for j in range(st):
            ring_bays(g, m, r, z, sc, pics[j:] + pics[:j], signs, 1 if k == 0 and j == 0 else 2, inward=False, bfn=bf)
            for i in range(m): q = Geo(); R_ = (r + .30 * sc) / math.cos(math.pi / m); bar(q, -.11, .11, -.07, .10, z, z + H * sc - .02, 'white', skip='btk'); quad(q, (-.045, -.076, z + .35), (.045, -.076, z + .35), (.045, -.076, z + H * sc - .35), (-.045, -.076, z + H * sc - .35), 'lilac'); g.put(q, R_ * math.cos(a_ := math.radians(-90 + 360 * (i + .5) / m)), R_ * math.sin(a_), 0, rot=math.degrees(a_) + 90)
            z += H * sc
        r1 = (r + .30 * sc) / math.cos(math.pi / m) - .06; lathe(g, [(r1 + .02, z), (r1 + .20, z + .08), (r1 + .20, z + .58), (r1 + .34, z + .64), (r1 + .34, z + .80), (r1 + .10, z + .92), (r1 - .6, z + 1.0)], m, ['pearl', 'frieze', 'white', 'gold', 'white', 'white'], smooth=False, a0=math.radians(-90 - 180 / m), a1=math.radians(270 - 180 / m)); z += 1.0
        if k == 0:                                                       # 四面大字招牌
            for f in range(4): q = Geo(); w, h = 4.7, .93; box(q, -w / 2 - .12, w / 2 + .12, -3.62, -3.34, z + .1, z + .34 + h, 'gold', bev=.05, skip='b'); rquad(q, (-w / 2, -3.63, z + .22), (w / 2, -3.63, z + .22), (w / 2, -3.63, z + .22 + h), (-w / 2, -3.63, z + .22 + h), 'signs', 'desk', 'M_Sign', b=.3 + f); [bar(q, s * 1.7 - .06, s * 1.7 + .06, -3.42, -3.30 + .0, z - .3, z + .12, 'silver', skip='') for s in (-1, 1)]; g.put(q, rot=90 * f)
            lathe(g, [(2.5, z - .1), (2.42, z + .55)], 12, 'white', smooth=False)
    # 顶：细颈、金铃、光环、五星（最后一颗是空心的）
    lathe(g, [(1.50, z - .1), (1.10, z + .5), (.72, z + 1.3), (.72, z + 1.7), (1.9, z + 2.1), (2.25, z + 2.16), (2.25, z + 2.46), (2.0, z + 2.52)], 20, ['white', 'white', 'gold', 'lilac', 'gold', 'white', 'gold']); ball(g, 0, 0, z + 2.52, 1.86, 'gold', 24, 7, half=True); lathe(g, [(.16, z + 4.3), (.16, z + 4.52), (.40, z + 4.56), (.40, z + 4.72), (.12, z + 4.82), (0, z + 4.84)], 14, ['gold', 'gold', 'white', 'gold', 'gold'])
    zz = z + 4.0; tube(g, [(3.1 * math.cos(t), 3.1 * math.sin(t), zz) for t in np.arange(32) / 32 * math.tau], .10, 5, 'gold', closed=True)
    for i in range(6): t = i / 6 * math.tau + .3; tube(g, [(2.1 * math.cos(t), 2.1 * math.sin(t), z + 2.4), (3.1 * math.cos(t), 3.1 * math.sin(t), zz)], .03, 5, 'silver')
    for i in range(5): t = math.radians(-90 + (i - 2) * 27); q = Geo(); star(q, 0, 0, .74, 0, .17, hollow=i == 4); g.put(q, 3.1 * math.cos(t), 3.1 * math.sin(t), zz + .42, rot=math.degrees(t) + 90)
    return g


def tray_bell(g, x, y, z, s):
    lathe(g, [(s, z), (s, z + .05), (s * .88, z + .07)], 14, 'ink', x=x, y=y); ball(g, x, y, z + .07, s * .82, 'gold', 14, 5, half=True); lathe(g, [(.03, z + .05 + s * .8), (.05, z + .12 + s * .8), (0, z + .15 + s * .8)], 8, 'gold', x=x, y=y)


@part
def paper_tape(r0=4.9, r1=2.9, z0=.6, z1=17., turns=3.2, w=.62, per=5.2, seg=7):
    """绕着塔往上爬的长长的回复纸带。按弧长等分，贴图一幅正好 seg 段。"""
    g = Geo(); r = RECT['slips']['tape']; f = lambda t: np.stack([(r0 + (r1 - r0) * t + .22 * np.sin(t * 23)) * np.cos(t * turns * math.tau - 2.2), (r0 + (r1 - r0) * t + .22 * np.sin(t * 23)) * np.sin(t * turns * math.tau - 2.2), z0 + (z1 - z0) * t + .20 * np.sin(t * 17)], 1)
    T_ = np.linspace(0, 1, 4000); C = f(T_); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]); n = int(L[-1] / per * seg); C = f(np.interp(np.arange(n + 1) * per / seg, L, T_)); up = np.array([0, 0, w / 2])
    for i in range(n):
        a, b = C[i], C[i + 1]; u0, u1 = (r[0] + (r[2] - r[0]) * (i % seg + k) / seg for k in (0, 1)); uv = [(u0, r[1]), (u1, r[1]), (u1, r[3]), (u0, r[3])]; quad(g, a - up, b - up, b + up, a + up, mat='M_Paper', uv=uv, sway=.25, smooth=True)
        i_ = (.996, .996, 1); quad(g, (b - up) * i_, (a - up) * i_, (a + up) * i_, (b + up) * i_, mat='M_Paper', uv=uv, sway=.25, smooth=True)
    return g


@part
def amphitheatre(n=24, r=14.5):
    """圆形剧场：三层向后退的看台，每一格都是一扇窗口，每一扇后面都在笑。南面留门。原点在地面中心。"""
    g = Geo(); rs = random.Random(21); bf = rs.random; sk = (n - 1, 0, 1); a0 = -90.; w = lambda rr: 2 * rr * math.tan(math.pi / n) / A
    P1 = ('w_a', 'w_b', 'w_c', 'w_d', 'w_e', 'w_f', 'w_wide'); P2 = ('w_wide', 'w_wide2', 'w_look', 'w_a', 'w_blank'); P3 = ('w_blank', 'w_dark', 'w_dark2', 'w_wide2', 'w_back')
    lo, hi = math.radians(a0 + 360 / n * 1.5), math.radians(a0 + 360 - 360 / n * 1.5); m = n - 3
    for k, (rr, z, sc, P_, sg, lod) in enumerate(((r, 0, 1.06, P1, ('help', 'help2', 'help3'), 1), (r + 1.25, 4.62, 1.0, P2, ('help2', 'helpx', 'help'), 2), (r + 2.4, 8.98, .92, P3, ('helpx', 'helpn', 'helpme'), 2))):
        ring_bays(g, n, rr + .3 * sc, z, sc, P_, sg, lod, skip=sk, base=k == 0, inward=True, bfn=bf); c = math.cos(math.pi / n); ri = rr / c; h = H * sc; q = z + h
        pr = [(ri + 1.4, q + .52), (ri + .02, q + .52), (ri - .20, q + .46), (ri - .20, q + .30), (ri - .06, q + .22), (ri - .06, q - .0), (ri + .32, q - .02)][::-1]
        ring_in(g, pr, m, ['pearl', 'dentil', 'pearl', 'gold', 'white', 'white'], lo, hi)
        ring_in(g, [(ri + .32, z - .2 if k else 0), (ri + .32, z)], m, ['white'], lo, hi) if k else None
        for i in range(m + 1): a = lo + (hi - lo) * i / m; x, y = (ri - .02) * math.cos(a), (ri - .02) * math.sin(a); q_ = Geo(); box(q_, -.24, .24, -.26, .20, z, q + .10, 'white', bev=.04, skip='bk'); face(q_, rrect(-.08, .08, z + .7, q - .6, .07, 1), -.268, uv_trim('lilac', z, q)); g.put(q_, x, y, 0, rot=math.degrees(a) - 90)
    ri = (r + 2.4) / math.cos(math.pi / n); q = 8.98 + H * .92 + .52
    for i in range(m + 1): a = lo + (hi - lo) * i / m; lamp_ball(g, (ri + .3) * math.cos(a), (ri + .3) * math.sin(a), q + .40, .26, 7, 4); lathe(g, [(.12, q), (.05, q + .18)], 5, 'gold', x=(ri + .3) * math.cos(a), y=(ri + .3) * math.sin(a))
    ro = ri + 1.4; ring_out(g, [(ro + .30, -5), (ro + .30, .55), (ro + .12, .70), (ro, .72)], m, ['pearl', 'gold', 'pearl'], lo, hi); ring_out(g, [(ro, .72), (ro, 4.30), (ro + .10, 4.34), (ro + .10, 4.84), (ro + .16, 4.88), (ro + .16, 5.02), (ro, 5.08), (ro, 8.7), (ro + .12, 8.74), (ro + .12, 8.94), (ro, 9.0), (ro, q - .95), (ro + .08, q - .90), (ro + .08, q - .44), (ro + .28, q - .30), (ro + .28, q - .06), (ro, q)], m, ['white', 'pearl', 'frieze', 'pearl', 'gold', 'white', 'white', 'pearl', 'gold', 'white', 'white', 'pearl', 'frieze', 'dentil', 'white', 'white'], lo, hi)
    for i in range(m + 1): a = lo + (hi - lo) * i / m; k = Geo(); box(k, -.34, .34, -.26, .2, .72, q - .92, 'white', bev=.05, skip='bkt'); face(k, rrect(-.12, .12, 1.3, 4.0, .11, 1), -.268, uv_trim('mist', 1, 4)); face(k, rrect(-.12, .12, 5.4, 8.4, .11, 1), -.268, uv_trim('lilac', 5, 9)); g.put(k, ro / math.cos(math.pi / n) * math.cos(a) * .995, ro / math.cos(math.pi / n) * math.sin(a) * .995, 0, rot=math.degrees(a) + 90)
    for i in range(m):                                                  # 每格一扇盲窗
        a = lo + (hi - lo) * (i + .5) / m; k = Geo()
        for z0, w_, h_, st in ((1.5, 2.1, 1.35, 'ink' if i % 5 == 2 else 'mist'), (5.7, 1.7, 1.5, 'lilac')): p = arch_path(w_, z0, z0 + h_, w_ * .48, 6); face(k, p, -.012, uv_trim(st, z0, z0 + h_ + 1)); moulding(k, p, [(0, 0), (-.07, .03), (0, .15)], ['gold', 'white'], y=0.); extrude(k, [(0, z0 - .12), (-.14, z0 - .08), (-.14, z0), (0, z0)], -w_ / 2 - .2, w_ / 2 + .2, ['pearl', 'gold', 'white'])
        g.put(k, ro * math.cos(a), ro * math.sin(a), 0, rot=math.degrees(a) + 90)
    return g


def ring_in(g, pr, m, sts, lo, hi):
    """朝圆心的环形线脚：剖面自下而上 [(r,z)]，法线朝里。"""
    an = np.linspace(lo, hi, m + 1)
    for (r0, z0), (r1, z1), st in zip(pr, pr[1:], sts):
        v0, v1 = TRIM[st]
        for a, b in zip(an, an[1:]):
            L = r0 * (b - a) / U; vert = abs(z1 - z0) >= abs(r1 - r0) * .5; va, vb = (v0, v1) if vert else (v0 + (v1 - v0) * .6, v0 + (v1 - v0) * .95); u0 = a * r0 / U
            quad(g, (r0 * math.cos(b), r0 * math.sin(b), z0), (r0 * math.cos(a), r0 * math.sin(a), z0), (r1 * math.cos(a), r1 * math.sin(a), z1), (r1 * math.cos(b), r1 * math.sin(b), z1), mat='M_Arch', uv=[(-u0 - L, va), (-u0, va), (-u0, vb), (-u0 - L, vb)])


def ring_out(g, pr, m, sts, lo, hi): lathe(g, pr, m, sts, smooth=False, a0=lo, a1=hi)


# ---------------------------------------------------------------- 组装时补的零件
@part
def medallion(r=5.2, big=False):
    """地面嵌花：一圈圈石环，中间一颗星。摆的时候抬高 1.2 厘米，外沿有斜边，不和地砖共面。"""
    g = Geo(); n = 36; e = .012; band = lambda r0, r1, st, z0=0., z1=0.: _annulus(g, r0, r1, z0, z1, st, n)
    band(r - .05, r, 'gold', 0., -e); m = r - .05
    if big:                                                            # 大厅用：外环 24 道刻度，像一只钟面
        band(m - .30, m, 'lilac'); band(m - .42, m - .30, 'gold'); band(m - 1.6, m - .42, 'white'); band(m - 1.72, m - 1.6, 'gold')
        for i in range(24): a = math.radians(i * 15); k = Geo(); w = .13 if i % 6 else .24; quad(k, (-w, m - 1.52, 0), (w, m - 1.52, 0), (w * .5, m - .52, 0), (-w * .5, m - .52, 0), 'lilac' if i % 2 else 'gold'); g.put(k, z=.006, rot=math.degrees(a))
        return g
    band(m - .34, m, 'lilac'); band(m - .44, m - .34, 'gold'); band(m * .52, m - .44, 'white'); band(m * .52 - .10, m * .52, 'gold'); band(0., m * .52 - .10, 'mist')
    for i in range(16): k = Geo(); a, b = m * .56, m - .60; quad(k, (-.06, a, 0), (.06, a, 0), (.20, b, 0), (-.20, b, 0), 'pearl' if i % 2 else 'lilac'); g.put(k, z=.006, rot=i * 22.5)
    s = star_loop(0, 0, m * .40); k = Geo(); face(k, s, 0, uv_trim('gold', -m * .4, m * .4)); V, F, T, M, S, G_, B = k.arrays(); g.add(np.stack([V[:, 0], V[:, 2], V[:, 1] + .006], 1), F, T); return g


def _annulus(g, r0, r1, z0, z1, st, n):
    v0, v1 = TRIM[st]; a = np.arange(n + 1) / n * math.tau; c, q = np.cos(a), np.sin(a)
    for i in range(n):
        o = [(r1 * c[i], r1 * q[i], z1), (r1 * c[i + 1], r1 * q[i + 1], z1), (r0 * c[i + 1], r0 * q[i + 1], z0), (r0 * c[i], r0 * q[i], z0)]; u0, u1 = r1 * a[i] / U, r1 * a[i + 1] / U; uv = [(u0, v0 + .1 * (v1 - v0)), (u1, v0 + .1 * (v1 - v0)), (u1, v1 - .1 * (v1 - v0)), (u0, v1 - .1 * (v1 - v0))]
        if r0 < 1e-6: g.add(o[:3], [(0, 1, 2)], [uv[:3]])
        else: quad(g, *o, uv=uv)


@part
def crack_floor(v=0):
    """裂缝里的地面：白石板碎成一块块，缝里是黑的、写着字。石板上皮 z=0，和别处的地面齐平。"""
    g = Geo(); rs = random.Random(v * 13 + 7); n = 4; q = [(-A, -A), (A, -A), (A, A), (-A, A)]; quad(g, *[(*p, -.09) for p in q], mat='M_Crack', uv=[(p[0] / 4.4 + v * .27, p[1] / 4.4 + v * .41) for p in q])
    pt = [[(-A + P * i / n + (rs.uniform(-.42, .42) if 0 < i < n else 0), -A + P * j / n + (rs.uniform(-.42, .42) if 0 < j < n else 0)) for j in range(n + 1)] for i in range(n + 1)]
    for i in range(n):
        for j in range(n):
            c = [pt[i][j], pt[i + 1][j], pt[i + 1][j + 1], pt[i][j + 1]]; mx, my = (sum(p[k] for p in c) / 4 for k in (0, 1)); k = 1 - rs.uniform(.05, .15); l = [(mx + (x - mx) * k, my + (y - my) * k) for x, y in c]; z = -rs.choice((0, 0, 0, .012, .03)); b = .025; t = [(mx + (x - mx) * (k - b), my + (y - my) * (k - b)) for x, y in c]
            quad(g, *[(*p, z) for p in t], mat='M_Floor', uv=[(0, 0)] * 4)
            for a in range(4): d = (a + 1) % 4; quad(g, (*l[a], -.09), (*l[d], -.09), (*t[d], z), (*t[a], z), 'pearl', vr=(.2, .8))
    return g


@part
def hedge_top(dead=False):
    """树篱块的顶（只有高处看得见）：微微鼓起的一片叶子。"""
    g = Geo(); r = RECT['leaf']['hedge_x' if dead else 'hedge']; n = 4; X = np.linspace(-A, A, n + 1); V = [[(x, y, .55 * (1 - (x / A) ** 2) * (1 - (y / A) ** 2) + .02 * math.sin(3 * x + 5 * y)) for x in X] for y in X]
    for i in range(2):
        for j in range(2): s = [row[i * 2:i * 2 + 3] for row in V[j * 2:j * 2 + 3]]; sheet(g, s, [[(r[0] + (r[2] - r[0]) * a / 2, r[1] + (r[3] - r[1]) * b / 2) for a in range(3)] for b in range(3)], 'M_Leaf')
    for i in range(6): rs = random.Random(i); card(g, (rs.uniform(-2.4, 2.4), rs.uniform(-2.4, 2.4), .1), 1.5, 1.2, i * 30, 'leaf', 'tuft_x' if dead else 'tuft2', sway=(0, .4))
    return g


@part
def urn_g(s=1.):
    g = Geo(); urn(g, 0, 0, 0, s, 'dry'); return g


@part
def plate_base():
    """踏板的边框：嵌在岛中央的一圈金环，离地两厘米。"""
    g = Geo(); lathe(g, [(1.62, 0), (1.56, .03), (1.46, .03)], 28, ['pearl', 'white'], smooth=False); lathe(g, [(1.46, .03), (1.44, .055), (1.36, .055), (1.34, .005)], 28, ['gold', 'gold', 'ink'], smooth=False); return g


@part
def plate_top():
    """会往下沉的踏板（A_ 对象），原点在底面中心。"""
    g = Geo(); lathe(g, [(1.31, -.02), (1.31, .075), (1.27, .095), (1.05, .095)], 28, ['silver', 'white', 'lilac'], smooth=False); lathe(g, [(1.05, .095), (1.02, .085), (.0, .085)], 28, ['gold', 'white'], smooth=False)
    k = Geo(); face(k, star_loop(0, 0, .74), 0, uv_trim('gold', -.8, .8)); V, F, T, M, S, G_, B = k.arrays(); g.add(np.stack([V[:, 0], V[:, 2], V[:, 1] + .091], 1), F, T); return g


@part
def slip_mound(w=11.5, d=5.2, h=3.0, v=0):
    """瀑布脚下堆成小山的回复单，边上翘着一张张没落稳的。原点在底面中心。"""
    g = Geo(); rs = random.Random(v + 60); r = RECT['slips']['fall']; n, m = 18, 5; V = []; uv = []
    for j in range(m + 1):
        q = j / m; row = []; ru = []
        for i in range(n + 1): a = i / n * math.tau; k = (1 - q) * (1 + .13 * math.sin(3 * a + v) + .08 * math.sin(7 * a + 2 * v)); row.append((w / 2 * k * math.cos(a), d / 2 * k * math.sin(a), h * (1 - (1 - q) ** 1.7) + .18 * math.sin(5 * a + 3 * j) * (0 < j < m))); ru.append((r[0] + (r[2] - r[0]) * (i % 6) / 6 if i % 6 or i == 0 else r[2], q * .5))
        V.append(row); uv.append(ru)
    for s in range(3): i0, i1 = s * 6, s * 6 + 6; sheet(g, [row[i0:i1 + 1] for row in V], [[(r[0] + (r[2] - r[0]) * i / 6, .1 + j * .075) for i in range(7)] for j in range(m + 1)], 'M_Paper')
    for i in range(26):
        a, q = rs.uniform(0, math.tau), rs.uniform(.0, .85); k = 1 - q; x, y, z = w / 2 * k * math.cos(a), d / 2 * k * math.sin(a), h * (1 - (1 - q) ** 1.7); s = rs.uniform(.6, 1.0); nm = RECT['slips']['slip%d' % rs.randrange(12)]; M_ = rot3('z', rs.uniform(0, 360)) @ rot3('x', rs.uniform(-60, 10)); p = [np.array((x, y, z + .12)) + M_ @ np.array(c) for c in ((-s / 2, 0, -.1), (s / 2, 0, -.1), (s / 2, 0, s * 1.48), (-s / 2, 0, s * 1.48))]; u = [(nm[0], nm[1]), (nm[2], nm[1]), (nm[2], nm[3]), (nm[0], nm[3])]; quad(g, *p, mat='M_Paper', uv=u); quad(g, p[1], p[0], p[3], p[2], mat='M_Paper', uv=[u[1], u[0], u[3], u[2]])
    return g
