# -*- coding: utf-8 -*-
"""单厢车：面包车、冰淇淋车、送货小货车。"""
import math

import numpy as np

import atlas
from geo import (TAU, Region, Shell, Soup, arr, bar, circle, cyl, fillet, flow, groove, inset, lathe, lerp, pad, patch, pieces, rbox, rot,
                 rrect, slab, soften, strut, sweep, torus, tri_poly, tube, unit)
from far import GLASS, Far
from parts import (X, Y, Z, Car, arch, bench, cabin_inner, chassis, dash, deck, emblem, exhaust, glazing, handles, lamp_fit, lathe_dir, lens,
                   lower, numplate, on, on_side, onebox, panel, plates, pull, rib_uv, round_lamp, seam, seat, side_mirror, side_text, steering, tub,
                   wheel, wiper)


def bowl_uv(o, ux, uy, w, h):
    return rib_uv(o, ux, uy, w, h, 'bowl')


def car_van():
    """面包车：短鼻单厢、黑色浮顶窗带、对开滑门、车顶行李架。"""
    c = Car('car_van', (.22, 1.04, 1.93))
    W, R, yf, yr = .85, .315, -1.44, 1.34
    roofc = flow((-1.32, 1.838), (-.9, 1.898), (-.2, 1.930), (.8, 1.930), (1.6, 1.902), (2.1, 1.868))

    def roof(x, y):
        return roofc(y) - .050 * (np.abs(x) / .75) ** 2.4
    k0, k1, k2 = .105, .43, .53
    sh = Shell(W, -2.15, 2.15, .22, roof, 1.62, Rh=(.09, .075, .07), Rv=.075,
               dS=pieces([(0, .060), (k0, .014)], [(k0, .014), (.30, 0), (k1 + .03, .006)], [(k1 + .03, .006), (k2, .016), (1, .105)]),
               dF=pieces([(0, .070), (k0, .016)], [(k0, .016), (.27, 0), (k1, .050)], [(k1, .050), (.475, .150), (k2, .300)], [(k2, .300), (1, .840)]),
               dR=pieces([(0, .065), (k0, .016)], [(k0, .016), (.30, 0), (k2, .020)], [(k2, .020), (1, .155)]),
               rF=lambda t: .30 - .09 * t, rR=.17, bowF=.10, bowR=.035, tapF=.04, ytF=-1.0)
    H = sh.H
    sF, sR = sh.s_at(yf - .372, .36), sh.s_at(yr + .372, .36)
    dlo = [(-1.640, 1.075, .03), (1.975, 1.092, .05), (1.925, 1.715, .07), (-1.100, 1.715, .06)]
    panes = [[(-1.520, 1.108, .015), (-1.150, 1.109, .015), (-1.150, 1.575, .015)],
             [(-1.100, 1.109, .02), (-.165, 1.112, .02), (-.165, 1.683, .03), (-1.045, 1.683, .03), (-1.100, 1.620, .02)],
             [(-.060, 1.113, .02), (.900, 1.116, .02), (.900, 1.683, .03), (-.060, 1.683, .03)],
             [(1.005, 1.117, .02), (1.885, 1.121, .04), (1.845, 1.683, .05), (1.005, 1.683, .03)]]
    ws = [(-.745, 1.090, .06), (.745, 1.090, .06), (.655, 1.700, .07), (-.655, 1.700, .07)]
    rw = [(-.600, 1.130, .06), (.600, 1.130, .06), (.560, 1.690, .07), (-.560, 1.690, .07)]
    ta, tb = sh.s_at(2.035, .85), sh.sr(.660, .85)
    ha = sh.sf(.405, .70)
    hb = sh.s_at(-1.93, .70)

    def regs(g):
        side, front, rear, sz = sh.side, sh.front, sh.rear, sh.sz
        a1, a2 = arch(sh, yf, R, .365, .048, .012, '@trim'), arch(sh, yr, R, .365, .048, .012, '@trim')
        r = [a1[0], a2[0]]
        # 黑色护板一圈
        r.append(pad([(yf + .33, .13), (yr - .33, .13), (yr - .33, .375, .02), (yf + .33, .375, .02)], side, '@trim', .010, .008))
        r.append(patch([(-.2, .10), (sF + .25, .10), (sF + .25, .375), (-.2, .375)], sz, '@trim', .0))
        r.append(patch([(sR - .25, .10), (sh.S + .2, .10), (sh.S + .2, .375), (sR - .25, .375)], sz, '@trim', .0))
        r.append(pad([(-.2, .330, .02), (sF - .02, .330, .02), (sF - .02, .478, .03), (-.2, .478, .03)], sz, '@trim', .024, .016))
        r.append(pad([(sR + .02, .330, .02), (sh.S + .2, .330, .02), (sh.S + .2, .478, .03), (sR + .02, .478, .03)], sz, '@trim', .024, .016))
        r.append(pad(rrect(0, .400, .80, .084, .02), front, 'M_kit', -.026, .010, base=.024, uv=atlas.decal('mesh', (-.40, 0, .35), X, Z, .80, .10)))
        # 前脸：横贯黑条，圆灯组嵌在两头
        r.append(pad([(-.2, .628, .02), (ha, .628, .05), (ha + .04, .612, .05), (hb, .622, .06), (hb - .02, .796, .06), (ha + .04, .796, .06), (ha, .760, .05), (-.2, .760, .02)],
                     sz, '@trim', -.008, .008))
        x0 = sh.P(sz([(lerp(ha, hb, .34), .705)]))[0, 0]
        r.append(patch(circle(x0, .705, .067, 14), front, 'M_head', -.008, uv=bowl_uv((x0 * g - .067 * g, 0, .638), g * X, Z, .134, .134)))
        r.append(patch([(lerp(ha, hb, .70), .650), (lerp(ha, hb, .90), .652), (lerp(ha, hb, .885), .766), (lerp(ha, hb, .70), .766)], sz, 'M_turn', -.008))
        r.append(patch([(lerp(ha, hb, .10), .656), (lerp(ha, hb, .13), .656), (lerp(ha, hb, .13), .752), (lerp(ha, hb, .10), .752)], sz, 'M_head', -.008))
        v = k1 * H + .012
        r.append(groove(fillet([(-.05, v), (sh.s1 + .20, v, .16), (sh.s2 - .06, .512 * H)], False, 20), .0055, .012))
        # 窗带和玻璃
        r.append(patch(dlo, side, '@trim'))
        r.append(patch(inset(ws, -.030), front, '@trim'))
        r.append(patch(inset(rw, -.026), rear, '@trim'))
        r += [glazing(p, side, b=.15 + .2 * i) for i, p in enumerate(panes)]
        r += [glazing(ws, front), glazing(rw, rear)]
        # 竖尾灯、牌照框、尾门缝
        r.append(pad([(ta, .660, .03), (tb, .660, .03), (tb, 1.050, .04), (ta, 1.050, .04)], sz, '@trim', .006, .008))
        a, b = ta + .018, tb - .018
        for z0, z1, m in ((.860, 1.028, 'M_tail'), (.768, .848, 'M_turn'), (.682, .756, 'M_head')):
            r.append(patch([(a, z0), (b, z0), (b, z1), (a, z1)], sz, m, .006, uv=rib_uv((g * .86, 0, .86), -g * X, Z, .22, .17) if m == 'M_tail' else None))
        r.append(pad(rrect(0, .800, .52, .180, .03), rear, 'M_paint', -.013, .011))
        r.append(groove(rear(fillet([(-.05, 1.795), (.640, 1.795, .05), (.640, .500, .04), (-.05, .500)], False, 45)), .0055, .012))
        # 前门、滑门、滑轨
        r.append(seam(sh, [(-1.160, 1.075), (-1.140, .80, .10), (-1.030, .55, .10), (-1.000, .400, .05), (-.118, .400, .04), (-.118, 1.790, .05), (-.960, 1.790, .08), (-1.110, 1.560)]))
        r.append(seam(sh, [(-.108, .400), (.850, .400, .06), (.930, .60, .10), (.952, .78, .10), (.952, 1.790, .05), (-.108, 1.790)]))
        r.append(pad(rrect(1.420, .985, .900, .030, .008), side, '@gap', -.010, .006))
        for y, m in ((-.235, 'M_paint'), (.035, 'M_paint')):
            r.append(pad(rrect(y, .905, .175, .056, .028), side, m, -.013, .010, step=46))
        if g > 0:
            r.append(groove(side(fillet(rrect(1.660, .800, .150, .150, .03), True, 45)), .0045, .010, closed=True))
        return r + [a1[1], a2[1]]
    holes = [sh.side(fillet(p, True, 30)) for p in panes] + [sh.front(fillet(ws, True, 30)), sh.rear(fillet(rw, True, 30))]
    onebox(c, sh, roof, regs, lambda g: holes, .515 * H, .36, xin=.50, gy=np.arange(-1.0, 2.0, .5), vlines=[k0 * H, k1 * H, k2 * H], creases=[k0 * H, k1 * H, k2 * H],
           roofregs=lambda g: [groove(arr([(.560, -1.15), (.585, -.3), (.580, 1.90)]), .006, .010)])
    chassis(c, sh, .50)

    p, _ = on(sh, 0, .694)
    c.add(emblem('b_van', .044).at(p + arr([0, .008, 0]), X, unit([0, .06, 1])))
    plates(c, sh, 'p_van', .400, .800, front=.016, rear=-.009)
    for x in (.17,):
        p, _ = on(sh, x, .694)
        c.both(rbox(.20, .010, .014, .003, '@steel').move(.245, p[1] + .006, .694))
    p, _ = on(sh, 0, .905, rear=True)
    c.add(rbox(.30, .030, .024, .007, '@steel').move(0, p[1] + .006, .906))
    c.both(lens(sh, 'rear', rrect(.52, .404, .14, .034, 0), 'M_tail', .022, .008, .002))
    handles(c, sh, (-.235, .035), .905, '@trim', .150)
    c.both(side_mirror('M_paint', .155, .205, .090, arm=.075, r=.034).move(.800, -1.265, 1.130))
    for a, b in (((.10, 1.060), (.42, 1.270)), ((-.52, 1.060), (-.20, 1.270))):
        c.add(wiper(sh, a, b, (.36, .28)))
    c.add(wiper(sh, (0, 1.105), (.20, 1.24), (.17, .17), rear=True))
    c.add(rbox(.30, .020, .020, .005, 'M_tail').move(0, float(on(sh, 0, 1.755, rear=True)[0][1]) + .004, 1.755))
    # 行李架
    def zr(x, y):
        return float(roof(arr([x]), arr([y]))[0])
    for g in (1, -1):
        ys = (-.85, .05, .95, 1.80)
        c.add(tube([(g * .640, ys[0] - .06, zr(.64, ys[0]) + .004), *[(g * .640, y, zr(.64, y) + .062) for y in ys], (g * .640, ys[-1] + .06, zr(.64, ys[-1]) + .004)],
                   .016, 6, '@steel2', caps=False))
        for y in ys[1:3]:
            c.add(rbox(.030, .070, .064, .006, '@trim', 1, skip='-z').move(g * .640, y, zr(.64, y) + .030))
    for y in (-.40, .50, 1.38):
        c.add(rbox(1.28, .050, .022, .006, '@steel2', skip='-x +x').move(0, y, zr(.64, y) + .068))
    c.add(exhaust(.024, .14).move(-.50, 2.03, .255))
    c.add(dash(1.56, -1.110, 1.050, d=.56, h=.36, wheel_x=.37, wheel_dy=.150, tilt=34))
    c.both(seat(.52, back=.66, drop=.04).move(.37, -.800, .40))
    for x in (.33, -.33):
        c.add(seat(.56, back=.62).move(x, .120, .36))
    c.add(bench(1.36, back=.56).move(0, 1.250, .36))
    c.wheels(wheel(R, .195, 'steel', rim='@rim', acc='@rimd', ratio=.66, nt=26), yf, yr, .722, zc=R)
    c.lamps2((.56, -2.08, .705), '#FFF3D6', 10, 'head')
    c.lamps2((.74, 2.10, .92), '#FF5A4E', 2.2, 'tail')
    c.sit((.37, -.56, .67), who='driver')
    c.sit((-.37, -.56, .67))
    c.sit((.33, .36, .63))
    c.sit((-.33, .36, .63))
    c.meta['paints'] = ['#A9D8D3', '#F4F2EA', '#F7C978', '#F2A7B6', '#8FB9EA', '#B7C98A']
    f = Far(c, xw=W)
    f.shell(sh, [(0, k0, '@trim'), (k0, k1, 'M_paint'), (k1, k2, 'M_paint'), (k2, 1, 'M_paint'), (1, None, 'M_paint')], deck=roof).glass(sh, panes, ws, rw)
    f.screen(sh, 'front', [(0, .63), (.76, .63), (.74, .79), (0, .77)], '@trim').tile(sh, 'front', circle(.560, .705, .072, 6), 'M_head', .022)
    f.screen(sh, 'front', [(0, .33), (.76, .33), (.76, .47), (0, .47)], '@trim', .024).rect(sh, 'rear', .745, .860, .13, .34, 'M_tail')
    f.box(.880, -1.265, 1.130, .155, .09, .205, 'M_paint', both=True)
    return c


def waffle(P, N=None):
    """华夫筒：绕一圈来回铺两遍。"""
    u0, v0, u1, v1 = atlas.rect('waffle')
    a = np.arctan2(P[..., 1], P[..., 0])
    # 同一个三角里不要跨过接缝
    d = a - a[..., :1]
    a = a - np.round(d / TAU) * TAU
    t = np.abs(((a / math.pi) + 100) % 2 - 1)
    return np.stack([u0 + (u1 - u0) * t, v0 + (v1 - v0) * np.clip((P[..., 2] % 10) / .70, 0, 1)], -1)


def soft_serve(s=1.0, cream='@pink', cream2='@cream'):
    """巨型甜筒：原点在筒尖。总高约 1.25 米。"""
    o = lathe([(.045, 0), (.083, .12), (.197, .48), (.235, .60)], 16, 'M_kit', crease=80)
    o.project(waffle, 'M_kit')
    o += lathe([(.224, .580), (.268, .600), (.275, .665), (.250, .685)], 16, '@waffle', crease=60)
    prof, z = [(.245, .670)], .665
    r = .290
    for i in range(4):
        h = .155 - .018 * i
        for a in (-50, -5, 45):
            prof.append((r - .055 + .055 * math.cos(math.radians(a)), z + h * .55 + h * .5 * math.sin(math.radians(a))))
        z += h * .80
        r -= .068
    prof += [(.030, z + .075), (0, z + .125)]
    q = lathe(prof, 18, cream, crease=75)
    # 螺旋：每一圈随角度抬高
    for c in q.c:
        p = c[0]
        th = np.arctan2(p[..., 1], p[..., 0])
        rr = np.hypot(p[..., 0], p[..., 1])
        p[..., 2] += np.where(p[..., 2] > .69, (th / TAU) * .030 * np.clip(rr / .2, 0, 1), 0)
    o += q
    o += cyl(.026, .34, 8, '@choco', .004, caps='t').rot('x', -28).rot('z', 40).move(.075, .06, .98)
    o += lathe([(0, -.045), (.036, -.028), (.046, .0), (.036, .028), (0, .045)], 10, '@red', crease=80).move(-.075, -.085, 1.062)
    return o.scale(s) if s != 1 else o


def car_ice():
    """冰淇淋车：粉车身、右侧售货窗和条纹雨棚、车顶巨型甜筒。"""
    c = Car('car_ice', (.24, 1.04, 2.11))
    W, R, yf, yr = .875, .300, -1.38, 1.26
    roofc = flow((-1.62, 2.020), (-1.25, 2.080), (-.2, 2.110), (1.2, 2.108), (2.1, 2.080))

    def roof(x, y):
        return roofc(y) - .045 * (np.abs(x) / .8) ** 2.4
    k0, k1, k2 = .085, .400, .465
    sh = Shell(W, -2.10, 2.10, .24, roof, 1.78, Rh=(.10, .090, .090), Rv=.090,
               dS=pieces([(0, .050), (k0, .012)], [(k0, .012), (.25, 0), (k1, .0)], [(k1, .0), (1, .040)]),
               dF=pieces([(0, .060), (k0, .014)], [(k0, .014), (.24, 0), (k1, .040)], [(k1, .040), (.430, .090), (k2, .165)], [(k2, .165), (1, .500)]),
               dR=pieces([(0, .055), (k0, .014)], [(k0, .014), (.25, 0), (k1, .004)], [(k1, .004), (1, .050)]),
               rF=lambda t: .34 - .08 * t, rR=.20, bowF=.12, bowR=.035, tapF=.05, ytF=-1.0)
    H = sh.H
    sF, sR = sh.s_at(yf - .355, .36), sh.s_at(yr + .355, .36)
    door = [(-1.235, 1.115, .02), (-.560, 1.118, .02), (-.560, 1.760, .04), (-1.105, 1.760, .06), (-1.235, 1.560, .04)]
    hatch = [(-.360, 1.060, .02), (1.240, 1.060, .02), (1.240, 1.780, .05), (-.360, 1.780, .05)]
    ws = [(-.690, 1.105, .08), (.690, 1.105, .08), (.640, 1.850, .10), (-.640, 1.850, .10)]
    rw = [(-.330, 1.260, .06), (.330, 1.260, .06), (.330, 1.760, .06), (-.330, 1.760, .06)]
    zc = 1.000                      # 粉色和奶油色的分界

    def regs(g):
        side, front, rear, sz = sh.side, sh.front, sh.rear, sh.sz
        a1, a2 = arch(sh, yf, R, .348, .040, .014, '@cream'), arch(sh, yr, R, .348, .040, .014, '@cream')
        r = [patch([(-.2, zc), (sh.S + .2, zc), (sh.S + .2, 2.4), (-.2, 2.4)], lambda q: np.minimum(sz(q), [9, sh.V + .05]), '@cream')]
        r += [a1[0], a2[0]]
        r.append(pad([(-.2, zc - .016, .004), (sh.S + .2, zc - .016, .004), (sh.S + .2, zc + .016, .004), (-.2, zc + .016, .004)], sz, '@pinkd', .009, .007))
        r.append(pad([(yf + .30, .15), (yr - .30, .15), (yr - .30, .330, .02), (yf + .30, .330, .02)], side, '@trim', .007, .006))
        r.append(patch([(-.2, .10), (sF + .25, .10), (sF + .25, .335), (-.2, .335)], sz, '@trim'))
        r.append(patch([(sR - .25, .10), (sh.S + .2, .10), (sh.S + .2, .335), (sR - .25, .335)], sz, '@trim'))
        r.append(pad([(-.2, .350, .03), (sF - .02, .350, .03), (sF - .03, .500, .04), (-.2, .500, .04)], sz, '@cream', .030, .020))
        r.append(pad([(sR + .02, .350, .03), (sh.S + .2, .350, .03), (sh.S + .2, .500, .04), (sR + .03, .500, .04)], sz, '@cream', .030, .020))
        # 笑脸格栅
        r.append(pad([(-.36, .640, .05), (.36, .640, .05), (.44, .765, .05), (-.44, .765, .05)], front, 'M_kit', -.022, .012,
                     uv=atlas.decal('grille', (-.40, 0, .62), X, Z, .80, .16)))
        # 风挡、车门
        r.append(patch(inset(ws, -.030), front, '@trim'))
        r.append(glazing(ws, front, ret=.036))
        r.append(patch(inset(door, -.024), side, '@trim'))
        r.append(glazing(door, side, b=.3))
        r.append(seam(sh, [(-1.290, 1.200), (-1.270, .90, .10), (-1.040, .66, .16), (-.990, .400, .06), (-.505, .400, .05), (-.505, 1.835, .06), (-1.080, 1.835, .08), (-1.290, 1.570, .06),
                           (-1.290, 1.200)]))
        r.append(pad(rrect(-.620, .900, .165, .054, .026), side, 'M_paint', -.012, .009))
        if g > 0:
            q = [(-.405, 1.040, .05), (1.485, 1.040, .05), (1.485, 1.914, .05), (-.405, 1.914, .05)]
            r.append(pad(inset(q, -.016), side, '@pinkd', .006, .005))
            r.append(patch(q, side, 'M_kit', .006, uv=side_text('ice_side', g, -.405, 1.485, 1.040, 1.914)))
        else:
            r.append(pad(inset(hatch, -.045), side, '@steel', .010, .008))
            r.append(Region(side(fillet(hatch, True, 30)), None, ret=.050, ret_mat='@steel2'))
        # 后门、尾灯座、牌照
        r.append(patch(inset(rw, -.024), rear, '@trim'))
        r.append(glazing(rw, rear))
        r.append(groove(rear(fillet([(-.05, 1.900), (.470, 1.900, .06), (.470, .540, .05), (-.05, .540)], False, 30)), .0055, .012))
        r.append(pad(rrect(0, .720, .50, .170, .03), rear, 'M_paint', -.012, .010))
        return r + [a1[1], a2[1]]
    holes = [sh.front(fillet(ws, True, 30)), sh.side(fillet(door, True, 30)), sh.rear(fillet(rw, True, 30))]
    hh = sh.side(fillet(hatch, True, 30))
    onebox(c, sh, roof, regs, lambda g: holes + ([hh] if g < 0 else []), .455 * H, .40, xin=.53, roofbase='@cream', gy=np.arange(-1.3, 2.0, .6),
           vlines=[k0 * H, k1 * H, k2 * H], creases=[k0 * H, k1 * H, k2 * H], inner='@cream', wall='@cream', floor='@floor')
    chassis(c, sh, .53)

    # 车灯
    p, _, _, n = sh.frame(sh.front([(.600, .700)]))
    d = unit(n * .5 + arr([0, -1, 0]) * .5)
    c.both(lathe_dir(round_lamp(.105, depth=.11, dome=.028), p - d * .006, d))
    p, _, _, n = sh.frame(sh.front([(.640, .555)]))
    c.both(lathe_dir(round_lamp(.036, 'M_turn', '@steel', 12, .010, .05, .008), p, unit(n + arr([0, -1, 0]))))
    for z, r, m in ((.800, .056, 'M_tail'), (.672, .048, 'M_turn'), (.566, .034, 'M_head')):
        p, _, _, n = sh.frame(sh.rear([(.640, z)]))
        c.both(lathe_dir(round_lamp(r, m, '@steel', 11, .014, .05, .010), p, n))
    plates(c, sh, 'p_ice', .425, .720, front=.034, rear=-.008)
    handles(c, sh, (-.620,), .900, '@steel', .140)
    c.add(pull(sh, 'rear', (.410, 1.00), (.410, 1.22)))
    c.both(side_mirror('@cream', .150, .200, .085, arm=.080, r=.034).move(.800, -1.350, 1.200))
    for a, b in (((.08, 1.078), (.40, 1.300)), ((-.50, 1.078), (-.18, 1.300))):
        c.add(wiper(sh, a, b, (.34, .27)))
    q = lens(sh, 'rear', rrect(0, 1.066, .78, .312, .02), 'M_kit', .008, .008, 0, '@pinkd', uv=atlas.fit('ice_back'))
    c.add(q)
    # 售货窗：台面、雨棚、灯、里面的冰柜和机器
    x = -W - .004
    c.add(rbox(.300, 1.640, .034, .010, '@wood').move(x - .130, .440, 1.040))
    for y in (-.20, 1.08):
        c.add(tube([(x + .02, y, .880), (x - .20, y, 1.022)], .010, 6, '@steel', caps=False))
    s = Soup()
    y0, y1, k = -.440, 1.320, 8
    pr = [(-W + .030, 1.905), (-1.120, 1.880), (-1.320, 1.815), (-1.470, 1.730)]
    uv = atlas.decal('awning', (0, y1, 0), -Y, Z, y1 - y0, 1.)
    for (xa, za), (xb, zb) in zip(pr, pr[1:]):
        n = unit([-(za - zb), 0, (xa - xb)])
        Q = arr([[(xa, y0, za), (xa, y1, za), (xb, y1, zb), (xb, y0, zb)]])
        if np.cross(Q[0, 1] - Q[0, 0], Q[0, 3] - Q[0, 0]) @ n < 0:
            Q = Q[:, ::-1]
        s.quads(Q, n, 'M_kit')
        s.quads(Q[:, ::-1] - n * .001, -n, 'M_kit')
    s.project(uv, 'M_kit')
    for i in range(k):               # 前沿的半圆垂边，一格一色
        a, b = y0 + (y1 - y0) * i / k, y0 + (y1 - y0) * (i + 1) / k
        t = np.linspace(math.pi, TAU, 6)
        pts = arr([((a + b) / 2 + (b - a) / 2 * math.cos(u), .085 * math.sin(u) - .030) for u in t])
        pts = np.vstack([[[a, 0]], pts, [[b, 0]]])
        T = [(0, j, j + 1) for j in range(1, len(pts) - 1)]
        P = np.column_stack([np.full(len(pts), -1.470), pts[:, 0], 1.730 + pts[:, 1]])
        m = '@white' if (k - 1 - i) % 2 == 0 else '@pinkd'
        s.add(P[arr(T).astype(int)][:, ::-1], -X, m)
        s.add(P[arr(T).astype(int)] + [.001, 0, 0], X, m)
    for y in (y0, y1):
        side_ = [(xa, y, za) for xa, za in pr] + [(-W + .030, y, 1.735)]
        g = -1 if y == y0 else 1
        T = [[side_[-1], side_[j], side_[j + 1]] for j in range(3)]
        T = arr(T)
        nn = np.cross(T[0, 1] - T[0, 0], T[0, 2] - T[0, 0])
        T = T if nn[1] * g > 0 else T[:, ::-1]
        s.add(T, g * Y, '@white').add(T[:, ::-1] - [0, g * .001, 0], -g * Y, '@white')
    c.add(s)
    for y in (y0 + .03, y1 - .03):
        c.add(strut((-W + .02, y, 1.560), (-1.452, y, 1.722), .009, 6, '@steel', caps=False))
    c.add(rbox(.050, 1.40, .030, .008, 'M_light').move(-.780, .440, 1.830))
    # 冰柜：六格口味
    c.add(rbox(.430, 1.560, .560, .012, '@steel', 1, skip='-z').move(-.590, .440, .700))
    s = rbox(.430, 1.560, .120, .012, '@steel', 1, skip='-z')
    for i, m in enumerate(('@cream', '@pink', '@sky', '@mint', '@choco', '@lemon')):
        s += rbox(.310, .196, .040, .014, m, 1, skip='-z').move(0, -.580 + i * .232, .066)
    c.add(s.scale(1, .987, 1).rot('y', -16).move(-.590, .440, 1.040))
    # 对面墙上的搁板和糖浆瓶
    for z in (1.330, 1.600):
        c.add(rbox(.170, 1.400, .022, .004, '@wood', 1, skip='+x').move(.735, .480, z))
    for i, (y, z, m) in enumerate(((-.10, 1.341, '@red'), (.02, 1.341, '@lemon'), (.14, 1.341, '@mint'), (.62, 1.341, '@choco'), (.74, 1.341, '@pinkd'),
                                   (.05, 1.611, '@sky'), (.17, 1.611, '@lav'), (.50, 1.611, '@orange'), (.95, 1.611, '@green'))):
        c.add(lathe([(.036, 0), (.036, .105), (.014, .140), (.014, .165), (0, .165)], 7, m, crease=30).move(.740, y, z))
    c.add(rbox(.420, .420, .520, .020, '@white', 1, skip='-z').move(-.050, .780, 1.260), rbox(.440, .900, .600, .012, '@pink', 1, skip='-z').move(-.050, .640, .700))
    for y in (.690, .870):
        c.add(cyl(.020, .10, 8, '@steel2', caps='b').move(-.290, y, 1.270), rbox(.050, .022, .100, .005, '@trim').move(-.285, y, 1.410))
    for i in range(3):
        c.add(lathe([(.030, 0), (.044, .110), (.0, .110)], 8, ['@waffle', '@pinkd', '@sky'][i], crease=20).move(-.060, .300 + i * .105, 1.000))
    c.add(slab(rrect(0, 0, .340, .465, .012), .016, .004, 'M_kit', '@wood2', uv=atlas.fit('menu'), step=46).at((-W + .010, 1.560, 1.420), -Y, Z))
    # 车顶：招牌和甜筒
    for g in (1, -1):
        b = rbox(.040, 1.300, .360, .010, '@pinkd', 1).move(0, 0, .215)
        for k_ in (1, -1):
            b += slab(rrect(0, 0, 1.250, .352, .02), .004, 0, 'M_sign', '@white', uv=atlas.fit('ice', True), step=46).at((k_ * .0195, 0, .215), k_ * Y, Z)
        for y in (-.45, .45):
            b += rbox(.030, .040, .080, 0, '@steel2', 0, skip='-z +z').move(0, y, .010)
        c.add(b.move(g * .640, .440, 2.060))
    c.add(cyl(.200, .100, 16, '@pinkd', .015, caps='t', r2=.165).move(0, .440, 2.095))
    c.add(soft_serve().rot('x', 5).move(0, .440, 2.060))
    p = rbox(.10, .13, .035, .008, '@trim').move(0, 0, .02) + lathe([(0, 0), (.026, 0), (.030, .06), (.085, .15), (.080, .15), (.022, .05), (0, .05)], 11, '@steel', crease=30).rot('x', 90).move(0, -.02, .085)
    c.add(p.move(.36, -1.12, 2.055))
    c.add(dash(1.69, -1.200, 1.090, d=.44, h=.36, wheel_x=.38, wheel_dy=.150, tilt=36))
    c.both(seat(.50, '@pink', '@pinkd', back=.60, tilt=6, cushion=.42, drop=.05).move(.38, -.990, .44))
    c.add(rbox(1.62, .030, .900, 0, '@cream', 0).move(0, -.420, .850))
    c.wheels(wheel(R, .175, 'cap', band='@cream', ratio=.66), yf, yr, .750, zc=R)
    c.lamps2((.60, -2.06, .70), '#FFF3D6', 9, 'head')
    c.lamps2((.64, 2.08, .80), '#FF5A4E', 2, 'tail')
    c.lamp((-1.05, .44, 1.80), '#FFE9C4', 5, 'shop')
    c.lamp((0, .44, 2.45), '#FFD9E4', 4, 'sign')
    c.sit((.38, -.76, .71), who='driver')
    c.meta['stands'] = [dict(pos=c.unity((-.34, .44, .40)), yaw=90, who='vendor'), dict(pos=c.unity((-1.75, .44, 0)), yaw=-90, who='customer')]
    c.meta['paints'] = ['#F7B9CC', '#A9DDC6', '#9CC8EE', '#FBDD8E', '#CDBEF1']
    f = Far(c, xw=W)
    f.shell(sh, [(0, k0, '@trim'), (k0, k1, 'M_paint'), (k1, k2, 'M_paint'), (k2, 1, '@cream'), (1, None, '@cream')], deck=roof).glass(sh, [door], ws, rw)
    f.tile(sh, 'side', [(-.405, 1.040), (1.485, 1.040), (1.485, 1.914), (-.405, 1.914)], 'M_kit', uv=lambda g: side_text('ice_side', g, -.405, 1.485, 1.040, 1.914), sides=(1,))
    f.tile(sh, 'side', hatch, '%glassf', sides=(-1,))
    for w in ('front', 'rear'):
        f.screen(sh, w, [(0, .35), (.72, .35), (.72, .50), (0, .50)], '@cream', .03)
    f.tile(sh, 'front', circle(.600, .700, .105, 6), 'M_head').rect(sh, 'rear', .640, .740, .11, .26, 'M_tail').box(.880, -1.350, 1.200, .15, .085, .20, '@cream', both=True)
    f.tri([[(-W, -.440, 1.905), (-1.470, -.440, 1.700), (-1.470, 1.320, 1.700)], [(-W, -.440, 1.905), (-1.470, 1.320, 1.700), (-W, 1.320, 1.905)]], unit([-.33, 0, 1]), 'M_kit',
          atlas.decal('awning', (0, y1, 0), -Y, Z, y1 - y0, 1.))
    f.tri([[(-W, -.440, 1.895), (-1.470, -.440, 1.690), (-1.470, 1.320, 1.690)], [(-W, -.440, 1.895), (-1.470, 1.320, 1.690), (-W, 1.320, 1.895)]], unit([.33, 0, -1]), '@cream')
    for g in (1, -1):
        f.box(g * .640, .440, 2.275, .040, 1.300, .360, '@pinkd', '-z')
        f.add(slab(rrect(0, 0, 1.250, .352, 0), .002, 0, 'M_sign', uv=atlas.fit('ice', True)).at((g * .672, .440, 2.275), g * Y, Z))
    f.add(lathe([(.090, .060), (.270, .680)], 7, '@waffle', crease=60).move(0, .440, 2.06), lathe([(.265, .680), (.315, .800), (.215, 1.010), (.120, 1.170), (0, 1.300)], 7, '@pink', crease=70).move(0, .440, 2.06))
    return c


def truck_small():
    """送货小货车：平头驾驶室加导流罩，厢体两侧和后门是「潜川物流」。"""
    c = Car('truck_small', (.46, 1.10, 2.80))
    W, R, yf, yr = .85, .340, -1.70, 1.42
    roofc = flow((-2.26, 1.975), (-2.0, 2.030), (-1.5, 2.052), (-.92, 2.045))

    def roof(x, y):
        return roofc(y) - .040 * (np.abs(x) / .75) ** 2.4
    k0, k1 = .050, .420
    sh = Shell(W, -2.44, -.92, .46, roof, 1.48, Rh=(.10, .080, .030), Rv=.080,
               dS=pieces([(0, .022), (k0, .004)], [(k0, .004), (.25, 0), (k1, .003)], [(k1, .003), (1, .060)]),
               dF=pieces([(0, .040), (k0, .008)], [(k0, .008), (.22, 0), (k1, .014)], [(k1, .014), (1, .235)]),
               dR=0., rF=lambda t: .24 - .04 * t, rR=.085, bowF=.085, tapF=.02, ytF=-1.7)
    H = sh.H
    ws = [(-.700, 1.135, .06), (.700, 1.135, .06), (.660, 1.815, .08), (-.660, 1.815, .08)]
    win = [(-2.040, 1.150, .02), (-1.085, 1.150, .03), (-1.085, 1.755, .05), (-1.900, 1.755, .05), (-2.040, 1.430, .04)]
    rw = [(-.420, 1.300, .05), (.420, 1.300, .05), (.420, 1.720, .05), (-.420, 1.720, .05)]
    ha, hb = sh.sf(.470, .86), sh.s_at(-2.170, .86)

    def regs(g):
        side, front, rear, sz = sh.side, sh.front, sh.rear, sh.sz
        a1 = arch(sh, yf, R, .400, .036, .014, '@trim')
        r = [a1[0]]
        # 白色保险杠、黑色下唇
        sE = sh.s_at(yf - .425, .55)
        r.append(pad([(-.2, .505, .02), (sE, .505, .02), (sE, .715, .03), (-.2, .715, .03)], sz, '@cream', .030, .018))
        r.append(patch([(-.2, .40), (sE, .40), (sE, .487), (-.2, .487)], sz, '@trim'))
        r.append(pad(rrect(0, .560, .62, .070, .02), front, '@trim', -.020, .009, base=.030))
        # 横贯面罩：格栅、车灯、角灯
        r.append(pad([(-.2, .775, .02), (hb, .775, .03), (hb, .935, .04), (-.2, .935, .02)], sz, '@trim', -.008, .008))
        r.append(patch(rrect(0, .855, .74, .110, .01), front, 'M_kit', -.008, uv=atlas.decal('grille', (-.37, 0, .80), X, Z, .74, .11)))
        for u0, u1, m in ((.04, .46, 'M_head'), (.50, .70, 'M_head'), (.75, .97, 'M_turn')):
            a, b = lerp(ha, hb, u0), lerp(ha, hb, u1)
            p0, p1 = sh.P(sz([(a, .8), (b, .8)]))[:, 0]
            r.append(patch([(a, .797), (b, .797), (b, .914), (a, .914)], sz, m, -.008,
                           uv=bowl_uv((g * p0, 0, .797), g * X, Z, abs(p1 - p0) + .01, .117) if u0 == .04 else None))
        # 玻璃、车门
        r.append(patch(inset(ws, -.028), front, '@trim'))
        r.append(glazing(ws, front, ret=.036))
        r.append(patch(inset(win, -.024), side, '@trim'))
        r.append(glazing(win, side, b=.3))
        r.append(patch(inset(rw, -.020), rear, '@trim'))
        r.append(glazing(rw, rear, b=.6))
        r.append(seam(sh, [(-2.105, 1.250), (-2.100, .800, .07), (-1.015, .800, .05), (-1.015, 1.850, .06), (-1.950, 1.850, .08), (-2.105, 1.480, .05), (-2.105, 1.250)]))
        r.append(pad(rrect(-1.150, .985, .160, .052, .02), side, 'M_paint', -.012, .009, step=46))
        r.append(patch([(-2.02, .900), (-1.30, .900), (-1.30, .925), (-2.02, .925)], side, '@white'))
        return r + [a1[1]]
    holes = [sh.front(fillet(ws, True, 30)), sh.side(fillet(win, True, 30)), sh.rear(fillet(rw, True, 30))]
    onebox(c, sh, roof, regs, lambda g: holes, .455 * H, .80, gy=[-1.9, -1.4], vlines=[k0 * H, k1 * H], creases=[k0 * H, k1 * H])
    chassis(c, sh, .51)

    p, _ = on(sh, 0, .855)
    c.add(emblem('b_van', .046).at(p - Y * .002, X, Z))
    plates(c, sh, 'p_truck', .560, None, front=.031)
    handles(c, sh, (-1.150,), .985, '@trim', .135)
    for a, b in (((.10, 1.105), (.42, 1.330)), ((-.50, 1.105), (-.18, 1.330))):
        c.add(wiper(sh, a, b, (.36, .28)))
    # 高脚后视镜、上车扶手、踏板
    m = rbox(.185, .090, .330, .034, '@trim', 2) + slab(rrect(0, 0, .155, .300, .02), .003, 0, '@mirror', '@trim', step=46).at((0, .0445, 0), -X, Z)
    m = m.move(1.030, -2.200, 1.420) + tube([(.815, -2.130, 1.640), (.960, -2.190, 1.660), (1.030, -2.200, 1.580)], .013, 6, '@trim', caps=False)
    c.both(m + tube([(.835, -2.150, 1.180), (.970, -2.190, 1.165), (1.030, -2.200, 1.260)], .013, 6, '@trim', caps=False))

    # 导流罩
    d = rbox(1.400, .860, .640, .110, 'M_paint', 3, skip='-z +y')
    for q in d.c:
        p = q[0]
        t = np.clip(p[..., 1] / .86 + .5, 0, 1)
        f = .10 + .90 * np.sin(np.clip(t * 1.02, 0, 1) * math.pi / 2) ** 1.15
        p[..., 2] = (p[..., 2] + .32) * f
        p[..., 0] *= 1 - .16 * (1 - t) - .05 * np.clip(p[..., 2] / .64, 0, 1)
        q[1] = soften(p, 60)
    d = d.move(0, -1.345, 2.000)
    c.add(d)
    q = np.concatenate([x[0].reshape(-1, 3) for x in d.c])      # 背板：按罩口的轮廓封上
    q = q[q[:, 1] > q[:, 1].max() - 1e-4]
    q = q[np.unique(np.round(q[:, [0, 2]], 5), axis=0, return_index=True)[1]]
    q = q[np.argsort(np.arctan2(q[:, 2] - q[:, 2].mean(), q[:, 0]))]
    vv, tt = tri_poly(q[:, [0, 2]])
    c.add(Soup().add(np.column_stack([vv[:, 0], np.full(len(vv), q[0, 1]), vv[:, 1]])[tt][:, ::-1], Y, '@trim'))

    # 厢体：铝合金包边 + 内凹面板
    x0, y0, y1, z0, z1 = .925, -.740, 2.420, .860, 2.780
    e = .050
    c.add(panel((-x0 + .012, y0 + .012, z0 + .012), (2 * x0 - .024, 0, 0), (0, 0, z1 - z0 - .024), '@cargo', (4, 4)),
          panel((-x0 + .012, y0 + .012, z1 - .012), (2 * x0 - .024, 0, 0), (0, y1 - y0 - .024, 0), '@cargo', (3, 4)),
          panel((x0 - .012, y0 + .012, z0 + .012), (-2 * x0 + .024, 0, 0), (0, y1 - y0 - .024, 0), '@dgrey', (1, 2)))
    for g in (1, -1):
        L, h = y1 - y0 - 2 * e, z1 - z0 - 2 * e
        yc, zc = (y0 + y1) / 2, (z0 + z1) / 2
        q = slab([(-L / 2 - .01, -h / 2 - .01), (L / 2 + .01, -h / 2 - .01), (L / 2 + .01, h / 2 + .01), (-L / 2 - .01, h / 2 + .01)], .001, 0, 'M_kit', '@cargo',
                 uv=lambda q, L=L, h=h: atlas.decal('truck', (-L / 2, -h / 2, 0), X, Y, L, h)(np.column_stack([q, np.zeros(len(q))])))
        c.out['body'].join(on_side(q, g, x0 - .013, yc, zc))
        for z in (z0 + e / 2, z1 - e / 2):
            c.add(rbox(e, y1 - y0, e, .012, '@steel').move(g * (x0 - e / 2), yc, z))
        for y in (y0 + e / 2, y1 - e / 2):
            c.add(rbox(e, e, z1 - z0 - 2 * e + .012, .012, '@steel', skip='-z +z').move(g * (x0 - e / 2), y, zc))
        # 铆钉条
        for k in range(5):
            c.add(rbox(.008, .028, .028, 0, '@steel2', 0, skip='-x' if g > 0 else '+x').move(g * (x0 + .002), y0 + .35 + k * (y1 - y0 - .7) / 4, z0 + e / 2))
    for z in (z0 + e / 2, z1 - e / 2):
        for y in (y0 + e / 2, y1 - e / 2):
            c.add(rbox(2 * x0 - 2 * e + .01, e, e, .012, '@steel', skip='-x +x').move(0, y, z))
    # 后门：两扇、锁杆、合页
    w, h = 2 * x0 - 2 * e, z1 - z0 - 2 * e
    q = slab([(-w / 2 - .005, -h / 2 - .005), (w / 2 + .005, -h / 2 - .005), (w / 2 + .005, h / 2 + .005), (-w / 2 - .005, h / 2 + .005)], .002, 0, 'M_kit', '@cargo',
             uv=lambda q: atlas.decal('truck_rear', (-w / 2, -h / 2, 0), X, Y, w, h)(np.column_stack([q, np.zeros(len(q))])))
    c.out['body'].join(q.at((0, y1 - .016, (z0 + z1) / 2), -X, Z))
    c.add(rbox(.010, .008, h, 0, '@gap', 0, skip='-y -z +z').move(0, y1 - .012, (z0 + z1) / 2))
    for x in (.115, .660):
        for g in (1, -1):
            s_ = strut((g * x, y1 + .012, z0 + .03), (g * x, y1 + .012, z1 - .03), .012, 6, '@steel2', caps=False)
            for z in (z0 + .16, z1 - .16, z0 + .95):
                s_ += rbox(.060, .034, .034, .006, '@steel', skip='-y').move(g * x, y1 + .004, z)
            c.add(s_)
        c.both(rbox(.20, .016, .030, .005, '@trim').move(x + .10, y1 + .030, 1.330))
    for z in (1.05, 1.82, 2.58):
        c.both(rbox(.075, .022, .090, .005, '@steel2', skip='-y').move(x0 - .075, y1 + .004, z))
    # 示廓灯
    for x in (-.60, 0, .60):
        c.add(rbox(.085, .030, .034, .008, 'M_turn', skip='+y').move(x, y0 - .012, z1 - .026))
        c.add(rbox(.085, .030, .034, .008, 'M_tail', skip='-y').move(x, y1 + .012, z1 - .026))

    # 底盘
    for g in (1, -1):
        c.add(rbox(.075, 3.380, .150, .010, '@dgrey', skip='-y').move(g * .370, .720, .690))
        # 侧防护栏
        for z in (.500, .690):
            c.add(rbox(.030, 1.150, .085, .008, '@steel2').move(g * .880, .310, z))
        for y in (-.150, .770):
            c.add(rbox(.040, .050, .440, 0, '@dgrey', 0, skip='-z').move(g * .855, y, .660))
        c.add(rbox(.360, .014, .460, 0, '@rubber', 0).move(g * .690, yr + .440, .548))
        c.add(rbox(.400, .900, .020, 0, '@trim', 0).move(g * .690, yr, .782))
    for y in (-.60, .20, 1.00, 2.30):
        c.add(rbox(.700, .080, .110, .008, '@dgrey', skip='-x +x').move(0, y, .690))
    for k in range(5):
        c.add(rbox(1.80, .060, .102, 0, '@dgrey', 0).move(0, -.55 + k * .70, .812))
    c.add(rbox(.330, .660, .320, .050, '@steel', 2).move(.590, .330, .590), rbox(.10, .420, .060, 0, '@dgrey', 0, skip='-x +x').move(.420, .330, .620))
    for y in (.14, .52):
        c.add(rbox(.338, .034, .328, .052, '@dgrey', 1).move(.590, y, .590))
    c.add(cyl(.036, .030, 10, '@trim', .004, caps='t').rot('y', 90).move(.755, .20, .680))
    c.add(rbox(.100, .300, .060, 0, '@dgrey', 0, skip='-x +x').move(-.420, .300, .640), rbox(.300, .460, .300, .014, '@trim').move(-.600, .300, .600), rbox(.012, .400, .200, .004, '@dgrey', skip='+x').move(-.755, .300, .600))
    c.add(tube([(-.250, -.40, .58), (-.250, .90, .55), (-.420, 1.05, .52), (-.420, 2.32, .52)], .038, 8, '@steel2'))
    c.add(cyl(.100, .620, 12, '@steel2', .02).rot('x', -90).move(-.250, .00, .570))
    c.add(strut((-.62, yr, R), (.62, yr, R), .058, 8, '@dgrey'), lathe([(0, -.17), (.09, -.13), (.150, 0), (.09, .13), (0, .17)], 12, '@dgrey', crease=80).rot('x', 90).move(0, yr, R))
    c.add(strut((-.62, yf, R), (.62, yf, R), .046, 8, '@dgrey'))
    c.both(rbox(.070, .160, .170, 0, '@dgrey', 0, skip='+z').move(.440, yf, .385))
    for g in (1, -1):     # 板簧
        c.add(tube([(g * .470, yr - .56, .560), (g * .470, yr - .28, .455), (g * .470, yr, .420), (g * .470, yr + .28, .455), (g * .470, yr + .56, .560)], .024, 4, '@dgrey'))
    c.add(rbox(.130, .120, 1.050, .012, '@trim', skip='-z').move(-.640, -.830, 1.360), rbox(.170, .150, .200, .016, '@trim').move(-.640, -.830, 1.930), rbox(.050, .090, .040, 0, '@dgrey', 0, skip='-y +y').move(-.640, -.900, 1.000),
          rbox(.050, .090, .040, 0, '@dgrey', 0, skip='-y +y').move(-.640, -.900, 1.560))
    # 后防撞杠、尾灯、牌照
    c.add(rbox(1.700, .070, .120, .010, '@steel').move(0, 2.440, .530))
    for i in range(10):
        x = -.765 + i * .17
        c.add(slab(rrect(0, 0, .170, .070, 0), .001, 0, '@red' if i % 2 == 0 else '@white').at((x, 2.4752, .530), -X, Z))
    for g in (1, -1):
        c.add(rbox(.060, .060, .260, 0, '@dgrey', 0).move(g * .400, 2.420, .650))
        b = rbox(.480, .060, .120, .012, '@trim').move(g * .640, 2.440, .710)
        for x, w_, m_ in ((.775, .150, 'M_tail'), (.640, .100, 'M_turn'), (.525, .090, 'M_head')):
            b += slab(rrect(0, 0, w_, .088, .010), .006, .002, m_, uv=lamp_fit('rib') if m_ == 'M_tail' else None, step=46).at((g * x, 2.4695, .710), -X, Z)
        c.add(b)
    c.add(numplate('p_truck').at((0, 2.470, .700), -X, Z), rbox(.44, .040, .16, 0, '@dgrey', 0).move(0, 2.450, .700), rbox(.120, .130, .060, 0, '@dgrey', 0, skip='-y +y').move(0, 2.385, .700))

    # 驾驶室内
    c.add(dash(1.54, -1.820, 1.100, d=.40, h=.32, wheel_x=.37, wheel_dy=.130, r=.20, tilt=40))
    for x in (.37, -.37):
        c.add(seat(.54, '@seatd', '@dgrey', back=.66, tilt=5, cushion=.43).move(x, -1.545, .740))
    dual = wheel(R, .185, 'bus', rim='@white', acc='@steel2', hub='rear', nuts=6, nt=26, n=16)
    h2 = .185 / 2
    inner = lathe([(R * .64, -h2 + .008), (R - .010, -h2), (R, h2 - .03), (R - .013, h2 - .008), (R * .64, h2)], 26, mats=['@tire', '@tread', '@tread', '@tire'], crease=60)
    inner += lathe([(0, -h2 + .016), (R * .64 + .002, -h2 + .0085)], 12, '@dgrey') + lathe([(R * .64 + .003, h2 - .002), (R * .64 + .003, .215 - h2 + .010)], 14, '@dgrey')
    dual += inner.rot('y', 90).move(-.215, 0, 0)
    c.wheels(wheel(R, .185, 'bus', rim='@white', acc='@steel2', nuts=6, nt=26, n=16), yf, yr, .725, .790, zc=R, rear=dual)
    c.lamps2((.56, -2.42, .855), '#FFF3D6', 11, 'head')
    c.lamps2((.70, 2.48, .710), '#FF5A4E', 2.2, 'tail')
    c.sit((.37, -1.290, 1.010), who='driver')
    c.sit((-.37, -1.290, 1.010))
    c.meta['box'] = (x0, z1, -2.475, 2.480)
    c.meta['paints'] = ['#5F9FE0', '#F7F7FA', '#F6C65A', '#7FCBB0', '#F09AB0', '#7E8FC4']
    f = Far(c, xw=W)
    f.shell(sh, [(0, .19, 'M_paint'), (.19, k1, 'M_paint'), (k1, 1, 'M_paint'), (1, None, 'M_paint')], f.cols(sh, mid=False), deck=roof).glass(sh, [win], ws, rw)
    f.screen(sh, 'front', [(0, .50), (.74, .50), (.74, .715), (0, .715)], '@cream', .03).screen(sh, 'front', [(0, .775), (.40, .775), (.40, .935), (0, .935)], '@trim')
    f.rect(sh, 'front', .56, .855, .30, .13, 'M_head').box(1.030, -2.200, 1.420, .185, .09, .33, '@trim', both=True)
    f.box(0, (y0 + y1) / 2, (z0 + z1) / 2, 2 * x0, y1 - y0, z1 - z0, '@cargo')
    for g in (1, -1):
        L, h = y1 - y0 - .10, z1 - z0 - .10
        f.add(on_side(slab(rrect(0, 0, L, h, 0), .002, 0, 'M_kit', uv=atlas.fit('truck')), g, x0 + .012, (y0 + y1) / 2, (z0 + z1) / 2))
    f.add(slab(rrect(0, 0, w, h, 0), .002, 0, 'M_kit', uv=atlas.fit('truck_rear')).at((0, y1 + .012, (z0 + z1) / 2), -X, Z))
    q = [(-1.0 * .70, -.955, 2.60), (.70, -.955, 2.60), (.70, -1.30, 2.55), (.62, -1.76, 2.05), (-.62, -1.76, 2.05), (-.70, -1.30, 2.55), (-.70, -.955, 2.04), (.70, -.955, 2.04)]
    for t, n_ in (((0, 1, 2), Z), ((0, 2, 5), Z), ((5, 2, 3), -Y + Z), ((5, 3, 4), -Y + Z), ((1, 7, 3), X), ((1, 3, 2), X), ((0, 6, 4), -X), ((0, 4, 5), -X)):
        f.tri([[q[i] for i in t]], unit(n_), 'M_paint')
    f.box(0, .75, .66, .90, 3.30, .26, '@dgrey').box(0, 2.440, .530, 1.70, .07, .12, '@steel').box(.66, 2.440, .710, .42, .06, .12, 'M_tail', both=True)
    f.box(0, .33, .60, 1.70, .66, .32, '@steel2')
    f.box(0, 1.420, .335, 1.500, .460, .460, '@tire')         # 后桥双胎，从正后方看是一整条
    return c


CARS = dict(car_van=car_van, car_ice=car_ice, truck_small=truck_small)
