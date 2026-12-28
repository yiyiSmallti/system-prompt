"""正楼一楼图书馆：24×16 米，挑高 7 米，二层回廊绕三面，旋梯绕着书塔上去。原点是南墙正门，北墙五扇石拱窗。"""
from furn2 import *

X0, X1, Y0, Y1, H = -12.0, 12.0, 0.0, 16.0, 7.0
GZ, GT, GX, GY = 3.4, .25, 9.3, 2.9                                      # 回廊：面高、板厚、内沿的 x 和 y
WIN, HW, SILL, SPR, TN = (-7.2, -3.6, 0, 3.6, 7.2), 1.15, 1.0, 4.65, .35  # 拱窗：中心、半宽、窗台、起拱、墙厚
C, RI, RO, NS = (6.6, 10.6), 1.0, 2.35, 22                               # 旋梯：圆心、内外半径、级数
DA, RS = 270 / NS, GZ / NS
LY0, LY1 = C[1] - RO, C[1] - RI                                          # 平台的 y 范围
COLS_Y = (6.2, 9.95, 12.7)
TABLES = ((-2.75, 5.2), (-2.75, 8.2), (-2.75, 11.2), (2.75, 5.2), (2.75, 8.2))
WROWS = ((11.9, 'call2', 'call3'), (10.0, 'call5', 'call4'), (8.1, 'call1', 'call0'), (6.2, 'call7', 'call6'), (4.3, 'call9', 'call10'))
SUN = (-.38, .60, .70)
CAMS = [('进门', (0, .9, 1.6), (.4, 9.5, 2.35), 78), ('大厅和旋梯', (-1.0, 6.7, 1.6), (6.2, 11.0, 2.3), 74), ('Claude 的窗边', (-5.4, 13.2, 1.6), (-7.5, 16.0, 1.15), 72), ('书架之间', (-10.6, 9.05, 1.6), (-4.0, 9.05, 1.5), 66),
        ('借阅台', (.55, 1.7, 1.6), (4.2, 1.3, 1.1), 74), ('回廊俯瞰', (-8.7, 2.2, 5.0), (3.4, 10.4, 1.3), 76), ('旋梯上', (8.0, 9.35, 1.75), (7.4, 13.0, 2.7), 82), ('沙发角', (8.0, 12.7, 1.6), (11.0, 15.2, 1.0), 76),
        ('卡片柜', (-2.3, 3.4, 1.6), (-5.3, .1, 1.15), 70), ('窗前往回看', (.6, 14.6, 1.6), (-.6, 2.0, 3.0), 78), ('二楼读书会', (-2.9, 1.9, 5.0), (2.6, .3, 4.5), 74), ('窗边长椅', (-1.2, 12.9, 1.6), (-4.6, 16.0, 1.6), 74)]
TOP = (0, 8.0)
WIDE = 30
BEST = (0, 1, 2, 3, 5, 7, 9, 10)
DUSK = (0, 5)


def build(g):
    g.q, g.bq = .72, 1.95                                               # 东西多，圆的少分几段，书多几本一组
    shell(g)
    gallery(g)
    spiral(g)
    hall(g)
    stacks(g)
    south(g)
    north(g)
    nook(g)
    upstairs(g)
    layout(g)


# ---------------------------------------------------------------- 扫线脚
def sweep(g, fr, sec, mat, t=None, r=None):
    """沿路径扫一条线脚。fr=[(点, 往外的方向, 往深的方向)]；sec=[(往外, 往深)] 或每点一份；每一段面朝 (d深, -d外)。"""
    P, O, D = (np.array([f[i] for f in fr], float) for i in range(3))
    S = np.asarray(sec, float)
    S = np.broadcast_to(S, (len(P), *S.shape[-2:]))
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P if np.ptp(P, 0).max() > 0 else P + S[:, 0, :1] * O + S[:, 0, 1:] * D, axis=0), axis=1))])
    c = 0.0
    for k in range(S.shape[1] - 1):
        a, b = S[:, k], S[:, k + 1]
        d = unit(b - a)
        V = np.stack([P + a[:, :1] * O + a[:, 1:] * D, P + b[:, :1] * O + b[:, 1:] * D], 1).reshape(-1, 3)
        N = np.repeat(d[:, 1:] * O - d[:, :1] * D, 2, 0)
        w = np.linalg.norm(b - a, axis=1)
        UV = np.stack([np.repeat(L, 2), np.stack([np.full(len(P), c), c + w], 1).ravel()], -1)
        c += float(w.mean())
        g.emit(V, quads(np.arange(len(V)).reshape(-1, 2)), mat, N, **(dict(t=t if t is not None else .62 + .2 * unit(N)[:, 2] - .12 * unit(N)[:, 1]) if pal(mat) else dict(UV=UV)), r=r)


def arch_path(cx, n=10):
    a = np.linspace(PI, 0, n + 1)
    p = [(cx - HW, SILL, -1, 0)] + [(cx + math.cos(t) * HW, SPR + math.sin(t) * HW, math.cos(t), math.sin(t)) for t in a] + [(cx + HW, SILL, 1, 0)]
    return [((x, 0, z), (nx, 0, nz), (0, 1, 0)) for x, z, nx, nz in p]


def arch_window(g, cx):
    """一扇石拱窗：补上方洞的两个上角，石券、拱心石、窗棂、扇形气窗。"""
    fy, n = .17, 10
    fr = arch_path(cx, n)
    with g.tag('拱窗'):
        for s in (0, 1):
            h = fr[1:n // 2 + 2] if s == 0 else fr[n // 2 + 1:n + 2]
            q = (cx + (-HW if s == 0 else HW), SPR + HW)
            P = [(q[0], q[1])] + [(f[0][0], f[0][2]) for f in h]
            tri = [(0, i, i + 1) for i in range(1, len(h))]
            g.emit([(x, 0, z) for x, z in P], tri, 'Wall', [(0, -1, 0)] * len(P), UV=P, r=.98)
            g.emit([(x, TN, z) for x, z in P], tri, 'grey2', [(0, 1, 0)] * len(P))
        sweep(g, fr, [(0, fy), (0, -.055), (.045, -.085), (.155, -.085), (.195, -.045), (.195, 0)], 'Stone')
        sweep(g, fr, [(0, TN), (0, fy + .08)], 'stone1')
        g.panel([(cx - .085, SPR + HW - .03), (cx + .085, SPR + HW - .03), (cx + .140, SPR + HW + .27), (cx - .140, SPR + HW + .27)], -.125, 0, 'Stone', b=.012, back=False)
        g.box(cx - HW - .22, cx + HW + .22, -.17, fy + .004, SILL - .075, SILL + .004, 'Stone', b=.014, skip='b')
        # 窗棂
        m = 'Walnut'
        sweep(g, fr, [(-.055, fy + .075), (-.055, fy), (0, fy)], m)
        for x in (-HW / 3, HW / 3):
            g.box(cx + x - .022, cx + x + .022, fy + .008, fy + .07, SILL, SPR, m, b=.004, skip='udb', grain='z')
        for z, w in ((SILL + .03, .06), (2.18, .034), (3.40, .034), (SPR, .075)):
            g.box(cx - HW + .02, cx + HW - .02, fy + (.0 if w > .05 else .014), fy + .066, z - w / 2, z + w / 2, m, b=.004, skip='lrb', grain='x')
        ring = [((cx + math.cos(t) * .44, 0, SPR + math.sin(t) * .44), (math.cos(t), 0, math.sin(t)), (0, 1, 0)) for t in np.linspace(PI, 0, 9)]
        sweep(g, ring, [(-.018, fy + .06), (-.018, fy + .014), (.018, fy + .014), (.018, fy + .06)], m)
        for a in (-60, -20, 20, 60):
            with g.at(cx, 0, SPR, ry=a):
                g.box(-.016, .016, fy + .016, fy + .06, .455, HW - .04, m, b=.003, skip='udb', grain='z')
        y = fy + .042
        g.quad((cx - HW, y, SILL), (cx + HW, y, SILL), (cx + HW, y, SPR), (cx - HW, y, SPR), 'Glass')
        P = [(cx, y, SPR)] + [(f[0][0], y, f[0][2]) for f in fr[1:-1]]
        g.emit(P, [(0, i, i + 1) for i in range(1, n + 1)], 'Glass', [(0, -1, 0)] * len(P))


# ---------------------------------------------------------------- 外壳
def shell(g):
    with g.tag('地面'):
        for a, b in ((X0, -5), (-5, 4.4), (4.4, X1)):
            g.patch((a, 0, 0), (1, 0, 0), (0, 1, 0), b - a, 16, 'FloorLib', tol=.055, step=.16, cap=560, uv0=(a, 0))
    g.solid(X0 - .3, X1 + .3, Y0 - .2, Y1 + .4, -.3, 0)
    zs = GZ - GT
    kw = dict(low='Walnut', lowh=.94, skirt='Walnut', sh=.15, rail='Walnut', tol=.055, step=.16)
    up = dict(skirt='Walnut', sh=.15, tol=.055, step=.16)
    with g.tag('墙'):
        with side(g, 'N', Y1) as w:
            wall(g, -GX, GX, H, holes=[(c - HW, c + HW, SILL, SPR + HW) for c in WIN], T=TN, cap=480, ext=(False, False), **kw)
            for r, e in (((X0, -GX), (True, False)), ((GX, X1), (False, True))):   # 回廊板上下分开做，遮蔽才不会从板子里渗出来
                wall(g, *r, zs, T=TN, cap=80, ext=e, **kw)
                wall(g, *r, H, z0=GZ, T=TN, cap=70, ext=e, **up)
            for c in WIN:
                arch_window(g, c)
            with g.tag('壁柱'):
                for x in (-9.0, -5.4, -1.8, 1.8, 5.4, 9.0):
                    g.box(x - .29, x + .29, -.17, 0, 0, .94, 'Stone', b=.014, skip='bd')
                    g.box(x - .235, x + .235, -.125, 0, .94, 6.02, 'Stone', b=.012, skip='bdu', cut=dict(z=[2.4, 4.2]))
                    g.box(x - .27, x + .27, -.155, 0, 6.02, 6.10, 'Stone', b=.012, skip='b')
                    g.box(x - .31, x + .31, -.20, 0, 6.10, 6.24, 'Stone', b=.018, skip='b')
                    g.solid(x - .29, x + .29, -.17, 0, 0, H)
                g.box(X0, X1, -.11, 0, 6.24, 6.46, 'Stone', b=.010, skip='blr', cut=dict(x=[-9, -5.4, -1.8, 1.8, 5.4, 9]))
                g.box(X0, X1, -.19, 0, 6.46, 6.56, 'Stone', b=.020, skip='blr', cut=dict(x=[-9, -5.4, -1.8, 1.8, 5.4, 9]))
        with side(g, 'S', Y0) as w:
            wall(g, *w.r(X0, X1), zs, holes=[(*w.r(-1.0, 1.0), 0, 2.35)], cap=300, **kw)
            wall(g, *w.r(X0, X1), H, z0=GZ, cap=240, **up)
            threshold(g, *w.r(-1.0, 1.0), H=2.35)
            casing(g, *w.r(-1.0, 1.0), 0, 2.35, w=.12, d=.036, mat='Walnut', door=True)
            g.box(w.x(0) - 1.22, w.x(0) + 1.22, -.070, 0, 2.47, 2.55, 'Walnut', b=.012, skip='b', grain='x')
            doors(g, w)
            switch(g, w.x(1.34), n=3)
        for k, x in (('E', X1), ('W', X0)):
            with side(g, k, x) as w:
                wall(g, *w.r(Y0, Y1), zs, cap=220, **kw)
                wall(g, *w.r(Y0, Y1), H, z0=GZ, cap=180, **up)
    ceiling(g, X0, X1, Y0, Y1, H, cap=220, tol=.075, step=.36)
    for x in (-9.0, -5.4, -1.8, 1.8, 5.4, 9.0):
        beam(g, x - .13, x + .13, 0, 16, H, .32, mat='Walnut')
    for y in (4.0, 8.0, 12.0):
        beam(g, X0, X1, y - .08, y + .08, H, .18, mat='Walnut')
    with g.into('Ceiling'), g.tag('顶角线'), g.lit(.84):
        for k, pos, a, b in (('S', Y0, X0, X1), ('E', X1, Y0, Y1), ('W', X0, Y0, Y1), ('N', Y1, X0, X1)):
            with side(g, k, pos) as w:
                r = w.r(a, b)
                L = r[1] - r[0]
                g.box(*r, -.14, 0, H - .12, H, 'Walnut', b=.02, skip='ublr', grain='x', cut=dict(x=[r[0] + L * i / 4 for i in range(1, 4)]))
                g.box(*r, -.08, 0, H - .24, H - .12, 'Walnut', b=.02, skip='ublr', grain='x', cut=dict(x=[r[0] + L * i / 4 for i in range(1, 4)]))
    ringlamp(g, 0, 5.6, 4.7, H, r=1.05, rng=9.5)
    ringlamp(g, 0, 11.2, 4.7, H, r=1.05, rng=9.5)
    with side(g, 'N', Y1) as w:
        backdrop(g, -6, 6, R=24, u0=.70, z=2.4, under=False)
        garden(g, -6, 6, y=TN, depth=19, path=(4.4, 6.6), trees=[(-10.2, 3.4, 4.6, 6.8), (-5.2, 9.4, 5.0, 7.0), (-1.4, 3.8, 4.6, 6.6), (3.2, 10.0, 5.2, 7.2), (6.0, 3.6, 4.6, 6.8), (11.5, 8.8, 5.2, 7.2), (-14, 9.5, 5.2, 7.0)])
        sakura_out(g, [(-7.7, 1.7, 4.85, 4.6, 5, 'sakura1', False, 4), (2.6, 1.9, 5.0, 4.6, -5, 'sakura2', True, -5), (8.0, 1.8, 4.9, 4.2, 4, 'sakura1', True, 4)])
    porch(g, -2.2, 2.2, 'FloorHall', 2.95, deco=outside)


def doors(g, w):
    a, b = w.r(-1.0, 1.0)
    HD, y = 2.35, .10
    with g.tag('双开门'):
        for x, sg, nm in ((a + .012, 1, 'A_DoorL'), (b - .012, -1, 'A_DoorR')):
            with g.into(nm, (x, y, 0)), g.at(x, y, 0):
                swing_leaf(g, (b - a) / 2 - .016, HD - .012, .050, sg, 'Walnut', 'Walnut', 'frost', handle='brass')
            c = 'C_' + nm[2:]
            g.colpivot[c] = g.world((x, y, 0))
            p, q = sorted((x, x + sg * ((b - a) / 2 - .016)))
            g.solid(p, q, y - .04, y + .04, 0, HD, c)
            g.mover(nm, 'turn', (0, 0, 1), -100 * sg, .8, 'near', c)


def outside(g, w):
    with g.thin():
        a, b = w.r(-1.9, 1.9)
        g.frame(a, b, .95, 2.55, -.03, 0, .05, 'alum', b=.004)
        g.quad((a + .05, -.006, 1.0), (b - .05, -.006, 1.0), (b - .05, -.006, 2.5), (a + .05, -.006, 2.5), 'View', uv=((.40, .30), (.68, .30), (.68, .70), (.40, .70)))
        g.box((a + b) / 2 - .025, (a + b) / 2 + .025, -.030, -.004, 1.0, 2.5, 'alum', b=.004, skip='bud')
        g.box(a - .05, b + .05, -.10, 0, .915, .955, 'Honey', b=.007, skip='b', grain='x')


# ---------------------------------------------------------------- 回廊
def lip(g, L):
    """回廊的外沿：木线脚，沿 x 从 0 到 L，面朝 -y。"""
    c = dict(x=[L * i / max(2, round(L / 1.6)) for i in range(1, max(2, round(L / 1.6)))])
    g.box(0, L, -.055, .02, GZ - GT - .05, GZ + .012, 'Walnut', b=.010, skip='blr', grain='x', cut=c)
    g.box(0, L, -.085, -.05, GZ - .085, GZ - .020, 'Walnut', b=.012, skip='blr', grain='x')
    g.box(0, L, -.075, -.05, GZ - GT - .02, GZ - GT + .020, 'Walnut', b=.010, skip='blr', grain='x')
    z = GZ - GT
    g.quad((L, .02, z - .05), (0, .02, z - .05), (0, .02, z + .002), (L, .02, z + .002), 'Walnut')      # 站在回廊底下看得见的内侧


def gallery(g):
    zs = GZ - GT
    with g.into('V_1_0'), g.tag('回廊'):
        for a, b, c, d, cap in ((X0, -GX, 0, 16, 230), (-GX, GX, 0, GY, 260), (GX, X1, 0, 16, 230), (C[0], GX, LY0, LY1, 50)):
            g.patch((a, c, GZ), (1, 0, 0), (0, 1, 0), b - a, d - c, 'FloorLib', tol=.055, step=.16, cap=cap, uv0=(a, c))
            g.patch((a, d, zs), (1, 0, 0), (0, -1, 0), b - a, d - c, 'cream', tol=.06, step=.18, cap=cap // 2, uv0=(a, c), floor=.76, t=.8)
            g.solid(a, b, c, d, zs, GZ)
        g.quad((C[0], LY0, zs), (C[0], LY1, zs), (C[0], LY1, GZ), (C[0], LY0, GZ), 'Walnut', n=(-1, 0, 0), uv=((0, 0), (1.3, 0), (1.3, .25), (0, .25)))
        for x, y, rz, L in ((-GX, GY, 90, 16 - GY), (GX, 16, -90, 16 - LY1), (GX, LY0, -90, LY0 - GY), (GX, GY, 180, 2 * GX), (C[0], LY0, 0, GX - C[0]), (GX, LY1, 180, GX - C[0])):
            with g.at(x, y, 0, rz=rz):
                lip(g, L)
        for y in (2.62, *COLS_Y):
            for s in (-1, 1):
                a, b = sorted((s * X1, s * (GX + .02)))
                g.box(a, b, y - .08, y + .08, zs - .11, zs, 'Walnut', b=.012, skip='ulr', grain='x')
        for x in (-5.8, -2.2, 2.2, 5.8):
            g.box(x - .08, x + .08, 0, GY - .02, zs - .11, zs, 'Walnut', b=.012, skip='ufb', grain='y')
        e = .07
        for x, y, rz, L, ends in ((-GX - e, GY - e, 90, 15.97 - GY + e, (True, True)), (-GX - e, GY - e, 0, 2 * (GX + e), (False, False)), (GX + e, GY - e, 90, LY0 - GY + 2 * e, (True, True)),
                                  (C[0] + .02, LY0 + e, 0, GX - C[0] + e - .02, (True, False)), (C[0] + .02, LY1 - e, 0, GX - C[0] + e - .02, (True, True)), (GX + e, LY1 - e, 90, 15.97 - LY1 + e, (False, True))):
            with g.at(x, y, GZ, rz=rz):
                railing(g, L, ends=ends)
        for x, y, on in ((-10.7, 4.4, 1), (-10.7, 8.2, 0), (-10.7, 12.0, 1), (-7.6, 1.45, 0), (-4.0, 1.45, 1), (.0, 1.45, 1), (4.0, 1.45, 1), (7.6, 1.45, 0), (10.7, 5.6, 1), (10.6, 14.2, 1)):
            panel_light(g, x, y, zs, .95, .26, lamp=bool(on), rng=4.2, obj='V_1_0')
    for x in (-9.58, -5.8, -2.2, 2.2, 5.8, 9.58):
        with g.at(x, 2.62):
            column(g, zs, n=12)
    for y in COLS_Y:
        for x in (-9.58, 9.58):
            with g.at(x, y):
                column(g, zs, n=12)


# ---------------------------------------------------------------- 旋梯和书塔
def hz(a):
    """角度 a 处踏步前沿连线的高。"""
    return min(a / DA * RS + RS, GZ)


def spiral(g):
    def pol(r, a, z=0):
        return (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), z)

    def fr(a):
        return ((0, 0, 0), pol(1, a), (0, 0, 1))
    K = 15                                                              # 第几级以后底下是空的
    with g.at(*C), g.into('V_1_0'):
        tower(g)
        with g.tag('旋梯'):
            ri = RI - .03
            for i in range(NS):
                z = (i + 1) * RS
                with g.at(rz=i * DA):
                    p = g.slab([(ri, -.030), (RO, -.030), pol(RO, DA / 2)[:2], pol(RO, DA)[:2], pol(ri, DA)[:2]], z - .040, z, 'Walnut', b=.008, bot=False, grain='x')
                    T = p['V'][p['F']]                                 # 两头埋在书塔和外侧梁里，不要
                    d, nz = np.hypot(T[..., 0] - C[0], T[..., 1] - C[1]), unit(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]))[:, 2]
                    p['F'] = p['F'][(abs(nz) > .5) | ((d.min(1) < RO - .03) & (d.max(1) > ri + .03))]
                    g.quad((ri, 0, z - RS), (RO, 0, z - RS), (RO, 0, z - .040), (ri, 0, z - .040), 'ivory', n=(0, -1, 0))
            A = [i * DA for i in range(NS + 1)]
            B = A[K:]
            V = [pol(r, a, a / DA * RS - .18) for a in B for r in (RI - .05, RO)]
            g.emit(V, quads(np.arange(len(V)).reshape(-1, 2)), 'cream', [(0, 0, -1)] * len(V), t=.85)
            fo = [fr(a) for a in A]
            sweep(g, fo, [[(RO + .045, max(0, a / DA * RS - .20)), (RO + .045, hz(a) + .035), (RO, hz(a) + .035), (RO, max(0, a / DA * RS - .20)), (RO + .045, max(0, a / DA * RS - .20))] for a in A], 'Walnut')
            # 扶手、栏杆
            rr = RO - .07
            hand = [pol(rr, a, (a / DA * RS + RS) + .90) for a in A[:-1]] + [pol(rr, 270, GZ + .99)]
            g.tube([pol(rr, -3, RS + .87)] + hand, .029, 'Walnut', n=7, grain=None)
            for i in range(NS):
                for f in (.25, .75):
                    a = (i + f) * DA
                    with g.at(*pol(rr, a), rz=a):
                        g.box(-.008, .008, -.008, .008, (i + 1) * RS, a / DA * RS + RS + .89, 'noir', b=0, skip='ud')
            with g.at(*pol(rr, -2.0), rz=-2):
                g.box(-.058, .058, -.058, .058, 0, 1.12, 'Walnut', b=.008, skip='d', grain='z')
                g.box(-.072, .072, -.072, .072, 1.12, 1.145, 'Walnut', b=.008, grain='x')
                with g.at(z=1.145):
                    g.lathe([(.030, 0), (.026, .012), (.050, .045), (.050, .065), (.028, .095), (0, .10)], 'brass', n=10)
        # 外圈下面：跟着台阶长高的小书格
        with g.tag('旋梯书格'):
            yf, fw = RO * math.cos(math.radians(DA / 2)), 2 * RO * math.sin(math.radians(DA / 2))
            for i in range(1, K):
                zt = i * RS - .19
                with g.at(rz=(i + .5) * DA + 90):
                    n = int((zt - .14) / .36)
                    zn = .10 + n * .36
                    a, b = -fw / 2, fw / 2
                    if n:
                        g.quad((a, -yf, 0), (b, -yf, 0), (b, -yf, .10), (a, -yf, .10), 'Walnut', uv=((0, 0), (fw, 0), (fw, .1), (0, .1)))
                        g.quad((a, -yf + .20, .10), (b, -yf + .20, .10), (b, -yf + .20, zn), (a, -yf + .20, zn), 'brownd', t=.35)
                        for j in range(n + 1):
                            z = .10 + j * .36
                            if j < n:
                                g.quad((a, -yf, z), (b, -yf, z), (b, -yf + .20, z), (a, -yf + .20, z), 'Walnut', n=(0, 0, 1), uv=((0, 0), (fw, 0), (fw, .2), (0, .2)))
                                g.bookrow(a + .014, b - .015, -yf + .025, z, rows=(0, 1, 2, 3), h=(.20, .29), depth=.15, group=(4, 8), maxh=.32, gap=.12)
                            if j:
                                g.box(a, b, -yf, -yf + .20, z - .022, z - (.0005 if j == n else 0), 'Walnut', b=0, skip='lrub', grain='x')
                    else:
                        zn = 0
                    g.emit([(a, -yf, zn), (b, -yf, zn), (b, -yf, zt + RS + .01), (a, -yf, max(zt, zn) + .01)], [(0, 1, 2), (0, 2, 3)], 'Walnut', [(0, -1, 0)] * 4, UV=[(a, zn), (b, zn), (b, zt + RS), (a, zt)])
                    if i > 1:
                        g.box(a - .016, a + .016, -yf - .012, -yf + .19, 0, max(.05, zt + .02), 'Walnut', b=0, skip='udb', grain='z')
            zt = K * RS - .18
            with g.at(rz=K * DA), g.at(rz=180):
                g.box(-RO, -RI + .04, -.035, 0, 0, zt, 'Walnut', b=.004, skip='udr', grain='z')
                g.frame(-RO + .06, -RI - .02, .16, zt - .10, -.055, -.034, .06, 'Walnut', b=.007)
                g.art('tower', -(RO + RI) / 2 + .02, 1.52, -.0375, w=.92)
                g.frame(-(RO + RI) / 2 + .02 - .475, -(RO + RI) / 2 + .02 + .475, 1.52 - .168, 1.52 + .168, -.046, -.034, .018, 'brass', b=.003)
        # 碰撞：台阶当坡走，扶手挡住外圈，书塔是实的
        def wedge(r0, r1, a0, a1, z0, z1, t0, t1):
            g.hull([pol(r0, a0)[:2], pol(r1, a0)[:2], pol(r1, a1)[:2], pol(r0, a1)[:2]], [z0, z0, z1, z1], [t0, t0, t1, t1])
        wedge(.90, RO, -DA, 0, -.3, -.3, 0, RS)
        for i in range(NS):
            a0, a1 = i * DA, (i + 1) * DA
            z0 = -.3 if i < K else i * RS - .20
            wedge(.90, RO + .04, a0, a1, z0, z0, hz(a0), hz(a1))
            wedge(RO - .13, RO + .05, a0, a1, z0, z0, hz(a0) + 1.1, hz(a1) + 1.1)
        g.hull([pol(.975, 30 * k)[:2] for k in range(12)], 0, 5.7)


def tower(g):
    """十二面的书塔，从地面一直到二楼头顶。"""
    TR, N, DZ, LV = .92, 12, .40, 13
    rv, fw, top = TR / math.cos(PI / N), 2 * TR * math.tan(PI / N), .12 + LV * DZ
    with g.tag('书塔'):
        g.lathe([(rv + .012, 0), (rv + .012, .10)], 'Walnut', n=N, smooth=10)
        g.lathe([(.76, .1), (.76, top)], 'brownd', n=N, smooth=10, t=.3)
        for j in range(LV + 1):
            z = .12 + j * DZ
            g.lathe([(.74, z - .026), (rv, z - .026), (rv, z), (.74, z)], 'Walnut', n=N, smooth=10)
        for k in range(N):
            with g.at(rz=360 / N * k):
                g.box(rv - .160, rv + .008, -.018, .018, .10, top, 'Walnut', b=0, skip='udl', grain='z')
            with g.at(rz=360 / N * (k + .5) + 90):
                th = 360 / N * k
                for j in range(LV):
                    if th < 170 and .12 + (j + 1) * DZ < th / DA * RS:
                        continue
                    g.bookrow(-fw / 2 + .013, fw / 2 - .014, -TR + .022, .12 + j * DZ, rows=((0, 1, 2, 3), (1, 3), (0, 2))[(j + k) % 3], h=(.21, .33), depth=.14, group=(4, 8), gap=.10, maxh=.345, loose=.05)
        g.lathe([(rv - .02, top), (rv + .035, top + .03), (rv + .045, top + .09), (rv + .10, top + .14), (rv + .10, top + .18), (0, top + .18)], 'Walnut', n=N, smooth=10)
        with g.at(0, 0, top + .18, rz=200):
            globe(g, r=.32, h=.215)


# ---------------------------------------------------------------- 大厅
def pages(g, name, x, y, rz=0, w=.42, cover='brownd'):
    """摊开的书：两页微微拱起，印着字。"""
    pw, ph = g.size(name)
    h = ph * w / pw
    with g.at(x, y, 0, rz=rz):
        g.box(-w / 2 - .008, w / 2 + .008, -h / 2 - .006, h / 2 + .006, 0, .006, cover, b=.002, skip='d')
        for s in (0, 1):
            us = np.linspace(0, .5, 5) + .5 * s
            zf = lambda u: .009 + .020 * math.sin(min(1.0, abs(u - .5) * 3.2) * PI / 2) * (1 - abs(u - .5) * 1.5)
            P = [[((u - .5) * w, (v - .5) * h, zf(u)) for u in us] for v in (0, 1)]
            g.surf(P, 'print:' + name, UV=[(u, v) for v in (0, 1) for u in us])


def hall(g):
    with g.tag('地毯'):
        n, y0 = 8, .80
        g.box(-.82, .82, y0 - .02, y0 + 1.6 * n + .02, 0, .004, 'carpetd', b=.0015, skip='d', cut=dict(y=[y0 + 1.6 * i for i in range(1, n)]))
        for i in range(n):
            g.quad((-.80, y0 + 1.6 * i, .0056), (.80, y0 + 1.6 * i, .0056), (.80, y0 + 1.6 * i + 1.6, .0056), (-.80, y0 + 1.6 * i + 1.6, .0056), 'print:runner')
    skip = {(0, 1, 2), (1, 0, 0), (3, 1, 1), (4, 0, 2), (2, 0, 1), (2, 1, 0), (3, 0, 0), (1, 1, 1), (4, 1, 1), (0, 0, 0)}
    k = 0
    for t, (cx, cy) in enumerate(TABLES):
        with g.at(cx, cy):
            readtable(g, 2.9, 1.12)
            with g.at(z=.7405):
                for x in (-.74, .74):
                    with g.at(x, 0, 0):
                        banker(g)
                with g.tag('桌上的书'):
                    tabletop(g, t)
            g.lamp((0, 0, 1.2), '#FFF0C4', 2.8)
            for s in (0, 1):                                            # 0 南边，1 北边
                for j, x in enumerate((-.96, 0, .96)):
                    if (t, s, j) in skip:
                        continue
                    out = (.76, .72, 1.02, .74, .80)[(t * 3 + s * 2 + j) % 5]
                    with g.at(x, out * (1 if s else -1), 0, rz=(0 if s else 180) + ((-4, 3, 16, -2, 6)[(t + s * 2 + j) % 5])):
                        wood_chair(g, lo=True)
                        k += 1
                        g.spot(f'seat_{k}', 'sit', '阅览座位', (0, 0, .44), (0, -1, 0))


def tabletop(g, t):
    R = g.R
    if t == 0:
        pages(g, 'open1', -.30, -.32, 4)
        with g.at(.20, .10, 0, rz=22):
            g.bookstack(4, rows=(1, 2, 3))
        with g.at(1.10, -.30, 0, rz=-8):
            g.bookstack(2, rows=(1, 3))
        with g.at(-1.12, .28, 0, rz=170):
            papers(g, 3, None)
        with g.at(.86, .34, 0):
            mug(g, 'white', drink='tan')
    elif t == 1:
        with g.at(.05, -.26, 0, rz=184):
            laptop(g)
        with g.at(-.42, .06, 0, rz=-14):
            g.bookstack(5, rows=(1, 2, 3))
        pages(g, 'open1', 1.04, .30, 176, w=.38)
        with g.at(-1.12, -.32, 0, rz=8):
            papers(g, 4, None)
        with g.at(.44, .22, 0):
            pens(g, 5, mat='sage')
    elif t == 2:
        g.flat('news', -1.10, -.24, 0, rz=3)
        with g.at(.05, .16, 0, rz=-30):
            g.bookstack(3, rows=(1, 2, 3))
        pages(g, 'open1', .98, -.30, -5)
        with g.at(-.32, .32, 0, rz=182):
            g.bookstack(1, rows=(3,))
    elif t == 3:
        pages(g, 'open1', .02, .30, 183)
        with g.at(-1.10, -.26, 0, rz=12):
            g.bookstack(3, rows=(1, 2, 3))
        with g.at(.36, -.12, 0, rz=70):
            g.bookstack(6, rows=(1, 2, 3))
        with g.at(1.08, .30, 0, rz=186):
            papers(g, 5, None)
        with g.at(-.30, -.05, 0):
            pens(g, 4, mat='amber')
    else:
        with g.at(0, 0, 0, rz=90):
            tentcard(g, 'quiet', .24)
        with g.at(-1.05, .28, 0, rz=-4):
            laptop(g)
        pages(g, 'open1', .30, -.32, -3)
        with g.at(1.12, .22, 0, rz=35):
            g.bookstack(4, rows=(1, 2, 3))
        with g.at(-.36, .06, 0):
            mug(g, 'sakura', drink='brown')


def stacks(g):
    for i, (y, a, b) in enumerate(WROWS):
        with g.at(-7.15, y):
            stack(g, 3.6, n=4, calls=(a, b))
    for y, a, b in ((4.5, 'call8', 'call11'), (6.35, 'call11', 'call1')):
        with g.at(7.15, y):
            stack(g, 3.6, n=4, calls=(a, b))
    with side(g, 'W', X0) as w:
        for y in (4.4, 8.4, 12.4):
            with g.at(w.x(y), -.17, 0):
                wallcase(g, 3.8, .32, 2.72, n=4, levels=6, group=(7, 15), topmax=1.6)
        with g.at(w.x(6.4), -.02, 0):
            g.framed('poster0', 0, 1.72, w=.46, fw=.022, mat='Walnut')
        with g.at(w.x(10.4), -.02, 0):
            g.framed('poster1', 0, 1.72, w=.46, fw=.022, mat='Walnut')
        with g.at(w.x(9.5), -.835, 0):
            ladder(g, 2.75, lean=10)
            g.solid(-.26, .26, -.06, .5, 0, 2.2)
    with side(g, 'E', X1) as w:
        for y, L, n in ((4.7, 3.8, 4), (8.6, 2.8, 3)):
            with g.at(w.x(y), -.17, 0):
                wallcase(g, L, .32, 2.72, n=n, levels=6, group=(7, 15), topmax=1.6)
    with side(g, 'N', Y1) as w:
        with g.at(-10.7, -.17, 0):
            wallcase(g, 2.3, .32, 2.72, n=2, levels=6, group=(7, 15), topmax=1.6)


# ---------------------------------------------------------------- 南边：借阅台、卡片柜、期刊、自习隔间
def counter(g, L, d=.58, h=1.03, back=True):
    """借阅台的一段：正面朝 -y，沿 x 长 L。"""
    with g.tag('借阅台'):
        g.box(-L / 2, L / 2, -d / 2, d / 2, 0, h - .045, 'Walnut', b=.006, skip='du', grain='z', cut=dict(z=[.14]))
        g.box(-L / 2 - .014, L / 2 + .014, -d / 2 - .020, d / 2, 0, .13, 'Walnut', b=.008, skip='bd', grain='x')
        n = max(1, round(L / .66))
        for i in range(n):
            a = -L / 2 + .03 + (L - .06) * i / n
            g.frame(a + .025, a + (L - .06) / n - .025, .19, h - .115, -d / 2 - .020, -d / 2, .050, 'Walnut', b=.007)
        g.slab(rrect(-L / 2 - .045, L / 2 + .045, -d / 2 - .065, d / 2 + .02, .03, 2), h - .045, h, 'Honey', b=.013)
    g.solid(-L / 2, L / 2, -d / 2, d / 2, 0, h)


def south(g):
    # 借阅台：西边一段对着门口，北边一段对着大厅
    with g.at(3.20, 1.62, 0, rz=-90):
        counter(g, 1.74)
    with g.at(4.39, 2.22, 0, rz=180):
        counter(g, 1.66)
    with g.tag('借阅台上'), g.at(z=1.0305):
        with g.at(3.16, 1.92, 0, rz=-68):
            banker(g, .95)
        with g.at(3.30, 1.36, 0, rz=96):
            with g.at(k=.92):
                monitor(g, 'sign:search', .46, 'slate')
        g.flat('stamp', 3.02, 1.10, 0, rz=-90, w=.26)
        with g.at(3.06, 1.36, 0):                                        # 台铃
            g.lathe([(.048, 0), (.048, .010), (.040, .014), (.038, .030), (.022, .046), (.006, .050), (.006, .060), (0, .062)], 'brass', n=14)
        with g.at(3.22, .92, 0, rz=80):
            g.bookstack(5, rows=(1, 2, 3))
        with g.at(3.86, 2.26, 0, rz=186):
            g.bookstack(6, rows=(1, 2, 3))
        with g.at(4.24, 2.24, 0, rz=178):
            g.bookstack(3, rows=(1, 2, 3))
        with g.at(4.62, 2.30, 0, rz=180):
            tentcard(g, 'quiet', .26)
        with g.at(4.96, 2.20, 0):
            vase(g, 'mum', 3, 'sky2', h=.15, r=.036, L=.17)
        with g.at(3.42, 2.16, 0):
            pens(g, 5, mat='carpetg')
    with g.tag('标牌'):
        with g.at(4.32, 2.22, 0, rz=180):
            g.art('desk', 0, .62, -.3115, w=.86)
        with g.at(3.20, 1.62, 0, rz=-90):
            g.art('back', .34, .72, -.3115, w=.42)
            g.box(.34 - .19, .34 + .19, -.322, -.308, .50, .585, 'brass', b=.004, skip='b')
            g.box(.34 - .165, .34 + .165, -.324, -.318, .515, .570, 'ink', b=0, skip='b')
        for rz in (90, -90):                                              # 吊牌，两面
            with g.at(2.72, 1.50, 2.66, rz=rz):
                g.box(-.50, .50, -.012, 0, -.135, .135, 'Walnut', b=.004, skip='b', grain='x')
                g.art('desk', 0, 0, -.0138, w=.94)
        for y in (1.12, 1.88):
            g.tube([(2.72, y, 2.79), (2.72, y, GZ - GT)], .005, 'brass', n=4, caps=(False, False))
    with g.at(4.02, 1.28, 0, rz=74):
        wood_chair(g, pad='carpetg', lo=True)
    with g.at(5.62, 3.62, 0, rz=8):
        cart(g)
    with side(g, 'S', Y0) as w:
        with g.at(w.x(4.75), -.17, 0):
            wallcase(g, 2.5, .32, 2.45, n=3, levels=6, rows=((4,), (0, 1, 2, 3)), low=.80, topmax=1.8)
        with g.at(w.x(-4.55), -.25, 0):
            cardcab(g, 2.2, .46, 1.12, cols=8, rows=5)
            with g.at(z=1.121):
                with g.at(-.62, .02, 0, rz=-25):
                    globe(g, r=.18)
                with g.at(.12, .05, 0, rz=6):
                    g.bookstack(3, rows=(1, 2, 3))
                with g.at(.70, .02, 0):
                    fern(g, .10, .14, 'terracotta', 8, .30)
                with g.at(.36, -.10, 0, rz=-4):
                    papers(g, 6, None, .10, .14, th=.004)
        with g.at(w.x(-2.02), -.24, 0):
            kiosk(g, head='search')
        with g.tag('海报'):
            g.framed('port2', w.x(-4.55), 1.96, w=.92, fw=.040, mat='Walnut', mount='ivory')
            g.framed('hours', w.x(1.72), 1.66, w=.42, fw=.020, mat='Walnut')
            g.framed('quiet', w.x(-1.42), 1.72, w=.40, fw=.016, mat='Walnut')
        with g.at(w.x(-9.15), -.17, 0):                                    # 期刊架
            wallcase(g, 4.6, .32, 2.45, n=4, levels=5, rows=((4,), (4,), (1, 3)), group=(8, 16), topmax=1.8)
        with g.tag('海报'):
            g.paper('new', w.x(-6.42), 1.70, tape='sakura')
        # 自习隔间
        for i, x in enumerate((8.6, 10.6)):
            with g.at(w.x(x), -.42, 0):
                carrel(g, i)
    with g.at(6.72, .42, 0):
        ficus(g, 1.75, .18, 'potw', trunks=3, n=22)
    # 本周推荐
    with g.at(-1.40, 3.42, 0, rz=22):
        easel(g, 'pick')


def easel(g, name):
    w, h = g.size(name)
    with g.tag('推荐牌'):
        with g.at(rx=-9):
            g.art(name, 0, .72 + h / 2, -.0215)
            g.frame(-w / 2 - .03, w / 2 + .03, .69, .75 + h, -.030, .012, .032, 'Walnut', b=.006, back=True)
            g.quad((w / 2, .006, .72), (-w / 2, .006, .72), (-w / 2, .006, .72 + h), (w / 2, .006, .72 + h), 'brownd')
            for sx in (-1, 1):
                g.box(sx * w * .40 - .016, sx * w * .40 + .016, .012, .038, 0, h + .92, 'Walnut', b=.005, skip='d', grain='z')
            g.box(-w / 2 - .02, w / 2 + .02, -.055, .012, .66, .69, 'Walnut', b=.006, grain='x')
        g.tube([(0, .20, 1.38), (0, .50, 0)], .015, 'Walnut', n=6, grain=None)
    g.solid(-w / 2, w / 2, -.10, .5, 0, 1.4)


def carrel(g, i):
    """自习隔间：三面挡板的小桌。"""
    W, D, HH = 1.16, .66, .74
    with g.tag('自习隔间'):
        g.box(-W / 2, W / 2, -D / 2, D / 2, HH - .034, HH, 'Honey', b=.007, skip='lr', grain='x')
        for sx in (-1, 1):
            x = sx * (W / 2 + .013)
            g.box(x - .013, x + .013, -D / 2 - .03, D / 2 + .07, 0, 1.24, 'Walnut', b=.005, skip='d', grain='z')
        g.box(-W / 2, W / 2, D / 2 + .02, D / 2 + .05, HH, 1.24, 'Walnut', b=.004, skip='lrd', grain='x')
        g.box(-W / 2, W / 2, D / 2 - .16, D / 2 + .02, 1.06, 1.08, 'Walnut', b=.004, skip='lrb', grain='x')
        g.bookrow(-W / 2 + .03, W / 2 - .1, D / 2 - .13, 1.08, rows=(0, 1, 2, 3), h=(.18, .25), depth=.13, loose=.3, back=True)
        with g.at(z=HH + .0005):
            if i != 1:
                with g.at(-.40, .12, 0):
                    banker(g, .82)
            if i == 0:
                with g.at(.08, -.02, 0):
                    laptop(g)
            elif i == 1:
                pages(g, 'open1', .06, -.10, 3, w=.38)
                with g.at(.42, .14, 0, rz=80):
                    g.bookstack(4, rows=(1, 2, 3))
            else:
                with g.at(.30, .02, 0, rz=-12):
                    g.bookstack(3, rows=(1, 2, 3))
                with g.at(.0, -.12, 0, rz=5):
                    papers(g, 4, None)
    g.solid(-W / 2 - .03, W / 2 + .03, -D / 2, D / 2 + .06, 0, 1.24)
    with g.at((-.02, .05, -.04)[i], -D / 2 - (.22, .40, .24)[i], 0, rz=180 + (4, -14, -3)[i]):
        wood_chair(g, lo=True)
        g.spot(f'carrel_{i + 1}', 'sit', '自习隔间', (0, 0, .44), (0, -1, 0))


# ---------------------------------------------------------------- 北窗下
def windowseat(g, w, col, pillows=(), id=None, name='窗边长椅', seats=(-.45, .45)):
    with g.tag('窗边长椅'):
        g.box(-w / 2, w / 2, -.25, .25, 0, .385, 'Walnut', b=.008, skip='bdu', grain='x', cut=dict(z=[.12]))
        g.box(-w / 2 - .015, w / 2 + .015, -.275, .25, .36, .390, 'Walnut', b=.008, skip='b', grain='x')
        for i in range(2):
            g.frame(-w / 2 + .05 + i * (w / 2 - .02), -.03 + i * (w / 2 - .02), .06, .32, -.264, -.25, .045, 'Walnut', b=.006)
        g.soft(-w / 2 + .02, w / 2 - .02, -.262, .235, .390, .465, .034, col, k=2, fat=.004)
        for x, c, rz in pillows:
            with g.at(x, .135, .465 + .165, rz=rz, rx=72):
                g.puff(.36, .36, .13, c, e=.62, nu=18, nv=7, z=-.065)
    g.solid(-w / 2, w / 2, -.25, .25, 0, .465)
    for i, x in enumerate(seats):
        g.spot(f'{id}_{i + 1}', 'sit', name if isinstance(name, str) else name[i], (x, -.06, .465), (0, -1, 0))


def north(g):
    with side(g, 'N', Y1) as w:
        with g.at(-7.2, -.26, 0):
            windowseat(g, 2.2, 'orange', ((-.86, 'cheese', 14), (.88, 'claude', -12)), 'claude_window', ('Claude 常坐的窗边', 'Claude 旁边的位置'), (-.34, .46))
            with g.tag('Claude 的长椅上'):
                with g.at(.08, .06, .468, rz=14):
                    g.bookstack(3, rows=(1, 2, 3))
        with g.tag('窗台'):                                             # Claude 这扇窗的窗台：一盆菊花、几本随手搁的书
            g.bookrow(-7.95, -7.52, -.145, SILL + .0045, rows=(1, 3), h=(.17, .23), depth=.13, fine=True, loose=.02)
            with g.at(-6.62, -.075, SILL + .0045):
                pot(g, .066, .090, 'terracotta')
                bunch(g, 'mum', 5, .13, .15, .085, tilt=(4, 30), bend=(4, 20))
        with g.at(-3.6, -.26, 0):
            windowseat(g, 2.2, 'sage', ((-.88, 'ivory', 12),), 'window_a')
        with g.at(3.6, -.26, 0):
            windowseat(g, 2.2, 'velvet', ((.88, 'sky2', -12),), 'window_b')
        with g.at(7.2, -.19, 0):
            wallcase(g, 2.2, .34, .88, n=2, levels=2, crown=False, topmax=9)
            with g.tag('窗下矮柜上'), g.at(y=-.075, z=.881):
                with g.at(-.78, 0, 0):
                    fern(g, .10, .13, 'terracotta', 8, .30)
                with g.at(-.20, 0, 0, rz=10):
                    g.bookstack(3, rows=(1, 2, 3))
                with g.at(.42, .02, 0):
                    vase(g, 'mum', 3, 'white', h=.16, r=.04, L=.18)
                with g.at(.86, 0, 0):
                    pothos(g, .085, .12, 'potw', trails=2, L=.46, side=(-40, 40))
        with g.tag('窗台'):
            for x, k in ((-4.45, 0), (-2.8, 1), (2.75, 1), (4.45, 0)):
                with g.at(x, -.06, SILL + .004):
                    if k:
                        pot(g, .062, .085, 'terracotta')
                        bunch(g, 'tulip', 4, .20, .22, .075, tilt=(3, 18), bend=(2, 14))
                    else:
                        grass_pot(g, .058, .085, 'potw', .27, 5)
    # Claude 的小圆桌
    with g.at(-7.28, 14.62, 0):
        roundtable(g, .46, .70)
        with g.tag('Claude 的桌上'), g.at(z=.7005):
            pages(g, 'open0', -.02, .12, 178, w=.40, cover='claude')
            with g.at(-.27, -.16, 0, rz=205):
                g.box(-.08, .08, -.11, .11, 0, .016, 'paper', b=.002, skip='d')
                g.quad((-.08, -.11, .0178), (.08, -.11, .0178), (.08, .11, .0178), (-.08, .11, .0178), 'print:mum')
            g.flat('note', -.24, .27, 0, rz=160)
            g.flat('note', .30, .16, 0, rz=205, w=.07)
            with g.at(.27, -.04, 0, rz=130):
                cup(g, 'white', 'amber', 'claude', 1.05)
            with g.at(.06, -.28, 0):
                vase(g, 'mum', 2, 'sky2', h=.14, r=.034, L=.16)
            with g.at(-.06, -.16, .0035, rz=60, ry=90):
                g.lathe([(.0040, 0), (.0042, .13), (.0012, .155), (0, .157)], 'claude', n=5)
        g.lamp((0, 0, 1.6), '#FFDFB0', 3.0)
    with g.at(-6.50, 14.40, 0, rz=74):
        wood_chair(g, pad='orange')
        g.spot('claude_side', 'sit', 'Claude 对面的椅子', (0, 0, .465), (0, -1, 0))
    with g.tag('Claude 的书包'), g.at(-6.02, 15.30, .275, rz=-14):
        bag(g, 'leather', None, w=.32, h=.27, d=.10)
    with g.at(-8.62, 15.52, 0):
        ficus(g, 1.95, .19, 'terracotta', trunks=3, n=30, w=.46)
    # 中窗前：新书桌
    with g.at(0, 14.55, 0):
        roundtable(g, .62, .74)
        with g.tag('新书桌'), g.at(z=.7405):
            vase(g, 'rose', 5, 'white', h=.24, r=.060, L=.24)
            for i in range(6):
                with g.at(rz=60 * i + 20):
                    with g.at(0, -.40, 0, rx=0):
                        if i % 2:
                            g.bookstack(2 + i % 3, rows=(1, 2, 3), turn=4)
                        else:                                           # 立在小架上的一本
                            with g.at(rx=-16):
                                g.box(-.080, .080, -.010, .010, .006, .236, ('carpetg', 'claude', 'navy2')[i // 2], b=.003, skip='')
                                g.box(-.055, .055, -.0118, -.010, .150, .195, 'goldl', b=0, skip='b')
                                g.box(-.040, .040, -.0118, -.010, .060, .068, 'goldl', b=0, skip='b')
                            g.box(-.05, .05, .0, .075, 0, .008, 'Walnut', b=.002, skip='d')
            with g.at(.0, -.16, 0, rz=0):
                tentcard(g, 'new', .15)


# ---------------------------------------------------------------- 东北角沙发
def nook(g):
    with g.tag('地毯'):
        with g.at(10.02, 14.02, 0):
            g.box(-1.62, 1.62, -1.22, 1.22, 0, .006, 'carpetg', b=.002, skip='d')
            g.quad((-1.60, -1.20, .0076), (1.60, -1.20, .0076), (1.60, 1.20, .0076), (-1.60, 1.20, .0076), 'print:rug')
    with side(g, 'E', X1) as w:
        with g.at(w.x(13.95), -.47, 0):
            sofa(g, 1.92, .86, 'tan', 'sand', 2, cush=((-.56, 'cream'), (.60, 'carpetg')))
            for i, x in enumerate((-.45, .45)):
                g.spot(f'sofa_{i + 1}', 'sit', '阅读沙发', (x, -.06, .42), (0, -1, 0))
        with g.tag('海报'):
            g.framed('port3', w.x(13.95), 1.72, w=1.10, fw=.045, mat='Walnut', mount='ivory')
    with side(g, 'N', Y1) as w:
        with g.at(10.18, -.47, 0):
            sofa(g, 1.72, .86, 'tan', 'sand', 2, cush=((.50, 'orange'),))
            with g.tag('壁灯'):                                          # 沙发上方：搁板、几本书、一盆蕨，两边壁灯
                for x in (-.80, .80):
                    with g.at(x, .47, 1.84, k=1.4):
                        g.box(-.035, .035, -.014, 0, -.075, .075, 'brass', b=.006, skip='b')
                        g.tube([(0, -.012, -.02), (0, -.075, -.035), (0, -.085, .005)], .008, 'brass', n=5, caps=(False, False))
                        with g.at(0, -.085, 0):
                            g.lathe([(.030, 0), (.058, .045), (.066, .125)], 'sign:warm', n=9)
                            g.lathe([(.064, .125), (.028, .002)], 'sign:warm', n=9)
                            g.lathe([(0, -.004), (.032, .002)], 'brass', n=9)
            with g.tag('搁板'), g.at(0, .47, 1.46):
                g.box(-.68, .68, -.20, 0, -.028, 0, 'Walnut', b=.006, skip='b', grain='x')
                for x in (-.52, .52):
                    g.box(x - .012, x + .012, -.15, 0, -.13, -.026, 'Walnut', b=.004, skip='bu', grain='z')
                g.bookrow(-.62, .10, -.175, .0005, rows=(0, 3, 1), h=(.18, .25), depth=.16, ends=True)
                with g.at(.40, -.10, 0):
                    fern(g, .075, .10, 'potw', 9, .28)
            for i, x in enumerate((-.38, .38)):
                g.spot(f'sofa_{i + 3}', 'sit', '阅读沙发', (x, -.06, .42), (0, -1, 0))
    with g.at(11.62, 15.55, 0):
        ficus(g, 1.85, .18, 'potw', trunks=3, n=26, w=.42)
    with g.at(9.66, 13.92, .0076, rz=4):
        coffee(g, 1.05, .56)
        with g.tag('茶几上'), g.at(z=.4005):
            with g.at(-.28, .04, 0, rz=14):
                g.bookstack(3, rows=(1, 3))
            pages(g, 'open1', .10, -.06, -8, w=.36)
            with g.at(.40, .10, 0):
                cup(g, 'white', 'brown', 'carpetg')
    with g.at(8.44, 14.22, 0, rz=96):
        sofa(g, .88, .80, 'sage', 'mint2', 1, arm=.13, back=.80, cush=((0, 'cheese'),))
        g.spot('sofa_5', 'sit', '单人沙发', (0, -.06, .42), (0, -1, 0))
    with side(g, 'E', X1) as w:
        with g.at(w.x(11.55), -.24, 0):
            with g.at(0, 0, 0):
                g.solid(-.3, .3, -.2, .22, 0, .9)
                with g.tag('报刊架'):
                    for z, y in ((.22, -.12), (.52, -.02), (.82, .08)):
                        with g.at(0, y, z, rx=-24):
                            g.box(-.30, .30, -.012, .0, -.02, .24, 'Walnut', b=.004, skip='b', grain='x')
                            g.box(-.30, .30, -.035, .0, -.035, -.018, 'Walnut', b=.004, grain='x')
                            for x, nm, ww in ((-.145, 'news', .20), (.145, 'new' if z > .3 else 'news', .17 if z > .3 else .20)):
                                pw, ph = g.size(nm)
                                hh = min(.235, ph * ww / pw)
                                g.quad((x - ww / 2, -.0138, -.015), (x + ww / 2, -.0138, -.015), (x + ww / 2, -.0138, -.015 + hh), (x - ww / 2, -.0138, -.015 + hh), 'print:' + nm, uv=((0, 1 - hh * pw / ww / ph), (1, 1 - hh * pw / ww / ph), (1, 1), (0, 1)))
                    for sx in (-1, 1):
                        g.box(sx * .315 - .012, sx * .315 + .012, -.20, .20, 0, 1.02, 'Walnut', b=.004, skip='d', grain='z')


# ---------------------------------------------------------------- 二层
def upstairs(g):
    with g.into('V_1_0'):
        kw = dict(d=.32, h=2.45, levels=6, group=(8, 15), topmax=1.9)
        with side(g, 'W', X0) as w, g.at(z=GZ):
            for y in (4.75, 8.95, 13.15):
                with g.at(w.x(y), -.17, 0):
                    wallcase(g, 3.8, n=3, **kw)
            with g.tag('挂画'):
                g.framed('port0', w.x(4.75), 2.95, w=.54, fw=.036, mat='Walnut')
                g.framed('port2', w.x(8.95), 2.95, w=.92, fw=.036, mat='Walnut')
                g.framed('port1', w.x(13.15), 2.95, w=.54, fw=.036, mat='Walnut')
            with g.at(w.x(9.9), -.90, 0):
                ladder(g, 2.55, lean=10)
                g.solid(-.26, .26, -.06, .5, 0, 2.2)
        with side(g, 'E', X1) as w, g.at(z=GZ):
            for y in (4.75, 8.95, 13.15):
                with g.at(w.x(y), -.17, 0):
                    wallcase(g, 3.8, n=3, **kw)
            with g.tag('挂画'):
                g.framed('port3', w.x(8.95), 2.95, w=.92, fw=.036, mat='Walnut')
        with side(g, 'S', Y0) as w, g.at(z=GZ):
            for x in (-9.55, -5.45, 5.45, 9.55):
                with g.at(w.x(x), -.17, 0):
                    wallcase(g, 3.8, n=3, **kw)
            with g.tag('星图'):
                g.framed('map', 0, 1.62, w=2.30, fw=.055, mat='Walnut')
            clock(g, 0, 2.86, r=.40, rim='walnut')
            with g.at(w.x(2.9), -.26, 0):
                ficus(g, 1.65, .17, 'potw', trunks=3, n=20)
        # 读书会：回廊南侧
        with g.at(1.38, 1.12, GZ):                                      # 靠墙放，栏杆边留出过道
            roundtable(g, .46, .68)
            with g.tag('读书会桌上'), g.at(z=.6805):
                with g.at(0, .05, 0, rz=180):
                    tentcard(g, 'new', .16)
                with g.at(.24, -.12, 0, rz=30):
                    g.bookstack(3, rows=(1, 2, 3))
                with g.at(-.22, -.14, 0, rz=-40):
                    g.bookstack(1, rows=(1,))
                with g.at(-.22, .20, 0, rz=70):
                    cup(g, 'white', 'amber', 'carpetg')
                with g.at(.22, .22, 0, rz=10):
                    cup(g, 'white', 'brown', 'orange')
            for i, a in enumerate((192, 346)):
                x, y = math.cos(math.radians(a)) * .84, math.sin(math.radians(a)) * .84
                with g.at(x, y, 0, rz=a - 90 + (6, -5, 10)[i]):
                    wood_chair(g, lo=True)
                    g.spot(f'club_{i + 1}', 'sit', '读书会的椅子', (0, 0, .44), (0, -1, 0))
        # 回廊西头的单人沙发
        with g.at(-10.75, 15.22, GZ, rz=0):
            sofa(g, .90, .82, 'velvet', 'denim', 1, arm=.13, back=.80, cush=((0, 'orange'),))
            g.spot('gallery_sofa', 'sit', '回廊尽头的单人沙发', (0, -.06, .42), (0, -1, 0))
        with g.tag('栏杆花'):                                             # 挂在栏杆外侧的垂藤
            for x, y, rz in ((-GX, 6.2, 90), (-GX, 11.6, 90), (-4.0, GY, 180), (4.0, GY, 180), (GX, 12.8, -90)):
                with g.at(x, y, GZ + .10, rz=rz), g.at(0, -.18, 0):
                    g.box(-.24, .24, -.085, .085, 0, .15, 'terracotta', b=.012, skip='')
                    for q in (-.17, .17):                                 # 铁托架，钩在栏杆的下横档上
                        g.box(q - .012, q + .012, -.075, .238, -.016, .0005, 'noir', b=0)
                        g.box(q - .012, q + .012, .2225, .238, .0005, .024, 'noir', b=0, skip='d')
                    g.quad((-.225, -.07, .1525), (.225, -.07, .1525), (.225, .07, .1525), (-.225, .07, .1525), 'soil', n=(0, 0, 1), t=.4)
                    for q in (-.14, .0, .14):
                        with g.at(q, 0, .13, rz=q * 300):
                            bunch(g, ('leaf1', 'leaf2', 'twig1'), 4, .13, .16, 0, tilt=(20, 70), bend=(20, 60))
                        with g.at(q, -.086, .155, rz=q * 60, rx=180):
                            g.leaf(('ivy1', 'ivy2')[int(q * 10) % 2], .17, g.R.uniform(.42, .70), seg=2, bend=-5, r=(1, .8), sway=(0, .35))


# ---------------------------------------------------------------- 点位
def layout(g):
    def pol(r, a, z):
        return (C[0] + r * math.cos(math.radians(a)), C[1] + r * math.sin(math.radians(a)), z)
    g.spawn('campus_main', (0, 1.0, 0), (0, 1, 0))
    g.door('campus_main', '校园', (0, 0, 0), (0, -1, 0), 2.0)
    S = g.spot
    S('librarian', 'talk', '图书委员', (2.28, 1.55, 0), (1, 0, 0))
    S('return', 'look', '还书处', (2.38, 1.06, 0), (1, 0, 0))
    S('search', 'item', '馆藏检索机', (-2.02, .98, 0), (0, -1, 0))
    S('cards', 'look', '卡片目录柜', (-4.4, 1.05, 0), (0, -1, 0))
    S('news', 'look', '期刊架', (-9.0, 1.0, 0), (0, -1, 0))
    S('hours', 'look', '开放时间和借阅须知', (1.72, 1.02, 0), (0, -1, 0))
    S('pick', 'board', '本周推荐', (-1.03, 2.42, 0), (-.37, 1, 0))
    S('tower', 'look', '书塔', (5.0, 9.05, 0), (.7, .8, 0))
    S('claude_talk', 'talk', 'Claude 放学后常在这儿', (-7.05, 13.55, 0), (0, 1, 0))
    S('notebook', 'look', '夹满便签的笔记本', (-8.10, 13.95, 0), (.8, .6, 0))
    S('garden', 'look', '拱窗外的院子', (1.05, 15.25, 0), (-.5, 1, 0))
    S('newbooks', 'look', '新书桌', (0, 13.55, 0), (0, 1, 0))
    S('stack_lit', 'look', '文学书架', (-5.75, 12.72, 0), (-.2, -1, 0))
    S('stack_ai', 'look', '计算机书架：《注意力简史》', (-6.6, 5.25, 0), (0, -1, 0))
    S('map', 'look', '春季星空图：找不到鲸鱼座', (-.6, 1.0, GZ), (.3, -1, 0))
    S('overlook', 'look', '在回廊上往下看', (-2.6, 2.38, GZ), (.1, 1, 0))
    S('founder', 'look', '首任馆长画像', (-10.3, 13.1, GZ), (-1, 0, 0))
    S('globe', 'look', '书塔顶上的地球仪', (8.2, 8.95, GZ), (-.7, .8, 0))
    for p, f, ps, who in (((4.55, 1.25, 0), (-.3, 1, 0), 'work', 'staff'), ((-6.0, 9.05, 0), (0, 1, 0), 'stand', 'student'), ((-8.2, 7.15, 0), (0, -1, 0), 'stand', 'student'), ((-10.9, 10.55, 0), (-1, 0, 0), 'stand', 'student'),
                          ((6.2, 5.45, 0), (0, 1, 0), 'stand', 'student'), ((1.4, 1.95, 0), (1, 0, 0), 'queue', 'student'), ((-1.35, 7.2, 0), (.6, 1, 0), 'phone', 'student'), ((2.3, 13.7, 0), (.3, 1, 0), 'stand', 'student'),
                          ((10.35, 7.6, GZ), (1, 0, 0), 'stand', 'student'), ((-6.3, 1.0, GZ), (0, -1, 0), 'stand', 'student'), ((4.6, 2.36, GZ), (0, 1, 0), 'lean', 'student'), ((.75, 4.2, 0), (-1, .3, 0), 'chat', 'student')):
        g.stand(p, f, ps, who)
    N = {'porch': (0, -1.0), 'door': (0, .9), 'h1': (0, 3.5), 'h2': (0, 6.7), 'h3': (0, 9.7), 'h4': (0, 12.75), 'desk': (1.84, 2.0), 's1': (-2.6, 1.92), 's1b': (-3.92, 2.62), 's2': (-6.2, 1.92), 's3': (-10.7, 1.92), 'w1': (-10.7, 5.25), 'w2': (-10.7, 7.15), 'w3': (-10.7, 9.05), 'w4': (-10.7, 10.95), 'w5': (-10.7, 13.44),
         'i1': (-4.75, 5.25), 'i2': (-4.75, 7.15), 'i3': (-4.75, 9.05), 'i4': (-4.75, 10.95), 'i5': (-4.75, 13.0), 'k1': (-7.2, 13.3), 'a0': (-4.75, 3.45), 'a1': (-1.0, 6.7), 'e0': (3.6, 3.45), 'e1': (4.72, 4.3), 'e2': (4.72, 7.45), 'e3': (8.3, 7.45), 'e4': (10.7, 7.45), 'e5': (10.64, 3.6), 'e5b': (8.72, 3.12), 'e6': (8.4, 1.92), 'e7': (8.3, 8.9),
         'n1': (3.0, 13.4), 'n2': (6.9, 13.75), 'n3': (8.55, 13.05), 'n3b': (9.04, 12.0), 'n4': (10.72, 11.92), 'n5': (10.7, 9.6)}
    E = [('porch', 'door', 1.8), ('door', 'h1', 1.8), ('h1', 'h2', 1.6), ('h2', 'h3', 1.6), ('h3', 'h4', 1.6), ('door', 'desk', 1.2), ('door', 's1', 1.2), ('s1', 's2', 1.4), ('s2', 's3', 1.4), ('s3', 'w1', 1.4), ('w1', 'w2', 1.4), ('w2', 'w3', 1.4), ('w3', 'w4', 1.4), ('w4', 'w5', 1.4),
         ('w1', 'i1', 1.0), ('w2', 'i2', 1.0), ('w3', 'i3', 1.0), ('w4', 'i4', 1.0), ('i1', 'i2', .9), ('i2', 'i3', .9), ('i3', 'i4', .9), ('i4', 'i5', .9), ('i5', 'k1', 1.2), ('k1', 'w5', 1.2), ('i5', 'h4', 1.4), ('s1', 's1b', 1.2), ('s1b', 'a0', 1.2), ('a0', 'i1', .9), ('h2', 'a1', 1.0),
         ('h1', 'e0', 1.2), ('e0', 'e1', 1.0), ('e1', 'e2', .9), ('e2', 'e3', 1.2), ('e3', 'e4', 1.2), ('e4', 'e5', 1.4), ('e5', 'e5b', 1.2), ('e5b', 'e6', 1.2), ('e3', 'e7', 1.2), ('h4', 'n1', 1.2), ('n1', 'n2', 1.0), ('n2', 'n3', 1.0), ('n3', 'n3b', 1.0), ('n3b', 'n4', 1.0), ('n4', 'n5', 1.2), ('n5', 'e4', 1.2)]
    prev = 'e7'
    for i, a in enumerate((-8, 24, 56, 88, 120, 152, 184, 216, 248)):
        z = 0 if a < -DA else min(GZ, max(0, a / DA * RS + RS))
        N[f'r{i}'] = pol(1.58, a, z)
        E.append((prev, f'r{i}', 1.0))
        prev = f'r{i}'
    N.update({'g0': (7.4, 8.93, GZ), 'g1': (10.7, 8.93, GZ), 'g2': (10.7, 2.0, GZ), 'g3': (3.0, 2.2, GZ), 'g4': (-3.0, 2.0, GZ), 'g5': (-10.7, 2.0, GZ), 'g6': (-10.4, 8.0, GZ), 'g7': (-10.4, 14.2, GZ), 'g8': (10.7, 14.4, GZ)})
    E += [(prev, 'g0', 1.0), ('g0', 'g1', 1.0), ('g1', 'g2', 1.4), ('g2', 'g3', 1.2), ('g3', 'g4', .9), ('g4', 'g5', 1.2), ('g5', 'g6', 1.2), ('g6', 'g7', 1.0), ('g1', 'g8', 1.4)]
    g.walk(N, E)
    g.sound((0, 8, 1.6), 14)
    g.area('图书馆大厅', X0, X1, Y0, Y1)
    g.area('Claude 的窗边', -9.4, -5.4, 13.0, 16.0)
