"""街面：大道、广场钟柱、水渠、三座桥、护栏灯笼、花坛树池、落花、围边。"""
from fac import *
from plan import *
from furnish import rnd


def lantern(K, x, y, z, pic='paper', s=1., tassel=True):
    """小灯笼，z 是挂点"""
    f = up(x, y, z - .40 * s)
    K.b = round((x * 3.1 + y * 1.7) % 1, 3)
    prof = [(.055, .04), (.118, .085), (.142, .17), (.118, .255), (.055, .30)]
    K.lathe(f, [(r * s, h * s) for r, h in prof], 10, lampic(pic), uvw=(lampic(pic), 1))
    for a, b in ((.018, .046), (.294, .322)):
        K.lathe(f, [(0, a * s), (.062 * s, a * s), (.062 * s, b * s), (0, b * s)], 8, P('ink'), smooth=False)
    K.tube([f.p(0, 0, .32 * s), f.p(0, 0, .40 * s)], .006, 4, P('ink'), caps=False)
    if tassel:
        K.lathe(f, [(0, -.10 * s), (.016 * s, -.09 * s), (.006 * s, .018 * s)], 5, P('rose'))
    K.b = 0.


def flowers(K, x0, x1, y0, y1, z, kinds, seed, step=.62, w=.85, h=.5, g=.3):
    """一片花：斜十字片，从四面看都不空"""
    r = rnd('fl', seed)
    nx, ny = max(1, int(round((x1 - x0) / step))), max(1, int(round((y1 - y0) / step)))
    for i in range(nx):
        for j in range(ny):
            x, y = x0 + (x1 - x0) * (i + .5) / nx + r.uniform(-.08, .08), y0 + (y1 - y0) * (j + .5) / ny + r.uniform(-.08, .08)
            k = kinds[(j * 7 // max(1, ny) + i) % len(kinds)] if len(kinds) > 1 else kinds[0]
            hh = h * r.uniform(.85, 1.15)
            K.tuft(x, y, z - .02, w * r.uniform(.9, 1.1), hh, leaf(k), 45 + r.uniform(-14, 14), 2, g=(0., g), splay=h * .30)


def curbbed(K, poly, h=.27, w=.14, m='trim', soil=True, zs=.05, z=G):
    """石沿花坛：圆角边石 + 土"""
    M = W(m)
    K.ring(poly, [(0, z - .02), (0, z + h - .03), (-.03, z + h), (-w + .02, z + h), (-w, z + h - .02), (-w, z + h - zs - .02)], M)
    if soil:
        K.prism(Frame((0, 0, 0)), offset_poly(poly, -w), 0, z + h - zs, Ground('M_Pave', lambda x, y: pave_uv('soil', .72 * abs((x / .72) % 2 - 1), y)), side=False)
    K.solids.append(('poly', poly, 0, z + h))


# ------------------------------------------------------------------ 地面
def tri_wave(a, w):
    """0→w→0 来回，让不能横向循环的石板条铺满任意宽"""
    a = a % (2 * w)
    return a if a <= w else 2 * w - a


def gk():
    """地面种类 → (材质, 遮蔽)"""
    pv = lambda f: Ground('M_Pave', f)
    return {
        'grass': Ground('M_Grass', lambda x, y: (x / GRASS_M, y / GRASS_M)),
        'avenue': Ground('M_Avenue', lambda x, y: ((x + AV) / 9., y / 9.)),
        'strip': pv(lambda x, y: pave_uv('lane', tri_wave(abs(x) - AV, 1.5), y)),
        'side': pv(lambda x, y: pave_uv('side', -ST - x, y)),
        'street': pv(lambda x, y: pave_uv('street', CROSS - abs(y), x)),
        'flag': pv(lambda x, y: pave_uv('lane', tri_wave(x - ST, 1.5), y)),
        'flagw': pv(lambda x, y: pave_uv('lane', tri_wave(-SW - x, 1.5), y)),
        'soil': pv(lambda x, y: pave_uv('soil', tri_wave(x, .72), y)),
    }


def ground(K, zones, holes, lines):
    """zones = [(多边形, 种类)] 后面的盖住前面的；种类可以是 gk 里的名字或 (材质, uv 函数)。holes 不铺。lines 额外的切线。"""
    kinds = gk()
    loops = [rect(-E_, E_, -E_, E_)] + [z[0] for z in zones] + holes
    segs = [((t, -E_), (t, E_)) for t in (-73 / 3, 73 / 3)] + [((-E_, t), (E_, t)) for t in (-73 / 3, 73 / 3)] + list(lines)
    pts = []
    hx, hy, hr, _ = HILL
    n = int(hr // 2.1) + 1
    for i in range(-n, n + 1):                                 # 草坡上的点（六角排布）
        for j in range(-n, n + 1):
            x, y = hx + (i + .5 * (j % 2)) * 2.4, hy + j * 2.1
            if math.hypot(x - hx, y - hy) < hr + .6:
                pts.append((x, y))
    V, F = cdt(loops, segs, pts)
    c = V[F].mean(1)
    lab = np.full(len(F), -1)
    for i, (poly, _) in enumerate(zones):
        lab[inside(poly, c)] = i
    keep = inside(loops[0], c)
    for h in holes:
        keep &= ~inside(h, c)
    K.r = 1.
    for t, l in zip(F[keep], lab[keep]):
        kd = zones[l][1] if l >= 0 else 'grass'
        if kd is None:
            continue
        m = kinds[kd] if isinstance(kd, str) else kd
        K.r = .86 if kd == 'soil' else 1.
        p = [(V[i][0], V[i][1], ground_z(*V[i])) for i in t]
        K.face(p, m, ns=[ground_n(*V[i]) for i in t])
    K.r = -1.
    return V, F[keep]


def petal(K, x, y, z, s, deg, pic): K.flat(x, y, z, s, s, deg, leaf(pic))


def petals(K):
    """落花：树荫下成片，路边一溜，路中间零星"""
    r = rnd('petals')
    k = 0
    lv = lambda: .006 + .004 * (k % 4)
    for x, ys in ((-TX, TREES_W), (TX, TREES_E)):
        s = -1 if x < 0 else 1
        for y in ys:
            for _ in range(3):
                a, d = r.uniform(0, math.tau), r.uniform(.6, 2.6)
                px, py = x - s * abs(math.cos(a)) * d * .95, y + math.sin(a) * d * 1.15
                if abs(px) > 4.3:
                    px = s * 4.2
                if math.hypot(px, py) < PLAZA + .3 and math.hypot(px, py) < 4.6:
                    continue
                petal(K, px, py, G + lv(), r.uniform(2.0, 2.9), r.uniform(0, 360), r.choice(['drift_a', 'drift_b']))
                k += 1
            for _ in range(2):
                px, py = s * r.uniform(.4, 3.4), y + r.uniform(-3.4, 3.4)
                petal(K, px, py, G + lv(), r.uniform(1.9, 2.5), r.uniform(0, 360), 'scat')
                k += 1
            for d in (-1, 1):                                  # 路缘一溜
                f = Frame((s * (AV - .02), y + d * r.uniform(.9, 2.6), G + .016 + .002 * (k % 3)), (0., float(s), 0.), (-float(s), 0., 0.), (0., 0., 1.))
                K.r = 1.
                w = r.uniform(2.2, 3.2)
                K.face([f.p(-w / 2, 0, 0), f.p(w / 2, 0, 0), f.p(w / 2, w / 2 * .72, 0), f.p(-w / 2, w / 2 * .72, 0)], leaf(r.choice(['strip_a', 'strip_b'])), [(0., 0., 1.)] * 4)
                K.r = -1.
                k += 1
    for y in TREES_W:                                          # 人行道上
        if r.random() < .8:
            petal(K, r.uniform(-8.6, -7.6), y + r.uniform(-2, 2), G + lv(), r.uniform(1.9, 2.6), r.uniform(0, 360), r.choice(['scat', 'drift_b']))
            k += 1
    for y in TREES_B:                                          # 东岸小路
        for _ in range(2):
            p = cp(y + r.uniform(-2.4, 2.4), r.uniform(4.9, 6.6))
            petal(K, *p, G + lv(), r.uniform(1.8, 2.6), r.uniform(0, 360), r.choice(['drift_a', 'drift_b', 'scat']))
            k += 1
    for i in range(9):                                         # 广场
        a = math.radians(r.uniform(0, 360))
        petal(K, math.cos(a) * r.uniform(4.6, 7.2), math.sin(a) * r.uniform(4.6, 7.2), G + lv(), r.uniform(1.6, 2.3), r.uniform(0, 360), 'scat')
        k += 1
    y = -YB + 1.5                                              # 水面：两边墙根厚，中间漂几团
    while y < YB - 1.5:
        for sd in (-1, 1):
            if r.random() < .72:
                a, b = cp(y - 1.15, sd * 1.99), cp(y + 1.15, sd * 1.99)
                if sd > 0:
                    a, b = a, b
                    f = [(*a, WATER + .012), (*b, WATER + .012)]
                    n = cn(y)
                    d = r.uniform(.7, 1.1)
                    q = [f[0], f[1], (b[0] - n[0] * d, b[1] - n[1] * d, WATER + .012), (a[0] - n[0] * d, a[1] - n[1] * d, WATER + .012)]
                else:
                    n = cn(y)
                    d = r.uniform(.7, 1.1)
                    q = [(*b, WATER + .012), (*a, WATER + .012), (a[0] + n[0] * d, a[1] + n[1] * d, WATER + .012), (b[0] + n[0] * d, b[1] + n[1] * d, WATER + .012)]
                K.r = 1.
                K.face(q, leaf(r.choice(['strip_a', 'strip_b'])), [(0., 0., 1.)] * 4)
                K.r = -1.
        if r.random() < .8:
            p = cp(y + r.uniform(-1, 1), r.uniform(-.9, .9))
            K.flat(*p, WATER + .008 + .003 * (k % 3), r.uniform(1.3, 2.1), r.uniform(.6, 1.0), 90 - math.degrees(math.atan2(*cn(y)[::-1])) + r.uniform(-25, 25), leaf(r.choice(['float', 'scat', 'float'])))
            k += 1
        y += 2.35


# ------------------------------------------------------------------ 花拱
def sprig(K, r, p, s, up_=(0., 0., 1.)):
    """一团花：一张近水平的片（人在下面看的主要是它），一张竖的"""
    k = r.randrange(3)
    f = up(*p, r.uniform(0, 360)).tilt(r.uniform(-28, 28))
    sw = r.choice([.55, .8, 1.])
    K.face([f.p(-s, -s, 0), f.p(s, -s, 0), f.p(s, s, 0), f.p(-s, s, 0)], leaf(f'clus_{"abc"[k]}'), [up_] * 4, None, [.10 * sw] * 4)
    a = r.uniform(0, math.pi)
    ax = (math.cos(a) * s * .95, math.sin(a) * s * .95, 0.)
    lo, hi = add(p, (0, 0, -s * .92)), add(p, (0, 0, s * .80))
    K.face([sub(lo, ax), add(lo, ax), add(hi, ax), sub(hi, ax)], leaf(f'clus_{"abc"[(k + 1) % 3]}'), [up_] * 4, None, [.16 * sw, .16 * sw, .06, .06])


def boughs(K):
    """大道上方的花拱：每棵行道樱朝路中间伸一根大枝，东西错开，梢头在头顶相遇。
    枝条从树冠里长出来，根部藏在花里；最低处离地 4.2 米，不挡人也不挡相机。"""
    r = rnd('花拱')
    bk = P('bark')
    K.r = 1.
    for sd, ys in ((-1, TREES_W), (1, TREES_E)):
        for i, y in enumerate(ys):
            K.hold(sd * 2, y)
            end = r.uniform(-.95, .75)                         # 梢头过没过中线
            dy = r.uniform(-1.3, 1.3)
            hz = r.uniform(5.25, 5.75)
            pts = smooth3([(sd * 4.75, y + dy * .05, G + 3.75), (sd * 3.7, y + dy * .25, G + 4.75), (sd * 2.2, y + dy * .60, G + hz), (sd * (end * .55 + .55), y + dy * .92, G + hz + .02), (sd * end, y + dy * 1.15, G + hz - .42)], 3)
            K.tube(pts, .085, 6, bk, caps=False, r1=.016)
            n = len(pts)
            tips = []
            for t, sg in ((.34, 1), (.48, -1), (.62, 1), (.76, -1), (.88, 1)):   # 小枝
                j = min(n - 2, int(t * (n - 1)))
                q, d = pts[j], unit(sub(pts[j + 1], pts[j]))
                sg *= r.choice([1, 1, -1])
                side = (-d[1] * sg, d[0] * sg, 0.)
                L = r.uniform(.75, 1.25) * (1.15 - t * .5)
                e = add(q, add(mul(d, L * .55), add(mul(side, L * .80), (0, 0, r.uniform(-.10, .34)))))
                m = add(lerp(q, e, .5), (0, 0, .09))
                K.tube([q, m, e], .030, 4, bk, caps=False, r1=.010)
                tips += [e, m]
            for q in pts[n // 3::2] + tips + [pts[-1]]:
                q = add(q, (r.uniform(-.14, .14), r.uniform(-.14, .14), r.uniform(-.06, .14)))
                sprig(K, r, q, r.uniform(.40, .60))
            for k in range(3):                                 # 梢头垂下来的花枝
                q = (pts[-1], tips[-2], tips[4])[k]
                a = math.atan2(q[1] - y, -sd) + r.uniform(-1.1, 1.1)
                w, h = r.uniform(.95, 1.2), r.uniform(.50, .62)
                e = (math.cos(a) * w, math.sin(a) * w, 0.)
                b = add(q, (0, 0, -h * .74))
                K.face([b, add(b, e), add(add(b, e), (0, 0, h)), add(b, (0, 0, h))], leaf('bough'), [(0., 0., 1.)] * 4, None, [.10, .30, .24, .02])
    K.r = -1.
    K.hold()


def smooth3(pts, k=3):
    """三维 Catmull-Rom"""
    out, n = [], len(pts)
    for i in range(n - 1):
        p0, p1, p2, p3 = pts[max(0, i - 1)], pts[i], pts[i + 1], pts[min(n - 1, i + 2)]
        for j in range(k):
            t = j / k
            out.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(p0, p1, p2, p3)))
    return out + [tuple(pts[-1])]


# ------------------------------------------------------------------ 花坛、树池
def beds(K):
    kinds = [['tu_pink', 'tu_wht'], ['fl_mix'], ['tu_yel', 'tu_wht'], ['daisy', 'violet'], ['tu_red', 'tu_pink'], ['fl_pink']]
    for sd, ys in ((-1, BEDS_W), (1, BEDS_E)):
        for i, y in enumerate(ys):
            x = sd * 5.45
            K.hold(x, y)
            curbbed(K, rrect(x - .80, x + .80, y - 2.35, y + 2.35, .28))
            k = kinds[(i + (2 if sd > 0 else 0)) % len(kinds)]
            z = G + .22
            if k[0].startswith('fl_'):
                flowers(K, x - .6, x + .6, y - 2.1, y + 2.1, z, k, y, .74, 1.15, .43)
            elif k[0].startswith('tu'):
                flowers(K, x - .6, x + .6, y - 1.75, y + 1.75, z, k, y, .58, .74, .60)
            else:
                flowers(K, x - .6, x + .6, y - 1.9, y + 1.9, z, k, y, .52, .62, .46)
            for e in (-1, 1):
                K.tuft(x + .25 * e, y + e * 1.95, z - .02, 1.0, .5, leaf('bush_a' if e > 0 else 'bush_b'), 30, 3, g=(0, .15))
    K.hold()


def pits(K):
    """铸铁树池"""
    for sd, ys in ((-1, TREES_W), (1, TREES_E)):
        for y in ys:
            pit(K, sd * TX, y)


def pit(K, x, y, s=.75):
    K.hold(x, y)
    f = up(x, y)
    m = P('iron')
    for a0, a1, b0, b1 in ((-s, s, -s, -s + .06), (-s, s, s - .06, s), (-s, -s + .06, -s + .06, s - .06), (s - .06, s, -s + .06, s - .06)):
        K.box(f, a0, a1, b0, b1, 0., .024, m, 0, 'c-')
    K.flat(x, y, G + .016, 2 * s - .1, 2 * s - .1, 0, leaf('grate'))
    r = rnd('pit', x, y)
    for i in range(3):
        a = r.uniform(0, math.tau)
        K.tuft(x + math.cos(a) * .34, y + math.sin(a) * .34, G, .42, .26, leaf(r.choice(['grass_a', 'grass_b', 'clover', 'violet'])), r.uniform(0, 90), 2, g=(0, .2))
    K.hold()


# ------------------------------------------------------------------ 广场
def plaza(K):
    N = 72
    c = [(math.cos(i * math.tau / N), math.sin(i * math.tau / N)) for i in range(N + 1)]

    def band(r0, r1, a0, a1, reps, m='M_Avenue', wave=None):
        """大道贴图里横向 a0→a1 米的一条弯成一圈；wave=(v0,v1) 时沿圈在这段纵向里来回"""
        mt = Ground(m, None)
        u = lambda a: (a + AV) / 9.
        for i in range(N):
            if wave:
                per = 2 * (wave[1] - wave[0])
                f = lambda t: (wave[0] + tri_wave(t * reps * per, per / 2)) / 9.
                v0, v1 = f(i / N), f((i + 1) / N)
            else:
                v0, v1 = i / N * reps, (i + 1) / N * reps
            (ca, sa), (cb, sb) = c[i], c[i + 1]
            q = [(r0 * ca, r0 * sa, G), (r1 * ca, r1 * sa, G), (r1 * cb, r1 * sb, G), (r0 * cb, r0 * sb, G)]
            K.face(q, mt, uv=[(u(a0), v0), (u(a1), v0), (u(a1), v1), (u(a0), v1)])
    K.r = 1.
    band(2.4, 3.55, 1.05, 2.2, 1.5, wave=(6.6, 11.1))
    band(3.55, 3.77, 2.2, 2.42, 3)
    band(3.77, 5.42, 2.42, 4.07, 3)
    band(5.42, 5.64, 2.42, 2.2, 4)
    band(5.64, 7.84, 2.2, 0., 4.5, wave=(6.6, 11.1))
    band(7.84, 8.06, 2.2, 2.42, 5)
    band(8.06, 9.71, 2.42, 4.07, 6)
    band(9.71, 9.93, 2.42, 2.2, 7)
    band(9.93, 10.67, 2.2, 1.46, 6.5, wave=(6.6, 11.1))
    band(10.67, 11.0, 4.17, 4.5, 7)
    K.r = -1.
    K.hold(0, 0)
    ringseat(K)
    clock(K)
    for a in (45, 135, 225, 315):                              # 四角的弧形坐凳花坛
        seatbed(K, a)
    K.hold()


def ringseat(K):
    """中间的圆花坛和环形木椅"""
    N = 40
    pc_ = circle(0, 0, 2.46, N)
    K.ring(pc_, [(.0, G - .02), (.0, G + .60), (-.03, G + .63), (-.20, G + .63), (-.22, G + .60), (-.22, G + .50)], W('trim'))
    K.prism(Frame((0, 0, 0)), circle(0, 0, 2.24, N), 0, G + .52, Ground('M_Pave', lambda x, y: pave_uv('soil', tri_wave(x, .72), y)), side=False)
    for k in range(4):                                         # 坐面四圈木条
        r0, r1 = 2.52 + k * .135, 2.52 + k * .135 + .115
        w = W('plank')
        for i in range(N):
            a0, a1 = math.tau * i / N, math.tau * (i + 1) / N
            p = lambda r, a, z: (r * math.cos(a), r * math.sin(a), z)
            s0, s1 = i * .43 + k * 3.1, (i + 1) * .43 + k * 3.1
            uv = [w.st(s0, .14 * k), w.st(s0, .14 * k + .13), w.st(s1, .14 * k + .13), w.st(s1, .14 * k)]
            K.face([p(r0, a0, G + .45), p(r1, a0, G + .45), p(r1, a1, G + .45), p(r0, a1, G + .45)], w, uv=uv)
            K.face([p(r1, a0, G + .405), p(r1, a1, G + .405), p(r1, a1, G + .45), p(r1, a0, G + .45)], w, uv=[w.st(s0, .02), w.st(s1, .02), w.st(s1, .06), w.st(s0, .06)])
            if k == 3:
                K.face([p(2.52, a0, G + .405), p(2.52, a1, G + .405), p(r1, a1, G + .405), p(r1, a0, G + .405)], P('wood_d'))
    for i in range(20):
        a = 360 * i / 20 + 4.5
        f = up(0, 0, G, a)
        K.box(f, 2.48, 3.0, -.03, .03, .345, .405, P('iron'), 0, 'a-')
        K.box(f, 2.90, 2.96, -.03, .03, 0, .345, P('iron'), 0, 'c-')
    for i in range(22):                                        # 圆花坛里的花
        a = math.tau * i / 22
        for r_, k, w, h in ((2.0, ['tu_pink', 'tu_wht'][i % 2], .72, .55), (1.45, ['fl_pink', 'fl_mix'][i % 2], .95, .42)):
            if r_ < 1.6 and i % 2:
                continue
            K.tuft(math.cos(a) * r_, math.sin(a) * r_, G + .50, w, h, leaf(k), math.degrees(a) + 45, 2, g=(0, .25))
    K.solids.append(('poly', circle(0, 0, 3.02, 20), 0, G + .45))
    K.solids.append(('poly', circle(0, 0, 2.46, 20), 0, G + 1.1))


def clock(K):
    """旧钟柱：石座、铸铁柱身、四面钟"""
    z = G + .50
    f = up(0, 0, z)
    o = math.pi / 8
    K.lathe(f, [(1.0, 0), (1.0, .16), (.96, .20), (.70, .20)], 8, W('trim'), smooth=False, a0=o)
    K.lathe(f, [(.74, .20), (.74, .32), (.70, .36), (.62, .36), (.58, .95), (.66, 1.0), (.66, 1.07), (.60, 1.12), (.30, 1.12)], 8, P('stone_l'), smooth=False, a0=o)
    for i in range(4):
        a = i * 90
        g = up(0, 0, z, a)
        ff = Frame(g.p(.5615, 0, .42), g.d(0, 1, 0), (0., 0., 1.), g.d(1, 0, 0))
        K.box(ff, -.17, .17, .05, .42, -.02, .02, P('stone'), .012, 'c-')
    gr, br = P('cafe_d'), P('brass')
    K.lathe(f, [(.34, 1.12), (.34, 1.18), (.27, 1.24), (.27, 1.42), (.30, 1.45), (.30, 1.50), (.20, 1.56), (.12, 1.565)], 12, gr)
    K.lathe(f, [(.31, 1.425), (.325, 1.45), (.31, 1.475)], 12, br)
    n = 12                                                     # 带槽的柱身
    for i in range(n):
        a0, a1 = math.tau * i / n, math.tau * (i + 1) / n
        am = (a0 + a1) / 2
        p = lambda r, a, h: f.p(r * math.cos(a), r * math.sin(a), h)
        for lo, hi, r0, r1 in ((1.56, 2.72, .175, .145),):
            K.face([p(r0, a0, lo), p(r0 * .80, am, lo), p(r1 * .80, am, hi), p(r1, a0, hi)], gr)
            K.face([p(r0 * .80, am, lo), p(r0, a1, lo), p(r1, a1, hi), p(r1 * .80, am, hi)], gr)
    K.lathe(f, [(.15, 2.70), (.21, 2.74), (.21, 2.80), (.16, 2.84), (.16, 2.90), (.24, 3.02), (.30, 3.06), (.30, 3.12), (0, 3.12)], 12, gr)
    K.lathe(f, [(.215, 2.745), (.232, 2.77), (.215, 2.795)], 12, br)
    zc = 3.62                                                  # 钟箱
    h = .47
    K.box(f, -h, h, -h, h, 3.12, 4.10, gr, .035, 'c-')
    K.box(f, -h - .05, h + .05, -h - .05, h + .05, 3.10, 3.18, gr, .015, '')
    K.box(f, -h - .07, h + .07, -h - .07, h + .07, 4.06, 4.15, gr, .02, '')
    K.box(f, -h - .03, h + .03, -h - .03, h + .03, 4.15, 4.19, br, 0, 'c-')
    K.lathe(f, [((h + .04) * 1.414, 4.19), (.30, 4.44), (.10, 4.52), (.085, 4.60), (.12, 4.66), (.085, 4.73), (.03, 4.78), (.022, 4.98), (0, 5.06)], 4, P('teal_d'), smooth=False, a0=math.pi / 4)
    for i, nm in enumerate(('n', 'w', 's', 'e')):
        a = i * 90
        g = up(0, 0, z, a)                                     # g.B 朝外
        F = Frame(g.p(0, h, zc), g.d(-1, 0, 0), (0., 0., 1.), g.d(0, 1, 0))
        K.b = .5
        K.disc(F, .36, 24, sign('dial'), c=.010)
        K.b = 0.
        K.lathe(F, [(.42, .0), (.42, .035), (.385, .055), (.352, .012)], 24, br, sharp=50)
        for s in (-1, 1):                                      # 角花
            for t in (-1, 1):
                K.lathe(F.at(s * .385, t * .385), [(.035, 0), (.02, .02), (0, .026)], 6, br)
        c = F.p(0, 0, .030)
        for hand, L, w, d in (('hour', .19, .034, .0), ('minute', .285, .024, .014)):
            q = Frame(add(c, mul(F.C, d)), F.A, F.B, F.C)
            K.begin(f'A_clock_{hand}_{nm}', q.o)
            pts = [(-w * .5, -.055), (w * .5, -.055), (w * .62, L * .62), (0, L), (-w * .62, L * .62)]
            K.face([q.p(x, y, .010) for x, y in pts], P('ink'))
            for j in range(5):
                a_, b_ = pts[j], pts[(j + 1) % 5]
                K.face([q.p(*a_, 0), q.p(*b_, 0), q.p(*b_, .010), q.p(*a_, .010)], P('ink'))
            if hand == 'minute':
                K.lathe(q, [(.012, -.036), (.012, -.001), (.026, 0), (.026, .016), (0, .018)], 8, br, smooth=False)
            K.end()
            n = F.C
            K.movers.append(dict(object=f'A_clock_{hand}_{nm}', kind='turn', axis=[round(n[0], 4), round(n[2], 4), round(n[1], 4)], amount=360, seconds=43200 if hand == 'hour' else 3600, on='loop'))
    for deg, pic, y in ((0, 'st_school', 2.42), (180, 'st_canal', 2.18)):
        g = up(0, 0, z, deg)
        F = Frame(g.p(.17, 0, y), g.d(1, 0, 0), (0., 0., 1.), g.d(0, -1, 0))
        K.box(F, -.06, .74, 0, .20, -.018, .018, P('cafe_d'), .008)
        K.quad_pic(F.p(.03, .015, .022), F.p(.71, .015, .022), F.p(.71, .185, .022), F.p(.03, .185, .022), sign(pic))
        K.quad_pic(F.p(.71, .015, -.022), F.p(.03, .015, -.022), F.p(.03, .185, -.022), F.p(.71, .185, -.022), sign(pic))
    K.lamp((0, 0, z + 3.6), '#FFE7B8', 9, 'lantern')


def seatbed(K, deg):
    a0, a1 = deg - 21, deg + 21
    n = 10
    poly = sector(0, 0, 8.75, 9.85, a0, a1, n)
    K.ring(poly, [(0, G - .02), (0, G + .42), (-.03, G + .45), (-.17, G + .45), (-.19, G + .43), (-.19, G + .36)], W('trim'))
    K.prism(Frame((0, 0, 0)), offset_poly(poly, -.19), 0, G + .38, Ground('M_Pave', lambda x, y: pave_uv('soil', tri_wave(x, .72), y)), side=False)
    K.solids.append(('poly', sector(0, 0, 8.2, 9.85, a0, a1, 5), 0, G + .45))
    w = W('plank')
    for k in range(4):                                         # 内侧木坐面
        r0, r1 = 8.24 + k * .125, 8.24 + k * .125 + .108
        for i in range(n):
            b0, b1 = math.radians(a0 + 1 + (a1 - a0 - 2) * i / n), math.radians(a0 + 1 + (a1 - a0 - 2) * (i + 1) / n)
            p = lambda r, a, z: (r * math.cos(a), r * math.sin(a), z)
            s0, s1 = i * .62 + k * 2.3 + deg, (i + 1) * .62 + k * 2.3 + deg
            K.face([p(r0, b0, G + .45), p(r1, b0, G + .45), p(r1, b1, G + .45), p(r0, b1, G + .45)], w, uv=[w.st(s0, .14 * k), w.st(s0, .14 * k + .13), w.st(s1, .14 * k + .13), w.st(s1, .14 * k)])
            K.face([p(r0, b1, G + .40), p(r0, b0, G + .40), p(r0, b0, G + .45), p(r0, b1, G + .45)], w, uv=[w.st(s1, .02), w.st(s0, .02), w.st(s0, .06), w.st(s1, .06)])
            if k == 0:
                K.face([p(r0, b0, G + .40), p(r0, b1, G + .40), p(8.74, b1, G + .40), p(8.74, b0, G + .40)], P('wood_d'))
    for i in range(4):
        b = a0 + 4 + (a1 - a0 - 8) * i / 3
        f = up(0, 0, G, b)
        K.box(f, 8.26, 8.74, -.035, .035, .34, .40, P('iron'), 0, 'a+')
        K.box(f, 8.30, 8.36, -.035, .035, 0, .34, P('iron'), 0, 'c-')
    kinds = {45: ['fl_blue', 'hydr'], 135: ['tu_yel', 'fl_warm'], 225: ['rose', 'fl_pink'], 315: ['tu_red', 'fl_mix']}[deg]
    for i in range(9):
        b = math.radians(a0 + 3.4 + (a1 - a0 - 6.8) * i / 8)
        big = kinds[0] in ('rose', 'hydr') or not kinds[0].startswith('fl')
        K.tuft(math.cos(b) * 9.42, math.sin(b) * 9.42, G + .36, .8 if big else 1.05, .58 if big else .44, leaf(kinds[0]), math.degrees(b) + 45, 2, g=(0, .25))
        if i % 2 == 0:
            K.tuft(math.cos(b) * 9.12, math.sin(b) * 9.12, G + .36, .95, .40, leaf(kinds[1]), math.degrees(b) + 45, 2, g=(0, .25))


# ------------------------------------------------------------------ 水渠
def sweep(K, ys, prof, uv, m, zr=None):
    """沿水渠扫：prof = [(偏移, 高)…] 自西向东。uv(弧长, 轮廓累计长, 高) → (u,v)"""
    acc = [0.]
    for a, b in zip(prof[:-1], prof[1:]):
        acc.append(acc[-1] + math.dist(a, b))
    for y0, y1 in zip(ys[:-1], ys[1:]):
        s0, s1 = arc_s(y0), arc_s(y1)
        for k in range(len(prof) - 1):
            (oa, za), (ob, zb) = prof[k], prof[k + 1]
            q = [(*cp(y0, oa), za), (*cp(y0, ob), zb), (*cp(y1, ob), zb), (*cp(y1, oa), za)]
            K.face(q, m, uv=[uv(s0, acc[k], za), uv(s0, acc[k + 1], zb), uv(s1, acc[k + 1], zb), uv(s1, acc[k], za)] if uv else None, zr=zr)


_arc = None


def arc_s(y):
    """中心线弧长"""
    global _arc
    if _arc is None:
        Y = np.linspace(-73, 73, 2921)
        X = np.array([xc(v) for v in Y])
        _arc = (Y, np.concatenate([[0], np.cumsum(np.hypot(np.diff(X), np.diff(Y)))]))
    return float(np.interp(y, *_arc))


def y_at(s):
    arc_s(0)
    return float(np.interp(s, _arc[1], _arc[0]))


def cut(ys, gaps):
    """站点序列按缺口切成几段"""
    runs, cur = [], []
    for y in ys:
        if any(a + 1e-6 < y < b - 1e-6 for a, b in gaps):
            continue
        if cur and any(abs(cur[-1] - a) < 1e-6 and abs(y - b) < 1e-6 for a, b in gaps):
            runs.append(cur)
            cur = []
        cur.append(y)
    runs.append(cur)
    return [r for r in runs if len(r) > 1]


def canal(K):
    ys = canal_ys()
    cw, tr, wt = W('canal'), W('trim'), One('M_Water')
    cz = lambda s, a, z: cw.st(s, z + 1.53)
    ct = lambda s, a, z: tr.st(s, min(.6, a))
    for r in cut(ys, [STEPS_W]):                               # 西墙朝东
        sweep(K, r, [(-2., G + .02), (-2., -1.53)], cz, cw)
    for r in cut(ys, [STEPS_E]):
        sweep(K, r, [(2., -1.53), (2., G + .02)], cz, cw)
    K.r = .8
    sweep(K, ys, [(-2., BED), (0., BED), (2., BED)], None, P('bed'))
    K.r = 1.
    sweep(K, ys, [(-2.02, WATER), (0., WATER), (2.02, WATER)], lambda s, a, z: (a / WATER_M, s / WATER_M), wt)
    K.r = -1.
    lip = [(-2.5, G - .01), (-2.5, COP - .03), (-2.47, COP), (-1.97, COP), (-1.94, COP - .03), (-1.94, G + .03), (-2.0, G + .02)]
    for r in cut(ys, [STEPS_W]):                               # 压顶石
        sweep(K, r, lip, ct, tr)
    for r in cut(ys, [STEPS_E]):
        sweep(K, r, [(-a, z) for a, z in lip[::-1]], ct, tr)
    y = -YB + 1.4                                              # 墙上的扶壁石
    i = 0
    while y < YB - 1:
        for sd in (-1, 1):
            if any(a - .4 < y < b + .4 for a, b in (GAP_W if sd < 0 else GAP_E)):
                continue
            c, n = cp(y, sd * 2.), cn(y)
            f = Frame((*c, 0.), (n[1] * sd, -n[0] * sd, 0.) if False else (-n[1] * -sd, n[0] * -sd, 0.), (0., 0., 1.), (-n[0] * sd, -n[1] * sd, 0.))
            K.box(f, -.21, .21, -1.53, G - .02, 0, .10, cw, .0, 'c- b-')
        y += 5.6
        i += 1
    r = rnd('canal')
    y = -YB + 3.                                               # 爬藤、墙脚的草、出水口
    while y < YB - 2:
        for sd in (-1, 1):
            if any(a - 1.1 < y < b + 1.1 for a, b in (GAP_W if sd < 0 else GAP_E)):
                continue
            c, n = cp(y, sd * (2. - .05)), cn(y)
            inn = (-n[0] * sd, -n[1] * sd)
            t = (-n[1], n[0])
            q = r.random()
            if q < .50:                                        # 垂藤：根在上
                w, h = r.uniform(.45, .8), r.uniform(.6, 1.02)
                tl = (c[0] - t[0] * w + inn[0] * .06, c[1] - t[1] * w + inn[1] * .06, COP + .012)
                trr = (c[0] + t[0] * w + inn[0] * .06, c[1] + t[1] * w + inn[1] * .06, COP + .012)
                bl, br = (tl[0] + inn[0] * .06, tl[1] + inn[1] * .06, COP - h), (trr[0] + inn[0] * .06, trr[1] + inn[1] * .06, COP - h)
                pic = leaf(r.choice(['ivy_a', 'ivy_b', 'ivy_a']))
                k = [bl, br, trr, tl] if sd < 0 else [br, bl, tl, trr]
                k = k if dot(newell(k), (inn[0], inn[1], 0)) > 0 else [k[1], k[0], k[3], k[2]]
                K.r = 1.
                K.face(k, pic, [(inn[0] * .6, inn[1] * .6, .8)] * 4, pic.quad(), [.25, .25, 0., 0.])
                K.r = -1.
            elif q < .62:                                      # 小出水口
                f = Frame((*c, -.62), (-t[0] * sd, -t[1] * sd, 0.), (0., 0., 1.), (*inn, 0.))
                K.lathe(f, [(.12, -.04), (.12, .16), (.085, .16), (.085, .02), (0, .02)], 10, P('stone_d'), sharp=30)
        y += r.uniform(1.7, 2.9)
    for y, off in ((-52., 1.35), (-66., -1.3), (24.5, 1.3), (59., -1.4), (47.5, 1.4)):    # 水草和睡莲
        for j in range(4):
            p = cp(y + r.uniform(-.7, .7), off + r.uniform(-.25, .25))
            K.tuft(*p, WATER - .05, .62, r.uniform(.55, .9), leaf('reed'), r.uniform(0, 90), 2, g=(0, .45))
        for j in range(5):
            p = cp(y + r.uniform(-1.8, 1.8), off * .55 + r.uniform(-.5, .5))
            K.flat(*p, WATER + .020 + j * .002, .5, .5, r.uniform(0, 360), leaf('pad'))
    portals(K)
    for sd in (-1, 1):
        railing(K, sd, ys)
    steps_w(K)
    steps_e(K)


def portals(K):
    """两头的暗渠口：石拱门洞和盖板边"""
    cw = W('canal')
    for s in (-1, 1):
        y = s * YB
        x0, x1 = xc(y) - 2., xc(y) + 2.
        f = Fac(K, (x1, y), (x0, y), 0.) if s < 0 else Fac(K, (x0, y), (x1, y), 0.)
        h = [(.75, -1.6), (3.25, -1.6), (3.25, -.62)] + [(2. + 1.25 * math.cos(t), -.62 + .50 * math.sin(t)) for t in np.linspace(.25, math.pi - .25, 7)] + [(.75, -.62)]
        out = rect(0, 4., -1.6, G + .02)
        V, F = cdt([out, h])
        for t in F[inside(out, V[F].mean(1)) & ~inside(h, V[F].mean(1))]:
            q = [V[i] for i in t]
            K.face([f.p(a, b) for a, b in q], cw, uv=[cw.st(a, b + 1.53) for a, b in q])
        for a, b in zip(h, h[1:] + h[:1]):
            K.face([f.p(*a), f.p(*b), f.p(*b, -1.1), f.p(*a, -1.1)], P('slate'))
        K.face([f.p(a, b, -1.1) for a, b in h], P('ink'))
        ring = h[2:]
        o = offset_poly(h, .20)[2:]
        for i in range(len(ring) - 1):                         # 拱券石
            a, b, c, d = ring[i], ring[i + 1], o[i + 1], o[i]
            m = P('stone' if i % 2 else 'stone_l')
            K.face([f.p(*d, .05), f.p(*c, .05), f.p(*b, .05), f.p(*a, .05)][::-1], m)
            K.face([f.p(*d, 0), f.p(*c, 0), f.p(*c, .05), f.p(*d, .05)][::-1], m) if False else K.face([f.p(*d, .05), f.p(*d, 0), f.p(*c, 0), f.p(*c, .05)], m)
        f.box(-.5, 4.5, G - .01, COP, -.5, .06, W('trim'), .03, skip='b-')
        parapet(K, [(x0 - .25, y + s * .25), (x1 + .25, y + s * .25)])
        K.face([(x0, y + s * .01, WATER), (x1, y + s * .01, WATER), (x1, y + s * 1.2, WATER), (x0, y + s * 1.2, WATER)][::s], One('M_Water', 6.))


def parapet(K, pts, z=COP, h=.90, lan=()):
    """铁栏杆：给定折线"""
    seg = []
    for a, b in zip(pts[:-1], pts[1:]):
        n = max(1, int(round(math.dist(a, b) / 2.)))
        seg += [lerp(a, b, i / n) for i in range(n)]
    seg.append(pts[-1])
    rail_run(K, seg, z, h, lan)
    K.solids.append(('wall', pts, 0, z + 1.05, .12))


def rail_run(K, seg, z, h=.90, lan=(), side=1, zs=None):
    m, br = P('cafe_d'), P('brass')
    zz = lambda i: z if zs is None else zs[i]
    for i, p in enumerate(seg):
        q = seg[min(i + 1, len(seg) - 1)] if i < len(seg) - 1 else seg[i - 1]
        ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
        f = up(p[0], p[1], zz(i), ang)
        tall = i in lan
        K.box(f, -.032, .032, -.032, .032, 0, h + (.0 if not tall else .66), m, 0, 'c- c+')
        K.box(f, -.055, .055, -.055, .055, 0, .06, m, 0, 'c-')
        if not tall:
            K.lathe(f, [(.045, h), (.052, h + .035), (.03, h + .075), (0, h + .09)], 6, br)
        else:                                                  # 灯笼杆
            t = h + .66
            K.lathe(f, [(.045, t), (.04, t + .05), (0, t + .08)], 6, br)
            w = 1 if side > 0 else -1
            K.tube([f.p(0, 0, t - .16), f.p(0, w * .12, t - .03), f.p(0, w * .28, t - .02), f.p(0, w * .33, t - .08)], .011, 5, m, caps=False)
            c = f.p(0, w * .33, t - .08)
            lantern(K, *c, 'pinkl' if (i // 2) % 3 == 1 else 'paper')
        if i == len(seg) - 1:
            continue
        a, b = (p[0], p[1], zz(i)), (q[0], q[1], zz(i + 1))
        up_ = lambda v, d: (v[0], v[1], v[2] + d)
        K.bar(up_(a, h - .02), up_(b, h - .02), .06, .038, m, 0, 'a- a+')
        K.bar(up_(a, h - .16), up_(b, h - .16), .026, .026, m, 0, 'a- a+')
        K.bar(up_(a, .11), up_(b, .11), .034, .030, m, 0, 'a- a+')
        L = math.dist(a, b)
        k = max(2, int(round(L / .21)))
        for j in range(1, k):
            c = lerp(a, b, j / k)
            g = Frame(c, f.A, f.B, (0., 0., 1.))
            K.box(g, -.010, .010, -.010, .010, .11, h - .16, m, 0, 'c- c+')
            if j % 2 == 0:
                K.box(g, -.022, .022, -.012, .012, (.11 + h - .16) / 2 - .02, (.11 + h - .16) / 2 + .02, m, 0, 'c- c+') if False else None
    return


def railing(K, sd, ys):
    """压顶石上的铁栏杆，每隔两根立柱一盏灯笼"""
    gaps = GAP_W if sd < 0 else GAP_E
    k = 0
    for r in cut(ys, gaps):
        s0, s1 = arc_s(r[0]) + .08, arc_s(r[-1]) - .08
        n = max(1, int(round((s1 - s0) / 2.)))
        yy = [y_at(s0 + (s1 - s0) * i / n) for i in range(n + 1)]
        seg = [cp(y, sd * 2.24) for y in yy]
        lan = [i for i in range(1, n, 2)]
        rail_run(K, seg, COP, .90, lan, side=sd)
        K.solids.append(('wall', [cp(y, sd * 2.24) for y in r], 0, COP + .95, .14))
        for i in lan:
            k += 1
            if k % 2:
                p = cp(yy[i], sd * 1.92)
                K.lamp((p[0], p[1], COP + 1.2), '#FFCFA0' if k % 4 == 1 else '#FFC2CF', 5, 'lantern')


def steps_w(K):
    """西岸亲水台阶：从种植带往东下到水边"""
    y0, y1 = STEPS_W
    x0, n, t = 5.2, 7, .30
    m, w = W('trim'), W('canal')
    K.hold(6, 33.7)
    f = Frame((0, 0, 0))
    for i in range(n):                                         # 第 i 级踏面
        z = G - .15 * (i + 1)
        a, b = x0 + t * i, x0 + t * (i + 1)
        if i == n - 1:
            b = 8.15
        K.box(f, a, b + (0 if i == n - 1 else .02), y0, y1, z - (.15 if i < n - 1 else .62), z, m, .018, 'a- b- b+ c-', zr=(z - .15, z))
    K.box(f, 7.3, 8.13, y0 + .001, y1 - .001, BED - .03, G - .15 * n - .02, w, 0, 'a- c- c+', zr=(-1.53, .17))
    K.box(f, x0 - .16, x0, y0 - .0, y1 + .0, G - .16, G + .006, m, 0, 'c- a- b- b+')
    for y, s in ((y0, 1), (y1, -1)):                           # 两侧挡墙
        F = Fac(K, (7.3, y), (x0, y), 0.) if s > 0 else Fac(K, (x0, y), (7.3, y), 0.)
        F2 = lambda u: u
        out = rect(0, 2.1, -1.53, G + .02)
        K.face([F.p(a, b) for a, b in out], w, uv=[w.st(a, b + 1.53) for a, b in out])
        p = [(x0 - .1, y - s * .22), (7.42, y - s * .22), (7.42, y), (x0 - .1, y)]
        p = p if area2(p) > 0 else p[::-1]
        K.prism(Frame((0, 0, 0)), p, G - .02, COP, m, .02)
        seg = [(x0 + .1, y - s * .11), (6.3, y - s * .11), (7.3, y - s * .11)]
        rail_run(K, seg, COP, .90, [1] if s > 0 else [])
        K.solids.append(('wall', [(x0 - .05, y - s * .11), (7.36, y - s * .11)], -1.5, COP + .95, .2))
    K.solids.append(('ramp', [(x0, y0, G), (7.3, y0, G - .15 * n), (7.3, y1, G - .15 * n), (x0, y1, G)]))
    K.solids.append(('ramp', [(7.3, y0, G - .15 * n), (8.15, y0, G - .15 * n), (8.15, y1, G - .15 * n), (7.3, y1, G - .15 * n)]))
    K.solids.append(('wall', [(7.3, y0 - .05), (8.2, y0 - .05), (8.2, y1 + .05), (7.3, y1 + .05)], -1.5, G + .1, .1))
    K.hold()


def steps_e(K):
    """东岸亲水平台：一排宽台阶，可以坐着看水"""
    y0, y1 = STEPS_E
    xm = 9.3
    m, w = W('trim'), W('canal')
    n, t = 7, .30
    f = Frame((0, 0, 0))
    K.hold(12, -28)
    a0 = xm + 4.1
    for i in range(n):
        z = G - .15 * (i + 1)
        a, b = a0 - t * (i + 1), a0 - t * i
        if i == n - 1:
            a = xm + 1.15
        K.box(f, a - (0 if i == n - 1 else .02), b, y0, y1, z - .15, z, m, .018, 'a+ b- b+ c-' if i < n - 1 else 'a+ c-', zr=(z - .15, z))
    zb = G - .15 * n
    K.box(f, xm + 1.17, xm + 2.0, y0 + .02, y1 - .02, BED - .03, zb - .02, w, 0, 'a+ c- c+', zr=(-1.53, .17))
    K.box(f, a0, a0 + .16, y0, y1, G - .16, G + .006, m, 0, 'c- a+ b- b+')
    for y, s in ((y0, 1), (y1, -1)):
        F = Fac(K, (a0, y), (xm + 2., y), 0.) if s > 0 else Fac(K, (xm + 2., y), (a0, y), 0.)
        out = rect(0, 2.1, -1.53, G + .02)
        K.face([F.p(a, b) for a, b in out], w, uv=[w.st(a, b + 1.53) for a, b in out])
        p = [(xm + 1.9, y - s * .26), (a0 + .12, y - s * .26), (a0 + .12, y), (xm + 1.9, y)]
        p = p if area2(p) > 0 else p[::-1]
        K.prism(Frame((0, 0, 0)), p, G - .02, COP + .10, m, .02)
        K.box(up(a0 - .18, y - s * .13, COP + .10), -.19, .19, -.19, .19, 0, .34, m, .02, 'c-')   # 石墩上放一盆花
        K.lathe(up(a0 - .18, y - s * .13, COP + .44), [(.12, 0), (.20, .16), (.22, .24), (.18, .24)], 10, P('stone_l'))
        for d in (0, 60, 120):
            K.card((a0 - .18, y - s * .13, COP + .62), (math.cos(math.radians(d)) * .34, math.sin(math.radians(d)) * .34, 0), .42, leaf('rose'), g=(0, .25))
        K.solids.append(('wall', [(xm + 1.95, y - s * .13), (a0 + .1, y - s * .13)], -1.5, COP + .75, .24))
    K.solids.append(('ramp', [(xm + 2., y0, zb), (a0, y0, G), (a0, y1, G), (xm + 2., y1, zb)]))
    K.solids.append(('ramp', [(xm + 1.15, y0, zb), (xm + 2., y0, zb), (xm + 2., y1, zb), (xm + 1.15, y1, zb)]))
    K.solids.append(('wall', [(xm + 2., y0 - .05), (xm + 1.1, y0 - .05), (xm + 1.1, y1 + .05), (xm + 2., y1 + .05)], -1.5, G + .1, .1))
    K.hold()


# ------------------------------------------------------------------ 桥
def bridge(K, name):
    y, hw, x0, x1, rise = BRIDGES[name]
    c = xc(y)
    K.hold(c, y)
    N = 22 if name != 'center' else 18
    xs = sorted({x0, x1, c - 2., c + 2., *[x0 + (x1 - x0) * i / N for i in range(N + 1)]})
    top = lambda x: deck_z(name, x)
    asp = 1.86                                                 # 拱洞半跨
    crown = G + rise - .40
    spring = -.52

    def bot(x):
        d = abs(x - c)
        return spring + (crown - spring) * math.sqrt(max(0., 1 - (d / asp) ** 2)) if d < asp else (BED if d < 2.0 - 1e-6 else G - .03)
    stone = name != 'north'
    xs2 = sorted({*xs, *[c - asp * math.cos(t) for t in np.linspace(0, math.pi, 15)]})
    xs2 = [v for i, v in enumerate(xs2) if i == 0 or v - xs2[i - 1] > 1e-4]
    dk, sd_ = (W('trim') if name == 'south' else W('plank')) if name != 'center' else None, W('canal') if stone else P('maroon')
    nrm = lambda x: unit((-(top(x + .01) - top(x - .01)) / .02, 0., 1.))
    s = [0.]
    for a, b in zip(xs[:-1], xs[1:]):
        s.append(s[-1] + math.hypot(b - a, top(b) - top(a)))
    st = Ground('M_Pave', lambda x, v: pave_uv('street', CROSS - abs(v - y), x))
    in_ = .0 if name == 'center' else .16
    for i, (a, b) in enumerate(zip(xs[:-1], xs[1:])):          # 桥面
        ns = [nrm(a), nrm(b), nrm(b), nrm(a)]
        if name == 'center':
            for v0, v1 in ((y - hw, y), (y, y + hw)):
                K.face([(a, v0, top(a)), (b, v0, top(b)), (b, v1, top(b)), (a, v1, top(a))], st, ns)
        else:
            k = 5 if name == 'south' else 6
            for j in range(k):
                v0, v1 = y - hw + in_ + (2 * hw - 2 * in_) * j / k, y - hw + in_ + (2 * hw - 2 * in_) * (j + 1) / k
                if name == 'south':
                    uv = [dk.st(s[i] + j * 3.7, .0), dk.st(s[i + 1] + j * 3.7, .0), dk.st(s[i + 1] + j * 3.7, .55), dk.st(s[i] + j * 3.7, .55)]
                    K.face([(a, v0, top(a)), (b, v0, top(b)), (b, v1, top(b)), (a, v1, top(a))], dk, ns, uv)
    if name == 'north':                                        # 横铺木板，一块一块
        n = int((x1 - x0) / .30)
        w = W('plank')
        for i in range(n):
            a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n - .014
            z0, z1 = top(a) + .004, top(b) + .004
            v0, v1 = y - hw + .10, y + hw - .10
            sft = (i * 5.3) % 16
            K.face([(a, v0, z0), (b, v0, z1), (b, v1, z1), (a, v1, z0)], w, uv=[w.st(sft, .03 + .14 * (i % 4)), w.st(sft, .13 + .14 * (i % 4)), w.st(sft + 3, .13 + .14 * (i % 4)), w.st(sft + 3, .03 + .14 * (i % 4))])
            if i < n - 1:
                K.face([(b, v0, z1), (b, v0, z1 - .03), (b, v1, z1 - .03), (b, v1, z1)], P('walnut'))
                K.face([(b, v0, z1 - .03), (b + .014, v0, z1 - .03), (b + .014, v1, z1 - .03), (b, v1, z1 - .03)], P('walnut'))
    for sg in (-1, 1):                                         # 两侧面
        v = y + sg * hw
        for a, b in zip(xs2[:-1], xs2[1:]):
            m_ = (a + b) / 2
            z0a, z0b = (bot(a + 1e-5) if bot(m_) != G - .03 else G - .03), (bot(b - 1e-5) if bot(m_) != G - .03 else G - .03)
            if name == 'north':
                z0a, z0b = (max(z0a, top(a) - .34), max(z0b, top(b) - .34)) if abs(m_ - c) < 2.0 else (z0a, z0b)
            q = [(a, v, z0a), (b, v, z0b), (b, v, top(b) + .02), (a, v, top(a) + .02)]
            if q[2][2] - q[1][2] < .003 and q[3][2] - q[0][2] < .003:
                continue
            uv = [sd_.st(p[0], p[2] + 1.53) for p in q] if isinstance(sd_, Strip) else None
            K.face(q if sg < 0 else q[::-1], sd_, uv=(uv if sg < 0 else uv[::-1]) if uv else None)
        if stone:                                              # 拱券
            ts = np.linspace(0, math.pi, 12)
            P_ = [(c - asp * math.cos(t), spring + (crown - spring) * math.sin(t)) for t in ts]
            O_ = [(c - (asp + .24) * math.cos(t), spring + (crown - spring + .24) * math.sin(t)) for t in ts]
            for i in range(len(ts) - 1):
                mm = P('stone_l' if i % 2 else 'stone')
                e = .045 * sg
                q = [(P_[i][0], v + e, P_[i][1]), (P_[i + 1][0], v + e, P_[i + 1][1]), (O_[i + 1][0], v + e, O_[i + 1][1]), (O_[i][0], v + e, O_[i][1])]
                K.face(q if sg > 0 else q[::-1], mm) if newell(q)[1] * sg > 0 else K.face(q[::-1], mm)
                q = [(O_[i][0], v + e, O_[i][1]), (O_[i + 1][0], v + e, O_[i + 1][1]), (O_[i + 1][0], v, O_[i + 1][1]), (O_[i][0], v, O_[i][1])]
                K.face(q if newell(q)[2] > 0 else q[::-1], mm)
    for a, b in zip(xs2[:-1], xs2[1:]):                        # 拱腹
        if abs((a + b) / 2 - c) < asp:
            q = [(a, y - hw, bot(a)), (a, y + hw, bot(a)), (b, y + hw, bot(b)), (b, y - hw, bot(b))]
            if name == 'north':
                q = [(p[0], p[1], max(p[2], top(p[0]) - .34)) for p in q]
            K.face(q, W('canal') if stone else P('wood_d'), uv=[W('canal').st(p[1], (p[0] - c + 2) * .4) for p in q] if stone else None)
    for sg in (-1, 1):                                         # 拱脚到渠墙之间的短墩
        a = c + sg * asp
        q = [(a, y - hw, BED), (a, y + hw, BED), (a, y + hw, spring), (a, y - hw, spring)]
        K.face(q if newell(q)[0] * -sg > 0 else q[::-1], W('canal'))
    if name == 'south':
        bridge_south(K, y, hw, x0, x1, top, xs)
    elif name == 'north':
        bridge_north(K, y, hw, x0, x1, top, c)
    else:
        bridge_center(K, y, hw, x0, x1, top, c)
    for i, (a, b) in enumerate(zip(xs[:-1], xs[1:])):
        pass
    X = np.linspace(x0, x1, 11)
    for a, b in zip(X[:-1], X[1:]):
        K.solids.append(('ramp', [(a, y - hw, top(a)), (b, y - hw, top(b)), (b, y + hw, top(b)), (a, y + hw, top(a))]))
    K.hold()


def plate(K, x, y, z, pic, face, w=.42, h=.21):
    """桥名牌，face=(nx,ny)"""
    f = Fac(K, (x, y), (x - face[1] * 1e-0 if False else x - face[1], y + face[0]), 0.)
    f.box(-w / 2, w / 2, z - h / 2, z + h / 2, 0, .02, P('stone_l'), .006)
    K.quad_pic(f.p(-w / 2 + .015, z - h / 2 + .012, .024), f.p(w / 2 - .015, z - h / 2 + .012, .024), f.p(w / 2 - .015, z + h / 2 - .012, .024), f.p(-w / 2 + .015, z + h / 2 - .012, .024), sign(pic))


def bridge_south(K, y, hw, x0, x1, top, xs):
    """石桥：矮石栏、压顶、四根端柱"""
    m, cap = W('trim'), P('stone_l')
    for sg in (-1, 1):
        v0, v1 = y + sg * (hw - .20), y + sg * hw
        lo, hi = min(v0, v1), max(v0, v1)
        xx = [x for x in xs if x0 + .24 <= x <= x1 - .24]
        xx = [x0 + .24] + [x for x in xx if x - x0 - .24 > .1 and x1 - .24 - x > .1] + [x1 - .24]
        for a, b in zip(xx[:-1], xx[1:]):
            za, zb, H = top(a), top(b), .56
            for v, s in ((lo, -1), (hi, 1)):
                q = [(a, v, za - .02), (b, v, zb - .02), (b, v, zb + H), (a, v, za + H)]
                uv = [m.st(p[0], p[2] - (za if p[0] == a else zb) + .02) for p in q]
                K.face(q if s < 0 else q[::-1], m, uv=uv if s < 0 else uv[::-1])
            f0, f1 = lo - .035, hi + .035                      # 压顶
            for p, q_, zz in ((H, H + .10, 0),):
                A = [(a, f0, za + p), (b, f0, zb + p), (b, f0, zb + q_), (a, f0, za + q_)]
                K.face(A, cap)
                B = [(a, f1, za + p), (b, f1, zb + p), (b, f1, zb + q_), (a, f1, za + q_)]
                K.face(B[::-1], cap)
                K.face([(a, f0, za + q_), (b, f0, zb + q_), (b, f1, zb + q_), (a, f1, za + q_)], cap)
                K.face([(a, f0, za + p), (a, f1, za + p), (b, f1, zb + p), (b, f0, zb + p)], cap)
        for i, x in enumerate((x0 + .12, x1 - .12)):           # 端柱
            f = up(x, (lo + hi) / 2, top(x) - .02)
            K.box(f, -.17, .17, -.17, .17, 0, .92, m, .025, 'c-')
            K.box(f, -.21, .21, -.21, .21, .92, 1.0, cap, .02, '')
            K.lathe(f, [(.10, 1.0), (.08, 1.05), (.135, 1.13), (.15, 1.22), (.11, 1.31), (0, 1.36)], 10, cap)
            K.solids.append(('poly', [(x + .2 * a, (lo + hi) / 2 + .2 * b) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 0, G + 1.4))
            nx = -1 if i == 0 else 1
            plate(K, x + nx * .172, (lo + hi) / 2, top(x) + .62, 'pl_a', (nx, 0), .30, .15)
        K.solids.append(('wall', [(x0 + .1, (lo + hi) / 2), (x1 - .1, (lo + hi) / 2)], 0, G + 1.75, .22))


def bridge_north(K, y, hw, x0, x1, top, c):
    """木桥：深红栏杆、铜头柱"""
    m, br = P('maroon'), P('brass')
    n = 6
    X = [x0 + .16 + (x1 - x0 - .32) * i / n for i in range(n + 1)]
    for sg in (-1, 1):
        v = y + sg * (hw - .06)
        for i, x in enumerate(X):
            z = top(x)
            f = up(x, v, z)
            K.box(f, -.065, .065, -.065, .065, -.30, .98, m, .012, 'c- c+')
            K.lathe(f, [(.07, .97), (.078, 1.0), (.055, 1.05), (.085, 1.12), (.075, 1.19), (0, 1.30)], 8, br)
        K.solids.append(('wall', [(X[0], v), (X[-1], v)], 0, G + 1.75, .16))
        sub_ = [x0 + .16 + (x1 - x0 - .32) * i / (n * 2) for i in range(n * 2 + 1)]
        for a, b in zip(sub_[:-1], sub_[1:]):
            for h, w, t in ((.86, .095, .075), (.56, .05, .06), (.22, .05, .06)):
                K.bar((a, v, top(a) + h), (b, v, top(b) + h), w, t, m, 0, 'a- a+')
            K.bar((a, v, top(a) - .05), (b, v, top(b) - .05), .15, .20, P('walnut') if False else m, 0, 'a- a+')
        for i in range(n * 2):                                 # 小立杆
            x = (sub_[i] + sub_[i + 1]) / 2
            K.box(up(x, v, top(x)), -.022, .022, -.022, .022, .22, .56, m, 0, 'c- c+')
    for x in (c - 1.2, c, c + 1.2):                            # 横梁头
        for sg in (-1, 1):
            K.box(up(x, y + sg * hw, top(x)), -.07, .07, -.04 if sg > 0 else -.12, .12 if sg > 0 else .04, -.30, -.16, P('walnut'), .008, '')
    for sg in (-1, 1):
        plate(K, X[0] - .066, y + sg * (hw - .06), top(X[0]) + .70, 'pl_c', (-1, 0), .26, .13)
        plate(K, X[-1] + .066, y + sg * (hw - .06), top(X[-1]) + .70, 'pl_c', (1, 0), .26, .13)
    for sg in (-1, 1):                                         # 桥头垂藤架：两盏灯笼
        for x, d in ((X[0], 1), (X[-1], -1)):
            v = y + sg * (hw - .06)
            z = top(x)
            K.tube([(x, v, z + 1.24), (x, v, z + 1.75), (x + d * .10, v, z + 1.86), (x + d * .26, v, z + 1.84)], .014, 5, m, caps=False)
            lantern(K, x + d * .26, v, z + 1.84, 'pinkl')
    K.lamp((X[0], y, G + 1.6), '#FFC2CF', 5, 'lantern')
    K.lamp((X[-1], y, G + 1.6), '#FFC2CF', 5, 'lantern')


def bridge_center(K, y, hw, x0, x1, top, c):
    """横街石桥：石基座、花铁栏、四盏桥灯"""
    m, cap = W('trim'), P('stone_l')
    for sg in (-1, 1):
        v = y + sg * (hw + .16)
        n = 8
        X = [x0 + .3 + (x1 - x0 - .6) * i / n for i in range(n + 1)]
        for a, b in zip(X[:-1], X[1:]):                        # 石地栿
            za, zb = top(a), top(b)
            for w, s in ((v - .18, -1), (v + .18, 1)):
                q = [(a, w, za - .40), (b, w, zb - .40), (b, w, zb + .20), (a, w, za + .20)]
                K.face(q if s < 0 else q[::-1], m)
            K.face([(a, v - .18, za + .20), (b, v - .18, zb + .20), (b, v + .18, zb + .20), (a, v + .18, za + .20)], cap)
            K.face([(a, v - .18, za - .40), (a, v + .18, za - .40), (b, v + .18, zb - .40), (b, v - .18, zb - .40)], m)
        rail_run(K, [(x, v) for x in X], 0, .82, zs=[top(x) + .20 for x in X])
        for a, b in zip(X[:-1], X[1:]):                        # 栏心的樱花徽
            x = (a + b) / 2
            for s in (-1, 1):
                F = Frame((x, v + s * .014, top(x) + .20 + .385), (float(-s), 0., 0.), (0., 0., 1.), (0., float(s), 0.))
                for j in range(5):
                    t = math.pi / 2 + j * math.tau / 5
                    p = [(.0, .0), (.055, .035), (.095, .018), (.082, .0), (.095, -.018), (.055, -.035)]
                    q = [(math.cos(t) * a_ - math.sin(t) * b_, math.sin(t) * a_ + math.cos(t) * b_) for a_, b_ in p]
                    K.face([F.p(*q[0]), F.p(*q[5]), F.p(*q[4]), F.p(*q[3]), F.p(*q[2]), F.p(*q[1])], P('pink_d'))
        for i, x in enumerate((x0 + .08, x1 - .08)):           # 灯柱
            z = top(x)
            f = up(x, v, z - .02)
            K.box(f, -.24, .24, -.24, .24, 0, .78, m, .025, 'c-')
            K.box(f, -.28, .28, -.28, .28, .78, .88, cap, .02, '')
            g = P('cafe_d')
            K.lathe(f, [(.13, .88), (.13, .96), (.06, 1.06), (.045, 1.2), (.04, 2.35), (.07, 2.40), (.05, 2.46)], 8, g)
            K.lathe(f, [(.055, 2.44), (.16, 2.52), (.20, 2.66), (.16, 2.80), (.05, 2.87)], 10, lampic('glass'), uvw=(lampic('glass'), 1))
            K.lathe(f, [(.075, 2.86), (.05, 2.93), (0, 3.0)], 8, g)
            for sx in (-1, 1):                                 # 小灯笼臂
                K.tube([f.p(0, 0, 2.14), f.p(sx * .16, 0, 2.24), f.p(sx * .34, 0, 2.20)], .012, 5, g, caps=False)
                lantern(K, *f.p(sx * .34, 0, 2.20), 'paper' if sx > 0 else 'pinkl')
            K.lamp((x, v, z + 2.6), '#FFE2B4', 8, 'lantern')
            nx = -1 if i == 0 else 1
            plate(K, x + nx * .242, v, z + .44, 'pl_b', (nx, 0), .40, .20)
            K.solids.append(('poly', [(x + .28 * a, v + .28 * b) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 0, G + 2.6))
        K.solids.append(('wall', [(x0, v), (x1, v)], -1.5, G + 1.55, .34))
