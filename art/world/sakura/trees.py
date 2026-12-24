"""预览用的公共花木替身：樱花三种加小苗、绿树两种、圆灌木。只在 preview 图里出现，不进产物。
尺寸和花团画法照公共花木那一件的成品做（冠径、高度、干色、暗面色都对过），这样预览里看到的花拱和接进游戏后是一回事。"""
import random
from kit import *
from plan import *

SPEC = {                                                       # 高、冠半径、分叉高、冠底高、冠最宽处的位置、花团数、歪度
    'sakura_a': (7.0, 3.40, 2.15, 2.55, .40, 25, .30),
    'sakura_b': (6.2, 3.42, 1.65, 2.25, .38, 25, .52),
    'sakura_c': (7.5, 3.10, 2.45, 2.80, .42, 26, .16),
    'sakura_young': (4.0, 1.36, 1.50, 1.70, .42, 9, .06),
    'tree_green_a': (7.0, 2.92, 2.30, 2.50, .42, 24, .12),
    'tree_green_b': (7.0, 2.80, 2.10, 2.60, .50, 22, .08),
}


def fib(n, z1=1., z0=-1.):
    """球面上均匀的 n 个方向，z 从 z1 到 z0"""
    for i in range(n):
        z = z1 + (z0 - z1) * (i + .5) / n
        q = math.sqrt(max(0., 1 - z * z))
        yield (q * math.cos(i * 2.399963), q * math.sin(i * 2.399963), z)


def around(d):
    x = unit(cross((0, 0, 1), d)) if abs(d[2]) < .97 else (1., 0., 0.)
    return x, cross(d, x)


def puff(K, r, c, b, pics, soft, n, half=(.34, .47), sq=.86, low=.86, only=None, clear=None):
    """一个花团：里面一层实心的垫底，外面贴一圈花簇片。soft(p, d) 给柔和的球形法线"""
    core = leaf(pics[0])
    nu, nv = 8, 5
    g = lambda i, j: (math.sin(math.pi * j / nv) * math.cos(math.tau * (i + .5 * (j % 2)) / nu), math.sin(math.pi * j / nv) * math.sin(math.tau * (i + .5 * (j % 2)) / nu), math.cos(math.pi * j / nv))
    at = lambda d, k: (c[0] + d[0] * b * k, c[1] + d[1] * b * k, c[2] + d[2] * b * k * sq)
    for j in range(nv):
        for i in range(nu):
            D = [g(i, j + 1), g(i + 1, j + 1), g(i + 1, j), g(i, j)]
            p = [at(d, .74) for d in D]
            if clear and any(clear(q, .10) for q in p + [lerp(p[0], p[2], .5)]):
                continue
            K.r = .84 + .08 * D[2][2]
            h, v = r.uniform(.14, .42), r.uniform(.20, .38)
            K.face(p, core, [soft(q, d) for q, d in zip(p, D)], core.quad(h, v, h + .44, v + .42))
    for d in fib(n):
        if only and dot(d, only) < -.35:
            continue
        d = unit(add(d, (r.uniform(-.16, .16), r.uniform(-.16, .16), r.uniform(-.16, .16))))
        p = at(d, r.uniform(.78, 1.02))
        t = unit(add(d, (r.uniform(-.75, .75), r.uniform(-.75, .75), r.uniform(-.6, .6))))
        x, y = around(t)
        a, s = r.uniform(-.7, .7), b * r.uniform(*half)
        if clear and clear(p, s * .8):
            continue
        u, v = add(mul(x, math.cos(a) * s), mul(y, math.sin(a) * s)), add(mul(x, -math.sin(a) * s), mul(y, math.cos(a) * s))
        K.r = low + (1 - low) * min(1., max(0., .62 + d[2] * .75))
        nn = soft(p, d)
        K.face([sub(sub(p, u), v), sub(add(p, u), v), add(add(p, u), v), add(sub(p, u), v)], leaf(r.choice(pics)), [nn] * 4)
    K.r = -1.


def limb(K, a, b, r0, r1, m, sag=.0, n=7, r=None):
    """一段弯枝：先往外再往上，带点扭"""
    w = (r.uniform(-.12, .12), r.uniform(-.12, .12)) if r else (0, 0)
    L = math.dist(a, b)
    p = [a, (a[0] + (b[0] - a[0]) * .36 + w[0] * L, a[1] + (b[1] - a[1]) * .36 + w[1] * L, a[2] + (b[2] - a[2]) * (.30 + sag)), (a[0] + (b[0] - a[0]) * .72 - w[0] * L * .6, a[1] + (b[1] - a[1]) * .72 - w[1] * L * .6, a[2] + (b[2] - a[2]) * (.70 + sag)), b]
    from street import smooth3
    q = smooth3(p, 3)
    K.tube(q, r0, n, m, caps=False, r1=r1)
    return q


def tree(name, seed):
    """整棵树：先摆花团，再让枝条长过去，最后铺花簇"""
    H, R, hf, zb, mid, np_, lean = SPEC[name]
    r = random.Random(seed)
    K = Sink()
    pink = name.startswith('sakura')
    pics = ['clus_a', 'clus_b', 'clus_c'] if pink else ['bush_a', 'bush_b'] if name.endswith('_a') else ['bush_b', 'bush_a']
    bark = P('bark' if pink else 'wood_d')
    k = R / 3.4
    la = r.uniform(0, math.tau)
    off = lambda f: (math.cos(la) * lean * math.sin(f * 2.2), math.sin(la) * lean * math.sin(f * 2.2))
    tr = [(*off(f), hf * f) for f in (0, .2, .4, .6, .8, 1.)]
    r0 = .27 * k ** .6
    K.tube(tr, r0, 12, bark, r1=r0 * .72, caps=False)
    for i in range(6):                                         # 根张开
        a = la + i * math.tau / 6 + r.uniform(-.2, .2)
        q = r.uniform(1.55, 1.95) * r0
        K.tube([(math.cos(a) * r0 * .55, math.sin(a) * r0 * .55, .46 * k), (math.cos(a) * r0 * .95, math.sin(a) * r0 * .95, .17 * k), (math.cos(a) * q, math.sin(a) * q, -.04)], r0 * .40, 6, bark, caps=False, r1=r0 * .22)
    if pink:                                                   # 樱树皮的横纹
        for i in range(int(34 * k)):
            f, a = r.uniform(.12, .96), r.uniform(0, math.tau)
            z, q, w = hf * f, r0 * (1 - .28 * f) + .004, r.uniform(.12, .36)
            K.r = .88
            K.face([(off(f)[0] + math.cos(a + s * w) * q, off(f)[1] + math.sin(a + s * w) * q, z + h) for s, h in ((-1, 0), (1, 0), (1, .022), (-1, .022))], P('bark_l'))
            K.r = -1.
    top = tr[-1]
    zc = zb + (H - zb) * mid
    C = (off(1.)[0] * .5, off(1.)[1] * .5, zc)
    hu, hl = H - zc, zc - zb

    def soft(p, d):
        q = ((p[0] - C[0]) / R, (p[1] - C[1]) / R, (p[2] - C[2]) / (hu if p[2] > zc else hl))
        return unit((d[0] * .55 + q[0] * .75, d[1] * .55 + q[1] * .75, d[2] * .65 + q[2] * .75 + .10))
    P_ = []
    n_out = np_ - max(3, np_ // 5)
    for i, d in enumerate(fib(n_out, .97, -.66)):
        b = R * r.uniform(.29, .37) * (.9 if d[2] < -.2 else 1.)
        d = unit(add(d, (r.uniform(-.12, .12), r.uniform(-.12, .12), r.uniform(-.08, .08))))
        c = (C[0] + d[0] * (R - b * .98), C[1] + d[1] * (R - b * .98), zc + d[2] * ((hu if d[2] > 0 else hl * 1.12) - b * .80))
        P_.append((c, b, d))
    for i in range(np_ - n_out):                               # 里面垫几团
        a = i * 2.4 + la
        P_.append(((C[0] + math.cos(a) * R * .30, C[1] + math.sin(a) * R * .30, zc + hu * r.uniform(.0, .35)), R * .40, None))
    limbs = []
    low = sorted([q for q in P_ if q[2] is not None and q[2][2] < .30], key=lambda q: math.atan2(q[2][1], q[2][0]))
    nl = 4 if not name.endswith('young') else 3
    for i in range(nl):                                        # 主枝
        c, b, d = low[int(len(low) * (i + .5) / nl)]
        e = (c[0] - (c[0] - top[0]) * .10, c[1] - (c[1] - top[1]) * .10, c[2] + b * .05)
        limbs.append(limb(K, (top[0], top[1], top[2] - .10), e, r0 * .50, r0 * .07, bark, .02, 8, r))
    limbs.append(limb(K, (top[0], top[1], top[2] - .10), (C[0], C[1], zc + hu * .45), r0 * .58, r0 * .12, bark, .0, 8, r))
    for c, b, d in P_:                                         # 小枝接到每个花团
        if d is None:
            continue
        L = min(limbs, key=lambda q: min(math.dist(v, c) for v in q[2:]))
        s = min(L[2:], key=lambda v: math.dist(v, c))
        if math.dist(s, c) > b * .5:
            limb(K, s, (c[0], c[1], c[2] - b * .1), r0 * .19, r0 * .07, bark, .06, 5, r)
    air = [(v, i / (len(q) - 1)) for q in limbs for i, v in enumerate(q) if i / (len(q) - 1) < .80]

    def clear(p, s):
        """粗枝下方留空档：仰视时枝条一直看得到变细，才像长在花里"""
        return any(p[2] < v[2] + .10 and math.dist(p, v) < s + .30 * k * (1.1 - t) for v, t in air)
    for c, b, d in P_:
        puff(K, r, c, b, pics, soft, 74 if pink else 58, only=d, clear=clear)
    for q in limbs:                                            # 枝条钻进花里的一段，前后穿插几簇，不然像锯断的
        for j in range(int(len(q) * .72), len(q)):
            for _ in range(4):
                d = unit((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, .5)))
                s = R * r.uniform(.075, .125)
                p = add(q[j], mul(d, s * r.uniform(.45, 1.1)))
                x, y = around(unit(add(d, (r.uniform(-.7, .7), r.uniform(-.7, .7), r.uniform(-.7, .7)))))
                a = r.uniform(0, math.tau)
                u, v = add(mul(x, math.cos(a) * s), mul(y, math.sin(a) * s)), add(mul(x, -math.sin(a) * s), mul(y, math.cos(a) * s))
                K.r = r.uniform(.86, .96)
                K.face([sub(sub(p, u), v), sub(add(p, u), v), add(add(p, u), v), add(sub(p, u), v)], leaf(r.choice(pics)), [soft(p, d)] * 4)
    K.r = -1.
    if pink:                                                   # 冠底外沿垂下的花枝
        for i in range(12 if not name.endswith('young') else 5):
            c, b, d = r.choice(low)
            a = math.atan2(d[1], d[0]) + r.uniform(-.8, .8)
            w = R * r.uniform(.26, .36)
            h = w * .5
            p = (c[0] + math.cos(a) * b * .35, c[1] + math.sin(a) * b * .35, c[2] - b * r.uniform(.55, .95) - h * .4)
            e = (math.cos(a) * w, math.sin(a) * w, -.04)
            nn = soft(add(p, e), unit((math.cos(a), math.sin(a), -.2)))
            K.r = r.uniform(.90, 1.)
            K.face([p, add(p, e), add(add(p, e), (0, 0, h)), add(p, (0, 0, h))], leaf('bough'), [nn] * 4)
            K.r = -1.
    return K


def bush(K, x=0., y=0., R=.5, H=.8, seed=1):
    """圆灌木 1×1×0.8，点缀杜鹃"""
    r = random.Random(seed)
    C = (x, y, H * .42)
    soft = lambda p, d: unit((d[0], d[1], d[2] * .8 + .35))
    for a, q, z, b in ((0, 0, .42, .36), (.4, .17, .36, .28), (2.5, .18, .34, .28), (4.6, .17, .37, .28)):
        puff(K, r, (x + math.cos(a) * q, y + math.sin(a) * q, z), b, ['bush_a', 'bush_b', 'azal'], soft, 24, (.50, .66), .95, .78)
