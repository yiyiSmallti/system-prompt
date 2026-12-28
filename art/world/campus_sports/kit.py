# -*- coding: utf-8 -*-
"""建模工具：只收集面片的网格篮子。坐标一律 Blender 世界（x 东、y 北、z 上，米），右手系，面的正面按逆时针。

皮肤写法：'p:navy' 调色板；'s:stone' build.png 横向饰条；'k:chain' cut.png 横向循环条；
'c:prop/menu' 某张图集里的一格；'g:white' 地面调色板；'M_grass' 直接用材质，按米平铺。"""
import math
import random
from contextlib import contextmanager
from math import sin, cos, pi, hypot, radians, sqrt, floor, ceil
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
import atlas as A

SHEET_MAT = dict(prop='M_prop', sign='M_sign', window='M_window', cut='M_cut', court='M_court')
TILE_M = dict(M_grass=4.0, M_pave=4.0, M_track=2.0, M_water=3.0, M_glass=2.0, M_lamp=1.0)


def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def mulv(a, k): return (a[0] * k, a[1] * k, a[2] * k)
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def unit(a):
    l = sqrt(dot(a, a)) or 1.0
    return (a[0] / l, a[1] / l, a[2] / l)


def lerp(a, b, t): return tuple(x + (y - x) * t for x, y in zip(a, b))


def newell(P):
    x = y = z = 0.0
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]
        x += (a[1] - b[1]) * (a[2] + b[2]); y += (a[2] - b[2]) * (a[0] + b[0]); z += (a[0] - b[0]) * (a[1] + b[1])
    return unit((x, y, z))


# ---------- 平面图形 ----------
def rect(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def arc(cx, cy, r, a0, a1, n):
    return [(cx + r * cos(radians(a0 + (a1 - a0) * i / n)), cy + r * sin(radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def circle(cx, cy, r, n=24): return arc(cx, cy, r, 0, 360, n)[:-1]


def stadium(cx, cy, r, h, n=36):
    """跑道形：直道沿 y，半长 h，两头半圆。逆时针。"""
    return arc(cx, cy + h, r, 0, 180, n) + arc(cx, cy - h, r, 180, 360, n)


def rrect(x0, y0, x1, y1, r, n=5):
    return arc(x1 - r, y0 + r, r, -90, 0, n) + arc(x1 - r, y1 - r, r, 0, 90, n) + arc(x0 + r, y1 - r, r, 90, 180, n) + arc(x0 + r, y0 + r, r, 180, 270, n)


def fillet(x, y, sx, sy, r, n=6):
    """路口的圆角补片：拐角点在 (x,y)，草地在 (sx,sy) 那一侧。"""
    c = (x + sx * r, y + sy * r)
    a0 = math.degrees(math.atan2(-sy, 0)); a1 = math.degrees(math.atan2(0, -sx))
    d = (a1 - a0 + 180) % 360 - 180
    return [(x, y)] + arc(c[0], c[1], r, a0, a0 + d, n)


def ribbon(pts, w, closed=False):
    """折线加宽成条，返回 (外圈, 内圈) 或一个闭合多边形。"""
    n, L, R = len(pts), [], []
    for i in range(n):
        a = pts[i - 1] if (i or closed) else pts[i]
        b = pts[(i + 1) % n] if (i < n - 1 or closed) else pts[i]
        p = pts[i]
        d0 = (p[0] - a[0], p[1] - a[1]); d1 = (b[0] - p[0], b[1] - p[1])
        l0, l1 = hypot(*d0) or 0, hypot(*d1) or 0
        if not l0: d0, l0 = d1, l1
        if not l1: d1, l1 = d0, l0
        n0 = (-d0[1] / l0, d0[0] / l0); n1 = (-d1[1] / l1, d1[0] / l1)
        m = (n0[0] + n1[0], n0[1] + n1[1]); ml = hypot(*m) or 1; m = (m[0] / ml, m[1] / ml)
        k = min(2.5, 1 / max(.2, m[0] * n0[0] + m[1] * n0[1])) * w / 2
        L.append((p[0] + m[0] * k, p[1] + m[1] * k)); R.append((p[0] - m[0] * k, p[1] - m[1] * k))
    return (L, R) if closed else R + L[::-1]


def area(L): return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(L, L[1:] + L[:1])) / 2


def inside(px, py, loops):
    """奇偶规则，numpy 数组版。"""
    r = np.zeros(px.shape, bool)
    for L in loops:
        for (x0, y0), (x1, y1) in zip(L, L[1:] + L[:1]):
            if y0 == y1:
                continue
            c = ((y0 > py) != (y1 > py)) & (px < (x1 - x0) * (py - y0) / (y1 - y0) + x0)
            r ^= c
    return r


def cdt(loops, edges=(), eps=1e-5):
    """约束三角化。返回 顶点数组, 三角索引数组（逆时针）。loops 为闭合折线，edges 为开放折线。"""
    V, E = [], []
    for L in loops:
        b = len(V); V += [Vector(p) for p in L]; E += [(b + i, b + (i + 1) % len(L)) for i in range(len(L))]
    for L in edges:
        b = len(V); V += [Vector(p) for p in L]; E += [(b + i, b + i + 1) for i in range(len(L) - 1)]
    r = delaunay_2d_cdt(V, E, [], 0, eps)
    P = np.array([(v.x, v.y) for v in r[0]], float)
    T = np.array([f for f in r[2] if len(f) == 3], int)
    a = P[T]
    s = (a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 2, 0] - a[:, 0, 0]) * (a[:, 1, 1] - a[:, 0, 1])
    T[s < 0] = T[s < 0][:, ::-1]
    return P, T[np.abs(s) > 2e-7]


def fill(loops, edges=()):
    """带洞平面区域 -> 二维三角形列表。"""
    P, T = cdt(loops, edges)
    c = P[T].mean(1)
    return [[tuple(P[i]) for i in t] for t in T[inside(c[:, 0], c[:, 1], loops)]]


# ---------- 变换 ----------
ID = (1., 0., 0., 0., 1., 0., 0., 0., 1., 0., 0., 0.)


def compose(M, N):
    a, b, c, d, e, f, g, h, i, x, y, z = M
    A_, B, C, D, E, F, G, H, I, X, Y, Z = N
    return (a * A_ + b * D + c * G, a * B + b * E + c * H, a * C + b * F + c * I,
            d * A_ + e * D + f * G, d * B + e * E + f * H, d * C + e * F + f * I,
            g * A_ + h * D + i * G, g * B + h * E + i * H, g * C + h * F + i * I,
            a * X + b * Y + c * Z + x, d * X + e * Y + f * Z + y, g * X + h * Y + i * Z + z)


def xform(x=0, y=0, z=0, yaw=0, tilt=0, roll=0, k=1):
    """平移 · 绕 z 转 yaw（逆时针，度）· 绕 x 转 tilt · 绕 y 转 roll · 等比缩放。"""
    cy, sy, cx, sx, cr, sr = cos(radians(yaw)), sin(radians(yaw)), cos(radians(tilt)), sin(radians(tilt)), cos(radians(roll)), sin(radians(roll))
    Z = (cy, -sy, 0, sy, cy, 0, 0, 0, 1, x, y, z)
    X = (1, 0, 0, 0, cx, -sx, 0, sx, cx, 0, 0, 0)
    Y = (cr * k, 0, sr * k, 0, k, 0, -sr * k, 0, cr * k, 0, 0, 0)
    return compose(compose(Z, X), Y)


class Kit:
    def __init__(s):
        s.co, s.uv, s.sw = [], [], []
        s.fn, s.fm, s.fs, s.fb, s.fr = [], [], [], [], []
        s.M, s._sg, s.mul = ID, 0, 1.
        s.rnd = random.Random(1); s.win = []                         # win 记下每扇窗的位置和随机数，远景照抄，夜里亮的是同一批

    # ----- 状态 -----
    @contextmanager
    def at(s, *a, **k):
        old = s.M
        s.M = compose(old, xform(*a, **k))
        yield s
        s.M = old

    def sg(s):
        s._sg += 1
        return s._sg

    def w(s, p):
        a, b, c, d, e, f, g, h, i, x, y, z = s.M
        return (a * p[0] + b * p[1] + c * p[2] + x, d * p[0] + e * p[1] + f * p[2] + y, g * p[0] + h * p[1] + i * p[2] + z)

    def tris(s): return sum(n - 2 for n in s.fn)

    # ----- 面 -----
    def face(s, P, UV, mat, sg=0, sw=0., b=0.):
        a, b_, c, d, e, f, g, h, i, x, y, z = s.M
        for px, py, pz in P:
            s.co.append((a * px + b_ * py + c * pz + x, d * px + e * py + f * pz + y, g * px + h * py + i * pz + z))
        s.uv.extend(UV)
        s.sw.extend(sw if isinstance(sw, (list, tuple)) else [sw] * len(P))
        s.fn.append(len(P)); s.fm.append(mat); s.fs.append(sg); s.fb.append(b); s.fr.append(s.mul)

    def poly(s, P, skin, sg=0, sw=0., b=0., zr=None, vo=None, uo=0., ud=None, uvm=None):
        """一个平面多边形，按皮肤算 UV。uvm：以米为单位的显式 UV（给饰条用）。"""
        k = skin[0] if skin[1] == ':' else ''
        n = skin[2:]
        if k == 'p':
            u, v0, v1 = A.PAL[n]
            if zr:
                d = (v1 - v0) / max(zr[1] - zr[0], 1e-6)
                uv = [(u, v0 + (min(max(p[2], zr[0]), zr[1]) - zr[0]) * d) for p in P]
            else:
                uv = [(u, v0 + (v1 - v0) * .7)] * len(P)
            s.face(P, uv, 'M_prop', sg, sw, b)
        elif k in 'sk' and k:
            s._strip(P, A.STRIP[n] if k == 's' else A.CSTRIP[n], 'M_build' if k == 's' else 'M_cut', sg, sw, b, uo, vo, ud, uvm)
        elif k == 'g':
            u0, v0, u1, v1 = A.uv('court', n, 6)
            s.face(P, [((u0 + u1) / 2, (v0 + v1) / 2)] * len(P), 'M_court', sg, sw, b)
        elif k == 'c':
            sh, nm = n.split('/')
            u0, v0, u1, v1 = A.uv(sh, nm)
            if len(P) == 4 and uvm is None:
                uv = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
            else:                                                       # uvm 为 0–1 的格内坐标
                uv = [(u0 + (u1 - u0) * q[0], v0 + (v1 - v0) * q[1]) for q in uvm]
            s.face(P, uv, SHEET_MAT[sh], sg, sw, b)
        else:
            m = TILE_M[skin]
            nn = newell(P)
            if abs(nn[2]) > .6: uv = [(p[0] / m, p[1] / m) for p in map(s.w, P)]
            else:
                l = hypot(nn[0], nn[1]); q = (-nn[1] / l, nn[0] / l, 0)
                uv = [(dot(p, q) / m, p[2] / m) for p in P]
            s.face(P, uv, skin, sg, sw, b)

    def _strip(s, P, st, mat, sg, sw, b, uo, vo, ud, uvm):
        sw = list(sw) if isinstance(sw, (list, tuple)) else [sw] * len(P)
        if uvm:
            us, vs = [q[0] + uo for q in uvm], [q[1] for q in uvm]
        else:
            n = newell(P)
            if ud is None:
                if abs(n[2]) > .72: ud = (1., 0., 0.)
                else:
                    l = hypot(n[0], n[1]); ud = (-n[1] / l, n[0] / l, 0.)
            vd = cross(n, ud)
            us, vs = [dot(p, ud) + uo for p in P], [dot(p, vd) for p in P]
        if vo == 'min': vo = min(vs)
        h, W, v0, dv = st['h'], st['w'], st['v0'], st['v1'] - st['v0']
        vs = [(v - (vo or 0.)) / h for v in vs]
        lo, hi = floor(min(vs) + 1e-4), max(ceil(max(vs) - 1e-4), floor(min(vs) + 1e-4) + 1)
        Q = [(p[0], p[1], p[2], u, v, w) for p, u, v, w in zip(P, us, vs, sw)]
        for r in range(lo, hi):
            C = Q if hi - lo == 1 else clip(clip(Q, r, 1), r + 1, -1)
            if len(C) < 3:
                continue
            s.face([c[:3] for c in C], [(c[3] / W, v0 + dv * min(1., max(0., c[4] - r))) for c in C], mat, sg, [c[5] for c in C], b)

    # ----- 基本体 -----
    def box(s, x0, y0, z0, x1, y1, z1, skin, bev=0., skip='', top=None, b=0., sw=0., vo=None, zr=None):
        """轴对齐盒子。bev 倒角；skip 去掉的面（t b n s e w）；skip 有 b 时竖边倒角直通到底。"""
        if x1 < x0: x0, x1 = x1, x0
        if y1 < y0: y0, y1 = y1, y0
        if z1 < z0: z0, z1 = z1, z0
        zr = zr or (z0, z1); T = top or skin
        f = lambda P, sk=skin: s.poly(P, sk, 0, sw, b, zr, vo)
        c = min(bev, (x1 - x0) * .45, (y1 - y0) * .45, (z1 - z0) * .45)
        if c <= 0:
            if 's' not in skip: f([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)])
            if 'e' not in skip: f([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)])
            if 'n' not in skip: f([(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)])
            if 'w' not in skip: f([(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)])
            if 't' not in skip: f([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], T)
            if 'b' not in skip: f([(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)])
            return
        nb, nt = 'b' in skip, 't' in skip
        zb, zt = z0 if nb else z0 + c, z1 if nt else z1 - c
        S, E, N, W = 's' not in skip, 'e' not in skip, 'n' not in skip, 'w' not in skip
        X0, X1, Y0, Y1 = x0 + c * W, x1 - c * E, y0 + c * S, y1 - c * N      # 省掉的那面不留倒角，免得贴墙处露缝
        if S: f([(X0, y0, zb), (X1, y0, zb), (X1, y0, zt), (X0, y0, zt)])
        if E: f([(x1, Y0, zb), (x1, Y1, zb), (x1, Y1, zt), (x1, Y0, zt)])
        if N: f([(X1, y1, zb), (X0, y1, zb), (X0, y1, zt), (X1, y1, zt)])
        if W: f([(x0, Y1, zb), (x0, Y0, zb), (x0, Y0, zt), (x0, Y1, zt)])
        if S and E: f([(X1, y0, zb), (x1, Y0, zb), (x1, Y0, zt), (X1, y0, zt)])
        if N and E: f([(x1, Y1, zb), (X1, y1, zb), (X1, y1, zt), (x1, Y1, zt)])
        if N and W: f([(X0, y1, zb), (x0, Y1, zb), (x0, Y1, zt), (X0, y1, zt)])
        if S and W: f([(x0, Y0, zb), (X0, y0, zb), (X0, y0, zt), (x0, Y0, zt)])
        if not nt:
            f([(X0, Y0, z1), (X1, Y0, z1), (X1, Y1, z1), (X0, Y1, z1)], T)
            if S: f([(X0, y0, zt), (X1, y0, zt), (X1, Y0, z1), (X0, Y0, z1)])
            if E: f([(x1, Y0, zt), (x1, Y1, zt), (X1, Y1, z1), (X1, Y0, z1)])
            if N: f([(X1, y1, zt), (X0, y1, zt), (X0, Y1, z1), (X1, Y1, z1)])
            if W: f([(x0, Y1, zt), (x0, Y0, zt), (X0, Y0, z1), (X0, Y1, z1)])
            if S and E: f([(X1, y0, zt), (x1, Y0, zt), (X1, Y0, z1)])
            if N and E: f([(x1, Y1, zt), (X1, y1, zt), (X1, Y1, z1)])
            if N and W: f([(X0, y1, zt), (x0, Y1, zt), (X0, Y1, z1)])
            if S and W: f([(x0, Y0, zt), (X0, y0, zt), (X0, Y0, z1)])
        if not nb:
            f([(X0, Y1, z0), (X1, Y1, z0), (X1, Y0, z0), (X0, Y0, z0)])
            if S: f([(X0, Y0, z0), (X1, Y0, z0), (X1, y0, zb), (X0, y0, zb)])
            if E: f([(X1, Y0, z0), (X1, Y1, z0), (x1, Y1, zb), (x1, Y0, zb)])
            if N: f([(X1, Y1, z0), (X0, Y1, z0), (X0, y1, zb), (X1, y1, zb)])
            if W: f([(X0, Y1, z0), (X0, Y0, z0), (x0, Y0, zb), (x0, Y1, zb)])
            if S and E: f([(X1, y0, zb), (X1, Y0, z0), (x1, Y0, zb)])
            if N and E: f([(x1, Y1, zb), (X1, Y1, z0), (X1, y1, zb)])
            if N and W: f([(X0, y1, zb), (X0, Y1, z0), (x0, Y1, zb)])
            if S and W: f([(x0, Y0, zb), (X0, Y0, z0), (X0, y0, zb)])

    def cbox(s, x, y, z, w, d, h, skin, bev=0., skip='', **k):
        """中心落地的盒子：x,y 中心，z 底。"""
        s.box(x - w / 2, y - d / 2, z, x + w / 2, y + d / 2, z + h, skin, bev, skip, **k)

    def beam(s, p0, p1, w, h, skin, caps=True, up=(0, 0, 1), skip=''):
        """任意两点间的方料，w 横宽 h 竖高。"""
        d = unit(sub(p1, p0))
        r = cross(d, up)
        r = unit(r) if dot(r, r) > 1e-9 else (1., 0., 0.)
        u = cross(r, d)
        c = lambda p, a, b: add(p, add(mulv(r, a * w / 2), mulv(u, b * h / 2)))
        A0, B0, C0, D0 = c(p0, -1, -1), c(p0, 1, -1), c(p0, 1, 1), c(p0, -1, 1)
        A1, B1, C1, D1 = c(p1, -1, -1), c(p1, 1, -1), c(p1, 1, 1), c(p1, -1, 1)
        z = [q[2] for q in (A0, B0, C0, D0, A1, B1, C1, D1)]; zr = (min(z), max(z))
        L = sqrt(dot(sub(p1, p0), sub(p1, p0)))
        for q, t, a, b, uvh in (('b', 0, (A0, A1), (B1, B0), w), ('r', 0, (B0, B1), (C1, C0), h), ('t', 0, (C0, C1), (D1, D0), w), ('l', 0, (D0, D1), (A1, A0), h)):
            if q in skip: continue
            P = [a[0], b[1], b[0], a[1]]
            P = [a[0], a[1], b[0], b[1]]
            s.poly(P, skin, zr=zr, uvm=[(0, 0), (L, 0), (L, uvh), (0, uvh)] if skin[0] == 's' and skin[1] == ':' else None)
        if caps:
            s.poly([A0, B0, C0, D0], skin, zr=zr, vo='min'); s.poly([B1, A1, D1, C1], skin, zr=zr, vo='min')

    def cyl(s, p0, p1, r0, r1=None, n=8, skin='p:white', caps='1', smooth=True, a0=0., sw=0., b=0., zr=None):
        """圆柱 / 圆台 / 圆锥。caps：'0' 底盖 '1' 顶盖。"""
        r1 = r0 if r1 is None else r1
        ax = unit(sub(p1, p0))
        X = (1., 0., 0.) if abs(ax[2]) > .999 else unit(cross((0., 0., 1.), ax))
        Y = cross(ax, X)
        ang = [2 * pi * i / n + radians(a0) for i in range(n)]
        dr = [add(mulv(X, cos(t)), mulv(Y, sin(t))) for t in ang]
        R0 = [add(p0, mulv(d, r0)) for d in dr]; R1 = [add(p1, mulv(d, r1)) for d in dr]
        z = [q[2] for q in R0 + R1]; zr = zr or (min(z), max(z))
        g = s.sg() if smooth else 0
        L = sqrt(dot(sub(p1, p0), sub(p1, p0)))
        sw0, sw1 = sw if isinstance(sw, tuple) else (sw, sw)
        strip = skin[1] == ':' and skin[0] in 'sk'
        for i in range(n):
            j = (i + 1) % n
            uu = (i * 2 * pi * max(r0, r1) / n, (i + 1) * 2 * pi * max(r0, r1) / n)
            if r1 <= 1e-6:
                s.poly([R0[i], R0[j], p1], skin, g, [sw0, sw0, sw1], b, zr, uvm=[(uu[0], 0), (uu[1], 0), (uu[0], L)] if strip else None)
            elif r0 <= 1e-6:
                s.poly([p0, R1[j], R1[i]], skin, g, [sw0, sw1, sw1], b, zr, uvm=[(uu[0], 0), (uu[1], L), (uu[0], L)] if strip else None)
            else:
                s.poly([R0[i], R0[j], R1[j], R1[i]], skin, g, [sw0, sw0, sw1, sw1], b, zr, uvm=[(uu[0], 0), (uu[1], 0), (uu[1], L), (uu[0], L)] if strip else None)
        if '1' in caps and r1 > 1e-6: s.poly(R1, skin, 0, sw1, b, zr, vo='min')
        if '0' in caps and r0 > 1e-6: s.poly(R0[::-1], skin, 0, sw0, b, zr, vo='min')

    def tube(s, P, r, n, skin, closed=False, caps=True, sw=None):
        """沿折线的圆管。"""
        m, g = len(P), s.sg()
        rings, X = [], None
        for i in range(m):
            a = P[i - 1] if (i or closed) else P[i]; b = P[(i + 1) % m] if (i < m - 1 or closed) else P[i]
            t = unit(sub(b, a))
            if X is None: X = unit(cross((0., 0., 1.), t)) if abs(t[2]) < .95 else (1., 0., 0.)
            X = unit(sub(X, mulv(t, dot(X, t)))); Y = cross(t, X)
            k = 1.
            if 0 < i < m - 1 or closed:
                k = 1 / max(.5, dot(unit(sub(P[i], a)), t))
            rings.append([add(P[i], add(mulv(X, r * k * cos(2 * pi * q / n)), mulv(Y, r * k * sin(2 * pi * q / n)))) for q in range(n)])
        z = [q[2] for R in rings for q in R]; zr = (min(z), max(z))
        for i in range(m if closed else m - 1):
            A0, B0 = rings[i], rings[(i + 1) % m]
            w0, w1 = (sw[i], sw[(i + 1) % m]) if sw else (0., 0.)
            for q in range(n):
                k = (q + 1) % n
                s.poly([A0[q], A0[k], B0[k], B0[q]], skin, g, [w0, w0, w1, w1], zr=zr)
        if caps and not closed:
            s.poly(rings[0][::-1], skin, zr=zr); s.poly(rings[-1], skin, zr=zr)

    def lathe(s, prof, n, skin, x=0, y=0, z=0, smooth=True, sw=0.):
        """绕竖轴旋转的轮廓 [(半径, 高)]，从下到上。"""
        g = s.sg() if smooth else 0
        zr = (z + min(p[1] for p in prof), z + max(p[1] for p in prof))
        c = [(cos(2 * pi * i / n), sin(2 * pi * i / n)) for i in range(n)]
        for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
            for i in range(n):
                a, b = c[i], c[(i + 1) % n]
                P = [(x + r0 * a[0], y + r0 * a[1], z + z0)] if r0 < 1e-6 else [(x + r0 * a[0], y + r0 * a[1], z + z0), (x + r0 * b[0], y + r0 * b[1], z + z0)]
                P += [(x, y, z + z1)] if r1 < 1e-6 else [(x + r1 * b[0], y + r1 * b[1], z + z1), (x + r1 * a[0], y + r1 * a[1], z + z1)]
                if len(P) > 2: s.poly(P, skin, g, sw, zr=zr)

    def ball(s, x, y, z, r, skin, n=8, m=5, sz=1.):
        s.lathe([(r * sin(pi * i / m), r * sz * (1 - cos(pi * i / m)) - r * sz) for i in range(m + 1)], n, skin, x, y, z)

    def prism(s, L, z0, z1, skin, top=None, bev=0., bot=False, sg=0):
        """平面多边形竖直挤出，可带顶边倒角。L 逆时针。"""
        if area(L) < 0: L = L[::-1]
        zr, n = (z0, z1), len(L)
        ztop = z1 - bev
        for a, b in zip(L, L[1:] + L[:1]):
            s.poly([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], ztop), (a[0], a[1], ztop)], skin, sg, zr=zr, vo=z0)
        T = L
        if bev:
            T = ribbon(L, 2 * bev, True)[0]
            for i in range(n):
                j = (i + 1) % n
                s.poly([(L[i][0], L[i][1], ztop), (L[j][0], L[j][1], ztop), (T[j][0], T[j][1], z1), (T[i][0], T[i][1], z1)], skin, zr=zr, vo='min')
        if top != '':
            if n <= 4: s.poly([(p[0], p[1], z1) for p in T], top or skin, zr=zr)
            else:
                for t in fill([T]): s.poly([(p[0], p[1], z1) for p in t], top or skin, zr=zr)
        if bot:
            for t in fill([L]): s.poly([(p[0], p[1], z0) for p in t[::-1]], skin, zr=zr)

    def slab(s, prof, x0, x1, skin, caps=True, cap=None, sg=0, zr=None, skip=()):
        """截面 [(y,z)]（从 +x 看过去逆时针）沿局部 x 挤出。"""
        if area(prof) < 0: prof = prof[::-1]
        zr = zr or (min(p[1] for p in prof), max(p[1] for p in prof))
        n = len(prof)
        for i in range(n):
            if i in skip: continue
            a, b = prof[i], prof[(i + 1) % n]
            s.poly([(x0, a[0], a[1]), (x0, b[0], b[1]), (x1, b[0], b[1]), (x1, a[0], a[1])], skin, sg, zr=zr, vo='min')
        if caps:
            for t in ([prof] if n <= 4 else fill([prof])):
                s.poly([(x1, q[0], q[1]) for q in t], cap or skin, zr=zr); s.poly([(x0, q[0], q[1]) for q in t[::-1]], cap or skin, zr=zr)

    def sweep(s, prof, path, skin, closed=False, caps=True, sg=0, vo='min', zr=None):
        """截面 [(右偏移, 高)]（从后往前看逆时针）沿平面折线 [(x,y) 或 (x,y,z)] 扫掠，拐角斜接。prof 首尾相同则为闭合截面。"""
        P = [(p[0], p[1], p[2] if len(p) > 2 else 0.) for p in path]
        n, F = len(P), []
        for i in range(n):
            a = P[i - 1] if (i or closed) else None; b = P[(i + 1) % n] if (i < n - 1 or closed) else None
            d0 = unit((P[i][0] - a[0], P[i][1] - a[1], 0)) if a else None
            d1 = unit((b[0] - P[i][0], b[1] - P[i][1], 0)) if b else None
            d0, d1 = d0 or d1, d1 or d0
            n0, n1 = (d0[1], -d0[0]), (d1[1], -d1[0])
            m = unit((n0[0] + n1[0], n0[1] + n1[1], 0)); k = min(2.6, 1 / max(.25, m[0] * n0[0] + m[1] * n0[1]))
            F.append([(P[i][0] + m[0] * k * o, P[i][1] + m[1] * k * o, P[i][2] + z) for o, z in prof])
        if zr is None: zr = (min(z for _, z in prof) + min(p[2] for p in P), max(z for _, z in prof) + max(p[2] for p in P))
        acc = [0.]
        for i in range(n): acc.append(acc[-1] + hypot(P[(i + 1) % n][0] - P[i][0], P[(i + 1) % n][1] - P[i][1]))
        strip = skin[1] == ':' and skin[0] == 's'
        for i in range(n if closed else n - 1):
            G, H = F[i], F[(i + 1) % n]
            for j in range(len(prof) - 1):
                w = hypot(prof[j + 1][0] - prof[j][0], prof[j + 1][1] - prof[j][1])
                if w < 1e-6: continue
                s.poly([G[j], H[j], H[j + 1], G[j + 1]], skin, sg, zr=zr, uvm=[(acc[i], 0), (acc[i + 1], 0), (acc[i + 1], w), (acc[i], w)] if strip else None)
        if caps and not closed and prof[0] == prof[-1]:
            for t in fill([[p for p in prof[:-1]]]):
                m = lambda Q, R: [tuple(Q[0][q] + 0 for q in range(3)) for _ in R]
                for G, rev, base in ((F[0], False, 0), (F[-1], True, -1)):
                    pts = [s._onprof(prof, G, q) for q in t]
                    s.poly(pts[::-1] if rev else pts, skin, zr=zr, vo='min')

    @staticmethod
    def _onprof(prof, G, q):
        i = min(range(len(prof)), key=lambda k: (prof[k][0] - q[0]) ** 2 + (prof[k][1] - q[1]) ** 2)
        return G[i]

    # ----- 建筑件：局部坐标 x 沿墙（从外面看向右），-y 朝外，z 上 -----
    def wall(s, x0, x1, z0, z1, skin, holes=(), y=0., rev=0., revskin=None, cuts=(), zcuts=(), vo=None, door=()):
        """带洞的墙面；rev>0 时洞口带内缩侧壁。door 里的洞口落地，不要底面（地板已经铺到）。"""
        xs = sorted({x0, x1, *[c for c in cuts if x0 < c < x1], *[h[0] for h in holes], *[h[1] for h in holes]})
        zs = sorted({z0, z1, *[c for c in zcuts if z0 < c < z1], *[h[2] for h in holes], *[h[3] for h in holes]})
        for a, b in zip(xs, xs[1:]):
            for c, d in zip(zs, zs[1:]):
                if b - a < 1e-6 or d - c < 1e-6: continue
                if any(h[0] - 1e-6 <= a and b <= h[1] + 1e-6 and h[2] - 1e-6 <= c and d <= h[3] + 1e-6 for h in holes): continue
                s.poly([(a, y, c), (b, y, c), (b, y, d), (a, y, d)], skin, zr=(z0, z1), vo=vo)
        if rev:
            r = revskin or skin
            for a, b, c, d in holes:
                s.poly([(a, y, c), (a, y, d), (a, y + rev, d), (a, y + rev, c)][::-1], r, vo='min')
                s.poly([(b, y, c), (b, y + rev, c), (b, y + rev, d), (b, y, d)][::-1], r, vo='min')
                s.poly([(a, y, d), (b, y, d), (b, y + rev, d), (a, y + rev, d)][::-1], r, vo='min')
                if (a, b, c, d) not in door: s.poly([(a, y, c), (a, y + rev, c), (b, y + rev, c), (b, y, c)][::-1], r, vo='min')

    thru = False                                                     # 大玻璃房子设成 True：隔着玻璃看得到窗棂背面

    def bar(s, x0, z0, x1, z1, y, d, skin, zr=None):
        """贴在窗上的窗棂：正面加两侧（按长向）。y 正面位置，d 厚。"""
        zr = zr or (z0, z1)
        if s.thru: s.poly([(x1, y + d, z0), (x0, y + d, z0), (x0, y + d, z1), (x1, y + d, z1)], skin, zr=zr)
        s.poly([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], skin, zr=zr)
        if x1 - x0 < z1 - z0:
            s.poly([(x0, y + d, z0), (x0, y, z0), (x0, y, z1), (x0, y + d, z1)], skin, zr=zr); s.poly([(x1, y, z0), (x1, y + d, z0), (x1, y + d, z1), (x1, y, z1)], skin, zr=zr)
        else:
            s.poly([(x0, y, z1), (x1, y, z1), (x1, y + d, z1), (x0, y + d, z1)], skin, zr=zr); s.poly([(x0, y + d, z0), (x1, y + d, z0), (x1, y, z0), (x0, y, z0)], skin, zr=zr)

    def window(s, x0, z0, x1, z1, cell, nx=2, ny=2, y=.14, fr=.07, fd=.07, mu=.045, skin='p:white', sill='p:white', b=None, xs=None, zs=None, glass=None, over=.06):
        """窗：外框、窗棂、玻璃、窗台。洞口由 wall() 开，y 是窗框正面的内缩量。"""
        b = s.rnd.random() if b is None else b; s.win.append((*s.w(((x0 + x1) / 2, y, (z0 + z1) / 2)), b))
        zr = (z0, z1)
        s.bar(x0, z0, x0 + fr, z1, y, fd, skin, zr); s.bar(x1 - fr, z0, x1, z1, y, fd, skin, zr)
        s.bar(x0 + fr, z0, x1 - fr, z0 + fr, y, fd, skin, zr); s.bar(x0 + fr, z1 - fr, x1 - fr, z1, y, fd, skin, zr)
        a0, a1, c0, c1 = x0 + fr, x1 - fr, z0 + fr, z1 - fr
        for q in (xs if xs is not None else [a0 + (a1 - a0) * i / nx for i in range(1, nx)]): s.bar(q - mu / 2, c0, q + mu / 2, c1, y + .015, fd - .015, skin, zr)
        for q in (zs if zs is not None else [c0 + (c1 - c0) * i / ny for i in range(1, ny)]): s.bar(a0, q - mu / 2, a1, q + mu / 2, y + .02, fd - .02, skin, zr)
        yp = y + fd - .004
        s.poly([(a0, yp, c0), (a1, yp, c0), (a1, yp, c1), (a0, yp, c1)], glass or 'c:window/' + cell, b=b)
        if sill: s.box(x0 - over, -.07, z0 - .07, x1 + over, y + .02, z0 + .006, sill, .015, 'n')

    def text(s, t, x, z, h, d, skin, y=0., gap=1.06, front=None):
        """立体字，墙面局部坐标，(x,z) 为整串中心，h 字高，d 厚。"""
        for loops, dx in glyphs(t):
            L = [[((p[0] + dx * gap) * h + x, p[1] * h + z) for p in l] for l in loops]
            for tri in fill(L): s.poly([(p[0], y - d, p[1]) for p in tri], front or skin, zr=(z - h / 2, z + h / 2))
            for l in L:
                for a, b in zip(l, l[1:] + l[:1]):
                    s.poly([(a[0], y, a[1]), (b[0], y, b[1]), (b[0], y - d, b[1]), (a[0], y - d, a[1])], skin, zr=(z - h / 2, z + h / 2))

    # ----- 平面贴件 -----
    def sign(s, x0, z0, x1, z1, cell, y=0., d=.03, edge='p:white', b=None, back=False, frame=0., fskin='p:woodd'):
        """牌子：有厚度的薄板，正面贴图。墙面局部坐标，背面贴墙（y 为贴墙位置）。"""
        b = s.rnd.random() if b is None else b
        s.poly([(x0, y - d, z0), (x1, y - d, z0), (x1, y - d, z1), (x0, y - d, z1)], 'c:' + cell, b=b)
        if d: s.box(x0, y - d, z0, x1, y, z1, edge, 0, 's' + ('' if back else 'n'))
        if frame:
            f, q = frame, y - d - .015
            for r in ((x0 - f, z0 - f, x1 + f, z0), (x0 - f, z1, x1 + f, z1 + f), (x0 - f, z0, x0, z1), (x1, z0, x1 + f, z1)): s.box(r[0], q, r[1], r[2], y, r[3], fskin, 0, '' if back else 'n')

    def sheet(s, P, skin, gap=.012, sw=0., uvm=None, b=0., rim=None):
        """双面薄片（铁丝网、球网、布）：两层背对背，隔开一点，不共面。不透明的布四边收口；rim 只列要收口的边号。"""
        n = mulv(newell(P), gap / 2); k = len(P)
        if rim is None: rim = () if skin[0] == 'k' or skin.startswith('c:cut') else range(k)
        w = list(sw) if isinstance(sw, (list, tuple)) else [sw] * k; uv = uvm or ([(0, 0), (1, 0), (1, 1), (0, 1)] if skin[0] == 'c' and k == 4 else None)
        for i in rim:
            j = (i + 1) % k; s.poly([sub(P[i], n), sub(P[j], n), add(P[j], n), add(P[i], n)], skin, sw=[w[i], w[j], w[j], w[i]], uvm=[uv[i], uv[j], uv[j], uv[i]] if uv else None, b=b)
        s.poly([add(p, n) for p in P], skin, sw=sw, uvm=uvm, b=b)
        rs = lambda q: list(q)[::-1] if isinstance(q, (list, tuple)) else q
        s.poly([sub(p, n) for p in P][::-1], skin, sw=rs(sw), uvm=rs(uvm) if uvm else ([(0, 0), (1, 0), (1, 1), (0, 1)][::-1] if skin[0] == 'c' else None), b=b)

    def card(s, x, y, z, w, h, cell, yaw=0., tilt=0., sw=(0., .6), two=True, flat=False):
        """插片植物。底边中点在 (x,y,z)。"""
        with s.at(x, y, z, yaw, tilt):
            P = [(-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, 0, h), (-w / 2, 0, h)]
            q = [sw[0], sw[0], sw[1], sw[1]]
            if two: s.sheet(P, 'c:cut/' + cell, .01, q, uvm=[(0, 0), (1, 0), (1, 1), (0, 1)])
            else: s.poly(P, 'c:cut/' + cell, sw=q)

    def bush(s, x, y, z, w, h, cell, n=3, sw=.5, yaw=None):
        a = s.rnd.uniform(0, 180) if yaw is None else yaw
        for i in range(n): s.card(x, y, z, w * s.rnd.uniform(.9, 1.1), h * s.rnd.uniform(.9, 1.1), cell, a + 180 * i / n, s.rnd.uniform(-8, 8), (0., sw))

    # ----- 常用件 -----
    def bars(s, p0, p1, n, z0, z1, r, skin, tip=0., ends=False):
        """一排细竖杆（栏杆、铁栅栏）：四棱，不封口，tip 为尖头高。"""
        zr = (z0, z1 + tip)
        d = unit((p1[0] - p0[0], p1[1] - p0[1], 0)); q = (-d[1], d[0])
        for i in range(n):
            t = i / (n - 1) if ends else (i + .5) / n
            x, y = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
            C = [(x + (d[0] * a + q[0] * b) * r, y + (d[1] * a + q[1] * b) * r) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            for k in range(4):
                a, b = C[k], C[(k + 1) % 4]
                s.poly([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], skin, zr=zr)
                if tip: s.poly([(a[0], a[1], z1), (b[0], b[1], z1), (x, y, z1 + tip)], skin, zr=zr)

    def rail(s, P, h=1.05, skin='p:white', post=1.6, r=.028, mid=2, n=6, cap=None, base=True):
        """圆管栏杆：P 为 [(x,y,z)]，按 post 间距立柱。"""
        cap = cap or skin
        for a, b in zip(P, P[1:]):
            L = hypot(b[0] - a[0], b[1] - a[1]); k = max(1, round(L / post))
            for i in range(k + (1 if b == P[-1] else 0)):
                p = lerp(a, b, i / k); s.cyl(p, (p[0], p[1], p[2] + h), r, n=n, skin=skin, caps='')
        s.tube([(p[0], p[1], p[2] + h) for p in P], r * 1.25, n, cap)
        for j in range(mid): s.tube([(p[0], p[1], p[2] + h * (j + 1) / (mid + 1)) for p in P], r * .62, 4, skin, caps=False)

    def steps(s, x0, x1, y0, z0, z1, n, run, skin, top=None, nose=.02, side=True, tskin=None):
        """台阶：从 y0 往 +y 走 n 级，z0 升到 z1。局部坐标。"""
        r = (z1 - z0) / n
        for i in range(n):
            s.box(x0, y0 + i * run - nose, z0 + (i * r if i else 0), x1, y0 + (i + 1) * run if i < n - 1 else y0 + n * run, z0 + (i + 1) * r, skin, .015, 'bn', top=tskin)


def clip(Q, lim, sg):
    """按第 5 分量（v）裁凸多边形：sg=1 保留 v>=lim，-1 保留 v<=lim。"""
    out = []
    for i in range(len(Q)):
        a, b = Q[i], Q[(i + 1) % len(Q)]
        da, db = (a[4] - lim) * sg, (b[4] - lim) * sg
        if da >= -1e-7: out.append(a)
        if (da > 1e-7 and db < -1e-7) or (da < -1e-7 and db > 1e-7): out.append(lerp(a, b, da / (da - db)))
    return out


# ---------- 立体字：字体位图描边成多边形 ----------
_glyph = {}


def glyphs(t, px=112, tol=.9):
    """返回 [(loops, 水平位移)]，单位为字高 1、整串居中。"""
    from PIL import Image, ImageDraw, ImageFont
    fo = ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', px, index=2)
    adv = [fo.getlength(c) / px for c in t]
    x, out = -sum(adv) / 2, []
    for c, w in zip(t, adv):
        if c not in _glyph:
            im = Image.new('L', (px * 2, px * 2)); ImageDraw.Draw(im).text((px, px), c, font=fo, fill=255, anchor='mm', stroke_width=1)
            _glyph[c] = [[((q[0] - px) / px, (px - q[1]) / px) for q in L] for L in trace(np.asarray(im) > 127, tol)]
        out.append((_glyph[c], x + w / 2)); x += w
    return out


def trace(m, tol):
    """二值图描边：像素边界连成环，再抽稀。"""
    m = np.pad(m, 1); E = {}
    H, W = m.shape
    for y, x in zip(*np.nonzero(m)):
        for (dy, dx), a, b in (((-1, 0), (x + 1, y), (x, y)), ((0, -1), (x, y), (x, y + 1)), ((1, 0), (x, y + 1), (x + 1, y + 1)), ((0, 1), (x + 1, y + 1), (x + 1, y))):
            if not m[y + dy, x + dx]: E.setdefault(a, []).append(b)
    loops = []
    while E:
        a = min(E); L, p, prev = [], a, None
        while True:
            L.append(p); c = E[p]
            if len(c) > 1 and prev:
                d = (p[0] - prev[0], p[1] - prev[1]); c.sort(key=lambda q: -((q[0] - p[0]) * d[1] - (q[1] - p[1]) * d[0]) * 1)
            q = c.pop(0)
            if not c: del E[p]
            prev, p = p, q
            if p == a: break
        S = [((a_[0] + b_[0]) / 2 - 1, (a_[1] + b_[1]) / 2 - 1) for a_, b_ in zip(L, L[1:] + L[:1])]
        k = max(range(len(S)), key=lambda i: (S[i][0] - S[0][0]) ** 2 + (S[i][1] - S[0][1]) ** 2)
        R = rdp(S[:k + 1], tol)[:-1] + rdp(S[k:] + [S[0]], tol)[:-1]
        if len(R) > 2 and abs(area(R)) > 6: loops.append(R)
    return loops


def rdp(P, tol):
    if len(P) < 3: return P
    a, b = P[0], P[-1]; dx, dy = b[0] - a[0], b[1] - a[1]; l = hypot(dx, dy) or 1e-9
    d = [abs((p[0] - a[0]) * dy - (p[1] - a[1]) * dx) / l for p in P]
    i = max(range(len(P)), key=lambda k: d[k])
    if d[i] <= tol: return [a, b]
    return rdp(P[:i + 1], tol)[:-1] + rdp(P[i:], tol)


# ---------- 碰撞体 ----------
class Col:
    """看不见的碰撞体：只有三角面，按对象名分组。"""

    def __init__(s):
        s.G = {'C_static': []}; s.M = ID; s.cur = 'C_static'

    @contextmanager
    def at(s, *a, **k):
        old = s.M; s.M = compose(old, xform(*a, **k)); yield s; s.M = old

    def face(s, P):
        a, b, c, d, e, f, g, h, i, x, y, z = s.M
        Q = [(a * p[0] + b * p[1] + c * p[2] + x, d * p[0] + e * p[1] + f * p[2] + y, g * p[0] + h * p[1] + i * p[2] + z) for p in P]
        for k in range(1, len(Q) - 1): s.G.setdefault(s.cur, []).append((Q[0], Q[k], Q[k + 1]))

    def box(s, x0, y0, z0, x1, y1, z1, bot=False):
        if x1 < x0: x0, x1 = x1, x0
        if y1 < y0: y0, y1 = y1, y0
        s.face([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)]); s.face([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)])
        s.face([(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)]); s.face([(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)])
        s.face([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)])
        if bot: s.face([(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)])

    def cbox(s, x, y, z, w, d, h, bot=False): s.box(x - w / 2, y - d / 2, z, x + w / 2, y + d / 2, z + h, bot)

    def prism(s, L, z0, z1, top=True):
        if area(L) < 0: L = L[::-1]
        for a, b in zip(L, L[1:] + L[:1]): s.face([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)])
        if top:
            for t in fill([L]): s.face([(p[0], p[1], z1) for p in t])

    def ramp(s, x0, x1, y0, y1, z0, z1, thick=None):
        """沿 +y 从 z0 升到 z1 的斜坡（楔形实体；thick 给出时为斜板）。"""
        lo = (lambda z: z - thick) if thick else (lambda z: min(z0, z1) - .02)
        a, b, c, d = (x0, y0, z0), (x1, y0, z0), (x1, y1, z1), (x0, y1, z1)
        A_, B, C, D = (x0, y0, lo(z0)), (x1, y0, lo(z0)), (x1, y1, lo(z1)), (x0, y1, lo(z1))
        s.face([a, b, c, d]); s.face([A_, D, C, B]); s.face([B, C, c, b]); s.face([D, A_, a, d]); s.face([A_, B, b, a]); s.face([C, D, d, c])

    def tris(s): return sum(len(g) for g in s.G.values())
