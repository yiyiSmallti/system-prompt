"""几何核心。所有零件都写成三角面丢进一个 Sink，最后一次转成 Blender 网格。
单位米；+X 东、+Y 北、+Z 上。每个角带自己的法线、UV、摆动量；环境光遮蔽在 bake_ao 里用射线统一算。"""
import math, os
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
from atlas import *

G = 0.12                    # 街区地面标高


# ------------------------------------------------------------------ 小向量
def add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def mul(a, k): return (a[0] * k, a[1] * k, a[2] * k)
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def lerp(a, b, t): return tuple(x + (y - x) * t for x, y in zip(a, b))


def unit(a):
    n = math.sqrt(sum(x * x for x in a))
    return tuple(x / n for x in a) if n > 1e-12 else (0., 0., 1.)


def newell(p):
    x = y = z = 0.
    for i in range(len(p)):
        a, b = p[i], p[(i + 1) % len(p)]
        x += (a[1] - b[1]) * (a[2] + b[2])
        y += (a[2] - b[2]) * (a[0] + b[0])
        z += (a[0] - b[0]) * (a[1] + b[1])
    return unit((x, y, z))


# ------------------------------------------------------------------ 材质取样
class Paint:
    """色板上的一格：竖面自下而上取一点渐变，平面取单色"""
    tile = False

    def __init__(s, name, mat='M_Paint'):
        i = PAINT_INDEX[name]
        r, c = divmod(i, PAINT_N)
        s.mi = MI[mat]
        s.u = (c + .5) / PAINT_N
        s.v0, s.v1 = 1 - (r + .86) / PAINT_N, 1 - (r + .14) / PAINT_N

    def map(s, p, n, zr):
        if abs(n[2]) > .72:
            v = s.v0 + (s.v1 - s.v0) * (.92 if n[2] > 0 else .10)
            return [(s.u, v)] * len(p)
        z0, z1 = zr if zr else (min(q[2] for q in p), max(q[2] for q in p))
        k = (s.v1 - s.v0) / max(z1 - z0, 1e-6)
        return [(s.u, min(s.v1, max(s.v0, s.v0 + (q[2] - z0) * k))) for q in p]


class Strip:
    """横向可重复的长条（墙、瓦、木板）。竖面：U 沿水平方向，V 从本件底边算起；平面：U 沿最长边。"""
    tile = True

    def __init__(s, name, mat='M_Wall', s0=0., rows=None):
        tab, size = (WALL_ROWS, WALL_SIZE) if mat == 'M_Wall' else (ROOF_ROW, ROOF_SIZE)
        y, px, s.hm, s.wm = tab[name]
        pad = 2.0
        s.mi, s.s0 = MI[mat], s0
        s.v0, s.v1 = 1 - (y + px - pad) / size, 1 - (y + pad) / size

    def at(s, s0):
        q = Strip.__new__(Strip)
        q.__dict__.update(s.__dict__)
        q.s0 = s0
        return q

    def st(s, S, T):
        return ((S + s.s0) / s.wm, s.v0 + (s.v1 - s.v0) * min(1., max(0., T / s.hm)))

    def map(s, p, n, zr):
        if abs(n[2]) < .72:
            tx, ty = unit((-n[1], n[0]))
            z0, z1 = zr if zr else (min(q[2] for q in p), max(q[2] for q in p))
            k = min(1., s.hm / max(z1 - z0, 1e-6))
            return [s.st(q[0] * tx + q[1] * ty, (q[2] - z0) * k) for q in p]
        best, e = -1, None
        for i in range(len(p)):
            d = sub(p[(i + 1) % len(p)], p[i])
            L = dot(d, d)
            if L > best:
                best, e = L, d
        e = unit((e[0], e[1], 0))
        f = (-e[1], e[0])
        T = [q[0] * f[0] + q[1] * f[1] for q in p]
        t0, t1 = min(T), max(T)
        k = min(1., s.hm / max(t1 - t0, 1e-6))
        return [s.st(q[0] * e[0] + q[1] * e[1], (t - t0) * k) for q, t in zip(p, T)]


class Pic:
    """图块：四边形左下、右下、右上、左上依次对应"""
    tile = False

    def __init__(s, table, name, size, mat, inset=1.0, flip=False):
        x, y, w, h = table[name]
        s.mi = MI[mat]
        s.u0, s.u1 = (x + inset) / size, (x + w - inset) / size
        s.v0, s.v1 = 1 - (y + h - inset) / size, 1 - (y + inset) / size
        if flip:
            s.u0, s.u1 = s.u1, s.u0

    def uv(s, a, b):
        return (s.u0 + (s.u1 - s.u0) * a, s.v0 + (s.v1 - s.v0) * b)

    def quad(s, a0=0., b0=0., a1=1., b1=1.):
        return [s.uv(a0, b0), s.uv(a1, b0), s.uv(a1, b1), s.uv(a0, b1)]

    def map(s, p, n, zr):
        return s.quad()[:len(p)] if len(p) == 4 else [s.uv(.5, .5)] * len(p)


class Ground:
    """地面：给世界坐标 (x,y) 返回 UV 的函数"""
    tile = True

    def __init__(s, mat, f):
        s.mi, s.f = MI[mat], f

    def map(s, p, n, zr):
        return [s.f(q[0], q[1]) for q in p]


class One:
    """整张可重复的材质（玻璃、水）"""
    tile = True

    def __init__(s, mat, m=1.0):
        s.mi, s.m = MI[mat], m

    def map(s, p, n, zr):
        if abs(n[2]) > .72:
            return [(q[0] / s.m, q[1] / s.m) for q in p]
        tx, ty = unit((-n[1], n[0]))
        return [((q[0] * tx + q[1] * ty) / s.m, q[2] / s.m) for q in p]


_pc, _sc, _ic, _in = {}, {}, {}, [False]


def indoor(on):
    """开着的时候 P() 取店内小色板：白天不发灰，夜里跟着店里的灯亮"""
    _in[0] = on


def lit(name):
    """店内小色板里的一格：橱窗洞口的侧壁也沾着店里的灯光"""
    keep, _in[0] = _in[0], True
    p = P(name)
    _in[0] = keep
    return p


def P(name):
    if _in[0]:
        if name not in _ic:
            _ic[name] = Indoor(name)
        return _ic[name]
    if name not in _pc:
        _pc[name] = Paint(name)
    return _pc[name]


def W(name, s0=0.):
    k = (name, round(s0, 3))
    if k not in _sc:
        _sc[k] = Strip(name, 'M_Wall', s0)
    return _sc[k]


def sign(n, **k): return Pic(SIGN, n, SIGN_SIZE, 'M_Sign', **k)
def leaf(n, **k): return Pic(LEAF, n, LEAF_SIZE, 'M_Blossom' if n in PETALS else 'M_Leaf', **k)
def window(i, **k): return Pic(WINDOW, f'w{i % 16}', WINDOW_SIZE, 'M_Window', inset=2, **k)
def lampic(n, **k): return Pic(LAMP, n, LAMP_SIZE, 'M_Lamp', **k)


class Tint(Paint):
    """招牌图集里的一小块素色"""
    def __init__(s, name):
        x, y, w, h = SIGN[name]
        s.mi, s.u = MI['M_Sign'], (x + w / 2) / SIGN_SIZE
        s.v0 = s.v1 = 1 - (y + h / 2) / SIGN_SIZE


class Indoor(Paint):
    def __init__(s, name):
        x, y, q, n = INK
        j, k = divmod(PAINT_INDEX[name], n)
        s.mi, s.u = MI['M_Sign'], (x + q * (k + .5)) / SIGN_SIZE
        s.v0, s.v1 = 1 - (y + q * (j + .85)) / SIGN_SIZE, 1 - (y + q * (j + .15)) / SIGN_SIZE


def pave_uv(name, across, along, flip=False):
    """pave.png 里的一条：across 米（0 在条带左边），along 米"""
    x, px, wm = PAVE_COLS[name]
    a = min(1., max(0., across / wm))
    if flip:
        a = 1 - a
    return ((x + 2 + (px - 4) * a) / PAVE_SIZE, along / PAVE_LEN)


# ------------------------------------------------------------------ 坐标架
class Frame:
    """原点 + 三根右手系单位轴。直立件 C 轴朝上；立面件 A 沿墙向右、B 朝上、C 朝外。"""
    __slots__ = ('o', 'A', 'B', 'C')

    def __init__(s, o=(0, 0, 0), A=(1, 0, 0), B=(0, 1, 0), C=(0, 0, 1)):
        s.o, s.A, s.B, s.C = o, A, B, C

    def p(s, a, b, c=0.):
        o, A, B, C = s.o, s.A, s.B, s.C
        return (o[0] + A[0] * a + B[0] * b + C[0] * c, o[1] + A[1] * a + B[1] * b + C[1] * c, o[2] + A[2] * a + B[2] * b + C[2] * c)

    def d(s, a, b, c):
        A, B, C = s.A, s.B, s.C
        return (A[0] * a + B[0] * b + C[0] * c, A[1] * a + B[1] * b + C[1] * c, A[2] * a + B[2] * b + C[2] * c)

    def at(s, a, b, c=0.):
        return Frame(s.p(a, b, c), s.A, s.B, s.C)

    def turn(s, deg):
        """绕 C 轴转"""
        c, n = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        return Frame(s.o, s.d(c, n, 0), s.d(-n, c, 0), s.C)

    def tilt(s, deg):
        """绕 A 轴转"""
        c, n = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        return Frame(s.o, s.A, s.d(0, c, n), s.d(0, -n, c))

    def roll(s, deg):
        """绕 B 轴转"""
        c, n = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        return Frame(s.o, s.d(c, 0, -n), s.B, s.d(n, 0, c))


def up(x, y, z=G, deg=0.):
    """直立坐标架，deg 逆时针"""
    f = Frame((x, y, z))
    return f.turn(deg) if deg else f


# ------------------------------------------------------------------ 收集器
def solid(fn):
    """记下哪些面出自同一次建件调用（去共面时整件一起挪）"""
    def w(s, *a, **k):
        if not s.depth:
            s.pid += 1
        s.depth += 1
        try:
            return fn(s, *a, **k)
        finally:
            s.depth -= 1
    w.__doc__ = fn.__doc__
    return w


class Sink:
    TILE = 146 / 3

    def __init__(s):
        s.Pv, s.Nv, s.Tv, s.Gv, s.Rv = [], [], [], [], []
        s.Mi, s.Oi, s.Bv, s.Sec = [], [], [], []
        s.b, s.r, s.anchor = 0., -1., -1
        s.objs, s.pivots = {}, {}
        s.secs, s.sec = {}, 0
        s.props, s.lamps, s.movers, s.solids, s.hedges = [], [], [], [], []
        s.farq, s.fard = [], []                              # 远景简模：贴片、楼
        s.pid, s.depth, s.Pi = 0, 0, []                      # 建件编号

    # ---- 归属
    def section(s, name):
        s.sec = s.secs.setdefault(name, len(s.secs))

    def tile_of(s, x, y):
        c, r = min(2, max(0, int((x + 73) // s.TILE))), min(2, max(0, int((y + 73) // s.TILE)))
        return r * 3 + c

    def hold(s, x=None, y=None):
        """之后的面都归到 (x,y) 所在的块；不给参数则按各自重心分块"""
        s.anchor = -1 if x is None else s.tile_of(x, y)

    def begin(s, name, pivot):
        s.objs.setdefault(name, 100 + len(s.objs))
        s.pivots[name] = tuple(float(v) for v in pivot)
        s._keep = s.anchor
        s.anchor = s.objs[name]

    def end(s):
        s.anchor = s._keep

    def prop(s, id, x, y, yaw=0., z=G, scale=1.):
        """公共道具：x,y 是街区平面坐标，yaw 按 Unity（0 北 90 东）"""
        s.props.append(dict(id=id, pos=[round(x, 3), round(z, 3), round(y, 3)], yaw=round(yaw % 360, 1), scale=round(scale, 3)))

    def lamp(s, p, color='#FFD9A0', rng=6, kind='lantern'):
        s.lamps.append(dict(pos=[round(p[0], 3), round(p[2], 3), round(p[1], 3)], color=color, range=rng, kind=kind))

    # ---- 出面
    def tri(s, p, n, t, mi, g=(0., 0., 0.)):
        a, b, c = p
        if dot(cross(sub(b, a), sub(c, a)), cross(sub(b, a), sub(c, a))) < 1e-13:
            return
        s.Pv.append((*a, *b, *c))
        s.Nv.append((*n[0], *n[1], *n[2]))
        s.Tv.append((*t[0], *t[1], *t[2]))
        s.Gv.append(g)
        s.Rv.append(s.r)
        s.Mi.append(mi)
        s.Oi.append(s.anchor)
        s.Bv.append(s.b)
        s.Sec.append(s.sec)
        s.Pi.append(s.pid if s.depth else -1)

    def face(s, p, m, ns=None, uv=None, g=None, zr=None):
        """凸多边形，正面逆时针"""
        n = newell(p)
        uv = uv or m.map(p, n, zr)
        ns = ns or [n] * len(p)
        g = g or [0.] * len(p)
        for i in range(1, len(p) - 1):
            s.tri((p[0], p[i], p[i + 1]), (ns[0], ns[i], ns[i + 1]), (uv[0], uv[i], uv[i + 1]), m.mi, (g[0], g[i], g[i + 1]))

    def quad_pic(s, bl, br, tr, tl, pic, sub_=(0., 0., 1., 1.), **k):
        s.face([bl, br, tr, tl], pic, uv=pic.quad(*sub_), **k)

    @solid
    def dface(s, p, m, off=.012, **k):
        """两面都看得见的薄片：正反各一层，错开 off，不共面"""
        n = newell(p)
        s.face(p, m, **k)
        k2 = dict(k)
        if k.get('uv'):
            k2['uv'] = k['uv'][::-1]
        if k.get('g'):
            k2['g'] = k['g'][::-1]
        if k.get('ns'):
            k2['ns'] = [mul(v, -1) for v in k['ns'][::-1]]
        s.face([sub(q, mul(n, off)) for q in p[::-1]], m, **k2)

    # ---- 倒角盒
    @solid
    def box(s, f, a0, a1, b0, b1, c0, c1, m, bev=0., skip='', zr=None, top=None):
        """坐标架 f 里的长方体。skip 里写不要的面：a- a+ b- b+ c- c+（空格分开）。两张相邻的面都在才倒角。"""
        ext = ((a0, a1), (b0, b1), (c0, c1))
        sk = skip.split()
        have = {(ax, sd): ('abc'[ax] + '-+'[sd]) not in sk for ax in range(3) for sd in (0, 1)}
        bev = min(bev, *(abs(e[1] - e[0]) * .49 for e in ext)) if bev else 0.
        if zr is None:
            zs = [f.p(a, b, c)[2] for a in ext[0] for b in ext[1] for c in ext[2]]
            zr = (min(zs), max(zs))

        def pos(ax, k):
            q = [0., 0., 0.]
            for h in range(3):
                v = ext[h][k[h]]
                if h != ax and bev and have[(h, k[h])]:
                    v += bev if k[h] == 0 else -bev
                q[h] = v
            return f.p(*q)
        for ax in range(3):
            u, v = (ax + 1) % 3, (ax + 2) % 3
            for sd in (0, 1):
                if not have[(ax, sd)]:
                    continue
                ks = []
                for i, j in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    k = [0, 0, 0]
                    k[ax], k[u], k[v] = sd, i, j
                    ks.append(tuple(k))
                pts = [pos(ax, k) for k in ks]
                mm = top if (top is not None and (f.A, f.B, f.C)[ax][2] * (1 if sd else -1) > .7) else m
                s.face(pts if sd else pts[::-1], mm, zr=zr)
        if not bev:
            return
        dirs = (f.A, f.B, f.C)
        for ax in range(3):                                   # 12 条棱
            u, v = (ax + 1) % 3, (ax + 2) % 3
            for i in (0, 1):
                for j in (0, 1):
                    if not (have[(u, i)] and have[(v, j)]):
                        continue
                    k0, k1 = [0, 0, 0], [0, 0, 0]
                    k0[u] = k1[u] = i
                    k0[v] = k1[v] = j
                    k1[ax] = 1
                    q = [pos(u, k0), pos(u, k1), pos(v, k1), pos(v, k0)]
                    o = add(mul(dirs[u], 1 if i else -1), mul(dirs[v], 1 if j else -1))
                    s.face(q if dot(newell(q), o) > 0 else q[::-1], m, zr=zr)
        for i in (0, 1):                                      # 8 个角
            for j in (0, 1):
                for k in (0, 1):
                    if have[(0, i)] and have[(1, j)] and have[(2, k)]:
                        q = [pos(0, (i, j, k)), pos(1, (i, j, k)), pos(2, (i, j, k))]
                        o = add(add(mul(dirs[0], 1 if i else -1), mul(dirs[1], 1 if j else -1)), mul(dirs[2], 1 if k else -1))
                        s.face(q if dot(newell(q), o) > 0 else q[::-1], m, zr=zr)

    def slab(s, f, w, d, z0, z1, m, bev=.02, skip='c-', **k):
        """以原点为中心的直立板块：宽 w（A）、深 d（B）"""
        s.box(f, -w / 2, w / 2, -d / 2, d / 2, z0, z1, m, bev, skip, **k)

    # ---- 棱柱 / 旋转体 / 管
    @solid
    def prism(s, f, poly, c0, c1, m, bev=0., top=True, bottom=False, side=True, mtop=None):
        """坐标架 AB 平面里的多边形（逆时针）沿 C 拉伸"""
        zs = [f.p(0, 0, c0)[2], f.p(0, 0, c1)[2]]
        zr = (min(zs), max(zs)) if abs(f.C[2]) > .5 else None
        n = len(poly)
        inner = offset_poly(poly, -bev) if bev else poly
        if side:
            for i in range(n):
                a, b = poly[i], poly[(i + 1) % n]
                s.face([f.p(*a, c0), f.p(*b, c0), f.p(*b, c1 - bev), f.p(*a, c1 - bev)], m, zr=zr)
                if bev:
                    c, d = inner[i], inner[(i + 1) % n]
                    s.face([f.p(*a, c1 - bev), f.p(*b, c1 - bev), f.p(*d, c1), f.p(*c, c1)], m, zr=zr)
        for on, pl, c, mm in ((top, inner, c1, mtop or m), (bottom, poly, c0, m)):
            if not on:
                continue
            if is_convex(pl):
                q = [f.p(*a, c) for a in pl]
                s.face(q if c == c1 else q[::-1], mm, zr=zr)
            else:
                V, F = cdt([pl])
                for t in F[inside(pl, V[F].mean(1))]:
                    q = [f.p(*V[i], c) for i in t]
                    s.face(q if c == c1 else q[::-1], mm, zr=zr)

    @solid
    def lathe(s, f, prof, n, m, smooth=True, a0=0., sharp=38., mats=None, uvw=None):
        """绕 C 轴的旋转体，prof = [(半径, 高)…] 自下而上，外表面朝外。相邻段折角大于 sharp 度时断开光滑。"""
        zr = (f.p(0, 0, prof[0][1])[2], f.p(0, 0, prof[-1][1])[2])
        zr = (min(zr), max(zr))
        segn = []
        for (r0, z0), (r1, z1) in zip(prof[:-1], prof[1:]):
            q = unit((z1 - z0, r0 - r1))
            segn.append(q)
        cs = [(math.cos(a0 + i * math.tau / n), math.sin(a0 + i * math.tau / n)) for i in range(n + 1)]
        ch = math.cos(math.radians(sharp))
        for k, ((r0, z0), (r1, z1)) in enumerate(zip(prof[:-1], prof[1:])):
            if abs(r0 - r1) + abs(z0 - z1) < 1e-6:
                continue
            mm = mats[k] if mats else m
            q = segn[k]
            n0 = unit((q[0] + segn[k - 1][0], q[1] + segn[k - 1][1])) if smooth and k > 0 and q[0] * segn[k - 1][0] + q[1] * segn[k - 1][1] > ch else q
            n1 = unit((q[0] + segn[k + 1][0], q[1] + segn[k + 1][1])) if smooth and k < len(segn) - 1 and q[0] * segn[k + 1][0] + q[1] * segn[k + 1][1] > ch else q
            for i in range(n):
                (ca, sa), (cb, sb) = cs[i], cs[i + 1]
                p = [f.p(r0 * ca, r0 * sa, z0), f.p(r0 * cb, r0 * sb, z0), f.p(r1 * cb, r1 * sb, z1), f.p(r1 * ca, r1 * sa, z1)]
                if smooth:
                    ns = [f.d(n0[0] * ca, n0[0] * sa, n0[1]), f.d(n0[0] * cb, n0[0] * sb, n0[1]), f.d(n1[0] * cb, n1[0] * sb, n1[1]), f.d(n1[0] * ca, n1[0] * sa, n1[1])]
                else:
                    ns = [newell(p)] * 4
                uv = None
                if uvw:                                        # 图块绕一圈贴 uvw=(pic, 圈数)
                    pic, rep = uvw
                    t0, t1 = (z0 - prof[0][1]) / (prof[-1][1] - prof[0][1]), (z1 - prof[0][1]) / (prof[-1][1] - prof[0][1])
                    u0, u1 = i / n, (i + 1) / n
                    uv = [pic.uv(u0, t0), pic.uv(u1, t0), pic.uv(u1, t1), pic.uv(u0, t1)]
                elif isinstance(mm, Strip):
                    L = math.tau * max(r0, r1, .05) / n
                    uv = [mm.st(i * L, z0 - prof[0][1]), mm.st((i + 1) * L, z0 - prof[0][1]), mm.st((i + 1) * L, z1 - prof[0][1]), mm.st(i * L, z1 - prof[0][1])]
                if r0 < 1e-6:
                    s.face([p[0], p[2], p[3]], mm, [ns[0], ns[2], ns[3]], uv and [uv[0], uv[2], uv[3]], zr=zr)
                elif r1 < 1e-6:
                    s.face([p[0], p[1], p[2]], mm, [ns[0], ns[1], ns[2]], uv and [uv[0], uv[1], uv[2]], zr=zr)
                else:
                    s.face(p, mm, ns, uv, zr=zr)

    def disc(s, f, r, n, pic, c=0., ry=None):
        """圆片，把图块按外接方形贴上去"""
        ry = ry or r
        q = [(math.cos(i * math.tau / n), math.sin(i * math.tau / n)) for i in range(n)]
        s.face([f.p(r * a, ry * b, c) for a, b in q], pic, uv=[pic.uv(.5 + a * .485, .5 + b * .485) for a, b in q] if isinstance(pic, Pic) else None)

    @solid
    def tube(s, pts, r, n, m, caps=True, smooth=True, r1=None):
        """沿折线的圆管，r→r1 线性收细"""
        pts = [tuple(map(float, p)) for p in pts]
        N = len(pts)
        T = [unit(sub(pts[min(i + 1, N - 1)], pts[max(i - 1, 0)])) for i in range(N)]
        ref = (0., 0., 1.) if abs(T[0][2]) < .9 else (1., 0., 0.)
        x = unit(cross(ref, T[0]))
        rings = []
        for i in range(N):
            x = unit(sub(x, mul(T[i], dot(x, T[i]))))
            y = cross(T[i], x)
            rr = r if r1 is None else r + (r1 - r) * i / (N - 1)
            ring = []
            for k in range(n):
                a = (k + .5) * math.tau / n
                d = add(mul(x, math.cos(a)), mul(y, math.sin(a)))
                ring.append((add(pts[i], mul(d, rr)), d))
            rings.append(ring)
        zr = (min(p[2] for p in pts) - r, max(p[2] for p in pts) + r)
        for i in range(N - 1):
            for k in range(n):
                a, b, c, d = rings[i][k], rings[i][(k + 1) % n], rings[i + 1][(k + 1) % n], rings[i + 1][k]
                q = [a[0], b[0], c[0], d[0]]
                s.face(q, m, [a[1], b[1], c[1], d[1]] if smooth else None, zr=zr)
        if caps:
            s.face([q[0] for q in rings[0]][::-1], m, zr=zr)
            s.face([q[0] for q in rings[-1]], m, zr=zr)

    @solid
    def bar(s, a, b, w, h, m, bev=0., skip=''):
        """两点之间的方杆，w 水平宽、h 竖直高，中心线在 a-b"""
        d = sub(b, a)
        L = math.sqrt(dot(d, d))
        A = mul(d, 1 / L)
        B = unit(cross((0, 0, 1), A)) if abs(A[2]) < .999 else (0., 1., 0.)
        f = Frame(a, A, B, cross(A, B))
        s.box(f, 0, L, -w / 2, w / 2, -h / 2, h / 2, m, bev, skip)

    # ---- 沿平面多边形扫掠（线脚、檐沟、压顶）
    @solid
    def ring(s, poly, prof, m, closed=True, zr=None, skip=()):
        """poly 逆时针 (x,y)，prof = [(外伸, 标高)…]，按顺序逆着外侧看朝外"""
        n = len(poly)
        rows = [offset_poly(poly, q[0], closed) for q in prof]
        zr = zr or (min(q[1] for q in prof), max(q[1] for q in prof))
        for i in range(n if closed else n - 1):
            if i in skip:
                continue
            j = (i + 1) % n
            for k in range(len(prof) - 1):
                a, b = rows[k], rows[k + 1]
                z0, z1 = prof[k][1], prof[k + 1][1]
                q = [(*a[i], z0), (*a[j], z0), (*b[j], z1), (*b[i], z1)]
                s.face(q, m, zr=zr)

    # ---- 植物片
    def card(s, base, ax, h, pic, lean=(0., 0.), g=(0., .6), n=None, sub_=(0., 0., 1., 1.), r=None):
        """竖起来的镂空片：base 底边中点，ax 半宽向量，h 高；法线默认朝上偏外，明暗和地面一致"""
        keep = s.r
        s.r = 1. if r is None else r
        bl, br = sub(base, ax), add(base, ax)
        tl, tr = add(bl, (lean[0], lean[1], h)), add(br, (lean[0], lean[1], h))
        n = n or (0., 0., 1.)
        s.face([bl, br, tr, tl], pic, [n] * 4, pic.quad(*sub_), [g[0], g[0], g[1], g[1]])
        s.r = keep

    def tuft(s, x, y, z, w, h, pic, deg=0., k=2, g=(0., .6), splay=0., **q):
        """十字片。splay 让每张往自己的侧面倒一点，俯视时也看得见"""
        for i in range(k):
            a = math.radians(deg + i * 180 / k)
            c, n = math.cos(a), math.sin(a)
            e = splay * (1 if i % 2 else -1)
            s.card((x + n * e * .35, y - c * e * .35, z), (c * w / 2, n * w / 2, 0), h, pic, lean=(-n * e, c * e), g=g, **q)

    def flat(s, x, y, z, w, d, deg, pic, r=1.):
        """贴地的镂空片（花瓣）"""
        keep = s.r
        s.r = r
        f = up(x, y, z, deg)
        s.face([f.p(-w / 2, -d / 2, 0), f.p(w / 2, -d / 2, 0), f.p(w / 2, d / 2, 0), f.p(-w / 2, d / 2, 0)], pic, [(0., 0., 1.)] * 4, pic.quad())
        s.r = keep


# ------------------------------------------------------------------ 平面几何
def area2(p):
    return sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))


def is_convex(p):
    n = len(p)
    for i in range(n):
        a, b, c = p[i], p[(i + 1) % n], p[(i + 2) % n]
        if (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]) < -1e-7:
            return False
    return True


def offset_poly(p, d, closed=True):
    """逆时针多边形外扩 d（负数内缩），尖角按斜接"""
    if not d:
        return [tuple(q) for q in p]
    n, out = len(p), []
    for i in range(n):
        a, b, c = p[i - 1], p[i], p[(i + 1) % n]
        e0 = unit((b[0] - a[0], b[1] - a[1])) if (closed or i > 0) else None
        e1 = unit((c[0] - b[0], c[1] - b[1])) if (closed or i < n - 1) else None
        e0, e1 = e0 or e1, e1 or e0
        n0, n1 = (e0[1], -e0[0]), (e1[1], -e1[0])
        k = d / max(.25, 1 + n0[0] * n1[0] + n0[1] * n1[1])
        out.append((b[0] + (n0[0] + n1[0]) * k, b[1] + (n0[1] + n1[1]) * k))
    return out


def clip(p, a, b, c):
    """保留 a*x+b*y+c <= 0 的部分（凸多边形，点可以带附加分量）"""
    out = []
    for i in range(len(p)):
        q, r = p[i], p[(i + 1) % len(p)]
        f, g = a * q[0] + b * q[1] + c, a * r[0] + b * r[1] + c
        if f <= 1e-9:
            out.append(q)
        if (f < -1e-9 and g > 1e-9) or (f > 1e-9 and g < -1e-9):
            out.append(lerp(q, r, f / (f - g)))
    return out


def inside(poly, pts):
    """奇偶规则，pts (n,2)"""
    x, y = pts[:, 0], pts[:, 1]
    r = np.zeros(len(pts), bool)
    n = len(poly)
    for i in range(n):
        (x0, y0), (x1, y1) = poly[i], poly[(i + 1) % n]
        if y0 == y1:
            continue
        m = ((y0 > y) != (y1 > y))
        r ^= m & (x < (x1 - x0) * (y - y0) / (y1 - y0) + x0)
    return r


def cdt(loops, segs=(), pts=(), eps=1e-5):
    """带约束的三角剖分，返回 (顶点 (n,2), 三角 (m,3) 逆时针)"""
    V, E = [], []
    for L in loops:
        b = len(V)
        V += [Vector((float(q[0]), float(q[1]))) for q in L]
        E += [(b + i, b + (i + 1) % len(L)) for i in range(len(L))]
    for a, c in segs:
        b = len(V)
        V += [Vector((float(a[0]), float(a[1]))), Vector((float(c[0]), float(c[1])))]
        E.append((b, b + 1))
    V += [Vector((float(q[0]), float(q[1]))) for q in pts]
    r = delaunay_2d_cdt(V, E, [], 0, eps)
    Vo = np.array([tuple(v) for v in r[0]], float)
    Fo = np.array([f for f in r[2] if len(f) == 3], int)
    if not len(Fo):
        return Vo, np.zeros((0, 3), int)
    a, b, c = Vo[Fo[:, 0]], Vo[Fo[:, 1]], Vo[Fo[:, 2]]
    ar = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    Fo[ar < 0] = Fo[ar < 0][:, ::-1]
    return Vo, Fo[np.abs(ar) > 1e-9]


def rect(x0, x1, y0, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def circle(x, y, r, n, a0=0.):
    return [(x + r * math.cos(a0 + i * math.tau / n), y + r * math.sin(a0 + i * math.tau / n)) for i in range(n)]


# ------------------------------------------------------------------ 共面件推开
def pieces(P3, oi, pi):
    """每个三角形属于哪一件：同一次建件调用算一件，零散的面按焊点连成件"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    m = len(P3)
    key = np.concatenate([np.round(P3.reshape(-1, 3) * 5000), np.repeat(np.where(oi < 100, 0, oi), 3)[:, None]], 1).astype(np.int64)
    h = np.repeat(pi >= 0, 3)
    key[h] = np.stack([np.repeat(pi, 3)] + [np.full(m * 3, -10 ** 9)] * 3, 1)[h]
    _, inv = np.unique(key, axis=0, return_inverse=True)
    inv = inv.ravel()
    a, b = np.repeat(np.arange(m), 3), m + inv
    return connected_components(coo_matrix((np.ones(len(a), np.int8), (a, b)), (m + inv.max() + 1,) * 2), directed=False)[1][:m]


def unstack(K, step=.004, rounds=6):
    """线脚转角、檐板搭接这些地方会有两件同向的面落在同一平面上，近看会闪。
    每个平面上互相叠着的件分好层，第 n 层落在这个平面上的顶点往件里收 n×4 毫米：不裂缝，肉眼看不出。返回每轮剩下的对数。"""
    from lint import coplanar
    P3 = np.array(K.Pv, np.float64).reshape(-1, 3, 3)
    mi, m = np.array(K.Mi), len(K.Mi)
    lab = pieces(P3, np.array(K.Oi), np.array(K.Pi))
    size = np.bincount(lab)
    of = np.argsort(lab, kind='stable')
    at = np.concatenate([[0], np.cumsum(size)])
    skip = [MI['M_Leaf'], MI['M_Blossom'], MI['M_Glass']]
    left = []
    for it in range(rounds):
        cop = coplanar(P3, mi, skip, .003)
        left.append(len(cop))
        adj, nor = {}, {}
        for a, b in cop:                                       # 结点 = 某一件的某一个朝向
            n = np.cross(P3[a][1] - P3[a][0], P3[a][2] - P3[a][0])
            n /= np.linalg.norm(n)
            q = tuple(int(v) for v in np.round(n * 20)) + (int(round(float(n @ P3[a][0]) * 100)),)
            u, v = (int(lab[a]), q), (int(lab[b]), q)
            if u[0] == v[0]:
                continue
            nor[u] = nor[v] = (n, float(n @ P3[a][0]))
            adj.setdefault(u, set()).add(v)
            adj.setdefault(v, set()).add(u)
        if not adj:
            break
        layer = {}
        for u in sorted(adj, key=lambda t: (-size[t[0]], t)):  # 大件不动，小件往里收
            used = {layer[v] for v in adj[u] if v in layer}
            layer[u] = next(i for i in range(99) if i not in used)
            if layer[u]:
                n, d = nor[u]
                T = of[at[u[0]]:at[u[0] + 1]]
                Q = P3[T]
                on = np.abs(Q @ n - d) < .0012 + .0008 * it
                Q[on] -= n * (step * layer[u])
                P3[T] = Q
    K.Pv = P3.reshape(-1, 9)
    return left


# ------------------------------------------------------------------ 环境光遮蔽
_ctx = {}


def _ao_job(rng):
    O, D, R, W_ = _ctx['O'], _ctx['D'], _ctx['R'], _ctx['W']
    casts = _ctx['bvh'].ray_cast, _ctx['big'].ray_cast
    a, b = rng
    out = np.zeros(b - a, np.float32)
    k = len(D[0])
    for i in range(a, b):
        cast, best = casts[W_[i]], -1.
        for o in O[i]:                                        # 逐个备选点：落在别的零件里面（多数射线打到背面）就换下一个
            tot, back = 0., 0
            for d in D[i]:
                _, n, _, h = cast(o, d, R)
                if h is not None:
                    tot += 1 - h / R
                    if n.dot(d) > 0:
                        back += 1
            if back * 4 <= k:
                best = tot / k
                break
        out[i - a] = best
    return out


def P3n(N3): return N3.reshape(-1, 3)


def bake_ao(K, rays=14, dist=1.6, lo=.55, gain=1.0, workers=4):
    """每个角按自己的法线朝半球打射线，距离越近遮得越重；1 亮，角落和檐下约 0.55–0.8。植物、玻璃、水、灯不参与遮挡。
    取样点往三角形里挪最多 12 厘米，免得几厘米高的线脚把整面墙压黑；同一点同一朝向的角取平均，平面里不出三角纹。
    大块墙面只认大件（地面、屋檐、阳台、别的墙）的遮挡：水管、空调、花盆这些小件的影子摊到一米一格的墙上会成脏斑。"""
    import multiprocessing as mp
    from mathutils.bvhtree import BVHTree
    P3 = np.array(K.Pv, np.float64).reshape(-1, 3, 3)
    N3 = np.array(K.Nv, np.float64).reshape(-1, 3, 3)
    mi, fix = np.array(K.Mi), np.array(K.Rv, np.float32)
    opaque = ~np.isin(mi, [MI['M_Leaf'], MI['M_Blossom'], MI['M_Glass'], MI['M_Water'], MI['M_Lamp']])
    pi = np.array(K.Pi)
    lo_, hi_ = P3.min(1), P3.max(1)
    n_ = pi.max() + 1
    a_, b_ = np.full((n_ + 1, 3), 1e9), np.full((n_ + 1, 3), -1e9)
    np.minimum.at(a_, pi, lo_)
    np.maximum.at(b_, pi, hi_)
    size = np.where(pi[:, None] >= 0, (b_ - a_)[pi], hi_ - lo_)  # 所在建件的外形，第二长的边够长才算大件
    big = (np.sort(size, 1)[:, 1] >= .9) | ((pi < 0) & np.isin(mi, [MI[m] for m in ('M_Wall', 'M_Roof', 'M_Pave', 'M_Avenue', 'M_Grass')]))
    wall = (pi < 0) & (mi == MI['M_Wall'])

    def tree(m):
        Pq = P3[m].reshape(-1, 3)
        return BVHTree.FromPolygons([tuple(p) for p in Pq], [(i * 3, i * 3 + 1, i * 3 + 2) for i in range(len(Pq) // 3)], all_triangles=True)
    bvh, bvh2 = tree(opaque), tree(opaque & big) if wall.any() else None
    R = np.where(fix[:, None] >= 0, fix[:, None], 1.).repeat(3, 1).astype(np.float32)
    need = (fix < 0) & opaque
    if not need.any():
        return R
    p, n = P3[need].reshape(-1, 3), N3[need].reshape(-1, 3)
    c = P3[need].mean(1).repeat(3, 0)
    d = c - p
    L = np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
    lift = n * np.minimum(.035, .005 + L * .04)
    o = np.stack([p + d / L * np.minimum(a_, L * b_) + lift for a_, b_ in ((.10, .25), (.26, .45), (.45, .7), (9., 1.))], 1)
    wp = wall[need].repeat(3)
    key = np.round(np.concatenate([o[:, 0] * 200, o[:, 1] * 200, n * 20, wp[:, None]], 1)).astype(np.int64)
    _, idx, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel()
    o, n = o[idx], n[idx]
    g = (1 + 5 ** .5) / 2                                      # 斐波那契半球，余弦加权
    i = np.arange(rays) + .5
    z = np.sqrt(1 - i / rays * .97)
    ph = math.tau * i / g
    loc = np.stack([np.sqrt(1 - z * z) * np.cos(ph), np.sqrt(1 - z * z) * np.sin(ph), z], 1)
    t = np.where(np.abs(n[:, 2:3]) < .9, [[0., 0., 1.]], [[1., 0., 0.]])
    x = np.cross(t, n)
    x /= np.linalg.norm(x, axis=1, keepdims=True) + 1e-12
    y = np.cross(n, x)
    D = loc[None, :, 0:1] * x[:, None] + loc[None, :, 1:2] * y[:, None] + loc[None, :, 2:3] * n[:, None]
    _ctx.update(bvh=bvh, big=bvh2 or bvh, W=wp[idx].astype(int).tolist(), O=[[Vector(q) for q in v] for v in o], D=[[Vector(q) for q in r] for r in D], R=dist)
    m = len(o)
    step = max(1, m // (workers * 6) + 1)
    jobs = [(a, min(m, a + step)) for a in range(0, m, step)]
    if workers > 1:
        with mp.get_context('fork').Pool(workers) as pool:
            occ = np.concatenate(pool.map(_ao_job, jobs))
    else:
        occ = np.concatenate([_ao_job(j) for j in jobs])
    occ = occ[inv]
    key = np.round(np.concatenate([p * 500, P3n(N3[need]) * 12, wp[:, None]], 1)).astype(np.int64)
    _, g_ = np.unique(key, axis=0, return_inverse=True)
    g_ = g_.ravel()
    seen = occ >= 0                                            # 全被埋住的点不参与平均
    w = np.bincount(g_, seen.astype(float))
    occ = (np.bincount(g_, np.where(seen, occ, 0.)) / np.maximum(w, 1))[g_]
    val = np.clip(1.05 - gain * occ, lo, 1)
    val = np.clip(1 - np.maximum(0, (1 - val) - .09) * 1.22, lo, 1)     # 大块平面上的轻微遮蔽抹掉，只留墙角、檐下的暗部
    val = np.where(mi[need].repeat(3) == MI['M_Sign'], 1 - (1 - val) * .5, val)     # 招牌和店里的东西有灯照着，暗部减半
    R[need] = val.reshape(-1, 3)
    _ctx.clear()
    return R


# ------------------------------------------------------------------ 转成 Blender 网格
def to_mesh(name, P3, N3, T3, C4, mi, mats):
    import bpy
    me = bpy.data.meshes.new(name)
    v = P3.reshape(-1, 3)
    key = np.round(v * 20000).astype(np.int64)
    _, idx, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel()
    co = v[idx].astype(np.float32)
    F = inv.reshape(-1, 3)
    ok = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])
    F, N3, T3, C4, mi = F[ok], N3[ok], T3[ok], C4[ok], mi[ok]
    n = len(F)
    me.vertices.add(len(co))
    me.vertices.foreach_set('co', co.ravel())
    me.loops.add(n * 3)
    me.loops.foreach_set('vertex_index', F.ravel().astype(np.int32))
    me.polygons.add(n)
    me.polygons.foreach_set('loop_start', np.arange(0, n * 3, 3, dtype=np.int32))
    used = sorted(set(mi.tolist()))
    for u in used:
        me.materials.append(mats[u])
    slot = {u: i for i, u in enumerate(used)}
    me.polygons.foreach_set('material_index', np.array([slot[u] for u in mi.tolist()], np.int32))
    uv = me.uv_layers.new(name='UVMap')
    uv.data.foreach_set('uv', T3.reshape(-1).astype(np.float32))
    ca = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
    ca.data.foreach_set('color_srgb', C4.reshape(-1).astype(np.float32))
    me.color_attributes.active_color = ca
    me.update(calc_edges=True)
    me.polygons.foreach_set('use_smooth', np.ones(n, bool))
    nn = N3.reshape(-1, 3)
    me.normals_split_custom_set(nn.astype(np.float32).tolist())
    me.update()
    return me


def arrays(K, R):
    """整理成 numpy：位置、法线、UV、顶点色(RGBA)、材质、归属、分项"""
    P3 = np.array(K.Pv, np.float64).reshape(-1, 3, 3)
    N3 = np.array(K.Nv, np.float64).reshape(-1, 3, 3)
    T3 = np.array(K.Tv, np.float64).reshape(-1, 3, 2)
    C = np.ones((len(P3), 3, 4), np.float32)
    C[..., 0] = R
    C[..., 1] = np.array(K.Gv, np.float32)
    C[..., 2] = np.array(K.Bv, np.float32)[:, None]
    mi, oi = np.array(K.Mi), np.array(K.Oi)
    auto = oi < 0
    c = P3[:, :, :2].mean(1)
    t = np.clip(((c + 73) // Sink.TILE).astype(int), 0, 2)
    oi = np.where(auto, t[:, 1] * 3 + t[:, 0], oi)
    g = (mi == MI['M_Grass']) & (oi < 9) & (oi % 3 == 1)       # 中间一列材质槽紧，路边零星草地划给东西相邻的块
    oi = np.where(g, oi + np.where(c[:, 0] < 0, -1, 1), oi)
    return P3, N3, T3, C, mi, oi, np.array(K.Sec)
