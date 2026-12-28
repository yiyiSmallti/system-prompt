"""主角家：汐见公寓 303。玄关 → 走廊 → 客餐厨 → 主角的房间 → 阳台。

平面（Unity x,z = Blender x,y）：门槛中点是原点，进门往 +y（北）走；玄关地面 z=0，屋里地面 z=F。
"""
import json
import math
import random

import numpy as np

import tex_home as TH
from furn import *
from geo import *
from out import Room
from props import *

F, CH, DT = .12, 2.92, 2.22                       # 屋内地面、天花、门洞顶
PW_ = .55                                         # 大门洞半宽
X = dict(porch=(-1.5, 1.5, -1.5, -.1), genkan=(-.95, .95, .1, 1.6), hall=(-.95, .95, 1.6, 4.9), shoe=(.95, 1.37, .25, 1.5),
         wash=(.95, 1.75, 2.9, 4.3), ldk=(-3.4, 3.6, 5.02, 10.9), bed=(-2.4, 2.1, 11.02, 16.02), balcony=(-2.5, 2.3, 16.2, 17.8))
WIN_K = (6.85, 7.85, 1.22, 1.88)                  # 厨房小窗 y0 y1 z0 z1
WIN_D = (9.20, 10.50, .98, 2.14)                  # 餐厅窗
WIN_L = (6.15, 8.95, .92, 2.20)                   # 客厅窗
WIN_B = (-1.32, 1.32, F, 2.28)                    # 卧室落地窗 x0 x1 z0 z1


# ------------------------------------------------------------ 墙、地、天花

def panel(o, U, V, lu, lv, surf, tile=1.25, n=5, holes=(), m='M_surf', ph=(0.0, 0.0)):
    """一整面墙：按格切开（贴图在图集里不能平铺，AO 也需要密一点的点），holes 是洞 (u0,u1,v0,v1)"""
    o, U, V = (np.array(q, float) for q in (o, U, V))
    c = tile / n

    def brk(L, p, es):
        hard = sorted({0.0, L} | {round(e, 5) for e in es if 1e-4 < e < L - 1e-4})
        k0, k1 = int(math.floor(p / c)) - 1, int(math.ceil((p + L) / c)) + 1
        out = list(hard)
        for k in range(k0, k1 + 1):
            x = k * c - p
            if not 1e-4 < x < L - 1e-4:
                continue
            d = min(abs(x - h) for h in hard)
            if d < 1e-3 or (k % n and d < c * .3):
                continue
            out.append(x)
        return np.array(sorted(out))
    a = brk(lu, ph[0], [q for h in holes for q in h[:2]])
    b = brk(lv, ph[1], [q for h in holes for q in h[2:]])
    A, B_ = np.meshgrid(a, b, indexing='ij')
    P = o + A[..., None] * U + B_[..., None] * V
    I = np.arange(A.size).reshape(A.shape)
    r = TH.surf_uv(surf)
    Fc, T = [], []
    for i in range(len(a) - 1):
        for j in range(len(b) - 1):
            cu, cv = (a[i] + a[i + 1]) / 2, (b[j] + b[j + 1]) / 2
            if any(h[0] < cu < h[1] and h[2] < cv < h[3] for h in holes):
                continue
            Fc.append((I[i, j], I[i + 1, j], I[i + 1, j + 1], I[i, j + 1]))
            iu, iv = math.floor((cu + ph[0]) / tile), math.floor((cv + ph[1]) / tile)
            f = lambda x, y: (r[0] + ((x + ph[0]) / tile - iu) * (r[2] - r[0]), r[1] + ((y + ph[1]) / tile - iv) * (r[3] - r[1]))
            T.append([f(a[i], b[j]), f(a[i + 1], b[j]), f(a[i + 1], b[j + 1]), f(a[i], b[j + 1])])
    p = Part(P.reshape(-1, 3), Fc, m, 10)
    p.uv = np.array(T)
    return p


def wall(side, c, a0, a1, holes=(), z0=F, z1=CH, surf='wall', tile=1.25, n=4, m='M_surf'):
    """房间某一侧的墙面，朝屋里。side 是墙在房间的哪边；洞写 (沿墙 a0,a1, z0,z1) 的世界坐标"""
    L = a1 - a0
    if side in 'ns':
        fl = side == 's'
        o, U = ((a1, c, z0), (-1, 0, 0)) if fl else ((a0, c, z0), (1, 0, 0))
    else:
        fl = side == 'e'
        o, U = ((c, a1, z0), (0, -1, 0)) if fl else ((c, a0, z0), (0, 1, 0))
    hs = [((a1 - h[1], a1 - h[0]) if fl else (h[0] - a0, h[1] - a0)) + (h[2] - z0, h[3] - z0) for h in holes]
    return panel(o, U, (0, 0, 1), L, z1 - z0, surf, tile, n, hs, m)


def floor(x0, x1, y0, y1, z=F, cell=.28):
    """木地板：贴图 2.4 米一循环，直接用世界坐标"""
    a = np.linspace(x0, x1, max(1, round((x1 - x0) / cell)) + 1)
    b = np.linspace(y0, y1, max(1, round((y1 - y0) / cell)) + 1)
    A, B_ = np.meshgrid(a, b, indexing='ij')
    p = sheet(np.stack([A, B_, np.full(A.shape, z)], -1))
    q = p.v[p.f]
    uv = q[:, :, :2] / 2.4
    p.uv = uv - np.floor(uv.min(1, keepdims=True).min(2, keepdims=True) * 0)
    p.m, p.ang = 'M_floor', 10
    return p


def flat(x0, x1, y0, y1, z, surf, tile, n=4, m='M_surf', down=False):
    if down:
        return panel((x0, y1, z), (1, 0, 0), (0, -1, 0), x1 - x0, y1 - y0, surf, tile, n, (), m)
    return panel((x0, y0, z), (1, 0, 0), (0, 1, 0), x1 - x0, y1 - y0, surf, tile, n, (), m)


def strip(side, c, a0, a1, z0, h, d, col='white', r=.004, gaps=(), skip=''):
    """踢脚线、顶角线：沿墙的一条，遇到 gaps 断开"""
    g = Grp()
    cut = [a0] + [v for q in sorted(gaps) for v in q] + [a1]
    for p, q in zip(cut[::2], cut[1::2]):
        if q - p < .01:
            continue
        b = {'n': (p, c - d, q, c), 's': (p, c, q, c + d), 'w': (c, p, c + d, q), 'e': (c - d, p, c, q)}[side]
        g.add(box(b[0], b[1], z0, b[2], b[3], z0 + h, r, side + ('b' if h < .2 and z0 < 1 else 't') + skip, .6, col))
    return g.ghost()


def trim(x0, x1, y0, y1, gaps, z0=F, crown=True, col='white'):
    """一圈踢脚线和顶角线；gaps 是 {边: [(a0,a1)...]}"""
    g = Grp()
    for s, c, a, b in (('s', y0, x0, x1), ('n', y1, x0, x1), ('w', x0, y0 + .012, y1 - .012), ('e', x1, y0 + .012, y1 - .012)):
        g.add(strip(s, c, a, b, z0, .068, .012, col, .003, gaps.get(s, ())))
    if crown:
        k = .040
        for s, c, a, b in (('s', y0, x0, x1), ('n', y1, x0, x1), ('w', x0, y0 + k, y1 - k), ('e', x1, y0 + k, y1 - k)):
            g.add(strip(s, c, a, b, CH - .050, .050, k, col, .014))
    return g


def GH(*p):
    """贴着墙的薄框，不让它在墙上糊出一片暗"""
    return Grp().add(*p).ghost()


def casing(x0, x1, y0, y1, zt, tone='oak', w=.055, out=.014, z0=F):
    """门洞的门套：包住墙厚的 U 形框。洞从 x0 到 x1，墙从 y0 到 y1"""
    a, b = y0 - out, y1 + out
    return Grp([B(x0 - w, a, z0, x0 + .018, b, zt, tone=tone, g='z', r=.005, skip='b'),
                B(x1 - .018, a, z0, x1 + w, b, zt, tone=tone, g='z', r=.005, skip='b'),
                B(x0 - w, a, zt, x1 + w, b, zt + w, tone=tone, g='x', r=.005)]).ghost()


def caps(rects, z, t=.13, col='linen'):
    """墙顶：天花板藏起来时从上往下看得到，不能是空的"""
    xs = sorted({round(v, 4) for r in rects for v in (r[0] - t, r[0], r[1], r[1] + t)})
    ys = sorted({round(v, 4) for r in rects for v in (r[2] - t, r[2], r[3], r[3] + t)})
    inn = lambda x, y, k: any(r[0] - k < x < r[1] + k and r[2] - k < y < r[3] + k for r in rects)
    ok = np.array([[inn((a + b) / 2, (c + d) / 2, t) and not inn((a + b) / 2, (c + d) / 2, 0) for c, d in zip(ys, ys[1:])] for a, b in zip(xs, xs[1:])])
    V, Fc = [], []
    for i, j in np.ndindex(ok.shape):                # 相邻的格子并成大块，先横后竖
        if not ok[i, j]:
            continue
        p, q = i + 1, j + 1
        while p < ok.shape[0] and ok[p, j]:
            p += 1
        while q < ok.shape[1] and ok[i:p, q].all():
            q += 1
        ok[i:p, j:q] = False
        k = len(V)
        V += [(xs[i], ys[j], z), (xs[p], ys[j], z), (xs[p], ys[q], z), (xs[i], ys[q], z)]
        Fc.append((k, k + 1, k + 2, k + 3))
    return Part(V, Fc, col=col)


# ------------------------------------------------------------ 窗

def sash(w, h, col='graph', bar_=0):
    """一扇窗：底边中心在原点，玻璃在中间"""
    t, d = .042, .032
    g = Grp([box(-w / 2, -d / 2, 0, -w / 2 + t, d / 2, h, .004, '', .4, col), box(w / 2 - t, -d / 2, 0, w / 2, d / 2, h, .004, '', .4, col),
             box(-w / 2 + t, -d / 2, 0, w / 2 - t, d / 2, t * 1.3, .004, 'we', .4, col), box(-w / 2 + t, -d / 2, h - t, w / 2 - t, d / 2, h, .004, 'we', .4, col)])
    for i in range(bar_):
        z = h * (i + 1) / (bar_ + 1)
        g.add(box(-w / 2 + t, -.010, z - .010, w / 2 - t, .010, z + .010, .003, 'we', None, col))
    q = quad(w - 2 * t, h - 2.3 * t, None, 'M_glass', 'ice').move(0, 0, h / 2 + t * .15)
    g.add(q.both(.004))
    a, b = -w * .28, h * .30                                   # 玻璃上两道斜的反光
    for x, k in ((0, .055), (.10, .025)):
        g.add(Part([(a + x, -.004, b), (a + x + k, -.004, b), (a + x + k + .34 * min(1, h), -.004, b + .50 * min(1, h)), (a + x + .34 * min(1, h), -.004, b + .50 * min(1, h))], [(0, 1, 2, 3)], 'M_glass', col='white'))
    return g


def window(w, h, panes=2, col='graph', trimc='white', depth=.18, sill=True):
    """嵌在墙洞里的推拉窗：朝 -Y（屋里），洞底中心在原点，墙厚 depth 在 +Y"""
    g = Grp()
    x, c = w / 2, .050
    g.add(box(-x - c, -.018, 0, -x + .012, depth, h, .005, 'b', .4, trimc), box(x - .012, -.018, 0, x + c, depth, h, .005, 'b', .4, trimc))
    g.add(box(-x - c, -.018, h, x + c, depth, h + c, .005, '', .4, trimc))
    if sill:
        g.add(box(-x - c - .02, -.055, -.032, x + c + .02, depth, 0, .007, '', .4, trimc))
    y = depth - .075
    fr = .030
    g.add(box(-x + .012, y - .045, 0, -x + .012 + fr, y + .045, h, .003, 'wb', .4, col), box(x - .012 - fr, y - .045, 0, x - .012, y + .045, h, .003, 'eb', .4, col))
    g.add(box(-x + .012 + fr, y - .045, 0, x - .012 - fr, y + .045, fr * .8, .003, 'web', .4, col), box(-x + .012 + fr, y - .045, h - fr, x - .012 - fr, y + .045, h, .003, 'wet', .4, col))
    iw, ih = w - .024 - 2 * fr, h - fr * 1.8
    n = panes
    sw = iw / n + .021 * (1 if n > 1 else 0)
    for i in range(n):
        cx = -iw / 2 + sw / 2 + i * (iw - sw) / max(1, n - 1) if n > 1 else 0
        g.add(sash(sw, ih, col).move(cx, y + (.020 if i % 2 == 0 else -.020), fr * .8))
    if n > 1:
        g.add(cbox(0, y - .042, h * .48, .020, .014, .055, .003, col='silver'))
    return g.ghost()


# ------------------------------------------------------------ 门

def frontdoor(W=1.03, H=2.08):
    """大门门扇：铰链在 x=0，往 +X；朝 -Y 是屋外"""
    g = Grp()
    t = .046
    c = 'roofgreen'
    g.add(box(0, -t / 2, .008, W, t / 2, H, .005, '', .26, c))
    for s in (-1, 1):
        y = s * t / 2
        for i in range(3):                                      # 三块压纹
            z0, z1 = ((.12, .72), (.80, 1.32), (1.40, 1.98))[i]
            b = box(.13, 0, z0, W - .26, .010, z1, .006, 's' if s > 0 else 's', .3, c)
            b = b if s > 0 else b.scale(1, -1, 1)
            g.add(b.move(0, y))
    lv = lever('graph', -1)
    g.add(lv.move(W - .075, -t / 2, 1.0))
    g.add(lever('graph', 1).rz(180).move(W - .075, t / 2, 1.0))
    for y, s in ((-t / 2, 1), (t / 2, -1)):
        g.add(cyl(.022, .012, 14, .003, col='chrome', bottom=True).rx(90 * s).move(W - .075, y, 1.22))
        g.add(cyl(.013, .013, 12, .002, col='graph', bottom=True).rx(90 * s).move(W / 2 - .06, y, 1.50))   # 猫眼
    g.add(cbox(W - .075, t / 2 + .012, 1.205, .010, .020, .032, .002, col='chrome'))
    g.add(box(W / 2 - .22, -t / 2 - .020, .915, W / 2 + .08, -t / 2 - .008, .985, .003, 'n', None, 'graph'), box(W / 2 - .20, -t / 2 - .024, .930, W / 2 + .06, -t / 2 - .019, .970, .002, 'n', None, 'silver'))   # 投信口
    g.add(box(W / 2 - .24, t / 2, .72, W / 2 + .10, t / 2 + .075, 1.02, .008, 's', None, 'silver'))    # 里侧信箱
    g.add(box(W / 2 - .20, t / 2 + .075, .76, W / 2 + .06, t / 2 + .079, .97, .002, 's', None, 'chrome'))
    g.add(decal('flyer_ramen', .10, .15).rx(8).rz(180).move(W / 2 - .02, t / 2 + .060, 1.05), decal('flyer_move', .10, .15).rx(-4).rz(180).move(W / 2 - .13, t / 2 + .040, 1.045))
    g.add(box(.05, t / 2, H - .10, .30, t / 2 + .05, H - .035, .006, 's', None, 'silver'))              # 闭门器
    g.add(tube([(.16, t / 2 + .03, H - .03), (.34, t / 2 + .05, H - .02), (.40, t / 2 + .02, H - .012)], .008, 6, col='silver'))
    for z in (.25, 1.0, 1.75):
        g.add(cyl(.012, .11, 8, .002, col='silver').move(-.002, 0, z))
    return g


def innerdoor(W=1.0, H=2.03, tone='oak', glass=False):
    """室内木门：铰链在 x=0，往 +X；朝 -Y 一面"""
    g = Grp([B(0, -.018, 0, W, .018, H, tone=tone, g='z', r=.004, cell=.3)])
    for s in (-1, 1):
        for z0, z1 in ((.14, .84), (.94, H - .14)):
            for q in ((.12, z0, W - .12, z0 + .022), (.12, z1 - .022, W - .12, z1), (.12, z0 + .022, .142, z1 - .022), (W - .142, z0 + .022, W - .12, z1 - .022)):
                b = B(q[0], .018, q[1], q[2], .026, q[3], tone=tone, g='x' if q[2] - q[0] > .1 else 'z', r=0, skip='s', cell=9)
                g.add(b if s > 0 else b.scale(1, -1, 1))
    g.add(lever('black', -1).move(W - .07, -.018, .96), lever('black', 1).rz(180).move(W - .07, .018, .96))
    return g


# ------------------------------------------------------------ 窗外

def ringpt(a, r, c=(.5, 11.0)):
    a = math.radians(a)
    return c[0] + r * math.sin(a), c[1] + r * math.cos(a)


def cityuv(deg, z):
    """全景图：上半 -90°..30°，下半 30°..150°"""
    v = (z - TH.CITY_Y0) / (TH.CITY_Y1 - TH.CITY_Y0)
    row = 0 if deg <= 30 else 1
    u = (deg + 90 - 120 * row) / 120
    e = .5 / 2048
    return min(1 - e, max(e, u)), (.5 if row == 0 else 0) + min(.5 - 2 * e, max(2 * e, v * .5))


def tree3d(h=6.0, r=2.3, seed=0, pink=True, seg=9):
    """窗外的树：一团团树冠，颜色按整棵树的高度从暗到亮，法线朝外散开"""
    rr = random.Random(seed)
    g = Grp([tube(curve([(0, 0, 0), (.08, .05, h * .22), (-.05, .02, h * .45), (.1, 0, h * .7)], 6), np.linspace(.22, .08, 6), 6, col='bark')])
    for s in (-1, 1):
        g.add(tube(curve([(0, 0, h * .32), (s * r * .3, .1, h * .5), (s * r * .55, .2, h * .66)], 4), np.linspace(.10, .04, 4), 5, col='bark'))
    P = [(0, 0, h * .80, r * .52)]
    for ring_, n, zz, q in ((.42, 4, .86, .44), (.80, 7, .70, .40), (.50, 3, .60, .42)):
        for i in range(n):
            a = (i + rr.uniform(-.25, .25)) / n * math.tau + ring_ * 9
            d = r * ring_ * rr.uniform(.88, 1.1)
            P.append((math.cos(a) * d, math.sin(a) * d, h * zz + rr.uniform(-.12, .12) * r, r * q * rr.uniform(.85, 1.15)))
    c0 = np.array([0, 0, h * .66])
    for i, (x, y, z, q) in enumerate(P):
        b = ball(q, q, q * .82, seg, 6, ('sakura' if z > h * .66 else 'sakura2') if pink else ('leaf2' if z > h * .74 else 'leaf'))
        rs = np.random.RandomState(seed * 31 + i)
        b.v *= rs.uniform(.92, 1.08, (len(b.v), 1))
        b.move(x, y, z)
        n = b.v - (x, y, z)
        n = n / np.linalg.norm(n, axis=1, keepdims=True) * .42 + (b.v - c0) / r * .85 + (0, 0, .16)
        b.nv = n / np.linalg.norm(n, axis=1, keepdims=True)
        b.span = (h * .46, h * .96)
        g.add(b)
    return g


SEAM = 215                                                     # 南边 120° 没有单独的图，两头各镜像接一段，在这个角度相遇


def park3d():
    """楼下的小公园：滑梯、秋千、沙坑、长椅、路灯"""
    g = Grp([prism(rrect(5.2, 4.2, .8, 4), 0, .05, 0, 'sand')])
    g.add(box(-.45, -.45, 1.35, .45, .45, 1.45, .02, '', None, 'sky').move(-1.2, .5))
    for x in (-.42, .42):
        for y in (-.42, .42):
            g.add(cbox(x - 1.2, y + .5, .05, .09, .09, 2.1, .01, 'b', None, 'yellow'))
    g.add(box(-.45, -.45, 2.12, .45, .45, 2.22, .02, '', None, 'coral').move(-1.2, .5))
    t = curve([(-1.2, .05, 1.40), (-1.2, -.6, 1.05), (-1.2, -1.3, .42), (-1.2, -1.8, .22)], 7)
    g.add(tube(t, 1, 6, col='coral', flat=(.62, .07)))
    for s in (-1, 1):
        g.add(tube(t + (s * .33, 0, .10), .05, 5, col='yellow'))
    for i in range(5):
        g.add(cbox(-1.2, 1.05, .25 + i * .26, .6, .10, .05, .01, col='sky'))
    for x in (.5, 2.4):
        g.add(tube([(x, -.7, 0), (x, 0, 2.0), (x, .7, 0)], .05, 6, col='green'))
    g.add(tube([(.45, 0, 2.0), (2.45, 0, 2.0)], .05, 6, col='green'))
    for x in (1.05, 1.85):
        for s in (-.18, .18):
            g.add(tube([(x + s, 0, 2.0), (x + s, .05, .52)], .015, 4, col='silver'))
        g.add(cbox(x, .05, .48, .42, .18, .05, .01, col='coral'))
    g.add(cbox(0, -3.0, .42, 1.6, .42, .06, .01, col='oakpal'), cbox(0, -3.2, .60, 1.6, .06, .34, .01, col='oakpal'))
    for x in (-.6, .6):
        g.add(cbox(x, -3.0, 0, .08, .36, .42, .01, 'b', col='slate'))
    g.add(cyl(.07, 3.4, 8, r2=.05, col='slate').move(3.4, -2.4), ball(.24, .24, .22, 10, 6, 'cream').move(3.4, -2.4, 3.5))
    return g


def pole3d(h=8.4):
    g = Grp([cyl(.16, h, 9, r2=.11, col='cement')])
    for z, w in ((h - .5, 1.6), (h - 1.3, 1.2)):
        g.add(cbox(0, 0, z, w, .10, .10, .01, col='slate'))
        for x in (-w * .42, -w * .15, w * .15, w * .42):
            g.add(cyl(.045, .16, 7, .01, col='white').move(x, 0, z + .10))
    g.add(cyl(.24, .75, 12, .03, col='silver', bottom=True).move(.34, 0, h - 2.6), cbox(.18, 0, h - 2.3, .2, .08, .06, .005, col='slate'))
    return g


def backdrop(S, wins):
    """窗外：环形城市板 + 近处几栋 3D 房子、樱花、电线杆"""
    to = 'V_0_1'
    R_, step = 22.0, 5
    z0, z1 = TH.CITY_Y0, TH.CITY_Y1
    f = lambda x, y: (((x % 2048) / 2048), 1 - (y + (1024 if x >= 2048 else 0)) / 2048)
    V, Fc, T = [], [], []
    for a in range(-90, 270, step):
        for z_a, z_b in ((z0, 1.75), (1.75, z1)):
            k = len(V)
            p, q = ringpt(a, R_), ringpt(a + step, R_)
            V += [(*p, z_a), (*q, z_a), (*q, z_b), (*p, z_b)]
            Fc.append((k, k + 1, k + 2, k + 3))
            if a < 150:
                ua = lambda d, z, m: cityuv(d if not (d == 30 and m > 30) else 30 + 1e-4, z)
                m = a + step / 2
                T.append([ua(a, z_a, m), ua(a + step, z_a, m), ua(a + step, z_b, m), ua(a, z_b, m)])
            else:
                g_ = lambda d: (300 if a < SEAM else 180) - d
                T.append([cityuv(g_(a), z_a), cityuv(g_(a + step), z_a), cityuv(g_(a + step), z_b), cityuv(g_(a), z_b)])
    p = Part(V, Fc, 'M_city', 10)
    p.uv = np.array(T)
    S.add(p, to=to)
    ring_ = [ringpt(a, R_) for a in range(0, 360, 10)]             # 顶盖，和天空最上面同色
    sky = cityuv(-40, z1 - .02)
    p = Part([(.5, 11, z1 + 2.5)] + [(*q, z1) for q in ring_], [(0, 1 + i, 1 + (i + 1) % 36) for i in range(36)], 'M_city', 10)
    p.uv = np.tile(np.array(sky), (36, 4, 1))
    S.add(p, to=to)
    g = []
    far = [(q, 300 if q[0] > 3000 else 180) for q in wins if q[0] > 3000 or q[0] < 930]
    ang = lambda x: TH.CITY_A0 + x / TH.CITY_W * TH.CITY_SPAN
    far = [(q, m) for q, m in far if min(abs(m - ang(q[0]) - SEAM), abs(m - ang(q[0] + q[2]) - SEAM)) > 9.7]   # 躲在高楼后面的不要
    for (x, y, w, h), m in [(q, None) for q in wins] + far:        # 夜里会亮的窗户；far 是南边镜像出来的那些
        def pt(px, py, r=R_ - .04):
            d = TH.CITY_A0 + px / TH.CITY_W * TH.CITY_SPAN
            d = d if m is None else m - d
            b = math.floor(d / step) * step
            t = (d - b) / step
            A, B2 = ringpt(b, r), ringpt(b + step, r)
            return (A[0] + (B2[0] - A[0]) * t, A[1] + (B2[1] - A[1]) * t, z1 - py / TH.CITY_H * (z1 - z0))
        q = Part([pt(x, y + h), pt(x + w, y + h), pt(x + w, y), pt(x, y)], [(0, 1, 2, 3) if m is None else (3, 2, 1, 0)], 'M_city_win', 10)
        uv = [f(x, y + h), f(x + w - .01, y + h), f(x + w - .01, y), f(x, y)]
        q.uv = np.array([uv if m is None else uv[::-1]])
        g.append(q.rand(random.Random(int(x * 7 + y * 13)).random()))
    S.add(join(g), to=to)
    ground = -6.2
    gp = [ringpt(a, R_ + .02) for a in range(0, 360, 10)]
    S.add(Part([(.5, 11, ground)] + [(*q, ground) for q in gp], [(0, 1 + (i + 1) % 36, 1 + i) for i in range(36)], col='road'), to=to)
    for x0, y0, x1, y1, c, h in ((-9, 19.4, 9.6, 21.4, 'walk', .10), (10.5, 3.5, 13.0, 19.0, 'walk', .10), (-12.5, 1.5, -10.0, 19.0, 'walk', .10)):
        S.add(box(x0, y0, ground, x1, y1, ground + h, .03, 'b', 3.0, c), to=to)
    def lawn(a0, a1, r0, z, c='grass'):
        """草地：外沿贴着背景板，内沿是弧"""
        q = [ringpt(a, R_ - .25) for a in np.linspace(a0, a1, 9)] + [ringpt(a, r0) for a in np.linspace(a1, a0, 9)]
        S.add(prism(q[::-1], ground, ground + z, 0, c), to=to)
    lawn(-47, 47, 13.2, .08); lawn(58, 122, 14.0, .08); lawn(238, 302, 14.6, .08)
    for x, y, h, r, sd, c in ((-7.6, 25.6, 5.6, 2.1, 1, None), (-2.6, 28.8, 5.2, 1.9, 2, 1), (5.6, 27.6, 5.4, 2.0, 5, None), (10.0, 25.4, 5.0, 1.9, 6, None), (-12.0, 25.0, 4.8, 1.8, 7, 1),
                              (15.6, 13.7, 5.4, 2.0, 3, None), (17.8, 8.2, 5.0, 1.9, 8, 1), (16.4, 18.4, 4.8, 1.8, 9, None), (-15.4, 12.6, 5.4, 2.0, 4, None), (-16.6, 7.2, 5.0, 1.9, 10, 1)):
        S.add(tree3d(h, r, sd, not c, 9 if y > 20 else 8).move(x, y, ground), to=to)
    S.add(park3d().move(1.0, 27.0, ground + .08), to=to)
    for x, y, a in ((14.6, 11.0, 0), (14.6, 16.2, 0), (-14.3, 10.0, 0), (-14.3, 15.4, 0)):                   # 树篱
        S.add(box(x - .35, y - 1.9, ground + .06, x + .35, y + 1.9, ground + .95, .14, 'b', 1.2, 'leaf'), to=to)
    P = [(-5.6, 21.9), (9.4, 21.9)]
    for x, y in P:
        S.add(pole3d().move(x, y, ground), to=to)
    zt = ground + 8.4 - .30
    for dx in (-.67, -.24, .24, .67):
        for (ax, ay), (bx, by) in ((P[0], P[1]), ((-19.5, 21.9), P[0]), (P[1], (20.0, 21.9))):
            S.add(tube([(ax + (bx - ax) * t, ay + dx * .3, zt - .55 * 4 * t * (1 - t) + abs(dx) * .05) for t in np.linspace(0, 1, 6)], .016, 3, cap=False, col='slate'), to=to)
    # 楼道对面：接缝上立一栋高公寓，用图里那栋的画面往下叠楼层
    u, n = ringpt(SEAM, 1, (0, 0)), ringpt(SEAM + 90, 1, (0, 0))
    k, zt = 1.15, 7.8

    def board(x0_, x1_, y0_, y1_, z, d=21.55, m='M_city'):
        """图里的一块，z 是上沿高度；x 从 386 到 661 是整栋楼的宽"""
        a, b = ((x_ - 523.5) * .0225 * k for x_ in (x0_, x1_))
        zb = z - (y1_ - y0_) * .02148 * k
        P = [(.5 + u[0] * d + n[0] * q, 11 + u[1] * d + n[1] * q, z_) for q, z_ in ((a, zb), (b, zb), (b, z), (a, z))]
        w = Part(P, [(0, 1, 2, 3)], m, 10)
        w.uv = np.array([[f(x0_, y1_), f(x1_, y1_), f(x1_, y0_), f(x0_, y0_)]])
        return w
    fl = 106.6 * .02148 * k                                       # 两层楼高
    za = zt - 162.5 * .02148 * k
    S.add(board(388.5, 661, 433, 595.5, zt), *[board(388.5, 661, 489, 595.6, za - i * fl) for i in range(3)], to=to)
    r = random.Random(4)
    for i, z in enumerate((zt - 22.5 * .02148 * k, za - 19.5 * .02148 * k, za - 19.5 * .02148 * k - fl)):
        for q in range(3):
            dy = r.choice((0, 53.3))
            S.add(board(406.5 + q * 67.9, 447.5 + q * 67.9, 455.5, 476, z - dy * .02148 * k, 21.52, 'M_city_win').rand(r.random()), to=to)


# ------------------------------------------------------------ 房子本体

def shellwork(S):
    """墙、地、天花、门窗、线脚，以及它们的碰撞体"""
    A = S.add
    C = lambda *p: S.add(*p, to='Ceiling')
    # ---- 地面
    A(flat(-3.2, 3.2, -1.5, -.1, 0, 'genkan', 1.2, 3), flat(-.95, .95, .1, 1.6, 0, 'genkan', .6, 3), flat(-PW_, PW_, -.1, .1, .004, 'genkan', .6, 3))
    A(floor(-.95, .95, 1.70, 4.9), floor(.95, 1.75, 2.9, 4.3), floor(-.62, .62, 4.9, 5.02), floor(-3.4, 3.6, 5.02, 10.9), floor(-.52, .57, 10.9, 11.02), floor(-2.4, 2.1, 11.02, 16.02))
    A(B(-.95, 1.585, 0, .95, 1.70, F, tone='oak', g='x', r=.010, skip='nbwe'))                                    # 玄关台阶
    # ---- 楼道
    A(wall('n', -.1, -3.2, 3.2, [(-PW_, PW_, 0, 2.12)], 0, 2.62, 'spray', 1.6, 4))
    A(wall('s', -1.5, -3.2, 3.2, (), 0, 1.10, 'spray', 1.6, 4), box(-3.38, -1.68, 1.10, 3.38, -1.47, 1.16, .012, '', .6, 'cloud'))
    for s, d in ((-1, 'w'), (1, 'e')):                                                                          # 两头的栏墙
        A(wall(d, 3.2 * s, -1.5, -.1, (), 0, 1.10, 'spray', 1.6, 2), box(min(3.17 * s, 3.38 * s), -1.47, 1.10, max(3.17 * s, 3.38 * s), -.1, 1.16, .012, '', .6, 'cloud'))
    A(wall('n', -1.66, -3.2, 3.2, (), -.5, 1.10, 'spray', 1.6, 4))
    A(strip('n', -.1, -3.2, 3.2, 0, .09, .015, 'stone', .004, [(-PW_ - .06, PW_ + .06)]))
    C(flat(-3.2, 3.2, -1.70, -.1, 2.62, 'ceil', 1.25, 3, 'M_ceil', True), box(-3.2, -1.76, 2.62, 3.2, -1.70, 2.84, .01, 'n', .8, 'wallcream'), downlight(.07).move(.0, -.75, 2.62))
    # ---- 玄关
    A(wall('s', .1, -.95, .95, [(-PW_, PW_, 0, 2.12)], 0), wall('w', -.95, .1, 1.6, (), 0), wall('e', .95, .1, 1.6, [(.25, 1.5, 0, 2.1)], 0))
    A(wall('e', 1.37, .25, 1.5, (), 0, 2.1), wall('s', .25, .95, 1.37, (), 0, 2.1), wall('n', 1.5, .95, 1.37, (), 0, 2.1), flat(.95, 1.37, .25, 1.5, 2.1, 'wall', 1.25, 4, 'M_surf', True), flat(.95, 1.37, .25, 1.5, 0, 'genkan', .6, 3))
    # 大门框
    for s in (-1, 1):
        A(GH(box(s * PW_, -.115, 0, s * (PW_ - .035), .115, 2.12, .004, 'b', .3, 'graph')))
    A(GH(box(-PW_ + .035, -.115, 2.085, PW_ - .035, .115, 2.12, .004, 'we', .3, 'graph'), box(-PW_ + .035, -.05, 0, PW_ - .035, .06, .014, .003, 'web', .3, 'silver')))
    A(GH(box(-PW_ - .05, -.112, 2.12, PW_ + .05, -.09, 2.17, .004, 'n', .3, 'graph'), box(-PW_ - .05, -.112, 0, -PW_, -.09, 2.12, .004, 'nb', .3, 'graph'), box(PW_, -.112, 0, PW_ + .05, -.09, 2.12, .004, 'nb', .3, 'graph')))
    A(GH(box(-PW_ - .06, .09, 2.12, PW_ + .06, .114, 2.18, .004, 's', .3, 'white'), box(-PW_ - .06, .09, 0, -PW_, .114, 2.12, .004, 'sb', .3, 'white'), box(PW_, .09, 0, PW_ + .06, .114, 2.12, .004, 'sb', .3, 'white')))
    d = frontdoor(2 * PW_ - .075, 2.07)
    piv = (-PW_ + .038, -.02, .014)                  # 铰链在门板外侧的角上，开到 90° 正好贴着门洞边
    S.mover('A_door_front', piv, d.move(-PW_ + .038, 0, .014), 'turn', (0, 1, 0), 90, .9, 'switch')
    S.solid(-PW_ + .038, -.03, 0, PW_ - .037, .03, 2.1, 'C_door_front', piv)
    # ---- 走廊
    A(wall('w', -.95, 1.6, 4.9, [(2.30, 3.14, F, 2.20)]), wall('e', .95, 1.6, 4.9, [(2.9, 4.3, F, 2.34)]), wall('n', 4.9, -.95, .95, [(-.62, .62, F, DT)]))
    A(wall('e', 1.75, 2.9, 4.3, (), F, 2.34), wall('s', 2.9, .95, 1.75, (), F, 2.34), wall('n', 4.3, .95, 1.75, (), F, 2.34), flat(.95, 1.75, 2.9, 4.3, 2.34, 'wall', 1.25, 4, 'M_surf', True))
    for a, b in ((2.905, 2.875), (4.295, 4.325)):                                                               # 洗衣机凹位的包边
        A(B(.936, min(a, b), F, 1.02, max(a, b), 2.335, tone='oak', g='z', r=.004, skip='bt'))
    A(B(.936, 2.875, 2.335, 1.02, 4.325, 2.372, tone='oak', g='y', r=.004))
    A(casing(-.62, .62, 4.9, 5.02, DT))
    A(trim(-.95, .95, 1.60, 4.9, {'s': [(-.95, .95)], 'n': [(-.675, .675)], 'w': [(2.24, 3.20)], 'e': [(2.87, 4.33)]}))
    # 卫生间门（关着，静态）
    A(B(-.968, 2.245, F, -.930, 2.30, 2.20, tone='oak', g='z', r=.004, skip='b'), B(-.968, 3.14, F, -.930, 3.195, 2.20, tone='oak', g='z', r=.004, skip='b'), B(-.968, 2.245, 2.20, -.930, 3.195, 2.255, tone='oak', g='y', r=.004))
    w = innerdoor(.835, 2.07, 'cream')
    A(w.move(-.4175, 0, 0).put(-.962, 2.72, F + .006, 90))
    A(box(-.944, 2.62, 1.70, -.930, 2.82, 1.95, .004, 'w', None, 'latte'), box(-.932, 2.635, 1.715, -.927, 2.805, 1.935, .002, 'w', None, 'glassy'))
    A(cyl(.012, .012, 10, .002, col='red', bottom=True).ry(90).move(-.945, 3.07, 1.22))
    # ---- 客餐厨
    A(wall('s', 5.02, -3.4, 3.6, [(-.62, .62, F, DT)]), wall('n', 10.9, -3.4, 3.6, [(-.52, .57, F, DT)]), wall('w', -3.4, 5.02, 10.9, [WIN_K, WIN_D]), wall('e', 3.6, 5.02, 10.9, [WIN_L]))
    A(trim(-3.4, 3.6, 5.02, 10.9, {'s': [(-.675, .675)], 'n': [(-.575, .625)]}))
    A(casing(-.52, .57, 10.9, 11.02, DT))
    k = WIN_K
    A(window(k[1] - k[0], k[3] - k[2], 2, 'white').put(-3.4, (k[0] + k[1]) / 2, k[2], 90))
    k = WIN_D
    A(window(k[1] - k[0], k[3] - k[2], 2).put(-3.4, (k[0] + k[1]) / 2, k[2], 90))
    k = WIN_L
    A(window(k[1] - k[0], k[3] - k[2], 3).put(3.6, (k[0] + k[1]) / 2, k[2], 270))
    # ---- 卧室
    A(wall('s', 11.02, -2.4, 2.1, [(-.52, .57, F, DT)]), wall('n', 16.02, -2.4, 2.1, [WIN_B]), wall('w', -2.4, 11.02, 16.02, (), surf='accent', tile=1.6, n=5), wall('e', 2.1, 11.02, 16.02))
    A(trim(-2.4, 2.1, 11.02, 16.02, {'s': [(-.575, .625)], 'n': [(WIN_B[0] - .05, WIN_B[1] + .05)]}))
    leaf_ = innerdoor(1.02, 2.06)
    A(leaf_.rz(90).move(-.545, 11.055, F + .008))
    S.solid(-.575, 11.04, F, -.515, 12.09, 2.2)
    A(cyl(.018, .05, 10, .004, col='graph').move(-.545, 12.0, F))                                                # 门吸
    # 落地窗：左扇固定，右扇能滑
    x0, x1, z0, z1 = WIN_B
    fc = 'graph'
    A(Grp([box(x0 - .05, 16.0, F, x0 + .012, 16.196, z1, .005, 'bn', .3, 'white'), box(x1 - .012, 16.0, F, x1 + .05, 16.196, z1, .005, 'bn', .3, 'white'), box(x0 - .05, 16.0, z1, x1 + .05, 16.188, z1 + .055, .005, 'n', .3, 'white')]).ghost())
    A(box(x0 + .012, 16.06, F, x0 + .045, 16.19, z1, .004, 'wb', .3, fc), box(x1 - .045, 16.06, F, x1 - .012, 16.19, z1, .004, 'eb', .3, fc), box(x0 + .045, 16.06, z1 - .035, x1 - .045, 16.19, z1, .004, 'wet', .3, fc))
    A(box(x0 + .012, 16.0, F - .02, x1 - .012, 16.20, F + .012, .004, 'webs', .3, 'silver'))
    for y in (16.105, 16.150):                                                                                  # 轨道
        A(box(x0 + .045, y - .004, F + .012, x1 - .045, y + .004, F + .022, 0, 'web', .4, 'chrome'))
    sw, sh = 1.30, z1 - .038 - (F + .022)
    A(sash(sw, sh).move(x0 + .045 + sw / 2, 16.150, F + .022))
    piv = (x1 - .045 - sw / 2, 16.105, F + .022)
    q = sash(sw, sh).move(*piv)
    q.add(cbox(x1 - .045 - sw + .075, 16.085, 1.02, .026, .014, .17, .005, col='silver'))
    S.mover('A_window_slide', piv, q, 'slide', (-1, 0, 0), 1.24, .8, 'near')
    S.solid(piv[0] - sw / 2, 16.085, F, x1 - .04, 16.125, z1, 'C_window_slide', piv)
    S.solid(x0, 16.13, F, x0 + .045 + sw, 16.17, z1)
    # ---- 阳台
    x0, x1, y0, y1 = X['balcony']
    A(flat(x0, x1, y0, y1 - .16, F - .015, 'deck', .60, 3), box(x0, y1 - .16, .02, x1, y1, .05, 0, 'swebn', .5, 'cement'))
    A(Part([(x0, y1 - .16, .05), (x1, y1 - .16, .05), (x1, y1 - .16, F - .015), (x0, y1 - .16, F - .015)], [(0, 1, 2, 3)], col='brown').flip())
    A(wall('s', y0, x0, x1, [(WIN_B[0], WIN_B[1], 0, z1)], 0, 2.76, 'exttile', .9, 3))
    A(box(WIN_B[0] - .05, 16.185, 0, WIN_B[1] + .05, 16.215, F, .004, 'sb', .4, 'stone'), box(WIN_B[0] - .06, 16.19, z1, WIN_B[1] + .06, 16.225, z1 + .06, .005, 's', .4, 'graph'))
    for s in (-1, 1):
        x = WIN_B[1] * s
        A(box(x, 16.19, F, x + s * .06, 16.225, z1, .005, 's', .4, 'graph'))
    ph_, pt_ = .56, 1.16
    A(wall('n', y1, x0, x1, (), .05, ph_, 'spray', 1.6, 6), wall('s', y1 + .14, x0 - .14, x1 + .14, (), -.6, ph_, 'spray', 1.6, 4))
    A(box(x0, y1 - .02, ph_, x1, y1 + .16, ph_ + .045, .012, 'we', .5, 'cloud'))
    A(box(x0, y1 + .035, pt_ - .05, x1, y1 + .105, pt_, .014, 'we', .5, 'graph'), box(x0, y1 + .055, ph_ + .11, x1, y1 + .085, ph_ + .14, .004, 'we', .5, 'graph'))
    n = 38
    for i in range(n):
        x = x0 + (x1 - x0) * (i + .5) / n
        A(cbox(x, y1 + .07, ph_ + .14, .013, .013, pt_ - .05 - ph_ - .14, 0, 'tb', 9, 'graph'))
    for x in np.linspace(x0 + .02, x1 - .02, 4):
        A(cbox(x, y1 + .07, ph_ + .045, .034, .034, pt_ - ph_ - .05, .004, 'b', None, 'graph'))
    for s, x in ((-1, x0), (1, x1)):                                                                            # 两边隔板
        A(box(x - .02, y0 + .02, .16, x + .02, y1 + .06, 2.05, .005, '', .3, 'cloud'))
        for q in ((y0, y0 + .05, .0, 2.12), (y1 + .04, y1 + .09, ph_ + .045, 2.12)):
            A(box(x - .03, q[0], q[2], x + .03, q[1], q[3], .005, 'b', .4, 'silver'))
        A(box(x - .03, y0 + .05, 2.05, x + .03, y1 + .04, 2.12, .005, 'sn', .4, 'silver'), box(x - .03, y0 + .05, .10, x + .03, y1 + .04, .16, .005, 'sn', .4, 'silver'))
    A(decal('emergency', .42).put(x1 - .0225, 17.05, 1.35, 270), decal('emergency', .42).put(x0 + .0225, 17.12, 1.35, 90))
    C(flat(x0 - .15, x1 + .15, y0, y1 + .22, 2.76, 'ceil', 1.25, 4, 'M_ceil', True), box(x0 - .15, y1 + .22, 2.76, x1 + .15, y1 + .30, 3.05, .012, 's', .6, 'wallcream'))
    # ---- 天花板
    for r in ('genkan', 'hall', 'ldk', 'bed'):
        a, b, c, d = X[r]
        C(flat(a, b, c, d, CH, 'ceil', 1.25, 3, 'M_ceil', True))
    A(caps([X['genkan'], X['hall'], X['ldk'], X['bed'], (-.62, .62, 4.9, 5.02), (-.52, .57, 10.9, 11.02)], CH - .002))
    C(ceillight(.33).move(2.1, 7.3, CH), ceillight(.29).move(-.05, 13.55, CH), pendant(.98, 'mint').move(-2.35, 9.85, CH), downlight(.075).move(0, .85, CH), downlight(.075).move(0, 2.6, CH), downlight(.075).move(0, 4.1, CH), downlight(.075).move(-2.1, 6.4, CH), downlight(.075).move(-2.1, 7.7, CH))
    # 开关、插座、对讲
    for x, y, z, yaw, two in ((.78, 5.02, 1.20, 0, 0), (-.72, 10.9, 1.20, 180, 0), (.74, 11.02, 1.20, 0, 0), (-.95, 1.88, 1.20, 90, 0), (2.1, 13.42, .30, 270, 1), (-2.4, 13.05, .30, 90, 1), (1.1, 5.02, .30, 0, 1), (3.6, 9.45, .30, 270, 1), (-3.4, 9.0, .30, 90, 1)):
        A(outlet(bool(two)).put(x, y, z, yaw))
    A(tex(box(-.075, -.028, -.108, .075, 0, .108, .006, 'n', None, 'white'), 'intercom').put(.98, 5.02, 1.50, 0))
    # ================= 碰撞体
    c = S.solid
    H = CH
    c(-4.0, -2.2, -.4, 4.0, .1, 0); c(-1.2, .1, -.4, 1.6, 1.60, 0)                                                # 楼道、玄关地面
    S.solidm([(-.95, 1.34, 0), (.95, 1.34, 0), (.95, 1.62, F), (-.95, 1.62, F), (-.95, 1.62, -.2), (.95, 1.62, -.2), (-.95, 1.34, -.2), (.95, 1.34, -.2)],
             [(0, 1, 2, 3), (6, 4, 5, 7), (0, 6, 7, 1), (3, 2, 5, 4), (0, 3, 4, 6), (1, 7, 5, 2)])                 # 台阶做成小斜坡
    c(-3.6, 1.60, -.4, 3.8, 16.20, F); c(-2.7, 16.20, -.4, 2.5, 18.0, F - .015)
    c(-1.7, -1.72, 0, 1.7, -1.5, 2.8); c(-1.72, -1.5, 0, -1.5, -.1, 2.8); c(1.5, -1.5, 0, 1.72, -.1, 2.8)         # 楼道三面
    c(-1.72, -.1, 0, -PW_ + .035, .1, H); c(PW_ - .035, -.1, 0, 1.72, .1, H); c(-PW_, -.1, 2.10, PW_, .1, H)
    c(-1.15, .1, 0, -.95, 4.9, H); c(.95, .1, 0, 1.15, .25, H); c(.95, 1.5, 0, 1.95, 2.9, H); c(1.37, .25, 0, 1.55, 1.5, H)
    c(1.75, 2.9, 0, 1.95, 4.3, H); c(.95, 4.3, 0, 1.95, 4.9, H)
    c(-3.6, 4.9, 0, -.60, 5.02, H); c(.60, 4.9, 0, 3.8, 5.02, H); c(-.62, 4.9, DT, .62, 5.02, H)
    c(-3.6, 5.02, 0, -3.4, 11.02, H); c(3.6, 5.02, 0, 3.8, 11.02, H)
    c(-3.6, 10.9, 0, -.50, 11.02, H); c(.55, 10.9, 0, 3.8, 11.02, H); c(-.52, 10.9, DT, .57, 11.02, H)
    c(-2.6, 11.02, 0, -2.4, 16.2, H); c(2.1, 11.02, 0, 2.3, 16.2, H)
    c(-2.6, 16.02, 0, WIN_B[0], 16.2, H); c(WIN_B[1], 16.02, 0, 2.3, 16.2, H); c(WIN_B[0], 16.02, WIN_B[3], WIN_B[1], 16.2, H)
    c(-2.7, 17.8, 0, 2.5, 17.95, 2.6); c(-2.7, 16.2, 0, -2.5, 17.9, 2.6); c(2.3, 16.2, 0, 2.5, 17.9, 2.6)         # 阳台栏杆往上加高一截看不见的，跳不出去


# ------------------------------------------------------------ 小组合

def top_of(parts, x, y, r=.05, d=0.0):
    """这一带最高的点，把东西放上去"""
    z = [p.v[(np.hypot(p.v[:, 0] - x, p.v[:, 1] - y) < r), 2] for p in parts]
    z = np.concatenate(z)
    return float(z.max()) + d if len(z) else d


def phone_(on=True):
    g = Grp([prism(rrect(.074, .152, .012, 3), 0, .009, .0025, col='black', bottom=True)])
    q = flatq(.066, .142, SUV['phone'], 'M_screen') if on else flatq(.066, .142, HUV['phoneback'])
    return g.add(q.move(0, 0, .0096).ghost())


def alarmclock():
    g = Grp([cyl(.048, .040, 20, .005, col='coral', bottom=True).rx(90).move(0, .020, .060)])
    g.add(disc(.041, HUV['alarm'], 20).rx(90).move(0, -.0205, .060).ghost())
    for s in (-1, 1):
        g.add(ball(.021, .021, .016, 10, 5, 'brass', .5).rx(0).ry(s * 32).move(s * .029, 0, .108))
        g.add(tube([(s * .026, 0, .030), (s * .040, 0, 0)], .0045, 6, col='brass'))
    g.add(tube(curve([(-.028, 0, .118), (0, 0, .142), (.028, 0, .118)], 7), .003, 5, col='brass'), cyl(.003, .028, 5, col='brass').move(0, 0, .108))
    return g


def nightlamp(r=.068):
    g = Grp([wd(cyl(.050, .030, 16, .006), 'walnut', 'x'), cyl(.020, .018, 10, col='brass').move(0, 0, .030)])
    g.add(ball(r, r, r * .96, 18, 11, 'bulb', .06).mat('M_lamp_bed').move(0, 0, .044 + r * .84))
    return g


def cork(w=.66, h=.48):
    """软木板，钉着课表和纸条"""
    g = Grp([box(-w / 2, -.012, -h / 2, w / 2, 0, h / 2, 0, 'nwetb', .3, 'cork')])
    for s in (-1, 1):
        g.add(B(s * w / 2, -.020, -h / 2, s * (w / 2 - .018), 0, h / 2, tone='oak', g='z', r=.003, skip='n'), B(-w / 2 + .018, -.020, s * h / 2, w / 2 - .018, 0, s * (h / 2 - .018), tone='oak', g='x', r=.003, skip='nwe'))
    f = -.0135
    for n, x, z, wd_, a, c in (('timetable', -.150, .075, .255, 1.5, 'red'), ('stick0', .075, .150, .062, -6, None), ('stick1', .148, .142, .062, 5, None), ('sketch', .215, -.010, .115, 4, 'sky'), ('stick2', .080, .045, .062, 4, None),
                              ('ph3', -.245, -.115, .075, -6, 'amber'), ('ph9', -.150, -.125, .075, 5, 'green'), ('stick4', -.040, -.120, .062, -3, None), ('coupon', .055, -.150, .092, 7, 'pink'), ('stick5', .160, -.160, .058, -8, None)):
        q = decal(n, wd_)
        k = np.ptp(q.v[:, 2])
        g.add(q.ry(a).move(x, f - .0004 * (abs(a) % 3), z))
        if c:
            g.add(cyl(.0065, .010, 8, .002, col=c, bottom=True).rx(90).move(x, f - .001, z + k * .42))
    return g


def poster(name, w, tape=True):
    """海报：中心在原点，贴墙；四角胶带"""
    px = {n: (a, b) for n, a, b, _, _ in TH.HOME}[name]
    h = w * px[1] / px[0]
    g = Grp([card(w, h, HUV[name], .003, 'paper').ghost()])
    if tape:
        for sx in (-1, 1):
            for sz in (-1, 1):
                g.add(quad(.075, .026, None, None, 'tape').ry(sx * sz * 45).move(sx * (w / 2 - .008), -.0042, sz * (h / 2 - .008)).ghost())
    return g


def notebook_():
    g = Grp([box(-.105, -.072, 0, .105, .072, .007, .002, 'b', None, 'paper')])
    return g.add(flatq(.206, .141, HUV['notebook']).move(0, 0, .0075).ghost())


def keyboard_():
    g = Grp([prism(rrect(.37, .131, .012, 3), 0, .016, .004, col='graph')])
    return g.add(flatq(.356, .118, HUV['keyboard']).move(0, 0, .0166).ghost())


def mouse_():
    return Grp([ball(.031, .052, .034, 12, 6, 'white', .5).move(0, 0, 0), cbox(0, -.022, .029, .006, .018, .006, .002, col='green')])


def mirror(r):
    """圆镜面：朝 -Y，两道斜的反光"""
    d = disc(r, (0, 0, 1, 1), 26).rx(90)
    d.uv, d.col, d.span = None, 'ice', (-r * 1.6, r)
    g = Grp([d.ghost()])
    for a, w in ((-.10, .070), (.02, .026)):
        g.add(Part([(a - .07, -.002, -.13), (a + w - .07, -.002, -.13), (a + w + .07, -.002, .13), (a + .07, -.002, .13)], [(0, 1, 2, 3)], col='white').ghost())
    return g


def powerstrip():
    g = Grp([box(-.13, -.026, 0, .13, .026, .028, .005, 'b', None, 'white')])
    for i in range(4):
        g.add(cbox(-.085 + i * .055, 0, .028, .034, .034, .0015, .0005, 'b', None, 'fog'))
    g.add(cbox(-.03, 0, .028, .030, .040, .036, .006, 'b', None, 'white'), cbox(.08, 0, .028, .026, .030, .030, .005, 'b', None, 'graph'))
    return g


def fruitbowl():
    g = bowl(.13, .075, 'bamboo', 'straw', 20)
    for x, y, z, c in ((-.045, -.03, .055, 'orange'), (.040, -.035, .055, 'orange'), (0, .045, .057, 'orange'), (.055, .035, .060, 'red'), (0, -.005, .098, 'orange')):
        g.add(ball(.038, .038, .035, 11, 7, c).move(x, y, z), cyl(.003, .008, 5, col='moss').move(x, y, z + .034))
    return g


def shelfbrd(w, d=.16, tone='oak'):
    """一字搁板：板面在 z=0"""
    g = Grp([B(-w / 2, -d, -.022, w / 2, 0, 0, tone=tone, g='x', r=.005, skip='n')])
    for s in (-1, 1):
        g.add(tube([(s * (w / 2 - .07), -.004, -.095), (s * (w / 2 - .07), -.004, -.026), (s * (w / 2 - .07), -d + .02, -.026)], .0055, 6, col='graph'))
    return g


def noren_():
    g = Grp([tube([(-.72, 0, 0), (.72, 0, 0)], .011, 8, col='bamboo')])
    r = TH.surf_uv('noren')
    for k in (0, 1):
        P = []
        for i in range(9):
            u = i / 8
            x = -.66 + .66 * k + .012 + u * .636
            P.append([(x + .004 * t * math.sin(u * 9), .020 * math.sin(u * math.tau * 1.5 + k * 2) * (.25 + t) + .02 * t, .012 - .98 * t) for t in np.linspace(1, 0, 8)])
        p = sheet(np.array(P), None, 80, uv=(r[0] + (r[2] - r[0]) * k / 2, r[1], r[0] + (r[2] - r[0]) * (k + 1) / 2, r[3]))
        if face_normals(p.v, p.f)[0][:, 1].mean() > 0:
            p.flip()
        p.m = 'M_surf'
        g.add(p.both(.003).sway(lambda v: .30 * np.clip(-v[:, 2] / 1.0, 0, 1) ** 1.4))
    return g


def rollshade(w, drop, col='sun'):
    g = Grp([cyl(.026, w, 12, .003, col=col, bottom=True).ry(90).move(-w / 2, -.05, 0), quad(w - .02, drop, None, None, col).move(0, -.075, -drop / 2).both(.002), cbox(0, -.075, -drop - .020, w - .015, .012, .022, .003, col='white')])
    for s in (-1, 1):
        g.add(cbox(s * (w / 2 + .006), -.045, -.035, .010, .09, .07, .003, col='white'))
    g.add(tube([(w / 2 - .03, -.085, 0), (w / 2 - .03, -.085, -drop - .25)], .0022, 4, col='white'), ball(.010, .010, .012, 7, 5, 'white').move(w / 2 - .03, -.085, -drop - .26))
    return g


def folded(cols, w=.27, d=.21, seed=0):
    """叠好的衣服"""
    r = random.Random(seed)
    g, z = Grp(), 0
    for c in cols:
        h = r.uniform(.024, .034)
        g.add(cushion(w * r.uniform(.92, 1.03), d * r.uniform(.94, 1.04), h, .025, c, 3, .002).rz(r.uniform(-4, 4)).move(r.uniform(-.006, .006), 0, z))
        z += h * .96
    return g


def tote(col='linen'):
    P = []
    for t in np.linspace(0, 1, 6):
        P.append([((u - .5) * .34 * (1 - .06 * t), -.012 - .045 * math.sin(math.pi * min(1, u)) * (1 - t * .75) * (.4 + .6 * math.sin(math.pi * min(1, .15 + .85 * (1 - t)))), -.62 + .38 * t) for u in np.linspace(0, 1, 9)])
    p = sheet(np.transpose(np.array(P), (1, 0, 2)), col, 80)
    if face_normals(p.v, p.f)[0][:, 1].mean() > 0:
        p.flip()
    g = Grp([p])
    for s in (-1, 1):
        g.add(tube([(s * .085, -.022, -.26), (s * .055, -.018, -.12), (s * .012, -.012, -.006)], 1, 6, col=col, flat=(.026, .005)))
    g.add(decal('badge', .07).move(.02, -.0585, -.47))
    return g


def scarf():
    P = []
    for t in np.linspace(0, 1, 9):
        P.append([((u - .5) * (.16 - .06 * (1 - t)) + .006 * math.sin(t * 9), -.018 - .016 * math.sin(u * 6.3 + t * 3) * t, -.02 - .74 * t) for u in np.linspace(0, 1, 6)])
    p = sheet(np.transpose(np.array(P), (1, 0, 2)), None, 80, uv=HUV['plaid'])
    p.flip() if face_normals(p.v, p.f)[0][:, 1].mean() > 0 else None
    return Grp([p.both(.006).sway(lambda v: .10 * np.clip(-v[:, 2], 0, 1))])


def flowerpot(seed=0, col='terra', petal='yellow', mid='orange'):
    r = random.Random(seed)
    g = herb(col, seed, ('leaf', 'leaf3', 'leaf2'), .095, .17).scale(1.0)
    for i in range(12):
        a, d = i * 2.4, .085 * math.sqrt((i + .5) / 12)
        x, y, z = d * math.cos(a), d * math.sin(a), .29 + r.uniform(-.03, .05)
        g.add(tube([(x * .4, y * .4, .15), (x, y, z)], .0022, 4, col='moss').sway(.06))
        g.add(uplit(flower(.026, petal, mid).ry(r.uniform(-30, 30)).rz(a * 57).move(x, y, z).sway(.12)))
    return g


def tomato():
    """种在花盆里的小番茄，绑着支架"""
    r = random.Random(12)
    g = pot(.13, .22, 'cloud', True, 18)
    for s in (-1, 0, 1):
        g.add(tube([(s * .055, .02 * (s == 0), .18), (s * .040, .02 * (s == 0), .92)], .004, 5, col='green'))
    g.add(tube(curve([(0, 0, .20), (.03, -.02, .42), (-.02, 0, .62), (.02, 0, .84)], 9), .006, 5, col='moss'))
    for i in range(21):
        z = .26 + .60 * i / 21
        q = leaf(r.uniform(.11, .15), .075, .5, .2, r.choice(('leaf', 'leaf2', 'leaf3')), 3)
        g.add(q.ry(r.uniform(-25, 15)).rz(i * 137.5).move(0, 0, z).sway(.10 + .12 * (z - .2)))
    for i in range(7):
        a = i * 2.2
        g.add(ball(.018, .018, .018, 9, 6, 'red' if i % 3 else 'orange').move(.075 * math.cos(a), .075 * math.sin(a), .34 + i * .06))
    return g


# ------------------------------------------------------------ 摆放

def furnish(S):
    A = S.add
    rr = random.Random(99)
    c = S.solid

    def at(g, x, y, z=F, a=0, tilt=None):
        g = Grp().add(g)
        if tilt:
            g.rx(tilt[0]).ry(tilt[1])
        return A(*g.rz(a).move(x, y, z))
    # ================= 楼道
    A(card(.20, .08, HUV['plate303'], .008, 'silver').put(.80, -.1, 1.58, 180), tex(box(-.032, -.022, -.055, .032, 0, .055, .005, 'n', None, 'graph'), 'intercom').put(.80, -.1, 1.36, 180))
    A(box(1.12, -.118, .25, 1.48, -.1, 1.95, .005, 'n', .4, 'cloud'), box(1.15, -.124, .28, 1.45, -.117, 1.92, .003, 'n', .4, 'white'), cbox(1.18, -.130, 1.05, .020, .014, .08, .003, col='graph'))
    A(tube([(1.56, -.14, 0), (1.56, -.14, 2.62)], .030, 8, col='cement'), tube([(-1.30, -.13, 0), (-1.30, -.13, 2.62)], .022, 8, col='cement'))
    at(flowerpot(3, 'terra', 'sakura', 'amber'), -.92, -.34, 0)
    at(umbrella('navy', .84), -.735, -.128, .02, 40, (-6, 0))
    # ================= 玄关
    A(tex(cbox(0, .50, 0, .74, .46, .012, .003, 'b', None, 'mat'), 'doormat', '+z'))
    S.place(shoecab(1.20, .40, .96), 1.365, .875, 0, 270, solid=.98)
    z = .96
    at(pothos(.055, .09, 'white', 14, 2, .05), 1.17, 1.30, z)
    A(framed('framecat', .13, .168, 'oakpal').rx(-10).put(1.22, 1.04, z + .004, 262))
    at([plate(.075, 'latte', None, 14), tube(curve([(-.02, .01, .014), (.02, .03, .018), (.03, -.01, .014), (-.01, -.03, .014), (-.02, .01, .014)], 10), .002, 4, col='brass'), box(-.004, -.045, .012, .006, .005, .016, .001, '', None, 'brass'), ball(.012, .012, .009, 7, 5, 'whale').move(.02, -.02, .018)], 1.13, .72, z)
    at([flatq(.105, .148, HUV['flyer_move']).move(0, 0, .006), box(-.055, -.075, 0, .055, .075, .005, .001, 'b', None, 'paper')], 1.10, .50, z, 14)
    A(tube([(1.345, .875 + .24 * math.cos(t), 1.58 + .24 * math.sin(t)) for t in np.linspace(0, math.tau, 26, endpoint=False)], .013, 7, closed=True, col='oakpal'), mirror(.236).put(1.352, .875, 1.58, 270))
    shoe_ = Grp().add(shoe('choco', 'black', 'tan'))
    at(shoe_.copy(), .26, 1.12, .004, 158)
    at(shoe_.copy().ry(82).move(0, 0, .050), .52, 1.24, .004, 115)
    at(pair(shoe, col='white', sole='white', inn='slate', kind='sneaker', trim='green'), -.34, 1.36, .004, 4)
    at(pair(sandal), .72, .40, .004, 200)
    at(umbstand(), -.80, .34, 0)
    at(umbrella('sky', .86).rx(7), -.80, .36, .02, 20)
    at(umbrella('navy', .88, True).rx(8), -.79, .33, .02, 200)
    c(-.91, .23, 0, -.69, .45, .75)
    at(carton(.44, .34, .30, 'boxprint', 'label1', lx=.02), -.70, 1.02, 0, 90)
    at(carton(.30, .22, .15, 'boxprint2', 'label2'), -.72, 1.05, .302, 78)
    c(-.95, .78, 0, -.52, 1.26, .45)
    A(B(-.95, .68, 1.52, -.934, .98, 1.60, tone='oak', g='y', r=.004, skip='w'))
    for i in range(3):
        A(tube([(-.936, .74 + i * .09, 1.575), (-.905, .74 + i * .09, 1.555), (-.900, .74 + i * .09, 1.575)], .004, 5, col='brass'))
    A(tube([(-.903, .74, 1.56), (-.900, .745, 1.47)], 1, 6, col='green', flat=(.02, .004)), box(-.906, .725, 1.42, -.899, .755, 1.475, .002, '', None, 'brass'), tube([(-.903, .92, 1.56), (-.905, .925, 1.40), (-.900, .925, 1.22)], (.4, 1, 1.3), 6, col='amber', flat=(.030, .006)))
    # ================= 走廊
    at(pair(slipper), -.34, 1.98, F, 4)
    at(pair(slipper, col='sky', sole='linen'), .36, 1.96, F, -6)
    A(framed('framesea', .56, .39, 'white', .022, False).put(-.95, 4.02, 1.42, 90))
    A(B(-.40, -.016, -.045, .40, 0, .045, tone='oak', g='x', r=.005, skip='n').put(.95, 2.24, 1.78, 270))
    for i in range(4):
        A(tube([(0, -.016, 0), (0, -.055, -.012), (0, -.062, .014)], .007, 6, col='brass').put(.95, 1.94 + i * .20, 1.78, 270))
    A(scarf().put(.905, 2.54, 1.78, 270), tote().put(.905, 2.14, 1.785, 270))
    A(tex(box(-.19, -.052, -.075, .19, 0, .075, .006, 'n', None, 'white'), 'breaker').put(.95, 2.24, 2.50, 270))
    S.place(washer(), 1.735, 3.27, F, 270, solid=True)
    A(shelfbrd(1.32, .24).put(1.75, 3.60, 1.62, 270))
    A(tex(box(-.05, -.032, 0, .05, .032, .19, .010, 'b', None, 'white'), 'detergent').put(1.62, 3.12, 1.62, 270), tex(box(-.046, -.03, 0, .046, .03, .17, .010, 'b', None, 'pink'), 'softener').put(1.62, 3.27, 1.62, 262))
    at(folded(('white', 'sky', 'sakura'), .26, .20, 3), 1.62, 3.68, 1.62, 90)
    at(basket(.40, .29, .30, 'latte'), 1.42, 3.95, F, 90)
    at([crumple(.34, .26, .15, 3, 'sky', 9), crumple(.26, .22, .12, 8, 'white', 8).move(.03, .02, .06), sock('navy', 'white', 30).rz(40).move(.05, -.04, .165)], 1.42, 3.95, F + .22, 90)
    c(1.24, 3.72, F, 1.62, 4.18, .6)
    A(noren_().put(.985, 3.60, 2.20, 270))
    at(sock('shirt', 'green', 60, seed=2), .42, 3.42, F, 130)
    # ================= 厨房
    D_, H_ = .65, .85
    k = Grp().add(basecab(3.25, D_, H_, [(.60, 'drawers'), (.70, 'grill'), (.50, 'drawers'), (.90, 'double'), (.55, 'door')]), worktop(3.25, D_, H_, (.28, .97, -.52, -.13)))
    k.add(box(-.98, -.56, H_ - .002, -.37, -.09, H_ + .008, .004, 'b', None, 'black'))
    for x, r in ((-.84, .085), (-.52, .072)):
        for q in (r, r * .62):
            k.add(lathe([(q + .004, 0), (q, .0006)], 22, col='red' if q == r and x < -.6 else 'slate').move(x, -.34, H_ + .0084).ghost())
    k.add(kettle('coral').scale(1.05).rz(40).move(-.52, -.34, H_ + .009), saucepan(.092, .090, 'sage').rz(-62).move(-.84, -.33, H_ + .009))
    k.add(toaster('amber').rz(12).move(-1.36, -.24, H_))
    k.add(bookflat(12, .13, .19, 0, 0)[0].rz(60).move(-1.22, -.50, H_))
    k.add(faucet().move(.625, -.085, H_))
    k.add(dishrack().move(1.32, -.30, H_))
    ut = lathe([(.044, 0), (.048, .006), (.048, .125), (.043, .125), (.042, .02), (0, .02)], 14, col='white', edge=(2,))
    k.add(ut.copy().move(-.18, -.13, H_))
    for i, (cc, a) in enumerate((('oakpal', 0), ('oakpal', 80), ('graph', 160), ('coral', 250))):
        s = Grp([tube([(0, 0, .02), (.018, 0, .24)], .0055, 5, col=cc), ball(.022, .008, .030, 8, 5, cc).move(.020, 0, .262)])
        k.add(s.ry(6).rz(a).move(-.18, -.13, H_))
    k.add(B(-.03, -.045, H_, .20, -.027, H_ + .32, tone='oak', g='z', r=.008).rx(0), cyl(.014, .003, 10, col='tan').rx(90).move(.17, -.0455, H_ + .285))
    k.add(tex(box(.33, -.115, H_, .385, -.075, H_ + .13, .008, 'b', None, 'lime'), 'softener'), cyl(.008, .030, 7, col='white').move(.357, -.095, H_ + .13))
    k.add(box(.42, -.115, H_ + .002, .50, -.07, H_ + .028, .006, 'b', None, 'yellow'), box(.42, -.115, H_ + .028, .50, -.07, H_ + .036, .003, 'b', None, 'green'))
    k.add(plate(.105, 'white', 'sky').ry(5).move(.52, -.33, H_ - .196), plate(.10, 'cream').ry(-4).move(.535, -.325, H_ - .176), bowl(.066, .055, 'wine').move(.50, -.33, H_ - .150), mug('sakura', .038, .082).rx(70).rz(30).move(.80, -.28, H_ - .158))
    k.add(tube([(.60, -.44, H_ - .165), (.70, -.20, H_ - .11)], .0035, 5, col='straw'), tube([(.62, -.45, H_ - .165), (.73, -.22, H_ - .11)], .0035, 5, col='straw'))
    k.add(hood(.74, .52, CH - F - 1.50).move(-.675, 0, 1.50))
    # 吊柜
    for a, b, n in ((-1.62, -1.07, 1), (-.27, 1.62, 4)):
        k.add(B(a, -.33, 1.92, b, 0, 2.56, col='linen', r=.004))
        for i in range(n):
            u0, u1 = a + (b - a) * i / n + .003, a + (b - a) * (i + 1) / n - .003
            k.add(B(u0, -.352, 1.925, u1, -.331, 2.555, tone='cream', g='z', r=.005, skip='n'), bar(.11, 'brass', .022, .0045, True).move(u1 - .035 if i % 2 == 0 else u0 + .035, -.352, 2.01))
    # 挂杆：汤勺锅铲
    k.add(tube([(-.22, -.045, 1.50), (.30, -.045, 1.50)], .006, 6, col='chrome'))
    S.place(k, -3.4, 6.675, F, 90)
    c(-3.4, 5.02, F, -2.74, 8.32, F + .90); c(-3.4, 6.30, 1.6, -2.95, 5.62, 2.7)
    A(wall('w', -3.392, 5.02, 8.32, [WIN_K], F + H_, 2.04, 'tilek', .60, 3), wall('s', 5.028, -3.4, -2.72, (), F + H_, 2.04, 'tilek', .60, 3))
    for dy, seed, t in ((-.30, 1, ('leaf2', 'lime')), (-.02, 4, ('leaf', 'leaf3'))):
        at(herb('white' if seed == 1 else 'terra', seed, t, .045, .075), -3.40, 7.32 + dy, WIN_K[2] + .001)
    at(cactus('sky', 2), -3.40, 7.62, WIN_K[2] + .001)
    S.place(fridge(), -2.36, 5.04, F, 0, solid=True)
    at(carton(.34, .26, .20, None, None, False, 'linen', tape='sage'), -2.44, 5.32, F + 1.78, 8)
    at(basket(.26, .20, .13, 'bamboo').add(softpack('chips', .15, .20, .05, 2).rx(-20).move(-.03, .03, .04), can('soda').move(.07, -.02, .02)), -2.18, 5.33, F + 1.78, -6)
    r_, lv = rack(.96, .42, 1.28)
    S.place(r_, -1.47, 5.035, F, 0, solid=1.30)
    A(microwave().put(-1.60, 5.045, F + lv[2], 0), cooker().put(-1.70, 5.24, F + lv[1], 0))
    at(can('coffee'), -1.16, 5.20, F + lv[2], 170); at(can('coffee'), -1.24, 5.27, F + lv[2], 60)
    at([cupnoodle(False), cupnoodle(False).move(.105, .01), cupnoodle(False).move(.05, 0, .111)], -1.32, 5.25, F + lv[1], 170)
    A(tex(box(-.125, -.08, 0, .125, .08, .30, .020, 'b', None, 'white'), 'ricebag').put(-1.74, 5.24, F + lv[0], 0))
    for i in range(3):
        at(pet('water', 'ice', .045, .30), -1.45 + i * .10, 5.23 + .02 * (i % 2), F + lv[0], 90 + i * 20)
    at(pothos(.07, .11, 'terra', 18, 7, .062), -1.12, 5.24, F + lv[3])
    A(bookrow(-.20, .10, .13, (.17, .23), random.Random(31), .92).put(-1.60, 5.18, F + lv[3], 0))
    at(tex(cbox(0, 0, 0, .20, .10, .10, .008, 'b', None, 'sakura'), 'tissue', '-y'), -1.36, 5.22, F + lv[3], 176)
    A(decal('note_trash', .30).put(-.83, 5.0225, 1.62, 0))
    # 半岛
    g = Grp([B(-.925, -.44, .07, .925, .02, .955, col='cream', r=.004, cell=.3), B(-.925, -.40, 0, .90, -.02, .07, col='choco', r=0, skip='tb')])
    g.add(B(-.925, -.50, .955, .965, .045, 1.0, tone='oak', g='x', r=.010, skip='w'))
    for i in range(26):                                                                                          # 餐厅一侧的竖木条
        x = -.90 + i * .0715
        g.add(B(x - .024, .019, .075, x + .024, .034, .950, tone='oak', g='z', r=.004, skip='s', cell=.45))
    for i in range(3):
        a, b = -.62 + i * .52, -.62 + (i + 1) * .52
        g.add(B(a + .003, -.460, .085, b - .003, -.439, .945, col='sage', r=.005, skip='n'), bar(.13, 'brass', vert=True).move(b - .045 if i != 1 else a + .045, -.460, .82))
    S.place(g, -2.475, 8.76, F, 180)
    c(-3.4, 8.32, F, -1.52, 8.80, F + 1.0)
    z = F + 1.0
    at(fruitbowl(), -2.55, 8.56, z); at(sakura_vase().scale(1.15), -1.78, 8.60, z, 200)
    at([mug('mustard', fill='choco'), ], -2.12, 8.47, z, 210); at(bookflat(33, .15, .21, 0, 0, 'cover_photo')[0], -2.98, 8.55, z, 78)
    at([flatq(.104, .146, HUV['flyer_ramen']), flatq(.150, .212, HUV['notice']).rz(16).move(-.09, .03, -.001)], -3.18, 8.50, z + .002, 100)
    A(trashbin('white', 'sage', 'stick3').put(-2.44, 8.140, F, 180), trashbin('white', 'coral', None).put(-2.10, 8.145, F, 180)); c(-2.60, 7.98, F, -1.95, 8.32, .6)
    # ================= 餐厅
    tx, ty, tz = -2.35, 9.85, F + .72
    at(dtable(), tx, ty); c(tx - .66, ty - .41, F, tx + .66, ty + .41, tz)
    for x, y, a, cu in ((-2.66, 9.40, 180, 'cushion'), (-2.02, 9.36, 176, 'cushion'), (-2.68, 10.36, 0, 'sky'), (-1.96, 10.52, -16, 'sky')):
        at(dchair('white', cu), x, y, F, a)
        c(x - .19, y - .19, F, x + .19, y + .19, F + .44)
    for x, y, a in ((-2.66, 9.62, 0), (-2.0, 10.09, 180)):
        at(tex(cbox(0, 0, 0, .42, .28, .003, .001, 'b', None, 'sage'), 'plaid', '+z'), x, y, tz, a)
    at(cupnoodle(True), -2.58, 9.66, tz + .003, 20); at(pet('tea', 'amber'), -2.86, 9.70, tz)
    at(mug('white', band='green', fill='latte'), -2.10, 10.02, tz + .003, 150); at(plate(.10, 'white', 'sakura2'), -1.93, 10.10, tz + .003)
    at([cbox(0, 0, .010, .055, .042, .012, .004, col='dough'), ball(.004, .003, .002, 5, 3, 'tan').move(.045, .02, .011), ball(.003, .004, .002, 5, 3, 'tan').move(-.03, -.045, .011)], -1.93, 10.10, tz + .008, 25)
    at([flatq(.150, .204, HUV['testpaper'])], -2.27, 9.66, tz + .002, -14); at([cyl(.0038, .14, 6, col='red').ry(90)], -2.20, 9.70, tz + .006, 40)
    at(tex(cbox(0, 0, 0, .035, .035, .13, .006, 'b', None, 'soy'), 'soysauce'), -2.40, 9.95, tz, 10); at(tex(cbox(0, 0, 0, .21, .11, .065, .008, 'b', None, 'mint'), 'tissue', '-y'), -2.55, 10.10, tz, 5)
    at(shopbag(.24, .14, .26, 4), -2.86, 10.06, tz, 25)
    A(poster('calendar', .34, False).put(-1.12, 10.898, 1.68, 180), poster('timetable', .30, False).put(-.80 - .72, 10.898, 1.40, 180))
    A(shelfbrd(1.15, .17).put(-2.55, 10.9, 1.86, 180))
    A(bookrow(-.50, -.10, .13, (.16, .22), random.Random(77), .95).move(0, -.15, 0).put(-2.55, 10.9, 1.86, 180), framed('ph5', .13, .15, 'white').rx(-8).put(-2.40, 10.82, 1.864, 180), framed('ph11', .13, .15, 'oakpal').rx(-8).put(-2.22, 10.83, 1.864, 176))
    at(pothos(.062, .10, 'white', 12, 9, .055), -2.06, 10.81, 1.86)
    for i, (dx, L) in enumerate(((-.05, .55), (.03, .78), (.08, .42))):
        A(vine([(0, 0, .10), (dx * .6, -.05, .09), (dx, -.075, -.05), (dx * 1.2, -.07, -L * .5), (dx * 1.5, -.065, -L)], int(L * 18), .046, i + 3).put(-2.06, 10.81, 1.86, 180))
    k = WIN_D
    A(rollshade(k[1] - k[0] - .02, .42, 'butter').put(-3.40 + .012, (k[0] + k[1]) / 2, k[3] - .035, 90))
    at(herb('sky', 11, ('leaf2', 'leaf'), .055, .09), -3.44, 9.50, k[2] + .001); at(cactus('sakura', 5), -3.44, 9.72, k[2] + .001)
    at(monstera(.92, 9, 3, .15, .26, 'cloud'), -3.04, 10.58); c(-3.22, 10.42, F, -2.88, 10.78, .9)
    # ================= 客厅
    S.place(tvboard(), 2.30, 5.045, F, 0, solid=True)
    A(tv().put(2.30, 5.27, F + .44, 0))
    z = F + .44
    A(tex(box(-.075, -.13, 0, .075, 0, .028, .004, 'b', None, 'white'), 'router').put(1.60, 5.22, z, 8))
    for s in (-1, 1):
        A(tube([(1.60 + s * .055, 5.13, z + .02), (1.60 + s * .07, 5.12, z + .17)], .005, 6, col='white'))
    at(pothos(.055, .09, 'sakura', 12, 21, .048), 3.08, 5.24, z)
    A(box(2.16, 5.10, F + .291, 2.44, 5.34, F + .335, .006, 'b', None, 'ink'), box(2.16, 5.336, F + .300, 2.20, 5.345, F + .305, 0, '', None, 'green'))
    A(bookrow(-.24, .02, .12, (.10, .125), random.Random(41), .95).put(2.30, 5.22, F + .134, 0))
    at(tex(cbox(0, 0, 0, .13, .03, .16, .003, 'b', None, 'navy'), 'gamebox'), 2.50, 5.28, F + .134, 185)
    for n, x, zz, w_, h_, cc in (('ph2', 1.62, 1.74, .26, .30, 'oakpal'), ('ph6', 1.95, 1.80, .19, .22, 'white'), ('ph10', 2.24, 1.73, .24, .28, 'graph')):
        A(framed(n, w_, h_, cc, .016, False).put(x, 5.02, zz, 0))
    A(shelfbrd(.62, .16).put(2.86, 5.02, 1.62, 0), framed('framecat', .15, .194, 'oakpal').rx(-8).put(2.70, 5.10, 1.624, 4))
    at(pothos(.050, .080, 'mint', 11, 27, .046), 2.98, 5.11, 1.62); at(tex(cbox(0, 0, 0, .13, .03, .16, .003, 'b', None, 'navy'), 'gamebox'), 2.83, 5.08, 1.62, 176)
    A(rugflat(2.10, 1.90, 'rugl').move(2.30, 7.15, F))
    at(coffeetable(), 2.30, 7.16, F + .002); c(1.83, 6.90, F, 2.77, 7.42, F + .37)
    z = F + .002 + .36
    at(softpack('chips', .19, .26, .06, 1, True), 2.52, 7.18, z, 35); at(can('soda'), 2.08, 7.06, z, 210); at(can('soda', lie=True), 2.20, 7.32, z, 60)
    at(tex(cbox(0, 0, 0, .043, .150, .018, .005, 'b', None, 'graph'), 'remote', '+z'), 2.33, 7.02, z, -28); at(softpack('latiao', .15, .10, .02, 4, True), 2.04, 7.26, z, -20)
    at(gamepad('white'), 1.98, 6.55, F + .012, -35); A(cable([(1.98, 6.60, F + .03), (1.85, 6.68, F + .016), (1.62, 6.42, F + .016), (1.75, 6.0, F + .004), (2.05, 5.62, F + .004), (2.20, 5.36, F + .012), (2.22, 5.342, F + .31)], .0026, 30, 'cabled'))
    at(mug('sky', fill='choco'), 2.62, 6.99, z, 60); at(bookstack([30, 7, 19], rr, .12, .17, 'cover_manga'), 2.66, 7.33, z, 80)
    S.place(sofa(), 2.28, 8.86, F, 180)
    c(1.38, 8.44, F, 3.18, 9.02, F + .43); c(1.38, 9.02, F, 3.18, 9.32, F + .86); c(1.38, 8.44, F, 1.54, 9.32, F + .60); c(3.02, 8.44, F, 3.18, 9.32, F + .60)
    at(sf(pillow(.42, .40, .15, 10, 10, None, 5), 'knit', .5, 'xy').rx(72), 1.72, 8.96, F + .60, -14)
    p = pillow(.40, .38, .14, 10, 10, None, 9)
    at(planar(p, 'plaid', '+z').rx(70), 2.90, 8.96, F + .59, 16)
    at(folded(('white', 'mint', 'graph', 'sky'), .28, .22, 6), 2.52, 8.70, F + .435, 10); at(sock('navy', 'white', 80, seed=4), 2.22, 8.62, F + .44, 70)
    fl, h = floorlamp()
    at(fl, 3.24, 9.72); c(3.10, 9.58, F, 3.40, 9.88, 1.6)
    lc, cells = lowcase(1.60, .32, .80)
    S.place(lc, 2.02, 10.885, F, 180, solid=.82)
    for i, (a, b) in enumerate(cells):
        for j, z0 in enumerate((.072, .423)):
            if (i, j) in ((1, 0), (2, 1)):
                q = tex(box((a + b) / 2 - .19, -.30, z0, (a + b) / 2 + .19, -.04, z0 + .23, .012, 'b', None, 'latte' if i == 1 else 'sage'), 'leafdeco')
                A(q.put(2.02, 10.885, F, 180), tube([((a + b) / 2 - .05, -.300, z0 + .15), ((a + b) / 2, -.322, z0 + .14), ((a + b) / 2 + .05, -.300, z0 + .15)], .006, 5, col='tan').put(2.02, 10.885, F, 180))
            else:
                A(bookrow(a, b, .16, (.18, .27), random.Random(i * 7 + j), .9 if j else .75).move(0, -.27, z0).put(2.02, 10.885, F, 180))
    z = F + .80
    A(framed('ph1', .15, .174, 'white').rx(-9).put(1.42, 10.74, z + .004, 172), framed('ph8', .12, .14, 'oakpal').rx(-9).put(1.60, 10.70, z + .004, 188))
    at(whale_plush('whale', True).scale(.52), 2.05, 10.72, z, 30)
    at(pothos(.075, .12, 'mint', 18, 14, .065), 2.58, 10.70, z); at(bookstack([5, 22], rr), 1.86, 10.70, z, 12)
    A(framed('framesea', .78, .54, 'oakpal', .024, False).put(2.02, 10.9, 1.42, 180))
    at(rubber(1.62, 28, 5, .18, .32, 'cloud'), 3.26, 10.52); c(3.06, 10.32, F, 3.46, 10.72, 1.2)
    at(monstera(.70, 7, 8, .13, .22, 'terra'), 3.32, 5.72); c(3.18, 5.58, F, 3.46, 5.86, .8)
    k = WIN_L
    ym = (k[0] + k[1]) / 2
    A(curtainrod(3.25, 'oakpal').put(3.49, ym, 2.40, 270))
    for y, seed in ((k[0] - .10, 1), (k[1] + .10, 2)):
        A(curtain(.40, 1.72, 5, .042, .4, seed, 5, col='wallgreen', sway=.12).rz(90).move(3.47, y, 2.375))
    A(curtain(.95, 1.45, 9, .020, .5, 4, 4, col='white', m='M_sheer', sway=.30, per=4).rz(90).move(3.555, 8.36, 2.32))
    at(cactus('amber', 3), 3.63, 6.52, k[2] + .001); at(herb('sakura', 15, ('leaf', 'leaf2'), .05, .08), 3.63, 6.80, k[2] + .001); at(whale_plush('ice', True).scale(.34), 3.63, 7.20, k[2] + .001, 100)
    # 挂钟
    ck = (.025, 10.9, 2.56)
    A(cyl(.158, .030, 30, .007, col='oakpal', bottom=True).rx(90).move(*ck), disc(.142, HUV['clock'], 30).rx(90).move(ck[0], ck[1] - .0305, ck[2]).ghost())
    hand = lambda L, w, y: Part([(-w, y, -.018), (w, y, -.018), (w * .7, y, L), (-w * .7, y, L)], [(0, 1, 2, 3)], col='ink')
    S.mover('A_clock_h', (ck[0], ck[1] - .034, ck[2]), hand(.070, .0055, 0).ry(-52).move(ck[0], ck[1] - .034, ck[2]), 'turn', (0, 0, 1), -360, 43200, 'loop')
    S.mover('A_clock_m', (ck[0], ck[1] - .037, ck[2]), Grp([hand(.112, .0038, 0), cyl(.009, .006, 10, col='green').rx(90)]).ry(96).move(ck[0], ck[1] - .037, ck[2]), 'turn', (0, 0, 1), -360, 3600, 'loop')
    # ================= 卧室
    bx, by, bz = -1.69, 14.225, F + .50
    at(bed(), bx, by); c(-2.4, 13.08, F, -1.0, 15.32, F + .52); c(-2.4, 15.30, F, -1.0, 15.53, F + .96)
    px_, py_ = -1.34, 13.80
    dv = duvet(2, (px_ - bx, py_ - by)).move(bx, by, bz)
    A(dv)
    at(pillow(.62, .40, .17, 14, 10, 'white', 1), -1.78, 15.02, bz - .015, 5, (6, 0)); at(sf(pillow(.50, .34, .13, 12, 9, None, 2), 'sheet', .5, 'xy'), -1.28, 14.98, bz - .01, -24, (8, 0))
    at(whale_plush(), -1.22, 15.0, .72, 131)          # 搁在条纹枕头上：放在被子上会挡住躺着的人的脸，还碰到撑床的胳膊
    zp = top_of(dv, px_, py_, .06)
    at(phone_(), px_, py_, zp + .001, 14)
    A(cable([(px_ + .02, py_ - .075, zp + .008), (px_ + .10, py_ - .15, top_of(dv, px_ + .10, py_ - .15, .06, .006)), (-1.10, 13.58, top_of(dv, -1.10, 13.58, .06, .008)), (-.99, 13.54, top_of(dv, -1.0, 13.54, .05, .004)), (-.885, 13.50, bz - .12), (-.86, 13.44, F + .10), (-.84, 13.36, F + .006), (-.76, 13.26, F + .006), (-.80, 13.14, F + .05)], .0026, 40))
    at(powerstrip(), -.80, 13.12, F, 78); A(cable([(-.82, 12.99, F + .012), (-1.0, 12.66, F + .005), (-1.42, 12.72, F + .005), (-1.9, 12.98, F + .005), (-2.30, 13.05, F + .01), (-2.375, 13.05, .30)], .0035, 20, 'white'))
    z = F + .93 + .026
    at(alarmclock(), -1.86, 15.39, z, 8); at(bookstack([14, 2, 28], rr, .13, .19), -2.10, 15.41, z, 6)
    at(pothos(.052, .085, 'sakura', 12, 31, .046), -2.28, 15.40, z); at(nightlamp(), -1.20, 15.40, z); at(mug('white', band='sky'), -1.48, 15.37, z, 40)
    # 床边墙：海报、照片串
    A(poster('poster_sunset', .68).put(-2.396, 12.47, 1.66, 90), poster('poster_tree', .40).put(-2.396, 13.42, 1.78, 90))
    for i, (n, y, zz, a) in enumerate((('ph2', 13.86, 1.86, -4), ('ph6', 13.88, 1.68, 5))):
        A(card(.115, .1334, HUV[n], .0015).ghost().ry(a).put(-2.397, y, zz, 90))
    y0, y1 = 14.06, 15.92
    nail = [y0, 14.68, 15.30, y1]
    pts = []
    for a, b in zip(nail[:-1], nail[1:]):
        for t in np.linspace(0, 1, 9)[: 9 if b == y1 else 8]:
            pts.append((-2.378, a + (b - a) * t, 2.14 - .15 * 4 * t * (1 - t)))
    A(tube(pts, .0024, 4, col='white'))
    for y in nail:
        A(cyl(.007, .012, 7, .002, col='brass', bottom=True).ry(90).move(-2.398, y, 2.142))
    li = lambda y: float(np.interp(y, [p[1] for p in pts], [p[2] for p in pts]))
    for i in range(16):
        y = y0 + .06 + i * (y1 - y0 - .12) / 15
        A(cyl(.004, .012, 5, col='graph').move(-2.374, y, li(y) - .014), ball(.0105, .0105, .014, 6, 4, 'bulb').mat('M_lamp_string').move(-2.374, y, li(y) - .026))
    for i, n in enumerate(('ph4', 'ph10', 'ph12', 'ph7', 'ph1', 'ph9', 'ph3', 'ph11')):
        y = y0 + .13 + i * (y1 - y0 - .24) / 7
        A(card(.105, .1218, HUV[n], .0012).ghost().ry(rr.uniform(-7, 7)).put(-2.388, y, li(y) - .090, 90), cbox(0, -.004, 0, .008, .010, .030, .001, col=('pink', 'sky', 'mint', 'yellow')[i % 4]).put(-2.388, y, li(y) - .036, 90))
    # 衣柜
    S.place(wardrobe(), -1.69, 11.035, F, 0, solid=True)
    at(carton(.52, .36, .30, None, 'fragile', False, 'card', seed=3), -1.98, 11.36, F + 2.085, 183); at(carton(.36, .30, .20, 'boxprint2', None), -1.42, 11.34, F + 2.085, 176)
    A(B(-.17, -.016, -.03, .17, 0, .03, tone='oak', g='x', r=.004, skip='n').put(1.36, 11.02, 1.84, 0))
    for i in (-1, 1):
        A(tube([(i * .10, -.016, 0), (i * .10, -.060, -.010), (i * .10, -.066, .016)], .006, 5, col='brass').put(1.36, 11.02, 1.84, 0))
    A(shirt('navy', .44, .68, .54, True, 13, None, True, 0, None, lo=True).move(-.10, -.115, 0).put(1.36, 11.02, 1.84, 0), necktie('tie').move(.10, -.075, 0).put(1.36, 11.02, 1.84, 0))
    # 书架
    S.place(bookshelf(), 2.09, 15.52, F, 270, solid=True)
    z = F + 2.024
    at(pot(.085, .13, 'white', False, 16), 1.94, 15.34, z)
    for i, (a, b, L) in enumerate(((-.12, .30, .95), (-.16, .10, 1.35), (-.17, -.06, .75), (-.10, -.32, 1.10), (-.15, .20, .55), (-.05, -.22, .60))):
        A(vine([(1.94, 15.34, z + .12), (1.94 + a * .6, 15.34 + b * .5, z + .16), (1.94 + a - .075, 15.34 + b, z + .03), (1.94 + a - .085, 15.34 + b * 1.05, z - L * .5), (1.94 + a - .075, 15.34 + b * 1.12, z - L)], int(L * 17) + 4, .058, i + 40))
    at(pothos(.01, .13, 'white', 14, 44, .06).move(0, 0, 0)[3:], 1.94, 15.34, z)
    at(carton(.30, .24, .20, None, None, False, 'sky', tape='white'), 1.92, 15.80, z, 90)
    # 书桌
    dx, dy = 2.085, 14.28
    k = Grp().add(desk())
    h = .72
    k.add(monitor().rz(-4).move(-.06, -.17, h), [flatq(.72, .30, HUV['deskmat']).move(-.05, -.42, h + .0042).ghost(), box(-.41, -.57, h, .31, -.27, h + .003, 0, 'bt', None, 'ink')])
    k.add(keyboard_().rz(2).move(-.12, -.40, h + .0045), mouse_().rz(-8).move(.19, -.42, h + .0045))
    for n, x, z_, a in (('stick0', -.335, .345, 6), ('stick3', -.335, .275, -5), ('stick5', .215, .118, 4)):
        k.add(decal(n, .052).ry(a).rz(-4).move(x, -.19, h + z_))
    k.add(mug('mint', fill='choco').rz(200).move(.44, -.47, h), can('coffee').rz(170).move(-.50, -.24, h), can('coffee').rz(30).move(-.57, -.31, h))
    k.add(notebook_().rz(-13).move(.54, -.30, h + .0005), bookstack([9, 1, 24, 15], random.Random(2), .15, .21, 'cover_math').rz(94).move(-.64, -.50, h), pencup('sky', 6).move(-.68, -.12, h), cactus('coral', 1).move(.36, -.10, h))
    k.add(cyl(.0038, .14, 6, col='blue').ry(90).rz(20).move(.46, -.36, h + .012), box(.60, -.545, h, .655, -.505, h + .018, .004, 'b', None, 'white'), tex(box(-.052, -.034, 0, .052, .034, .042, .012, 'b', None, 'rice'), 'onigiri', '+z').rz(24).move(.30, -.585, h))
    ln, lh = desklamp()
    k.add(ln.rz(30).move(.69, -.075, h + .036))
    k.add(headphones().rz(-20).rx(0).move(-.36, -.10, h))
    S.place(k, dx, dy, F, 270)
    ca, sa = math.cos(math.radians(30)), math.sin(math.radians(30))
    lx_, ly_ = .69 + lh[0] * ca, -.075 + lh[0] * sa
    S.desk_lamp = (dx + ly_, dy - lx_, F + h + .036 + lh[2])
    c(1.43, 13.50, F + .55, 2.1, 15.06, F + .72); c(1.50, 14.57, F, 2.1, 15.0, F + .7); c(1.95, 13.5, F, 2.1, 15.06, F + .6); c(1.43, 13.50, F, 1.56, 13.62, F + .72)
    # 主机、插线
    A(box(1.62, 13.60, F + .015, 2.05, 13.80, F + .45, .010, '', .25, 'graph'), cbox(1.618, 13.645, F + .40, .006, .018, .018, .002, col='green'))
    for i in range(7):
        A(box(1.612, 13.67 + i * .016, F + .07, 1.622, 13.678 + i * .016, F + .34, 0, 'e', None, 'ink'))
    for y in (13.63, 13.77):
        A(cbox(1.84, y, F, .30, .03, .016, .004, col='black'))
    A(cable([(2.05, 14.32, F + .74), (2.07, 14.30, F + .5), (2.05, 14.05, F + .16), (2.04, 13.82, F + .22)], .004, 16, 'cabled'), cable([(2.04, 13.72, F + .12), (2.07, 13.60, F + .02), (2.085, 13.42, .28)], .004, 12, 'cabled'))
    A(cork().put(2.098, 13.84, 1.72, 270), poster('poster_tower', .56).put(2.096, 14.66, 1.76, 270))
    # 椅子
    at(officechair().add(hoodie_on_back()), 1.00, 14.20, F, 90 - 14)
    c(.78, 13.98, F, 1.22, 14.42, F + .47)
    # 三屉柜：镜头架
    S.place(chest(), 2.085, 12.55, F, 270, solid=True)
    z = F + .76
    ri = Grp([B(-.36, -.31, 0, .36, -.02, .030, tone='walnut', g='x', r=.004), B(-.36, -.16, .030, .36, -.02, .085, tone='walnut', g='x', r=.004)])
    for x, y, zz, L, r, t, rg, hd in ((-.27, -.24, .030, .088, .032, 'tag0', None, False), (-.09, -.24, .030, .062, .034, 'tag1', 'amber', False), (.10, -.24, .030, .105, .033, 'tag2', None, False), (.0, -.095, .085, .185, .043, 'tag3', 'white', True), (.22, -.10, .085, .118, .039, 'tag4', 'green', False)):
        ri.add(lens(L, r, t, rg, hd).move(x, y, zz))
    ri.add(camera('ink', 'silver').rz(18).move(-.24, -.095, .085))
    A(ri.put(2.085, 12.55, z, 270))
    at([lathe([(.030, 0), (.034, .02), (.024, .055), (.008, .066), (.006, .10), (0, .10)], 12, col='coral')], 1.78, 12.24, z, 0)
    A(shelfbrd(.72, .17).put(2.10, 12.55, 1.62, 270))
    A(camera('brown', 'silver', .035).put(2.00, 12.76, 1.62, 262), camera('graph', 'graph', .055).put(2.00, 12.55, 1.62, 280), framed('ph2', .12, .14, 'white').rx(-8).put(2.04, 12.33, 1.624, 270))
    b_ = backpack().rx(-9)
    A(b_.put(1.90, 13.20, F + .008, 262)); c(1.74, 13.04, F, 2.1, 13.38, .55)
    # 地毯和地上的东西
    A(rugshag(1.50, 2.70, 3).move(-.10, 13.78, F))
    at(sock('shirt', 'green', 65), -.42, 13.02, F + .032, 25); at(sock('shirt', 'green', 20, seed=6), .30, 14.98, F + .034, 200)
    at([crumple(.46, .40, .10, 5, 'mint', 11)], -.58, 14.72, F + .030, 20)
    at(shopbag(.25, .15, .27, 9), .78, 13.02, F, -32); at(softpack('chips', .19, .26, .06, 7, True), .52, 12.82, F, 60); at(pet('tea', 'amber', lie=True), .60, 13.34, F + .036, 150)
    at(bookstack([30, 34, 6, 11], random.Random(4), .115, .17, 'cover_manga'), -.62, 13.46, F + .036, 12)
    at(wirebin(), -1.28, 12.93); c(-1.41, 12.80, F, -1.15, 13.06, .42)
    for x, y, s in ((-1.02, 12.84, 1), (-1.12, 12.56, 2), (-.66, 12.46, 3)):
        at(paperball(.034, s), x, y, F + .026)
    at(gamepad('ink'), .28, 13.62, F + .036, 40)
    # 窗帘、空调
    A(curtainrod(3.42).move(0, 15.895, 2.43))
    for x, sd in ((-1.545, 1), (1.545, 2)):
        A(curtain(.40, 2.27, 5, .048, .35, sd, 7, 'curtain', None, .9, .10).move(x, 15.895, 2.405))
        for i in range(6):
            A(ring().move(x - .17 + i * .068, 15.895, 2.43))
    for x, w_, n, sd in ((-.98, .62, 8, 3), (1.25, .20, 4, 5)):
        A(curtain(w_, 2.20, n, .017, .5, sd, 5, col='white', m='M_sheer', sway=.38, flare=.03, per=4).move(x, 15.972, 2.36))
    A(tube([(-1.40, 15.972, 2.37), (1.40, 15.972, 2.37)], .007, 6, col='white'))
    A(aircon().put(1.44, 16.02, 2.55, 180))
    A(tube([(1.90, 15.98, 2.62), (2.02, 15.98, 2.62), (2.05, 16.0, 2.60)], .028, 8, col='white'))
    # ================= 阳台
    zb = F - .015
    S.place(acunit(), -2.04, 16.235, zb, 0, solid=True)
    A(tube([(-1.66, 16.24, zb + .30), (-1.58, 16.235, zb + .34), (-1.56, 16.235, 1.2), (-1.56, 16.235, 2.5), (-1.56, 16.235, 2.72)], .024, 8, col='cloud'))
    PY = 17.32
    for x in (-1.98, 1.98):
        A(cbox(x, PY, 2.745, .10, .10, .015, .004, 't', col='silver'), tube([(x, PY, 2.75), (x, PY, 2.17)], .011, 7, col='silver'))
        A(tube([(x, PY + .028 * math.cos(t), 2.142 + .028 * math.sin(t)) for t in np.linspace(0, math.tau, 12, endpoint=False)], .006, 5, closed=True, col='silver'))
    A(tube([(-2.25, PY, 2.128), (2.12, PY, 2.128)], .0155, 10, col='chrome'))
    zl = 2.128 + .012
    for x, g in ((-1.66, shirt('white', seed=1, sway=.30)), (-1.22, shirt('navy', .44, .60, .20, False, 5, sway=.32)), (-.76, shirt('white', .44, .60, .20, False, 8, 'tshirt', sway=.32))):
        A(g.rz(rr.uniform(-10, 10)).move(x, PY, zl))
    A(towel(.34, .56, 'towel', .30, 2).move(-.30, PY, zl + .002))
    A(sockhanger(3).move(1.66, PY, zl + .002))
    for x in (-.43, -.18):
        A(cbox(x, PY, 2.108, .012, .046, .055, .003, col=rr.choice(('pink', 'sky', 'yellow', 'mint'))))
    at(tomato(), 2.02, 17.52, zb); at(flowerpot(8, 'terra', 'sakura', 'amber').scale(1.15), 1.66, 17.56, zb); c(1.50, 17.36, zb, 2.2, 17.8, .7)
    at(pair(sandal, col='sage', sole='latte'), .74, 16.52, zb, 184); at(wateringcan(), 2.02, 16.92, zb, 120); c(1.90, 16.80, zb, 2.14, 17.04, .4)


def eyes():
    """相机可能到的位置：每个房间铺一层网格，从蹲着到天花板藏掉以后的高处"""
    E = []
    for r, (a, b, c, d) in X.items():
        if r == 'shoe':
            continue
        nx, ny = max(2, round((b - a) / .62)), max(2, round((d - c) / .62))
        for k, z in enumerate((.35, .95, 1.6, 2.3, 3.4, 4.8)):
            for i in range(nx):
                for j in range(ny):
                    s = .25 * ((k * 2 + i + j) % 3 - 1)
                    E.append((a + .12 + (b - a - .24) * (i + .5 + s) / nx, c + .12 + (d - c - .24) * (j + .5 - s) / ny, z))
    return np.array(E)


def make(wins):
    S = Room('player_home', '汐见公寓 303')
    backdrop(S, wins)
    shellwork(S)
    furnish(S)
    return S


# ------------------------------------------------------------ 点位、灯、路网

def layout(S):
    S.spawn('entry', 0, .72, 0, 0)
    S.spawn('bed', -.30, 13.60, F, 90)
    S.door('exit', '出门', 0, 0, 0, 180, 1.02)
    P = S.spot
    zb = F + .50
    P('phone', 'phone', '亮着的手机', -1.34, 13.80, zb + .06, 270)
    P('bed_sit', 'sit', '床边', -1.12, 14.30, zb + .05, 90)
    P('sofa_l', 'sit', '沙发左边', 2.65, 8.72, F + .43, 180)
    P('sofa_r', 'sit', '沙发右边', 1.91, 8.72, F + .43, 180)
    P('desk_chair', 'sit', '书桌前的椅子', 1.00, 14.20, F + .47, 104)
    P('dining_a', 'sit', '餐椅', -2.02, 9.36, F + .47, 356)
    P('dining_b', 'sit', '餐椅', -1.96, 10.52, F + .47, 196)
    P('desk', 'look', '书桌和电脑', .92, 13.42, F, 47)
    P('fridge', 'look', '冰箱贴', -2.28, 6.28, F, 185)
    P('wardrobe', 'look', '衣柜', -1.42, 12.24, F, 190)
    P('tv', 'look', '电视', 2.30, 6.22, F, 180)
    P('photos', 'look', '墙上的照片串', -.55, 14.78, F, 278)
    P('poster', 'look', '日落海报', -1.70, 12.38, F, 270)
    P('lenses', 'look', '镜头架', 1.08, 12.52, F, 90)
    P('bookshelf', 'look', '书架', 1.06, 15.46, F, 90)
    P('shoebox', 'look', '鞋柜上的相框', .42, .92, 0, 90)
    P('parcel', 'item', '还没拆的快递', -.70, 1.02, .46, 270)
    P('washer', 'look', '洗衣机', .46, 3.32, F, 90)
    P('trash_rule', 'look', '垃圾分类表', -.80, 5.72, F, 180)
    P('stove', 'look', '灶台', -2.24, 6.66, F, 232)
    P('calendar', 'look', '日历', -1.14, 10.22, F, 0)
    P('snacks', 'look', '茶几上的零食', 1.46, 7.16, F, 90)
    P('conbini_bag', 'item', '便利店的袋子', .78, 13.02, F, 0)
    P('tomato', 'look', '小番茄', 1.22, 17.02, F - .015, 60)
    P('city', 'photo', '阳台上的城市', .35, 17.10, F - .015, 0)
    st = S.stand
    st(-2.24, 7.30, F, 270, 'work', 'adult'); st(.35, 8.55, F, 110, 'phone', 'student'); st(.24, 2.45, F, 180, 'stand', 'any')
    st(-.10, 17.36, F - .015, 0, 'lean', 'student'); st(.42, 12.02, F, 340, 'chat', 'student'); st(-.75, 9.55, F, 270, 'chat', 'any')
    st(2.65, 8.72, F + .43, 180, 'sit', 'any'); st(-2.02, 9.36, F + .47, 356, 'sit', 'any')
    S.walk([(0, -.85, 0), (0, .72, 0), (0, 2.0, F), (0, 4.4, F), (.1, 5.7, F), (-.2, 7.4, F), (-2.18, 6.75, F), (-.62, 9.6, F), (1.18, 6.1, F), (2.3, 6.22, F),
            (.02, 10.35, F), (.12, 11.7, F), (.20, 13.1, F), (.22, 15.3, F), (.62, 15.95, F), (.62, 16.72, F - .015), (-.95, 16.72, F - .015)],
           [(0, 1, .9), (1, 2, .9), (2, 3, 1.0), (3, 4, 1.0), (4, 5, 1.4), (5, 6, 1.0), (5, 7, 1.2), (4, 8, 1.2), (5, 8, 1.2), (8, 9, .9), (7, 10, 1.0), (5, 10, 1.2), (10, 11, .9), (11, 12, 1.0), (12, 13, .9), (13, 14, .9), (14, 15, .9), (15, 16, .8)])
    ys = (-1.5, 0, 1.6, 4.96, 10.96, 16.1, 17.8)                             # 区域一间接一间，在墙的正中交界，走过门洞时不断档
    for n, k, y0, y1 in zip(('门廊', '玄关', '走廊', '客餐厅', '我的房间', '阳台'), ('porch', 'genkan', 'hall', 'ldk', 'bed', 'balcony'), ys, ys[1:]):
        S.area(n, X[k][0], y0, X[k][1], y1)
    S.area('厨房', -3.4, 5.02, -1.0, 8.32)
    S.sound('indoor', .1, 8.0, 1.4, 10); S.sound('street', 0, 17.6, 1.4, 6)
    L = S.lamp
    L('porch', 0, -.75, 2.10, '#FFE0B4', 3.0); L('genkan', 0, .85, CH - .25, '#FFE7C2', 2.8); L('hall', 0, 3.35, CH - .25, '#FFE7C2', 3.4)
    L('kitchen', -2.1, 7.05, CH - .35, '#FFF1DA', 4.6); L('living', 2.1, 7.3, CH - .30, '#FFF1DA', 6.2)
    L('dining', -2.35, 9.85, CH - 1.18, '#FFD59A', 3.8); L('floor', 3.24, 9.72, F + 1.36, '#FFCF8E', 3.0)
    L('ceiling', -.05, 13.55, CH - .30, '#FFF3DF', 5.6); L('desk', *S.desk_lamp, '#FFD79A', 3.6)
    L('bed', -1.20, 15.28, F + 1.10, '#FFC98A', 2.6); L('string', -2.2, 15.0, 1.95, '#FFD9A0', 1.9)
    m = dict(floor='floor', desk='desk', bed='bed', string='string')
    for q in S.lay['lamps']:                                   # 多给一个字段：这盏灯对应哪个发光材质
        q['mat'] = 'M_lamp_' + m.get(q['id'], 'ceiling')


_make = make


def make(wins):
    S = _make(wins)
    layout(S)
    return S
