"""剧情里递到手里的九件小东西：建模，贴图块就画在用它的那件旁边。四块投影屏的画面在 screens.py。

坐标照参照那套：z 朝上、正面朝 -y，进 Unity 是 (-x, z, -y)。原点就是手捏、手托的地方，不要挪。
"""
from parts import *
from PIL import Image
from scipy.spatial import ConvexHull
import paint
from paint import art, mix, shift

rng = np.random.default_rng
KNOT, FLOAT = {}, {}          # 验收时放行的：故意自交的、故意悬空的

# 只留用得到的颜色，格子改窄，一张 1024 才放得下
KEEP = '''white cream paper ivory grey1 grey2 ink black red crimson blue sky ice leaf forest lime yellow butter amber caramel brown chestnut tan sand crust wood
 steel iron darksteel'''.split()
paint.PAL = {k: paint.PAL[k] for k in KEEP} | dict(clay=('#D0A05F', 'W'), glaze=('#6E402D', 'W'), oldbrass=paint.PAL['oldbrass'])          # 新颜色加在最后，前面的格子不挪位
for n in set(paint.REG) - {'_palette', 'rope_red'}:
    del paint.REG[n]
paint.CW, paint.CN = 24, 40
paint.REG['_palette'].update(w=24 * 40, h=64 * 2)


def hold(at, turn, grip, *fingers, boy=None):
    """右手的拿法，在三个人手里试出来的。fingers 照 Grip 的次序；boy 是手大一号的男学生用的 at。"""
    d = dict(hand='R', at=list(at), turn=list(turn), grip=grip, fingers=list(fingers))
    return d | (dict(at_boy=list(boy)) if boy else {})


def lay(at, turn, boy):
    """平放在摊开的手掌上，手型用游戏里递东西那个动作的（Give）。"""
    return hold(at, turn, 'OPEN', .04, .10, .18, .28, .05, .1, .28, boy=boy)


def around(p, tag, k):
    """一圈的贴图重复 k 次，隔一次翻个面，接缝就对得上。"""
    for i, t in enumerate(p.T):
        if t == tag:
            u = p.UV[i]
            b = math.floor(sum(a for a, _ in u) / len(u) * k)
            q = lambda a: min(max(a * k - b, 0), 1)
            p.UV[i] = [(1 - q(a) if b % 2 else q(a), v) for a, v in u]
    return p


# ---------------------------------------------------------------- 一袋米

@art('grains', 256, 256, 'paint', gloss=.3)
def _(c):       # 生米：细长的一粒粒，底下那层暗一点
    c.rect(0, 0, 256, 256, '#DAD0D6')
    q = rng(12)
    e = circle(1, 10)
    for n, tone in ((560, ('#EBE3E4', '#E2D9DE')), (640, ('#FFFDF6', '#FFFFFF', '#FBF4EA'))):
        for _ in range(n):
            o, t, L = q.uniform(-4, 260, 2), q.uniform(0, 180), q.uniform(4.8, 6.4)
            P = e * [L, 2.3] @ rotm('z', t)[:2, :2]
            c.poly(o + P * 1.06 + [.8, 1.3], '#C3B7C6').poly(o + P, tone[q.integers(len(tone))])


@art('ear', 176, 176)
def _(c):       # 袋子上的小标签：一穗稻子
    c.rect(0, 0, 176, 176, '#FFF6DF').rect(7, 7, 169, 169, None, '#7DB35B', 5, r=13)
    c.brush([(76, 158), (62, 122), (34, 92), (22, 58)], '#79B553', 9, 3).brush([(80, 158), (96, 128), (132, 112), (150, 118)], '#8CC563', 9, 3)
    S = catmull([(78, 160), (76, 118), (80, 78), (98, 44), (126, 36), (142, 56)], 12, False)
    c.line(S, '#A9833A', 4)
    n = len(S)
    for i in range(13):
        k = int(n * (.40 + .59 * i / 12))
        d = unit(S[min(k + 1, n - 1)] - S[k - 1])
        for s in (-1, 1):
            t = math.atan2(d[1], d[0]) + s * .52
            u, v = np.array([math.cos(t), math.sin(t)]), np.array([-math.sin(t), math.cos(t)])
            o = S[k] + u * 9
            for r, w, col in ((11.6, 6.4, '#C98A24'), (9.6, 4.6, '#F5BE45')):
                c.poly([o + u * r * math.cos(a) + v * w * math.sin(a) for a in np.linspace(0, TAU, 17)[:-1]], col)
            c.line([o - u * 3 - v * 1.4, o + u * 4 - v * 1.4], '#FFE59A', 1.8)


def clip_peg():
    """晾衣夹，竖着，夹口朝下。原点在弹簧轴心，两片夹在 y 的两边。"""
    g = Grp()
    P = [(-.0046, -.0262), (-.0052, -.0245), (-.0050, -.0100), (-.0030, -.0020), (-.0032, .0040), (-.0072, .0335), (-.0100, .0345)]
    P += [(-.0112, .0325), (-.0104, .0300), (-.0112, .0278), (-.0102, .0252), (-.0109, .0230), (-.0099, .0204), (-.0104, .0182), (-.0092, .0150), (-.0076, .0040), (-.0082, -.0090), (-.0078, -.0225), (-.0066, -.0262)]
    a = extx([(-y, z) for y, z in P], .0128, .0009, 1, ang=50).col(C('blue!', .25, .95, lift=.3))
    g += a + a.c().sc(1, -1, 1)
    w = [(0, -.0076), (.0034, -.0076)] + [(r, x) for x in np.linspace(-.0062, .0062, 6) for r in (.0034, .0028)][:-1] + [(.0034, .0076), (0, .0076)]
    g += lathe(w, 9, 30).ry(90).col(M('steel'))
    for s in (-1, 1):
        g += tube([(-.0074, 0, -.0006), (-.0074, s * .0066, -.0080), (-.0066, s * .0088, -.0118), (.0066, s * .0088, -.0118), (.0074, s * .0066, -.0080), (.0074, 0, -.0006)], .0009, 5).col(M('steel'))
    return g


@item('rice_bag', '一袋米', 'none', yaw=22, pitch=12, frac=.86,
      hold=hold((0, .019, .010), (-90, 180, 0), 'OPEN', .04, .05, .03, .02, .01, .35, .35, boy=(-.003, .025, .008)),
      palm=lay((-.0099, .0148, .0213), (-79, -26, 173), (-.0101, .0265, .0213)))
def _():
    z0 = -.012          # 袋底；原点在托着的手心里
    K = np.array([(0, .047, .0215), (.003, .0540, .0275), (.012, .0588, .0320), (.030, .0600, .0336), (.055, .0598, .0330), (.076, .0594, .0290), (.092, .0588, .0215), (.104, .0582, .0130), (.114, .0578, .0062), (.121, .0576, .0036)]).T
    N = 30
    T = (np.arange(N) + .5) / N * TAU

    def film(t, h, o=0.):
        """袋子表面上角度 t（-90 度是正面）、离底 h 的点，o 是往外多少。越靠袋口越扁、褶子越深。"""
        a, b = (np.interp(h, K[0], q) for q in K[1:])
        x, y = (np.sign(q) * np.abs(q) ** .72 for q in (np.cos(t), np.sin(t)))
        r = np.clip((h - .080) / .030, 0, 1) * (.11 * np.sin(7 * t + .6) + .08 * np.sin(12 * t))
        return (a + o) * x, (b + o) * y * (1 + r), h + z0 + 0 * t
    ring = lambda h, o=0., k=1.: np.stack(film(T, h, o), 1) * [k, k, 1]
    g = Grp()
    # 里面的米
    p = skin([ring(h, -.0016) + [0, 0, .0010 * (h == 0)] for h in K[0][:6]] + [ring(.086, -.0024), ring(.0895, -.0024, .72), ring(.0905, -.0024, .36)], None, 'side', 'top', ang=60)
    p.retag(lambda c, n, t: 'top' if abs(n[2]) > .6 else 'left' if n[0] < -.75 else 'right' if n[0] > .75 else 'front' if n[1] < 0 else 'back')
    for t, ax in (('front', ((1, 0, 0), (0, 0, 1))), ('back', ((-1, 0, 0), (0, 0, 1))), ('left', ((0, -1, 0), (0, 0, 1))), ('right', ((0, 1, 0), (0, 0, 1))), ('top', ((1, 0, 0), (0, 1, 0)))):
        planar(p, [t], ax, rect=(-.061, -.013, .061, .109) if t != 'top' else (-.061, -.061, .061, .061))
    g += p.col(X('grains', mat='M_Ht_Paper')).opt(lg='bag')
    g += skin([ring(h) for h in K[0]], None, 'side', 'side', ang=50).col('M_Ht_GlassFilm')
    # 透明的东西靠这几样看出轮廓：两侧压的封边、正面两道反光
    for s in (0, PI):
        def seam(u, v, s=s):
            x, y, z = film(s, .006 + .112 * v)
            return x + math.cos(s) * (.0032 * u - .0006), .0012 * np.sin(v * 17), z
        g += sheet(seam, 1, 7, .0009).col(C('ice', .75, .95), edge=C('white', .9, by='k'))
    for t0, w, h0, h1 in ((-128, 3.2, .026, .088), (-50, 1.6, .058, .092), (-112, 1.0, .098, .119), (-76, .9, .101, .119), (-57, 1.0, .096, .119)):          # 后三道是袋口攒出来的褶子
        g += sheet(lambda u, v: film(np.radians(t0 + (u - .5) * 2 * w * np.sin(np.clip(v, .05, .95) * PI) ** .5), h0 + (h1 - h0) * v, .0006), 1, 5, .0005).col(C('white', .95, by='k')).opt(lg='bag')
    # 标签贴在正面，跟着米袋的弧度
    w, h0, h1 = .046, .022, .068
    v0 = np.array([0, .03, .09, .2, .4, .6, .8, .91, .97, 1])

    def tag(u, v):
        h = np.interp(v, np.linspace(0, 1, len(v0)), v0)
        d = np.minimum(h, 1 - h) * (h1 - h0)
        x = (u - .5) * (w - 2 * .0042 * (1 - np.sqrt(np.clip(1 - (1 - np.minimum(d / .0042, 1)) ** 2, 0, 1))))
        h = h0 + (h1 - h0) * h
        a, b = (np.interp(h, K[0], q) for q in K[1:])
        return x, -(b + .0009) * (1 - np.abs(x / a) ** (2 / .72)) ** .36, h + z0
    p = sheet(tag, 6, len(v0) - 1, .0006)
    planar(p, ['front'], ((1, 0, 0), (0, 0, 1)), rect=(-w / 2, h0 + z0, w / 2, h1 + z0))
    g += p.col(X('ear'), back=C('cream', .5, by='k'), edge=C('cream', .9, by='k'))
    # 封口往前卷了两道，叠起来就不透了
    a = np.radians(-84 + np.linspace(0, 1, 19) * 590)
    r = np.linspace(1, .34, 19)
    v1 = np.linspace(0, 1, 19)
    zc = z0 + .1275
    g += sheet(lambda u, v: ((u - .5) * (.1166 - .0030 * v), np.interp(v, v1, np.cos(a) * r * .0047), zc + np.interp(v, v1, np.sin(a) * r * .0088) + .0007 * np.sin(u * 5)), 4, 18, .0008, ang=60).col(C('ice', .35, 1), edge=C('white', .9, by='k')).opt(ao=.6)
    return g + clip_peg().ry(6).mv(.0100, 0, z0 + .1385)


# ---------------------------------------------------------------- 一口白饭

def oval(n):          # 一粒米的轮廓：两头圆，腰身直一点
    e = circle(1, n)
    return np.sign(e) * np.abs(e) ** [.74, .92]


@art('rice_cooked', 160, 160, 'paint', gloss=.3)
def _(c):       # 煮好的白饭，上下两格各是一粒的俯视，外面一圈是暖灰的缝
    e = oval(40)
    c.rect(0, 0, 160, 160, '#DDD0C6')
    for y, tone in ((40, '#FFFCF4'), (120, '#FFF8EC')):
        o = np.array([80, y])
        for L, w, d, col in ((76, 37, .8, '#C2B2A7'), (73.4, 34.6, 0, mix(tone, '#DCCDC0', .5)), (70.6, 31.8, -1.6, tone)):
            c.poly(o + e * [L, w] + [d * .5, d], col)
        c.line([o + [-34, -14], o + [10, -15]], '#FFFFFF', 4)


ONE = [(0, 0, 1, .5), (0, .5, 1, 1)]          # 上面那两格


def kernel(L, w, h, k):
    """一整粒米，躺着，长的一头朝 x：四圈五边形，两头收圆。贴图只取描的那圈线里面。"""
    V = np.array([(x, r * math.cos(t), r * math.sin(t)) for j, (x, r) in enumerate(((.5, .46), (.31, .96), (-.31, .96), (-.5, .46))) for t in np.arange(5) * TAU / 5 + j % 2 * PI / 5])
    F = [tuple(map(int, f if np.linalg.det(V[f]) > 0 else f[::-1])) for f in ConvexHull(V).simplices]
    uv = .5 + V[:, :2] * [.76, .33]
    return Part(V * [L, w, h], F, None, [[tuple(uv[i]) for i in f] for f in F], 180).col(X('rice_cooked', ONE[k], mat='M_Ht_Rice'))


@item('rice_bite', '一口白饭', 'none', yaw=-52, pitch=22, frac=.80, soft=True,
      hold=hold((-.0397, .1087, .1027), (35.9, -11.3, 95.1), 'PEN', .53, .38, .5, .72, .5, .9, 0, boy=(-.0397, .1087, .1027)) |
      dict(other=dict(hand='L', at=[.0253, -.0085, .0454], turn=[-44.1, 118.3, 160.3], grip='PINCH', fingers=[.393, .327, .368, .435, .42, .801, 0])))
def _():
    """整个面分成 90 格，每格鼓成一粒米，外面再散六粒整的。筷子从 +x 那头伸过来，尖在上下两面各压出一道沟。

    hold 是夹在筷子尖上的位置，照动作里的那双（.66 倍）量的；筷子没给男生另写 at，所以 boy 和 at 一样。other 是左手拇指食指捏着。"""
    q, n = rng(40), 90
    lumps = [(q.normal(0, 1, 3) * 1.5, q.uniform(0, TAU), .08) for _ in range(5)]

    def body(d):          # 从中心朝 d 走，到饭团的面
        P = d * (1 / np.sqrt((d / [.0132, .0112, .0122]) ** 2 @ [1, 1, 1]) * (1 + sum(a * np.sin(d @ k + p) for k, p, a in lumps)))[:, None]
        x, y, z = P.T
        lim = .0077 + .0002 * np.sign(z) + .9 * np.maximum(np.abs(y) - .0012, 0) + 1.2 * np.maximum(-.0050 - x, 0)          # 筷子压出的沟；上下差一点，补散粒带偏的中心，两面才陷得一样深
        return np.stack([x, y, np.sign(z) * -.0004 * np.log(np.exp(-np.abs(z) / .0004) + np.exp(-lim / .0004))], 1)
    i = np.arange(12000) + .5
    z, t = 1 - i / 6000, i * PI * (3 - math.sqrt(5))
    D = np.stack([np.sqrt(1 - z * z) * np.cos(t), np.sqrt(1 - z * z) * np.sin(t), z], 1)
    S, H = body(D), ConvexHull(D).simplices
    # 一粒米是一小段线（中点 c、方向 e），面上的点归最近的那段；再按分到的那片挪正，来回几次就匀了
    c = S[(np.arange(n) + .5).astype(int) * (12000 // n)]
    e = unit(np.cross(c, q.normal(0, 1, (n, 3))))
    for _ in range(14):
        own = np.min([np.linalg.norm(S[:, None] - c - e * k, axis=2) for k in (-.0018, -.0009, 0, .0009, .0018)], 0).argmin(1)
        for j in range(n):
            P = S[own == j]
            c[j] = P.mean(0)
            v = np.linalg.eigh(np.cov((P - c[j]).T))[1][:, 2]
            e[j] = unit(e[j] * .5 + v * np.sign(v @ e[j]))
    L = own[H]
    three = (L[:, 0] != L[:, 1]) & (L[:, 1] != L[:, 2]) & (L[:, 0] != L[:, 2])
    J, JL = S[H[three]].mean(1), L[three]          # 三粒碰头的点，和是哪三粒
    if len(J) != 2 * n - 4:
        raise ValueError('有的米粒分成了两片，换个种子')
    g = Grp()
    for j in range(n):          # 一圈碰头的点往里收成缝，中间立一个点鼓起来；贴图是一粒的俯视
        o, P = c[j], S[own == j]
        up = unit(np.linalg.eigh(np.cov((P - o).T))[1][:, 0])
        up = up if up @ o > 0 else -up
        x = unit(e[j] - up * (e[j] @ up))
        R = np.stack([x, np.cross(up, x)], 1)
        V = J[(JL == j).any(1)]
        V = V[np.argsort(np.arctan2(*((V - o) @ R).T[::-1]))]
        V = V - unit(V) * .0003
        Q = (V - o) @ R
        lo, hi = Q.min(0), Q.max(0)
        mid, half, m = (lo + hi) / 2, (hi - lo) / 2, len(V)
        flat = abs(o[1]) < .0030 and o[0] > -.0060 or q.random() < .15          # 压在筷子底下的不鼓，别的也留几粒平的
        V = V if flat else np.vstack([V, (o + R @ mid) * (1 + q.uniform(.0005, .0009) / np.linalg.norm(o))])
        F = [tuple(range(m))] if flat else [(i, (i + 1) % m, m) for i in range(m)]
        uv = np.clip(((V - o) @ R - mid) / half / 2 + .5, 0, 1)
        N = np.vstack([.35 * up + .65 * unit(Q - mid) @ R.T, np.tile(up, (len(V) - m, 1))])
        g.append(Part(V, F, None, [[tuple(uv[i]) for i in f] for f in F], 180).col(X('rice_cooked', ONE[j % 2], mat='M_Ht_Rice')).opt(N=unit(unit(N) + .6 * unit(V)), ao=.3, lg='rice'))
    far = []
    for i in range(6):          # 散在外面的整粒，互相离远点，不挡筷子：前五粒翘着，最后一粒搭在别的上面
        best, tilt = (0,), q.uniform(.45, .75) if i < 5 else q.uniform(.05, .25)
        for d in unit(q.normal(0, 1, (90, 3))):
            o = body(d[None])[0]
            x = unit(np.cross(d, q.normal(0, 1, 3)))
            x, z = x * math.cos(tilt) + d * math.sin(tilt), d * math.cos(tilt) - x * math.sin(tilt)
            o = o + z * .0009 + x * .0065 * (.22 if i < 5 else 0)
            P = o + x * np.linspace(-.5, .5, 7)[:, None] * .0065
            m = min([1.] + [np.linalg.norm(o - f) for f in far])
            if m > best[0] and not ((np.abs(P[:, 1]) < .0034) & (P[:, 0] > -.0060) & (np.abs(P[:, 2]) > .005)).any() and (i > 4 or abs(d[2]) < .6):
                best = m, o, x, z
        _, o, x, z = best
        far.append(o)
        g.append(kernel(q.uniform(.0061, .0067), .0017, .00145, i % 2).opt(ao=.3, lg='rice')._lin(np.stack([x, np.cross(z, x), z], 1), o))
    k = [.030, .026, .024] / (g.hi - g.lo)
    return g._lin(np.diag(k), -(g.hi + g.lo) / 2 * k)


# ---------------------------------------------------------------- 砂锅

@art('clay', 512, 176, 'paint')
def _(c):       # 粗陶外壁：拉坯的横纹、砂粒，下半截让火熏深了
    c.grad(0, 0, 512, 176, [(0, '#DDB070'), (.45, '#D3A260'), (.75, '#BF8B4C'), (1, '#94643A')]).noise(.05, 46, 3, 3, .6)
    q = rng(5)
    for i in range(17):
        y, col = 6 + i * 10 + q.uniform(-3, 3), q.choice(['#A87842', '#EBC68A'])
        P = [(x, y + 1.6 * math.sin(x / 70 + i)) for x in range(-8, 521, 16)]
        c.glaze(lambda L: L.line(P, col, q.uniform(1, 2.6), cap=False), .38)
    for _ in range(330):
        x, y, r = q.uniform(0, 512), q.uniform(0, 176), q.uniform(.7, 2.1)
        col = q.choice(['#8A5A34', '#F0D19B', '#A9743F'], p=[.45, .35, .2])
        c.glaze(lambda L: L.ell(x, y, r * 1.3, r, col), .7)


@art('glaze', 512, 128, 'paint', gloss=1.)
def _(c):       # 内壁的褐釉：口上薄，透出底下的胎；两道软的反光
    c.grad(0, 0, 512, 128, [(0, '#B0713E'), (.06, '#8E5534'), (.18, '#70402E'), (.55, '#59312A'), (1, '#3F2427')])
    for x, w, a in ((120, 26, .5), (168, 8, .4), (392, 18, .35)):
        c.glaze(lambda L: L.poly([(x, 12), (x + w, 12), (x + w * .8, 92), (x + w * .25, 92)], '#C98B62'), a, 5)


@item('pot_clay', '小砂锅', 'cylinder', yaw=24, pitch=33, frac=.88,
      hold=hold((.007, .050, .004), (-90, 180, 0), 'OPEN', .01, .01, .01, .01, .01, .35, .4, boy=(.011, .051, .0055)),
      palm=lay((-.0005, .0656, .0294), (-77, -26, 173), (.007, .0578, .0329)))
def _():
    out = [(0, 0, 'bot'), (.0680, 0), (.0740, .0016, 'side'), (.0840, .0080), (.0935, .0190), (.0995, .0330), (.1022, .0480), (.1024, .0620), (.1000, .0760), (.0966, .0865), (.0950, .0910), (.0950, .0936)]
    out += [(.0985, .0960, 'collar'), (.1000, .0990), (.1000, .1052, 'rim'), (.0988, .1086), (.0962, .1100), (.0934, .1090), (.0920, .1062, 'in')]
    out += [(.0916, .1030), (.0888, .1012), (.0884, .0980), (.0916, .0820), (.0945, .0620), (.0940, .0450), (.0900, .0290), (.0800, .0165), (.0640, .0105), (.0340, .0085), (0, .0080)]
    t, prof = 'bot', []
    for q in out:
        t = q[2] if len(q) > 2 else t
        prof.append((q[0], q[1], t))
    p = lathe(prof, 38, 50, planar_tags=('bot',))
    around(p, 'side', 2)
    g = grp(p.col(X('clay', mat='M_Ht_Warm'), bot=C('brown', .3, .6), collar=C('clay', .55, .85), rim=C('sand', .55, 1, by='n'), **{'in': X('glaze', rot=2, flip=True, mat='M_Ht_Warm')}))
    for s in (-1, 1):          # 两只小耳朵：根上顺着半径扎进壁里，不能戳穿内壁
        P = catmull([(.0936, -.0247, .0725), (.1062, -.0268, .0757), (.1170, -.0150, .0803), (.1205, 0, .0820), (.1170, .0150, .0803), (.1062, .0268, .0757), (.0936, .0247, .0725)], 2, False) * [s, 1, 1]
        k = np.interp(np.abs(np.linspace(-1, 1, len(P))), [0, .5, 1], [1, 1, 1.6])
        g += sweep(circle(1, 8), P, scale=.0060 * k, sy=.0070 * k, up=(0, 0, 1), ang=60).col(C('clay', .15, .95))
    g += torus(.1016, .0016, 38, 5).mv(0, 0, .0680).col(C('clay', .4, .9))          # 肩上一道弦纹
    return g


# ---------------------------------------------------------------- 手写的单子

def scrawl(c, x, x1, y, s, seed, col='#2F3F78', w=2.4):
    """一行笔迹：每格左右或上下两团连笔随机拼，看得出是字，读不出是什么。"""
    q = rng(seed)
    left = [[[(.30, .02), (.08, .40), (.24, .36), (.20, .98)]], [[(.10, .12), (.24, .20)], [(.04, .42), (.28, .36), (.12, .66), (.30, .90)]], [[(.02, .34), (.36, .26)], [(.20, .02), (.22, .84), (.04, .92), (.32, .60)]],
            [[(.20, .00), (.04, .30), (.28, .26), (.04, .64), (.34, .56)], [(.18, .66), (.16, 1.)]], [[(.06, .30), (.08, .74), (.32, .68), (.30, .24), (.06, .32)]]]
    right = [[[(.42, .20), (.94, .12), (.58, .46), (.92, .42), (.50, .92), (1., .84)]], [[(.68, .00), (.44, .46), (.92, .36), (.68, .98)], [(.50, .68), (.94, .62)]], [[(.46, .16), (.92, .10), (.84, .50), (.48, .56), (.92, .70), (.54, 1.)]],
             [[(.50, .08), (.52, .62), (.94, .18), (.86, .74)], [(.42, .92), (1., .84)]], [[(.68, .00), (.64, .54)], [(.44, .26), (.98, .18)], [(.46, .56), (.94, .48), (.58, .98)]], [[(.46, .06), (.48, .42), (.92, .02), (.90, .40)], [(.42, .66), (.98, .56), (.70, 1.)]]]
    whole = [[[(.10, .20), (.90, .12)], [(.22, .44), (.80, .38), (.28, .74), (.86, .68), (.48, 1.)]], [[(.52, .00), (.30, .34), (.84, .26), (.16, .62)], [(.36, .60), (.70, .54), (.40, .96), (.90, .90)]], [[(.48, .00), (.54, .20)], [(.12, .44), (.16, .26), (.92, .20), (.82, .40)], [(.34, .52), (.72, .48), (.22, .98), (.90, .80)]]]
    a, b, n = q.permutation(5), q.permutation(6), int(q.integers(4))          # 同一行里不出现一样的字
    while x < x1 - s * .5:
        k = s * q.uniform(.82, 1.12)
        ink = mix(col, '#1C2550', q.uniform(0, .6))
        for P in whole[n // 4 % 3] if n % 4 == 3 else left[a[n % 5]] + right[b[n % 6]]:
            c.brush([(x + (u + q.normal(0, .035)) * k, y + (v - .5 + q.normal(0, .035)) * k - (x - 34) * .025) for u, v in P], ink, w, w * .8, tip=.06)
        x += k * q.uniform(1.08, 1.20)
        n += 1
    return c


@art('slip', 320, 480)
def _(c):       # 六行蓝黑的字，右下角一个红圈章
    c.grad(0, 0, 320, 480, ['#FFFDF6', '#FBF6EA']).noise(.010, 50, 2).edge('#D9CDBB', 5, .5)
    for i, (x0, x1) in enumerate(((34, 172), (34, 288), (34, 270), (34, 290), (34, 214), (34, 150))):
        scrawl(c, x0, x1, (50, 112, 162, 212, 262, 316)[i], 36 if i == 0 else 31, 40 + i, w=3. if i == 0 else 2.5)
    x, y, R = 238, 364, '#D8323C'

    def seal(L):          # 上下两行、中间一格，像日期章
        L.ell(x, y, 35, 35, None, R, 4.6).line([(x - 31, y - 9), (x + 31, y - 12)], R, 3).line([(x - 31, y + 12), (x + 31, y + 9)], R, 3)
        for k, (a, b) in enumerate(((-15, -21), (0, -23), (15, -22), (-20, 1), (-9, 1), (4, 0), (17, -1), (-10, 22), (6, 21))):
            L.line([(x + a - 3.4, y + b + .4), (x + a + 3.4, y + b - .4)], R, 5.4 if 2 < k < 7 else 4.2)
    c.glaze(seal, .92)


@item('slip_paper', '手写的单子', 'none', yaw=-20, pitch=16,
      hold=hold((-.0273, .0008, .0594), (43, -75, 12), 'PINCH', .44, .56, .55, .51, .34, 1, 0, boy=(-.0284, .0101, .0584)),
      palm=lay((.0112, .089, .0402), (6, -31, 180), (.0061, .0952, .0412)))
def _():
    w, h, e = .100, .150, .020          # e：右上角折过来的那块，直角边多长
    A, B = np.array([w / 2 - e, h / 2, 0]), np.array([w / 2, h / 2 - e, 0])          # 折线的两头
    n = np.array([1, 1, 0]) / math.sqrt(2)

    def bend(V):          # 横着微微拱起来，上沿往后仰一点
        V[:, 2] += -.0060 * (V[:, 0] / .05) ** 2 - .010 * np.clip((V[:, 1] + .02) / .095, 0, 1) ** 2
        return V

    def fold(V, keep):          # keep 留折线哪一边：另一边的点收到折线上
        d, z = (V - A) @ n, V[:, 2:].copy()
        on = A + np.outer(np.clip((V - A) @ (B - A) / (2 * e * e), 0, 1), B - A)
        if keep < 0:
            return np.where(d[:, None] > 1e-9, on + z * [0, 0, 1], V)
        t = rad(158)
        return on + np.outer(np.maximum(d, 0), math.cos(t) * n + [0, 0, math.sin(t)]) + z * (math.cos(t) * np.array([0, 0, 1]) - math.sin(t) * n)
    g = Grp()
    for k in (-1, 1):
        p = page(w, h, 10, 15, .0005).warp(lambda V: fold(V, k))
        ok = [np.linalg.norm(np.cross(V[2] - V[0], V[-1] - V[1])) > 1e-9 for V in (p.V[list(f)] for f in p.F)]          # 收成一条线的面先扔掉，不然法线会从正面连到背面
        p.F, p.T, p.UV = ([x for x, y in zip(L, ok) if y] for L in (p.F, p.T, p.UV))
        g += p.warp(bend).smooth(30).col(X('slip'), back=C('paper', .5, .8), edge=C('white', .95, by='k'))
    return stand(g.mv(0, h / 2 - .020))


# ---------------------------------------------------------------- 秧苗

@art('blade', 64, 224, 'paint')
def _(c):       # 秧叶：根部发白，往上嫩绿，叶脉一道亮线
    c.grad(0, 0, 64, 224, [(0, '#DDF58E'), (.22, '#A9E562'), (.62, '#86D754'), (.86, '#B9E87F'), (1, '#EEF9CE')])
    for x, a in ((9, .30), (18, .22), (46, .22), (55, .30)):
        c.glaze(lambda L: L.line([(x, -4), (x, 228)], '#5DB548', 2.2, cap=False), a)
    c.glaze(lambda L: L.line([(32, -4), (32, 228)], '#E4F8B4', 5, cap=False), .75)


@art('mud', 128, 128, 'paint', gloss=.6)
def _(c):       # 湿泥：深褐，几处水光
    c.rect(0, 0, 128, 128, '#6E4A39').noise(.13, 15, 6)
    q = rng(3)
    for _ in range(46):
        x, y, r = *q.uniform(0, 128, 2), q.uniform(1.2, 3.6)
        c.glaze(lambda L: L.ell(x, y, r * 1.5, r, q.choice(['#4B2F28', '#8B6350'])), .55)
    for x, y, r in ((30, 88, 9), (84, 98, 6), (100, 66, 4), (56, 104, 4)):
        c.glaze(lambda L: L.ell(x, y, r * 1.7, r * .55, '#E9D8D2'), .62, 1.2)


def blade(o, az, lean, curl, L, W):
    """一片秧叶：从 o 长出来，朝 az 方向歪 lean 度，越往上越弯，到尖上一共再弯 curl 度。"""
    s = np.linspace(0, 1, 25)
    t = np.radians(lean + curl * s ** 1.7)
    r, z = (np.r_[0, np.cumsum((f(t)[1:] + f(t)[:-1]) / 2) * L / 24] for f in (np.sin, np.cos))
    d, e = np.array([math.cos(rad(az)), math.sin(rad(az))]), np.array([-math.sin(rad(az)), math.cos(rad(az))])

    def f(u, v):
        w = W * np.interp(v, [0, .12, .45, .75, .92, 1], [.55, .72, 1, .78, .36, .05])
        a, h, k = np.interp(v, s, r), np.interp(v, s, z), np.interp(v, s, t)
        q = (u - .5) * w
        up = np.abs(q) * .55          # 中脉往下折，两边翘
        a, h = a - up * np.cos(k), h + up * np.sin(k)
        return o[0] + d[0] * a - e[0] * q, o[1] + d[1] * a - e[1] * q, o[2] + h
    return sheet(f, 2, 7, .0005, ang=20).col(X('blade', mat='M_Ht_Green'), edge=C('lime', .85, by='k')).opt(ao=.6)


@item('rice_seedlings', '一小把秧苗', 'none', yaw=20, pitch=14, frac=.90,
      hold=hold((-.0311, -.0116, .0189), (-2, 5, 67), 'PINCH', .86, .69, .73, .75, .45, .75, 0, boy=(-.0291, 0, .026)),
      palm=lay((.0225, .0072, .0163), (2, 0, 2), (.0293, .0099, .0164)))
def _():
    g, q = Grp(), rng(21)
    for i in range(8):          # 一棵一根白秆，各出两片叶
        a, r = i * 137.5, .0024 + .0040 * math.sqrt(i / 7)
        d = np.array([math.cos(rad(a)), math.sin(rad(a))])
        lean = 3 + 11 * (i / 7) + q.uniform(-1, 1)
        H = .040 + q.uniform(-.006, .008)
        P = np.array([(*d * r * 1.25, -.022), (*d * r * .92, 0), (*d * (r + H * .45 * math.sin(rad(lean))), H * .55), (*d * (r + H * math.sin(rad(lean))), H)])
        g += tube(catmull(P, 2, False), .0019, 6, scale=np.linspace(1.1, .75, 7)).col(C('lime', .95, .55, by='v'))
        L = .114 + q.uniform(-.012, .012) - .024 * i / 7
        g += blade(P[3] - [*d * .0006, .006], a + q.uniform(-20, 20), lean * 1.05, 14 + 34 * i / 7 + q.uniform(-5, 5), L, .0072)
        g += blade(P[2] - [*d * .0004, .004], a + 150 + q.uniform(-30, 30), 6 + 15 * i / 7, 30 + q.uniform(-8, 24), L * .80, .0062)
    mud = lump(lump(ell(.0215, .0195, .0165, 16, 10), .16, 9, 4.2), .07, 4, 10).mv(0, 0, -.0300)
    g += mud.col(X('mud'))
    for i in range(8):          # 白根须从泥里钻出来，长短不齐
        a = i * 45 + q.uniform(-16, 16)
        d, k = np.array([math.cos(rad(a)), math.sin(rad(a)), 0]), q.uniform(.45, 1.15)
        b = np.array([-d[1], d[0], 0]) * q.uniform(-.011, .011)
        P = [d * .010 + [0, 0, -.035], d * .0165 + [0, 0, -.0425], d * .0190 + b * .4 + [0, 0, -.0425 - .010 * k], d * (.0190 - .008 * k) + b + [0, 0, -.0425 - .023 * k]]
        g += tube(catmull(P, 2, False), .00135, 5, scale=np.linspace(1, .4, 7)).col(C('cream', .8, 1)).opt(ao=.4)
    return g


# ---------------------------------------------------------------- 老酵母面包

SLASH = lambda t: .105 * np.clip(1 - (np.abs(t) / .64) ** 2, 0, 1) ** 1.15          # 十字割口的半宽，t 是离中心多远（1 是底边）


@art('crust', 512, 512, 'paint')
def _(c):       # 从顶上摊开的外皮：中间金黄、越往底越焦，藤篮印出来的一圈圈干粉，割口边上烤深了
    y, x = (np.mgrid[0:512 * c.k, 0:512 * c.k] + .5) / (256 * c.k) - 1
    r = np.hypot(x, y)
    stops = [(0, '#E9AE5B'), (.35, '#DF9C49'), (.60, '#CF863C'), (.80, '#B56C31'), (1, '#8C4F2B')]
    A = np.stack([np.interp(r, [p for p, _ in stops], [paint.rgb(h)[i] for _, h in stops]) for i in range(3)], -1)
    n = paint.fnoise(*c.im.size, 60, 4) * .5 + paint.fnoise(*c.im.size, 14, 5) * .28
    A = A * (1 + .06 * n[..., None])
    m = paint.fnoise(*c.im.size, 34, 8) * .6 + paint.fnoise(*c.im.size, 7, 9) * .5          # 干粉时厚时薄
    f = np.clip(.5 + .5 * np.cos(r * TAU * 12.5 + .8), 0, 1) ** 1.5 * np.clip(.50 + .55 * m, 0, 1) * np.interp(r, [.10, .26, .66, .88], [.3, .80, .70, 0])
    A = A * (1 - f[..., None]) + np.array(paint.rgb('#FFF0D4')) * f[..., None]
    c.im = paint.Image.fromarray(np.uint8(np.clip(A, 0, 255)))
    c.d = paint.ImageDraw.Draw(c.im)
    t = np.linspace(.10, .70, 13)
    for a in range(4):
        for s in (-1, 1):
            P = np.stack([t, s * (SLASH(t) + .030)], 1) @ rotm('z', 90 * a)[:2, :2] * 256 + 256
            c.glaze(lambda L: L.line([tuple(p) for p in P], '#7E4124', 17), .62, 6)


@art('crumb', 160, 160, 'paint')
def _(c):       # 割口里露出来的芯：气孔
    c.grad(0, 0, 160, 160, ['#F8DFAE', '#F3D299']).noise(.03, 20, 3)
    q = rng(7)
    for _ in range(85):
        x, y, r = *q.uniform(0, 160, 2), q.uniform(1.6, 5.4)
        c.ell(x, y, r * 1.3, r, '#D9A866').ell(x + .6, y + 1, r * 1.05, r * .72, '#EBC388')


@item('bread_loaf', '老酵母圆面包', 'cylinder', yaw=20, pitch=36, frac=.86,
      hold=hold((0, .044, .006), (-90, 180, 0), 'OPEN', .02, .03, .02, .02, .28, .35, .4, boy=(0, .046, .0095)),
      palm=lay((.0156, .0529, .0367), (-78, -26, 173), (.0167, .0529, .0383)))
def _():
    S = resample(catmull([(0, .0965), (.030, .0945), (.055, .0875), (.076, .0745), (.091, .0560), (.0985, .0370), (.0995, .0230), (.0950, .0100), (.0870, .0022), (.0790, 0)], 6, False), 41)
    s = np.linspace(0, 1, 41)
    N = np.gradient(S, axis=0)
    N = unit(np.c_[-N[:, 1], N[:, 0]]) * [1, 1]
    m = 11
    I, J = np.meshgrid(np.arange(-m, m + 1), np.arange(-m, m + 1), indexing='ij')

    def knots(i, w):
        """第 i 条格线离轴多远：0 是割口中线，1 是坑底，2 是翻起来的口沿，3 是口沿背后，往外均分到底边。"""
        a = np.abs(i)
        k = np.where(a == 1, w * .74, np.where(a == 2, w + .012, w + .058))
        k = np.where(a > 3, (w + .058) + (1 - w - .058) * ((a - 3) / (m - 3)), k)
        return np.where(a == 0, 0, k) * np.sign(i)
    p, q = I / m, J / m
    for _ in range(12):
        p, q = knots(I, SLASH(q)), knots(J, SLASH(p))
    x, y = p * np.sqrt(1 - q * q / 2), q * np.sqrt(1 - p * p / 2)          # 方格摊成圆
    r = np.minimum(np.hypot(x, y), 1)
    a, b = np.abs(I), np.abs(J)
    fp, fq = (SLASH(v) / .105 for v in (q, p))          # 割口越到头越浅
    lip = np.array([0, 0, .0052, .0020] + [0] * m)
    pit = np.array([-.0030, -.0066])
    d = np.where((a > 1) & (b > 1), lip[a] * fp ** .7 + lip[b] * fq ** .7, 0)
    d = np.where((a < 2) & (b > 1), pit[np.minimum(a, 1)] * fp ** .7, d)
    d = np.where((b < 2) & (a > 1), pit[np.minimum(b, 1)] * fq ** .7, d)
    d = np.where((a < 2) & (b < 2), -.0030 - .0008 * (a + b), d)
    e = np.stack([x, y], -1) / np.maximum(r, 1e-9)[..., None]
    R, Z = (np.interp(r, s, S[:, k]) + d * np.interp(r, s, N[:, k]) for k in (0, 1))
    V = np.dstack([e * R[..., None], Z]).reshape(-1, 3)
    n = 2 * m + 1
    F, T, UV = [], [], []
    for i in range(2 * m):
        for j in range(2 * m):
            f = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            u, v = min(a[k] for k in f), min(b[k] for k in f)
            far = min(abs(q[k]) if u < v else abs(p[k]) for k in f) > .60
            t = 'crust' if min(u, v) > 2 or far else 'crumb' if min(u, v) == 0 else 'lip' if min(u, v) == 1 else 'crust'
            F.append(tuple(g[0] * n + g[1] for g in f))
            T.append(t)
            UV.append([(.5, min(a[k], b[k]) - 1.) if t == 'lip' else (.5 + x[k] / 2, .5 + y[k] / 2) for k in f])
    rim = [(i, 0) for i in range(2 * m)] + [(2 * m, j) for j in range(2 * m)] + [(i, 2 * m) for i in range(2 * m, 0, -1)] + [(0, j) for j in range(2 * m, 0, -1)]
    F.append(tuple(i * n + j for i, j in rim[::-1]))
    T.append('bot')
    UV.append(None)
    z = lambda V: V + np.c_[0 * V[:, :2], .0016 * np.sin(V[:, 0] * 47 + 1) * np.sin(V[:, 1] * 39) * np.clip(V[:, 2] / .03, 0, 1)]
    P = Part(V, F, T, UV, 55).warp(z)
    return grp(P.rz(24).col(crust=X('crust', mat='M_Ht_Warm'), crumb=X('crumb', box=(-.35, -.35, 1.35, 1.35), mat='M_Ht_Warm'), lip=C('brown', 1, .02, by='v'), bot=C('brown', .35, .6)))


# ---------------------------------------------------------------- 旧报纸包的盐

@art('news', 448, 448)
def _(c):       # 旧报纸：几栏灰线当字，右边一张小图，没有字
    c.rect(0, 0, 448, 448, '#EFE6D2').noise(.025, 60, 3)
    q = rng(11)
    for k, (x0, x1) in enumerate(((10, 104), (118, 212), (226, 320), (334, 438))):
        y = 12
        if k in (0, 2):
            c.rect(x0, y, x1, y + 13, '#565468', r=2).rect(x0, y + 19, x0 + (x1 - x0) * .66, y + 30, '#565468', r=2)
            y += 42
        i = 0
        while y < 440:
            e = x1 if (i + 1) % 7 else x0 + (x1 - x0) * q.uniform(.3, .7)
            x = x0 + (8 if i % 7 == 0 else 0)
            while x < e - 3:
                w = min(q.uniform(8, 26), e - x)
                c.rect(x, y, x + w, y + 3.8, '#A09BA4', r=1.6)
                x += w + 3
            y += 9.2
            i += 1
        if k:
            c.rect(x0 - 7.6, 12, x0 - 6.6, 438, '#CFC4B4')
    c.rect(220, 280, 444, 430, '#EFE6D2').grad(226, 286, 438, 424, [(0, '#A9BFD2'), (.55, '#DCD9CC'), (.56, '#7F97B0'), (1, '#66809C')])          # 海上一条船
    c.ell(268, 324, 17, None, '#F6E7C4').poly([(290, 366), (358, 366), (344, 384), (302, 384)], '#4C5876').rect(312, 346, 336, 366, '#EDE6D8').rect(332, 330, 337, 350, '#B5564E')
    for i in range(7):
        c.rect(238 + i * 28, 394 + i % 2 * 11, 256 + i * 28, 397 + i % 2 * 11, '#C5D2DA', r=1)
    c.rect(226, 286, 438, 424, None, '#75707E', 1.4).glaze(lambda L: L.rect(0, 0, 448, 448, None, '#B79F77', 16), .35, 8)


@item('news_packet', '报纸包的盐', 'none', yaw=20, pitch=16,
      hold=hold((-.0125, .041, .0375), (8, -4, 31), 'SOFT', .15, .15, .16, .2, .13, .8, 0, boy=(-.0112, .0412, .038)),
      palm=lay((-.0206, .0158, .0127), (11, -18, -163), (-.0144, .0303, .0148)))
def _():
    a, h = .0450, .0100

    def puff(u, v, off=0, s=1):
        """鼓包表面：u、v 在 ±1 之间，四角往里收，四边略鼓；off 是离开表面多远，s=-1 是背面。"""
        k = (np.clip(1 - np.abs(u) ** 5, 0, 1) * np.clip(1 - np.abs(v) ** 5, 0, 1)) ** .42 * (1 - .12 * (u * u + v * v))
        z = .0007 + h * k + .0006 * np.sin(u * 9 + 1) * np.sin(v * 8) + off
        return a * u * np.sqrt(1 - .20 * v * v), a * v * np.sqrt(1 - .20 * u * u), s * z

    def body(V):
        u, v, s = V[:, 0] / a, V[:, 1] / a, np.sign(V[:, 2])
        x, y, z = puff(u, v)
        return np.c_[x, y, s * z]
    g = grp(page(2 * a, 2 * a, 10, 10, 1.).warp(body).smooth(50).col(C('ivory', .30, .55), back=X('news', box=(0, 0, .75, .75)), edge=C('ivory', .45, by='k')))
    # 四个角折进来，像风车一样一片压着下一片：下面那片有半张图，上面那片有标题
    for k, (box, rot) in enumerate((((0, 0, 1, .55), 0), ((0, .38, 1, .93), 0), ((0, .45, 1, 1), 2), ((0, .355, 1, .905), 2))):
        c, s = [(1, 0), (0, 1), (-1, 0), (0, -1)][k]

        def f(u, v):
            L0, R0, L1, R1 = np.array([[-.97, -.97], [.97, -.97], [-.085, .070], [.050, -.075]])
            p, q = (((1 - u) * L0[i] + u * R0[i]) * (1 - v) + ((1 - u) * L1[i] + u * R1[i]) * v for i in (0, 1))
            return puff(p * c - q * s, p * s + q * c, .0021 - .0015 * u - .0004 * np.clip(1 - v * 6, 0, 1))
        p = sheet(f, 7, 6, .0006, ang=30)
        planar(p, ['front'], ((c, s, 0), (-s, c, 0)), rect=(-a, -a, a, .1 * a))          # 尖角越过正中一点，范围要放到那儿，不然字会扯弯
        g += p.col(X('news', box=box, rot=rot), back=C('ivory', .3, by='k'), edge=C('cream', .75, by='k'))
    return stand(g)


# ---------------------------------------------------------------- 小锄头、螺丝刀

@art('haft', 224, 72, 'paint')
def _(c):       # 用久了的木柄
    paint.grain(c, '#D9A870', '#B67F4A', '#EFCB98', 3, 10)


@art('hoe', 224, 224, 'paint', metal=.6)
def _(c):       # 锄头的铁板：下沿是脖子，上沿是刃，刃口磨亮，别处有锈和泥
    c.grad(0, 0, 224, 224, [(0, '#8E98B8'), (.4, '#7D86A8'), (1, '#666D90')]).noise(.07, 34, 6)
    q = rng(15)
    for _ in range(16):
        x, y, r = q.uniform(0, 224), q.uniform(60, 224), q.uniform(5, 17)
        col = q.choice(['#94705F', '#585E80', '#A37C64'])
        c.glaze(lambda L: L.ell(x, y, r * 1.5, r, col), .38, 3)
    for _ in range(26):
        x, y, d = q.uniform(0, 224), q.uniform(20, 200), q.uniform(-10, 10)
        c.glaze(lambda L: L.line([(x, y), (x + d, y - q.uniform(16, 46))], '#B9C3DC', 1.3), .5)
    e = [(x, 34 + 1.8 * math.sin(x / 19) + 1.3 * math.sin(x / 6.1) + 5 * (x / 112 - 1) ** 2) for x in range(0, 231, 7)]
    c.poly([(0, 0), (224, 0)] + e[::-1], '#DDE5F4').line(e, '#F7FAFF', 2.4)
    c.rect(0, 0, 224, 9, '#FFFFFF')
    for x in range(4, 224, 9):
        c.glaze(lambda L: L.line([(x, 34), (x + 3, 8)], '#A9B5D0', 1.1), .5)


@item('hoe_small', '小锄头', 'none', yaw=24, pitch=30, pose=(('y', 26),), frac=.88,
      hold=hold((0, -.033, .011), (-88, -90, 180), 'FIST', .77, .8, .78, .74, 1, .3, 0, boy=(0, -.024, .015)),
      palm=lay((.0485, -.0396, .0067), (-1, 188, -41), (.0585, -.0295, .0075)))
def _():
    z = np.array([-.1000, -.0975, -.0900, -.0780, -.0500, 0, .0600, .1300, .1950, .2400, .2780, .2800])
    k = np.array([.85, 1.05, 1.17, 1.11, .99, .96, .97, 1.02, 1.08, 1.14, 1.13, 1.02])
    p = sweep(circle(1, 10), np.c_[0 * z, .0030 * np.sin((z + .10) / .38 * PI) - .0015, z], up=(0, 1, 0), scale=.0118 * k, sy=.0132 * k, ang=50)
    g = grp(p.col(X('haft', rot=1, mat='M_Ht_Warm'), cap0=C('sand', .45, by='k'), cap1=C('sand', .55, by='k')))
    g += rbox(.0140, .0032, .0040, .0006, .0004, 1, 1).mv(0, 0, .2782).col(M('iron'))          # 楔子
    e = prism(rrect(.0375, .0440, .0110, 4), .0330, .0022, 1, holes=[circle(.0129, 14, .0149)], hb=.0008).mv(0, 0, .2440)
    g += e.col(M('darksteel'))
    # 铁板：从箍前面伸出去，往下弯，越往刃口越宽越薄
    C0 = catmull([(-.0170, .2700), (-.0360, .2712), (-.0620, .2670), (-.0900, .2570), (-.1130, .2430)], 6, False)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C0, axis=0), axis=1))]
    s /= s[-1]

    def plate(u, v):
        w = np.interp(v, [0, .16, .34, .55, .80, 1], [.0300, .0330, .0720, .0960, .1060, .1100])
        t = 2 * u - 1
        v = v + .035 * (1 - t * t) * np.clip((v - .7) / .3, 0, 1) - .035 * np.clip((v - .7) / .3, 0, 1)          # 刃口微微鼓出去
        return t * w / 2, np.interp(v, s, C0[:, 0]), np.interp(v, s, C0[:, 1]) - .0030 * t * t * np.clip(v * 2, 0, 1)
    q = sheet(plate, 8, 9, .0034, ang=40)
    q.T = ['rim' if t == 'edge' and min(i % 90 // 9 for i in f) < 8 else t for t, f in zip(q.T, q.F)]          # 只有刃口磨亮，两侧是旧铁
    g += q.col(X('hoe', mat='M_Ht_Steel'), edge=C('steel', .6, .95), rim=M('darksteel'))
    k = np.array([.0068, .0070, .0060, .0046, .0032, .0012])          # 脖子到铁板的筋，只在上面鼓出来
    g += sweep(circle(1, 8), np.c_[0 * k, C0[:16:3] + np.c_[0 * k, k - .0010]], up=(0, 0, 1), scale=[.0118, .0122, .0110, .0085, .0055, .0020], sy=k, ang=60).col(M('darksteel'))
    for h in (-.0830, -.0770):          # 柄尾两圈红绳，结打在铁板那一侧，横着拿时绳头往下垂
        g += cord(np.c_[circle(.0156, 36, .0172) + [0, -.0010], np.full(36, h) + .0006 * np.sin(np.arange(36) / 36 * TAU)], .0029, closed=True, seg=12)
    for x, y in ((.0035, .0225), (-.0030, .0212)):
        g += cord(catmull([(x * .3, -.0185, -.0800), (x, -y, -.0850), (x * 1.8, -y, -.0955), (x * 1.6, .0012 - y, -.1040)], 4, False), .0021, k=3, seg=6)
    g += ell(.0042, .0036, .0046, 9, 6).mv(0, -.0205, -.0800).col(C('red', .3, .9))
    return g


@art('lacquer', 96, 224, 'paint', gloss=.6)
def _(c):       # 修表螺丝刀的木柄，竖着是柄长，横着绕一圈：两头还有暗红的漆，手指捏的中间磨出木头，交界处顺着木纹一条条、一点点地掉
    q, (W, H) = rng(21), c.im.size
    x, y = np.meshgrid((np.arange(W) + .5) / W, (np.arange(H) + .5) / H)

    def wave(I, J, n):          # 横向是整数个波，绕一圈接得上
        return sum(np.cos(TAU * (q.integers(*I) * x + q.uniform(*J) * y) + q.uniform(0, TAU)) for _ in range(n)) * math.sqrt(2 / n)

    def flecks(n, near, far):          # 离交界 near..far 处的小碎点，顺着木纹长
        s = np.full_like(x, -4.)
        for _ in range(n):
            u, t, w, h = q.uniform(0, 1), .47 + q.choice([-1, 1]) * (.235 + q.uniform(near, far)), q.uniform(.007, .020), q.uniform(.008, .040)
            d = (x - u + .5) % 1 - .5
            s = np.maximum(s, 1 - (d / w) ** 2 - ((y - t) / h) ** 2)
        return s + .8 * wave((6, 20), (-14, 14), 40)          # 毛边
    C3 = lambda t, *cs: np.stack([np.interp(t, np.linspace(0, 1, len(cs)), [paint.rgb(h)[i] for h in cs]) for i in range(3)], -1)
    mix_ = lambda A, h, k: A + (np.array(paint.rgb(h)[:3]) - A) * k[..., None]
    A = C3(np.clip(.5 + .28 * wave((1, 5), (-.8, .8), 8), 0, 1), '#CC965C', '#DAA76D', '#E8C18E')
    for k in (.10, .05):
        A = mix_(A, '#A06B3A', .55 * np.clip(1 - np.abs(wave((2, 9), (-.7, .7), 9)) / k, 0, 1))          # 细木纹
    f = np.abs(y - .47) - .235 + .040 * wave((1, 3), (0, .6), 4) + .030 * wave((3, 14), (-.4, .4), 12) + .020 * wave((5, 15), (-7, 7), 40)          # 大于 0 的地方还有漆
    f = np.maximum(f, .030 * flecks(34, -.11, .0))
    f = np.minimum(f, -.030 * flecks(26, .0, .16))
    red = C3(y, '#6A1E28', '#8E2A33', '#92303A', '#86262F', '#5E1922')
    red = mix_(red, '#E08C80', .50 * np.exp(-((x - .40) / .04) ** 2) * np.clip(f / .05, 0, 1))
    A = mix_(A, '#B0704C', .55 * np.clip((f + .022) / .022, 0, 1))          # 快磨没的一层，颜色渗在木头里
    A = np.where((f > 0)[..., None], red * np.where(f < .008, .74, 1)[..., None], A)          # 漆有厚度，断口一圈深
    c.im = Image.fromarray(np.uint8(np.clip(A, 0, 255)))


@item('screwdriver', '修表的小螺丝刀', 'none', yaw=24, pitch=16, pose=(('y', 52),), frac=.86,
      hold=hold((-.0163, -.0052, .0484), (-16, -68, -65), 'PEN', .53, .47, .76, .76, .60, .80, 0, boy=(-.0208, .0118, .0584)),
      palm=lay((.0051, -.0079, .0030), (4, 2, 21), (.0087, .0003, .0048)))
def _():
    wood = [(0, -.0200), (.0029, -.0200), (.0039, -.0194), (.0046, -.0180), (.0050, -.0152), (.0051, -.0100), (.0050, -.0040), (.0047, .0040), (.0043, .0110), (.0038, .0165), (.0034, .0190), (.0030, .0200)]
    g = grp(lathe(wood, 16, a0=90).col(X('lacquer', mat='M_Ht_Warm')))
    # 柄尾的铜帽跟柄之间留一道缝，看得出是能转的；顶上微微凹，搁食指
    cap = [(0, -.0240, 'cup'), (.0028, -.0243, 'cup'), (.0036, -.0247), (.0042, -.0243), (.0043, -.0235), (.0042, -.0225), (.0036, -.0219, 'gap'), (.0019, -.0217, 'gap'), (.0019, -.0198, 'gap')]
    g += lathe(cap, 16).col(M('oldbrass'), cup=C('oldbrass', .55, by='k'), gap=C('oldbrass', .05, by='k'))
    g += lathe([(.0036, .0183), (.0041, .0186), (.0041, .0197), (.0036, .0199), (.0034, .0217), (.0026, .0235), (.0013, .0240)], 16, ang=28).col(M('oldbrass'))
    t = np.arange(10) / 10 * TAU + PI / 10

    def bar(w, d, z, p=2.):
        f = lambda v: np.sign(v) * np.abs(v) ** (2 / p)
        return np.c_[w * f(np.cos(t)), d * f(np.sin(t)), np.full(10, float(z))]
    g += skin([bar(.00140, .00140, .0238), bar(.00140, .00140, .0690), bar(.00142, .00118, .0720), bar(.00140, .00062, .0766, 4), bar(.00126, .00032, .0800, 8)], ['side', 'side', 'tip', 'tip'], None, 'end', ang=35).col(C('steel', .02, .62, by='u'), tip=M('steel'), end=M('darksteel'))
    return g


ORDER = 'slip_paper rice_seedlings bread_loaf pot_clay news_packet hoe_small screwdriver rice_bag rice_bite'.split()
