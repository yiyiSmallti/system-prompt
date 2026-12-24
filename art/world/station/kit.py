# -*- coding: utf-8 -*-
"""几何工具箱：把带材质、UV、法线、顶点色的面攒进列表，最后一次性变成网格。

坐标一律用 Blender 的场景件坐标：x 东、y 北、z 上，单位米，原点是街区中心。
立面类的件在「面朝 -Y」的局部坐标里写（x 向观察者右手、y 往楼里、z 向上），用 facing() 摆到世界里。
"""
import math
import random
from contextlib import contextmanager

import numpy as np
from mathutils import Vector
from mathutils import geometry as mgeo

TAU = math.tau
SEED = 160160


# ---------------------------------------------------------------- 贴图取样
class Rect:
    """图集里的一格（调色板色块、窗、招牌）：面铺满整格。"""
    def __init__(s, mat, u0, v0, u1, v1, palette=False):
        s.mat, s.u0, s.v0, s.u1, s.v1, s.palette = mat, u0, v0, u1, v1, palette

    def uv(s, st, ext, org):
        S, T = ext
        du, dv = s.u1 - s.u0, s.v1 - s.v0
        return [(s.u0 + du * (min(max(a / S, 0.), 1.) if S > 1e-9 else .5),
                 s.v0 + dv * (min(max(b / T, 0.), 1.) if T > 1e-9 else .5)) for a, b in st]

    def sub(s, a0, b0, a1, b1):
        du, dv = s.u1 - s.u0, s.v1 - s.v0
        return Rect(s.mat, s.u0 + du * a0, s.v0 + dv * b0, s.u0 + du * a1, s.v0 + dv * b1, s.palette)

    def edge(s):
        return (s.u0 + (s.u1 - s.u0) * .5, s.v0 + (s.v1 - s.v0) * .97)


class Trim:
    """横向连续的条带：u 按长度重复，v 在条带内。"""
    palette = False

    def __init__(s, mat, v0, v1, h, per):
        s.mat, s.v0, s.v1, s.h, s.per = mat, v0, v1, h, per

    def uv(s, st, ext, org):
        sc = 1 / s.h if ext[1] <= s.h * 1.02 else 1 / ext[1]
        return [((a + org[0]) / s.per, s.v0 + (s.v1 - s.v0) * min(max(b * sc, 0.), 1.)) for a, b in st]


class Tile:
    """双向平铺。"""
    palette = False

    def __init__(s, mat, per, rot=0.):
        s.mat, s.per = mat, per
        s.c, s.s = math.cos(rot), math.sin(rot)

    def uv(s, st, ext, org):
        r = []
        for a, b in st:
            a += org[0]
            b += org[1]
            r.append(((a * s.c + b * s.s) / s.per, (b * s.c - a * s.s) / s.per))
        return r


class Raw:
    """st 直接当 UV 用。"""
    palette = False

    def __init__(s, mat): s.mat = mat
    def uv(s, st, ext, org): return st


# ---------------------------------------------------------------- 小向量
def _sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def _add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def _mul(a, f): return (a[0] * f, a[1] * f, a[2] * f)
def _dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def _crs(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _nrm(a):
    q = math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])
    return (a[0] / q, a[1] / q, a[2] / q) if q > 1e-12 else (0., 0., 1.)


def newell(p):
    x = y = z = 0.
    for i in range(len(p)):
        a, b = p[i - 1], p[i]
        x += (a[1] - b[1]) * (a[2] + b[2])
        y += (a[2] - b[2]) * (a[0] + b[0])
        z += (a[0] - b[0]) * (a[1] + b[1])
    return _nrm((x, y, z))


def arc(cx, cy, r, a0, a1, n):
    """平面圆弧上的点，角度制，a0→a1。"""
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n)))
            for i in range(n + 1)]


def circle(cx, cy, r, n, a0=0.):
    return [(cx + r * math.cos(a0 + TAU * i / n), cy + r * math.sin(a0 + TAU * i / n)) for i in range(n)]


def rrect(x0, y0, x1, y1, r, n=4):
    """圆角矩形，逆时针。r 可以是四角 (左下, 右下, 右上, 左上)。"""
    r = (r,) * 4 if isinstance(r, (int, float)) else r
    p = []
    for (cx, cy, a), q in zip(((x0 + r[0], y0 + r[0], 180), (x1 - r[1], y0 + r[1], 270), (x1 - r[2], y1 - r[2], 0), (x0 + r[3], y1 - r[3], 90)), r):
        p += arc(cx, cy, q, a, a + 90, n) if q > 1e-6 else [(cx, cy)]
    return p


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def offset(path, d, closed=False):
    """平面折线整体向右侧平移 d（带斜接）。"""
    n = len(path)
    out = []
    for i in range(n):
        a = path[i - 1] if (i or closed) else None
        b = path[(i + 1) % n] if (i < n - 1 or closed) else None
        p = path[i]
        d1 = d2 = None
        if a is not None:
            q = math.hypot(p[0] - a[0], p[1] - a[1]) or 1e-9
            d1 = ((p[0] - a[0]) / q, (p[1] - a[1]) / q)
        if b is not None:
            q = math.hypot(b[0] - p[0], b[1] - p[1]) or 1e-9
            d2 = ((b[0] - p[0]) / q, (b[1] - p[1]) / q)
        d1 = d1 or d2
        d2 = d2 or d1
        n1, n2 = (d1[1], -d1[0]), (d2[1], -d2[0])
        k = max(1 + n1[0] * n2[0] + n1[1] * n2[1], .25)
        out.append((p[0] + (n1[0] + n2[0]) / k * d, p[1] + (n1[1] + n2[1]) / k * d))
    return out


def resample(path, step):
    """按大致步长在折线上插点，保留原顶点。"""
    out = [path[0]]
    for a, b in zip(path, path[1:]):
        q = math.dist(a, b)
        n = max(1, round(q / step))
        out += [tuple(a[j] + (b[j] - a[j]) * i / n for j in range(len(a))) for i in range(1, n + 1)]
    return out


# ---------------------------------------------------------------- 面的容器
class Soup:
    def __init__(s, name, pivot=(0., 0., 0.)):
        s.name, s.pivot = name, pivot
        s.pos, s.uv, s.nrm, s.col = [], [], [], []
        s.size, s.mat, s.prim, s.tag, s.side = [], [], [], [], []


FACES = {'S': ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)), 'N': ((1, 1, 0), (0, 1, 0), (0, 1, 1), (1, 1, 1)),
         'E': ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)), 'W': ((0, 1, 0), (0, 0, 0), (0, 0, 1), (0, 1, 1)),
         'T': ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)), 'B': ((0, 1, 0), (1, 1, 0), (1, 0, 0), (0, 0, 0))}
AXIS = {'S': 1, 'N': 1, 'E': 0, 'W': 0, 'T': 2, 'B': 2}
NORMAL = {'S': (0., -1., 0.), 'N': (0., 1., 0.), 'E': (1., 0., 0.), 'W': (-1., 0., 0.), 'T': (0., 0., 1.), 'B': (0., 0., -1.)}
YAW = {'S': 0., 'E': 90., 'N': 180., 'W': -90.}


class Kit:
    def __init__(s, mats):
        s.mats = mats                      # 材质名列表，下标即编号
        s.mid = {m: i for i, m in enumerate(mats)}
        s.soups = {'static': Soup('static')}
        s.cur = s.soups['static']
        s.M = (1., 0., 0., 0., 0., 1., 0., 0., 0., 0., 1., 0.)
        s.flip = False
        s.prim = 0
        s.side = 0
        s.tag = 'misc'
        s.rng = random.Random(SEED)
        s._txt = {}
        s.bad = {}

    # ---- 变换
    def _push(s, N, flip=False):
        A, B = s.M, N
        s.M = tuple(sum(A[r * 4 + q] * B[q * 4 + c] for q in range(3)) + (A[r * 4 + 3] if c == 3 else 0.)
                    for r in range(3) for c in range(4))
        s.flip ^= flip

    @contextmanager
    def at(s, x=0., y=0., z=0., yaw=0., mirror=False, tilt=0., roll=0.):
        """平移 + 绕 z 转 yaw 度；mirror 沿局部 x 镜像；tilt 绕局部 x 转；roll 绕局部 y 转。"""
        keep = s.M, s.flip
        a = math.radians(yaw)
        c, q = math.cos(a), math.sin(a)
        s._push((c, -q, 0., x, q, c, 0., y, 0., 0., 1., z))
        if roll:
            a = math.radians(roll)
            c, q = math.cos(a), math.sin(a)
            s._push((c, 0., q, 0., 0., 1., 0., 0., -q, 0., c, 0.))
        if tilt:
            a = math.radians(tilt)
            c, q = math.cos(a), math.sin(a)
            s._push((1., 0., 0., 0., 0., c, -q, 0., 0., q, c, 0.))
        if mirror:
            s._push((-1., 0., 0., 0., 0., 1., 0., 0., 0., 0., 1., 0.), True)
        try:
            yield s
        finally:
            s.M, s.flip = keep

    def facing(s, side, x=0., y=0., z=0., mirror=False):
        """局部 -Y 朝向世界的 side（N/E/S/W 或角度）。"""
        return s.at(x, y, z, YAW[side] if isinstance(side, str) else side, mirror)

    @contextmanager
    def mover(s, name, pivot):
        keep = s.cur
        if name not in s.soups:
            s.soups[name] = Soup(name, s.w(pivot))
        s.cur = s.soups[name]
        try:
            yield s
        finally:
            s.cur = keep

    @contextmanager
    def part(s, tag):
        keep = s.tag
        s.tag = tag
        try:
            yield s
        finally:
            s.tag = keep

    def w(s, p):
        M = s.M
        return tuple(M[r * 4] * p[0] + M[r * 4 + 1] * p[1] + M[r * 4 + 2] * p[2] + M[r * 4 + 3] for r in range(3))

    def wd(s, d):
        M = s.M
        d = (d[0], d[1], d[2] if len(d) > 2 else 0.)
        return tuple(M[r * 4] * d[0] + M[r * 4 + 1] * d[1] + M[r * 4 + 2] * d[2] for r in range(3))

    def r(s, a=0., b=1.):
        return a + (b - a) * s.rng.random()

    # ---- 出面
    def emit(s, pts, m, st=None, ext=None, org=(0., 0.), nrm=None, rnd=0., sway=None, ao=1., chk=True):
        """一张平面多边形，从外面看逆时针。nrm：None 平面法线 / 一个 / 逐点。sway：逐点摆动量。"""
        if st is None:
            st, ext = planar(pts)
        uv = m.uv(st, ext, org)
        a, b, c, d, e, f, g, h, i, j, l, n = s.M
        W = [(a * x + b * y + c * z + d, e * x + f * y + g * z + h, i * x + j * y + l * z + n) for x, y, z in pts]
        if nrm is None:
            q = newell(pts)
            N = [(a * q[0] + b * q[1] + c * q[2], e * q[0] + f * q[1] + g * q[2], i * q[0] + j * q[1] + l * q[2])] * len(W)
        else:
            if isinstance(nrm[0], (int, float)):
                if chk and _dot(newell(pts), nrm) < 0:
                    s.bad[s.tag] = s.bad.get(s.tag, 0) + 1
                nrm = [nrm] * len(W)
            N = [(a * x + b * y + c * z, e * x + f * y + g * z, i * x + j * y + l * z) for x, y, z in nrm]
        C = [(ao if isinstance(ao, (int, float)) else ao[t], sway[t] if sway else 0., rnd) for t in range(len(W))]
        if s.flip:
            W, uv, N, C = W[::-1], uv[::-1], N[::-1], C[::-1]
        q = s.cur
        n = len(W)
        if n <= 4:
            groups = [range(n)]
        else:
            groups = [(0, t, t + 1) for t in range(1, n - 1)] if convex(pts) else \
                [_order(W, t, N[0]) for t in mgeo.tessellate_polygon([[Vector(p) for p in W]])]
        for t in groups:
            for o in t:
                q.pos.append(W[o]); q.uv.append(uv[o]); q.nrm.append(N[o]); q.col.append(C[o])
            q.size.append(len(t)); q.mat.append(s.mid[m.mat]); q.prim.append(s.prim); q.tag.append(s.tag); q.side.append(s.side)

    def new(s):
        s.prim += 1

    # ---- 盒子
    def box(s, x0, y0, z0, x1, y1, z1, m, bev=0., skip='', top=None, bot=None, sides=None, rnd=0., ao=1., sway=None, keep=False):
        """轴对齐盒子。skip 里的面不出；bev 是倒角宽度；top/bot/sides 换单面的贴图。"""
        if not keep:
            s.new()
        X, Y, Z = (min(x0, x1), max(x0, x1)), (min(y0, y1), max(y0, y1)), (min(z0, z1), max(z0, z1))
        b = min(bev, (X[1] - X[0]) * .45, (Y[1] - Y[0]) * .45, (Z[1] - Z[0]) * .45)
        has = {f: f not in skip for f in 'SNEWTB'}
        fx, fy, fz = ('W', 'E'), ('S', 'N'), ('B', 'T')

        def P(ax, i, j, l):
            x, y, z = X[i], Y[j], Z[l]
            if ax != 0 and has[fx[i]]: x += -b if i else b
            if ax != 1 and has[fy[j]]: y += -b if j else b
            if ax != 2 and has[fz[l]]: z += -b if l else b
            return (x, y, z)

        def spec(f):
            if f == 'T' and top is not None: return top
            if f == 'B' and bot is not None: return bot
            return (sides or {}).get(f, m)

        def st(f, p):
            if f == 'S': return p[0] - X[0], p[2] - Z[0]
            if f == 'N': return X[1] - p[0], p[2] - Z[0]
            if f == 'E': return p[1] - Y[0], p[2] - Z[0]
            if f == 'W': return Y[1] - p[1], p[2] - Z[0]
            if f == 'T': return p[0] - X[0], p[1] - Y[0]
            return p[0] - X[0], Y[1] - p[1]

        W, D, H = X[1] - X[0], Y[1] - Y[0], Z[1] - Z[0]
        ext = {'S': (W, H), 'N': (W, H), 'E': (D, H), 'W': (D, H), 'T': (W, D), 'B': (W, D)}
        org = {'S': (X[0], Z[0]), 'N': (-X[1], Z[0]), 'E': (Y[0], Z[0]), 'W': (-Y[1], Z[0]), 'T': (X[0], Y[0]), 'B': (X[0], -Y[1])}

        def sw(ps):
            return [sway(p) for p in ps] if sway else None
        for f, q in FACES.items():
            if has[f]:
                p = [P(AXIS[f], *c) for c in q]
                s.emit(p, spec(f), [st(f, c) for c in p], ext[f], org[f], NORMAL[f], rnd, sw(p), ao)
        if b <= 0:
            return

        def strip(fs, ps, ns):
            q = newell(ps)
            out = tuple(sum(NORMAL[f][t] for f in fs) for t in range(3))
            if _dot(q, out) < 0:
                ps, ns = ps[::-1], ns[::-1]
            sp = spec(fs[0])
            if sp.palette:
                e = sp.edge()
                sp = Rect(sp.mat, e[0], e[1], e[0], e[1], True)
                s.emit(ps, sp, [(0., 0.)] * len(ps), (1., 1.), (0, 0), ns, rnd, sw(ps), ao)
            else:
                s.emit(ps, sp, [st(fs[0], c) for c in ps], ext[fs[0]], org[fs[0]], ns, rnd, sw(ps), ao)
        N = NORMAL
        for i in (0, 1):
            for j in (0, 1):
                f, g = fx[i], fy[j]
                if has[f] and has[g]:
                    strip((g, f), [P(1, i, j, 0), P(0, i, j, 0), P(0, i, j, 1), P(1, i, j, 1)], [N[g], N[f], N[f], N[g]])
                f, g = fx[i], fz[j]
                if has[f] and has[g]:
                    strip((f, g), [P(0, i, 0, j), P(2, i, 0, j), P(2, i, 1, j), P(0, i, 1, j)], [N[f], N[g], N[g], N[f]])
                f, g = fy[i], fz[j]
                if has[f] and has[g]:
                    strip((f, g), [P(1, 0, i, j), P(2, 0, i, j), P(2, 1, i, j), P(1, 1, i, j)], [N[f], N[g], N[g], N[f]])
                for l in (0, 1):
                    f, g, h = fx[i], fy[j], fz[l]
                    if has[f] and has[g] and has[h]:
                        strip((g, f, h), [P(0, i, j, l), P(1, i, j, l), P(2, i, j, l)], [N[f], N[g], N[h]])

    def bx(s, cx, cy, z0, w, d, h, m, bev=0., skip='B', **kw):
        """以底面中心定位的盒子，默认不出底面。"""
        s.box(cx - w / 2, cy - d / 2, z0, cx + w / 2, cy + d / 2, z0 + h, m, bev, skip, **kw)

    # ---- 放样：一串环之间连四边形，法线按夹角自动圆滑
    def loft(s, rings, m, close=True, thr=42., rnd=0., sway=None, ao=1., keep=False, org=0., uvfn=None):
        if not keep:
            s.new()
        R, n = len(rings), len(rings[0])
        J = n if close else n - 1
        cos = math.cos(math.radians(thr))
        F = [[None] * J for _ in range(R - 1)]
        for i in range(R - 1):
            for j in range(J):
                q = (rings[i][j], rings[i][(j + 1) % n], rings[i + 1][(j + 1) % n], rings[i + 1][j])
                a = _crs(_sub(q[2], q[0]), _sub(q[3], q[1]))
                F[i][j] = _nrm(a) if _dot(a, a) > 1e-16 else None
        sl = [0.]
        best = max(range(R), key=lambda i: sum(math.dist(rings[i][j], rings[i][(j + 1) % n]) for j in range(J)))
        for j in range(J):
            sl.append(sl[-1] + math.dist(rings[best][j], rings[best][(j + 1) % n]))
        jj = max(range(n), key=lambda j: sum(math.dist(rings[i][j], rings[i + 1][j]) for i in range(R - 1)))
        tl = [0.]
        for i in range(R - 1):
            tl.append(tl[-1] + math.dist(rings[i][jj], rings[i + 1][jj]))
        ext = (sl[-1], tl[-1])

        def corner(i, j, vi, vj):
            me = F[i][j]
            x = y = z = 0.
            for a in (vi - 1, vi):
                for b in (vj - 1, vj):
                    if close:
                        b %= J
                    if 0 <= a < R - 1 and 0 <= b < J and F[a][b] is not None and _dot(F[a][b], me) > cos:
                        x += F[a][b][0]; y += F[a][b][1]; z += F[a][b][2]
            return _nrm((x, y, z))
        for i in range(R - 1):
            sp = m[i] if isinstance(m, (list, tuple)) else m
            if sp is None:
                continue
            for j in range(J):
                if F[i][j] is None:
                    continue
                k = (j + 1) % n
                p = [rings[i][j], rings[i][k], rings[i + 1][k], rings[i + 1][j]]
                ns = [corner(i, j, i, j), corner(i, j, i, j + 1), corner(i, j, i + 1, j + 1), corner(i, j, i + 1, j)]
                st = [(sl[j], tl[i]), (sl[j + 1], tl[i]), (sl[j + 1], tl[i + 1]), (sl[j], tl[i + 1])]
                q = [t for t in range(4) if math.dist(p[t], p[t - 1]) > 1e-6]
                if len(q) < 3:
                    continue
                if uvfn:
                    st = [uvfn(p[t], ns[t]) for t in range(4)]
                s.emit([p[t] for t in q], sp, [st[t] for t in q], ext, (org, 0.), [ns[t] for t in q], rnd,
                       [sway(p[t]) for t in q] if sway else None, ao)

    def lathe(s, prof, cx, cy, m, seg=16, thr=42., z=0., **kw):
        """绕竖轴旋转，prof 是从下往上的 (r, z)。"""
        s.loft([[(cx + r * math.cos(TAU * j / seg), cy + r * math.sin(TAU * j / seg), z + h) for j in range(seg)] for r, h in prof],
               m, True, thr, **kw)

    def cyl(s, cx, cy, z0, z1, r, m, seg=16, r1=None, bev=0., top=True, bot=False, **kw):
        r1 = r if r1 is None else r1
        p = ([(0., z0)] if bot else []) + [(r, z0)] + ([(r1, z1 - bev), (r1 - bev, z1)] if bev else [(r1, z1)]) + ([(0., z1)] if top else [])
        s.lathe(p, cx, cy, m, seg, **kw)

    def lathe_y(s, cx, y, cz, prof, m, seg=16, thr=42., **kw):
        """绕水平轴（局部 Y）旋转，prof 是 (r, 朝观察者伸出多少)，从里到外。"""
        s.loft([[(cx + r * math.cos(TAU * j / seg), y - h, cz + r * math.sin(TAU * j / seg)) for j in range(seg)] for r, h in prof], m, True, thr, **kw)

    def cyl_y(s, cx, y, cz, r, d, m, face=None, seg=20, back=False, rnd=0.):
        """正面朝 -Y 的圆盘：正面在 y，往里厚 d；face 整格贴在正面。"""
        s.lathe_y(cx, y, cz, [(r, -d), (r, 0)], m, seg)
        q = circle(cx, cz, r, seg)
        s.emit([(a, y, b) for a, b in q], face or m, [(a - cx + r, b - cz + r) for a, b in q], (2 * r, 2 * r), nrm=(0., -1., 0.), rnd=rnd)
        if back:
            s.emit([(a, y + d, b) for a, b in q[::-1]], m, nrm=(0., 1., 0.))

    def tube(s, path, r, m, seg=8, closed=False, caps=True, thr=42., **kw):
        """圆管沿空间折线。"""
        n = len(path)
        T = []
        for i in range(n):
            a = path[i - 1] if (i or closed) else path[i]
            b = path[(i + 1) % n] if (i < n - 1 or closed) else path[i]
            T.append(_nrm(_sub(b, a)))
        u = _crs((0., 0., 1.), T[0]) if abs(T[0][2]) < .95 else (1., 0., 0.)
        u = _nrm(_sub(u, _mul(T[0], _dot(u, T[0]))))
        rings = []
        def turn(u, a, b):                           # 把 a 方向转到 b 方向的最小旋转带着 u 走；只做投影的话急弯处截面会翻面
            w, c = _crs(a, b), _dot(a, b)
            return u if c < -.999 else _add(_add(_mul(u, c), _crs(w, u)), _mul(w, _dot(w, u) / (1 + c)))
        for i in range(n):
            u = turn(u, T[i - 1], T[i]) if i else u
            u = _nrm(_sub(u, _mul(T[i], _dot(u, T[i]))))
            v = _crs(T[i], u)
            q = r[i] if isinstance(r, (list, tuple)) else r
            rings.append([_add(path[i], _add(_mul(u, q * math.cos(TAU * j / seg)), _mul(v, q * math.sin(TAU * j / seg)))) for j in range(seg)])
            if i == 0:
                u0, v0 = u, v
        if closed:                                   # 绕一圈回来截面可能转了角度，错开几格接上，免得拧麻花
            u = turn(u, T[-1], T[0])
            j = round(math.atan2(_dot(u, v0), _dot(u, u0)) / TAU * seg) % seg
            rings.append(rings[0][j:] + rings[0][:j])
        elif caps:
            rings = [[path[0]] * seg] + rings + [[path[-1]] * seg]
        s.loft(rings, m, True, thr, **kw)

    def bar(s, path, w, h, m, up=None, closed=False, bev=0., caps=True, **kw):
        """矩形截面沿空间折线：w 是横向宽，h 是沿 up 方向的高。up 可以是函数或向量。"""
        n = len(path)
        rings = []
        for i in range(n):
            a = path[i - 1] if (i or closed) else path[i]
            b = path[(i + 1) % n] if (i < n - 1 or closed) else path[i]
            t = _nrm(_sub(b, a))
            q = up(path[i]) if callable(up) else (up or (0., 0., 1.))
            q = _nrm(_sub(q, _mul(t, _dot(q, t))))
            l = _crs(q, t)
            sec = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)] if not bev else \
                [(-w / 2 + bev, -h / 2), (w / 2 - bev, -h / 2), (w / 2, -h / 2 + bev), (w / 2, h / 2 - bev), (w / 2 - bev, h / 2), (-w / 2 + bev, h / 2), (-w / 2, h / 2 - bev), (-w / 2, -h / 2 + bev)]
            rings.append([_add(path[i], _add(_mul(l, x), _mul(q, y))) for x, y in sec])
        if closed:
            rings.append(rings[0])
        s.loft(rings, m, True, 30., **kw)
        if caps and not closed:
            s.emit(rings[0][::-1], m if not isinstance(m, (list, tuple)) else m[0], **{k: v for k, v in kw.items() if k in ('rnd', 'ao')})
            s.emit(rings[-1], m if not isinstance(m, (list, tuple)) else m[0], **{k: v for k, v in kw.items() if k in ('rnd', 'ao')})

    def sweep(s, path, prof, m, closed=False, thr=30., caps=False, z=0., **kw):
        """断面沿平面折线扫。prof 是 (向右侧偏移, 高)，从外侧底往上、越过顶、到内侧往下。"""
        n = len(path)
        rows = [[(x, y, z + h) for x, y in offset(path, o, closed)] for o, h in prof]
        s.loft(rows, m, closed, thr, **kw)
        if caps and not closed:
            sp = m[0] if isinstance(m, (list, tuple)) else m
            s.emit([r[0] for r in rows], sp)
            s.emit([r[-1] for r in rows][::-1], sp)

    def prism(s, poly, z0, z1, m, top=None, bev=0., bot=False, thr=30., side=True, **kw):
        """平面多边形（逆时针）拉高。"""
        s.new()
        n = len(poly)
        ring = [(x, y) for x, y in poly]
        rows = [[(x, y, z0) for x, y in ring]]
        if bev:
            inner = offset(ring, -bev, True)
            rows += [[(x, y, z1 - bev) for x, y in ring], [(x, y, z1) for x, y in inner]]
        else:
            inner = ring
            rows += [[(x, y, z1) for x, y in ring]]
        if side:
            s.loft(rows, m, True, thr, keep=True, **kw)
        ex = {k: v for k, v in kw.items() if k in ('rnd', 'ao')}
        s.emit([(x, y, z1) for x, y in inner], top or m, **ex)
        if bot:
            s.emit([(x, y, z0) for x, y in ring][::-1], m, **ex)

    # ---- 立面（局部：面朝 -Y，x 向右，z 向上，y 往里）
    def wall(s, x0, x1, z0, z1, m, opens=(), y=0., reveal=None, zref=None, ao=1.):
        """带洞口的墙。opens：(x0, z0, x1, z1, 深)。条带贴图按条带高自动分段。"""
        s.new()
        eps = 1e-5
        xs = {x0, x1} | {v for o in opens for v in (o[0], o[2]) if x0 < v < x1}
        zs = {z0, z1} | {v for o in opens for v in (o[1], o[3]) if z0 < v < z1}
        step = getattr(m, 'h', None)
        ref = z0 if zref is None else zref
        if step:
            q = ref
            while q < z1:
                if z0 + eps < q < z1 - eps:
                    zs.add(q)
                q += step
        def uniq(v):
            v = sorted(v)
            return [a for i, a in enumerate(v) if i == 0 or a - v[i - 1] > 1e-4]
        xs, zs = uniq(xs), uniq(zs)
        for a, b in zip(zs, zs[1:]):
            for c, d in zip(xs, xs[1:]):
                mx, mz = (c + d) / 2, (a + b) / 2
                if any(o[0] < mx < o[2] and o[1] < mz < o[3] for o in opens):
                    continue
                if step:
                    base = ref + math.floor((mz - ref) / step) * step
                    st, ext = [(c - x0, a - base), (d - x0, a - base), (d - x0, b - base), (c - x0, b - base)], (x1 - x0, step)
                else:
                    st, ext = [(c - x0, a - z0), (d - x0, a - z0), (d - x0, b - z0), (c - x0, b - z0)], (x1 - x0, z1 - z0)
                s.emit([(c, y, a), (d, y, a), (d, y, b), (c, y, b)], m, st, ext, (x0, 0.), (0., -1., 0.), ao=ao)
        for o in opens:
            dep = o[4] if len(o) > 4 else .2
            if dep <= 0:
                continue
            r = reveal or m
            a, c, b, d = o[0], max(o[1] + (.004 if abs(o[1] - .12) < 1e-6 else 0.), z0), o[2], min(o[3], z1)      # 落地的洞口比地面高 4 毫米；只做这面墙高度内的一段
            if d - c < eps:
                continue
            s.emit([(a, y, c), (a, y + dep, c), (a, y + dep, d), (a, y, d)], r, nrm=(1., 0., 0.), ao=ao)
            s.emit([(b, y + dep, c), (b, y, c), (b, y, d), (b, y + dep, d)], r, nrm=(-1., 0., 0.), ao=ao)
            if o[3] <= z1 + eps:
                s.emit([(a, y + dep, d), (b, y + dep, d), (b, y, d), (a, y, d)], r, nrm=(0., 0., -1.), ao=ao)
            if o[1] > z0 + eps:
                s.emit([(a, y, c), (b, y, c), (b, y + dep, c), (a, y + dep, c)], r, nrm=(0., 0., 1.), ao=ao)

    def frame(s, x0, z0, x1, z1, y, fw, fd, m, nx=1, nz=1, mw=None, zs=None, xs=None, outer=False, back=False, keep=False):
        """窗框：外圈 + 分格条。y 是正面，往里厚 fd。zs/xs 直接给分格位置。"""
        if not keep:
            s.new()
        mw = mw or fw * .7
        a, c, b, d = x0 + fw, z0 + fw, x1 - fw, z1 - fw
        O = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
        I = [(a, c), (b, c), (b, d), (a, d)]
        T = [(0., 1.), (-1., 0.), (0., -1.), (1., 0.)]
        for i in range(4):
            j = (i + 1) % 4
            s.emit([(O[i][0], y, O[i][1]), (O[j][0], y, O[j][1]), (I[j][0], y, I[j][1]), (I[i][0], y, I[i][1])], m, nrm=(0., -1., 0.))
            s.emit([(I[i][0], y, I[i][1]), (I[j][0], y, I[j][1]), (I[j][0], y + fd, I[j][1]), (I[i][0], y + fd, I[i][1])], m, nrm=(T[i][0], 0., T[i][1]))
            if outer:
                s.emit([(O[j][0], y, O[j][1]), (O[i][0], y, O[i][1]), (O[i][0], y + fd, O[i][1]), (O[j][0], y + fd, O[j][1])], m, nrm=(-T[i][0], 0., -T[i][1]))
            if back:
                s.emit([(O[j][0], y + fd, O[j][1]), (O[i][0], y + fd, O[i][1]), (I[i][0], y + fd, I[i][1]), (I[j][0], y + fd, I[j][1])], m, nrm=(0., 1., 0.))
        g = '' if back else 'N'
        for x in (xs if xs is not None else [a + (b - a) * i / nx for i in range(1, nx)]):
            s.box(x - mw / 2, y + .004, c, x + mw / 2, y + fd, d, m, 0, 'TB' + g, keep=True)
        for z in (zs if zs is not None else [c + (d - c) * i / nz for i in range(1, nz)]):
            s.box(a, y + .008, z - mw / 2, b, y + fd, z + mw / 2, m, 0, 'EW' + g, keep=True)

    def pane(s, x0, z0, x1, z1, y, m, rnd=None, ao=1.):
        s.emit([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], m, [(0, 0), (1, 0), (1, 1), (0, 1)], (1, 1), nrm=(0., -1., 0.),
               rnd=s.r() if rnd is None else rnd, ao=ao)

    def glass(s, x0, z0, x1, z1, y, m, t=.02):
        """双面玻璃：两张背靠背的片。"""
        s.new()
        W, H = x1 - x0, z1 - z0
        q = [(0, 0), (W, 0), (W, H), (0, H)]
        s.emit([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], m, q, (W, H), (x0, z0), (0., -1., 0.))
        s.emit([(x1, y + t, z0), (x0, y + t, z0), (x0, y + t, z1), (x1, y + t, z1)], m, q, (W, H), (x0, z0), (0., 1., 0.))

    def quad2(s, p, m, t=.02, **kw):
        """任意四边形的双面薄片，往法线两侧各退 t/2。"""
        s.new()
        n = newell(p)
        a = [_add(c, _mul(n, t / 2)) for c in p]
        b = [_add(c, _mul(n, -t / 2)) for c in p][::-1]
        s.emit(a, m, **kw)
        s.emit(b, m, **kw)

    def sign(s, x0, z0, x1, z1, y, m, body=None, d=.12, bev=.02, rnd=None, back=None, frame=.04):
        """招牌：灯箱盒 + 正面图。正面在 y，盒子往里厚 d。"""
        if body is not None:
            s.box(x0 - frame, y + .012, z0 - frame, x1 + frame, y + d, z1 + frame, body, bev, '' if back is None else '')
        else:
            s.new()
        s.pane(x0, z0, x1, z1, y, m, rnd)
        if back is not None:
            q = [(0, 0), (1, 0), (1, 1), (0, 1)]
            s.emit([(x1, y + d + .012, z0), (x0, y + d + .012, z0), (x0, y + d + .012, z1), (x1, y + d + .012, z1)], back, q, (1, 1), nrm=(0., 1., 0.), rnd=s.r())

    # ---- 立体字
    def text(s, body, h, d, m, side=None, x=0., z=0., y=0., align='C', gap=0., bold=True, vertical=False, res=2):
        """正面朝 -Y 的立体字，h 是字高（汉字全角高），返回宽。"""
        import bpy
        key = (body, res)
        if key not in s._txt:
            f = bpy.data.fonts.get('sp_cjk') or bpy.data.fonts.load('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc')
            f.name = 'sp_cjk'
            out = []
            for ch in body:
                if ch == ' ':
                    out.append(None)
                    continue
                cu = bpy.data.curves.new('t', 'FONT')
                cu.body, cu.font, cu.size, cu.extrude, cu.resolution_u = ch, f, 1., .5, res
                ob = bpy.data.objects.new('t', cu)
                bpy.context.scene.collection.objects.link(ob)
                bpy.context.view_layer.update()
                me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
                vs = [tuple(v.co) for v in me.vertices]
                fs = [(tuple(p.vertices), tuple(p.normal)) for p in me.polygons]
                adv = max(v[0] for v in vs)
                out.append((vs, fs, min(v[0] for v in vs), adv, min(v[1] for v in vs), max(v[1] for v in vs)))
                bpy.data.objects.remove(ob); bpy.data.curves.remove(cu); bpy.data.meshes.remove(me)
            s._txt[key] = out
        G = s._txt[key]
        # Blender 按字体整体边界缩放：这套字体一个字身等于 0.3503 单位（用「口镜站」和 PIL 的字形边界对出来的）
        em = .3503
        k = h / em
        wide = [any(ord(c) > 0x2e7f for c in ch) for ch in body]
        adv = [(1.0 * h + gap) if w else ((g[3] - g[2]) * k + h * .1 + gap if g else h * .3) for g, w in zip(G, wide)]
        W = sum(adv) - gap
        cur = x - (W / 2 if align == 'C' else 0 if align == 'L' else W)
        cz = z
        s.new()
        for g, a, w in zip(G, adv, wide):
            if g is None:
                cur += a
                continue
            vs, fs, l, r, lo, hi = g
            ox = cur + ((h - (r - l) * k) / 2 if w else h * .05) - l * k
            oz = cz + (h - (hi - lo) * k) / 2 - lo * k if w else cz + h * .13
            if vertical:
                ox = x - (r - l) * k / 2 - l * k
            for idx, n in fs:
                if n[2] < -.5:
                    continue
                p = [(ox + vs[i][0] * k, y - (vs[i][2] + .5) * d, oz + vs[i][1] * k) for i in idx]
                front = n[2] > .5
                nn = (n[0], -n[2], n[1])
                sp = m if front else (side or m)
                s.emit(p, sp, [(q[0] - cur, q[2] - cz) for q in p], (max(a, h), h), nrm=nn, rnd=.5)
            if vertical:
                cz -= h + gap
            else:
                cur += a
        return W

    # ---- 植物片
    def card(s, x, y, z, w, h, yaw, m, tilt=0., sway=(0., 1.), nrm=(0., 0., 1.), ao=(.72, 1.), both=True):
        """竖着的一片（双面、法线朝上），底边在 (x,y,z)。"""
        a = math.radians(yaw)
        dx, dy = math.cos(a) * w / 2, math.sin(a) * w / 2
        ox, oy = -math.sin(a) * math.sin(math.radians(tilt)) * h, math.cos(a) * math.sin(math.radians(tilt)) * h
        hz = h * math.cos(math.radians(tilt))
        p = [(x - dx, y - dy, z), (x + dx, y + dy, z), (x + dx + ox, y + dy + oy, z + hz), (x - dx + ox, y - dy + oy, z + hz)]
        q = [(0, 0), (1, 0), (1, 1), (0, 1)]
        sw = [sway[0], sway[0], sway[1], sway[1]]
        o = [ao[0], ao[0], ao[1], ao[1]]
        s.emit(p, m, q, (1, 1), nrm=nrm, sway=sw, ao=o, chk=False)
        if both:                         # 背面单独记一面，焊点时不和正面并在一起
            s.side = 1
            s.emit(p[::-1], m, q[::-1], (1, 1), nrm=nrm, sway=sw[::-1], ao=o[::-1], chk=False)
            s.side = 0


def planar(pts):
    n = newell(pts)
    e = _nrm(_sub(pts[1], pts[0]))
    if abs(n[2]) < .7:               # 竖直面：t 轴尽量朝上
        e = _nrm(_crs((0., 0., 1.), n))
    f = _crs(n, e)
    q = [(_dot(_sub(p, pts[0]), e), _dot(_sub(p, pts[0]), f)) for p in pts]
    a, b = min(c[0] for c in q), min(c[1] for c in q)
    q = [(c[0] - a, c[1] - b) for c in q]
    return q, (max(c[0] for c in q), max(c[1] for c in q))


def convex(pts):
    n = newell(pts)
    k = len(pts)
    for i in range(k):
        a, b, c = pts[i - 2], pts[i - 1], pts[i]
        if _dot(_crs(_sub(b, a), _sub(c, b)), n) < -1e-7:
            return False
    return True


def _order(W, t, n):
    a, b, c = (W[i] for i in t)
    return t if _dot(_crs(_sub(b, a), _sub(c, a)), n) > 0 else (t[0], t[2], t[1])


# ---------------------------------------------------------------- 地面：把一叠多边形切成互不重叠的平面剖分
class Ground:
    def __init__(s):
        s.L, s.pts, s.lines = [], [], []

    def add(s, poly, m, z=.12, proj=None, skirt=None, name=''):
        """后加的压在先加的上面。m=None 表示挖空。z 可以是 f(x,y)。proj 见 _st。"""
        a = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(poly, poly[1:] + poly[:1]))
        s.L.append((poly if a > 0 else poly[::-1], m, z, proj, skirt, name))        # 一律逆时针，否则剖分会当成「外面」

    def scatter(s, pts):
        s.pts += pts

    def build(s, k, default_skirt):
        k.new()
        V, F = [], []
        for poly, *_ in s.L:
            F.append(list(range(len(V), len(V) + len(poly))))
            V += [Vector((round(x, 4), round(y, 4))) for x, y in poly]
        V += [Vector((round(x, 4), round(y, 4))) for x, y in s.pts]
        vo, _, fo, _, _, orig = mgeo.delaunay_2d_cdt(V, [], F, 1, 1e-4)
        P = [(v[0], v[1]) for v in vo]
        edges = {}

        def zed(l, p):
            z = s.L[l][2]
            return z(*p) if callable(z) else z
        for f, o in zip(fo, orig):
            if not o:
                continue
            l = max(o)
            m = s.L[l][1]
            f = list(f)
            a, b, c = (P[i] for i in f[:3])
            if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) < 0:
                f.reverse()
            for i in range(len(f)):
                edges.setdefault((min(f[i - 1], f[i]), max(f[i - 1], f[i])), []).append((l, f))
            if m is None:
                continue
            p = [(*P[i], zed(l, P[i])) for i in f]
            st, ext = s._st(s.L[l], [P[i] for i in f])
            flat = not callable(s.L[l][2])
            k.emit(p, m, st, ext, nrm=(0., 0., 1.) if flat else None)
        for (i, j), q in edges.items():
            if len(q) != 2 or q[0][0] == q[1][0] or s.L[q[0][0]][1] is None or s.L[q[1][0]][1] is None:
                continue
            a, b = P[i], P[j]
            za = [(zed(l, a), zed(l, b)) for l, _ in q]
            if abs(za[0][0] - za[1][0]) < 1e-3 and abs(za[0][1] - za[1][1]) < 1e-3:
                continue
            hi = 0 if sum(za[0]) > sum(za[1]) else 1
            lo = 1 - hi
            fl = q[hi][1]
            t = fl.index(i)
            if fl[(t + 1) % len(fl)] != j:       # 让 a→b 是高处三角形的逆时针边，墙面朝外
                i, j, a, b = j, i, b, a
                za = [(y, x) for x, y in za]
            h0, h1, l0, l1 = za[hi][0], za[hi][1], za[lo][0], za[lo][1]
            if h0 < l0 - 1e-4 or h1 < l1 - 1e-4:
                continue
            sk = s.L[q[hi][0]][4] or default_skirt
            q4 = [(*a, l0), (*b, l1), (*b, h1), (*a, h0)]
            q4 = [c for t, c in enumerate(q4) if math.dist(c, q4[t - 1]) > 1e-5]
            if len(q4) >= 3:
                n = (b[1] - a[1], a[0] - b[0], 0.)
                k.emit(q4, sk, nrm=_nrm(n))

    def _st(s, L, tri):
        """(s, t) 贴图坐标。proj：None 世界平铺；('polar',cx,cy,N) 绕圆心；('strip',ox,oy,dx,dy,w) 沿直线的条带；('ring',cx,cy,r0,w) 沿圆周的条带。"""
        pr, m = L[3], L[1]
        if pr is None:
            return tri, (1., 1.)
        if pr[0] == 'polar':
            _, cx, cy, N = pr
            c = math.atan2(sum(p[1] for p in tri) / 3 - cy, sum(p[0] for p in tri) / 3 - cx)
            out = []
            for x, y in tri:
                r = math.hypot(x - cx, y - cy)
                a = c if r < 1e-6 else c + (math.atan2(y - cy, x - cx) - c + math.pi) % TAU - math.pi
                out.append((a / TAU * N * m.per, r))
            return out, (1., 1.)
        if pr[0] == 'strip':
            _, ox, oy, dx, dy, w = pr
            return [((x - ox) * dx + (y - oy) * dy, (x - ox) * -dy + (y - oy) * dx) for x, y in tri], (1., w)
        if pr[0] == 'ring':
            _, cx, cy, r0, w = pr
            c = math.atan2(sum(p[1] for p in tri) / 3 - cy, sum(p[0] for p in tri) / 3 - cx)
            L_ = max(1, round(TAU * r0 / m.per)) * m.per
            return [((c + (math.atan2(y - cy, x - cx) - c + math.pi) % TAU - math.pi) / TAU * L_, math.hypot(x - cx, y - cy) - r0) for x, y in tri], (1., w)
        raise ValueError(pr)


# ---------------------------------------------------------------- 碰撞体
class Col:
    """与可见网格共用变换栈，只记三角形。"""
    def __init__(s, k):
        s.k, s.objs, s.cur = k, {'C_static': ([], (0., 0., 0.))}, 'C_static'

    @contextmanager
    def obj(s, name, pivot):
        s.objs[name] = ([], s.k.w(pivot))
        keep, s.cur = s.cur, name
        try:
            yield s
        finally:
            s.cur = keep

    def poly(s, pts):
        W = [s.k.w(p) for p in pts]
        if s.k.flip:
            W.reverse()
        for t in range(1, len(W) - 1):
            s.objs[s.cur][0].append((W[0], W[t], W[t + 1]))

    def box(s, x0, y0, z0, x1, y1, z1, skip='B'):
        X, Y, Z = (min(x0, x1), max(x0, x1)), (min(y0, y1), max(y0, y1)), (min(z0, z1), max(z0, z1))
        for f, q in FACES.items():
            if f not in skip:
                s.poly([(X[i], Y[j], Z[l]) for i, j, l in q])

    def prism(s, poly, z0, z1, top=True):
        n = len(poly)
        for i in range(n):
            a, b = poly[i], poly[(i + 1) % n]
            s.poly([(*a, z0), (*b, z0), (*b, z1), (*a, z1)])
        if top:
            for t in mgeo.tessellate_polygon([[Vector((x, y, 0)) for x, y in poly]]):
                a, b, c = (poly[i] for i in t)
                if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) < 0:
                    b, c = c, b
                s.poly([(*a, z1), (*b, z1), (*c, z1)])

    def path(s, path, w, z0, z1, closed=False):
        """沿折线的一道墙。"""
        r, l = offset(path, w / 2, closed), offset(path, -w / 2, closed)
        n = len(path)
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            s.poly([(*r[i], z0), (*r[j], z0), (*r[j], z1), (*r[i], z1)])
            s.poly([(*l[j], z0), (*l[i], z0), (*l[i], z1), (*l[j], z1)])
            s.poly([(*r[i], z1), (*r[j], z1), (*l[j], z1), (*l[i], z1)])
        if not closed:
            s.poly([(*l[0], z0), (*r[0], z0), (*r[0], z1), (*l[0], z1)])
            s.poly([(*r[-1], z0), (*l[-1], z0), (*l[-1], z1), (*r[-1], z1)])


# ---------------------------------------------------------------- layout.json
class Layout:
    def __init__(s, k):
        s.k = k
        s.d = {q: [] for q in ('spawns', 'doors', 'spots', 'stands', 'props', 'lamps', 'sounds', 'movers', 'areas')}
        s.nodes, s.edges = [], []

    def _p(s, p):
        x, y, z = s.k.w(p)
        return [round(x, 3), round(z, 3), round(y, 3)]

    def _yaw(s, d):
        """局部方向 → Unity 的 yaw（0 朝北，90 朝东）。"""
        if isinstance(d, str):
            d = {'N': (0, 1), 'S': (0, -1), 'E': (1, 0), 'W': (-1, 0)}[d]
        x, y, _ = s.k.wd(d)
        a = round(math.degrees(math.atan2(x, y)), 1) % 360
        return int(a) if a == int(a) else a

    def spot(s, id, kind, name, p, d):
        s.d['spots'].append(dict(id=id, kind=kind, name=name, pos=s._p(p), yaw=s._yaw(d)))

    def stand(s, p, d, pose='stand', who='any'):
        s.d['stands'].append(dict(pos=s._p(p), yaw=s._yaw(d), pose=pose, who=who))

    def prop(s, id, p, d='S', scale=1):
        """d 是道具正面（Blender -Y / Unity 里 yaw 0 对应朝北摆放时的正面）朝向，写成 Unity yaw。"""
        s.d['props'].append(dict(id=id, pos=s._p(p), yaw=s._yaw(d), scale=scale))

    def lamp(s, p, color='#FFD9A0', range=7, kind='street'):
        s.d['lamps'].append(dict(pos=s._p(p), color=color, range=range, kind=kind))

    def sound(s, kind, p, radius):
        s.d['sounds'].append(dict(kind=kind, pos=s._p(p), radius=radius))

    def mover(s, obj, kind, axis, amount, seconds, on, **kw):
        x, y, z = s.k.wd(axis)
        s.d['movers'].append(dict(object=obj, kind=kind, axis=[round(x, 4) + 0., round(z, 4) + 0., round(y, 4) + 0.], amount=amount, seconds=seconds, on=on, **kw))

    def node(s, x, y, z=.12):
        s.nodes.append([round(x, 3), round(z, 3), round(y, 3)])
        return len(s.nodes) - 1

    def edge(s, a, b, w):
        s.edges.append([a, b, w])
