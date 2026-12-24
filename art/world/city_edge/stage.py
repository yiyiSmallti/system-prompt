"""预览用的占位城市：只为看外围时有个前景，不导出、不交付。街区的真模型由别的会话做。"""
from kit import *


def floor(x0, x1, y0, y1, z, name='prom', w=6.0, per=16.0):
    """按真实比例铺地：一条条铺，相邻两条错开。"""
    n = max(1, int(round((x1 - x0) / w)))
    lk = Gd(name, per)
    A = [((x0 + (x1 - x0) * i / n, y1, z), (x0 + (x1 - x0) * i / n, y0, z), (x0 + (x1 - x0) * (i + 1) / n, y0, z), (x0 + (x1 - x0) * (i + 1) / n, y1, z)) for i in range(n)]
    g = quads(A, lk)
    k = np.repeat(np.arange(n), 2)
    g.UV[..., 0] += (k * .37)[:, None]
    return g


def fence_green(x0, x1, y, z, H=1.25):
    """天台的绿色铁丝网。"""
    g = []
    c = P('net')
    n = int(round((x1 - x0) / 2.4))
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        g.append(bar((x, y, z), (x, y, z + H), .035, 5, c))
    for zz in (.06, H):
        g.append(bar((x0, y, z + zz), (x1, y, z + zz), .032, 5, c))
    g.append(mesh_panel((x0, y), (x1, y), z + .08, z + H, 5.0))
    return join(g)


def roads():
    g = []
    cl = P('conc_l')

    def kerb(p, q, side):
        a = ((*p, 0), (*q, 0), (*q, .12), (*p, .12))
        g.append(quads([a if side else (a[1], a[0], a[3], a[2])], cl, .85))
    for s_ in (-80, 80):
        g.append(strip((-233, s_), (233, s_), -4, 4, 0, Gd('road'), 4))
        for a, b in ((-7, -4), (4, 7)):
            g.append(strip((-233, s_), (233, s_), a, b, .12, Gd('walk'), 4))
        kerb((-233, s_ - 4), (233, s_ - 4), False)
        kerb((-233, s_ + 4), (233, s_ + 4), True)
        for y0, y1 in ((-233, -87), (-73, 73)):
            g.append(strip((s_, y0), (s_, y1), -4, 4, 0, Gd('road'), 3))
            for a, b in ((-7, -4), (4, 7)):
                g.append(strip((s_, y0), (s_, y1), a, b, .12, Gd('walk'), 3))
            kerb((s_ - 4, y0), (s_ - 4, y1), True)
            kerb((s_ + 4, y0), (s_ + 4, y1), False)
    for s_ in (-80, 80):
        g.append(floor(s_ - 7, s_ + 7, 87, 233, .12))
    return g


def build():
    r = rng(5)
    g = roads()
    for cx in (-160, 0, 160):
        for cy in (-160, 0, 160):
            if (cx, cy) == (160, 0):
                g.append(floor(cx - 73, cx + 12, cy - 73, cy + 73, .12))
            else:
                g.append(floor(cx - 73, cx + 73, cy - 73, cy + 73, .12))
    # 站前商店街：中轴 22 米宽，两侧店面
    of = [office(20 + i, r.uniform(11, 13.4), 11, int(r.integers(2, 4)), 0, 3.3, 'off' if i % 2 else 'band', col=('cream', 'white', 'peach', 'lightblue', 'ivory', 'mint')[i]) for i in range(6)]
    for i, y in enumerate(np.arange(-222, -88, 14.4)):
        for sx in (-1, 1):
            g.append(of[(i * 2 + (sx > 0)) % 6].place(sx * 17.2, y, .12, 90 if sx < 0 else 270))
    sk = [sakura(30 + i, 3.1, 6.4, 0, 0, (0, 1)) for i in range(3)]
    for i, y in enumerate((-216, -188, -160, -132, -104)):
        for sx in (-1, 1):
            g.append(sk[(i + (sx > 0)) % 3].move(sx * 8.6, y + 7, .12))
            g.append(lamp_post(1, 0, 3.8).move(sx * 8.6, y + 20, .12))
    # 樱花道：两排樱花
    for i, y in enumerate(np.arange(-64, 70, 11.0)):
        for sx in (-1, 1):
            g.append(sk[(i + (sx > 0)) % 3].move(sx * 9.4, y, .12))
    # 住宅区、老街、车站、运动区：低层楼
    hs = [house(40 + i, lod=1) for i in range(8)]
    for cx, cy, kind in ((-160, 0, 'h'), (-160, -160, 'h'), (-160, 160, 't'), (160, -160, 'o'), (-52, -160, 'o'), (52, -160, 'o')):
        w = 66 if abs(cx) == 160 else 14
        for x in np.arange(-w, w + 1, 14.5):
            for y in np.arange(-64, 65, 15.0):
                if kind == 't' or (abs(cx) == 160 and (abs(x) < 6 or abs(y) < 6)) or (cx == -160 and cy == 0 and x < -36 and abs(y) < 34):
                    continue
                if kind == 'h':
                    z = .1 + (6.0 * smooth01(10, -50, x) if cy == 0 else 0)
                    g.append(hs[int(r.integers(8))].place(cx + x, cy + y, z, r.choice((0, 90, 180, 270))))
                else:
                    g.append(of[int(r.integers(6))].place(cx + x, cy + y, .1, r.choice((90, 180, 270))))
        if kind == 't':
            for _ in range(30):
                x, y = r.uniform(-60, 60), r.uniform(-60, 52)
                if abs(x) > 9:
                    g.append(broadleaf(int(r.integers(6)), 3.2, 7.4, 2, 0, (0, -1)).move(cx + x, cy + y, .1))
    g.append(box(122, 196, 150, 206, .125, .14, P('grass'), 't'))
    # 住宅区坡顶：(-215,0) 一块 8.4 米高的台地
    g.append(box(-231, -196, -30, 30, 0, 8.4, S('masonry'), 'snwe', (.8, 1)))
    g.append(floor(-231, -196, -30, 30, 8.4))
    g.append(box(-231, -230.4, -30, 30, 8.4, 8.62, P('conc_l'), 'snwet'))
    g.append(railing([(-230.7, -29.6, 8.62), (-230.7, 29.6, 8.62)], 0, .82, 2.4, 'white_m', True, (1.0,), .03, 2))
    g.append(bench().rotz(90).move(-227.5, 7.5, 8.4))
    g.append(lamp_post(1, 0, 3.8).move(-229.2, -9.5, 8.4))
    # 河堤：顶高 4 米，外坡是草，水边一条步道
    for (a, za), (b, zb), nm in (((172, .12), (190, 4.0), 'grass'), ((190, 4.0), (197, 4.0), 'grass'), ((197, 4.0), (203, 4.0), 'prom'), ((203, 4.0), (208, 4.0), 'grass'), ((208, 4.0), (224, -.6), 'grass'), ((224, -.6), (230, -.6), 'prom'), ((230, -.6), (236, -.6), 'prom'), ((236, -.6), (248, -3.2), 'revet')):
        e = strip((a, 73), (a, -73), 0, b - a, za, Gd(nm), 3, z1=zb)
        g.append(e if e.N[0, 0, 2] > 0 else e.flip())
    for y in (-66, -56, -46, 30, 42, 54, 66):
        g.append(sakura(33 + int(y) % 3, 3.2, 6.6, 0 if abs(y) < 50 else 1, 0, (-1, 0)).move(206.2, y, 3.9))
    g.append(bench().rotz(-90).move(203.8, 7.0, 4.0))
    g.append(lamp_post(1, 0, 3.8).move(204.4, -13.5, 4.0))
    for y0, y1 in ((-72, -8), (8, 72)):
        g.append(flower_row((210.5, y0, 3.35), (210.5, y1, 3.35), .8, 'rape', 2))
    # 教学楼：天台面高 15.4，南沿绿铁丝网
    g.append(box(-44, 44, 203, 224, .1, 15.4, P('cream'), 'snwe', (.8, 1)))
    g.append(quads([((-44, 203, 15.4), (44, 203, 15.4), (44, 224, 15.4), (-44, 224, 15.4))], P('conc_l')))
    g.append(box(-44.3, 44.3, 202.6, 203.1, 15.2, 15.72, P('conc_l'), 'snwet'))
    g.append(fence_green(-43, 43, 202.9, 15.72, .98))
    g.append(water_tank(0, 1.0).move(-8.6, 204.6, 15.4))
    g.append(ac_unit(0).move(9.6, 204.2, 15.4))
    g.append(cbox(3.4, 203.8, 15.4, 2.2, .6, .42, .05, P('conc_l'), (.8, 1)))
    g.append(flower_row((2.5, 203.8, 15.8), (4.3, 203.8, 15.8), .5, 'rape', 1))
    for x0, x1 in ((-73, -50), (50, 73)):
        g.append(office(31, 22, 74, 3, 0, 3.7, 'off', col='ivory').move((x0 + x1) / 2, 160, .1))
    for x in np.arange(-60, 61, 12.0):
        if abs(x) > 8:
            g.append(sakura(int(34 + x % 3), 3.3, 6.8, 1, 0, (0, 1)).move(x, 98, .1))
            g.append(broadleaf(int(40 + x % 3), 3.2, 7.6, 1, 0, (0, 1)).move(x + 5, 172, .1))
    return join(g)
