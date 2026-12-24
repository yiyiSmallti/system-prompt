"""ChatGPT：四条链。悬链线弧长 0.80 m、跨 0.56 m，画在 XZ 平面里，正面朝 -Y。

原点在右手端那只大环的中心（右手握这里），弧往 +X 走，左手端大环在 (SPAN, 0, 0)。
每个单元的内长略大于间距，相邻单元的环丝互相穿在对方孔里、留一点缝，是真的扣着。
"""
from .mesh import *
from .paint import *

TEX = 'chain.png'
SIZE = (1024, 512)
SV, GM, SC, TS, GL = 'M_Chain_Silver', 'M_Chain_Gem', 'M_Chain_Scale', 'M_Chain_Silk', 'M_Chain_Glow'
MATS = {
    SV: dict(kind='opaque', color='#FFFFFF', shade='#B9B4E4', tex=TEX, night=0),
    GM: dict(kind='opaque', color='#FFFFFF', shade='#A892E6', tex=TEX, night=0.5),
    SC: dict(kind='opaque', color='#FFFFFF', shade='#A596EC', tex=TEX, night=0),
    TS: dict(kind='opaque', color='#FFFFFF', shade='#B0A8DC', tex=TEX, night=0),
    GL: dict(kind='lamp', color='#FFFFFF', shade='#B79CFF', tex=TEX, night=2.0),
}
LOOK = {SV: dict(gloss=0.9, sharp=0.95), GM: dict(gloss=1.0, sharp=0.95, rim=0.6), SC: dict(gloss=0.5), TS: dict(gloss=0.0, rim=0.2), GL: dict(line=0.0)}
LAYOUT = {'skirt': (300, 150), 'cap': (200, 80), 'scale': (150, 170), 'head': (180, 240), 'orb': (110, 110), 'crystal': (170, 220), 'clear': (110, 140), 'petal': (130, 130), 'blade': (120, 240)}

SPAN, LEN = 0.56, 0.80
AO = {k: dict(reach=0.013, ao=0.62) for k in ('chain_silver', 'chain_amethyst', 'chain_tassel', 'chain_dragon')}   # 链环只看贴身的遮挡，不然整条发灰
WIRE = [(0, '#DCDFEE'), (0.18, '#E6E8F4'), (0.28, '#FFFFFF'), (0.47, '#FFFFFF'), (0.55, '#DDE0EF'), (0.67, '#C4C7E2'), (0.76, '#A0A3CC'), (0.87, '#C8CBE4'), (1, '#DCDFEE')]


def paint_atlas(A):
    # 流苏裙：竖丝，亮暗相间，下端更紫
    c = Cv(300, 150, '#F3F2FB')
    r = np.random.RandomState(4)
    for x in range(0, 300, 5):
        col = ('#FFFFFF', '#DDDBF0', '#C6C2E6', '#FFFFFF', '#B7B1DE')[r.randint(5)]
        c.line([(x + 1, 0), (x + 1 + r.uniform(-1, 1), 150)], col, r.uniform(1.6, 3.4))
    c.grad('#A898E0', 0.0, 0.55, 'v')
    c.wash('#8478C4', lambda m: m.rect(0, 0, 300, 12), 6, 0.55)
    A.put('skirt', c)
    c = Cv(200, 80, '#D5D8E8')
    c.grad('#FFFFFF', 0.9, 0.0, 'v')
    c.grad('#8A86B8', 0.0, 0.7, 'v')
    for x in range(0, 200, 25):
        c.poly([(x, 66), (x + 12.5, 18), (x + 25, 66)], None, '#8E88C4', 2.4)
        c.circle(x + 12.5, 52, 4, '#8E7FC8')
    c.rect(0, 4, 200, 9, '#9691C0')
    c.rect(0, 69, 200, 74, '#FFFFFF')
    A.put('cap', c)
    # 龙鳞
    c = Cv(150, 170, '#8F68EA')
    c.grad('#F1E4FF', 0.95, 0.0, 'v', power=1.3)
    c.grad('#3A2196', 0.0, 0.90, 'v')
    c.wash('#FF9CE0', lambda m: m.poly([(0, 30), (40, 10), (30, 110), (0, 130)]), 12, 0.35)
    c.wash('#6FC8FF', lambda m: m.poly([(150, 30), (112, 10), (120, 110), (150, 130)]), 12, 0.35)
    for i in range(-3, 9):
        for d in (-1, 1):
            c.line([(75 + d * (i * 26 - 100), 0), (75 + d * (i * 26 + 30), 170)], '#7A55D6', 1.8)
    c.wash('#FFFFFF', lambda m: m.poly([(75, 6), (58, 90), (75, 164), (80, 90)]), 1.5, 0.85)
    c.wash('#43289E', lambda m: m.poly([(76, 6), (96, 90), (76, 164), (82, 90)]), 2.0, 0.55)
    A.put('scale', c)
    # 龙头背面（从上往下看的一张脸）：b=1 是后颈，b=0 是鼻尖
    c = Cv(180, 240, '#A888F0')
    c.grad('#EDE2FF', 0.0, 0.85, 'v')
    c.wash('#4A2FA8', lambda m: (m.poly([(0, 0), (52, 0), (34, 120), (56, 240), (0, 240)]), m.poly([(180, 0), (128, 0), (146, 120), (124, 240), (180, 240)])), 12, 0.55)
    for y in range(6, 130, 20):
        for x in range(-1, 9):
            cx = x * 24 + (12 if (y // 20) % 2 else 0)
            c.poly([(cx - 12, y), (cx, y + 20), (cx + 12, y)], None, '#6E4ED0', 2)
    c.wash('#FFFFFF', lambda m: m.taper([(90, 4), (90, 120), (90, 226)], 12, 5), 1.5, 0.9)
    for s in (-1, 1):
        c.wash('#4B3E92', lambda m: m.taper([(90 + s * 58, 112), (90 + s * 30, 134)], 11, 6), 2, 0.9)
        c.circle(90 + s * 19, 214, 5.5, '#4B3E92')
        c.wash('#7A69C6', lambda m: m.line([(90 + s * 22, 142), (90 + s * 18, 200)], 4), 1.5, 0.8)
    A.put('head', c)
    n = 110
    c = Cv(n, n, '#6A3BE0')
    for i in range(16):
        t = i / 15
        c.circle(55, 55, 54 * (1 - 0.86 * t), mix('#7A45F0', '#FBF3FF', t ** 0.9))
    A.put('orb', c)
    # 紫水晶：横向是切面明暗，纵向是根部深、尖端亮
    c = Cv(170, 220, '#9A6BE8')
    c.grad('#F4E6FF', 0.95, 0.0, 'v', power=0.75)
    c.grad('#4B2BA6', 0.0, 0.80, 'v')
    for x, w_, col, a in ((0, 26, '#6A45CC', 0.55), (38, 18, '#FFFFFF', 0.50), (70, 24, '#7E55DC', 0.45), (108, 14, '#FFFFFF', 0.75), (136, 26, '#5A38B8', 0.50)):
        c.wash(col, lambda m: m.poly([(x, 0), (x + w_, 0), (x + w_ + 10, 220), (x + 10, 220)]), 1.2, a)
    for p in ([(20, 150), (60, 96), (92, 128)], [(104, 60), (134, 90), (120, 140)]):
        c.wash('#FFFFFF', lambda m: m.line(p, 2), 0.6, 0.55)
    A.put('crystal', c)
    c = Cv(110, 140, '#DDE6FA')
    c.grad('#FFFFFF', 0.95, 0.0, 'v')
    c.grad('#A79CE0', 0.0, 0.8, 'v')
    for x, w_, col, a in ((0, 18, '#B7B2EA', 0.7), (30, 12, '#FFFFFF', 0.9), (58, 18, '#C6C8F4', 0.7), (88, 12, '#FFFFFF', 0.8)):
        c.wash(col, lambda m: m.rect(x, 0, x + w_, 140), 1.0, a)
    A.put('clear', c)
    # 玫瑰花瓣
    c = Cv(130, 130, '#F6F4FC')
    c.grad('#FFFFFF', 0.9, 0.0, 'v')
    c.grad('#A99DDC', 0.0, 0.85, 'v', power=1.4)
    for s_ in (0, 130):
        c.wash('#6F63B4', lambda m: m.taper([(s_, 0), (s_, 130)], 16, 8), 7, 0.75)
    c.wash('#FFFFFF', lambda m: m.taper([(50, 10), (56, 70), (60, 120)], 18, 6), 7, 0.8)
    A.put('petal', c)
    c = Cv(120, 240, '#E4E4F2')
    c.grad('#FFFFFF', 0.9, 0.0, 'v')
    c.wash('#8E86C8', lambda m: m.poly([(60, 0), (120, 0), (120, 240), (60, 240)]), 2, 0.60)
    c.wash('#FFFFFF', lambda m: m.taper([(58, 0), (56, 120), (60, 236)], 7, 2), 1, 1.0)
    for y in range(30, 230, 34):
        c.poly([(60, y), (72, y + 13), (60, y + 26), (48, y + 13)], None, '#7A6CC4', 2.6)
    A.put('blade', c)


# ------------------------------------------------------------------ 悬链线与排布

class Arc:
    def __init__(s, span=SPAN, ln=LEN):
        lo, hi = 0.01, 5.0
        for _ in range(80):
            u = (lo + hi) / 2
            lo, hi = (u, hi) if math.sinh(u) / u < ln / span else (lo, u)
        s.a, s.span, s.ln, s.u = span / (2 * u), span, ln, u

    def at(s, l):
        t = (l - s.ln / 2) / s.a
        return v3(s.span / 2 + s.a * math.asinh(t), 0, s.a * math.sqrt(1 + t * t) - s.a * math.cosh(s.u))


ARC = Arc()


def lay(inner, l0, l1, slack=0.955):
    """inner: 每个单元的内长。把它们从弧长 l0 排到 l1，返回 [(中心, X 轴, 弧长参数)]；返回的压缩率必须落在 slack±。"""
    c = np.array(inner) * slack
    k = (l1 - l0) / c.sum()
    if not 0.93 / slack <= k <= 0.985 / slack:
        raise RuntimeError(f'链节数不合适：间距/内长 = {k * slack:.3f}')
    L = l0 + np.concatenate([[0], np.cumsum(c * k)])
    out = []
    for a, b in zip(L, L[1:]):
        p, q = ARC.at(a), ARC.at(b)
        out.append(((p + q) / 2, unit(q - p), ((a + b) / 2 - l0) / (l1 - l0)))
    return out


def place(parts, o, X, roll=0.0):
    """局部：X 沿链、-Y 朝前、Z 朝弧内侧。先绕 X 转 roll 再摆上去。"""
    Y = np.array([0, 1.0, 0])
    Z = np.cross(X, Y)
    for p in parts:
        if roll:
            p.rot('x', roll)
        p.frame(o, X, Y, Z)
    return parts


def torus(R, r, n, m, mat, rect, plane='xz', name='ring', phase=0.0):
    pts = [(R * math.cos(phase + TAU * i / n), 0, R * math.sin(phase + TAU * i / n)) for i in range(n)]
    p = tube(pts, r, m, mat, rect, closed=True, up=(0, 1, 0), ang=80, name=name)
    return p.rot('x', 90) if plane == 'xy' else p


LUG, LUGR = 0.0056, 0.0014


def lug_at(x, R, r, a=35):
    """耳环焊在握环外侧斜下方。返回 (耳环圆心, 挂东西的接触高度)。"""
    d, t, s = R + r * 0.7 + LUG, math.radians(a), -1 if x < SPAN / 2 else 1
    c = v3(x + s * d * math.sin(t), 0, -d * math.cos(t))
    return c, float(c[2]) - LUG + LUGR


def endrings(A, R, r, n=22, m=6, lugs=()):
    """两端的大环：手握（穿指头）的地方。lugs: 哪几端要焊耳环。"""
    w = A.ramp('wire', WIRE)
    P = []
    for x in (0, SPAN):
        P.append(torus(R, r, n, m, SV, w, name='gripring').move(x, 0, 0))
        if x in lugs:
            P.append(torus(LUG, LUGR, 10, 4, SV, w, name='lug').move(*lug_at(x, R, r)[0]))
    return P


def hang_links(A, x, z0, n, L, W, d, mat=SV, seg=10, sides=4, slack=0.95):
    """从 (x, z0) 往下垂的一小段竖链，返回 (部件, 末端接触点 z)。第一节正对着大环，之后交替。"""
    w = A.ramp('wire', WIRE)
    P = []
    z = z0
    Li = L - 2 * d
    for i in range(n):
        q = link(L, W, d, seg, sides, mat, w, name='droplink')
        q.rot('x', 90 if i % 2 == 0 else 0).rot('y', 90).move(x, 0, z - Li * slack / 2)
        P.append(q)
        z -= Li * slack
    return P, z


def bail(A, x, z, R, r, plane, n=12, m=5):
    """吊坠顶上的小环，上沿内侧接触点在 z。"""
    w = A.ramp('wire', WIRE)
    q = torus(R, r, n, m, SV, w, name='bail')
    if plane == 'yz':
        q.rot('z', 90)
    return q.move(x, 0, z - R + r + 0.0002)


# ------------------------------------------------------------------ 四条链

def chain_silver(A):
    w, sv = A.ramp('wire', WIRE), A.ramp('silver', SILVER, 8)
    R, r = 0.0190, 0.0030
    P = endrings(A, R, r)
    Lo, Wo, d = 0.0420, 0.0236, 0.0060
    Li = Lo - 2 * d
    l0 = R - r - 0.0004
    seq = [Li] * 27
    for i, (o, X, t) in enumerate(lay(seq, l0, LEN - l0)):
        P += place([link(Lo, Wo, d, 12, 6, SV, w)], o, X, 90 if i % 2 == 0 else 0)
    # 吊坠：银水滴，腰上嵌一粒小白晶
    for x in (0, SPAN):
        D, z = hang_links(A, x, -l0, 2, 0.0200, 0.0124, 0.0030)
        P += D
        P.append(bail(A, x, z, 0.0052, 0.0014, 'yz'))
        z -= 0.0120
        P.append(lathe([(SV, sv), (0, z + 0.0030), (0.0036, z + 0.0024), (0.0042, z), (0.0030, z - 0.0016), (0.0056, z - 0.0080), (0.0098, z - 0.0180), (0.0120, z - 0.0270), (0.0112, z - 0.0340), (0.0074, z - 0.0392), (0, z - 0.0410)], 14, ang=50, name='drop').move(x, 0, 0))
        P.append(lathe([(SV, w), (0.0112, z - 0.0234), (0.0134, z - 0.0250), (0.0134, z - 0.0266), (0.0112, z - 0.0282)], 16, ang=60, name='dropband').move(x, 0, 0))
        g = gem(0.0046, 0.0030, 0.0016, 8, GM, A['clear'], table=0.55, name='chip').rot('x', 90).move(x, -0.0128, z - 0.0258)
        P.append(g)
    return P


def prongs(A, zc, r0, r1, h, n, rad, tip=0.55, phase=0.0, sgn=1, mat=SV):
    """爪镶：从盖子边沿伸出来扣住宝石的几根爪。"""
    w = A.ramp('wire', WIRE)
    P = []
    for i in range(n):
        a = phase + TAU * i / n
        u = np.array([math.cos(a), math.sin(a), 0])
        pts = [u * r0 + v3(0, 0, zc), u * r1 + v3(0, 0, zc - sgn * h * 0.45), u * (r1 * 0.98) + v3(0, 0, zc - sgn * h)]
        P.append(tube(pts, [rad, rad, rad * tip], 3, mat, w, up=u, name='prong'))
    return P


def chain_amethyst(A):
    w, sv, cr = A.ramp('wire', WIRE), A.ramp('silver', SILVER, 8), A['crystal']
    R, r = 0.0190, 0.0030
    P = endrings(A, R, r, 18, lugs=(0, SPAN))
    Lo, Wo, d = 0.0322, 0.0186, 0.0046
    Li = Lo - 2 * d
    Lc, rl, dl = 0.0500, 0.0048, 0.0032               # 水晶单元：内长、端环内半径、环丝
    l0 = R - r - 0.0004
    kinds = 'LLLL' + 'CLLLL' * 5
    seq = [Li if k == 'L' else Lc for k in kinds]
    par = 0
    for k, (o, X, t) in zip(kinds, lay(seq, l0, LEN - l0)):
        if k == 'L':
            P += place([link(Lo, Wo, d, 10, 5, SV, w)], o, X, 90 if par % 2 == 0 else 0)
        else:
            ph = 0 if par % 2 else 90
            q = []
            xe = Lc / 2 - rl
            for s in (-1, 1):
                q.append(torus(rl + dl / 2, dl / 2, 10, 4, SV, w, name='eye').move(s * xe, 0, 0))
            if ph:
                for e in q:
                    e.rot('x', 90)
            h = xe - rl - dl + 0.0008                  # 端环内侧到中心
            g = gem(0.0142, h - 0.0010, h - 0.0010, 8, GM, cr, girdle=0.0070, name='amethyst', phase=math.pi / 8)
            q.append(g.rot('y', 90))
            for s in (-1, 1):
                c = lathe([(SV, sv), (0, h + 0.0012), (0.0038, h + 0.0004), (0.0070, h - 0.0050), (0.0072, h - 0.0066), (0, h - 0.0058)], 8, ang=45, name='cap')
                pr = prongs(A, h - 0.0056, 0.0066, 0.0136, 0.0118, 3, 0.0015, phase=math.pi / 6)
                for e in [c] + pr:
                    e.rot('y', 90 * s)
                q += [c] + pr
            P += place(q, o, X)
        par += 1
    # 吊坠：一簇紫晶柱，银冠托着
    for x in (0, SPAN):
        c, z = lug_at(x, R, r)
        x = float(c[0])
        P.append(bail(A, x, z, 0.0066, 0.0017, 'yz'))
        z -= 0.0132
        q = [lathe([(SV, sv), (0, 0.0024), (0.0032, 0.0012), (0.0090, -0.0035), (0.0104, -0.0053), (0.0106, -0.0096), (0, -0.0080)], 12, ang=42, name='crown')]
        q.append(gem(0.0090, 0.0120, 0.0210, 6, GM, cr, girdle=0.0190, name='crystal', phase=math.pi / 6).move(0, 0, -0.0206))
        for a, sc, tl in ((0.35, 0.45, 24), (2.60, 0.51, -26), (4.40, 0.39, 20)):
            g = gem(0.0110 * sc, 0.0150 * sc, 0.0180 * sc, 6, GM, cr, girdle=0.0230 * sc, name='shard')
            g.move(0, 0, -0.0190 * sc).rot('y', -math.cos(a) * 26).rot('x', math.sin(a) * 26)
            q.append(g.move(0.0069 * math.cos(a), 0.0061 * math.sin(a), -0.0070))
        q += prongs(A, -0.0090, 0.0102, 0.0101, 0.0120, 6, 0.0012)
        q.append(lathe([(GL, A.sw('#C9A6FF')), (0.0103, -0.0062), (0.0113, -0.0072), (0.0103, -0.0082)], 12, ang=60, name='crownglow').tag(occ=False))
        P += move(scale(q, 1.55), x, 0, z)
    return P


def tassel(A, x, z, s, seg=12, big=False):
    """流苏：帽 + 收腰 + 散开的丝裙，底边一长一短。z 是帽顶。"""
    sk, cp, w = A['skirt'], A['cap'], A.ramp('wire', WIRE)
    P = []
    P.append(lathe([(SV, w), (0, z + 0.003 * s), (SV, cp), (0.0060 * s, z), (0.0100 * s, z - 0.0145 * s), (SV, w), (0.0116 * s, z - 0.0166 * s), (0.0072 * s, z - 0.0186 * s)], seg, ang=45, name='tcap').move(x, 0, 0))
    z1 = z - 0.0176 * s
    ln = 0.062 * s
    prof = [(0.0076, 0), (0.0102, 0.14), (0.0120, 0.62), (0.0138, 1.0)]
    rings = []
    n = seg * 2 if big else seg
    for r_, t in prof:
        ring = []
        for i in range(n):
            a = TAU * i / n
            k = 1 - (0.13 if i % 2 else 0) * (0.3 + 0.7 * t)
            dz = (0.10 if i % 2 else 0.0) * ln * t ** 3 + 0.03 * ln * math.sin(i * 2.4) * t ** 3
            ring.append((x + r_ * s * k * math.cos(a), r_ * s * k * math.sin(a), z1 - ln * t + dz))
        rings.append(ring)
    q = loft(rings, TS, lambda a, b: sk(a, 1 - b), cap1=(TS, A.sw('#7E74B4')), ang=30, name='tskirt')
    P.append(q.tag(wind=lambda p, z1=z1, ln=ln: 0.30 * min(1, max(0, (z1 - p[2]) / ln)) ** 1.5))
    return P


def rose(A, x, y, z, s):
    """银玫瑰结：四层花杯套着，杯口按花瓣起伏，外层更平更开。朝 -Y。"""
    pt = A['petal']
    P = []
    for li, (n, r0, r1, h0, h1, k) in enumerate(((5, 0.30, 1.00, -0.10, 0.10, 0.16), (5, 0.24, 0.80, -0.02, 0.34, 0.15), (4, 0.18, 0.56, 0.06, 0.52, 0.14), (3, 0.10, 0.31, 0.16, 0.66, 0.12))):
        seg = n * 4
        out, inn = [], []
        for t, bul in ((0.0, 0.0), (0.55, 0.10), (1.0, 0.0)):
            for lst, off in ((out, 0.0), (inn, 0.045)):
                ring = []
                for i in range(seg):
                    a_ = TAU * i / seg + li * 0.7
                    lobe = abs(math.sin(n * (a_ - li * 0.7) / 2)) ** 0.55              # 每片花瓣一个圆头
                    r_ = r0 + (r1 - r0) * t + bul * (1 - 0.3 * li)
                    r_ = (r_ - off) * (1 - k * (1 - lobe) * t)
                    h_ = h0 + (h1 - h0) * t ** 1.3 - 0.10 * (1 - lobe) * t + off * 0.8 * (1 - t)
                    ring.append((r_ * math.cos(a_), -h_, r_ * math.sin(a_)))
                lst.append(ring)
        rings = out + inn[::-1]
        fold = lambda a, b, n=n: pt((a * n) % 1.0 if (a * n) % 1.0 > 1e-6 or a < 1e-6 else 1.0, b)
        q = loft(rings, TS, fold, rows=[(TS, fold, 0.02, 0.5), (TS, fold, 0.5, 0.98), (TS, A.sw('#FFFFFF'), 0.2, 0.8), (TS, fold, 0.80, 0.30), (TS, fold, 0.30, 0.02)], ang=55, name='rosecup').tag(closed=False)
        # 杯子外壁朝外
        f0 = q.f[seg // 2]
        ce = q.v[list(f0)].mean(0)
        if np.dot(q.fnormal(f0), np.array([ce[0], 0, ce[2]])) < 0:
            q.flip()
        P.append(q.scale(s).move(x, y, z))
    P.append(ellipsoid(0.13, 0.16, 0.13, 6, 4, TS, A.sw('#E9E5F8'), name='rosebud').move(0, -0.50, 0).scale(s).move(x, y, z))
    return P


def chain_tassel(A):
    w, sv = A.ramp('wire', WIRE), A.ramp('silver', SILVER, 8)
    R, r = 0.0190, 0.0028
    P = endrings(A, R, r, 18, 5, lugs=(0, SPAN))
    d = 0.0042
    La, Lb, W = 0.0480, 0.0265, 0.0180               # 长环、短环交替
    l0 = R - r - 0.0004
    kinds = 'S' + 'LS' * 14
    seq = [(La if k == 'L' else Lb) - 2 * d for k in kinds]
    pos = lay(seq, l0, LEN - l0)
    for i, (k, (o, X, t)) in enumerate(zip(kinds, pos)):
        P += place([link(La if k == 'L' else Lb, W, d, 10, 4, SV, w)], o, X, 90 if i % 2 == 0 else 0)
    # 弧底六束小流苏，越往当中越长，都从竖着的长环底边挂下来；两头太陡，挂了会撞链身
    for j, s in ((9, 0.68), (11, 0.82), (13, 0.96), (15, 0.96), (17, 0.82), (19, 0.68)):
        o, X, t = pos[j]
        # 小环套住长环朝下那根丝：长环竖着，下沿丝心在 -Z' 方向 (W-d)/2
        Zl = np.cross(X, np.array([0, 1.0, 0]))
        c = o - Zl * (W - d) / 2
        # 丝越斜，环要越大：内沿不咬丝，下面的帽顶也碰不到斜下来的链身
        co, tn, k8 = abs(X[0]), abs(X[2] / X[0]), math.cos(math.pi / 8)
        wire = d / 2 / co
        low = max(0.0078, 0.0016 + wire + 0.0070 * s * tn + 0.0006)
        Rt = max(0.0059, (low + 0.0013 + wire + 0.0013 * tn + 0.0002) / (1 + k8))
        off = Rt * k8 - 0.0013 - wire - 0.0013 * tn - 0.0002
        P.append(torus(Rt, 0.0013, 8, 3, SV, w, name='tring', phase=0.3).rot('z', 90).move(c[0], 0, c[2] - off))
        P += tassel(A, c[0], c[2] - off - Rt + 0.0016, s, 6)
    # 两端：银玫瑰 + 大流苏
    for x in (0, SPAN):
        c, z = lug_at(x, R, r)
        x = float(c[0])
        P.append(bail(A, x, z, 0.0060, 0.0016, 'yz'))
        zc = z - 0.0300
        P.append(cbox(0.0048, 0.0050, 0.0170, 0.0010, SV, w, name='stem').move(x, 0.0005, zc + 0.0125))
        P += rose(A, x, -0.0010, zc, 0.0215)
        P.append(lathe([(SV, sv), (0, 0.0026), (0.0090, 0.0022), (0.0116, 0.0006), (0.0116, -0.0010), (0, -0.0016)], 12, axis='-y', ang=40, name='roseback').move(x, 0.0020, zc))
        P += tassel(A, x, zc - 0.0215, 1.20, 10, True)
    return P


def scale_unit(A, s, k, first=False):
    """一节龙身：中间的环负责扣前后两节，前后各一片带脊的鳞甲，外侧一根背棘。局部 X 朝龙头方向，尖朝 -X。"""
    w, sc = A.ramp('wire', WIRE), A['scale']
    out = []
    ol = [(-0.0245, 0), (-0.0130, 0.0092), (0.0030, 0.0128), (0.0172, 0.0098), (0.0205, 0), (0.0172, -0.0098), (0.0030, -0.0128), (-0.0130, -0.0092)]
    for sd in (-1, 1):
        rim, ins, rid = [], [], []
        for x, z in ol:
            tl = 0.0022 * (0.5 - x / 0.045)               # 尖那头翘出去一点，压在下一节根上
            y = 0.0072 + tl - 30 * z * z
            rim.append((x, sd * y, z * s))
        c = np.array([-0.001, 0])
        for x, z in ol:
            q = c + (np.array([x, z]) - c) * 0.80
            tl = 0.0022 * (0.5 - q[0] / 0.045)
            ins.append((q[0], sd * (0.0088 + tl - 24 * q[1] ** 2), q[1] * s))
        rid = [(-0.0140, sd * (0.0128 + 0.0022), 0), (0.0100, sd * 0.0118, 0)]
        back = [(x * 0.92, sd * (abs(y) - 0.0024), z * 0.92) for x, y, z in rim]
        v = np.array(rim + ins + rid + back)
        f, uv, m = [], [], []
        n = 8

        def tri(ids, mat, rc):
            f.append(tuple(ids))
            uv.append([rc(0.5 + v[i][2] / (0.0275 * s), 0.5 - v[i][0] / 0.050) for i in ids])
            m.append(mat)
        rimc = lambda a, b: w(0.36 + 0.10 * a, 0.5)
        for i in range(n):
            j = (i + 1) % n
            tri((i, j, n + j, n + i), SV, rimc)
            tri((i, j, 2 * n + 2 + j, 2 * n + 2 + i), SV, lambda a, b: w(0.70 + 0.10 * a, 0.5))
        for i in range(n):
            j = (i + 1) % n
            a, b = (2 * n if ol[i][0] < 0.001 else 2 * n + 1), (2 * n if ol[j][0] < 0.001 else 2 * n + 1)
            tri((n + i, n + j, b) if a == b else (n + i, n + j, b, a), SC, sc)
        tri([2 * n + 2 + i for i in range(n)], SC, A.sw('#8A7CC2'))
        p = Part(v, f, uv, m, 24, 'plate')
        # 逐面朝外
        cc = np.array([0, sd * 0.0075, 0])
        for q, ff in enumerate(p.f):
            nn, ce = p.fnormal(ff), p.v[list(ff)].mean(0)
            if np.dot(nn, ce - cc) < 0:
                p.f[q] = tuple(reversed(ff))
                p.uv[q] = list(reversed(p.uv[q]))
        out.append(p)
    # 芯：把鳞甲和链环连在一起
    dk = A.sw('#A9A4D0')
    out.append(loft([[(x, 0.0088 * math.cos(TAU * i / 4), 0.0086 * math.sin(TAU * i / 4)) for i in range(4)] for x in (-0.0070, 0.0070)], SV, dk, cap0=(SV, dk), cap1=(SV, dk), ang=30, name='core'))
    # 背棘：在弧的外侧，往龙尾后掠
    h = 0.0190 * s * k
    b = [(0.0090, -0.0026, -0.0085), (0.0090, 0.0026, -0.0085), (-0.0050, 0.0026, -0.0085), (-0.0050, -0.0026, -0.0085)]
    tp = (-0.0150 * k, 0, -0.0085 - h)
    md = [(0.0052, -0.0017, -0.0085 - h * 0.50), (0.0052, 0.0017, -0.0085 - h * 0.50), (-0.0072, 0.0017, -0.0085 - h * 0.46), (-0.0072, -0.0017, -0.0085 - h * 0.46)]
    bl = A.vgrad('#4A2FA8', '#A98AF6', '#FFFFFF')
    q = loft([b, md, [np.array(tp) + (np.array(e) - np.array(md).mean(0)) * 0.06 for e in md]], SC, bl, cap0=(SC, bl), cap1=(SC, bl), ang=30, name='spine')
    out.append(q)
    return out


def dragon_head(A):
    """龙头吊坠：鼻尖朝下（-Z），额头朝 -Y。局部原点在后颈挂环的接触点。单位米。"""
    hd, w, sv = A['head'], A.ramp('wire', WIRE), A.ramp('silver', SILVER, 8)
    P = []
    st = [(-0.010, .0080, .0072, 0), (-0.016, .0112, .0092, 0), (-0.024, .0134, .0108, -.0004), (-0.031, .0146, .0112, -.0008), (-0.036, .0128, .0100, -.0004), (-0.042, .0100, .0080, .0008), (-0.050, .0084, .0066, .0014), (-0.057, .0088, .0064, .0010), (-0.062, .0076, .0056, .0012), (-0.0655, .0044, .0036, .0018)]
    n = 14
    rings = []
    for z, a, b, y0 in st:
        r = []
        for i in range(n):
            t = -math.pi / 2 + TAU * i / n                    # 从正前方（额脊）起
            c, s_ = math.cos(t), math.sin(t)
            k = 1.0 + (0.16 if i == 0 else 0)                 # 中脊
            yy = b * s_ * k if s_ < 0 else b * 0.55 * s_
            r.append((a * c, y0 + yy, z))
        rings.append(r)
    z0, z1, X = -0.0655, -0.010, 0.0150
    q = loft(rings, SC, hd, cap0=(SV, w), cap1=(SC, A.sw('#8E72DC')), ang=34, name='skull')
    q.map_uv(lambda p, nn: hd(min(1, max(0, 0.5 + p[0] / (2 * X) * (1 if nn[1] < 0.2 else 0.96))), min(1, max(0, (p[2] - z0) / (z1 - z0)))))
    P.append(q)
    # 下颌：在后面张开一点
    jw = [(-0.034, .0104, .0036, .0088), (-0.044, .0080, .0032, .0116), (-0.054, .0066, .0028, .0142), (-0.061, .0040, .0020, .0154)]
    P.append(loft([[(a * math.cos(TAU * i / 8), y + b * math.sin(TAU * i / 8), z) for i in range(8)] for z, a, b, y in jw], SC, A.sw('#7E62D2'), cap0=(SC, A.sw('#7E62D2')), cap1=(SC, A.sw('#7E62D2')), ang=50, name='jaw'))
    # 牙
    for s in (-1, 1):
        for z, x, h in ((-0.0605, 0.0064, 0.0070), (-0.0520, 0.0076, 0.0048), (-0.0455, 0.0084, 0.0040)):
            P.append(gem(0.0014, 0.0008, h, 4, SV, A.sw('#FFFFFF'), name='fang').rot('x', 74).move(s * x, 0.0050, z))
    # 眉骨 + 眼
    for s in (-1, 1):
        br = [(s * 0.0060, -0.0112, -0.0376), (s * 0.0104, -0.0098, -0.0330), (s * 0.0150, -0.0056, -0.0268), (s * 0.0196, -0.0010, -0.0190)]
        P.append(tube(br, [0.0018, 0.0032, 0.0030, 0.0005], 5, SV, w, up=(0, -1, 0), name='brow'))
        P.append(gem(0.0036, 0.0022, 0.0022, 6, GL, A.sw('#C08BFF'), name='pupil').scale(1.25, 1, 0.8).rot('x', 90).rot('y', s * 40).move(s * 0.0094, -0.0084, -0.0372).tag(occ=False))
        # 主角：往后上方弯
        hn = [(s * 0.0062, -0.0066, -0.0250), (s * 0.0118, -0.0122, -0.0190), (s * 0.0172, -0.0150, -0.0100), (s * 0.0206, -0.0134, 0.0030), (s * 0.0262, -0.0086, 0.0160), (s * 0.0370, -0.0050, 0.0265)]
        path = smooth_poly(hn, 2, False)
        # 鹿角一样的分叉，才像龙不像牛
        for b0, b1, b2, r0 in (((0.0188, -0.0146, -0.0050), (0.0268, -0.0166, -0.0020), (0.0340, -0.0168, 0.0060), 0.0027), ((0.0214, -0.0122, 0.0058), (0.0204, -0.0128, 0.0150), (0.0158, -0.0122, 0.0240), 0.0023)):
            P.append(tube(smooth_poly([(s * a, b, c) for a, b, c in (b0, b1, b2)], 2, False), [r0, r0 * 0.92, r0 * 0.74, r0 * 0.46, r0 * 0.08], 4, SV, A.vgrad('#5A42B8', '#C9BEF2', '#FFFFFF'), up=(0, -1, 0), ang=60, name='tine'))
        rr = [0.0046 * (1 - (i / (len(path) - 1)) ** 1.5) + 0.0004 for i in range(len(path))]
        P.append(tube(path, rr, 5, SV, A.vgrad('#5A42B8', '#C9BEF2', '#FFFFFF'), up=(0, -1, 0), ang=60, name='horn'))
        # 副角与颊刺
        for c0, c1, c2, r0 in (((0.0126, -0.0030, -0.0220), (0.0206, -0.0010, -0.0160), (0.0290, 0.0040, -0.0050), 0.0028), ((0.0132, 0.0000, -0.0300), (0.0204, 0.0020, -0.0290), (0.0276, 0.0060, -0.0220), 0.0024), ((0.0112, 0.0030, -0.0370), (0.0164, 0.0050, -0.0380), (0.0216, 0.0080, -0.0340), 0.0019)):
            q = smooth_poly([(s * a, b, c) for a, b, c in (c0, c1, c2)], 2, False)
            P.append(tube(q, [r0, r0 * 0.85, r0 * 0.62, r0 * 0.36, r0 * 0.08], 5, SC, A.vgrad('#5A3FBE', '#F4F0FF'), up=(0, -1, 0), name='spike'))
        # 龙须
        wk = [(s * 0.0074, -0.0030, -0.0580), (s * 0.0150, -0.0070, -0.0600), (s * 0.0205, -0.0050, -0.0700), (s * 0.0190, 0.0000, -0.0810)]
        P.append(tube(smooth_poly(wk, 2, False), [0.0014, 0.0013, 0.0012, 0.0011, 0.0009, 0.0006, 0.0002], 3, SV, w, name='whisker'))
    # 嘴里衔着的珠子
    P.append(ellipsoid(0.0088, 0.0088, 0.0088, 12, 8, GL, A['orb'], name='orb').map_uv(lambda p, nn: A['orb'](0.5 + p[0] / 0.0190, 0.5 + p[2] / 0.0190)).move(0, 0.0056, -0.0735))
    for i in range(3):
        a = TAU * i / 3 + math.pi / 2
        P.append(tube(smooth_poly([(0.0030 * math.cos(a), 0.0056 + 0.0030 * math.sin(a), -0.0600), (0.0094 * math.cos(a), 0.0056 + 0.0094 * math.sin(a), -0.0680), (0.0092 * math.cos(a), 0.0056 + 0.0092 * math.sin(a), -0.0775)], 2, False), [0.0014, 0.0015, 0.0015, 0.0011, 0.0004], 4, SV, w, name='orbclaw'))
    return P


def chain_dragon(A):
    w, sv = A.ramp('wire', WIRE), A.ramp('silver', SILVER, 8)
    R, r = 0.0195, 0.0034
    P = endrings(A, R, r, 16, 5, lugs=(0, SPAN))
    d, Wo = 0.0038, 0.0156
    n = 17
    l0 = R - r - 0.0004
    Li = (LEN - 2 * l0) / n / 0.955
    for i, (o, X, t) in enumerate(lay([Li] * n, l0, LEN - l0)):
        s = 0.74 + 0.42 * math.sin(math.pi * min(1, 0.12 + 0.86 * t)) ** 0.8
        q = [link(Li + 2 * d, Wo, d, 10, 4, SV, w).rot('x', 90 if i % 2 == 0 else 0)]
        if 0 < i < n - 1:
            u = scale_unit(A, s, 0.15 + 1.15 * math.sin(math.pi * t) ** 1.2)
            q += u
        else:
            q.append(lathe([(GL, A.sw('#B98CFF')), (0.0034, -0.0050), (0.0066, -0.0022), (0.0066, 0.0022), (0.0034, 0.0050), (0.0034, -0.0050)], 8, axis='x', ang=40, name='bead').tag(occ=False))
        P += place(q, o, X)
    # 龙头挂在左手端，脸朝外转 28 度：两只大角一前一后，让开链身
    c, z = lug_at(SPAN, R, r)
    D, z = hang_links(A, float(c[0]), z, 1, 0.0200, 0.0124, 0.0030)
    P += D
    P.append(bail(A, float(c[0]), z, 0.0062, 0.0018, 'xz'))
    P += move(rot(scale(dragon_head(A), 1.30), 'z', 28), float(c[0]), 0, z + 0.0022)
    # 龙尾：一片弯刃 + 鳞座
    c, z = lug_at(0, R, r)
    x = float(c[0])
    P.append(bail(A, x, z, 0.0062, 0.0018, 'yz'))
    z -= 0.0128
    P.append(lathe([(SV, sv), (0, z + 0.0030), (0.0036, z + 0.0024), (0.0050, z), (0.0100, z - 0.0060), (0.0112, z - 0.0110), (0.0088, z - 0.0150), (0, z - 0.0150)], 10, ang=40, name='ferrule').move(x, 0, 0))
    P.append(lathe([(GL, A.sw('#C08BFF')), (0.0113, z - 0.0086), (0.0126, z - 0.0100), (0.0113, z - 0.0114)], 12, ang=60, name='ferglow').move(x, 0, 0).tag(occ=False, closed=False))
    ol = smooth_poly([(-0.0070, 0.0), (-0.0125, -0.0130), (-0.0150, -0.0300), (-0.0100, -0.0500), (0.0060, -0.0730), (0.0050, -0.0520), (0.0092, -0.0400), (0.0064, -0.0290), (0.0110, -0.0150), (0.0070, 0.0)], 2)
    P.append(plate(ol, -0.0032, 0.0032, 0.0026, SC, A['blade'], w, A['blade'], name='tailblade', ang=30, mat_side=SV).move(x, 0, z - 0.0125))
    return P


ITEMS = dict(chain_silver=chain_silver, chain_amethyst=chain_amethyst, chain_tassel=chain_tassel, chain_dragon=chain_dragon)


# ------------------------------------------------------------------ 验收：是不是真的环环相扣

RINGS = ('gripring', 'lug', 'link', 'droplink', 'bail', 'eye', 'tring')


def verify(d):
    """环绕数 ±1 才算扣住；整条链（含吊坠）必须连成一串，且不同单元之间没有互相穿进去。"""
    from .check import gauss, inside, sample
    from scipy.spatial import cKDTree
    a, info = d['arr']['main'], d['info']
    part = {}
    units, prev = [], None
    for i in info:
        T = a['T'][a['PID'] == i['i']]
        ix = np.unique(T)
        part[i['i']] = (a['V'][ix], np.searchsorted(ix, T))
        if i['name'] in RINGS and i['name'] != 'lug' and not (i['name'] == 'eye' and prev == 'eye'):
            units.append([])
        units[-1].append(i)
        prev = i['name']
    core = {}
    for u, un in enumerate(units):
        for i in un:
            if i['name'] in RINGS:
                V = part[i['i']][0]
                for m in (3, 4, 5, 6, 8):
                    if len(V) % m == 0:
                        g = V.reshape(-1, m, 3)
                        r = np.linalg.norm(g - g.mean(1, keepdims=True), axis=2)
                        if r.std() / r.mean() < 0.2 and r.mean() < np.ptp(V, 0).max() * 0.2:
                            core[i['i']] = (u, g.mean(1), float(r.mean()))
                            break
                else:
                    return dict(errors=[f"{i['name']} 不是圆丝环"])
    err, linked, par = [], 0, list(range(len(units)))

    def find(x):
        while par[x] != x:
            x = par[x]
        return x
    ks = list(core)
    for x in range(len(ks)):
        for y in range(x + 1, len(ks)):
            (ua, A, ra), (ub, B, rb) = core[ks[x]], core[ks[y]]
            if ua == ub or np.any(A.min(0) - ra > B.max(0) + rb) or np.any(B.min(0) - rb > A.max(0) + ra):
                continue
            lk = gauss(A, B)
            if abs(abs(lk) - 1) < 0.02:
                linked += 1
                par[find(ua)] = find(ub)
            elif abs(lk) > 0.02:
                err.append(f'环绕数异常 {lk:.2f}')
    groups = len({find(u) for u in range(len(units))})
    if groups != 1:
        lone = [units[u][0]['name'] for u in range(len(units)) if find(u) != find(0)]
        err.append(f'断成 {groups} 段：{lone[:6]}')
    # 单元之间互相穿插
    rs = np.random.RandomState(4)
    S = {k: np.concatenate([sample(V, T, 0.0008, rs)[0], V]) for k, (V, T) in part.items()}
    box = {k: (V.min(0), V.max(0)) for k, (V, T) in part.items()}
    worst, hit = 0.0, {}
    for ua, A in enumerate(units):
        for ub, B in enumerate(units):
            if ua == ub:
                continue
            for i in A:
                for j in B:
                    lo, hi = box[j['i']]
                    if np.any(box[i['i']][0] > hi) or np.any(box[i['i']][1] < lo):
                        continue
                    q = S[i['i']]
                    q = q[np.all((q > lo) & (q < hi), 1)]
                    if not len(q):
                        continue
                    q = q[inside(q, *part[j['i']])]
                    if len(q):
                        dep = float(cKDTree(S[j['i']]).query(q)[0].max()) * 1000
                        worst = max(worst, dep)
                        if dep > 0.35:
                            k = (i['name'], j['name'])
                            hit[k] = max(hit.get(k, 0), round(dep, 2))
    if hit:
        err.append('互相穿插（毫米）：' + '，'.join(f'{x}→{y} {v}' for (x, y), v in sorted(hit.items(), key=lambda kv: -kv[1])[:5]))
    return dict(rings=len(core), units=len(units), interlocked_pairs=linked, pieces=groups, max_penetration_mm=round(worst, 2), errors=err)
