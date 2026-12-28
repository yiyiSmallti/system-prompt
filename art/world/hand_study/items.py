"""书本文具和包：建模。工具全用 quest_items 的 kit / parts，这里只写形状。

平的东西先躺着做：x 是看的人的右手边，+Y 是上沿，+Z 是看的那一面，最后 stand() 立起来。
立起来以后看的面朝 -Y，导出到 Unity 就是看的面朝 +z、上沿朝 +y、看的人的右手边朝 -x。
原点就是手握的地方，每件的 hold 是在人手里试出来的，动作里照抄。
"""
import prints  # noqa: F401  换掉调色板和贴图区域
from parts import *


def H(hand, at, turn, grip='HOLD', boy=None):
    """拿法。boy 是男学生（crowd_boy_a、crowd_boy_b）用的 at：他们的手比别人都大一号。"""
    d = dict(hand=hand, at=list(at), turn=list(turn), grip=grip)
    return d | (dict(at_boy=list(boy)) if boy else {})


def block(b, t, y0, y1):
    """一摞纸：b、t 是下沿和上沿的 (x, z) 点列，从左到右，沿 y 拉成厚片。标签 page under head tail left right，参数坐标都铺满。"""
    n = len(b)
    V = [p for (bx, bz), (tx, tz) in zip(b, t) for p in ((bx, y0, bz), (bx, y1, bz), (tx, y1, tz), (tx, y0, tz))]
    u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.asarray(t, float), axis=0), axis=1))]
    u = u / u[-1]
    F, T, UV = [], [], []

    def f(ix, tag, uv):
        F.append(ix), T.append(tag), UV.append(uv)
    for i in range(n - 1):
        a, c, p, q = 4 * i, 4 * i + 4, u[i], u[i + 1]
        f((a + 3, c + 3, c + 2, a + 2), 'page', [(p, 0), (q, 0), (q, 1), (p, 1)])
        f((a, a + 1, c + 1, c), 'under', [(1 - p, 0), (1 - p, 1), (1 - q, 1), (1 - q, 0)])
        f((a + 1, a + 2, c + 2, c + 1), 'head', [(p, 0), (p, 1), (q, 1), (q, 0)])
        f((a, c, c + 3, a + 3), 'tail', [(p, 0), (q, 0), (q, 1), (p, 1)])
    m = 4 * n - 4
    f((1, 0, 3, 2), 'left', [(0, 0), (1, 0), (1, 1), (0, 1)])
    f((m, m + 1, m + 2, m + 3), 'right', [(0, 0), (1, 0), (1, 1), (0, 1)])
    return Part(V, F, T, UV, 40)


def turned(prof, n=14, ang=40, **k):
    """旋转体，标签一直管到下一个标签为止。"""
    P, t = [], 'side'
    for q in prof:
        t = q[2] if len(q) > 2 else t
        P.append((q[0], q[1], t))
    return lathe(P, n, ang, **k)


def curved(P, y0, y1, th, nv=1, lift=None, n=None):
    """沿 (x, z) 折线弯着的薄片，从左到右走，正面朝上。lift(u, v) 是再往上抬多少。"""
    P = np.asarray(P, float)
    if n:
        P = resample(P, n + 1)
    s = np.linspace(0, 1, len(P))

    def f(u, v):
        z = np.interp(u, s, P[:, 1])
        return np.interp(u, s, P[:, 0]), y0 + (y1 - y0) * v, z + (lift(np.clip(u, 0, 1), np.clip(v, 0, 1)) if lift else 0)
    return sheet(f, len(P) - 1, nv, th)


def along(P):
    """把躺平的片子沿 (y, z) 折线裹过去：原来的 y 当弧长，z 当离开表面的高度。给 warp 用。"""
    P = np.asarray(P, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    t = unit(np.gradient(P, s, axis=0))
    Q = np.c_[P, -t[:, 1], t[:, 0]]

    def f(V):
        y, z, ny, nz = (np.interp(V[:, 1], s, q) for q in Q.T)
        return np.stack([V[:, 0], y + ny * V[:, 2], z + nz * V[:, 2]], 1)
    return f


def puff(P, H, tags=None):
    """躺着的鼓包：轮廓 P 往上摞，H 是每层的 (往里收多少, 高)。"""
    P = ccw(np.asarray(P, float))
    return skin([np.c_[inset(P, d), np.full(len(P), z)] for d, z in H], tags or ['side'] * (len(H) - 1), 'bot', 'top', ang=50)


# ---------------------------------------------------------------- Claude 的书

BW, BH, BT = .160, .230, .0034        # 书壳板子的宽、高、厚
TABS = ('sky', 'pink', 'yellow', 'mint', 'lilac', 'sky', 'yellow', 'pink', 'mint', 'lilac')


def mum(R, up, z=0, n=16):
    """浮雕菊花，平放在 z 上：两层屋脊形花瓣加一颗珠子。花瓣底边贴着下面那层，没有底面。"""
    g = Grp()
    for m, r0, r1, w, zb, h, turn in ((n, .34, 1., .200, -.05, .62, 0), (n - 4, .12, .68, .165, .30, .85, 11)):
        V, F = [], []
        for i in range(m):
            t = rad(turn + 360 * i / m)
            L = r1 - r0
            P = [(r0, .5, 0), (r0 + .55 * L, 1, 0), (r0 + .86 * L, .84, 0), (r1, .36, 0), (r0, 0, h), (r0 + .55 * L, 0, h), (r0 + .90 * L, 0, h * .8)]
            P += [(r, -y, 0) for r, y, _ in P[:4]]
            k = len(V)
            V += [((r * math.cos(t) - y * w * math.sin(t)) * R, (r * math.sin(t) + y * w * math.cos(t)) * R, z + (zb + q) * up) for r, y, q in P]
            F += [tuple(k + j for j in f) for f in ((4, 5, 1, 0), (5, 6, 2, 1), (6, 3, 2), (6, 10, 3), (6, 9, 10), (5, 8, 9, 6), (4, 7, 8, 5))]
        g += Part(V, F, None, None, 30).col(M('gold')).opt(solid=False)
    g += lathe([(R * .20, z + up * .7), (R * .20, z + up * 1.2), (R * .13, z + up * 1.75), (0, z + up * 1.95)], 9, 80).col(C('amber!', .2, 1))
    return g


def corner(a, th, z):
    """包角：直角顶点在原点，两边往 -x、-y 伸 a，斜边是花边。"""
    e = .0008
    P = np.array([(e, e), (-a, e), (-a, -.10 * a), (-.80 * a, -.24 * a), (-.60 * a, -.28 * a), (-.44 * a, -.44 * a), (-.28 * a, -.60 * a), (-.24 * a, -.80 * a), (-.10 * a, -a), (e, -a)])
    g = grp(prism(P, th, .0006, 1, z=z).col(M('gold')))
    g += lathe([(a * .10, 0), (a * .07, a * .06), (0, a * .08)], 7, 80).mv(-.24 * a, -.24 * a, z + th - .0002).col(M('brass'))
    return g


def board():
    """一块书壳，躺着：合页边在 x=0，往 +x 伸，朝 +Z 的是外面。四角包金，中间浮雕菊花。前后两块一样，哪面朝外都好看。"""
    g = grp(rbox(BW, BH, BT, .004, .0011, 2, 1).mv(BW / 2).col(C('cover', .35, .75, lift=.34), top=X('cover'), bot=C('tan', .3, .6)).opt(ao=0))      # 角上的点埋在包角里，算 AO 会把整面压黑
    for s in (-1, 1):
        q = corner(.031, BT + .0016, -.0008)
        g += (q if s > 0 else q.sc(1, -1, 1)).mv(BW, s * BH / 2)
        q = corner(.022, .0014, BT - .0006).sc(-1, 1, 1)
        g += (q if s > 0 else q.sc(1, -1, 1)).mv(.0008, s * BH / 2 - s * .0008)
    return g + mum(.0255, .0042, BT - .0002).mv(BW / 2)


def bands(P, r=.0021):
    """书脊上的四道竹节，P 是书脊截面 (x, z)。"""
    g = Grp()
    for v in (-.345, -.115, .115, .345):
        g += tube([(x, v * BH, z) for x, z in P], r, 4, up=(0, 1, 0)).rot('z', 0).col(C('cover', .55, .95))
    return g


def tab(c, w=.0125, L=.024, bend=.0014, tilt=0):
    """便签条，躺着，根在原点，往 +x 伸。"""
    return sheet(lambda u, v: (u * L, (v - .5) * w, bend * u * u), 2, 1, .0005).rz(tilt).col(C(c, .5, .9, by='u'), edge=C(c, .95, by='k'), back=C(c, .2, .5))


@item('book_open', '橙发少女的书（摊开）', yaw=20, pitch=22, pose=(('x', -52),), hold=H('L', (.0152, .0558, .0035), (2, 5, -8), 'OPEN', (.0194, .0730, .0046)))
def _():
    g, k = Grp(), math.tan(rad(15))          # 两边各抬 15 度，一共摊开 150 度
    for s in (1, -1):
        g += (board().rx(180).ry(-15) if s > 0 else board().ry(180).ry(15)).mv(s * .0235, 0, .0070)
    S = np.array([(.0270, .0058), (.0215, .0050), (.0185, .0032), (.0100, .0010), (0, .0004)])
    S = np.vstack([S, S[-2::-1] * [-1, 1]])
    u0 = np.linspace(0, 1, 9)
    g += sheet(lambda u, v: (np.interp(u, u0, S[:, 0]), (v - .5) * (BH - .002), np.interp(u, u0, S[:, 1])), 8, 1, .0016).col(X('spine'), back=C('cover', .1, .3), edge=C('cover', .7, .9, by='k'))
    g += bands(S[1:-1] - [0, .0012])
    x = np.array([0, .006, .014, .026, .045, .075, .110, .157])
    lo = np.where(x < .0235, .0045, .0070 + (x - .0235) * k)
    hi = lo + [.0040, .0140, .0220, .0270, .0275, .0245, .0200, .0160]
    A, B = np.vstack([np.c_[x, lo], (.1718, .0467)]), np.vstack([np.c_[x, hi], (.1638, .0600)])
    for s in (1, -1):
        q = block(A, B, -.1092, .1092) + curved(np.c_[x[1:], hi[1:]], -.1086, .1086, .0006, 4, (lambda u, v: .0012 + .024 * u ** 1.7) if s > 0 else (lambda u, v: .0010 + .020 * u ** 3 * v ** 2), 9)
        c = X('leaf_r') if s > 0 else X('leaf_l', flip=True)
        q[0].col(C('paper', .45, .85), page=c, head=X('pages'), tail=X('pages'), right=X('pages'))
        q[1].col(c, back=C('paper', .35, .7), edge=C('paper', .95, by='k'))
        for i, (y, h) in enumerate(((.086, .0100), (.061, .0045), (.034, .0120), (.002, .0060), (-.040, .0090)) if s > 0 else ((.074, .0060), (.030, .0110), (-.022, .0050))):
            q += tab(TABS[i + (1 if s > 0 else 6)], L=.037, bend=.0014 * (-1) ** i, tilt=(2, -3, 1, -2, 3)[i]).ry(-15).mv(.1500, y, .0410 + h)
        for i, (a, h) in enumerate(((.046, .012), (.088, .008)) if s > 0 else ((.068, .010),)):
            q += tab(TABS[2 + 3 * i + (s < 0)], L=.030, bend=-.0010, tilt=(2, -3)[i]).rz(90).ry(-15).mv(a, .0965, .0070 + (a - .0235) * k + h)
        g += q if s > 0 else q.sc(-1, 1, 1)
    P = catmull([(0, .1086, .0148), (0, .0300, .0150), (.0008, -.090, .0150), (.0016, -.1125, .0136), (.0030, -.1250, .0075), (.0010, -.1420, .0060), (.0050, -.1600, .0085)], 3, False)
    g += ribbon(P, .0064, .0007, up=(0, 0, 1)).col(C('amber', .15, .85, by='v'), edge=C('amber', .9, by='k')).sway(lambda V: np.clip((-.112 - V[:, 1]) / .05, 0, 1) * .5)
    return stand(g)


@item('book_claude', '橙发少女的书（合着）', yaw=24, pitch=14, hold=H('L', (-.0358, -.0012, .0291), (4, -19, -49), 'LOOSE', (-.0368, .0193, .0365)))
def _():
    g = Grp()
    z = .0166
    g += board().rz(180).mv(-.0115, 0, z)
    g += board().ry(180).mv(-.0115, 0, -z)
    # 书脊：圆背加两条合页沟
    t = np.radians(np.linspace(82, -82, 9))
    A = np.stack([-.0088 + .0088 * np.cos(t), .0192 * np.sin(t)], 1)
    S = np.vstack([[(-.0175, .0172), (-.0106, .0172)], A, [(-.0106, -.0172), (-.0175, -.0172)]])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(S, axis=0), axis=1))]
    s /= s[-1]
    g += sheet(lambda u, v: (np.interp(u, s, S[:, 0]), (v - .5) * (BH - .002), np.interp(u, s, S[:, 1])), 12, 1, .0016).col(X('spine'), back=C('cover', .1, .3), edge=C('cover', .7, .9, by='k'))
    g += bands(A + [.0006, 0])
    # 书芯三面露纸，前口微微凹进去
    x = np.linspace(-.0095, -.1650, 5)
    q = np.array([.0155, .0158, .0158, .0158, .0156])
    p = block(np.stack([x, -q], 1)[::-1], np.stack([x, q], 1)[::-1], -.1092, .1092)
    g += p.col(C('paper', .4, .8), head=X('pages'), tail=X('pages'), left=X('pages'))
    for s in (-1, 1):
        g += tube([(-.0105, s * .1096, k) for k in (.0150, 0, -.0150)], .0017, 5).col(C('amber', .3, .9))
    # 便签：切口六张，上沿三张
    for i, (y, h) in enumerate(((.088, .0095), (.066, .0035), (.041, .0110), (.014, -.0020), (-.016, .0060), (-.058, -.0085))):
        g += tab(TABS[i], L=.030, bend=.0016 * (-1) ** i, tilt=(-3, 2, -1, 3, -2, 2)[i]).rz(180).mv(-.1530, y, h)
    for i, (x, h) in enumerate(((-.052, .0080), (-.078, -.0030), (-.112, .0100))):
        g += tab(TABS[6 + i], L=.028, bend=-.0012, tilt=(3, -2, 2)[i]).rz(90).mv(x, .0985, h)
    P = bez((-.030, -.105, -.001), (-.031, -.125, -.001), (-.026, -.138, .003), (-.031, -.156, .001), n=5)
    g += ribbon(P, .0062, .0007, up=(0, 0, 1)).col(C('amber', .15, .85, by='v'), edge=C('amber', .9, by='k')).sway(lambda V: np.clip((-.112 - V[:, 1]) / .05, 0, 1) * .5)
    return stand(g)


# ---------------------------------------------------------------- 笔

@item('pen', '水笔', 'cylinder', yaw=30, pitch=20, pose=(('y', 38),), hold=H('R', (-.0195, .0054, .0322), (-7, -73, 115), 'PEN', (-.0208, .0244, .0450)))
def _():
    z0 = -.034          # 笔尖
    g = Grp()
    g += turned([(0, 0, 'tip'), (.0007, .0004), (.0008, .0030), (.0014, .0042), (.0025, .0105), (.0034, .0150, 'grip'), (.0044, .0165), (.0047, .0200), (.0043, .0240), (.0047, .0280), (.0043, .0320), (.0047, .0360),
                (.0044, .0420), (.0046, .0428, 'ring'), (.0050, .0434), (.0050, .0456), (.0046, .0462, 'body'), (.0046, .1180), (.0050, .1184, 'ring2'), (.0050, .1212), (.0044, .1218), (.0030, .1222, 'btn'), (.0030, .1360), (.0022, .1392), (0, .1400)]
               ).mv(0, 0, z0).col(C('navy2!', .1, .95), tip=M('steel'), grip=C('sky!', .15, .95, rng=(z0 + .015, z0 + .042)), ring=M('gold'), ring2=M('gold'), btn=C('white', .3, .9))
    g += sweep(rrect(.0026, .0011, .0004, 1), [(0, -.0044, .1196), (0, -.0066, .1200), (0, -.0072, .1180), (0, -.0070, .1000), (0, -.0062, .0830), (0, -.0070, .0800)], up=(1, 0, 0)).mv(0, 0, z0).col(M('gold'))
    return g


@item('pencil', '铅笔', 'cylinder', yaw=30, pitch=20, pose=(('y', 38),), hold=H('R', (-.0196, .0058, .0347), (-3, -72, 110), 'PEN', (-.0197, .0240, .0481)))
def _():
    a = np.radians(np.arange(12) * 30)
    hexa = lambda r, z, dz=0: np.c_[np.cos(a) * r * np.where(np.arange(12) % 2, .866, 1), np.sin(a) * r * np.where(np.arange(12) % 2, .866, 1), z - dz * (np.arange(12) % 2)]
    g = grp(skin([hexa(.0004, -.0380), hexa(.0013, -.0325), hexa(.0039, -.0170, .0048), hexa(.0039, .1080), hexa(.0039, .1125)], ['lead', 'wood', 'side', 'band'], 'lead', 'band')      # 漆和木头的交界一高一低
            .col(C('lime!', .30, .95), lead=C('ink!', .2, .8), wood=C('wood', .5, .95), band=C('white', .8, by='k')))
    g += turned([(0, .1115), (.0041, .1115), (.0043, .1125), (.0043, .1140), (.0038, .1147), (.0043, .1154), (.0043, .1190), (.0038, .1197), (.0043, .1204), (.0043, .1225), (.0040, .1235), (0, .1235)], 12).col(M('gold'))
    g += turned([(0, .1230), (.0038, .1230), (.0040, .1290), (.0036, .1312), (.0024, .1320), (0, .1320)], 12, 60).col(C('pink', .15, .95))
    return g


@item('chalk', '粉笔头', 'cylinder', yaw=30, pitch=20, pose=(('y', 38),), hold=H('R', (-.0161, .0207, .0466), (25, 82, -154), 'PINCH', (-.0182, .0418, .0593)))
def _():
    q = np.random.default_rng(6)

    def worn(V):          # 写字的那头磨斜了，边上崩掉几处
        k = np.clip((-.0130 - V[:, 2]) / .0070, 0, 1)[:, None]
        return V + k * np.c_[q.normal(0, .00022, (len(V), 2)), .55 * V[:, 0] + q.normal(0, .00035, len(V))]
    g = grp(turned([(0, -.0220), (.0030, -.0220), (.0046, -.0214), (.0054, -.0196), (.0056, -.0130), (.0056, .0250), (.0056, .0376), (.0050, .0382), (0, .0382)], 16, 28).warp(worn).col(C('white', .55, 1)))
    t = np.arange(16) / 16 * TAU
    z = .0265 + .0008 * np.sin(t * 3 + .6) + q.normal(0, .0005, 16)
    ring = lambda r, z: np.c_[np.cos(t) * r, np.sin(t) * r, z * np.ones(16)]          # 尾巴上还剩一圈撕过的纸套
    return g + skin([ring(.0054, z + .0006), ring(.0060, z), ring(.0062, .0370), ring(.0060, .0380), ring(.0054, .0380)], ['rim', 'side', 'rim', 'rim'], 'rim', 'rim').col(C('ice', .35, .9), rim=C('white', .8, by='k'))


def oval(a, b, z, p=2.6, n=16):
    """扁圆的一圈，p 越大越方。"""
    t = (np.arange(n) + .5) / n * TAU
    f = lambda v: np.sign(v) * np.abs(v) ** (2 / p)
    return np.c_[a * f(np.cos(t)), b * f(np.sin(t)), z * np.ones(n)]


@item('brush_paint', '平头画笔', 'cylinder', yaw=20, pitch=18, pose=(('y', 38),), hold=H('R', (-.0213, .0009, .0312), (1, -71, 108), 'PEN', (-.0209, .0231, .0486)))
def _():
    g = Grp()
    wave = np.tile([.0016, -.0010, -.0020, .0012], 4)
    g += skin([oval(.0118, .0007, -.0850, 5), oval(.0130, .0020, -.0790, 4), oval(.0142, .0036, -.0690 + wave, 3.4), oval(.0139, .0036, -.0610, 3), oval(.0128, .0032, -.0530, 3)],
              ['wet', 'wet', 'side', 'side'], 'wet', 'bot', ang=60).col(C('sand', .25, .85), wet=C('cobalt!', .35, 1))
    g += skin([oval(.0126, .0031, -.0562, 3), oval(.0136, .0040, -.0560, 3), oval(.0134, .0041, -.0480, 2.8), oval(.0098, .0046, -.0390, 2.3), oval(.0057, .0050, -.0330, 2), oval(.0051, .0049, -.0320, 2), oval(.0054, .0052, -.0310, 2), oval(.0052, .0052, -.0240, 2), oval(.0047, .0047, -.0232, 2)], None, 'side', 'side').col(M('steel'))
    g += turned([(0, -.0260), (.0046, -.0260), (.0047, -.0180), (.0051, .0040), (.0052, .0140), (.0048, .0380), (.0040, .0800), (.0035, .1250), (.0035, .1490, 'ring'), (.0039, .1494), (.0039, .1520), (.0035, .1524, 'dip'), (.0039, .1640), (.0035, .1720), (.0022, .1748), (0, .1750)], 12, 60).col(C('coral!', .25, .95), ring=M('gold'), dip=C('cream', .4, .95))
    return g


# ---------------------------------------------------------------- 纸和本子

@item('sticky_small', '方便签', yaw=-18, pitch=17, hold=H('R', (-.0331, .0140, .0257), (35, -100, 78), 'PINCH', (-.0398, .0356, .0335)))
def _():
    p = page(.076, .076, 6, 12, .0005).mv(0, -.038)          # 原点在上沿正中，下沿往外卷
    p.warp(lambda V: V + np.c_[0 * V[:, 0], .10 * np.clip(-V[:, 1] / .076, 0, 1) ** 5 * .076, .0165 * np.clip(-V[:, 1] / .076, 0, 1) ** 2.6 * (1 + 5 * V[:, 0])])
    return stand(grp(p.col(X('memo'), back=C('butter', .95, by='k'), edge=C('butter', .95, by='k'))))


def dab(c, r, i):
    """挤出来的一坨颜料，尖儿歪着。"""
    p = turned([(0, -.0010), (r, -.0010), (r * 1.04, r * .20), (r * .80, r * .46), (r * .46, r * .58), (r * .30, r * .80), (0, r * .98)], 13, 180)
    a = i * 2.1
    p.warp(lambda V: V * [1.16, .94, 1] + np.outer(np.clip(V[:, 2] / r, 0, 1) ** 2 * .5 * r, [math.cos(a), math.sin(a), 0]))
    p = lump(p, .12, i + 3).rz(i * 47).col(C(c + '!', .2, 1))
    return p + ell(r * .24, r * .13, r * .08, 7, 4).rx(-34).rz(35).mv(-r * .48, r * .52, r * .50).col(C('white', .95, by='k'))          # 左上角一点湿亮


@item('palette', '木调色板', yaw=16, pitch=26, pose=(('x', -40),), hold=H('L', (.0399, -.0205, .0143), (-5, 8, 55), 'FLAT', (.0461, -.0056, .0205)))
def _():
    O = np.array([(.150, .030), (.140, .080), (.095, .112), (.020, .118), (-.070, .110), (-.135, .075), (-.160, .010), (-.145, -.055), (-.095, -.098), (-.030, -.112), (.030, -.105), (.055, -.075), (.075, -.052), (.100, -.050), (.128, -.058), (.150, -.040), (.155, -.005)])
    c = np.array([.118, -.006])          # 拇指孔，挪到原点。离边不到 4 厘米，再远板边就顶进袖口
    p = prism(catmull(O - c, 4), .0050, .0012, 1, holes=[circle(.0150, 18, .0125)], z=-.0025)
    g = grp(p.col(C('wood', .3, .75, lift=.3), top=X('mix'), bot=X('mix', box=(0, .78, 1, 1)), hole=C('brown', .4, .8)))
    for i, (x, y, r, k) in enumerate(((.118, .056, .0150, 'white'), (.076, .085, .0165, 'yellow'), (.020, .092, .0160, 'orange'), (-.036, .087, .0170, 'red'), (-.088, .067, .0155, 'violet'), (-.124, .026, .0165, 'cobalt'), (-.125, -.023, .0150, 'azure'), (-.095, -.066, .0165, 'leaf'))):
        g += dab(k, r, i).mv(x - c[0], y - c[1], .0025)
    return stand(g)


@item('sketchbook', '圈装速写本', yaw=18, pitch=20, pose=(('x', -34),), hold=H('L', (.0527, -.0647, -.0016), (3, -2, -30), 'OPEN', (.0531, -.0470, .0009)))
def _():
    W, L = .210, .297
    g = Grp()
    # 从下往上摞：翻过去的封面、翻过去的那页、硬底板、书芯、最上面画着的一页
    g += rbox(W + .004, L + .003, .0014, .007, .0004, 2, 1).mv(.0008, L / 2 - .0005).col(C('teal', .35, .8), bot=C('teal', .55, by='k'))
    g += page(W, L - .002, 4, 1, .0005).rz(-.7).mv(-.0010, L / 2 - .0030, .0017).col(C('paper', .4, .8), edge=C('paper', .9, by='k'))
    g += rbox(W + .002, L, .0024, .006, .0005, 2, 1).mv(0, L / 2, .0020).col(C('caramel', .3, .75))
    p = rbox(W - .001, L - .003, .0060, .003, 0, 1, 1).mv(0, L / 2, .0043)
    g += p.col(C('paper', .8, by='k'), **{t: X('pages') for t in ('front', 'back', 'left', 'right')})
    k = lambda x, y: np.clip((x / W + .5 - y / L + .5 - 1.38) / .62, 0, 1)          # 右下角翘起来
    p = page(W, L - .003, 8, 10, .0005, lambda x, y: .0006 + .0012 * (x / W + .5) ** 2 + .034 * k(x, y) ** 2)
    g += p.mv(0, L / 2, .0104).col(X('sketch'), back=C('paper', .4, .8), edge=C('paper', .95, by='k'))
    for i in range(12):
        g += torus(.0086, .0011, 10, 4).ry(90).mv((i - 5.5) * .0165, L - .0045, .0056).col(M('steel'))
    return stand(g)


@item('clipboard', '夹板', yaw=20, pitch=18, pose=(('x', -34),), hold=H('L', (.0050, -.0114, .0225), (19, 30, -81), 'LOOSE', (-.0004, .0052, .0359)))
def _():
    W, L, T = .228, .318, .003
    g = grp(rbox(W, L, T, .014, .0008, 3, 1).mv(W / 2).col(C('caramel', .35, .75, lift=.3), bot=X('mix', box=(0, .78, 1, 1))))
    for i, (a, x, y) in enumerate(((-2.4, .110, -.0125), (1.6, .117, -.0100), (0, .113, -.0095))):
        k = (lambda x, y: .0004 * i + .024 * np.clip((x / .205 - y / .287 - .42) / .58, 0, 1) ** 2) if i == 2 else (lambda x, y: 0 * x)
        p = page(.205, .287, *((6, 9) if i == 2 else (3, 3)), .0005, k)
        g += p.rz(a).mv(x, y, T + .0004 + .0007 * i).col(X('form'), back=C('white', .4, .8), edge=C('white', .9, by='k'))
    x, y = W / 2, .1430
    g += rbox(.112, .030, .0016, .005, .0005, 2, 1).mv(x, y, T - .0003).col(M('iron'))
    q = [(0, -.049), (.0046, -.049)]          # 卷簧
    for i in range(8):
        q += [(.0046, -.049 + .01225 * i + .002), (.0046, -.049 + .01225 * i + .0095), (.0036, -.049 + .01225 * i + .0110)]
    g += turned(q + [(.0046, .049), (0, .049)], 9, 30).ry(90).mv(x, y + .0035, .0088).col(M('darksteel'))
    J = np.array([(.1205, .0062), (.1213, .0096), (.1270, .0128), (.1370, .0146), (.1480, .0148), (.1570, .0166), (.1660, .0196)])
    v0 = np.linspace(0, 1, len(J))
    g += sheet(lambda u, v: (x + (u - .5) * np.interp(v, [0, .35, .75, 1], [.098, .098, .066, .050]), np.interp(v, v0, J[:, 0]), np.interp(v, v0, J[:, 1])), 5, 6, .0014).col(M('steel'))
    g += capsule((x - .049, .1205, .0062), (x + .049, .1205, .0062), .0027, 8).col(C('teal!', .2, .95))
    return stand(g)


@item('newspaper_open', '报纸（摊开）', yaw=22, pitch=12, hold=H('R', (-.0520, -.0095, .3168), (80.2, -118.4, -35.3), 'PINCH', (-.0275, .0063, .3224)))
def _():
    g = Grp()
    for k in (0, 1):          # 外面一张、夹在里面的一张
        def z(x, y, k=k):
            a, t = np.abs(x) / .29, y / .2
            d = -.055 * (1 - a ** 1.3) + .012 * np.sin(PI * a)                              # 中缝往外凹，两边各鼓一点
            d = d + .009 * np.maximum(1 - np.abs(y) / .045, 0) * np.sign(x + 1e-9) * np.minimum(a * 3, 1)      # 对折过的横印子，一边凸一边凹
            d = d - .034 * np.clip(t, 0, 1) ** 2 * (.35 + .65 * a ** 2) + .020 * np.clip(-t, 0, 1) ** 2 * a       # 上沿往后倒，下角往里卷
            return d + k * (.0032 + .0016 * np.sin(x * 21 + 1))
        p = page(.58 - .010 * k, .40 - .008 * k, 14, 8, .0006, z).mv(0, -.0015 * k).smooth(16)
        g += p.col(X('news_in'), back=X('news_out'), edge=C('ivory', .8, by='k'))
    return stand(g)


@item('flyer', '传单', yaw=-20, pitch=17, hold=H('R', (-.0463, .0165, .0280), (-69, 76, 30), 'PINCH', (-.0498, .0327, .0352)))
def _():
    p = page(.148, .210, 7, 10, .0005, lambda x, y: -.010 * (x / .074) ** 2 + .012 * np.clip((y + .02) / .125, 0, 1) ** 2)          # 捏着下沿，两边往后、上沿往前一点
    return stand(grp(p.mv(0, .085).col(X('flyer'), back=C('cream', .5, .9), edge=C('cream', .95, by='k'))))


@item('flyer_stack', '一叠传单', yaw=24, pitch=22, pose=(('x', -40),), hold=H('L', (.0180, .0177, .0116), (-3, 97, 91), 'LOOSE', (.0223, .0212, .0145)))
def _():
    g, q, z = Grp(), np.random.default_rng(8), -.0062          # 原点在下沿正中、厚度中间
    for i in range(6):          # 六小摞没对齐，摞缝里歪出来几张
        p = rbox(.148, .210, .0021, .0008, 0, 1, 1)
        g += p.rz(q.normal(0, 1.3)).mv(q.normal(0, .0016), .105 + q.normal(0, .0012), z).col(C('cream', .6, by='k'), **{t: X('pages') for t in ('front', 'back', 'left', 'right')})
        z += .0020
        if i in (1, 2, 4):
            g += page(.148, .210, 3, 2, .0005).rz((-4.5, 3.5, 0, 5)[i - 1]).mv(q.normal(0, .003), .108 + q.normal(0, .002), z).col(X('flyer'), back=C('cream', .5, .9), edge=C('cream', .95, by='k'))
    k = lambda x, y: np.clip((x / .148 + .5 + y / .210 + .5 - 1.35) / .65, 0, 1)
    p = page(.148, .210, 7, 9, .0005, lambda x, y: .0004 + .024 * k(x, y) ** 2)
    g += p.rz(-1.2).mv(.0010, .1055, z).col(X('flyer'), back=C('cream', .5, .9), edge=C('cream', .95, by='k'))
    return stand(g)


@item('magnifier', '放大镜', yaw=24, pitch=14, hold=H('R', (-.0317, -.0015, .0269), (72, -66, -2), boy=(-.0311, .0114, .0294)))
def _():
    g = grp(turned([(0, -.0580, 'cap'), (.0060, -.0580), (.0096, -.0550), (.0100, -.0500), (.0088, -.0480), (.0088, -.0470, 'side'), (.0112, -.0400), (.0118, -.0250), (.0104, -.0050), (.0086, .0200), (.0080, .0380), (.0086, .0390, 'cap'), (.0098, .0410), (.0098, .0450), (.0070, .0480), (.0052, .0560), (.0056, .0600), (.0060, .0660), (0, .0670)], 14)
            .col(C('chestnut!', .2, .9), cap=M('gold')))
    z = .1130
    g += torus(.0475, .0050, 30, 8, ry=.0062).rx(90).mv(0, 0, z).col(M('gold'))
    g += lathe([(0, -.0042), (.0260, -.0030), (.0462, -.0008), (.0462, .0008), (.0260, .0030), (0, .0042)], 28, 60).rx(90).mv(0, 0, z).col('M_Hs_Glass')
    for s in (-1, 1):          # 左上一道反光，正反面各贴一片
        t = lambda u: rad(108 + 62 * u) if s < 0 else rad(170 - 62 * u)
        h = lambda q: .0010 + .0030 * (1 - (q / .0462) ** 2)
        f = lambda u, v: (lambda q: (q * np.cos(t(u)), s * h(q), z + q * np.sin(t(u))))(.0355 + (v - .5) * .0062 * np.sin(np.clip(u, .02, .98) * PI) ** .7)
        g += sheet(f, 7, 1, .0004).col(C('white', .95, by='k'))
    return g


# ---------------------------------------------------------------- 包

@item('bag_school', '学生书包', yaw=28, pitch=14, hold=H('R', (0, -.0308, .0067), (1, 180, -177), 'FIST', (0, -.0201, .0102)))
def _():
    W, z1, z0 = .380, -.046, -.325
    face = lambda z: -.050 + .013 * (z - z0) / (z1 - z0)          # 前脸的 y，下宽上窄
    g = Grp()
    b = extx(roundpoly([(-.050, z0), (.050, z0), (.037, z1), (-.037, z1)], [.012, .012, .016, .016], 2), W - .014, .005, 2)
    b.retag(lambda c, n, t: t if t in ('top', 'bot', 'bev') else 'front' if n[1] < -.9 else 'back' if n[1] > .9 else 'side')
    planar(b, ['front'], ((1, 0, 0), (0, 0, 1)), rect=(-W / 2, z0 - .004, W / 2, z1 + .004))
    planar(b, ['back'], ((-1, 0, 0), (0, 0, 1)), rect=(-W / 2, z0 - .004, W / 2, z1 + .004))
    g += b.col(C('saddle2', .3, .8, lift=.34), front=X('hide'), back=X('hide'))
    # 翻盖：先摊平画好，再从前脸裹过顶
    c = [(-.0215, 0, -.0620), (.0215, 0, -.0620)]
    P = np.vstack([[(face(-.236) - .0018, -.236), (face(-.110) - .0018, -.110)], arc(c[0], .0178, 176, 90, 4)[:, [0, 2]] + [0, .0010], arc(c[1], .0178, 90, 4, 4)[:, [0, 2]] + [0, .0010], [(.0404, -.0740)]])
    L = np.linalg.norm(np.diff(P, axis=0), axis=1).sum()
    S = np.r_[0, .003, .012, .027, .050, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    half = lambda s: (W - .002) / 2 - .046 * (1 - np.sqrt(1 - np.clip(1 - s / .054, 0, 1) ** 2))          # 下面两角是圆的
    v0 = np.linspace(0, 1, len(S))
    f = sheet(lambda u, v: ((u - .5) * 2 * half(np.interp(v, v0, S)), np.interp(v, v0, S), 0 * u), 6, len(S) - 1, .0040, ang=60)
    planar(f, ['front'], ((1, 0, 0), (0, 1, 0)), rect=(-W / 2, -.0005, W / 2, L + .0005))
    g += f.warp(along(P)).opt(ao=.45).col(X('flap'), back=C('saddle2', .2, by='k'), edge=C('saddle', .9, by='k'))
    for x in (-.118, .118):          # 两条扣带，金扣
        P = np.array([(x, face(z) - q, z) for z, q in ((-.292, .0012), (-.262, .0022), (-.243, .0040), (-.232, .0052), (-.200, .0054), (-.150, .0053))])
        g += ribbon(P, .024, .0030, up=(0, -1, 0)).col(C('saddle2', .35, .85), edge=C('saddle', .95, by='k'))
        q = prism(rrect(.036, .030, .006, 2), .0042, .0010, 1, holes=[rrect(.021, .016, .002, 1)]) + tube([(0, -.010, .0034), (0, .010, .0048)], .0016, 5) + stud(.0032, .0030).mv(0, .036, -.0004)
        g += q.rx(90).mv(x, face(-.214) - .0062, -.214).col(M('gold'))
    # 提手：横的一截够四根手指，底下留出一个拳头
    P = np.array([(.071, 0, -.0480), (.071, 0, -.0320), (.0655, 0, -.0125), (.050, 0, -.0010), (.026, 0, 0)])
    top = tube(catmull(np.vstack([P * [-1, 1, 1], P[::-1]]), 2, False), .0064, 8, scale=np.interp(np.linspace(-1, 1, 19), [-1, -.7, -.4, .4, .7, 1], [.80, .82, 1, 1, .82, .80])).col(C('saddle2', .3, .95))
    for x in (-.071, .071):
        g += rbox(.044, .030, .0034, .008, .0010, 2, 1).mv(x, 0, -.0440).col(C('saddle2', .4, .8, lift=.3))
        g += torus(.0088, .0026, 12, 6).rx(90).mv(x, 0, -.0365).col(M('gold'))
        for k in (-.0165, .0165):
            g += stud(.0030, .0022, n=8).mv(x + k, 0, -.0408)
    # 小吊饰：挂绳、星星、小鲸鱼
    y = -.0485
    g += tube(catmull([(-.0790, -.0060, -.0330), (-.0830, -.0300, -.0400), (-.0840, y + .0010, -.0580), (-.0830, y, -.0760)], 3, False), .0011, 5).col(C('cream', .5, .95))
    q = prism(catmull(star(5, .0150, .0088), 2), .0050, .0014, 1).mv(0, 0, -.0025).col(C('yellow!', .35, .95, by='z'))
    g += stand(q).rz(4).mv(-.0830, y, -.0890)
    g += tube([(-.0828, y, -.1010), (-.0820, y, -.1150)], .0010, 5).col(C('cream', .7, by='k'))
    q = prism(whale2d(.034, 2), .0066, .0016, 1).mv(0, 0, -.0033).col(C('sky', .30, .95, lift=.3)) + ell(.0015, .0015, .0008, 7, 4).mv(-.0150, .0004, .0034).col(C('ink', .2, .4))
    return (g + stand(q).mv(-.0810, y, -.1210)).mv(0, 0, -.008) + top


@item('briefcase', '公文包', yaw=28, pitch=14, hold=H('R', (0, -.0308, .0067), (1, 180, -177), 'FIST', (0, -.0201, .0102)))
def _():
    """上班的人拎的：比书包宽、扁，深蓝灰的皮面，翻盖盖住上半截，正中一颗金锁，前脸下面一道拉链袋。提手和书包一样粗细高低，拿法通用。"""
    W, z1, z0 = .405, -.046, -.318
    face = lambda z: -.038 + .008 * (z - z0) / (z1 - z0)
    g = Grp()
    b = extx(roundpoly([(-.038, z0), (.038, z0), (.030, z1), (-.030, z1)], [.008, .008, .013, .013], 2), W - .012, .005, 2)
    g += b.col(C('navy2', .25, .75, lift=.30))
    # 翻盖：前脸上半截裹过顶，压在后面
    c = [(-.0150, 0, -.0590), (.0150, 0, -.0590)]
    P = np.vstack([[(face(-.186) - .0018, -.186), (face(-.105) - .0018, -.105)], arc(c[0], .0172, 176, 90, 4)[:, [0, 2]] + [0, .0010], arc(c[1], .0172, 90, 4, 4)[:, [0, 2]] + [0, .0010], [(.0332, -.0740)]])
    S = np.r_[0, .003, .012, .027, .050, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    half = lambda s: (W - .002) / 2 - .020 * (1 - np.sqrt(1 - np.clip(1 - s / .024, 0, 1) ** 2))
    v0 = np.linspace(0, 1, len(S))
    f = sheet(lambda u, v: ((u - .5) * 2 * half(np.interp(v, v0, S)), np.interp(v, v0, S), 0 * u), 8, len(S) - 1, .0040, ang=60)
    g += f.warp(along(P)).opt(ao=.45).col(C('dusk3', .20, .80, lift=.22), back=C('navy2', .2, by='k'), edge=C('dusk2', .75, by='k'))
    # 翻盖沿边一道浅色缝线，前脸下面的拉链袋
    P = np.array([(x, face(z) - .0044, z) for x, z in ((-.188, -.112), (-.188, -.166), (-.176, -.178), (.176, -.178), (.188, -.166), (.188, -.112))])
    g += tube(P, .0008, 4).col(C('dusk', .55, .95))
    g += rbox(.300, .0030, .0070, .0028, .0008, 2, 1).mv(0, face(-.232) - .0006, -.232).col(C('dusk2', .35, .85))
    g += tube([(-.146, face(-.232) - .0026, -.232), (.146, face(-.232) - .0026, -.232)], .0011, 5).col(M('gold'))
    g += rbox(.0060, .0026, .0170, .0020, .0008, 2, 1).mv(-.140, face(-.243) - .0030, -.2425).col(M('gold'))
    # 正中的锁：一块圆角金牌，中间一颗按钮
    q = prism(rrect(.034, .040, .007, 2), .0046, .0012, 1) + stud(.0072, .0030).mv(0, -.004, .0046) + rbox(.0030, .0070, .0016, .0008, .0004, 1, 1).mv(0, .0105, .0050)
    g += q.rx(90).mv(0, face(-.182) - .0040, -.182).col(M('gold'))
    # 提手和书包同一条线
    P = np.array([(.071, 0, -.0480), (.071, 0, -.0320), (.0655, 0, -.0125), (.050, 0, -.0010), (.026, 0, 0)])
    top = tube(catmull(np.vstack([P * [-1, 1, 1], P[::-1]]), 2, False), .0064, 8, scale=np.interp(np.linspace(-1, 1, 19), [-1, -.7, -.4, .4, .7, 1], [.80, .82, 1, 1, .82, .80])).col(C('navy2', .3, .95))
    for x in (-.071, .071):
        g += rbox(.044, .026, .0034, .008, .0010, 2, 1).mv(x, 0, -.0420).col(C('dusk3', .4, .8, lift=.3))
        g += torus(.0088, .0026, 12, 6).rx(90).mv(x, 0, -.0365).col(M('gold'))
    return g.mv(0, 0, -.008) + top


def strap(P, k, w, th, c, web):
    """双肩包的背带。P 是右肩那条的中心线，Unity 坐标、从上胸骨算起；前 k 个点是垫肩，后面是细带子。左右各一条，宽面贴着身体。"""
    P = np.array([(x, -z, y) for x, y, z in P])
    up = lambda Q: Q - np.stack([Q[:, 0] * .55, 0 * Q[:, 0] + .005, np.clip(Q[:, 2], -.2, .055)], 1)
    A, B = catmull(P, 2, False)[:2 * k - 1], catmull(P[k - 2:], 3, False)[2:]
    g = grp(sweep(rrect(w, th, th * .42, 1), A, up=up(A), scale=np.r_[.80, np.ones(len(A) - 2), .72], sy=np.r_[1, np.ones(len(A) - 2), .7], ang=50).col(c))
    g += sweep(rrect(w * .44, .0028, .0008, 1), B, up=up(B)).col(web)
    i = np.argmin(np.linalg.norm(B - A[-1], axis=1))
    g += sweep(rrect(w * .66, th * .95, .002, 1), B[i:i + 2], up=up(B[i:i + 2])).col(C('navy2', .4, .9))
    return g + g.c().sc(-1, 1, 1)


def pack(w, h, d, rb, rt, c, dark, trim, zy):
    """双肩包的主体，躺着做：+Y 是上，+Z 是离开后背的方向。主仓、滚边、拉链、提环。"""
    O = roundpoly([(-w / 2, 0), (w / 2, 0), (w * .47, h), (-w * .47, h)], [rb, rb, rt, rt], 5)
    g = grp(puff(O, [(.024, 0), (.007, .007), (0, d * .22), (0, d * .56), (.006, d * .78), (.022, d * .93), (min(rb, rt) - .008, d)]).col(C(c, .20, .95), bot=C(dark, .4, .8)))
    g += tube(np.c_[inset(O, .0040), np.full(len(O), d * .765)], .0034, 5, closed=True).col(C(trim, .4, .95))
    e = w / 2 * (1 - .06 * zy / h)
    Z = np.vstack([(e, zy), O[12:], (-e, zy)])
    n = unit(np.c_[np.gradient(Z, axis=0)[:, ::-1] * [1, -1], 0 * Z[:, 0]])
    Z = np.c_[Z, np.full(len(Z), d * .40)] + n * .0006
    g += ribbon(Z, .0130, .0016, up=n).col(C(dark, .45, .9), edge=C(dark, .9, by='k'))
    Z[0], Z[-1] = Z[0] * .98 + Z[1] * .02, Z[-1] * .98 + Z[-2] * .02
    g += tube(Z + n * .0008, .0013, 4, up=n).col(C(trim, .8, by='k'))
    return g + tube(catmull([(-.026, h - .005, .016), (-.023, h + .017, .016), (0, h + .024, .016), (.023, h + .017, .016), (.026, h - .005, .016)], 2, False), .0050, 6).col(C(dark, .4, .95))


def onback(g, y, z):
    """躺着做好的包背到身后：贴背那面在 y，底边在 z。"""
    return stand(g).rz(180).mv(0, y, z)


@item('backpack_kid', '小孩双肩书包', yaw=25, pitch=12, pose=(('z', 180),), hold=H('chest', (0, 0, 0), (0, 0, 0), 'SOFT'))
def _():
    d = .112
    g = pack(.250, .290, d, .055, .105, 'melon', 'melon2', 'cream', .105)
    g += puff(roundpoly([(-.088, .018), (.088, .018), (.083, .140), (-.083, .140)], .036, 4), [(0, .075), (0, d + .010), (.007, d + .021), (.022, d + .029)]).col(C('melon', .30, .95))
    for x in (-.124, .124):
        g += ell(.020, .046, .034, 10, 6).mv(x, .070, .052).col(C('melon2', .3, .9))
    g += tube([(-.060, .1385, d + .013), (0, .1400, d + .0135), (.060, .1385, d + .013)], .0022, 5).col(C('cream', .8, by='k'))
    g += prism(whale2d(.098, 2), .0042, .0010, 1).mv(-.004, .072, d + .0286).col(C('azure', .25, .95, lift=.3))
    g += prism(catmull([(-.056, -.004), (-.030, -.016), (.004, -.020), (.022, -.014), (.004, -.026), (-.022, -.0285), (-.044, -.022)], 2), .0012).mv(-.004, .072, d + .0326).col(C('white', .9, by='k'))
    g += cyl(.0038, .0014, n=9).mv(-.042, .076, d + .0326).col(C('ink', .3, by='k'))
    g += prism(catmull(star(5, .0170, .0100), 2), .0060, .0016, 1).rz(12).mv(.066, .1250, d + .0170).col(C('yellow!', .4, .95))
    g = onback(g, .094, -.205)
    return g + strap([(.052, .078, -.104), (.058, .128, -.060), (.062, .142, -.010), (.066, .118, .050), (.070, .070, .080), (.073, .010, .094), (.076, -.045, .092), (.092, -.090, .070), (.108, -.115, .020), (.104, -.135, -.040), (.085, -.150, -.104)],
                     7, .037, .011, C('melon2', .35, .95), C('cream', .4, .8))


@item('backpack_teen', '学生双肩包', yaw=25, pitch=12, pose=(('z', 180),), hold=H('chest', (0, 0, 0), (0, 0, 0), 'SOFT'))
def _():
    d = .132
    g = pack(.300, .430, d, .048, .090, 'dusk', 'dusk3', 'dusk3', .200)
    O = roundpoly([(-.1515, -.0015), (.1515, -.0015), (.1500, .085), (-.1500, .085)], [.0490, .0490, 0, 0], 5)          # 皮底

    def boot(i, z):
        Q = inset(O, i)
        Q[O[:, 1] > .08, 1] = .085
        return np.c_[Q, np.full(len(Q), z)]
    g += skin([boot(i, z) for i, z in ((.022, .003), (.006, .008), (0, d * .22), (0, d * .56), (.0045, d * .785), (.0205, d * .940), (.0400, d + .0016))], None, 'bot', 'top', ang=50).col(C('saddle', .25, .9))
    g += puff(roundpoly([(-.108, .062), (.108, .062), (.104, .222), (-.104, .222)], .030, 4), [(0, .095), (0, d + .010), (.006, d + .020), (.019, d + .026)]).col(C('dusk2', .30, .95))
    g += tube([(-.082, .2205, d + .0125), (0, .2220, d + .0130), (.082, .2205, d + .0125)], .0022, 5).col(C('cream', .8, by='k'))
    g += rbox(.0085, .024, .0036, .002, .0008, 1, 1).rz(8).mv(.074, .2090, d + .0140).col(C('saddle', .5, .95))
    g += prism(rrect(.040, .040, .006, 2), .0034, .0010, 1).rz(45).mv(0, .315, d - .0004).col(C('saddle', .45, .95, lift=.3))
    for y in (-.006, .006):
        g += rbox(.017, .0036, .0006, .0012, 0, 1).mv(0, .315 + y, d + .0028).col(C('ink', .3, by='k'))
    for x, y, r, c in ((-.066, .178, .0145, 'coral!'), (-.036, .160, .0110, 'yellow!')):          # 两枚徽章
        g += cyl(r, .0040, .0014, 14, 1).mv(x, y, d + .0256).col(C(c, .5, .95), top=C(c, .75, by='k'))
    g += prism(catmull(star(5, .0085, .0050), 2), .0008).mv(-.066, .178, d + .0294).col(C('white', .95, by='k'))
    g = onback(g, .100, -.295)
    return g + strap([(.060, .104, -.110), (.078, .161, -.069), (.085, .175, -.007), (.091, .144, .058), (.094, .084, .097), (.097, .016, .111), (.099, -.051, .105), (.114, -.106, .077), (.132, -.140, .020), (.130, -.165, -.045), (.112, -.190, -.108)],
                     7, .046, .012, C('dusk2', .35, .95), C('dusk3', .4, .8))


@item('bag_paper', '时装店纸袋', yaw=30, pitch=16, hold=H('R', (0, -.0344, .0088), (1, 180, -177), 'FIST', (0, -.0130, .0184)))
def _():
    W, D, HB, z1 = .32, .11, .26, -.115        # 宽、深、高、袋口离手多远
    z0 = z1 - HB
    g = Grp()
    fold = lambda k: .001 + .026 * k ** 1.5          # 侧边的风琴褶越往上越往里折

    def ring(k, i):
        """第 k（0 底 1 口）高处的一圈，i 是往里收的纸厚。"""
        w, d, z, q = W / 2 - i, D / 2 - i, z0 + HB * k, .004 * math.sin(k * 3.1)
        b = d + q - .010 * k
        P = [(-w, -b), (-w / 3, -b - q), (w / 3, -b - q), (w, -b), (w - fold(k), 0), (w, b), (w / 3, b + q), (-w / 3, b + q), (-w, b), (-w + fold(k), 0)]
        return np.c_[np.array(P), np.full(10, z)]
    ks = (.012, .25, .5, .75, 1)          # 里外两层分段要一样，不然扭着的侧面会互相穿出来
    p = skin([ring(0, .003)] + [ring(k, 0) for k in ks] + [ring(k, .0014) for k in ks[::-1]], ['bev'] + ['side'] * 4 + ['rim'] + ['in'] * 4, 'bot', 'floor', ang=24)
    p.retag(lambda c, n, t: t if t != 'side' else 'front' if n[1] < -.8 else 'back' if n[1] > .8 else 'side')
    planar(p, ['front'], ((1, 0, 0), (0, 0, 1)), rect=(-W / 2, z0, W / 2, z1))
    planar(p, ['back'], ((-1, 0, 0), (0, 0, 1)), rect=(-W / 2, z0, W / 2, z1))
    g += p.col(C('aqua', .30, .62), front=X('boutique'), back=X('boutique'), side=C('aqua', .25, .7), rim=C('white', .8, by='k'), **{'in': C('mint', .15, .6)}, floor=C('aqua', .1, by='k'), bev=C('aqua', .2, .3))
    # 衬纸从袋口冒出来
    for i, (y, x0, x1, h, c) in enumerate(((.018, -.112, .050, .040, 'blush'), (-.006, -.050, .112, .052, 'pink'), (-.024, -.108, .020, .030, 'white'))):
        def f(u, v, y=y, x0=x0, x1=x1, h=h, w=.0484 if i == 0 else -.0484, i=i):      # 下沿贴着袋壁，往上收到中间
            peak = .62 + .26 * np.sin(u * 9 + i * 1.3) + .12 * np.sin(u * 23 + i)
            return x0 + (x1 - x0) * u + .008 * np.sin(v * 3 + i), w + (y - .012 * (i - 1) - w) * v + .007 * np.sin(u * 17 + i) * v, z1 - .045 + (h + .045) * v * peak
        g += sheet(f, 12, 2, .0009, ang=25).col(C(c, .25, .95, rng=(z1 - .04, z1 + .05)), edge=C(c, .95, by='k'))
    # 两根绳提手在手里合拢，绳头穿进金属扣眼
    for s in (-1, 1):
        y = s * (D / 2 - .0095)
        P = np.array([(-.062, y - s * .004, z1 - .020), (-.062, y + s * .0042, z1 - .013), (-.0605, y + s * .0045, z1 + .008), (-.0545, s * .022, -.050), (-.0455, s * .0055, -.0130), (-.0340, s * .0033, -.0010), (-.0120, s * .0033, 0)])
        g += tube(catmull(np.vstack([P, P[::-1] * [-1, 1, 1]]), 3, False), .0034, 7).col(C('navy', .25, .9))
        for x in (-.062, .062):
            g += torus(.0062, .0018, 12, 5).rx(90).mv(x, y + s * .0010, z1 - .0195).col(M('gold'))
    return g


@item('bag_shopping', '便利店塑料袋', yaw=26, pitch=14, hold=H('R', (0, -.0233, .0033), (1, 180, -177), 'FIST', (0, -.0197, .0195)))
def _():
    g, z0 = Grp(), -.4005
    K = np.array([(-.402, .100, .058, 0), (-.399, .121, .075, .01), (-.386, .131, .085, .02), (-.345, .137, .091, .03), (-.295, .137, .090, .04), (-.248, .130, .078, .07), (-.208, .120, .056, .12), (-.176, .109, .030, .22), (-.156, .099, .012, .30)]).T

    def film(t, z, o=0):
        """袋子表面上角度 t、高 z 的点，o 是再往外多少。越靠袋口越扁、褶子越深。"""
        a, b, k = (np.interp(z, K[0], q) for q in K[1:])
        c, r = (np.sign(q) * np.abs(q) ** .8 for q in (np.cos(t), np.sin(t))), k * (.6 * np.sin(6 * t + 1) + .4 * np.sin(13 * t))
        x, y = c
        return (a + o) * x * (1 + r * .3), (b + o) * y * (1 + r), z + np.clip((z + .226) / .070, 0, 1) ** 2 * (.010 - .034 * (1 - x * x))          # 袋口中间往下坠、两头往上接提手
    t = np.arange(28) / 28 * TAU
    ring = lambda z, o=0: np.stack(film(t, z, o), 1)
    g += skin([ring(z) for z in K[0][:6]] + [ring(-.2355, -.0006)], None, 'side', 'side', ang=34).col('M_Hs_GlassFilm')
    for a in (0, 180):          # 两侧的折边，透明的袋子靠它们看出轮廓
        g += sheet(lambda u, v: film(np.radians(a + (u - .5) * (.6 + 6 * np.clip(v, 0, 1) ** .7)), -.394 + .160 * v, .0010), 1, 6, .0008).col(C('white', .85, by='k'))
    # 上半截和两束提手攒在一起，就不透了；底下两道色条
    z = (-.236, -.226, -.221, -.216, -.206, -.180, -.156)
    g += skin([ring(q) for q in z] + [ring(q, -.0012) for q in (-.156, -.180, -.206, -.236)], ['teal', 'side', 'orange'] + ['side'] * 8, loop=True, ang=30).col(C('white', .35, .95), teal=C('teal', .7, by='k'), orange=C('orange', .7, by='k')).opt(ao=.5)
    Q = np.array([(-.084, .0110, -.172, .0235, .0040), (-.082, .0110, -.146, .0235, .0044), (-.074, .0100, -.114, .0215, .0044), (-.0615, .0075, -.066, .0155, .0046), (-.0480, .0040, -.022, .0092, .0046), (-.0330, .0028, -.0020, .0054, .0046), (0, .0028, 0, .0046, .0046)])
    Q = np.vstack([Q, Q[-2::-1] * [-1, 1, 1, 1, 1]])
    for s in (-1, 1):
        g += sweep(circle(1, 8), Q[:, :3] * [1, s, 1], up=(0, 1, 0), scale=Q[:, 3], sy=Q[:, 4], ang=30).col(C('white', .35, .95)).opt(ao=.5)
    # 里面：瓶装茶、汽水、薯片、饭团、牛奶、一盒饼干棒
    g += turned([(0, 0), (.0285, 0), (.0310, .006), (.0310, .052), (.0288, .058), (.0310, .064), (.0310, .070, 'label'), (.0312, .071), (.0312, .118), (.0310, .119, 'side'), (.0262, .150), (.0140, .172), (.0140, .180, 'cap'), (.0158, .181), (.0158, .197), (.0142, .199), (0, .199)], 12).mv(-.080, .006, z0).col(C('leaf!', .2, .9), label=C('cream', .8, by='k'), cap=C('white', .4, .9))
    g += turned([(0, 0, 'lid'), (.0200, 0), (.0262, .008, 'side'), (.0262, .042, 'wave'), (.0262, .066, 'side'), (.0262, .108, 'lid'), (.0215, .117), (.0215, .119), (.0195, .119), (.0190, .117), (0, .117)], 14).mv(-.012, -.026, z0).col(C('rose!', .25, .85), wave=C('white', .85, by='k'), lid=M('steel'))

    def bag(u, v):          # 薯片袋：四边压扁，中间鼓
        k = (np.sin(np.clip(u, 0, 1) * PI) * np.sin(np.clip(v, 0, 1) * PI)) ** .55
        return (u - .5) * (.122 - .012 * np.sin(v * PI)), k, (v - .5) * .160
    for s in (-1, 1):
        g += sheet(lambda u, v: (lambda x, k, z: (-x * s, s * (.0005 + .022 * k), z))(*bag(u, v)), 6, 7, .0010).rx(-7).rz(-9).mv(.062, .026, z0 + .083).col(X('crisps', flip=s > 0), back=C('orange', .3, by='k'), edge=C('melon2', .7, by='k'))
    q = roundpoly([(-.037, 0), (.037, 0), (0, .066)], [.008, .008, .010], 3)
    g += prism(q, .026, .003, 1).rx(90).rz(8).mv(.052, -.036, z0).col(C('white', .5, .95))
    g += prism(roundpoly([(-.013, -.0012), (.013, -.0012), (.013, .030), (-.013, .030)], .002, 1), .0290, .0008, 1).rx(90).rz(8).mv(.052, -.0345, z0).col(C('ink', .3, .8))
    g += rbox(.052, .052, .080, .003, .001, 1, 1).mv(-.018, .036, z0).col(C('sky', .4, .9), front=C('sky', .4, .9))
    g += extx([(-.0255, 0), (.0255, 0), (.0025, .026), (.0025, .036), (-.0025, .036), (-.0025, .026)], .0510).mv(-.018, .036, z0 + .0795).col(C('white', .5, .95))
    g += rbox(.046, .016, .128, .001, .0006, 1, 1).rx(6).rz(-10).mv(-.062, -.046, z0 + .001).col(C('pink!', .3, .9), side=C('pink', .4, .8))
    return g
