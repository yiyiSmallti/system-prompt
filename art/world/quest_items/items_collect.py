"""全城收集品：故意做大，三四十米外也认得出。"""
from parts import *


@item('coin_mirror', '镜原纪念币', yaw=24, pitch=14, lamps=[((0, -.08, .19), '#FFDf8A'.upper(), 2)], glow=.8)
def _():
    g = Grp()
    n = 60
    prof = [(0, .0050, 'bot'), (.1500, .0050, 'side'), (.1555, .0010), (.1740, 0), (.1795, .0040, 'edge'), (.1795, .0110, 'g'), (.1795, .0210, 'edge'), (.1795, .0280, 'side'), (.1740, .0320), (.1555, .0310), (.1500, .0270, 'top'), (0, .0270)]
    p = lathe(prof, n, 50).col(M('gold'), top=X('coin_f'), bot=X('coin_b'), edge=C('gold', .35, .9, by='n'), g=C('g_gold', .6, by='k'))
    g += p.mv(0, 0, -.016).rx(90).mv(0, 0, .1870)
    # 贴着币缘的光圈
    t = np.arange(60) / 60 * TAU
    g += tube(np.stack([.1828 * np.cos(t), 0 * t, .1870 + .1828 * np.sin(t)], 1), .0042, 6, True).col(C('g_gold', .5, 1))
    return ground(center(g))


@item('sticky_note', '发光的便签', yaw=-16, pitch=14, lamps=[((0, -.08, .16), '#FFE88C', 2)], glow=.8)
def _():
    g = Grp()
    S = .30

    def f(u, v):
        x = (u - .5) * S
        k = np.clip(1 - v, 0, 1)
        c = np.clip((u - .62) / .38, 0, 1) * np.clip((.42 - v) / .42, 0, 1)       # 右下角卷得更高
        return x, -.062 * k ** 2.4 - .055 * c ** 1.5 - .006 * np.cos(u * PI * 2) * k, v * S + .012 * c
    p = sheet(f, 8, 8, .0030)
    g += p.col(X('note', mat='M_Qi_Screen'), back=C('yellow', .5, .9), edge=C('g_gold', .8, by='k'))

    def f2(u, v):
        return (u - .5) * S, .012 - .040 * np.clip(1 - v, 0, 1) ** 2.2, v * S
    q = sheet(f2, 5, 6, .0030).col(C('pink', .5, .95), back=X('noteb'), edge=C('g_pink', .8, by='k'))
    g += ground(q.rot('y', -7, (0, 0, S))).mv(-.012, .004, 0)
    # 图钉
    k = lathe(fillet([(0, 0, 0, 'bot'), (.0230, 0, .003), (.0230, .0080, .003), (.0110, .0140, .004), (.0125, .0400, .004), (.0260, .0460, .004), (.0240, .0560, .005), (0, .0580)], 1), 18, 55).col(C('coral!', .15, 1))
    g += k.rx(90).mv(-.004, -.0010, S - .038)
    g += lathe([(0, -.030, 'bot'), (.0022, -.028), (.0026, 0), (0, .001)], 6).rx(90).mv(-.004, 0, S - .038).col(M('steel'))
    return ground(center(g))


def crystal(prof, n, glass, glow, core=.52, b=.0050, a0=0):
    """玻璃外壳、发光棱线和发光内核。"""
    g = Grp()
    p = bevel(lathe(prof, n, 20, a0=a0), b, 1)
    g += p.col(glass, bev=C(glow, .55, .95, rng=(prof[0][1], prof[-1][1])))
    z0, z1 = prof[0][1], prof[-1][1]
    zm = z0 + (z1 - z0) * .50
    q = bevel(lathe([(r * core, zm + (z - zm) * core * 1.12) for r, z in prof], n, 20, a0=a0 + 180 / n), b * .5, 1)
    g += q.col(C(glow, .15, .75), bev=C('g_white', .9, by='k'))
    return g


@item('data_shard_a', '数据碎片·一档', yaw=16, pitch=16, frac=.82, lamps=[((0, 0, .22), '#7CF3AE', 2.5)], glow=.9)
def _():
    g = Grp()
    g += crystal([(0, 0), (.0720, .1300), (.0900, .2350), (.0820, .2750), (0, .4200)], 6, 'M_Qi_GlassGreen', 'g_green', .50)
    s = crystal([(0, 0), (.0560, .0850), (.0600, .1250), (0, .2150)], 5, 'M_Qi_GlassGreen', 'g_green', .46, .0040)
    g += s.ry(33).mv(.0420, -.0120, .0600)
    s = crystal([(0, 0), (.0420, .0600), (.0450, .0900), (0, .1500)], 5, 'M_Qi_GlassGreen', 'g_green', .46, .0034)
    g += s.ry(-38).mv(-.0400, .0060, .0820)
    return ground(center(g))


@item('data_shard_b', '数据碎片·二档', yaw=18, pitch=16, frac=.84, lamps=[((0, 0, .24), '#7CC8FF', 3)], glow=.9)
def _():
    g = Grp()
    g += crystal([(0, 0), (.0560, .0500), (.0760, .3300), (.0640, .3800), (0, .5200)], 6, 'M_Qi_GlassBlue', 'g_blue', .50)
    for a, tilt, h, r, zz in ((-18, 30, .340, .052, .020), (196, 34, .300, .048, .020), (108, 26, .280, .046, .020), (-72, 40, .190, .036, .018)):
        s = crystal([(0, 0), (r * .7, h * .12), (r, h * .66), (r * .84, h * .76), (0, h)], 6, 'M_Qi_GlassBlue', 'g_blue', .46, .0038)
        g += s.ry(tilt).mv(.022, 0, zz).rz(a)
    # 数据环套在主晶体上
    t = np.arange(36) / 36 * TAU
    P = np.stack([.1180 * np.cos(t), .1180 * np.sin(t), 0 * t], 1)
    g += tube(P, .0050, 5, True).rx(16).ry(-10).mv(0, 0, .3000).col(C('g_white', .6, by='k'))
    for k in range(3):
        a = rad(k * 120 + 30)
        g += tube([(.050 * math.cos(a), .050 * math.sin(a), 0), (.118 * math.cos(a), .118 * math.sin(a), 0)], .0030, 4).rx(16).ry(-10).mv(0, 0, .3000).col(C('g_blue', .8, by='k'))
    return ground(center(g))


@item('data_shard_c', '数据碎片·三档', yaw=20, pitch=12, frac=.84, lamps=[((0, 0, .32), '#FFD97A', 4)], glow=.9)
def _():
    g = Grp()

    def gem(R, RX, r, d):
        a = np.arange(16) / 16 * TAU + PI / 2
        q = np.array([R if k % 8 == 0 else RX if k % 8 == 4 else r * 1.75 if k % 4 == 2 else r for k in range(16)])
        V = [(0, -d, 0), (0, d, 0)] + [(x, 0, z) for x, z in np.stack([q * np.cos(a), q * np.sin(a)], 1)]
        F = []
        for k in range(16):
            i, j = 2 + k, 2 + (k + 1) % 16
            F += [(0, i, j), (1, j, i)]
        return Part(V, F, None, None, 20)
    g += bevel(gem(.300, .232, .070, .078), .0036, 1).col('M_Qi_GlassGold', bev=C('g_gold', .8, by='k'))
    g += bevel(gem(.186, .146, .044, .050), .0020, 1).col(C('g_gold', .35, .9), bev=C('g_white', .9, by='k'))
    # 金环
    t = np.arange(40) / 40 * TAU
    P = np.stack([.1780 * np.cos(t), 0 * t, .1780 * np.sin(t)], 1)
    g += sweep(rrect(.0300, .0180, .0050, 1), P, True, (0, 1, 0)).col(C('gold', .25, 1, by='n'))
    for s in (-1, 1):
        g += tube(P + [0, s * .0152, 0], .0030, 4, True, (0, 1, 0)).col(C('g_gold', .9, by='k'))
    for k in range(4):
        a = rad(45 + 90 * k)
        o = Part([(0, -.030, 0), (0, .030, 0), (.0190, 0, 0), (0, 0, .0190), (-.0190, 0, 0), (0, 0, -.0190)], [(0, 2, 3), (0, 3, 4), (0, 4, 5), (0, 5, 2), (1, 3, 2), (1, 4, 3), (1, 5, 4), (1, 2, 5)], None, None, 20)
        g += bevel(o, .0022, 1).ry(-45).mv(.1780 * math.cos(a), 0, .1780 * math.sin(a)).col(C('g_warm', .3, .8), bev=C('g_white', .9, by='k'))
    return ground(center(g))


@item('petal_glass', '玻璃樱花瓣', yaw=-20, pitch=12, frac=.82, lamps=[((0, 0, .18), '#FFBFD6', 2.5)], glow=.9)
def _():
    g = Grp()
    from scipy.interpolate import PchipInterpolator
    H, WID = .325, PchipInterpolator([0, .06, .18, .36, .56, .74, .88, 1], [.030, .070, .205, .345, .420, .410, .335, .190])      # 轮廓用平滑插值

    def surf(s, v, off=0.):
        w = WID(v) * .66
        x = s * w * (1 + .0 * v)
        n = np.clip(1 - np.abs(s) * 2.1, 0, 1) ** 1.2          # 瓣尖的缺口
        z = v * H - n * .050 * np.clip((v - .55) / .45, 0, 1) ** 1.6 + (np.abs(s) ** 2) * .020 * v
        y = -.060 * np.sin(v * PI * .92) + .30 * (x ** 2) * 2.2 + off + .018 * v ** 3
        return x, y, z
    g += sheet(lambda u, v: surf(u - .5, v), 14, 18, .0130, ang=60).col('M_Qi_GlassPink', edge=C('g_pink', .55, .95, by='k'))
    # 瓣脉在玻璃里发光
    for s0, v1, r in ((0, .80, .0036), (-.17, .86, .0028), (.17, .86, .0028), (-.33, .76, .0022), (.33, .76, .0022)):
        v = np.linspace(.03, v1, 9)
        s = s0 * np.clip(v / .5, 0, 1) ** .7
        g += tube(np.stack(surf(s, v), 1), r, 4, scale=np.linspace(1.2, .45, 9)).col(C('g_white', .4, .9, by='k'))
    # 边框一圈亮边
    v = np.linspace(0, 1, 23)
    u = np.linspace(-.5, .5, 15)
    L = np.stack(surf(np.full(23, -.5), v), 1)
    T = np.stack(surf(u, np.ones(15)), 1)[1:-1]
    R = np.stack(surf(np.full(23, .5), v), 1)[::-1]
    B = np.vstack([L, T, R])
    g += tube(B, .0082, 6, True).col(C('g_pink', .35, 1))
    # 折射的小星光
    for s, v, k in ((-.22, .62, .030), (.20, .34, .020)):
        c = np.array(surf(np.array([s]), np.array([v]))).ravel()
        o = np.array([(k if i % 2 == 0 else k * .22) * np.array([math.cos(rad(45 * i)), math.sin(rad(45 * i))]) for i in range(8)])
        g += prism(o, .0040, .0010, 1).rx(90).mv(c[0], c[1] - .0050, c[2]).col(C('g_white', .9, by='k'))
    return ground(center(g))
