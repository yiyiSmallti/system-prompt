# -*- coding: utf-8 -*-
"""地面分区、围墙侧门、体育馆、食堂。"""
from world import *


# ===================== 地面 =====================
def ground(G):
    T = TR; cx, h = T['cx'], T['h']
    G.add('lawn', rect(-73, -73, 73, 73)); G.add('apron', rect(-73, -73, 73, 73), rect(-72.5, -72.65, 72.65, 72.43))      # 围墙中线以外铺石板，和外面的人行道平
    p = lambda *a: G.add('pave', rect(*a))
    # 道路和广场
    p(-73, -3.5, 7.4, 3.5); p(-4, -73, 4, -3.5); p(-73, -33, -4, -27); p(-73, 37, 12.5, 43); p(-35.6, 3.5, -30.4, 37)
    p(-30.4, 3.5, 6, 23.8); p(-24.5, -27, -4, -3.5); p(4, -20.5, 7.4, 20.5); p(6.4, 20.5, 12.6, 43); p(13.6, 43, 16.8, 66)
    p(7.4, -2.75, 16.8, 2.75); p(14, -27, 16.8, 27); p(-66, 28.3, -37, 37); p(-30, -65.2, -4, -60)
    p(4, -55, 34, -52); p(31, -52.1, 34, -50.9); p(38.6, -61, 41.4, -52); p(4, -33, 15.5, -31.4); p(5.6, -36, 7.2, -20.5); p(4, -26.6, 14.2, -19.4); p(38.6, 52, 41.4, 56.4)
    p(12.4, 20.5, 16.8, 27); p(-30.4, 23.4, -27, 26.1); p(-15, 32.9, -11.6, 37.2)
    G.add('pave', stadium(cx, 0, 26.7, h)); G.add('conc', rect(-30, -70.6, -8.5, -65.2)); G.add('conc', rect(-44, 31, -38, 36.6))
    for x, y, sx, sy, r in ((-4, -33, -1, -1, 2.2), (-4, -60, -1, 1, 1.6), (4, -33, 1, -1, 1.2), (-35.6, 37, -1, -1, 1.4), (-30.4, 37, 1, -1, 2.4), (-30.4, 43, 1, 1, .01),
                            (-24.5, -27, -1, 1, .01), (4, -52, 1, 1, 1.8), (38.6, -61, -1, 1, .01), (6.4, 37, -1, -1, 2.), (12.5, 43, 1, 1, .01)):
        if r > .05: G.add('pave', fillet(x, y, sx, sy, r))
    # 铺装嵌带
    b = lambda *a: G.add('band', rect(*a))
    for x in (-4, 3.62): b(x, -72.9, x + .38, -3.5)
    for i in range(8): b(-3.62, -69 + i * 9, 3.62, -68.66 + i * 9)
    for y in (-3.5, 3.12): b(-72.9, y, -4.2, y + .38)
    for i in range(7): b(-68 + i * 9, -3.12, -67.66 + i * 9, 3.12)
    for x in (-24.4, -18.4, -12.4, -6.4, -.4, 5.6): b(x, 3.9, x + .3, 23.8)
    for y in (9.6, 16.2): b(-30.4, y, 5.6, y + .3)
    # 路口的校徽：花和水波
    G.add('band', circle(0, 0, 3.9, 40)); G.add('navy', circle(0, 0, 3.5, 40)); G.add('cream', circle(0, 0, 3.2, 40)); G.add('navy', circle(0, 0, 3.0, 40))
    for i in range(5):
        a = radians(90 + 72 * i); c, s = cos(a), sin(a)
        q = [(1.02 + .92 * cos(t) - (.26 if abs(t) < .2 else 0), .56 * sin(t)) for t in [2 * pi * k / 16 - pi for k in range(16)]]
        G.add('pink', [(u * c - v * s, .55 + u * s + v * c) for u, v in q])
    G.add('yellow', circle(0, .55, .24, 10))
    for k, t in enumerate(('sky', 'cream')):
        y0 = -1.55 - k * .5
        w = sqrt(9 - y0 * y0) - .35
        top = [(x, y0 + .12 * sin(x * 3.2 + k)) for x in np.linspace(-w, w, 15)]
        G.add(t, [(x, y - .22) for x, y in top] + top[::-1])
    # 广场和前庭里的树池：草皮小岛，边石自动生成
    for x, y, r in TREEPITS: G.add('lawn', circle(x, y, r, 16))
    # 跑道
    G.add('track', rect(cx - T['r1'], -52, cx - T['r0'], 66)); G.add('track', stadium(cx, 0, T['r1'], h)); G.add('turf', stadium(cx, 0, T['r0'], h))
    for i in range(12): G.add('turf2' if i % 2 else 'turf', rect(cx - 13.5, -33 + i * 5.5, cx + 13.5, -27.5 + i * 5.5))
    for s in (-1, 1): G.add('dirt', [(cx + 2.7 * cos(t) * (1 + .16 * sin(3 * t + s)), 31.7 * s + 1.15 * sin(t) * (1 + .12 * cos(4 * t))) for t in [2 * pi * k / 18 for k in range(18)]])   # 门前踩秃的草
    lw = .035
    for k in range(T['lanes'] + 1):
        r = T['r0'] + k * T['lw']
        G.add('line', stadium(cx, 0, r + (lw if k else .06), h), stadium(cx, 0, r - (lw if k else 0), h)); G.add('line', rect(cx - r - lw, -52, cx - r + lw, 66))
    xa, xb = cx - T['r1'], cx - T['r0']
    G.add('line', rect(xa, 61.93, xb, 62.0)); G.add('line', rect(xa, -38.0, xb, -37.9))
    for r in range(2):
        for i in range(24):
            if (i + r) % 2: G.add('line', rect(xa + i * .3, -38.4 - r * .3, xa + i * .3 + .3, -38.1 - r * .3))
    for y in (12, 2): 
        for k in range(6): G.add('yellow', [(xb - 1.2 * k - .45, y), (xb - 1.2 * k - .75, y), (xb - 1.2 * k - .6, y - .4)])
    for k in range(6):                                              # 分道数字：百米起点、终点、对面直道
        for y, x, f in ((63.4, xb - .6 - 1.2 * k, 1), (-36.6, xb - .6 - 1.2 * k, 1), (20., cx + T['r0'] + .6 + 1.2 * k, -1), (8., xb - .6 - 1.2 * k, 1)):
            for loops, dx in glyphs(str(k + 1)): G.add('line', *[[(x - f * (p[0] + dx) * 1.0, y - f * p[1] * 1.15) for p in l] for l in loops])
    # 足球场线
    w = .05
    def fl(x0, y0, x1, y1): G.add('line', rect(x0 - w, y0 - w, x1 + w, y1 + w), rect(x0 + w, y0 + w, x1 - w, y1 - w))
    fl(cx - 13.5, -33, cx + 13.5, 33); G.add('line', rect(cx - 13.45, -w, cx + 13.45, w)); G.add('line', circle(cx, 0, 5 + w, 48), circle(cx, 0, 5 - w, 48)); G.add('line', circle(cx, 0, .16, 10))
    for s in (-1, 1):
        a, bb = sorted((33 * s, 26.5 * s)); fl(cx - 8, a, cx + 8, bb); a, bb = sorted((33 * s, 30.8 * s)); fl(cx - 4.2, a, cx + 4.2, bb); G.add('line', circle(cx, 28.4 * s, .13, 8))
        for q in (-1, 1):
            a0 = {(-1, -1): 0, (1, -1): 90, (1, 1): 180, (-1, 1): 270}[(q, s)]; o = arc(cx + 13.5 * q, 33 * s, .8, a0, a0 + 90, 6); n = arc(cx + 13.5 * q, 33 * s, .7, a0, a0 + 90, 6)
            G.add('line', o + n[::-1])
    # 跳远
    G.add('track', rect(27, 56.4, 57.6, 57.7)); G.add('line', rect(27, 56.36, 57.6, 56.43)); G.add('line', rect(27, 57.67, 57.6, 57.74)); G.add('line', rect(56.5, 56.43, 56.75, 57.67))
    G.add('conc', rect(57.6, 55.2, 67.2, 58.9)); G.add('sand', rect(58., 55.55, 66.8, 58.55))
    # 网球场
    tx, ty = -52.5, -45.75
    G.add('tgreen', rect(-69.5, -54.5, -35.5, -37)); G.add('tblue', rect(tx - 11.885, ty - 5.485, tx + 11.885, ty + 5.485))
    def tl(x0, y0, x1, y1): G.add('line', rect(tx + x0 - .035, ty + y0 - .035, tx + x1 + .035, ty + y1 + .035))
    for y in (-5.485, -4.115, 4.115, 5.485): tl(-11.885, y, 11.885, y)
    for x in (-11.885, 11.885): tl(x, -5.485, x, 5.485)
    for x in (-6.4, 6.4): tl(x, -4.115, x, 4.115)
    tl(-6.4, 0, 6.4, 0); tl(-11.885, 0, -11.6, 0); tl(11.6, 0, 11.885, 0)
    # 篮球半场（篮筐在南端，朝北）
    G.add('bbase', rect(9, -70, 25, -55.5)); hx, hy, by = 17., -67.6, -69.2
    a = math.degrees(math.asin((by + 2.99 - hy) / 6.75))
    three = lambda r: [(hx + r, by)] + arc(hx, hy, r, a, 180 - a, 30) + [(hx - r, by)]
    G.add('line', three(6.79)); G.add('bring', three(6.71)); G.add('line', rect(hx - 2.45, by, hx + 2.45, -63.4)); G.add('bkey', rect(hx - 2.38, by, hx + 2.38, -63.47))
    G.add('line', circle(hx, -63.4, 1.84, 28), circle(hx, -63.4, 1.77, 28)); G.add('line', arc(hx, hy, 1.29, 0, 180, 12) + arc(hx, hy, 1.22, 180, 0, 12))
    G.add('line', rect(9.5, by - .035, 24.5, by + .035)); G.add('line', rect(9.5, -56.235, 24.5, -56.165))
    for x in (9.5, 24.5): G.add('line', rect(x - .035, by, x + .035, -56.2))
    G.add('line', arc(hx, -56.2, 1.84, 180, 360, 14) + arc(hx, -56.2, 1.77, 360, 180, 14))
    # 单杠角、菜园小路
    G.add('gravel', rrect(30, -69.4, 48, -61, 1.2)); G.add('gravel', rect(-13.6, 43, -11.4, 70.4)); G.add('gravel', rect(-26.6, 57.2, 2.6, 59.4))
    # 建筑占地（不画地面）
    n = lambda *a: G.add('none', rect(*a))
    n(*GYM); n(-30.1, -20.5, -24.5, -9.5); n(-65.97, 5.5, -38, 28.03); n(-27.1, 23.9, 4.1, 33); n(7.4, -18.97, 13.55, -2.78); n(7.4, 2.78, 13.55, 18.97);      # 都比墙基往里收几厘米，墙根不露缝
    n(7.6, -30.9, 13.4, -26.6); n(*POOL)
    # 分块线和墙根的环境光圈
    for i in range(1, 18): q = -73 + 146 * i / 18; G.edge([(q, -73), (q, 73)]); G.edge([(-73, q), (73, q)])
    for x0, y0, x1, y1 in (GYM, (-66, 5.5, -38, 28.2), (-27.2, 23.9, 4.5, 33), (7.4, -19, 13.7, -2.75), (7.4, 2.75, 13.7, 19), (7.6, -30.9, 13.4, -26.6), POOL): G.ring(rect(x0 - .7, y0 - .7, x1 + .7, y1 + .7))
    for y in (-72, 71.6): G.edge([(-73, y), (73, y)])
    G.edge([(71.9, -73), (71.9, 73)]); G.edge([(-71.9, -73), (-71.9, 73)])


GYM = (-66.1, -24.6, -29.9, -5.4)
POOL = (-70.6, 45.9, -31.9, 71.1)
TREEPITS = [(-13, 13, 1.5), (-20.5, -8.2, 1.3), (-8.2, -8.2, 1.3), (-26.6, 8, 1.2), (2.6, 20.6, 1.2)]


def curbs(G, K, C):
    own = {(int(t[i]), int(t[(i + 1) % 3])) for t in G.T for i in range(3)}
    for i, j in sorted(own):                                         # 四周边线往下垂一圈裙边，和隔壁街区拼缝时不透光
        if (j, i) not in own: (ax, ay), (bx, by) = G.P[i], G.P[j]; K.poly([(ax, ay, G0 - .3), (bx, by, G0 - .3), (bx, by, G0), (ax, ay, G0)], 's:stone_s', vo='min')
    for P, closed in G.border({'lawn'}, HARD): K.sweep(CURB, [(x, y, G0) for x, y in P], 's:stone_s', closed, caps=False)
    for P, closed in G.border({'sand'}, None): K.sweep([(.0, -.08), (.0, .02), (-.02, .03), (-.12, .03), (-.12, -.08)][::1], [(x, y, G0) for x, y in P], 'p:white', closed, caps=False)
    C.box(-73, -73, -.6, 73, 73, G0, True)                           # 碰撞：一整块底板，抬高的草坪另铺


# ===================== 围墙和侧门 =====================
def pier(K, x, y, h=2.35, w=.62, ball=False):
    """石门墩：基座、柱身、线脚、四坡顶。"""
    K.cbox(x, y, G0 - .05, w + .14, w + .14, .5, 's:stone', .03, 'b', vo=G0 - .05); K.cbox(x, y, G0 + .45, w, w, h - .62, 's:stone', .025, 'bt', vo=G0 - .05)
    K.cbox(x, y, G0 + h - .19, w + .1, w + .1, .1, 's:stone_s', .02, vo='min'); K.cbox(x, y, G0 + h - .09, w + .22, w + .22, .13, 's:stone_s', .03, vo='min')
    K.cyl((x, y, G0 + h + .04), (x, y, G0 + h + .3), (w + .1) * .7071, .05, 4, 's:stone_s', '1', False, 45)
    if ball: K.ball(x, y, G0 + h + .36, .1, 's:stone_s', 8, 5)


def fence(K, C, p0, p1, seg=7.2, ends=(True, True), dens=.165):
    """石基座加铁艺栅栏，每段两头石墩。"""
    L_ = hypot(p1[0] - p0[0], p1[1] - p0[1]); n = max(1, round(L_ / seg)); d = ((p1[0] - p0[0]) / L_, (p1[1] - p0[1]) / L_)
    path = [(p0[0] + d[0] * t, p0[1] + d[1] * t, G0) for t in sorted({0, L_, *[L_ * i / n + q for i in range(n) for q in (.42, 1.1, L_ / n - 1.1, L_ / n - .42)]})]      # 石墩两侧加线，暗角只留在墩子边上
    K.sweep([(.17, -.06), (.17, .1), (.17, .6)], path, 's:stone'); K.sweep([(-.17, .6), (-.17, .1), (-.17, -.06)], path, 's:stone')
    K.sweep([(.17, .58), (.23, .62), (.23, .7), (.19, .74), (-.19, .74), (-.23, .7), (-.23, .62), (-.17, .58)], [path[0]] + [q for i, q in enumerate(path[1:-1]) if i % 4 in (0, 3)] + [path[-1]], 's:stone_s', caps=False)
    for i in range(n + 1):
        if (i == 0 and not ends[0]) or (i == n and not ends[1]): continue
        t = i / n; pier(K, p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t)
    at = lambda t, z: (p0[0] + d[0] * t, p0[1] + d[1] * t, z)
    for i in range(n):
        a, b = L_ * i / n + (.3 if i or ends[0] else 0), L_ * (i + 1) / n - (.3 if i < n - 1 or ends[1] else 0)      # 没有石墩的那头直接插进门柱
        for z, h in ((.98, .05), (1.98, .05), (2.1, .035)): K.beam(at(a, G0 + z), at(b, G0 + z), .035, h, 'p:iron', caps=False)
        m = 3
        for j in range(1, m):
            q = at(a + (b - a) * j / m, 0); K.cbox(q[0], q[1], G0 + .74, .07, .07, 1.58, 'p:iron', 0, 'b'); K.lathe([(.055, 0), (.06, .04), (.02, .07), (.045, .1), (.05, .14), (0, .2)], 6, 'p:gold', q[0], q[1], G0 + 2.32)
        K.bars(at(a, 0), at(b, 0), int((b - a) / dens), G0 + .8, G0 + 2.18, .011, 'p:iron', .1)
    q = (-d[1] * .2, d[0] * .2)
    C.prism([(p0[0] + q[0], p0[1] + q[1]), (p0[0] - q[0], p0[1] - q[1]), (p1[0] - q[0], p1[1] - q[1]), (p1[0] + q[0], p1[1] + q[1])], -.3, 4.)


def gate_leaf(K, w=3.55, h=2.35):
    """一扇铁门：从铰链 (0,0) 沿 +x 伸出，弧顶、卷花圈、尖头。局部坐标。"""
    top = lambda x: h + .42 * (x / w) ** 1.6
    K.cbox(.05, 0, .06, .09, .09, h + .3, 'p:iron', .01); K.cbox(w - .05, 0, .06, .08, .08, top(w) - .02, 'p:iron', .01)
    for z in (.1, .95, 1.12): K.beam((.05, 0, z), (w - .05, 0, z), .045, .055, 'p:iron', caps=False)
    n = 10
    for i in range(n):
        x0, x1 = .05 + (w - .1) * i / n, .05 + (w - .1) * (i + 1) / n
        K.beam((x0, 0, top(x0) - .12), (x1, 0, top(x1) - .12), .045, .055, 'p:iron', caps=False); K.beam((x0, 0, top(x0) - .42), (x1, 0, top(x1) - .42), .035, .04, 'p:iron', caps=False)
        xm, zm = (x0 + x1) / 2, top((x0 + x1) / 2) - .27
        with K.at(xm, 0, zm, 0, 90): K.lathe([(.11, -.014), (.125, 0), (.11, .014), (.095, 0), (.11, -.014)], 8, 'p:gold', smooth=False)
        with K.at(xm, 0, 1.035, 0, 90): K.lathe([(.055, -.012), (.068, 0), (.055, .012), (.042, 0), (.055, -.012)], 6, 'p:iron', smooth=False)
    m = 24
    for i in range(m):
        x = .05 + (w - .1) * (i + .5) / m; K.bars((x, 0), (x + .01, 0), 1, .1, top(x) - .1, .012, 'p:iron', 0); 
        K.lathe([(.013, 0), (.03, .06), (0, .16)], 4, 'p:gold' if i % 3 == 1 else 'p:iron', x, 0, top(x) - .1, smooth=False)
    K.box(.09, -.015, .13, w - .09, .015, .36, 'p:iron', 0)
    K.ball(w - .05, 0, top(w) + .1, .055, 'p:gold', 6, 4); K.cyl((w - .02, -.05, 1.3), (w - .02, .05, 1.3), .05, n=8, skin='p:gold', caps='01')


def boundary(K, C, L):
    # 南边：侧门
    for s in (-1, 1):
        x = 4.35 * s; y = -72.2; w = 1.2
        K.cbox(x, y, G0 - .05, 1.5, 1.5, .42, 's:stone', .04, 'b', vo=G0 - .05); K.cbox(x, y, G0 + .37, 1.36, 1.36, .16, 's:stone_s', .05, 'b', vo='min')
        K.cbox(x, y, G0 + .53, w, w, 2.42, 's:stone', .03, 'bt', vo=G0 - .05)
        for z, q, h in ((2.86, 1.3, .1), (2.96, 1.44, .12), (3.08, 1.56, .14), (3.22, 1.36, .1)): K.cbox(x, y, G0 + z, q, q, h, 's:stone_s', .03, vo='min')
        for yaw in (0, 180, 90 * -s):                                # 柱面凹框
            with K.at(x, y, 0, yaw):
                f = w / 2 + .03
                for a, b, c, d in ((-.44, .76, .44, .84), (-.44, 2.72, .44, 2.8), (-.44, .84, -.36, 2.72), (.36, .84, .44, 2.72)): K.box(a, -f, G0 + b, c, -f + .04, G0 + d, 's:stone_s', .01, 'n', vo='min')
        with K.at(x, y - .6, 0): K.sign(-.25, G0 + .8, .25, G0 + 2.7, 'prop/gate' if s < 0 else 'prop/gate2', 0, .05, 'p:gold2', back=False) if s < 0 else K.sign(-.24, G0 + 1.2, .24, G0 + 2.45, 'prop/gate2', 0, .05, 'p:gold2')
        with K.at(x, y + .6, 0, 180): K.sign(-.36, G0 + 1.5, .36, G0 + 2.22, 'prop/crest', 0, .04, 'p:gold2')
        lantern(K, L, x, y, G0 + 3.32, 1.15); C.cbox(x, y, -.2, 1.5, 1.5, 4.5)
        with K.at(3.72 * s, -71.7, G0, 90 + 5 * -s): gate_leaf(K)
        with C.at(3.72 * s, -71.7, G0, 90 + 5 * -s): C.box(0, -.06, 0, 3.55, .06, 3.)
    fence(K, C, (-72.7, -72.65), (-4.9, -72.65), ends=(True, False)); fence(K, C, (4.9, -72.65), (72.65, -72.65), ends=(False, True))
    fence(K, C, (72.65, -72.65), (72.65, 72.5), ends=(False, True))
    # 北边：白墙、石基座、藏青瓦顶、壁柱
    with K.at(-73, 72.35, 0, 0):
        W = 145.3; H = 2.35
        cuts = [i * W / 24 for i in range(25)]
        for y, yaw in ((0, 0), (.16, 180)):                          # 里外两面一样
            with K.at(W if yaw else 0, y, 0, yaw):
                K.wall(.05, W - .05, G0 - .05, .72, 's:stone', y=-.08, cuts=cuts, vo=G0 - .05); K.poly([(.05, -.08, .72), (W - .05, -.08, .72), (W - .05, 0, .78), (.05, 0, .78)], 's:stone_s', vo='min'); K.wall(.05, W - .05, .78, H, 's:plaster', cuts=cuts)
                for i in range(25):
                    x = min(W - .2, max(.2, i * W / 24)); K.box(x - .19, -.17, G0 - .05, x + .19, 0, H, 's:stone_s', .02, 'nbt', vo=0)
        K.poly([(0, -.32, H - .02), (0, 0.42, H - .02), (W, .42, H - .02), (W, -.32, H - .02)], 'p:white'); K.poly([(0, -.32, H - .02), (W, -.32, H - .02), (W, -.32, H + .07), (0, -.32, H + .07)], 'p:navyd'); K.poly([(W, .42, H - .02), (0, .42, H - .02), (0, .42, H + .07), (W, .42, H + .07)], 'p:navyd')
        K.poly([(0, -.32, H + .07), (W, -.32, H + .07), (W, .02, H + .36), (0, .02, H + .36)], 's:tileroof', vo='min'); K.poly([(W, .42, H + .07), (0, .42, H + .07), (0, .06, H + .36), (W, .06, H + .36)], 's:tileroof', vo='min')
        K.slab([(-.05, H + .33), (.13, H + .33), (.13, H + .42), (.04, H + .47), (-.05, H + .42)], 0, W, 'p:navyd')
        K.slab([(-.32, H - .02), (.42, H - .02), (.42, H + .07), (.06, H + .36), (.02, H + .36), (-.32, H + .07)], 0, W, 'p:white', skip=range(6)); K.slab([(0, G0 - .05), (.16, G0 - .05), (.16, H), (0, H)], .01, W - .01, 's:stone_s', skip=range(4))      # 两端封头
    C.box(-73, 72.2, -.3, 73, 73, 4.)
    # 西边：矮石墙加树篱，三个口子
    segs = [(-72.6, -33.4), (-26.6, -3.4), (3.4, 36.6), (43.4, 72.3)]
    for a, b in segs:
        m = round((b - a) / 7); path = [(-72.5, t, G0) for t in (a, a + .5, a + 1.2, *[a + (b - a) * i / m for i in range(1, m)], b - 1.2, b - .5, b)]
        K.sweep([(.2, -.06), (.2, .1), (.2, .5), (.26, .54), (.26, .62), (-.26, .62), (-.26, .54), (-.2, .5), (-.2, .1), (-.2, -.06)], path, 's:stone', caps=False)
        hedge_run(K, (-72.5, a + .3), (-72.5, b - .3), G0 + .6, .62, .74); C.box(-72.85, a, -.3, -72.1, b, 4.)
    for y in (-33.35, -26.65, -3.35, 3.35, 36.65, 43.35):
        x = -72.5; pier(K, x, y, 1.9, .66, True); C.cbox(x, y, -.3, .8, .7, 4.)
    for y in (-26.65, 3.35, 43.35):
        with K.at(-72.5 + .33, y, 0, 90): K.sign(-.42, G0 + 1.0, .42, G0 + 1.27, 'prop/arrow_w', 0, .03, 'p:white', back=True)


def hedge_run(K, p0, p1, z, w, h, sw=.12, step=4.):
    """修剪过的树篱：叶子条贴图，上沿参差，顶上再立一层插片。"""
    L_ = hypot(p1[0] - p0[0], p1[1] - p0[1]); d = ((p1[0] - p0[0]) / L_, (p1[1] - p0[1]) / L_); q = (d[1], -d[0])
    at = lambda t, o, zz: (p0[0] + d[0] * t + q[0] * o, p0[1] + d[1] * t + q[1] * o, zz)
    n = max(1, round(L_ / step))
    for i in range(n):
        a, b = L_ * i / n, L_ * (i + 1) / n
        for s in (1, -1):
            t0, t1 = (a, b) if s > 0 else (b, a)
            K.poly([at(t0, s * w * .5, z), at(t1, s * w * .5, z), at(t1, s * w * .46, z + h), at(t0, s * w * .46, z + h)], 'k:hedge', sw=[0, 0, sw, sw], uvm=[(t0, 0), (t1, 0), (t1, 1), (t0, 1)])
        K.poly([at(a, w * .47, z + h * .86), at(b, w * .47, z + h * .86), at(b, -w * .47, z + h * .86), at(a, -w * .47, z + h * .86)], 'k:hedge', sw=sw, uvm=[(a, .1), (b, .1), (b, .8), (a, .8)])
        K.sheet([at(a, .02, z + h * .5), at(b, .02, z + h * .5), at(b, 0, z + h * 1.1), at(a, 0, z + h * 1.1)], 'k:hedge', .01, [0, 0, sw * 2, sw * 2], uvm=[(a + 1.3, .3), (b + 1.3, .3), (b + 1.3, 1), (a + 1.3, 1)])
    for t, s in ((0, -1), (L_, 1)):
        P = [at(t, -w * .5, z), at(t, w * .5, z), at(t, w * .46, z + h), at(t, -w * .46, z + h)]
        K.poly(P if s < 0 else P[::-1], 'k:hedge', uvm=[(0, 0), (w, 0), (w, 1), (0, 1)] if s < 0 else [(0, 1), (w, 1), (w, 0), (0, 0)])


# ===================== 体育馆 =====================
def trophy(K, x, y, z, h, kind=0, skin='p:gold'):
    with K.at(x, y, z, k=h):
        K.cbox(0, 0, 0, .34, .34, .16, 'p:woodd', 0, 'b')
        if kind == 0:
            K.lathe([(.1, .16), (.05, .22), (.045, .42), (.1, .47), (.2, .6), (.23, .8), (.25, .98), (.21, .98), (.17, .66)], 8, skin)
            for s in (-1, 1): K.tube([(s * .2, 0, .9), (s * .36, 0, .84), (s * .33, 0, .64), (s * .18, 0, .58)], .025, 4, skin, caps=False)
        elif kind == 1:
            K.lathe([(.11, .16), (.04, .24), (.04, .5), (.09, .54)], 6, skin); K.ball(0, 0, .74, .19, skin, 8, 5)
        else:
            K.lathe([(.12, .16), (.12, .5), (.09, .52)], 6, 'p:navy'); K.lathe([(.05, .52), (.1, .62), (.05, .78), (.0, 1.)], 5, skin, smooth=False)


def gym(K, C, L, A_):
    x0, x1, y0, y1, a, ze, rise = -66., -30., -24.5, -5.5, 9.5, 8.3, 3.7
    R = (a * a + rise * rise) / (2 * rise); zc = ze + rise - R; yc = -15.
    zz = lambda t: zc + sqrt(max(0, R * R - t * t))                  # t 离中线的距离
    B = 4.5
    for side in (0, 1):                                              # 两条长边
        with K.at(*((x0, y0, 0, 0) if side == 0 else (x1, y1, 0, 180))):
            low = [(i * B + 1.45, i * B + 3.05, .42, .92) for i in range(8)]; big = [(i * B + .72, i * B + 3.78, 3.3, 7.05) for i in range(8)]
            cuts = [i * B for i in range(1, 8)]
            K.wall(0, 36, G0 - .05, 1.25, 's:stone', low, -.12, .2, 's:stone_s', cuts, vo=G0 - .05); K.poly([(0, -.12, 1.25), (36, -.12, 1.25), (36, 0, 1.36), (0, 0, 1.36)], 's:stone_s', vo='min')
            K.wall(0, 36, 1.36, 8.1, 's:plaster', big, 0, .2, 'p:offwhite', cuts, (2.4,))
            for i in range(8):
                u = i * B
                K.window(u + .72, 3.3, u + 3.78, 7.05, 'gym', 4, 5, .12, .09, .08, .045, 'p:white', None)
                K.box(u + .6, -.12, 3.12, u + 3.9, .13, 3.308, 's:stone_s', .03, 'n', vo='min'); K.box(u + .6, -.08, 7.05, u + 3.9, 0, 7.3, 's:stone_s', .02, 'n', vo='min')
                K.poly([(u + 1.45, .06, .42), (u + 3.05, .06, .42), (u + 3.05, .06, .92), (u + 1.45, .06, .92)], 'c:window/low', b=K.rnd.random())
                for k in range(4): K.box(u + 1.45, .0, .47 + k * .12, u + 3.05, .03, .50 + k * .12, 'p:grey2', 0, 'nbew')
                K.box(u + .31, -.035, 2.52, u + 4.19, 0, 2.74, 'p:navy', 0, 'new'); K.box(u + .31, -.03, 2.42, u + 4.19, 0, 2.48, 'p:pink2', 0, 'new')
            for i in range(9):                                       # 扶壁
                u = i * B; u0, u1 = (u - .31, u + .31) if 0 < i < 8 else ((-.12, .5) if i == 0 else (35.5, 36.12))
                K.slab([(0, G0 - .05), (-.78, G0 - .05), (-.78, .6), (-.66, .74), (-.66, 3.9), (-.34, 4.6), (-.34, 7.35), (0, 7.75)], u0, u1, 's:stone', skip=(7,))
                K.box(u0 - .05, -.74, 3.78, u1 + .05, -.3, 3.92, 's:stone_s', .02, 'n', vo='min')
            # 檐沟、落水管、壁灯
            e = a + .8; ye = -(e - a) - .02
            K.sweep([(-.09, .06), (-.09, -.03), (-.05, -.09), (.05, -.09), (.09, -.03), (.09, .06), (.06, .06), (.05, -.04), (-.05, -.04), (-.06, .06), (-.09, .06)], [(-.7, ye - .06, zz(e) - .06), (36.7, ye - .06, zz(e) - .06)], 'p:grey1')
            for u in (2.2 - 1.72 + .0, 13.96, 22.96, 35.0): downpipe(K, u + .32, G0, zz(e) - .15, -.06, top=.72)
            for i in (1, 4, 7): lampwall(K, L if i != 4 else None, i * B, 3.2, -.66)
            if side == 0:
                for u in (6.4, 7.6, 24.6): acunit(K, u, G0 + .12, -.35, bracket=False, pipe=2.2); K.cbox(u, -.62, G0 - .02, 1., .5, .14, 's:conc', .02, 'b')
                meterbox(K, 33.2, 1.45); K.box(28.6, -.42, G0 + .3, 29.3, -.12, 1.32, 'p:red', .03, 'n'); K.box(28.7, -.435, .7, 29.2, -.42, 1.1, 'p:redd', 0, 'n')
    # 山墙
    for side in (0, 1):
        with K.at(*((x0, y1, 0, -90) if side == 0 else (x1, y0, 0, 90))):
            hole = [(8.5, 10.5, G0 + .02, 2.45)] if side == 0 else []
            K.wall(0, 19, G0 - .05, 1.25, 's:stone', [(h[0], h[1], h[2], 1.25) for h in hole], -.12, 0, cuts=(4, 15), vo=G0 - .05); K.poly([(0, -.12, 1.25), (19, -.12, 1.25), (19, 0, 1.36), (0, 0, 1.36)], 's:stone_s', vo='min') if side else None
            if side == 0:
                for q0, q1 in ((0, 8.5), (10.5, 19)): K.poly([(q0, -.12, 1.25), (q1, -.12, 1.25), (q1, 0, 1.36), (q0, 0, 1.36)], 's:stone_s', vo='min')
            arcz = [(9.5 - t, zz(t) - .05) for t in np.linspace(-9.5, 9.5, 21)]
            outer = [(0, 1.25), (19, 1.25)] + arcz
            acx, acz, ar = 9.5, 5.5, 4.3
            win = [(acx + ar, 4.75), *arc(acx, acz, ar, 0, 180, 18), (acx - ar, 4.75)]
            loops = [outer, win] + [[(h[0], 1.25), (h[1], 1.25), (h[1], h[3]), (h[0], h[3])] for h in hole]
            g = ar + .57; trim = [[(acx + g + .06, 4.38), (acx + g + .06, 5.54), *arc(acx, acz, g, 0, 180, 18), (acx - g - .06, 5.54), (acx - g - .06, 4.38), (acx + g + .06, 4.38)],
                                  [(acx - .31, acz + g - .1), (acx - .31, acz + ar + .76), (acx + .31, acz + ar + .76), (acx + .31, acz + g - .1)], [(9.5 - t, zz(t) - .62) for t in np.linspace(-9.1, 9.1, 21)],
                                  [(acx + g + .42, 4.05), *arc(acx, acz, g + .42, 0, 180, 18), (acx - g - .42, 4.05), (acx + g + .42, 4.05)], [(9.5 - t, zz(t) - 1.25) for t in np.linspace(-8.9, 8.9, 21)]]      # 贴着石券、檐口各加两圈线，暗角只留在线条底下
            for t in fill(loops, trim + [[(-1, z), (20, z)] for z in (1.42, 2.4, 2.76, 4, 6, 8, 10)] + [[(x, 0), (x, 13)] for x in (.72, 1.9, 3.6, 5.6, 7.4, 9.5, 11.6, 13.4, 15.4, 17.1, 18.28)]): K.poly([(p[0], 0, p[1]) for p in t], 's:plaster')
            # 扇形大窗
            for t in fill([win]): K.poly([(p[0], .16, p[1]) for p in t], 'c:window/arch', uvm=[((p[0] - acx + ar) / (2 * ar), (p[1] - 4.75) / (ar + .75)) for p in t], b=.74 + side * .04)      # 夜里和门厅一起亮，「体育馆」三个字才有剪影
            W2 = win + [win[0]]
            for p, q in zip(W2, W2[1:]): K.poly([(q[0], 0, q[1]), (p[0], 0, p[1]), (p[0], .16, p[1]), (q[0], .16, q[1])][::-1], 'p:offwhite')
            for r0, r1, y_, sk in ((ar - .12, ar, .05, 'p:white'), (2.3, 2.38, .07, 'p:white')):
                o, i_ = arc(acx, acz, r1, 0, 180, 18), arc(acx, acz, r0, 0, 180, 18)
                for k in range(18): K.poly([(o[k][0], y_, o[k][1]), (o[k + 1][0], y_, o[k + 1][1]), (i_[k + 1][0], y_, i_[k + 1][1]), (i_[k][0], y_, i_[k][1])], sk)
            for k in range(1, 8): K.beam((acx + 2.3 * cos(pi * k / 8), .1, acz + 2.3 * sin(pi * k / 8)), (acx + 4.25 * cos(pi * k / 8), .1, acz + 4.25 * sin(pi * k / 8)), .07, .07, 'p:white', False, (0, 1, 0))
            for k in (2, 4, 6): K.beam((acx, .1, acz), (acx + 2.3 * cos(pi * k / 8), .1, acz + 2.3 * sin(pi * k / 8)), .07, .07, 'p:white', False, (0, 1, 0))
            K.bar(acx - ar, acz - .05, acx + ar, acz + .05, .04, .1, 'p:white'); K.bar(acx - ar, 4.75, acx + ar, 4.86, .04, .1, 'p:white')
            for k in (-2.15, 0, 2.15): K.bar(acx + k - .035, 4.86, acx + k + .035, acz, .06, .08, 'p:white')
            o, i_ = arc(acx, acz, ar + .5, 0, 180, 18), arc(acx, acz, ar, 0, 180, 18)       # 石券
            for k in range(18):
                K.poly([(o[k][0], -.12, o[k][1]), (o[k + 1][0], -.12, o[k + 1][1]), (i_[k + 1][0], -.12, i_[k + 1][1]), (i_[k][0], -.12, i_[k][1])], 's:stone_s', uvm=[(k * .76, .5), (k * .76 + .76, .5), (k * .76 + .76, 0), (k * .76, 0)])
                K.poly([(o[k + 1][0], -.12, o[k + 1][1]), (o[k][0], -.12, o[k][1]), (o[k][0], 0, o[k][1]), (o[k + 1][0], 0, o[k + 1][1])], 'p:stone'); K.poly([(i_[k][0], -.12, i_[k][1]), (i_[k + 1][0], -.12, i_[k + 1][1]), (i_[k + 1][0], 0, i_[k + 1][1]), (i_[k][0], 0, i_[k][1])], 'p:stone')
            for s in (-1, 1): K.box(acx + s * (ar + .25) - .3, -.16, 4.55, acx + s * (ar + .25) + .3, 0, 5.5, 's:stone_s', .02, 'n', vo='min')
            K.box(acx - .28, -.2, acz + ar - .05, acx + .28, 0, acz + ar + .72, 's:stone_s', .03, 'n', vo='min'); K.box(acx - ar - .6, -.16, 4.42, acx + ar + .6, .1, 4.62, 's:stone_s', .03, 'n', vo='min')
            for u in (0, 18.3): K.box(u, -.3, G0 - .05, u + .7, 0, 8.1, 's:stone', .03, 'nb', vo=G0 - .05)
            if side == 0: K.box(.7, -.035, 2.52, 8.1, 0, 2.74, 'p:navy', 0, 'new'); K.box(10.9, -.035, 2.52, 18.3, 0, 2.74, 'p:navy', 0, 'new'); K.box(.7, -.03, 2.42, 8.1, 0, 2.48, 'p:pink2', 0, 'new'); K.box(10.9, -.03, 2.42, 18.3, 0, 2.48, 'p:pink2', 0, 'new')
            if side == 0:
                with K.at(9.5, 0, 0):                                # 西侧双开铁门、石门套、雨棚、灯
                    for s in (-1, 1): K.box(min(s * 1., s * 1.24), -.18, G0 - .05, max(s * 1., s * 1.24), .12, 2.45, 's:stone_s', .02, 'b', vo=0)
                    K.box(-1.32, -.2, 2.45, 1.32, .12, 2.74, 's:stone_s', .03, vo='min')
                    K.box(-1.12, -.1, G0, 1.12, .02, G0 + .06, 's:conc', 0, 'nb'); K.bar(-1., G0 + .02, -.92, 2.45, -.02, .2, 'p:navyd'); K.bar(.92, G0 + .02, 1., 2.45, -.02, .2, 'p:navyd'); K.bar(-.92, 2.36, .92, 2.45, -.02, .2, 'p:navyd')
                    for s in (-1, 1):
                        K.box(min(0, s * .92) + .01, .06, G0 + .05, max(0, s * .92) - .01, .1, 2.36, 'p:navy2', .012, 'n'); K.box(s * .46 - .2, .045, 1.45, s * .46 + .2, .06, 2.05, 'p:navyd', 0, 'n'); K.poly([(s * .46 - .16, .04, 1.49), (s * .46 + .16, .04, 1.49), (s * .46 + .16, .04, 2.01), (s * .46 - .16, .04, 2.01)], 'c:window/door', b=.3)
                        K.box(s * .12 - .02, .0, 1.0, s * .12 + .02, .06, 1.3, 'p:silver', 0, 'n')
                    K.slab([(0, 2.78), (-1.3, 2.7), (-1.3, 2.82), (0, 3.02)], -1.5, 1.5, 'p:navy'); lampwall(K, L, 1.75, 2.3)
                    for s in (-1, 1): K.beam((s * 1.3, -.02, 3.35), (s * 1.3, -1.2, 2.82), .03, .03, 'p:iron', caps=False)
                for u in (3.1, 15.9): K.sign(u - .36, 1.45, u + .36, 2.3, 'prop/rule' if u < 9 else 'prop/ps_b', 0, .03, 'p:grey1')
                meterbox(K, 17.4, 1.42)
            # 封檐板：沿弧线的白边，加挑出的底面
            T = np.linspace(-(a + .8), a + .8, 25)
            for t0, t1 in zip(T, T[1:]):
                A0, A1 = (9.5 + t0, zz(t0)), (9.5 + t1, zz(t1))
                K.poly([(A0[0], -.72, A0[1] - .36), (A1[0], -.72, A1[1] - .36), (A1[0], -.72, A1[1] + .04), (A0[0], -.72, A0[1] + .04)], 'p:white', zr=(7, 12.2)); K.poly([(A0[0], -.745, A0[1] - .06), (A1[0], -.745, A1[1] - .06), (A1[0], -.745, A1[1] + .07), (A0[0], -.745, A0[1] + .07)], 'p:navy2', zr=(7, 12.2))
                K.poly([(A0[0], 0.05, A0[1] - .3), (A1[0], .05, A1[1] - .3), (A1[0], -.72, A1[1] - .36), (A0[0], -.72, A0[1] - .36)], 'p:offwhite')
                for e, (u, v), k in ((t0 == T[0], A0, 1), (t1 == T[-1], A1, -1)):      # 两头封口
                    if e: K.poly([(u, .05, v - .3), (u, -.745, v - .36), (u, -.745, v + .03), (u, .05, v + .03)][::k], 'p:white')
    # 拱顶：板面加立边
    T = np.linspace(-(a + .8), a + .8, 21)
    for t0, t1 in zip(T, T[1:]):
        P = [(x0 - .74, yc + t0, zz(t0) + .03), (x1 + .74, yc + t0, zz(t0) + .03), (x1 + .74, yc + t1, zz(t1) + .03), (x0 - .74, yc + t1, zz(t1) + .03)]
        g = 9001; K.poly(P, 's:metal', g, uvm=[(0, 0), (37.48, 0), (37.48, 1), (0, 1)])
        for i in range(26):
            x = x0 - .7 + i * (37.4 / 25); d = .03
            q = [(x - d, yc + t0, zz(t0) + .03), (x - d, yc + t1, zz(t1) + .03), (x + d, yc + t0, zz(t0) + .03), (x + d, yc + t1, zz(t1) + .03)]
            up = lambda p, t: (x, p[1], p[2] + .09)
            K.poly([q[1], q[0], up(q[0], t0), up(q[1], t1)], 'p:navy2', zr=(6, 14)); K.poly([q[2], q[3], up(q[1], t1), up(q[0], t0)], 'p:navy2', zr=(6, 14))
            if t0 == T[0]: K.poly([q[0], q[2], up(q[0], t0)], 'p:navy2')
            if t1 == T[-1]: K.poly([q[3], q[1], up(q[1], t1)], 'p:navy2')
    for s in (-1, 1):                                                # 檐口底面和封边
        t0, t1 = s * a, s * (a + .8); P = [(x0 - .72, yc + t0, zz(t0) - .3), (x1 + .72, yc + t0, zz(t0) - .3), (x1 + .72, yc + t1, zz(t1) - .2), (x0 - .72, yc + t1, zz(t1) - .2)]
        K.poly(P if s < 0 else P[::-1], 'p:offwhite'); Q = [(x0 + .05, yc + t1, zz(t1) - .2), (x1 - .05, yc + t1, zz(t1) - .2), (x1 - .05, yc + t1, zz(t1) + .03), (x0 + .05, yc + t1, zz(t1) + .03)]
        K.poly(Q if s < 0 else Q[::-1], 'p:navyd')
    with K.at(-48, yc, 0):                                           # 屋脊气楼
        zt = zz(1.1); K.box(-11, -1.15, zt - .2, 11, 1.15, zt + .85, 'p:white', 0, 'tb')
        for s in (-1, 1):
            for k in range(4): K.box(-10.7, s * 1.15 - .03, zt + .12 + k * .17, 10.7, s * 1.15 + .03, zt + .2 + k * .17, 'p:grey2', 0, 'n' if s < 0 else 's')
        K.slab([(-1.55, zt + .8), (1.55, zt + .8), (1.55, zt + .9), (0, zt + 1.35), (-1.55, zt + .9)], -11.4, 11.4, 'p:navy')
    for i, x in enumerate((-62.6, -33.6)):                           # 屋顶涡轮风帽
        y = yc - 3.2; z = zz(3.2); K.cyl((x, y, z - .3), (x, y, z + .5), .3, .26, 10, 'p:grey1', '')
        o = A_.new('A_vent_%d' % (i + 1), (x, y, z + .5)); n = 12
        for k in range(n):
            t0, t1 = 2 * pi * k / n, 2 * pi * (k + 1.45) / n
            prof = [(.2, 0), (.36, .16), (.4, .3), (.33, .45), (.12, .56)]
            for (r0, h0), (r1, h1) in zip(prof, prof[1:]): o.poly([(r0 * cos(t0), r0 * sin(t0), h0), (r0 * .93 * cos(t1), r0 * .93 * sin(t1), h0), (r1 * .93 * cos(t1), r1 * .93 * sin(t1), h1), (r1 * cos(t0), r1 * sin(t0), h1)], 'p:silver', zr=(0, .6))
        o.cyl((0, 0, .5), (0, 0, .62), .16, .02, 8, 'p:silver', '1'); o.cyl((0, 0, -.02), (0, 0, .03), .27, n=10, skin='p:grey2', caps='1'); L.mover('A_vent_%d' % (i + 1), 'turn', [0, 1, 0], 360, 2.6 + i * .5, 'loop')
    C.box(x0 - .2, y0 - .2, -.3, x1 + .2, y1 + .2, 8.2);
    for i in range(9):
        for y, s in ((y0, -1), (y1, 1)): C.cbox(x0 + min(35.8, max(.2, i * B)), y + s * .4, -.2, .72, .8, 4.)
    lobby(K, C, L)


def lobby(K, C, L):
    F = G0 + .30
    with K.at(-24.5, -20.5, 0, 90):                                  # 门厅正面朝东，局部 x 从南到北 0..11
        holes = [(.7, 3.0, 1.05, 2.75), (3.45, 7.55, F, 3.0), (8.1, 10.3, 1.05, 2.75)]
        K.wall(-.08, 11.08, G0 - .05, .95, 's:stone', [(3.45, 7.55, F, .95)], -.08, 0, vo=G0 - .05); K.poly([(-.08, -.08, .95), (3.45, -.08, .95), (3.45, 0, 1.0), (0, 0, 1.0)], 's:stone_s', vo='min'); K.poly([(7.55, -.08, .95), (11.08, -.08, .95), (11, 0, 1.0), (7.55, 0, 1.0)], 's:stone_s', vo='min')
        K.wall(0, 11, .95, 4.3, 's:plaster', [(h[0], h[1], max(.95, h[2]), h[3]) for h in holes], 0, 0)
        for h in holes[2:]: K.wall(h[0], h[1], h[2], h[3], 'p:white', [h], 0, .16)
        for x, s in ((3.45, 1), (7.55, -1)):
            for J in ([(x, -.08, F), (x, .16, F), (x, .16, 1.), (x, 0, 1.), (x, -.08, .95)], [(x, 0, 1.), (x, .16, 1.), (x, .16, 3.), (x, 0, 3.)]): K.poly(J[::s], 'p:navyd')
        K.poly([(3.45, .16, 3.), (7.55, .16, 3.), (7.55, 0, 3.), (3.45, 0, 3.)], 'p:navyd')
        K.window(8.1, 1.05, 10.3, 2.75, 'lobby', 2, 1, .1, skin='p:navy', sill='s:stone_s', b=.7)
        # 双开玻璃门加两侧亮子
        K.poly([(3.45, .15, F), (7.55, .15, F), (7.55, .15, 3.), (3.45, .15, 3.)], 'p:navyd')      # 门缝后面垫一层，免得透光
        K.box(3.44, -.1, F - .04, 7.56, .14, F + .015, 's:stone_s', 0, 'nb', vo='min')
        for x in (3.45, 4.36, 6.56, 7.47): K.bar(x, F, x + .08, 3.0, .02, .12, 'p:navy')
        K.bar(3.53, 2.92, 7.47, 3.0, .02, .12, 'p:navy'); K.bar(3.53, 2.42, 7.47, 2.5, .025, .11, 'p:navy'); K.bar(3.53, F, 4.36, F + .1, .03, .1, 'p:navy'); K.bar(6.64, F, 7.47, F + .1, .03, .1, 'p:navy')
        for a, b, c, d in ((3.53, 4.36, F + .1, 2.42), (6.64, 7.47, F + .1, 2.42), (3.53, 7.47, 2.5, 2.92)): K.poly([(a, .1, c), (b, .1, c), (b, .1, d), (a, .1, d)], 'c:window/lobby', b=.8)
        for a in (4.45, 5.505):                                      # 门扇
            K.bar(a, F + .02, a + .09, 2.41, .04, .06, 'p:navy2'); K.bar(a + .96, F + .02, a + 1.05, 2.41, .04, .06, 'p:navy2'); K.bar(a + .09, F + .02, a + .96, F + .26, .04, .06, 'p:navy2'); K.bar(a + .09, 2.31, a + .96, 2.41, .04, .06, 'p:navy2')
            K.poly([(a + .09, .085, F + .26), (a + .96, .085, F + .26), (a + .96, .085, 2.31), (a + .09, .085, 2.31)], 'c:window/lobby', b=.8); hx = a + (.9 if a < 5 else .15)
            K.cyl((hx, -.035, F + .75), (hx, -.035, F + 1.45), .02, n=6, skin='p:silver', caps='01'); K.beam((hx, -.035, F + .82), (hx, .04, F + .82), .03, .03, 'p:silver', False); K.beam((hx, -.035, F + 1.38), (hx, .04, F + 1.38), .03, .03, 'p:silver', False)
        K.sign(4.6, 3.06, 6.4, 3.5, 'sign/gym', 0, .07, 'p:white')
        # 奖杯橱窗
        a, b, c, d = .7, 3.0, 1.05, 2.75
        K.poly([(a, .62, c), (b, .62, c), (b, .62, d), (a, .62, d)], 'p:navy', zr=(c, d))
        for x, s in ((a, 1), (b, -1)): K.poly([(x, .0, c), (x, .62, c), (x, .62, d), (x, 0, d)] if s > 0 else [(x, .62, c), (x, 0, c), (x, 0, d), (x, .62, d)], 'p:wood3')
        K.poly([(a, 0, c), (b, 0, c), (b, .62, c), (a, .62, c)], 'p:wood2'); K.poly([(a, .62, d), (b, .62, d), (b, 0, d), (a, 0, d)], 'M_lamp'); K.box(a, .2, 1.86, b, .6, 1.89, 'p:sky', 0, 'n')
        for i, (x, h, k, sk) in enumerate(((.95, .52, 0, 'p:gold'), (1.32, .4, 1, 'p:silver'), (1.66, .62, 0, 'p:gold'), (2.06, .44, 2, 'p:gold2'), (2.42, .54, 0, 'p:silver'), (2.78, .36, 1, 'p:gold'))): trophy(K, x, .36, c, h, k, sk)
        for i, (x, h, k, sk) in enumerate(((.98, .42, 2, 'p:gold'), (1.36, .5, 0, 'p:gold2'), (2.36, .46, 1, 'p:gold'), (2.72, .54, 0, 'p:rust'))): trophy(K, x, .4, 1.89, h, k, sk)
        K.sign(1.56, 2.2, 2.16, 2.44, 'prop/pennant', .6, .01); K.sign(1.6, 1.94, 1.88, 2.14, 'prop/photo1', .5, .01); K.sign(1.92, 1.93, 2.18, 2.12, 'prop/photo2', .48, .01)
        K.poly([(a, .015, c), (b, .015, c), (b, .015, d), (a, .015, d)], 'M_glass')
        for q in ((a - .07, c - .07, b + .07, c), (a - .07, d, b + .07, d + .07), (a - .07, c, a, d), (b, c, b + .07, d), ((a + b) / 2 - .02, c, (a + b) / 2 + .02, d)): K.box(q[0], -.05, q[1], q[2], 0, q[3], 'p:gold2', 0, 'n')
        # 女儿墙、压顶
        K.box(-.12, -.12, 4.3, 11.12, 5.5, 4.42, 'p:white', .03, 'nt'); K.box(-.05, -.05, 4.42, 11.05, 5.5, 4.72, 'p:white', 0, 'bnt')
        K.sweep([(-.14, 0), (.14, 0), (.14, .08), (.12, .1), (-.12, .1), (-.14, .08), (-.14, 0)], [(.02, 5.6, 4.72), (.02, .02, 4.72), (10.98, .02, 4.72), (10.98, 5.6, 4.72)], 'p:navy', caps=False)
        for P in ([(.14, .14), (.14, 5.5)], [(10.86, 5.5), (10.86, .14)], [(10.86, .14), (.14, .14)]): K.poly([(*P[0], 4.5), (*P[1], 4.5), (*P[1], 4.73), (*P[0], 4.73)], 'p:white')
        K.poly([(.14, .14, 4.5), (10.86, .14, 4.5), (10.86, 5.5, 4.5), (.14, 5.5, 4.5)], 'p:grey1')
        K.box(1., 2., 4.5, 2.6, 3.2, 5.4, 'p:offwhite', .03, 'b'); K.box(1.1, 1.97, 4.7, 2.5, 2., 5.25, 'p:grey3', 0, 'n'); K.cyl((4, 3, 4.5), (4, 3, 5.2), .12, n=8, skin='p:grey1', caps='1')
        # 雨棚：木底、白板、藏青边、圆柱、射灯、立体字
        K.box(1.6, -3.7, 3.56, 9.4, 0, 3.8, 'p:white', .03, 'n'); K.poly([(1.72, -.02, 3.555), (9.28, -.02, 3.555), (9.28, -3.58, 3.555), (1.72, -3.58, 3.555)], 's:wdeck'); K.box(1.54, -3.76, 3.8, 9.46, 0, 3.88, 'p:navy', .02, 'n')
        for x in (2.2, 8.8):
            K.cbox(x, -3.2, F, .46, .46, .42, 's:stone_s', .03, 'b', vo='min'); K.cyl((x, -3.2, F + .42), (x, -3.2, 3.56), .12, n=12, skin='p:white', caps=''); K.cyl((x, -3.2, 3.42), (x, -3.2, 3.56), .13, .22, 12, 'p:white', '')
        for x in (3., 5.5, 8.):
            K.cyl((x, -1.8, 3.5), (x, -1.8, 3.555), .11, n=10, skin='M_lamp', caps='0'); K.lathe([(.1, 3.49), (.15, 3.49), (.15, 3.556)], 10, 'p:white', x, -1.8, 0); 
        L.lamp(*K.w((5.5, -1.8, 3.2)), range=9, kind='street')
        K.text('体育馆', 5.5, 4.36, .82, .12, 'p:navy', -3.5, 1.16, 'p:navy2'); K.box(4.0, -3.56, 3.88, 7., -3.42, 3.94, 'p:navy', 0, 'b')
        # 台地、两级台阶、坡道和扶手
        K.box(1.3, -3.9, G0 - .02, 9.7, 0, F, 's:stone_s', .02, 'nb', top='s:stone_s', vo='min'); K.box(1.3, -4.26, G0 - .02, 9.7, -3.9, G0 + .15, 's:stone_s', .015, 'nb', vo='min')
        P = [(9.7, -1.7, F), (12.9, -1.7, G0 + .005), (12.9, -.1, G0 + .005), (9.7, -.1, F)]; K.poly(P, 's:conc'); K.poly([(9.7, -1.7, G0 - .02), (12.9, -1.7, G0 - .02), (12.9, -1.7, G0 + .005), (9.7, -1.7, F)], 's:stone_s', vo='min')
        K.rail([(9.75, -1.64, F), (12.8, -1.64, G0 + .02)], .92, 'p:silver', 1.5, .022, 1); K.rail([(9.72, -3.8, F), (9.72, -1.75, F)], .92, 'p:silver', 1.1, .022, 1); K.rail([(1.32, -3.8, F), (1.32, -.2, F)], .92, 'p:silver', 1.3, .022, 1)
        for yaw, x, y in ((-90, 0, 5.5), (90, 11, 0)):              # 门厅两侧
            with K.at(x, y, 0, yaw):
                w = 5.5; hs = [(1.4, 3.6, 1.5, 3.2)]; e0, e1 = (0, w + .08) if yaw < 0 else (-.08, w); K.wall(e0, e1, G0 - .05, .95, 's:stone', y=-.08, vo=G0 - .05); K.poly([(e0, -.08, .95), (e1, -.08, .95), (w, 0, 1.), (0, 0, 1.)], 's:stone_s', vo='min'); K.wall(0, w, .95, 4.3, 's:plaster', hs, 0, .14, 'p:white')
                K.window(1.4, 1.5, 3.6, 3.2, 'lobby', 3, 2, .08, skin='p:white', sill='s:stone_s'); downpipe(K, .4 if yaw < 0 else 5., G0, 4.25)
    with C.at(-24.5, -20.5, 0, 90):
        C.box(0, 0, -.2, 11, 5.5, 4.9); C.box(1.3, -3.9, -.2, 9.7, 0, F); C.ramp(1.3, 9.7, -4.6, -3.9, G0, F); 
        for x in (2.2, 8.8): C.cbox(x, -3.2, F, .46, .46, 3.2)
        C.box(9.62, -3.9, 0, 9.78, -1.72, F + 1.); C.box(1.24, -3.9, 0, 1.4, 0, F + 1.); C.box(9.7, -1.8, 0, 12.9, -1.62, G0 + 1.1)
    with C.at(-24.5 + .1, -20.5 + 12.9, 0, 180): C.ramp(-1.6, 0, 0, 3.2, G0, F)
    L.door('gym', '体育馆', -24.5, -15.0, F, 90, 2.1)


# ===================== 食堂 =====================
def canteen(K, C, L, A_):
    F = G0 + .34; X0, X1, Y0, Y1 = -66., -38., 14.6, 28.
    zu = lambda y: 4.4 - (y - Y0) * .07
    D0, D1 = 18.5, 21.5                                              # 门斗，局部 x
    K.thru = True
    with K.at(X0, Y0, 0):
        W = 28.
        # 露台
        K.box(0, -9.1, G0 - .02, W, 0, F, 'p:wood3', 0, 'nb', top='s:wdeck'); K.box(-.02, -9.14, F - .1, W + .02, -9.1, F, 'p:woodd', 0, 'n')
        K.box(14, -9.6, G0 - .02, 24, -9.1, G0 + .17, 'p:wood3', .015, 'nb', top='s:wdeck')
        P = [(W, -6.6, F), (W + 2.7, -6.6, G0 + .005), (W + 2.7, -5., G0 + .005), (W, -5., F)]; K.poly(P, 's:wdeck'); K.poly([(W, -6.6, G0 - .02), (W + 2.7, -6.6, G0 - .02), (W + 2.7, -6.6, G0 + .005), (W, -6.6, F)], 'p:wood3'); K.poly([(W + 2.7, -5., G0 - .02), (W, -5., G0 - .02), (W, -5., F), (W + 2.7, -5., G0 + .005)], 'p:wood3')
        for P in ([(.1, -9.0, F), (13.8, -9., F)], [(24.2, -9., F), (W - .1, -9., F), (W - .1, -6.7, F)], [(W - .1, -4.9, F), (W - .1, -.3, F)]): K.rail(P, .88, 'p:white', 1.8, .026, 1, cap='p:wood2')
        for u in (.4, 4.5, 8.5, 12.5, 25.5):                         # 挂灯串的木杆
            K.cbox(u, -8.8, F, .1, .1, 2.85, 'p:wood3', .015, 'b'); K.cbox(u, -8.8, F, .34, .34, .3, 'p:wood2', .02, 'b')
        # 玻璃正面
        mull = [.5 + 1.5 * i for i in range(19)]; zt = zu(Y0) - .02
        for u in mull: K.bar(u - .04, F, u + .04, zt, -.03, .12, 'p:white') if not (D0 < u < D1) else K.bar(u - .04, 2.86, u + .04, zt, -.03, .12, 'p:white')
        for a, b in ((.5, D0), (D1, 27.5)): K.bar(a, F, b, F + .14, -.02, .1, 'p:navy'); K.bar(a, 2.76, b, 2.86, -.02, .1, 'p:white')
        K.bar(D0, 2.7, D1, 2.9, -.05, .14, 'p:navy'); K.bar(.5, zt - .1, 27.5, zt, -.02, .1, 'p:white')
        for a, b in zip(mull, mull[1:]):
            if not (D0 - .1 < a < D1 - .1): K.poly([(a + .04, .03, F + .14), (b - .04, .03, F + .14), (b - .04, .03, 2.76), (a + .04, .03, 2.76)], 'M_glass')
            K.poly([(a + .04, .03, 2.9), (b - .04, .03, 2.9), (b - .04, .03, zt - .1), (a + .04, .03, zt - .1)], 'M_glass')
        for u0, u1 in ((-.05, .46), (27.54, 28.05)): K.box(u0, -.16, F, u1, .4, zt, 's:stone', .02, 'tb', vo=F)
        for i in (2, 5, 8, 15): K.sign(.5 + 1.5 * i + .3, F + 1.35, .5 + 1.5 * i + .72, F + 1.94, 'prop/ps_' + 'cafe'[(i // 2) % 4], .028, .01, 'p:white', back=True) if i != 5 else None
        # 屋顶
        ya, yb = -3., 13.4 + 1.; z = lambda y: 4.4 - y * .07; xa, xb = -1.2, W + 1.2
        K.poly([(xa, ya, z(ya) + .4), (xb, ya, z(ya) + .4), (xb, yb, z(yb) + .4), (xa, yb, z(yb) + .4)], 's:metal', uvm=[(0, 0), (30.4, 0), (30.4, 1), (0, 1)])
        K.poly([(xa, yb, z(yb)), (xb, yb, z(yb)), (xb, ya, z(ya)), (xa, ya, z(ya))], 's:wdeck', ud=(1, 0, 0))
        K.poly([(xa, ya, z(ya)), (xb, ya, z(ya)), (xb, ya, z(ya) + .4), (xa, ya, z(ya) + .4)], 'p:white'); K.poly([(xb, yb, z(yb)), (xa, yb, z(yb)), (xa, yb, z(yb) + .4), (xb, yb, z(yb) + .4)], 'p:white')
        K.poly([(xb, ya, z(ya)), (xb, yb, z(yb)), (xb, yb, z(yb) + .4), (xb, ya, z(ya) + .4)], 'p:white', zr=(3.4, 5)); K.poly([(xa, yb, z(yb)), (xa, ya, z(ya)), (xa, ya, z(ya) + .4), (xa, yb, z(yb) + .4)], 'p:white', zr=(3.4, 5))
        K.box(xa - .04, ya - .05, z(ya) + .3, xb + .04, ya + .12, z(ya) + .47, 'p:navy', .02)
        for i in range(31):
            x = xa + .1 + i * (30.2 / 30); q = lambda y: (x, y, z(y) + .4)
            for s in (-1, 1): K.poly([(x + s * .03, ya + .12, z(ya) + .39), (x + s * .03, yb, z(yb) + .4), (x, yb, z(yb) + .48), (x, ya + .12, z(ya) + .47)][::s], 'p:navy2', zr=(3, 5.4))
            K.poly([(x + .03, yb, z(yb) + .4), (x - .03, yb, z(yb) + .4), (x, yb, z(yb) + .48)], 'p:navy2')
        for i in range(7): x = 1.2 + i * 4.27; K.cyl((x, -2.4, F), (x, -2.4, z(-2.4)), .07, n=10, skin='p:white', caps=''); K.cyl((x, -2.4, F), (x, -2.4, F + .05), .16, .14, 10, 'p:white', '1'); K.cyl((x, -2.4, z(-2.4) - .2), (x, -2.4, z(-2.4) + .01), .07, .2, 10, 'p:white', '')
        K.text('潜川食堂', 4.6, 5.62, .98, .13, 'p:redd', -2.7, 1.14, 'p:red'); K.box(2., -2.78, z(-2.7) + .4, 7.2, -2.62, z(-2.7) + .52, 'p:white', 0, 'b')
        for x in (2.6, 4.6, 6.6): K.beam((x, -2.62, 5.3), (x, -1.7, z(-1.7) + .4), .04, .04, 'p:grey3', False)
        for x, y in ((9., 6.4), (15.5, 8.), (24.2, 6.)):             # 屋顶设备
            K.cyl((x, y, z(y) + .3), (x, y, z(y) + 1.15), .2, n=10, skin='p:silver', caps='1'); K.cyl((x, y, z(y) + 1.2), (x, y, z(y) + 1.45), .36, .05, 10, 'p:silver', '01')
        K.box(18., 7., z(7) + .3, 20.2, 8.6, z(7) + 1.35, 'p:offwhite', .03, 'b'); K.box(18.2, 6.97, z(7) + .6, 20., 7., z(7) + 1.2, 'p:grey3', 0, 'n')
        for j in range(2):                                           # 太阳能板两排
            for i in range(9):
                if j == 1 and i in (6, 7): continue
                x, y = 1.2 + i * 2.7, 9.6 + j * 2.3; zz_ = z(y) + .46; P = [(x, y - .8, zz_ + .05), (x + 2.4, y - .8, zz_ + .05), (x + 2.4, y + .8, zz_ + .5), (x, y + .8, zz_ + .5)]; K.poly(P, 'p:navyd'); K.poly([(p[0], p[1], p[2] - .05) for p in P][::-1], 'p:grey3')
                for k in range(4): a = [lerp(P[0], P[1], k / 4 + .012), lerp(P[0], P[1], (k + 1) / 4 - .012), lerp(P[3], P[2], (k + 1) / 4 - .012), lerp(P[3], P[2], k / 4 + .012)]; K.poly([(p[0], p[1], p[2] + .008) for p in (lerp(a[0], a[3], .03), lerp(a[1], a[2], .03), lerp(a[1], a[2], .97), lerp(a[0], a[3], .97))], 'p:blue')
                for p, q in zip(P, P[1:] + P[:1]): K.beam((p[0], p[1], p[2] - .02), (q[0], q[1], q[2] - .02), .05, .05, 'p:cloth', False)
                [K.beam((q, y + .7, z(y + .7) + .4), (q, y + .7, zz_ + .45), .05, .05, 'p:grey3', False) for q in (x + .3, x + 2.1)]
        # 室内：能透过玻璃看见的部分
        K.poly([(0, .05, F), (W, .05, F), (W, 8., F), (0, 8., F)], 's:tile', ud=(1, 0, 0))
        for u, s, b, e in ((.24, 1, .05, 0), (W - .24, -1, 4.9, W)):  # 两头山墙的里侧；东头前 4.9 米是玻璃，后面才有墙
            P = [(u, b, F), (u, 7.88, F), (u, 7.88, z(7.88) + .02), (u, b, z(b) + .02)]; K.poly(P[::s], 'p:cream', zr=(F, 4.4)); Q = [(u + s * .01, b, F), (u + s * .01, 7.88, F), (u + s * .01, 7.88, F + 1.1), (u + s * .01, b, F + 1.1)]; K.poly(Q[::s], 's:wdeck')
            c, d = min(u, e), max(u, e); K.poly([(c, b, F), (d, b, F), (d, b, z(b) + .02), (c, b, z(b) + .02)], 'p:cream', zr=(F, 4.4))
        K.wall(.24, W - .24, F, z(8.) + .02, 'p:cream', y=7.88, cuts=(9, 18.5)); K.poly([(.24, 7.87, F), (W - .24, 7.87, F), (W - .24, 7.87, F + 1.1), (.24, 7.87, F + 1.1)], 's:wdeck')
        K.box(5., 6.5, F, 16.5, 7.2, F + .98, 's:vboard', .02, 'b', top='p:silver'); K.box(4.95, 6.3, F + .98, 16.55, 7.25, F + 1.03, 'p:silver', .01); K.sign(6., 3.0, 10.6, 3.96, 'sign/menuboard', 7.87, .06, 'p:wood3', b=.7); K.sign(11., 3.0, 15.6, 3.96, 'sign/menuboard', 7.87, .06, 'p:wood3', b=.8)
        for u in (6., 9.): K.poly([(u, 7.97, 1.6), (u + 2.4, 7.97, 1.6), (u + 2.4, 7.97, 2.75), (u, 7.97, 2.75)], 'c:window/kitchen', b=.9)
        K.lathe([(.42, 0), (.46, .1), (.46, .5), (.4, .58), (.12, .66), (.1, .74), (0, .76)], 12, 'p:white', 12.6, 6.8, F + 1.03); K.box(12.44, 6.32, F + 1.2, 12.76, 6.36, F + 1.42, 'p:red', 0, 'n')     # 大电饭锅
        for u in (7.2, 7.75): 
            for k in range(3): K.box(u, 6.4, F + 1.03 + k * .03, u + .46, 6.72, F + 1.05 + k * .03, ['p:orange', 'p:sky2', 'p:mint'][k], 0, 'b')
        for tx, ty in ((3., 2.2), (3., 4.7), (8., 2.4), (8., 4.8), (13.4, 2.2), (13.4, 4.7), (24.6, 2.4), (24.6, 5.)):
            K.box(tx - 1.2, ty - .38, F + .68, tx + 1.2, ty + .38, F + .73, 'p:wood1', .015)
            for s in (-1, 1): K.box(tx + s * .95 - .03, ty - .3, F, tx + s * .95 + .03, ty + .3, F + .68, 'p:white', 0, 'tb')
            for i in range(3):
                for s in (-1, 1):
                    x, y = tx - .8 + i * .8, ty + s * .62; K.cyl((x, y, F + .4), (x, y, F + .45), .17, n=8, skin=['p:seatb', 'p:pink2', 'p:yellow'][(i + int(ty * 2)) % 3], caps='1'); K.cyl((x, y, F), (x, y, F + .4), .02, n=4, skin='p:grey2', caps='')
            K.cyl((tx, ty, 2.75), (tx, ty, z(ty)), .012, n=3, skin='p:dark', caps=''); K.cyl((tx, ty, 2.45), (tx, ty, 2.75), .26, .06, 10, 'p:navy', '1'); K.cyl((tx, ty, 2.42), (tx, ty, 2.47), .15, .17, 8, 'M_lamp', '01')
        for x, y in ((3., 3.4), (13.4, 3.4), (24.6, 3.6)): L.lamp(X0 + x, Y0 + y, 2.4, '#FFE0AE', 8, 'indoor')
        for x, y in ((.9, .7), (17.6, 5.6), (27., 1.)): plant_pot(K, x, y, F, .2, .34, 'fern', .8, 'p:white')
        # 门斗
        for u in (D0, D1): K.poly([(u, .06, F), (u, 1.7, F), (u, 1.7, 2.7), (u, .06, 2.7)], 'M_glass'); K.poly([(u, 1.7, F), (u, .06, F), (u, .06, 2.7), (u, 1.7, 2.7)], 'M_glass'); K.box(u - .03, 1.64, F, u + .03, 1.72, 2.7, 'p:navy', 0, 'tb')
        K.box(D0, .09, 2.7, D1, 1.72, 2.8, 'p:white', 0, 's'); K.box(D0 - .02, -.1, F - .02, D1 + .02, .12, F + .02, 'p:grey3', .01, 'b'); K.box(D0 + .4, .5, F, D1 - .4, 1.4, F + .015, 'p:leafd', 0, 'b')
        for u in (D0 + .025, 19.98, D1 - .085): K.bar(u, F, u + .06, 2.7, 1.66, .06, 'p:navy')
        for a, b in ((D0 + .08, 19.98), (20.04, D1 - .08)): K.poly([(a, 1.7, F), (b, 1.7, F), (b, 1.7, 2.7), (a, 1.7, 2.7)], 'M_glass')
        for a, b in ((D0, D0 + .5), (D1 - .5, D1)):
            K.poly([(a + .04, .03, F + .14), (b, .03, F + .14), (b, .03, 2.7), (a + .04, .03, 2.7)], 'M_glass'); K.bar(a, F, b, F + .14, -.02, .1, 'p:navy'); K.bar((b - .05 if a == D0 else a), F, (b if a == D0 else a + .05), 2.7, -.03, .1, 'p:navy')
        K.sign(18.6, 2.98, 21.4, 3.73, 'sign/canteen', -.08, .12, 'p:white', b=.9, back=True); L.lamp(X0 + 20, Y0 - 1., 3.2, '#FFE6B8', 8, 'neon')
        # 今日菜单黑板
        with K.at(23.3, -3.5, F, -14):                                # 立在廊柱外侧，从台阶上来一眼看见
            for s in (0, 180):
                with K.at(0, 0, 0, s, -9):
                    K.sign(-.46, .16, .46, 1.375, 'prop/menu' if not s else 'prop/chalkside', -.222, .03, 'p:wood3', back=True)
                    for q in (-.4, .4): K.box(q - .025, -.246, 0, q + .025, -.228, .165, 'p:wood3', 0, 't')
            K.box(-.3, -.33, .1, .3, -.27, .13, 'p:wood3', 0)
    # 东墙：前半玻璃后半白墙；西墙：老石墙；北面：厨房后场
    with K.at(X1, Y0, 0, 90):
        zt = zu(Y0) - .02; K.wall(4.9, 13.46, G0 - .05, 1., 's:stone', y=-.06, vo=G0 - .05); K.poly([(4.9, -.06, 1.), (13.46, -.06, 1.), (13.4, 0, 1.06), (4.9, 0, 1.06)], 's:stone_s', vo='min')
        hs = [(6.6, 8.4, 1.6, 2.7), (10., 11.8, 1.6, 2.7)]
        P = [(4.9, 1.), (13.4, 1.), (13.4, zu(Y1)), (4.9, zu(Y0 + 4.9))]
        for t in fill([P] + [[(h[0], h[2]), (h[1], h[2]), (h[1], h[3]), (h[0], h[3])] for h in hs], [[(0, 1.4), (20, 1.4)], [(0, 3), (20, 3)], [(6, 0), (6, 5)], [(9.2, 0), (9.2, 5)], [(12.4, 0), (12.4, 5)]]): K.poly([(p[0], 0, p[1]) for p in t], 's:plaster')
        K.poly([(4.9, 0, G0 - .05), (4.9, -.06, G0 - .05), (4.9, -.06, 1.), (4.9, 0, 1.06)], 's:stone_s', vo='min')      # 石基端头
        for h in hs: K.wall(h[0], h[1], h[2], h[3], 'p:white', [h], 0, .14); K.window(h[0], h[2], h[1], h[3], 'kitchen', 2, 1, .08, sill='s:stone_s')
        for u in (.4, 1.9, 3.4, 4.9): K.bar(u - .04, F, u + .04, zu(Y0 + u), -.03, .12, 'p:white')
        K.bar(.4, F, 4.9, F + .14, -.02, .1, 'p:navy'); K.bar(.4, 2.76, 4.9, 2.86, -.02, .1, 'p:white'); K.wall(0, 4.9, G0 - .05, F, 's:stone_s', y=-.02, vo='min'); K.poly([(0, 0, G0 - .05), (0, -.02, G0 - .05), (0, -.02, F), (0, 0, F)], 's:stone_s', vo='min')
        for a, b in ((.4, 1.9), (1.9, 3.4), (3.4, 4.9)): K.poly([(a + .04, .03, F + .14), (b - .04, .03, F + .14), (b - .04, .03, 2.76), (a + .04, .03, 2.76)], 'M_glass'); K.poly([(a + .04, .03, 2.86), (b - .04, .03, 2.86), (b - .04, .03, zu(Y0 + b)), (a + .04, .03, zu(Y0 + a))], 'M_glass')
        downpipe(K, 13., G0, 3.3); K.sign(5.3, 1.3, 5.9, 2.14, 'prop/ps_c', 0, .02)
    with K.at(X0, Y1, 0, -90):
        P = [(0, G0 - .05), (13.4, G0 - .05), (13.4, zu(Y0)), (0, zu(Y1))]; hs = [(2., 3.2, 1.7, 2.9), (4.2, 5.4, 1.7, 2.9), (6.4, 7.6, 1.7, 2.9)]
        for t in fill([P] + [[(h[0], h[2]), (h[1], h[2]), (h[1], h[3]), (h[0], h[3])] for h in hs], [[(-1, q), (20, q)] for q in (1.6, 3.2)]): K.poly([(p[0], 0, p[1]) for p in t], 's:stone')
        for h in hs: K.wall(h[0], h[1], h[2], h[3], 's:stone_s', [h], 0, .2); K.window(h[0], h[2], h[1], h[3], 'club_e', 2, 2, .14, sill='s:stone_s'); K.box(h[0] - .12, -.05, h[3], h[1] + .12, 0, h[3] + .22, 's:stone_s', .02, 'n', vo='min')
        K.box(-.06, -.1, G0 - .05, 13.5, 0, .5, 's:stone_s', .03, 'nb', vo='min')
        with K.at(9.4, 0, 0): K.sign(0, 1.6, 2.7, 2.32, 'sign/canteen', 0, .08, 'p:white', b=.5)
        lampwall(K, L, 9.0, 2.4)
    with K.at(X1, Y1, 0, 180):
        zt = zu(Y1); door = (16.6, 17.7, G0 + .16, 2.3); hs = [(2.2, 4.4, 1.7, 2.6), (6.2, 8.4, 1.7, 2.6), (10.2, 12.4, 1.7, 2.6), (21., 23.2, 1.7, 2.6)]
        K.wall(-.06, 28, G0 - .05, 1., 's:stone', [(door[0], door[1], door[2], 1.)], -.06, 0, vo=G0 - .05); K.poly([(28, -.06, .4), (28, 0, .4), (28, 0, 1.06), (28, -.06, 1.)], 's:stone_s', vo='min'); K.poly([(-.06, -.06, 1.), (16.6, -.06, 1.), (16.6, 0, 1.06), (0, 0, 1.06)], 's:stone_s', vo='min'); K.poly([(17.7, -.06, 1.), (28, -.06, 1.), (28, 0, 1.06), (17.7, 0, 1.06)], 's:stone_s', vo='min')
        K.wall(0, 28, 1., zt, 's:plaster', hs + [(door[0], door[1], 1., door[3])], 0, .12, 'p:white', door=[(door[0], door[1], 1., door[3])])
        for u, s in ((door[0], 1), (door[1], -1)): K.poly([(u, -.06, door[2]), (u, .12, door[2]), (u, .12, 1.), (u, -.06, 1.)][::s], 's:stone_s', vo='min'); K.poly([(u, -.06, 1.), (u, 0, 1.), (u, 0, 1.06)][::s], 's:stone_s', vo='min')      # 后门石基侧壁、门槛
        K.box(door[0] - .06, -.1, door[2] - .02, door[1] + .06, .1, door[2] + .025, 'p:grey3', .01, 'b')
        for h in hs: K.window(h[0], h[2], h[1], h[3], 'kitchen', 3, 1, .07, sill='s:stone_s')
        K.box(16.6, .03, G0 + .16, 17.7, .08, 2.3, 'p:teal', .015, 'nb'); K.box(16.78, .015, 1.5, 17.52, .03, 2.05, 'p:white', 0, 'n'); K.box(16.7, -.03, 1.08, 16.74, .03, 1.26, 'p:silver', 0, 'n'); K.box(16.2, -.9, G0 - .02, 18.1, 0, G0 + .16, 's:conc', .02, 'nb'); K.slab([(0, 2.75), (-1.1, 2.6), (-1.1, 2.68), (0, 2.9)], 16.1, 18.2, 'p:navy')
        lampwall(K, L, 18.6, 2.2)
        for u in (8.9 + .4, 13.3):                                   # 排烟管
            K.box(u - .28, -.5, 2.7, u + .28, 0, 3.2, 'p:silver', .02, 'n'); K.tube([(u, -.28, 3.1), (u, -.28, 4.9), (u, -.6, 5.15)], .16, 8, 'p:silver', caps=True)
            for q in (3.7, 4.4): K.cyl((u, -.28, q), (u, -.28, q + .06), .19, n=8, skin='p:grey2', caps='01')
        for i in range(4): u = 24.1 + i * .36; K.cyl((u, -.3, G0), (u, -.3, G0 + 1.1), .15, n=10, skin='p:grey1' if i % 2 else 'p:mint', caps=''); K.cyl((u, -.3, G0 + 1.1), (u, -.3, G0 + 1.22), .15, .05, 10, 'p:grey1' if i % 2 else 'p:mint', '1'); K.cyl((u, -.3, G0 + 1.22), (u, -.3, G0 + 1.32), .05, n=6, skin='p:gold', caps='1')
        K.beam((23.8, -.52, .9), (25.5, -.52, .9), .02, .04, 'p:grey3'); acunit(K, 1.1, 2.5, pipe=3.4); acunit(K, 19.8, 1.6, pipe=3.2); meterbox(K, 26.6, 1.3); downpipe(K, 27.6, G0, 3.4); downpipe(K, .4, G0, 3.4)
        for j, (dx, dy, dz) in enumerate(((0, 0, 0), (.62, .02, 0), (1.24, -.02, 0), (.3, .03, .19), (.94, 0, .19), (.62, .02, .38))):          # 米袋垛
            K.box(13.9 + dx, -.62 + dy, G0 + .12 + dz, 14.48 + dx, -.14 + dy, G0 + .3 + dz, 'p:paper', .05, 'b'); K.poly([(13.96 + dx, -.623 + dy, G0 + .15 + dz), (14.42 + dx, -.623 + dy, G0 + .15 + dz), (14.42 + dx, -.623 + dy, G0 + .28 + dz), (13.96 + dx, -.623 + dy, G0 + .28 + dz)], 'c:prop/rice')
        K.box(13.8, -.7, G0, 15.8, -.08, G0 + .12, 'p:wood2', .01, 'b')
    K.thru = False
    for s, u in ((-1, D0 + 1.0), (1, D0 + 2.0)):                     # 自动门
        o = A_.new('A_canteen_door_%s' % ('l' if s < 0 else 'r'), (X0 + u, Y0 + .12, F))
        for q in ((-.5, .0, -.44, 2.23), (.44, 0, .5, 2.23)): o.box(q[0], -.03, q[1], q[2], .03, q[3], 'p:navy2', 0)
        o.box(-.44, -.03, 0, .44, .03, .16, 'p:navy2', 0, 'ew'); o.box(-.44, -.03, 2.15, .44, .03, 2.23, 'p:navy2', 0, 'ew')
        o.sheet([(-.44, 0, .16), (.44, 0, .16), (.44, 0, 2.15), (-.44, 0, 2.15)], 'M_glass', .02); o.box(-.44, -.035, 1.0, .44, .035, 1.05, 'p:pink2', 0, 'ew'); hx = -s * .36
        o.box(hx - .015, -.07, .85, hx + .015, -.03, 1.25, 'p:silver', 0)
        L.mover('A_canteen_door_%s' % ('l' if s < 0 else 'r'), 'slide', [s, 0, 0], .93, .7, 'near')
    # 碰撞
    C.box(X0, 5.5, -.2, X1, Y1, F); C.box(X0, Y0 - .1, F, X0 + D0 + .5, Y0 + .3, 4.6); C.box(X0 + D1 - .5, Y0 - .1, F, X1, Y0 + .3, 4.6)
    C.box(X0 + D0 - .05, Y0, F, X0 + D0 + .15, Y0 + 1.9, 3.); C.box(X0 + D1 - .15, Y0, F, X0 + D1 + .05, Y0 + 1.9, 3.); C.box(X0 + D0, Y0 + 1.66, F, X0 + D1, Y0 + 2., 3.); C.box(X0 + D0, Y0 - .1, 2.7, X0 + D1, Y0 + 2., 4.6, True)
    C.box(X0 - .1, Y0 - .1, -.2, X0 + .3, Y1, 4.6); C.box(X1 - .3, Y0 - .1, -.2, X1 + .1, Y1, 4.6); C.box(X0, Y1 - .3, -.2, X1, Y1 + .1, 4.6); C.box(X0, Y0 + 2., F, X1, Y0 + 2.3, 4.6)
    C.ramp(-52, -42, 4.7, 5.5, G0, F)
    with C.at(X1 + 2.7, 8.8 + .0, 0, 90): C.ramp(-.8, .8, 0, 2.7, G0, F)
    for q in ((X0, 5.5, X0 + 13.9, 5.7), (X0 + 24.1, 5.5, X1, 5.7), (X1 - .2, 5.5, X1, 7.95), (X1 - .2, 9.7, X1, Y0)): C.box(q[0], q[1], 0, q[2], q[3], F + .95)
    for i in range(7): C.cbox(X0 + 1.2 + i * 4.27, Y0 - 2.4, F, .2, .2, 4.)
    C.cbox(X0 + 23.3, Y0 - 3.5, F, .95, .7, 1.4); C.box(-51.9 + .0, 28, 0, -49.8, 28.75, 1.); C.box(X1 - 25.7, 28, 0, X1 - 23.8, 28.6, 1.5)
    C.box(X0 - 1.2, Y0 - 3., 4.3, X1 + 1.2, Y1 + 1., 4.8, True)
    L.door('canteen', '潜川食堂', X0 + 20., Y0, F, 180, 2.0)
