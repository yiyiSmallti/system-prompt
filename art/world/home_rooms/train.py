"""电车车厢：镜原线 3 号车。20×2.9 米，净高 2.4 米。

平面（Unity x,z = Blender x,y）：南侧中门的门槛中点是原点，进门往 +y（北）走，车厢地面 z=0。
两侧的部件都按「北墙」来写：墙面在局部 y=0，屋里在 -y 一侧；南侧绕车厢中心转 180°。
下面 d 一律指离墙多远。
"""
import math
import random

import numpy as np

import tex_home as TH
import tex_train as TT
from furn import *
from geo import *
from out import Room
from props import *

AUV, TUV = TT.ads_uv(), TT.train_uv()
L, W0, W1, H = 10.0, .05, 2.95, 2.40
DX, DW, DH = (-6.4, 0.0, 6.4), 1.30, 1.95         # 门中心、门洞宽、高
SP, SZ = .475, .445                               # 座位间距、坐面高
SKIN = .13                                        # 外皮在墙面外多少
RAIL_D, RAIL_Z = .61, 1.95                        # 吊环横杆
WINZ = (.90, 1.70)
SKIP = ('V_0_1',)


def side(g, s, ghost=False):
    """局部坐标的部件装到北墙 n 或南墙 s"""
    g = Grp().add(g)
    if ghost:
        g.ghost()
    return g.move(0, W1, 0) if s == 'n' else g.rz(180).move(0, W0, 0)


def yzp(poly, x0, x1, bev=0.0, col=None, m=None):
    """(d, z) 平面里的多边形沿 x 拉开"""
    p = prism(poly, x0, x1, bev, col, bottom=True, top=True)
    p.lin([[0, 0, 1], [-1, 0, 0], [0, 1, 0]])
    p.m = m
    return p


def sweep(prof, x0, x1, n, col=None, ang=50, close=False):
    """(d, z) 折线沿 x 拉成面，朝向由折线方向决定：从墙往屋里、从下往上写时面朝屋里"""
    X = np.linspace(x0, x1, n + 1)
    P = np.array([[(x, -d, z) for d, z in prof] for x in X])
    return sheet(P, col, ang)


def stk(name, w, r=.12, m='M_train', uv=None, size=None):
    """圆角贴纸：正面朝 -Y，中心在原点"""
    a, b = size or TT.SIZE[name]
    h = w * b / a
    q = rrect(w, h, min(w, h) * r, 2)
    u = uv or TUV[name]
    p = Part([(0, 0, 0)] + [(x, 0, z) for x, z in q], [(0, 1 + i, 1 + (i + 1) % len(q)) for i in range(len(q))], m, 10)
    T = np.array([(u[0] + (x / w + .5) * (u[2] - u[0]), u[1] + (z / h + .5) * (u[3] - u[1])) for x, _, z in p.v])
    p.uv = T[np.where(p.f < 0, 0, p.f)]
    return p.ghost()


def rloop(w, h, r, seg=3):
    """圆角矩形一圈：点和朝外的方向（x, z 平面，从 -Y 看是逆时针）"""
    P, N = [], []
    for qx, qz, a in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)):
        for t in np.linspace(a, a + 90, seg + 1):
            c, s = math.cos(math.radians(t)), math.sin(math.radians(t))
            P.append((qx * (w / 2 - r) + r * c, qz * (h / 2 - r) + r * s)); N.append((c, s))
    return np.array(P), np.array(N)


def plate(x0, x1, z0, z1, hole, r=.08, seg=3, col='panel', span=None):
    """开了圆角窗洞的板，朝 -Y。hole=(x0,x1,z0,z1)"""
    a, b, c, d = hole
    P, _ = rloop(b - a, d - c, r, seg)
    P = P + ((a + b) / 2, (c + d) / 2)
    n = seg + 1
    C = [(x1, z0), (x1, z1), (x0, z1), (x0, z0)]
    V = [(x, 0, z) for x, z in C] + [(x, 0, z) for x, z in P]
    F = []
    for k in range(4):
        F += [(4 + k * n + i, k, 4 + k * n + i + 1) for i in range(seg)]
        F.append((4 + k * n + seg, k, (k + 1) % 4, 4 + ((k + 1) % 4) * n))
    p = Part(V, F, col=col, ang=10)
    p.span = span or (z0, z1)
    return p


def ringf(w, h, r, prof, col, seg=4, ang=50):
    """沿圆角矩形扫一圈的框；prof=[(往外偏多少, y)...]，从窗玻璃写到墙面"""
    P, N = rloop(w, h, r, seg)
    n, m = len(P), len(prof)
    V = [(P[i, 0] + N[i, 0] * o, y, P[i, 1] + N[i, 1] * o) for i in range(n) for o, y in prof]
    F = [(i * m + j, i * m + j + 1, ((i + 1) % n) * m + j + 1, ((i + 1) % n) * m + j) for i in range(n) for j in range(m - 1)]
    return Part(V, F, col=col, ang=ang).ghost()


def glass(w, h, y, streak=1.0):
    g = Grp([quad(w, h, None, 'M_glass', 'ice').move(0, y, 0).both(.004)])
    a, k = -w * .26, min(1, h) * .42
    for dx, t in ((0, .07 * streak), (.12 * streak, .028 * streak)):
        g.add(Part([(a + dx, y - .003, -h * .36), (a + dx + t, y - .003, -h * .36), (a + dx + t + k, y - .003, h * .36), (a + dx + k, y - .003, h * .36)], [(0, 1, 2, 3)], 'M_glass', col='white'))
    return g.ghost()


def out_(p, d):
    """整片翻到朝 d 的一面"""
    n, a = face_normals(p.v, p.f)
    return p.flip() if (n * a[:, None]).sum(0) @ np.array(d, float) < 0 else p


# ------------------------------------------------------------ 座位

PAN = [(.470, .345), (.502, .362), (.512, .395), (.494, .430), (.42, .447), (.28, .440), (.16, .428), (.10, .425)]
BACK = [(.140, .430), (.152, .475), (.143, .57), (.124, .69), (.106, .80), (.090, .848), (.062, .866), (.012, .868)]


def seat(kind):
    """一个座位：坐垫和靠背都有凹进去的坐感，两边收出缝"""
    u0, v0, u1, v1 = TUV[kind]
    vc = v1 - (v1 - v0) * TT.SEAT_CUT / 470
    us = np.array([-1, -.93, -.58, -.2, .2, .58, .93, 1])
    lift = np.array([-.013, .009, .003, -.006, -.006, .003, .009, -.013])
    g = Grp()
    for prof, a, b, pan in ((PAN, v0, vc, True), (BACK, vc, v1, False)):
        q = np.array(prof)
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
        t = np.diff(q, axis=0)
        t = np.vstack([t[:1], (t[1:] + t[:-1]) / 2, t[-1:]])
        n = np.c_[t[:, 1], -t[:, 0]]
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        if (n[2] @ np.array([1, .2])) < 0:
            n = -n
        P = np.array([[(u * SP / 2, -(d + nd * k), z + nz * k) for (d, z), (nd, nz) in zip(q, n)] for u, k in zip(us, lift)])
        p = sheet(P, None, 80)
        T = np.array([[(u0 + (u + 1) / 2 * (u1 - u0), a + (b - a) * w / s[-1]) for w in s] for u in us]).reshape(-1, 2)
        p.uv = T[p.f]
        p.m = 'M_train'
        g.add(out_(p, (0, -.6, .6)))
    return g


def bench(n, kinds, x0=0.0):
    """一排 n 个座位，左端在 x0"""
    g = Grp()
    w = n * SP
    for i in range(n):
        g.add(seat(kinds[i % len(kinds)]).move((i + .5) * SP, 0, 0))
    g.add(box(.02, -.468, .318, w - .02, -.10, .352, .008, 'n', .5, 'silver'))
    for x in np.linspace(.35, w - .35, max(2, round(w / 1.2))):
        g.add(yzp([(.17, .10), (.20, .10), (.44, .29), (.44, .325), (.17, .325)], x - .018, x + .018, .004, 'steel'))
    g.add(box(0, -.150, 0, w, 0, .055, 0, 'nb', .6, 'kick'), box(0, -.170, .055, w, 0, .305, .012, 'n', .6, 'panel2'))
    u = TUV['grille']
    k = max(1, round(w / .54))
    for i in range(k):
        g.add(quad(w / k - .03, .185, u, 'M_train').move((i + .5) * w / k, -.1712, .175).ghost())
    g.add(box(-.004, -.074, .868, w + .004, 0, .886, .006, 'n', .6, 'white'))
    return g.move(x0, 0, 0)


def cheek(x, q):
    """长椅没有挡板的那一头：顺着坐垫和靠背轮廓的侧板"""
    a, b = sorted((x, x + q * .018))
    return Grp([yzp([(0, .30), (.47, .30), (.506, .345), (.520, .395), (.502, .440), (.42, .457), (0, .457)], a, b, .004, 'panel2'),
                yzp([(0, .457), (.170, .457), (.160, .57), (.133, .69), (.115, .80), (.098, .856), (.066, .877), (0, .879)], a, b, .004, 'panel2')])


def flowerlet(x, y, z, s, a, col):
    """玻璃上的一片花瓣，朝 ±X"""
    q = [(-1, 0), (-.35, .55), (.6, .5), (.8, 0), (.6, -.5), (-.35, -.55)]
    c, k = math.cos(a), math.sin(a)
    return Part([(x, y + s * (u * c - v * k), z + s * (u * k + v * c)) for u, v in q], [(0, 1, 2, 3), (0, 3, 4, 5)], col=col).both(.0008).ghost()


def wing(x, sgn, yellow=True):
    """座位两头的挡板：下半实心、上半玻璃，前面连着一根扶手。sgn：座位在哪边"""
    g = Grp()
    t = .013
    g.add(yzp([(.0, .28), (.50, .28), (.548, .33), (.548, .845), (.0, .845)], x - t, x + t, .006, 'white'))
    g.add(yzp([(.0, .855), (.548, .855), (.548, 1.17), (.532, 1.25), (.48, 1.31), (.40, 1.335), (.0, 1.335)], x - .004, x + .004, 0, 'ice', 'M_glass').ghost())
    g.add(tube([(x, 0, 1.338), (x, -.40, 1.338), (x, -.482, 1.313), (x, -.535, 1.252), (x, -.552, 1.17), (x, -.552, .30)], .0095, 5, col='silver'))
    g.add(box(x - t - .002, -.548, .842, x + t + .002, 0, .858, 0, 'n', None, 'silver'))
    for y, z, q in ((-.40, 1.12, .040), (-.17, .99, .030)):            # 玻璃上蚀刻的樱花：两朵花、几片飘下来的瓣
        for i in range(5):
            a = i * math.tau / 5 + math.pi / 2 + y
            g.add(flowerlet(x - sgn * .0062, y + q * .62 * math.cos(a), z + q * .62 * math.sin(a), q * .56, a, 'white'))
    for y, z, q, a in ((-.29, 1.03, .019, .6), (-.30, 1.20, .016, 2.2), (-.10, 1.10, .017, 4.0), (-.45, .96, .018, 5.2), (-.20, 1.17, .013, 1.4)):
        g.add(flowerlet(x - sgn * .0062, y, z, q, a, 'white'))
    g.add(tube([(x, -.550, .36), (x, -.592, .43), (x, -.600, .52), (x, -.600, 1.72), (x, -RAIL_D, 1.90), (x, -RAIL_D, 2.37)], .0145, 7, col='silver'), flange(x))
    if yellow:
        g.add(tube([(x, -.600, .80), (x, -.600, 1.58)], .0172, 8, cap=False, col='poleY'))
        for z in (.80, 1.58):
            g.add(cyl(.0182, .010, 8, col='silver', bottom=True).move(x, -.600, z - .005))
    for z in (.66, 1.12):
        g.add(tube([(x, -.550, z), (x, -.600, z)], .008, 5, col='silver'))
    return g


def flange(x):
    """立杆接天花的底座"""
    return lathe([(.0145, 2.338), (.033, 2.375)], 10, col='steel').move(x, -RAIL_D, 0)


def pole(x):
    """座位中间的立杆：从坐垫前沿弯出来，通到顶"""
    g = Grp([tube([(x, -.485, .40), (x, -.545, .47), (x, -.588, .60), (x, -.602, .80), (x, -.602, 1.70), (x, -RAIL_D, 1.90), (x, -RAIL_D, 2.37)], .0145, 7, col='silver'), flange(x)])
    g.add(tube([(x, -.602, .90), (x, -.602, 1.52)], .0172, 8, cap=False, col='poleY'))
    return g


def rack(x0, x1, ks):
    """行李架：托臂、五根细杆、前沿粗杆"""
    g = Grp()
    for x in ks:
        g.add(yzp([(0, 1.808), (.05, 1.812), (.33, 1.853), (.376, 1.862), (.380, 1.873), (.0, 1.873)], x - .006, x + .006, 0, 'white'))
    for d in (.045, .11, .175, .24, .305):
        g.add(tube([(x0, -d, 1.879), (x1, -d, 1.879)], .0055, 4, col='silver'))
    g.add(tube([(x0 - .01, -.372, 1.884), (x1 + .01, -.372, 1.884)], .0135, 8, col='chrome'))
    for x in (x0, x1):
        g.add(ball(.0165, .0165, .0165, 8, 5, 'steel').move(x + (-.01 if x == x0 else .01), -.372, 1.884))
    return g


# ------------------------------------------------------------ 吊环

def strap(col='white'):
    """一只吊环：原点在横杆轴上。环面和窗平行，乘客正对着它"""
    g = Grp([lathe([(.0195, -.018), (.0195, .018)], 8, col='slate').ry(90)])
    g.add(box(-.013, -.0035, -.165, .013, .0035, -.012, 0, 'bt', None, 'stripe'), box(-.0175, -.009, -.205, .0175, .009, -.150, 0, 't', None, 'silver'))
    a = np.linspace(0, math.tau, 18, endpoint=False) + math.pi / 2
    g.add(tube(np.c_[.047 * np.cos(a), a * 0, -.252 + .047 * np.sin(a)], .0074, 3, closed=True, col=col).smooth(150))
    return g


# ------------------------------------------------------------ 车门

def doorleaf(sgn, outer=False):
    """一扇门：两扇相碰的边在 x=0，往 sgn 方向宽 .65；朝 -Y 是车厢里"""
    w = DW / 2
    g = Grp()
    hx = (.115, .535)
    g.add(plate(0, w, .012, DH, (*hx, .84, 1.76), .075, 3, 'doorin', (0, DH)))
    cx, cz, ww, hh = sum(hx) / 2, 1.30, hx[1] - hx[0], .92
    g.add(ringf(ww, hh, .075, [(-.020, .016), (-.020, -.002), (-.008, -.007), (.010, -.007), (.013, 0)], 'gasket').move(cx, 0, cz))
    g.add(glass(ww - .02, hh - .02, .014, .7).move(cx, 0, cz))
    g.add(box(.085, -.004, .10, .575, 0, .70, .0036, 'n', None, 'doorin'))                       # 下半块压出来的板
    g.add(box(.0, -.0045, .012, .020, .030, DH, 0, 'eb', .5, 'graph'), box(.022, -.0022, .012, .050, 0, DH, 0, 'nbt', .5, 'poleY'))
    g.add(prism(rrect(.052, .150, .024, 2), 0, .0025, 0, 'kick').rx(90).move(.083, 0, 1.02), prism(rrect(.030, .122, .014, 2), 0, .0032, 0, 'graph').rx(90).move(.083, 0, 1.02))
    if outer:
        g.add(plate(0, w, .012, DH, (*hx, .84, 1.76), .075, 3, 'silver', (0, DH)).flip().move(0, .034, 0))
        g.add(ringf(ww, hh, .075, [(-.020, .018), (-.020, .036), (.012, .040), (.016, .034)], 'gasket').flip().move(cx, 0, cz))
        for z0, z1, c in ((.60, .70, 'blue'), (.70, .745, 'pink')):
            g.add(quad(w - .02, z1 - z0, None, None, c).rz(180).move(w / 2 + .01, .0355, (z0 + z1) / 2).ghost())
    if sgn < 0:
        g.scale(-1, 1, 1)
    g.add(stk('pinch', .088, .08).move(sgn * .083, -.0015, 1.36))
    if sgn > 0:
        g.add(stk('nolean', .24, .12).move(cx, -.0050, .56))
    return g


def bk(x0, x1, z0, z1):
    """面板后面的墙：补住缝，不让天光漏进来"""
    a, b = sorted((x0, x1))
    p = quad(b - a, z1 - z0, None, None, 'panel2').move((a + b) / 2, .0015, (z0 + z1) / 2)
    p.span = (0, 1.9)
    return p


def head(xd, kind):
    """门上面的斜面板：lcd 两块液晶、led 点阵屏、map 路线图"""
    g = Grp()
    w = .74
    pf = [(.0, 1.985), (.098, 1.985), (.112, 2.000), (.172, 2.222), (.175, 2.234), (.192, 2.242)]
    g.add(sweep(pf, xd - w, xd + w, 6, 'panel2', 30))
    for s in (-1, 1):
        x = xd + (w if s > 0 else -w - .014)
        g.add(yzp([(0, 1.985), (.098, 1.985), (.112, 2.0), (.172, 2.222), (.175, 2.236), (0, 2.236)], x, x + .014, 0, 'white'))
    f = Grp()
    if kind == 'lcd':
        f.add(box(-.375, -.016, -.106, .375, .004, .106, .006, 'n', None, 'ink'))
        for x, n in ((-.186, 'lcd'), (.186, 'lcd2')):
            f.add(quad(.350, .350 * 260 / 460, SUV[n], 'M_screen').move(x, -.0165, 0))
    elif kind == 'led':
        f.add(box(-.60, -.020, -.086, .60, .004, .086, .007, 'n', .6, 'ink'), quad(1.14, 1.14 * 96 / 760, SUV['led'], 'M_screen').move(0, -.0205, 0))
    else:
        f.add(box(-.66, -.006, -.092, .66, .002, .092, .003, 'n', .7, 'silver'), quad(1.30, 1.30 * 132 / 1010, AUV['route'], 'M_ads').move(0, -.0068, 0))
    f.rx(math.degrees(math.atan2(.060, .222))).move(xd, -.142, 2.111)
    g.add(f)
    g.add(cyl(.017, .012, 10, .003, col='red').rx(90).move(xd - .67, -.150, 2.12), cyl(.017, .012, 10, .003, col='green').rx(90).move(xd - .62, -.150, 2.12))   # 开关门提示灯
    return g


ADNAMES = [n for n, w, h, _, _ in TT.ADS if n != 'route']


# ------------------------------------------------------------ 一侧车身

def flank(S, s, plan):
    """一整侧：墙、窗、门框、广告、座位、行李架。plan 见 make"""
    A = lambda *g: S.add(side(Grp().add(*g), s))
    N = lambda *g: S.add(side(Grp().add(*g), s, True))               # 贴墙的薄件，不挡 AO
    k = 1 if s == 'n' else -1
    U = 'poleY'
    ed = [-L, *[v for x in DX for v in (x - DW / 2, x + DW / 2)], L]
    ads = iter(plan['ads'])
    wx = [x0 - .03 if q < 0 else x0 + n * SP + .03 for x0, n, _, wings in plan['bench'] for q, _ in wings]
    for a, b in zip(ed[::2], ed[1::2]):
        mid = a > -8 and b < 8
        wins = [(a + .79, a + 2.51), (a + 2.59, b - .79)] if mid else ([(a + .48, b - .78)] if a < -8 else [(a + .78, b - .48)])
        cuts = [a, *[v for w in wins for v in (w[0] - .04, w[1] + .04)], b]
        zs = (.44, 1.84)
        for i in range(0, len(cuts) - 1):                            # 墙：窗板和窗间板
            x0, x1 = cuts[i], cuts[i + 1]
            if x1 - x0 < .005:
                continue
            w = [w for w in wins if x0 < sum(w) / 2 < x1]
            if w:
                A(plate(x0, x1, *zs, (*w[0], *WINZ), .09, 3, 'panel', (0, 1.9)))
                X, Z = np.linspace(x0, x1, max(1, round((x1 - x0) / .6)) + 1), (0, .2, .44)
            else:
                X, Z = np.linspace(x0, x1, max(1, round((x1 - x0) / .30)) + 1), (0, .16, .40, .80, 1.15, 1.50, 1.84)
                for v in [v for v in wx if x0 + .05 < v < x1 - .05]:                    # 挡板脚下的暗角收在它两边，别拖成一大片
                    X = np.array(sorted([u for u in X if abs(u - v) > .13 or u in (x0, x1)] + [u for u in (v - .10, v - .014, v + .014, v + .10) if x0 + .01 < u < x1 - .01]))
            p = sheet(np.array([[(x, 0, z) for z in Z] for x in X]), 'panel', 10); p.span = (0, 1.9)
            A(out_(p, (0, -1, 0)))
            if i:
                N(box(x0 - .004, -.003, .06, x0 + .004, 0, 1.84, 0, 'nbt', None, 'silver'))
        N(box(a + (.012 if a > -L else 0), -.010, 0, b - (.012 if b < L else 0), 0, .075, .004, 'nb', .8, 'kick'), box(wins[0][0] - .06, -.030, .866, wins[-1][1] + .06, 0, .888, .006, 'n', .7, 'white'))
        for j, w in enumerate(wins):                                 # 窗
            ww, hh, cx, cz = w[1] - w[0], WINZ[1] - WINZ[0], sum(w) / 2, sum(WINZ) / 2
            pf = [(-.024, .052), (-.024, .004), (-.010, -.011), (.018, -.011), (.024, 0)]
            N(ringf(ww, hh, .09, pf, 'graph').move(cx, 0, cz), glass(ww - .02, hh - .02, .044, 1.5).move(cx, 0, cz))
            if j == 0:                                               # 上面一条能拉开
                N(box(w[0] + .02, .006, 1.452, w[1] - .02, .048, 1.476, .004, 'n', .8, 'silver'))
                for x in (w[0] + .22, w[1] - .22):
                    N(cbox(x, -.004, 1.476, .07, .020, .020, .004, col='graph'))
            A(box(w[0] - .015, -.040, 1.732, w[1] + .015, 0, 1.806, .010, 'n', .7, 'white'))                    # 卷帘盒
            z = plan['blind'].get(round(cx * k, 1))
            if z:
                u = TUV['blind']
                f = min(1, (1.74 - z) / .88)
                q = sheet(np.array([[(x, .010 + .003 * math.sin(t * 7), zz) for t, zz in enumerate(np.linspace(z, 1.75, 4))] for x in np.linspace(w[0] + .025, w[1] - .025, 5)]), None, 60, (u[0], u[1], u[2], u[1] + (u[3] - u[1]) * f))
                q.m = 'M_train'
                N(out_(q, (0, -1, 0)), box(w[0] + .02, -.002, z - .022, w[1] - .02, .020, z + .002, .005, '', .8, 'silver'), cbox(cx, -.012, z - .020, .10, .012, .018, .003, col='graph'))
        # 窗上沿往里收的广告板
        m = max(2, round((b - a) / .535))
        lo = a + (.0 if a < -8 else .125)
        hi = b - (.0 if b > 8 else .125)
        A(sweep([(0, 1.84), (.010, 1.885), (.020, 1.900), (.170, 2.230), (.185, 2.238)], lo, hi, m, 'panel', 40))
        for x, q in ((lo - .016, a > -8), (hi, b < 8)):
            if q:
                A(yzp([(0, 1.84), (.010, 1.885), (.020, 1.9), (.170, 2.23), (.185, 2.238), (0, 2.238)], x, x + .016, 0, 'white'))
        sl = math.degrees(math.atan2(.150, .330))
        for d, z in ((.0145, 1.888), (.1755, 2.2405)):               # 上下两条铝槽
            N(box(lo + .01, -.009, -.0095, hi - .01, .003, .0095, .003, 'n', .9, 'silver').rx(sl).move(0, -d, z))
        nn = int((hi - lo - .04) / .533)
        x = (lo + hi) / 2 - nn * .533 / 2
        for i in range(nn):
            n = next(ads)
            q = quad(.515, .515 * TT.AH / TT.AW - .012, AUV[n], 'M_ads').move(0, -.0032, 0)
            N(q.rx(sl).move(x + (i + .5) * .533, -.0955, 2.064))
    for i, xd in enumerate(DX):                                      # 门框、门上面板、门槛
        x = xd * k
        for q in (-1, 1):
            N(box(x + q * DW / 2, -.014, 0, x + q * (DW / 2 + .042), .10, 1.990, .006, 'bnt', .5, 'silver'))
            N(bk(x + q * DW / 2, x + q * .80, 1.84, 2.26))
        N(box(x - DW / 2, -.014, DH, x + DW / 2, .10, 1.990, 0, 'tnwe', .5, 'silver'), bk(x - DW / 2, x + DW / 2, 1.985, 2.26))
        A(head(x, plan['head'][i]))
        A(box(x - DW / 2, -.005, -.02, x + DW / 2, SKIN, .003, 0, 'bsn', .5, 'steel'))
        for t in (.022, .052, .085):
            N(box(x - DW / 2, t, .003, x + DW / 2, t + .010, .005, 0, 'b', None, 'chrome'))
    # 座位和配套
    for x0, n, kinds, wings in plan['bench']:
        A(bench(n, kinds, x0))
        w = n * SP
        for q, e in wings:
            A(wing(x0 - .03 if q < 0 else x0 + w + .03, -q))
        for q in {-1, 1} - {q for q, _ in wings}:
            A(cheek(x0 if q < 0 else x0 + w, q))
        ps = [x0 + 3 * SP, x0 + 6 * SP] if n == 9 else []
        for x in ps:
            A(pole(x))
        a, b = x0 - .02, x0 + w + .02
        A(rack(a, b, [a + .02, (a * 3 + b) / 4, (a + b) / 2, (a + b * 3) / 4, b - .02] if n == 9 else [a + .02, (a + b) / 2, b - .02]))
        X0, X1 = sorted((k * (x0 - .045), k * (x0 + w + .045)))
        Y = (lambda d: W1 - d) if s == 'n' else (lambda d: W0 + d)
        S.solid(X0, min(Y(0), Y(.53)), 0, X1, max(Y(0), Y(.53)), SZ - .003)
        S.solid(X0, min(Y(0), Y(.13)), SZ - .003, X1, max(Y(0), Y(.13)), .88)
        for q, e in wings:
            x = k * (x0 - .03 if q < 0 else x0 + w + .03)
            S.solid(x - .02, min(Y(0), Y(.61)), 0, x + .02, max(Y(0), Y(.61)), 2.3)
        for x in ps:
            S.solid(k * x - .02, min(Y(.53), Y(.62)), 0, k * x + .02, max(Y(.53), Y(.62)), 2.3)
        S.solid(k * a if k > 0 else k * b, min(Y(0), Y(.385)), 1.75, k * b if k > 0 else k * a, max(Y(0), Y(.385)), 1.88)
    # 吊环横杆，通长一根
    A(tube([(-9.86, -RAIL_D, RAIL_Z), (9.86, -RAIL_D, RAIL_Z)], .0135, 8, col='chrome'))
    for x in (-9.86, 9.86):
        A(tube([(x, -RAIL_D, RAIL_Z), (x, -RAIL_D, 2.37)], .0135, 8, cap=False, col='chrome'), ball(.018, .018, .018, 8, 5, 'steel').move(x, -RAIL_D, RAIL_Z))



# ------------------------------------------------------------ 两头

def endwall(S, x, yaw, tag):
    """车厢尽头：连廊门、屏、海报。局部坐标同样是朝 -Y"""
    A = lambda *g, gh=False: S.add((Grp().add(*g).ghost() if gh else Grp().add(*g)).put(x, 1.5, 0, yaw))
    N = lambda *g: A(*g, gh=True)
    w, o, h = 1.45, .42, 1.90
    for a, b in ((-w, -o), (o, w)):
        P = np.array([[(q, 0, z) for z in np.linspace(0, 2.40, 8)] for q in np.linspace(a, b, 5)])
        p = sheet(P, 'panel', 10); p.span = (0, 1.9)
        A(out_(p, (0, -1, 0)))
        N(box(a if a < 0 else o + .046, -.010, 0, b if b > 0 else -o - .046, 0, .075, .004, 'nb', .6, 'kick'))
    p = sheet(np.array([[(q, 0, z) for z in (h, 2.15, 2.40)] for q in np.linspace(-o, o, 4)]), 'panel', 10); p.span = (0, 1.9)
    A(out_(p, (0, -1, 0)))
    N(box(-o - .045, -.016, 0, -o, .10, h + .045, .006, 'b', .5, 'silver'), box(o, -.016, 0, o + .045, .10, h + .045, .006, 'b', .5, 'silver'), box(-o, -.016, h, o, .10, h + .045, .006, 'we', .5, 'silver'))
    N(box(-.57, -.060, 2.045, .57, 0, 2.215, .010, 'n', .5, 'ink'), quad(1.06, 1.06 * 96 / 760, SUV['led'], 'M_screen').move(0, -.0605, 2.130))
    N(stk('carno', .30, .10).move(.98, -.002, 2.13), stk('silent' if tag == 'e' else 'cool', .27 if tag == 'e' else .24, .08).move(-.95, -.002, 2.10))
    for q, n in ((-.94, 'novel' if tag == 'e' else 'fest'), (.94, 'manner' if tag == 'e' else 'prompt')):         # 带框的海报
        N(box(q - .275, -.014, 1.285, q + .275, 0, 1.675, .005, 'n', None, 'silver'), quad(.515, .515 * TT.AH / TT.AW, AUV[n], 'M_ads').move(q, -.0146, 1.48))
    # 连廊：折叠的风挡，尽头是下一节车厢
    P = []
    for i, y in enumerate(np.linspace(.10, .46, 9)):
        r = .012 if i % 2 else -.022
        P.append([(-o - .02 + r, y, 0), (-o - .02 + r, y, 1.2), (-o - .02 + r, y, h + .02 - r), (0, y, h + .02 - r), (o + .02 - r, y, h + .02 - r), (o + .02 - r, y, 1.2), (o + .02 - r, y, 0)])
    q = sheet(np.array(P), 'slate', 20)
    n, _ = face_normals(q.v, q.f)
    c = q.v[q.f[:, 0]] - (0, .3, 1.0)
    A(q.flip() if np.sum(n * c) > 0 else q)
    A(box(-o - .02, .0015, -.01, o + .02, .47, .004, 0, 'bwen', .3, 'steel'), quad(.88, .88 * 764 / 330, TUV['nextcar'], 'M_train').move(0, .462, .88 * 764 / 330 / 2))
    # 门
    g = Grp()
    hx, hz = (-.19, .19), (.62, 1.74)
    g.add(plate(-o, o, .012, h, (*hx, *hz), .08, 3, 'doorin', (0, h)), ringf(.38, 1.12, .08, [(-.02, .016), (-.02, -.002), (-.008, -.007), (.010, -.007), (.013, 0)], 'gasket').move(0, 0, 1.18), glass(.36, 1.10, .014, .7).move(0, 0, 1.18))
    g.add(box(-.33, -.004, .10, .33, 0, .50, .0036, 'n', None, 'doorin'), box(.335, -.028, .92, .357, 0, 1.22, .006, 'n', None, 'graph'), box(o - .012, -.004, .012, o, .03, h, 0, 'b', .5, 'rubber'))
    g.add(stk('pinch', .088, .08).move(.295, -.0015, 1.40))
    name = 'A_gate_' + tag
    m = Grp().add(g).put(0, 0, 0, yaw)
    d = 1 if tag == 'e' else -1
    m.move(x + d * .040, 1.5, 0)
    S.mover(name, (x + d * .040, 1.5, 0), m, 'slide', (0, 0, 1), .80 * d, 1.0, 'switch')
    S.solid(x + d * .03, 1.5 - o, 0, x + d * .08, 1.5 + o, h, 'C_gate_' + tag, (x + d * .040, 1.5, 0))
    # 碰撞：端墙开着门洞，风挡尽头封死
    X = sorted((x, x + d * .12))
    S.solid(X[0], -.2, 0, X[1], 1.5 - o, 3.2); S.solid(X[0], 1.5 + o, 0, X[1], 3.2, 3.2); S.solid(X[0], 1.5 - o, h, X[1], 1.5 + o, 3.2)
    X = sorted((x + d * .46, x + d * .60))
    S.solid(X[0], .9, 0, X[1], 2.1, 3.2)
    X = sorted((x + d * .10, x + d * .60))
    S.solid(X[0], 1.5 - o - .15, 0, X[1], 1.5 - o - .01, 2.4); S.solid(X[0], 1.5 + o + .01, 0, X[1], 1.5 + o + .15, 2.4)
    S.solid(X[0], .9, -.2, X[1], 2.1, 0)


# ------------------------------------------------------------ 天花板

def ceiling(S):
    C = lambda *g: S.add(*g, to='Ceiling')
    n = 22
    pf = [(.185, 2.238), (.250, 2.290), (.37, 2.334), (.56, 2.368), (.78, 2.386), (1.16, 2.396), (1.17, 2.372), (1.45, 2.370)]
    for s in 'ns':
        g = Grp([sweep(pf, -L, L, n, 'white', 40)])
        for x0 in np.linspace(-9.75, 6.55, 6):                       # 六段灯带
            x1 = x0 + 3.13
            g.add(box(x0, -.925, 2.358, x1, -.795, 2.392, .012, 't', .8, 'cloud').ghost())
            g.add(box(x0 + .03, -.905, 2.349, x1 - .03, -.815, 2.372, .008, 't', .8, 'white').mat('M_lamp_train').ghost())
        k = 38
        for i in range(k):                                           # 送风口
            g.add(quad(2 * 9.7 / k, .115, TUV['slat'], 'M_train').rx(90).move(-9.7 + (i + .5) * 2 * 9.7 / k, -1.255, 2.3688).ghost())
        C(side(g, s))
    for x in (-6.4, -3.2, 0, 3.2, 6.4):                              # 横流风扇
        g = Grp([box(-.46, -.105, 2.340, .46, .105, 2.371, .012, 't', None, 'cloud')])
        for y in (-.062, -.031, 0, .031, .062):
            g.add(box(-.42, y - .005, 2.332, .42, y + .005, 2.3405, 0, 't', None, 'slate').ghost())
        C(g.move(x, 1.5, 0))
    for x, names in HANG:                                            # 吊挂广告：两张并排，前后两面
        g = Grp([box(-.545, -.011, 2.322, .545, .011, 2.350, .004, '', None, 'silver')])
        for q in (-.45, .45):
            g.add(box(q - .012, -.006, 2.345, q + .012, .006, 2.372, 0, 'tb', None, 'steel'))
        for i, nm in enumerate(names):
            back = i > 1
            cx = (-.266, .266)[i % 2]
            u = AUV[nm]
            P = np.array([[(cx + (a - .5) * .515, -.0025, 1.970 + .354 * t) for t in np.linspace(0, 1, 4)] for a in (0, .5, 1)])
            bow = np.array([[.014 * (1 - t) ** 2 * (1 if i % 2 else -1) for t in np.linspace(0, 1, 4)] for a in (0, 1, 2)])
            P[..., 1] += bow * (1 if not back else -1)
            p = sheet(P, None, 60, u)
            p.m = 'M_ads'
            p = out_(p, (0, -1, 0))
            if back:
                p.rz(180)
            g.add(p.ghost())
        C(g.put(x, 1.5, 0, 270))


HANG = [(-8.05, ('school', 'coffee', 'soy', 'fest')), (-4.75, ('attention', 'blank', 'ski', 'align')), (-1.95, ('fest', 'move', 'manner', 'eyedrop')),
        (1.95, ('scam', 'ramen', 'novel', 'school')), (4.75, ('quant', 'onsen', 'prompt', 'sandbox')), (8.05, ('distill', 'barber', 'coffee', 'attention'))]


# ------------------------------------------------------------ 地面、外皮、站台、窗外

def deck(S):
    def cell(x0, x1, name, nx, ny=5):
        u = TUV[name]
        P = np.array([[(x, y, 0) for y in np.linspace(W0, W1, ny + 1)] for x in np.linspace(x0, x1, nx + 1)])
        p = sheet(P, None, 10)
        q = p.v[p.f]
        # 图横着是车宽，竖着沿车长
        p.uv = np.stack([u[0] + (q[..., 1] - W0) / (W1 - W0) * (u[2] - u[0]), u[1] + (q[..., 0] - x0) / (x1 - x0) * (u[3] - u[1])], -1)
        p.m = 'M_train'
        S.add(out_(p, (0, 0, 1)))
    ed = [-L, *[v for x in DX for v in (x - .75, x + .75)], L]
    for a, b in zip(ed[::2], ed[1::2]):
        n = round((b - a) / .98)
        for i in range(n):
            cell(a + (b - a) * i / n, a + (b - a) * (i + 1) / n, 'flrA', 2)
    for x in DX:
        cell(x - .75, x + .75, 'flrD', 3)
    S.solid(-L - .7, -.12, -.2, L + .7, 3.12, 0)


def body(S, s):
    """侧墙的碰撞和墙顶；南侧再加车身外皮（站在站台上看得到）"""
    Y = (lambda d: W1 + d) if s == 'n' else (lambda d: W0 - d)
    ed = [-L - .1, *[v for x in DX for v in (x - DW / 2, x + DW / 2)], L + .1]
    for a, b in zip(ed[::2], ed[1::2]):
        S.solid(a, min(Y(0), Y(.17)), 0, b, max(Y(0), Y(.17)), 3.2)
    for x in DX:
        S.solid(x - DW / 2, min(Y(0), Y(.17)), DH, x + DW / 2, max(Y(0), Y(.17)), 3.2)
        if s == 'n' or x:                                            # 只有正门外面有站台，别的门开了也走不出去
            S.solid(x - DW / 2, min(Y(.075), Y(.17)), 0, x + DW / 2, max(Y(.075), Y(.17)), DH)
    A = lambda *g: S.add(side(Grp().add(*g), s))
    A(box(-L, -.19, 2.240, L, SKIN, 2.250, 0, 'nswe', 1.2, 'linen'))                       # 天花板藏起来时露出的墙顶
    if s == 'n':
        return
    N = lambda *g: S.add(side(Grp().add(*g), s, True))
    k = -1
    ed = [-L, *[v for x in DX for v in (x - DW / 2, x + DW / 2)], L]
    for a, b in zip(ed[::2], ed[1::2]):
        mid = a > -8 and b < 8
        wins = [(a + .79, a + 2.51), (a + 2.59, b - .79)] if mid else ([(a + .48, b - .78)] if a < -8 else [(a + .78, b - .48)])
        cuts = [a, *[v for w in wins for v in (w[0] - .04, w[1] + .04)], b]
        for x0, x1 in zip(cuts, cuts[1:]):
            if x1 - x0 < .005:
                continue
            w = [w for w in wins if x0 < sum(w) / 2 < x1]
            if w:
                p = plate(x0, x1, -.12, 2.30, (*w[0], *WINZ), .09, 3, 'chrome', (-.2, 2.4))
            else:
                p = quad(x1 - x0, 2.42, None, None, 'chrome').move((x0 + x1) / 2, 0, 1.09); p.span = (-.2, 2.4)
            A(p.flip().move(0, SKIN, 0))
        for w in wins:
            cx, cz = sum(w) / 2, sum(WINZ) / 2
            N(ringf(w[1] - w[0], WINZ[1] - WINZ[0], .09, [(-.024, .0525), (-.024, SKIN), (-.012, SKIN + .008), (.016, SKIN + .008), (.022, SKIN)], 'graph').flip().move(cx, 0, cz))
        for z0, z1, c in ((.60, .70, 'blue'), (.70, .745, 'pink'), (2.02, 2.05, 'blue')):
            q = quad(b - a, z1 - z0, None, None, c).rz(180).move((a + b) / 2, SKIN + .0015, (z0 + z1) / 2)
            N(q)
        for z in (.18, .26, .34, .42):                                                      # 不锈钢车身的压筋
            N(box(a + .02, SKIN - .001, z, b - .02, SKIN + .006, z + .016, 0, 's', 1.5, 'silver'))
    for x in DX:
        A(quad(DW, .37, None, None, 'chrome').rz(180).move(x, SKIN, 2.115), quad(DW + .04, .123, None, None, 'silver').rz(180).move(x, SKIN + .001, -.0585))
        N(box(x - DW / 2 - .02, .10, DH, x + DW / 2 + .02, SKIN + .022, DH + .022, 0, 's', .7, 'silver'))
        for q in (-1, 1):
            N(box(x + q * DW / 2, .10, 0, x + q * (DW / 2 + .02), SKIN + .010, DH, 0, 'sbt', .7, 'silver'))
    # 车顶边：圆过去
    a = np.radians(np.linspace(0, 80, 6))
    A(sweep([(-SKIN + .26 * (1 - math.cos(t)), 2.30 + .26 * math.sin(t)) for t in a][::-1], -L, L, 8, 'cloud', 60))
    N(box(1.05, SKIN - .004, 2.085, 2.05, SKIN + .014, 2.265, .008, 's', .5, 'ink'), quad(.94, .94 * 84 / 456, SUV['side'], 'M_screen').rz(180).move(1.55, SKIN + .0145, 2.175), stk('carno', .34, .10).rz(180).move(-1.02, SKIN + .002, 1.86))
    A(box(-L, .02, -1.46, L, SKIN - .02, -.12, 0, 'stb', 2.0, 'graph'))


def platform(S):
    """站台一小块，跟着列车开动可以整块滑走"""
    g = Grp()
    u, t = TUV['plat'], TUV['tact']
    X0, X1, Y0, Y1 = -2.0, 2.0, -1.5, -.115

    def tile(x0, x1, y0, y1, uv, n, sz=1.6, sy=None):
        P = np.array([[(x, y, 0) for y in np.linspace(y0, y1, 3)] for x in np.linspace(x0, x1, n + 1)])
        p = sheet(P, None, 10)
        q = p.v[p.f]
        sy = sy or sz
        a = (q[..., 0] - x0) / sz
        a = a - np.floor(a.min(1, keepdims=True) + 1e-6)
        p.uv = np.stack([uv[0] + a * (uv[2] - uv[0]), uv[1] + (q[..., 1] - y0) / sy * (uv[3] - uv[1])], -1)
        p.m = 'M_train'
        return out_(p, (0, 0, 1))
    g.add(tile(X0, X1, -1.5, -.70, u, 10), tile(X0, X1, -.70, -.30, t, 10, 1.6, .40))
    g.add(box(X0, -.30, -.30, X1, Y1, 0, 0, 'bs', .5, 'cloud'), box(X0, Y0, -.30, X1, Y0 + .001, 0, 0, 'bnt', .5, 'cement'), box(X0, -.150, -.0, X1, -.115, .0015, 0, 'b', .5, 'stone').ghost())
    # 护栏和方向牌
    for x in np.linspace(X0 + .06, X1 - .06, 5):
        g.add(cbox(x, -1.44, 0, .05, .05, 1.12, .006, 'b', col='white'))
    g.add(tube([(X0, -1.44, 1.135), (X1, -1.44, 1.135)], .024, 8, col='silver'))
    g.add(box(X0 + .02, -1.452, .10, X1 - .02, -1.430, 1.04, .006, '', .5, 'wallblue'))
    for x, n in ((-1.30, 'fest'), (-.43, 'school'), (.43, 'manner'), (1.30, 'ramen')):
        w = .80
        g.add(box(x - w / 2 - .012, -1.4305, .27, x + w / 2 + .012, -1.420, .27 + w * TT.AH / TT.AW + .024, .003, 's', None, 'silver'), quad(w, w * TT.AH / TT.AW, AUV[n], 'M_ads').rz(180).move(x, -1.4192, .282 + w * TT.AH / TT.AW / 2))
    q = box(-1.0, -.022, 1.32, 1.0, .022, 1.32 + .422, .008, '', .6, 'white')
    g.add(q.move(0, -1.44, 0), quad(1.98, 1.98 * 190 / 900, TUV['toward'], 'M_train').rz(180).move(0, -1.4165, 1.531))
    for x in (-.86, .86):
        g.add(tube([(x, -1.44, 1.10), (x, -1.44, 1.80)], .020, 7, col='graph'))
    g.add(Grp().add(herb('sage', 3, ('leaf2', 'leaf'), .10, .19)).scale(1.5).move(-1.62, -1.22, 0), Grp().add(herb('cloud', 8, ('leaf', 'leaf3'), .09, .17)).scale(1.6).move(1.60, -1.22, 0))
    r = random.Random(4)
    for i in range(16):
        g.add(petal3(r, r.uniform(-1.9, 1.9), r.uniform(-1.35, -.2), .002))
    S.mover('A_platform', (0, 0, 0), g, 'slide', (1, 0, 0), -26.0, 6.0, 'switch')
    c = 'C_platform'
    S.solid(X0 - .3, Y0 - .2, -.3, X1 + .3, -.05, 0, c, (0, 0, 0))
    S.solid(X0 - .3, Y0 - .2, 0, X1 + .3, Y0 + .10, 3.2, c); S.solid(X0 - .3, Y0, 0, X0, -.05, 3.2, c); S.solid(X1, Y0, 0, X1 + .3, -.05, 3.2, c)


def petal3(r, x, y, z, s=(.017, .027)):
    k, a = r.uniform(*s), r.uniform(0, 360)
    q = [(-1, 0), (.1, -.62), (.9, -.30), (.72, 0), (.9, .30), (.1, .62)]
    return Part([(u * k, v * k, .001 + .004 * u * u) for u, v in q], [(0, 1, 2, 3), (0, 3, 4, 5)], col=r.choice(('pink', 'sakura3', 'sakura2'))).rz(a).move(x, y, z).ghost()


PER = 21.6                                            # 贴图一个周期多长（米）
SCR = [(.10, -1.42), (1.10, -1.36), (1.95, -1.05), (2.42, -.52), (2.50, .10), (2.50, 1.0), (2.50, 2.0), (2.50, 3.40), (2.25, 4.10), (1.50, 4.70), (.30, 5.00)]
SCV = [0, .060, .105, .150, .2150, .3985, .6024, .888, .945, .985, .998]


def scroll(S):
    """窗外一圈：跑道形，截面像半根管子，上到车顶下到路基，从哪扇窗看出去都是满的。
    U 是从两侧中点起往东的弧长 / 21.6 米，两侧世界方向一致；游戏里推 U 就是开车。"""
    pts = [(x, 0.0, 1.0, x) for x in np.linspace(0, 13, 3)]                                # (x, 法线 x, 法线 y, 弧长)
    R_ = 1.45
    for t in np.linspace(0, math.pi / 2, 7)[1:]:
        pts.append((13, math.sin(t), math.cos(t), 13 + t * (R_ + 2.5)))
    V, F, T = [], [], []
    for sy in (1, -1):
        for sx in (1, -1):
            o = len(V)
            for x, nx, ny, s in pts:
                for (d, z), v in zip(SCR, SCV):
                    V.append((sx * (x + nx * (R_ + d)), 1.5 + sy * ny * (R_ + d), z)); T.append((sx * s / PER, v))
            m = len(SCR)
            for i in range(len(pts) - 1):
                for j in range(m - 1):
                    q = (o + i * m + j, o + (i + 1) * m + j, o + (i + 1) * m + j + 1, o + i * m + j + 1)
                    F.append(q[::-1] if sx * sy > 0 else q)
    p = Part(V, F, 'M_window_scroll', 10)
    T = np.array(T)
    p.uv = T[p.f]
    p.uv[..., 0] += 2.0                                                                    # 都挪成正数
    n, _ = face_normals(p.v, p.f)
    c = p.v[p.f].mean(1) - (0, 1.5, 1.5)
    if (n * c).sum() > 0:
        p.flip()
    S.add(p, to='V_0_1')


# ------------------------------------------------------------ 遗落的东西

def lifemarks(S):
    A = S.add
    r = random.Random(21)
    zr = 1.8855                                       # 行李架面

    def at(g, x, y, z=0, a=0):
        return A(Grp().add(g).rz(a).move(x, y, z))

    def settle(g, x, y, z, a=0):
        """转好以后按外接盒落位：盒子中心对到 (x, y)，底面放到 z"""
        g = Grp().add(g).rz(a)
        v = np.concatenate([p.v for p in g])
        lo, hi = v.min(0), v.max(0)
        return A(g.move(x - (lo[0] + hi[0]) / 2, y - (lo[1] + hi[1]) / 2, z - lo[2]))
    settle(backpack().rx(-90), 2.02, 2.725, zr, 94)
    settle(carton(.34, .25, .17, 'boxprint', 'label1'), 2.92, 2.735, zr, -3)
    settle(shopbag(.25, .15, .25, 6), 4.62, 2.72, zr, 8)
    settle(whale_plush('whale').scale(1.2), -1.755, .30, 1.898, -28)                                                       # 被忘在架子上的鲸鱼
    settle(carton(.32, .24, .15, None, 'label2', col='card2'), -4.20, .245, zr, 5)
    A(Grp().add(umbrella('coral', .84)).ry(14).move(7.505, 2.66, .004))                                       # 靠在挡板边的伞
    q = sheet(np.array([[(x, y, .003 * math.sin(x * 22 + 1) * math.sin(y * 13)) for y in np.linspace(-.16, .16, 9)] for x in np.linspace(-.115, .115, 5)]), None, 70, TUV['news'])
    q.m = 'M_train'
    q.rz(24).move(3.75, 2.67, 0)
    q.v[:, 2] += np.interp(W1 - q.v[:, 1], (.16, .28, .42, .49), (.428, .440, .447, .441)) + .015              # 报纸顺着座面的弧度
    A(out_(q, (0, 0, 1)).both(.002))
    at(bookflat(6, .115, .175)[0], -3.55, .345, SZ - .002, 17)
    at(pet('tea', 'amber', lie=True), 5.02, 2.22, .001, 62)
    at(can('coffee'), -9.86, 2.72, .0, 0)
    at(softpack('chips', .15, .20, .05, 5, True), 9.62 - 1.10, .33, SZ - .002, -20)
    for x0, y0, n in ((0, .55, 13), (0, 2.4, 6), (-6.4, 1.2, 8), (6.4, 1.6, 9), (2.6, 1.5, 6), (-3.4, 1.7, 5)):
        for _ in range(n):
            x, y = x0 + r.gauss(0, .40), min(2.3, max(.12, y0 + r.gauss(0, .38)))
            A(petal3(r, x, y, .0015))


def fittings(S):
    """灭火器、紧急通报器、轮椅空位、各种贴纸"""
    A = lambda s, *g: S.add(side(Grp().add(*g), s))
    N = lambda s, *g: S.add(side(Grp().add(*g), s, True))

    def sos(s, x):
        N(s, box(x - .085, -.030, 1.30, x + .085, 0, 1.53, .008, 'n', None, 'white'), stk('sos', .150, .06).move(x, -.0306, 1.415))
    sos('n', .87); sos('s', 5.53); sos('s', -7.27)
    for s, x, n, w, z in (('n', -.87, 'cool', .22, 1.44), ('s', .87, 'silent', .26, 1.44), ('s', -.87, 'cool', .22, 1.44), ('n', 5.53, 'silent', .26, 1.44), ('n', -5.53, 'silent', .26, 1.44), ('n', 7.27, 'cool', .22, 1.44), ('s', -5.53, 'cool', .22, 1.44)):
        N(s, stk(n, w, .10).move(x, -.002, z))
    for s, x in (('n', 2.02), ('n', 4.78), ('s', 2.02), ('s', -1.62)):
        N(s, stk('hands', .20, .10).move(x, .038, .965))
    N('s', stk('priority', .42, .06).move(8.28, .036, 1.585))                              # 西端南侧：优先席
    # 西端北侧：轮椅、婴儿车空位
    x0, x1 = -9.60, -7.80
    for z in (.72, .92):
        A('n', tube([(x0, 0, z), (x0, -.075, z), (x1, -.075, z), (x1, 0, z)], .0145, 8, col='silver' if z < .8 else 'poleY'))
    A('n', box(x0 + .10, -.052, .16, x1 - .10, 0, .60, .012, 'n', .5, 'panel2'))
    for i in range(3):
        N('n', quad(.50, .20, TUV['grille'], 'M_train').move(x0 + .37 + i * .53, -.0526, .38))
    N('n', stk('wheel', .20, .09).move(-7.42, -.002, 1.47))
    g = Grp([stk('wheel', .74, .09)]).rx(-90).move(-8.70, 2.32, .0015)
    S.add(g.ghost())
    S.solid(x0 - .02, W1 - .095, 0, x1 + .02, W1, .95)
    # 东端南角：灭火器
    g = Grp([box(-.11, -.03, .10, .11, 0, .62, .006, 'n', None, 'white'), lathe([(.050, 0), (.058, .010), (.058, .36), (.040, .405), (.016, .425), (0, .425)], 14, col='red', edge=(0,)).move(0, -.095, .10)])
    g.add(cyl(.011, .05, 8, col='graph').move(0, -.095, .525), box(-.012, -.150, .565, .012, -.070, .578, 0, '', None, 'graph'), box(-.012, -.150, .590, .012, -.070, .600, 0, '', None, 'silver'))
    g.add(tube(curve([(.010, -.095, .555), (.060, -.100, .53), (.074, -.100, .40), (.064, -.110, .22)], 8), .0075, 5, col='rubber'), lathe([(.0590, .15), (.0590, .27)], 14, col='white').move(0, -.095, .10), tube([(-.061, -.05, .30), (-.061, -.155, .30), (.061, -.155, .30), (.061, -.05, .30)], .004, 4, col='silver'))
    S.add(g.copy().put(9.985, .26, 0, 270), Grp([stk('ext', .19, .08)]).put(9.983, .26, .78, 270))
    S.solid(9.82, .14, 0, 10, .38, .65)


# ------------------------------------------------------------ 组装

def make(wins=None):
    S = Room('train_inside', '镜原线 3 号车')
    S.default = 'M_train_in'
    deck(S)
    A3, B3 = ('seatA', 'seatA', 'seatA', 'seatB', 'seatB', 'seatB'), ('seatB', 'seatB', 'seatB', 'seatA', 'seatA', 'seatA')
    q = [n for n in ADNAMES]
    r = random.Random(12)

    def deal(n):
        """发广告：相邻不重样"""
        out = []
        while len(out) < n:
            p = q[:]
            r.shuffle(p)
            if out and p[0] in out[-3:]:
                p = p[4:] + p[:4]
            out += p
        return out
    long_, short = 1.0625, 4
    # 局部坐标：北侧 x 就是世界 x；南侧世界 x = -局部 x
    flank(S, 'n', dict(ads=deal(40), blind={2.0: 1.30, -3.4: 1.52, 8.6: 1.60}, head=('lcd', 'led', 'map'),
                       bench=[(-5.3375, 9, A3, ((-1, 1), (1, 1))), (long_, 9, B3, ((-1, 1), (1, 1))), (7.76, 4, ('seatA', 'seatB'), ((-1, 1),))]))
    flank(S, 's', dict(ads=deal(40), blind={-2.0: 1.44, 3.4: 1.62}, head=('led', 'lcd', 'map'),
                       bench=[(-5.3375, 9, B3, ((-1, 1), (1, 1))), (long_, 9, A3, ((-1, 1), (1, 1))), (7.76, 4, ('seatP',), ((-1, 1),)), (-7.76 - 4 * SP, 4, ('seatB', 'seatA'), ((1, 1),))]))
    body(S, 'n'); body(S, 's')
    endwall(S, L, 270, 'e'); endwall(S, -L, 90, 'w')
    ceiling(S)
    fittings(S)
    lifemarks(S)
    platform(S)
    scroll(S)
    # 车门：每扇一个对象
    for s, k in (('n', 1), ('s', -1)):
        for i, xd in enumerate(DX):
            for sg, nm in ((-1, 'l'), (1, 'r')):
                g = doorleaf(sg, s == 's' and i == 1)
                g = side(Grp().add(g).move(k * xd, .030, 0), s)
                name = 'A_door_%s%d_%s' % (s, i, nm)
                y = W1 + .030 if s == 'n' else W0 - .030
                S.mover(name, (xd, y, 0), g, 'slide', (sg * k, 0, 0), .645, 1.6, 'switch')
                a, b = sorted((xd, xd + sg * k * DW / 2))
                y0, y1 = sorted((y - k * .004, y + k * .036))
                S.solid(a, y0, 0, b, y1, DH, 'C_door_%s%d_%s' % (s, i, nm), (xd, y, 0))
    # 吊环：几只一组，绕横杆轻晃
    n = 0
    for s, k in (('n', 1), ('s', -1)):
        y = W1 - RAIL_D if s == 'n' else W0 + RAIL_D
        for i, (a, b) in enumerate(((-9.55, -7.95), (-7.02, -5.78), (-5.20, -3.98), (-3.78, -2.55), (-2.35, -1.16), (-.62, .62), (1.16, 2.35), (2.55, 3.78), (3.98, 5.20), (5.78, 7.02), (7.95, 9.55))):
            m = 5 if b - a > 1.5 else 4
            pri = s == 's' and a < -7.9
            g = Grp()
            for x in np.linspace(a, b, m):
                q = strap('poleY' if pri else 'white')
                q.rx(r.uniform(-1.6, 1.6)).rz(r.uniform(-5, 5))
                g.add(q.move(x, y, RAIL_Z))
            n += 1
            S.mover('A_strap_%02d' % n, ((a + b) / 2, y, RAIL_Z), g, 'turn', (1, 0, 0), 6, round(2.0 + (n * 7 % 5) * .15, 2), 'loop')
    layout(S)
    return S


def layout(S):
    S.spawn('entry', 0, .85, 0, 0)
    S.spawn('platform', 0, -.80, 0, 0)
    S.door('exit', '下车', 0, 0, 0, 180, DW)
    P = S.spot
    P('sit_1', 'sit', '靠门的座位', 1.30, 2.62, SZ, 180); P('sit_2', 'sit', '座位', 3.20, 2.62, SZ, 180); P('sit_3', 'sit', '座位', -1.78, 2.62, SZ, 180); P('sit_4', 'sit', '座位', -4.15, 2.62, SZ, 180)
    P('sit_5', 'sit', '靠门的座位', -1.30, .38, SZ, 0); P('sit_6', 'sit', '座位', -4.60, .38, SZ, 0); P('sit_7', 'sit', '座位', 2.25, .38, SZ, 0); P('sit_8', 'sit', '优先席', -8.47, .38, SZ, 0)
    P('led', 'look', '下一站的屏', 0, 1.75, 0, 0); P('route', 'look', '路线图', 6.4, 1.80, 0, 0); P('hanging', 'look', '吊挂广告', -3.35, 1.5, 0, 270); P('ads_side', 'look', '窗上的广告', 3.45, 1.55, 0, 0)
    P('view', 'photo', '车窗外的镜原', -2.55, 1.65, 0, 180); P('gate', 'look', '连廊门', 9.35, 1.5, 0, 90); P('whale', 'look', '行李架上的鲸鱼', -1.72, 1.20, 0, 180)
    P('umbrella', 'item', '忘带走的伞', 7.35, 2.05, 0, 60); P('newspaper', 'item', '镜原早报', 3.75, 2.62, SZ, 180); P('sos', 'look', '紧急通报器', .56, 2.26, 0, 24)
    st = S.stand
    st(.38, 2.42, 0, 0, 'phone', 'student'); st(-6.05, .62, 0, 180, 'stand', 'adult'); st(2.00, 1.98, 0, 0, 'stand', 'any'); st(-3.40, 1.02, 0, 180, 'phone', 'any'); st(7.44, .42, 0, 270, 'lean', 'student'); st(-8.70, 2.30, 0, 90, 'stand', 'elder')
    S.walk([(0, -.80, 0), (0, .60, 0), (0, 1.5, 0), (-3.2, 1.5, 0), (-6.4, 1.5, 0), (-9.35, 1.5, 0), (3.2, 1.5, 0), (6.4, 1.5, 0), (9.35, 1.5, 0), (-6.4, .55, 0), (6.4, .55, 0), (-6.4, 2.45, 0), (6.4, 2.45, 0), (0, 2.45, 0)],
           [(0, 1, 1.0), (1, 2, 1.0), (2, 3, 1.6), (3, 4, 1.6), (4, 5, 1.6), (2, 6, 1.6), (6, 7, 1.6), (7, 8, 1.6), (4, 9, 1.0), (7, 10, 1.0), (4, 11, 1.0), (7, 12, 1.0), (2, 13, 1.0)])
    S.area('车厢', -L, W0, L, W1); S.area('站台', -2, -1.5, 2, 0)
    S.sound('station', 0, 1.5, 1.4, 14); S.sound('indoor', 0, 1.5, 2.2, 14)
    for i, x in enumerate((-8.1, -4.05, 0, 4.05, 8.1)):
        S.lamp('car_%d' % (i + 1), x, 1.5, 1.40, '#B0997A', 5.0)                 # 挂在半空、颜色压暗：五盏叠在一起，再亮白车厢就糊了
        S.lay['lamps'][-1]['mat'] = 'M_lamp_train'


def eyes():
    E = []
    for k, z in enumerate((.35, .95, 1.6, 2.2, 3.3, 4.6)):
        for i in range(32):
            for j, y in enumerate((.42, 1.5, 2.58)):
                s = .2 * ((k * 2 + i + j) % 3 - 1)
                E.append((-9.7 + 19.4 * (i + .5 + s) / 32, y + s * .3, z))
    for z in (.4, 1.0, 1.6, 2.2):
        for x in np.linspace(-1.8, 1.8, 6):
            for y in (-1.3, -.75, -.25):
                E.append((x, y, z))
    return np.array(E)
