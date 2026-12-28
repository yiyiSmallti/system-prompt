# -*- coding: utf-8 -*-
"""几何内核：所有零件先进列表，最后一次写成网格。

立面坐标系：站在街上看，+X 向右，+Z 向上，-Y 朝外（朝看的人）。
面一律从外面看逆时针。材质、贴图位置由贴图登记表的条目名决定。
"""
import math
import random
import zlib
from contextlib import contextmanager
from math import atan2, cos, floor, hypot, pi, sin, sqrt, tau

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import tessellate_polygon

GROUND = .12
MATS = ['M_Wall', 'M_Paint', 'M_Ground', 'M_Window', 'M_Glass', 'M_Roof', 'M_Show', 'M_Sign', 'M_Sign2', 'M_Screen', 'M_Lamp', 'M_Leaf']
MI = {m: i for i, m in enumerate(MATS)}
LIT = {MI[m] for m in ('M_Window', 'M_Show', 'M_Sign', 'M_Sign2', 'M_Screen', 'M_Lamp')}
IDENT = (1., 0., 0., 0., 0., 1., 0., 0., 0., 0., 1., 0.)


def mul(a, b):
    return (a[0] * b[0] + a[1] * b[4] + a[2] * b[8], a[0] * b[1] + a[1] * b[5] + a[2] * b[9], a[0] * b[2] + a[1] * b[6] + a[2] * b[10],
            a[0] * b[3] + a[1] * b[7] + a[2] * b[11] + a[3],
            a[4] * b[0] + a[5] * b[4] + a[6] * b[8], a[4] * b[1] + a[5] * b[5] + a[6] * b[9], a[4] * b[2] + a[5] * b[6] + a[6] * b[10],
            a[4] * b[3] + a[5] * b[7] + a[6] * b[11] + a[7],
            a[8] * b[0] + a[9] * b[4] + a[10] * b[8], a[8] * b[1] + a[9] * b[5] + a[10] * b[9], a[8] * b[2] + a[9] * b[6] + a[10] * b[10],
            a[8] * b[3] + a[9] * b[7] + a[10] * b[11] + a[11])


def place(x=0, y=0, z=0, rz=0, rx=0, ry=0, sc=1.):
    """先缩放，再绕 X、Y、Z 转（度），最后平移。"""
    m = IDENT
    if sc != 1.:
        sx, sy, sz = (sc, sc, sc) if isinstance(sc, (int, float)) else sc
        m = (sx, 0, 0, 0, 0, sy, 0, 0, 0, 0, sz, 0)
    if rx:
        c, s = cos(math.radians(rx)), sin(math.radians(rx))
        m = mul((1, 0, 0, 0, 0, c, -s, 0, 0, s, c, 0), m)
    if ry:
        c, s = cos(math.radians(ry)), sin(math.radians(ry))
        m = mul((c, 0, s, 0, 0, 1, 0, 0, -s, 0, c, 0), m)
    if rz:
        c, s = cos(math.radians(rz)), sin(math.radians(rz))
        m = mul((c, -s, 0, 0, s, c, 0, 0, 0, 0, 1, 0), m)
    return (m[0], m[1], m[2], m[3] + x, m[4], m[5], m[6], m[7] + y, m[8], m[9], m[10], m[11] + z)


def sub(a, b):
    return a[0] - b[0], a[1] - b[1], a[2] - b[2]


def cross(a, b):
    return a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def unit(a):
    l = sqrt(dot(a, a)) or 1.
    return a[0] / l, a[1] / l, a[2] / l


def lerp(a, b, t):
    return a + (b - a) * t


def arcpts(cx, cz, r, a0, a1, n, rz=None):
    """圆弧上的点，角度制，逆时针；rz 不同就是椭圆。"""
    rz = r if rz is None else rz
    return [(cx + r * cos(math.radians(lerp(a0, a1, i / n))), cz + rz * sin(math.radians(lerp(a0, a1, i / n)))) for i in range(n + 1)]


def rrect(x0, z0, x1, z1, r, n=3):
    r = min(r, (x1 - x0) / 2 - 1e-4, (z1 - z0) / 2 - 1e-4)
    return arcpts(x1 - r, z0 + r, r, -90, 0, n) + arcpts(x1 - r, z1 - r, r, 0, 90, n) + arcpts(x0 + r, z1 - r, r, 90, 180, n) + arcpts(x0 + r, z0 + r, r, 180, 270, n)


def ngon(cx, cz, r, n, a0=0):
    return [(cx + r * cos(math.radians(a0 + 360 * i / n)), cz + r * sin(math.radians(a0 + 360 * i / n))) for i in range(n)]


def starpts(cx, cz, r, inner=.45, n=5, a0=90):
    return [(cx + (r if i % 2 == 0 else r * inner) * cos(math.radians(a0 + 180 * i / n)), cz + (r if i % 2 == 0 else r * inner) * sin(math.radians(a0 + 180 * i / n))) for i in range(2 * n)]


def area2(p):
    return sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))


def ccw(p):
    return list(p) if area2(p) > 0 else list(p)[::-1]


def inset(p, d):
    """多边形整体向内收 d（逆时针；简单形状用）。"""
    out, n = [], len(p)
    for i in range(n):
        a, b, c = p[i - 1], p[i], p[(i + 1) % n]
        u, v = (b[0] - a[0], b[1] - a[1]), (c[0] - b[0], c[1] - b[1])
        lu, lv = hypot(*u) or 1, hypot(*v) or 1
        n1, n2 = (-u[1] / lu, u[0] / lu), (-v[1] / lv, v[0] / lv)
        k = 1 + n1[0] * n2[0] + n1[1] * n2[1]
        k = max(k, .35)
        out.append((b[0] + (n1[0] + n2[0]) / k * d, b[1] + (n1[1] + n2[1]) / k * d))
    return out


class Entry:
    __slots__ = ('mat', 'rect', 'strip', 'v', 'h', 'per', 'flat', 'mid', 'key')

    def __init__(s, key, e):
        s.key, s.mat, s.strip = key, MI[e['mat']], 'v' in e
        s.v, s.h, s.per = e.get('v'), e.get('h'), e.get('periodic')
        s.rect = tuple(e['rect']) if 'rect' in e else None
        s.flat = key[:2] in ('c:', 'l:') or (key[:4] == 'sh:g' and key not in ('sh:goodsrow', 'sh:gyu'))
        if s.rect:
            u0, v0, u1, v1 = s.rect
            if s.flat:                                    # 纯色块：只取中间，避免缩小后渗到邻居
                s.rect = (lerp(u0, u1, .3), lerp(v0, v1, .3), lerp(u0, u1, .7), lerp(v0, v1, .7))
            s.mid = ((u0 + u1) / 2, (v0 + v1) / 2)


class Kernel:
    def __init__(s):
        s.reg = {}
        s.reset()

    def reset(s):
        s.P, s.F, s.U, s.Mt, s.Gs, s.Bs, s.Sm, s.Ob, s.Tg = [], [], [], [], [], [], [], [], []
        s.m, s.neg = IDENT, False
        s.objs, s.oi, s.pivot = ['V'], 0, {}
        s.tags, s.ti = ['-'], 0
        s.held = None
        s.lod = 0                        # 细节级别：0 临街，1 外圈和屋顶，2 天井
        s.rng = random.Random(1)
        s.sol = []                       # 静态碰撞面（世界坐标多边形）
        s.solm = {}                      # 活动碰撞体
        s.far = []                       # 远景简模的卡片
        s.lamps, s.info = [], {}
        s.colour = 0

    def load(s, reg):
        s.reg = {k: Entry(k, e) for k, e in reg.items()}
        s.reg['glass'] = Entry('glass', dict(mat='M_Glass', v=[0, 1], h=2., periodic=True))
        s.reg['roofpane'] = Entry('roofpane', dict(mat='M_Roof', v=[0, 1], h=2., periodic=True))

    def asp(s, key):
        """图集里这一格的宽高比（按像素）。"""
        r = s.reg[key].rect
        return (r[2] - r[0]) / (r[3] - r[1])

    # ---------- 变换、分组 ----------
    @contextmanager
    def at(s, x=0, y=0, z=0, rz=0, rx=0, ry=0, sc=1., mat=None):
        keep = s.m, s.neg
        s.m = mul(s.m, mat or place(x, y, z, rz, rx, ry, sc))
        m = s.m
        s.neg = (m[0] * (m[5] * m[10] - m[6] * m[9]) - m[1] * (m[4] * m[10] - m[6] * m[8]) + m[2] * (m[4] * m[9] - m[5] * m[8])) < 0
        try:
            yield s
        finally:
            s.m, s.neg = keep

    def edge(s, p0, p1, z=GROUND):
        """立面：p0 是从外面看的左下角，p1 是右下角。"""
        return s.at(p0[0], p0[1], z, math.degrees(atan2(p1[1] - p0[1], p1[0] - p0[0])))

    @contextmanager
    def world(s):
        keep = s.m, s.neg
        s.m, s.neg = IDENT, False
        try:
            yield s
        finally:
            s.m, s.neg = keep

    @contextmanager
    def tag(s, name):
        keep = s.ti, s.rng
        if name not in s.tags:
            s.tags.append(name)
        s.ti, s.rng = s.tags.index(name), random.Random(zlib.crc32(name.encode()))
        try:
            yield s.rng
        finally:
            s.ti, s.rng = keep

    @contextmanager
    def detail(s, lod):
        keep = s.lod
        s.lod = lod
        try:
            yield s
        finally:
            s.lod = keep

    @contextmanager
    def obj(s, name, x=0, y=0, z=0):
        """会动的零件，单独成对象；(x,y,z) 是转轴在当前坐标系里的位置。"""
        assert name.startswith('A_') and name not in s.objs, name
        keep = s.oi
        s.objs.append(name)
        s.oi = len(s.objs) - 1
        s.pivot[name] = s.to(x, y, z)
        try:
            yield s
        finally:
            s.oi = keep

    @contextmanager
    def one(s, b=None):
        """里面的发光面共用一个随机数（同一块招牌、同一扇窗）。"""
        keep = s.held
        s.held = s.rng.random() if b is None else b
        try:
            yield s
        finally:
            s.held = keep

    def to(s, x, y, z):
        m = s.m
        return m[0] * x + m[1] * y + m[2] * z + m[3], m[4] * x + m[5] * y + m[6] * z + m[7], m[8] * x + m[9] * y + m[10] * z + m[11]

    def dir(s, x, y, z):
        m = s.m
        return unit((m[0] * x + m[1] * y + m[2] * z, m[4] * x + m[5] * y + m[6] * z, m[8] * x + m[9] * y + m[10] * z))

    # ---------- 最底层 ----------
    def _verts(s, pts):
        m0, m1, m2, m3, m4, m5, m6, m7, m8, m9, m10, m11 = s.m
        base = len(s.P)
        s.P.extend((m0 * x + m1 * y + m2 * z + m3, m4 * x + m5 * y + m6 * z + m7, m8 * x + m9 * y + m10 * z + m11) for x, y, z in pts)
        return base

    def built(s):
        """当前标签下已经摆出来的顶点。"""
        return [s.P[i] for f, t in zip(s.F, s.Tg) if t == s.ti for i in f]

    def _emit(s, idx, uvs, mat, g=0, smooth=False):
        if s.neg:
            idx, uvs = idx[::-1], uvs[::-1]
            if g:
                g = g[::-1]
        s.F.append(idx)
        s.U.append(uvs)
        s.Mt.append(mat)
        s.Gs.append(g)
        s.Bs.append(s.held if s.held is not None else (s.rng.random() if mat in LIT else .5))
        s.Sm.append(smooth)
        s.Ob.append(s.oi)
        s.Tg.append(s.ti)

    def face(s, pts, uvs, mat, g=0, smooth=False):
        b = s._verts(pts)
        s._emit(tuple(range(b, b + len(pts))), tuple(uvs), mat, g, smooth)

    # ---------- 平面 ----------
    def quad(s, a, b, c, d, t, part=None, g=0, zr=None):
        """a 左下 b 右下 c 右上 d 左上。part=(x0,z0,x1,z1) 只取这一格的一部分。"""
        e = s.reg[t]
        if e.strip:
            return s.poly((a, b, c, d), t, zr=zr, g=g)
        u0, v0, u1, v1 = e.rect
        if part:
            u0, v0, u1, v1 = lerp(u0, u1, part[0]), lerp(v0, v1, part[1]), lerp(u0, u1, part[2]), lerp(v0, v1, part[3])
        s.face((a, b, c, d), ((u0, v0), (u1, v0), (u1, v1), (u0, v1)), e.mat, g)

    def tri(s, a, b, c, t):
        e = s.reg[t]
        if e.strip:
            return s.poly((a, b, c), t)
        s.face((a, b, c), (e.mid,) * 3, e.mat)

    def poly(s, pts, t, zr=None, g=0, su=None, box=None):
        """任意凸多边形。带状贴图按局部坐标投影；su=(ux,uy,uz) 指定横向；box 是整格贴图的投影范围。"""
        e = s.reg[t]
        n = cross(sub(pts[1], pts[0]), sub(pts[2], pts[0]))
        if len(pts) > 3 and dot(n, n) < 1e-12:
            n = cross(sub(pts[2], pts[0]), sub(pts[3], pts[0]))
        n = unit(n)
        if su:
            sv = cross(n, su)
            uv = [(dot(p, su), dot(p, sv)) for p in pts]
        elif abs(n[2]) > .72:
            uv = [(p[0], p[1]) for p in pts]
        elif abs(n[1]) >= abs(n[0]):
            uv = [(p[0], p[2]) for p in pts]
        else:
            uv = [(p[1], p[2]) for p in pts]
        if not e.strip:
            if e.flat:
                return s.face(pts, (e.mid,) * len(pts), e.mat, g)
            x0, z0, x1, z1 = box or (min(p[0] for p in uv), min(p[1] for p in uv), max(p[0] for p in uv), max(p[1] for p in uv))
            r = e.rect
            return s.face(pts, [(lerp(r[0], r[2], (p[0] - x0) / (x1 - x0)), lerp(r[1], r[3], (p[1] - z0) / (z1 - z0))) for p in uv], e.mat, g)
        v0, v1 = e.v
        if e.mat in (MI['M_Glass'], MI['M_Roof']):       # 可以双向平铺的小图
            return s.face(pts, [(p[0] / e.h, p[1] / e.h) for p in uv], e.mat, g)
        lo, hi = min(p[1] for p in uv), max(p[1] for p in uv)
        if not e.per:
            z0, z1 = zr or (lo, hi)
            return s.face(pts, [(p[0] / 8, lerp(v0, v1, (p[1] - z0) / max(z1 - z0, 1e-6))) for p in uv], e.mat, g)
        k0, k1 = floor(lo / e.h + 1e-4), math.ceil(hi / e.h - 1e-4)
        for k in range(k0, max(k1, k0 + 1)):
            a, b = k * e.h, (k + 1) * e.h
            part = [(p, q) for p, q in zip(pts, uv)]
            for lim, sg in ((a, 1), (b, -1)):
                out = []
                for i in range(len(part)):
                    (p, q), (p2, q2) = part[i], part[(i + 1) % len(part)]
                    d, d2 = (q[1] - lim) * sg, (q2[1] - lim) * sg
                    if d >= -1e-6:
                        out.append((p, q))
                    if (d > 1e-6 and d2 < -1e-6) or (d < -1e-6 and d2 > 1e-6):
                        f = d / (d - d2)
                        out.append((tuple(lerp(p[j], p2[j], f) for j in range(3)), tuple(lerp(q[j], q2[j], f) for j in range(2))))
                part = out
                if len(part) < 3:
                    break
            if len(part) >= 3:
                s.face([p for p, _ in part], [(q[0] / 8, lerp(v0, v1, min(1., max(0., (q[1] - a) / e.h)))) for _, q in part], e.mat, 0)

    # ---------- 盒子 ----------
    def box(s, x0, y0, z0, x1, y1, z1, t, faces='fblrt', c=0., zr=None):
        """faces：f 前 b 后 l 左 r 右 t 上 d 下。相邻两面都在时，中间倒角 c。t 可以是按面分的字典。"""
        lo, hi = (x0, y0, z0), (x1, y1, z1)
        code = {'l': (0, -1), 'r': (0, 1), 'f': (1, -1), 'b': (1, 1), 'd': (2, -1), 't': (2, 1)}
        have = {code[f]: f for f in faces}
        get = (lambda f: t.get(f, t.get('*'))) if isinstance(t, dict) else (lambda f: t)
        c = 0 if s.lod > 1 else min(c, (x1 - x0) * .45, (y1 - y0) * .45, (z1 - z0) * .45)

        def pt(sg, ax):
            p = []
            for i in range(3):
                e = hi[i] if sg[i] > 0 else lo[i]
                if i != ax and c and (i, sg[i]) in have:
                    e -= sg[i] * c
                p.append(e)
            return tuple(p)
        order = {(1, -1): ((-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)), (1, 1): ((1, 1, -1), (-1, 1, -1), (-1, 1, 1), (1, 1, 1)),
                 (0, -1): ((-1, 1, -1), (-1, -1, -1), (-1, -1, 1), (-1, 1, 1)), (0, 1): ((1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)),
                 (2, 1): ((-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)), (2, -1): ((-1, 1, -1), (1, 1, -1), (1, -1, -1), (-1, -1, -1))}
        for k, f in have.items():
            s.quad(*(pt(q, k[0]) for q in order[k]), get(f), zr=zr)
        if not c:
            return
        edge = t if isinstance(t, str) else t.get('e', t.get('*') or next(iter(t.values())))
        if s.reg[edge].strip:
            edge = {'M_Wall': 'c:cream'}.get(MATS[s.reg[edge].mat], 'c:gray2')
        for a in range(3):
            for b in range(a + 1, 3):
                e = 3 - a - b
                for sa in (-1, 1):
                    for sb in (-1, 1):
                        if (a, sa) in have and (b, sb) in have:
                            q = [0, 0, 0]
                            q[a], q[b] = sa, sb
                            m, n = q[:], q[:]
                            m[e], n[e] = -1, 1
                            pts = [pt(m, a), pt(n, a), pt(n, b), pt(m, b)]
                            out = [0, 0, 0]
                            out[a], out[b] = sa, sb
                            if dot(cross(sub(pts[1], pts[0]), sub(pts[2], pts[0])), out) < 0:
                                pts.reverse()
                            s.quad(*pts, edge)
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    if (0, sx) in have and (1, sy) in have and (2, sz) in have:
                        q = (sx, sy, sz)
                        pts = [pt(q, 0), pt(q, 1), pt(q, 2)]
                        if dot(cross(sub(pts[1], pts[0]), sub(pts[2], pts[0])), q) < 0:
                            pts.reverse()
                        s.tri(*pts, edge)

    # ---------- 曲面 ----------
    def rings(s, rings, t, closed=True, smooth=True, colour=None, uvfit=False, gfun=None):
        """一串同点数的环，沿轴从下往上、每环从轴尖看逆时针 → 面朝外。colour(i,j) 可以逐格换色。"""
        n = len(rings[0])
        base = s._verts([p for r in rings for p in r]) if smooth else 0
        e = s.reg[t]
        cols = n if closed else n - 1
        for i in range(len(rings) - 1):
            for j in range(cols):
                k = (j + 1) % n
                ent = s.reg[colour(i, j)] if colour else e
                if uvfit:
                    r = ent.rect
                    ua, ub, va, vb = lerp(r[0], r[2], j / cols), lerp(r[0], r[2], (j + 1) / cols), lerp(r[1], r[3], i / (len(rings) - 1)), lerp(r[1], r[3], (i + 1) / (len(rings) - 1))
                    uv = ((ua, va), (ub, va), (ub, vb), (ua, vb))
                else:
                    uv = (ent.mid,) * 4 if ent.rect else ((0, 0),) * 4
                g = (gfun(i), gfun(i), gfun(i + 1), gfun(i + 1)) if gfun else 0
                if smooth:
                    s._emit((base + i * n + j, base + i * n + k, base + (i + 1) * n + k, base + (i + 1) * n + j), uv, ent.mat, g, True)
                else:
                    s.face((rings[i][j], rings[i][k], rings[i + 1][k], rings[i + 1][j]), uv, ent.mat, g)

    def lathe(s, x, y, prof, t, n=10, cap='', colour=None, a0=0, smooth=True, sx=1., sy=1.):
        """车削体。prof=[(半径, 高)…] 从下往上；中间放 None 表示硬边断开。cap 含 b/t 时封底/顶。"""
        parts, cur = [], []
        for p in prof:
            if p is None:
                parts.append(cur)
                cur = [cur[-1]]
            else:
                cur.append(p)
        parts.append(cur)
        ang = [math.radians(a0) + tau * j / n for j in range(n)]
        ring = lambda r, z: [(x + r * sx * cos(a), y + r * sy * sin(a), z) for a in ang]
        for q in parts:
            if len(q) > 1:
                s.rings([ring(max(r, 1e-4), z) for r, z in q], t, colour=colour, smooth=smooth)
        if 't' in cap:
            s.poly(ring(*parts[-1][-1]), t)
        if 'b' in cap:
            s.poly(ring(*parts[0][0])[::-1], t)

    def cyl(s, x, y, z0, z1, r, t, n=8, r1=None, cap='t', colour=None):
        s.lathe(x, y, [(r, z0), (r if r1 is None else r1, z1)], t, n, cap, colour)

    def ball(s, x, y, z, r, t, n=8, m=5, sz=1., lo=-90, hi=90, sx=1., sy=1.):
        s.lathe(x, y, [(r * cos(math.radians(lerp(lo, hi, i / m))), z + r * sz * sin(math.radians(lerp(lo, hi, i / m)))) for i in range(m + 1)], t, n, sx=sx, sy=sy)

    def rod(s, p0, p1, r, t, n=6, cap='', r1=None, colour=None, m=1):
        d = unit(sub(p1, p0))
        a = (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0)
        u = unit(cross(a, d))
        v = cross(d, u)
        r1 = r if r1 is None else r1
        ring = lambda p, q: [tuple(p[k] + q * (u[k] * cos(tau * j / n) + v[k] * sin(tau * j / n)) for k in range(3)) for j in range(n)]
        rs = [ring(tuple(lerp(p0[k], p1[k], i / m) for k in range(3)), lerp(r, r1, i / m)) for i in range(m + 1)]
        s.rings(rs, t, colour=colour)
        if '1' in cap:
            s.poly(rs[-1], t)
        if '0' in cap:
            s.poly(rs[0][::-1], t)

    def tube(s, pts, r, t, n=5, closed=False, cap=False, colour=None):
        """沿折线的管子，拐角按角平分面接。"""
        pts = [tuple(p) for p in pts]
        m = len(pts)
        rs, u = [], None
        for i in range(m):
            a = unit(sub(pts[i], pts[i - 1])) if (i or closed) else None
            b = unit(sub(pts[(i + 1) % m], pts[i])) if (i < m - 1 or closed) else None
            a, b = a or b, b or a
            d = unit((a[0] + b[0], a[1] + b[1], a[2] + b[2]))
            if u is None:
                u = unit(cross((0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0), d))
            else:
                u = unit(sub(u, tuple(dot(u, d) * q for q in d)))
            v = cross(d, u)
            k = 1 / max(dot(a, d), .5)
            w = unit(sub(a, b)) if k > 1.001 else None
            ring = []
            for j in range(n):
                o = tuple(r * (u[q] * cos(tau * j / n) + v[q] * sin(tau * j / n)) for q in range(3))
                if w:
                    f = dot(o, w) * (k - 1)
                    o = tuple(o[q] + w[q] * f for q in range(3))
                ring.append(tuple(pts[i][q] + o[q] for q in range(3)))
            rs.append(ring)
        if closed:
            # 首尾环可能相差一个转角：找最近的一格对上
            j0 = min(range(n), key=lambda j: sum((rs[0][j][q] - rs[-1][0][q]) ** 2 for q in range(3)))
            rs.append(rs[0][j0:] + rs[0][:j0])
        s.rings(rs, t, colour=colour)
        if cap and not closed:
            s.poly(rs[-1], t)
            s.poly(rs[0][::-1], t)

    def bar(s, p0, p1, w, h, t, faces='fbtd'):
        """两点之间的方条，w 水平宽，h 竖直高；faces 里的 f 朝 p0→p1 的右侧。"""
        d = sub(p1, p0)
        l = hypot(d[0], d[1])
        if l < 1e-6:
            return s.box(p0[0] - w / 2, p0[1] - w / 2, min(p0[2], p1[2]), p0[0] + w / 2, p0[1] + w / 2, max(p0[2], p1[2]), t, 'fblr')
        nx, ny = d[1] / l * w / 2, -d[0] / l * w / 2
        a = [(p0[0] + nx, p0[1] + ny, p0[2] - h / 2), (p1[0] + nx, p1[1] + ny, p1[2] - h / 2), (p1[0] + nx, p1[1] + ny, p1[2] + h / 2), (p0[0] + nx, p0[1] + ny, p0[2] + h / 2)]
        b = [(x - 2 * nx, y - 2 * ny, z) for x, y, z in a]
        if 'f' in faces:
            s.quad(*a, t)
        if 'b' in faces:
            s.quad(b[1], b[0], b[3], b[2], t)
        if 't' in faces:
            s.quad(a[3], a[2], b[2], b[3], t)
        if 'd' in faces:
            s.quad(b[0], b[1], a[1], a[0], t)
        if 'l' in faces:
            s.quad(b[0], a[0], a[3], b[3], t)
        if 'r' in faces:
            s.quad(a[1], b[1], b[2], a[2], t)

    # ---------- 挤出 ----------
    @staticmethod
    def tess(loops):
        flat = [p for l in loops for p in l]
        tris = tessellate_polygon([[Vector((p[0], p[1], 0)) for p in l] for l in loops])
        out = []
        for a, b, c in tris:
            A, B, C = flat[a], flat[b], flat[c]
            ar = (B[0] - A[0]) * (C[1] - A[1]) - (B[1] - A[1]) * (C[0] - A[0])
            if abs(ar) > 1e-9:
                out.append((a, b, c) if ar > 0 else (a, c, b))
        return flat, out

    def plate(s, poly, y0, y1, front, side=None, back=None, holes=(), c=0., box=None, smooth=False):
        """立面平行的板：poly 是 (x,z) 逆时针，y0 前面、y1 背面。"""
        poly, holes = ccw(poly), [ccw(h)[::-1] for h in holes]
        e = s.reg[front]
        shape = inset(poly, c) if c else poly
        flat, tris = s.tess([shape] + [list(h) for h in holes])
        X, Z = [p[0] for p in poly], [p[1] for p in poly]
        bx = box or (min(X), min(Z), max(X), max(Z))
        if e.strip:
            for a, b, d in tris:
                s.poly([(flat[i][0], y0, flat[i][1]) for i in (a, b, d)], front, zr=(bx[1], bx[3]))
        else:
            r = e.rect
            uv = [(e.mid if e.flat else (lerp(r[0], r[2], (p[0] - bx[0]) / (bx[2] - bx[0])), lerp(r[1], r[3], (p[1] - bx[1]) / (bx[3] - bx[1])))) for p in flat]
            base = s._verts([(p[0], y0, p[1]) for p in flat])
            for t in tris:
                s._emit(tuple(base + i for i in t), tuple(uv[i] for i in t), e.mat)
        if back:
            flat2, tris2 = s.tess([poly] + [list(h) for h in holes])
            eb = s.reg[back]
            base = s._verts([(p[0], y1, p[1]) for p in flat2])
            for t in tris2:
                s._emit(tuple(base + i for i in t[::-1]), (eb.mid,) * 3, eb.mat)
        if side:
            if c:
                n = len(poly)
                for i in range(n):
                    a, b, a2, b2 = poly[i], poly[(i + 1) % n], shape[i], shape[(i + 1) % n]
                    s.quad((a[0], y0 + c, a[1]), (b[0], y0 + c, b[1]), (b2[0], y0, b2[1]), (a2[0], y0, a2[1]), side)
            for loop, cc in [(poly, c)] + [(h, 0) for h in holes]:
                n = len(loop)
                if smooth:
                    s.rings([[(p[0], y1, p[1]) for p in loop], [(p[0], y0 + cc, p[1]) for p in loop]], side)
                    continue
                for i in range(n):
                    a, b = loop[i], loop[(i + 1) % n]
                    s.quad((a[0], y1, a[1]), (b[0], y1, b[1]), (b[0], y0 + cc, b[1]), (a[0], y0 + cc, a[1]), side)

    def prism(s, poly, z0, z1, side, top=None, bot=None, c=0., holes=(), smooth=False):
        """竖直挤出：poly 是 (x,y) 俯视逆时针。"""
        poly, holes = ccw(poly), [ccw(h)[::-1] for h in holes]
        shape = inset(poly, c) if c else poly
        if top:
            flat, tris = s.tess([shape] + [list(h) for h in holes])
            for t in tris:
                s.poly([(flat[i][0], flat[i][1], z1) for i in t], top)
        if bot:
            flat, tris = s.tess([poly] + [list(h) for h in holes])
            for t in tris:
                s.poly([(flat[i][0], flat[i][1], z0) for i in t[::-1]], bot)
        if c:
            n = len(poly)
            for i in range(n):
                a, b, a2, b2 = poly[i], poly[(i + 1) % n], shape[i], shape[(i + 1) % n]
                s.quad((a[0], a[1], z1 - c), (b[0], b[1], z1 - c), (b2[0], b2[1], z1), (a2[0], a2[1], z1), top if top and not s.reg[top].strip else side)
        if side:
            for loop, cc in [(poly, c)] + [(h, 0) for h in holes]:
                if smooth:
                    s.rings([[(p[0], p[1], z0) for p in loop], [(p[0], p[1], z1 - cc) for p in loop]], side)
                    continue
                for i in range(len(loop)):
                    a, b = loop[i], loop[(i + 1) % len(loop)]
                    s.quad((a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1 - cc), (a[0], a[1], z1 - cc), side)

    # ---------- 布、叶子 ----------
    def cloth(s, x0, x1, z0, z1, y, t, nx=1, nz=2, sway=.8, bulge=0., back=None, gap=.012, part=None, free=0., hang=True):
        """竖着挂的布：上边固定，下边随风。正反两面都有，背面也读得通。free 是没有固定时上边的摆动。"""
        e = s.reg[t]
        r = e.rect
        pr = part or (0, 0, 1, 1)
        for sd in (0, 1):
            en = s.reg[back] if (sd and back) else e
            rr = en.rect
            pts, G, UV = [], [], []
            for i in range(nz + 1):
                f = i / nz
                for j in range(nx + 1):
                    q = j / nx
                    x = lerp(x0, x1, q) if not sd else lerp(x1, x0, q)
                    yy = y + bulge * sin(pi * f) + (gap if sd else 0)
                    pts.append((x, yy, lerp(z0, z1, f)))
                    G.append(sway * (1 - f) ** 1.3 + free if hang else sway * f)
                    UV.append((lerp(rr[0], rr[2], lerp(pr[0], pr[2], q)), lerp(rr[1], rr[3], lerp(pr[1], pr[3], f))) if not en.flat else en.mid)
            b = s._verts(pts)
            w = nx + 1
            for i in range(nz):
                for j in range(nx):
                    q = (i * w + j, i * w + j + 1, (i + 1) * w + j + 1, (i + 1) * w + j)
                    s._emit(tuple(b + k for k in q), tuple(UV[k] for k in q), en.mat, tuple(G[k] for k in q), nz > 1 and bulge != 0)

    def card(s, a, b, c, d, t, g=(0, 0, 0, 0), both=True, part=None, off=.012):
        """镂空卡片，背面镜像，轮廓一样。"""
        e = s.reg[t]
        u0, v0, u1, v1 = e.rect
        if part:
            u0, v0, u1, v1 = lerp(u0, u1, part[0]), lerp(v0, v1, part[1]), lerp(u0, u1, part[2]), lerp(v0, v1, part[3])
        uv = ((u0, v0), (u1, v0), (u1, v1), (u0, v1))
        s.face((a, b, c, d), uv, e.mat, g)
        if both:
            n = unit(cross(sub(b, a), sub(d, a)))
            o = [tuple(p[k] - n[k] * off for k in range(3)) for p in (a, b, c, d)]
            s.face((o[1], o[0], o[3], o[2]), (uv[1], uv[0], uv[3], uv[2]), e.mat, (g[1], g[0], g[3], g[2]) if g else 0)

    # ---------- 碰撞、远景、灯 ----------
    def solid(s, x0, y0, z0, x1, y1, z1, faces='fblrt', to=None):
        """当前坐标系里的一个碰撞盒。"""
        a = [s.to(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
        q = dict(f=(0, 1, 5, 4), b=(3, 2, 6, 7), l=(2, 0, 4, 6), r=(1, 3, 7, 5), t=(4, 5, 7, 6), d=(2, 3, 1, 0))
        out = s.sol if to is None else s.solm.setdefault(to, [])
        for f in faces:
            pts = [a[i] for i in q[f]]
            out.append(pts[::-1] if s.neg else pts)

    def hull(s, poly, z0, z1, top=True):
        """当前坐标系里的碰撞柱体（俯视多边形）。"""
        poly = ccw(poly)
        for i in range(len(poly)):
            a, b = poly[i], poly[(i + 1) % len(poly)]
            s.sol.append([s.to(a[0], a[1], z0), s.to(b[0], b[1], z0), s.to(b[0], b[1], z1), s.to(a[0], a[1], z1)])
        if top:
            flat, tris = s.tess([poly])
            for t in tris:
                s.sol.append([s.to(flat[i][0], flat[i][1], z1) for i in t])

    def farcard(s, a, b, c, d, t, part=None):
        e = s.reg[t]
        u0, v0, u1, v1 = e.rect
        if part:
            u0, v0, u1, v1 = lerp(u0, u1, part[0]), lerp(v0, v1, part[1]), lerp(u0, u1, part[2]), lerp(v0, v1, part[3])
        s.far.append(([s.to(*p) for p in (a, b, c, d)], ((u0, v0), (u1, v0), (u1, v1), (u0, v1)), e.mat, s.held if s.held is not None else s.rng.random()))

    def lamp(s, x, y, z, color='#FFD9A0', rng=7, kind='street'):
        s.lamps.append((s.to(x, y, z), color, rng, kind))

    # ---------- 收尾 ----------
    def arrays(s):
        """三角化前的整理：返回按角展开的数组。"""
        P = np.array(s.P, np.float64)
        n = np.array([len(f) for f in s.F])
        start = np.concatenate([[0], np.cumsum(n)])
        L = np.fromiter((i for f in s.F for i in f), np.int64, start[-1])
        UV = np.array([q for u in s.U for q in u], np.float32)
        G = np.zeros(start[-1], np.float32)
        for i, g in enumerate(s.Gs):
            if g:
                G[start[i]:start[i + 1]] = g
        return P, n, start, L, UV, G


# ---------------------------------------------------------------- 环境光遮蔽
_AO = {}


def _aojob(rng):
    tree, P, N, dirs, D, off = _AO['tree'], _AO['P'], _AO['N'], _AO['dirs'], _AO['D'], _AO['off']
    out = np.empty(rng[1] - rng[0], np.float32)
    ray = tree.ray_cast
    for o, i in enumerate(range(*rng)):
        nx, ny, nz = N[i]
        if nx == ny == nz == 0:                            # 极点上的退化顶点，三角化后会剔除
            out[o] = 0.
            continue
        if abs(nz) < .9:
            l = sqrt(nx * nx + ny * ny)
            ux, uy, uz = -ny / l, nx / l, 0.
        else:
            l = sqrt(nz * nz + ny * ny)
            ux, uy, uz = 0., -nz / l, ny / l
        vx, vy, vz = ny * uz - nz * uy, nz * ux - nx * uz, nx * uy - ny * ux
        q = off[i]
        p = Vector((P[i][0] + nx * q, P[i][1] + ny * q, P[i][2] + nz * q))
        occ = 0.
        for a, b, c, w in dirs:
            h = ray(p, Vector((ux * a + vx * b + nx * c, uy * a + vy * b + ny * c, uz * a + vz * b + nz * c)), D)
            if h[3] is not None:
                occ += w * (1 - h[3] / D) ** .8
        out[o] = occ
    return out


def bake_ao(P, tris, normals, skip, big, reach=1.7, rays=22, workers=4):
    """每个 (位置, 法线) 算一次遮蔽。skip：不挡光的三角（玻璃、叶子、灯）；big：大墙面、大地面上的顶点。"""
    import multiprocessing as mp
    key = np.round(np.concatenate([P * 500, normals * 8, big[:, None]], 1)).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel()
    dirs = []
    for i in range(rays):                                  # 余弦加权的固定方向
        u = (i + .5) / rays
        r, a = sqrt(u), i * 2.399963
        dirs.append((r * cos(a), r * sin(a), sqrt(1 - u), 1 / rays))
    _AO.update(tree=BVHTree.FromPolygons([tuple(p) for p in P], [tuple(int(i) for i in t) for t in tris[~skip]], all_triangles=True),
               P=P[first].tolist(), N=normals[first].tolist(), off=np.where(big[first], .14, .012).tolist(), dirs=dirs, D=reach)
    n = len(first)
    step = 4000
    with mp.get_context('fork').Pool(workers) as pool:
        occ = np.concatenate(pool.map(_aojob, [(i, min(i + step, n)) for i in range(0, n, step)]))
    _AO.clear()
    b = big[first]
    return np.where(b, np.clip(1.03 - .62 * occ, .64, 1.), np.clip(1.02 - .74 * occ, .55, 1.))[inv].astype(np.float32)


def weld_normals(P, tris, smooth):
    """每个顶点的法线（硬边处顶点本来就是分开的）。"""
    a, b, c = P[tris[:, 0]], P[tris[:, 1]], P[tris[:, 2]]
    fn = np.cross(b - a, c - a)
    N = np.zeros_like(P)
    for k in range(3):
        np.add.at(N, tris[:, k], fn)
    l = np.linalg.norm(N, axis=1, keepdims=True)
    return N / np.where(l < 1e-12, 1, l), np.linalg.norm(fn, axis=1) / 2


k = Kernel()
