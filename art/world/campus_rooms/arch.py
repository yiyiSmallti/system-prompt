"""建筑构件：墙、窗、门、天花、灯、窗帘、窗外远景、门廊。都在墙的局部坐标里做：屋内在 -y 一侧，x 向右。"""
from kit import *


class Side:
    """某面墙的局部坐标：x(世界坐标) -> 局部 x；r(a, b) -> 局部的左右端。"""
    def __init__(s, sg):
        s.sg = sg

    def x(s, v):
        return s.sg * v

    def r(s, a, b):
        return tuple(sorted((s.sg * a, s.sg * b)))


@contextmanager
def side(g, k, pos):
    rz, sg = dict(N=(0, 1), S=(180, -1), E=(-90, -1), W=(90, 1))[k]
    with g.at(*((0, pos) if k in 'NS' else (pos, 0)), rz=rz):
        yield Side(sg)


# ---------------------------------------------------------------- 墙
def wall(g, a, b, H, holes=(), mat='Wall', low=None, lowh=0.0, T=.2, z0=0.0, skirt='trimw', sh=.10, rail='trimw', outer='grey2', tol=.03, cap=700, step=.11, ext=(True, True), solid=True, top=1.2, lowt=None):
    """一面墙。holes = [(x0, x1, z0, z1)]；z0 贴地的当门洞。low/lowh 是墙裙；outer 是外皮（挡太阳用）。"""
    U, V = (1, 0, 0), (0, 0, 1)

    def cutto(q0, q1):
        return [(x0 - a, x1 - a, max(c, q0) - q0, min(d, q1) - q0) for x0, x1, c, d in holes if c < q1 and d > q0]
    if low:
        g.patch((a, 0, z0), U, V, b - a, lowh - z0, low, cutto(z0, lowh), tol, step, cap // 2, uv0=(a, z0), t=lowt, floor=.74)
        g.patch((a, 0, lowh), U, V, b - a, H - lowh, mat, cutto(lowh, H), tol, step, cap, uv0=(a, lowh), floor=.76)
        for x0, x1 in gaps(a, b, [h for h in holes if h[2] < lowh < h[3]]):
            with g.thin():
                g.box(x0, x1, -.016, 0, lowh - .022, lowh + .022, rail, b=.007, skip='blr')
    else:
        g.patch((a, 0, z0), U, V, b - a, H - z0, mat, cutto(z0, H), tol, step, cap, uv0=(a, z0), floor=.76)
    if skirt:
        for x0, x1 in gaps(a, b, [h for h in holes if h[2] <= z0 + .05]):
            with g.thin():
                g.box(x0, x1, -.014, 0, z0, z0 + sh, skirt, b=.006, skip='bdlr')
    if outer:
        xa, xb = a - (T if ext[0] else 0), b + (T if ext[1] else 0)
        g.patch((xb, T, z0), (-1, 0, 0), V, xb - xa, H - z0, outer, [(xb - x1, xb - x0, c - z0, d - z0) for x0, x1, c, d in holes], 9, .8, 200)
    if solid:
        for x0, x1 in gaps(a - (T if ext[0] else 0), b + (T if ext[1] else 0), [h for h in holes if h[2] <= z0 + .05]):
            g.solid(x0, x1, 0, T, z0 - .3, H + top)
        for x0, x1, c, d in holes:
            if c <= z0 + .05:
                g.solid(x0, x1, 0, T, d, H + top)


def gaps(a, b, holes):
    """[a, b] 去掉这些孔的横向范围后剩下的段。"""
    out, x = [], a
    for h in sorted(holes):
        if h[0] - x > 1e-3:
            out.append((x, h[0]))
        x = max(x, h[1])
    if b - x > 1e-3:
        out.append((x, b))
    return out


def reveal(g, x0, x1, z0, z1, y0, y1, mat, bottom=True, sides='lrud'):
    """洞口四壁，从 y0 到 y1，朝洞里。"""
    if 'l' in sides:
        g.quad((x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1), mat, n=(1, 0, 0), t=(.55, .55, .7, .7) if mat in PAL else None)
    if 'r' in sides:
        g.quad((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1), mat, n=(-1, 0, 0), t=(.55, .55, .7, .7) if mat in PAL else None)
    if 'u' in sides:
        g.quad((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), mat, n=(0, 0, -1))
    if bottom and 'd' in sides:
        g.quad((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), mat, n=(0, 0, 1))


def casing(g, x0, x1, z0, z1, w=.07, d=.022, mat='trimw', door=False, b=.006):
    """洞口周围的线脚。door：到地面，没有下边。"""
    with g.thin():
        if door:
            g.box(x0 - w, x0, -d, 0, z0, z1, mat, b, skip='bdu')
            g.box(x1, x1 + w, -d, 0, z0, z1, mat, b, skip='bdu')
            g.box(x0 - w - .012, x1 + w + .012, -d - .008, 0, z1, z1 + w, mat, b, skip='b')
        else:
            g.frame(x0 - w, x1 + w, z0 - w, z1 + w, -d, 0, w, mat, b, inner=False)


# ---------------------------------------------------------------- 窗
def pane(g, x0, x1, z0, z1, y, glass):
    """一块玻璃。磨砂的给上下渐变和两道斜光，不然是一块死灰。"""
    if glass != 'frost':
        g.quad((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), glass)
        return
    g.quad((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), 'frost', t=(.30, .30, 1, 1), r=1)
    w, h = x1 - x0, z1 - z0
    if w < .12 or h < .2:
        return
    k = min(h * .55, w * .8)
    for a, b in ((.14, .20), (.40, .07)):
        p, q = x0 + w * a, x0 + w * (a + b)
        zb, zt = z0 + h * .12, min(z0 + h * .12 + k, z1 - h * .10)
        d = min((zt - zb) * .5, x1 - q - .01)
        if d > .02:
            g.quad((p, y - .002, zb), (q, y - .002, zb), (q + d, y - .002, zt), (p + d, y - .002, zt), 'white', t=.9, r=1)


def window(g, x0, x1, z0, z1, T=.2, bays=2, trans=.6, mat='alum', sill='Honey', fy=.05, rev='trimw', frost=False, latch=True, case=None, sd=.12, w=.042, fine=True, two=True, outside=True):
    """推拉窗：每格两扇错开的窗扇，上面一排气窗。trans 是气窗高，0 就没有。"""
    fd = .095
    reveal(g, x0, x1, z0, z1, 0, fy, rev, bottom=False)
    if outside:
        reveal(g, x0, x1, z0, z1, fy + fd, T, 'grey1')
    g.frame(x0, x1, z0, z1, fy, fy + fd, w, mat, b=.004, outer=False)
    if sill:
        g.box(x0 - .05, x1 + .05, -sd, fy + .004, z0 - .035, z0 + .004, sill, b=.009, skip='b', grain='x')
    if case:
        casing(g, x0, x1, z0, z1, mat=case)
    zt = z1 - trans if trans else z1 - w
    if trans:
        g.box(x0 + w, x1 - w, fy - .006, fy + fd, zt - .028, zt + .028, mat, b=.004, skip='lrb')
    bw = (x1 - x0) / bays
    for i in range(1, bays):
        x = x0 + bw * i
        g.box(x - .03, x + .03, fy - .010, fy + fd, z0 + w, z1 - w, mat, b=.004, skip='udb', cut=dict(z=[zt]))
    glass = 'frost' if frost else 'Glass'
    for i in range(bays):
        a, b = x0 + bw * i + (w if i == 0 else .03), x0 + bw * (i + 1) - (w if i == bays - 1 else .03)
        m = (a + b) / 2
        lo, hi = z0 + w, (zt - .028 if trans else z1 - w)
        for k, (p, q) in enumerate(((a, m + .022), (m - .022, b))):
            y = fy + .014 + .030 * k
            g.frame(p, q, lo, hi, y, y + .026, .034, mat, b=.003)
            pane(g, p + .034, q - .034, lo + .034, hi - .034, y + .014, glass)
        if latch:
            zc = (lo + hi) / 2 - .1
            g.box(m - .012, m + .012, fy - .008, fy + .014, zc - .045, zc + .045, 'grey4', b=.004, skip='b')
            g.box(m - .006, m + .034, fy - .016, fy - .006, zc - .010, zc + .010, 'chrome', b=.003)
        if trans:
            for p, q in (((a, m - .012), (m + .012, b)) if two else ((a, b),)):
                g.frame(p, q, zt + .028, z1 - w, fy + .020, fy + .046, .028, mat, b=.003, outer=False)
                pane(g, p + .028, q - .028, zt + .056, z1 - w - .028, fy + .034, glass)
            if two:
                g.box(m - .013, m + .013, fy + .012, fy + .05, zt + .028, z1 - w, mat, b=.003, skip='udb')


def lights(g, x0, x1, z0, z1, n, y=.05, T=.2, mat='trimw', glass='frost', w=.035, d=.05, out=False):
    """固定的气窗、观察窗：外框加 n 格玻璃。"""
    g.frame(x0, x1, z0, z1, y, y + d, w, mat, b=.004, outer=False, back=True)
    reveal(g, x0, x1, z0, z1, 0, y, mat)
    if out:
        reveal(g, x0, x1, z0, z1, y + d, T, 'grey1')
    s = (x1 - x0 - w) / n
    for i in range(n):
        a, b = x0 + w + s * i, x0 + s * (i + 1)
        pane(g, a, b, z0 + w, z1 - w, y + .02, glass)
        if i:
            g.box(a - w, a, y + .004, y + d, z0 + w, z1 - w, mat, b=.004, skip='udb')


# ---------------------------------------------------------------- 门
def slide_leaf(g, x0, x1, h, y0, y1, hand, mat='Honey', trim='Birch', win=(1.12, 1.98), kick='alumd', both=True, z0=.012, name=None):
    """教室推拉门的一扇：木框、玻璃窗、踢脚板、凹把手。hand +1 把手在右。朝 -y 和 +y 两面都做。"""
    st = .085
    if win:
        a, b, zl, zh = x0 + st, x1 - st, *win
        for p, q, c, d in ((x0, a, z0, h), (b, x1, z0, h)):
            g.box(p, q, y0, y1, c, d, trim, b=.005, grain='z', skip='d', cut=dict(z=[.12]))
        for c, d, sk in ((h - .10, h, 'lr'), (zl - .07, zl, 'lr'), (z0, z0 + .09, 'lrd')):    # 横档伸进竖档一点，接缝不漏光
            g.box(a - .008, b + .008, y0 + .0016, y1 - .0016, c, d, trim, b=.004, skip=sk, grain='x')
        g.box(a, b, y0 + .008, y1 - .008, z0 + .09, zl - .07, mat, b=0, skip='lrud', grain='z')
        g.box(a, b, y0, y1, zh, h - .10, mat, b=0, skip='lru', grain='x') if h - .10 - zh > .01 else None
        m = (a + b) / 2
        g.box(m - .012, m + .012, y0 + .004, y1 - .004, zl, zh, trim, b=.003, skip='ud', grain='z')
        ym = (y0 + y1) / 2
        for p, q in ((a, m - .012), (m + .012, b)):
            pane(g, p, q, zl, zh, ym - .003, 'frost')
            if both:
                with g.at((p + q) / 2, ym + .003, 0, rz=180):
                    pane(g, (p - q) / 2, (q - p) / 2, zl, zh, 0, 'frost')
        for y, s in ((y0, -1),) + (((y1, 1),) if both else ()):
            g.box(a + .02, b - .02, min(y + s * -.006, y + s * .002), max(y + s * -.006, y + s * .002), z0 + .11, z0 + .32, kick, b=.002, skip='b' if s < 0 else 'f')
    hx = x1 - st / 2 if hand > 0 else x0 + st / 2
    for y, s in ((y0, -1),) + (((y1, 1),) if both else ()):
        with g.at(hx, y, 1.0, rz=0 if s < 0 else 180):
            g.panel(rrect(-.022, .022, -.085, .085, .02, 3), -.004, 0, 'steel', b=.002, back=False)
            g.panel(rrect(-.013, .013, -.072, .072, .012, 3), -.0064, -.0040, 'slate', b=0, back=False, side=False)


def slide_door(g, x0, x1, h, y, names=('A_DoorL', 'A_DoorR'), T=.2, mat='Honey', trim='Birch', travel=None, seconds=.7, cap='trimw', both=True, shut=False):
    """两扇对开的推拉门，挂在墙外皮外侧 y 处；自动打开，带自己的碰撞体。shut：一直关着的门，做成静态。"""
    m, d = (x0 + x1) / 2, .036
    if shut:
        with g.tag('推拉门'):
            slide_leaf(g, x0 - .02, m - .001, h + .024, y, y + d, 1, mat, trim, both=both)
            slide_leaf(g, m + .001, x1 + .02, h + .024, y, y + d, -1, mat, trim, both=both)
        g.box(x0 - .02, x1 + .02, y - .016, y + d + .012, -.004, .007, 'alumd', b=.002, skip='d')
        g.box(x0 - .1, x1 + .1, y - .012, y + d + .03, h + .03, h + .15, cap, b=.008, skip='f')
        g.solid(x0, x1, y - .02, y + d + .02, 0, h)
        return
    tr = travel or (x1 - x0) / 2 - .03
    for (a, b, hand, sg), nm in zip(((x0 - .02, m - .001, 1, -1), (m + .001, x1 + .02, -1, 1)), names):
        with g.tag('推拉门'), g.into(nm, ((a + b) / 2, y + d / 2, 0)):
            slide_leaf(g, a, b, h + .024, y, y + d, hand, mat, trim, both=both)
            for sx in (a + .15, b - .15):
                g.box(sx - .02, sx + .02, y + .006, y + d - .006, h + .020, h + .05, 'steel', b=.002, skip='d')
        c = 'C_' + nm[2:]
        g.colpivot[c] = g.world(((a + b) / 2, y + d / 2, 0))
        g.solid(a, b, y - .02, y + d + .02, 0, h, c)
        g.mover(nm, 'slide', (sg, 0, 0), round(tr, 3), seconds, 'near', c)
    # 吊轨盒
    g.box(x0 - (x1 - x0) / 2, x1 + (x1 - x0) / 2, y - .012, y + d + .03, h + .03, h + .15, cap, b=.008)
    g.box(x0 - .02, x1 + .02, y - .016, y + d + .012, -.004, .007, 'alumd', b=.002, skip='d')


def swing_leaf(g, w, h, d, sg, mat, trim, glass=None, both=True, z0=.01, handle='brass', panels=True):
    """平开门的一扇。铰链在 x=0，门往 sg 方向伸 w；朝 -y 的是屋里那面，板厚居中。"""
    x0, x1 = (0, w) if sg > 0 else (-w, 0)
    st = .10
    a, b = x0 + st, x1 - st
    g.box(x0, a, -d / 2, d / 2, z0, h, trim, b=.005, grain='z', cut=dict(z=[.12]))
    g.box(b, x1, -d / 2, d / 2, z0, h, trim, b=.005, grain='z', cut=dict(z=[.12]))
    rails = [(z0, .20), (.95, 1.07), (h - .13, h)]
    for c, e in rails:
        g.box(a - .008, b + .008, -d / 2 + .0016, d / 2 - .0016, c, e, trim, b=.005, skip='lr', grain='x')
    for (c, e), kind in (((.20, .95), 'p'), ((1.07, h - .13), 'g' if glass else 'p')):
        if kind == 'g':
            m = (a + b) / 2
            g.box(m - .012, m + .012, -d / 2 + .004, d / 2 - .004, c, e, trim, b=.003, skip='ud', grain='z')
            for p, q in ((a, m - .012), (m + .012, b)):
                pane(g, p, q, c, e, -.002, glass)
                if both:
                    with g.at((p + q) / 2, .002, 0, rz=180):
                        pane(g, (p - q) / 2, (q - p) / 2, c, e, 0, glass)
        else:
            g.box(a, b, -d / 2 + .012, d / 2 - .012, c, e, mat, b=0, skip='lrud', grain='z')
            for s in (-1, 1) if both else (-1,):
                y0, y1 = sorted((s * (d / 2 - .012), s * (d / 2 - .003)))
                g.box(a + .05, b - .05, y0, y1, c + .05, e - .05, mat, b=.008, skip='b' if s < 0 else 'f', grain='z')
    hx = (x1 - st / 2) if sg > 0 else (x0 + st / 2)
    for s in (-1, 1) if both else (-1,):
        with g.at(hx, s * d / 2, 1.0, rz=0 if s < 0 else 180):
            q = -sg if s < 0 else sg
            g.panel(rrect(-.022, .022, -.11, .11, .012, 2), -.006, 0, handle, b=.002, back=False)
            g.tube(fillet([(0, -.004, .03), (0, -.05, .03), (q * .11, -.05, .03)], .014, 2), .009, handle, n=6)
            g.panel(circle(.010, 8, 0, -.05), -.0085, -.006, 'slate', b=0, back=False, side=False)


# ---------------------------------------------------------------- 顶、灯
def ceiling(g, x0, x1, y0, y1, H, mat='Ceil', holes=(), tol=.035, cap=500, step=.2, roof=True, obj='Ceiling'):
    with g.into(obj), g.tag('天花'):
        g.patch((x0, y1, H), (1, 0, 0), (0, -1, 0), x1 - x0, y1 - y0, mat, [(a - x0, b - x0, y1 - d, y1 - c) for a, b, c, d in holes], tol, step, cap, uv0=(x0, 0), floor=.84)
        if roof:
            g.quad((x0 - .2, y0 - .2, H + .12), (x1 + .2, y0 - .2, H + .12), (x1 + .2, y1 + .2, H + .12), (x0 - .2, y1 + .2, H + .12), 'grey2')
    g.solid(x0 - .2, x1 + .2, y0 - .2, y1 + .2, H, H + .2, 'C_Ceiling')


def tube_light(g, x, y, H, L=1.25, rz=0, drop=.32, lamp=True, rng=5.0, color='#FFF6E4', obj='Ceiling'):
    """吊装的双管日光灯。"""
    with g.into(obj), g.tag('日光灯'), g.at(x, y, H - drop, rz=rz):
        with g.at(rz=90, rx=90):
            g.slab([(-.10, .0), (.10, .0), (.052, .062), (-.052, .062)], -L / 2, L / 2, 'white', b=.004)
        for q in (-1, 1):
            with g.at(-L / 2 + .02, q * .052, -.017, ry=90):
                g.lathe([(.0150, 0), (.0150, L - .04)], 'Lamp', n=8)
            for e in (-1, 1):
                g.box(e * (L / 2 - .012) - .014, e * (L / 2 - .012) + .014, q * .052 - .02, q * .052 + .02, -.036, .001, 'grey1', b=.004, skip='u')
        for q in (-.38, .38):
            with g.at(q * L, 0, 0):
                g.cyl(.006, .06, drop, 'grey3', n=6, b=0, top=False)
                with g.at(z=drop, rx=180):
                    g.lathe([(.0, .012), (.03, .012), (.034, 0)][::-1], 'white', n=10)
    if lamp:
        g.lamp((x, y, H - drop - .1), color, rng)


def panel_light(g, x, y, H, w=1.2, d=.3, lamp=True, rng=4.5, color='#FFF6E4', obj='Ceiling'):
    """嵌入式平板灯。"""
    with g.into(obj), g.tag('平板灯'), g.at(x, y, H):
        g.box(-w / 2 - .03, w / 2 + .03, -d / 2 - .03, d / 2 + .03, -.028, 0, 'white', b=.008, skip='u')
        g.quad((-w / 2, d / 2, -.0295), (w / 2, d / 2, -.0295), (w / 2, -d / 2, -.0295), (-w / 2, -d / 2, -.0295), 'Lamp', n=(0, 0, -1))
    if lamp:
        g.lamp((x, y, H - .1), color, rng)


def beam(g, x0, x1, y0, y1, H, d, mat='trimw', b=.015):
    with g.into('Ceiling'), g.tag('梁'), g.lit(.84):
        n = max(1, int(round(max(x1 - x0, y1 - y0) / (1.5 if g.q > .9 else 2.7))))
        ax = 'x' if x1 - x0 > y1 - y0 else 'y'
        lo, hi = (x0, x1) if ax == 'x' else (y0, y1)
        g.box(x0, x1, y0, y1, H - d, H, mat, b=b, skip='u' + ('lr' if ax == 'x' else 'fb'), cut={ax: [lo + (hi - lo) * i / n for i in range(1, n)]})


def panelm(g, a, b, z0, z1, mat='wainl'):
    """墙裙上的一圈细线脚。"""
    with g.tag('墙裙线脚'), g.thin():
        g.frame(a, b, z0, z1, -.010, .0, .022, mat, b=.004)


# ---------------------------------------------------------------- 窗帘
def curtain(g, xa, xb, z0, z1, y, mat='cloth:curtain', folds=6, tie=None, zt=1.15, amp=.038, band='cloth:curtaind', sway=.5, rows=None, both=True, narrow=.36, flare=.52, seg=None):
    """一片布帘，上边在 z1 下边在 z0，xa 到 xb。tie='l'/'r'：往哪边束起来。"""
    seg = seg or (4 if tie else 6)
    rows = rows or (9 if tie else 4)
    n = folds * seg + 1
    Z = sorted(set([z1, z1 - .06, zt + .10, zt, zt - .10, z0] + [z1 + (z0 - z1) * i / (rows - 2) for i in range(1, rows - 2)]), reverse=True) if tie else [z1 + (z0 - z1) * i / (rows - 1) for i in range(rows)]
    P, G, T = [], [], []
    ph = g.R.uniform(0, 6)
    W = xb - xa
    for z in Z:
        q = (z1 - z) / (z1 - z0)
        w = 1.0
        if tie:
            if z >= zt:
                u = (z1 - z) / (z1 - zt)
                w = 1 - (1 - narrow) * (u * u * (3 - 2 * u)) ** .8
            else:
                u = (zt - z) / (zt - z0)
                w = narrow + (flare - narrow) * math.sin(min(1, u * 1.2) * PI / 2)
        A = amp * (.55 + .6 * min(1, q * 2.5)) * (1.0 if not tie else .55 + .45 * w)
        row = []
        for j in range(n):
            u = j / (n - 1)
            x = (xa + u * W * w) if tie != 'r' else (xb - (1 - u) * W * w)
            f = 2 * PI * folds * u
            row.append((x + math.sin(f * 2) * W * w / folds * .05, y + A * math.cos(f + .25 * math.sin(q * 4 + ph)) + .010 * math.sin(q * 5 + u * 3 + ph), z))
            G.append(sway * q ** 1.4 * (1 if not tie else .5))
            T.append(.58 + .30 * math.cos(f + PI))
        P.append(row)
    with g.tag('窗帘'):
        g.surf(P[::-1], mat, both=both, thick=.0008, sway=np.array(G).reshape(len(Z), n)[::-1], t=np.array(T).reshape(len(Z), n)[::-1])
        if tie:
            cx = xa + W * narrow / 2 if tie == 'l' else xb - W * narrow / 2
            rx, ry = W * narrow / 2 + .012, amp * .85 + .012
            with g.at(cx, y, zt):
                ring = [(math.cos(t) * rx, math.sin(t) * ry, .012 * math.sin(t)) for t in np.linspace(0, 2 * PI, 13)[:-1]]
                P = [[(p[0] * k, p[1] * k, p[2] + z) for p in ring] for z, k in ((-.028, .97), (-.022, 1), (.022, 1), (.028, .97))]
                g.surf(P, band, closed=True)


def curtain_rail(g, x0, x1, y, z, mat='grey3', r=.011, brackets=3, rings=0):
    with g.tag('窗帘'):
        with g.at(x0, y, z, ry=90):
            g.lathe([(0, -.012), (.018, -.008), (.02, 0), (.012, .008), (r, .012), (r, x1 - x0 - .012), (.012, x1 - x0 - .008), (.02, x1 - x0), (.018, x1 - x0 + .008), (0, x1 - x0 + .012)], mat, n=8, t=.7)
        for i in range(brackets):
            x = x0 + .12 + (x1 - x0 - .24) * i / max(1, brackets - 1)
            g.box(x - .012, x + .012, y - .004, 0, z - .012, z + .004, mat, b=.003, skip='b')
            g.box(x - .018, x + .018, -.006, 0, z - .03, z + .03, mat, b=.003, skip='b')


# ---------------------------------------------------------------- 窗外
def backdrop(g, a, b, R=14.0, u0=0.0, z=1.6, obj='V_0_1', y0=.0, segs=6, tail=(0, 0), rows=(-22, -12, -4, 3, 10, 19, 32, 50, 68, 85), under=True):
    """窗外的天和城：沿墙拉直、两头收圆的筒面，地平线在眼睛高度。局部坐标，+y 是窗外。"""
    k = 1 / math.radians(VIEW_DEG)                                       # 一张图横着是多少弧度
    plan = []                                                           # (底点 x, 底点 y, 朝向角, 弧长)
    if tail[0]:                                                         # 左头再往屋后直着接一段
        plan.append((a, y0 - tail[0], PI, -R * (PI / 2) - tail[0]))
    for i in range(segs + 1):
        th = PI - PI / 2 * i / segs
        plan.append((a, y0, th, -R * (PI / 2) * (1 - i / segs)))
    nmid = max(1, int((b - a) / 9))
    for i in range(1, nmid + 1):
        plan.append((a + (b - a) * i / nmid, y0, PI / 2, (b - a) * i / nmid))
    for i in range(1, segs + 1):
        plan.append((b, y0, PI / 2 - PI / 2 * i / segs, (b - a) + R * (PI / 2) * i / segs))
    if tail[1]:
        plan.append((b, y0 - tail[1], 0, (b - a) + R * (PI / 2) + tail[1]))
    P, UV, N = [], [], []
    for e in rows:
        c, q = math.cos(math.radians(e)), math.sin(math.radians(e))
        for x, yb, th, s in plan:
            d = (math.cos(th), math.sin(th))
            P.append((x + d[0] * R * c, yb + d[1] * R * c, z + R * q))
            UV.append((u0 + s / R * k, view_v(e)))
            N.append((-d[0] * c, -d[1] * c, -q))
    m = len(plan)
    I = np.arange(len(P)).reshape(len(rows), m)
    with g.into(obj), g.tag('窗外远景'):
        g.emit(P, quads(I), 'View', N, UV=UV)
        if under:                                                       # 从楼上往下看：树冠接着铺到墙根（贴图来回折）
            c, q, n = math.cos(math.radians(rows[0])), math.sin(math.radians(rows[0])), 6
            P, UV = [], []
            for j in range(n + 1):
                k = max(.03, 1 - j / n)
                for x, yb, th, s in plan:
                    P.append((x + math.cos(th) * R * c * k, yb + math.sin(th) * R * c * k, z + R * q))
                    UV.append((u0 + s / R / math.radians(VIEW_DEG), view_v(rows[0] + (8.5 if j % 2 else 0))))
            g.emit(P, quads(np.arange(len(P)).reshape(n + 1, m)), 'View', [(0, 0, 1)] * len(P), UV=UV)


def sakura_out(g, items, obj='V_0_1', y0=.86):
    """窗外近处的花枝：[(x, y, z, 宽, 朝向rz, 卡名, 左右翻, 倾斜)]，局部坐标。"""
    with g.into(obj), g.tag('窗外花枝'):
        for x, y, z, w, rz, name, flip, tilt in items:
            h = w / 2
            with g.at(x, y, z, rz=rz, ry=tilt):
                P, UV, G = [], [], []
                for j in range(3):
                    for i in range(5):
                        u, v = i / 4, j / 2
                        P.append(((u - .5) * w, -.10 * w * math.sin(u * PI) * (.6 + .4 * v), (v - .5) * h))
                        UV.append((1 - u if flip else u, v))
                        G.append(.15 + .35 * (1 - u if flip else u))
                f = [(a, d, c) for a, c, d in quads(np.arange(15).reshape(3, 5))]
                g.leafpart(P, f, 'leaf:' + name, np.tile((0, -.12, .99), (15, 1)), UV, np.linspace(y0, 1, 15), G)


def crowns(g, items, obj='V_0_1', name='crown'):
    """窗下、院子里的树冠：两张卡交叉。[(x, y, z底, 宽, 高, 卡名)]"""
    with g.into(obj), g.tag('窗外树冠'):
        for x, y, z, w, h, nm in items:
            with g.at(x, y, z):
                for rz in ((-28, 32) if w > 1.5 else (0,)):
                    with g.at(rz=rz + g.R.uniform(-6, 6)):
                        P = [(q * w / 2, -.12 * w * (1 - abs(q)), v * h) for v in (0, 1) for q in (-1, 0, 1)]
                        g.leafpart(P, [(a, d, c) for a, c, d in quads(np.arange(6).reshape(2, 3))], 'leaf:' + nm, np.tile((0, -.12, .99), (6, 1)), [((q + 1) / 2, v) for v in (0, 1) for q in (-1, 0, 1)], [.86] * 3 + [1] * 3, [.05] * 3 + [.3] * 3)


# ---------------------------------------------------------------- 门廊
def porch(g, x0, x1, floor, H, depth=1.5, T=.2, mat='Wall', low='wainw', lowh=.95, deco=None, lamp=True, back=True, top='Ceil'):
    """正门门槛外的一小段走廊：地、三面墙、顶，走出去就换场景。世界坐标，门在 y=0，往 -y 去。"""
    y0, y1 = -T - depth, -T
    with g.tag('门廊'), g.into('V_0_2'):
        g.patch((x0, y0, 0), (1, 0, 0), (0, 1, 0), x1 - x0, depth, floor, tol=.05, step=.12, cap=160, uv0=(x0, y0))
        with side(g, 'S', y0) as w:
            wall(g, *w.r(x0, x1), H, mat=mat, low=low, lowh=lowh, outer=None, ext=(False, False), cap=140, tol=.05)
            if deco:
                deco(g, w)
        with side(g, 'W', x0) as w:
            wall(g, *w.r(y0, y1), H, mat=mat, low=low, lowh=lowh, outer=None, ext=(False, False), cap=80, tol=.05)
        with side(g, 'E', x1) as w:
            wall(g, *w.r(y0, y1), H, mat=mat, low=low, lowh=lowh, outer=None, ext=(False, False), cap=80, tol=.05)
        g.patch((x0, y1, H), (1, 0, 0), (0, -1, 0), x1 - x0, depth, top, tol=.06, step=.25, cap=80)
        g.quad((x0, y0, H + .1), (x1, y0, H + .1), (x1, y1, H + .1), (x0, y1, H + .1), 'grey2')
        panel_light(g, (x0 + x1) / 2, (y0 + y1) / 2, H, 1.0, .3, lamp=lamp, rng=3.0, obj=g.cur)
    g.solid(x0 - .2, x1 + .2, y0 - .2, 0, -.3, 0)


def threshold(g, x0, x1, T=.2, h=None, floor='alumd', jamb='trimw', H=2.2):
    """门洞：两侧和上口的门套，地上的门槛条。世界朝向按南墙的局部坐标（屋里在 -y）。"""
    reveal(g, x0, x1, 0, H, 0, T, jamb, bottom=False)
    g.quad((x0, 0, 0), (x1, 0, 0), (x1, T, 0), (x0, T, 0), floor, n=(0, 0, 1))
    g.solid(x0, x1, 0, T, -.3, 0)
