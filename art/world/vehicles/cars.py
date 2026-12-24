# -*- coding: utf-8 -*-
"""小车：方头小车、轿车、出租车、面包车、冰淇淋车、巡逻小车。"""
import math

import numpy as np

import atlas
from geo import (Height, Region, Shell, Soup, arr, bar, circle, cyl, fillet, flow, groove, inset, lathe, lerp, offset_poly, pad, patch,
                 pieces, rbox, rot, rrect, slab, strut, sweep, torus, tube, unit)
from far import Far
from parts import (X, Y, Z, Car, arch, bench, cabin, cabin_inner, chassis, dash, deck, emblem, exhaust, glazing, handle, handles, hood_seam, lamp_fit,
                   lathe_dir, lens, lower, numplate, on, plates, rear_seam, rib_uv, ring_hole, round_lamp, seam, seat, shark, side_mirror, side_text,
                   tub, wheel, wiper)


def car_kei():
    """方头小车：圆灯、奶油色车顶和保险杠，四四方方。"""
    c = Car('car_kei', (.20, .93, 1.70))
    W, R, yf, yr = .74, .285, -1.21, 1.22
    hood = flow((-1.72, .845), (-1.58, .890), (-1.35, .935), (-1.05, .970), (-.6, .985), (.6, 1.0), (1.7, 1.015))

    def top(x, y):
        return hood(y) - .030 * (np.abs(x) / W) ** 2.2
    k = .78
    low = Shell(W, -1.70, 1.70, .20, top, .70, Rh=(.075, .045, .045), Rv=.055,
                dS=pieces([(0, .050), (.11, .012)], [(.11, .012), (.42, 0), (k, .004)], [(k, .004), (1, .030)]),
                dF=pieces([(0, .060), (.11, .016)], [(.11, .016), (.38, 0), (k, .020)], [(k, .020), (1, .050)]),
                dR=pieces([(0, .055), (.11, .012)], [(.11, .012), (.40, 0), (k, .010)], [(k, .010), (1, .034)]),
                rF=.27, rR=.22, bowF=.075, bowR=.035, tapF=.045, ytF=-.35, tapR=.02, ytR=.6)
    roofc = flow((-.78, 1.650), (-.50, 1.682), (.15, 1.70), (1.0, 1.690), (1.62, 1.650))

    def roof(x, y):
        return roofc(y) - .034 * (np.abs(x) / .6) ** 2.2
    gl = Shell(.654, -1.060, 1.612, lambda x, y: top(x, y) - .012, roof, .60, Rh=(.11, .065, .07), Rv=.055,
               dS=lambda t: .070 * t + .010 * t * t, dF=lambda t: .335 * t + .02 * t * t, dR=lambda t: .070 * t + .02 * t * t,
               rF=.17, rR=.15, bowF=.10, bowR=.04)
    sF, sR = low.s_at(yf - .345, .36), low.s_at(yr + .345, .36)
    sh = low.front([(.545, .82)])[0, 0]          # 引擎盖侧缝

    def regs(g):
        side, front, rear, sz = low.side, low.front, low.rear, low.sz
        a1, a2 = arch(low, yf, R, .335), arch(low, yr, R, .335)
        r = [a1[0], a2[0]]
        # 裙边、前后下护板
        r.append(pad([(-.88, .15), (.89, .15), (.89, .276, .01), (-.88, .276, .01)], side, '@trim', .007, .006))
        r.append(patch([(-.2, .10), (sF + .3, .10), (sF + .3, .300), (-.2, .300)], sz, '@trim'))
        r.append(patch([(sR - .3, .10), (low.S + .2, .10), (low.S + .2, .300), (sR - .3, .300)], sz, '@trim'))
        # 门缝
        r.append(seam(low, [(-.79, .86), (-.79, .43, .10), (-.735, .305, .06), (.188, .305, .05), (.188, .86)], top='both'))
        r.append(seam(low, [(.196, .305), (.70, .305, .08), (.872, .50, .12), (1.02, .69, .12), (1.02, .86)], top='end'))
        r.append(hood_seam(low, sh, .790))
        # 门把手凹坑、防擦条
        for y in (.06, .885):
            r.append(pad(rrect(y, .795, .175, .056, .028), side, 'M_paint', -.013, .010))
        r.append(pad([(-.765, .505, .012), (.166, .505, .012), (.166, .545, .012), (-.765, .545, .012)], side, '@cream', .010, .006))
        r.append(pad([(.212, .505, .012), (.845, .505, .012), (.880, .545, .012), (.212, .545, .012)], side, '@cream', .010, .006))
        # 保险杠
        r.append(pad([(-.2, .318, .02), (sF - .015, .318, .02), (sF - .030, .492, .03), (-.2, .492, .03)], sz, '@cream', .022, .014))
        r.append(pad([(sR + .015, .318, .02), (low.S + .2, .318, .02), (low.S + .2, .492, .03), (sR + .030, .492, .03)], sz, '@cream', .022, .014))
        r.append(pad(rrect(0, .405, .66, .092, .036), front, 'M_kit', -.030, .010, base=.022,
                     uv=atlas.decal('mesh', (-.33, 0, .355), X, Z, .66, .10)))
        # 前脸面板
        r.append(pad(rrect(0, .655, .60, .088, .042), front, '@trim', -.012, .008))
        # 尾灯座
        r.append(pad(rrect(.612, .690, .118, .270, .040), rear, '@trim', .008, .008))
        # 后门缝、牌照框
        r.append(rear_seam(low, [(.500, .84), (.500, .545, .05), (-.05, .545)]))
        r.append(pad(rrect(0, .690, .470, .175, .030), rear, '@trim', -.010, .008))
        if g < 0:
            r.append(groove(side(fillet(rrect(1.30, .765, .150, .140, .030))), .0045, .010, closed=True))
        return r + [a1[1], a2[1]]
    edge = lower(c, low, regs, vlines=[k * low.H, .11 * low.H], creases=[k * low.H, .11 * low.H], slines=[sh])
    xh, yh = low.P([(sh, low.V)])[0][:2]

    def dregs(g):
        return [patch([(-.06, -1.125), (.34, -1.120), (.57, -1.075, .04), (.64, -.95), (.64, -.3), (-.06, -.3)], lambda q: arr(q), '@trim', -.005),
                groove(arr([(xh, yh), (xh + .028, -1.30), (xh + .036, -1.085)]), .0055, .012),
                ring_hole(gl)]
    deck(c, low, edge, top, dregs, gx=(.12, .26, .40), gy=np.arange(-1.55, -1.1, .11))

    dlo = [(-.835, 1.030, .03), (1.420, 1.040, .05), (1.396, 1.220), (1.371, 1.406), (1.345, 1.592, .06), (-.520, 1.592, .05)]
    panes = [[(-.780, 1.060, .025), (.150, 1.064, .025), (.150, 1.566, .03), (-.497, 1.566, .04)],
             [(.226, 1.064, .025), (.985, 1.068, .03), (.985, 1.566, .035), (.226, 1.566, .03)],
             [(1.058, 1.068, .03), (1.388, 1.070, .05), (1.318, 1.566, .05), (1.058, 1.566, .03)]]
    ws = [(-.60, 1.020, .06), (.60, 1.020, .06), (.540, 1.592, .06), (-.540, 1.592, .06)]
    rw = [(-.545, 1.085, .06), (.545, 1.085, .06), (.500, 1.585, .07), (-.500, 1.585, .07)]

    cabin(c, gl, roof, panes, ws, rw,
          lambda g: [patch(dlo, gl.side, '@trim'), patch(inset(ws, -.026), gl.front, '@trim'), patch(inset(rw, -.022), gl.rear, '@trim')],
          base='@cream', zf=.33, low=low, xin=.42, roofregs=lambda g: [groove(arr([(.475, -.62), (.482, .4), (.470, 1.50)]), .006, .010)], gy=np.arange(-.5, 1.5, .35))
    chassis(c, low, .42)

    # 车灯
    q = low.front([(.505, .655)])
    p, _, _, n = low.frame(q)
    d = unit(n * .45 + arr([0, -1, 0]) * .55)
    c.both(lathe_dir(round_lamp(.106, depth=.09, dome=.026), p - d * .002, d))
    q = low.front([(.455, .405)])
    p, _, _, n = low.frame(q)
    c.both(lathe_dir(round_lamp(.040, n=14, depth=.05, dome=.010, ring='@trim'), p + n * .020, unit(n + arr([0, -1, 0]))))
    c.both(lens(low, 'rear', rrect(.612, .745, .092, .128, .024), 'M_tail', .004, .012, .003, uv=lamp_fit('rib')))
    c.both(lens(low, 'rear', rrect(.612, .643, .092, .058, .014), 'M_turn', .004, .012, .003))
    c.both(lens(low, 'rear', rrect(.612, .584, .092, .038, .012), 'M_head', .004, .012, .003))
    c.both(lens(low, 'rear', rrect(.47, .405, .10, .030, 0), 'M_tail', .018, .010, .002))
    c.both(lens(low, 'side', rrect(-.875, .735, .062, .026, 0), 'M_turn', -.002, .009, .003))
    # 前脸镀铬条和车标、牌照
    p, _ = on(low, 0, .655)
    c.add(slab(rrect(0, 0, .50, .012, .005), .010, .003, '@steel').at(p + arr([0, .012, 0]), X, Z))
    c.add(emblem('b_kei', .036).at(p + arr([0, .004, 0]), X, Z))
    p, _ = on(low, 0, .405)
    c.add(numplate('p_kei').at(p - Y * .018, X, Z))
    p, _ = on(low, 0, .690, rear=True)
    c.add(numplate('p_kei').at(p - Y * .010, -X, Z))
    c.add(rbox(.30, .026, .040, .008, '@steel').at(p + arr([0, -.002, .115]), -X, Z))
    c.both(rbox(.03, .010, .012, .003, 'M_head').at(p + arr([.09, .012, .099]), -X, Z))
    # 门把手、后视镜、雨刷、天线、排气管
    handles(c, low, (.06, .885), .795)
    c.both(side_mirror('@cream', .150, .118, .080).move(.660, -.700, 1.060))
    for a, b in (((.06, 1.012), (.335, 1.205)), ((-.44, 1.012), (-.165, 1.205))):
        c.add(wiper(gl, a, b, (.26, .22)))
    c.add(wiper(gl, (0, 1.075), (.17, 1.20), (.15, .15), rear=True))
    p, n = on(gl, 0, 1.590, rear=True)
    c.add(rbox(.24, .026, .022, .006, 'M_tail').move(0, float(on(gl, 0, 1.612, rear=True)[0][1]) + .004, 1.612))
    c.add(strut((-.40, 1.30, 1.655), (-.40, 1.42, 1.93), .0045, 5, '@trim'), cyl(.014, .03, 8, '@trim', .004, caps='t').move(-.40, 1.30, 1.640))
    c.add(exhaust(.022, .16).move(-.42, 1.56, .235))
    # 内饰
    c.add(dash(1.20, -.640, .960, d=.36, wheel_x=.33, wheel_dy=.155))
    c.both(seat(.50).move(.33, -.330, .33))
    c.add(bench(1.12).move(0, .600, .33))
    c.wheels(wheel(R, .165, 'cap', band='@cream', ratio=.66), yf, yr, .645, zc=R)
    c.lamps2((.505, -1.62, .655), '#FFF3D6', 9, 'head')
    c.lamps2((.612, 1.66, .70), '#FF5A4E', 2, 'tail')
    c.sit((.33, -.09, .60), who='driver')
    c.sit((-.33, -.09, .60))
    c.meta['paints'] = ['#8FD8C0', '#F6D06C', '#F2948A', '#8CC4EC', '#F6B8CC', '#B9A7E6']
    f = Far(c, xw=W)
    f.shell(low, [(0, .13, '@trim'), (.13, 1, 'M_paint'), (1, None, 'M_paint')], deck=top)
    f.shell(gl, [(0, 1, '@cream'), (1, None, '@cream')], f.cols(gl, mid=False), deck=roof).glass(gl, panes, ws, rw)
    f.screen(low, 'front', [(0, .32), (.62, .32), (.62, .49), (0, .49)], '@cream').screen(low, 'rear', [(0, .32), (.62, .32), (.62, .49), (0, .49)], '@cream')
    f.tile(low, 'front', circle(.475, .655, .10, 6), 'M_head').rect(low, 'front', .15, .655, .30, .09, '@trim').rect(low, 'rear', .612, .715, .10, .18, 'M_tail')
    f.box(.735, -.700, 1.060, .15, .08, .118, '@cream', both=True)
    return c


def car_sedan():
    """轿车：贯穿肩线、细长灯带、溜背三厢。"""
    c = Car('car_sedan', (.19, .95, 1.44))
    W, R, yf, yr = .89, .325, -1.42, 1.36
    deckz = flow((-2.32, .660), (-2.12, .748), (-1.70, .846), (-1.10, .926), (-.3, .950), (.9, .972), (1.5, 1.010), (2.0, 1.032), (2.32, 1.016))

    def top(x, y):
        return deckz(y) - .040 * (np.abs(x) / W) ** 2.4
    k, b0 = .66, .13
    low = Shell(W, -2.30, 2.30, .19, top, .72, Rh=(.11, .065, .05), Rv=.07,
                dS=pieces([(0, .070), (b0, .020)], [(b0, .020), (.34, .012), (k, 0)], [(k, 0), (1, .048)]),
                dF=pieces([(0, .100), (b0, .030)], [(b0, .030), (.40, 0), (k, .012)], [(k, .012), (1, .070)]),
                dR=pieces([(0, .100), (b0, .030)], [(b0, .030), (.42, 0), (k, .004)], [(k, .004), (1, .030)]),
                rF=.44, rR=.34, bowF=.13, bowR=.08, tapF=.07, ytF=-.9, tapR=.06, ytR=.9)
    roofc = flow((-.42, 1.385), (-.15, 1.420), (.20, 1.440), (.60, 1.436), (.95, 1.408), (1.25, 1.360))

    def roof(x, y):
        return roofc(y) - .045 * (np.abs(x) / .6) ** 2.2
    gl = Shell(.735, -1.16, 1.80, lambda x, y: top(x, y) - .012, roof, .47, Rh=(.10, .06, .10), Rv=.05,
               dS=lambda t: .135 * t + .02 * t * t, dF=lambda t: .80 * t, dR=lambda t: .64 * t,
               rF=lambda t: .22 - .04 * t, rR=.20, bowF=.17, bowR=.11)
    sF, sR = low.s_at(yf - .385, .36), low.s_at(yr + .385, .36)
    sh = low.sf(.60, .585)
    ha, hb = low.sf(.40, .57), low.s_at(-1.90, .60)
    ta, tb, tm = low.s_at(1.93, .82), low.sr(.44, .82), low.sr(.60, .80)

    def regs(g):
        side, front, rear, sz = low.side, low.front, low.rear, low.sz
        a1, a2 = arch(low, yf, R, .375, .036), arch(low, yr, R, .375, .036)
        r = [a1[0], a2[0]]
        r.append(pad([(-1.02, .13), (.96, .13), (.96, .262, .01), (-1.02, .262, .01)], side, '@trim', .006, .006))
        r.append(patch([(-.2, .10), (sF + .3, .10), (sF + .3, .252), (-.2, .252)], sz, '@trim'))
        r.append(patch([(sR - .3, .10), (low.S + .2, .10), (low.S + .2, .300), (sR - .3, .300)], sz, '@trim'))
        # 前脸：细长灯组、下格栅、两侧风道
        r.append(pad([(ha, .532, .014), (hb, .585, .012), (hb - .015, .640, .02), (ha + .05, .602, .02)], sz, '@trim', -.006, .006))
        r.append(patch([(ha + .055, .584), (hb - .025, .616), (hb - .025, .631), (ha + .062, .597)], sz, 'M_head', -.006))
        for u0, u1 in ((.16, .40), (.46, .68)):
            a, b = lerp(ha, hb, u0), lerp(ha, hb, u1)
            r.append(patch([(a, .548 + u0 * .046), (b, .548 + u1 * .046), (b, .577 + u1 * .034), (a, .577 + u0 * .034)], sz, 'M_head', -.006))
        r.append(patch([(lerp(ha, hb, .74), .586), (lerp(ha, hb, .94), .597), (lerp(ha, hb, .94), .611), (lerp(ha, hb, .74), .603)], sz, 'M_turn', -.006))
        r.append(pad([(-.50, .300, .03), (.50, .300, .03), (.42, .452, .035), (-.42, .452, .035)], front, 'M_kit', -.026, .012,
                     uv=atlas.decal('mesh', (-.42, 0, .28), X, Z, .84, .19)))
        r.append(pad([(.615, .305, .02), (.705, .310, .02), (.690, .455, .02), (.655, .455, .02)], front, '@trim', -.014, .008))
        # 尾部：贯穿灯带、牌照框、尾门
        r.append(pad([(ta, .776, .014), (low.S + .2, .776), (low.S + .2, .850), (ta, .862, .014)], sz, '@trim', -.006, .006))
        r.append(patch([(ta + .018, .787), (tb, .787), (tb, .840), (ta + .018, .850)], sz, 'M_tail', -.006, uv=rib_uv((g * .9, 0, .78), -g * X, Z, .5, .08)))
        r.append(patch([(tb + .012, .787), (tb + .085, .787), (tb + .085, .840), (tb + .012, .840)], sz, 'M_turn', -.006))
        r.append(patch([(tb + .097, .806), (low.S + .2, .806), (low.S + .2, .821), (tb + .097, .821)], sz, 'M_tail', -.006))
        r.append(pad(rrect(0, .640, .54, .176, .03), rear, 'M_paint', -.014, .012))
        r.append(rear_seam(low, [(.600, .94), (.600, .520, .05), (-.05, .520)]))
        r.append(hood_seam(low, sh, .612, .04))
        # 车门缝、门槛饰条
        r.append(seam(low, [(-.77, .95), (-.77, .50, .14), (-.70, .285, .06), (.240, .285, .05), (.240, .95)], top='both'))
        r.append(seam(low, [(.248, .285), (.78, .285, .08), (.925, .50, .14), (1.09, .72, .12), (1.09, .97)], top='end'))
        for y in (.130, .975):
            r.append(pad(rrect(y, .806, .185, .046, .022), side, 'M_paint', -.012, .009))
        r.append(patch([(-.68, .338), (.86, .338), (.875, .352), (-.68, .352)], side, '@steel2'))
        if g < 0:
            r.append(groove(side(circle(1.52, .800, .070, 14)), .0045, .010, closed=True))
        return r + [a1[1], a2[1]]
    edge = lower(c, low, regs, vlines=[k * low.H, b0 * low.H], creases=[k * low.H, b0 * low.H])
    xh, yh = low.P([(sh, low.V)])[0][:2]
    xt, yt = low.P([(tm, low.V)])[0][:2]

    def dregs(g):
        return [patch([(-.06, -1.235), (.36, -1.215), (.62, -1.11, .06), (.70, -.95), (.70, -.3), (-.06, -.3)], lambda q: arr(q), '@trim', -.004),
                groove(arr([(xh, yh), (xh + .05, -1.75), (xh + .085, -1.30), (xh + .078, -1.03)]), .0055, .012),
                groove(arr([(xt, yt), (.585, 1.80), (.555, 1.735)]), .0055, .012), ring_hole(gl)]
    deck(c, low, edge, top, dregs, gx=(.16, .38), gy=[-2.0, -1.75, -1.45, 2.0])

    dlo = [(-.80, .986, .03), (1.22, 1.012, .06), (1.40, 1.072, .05), (1.02, 1.262, .10), (.45, 1.314, .6), (-.13, 1.314, .06)]
    panes = [[(-.680, 1.016, .02), (.195, 1.027, .02), (.195, 1.286, .025), (-.120, 1.286, .05)],
             [(.260, 1.028, .02), (.985, 1.037, .02), (.985, 1.238, .03), (.46, 1.285, .4), (.260, 1.286, .025)],
             [(1.040, 1.039, .02), (1.20, 1.042, .04), (1.335, 1.081, .03), (1.040, 1.224, .03)]]
    ws = [(-.63, .955, .05), (.63, .955, .05), (.525, 1.288, .06), (-.525, 1.288, .06)]
    rw = [(-.590, 1.062, .05), (.590, 1.062, .05), (.485, 1.272, .06), (-.485, 1.272, .06)]
    cabin(c, gl, roof, panes, ws, rw, lambda g: [
        patch(dlo, gl.side, '@trim'), patch([(-.80, .974), (1.225, 1.000), (1.225, 1.012), (-.80, .986)], gl.side, '@steel'),
        patch(inset(ws, -.024), gl.front, '@trim'), patch(inset(rw, -.022), gl.rear, '@trim')],
        zf=.28, low=low, xin=.53, roofregs=lambda g: [groove(arr([(.470, -.33), (.490, .2), (.470, .98)]), .006, .010)], gy=np.arange(-.2, 1.1, .3))
    chassis(c, low, .53)

    p, _ = on(low, 0, .505)
    c.add(emblem('b_sedan', .038).at(p + arr([0, .006, 0]), X, Z))
    plates(c, low, 'p_sedan', .376, .640, front=.006, rear=-.010)
    c.both(lens(low, 'rear', rrect(.60, .395, .17, .024, 0), 'M_tail', 0, .007, .002))
    p, _ = on(low, 0, .735, rear=True)
    c.add(rbox(.26, .030, .022, .007, '@steel').move(0, p[1] + .004, .736))
    c.both(rbox(.030, .010, .012, 0, 'M_head', 0).move(.09, p[1] + .012, .720))
    handles(c, low, (.130, .975), .806, 'M_paint', .165, .022, .024)
    c.both(side_mirror('M_paint', .175, .112, .085, arm=.075).move(.728, -.665, 1.012))
    for a, b in (((.10, .925), (.40, 1.075)), ((-.46, .925), (-.16, 1.075))):
        c.add(wiper(gl, a, b, (.30, .24)))
    c.add(shark('M_paint').move(0, .985, 1.398))
    c.add(rbox(.26, .018, .018, .005, 'M_tail').move(0, 1.225, 1.300))
    c.add(dash(1.34, -.560, .925, d=.42, wheel_x=.37, wheel_dy=.165))
    c.both(seat(.52).move(.37, -.215, .28))
    c.add(bench(1.26).move(0, .640, .28))
    c.wheels(wheel(R, .215, 'twin5', ratio=.70), yf, yr, .748, zc=R)
    c.lamps2((.62, -2.14, .59), '#F4F7FF', 11, 'head')
    c.lamps2((.68, 2.18, .82), '#FF5A4E', 2.2, 'tail')
    c.sit((.37, .02, .55), who='driver')
    c.sit((-.37, .02, .55))
    c.meta['paints'] = ['#8FB4E6', '#F3F5FA', '#F0A9BC', '#5E79B8', '#A8D8C2', '#C9CFDD', '#E8685F']
    f = Far(c, xw=W)
    f.shell(low, [(0, .13, '@trim'), (.13, .66, 'M_paint'), (.66, 1, 'M_paint'), (1, None, 'M_paint')], deck=top)
    f.shell(gl, [(0, 1, 'M_paint'), (1, None, 'M_paint')], f.cols(gl, mid=False), deck=roof).glass(gl, panes, ws, rw)
    f.tile(low, 'front', [(.42, .535), (.74, .560), (.74, .620), (.42, .600)], 'M_head').screen(low, 'front', [(0, .30), (.50, .30), (.42, .45), (0, .45)], '@trim')
    f.rect(low, 'rear', .60, .815, .30, .070, 'M_tail', .034).rect(low, 'rear', .22, .815, .44, .050, '@trim', .020)
    f.box(.880, -.665, 1.012, .17, .085, .11, 'M_paint', both=True)
    return c


def car_taxi():
    """出租车：方正老派三厢，镀铬保险杠、翼子板后视镜、棋盘格腰带、顶灯。"""
    c = Car('car_taxi', (.21, .95, 1.51))
    W, R, yf, yr = .85, .305, -1.36, 1.30
    deckz = flow((-2.24, .806), (-2.05, .864), (-1.6, .906), (-1.0, .940), (0, .955), (1.0, .965), (1.6, .985), (2.0, .985), (2.24, .958))

    def top(x, y):
        return deckz(y) - .030 * (np.abs(x) / W) ** 2.6
    k, b0 = .70, .11
    low = Shell(W, -2.20, 2.20, .21, top, .72, Rh=(.055, .045, .045), Rv=.05,
                dS=pieces([(0, .045), (b0, .010)], [(b0, .010), (.45, 0), (k, .003)], [(k, .003), (1, .028)]),
                dF=pieces([(0, .050), (b0, .010)], [(b0, .010), (.40, 0), (k, .004)], [(k, .004), (1, .022)]),
                dR=pieces([(0, .050), (b0, .010)], [(b0, .010), (.40, 0), (k, .004)], [(k, .004), (1, .024)]),
                rF=.17, rR=.17, bowF=.05, bowR=.035, tapF=.04, ytF=-1.0, tapR=.03, ytR=1.0)
    roofc = flow((-.66, 1.452), (-.3, 1.492), (.2, 1.510), (.8, 1.505), (1.15, 1.480), (1.34, 1.452))

    def roof(x, y):
        return roofc(y) - .038 * (np.abs(x) / .6) ** 2.2
    gl = Shell(.705, -1.10, 1.66, lambda x, y: top(x, y) - .012, roof, .52, Rh=(.09, .06, .08), Rv=.05,
               dS=lambda t: .085 * t + .01 * t * t, dF=lambda t: .46 * t + .02 * t * t, dR=lambda t: .36 * t + .02 * t * t,
               rF=.17, rR=.15, bowF=.09, bowR=.05)
    sF, sR = low.s_at(yf - .365, .40), low.s_at(yr + .365, .40)
    sh = low.sf(.735, .80)

    def regs(g):
        side, front, rear, sz = low.side, low.front, low.rear, low.sz
        a1, a2 = arch(low, yf, R, .352, .026, .010), arch(low, yr, R, .352, .026, .010)
        r = [a1[0], a2[0]]
        r.append(pad([(-.98, .15), (.92, .15), (.92, .280, .01), (-.98, .280, .01)], side, '@trim', .006, .006))
        r.append(patch([(-.2, .10), (sF + .3, .10), (sF + .3, .300), (-.2, .300)], sz, '@trim'))
        r.append(patch([(sR - .3, .10), (low.S + .2, .10), (low.S + .2, .300), (sR - .3, .300)], sz, '@trim'))
        # 棋盘格腰带、车门缝
        r.append(patch([(-.790, .560), (1.012, .560), (1.012, .687), (-.790, .687)], side, 'M_kit', .0015, uv=side_text('taxi', g, -.790, 1.012, .560, .687)))
        r.append(seam(low, [(-.80, .96), (-.80, .45, .08), (-.745, .295, .05), (.200, .295, .04), (.200, .96)], top='both'))
        r.append(seam(low, [(.208, .295), (.73, .295, .07), (.90, .50, .10), (1.02, .66, .10), (1.02, .96)], top='end'))
        for y in (.080, .900):
            r.append(pad(rrect(y, .806, .175, .050, .012), side, 'M_paint', -.012, .009))
        # 前脸：镀铬框里的横条格栅和方灯
        r.append(pad([(-.2, .570, .02), (low.sf(.765, .65), .570, .02), (low.sf(.765, .65), .745, .02), (-.2, .745, .02)], sz, '@steel', .008, .007))
        r.append(pad(rrect(0, .657, .76, .134, .010), front, 'M_kit', -.034, .008, base=.008, uv=atlas.decal('grille', (-.38, 0, .59), X, Z, .76, .134)))
        r.append(patch(rrect(.578, .657, .300, .134, .012), front, 'M_head', .008,
                       uv=rib_uv((.43, 0, .59), X, Z, .30, .134)))
        r.append(patch([(low.sf(.785, .65), .590), (low.s_at(-2.035, .65), .590), (low.s_at(-2.035, .65), .724), (low.sf(.785, .65), .724)], sz, 'M_turn'))
        # 车尾：横三段灯、尾门缝、牌照凹槽
        r.append(pad(rrect(.605, .700, .330, .165, .016), rear, '@steel', .008, .007))
        r.append(patch(rrect(.665, .700, .180, .136, .008), rear, 'M_tail', .008, uv=rib_uv((g * .76, 0, .63), -g * X, Z, .18, .136)))
        r.append(patch(rrect(.528, .700, .070, .136, .008), rear, 'M_turn', .008))
        r.append(patch(rrect(.466, .700, .040, .136, .008), rear, 'M_head', .008))
        r.append(pad(rrect(0, .700, .56, .160, .02), rear, 'M_paint', -.012, .009))
        r.append(rear_seam(low, [(.400, .93), (.400, .560, .04), (-.05, .560)]))
        r.append(hood_seam(low, sh, .785, .02))
        # 镀铬保险杠
        r.append(pad([(-.2, .352, .02), (sF - .020, .352, .02), (sF - .020, .478, .02), (-.2, .478, .02)], sz, '@steel', .036, .020))
        r.append(pad([(sR + .020, .352, .02), (low.S + .2, .352, .02), (low.S + .2, .478, .02), (sR + .020, .478, .02)], sz, '@steel', .036, .020))
        r.append(patch([(-.2, .402), (sF - .055, .402), (sF - .055, .430), (-.2, .430)], sz, '@trim', .036))
        r.append(patch([(sR + .055, .402), (low.S + .2, .402), (low.S + .2, .430), (sR + .055, .430)], sz, '@trim', .036))
        if g < 0:
            r.append(groove(side(fillet(rrect(1.60, .800, .150, .130, .015), True, 45)), .0045, .010, closed=True))
        return r + [a1[1], a2[1]]
    edge = lower(c, low, regs, vlines=[k * low.H, b0 * low.H], creases=[k * low.H, b0 * low.H])
    xh, yh = low.P([(sh, low.V)])[0][:2]
    xt, yt = low.P([(low.sr(.400, .85), low.V)])[0][:2]

    def dregs(g):
        return [patch([(-.06, -1.155), (.40, -1.145), (.62, -1.09, .04), (.69, -.95), (.69, -.3), (-.06, -.3)], lambda q: arr(q), '@trim', -.004),
                groove(arr([(xh, yh), (xh + .004, -1.5), (xh, -.985)]), .0055, .012),
                groove(arr([(xt, yt), (xt + .16, 1.93), (.590, 1.665)]), .0055, .012), ring_hole(gl)]
    deck(c, low, edge, top, dregs, gx=(.18, .42), gy=[-2.0, -1.8, -1.55, -1.3, 1.80, 2.0])

    dlo = [(-.800, 1.003, .02), (1.262, 1.013, .03), (.985, 1.376, .05), (-.425, 1.376, .05)]
    panes = [[(-.728, 1.032, .015), (.170, 1.037, .015), (.170, 1.349, .02), (-.412, 1.349, .03)],
             [(.232, 1.038, .015), (.905, 1.041, .015), (.905, 1.349, .02), (.232, 1.349, .02)],
             [(.962, 1.041, .012), (1.190, 1.043, .02), (.975, 1.326, .012), (.962, 1.326, .004)]]
    ws = [(-.615, .985, .04), (.615, .985, .04), (.555, 1.362, .05), (-.555, 1.362, .05)]
    rw = [(-.595, 1.040, .04), (.595, 1.040, .04), (.540, 1.350, .05), (-.540, 1.350, .05)]
    cabin(c, gl, roof, panes, ws, rw, lambda g: [
        patch(dlo, gl.side, '@steel'), patch(inset(dlo, .011), gl.side, '@trim'),
        patch(inset(ws, -.024), gl.front, '@trim'), patch(inset(rw, -.022), gl.rear, '@trim')],
        zf=.30, low=low, xin=.52, roofregs=lambda g: [groove(arr([(.500, -.55), (.510, .3), (.500, 1.24)]), .006, .010)], gy=np.arange(-.4, 1.2, .35))
    chassis(c, low, .52)

    p, _ = on(low, 0, .657)
    c.add(rbox(.030, .040, .150, .008, '@steel').move(0, p[1] + .006, .657))
    c.add(emblem('b_sedan', .034).at(p + arr([0, -.016, .0]), X, Z))
    plates(c, low, 'p_taxi', .530, .700, front=.022, rear=-.006)
    for x in (.40,):
        for f, s in ((low.front, -1), (low.rear, 1)):
            q = low.P(f([(x, .41)]))[0]
            c.both(rbox(.046, .060, .165, .016, '@steel').move(x, q[1] + s * .050, .415))
    handles(c, low, (.080, .900), .806)
    # 翼子板后视镜
    z0 = float(top(np.array([.70]), np.array([-1.56]))[0])
    c.both(tube([(.700, -1.560, z0 - .01), (.715, -1.575, z0 + .06), (.735, -1.580, z0 + .115)], .009, 6, '@steel', caps=False)
           + lathe([(0, -.050), (.052, -.034), (.074, .0), (.074, .012)], 12, '@steel', crease=70).at((.742, -1.580, z0 + .165), -X, Z, Y)
           + lathe([(.0735, 0), (0, .001)], 12, '@mirror').at((.742, -1.5695, z0 + .165), -X, Z, Y))
    for a, b in (((.08, .955), (.38, 1.115)), ((-.46, .955), (-.16, 1.115))):
        c.add(wiper(gl, a, b, (.28, .22)))
    # 顶灯「镜原交通」
    s = rbox(.60, .200, .030, .010, '@trim').move(0, 0, .015)
    s += rbox(.560, .150, .150, .012, 'M_light', 1, skip='-z').move(0, 0, .100)
    for g in (1, -1):
        s += slab(rrect(0, 0, .500, .122, .012), .004, 0, 'M_sign', '@trim', uv=atlas.fit('taxi', True), step=46).at((0, -g * .0745, .101), g * X, Z)
    c.add(s.move(0, .02, 1.498))
    p, n = on(gl, -.36, 1.055)
    c.add((rbox(.215, .014, .108, .005, '@trim') + slab(rrect(0, 0, .195, .088, 0), .003, 0, 'M_sign', uv=atlas.fit('led_empty', True)).at((0, -.007, 0), X, Z))
          .move(-.36, p[1] + .10, 1.025) + rbox(.050, .030, .050, 0, '@trim', 0, skip='-z +z').move(-.36, p[1] + .112, .955))
    q = low.side([(1.930, .640)])
    p, _, _, n = low.frame(q)
    for g in (1, -1):
        s = slab(rrect(0, 0, .150, .112, .010), .003, 0, 'M_kit', '@trim', uv=atlas.fit('taxi_note'), step=46)
        c.add(s.at(p * [g, 1, 1] - n * [g, 1, 1] * .001, g * Y, Z))
    c.add(strut((.612, -1.05, .860), (.66, -.85, 1.42), .0045, 5, '@steel2'))
    c.add(exhaust(.020, .14).move(-.45, 2.06, .240))
    c.add(dash(1.30, -.640, .955, d=.36, wheel_x=.35, wheel_dy=.150))
    c.both(seat(.54, '@seatd', '@dgrey').move(.35, -.300, .30))
    c.add(bench(1.22, '@seatd', '@dgrey').move(0, .560, .30))
    c.wheels(wheel(R, .185, 'steel', rim='@steel', acc='@steel2', ratio=.64), yf, yr, .728, zc=R)
    c.lamps2((.578, -2.16, .657), '#FFF3D6', 10, 'head')
    c.lamps2((.66, 2.16, .70), '#FF5A4E', 2.2, 'tail')
    c.lamp((0, .02, 1.60), '#FFE7B0', 3, 'sign')
    c.sit((.35, -.06, .57), who='driver')
    c.sit((-.35, .80, .59))
    c.sit((.35, .80, .59))
    c.meta['paints'] = ['#FFD15C', '#8CD3B4', '#8CC4EC', '#F4A6BC', '#F7F4EC', '#F49A5C']
    f = Far(c, xw=W)
    f.shell(low, [(0, .11, '@trim'), (.11, 1, 'M_paint'), (1, None, 'M_paint')], deck=top)
    f.shell(gl, [(0, 1, 'M_paint'), (1, None, 'M_paint')], f.cols(gl, mid=False), deck=roof).glass(gl, panes, ws, rw)
    f.tile(low, 'side', [(-.790, .560), (1.012, .560), (1.012, .687), (-.790, .687)], 'M_kit', uv=lambda g: side_text('taxi', g, -.790, 1.012, .560, .687))
    for w in ('front', 'rear'):
        f.screen(low, w, [(0, .352), (.74, .352), (.74, .478), (0, .478)], '@steel', .036)
    f.rect(low, 'front', .578, .657, .300, .134, 'M_head').rect(low, 'front', .20, .657, .40, .134, '@trim').rect(low, 'rear', .60, .700, .30, .136, 'M_tail')
    f.box(0, .12, 1.585, .54, .16, .15, '@green', '-z')
    for g in (1, -1):
        f.add(slab(rrect(0, 0, .500, .125, 0), .002, 0, 'M_sign', uv=atlas.fit('taxi', True)).at((0, .12 - g * .082, 1.585), g * X, Z))
    return c


def car_police():
    """巡逻小车：圆润两厢，蓝腰带「镜原交警」、长条警灯、前护杠。"""
    c = Car('car_police', (.20, .96, 1.52))
    W, R, yf, yr = .80, .295, -1.24, 1.20
    deckz = flow((-1.90, .706), (-1.72, .792), (-1.4, .868), (-.95, .932), (0, .965), (.9, .985), (1.5, 1.0), (1.9, .985))

    def top(x, y):
        return deckz(y) - .045 * (np.abs(x) / W) ** 2.2
    k, b0 = .76, .12
    low = Shell(W, -1.86, 1.86, .20, top, .74, Rh=(.12, .075, .07), Rv=.08,
                dS=pieces([(0, .060), (b0, .014)], [(b0, .014), (.42, 0), (k, .006)], [(k, .006), (1, .042)]),
                dF=pieces([(0, .080), (b0, .020)], [(b0, .020), (.42, 0), (k, .030)], [(k, .030), (1, .090)]),
                dR=pieces([(0, .070), (b0, .018)], [(b0, .018), (.42, 0), (k, .016)], [(k, .016), (1, .055)]),
                rF=.40, rR=.34, bowF=.11, bowR=.07, tapF=.07, ytF=-.6, tapR=.05, ytR=.7)
    roofc = flow((-.52, 1.458), (-.2, 1.502), (.25, 1.520), (.8, 1.502), (1.2, 1.452), (1.45, 1.400))

    def roof(x, y):
        return roofc(y) - .045 * (np.abs(x) / .6) ** 2.2
    gl = Shell(.675, -1.02, 1.62, lambda x, y: top(x, y) - .012, roof, .50, Rh=(.12, .075, .12), Rv=.065,
               dS=lambda t: .10 * t + .02 * t * t, dF=lambda t: .54 * t + .02 * t * t, dR=lambda t: .24 * t + .08 * t * t,
               rF=.22, rR=.22, bowF=.14, bowR=.08)
    sF, sR = low.s_at(yf - .355, .36), low.s_at(yr + .355, .36)
    sh = low.sf(.52, .70)

    def regs(g):
        side, front, rear, sz = low.side, low.front, low.rear, low.sz
        a1, a2 = arch(low, yf, R, .345, .036, .014), arch(low, yr, R, .345, .036, .014)
        r = [a1[0], a2[0]]
        r.append(pad([(-.87, .14), (.83, .14), (.83, .272, .01), (-.87, .272, .01)], side, '@trim', .007, .006))
        r.append(patch([(-.2, .10), (sF + .3, .10), (sF + .3, .335), (-.2, .335)], sz, '@trim'))
        r.append(patch([(sR - .3, .10), (low.S + .2, .10), (low.S + .2, .350), (sR - .3, .350)], sz, '@trim'))
        r.append(patch([(-.735, .470), (1.000, .470), (1.000, .7275), (-.735, .7275)], side, 'M_kit', .0015, uv=side_text('police', g, -.735, 1.000, .470, .7275)))
        r.append(seam(low, [(-.745, .96), (-.745, .46, .14), (-.68, .290, .07), (.240, .290, .06), (.240, .96)], top='both'))
        r.append(seam(low, [(.248, .290), (.62, .290, .08), (.80, .50, .12), (1.01, .74, .14), (1.01, .97)], top='end'))
        for y in (.120, .890):
            r.append(pad(rrect(y, .815, .175, .050, .024), side, 'M_paint', -.012, .009))
        # 前脸：弯嘴格栅、保险杠饰条
        r.append(pad([(-.44, .375, .05), (.44, .375, .05), (.50, .500, .05), (-.50, .500, .05)], front, 'M_kit', -.022, .012,
                     uv=atlas.decal('mesh', (-.42, 0, .36), X, Z, .84, .17)))
        r.append(hood_seam(low, sh, .690, .05))
        # 车尾
        r.append(pad(rrect(.615, .735, .125, .290, .055), rear, '@trim', .007, .008))
        r.append(pad(rrect(0, .620, .50, .170, .03), rear, '@trim', -.012, .009))
        r.append(rear_seam(low, [(.480, .92), (.480, .490, .06), (-.05, .490)]))
        if g < 0:
            r.append(groove(side(circle(1.36, .800, .066, 14)), .0045, .010, closed=True))
        return r + [a1[1], a2[1]]
    edge = lower(c, low, regs, vlines=[k * low.H, b0 * low.H], creases=[k * low.H, b0 * low.H])
    xh, yh = low.P([(sh, low.V)])[0][:2]

    def dregs(g):
        return [patch([(-.06, -1.085), (.34, -1.065), (.56, -.98, .06), (.64, -.86), (.64, -.3), (-.06, -.3)], lambda q: arr(q), '@trim', -.004),
                patch([(-.03, -1.490), (.275, -1.490), (.275, -1.366), (-.03, -1.366)], lambda q: arr(q), 'M_kit', .0015,
                      uv=atlas.decal('police_small', (-.275, -1.490, 0), X, Y, .55, .124)),
                groove(arr([(xh, yh), (xh + .055, -1.40), (xh + .075, -1.12), (xh + .060, -.93)]), .0055, .012), ring_hole(gl)]
    deck(c, low, edge, top, dregs, gx=(.14, .32), gy=[-1.68, -1.56, -1.24, -1.14])

    dlo = [(-.705, 1.026, .04), (1.115, 1.042, .12), (.985, 1.372, .13), (-.312, 1.372, .07)]
    panes = [[(-.625, 1.056, .03), (.205, 1.063, .02), (.205, 1.343, .025), (-.292, 1.343, .05)],
             [(.275, 1.064, .02), (1.050, 1.071, .09), (.952, 1.343, .10), (.275, 1.343, .025)]]
    ws = [(-.585, 1.005, .06), (.585, 1.005, .06), (.520, 1.358, .07), (-.520, 1.358, .07)]
    rw = [(-.500, 1.075, .07), (.500, 1.075, .07), (.450, 1.330, .08), (-.450, 1.330, .08)]
    cabin(c, gl, roof, panes, ws, rw, lambda g: [patch(dlo, gl.side, '@trim'), patch(inset(ws, -.024), gl.front, '@trim'),
                                                 patch(inset(rw, -.022), gl.rear, '@trim')], zf=.31, low=low, xin=.47, gy=np.arange(-.3, 1.3, .3))
    chassis(c, low, .47)

    # 圆灯、雾灯、护杠
    p, _, _, n = low.frame(low.front([(.560, .605)]))
    d = unit(n * .55 + arr([0, -1, .06]) * .45)
    c.both(lathe_dir(round_lamp(.098, depth=.10, dome=.028), p - d * .004, d))
    p, _, _, n = low.frame(low.front([(.575, .430)]))
    c.both(lathe_dir(round_lamp(.036, 'M_turn', '@trim', 12, .010, .05, .008), p, unit(n + arr([0, -1, 0]))))
    y0 = float(low.P(low.front([(.0, .43)]))[0, 1])
    bar_ = [(-.36, y0 + .10, .300), (-.36, y0 - .070, .330), (-.36, y0 - .095, .560), (-.30, y0 - .100, .610), (.30, y0 - .100, .610), (.36, y0 - .095, .560),
            (.36, y0 - .070, .330), (.36, y0 + .10, .300)]
    c.add(tube(bar_, .019, 8, '@trim', caps=False), strut((-.355, y0 - .078, .400), (.355, y0 - .078, .400), .014, 8, '@trim', caps=False))
    plates(c, low, 'p_police', .485, .620, front=.112, rear=-.008, back=True)
    c.both(rbox(.030, .040, .024, 0, '@trim', 0, skip='-y +y').move(.120, y0 - .098, .424))
    c.both(lens(low, 'rear', rrect(.615, .795, .096, .130, .040), 'M_tail', .004, .012, .003, uv=lamp_fit('rib')))
    c.both(lens(low, 'rear', rrect(.615, .690, .096, .060, .020), 'M_turn', .004, .012, .003))
    c.both(lens(low, 'rear', rrect(.615, .628, .096, .040, .016), 'M_head', .004, .012, .003))
    c.both(lens(low, 'rear', rrect(.50, .400, .12, .026, 0), 'M_tail', -.001, .008, .002))
    c.both(lens(low, 'side', rrect(-.850, .800, .060, .024, 0), 'M_turn', -.002, .009, .003))
    p, _ = on(low, 0, .722, rear=True)
    c.add(rbox(.26, .030, .022, .007, '@steel').move(0, p[1] + .006, .724))
    handles(c, low, (.120, .890), .815, 'M_paint', .155)
    c.both(side_mirror('@trim', .160, .115, .085, arm=.060).move(.668, -.560, 1.050))
    for a, b in (((.08, .975), (.36, 1.130)), ((-.44, .975), (-.16, 1.130))):
        c.add(wiper(gl, a, b, (.27, .22)))
    c.add(wiper(gl, (0, 1.062), (.17, 1.165), (.14, .14), rear=True))
    # 长条警灯：红、字牌、蓝
    s = rbox(1.10, .240, .036, .012, '@trim').move(0, 0, .055)
    for x in (.40, -.40):
        s += rbox(.05, .16, .05, .008, '@trim', skip='-z').move(x, 0, .022)
    s += rbox(.325, .215, .088, .030, 'M_beacon_a', 1, skip='-z').move(.375, 0, .116)
    s += rbox(.325, .215, .088, .030, 'M_beacon_b', 1, skip='-z').move(-.375, 0, .116)
    s += rbox(.420, .170, .082, .010, '@trim', 1, skip='-z').move(0, 0, .113)
    for g in (1, -1):
        s += slab(rrect(0, 0, .395, .0635, 0), .003, 0, 'M_sign', '@trim', uv=atlas.fit('led_police', True)).at((0, -g * .0845, .114), g * X, Z)
    c.add(s.move(0, .10, 1.500))
    c.add(shark('M_paint', .13, .05, .05).move(0, 1.02, 1.470))
    c.add(dash(1.20, -.540, .965, d=.36, wheel_x=.34, wheel_dy=.150))
    c.both(seat(.50, '@seatd', '@dgrey').move(.34, -.215, .31))
    c.add(bench(1.10, '@seatd', '@dgrey').move(0, .640, .31))
    c.wheels(wheel(R, .185, 'alloy5', rim='@rim', acc='@rimk', ratio=.67), yf, yr, .690, zc=R)
    c.lamps2((.560, -1.72, .605), '#FFF3D6', 10, 'head')
    c.lamps2((.615, 1.78, .76), '#FF5A4E', 2, 'tail')
    c.lamp((.375, .10, 1.62), '#FF4B44', 6, 'beacon')
    c.lamp((-.375, .10, 1.62), '#4C8DFF', 6, 'beacon')
    c.sit((.34, .02, .58), who='driver')
    c.sit((-.34, .02, .58))
    c.meta['paints'] = ['#F9FAFE', '#DCEBFA', '#E4E8F1', '#D8F1E5', '#FFF1C9']
    f = Far(c, xw=W)
    f.shell(low, [(0, .14, '@trim'), (.14, 1, 'M_paint'), (1, None, 'M_paint')], deck=top)
    f.shell(gl, [(0, 1, 'M_paint'), (1, None, 'M_paint')], f.cols(gl, mid=False), deck=roof).glass(gl, panes, ws, rw)
    f.tile(low, 'side', [(-.735, .470), (1.000, .470), (1.000, .7275), (-.735, .7275)], 'M_kit', uv=lambda g: side_text('police', g, -.735, 1.000, .470, .7275))
    f.tile(low, 'front', circle(.545, .660, .095, 6), 'M_head').screen(low, 'front', [(0, .375), (.44, .375), (.50, .50), (0, .50)], '@trim').rect(low, 'rear', .615, .755, .10, .22, 'M_tail')
    f.box(.740, -.560, 1.050, .16, .085, .115, '@trim', both=True)
    f.box(.330, .100, 1.610, .44, .17, .115, 'M_beacon_a', '-z').box(-.330, .100, 1.610, .44, .17, .115, 'M_beacon_b', '-z').box(0, .100, 1.610, .22, .16, .11, '@trim', '-z -x +x')
    return c


CARS = dict(car_kei=car_kei, car_sedan=car_sedan, car_taxi=car_taxi, car_police=car_police)
