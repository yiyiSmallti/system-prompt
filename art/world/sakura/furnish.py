"""店里店外的小件：桌椅、柜台、面包、花桶、灯、水箱、牌子。"""
from fac import *


def rnd(*k):
    """按名字和序号取稳定的随机数发生器"""
    h = 2166136261
    for c in '|'.join(map(str, k)):
        h = (h ^ ord(c)) * 16777619 & 0xffffffff
    return random.Random(h)


def wallin(K, a, b, z0, z1, m, uvfull=True):
    """室内墙面：从屋里看，a 在左 b 在右"""
    q = [(*a, z0), (*b, z0), (*b, z1), (*a, z1)]
    K.face(q, m, uv=m.quad() if isinstance(m, Pic) else None)


def table(K, x, y, z, r=.36, h=.72, top='oak', leg='iron', n=14):
    f = up(x, y, z)
    K.lathe(f, [(.22, 0), (.21, .025), (.03, .05), (.03, h - .05), (.12, h - .03)], 8, P(leg))
    K.lathe(f, [(0, h - .035), (r - .02, h - .035), (r, h - .02), (r, h - .008), (r - .012, h), (0, h)], n, P(top), sharp=30)


def cupset(K, x, y, z, r, c='white'):
    K.lathe(up(x, y, z), [(.06, 0), (.065, .008), (.02, .01)], 8, P('paper'), smooth=False)
    K.lathe(up(x, y, z + .01), [(.022, 0), (.036, .05), (.032, .05), (.0, .040)], 8, P(c), smooth=False, mats=[P(c), P(c), P('choco')])


def chair(K, x, y, z, deg, c='wood', seat='cork'):
    """deg：坐着面朝的方向（Unity yaw）"""
    f = up(x, y, z, -deg)                                      # B 朝前
    for a in (-.17, .17):
        K.box(f, a - .015, a + .015, .15, .18, 0, .43, P(c), 0, 'c- c+')
        K.bar(f.p(a, -.17, 0), f.p(a, -.20, .84), .03, .03, P(c), 0, 'a-')
    K.box(f, -.20, .20, -.19, .20, .42, .455, P(seat), .012, '')
    K.box(f, -.17, .17, -.215, -.190, .66, .80, P(c), .008, '')
    K.box(f, -.17, .17, -.200, -.180, .54, .58, P(c), 0, '')


def stool(K, x, y, z, c='walnut', h=.70):
    f = up(x, y, z)
    K.lathe(f, [(0, h - .05), (.16, h - .05), (.175, h - .02), (.16, h), (0, h)], 10, P(c), sharp=30)
    for i in range(4):
        a = math.tau * i / 4 + .4
        K.bar(f.p(.17 * math.cos(a), .17 * math.sin(a), 0), f.p(.10 * math.cos(a), .10 * math.sin(a), h - .04), .022, .022, P('iron'), 0, 'a- a+')
    K.lathe(f, [(.150, .22), (.150, .24), (.135, .24), (.135, .22), (.150, .22)], 8, P('brass'), smooth=False)


def pendant(K, x, y, ztop, z, c='brass', r=.17):
    f = up(x, y, z)
    K.tube([(x, y, z + .2), (x, y, ztop)], .008, 4, P('ink'), caps=False)
    K.lathe(f, [(r, 0), (r * .92, .07), (r * .45, .16), (.03, .21), (0, .22)], 10, P(c))
    K.lathe(f, [(0, .02), (r * .93, .02)], 10, lampic('bulb'))


def bulbline(K, a, b, sag=.42, step=.52, c='ink'):
    """两点之间垂下来的一串小灯泡"""
    L = math.dist(a, b)
    n = max(4, int(round(L / .8)))
    pt = lambda t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t - sag * 4 * t * (1 - t))
    K.tube([pt(i / n) for i in range(n + 1)], .009, 3, P(c), caps=False)
    m = max(2, int(round(L / step)))
    for i in range(m):
        q = pt((i + .5) / m)
        f = Frame((q[0], q[1], q[2] - .17))
        K.lathe(f, [(0, 0), (.048, .035), (.040, .095), (.018, .12)], 6, lampic('bulb'))
        K.lathe(f, [(.020, .115), (.018, .17)], 5, P(c), smooth=False)


def counter(K, x0, x1, y0, y1, z, h=1.02, m=None, top='stone_l', over=.05):
    f = Frame((0, 0, 0))
    K.box(f, x0, x1, y0, y1, z, z + h - .05, m or W('panel'), 0, 'c- c+')
    K.box(f, x0 - over, x1 + over, y0 - over, y1 + over, z + h - .05, z + h, P(top), .012, '')


def espresso(K, x, y, z, deg):
    """咖啡机：正面朝 deg"""
    f = up(x, y, z, -deg)
    K.box(f, -.42, .42, -.26, .22, .10, .52, P('steel'), .03, 'c-')
    K.box(f, -.42, .42, -.26, .26, 0, .10, P('iron'), .01, 'c-')
    K.box(f, -.38, .38, .20, .235, .34, .50, P('cafe_l'), .008, '')
    for a in (-.2, .2):
        K.lathe(f.at(a, .27, .26), [(.05, 0), (.05, .08)], 8, P('steel'))
        K.tube([f.p(a, .27, .27), f.p(a, .42, .25)], .014, 5, P('walnut'))
    for a in (-.3, -.1, .1, .3):
        cup = f.at(a, 0, .52)
        K.lathe(cup, [(.03, 0), (.045, .06), (.0, .055)], 7, P('paper'), smooth=False)


# ------------------------------------------------------------------ 面包
def loaf(K, f, L=.30, w=.13, h=.11, c='bread', cuts=3, top='bread_l'):
    """长条面包，A 为长向"""
    n, prof = 5, [(-1., .0), (-.95, .55), (-.5, .95), (0, 1.05), (.5, .95), (.95, .55), (1., 0.)]
    xs = [(-.5, .35), (-.42, .8), (-.2, 1.), (.2, 1.), (.42, .8), (.5, .35)]
    for (a0, k0), (a1, k1) in zip(xs[:-1], xs[1:]):
        for (b0, h0), (b1, h1) in zip(prof[:-1], prof[1:]):
            q = [f.p(a0 * L, b0 * w / 2 * k0, h0 * h * k0), f.p(a0 * L, b1 * w / 2 * k0, h1 * h * k0), f.p(a1 * L, b1 * w / 2 * k1, h1 * h * k1), f.p(a1 * L, b0 * w / 2 * k1, h0 * h * k1)]
            c_ = f.p((a0 + a1) / 2 * L, 0, 0)
            ns = [unit(sub(p, f.p(a * L, 0, 0))) for p, a in zip(q, (a0, a0, a1, a1))]
            q, ns = (q, ns) if dot(newell(q), ns[0]) > 0 else (q[::-1], ns[::-1])
            K.face(q, P(c), ns)
    for i in range(cuts):
        a = (-.28 + .56 * i / max(1, cuts - 1)) * L
        K.bar(f.p(a - .018, -w * .26, h * 1.0), f.p(a + .018, w * .26, h * 1.0), .018, .018, P(top), 0, 'c-')


def bun(K, f, r=.055, h=.055, c='bread', dot_='sand'):
    K.lathe(f, [(r * .85, 0), (r, h * .35), (r * .75, h * .85), (0, h)], 7, P(c))
    if dot_:
        K.lathe(f, [(r * .35, h * .97), (0, h * 1.08)], 5, P(dot_), smooth=False)


def croissant(K, f, s=.09):
    pts = []
    for i in range(6):
        t = -1.1 + 2.2 * i / 5
        pts.append(f.p(math.sin(t) * s, -math.cos(t) * s * .8 + s * .5, s * .32))
    for i in range(5):
        k = [.35, .75, 1., .75, .35][i]
        a, b = pts[i], pts[i + 1]
        K.tube([lerp(a, b, -.12), lerp(a, b, 1.12)], s * .36 * k, 6, P('bread' if i % 2 else 'bread_l'), caps=True)


def basket(K, f, w=.36, d=.26, h=.12, c='cork'):
    K.box(f, -w / 2, w / 2, -d / 2, d / 2, 0, h, P(c), .012, 'c- c+')
    K.box(f, -w / 2 + .012, w / 2 - .012, -d / 2 + .012, d / 2 - .012, h * .55, h * .60, P('linen'), 0, 'a- a+ b- b+ c-')
    K.box(f, -w / 2 - .01, w / 2 + .01, -d / 2 - .01, d / 2 + .01, h - .02, h + .004, P('oak'), 0, 'c-')


def breads(K, F, u0, u1, v, n, seed):
    """一层面包：篮子、托盘交替"""
    r = rnd('bread', seed)
    u = u0 + .20
    k = r.randrange(5)
    while u < u1 - .15:
        f = Frame(F.p(u, v, n), F.f.A, mul(F.f.C, -1), (0., 0., 1.))
        q = k % 5
        if q == 0:                                             # 法棍篮
            basket(K, f, .34, .28, .16)
            for i in range(4):
                g = Frame(f.p(-.10 + i * .065, .02, .10), f.d(.10 * (i - 1.5) * .6, -.34, .92), f.d(1, 0, 0), f.d(0, .92, .34))
                loaf(K, Frame(g.p(.17, 0, 0), g.A, g.B, g.C), .50, .07, .06, 'bread', 3)
        elif q == 1:                                           # 吐司
            for i in range(2):
                loaf(K, f.at(0, -.08 + i * .17, 0), .30, .15, .14, 'bread_d' if i else 'bread', 0)
        elif q == 2:                                           # 可颂盘
            K.box(f, -.18, .18, -.15, .15, 0, .015, P('steel'), 0, 'c-')
            for i in range(4):
                croissant(K, f.at(-.09 + (i % 2) * .18, -.07 + (i // 2) * .14, .015), .075)
        elif q == 3:                                           # 圆面包
            K.box(f, -.18, .18, -.15, .15, 0, .02, P('oak'), 0, 'c-')
            for i in range(6):
                bun(K, f.at(-.115 + (i % 3) * .115, -.065 + (i // 3) * .13, .02), .052, .05, 'bread' if i % 2 else 'bread_l', ['sand', 'berry', 'icing'][i % 3])
        else:                                                  # 乡村圆面包
            for i in range(2):
                bun(K, f.at(-.09 + i * .18, .04 * (i * 2 - 1), 0), .105, .10, 'bread_d', 'bread_l')
        u += .43
        k += 1


# ------------------------------------------------------------------ 花
def bucket(K, x, y, z, k=0, s=1., pic=None):
    c = ['steel', 'sky_l', 'cream', 'mint', 'pink'][k % 5]
    f = up(x, y, z)
    K.lathe(f, [(.095 * s, 0), (.135 * s, .27 * s), (.145 * s, .27 * s), (.145 * s, .29 * s), (.12 * s, .29 * s), (.11 * s, .22 * s)], 8, P(c), smooth=False)
    K.tuft(x, y, z + .20 * s, .52 * s, .52 * s, leaf(pic or ['boq_a', 'boq_b', 'boq_c', 'boq_d', 'hydr', 'rose'][k % 6]), (k * 37) % 90, 3, g=(0., .12))


def tierstand(K, x, y, z, deg, w=1.7, seed=0, tiers=3):
    """阶梯花架，正面朝 deg"""
    f = up(x, y, z, -deg)
    r = rnd('tier', seed)
    for t in range(tiers):
        h, b = .16 + .24 * (tiers - 1 - t), -.42 + t * .32
        K.box(f, -w / 2, w / 2, b - .16, b + .16, h - .03, h, P('oak'), .006, '')
        for a in (-w / 2 + .05, w / 2 - .05):
            K.box(f, a - .025, a + .025, b - .14, b + .14, 0, h - .03, P('wood'), 0, 'c- c+')
        n = int(w / .32)
        for i in range(n):
            p = f.p(-w / 2 + w * (i + .5) / n, b, h)
            bucket(K, *p, r.randrange(30), r.uniform(.82, .95))


def pot(K, x, y, z, s=1., c='coral', pic='fl_mix', w=.55, h=.42):
    K.lathe(up(x, y, z), [(.13 * s, 0), (.18 * s, .28 * s), (.20 * s, .28 * s), (.20 * s, .33 * s), (.165 * s, .33 * s), (.16 * s, .28 * s)], 9, P(c), smooth=False)
    K.tuft(x, y, z + .27 * s, w * s, h * s, leaf(pic), (x * 53 + y * 31) % 90, 3, g=(0., .2))


def shrub(K, x, y, z, s=1., pic='bush_a', k=3):
    K.tuft(x, y, z - .03, 1.05 * s, .95 * s, leaf(pic), (x * 53 + y * 31) % 60, k, g=(0., .12))


# ------------------------------------------------------------------ 屋顶、店外
def tank(K, x, y, z, r=.62, h=1.15):
    f = up(x, y, z)
    for i in range(4):
        a = math.tau * i / 4 + .78
        K.box(up(x + math.cos(a) * r * .8, y + math.sin(a) * r * .8, z), -.04, .04, -.04, .04, 0, .45, P('steel'), 0, 'c- c+')
    K.box(f, -r * .8, r * .8, -r * .8, r * .8, .43, .50, P('steel'), 0, '')
    K.lathe(f, [(r, .50), (r, .50 + h), (r * .86, .56 + h), (.10, .74 + h), (.10, .80 + h), (0, .80 + h)], 14, P('sky_l'), sharp=30)
    for q in (.72, .5 + h - .2):
        K.lathe(f, [(r - .01, q), (r + .02, q), (r + .02, q + .05), (r - .01, q + .05)], 14, P('steel'))
    K.tube([f.p(r + .06, 0, .56), f.p(r + .12, 0, .3), f.p(r + .12, 0, 0)], .03, 6, P('ivory'), caps=False)
    for s in (-.13, .13):
        K.bar(f.p(s, -r - .05, .0), f.p(s, -r - .05, .52 + h), .025, .025, P('mgray'), 0, 'a-')
    for i in range(5):
        K.bar(f.p(-.13, -r - .05, .3 + i * .28), f.p(.13, -r - .05, .3 + i * .28), .02, .02, P('mgray'), 0, 'a- a+')


def roofvent(K, x, y, z, k=0):
    f = up(x, y, z)
    if k == 0:
        K.lathe(f, [(.12, 0), (.12, .35), (.22, .38), (.20, .48), (0, .56)], 10, P('steel'), sharp=30)
    elif k == 1:
        K.box(f, -.35, .35, -.28, .28, 0, .42, P('ivory'), .02, 'c-')
        K.box(f, -.38, .38, -.31, .31, .42, .47, P('steel'), 0, '')
        for i in range(3):
            K.box(f, -.28, .28, .28, .30, .08 + i * .11, .14 + i * .11, P('mgray'), 0, 'b-')
    else:
        K.tube([(x, y, z), (x, y, z + .5), (x + .12, y, z + .62), (x + .26, y, z + .56)], .055, 7, P('steel'))


def lattice(K, F, u0, u1, v0, v1, pic='ivy_a', n=.05):
    """爬藤花格"""
    p = leaf('lattice')
    F.occ.append((u0 - .1, u1 + .1, v0, v1 + .1))
    F.box(u0 - .03, u1 + .03, v1 - .02, v1 + .03, 0, n + .02, P('white'), 0, 'c-')
    K.face([F.p(u0, v0, n), F.p(u1, v0, n), F.p(u1, v1, n), F.p(u0, v1, n)], p, uv=p.quad(0, 0, min(1, (u1 - u0) / 2), min(1, (v1 - v0) / 1)))
    r = rnd('lat', u0, v0, F.a[0])
    k = max(2, int((u1 - u0) / .5))
    for i in range(k):
        u = u0 + (u1 - u0) * (i + .5) / k
        h = (v1 - v0) * r.uniform(.6, 1.05)
        w = .42
        K.face([F.p(u - w, v0 - .05, n + .06 + .012 * (i % 3)), F.p(u + w, v0 - .05, n + .06 + .012 * (i % 3)), F.p(u + w, v0 + h, n + .05 + .012 * (i % 3)), F.p(u - w, v0 + h, n + .05 + .012 * (i % 3))], leaf(r.choice([pic, 'rose', pic])), [unit((F.nx * .7, F.ny * .7, .7))] * 4, None, [.0, .0, .05, .05])


def picket(K, pts, z=G, h=.72, c='white', step=.17, solid=True):
    """白木矮栅栏"""
    for a, b in zip(pts[:-1], pts[1:]):
        L = math.dist(a, b)
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        f = up(a[0], a[1], z, ang)
        n = max(1, int(round(L / 2.)))
        for i in range(n + 1):
            K.box(f.at(L * i / n, 0, 0), -.04, .04, -.04, .04, 0, h + .06, P(c), .01, 'c-')
        for q in (.18, h - .20):
            K.box(f, 0, L, -.035, -.012, q, q + .06, P(c), 0, 'a- a+')
        k = int(L / step)
        for i in range(1, k):
            x = L * i / k
            w = .045
            p = [(x - w, .06), (x + w, .06), (x + w, h - .05), (x, h), (x - w, h - .05)]
            K.face([f.p(q, .012, r) for q, r in p][::-1], P(c))
            K.face([f.p(q, -.014, r) for q, r in p], P(c))
            for (q0, r0), (q1, r1) in zip(p[1:], p[2:] + p[:1]):
                K.face([f.p(q0, -.014, r0), f.p(q0, .012, r0), f.p(q1, .012, r1), f.p(q1, -.014, r1)][::-1], P(c), zr=(z + .06, z + h))
    if solid:
        K.solids.append(('wall', pts, 0, z + .95, .1))


def hedge_row(K, a, b, w=.6, h=.85, z=G, solid=True):
    """修剪过的绿篱：圆角绿盒子，外面贴一层叶片"""
    L = math.dist(a, b)
    ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    f = up(a[0], a[1], z, ang)
    n = max(1, int(round(L / 2.6)))
    r = rnd('hedge', a, b)
    g = P('leaf_d')
    for i in range(n):
        x0, x1 = L * i / n, L * (i + 1) / n
        hh = h * r.uniform(.96, 1.04)
        K.box(f, x0 + .0, x1 - .0, -w / 2 + .06, w / 2 - .06, 0, hh - .07, g, .10, 'c-' + (' a-' if i else '') + (' a+' if i < n - 1 else ''))
    K.hedges.append((a, b, w))
    m = max(1, int(round(L / .86)))
    for i in range(m):
        x = L * (i + .5) / m
        for s in (-1, 1):
            K.card(f.p(x, s * (w / 2 - .05), .0), f.d(.56, 0, 0), h * .92, leaf(r.choice(['bush_a', 'bush_b'])), lean=(f.B[0] * -s * .03, f.B[1] * -s * .03), g=(0, .06), n=unit((f.B[0] * s * .5, f.B[1] * s * .5, .85)))
        K.tuft(*f.p(x + r.uniform(-.15, .15), 0, h * .52), 1.0, h * .62, leaf(r.choice(['bush_a', 'bush_b'])), ang + r.uniform(20, 70), 1, g=(0, .08))
    if solid:
        e = f.B
        K.solids.append(('wall', [a, b], 0, z + max(1.0, h), w * .8))
