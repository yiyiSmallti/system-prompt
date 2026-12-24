# -*- coding: utf-8 -*-
"""车辆零件库：轮子、灯、后视镜、把手、雨刷、座椅、仪表台，以及「下车身 + 座舱」的通用装配。"""
import math

import numpy as np

import atlas
from geo import (TAU, Height, Offset, Plane, Region, Soup, arr, boundary, circle, cyl, dist_poly, fillet, grid, groove, lathe, lerp, offset_poly,
                 patch, rbox, rot, rrect, skin, slab, soften, strut, sweep, torus, tri_poly, tube, unit)

X, Y, Z = arr([1, 0, 0]), arr([0, 1, 0]), arr([0, 0, 1])


# ------------------------------------------------------------------ 灯罩 UV

def bowl(s):
    """lathe(uv='disc') 的结果套上反光碗花纹。"""
    for c in s.c:
        if c[2].startswith('M_') and not np.isnan(c[3]).any():
            c[3] = atlas.lamp_uv('bowl', c[3][..., 0], c[3][..., 1])
    return s


def rib_uv(o, ux, uy, w, h, cell='rib'):
    o, ux, uy = arr(o), arr(ux), arr(uy)
    return lambda P, N=None: atlas.lamp_uv(cell, (P - o) @ ux / w, (P - o) @ uy / h)


def lamp_fit(cell='rib'):
    """slab 正面铺满灯罩花纹。"""
    def f(q):
        lo, hi = q.min(0), q.max(0)
        a = (q - lo) / (hi - lo)
        return atlas.lamp_uv(cell, a[:, 0], a[:, 1])
    return f


def round_lamp(r, mat='M_head', ring='@steel', n=16, dome=.02, depth=.05, lip=.012):
    """圆灯：镀铬圈 + 鼓起的灯罩。局部朝 +Z，底在 z=-depth。"""
    s = lathe([(r, -depth), (r - .001, lip), (r - .014, lip), (r - .018, .002)], n, ring, crease=50)
    q = r - .018
    s += bowl(lathe([(q, .002), (q * .62, .002 + dome * .68), (0, .002 + dome)], n, mat, uv='disc', crease=60))
    return s


# ------------------------------------------------------------------ 轮子

def wheel(R, W, style='alloy5', n=18, ratio=.64, rim='@rim', acc='@rimd', band=None, dish=None, nuts=5, hub=None, nt=28):
    """轮子：原点在轮心，轴向 X，外侧朝 +X。约 550 面；轮胎外轮廓 nt 边，轮辋 n 边。"""
    h, ri = W / 2, R * ratio
    d = R - ri
    e = min(.03, W * .16)
    s = lathe([(ri, -h + .008), (R - .010, -h), (R, h - e), (R - .013, h - e * .28), (ri + d * .26, h), (ri - .004, h - .014)], nt,
              mats=['@tire', '@tread', '@tread', band or '@tire', '@tire'], crease=60)
    dish = dish or min(.075, W * .42)
    zb = h - dish
    s += lathe([(ri + .006, h - .012), (ri - .010, h - .003), (ri - .024, zb)], n, mats=[rim, acc], crease=50)
    rb = ri - .024
    s += lathe([(0, -h + .016), (ri + .002, -h + .0085)], 12, '@dgrey')      # 背面封板

    def wall(z):
        return ri - .010 - .014 * (h - .003 - z) / (h - .003 - zb)

    def spoke(a, r0, r1, w0, w1, z1=h - .016, z0=h - .020, t=.030, e=.005):
        A = [(r0, y, z0 + z) for y, z in ((-w0 / 2, -t), (-w0 / 2, -e), (-w0 / 2 + e, 0), (w0 / 2 - e, 0), (w0 / 2, -e), (w0 / 2, -t))]
        B = [(r1, y, z1 + z) for y, z in ((-w1 / 2, -t), (-w1 / 2, -e), (-w1 / 2 + e, 0), (w1 / 2 - e, 0), (w1 / 2, -e), (w1 / 2, -t))]
        q = Soup()
        n = arr([(0, -1, 0), (0, -.7, .7), (0, 0, 1), (0, .7, .7), (0, 1, 0)])
        q.quads([[A[i], B[i], B[i + 1], A[i + 1]] for i in (0, 4)], n[[0, 4]], acc)
        q.quads([[A[i], B[i], B[i + 1], A[i + 1]] for i in (1, 2, 3)], n[[1, 2, 3]], rim)
        return q.rot('z', math.degrees(a))

    def bolts(k, r, z, q=.009, up=.010, mat='@dgrey', a0=.5):
        o = Soup()
        for i in range(k):
            a = (i + a0) * TAU / k + math.pi / 2
            o += cyl(q, up, 5, mat, caps='t').move(r * math.cos(a), r * math.sin(a), z)
        return o
    if style in ('alloy5', 'twin5', 'alloy6', 'blade'):
        s += lathe([(rb, zb), (rb * .30, zb + .004)], n, mats=['@rimk'], crease=1)
        k = {'alloy5': 5, 'twin5': 5, 'alloy6': 6, 'blade': 7}[style]
        for i in range(k):
            a = i * TAU / k + math.pi / 2
            if style == 'twin5':
                for g in (-1, 1):
                    s += spoke(a + g * .17, rb * .20, rb + .006, .020, .026)
            else:
                w0, w1 = {'blade': (.024, .050), 'alloy6': (.036, .048), 'alloy5': (.042, .062)}[style]
                s += spoke(a, rb * .2, rb + .006, w0, w1)
        rh = rb * .30
        s += lathe([(rh, zb + .006), (rh, h - .018), (rh * .56, h - .008), (0, h - .003)], 12, mats=[acc, rim, hub or '@steel'], crease=40)
        s += bolts(nuts, rh * .78, h - .015)
    elif style in ('steel', 'bus'):
        big = style == 'bus'
        zf = h - (.020 if big else .026)
        rh = rb * (.46 if big else .42)
        k = 10 if big else 8
        s += lathe([(rb, zb), (rh * .8, zb)], n, '@rimk')
        # 冲压辐板：带一圈孔，中心鼓起
        hole = arr([(rb * .77 + rb * .115 * math.cos(b), rb * .105 * math.sin(b)) for b in np.linspace(0, TAU, 6, endpoint=False)])
        cut = [hole @ rot('z', math.degrees(TAU * i / k))[:2, :2].T for i in range(k)]
        ring = circle(0, 0, wall(zf) + .0015, n)

        def zz(q):
            return zf - .016 * np.clip((rb - np.hypot(q[:, 0], q[:, 1])) / (rb - rh), 0, 1)
        vv, tt = tri_poly(ring, [*cut, circle(0, 0, rh, n)])
        P = np.column_stack([vv, zz(vv)])[tt]
        s.add(P, soften(P, 30), rim)
        for c in cut if big else ():
            c2 = np.roll(c, -1, 0)
            Q = np.stack([np.column_stack([c, zz(c)]), np.column_stack([c, zz(c) - .014]),
                          np.column_stack([c2, zz(c2) - .014]), np.column_stack([c2, zz(c2)])], 1)
            nn = np.column_stack([c.mean(0)[None] - (c + c2) / 2, np.zeros(len(c))])
            s.quads(Q[:, ::-1] if np.cross(Q[0, 1] - Q[0, 0], Q[0, 3] - Q[0, 0]) @ nn[0] < 0 else Q, nn, acc)
        zc = zf - .016
        up = .012 if not big else (-.045 if hub == 'rear' else .055)
        s += lathe([(rh, zc), (rh * .84, zc + up), (rh * .52, zc + up)], n, rim, crease=30)
        rc, cap = rh * .52, .036 if big else .022
        s += lathe([(rc, zc + up), (rc * .92, zc + up + cap), (0, zc + up + cap * 1.1)], 12, mats=['@steel2', '@steel'], crease=50)
        s += bolts(nuts, rh * .68, zc + up, *((.016, .022) if big else (.010, .014)), mat='@steel2')
    elif style == 'cap':
        # 复古轮盖：镀铬外圈、同车身色的环、中间小圆帽
        s += lathe([(wall(zb + .02) + .001, zb + .02), (rb * .88, h - .017), (rb * .46, h - .010), (rb * .34, h + .001), (0, h + .005)], n,
                   mats=[acc, rim, '@steel', '@steel'], crease=28)
        for i in range(8):
            a = i * TAU / 8
            q = arr([(rb * .79, -.016), (rb * .86, -.016), (rb * .86, .016), (rb * .79, .016)]) @ rot('z', math.degrees(a))[:2, :2].T
            s.quads(np.column_stack([q, np.full(4, h - .0142)])[None], Z, '@rimk')
    return s.rot('y', 90)


def wheelwell(sh, yc, x1, zb, mat='@under'):
    """轮拱内衬：外沿贴着车身轮拱折进来的边，往里到 x1 封口，下端落在车底板 zb 上；开口朝外（+X）。"""
    A = sh.arches[round(yc, 3)]
    c = arr([yc, A['zc']])
    x0 = sh.P(sh.side(A['yz']))[:, 0] - A['ret'] + .016                  # 和轮拱折边搭接 16 毫米、错开 3 毫米，既不叠面也不漏缝
    q = c + (A['yz'] - c) * (1 - .003 / A['ra'])
    q[[0, -1], 1] = zb
    N = unit(np.column_stack([np.zeros(len(q)), c - q]))
    P = np.stack([np.column_stack([x, q]) for x in (x0, np.full(len(q), x1))], 1)
    k = len(q) // 2
    s = grid(P, np.repeat(N[:, None], 2, 1), mat, flip=np.cross(P[k + 1, 0] - P[k, 0], P[k, 1] - P[k, 0]) @ N[k] < 0)
    m = arr([x1, yc, zb])
    T = arr([[m, P[i + 1, 1], P[i, 1]] for i in range(len(q) - 1)])
    if np.cross(T[2, 1] - T[2, 0], T[2, 2] - T[2, 0])[0] < 0:
        T = T[:, ::-1]
    return s.add(T, X, mat)


def arch_bays(sh, xin, gap=.012):
    """轮拱在车厢里占掉的位置：(y0, y1, 内侧 x, 顶 z)，地板和围板要给它让开。"""
    return [(a['yz'][:, 0].min() - gap, a['yz'][:, 0].max() + gap, xin - gap, a['yz'][:, 1].max() + gap) for a in sh.arches.values()]


# ------------------------------------------------------------------ 外饰小件

def numplate(name, w=.40, h=.131, frame='@trim', back=False):
    """车牌：局部 x 右 y 上 z 朝外。back 给悬空安装、背面看得见的牌子用。"""
    s = slab(rrect(0, 0, w + .022, h + .022, 0), .014 if back else .034, .003, frame, back=back).move(0, 0, -.004 if back else -.024)
    return s + slab(rrect(0, 0, w, h, .010), .004, .0, 'M_kit', '@steel2', uv=atlas.fit(name), step=46).move(0, 0, .0095)


def handle(w=.15, h=.026, d=.030, mat='M_paint'):
    """横拉门把手：局部 x 沿车身、y 上、z 朝外。"""
    p = arr([(-w / 2, 0, 0), (-w * .36, 0, d), (w * .36, 0, d), (w / 2, 0, 0)])
    a, b, e = h / 2, .006, .004
    return sweep([(-a, -b), (a, -b), (a, b - e), (a - e, b), (-a + e, b), (-a, b - e)], p, up=(0, -.02, 1), mat=mat)


def side_mirror(mat='M_paint', w=.17, h=.115, d=.085, arm=.055, tilt=6, r=.030):
    """左后视镜：原点在车门上的安装点，向 +X 伸出。"""
    s = rbox(w, d, h, r, mat, 2)
    for c in s.c:
        # 迎风面上下、外侧收一点，不要方盒子
        k = 1 - .20 * np.clip(-c[0][..., 1] / (d / 2), 0, 1) ** 2
        c[0][..., 2] *= k
        c[0][..., 0] = np.where(c[0][..., 0] > 0, c[0][..., 0] * k, c[0][..., 0])
    s += slab(rrect(0, 0, w - .026, h - .026, .022), .018, .0, '@mirror', '@trim', step=46).at((0, d / 2 - .016, 0), -X, Z)
    s = s.move(arm + w / 2, 0, h * .42).rot('z', tilt)
    return s + sweep([(-.025, -.012), (.025, -.012), (.025, .012), (-.025, .012)], [(-.02, .004, -.012), (arm * .6, .004, .0), (arm + .04, .004, .012)], mat='@trim')


def lens(sh, where, ctrl, mat, lift=.0, th=.006, bev=0., side=None, uv=None, step=46, g=1):
    """贴在车身上的灯片、标牌：在曲面切平面里放一块薄板。where 是 'front' / 'rear' / 'side'，ctrl 用该视图的坐标。"""
    c = arr([p[:2] for p in ctrl]).mean(0)
    q = getattr(sh, where)([c])
    p, _, _, n = sh.frame(q)
    ux = {'front': X, 'rear': -X, 'side': Y}[where]
    k = -1 if where == 'rear' else 1
    x = unit(ux - n * (ux @ n))
    y = np.cross(n, x)
    y *= np.sign(y[2]) or 1
    s = slab([((a[0] - c[0]) * k, a[1] - c[1], *a[2:]) for a in ctrl], th + .014, bev, mat, side, uv=uv, step=step)
    return s.at(p + n * (lift - .014), x, y, n)


def on(surf, x, z, h=0.0, rear=False):
    """座舱前（后）面上 (x, z) 处的点和法线，x 可正可负。"""
    f = surf.rear if rear else surf.front
    q = f([(abs(x), z)])
    p, n = surf.P(q)[0], surf.N(q)[0]
    g = 1 if x >= 0 else -1
    p, n = p * [g, 1, 1], n * [g, 1, 1]
    return p + n * h, n


def wiper(surf, piv, tip, blade=(.34, .30), h=.0015, rear=False):
    """雨刷：piv→tip 是摆臂在玻璃上的 (x, z)，blade 是刮片在 tip 两侧的长度。"""
    p0, n0 = on(surf, *piv, .014, rear)
    p1, n1 = on(surf, *tip, h + .008, rear)
    s = cyl(.016, .042, 6, '@trim', caps='t').at(p0 - n0 * .030, unit(np.cross(n0, Z)), np.cross(n0, unit(np.cross(n0, Z))), n0)
    m = p0 * .45 + p1 * .55 + n0 * .012
    s += tube([p0 + n0 * .008, m, p1], [.008, .007, .005], 4, '@trim')
    d = unit(arr(tip) - arr(piv))
    a, b = arr(tip) - d * blade[0], arr(tip) + d * blade[1]
    pts = []
    for t in np.linspace(0, 1, 3):
        q = a + (b - a) * t
        pts.append(on(surf, q[0], q[1], h, rear)[0])
    s += sweep([(-.004, -.012), (.004, -.012), (.007, .006), (-.007, .006)], pts, up=n1, mat='@trim', crease=20)
    return s


def exhaust(r=.022, L=.12, mat='@steel2'):
    """排气管尾段，朝 +Y。"""
    return lathe([(r, 0), (r, L), (r * .80, L), (0, L - .012)], 10, mats=[mat, mat, '@gap'], crease=30).rot('x', -90)


# ------------------------------------------------------------------ 内饰

def seat(w=.50, mat='@seat', trim='@seat2', back=.60, head=True, tilt=13, cushion=.46, drop=.0):
    """单人座：原点在坐垫前下沿中心的地面投影，朝 -Y。坐面高 0.27；drop 是底座往下多伸的长度。"""
    s = rbox(w, cushion, .13, .045, mat).move(0, cushion / 2, .205)
    s += rbox(w * .84, cushion * .8, .16 + drop, 0, trim, 0, skip='-z +z').move(0, cushion / 2, .07 - drop / 2)
    b = rbox(w * .94, .12, back, .05, mat).move(0, 0, back / 2)
    b += rbox(w * .56, .012, back * .56, .006, trim, 0, skip='+y').move(0, -.063, back * .50)
    if head:
        b += rbox(w * .52, .09, .17, .035, mat).move(0, -.01, back + .115)
        for g in (-1, 1):
            b += strut((g * .06, 0, back - .02), (g * .06, 0, back + .05), .007, 4, '@steel2', caps=False)
    s += b.rot('x', -tilt).move(0, cushion - .02, .20)
    return s


def bench(w, mat='@seat', trim='@seat2', back=.52, cushion=.46, heads=2, tilt=16):
    """后排长座椅。"""
    s = rbox(w, cushion, .15, .045, mat).move(0, cushion / 2, .21)
    s += rbox(w * .96, cushion * .84, .15, 0, trim, 0, skip='-z +z').move(0, cushion / 2, .07)
    b = rbox(w, .12, back, .05, mat).move(0, 0, back / 2)
    for i in range(heads):
        x = (i - (heads - 1) / 2) * w / heads
        b += rbox(.26, .08, .14, .03, mat).move(x, 0, back + .06)
    s += b.rot('x', -tilt).move(0, cushion, .22)
    return s


def steering(r=.18, mat='@trim', tilt=26, hub='@dgrey', col=.30):
    """方向盘：原点在盘心，盘面朝驾驶员（+Y 偏上）。"""
    s = torus(r, .012, 14, 4, mat)
    s += rbox(r * .62, r * .46, .035, .014, hub).move(0, -.01, -.008)
    for a in (0, 180, 270):
        s += rbox(r * .78, .026, .012, 0, mat, 0, skip='-x +x').move(r * .56, 0, -.004).rot('z', a)
    s += cyl(.028, col, 6, mat, caps='').move(0, 0, -col - .008)
    return s.rot('x', -(90 - tilt))


def dash(w, y, z, d=.38, h=.30, mat='@dash', low='@panel', wheel_x=.34, r=.18, screen=True, hood=True, wheel_dy=.20, tilt=26, wf=None):
    """仪表台：w 全宽，y 是靠近驾驶员一侧的边，z 是台面高度；wf 是前沿（风挡脚）的宽度，车头两角往里收，不收就会戳出外皮。"""
    q = fillet([(-d, -.02), (-d, -h * .4), (-.12, -h, .03), (-.02, -h * .82, .03), (0, -.08, .03), (-.07, .0, .04), *([(-d * .55, -.008)] if wf else [])], True, 45)
    s = sweep(q, [(w / 2, y, z), (-w / 2, y, z)], mat=mat)
    if wf:
        for k in s.c:
            P, N = k[0], k[1]
            P[..., 0] *= np.interp(P[..., 1], [y - d, y - d * .55], [wf / w, 1])
            e = np.abs(N[:, 0, 0]) > .9                                  # 两头的端面跟着斜了，法线重算
            N[e] = unit(np.cross(P[e, 1] - P[e, 0], P[e, 2] - P[e, 0]))[:, None]
    if hood:
        b = fillet([(-.15, -.015), (.02, -.015), (.05, .055, .03), (-.02, .085, .03), (-.15, .01)], True, 45)
        s += sweep(b, [(wheel_x + .16, y - .06, z), (wheel_x - .16, y - .06, z)], mat='@trim')
        s += slab(rrect(0, 0, .25, .085, .02), .004, .0, 'M_kit', '@trim', uv=atlas.fit('dials'), step=46).at((wheel_x, y - .026, z + .024), -X, arr([0, -.32, 1]))
    if screen:
        s += rbox(.235, .022, .157, .008, '@trim', skip='-z').rot('x', -12).move(0, y - .076, z + .062)
        s += slab(rrect(0, 0, .212, .125, 0), .002, .0, 'M_kit', uv=atlas.fit('screen')).at((0, y - .0625, z + .0665), -X, unit([0, -.21, 1]))
        s += slab(rrect(0, 0, .22, .075, 0), .018, .001, 'M_kit', '@trim', uv=atlas.fit('keys')).at((0, y - .015, z - .105), -X, unit([0, .10, 1]))
    if wheel_x:
        s += steering(r, tilt=tilt).move(wheel_x, y + wheel_dy, z + .005)
        for x in (wheel_x + .22, -wheel_x):
            s += rbox(.13, .030, .05, 0, '@trim', 0, skip='-y').move(x, y - .020, z - .058)
    return s


# ------------------------------------------------------------------ 车身通用件

def arch(sh, yc, zc, ra, lw=.034, lh=.012, lip='M_paint', ret=.075, n=13, bev=.010, p=2.0, inner=None, low=.268):
    """轮拱：外圈凸起的唇边、拱洞、往里折的厚度。返回区域列表。"""
    s0 = float(sh.side([(yc, zc + ra)])[0, 0])
    z = sh.P(np.column_stack([np.linspace(s0 - ra, s0 + ra, 9), np.zeros(9)]))[:, 2].min()

    def pts(r):
        # 超椭圆弧（p>2 时顶部略平），弯得急的地方点密一些；拱脚交到裙边
        t = max(-.9, min(.9, (z + .004 - zc) / r))
        a0 = math.copysign(math.asin(abs(t) ** (p / 2)), t)
        a = np.linspace(a0, math.pi - a0, 601 if p != 2 else n + 1)
        c, s = np.cos(a), np.sin(a)
        q = np.column_stack([yc + r * np.sign(c) * np.abs(c) ** (2 / p), zc + r * np.sign(s) * np.abs(s) ** (2 / p)])
        if p != 2:
            d = np.diff(q, axis=0)
            L = np.linalg.norm(d, axis=1)
            t = np.abs(np.diff(np.unwrap(np.arctan2(d[:, 1], d[:, 0]))))
            w = np.sqrt((L[1:] + L[:-1]) / 2 * t) + (L[1:] + L[:-1]) * .10
            k = np.concatenate([[0], np.cumsum(np.concatenate([w[:1], w]))])
            q = np.column_stack([np.interp(np.linspace(0, k[-1], n + 1), k, q[:, i]) for i in (0, 1)])
        return q
    if not hasattr(sh, 'arches'):
        sh.arches = {}
    sh.arches[round(yc, 3)] = dict(yz=pts(ra), zc=zc, ra=ra, ret=ret)

    def line(r, cut):
        q = sh.side(pts(r))
        q[0, 1] = q[-1, 1] = 0
        return np.vstack([q, [[q[-1, 0], -.06], [q[0, 0], -.06]]]) if cut else q
    out = []
    if lw:
        o = line(ra + lw, False)
        m = line(ra + lw - bev, False)

        def off(p, o=o):
            return lh * np.clip(dist_poly(o, p, False) / (bev * .94), 0, 1)
        out.append(Region(np.vstack([o, [[o[-1, 0], -.06], [o[0, 0], -.06]]]), lip, off, plateau=lh, lines=[(m, False)]))
    out.append(Region(line(ra, True), None, ret=ret + lh, ret_mat=inner or lip, ret_dir=(-1, 0, 0), ret_low=low))
    return out


def under(sh, z, cuts, out, mat='@under'):
    """车底板：沿裙边一圈，轮子处挖空；朝下。"""
    s = np.unique(np.concatenate([np.linspace(0, sh.S, 15), sh.corners(3)]))
    q = sh.P(np.column_stack([s, np.zeros(len(s))]))[:, :2]
    poly = np.vstack([q * [1, 1], (q * [-1, 1])[::-1][1:-1]])
    holes = []
    for y0, y1, x0 in cuts:
        holes += [arr([(x0, y0), (3, y0), (3, y1), (x0, y1)]), arr([(-3, y0), (-x0, y0), (-x0, y1), (-3, y1)])]
    vv, tt = tri_poly(poly, holes)
    P = np.column_stack([vv, np.full(len(vv), z)])[tt]
    out['body'].add(P[:, ::-1], -Z, mat)


def lathe_dir(s, o, n, up=Z):
    """局部 +Z 件放到 o，朝向 n。"""
    x = unit(np.cross(up, n))
    return s.at(o, x, np.cross(n, x), n)


class Car:
    """一辆车的零件收集器：out['body']、out['glass'] 是整车静态网格，moving 是带转轴原点的活动件。"""

    def __init__(self, key, paint_z):
        self.key, self.paint_z = key, paint_z
        self.out = {'body': Soup(), 'glass': Soup()}
        self.moving = {}          # 名字 → (局部坐标的 Soup, 原点)
        self.meta = dict(sits=[], lamps=[], movers=[])
        self.far = None
        self.reach = .5           # 遮蔽射线的长度（米）

    def add(self, *s):
        """小件：不参与车漆大面的遮蔽。"""
        self.out['body'].join(*[Soup(x).small() for x in s])
        return self

    def fix(self, *s):
        """固定不动的带玻璃件：玻璃进 Glass，其余进 Body。"""
        for x in s:
            for q in Soup(x).small().c:
                self.out['glass' if q[2] == 'M_glass' else 'body'].c.append(q)
        return self

    def both(self, s):
        """左右各放一份（镜像）。"""
        return self.add(s, s.mirror('x'))

    def move(self, name, soup, origin):
        self.moving[name] = (soup, arr(origin))

    def wheels(self, w, yf, yr, xf, xr=None, zc=None, rear=None):
        """四个轮子：w（后轮可另给 rear）是外侧朝 +X 的轮子，右侧的转半圈。"""
        xr = xf if xr is None else xr
        wr = rear or w
        zr = zc if not isinstance(zc, tuple) else zc[1]
        zf = zc if not isinstance(zc, tuple) else zc[0]
        for n, s, x, y, z in (('fl', w, xf, yf, zf), ('fr', w, -xf, yf, zf), ('rl', wr, xr, yr, zr), ('rr', wr, -xr, yr, zr)):
            self.move('A_wheel_' + n, s if x > 0 else s.rot('z', 180), (x, y, z))

    # 坐标换成 Unity（x 右 y 上 z 前）写进 catalog
    @staticmethod
    def unity(p):
        return [round(float(-p[0]) + 0.0, 3), round(float(p[2]), 3), round(float(-p[1]) + 0.0, 3)]

    def lamp(self, p, color, rng, kind):
        self.meta['lamps'].append(dict(pos=self.unity(p), color=color, range=rng, kind=kind))

    def lamps2(self, p, color, rng, kind):
        for g in (1, -1):
            self.lamp((g * p[0], p[1], p[2]), color, rng, kind)

    def sit(self, p, yaw=0, who='passenger'):
        self.meta['sits'].append(dict(pos=self.unity(p), yaw=yaw, who=who))

    def mover(self, name, kind, axis, amount, sec=1.2, on='switch'):
        """axis 传 Blender 方向，写成 Unity 方向。"""
        self.meta['movers'].append(dict(object=name, kind=kind, axis=[a + 0.0 for a in self.unity(axis)], amount=amount, seconds=sec, on=on))


def lower(car, sh, regs, base='M_paint', roll=2, corner=5, vlines=(), slines=(), creases=(), tol=.0055, lmax=.9, pts=False, sides=(1, -1)):
    """下车身蒙皮（左右各一半），返回两侧上沿顶点。regs(side) 给区域列表。"""
    edge = {}
    for g in sides:
        ln = sh.iso(v=[*sh.rolls(roll), *vlines], s=[*sh.corners(corner), *slines])
        gp = None
        if pts:
            a = np.linspace(sh.s2, sh.s3, max(3, int((sh.s3 - sh.s2) / .45)))
            b = np.linspace(0, sh.H, 5)[1:-1]
            gp = np.stack(np.meshgrid(a, b, indexing='ij'), -1).reshape(-1, 2)
        vv, T = skin(sh, sh.rect(), regs(g), car.out, base=base, lines=ln, pts=gp, gap=.05, tol=tol, lmax=lmax, mirror=g < 0, creases=creases)
        edge[g] = boundary(sh, vv, T, 1, sh.V)
    return edge


def deck(car, sh, edge, g, regs, base='M_paint', gx=(), gy=(), lines=(), tol=.0022, sides=(1, -1), gap=.03, uv=None):
    """下车身或车顶的朝上面：外圈与壳体上沿共点。"""
    for s in sides:
        P = sh.P(edge[s])
        q = P[:, :2].copy()
        q[0, 0] = q[-1, 0] = 0
        ys = [y for y in gy if q[0, 1] + .02 < y < q[-1, 1] - .02]
        poly = np.vstack([q, [(0., y) for y in ys[::-1]]]) if ys else q
        pts = np.stack(np.meshgrid(arr(gx), arr(gy), indexing='ij'), -1).reshape(-1, 2) if len(gx) and len(gy) else None
        skin(Height(g), poly, regs(s), car.out, base=base, lines=lines, pts=pts, gap=gap, tol=tol, mirror=s < 0, fixed=True, base_uv=uv)


def ring_hole(gl, d=.05):
    """座舱底圈往里缩 d 的洞（只取左半，跨过中线一点）。"""
    s = np.unique(np.concatenate([np.linspace(0, gl.S, 13), gl.corners(4)]))
    q = gl.P(np.column_stack([s, np.zeros(len(s))]))[:, :2]
    q = offset_poly(q, d, closed=False)
    q[0, 0] = q[-1, 0] = -.05
    return Region(q, None)


def cabin_inner(car, gl, holes, d=.04, mat='@roof', corner=2, top=True, sides=(1, -1), v0=0.0, head=None, tol=.006, lmax=1.2, lap=.012):
    """座舱内壁：外壳往里 d，开同样的窗洞；连同顶棚。holes(side) 返回窗洞多边形（曲面坐标）。
    lap：顶棚压到内壁上沿以下、又伸进内壁背后多少，车顶有弧度时板边也不露缝。"""
    for g in sides:
        rs = [Region(h, None) for h in holes(g)]
        skin(Offset(gl, -d), gl.rect(v0, gl.H), rs, car.out, base=mat, lines=gl.iso(s=gl.corners(corner), v0=v0, v1=gl.H), flip=True, tol=tol,
             lmax=lmax, mirror=g < 0)
    if top:
        s = np.unique(np.concatenate([np.linspace(0, gl.S, 9), gl.corners(corner)]))
        q = Offset(gl, lap - d).P(np.column_stack([s, np.full(len(s), gl.H - lap)]))
        q[0, 0] = q[-1, 0] = 0
        poly = np.vstack([q[:, :2], (q[:, :2] * [-1, 1])[::-1][1:-1]])
        zz = np.concatenate([q[:, 2], q[::-1, 2][1:-1]])
        vv, tt = tri_poly(poly)
        z = np.array([zz[np.argmin(((poly - v) ** 2).sum(1))] for v in vv])
        P = np.column_stack([vv, z])[tt]
        car.out['body'].add(P[:, ::-1], -Z, head or mat)


def tub(car, gl, zf, d=.04, wall='@panel', floor='@floor', taper=.02, n=9, v0=0.0, fuv=None, bays=(), tuck=.009):
    """座舱地板和门内板：从座舱底圈往下到地板。bays 是轮拱占掉的位置，那里地板挖空、围板抬高，罩一个轮包。
    tuck：上沿藏到内壁背后多深，两圈点数不同也不会叠面；大车的内壁下沿埋在地板以下，用不着。"""
    s = np.unique(np.concatenate([np.linspace(0, gl.S, n), gl.corners(3)]))
    o = Offset(gl, tuck - d)
    top = o.P(np.column_stack([s, np.full(len(s), v0 + tuck * 4 / 3)]))
    top[0, 0] = top[-1, 0] = 0
    nn = gl.N(np.column_stack([s, np.full(len(s), v0)])) * [1, 1, 0]
    nn = unit(nn)
    bot = top - nn * taper
    bot[:, 2] = zf
    bot[0, 0] = bot[-1, 0] = 0
    holes = []
    for y0, y1, x0, zt in bays:
        # 在轮包边界处给底圈加点
        T, B, M = [top[0]], [bot[0]], [nn[0]]
        for i in range(len(bot) - 1):
            a, b = bot[i], bot[i + 1]
            ts = [(y - a[1]) / (b[1] - a[1]) for y in (y0, y1) if (a[1] - y) * (b[1] - y) < 0 and lerp(a, b, (y - a[1]) / (b[1] - a[1]))[0] > x0]
            if (a[0] - x0) * (b[0] - x0) < 0 and y0 < lerp(a, b, (x0 - a[0]) / (b[0] - a[0]))[1] < y1:
                ts.append((x0 - a[0]) / (b[0] - a[0]))
            for t in [*sorted(t for t in ts if 1e-6 < t < 1 - 1e-6), 1.]:
                T.append(lerp(top[i], top[i + 1], t))
                B.append(lerp(a, b, t))
                M.append(unit(lerp(nn[i], nn[i + 1], t)))
        top, bot, nn = arr(T), arr(B), arr(M)
        holes += [arr([(x0, y0), (3, y0), (3, y1), (x0, y1)]), arr([(-3, y0), (-x0, y0), (-x0, y1), (-3, y1)])]
    w = Soup()
    for i in range(len(bot) - 1):
        m = (bot[i] + bot[i + 1]) / 2
        z = max([zf, *[zt for y0, y1, x0, zt in bays if y0 < m[1] < y1 and m[0] > x0]])
        if min(top[i, 2], top[i + 1, 2]) < z + .002:
            continue
        P = arr([[top[j], lerp(top[j], bot[j], (top[j, 2] - z) / (top[j, 2] - zf))] for j in (i, i + 1)])
        N = -arr([[nn[j], nn[j]] for j in (i, i + 1)])
        w += grid(P, N, wall, flip=np.cross(P[1, 0] - P[0, 0], P[0, 1] - P[0, 0]) @ N[0, 0] < 0)
    car.out['body'].join(w, w.mirror('x'))
    for y0, y1, x0, zt in bays:
        q = bot[(bot[:, 1] > y0 - 1e-6) & (bot[:, 1] < y1 + 1e-6), 0]
        if len(q) and q.max() > x0 + .01:
            x1 = q.max() + taper + .004
            car.both(rbox(x1 - x0, y1 - y0, zt - zf, 0, wall, 0, skip='-z +x').move((x0 + x1) / 2, (y0 + y1) / 2, (zf + zt) / 2))
    poly = np.vstack([bot[:, :2], (bot[:, :2] * [-1, 1])[::-1][1:-1]])
    vv, tt = tri_poly(poly, holes)
    P = np.column_stack([vv, np.full(len(vv), zf)])[tt]
    car.out['body'].add(P, Z, floor, None if fuv is None else fuv(P, None))


def coarse(ctrl, step=30, small=45, r0=.055):
    """开口折线的圆角段数：小圆角每段 small 度，大圆角 step 度。"""
    out = []
    for i, c in enumerate(ctrl):
        if len(c) < 3 or c[2] <= 0 or i in (0, len(ctrl) - 1):
            out.append(tuple(c[:2]))
            continue
        a, b = unit(arr(c[:2]) - arr(ctrl[i - 1][:2])), unit(arr(ctrl[i + 1][:2]) - arr(c[:2]))
        turn = math.degrees(math.acos(max(-1., min(1., float(a @ b)))))
        out.append((*c[:3], max(1, round(turn / (small if c[2] < r0 else step) + .2))))
    return out


def seam(sh, yz, hw=.0055, depth=.012, top=False, bottom=False, step=30, **kw):
    """侧面门缝：(y, z[, r]) 控制点；top/bottom 表示一头连到肩线上沿。"""
    q = sh.side(fillet(coarse(yz, step), False))
    if top in (True, 'end', 'both'):
        q = np.vstack([q, [[q[-1, 0], sh.V]]])
    if top in ('start', 'both'):
        q = np.vstack([[[q[0, 0], sh.V]], q])
    return groove(q, hw, depth, **kw)


def glazing(poly, to, off=-.012, ret=.0285, b=0.0, step=30.0, mat='M_glass', dest='glass'):
    """一块玻璃：区域 + 往里折到内壁的边。"""
    return patch(poly, to, mat, off, step, dest=dest, ret=ret, ret_mat='@trim', b=b, wall='@trim')


def emblem(name, r=.035, ring='@steel', n=12):
    """圆形车标，局部朝 +Z。"""
    s = lathe([(r, -.01), (r - .002, .008), (r - .009, .007)], n, ring, crease=40)
    q = circle(0, 0, r - .008, n)
    t = arr([(0, i, i + 1) for i in range(1, n - 1)]).astype(int)
    return s.add(np.column_stack([q, np.full(n, .0072)])[t], Z, 'M_kit', atlas.fit(name)(q)[t])


def shark(mat='M_paint', L=.16, w=.055, h=.062):
    """车顶鲨鱼鳍天线，朝 -Y。"""
    P, N = [], []
    k = 7
    for i, t in enumerate(np.linspace(0, 1, 8)):
        hh = h * (t ** .8) * (1 - .0 * t)
        ww = w * (.25 + .75 * math.sin(min(1, .15 + t * .95) * math.pi / 2))
        a = np.linspace(0, math.pi, k)
        P.append([(ww / 2 * math.cos(b) * (1 - .55 * math.sin(b) * 0), -L / 2 + L * t, max(hh, .006) * math.sin(b)) for b in a])
    P = arr(P)
    s = Soup()
    Q = np.stack([P[:-1, :-1], P[:-1, 1:], P[1:, 1:], P[1:, :-1]], 2).reshape(-1, 4, 3)
    s.quads(Q, Z, mat)
    c = P[-1].mean(0)
    s.add([[c * [1, 1, .5], P[-1, i], P[-1, i + 1]] for i in range(k - 1)], Y, mat)
    q = s.c[0][0]
    n = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
    if (n[:, 2]).sum() < 0:
        s.c[0][0] = q[:, ::-1]
    s.c[0][1] = soften(s.c[0][0], 60)
    if np.cross(s.c[1][0][:, 1] - s.c[1][0][:, 0], s.c[1][0][:, 2] - s.c[1][0][:, 0])[:, 1].sum() < 0:
        s.c[1][0] = s.c[1][0][:, ::-1]
    return s


# ------------------------------------------------------------------ 整套装配

def cabin(c, gl, roof, panes, ws, rw, frames, base='M_paint', zf=.30, corner=3, roofregs=lambda g: [], gx=(.15, .32), gy=(), vlines=(.05,),
          extra=lambda g: [], inner='@roof', wall='@panel', floor='@floor', low=None, xin=.45, lap=.012):
    """两厢、三厢车的座舱：窗框、玻璃、车顶、内壁、地板。panes 是侧窗，ws/rw 是前后风挡，frames(g) 给黑色窗框。
    low 是下车身，xin 是轮拱内衬的里端，用来在地板上留轮包。"""
    def regs(g):
        r = [*frames(g), *extra(g)]
        r += [glazing(p, gl.side, b=.2 + .2 * i) for i, p in enumerate(panes)]
        return r + [glazing(ws, gl.front), glazing(rw, gl.rear)]
    e = lower(c, gl, regs, base=base, corner=corner, vlines=list(vlines))
    deck(c, gl, e, roof, roofregs, base=base, gx=gx, gy=gy)
    holes = [gl.side(fillet(p, True, 30)) for p in panes] + [gl.front(fillet(ws, True, 30)), gl.rear(fillet(rw, True, 30))]
    cabin_inner(c, gl, lambda g: holes, mat=inner, lap=lap)
    tub(c, gl, zf, wall=wall, floor=floor, bays=arch_bays(low, xin))


def chassis(c, sh, xin, mat='@under'):
    """车底板和轮拱内衬：底板封在裙边下沿，轮子处挖空；xin 是内衬的里端。"""
    zb = float(sh.P([(sh.S / 2, 0.)])[0, 2]) + .002
    under(sh, zb, [(a['yz'][:, 0][[0, -1]].min(), a['yz'][:, 0][[0, -1]].max(), xin) for a in sh.arches.values()], c.out, mat)
    for yc in sh.arches:
        c.both(wheelwell(sh, yc, xin, zb, mat))


def hood_seam(sh, s, z, r=.06):
    """引擎盖缝：车头正中 → 转角 → 往上翻到引擎盖。"""
    q = fillet([(0, z), (s, z, r), (s, z + r)], False, 30)
    a = sh.sz(q[:-1])
    a[0, 0] = -.05
    return groove(np.vstack([a, [[s, sh.V]]]), .0055, .012)


def rear_seam(sh, xz, step=30, up=True, **kw):
    """尾门缝：从肩线往下、拐到正中。"""
    q = sh.rear(fillet(coarse(xz, step), False))
    if up:
        q = np.vstack([[[q[0, 0], sh.V]], q])
    return groove(q, .0055, .012, **kw)


def side_text(name, g, y0, y1, z0, z1, x=0.0, sign=False):
    """侧面贴花：文字从左到右读，左右两侧都不反。"""
    return atlas.decal(name, (g * x, y0 if g > 0 else y1, z0), g * Y, Z, y1 - y0, z1 - z0, sign)


def handles(c, low, ys, z, mat='@steel', w=.150, h=.022, d=.026):
    for y in ys:
        p, _, _, n = low.frame(low.side([(y, z)]))
        c.both(handle(w, h, d, mat).at(p - n * .006, Y, np.cross(n, Y)))


def plates(c, low, name, zf, zr, front=.004, rear=.004, back=False):
    """前后车牌。"""
    if zf is not None:
        p, n = on(low, 0, zf)
        c.add(numplate(name, back=back).at(p - Y * front, X, unit(Z * n[1] - Y * n[2]) * (1 if n[1] > 0 else -1)))
    if zr is not None:
        p, n = on(low, 0, zr, rear=True)
        c.add(numplate(name).at(p + Y * rear, -X, unit(Z * n[1] - Y * n[2])))


def onebox(c, sh, roof, regs, holes, belt, zf, base='M_paint', roofbase=None, roofregs=lambda g: [], gx=(.2, .45), gy=(), vlines=(), creases=(), corner=5,
           inner='@roof', wall='@panel', floor='@floor', roll=2, slines=(), head=None, tol=.0055, fuv=None, lmax=.9, d=.04, xin=None):
    """单厢车：从裙边到车顶一整个壳。belt 是内壁起始的高度参数 v，holes(g) 是内壁上的窗洞（曲面坐标）。"""
    e = lower(c, sh, regs, base=base, corner=corner, roll=roll, vlines=vlines, creases=creases, slines=slines, tol=tol, lmax=lmax)
    deck(c, sh, e, roof, roofregs, base=roofbase or base, gx=gx, gy=gy)
    cabin_inner(c, sh, holes, d=d, mat=inner, v0=belt, head=head, lmax=max(lmax, 1.2))
    tub(c, sh, zf, d=d, wall=wall, floor=floor, v0=belt, fuv=fuv, bays=arch_bays(sh, xin) if xin else ())


def pull(sh, where, a, b, z=None, h=.020, r=.007, mat='@steel'):
    """两点之间的拉手杆，贴着曲面抬起 h。"""
    out = []
    for q in (a, b):
        p, _, _, n = sh.frame(getattr(sh, where)([q]))
        out.append((p, n))
    (p0, n0), (p1, n1) = out
    d = unit(p1 - p0) * .012
    return tube([p0 - n0 * .004, p0 + n0 * h + d, p1 + n1 * h - d, p1 - n1 * .004], r, 6, mat, caps=False)


def leaf(w, z0, z1, pane, regs=(), base='@white', inner='%white', t=.035, edge='@rubber', b=.5, off=-.010, step=30):
    """推拉门扇、隔墙：局部 x 沿车身（从外面看向右），y 是高度，外表面 z=0、往里厚 t。pane 是一块或几块玻璃的轮廓。"""
    panes = [pane] if isinstance(pane[0][0], (int, float, np.floating)) else pane
    out = dict(body=Soup(), glass=Soup())

    def same(q):
        return arr(q)
    r = [(-w / 2, z0), (w / 2, z0), (w / 2, z1), (-w / 2, z1)]
    skin(Plane((0, 0, 0), X, Y), r, [*regs, *[glazing(p, same, off=off, ret=t + off, b=b, step=step) for p in panes]], out, base=base, rim=t, rim_mat=edge, lmax=9, gap=.02,
         lines=[arr([(-w / 2, z0 + .045), (w / 2, z0 + .045)]), arr([(-w / 2, z1 - .035), (w / 2, z1 - .035)])])
    skin(Plane((0, 0, -t), X, Y), r, [Region(fillet(p, True, step), None) for p in panes], out, base=inner, flip=True, lmax=9)
    return Soup(out['body'], out['glass'])


def panel(o, a, b, mat, n=(3, 3), uv=None, rim=0.0):
    """细分的矩形面（角上的遮蔽不会拖满整面）：o 起点，a、b 两条边，正面朝 a×b；rim 是最外一圈格子的宽度。"""
    o, a, b = arr(o), arr(a), arr(b)
    u, v = [np.r_[0, np.linspace(rim / np.linalg.norm(e), 1 - rim / np.linalg.norm(e), k - 1), 1] if rim else np.linspace(0, 1, k + 1) for e, k in ((a, n[0]), (b, n[1]))]
    P = o + u[:, None, None] * a + v[None, :, None] * b
    N = np.broadcast_to(unit(np.cross(a, b)), P.shape)
    s = grid(P, N, mat)
    return s.project(uv) if uv else s


def on_side(s, g, x, y, z=0.0):
    """把 leaf、贴牌这类「从外面看」的局部件放到左侧（g=1）或右侧（g=-1）车身上。"""
    return s.at((g * x, y, z), g * Y, Z, g * X)


def strap(mat='%white', ring='%orange', L=.17, r=.052):
    """吊环：原点在挂杆上，往下垂。"""
    s = Soup()
    for g in (1, -1):
        Q = arr([[(0, -.013, -L), (0, .013, -L), (0, .013, 0), (0, -.013, 0)]]) + [g * .002, 0, 0]
        s.quads(Q if g > 0 else Q[:, ::-1], g * X, mat)
    a = np.radians([90, 210, 330])
    o, i = [np.stack([np.zeros(3), q * np.cos(a), -L - r * .9 + q * np.sin(a)], 1) for q in (r * 1.16, r * .84)]
    o2, i2 = np.roll(o, -1, 0), np.roll(i, -1, 0)
    t = arr([.005, 0, 0])
    s.quads(np.stack([o, o2, i2, i], 1) + t, X, ring).quads(np.stack([o, i, i2, o2], 1) - t, -X, ring)
    n = np.cross(o2 - o, X)
    return s.quads(np.stack([o - t, o2 - t, o2 + t, o + t], 1), np.repeat(unit(n)[:, None], 4, 1), ring)


def loft(rings, mat='M_paint', closed=True, crease=50.0, cap0=False, cap1=False, flip=False):
    """几圈同样点数的截面之间拉面，按夹角平滑。截面逆着前进方向看是顺时针时用 flip。"""
    R = arr(rings)
    if closed:
        R = np.concatenate([R, R[:, :1]], 1)
    Q = np.stack([R[:-1, :-1], R[:-1, 1:], R[1:, 1:], R[1:, :-1]], 2).reshape(-1, 4, 3)
    T = np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])
    for on_, ring, k in ((cap0, R[0], -1), (cap1, R[-1], 1)):
        if on_:
            q = ring[:-1] if closed else ring
            m = q.mean(0)
            cap = arr([[m, q[i], q[(i + 1) % len(q)]] for i in range(len(q))])
            T = np.concatenate([T, cap if k > 0 else cap[:, ::-1]])
    if flip:
        T = T[:, ::-1]
    ar = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
    T = T[ar > 1e-9]
    return Soup().add(T, soften(T, crease), mat)
