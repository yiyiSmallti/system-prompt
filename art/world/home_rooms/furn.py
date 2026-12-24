"""家具：本地坐标，正面朝 -Y，底在 z=0。靠墙的家具背面在 y=0，其余原点在中心。"""
import math
import random

import numpy as np

from geo import *
from props import *


def B(x0, y0, z0, x1, y1, z1, col=None, r=.006, skip='', tone=None, g=None, cell=None):
    if cell is None and max(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)) > .5:
        cell = .42                                  # 大面加几道分段，AO 只暗在角上，不会整片发灰
    p = box(x0, y0, z0, x1, y1, z1, r, skip, cell, col)
    return wd(p, tone, g) if tone else p


def knob(col='black', r=.011):
    return Grp([cyl(r * .5, .016, 8, col=col).rx(90), cyl(r, .010, 10, .003, col=col, bottom=True).rx(90).move(0, -.014)])


def bar(w, col='black', d=.026, r=.005, vert=False):
    """拉手：中心在原点，贴着 y=0 的门板"""
    a = Grp([tube([(-w / 2, 0, 0), (-w / 2, -d, 0), (w / 2, -d, 0), (w / 2, 0, 0)], r, 6, col=col)])
    return a.ry(90) if vert else a


# ------------------------------------------------------------ 卧室

def bed(W=1.36, L=2.15):
    """床：床头在 +Y。原点在床体中心（不含床头柜），床垫面高约 .50"""
    g = Grp()
    w, l = W / 2, L / 2
    for s in (-1, 1):
        g.add(B(s * w, -l, .15, s * (w - .035), l, .35, tone='oak', g='y', r=.008))
        g.add(B(s * w - s * .07, -l + .02, 0, s * w - s * .002, -l + .09, .15, tone='oak', g='z', r=.006))
    g.add(B(-w, -l - .035, .10, w, -l, .47, tone='oak', g='x', r=.012))
    g.add(B(-w + .06, -l - .041, .17, w - .06, -l - .034, .40, tone='walnut', g='x', r=.004, skip='n'))
    g.add(B(-w + .035, -l, .20, w - .035, l, .27, col='latte', r=0, skip='wesn'))
    g.add(sf(prism(rrect(W - .08, L - .02, .07, 4), .27, .50, .035, ang=70), 'sheet', .8, 'xy'))
    # 床头：带一格的收纳床头板
    y0, y1, H = l, l + .21, .93
    g.add(B(-w, y0, 0, w, y0 + .022, .60, tone='oak', g='x', r=.004))
    g.add(B(-w, y0, .60, -w + .028, y1, H, tone='oak', g='z'), B(w - .028, y0, .60, w, y1, H, tone='oak', g='z'))
    g.add(B(-w - .012, y0 - .012, H, w + .012, y1 + .004, H + .026, tone='oak', g='x', r=.008))
    g.add(B(-w + .028, y0 + .022, .60, w - .028, y1, .622, tone='oak', g='x', skip='we'))
    g.add(B(-w + .002, y1 - .012, 0, w - .002, y1 - .001, H, tone='oak', g='x', r=.003, skip='n'))
    g.add(B(-.012, y0 + .012, .622, .012, y1 - .012, H, tone='oak', g='z', skip='tb'))
    g.add(bookrow(-w + .05, -.05, .13, (.18, .23), random.Random(5), .8).move(0, y0 + .035, .622))
    g.add(tex(cbox(.20, y0 + .09, .622, .19, .10, .13, .008, 'b', col='mint'), 'tissue')[0:2])
    g.add(pet('water', 'ice', .030, .20, empty=False).move(.42, y0 + .09, .622))
    return g


def duvet(seed=0, flat=(.35, -.425)):
    """乱糟糟的被子：从床尾盖到腰，右上角掀开翻出浅色里子，右边垂下来盖住床沿。

    原点在床垫面中心，床尾朝 -Y；flat 是放手机的地方，那一小块压平"""
    nu, nv = 34, 32
    w, x0, r, side = .722, -.655, .065, .29
    ridge = lambda x, y, k: 1 - abs(2 * float(noise2(np.array(x), np.array(y), seed + k)) - 1)
    P, Hh = np.zeros((nu + 1, nv + 1, 3)), np.zeros((nu + 1, nv + 1))
    for i in range(nu + 1):
        s = x0 + (w - x0 + side) * i / nu                  # 横向弧长：左边贴墙，右边垂下来
        for j in range(nv + 1):
            t = j / nv
            top = .33 + .30 * (.5 - s / 1.4) + .045 * math.sin(s * 7)      # 上沿斜着掀开
            y = -1.066 + (top + 1.066) * t
            if s < w - r:
                x, z, nx, nz = s, 0, 0, 1
            else:
                a = min((s - w + r) / r, math.pi / 2)
                x, z = w - r + r * math.sin(a), -r + r * math.cos(a) - max(0, s - w + r - r * math.pi / 2)
                nx, nz = math.sin(a), math.cos(a)
            wx = s + .16 * float(noise2(np.array(s * 2.6 + 3), np.array(y * 2.6), seed + 9))
            f1 = ridge(wx * 2.5 + y * 1.5 + 3, y * 1.9 - wx * 1.1 + 7, 0) ** 3.2
            f2 = ridge(wx * 5.2 - y * 3.1 + 1, y * 4.0 + wx * 2.2 + 2, 4) ** 2.4
            f3 = ridge(wx * 1.6 - y * 2.3 + 5, y * 1.2 + wx * 1.4 + 4, 7) ** 4
            k = min(1.0, math.hypot(s - flat[0], y - flat[1]) / .26) ** 1.6
            edge = min(1, max(0, (s - x0) / .16) ** .5) * min(1, (t * 9) ** .5) * min(1, (1 - t) * 8 + .5)
            hang = s > w - r
            h = .009 + edge * (.046 + (.120 * f1 + .046 * f2 + .085 * f3) * (.10 + .90 * k)) * (.40 if hang else 1)
            if hang:
                h += (.020 * math.sin(y * 15 + 1.0) + .010 * math.sin(y * 31)) * min(1, (s - w + r) / .2) + .012
            Hh[i, j] = h
            P[i, j] = np.array([x, y, z]) + np.array([nx, 0, nz]) * h
    p = sfg(P, 'duvet', .9)
    p.sh = cavity(Hh, 12, .62)
    if face_normals(p.v, p.f)[0][:, 2].sum() < 0:
        p.flip()
    g = Grp([p.both(.008)])
    # 被头翻折：一条鼓起来的浅色里子
    m = 26
    Q = np.zeros((m + 1, 8, 3))
    for i in range(m + 1):
        k = round(i / m * nu)
        e, b = P[k, -1], P[k, -5]
        d = e - b
        d[2] *= .3
        d /= np.linalg.norm(d) + 1e-9
        out = np.array([0, 0, 1.0]) if P[k, -1, 0] < w - .03 else np.array([.9, 0, .43])
        wid = .16 + .07 * math.sin(i * .35 + 1) + .12 * max(0, i / m - .5)
        for j in range(8):
            u = j / 7
            a = math.pi * min(1, u * 2.6)
            back = max(0, u - .385) / .615 * wid
            kk = np.interp(back, (0, wid + .001), (nv, nv - wid / np.linalg.norm(P[k, -1] - P[k, -2]).clip(.02)))     # 贴着下面的被面走
            j0 = int(min(nv - 1, max(0, math.floor(kk))))
            base = P[k, j0] + (P[k, j0 + 1] - P[k, j0]) * (kk - j0)
            c = base + d * (.032 * math.sin(a)) + out * (.032 * (1 - math.cos(a)) * .8 + .008 + .010 * math.sin(back * 24 + i * .8) * min(1, u * 2) - .030 * max(0, u - .86) / .14)
            Q[i, j] = c
    q = sfg(Q, 'sheet', .8)
    if face_normals(q.v, q.f)[0][:, 2].sum() < 0:
        q.flip()
    g.add(q.both(.004))
    return g


def desk(W=1.55, D=.65, H=.72):
    """书桌：背靠 y=0。白腿橡木面，左边（-X）带三个抽屉"""
    g = Grp()
    w = W / 2
    g.add(B(-w, -D, H - .032, w, 0, H, tone='oak', g='x', r=.007))
    for x in (-w + .05, w - .05):
        for y in (-D + .06, -.06):
            g.add(cbox(x, y, 0, .042, .042, H - .032, .006, 't', col='white'))
        g.add(B(x - .018, -D + .08, H - .085, x + .018, -.08, H - .034, col='white', r=.004))
    g.add(B(-w + .07, -.075, .30, w - .07, -.050, .335, col='white', r=.005))
    g.add(B(-w + .07, -D + .05, H - .085, w - .07, -D + .072, H - .034, col='white', r=.004))
    x0, x1 = -w + .085, -w + .485                         # 抽屉柜
    g.add(B(x0, -D + .055, .05, x1, -.09, H - .088, col='cream', r=.006))
    for i, (a, b) in enumerate(((.42, .625), (.24, .412), (.06, .232))):
        g.add(B(x0 + .006, -D + .034, a, x1 - .006, -D + .056, b, tone='cream', g='x', r=.005, skip='n'))
        g.add(bar(.12, 'black').move((x0 + x1) / 2, -D + .034, b - .045))
    for x in (x0 + .04, x1 - .04):
        for y in (-D + .10, -.14):
            g.add(cyl(.02, .05, 8, col='graph').move(x, y))
    return g


def monitor(W=.58, H=.335):
    g = Grp()
    g.add(B(-W / 2, -.016, .10, W / 2, .012, .10 + H, col='black', r=.006))
    g.add(quad(W - .018, H - .030, SUV['pc'], 'M_screen').move(0, -.0172, .10 + H / 2 + .006))
    g.add(B(-W * .32, .012, .14, W * .32, .034, .06 + H, col='ink', r=.012))
    g.add(tube([(0, .05, .012), (0, .052, .16), (0, .034, .24)], (.020, .018, .020), 8, col='silver'))
    g.add(prism(rrect(.22, .17, .04, 4, 0, .03), 0, .012, .004, col='silver'))
    return g


def desklamp(c0=(0, 0), j1=(.02, .42), j2=(-.44, .60), head=(-.50, .47)):
    """黑色摇臂台灯：在 xz 平面里伸臂。返回零件和灯头位置"""
    g = Grp()
    x0, z0 = c0
    g.add(cyl(.022, .055, 12, .003, col='black', bottom=True).move(x0, 0, z0 - .018), cbox(x0, 0, z0 - .055, .055, .045, .022, .004, col='black'))
    a, b, c = np.array([x0, 0, z0 + .035]), np.array([j1[0], 0, j1[1]]), np.array([j2[0], 0, j2[1]])
    for s in (-.011, .011):
        g.add(tube([a + (0, s, 0), b + (0, s, 0)], .0045, 6, col='black'))
        g.add(tube([b + (0, s, 0), c + (0, s, 0)], .0045, 6, col='black'))
    for q in (a, b, c):
        g.add(cyl(.015, .040, 10, .003, col='graph', bottom=True).rx(90).move(q[0], .020, q[2]))
    for u, v in ((a, b), (b, c)):                       # 拉簧
        d = v - u
        n = 15
        P = [u + d * (.10 + .30 * i / n) + np.array([d[2], 0, -d[0]]) / np.linalg.norm(d) * (.020 + .004 * (i % 2)) for i in range(n + 1)]
        g.add(tube(P, .0022, 4, col='silver'))
    h = np.array([head[0], 0, head[1]])
    d = h - c
    ang = math.degrees(math.atan2(d[0], -d[2]))
    sh = Grp([lathe([(.030, .115), (.036, .100), (.040, .075), (.088, -.012), (.090, -.020)][::-1], 20, col='black', edge=(0,)),
              lathe([(.030, .115), (0, .120)], 20, col='black'),
              lathe([(.088, -.020), (.080, -.006), (.036, .070), (0, .078)], 20, col='bulb').mat('M_lamp_desk'),
              ball(.030, .030, .036, 12, 7, 'bulb').mat('M_lamp_desk').move(0, 0, .018)])
    g.add(sh.ry(-ang * .72).move(*(c + d * .62)))
    g.add(tube([c, c + d * .30], .009, 7, col='black'))
    return g, h


def officechair(seat=.45, col='slate', pad='denim'):
    g = Grp()
    for i in range(5):
        a = math.tau * i / 5 + .3
        c, s = math.cos(a), math.sin(a)
        g.add(tube([(0, 0, .105), (c * .16, s * .16, .092), (c * .285, s * .285, .070)], (.026, .020, .014), 6, col='graph'))
        g.add(cyl(.027, .040, 10, .005, col='black', bottom=True).rx(90).rz(math.degrees(a) + 35).move(c * .285 + s * .02, s * .285 - c * .02, .027))
    g.add(cyl(.030, .09, 10, col='graph').move(0, 0, .08), cyl(.018, seat - .18, 10, col='chrome').move(0, 0, .13))
    g.add(cbox(0, .02, seat - .065, .20, .24, .025, .006, col='graph'))
    g.add(prism(rrect(.49, .47, .12, 5), seat - .045, seat - .030, 0, col='graph', bottom=True))
    P = cushion(.50, .48, .075, .13, pad, 4, .006)
    P.v[:, 2] -= .035 * np.clip((-P.v[:, 1] - .12) / .12, 0, 1) ** 2         # 前沿往下弯
    g.add(P.move(0, 0, seat - .055))
    for h, c, sg in ((.050, pad, 1), (.022, col, -1)):                          # 靠背：前面软垫，后面硬壳
        b = cushion(.46, .50, h, .11, c, 4, .006)
        b.v[:, 0] *= 1 - .10 * (b.v[:, 1] / .5 + .5)
        b.rx(90) if sg > 0 else b.rx(-90)                                          # 软垫朝 -Y，硬壳朝 +Y
        b.v[:, 1] += -.050 * (b.v[:, 0] / .23) ** 2
        g.add(b.rx(-11).move(0, .285, seat + .345))
    g.add(tube(curve([(0, .06, seat - .05), (0, .26, seat - .03), (0, .325, seat + .12), (0, .335, seat + .30)], 8), .017, 7, col='graph'))
    for s in (-1, 1):
        g.add(tube(curve([(s * .16, .03, seat - .055), (s * .29, .03, seat - .03), (s * .295, .03, seat + .14)], 7), .011, 6, col='graph'))
        g.add(cbox(s * .295, -.01, seat + .14, .055, .24, .026, .010, col='black'))
    return g


def hoodie_on_back(seat=.45, col='cardi'):
    """搭在办公椅靠背上的连帽外套：贴着靠背的形状走，前面短、后面长"""
    tilt = math.tan(math.radians(11))
    yc = lambda x, z: .285 + (z - seat - .345) * tilt - .050 * (x / .23) ** 2
    top = seat + .345 + .262
    P = []
    for u in np.linspace(-1, 1, 11):
        x = u * .205
        zt = top - .030 * abs(u) ** 3
        col_ = []
        for t in np.linspace(0, 1, 6):                      # 后片：从下摆往上
            z = zt - .47 * (1 - t) + .010 * math.sin(u * 7 + 1) * (1 - t)
            col_.append((x * (1.10 - .10 * t), yc(x, z) + .050 + .012 * math.sin(u * 9) * (1 - t), z))
        col_.append((x, yc(x, zt) - .005, zt + .020))
        for t in np.linspace(0, 1, 4):                      # 前片
            z = zt - .008 - .17 * t + .012 * math.sin(u * 5) * t
            col_.append((x * (1 + .03 * t), yc(x, z) - .068 - .004 * math.sin(u * 8) * t, z))
        P.append(col_)
    p = sheet(np.array(P), col, 80)
    fn, _ = face_normals(p.v, p.f)
    if fn[:, 2].sum() < 0:
        p.flip()
    g = Grp([p.both(.007)])
    H = []                                                   # 垂在背后的帽子
    for u in np.linspace(-1, 1, 9):
        H.append([(u * .135 * (1 - .35 * t * t), yc(0, top) + .055 + .075 * math.sin(math.pi * min(1, .12 + t * .80)) * (1 - u * u * .75), top + .012 - .215 * t * (1 - .35 * u * u)) for t in np.linspace(0, 1, 6)])
    q = sheet(np.array(H), col, 80)
    if face_normals(q.v, q.f)[0][:, 1].sum() < 0:
        q.flip()
    g.add(q.both(.006))
    for s in (-1, 1):                                        # 两只袖子垂在两侧
        C = curve([(s * .185, yc(.18, top) + .02, top - .025), (s * .232, yc(.2, top - .1) + .050, top - .14), (s * .222, yc(.2, top - .3) + .066, top - .33), (s * .205, yc(.2, top - .5) + .060, top - .50)], 7)
        g.add(tube(C, np.linspace(1, .72, 7), 8, col=col, flat=(.062, .098)))
        g.add(tube([C[-1] + (0, 0, .004), C[-1] + (-.002 * s, 0, -.042)], .70, 8, col='graph', flat=(.064, .100)))
    return g


def bookshelf(W=.88, D=.32, H=2.02):
    g = Grp()
    w = W / 2
    t = .024
    for s in (-1, 1):
        g.add(B(s * w, -D, 0, s * (w - t), 0, H - t, tone='oak', g='z', r=.004))
    g.add(B(-w - .006, -D - .006, H - t, w + .006, 0, H + .004, tone='oak', g='x', r=.006))
    g.add(B(-w + t, -.010, .06, w - t, -.004, H - t, col='sand', r=0, skip='wentb'))
    g.add(B(-w + t, -D + .02, 0, w - t, -D + .035, .06, tone='oak', g='x', r=0, skip='webn'))
    zs = [.06, .44, .82, 1.17, 1.50, 1.80]
    for z in zs[:-1]:
        g.add(B(-w + t, -D + .004, z, w - t, -.010, z + .020, tone='oak', g='x', r=.003, skip='wen'))
    r = random.Random(21)
    S = lambda i: zs[i] + .020
    a, b = -w + t + .006, w - t - .006
    g.add(bookrow(a, a + .52, .22, (.255, .33), r, .98, False).move(0, -D + .025, S(0)))            # 大开本、画集
    g.add(carton(.24, .22, .17, None, None, False, 'linen', tape='mint').move(b - .13, -D + .15, S(0)))
    g.add(bookrow(a, b, .20, (.215, .285), r, .72).move(0, -D + .03, S(1)))
    g.add(tex(cbox(b - .10, -D + .14, S(1), .13, .15, .165, .004, 'b', col='navy'), 'gamebox'))
    g.add(bookrow(a + .19, b, .17, (.185, .25), r, .95).move(0, -D + .035, S(2)))
    g.add(tex(cbox(a + .09, -D + .13, S(2), .10, .12, .13, .004, 'b', col='green'), 'gamebox'))
    g.add(bookrow(a, a + .40, .16, (.17, .225), r, .97).move(0, -D + .04, S(3)))
    g.add(bookstack([3, 17, 26, 8], r).rz(90).move(a + .53, -D + .15, S(3)))
    g.add(whale_plush('whale').scale(.42).rz(80).move(a + .53, -D + .15, S(3) + .118))
    g.add(framed('framesea', .20, .14).rx(-12).move(b - .12, -D + .16, S(3)))
    g.add(bookrow(a + .30, b, .15, (.17, .235), r, .90).move(0, -D + .045, S(4)))
    g.add(camera('ink', 'silver').rz(-14).move(a + .13, -D + .15, S(4)))
    return g


def framed(name, w, h, col='oakpal', t=.018, stand=True):
    """小相框：底边在 z=0"""
    b = .014
    g = Grp([quad(w - 2 * b + .002, h - 2 * b + .002, HUV[name]).move(0, -t * .55, h / 2)])
    for s in (-1, 1):
        g.add(B(s * w / 2, -t, 0, s * (w / 2 - b), 0, h, col=col, r=.003))
        g.add(B(-w / 2 + b, -t, h - b if s > 0 else 0, w / 2 - b, 0, h if s > 0 else b, col=col, r=.003, skip='we'))
    g.add(B(-w / 2 + b, -.002, b, w / 2 - b, 0, h - b, col='tan', r=0, skip='wetbs'))
    if stand:
        g.add(B(-.02, 0, 0, .02, .006, h * .7, col='tan', r=.001).rx(-14).move(0, .0, 0))
    return g


def camera(body='ink', top='silver', lens=.045):
    g = Grp()
    g.add(B(-.066, -.028, 0, .066, .022, .062, col=body, r=.010))
    g.add(B(-.066, -.028, .058, .066, .022, .080, col=top, r=.008))
    g.add(B(-.022, -.030, .078, .022, .016, .100, col=top, r=.008))
    g.add(cyl(.009, .012, 10, .002, col='graph').move(.045, -.002, .079), cyl(.012, .008, 12, .002, col='graph').move(-.045, 0, .079))
    g.add(cyl(.031, lens, 16, .004, col='black').rx(90).move(0, -.026, .036))
    g.add(lathe([(.0322, 0), (.0322, .008)], 16, col='green').rx(90).move(0, -.040, .036))
    g.add(disc(.0262, HUV['lensglass'], 16).rx(90).move(0, -.0262 - lens - .0004, .036))
    return g


def lens(L, r, tag, ring=None, hood=False):
    """立着的镜头，镜片朝上斜一点；前面一张手写标签"""
    g = Grp()
    g.add(lathe([(r * .80, 0), (r * .84, .004), (r * .84, .016), (r * .94, .020)], 18, col='silver'))
    a = lathe([(r * .94, .020), (r * .96, L * .42)], 18)
    g.add(wrap_uv(a, 'lensring'))
    g.add(lathe([(r * .96, L * .42), (r, L * .47), (r, L * .80), (r * 1.04, L * .84), (r * 1.06, L - .004), (r * 1.02, L), (r * .84, L), (r * .80, L - .014)], 18, col='lens', edge=(4,)))
    if ring:
        g.add(lathe([(r * 1.085, L * .87), (r * 1.085, L * .92)], 18, col=ring))
    d = r * .82
    g.add(disc(d, HUV['lensglass'], 18).move(0, 0, L - .012))
    if hood:
        g.add(lathe([(r * 1.06, L), (r * 1.26, L + .045), (r * 1.20, L + .045), (r * 1.02, L)], 18, col='black', edge=(1,)))
    g.add(card(.062, .0226, HUV[tag], .0012).rx(-28).move(0, -r - .020, .011))
    return g


def chest(W=.80, D=.42, H=.76):
    """三屉矮柜"""
    g = Grp()
    w = W / 2
    g.add(B(-w, -D + .018, .10, w, 0, H - .028, tone='cream', g='x', r=.006))
    g.add(B(-w - .010, -D - .006, H - .028, w + .010, 0, H, tone='oak', g='x', r=.007))
    for i in range(3):
        a = .115 + i * .205
        g.add(B(-w + .012, -D, a, w - .012, -D + .019, a + .195, tone='cream', g='x', r=.005, skip='n'))
        for s in (-1, 1):
            g.add(knob('brass').move(s * .22, -D, a + .10))
    for s in (-1, 1):
        for y in (-D + .06, -.05):
            g.add(cyl(.013, .10, 8, r2=.019, col='oakpal').move(s * (w - .06), y))
    return g


def wardrobe(W=1.40, D=.62, H=2.08):
    """衣柜：左门关着，右门推开一半，里面挂着校服"""
    g = Grp()
    w, t = W / 2, .024
    for s in (-1, 1):
        g.add(B(s * w, -D, .07, s * (w - t), 0, H - t, tone='oak', g='z', r=.005))
    g.add(B(-w - .008, -D - .012, H - t, w + .008, 0, H + .004, tone='oak', g='x', r=.007))
    g.add(B(-w, -D + .03, 0, w, 0, .07, tone='oak', g='x', r=.004, skip='bn'))
    g.add(B(-w + t, -D + .01, .07, w - t, 0, .092, tone='oak', g='x', r=0, skip='we'))
    g.add(B(-w + t, -.012, .092, w - t, -.004, H - t, col='linen', r=0, skip='wentb'))
    dw = W / 2 + .01                                              # 两扇推拉门：都停在左半边，露出右半边
    for k, (x, y, c) in enumerate(((-w + t, -D + .042, 'cream'), (-w + t + .16, -D + .006, 'cream'))):
        g.add(B(x, y, .10, x + dw, y + .022, H - t - .008, tone='cream', g='z', r=.004))
        for a, b in ((.16, .98), (1.04, H - .11)):                # 浅浅的门芯线
            g.add(B(x + .05, y - .004, a, x + dw - .05, y + .002, b, tone='cream', g='z', r=.003, skip='n'))
        g.add(cbox(x + dw - .028 if k else x + .028, y - .001, .92, .022, .010, .20, .003, col='brass'))
    x0 = -w + t + .16 + dw                                        # 露出来的格子
    g.add(tube([(-w + t, -D * .52, 1.80), (w - t, -D * .52, 1.80)], .013, 8, col='chrome'))
    g.add(B(x0 - .06, -D + .07, .56, w - t, -.012, .580, tone='oak', g='x', r=.003, skip='wen'))
    r = random.Random(8)
    items = [('shirt', 'white', .60), ('shirt', 'white', .58), ('cardi', None, .50), ('sky', None, .52), ('navy', None, .60)]
    for i, (c, cuff, sl) in enumerate(items):
        q = shirt(c, .42, .66, sl, True, i, slim=.05, lo=True)
        g.add(q.scale(1, .55, 1).rz(82 + r.uniform(-7, 7)).move(x0 + .06 + i * .088, -D * .52, 1.80 - .001))
    g.add(necktie('tie').rz(80).move(x0 + .045, -D * .52 - .16, 1.74))
    g.add(carton(.30, .34, .22, None, None, False, 'mint', tape='white').move(x0 + .19, -.26, .092))
    g.add(Grp([crumple(.34, .30, .12, 4, 'lilac', 8)]).move(x0 + .20, -.28, .580))
    g.add(Grp([crumple(.30, .26, .10, 7, 'linen', 8)]).move(x0 + .22, -.30, .665))
    return g


def curtainrod(L, col='graph'):
    """窗帘杆：中心在原点，沿 x，墙在 +Y"""
    g = Grp([tube([(-L / 2, 0, 0), (L / 2, 0, 0)], .013, 10, col=col)])
    for s in (-1, 1):
        g.add(ball(.024, .024, .024, 10, 6, col).move(s * (L / 2 + .012), 0, 0))
        g.add(B(s * (L / 2 - .06) - .012, -.010, -.012, s * (L / 2 - .06) + .012, .11, .012, col=col, r=.004))
    return g


def ring(r=.021, t=.0032, col='graph'):
    a = np.linspace(0, math.tau, 8, endpoint=False)
    return tube([(0, r * math.cos(x), r * math.sin(x)) for x in a], t, 3, closed=True, col=col)


def aircon(W=.80, D=.22, H=.28):
    g = Grp()
    pf = [(-D, .06), (-D, H - .05), (-D + .035, H), (0, H), (0, 0), (-D * .55, 0)]
    P = np.array(pf)
    b = prism([(y, z) for y, z in P], -W / 2, W / 2, .008, col='white', bottom=True)
    b.lin(np.array([[0, 0, 1.0], [1, 0, 0], [0, 1, 0]]))
    g.add(b)
    g.add(B(-W / 2 + .02, -D - .004, .075, W / 2 - .02, -D + .006, H - .055, col='cloud', r=.004, skip='n'))
    g.add(Part([(-W / 2 + .04, -D + .008, .052), (W / 2 - .04, -D + .008, .052), (W / 2 - .04, -D * .58, .004), (-W / 2 + .04, -D * .58, .004)], [(3, 2, 1, 0)], col='slate').move(0, -.004, -.004))
    g.add(Part([(-W / 2 + .05, -D - .010, .030), (W / 2 - .05, -D - .010, .030), (W / 2 - .05, -D * .74, .004), (-W / 2 + .05, -D * .74, .004)], [(3, 2, 1, 0)], col='white').both(.004).move(0, -.006, -.010))
    g.add(cbox(W / 2 - .07, -D - .005, .11, .030, .004, .008, .001, col='green'))
    return g


# ------------------------------------------------------------ 客厅、餐厅

def sofa(W=1.78, D=.86, seat=.42):
    """三人沙发：背在 +Y"""
    g = Grp()
    w = W / 2
    T = lambda p, a='xz', s=.5: sf(p, 'sofa', s, a)
    for x in (-w + .07, w - .07):
        for y in (-D / 2 + .07, D / 2 - .07):
            g.add(cyl(.016, .13, 8, r2=.024, col='oakpal').move(x, y))
    g.add(T(B(-w + .02, -D / 2 + .03, .12, w - .02, D / 2 - .02, .27, r=.02)))
    for s in (-1, 1):                                             # 扶手
        a = prism(rrect(D - .02, .46, .075, 5), -.075, .075, .025, bottom=True)
        a.lin(np.array([[0, 0, 1.0], [1, 0, 0], [0, 1, 0]])).move(s * (w - .075), 0, .355)
        g.add(T(a, 'yz'))
    iw = W - .30
    for i in range(2):                                            # 坐垫
        c = cushion(iw / 2 - .006, D - .22, seat - .262 - .010, .07, None, 5, .014).move((i - .5) * iw / 2, -.09, .262)
        g.add(T(c, 'xy'))
        b = cushion(iw / 2 - .006, .40, .17, .09, None, 5, .030)
        b.rx(90).rx(-10).move((i - .5) * iw / 2, D / 2 - .125, seat + .215)
        g.add(T(b, 'xz'))
    bk = prism(rrect(W - .10, .60, .08, 5), 0, .15, .03, bottom=True).rx(90).rx(-7).move(0, D / 2 - .02, .47)
    g.add(T(bk, 'xz'))
    return g


def coffeetable(W=.95, D=.52, H=.36):
    g = Grp()
    g.add(wd(prism(rrect(W, D, .12, 6), H - .030, H, .008, bottom=True), 'oak', 'x'))
    g.add(wd(prism(rrect(W - .16, D - .14, .07, 5), .12, .136, .004, bottom=True), 'oak', 'x'))
    for x in (-1, 1):
        for y in (-1, 1):
            g.add(wd(tube([(x * (W / 2 - .07), y * (D / 2 - .06), 0), (x * (W / 2 - .11), y * (D / 2 - .09), H - .03)], (.013, .019), 8), 'oak', 'z'))
    return g


def tvboard(W=1.90, D=.40, H=.44):
    """电视柜：中间开放格，两边门"""
    g = Grp()
    w, t = W / 2, .022
    g.add(B(-w, -D, H - .028, w, 0, H, tone='walnut', g='x', r=.006))
    g.add(B(-w, -D + .012, .11, w, 0, .133, tone='walnut', g='x', r=.004))
    for x in (-w, -w * .34, w * .34 - t, w - t):
        g.add(B(x, -D + .010, .133, x + t, 0, H - .028, tone='walnut', g='z', r=.003, skip='tb'))
    g.add(B(-w + t, -.010, .133, w - t, -.004, H - .028, col='brown', r=0, skip='wentb'))
    for s in (-1, 1):
        a, b = (-w + t + .003, -w * .34 - .003) if s < 0 else (w * .34 + .003, w - t - .003)
        g.add(B(a, -D + .001, .137, b, -D + .020, H - .032, tone='cream', g='x', r=.004, skip='n'))
        n = 11
        for i in range(n):                                        # 竖条格栅门
            x = a + (b - a) * (i + .5) / n
            g.add(B(x - .010, -D - .008, .150, x + .010, -D + .002, H - .045, tone='cream', g='z', r=.003, skip='n'))
        for y in (-D + .06, -.06):
            g.add(cyl(.013, .11, 8, r2=.019, col='choco').move(s * (w - .12), y))
    g.add(B(-w * .34 + t, -D + .03, .275, w * .34 - t, -.010, .290, tone='walnut', g='x', r=.002, skip='we'))
    return g


def tv(W=1.10, H=.63):
    g = Grp()
    g.add(B(-W / 2, -.020, .07, W / 2, .012, .07 + H, col='black', r=.005))
    g.add(quad(W - .022, H - .030, SUV['tv'], 'M_screen').move(0, -.0212, .07 + H / 2 + .005))
    g.add(B(-W * .36, .012, .14, W * .36, .042, .03 + H, col='ink', r=.014))
    for s in (-1, 1):
        g.add(tube([(s * W * .30, -.11, .008), (s * W * .30, 0, .075), (s * W * .30, .11, .008)], .008, 6, col='black'))
    return g


def gamepad(col='white'):
    g = Grp()
    pts = [(-.030, .022), (.030, .022), (.062, .018), (.078, -.018), (.074, -.050), (.056, -.046), (.034, -.020), (-.034, -.020), (-.056, -.046), (-.074, -.050), (-.078, -.018), (-.062, .018)]
    g.add(prism(pts[::-1], .004, .030, .009, col=col, bottom=True))
    for s in (-1, 1):
        g.add(cyl(.009, .012, 10, .002, col='graph').move(s * .026, -.012, .030))
    for x, y, c in ((.050, .010, 'red'), (.060, 0, 'yellow'), (.050, -.010, 'green'), (.040, 0, 'blue')):
        g.add(cyl(.0042, .004, 7, col=c).move(x, y, .030))
    g.add(cbox(-.050, 0, .029, .020, .007, .004, .001, col='graph'), cbox(-.050, 0, .029, .007, .020, .0042, .001, col='graph'))
    return g


def dtable(W=1.30, D=.80, H=.72):
    g = Grp()
    g.add(wd(prism(rrect(W, D, .06, 5), H - .032, H, .008, bottom=True), 'oak', 'x'))
    w, d = W / 2 - .09, D / 2 - .09
    for x in (-1, 1):
        for y in (-1, 1):
            g.add(wd(tube([(x * (w + .03), y * (d + .03), 0), (x * w, y * d, H - .03)], (.018, .027), 10), 'oak', 'z'))
        g.add(B(x * w - .012, -d, H - .10, x * w + .012, d, H - .034, tone='oak', g='y', r=.003, skip='sn'))
        g.add(B(-w, x * d - .012, H - .102, w, x * d + .012, H - .034, tone='oak', g='x', r=.003, skip='we'))
    return g


def dchair(col='white', cush='cushion', seat=.43):
    """餐椅：正面朝 -Y（坐着的人看 -Y）"""
    g = Grp()
    g.add(prism(rrect(.42, .40, .08, 3), seat - .025, seat, .008, col=col, bottom=True))
    if cush:
        g.add(cushion(.39, .37, .038, .08, cush, 3, .008).move(0, 0, seat))
    for s in (-1, 1):
        g.add(tube([(s * .19, -.18, 0), (s * .165, -.155, seat - .02)], (.012, .016), 8, col=col))
        g.add(tube(curve([(s * .20, .205, 0), (s * .175, .175, seat - .02), (s * .178, .200, seat + .20), (s * .165, .240, seat + .40)], 6), .013, 6, col=col))
        g.add(tube([(s * .180, -.170, .18), (s * .186, .188, .18)], .008, 6, col=col))
    bk = tube(curve([(-.180, .236, seat + .37), (-.09, .272, seat + .385), (.09, .272, seat + .385), (.180, .236, seat + .37)], 7), 1, 8, col=col, flat=(.024, .085))
    g.add(bk)
    for x in (-.08, 0, .08):
        g.add(tube([(x, .19, seat - .01), (x * 1.02, .262, seat + .36)], .007, 6, col=col))
    return g


def pendant(L=.95, col='mint'):
    """餐桌吊灯：原点在天花板上"""
    g = Grp()
    g.add(cyl(.048, .025, 14, .004, col='white', bottom=True).move(0, 0, -.025), tube([(0, 0, -.02), (0, 0, -L)], .004, 5, col='graph'))
    a = [(.215, -.165), (.205, -.125), (.160, -.060), (.085, -.018), (.028, 0), (.024, .045), (0, .048)]
    g.add(lathe(a, 24, col=col, edge=(0,)).move(0, 0, -L))
    g.add(lathe([(.030, -.006), (.085, -.024), (.158, -.066), (.202, -.128), (.212, -.165)], 24, col='sun').mat('M_lamp_ceiling').move(0, 0, -L))
    g.add(ball(.042, .042, .050, 12, 8, 'bulb').mat('M_lamp_ceiling').move(0, 0, -L - .085))
    return g


def ceillight(r=.30):
    """圆形吸顶灯：原点在天花板上"""
    return Grp([lathe([(r + .022, 0), (r + .022, -.030), (r, -.040)][::-1], 22, col='white', edge=(0,)),
                lathe([(0, -.095), (r * .55, -.088), (r * .88, -.066), (r, -.034)], 22, col='bulb', ang=80).mat('M_lamp_ceiling')])


def downlight(r=.06):
    return Grp([lathe([(r * .76, -.002), (r, -.006), (r * 1.12, 0)], 12, col='white', edge=(0,)), lathe([(0, -.002), (r * .78, -.003)], 12, col='bulb').mat('M_lamp_ceiling')])


def floorlamp(h=1.52):
    """三脚落地灯。返回零件和灯位置"""
    g = Grp()
    for i in range(3):
        a = math.tau * i / 3 + .5
        g.add(wd(tube([(math.cos(a) * .25, math.sin(a) * .25, 0), (math.cos(a) * .012, math.sin(a) * .012, h - .33)], (.012, .015), 8), 'oak', 'z'))
    g.add(cyl(.030, .05, 12, .005, col='brass', bottom=True).move(0, 0, h - .37))
    g.add(tube([(0, 0, h - .33), (0, 0, h - .20)], .008, 6, col='brass'))
    a = [(.205, h - .30), (.150, h)]
    g.add(lathe(a, 24, col='sun', ang=60).mat('M_lamp_floor'))
    g.add(lathe(a[::-1], 24, col='sun', ang=60).mat('M_lamp_floor').scale(.985, .985, 1))
    for r, z in ((.205, h - .30), (.150, h)):
        t = np.linspace(0, math.tau, 24, endpoint=False)
        g.add(tube([(r * math.cos(x), r * math.sin(x), z) for x in t], .004, 3, closed=True, col='tan'))
    g.add(ball(.034, .034, .044, 10, 7, 'bulb').mat('M_lamp_floor').move(0, 0, h - .16))
    return g, h - .16


def lowcase(W=1.60, D=.32, H=.80):
    """两层矮书柜"""
    g = Grp()
    w, t = W / 2, .022
    g.add(B(-w - .006, -D - .006, H - .026, w + .006, 0, H, tone='oak', g='x', r=.006))
    g.add(B(-w, -D, .05, w, 0, .072, tone='oak', g='x', r=.004), B(-w + .02, -D + .03, 0, w - .02, -D + .045, .05, tone='oak', g='x', r=0, skip='wentb'))
    g.add(B(-w + t, -.010, .072, w - t, -.004, H - .026, col='sand', r=0, skip='wentb'))
    xs = [-w, -w / 3 - t / 2, w / 3 - t / 2, w - t]
    for x in xs:
        g.add(B(x, -D + .002, .072, x + t, 0, H - .026, tone='oak', g='z', r=.003, skip='tb'))
    for i in range(3):
        g.add(B(xs[i] + t, -D + .010, .405, xs[i + 1], -.010, .423, tone='oak', g='x', r=.002, skip='wen'))
    return g, [(xs[i] + t + .006, xs[i + 1] - .006) for i in range(3)]


def rugflat(W, D, cell, th=.012, m=10, rim='ice'):
    """薄地毯，一整张图；边缘包边"""
    n = 7
    x, y = np.linspace(-W / 2, W / 2, m + 1), np.linspace(-D / 2, D / 2, n + 1)
    X, Y = np.meshgrid(x, y, indexing='ij')
    e = np.minimum(1, np.minimum(W / 2 - np.abs(X), D / 2 - np.abs(Y)) / .02 + .35)
    p = sheet(np.stack([X, Y, th * e], -1), None, 75, uv=TH.surf_uv(cell), flip=False)
    if face_normals(p.v, p.f)[0][:, 2].sum() < 0:
        p.flip()
    p.m = 'M_surf'
    r = prism(rrect(W, D, .01, 1), 0, th * .36, 0, col=rim, top=False)
    return Grp([p, r])


def rugshag(W, D, seed=0, th=.030):
    """长毛地毯：表面起伏，边缘一圈毛穗"""
    r = random.Random(seed)
    nx, ny = max(6, int(W / .13)), max(6, int(D / .13))
    X, Y = np.meshgrid(np.linspace(-1, 1, nx + 1), np.linspace(-1, 1, ny + 1), indexing='ij')
    ed = np.clip(np.minimum((1 - np.abs(X)) * W / 2, (1 - np.abs(Y)) * D / 2) / .05, 0, 1)
    wob = .012 * np.sin(Y * 9 + 1) * (np.abs(X) > .98) + .012 * np.sin(X * 7) * (np.abs(Y) > .98)
    P = np.stack([X * W / 2 + wob * np.sign(X), Y * D / 2 + wob * np.sign(Y), .006 + th * ed ** .5 * (.75 + .5 * noise2(X * 5, Y * 9, seed))], -1)
    p = sfg(P, 'shag', .8)
    if face_normals(p.v, p.f)[0][:, 2].sum() < 0:
        p.flip()
    g = Grp([p])
    c = TH.surf_uv('shag')
    V, Fc, U = [], [], []

    def tuft(x, y, a, L, w, z):
        k = len(V)
        ca, sa = math.cos(a), math.sin(a)
        V.extend([(x - sa * w, y + ca * w, z), (x + sa * w, y - ca * w, z), (x + ca * L + sa * w * .3, y + sa * L - ca * w * .3, z * .25 + .002), (x + ca * L * .8 - sa * w * .5, y + sa * L * .8 + ca * w * .5, z * .5 + .004)])
        Fc.append((k + 0, k + 1, k + 2, k + 3))
        u, v = r.uniform(.05, .8), r.uniform(.05, .8)
        U.append([(c[0] + (u + du) * (c[2] - c[0]), c[1] + (v + dv) * (c[3] - c[1])) for du, dv in ((0, 0), (.05, 0), (.05, .12), (0, .12))])
    per = 2 * (W + D)
    n = int(per / .030)
    for i in range(n):
        s = (i + r.random()) / n * per
        if s < W: x, y, a = -W / 2 + s, -D / 2, -math.pi / 2
        elif s < W + D: x, y, a = W / 2, -D / 2 + s - W, 0
        elif s < 2 * W + D: x, y, a = W / 2 - (s - W - D), D / 2, math.pi / 2
        else: x, y, a = -W / 2, D / 2 - (s - 2 * W - D), math.pi
        tuft(x - math.cos(a) * .02, y - math.sin(a) * .02, a + r.uniform(-.6, .6), r.uniform(.035, .065), r.uniform(.008, .014), r.uniform(.016, .028))
    t = Part(V, Fc, 'M_surf', 60)
    t.uv = np.array(U)
    f, _ = face_normals(t.v, t.f)
    if f[:, 2].sum() < 0:
        t.flip()
    g.add(t)
    return g


# ------------------------------------------------------------ 厨房、卫生间、玄关

def fridge(W=.64, D=.66, H=1.78, col='mint'):
    g = Grp()
    w = W / 2
    g.add(B(-w, -D + .062, .035, w, 0, H, col=col, r=.018))
    for a, b in ((.045, .40), (.408, .77), (.778, H - .004)):
        g.add(B(-w + .002, -D, a, w - .002, -D + .056, b, col=col, r=.016, skip='n'))
    g.add(B(-w + .01, -D + .056, .045, w - .01, -D + .064, H - .01, col='slate', r=0, skip='sntb'))
    g.add(B(-w + .02, -D + .05, 0, w - .02, -.03, .04, col='graph', r=0, skip='t'))
    g.add(bar(.42, 'chrome', .034, .008, True).move(w - .055, -D, 1.10))
    for z in (.735, .365):
        g.add(bar(W - .16, 'chrome', .030, .007).move(0, -D, z))
    f = -D - .0015
    def paper(name, x, z, w_, a=0, mag=None, dz=None):
        q = decal(name, w_)
        h = np.ptp(q.v[:, 2])
        g.add(q.ry(a).move(x, f, z))
        if mag:
            g.add(cyl(.0125, .008, 12, .003, col=mag, bottom=True).rx(90).move(x + .004, f - .001, z + h * .40))
    paper('note_shop', -.175, 1.49, .115, 3, 'red')
    paper('flyer_ramen', .045, 1.515, .125, -4, 'yellow')
    paper('notice', -.155, 1.255, .150, -2, 'sky')
    paper('flyer_move', .060, 1.29, .115, 5, 'green')
    paper('coupon', -.15, 1.05, .10, 6, 'coral')
    paper('ph7', .045, 1.09, .075, -7, 'mustard')
    paper('note_trash', -.02, .60, .16, 2, 'white')
    g.add(card(.066, .049, HUV['magwhale'], .006, 'white').move(-.235, f, 1.665), card(.05, .05, HUV['stick3'], .001).ry(5).move(.165, f, 1.68))
    for x, z, c in ((-.04, 1.675, 'pink'), (.02, 1.69, 'green'), (.075, 1.665, 'amber'), (.17, 1.60, 'purple')):
        g.add(cyl(.011, .008, 5 if c == 'amber' else 12, .003, col=c, bottom=True).rx(90).move(x, f, z))
    return g


def worktop(L, D, H, sink=None):
    """台面：sink=(x0,x1,y0,y1) 处留水槽洞"""
    g = Grp()
    a, b, z0, z1 = -L / 2, L / 2, H - .038, H
    if not sink:
        g.add(B(a, -D - .012, z0, b, 0, z1, col='cloud', r=.006))
        return g
    x0, x1, y0, y1 = sink
    g.add(B(a, -D - .012, z0, x0, 0, z1, col='cloud', r=.006, skip='e'), B(x1, -D - .012, z0, b, 0, z1, col='cloud', r=.006, skip='w'))
    g.add(B(x0, -D - .012, z0, x1, y0, z1, col='cloud', r=.006, skip='we'), B(x0, y1, z0, x1, 0, z1, col='cloud', r=.006, skip='wen'))
    g.add(B(x0 + .001, y0 + .001, H - .20, x1 - .001, y1 - .001, H - .004, col='silver', r=0, skip='t', cell=9).flip())
    for q in ((x0 - .008, y0 - .008, x1 + .008, y0 + .006), (x0 - .008, y1 - .006, x1 + .008, y1 + .008), (x0 - .008, y0 + .006, x0 + .006, y1 - .006), (x1 - .006, y0 + .006, x1 + .008, y1 - .006)):
        g.add(B(q[0], q[1], H - .010, q[2], q[3], H + .003, col='chrome', r=.002, skip='b'))
    g.add(cyl(.028, .003, 14, col='chrome').move((x0 + x1) / 2, (y0 + y1) / 2, H - .199))
    return g


def basecab(L, D, H, units, col='sage', top=.038):
    """地柜：units=[(宽, 'door'|'drawers'|'double'|'oven'|'open')...] 从左到右"""
    g = Grp()
    a = -L / 2
    g.add(B(a, -D + .07, 0, -a, -D + .085, .09, col='choco', r=0, skip='webtn'))
    g.add(B(a, -D + .022, .09, -a, 0, H - top, col='linen', r=.003, skip='t'))
    x = a
    for w, k in units:
        x0, x1 = x + .002, x + w - .002
        f = lambda u0, u1, z0, z1: B(u0, -D, z0, u1, -D + .021, z1, col=col, r=.005, skip='n')
        zt, zb = H - top - .006, .095
        if k == 'door':
            g.add(f(x0, x1, zb, zt), bar(.13, 'brass', vert=True).move(x1 - .045, -D, zt - .12))
        elif k == 'double':
            m = (x0 + x1) / 2
            g.add(f(x0, m - .002, zb, zt), f(m + .002, x1, zb, zt))
            g.add(bar(.13, 'brass', vert=True).move(m - .035, -D, zt - .12), bar(.13, 'brass', vert=True).move(m + .035, -D, zt - .12))
        elif k == 'drawers':
            for z0, z1 in ((zb, zb + .29), (zb + .294, zb + .52), (zb + .524, zt)):
                g.add(f(x0, x1, z0, z1), bar(min(.22, w * .5), 'brass').move((x0 + x1) / 2, -D, z1 - .045))
        elif k == 'grill':
            g.add(f(x0, x1, zb, zt - .20), bar(.24, 'brass').move((x0 + x1) / 2, -D, zt - .245))
            g.add(B(x0, -D - .002, zt - .195, x1, -D + .021, zt, col='graph', r=.005, skip='n'))
            g.add(B(x0 + .14, -D - .006, zt - .165, x1 - .14, -D, zt - .045, col='black', r=.003, skip='n'), bar(w - .34, 'chrome').move((x0 + x1) / 2, -D - .004, zt - .035))
            for s in (x0 + .07, x1 - .07):
                g.add(cyl(.020, .016, 14, .004, col='silver', bottom=True).rx(90).move(s, -D - .001, zt - .10))
        x += w
    return g


def faucet():
    g = Grp([cyl(.026, .02, 14, .004, col='chrome')])
    g.add(tube(curve([(0, 0, .015), (0, 0, .16), (0, -.03, .235), (0, -.11, .262), (0, -.185, .235), (0, -.198, .19)], 16), .0115, 8, col='chrome'))
    g.add(cyl(.015, .035, 10, .003, col='chrome', bottom=True).move(0, -.198, .162))
    g.add(tube([(.018, 0, .055), (.05, 0, .062), (.095, -.006, .085)], (.010, .008, .007), 7, col='chrome'))
    return g


def kettle(col='coral'):
    g = Grp()
    g.add(lathe([(.075, 0), (.084, .008), (.082, .055), (.060, .100), (.042, .112), (0, .118)], 18, col=col, edge=(0,)))
    g.add(cyl(.011, .016, 10, .003, col='choco').move(0, 0, .116))
    g.add(tube(curve([(-.066, 0, .035), (-.105, 0, .070), (-.128, 0, .108)], 6), (.018, .016, .014, .012, .011, .010), 8, col=col))
    g.add(tube(curve([(-.040, 0, .105), (-.045, 0, .165), (.02, 0, .185), (.062, 0, .150), (.066, 0, .090)], 12), .0065, 7, col='choco'))
    return g


def saucepan(r=.09, h=.085, col='navy', lid=True):
    g = Grp([lathe([(r * .92, 0), (r, .008), (r, h), (r + .004, h + .003), (r - .004, h + .003), (r - .006, h * .7), (0, h * .7)], 20, col=col, edge=(2,))])
    if lid:
        g.add(lathe([(r + .002, h + .003), (r * .7, h + .018), (0, h + .024)], 20, col='glassy', ang=60), cyl(.012, .018, 10, .003, col='choco').move(0, 0, h + .022))
    g.add(tube([(r - .004, 0, h * .78), (r + .05, 0, h * .86), (r + .16, 0, h * .92)], (.010, .009, .012), 7, col='choco'))
    return g


def hood(W=.74, D=.52, top=1.30):
    """抽油烟机：顶到天花板由外面决定，原点在罩口底、背后"""
    g = Grp()
    w = W / 2
    P = [(-w, -D, 0), (w, -D, 0), (w, 0, 0), (-w, 0, 0), (-w, -D, .06), (w, -D, .06), (w, 0, .06), (-w, 0, .06), (-.15, -.30, .25), (.15, -.30, .25), (.15, 0, .25), (-.15, 0, .25)]
    F_ = [(0, 1, 5, 4), (1, 2, 6, 5), (3, 0, 4, 7), (4, 5, 9, 8), (5, 6, 10, 9), (7, 4, 8, 11)]
    g.add(Part(P, F_, ang=20, col='white'))
    g.add(Part([(-w, -D, 0), (w, -D, 0), (w, 0, 0), (-w, 0, 0)], [(3, 2, 1, 0)], col='silver'))
    g.add(B(-w + .10, -D + .08, -.006, w - .10, -.08, 0, col='steel', r=.002, skip='t'))
    g.add(B(-.15, -.30, .25, .15, 0, top, col='white', r=0, skip='btn'))
    for i in range(3):
        g.add(cyl(.009, .006, 8, .002, col='green' if i == 0 else 'silver').rx(90).move(.20 + i * .035, -D, .032))
    return g


def dishrack():
    g = Grp()
    g.add(prism(rrect(.42, .30, .03, 3), 0, .014, .004, col='ice'))
    for y in (-.13, .13):
        g.add(tube([(-.20, y, .015), (-.20, y, .11), (.20, y, .11), (.20, y, .015)], .0035, 5, col='chrome'))
    for x in (-.20, .20):
        g.add(tube([(x, -.13, .11), (x, .13, .11)], .0035, 5, col='chrome'))
    for i in range(9):
        x = -.17 + i * .040
        g.add(tube([(x, -.13, .020), (x, 0, .035), (x, .13, .020)], .002, 4, col='chrome'))
    for i, (r, c) in enumerate(((.105, 'white'), (.105, 'white'), (.095, 'ice'), (.085, 'cream'))):
        g.add(plate(r, c, None, 16).ry(80).move(-.15 + i * .040, 0, .125 if r > .1 else .112))
    g.add(bowl(.060, .050, 'navy').rx(180).rx(14).move(.09, -.05, .085), mug('sky', .038, .085).rx(180).move(.10, .075, .10))
    for i in range(4):
        g.add(tube([(.165 + i * .006, .095, .02), (.17 + i * .009, .105 + i * .004, .19)], .003, 5, col=('straw', 'choco', 'silver', 'silver')[i]))
    return g


def rack(W=1.00, D=.42, H=1.28):
    """厨房置物架：黑铁框橡木板"""
    g = Grp()
    w = W / 2
    for x in (-w + .012, w - .012):
        for y in (-D + .012, -.012):
            g.add(cbox(x, y, 0, .022, .022, H, .003, col='graph'))
    zs = [.10, .52, .90]
    for z in zs + [H - .012]:
        for y in (-D + .012, -.012):
            g.add(B(-w + .023, y - .008, z - .018, w - .023, y + .008, z, col='graph', r=.002, skip='we'))
        g.add(B(-w + .002, -D + .002, z, w - .002, -.002, z + .020, tone='oak', g='x', r=.004))
    return g, [z + .020 for z in zs + [H - .012]]


def microwave():
    g = Grp()
    g.add(tex(B(-.24, -.36, .012, .24, 0, .29, col='white', r=.010), 'microwave'))
    for s in (-1, 1):
        g.add(cbox(s * .19, -.31, 0, .03, .03, .014, .003, col='graph'), cbox(s * .19, -.05, 0, .03, .03, .014, .003, col='graph'))
    g.add(bar(.19, 'silver', .024, .006, True).move(.098, -.36, .15))
    return g


def cooker():
    g = Grp()
    b = prism(rrect(.26, .30, .09, 5), .010, .195, .022, col='white', bottom=True)
    g.add(b, prism(rrect(.235, .27, .085, 5, 0, .005), .195, .222, .018, col='cloud'))
    g.add(tex(cbox(0, -.146, .055, .118, .024, .072, .004, col='graph'), 'cooker'), cbox(0, -.146, .165, .05, .012, .018, .004, col='silver'))
    g.add(tube(curve([(-.125, .02, .16), (-.128, .02, .235), (0, .02, .262), (.128, .02, .235), (.125, .02, .16)], 12), 1, 6, col='silver', flat=(.012, .022)))
    return g


def toaster(col='coral'):
    g = Grp([prism(rrect(.27, .16, .045, 5), .012, .185, .025, col=col, bottom=True)])
    for y in (-.03, .03):
        g.add(cbox(0, y, .1835, .17, .022, .003, 0, col='graph'))
    g.add(cbox(0, -.035, .165, .10, .014, .055, .010, col='dough').move(0, .006, 0), cbox(.137, 0, .11, .014, .030, .012, .004, col='white'), cyl(.014, .012, 12, .003, col='white').ry(90).move(.133, -.035, .05))
    return g


def trashbin(col='white', lid='sage', mark=None, W=.25, D=.30, H=.52):
    g = Grp()
    a, b = rrect(W * .84, D * .84, .04, 4), rrect(W, D, .045, 4)
    n = len(a)
    V = [(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, (H - .06) * t) for t in (0, .16, .5, 1) for p, q in zip(a, b)]
    g.add(Part(V, [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(3) for i in range(n)], ang=60, col=col))
    g.add(prism(rrect(W + .012, D + .012, .05, 4), H - .065, H - .012, .012, col=lid, bottom=True))
    g.add(cbox(0, -D / 2 - .002, .012, .10, .05, .016, .005, col='graph'))
    if mark:
        g.add(decal(mark, .11).move(0, -D / 2 - .001 + .012, H * .62))
    return g


def wirebin(r=.13, h=.28, col='graph'):
    """纸篓，塞着纸团"""
    g = Grp([lathe([(r * .78, 0), (r, h), (r + .006, h + .004), (r - .006, h + .004), (r - .010, h * .5), (0, h * .5)], 18, col=col, edge=(2,))])
    rr = random.Random(7)
    for i in range(7):
        a, d = rr.uniform(0, 6.28), rr.uniform(0, r * .55)
        g.add(paperball(.045 * rr.uniform(.8, 1.15), i).move(d * math.cos(a), d * math.sin(a), h * .5 + .03 + rr.uniform(0, .075)))
    return g


def paperball(r=.035, seed=0, col='paper'):
    p = ball(r, r, r, 7, 5, col).smooth(12)
    rr = np.random.RandomState(seed + 5)
    p.v = p.v * rr.uniform(.72, 1.12, (len(p.v), 1))
    return p


def washer():
    """滚筒洗衣机"""
    g = Grp()
    W, D, H = .62, .62, .86
    w = W / 2
    g.add(B(-w, -D + .02, .03, w, 0, H, col='white', r=.022, cell=.21))
    g.add(B(-w + .02, -D, H - .115, w - .02, -D + .022, H - .015, col='cloud', r=.008, skip='n'))
    g.add(decal('washpanel', .32).move(.06, -D - .0015, H - .062))
    g.add(cbox(-.225, -D - .002, H - .098, .10, .012, .066, .004, 'n', col='white'))
    c = (0, -D + .02, .42)
    g.add(lathe([(.232, 0), (.236, .018), (.205, .040), (.165, .030), (.158, .010)], 28, col='silver', edge=(1,)).rx(90).move(*c))
    g.add(lathe([(.160, .012), (.120, .030), (0, .040)], 28, col='glassy', ang=80).rx(90).move(*c))
    g.add(cbox(.195, -D - .022, .40, .030, .016, .085, .005, col='white'))
    g.add(B(-w + .04, -D + .012, .055, -w + .20, -D + .022, .13, col='cloud', r=.003, skip='n'))
    for s in (-1, 1):
        g.add(cyl(.022, .03, 8, col='graph').move(s * .24, -.52), cyl(.022, .03, 8, col='graph').move(s * .24, -.08))
    return g


def basket(W=.42, D=.30, H=.26, col='latte'):
    g = Grp()
    a, b = rrect(W * .88, D * .86, .05, 4), rrect(W, D, .06, 4)
    n = len(a)
    for k in range(6):                                            # 一圈圈编条
        t0, t1 = k / 6, (k + .82) / 6
        f = lambda t: [(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, H * t) for p, q in zip(a, b)]
        V = f(t0) + f(t1)
        q = Part(V, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], ang=60, col=col if k % 2 else 'sand')
        g.add(q.both(.006))
    g.add(prism(a, 0, .004, 0, col=col))
    P = [(x, y, H) for x, y in b]
    g.add(tube(P, .008, 6, closed=True, col=col))
    return g


def shoecab(W=1.25, D=.40, H=.96):
    """鞋柜：四扇百叶门"""
    g = Grp()
    w = W / 2
    g.add(B(-w, -D + .02, .10, w, 0, H - .03, tone='cream', g='x', r=.004), B(-w, -D - .010, H - .03, w, 0, H, tone='oak', g='x', r=.006))
    g.add(B(-w + .01, -D + .05, 0, w - .01, -D + .06, .10, col='choco', r=0, skip='wentb'))
    n = 3
    for i in range(n):
        x0, x1 = -w + W * i / n + .003, -w + W * (i + 1) / n - .003
        g.add(B(x0, -D, .105, x1, -D + .021, H - .036, tone='cream', g='z', r=.004, skip='n'))
        for k in range(9):
            z = .17 + k * .078
            g.add(B(x0 + .045, -D - .006, z, x1 - .045, -D + .002, z + .052, tone='cream', g='x', r=.004, skip='n'))
        g.add(knob('brass', .010).move(x1 - .022 if i % 2 == 0 else x0 + .022, -D, .56))
    return g


def umbrella(col='navy', h=.86, clear=False):
    """收起来的伞，尖朝下"""
    g = Grp()
    g.add(lathe([(.004, 0), (.008, .06), (.030, .13), (.034, .30), (.024, .52), (.016, .60), (0, .605)], 10, col='foam' if clear else col, ang=30))
    g.add(tube([(0, 0, .58), (0, 0, h - .10)], .006, 6, col='chrome' if clear else 'choco'))
    g.add(tube(curve([(0, 0, h - .12), (0, 0, h - .03), (.022, 0, h), (.050, 0, h - .02), (.052, 0, h - .06)], 10), .0095, 7, col='white' if clear else 'tan'))
    g.add(tube([(.026, 0, .40), (-.012, .024, .40), (-.012, -.024, .40), (.026, 0, .40)], .0055, 5, col='white' if clear else 'ink'))
    return g


def umbstand(r=.10, h=.42, col='graph'):
    g = Grp([cyl(r, .02, 18, .004, col=col)])
    for z in (.18, h):
        a = np.linspace(0, math.tau, 18, endpoint=False)
        g.add(tube([(r * math.cos(t), r * math.sin(t), z) for t in a], .005, 5, closed=True, col=col))
    for i in range(6):
        t = i * math.tau / 6
        g.add(tube([(r * math.cos(t), r * math.sin(t), .01), (r * math.cos(t), r * math.sin(t), h)], .004, 5, col=col))
    return g


# ------------------------------------------------------------ 阳台

def acunit():
    g = Grp()
    W, D, H = .78, .29, .58
    g.add(B(-W / 2, -D, .05, W / 2, 0, .05 + H, col='white', r=.012, cell=.2))
    c = (-.12, -D, .05 + H / 2)
    g.add(disc(.222, HUV['fan'], 26).rx(90).move(c[0], c[1] - .0015, c[2]).ghost())
    for r in (.225, .16, .09):
        a = np.linspace(0, math.tau, 18, endpoint=False)
        g.add(tube([(c[0] + r * math.cos(t), c[1] - .016, c[2] + r * math.sin(t)) for t in a], .0035, 4, closed=True, col='silver'))
    for i in range(6):
        t = i * math.pi / 6
        y = c[1] - .010 - i * .0009
        g.add(tube([(c[0] - .225 * math.cos(t), y, c[2] - .225 * math.sin(t)), (c[0] + .225 * math.cos(t), y, c[2] + .225 * math.sin(t))], .003, 4, col='silver'))
    for i in range(6):
        g.add(cbox(.27, -D - .001, .16 + i * .06, .13, .004, .012, 0, 'n', col='slate'))
    for s in (-1, 1):
        g.add(cbox(s * .28, -D / 2, 0, .08, D + .04, .05, .010, col='cement'))
    g.add(cbox(W / 2 - .05, .0, .12, .08, .05, .12, .01, col='cloud'))
    return g


def sockhanger(seed=0):
    """晾袜子的圆盘夹：挂钩在原点"""
    r = random.Random(seed)
    g = Grp([tube(curve([(0, 0, -.10), (0, 0, -.03), (.018, 0, -.012), (.010, 0, .006), (-.010, 0, .004)], 9), .003, 5, col='chrome')])
    t = np.linspace(0, math.tau, 16, endpoint=False)
    for R_ in (.17, .09):
        g.add(tube([(R_ * math.cos(a), R_ * math.sin(a) * .8, -.17) for a in t], .005, 5, closed=True, col='sky'))
    for i in range(4):
        a = i * math.tau / 4 + .4
        g.add(tube([(0, 0, -.10), (.17 * math.cos(a), .136 * math.sin(a), -.17)], .0025, 4, col='chrome'))
    cs = ['white', 'white', 'navy', 'navy', 'sakura', 'mint', 'graph', 'yellow', 'white']
    for i in range(9):
        a = i * math.tau / 9
        x, y = .17 * math.cos(a), .136 * math.sin(a)
        g.add(cbox(x, y, -.205, .010, .016, .034, .002, col=('pink', 'sky', 'yellow')[i % 3]))
        L = r.uniform(.15, .19)
        P = curve([(0, 0, 0), (0, 0, -L * .6), (.012, 0, -L * .85), (.055, 0, -L)], 7)
        s = tube(P, (1, 1, .95, .95, 1, .9, .55), 7, col=cs[i], flat=(.022, .062))
        g.add(s.rz(math.degrees(a) + 90 + r.uniform(-15, 15)).move(x, y, -.195).sway(lambda v, z=-.195: .4 * np.clip((z - v[:, 2]) / .2, 0, 1)))
    return g


def sandal(col='sky', sole='navy'):
    g = Grp()
    L, W = .265, .10
    ts = np.linspace(0, 1, 9)
    hw = np.interp(ts, [0, .1, .35, .7, .9, 1], [.45, .8, .78, 1, .8, .35]) * W / 2
    P = [(w, L / 2 - t * L) for t, w in zip(ts, hw)]
    g.add(prism([(x, y) for x, y in P[::-1]] + [(-x, y) for x, y in P], 0, .024, .005, col=sole))
    A = []
    for t in (.48, .56, .66, .74):
        w = float(np.interp(t, ts, hw)) + .003
        A.append([(w * math.cos(a), L / 2 - t * L, .016 + .050 * math.sin(a)) for a in np.linspace(0, math.pi, 8)])
    g.add(sheet(np.array(A), col, 75).both(.005))
    return g


def wateringcan(col='mint'):
    g = Grp([lathe([(.075, 0), (.085, .006), (.075, .17), (.068, .17), (.068, .04), (0, .04)], 16, col=col, edge=(2,))])
    g.add(tube(curve([(-.07, 0, .05), (-.13, 0, .10), (-.20, 0, .20)], 7), np.linspace(.014, .010, 7), 7, col=col))
    g.add(lathe([(.010, 0), (.026, .026), (0, .030)], 12, col=col).ry(-50).move(-.195, 0, .195))
    g.add(tube(curve([(.074, 0, .04), (.135, 0, .08), (.120, 0, .18), (.02, 0, .235), (-.05, 0, .165)], 13), .0075, 7, col=col))
    return g
