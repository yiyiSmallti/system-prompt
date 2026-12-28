"""整城外缘的六个断头：西端施工围挡、东端桥头检修、南端铁路道口。

每一端用自己的坐标系：u 指向城外，u=0 是整城边界，城内是负值；v 在出城方向的左手边。
出城车道在 v=-2。朝向城里的东西转角 rot=-90（局部 -y 朝 -u）。
"""
import math

import numpy as np

from kit import ngon, petal, rrect
from street import beacon, cabinet, clamp, lens, lens_center, sign_post, visor

IN = -90.0        # 正面朝城里
Y0 = 0.12


# ================================================================ 通用件
def lens_uv(k):
    """灯面贴图正中一小块，给没有灯珠花纹的灯罩用。"""
    s = k.rect('lens', 'signal')
    m = ((s[0] + s[2]) / 2, (s[1] + s[3]) / 2)
    return (m[0] - .01, m[1] - .01, m[0] + .01, m[1] + .01)


def water_barrier(w, red=True, txt=True, L=1.42):
    """水马：滚塑护栏，下宽上窄，两个叉车孔，顶上注水盖。"""
    k = w.k
    s = 'red' if red else 'white'
    prof = [(-.23, 0), (.23, 0), (.23, .16), (.20, .22), (.115, .44), (.095, .82), (.075, .86), (-.075, .86), (-.095, .82), (-.115, .44), (-.20, .22), (-.23, .16)]
    k.prism(prof, -L / 2, L / 2, s, bev=.022)
    for x in (-.36, .36):
        k.box(x, 0, .035, .22, .475, .085, 'navy_d', 0)
    for x in (-.42, .42):
        with k.at(x, 0, .858):
            k.lathe([(.05, 0), (.05, .022)], 8, 'gray_d', caps=(False, True))
    k.box(0, 0, .855, .26, .07, .03, 'navy_d', .008)
    for sgn, f in ((-1, '-y'), (1, '+y')):
        if txt:
            with k.at(0, sgn * .1075, .56, rx=sgn * 3.0):
                k.box(0, 0, 0, .70, .02, .20, 'white', .004, faces={f: k.rect('wb_txt')})
        for x in (-.52, .52):
            with k.at(x, sgn * .108, .50, rx=sgn * 3.0):
                k.box(0, 0, 0, .13, .018, .24, 'yellow', .005)
    k.box(L / 2 + .012, 0, .30, .05, .06, .40, 'gray_d', 0)


def crowd_barrier(w, L=2.0, H=1.08):
    """铁马：圆管边框、竖条、两只底脚。"""
    k = w.k
    r = .10
    pts = []
    for cx, cz, a0 in ((L / 2 - r, H - r, 0), (-L / 2 + r, H - r, 90), (-L / 2 + r, .22 + r, 180), (L / 2 - r, .22 + r, 270)):
        for i in range(4):
            a = math.radians(a0 + 30 * i)
            pts.append((cx + r * math.cos(a), 0, cz + r * math.sin(a)))
    k.tube(pts[::-1], .021, 6, 'metal', closed=True)
    n = 11
    for i in range(1, n):
        x = -L / 2 + L * i / n
        k.rod((x, 0, .235), (x, 0, H - .015), .009, 4, 'metal', caps=False)
    for x in (-L / 2 + .22, L / 2 - .22):
        k.tube([(x, -.27, .012), (x, -.20, .03), (x, -.04, .20), (x, .04, .20), (x, .20, .03), (x, .27, .012)], .016, 5, 'metal')
    k.plate(rrect(.62, .26, .03, 2, 0, .72), -.020, -.008, front=k.rect('wb_txt'), fmat='M_props', sw='white', back=k.rect('wb_txt'), bmat='M_props')


def mesh_fence(w, L, H=2.0, two=False, blocks=()):
    """钢网围栏片：立柱、边框、铁丝网；blocks 是橡胶底墩的 x 位置。正面朝 -y。"""
    k = w.k
    for x in (-L / 2, L / 2):
        k.cyl(x, 0, -.01, H, .028, n=8, sw='green_d', caps=(False, True))
    for x in blocks:
        k.box(x, 0, 0, .34, .62, .12, 'rubber', .025, skip=('-z',))
    for z in (.20, H - .06):
        k.rod((-L / 2, 0, z), (L / 2, 0, z), .02, 6, 'green_d', caps=False)
    k.rod((-L / 2, 0, H * .55), (L / 2, 0, H * .55), .012, 5, 'green_d', caps=False)
    rc = k.rect('mesh', 'cut')
    z0, z1 = .21, H - .07
    nx = max(1, int(round(L / 1.0)))
    nz = 2
    for i in range(nx):
        for j in range(nz):
            x0, x1 = -L / 2 + L * i / nx, -L / 2 + L * (i + 1) / nx
            a, b = z0 + (z1 - z0) * j / nz, z0 + (z1 - z0) * (j + 1) / nz
            k.card([(x0, -.005, a), (x1, -.005, a), (x1, -.005, b), (x0, -.005, b)], rc)
    if two:
        k.rod((0, 0, .20), (0, 0, H - .06), .016, 6, 'green_d', caps=False)


def hoarding(w, L, rect=None, H=2.1):
    """彩钢围挡：压型板、上下压条、立柱、斜撑在背面。正面朝 -y。"""
    k = w.k
    n = max(2, int(round(L / .27)))
    p = L / n
    xs, ys = [], []
    for i in range(n):
        x = -L / 2 + i * p
        xs += [x, x + p * .30, x + p * .42, x + p * .88]
        ys += [0, 0, .028, .028]
    xs.append(L / 2)
    ys.append(0)
    s = k.sw('white')
    V, Q, U = [], [], []
    for i in range(len(xs) - 1):
        q = len(V)
        V += [(xs[i], ys[i], .14), (xs[i + 1], ys[i + 1], .14), (xs[i + 1], ys[i + 1], H - .05), (xs[i], ys[i], H - .05)]
        Q.append([q, q + 1, q + 2, q + 3])
        m = (s[0] + s[2]) / 2
        U.append([(m, s[1]), (m, s[1]), (m, s[3]), (m, s[3])])
    k.quads(V, Q, U, th=1.0)
    k.quads([(a, b + .004, c) for a, b, c in V], [x[::-1] for x in Q], [u[::-1] for u in U], th=1.0)
    for z, h in ((.02, .15), (H - .09, .09)):
        k.box(0, .012, z, L, .07, h, 'green', 0)
    for x in (-L / 2, L / 2):
        k.box(x, .045, 0, .075, .12, H + .03, 'slate', 0, skip=('-z',))
    k.rod((0, .06, H - .35), (0, .85, .04), .025, 6, 'slate')
    k.box(0, .85, 0, .30, .22, .10, 'concrete', .015, skip=('-z',))
    if rect:
        with k.at(0, 0, 1.12):
            k.plate(rrect(min(L - .25, 2.5), min(L - .25, 2.5) / 2, .03, 2), -.022, -.001, front=k.rect(rect), fmat='M_props', sw='gray_l', bev=.004)


def board_stand(w, rect, W_=2.6, H_=1.207, z=1.02, lamps=True, sheet='sign'):
    """落地大牌：方管架子、配重沙袋、顶上两盏警示灯。"""
    k = w.k
    for x in (-W_ / 2 + .28, W_ / 2 - .28):
        k.box(x, .07, 0, .07, .07, z + H_ + .03, 'gray_m', .008, skip=('-z',))
        k.box(x, .10, 0, .09, .95, .06, 'gray_d', .01, skip=('-z',))
        k.rod((x, .50, .05), (x, .10, z + .15), .022, 6, 'gray_m')
        for y in (.36, -.22):
            with k.at(x, y, .055):
                k.prism([(-.15, .0), (.15, .0), (.165, .05), (.12, .115), (-.12, .115), (-.165, .05)], -.15, .15, 'sand', bev=.03)
    for zz in (z + .22, z + H_ - .22):
        k.box(0, .045, zz, W_ - .2, .035, .05, 'gray_d', .005)
    with k.at(0, 0, z + H_ / 2):
        k.plate(rrect(W_, H_, .07, 3), 0, .028, front=k.rect(rect, sheet), fmat='M_sign' if sheet == 'sign' else 'M_props', sw='gray_l', bev=.005, bsw='gray_m')
    if lamps:
        for x in (-W_ / 2 + .28, W_ / 2 - .28):
            beacon(w, x, .07, z + H_ + .03, .07)


def notice_stand(w, rect):
    """公告栏：双腿、小坡顶。"""
    k = w.k
    for x in (-.42, .42):
        k.box(x, 0, 0, .06, .06, 1.95, 'slate', .008, skip=('-z',))
    with k.at(0, 0, 1.28):
        k.plate(rrect(.90, 1.20, .02, 1), -.05, -.022, front=k.rect(rect), fmat='M_props', sw='gray_m', bev=.004)
    k.box(0, -.01, 1.93, 1.06, .20, .045, 'navy', .012)
    w.box(1.0, .15, 2.0)


# ================================================================ 工程机械
def tracks(w, L, r, wd, gauge):
    """履带：跑道形截面，外圈履齿，里面几个轮。"""
    k = w.k
    for s in (-1, 1):
        x0 = s * gauge / 2
        P = []
        for i in range(9):
            a = math.radians(-90 + 180 * i / 8)
            P.append((L / 2 - r + r * math.cos(a), r + r * math.sin(a)))
        for i in range(9):
            a = math.radians(90 + 180 * i / 8)
            P.append((-L / 2 + r + r * math.cos(a), r + r * math.sin(a)))
        k.prism(P, x0 - wd / 2, x0 + wd / 2, 'rubber', bev=.02)
        m = 14
        for i in range(m):
            y = -L / 2 + r * .8 + (L - 1.6 * r) * i / (m - 1)
            k.box(x0, y, 2 * r - .006, wd + .02, .055, .026, 'black', .004)
            k.box(x0, y, -.004, wd + .02, .055, .02, 'black', 0)
        for y in np.linspace(-L / 2 + r, L / 2 - r, 5):
            for e in (-1, 1):
                with k.at(x0 + e * wd / 2, y, r, ry=90 * e):
                    k.lathe([(r * .62, -.004), (r * .62, .018), (r * .3, .03), (r * .3, .045)], 10, 'gray_d', caps=(False, True))


def cyl_rod(k, a, b, r=.045, sw='gray_d'):
    """液压缸：粗筒加亮杆。"""
    a, b = np.array(a, float), np.array(b, float)
    m = a + (b - a) * .58
    k.rod(tuple(a), tuple(m), r, 8, sw)
    k.rod(tuple(m), tuple(b), r * .55, 6, 'metal_l')


def excavator(w):
    """小挖机：正面（铲斗一侧）朝 -y。"""
    k = w.k
    tracks(w, 2.30, .27, .36, 1.42)
    k.box(0, 0, .24, 1.10, 1.30, .22, 'gray_d', .03)
    k.lathe([(.46, .46), (.46, .56)], 18, 'black', caps=(False, False))
    with k.at(0, 0, .56, rot=24):
        # 上车
        k.box(0, .15, 0, 1.56, 1.72, .14, 'gray_d', .03)
        k.prism([(.28, .14), (1.02, .14), (1.12, .34), (1.10, .80), (.98, .95), (.28, 1.02)], -.76, .76, 'yellow', bev=.05)
        k.box(0, 1.10, .30, 1.0, .07, .34, 'yellow_d', .02, faces={'+y': k.rect('br_dig')})
        k.box(.40, -.20, .14, .68, .98, .52, 'yellow', .04, skip=('-z',), faces={'+x': k.rect('grill')})
        k.box(.40, .62, 1.01, .30, .34, .03, 'black', .008)
        with k.at(.56, .48, 1.0):
            k.lathe([(.035, 0), (.035, .20), (.03, .26)], 8, 'black', caps=(False, True))
        # 驾驶室
        x0, y0, z0, W_, D_, H_ = -.42, -.16, .14, .72, 1.02, 1.46
        k.box(x0, y0, z0, W_, D_, .52, 'yellow', .03, skip=('-z',))
        k.box(x0, y0, z0 + .50, W_ - .05, D_ - .05, H_ - .54, 'glass', .02, skip=('-z',))
        for sx in (-1, 1):
            for sy in (-1, 1):
                k.box(x0 + sx * (W_ / 2 - .035), y0 + sy * (D_ / 2 - .035), z0 + .50, .07, .07, H_ - .50, 'black', .012, skip=('-z',))
        k.box(x0 - W_ / 2 + .012, y0 + .12, z0 + .10, .05, .05, H_ - .15, 'black', .01)
        k.box(x0, y0, z0 + H_ - .02, W_ + .08, D_ + .10, .09, 'yellow', .035)
        k.box(x0 - .10, y0 - D_ / 2 + .02, z0 + H_ + .06, .16, .08, .09, 'gray_d', .015)
        beacon(w, x0 + .2, y0 + .25, z0 + H_ + .07, .06)
        k.box(x0 - W_ / 2 - .012, y0 + .03, z0 + .70, .03, .16, .03, 'metal_l', .005)        # 门把手，根部在门框上
        # 动臂、斗杆、铲斗：侧面轮廓在 yz 平面
        bx = .16
        k.box(bx, -.62, .16, .34, .30, .30, 'gray_d', .03)
        boom = [(-.62, .30), (-.52, .52), (-1.18, 1.86), (-1.62, 2.18), (-2.62, 2.06), (-2.60, 1.90), (-1.72, 1.92), (-1.46, 1.70), (-.78, .30)]
        k.prism(boom, bx - .11, bx + .11, 'yellow', bev=.02, side=None)
        arm = [(-2.28, 2.24), (-2.44, 2.34), (-2.60, 2.22), (-3.10, 1.02), (-3.02, .94), (-2.86, .98), (-2.42, 1.98)]
        k.prism(arm, bx - .085, bx + .085, 'yellow', bev=.018)
        for y, z, r in ((-2.56, 2.08, .07), (-3.00, 1.04, .05), (-.66, .40, .08)):
            with k.at(bx - .15, y, z, ry=90):
                k.lathe([(r, 0), (r, .30)], 10, 'gray_d', caps=(True, True))
        bucket = [(-3.06, 1.06), (-2.86, .92), (-2.66, .62), (-2.72, .40), (-2.98, .30), (-3.26, .42), (-3.34, .36), (-3.02, .20), (-2.62, .30), (-2.54, .62), (-2.76, 1.02)]
        k.prism(bucket, bx - .26, bx + .26, 'gray_d', bev=.012)
        for x in np.linspace(bx - .21, bx + .21, 5):
            k.box(x, -3.36, .33, .05, .13, .05, 'metal', .01)
        cyl_rod(k, (bx, -.86, .34), (bx, -1.42, 1.56), .055)
        for y, z, h in ((-1.56, 2.10, .22), (-2.38, 2.24, .16)):
            k.box(bx, y, z, .13, .13, h, 'gray_d', .012)
        cyl_rod(k, (bx, -1.56, 2.27), (bx, -2.38, 2.35), .05)
        cyl_rod(k, (bx, -2.60, 1.94), (bx, -2.92, 1.12), .04)
        with k.at(bx + .118, -1.02, 1.30, rot=90):
            k.plate(rrect(.9, .20, .03, 2), -.006, .0, front=k.rect('br_dig'), fmat='M_props', sw='yellow')


def roller(w):
    """双钢轮压路机：正面朝 -y。"""
    k = w.k
    for y in (-1.02, 1.02):
        with k.at(-.62, y, .43, ry=90):
            k.lathe([(.12, .03), (.36, .03), (.36, .0), (.41, .0), (.43, .025), (.43, 1.215), (.41, 1.24), (.36, 1.24), (.36, 1.21), (.12, 1.21)], 22, 'metal', caps=(False, False))
            k.lathe([(.12, -.02), (.12, 1.26)], 10, 'gray_d', caps=(True, True))
        for s in (-1, 1):
            fr = [(y - .16, .30), (y + .16, .30), (y + .20, .62), (y + .10, 1.02), (y - .10, 1.02), (y - .20, .62)]
            k.prism(fr, s * .68 - .035, s * .68 + .035, 'green', bev=.015)
        k.box(0, y, .96, 1.46, .34, .10, 'green', .025)
        k.box(0, y, .885, 1.20, .16, .07, 'black', .015)
    k.prism([(-1.0, .62), (1.0, .62), (1.06, .74), (1.02, 1.12), (.55, 1.30), (.22, 1.06), (-.42, 1.02), (-.60, 1.16), (-1.0, 1.10), (-1.06, .74)], -.52, .52, 'green', bev=.04)
    k.box(0, .80, 1.20, .72, .42, .03, 'black', .008, faces={'+z': k.rect('grill')})
    for s in (-1, 1):
        with k.at(s * .524, .30, .86, rot=90 * s):
            k.plate(rrect(.92, .23, .04, 2), -.012, .0, front=k.rect('br_roll'), fmat='M_props', sw='green')
    # 座椅、方向盘、仪表台
    k.box(0, .10, 1.05, .46, .44, .12, 'black', .035)
    with k.at(0, .30, 1.14, rx=-10):
        k.box(0, 0, 0, .46, .11, .50, 'black', .035)
    k.box(0, -.52, 1.0, .50, .18, .42, 'gray_d', .03)
    with k.at(0, -.40, 1.46, rx=32):
        ring = [(.17 * math.cos(2 * math.pi * i / 14), .17 * math.sin(2 * math.pi * i / 14), 0) for i in range(14)]
        k.tube(ring, .016, 6, 'black', closed=True)
        k.rod((0, 0, -.10), (0, 0, .01), .03, 8, 'black')
        k.rod((-.16, 0, 0), (.16, 0, 0), .012, 5, 'black', caps=False)
    # 顶棚
    for sx in (-.52, .52):
        for sy, zt in ((-.60, 1.02), (.58, 1.24)):
            k.rod((sx, sy, zt), (sx * .96, sy * .96, 2.34), .025, 8, 'gray_d')
    k.box(0, 0, 2.33, 1.26, 1.50, .08, 'green', .03)
    k.box(0, 0, 2.31, 1.14, 1.38, .03, 'gray_l', .005)
    beacon(w, .42, .52, 2.41, .06)
    for s in (-1, 1):
        k.box(s * .42, -1.075, .78, .15, .05, .11, 'gray_d', .012)
        with k.at(s * .42, -1.10, .835, rx=90):
            k.lathe([(.045, 0), (.045, .01)], 10, 'warm', caps=(False, True))


# ================================================================ 工地材料
def pipe(w, r=.46, L=2.0, t=.085, sw='concrete'):
    """水泥管，沿 x 放，原点在管底正中。"""
    k = w.k
    with k.at(-L / 2, 0, r, ry=90):
        k.lathe([(r - t, .0), (r - .012, .0), (r, .012), (r, L - .20), (r + .045, L - .17), (r + .045, L - .012), (r + .033, L), (r - t, L), (r - t, 0)], 18, sw, caps=(False, False))


def pipe_stack(w):
    """两根垫底、一根压顶。压顶的那根调头放，承口和插口错开，两端都搁得住。"""
    k = w.k
    for y in (-.53, .53):
        with k.at(0, y, 0):
            pipe(w)
    with k.at(0, 0, math.sqrt(.952 ** 2 - .53 ** 2), rot=180):      # 半径和 .965，减去多边形平边让出的缝
        pipe(w)
    for y in (-1.02, 1.02):
        k.prism([(y - .10, 0), (y + .10, 0), (y + .10 * (y < 0) - .10 * (y > 0), .16)], -.5, .5, 'wood_d', bev=.006)


def pallet(w, top='paver_stack', n=3):
    """托盘加码放整齐的花砖。"""
    k = w.k
    for y in (-.42, 0, .42):
        k.box(0, y, 0, 1.15, .09, .10, 'wood_d', .008)
    for i in range(7):
        k.box(-.51 + .17 * i, 0, .10, .125, 1.0, .022, 'wood', .004)
    h = .17 * n
    rc = k.rect(top, 'detail')
    k.box(0, 0, .122, 1.02, .88, h, 'terra', .012, fmat='M_detail', faces={f: rc for f in ('-x', '+x', '-y', '+y', '+z')})
    for y in (-.22, .22):
        k.box(0, y, .121, 1.032, .025, h + .004, 'blue', 0)


def pile(w, r=1.2, h=.75, seed=3, sx=1.0):
    """砂石堆：不规则锥形，顶上插一把铁锹。"""
    k = w.k
    rng = np.random.default_rng(seed)
    n, m = 16, 5
    V, uv = [], []
    s = k.rect('pile')
    for j in range(m + 1):
        t = j / m
        for i in range(n):
            a = 2 * math.pi * i / n
            q = r * (1 - t) ** .92 * (1 + .13 * math.sin(3 * a + 1.3) * (1 - t * .5) + rng.uniform(-.05, .05) * (t < 1))
            z = h * (math.sin(t * math.pi / 2) ** 1.05) + (rng.uniform(-.03, .03) if 0 < j < m else 0)
            V.append((q * math.cos(a) * sx, q * math.sin(a), max(z, 0) if j else -.01))
    P = np.array(V)
    U = np.stack([(P[:, 0] / (r * sx) * .46 + .5), (P[:, 1] / r * .46 + .5)], 1)
    U = np.clip(U, .02, .98) * [s[2] - s[0], s[3] - s[1]] + [s[0], s[1]]
    Q = [[j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i] for j in range(m) for i in range(n)]
    k.quads(V, Q, U[np.array(Q)], th=50)


def shovel(w):
    k = w.k
    k.rod((0, 0, .20), (0, 0, 1.12), .017, 8, 'wood')
    k.tube([(-.075, 0, 1.22), (-.05, 0, 1.13), (.05, 0, 1.13), (.075, 0, 1.22)], .012, 5, 'red')
    k.rod((-.08, 0, 1.22), (.08, 0, 1.22), .014, 6, 'red')
    k.plate([(-.0, -.12), (.07, -.05), (.10, .06), (.10, .22), (-.10, .22), (-.10, .06), (-.07, -.05)], -.008, .004, sw='metal')


def curb_stack(w):
    """码放的路缘石，垫着木方。"""
    k = w.k
    for y in (-.55, .55):
        k.box(0, y, 0, 1.05, .09, .08, 'wood_d', .008)
    for j in range(3):
        for i in range(4 - j):
            k.box(-.36 + .24 * i + .12 * j, 0, .08 + .17 * j, .20, 1.35, .155, 'concrete', .018)
        for y in (-.45, .45) if j else ():              # 层间垫条
            k.box(0, y, .062 + .17 * j, .24 * (4 - j) + .06, .06, .020, 'wood', .003)


def drum(w, sw='blue'):
    k = w.k
    k.lathe([(.27, 0), (.285, .02), (.285, .28), (.297, .295), (.285, .31), (.285, .57), (.297, .585), (.285, .60), (.285, .86), (.27, .88), (.25, .865)], 16, sw, caps=(False, True))
    with k.at(.14, 0, .866):
        k.lathe([(.03, 0), (.03, .02)], 8, 'gray_d', caps=(False, True))


def membrane(w, n=3):
    """防水卷材：横放的一摞。"""
    k = w.k
    r, L = .15, 1.0
    pos = [(i * 2 * r - (n - 1) * r, r) for i in range(n)] + [(i * 2 * r - (n - 2) * r, r + r * 1.732) for i in range(n - 1)]
    for i, (x, z) in enumerate(pos):
        with k.at(x, -L / 2, z, rx=-90):
            k.lathe([(.045, .0), (r, .0), (r, L), (.045, L), (.045, 0)], 12, 'slate' if i % 2 else 'gray_d', caps=(False, False))
            k.lathe([(r + .002, L * .42), (r + .004, L * .43), (r + .004, L * .57), (r + .002, L * .58)], 12, 'green', caps=(False, False))


def work_light(w):
    """三脚工作灯。"""
    k = w.k
    for i in range(3):
        a = math.radians(90 + 120 * i)
        k.rod((.42 * math.cos(a), .42 * math.sin(a), .0), (.02 * math.cos(a), .02 * math.sin(a), .82), .014, 6, 'yellow')
    k.rod((0, 0, .72), (0, 0, 1.72), .02, 8, 'gray_d')
    k.rod((-.30, 0, 1.70), (.30, 0, 1.70), .018, 6, 'gray_d')
    for x in (-.24, .24):
        k.box(x, .0, 1.69, .07, .045, .09, 'gray_d', .008)             # 灯头的支座
        with k.at(x, -.02, 1.75, rx=-18):
            k.box(0, 0, 0, .30, .09, .23, 'yellow', .018, faces={'-y': k.rect('warm')})
            k.quad([(-.125, -.0465, .025), (.125, -.0465, .025), (.125, -.0465, .205), (-.125, -.0465, .205)], lens_center(k), 'M_lamp', ao=False)
            for z in (.05, .11, .17):
                k.box(0, -.052, z, .27, .008, .008, 'gray_d', 0)


# ================================================================ 西端：施工围挡
def west_end(w, fr, kind):
    """kind='road' 学园路西延；'pipe' 镜面路埋管。围挡线 u=-8.6。"""
    B = -8.6
    with w.frame(fr):
        # 车行道：前排水马，后排钢网门，中间能看见路往外延伸
        for i in range(5):
            with w.item(B - 1.05, -3.12 + 1.56 * i, 0, IN + [2, -1.5, 1, -2.5, 1.5][i], name='water_barrier'):
                water_barrier(w, i % 2 == 0)
        for v in (-2.0, 2.0):
            with w.item(B, v, 0, IN, name='mesh_fence'):
                mesh_fence(w, 3.86, 2.1, two=True, blocks=(-2.0,) if v < 0 else ())
        with w.item(B, 0, 0, IN):
            for z in (.72, 1.05):
                w.k.tube([(-.13, -.03, z), (0, -.06, z - .05), (.13, -.03, z)], .012, 5, 'metal')
            w.k.box(0, -.07, .60, .10, .035, .09, 'brass', .012)
        for v in (-3.94, 3.94):
            with w.item(B, v, 0, IN):
                w.k.box(0, 0, 0, .12, .12, 2.24, 'slate', .012, skip=('-z',))
                beacon(w, 0, 0, 2.24, .07)
        for s, rc in ((-1, 'hd_a' if kind == 'road' else 'hd_b'), (1, None)):
            with w.item(B, s * 5.52, Y0, IN, name='hoarding'):
                hoarding(w, 2.78, rc)
        # 两侧沿街区边界收口
        for s in (-1, 1):
            for i in range(3):
                with w.item(B + 1.42 + 2.82 * i, s * 6.84, Y0, 180 if s > 0 else 0, name='hoarding_side'):
                    hoarding(w, 2.74, 'hd_c' if i == 1 else None)
        with w.item(B - 2.35, -1.75, 0, IN + 4, name='board'):
            board_stand(w, 'bd_work' if kind == 'road' else 'bd_pipe')
        with w.item(B - .80, 5.35, Y0, IN - 5, name='notice'):
            notice_stand(w, 'nt_west' if kind == 'road' else 'nt_pipe')
        with w.item(B - .75, 2.1, 0, IN):
            sign_post(w, 2.3, [('circle', .72, 'ts_noentry', 1.86, 0)])
        # 路面挖开的一段：土路面与切缝，压在沥青上
        g = w.k
        t0, t1 = g.rect('dirt', 'trim')[3], g.rect('dirt', 'trim')[1]
        for a, b in ((-7.4, -3.7), (-3.7, 0.0)):
            n = 14
            for i in range(n):
                v0, v1 = -3.6 + 7.2 * i / n, -3.6 + 7.2 * (i + 1) / n
                f = lambda v: t0 + (t1 - t0) * (.02 + .96 * (v - v0) / (v1 - v0))
                off = i * .37 % 1
                g.quads([(a, v0, .02), (b, v0, .02), (b, v1, .02), (a, v1, .02)], [[0, 1, 2, 3]], [[(a / 10 + off, f(v0)), (b / 10 + off, f(v0)), (b / 10 + off, f(v1)), (a / 10 + off, f(v1))]], 'M_trim', ao=False, th=1.0, R=[[.97] * 4])
        g.quads([(-7.46, -3.6, 0), (-7.46, 3.6, 0), (-7.4, 3.6, .02), (-7.4, -3.6, .02)][::-1], [[0, 1, 2, 3]], [[(0, t0), (.5, t0), (.5, t0 - .003), (0, t0 - .003)]], 'M_trim', ao=False, th=1.0, R=[[.7] * 4])
        if kind == 'road':
            with w.item(-4.4, -2.35, .02, 93, name='roller'):
                roller(w)
            with w.item(-5.2, 2.55, .02, 78, name='pipes'):
                pipe_stack(w)
            with w.item(-1.9, 2.5, .02, 20, name='pile'):
                pile(w, 1.05, .72, 5)
                with w.k.at(-.12, -.42, .28, 30, rx=14):
                    shovel(w)
            with w.item(-6.5, 5.22, Y0, 90, name='pallet'):
                pallet(w, n=4)
            with w.item(-5.0, 5.26, Y0, 88, name='pallet'):
                pallet(w, n=2)
            with w.item(-6.2, -5.5, Y0, 4, name='curb_stack'):
                curb_stack(w)
            with w.item(-4.4, -5.3, Y0, 0, name='work_light'):
                work_light(w)
        else:
            with w.item(-3.3, -2.0, .02, IN - 22, name='excavator'):
                excavator(w)
            with w.item(-5.5, 2.45, .02, 84, name='pipes'):
                pipe_stack(w)
            with w.item(-1.5, 2.3, .02, 50, name='pile'):
                pile(w, 1.25, .86, 9)
            with w.item(-6.5, 5.5, Y0, 10, name='drums'):
                for x, y, s in ((-.34, 0, 'blue'), (.30, .12, 'orange'), (.0, -.58, 'blue')):
                    with w.k.at(x, y):
                        drum(w, s)
            with w.item(-4.3, 5.22, Y0, 92, name='pallet'):
                pallet(w, n=3)
            with w.item(-6.0, -5.5, Y0, -8, name='curb_stack'):
                curb_stack(w)
            with w.item(-4.0, -5.4, Y0, 30, name='work_light'):
                work_light(w)
        w.c.box(B - .70, 0, 0, 1.3, 7.96, 2.2, (0, 0, 1, 1), 0, mat='col', skip=('-z',))
        end_wall(w, B - .05, 0.0)


def end_wall(w, u, u_end, h=6.0):
    """封路的碰撞墙：正面一道，两侧贴着街区边界各一道。"""
    c = w.c
    c.box(u + .25, 0, -.5, .5, 14.0, h + .5, (0, 0, 1, 1), 0, mat='col', skip=('-z',))
    for s in (-1, 1):
        c.box((u + .5 + u_end) / 2, s * 6.85, -.5, u_end - u - .5, .3, h + .5, (0, 0, 1, 1), 0, mat='col', skip=('-z',))


# ================================================================ 东端：桥头检修
def bridge_pillar(w, plq):
    """桥头柱：石材方柱分三段，顶上灯笼，正面嵌桥名牌。"""
    k = w.k
    k.box(0, 0, -.01, .98, .98, .34, 'concrete_d', .03, skip=('-z',))
    k.box(0, 0, .32, .86, .86, .10, 'concrete', .025)
    k.box(0, 0, .41, .72, .72, 2.36, 'cream', .035)
    for s in (-1, 1):
        k.box(s * .365, 0, .62, .035, .46, 1.94, 'concrete', .012)
    k.box(0, .365, .62, .46, .035, 1.94, 'concrete', .012)
    with k.at(0, -.355, 1.60):
        k.plate(rrect(.50, 1.54, .03, 2), -.045, .0, front=k.rect(plq), fmat='M_props', sw='brass', bev=.006)
    k.box(0, 0, 2.76, .84, .84, .09, 'concrete', .025)
    k.box(0, 0, 2.84, .66, .66, .10, 'navy', .025)
    # 灯笼
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box(sx * .20, sy * .20, 2.93, .045, .045, .46, 'navy_d', .008)
    b0, k.base = k.base, None
    k.box(0, 0, 2.95, .34, .34, .42, lens_uv(k), .02, mat='M_beacon')
    k.base = b0
    with k.at(0, 0, 3.38):
        k.lathe([(.36, 0), (.37, .02), (.06, .22), (.05, .26), (.07, .30), (.03, .36)], 4, 'navy', caps=(True, True), start=45, th=20)


def parapet(w, L, n=3):
    """桥栏杆：石基座、立柱、上下横杆、竖棂，中间一块樱花镂空板。沿 x 放，正面朝 -y。"""
    k = w.k
    k.box(0, 0, -.01, L, .30, .30, 'concrete_d', .025, skip=('-z',))
    k.box(0, 0, .28, L, .36, .07, 'concrete', .02)
    p = L / n
    for i in range(n + 1):
        x = -L / 2 + p * i
        x = min(max(x, -L / 2 + .07), L / 2 - .07)
        k.box(x, 0, .35, .13, .15, .74, 'navy', .018)
        k.box(x, 0, 1.085, .16, .18, .035, 'navy_d', 0)
    k.box(0, 0, 1.10, L, .10, .055, 'metal', .02)
    k.box(0, 0, .43, L, .045, .045, 'navy', .008)
    k.box(0, 0, .96, L, .045, .045, 'navy', .008)
    for i in range(n):
        c = -L / 2 + p * (i + .5)
        m = 7
        for j in range(m):
            x = c - p / 2 + p * (j + 1) / (m + 1)
            if abs(x - c) < .17:
                continue
            k.rod((x, 0, .47), (x, 0, .965), .011, 4, 'navy', caps=False)
        ring = [(c + .165 * math.cos(2 * math.pi * t / 14), 0, .715 + .165 * math.sin(2 * math.pi * t / 14)) for t in range(14)]
        k.tube(ring, .014, 4, 'metal', closed=True)
        for q in range(5):
            P = [(c + x, .715 + y) for x, y in petal(q, .145)]
            P = [P[t] for t in (0, 2, 4, 5, 6, 7, 8, 10)]
            y0 = .008
            tri = [(0, a, a + 1) for a in range(1, len(P) - 1)]
            sw = k.sw('pink')
            mid = ((sw[0] + sw[2]) / 2, (sw[1] + sw[3]) / 2)
            k.add([(a, -y0, b) for a, b in P], tri, [[mid] * 3] * len(tri), th=1.0)
            k.add([(a, y0, b) for a, b in P], [t[::-1] for t in tri], [[mid] * 3] * len(tri), th=1.0)
        k.rod((c, 0, .47), (c, 0, .55), .011, 5, 'navy', caps=False)
        k.rod((c, 0, .88), (c, 0, .965), .011, 5, 'navy', caps=False)


def east_end(w, fr, plq):
    """桥头：桥名柱、栏杆、伸缩缝钢板、检修围挡。围挡线 u=-5.4。"""
    B = -5.4
    with w.frame(fr):
        for s in (-1, 1):
            with w.item(-7.3, s * 6.46, Y0, IN, name='bridge_pillar'):
                bridge_pillar(w, plq)
                w.box(.98, .98, 3.4)
            with w.item(-3.36, s * 6.74, Y0, 0 if s > 0 else 180, name='parapet'):
                parapet(w, 6.66, 4)
        # 伸缩缝
        k = w.k
        r = k.rect('joint', 'trim')
        f = lambda t: r[3] + (r[1] - r[3]) * t
        for a, b in ((-3.7, 0.0), (0.0, 3.7)):
            k.quads([(-6.45, a, .009), (-6.0, a, .009), (-6.0, b, .009), (-6.45, b, .009)], [[0, 1, 2, 3]], [[(a / 5, f(0)), (a / 5, f(1)), (b / 5, f(1)), (b / 5, f(0))]], 'M_trim', ao=False, th=1.0)
        for i in range(5):
            with w.item(B - .15, -3.12 + 1.56 * i, 0, IN + [-1.5, 2, -1, 1.5, -2][i], name='water_barrier'):
                water_barrier(w, i % 2 == 1)
        for s in (-1, 1):
            with w.item(B, s * 5.42, Y0, IN + s * 1.5, name='crowd_barrier'):
                crowd_barrier(w, 2.24)
        with w.item(B - 1.55, -1.75, 0, IN - 4, name='board'):
            board_stand(w, 'bd_bridge')
        with w.item(-6.05, 5.1, Y0, IN - 6, name='notice'):
            notice_stand(w, 'nt_bridge')
        # 里侧：卷材、工作灯、油漆桶、护栏刷了一半的脚手板
        with w.item(-2.6, 2.4, 0, 12, name='membrane'):
            membrane(w)
        with w.item(-3.2, -.6, 0, IN + 20, name='work_light'):
            work_light(w)
        with w.item(-1.5, 2.7, 0, 0, name='drums'):
            for x, y, s in ((-.30, 0, 'green'), (.32, .1, 'blue')):
                with w.k.at(x, y):
                    drum(w, s)
        with w.item(-2.0, -5.6, Y0, 90, name='trestle'):
            trestle(w)
        end_wall(w, B - .42, 0.0)


def trestle(w):
    """两只马凳搭一块脚手板，上面放油漆桶和滚筒。"""
    k = w.k
    for x in (-.85, .85):
        for y in (-.24, .24):
            for e in (-.16, .16):
                k.rod((x + e * 1.5, y * 1.25, 0), (x + e * .3, y, .66), .016, 6, 'orange')
        k.box(x, 0, .65, .13, .62, .05, 'orange', .01)
    k.box(0, 0, .70, 2.3, .42, .045, 'wood', .006, fmat='M_detail', faces={'+z': k.rect('planks', 'detail')})
    for x, s in ((-.35, 'navy'), (.05, 'white')):
        with k.at(x, .02, .745):
            k.lathe([(.10, 0), (.10, .20), (.107, .205), (.107, .22), (.095, .222)], 12, s, caps=(False, True))
            k.tube([(-.10, 0, .19), (-.08, 0, .30), (0, 0, .345), (.08, 0, .30), (.10, 0, .19)], .005, 4, 'metal', caps=False)
    k.rod((.50, -.10, .785), (.74, .06, .785), .035, 10, 'pink')
    k.rod((.62, -.02, .785), (1.0, -.10, .765), .010, 6, 'wood')


# ================================================================ 南端：铁路道口
def crossing_gate(w, side='car'):
    """道口栏木机：机箱、配重臂、红白横杆落在水平位置，下面挂帘。

    局部坐标：横杆伸向 +x，正面 -y 朝城里。
    """
    k = w.k
    k.box(0, 0, -.01, .60, .60, .14, 'concrete', .02, skip=('-z',))
    k.box(0, 0, .13, .44, .42, .98, 'yellow', .03, skip=('-z',))
    k.box(0, 0, 1.10, .50, .48, .05, 'black', .015)
    k.box(0, -.215, .30, .26, .014, .44, 'black', .004, faces={'-y': k.rect('louver')})
    k.box(.12, -.222, .84, .10, .012, .05, 'metal_l', .003)
    with k.at(-.30, 0, .92, ry=90):
        k.lathe([(.11, 0), (.11, .60)], 14, 'gray_d', caps=(True, True))
    L = 4.26 if side == 'car' else 2.35
    # 横杆
    r = k.rect('st_rw')
    with k.at(.30, 0, .92):
        z0, z1, y = -.055, .055, .032
        V, Q, U = [], [], []
        m = max(2, int(round(L / 1.0)))
        for i in range(m):
            a, b = L * i / m, L * (i + 1) / m
            ua, ub = a / 5.0, b / 5.0
            for P, fl in (([(a, -y, z0), (b, -y, z0), (b, -y, z1), (a, -y, z1)], 0), ([(b, y, z0), (a, y, z0), (a, y, z1), (b, y, z1)], 1),
                          ([(a, -y, z1), (b, -y, z1), (b, y, z1), (a, y, z1)], 0), ([(a, y, z0), (b, y, z0), (b, -y, z0), (a, -y, z0)], 0)):
                q = len(V)
                V += P
                Q.append([q, q + 1, q + 2, q + 3])
                x = (ub, ua) if fl else (ua, ub)
                U.append([(x[0], r[1]), (x[1], r[1]), (x[1], r[3]), (x[0], r[3])])
        k.quads(V, Q, U, th=1.0, ao=False)
        k.box(L + .012, 0, -.07, .03, .08, .14, 'black', .008)
        n = int(L / .42)
        for i in range(n):
            x = .30 + (L - .5) * i / max(1, n - 1)
            k.box(x, 0, -.66, .035, .022, .61, 'red' if i % 2 else 'white', .004)
        k.box(L / 2, 0, -.68, L - .35, .03, .035, 'white', .006)
        for x in ((L * .33, L * .66, L - .12) if side == 'car' else (L * .5, L - .12)):
            k.box(x, 0, .05, .09, .07, .035, 'black', .008)
            beacon_red(w, x, 0, .085, .042)
        # 配重：臂的里端插进转轴
        k.box(-.94, 0, -.05, .76, .05, .10, 'gray_d', .01)
        k.box(-1.22, 0, -.16, .30, .24, .30, 'black', .03)


def beacon_red(w, x, y, z, r):
    k = w.k
    q = lens_uv(k)
    with k.at(x, y, z):
        b, k.base = k.base, None
        k.lathe([(r, 0), (r, r * .9), (r * .6, r * 1.6)], 8, q, 'M_lamp_red', caps=(False, True))
        k.base = b


def alarm_post(w, name):
    """警报机：黄黑杆、叉形牌、双红灯、方向灯箱、电钟、「小心火车」。"""
    k = w.k
    k.lathe([(.20, -.01), (.20, .08), (.17, .11)], 12, 'concrete', caps=(False, True))
    # 黄黑相间的杆：一节一节
    z, i = .11, 0
    while z < 3.98:
        h = min(.32, 4.0 - z)
        k.lathe([(.058, z), (.058, z + h)], 9, 'yellow' if i % 2 == 0 else 'black', caps=(False, False))
        z += h
        i += 1
    k.lathe([(.066, 4.0), (.066, 4.03), (.02, 4.07)], 12, 'black', caps=(True, True))
    rc = k.rect('rx_arm', 'sign')
    for a, y in ((32, -.115), (-32, -.09)):
        with k.at(0, y, 3.52, ry=a):
            k.plate(rrect(1.42, .23, .03, 2), -.012, .010, front=rc, sw='black', bev=.003)
    k.box(0, -.05, 3.44, .10, .08, .16, 'gray_d', .01)
    # 双红灯
    k.box(0, -.06, 2.76, 1.02, .05, .07, 'black', .01)
    for x in (-.36, .36):
        k.plate(ngon(.215, 20, x, 2.80), -.115, -.075, sw='black', bev=.008)
        visor(w, x, 2.80, -.112, .125, .17)
        lens(w, x, 2.80, -.118, .122, 'M_lamp_red', k.tag, k.b)
    # 列车方向灯箱
    k.box(0, -.10, 2.24, .92, .14, .36, 'black', .02, fmat='M_sign', faces={'-y': k.rect('rx_led', 'sign')})
    k.box(0, -.02, 2.32, .12, .10, .18, 'gray_d', .01)
    # 电钟
    with k.at(0, .0, 4.02):
        k.lathe([(.03, .04), (.03, .10), (.16, .115), (.15, .17), (.09, .225), (.03, .24)], 14, 'red', caps=(True, True))
    with k.at(0, 0, 1.52):
        k.plate(rrect(.34, 1.05, .04, 3), -.086, -.068, front=k.rect('rx_watch', 'sign'), sw='gray_l', bev=.003)
        clamp(w, .30, .058, y=-.068)
        clamp(w, -.30, .058, y=-.068)
    w.pole(.20, 3.0, n=8)


def crossing_hut(w):
    """道口值班室：1.9 米见方，坡屋顶、窗台、雨棚、空调、门把手。正面（-y）朝城里。"""
    k = w.k
    S, H = 1.86, 2.36
    k.box(0, 0, -.01, S + .20, S + .20, .17, 'concrete', .02, skip=('-z',))
    wall = k.rect('hut_wall')
    k.box(0, 0, .15, S, S, H, 'cream', .02, faces={f: wall for f in ('-x', '+x', '-y', '+y')}, skip=('-z',))
    k.box(0, 0, .15, S + .05, S + .05, .30, 'slate', .012, skip=('-z',))
    # 屋顶：四坡带出檐
    k.box(0, 0, .15 + H - .02, S + .46, S + .46, .07, 'white', .015)
    with k.at(0, 0, .15 + H + .05):
        k.lathe([((S + .54) / 2 * 1.4142, 0), ((S + .54) / 2 * 1.4142, .05), (.42 * 1.4142, .50), (.40 * 1.4142, .53)], 4, 'blue_d', caps=(True, True), start=45, th=20)
        k.box(0, 0, .52, .30, .30, .16, 'white', .02)
        k.box(0, 0, .67, .40, .40, .035, 'blue_d', .01)

    def window(x, z, ww, hh):
        k.box(x, -.022, z - .05, ww + .14, .06, .05, 'white', .01)
        k.box(x, -.040, z - .075, ww + .20, .12, .035, 'white', .01)
        k.box(x, -.022, z + hh, ww + .14, .06, .055, 'white', .01)
        for s in (-1, 1):
            k.box(x + s * (ww / 2 + .035), -.022, z, .07, .06, hh, 'white', .01)
        k.box(x, -.022, z, .035, .045, hh, 'white', .006)
        k.quad([(x - ww / 2, -.004, z), (x + ww / 2, -.004, z), (x + ww / 2, -.004, z + hh), (x - ww / 2, -.004, z + hh)], k.rect('window'), 'M_window', ao=True)
    with k.at(0, -S / 2, 0):
        window(-.22, 1.12, .98, .80)
        k.box(-.22, -.24, 2.10, 1.26, .46, .04, 'blue_d', .012)
        k.box(-.22, -.46, 2.06, 1.26, .03, .05, 'white', .008)
        with k.at(0, 0, 0):
            k.plate(rrect(.96, .23, .03, 2, -.22, 2.34), -.045, -.01, front=k.rect('hut_name'), fmat='M_props', sw='gray_l', bev=.004)
    with k.at(rot=90):
        with k.at(0, -S / 2, 0):
            # 门在侧面（朝路）
            k.box(0, -.02, .15, .88, .05, .03, 'concrete_d', .008)
            k.box(0, -.018, .18, .80, .045, 1.96, 'blue', .014)
            for sx in (-1, 1):
                k.box(sx * .435, -.022, .18, .07, .06, 2.0, 'white', .01)
            k.box(0, -.022, 2.18, .94, .06, .06, 'white', .01)
            k.quad([(-.24, -.043, 1.28), (.24, -.043, 1.28), (.24, -.043, 1.86), (-.24, -.043, 1.86)], k.rect('window'), 'M_window', ao=True)
            for a in ((-.26, 1.28, .04, .585), (.26, 1.28, .04, .585)):
                k.box(a[0], -.046, a[1], a[2], .02, a[3], 'white', .004)
            for z in (1.245, 1.865):
                k.box(0, -.046, z, .56, .02, .035, 'white', .004)
            k.box(.31, -.06, 1.06, .035, .05, .15, 'metal_l', .008)
    with k.at(rot=180):
        with k.at(.42, -S / 2 - .17, 1.55):
            k.box(0, 0, 0, .70, .28, .48, 'gray_l', .02, faces={'-y': k.rect('grill')})
            for x in (-.25, .25):
                k.box(x, .06, -.05, .04, .30, .04, 'gray_d', .004)
        k.rod((-.72, -S / 2 - .05, .18), (-.72, -S / 2 - .05, 2.44), .035, 8, 'gray_l')
        for z in (.9, 1.8):
            k.box(-.72, -S / 2 - .02, z, .11, .06, .03, 'gray_d', .004)
    w.box(S + .2, S + .2, 2.9)


def south_end(w, fr, name):
    """铁路道口：栏杆放下，警报机，值班室。围挡线 u=-4.9。"""
    B = -4.9
    with w.frame(fr):
        for s in (-1, 1):
            # 车行道半幅栏木：机箱在路缘石里侧，横杆伸向路中
            with w.item(B, s * 4.62, Y0, IN if s > 0 else IN + 180, name='gate'):
                crossing_gate(w, 'car')
            with w.item(B - .42, s * 6.72, Y0, IN, name='gate_walk'):
                walk_gate(w, s)
        with w.item(B - 1.15, -5.05, Y0, IN, name='alarm'):
            alarm_post(w, name)
        with w.item(B - 1.15, 5.05, Y0, IN, name='alarm'):
            alarm_post(w, name)
        with w.item(B + 2.35, 5.56, Y0, IN, name='hut'):
            crossing_hut(w)
        # 里侧两边的铁丝网，一直到边界
        for s in (-1, 1):
            with w.item(B / 2 + .1, s * 6.90, Y0, 0 if s > 0 else 180, name='mesh_fence'):
                mesh_fence(w, abs(B) - .3, 1.8)
        # 站名牌、三不准牌、信号箱
        with w.item(B + 1.3, -5.3, Y0, IN + 4, name='rx_board'):
            k = w.k
            for x in (-.72, .72):
                k.box(x, .02, 0, .07, .07, 2.90, 'navy', .01, skip=('-z',))
            for z in (1.56, 2.12):            # 黄牌比柱距窄，挂在两根横档上；高过栏木机，来路上能看全
                k.box(0, .002, z, 1.42, .03, .045, 'navy', .005)
            with k.at(0, 0, 2.60):
                k.plate(rrect(1.62, .40, .04, 3), -.035, -.012, front=k.rect(name, 'sign'), sw='gray_l', bev=.004)
            with k.at(0, 0, 1.86):
                k.plate(rrect(1.10, .93, .05, 3), -.035, -.012, front=k.rect('rx_3', 'sign'), sw='gray_l', bev=.004)
        with w.item(B + 3.7, -6.2, Y0, 180, name='cabinet'):
            cabinet(w, 'cab_door', (.70, .40, 1.15))
        # 靠近轨道的橡胶铺面
        k = w.k
        rc = k.rect('rubber', 'detail')
        for i in range(4):
            v0, v1 = -4 + 2 * i, -2 + 2 * i
            k.quad([(-2.0, v0 + .01, .010), (-.02, v0 + .01, .010), (-.02, v1 - .01, .010), (-2.0, v1 - .01, .010)], rc, 'M_detail')
        end_wall(w, B - .12, 0.0)


def walk_gate(w, s):
    """人行道一侧：矮立柱加短栏杆。"""
    k = w.k
    k.box(0, 0, -.01, .30, .34, .12, 'concrete', .015, skip=('-z',))
    k.box(0, 0, .11, .18, .20, 1.0, 'yellow', .02, skip=('-z',))
    k.box(0, 0, 1.10, .22, .24, .04, 'black', .01)
    r = k.rect('st_rw')
    L = 1.62
    d = 1 if s > 0 else -1
    x0, x1 = (.09, .09 + L) if d > 0 else (-.09 - L, -.09)
    for z in (.92, .56):
        z0, z1, y = z - .04, z + .04, .025
        V, Q, U = [], [], []
        for P, fl in (([(x0, -y, z0), (x1, -y, z0), (x1, -y, z1), (x0, -y, z1)], 0), ([(x1, y, z0), (x0, y, z0), (x0, y, z1), (x1, y, z1)], 1),
                      ([(x0, -y, z1), (x1, -y, z1), (x1, y, z1), (x0, y, z1)], 0), ([(x0, y, z0), (x1, y, z0), (x1, -y, z0), (x0, -y, z0)], 0)):
            q = len(V)
            V += P
            Q.append([q, q + 1, q + 2, q + 3])
            a, b = (L / 4, 0) if fl else (0, L / 4)
            U.append([(a, r[1]), (b, r[1]), (b, r[3]), (a, r[3])])
        k.quads(V, Q, U, th=1.0, ao=False)
    for i in range(4):
        x = x0 + L * (i + .5) / 4
        k.box(x, 0, .20, .03, .02, .33, 'white', .004)
    xe = x1 if d > 0 else x0
    k.box(xe, 0, 0, .05, .06, .98, 'gray_d', .008, skip=('-z',))
