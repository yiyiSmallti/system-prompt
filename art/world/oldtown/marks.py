"""地标：石拱桥、石板桥、东西南北四个口、灯亭、土地庙、海湾望台、小船。"""
from terrain import *
from homes import chimney


_board = sign_board
def sign_board(*a, **k): return _board(*a, **{'back': True, **k})      # 立在半空的招牌都带背面

def deckz(s, S_=4.2, rise=1.12): return H0 + rise * .5 * (1 + math.cos(math.pi * min(abs(s), S_) / S_))


def bridge(g, L_):
    """镜桥：驼峰石拱，栏板望柱，桥洞映在水里正好一个圆。局部 y 上山，x 逆水。"""
    W2, S_, a = 1.6, 4.2, 1.5; A, Rb, St = W('ashlar'), W('rubble'), G('step'); arch = lambda s: -.74 + 1.40 * math.sqrt(max(0, 1 - (s / a) ** 2))
    with g.at(m=frame(PL.B0, -PL.BB, 0)):
        ss = np.linspace(-S_, S_, 15); z = np.array([deckz(s) for s in ss]); n = len(ss) - 1; x = W2 - .28
        for i in range(n):                                  # 每节一块条石
            j = 1 - 2 * (i >= n / 2); lo, hi = (i, i + 1) if i < n / 2 else (i + 1, i); Sx = cutS(St, 0, .6)
            p = [(-x, ss[i], z[i]), (x, ss[i], z[i]), (x, ss[i + 1], z[i + 1]), (-x, ss[i + 1], z[i + 1])]; g.quad(*(p if i >= n / 2 else p), Sx if i >= n / 2 else Strip(St.mat, St.v1, St.v0, .6, 12, False))
        th = np.linspace(0, math.pi, 11); sa = -a * np.cos(th); sl = sorted({round(float(v), 4) for v in list(ss[np.abs(ss) > a + .1]) + list(sa)}); q = lambda s, zz: (s / 16 + .3, Rb.v0 + (Rb.v1 - Rb.v0) * (zz + 1.0) / 2.5)
        for sg in (-1, 1):                                  # 桥身两面、拱券石
            X = sg * W2; V, F_, UV_ = [], [], []
            for s0, s1 in zip(sl[:-1], sl[1:]):
                mid = (s0 + s1) / 2; b0, b1 = (arch(s0), arch(s1)) if abs(mid) < a else (H0 - .05, H0 - .05); t0, t1 = deckz(s0), deckz(s1); k = len(V); V += [(X, s0, b0), (X, s1, b1), (X, s1, t1), (X, s0, t0)]; UV_.append([q(s0, b0), q(s1, b1), q(s1, t1), q(s0, t0)]); F_.append([k, k + 1, k + 2, k + 3])
            if sg < 0: F_ = [f[::-1] for f in F_]; UV_ = [u[::-1] for u in UV_]
            g.add(V, F_, UV_, Rb.mat)
            for i in range(10):                             # 券石一块块凸出来
                (s0, s1), z0, z1 = sa[i:i + 2], arch(sa[i]), arch(sa[i + 1]); f = lambda s, zz, k: (s * (1 + k), (zz + .74) * (1 + k * 1.05) - .74); a0, a1, b0, b1 = f(s0, z0, 0), f(s1, z1, 0), f(s0, z0, .20), f(s1, z1, .20); Y = X + sg * .06; p = [(Y, *a0), (Y, *a1), (Y, *b1), (Y, *b0)]
                g.quad(*(p if sg > 0 else p[::-1]), A, ao=.93 + .07 * (i % 2)); p = [(X, *b1), (X, *b0), (Y, *b0), (Y, *b1)]; g.quad(*(p if sg > 0 else p[::-1]), A)
            for i in range(n): p = [(sg * x, ss[i], z[i]), (sg * x, ss[i + 1], z[i + 1]), (sg * x, ss[i + 1], z[i + 1] + .16), (sg * x, ss[i], z[i] + .16)]; g.quad(*(p[::-1] if sg > 0 else p), A, ao=.9); p = [(sg * x, ss[i], z[i] + .16), (sg * x, ss[i + 1], z[i + 1] + .16), (X, ss[i + 1], z[i + 1] + .16), (X, ss[i], z[i] + .16)]; g.quad(*(p[::-1] if sg > 0 else p), A); p = [(X, ss[i], z[i]), (X, ss[i + 1], z[i + 1]), (X, ss[i + 1], z[i + 1] + .16), (X, ss[i], z[i] + .16)]; g.quad(*(p if sg > 0 else p[::-1]), A)
            xp = sg * (W2 - .14); ps = np.linspace(-S_ + .12, S_ - .12, 7)
            for i, s in enumerate(ps):                      # 望柱
                zz = deckz(s); g.boxes([[xp - .10, s - .10, zz + .1, xp + .10, s + .10, zz + 1.02]], A, 'xXyY'); g.lathe([(.145, 1.0), (.145, 1.06), (.09, 1.10), (.125, 1.19), (.07, 1.30), (.001, 1.34)], 6, A, True, xp, s, zz)
            for s0, s1 in zip(ps[:-1], ps[1:]):             # 栏板
                z0, z1 = deckz(s0), deckz(s1)
                for X_, fl in ((xp - .05, 0), (xp + .05, 1)): p = [(X_, s1 - .1, z1 + .24), (X_, s0 + .1, z0 + .24), (X_, s0 + .1, z0 + .66), (X_, s1 - .1, z1 + .66)]; g.quad(*(p if not fl else p[::-1]), Rb, ao=.95)
                p = [(xp - .05, s0 + .1, z0 + .66), (xp + .05, s0 + .1, z0 + .66), (xp + .05, s1 - .1, z1 + .66), (xp - .05, s1 - .1, z1 + .66)]; g.quad(*p, A); g.tube([(xp, s0, z0 + .82), (xp, s1, z1 + .82)], .055, 5, A)
            g.cwall([(sg * (W2 - .2), s, deckz(s)) for s in np.linspace(-S_, S_, 9)], 1.3)
        for i in range(10): s0, s1 = sa[i], sa[i + 1]; g.quad((W2, s0, arch(s0)), (-W2, s0, arch(s0)), (-W2, s1, arch(s1)), (W2, s1, arch(s1)), A, ao=.66)
        c = np.linspace(-S_, S_, 13); [g.cquad((-W2, c[i], deckz(c[i])), (W2, c[i], deckz(c[i])), (W2, c[i + 1], deckz(c[i + 1])), (-W2, c[i + 1], deckz(c[i + 1]))) for i in range(12)]
        for sg in (-1, 1): s = -S_ + .12; L_.lamp(g, (sg * 1.46, s, 1.9), '#FFB062', 5, 'lantern'); xp = sg * 1.46; g.tube([(xp, s, 1.45), (xp, s, 2.10), (xp - sg * .18, s, 2.14)], .02, 4, P('iron')); lantern(g, xp - sg * .18, s, 2.10, .16, .38, 'ln_market', 9)
        L_.spot(g, 'bridge_top', 'photo', '镜桥', (.6, 0, deckz(0)), -math.pi / 2); L_.stand(g, (-.95, .5, deckz(.5)), math.pi / 2, 'lean', 'student')


def slab(g, L_):
    """石板桥：三条青石板，矮铁栏。"""
    a, b = PL.SLAB; d = b - a; ln = np.linalg.norm(d); A = W('ashlar'); h = H0 + .31
    with g.at(m=frame(a, right(d), 0)):
        y0, y1 = ln / 2 - 2.55, ln / 2 + 2.55
        for x in (-.82, 0, .82): g.bx(x - .395, y0, h - .20, x + .395, y1, h, A, bev=.02)
        for y, s in ((y0, -1), (y1, 1)): g.bx(-1.24, min(y, y + s * .42), H0 - .02, 1.24, max(y, y + s * .42), H0 + .155, A, bev=.015, skip='z')
        for s in (-1, 1): railing(g, [(s * 1.17, y0 + .1, h), (s * 1.17, y1 - .1, h)], .82, 'iron', 2.5, col=False); g.cwall([(s * 1.2, y0 - .7, H0), (s * 1.2, y1 + .7, H0)], 1.6)
        g.cquad((-1.24, y0 - .5, H0), (1.24, y0 - .5, H0), (1.24, y0 + .1, h), (-1.24, y0 + .1, h)); g.cquad((-1.24, y0 + .1, h), (1.24, y0 + .1, h), (1.24, y1 - .1, h), (-1.24, y1 - .1, h)); g.cquad((-1.24, y1 - .1, h), (1.24, y1 - .1, h), (1.24, y1 + .5, H0), (-1.24, y1 + .5, H0))


def hiproof(g, hw, z0, z1, col='navy', curl=.22, rows=3, soffit=True):
    """四角攒尖顶：瓦面往下凹，四角起翘。"""
    S = R(col + '_sheet'); n = max(2, 2 * int(round(hw / S.h))); xs = np.linspace(-hw, hw, n + 1); zf = lambda t, e=0: z0 + (z1 - z0) * (1 - t) ** 1.45 + curl * e
    for k in range(4):
        with g.at(rz=k * math.pi / 2):
            P_, UV_ = [], []; Lr = math.hypot(hw, z1 - z0)
            for i in range(n):
                for r in range(rows):
                    q, u = [], []
                    for x, t in ((xs[i], (r + 1) / rows), (xs[i + 1], (r + 1) / rows), (xs[i + 1], r / rows), (xs[i], r / rows)):
                        t = max(t, abs(x) / hw); q.append((x, -hw * t, zf(t, (abs(x) / hw) ** 4 * t ** 3))); u.append((t * Lr / S.ulen, S.v0 if x == xs[i] else S.v1))
                    if np.linalg.norm(np.subtract(q[0], q[3])) + np.linalg.norm(np.subtract(q[1], q[2])) > 1e-4: P_.append(q); UV_.append(u)
            P_ = np.array(P_); g.add(P_.reshape(-1, 3), np.arange(len(P_) * 4).reshape(-1, 4), UV_, S.mat); e = [(x, -hw - .01, zf(1, (abs(x) / hw) ** 4)) for x in xs]
            for a, b in zip(e[:-1], e[1:]): g.quad((a[0], a[1], a[2] - .15), (b[0], b[1], b[2] - .15), b, a, D('beam_r')); soffit and g.quad((b[0], b[1], b[2] - .15), (a[0], a[1], a[2] - .15), (a[0] * .3, -hw * .3, z0 - .05), (b[0] * .3, -hw * .3, z0 - .05), D('soffit'), ao=.75)
        if soffit and not k: u = hw * .3; g.quad((u, -u, z0 - .05), (-u, -u, z0 - .05), (-u, u, z0 - .05), (u, u, z0 - .05), D('soffit'), ao=.7)      # 正中的天花
        t = np.linspace(.04, 1.04, 6); c = k * math.pi / 2 + math.pi / 4; g.tube([(-hw * v * math.sqrt(2) * math.sin(c) * 1, -hw * v * math.sqrt(2) * math.cos(c), zf(min(v, 1), min(v, 1) ** 7) + .05 + (.10 if v > 1 else 0)) for v in t], [.085, .085, .085, .085, .085, .05], 5, R(col + '_ridge'), cap=True)


def tower(g, L_, x, y, yaw=20):
    """灯亭：广场正中，四根朱漆柱吊着一只两层楼高的大灯笼，檐下一圈小灯笼。夜里全镇最亮的地方。"""
    red = D('beam_r')
    with g.yaw(x, y, H0, yaw), g.tagged('tower'):
        for r, z0, z1 in ((2.35, -.02, .15), (1.95, .15, .30)): p = [(r * math.cos(t), r * math.sin(t)) for t in np.arange(8) * TAU / 8 + TAU / 16]; g.prism(p, z0, z1, W('ashlar'), top=P('stone1')); g.cprism(p, 0, z1)
        for sx in (-1, 1):
            for sy in (-1, 1): X, Y = sx * 1.3, sy * 1.3; g.lathe([(.24, .30), (.26, .36), (.20, .48)], 9, W('ashlar'), True, X, Y, 0); g.cyl(X, Y, .46, .115, 4.9, 9, P('lacquer'), cap=''); g.lathe([(.125, 4.55), (.125, 4.75)], 9, P('gold'), True, X, Y, 0); g.cbox(X - .18, Y - .18, 0, X + .18, Y + .18, 3)
        for k in range(4):
            with g.at(rz=k * math.pi / 2):                  # 额枋、雀替、檐灯
                e = .014 * (k % 2); g.boxes([[-1.75, -1.37, 4.95 + e, 1.75, -1.23, 5.22 + e], [-1.6, -1.35, 4.42 + e, 1.6, -1.25, 4.58 + e]], red, 'yYzZxX'); g.quad((-1.15, -1.31, 4.58), (1.15, -1.31, 4.58), (1.15, -1.31, 4.95), (-1.15, -1.31, 4.95), I('st_navy')); g.quad((1.15, -1.29, 4.58), (-1.15, -1.29, 4.58), (-1.15, -1.29, 4.95), (1.15, -1.29, 4.95), I('st_navy'))
                for s in (-1, 1): g.plate([(s * 1.2, 4.42), (s * .72, 4.42), (s * .85, 4.32), (s * 1.02, 4.24), (s * 1.2, 4.02)], -1.33, -1.27, red, back=True)
                for i in range(4): lantern(g, -1.62 + 1.08 * i, -1.98, 5.20, .17, .40, ['ln_plain', 'ln_yel', 'ln_market', 'ln_fu'][(i + k) % 4], 8, tassel=True)
        g.boxes([[-1.3, -.05, 4.98, 1.3, .05, 5.12], [-.05, -1.3, 4.99, .05, 1.3, 5.11]], red, 'yYxXz')
        hiproof(g, 2.35, 5.42, 7.35, 'navy', .30)
        g.lathe([(.16, 7.2), (.20, 7.34), (.09, 7.44), (.13, 7.54)], 8, P('gold'), True); g.lathe([(.05, 7.52), (.24, 7.62), (.33, 7.86), (.24, 8.10), (.001, 8.20)], 10, L('lcream'), True, rnd=.95)     # 顶上一颗月亮灯
        S = L('ln_market'); g.tube([(0, 0, 5.0), (0, 0, 4.62)], .03, 5, P('iron')); g.lathe([(.55, 2.30), (.90, 2.50), (1.08, 2.92), (1.12, 3.45), (1.08, 3.98), (.90, 4.40), (.55, 4.60)], 16, S, True, rnd=.97)
        for z in (2.18, 4.58): g.lathe([(.60, z), (.60, z + .14)], 14, P('black'), True, capb=z < 3, capt=z > 3); g.lathe([(.61, z + .04), (.61, z + .10)], 14, P('gold'), True)
        for z, r in ((2.72, 1.012), (3.45, 1.128), (4.18, 1.012)): g.lathe([(r, z - .012), (r + .012, z), (r, z + .012)], 16, P('crimson'), True)
        g.lathe([(.05, 1.72), (.09, 1.98), (.05, 2.14)], 6, P('gold'), True); g.lathe([(.11, 1.42), (.05, 1.74)], 8, P('red'), True); L_.lamp(g, (0, 0, 3.4), '#FFA45C', 13, 'lantern'); L_.lamp(g, (0, 0, 1.6), '#FFC58A', 6, 'lantern')
        for a in range(4): t = a * math.pi / 2 + math.pi / 4; b = t; c, s = math.cos(t), math.sin(t); bench(g, c * 1.52, s * 1.52, .30, 1.2, .32, .42, rz=t + math.pi / 2); L_.stand(g, (c * 1.52 - s * .3, s * 1.52 + c * .3, .72), t + math.pi / 2, 'sit', ['student', 'elder', 'any', 'adult'][a])
        L_.spot(g, 'tower', 'photo', '灯亭', (0, -3.3, 0), math.pi)
    return np.array([x, y, 5.45])


def truss(g, x0, z0, x1, z1, w=.30, S=None, n=6, r=.022):
    """方截面的钢架柱：四角立杆加斜撑。"""
    S = S or P('steel2'); a, b = np.array([x0, 0, z0], float), np.array([x1, 0, z1], float); d = b - a; u = d / np.linalg.norm(d); sx = np.array([u[2], 0, -u[0]]); sy = np.array([0, 1., 0]); c = [(sx * i + sy * j) * w / 2 for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for q in c: g.tube([a + q, b + q], r, 4, S)
    for k in range(n):
        p0, p1 = a + d * k / n, a + d * (k + 1) / n
        for i in range(4): j = (i + 1) % 4; g.tube([p0 + c[i if k % 2 else j], p1 + c[j if k % 2 else i]], r * .7, 3, S)


def gate_e(g, L_):
    """东口牌坊：三间，中间净宽 6.4 米，瓦顶斗拱。"""
    with g.yaw(72.38, 0, H0, 90), g.tagged('gate_e'):
        red, S = P('lacquer'), W('ashlar')
        for s in (-1, 1):
            for x, h, r in ((3.42, 5.6, .15), (5.0, 3.9, .12)): X = s * x; g.bx(X - .27, -.30, 0, X + .27, .30, .30, S, bev=.02, skip='z'); g.lathe([(r * 1.7, .30), (r * 1.9, .42), (r * 1.7, .56), (r * 1.1, .66)], 10, S, True, X, 0, 0); g.cyl(X, 0, .6, r, h - .6, 10, red, cap=''); g.lathe([(r + .012, h - .7), (r + .012, h - .5)], 10, P('gold'), True, X, 0, 0); g.cbox(X - .27, -.3, 0, X + .27, .3, 3.5)
            a, b = sorted((s * 3.42, s * 5.0)); g.boxes([[a, -.09, 3.05, b, .09, 3.30], [a, -.09, 3.62, b, .09, 3.86]], D('beam_g'), 'yYzZ'); g.quad((a + .16, -.05, 3.30), (b - .14, -.05, 3.30), (b - .14, -.05, 3.62), (a + .16, -.05, 3.62), P('cream')); g.quad((b - .14, .05, 3.30), (a + .16, .05, 3.30), (a + .16, .05, 3.62), (b - .14, .05, 3.62), P('cream'))
            with g.at((a + b) / 2, 0, 0): gable(g, -.95, .95, -.36, .36, 4.0, 33, ov=.26, os_=.10, col='navy', wood=D('beam_r'), q=1, vent=False); g.boxes([[-.75 + .5 * i - .07, -.24, 3.86, -.75 + .5 * i + .07, .24, 4.04] for i in range(4)], D('beam_g'), 'yYxXz')
            lantern(g, s * 4.2, -.0, 3.0, .24, .56, 'ln_market', 10, tassel=True)
        g.boxes([[-3.42, -.12, 4.15, 3.42, .12, 4.45], [-3.42, -.12, 5.36, 3.42, .12, 5.62]], D('beam_g'), 'yYzZ'); g.boxes([[x - .06, -.10, 4.45, x + .06, .10, 5.36] for x in (-2.75, 2.75)], D('beam_r'), 'yYxX')
        w = 4.72; h = w / aspect('gate_e'); z = 4.905; w, h = (w, h) if h < .84 else (.84 * aspect('gate_e'), .84)
        for ry in (0, math.pi):
            with g.at(rz=ry): sign_board(g, 0, z, w, 'gate_e', y=-.10, th=.05, S=D('beam_l'), r=.96); g.boxes([[s * 3.2 - .28, -.085, 4.47, s * 3.2 + .28, -.06, 5.34] for s in (-1, 1)], P('cream'), 'y')
        g.boxes([[x - .07, -.34, 5.62, x + .07, .34, 5.76] for x in np.linspace(-3.0, 3.0, 9)] + [[x - .05, -.48, 5.76, x + .05, .48, 5.88] for x in np.linspace(-3.0, 3.0, 9)], D('beam_b') if 'beam_b' in __import__('mat').UV['wood'] else D('beam_g'), 'yYxXz')
        gable(g, -3.75, 3.75, -.52, .52, 5.86, 34, ov=.34, os_=.12, col='navy', wood=D('beam_r'), q=1, vent=False)
        for s in (-1, 1): lantern(g, s * 1.75, 0, 4.12, .30, .70, 'ln_market', 12, tassel=True); L_.lamp(g, (s * 1.75, -.2, 3.7), '#FF9E5A', 7, 'lantern')
        L_.lamp(g, (0, -1.2, 4.75), '#FFDDA6', 6, 'neon'); L_.spot(g, 'gate_east', 'look', '镜原老街牌坊', (0, -.2, 0), math.pi)


def gate_n(g, L_):
    """北口灯架：钢架拱门，满圈灯泡，箭头灯牌。"""
    with g.yaw(0, 72.42, H0, 0), g.tagged('gate_n'):
        for s in (-1, 1): X = s * 3.42; g.bx(X - .30, -.30, 0, X + .30, .30, .42, W('concrete'), bev=.03, skip='z'); truss(g, X, .4, X, 4.0, .34, P('teal'), 6); g.cbox(X - .3, -.3, 0, X + .3, .3, 3.6)
        t = np.linspace(0, math.pi, 13)
        for r, zz in ((3.59, 0), (3.25, 0)):
            for y in (-.17, .17): g.tube([(r * math.cos(a), y, 4.0 + (1.72 if r > 3.4 else 1.42) * math.sin(a)) for a in t], .026, 4, P('teal'))
        for i in range(12):
            a, b = t[i], t[i + 1]
            for y in (-.17, .17): p, q = ((3.59, 1.72), (3.25, 1.42)) if i % 2 else ((3.25, 1.42), (3.59, 1.72)); g.tube([(p[0] * math.cos(a), y, 4 + p[1] * math.sin(a)), (q[0] * math.cos(b), y, 4 + q[1] * math.sin(b))], .016, 3, P('teal'))
        for i, a in enumerate(np.linspace(.06, math.pi - .06, 17)): bulbs(g, [(3.68 * math.cos(a), -.17, 4.02 + 1.80 * math.sin(a))], ['bulb', 'orange', 'pink'][i % 3], .055)
        w = 4.5; h = w / aspect('gate_n')
        for ry in (0, math.pi):
            with g.at(rz=ry): sign_board(g, 0, 4.62, w, 'gate_n', y=-.24, th=.10, S=P('navy'), r=.96)
        g.tube([(-1.6, 0, 4.62 + h / 2), (-1.6, 0, 5.55)], .02, 4, P('teal')); g.tube([(1.6, 0, 4.62 + h / 2), (1.6, 0, 5.55)], .02, 4, P('teal')); k = 1.5; sign_board(g, 0, 6.05, k, 'arrow', y=-.05, th=.10, S=P('navy'), r=.97) if aspect('arrow') > 1 else sign_board(g, 0, 6.2, .9, 'arrow', y=-.05, th=.10, S=P('navy'), r=.97)
        L_.lamp(g, (0, -.6, 4.4), '#FF8FB0', 8, 'neon'); L_.spot(g, 'gate_north', 'look', '老街北口', (0, -.2, 0), math.pi)


def bulbs(g, P_, col='bulb', r=.045):
    """一批便宜的小灯泡。"""
    for p in P_: g.lathe([(.001, -r), (r, 0), (r * .55, r * 1.2)], 5, L(col), True, *p, rnd=.95)


def barrier(g, L_, name, x, y, yaw, w):
    """西口、南口的活动路栏：单独一件，主会话要放行时连同 C_ 碰撞体一起拿掉。"""
    with g.yaw(x, y, H0, yaw), g.anim(name, (0, 0, 0)):
        n = 3; k = w / n
        for i in range(n):
            a = -w / 2 + k * i + .06; b = a + k - .12
            for s in (a + .16, b - .16): g.boxes([[s - .03, -.03, 0, s + .03, .03, 1.02]], P('steel'), 'xXyYZ'); g.boxes([[s - .04, -.30, 0, s + .04, .30, .05]], P('steel2'), 'xXyYZ')
            m = 6
            for z in (.42, .74): g.boxes([[a + (b - a) * j / m, -.045, z, a + (b - a) * (j + 1) / m, .045, z + .17] for j in range(0, m, 2)], P('red'), 'yYzZ'); g.boxes([[a + (b - a) * j / m, -.045, z, a + (b - a) * (j + 1) / m, .045, z + .17] for j in range(1, m, 2)], P('white'), 'yYzZ')
            bulbs(g, [(a + .16, 0, 1.09), (b - .16, 0, 1.09)], 'orange', .06)
        with g.at(0, -.06, 0): board(g, 0, 0, .98, .5, 'nt0', P('steel2') and None, t=.03)
        g.cbox(-w / 2, -.10, 0, w / 2, .10, 2.6, name='C_' + name)


def gates_ws(g, L_):
    """西口冠木门、南口铁路警示杆。"""
    with g.yaw(-72.3, .25, H0, 270), g.tagged('gate_w'):
        S = D('beam_d')
        for s in (-1, 1): X = s * 3.23; g.bx(X - .12, -.12, 0, X + .12, .12, 3.7, S, bev=.015, skip='z'); g.bx(X - .22, -.22, 0, X + .22, .22, .34, W('ashlar'), bev=.02, skip='z'); g.boxes([[X - .16, -.16, 3.7, X + .16, .16, 3.78]], P('copper'), 'xXyYzZ'); g.cbox(X - .16, -.16, 0, X + .16, .16, 3)
        g.boxes([[-3.7, -.10, 3.12, 3.7, .10, 3.36], [-3.4, -.07, 2.72, 3.4, .07, 2.84]], S, 'yYzZxX'); gable(g, -3.5, 3.5, -.42, .42, 3.62, 30, ov=.22, os_=.1, col='grey', wood=S, q=0, vent=False)
        [lantern(g, s * 2.4, 0, 2.70, .17, .42, 'ln_plain', 8) for s in (-1, 1)]; L_.lamp(g, (0, -.2, 2.6), '#FFB978', 7, 'lantern')
    with g.yaw(.1, -72.3, H0, 180), g.tagged('gate_s'):    # 南口外就是铁路
        for s in (-1, 1):
            X = s * 3.25; g.bx(X - .2, -.2, 0, X + .2, .2, .3, W('concrete'), bev=.02, skip='z'); m = 6
            for j in range(m): g.cyl(X, 0, .3 + .5 * j, .055, .5, 8, P('yellow' if j % 2 else 'black'), cap='t' if j == m - 1 else '')
            for t in (-.6, .6):
                with g.at(X, -.07 - .006 * (t > 0), 2.85, ry=t): g.boxes([[-.55, -.02, -.055, .55, .02, .055]], P('yellow'), 'yYzZxX'); g.boxes([[-.55 + .22 * j, -.024, -.055, -.55 + .22 * j + .11, .024, .055] for j in range(5)], P('black'), 'yY')
            for t in (-1, 1): g.cyl(X + t * .24, .0, 2.28, .10, .02, 8, P('black')); g.bx(X + t * .24 - .12, -.08, 2.20, X + t * .24 + .12, .02, 2.44, P('black'), bev=.02); g.quad((X + t * .24 - .08, -.086, 2.24), (X + t * .24 + .08, -.086, 2.24), (X + t * .24 + .08, -.086, 2.40), (X + t * .24 - .08, -.086, 2.40), L('red'), rnd=.9)
            g.cbox(X - .2, -.2, 0, X + .2, .2, 3)
        L_.lamp(g, (3.1, -.3, 2.3), '#FF6A5A', 5, 'neon')
    barrier(g, L_, 'A_barrier_west', -72.86, .25, 270, 5.9); barrier(g, L_, 'A_barrier_south', .1, -72.86, 180, 5.8)


def shrine(g, L_):
    """土地庙：一人多高的小庙，红漆门脸，香炉、供果、两盏灯，背后靠一棵大树。"""
    c = bs(26.2, 0); yaw = math.degrees(math.atan2(-PL.AA[0], -PL.AA[1]))
    with g.yaw(c[0], c[1], H2, yaw), g.tagged('shrine'):
        A, br, red = W('ashlar'), W('brick'), P('lacquer'); g.bx(-1.75, -1.15, 0, 1.75, 1.75, .18, A, bev=.02, skip='z'); g.bx(-1.30, -.35, .18, 1.30, 1.45, .50, A, bev=.02, skip='z'); w = .95
        for s in (-1, 1): g.boxes([[min(s * w, s * (w - .2)), 0, .5, max(s * w, s * (w - .2)), 1.25, 1.95]], br, 'xXyY'); g.quad((s * (w - .2) + (-.10 if s > 0 else .02), -.02, .62), (s * (w - .2) + (.16 if s > 0 else .28) - (0 if s > 0 else 0), -.02, .62), (s * (w - .2) + (.16 if s > 0 else .28), -.02, .62 + .9), (s * (w - .2) + (-.10 if s > 0 else .02), -.02, .62 + .9), P('crimson')) if False else None
        g.boxes([[-w + .2, 1.05, .5, w - .2, 1.24, 1.95]], br, 'yY'); g.quad((-w + .2, 1.04, .5), (w - .2, 1.04, .5), (w - .2, 1.04, 1.9), (-w + .2, 1.04, 1.9), P('crimson'), ao=.8); g.quad((-w + .2, 0, .505), (w - .2, 0, .505), (w - .2, 1.05, .505), (-w + .2, 1.05, .505), P('stone3'), ao=.8)
        g.boxes([[-w - .06, -.10, 1.62, w + .06, .02, 1.98]], D('beam_r'), 'yzZxX'); board(g, 0, -.13, 1.66, 1.0, 'sh_god', D('beam_l'), t=.03)
        [g.quad((s * .85 - .09, -.012, .56), (s * .85 + .09, -.012, .56), (s * .85 + .09, -.012, 1.56), (s * .85 - .09, -.012, 1.56), I('cp0l' if s < 0 else 'cp0r')) for s in (-1, 1)]
        gable(g, -w - .05, w + .05, -.12, 1.30, 1.98, 34, ov=.38, os_=.28, col='green', wallS=br, wood=D('beam_r'), q=2, vent=False, paint=True)
        # 土地公公：红袍、白须、金元宝
        x, y, z = 0, .72, .5; g.bx(-.36, .42, z, .36, 1.0, z + .26, D('beam_r'), bev=.02, skip='z'); z += .26; g.lathe([(.27, 0), (.25, .12), (.19, .34), (.12, .44)], 9, P('red'), True, x, y, z); ball(g, x, y - .02, z + .40, .125, P('skin'), 8); g.lathe([(.14, .585), (.13, .62), (.09, .72), (.001, .74)], 8, P('gold'), True, x, y, z); g.lathe([(.02, .22), (.075, .38), (.10, .47)], 7, P('white'), True, x, y - .10, z); g.quad((x + .02, y - .135, z + .53), (x + .07, y - .13, z + .53), (x + .07, y - .13, z + .55), (x + .02, y - .135, z + .55), P('black')); g.quad((x - .07, y - .13, z + .53), (x - .02, y - .135, z + .53), (x - .02, y - .135, z + .55), (x - .07, y - .13, z + .55), P('black')); g.lathe([(.05, .20), (.09, .25), (.04, .30)], 6, P('gold'), True, x, y - .22, z); g.tube([(x + .26, y - .10, z), (x + .24, y - .10, z + .72)], .016, 5, P('dkwood')); ball(g, x + .24, y - .10, z + .70, .05, P('wood3'), 6)
        # 供桌、香炉、供果、蜡烛
        g.bx(-.62, -.98, .18, .62, -.50, .66, W('ashlar'), bev=.02, skip='z'); g.quad((-.62, -.985, .22), (.62, -.985, .22), (.62, -.985, .62), (-.62, -.985, .62), P('red2')); zz = .66; g.lathe([(.07, 0), (.10, .03), (.17, .12), (.15, .18), (.17, .21), (.14, .21), (.13, .15)], 10, P('brass'), True, 0, -.76, zz); g.disc(0, -.76, zz + .17, .135, 10, P('ash')); [g.tube([(dx, -.76 + dy, zz + .16), (dx * 1.3, -.76 + dy * 1.3, zz + .42)], .006, 3, P('crimson')) for dx, dy in ((-.05, 0), (0, .03), (.05, -.02))]; bulbs(g, [(dx * 1.3, -.76 + dy * 1.3, zz + .425) for dx, dy in ((-.05, 0), (0, .03), (.05, -.02))], 'ember', .011)
        for s in (-1, 1):
            g.lathe([(.12, 0), (.12, .015), (.05, .03)], 8, P('white'), True, s * .28, -.74, zz); [ball(g, s * .28 + a, -.74 + b, zz + .02 + h, .045, P('orange'), 5) for a, b, h in ((-.045, -.03, 0), (.045, -.03, 0), (0, .05, 0), (0, 0, .07))]; g.cyl(s * .50, -.74, zz, .028, .18, 6, P('red')); bulbs(g, [(s * .50, -.74, zz + .215)], 'yellow', .03)
            X = s * 1.36; g.bx(X - .2, -.9, .18, X + .2, -.5, .34, A, bev=.02, skip='z'); g.lathe([(.12, .34), (.08, .44), (.08, .95), (.17, 1.05)], 6, A, True, X, -.7, 0); g.bx(X - .15, -.85, 1.05, X + .15, -.55, 1.36, A, bev=.02); [g.quad(*q, L('lcream'), rnd=.95) for q in ([(X - .10, -.856, 1.10), (X + .10, -.856, 1.10), (X + .10, -.856, 1.31), (X - .10, -.856, 1.31)], [(X + .10, -.544, 1.10), (X - .10, -.544, 1.10), (X - .10, -.544, 1.31), (X + .10, -.544, 1.31)], [(X + .156, -.80, 1.10), (X + .156, -.60, 1.10), (X + .156, -.60, 1.31), (X + .156, -.80, 1.31)], [(X - .156, -.60, 1.10), (X - .156, -.80, 1.10), (X - .156, -.80, 1.31), (X - .156, -.60, 1.31)])]; g.lathe([(.29, 1.36), (.27, 1.42), (.06, 1.56), (.09, 1.62), (.001, 1.70)], 6, A, False, X, -.7, 0)
            lantern(g, s * 1.05, -.40, 1.92, .13, .30, 'ln_god', 9, tassel=True)
        L_.lamp(g, (0, -.7, 1.5), '#FFB45E', 6, 'lantern'); L_.lamp(g, (0, .35, 1.35), '#FF8A50', 3, 'indoor'); L_.spot(g, 'earth_shrine', 'look', '土地庙', (0, -1.9, 0), math.pi); L_.stand(g, (-.55, -1.75, 0), math.pi, 'stand', 'elder'); g.cbox(-1.3, -.35, 0, 1.3, 1.45, 2.6); g.cbox(-.62, -.98, 0, .62, -.5, .9); [g.cbox(s * 1.36 - .2, -.9, 0, s * 1.36 + .2, -.5, 1.6) for s in (-1, 1)]; g.cquad((-1.75, -1.35, 0), (1.75, -1.35, 0), (1.75, -1.0, .18), (-1.75, -1.0, .18)); g.cquad((-1.75, -1.0, .18), (1.75, -1.0, .18), (1.75, 1.75, .18), (-1.75, 1.75, .18))
        L_.prop(g, 'tree_green_a', (.4, 4.2, 0)); L_.sound('shrine', (*c, H2 + 1), 12)


def lookout(g, L_):
    """南头的海湾望台：投币望远镜、长椅、指路牌。"""
    for x, a in ((-18.0, 180), (-9.5, 190)):
        with g.yaw(x, -71.2, H2, a):                        # 望远镜朝南
            g.cyl(0, 0, 0, .20, .06, 10, P('steel2')); g.cyl(0, 0, .06, .055, .98, 8, P('steel2'), cap=''); g.bx(-.13, -.12, 1.0, .13, .12, 1.18, P('mint'), bev=.03)
            with g.at(0, 0, 1.28, rx=-.06):
                for s in (-1, 1): g.tube([(s * .075, .24, 0), (s * .075, -.10, 0), (s * .075, -.34, 0)], [.05, .06, .085], 8, P('mint'), cap=True); g.disc(0, 0, 0, .01, 3, P('black'))
                g.bx(-.16, -.12, -.09, .16, .12, .09, P('teal'), bev=.03)
            g.cbox(-.2, -.2, 0, .2, .2, 1.4)
        L_.spot(None, f'binocular_{"w" if x < -14 else "e"}', 'look', '投币望远镜', (x, -70.4, H2), yaw=180)
    for x in (-21.5, -13.8, -6.6): L_.prop(None, 'bench_wood', (x, -69.0, H2), yaw=180); L_.stand(None, (x + .35, -69.05, H2 + .44), pose='sit', who=['elder', 'student', 'adult'][int(abs(x)) % 3], yaw=180)
    L_.spot(None, 'sit_bay', 'sit', '海湾望台的长椅', (-13.8 - .35, -69.05, H2 + .44), yaw=180); L_.prop(None, 'lamp_retro', (-16.2, -70.9, H2), yaw=180); L_.prop(None, 'lamp_retro', (-23.4, -65.5, H2), yaw=90); L_.lamp(None, (-16.2, -70.9, H2 + 3.6), '#FFD9A0', 8, 'street'); L_.lamp(None, (-23.4, -65.5, H2 + 3.6), '#FFD9A0', 8, 'street')


def boat(g, L_):
    """泊在桥下游的小木船，船头一盏灯。"""
    s = PL.CANAL.near(PL.B0) + 8.3; c, t = PL.CANAL.at(s); c = c + np.array([-t[1], t[0]]) * .72
    with g.at(m=frame(c, -np.array([-t[1], t[0]]), WATER)), g.tagged('boat'):    # 局部 y 顺水
        ys = np.array([-1.9, -1.45, -.7, 0, .7, 1.45, 1.9]); hw = np.array([.20, .40, .56, .60, .56, .40, .20]); zt = np.array([.46, .34, .26, .24, .26, .34, .46]); zb = np.array([.10, -.02, -.08, -.08, -.08, -.02, .10]); S, I_ = D('beam_w'), D('beam_l'); n = len(ys); Q = []; Q2 = []
        for i in range(n - 1):
            for s_ in (-1, 1): p = [(s_ * hw[i] * .82, ys[i], zb[i]), (s_ * hw[i + 1] * .82, ys[i + 1], zb[i + 1]), (s_ * hw[i + 1], ys[i + 1], zt[i + 1]), (s_ * hw[i], ys[i], zt[i])]; Q.append(p if s_ > 0 else p[::-1]); q = [(s_ * (abs(a) - .05), b, d + (.0 if k > 1 else .05)) for k, (a, b, d) in enumerate(p)]; Q2.append(q[::-1] if s_ > 0 else q)
            Q2.append([(-hw[i] * .78, ys[i], .06 + max(0, zb[i])), (hw[i] * .78, ys[i], .06 + max(0, zb[i])), (hw[i + 1] * .78, ys[i + 1], .06 + max(0, zb[i + 1])), (-hw[i + 1] * .78, ys[i + 1], .06 + max(0, zb[i + 1]))])
        g.quads(Q, S); g.quads(Q2, I_, ao=.82)
        for s_ in (-1, 1): g.tube([(s_ * hw[i], ys[i], zt[i]) for i in range(n)], .032, 4, D('beam_d'))
        for y in (-1.92, 1.92): g.quad((-.2, y, .10), (.2, y, .10), (.2, y, .46), (-.2, y, .46), S) if y < 0 else g.quad((.2, y, .10), (-.2, y, .10), (-.2, y, .46), (.2, y, .46), S)
        for y in (-1.0, .15): g.boxes([[-.52, y - .11, .20, .52, y + .11, .235]], I_, 'yYzZ')
        basket(g, .05, .75, .06, .24, .16, fill=(['orange', 'amber'], .06)); basket(g, -.15, 1.2, .08, .20, .14, fill=(['green', 'leaf'], .065)); g.tube([(-.3, -1.6, .32), (.38, 1.5, .44)], .022, 4, D('beam_l')); g.tube([(0, -1.72, .3), (0, -1.72, 1.15), (0, -1.95, 1.22)], .018, 4, P('dkwood')); lantern(g, 0, -1.95, 1.18, .13, .30, 'ln_plain', 9); L_.lamp(g, (0, -1.95, .8), '#FFB060', 4, 'lantern')


def build(g, L_):
    n = g.tris(); rep = {}
    def tick(k): nonlocal n; rep[k] = g.tris() - n; n = g.tris()
    for k, f in (('bridge', bridge), ('slab', slab), ('gate_e', gate_e), ('gate_n', gate_n), ('gates_ws', gates_ws), ('shrine', shrine), ('lookout', lookout), ('boat', boat)):
        with seeded(g, k): f(g, L_)
        tick(k)
    with seeded(g, 'tower'): top = tower(g, L_, 6.6, 6.2)
    tick('tower')
    with seeded(g, 'chimney'): chimney(g, L_, 44.5, -33.6, H0)
    tick('chimney'); return rep, top
