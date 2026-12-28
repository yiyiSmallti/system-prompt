"""三档宝箱。盖子是单独的 A_lid，原点在背后的转轴上，绕 X 转 -105 度打开。"""
from parts import *


def _box(W, D, H, r, t, fl, b, cs=2, z=0, sx=1, sy=1):
    """带内腔的箱体，外壁 front back left right side，口沿 rim，内壁 in，内底 floor。"""
    e = min(b, t * .3)
    rr = lambda i, zz: np.c_[rrects(W - 2 * i, D - 2 * i, max(r - i, 3e-4), cs, sx, sy), np.full(4 * (cs + 1) + 2 * (sx - 1) + 2 * (sy - 1), zz)]
    R = [(b, 0, 'bev'), (b * .3, b * .3, 'bev'), (0, b, 'side'), (0, H - e, 'lip'), (e, H, 'rim'), (t - e, H, 'lip'), (t, H - e, 'in'), (t, fl, None)]
    p = skin([rr(i, zz) for i, zz, _ in R], [q[2] for q in R[:-1]], 'bot', 'floor')
    planar(p, ['floor', 'bot'], ((1, 0, 0), (0, 1, 0)), rect=(-W / 2, -D / 2, W / 2, D / 2))
    face4(p, W, D, 0, H, .99)
    ftile(p, 'rim')
    return p.mv(0, 0, z)


def _panels(W, D, z0, z1, t, region, k=1., b=.006):
    """四块软衬板，贴着净宽 W、净深 D 的内壁。k 是每米铺几遍贴图。"""
    g = Grp()
    h = z1 - z0
    for w, x, y, rz in ((W - .0012, 0, D / 2 - t / 2 - .0006, 0), (W - .0012, 0, -D / 2 + t / 2 + .0006, 180), (D - 2 * t - .0030, -W / 2 + t / 2 + .0006, 0, 90), (D - 2 * t - .0030, W / 2 - t / 2 - .0006, 0, -90)):
        p = rbox(w, t, h, t * .30, b, 1, 1, z=z0, b0=0)
        planar(p, ['bev', 'side'], ((1, 0, 0), (0, 0, 1)), rect=(-w / 2, z0, w / 2, z1))
        q = X(region, (0, 0, min(w * k, 1), min(h * k, 1)))
        g += p.col(q).rz(rz).mv(x, y, 0)
    return g


@item('chest_a', '快递宝箱', yaw=24, pitch=22, icon_open=50, frac=.82)
def _():
    W, D, H, t = .600, .410, .270, .012
    b = Grp()
    p = _box(W, D, H, .010, t, t, .004, 1, sx=7, sy=5)
    b += p.col(C('kraft', .2, .8), front=X('card', (0, 0, 1, .45)), back=X('card', (0, .5, 1, .95)), left=X('card', (.1, .0, .78, .45)), right=X('card', (.2, .5, .88, .95)), side=X('card', (0, 0, 1, .4)), rim=X('flute'), lip=C('kraft', .6, .9), floor=X('cardin'), bot=C('kraft', .2),
               **{'in': C('kraft', .1, .6)})
    for x in (-.205, .205):       # 胶带当箍
        for s in (0, 180):
            k = rbox(.070, .0030, H - .010, 0, .0008, 1, 1, z=.005).col(C('cream', .4, .8), front=X('tape', (0, 0, .73, 1), rot=1))
            b += k.mv(x, -D / 2 - .0008, 0).rz(s)
    b += rbox(.206, .0030, .1416, 0, .0006, 1, 1, z=.026).mv(0, -D / 2 - .0008, 0).rot('y', 2.2, (0, 0, .097)).col(C('white', .5, .8), front=X('ship'))
    for sx in (-1, 1):            # 护角
        for sy in (-1, 1):
            o = [(0, 0), (-.058, 0), (-.058, .0035), (-.0035, .0035), (-.0035, .058), (0, .058)]
            q = prism(ccw(np.array(o)), .058, .0008, 1)
            q.sc(sx, -sy, 1).mv(sx * (W / 2 + .0024), sy * (D / 2 + .0024), 0)
            b += q.col(C('tan', .3, .85), bev=C('sand', .7, 1))
    for s in (-1, 1):             # 侧面：小图标、铜眼和麻绳提手
        b += rbox(.190, .0026, .095, 0, .0005, 1, 1, z=.045).rz(90 * s).mv(s * (W / 2 + .0008), 0, 0).col(C('kraft', .5, .8), front=X('marks'))
        for y in (-.062, .062):
            b += lathe([(0, 0, 'bot'), (.0140, 0), (.0130, .0044), (.0070, .0044, 'in'), (0, .0040)], 9).ry(90 * s).mv(s * (W / 2 - .0002), y, .196).col(M('oldbrass'), **{'in': C('ink')})
        P = catmull([(s * (W / 2 + .002), -.062, .196), (s * (W / 2 + .022), -.058, .188), (s * (W / 2 + .034), -.028, .167), (s * (W / 2 + .034), .028, .167), (s * (W / 2 + .022), .058, .188), (s * (W / 2 + .002), .062, .196)], 3, False)
        b += cord(P, .0085, 'rope_straw', 6, 4, 8)
    btn = lambda: lathe([(0, 0, 'bot'), (.0170, 0), (.0170, .0030), (.0156, .0042), (0, .0044)], 11).col(C('crimson', .3, .9)) + stud(.0050, .0030, 'gold', 7).mv(0, 0, .0036)
    b += btn().rx(90).mv(0, -D / 2 - .0002, .192)
    # 内衬：四壁气泡膜，底下碎纸
    b += _panels(W - 2 * t, D - 2 * t, .012, H - .020, .014, 'bubble', 3.4, .005)

    def nest(u, v):
        x, y = (u - .5) * (W - 2 * t - .030), (v - .5) * (D - 2 * t - .030)
        r = np.maximum(np.abs(u - .5), np.abs(v - .5)) * 2
        return x, y, .042 + .030 * r ** 2.4 + .0065 * np.sin(x * 37 + 1) * np.cos(y * 43) + .0045 * np.sin(x * 71 + y * 57)
    b += sheet(nest, 7, 5, .0060, ang=80).col(X('shred'), edge=C('sand', .4, by='k'), back=C('sand', .2, by='k')).opt(ao=.7)
    # ---- 盖子：拱形硬纸板
    l = Grp()
    yf, yb, z0, zs, zh = -D / 2 - .0070, D / 2, H + .0012, .046, .098
    ym, hw = (yf + yb) / 2, (yb - yf) / 2
    a = np.radians(np.linspace(0, 180, 12))

    def arch(d):
        return np.array([(yb - d, z0)] + [(ym + (hw - d) * np.sign(math.cos(q)) * abs(math.cos(q)) ** .86, z0 + zs + (zh - d) * abs(math.sin(q)) ** .92) for q in a] + [(yf + d, z0)])
    o, i = arch(0), arch(t)
    W2 = W + .010
    p = extx(np.vstack([o, i[::-1]]), W2, .0016, 1, ang=36)
    cz = z0 + zs * .5

    def tg(c, n, old):
        if old in ('top', 'bot', 'bev'):
            return old
        if abs(n[2]) > .999 and c[2] < z0 + 1e-5:
            return 'edge'
        return 'arch' if n[1] * (c[1] - ym) + n[2] * (c[2] - cz) > 0 else 'in'
    p.retag(tg)
    reuv(p, 'arch')
    reuv(p, 'in')
    l += p.col(C('kraft', .4, .9), arch=X('card', (0, 0, 1, 1), rot=1), top=C('sand', .5, .9), bot=C('sand', .5, .9), edge=C('sand', .4, .8), bev=C('kraft', .7, 1), **{'in': C('kraft', .15, .6)})
    e = arch(.0060)
    for s in (-1, 1):
        q = extx(e, .010, 0).mv(s * (W2 / 2 - .013), 0, .0006)
        planar(q, ['top', 'bot'], ((0, 1, 0), (0, 0, 1)))
        l += q.col(C('kraft', .3, .8), top=X('card', (.1, .1, .9, .5)), bot=X('card', (.1, .1, .9, .5)))
    along = lambda Q, u, v, x, w: (lambda k: (lambda i, f: (x + (u - .5) * w, Q[i, 0] * (1 - f) + Q[i + 1, 0] * f, Q[i, 1] * (1 - f) + Q[i + 1, 1] * f))(np.clip(np.floor(k).astype(int), 0, len(Q) - 2), k - np.clip(np.floor(k), 0, len(Q) - 2)))(np.clip(v, 0, 1) * (len(Q) - 1))
    S = resample(arch(-.0014), 19)
    for x in (-.205, .205):
        for Q in (S[:10][::-1], S[9:][::-1]):
            l += sheet(lambda u, v, Q=Q, x=x: along(Q, u, v, x, .070), 1, 9, .0024).col(X('tape', (0, 0, .82, 1), rot=1), edge=C('cream', .6, .8, by='k'), back=C('cream'))
    N = resample(arch(t + .0030), 13)[::-1]          # 盖内的气泡膜
    l += sheet(lambda u, v: along(N, u, v, 0, W2 - .044), 2, 12, .0040).col(X('bubble'), edge=C('ice', .6, by='k'))
    # 舌片、扣子和绕着的棉线
    f = prism(roundpoly([(-.078, .030), (-.060, -.030), (.060, -.030), (.078, .030)], .010, 2), .0050, .0014, 1).rx(90).col(C('kraft', .4, .9), top=C('kraft', .72, by='k'), bev=C('sand', .7, 1))
    l += f.mv(0, yf - .0002, H + .0060)
    l += btn().rx(90).mv(0, yf - .0050, H - .0020)
    P = catmull([(.004, yf - .0092, H + .013), (.020, yf - .0094, H + .004), (.012, yf - .0094, H - .0185), (-.012, yf - .0094, H - .0185), (-.0205, yf - .0094, H + .002), (-.006, yf - .0094, H + .0165), (.014, yf - .0098, H + .0145), (.034, yf - .0088, H + .002), (.044, yf - .0076, H - .014), (.040, yf - .0076, H - .026)], 2, False)
    l += tube(P, .0017, 4).col(C('cream', .5, .95))
    zt = z0 + zs + zh             # 盖顶的提手
    l += ribbon(catmull([(-.070, ym, zt - .001), (-.060, ym, zt + .014), (0, ym, zt + .026), (.060, ym, zt + .014), (.070, ym, zt - .001)], 2, False), .034, .0050).col(C('forest', .4, .9))
    for s in (-1, 1):
        l += rbox(.026, .044, .0050, 0, .0014, 1, 1, z=zt - .0022).mv(s * .070, ym, 0).col(C('ink', .3, .8))
    return dict(body=b, lid=l, hinge=(0, D / 2, H), open=105, inside=((0, 0, .173), (W - 2 * t - .034, D - 2 * t - .034, .176)))


@item('chest_b', '保险宝箱', yaw=24, pitch=22, icon_open=50, frac=.82)
def _():
    W, D, z0, H, t = .540, .400, .028, .310, .032
    b = Grp()
    p = _box(W, D, H - z0, .034, t, .030, .009, 2, z=z0)
    b += p.col(C('denim!', .15, .85), rim=M('steel'), lip=C('steel', .7, 1), floor=C('plum'), bot=C('ink'), bev=C('denim!', .4, .9), **{'in': C('plum', .2, .7)})
    for x in (-1, 1):
        for y in (-1, 1):
            b += lathe([(0, 0, 'bot'), (.024, 0), (.027, .004), (.030, .034)], 7).mv(x * (W / 2 - .050), y * (D / 2 - .050), 0).col(C('ink', .2, .8)).opt(solid=False)
            b += rbox(.084, .084, .044, .036, .007, 2, 1, z=z0 - .004).mv(x * (W / 2 - .0380), y * (D / 2 - .0380), 0).col(C('gold', .35, 1, by='n'))
    # 正面：凹框、密码盘、转轮、警示条
    yf = -D / 2
    b += prism(rrect(.440, .190, .018, 2), .0070, .0022, 1, holes=[rrect(.416, .166, .012, 2)], hb=0).rx(90).mv(0, yf + .0010, .178).col(C('denim!', .5, .95), hole=C('denim!', .1, .3))
    b += rbox(.410, .0036, .0300, 0, .0006, 1, 1).mv(0, yf - .0004, .0420).col(C('yellow'), front=X('hazard', (0, 0, .92, 1)))
    n = 22
    d = Grp()
    d += lathe([(0, 0, 'bot'), (.0740, 0), (.0740, .0070), (.0700, .0115), (.0600, .0120)], n).col(M('steel')).opt(solid=False)
    d += lathe([(.0620, .0110), (.0620, .0195), (.0600, .0220, 'top'), (.0100, .0220)], n).col(C('ink!', .3, .9), top=X('dial')).opt(solid=False)
    d += lathe([(.0240, .0200), (.0260, .0220, 'g'), (.0245, .0420, 'side'), (.0215, .0450, 'top'), (0, .0455)], 14).col(M('steel'), g=X('knurls')).opt(solid=False)
    d += prism([(-.0070, .0690), (.0070, .0690), (0, .0570)][::-1], .0070, .0010, 1).mv(0, 0, .0175).col(C('red!', .5, .95))
    b += d.rx(90).mv(-.105, yf + .0006, .178)
    w = Grp()
    w += lathe([(0, 0, 'bot'), (.0420, 0), (.0400, .0080), (.0210, .0120), (.0170, .0290), (.0140, .0310), (0, .0315)], 12, 50).col(M('gold'))
    for k in range(3):
        a = rad(90 + 120 * k)
        u = np.array([math.cos(a), math.sin(a), 0])
        w += tube([u * .008 + [0, 0, .0250], u * .066 + [0, 0, .0280]], .0072, 7, scale=[1.15, .85]).col(M('steel'))
        w += ell(.0135, .0135, .0135, 8, 5).mv(*(u * .0700 + [0, 0, .0285])).col(M('gold'))
    w += stud(.0110, .0060, 'steel', 8).mv(0, 0, .0300)
    b += w.rx(90).rot('y', 14).mv(.110, yf + .0006, .178)
    for s in (-1, 1):             # 提手、铰链
        for y in (-.070, .070):
            b += rbox(.012, .030, .036, 0, .003, 1, 1).mv(s * (W / 2 + .003), y, .190).col(M('steel'))
        P = [(s * (W / 2 + .006), -.070, .208), (s * (W / 2 + .034), -.066, .206), (s * (W / 2 + .040), -.048, .204), (s * (W / 2 + .040), .048, .204), (s * (W / 2 + .034), .066, .206), (s * (W / 2 + .006), .070, .208)]
        b += tube(P, .0078, 6, up=(0, 0, 1)).col(M('steel'))
    hy, hz = D / 2 + .0110, H + .0010
    for s in (-1, 1):
        b += lathe([(0, -.045, 'bot'), (.0105, -.045), (.0105, .045), (0, .045)], 10).ry(90).mv(s * .150, hy, hz).col(M('steel'))
        b += rbox(.080, .007, .060, 0, .002, 1, 1).mv(s * .150, D / 2 + .0020, H - .064).col(M('steel'))
    b += _panels(W - 2 * t, D - 2 * t, z0 + .030, H - .008, .020, 'velvet', 3.2, .008)
    c = rbox(W - 2 * t - .044, D - 2 * t - .044, .036, .024, .013, 2, 1, z=z0 + .029, b0=0)
    b += c.col(X('velvet', (0, 0, .9, .1)), top=X('velvet', (0, 0, 1, .74)))
    # ---- 盖子
    l = Grp()
    h, zl = .126, H + .0020
    q = _box(W, D, h, .034, t, .030, .030, 2).rx(180).mv(0, 0, zl + h)
    l += q.col(C('denim!', .2, .9), rim=M('steel'), lip=C('steel', .4, .8), floor=C('plum'), bot=C('denim!', .82, .82), bev=C('denim!', .5, .95), **{'in': C('plum', .2, .7)})
    l += rbox(W - .090, .060, .007, .010, .003, 1, 1, z=zl + h - .003).col(M('gold'))
    for x in (-.17, .17):
        l += stud(.0085, .0050, 'steel', 8).mv(x, 0, zl + h + .0032)
    l += rbox(.206, .0070, .0700, 0, .0020, 1, 1).mv(0, yf - .0008, zl + .0140).col(M('gold'), front=X('safe_plate'))
    for s in (-1, 1):
        l += rbox(.030, .016, .064, 0, .004, 1, 1).mv(s * .190, yf - .0086, zl - .020).col(M('steel'))
        l += stud(.0060, .0035, 'gold', 7).rx(90).mv(s * .190, yf - .0164, zl + .026)
        l += rbox(.080, .007, .058, 0, .002, 1, 1).mv(s * .150, D / 2 + .0020, zl + .010).col(M('steel'))
    k = rbox(W - 2 * t - .006, D - 2 * t - .006, .060, .022, .014, 2, 1, b0=0).rx(180).mv(0, 0, zl + h - .031)
    l += k.col(X('velvet', (0, 0, .9, .1)), bot=X('velvet', (0, 0, 1, .74)), top=X('velvet', (0, 0, 1, .74)))
    return dict(body=b, lid=l, hinge=(0, hy, hz), open=105, inside=((0, 0, .200), (W - 2 * t - .046, D - 2 * t - .046, .200)))


@item('chest_c', '服务器宝箱', yaw=24, pitch=22, icon_open=50, frac=.82, lamps=[((0, -.28, .22), '#7CF3DC', 2.5)], glow=1.25)
def _():
    W, D, z0, H, t = .680, .440, .026, .320, .030
    b = Grp()
    p = _box(W, D, H - z0, .022, t, .026, .008, 2, z=z0)
    b += p.col(C('navy2!', .15, .8), rim=C('g_cyan', .5, by='k'), lip=C('navy2!', .7, .9), floor=C('ink'), bot=C('ink'), bev=C('navy2!', .4, .9), **{'in': C('ink', .2, .6)})
    for x in (-1, 1):
        for y in (-1, 1):
            b += rbox(.092, .072, .040, 0, .006, 1, 1).mv(x * (W / 2 - .047), y * (D / 2 - .037), 0).col(C('ink!', .3, .9))
    yf = -D / 2
    # 正面服务器面板：白框、发光内圈、刀片
    b += prism(rrect(.560, .262, .014, 2), .0120, .0030, 1, holes=[rrect(.532, .2340, .006, 2)], hb=0).rx(90).mv(0, yf + .0010, .172).col(C('white!', .4, .95), hole=C('g_cyan', .5, by='k'))
    b += rbox(.534, .0060, .236, 0, 0).mv(0, yf - .0010, .054).col(C('navy'), front=X('srv', mat='M_Qi_Screen'))
    for s in (-1, 1):
        # 前面两条竖灯
        b += rbox(.0330, .0060, .2560, .006, .002, 1, 1).mv(s * .3060, yf + .0010, .044).col(C('ink!', .3, .9))
        b += rbox(.0200, .0110, .2380, .006, .004, 1, 1).mv(s * .3060, yf - .0010, .053).col(C('g_cyan', .1, .9))
        # 侧面：散热栅、灯带、把手
        b += rbox(.250, .0060, .150, 0, .002, 1, 1).rz(90 * s).mv(s * (W / 2 + .0010), 0, .058).col(C('ink', .3, .8), front=X('fins'))
        b += rbox(.300, .0060, .0100, 0, .002, 1, 1).rz(90 * s).mv(s * (W / 2 + .0010), 0, .2160).col(C('g_cyan', .5, .8))
        for y in (-.080, .080):
            b += rbox(.024, .020, .030, 0, .003, 1, 1).mv(s * (W / 2 + .010), y, .240).col(M('steel'))
        b += sweep(rrect(.018, .014, .005, 1), [(s * (W / 2 + .026), -.092, .255), (s * (W / 2 + .026), .092, .255)], up=(0, 0, 1)).col(M('steel'))
    b += rbox(.300, .0060, .120, 0, .002, 1, 1).mv(-.060, D / 2 + .0010, .090).col(C('ink', .3, .7), back=C('ink', .4, .5))
    for k in range(4):            # 背后的接口
        b += rbox(.034, .0040, .026, 0, .001, 1, 1).mv(-.150 + k * .060, D / 2 + .0040, .150).col(M('darksteel'), back=C('g_green' if k % 2 else 'g_cyan', .5, by='k'))
    hy, hz = D / 2 + .0110, H + .0010
    for s in (-1, 1):
        b += lathe([(0, -.050, 'bot'), (.0105, -.050), (.0105, .050), (0, .050)], 10).ry(90).mv(s * .210, hy, hz).col(M('steel'))
        b += rbox(.090, .007, .050, 0, .002, 1, 1).mv(s * .210, D / 2 + .0020, H - .054).col(M('steel'))
    # 泡棉内衬和发光托盘
    b += _panels(W - 2 * t, D - 2 * t, z0 + .026, H - .010, .022, 'foamlit', 3.9, .006)
    c = rbox(W - 2 * t - .048, D - 2 * t - .048, .030, .008, .006, 1, 1, z=z0 + .0255, b0=0)
    b += c.col(X('foamlit', (0, 0, .9, .1)), top=X('traylight', mat='M_Qi_Screen'))
    P = rrect(W - 2 * t - .110, D - 2 * t - .110, .020, 2)
    b += sweep(rrect(.0110, .0070, 0), np.c_[P, np.full(len(P), z0 + .0565)], True, (0, 0, 1)).col(C('g_cyan', .6, by='k'))
    # ---- 盖子
    l = Grp()
    h, zl = .124, H + .0022
    q = _box(W, D, h, .022, t, .026, .024, 2).rx(180).mv(0, 0, zl + h)
    l += q.col(C('navy2!', .2, .85), rim=C('ink!', .5, by='k'), lip=C('navy2!', .3, .8), floor=C('ink'), bot=C('navy2!', .80, .80), bev=C('navy2!', .5, .95), **{'in': C('ink', .2, .6)})
    l += rbox(.424, .2920, .0080, .012, .0030, 2, 1, z=zl + h - .0020).col(C('navy2!', .4, .95), top=X('srv_top'))
    for s in (-1, 1):
        l += rbox(.0160, .3000, .0080, .005, .0025, 1, 1, z=zl + h - .0020).mv(s * .2480, 0, 0).col(C('g_cyan', .2, .9))
        for k in range(4):        # 盖顶散热缝
            l += rbox(.0420, .0100, .0040, 0, .001, 1, 1, z=zl + h - .0022).mv(s * .2910, -.075 + k * .050, 0).col(C('ink', .2, .7))
        l += rbox(.0900, .0070, .0110, 0, .002, 1, 1).mv(s * .1300, yf - .0008, zl + .0420).col(C('g_cyan', .5, .8))
    # 正面小屏和卡扣
    l += rbox(.1500, .0120, .0920, .008, .003, 2, 1).mv(0, yf - .0030, zl + .0050).col(C('white!', .4, .95))
    l += rbox(.1290, .0040, .0780, 0, 0).mv(0, yf - .0084, zl + .0120).col(C('g_deep'), front=X('hud', (0, .05, 1, .95), mat='M_Qi_Screen'))
    for s in (-1, 1):
        l += rbox(.040, .018, .066, .006, .004, 1, 1).mv(s * .2150, yf - .0096, zl - .016).col(C('white!', .3, .95))
        l += rbox(.022, .008, .012, 0, .002, 1, 1).mv(s * .2150, yf - .0196, zl + .018).col(C('coral!', .4, .95))
        l += rbox(.090, .007, .056, 0, .002, 1, 1).mv(s * .210, D / 2 + .0020, zl + .010).col(M('steel'))
    k = rbox(W - 2 * t - .006, D - 2 * t - .006, .050, .012, .008, 1, 1, b0=0).rx(180).mv(0, 0, zl + h - .027)
    l += k.col(X('foam', (0, 0, .9, .1)), bot=X('foam', (0, 0, 1, .62)), top=X('foam', (0, 0, 1, .62)))
    P = rrect(W - 2 * t - .110, D - 2 * t - .110, .020, 2)
    l += sweep(rrect(.0110, .0070, 0), np.c_[P, np.full(len(P), zl + h - .0790)], True, (0, 0, 1)).col(C('g_cyan', .6, by='k'))
    return dict(body=b, lid=l, hinge=(0, hy, hz), open=105, inside=((0, 0, .210), (W - 2 * t - .050, D - 2 * t - .050, .190)))
