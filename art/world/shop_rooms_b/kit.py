# -*- coding: utf-8 -*-
"""建模内核：几何原语、贴图坐标、图集、房间容器。
坐标用 Blender：+X 东、+Y 北（进门的方向）、+Z 上；写进 json 时换成 Unity 的 (x, z, y)。
朝向一律用 Unity 的 yaw：0 朝北，90 朝东，180 朝南。道具在自己的坐标里正面朝 -Y（yaw 180）。
"""
import contextlib
import math
import random

import numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon

TAU = math.tau
rad = math.radians


def lerp(a, b, t):
    return a + (b - a) * t


def rot(rx=0, ry=0, rz=0):
    return Matrix.Rotation(rad(rz), 4, 'Z') @ Matrix.Rotation(rad(ry), 4, 'Y') @ Matrix.Rotation(rad(rx), 4, 'X')


# ------------------------------------------------------------------ 几何容器

class G:
    """一个原语：共享顶点的多边形，每个角带 (pu,pv) 归一化坐标和 (mu,mv) 以米计的坐标。"""

    def __init__(s, crease=60):
        s.v = []
        s.f = []
        s.c = []
        s.t = []
        s.ax = []
        s.k = {}
        s.crease = crease
        s.dim = None
        s.big = False

    def p(s, x, y, z, layer=0):
        k = (round(x, 5), round(y, 5), round(z, 5), layer)
        i = s.k.get(k)
        if i is None:
            i = len(s.v)
            s.v.append((x, y, z))
            s.k[k] = i
        return i

    def face(s, idx, cor, tag='side', ax='xz'):
        ii, cc = [], []
        for i, c in zip(idx, cor):
            if ii and i == ii[-1]:
                continue
            ii.append(i)
            cc.append(c)
        if len(ii) > 1 and ii[0] == ii[-1]:
            ii.pop()
            cc.pop()
        if len(ii) < 3 or len(set(ii)) != len(ii):
            return
        s.f.append(tuple(ii))
        s.c.append(cc)
        s.t.append(tag)
        s.ax.append(ax)

    def xf(s, m):
        flip = m.to_3x3().determinant() < 0
        g = G(s.crease)
        g.v = [tuple(m @ Vector(v)) for v in s.v]
        g.f = [tuple(reversed(f)) for f in s.f] if flip else list(s.f)
        g.c = [list(reversed(c)) for c in s.c] if flip else [list(c) for c in s.c]
        g.t = list(s.t)
        g.ax = list(s.ax)
        g.dim = s.dim
        return g

    def move(s, x=0, y=0, z=0):
        return s.xf(Matrix.Translation((x, y, z)))

    def turn(s, rx=0, ry=0, rz=0):
        return s.xf(rot(rx, ry, rz))

    def scale(s, x=1, y=1, z=1):
        return s.xf(Matrix.Diagonal((x, y, z, 1)))

    def join(s, o):
        n = len(s.v)
        s.v += o.v
        s.f += [tuple(i + n for i in f) for f in o.f]
        s.c += o.c
        s.t += o.t
        s.ax += o.ax
        return s

    def tag(s, name):
        s.t = [name] * len(s.t)
        return s

    def inv(s):
        """翻面，法线朝里：柜格、壁龛的内壁。"""
        s.f = [tuple(reversed(f)) for f in s.f]
        s.c = [list(reversed(c)) for c in s.c]
        return s

    def warp(s, fn):
        s.v = [tuple(fn(*v)) for v in s.v]
        return s


# ------------------------------------------------------------------ 原语

def box(w, d, h, bev=0.0, skip='', n=(1, 1, 1)):
    """倒角方盒，原点在底面中心。skip 省掉看不见的面：l r f k b t（左右前后底顶）。n 是三个方向的分段。"""
    g = G()
    g.dim = (w, d, h)
    hx, hy = w / 2, d / 2
    b = min(bev, w * .45, d * .45, h * .45)
    if b > 0 and 'k' in skip and 'f' not in skip and d <= .0225:
        return _plate(w, d, h, b, skip, n)
    P = lambda c: c not in skip
    side = {(0, -1): 'l', (0, 1): 'r', (1, -1): 'f', (1, 1): 'k', (2, -1): 'b', (2, 1): 't'}

    def corner(sx, sy, sz, face):
        px, py, pz = P(side[(0, sx)]), P(side[(1, sy)]), P(side[(2, sz)])
        x = sx * (hx - (b if face != 0 and px else 0))
        y = sy * (hy - (b if face != 1 and py else 0))
        z = (h if sz > 0 else 0) - sz * (b if face != 2 and pz else 0)
        return (x, y, z)

    def cor(f, q):
        x, y, z = q
        if f == 'f':
            return ((x + hx) / w, z / h, x, z)
        if f == 'k':
            return ((hx - x) / w, z / h, -x, z)
        if f == 'l':
            return ((hy - y) / d, z / h, -y, z)
        if f == 'r':
            return ((y + hy) / d, z / h, y, z)
        if f == 't':
            return ((x + hx) / w, (y + hy) / d, x, y)
        return ((x + hx) / w, (hy - y) / d, x, -y)

    AX = dict(f='xz', k='xz', l='yz', r='yz', t='xy', b='xy')

    def grid(a, bb, c, d_, nu, nv, tag, src):
        # a→bb 是 u 向，a→d_ 是 v 向
        for i in range(nu):
            for j in range(nv):
                q = []
                for (uu, vv) in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                    uu /= nu
                    vv /= nv
                    e = [lerp(lerp(a[k], bb[k], uu), lerp(d_[k], c[k], uu), vv) for k in range(3)]
                    q.append(e)
                g.face([g.p(*e) for e in q], [cor(src, e) for e in q], tag, AX[src])

    nx, ny, nz = n
    C = corner
    if P('f'):
        grid(C(-1, -1, -1, 1), C(1, -1, -1, 1), C(1, -1, 1, 1), C(-1, -1, 1, 1), nx, nz, 'f', 'f')
    if P('k'):
        grid(C(1, 1, -1, 1), C(-1, 1, -1, 1), C(-1, 1, 1, 1), C(1, 1, 1, 1), nx, nz, 'k', 'k')
    if P('l'):
        grid(C(-1, 1, -1, 0), C(-1, -1, -1, 0), C(-1, -1, 1, 0), C(-1, 1, 1, 0), ny, nz, 'l', 'l')
    if P('r'):
        grid(C(1, -1, -1, 0), C(1, 1, -1, 0), C(1, 1, 1, 0), C(1, -1, 1, 0), ny, nz, 'r', 'r')
    if P('t'):
        grid(C(-1, -1, 1, 2), C(1, -1, 1, 2), C(1, 1, 1, 2), C(-1, 1, 1, 2), nx, ny, 't', 't')
    if P('b'):
        grid(C(-1, 1, -1, 2), C(1, 1, -1, 2), C(1, -1, -1, 2), C(-1, -1, -1, 2), nx, ny, 'b', 'b')
    if b > 0:
        # 竖棱
        for sx, sy in ((1, -1), (1, 1), (-1, 1), (-1, -1)):
            fx, fy = side[(0, sx)], side[(1, sy)]
            if P(fx) and P(fy):
                lo_x, lo_y = C(sx, sy, -1, 0), C(sx, sy, -1, 1)
                hi_x, hi_y = C(sx, sy, 1, 0), C(sx, sy, 1, 1)
                src = fy
                if sx * sy < 0:
                    grid(lo_y, lo_x, hi_x, hi_y, 1, nz, 'bev', src)
                else:
                    grid(lo_x, lo_y, hi_y, hi_x, 1, nz, 'bev', src)
        # 沿 X 的棱（前后面与顶底面）
        for sy, sz in ((-1, 1), (1, 1), (-1, -1), (1, -1)):
            fy, fz = side[(1, sy)], side[(2, sz)]
            if P(fy) and P(fz):
                a0, a1 = C(-1, sy, sz, 1), C(1, sy, sz, 1)
                t0, t1 = C(-1, sy, sz, 2), C(1, sy, sz, 2)
                if sy * sz < 0:
                    grid(a0, a1, t1, t0, nx, 1, 'bev', fy)
                else:
                    grid(a1, a0, t0, t1, nx, 1, 'bev', fy)
        # 沿 Y 的棱（左右面与顶底面）
        for sx, sz in ((-1, 1), (1, 1), (-1, -1), (1, -1)):
            fx, fz = side[(0, sx)], side[(2, sz)]
            if P(fx) and P(fz):
                a0, a1 = C(sx, -1, sz, 0), C(sx, 1, sz, 0)
                t0, t1 = C(sx, -1, sz, 2), C(sx, 1, sz, 2)
                if sx * sz > 0:
                    grid(a0, a1, t1, t0, ny, 1, 'bev', fx)
                else:
                    grid(a1, a0, t0, t1, ny, 1, 'bev', fx)
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    if P(side[(0, sx)]) and P(side[(1, sy)]) and P(side[(2, sz)]):
                        q = [C(sx, sy, sz, 0), C(sx, sy, sz, 1), C(sx, sy, sz, 2)]
                        if sx * sy * sz < 0:
                            q.reverse()
                        src = side[(1, sy)]
                        g.face([g.p(*e) for e in q], [cor(src, e) for e in q], 'bev', AX[src])
    return g


QS = 1.0  # 小件圆周分段倍率，房间面数吃紧时调低；半径大于 .2 的不动


def _sg(seg, r):
    if QS >= 1 or r > .2 or seg <= 5:
        return seg
    return max(5, round(seg * QS))


def _plate(w, d, h, b, skip, n):
    """贴在墙上、柜门上的薄板：正面内收一圈，四边直接斜到背面，10 个三角。"""
    g = G()
    g.dim = (w, d, h)
    x0, x1, z0, z1 = -w / 2, w / 2, 0, h
    a0, a1 = x0 + (0 if 'l' in skip else b), x1 - (0 if 'r' in skip else b)
    c0, c1 = z0 + (0 if 'b' in skip else b), z1 - (0 if 't' in skip else b)
    y0, y1 = -d / 2, d / 2
    cor = lambda q: ((q[0] - x0) / w, q[2] / h, q[0], q[2])

    def quad(q, tag):
        g.face([g.p(*e) for e in q], [cor(e) for e in q], tag, 'xz')
    nx, nz = n[0], n[2]
    for i in range(nx):
        for j in range(nz):
            p, q, u, v = lerp(a0, a1, i / nx), lerp(a0, a1, (i + 1) / nx), lerp(c0, c1, j / nz), lerp(c0, c1, (j + 1) / nz)
            quad([(p, y0, u), (q, y0, u), (q, y0, v), (p, y0, v)], 'f')
    I = [(a0, y0, c0), (a1, y0, c0), (a1, y0, c1), (a0, y0, c1)]
    O = [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)]
    for k, s in enumerate('brtl'):
        if s not in skip:
            m = (k + 1) % 4
            quad([O[k], O[m], I[m], I[k]], 'bev')
    return g


def lathe(prof, seg=16, a0=0.0, a1=360.0, tags=None, crease=50, cap=False, raw=False):
    """旋转体。prof 是 (半径, 高) 列表，外侧由下往上；半径 0 收成尖。φ=0 在正面(-Y)，φ 增大往 +X。"""
    g = G(crease)
    if not raw:
        seg = _sg(seg, max(q[0] for q in prof))
    n = len(prof)
    full = abs(a1 - a0 - 360) < 1e-6
    ln = [0]
    for i in range(1, n):
        ln.append(ln[-1] + math.hypot(prof[i][0] - prof[i - 1][0], prof[i][1] - prof[i - 1][1]))
    tot = max(ln[-1], 1e-6)
    rm = max(p[0] for p in prof)
    g.dim = (rm * 2, rm * 2, max(p[1] for p in prof) - min(p[1] for p in prof))

    def pt(i, j):
        a = rad(lerp(a0, a1, j / seg)) - (math.pi if full else 0)
        r, z = prof[i]
        return (r * math.sin(a), -r * math.cos(a), z)

    for i in range(n - 1):
        tag = tags[i] if tags else 'side'
        for j in range(seg):
            q = [pt(i, j), pt(i, j + 1), pt(i + 1, j + 1), pt(i + 1, j)]
            c = [(j / seg, ln[i] / tot, j / seg * TAU * rm, ln[i]), ((j + 1) / seg, ln[i] / tot, (j + 1) / seg * TAU * rm, ln[i]),
                 ((j + 1) / seg, ln[i + 1] / tot, (j + 1) / seg * TAU * rm, ln[i + 1]), (j / seg, ln[i + 1] / tot, j / seg * TAU * rm, ln[i + 1])]
            g.face([g.p(*e) for e in q], c, tag, 'cl')
    return g


def disc(r, seg=16, z=0.0, up=True, tag='t', raw=False):
    """圆片，贴图坐标取平面投影，方便贴唱片、盘子、钟面。"""
    g = G()
    g.dim = (r * 2, r * 2, 0)
    idx, cor = [], []
    if not raw:
        seg = _sg(seg, r)
    for j in range(seg):
        a = TAU * j / seg
        x, y = r * math.sin(a), -r * math.cos(a)
        idx.append(g.p(x, y, z))
        cor.append((x / r / 2 + .5, y / r / 2 + .5, x, y))
    if not up:
        idx.reverse()
        cor.reverse()
    g.face(idx, cor, tag, 'xy')
    return g


def cyl(r, h, seg=14, bev=0.0, r2=None, top=True, bottom=False, crease=50):
    """圆柱（可收分），顶面单独标记 t。"""
    r2 = r if r2 is None else r2
    b = min(bev, h * .4, r2 * .5)
    prof = [(r, 0), (r2, h - b)]
    tags = ['side']
    if b > 0:
        prof.append((r2 - b, h))
        tags.append('bev')
    seg = _sg(seg, max(r, r2))
    g = lathe(prof, seg, tags=tags, crease=crease, raw=True)
    if top:
        g.join(disc(r2 - b, seg, h, raw=True).turn(rz=180))
    if bottom:
        g.join(disc(r, seg, 0, up=False, tag='b', raw=True).turn(rz=180))
    g2 = G(crease)
    # 合并重合点，让倒角的法线连续
    for f, c, t, ax in zip(g.f, g.c, g.t, g.ax):
        g2.face([g2.p(*g.v[i]) for i in f], c, t, ax)
    g2.dim = (r * 2, r * 2, h)
    return g2


def ball(rx, ry=None, rz=None, seg=12, rows=7, z0=-1.0, z1=1.0):
    """椭球，z0..z1 截取一段（-1 底 1 顶）。原点在球心。"""
    ry = ry or rx
    rz = rz or rx
    prof = []
    a0, a1 = math.asin(max(-1, z0)), math.asin(min(1, z1))
    for i in range(rows + 1):
        a = lerp(a0, a1, i / rows)
        prof.append((max(0.0, math.cos(a)) if abs(abs(a) - math.pi / 2) > 1e-4 else 0.0, math.sin(a)))
    q = _sg(seg, max(rx, ry, rz))
    g = lathe(prof, q, crease=80, raw=True)
    g = g.scale(rx, ry, rz)
    g.crease = 80
    g.dim = (rx * 2, ry * 2, rz * 2)
    return g


def _frames(pts, closed=False, up=None):
    P = [Vector(p) for p in pts]
    n = len(P)
    T = []
    for i in range(n):
        if closed:
            t = P[(i + 1) % n] - P[i - 1]
        elif i == 0:
            t = P[1] - P[0]
        elif i == n - 1:
            t = P[-1] - P[-2]
        else:
            t = (P[i + 1] - P[i]).normalized() + (P[i] - P[i - 1]).normalized()
            if t.length < 1e-6:
                t = P[i + 1] - P[i]
        T.append(t.normalized())
    ref = Vector(up) if up else (Vector((0, 0, 1)) if abs(T[0].z) < .9 else Vector((1, 0, 0)))
    N = (ref - T[0] * ref.dot(T[0])).normalized()
    out = []
    for i in range(n):
        N = N - T[i] * N.dot(T[i])
        N.normalize()
        B = T[i].cross(N)
        out.append((P[i], N.copy(), B, T[i]))
    return out


def tube(pts, r, seg=8, caps=True, closed=False, up=None, flat=1.0, crease=60):
    """沿折线的管子。r 可以是数或每点一个；flat 压扁截面（沿 B 方向）。"""
    g = G(crease)
    fr = _frames(pts, closed, up)
    n = len(fr)
    rr = r if isinstance(r, (list, tuple)) else [r] * n
    seg = _sg(seg, max(rr))
    ln = [0]
    for i in range(1, n):
        ln.append(ln[-1] + (fr[i][0] - fr[i - 1][0]).length)
    if closed:
        ln.append(ln[-1] + (fr[0][0] - fr[-1][0]).length)
    tot = max(ln[-1], 1e-6)
    rm = max(rr)
    g.dim = (rm * 2, rm * 2, tot)

    def pt(i, j):
        P, N, B, T = fr[i % n]
        a = TAU * j / seg
        q = P + N * (math.cos(a) * rr[i % n]) + B * (math.sin(a) * rr[i % n] * flat)
        return tuple(q)

    m = n if closed else n - 1
    for i in range(m):
        for j in range(seg):
            q = [pt(i, j), pt(i, j + 1), pt(i + 1, j + 1), pt(i + 1, j)]
            c = [(j / seg, ln[i] / tot, j / seg * TAU * rm, ln[i]), ((j + 1) / seg, ln[i] / tot, (j + 1) / seg * TAU * rm, ln[i]),
                 ((j + 1) / seg, ln[i + 1] / tot, (j + 1) / seg * TAU * rm, ln[i + 1]), (j / seg, ln[i + 1] / tot, j / seg * TAU * rm, ln[i + 1])]
            g.face([g.p(*e) for e in q], c, 'side', 'cl')
    if caps and not closed:
        c0, c1 = caps if isinstance(caps, tuple) else (True, True)
        for i, rev, on in ((0, True, c0), (n - 1, False, c1)):
            if rr[i] < 1e-4 or not on:
                continue
            ids = [g.p(*pt(i, j)) for j in range(seg)]
            cor = [(.5 + .5 * math.cos(TAU * j / seg), .5 + .5 * math.sin(TAU * j / seg), rr[i] * math.cos(TAU * j / seg), rr[i] * math.sin(TAU * j / seg)) for j in range(seg)]
            if rev:
                ids.reverse()
                cor.reverse()
            g.face(ids, cor, 'cap', 'xy')
    return g


def bar(p0, p1, r, seg=8, caps=True):
    return tube([p0, p1], r, seg, caps)


def loft(rings, caps=(True, True), tag='side', crease=60, closed=True, pu=None):
    """环面放样。每环点数相同，从 +走向看去逆时针。"""
    g = G(crease)
    n = len(rings)
    m = len(rings[0])
    per = [0]
    R0 = rings[n // 2]
    for j in range(1, m + (1 if closed else 0)):
        per.append(per[-1] + math.dist(R0[j % m], R0[j - 1]))
    pt_ = max(per[-1], 1e-6)
    ln = [0]
    for i in range(1, n):
        ci = [sum(q[k] for q in rings[i]) / m for k in range(3)]
        cj = [sum(q[k] for q in rings[i - 1]) / m for k in range(3)]
        ln.append(ln[-1] + max(math.dist(ci, cj), math.dist(rings[i][0], rings[i - 1][0])))
    tot = max(ln[-1], 1e-6)
    lo = [min(q[k] for r in rings for q in r) for k in range(3)]
    hi = [max(q[k] for r in rings for q in r) for k in range(3)]
    g.dim = tuple(hi[k] - lo[k] for k in range(3))
    mm = m if closed else m - 1
    for i in range(n - 1):
        for j in range(mm):
            a, b = rings[i], rings[i + 1]
            q = [a[j], a[(j + 1) % m], b[(j + 1) % m], b[j]]
            u0, u1 = per[j] / pt_, per[j + 1] / pt_
            c = [(u0, ln[i] / tot, per[j], ln[i]), (u1, ln[i] / tot, per[j + 1], ln[i]), (u1, ln[i + 1] / tot, per[j + 1], ln[i + 1]), (u0, ln[i + 1] / tot, per[j], ln[i + 1])]
            g.face([g.p(*e) for e in q], c, tag, 'cl')
    for on, i, rev, tg in ((caps[0], 0, True, 'b'), (caps[1], n - 1, False, 't')):
        if on:
            r = rings[i]
            ids = [g.p(*e) for e in r]
            w, d = max(g.dim[0], 1e-6), max(g.dim[1], 1e-6)
            cor = [((e[0] - lo[0]) / w, (e[1] - lo[1]) / d, e[0], e[1]) for e in r]
            if rev:
                ids.reverse()
                cor.reverse()
            g.face(ids, cor, tg, 'xy')
    return g


def rrect(w, h, r, k=3, cx=0.0, cy=0.0):
    """圆角矩形，逆时针，从右下角开始。"""
    r = min(r, w * .499, h * .499)
    out = []
    for qx, qy, a in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)):
        ox, oy = cx + qx * (w / 2 - r), cy + qy * (h / 2 - r)
        for i in range(k + 1):
            t = rad(a + 90 * i / k)
            out.append((ox + r * math.cos(t), oy + r * math.sin(t)))
    return out


def soft(w, d, h, r=.05, k=2, puff=0.0, z=0.0, rb=None, plan=None):
    """软垫：圆角平面、上下圆边，puff 让顶面鼓起来。原点在底面中心。"""
    rb = r * .6 if rb is None else rb
    r = min(r, h * .48, w * .45, d * .45)
    rb = min(rb, h * .48)
    pr = plan if plan is not None else max(r * 1.6, .03)
    lev = []
    if rb > 0:
        lev += [(rb, 0.0), (rb * .3, rb * .45)]
    lev += [(0.0, max(rb, .0001) if rb > 0 else 0.0), (0.0, h - r), (r * .3, h - r * .3), (r, h)]
    rings = []
    for ins, zz in lev:
        ring = rrect(w - 2 * ins, d - 2 * ins, max(pr - ins * .5, .004), k)
        rings.append([(x, y, z + zz) for x, y in ring])
    g = loft(rings, caps=(False, puff <= 0), crease=75)
    if puff > 0:
        a = rings[-1]
        b = [(x * .62, y * .62, z + h + puff) for x, y, _ in a]
        g2 = loft([a, b], caps=(False, True), crease=75)
        for t, f, c, ax in zip(g2.t, g2.f, g2.c, g2.ax):
            g.face([g.p(*g2.v[i]) for i in f], [(g2.v[i][0] / w + .5, g2.v[i][1] / d + .5, g2.v[i][0], g2.v[i][1]) for i in f], 't', 'xy')
    g.dim = (w, d, h)
    return g


def _inset(poly, b):
    """多边形向里收 b（逆时针）。"""
    n = len(poly)
    out = []
    for i in range(n):
        p0, p1, p2 = Vector(poly[i - 1]), Vector(poly[i]), Vector(poly[(i + 1) % n])
        e0, e1 = (p1 - p0), (p2 - p1)
        if e0.length < 1e-9 or e1.length < 1e-9:
            out.append(tuple(p1))
            continue
        e0.normalize()
        e1.normalize()
        n0, n1 = Vector((-e0.y, e0.x)), Vector((-e1.y, e1.x))
        m = n0 + n1
        if m.length < 1e-6:
            out.append(tuple(p1 + n0 * b))
            continue
        m.normalize()
        out.append(tuple(p1 + m * (b / max(.35, m.dot(n0)))))
    return out


def prism(poly, depth, bev=0.0, back=False, side=True, crease=40, holes=None):
    """正面多边形（x 右 z 上，逆时针）往 +Y 拉伸，正面朝 -Y 在 y=0。标签 f / bev / side / k。"""
    g = G(crease)
    turn = lambda r: sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(r, list(r[1:]) + [r[0]]))
    poly = list(poly) if turn(poly) > 0 else list(poly)[::-1]      # 外圈一律逆时针，洞一律顺时针
    holes = [list(h) if turn(h) < 0 else list(h)[::-1] for h in holes or []]
    xs = [p[0] for p in poly]
    zs = [p[1] for p in poly]
    x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs)
    w, h = max(x1 - x0, 1e-6), max(z1 - z0, 1e-6)
    g.dim = (w, depth, h)
    cor = lambda p: ((p[0] - x0) / w, (p[1] - z0) / h, p[0], p[1])
    cok = lambda p: ((x1 - p[0]) / w, (p[1] - z0) / h, -p[0], p[1])  # 背面左右翻过来，字从背后看是正的
    rings = [poly] + list(holes or [])
    fr = [_inset(r, bev) if bev > 0 else r for r in rings]

    def fill(rs, y, rev, tag):
        if len(rs) == 1:
            r = rs[0]
            tri = tessellate_polygon([[Vector((p[0], p[1], 0)) for p in r]]) if len(r) > 4 or True else [(0, 1, 2)]
            flat = r
        else:
            tri = tessellate_polygon([[Vector((p[0], p[1], 0)) for p in r] for r in rs])
            flat = [p for r in rs for p in r]
        for t in tri:
            a, b, c = (flat[i] for i in t)
            if abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) < 1e-10:
                continue
            q = [a, b, c]
            if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) < 0:
                q.reverse()
            if rev:
                q.reverse()
            g.face([g.p(p[0], y, p[1]) for p in q], [(cok if rev else cor)(p) for p in q], tag, 'xz')

    if len(poly) <= 4 and not holes:
        q = fr[0]
        g.face([g.p(p[0], 0, p[1]) for p in q], [cor(p) for p in q], 'f', 'xz')
    else:
        fill(fr, 0, False, 'f')
    if back:
        fill(rings, depth, True, 'k')
    for r, f in zip(rings, fr):
        n = len(r)
        per = 0
        for i in range(n):
            p, q = r[i], r[(i + 1) % n]
            l = math.dist(p, q)
            if bev > 0:
                a, b = f[i], f[(i + 1) % n]
                g.face([g.p(p[0], bev, p[1]), g.p(q[0], bev, q[1]), g.p(b[0], 0, b[1]), g.p(a[0], 0, a[1])], [cor(p), cor(q), cor(b), cor(a)], 'bev', 'xz')
            if side:
                y0 = bev if bev > 0 else 0
                g.face([g.p(p[0], depth, p[1]), g.p(q[0], depth, q[1]), g.p(q[0], y0, q[1]), g.p(p[0], y0, p[1])],
                       [(0, 1, per, depth), (1, 1, per + l, depth), (1, 0, per + l, y0), (0, 0, per, y0)], 'side', 'cl')
            per += l
    return g


def slab(poly, h, bev=0.0, bottom=False, crease=40, holes=None):
    """平面多边形（俯视逆时针）往上拉伸，z 0..h，顶面标签 t。"""
    g = prism(poly, h, bev, back=bottom, crease=crease, holes=holes)
    # prism 的 (x, y深, z) → (x, z高=深度反向, y)
    r = G(crease)
    r.v = [(x, z, h - y) for x, y, z in g.v]
    r.f = g.f
    r.c = g.c
    r.t = [{'f': 't', 'k': 'b'}.get(t, t) for t in g.t]
    r.ax = ['xy' if a == 'xz' else a for a in g.ax]
    r.dim = (g.dim[0], g.dim[2], h)
    return r


def frame(outer, inner, depth, bev=0.0, back=False, crease=40):
    """同点数的外圈和内圈围成的边框，正面朝 -Y。"""
    g = G(crease)
    n = len(outer)
    xs = [p[0] for p in outer]
    zs = [p[1] for p in outer]
    x0, z0 = min(xs), min(zs)
    w, h = max(xs) - x0, max(zs) - z0
    g.dim = (w, depth, h)
    cor = lambda p: ((p[0] - x0) / w, (p[1] - z0) / h, p[0], p[1])
    fo = _inset(outer, bev) if bev else outer
    fi = [tuple(p) for p in _inset(list(reversed(inner)), bev)][::-1] if bev else inner
    if bev:
        # 内圈往外收：对反向（顺时针）多边形做收缩等于外扩
        fi = _inset(inner, -bev)
    V = g.p
    for i in range(n):
        j = (i + 1) % n
        g.face([V(fo[i][0], 0, fo[i][1]), V(fo[j][0], 0, fo[j][1]), V(fi[j][0], 0, fi[j][1]), V(fi[i][0], 0, fi[i][1])], [cor(fo[i]), cor(fo[j]), cor(fi[j]), cor(fi[i])], 'f', 'xz')
        if bev:
            g.face([V(outer[i][0], bev, outer[i][1]), V(outer[j][0], bev, outer[j][1]), V(fo[j][0], 0, fo[j][1]), V(fo[i][0], 0, fo[i][1])], [cor(outer[i]), cor(outer[j]), cor(fo[j]), cor(fo[i])], 'bev', 'xz')
            g.face([V(fi[i][0], 0, fi[i][1]), V(fi[j][0], 0, fi[j][1]), V(inner[j][0], bev, inner[j][1]), V(inner[i][0], bev, inner[i][1])], [cor(fi[i]), cor(fi[j]), cor(inner[j]), cor(inner[i])], 'bev', 'xz')
        y0 = bev
        l = math.dist(outer[i], outer[j])
        c = [(0, 1, 0, depth), (1, 1, l, depth), (1, 0, l, y0), (0, 0, 0, y0)]
        g.face([V(outer[i][0], depth, outer[i][1]), V(outer[j][0], depth, outer[j][1]), V(outer[j][0], y0, outer[j][1]), V(outer[i][0], y0, outer[i][1])], c, 'side', 'cl')
        g.face([V(inner[i][0], y0, inner[i][1]), V(inner[j][0], y0, inner[j][1]), V(inner[j][0], depth, inner[j][1]), V(inner[i][0], depth, inner[i][1])], c, 'side', 'cl')
        if back:
            g.face([V(inner[i][0], depth, inner[i][1]), V(inner[j][0], depth, inner[j][1]), V(outer[j][0], depth, outer[j][1]), V(outer[i][0], depth, outer[i][1])], [cor(inner[i]), cor(inner[j]), cor(outer[j]), cor(outer[i])], 'k', 'xz')
    return g


def sheet(fn, nu, nv, two=False, crease=70, tag='f'):
    """参数曲面 fn(u,v)->(x,y,z)，u 左到右、v 下到上，正面朝 -Y。two 再补一层反面。"""
    g = G(crease)
    P = [[fn(i / nu, j / nv) for j in range(nv + 1)] for i in range(nu + 1)]
    mu = [0]
    for i in range(1, nu + 1):
        mu.append(mu[-1] + math.dist(P[i][nv // 2], P[i - 1][nv // 2]))
    mv = [0]
    for j in range(1, nv + 1):
        mv.append(mv[-1] + math.dist(P[nu // 2][j], P[nu // 2][j - 1]))
    g.dim = (mu[-1], .01, mv[-1])
    for i in range(nu):
        for j in range(nv):
            q = [P[i][j], P[i + 1][j], P[i + 1][j + 1], P[i][j + 1]]
            c = [(i / nu, j / nv, mu[i], mv[j]), ((i + 1) / nu, j / nv, mu[i + 1], mv[j]), ((i + 1) / nu, (j + 1) / nv, mu[i + 1], mv[j + 1]), (i / nu, (j + 1) / nv, mu[i], mv[j + 1])]
            ids = [g.p(*e) for e in q]
            g.face(ids, c, tag, 'xz')
            if two:
                g.face([g.p(*e, 1) for e in q][::-1], [(1 - e[0], *e[1:]) for e in c][::-1], 'k', 'xz')
    return g


def rpanel(w, h, r, nx=8, nz=6):
    """圆角背板，切成格子承接 AO。底边中点在原点，正面朝 -Y。"""
    k = 3
    zs = [r * (1 - math.cos(math.pi / 2 * i / k)) for i in range(k + 1)]
    zs = zs + [lerp(r, h - r, i / nz) for i in range(1, nz)] + [h - z for z in zs[::-1]]
    g = G()
    g.dim = (w, .01, h)
    row = []
    for z in zs:
        d = max(0.0, r - min(z, h - z))
        hw = w / 2 - (r - math.sqrt(max(0.0, r * r - d * d)))
        row.append([(lerp(-hw, hw, i / nx), z) for i in range(nx + 1)])
    for j in range(len(row) - 1):
        for i in range(nx):
            q = [row[j][i], row[j][i + 1], row[j + 1][i + 1], row[j + 1][i]]
            g.face([g.p(x, 0, z) for x, z in q], [(x / w + .5, z / h, x, z) for x, z in q], 'f', 'xz')
    return g


def card(w, h, two=False):
    """贴片：正面朝 -Y，原点在底边中点。"""
    return sheet(lambda u, v: ((u - .5) * w, 0, v * h), 1, 1, two)


def arcpts(cx, cy, r, a0, a1, n, ry=None):
    ry = r if ry is None else ry
    return [(cx + r * math.cos(rad(lerp(a0, a1, i / n))), cy + ry * math.sin(rad(lerp(a0, a1, i / n)))) for i in range(n + 1)]


def archpoly(w, h, n=8, r=None):
    """下方上圆的拱形，底边中点在原点，逆时针。r 默认半圆。"""
    r = w / 2 if r is None else r
    if r >= w / 2 - 1e-6:
        return [(-w / 2, 0), (w / 2, 0)] + arcpts(0, h - w / 2, w / 2, 0, 180, n)
    k = max(2, n // 2)
    return [(-w / 2, 0), (w / 2, 0)] + arcpts(w / 2 - r, h - r, r, 0, 90, k) + arcpts(-w / 2 + r, h - r, r, 90, 180, k)


def smooth_path(pts, n=6):
    """Catmull-Rom 细分折线。"""
    P = [Vector(p) for p in pts]
    P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    out = []
    for i in range(1, len(P) - 2):
        for k in range(n):
            t = k / n
            a, b, c, d = P[i - 1], P[i], P[i + 1], P[i + 2]
            out.append(tuple(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    out.append(tuple(P[-2]))
    return out


# ------------------------------------------------------------------ 立体字

_FT = {}
T3 = {}                                          # 字体文件 → 立体字用到的字


def text3d(s, fontfile, size, depth, bev=0.0, num=0, steps=3, gap=0.0, crease=40, tol=.010):
    """把字的轮廓拉成立体字，正面朝 -Y，整串居中，底边在 z=0。size 是字高（米）。"""
    from fontTools.ttLib import TTFont
    from fontTools.pens.recordingPen import DecomposingRecordingPen
    key = (str(fontfile), num)
    if key not in _FT:
        _FT[key] = TTFont(fontfile, fontNumber=num)
    T3.setdefault(key[0], set()).update(set(s) - {' '})
    ft = _FT[key]
    gs = ft.getGlyphSet()
    cm = ft.getBestCmap()
    upm = ft['head'].unitsPerEm
    k = size / upm
    out = G(crease)
    x = 0
    lo, hi = 1e9, -1e9
    parts = []
    for ch in s:
        if ch == ' ':
            x += size * .3 + gap
            continue
        name = cm[ord(ch)]
        pen = DecomposingRecordingPen(gs)
        gs[name].draw(pen)
        cont, cur = [], []
        for op, a in pen.value:
            if op == 'moveTo':
                cur = [a[0]]
            elif op == 'lineTo':
                cur.append(a[0])
            elif op == 'qCurveTo':
                pts = list(a)
                on = pts[-1]
                off = pts[:-1]
                p0 = cur[-1]
                for i, c in enumerate(off):
                    e = on if i == len(off) - 1 else ((c[0] + off[i + 1][0]) / 2, (c[1] + off[i + 1][1]) / 2)
                    for q in range(1, steps + 1):
                        t = q / steps
                        cur.append(((1 - t) ** 2 * p0[0] + 2 * t * (1 - t) * c[0] + t * t * e[0], (1 - t) ** 2 * p0[1] + 2 * t * (1 - t) * c[1] + t * t * e[1]))
                    p0 = e
            elif op == 'curveTo':
                p0 = cur[-1]
                c1, c2, e = a
                for q in range(1, steps + 1):
                    t = q / steps
                    cur.append(tuple((1 - t) ** 3 * p0[i] + 3 * t * (1 - t) ** 2 * c1[i] + 3 * t * t * (1 - t) * c2[i] + t ** 3 * e[i] for i in (0, 1)))
            elif op in ('closePath', 'endPath'):
                if len(cur) > 2:
                    cont.append(cur)
                cur = []
        polys = []
        for c in cont:
            q = []
            for p in c:
                p = (x + p[0] * k, p[1] * k)
                if not q or math.dist(p, q[-1]) > size * tol:
                    q.append(p)
            if len(q) > 2 and math.dist(q[0], q[-1]) < size * tol:
                q.pop()
            if len(q) > 2:
                polys.append(q)
        area = lambda p: sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p))) / 2
        inside = lambda p, r: sum(1 for i in range(len(r)) if ((r[i - 1][1] > p[1]) != (r[i][1] > p[1])) and p[0] < (r[i][0] - r[i - 1][0]) * (p[1] - r[i - 1][1]) / (r[i][1] - r[i - 1][1]) + r[i - 1][0]) % 2 == 1
        # 套在奇数层里的是洞
        depthn = [sum(1 for j, r in enumerate(polys) if j != i and abs(area(r)) > abs(area(p)) and inside(p[0], r)) for i, p in enumerate(polys)]
        for i, p in enumerate(polys):
            if depthn[i] % 2:
                continue
            o = p if area(p) > 0 else p[::-1]
            hs = [(q if area(q) < 0 else q[::-1]) for j, q in enumerate(polys) if depthn[j] == depthn[i] + 1 and inside(q[0], p)]
            g = prism(o, depth, bev, holes=hs or None, crease=crease)
            parts.append(g)
            lo = min(lo, min(v[0] for v in g.v))
            hi = max(hi, max(v[0] for v in g.v))
        x += ft['hmtx'][name][0] * k + gap
    zmin = min(v[2] for g in parts for v in g.v)
    for g in parts:
        out.join(g.move(-(lo + hi) / 2, 0, -zmin))
    zmax = max(v[2] for v in out.v)
    out.dim = (hi - lo, depth, zmax)
    return out


# ------------------------------------------------------------------ 贴图坐标

class Cell:
    """图集里的一格。画法 fn(canvas) 在打包时才执行。"""

    def __init__(s, atlas, key, w, h, fn, mat=None):
        s.atlas, s.key, s.w, s.h, s.fn = atlas, key, w, h, fn
        s.mat = mat or atlas.mat
        s.rect = None
        s.root = s
        s.sub = (0, 0, 1, 1)
        s.turn = 0

    def _view(s, **kw):
        c = Cell.__new__(type(s))
        c.__dict__.update(s.__dict__)
        c.__dict__.update(kw)
        return c

    def part(s, u0, v0, u1, v1):
        a, b, c, d = s.sub
        return s._view(sub=(lerp(a, c, u0), lerp(b, d, v0), lerp(a, c, u1), lerp(b, d, v1)))

    def on(s, mat):
        return s._view(mat=mat)

    def spin(s, q):
        return s._view(turn=(s.turn + q) % 4)

    def flip(s):
        a, b, c, d = s.sub
        return s._view(sub=(c, b, a, d))

    def uv(s, g, i, W, zr):
        a, b, c, d = s.sub
        out = []
        for pu, pv, _, _ in g.c[i]:
            for _ in range(s.turn):
                pu, pv = pv, 1 - pu
            out.append((lerp(a, c, pu), lerp(b, d, pv)))
        return out


class Sw(Cell):
    """纯色块：左列竖向渐变，中列亮边（倒角用），右列暗部（底面用）。"""
    lo, hi = .06, .94

    def grad(s, lo, hi):
        return s._view(lo=lo, hi=hi)

    def flat(s, t=.6):
        return s._view(lo=t, hi=t + .001)

    def uv(s, g, i, W, zr):
        tag = g.t[i]
        z0, z1 = zr
        col = .5 if tag == 'bev' else (.84 if tag == 'b' else .17)
        out = []
        for k, vi in enumerate(g.f[i]):
            t = 1.0 if z1 - z0 < 1e-5 else (W[vi][2] - z0) / (z1 - z0)
            if tag == 't':
                t = max(t, .97)
            out.append((col, lerp(s.lo, s.hi, t)))
        return out


class Tile:
    """平铺贴图。s 是贴图一个周期的米数；grain 指木纹走向（auto 取最长边）。"""

    def __init__(s, mat, sx=1.0, sy=None, grain='auto', jit=True, world=False, ang=0, off=(0, 0)):
        s.mat, s.sx, s.sy, s.grain, s.jit, s.world, s.ang, s.off = mat, sx, sy or sx, grain, jit, world, ang, off

    def but(s, **kw):
        t = Tile.__new__(Tile)
        t.__dict__.update(s.__dict__)
        t.__dict__.update(kw)
        return t

    def uv(s, g, i, W, zr):
        ax = g.ax[i]
        gr = s.grain
        if gr == 'auto':
            d = g.dim or (1, 1, 1)
            gr = 'xyz'[max(range(3), key=lambda k: d[k])]
        swap = False
        if gr in 'xyz' and gr:
            swap = (ax == 'xz' and gr == 'z') or (ax == 'yz' and gr == 'z') or (ax == 'xy' and gr == 'y')
        if ax == 'cl' and gr != 'c':
            swap = True
        if gr == 'none':
            swap = False
        ou, ov = s._o if s.jit else (0, 0)
        out = []
        ca, sa = math.cos(rad(s.ang)), math.sin(rad(s.ang))
        for k, (pu, pv, a, b) in enumerate(g.c[i]):
            if s.world:
                p = W[g.f[i][k]]
                a, b = p[0], p[1]
            if swap:
                a, b = b, a
            if s.ang:
                a, b = a * ca - b * sa, a * sa + b * ca
            out.append((a / s.sx + ou + s.off[0], b / s.sy + ov + s.off[1]))
        return out

    _o = (0, 0)


class Obj:
    """一个要导出的网格对象。"""

    def __init__(s, name, pivot=(0, 0, 0)):
        s.name = name
        s.pivot = Vector(pivot)
        s.v = []
        s.f = []
        s.uv = []
        s.cell = []
        s.mat = []
        s.cr = []
        s.sw = []
        s.rnd = []
        s.part = []
        s.big = []
        s.lit = []


class Builder:
    def __init__(s, seed=1):
        s.objs = {}
        s.m = Matrix.Identity(4)
        s.cur = s.obj('V_0_0')
        s.rng = random.Random(seed)
        s.parts = []
        s.free = False
        s.lit = 0.0
        s.label = 'room'

    def obj(s, name, pivot=(0, 0, 0)):
        if name not in s.objs:
            s.objs[name] = Obj(name, pivot)
        return s.objs[name]

    @contextlib.contextmanager
    def at(s, x=0, y=0, z=0, face=180, rx=0, ry=0, k=1.0, name=None):
        """进入道具的局部坐标：face 是道具正面(-Y)朝向的 Unity yaw。"""
        old, ol = s.m, s.label
        s.m = s.m @ Matrix.Translation((x, y, z)) @ rot(rx, ry, 180 - face) @ Matrix.Scale(k, 4)
        if name:
            s.label = name
        try:
            yield s
        finally:
            s.m, s.label = old, ol

    @contextlib.contextmanager
    def into(s, name, pivot=None):
        """把接下来的网格放进另一个对象；pivot 是当前局部坐标里的转轴。"""
        old = s.cur
        s.cur = s.obj(name, (s.m @ Vector(pivot)) if pivot is not None else (0, 0, 0))
        try:
            yield s
        finally:
            s.cur = old

    @contextlib.contextmanager
    def loose(s):
        """悬空检查里放过的东西（热气、光束）。"""
        old, s.free = s.free, True
        try:
            yield s
        finally:
            s.free = old

    @contextlib.contextmanager
    def bright(s, k=.55):
        """有陈列灯照着的格子：角落的暗部按比例收浅。"""
        old, s.lit = s.lit, k
        try:
            yield s
        finally:
            s.lit = old

    def w(s, x, y, z):
        return s.m @ Vector((x, y, z))

    def put(s, g, paint, x=0, y=0, z=0, rx=0, ry=0, rz=0, k=1.0, sway=None, rnd=None, zr=None):
        """放一个原语。paint 可以是一个画法，或 {标签: 画法, '*': 其余}。"""
        m = s.m @ Matrix.Translation((x, y, z)) @ rot(rx, ry, rz)
        if isinstance(k, (tuple, list)):
            m = m @ Matrix.Diagonal((k[0], k[1], k[2], 1))
        elif k != 1.0:
            m = m @ Matrix.Scale(k, 4)
        flip = m.to_3x3().determinant() < 0
        o = s.cur
        n = len(o.v)
        W = [m @ Vector(v) for v in g.v]
        if zr is None:
            zs = [p.z for p in W]
            zr = (min(zs), max(zs))
        o.v += [tuple(p) for p in W]
        if sway is None:
            o.sw += [0.0] * len(W)
        elif callable(sway):
            o.sw += [min(1.0, max(0.0, sway(*v))) for v in g.v]
        else:
            o.sw += [float(sway)] * len(W)
        part = len(s.parts)
        f = s.m.to_3x3() @ Vector((0, -1, 0))
        s.parts.append((o.name, s.label, s.free, round(math.degrees(math.atan2(f.x, f.y)))))
        r = s.rng.random() if rnd is None else rnd
        jit = (s.rng.random(), s.rng.random())
        for i, f in enumerate(g.f):
            t = g.t[i]
            if isinstance(paint, dict):
                pt = paint.get(t)
                if pt is None:
                    pt = paint['*']
            else:
                pt = paint
            if pt is False:
                continue
            if isinstance(pt, Tile):
                pt._o = jit
                c = None
            else:
                c = pt.root
            uv = pt.uv(g, i, W, zr)
            ids = [n + a for a in f]
            if flip:
                ids.reverse()
                uv.reverse()
            o.f.append(tuple(ids))
            o.uv.append(uv)
            o.cell.append(c)
            o.mat.append(pt.mat)
            o.cr.append(g.crease)
            o.rnd.append(r)
            o.part.append(part)
            o.big.append(g.big)
            o.lit.append(s.lit)
        return m


# ------------------------------------------------------------------ 房间

class Room:
    def __init__(s, rid, name, seed):
        s.id, s.name = rid, name
        s.b = Builder(seed)
        s.rng = random.Random(seed * 7 + 1)
        s.cols = {}
        s.lay = {"key": rid, "version": 1, "spawns": [], "doors": [], "spots": [], "stands": [], "walk": {"nodes": [], "edges": []},
                 "props": [], "lamps": [], "sounds": [], "movers": [], "areas": []}
        s.cams = []
        s.piv = {}

    # ---- 碰撞体（局部坐标，跟着 b.at 走）
    def col(s, w, d, h, x=0, y=0, z=0, rz=0, name='C_static'):
        m = s.b.m @ Matrix.Translation((x, y, z)) @ rot(0, 0, rz)
        s.cols.setdefault(name, []).append((m, (w, d, h)))

    # ---- 布局（当前局部坐标，自动换成 Unity）
    def _u(s, x, y, z):
        p = s.b.w(x, y, z)
        return [round(p.x, 3), round(p.z, 3), round(p.y, 3)]

    def _yaw(s, yaw):
        # 局部 yaw（道具正面朝 180）换成房间 yaw
        d = s.b.m.to_3x3() @ Vector((math.sin(rad(yaw)), math.cos(rad(yaw)), 0))
        return round(math.degrees(math.atan2(d.x, d.y)) % 360, 1)

    def spawn(s, i, x, y, yaw):
        s.lay['spawns'].append({"id": i, "pos": s._u(x, y, 0), "yaw": s._yaw(yaw)})

    def door(s, i, name, x, y, yaw, w):
        s.lay['doors'].append({"id": i, "name": name, "pos": s._u(x, y, 0), "yaw": s._yaw(yaw), "width": w})

    def spot(s, i, kind, name, x, y, yaw, z=0.0):
        s.lay['spots'].append({"id": i, "kind": kind, "name": name, "pos": s._u(x, y, z), "yaw": s._yaw(yaw)})

    def stand(s, x, y, yaw, pose='stand', who='any', z=0.0):
        s.lay['stands'].append({"pos": s._u(x, y, z), "yaw": s._yaw(yaw), "pose": pose, "who": who})

    def lamp(s, x, y, z, color, rng, kind='indoor'):
        s.lay['lamps'].append({"pos": s._u(x, y, z), "color": color, "range": rng, "kind": kind})

    def sound(s, kind, x, y, z, r):
        s.lay['sounds'].append({"kind": kind, "pos": s._u(x, y, z), "radius": r})

    def mover(s, obj, kind, axis, amount, sec, on):
        """axis 用 Unity 坐标。"""
        s.lay['movers'].append({"object": obj, "kind": kind, "axis": axis, "amount": amount, "seconds": sec, "on": on})

    def area(s, name, x, y, w, d):
        s.lay['areas'].append({"name": name, "center": [round(x, 2), round(y, 2)], "size": [w, d]})

    def walk(s, nodes, edges):
        s.lay['walk'] = {"nodes": [[x, 0.0, y] for x, y in nodes], "edges": [list(e) for e in edges]}

    def cam(s, name, eye, at, fov=62, **kw):
        s.cams.append(dict(name=name, eye=eye, at=at, fov=fov, **kw))


# ------------------------------------------------------------------ 墙和地

def _cuts(a, b, step, extra):
    n = max(1, round((b - a) / step))
    c = {round(a + (b - a) * i / n, 4) for i in range(n + 1)}
    ex = {round(e, 4) for e in extra if a - 1e-6 <= e <= b + 1e-6}
    c = {v for v in c if all(abs(v - e) > step * .3 or abs(v - a) < 1e-6 or abs(v - b) < 1e-6 for e in ex)} | ex | {round(a, 4), round(b, 4)}
    return sorted(c)


def wall(p0, p1, z0, z1, holes=(), step=.5):
    """从 p0 到 p1 的墙面（面朝行进方向右手边），holes = [(s0,s1,z0,z1)]，按格子细分以承接 AO。"""
    g = G()
    g.big = True
    d = Vector((p1[0] - p0[0], p1[1] - p0[1]))
    L = d.length
    d.normalize()
    g.dim = (L, .01, .01)
    # 墙角附近加两道线，暗部收在角上，不会拖成一大片
    edge = [e for e in (.13, .36, L - .36, L - .13) if L > 1.6]
    S = _cuts(0, L, step, [e for h in holes for e in h[:2]] + edge)
    Z = _cuts(z0, z1, step, [e for h in holes for e in h[2:4]])
    for i in range(len(S) - 1):
        for j in range(len(Z) - 1):
            cs, cz = (S[i] + S[i + 1]) / 2, (Z[j] + Z[j + 1]) / 2
            if any(h[0] < cs < h[1] and h[2] < cz < h[3] for h in holes):
                continue
            q = [(S[i], Z[j]), (S[i + 1], Z[j]), (S[i + 1], Z[j + 1]), (S[i], Z[j + 1])]
            g.face([g.p(p0[0] + d.x * a, p0[1] + d.y * a, z) for a, z in q], [(a / L, (z - z0) / (z1 - z0), a, z) for a, z in q], 'f', 'xz')
    return g


def floor(x0, x1, y0, y1, z=0.0, step=.3, up=True, holes=()):
    g = G()
    g.big = True
    g.dim = (x1 - x0, y1 - y0, 0)
    X = _cuts(x0, x1, step, [e for h in holes for e in h[:2]])
    Y = _cuts(y0, y1, step, [e for h in holes for e in h[2:4]])
    for i in range(len(X) - 1):
        for j in range(len(Y) - 1):
            cx, cy = (X[i] + X[i + 1]) / 2, (Y[j] + Y[j + 1]) / 2
            if any(h[0] < cx < h[1] and h[2] < cy < h[3] for h in holes):
                continue
            q = [(X[i], Y[j]), (X[i + 1], Y[j]), (X[i + 1], Y[j + 1]), (X[i], Y[j + 1])]
            ids = [g.p(a, b, z) for a, b in q]
            c = [((a - x0) / (x1 - x0), (b - y0) / (y1 - y0), a, b) for a, b in q]
            g.face(ids if up else ids[::-1], c if up else c[::-1], 't' if up else 'b', 'xy')
    return g
