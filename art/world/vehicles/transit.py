# -*- coding: utf-8 -*-
"""公交车和两节电车。车厢里的东西用 '%色块'（M_inside），夜里会微微亮起来。"""
import math

import numpy as np

import atlas
from geo import (TAU, Offset, Region, Shell, Soup, arr, bar, circle, cyl, fillet, flow, groove, inset, lathe, lerp, pad, patch, pieces, rbox, rrect,
                 slab, strut, sweep, tri_poly, tube, unit)
from far import LIT, Far
from parts import (X, Y, Z, Car, arch, arch_bays, cabin_inner, chassis, dash, deck, glazing, lathe_dir, leaf, lens, loft, lower, on, on_side, panel,
                   plates, pull, rib_uv, round_lamp, seat, side_text, steering, strap, tub, under, wheel, wiper)


def same(q):
    return arr(q)


def shell_seat(w, mat='%seatb', back='%seatb', trim='%steel', drop=0.):
    """公交塑料座椅：原点在座位前下沿地面，朝 -Y，坐面高 0.44；drop 是椅脚往下多伸的长度。"""
    q = [(.000, .395), (.030, .450), (.380, .430), (.455, .930), (.500, .940), (.480, .420), (.420, .372)]
    s = sweep(q[::-1], [(w / 2, 0, 0), (-w / 2, 0, 0)], mat=mat, crease=30)
    s += rbox(w * .30, .22, .38 + drop, 0, trim, 0, skip='-z +z').move(0, .24, .19 - drop / 2)
    s += tube([(-w / 2 + .05, .478, .935), (-w / 2 + .05, .478, .985), (w / 2 - .05, .478, .985), (w / 2 - .05, .478, .935)], .012, 5, '%yellow', caps=False)
    return s


def pole(x, y, z0, z1, mat='%yellow', r=.017):
    return strut((x, y, z0), (x, y, z1), r, 6, mat, caps=False)


def straps(x, ys, z, ring='%orange', rail='%steel', top=0., n=2):
    """一排吊环：挂杆在高度 z，用 n 根小吊杆接到天花板 top。"""
    s = tube([(x, ys[0] - .15, z), (x, ys[-1] + .15, z)], .013, 5, rail)
    for y in np.linspace(ys[0] - .10, ys[-1] + .10, n) if top else ():
        s += strut((x, y, z), (x, y, top), .009, 4, rail, caps=False)
    for y in ys:
        s += strap(ring=ring).move(x, y, z)
    return s


def bus_city():
    """城市公交：10.5 米，天蓝裙、奶油色上半身，电子路牌「镜原环线 学园前」，右侧前后两个车门。"""
    c = Car('bus_city', (.30, 1.05, 2.95))
    W, R, yf, yr = 1.25, .480, -2.300, 3.050
    roofc = flow((-5.10, 2.885), (-4.5, 2.945), (0, 2.955), (4.6, 2.950), (5.2, 2.915))

    def roof(x, y):
        return roofc(y) - .050 * (np.abs(x) / 1.15) ** 3
    ks = (.035, .29)
    sh = Shell(W, -5.25, 5.25, .30, roof, 2.46, Rh=(.13, .15, .11), Rv=.14,
               dS=pieces([(0, .025), (ks[0], 0)], [(ks[0], 0), (.88, 0), (1, .014)]),
               dF=pieces([(0, .060), (.05, .012)], [(.05, .012), (.17, 0), (ks[1], .010)], [(ks[1], .010), (1, .170)]),
               dR=pieces([(0, .060), (.05, .012)], [(.05, .012), (.20, 0), (.40, .004)], [(.40, .004), (1, .060)]),
               rF=.30, rR=.22, bowF=.13, bowR=.045)
    H = sh.H
    zb = 1.000
    zg0, zg1 = 1.110, 2.270
    d1, d2 = (-4.840, -3.860), (-.620, .620)
    left = [(-4.790, -3.930), (-3.840, -2.640), (-2.560, -1.360), (-1.280, -.080), (0, 1.200), (1.280, 2.480), (2.560, 3.760), (3.840, 4.830)]
    right = [(-3.780, -2.640), (-2.560, -1.360), (-1.280, -.700), (.700, 1.200), (1.280, 2.480), (2.560, 3.760), (3.840, 4.830)]

    def pane(a, b, z0=zg0, r=.05):
        return [(a, z0, r), (b, z0, r), (b, zg1, r), (a, zg1, r)]
    ws = [(-1.090, 1.080, .08), (1.090, 1.080, .08), (1.050, 2.420, .10), (-1.050, 2.420, .10)]
    rw = [(-.900, 1.480, .08), (.900, 1.480, .08), (.880, 2.240, .08), (-.880, 2.240, .08)]
    sA, sB = sh.s_at(-4.925, 1.5), sh.s_at(-4.800, 1.5)
    ha, hb = sh.sf(.640, .80), sh.s_at(-5.030, .80)
    ta, tb = sh.s_at(5.080, 1.1), sh.sr(.960, 1.1)

    def doorway(a, b):
        return [(a, .345, .02), (b, .345, .02), (b, 2.430, .06), (a, 2.430, .06)]

    def band(s0, s1, z0, z1, r=.035):
        """跨过车角的保险杠：转角处内外两圈的点对齐，倒角才匀。"""
        k = [float(q) for q in (*np.linspace(sh.s1, sh.s2, 9), *np.linspace(sh.s3, sh.s4, 9)) if s0 + .1 < q < s1 - .1]
        return [(s0, z0, r), *[(q, z0) for q in k], (s1, z0, r), (s1, z1, r), *[(q, z1) for q in k[::-1]], (s0, z1, r)]

    def regs(g):
        side, front, rear, sz = sh.side, sh.front, sh.rear, sh.sz
        r = [patch([(-.2, .1), (sh.S + .2, .1), (sh.S + .2, zb), (-.2, zb)], sz, 'M_paint')]
        a1, a2 = arch(sh, yf, R, .575, .045, .014, '@trim', p=2.3), arch(sh, yr, R, .575, .045, .014, '@trim', p=2.3)
        r += [a1[0], a2[0]]
        r.append(patch([(-.2, zb), (sh.S + .2, zb), (sh.S + .2, zb + .040), (-.2, zb + .040)], sz, '@green'))
        r.append(patch([(-.2, .1), (sh.S + .2, .1), (sh.S + .2, .372), (-.2, .372)], lambda q: np.maximum(sz(q), [-9, -.01]), '@trim'))
        # 前脸：一整块深色面罩，风挡和路牌都在里面，绕过车角和侧窗带连成一条
        r.append(patch([(-.2, zb + .035), (sA, zb + .035, .05), (sB, 1.066), (sB, 2.314), (sA - .02, 2.340, .10), (sh.sf(1.08, 2.7), 2.730, .10), (-.2, 2.730)], sz, '@trim'))
        r.append(glazing(ws, front, ret=.038))
        r.append(patch(rrect(0, 2.590, 1.780, .230, 0), front, 'M_sign', .0, uv=atlas.decal('led_bus', (-.890, 0, 2.475), X, Z, 1.780, .230, True)))
        r.append(pad(band(-.2, sh.s_at(-4.930, .5), .420, .625), sz, 'M_paint', .028, .020))
        r.append(pad([(ha, .700, .05), (hb, .700, .05), (hb, .905, .06), (ha, .905, .06)], sz, '@trim', -.008, .010))
        for u0, u1, m in ((.05, .36, 'M_head'), (.40, .68, 'M_head'), (.75, .95, 'M_turn')):
            a, b = lerp(ha, hb, u0), lerp(ha, hb, u1)
            q = sh.P(sz([(a, .8), (b, .8)]))
            r.append(patch([(a, .728, .02), (b, .728, .02), (b, .877, .02), (a, .877, .02)], sz, m, -.008,
                           uv=rib_uv((g * q[0, 0], 0, .728), g * X, Z, abs(q[1, 0] - q[0, 0]) + .01, .149, 'bowl') if u0 == .05 else None))
        # 侧窗带
        r.append(patch([(-4.880, 1.066, .04), (4.930, 1.066, .06), (4.930, 2.314, .06), (-4.880, 2.314, .04)], side, '@trim'))
        r += [glazing(pane(a, b), side, b=(.13 * i) % 1, ret=.038) for i, (a, b) in enumerate(left if g > 0 else right)]
        # 车尾：后窗、路牌、格栅、灯组
        r.append(patch([(-1.02, 1.420, .10), (1.02, 1.420, .10), (1.000, 2.720, .10), (-1.000, 2.720, .10)], rear, '@trim'))
        r.append(glazing(rw, rear, ret=.038))
        r.append(patch(rrect(0, 2.500, .880, .264, 0), rear, 'M_sign', 0, uv=atlas.decal('led_bus_rear', (.440, 0, 2.368), -X, Z, .880, .264, True)))
        r.append(pad(rrect(0, .800, 1.420, .300, .04), rear, 'M_kit', -.012, .010, uv=atlas.decal('grille', (.710, 0, .650), -X, Z, 1.420, .300)))
        r.append(pad([(ta, .690, .04), (tb, .690, .04), (tb, 1.330, .04), (ta, 1.330, .04)], sz, '@trim', .008, .008))
        for z0, z1, m in ((1.040, 1.300, 'M_tail'), (.870, 1.015, 'M_turn'), (.722, .845, 'M_head')):
            r.append(patch([(ta + .025, z0), (tb - .025, z0), (tb - .025, z1), (ta + .025, z1)], sz, m, .008,
                           uv=rib_uv((g * 1.25, 0, z0), -g * X, Z, .32, z1 - z0) if m == 'M_tail' else None))
        r.append(pad(band(sh.s_at(4.980, .5), sh.S + .2, .420, .600), sz, 'M_paint', .028, .020))
        # 检修门缝
        for a, b in ((-1.600, -.750), (.95, 1.90), (3.80, 4.75)):
            if g > 0 or a > 3:
                r.append(groove(side(fillet(rrect((a + b) / 2, .690, b - a, .500, .03), True, 45)), .005, .010, closed=True))
        if g < 0:
            for a, b in (d1, d2):
                r.append(pad(inset(doorway(a, b), -.030), side, '@trim', .006, .006))
                r.append(Region(side(fillet(doorway(a, b), True, 30)), None, ret=.056, ret_mat='@steel2'))
            r.append(patch([(.860, .520), (2.360, .520), (2.360, .815), (.860, .815)], side, 'M_kit', 0, uv=side_text('bus_mark', g, .860, 2.360, .520, .815)))
        else:
            r.append(patch([(-1.640, .425), (.920, .425), (.920, .950), (-1.640, .950)], side, 'M_kit', 0, uv=side_text('bus_ad', g, -1.430, .920, .425, .950)))
        return r + [a1[1], a2[1]]
    e = lower(c, sh, regs, base='@cream', roll=3, corner=5, vlines=[k * H for k in ks], creases=[k * H for k in ks], lmax=2.4)
    deck(c, sh, e, roof, lambda g: [groove(arr([(.86, -4.9), (.86, 4.9)]), .006, .010)], base='@cream', gx=(.4,), gy=np.arange(-4.6, 5, 1.8))

    def holes(g):
        h = [sh.side(fillet(pane(a, b), True, 30)) for a, b in (left if g > 0 else right)]
        h += [sh.front(fillet(ws, True, 30)), sh.rear(fillet(rw, True, 30))]
        h += [sh.side([(y0, .322), (y1, .322), (y1, zt), (y0, zt)]) for y0, y1, _, zt in arch_bays(sh, .86)]
        return h + ([sh.side(fillet([(a, .322), (b, .322), *doorway(a, b)[2:]], True, 30)) for a, b in (d1, d2)] if g < 0 else [])
    vf = (.344 - .30) / 2.465 * H          # 内壁下沿埋到地板以下
    cabin_inner(c, sh, holes, d=.05, mat='%white', head='%roof', v0=vf, corner=3, lmax=2.4, lap=.004)
    tub(c, sh, .360, d=.05, wall='%panel', floor='%floor', v0=vf, taper=0, n=5, bays=arch_bays(sh, .86), tuck=0)
    chassis(c, sh, .86)

    # 车门：前门一扇往后滑，中门两扇左右分开
    def door(w, y, name, amount, txt, warn=1):
        q = leaf(w, .335, 2.448, rrect(0, 1.390, w - .200, 1.860, .06), base='@trim', inner='%dgrey', t=.030, off=-.008)
        s = slab(rrect(0, 0, .400, .150, .012), .003, 0, 'M_kit', '@steel', uv=atlas.fit(txt), step=46, back=True).move(0, 1.180, -.008)
        s += slab(rrect(0, 0, .090, .105, .008), .003, 0, 'M_kit', '@trim', uv=atlas.fit('pinch'), step=46, back=True).move(warn * (w / 2 - .165), 1.620, -.008)
        s += tube([(-warn * (w / 2 - .055), 1.050, 0), (-warn * (w / 2 - .055), 1.070, .024), (-warn * (w / 2 - .055), 1.450, .024), (-warn * (w / 2 - .055), 1.470, 0)], .010, 6, '@steel',
                  caps=False)
        c.move(name, on_side(q + s, -1, 0, 0), (-W - .032, y, 0))
        c.mover(name, 'slide', (0, math.copysign(1, amount), 0), abs(amount), 1.4)
    door(1.020, (d1[0] + d1[1]) / 2, 'A_door', 1.0, 'door_in', -1)
    door(.632, d2[0] + .303, 'A_door_2', -.62, 'door_out', -1)
    door(.632, d2[1] - .303, 'A_door_3', .62, 'door_out', 1)

    c.add(rbox(.073, .036, 2.110, .006, '@trim', 1).move(-1.2415, -4.890, 1.385))      # 前门柱密封条：车角在这里往里收，不挡住会从斜前方看进车厢
    for a, b in ((d1[0] - .04, d1[1] + 1.02), (d2[0] - .68, d2[1] + .68)):      # 车门滑轨罩
        c.add(rbox(.060, b - a, .043, .008, '@trim', 1, skip='+x').move(-W - .004, (a + b) / 2, 2.4835))

    # 前部：标志、牌照、雾灯、雨刷、后视镜
    p, _ = on(sh, 0, .800)
    c.add(slab(rrect(0, 0, .900, .177, .03), .040, .003, 'M_kit', '@steel', uv=atlas.fit('bus_mark')).at(p + Y * .028, X, Z))
    plates(c, sh, 'p_bus', .520, .510, front=.030, rear=.030)
    p, _, _, n = sh.frame(sh.front([(.900, .520)]))
    c.both(lathe_dir(round_lamp(.055, n=14, depth=.03, dome=.014), p + n * .022, n))
    for a, b in (((.18, 1.015), (.62, 1.400)), ((-.78, 1.015), (-.34, 1.400))):
        c.add(wiper(sh, a, b, (.58, .42)))
    for g in (1, -1):
        m = rbox(.235, .110, .400, .045, '@trim', 2) + slab(rrect(0, 0, .200, .365, .03), .020, 0, '@mirror', '@trim', step=46).at((0, .0375, 0), -X, Z)
        m = m.move(g * 1.300, -5.420, 2.060)
        c.add(m, tube([(g * .980, -4.960, 2.660), (g * 1.060, -5.080, 2.700), (g * 1.170, -5.330, 2.760), (g * 1.290, -5.430, 2.640), (g * 1.300, -5.425, 2.240)], .022, 7, '@trim'))
    # 车尾小件
    p, _ = on(sh, 0, 1.180, rear=True)
    c.add(slab(rrect(0, 0, 1.000, .200, .02), .034, .002, 'M_kit', '@trim', uv=atlas.fit('keep_off')).at(p - Y * .026, -X, Z))
    for x in (.930,):
        c.both(lens(sh, 'rear', rrect(x, 2.620, .100, .050, 0), 'M_tail', 0, .012, .004))
        c.both(lens(sh, 'rear', rrect(.940, .510, .140, .050, 0), 'M_tail', .027, .008, .002))
    c.add(rbox(.50, .022, .030, .006, 'M_tail').move(0, float(on(sh, 0, 2.300, rear=True)[0][1]) + .006, 2.300))
    for y in (-4.55, -1.0, 1.9, 4.6):
        q = lens(sh, 'side', rrect(y, .410, .070, .030, 0), 'M_turn', -.001, .012, .004)
        c.add(q) if y < -4 else c.both(q)       # 右前是车门
    # 侧面路牌（右侧靠前门，装在第一块侧窗里）
    c.add((rbox(.040, 1.060, .200, .006, '@trim') + slab(rrect(0, 0, 1.020, .153, 0), .003, 0, 'M_sign', uv=atlas.fit('led_bus_side', True)).at((-.0205, 0, 0), -Y, Z)).move(-1.165, -3.210, 2.150))
    for y in (-3.55, -2.87):
        c.add(rbox(.034, .024, .110, 0, '@trim', 0, skip='-z').move(-1.184, y, 2.300))
    # 车顶：空调、检修盖、通风窗
    c.add(rbox(1.760, 2.500, .240, .080, '@white', 3, skip='-z').move(0, .700, 3.030))
    for g in (1, -1):
        c.add(slab(rrect(0, 0, 2.000, .110, .02), .004, 0, 'M_kit', '@trim', uv=atlas.fit('grille'), step=46).at((g * .879, .700, 3.030), g * Y, Z))
        for y in (.20, 1.20):
            c.add(lathe([(.300, 0), (.300, .018), (.260, .018), (.240, .004), (.0, .004)], 16, mats=['@steel2', '@steel2', '@gap', '@dgrey'], crease=30).move(g * .420, y, 3.148))
    c.add(rbox(1.500, .030, .050, 0, '@steel2', 0).move(0, .700, 3.150))
    for y in (-3.200, 3.400):
        c.add(rbox(.720, .720, .090, .030, '@white', 1, skip='-z').move(0, y, 2.985), rbox(.560, .560, .020, .008, '@steel2', 1, skip='-z').move(0, y, 3.036))
    c.add(rbox(1.000, .900, .150, .050, '@white', 2, skip='-z').move(0, -1.700, 3.010))
    for g in (1, -1):
        c.add(rbox(.060, 8.600, .050, .012, '@skyd', 1, skip='-z').move(g * 1.000, .200, 2.945))

    # 车厢里
    q = np.concatenate([[sh.s_at(1.150, .5)], np.linspace(sh.s_at(1.150, .5), sh.S, 40)[1:]])
    q = Offset(sh, -.050).P(np.column_stack([q, np.full(len(q), vf)]))[:, :2]
    q[-1, 0] = 0
    a, b, x, _ = arch_bays(sh, .86)[1]                                    # 抬高的地板给后轮包让位，不然会横穿轮拱
    vv, tt = tri_poly(np.vstack([q, (q[:-1] * [-1, 1])[::-1]]), [arr([(g * x, a), (g * 3, a), (g * 3, b), (g * x, b)][::g]) for g in (1, -1)])
    c.add(Soup().add(np.column_stack([vv, np.full(len(vv), .620)])[tt], Z, '%floor'), panel((-1.205, 1.150, .360), (2.410, 0, 0), (0, 0, .260), '%floor', (1, 1)),
          rbox(2.400, .012, .040, 0, '%yellow', 0, skip='-x +x').move(0, 1.146, .602))
    s = Soup()
    z1 = 2.830
    for g in (1, -1):
        rows = [(-1.520, .36, .86, .73), (-.800, .36, .86, .73)] + ([(-.080, .36, .86, .73), (.560, .36, .86, .73)] if g > 0 else [])
        rows += [(1.300, .62, .86, .73), (2.000, .62, .86, .73), (2.780, .70, .86, .73), (3.600, .62, .86, .73)]
        for i, (y, z, w, x) in enumerate(rows):
            if g < 0 and i == 1:
                continue
            m = '%orange' if i == 0 else '%seatb'
            s += shell_seat(w, m, m, drop=.08 if z > .65 else 0).move(g * x, y, z)      # 轮包上那排垫高
            if i % 2 == 0 or z > .5:
                s += pole(g * .300, y + .494, z + .985, z1 - .02) if i % 2 else pole(g * .300, y + .494, z, z1 - .02)
        s += straps(g * .420, list(np.arange(-3.2, 4.1, .52)), 2.420, '%orange', '%yellow', 2.80, 4)
        s += rbox(.120, 8.300, .036, 0, 'M_light', 0, skip='+z').move(g * .640, .200, 2.745)
    s += shell_seat(2.260, '%seatb', '%seatb').move(0, 4.240, .620)
    for y in (d1[1] + .08, d2[0] - .06, d2[1] + .06):
        s += pole(-1.100, y, .360, 2.76) + pole(-.480, y, .360, 2.800)
        s += tube([(-1.100, y, 1.150), (-.480, y, 1.150)], .0145, 6, '%yellow', caps=False)
        s += rbox(.600, .016, .560, .004, '%sky', 0).move(-.790, y, .760)
    # 驾驶位
    s += rbox(1.040, .040, 1.250, 0, '%dgrey', 0, skip='-z').move(.680, -3.760, .985)
    s += rbox(.030, .890, .900, 0, '%dgrey', 0, skip='-z +y').move(.180, -4.215, .810)
    s += rbox(1.960, .420, .180, .040, '@dash', 1).move(0, -4.880, 1.000) + rbox(1.880, .240, .580, 0, '%dgrey', 0, skip='-z +z').move(0, -4.930, .640)
    s += rbox(.700, .300, .200, .040, '@dash', 1).rot('x', -20).move(.640, -4.720, 1.080)
    s += slab(rrect(0, 0, .420, .150, .02), .050, 0, 'M_kit', '@trim', uv=atlas.fit('dials'), step=46).at(arr([.640, -4.590, 1.160]) - unit([0, 1, .60]) * .046, -X, unit([0, -.60, 1]))
    s += steering(.225, tilt=62, col=.78).move(.640, -4.440, 1.180)
    s += seat(.52, '@seatd', '@dgrey', back=.66, tilt=6, cushion=.43).move(.640, -4.350, .640) + rbox(.40, .36, .30, 0, '@trim', 0, skip='-z').move(.640, -4.120, .510)
    s += rbox(.260, .240, .860, .030, '%orange').move(-.120, -4.330, .790) + slab(rrect(0, 0, .170, .115, 0), .003, 0, 'M_kit', uv=atlas.fit('screen')).at((-.250, -4.330, 1.130), Y, Z, -X)
    c.add(s)
    # 轮子
    w1 = wheel(R, .275, 'bus', rim='@rim', acc='@steel2', nuts=8, nt=30, n=20)
    w2 = wheel(R, .275, 'bus', rim='@rim', acc='@steel2', nuts=8, nt=30, n=20, hub='rear')
    c.wheels(w1, yf, yr, 1.055, 1.045, zc=R, rear=w2)
    c.add(strut((-.95, yr, R), (.95, yr, R), .09, 8, '@dgrey'), strut((-.95, yf, R), (.95, yf, R), .07, 8, '@dgrey'))
    c.lamps2((.80, -5.24, .80), '#FFF3D6', 13, 'head')
    c.lamps2((1.08, 5.28, 1.17), '#FF5A4E', 2.6, 'tail')
    c.lamp((0, -2.4, 2.60), '#FFF4DC', 6, 'indoor')
    c.lamp((0, 2.2, 2.60), '#FFF4DC', 6, 'indoor')
    c.lamp((0, -5.35, 2.59), '#FFC46A', 3, 'sign')
    c.sit((.640, -4.110, .910), who='driver')
    for y, z in ((-1.520, .36), (-.800, .36), (-.080, .36), (1.300, .62), (2.000, .62), (2.780, .70), (3.600, .62)):
        for x in (.94, .52):
            c.sit((x, y + .22, z + .445))
            if y not in (-.800, -.080):
                c.sit((-x, y + .22, z + .445))
    c.meta['paints'] = ['#9CC8EE', '#8ED3B4', '#F5B9CB', '#F8CE76', '#B9AEE8']
    f = Far(c, xw=W)
    kb = (zb - .30) / (2.955 - .066 - .14 - .30)
    f.shell(sh, [(0, .06, '@trim'), (.06, kb, 'M_paint'), (kb, 1, '@cream'), (1, None, '@cream')], deck=roof, crown=True)
    # 前脸黑面罩绕过车角、接成侧窗带：折线和粗网格的列对齐，才不会被车身顶穿
    q = [(0, 2.730), (sh.s1, 2.730), (sh.sf(1.08, 2.730), 2.730), ((sh.s1 + sh.s2) / 2, 2.340), (sh.s2, 2.314), ((sh.s2 + sh.s3) / 2, 2.314), (sh.s_at(4.930, 1.7), 2.314)]
    for (a, za), (b, z_) in zip(q, q[1:]):
        f.tile(sh, 'sz', [(a, 1.050), (b, 1.050), (b, z_), (a, za)], '@trim', .012)
    for g, w in ((1, left), (-1, right)):
        for a, b in w:
            f.tile(sh, 'side', pane(a, b), LIT, .024, sides=(g,))
    for a, b in (d1, d2):
        f.tile(sh, 'side', doorway(a, b), '@trim', .030, sides=(-1,))
        m_ = (a + b) / 2
        for u0, u1 in ((a + .09, m_ - .05), (m_ + .05, b - .09)):
            f.tile(sh, 'side', [(u0, .50), (u1, .50), (u1, 2.30), (u0, 2.30)], LIT, .042, sides=(-1,))
    f.tile(sh, 'sz', [(0, 1.080), (sh.s1, 1.080), (sh.s1, 2.420), (0, 2.420)], LIT, .024)
    f.tile(sh, 'sz', [(sh.s1, 1.080), (sh.sf(1.090, 1.080), 1.080), (sh.sf(1.050, 2.420), 2.420), (sh.s1, 2.420)], LIT, .024)
    f.screen(sh, 'rear', [(0, 1.420), (1.02, 1.420), (1.0, 2.720), (0, 2.720)], '@trim', .012).screen(sh, 'rear', [(0, 1.480), (.900, 1.480), (.880, 2.240), (0, 2.240)], LIT, .024)
    f.screen(sh, 'front', [(0, 2.475), (.890, 2.475), (.890, 2.705), (0, 2.705)], 'M_sign', .024, lambda g: atlas.decal('led_bus', (-.890, 0, 2.475), X, Z, 1.780, .230, True))
    f.screen(sh, 'rear', [(0, 2.368), (.440, 2.368), (.440, 2.632), (0, 2.632)], 'M_sign', .024, lambda g: atlas.decal('led_bus_rear', (.440, 0, 2.368), -X, Z, .880, .264, True))
    f.rect(sh, 'front', .86, .802, .42, .15, 'M_head').rect(sh, 'rear', 1.06, 1.17, .20, .26, 'M_tail').rect(sh, 'rear', 1.06, .83, .20, .24, 'M_turn')
    f.tile(sh, 'side', [(-1.430, .425), (.920, .425), (.920, .950), (-1.430, .950)], 'M_kit', .016, lambda g: side_text('bus_ad', g, -1.430, .920, .425, .950), sides=(1,))
    f.tile(sh, 'side', [(.860, .520), (2.360, .520), (2.360, .815), (.860, .815)], 'M_kit', .016, lambda g: side_text('bus_mark', g, .860, 2.360, .520, .815), sides=(-1,))
    f.box(0, .700, 3.030, 1.76, 2.50, .24, '@white', '-z').box(0, -1.700, 3.000, 1.0, .90, .16, '@white', '-z').box(1.300, -5.420, 2.060, .235, .11, .40, '@trim', both=True)
    return c


# ------------------------------------------------------------------ 电车

ZF = 1.100                # 车厢地板，与站台面（轨面以上 1.1 米）平
DY, DW = 5.0, .72         # 车门中心到车厢中心、单扇门宽
AX = .430                 # 轮对半径
BY = 6.75                 # 转向架中心


def bogie():
    """转向架：原点在轨面、转向架中心，不含轮对。"""
    s = Soup()
    f = [(-1.36, .50, .03), (-.84, .50, .05), (-.46, .34, .06), (.46, .34, .06), (.84, .50, .05), (1.36, .50, .03),
         (1.36, .64, .04), (.80, .69, .06), (.42, .57, .06), (-.42, .57, .06), (-.80, .69, .06), (-1.36, .64, .04)]
    for g in (1, -1):
        s += slab(f, .130, .012, '@grey', back=True, step=46).at((g * .935, 0, 0), g * Y, Z, g * X)
        for y in (-1.05, 1.05):
            s += rbox(.180, .280, .270, .030, '@dgrey', 1, skip='-x' if g > 0 else '+x').move(g * 1.025, y, AX)
            s += lathe_dir(lathe([(.100, 0), (.088, .026), (0, .032)], 9, '@steel2', crease=30), arr([g * 1.114, y, AX]), g * X)
            s += rbox(.150, .150, .190, 0, '@dgrey', 0, skip='-x' if g > 0 else '+x').move(g * .875, y * .50, .500)
        s += lathe([(.205, 0), (.250, .045), (.250, .135), (.205, .180)], 10, '@rubber', crease=60).move(g * .930, 0, .600)
        s += rbox(.460, .520, .035, 0, '@dgrey', 0).move(g * .930, 0, .797) + rbox(.300, .340, .150, 0, '@dgrey', 0, skip='-z +z').move(g * .930, 0, .880)
        s += strut((g * 1.130, -.620, .640), (g * 1.130, .140, .720), .034, 6, '@steel2') + strut((g * 1.130, .140, .720), (g * 1.130, .640, .772), .017, 4, '@steel', caps=False)
        s += rbox(.100, .070, .110, 0, '@dgrey', 0).move(g * 1.100, -.640, .630) + rbox(.100, .070, .170, 0, '@dgrey', 0).move(g * 1.100, .660, .820)
    s += rbox(1.900, .360, .200, .020, '@dgrey', skip='-x +x').move(0, 0, .460)
    for g in (1, -1):
        s += strut((-g * .62, g * .46, .450), (g * .37, g * .46, .450), .165, 8, '@dgrey') + rbox(.300, .160, .110, 0, '@dgrey', 0, skip='-y +y').move(-g * .16, g * .250, .460) + rbox(.150, .700, .300, 0, '@dgrey', 0).move(g * .43, g * .82, .440)
    return s


def wheelset():
    """轮对：两只带轮缘的钢轮加车轴，轨距 1.435。"""
    p = [(.07, .690), (.456, .684), (.434, .712), (.428, .805), (.360, .800), (.335, .755), (.120, .770), (0, .802)]
    w = lathe(p, 15, mats=['@dgrey', '@steel', '@steel', '@steel2', '@dgrey', '@grey', '@steel2'], crease=50)
    for i in range(4):
        w += lathe([(.034, 0), (0, .0005)], 4, '@gap').move(.235 * math.cos(i * TAU / 4), .235 * math.sin(i * TAU / 4), .7650)
    w = w.rot('y', 90)
    return w + w.mirror('x') + strut((-.70, 0, 0), (.70, 0, 0), .078, 7, '@dgrey', caps=False)


def long_bench(n, w=.465, plain=None):
    """靠墙长椅，n 个座位：局部 x 沿车身，墙在 y=0，朝 -Y 坐，z=0 是地板；两端带屏风和扶手杆。"""
    L = n * w
    s = Soup()
    for i in range(n):
        x = -L / 2 + i * w
        for o, b in (((x, -.150, .470), (0, .075, .460)), ((x, -.560, .455), (0, .430, -.020))):
            h = float(np.linalg.norm(b))
            s += panel(o, (w, 0, 0), b, plain or 'M_inside', (1, 1), None if plain else atlas.decal('moquette', o, X, arr(b) / h, w, h))
    lip = plain or '%seatb'

    def run(p, mat):
        return loft([[(-L / 2, *q), (L / 2, *q)] for q in p], mat, closed=False, crease=60, flip=True)
    s += run([(-.560, .455), (-.588, .430), (-.578, .372), (-.500, .356)], lip) + run([(-.010, .700), (-.010, .958), (-.052, .958), (-.075, .930)], lip) + run([(-.440, .358), (-.440, .050)], '%steel2')
    for g in (1, -1):
        x = g * (L / 2 + .014)
        s += rbox(.030, .574, 1.000, 0, '%white', 0).move(x, -.283, .800)
        s += tube([(x, -.600, .330), (x, -.600, 1.200), (x, -.500, 1.560), (x, -.500, 2.105)], .021, 5, '%yellow', caps=False)
    return s


def cross_seat(w=.900):
    """双人座（朝 -Y，原点在靠背根部的地板上）：绒面坐垫靠背、白头枕巾、过道侧拉手。"""
    p = [(-.440, .300), (.080, .300), (.120, .500), (.190, 1.060), (.160, 1.105), (.110, 1.105), (.075, 1.070), (-.010, .440), (-.440, .470), (-.475, .430)]
    m = ['%steel2', '%seatb', '%seatb', '%seatb', '%seatb', '%seatb', None, None, '%seatb', '%seatb']
    s = sweep(p, [(w / 2, 0, 0), (-w / 2, 0, 0)], mats=m, mat='%seatb', crease=50)
    h = w / 2
    for x in (-w / 2, 0):
        for o, b in (((x, -.440, .470), (0, .430, -.030)), ((x, -.010, .440), (0, .085, .630))):
            k = float(np.linalg.norm(b))
            s += panel(o, (h, 0, 0), b, 'M_inside', (1, 1), atlas.decal('moquette', o, X, arr(b) / k, h, max(k, h)))
        c = arr([x + h / 2, .0545, .945])
        up = unit([0, .085, .630])
        s += slab(rrect(0, 0, .330, .200, 0), .008, 0, '%white').at(c, X, up)
    s += rbox(.300, .260, .300, 0, '%dgrey', 0, skip='-z +z').move(0, -.180, .150)
    return s + tube([(-w / 2 + .010, .150, .960), (-w / 2 + .010, .150, 1.170), (-w / 2 + .130, .150, 1.170), (-w / 2 + .130, .150, 1.090)], .015, 4, '%yellow', caps=False)


def ac_unit(y, L=3.000, w=1.800):
    s = rbox(w, L, .400, .080, '@white', 1, skip='-z').move(0, y, 3.780)
    for g in (1, -1):
        s += slab(rrect(0, 0, L * .84, .150, .02), .004, 0, 'M_kit', '@trim', uv=atlas.fit('grille'), step=46).at((g * (w / 2 - .001), y, 3.800), g * Y, Z)
        s += lathe([(.400, 0), (.400, .022), (.350, .022), (.325, .004), (0, .004)], 12, mats=['@steel2', '@steel2', '@gap', '@dgrey'], crease=30).move(0, y + g * .720, 3.980)
        for k in (0, 90):
            s += rbox(.690, .016, .012, 0, '@steel2', 0, skip='-z -x +x').rot('z', k).move(0, y + g * .720, 3.994)
    return s


def pantograph():
    """单臂受电弓，原点在车顶中心、朝 -Y 折。"""
    s = Soup()
    for x in (-.55, .55):
        for y in (-.55, .55):
            s += lathe([(.070, 0), (.070, .030), (.038, .040), (.060, .062), (.036, .080), (.056, .100), (.030, .120), (.030, .160)], 8, '@cream', crease=30).move(x, y, 0)
        s += bar((x, -.72, .180), (x, .72, .180), .050, .044, '@dgrey')
    for y in (-.55, .55):
        s += bar((-.60, y, .180), (.60, y, .180), .044, .036, '@dgrey')
    e = (0, -.640, .720)
    s += strut((0, .500, .230), e, .034, 7, '@grey') + strut((.080, .465, .208), (.080, -.625, .692), .014, 5, '@steel2')
    s += strut((-.180, .500, .230), (.180, .500, .230), .045, 8, '@dgrey') + strut((-.110, *e[1:]), (.110, *e[1:]), .042, 8, '@dgrey')
    for g in (1, -1):
        s += strut((g * .060, e[1], e[2]), (g * .280, .250, 1.210), .020, 6, '@grey', caps=False)
        s += strut((g * .160, .120, .235), (g * .160, .460, .245), .036, 7, '@steel2')
    s += strut((-.360, .250, 1.215), (.360, .250, 1.215), .018, 6, '@dgrey')
    for y in (.140, .360):
        s += sweep([(-.030, -.012), (.030, -.012), (.030, .012), (-.030, .012)], [(-.860, y, 1.090), (-.700, y, 1.235), (-.520, y, 1.265), (.520, y, 1.265), (.700, y, 1.235), (.860, y, 1.090)],
                   mat='@copper')
    for g in (1, -1):
        s += bar((g * .360, .120, 1.238), (g * .360, .380, 1.238), .030, .036, '@dgrey')
    return s


def car_end(yb):
    """车端：贯通道风挡、端门、车钩、扶手。按车尾（+Y）做，车头那端转半圈。"""
    s = Soup()
    s += loft([[(x, yb - .010 + k * .046, z) for x, z in fillet(rrect(0, 2.060, 1.180 - (k % 2) * .090, 2.200 - (k % 2) * .090, .10), True, 45)] for k in range(6)],
              '@rubber', crease=20, flip=True)
    s += slab(rrect(0, 0, 1.170, 2.190, .10), .020, .006, '@dgrey', holes=[fillet(rrect(0, 0, .900, 1.920, .04), True, 45)]).at((0, 9.980 + yb - 9.760, 2.060), -X, Z)
    a, b = yb - .001, yb + .238
    s += panel((-.450, a, ZF), (.900, 0, 0), (0, b - a, 0), '@steel2', (1, 1)) + panel((-.450, b, 3.020), (.900, 0, 0), (0, a - b, 0), '@grey', (1, 1))
    for g in (1, -1):
        s += panel((g * .450, a if g < 0 else b, ZF), (0, (b - a) * (1 if g < 0 else -1), 0), (0, 0, 1.920), '@grey', (1, 1))
        s += tube([(g * .960, yb - .004, 1.300), (g * .960, yb + .055, 1.320), (g * .960, yb + .055, 2.580), (g * .960, yb - .004, 2.600)], .015, 5, '@steel2', caps=False)
        s += tube([(g * .780, yb - .02, .960), (g * .780, yb + .110, .880), (g * .760, yb + .140, .640), (g * .740, yb - .06, .560)], .026, 5, '@rubber', caps=False)
    door = leaf(.920, ZF + .004, 3.024, rrect(0, 2.440, .520, .860, .06), base='@steel', inner='%white', t=.034, off=-.008).at((0, yb - .087, 0), -X, Z)
    s += rbox(.260, .260, .160, 0, '@dgrey', 0, skip='-z +z').move(0, yb - .120, .860) + rbox(.200, .420, .200, .024, '@dgrey').move(0, yb + .000, .760) + rbox(.300, .090, .300, .036, '@trim').move(0, yb + .190, .760)
    return s + door


def coach(key, head):
    """电车一节 20 米：白车身、天蓝腰带、终端绿细线。head=True 是带驾驶室的头车。"""
    c = Car(key, (.93, 1.920, 3.55))
    W, yf, yr = 1.45, (-10.0 if head else -9.76), 9.76
    roofc = flow((-9.3, 3.540), (-8.2, 3.625), (-6.8, 3.650), (9.76, 3.650)) if head else (lambda y: np.full(np.shape(y), 3.650))

    def roof(x, y):
        return roofc(y) - .110 * (np.abs(x) / 1.10) ** 2.2
    front = dict(dF=flow((0, .160), (.055, .035), (.16, 0), (.40, .055), (.70, .270), (1, .600)), rF=.80, bowF=.28, tapF=.05, ytF=-7.6) if head else dict(dF=0., rF=.16)
    sh = Shell(W, yf, yr, .930, roof, 2.267, Rh=(.45 if head else .05, .38, .05), Rv=.26, dS=pieces([(0, .040), (.075, .008), (.18, 0), (.70, 0), (1, .030)]), dR=0., rR=.16, **front)
    H = sh.H
    vf = (ZF - .018 - .930) / 2.267 * H      # 内壁下沿埋到地板以下
    zg0, zg1 = 1.900, 2.930
    zb = ((1.360, 1.800, 'M_paint'), (1.275, 1.335, '@green'))

    def pane(a, b, z0=zg0, z1=zg1, r=.09):
        return [(a, z0, r), (b, z0, r), (b, z1, r), (a, z1, r)]
    mid = [(-3.46, -1.22), (-1.12, 1.12), (1.22, 3.46)]
    tail = [(6.50, 7.72), (7.82, 9.04)]
    groups = [mid, tail, [(-7.28, -6.50)] if head else [(-b, -a) for a, b in tail[::-1]]]
    cabw = [pane(-8.120, -7.740, 1.900, 2.930, .07), pane(-8.830, -8.420, 1.930, 2.900, .09)] if head else []
    ws = [(-1.070, 1.930, .16), (1.070, 1.930, .16), (.980, 2.870, .14), (-.980, 2.870, .14)]
    gate = rrect(0, 2.060, .900, 1.920, .04)
    dws = [(-DY, [(-DY - .705, ZF, 0), (-DY + .705, ZF, 0), (-DY + .705, 3.000, .05), (-DY - .705, 3.000, .05)]),
           (DY, [(DY - .705, ZF, 0), (DY + .705, ZF, 0), (DY + .705, 3.000, .05), (DY - .705, 3.000, .05)])]
    ends = (1,) if head else (1, -1)

    def ribbon(w, e=.075):
        return pane(w[0][0] - e, w[-1][1] + e, zg0 - e * .75, zg1 + e * .75, .13)

    def regs(g):
        side, sz = sh.side, sh.sz
        a, b = -.2, sh.S + .2

        def belt(z0, z1, mat):
            return patch([(a, z0), (b, z0), (b, z1), (a, z1)], sz, mat)
        r = [*[belt(*q) for q in zb], belt(3.075, 3.150, 'M_paint'),
             patch([(a, .5), (b, .5), (b, .985), (a, .985)], lambda q: np.maximum(sz(q), [-9, -.01]), '@grey')]
        for w in groups:
            r.append(patch(ribbon(w), side, '@trim'))
            r += [glazing(pane(*q), side, ret=.073, b=(.17 * i + .1) % 1) for i, q in enumerate(w)]
        for y, q in dws:
            r.append(patch(inset(q, -.032), side, '@steel2'))
            r.append(Region(side(fillet(q, True, 30)), None, ret=.047, ret_mat='@steel2'))
        for nm, y0, y1, z0, z1 in (('no_head' if head else 'no_car', 3.680, 4.140, 1.090, 1.189), ('line_mark', 3.650, 4.170, 2.540, 2.656)):
            r.append(patch([(y0, z0), (y1, z0), (y1, z1), (y0, z1)], side, 'M_kit', 0, uv=side_text(nm, g, y0, y1, z0, z1)))
        for e in ends:
            f = sh.rear if e > 0 else sh.front
            r.append(patch(inset(gate, -.05), f, '@steel2'))
            r.append(Region(f(fillet(gate, True, 45)), None, ret=.084, ret_mat='@steel2'))
        if not head:
            return r
        # 驾驶室侧：乘务门、小窗、车头与车身的接缝
        for q in cabw:
            r.append(patch(inset(q, -.045), side, '@trim'))
            r.append(glazing(q, side, ret=.073, b=.7))
        r.append(groove(side(fillet([(-8.250, 1.060, .02), (-7.610, 1.060, .02), (-7.610, 3.050, .05), (-8.250, 3.050, .05)], True, 45)), .006, .010, closed=True))
        r.append(groove(np.vstack([side([(-8.950, 1.000), (-8.950, 2.0), (-8.950, 3.120)]), [[side([(-8.950, 3.120)])[0, 0], sh.V - .004]]]), .006, .010))
        # 前脸：面罩、风挡、路牌、灯
        sA, sB = sh.s_at(-9.060, 2.0), sh.s_at(-8.990, 3.0)
        r.append(patch([(a, 1.850), (sA, 1.850, .16), (sB, 3.165, .16), (a, 3.165)], sz, '@trim'))
        r.append(glazing(ws, sh.front, ret=.073, b=.4))
        r.append(patch(rrect(0, 3.020, 1.120, .210, 0), sh.front, 'M_sign', 0, uv=atlas.decal('led_train', (-.560, 0, 2.915), X, Z, 1.120, .210, True)))
        zl = 1.580          # 灯组中心高度
        h0, h1 = sh.sf(.560, zl), sh.s_at(-9.300, zl)
        r.append(pad([(h0, zl - .128, .09), (h1, zl - .128, .09), (h1, zl + .128, .09), (h0, zl + .128, .09)], sz, '@trim', -.010, .012, step=23))
        for x, rr, m, cell in ((.690, .098, 'M_head', 'bowl'), (.915, .098, 'M_head', 'bowl')):
            r.append(patch(circle(x, zl, rr, 16), sh.front, m, -.010, step=1, uv=rib_uv((g * (x - g * rr), 0, zl - rr), X, Z, 2 * rr, 2 * rr, cell)))
        s0, s1 = sh.sf(1.055, zl), sh.s_at(-9.380, zl)
        for z in (-.045, .045):
            r.append(patch([(s0, zl + z - .032, .03), (s1, zl + z - .032, .03), (s1, zl + z + .032, .03), (s0, zl + z + .032, .03)], sz, 'M_tail', -.010, step=46))
        r.append(patch(rrect(0, zl, .800, .178, .05), sh.front, 'M_kit', 0, uv=atlas.decal('line_mark', (-.400, 0, zl - .089), X, Z, .800, .178)))
        r.append(patch(rrect(0, 1.105, .560, .120, .03), sh.front, 'M_kit', 0, uv=atlas.decal('no_head', (-.280, 0, 1.045), X, Z, .560, .120)))
        return r
    ks = [.075, .18] if not head else [.055, .16, .40]
    e = lower(c, sh, regs, base='@white', roll=3, corner=(5, 2) if head else 2, vlines=[k * H for k in ks], slines=[sh.side([(y, 2.0)])[0, 0] for y in ((-9.0,) if head else ())], lmax=2.6, tol=.008 if head else .0065)
    deck(c, sh, e, roof, lambda g: [], base='@steel2', gx=(.34, .68), gy=np.arange(-8.4, 9.6, 2.5))

    def holes(g):
        h = [sh.side(fillet(pane(*q), True, 30)) for w in groups for q in w] + [sh.side(fillet(q, True, 30)) for q in cabw]
        # 门洞往下多切 4 厘米，不在地板边上留碎条
        h += [sh.side(fillet([(a[0], a[1] - .04 * (a[1] < ZF + .01), *a[2:]) for a in q], True, 30)) for _, q in dws]
        h += [(sh.rear if k > 0 else sh.front)(fillet(rrect(0, 2.040, .900, 1.960, .04), True, 45)) for k in ends]
        return h + ([sh.front(fillet(ws, True, 30))] if head else [])
    cabin_inner(c, sh, holes, d=.085, mat='%white', head='%roof', v0=vf, corner=(3, 2) if head else 2, lmax=2.6, lap=.004)
    tub(c, sh, ZF, d=.085, wall='%panel', floor='%floor', v0=vf, taper=0, n=5, tuck=0)
    under(sh, .932, [], c.out, '@dgrey')

    # 车门 A_door_1…8：左前两扇、左后两扇、右前两扇、右后两扇；单数往前滑，双数往后滑
    def door(n, g, yd, d):
        rg = [patch([(-DW / 2, z0), (DW / 2, z0), (DW / 2, z1), (-DW / 2, z1)], same, m) for z0, z1, m in zb]
        k = d * g           # 局部 x 朝向合缝一侧的符号（从外面看）
        rg.append(patch(rrect(-k * .305, 1.590, .034, .150, .012), same, '@steel2'))
        q = leaf(DW - .004, ZF + .004, 3.012, rrect(0, 2.415, .460, 1.030, .08), rg, t=.030, off=-.008, b=.12 * n, step=46)
        q += slab(rrect(0, 0, .078, .091, .008), .002, 0, 'M_kit', '@trim', uv=atlas.fit('pinch'), step=46, back=True).move(-k * .165, 2.120, -.008)
        c.move(f'A_door_{n}', on_side(q, g, 0, 0, 0), (g * (W - .045), yd + d * DW / 2, 0))
        c.mover(f'A_door_{n}', 'slide', (0, d, 0), .70, 1.6)
    n = 0
    for g in (1, -1):
        for yd in (-DY, DY):
            for d in (-1, 1):
                n += 1
                door(n, g, yd, d)
            c.add(rbox(.100, 1.410, .040, 0, '@steel2', 0).move(g * 1.412, yd, ZF - .015), rbox(.028, 1.560, .026, 0, '@steel2', 0).move(g * 1.440, yd, 3.046))
            c.add(rbox(.030, .120, .030, .006, 'M_turn', skip='-x' if g > 0 else '+x').move(g * 1.436, yd, 3.112))
            c.add(panel((g * 1.340, yd - g * .700, ZF + .003), (0, g * 1.400, 0), (-g * .110, 0, 0), '%yellow', (2, 1)))
            # 门机盖板、线路图
            c.add(rbox(.110, 1.760, .200, .012, '%white', skip='+x' if g > 0 else '-x').move(g * 1.318, yd, 3.112))
            c.add(slab(rrect(0, 0, .800, .160, 0), .003, 0, 'M_inside', '%white', uv=atlas.fit('linemap')).at((g * 1.263, yd, 3.108), -g * Y, Z, -g * X))
        # 侧面路牌
        q = lens(sh, 'side', rrect(-3.910, 2.640, .580, .124, .012), '@trim', 0, .012, .003)
        c.add(q if g > 0 else q.mirror('x'))
        p, _, _, nn = sh.frame(sh.side([(-3.910, 2.640)]))
        nn = unit(nn * [g, 1, 1])
        c.add(slab(rrect(0, 0, .550, .098, 0), .003, 0, 'M_sign', '@trim', uv=atlas.fit('led_train_side', True)).at(p * [g, 1, 1] + nn * .0115, g * Y, np.cross(nn, g * Y), nn))
        # 雨檐、车侧扶手
        gu = sh.P([(sh.s2 + .5, H + sh.F * .50)])[0]
        c.add(sweep([(-.016, -.010), (.016, -.010), (.016, .012), (-.016, .012)], [(g * (gu[0] + .004), y, gu[2] + .004) for y in ((-8.6, 9.70) if head else (-9.70, 9.70))], mat='@steel2'))
        for w in groups:           # 上半截小窗的横档
            for a, b in w:
                c.add(rbox(.022, b - a - .004, .030, 0, '@trim', 0, skip='-y +y').move(g * 1.4395, (a + b) / 2, 2.640))

    for k in ends:
        q = car_end(9.760)
        c.fix(q if k > 0 else q.rot('z', 180))

    # 车下
    for y in (-BY, BY):
        c.add(bogie().move(0, y, 0))
        for d in (-1.05, 1.05):
            i = 1 + (y > 0) * 2 + (d > 0)
            c.move(f'A_axle_{i}', wheelset(), (0, y + d, AX))
    eq = [(-4.950, -4.100, .440, '@grey', None), (-3.950, -2.050, .560, '@steel2', 'grille'), (-1.900, -.750, .500, '@grey', 'mesh'), (-.600, 1.450, .580, '@steel2', None),
          (1.600, 2.500, .420, '@dgrey', None), (3.900, 4.950, .480, '@steel2', 'mesh')]
    if not head:
        eq = [(-b, -a, h, m, t) for a, b, h, m, t in eq[::-1]]
    for a, b, h, m, t in eq:
        L, yc = b - a, (a + b) / 2
        s = rbox(2.440, L, h + .035, .030, m, 1, skip='+z').move(0, yc, .940 - (h + .035) / 2)
        for g in (1, -1):
            if t:
                s += slab(rrect(0, 0, L * .72, h * .56, .02), .004, 0, 'M_kit', '@trim', uv=atlas.fit(t), step=46).at((g * 1.219, yc, .905 - h * .5), g * Y, Z)
            else:
                k = max(1, round(L / .75))
                for i in range(k):
                    yk = a + L * (i + .5) / k
                    s += slab(rrect(0, 0, L / k - .10, h - .12, .02), .010, 0, m, step=46).at((g * 1.219, yk, .905 - h * .5), g * Y, Z)
                    s += rbox(.020, .100, .022, 0, '@trim', 0, skip='-x' if g > 0 else '+x').move(g * 1.238, yk, .905 - h * .32)
        c.add(s)
    ts = -1 if not head else 1
    for g in (1, -1):
        c.add(lathe([(0, 0), (.090, .012), (.160, .070), (.160, 1.030), (.090, 1.088), (0, 1.100)], 12, '@steel2', crease=50).rot('x', -90).move(g * .960, ts * 3.200 - .550, .660))
        for y in (-.30, .30):
            c.add(rbox(.340, .040, .360, 0, '@dgrey', 0, skip='-z +z').move(g * .960, ts * 3.200 + y, .760))
        c.add(rbox(.070, 9.860, .070, 0, '@dgrey', 0).move(g * 1.120, 0, .915))

    # 车顶
    c.add(ac_unit(-3.300), ac_unit(3.300) if head else ac_unit(4.300))
    for y in ((0.,) if head else (1.200,)):
        c.add(rbox(.900, .900, .150, .050, '@white', 1, skip='-z').move(0, y, 3.680))
    if head:
        c.add(rbox(.420, .620, .100, .040, '@white', 1, skip='-z').move(0, -6.900, 3.680), tube([(.30, -7.450, 3.60), (.30, -7.420, 3.86), (.30, -7.330, 4.04)], [.018, .012, .006], 5, '@dgrey'))
        c.add(rbox(.900, .900, .150, .050, '@white', 1, skip='-z').move(0, 7.200, 3.680))
    else:
        c.add(pantograph().move(0, -6.900, 3.620))
        c.add(tube([(.45, -6.25, 3.80), (.62, -5.90, 3.74), (.62, -5.35, 3.68), (.62, -4.75, 3.70)], .022, 6, '@rubber'), rbox(.500, .640, .200, .040, '@white', 1, skip='-z').move(0, -5.500, 3.690))
        for g in (1, -1):
            c.add(rbox(.260, 3.600, .060, 0, '@dgrey', 0, skip='-z').move(g * .800, -7.000, 3.612))
        c.add(rbox(.900, .900, .150, .050, '@white', 1, skip='-z').move(0, 7.600, 3.680))

    # 车厢里：长椅、行李架、吊环、挂杆、灯带、吊挂广告
    xw = 1.362
    y0 = -7.460 if head else -9.670
    runs = [(-3.020, 5), (3.020, 5), (7.700, 7)] + ([(-6.560, 3)] if head else [(-7.700, 7)])
    for g in (1, -1):
        for yb, k in runs:
            if not head and g > 0 and yb < -7:      # 轮椅区：只留扶手和靠垫
                c.add(tube([(xw, -9.200, 1.880), (xw - .070, -9.180, 1.880), (xw - .070, -6.220, 1.880), (xw, -6.200, 1.880)], .017, 6, '%yellow', caps=False),
                      rbox(.040, 1.600, .420, .012, '%seatb', skip='+x').move(xw - .022, -7.700, 1.640))
                continue
            pl = '%orange' if yb > 7 and g < 0 else None
            c.add(long_bench(k, plain=pl).at((g * xw, yb, ZF), -g * Y, g * X, Z))
            L = k * .465
            for i in range(0, k, 2 if k > 3 else 1):
                c.sit((g * (xw - .33), yb - L / 2 + (i + .5) * .465, ZF + .450), 90 * g)
            for dx, dz in ((.10, 0), (.24, -.01), (.37, .0)):
                c.add(tube([(g * (xw - dx), yb - L / 2, ZF + 1.720 + dz), (g * (xw - dx), yb + L / 2, ZF + 1.720 + dz)], .013, 4, '%steel', caps=False))
            for y in np.linspace(yb - L / 2 + .03, yb + L / 2 - .03, 3 if k > 3 else 2):
                c.add(rbox(.400, .020, .030, 0, '%steel2', 0, skip='+x' if g > 0 else '-x').move(g * (xw - .200), y, ZF + 1.700))
            m = max(2, round(L / .58))
            c.add(straps(g * .720, list(np.linspace(yb - L / 2 + .20, yb + L / 2 - .20, m)), 2.930, '%green', '%steel', 3.20))
        # 中间两组对坐座椅
        for yb in (-.880, .880):
            for d in (1, -1):
                q = cross_seat() if g > 0 else cross_seat().mirror('x')
                c.add((q if d > 0 else q.mirror('y')).move(g * (xw - .470), yb + d * .660, ZF))
                for x in (.23, .67):
                    c.sit((g * (xw - x), yb + d * .430, ZF + .460), 0 if d > 0 else 180)
        c.add(straps(g * .420, list(np.linspace(-1.35, 1.35, 5)), 2.930, '%green', '%steel', 3.20))
        c.add(rbox(.150, 9.55 - y0 - .12, .030, 0, 'M_light', 0, skip='+z').move(g * .420, (9.55 + y0 + .12) / 2, 3.180))
    c.add(rbox(.260, 9.55 - y0 - .12, .036, 0, '%steel2', 0, skip='+z').move(0, (9.55 + y0 + .12) / 2, 3.180))
    for i, y in enumerate(np.arange(-3.9, 9.3, 1.95) if head else np.arange(-7.8, 8.0, 1.95)):
        nm = ('hang_a', 'hang_b', 'hang_c')
        for j, x in enumerate((-.330, .330)):
            for d in (1, -1):
                o = arr([x + d * .290, y + d * .0006, 2.783])
                c.add(panel(o, (-d * .580, 0, 0), (0, 0, .354), 'M_inside', (1, 1), atlas.decal(nm[(i + j + (d > 0)) % 3], o, -d * X, Z, .580, .354)))
            c.add(rbox(.590, .012, .070, 0, '%steel2', 0, skip='+z').move(x, y, 3.166))

    if head:
        # 驾驶室：隔墙、操纵台、司机座
        w3 = [rrect(-.900, 2.420, .620, .860, .06), rrect(0, 2.400, .440, .900, .06), rrect(.900, 2.420, .620, .860, .06)]
        c.fix(leaf(2.700, ZF + .002, 3.190, w3, base='%white', inner='@panel', t=.040, off=-.012).at((0, -7.460, 0), -X, Z, Y))
        for g in (1, -1):
            c.add(rbox(.010, .008, 2.000, 0, '%grey', 0, skip='-y').move(g * .340, -7.458, 2.110))
        c.add(rbox(.030, .050, .120, .006, '%steel2').move(-.270, -7.440, 2.060))
        c.add(dash(2.100, -8.640, 1.880, d=.560, h=.560, wheel_x=0, screen=False, hood=False), rbox(1.700, .360, .280, 0, '%dgrey', 0, skip='-z').move(0, -8.900, ZF + .130))
        q = rbox(1.500, .080, .230, .020, '@trim', 1).rot('x', -28)
        up = unit([0, -math.sin(math.radians(28)), math.cos(math.radians(28))])
        for x, nm, w_, h_ in ((-.500, 'screen', .270, .165), (.500, 'screen', .270, .165), (0, 'dials', .400, .170)):
            o = arr([x, 0, 0]) + np.cross(-X, up) * .0405
            q += slab(rrect(0, 0, w_, h_, .008), .002, 0, 'M_inside', '@trim', uv=atlas.fit(nm), step=46).at(o, -X, up)
        c.add(q.move(0, -8.890, 1.965))
        c.add(rbox(.140, .160, .050, .016, '@dgrey').move(.420, -8.740, 1.900), strut((.420, -8.740, 1.910), (.420, -8.700, 2.040), .012, 6, '@steel2'), rbox(.170, .036, .036, .012, '@red', 1).move(.420, -8.698, 2.050))
        c.add(slab(rrect(0, 0, .300, .105, 0), .004, .001, 'M_inside', '@trim', uv=atlas.fit('keys')).at((-.420, -8.760, 1.878), -X, -Y))
        c.add(seat(.540, '@seatd', '@dgrey', back=.640).move(.120, -8.150, 1.400), cyl(.070, .230, 8, '@steel2', caps='').move(.120, -8.150, ZF), cyl(.230, .030, 12, '@dgrey', caps='t').move(.120, -8.150, ZF))
        c.sit((.120, -7.900, 1.850), who='driver')
        # 裙板（排障器）、车钩盖、雨刷、乘务门扶手
        ss = np.unique(np.concatenate([np.linspace(0, sh.s1, 3), np.linspace(sh.s1, sh.s2, 8), [sh.s_at(-8.440, .95)]]))
        ss = ss[ss <= sh.s_at(-8.440, .95) + 1e-9]
        P0 = sh.P(np.column_stack([ss, np.zeros(len(ss))]))
        nn = unit(sh.N(np.column_stack([ss, np.full(len(ss), .2)])) * [1, 1, 0])

        def sk(d, z):
            p = P0 - nn * d
            p[0, 0] = 0
            p[:, 2] = z
            return p
        o_ = [sk(.012, .945), sk(.020, .800), sk(.050, .480), sk(.120, .290), sk(.140, .270)]
        i_ = [sk(.180, .270), sk(.090, .500), sk(.060, .945)]
        for m_ in (0, 1):
            s = loft(o_, '@steel2', closed=False, crease=40, flip=True) + loft([o_[-1], *i_], '@dgrey', closed=False, crease=40, flip=True)
            en = arr([q[-1] for q in o_] + [q[-1] for q in i_[:-1]] + [i_[-1][-1]])
            vv, tt = tri_poly(en[:, [0, 2]])
            y_ = float(en[:, 1].mean())
            E = np.column_stack([vv[:, 0], np.full(len(vv), y_), vv[:, 1]])[tt]
            s += Soup().add(E[:, ::-1], Y, '@dgrey')
            c.add(s if m_ == 0 else s.mirror('x'))
        c.add(rbox(.480, .420, .280, .070, '@trim', 2, skip='+y').move(0, -9.790, .700))
        c.add(wiper(sh, (.050, 1.885), (-.420, 2.360), (.420, .330)))
        for y in (-8.310, -7.550):
            c.both(pull(sh, 'side', (y, 1.250), (y, 2.450), h=.035, r=.011, mat='@steel'))
        c.lamps2((.80, -9.86, 1.58), '#FFF3D6', 22, 'head')
        c.lamps2((1.18, -9.55, 1.58), '#FF5A4E', 3, 'tail')
        c.lamp((0, -9.75, 3.02), '#FFC46A', 3, 'sign')
    for y in ((-4.5, 1.0, 6.5) if head else (-6.5, 0, 6.5)):
        c.lamp((0, y, 2.90), '#FFF4DC', 6.5, 'indoor')
    c.meta['paints'] = ['#9CC8EE', '#F6B9CD', '#8ED8B8', '#F9CF7C', '#BDB2EA']
    f = Far(c, wheels=False)

    def t(z):
        return (z - .930) / 2.267
    cols = f.cols(sh, 2, mid=False) if head else arr([0, sh.s1, sh.s2, sh.s3, sh.s4, sh.S])

    def face(i):            # 车头的深色面罩直接画在壳体的格子上
        return '@trim' if cols[i + 1] < sh.s2 + 1e-6 else '@white'
    f.shell(sh, [(0, t(1.275), '@white'), (t(1.275), t(1.345), '@green'), (t(1.345), t(1.800), 'M_paint'), *(((t(1.800), t(2.50), face), (t(2.50), 1, face)) if head else ((t(1.800), 1, '@white'),)),
                 (1, None, '@white')], cols, deck=roof, mat='@steel2', crown=True)
    for w in groups:
        f.tile(sh, 'side', [q[:2] for q in ribbon(w)], '@trim', .012)
        for a, b in w:
            f.tile(sh, 'side', pane(a, b), LIT, .024)
    for y, q in dws:
        f.tile(sh, 'side', q, '@steel2', .012)
        for u in (-.355, .355):
            f.tile(sh, 'side', [(y + u - .25, 1.90), (y + u + .25, 1.90), (y + u + .25, 2.93), (y + u - .25, 2.93)], LIT, .024)
        f.tile(sh, 'side', [q[0], q[1], (q[1][0], 1.80), (q[0][0], 1.80)], 'M_paint', .020)
    for k in ends:
        f.box(0, k * 9.88, 2.06, 1.18, .24, 2.20, '@rubber', '-y' if k > 0 else '+y')
    if head:
        for q in cabw:
            f.tile(sh, 'side', q, LIT, .024)
        for a, b in ((0, cols[1]), (cols[1], cols[2] - .10)):
            for z0, z1 in ((1.930, 2.500), (2.500, 2.870)):
                f.tile(sh, 'sz', [(a, z0), (b, z0), (b, z1), (a, z1)], LIT, .022)
        f.screen(sh, 'front', [(0, 2.915), (.560, 2.915), (.560, 3.125), (0, 3.125)], 'M_sign', .030, lambda g: atlas.decal('led_train', (-.560, 0, 2.915), X, Z, 1.120, .210, True))
        f.rect(sh, 'front', .80, 1.58, .40, .20, 'M_head', .022).rect(sh, 'front', 1.14, 1.58, .16, .16, 'M_tail', .022)
        P1, P2 = sk(.012, .945)[::2], sk(.120, .270)[::2]
        for g in (1, -1):
            f.quads(np.stack([P1, P2], 1) * [g, 1, 1], np.stack([nn[::2]] * 2, 1) * [g, 1, 1], '@steel2')
    for y in (-BY, BY):
        f.box(0, y, .52, 2.10, 2.70, .22, '@dgrey', '+z')
        for d in (-1.05, 1.05):
            for g in (1, -1):
                f.add(lathe([(AX, 0), (0, .01)], 6, '@grey').rot('y', 90 * g).move(g * 1.07, y + d, AX))
    k = 1 if head else -1
    for a, b, h, m in ((-4.950, -.780, .54, '@steel2'), (-.600, 2.500, .56, '@grey'), (2.650, 4.950, .46, '@steel2')):
        f.box(0, k * (a + b) / 2, .930 - h / 2, 2.44, b - a, h, m, '+z')
    for y in (-3.300, 3.300 if head else 4.300):
        f.box(0, y, 3.780, 1.80, 3.00, .40, '@white', '-z')
    if not head:
        for a, b, m in (((0, -6.40, 3.85), (0, -7.54, 4.34), .04), ((0, -7.54, 4.34), (0, -6.65, 4.83), .04), ((-.80, -6.65, 4.86), (.80, -6.65, 4.86), .05)):
            f.add(strut(a, b, m, 4, '@dgrey'))
    return c


def train_head():
    return coach('train_head', True)


def train_car():
    return coach('train_car', False)


CARS = dict(bus_city=bus_city, train_head=train_head, train_car=train_car)
