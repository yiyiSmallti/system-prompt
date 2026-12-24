"""建模工具库：倒角棱柱、旋转体、扫掠、薄片、SDF 雕塑，加权法线、顶点 AO、FBX 导出。

约定：1 单位 = 1 米，+Z 向上，正面朝 -Y。每个 Part 是一块连通的网格，面带标签（top / side / bev …），
上色时按标签给颜色格（C）或贴图区域（X）。Grp 是 Part 的列表，变换和上色会作用到每一块。
"""
import math
import numpy as np
import bpy  # noqa: F401  先载入 bpy 才有 mathutils
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
from mathutils.bvhtree import BVHTree

PI = math.pi
TAU = 2 * PI


def rad(a):
    return a * PI / 180


def unit(a):
    a = np.asarray(a, float)
    n = np.linalg.norm(a, axis=-1, keepdims=True)
    return a / np.where(n < 1e-12, 1, n)


def rotm(axis, deg):
    """绕 x / y / z 或任意向量转 deg 度的 3×3 矩阵。"""
    if isinstance(axis, str):
        axis = dict(x=(1, 0, 0), y=(0, 1, 0), z=(0, 0, 1))[axis]
    x, y, z = unit(axis)
    c, s = math.cos(rad(deg)), math.sin(rad(deg))
    k = 1 - c
    return np.array([[c + x * x * k, x * y * k - z * s, x * z * k + y * s],
                     [y * x * k + z * s, c + y * y * k, y * z * k - x * s],
                     [z * x * k - y * s, z * y * k + x * s, c + z * z * k]])


# ---------------------------------------------------------------- 上色

class C:
    """调色板里的一格。lo..hi 是渐变条上的取值范围（0 深，1 亮）。
    by='z' 按高度，'n' 按法线朝上的程度（金属），'v' / 'u' 按参数坐标，'k' 取定值。lift 是倒角面提亮多少。"""

    def __init__(s, name, lo=.28, hi=.74, by='z', lift=.2, rng=None, mat=None):
        s.name, s.lo, s.hi, s.by, s.lift, s.rng, s.mat = name, lo, hi, by, lift, rng, mat


class X:
    """贴图区域。box 是区域里的子矩形 (u0,v0,u1,v1)，v 从下往上；rot 逆时针转 90° 的次数。"""

    def __init__(s, region, box=(0, 0, 1, 1), rot=0, mat=None, flip=False):
        s.region, s.box, s.rot, s.mat, s.flip = region, box, rot, mat, flip


def as_paint(p):
    return C(p) if isinstance(p, str) else p


# ---------------------------------------------------------------- 网格

class _Ops:
    def mv(s, x=0, y=0, z=0):
        return s._lin(np.eye(3), (x, y, z))

    def at(s, p):
        return s._lin(np.eye(3), p)

    def rot(s, axis, deg, pivot=(0, 0, 0)):
        m = rotm(axis, deg)
        p = np.asarray(pivot, float)
        return s._lin(m, p - m @ p)

    def rx(s, d, p=(0, 0, 0)):
        return s.rot('x', d, p)

    def ry(s, d, p=(0, 0, 0)):
        return s.rot('y', d, p)

    def rz(s, d, p=(0, 0, 0)):
        return s.rot('z', d, p)

    def sc(s, x, y=None, z=None):
        y = x if y is None else y
        z = x if z is None else z
        return s._lin(np.diag([x, y, z]).astype(float), (0, 0, 0))


class Part(_Ops):
    def __init__(s, V, F, T=None, UV=None, ang=42):
        s.V = np.asarray(V, float).reshape(-1, 3)
        s.F = [tuple(int(i) for i in f) for f in F]
        s.T = list(T) if T is not None else ['all'] * len(s.F)
        s.UV = list(UV) if UV is not None else [None] * len(s.F)
        s.paint = {}
        s.ang = ang          # 夹角小于它的边算光滑
        s.N = None           # 每顶点法线（SDF 用），None 则按面算
        s.swayf = None       # 摆动量函数 V -> 0..1
        s.bval = 0.0         # 顶点色 B
        s.lg = None          # 图标里同组的部件之间不画线
        s.ao = 1.0           # AO 强度
        s.solid = True       # 封闭实体（检查时用）

    def _lin(s, m, t):
        s.V = s.V @ m.T + np.asarray(t, float)
        d = np.linalg.det(m)
        if s.N is not None:
            s.N = unit(s.N @ np.linalg.inv(m))
        if d < 0:
            s.F = [f[::-1] for f in s.F]
            s.UV = [None if u is None else list(u)[::-1] for u in s.UV]
        return s

    def warp(s, f):
        """f 接收 N×3 数组，返回同形状的新坐标。"""
        s.V = np.asarray(f(s.V.copy()), float)
        s.N = None
        return s

    def col(s, _all=None, **tags):
        if _all is not None:
            s.paint['all'] = as_paint(_all)
        for k, v in tags.items():
            s.paint[k] = as_paint(v)
        return s

    def sway(s, f):
        s.swayf = f
        return s

    def smooth(s, a):
        s.ang = a
        return s

    def opt(s, **k):
        for a, b in k.items():
            setattr(s, a, b)
        return s

    def c(s):
        import copy
        q = copy.copy(s)
        q.V = s.V.copy()
        q.F, q.T, q.UV, q.paint = list(s.F), list(s.T), list(s.UV), dict(s.paint)
        q.N = None if s.N is None else s.N.copy()
        return q

    def retag(s, f):
        """f(面中心, 面法线, 旧标签) -> 新标签"""
        for i, face in enumerate(s.F):
            P = s.V[list(face)]
            s.T[i] = f(P.mean(0), newell(P), s.T[i])
        return s

    def __add__(s, o):
        return Grp([s]) + o

    @property
    def lo(s):
        return s.V.min(0)

    @property
    def hi(s):
        return s.V.max(0)


class Grp(list, _Ops):
    def _lin(s, m, t):
        for p in s:
            p._lin(m, t)
        return s

    def warp(s, f):
        for p in s:
            p.warp(f)
        return s

    def col(s, _all=None, **tags):
        for p in s:
            p.col(_all, **tags)
        return s

    def sway(s, f):
        for p in s:
            p.sway(f)
        return s

    def smooth(s, a):
        for p in s:
            p.ang = a
        return s

    def opt(s, **k):
        for p in s:
            p.opt(**k)
        return s

    def c(s):
        return Grp([p.c() for p in s])

    def __add__(s, o):
        return Grp(list(s) + ([o] if isinstance(o, Part) else list(o)))

    def __iadd__(s, o):
        s.extend([o] if isinstance(o, Part) else o)
        return s

    @property
    def lo(s):
        return np.min([p.V.min(0) for p in s], 0)

    @property
    def hi(s):
        return np.max([p.V.max(0) for p in s], 0)


def grp(*a):
    g = Grp()
    for x in a:
        g += x
    return g


def ground(g, z=0.0):
    """整体移到贴地。"""
    return g.mv(0, 0, z - g.lo[2])


def center(g):
    """水平居中、贴地。"""
    a, b = g.lo, g.hi
    return g.mv(-(a[0] + b[0]) / 2, -(a[1] + b[1]) / 2, -a[2])


def newell(P):
    Q = np.roll(P, -1, 0)
    n = np.array([((P[:, 1] - Q[:, 1]) * (P[:, 2] + Q[:, 2])).sum(),
                  ((P[:, 2] - Q[:, 2]) * (P[:, 0] + Q[:, 0])).sum(),
                  ((P[:, 0] - Q[:, 0]) * (P[:, 1] + Q[:, 1])).sum()])
    return n / (np.linalg.norm(n) + 1e-30)


# ---------------------------------------------------------------- 二维轮廓（逆时针）

def circle(r, n=16, ry=None, a0=0):
    t = np.arange(n) / n * TAU + rad(a0)
    return np.stack([r * np.cos(t), (r if ry is None else ry) * np.sin(t)], 1)


def rrect(w, h, r, n=3):
    r = min(r, w / 2 - 1e-6, h / 2 - 1e-6)
    if r <= 1e-7:
        return np.array([[-w / 2, -h / 2], [w / 2, -h / 2], [w / 2, h / 2], [-w / 2, h / 2]])
    P = []
    for cx, cy, a in ((w / 2 - r, -h / 2 + r, -90), (w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180)):
        for k in range(n + 1):
            t = rad(a + 90 * k / n)
            P.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    return np.array(P)


def roundpoly(P, r, n=3):
    """多边形每个角倒圆；r 可以是一个数或每角一个。"""
    P = np.asarray(P, float)
    m = len(P)
    rs = [r] * m if np.isscalar(r) else list(r)
    out = []
    for i in range(m):
        a, b, c = P[i - 1], P[i], P[(i + 1) % m]
        u, v = unit(a - b), unit(c - b)
        ang = math.acos(np.clip(u @ v, -1, 1))
        if rs[i] < 1e-7 or ang > PI - 1e-3:
            out.append(b)
            continue
        d = min(rs[i] / math.tan(ang / 2), .49 * np.linalg.norm(a - b), .49 * np.linalg.norm(c - b))
        rr = d * math.tan(ang / 2)
        p0, p1 = b + u * d, b + v * d
        ctr = b + unit(u + v) * (rr / math.sin(ang / 2))
        a0 = math.atan2(*(p0 - ctr)[::-1])
        a1 = math.atan2(*(p1 - ctr)[::-1])
        da = (a1 - a0 + PI) % TAU - PI
        for k in range(n + 1):
            t = a0 + da * k / n
            out.append(ctr + rr * np.array([math.cos(t), math.sin(t)]))
    out = np.array(out)
    keep = np.linalg.norm(out - np.roll(out, 1, 0), axis=1) > 1e-7
    return out[keep]


def star(n, r1, r2, a0=90):
    t = rad(a0) + np.arange(2 * n) * PI / n
    r = np.where(np.arange(2 * n) % 2 == 0, r1, r2)
    return np.stack([r * np.cos(t), r * np.sin(t)], 1)


def heart(s=1, n=24):
    t = np.linspace(0, TAU, n, endpoint=False) + 1e-9
    x = 16 * np.sin(t) ** 3
    y = 13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t)
    P = np.stack([x, y + 2.5], 1)[::-1] / 32 * s
    return ccw(P)


def catmull(P, n=6, closed=True, alpha=.5):
    """过点的样条。n 是每段细分数。P 可以是二维或三维。"""
    P = np.asarray(P, float)
    m = len(P)
    out = []
    rng = range(m if closed else m - 1)
    for i in rng:
        if closed:
            a, b, c, d = P[i - 1], P[i], P[(i + 1) % m], P[(i + 2) % m]
        else:
            b, c = P[i], P[i + 1]
            a = P[i - 1] if i > 0 else 2 * b - c
            d = P[i + 2] if i + 2 < m else 2 * c - b
        t0 = 0
        t1 = t0 + max(np.linalg.norm(b - a), 1e-9) ** alpha
        t2 = t1 + max(np.linalg.norm(c - b), 1e-9) ** alpha
        t3 = t2 + max(np.linalg.norm(d - c), 1e-9) ** alpha
        for k in range(n):
            t = t1 + (t2 - t1) * k / n
            A1 = (t1 - t) / (t1 - t0) * a + (t - t0) / (t1 - t0) * b
            A2 = (t2 - t) / (t2 - t1) * b + (t - t1) / (t2 - t1) * c
            A3 = (t3 - t) / (t3 - t2) * c + (t - t2) / (t3 - t2) * d
            B1 = (t2 - t) / (t2 - t0) * A1 + (t - t0) / (t2 - t0) * A2
            B2 = (t3 - t) / (t3 - t1) * A2 + (t - t1) / (t3 - t1) * A3
            out.append((t2 - t) / (t2 - t1) * B1 + (t - t1) / (t2 - t1) * B2)
    if not closed:
        out.append(P[-1])
    return np.array(out)


def resample(P, n, closed=False):
    """按弧长等距重取 n 个点。"""
    P = np.asarray(P, float)
    Q = np.vstack([P, P[:1]]) if closed else P
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
    t = np.linspace(0, s[-1], n + 1)[:-1] if closed else np.linspace(0, s[-1], n)
    return np.stack([np.interp(t, s, Q[:, k]) for k in range(Q.shape[1])], 1)


def area2(P):
    Q = np.roll(P, -1, 0)
    return .5 * (P[:, 0] * Q[:, 1] - Q[:, 0] * P[:, 1]).sum()


def ccw(P):
    return P if area2(P) > 0 else P[::-1].copy()


WHALE = [(-.50, .00), (-.47, .16), (-.36, .28), (-.17, .32), (.05, .27), (.22, .16), (.33, .13), (.41, .20), (.41, .32),
         (.31, .43), (.24, .52), (.38, .51), (.47, .42), (.56, .50), (.70, .50), (.62, .40), (.53, .32), (.52, .17),
         (.44, .00), (.30, -.13), (.10, -.21), (-.12, -.24), (-.34, -.20), (-.46, -.11)]


def whale2d(s=1, n=3, flip=False):
    """小鲸鱼侧影，头朝 -x（flip 则朝 +x），长约 1.2s。"""
    P = catmull(WHALE, n) * s
    P[:, 0] -= .1 * s
    P[:, 1] -= .1 * s
    if flip:
        P[:, 0] *= -1
    return ccw(P)


def sakura2d(r=1, n=5, k=5):
    """五瓣樱花，瓣尖有缺口。"""
    P = []
    for i in range(n):
        for a, q in ((-36, .42), (-27, .74), (-15, .97), (-6, 1.0), (0, .86), (6, 1.0), (15, .97), (27, .74)):
            t = rad(90 + i * 360 / n + a)
            P.append((q * r * math.cos(t), q * r * math.sin(t)))
    return np.array(P)


def inset(P, d):
    """轮廓往里收 d（逆时针；负数往外扩），角上按斜接。"""
    P = np.asarray(P, float)
    e0 = unit(P - np.roll(P, 1, 0))
    e1 = unit(np.roll(P, -1, 0) - P)
    n0 = np.stack([e0[:, 1], -e0[:, 0]], 1)
    n1 = np.stack([e1[:, 1], -e1[:, 0]], 1)
    m = (n0 + n1) / np.maximum(1 + (n0 * n1).sum(1, keepdims=True), .3)
    return P - m * d


# ---------------------------------------------------------------- 基本体

def skin(R, tags=None, cap0='bot', cap1='top', closed=True, loop=False, ang=42, vs=None):
    """把一串点数相同的环连成面。环从 +走向 看是逆时针时法线朝外。
    cap0 / cap1 是首尾封口的标签（None 不封）；loop 则首尾环相接。"""
    R = [np.asarray(r, float) for r in R]
    m, n = len(R), len(R[0])
    V = np.vstack(R)
    F, T, UV = [], [], []
    per = np.linalg.norm(np.roll(R[m // 2], -1, 0) - R[m // 2], axis=1)
    us = np.r_[0, np.cumsum(per)]
    us = us / us[-1]
    if vs is None:
        L = np.r_[0, np.cumsum([np.linalg.norm(R[i + 1] - R[i], axis=1).mean() for i in range(m - 1)])]
        vs = L / (L[-1] or 1)
    rows = range(m if loop else m - 1)
    for i in rows:
        i2 = (i + 1) % m
        v0, v1 = vs[i], (vs[i2] if i2 > i else 1 + 1 / m)
        for j in range(n if closed else n - 1):
            j2 = (j + 1) % n
            F.append((i * n + j, i * n + j2, i2 * n + j2, i2 * n + j))
            T.append(tags[i] if tags else 'side')
            UV.append([(us[j], v0), (us[j + 1], v0), (us[j + 1], v1), (us[j], v1)])
    if not loop and closed:
        for cap, k in ((cap0, 0), (cap1, m - 1)):
            if cap is None:
                continue
            idx = list(range(k * n, k * n + n))
            if k == 0:
                idx = idx[::-1]
            F.append(tuple(idx))
            T.append(cap)
            UV.append(None)
    p = Part(V, F, T, UV, ang)
    planar(p, [t for t in (cap0, cap1) if t], None)
    return p


def planar(p, tags, axes=None, rect=None):
    """给指定标签的面按平面投影算参数坐标，铺满包围盒（或给定 rect=(x0,y0,x1,y1)）。
    axes=None 时自动取面所在平面，从外面看是正的。"""
    for t in tags:
        fs = [i for i, x in enumerate(p.T) if x == t]
        if not fs:
            continue
        if axes is None:
            n = unit(sum(newell(p.V[list(p.F[i])]) for i in fs))
            if abs(n[2]) > .7:
                ux, uy = np.array([1., 0, 0]) * (1 if n[2] > 0 else -1), np.array([0, 1., 0])
            else:
                uy = np.array([0, 0, 1.])
                ux = unit(np.cross(uy, n))
        else:
            ux, uy = [np.array(a, float) for a in axes]
        idx = sorted({j for i in fs for j in p.F[i]})
        q = np.stack([p.V[idx] @ ux, p.V[idx] @ uy], 1)
        a, b = (q.min(0), q.max(0)) if rect is None else (np.array(rect[:2]), np.array(rect[2:]))
        w = np.where(b - a < 1e-9, 1, b - a)
        for i in fs:
            P = p.V[list(p.F[i])]
            p.UV[i] = [tuple((np.array([v @ ux, v @ uy]) - a) / w) for v in P]
    return p


def _bevel_rings(P, z0, z1, b0, b1, seg, sg=1):
    """返回 [(轮廓, z, 标签)]。sg=-1 用于孔。"""
    R = []
    if b0 > 0:
        for k in range(seg):
            t = PI / 2 * k / seg
            R.append((inset(P, sg * b0 * (1 - math.sin(t))), z0 + b0 * (1 - math.cos(t)), 'bev'))
    R.append((P, z0 + b0, 'side'))
    if b1 > 0:
        for k in range(seg + 1):
            t = PI / 2 * k / seg
            R.append((inset(P, sg * b1 * (1 - math.cos(t))), z1 - b1 + b1 * math.sin(t), 'bev'))
    else:
        R.append((P, z1, 'side'))
    return R


def prism(P, h, b=0, seg=2, b0=None, b1=None, holes=(), z=0, ang=42, hb=None):
    """竖直拉伸的轮廓，上下边倒角 b。holes 是孔的轮廓（逆时针给）。标签 top bot side bev hole。"""
    P = ccw(np.asarray(P, float))
    b0 = b if b0 is None else b0
    b1 = b if b1 is None else b1
    R = _bevel_rings(P, z, z + h, b0, b1, seg)
    rs = [np.c_[q, np.full(len(q), zz)] for q, zz, _ in R]
    p = skin(rs, [t for _, _, t in R[:-1]], cap0='bot' if not holes else None, cap1='top' if not holes else None, ang=ang)
    if holes:
        V, F, T, UV = [p.V], list(p.F), list(p.T), list(p.UV)
        base = len(p.V)
        n = len(P)
        loops = {0: [(list(range(n)), rs[0])], 1: [(list(range((len(rs) - 1) * n, len(rs) * n)), rs[-1])]}
        hb = min(b0, b1) if hb is None else hb
        for H in holes:
            H = ccw(np.asarray(H, float))
            S = _bevel_rings(H, z, z + h, hb, hb, seg, sg=-1)
            hs = [np.c_[q, np.full(len(q), zz)] for q, zz, _ in S]
            q = skin(hs, ['bev' if t == 'bev' else 'hole' for _, _, t in S[:-1]], None, None)
            m = len(H)
            F += [tuple(base + i for i in f[::-1]) for f in q.F]
            T += q.T
            UV += [list(u)[::-1] for u in q.UV]
            V.append(q.V)
            loops[0].append((list(range(base, base + m)), hs[0]))
            loops[1].append((list(range(base + (len(hs) - 1) * m, base + len(hs) * m)), hs[-1]))
            base += len(q.V)
        V = np.vstack(V)
        for k, tag in ((0, 'bot'), (1, 'top')):
            idx = [i for L, _ in loops[k] for i in L]
            tri = tessellate_polygon([[Vector(v) for v in pts] for _, pts in loops[k]])
            for t in tri:
                f = tuple(idx[i] for i in t)
                nz = np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]])[2]
                if abs(nz) < 1e-16:
                    continue
                F.append(f if (nz > 0) == (k == 1) else f[::-1])
                T.append(tag)
                UV.append(None)
        p = Part(V, F, T, UV, ang)
        planar(p, ['top', 'bot'])
    return p


def rbox(w, d, h, r=0, b=0, cs=3, bs=2, z=0, b0=None, b1=None, ang=42):
    """圆角盒，底面在 z、水平居中。四个平侧面标签 front back left right，圆角是 side。"""
    p = prism(rrect(w, d, r, cs), h, b, bs, z=z, b0=b0, b1=b1, ang=ang)
    for i, t in enumerate(p.T):
        if t != 'side':
            continue
        n = newell(p.V[list(p.F[i])])
        for name, v in (('front', (0, -1, 0)), ('back', (0, 1, 0)), ('left', (-1, 0, 0)), ('right', (1, 0, 0))):
            if n @ np.array(v) > .999:
                p.T[i] = name
    for name, ax in (('front', ((1, 0, 0), (0, 0, 1))), ('back', ((-1, 0, 0), (0, 0, 1))), ('left', ((0, -1, 0), (0, 0, 1))), ('right', ((0, 1, 0), (0, 0, 1)))):
        half = (w if name in ('front', 'back') else d) / 2
        planar(p, [name], ax, rect=(-half, z, half, z + h))
    planar(p, ['top'], ((1, 0, 0), (0, 1, 0)), rect=(-w / 2, -d / 2, w / 2, d / 2))
    planar(p, ['bot'], ((-1, 0, 0), (0, 1, 0)), rect=(-w / 2, -d / 2, w / 2, d / 2))
    return p


def fillet(P, n=2):
    """剖面折线倒圆：点写成 (r, z, 半径, 标签)，半径和标签可省。返回 (r,z,标签) 列表。"""
    Q = [(q[0], q[1], q[2] if len(q) > 2 and q[2] else 0, q[3] if len(q) > 3 else None) for q in P]
    out = []
    tag = 'side'
    for i, (x, y, r, t) in enumerate(Q):
        if t:
            tag = t
        b = np.array([x, y])
        if r <= 0 or i in (0, len(Q) - 1):
            out.append((x, y, tag))
            continue
        a, c = np.array(Q[i - 1][:2]), np.array(Q[i + 1][:2])
        u, v = unit(a - b), unit(c - b)
        ang = math.acos(np.clip(u @ v, -1, 1))
        if ang > PI - 1e-3:
            out.append((x, y, tag))
            continue
        d = min(r / math.tan(ang / 2), .49 * np.linalg.norm(a - b), .49 * np.linalg.norm(c - b))
        rr = d * math.tan(ang / 2)
        p0 = b + u * d
        ctr = b + unit(u + v) * (rr / math.sin(ang / 2))
        a0 = math.atan2(*(p0 - ctr)[::-1])
        p1 = b + v * d
        a1 = math.atan2(*(p1 - ctr)[::-1])
        da = (a1 - a0 + PI) % TAU - PI
        prev = out[-1][2] if out else tag
        for k in range(n + 1):
            q = a0 + da * k / n
            out.append((ctr[0] + rr * math.cos(q), ctr[1] + rr * math.sin(q), tag if k == n else ('bev' if k < n else prev)))
    return out


def lathe(prof, n=24, ang=42, planar_tags=('top', 'bot'), a0=0, smooth=None):
    """旋转体。prof 是从下往上、沿外壁走的 (r, z[, 标签])，拐进里面就成空心。r=0 收成一个点。"""
    P = [(q[0], q[1], q[2] if len(q) > 2 else 'side') for q in prof]
    V, idx = [], []
    for r, z, _ in P:
        if r < 1e-9:
            idx.append([len(V)] * n)
            V.append((0, 0, z))
        else:
            idx.append(list(range(len(V), len(V) + n)))
            for j in range(n):
                t = TAU * j / n + rad(a0)
                V.append((r * math.cos(t), r * math.sin(t), z))
    L = np.r_[0, np.cumsum([math.dist(P[i][:2], P[i + 1][:2]) for i in range(len(P) - 1)])]
    rng = {}
    for i in range(len(P) - 1):
        a, b = rng.get(P[i][2], (1e9, -1e9))
        rng[P[i][2]] = (min(a, L[i]), max(b, L[i + 1]))
    F, T, UV = [], [], []
    for i in range(len(P) - 1):
        t = P[i][2]
        a, b = rng[t]
        v0, v1 = (L[i] - a) / (b - a + 1e-12), (L[i + 1] - a) / (b - a + 1e-12)
        for j in range(n):
            k = (j + 1) % n
            f = (idx[i][j], idx[i][k], idx[i + 1][k], idx[i + 1][j])
            u = [(j / n, v0), ((j + 1) / n, v0), ((j + 1) / n, v1), (j / n, v1)]
            if P[i][0] < 1e-9 and P[i + 1][0] < 1e-9:
                continue
            if P[i][0] < 1e-9:
                f, u = f[1:], [((j + .5) / n, v0), u[2], u[3]]
            elif P[i + 1][0] < 1e-9:
                f, u = f[:3], [u[0], u[1], ((j + .5) / n, v1)]
            F.append(f)
            T.append(t)
            UV.append(u)
    p = Part(V, F, T, UV, ang)
    p.solid = P[0][0] < 1e-9 and P[-1][0] < 1e-9
    planar(p, planar_tags)
    return p


def cyl(r, h, b=0, n=20, bs=2, z=0, r2=None):
    r2 = r if r2 is None else r2
    return lathe(fillet([(0, z, 0, 'bot'), (r, z, b, 'side'), (r2, z + h, b, 'top'), (0, z + h)], bs), n)


def ell(rx, ry=None, rz=None, n=16, m=10):
    """椭球，中心在原点。"""
    ry = rx if ry is None else ry
    rz = rx if rz is None else rz
    p = lathe([(math.sin(PI * k / m), -math.cos(PI * k / m)) for k in range(m + 1)], n, 180)
    return p.sc(rx, ry, rz)


def torus(R, r, n=28, m=10, ry=None):
    t = np.arange(n) / n * TAU
    return tube(np.stack([R * np.cos(t), R * np.sin(t), 0 * t], 1), r, m, closed=True, ry=ry)


def frames(P, closed=False, up=None):
    """沿路径的标架 (a, b, t)，右手系。up 给定则 b 尽量朝 up，否则平行移动。"""
    P = np.asarray(P, float)
    if closed:
        t = unit(np.roll(P, -1, 0) - np.roll(P, 1, 0))
    else:
        t = np.gradient(P, axis=0) if len(P) > 2 else np.repeat((P[1] - P[0])[None], len(P), 0)
        t = unit(t)
    n = len(P)
    if up is not None:
        up = np.broadcast_to(np.asarray(up, float), t.shape)
        a = np.cross(up, t)
        bad = np.linalg.norm(a, axis=1) < 1e-6
        if bad.any():
            a[bad] = np.cross(np.array([0, 1., .01]), t[bad])
        a = unit(a)
        return a, np.cross(t, a), t
    ref = np.array([0, 0, 1.]) if abs(t[0][2]) < .9 else np.array([0, 1., 0])
    A = [unit(np.cross(ref, t[0]))]
    for i in range(1, n):
        v = np.cross(t[i - 1], t[i])
        s = np.linalg.norm(v)
        a = A[-1]
        if s > 1e-9:
            a = rotm(v / s, math.degrees(math.atan2(s, t[i - 1] @ t[i]))) @ a
        A.append(unit(a - t[i] * (a @ t[i])))
    A = np.array(A)
    if closed:
        v = np.cross(t[-1], t[0])
        s = np.linalg.norm(v)
        a = A[-1] if s < 1e-9 else rotm(v / s, math.degrees(math.atan2(s, t[-1] @ t[0]))) @ A[-1]
        b0 = np.cross(t[0], A[0])
        tw = math.atan2(a @ b0, a @ A[0])
        for i in range(n):
            A[i] = rotm(t[i], -math.degrees(tw) * i / n) @ A[i]
    return A, np.cross(t, A), t


def sweep(sec, path, closed=False, up=None, scale=None, roll=None, caps=True, ang=42, sy=None):
    """把二维截面沿路径扫掠。scale / sy 是每点的缩放，roll 是每点的扭转角度。"""
    path = np.asarray(path, float)
    a, b, t = frames(path, closed, up)
    n = len(path)
    sx = np.ones(n) if scale is None else np.asarray(scale, float) * np.ones(n)
    sy = sx if sy is None else np.asarray(sy, float) * np.ones(n)
    ro = np.zeros(n) if roll is None else np.asarray(roll, float) * np.ones(n)
    sec = ccw(np.asarray(sec, float))
    R = []
    for i in range(n):
        c, s = math.cos(rad(ro[i])), math.sin(rad(ro[i]))
        A, B = a[i] * c + b[i] * s, b[i] * c - a[i] * s
        R.append(path[i] + np.outer(sec[:, 0] * sx[i], A) + np.outer(sec[:, 1] * sy[i], B))
    return skin(R, None, 'cap0' if caps else None, 'cap1' if caps else None, loop=closed, ang=ang)


def tube(path, r, m=8, closed=False, up=None, caps=True, ry=None, round_ends=False, scale=None):
    path = np.asarray(path, float)
    r_ = np.ones(len(path)) * r if scale is None else r * np.asarray(scale, float)
    if round_ends and not closed:
        t0, t1 = unit(path[0] - path[1]), unit(path[-1] - path[-2])
        a, b = r_[0], r_[-1]
        path = np.vstack([path[0] + t0 * a * .95, path[0] + t0 * a * .6, path, path[-1] + t1 * b * .6, path[-1] + t1 * b * .95])
        r_ = np.r_[a * .35, a * .8, r_, b * .8, b * .35]
    sec = circle(1, m, ry=None if ry is None else ry / r)
    return sweep(sec, path, closed, up, scale=r_, caps=caps, ang=60)


def capsule(a, b, r, m=10, r2=None):
    a, b = np.asarray(a, float), np.asarray(b, float)
    r2 = r if r2 is None else r2
    t = unit(b - a)
    k = [(-1., 0.), (-.92, .39), (-.7, .71), (-.38, .92), (0, 1.)]
    path = [a + t * r * x for x, _ in k] + [b - t * r2 * x for x, _ in k[::-1]]
    s = [max(y, 1e-3) * r for _, y in k] + [max(y, 1e-3) * r2 for _, y in k[::-1]]
    return sweep(circle(1, m), path, scale=s, ang=80)


def sheet(f, nu, nv, th=.0006, ang=50, tags=('front', 'back', 'edge'), mask=None):
    """薄片：f(U,V) 返回 (x,y,z) 数组，U、V 在 0..1。正面法线是 dU×dV。mask(i,j) 为假的格子不要。"""
    u, v = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1))
    P = np.stack(np.broadcast_arrays(*[np.asarray(q, float) for q in f(u, v)], u)[:3], -1).astype(float)
    e = 1e-4
    pu = np.stack(np.broadcast_arrays(*f(u + e, v), u)[:3], -1) - np.stack(np.broadcast_arrays(*f(u - e, v), u)[:3], -1)
    pv = np.stack(np.broadcast_arrays(*f(u, v + e), u)[:3], -1) - np.stack(np.broadcast_arrays(*f(u, v - e), u)[:3], -1)
    n = np.cross(pu, pv)
    L = np.linalg.norm(n, axis=-1, keepdims=True)
    flat = L[..., 0] < 1e-14
    n = n / np.where(L < 1e-14, 1, L)
    if flat.any():
        good = unit(n[~flat].mean(0))
        n[flat] = good
    A, B = P + n * th / 2, P - n * th / 2
    m = (nu + 1) * (nv + 1)
    V = np.vstack([A.reshape(-1, 3), B.reshape(-1, 3)])
    F, T, UV = [], [], []
    ok = np.ones((nv, nu), bool) if mask is None else np.array([[mask(i, j) for i in range(nu)] for j in range(nv)])
    I = lambda i, j: j * (nu + 1) + i
    for j in range(nv):
        for i in range(nu):
            if not ok[j, i]:
                continue
            q = (I(i, j), I(i + 1, j), I(i + 1, j + 1), I(i, j + 1))
            w = [(i / nu, j / nv), ((i + 1) / nu, j / nv), ((i + 1) / nu, (j + 1) / nv), (i / nu, (j + 1) / nv)]
            F.append(q)
            T.append(tags[0])
            UV.append(w)
            F.append(tuple(m + k for k in q[::-1]))
            T.append(tags[1])
            UV.append([(1 - a, b) for a, b in w[::-1]])
            for (k0, k1), (di, dj) in (((0, 1), (0, -1)), ((1, 2), (1, 0)), ((2, 3), (0, 1)), ((3, 0), (-1, 0))):
                a, b = i + di, j + dj
                if 0 <= a < nu and 0 <= b < nv and ok[b, a]:
                    continue
                F.append((m + q[k0], m + q[k1], q[k1], q[k0]))
                T.append(tags[2])
                UV.append([(w[k0][0], 0), (w[k1][0], 0), (w[k1][0], 1), (w[k0][0], 1)])
    return Part(V, F, T, UV, ang)


def poly(V, F, tags=None, ang=20):
    return Part(V, F, tags, None, ang)


def hull(V, ang=20):
    """凸包，共面三角形合成一个面。"""
    from scipy.spatial import ConvexHull
    V = np.asarray(V, float)
    H = ConvexHull(V)
    c = V.mean(0)
    groups = {}
    for s, e in zip(H.simplices, H.equations):
        key = tuple(np.round(e, 5))
        groups.setdefault(key, set()).update(int(i) for i in s)
    F = []
    for e, ids in sorted(groups.items()):
        n = np.array(e[:3])
        ids = sorted(ids)
        m = V[ids].mean(0)
        a = unit(V[ids[0]] - m)
        b = np.cross(n, a)
        ids.sort(key=lambda i: math.atan2((V[i] - m) @ b, (V[i] - m) @ a))
        F.append(tuple(ids))
    return Part(V, F, ['face'] * len(F), None, ang)


def bevel(p, w, seg=1, min_ang=15, prof=.5):
    """用 bmesh 给任意多面体的硬边倒角；新面标签 bev。会丢参数坐标。"""
    import bmesh
    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in p.V]
    tags = sorted(set(p.T)) + ['bev']
    for f, t in zip(p.F, p.T):
        q = bm.faces.new([vs[i] for i in f])
        q.material_index = tags.index(t)
    bm.normal_update()
    es = [e for e in bm.edges if len(e.link_faces) == 2 and math.degrees(e.calc_face_angle(0)) > min_ang]
    bmesh.ops.bevel(bm, geom=es, offset=w, offset_type='OFFSET', segments=seg, profile=prof, affect='EDGES', clamp_overlap=True, material=len(tags) - 1)
    bm.verts.ensure_lookup_table()
    bm.verts.index_update()
    V = np.array([v.co[:] for v in bm.verts])
    F = [tuple(v.index for v in f.verts) for f in bm.faces]
    T = [tags[f.material_index] for f in bm.faces]
    bm.free()
    q = Part(V, F, T, None, max(p.ang, 60))
    q.paint = dict(p.paint)
    return q


# ---------------------------------------------------------------- SDF 雕塑

def smin(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def s_ell(P, c, r):
    q = (P - np.asarray(c, float)) / np.asarray(r, float)
    k0 = np.linalg.norm(q, axis=-1)
    k1 = np.linalg.norm(q / np.asarray(r, float), axis=-1)
    return k0 * (k0 - 1) / np.maximum(k1, 1e-9)


def s_cap(P, a, b, r1, r2=None):
    """圆锥胶囊。"""
    r2 = r1 if r2 is None else r2
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    h = np.clip(((P - a) @ d) / (d @ d), 0, 1)
    return np.linalg.norm(P - a - h[..., None] * d, axis=-1) - (r1 + (r2 - r1) * h)


def s_rot(P, m, c):
    return (P - np.asarray(c, float)) @ np.asarray(m)


def sdf(f, lo, hi, res, target, tagf=None, uv='xz', newton=4):
    """等值面：表面网格 -> 投影到零面 -> 精简到 target 个三角面 -> 再投影，法线取梯度。"""
    import bpy
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    n = np.maximum(np.ceil((hi - lo) / res).astype(int), 3) + 1
    ax = [lo[i] + np.arange(n[i]) * res for i in range(3)]
    G = np.stack(np.meshgrid(*ax, indexing='ij'), -1)
    D = f(G.reshape(-1, 3)).reshape(n)
    S = D < 0
    nc = n - 1
    acc = np.zeros((*nc, 3))
    cnt = np.zeros(nc)
    quads = []
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3
        s0 = [slice(None)] * 3
        s1 = [slice(None)] * 3
        s0[a], s1[a] = slice(0, -1), slice(1, None)
        ch = S[tuple(s0)] != S[tuple(s1)]
        ii = np.argwhere(ch)
        d0 = D[tuple(s0)][ch]
        d1 = D[tuple(s1)][ch]
        t = d0 / (d0 - d1)
        p = lo + ii * res
        p[:, a] += t * res
        sgn = S[tuple(s0)][ch]
        cells = []
        for db, dc in ((0, 0), (-1, 0), (-1, -1), (0, -1)):
            q = ii.copy()
            q[:, b] += db
            q[:, c] += dc
            good = np.all((q >= 0) & (q < nc), 1)
            np.add.at(acc, tuple(q[good].T), p[good])
            np.add.at(cnt, tuple(q[good].T), 1)
            cells.append((q, good))
        g = np.all([x[1] for x in cells], 0)
        quads.append((np.stack([x[0][g] for x in cells], 1), sgn[g]))
    used = cnt > 0
    idx = -np.ones(nc, int)
    idx[used] = np.arange(used.sum())
    V = acc[used] / cnt[used][:, None]
    F = []
    for q, sg in quads:
        k = idx[q[..., 0], q[..., 1], q[..., 2]]
        k[~sg] = k[~sg][:, ::-1]
        F.append(k)
    F = np.vstack(F)

    def grad(P):
        h = res * .05
        g = np.stack([f(P + np.eye(3)[i] * h) - f(P - np.eye(3)[i] * h) for i in range(3)], -1) / (2 * h)
        return g

    def proj(P, it):
        for _ in range(it):
            g = grad(P)
            step = (f(P) / np.maximum((g * g).sum(-1), 1e-6))[:, None] * g
            L = np.linalg.norm(step, axis=1, keepdims=True)
            P = P - step * np.minimum(1, res / np.maximum(L, 1e-12))
        return P

    V = proj(V, newton)
    me = bpy.data.meshes.new('sdf')
    me.from_pydata(V.tolist(), [], F.tolist())
    ob = bpy.data.objects.new('sdf', me)
    bpy.context.scene.collection.objects.link(ob)
    t = ob.modifiers.new('t', 'TRIANGULATE')
    t.quad_method = 'SHORTEST_DIAGONAL'
    if len(F) * 2 > target:
        d = ob.modifiers.new('d', 'DECIMATE')
        d.ratio = target / (len(F) * 2)
    bpy.context.view_layer.update()
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    V = np.array([v.co[:] for v in ev.vertices])
    F = [tuple(p.vertices) for p in ev.polygons]
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    V = proj(V, 2)
    p = Part(V, F, None, None, 180)
    p.N = unit(grad(V))
    if tagf:
        p.retag(lambda c, n, t: tagf(c, n))
    a, b = V.min(0), V.max(0)
    i, j = dict(xz=(0, 2), yz=(1, 2), xy=(0, 1))[uv]
    p.UV = [[((V[k, i] - a[i]) / (b[i] - a[i]), (V[k, j] - a[j]) / (b[j] - a[j])) for k in f] for f in p.F]
    return p


# ---------------------------------------------------------------- 路径

def bez(*P, n=12):
    P = np.asarray(P, float)
    t = np.linspace(0, 1, n + 1)[:, None]
    k = len(P) - 1
    return sum(math.comb(k, i) * (1 - t) ** (k - i) * t ** i * P[i] for i in range(k + 1))


def arc(c, r, a0, a1, n=12, plane='xz'):
    t = np.radians(np.linspace(a0, a1, n + 1))
    x, y = r * np.cos(t), r * np.sin(t)
    o = np.zeros_like(x)
    P = dict(xz=(x, o, y), xy=(x, y, o), yz=(o, x, y))[plane]
    return np.stack(P, 1) + np.asarray(c, float)


def helix(r, pitch, turns, n=16, r2=None, z0=0, a0=0):
    m = int(n * turns)
    t = np.linspace(0, turns * TAU, m + 1)
    R = np.linspace(r, r if r2 is None else r2, m + 1)
    return np.stack([R * np.cos(t + rad(a0)), R * np.sin(t + rad(a0)), z0 + pitch * t / TAU], 1)


def ribbon(path, w, th=.0008, up=(0, 0, 1), taper=None, nw=1):
    """带子：沿路径的薄片，宽度方向垂直于走向和 up。"""
    path = np.asarray(path, float)
    a, b, t = frames(path, False, up)
    n = len(path)
    k = np.ones(n) if taper is None else np.asarray(taper, float)

    def f(u, v):
        s = np.clip(v, 0, 1) * (n - 1)
        i = np.clip(np.floor(s).astype(int), 0, n - 2)
        q = (s - i)[..., None]
        P = path[i] * (1 - q) + path[i + 1] * q
        A = a[i] * (1 - q) + a[i + 1] * q
        K = k[i] * (1 - q[..., 0]) + k[i + 1] * q[..., 0]
        W = P + A * ((u - .5) * w * K)[..., None]
        return W[..., 0], W[..., 1], W[..., 2]
    return sheet(f, nw, n - 1, th)


def bow(w=.06, h=.03, th=.006, tail=.05, tw=.014, seg=8, knot=True, tails=True):
    """蝴蝶结，正面朝 -Y，结心在原点。"""
    g = Grp()
    for s in (-1, 1):
        def f(u, v, s=s):
            a = u * TAU
            x = s * w * (.5 - .5 * np.cos(a)) * .98
            wide = h * (.32 + .68 * np.sin(np.clip(u, 0, 1) * PI) ** .8)
            y = -th * np.sin(a) * (1.1 + .3 * v)
            z = (v - .5) * wide + .1 * h * np.sin(a)
            return x, y * s, z
        g += sheet(f, seg * 2, 2, .0012)
    if knot:
        g += ell(w * .16, th * 1.15, h * .24, 8, 5)
    if tails:
        for s in (-1, 1):
            P = bez((0, .001, -h * .08), (s * w * .1, .004, -tail * .4), (s * w * .28, -.002, -tail * .6), (s * w * .42, .001, -tail), n=6) + [0, .0006 * s, 0]      # 两条错开，免得叠在一个面上
            q = ribbon(P, tw, .001, up=(0, -1, 0), taper=np.linspace(.55, 1.15, 7))
            g += q
    return g


# ---------------------------------------------------------------- 收尾：法线、三角化、AO

def corner_normals(p):
    """按面积加权的分段光滑法线：大平面保持平整，倒角负责过渡。"""
    V, F = p.V, p.F
    if p.N is not None:
        return [p.N[list(f)] for f in F]
    fn, fa = [], []
    for f in F:
        P = V[list(f)]
        Q = np.roll(P, -1, 0)
        n = .5 * np.cross(P, Q).sum(0)
        a = np.linalg.norm(n)
        fa.append(a)
        fn.append(n / a if a > 1e-18 else np.zeros(3))
    fn, fa = np.array(fn), np.array(fa)
    edges, vf = {}, {}
    for i, f in enumerate(F):
        for a, b in zip(f, f[1:] + f[:1]):
            edges.setdefault((min(a, b), max(a, b)), []).append(i)
        for v in f:
            vf.setdefault(v, []).append(i)
    ct = math.cos(rad(p.ang))
    link = {}
    for (a, b), fs in edges.items():
        if len(fs) == 2 and (fn[fs[0]] @ fn[fs[1]] >= ct or fa[fs[0]] < 1e-18 or fa[fs[1]] < 1e-18):
            for v in (a, b):
                link.setdefault(v, []).append(fs)
    res = {}
    for v, fs in vf.items():
        root = {i: i for i in fs}

        def find(i):
            while root[i] != i:
                i = root[i]
            return i
        for a, b in link.get(v, ()):
            ra, rb = find(a), find(b)
            if ra != rb:
                root[ra] = rb
        sums = {}
        for i in fs:
            r = find(i)
            sums[r] = sums.get(r, 0) + fn[i] * fa[i]
        for i in fs:
            s = sums[find(i)]
            L = np.linalg.norm(s)
            res[(i, v)] = s / L if L > 1e-20 else fn[i]
    return [np.array([res[(i, v)] for v in f]) for i, f in enumerate(F)]


def triangulate(V, f):
    """多边形切成三角形，返回角序号三元组。"""
    n = len(f)
    if n == 3:
        return [(0, 1, 2)]
    P = V[list(f)]
    if n == 4:
        def q(a, b, c):
            return np.cross(P[b] - P[a], P[c] - P[a])
        nn = newell(P)
        d0 = min(q(0, 1, 2) @ nn, q(0, 2, 3) @ nn)
        d1 = min(q(0, 1, 3) @ nn, q(1, 2, 3) @ nn)
        l0, l1 = np.linalg.norm(P[0] - P[2]), np.linalg.norm(P[1] - P[3])
        eps = 1e-14
        if d1 <= eps < d0 or (d0 > eps and d1 > eps and l0 <= l1 * 1.0001):
            return [(0, 1, 2), (0, 2, 3)]
        return [(0, 1, 3), (1, 2, 3)]
    nn = newell(P)
    Q = np.roll(P, -1, 0)
    cr = np.cross(P - np.roll(P, 1, 0), Q - P) @ nn
    if (cr > -1e-12).all():        # 凸：来回穿，避免一头扎的细长扇形
        out = []
        i, j = 0, n - 1
        side = True
        while j - i > 1:
            if side:
                out.append((i, i + 1, j))
                i += 1
            else:
                out.append((i, j - 1, j))
                j -= 1
            side = not side
        return out
    tri = tessellate_polygon([[Vector(v) for v in P]])
    return [t if np.cross(P[t[1]] - P[t[0]], P[t[2]] - P[t[0]]) @ nn > 0 else t[::-1] for t in tri]


class Mesh:
    """三角化后的网格数组。P 顶点；I 三角顶点号；N UV Col 每角；M 材质名；pid 部件号；lg 线条分组。"""
    pass


def assemble(parts, atlas):
    """把部件合成一个网格，算法线、贴图坐标。顶点色先填默认，AO 由 bake 写。"""
    out = Mesh()
    Ps, I, N, UV, M, pid, lgs, sway, bv, ao, tags = [], [], [], [], [], [], [], [], [], [], []
    base = 0
    lgmap = {}
    for k, p in enumerate(parts):
        cn = corner_normals(p)
        z0, z1 = p.V[:, 2].min(), p.V[:, 2].max()
        sw = np.zeros(len(p.V)) if p.swayf is None else np.clip(p.swayf(p.V), 0, 1) * np.ones(len(p.V))
        lg = lgmap.setdefault(('g', p.lg) if p.lg is not None else ('p', k), len(lgmap))
        for f, t, uv, nn in zip(p.F, p.T, p.UV, cn):
            paint = p.paint.get(t)
            if paint is None:
                if t in ('front', 'back', 'left', 'right', 'hole'):
                    paint = p.paint.get('side')
                paint = paint or p.paint.get('all')
            if paint is None:
                raise ValueError(f'part {k} tag {t} has no paint; tags={sorted(set(p.T))} paint={sorted(p.paint)}')
            P = p.V[list(f)]
            if isinstance(paint, C):
                a, b = paint.rng or (z0, z1)
                if paint.by == 'z':
                    q = (P[:, 2] - a) / (b - a) if b - a > 1e-9 else np.full(len(P), .5)
                elif paint.by == 'n':
                    q = .5 + .5 * nn[:, 2]
                elif paint.by in 'uv' and uv is not None:
                    q = np.array([w[0 if paint.by == 'u' else 1] for w in uv])
                else:
                    q = np.full(len(P), .5)
                q = paint.lo + (paint.hi - paint.lo) * np.clip(q, 0, 1)
                if t == 'bev':
                    q = q + paint.lift * (.45 + .55 * np.clip(nn[:, 2], -.6, 1))
                w, mat = atlas.cell(paint.name, np.clip(q, 0, 1))
                mat = paint.mat or mat
            else:
                if uv is None:
                    raise ValueError(f'tag {t} has no param uv')
                w, mat = atlas.region(paint, np.asarray(uv, float))
                mat = paint.mat or mat
            for tri in triangulate(p.V, f):
                g = [f[i] for i in tri]
                a, b, c = p.V[g]
                if np.linalg.norm(np.cross(b - a, c - a)) < 3e-12:      # 一平方微米以下的碎面
                    continue
                I.append([base + i for i in g])
                N.append([nn[i] for i in tri])
                UV.append([w[i] for i in tri])
                M.append(mat)
                pid.append(k)
                lgs.append(lg)
                sway.append([sw[i] for i in g])
                bv.append(p.bval)
                ao.append(p.ao)
                tags.append(t)
        Ps.append(p.V)
        base += len(p.V)
    out.P = np.vstack(Ps)
    out.I = np.array(I, int)
    out.N = np.array(N)
    out.UV = np.array(UV)
    out.M = M
    out.pid = np.array(pid)
    out.lg = np.array(lgs)
    out.aok = np.array(ao)
    out.Col = np.ones((len(I), 3, 4))
    out.Col[..., 1] = np.array(sway)
    out.Col[..., 2] = np.array(bv)[:, None]
    used = np.unique(out.I)
    re = -np.ones(len(out.P), int)
    re[used] = np.arange(len(used))
    out.P, out.I = out.P[used], re[out.I]
    return out


def _dirs(n):
    i = np.arange(n) + .5
    z = np.sqrt(1 - i / n)           # 余弦加权
    r = np.sqrt(1 - z * z)
    t = i * PI * (3 - math.sqrt(5))
    return np.stack([r * np.cos(t), r * np.sin(t), z], 1)


def bake(meshes, glow=(), rays=44, reach=.32, floor=.55, gnd=True):
    """顶点 AO 写进 R。meshes 一起参与遮挡；glow 里的材质不遮挡也不变暗。"""
    P = np.vstack([m.P for m in meshes])
    off = np.r_[0, np.cumsum([len(m.P) for m in meshes])]
    T = np.vstack([m.I[[x not in glow for x in m.M]] + o for m, o in zip(meshes, off) if len(m.I)])
    size = np.linalg.norm(P.max(0) - P.min(0))
    dist = size * reach
    tree = BVHTree.FromPolygons([Vector(v) for v in P], T.tolist(), epsilon=0)
    D = _dirs(rays)
    eps = size * 6e-4
    zmin = P[:, 2].min()
    for m in meshes:
        key = np.round(np.c_[m.I.reshape(-1), m.N.reshape(-1, 3) * 200]).astype(int)
        uq, inv = np.unique(key, axis=0, return_inverse=True)
        first = np.zeros(len(uq), int)
        first[inv[::-1]] = np.arange(len(key))[::-1]
        val = np.zeros(len(uq))
        nn = m.N.reshape(-1, 3)
        # 往面内缩一点再发射线，免得贴在邻件里的顶点整片发黑
        cen = np.repeat(m.P[m.I].mean(1), 3, 0)
        pp = m.P[m.I.reshape(-1)]
        for k, i in enumerate(first):
            n = nn[i]
            p = pp[i] + (cen[i] - pp[i]) * .06 + n * eps
            a = unit(np.cross(n, (0, 0, 1.) if abs(n[2]) < .9 else (1., 0, 0)))
            b = np.cross(n, a)
            W = D[:, :1] * a + D[:, 1:2] * b + D[:, 2:] * n
            o = 0.
            pv = Vector(p)
            for w in W:
                h = tree.ray_cast(pv, Vector(w), dist)
                q = 0.
                if h[0] is not None:
                    q = 1 - h[3] / dist * .85
                if gnd and w[2] < -.05:
                    g = (p[2] - zmin) / -w[2]
                    if g < dist:
                        q = max(q, .7 * (1 - g / dist))
                o += q
            val[k] = o / len(W)
        r = 1 - np.clip(val, 0, 1) ** 1.05 * 1.12
        r = floor + (1 - floor) * np.clip(r, 0, 1)
        r = r[inv].reshape(-1, 3)
        r = 1 - (1 - r) * m.aok[:, None]
        r[[x in glow for x in m.M]] = 1
        m.Col[..., 0] = np.clip(r, floor, 1)


# ---------------------------------------------------------------- Blender 对象与导出

SETTINGS = dict(axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_UNITS',
                bake_space_transform=True, mesh_smooth_type='FACE', object_types={'MESH', 'EMPTY'},
                use_selection=True, add_leaf_bones=False, bake_anim=False, use_mesh_modifiers=True,
                path_mode='STRIP', use_custom_props=True)


def to_object(m, name, mats, origin=(0, 0, 0)):
    """Mesh -> bpy 对象。origin 是对象原点（转轴），顶点存相对坐标。"""
    import bpy
    me = bpy.data.meshes.new(name)
    P = m.P - np.asarray(origin, float)
    n = len(m.I)
    me.vertices.add(len(P))
    me.vertices.foreach_set('co', P.astype(np.float32).ravel())
    me.loops.add(n * 3)
    me.loops.foreach_set('vertex_index', m.I.astype(np.int32).ravel())
    me.polygons.add(n)
    me.polygons.foreach_set('loop_start', np.arange(0, n * 3, 3, dtype=np.int32))
    names = sorted(set(m.M))
    for k in names:
        me.materials.append(mats[k])
    me.polygons.foreach_set('material_index', np.array([names.index(x) for x in m.M], np.int32))
    uv = me.uv_layers.new(name='UVMap')
    uv.data.foreach_set('uv', m.UV.astype(np.float32).ravel())
    me.update(calc_edges=True)
    me.validate(verbose=False)
    if len(me.polygons) != n:
        raise ValueError(f'{name}: {n - len(me.polygons)} bad faces dropped')
    me.polygons.foreach_set('use_smooth', np.ones(n, bool))
    me.normals_split_custom_set([tuple(x) for x in m.N.reshape(-1, 3)])
    ca = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
    ca.data.foreach_set('color_srgb', m.Col.astype(np.float32).ravel())
    me.color_attributes.active_color = ca
    ob = bpy.data.objects.new(name, me)
    ob.location = origin
    bpy.context.scene.collection.objects.link(ob)
    return ob


def export_fbx(path, root, objs):
    """单件不转；根在原点；时间戳固定，重跑字节一致。"""
    import bpy, datetime
    import io_scene_fbx.export_fbx_bin as xb

    class _DT(datetime.datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 4, 8, 3, 0, 0)
    shim = type('m', (), {'datetime': _DT, '__getattr__': lambda s, k: getattr(datetime, k)})()
    keep = xb.datetime
    xb.datetime = shim if hasattr(keep, 'datetime') else _DT
    try:
        bpy.ops.object.select_all(action='DESELECT')
        for o in [root] + objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = root
        bpy.context.view_layer.update()
        bpy.ops.export_scene.fbx(filepath=str(path), **SETTINGS)
    finally:
        xb.datetime = keep
