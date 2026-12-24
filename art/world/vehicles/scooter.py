# -*- coding: utf-8 -*-
"""送餐小摩托：踏板车身、圆灯、风挡，尾箱是「饭团快送」。"""
import math

import numpy as np

import atlas
from geo import TAU, Soup, arr, circle, cyl, fillet, lathe, lerp, rbox, rot, rrect, slab, soften, spline, strut, sweep, torus, tube, unit
from far import Far
from parts import X, Y, Z, Car, lamp_fit, lathe_dir, loft, numplate, panel, round_lamp


def ring(cy, cz, w, h, r=.4, n=16, tilt=0.0, sq=2.6):
    """车身截面：超椭圆，在 xz 平面里，tilt 绕 x 轴前倾。"""
    a = np.linspace(0, TAU, n, endpoint=False) + math.pi / n
    x = w / 2 * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** (2 / sq)
    z = h / 2 * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** (2 / sq)
    t = math.radians(tilt)
    return np.stack([x, cy - z * math.sin(t), cz + z * math.cos(t)], 1)


def moto_wheel(R=.235, W=.095, n=26):
    """小轮：原点在轮心，轴向 X，五辐铸轮加刹车盘。"""
    h, ri = W / 2, R * .60
    s = lathe([(ri, -h * .62), (R - .030, -h), (R - .008, -h * .62), (R, 0), (R - .008, h * .62), (R - .030, h), (ri, h * .62)], n,
              mats=['@tire', '@tread', '@tread', '@tread', '@tread', '@tire'], crease=60)
    for g in (1, -1):
        q = lathe([(ri + .004, h * .60), (ri - .014, h * .66), (ri - .020, .0)], 16, mats=['@rim', '@rimd'], crease=50)
        s += q if g > 0 else q.scale(1, 1, -1)
    for i in range(5):
        s += rbox(ri - .030, .024, .034, .007, '@rim', 1, skip='-x +x').move((ri + .010) / 2 + .004, 0, 0).rot('z', 72 * i + 18)
    s += lathe([(0, -.050), (.030, -.050), (.040, -.032), (.040, .032), (.030, .050), (0, .050)], 9, '@rimd', crease=40)
    s += lathe([(.036, .036), (.088, .036), (.088, .040), (.036, .040)], 14, '@steel2', crease=20)
    return s.rot('y', 90)


def fillet_ring(q, n):
    """把一圈截面点减到 n 个。"""
    return [q[int(i * len(q) / n)] for i in range(n)]


def scooter():
    c = Car('scooter', (.20, .70, 1.10))
    c.reach = .16
    R, yf, yr = .235, -.640, .620
    P = 'M_paint'
    # 头管方向（后倾 26°），前叉、把立都沿着它
    d = unit([0, .44, .90])
    ax = arr([0, yf, R])

    def on_axis(t, y=0.0):
        return ax + d * t + arr([0, y, 0])
    # 前叉、挡泥板
    for g in (1, -1):
        c.add(tube([(g * .072, yf, R), (g * .072, *on_axis(.20)[1:]), (g * .060, *on_axis(.34)[1:])], [.020, .020, .024], 7, '@steel'))
        c.add(cyl(.026, .030, 9, '@steel2', .004).rot('y', 90).move(-.015 + g * .072, yf, R))
    a = np.radians(np.linspace(-62, 62, 9))
    sec = fillet([(-.066, -.040, .010), (.066, -.040, .010), (.062, .006, .030), (-.062, .006, .030)], True, 40)
    path = [(0, yf + (R + .042) * math.sin(t - .30), R + (R + .042) * math.cos(t - .30)) for t in a]
    q = sweep(sec, path, up=[(0, math.sin(t - .30), math.cos(t - .30)) for t in a], mat=P, scale=[.50, .82, .95, 1, 1, 1, .96, .84, .52])      # 两头收窄
    c.add(q)
    # 护腿板：上窄下宽、往前鼓
    rs = []
    # (高度, 两侧前缘 y, 正中往前鼓多少, 宽, 内侧厚度)：中段像鸟喙一样包住前叉立管，下面收回去给前轮让位
    for z, y, bow, w, t in ((.300, -.268, .030, .330, .050), (.390, -.318, .050, .410, .060), (.480, -.352, .070, .445, .070), (.525, -.366, .172, .455, .074),
                            (.640, -.384, .150, .445, .080), (.755, -.392, .118, .395, .078), (.850, -.385, .080, .300, .066)):
        n = 9
        u = np.linspace(-1, 1, n)
        f = np.stack([u * w / 2, y - bow * (1 - np.abs(u) ** 2.0), np.full(n, z)], 1)
        b = np.stack([u[::-1] * w / 2 * .95, y + t * (.30 + .70 * (1 - np.abs(u[::-1]) ** 4)), np.full(n, z)], 1)
        rs.append(np.vstack([f, b]))
    c.add(loft(rs, P, crease=48, cap0=True, cap1=True))
    # 护腿板内侧的灰色内衬
    # 正面徽章、转向灯
    c.add(slab(rrect(0, 0, .092, .092, .046), .008, .002, 'M_kit', '@steel', uv=atlas.fit('b_scooter'), step=30).at((0, -.529, .620), X, unit([0, .14, 1])))
    for g in (1, -1):
        c.add(lathe_dir(round_lamp(.031, 'M_turn', '@steel2', 11, .012, .04, .008), arr([g * .150, -.442, .705]), unit([g * .65, -1, .05])))
    # 踏板、底梁
    c.add(sweep(fillet([(-.165, -.045, .02), (.165, -.045, .02), (.185, .006, .02), (.165, .022, .012), (-.165, .022, .012), (-.185, .006, .02)], True, 45),
                [(0, -.335, .300), (0, -.10, .282), (0, .120, .282), (0, .200, .300)], mat=P))
    def floor_z(y):
        return float(np.interp(y, [-.335, -.10, .120, .200], [.322, .304, .304, .322]))
    c.add(sweep([(-.150, -.004), (.150, -.004), (.147, .006), (-.147, .006)], [(0, y, floor_z(y)) for y in (-.290, -.10, .110)], mat='@rubber'))
    for i in range(6):
        y = -.250 + i * .062
        c.add(rbox(.270, .012, .010, 0, '@dgrey', 0, skip='-z -x +x').move(0, y, floor_z(y) + .007))
    c.add(rbox(.180, .560, .090, .020, '@trim', 1).move(0, -.060, .225))
    # 车身后段：座下到尾部
    body = [ring(.130, .400, .260, .240, tilt=-14), ring(.190, .470, .310, .360, tilt=-10), ring(.300, .505, .345, .390, tilt=-2), ring(.460, .535, .355, .350),
            ring(.620, .575, .330, .270, tilt=4), ring(.780, .615, .270, .190, tilt=8), ring(.880, .640, .180, .115, tilt=10)]
    c.add(loft(body, P, crease=60, cap0=True, cap1=True, flip=True))
    # 侧面装饰条、进气口
    for g in (1, -1):
        pts = [(g * .180, .250, .430), (g * .187, .450, .470), (g * .176, .620, .520), (g * .150, .760, .565)]
        c.add(sweep([(-.022, -.013), (.005, -.013), (.005, .013), (-.022, .013)] if g > 0 else [(-.005, -.013), (.022, -.013), (.022, .013), (-.005, .013)], pts, mat='@steel'))
    # 坐垫
    seat = [ring(.092, .682, .130, .050, tilt=30), ring(.112, .694, .205, .092, tilt=20), ring(.180, .706, .270, .118, tilt=6), ring(.340, .716, .312, .124), ring(.470, .738, .316, .128, tilt=-8),
            ring(.570, .764, .296, .118, tilt=-4), ring(.632, .772, .210, .072)]
    c.add(loft(seat, '@brown', crease=70, cap0=True, cap1=True, flip=True))
    c.add(sweep([(-.004, -.006), (.004, -.006), (.004, .006), (-.004, .006)], [(g * .5 * w, y, z) for g, w, y, z in
                 ((1, .30, .590, .728), (1, .322, .470, .702), (1, .318, .340, .682), (1, .276, .180, .676), (1, .200, .108, .672), (0, 0, .078, .670),
                  (-1, .200, .108, .672), (-1, .276, .180, .676), (-1, .318, .340, .682), (-1, .322, .470, .702), (-1, .30, .590, .728))], mat='@cream', caps=False))
    # 尾架
    for g in (1, -1):
        c.add(tube([(g * .110, .560, .700), (g * .125, .700, .765), (g * .125, .980, .785)], .012, 7, '@steel'))
    for y in (.740, .860, .960):
        c.add(strut((-.125, y, .772 + (y - .74) * .06), (.125, y, .772 + (y - .74) * .06), .010, 6, '@steel', caps=False))
    # 送餐箱
    bx, by, bz, bw, bd, bh = 0, .800, .800, .440, .440, .430
    c.add(rbox(bw, bd, bh, .032, '@yellow', 2).move(0, by, bz + bh / 2))
    c.add(rbox(bw + .014, bd + .014, .030, .010, '@trim', 1).move(0, by, bz + .315))
    for g in (1, -1):
            s = slab(rrect(0, 0, .266, .266, .016), .003, 0, 'M_kit', '@yellow', uv=atlas.fit('onigiri'), step=46)
            c.add(s.at((g * (bw / 2 - .0005), by, bz + .150), g * Y, Z))
    c.add(slab(rrect(0, 0, .266, .266, .016), .003, 0, 'M_kit', '@yellow', uv=atlas.fit('onigiri_back'), step=46).at((0, by + bd / 2 - .0005, bz + .150), -X, Z))
    for x in (-.110, .110):
        c.add(rbox(.036, .014, .060, .004, '@steel2').move(x, by + bd / 2 + .008, bz + .322))
    c.add(rbox(.380, .010, .022, .003, 'M_tail', skip='-y').move(0, by + bd / 2 + .002, bz + .400))
    c.add(rbox(bw - .06, bd - .06, .024, 0, '@trim', 0, skip='+z').move(0, by, bz - .008))
    # 车头罩、大灯、仪表
    h0 = on_axis(.735)
    head = [ring(h0[1] - .105, h0[2] + .000, .150, .130, tilt=-12), ring(h0[1] - .085, h0[2] + .002, .215, .185, tilt=-10), ring(h0[1] - .010, h0[2] + .010, .235, .205, tilt=-6),
            ring(h0[1] + .060, h0[2] + .022, .200, .160, tilt=0), ring(h0[1] + .090, h0[2] + .026, .140, .100)]
    c.add(loft(head, P, crease=60, cap1=True, flip=True))
    c.add(lathe_dir(round_lamp(.082, n=16, dome=.026, depth=.05), arr([0, h0[1] - .108, h0[2] + .002]), unit([0, -1, -.06])))
    up = unit([0, -.80, .55])
    o = arr([0, h0[1] + .055, h0[2] + .098]) + np.cross(-X, up) * .004
    c.add(slab(rrect(0, 0, .120, .070, .020), .006, .002, 'M_kit', '@trim', uv=atlas.fit('dials')).at(o, -X, up), rbox(.136, .084, .064, .006, '@trim', 1).at(o - np.cross(-X, up) * .028, -X, up))
    c.add(tube([on_axis(.33), on_axis(.60), on_axis(.70)], [.045, .036, .032], 10, '@trim'))
    # 车把、握把、刹车杆、后视镜
    for g in (1, -1):
        p = [(g * .080, h0[1] + .010, h0[2] + .030), (g * .190, h0[1] + .015, h0[2] + .070), (g * .335, h0[1] + .080, h0[2] + .072)]
        c.add(tube(p, .012, 8, '@steel'))
        u = unit(arr(p[2]) - arr(p[1]))
        c.add(tube([arr(p[2]) - u * .105, arr(p[2]) + u * .012], .018, 9, '@rubber'))
        c.add(rbox(.050, .046, .040, .010, '@trim').move(g * .205, h0[1] + .026, h0[2] + .070))
        c.add(tube([(g * .205, h0[1] + .008, h0[2] + .074), (g * .270, h0[1] + .010, h0[2] + .070), (g * .340, h0[1] + .030, h0[2] + .064)], .006, 5, '@steel2'))
        m = arr([g * .285, h0[1] + .015, h0[2] + .255])
        c.add(tube([(g * .200, h0[1] + .020, h0[2] + .085), (g * .235, h0[1] + .012, h0[2] + .180), m + [-g * .02, .004, -.030]], .006, 6, '@trim'))
        c.add(lathe([(0, -.030), (.034, -.022), (.048, .0), (.048, .010)], 12, '@trim', crease=70).scale(1.15, .92, 1).at(m, -X, Z, Y))
        c.add(lathe([(.0477, 0), (0, .001)], 12, '@mirror').scale(1.15, .92, 1).at(m + [0, .009, 0], -X, Z, Y))
    # 小风挡
    pts = []
    for z, w, y in ((.0, .140, 0), (.075, .180, .012), (.160, .184, .034), (.225, .160, .054), (.262, .112, .068), (.274, .050, .073)):
        u = np.linspace(-1, 1, 7)
        pts.append(np.stack([u * w, h0[1] - .100 + y + .070 * np.abs(u) ** 2, np.full(7, h0[2] + .085 + z)], 1))
    g_ = loft(pts, 'M_glass', closed=False, crease=80)
    c.out['glass'].join(g_, Soup().add(g_.c[0][0][:, ::-1] + [0, .004, 0], -g_.c[0][1][:, ::-1], 'M_glass'))
    edge = [tuple(q[0]) for q in pts] + [tuple(q[6]) for q in pts[::-1]]
    c.add(tube(edge, .005, 4, '@trim'))
    for g in (1, -1):      # 风挡支架
        c.add(strut((g * .080, h0[1] - .020, h0[2] + .070), (g * .108, h0[1] - .058, h0[2] + .118), .008, 4, '@trim'))
    # 尾灯、牌照、后挡泥
    c.add(rbox(.150, .040, .060, .014, 'M_tail', 1, skip='-y').move(0, .895, .640))
    for g in (1, -1):
        c.add(lathe_dir(round_lamp(.026, 'M_turn', '@trim', 10, .010, .05, .008), arr([g * .115, .868, .636]), unit([g * .45, 1, 0])))
    c.add(numplate('p_scooter', .200, .100, back=True).at((0, .912, .462), -X, unit([0, -.21, 1])))
    c.add(sweep([(-.075, -.006), (.075, -.006), (.075, .006), (-.075, .006)], [(0, .640, .580), (0, .830, .575), (0, .888, .530), (0, .928, .345)], up=(0, .6, .8), mat='@trim'))
    # 发动机、排气管、减震、支架
    c.add(rbox(.130, .420, .170, .040, '@trim', 2).move(.075, .440, .290), cyl(.085, .060, 12, '@dgrey', .012).rot('y', 90).move(.115, .560, .270))
    c.add(cyl(.060, .050, 10, '@steel2', .010).rot('y', 90).move(.120, .330, .290))
    c.add(tube([(-.06, .250, .235), (-.115, .330, .205), (-.135, .450, .235)], .018, 8, '@steel2'))
    c.add(lathe([(0, 0), (.030, .004), (.050, .040), (.052, .300), (.036, .345), (.022, .345), (0, .325)], 12, mats=['@steel', '@steel', '@steel', '@steel2', '@gap', '@gap'], crease=40)
          .rot('x', -78).move(-.140, .430, .235))
    c.add(rbox(.010, .190, .070, .004, '@steel2').rot('x', 12).move(-.196, .600, .280))
    c.add(strut((-.105, .640, .270), (-.120, .600, .540), .014, 8, '@steel2'))
    c.add(tube([(-.105 + .030 * math.cos(t), .638 - .0062 * t * .55 + .030 * math.sin(t) * .3, .300 + .0105 * t) for t in np.linspace(0, 16, 16)], .006, 3, '@red'))
    c.add(tube([(.060, .140, .230), (.120, .190, .060), (.150, .200, .010)], .010, 6, '@steel2'), rbox(.050, .060, .010, .002, '@steel2').move(.155, .200, .006))
    c.add(strut((-.070, yr, R), (.080, yr, R), .016, 8, '@dgrey'), strut((-.074, yf, R), (.074, yf, R), .012, 8, '@dgrey'))
    c.move('A_wheel_f', moto_wheel(R), (0, yf, R))
    c.move('A_wheel_r', moto_wheel(R), (0, yr, R))
    c.lamp((0, h0[1] - .14, h0[2]), '#FFF3D6', 8, 'head')
    c.lamp((0, .93, .64), '#FF5A4E', 1.5, 'tail')
    c.sit((0, .340, .772), who='driver')
    c.meta['box'] = (.355, 1.235, -.918, 1.035)
    c.meta['paints'] = ['#8CC4EC', '#F2F3F7', '#F6C65A', '#F2948A', '#93D3B4', '#F4A6BC']
    f = Far(c, wheels=False)
    for y in (yf, yr):
        for g in (1, -1):
            f.add(lathe([(R, 0), (R - .03, .045), (0, .045)], 8, mats=['@tread', '@tire'], crease=40).rot('y', 90 * g).move(0, y, R),
                  lathe([(R * .6, .055), (0, .055)], 8, '@rim').rot('y', 90 * g).move(0, y, R))
    f.add(loft([fillet_ring(q, 8) for q in body[::2]], P, crease=70, cap0=True, cap1=True, flip=True), loft([fillet_ring(q, 8) for q in seat[1::2]], '@brown', crease=70, cap0=True, cap1=True, flip=True))
    f.add(loft([[r_[i] for i in (0, 4, 8, 9, 17)] for r_ in rs[::2]], P, crease=40, cap1=True), loft([fillet_ring(q, 8) for q in head[1:4]], P, crease=70, cap0=True, cap1=True, flip=True))
    f.box(0, -.08, .275, .34, .56, .07, P).box(.03, .46, .28, .26, .42, .17, '@trim').box(0, by, bz + bh / 2, bw, bd, bh, '@yellow')
    for g in (1, -1):
        f.add(slab(rrect(0, 0, .266, .266, 0), .002, 0, 'M_kit', uv=atlas.fit('onigiri')).at((g * (bw / 2 + .006), by, bz + .150), g * Y, Z))
        f.add(strut((g * .072, yf, R), (g * .06, -.45, .60), .022, 4, '@steel', caps=False), strut((g * .08, h0[1], h0[2] + .04), (g * .34, h0[1] + .08, h0[2] + .072), .016, 4, '@rubber', caps=False))
        f.box(g * .285, h0[1] + .015, h0[2] + .255, .10, .03, .09, '@trim')
    f.add(slab(rrect(0, 0, .266, .266, 0), .002, 0, 'M_kit', uv=atlas.fit('onigiri_back')).at((0, by + bd / 2 + .006, bz + .150), -X, Z))
    f.add(lathe([(.085, 0), (0, .02)], 8, 'M_head').at((0, h0[1] - .125, h0[2]), X, Z, -Y)).box(0, .895, .640, .15, .04, .06, 'M_tail').box(0, -.72, .44, .12, .34, .03, P)
    return c


CARS = dict(scooter=scooter)
