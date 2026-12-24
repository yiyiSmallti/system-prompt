"""教学楼 2 楼走廊：36×4 米。原点在西头楼梯口，北面一排大窗，南面教室，东头是 2 年 C 班。"""
from furn2 import *

X0, X1, Y0, Y1, H = -3.0, 33.0, 0.0, 4.0, 3.3
PIL = [X0 + 4.5 * i for i in range(9)]
WZ = (.95, 2.90)
SUN = (-.42, .60, .68)
CAMS = [('楼梯口往东看', (-1.7, 1.75, 1.6), (12, 2.3, 1.45), 66), ('学生会门前', (12.2, 3.1, 1.6), (17.0, .3, 1.35), 74), ('2 年 C 班门口', (27.4, 2.5, 1.6), (33.0, 1.7, 1.45), 66), ('布告栏', (17.3, 3.2, 1.6), (18.2, 0, 1.5), 68),
        ('洗手池和饮水机', (1.6, .9, 1.6), (5.2, 4.0, 1.1), 72), ('楼梯', (.3, 3.3, 1.6), (-.2, -4.5, .5), 74), ('2 年 A 班前', (12.0, 2.95, 1.6), (5.6, .2, 1.3), 70), ('从东头往回看', (31.6, 2.6, 1.6), (18, 1.9, 1.5), 64)]
TOP = (15.0, -.6)
WIDE = 39
DUSK = (0, 2)


def build(g):
    shell(g)
    stairs(g)
    south(g)
    north(g)
    west(g)
    east(g)
    layout(g)


# ---------------------------------------------------------------- 构件
def class_door(g, x0, x1, h=2.1):
    """墙里的教室推拉门，常关。"""
    reveal(g, x0, x1, 0, h, 0, .13, 'trimw', bottom=False)
    casing(g, x0, x1, 0, h, door=True)
    m = (x0 + x1) / 2
    with g.tag('教室门'):
        slide_leaf(g, x0, m + .035, h - .006, .030, .064, -1, both=False)
        slide_leaf(g, m - .035, x1, h - .006, .072, .106, 1, both=False)
        g.box(x0, x1, .004, .13, -.004, .010, 'alumd', b=.003, skip='db')
    g.solid(x0, x1, .02, .2, 0, h)


def proj_plate(g, name, x, z):
    """垂直挑出来的班牌，两面有字。"""
    w, h = g.size(name)
    with g.tag('班牌'), g.at(x, -.075 - w / 2, z):
        g.box(-.013, .013, -w / 2 - .014, w / 2 + .014, -h / 2 - .014, h / 2 + .014, 'white', b=.005)
        for s in (-1, 1):
            with g.at(rz=90 * s):
                g.art(name, 0, 0, -.0150)
        for q in (-h * .28, h * .28):
            g.box(-.007, .007, w / 2 + .010, w / 2 + .075, q - .008, q + .008, 'steel', b=.002, skip='b')
        g.box(-.03, .03, w / 2 + .063, w / 2 + .075, -h * .42, h * .42, 'steel', b=.003, skip='b')


def nook(g, x0, x1, H2, floor, wall_='Wall', low='wainw', view=.5, curtain_='cloth:curtain', cd='cloth:curtaind', depth=1.6):
    """门后的一小段：地、墙、尽头一扇亮窗，门开的时候看得见。局部坐标，门在 y=0，往 +y 去。"""
    a, b, T, d = x0 - .5, x1 + .5, .204, .2 + depth
    with g.tag('门后'), g.into('V_1_1'):
        g.patch((a, T - .007, 0), (1, 0, 0), (0, 1, 0), b - a, depth + .007, floor, tol=.06, step=.15, cap=90, uv0=(a, 0))
        g.quad((a, T, H2), (b, T, H2), (b, d, H2), (a, d, H2), 'cream', n=(0, 0, -1))
        g.quad((a, T, H2 + .1), (b, T, H2 + .1), (b, d, H2 + .1), (a, d, H2 + .1), 'grey2', n=(0, 0, 1))
        for x, n in ((a, 1), (b, -1)):
            g.quad((x, T, 0), (x, d, 0), (x, d, .9), (x, T, .9), low, n=(n, 0, 0), t=.6)
            g.quad((x, T, .9), (x, d, .9), (x, d, H2), (x, T, H2), wall_, n=(n, 0, 0))
        for p, q in ((a, x0), (x1, b)):
            g.quad((p, T, 0), (q, T, 0), (q, T, H2), (p, T, H2), wall_, n=(0, 1, 0))
        g.quad((x0, T, 2.2), (x1, T, 2.2), (x1, T, H2), (x0, T, H2), wall_, n=(0, 1, 0))
        g.quad((a, d, 0), (b, d, 0), (b, d, .85), (a, d, .85), low, t=.85)
        g.quad((a, d - .001, .85), (b, d - .001, .85), (b, d - .001, H2), (a, d - .001, H2), 'View', uv=((view, .30), (view + .16, .30), (view + .16, .30 + .40), (view, .30 + .40)))
        g.frame(a, b, .85, H2, d - .06, d - .002, .05, 'alum', b=.004, outer=False)
        m = (a + b) / 2
        g.box(m - .025, m + .025, d - .06, d - .004, .90, H2 - .05, 'alum', b=.004, skip='bud')
        g.box(a, b, d - .055, d - .004, 1.95, 2.0, 'alum', b=.004, skip='blr')
        g.box(a, b, d - .12, d, .82, .855, 'Honey', b=.007, skip='blr', grain='x')
        curtain(g, a + .02, a + .55, .5, H2 - .05, d - .16, mat=curtain_, band=cd, tie='l', folds=3, rows=7, both=False)
        curtain(g, b - .55, b - .02, .5, H2 - .05, d - .16, mat=curtain_, band=cd, tie='r', folds=3, rows=7, both=False)
    g.solid(a, b, .19, d + .2, -.3, 0)
    for q in ((a - .2, a, T, d), (b, b + .2, T, d), (a, b, d, d + .2)):
        g.solid(*q, 0, H2)


def shell(g):
    with g.tag('地面'):
        for i, (a, b) in enumerate(((X0, 6), (6, 15), (15, 24), (24, X1))):
            g.patch((a, 0, 0), (1, 0, 0), (0, 1, 0), b - a, 4, 'FloorHall', tol=.032, step=.10, cap=620, uv0=(a, 0))
        for y in (.32, 3.60):                                           # 两边的色带
            g.quad((X0, y, .002), (X1, y, .002), (X1, y + .08, .002), (X0, y + .08, .002), 'hallline', t=.6)
        for i in range(24):                                             # 中线
            x = -2.2 + i * 1.5
            g.quad((x, 1.97, .002), (x + .75, 1.97, .002), (x + .75, 2.03, .002), (x, 2.03, .002), 'hallline', t=.6)
        for x, y, rz in ((7.2, 1.0, 0), (22.6, 1.0, 0), (24.0, 3.0, 180), (9.0, 3.0, 180)):
            g.flat('keepright', x, y, .0010, rz=rz, w=.80)
    g.solid(X0 - .2, X1 + .2, -.2, Y1 + .2, -.3, 0)
    # 天花、梁、灯
    ceiling(g, X0, X1, Y0, Y1, H, tol=.05, step=.3, cap=500)
    for x in PIL[1:-1]:
        beam(g, x - .15, x + .15, 0, 4, H, .24, mat='Ceil')
    for i in range(8):
        panel_light(g, PIL[i] + 2.25, 2.0, H, 1.24, .32, rng=5.0)
        with g.into('Ceiling'), g.tag('天花小件'), g.at(PIL[i] + 3.9, 2.9, H, rx=180):
            g.lathe([(.055, 0), (.055, .012), (.038, .03), (0, .032)], 'white', n=12)
    with g.into('Ceiling'), g.tag('出口灯'):
        for x, rz in ((2.75, 90), (28.2, -90)):
            with g.at(x, 1.6, H, rz=rz):
                g.box(-.20, .20, -.025, .025, -.40, -.255, 'white', b=.008)
                for s in (0, 180):
                    with g.at(rz=s):
                        g.quad((-.185, -.0268, -.388), (.185, -.0268, -.388), (.185, -.0268, -.266), (-.185, -.0268, -.266), 'sign:exit' if (s == 0) == (x < 10) else 'sign:exit2')
                for q in (-.12, .12):
                    g.box(q - .006, q + .006, -.006, .006, -.256, 0, 'grey3', b=0, skip='ud')


# ---------------------------------------------------------------- 楼梯
def stairs(g):
    W, TR, RS, N = 2.1, .28, .165, 10
    yl, yh, ye = -1.8, -1.8 - .28 * 9, -6.2
    up, dn = RS * N, -RS * N
    LOW, TOPZ = -3.3, 6.0
    with g.tag('楼梯间'), g.into('V_0_2'):
        g.patch((-W, yl, 0), (1, 0, 0), (0, 1, 0), 2 * W, -yl, 'FloorHall', tol=.04, step=.12, cap=200, uv0=(-W, yl))

        def flight(x0, x1, ys, d, z0, sg, rail):
            """一跑楼梯：从 ys 起往 d 方向（±y），z0 起每级升 sg*RS。rail 是扶手侧的 x。"""
            for i in range(N):
                a = ys + d * TR * i
                b = a + d * TR
                z = z0 + sg * RS * (i + (1 if sg > 0 else 1))
                lo, hi = min(a, b), max(a, b)
                front = 'b' if d < 0 else 'f'                            # 踢面朝来人的方向
                if sg < 0:
                    front = 'f' if d < 0 else 'b'
                keep = {'b': 'lrdf', 'f': 'lrdb'}[front]
                if sg > 0:
                    if i < N - 1:                                          # 最后一级就是平台，只做踢面
                        g.box(x0, x1, lo, hi, z - .05, z, 'FloorHall', b=0, skip='lrdfb')
                    with g.lit(.90):
                        g.quad((x0, a, z - RS), (x1, a, z - RS), (x1, a, z), (x0, a, z), 'ivory', n=(0, -d, 0), t=(.55, .55, .9, .9))
                    n0, n1 = sorted((a - d * .012, a + d * .034))
                    g.box(x0, x1, n0, n1, z - .026, z + .003, 'hallline', b=.005, skip='lrd' + ('b' if d > 0 else 'f'))
                else:                                                    # 往下走：踏面低一级，踢面在上一级的前沿
                    if i < N - 1:
                        g.box(x0, x1, lo, hi, z - .05, z, 'FloorHall', b=0, skip='lrdfb')
                    with g.lit(.90):
                        g.quad((x0, a, z), (x1, a, z), (x1, a, z + RS), (x0, a, z + RS), 'ivory', n=(0, d, 0), t=(.55, .55, .9, .9))
                    n0, n1 = sorted((a + d * .012, a - d * .034))
                    g.box(x0, x1, n0, n1, z + RS - .026, z + RS + .003, 'hallline', b=.005, skip='lrd' + ('f' if d > 0 else 'b'))
            # 梁边、底面、扶手
            L = TR * (N - 1)
            ya, yb = ys, ys + d * L
            za, zb = (z0 + (RS if sg > 0 else 0)), (z0 + (RS if sg > 0 else 0)) + sg * RS * (N - 1)
            c = .05 if rail > 0 else -.05
            x_in, x_out = (.02, .10) if rail > 0 else (-.10, -.02)
            pts = [(ya, za + .04), (yb, zb + .04), (yb, zb - .34), (ya, za - .34)]
            with g.at(0, 0, 0, rz=90):                                   # 局部 x = 世界 y，局部 -y = 世界 +x
                g.panel(pts, -x_out, -x_in, 'trimw', b=.008)
            g.quad((x0, ya, za - .30), (x1, ya, za - .30), (x1, yb, zb - .30), (x0, yb, zb - .30), 'ivory', n=(0, -d * sg * .5, -.86), t=(.62, .62, .95, .95), r=.97)
            g.tube([(c, ya + d * -.03, za + .88 - sg * .02), (c, yb + d * .03, zb + .88 + sg * .02)], .026, 'Honey', n=8, grain=None)
            for i in range(N):
                y = ya + d * (TR * i * (L / (TR * (N - 1))) * .985 + .02)
                z = za + (zb - za) * (y - ya) / (yb - ya)
                g.box(c - .009, c + .009, y - .009, y + .009, z + .035, z + .87, 'grey3', b=0, skip='ud')
        flight(.10, W, yl, -1, 0, 1, 1)
        flight(-W, -.10, yl, -1, 0, -1, -1)
        flight(-W, -.10, yh, 1, up, 1, -1)
        flight(.10, W, yh, 1, dn, -1, 1)
        a = math.degrees(math.atan2(RS, TR))                               # 上一跑楼梯底面的灯和两道收边，不然一大块空白
        with g.tag('楼梯灯'), g.at(-(W + .10) / 2, (yh + yl) / 2, up + RS * (N + 1) / 2 - .30, rx=a):
            g.box(-.09, .09, -.62, .62, -.055, 0, 'white', b=.014, skip='u')
            g.quad((-.065, .59, -.0565), (.065, .59, -.0565), (.065, -.59, -.0565), (-.065, -.59, -.0565), 'Lamp', n=(0, 0, -1))
        g.lamp((-(W + .10) / 2, (yh + yl) / 2, 2.0), '#FFF6E4', 3.5)
        for y, z in ((yl + .04, 0), (yh - .04, up), (yh - .04, dn)):       # 转角立柱
            g.box(-.075, .075, y - .055, y + .055, z, z + 1.06, 'Honey', b=.010, skip='d', grain='z')
            g.box(-.088, .088, y - .068, y + .068, z + 1.06, z + 1.09, 'Honey', b=.009, grain='x')
        # 休息平台
        for z, m in ((up, 'cream'), (dn, None)):
            g.patch((-W, ye, z), (1, 0, 0), (0, 1, 0), 2 * W, yh - ye, 'FloorHall', tol=.05, step=.15, cap=90, uv0=(-W, ye))
            if m:
                g.quad((-W, ye, z - .30), (W, ye, z - .30), (W, yh, z - .30), (-W, yh, z - .30), 'white', n=(0, 0, -1), t=.9, r=.92)
                g.quad((-W, yh, z - .30), (.10, yh, z - .30), (.10, yh, z), (-W, yh, z), 'trimw', n=(0, 1, 0), t=.7)
        # 顶层平台（只看得见）和它的底面，也就是这层楼梯口的顶
        g.quad((-W, yl, 3.3), (W, yl, 3.3), (W, -.2, 3.3), (-W, -.2, 3.3), 'FloorHall', n=(0, 0, 1))
        g.quad((-W, yl, 3.0), (W, yl, 3.0), (W, -.2, 3.0), (-W, -.2, 3.0), 'ivory', n=(0, 0, -1), t=.9, r=.95)
        g.quad((.10, yl, 3.0), (W, yl, 3.0), (W, yl, 3.3), (.10, yl, 3.3), 'trimw', n=(0, -1, 0))
        g.box(.10, W, yl, yl + .06, 3.3, 4.25, 'trimw', b=.01, skip='d')
        # 底下一层的地
        g.quad((-W, yl, LOW), (W, yl, LOW), (W, -.2, LOW), (-W, -.2, LOW), 'FloorHall', n=(0, 0, 1))
        # 四面墙
        for k, a, b in (('W', ye, -.2), ('E', ye, -.2)):
            with side(g, k, -W if k == 'W' else W) as w:
                r = w.r(a, b)
                g.patch((r[0], 0, LOW), (1, 0, 0), (0, 0, 1), r[1] - r[0], TOPZ - LOW, 'Wall', tol=.035, step=.13, cap=420, uv0=(r[0], LOW))
                g.patch((r[1] + .2, .2, LOW), (-1, 0, 0), (0, 0, 1), r[1] - r[0] + .4, TOPZ - LOW, 'grey2', tol=9, step=.8, cap=60)
                for d in (1, -1):                                       # 靠墙扶手
                    q = w.x(yl), w.x(yh)
                    z = (.165 + .86, up + .86) if (k == 'E') else (.86, dn + RS + .86)
                    if d > 0:
                        g.tube([(q[0], -.07, z[0]), (q[1], -.07, z[1])], .020, 'Honey', n=7, grain=None)
                        for t in (.08, .5, .92):
                            x = q[0] + (q[1] - q[0]) * t
                            zz = z[0] + (z[1] - z[0]) * t
                            g.tube([(x, -.07, zz - .012), (x, -.045, zz - .045), (x, 0, zz - .045)], .007, 'steel', n=5, caps=(False, False))
        with side(g, 'S', ye) as w:
            holes = [(-1.25, 1.25, dn + .90, 1.02), (-1.25, 1.25, up + .85, 4.35)]
            g.patch((-W, 0, LOW), (1, 0, 0), (0, 0, 1), 2 * W, TOPZ - LOW, 'Wall', holes=[(a + W, b + W, c - LOW, d - LOW) for a, b, c, d in holes], tol=.035, step=.13, cap=320, uv0=(-W, LOW))
            g.patch((W + .2, .2, LOW), (-1, 0, 0), (0, 0, 1), 2 * W + .4, TOPZ - LOW, 'grey2', holes=[(W + .2 - b, W + .2 - a, c - LOW, d - LOW) for a, b, c, d in holes], tol=9, step=.8, cap=60)
            for a, b, c, d in holes:
                window(g, a, b, c, d, bays=1, trans=0, frost=True, outside=False, latch=True)
        with side(g, 'N', -.204) as w:                                  # 楼梯口上方、上下层的内侧墙
            g.quad((-W, 0, 2.65), (W, 0, 2.65), (W, 0, 3.0), (-W, 0, 3.0), 'Wall')
            g.quad((-W, 0, 3.3), (W, 0, 3.3), (W, 0, TOPZ), (-W, 0, TOPZ), 'Wall')
            g.quad((-W, 0, LOW), (W, 0, LOW), (W, 0, -.0), (-W, 0, -.0), 'Wall')
            with g.at(z=3.3):                                           # 天台门
                g.box(-1.75, -.45, -.03, 0, 0, 2.12, 'trimw', b=.01, skip='bd')
                for a in (-1.68, -1.095):
                    g.box(a, a + .575, -.05, -.03, .02, 2.05, 'bluegrey', b=.006, skip='b')
                    g.quad((a + .12, -.0518, 1.15), (a + .455, -.0518, 1.15), (a + .455, -.0518, 1.85), (a + .12, -.0518, 1.85), 'frost')
                    g.frame(a + .10, a + .475, 1.13, 1.87, -.058, -.050, .022, 'grey3', b=.003)
                g.box(-1.12, -1.09, -.09, -.05, .95, 1.10, 'steel', b=.005)
        with g.into('Ceiling'):
            g.quad((-W, ye, TOPZ), (W, ye, TOPZ), (W, -.2, TOPZ), (-W, -.2, TOPZ), 'Ceil', n=(0, 0, -1))
            g.quad((-W - .2, ye - .2, TOPZ + .1), (W + .2, ye - .2, TOPZ + .1), (W + .2, 0, TOPZ + .1), (-W - .2, 0, TOPZ + .1), 'grey2', n=(0, 0, 1))
        panel_light(g, 0, -1.0, 3.02, 1.0, .28, rng=4.0, obj='V_0_2')
        with side(g, 'W', -W) as w:                                       # 平台墙上的海报
            g.paper('p_run', w.x(-.95), 1.62, tape='sky')
        with side(g, 'E', W) as w:
            g.paper('p_maint', w.x(-1.0), 1.62, tape='lav')
        with side(g, 'S', ye) as w:
            for z in (up, dn):
                with g.at(w.x(1.68), 0, z):
                    g.art('plate_stair', 0, 1.62, -.008, w=.56)
                    g.frame(-.295, .295, 1.62 - .15, 1.62 + .15, -.014, 0, .014, 'white', b=.003)
        for z in (up, dn):
            with g.at(-1.72, ye + .34, z):
                fern(g, .13, .20, 'white', 8, .42)
    # 碰撞体
    sl = RS / TR
    g.solid(-W, W, yl, 0, -.3, 0)
    g.hull([(.0, yl + TR), (W, yl + TR), (W, yh), (.0, yh)][::-1], [up - .5, up - .5, -.3, -.3], [up, up, 0, 0])
    g.hull([(-W, yl), (.0, yl), (.0, yh - TR), (-W, yh - TR)][::-1], [dn - .3, dn - .3, -.4, -.4], [dn, dn, 0, 0])
    for z, x0, x1 in ((up, -W, 0), (dn, 0, W)):                             # 平台；去往再上、再下一层的那半边多接一截
        g.solid(-W, W, ye, yh, z - .3, z)
        g.solid(x0, x1, yh, yh + .4, z - .3, z)
    g.hull([(-.1, yl), (.1, yl), (.1, yh), (-.1, yh)][::-1], [dn - .3, dn - .3, -.3, -.3], [up + 1.1, up + 1.1, 1.2, 1.2])
    for x0, x1, z0, z1 in ((-W, 0, up - .3, TOPZ), (0, W, dn - .3, up - .3)):   # 再往上、再往下就换场景了
        g.solid(x0, x1, yh + .12, yh + .32, z0, z1)
    g.solid(-W - .2, -W, ye - .2, -.2, LOW, TOPZ)
    g.solid(W, W + .2, ye - .2, -.2, LOW, TOPZ)
    g.solid(-W, W, ye - .2, ye, LOW, TOPZ)


# ---------------------------------------------------------------- 南墙
def south(g):
    with side(g, 'S', 0) as w:
        holes = [(*w.r(-2.1, 2.1), 0, 2.65)]
        rooms = (3.2, 19.8)
        for x in rooms:
            holes += [(*w.r(x + .3, x + 1.9), 0, 2.1), (*w.r(x + 5.9, x + 7.5), 0, 2.1), (*w.r(x + 2.3, x + 5.5), 1.15, 2.15)]
            holes += [(*w.r(x + .3, x + 1.9), 2.32, 2.78), (*w.r(x + 5.9, x + 7.5), 2.32, 2.78), (*w.r(x + 2.3, x + 5.5), 2.32, 2.78)]
        holes += [(*w.r(14.05, 15.95), 0, 2.25)]
        with g.tag('南墙'):
            for a, b in ((X0, 11.5), (11.5, 19.6), (19.6, X1)):
                r = w.r(a, b)
                wall(g, *r, H, holes=[h for h in holes if h[0] >= r[0] - .01 and h[1] <= r[1] + .01], low='ice', lowh=.92, ext=(False, False), cap=640, tol=.035)
            reveal(g, *w.r(-2.1, 2.1), 0, 2.65, 0, .2, 'trimw', bottom=False)
            casing(g, *w.r(-2.1, 2.1), 0, 2.65, w=.09, door=True)
        g.solid(*w.r(-2.1, 2.1), 0, .2, 2.65, H + 1)
        for i, x in enumerate(rooms):
            for a in (x + .3, x + 5.9):
                class_door(g, *w.r(a, a + 1.6))
                lights(g, *w.r(a, a + 1.6), 2.32, 2.78, 2)
            with g.tag('教室窗'):
                window(g, *w.r(x + 2.3, x + 5.5), 1.15, 2.15, bays=2, trans=0, mat='trimw', frost=True, outside=False, sd=.05, latch=False)
                lights(g, *w.r(x + 2.3, x + 5.5), 2.32, 2.78, 4)
            proj_plate(g, ('plate_2a', 'plate_2b')[i], w.x(x + 7.72), 2.42)
            with g.at(w.x(x + 3.9), -.19, 0):
                low_lockers(g, 3.1, i)
        # 楼梯口两侧
        with g.at(w.x(-2.56)):
            hydrant(g)
        with g.tag('标牌'):
            g.art('map', w.x(2.72), 1.68, -.010, w=.56)
            g.frame(w.x(2.72) - .295, w.x(2.72) + .295, 1.68 - .211, 1.68 + .211, -.018, 0, .016, 'term', b=.003)
        with g.at(w.x(2.92), -.16, 0):
            extinguisher(g)
        g.art('ext', w.x(2.92), .98, -.006, w=.16)
        g.solid(*w.r(2.75, 3.09), -.33, 0, 0, .6)
        proj_plate(g, 'plate_stair', w.x(2.42), 2.52)
        # 荣誉柜
        with g.at(w.x(12.35), -.24, 0):
            showcase(g)
        # 学生会室
        council_door(g, w)
        # 布告栏
        with g.at(w.x(17.95), 0, 0):
            notice(g)
        # 2C 的储物柜
        with g.at(w.x(30.0), -.27, 0):
            steel_locker(g, 3.6, .50, 1.86, n=9, rows=1, tags=['tag8', 'tag7', 'tag6', 'tag5', 'tag4', 'tag3', 'tag2', 'tag1', 'tag0'])
            with g.tag('柜顶'):
                with g.at(-1.30, .02, 1.86, rz=4):
                    carton(g, .46, .36, .30, 'box2')
                with g.at(1.05, .0, 1.86):
                    tub(g, .40, .30, .20, 'sky2')
                with g.at(.35, .02, 1.86):
                    fern(g, .11, .13, 'terracotta', 7, .30)
                with g.at(1.45, .03, 1.86, rz=-12):
                    g.puff(.22, .22, .22, 'coral', e=1, nu=12, nv=8)
        switch(g, w.x(28.0), n=2)
        clock(g, w.x(27.92), 2.62)
        speaker(g, w.x(11.25), 2.72)
        with g.tag('海报'):
            pass


def low_lockers(g, w, k):
    """教室窗下的矮柜，一格格小门，顶上摆点东西。"""
    R = g.R
    n = 8
    with g.tag('矮柜'):
        cab(g, w, .36, .92, 'Birch', [(i / n, (i + 1) / n, r / 2, (r + 1) / 2, 'door', 'c') for i in range(n) for r in range(2)], top='Birch', plinth=.07, face=('sky2', 'sakura2')[k], hd='steel')
        Z = .92
        for q, what in enumerate((('fern', 'books', 'hat', 'tub'), ('books', 'pothos', 'ball', 'grass'))[k]):
            with g.at(-w / 2 + .35 + q * (w - .7) / 3 + R.uniform(-.08, .08), 0, Z):
                if what == 'fern':
                    fern(g, .10, .13, 'potw', 8, .28)
                elif what == 'books':
                    g.bookstack(4, rows=(1, 3))
                elif what == 'hat':                                     # 忘在这儿的小黄帽
                    g.lathe([(.17, 0), (.175, .006), (.115, .012), (.112, .06), (.085, .11), (.03, .135), (0, .137)], 'yellow', n=18)
                    g.lathe([(.1178, .013), (.1163, .036)], 'navy', n=18)
                elif what == 'tub':
                    tub(g, .32, .24, .15, 'mint')
                elif what == 'pothos':
                    pothos(g, .09, .12, 'sky2', trails=2, L=.44, side=(-40, 40))
                elif what == 'ball':
                    g.puff(.21, .21, .21, 'white', e=1, nu=14, nv=9)
                else:
                    grass_pot(g, .075, .105, 'sakura', .28, 7)


def showcase(g, w=2.0, d=.42, h=2.02):
    """历年荣誉：玻璃展示柜。"""
    with g.tag('展示柜'):
        g.box(-w / 2, w / 2, -d / 2, d / 2, 0, .62, 'Walnut', b=.007, skip='bdu', grain='z', cut=dict(z=[.12]))
        for i in range(3):
            a = -w / 2 + .04 + i * (w - .08) / 3
            b = a + (w - .08) / 3 - .02
            g.box(a + .01, b + .01, -d / 2 - .012, -d / 2, .10, .56, 'Walnut', b=.005, skip='b', grain='z')
            pull(g, (a + b) / 2 + .01, .50, -d / 2 - .012, .10, 'brass')
        g.box(-w / 2 - .02, w / 2 + .02, -d / 2 - .02, d / 2, .62, .655, 'Walnut', b=.009, skip='b', grain='x')
        for x in (-w / 2 + .02, w / 2 - .02):
            for y in (-d / 2 + .02, d / 2 - .02):
                g.box(x - .02, x + .02, y - .02, y + .02, .655, h - .16, 'Walnut', b=.004, skip='ud', grain='z')
        g.box(-w / 2 - .02, w / 2 + .02, -d / 2 - .02, d / 2, h - .16, h + .08, 'Walnut', b=.010, skip='b', grain='x')
        g.art('case_head', 0, h - .04, -d / 2 - .0225, w=1.35)
        g.quad((-w / 2 + .04, d / 2 - .004, .655), (w / 2 - .04, d / 2 - .004, .655), (w / 2 - .04, d / 2 - .004, h - .16), (-w / 2 + .04, d / 2 - .004, h - .16), 'cream', n=(0, -1, 0))
        g.quad((-w / 2 + .04, -d / 2 + .02, .655), (w / 2 - .04, -d / 2 + .02, .655), (w / 2 - .04, -d / 2 + .02, h - .16), (-w / 2 + .04, -d / 2 + .02, h - .16), 'Glass')
        for sx in (-1, 1):
            g.quad((sx * (w / 2 - .02), -d / 2 + .04, .655), (sx * (w / 2 - .02), d / 2 - .04, .655), (sx * (w / 2 - .02), d / 2 - .04, h - .16), (sx * (w / 2 - .02), -d / 2 + .04, h - .16), 'Glass', n=(sx, 0, 0))
        g.box(-.008, .008, -d / 2 + .012, -d / 2 + .024, .655, h - .16, 'brass', b=.002, skip='ud')
        g.box(-w / 2 + .06, w / 2 - .06, -.10, d / 2 - .03, h - .175, h - .1602, 'sign:warm', b=0)
        for z in (1.04, 1.45):
            g.box(-w / 2 + .04, w / 2 - .04, -d / 2 + .06, d / 2 - .004, z - .010, z, 'ice', b=.002, skip='lrb')
        for z, row in ((.657, (0, 'a0', 2, 's', 1)), (1.042, ('p0', 0, 's', 'a1', 2)), (1.452, (1, 'p1', 0, 'p2', 2))):
            for i, k in enumerate(row):
                with g.at(-w / 2 + .24 + i * (w - .48) / 4, .02, z):
                    if isinstance(k, int):
                        trophy(g, k, (.95 if z > 1 else 1.15), 'gold' if (i + k) % 3 else 'bronze')
                    elif k == 's':
                        shield(g, w=.19)
                    else:
                        nm, ww = {'a0': ('award0', .20), 'a1': ('award1', .19), 'p0': ('photo0', .27), 'p1': ('photo1', .27), 'p2': ('photo2', .27)}[k]
                        with g.at(rx=-12):
                            g.framed(nm, 0, .0145 + g.size(nm)[1] * ww / g.size(nm)[0] / 2, 0, fw=.014, fd=.014, mat='Honey', w=ww)
    g.solid(-w / 2, w / 2, -d / 2, d / 2, 0, h)


def council_door(g, w):
    a, b = w.r(14.05, 15.95)
    m, HD, y = (a + b) / 2, 2.25, .10
    threshold(g, a, b, H=HD)
    casing(g, a, b, 0, HD, w=.10, d=.032, mat='Walnut', door=True)
    with g.tag('学生会门'):
        g.box(a - .16, b + .16, -.055, 0, HD + .10, HD + .16, 'Walnut', b=.010, skip='b', grain='x')
        for x, sg, nm in ((a + .012, 1, 'A_CouncilL'), (b - .012, -1, 'A_CouncilR')):
            with g.into(nm, (x, y, 0)), g.at(x, y, 0):
                swing_leaf(g, (b - a) / 2 - .016, HD - .012, .046, sg, 'Walnut', 'Walnut', 'frost', handle='brass')
            c = 'C_' + nm[2:]
            g.colpivot[c] = g.world((x, y, 0))
            p, q = sorted((x, x + sg * ((b - a) / 2 - .016)))
            g.solid(p, q, y - .04, y + .04, 0, HD, c)
            g.mover(nm, 'turn', (0, 0, 1), -100 * sg, .8, 'near', c)
        g.art('plate_council', m, 2.60, -.016, w=.84)
        g.frame(m - .435, m + .435, 2.60 - .160, 2.60 + .160, -.026, 0, .018, 'brass', b=.004)
        # 意见箱
        with g.at(w.x(13.66), -.075, 0):
            g.box(-.15, .15, -.075, .075, 1.06, 1.42, 'lav', b=.012)
            g.box(-.10, .10, -.078, -.070, 1.375, 1.388, 'ink', b=0, skip='b')
            g.art('suggest', 0, 1.20, -.0775, w=.24)
            g.box(-.012, .012, -.082, -.074, 1.335, 1.355, 'brass', b=.003, skip='b')
        with g.at(m, -.62, 0):                                            # 门垫
            g.slab(rrect(-.78, .78, -.44, .44, .05, 3), 0, .010, 'lav', b=.004, bot=False)
            g.slab(rrect(-.72, .72, -.38, .38, .03, 2), .010, .0125, 'lavd', b=0, bot=False, side=False)
            g.slab(rrect(-.68, .68, -.34, .34, .03, 2), .0125, .0150, 'lav', b=0, bot=False, side=False, t=.75)
    nook(g, a, b, 2.7, 'FloorLilac', 'WallLilac', 'wainl', view=.62, curtain_='cloth:curtainl', cd='cloth:curtainld')


def notice(g):
    W, HB = 3.0, 1.36
    cork(g, 0, 1.58, W, HB)
    with g.tag('布告'):
        g.box(-.72, .72, -.045, 0, 2.33, 2.60, 'navy', b=.010, skip='b')
        g.art('board_head', 0, 2.465, -.0468, w=1.36)
        Y, R = -.013, g.R
        for nm, x, z in (('p_symb', -1.13, 1.66), ('p_club', -.52, 1.79), ('news', .02, 1.83), ('p_sakura', .50, 1.83), ('p_token', .97, 1.83), ('ward', 1.32, 1.93), ('n_exam', -.52, 1.14), ('n_lost', -.05, 1.18), ('n_menu', .32, 1.18), ('n_books', .70, 1.18), ('photo0', 1.08, 1.32), ('photo2', 1.24, 1.08)):
            g.paper(nm, x, z, Y, rot=R.uniform(-1.4, 1.4) * (3 if nm.startswith('photo') else 1), pins=('coral', 'blue', 'term', 'amber', 'rose'))


# ---------------------------------------------------------------- 北窗
def north(g):
    with side(g, 'N', Y1) as w:
        holes = [(PIL[i] + .27, PIL[i + 1] - .27, *WZ) for i in range(8)]
        with g.tag('北墙'):
            for a, b in ((X0, 6), (6, 15), (15, 24), (24, X1)):
                wall(g, a, b, H, holes=[h for h in holes if a <= h[0] < b], low='ice', lowh=.80, ext=(False, False), cap=520, tol=.035, lowt=.84)
        for i, h in enumerate(holes):
            with g.tag('北窗'):
                window(g, *h, bays=2, trans=.58, fy=.06, sill='Honey')
                g.tube([(h[0] + .05, -.055, 1.12), (h[1] - .05, -.055, 1.12)], .014, 'steel', n=6)
                for x in (h[0] + .06, h[1] - .06):
                    g.tube([(x, -.055, 1.12), (x, .055, 1.12)], .008, 'steel', n=4, caps=(False, False))
        g.solid(X0, X1, -.02, .2, 0, H)
        with g.tag('柱子'):
            for i, x in enumerate(PIL):
                a, b = max(x - .24, X0), min(x + .24, X1)
                g.box(a, b, -.10, 0, 0, H, 'Wall', b=.012, skip='bdu' + ('l' if i == 0 else '') + ('r' if i == 8 else ''), cut=dict(z=[.12, .8, 1.0, 2.9]))
                g.solid(a, b, -.10, 0, 0, H)
        # 窗外
        backdrop(g, X0 + 1, X1 - 1, R=15, u0=.12, tail=(12, 0))
        items, cr = [], []
        R = g.R
        for i in range(8):
            c = PIL[i] + 2.25
            items.append((c - 1.0 + R.uniform(-.4, .4), 2.3 + R.uniform(0, .6), (1.75, 2.0, 1.55, 1.9)[i % 4], 4.4, R.uniform(-8, 8), ('sakura1', 'sakura2')[i % 2], i % 3 == 0, R.uniform(-8, 8)))
            if i % 2:
                items.append((c + 1.4, 3.6, .35, 4.0, R.uniform(-8, 8), ('sakura2', 'sakura1')[i % 2], i % 3 != 0, R.uniform(4, 14)))
            cr.append((c + R.uniform(-1, 1), 6.4 + R.uniform(-.6, .8), -2.7 + R.uniform(-.3, .3), 4.9, 4.7, 'crown'))
        cr += [(-5.5, 6.0, -2.4, 4.8, 4.6, 'crown'), (35.5, 6.0, -2.5, 4.8, 4.6, 'crown')]
        sakura_out(g, items)
        crowns(g, cr)
        # 洗手池、饮水机
        with g.at(3.55, -.26, 0):
            basin(g, 2.4, 5)
        with g.at(5.36, -.24, 0):
            cooler(g)
        with g.tag('标牌'):
            g.paper('sink', 1.5, 1.58, -.100, tape='sky')
            g.framed('art0', PIL[3], 1.62, -.10, fw=.018, fd=.016, mat='Honey', w=.38)
            g.framed('art1', PIL[5], 1.62, -.10, fw=.018, fd=.016, mat='Honey', w=.38)
            g.framed('art2', PIL[6], 1.62, -.10, fw=.018, fd=.016, mat='Honey', w=.38)
            g.framed('art3', PIL[7], 1.62, -.10, fw=.018, fd=.016, mat='Honey', w=.38)
            g.paper('p_token', PIL[2], 1.62, -.100, pins='amber')
            g.paper('p_symb', PIL[4], 1.66, -.100, pins='rose', w=.44)
        with g.at(8.25, -.30, 0):
            bench(g, 1.7)
            with g.tag('长凳上'):
                with g.at(-.45, .02, .43 + .27):
                    bag(g, 'navy2', 'rose')
                with g.at(.30, .02, .4288, rz=12):
                    g.bookstack(2, rows=(1, 2), cover=None)
        with g.at(21.75, -.30, 0):
            bench(g, 1.7, seat='Birch')
        with g.at(23.1, -.22, 0):
            umbrella_stand(g, 5, .50)
            g.box(-.21, .21, .05, .065, .47, .62, 'white', b=.004)
            g.art('umbrella', 0, .545, .0478, w=.40)
        for i, (x, c) in enumerate(((25.35, 'blue'), (25.95, 'grey4'), (26.55, 'orange'))):
            with g.at(x, -.22, 0):
                bin_(g, c, f'bin{i}', w=.46, d=.34, h=.70)
        with g.tag('窗台盆栽'):
            for x, k in ((11.5, 0), (12.15, 1), (12.75, 2), (13.4, 0), (13.95, 1), (16.7, 2), (17.35, 1), (29.6, 0), (30.2, 2)):
                with g.at(x, -.055, WZ[0] + .004):
                    if k == 0:
                        fern(g, .062, .085, 'terracotta', 6, .20)
                    elif k == 1:
                        pot(g, .058, .080, 'sky2', rim=False)
                        bunch(g, 'tulip', 3, .17, .19, .07, tilt=(4, 16), bend=(2, 10))
                    else:
                        grass_pot(g, .055, .080, 'potw', .24, 4)
        for x, hh in ((10.5, 1.7), (19.5, 1.55)):
            with g.at(x + .52, -.30, 0):
                ficus(g, hh, .16, 'potw', trunks=3, n=20)
        for i in range(8):
            petals(g, PIL[i] + .42, PIL[i + 1] - .42, -.10, -.02, WZ[0] + .004, 2)
    petals(g, -2, 32, 2.6, 3.9, .001, 46)


# ---------------------------------------------------------------- 两头
def west(g):
    with side(g, 'W', X0) as w:
        h = (*w.r(1.15, 3.0), *WZ)
        with g.tag('西墙'):
            wall(g, *w.r(0, 4), H, holes=[h], low='ice', lowh=.80, cap=320)
            window(g, *h, bays=1, trans=.58, fy=.06)
            g.solid(h[0], h[1], -.02, .2, 0, H)
        with g.at(w.x(3.62), -.26, 0):
            steel_locker(g, .60, .48, 1.80, 1, 1)
        with g.at(w.x(.60), 0, 0):
            mirror(g, 0, 1.22, .50, 1.50)
            g.art('mirror_note', 0, 2.10, -.006, w=.34)
        with g.at(w.x(2.05), -.24, 0):
            with g.tag('窗台盆栽'):
                with g.at(-.42, .18, WZ[0] + .004):
                    fern(g, .062, .085, 'terracotta', 6, .20)
                with g.at(.38, .18, WZ[0] + .004):
                    pothos(g, .06, .085, 'sky2', trails=1, L=.30, side=(-20, 20))
        with g.at(w.x(3.10), -.20, 0):
            with g.tag('清扫'):
                with g.at(0, .10, 0, rx=6):
                    g.cyl(.011, .06, 1.25, 'honey', n=6, b=0)
                    g.box(-.15, .15, -.035, .035, 0, .07, 'rose', b=.01)


def east(g):
    with side(g, 'E', X1) as w:
        a, b = w.r(1.1, 2.9)
        with g.tag('东墙'):
            wall(g, *w.r(0, 4), H, holes=[(a, b, 0, 2.2)], low='ice', lowh=.92, cap=340)
            threshold(g, a, b)
        slide_door(g, a, b, 2.2, -.062, names=('A_2CDoorL', 'A_2CDoorR'))
        nook(g, a, b, 2.75, 'FloorWood', view=.30)
        with g.tag('班牌'):
            m = (a + b) / 2
            g.box(m - .47, m + .47, -.040, 0, 2.44, 2.76, 'white', b=.010, skip='b')
            g.art('plate_2c', m, 2.60, -.0418, w=.88)
        with g.at(w.x(3.52), -.30, 0, rz=0):                                 # AI 终端的纸箱
            with g.tag('纸箱'):
                with g.at(0, 0, 0, rz=-5):
                    carton(g, .58, .46, .44, 'box')
                with g.at(.02, .02, .441, rz=7):
                    carton(g, .50, .40, .36, 'box2')
            g.solid(-.32, .32, -.26, .26, 0, .8)
        with g.at(w.x(.50), -.42, 0):                                        # 欢迎立牌
            easel(g, 'welcome')
        with g.at(w.x(3.14), -.22, 0):
            pass
    garland(g, 31.35, ['flag%d' % i for i in range(7)])


def easel(g, name):
    w, h = g.size(name)
    with g.tag('欢迎牌'):
        with g.at(0, 0, 0, rx=-9):
            g.art(name, 0, .52 + h / 2, -.0215)
            g.frame(-w / 2 - .035, w / 2 + .035, .485, .555 + h, -.030, .012, .037, 'Honey', b=.006, back=True)
            g.quad((w / 2, .006, .52), (-w / 2, .006, .52), (-w / 2, .006, .52 + h), (w / 2, .006, .52 + h), 'brownd')
            for sx in (-1, 1):
                g.box(sx * w * .42 - .018, sx * w * .42 + .018, .012, .040, 0, h + .75, 'Honey', b=.005, skip='d', grain='z')
            g.box(-w / 2 - .02, w / 2 + .02, -.055, .0105, .452, .4835, 'Honey', b=.006, grain='x')
        g.tube([(0, .19, 1.28), (0, .46, 0)], .016, 'Honey', n=6, grain=None)
        for i, (x, c) in enumerate(((-.22, 'sakura'), (.25, 'cheese'), (.07, 'sky2'))):
            with g.at(x, -.06 - .02 * i, 0):
                pot(g, .075, .10, ('terracotta', 'potw', 'terracotta')[i])
                bunch(g, ('tulip', 'fern', 'tulip')[i], 5, .18, .22, .09, tilt=(6, 30), bend=(4, 24))
    g.solid(-w / 2, w / 2, -.18, .45, 0, 1.4)


def garland(g, x, names):
    """横跨走廊的小旗：欢迎来到2C！从西边走过来正好念得通。"""
    with g.tag('彩旗'):
        n = len(names)
        y0, y1, z, sag = .001, 3.999, 3.12, .16
        P = [(x, y0 + (y1 - y0) * i / 16, z - sag * (1 - (i / 8 - 1) ** 2)) for i in range(17)]
        g.tube(P, .004, 'white', n=4, caps=(False, False))
        for i, nm in enumerate(names):
            t = (i + 1) / (n + 1)
            y = y1 - (y1 - y0) * t
            zz = z - sag * (1 - (t * 2 - 1) ** 2) + .001
            w, h = .27, .27 * .23 / .18
            for s in (0, 1):
                with g.at(x, y, zz, rz=-90 + 180 * s, ry=(-1 if s else 1) * (t - .5) * 14):
                    PP = [[(q * w / 2, -.0052 - .012 * v if s == 0 else -.0080 + .0248 * v, -h * v) for q in (-1, 1)] for v in (0, .5, 1)]      # 两面贴着，往同一边飘
                    g.surf(PP[::-1], 'print:' + nm if s == 0 else ('sakura', 'sky2', 'cheese', 'mint')[i % 4], UV=[(u, 1 - v) for v in (1, .5, 0) for u in (0, 1)], sway=[.35, .35, .2, .2, 0, 0])


# ---------------------------------------------------------------- 点位
def layout(g):
    g.spawn('campus_main', (1.05, -.7, 0), (0, 1, 0))
    g.spawn('rooftop', (-1.05, -.7, 0), (0, 1, 0))
    g.spawn('classroom_2c', (31.9, 2.0, 0), (-1, 0, 0))
    g.spawn('council', (15.0, 1.1, 0), (0, 1, 0))
    g.door('campus_main', '下楼：1 楼教学区', (1.05, -4.74, -1.65), (0, 1, 0), 1.8)
    g.door('rooftop', '上楼：天台', (-1.05, -4.74, 1.65), (0, 1, 0), 1.8)
    g.door('classroom_2c', '2 年 C 班', (33.0, 2.0, 0), (1, 0, 0), 1.8)
    g.door('council', '学生会室', (15.0, 0, 0), (0, -1, 0), 1.9)
    S = g.spot
    S('notice', 'board', '公告栏', (17.95, .72, 0), (0, -1, 0))
    S('symbiosis', 'look', '「共生计划」海报', (19.02, .75, 0), (0, -1, 0))
    S('trophies', 'look', '历年荣誉展示柜', (12.35, 1.0, 0), (0, -1, 0))
    S('suggest', 'look', '学生会意见箱', (13.66, .70, 0), (0, -1, 0))
    S('sink', 'look', '洗手池：洗手请满 20 秒', (3.2, 3.0, 0), (0, 1, 0))
    S('water', 'item', '直饮水机', (5.36, 3.05, 0), (0, 1, 0))
    S('map', 'look', '安全疏散示意图', (2.72, .95, 0), (0, -1, 0))
    S('hydrant', 'look', '消火栓', (-2.52, .62, 0), (0, -1, 0))
    S('mirror', 'look', '全身镜：领结正了吗', (-2.2, .60, 0), (-1, 0, 0))
    S('bench_a', 'sit', '窗边长凳', (8.55, 3.70, .43), (0, -1, 0))
    S('bench_b', 'sit', '窗边长凳', (21.75, 3.70, .43), (0, -1, 0))
    S('window_a', 'look', '窗外的樱花道', (14.0, 3.35, 0), (0, 1, 0))
    S('window_b', 'look', '窗外的中庭', (28.4, 3.35, 0), (.2, 1, 0))
    S('lockers', 'look', '2 年 C 班的储物柜', (30.0, 1.05, 0), (0, -1, 0))
    S('welcome', 'look', '欢迎立牌', (31.9, .95, 0), (1, -.5, 0))
    S('cartons', 'look', '写着「AI 终端」的纸箱', (32.0, 3.30, 0), (1, .3, 0))
    S('talk_a', 'talk', '2 年 A 班的同学', (11.0, 1.4, 0), (-1, 0, 0))
    S('talk_c', 'talk', '走廊上的 AI 同学', (26.8, 2.5, 0), (0, 1, 0))
    S('bins', 'look', '垃圾分类：废弃草稿', (26.0, 3.05, 0), (0, 1, 0))
    for p, f, ps in (((9.7, 1.2, 0), (1, 0, 0), 'chat'), ((10.5, 1.2, 0), (-1, 0, 0), 'chat'), ((13.2, 3.45, 0), (0, 1, 0), 'lean'), ((17.3, .85, 0), (0, -1, 0), 'stand'), ((18.5, .95, 0), (0, -1, 0), 'stand'),
                     ((7.95, 3.70, .43), (0, -1, 0), 'sit'), ((20.6, 3.3, 0), (.3, -1, 0), 'phone'), ((24.3, .9, 0), (1, .2, 0), 'chat'), ((25.1, .9, 0), (-1, .2, 0), 'chat'), ((29.2, 3.4, 0), (0, 1, 0), 'lean'), ((1.6, 2.9, 0), (1, 0, 0), 'phone'), ((28.9, 1.1, 0), (0, -1, 0), 'stand')):
        g.stand(p, f, ps, 'student')
    g.stand((6.5, 1.5, 0), (1, 0, 0), 'stand', 'staff')
    xs = [-1.0, 3.5, 8, 12.4, 15, 18, 22, 26, 30, 32.2]
    nodes = {f'c{i}': (x, 1.9) for i, x in enumerate(xs)}
    nodes.update(stair=(1.05, -.6), up1=(1.05, -1.52), up2=(1.05, -4.34, 1.65), up2b=(-.2, -5.0, 1.65), up3=(-1.05, -5.12, 1.65), dn0=(-1.05, -.6), dn1=(-1.05, -1.8), dn2=(-1.05, -4.6, -1.65), dn3=(1.05, -5.12, -1.65), dn2b=(.2, -5.0, -1.65), coun=(15.0, .5), c2c=(32.7, 2.0))
    e = [(f'c{i}', f'c{i + 1}', 2.0) for i in range(len(xs) - 1)]
    e += [('c0', 'stair', 1.4), ('stair', 'up1', 1.4), ('up1', 'up2', 1.4), ('up2', 'up2b', 1.2), ('up2b', 'up3', 1.2), ('c0', 'dn0', 1.4), ('stair', 'dn0', 1.4), ('dn0', 'dn1', 1.4), ('dn1', 'dn2', 1.4), ('dn2', 'dn2b', 1.2), ('dn2b', 'dn3', 1.2), ('c4', 'coun', 1.4), ('c9', 'c2c', 1.4)]
    g.walk(nodes, e)
    for x in (3, 15, 27):
        g.sound((x, 2, 1.6), 10)
    g.area('教学楼 2 楼走廊', X0, X1, Y0, Y1)
    g.area('楼梯间', -2.1, 2.1, -6.2, -.2)
