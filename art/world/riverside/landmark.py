"""堤顶地标：灯塔（14 米）、圆台、两侧双跑台阶、栏杆和望江小品。"""
import math
import numpy as np

import bits
import plan as pl
from ground import H, along, coping, handrail, length, railing, stairs, wall
from kit import A, PI, TAU, Part, arc, arch, norm, rad, rx, rz

LX, LY = pl.LIGHT; ZT = pl.CREST; BC = pl.BAST_C
ZB = 1.12 + 8.48 * A([0, .22, .43, .63, .82, 1.0])      # 塔身五节的分界（和潜空间灯塔的机柜层呼应）


def radius(z):
    t = np.clip((z - 1.12) / 8.48, 0, 1); return 1.60 + .84 * (1 - t) ** 1.35


def stick(P, part, phi, z, off=0., tilt=True):
    """把正面朝 -Y 的小件贴到塔身上，phi 是方位角（度）。"""
    a = rad(phi); r = float(radius(z)) + off; al = math.atan((radius(z - .2) - radius(z + .2)) / .4) if tilt else 0.
    return P.add(part.tf(rz(a + PI / 2) @ rx(-al), (r * math.cos(a), r * math.sin(a), z)))


def vent():
    """机柜散热口：四道细灯缝。"""
    P = Part().box((0, .0, 0), (.58, .07, .50), 'paint.pale', .014, mid=True)
    for i in range(4): P.box((0, -.036, -.165 + i * .11), (.42, .016, .03), 'lamp.lcold', .004, mid=True, skip='k')
    return P


def arch_line(R, spring, n=12, z0=0.):
    t = np.linspace(0, PI, n + 1); return A([(R, z0)] + [(R * math.cos(a), spring + R * math.sin(a)) for a in t] + [(-R, z0)])


def portal():
    """塔门：石拱门套、蓝色小拱顶、木门、门牌、壁灯。门外朝 -Y。"""
    P = Part(); yf, yb, yd = -3.30, -1.9, -3.03; o, i = arch_line(.98, 2.02), arch_line(.54, 1.66)
    at = lambda q, y: np.c_[q[:, 0], np.full(len(q), y), q[:, 1]]
    P.grid(np.stack([at(o, yf), at(i, yf)], 1), 'stone.plain', ang=20); P.grid(np.stack([at(o, yb), at(o, yf)], 1), 'paint.white', ang=40); P.grid(np.stack([at(i, yf), at(i, yd + .05)], 1), 'stone.plain', ang=40)
    t = np.linspace(-.06, PI + .06, 17); P.sweep(np.c_[.98 * np.cos(t), np.full(17, yb), 2.02 + .98 * np.sin(t)], [(-.012, 0), (.10, 0), (.10, 1.52), (.08, 1.54), (-.012, 1.54)], 'paint.blue', up=(0, -1, 0), ang=30)
    bits.loop_frame(P, i[::1], .07, .05, 'stone.cope', y=yf + .012, c=.012) if False else None
    for k in range(5): P.box((-.432 + k * .216, yd + .02, .10), (.212, .05, 2.12), 'paint.blue', .012, skip='kb')
    for z in (.42, 1.02): P.box((0, yd - .012, z), (1.06, .03, .11), 'paint.navy', .006, skip='k')
    for z in (.475, 1.075): P.box((-.30, yd - .03, z - .02), (.46, .014, .04), 'paint.brass', .004, skip='k')
    P.lathe([(.125, 0), (.175, 0), (.175, .03), (.155, .045), (.125, .035)], 'paint.brass', 20, (0, yd - .003, 1.55), R=rx(PI / 2)); P.fan(np.stack([.13 * np.cos(np.arange(16) / 16 * TAU), np.full(16, yd - .012), 1.55 + .13 * np.sin(np.arange(16) / 16 * TAU)], 1), 'window')
    P.tube([(.36, yd - .02, .92), (.36, yd - .075, .95), (.36, yd - .075, 1.20), (.36, yd - .02, 1.23)], .014, 'paint.brass', 6); P.box((.36, yd - .012, .98), (.08, .012, .2), 'paint.dbrass', .003, skip='k')
    P.box((0, yf - .01, .0), (1.20, .62, .19), 'stone.slab', .015, skip='b'); P.box((0, yf - .46, 0), (1.9, .62, .09), 'stone.slab', .02, skip='b')
    P.add(bits.panel(.88, .22, 'print.light', 'paint.brass', .03, .05).tf(None, (0, yf - .02, 2.47)))
    for s in (-1, 1): P.add(bits.sconce().tf(None, (s * .76, yf, 1.95)))
    for s in (-1, 1): bits.pot(P, (s * 1.32, yf - .42, 0), .22, .34, 'paint.brick')
    return P


def lectern():
    """塔基铜牌的石座，正面朝 -Y，后面埋进塔基。上面坐着一只等人的小包。"""
    P = Part(); M = A([[0, 0, 1.], [1, 0, 0], [0, 1, 0]]); w = 1.74
    P.prism([(-3.64, .03), (-2.45, .03), (-2.45, 1.24), (-3.10, 1.24), (-3.64, .52)], w, 'stone.plain', .025, M=M, t=(-w / 2, 0, 0)); P.box((0, -3.32, 0), (w + .16, .84, .09), 'stone.cope', .015, skip='b')
    b = math.atan2(.54, .72); P.add(bits.panel(1.46, .684, 'print.brass', 'paint.dbrass', .035, .05, 'paint.dbrass').tf(rx(-b), (0, -3.37 - .018 * math.cos(b), .88 + .018 * math.sin(b))))
    q = Part().box((0, 0, .06), (.36, .24, .30), 'paint.brass', .045); q.rect('print.packet', [(-.105, -.1235, .10), (.105, -.1235, .10), (.105, -.1235, .31), (-.105, -.1235, .31)])
    for s in (-1, 1): q.ball((s * .09, -.03, .05), .055, 'paint.dbrass', 8, 5, (1, 1.3, .9)); q.tube([(s * .17, 0, .24), (s * .23, -.05, .16), (s * .24, -.10, .22)], .022, 'paint.dbrass', 6)
    q.tube([(-.13, .05, .36), (-.12, .05, .45), (.12, .05, .45), (.13, .05, .36)], .014, 'paint.dbrass', 6); return P.add(q.tf(rz(-.25), (.52, -2.80, 1.235)))


def whale_outline(k=1.):
    return k * A([(-.40, .02), (-.30, -.03), (-.15, -.11), (.08, -.16), (.28, -.13), (.385, -.04), (.385, .05), (.28, .125), (.08, .155), (-.12, .10), (-.27, .055), (-.345, .09), (-.385, .19), (-.47, .235), (-.455, .14), (-.53, .10), (-.49, .045)])


def lighthouse(W):
    P = Part(); S = 44
    # 台阶、石基座
    P.lathe([(3.36, -.06), (3.36, .13), (3.33, .16), (2.9, .16)], 'stone.slab', S, ang=30)
    P.lathe([(2.95, .10), (2.87, .97)], 'stone.ashlar', S); P.lathe([(2.86, .95), (3.0, .98), (3.0, 1.08), (2.965, 1.12), (2.38, 1.12)], 'stone.cope', S, ang=30)
    # 塔身
    for i in range(5):
        a, b = ZB[i] + (.10 if i else 0), ZB[i + 1] - (.10 if i < 4 else 0); P.lathe([(float(radius(z)), z) for z in np.linspace(a, b, 4)], 'paint.white', S)
    for z in ZB[1:-1]:
        r = float(radius(z)); P.lathe([(float(radius(z - .10)) - .004, z - .10), (r + .055, z - .085), (r + .055, z - .024)], 'paint.blue', S, ang=30); P.lathe([(r + .055, z - .024), (r + .02, z - .018), (r + .02, z + .018), (r + .055, z + .024)], 'lamp.lcold', S, ang=20); P.lathe([(r + .055, z + .024), (r + .055, z + .085), (float(radius(z + .10)) - .004, z + .10)], 'paint.blue', S, ang=30)
    P.lathe([(2.47, 1.10), (2.55, 1.13), (2.55, 1.26), (2.47, 1.32), (2.40, 1.33)], 'paint.blue', S, ang=30)
    for phi, z in ((-90, 3.22), (24, 3.40), (150, 5.02), (-38, 5.10), (-128, 6.62), (72, 6.78), (-90, 8.16)): stick(P, bits.window(.56, 1.02 if z < 8 else .84, (1, 1), 'stone.cope', 'paint.blue'), phi, z, .012, tilt=True)
    for phi, z in ((-155, 3.86), (84, 3.86), (205, 5.62), (-90, 5.62), (30, 5.62), (-15, 7.26), (135, 7.26), (20, 8.84), (-160, 8.84)): stick(P, vent(), phi, z)
    # 避雷线、电表箱、救生圈
    zz = np.linspace(1.2, 9.5, 12); a = rad(118); P.tube([((radius(z) + .05) * math.cos(a), (radius(z) + .05) * math.sin(a), z) for z in zz], .016, 'paint.dbrass', 5)
    for z in zz[1:-1:2]: stick(P, Part().box((0, -.02, 0), (.09, .08, .04), 'paint.mgray', .006, mid=True), 118, z)
    b = Part().box((0, -.08, 0), (.42, .2, .56), 'paint.lgray', .015); b.box((0, -.185, .06), (.34, .012, .44), 'paint.pale', .004, skip='k'); b.box((.12, -.196, .24), (.03, .02, .10), 'paint.dgray', .004); b.box((0, -.10, .56), (.48, .28, .035), 'paint.steel', .008); b.tube([(-.12, -.07, 0), (-.12, -.07, -.42)], .022, 'paint.lgray', 6); b.tube([(.10, -.07, 0), (.10, -.07, -.42)], .016, 'paint.mgray', 6); stick(P, b, 96, 1.62)
    stick(P, bits.ringbuoy(.33, .06), -52, 1.92); stick(P, Part().box((0, -.05, 0), (.05, .12, .05), 'paint.navy', .01), -52, 2.24)
    # 挑台
    for i in range(16):
        c = Part().prism([(-1.0, 0), (0, 0), (0, .10), (-1.0, .10)], .1, 'paint.white') if False else Part().prism([(-.94, .46), (-.94, .36), (-.84, .33), (-.10, -.06), (0, -.06), (0, .46)], .13, 'paint.white', .012, M=A([[0, 0, 1.], [1, 0, 0], [0, 1, 0]]), t=(-.065, 0, 0)); a = i * TAU / 16 + .05; P.add(c.tf(rz(a + PI / 2), (1.62 * math.cos(a), 1.62 * math.sin(a), 9.48)))
    P.lathe([(1.60, 9.60), (1.60, 9.95)], 'paint.white', S); P.lathe([(1.58, 9.42), (1.70, 9.44), (1.70, 9.54), (1.60, 9.58)], 'paint.blue', S, ang=30); P.lathe([(1.5, 9.93), (2.60, 9.93), (2.68, 9.96), (2.68, 10.08), (2.64, 10.12), (1.3, 10.12)], 'stone.cope', S, ang=30)
    t = np.linspace(0, TAU, 45)[:-1]; ring = lambda r, z: np.stack([r * np.cos(t), r * np.sin(t), np.full(44, z)], 1)
    for i in range(22): a = i * TAU / 22; P.box((2.54 * math.cos(a), 2.54 * math.sin(a), 10.12), (.045, .045, 1.0), 'paint.white', .006, R=rz(a), skip='b')
    P.tube(ring(2.54, 11.14), .032, 'paint.blue', 7, closed=True)
    for z in (10.36, 10.62, 10.88): P.tube(ring(2.54, z), .013, 'paint.white', 4, closed=True)
    # 灯室
    P.lathe([(1.36, 10.12), (1.36, 10.70), (1.43, 10.73), (1.43, 10.80), (1.16, 10.80), (1.16, 10.74), (0.001, 10.74)], 'paint.white', 30, ang=30); P.lathe([(1.365, 10.12), (1.40, 10.12), (1.40, 10.20), (1.365, 10.22)], 'paint.blue', 30, ang=30)
    g = lambda r, z: np.stack([r * np.cos(np.arange(10) * TAU / 10), r * np.sin(np.arange(10) * TAU / 10), np.full(10, z)], 1); P.lathe([(1.25, 10.80), (1.25, 12.27)], 'glass', 10, ang=5)
    for i, q in enumerate(g(1.255, 10.80)): P.box(q, (.055, .055, 1.47), 'paint.white', .008, R=rz(i * TAU / 10), skip='bt')
    P.tube(g(1.262, 11.36), .017, 'paint.white', 5, closed=True); P.tube(g(1.262, 11.80), .017, 'paint.white', 5, closed=True)
    P.lathe([(0.001, 12.27), (1.40, 12.25), (1.58, 12.28), (1.62, 12.33), (1.62, 12.40), (1.55, 12.44), (1.44, 12.45)], 'paint.white', 30, ang=30)
    u = np.linspace(0, 1, 9); dome = [(1.49 * math.cos(v * PI / 2) ** .92 + .17 * v, 12.42 + .80 * math.sin(v * PI / 2)) for v in u]; P.lathe(dome, 'paint.blue', 30, ang=50)
    for i in range(10): a = i * TAU / 10; P.tube([((r + .006) * math.cos(a), (r + .006) * math.sin(a), z + .006) for r, z in dome], .022, 'paint.navy', 4)
    P.lathe([(.26, 13.17), (.26, 13.22), (.17, 13.25), (.17, 13.36), (.24, 13.38), (.22, 13.42), (.05, 13.50)], 'paint.navy', 14, ang=30); P.ball((0, 0, 13.55), .085, 'paint.brass', 10, 6)
    P.cyl((0, 0, 13.5), .014, .46, 'paint.navy', 6, bev=0); v = whale_outline(.86); P.prism(v, .035, 'paint.blue', 0, M=rx(PI / 2), t=(0, .0175, 13.79)); P.tube([(-.42, 0, 13.60), (.40, 0, 13.60)], .010, 'paint.navy', 5); P.prism([(.38, -.06), (.52, 0), (.38, .06)], .02, 'paint.navy', 0, M=rx(PI / 2), t=(0, .01, 13.60)); P.prism([(-.50, -.05), (-.38, 0), (-.50, .05), (-.45, 0)], .02, 'paint.navy', 0, M=rx(PI / 2), t=(0, .01, 13.60))
    P.lathe([(.24, 10.74), (.24, 10.80), (.13, 10.84), (.13, 11.0), (.26, 11.03), (.26, 11.07), (.001, 11.07)], 'paint.navy', 14, ang=30)
    P.add(portal()); P.add(lectern().tf(rz(rad(-42)))); W.add(P, LX, LY, ZT, 90, tag='灯塔')
    # 会转的灯头
    q = Part(); q.lathe([(.001, -.42), (.30, -.42), (.30, -.36), (.001, -.36)], 'paint.brass', 16, ang=20); q.lathe([(.001, .40), (.30, .40), (.30, .46), (.10, .52), (.001, .52)], 'paint.brass', 16, ang=20); q.cyl((0, 0, -.36), .15, .76, 'lamp.lwarm', 12, bev=0, cap='')
    for s in (0, PI):
        L = Part(); L.lathe([(.44, .10), (.44, .20), (.40, .22), (.37, .20)], 'paint.brass', 22, R=rx(PI / 2), ang=30); L.lathe([(.40, .12), (.36, .20), (.27, .235), (.27, .215), (.18, .25), (.18, .235), (.08, .27), (.001, .28)], 'lamp.lwarm', 22, R=rx(PI / 2), ang=18); L.lathe([(.001, .11), (.42, .11)], 'paint.dbrass', 16, R=rx(-PI / 2) @ rz(0)) if False else L.fan(np.stack([.42 * np.cos(np.arange(16) / 16 * TAU), np.full(16, -.11), .42 * np.sin(np.arange(16) / 16 * TAU)], 1), 'paint.dbrass', flip=True); q.add(L.tf(rz(s)))
    for s in (-1, 1): q.box((s * .30, 0, -.38), (.035, .10, .80), 'paint.brass', .008)
    W.move('A_lighthouse_lamp', q, LX, LY, ZT + 11.52)
    # 碰撞
    W.ccyl((LX, LY, ZT - .1), 3.02, 14.0, 16); W.cbox((LX + 2.75, LY, ZT), (1.98, 1.15, 3.2), 90); a = rad(-42); W.cbox((LX + 3.05 * math.cos(a), LY + 3.05 * math.sin(a), ZT), (1.92, 1.36, 1.3), 90 + 42)
    for s in (-1, 1): W.ccyl((LX + 3.72, LY + s * 1.32, ZT), .24, .8, 6)


# ---------------------------------------------------------------- 圆台和台阶
def bastion(W):
    P = Part(); c3 = lambda r, z, n=36, a0=90, a1=270: arc(r, rad(a0), rad(a1), n, BC, z)
    wall(P, c3(8.6, 0), 4.0, -.12, .6, 'stone.ashlar', cope=None, faces='r', ends='', ds=1e9, dz=.62, zref=0)
    P.sweep(c3(8.9, .02), [(-.03, 0), (.11, 0), (.11, .40), (.06, .47), (-.03, .47)], 'stone.cope', caps=False, mats=[None, 'stone.cope', 'stone.edge', 'stone.edge', None])
    P.sweep(c3(8.9, 3.52), [(-.03, 0), (.05, .04), (.09, .10), (.09, .16), (-.03, .19)], 'stone.cope', caps=False, mats=['stone.cope', 'stone.cope', 'stone.cope', 'stone.edge', None])
    P.sweep(c3(8.9, 3.94), [(-.62, .06), (-.62, .0), (.10, .0), (.14, .04), (.14, .13), (.11, .16), (-.30, .16)], 'stone.cope', caps=False, mats=[None, 'stone.cope', 'stone.cope', 'stone.cope', 'stone.edge', 'stone.edge', 'stone.cope'])
    wall(P, c3(8.62, 0), 4.52, 3.98, .32, 'stone.plain', cope=.05, ch=.09, ds=1e9, ends='')
    railing(P, c3(8.62, 4.60, 24), .52, 1.42, mat='paint.white', top='wood.honey', low=(.17, .34), cap=False)
    for a in (105, 135, 165, 195, 225, 255):
        q = Part(); q.box((0, 0, 0), (.62, .46, 4.70), 'stone.plain', .02, skip='b'); q.box((0, -.03, 0), (.78, .56, .62), 'stone.cope', .025, skip='bk'); q.box((0, -.02, 3.46), (.72, .54, .10), 'stone.cope', .015); q.box((0, 0, 4.70), (.76, .60, .12), 'stone.cope', .025); bits.globe(q, (0, 0, 4.82), .15)
        q.box((0, -.236, 1.0), (.34, .02, 2.2), 'paint.sky', .006, skip='k'); r = 8.98; P.add(q.tf(rz(rad(a) + PI / 2), (BC[0] + r * math.cos(rad(a)), BC[1] + r * math.sin(rad(a)), .06)))
    # 正中拱形壁画、石凳；两旁花架和爬藤
    M = lambda a, r: (rz(rad(a) + PI / 2), (BC[0] + r * math.cos(rad(a)), BC[1] + r * math.sin(rad(a)), 0))
    q = Part(); w, h = 2.86, 2.62; ring = arch(w, h, 18) if False else np.vstack([A([(-w / 2, 0), (w / 2, 0)]), arc(w / 2, 0, PI, 18) * A([1, .70]) + A([0, h - w / 2 * .70])]); bits.loop_frame(q, ring, .20, .30, 'stone.cope', y=.12, c=.03); bits.decal(q, 'print.mural', ring, y=-.05, box=(-w / 2 - .30, -.0, w / 2 + .30, h)); q.box((0, -.20, -.13), (w + .62, .30, .155), 'stone.cope', .02); m, t = M(180, 8.9); P.add(q.tf(m, (t[0], t[1], .88)))
    q = Part().box((0, -.36, .34), (3.0, .50, .11), 'wood.honey', .02)
    for x in (-1.2, 0, 1.2): q.box((x, -.33, 0), (.24, .40, .34), 'stone.plain', .015, skip='b')
    P.add(q.tf(m, (t[0], t[1], .12)))
    g = np.random.default_rng(5)
    for a in (120, 150, 210, 240):
        q = Part(); w, h = 2.3, 2.55; ring = np.vstack([A([(-w / 2, 0), (w / 2, 0)]), arc(w / 2, 0, PI, 14) + A([0, h - w / 2])]); bits.loop_frame(q, ring, .13, .26, 'stone.cope', y=.12, c=.02); from mathutils import geometry
        f = A(geometry.tessellate_polygon([[(p[0], p[1], 0) for p in ring]])); X = ring[f]; ar = np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]) if False else (X[:, 1, 0] - X[:, 0, 0]) * (X[:, 2, 1] - X[:, 0, 1]) - (X[:, 1, 1] - X[:, 0, 1]) * (X[:, 2, 0] - X[:, 0, 0]); f[ar < 0] = f[ar < 0][:, ::-1]; X = ring[f]; q.emit('paint.pale', np.stack([X[..., 0], np.full(X.shape[:2], -.03), X[..., 1]], -1), np.broadcast_to(A([0, -1., 0]), X.shape + (3,) if False else (len(X), 3, 3)))
        for x in np.linspace(-.92, .92, 5): z1 = h - w / 2 + math.sqrt((w / 2) ** 2 - x * x); q.box((x, -.075, .0), (.035, .03, z1), 'paint.white', .004, skip='bt')
        for z in np.linspace(.30, 2.1, 5): x1 = w / 2 if z < h - w / 2 else math.sqrt((w / 2) ** 2 - (z - h + w / 2) ** 2); q.box((0, -.10, z), (2 * x1, .03, .035), 'paint.white', .004, skip='lr')
        for i in range(7): x = -1.15 + 2.3 * i / 6 + g.uniform(-.08, .08); bits.hang(q, 'vine', (x, -.16 - .03 * (i % 2), 2.95 + g.uniform(-.05, .18)), .62, g.uniform(1.1, 2.1), out=(0, -1, 0), sway=.22, rows=2)
        for i in range(3): bits.hang(q, 'vine', (-.9 + .9 * i, -.17, 3.95), .7, g.uniform(.7, 1.1), out=(0, -1, 0), sway=.2)
        m, t = M(a, 8.9); P.add(q.tf(m, (t[0], t[1], .62)))
    for s in (1, -1):
        a = [180 + s * v for v in (17, 53)]; a0, a1 = min(a), max(a); ring = np.vstack([arc(10.42, rad(a0), rad(a1), 14, BC), arc(8.95, rad(a1), rad(a0), 14, BC)]); bits.bed(P, ring, .10, .50, .2, fl=('bloom', 'daisy', 'tuft2', 'bloom', 'rape1'), n=30, seed=11 + s, k=(.8, 1.15))
        mid = rad((a0 + a1) / 2)
        for v in np.linspace(a0, a1, 6)[:-1]: b = rad(v + (a1 - a0) / 10); W.cbox((BC[0] + 9.75 * math.cos(b), BC[1] + 9.75 * math.sin(b), 0), (1.42, 1.8, .55), 90 - math.degrees(b))
    W.add(P, tag='圆台')
    pts = arc(8.76, rad(90), rad(270), 18, BC); W.cwall(pts, 5.2, -.3, .5); W.cbox((BC[0] - 9.26, 0, 0), (3.1, .56, .57), 270)


def stair_pts(y):
    S = pl.STAIR_W; r = (ZT - .12) / 24; out = []
    for f in range(3): x0 = S['x0'] + f * 4.52; z0 = .12 + f * 8 * r; out += [(x0, y, z0 + r), (x0 + 2.66, y, z0 + 8 * r)]
    return out


def west_stairs(W):
    S = pl.STAIR_W; P = Part(); r = (ZT - .12) / 24
    for s in (1, -1):
        y = s * 11.65; stairs(P, W, (S['x0'], y, .12), (1, 0), 3.96, [8, 8, 8], r, .38, 1.86, 4, .30, cw=4.0)
        wall(P, [(14.2, s * 13.83), (17, s * 13.83), (29, s * 13.83), (34, s * 13.83)][::s], A([.62, .95, 4.5, 4.5])[::s], -.25, .32, 'stone.ashlar', cope=.05, ch=.10, dz=.9, zref=0); W.cwall([(14.2, s * 13.83), (17, s * 13.83), (29, s * 13.83), (34, s * 13.83)][::s], A([1.2, 1.7, 5.2, 5.2])[::s], -.3, .34)
        wall(P, [(16.6, s * 9.52), (17, s * 9.52), (29.2, s * 9.52)][::s], A([.86, .95, 4.56])[::s], -.2, .32, 'stone.ashlar', cope=.05, ch=.10, dz=.9, zref=0); W.cwall([(16.6, s * 9.52), (17, s * 9.52), (29.2, s * 9.52)][::s], A([1.5, 1.6, 5.2])[::s], -.3, .34)
        wall(P, [(29.0, s * 9.36), (29.0, s * 8.45)][::s], 4.535, -.2, .4, 'stone.ashlar', cope=.05, ch=.10, dz=.9, zref=0); W.cwall([(29.0, s * 9.4), (29.0, s * 8.4)][::s], 5.2, -.3, .4)
        for x, z, h in ((14.2, .62, .5), (16.6, .86, .74)):
            yy = s * (13.83 if x < 15 else 9.52); P.box((x - .02, yy, .08), (.56, .56, z + .22), 'stone.plain', .025, skip='b'); P.box((x - .02, yy, z + .30), (.68, .68, .10), 'stone.cope', .02); bits.globe(P, (x - .02, yy, z + .40), .15); W.cbox((x - .02, yy, 0), (.62, .62, 1.5))
        # 扶手：中间一道，两边靠墙各一道
        q = stair_pts(y); handrail(P, q, .88, post=1.5, sink=.24)
        for yy in (s * 9.86, s * 13.50): q = A(stair_pts(yy)); q[:, 2] += .86; d = A([.3, 0, 0]); q = np.vstack([q[0] - d, q, q[-1] + d]); P.tube(q, .022, 'wood.honey', 6); [P.tube([p, p + A([0, -s * .16 if abs(yy) > 11 else -s * .16, -.05]) * (1 if abs(yy) < 11 else -1) * A([1, 1, 1 if abs(yy) < 11 else -1])], .010, 'paint.brass', 4, caps=False) for p in along(q, np.linspace(.5, length(q) - .5, 7))]
        W.cwall([(17.0, y), (29.0, y)], [1.0, 5.0], [.1, 3.9], .08)
        P.box((34.0, s * 13.83, 4.0), (.44, .44, .62), 'stone.plain', .02, skip='b'); P.box((34.0, s * 13.83, 4.62), (.54, .54, .09), 'stone.cope', .02)
    W.add(P, tag='双跑台阶')


# ---------------------------------------------------------------- 堤顶栏杆和小品
def ramp_side(off=1.55, a=.6, b=6.4, step=1.5):
    R = pl.RAMPS; s = np.arange(a, length(R) - b, step); c = along(R, s); d = norm(along(R, s + .1) - along(R, s - .1)); n = np.stack([-d[:, 1], d[:, 0]], 1); q = c + n * off; return np.c_[q, pl.height(q[:, 0], q[:, 1])]


def telescope():
    P = Part(); P.cyl((0, 0, 0), .24, .05, 'paint.navy', 14); P.lathe([(.09, .05), (.06, .25), (.05, .98), (.09, 1.02)], 'paint.steel', 12, ang=40); P.box((0, .02, .30), (.17, .17, .26), 'paint.sky', .02); P.rect('print.scope', [(-.07, -.0665, .40), (.07, -.0665, .40), (.07, -.0665, .465), (-.07, -.0665, .465)])
    P.box((0, 0, 1.02), (.24, .16, .06), 'paint.navy', .015); q = Part()
    for s in (-1, 1): q.lathe([(.055, -.30), (.062, -.28), (.062, -.08), (.05, -.04), (.05, .16), (.038, .20), (.038, .26)], 'paint.steel', 12, (s * .085, 0, 0), R=rx(PI / 2), ang=35); q.fan(np.stack([s * .085 + .055 * np.cos(np.arange(12) / 12 * TAU), np.full(12, .285), .055 * np.sin(np.arange(12) / 12 * TAU)], 1), 'glass', flip=True); q.fan(np.stack([s * .085 + .036 * np.cos(np.arange(8) / 8 * TAU), np.full(8, -.25), .036 * np.sin(np.arange(8) / 8 * TAU)], 1), 'paint.ink')
    q.box((0, .02, -.12), (.13, .28, .15), 'paint.sky', .02); return P.add(q.tf(rx(-.10), (0, 0, 1.18)))


def crest(W):
    P = Part(); c3 = lambda pts: A([(x, y, H(x, y)) for x, y in pts])
    def rail(pts, style='plain', **k):
        d = A(pts, float); L = length(d); n = max(2, int(L / 2.4) + 1); q = d if len(d) > 6 else np.vstack([along(d, np.linspace(0, L, n))]); q = q if q.shape[1] == 3 else c3(q); railing(P, q, style=style, post=2.4, **k); W.cwall(q[:, :2][:: max(1, len(q) // 14)] if len(q) > 16 else q[:, :2], q[:, 2].max() + 1.2 if np.ptp(q[:, 2]) < .3 else (q[:, 2] + 1.2)[:: max(1, len(q) // 14)] if len(q) > 16 else q[:, 2] + 1.2, q[:, 2].min() - .2 if np.ptp(q[:, 2]) < .3 else (q[:, 2] - .2)[:: max(1, len(q) // 14)] if len(q) > 16 else q[:, 2] - .2, .1)
    for s in (1, -1): rail([(46.8, s * 9.72), (46.8, s * 13.72)], 'wave')
    rail([(46.6, 13.86), (43.2, 13.86)], 'wave'); rail([(43.12, 14.1), (43.12, 38.9)]); rail([(43.12, 43.1), (43.12, 61.6)]); rail([(43.12, -14.1), (43.12, -61.6)])
    rail(ramp_side(), top='wood.honey')
    # 望远镜、夕阳牌、里程桩、旗杆
    P.add(telescope().at(45.9, -11.2, ZT, 270)); W.ccyl((45.9, -11.2, ZT), .22, 1.3, 6)
    P.add(telescope().at(45.9, 11.2, ZT, 270, .94)); W.ccyl((45.9, 11.2, ZT), .22, 1.3, 6)
    x, y = 36.5, 17.4; P.add(bits.boardstand('sunset', .96, .66, .82).at(x, y, H(x, y), 90)); W.cbox((x, y, H(x, y)), (1.3, .2, 1.6), 90)
    for y in (-66, -33, 33, 66):
        x = 36.95; z = H(x, y); q = Part().box((0, 0, 0), (.30, .16, .66), 'stone.plain', .03, skip='b'); q.rect('print.km', [(-.10, -.088, .16), (.10, -.088, .16), (.10, -.088, .56), (-.10, -.088, .56)]); P.add(q.at(x, y, z - .02, 90)); W.cbox((x, y, z), (.32, .2, .7), 90)
    fx, fy = 44.6, 12.2; P.lathe([(.26, 0), (.26, .28), (.20, .34), (.05, .36)], 'stone.plain', 14, (fx, fy, ZT), ang=30); P.lathe([(.05, .3), (.035, 8.2)], 'paint.white', 10, (fx, fy, ZT)); P.ball((fx, fy, ZT + 8.26), .09, 'paint.brass', 10, 6); W.ccyl((fx, fy, ZT), .28, 3, 8)
    for z, L, r, t, b, f in ((7.35, 2.7, .42, 'paint.blue', 'paint.white', 'paint.navy'), (6.15, 2.2, .34, 'paint.rose', 'paint.lwhite', 'paint.coral'), (5.15, 1.7, .27, 'paint.teal', 'paint.white', 'paint.dkgreen')): P.add(bits.windsock(L, r, t, b, f).tf(rz(rad(14)), (fx + .16 * L, fy + .05, ZT + z)))
    # 一排风车
    cs = [('paint.rose', 'paint.white', 'paint.sky', 'paint.lemon'), ('paint.sky', 'paint.white', 'paint.mint', 'paint.white'), ('paint.coral', 'paint.lemon', 'paint.coral', 'paint.white'), ('paint.lilac', 'paint.white', 'paint.pink', 'paint.white')]
    for i in range(8):
        x = 36.55 + .22 * math.sin(i * 1.7); y = 19.4 + i * .82; z = H(x, y); h = .92 + .16 * ((i * 5) % 3); r = .19 + .025 * (i % 3); P.cyl((x, y, z - .05), .012, h + .05, 'paint.white', 5, bev=0); W.move(f'A_pinwheel_{i + 1}', bits.pinwheel(r, cs[i % 4]), x + .075, y, z + h - .02, 90); P.tube([(x, y, z + h - .02), (x + .09, y, z + h - .02)], .009, 'paint.yellow', 5)
    # 路牌
    P.add(bits.signpost([('dir_light', 270, 2.18), ('dir_pier', 90, 1.95), ('dir_bridge', 0, 1.72), ('dir_stage', 215, 1.49)]).at(43.6, -8.7, ZT)); W.ccyl((43.6, -8.7, ZT), .12, 2.4, 6)
    W.add(P, tag='堤顶')


def build(W):
    lighthouse(W); bastion(W); west_stairs(W); crest(W)
