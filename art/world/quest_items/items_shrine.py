"""神社和秘密。"""
from parts import *


@item('wind_chime', '风铃', hang=True, yaw=12, pitch=12, frac=.88, collider='none')
def _():
    g = Grp()
    R, zc, k = .0425, .2330, .97
    A = np.radians([-44, -26, -6, 16, 40, 64])
    r2 = R - .0022
    inn = [(0, zc + r2 * k)] + [(r2 * math.cos(a), zc + r2 * k * math.sin(a)) for a in A[::-1]]
    out = [(R * math.cos(a), zc + R * k * math.sin(a)) for a in A] + [(0, zc + R * k)]
    sw = lambda V: np.clip((.30 - V[:, 2]) / .30, 0, 1) * .8
    g += lathe(inn + out, 32, 180).col('M_Qi_Glass').sway(sw)
    rr, zr = (R - .0011) * math.cos(A[0]), zc + R * k * math.sin(A[0])
    t = np.arange(32) / 32 * TAU
    g += tube(np.stack([rr * np.cos(t), rr * np.sin(t), 0 * t + zr], 1), .0019, 5, True).col(C('azure!', .3, 1)).sway(sw)

    def sh(u, v):
        a, b = u * TAU - PI / 2 - PI, rad(-36) + v * rad(92)
        q = R + .0008
        return q * np.cos(b) * np.cos(a), q * np.cos(b) * np.sin(a), zc + q * k * np.sin(b)
    g += sheet(sh, 30, 4, .0006, ang=180).col(X('chime_paint')).sway(sw)
    # 顶上的结和挂环
    zt = zc + R * k
    g += lathe(fillet([(0, zt - .0020, 0, 'bot'), (.0068, zt - .0014, 0), (.0072, zt + .0020, .0015), (.0030, zt + .0052, .001), (0, zt + .0056)], 1), 12, 60).col(C('azure!', .3, 1)).sway(sw)
    g += tube([(0, 0, zt + .004), (0, 0, zt + .018)], .0011, 5).col(C('crimson', .4, .9))
    g += ell(.0040, .0040, .0036, 9, 6).mv(0, 0, zt + .0100).col(C('crimson!', .2, 1))
    g += ring(.0072, .0011, 14, 5, 'gold').rx(90).mv(0, 0, zt + .0250)
    # 铃舌和短册
    ys = .0045 * math.sin(5.5)
    g += tube([(0, 0, zt - .003), (0, 0, .2), (0, 0, .180), (0, ys, .150)], .0008, 4).col(C('crimson', .4, .9)).sway(sw)
    g += lathe(fillet([(0, .1880, 0, 'bot'), (.0046, .1890, .0012), (.0040, .2200, .0012), (0, .2210)], 1), 10, 60).col(C('teal!', .1, 1)).sway(sw)
    g += ell(.0050, .0050, .0046, 10, 6).mv(0, 0, .1830).col(C('coral!', .2, 1)).sway(sw)

    def st(u, v):
        return (u - .5) * .0375 + .020 * np.clip(1 - v, 0, 1) ** 1.6, .0045 * np.sin(v * 5.5) + (u - .5) * .010 * (1 - v), v * .1500
    g += sheet(st, 2, 9, .0008).col(X('strip'), back=C('ice', .4, .8), edge=C('sky', .8, by='k')).sway(sw)
    g += capsule((-.0175, ys, .1500), (.0175, ys, .1500), .0018, 6).col(C('crimson!', .3, .95)).sway(sw)
    return ground(g)


@item('ema_board', '绘马', yaw=-12, pose=(('x', 55), ('y', -5)))
def _():
    g = Grp()
    W, H, s = .145, .1022, .030
    P = [(-W / 2, -H / 2), (W / 2, -H / 2), (W / 2, H / 2 - s), (0, H / 2), (-W / 2, H / 2 - s)]
    p = prism(roundpoly(P, .0020, 2), .0085, .0014, 1)
    planar(p, ['top'], ((1, 0, 0), (0, 1, 0)), rect=(-W / 2, -H / 2, W / 2, H / 2))
    g += p.col(C('wood', .2, .8), top=X('ema'), bot=X('wood'), bev=C('wood', .8, 1))
    # 屋檐
    e = lambda o, x: (x * (W / 2 + .0070), H / 2 - s * (1 + .0070 / (W / 2)) + o)
    roof = [e(-.0010, -1), (0, H / 2 - .0010), e(-.0010, 1), e(.0085, 1), (0, H / 2 + .0085), e(.0085, -1)]
    g += prism(ccw(np.array(roof)), .0125, .0016, 1).mv(0, 0, -.0000).col(C('chestnut', .3, .85), bev=C('brown', .7, 1))
    # 穿绳孔和绳结
    y0 = H / 2 - .0130
    g += lathe([(0, .0084, 'bot'), (.0050, .0084), (.0052, .0094), (.0034, .0096), (.0030, .0088, 'in'), (0, .0088)], 14).mv(0, y0, 0).col(M('gold'), **{'in': C('ink', .0, .1)})
    P = [(-.0012, y0, .0096), (-.0050, y0 + .010, .0140), (-.0045, y0 + .024, .0142), (0, y0 + .032, .0098), (.010, y0 + .046, .0040), (.020, y0 + .066, .0024), (.016, y0 + .086, .0024), (0, y0 + .094, .0024), (-.016, y0 + .086, .0024), (-.020, y0 + .066, .0024), (-.010, y0 + .046, .0040),
         (.0015, y0 + .033, .0140), (.0055, y0 + .024, .0142), (.0050, y0 + .010, .0140), (.0012, y0, .0096)]
    g += cord(catmull(P, 4, False), .0022, 'rope_rw', 6, 4, 60)
    g += ell(.0062, .0052, .0046, 9, 6).mv(0, y0 + .0330, .0104).col(C('red', .2, .95))
    for x, a in ((-.0125, 18), (.0125, -14)):
        g += tube([(0, y0 + .033, .009), (x * .6, y0 + .026, .013), (x, y0 + .0175, .0150)], .0010, 5).col(C('red', .4, .9))
        g += jingle(.0058, n=10, loop=False).rx(-50).rz(a).mv(x, y0 + .0125, .0142)
    return ground(center(g))


@item('omikuji', '签文', yaw=-14, pose=(('x', 54), ('y', -6)))
def _():
    g = Grp()
    H = .196
    f = H / 8

    def z(x, y):
        q = (y + H / 2) / f
        return .0010 + .0034 * (1 - np.abs(q % 2 - 1)) + .0010 * (2 * x / .07) ** 2 + .012 * np.clip((y - .070) / .028, 0, 1) ** 2
    g += page(.070, H, 4, 16, .0007, z).smooth(14).col(X('omikuji'), back=C('paper', .5, .85), edge=C('grey1', .7, by='k'))
    # 折好打了结的另一张
    k = Grp()
    pt = circle(.0128, 5, a0=90)
    k += prism(roundpoly(pt, .0012, 1), .0042, .0010, 1).col(C('white', .5, .9), top=X('omikuji', (.08, .865, .92, .965)))
    for s in (-1, 1):
        P = catmull([(s * .004, -.003, .0022), (s * .013, -.0045, .0030), (s * .022, -.010, .0050), (s * .031, -.012, .0030), (s * .038, -.018, .0012)], 3, False)
        k += ribbon(P, .0110, .0014).col(C('white', .35, .95), edge=C('grey1', .7, by='k'))
        q = P + [0, 0, .0011]
        k += ribbon(q[2:-1], .0016, .0008).col(C('red', .5, .8))
    g += k.rz(24).mv(.066, -.066, 0)
    # 落下来的两瓣樱花
    for x, y, r, s in ((-.046, -.084, 40, 1.), (.052, .030, -60, .8)):
        o = np.array([(0, -.0085), (.0050, -.0030), (.0062, .0030), (.0030, .0078), (0, .0052), (-.0030, .0078), (-.0062, .0030), (-.0050, -.0030)]) * s
        g += prism(catmull(o, 2), .0014, .0005, 1).rz(r).mv(x, y, 0).col(C('pink', .3, .8), top=C('pink', .72, .72), bev=C('blush', .6, .8))
    return ground(center(g))


def _foxface(P):
    x = np.abs(P[:, 0])
    Q = np.c_[x, P[:, 1:]]
    d = s_ell(P, (0, .030, .098), (.084, .064, .076))
    d = smin(d, s_ell(P, (0, .012, .118), (.060, .056, .050)), .030)
    d = smin(d, s_ell(Q, (.052, .022, .078), (.036, .036, .040)), .030)
    d = smin(d, s_cap(P, (0, -.006, .062), (0, -.066, .050), .040, .0150), .040)
    d = smin(d, s_cap(P, (0, .010, .034), (0, -.024, .024), .028, .014), .026)
    m = rotm('y', 13)
    e = s_ell(s_rot(Q, m, (.0565, .024, .184)), (0, 0, 0), (.0275, .0200, .0520))
    e = smax(e, -s_ell(s_rot(Q, m, (.0565, .000, .183)), (0, 0, 0), (.0165, .0135, .0390)), .006)
    return smin(d, e, .016)


def _foxshell(P):
    h = _foxface(P)
    d = smax(h, -(h + .0070), .0025)
    d = smax(d, P[:, 1] - .034, .0030)
    chip = (.2150 - P[:, 2]) * .866 + (.0640 - P[:, 0]) * .5 + .0011 * np.sin(P[:, 0] * 520) + .0006 * np.sin(P[:, 1] * 900)      # 左耳朵缺一个角
    return smax(d, -chip, .0010)


@item('mask_fox', '狐狸面具', yaw=18, pitch=14)
def _():
    g = Grp()
    lo, hi = (-.105, -.095, -.004), (.105, .046, .246)
    p = sdf(_foxshell, lo, hi, .0036, 1440, lambda c, n: 'x')
    h = _foxface(np.array([p.V[list(f)].mean(0) for f in p.F]))
    ny = np.array([newell(p.V[list(f)])[1] for f in p.F])
    p.T = ['front' if a > -.0034 and b < .62 else 'back' for a, b in zip(h, ny)]
    planar(p, ['front'], ((1, 0, 0), (0, 0, 1)), rect=(-.0965, .0065, .0965, .2357))
    g += p.col(X('fox'), back=C('cream', .1, .6))
    # 两侧的红绳、铃铛和流苏
    for s in (-1, 1):
        a = np.array([s * .0800, .0260, .1130])
        g += stud(.0068, .0036, 'gold', 12).rx(90).rz(s * 58).mv(*(a + [s * .0030, -.0060, 0]))
        S = catmull([a, a + [s * .012, .002, -.004], a + [s * .021, .000, -.030], a + [s * .019, -.004, -.052]], 4, False)
        g += cord(S, .0021, 'rope_red', 6, 4, 12)
        e = S[-1]
        g += jingle(.0092, n=10).mv(*(e + [0, 0, -.0085]))
        g += tassel(.036, .0052, 'crimson', 'gold', 9).mv(*(e + [0, 0, -.0170]))
    return ground(center(g.sc(.78)))      # 小孩戴的


@item('paper_lantern', '莲花河灯', yaw=14, pitch=27, collider='cylinder', lamps=[((0, 0, .075), '#FFC98A', 2.5)])
def _():
    g = Grp()
    n = 40
    p = lathe([(0, 0, 'bot'), (.098, 0, 'side'), (.1170, .0062), (.1185, .0092, 'side'), (.0990, .0052, 'top'), (.050, .0060, 'top'), (0, .0062)], n, 50).col(C('forest', .3, .9), top=X('lotus_leaf'), bot=C('forest'))

    def wav(V):
        a, r = np.arctan2(V[:, 1], V[:, 0]), np.hypot(V[:, 0], V[:, 1])
        k = np.clip((r - .09) / .028, 0, 1)
        return np.c_[V[:, 0] * (1 + .025 * k * np.sin(a * 4)), V[:, 1] * (1 + .025 * k * np.sin(a * 4)), V[:, 2] + k * .0032 * np.sin(a * 6)]
    g += p.warp(wav)

    def petal(r0, r1, h, W, tip, lit=True):
        def f(u, v):
            s = (u - .5) * 2
            w = W * np.interp(v, [0, .2, .4, .6, .8, 1], [.44, .80, .98, .97, .70, .07])
            r = r0 + (r1 - r0) * np.sin(np.clip(v, 0, 1) * PI / 2 * 1.12) - (s * w) ** 2 * 9
            return s * w * .5, -r, .0085 + h * np.maximum(v, 0) ** 1.35 + tip * np.clip(v - .7, 0, 1) + (s * w) ** 2 * 5
        return sheet(f, 2, 5, .0016, ang=70).col(X('petal', mat='M_Qi_Pink'), back=X('petalg', mat='M_Qi_Screen') if lit else X('petal', mat='M_Qi_Pink'), edge=C('pink', .8, by='k'))
    for k in range(8):
        g += petal(.034, .1040, .034, .0500, .010, False).rz(45 * k + 22.5)
    for k in range(8):
        g += petal(.028, .0800, .060, .0440, .008).rz(45 * k)
    for k in range(6):
        g += petal(.022, .0530, .076, .0350, .004).rz(60 * k + 12)
    # 蜡烛和火苗
    g += lathe(fillet([(0, .006, 0, 'bot'), (.0165, .006, 0), (.0165, .0450, .003, 'side'), (.0120, .0440, .001, 'melt'), (0, .0430)], 1), 14, 50).col(C('cream', .4, 1), melt=C('g_warm', .3, .6))
    g += lathe([(0, .0430, 'bot'), (.0010, .0430), (.0008, .0520), (0, .0520)], 5).col(C('ink'))
    g += lathe([(0, .0470), (.0052, .0520), (.0074, .0590), (.0054, .0700), (.0020, .0800), (0, .0860)], 10, 180).col(C('g_gold', .2, 1))
    g += lathe([(0, .0050, 'bot'), (.0340, .0050), (.0410, .0090), (.0330, .0140, 'top'), (0, .0150)], 16, 60).col(C('leaf', .3, .9), top=C('g_warm', .3, by='k'))      # 花托
    return center(g)


@item('bell_small', '小铃铛', yaw=16, pitch=22, frac=.78)
def _():
    g = Grp()
    r = .0205
    g += jingle(r, 'gold', 22)
    sk = prism(sakura2d(.0068, 5), .0010, .0004, 1).col(C('gold', .9, 1, lift=0))
    g += sk.mv(0, 0, r * .985).rx(68)
    for s in (-1, 1):
        g += prism(sakura2d(.0042, 5), .0008).col(C('gold', .95, 1, lift=0)).mv(0, 0, r * .99).rx(62).rz(s * 42)
    # 红绳：穿过顶环，打蝴蝶结，一头垂到地上
    zt = r * 1.44
    P = catmull([(0, 0, zt - .001), (-.004, .002, zt + .006), (-.0100, .005, zt + .018), (-.0070, .008, zt + .030), (.0040, .009, zt + .032), (.0100, .006, zt + .022), (.0050, .002, zt + .008), (0, 0, zt - .001)], 4, False)
    g += cord(P, .0016, 'rope_red', 6, 4, 36)
    g += bow(.0170, .0125, .0030, .001, .003, 4, tails=False).mv(0, -.0028, zt + .0030).col(C('crimson', .25, .95), edge=C('red', .9, by='k'))
    for s in (-1, 1):
        q = catmull([(s * .001, -.004, zt + .002), (s * .012, -.010, zt - .003), (s * .0235, -.008, r * .55), (s * .0275, -.008, -r * .55), (s * .0300, -.014, -r + .0018), (s * .0350, -.022, -r + .0016)], 4, False)
        g += cord(q, .0014, 'rope_red', 5, 4, 24)
        d = unit(q[-1] - q[-2])
        g += tassel(.0150, .0026, 'crimson', 'gold', 8).rx(88).rz(math.degrees(math.atan2(d[0], -d[1]))).mv(*(q[-1] + [0, 0, .0016]))
    return ground(center(g))


@item('stone_whale', '小石鲸', yaw=-34, pitch=22)
def _():
    g = Grp()
    w = whale3d(.168, 1700, 'stonew', .021)
    g += w
    s = .168 / 1.05
    f = lambda P: whale_sdf(np.asarray(P) / s) * s
    # 背上的苔藓和落花
    for x, y, rx, ry, sd in ((-.013, -.012, .018, .022, 1), (.014, .012, .011, .013, 2), (.000, .038, .0075, .0100, 3)):
        q = np.random.default_rng(sd)
        k = q.uniform(-.16, .16, 9)

        def sh(u, v, x=x, y=y, rx=rx, ry=ry, k=k):
            a = u * TAU
            m = 1 + np.interp(a % TAU, np.arange(9) / 8 * TAU, np.r_[k[:8], k[0]])
            P = onto(f, np.stack([(x + rx * v * m * np.cos(a)).ravel(), (y + ry * v * m * np.sin(a)).ravel(), np.zeros(a.size)], 1), (0, 0, -1), 0)
            z = P[:, 2].reshape(a.shape) + .0022 * np.sqrt(np.clip(1 - v ** 2, 0, 1)) - .0004
            return P[:, 0].reshape(a.shape), P[:, 1].reshape(a.shape), z
        V, F, UV = [], [], []
        nu, nv = 14, 3
        U, W = np.meshgrid(np.arange(nu) / nu, np.arange(1, nv + 1) / nv)
        X_, Y_, Z_ = sh(U, W)
        c = sh(np.zeros((1, 1)), np.zeros((1, 1)))
        V = [(float(c[0][0, 0]), float(c[1][0, 0]), float(c[2][0, 0]))] + list(zip(X_.ravel(), Y_.ravel(), Z_.ravel()))
        F = [(0, 1 + i, 1 + (i + 1) % nu) for i in range(nu)] + [(1 + j * nu + i, 1 + (j + 1) * nu + i, 1 + (j + 1) * nu + (i + 1) % nu, 1 + j * nu + (i + 1) % nu) for j in range(nv - 1) for i in range(nu)]
        m = Part(V, F, None, None, 80)
        g += m.col(C('moss', .35, 1))
    for x, y, rz in ((.004, -.050, 24), (-.052, -.046, -60)):       # 一片在头顶，一片在地上
        e = onto(f, [(x, y, 0)], (0, 0, -1), 0)[0] if x > 0 else np.array([x, y, g.lo[2] - .0012])
        o = np.array([(0, -.0085), (.0050, -.0030), (.0062, .0030), (.0030, .0078), (0, .0052), (-.0030, .0078), (-.0062, .0030), (-.0050, -.0030)])
        g += prism(catmull(o, 2), .0014, .0005, 1).rx(6).rz(rz).mv(e[0], e[1], e[2] + .0016).col(C('pink', .4, .9), top=C('sakura', .85, .85), bev=C('blush', .8, 1))
    # 有人供了两枚硬币
    for x, y, z, a in ((.050, -.060, 0, 0), (.056, -.053, .0021, 5)):
        g += lathe(fillet([(0, 0, 0, 'bot'), (.0105, 0, .0004), (.0105, .0020, .0004), (.0088, .0020, 0, 'top'), (0, .0016)], 1), 18).rx(a).mv(x, y, z).col(M('gold'), top=X('coin_b'))
    return ground(center(g))


@item('key_brass', '黄铜钥匙', yaw=0, pose=FLAT, roll=-28)
def _():
    g = Grp()
    z = .0030
    p = prism(sakura2d(.0175, 5), .0046, .0004, 1, holes=[circle(.0060, 14)]).col(M('oldbrass'), top=C('oldbrass', .72, .72), bev=C('brass', .7, 1, by='n', lift=.1)).opt(ao=.45)
    g += p.mv(-.0290, 0, z - .0023)
    g += torus(.0068, .0011, 16, 5).mv(-.0290, 0, z + .0020).col(M('gold'))
    prof = [(0, -.0145, 'bot'), (.0040, -.0145), (.0048, -.0130), (.0048, -.0112), (.0032, -.0098), (.0030, .0020), (.0042, .0030), (.0042, .0050), (.0030, .0060), (.0030, .0400), (.0040, .0410), (.0040, .0432), (.0022, .0452), (0, .0455)]
    g += lathe(prof, 12, 50).ry(90).mv(0, 0, z).col(M('oldbrass'))
    bit = [(.0230, -.0020), (.0390, -.0020), (.0390, -.0150), (.0345, -.0150), (.0345, -.0105), (.0318, -.0105), (.0318, -.0150), (.0272, -.0150), (.0272, -.0085), (.0230, -.0085)]
    g += prism(ccw(np.array(bit)), .0032, .0007, 1).mv(0, 0, z - .0016).col(M('oldbrass'), top=C('oldbrass', .72, .72), bev=C('brass', .8, 1, lift=.1))
    # 木牌
    t = Grp()
    o = roundpoly([(-.0110, -.0176), (.0110, -.0176), (.0110, .0120), (.0062, .0176), (-.0062, .0176), (-.0110, .0120)], .0016, 2)
    t += prism(o, .0036, .0008, 1).col(C('wood', .3, .8), top=X('key_tag'), bot=X('wood'), bev=C('wood', .8, 1))
    t += lathe([(0, .0035, 'bot'), (.0022, .0035), (.0023, .0041), (0, .0041)], 10).mv(0, .0125, 0).col(C('ink', .1, .3))
    g += t.rz(24).mv(-.0360, -.0430, 0)
    c, s = math.cos(rad(24)), math.sin(rad(24))
    h = np.array([-.0360 - .0125 * s, -.0430 + .0125 * c, .0040])
    P = catmull([h, h + [.0030, .0060, .0010], (-.0335, -.0165, .0062), (-.0290, -.0050, .0068), (-.0270, .0010, .0020)], 4, False)
    g += cord(P, .0011, 'rope_red', 5, 4, 14)
    P = catmull([h, h + [-.0030, .0070, .0010], (-.0420, -.0160, .0062), (-.0330, -.0055, .0068), (-.0300, .0020, .0020)], 4, False)
    g += cord(P, .0011, 'rope_red', 5, 4, 14)
    return ground(center(g))


@item('key_card', '通行卡', yaw=-14, pose=(('x', 54), ('y', -6)))
def _():
    g = Grp()
    W, H = .0856, .0540
    p = prism(rrect(W, H, .0036, 4), .0022, .0006, 2, holes=[rrect(.0150, .0034, .0016, 2) + [0, H / 2 - .0052]], hb=.0003)
    planar(p, ['top', 'bot'], ((1, 0, 0), (0, 1, 0)), rect=(-W / 2, -H / 2, W / 2, H / 2))
    g += p.col(C('white!', .4, .8), top=X('keycard'), bot=C('navy'), bev=C('white!', .7, 1), hole=C('grey2'))
    # 透明扣带
    y0 = H / 2 - .0052
    g += prism(rrect(.0100, .0300, .0030, 3), .0009, .0002, 1).mv(0, y0 + .0085, .0026).col('M_Qi_GlassBlue')
    g += stud(.0036, .0014, 'steel', 12).mv(0, y0 + .0060, .0034)
    g += ring(.0036, .0009, 12, 5).mv(0, y0 + .0240, .0030)
    # 伸缩扣
    r = Grp()
    r += lathe(fillet([(0, 0, 0, 'bot'), (.0168, 0, .0015), (.0168, .0085, .0025), (.0140, .0092, .0004, 'cap'), (0, .0096)], 1), 26, 50).col(C('navy2!', .2, .95), cap=C('green!', .6, .7))
    r += lathe([(.0150, .0086), (.0146, .0100), (.0140, .0100), (.0136, .0088)], 26, 60).col(M('steel'))
    r += prism(whale2d(.0165, 2), .0009, .0002, 1).mv(0, -.0004, .0092).col(C('white!', .7, .95))
    r += rbox(.0105, .0070, .0030, .0010, .0008, 1, 1).mv(0, -.0165, .0014).col(M('steel'))
    r += rbox(.0120, .0170, .0022, .0030, .0008, 2, 1).mv(0, .0205, .0022).col(M('steel'))
    r += ring(.0040, .0010, 12, 5).mv(0, .0300, .0030)
    ry = y0 + .0610
    g += r.rz(6).mv(0, ry, 0)
    g += tube(catmull([(0, y0 + .0262, .0032), (.0008, y0 + .0330, .0032), (.0014, ry - .0190, .0030)], 3, False), .0008, 5).col(C('ink', .3, .8))
    return ground(center(g))


@item('ticket_zero', '第零号车票', yaw=-14, pose=(('x', 54), ('y', -6)), lamps=[((0, 0, .03), '#3FBF7F', 1.2)], glow=1.5)
def _():
    g = Grp()
    W, H, c = .0880, .0471, .00392
    x, y = W / 2, H / 2
    rem = [5, 4, 4, 3, 2, 2, 1]            # 右上角每一列少掉的格数
    P = [(-x, -y), (x, -y), (x, y - rem[0] * c)]
    for i, r in enumerate(rem):
        P.append((x - (i + 1) * c, y - r * c))
        P.append((x - (i + 1) * c, y - (rem[i + 1] if i + 1 < len(rem) else 0) * c))
    P += [(-x, y)]
    # 左边半圆检票口
    a = np.radians(np.linspace(90, -90, 7))
    P += [(-x + .0034 * math.cos(t), .0034 * math.sin(t)) for t in a]
    P = np.array(P)
    keep = np.linalg.norm(P - np.roll(P, 1, 0), axis=1) > 1e-7
    P = ccw(P[keep])
    rim = prism(inset(P, -.0021), .0020, .0006, 1)
    planar(rim, ['bot'], ((-1, 0, 0), (0, 1, 0)), rect=(-x, -y, x, y))
    g += rim.col(C('g_deep', .2, .8), bev=C('g_green', .2, .7), top=C('g_green', .25, by='k'), bot=X('zero_back'))
    t = prism(P, .0016, .0003, 1, z=.0013)
    planar(t, ['top'], ((1, 0, 0), (0, 1, 0)), rect=(-x, -y, x, y))
    g += t.col(C('g_green', .6, 1), top=X('zero_front'))
    # 正在化成像素的一角
    q = np.random.default_rng(11)
    for i, j, s, z in ((0, 4, .80, 0), (1, 3, .86, 0), (0, 2.4, .62, 0), (2, 3, .74, 0), (3, 2, .80, 0), (1.5, 1.6, .50, 0), (4, 1, .74, 0), (5, 1, .60, 0), (-1, 3.2, .46, 0), (3, .6, .46, 0), (-.8, 5.4, .36, 0), (6, 0, .62, 0), (2.4, .2, .34, 0)):
        k = c * s
        g += rbox(k, k, .0030 * (.6 + .5 * s), 0, .0003, 1, 1).rz(q.uniform(-7, 7)).mv(x - (i + .5) * c + .0006, y - (j - .5) * c + .0006, .0003).col(C('g_deep', .3, 1), top=C('g_green' if s > .62 else 'g_deep', .45, by='k'))
    return ground(center(g))


@item('beacon_core', '信标核心', yaw=20, pitch=20, frac=.82, collider='cylinder', lamps=[((0, 0, .135), '#6FF0E0', 4)])
def _():
    g = Grp()
    hx = lambda pr, seg=1: bevel(lathe(pr, 6, 20), .0030, seg)
    g += hx([(0, 0), (.0900, 0), (.0900, .0200), (.0800, .0260), (0, .0260)]).col(C('navy2!', .25, .85), bev=C('navy2!', .75, 1, by='k'))
    g += lathe([(0, .0255, 'bot'), (.0790, .0255), (.0790, .0318), (0, .0318)], 6, 20).col(C('g_cyan', .5, .8))
    g += hx([(0, .0312), (.0790, .0312), (.0790, .0400), (.0680, .0540), (0, .0540)]).col(C('white!', .3, .9), bev=C('white!', .9, 1, by='k'))
    # 底座正面的鲸徽和两侧螺丝
    g += prism(whale2d(.0240, 2), .0016).rx(90).mv(0, -.0900 * math.cos(rad(30)) + .0002, .0110).col(C('g_cyan', .8, by='k'))
    # 玻璃罩、晶体、字环
    g += lathe(fillet([(0, .0520, 0), (.0560, .0520, .002), (.0610, .0640, .010), (.0610, .2000, .010), (.0540, .2120, 0), (0, .2120)], 1), 22, 60, planar_tags=()).col('M_Qi_GlassTeal')
    cr = bevel(lathe([(0, .0660), (.0270, .1080), (.0315, .1420), (0, .2020)], 6, 20), .0022, 1)
    g += cr.rz(18).col(C('g_cyan', .25, .95, rng=(.066, .202)), bev=C('g_white', .9, by='k'))
    p = lathe([(.0430, .0910), (.0448, .0910), (.0448, .0970), (.0430, .0970), (.0430, .0910)], 18, 50)
    g += p.rot('x', -8, (0, 0, .094)).col(C('g_blue', .5, .8))
    p = lathe([(.0760, .1210), (.0774, .1210, 'gl'), (.0774, .1490, 'side'), (.0760, .1490), (.0760, .1210)], 30, 50)
    g += rewrap(p, 'gl', 2).col(C('teal', .2, .5), gl=X('glyph'))
    for z in (.1200, .1500):
        t = np.arange(30) / 30 * TAU
        g += tube(np.stack([.0770 * np.cos(t), .0770 * np.sin(t), 0 * t + z], 1), .0024, 4, True).col(M('gold'))
    # 三根支柱
    for a in (-30, 90, 210):
        S = [(.0740, 0, .0440), (.0850, 0, .0620), (.0850, 0, .1950), (.0700, 0, .2190), (.0560, 0, .2210)]
        g += sweep(rrect(.0140, .0120, .0030, 1), catmull(S, 2, False), up=(0, 1, 0)).rz(a).col(C('white!', .2, .95))
        for z in (.0720, .1880):
            g += stud(.0040, .0020, 'gold', 8).ry(90).mv(.0913, 0, z).rz(a)
    # 顶盖和提环
    g += hx([(0, .2100), (.0660, .2100), (.0660, .2210), (.0520, .2330), (0, .2330)]).col(C('navy2!', .3, .9), bev=C('navy2!', .8, 1, by='k'))
    g += lathe(fillet([(0, .2325, 0, 'bot'), (.0220, .2325, 0), (.0220, .2390, .002), (0, .2395)], 1), 16).col(M('gold'))
    g += tube(arc((0, 0, .2390), .0165, 0, 180, 9), .0032, 6).col(M('steel'))
    return center(g)
