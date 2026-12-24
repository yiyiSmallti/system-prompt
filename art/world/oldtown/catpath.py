"""猫道：灯巷拐进猫院，木箱、矮墙、跳板、车棚的铁皮顶、铁梯，一路踩到录像带店的屋顶平台。
局部坐标原点在录像带店后墙的西北角：x 沿后墙往院口，y 朝院子里。高度相对街面。"""
from market import *

RW = 1.1                                                    # 走道宽
HUT, TOPZ = 3.10, 6.02
_p3 = next(l for l in PL.build_lots().L if l['id'] == 'p3')
_R, _L = _p3['poly'][2], _p3['poly'][3]
FR = frame(_L, _R - _L, H0)
WAY = np.array([(3.3, 5.4, 0), (2.9, 5.4, 0), (.2, 5.4, 1.52), (.1, 5.4, 1.6), (-4.55, 5.4, 1.6), (-4.55, 4.75, 1.6), (-4.55, 3.0, 2.52), (-4.55, 1.4, 2.70), (-4.2, 1.4, 2.70), (-3.2, 1.4, HUT), (-1.4, .85, HUT), (-.8, .70, HUT), (4.4, .70, TOPZ), (5.0, .70, TOPZ), (5.0, -1.2, TOPZ)], float)      # 中心线
GAP = (4.42 - 2.8, 5.46 - 2.8)                              # 后墙女儿墙留的口子（店铺局部 x）


def box_(g, x0, y0, z0, x1, y1, z1, label=None, S=None, lid=True):
    """能踩的木箱：四壁、角条、盖板。"""
    S = S or D('crate'); g.boxes([[x0, y0, z0, x1, y1, z1 - .03]], S, 'xXyY', grain='x' if isinstance(S, Strip) else None); g.boxes([[a - .02, b - .02, z0, a + .02, b + .02, z1 - .03] for a in (x0 + .01, x1 - .01) for b in (y0 + .01, y1 - .01)], D('beam_w'), 'xXyY'); g.boxes([[x0 - .02, y0 - .02, z1 - .03, x1 + .02, y1 + .02, z1]], D('beam_l'), 'xXyYZ')
    if label: c = (x0 + x1) / 2; w = min(x1 - x0, z1 - z0) * .62; zc = (z0 + z1) / 2; g.quad((x0 - .026, (y0 + y1) / 2 + w / 2, zc - w / 2), (x0 - .026, (y0 + y1) / 2 - w / 2, zc - w / 2), (x0 - .026, (y0 + y1) / 2 - w / 2, zc + w / 2), (x0 - .026, (y0 + y1) / 2 + w / 2, zc + w / 2), I(label)) if False else None; g.quad(((x1 + .024), (y0 + y1) / 2 - w / 2, zc - w / 2), ((x1 + .024), (y0 + y1) / 2 + w / 2, zc - w / 2), ((x1 + .024), (y0 + y1) / 2 + w / 2, zc + w / 2), ((x1 + .024), (y0 + y1) / 2 - w / 2, zc + w / 2), I(label))


def pallet(g, x0, y0, z, x1, y1): g.boxes([[x0, y0 + (y1 - y0) * k / 5 + .01, z + .10, x1, y0 + (y1 - y0) * (k + 1) / 5 - .02, z + .15] for k in range(5)], D('beam_l'), 'xXyYZ'); g.boxes([[a, y0, z, a + .09, y1, z + .10] for a in (x0, (x0 + x1) / 2 - .045, x1 - .09)], D('beam_w'), 'xXyY')


def paw(g, x, y, z, a, s=.09, c='offwhite'):
    """一只猫爪印。"""
    with g.at(x, y, z, rz=a): g.disc(0, 0, 0, s * .52, 6, P(c)); [g.disc(u * s, v * s, 0, s * .22, 5, P(c)) for u, v in ((-.62, .55), (-.22, .86), (.24, .86), (.64, .55))]


def yard(g, L_):
    """猫院里从地面到铁梯脚。"""
    # —— 五级木箱：高矮不一的箱子拼成台阶
    st = .54; X = lambda i: (2.9 - st * (i + 1), 2.9 - st * i); y0, ym, y1 = 4.85, 5.40, 5.95
    a, b = X(0); pallet(g, a, y0, 0, b, y1); pallet(g, a, y0, .15, b, y1)
    a, b = X(1); box_(g, a, y0, 0, b - .03, ym - .02, .60, 'lb0'); box_(g, a, ym + .02, 0, b - .03, y1, .60, 'lb2', P('red2'))
    a, b = X(2); box_(g, a, y0, 0, b - .03, ym - .02, .45, None, P('blue')); box_(g, a, y0, .45, b - .03, ym - .02, .90, 'lb1'); box_(g, a, ym + .02, 0, b - .03, y1, .90, 'fu')
    a, b = X(3); box_(g, a, y0, 0, b - .03, ym - .02, 1.20, 'lb3'); box_(g, a, ym + .02, 0, b - .03, y1, .60, None, P('yellow')); box_(g, a, ym + .02, .60, b - .03, y1, 1.20, 'lb0', P('teal'))
    a, b = X(4); box_(g, a, y0, 0, b - .03, y1, .75, None, D('warm')); box_(g, a, y0, .75, b - .03, ym - .02, 1.50, 'lb2'); box_(g, a, ym + .02, .75, b - .03, y1, 1.50, 'lb1')
    # —— 矮墙：砖砌，石压顶，一溜花盆
    wx0, wx1, wy0, wy1, wt = -5.15, .20, 4.75, 6.05, 1.60; B, A = W('brick'), W('ashlar'); g.boxes([[wx0, wy0, 0, wx1, wy1, wt - .09]], B, 'xXyY'); g.bx(wx0 - .06, wy0 - .06, wt - .09, wx1 + .02, wy1 + .06, wt, A, bev=.02, skip='z'); g.boxes([[wx0 - .04, wy0 - .04, 0, wx1, wy1 + .04, .22]], A, 'xyYZ')
    with g.at(-2.4, wy1, 0, rz=math.pi):
        for x in (-1.6, 0, 1.6): rim(g, x - .34, x + .34, .55, 1.12, .07, -.05, .0, A); g.quad((x - .27, -.012, .62), (x + .27, -.012, .62), (x + .27, -.012, 1.05), (x - .27, -.012, 1.05), P('dkwood'), ao=.6); bars(g, [[x - .20 + .13 * k - .015, -.04, .62, x - .20 + .13 * k + .015, -.013, 1.05] for k in range(4)], P('iron'))
        leafcard(g, 2.2, -.064, .45, 1.0, 1.05, 'ivy', flip=True); leafcard(g, -2.3, -.064, .65, .8, .85, 'ivy', flip=True); poster(g, .82, .42, 'po_cat', .50, y=-.015); pot(g, -1.05, -.26, 0, .17, q=1); pot(g, 1.35, -.24, 0, .14, q=1)
    [pot(g, x, wy1 - .10, wt, .10, q=1) for x in (-.3, -1.5, -3.0)]; [paw(g, x, 5.35 + .10 * (-1) ** k, wt + .004, math.pi / 2 + .1, .10, 'grey2') for k, x in enumerate(np.arange(-.3, -4.4, -.62))]
    g.bx(wx0 - .10, wy1 - .30, 0, wx0 + .28, wy1 + .10, 2.15, B, bev=0, skip='z'); g.bx(wx0 - .16, wy1 - .36, 2.15, wx0 + .34, wy1 + .16, 2.25, A, bev=.02); lantern(g, wx0 + .09, wy1 - .10, 2.72, .15, .36, 'ln_yel', 9); g.tube([(wx0 + .09, wy1 - .10, 2.25), (wx0 + .09, wy1 - .10, 2.32)], .05, 5, P('iron')); L_.lamp(g, (wx0 + .09, wy1 - .1, 2.6), '#FFC46A', 5, 'lantern')
    # —— 跳板：矮墙到车棚
    x0, x1, ya, yb, za, zb = -5.10, -4.0, 4.78, 2.98, 1.60, 2.54; k = (zb - za) / (ya - yb); n = 4; w = (x1 - x0) / n
    for i in range(n): a, b = x0 + w * i + .01, x0 + w * (i + 1) - .012; p = [(b, ya + .12, za - k * .12), (a, ya + .12, za - k * .12), (a, yb - .06, zb + k * .06), (b, yb - .06, zb + k * .06)]; g.quad(*[(u, v, t + .035) for u, v, t in p], D('beam_l')); g.quad(*[(u, v, t - .015) for u, v, t in p[::-1]], D('beam_w'), ao=.75)
    [g.quad(*([(x, ya + .12, za - k * .12 - .015), (x, yb - .06, zb + k * .06 - .015), (x, yb - .06, zb + k * .06 + .035), (x, ya + .12, za - k * .12 + .035)][::1 if s < 0 else -1]), D('beam_w')) for x, s in ((x0 + .01, 1), (x1 - .012, -1))]
    [g.boxes([[x0 + .03, y - .025, za + k * (ya - y) + .035, x1 - .03, y + .025, za + k * (ya - y) + .062]], D('beam_d'), 'yYZ') for y in np.linspace(ya - .2, yb + .15, 5)]; [post(g, x, 3.85, 0, za + k * (ya - 3.85) - .02, D('beam_d'), .04) for x in (x0 + .08, x1 - .08)]; g.boxes([[x0 + .02, 3.81, 1.98, x1 - .02, 3.89, 2.06]], D('beam_d'), 'yYz')
    # —— 自行车棚：铁皮雨棚斜靠在喜糖铺后墙
    sx0, sx1, fy = -5.95, -3.30, 3.10; zf = lambda y: 2.50 + (3.10 - y) * .115; S = D('tin_g'); by = lambda x: .18 + (x + 2.29) * .300 + .02; m = 6; xs = np.linspace(sx0, sx1, m + 1)
    for i in range(m): a, b = xs[i], xs[i + 1]; p = [(b, fy + .12, zf(fy + .12)), (a, fy + .12, zf(fy + .12)), (a, by(a), zf(by(a))), (b, by(b), zf(by(b)))]; g.quad(*p, S.__class__(S.mat, S.v0, S.v1, S.h, S.ulen, S.wrap)); g.quad(*[(u, v, t - .035) for u, v, t in p[::-1]], P('grey3'), ao=.7)
    g.boxes([[sx0 - .02, fy + .10, zf(fy) - .09, sx1, fy + .15, zf(fy) + .005]], P('steel2'), 'yYzZxX'); [g.tube([(x, fy - .05, 0), (x, fy - .05, zf(fy) - .05)], .035, 6, P('teal')) for x in (sx0 + .08, -4.65, sx1 - .06)]; g.boxes([[sx0, fy - .09, zf(fy) - .15, sx1, fy - .02, zf(fy) - .07], [sx0, .9, zf(.9) - .12, sx1, .97, zf(.9) - .04]], P('teal'), 'yYzZ')
    [L_.prop(g, i, (x, 1.75, 0), .06 * s) for x, i, s in ((-5.35, 'bike_a', 1), (-4.65, 'bike_b', -1), (-3.95, 'bike_a', 1))]; board(g, -4.65, fy + .16, 1.92, .54, 'nt1', None, rz=math.pi); crate(g, -5.6, .55, 0, .5, .4, .32)
    # —— 小砖房：放煤和杂物的，屋顶是平台
    hx0, hx1, hy0, hy1 = -3.30, 0., .06, 2.70; Sw = W('cream')
    with g.at((hx0 + hx1) / 2, hy1, 0, rz=math.pi):         # 朝院子一面
        a = (hx1 - hx0) / 2; wall(g, -a, a, 0, HUT - .14, Sw, [(-.95, -.05, 0, 2.05), (.55, 1.25, 1.05, 1.75)], t=.12, fit=(0, 3.0), rows=False); door(g, -.50, .888, 2.022, 'green', D('beam_d')); window(g, .55, 1.25, 1.05, 1.75, 'lat', D('beam_d'), q=1, lit=.8); g.boxes([[-a, -.05, 0, -.97, 0, .34], [-.03, -.05, 0, a, 0, .34]], W('rubble'), 'yZxX'); meter(g, 1.42, 1.30); cone_lamp(g, -.50, -.26, 2.34, .14, 'dkgreen', 2.62); g.tube([(-.5, 0, 2.66), (-.5, -.26, 2.62)], .012, 4, P('black')); L_.lamp(g, (-.5, -.4, 2.2), '#FFD08A', 4.5, 'lantern'); pot(g, .32, -.24, 0, .15, q=1); pot(g, .70, -.26, 0, .12, q=1)
        board(g, -1.32, -.035, 1.45, .50, 'po_fix', None)
    with g.at((hx0 + hx1) / 2, hy0 + .01, 0): wall(g, (hx0 - hx1) / 2, (hx1 - hx0) / 2, 0, HUT - .14, Sw, rows=False, t=0, fit=(0, 3.0))      # 背巷一面
    for x, rz, y0_, y1_ in ((hx1, math.pi / 2, .02, hy1), (hx0, -math.pi / 2, .02, hy1)):
        with g.at(x, (y0_ + y1_) / 2, 0, rz=rz): c = (y1_ - y0_) / 2; wall(g, -c, c, 0, HUT - .14, Sw, rows=False, t=0, fit=(0, 3.0)); g.boxes([[-c, -.05, 0, c, 0, .34]], W('rubble'), 'yZ'); x == hx1 and (downpipe(g, .95, 0, HUT - .2, q=1), leafcard(g, -.6, -.04, 1.2, 1.1, 1.7, 'ivy', flip=True))
    g.bx(hx0 - .06, hy0, HUT - .14, hx1 + .10, hy1 + .14, HUT, W('concrete'), bev=.02); [pot(g, x, hy1 - .06, HUT, r, q=1) for x, r in ((-2.9, .13), (-2.5, .10), (-.35, .15))]; planter(g, -2.1, -1.0, hy1 - .22, hy1 + .06, HUT, 'flowers'); g.cyl(-.35, 2.05, HUT, .22, .46, 9, P('clay'), r2=.17); [g.lathe([(.11, 0), (.13, .035), (.10, .04), (.08, .012)], 8, P(c), True, x, 2.2, HUT) or g.disc(x, 2.2, HUT + .025, .095, 8, P(f)) for x, c, f in ((-2.75, 'red', 'potatoin'), (-2.42, 'sky', 'ice'))]      # 猫碗
    box_(g, -3.30, .85, HUT - .02, -3.26, 1.95, HUT, None) if False else None; p = [(-3.22, .85, HUT + .02), (-3.22, 1.95, HUT + .02), (-4.18, 1.95, zf(1.4) + .02), (-4.18, .85, zf(1.4) + .02)]; g.quad(*[(u, v, t + .02) for u, v, t in p[::-1]][::-1] if False else [(p[3][0], p[3][1], p[3][2] + .02), (p[0][0], p[0][1], p[0][2] + .02), (p[1][0], p[1][1], p[1][2] + .02), (p[2][0], p[2][1], p[2][2] + .02)], D('plank')); [g.quad(*q, D('beam_w')) for q in ([(-4.18, .85, zf(1.4) - .02), (-3.22, .85, HUT - .02), (-3.22, .85, HUT + .04), (-4.18, .85, zf(1.4) + .04)], [(-3.22, 1.95, HUT - .02), (-4.18, 1.95, zf(1.4) - .02), (-4.18, 1.95, zf(1.4) + .04), (-3.22, 1.95, HUT + .04)])]


def pwin(g, x0, x1, z0, z1, cell, lit):
    """贴在实墙上的小窗：外凸窗框、窗台、窗扇。"""
    S = D('beam_n'); pane(g, x0, x1, z0, z1, -.02, cell, lit); rim(g, x0, x1, z0, z1, .06, -.07, .0, S, bottom=False); g.boxes([[x0 - .10, -.13, z0 - .07, x1 + .10, 0, z0]], S, 'xXyzZ')


def ironstair(g, L_):
    """后墙外的铁梯：十八步，挂在三角托架上。"""
    n = 18; x0, x1 = -.8, 4.4; y0, y1 = .12, 1.24; rs, tr = (TOPZ - HUT) / n, (x1 - x0) / n; S, S2 = P('teal'), P('steel2'); k = (TOPZ - HUT) / (x1 - x0)
    g.boxes([[x0 + tr * i, y0, HUT + rs * (i + 1) - .035, x0 + tr * (i + 1) + .03, y1, HUT + rs * (i + 1)] for i in range(n - 1)], S2, 'xXZz')
    for y in (y0, y1):
        for yy, s in ((y - .02, -1), (y + .02, 1)): q = [(x0 - .10, yy, HUT - .10), (x1, yy, TOPZ - .16), (x1, yy, TOPZ + .05), (x0 - .10, yy, HUT + .12)]; g.quad(*(q if s < 0 else q[::-1]), S)
        g.quad((x0 - .1, y - .02, HUT + .12), (x0 - .1, y + .02, HUT + .12), (x1, y + .02, TOPZ + .05), (x1, y - .02, TOPZ + .05), S); g.quad((x0 - .1, y + .02, HUT - .10), (x0 - .1, y - .02, HUT - .10), (x1, y - .02, TOPZ - .16), (x1, y + .02, TOPZ - .16), S, ao=.8)
    g.boxes([[x1, y0 - .02, TOPZ - .16, 5.72, y1 + .02, TOPZ]], S, 'xXyYz'); g.quad((x1, y0, TOPZ + .004), (5.70, y0, TOPZ + .004), (5.70, y1, TOPZ + .004), (x1, y1, TOPZ + .004), S2)
    g.quad((4.44, -.15, TOPZ + .004), (5.44, -.15, TOPZ + .004), (5.44, .14, TOPZ + .004), (4.44, .14, TOPZ + .004), S2)
    r = [(x0 - .05, y1, HUT + 1.0), (x1, y1, TOPZ + .98), (5.70, y1, TOPZ + .98), (5.70, .05, TOPZ + .98)]; [g.tube([(a, b, c - d) for a, b, c in r], .024 if not d else .016, 4, S) for d in (0, .45)]; xs = np.linspace(x0, x1, 5); g.boxes([[x - .016, y1 - .016, HUT + k * (x - x0) + .02, x + .016, y1 + .016, HUT + k * (x - x0) + 1.0] for x in xs] + [[5.68, y - .02, TOPZ, 5.72, y + .02, TOPZ + .98] for y in (.10, y1)], S, 'xXyY')
    for x, z in ((1.2, HUT + k * 2.0 - .10), (3.2, HUT + k * 4.0 - .10), (5.1, TOPZ - .16)): g.boxes([[x - .03, 0, z - .06, x + .03, y1, z]], S2, 'xXYzZ'); g.tube([(x, .02, z - .95), (x, y1 - .15, z - .05)], .025, 4, S2)
    # 后墙上的零碎
    with g.at(2.8, 0, 0, rz=math.pi): pwin(g, .95, 1.75, 1.15, 2.05, CELLS[2], .7); pwin(g, -1.2, -.4, 3.0, 3.75, CELLS[0], .3); ac_bracket(g, -.95, 1.1, q=1); gaspipe(g, -2.2, .3, 2.6); meter(g, -1.75, 1.2); downpipe(g, 2.55, 0, 2.9, q=1); pot(g, .35, -.25, 0, .16, q=1); poster(g, .15, 1.15, 'po_3am', .46, y=-.012)
    L_.prop(g, 'crates', (3.35, .42, 0), math.pi)


def roofdeck(g, L_):
    """屋顶平台：在录像带店自己的坐标里。"""
    z = TOPZ; S = D('plank'); x0, x1, y0, y1, zd = -2.55, 1.15, .42, 3.55, z + .30
    g.boxes([[x0, y0, z, x1, y1, zd - .04]], D('beam_d'), 'xXyY'); n = 9; w = (x1 - x0) / n; [g.quad((x0 + w * i + .008, y0 - .02, zd), (x0 + w * (i + 1) - .008, y0 - .02, zd), (x0 + w * (i + 1) - .008, y1 + .02, zd), (x0 + w * i + .008, y1 + .02, zd), S) for i in range(n)]; g.quad((x0, y0, zd - .03), (x1, y0, zd - .03), (x1, y1, zd - .03), (x0, y1, zd - .03), D('beam_d'), ao=.6); g.boxes([[-1.1, y1 + .02, z, .4, y1 + .36, z + .15]], D('beam_w'), 'xXyYZ')
    # 长椅、猫屋、花盆、小桌
    bench(g, -.7, .72, zd, 1.7, .34, .42); g.boxes([[-2.45, 2.35, zd, -1.75, 3.05, zd + .55]], D('warm'), 'xXyY'); gable(g, -2.52, -1.68, 2.3, 3.1, zd + .55, 32, ov=.10, os_=.08, col='brick', wood=D('beam_w'), q=0, vent=False)
    with g.at(-1.75, 2.70, zd, rz=math.pi / 2): g.quad((-.18, -.008, .02), (.18, -.008, .02), (.18, -.008, .40), (-.18, -.008, .40), P('dkwood')); rim(g, -.18, .18, .02, .40, .04, -.03, .0, P('coral'), bottom=False); g.quad((-.16, -.012, .43), (.16, -.012, .43), (.16, -.012, .43 + .32 / aspect('rd_cat', 'print')), (-.16, -.012, .43 + .32 / aspect('rd_cat', 'print')), I('rd_cat'))
    g.lathe([(.30, .0), (.33, .06), (.26, .11), (.001, .09)], 10, P('coral'), True, -1.15, 2.95, zd); g.lathe([(.30, .012), (.31, .06)], 10, P('cream'), True, -1.15, 2.95, zd)      # 坐垫
    [g.lathe([(.11, 0), (.13, .035), (.10, .04), (.08, .012)], 8, P(c), True, x, 3.30, zd) or g.disc(x, 3.30, zd + .025, .095, 8, P(f)) for x, c, f in ((-1.45, 'yellow', 'meat2'), (-1.12, 'sky', 'ice'))]; g.lathe([(.001, .02), (.04, .03), (.02, .05), (.05, .06)], 5, P('sky'), True, -1.45, 3.30, zd)
    table(g, .75, 1.55, zd, .52, .52, .44); g.boxes([[.60, 1.46, zd + .44, .92, 1.64, zd + .64]], P('mint'), 'xXyYZ'); g.quad((.62, 1.452, zd + .46), (.80, 1.452, zd + .46), (.80, 1.452, zd + .62), (.62, 1.452, zd + .62), P('dark')); g.cyl(.86, 1.455, zd + .54, .03, .02, 6, P('gold')); g.tube([(.88, 1.6, zd + .64), (.98, 1.6, zd + 1.0)], .006, 3, P('steel')); cup(g, .62, 1.72, zd + .44, .035, .08, 'red')       # 收音机和一杯茶
    [pot(g, x, y, zz, r, q=2) for x, y, zz, r in ((-2.32, .72, zd, .17), (-2.05, .60, zd, .12), (.92, .66, zd, .16), (2.35, .55, z, .17), (2.05, .50, z, .13))]; planter(g, 1.45, 2.5, 3.9, 4.2, z, 'azalea')
    # 晒架：一排小鱼干
    X = np.linspace(-2.35, -.55, 8); g.tube([(-2.5, 5.35, z), (-2.5, 5.35, z + 1.55)], .025, 5, D('beam_w')); g.tube([(-.4, 5.35, z), (-.4, 5.35, z + 1.55)], .025, 5, D('beam_w')); g.tube([(-2.5, 5.35, z + 1.48), (-.4, 5.35, z + 1.48)], .010, 3, P('straw')); SF = F('gold2'); u0, v0, u1, v1 = SF.r
    for i, x in enumerate(X): zz = z + 1.32; [g.add([(x - .045, 5.35 + f * .004, zz - .11), (x + .045, 5.35 + f * .004, zz - .11), (x + .045, 5.35 + f * .004, zz + .11), (x - .045, 5.35 + f * .004, zz + .11)], [[0, 1, 2, 3]] if f < 0 else [[3, 2, 1, 0]], [[(u1, v0), (u1, v1), (u0, v1), (u0, v0)]] if f < 0 else [[(u0, v0), (u0, v1), (u1, v1), (u1, v0)]], SF.mat, wind=.15) for f in (-1, 1)]; g.tube([(x, 5.35, zz + .10), (x, 5.35, z + 1.48)], .004, 3, P('straw'))
    # 四角灯杆和灯泡
    C = [(-2.55, .30), (2.45, .30), (2.45, 4.9), (-2.55, 4.4)]; [g.tube([(x, y, z), (x, y, z + 2.45)], .028, 5, D('beam_w')) for x, y in C]; [bulbline(g, (*C[i], z + 2.40), (*C[j], z + 2.40), 5, .22, ('bulb', 'orange')) for i, j in ((0, 1), (1, 2), (2, 3), (3, 0))]; L_.lamp(g, (0, 1.6, z + 2.0), '#FFC987', 6.5, 'lantern'); lantern(g, 2.45, .62, z + 2.20, .16, .38, 'ln_fu', 9, tassel=True)
    g.tube([(2.45, .30, z + 2.26), (2.45, .66, z + 2.26)], .012, 4, P('iron')); antenna(g, -2.3, 6.2, z, 2.1); water_tank(g, .35, 5.9, z, 'steel'); board(g, 2.05, 6.80, z + .62, .60, 'rd_cat', None, rz=math.pi)
    L_.spot(g, 'cat_roof_item', 'item', '猫道尽头的铁盒', (.10, 2.75, zd)); g.boxes([[-.02, 2.95, zd, .24, 3.13, zd + .12]], P('gold'), 'xXyY') if False else None; L_.spot(g, 'cat_roof', 'cat', '屋顶的猫', (-1.15, 2.95, zd + .11), 0); L_.spot(g, 'roof_view', 'sit', '录像带店屋顶的长椅', (-.55, .72, zd + .42), 0)
    for a, b in (((-2.66, .14), (2.66, .14)), ((-2.66, .14), (-2.66, 6.86)), ((2.66, .14), (2.66, 6.86)), ((-2.66, 6.86), (GAP[0], 6.86)), ((GAP[1], 6.86), (2.66, 6.86))): g.cwall([(*a, z), (*b, z)], 1.45)
    g.cquad((x0 - .02, y0, zd), (x1, y0, zd), (x1, y1, zd), (x0 - .02, y1, zd)); g.cquad((x0, y1, zd), (x1, y1, zd), (x1, y1 + .62, z), (x0, y1 + .62, z)); g.cquad((x1, y0, zd), (x1, y0, z), (x1, y1, z), (x1, y1, zd)); g.cbox(-1.55, .5, zd, .15, .92, zd + .46); g.cbox(-2.55, 2.28, zd, -1.66, 3.12, zd + .9); g.cbox(.45, 1.25, zd, 1.05, 1.85, zd + .7); g.cbox(-.3, 5.2, z, 1.0, 6.6, z + 1.8); g.cbox(-2.6, 5.25, z, -.3, 5.45, z + 1.5)


def colliders(g):
    """猫道的碰撞：斜面、平台，两侧看不见的护边。"""
    h = 1.15; H = RW / 2; q = g.cquad; X, Y = -.8, 4.4
    q((2.95, 4.85, 0), (2.95, 5.95, 0), (.2, 5.95, 1.52), (.2, 4.85, 1.52)); q((.2, 4.85, 1.52), (.2, 5.95, 1.52), (.05, 5.95, 1.60), (.05, 4.85, 1.60)); g.cbox(-5.15, 4.75, 0, .20, 6.05, 1.60)
    [g.cwall([(2.95, y, 0), (.2, y, 1.52)], h) for y in (4.85, 5.95)]; [g.cwall([(2.95, y, -.0), (.2, y, .0)], 1.5) for y in (4.85, 5.95)]; g.cwall([(.2, 5.98, 1.6), (-5.12, 5.98, 1.6), (-5.12, 4.72, 1.6), (-5.12, 3.02, 2.52)], h); g.cwall([(.2, 4.82, 1.6), (-3.98, 4.82, 1.6), (-3.98, 3.02, 2.52)], h)
    q((-5.12, 4.75, 1.6), (-5.12, 3.02, 2.52), (-3.98, 3.02, 2.52), (-3.98, 4.75, 1.6)); g.cbox(-5.12, 3.02, 0, -3.98, 4.75, 1.62)
    zf = lambda y: 2.50 + (3.10 - y) * .115; q((-5.95, 3.10, zf(3.1)), (-5.95, -.95, zf(-.95)), (-3.28, -.95, zf(-.95)), (-3.28, 3.10, zf(3.1))); g.cbox(-5.95, -.9, 0, -3.30, 3.08, 2.40); g.cwall([(-5.12, 3.08, 2.52), (-5.92, 3.08, 2.52), (-5.92, -.8, 2.90)], h); g.cwall([(-3.98, 3.08, 2.52), (-3.30, 3.08, 2.52), (-3.30, 2.70, 2.55)], h + .55)
    q((-4.2, .85, zf(1.4)), (-3.2, .85, HUT), (-3.2, 1.95, HUT), (-4.2, 1.95, zf(1.4))); g.cbox(-3.30, .0, 0, .04, 2.74, HUT); g.cwall([(-3.30, 2.66, HUT), (.0, 2.66, HUT), (.0, 1.24, HUT)], h); g.cwall([(-3.3, 1.95, HUT), (-3.3, 2.66, HUT)], h); g.cwall([(-3.3, -.3, HUT), (-3.3, .85, HUT)], h); g.cwall([(-3.3, .12, HUT), (-1.0, .10, HUT)], h)
    q((X, .02, HUT), (X, 1.24, HUT), (Y, 1.24, TOPZ), (Y, .02, TOPZ)) if False else q((X, 1.24, HUT), (X, .0, HUT), (Y, .0, TOPZ), (Y, 1.24, TOPZ)); g.cwall([(0, 1.22, HUT), (X, 1.22, HUT)], .4) if False else None; g.cwall([(-.35, 1.22, HUT + .2), (Y, 1.22, TOPZ), (5.70, 1.22, TOPZ), (5.70, -.02, TOPZ)], h); q((Y, 1.24, TOPZ), (Y, -.4, TOPZ), (5.72, -.4, TOPZ), (5.72, 1.24, TOPZ)); g.cwall([(Y, .02, TOPZ), (4.42, -.16, TOPZ)], h) if False else None


def gateway(g, L_):
    """院口：两根矮柱、一块猫道牌。"""
    a, b = np.array([20.55, 22.75]), np.array([23.75, 23.55]); d = b - a; ln = np.linalg.norm(d)
    with g.at(m=frame((a + b) / 2, d, H0)):
        for s in (-1, 1): X = s * (ln / 2 - .28); g.bx(X - .17, -.17, 0, X + .17, .17, 2.35, W('brick'), bev=0, skip='z'); g.bx(X - .23, -.23, 2.35, X + .23, .23, 2.46, W('ashlar'), bev=.02); g.cbox(X - .17, -.17, 0, X + .17, .17, 3)
        g.tube([(-ln / 2 + .28, 0, 2.46), (-ln / 4, 0, 2.86), (0, 0, 3.0), (ln / 4, 0, 2.86), (ln / 2 - .28, 0, 2.46)], .028, 5, P('iron')); w = 1.15; h = w / aspect('rd_cat', 'print'); board(g, 0, -.02, 2.50, w, 'rd_cat', P('iron'), t=.04); g.quad((w / 2, .026, 2.50), (-w / 2, .026, 2.50), (-w / 2, .026, 2.50 + h), (w / 2, .026, 2.50 + h), I('rd_cat')); lantern(g, ln / 2 - .28, -.36, 2.30, .15, .36, 'ln_plain', 9, tassel=True); g.tube([(ln / 2 - .28, -.17, 2.36), (ln / 2 - .28, -.40, 2.36)], .014, 4, P('iron')); L_.lamp(g, (ln / 2 - .3, -.4, 2.0), '#FFB86A', 5, 'lantern'); pot(g, -ln / 2 + .75, .05, 0, .17, q=1)
        [paw(g, -.5 + .16 * (-1) ** k + .10 * k, -1.2 + .55 * k, .004, .15, .10) for k in range(8)]


def furnish(g, L_):
    """猫院的家什：晾衣绳、水龙头、纸箱、一棵樱花。"""
    g.tube([(1.1, 8.3, 0), (1.1, 8.3, 2.25)], .035, 5, P('steel2')); g.tube([(-3.4, 8.6, 0), (-3.4, 8.6, 2.25)], .035, 5, P('steel2')); laundry(g, -3.3, 1.0, 8.45, 2.2, dens=.9); L_.prop(g, 'sakura_young', (4.6, 8.2, 0)); L_.prop(g, 'bamboo', (-6.9, 5.2, 0)); L_.prop(g, 'pots', (-6.3, 3.4, 0), -math.pi / 2); L_.prop(g, 'boxes', (3.1, 3.2, 0), .4) if False else None
    g.boxes([[-6.75, 7.0, 0, -5.95, 7.55, .72]], W('concrete'), 'xXyY'); g.boxes([[-6.80, 6.95, .72, -5.90, 7.60, .78], [-6.68, 7.05, .74, -6.02, 7.49, .785]], P('stone1'), 'xXyYZ'); g.quad((-6.66, 7.08, .789), (-6.04, 7.08, .789), (-6.04, 7.47, .789), (-6.66, 7.47, .789), P('stone4')); g.tube([(-6.35, 7.62, 0), (-6.35, 7.62, 1.15), (-6.35, 7.42, 1.15), (-6.35, 7.40, 1.08)], .022, 5, P('brass')); g.cbox(-6.8, 6.95, 0, -5.9, 7.65, .9)
    for x, y, w, h, c, a in ((5.4, 5.6, .6, .5, 'card', .2), (5.9, 5.1, .5, .42, 'card', -.3), (5.6, 5.5, .45, .38, 'tan', .5)):
        zz = .5 if c == 'tan' else 0
        with g.at(x, y, zz, rz=a): g.boxes([[-w / 2, -w * .4, 0, w / 2, w * .4, h]], P(c), 'xXyYZ'); g.boxes([[-w * .42, -w * .4 - .004, h * .35, -w * .1, -w * .4 + .001, h * .75]], P('paper'), 'y')
    g.cbox(5.1, 4.8, 0, 6.2, 5.95, .9); L_.stand(g, (2.5, 2.7, 0), 2.7, 'stand', 'child'); L_.spot(g, 'cat_yard', 'cat', '猫院的橘猫', (1.3, 3.7, 0), 0); L_.spot(g, 'cat_sign', 'look', '猫道的第一只木箱', (3.6, 5.4, 0), math.pi / 2)


def build(g, L_):
    n = g.tris(); rep = {}
    def tick(k): nonlocal n; rep[k] = g.tris() - n; n = g.tris()
    with g.at(m=FR), g.tagged('catpath'):
        for k, f in (('yard', yard), ('stair', ironstair), ('furnish', furnish)):
            with seeded(g, 'cat' + k): f(g, L_)
            tick(k)
        colliders(g)
    c = _p3['c']
    with g.yaw(c[0], c[1], H0, _p3['yaw']), seeded(g, 'catdeck'), g.tagged('catpath'): roofdeck(g, L_)
    tick('deck')
    with seeded(g, 'catgate'), g.tagged('catpath'): gateway(g, L_)
    tick('gate'); return rep
