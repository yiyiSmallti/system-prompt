"""网格工具库。所有几何先进 Python 列表，最后一次写进 Blender。

坐标用 Blender 场景坐标：X 东、Y 北、Z 上（= Unity 的 x、z、y）。
贴图参数统一写 REG 里的名字，见 paint.py。
"""
import math, random, zlib
import bpy                                     # noqa: 先导入 bpy 才有 mathutils
from mathutils.geometry import tessellate_polygon
from mathutils import Vector

TAU = math.tau


def unit(v):
    n = math.sqrt(v[0] ** 2 + v[1] ** 2 + v[2] ** 2) or 1.
    return (v[0] / n, v[1] / n, v[2] / n)


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def add(a, b, k=1.):
    return (a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k)


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def dist(a, b):
    return math.dist(a, b)


class Fr:
    """右手坐标架。房子用：x 右、y 往里、z 上；墙面用：x 右、y 上、z 朝外。"""
    __slots__ = ('o', 'x', 'y', 'z')

    def __init__(s, o=(0., 0., 0.), x=(1., 0., 0.), y=(0., 1., 0.), z=(0., 0., 1.)):
        s.o, s.x, s.y, s.z = o, x, y, z

    def p(s, a, b, c):
        o, x, y, z = s.o, s.x, s.y, s.z
        return (o[0] + x[0] * a + y[0] * b + z[0] * c, o[1] + x[1] * a + y[1] * b + z[1] * c, o[2] + x[2] * a + y[2] * b + z[2] * c)

    def d(s, a, b, c):
        x, y, z = s.x, s.y, s.z
        return (x[0] * a + y[0] * b + z[0] * c, x[1] * a + y[1] * b + z[1] * c, x[2] * a + y[2] * b + z[2] * c)

    def at(s, a, b, c, yaw=0.):
        """平移，再绕自己的 z 转 yaw 度。"""
        t = math.radians(yaw)
        k, n = math.cos(t), math.sin(t)
        return Fr(s.p(a, b, c), s.d(k, n, 0), s.d(-n, k, 0), s.z)

    def pitch(s, deg):
        """绕自己的 x 转。"""
        t = math.radians(deg)
        k, n = math.cos(t), math.sin(t)
        return Fr(s.o, s.x, s.d(0, k, n), s.d(0, -n, k))

    def roll(s, deg):
        """绕自己的 y 转。"""
        t = math.radians(deg)
        k, n = math.cos(t), math.sin(t)
        return Fr(s.o, s.d(k, 0, -n), s.y, s.d(n, 0, k))

    def wall(s, ax, ay, bx, by, z=0.):
        """本地地面上 a→b 这条边的墙面架：从外面看 a 在左、b 在右。返回 (架, 长)。"""
        L = math.hypot(bx - ax, by - ay)
        ux, uy = (bx - ax) / L, (by - ay) / L
        return Fr(s.p(ax, ay, z), s.d(ux, uy, 0), s.z, s.d(uy, -ux, 0)), L


def yaw_fr(x, y, z, front):
    """front：正面朝向，'S' 'N' 'E' 'W' 或角度（0=朝南，逆时针）。返回 x 右、y 往里的架。"""
    a = {'S': 0., 'E': 90., 'N': 180., 'W': 270.}.get(front, front)
    return Fr((x, y, z)).at(0, 0, 0, a)


class Sink:
    def __init__(s):
        s.V, s.F = [], []                    # F: (贴图材质, 平滑, 顶点号, uv, B, G(每角或 None), AO 乘数)

    def face(s, mat, pts, uv, smooth=False, B=0., g=None, a=1.):
        i = len(s.V)
        s.V.extend(pts)
        s.F.append((mat, smooth, tuple(range(i, i + len(pts))), uv, B, g, a))

    def tris(s):
        return sum(len(f[2]) - 2 for f in s.F)


def h01(*k):
    return (zlib.crc32(repr(k).encode()) & 0xffffff) / 0xffffff


class Kit:
    def __init__(k, reg):
        k.R = reg
        k.hi, k.far, k.col = Sink(), Sink(), Sink()
        k.main = k.hi
        k.objs = {}                          # A_ 活动件：名字 -> (Sink, 原点)
        k.colobjs = {}                       # C_ 活动碰撞体
        k.tag, k.tags = '', {}
        k.B = 0.

    # ---- 归类统计
    def mark(k, name):
        n = k.main.tris()
        if k.tag:
            k.tags[k.tag] = k.tags.get(k.tag, 0) + n - k._n0
        k.tag, k._n0 = name, n

    def begin(k, name, origin):
        k.hi = Sink()
        k.objs[name] = (k.hi, origin)

    def end(k):
        k.hi = k.main

    # ---- 平面
    def rect(k, P, U, V, lu, lv, tex, uo=0., vo=0., B=0., g=None, a=1., sink=None, seg=4., rot=False):
        """原点 P、单位方向 U V、长 lu lv 的矩形，法线 U×V。按贴图类型自动铺 UV、按格切开。"""
        s = sink or k.hi
        r = k.R[tex]
        kind = r['kind']
        u0, v0, du, dv = r['u0'], r['v0'], r['u1'] - r['u0'], r['v1'] - r['v0']
        if lu <= 1e-5 or lv <= 1e-5:
            return

        def pt(x, y):
            return (P[0] + U[0] * x + V[0] * y, P[1] + U[1] * x + V[1] * y, P[2] + U[2] * x + V[2] * y)
        if kind in ('sw', 'rect'):
            pts = (pt(0, 0), pt(lu, 0), pt(lu, lv), pt(0, lv))
            if kind == 'rect':
                q = ((0, 0), (1, 0), (1, 1), (0, 1))
            else:
                w, h = r['w'], r['h']
                turn = (lv > lu) != rot
                A, Bb = (lv, lu) if turn else (lu, lv)
                fa, fb = min(1., A / w), min(1., Bb / h)
                if w <= .61:                # 纯色块：拉满，只要一点渐变
                    fa = fb = 1.
                oa, ob = h01(P, lu) * (1 - fa), h01(P, lv, 1) * (1 - fb)
                if turn:
                    q = ((oa, ob + fb), (oa, ob), (oa + fa, ob), (oa + fa, ob + fb))
                else:
                    q = ((oa, ob), (oa + fa, ob), (oa + fa, ob + fb), (oa, ob + fb))
            s.face(r['mat'], pts, tuple((u0 + du * x, v0 + dv * y) for x, y in q), False, B, g, a)
            return
        w, h = r['w'], r['h']
        us, vs = cuts(lu, uo, w if kind == 'cell' else seg), cuts(lv, vo, h)
        for i in range(len(us) - 1):
            x0, x1 = us[i], us[i + 1]
            if kind == 'cell':
                b = math.floor((x0 + x1) / 2 / w + uo / w)
                ua, ub = (x0 + uo) / w - b, (x1 + uo) / w - b
            else:
                ua, ub = (x0 + uo) / w, (x1 + uo) / w
            for j in range(len(vs) - 1):
                y0, y1 = vs[j], vs[j + 1]
                b = math.floor((y0 + y1) / 2 / h + vo / h)
                va, vb = (y0 + vo) / h - b, (y1 + vo) / h - b
                gg = None
                if g:
                    def gi(x, y):
                        x, y = x / lu, y / lv
                        return (g[0] * (1 - x) + g[1] * x) * (1 - y) + (g[3] * (1 - x) + g[2] * x) * y
                    gg = (gi(x0, y0), gi(x1, y0), gi(x1, y1), gi(x0, y1))
                s.face(r['mat'], (pt(x0, y0), pt(x1, y0), pt(x1, y1), pt(x0, y1)),
                       ((u0 + du * ua, v0 + dv * va), (u0 + du * ub, v0 + dv * va), (u0 + du * ub, v0 + dv * vb), (u0 + du * ua, v0 + dv * vb)), False, B, gg, a)

    def poly(k, F, pts, tex, uo=0., vo=0., B=0., a=1., sink=None, z=0.):
        """F 架 xy 平面上的凸多边形（逆时针），按平铺格切开。"""
        s = sink or k.hi
        r = k.R[tex]
        u0, v0, du, dv, w, h = r['u0'], r['v0'], r['u1'] - r['u0'], r['v1'] - r['v0'], r['w'], r['h']
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        if r['kind'] in ('sw', 'rect'):
            s.face(r['mat'], tuple(F.p(x, y, z) for x, y in pts), tuple((u0 + du * (x - x0) / (x1 - x0 + 1e-9), v0 + dv * (y - y0) / (y1 - y0 + 1e-9)) for x, y in pts), False, B, None, a)
            return
        cell = r['kind'] == 'cell'
        for i in range(math.floor((x0 + uo) / w + 1e-6), math.ceil((x1 + uo) / w - 1e-6)) if cell else (0,):
            for j in range(math.floor((y0 + vo) / h + 1e-6), math.ceil((y1 + vo) / h - 1e-6)):
                q = pts
                if cell:
                    q = clip(clip(q, 0, i * w - uo, 1), 0, (i + 1) * w - uo, -1)
                q = clip(clip(q, 1, j * h - vo, 1), 1, (j + 1) * h - vo, -1)
                if len(q) >= 3 and area2(q) > 1e-5:
                    uv = tuple((u0 + du * ((x + uo) / w - i), v0 + dv * ((y + vo) / h - j)) for x, y in q)
                    P = tuple(F.p(x, y, z) for x, y in q)
                    for m in range(1, len(q) - 1, 2):    # 尽量出四边形
                        t = (0, m, m + 1, m + 2) if m + 2 < len(q) else (0, m, m + 1)
                        s.face(r['mat'], tuple(P[c] for c in t), tuple(uv[c] for c in t), False, B, None, a)

    def quad(k, a, b, c, d, tex, B=0., g=None, ao=1., smooth=False, sink=None):
        """任意四点，整张图或色块拉满。逆时针为正面。"""
        r = k.R[tex]
        u0, v0, u1, v1 = r['u0'], r['v0'], r['u1'], r['v1']
        (sink or k.hi).face(r['mat'], (a, b, c, d), ((u0, v0), (u1, v0), (u1, v1), (u0, v1)), smooth, B, g, ao)

    def tri(k, a, b, c, tex, ao=1., smooth=False, sink=None):
        r = k.R[tex]
        u0, v0, u1, v1 = r['u0'], r['v0'], r['u1'], r['v1']
        (sink or k.hi).face(r['mat'], (a, b, c), ((u0, v0), (u1, v0), ((u0 + u1) / 2, v1)), smooth, 0., None, ao)

    # ---- 盒
    def box(k, F, x0, y0, z0, x1, y1, z1, tex, b=0., skip='', uo=None, vo=0., front=None, B=0., a=1., g=None, sink=None, top=None):
        """倒角盒。skip 里写不要的面：小写负向、大写正向（x X y Y z Z）。front=(面, 贴图) 给某个面单独贴图；top 给 +Z 面贴图。"""
        K = [c not in skip for c in 'xXyYzZ']
        lo, hi = (x0, y0, z0), (x1, y1, z1)
        if b:                                               # 细料不倒角，看不出来还费面
            m = min(x1 - x0, y1 - y0, z1 - z0)
            b = min(b, m * .45) if m > .065 else 0.
        i0 = [b if K[2 * i] else 0. for i in range(3)]
        i1 = [b if K[2 * i + 1] else 0. for i in range(3)]
        ax = (F.x, F.y, F.z)
        neg = [tuple(-c for c in v) for v in ax]
        if uo is None:
            uo = 0.
        #        面  固定轴 端  U 轴(符号)  V 轴(符号)
        T = (('x', 0, 0, 1, -1, 2, 1), ('X', 0, 1, 1, 1, 2, 1), ('y', 1, 0, 0, 1, 2, 1), ('Y', 1, 1, 0, -1, 2, 1), ('z', 2, 0, 0, 1, 1, -1), ('Z', 2, 1, 0, 1, 1, 1))
        for f, (n, fa, e, ua, us, va, vs) in enumerate(T):
            if not K[f]:
                continue
            c = [0., 0., 0.]
            c[fa] = hi[fa] if e else lo[fa]
            c[ua] = lo[ua] + i0[ua] if us > 0 else hi[ua] - i1[ua]
            c[va] = lo[va] + i0[va] if vs > 0 else hi[va] - i1[va]
            t = front[1] if front and front[0] == n else (top if top and n == 'Z' else tex)
            ou = uo + (c[ua] if us > 0 else -c[ua])
            ov = vo + (c[va] if vs > 0 else -c[va])
            k.rect(F.p(*c), ax[ua] if us > 0 else neg[ua], ax[va] if vs > 0 else neg[va], hi[ua] - lo[ua] - i0[ua] - i1[ua], hi[va] - lo[va] - i0[va] - i1[va], t, ou, ov, B, g, a, sink)
        if not b:
            return
        s = sink or k.hi
        r = k.R[tex]
        uc, vc, eu, ev = (r['u0'] + r['u1']) / 2, (r['v0'] + r['v1']) / 2, (r['u1'] - r['u0']) * .2, (r['v1'] - r['v0']) * .04
        uv4 = ((uc - eu, vc - ev), (uc + eu, vc - ev), (uc + eu, vc + ev), (uc - eu, vc + ev))
        for r1 in range(3):                                 # 12 条棱
            a1, a2 = (r1 + 1) % 3, (r1 + 2) % 3
            for e1 in (0, 1):
                for e2 in (0, 1):
                    if not (K[2 * a1 + e1] and K[2 * a2 + e2]):
                        continue
                    A = [0.] * 3
                    Bv = [0.] * 3
                    A[a1] = hi[a1] if e1 else lo[a1]
                    A[a2] = hi[a2] - b if e2 else lo[a2] + b
                    Bv[a1] = hi[a1] - b if e1 else lo[a1] + b
                    Bv[a2] = hi[a2] if e2 else lo[a2]
                    s0, s1 = lo[r1] + i0[r1], hi[r1] - i1[r1]
                    q = []
                    for v, t in ((A, s0), (A, s1), (Bv, s1), (Bv, s0)):
                        w = list(v)
                        w[r1] = t
                        q.append(F.p(*w))
                    if (e1 ^ e2) == 0:
                        q.reverse()
                    s.face(r['mat'], tuple(q), uv4, False, B, None, a)
        for ex in (0, 1):
            for ey in (0, 1):
                for ez in (0, 1):
                    if not (K[ex] and K[2 + ey] and K[4 + ez]):
                        continue
                    X, Y, Z = (hi[0] if ex else lo[0]), (hi[1] if ey else lo[1]), (hi[2] if ez else lo[2])
                    sx, sy, sz = (-b if ex else b), (-b if ey else b), (-b if ez else b)
                    q = [F.p(X, Y + sy, Z + sz), F.p(X + sx, Y, Z + sz), F.p(X + sx, Y + sy, Z)]
                    if (ex + ey + ez) % 2 == 0:
                        q.reverse()
                    s.face(r['mat'], tuple(q), uv4[:3], False, B, None, a)

    def beam(k, p, q, w, h, tex, b=0., skip='', up=(0., 0., 1.), off=0., sink=None, B=0.):
        """从 p 到 q 的方料，w 宽（水平）、h 高。off 把截面沿自己的上方向挪。"""
        d = sub(q, p)
        L = math.sqrt(dot(d, d))
        if L < 1e-4:
            return
        x = unit(d)
        y = unit(cross(up, x)) if abs(dot(up, x)) < .999 else (0., 1., 0.)
        z = cross(x, y)
        k.box(Fr(p, x, y, z), 0, -w / 2, -h / 2 + off, L, w / 2, h / 2 + off, tex, b, skip, sink=sink, B=B)

    # ---- 圆的
    def tube(k, pts, r, n, tex, caps=True, g=None, smooth=True, closed=False, sink=None, flat=None):
        s = sink or k.hi
        R = k.R[tex]
        m = len(pts)
        rings = []
        T = []
        for i in range(m):
            a, c = pts[max(0, i - 1)], pts[min(m - 1, i + 1)]
            if closed:
                a, c = pts[i - 1], pts[(i + 1) % m]
            T.append(unit(sub(c, a)))
        ref = (0., 0., 1.) if abs(T[0][2]) < .9 else (1., 0., 0.)
        N = unit(cross(ref, T[0]))
        for i in range(m):
            N = unit(sub(N, tuple(c * dot(N, T[i]) for c in T[i])))
            Bn = cross(T[i], N)
            rr = r[i] if isinstance(r, (list, tuple)) else r
            rings.append([add(add(pts[i], N, math.cos(TAU * j / n + math.pi / n) * rr), Bn, math.sin(TAU * j / n + math.pi / n) * rr * (flat or 1.)) for j in range(n)])
        b = len(s.V)
        for q in rings:
            s.V.extend(q)
        u0, v0, du, dv = R['u0'], R['v0'], R['u1'] - R['u0'], R['v1'] - R['v0']
        for i in range(m if closed else m - 1):
            i2 = (i + 1) % m
            for j in range(n):
                j2 = (j + 1) % n
                f = (b + i * n + j, b + i * n + j2, b + i2 * n + j2, b + i2 * n + j)
                va, vb = i / m, (i + 1) / m
                uv = ((u0 + du * va, v0 + dv * j / n), (u0 + du * va, v0 + dv * (j + 1) / n), (u0 + du * vb, v0 + dv * (j + 1) / n), (u0 + du * vb, v0 + dv * j / n))
                gg = (g[i], g[i], g[i2], g[i2]) if g else None
                s.F.append((R['mat'], smooth, f, uv, 0., gg, 1.))
        if caps and not closed:
            for q, rev in ((rings[0], True), (rings[-1], False)):
                q = list(reversed(q)) if rev else q
                k.ngon(q, tex, s)

    def sweep(k, P, prof, tex, closed=False, caps=True, sink=None, a=1.):
        """截面 [(往左偏, 往上偏)...] 沿折线扫过去，平面拐角斜接。截面顺序：右下、右上、左上、左下。"""
        s = sink or k.hi
        R = k.R[tex]
        n, m = len(P), len(prof)
        rings = []
        for i in range(n):
            N = []
            for p, q in ((P[i - 1] if closed or i else None, P[i]), (P[i], P[(i + 1) % n] if closed or i < n - 1 else None)):
                if p is None or q is None:
                    continue
                l = math.hypot(q[0] - p[0], q[1] - p[1])
                if l > 1e-6:
                    N.append((-(q[1] - p[1]) / l, (q[0] - p[0]) / l))
            x, y = sum(c[0] for c in N) / len(N), sum(c[1] for c in N) / len(N)
            f = 1 / max(.3, x * x + y * y)
            rings.append([(P[i][0] + x * f * o, P[i][1] + y * f * o, P[i][2] + z) for o, z in prof])
        uc, vc, eu, ev = (R['u0'] + R['u1']) / 2, (R['v0'] + R['v1']) / 2, (R['u1'] - R['u0']) * .3, (R['v1'] - R['v0']) * .1
        uv = ((uc - eu, vc - ev), (uc + eu, vc - ev), (uc + eu, vc + ev), (uc - eu, vc + ev))
        for i in range(n if closed else n - 1):
            A, B = rings[i], rings[(i + 1) % n]
            for j in range(m):
                j2 = (j + 1) % m
                s.face(R['mat'], (A[j], B[j], B[j2], A[j2]), uv, False, 0., None, a)
        if caps and not closed:
            k.ngon(rings[0], tex, s)
            k.ngon(rings[-1][::-1], tex, s)

    def bar3(k, x, y, z0, z1, hx, tex, r=.0125):
        """三棱细栏杆条。"""
        p = [(x + r * (hx[0] * c - hx[1] * s), y + r * (hx[1] * c + hx[0] * s)) for c, s in ((0., 1.), (-.866, -.5), (.866, -.5))]
        for i in range(3):
            a, b = p[i], p[(i + 1) % 3]
            k.quad((*a, z0), (*b, z0), (*b, z1), (*a, z1), tex)

    def ngon(k, pts, tex, sink=None, B=0., a=1., fit=False):
        """平面凸多边形，扇形切。fit=True 时按包围框铺整张图（圆形的图用）。"""
        s = sink or k.hi
        R = k.R[tex]
        n = len(pts)
        u0, v0, du, dv = R['u0'], R['v0'], R['u1'] - R['u0'], R['v1'] - R['v0']
        uv = [(u0 + du * (.5 + .5 * math.cos(TAU * i / n)), v0 + dv * (.5 + .5 * math.sin(TAU * i / n))) for i in range(n)]
        i = 1
        while i < n - 1:
            t = (0, i, i + 1, i + 2) if i + 2 < n else (0, i, i + 1)
            s.face(R['mat'], tuple(pts[c] for c in t), tuple(uv[c] for c in t), False, B, None, a)
            i += len(t) - 2

    def lathe(k, F, prof, n, tex, smooth=True, caps='', arc=1., g=None, B=0., a=1., sink=None, texs=None):
        """绕 F 的 z 轴旋转。prof=[(r,z),...] 从下到上则法线朝外。"""
        s = sink or k.hi
        m = len(prof)
        seg = n if arc == 1. else n + 1
        b = len(s.V)
        for r, z in prof:
            for j in range(seg):
                t = TAU * arc * j / n
                s.V.append(F.p(r * math.cos(t), r * math.sin(t), z))
        for i in range(m - 1):
            R = k.R[texs[i] if texs else tex]
            u0, v0, du, dv = R['u0'], R['v0'], R['u1'] - R['u0'], R['v1'] - R['v0']
            for j in range(n):
                j2 = (j + 1) % seg
                f = [b + i * seg + j, b + i * seg + j2, b + (i + 1) * seg + j2, b + (i + 1) * seg + j]
                uv = [(u0 + du * j / n, v0 + dv * i / (m - 1)), (u0 + du * (j + 1) / n, v0 + dv * i / (m - 1)), (u0 + du * (j + 1) / n, v0 + dv * (i + 1) / (m - 1)), (u0 + du * j / n, v0 + dv * (i + 1) / (m - 1))]
                gg = (g[i], g[i], g[i + 1], g[i + 1]) if g else None
                if prof[i][0] < 1e-6:
                    f, uv, gg = f[1:], uv[1:], (gg[1:] if gg else None)
                elif prof[i + 1][0] < 1e-6:
                    f, uv, gg = f[:3], uv[:3], (gg[:3] if gg else None)
                s.F.append((R['mat'], smooth, tuple(f), tuple(uv), B, gg, a))
        if 'z' in caps:
            r, z = prof[0]
            k.ngon([F.p(r * math.cos(-TAU * j / n), r * math.sin(-TAU * j / n), z) for j in range(n)], texs[0] if texs else tex, s, B, a)
        if 'Z' in caps:
            r, z = prof[-1]
            k.ngon([F.p(r * math.cos(TAU * j / n), r * math.sin(TAU * j / n), z) for j in range(n)], texs[-1] if texs else tex, s, B, a)

    def cyl(k, F, r, z0, z1, n, tex, caps='Z', b=0., r1=None, sink=None, a=1.):
        r1 = r if r1 is None else r1
        P = [(r, z0), (r1, z1)]
        if b:
            P = [(r, z0), (r1, z1 - b), (r1 - b, z1)]
        k.lathe(F, P, n, tex, True, caps, sink=sink, a=a)

    def ball(k, F, r, n, m, tex, sz=1., z0=-1., g=None, sink=None, B=0.):
        t0 = math.asin(max(-1., z0))
        P = [(max(0., r * math.cos(t0 + (math.pi / 2 - t0) * i / m)) if 0 < i < m or t0 > -1.5 else 0., r * sz * math.sin(t0 + (math.pi / 2 - t0) * i / m)) for i in range(m + 1)]
        P[-1] = (0., r * sz)
        if t0 <= -1.5:
            P[0] = (0., -r * sz)
        k.lathe(F, P, n, tex, True, g=g, sink=sink, B=B)

    def disc(k, F, r, n, tex, z=0., B=0., sink=None):
        k.ngon([F.p(r * math.cos(TAU * j / n), r * math.sin(TAU * j / n), z) for j in range(n)], tex, sink, B)

    # ---- 拉伸、曲面
    def prism(k, F, pts, z0, z1, tex, caps='Z', b=0., side=None, sink=None, a=1., smooth=False, top=None):
        """任意简单多边形（逆时针）沿 F.z 拉伸。b 只倒上沿。"""
        n = len(pts)
        side = side or tex
        if side:
            for i in range(n):
                p, q = pts[i], pts[(i + 1) % n]
                W, L = F.wall(p[0], p[1], q[0], q[1], z0)
                k.rect(W.p(0, 0, 0), W.x, W.y, L, z1 - z0 - b, side, sink=sink, a=a, uo=p[0] + p[1])
        P = pts
        if b:
            P = inset(pts, b)
            R = k.R[tex]
            for i in range(n):
                j = (i + 1) % n
                k.quad(F.p(*pts[i], z1 - b), F.p(*pts[j], z1 - b), F.p(*P[j], z1), F.p(*P[i], z1), tex, sink=sink, ao=a)
        t = top or tex
        if 'Z' in caps:
            k.flat(F, P, t, z1, sink=sink, a=a)
        if 'z' in caps:
            k.flat(F, pts, t, z0, True, sink=sink, a=a)

    def flat(k, F, pts, tex, z=0., down=False, sink=None, a=1., B=0.):
        """任意简单多边形平面，UV 按包围框（色块）或按米（平铺）。"""
        s = sink or k.hi
        R = k.R[tex]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        x0, y0 = min(xs), min(ys)
        W, H = max(xs) - x0, max(ys) - y0
        if R['kind'] in ('cell', 'band'):
            W = max(W, R['w'])
            H = max(H, R['h'])
        u0, v0, du, dv = R['u0'], R['v0'], R['u1'] - R['u0'], R['v1'] - R['v0']
        uv = [(u0 + du * (p[0] - x0) / (W + 1e-9), v0 + dv * (p[1] - y0) / (H + 1e-9)) for p in pts]
        P = [F.p(p[0], p[1], z) for p in pts]
        if len(pts) in (3, 4) and convex(pts):
            T = [tuple(range(len(pts)))]
        else:
            T = []
            for t in tessellate_polygon([[Vector((p[0], p[1], 0)) for p in pts]]):
                a0, b0, c0 = (pts[i] for i in t)
                T.append(tuple(t) if (b0[0] - a0[0]) * (c0[1] - a0[1]) - (b0[1] - a0[1]) * (c0[0] - a0[0]) > 0 else (t[0], t[2], t[1]))
        for t in T:
            t = tuple(reversed(t)) if down else t
            s.face(R['mat'], tuple(P[i] for i in t), tuple(uv[i] for i in t), False, B, None, a)

    def surf(k, fn, nu, nv, tex, smooth=True, g=None, flip=False, sink=None, B=0., a=1., rep=(1., 1.)):
        """参数曲面 fn(u,v)->世界点；g(u,v)->风摆。"""
        s = sink or k.hi
        R = k.R[tex]
        u0, v0, du, dv = R['u0'], R['v0'], R['u1'] - R['u0'], R['v1'] - R['v0']
        b = len(s.V)
        for j in range(nv + 1):
            for i in range(nu + 1):
                s.V.append(fn(i / nu, j / nv))
        for j in range(nv):
            for i in range(nu):
                f = (b + j * (nu + 1) + i, b + j * (nu + 1) + i + 1, b + (j + 1) * (nu + 1) + i + 1, b + (j + 1) * (nu + 1) + i)
                c = ((i / nu, j / nv), ((i + 1) / nu, j / nv), ((i + 1) / nu, (j + 1) / nv), (i / nu, (j + 1) / nv))
                uv = tuple((u0 + du * x * rep[0], v0 + dv * y * rep[1]) for x, y in c)
                gg = tuple(g(x, y) for x, y in c) if g else None
                if flip:
                    f, uv, gg = f[::-1], uv[::-1], (gg[::-1] if gg else None)
                s.F.append((R['mat'], smooth, f, uv, B, gg, a))

    def card(k, F, w, h, tex, x=0., g=(0., 0., 1., 1.), z0=0., sink=None):
        """立着的带透明的卡片：F 架 x 右、z 上，底边中点在 (x,0,z0)。材质要双面。"""
        k.quad(F.p(x - w / 2, 0, z0), F.p(x + w / 2, 0, z0), F.p(x + w / 2, 0, z0 + h), F.p(x - w / 2, 0, z0 + h), tex, g=g, sink=sink)

    # ---- 碰撞体
    def cbox(k, F, x0, y0, z0, x1, y1, z1, skip=''):
        if z0 <= -.05 and F.z[2] > .9:                      # 埋进地里的底面不要
            skip += 'z'
        if y0 <= -.05 and F.y[2] > .9:
            skip += 'y'
        k.box(F, x0, y0, z0, x1, y1, z1, 'conc', 0., skip, sink=k.col)

    def cprism(k, F, pts, z0, z1, top=True):
        k.prism(F, pts, z0, z1, 'conc', 'Z' if top else '', sink=k.col)

    def cquad(k, a, b, c, d):
        k.quad(a, b, c, d, 'conc', sink=k.col)


def cuts(L, o, w):
    """[0,L] 上按 (x+o) 是 w 整数倍切开。"""
    c = [0.]
    i = math.floor(o / w + 1e-6) + 1
    while i * w - o < L - 1e-4:
        if i * w - o > 1e-4:
            c.append(i * w - o)
        i += 1
    c.append(L)
    return c


def area2(p):
    return abs(sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))) / 2


def signed(p):
    return sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p))) / 2


def convex(p):
    n = len(p)
    return all((p[(i + 1) % n][0] - p[i][0]) * (p[(i + 2) % n][1] - p[(i + 1) % n][1]) - (p[(i + 1) % n][1] - p[i][1]) * (p[(i + 2) % n][0] - p[(i + 1) % n][0]) > 1e-9 for i in range(n))


def clip(p, ax, lim, sgn):
    out = []
    n = len(p)
    for i in range(n):
        a, b = p[i - 1], p[i]
        ia, ib = (a[ax] - lim) * sgn >= 0, (b[ax] - lim) * sgn >= 0
        if ia != ib:
            t = (lim - a[ax]) / (b[ax] - a[ax])
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        if ib:
            out.append(b)
    return out


def inset(p, d):
    """多边形（逆时针）向内缩 d，d<0 向外扩。"""
    n = len(p)
    out = []
    for i in range(n):
        a, b, c = p[i - 1], p[i], p[(i + 1) % n]
        u, v = (b[0] - a[0], b[1] - a[1]), (c[0] - b[0], c[1] - b[1])
        lu, lv = math.hypot(*u), math.hypot(*v)
        n1, n2 = (-u[1] / lu, u[0] / lu), (-v[1] / lv, v[0] / lv)
        k = 1 + n1[0] * n2[0] + n1[1] * n2[1]
        out.append((b[0] + (n1[0] + n2[0]) / max(k, .2) * d, b[1] + (n1[1] + n2[1]) / max(k, .2) * d))
    return out


def circle(cx, cy, r, n, a0=0.):
    return [(cx + r * math.cos(a0 + TAU * i / n), cy + r * math.sin(a0 + TAU * i / n)) for i in range(n)]


def rrect(x0, y0, x1, y1, r, n=3):
    out = []
    for cx, cy, a in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for i in range(n + 1):
            t = math.radians(a + 90 * i / n)
            out.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    return out


def rc(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
