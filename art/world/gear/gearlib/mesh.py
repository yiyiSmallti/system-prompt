"""网格工具：全部几何由代码生成。单位米；正面朝 -Y，上为 +Z。

Part 是一块壳：顶点共享（平滑），角上各自带 UV；gather() 把一件装备的所有壳三角化、
算好按面积加权的角法线，bake() 烤顶点色，再交给 bl.py 写成 Blender 网格。
"""
import math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import tessellate_polygon

TAU = 2 * math.pi
MM = 0.001


def v3(x, y, z):
    return np.array([x, y, z], float)


def unit(v):
    v = np.asarray(v, float)
    n = np.linalg.norm(v)
    return v / n if n > 1e-12 else v


def rotm(axis, deg):
    a = math.radians(deg)
    x, y, z = unit({'x': (1, 0, 0), 'y': (0, 1, 0), 'z': (0, 0, 1)}.get(axis, axis) if isinstance(axis, str) else axis)
    c, s, t = math.cos(a), math.sin(a), 1 - math.cos(a)
    return np.array([[t * x * x + c, t * x * y - s * z, t * x * z + s * y],
                     [t * x * y + s * z, t * y * y + c, t * y * z - s * x],
                     [t * x * z - s * y, t * y * z + s * x, t * z * z + c]])


def lerp(a, b, t):
    return a + (b - a) * t


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


class Part:
    """v: (n,3)；f: 面的顶点号；uv: 每面每角 (U,V)；mat: 每面材质名；ang: 超过这个夹角的边算硬边。"""

    def __init__(s, v, f, uv, mat, ang=50, name='', wind=0.0, closed=True, double=False):
        s.v = np.asarray(v, float).reshape(-1, 3)
        s.f = [tuple(q) for q in f]
        s.uv = [list(q) for q in uv]
        s.mat = [mat] * len(s.f) if isinstance(mat, str) else list(mat)
        s.ang = ang
        s.name = name
        s.wind = wind              # 标量或 fn(p)->0..1
        s.closed = closed          # 有体积；检查悬空、反面时用
        s.obj = 'main'             # 归到哪个网格对象
        s.ao = 1.0                 # AO 强度
        s.shade = None             # 额外的顶点明暗 fn(p)->0..1，乘进 AO
        s.free = False             # 故意悬浮（全息件），不查悬空
        s.occ = True               # 参与挡光；贴在表面的发光刻纹设 False

    # ---- 变换 ----
    def copy(s):
        q = Part(s.v.copy(), list(s.f), [list(u) for u in s.uv], list(s.mat), s.ang, s.name, s.wind, s.closed)
        q.obj, q.ao, q.shade, q.free, q.occ = s.obj, s.ao, s.shade, s.free, s.occ
        return q

    def move(s, x=0.0, y=0.0, z=0.0):
        s.v = s.v + np.array([x, y, z], float)
        return s

    def rot(s, axis, deg, at=(0, 0, 0)):
        at = np.asarray(at, float)
        s.v = (s.v - at) @ rotm(axis, deg).T + at
        return s

    def scale(s, x, y=None, z=None, at=(0, 0, 0)):
        y = x if y is None else y
        z = x if z is None else z
        at = np.asarray(at, float)
        s.v = (s.v - at) * np.array([x, y, z], float) + at
        if x * y * z < 0:
            s.flip()
        return s

    def frame(s, o, X, Y, Z):
        """把局部坐标轴放到给定的三根轴上。"""
        m = np.stack([np.asarray(X, float), np.asarray(Y, float), np.asarray(Z, float)])
        s.v = s.v @ m + np.asarray(o, float)
        if np.linalg.det(m) < 0:
            s.flip()
        return s

    def warp(s, fn):
        s.v = np.array([fn(p) for p in s.v], float)
        return s

    def flip(s):
        s.f = [tuple(reversed(q)) for q in s.f]
        s.uv = [list(reversed(u)) for u in s.uv]
        return s

    # ---- 属性 ----
    def tag(s, **kw):
        for k, val in kw.items():
            setattr(s, k, val)
        return s

    def paint(s, mat, rect=None):
        s.mat = [mat] * len(s.f)
        if rect is not None:
            s.flat_uv(rect)
        return s

    def flat_uv(s, rect):
        """整块贴到一小格纯色上，角按自己的位置散开一点，UV 不退化。"""
        lo, hi = s.v.min(0), s.v.max(0)
        d = np.maximum(hi - lo, 1e-9)
        s.uv = [[rect(0.25 + 0.5 * ((s.v[i] - lo) / d)[0], 0.25 + 0.5 * ((s.v[i] - lo) / d)[2]) for i in q] for q in s.f]
        return s

    def map_uv(s, fn):
        """fn(p, n)->(U,V)，n 是面法线。"""
        out = []
        for q in s.f:
            n = s.fnormal(q)
            out.append([fn(s.v[i], n) for i in q])
        s.uv = out
        return s

    def fnormal(s, q):
        p = s.v[list(q)]
        n = np.zeros(3)
        for i in range(len(q)):
            a, b = p[i], p[(i + 1) % len(q)]
            n += np.cross(a, b)
        return unit(n)

    def volume(s):
        c = s.v.mean(0)
        t = 0.0
        for q in s.f:
            p = s.v[list(q)] - c
            for i in range(1, len(q) - 1):
                t += np.dot(p[0], np.cross(p[i], p[i + 1]))
        return t / 6

    def outward(s):
        if s.volume() < 0:
            s.flip()
        return s

    def facing(s, d):
        n = sum((s.fnormal(q) for q in s.f), np.zeros(3))
        if np.dot(n, d) < 0:
            s.flip()
        return s


def mirror(parts, axis='x'):
    one = isinstance(parts, Part)
    out = []
    for p in ([parts] if one else parts):
        q = p.copy()
        q.scale(*{'x': (-1, 1, 1), 'y': (1, -1, 1), 'z': (1, 1, -1)}[axis])
        out.append(q)
    return out[0] if one else out


def move(parts, x=0.0, y=0.0, z=0.0):
    for p in parts:
        p.move(x, y, z)
    return parts


def rot(parts, axis, deg, at=(0, 0, 0)):
    for p in parts:
        p.rot(axis, deg, at)
    return parts


def scale(parts, x, y=None, z=None, at=(0, 0, 0)):
    for p in parts:
        p.scale(x, y, z, at)
    return parts


def copies(parts):
    return [p.copy() for p in parts]


# ---------------------------------------------------------------- 二维轮廓

def rrect(w, h, r, n=4):
    """圆角矩形，逆时针（x 右、z 上看）。"""
    r = min(r, w / 2 - 1e-6, h / 2 - 1e-6)
    pts = []
    for cx, cz, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    return np.array(pts)


def ngon(r, n, phase=0.0, rz=None):
    rz = r if rz is None else rz
    return np.array([(r * math.cos(phase + TAU * i / n), rz * math.sin(phase + TAU * i / n)) for i in range(n)])


def ccw(poly):
    p = np.asarray(poly, float)
    x, z = p[:, 0], p[:, 1]
    a = np.sum(x * np.roll(z, -1) - np.roll(x, -1) * z)
    return p if a > 0 else p[::-1].copy()


def inset(poly, d):
    """把逆时针轮廓往里收 d（负数往外）。"""
    p = np.asarray(poly, float)
    if abs(d) < 1e-12:
        return p.copy()
    prev, nxt = np.roll(p, 1, 0), np.roll(p, -1, 0)
    e0, e1 = p - prev, nxt - p
    e0 /= np.maximum(np.linalg.norm(e0, axis=1, keepdims=True), 1e-12)
    e1 /= np.maximum(np.linalg.norm(e1, axis=1, keepdims=True), 1e-12)
    n0 = np.stack([-e0[:, 1], e0[:, 0]], 1)
    n1 = np.stack([-e1[:, 1], e1[:, 0]], 1)
    k = 1 + np.sum(n0 * n1, 1, keepdims=True)
    return p + d * (n0 + n1) / np.maximum(k, 0.35)


def smooth_poly(pts, sub=4, closed=True):
    """Catmull-Rom 插值。"""
    p = np.asarray(pts, float)
    n = len(p)
    out = []
    rng = range(n) if closed else range(n - 1)
    for i in rng:
        if closed:
            a, b, c, d = p[(i - 1) % n], p[i], p[(i + 1) % n], p[(i + 2) % n]
        else:
            b, c = p[i], p[i + 1]
            a = p[i - 1] if i > 0 else 2 * b - c
            d = p[i + 2] if i + 2 < n else 2 * c - b
        for k in range(sub):
            t = k / sub
            out.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    if not closed:
        out.append(p[-1])
    return np.array(out)


def tess(loops):
    """带洞多边形三角化；loops[0] 外圈，其余是洞。返回顶点号三元组。"""
    polys = [[Vector((float(a), float(b), 0)) for a, b in lp] for lp in loops]
    return [tuple(t) for t in tessellate_polygon(polys)]


# ---------------------------------------------------------------- 生成器

def _rect(rect, a, b):
    return rect(a, b)


def loft(rings, mat, rect, cap0=None, cap1=None, bs=None, ang=50, closed=True, loop=False, rows=None, flip=None, name='', a0=0.0, a1=1.0, arc=False):
    """一串点数相同的环依次连成壳。rows: 每行 (mat, rect, b0, b1)，不给就整块用 mat/rect。
    cap0/cap1: None 不封；(mat, rect) 平封，rect 按轮廓外接框铺；closed: 环首尾相接；loop: 最后一环接回第一环；arc: 横向按弧长铺贴图，不按段数。"""
    R = [np.asarray(r, float) for r in rings]
    n = len(R[0])
    m = len(R)
    v = np.concatenate(R)
    if bs is None:
        d = [0.0]
        for i in range(1, m):
            d.append(d[-1] + float(np.linalg.norm(R[i] - R[i - 1], axis=1).mean()))
        if loop:
            d.append(d[-1] + float(np.linalg.norm(R[0] - R[-1], axis=1).mean()))
        tot = d[-1] or 1.0
        bs = [x / tot for x in d]
    f, uv, ms = [], [], []
    cols = n if closed else n - 1
    us = [k / cols for k in range(cols + 1)]
    if arc:
        g = R[m // 2]
        us = np.concatenate([[0], np.cumsum([np.linalg.norm(g[(k + 1) % n] - g[k]) for k in range(cols)])])
        us = us / us[-1]
    for i in range(m if loop else m - 1):
        j = (i + 1) % m
        mt, rc, b0, b1 = rows[i] if rows else (mat, rect, bs[i], bs[i + 1] if i + 1 < len(bs) else 1.0)
        for k in range(cols):
            kk = (k + 1) % n
            q = (i * n + k, i * n + kk, j * n + kk, j * n + k)
            ua, ub = a0 + (a1 - a0) * us[k], a0 + (a1 - a0) * us[k + 1]
            f.append(q)
            uv.append([rc(ua, b0), rc(ub, b0), rc(ub, b1), rc(ua, b1)])
            ms.append(mt)
    p = Part(v, f, uv, ms or mat, ang, name)
    vol = p.volume() if (cap0 or cap1 or closed) else 1.0
    fl = vol < 0 if flip is None else flip
    if fl:
        p.flip()
    for cap, ring, first in ((cap0, 0, True), (cap1, m - 1, False)):
        if cap is None:
            continue
        cm, cr = cap
        pts = R[ring]
        c = pts.mean(0)
        # 在环自己的平面里三角化
        nn = np.zeros(3)
        for i in range(n):
            nn += np.cross(pts[i] - c, pts[(i + 1) % n] - c)
        nn = unit(nn)
        ax = unit(pts[0] - c)
        ay = np.cross(nn, ax)
        pl = [(float(np.dot(q - c, ax)), float(np.dot(q - c, ay))) for q in pts]
        tr = tess([pl])
        # 封口的外法线：背离另一端
        other = R[min(m - 1, ring + 1)] if first else R[max(0, ring - 1)]
        outd = c - other.mean(0)
        if np.linalg.norm(outd) < 1e-9:
            outd = nn if first else -nn
        lo, hi = pts.min(0), pts.max(0)
        # 选两根跨度大的轴铺 UV
        d = hi - lo
        drop = int(np.argmax(np.abs(nn)))
        axs = [a for a in (0, 1, 2) if a != drop]
        for t in tr:
            q = [ring * n + i for i in t]
            nt = np.cross(pts[t[1]] - pts[t[0]], pts[t[2]] - pts[t[0]])
            if np.dot(nt, outd) < 0:
                q = q[::-1]
            p.f.append(tuple(q))
            uvq = []
            for i in q:
                w = v[i]
                uvq.append(cr(*[(w[a] - lo[a]) / max(d[a], 1e-9) for a in axs]))
            p.uv.append(uvq)
            p.mat.append(cm)
    return p


def lathe(prof, seg, mat=None, rect=None, axis='z', ang=35, phase=0.0, ripple=None, arc=None, name='', a_rep=None):
    """车削。prof 里 (r, h) 是点，(材质名, rect) 是从这里起换材质。axis='-y' 时 h 朝 -Y（镜头光轴）。
    ripple: fn(i, r, h)->r 逐段改半径（滚花）。arc: 只转一部分角度（度）。"""
    pts, rows, cur, run = [], [], (mat, rect), []

    def close_run():
        if not run:
            return
        L = [0.0]
        for a, b in run:
            L.append(L[-1] + math.dist(a, b))
        t = L[-1] or 1.0
        for i in range(len(run)):
            rows.append((cur[0], cur[1], L[i] / t, L[i + 1] / t))

    for e in prof:
        if isinstance(e[0], str):
            close_run()
            run = []
            cur = e
            continue
        if pts:
            run.append((pts[-1], e))
        pts.append((float(e[0]), float(e[1])))
    close_run()
    full = arc is None
    cols = seg
    cnt = seg if full else seg + 1
    span = TAU if full else math.radians(arc)
    v, idx = [], []
    for r, h in pts:
        if r < 1e-9:
            idx.append(None)
            idx[-1] = [len(v)] * cnt
            v.append((0.0, 0.0, h))
        else:
            row = []
            for i in range(cnt):
                a = phase + span * i / seg
                rr = ripple(i, r, h) if ripple else r
                row.append(len(v))
                v.append((rr * math.cos(a), rr * math.sin(a), h))
            idx.append(row)
    f, uv, ms = [], [], []
    for i in range(len(pts) - 1):
        mt, rc, b0, b1 = rows[i]
        A, B = idx[i], idx[i + 1]
        for k in range(cols):
            kk = (k + 1) % cnt
            ua, ub = k / cols, (k + 1) / cols
            q = [A[k], A[kk], B[kk], B[k]]
            u = [rc(ua, b0), rc(ub, b0), rc(ub, b1), rc(ua, b1)]
            if A[k] == A[kk]:
                q, u = [A[k], B[kk], B[k]], [rc((ua + ub) / 2, b0), rc(ub, b1), rc(ua, b1)]
            elif B[k] == B[kk]:
                q, u = [A[k], A[kk], B[k]], [rc(ua, b0), rc(ub, b0), rc((ua + ub) / 2, b1)]
            if len(set(q)) < 3:
                continue
            f.append(tuple(q))
            uv.append(u)
            ms.append(mt)
    p = Part(np.array(v), f, uv, ms, ang, name)
    if p.volume() < 0:
        p.flip()
    if axis == '-y':
        p.v = p.v[:, [0, 2, 1]] * np.array([1, -1, 1.0])      # (x,y,z)->(x,-h,y)：右手系保持
    elif axis == 'x':
        p.v = p.v[:, [2, 0, 1]]
    if p.volume() < 0:
        p.flip()
    return p


def radial_uv(p, rect, r, axis='-y', only=None):
    """端面按圆盘投影铺图（镜片、表盘）。only: fn(face centre)->bool。"""
    out = []
    for q, u in zip(p.f, p.uv):
        c = p.v[list(q)].mean(0)
        if only and not only(c, p.fnormal(q)):
            out.append(u)
            continue
        if axis == '-y':
            out.append([rect(0.5 + 0.5 * p.v[i][0] / r, 0.5 + 0.5 * p.v[i][2] / r) for i in q])
        else:
            out.append([rect(0.5 + 0.5 * p.v[i][0] / r, 0.5 + 0.5 * p.v[i][1] / r) for i in q])
    p.uv = out
    return p


def frames(path, up=None, closed=False):
    """沿路径的最小扭转标架：返回 T, N, B。"""
    P = np.asarray(path, float)
    n = len(P)
    if closed:
        T = np.array([unit(P[(i + 1) % n] - P[i - 1]) for i in range(n)])
    else:
        T = np.array([unit(P[min(n - 1, i + 1)] - P[max(0, i - 1)]) for i in range(n)])
    if up is None:
        up = np.array([0, 0, 1.0]) if abs(T[0][2]) < 0.9 else np.array([0, 1.0, 0])
    N = [unit(np.asarray(up, float) - np.dot(up, T[0]) * T[0])]
    for i in range(1, n):
        a, b = T[i - 1], T[i]
        ax = np.cross(a, b)
        s = np.linalg.norm(ax)
        q = N[-1]
        if s > 1e-9:
            q = rotm(ax / s, math.degrees(math.atan2(s, np.dot(a, b)))) @ q
        N.append(unit(q - np.dot(q, b) * b))
    N = np.array(N)
    if closed:
        a, b = T[-1], T[0]
        ax = np.cross(a, b)
        s = np.linalg.norm(ax)
        q = N[-1]
        if s > 1e-9:
            q = rotm(ax / s, math.degrees(math.atan2(s, np.dot(a, b)))) @ q
        e = math.degrees(math.atan2(np.dot(np.cross(q, N[0]), b), np.dot(q, N[0])))
        for i in range(n):
            N[i] = rotm(T[i], e * i / n) @ N[i]
    return T, N, np.cross(T, N)


def tube(path, r, seg, mat, rect, closed=False, caps=True, up=None, sect=None, ang=50, twist=None, name='', cap_rect=None, a0=0.0, a1=1.0, bs=None, rows=None, round_caps=False):
    """沿路径扫掠。r: 标量 / 每点标量 / 每点 (rn, rb)。sect: 自定义截面 (n,2)，不给就是圆。"""
    P = np.asarray(path, float)
    m = len(P)
    T, N, B = frames(P, up, closed)
    rr = np.asarray(r, float)
    if rr.ndim == 0:
        rr = np.full((m, 2), float(r))
    elif rr.ndim == 1:
        rr = np.stack([rr, rr], 1) if len(rr) == m else np.tile(rr, (m, 1))
    base = ngon(1.0, seg) if sect is None else np.asarray(sect, float)
    rings = []

    def ring(i, k=1.0, off=0.0):
        b = base * k
        if twist is not None:
            t = twist[i]
            c, s = math.cos(t), math.sin(t)
            b = np.stack([b[:, 0] * c - b[:, 1] * s, b[:, 0] * s + b[:, 1] * c], 1)
        return P[i] + T[i] * off + np.outer(b[:, 0] * rr[i][0], N[i]) + np.outer(b[:, 1] * rr[i][1], B[i])

    if round_caps and not closed:
        rings.append(ring(0, 0.45, -0.8 * rr[0].min()))
        rings.append(ring(0, 0.85, -0.45 * rr[0].min()))
    for i in range(m):
        rings.append(ring(i))
    if round_caps and not closed:
        rings.append(ring(m - 1, 0.85, 0.45 * rr[-1].min()))
        rings.append(ring(m - 1, 0.45, 0.8 * rr[-1].min()))
    cr = (mat, cap_rect or rect) if caps and not closed else None
    return loft(rings, mat, rect, cap0=cr, cap1=cr, ang=ang, loop=closed, name=name, a0=a0, a1=a1, bs=bs, rows=rows)


def plate(poly, y0, y1, bevel, mat, front, side=None, back=None, holes=(), steps=1, ang=50, name='', bevel_back=None, mat_side=None, mat_back=None):
    """XZ 平面里的轮廓沿 Y 拉出厚度，前后各倒角。front/back/side: rect。"""
    poly = ccw(poly)
    side = side or front
    back = back or front
    ms = mat_side or mat
    mb = mat_back or mat
    b1 = bevel if bevel_back is None else bevel_back
    lo, hi = poly.min(0), poly.max(0)
    span = np.maximum(hi - lo, 1e-9)

    def ring3(q, y):
        return np.stack([q[:, 0], np.full(len(q), y), q[:, 1]], 1)

    seq = []
    if bevel > 0:
        for i in range(steps):
            t = i / steps * math.pi / 2
            seq.append((bevel * (1 - math.sin(t)), y0 + bevel * (1 - math.cos(t))))
        seq.append((0, y0 + bevel))
    else:
        seq.append((0, y0))
    if b1 > 0:
        seq.append((0, y1 - b1))
        for i in range(steps):
            t = (i + 1) / steps * math.pi / 2
            seq.append((b1 * (1 - math.cos(t)), y1 - b1 * (1 - math.sin(t))))
    else:
        seq.append((0, y1))
    parts_v, f, uv, mm = [], [], [], []
    base = 0
    loops_f, loops_b = [], []
    for li, lp in enumerate([poly] + [ccw(h)[::-1] for h in holes]):
        n = len(lp)
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(lp, -1, 0) - lp, axis=1))])
        L /= L[-1]
        for d, y in seq:
            parts_v.append(ring3(inset(lp, d), y))
        for i in range(len(seq) - 1):
            bb0, bb1 = i / (len(seq) - 1), (i + 1) / (len(seq) - 1)
            for k in range(n):
                kk = (k + 1) % n
                f.append((base + i * n + k, base + i * n + kk, base + (i + 1) * n + kk, base + (i + 1) * n + k))
                uv.append([side(L[k], bb0), side(L[k + 1], bb0), side(L[k + 1], bb1), side(L[k], bb1)])
                mm.append(ms)
        loops_f.append((base, n))
        loops_b.append((base + (len(seq) - 1) * n, n))
        base += n * len(seq)
    v = np.concatenate(parts_v)
    for loops, rc, m, sgn in ((loops_f, front, mat, -1), (loops_b, back, mb, 1)):
        flat = [i for b, n in loops for i in range(b, b + n)]
        tr = tess([v[b:b + n][:, [0, 2]] for b, n in loops])
        for t in tr:
            q = [flat[i] for i in t]
            nn = np.cross(v[q[1]] - v[q[0]], v[q[2]] - v[q[0]])
            if nn[1] * sgn < 0:
                q = q[::-1]
            f.append(tuple(q))
            uv.append([rc((v[i][0] - lo[0]) / span[0], (v[i][2] - lo[1]) / span[1]) for i in q])
            mm.append(m)
    p = Part(v, f, uv, mm, ang, name)
    # 侧壁朝外：按外轮廓整圈投票，不看某一条边（那条边可能正好没有左右分量）
    k = len(poly)
    vote = 0.0
    for i in range(k):
        dx, dz = poly[(i + 1) % k] - poly[i]
        nn = p.fnormal(p.f[i])
        vote += nn[0] * dz - nn[2] * dx
    if vote < 0:
        nside = sum(len(ccw(h)) for h in holes) * (len(seq) - 1) + k * (len(seq) - 1)
        for i in range(nside):
            p.f[i] = tuple(reversed(p.f[i]))
            p.uv[i] = list(reversed(p.uv[i]))
    return p


def pillow(poly, y0, y1, mat, front, back=None, rings=((0.0, 0.0), (0.12, 0.6), (0.35, 1.0)), size=None, ang=60, name='', side=None):
    """两面鼓起的软垫/鳍片：从轮廓中线往前后两侧收拢。rings: (收进比例, 高度比例)。"""
    poly = ccw(poly)
    back = back or front
    lo, hi = poly.min(0), poly.max(0)
    span = np.maximum(hi - lo, 1e-9)
    s = size or min(span) / 2
    c = poly.mean(0)
    ym = (y0 + y1) / 2

    def sh(t):
        return poly + (c - poly) * t

    front_r = [(t, ym + (y0 - ym) * h) for t, h in rings]
    back_r = [(t, ym + (y1 - ym) * h) for t, h in rings[1:]]
    seq = front_r[::-1] + back_r
    R = [np.stack([sh(t)[:, 0], np.full(len(poly), y), sh(t)[:, 1]], 1) for t, y in seq]
    p = loft(R, mat, front, cap0=(mat, front), cap1=(mat, back), ang=ang, name=name)

    def uvf(q, n):
        rc = front if n[1] <= 0 else back
        return rc((q[0] - lo[0]) / span[0], (q[2] - lo[1]) / span[1])
    p.map_uv(uvf)
    return p


def cbox(sx, sy, sz, c, mat, rect, rects=None, name='', ang=50):
    """倒角方块，中心在原点，44 面。rects: {'front','back','left','right','top','bottom'} 各面单独贴图。"""
    hx, hy, hz = sx / 2, sy / 2, sz / 2
    c = min(c, hx * 0.98, hy * 0.98, hz * 0.98)
    v, key = [], {}

    def vid(x, y, z, ax):
        # ax: 这个角点贴在哪个面上（该轴取满，其余两轴退 c）
        p = [x * (hx if ax == 0 else hx - c), y * (hy if ax == 1 else hy - c), z * (hz if ax == 2 else hz - c)]
        k = (x, y, z, ax)
        if k not in key:
            key[k] = len(v)
            v.append(p)
        return key[k]
    f, tag = [], []
    for ax, nm in ((0, ('left', 'right')), (1, ('front', 'back')), (2, ('bottom', 'top'))):
        for sg in (-1, 1):
            o = [a for a in (0, 1, 2) if a != ax]
            q = []
            for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                s = [0, 0, 0]
                s[ax], s[o[0]], s[o[1]] = sg, a, b
                q.append(vid(*s, ax))
            f.append(q)
            tag.append(nm[0] if sg < 0 else nm[1])
    for a, b in ((0, 1), (0, 2), (1, 2)):
        t = 3 - a - b
        for sa in (-1, 1):
            for sb in (-1, 1):
                q = []
                for ax, st in ((a, -1), (a, 1), (b, 1), (b, -1)):
                    s = [0, 0, 0]
                    s[a], s[b], s[t] = sa, sb, st
                    q.append(vid(*s, ax))
                f.append(q)
                tag.append(None)
    for x in (-1, 1):
        for y in (-1, 1):
            for z in (-1, 1):
                f.append([vid(x, y, z, 0), vid(x, y, z, 1), vid(x, y, z, 2)])
                tag.append(None)
    v = np.array(v, float)
    ff, uv = [], []
    for q, tg in zip(f, tag):
        n = np.cross(v[q[1]] - v[q[0]], v[q[2]] - v[q[0]])
        cc = v[q].mean(0)
        if np.dot(n, cc) < 0:
            q = q[::-1]
        ff.append(tuple(q))
        n = unit(np.abs(n))
        side = tg
        if side is None:
            side = ('left' if cc[0] < 0 else 'right') if n[0] >= max(n[1], n[2]) - 1e-6 else (('front' if cc[1] < 0 else 'back') if n[1] >= n[2] - 1e-6 else ('bottom' if cc[2] < 0 else 'top'))
        rc = (rects or {}).get(side, rect)
        u = []
        for i in q:
            a, b, d = v[i][0] / sx + 0.5, v[i][1] / sy + 0.5, v[i][2] / sz + 0.5
            u.append(rc(*{'front': (a, d), 'back': (1 - a, d), 'left': (1 - b, d), 'right': (b, d), 'top': (a, b), 'bottom': (a, 1 - b)}[side]))
        uv.append(u)
    return Part(v, ff, uv, mat, ang, name)


def rbox(sx, sy, sz, r, mat, rect, rects=None, seg=2, name='', ang=60):
    """大圆角方块（软体、靠垫、塑料件）。seg=每 45° 的段数。"""
    hx, hy, hz = sx / 2, sy / 2, sz / 2
    r = min(r, hx, hy, hz)
    ts = [-math.radians(45) * (1 - i / seg) for i in range(seg + 1)]
    line = [(-1, t) for t in ts] + [(1, -t) for t in reversed(ts)]
    v, f, uv = [], [], []
    index = {}
    H = (hx, hy, hz)

    def add(p):
        k = tuple(np.round(p, 7))
        if k not in index:
            index[k] = len(v)
            v.append(p)
        return index[k]
    for ax, names in ((0, ('left', 'right')), (1, ('front', 'back')), (2, ('bottom', 'top'))):
        o = [a for a in (0, 1, 2) if a != ax]
        for sg in (-1, 1):
            g = []
            for sb, tb in line:
                row = []
                for sa, ta in line:
                    d = np.zeros(3)
                    d[ax], d[o[0]], d[o[1]] = sg, math.tan(ta), math.tan(tb)
                    d = unit(d)
                    c = np.zeros(3)
                    c[ax] = sg * (H[ax] - r)
                    c[o[0]] = sa * (H[o[0]] - r)
                    c[o[1]] = sb * (H[o[1]] - r)
                    row.append(add(c + d * r))
                g.append(row)
            side = names[0] if sg < 0 else names[1]
            rc = (rects or {}).get(side, rect)
            for i in range(len(line) - 1):
                for j in range(len(line) - 1):
                    q = [g[i][j], g[i][j + 1], g[i + 1][j + 1], g[i + 1][j]]
                    if len(set(q)) < 3:
                        continue
                    q = list(dict.fromkeys(q))
                    pv = np.array([v[k] for k in q])
                    n = np.cross(pv[1] - pv[0], pv[2] - pv[0])
                    if len(q) == 4:
                        n = np.cross(pv[2] - pv[0], pv[3] - pv[1])
                    if np.linalg.norm(n) < 1e-14:
                        continue
                    if np.dot(n, pv.mean(0)) < 0:
                        q = q[::-1]
                    u = []
                    for k in q:
                        a, b, c2 = v[k][0] / sx + 0.5, v[k][1] / sy + 0.5, v[k][2] / sz + 0.5
                        u.append(rc(*{'front': (a, c2), 'back': (1 - a, c2), 'left': (1 - b, c2), 'right': (b, c2), 'top': (a, b), 'bottom': (a, 1 - b)}[side]))
                    f.append(tuple(q))
                    uv.append(u)
    return Part(np.array(v), f, uv, mat, ang, name)


def ellipsoid(rx, ry, rz, nu, nv, mat, rect, name='', ang=80):
    prof = [(math.sin(math.pi * i / nv), -math.cos(math.pi * i / nv)) for i in range(nv + 1)]
    prof[0], prof[-1] = (0, -1), (0, 1)
    p = lathe([(mat, rect)] + prof, nu, axis='z', ang=ang, name=name)
    return p.scale(rx, ry, rz)


def disc(r, n, y, mat, rect, face=-1, phase=0.0, name='', rz=None, flat=False):
    """朝 ±Y 的圆片。"""
    pts = ngon(r, n, phase, rz)
    v = np.stack([pts[:, 0], np.full(n, y), pts[:, 1]], 1)
    q = tuple(range(n))
    p = Part(v, [q], [[rect(0.5 + 0.5 * a / r, 0.5 + 0.5 * b / (rz or r)) for a, b in pts]], mat, 30, name, closed=False)
    return p.facing((0, face, 0))


def gem(r, up, down, sides, mat, rect, table=0.0, girdle=0.0, name='', flat=True, phase=0.0, rz=None):
    """切面水晶：上下两个锥，可切平台面、可留腰。长轴 z。每个面单独一段渐变，棱线分明。"""
    rings = []
    a = [phase + TAU * i / sides for i in range(sides)]
    ry = r if rz is None else rz

    def rg(k, z, off=0.0):
        return [(r * k * math.cos(t + off), ry * k * math.sin(t + off), z) for t in a]
    v, f, uv = [], [], []

    def tri(*pts):
        i = len(v)
        v.extend(pts)
        f.append(tuple(range(i, i + len(pts))))
    top0 = rg(1, girdle / 2)
    bot0 = rg(1, -girdle / 2)
    n = sides
    if table > 0:
        t1 = rg(table, up)
        for i in range(n):
            tri(top0[i], top0[(i + 1) % n], t1[(i + 1) % n], t1[i])
        tri(*t1)
    else:
        for i in range(n):
            tri(top0[i], top0[(i + 1) % n], (0, 0, up))
    if girdle > 0:
        for i in range(n):
            tri(bot0[i], bot0[(i + 1) % n], top0[(i + 1) % n], top0[i])
    for i in range(n):
        tri(bot0[(i + 1) % n], bot0[i], (0, 0, -down))
    v = np.array(v, float)
    zmin, zmax = -down, up
    dens = getattr(rect, 'h', 130) / getattr(rect, 'w', 100) / (zmax - zmin)   # 横竖像素密度取成一样，贴图上的亮线才不会被拉长
    for k, q in enumerate(f):
        pts = v[list(q)]
        cc = pts.mean(0)
        nn = np.cross(pts[1] - pts[0], pts[2] - pts[0])
        tx = np.array([-nn[1], nn[0], 0.0])
        tx = tx / np.linalg.norm(tx) if np.linalg.norm(tx) > 1e-12 else np.array([1.0, 0, 0])
        w = (pts - cc) @ tx * dens
        half = min(0.30, float(np.abs(w).max()))
        shift = 0.02 + half + ((k * 7) % 5) / 4 * (0.96 - 2 * half)      # 相邻切面取渐变的不同段
        uv.append([rect(shift + min(half, max(-half, float(x))), min(1.0, max(0.0, (z - zmin) / (zmax - zmin)))) for x, z in zip(w, pts[:, 2])])
    p = Part(v, f, uv, mat, 5, name)
    if p.volume() < 0:
        p.flip()
    return p


def grid(P, mat, rect, uvs=None, ang=60, name='', closed_u=False, thick=0.0, side=None, normal=None, mat_side=None, flip=False, back=None):
    """参数曲面：P 是 (rows, cols, 3)。thick>0 时沿法线反方向加背面和四周边条，成有厚度的布。back: 背面另用一块贴图，免得字是反的。"""
    P = np.asarray(P, float)
    R, C = P.shape[:2]
    idx = lambda i, j: i * C + (j % C)
    v = P.reshape(-1, 3)
    f, uv = [], []

    def u_(i, j):
        if uvs is not None:
            a, b = uvs[i][j]
            return rect(a, b)
        return rect(j / (C if closed_u else C - 1), i / (R - 1))
    cols = C if closed_u else C - 1
    for i in range(R - 1):
        for j in range(cols):
            f.append((idx(i, j), idx(i, j + 1), idx(i + 1, j + 1), idx(i + 1, j)))
            if closed_u and j == C - 1:
                uv.append([rect(j / C, i / (R - 1)), rect(1.0, i / (R - 1)), rect(1.0, (i + 1) / (R - 1)), rect(j / C, (i + 1) / (R - 1))])
            else:
                uv.append([u_(i, j), u_(i, j + 1), u_(i + 1, j + 1), u_(i + 1, j)])
    p = Part(v, f, uv, mat, ang, name, closed=False)
    if flip:
        p.flip()
    if normal is not None:
        p.facing(np.asarray(normal, float))
    if thick > 0:
        N = vnormals(p)
        n = len(p.v)
        vb = p.v - N * thick
        side = side or rect
        ms = mat_side or mat
        nf = len(p.f)
        fb = [tuple(reversed([i + n for i in q])) for q in p.f[:nf]]
        ub = [list(reversed(u)) for u in p.uv[:nf]]
        if back is not None:
            ub = [[back((i % C) / (C - 1), (i // C) / (R - 1)) for i in reversed(q)] for q in p.f[:nf]]
        # 边条：只出现一次的边
        cnt = {}
        for q in p.f[:nf]:
            for a, b in zip(q, q[1:] + q[:1]):
                cnt[(a, b)] = cnt.get((a, b), 0) + 1
        fs, us = [], []
        for (a, b) in cnt:
            if (b, a) not in cnt:
                fs.append((b, a, a + n, b + n))
                us.append([side(0.3, 0.3), side(0.7, 0.3), side(0.7, 0.7), side(0.3, 0.7)])
        p.v = np.concatenate([p.v, vb])
        p.f += fb + fs
        p.uv += ub + us
        p.mat += [ms] * (len(fb) + len(fs)) if mat_side else [mat] * (len(fb) + len(fs))
        p.closed = True
    return p


def vnormals(p):
    n = np.zeros_like(p.v)
    for q in p.f:
        for i in range(1, len(q) - 1):
            a, b, c = q[0], q[i], q[i + 1]
            m = np.cross(p.v[b] - p.v[a], p.v[c] - p.v[a])
            n[a] += m
            n[b] += m
            n[c] += m
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-15)


def ribbon(path, width, t, mat, rect, up=(0, 1, 0), w0=None, name='', ang=70, bs=None, taper=None):
    """有厚度的带子：截面是扁矩形。up 是带面法线方向。"""
    hw, ht = width / 2, t / 2
    sect = np.array([(-ht, -hw), (ht, -hw), (ht, hw), (-ht, hw)])
    P = np.asarray(path, float)
    T, N, B = frames(P, up)
    rings = []
    for i in range(len(P)):
        k = taper[i] if taper is not None else 1.0
        rings.append(P[i] + np.outer(sect[:, 0], N[i]) + np.outer(sect[:, 1] * k, B[i]))
    m = len(P)
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    d /= d[-1]
    if bs is not None:
        d = bs
    p = loft(rings, mat, rect, cap0=(mat, rect), cap1=(mat, rect), ang=ang, name=name)
    # 正反两面横向铺满，边条取边缘色
    uv = []
    nq = (m - 1) * 4
    for k, q in enumerate(p.f):
        if k >= nq:
            uv.append([rect(0.5, 0.5 * (i % 2) * 0.02 + d[0 if min(q) < 4 else -1] * 0.98) for i in q])
            continue
        u = []
        for i in q:
            row, col = divmod(i, 4)
            u.append(rect(0.0 if col in (0, 1) else 1.0, d[row]))
        uv.append(u)
    p.uv = uv
    return p


def link(L, W, d, seg, sides, mat, rect, name='link', ang=80):
    """链环：长 L、宽 W（外尺寸），线径 d。环在 XZ 平面，长轴 X。"""
    r = d / 2
    a, b = L / 2 - r, W / 2 - r
    flat = max(0.0, a - b)
    pts = []
    half = seg // 2
    for s in (1, -1):
        for i in range(half):
            t = -math.pi / 2 + math.pi * i / (half - 1)
            pts.append((s * (flat + b * math.cos(t)), 0, s * b * math.sin(t)))
    p = tube(np.array(pts), r, sides, mat, rect, closed=True, up=(0, 1, 0), ang=ang, name=name)
    return p


# ---------------------------------------------------------------- 收尾：三角化、法线、AO

def triangulate(part):
    T, U, M = [], [], []
    v = part.v
    for q, u, m in zip(part.f, part.uv, part.mat):
        n = len(q)
        if n == 3:
            tr = [(0, 1, 2)]
        elif n == 4:
            d0 = np.linalg.norm(v[q[0]] - v[q[2]])
            d1 = np.linalg.norm(v[q[1]] - v[q[3]])
            tr = [(0, 1, 2), (0, 2, 3)] if d0 <= d1 * 1.0001 else [(0, 1, 3), (1, 2, 3)]
        else:
            pts = v[list(q)]
            nn = part.fnormal(q)
            ax = unit(pts[1] - pts[0])
            ay = np.cross(nn, ax)
            pl = [(float(np.dot(w - pts[0], ax)), float(np.dot(w - pts[0], ay))) for w in pts]
            tr = []
            for t in tess([pl]):
                t = list(t)
                a = np.cross(pts[t[1]] - pts[t[0]], pts[t[2]] - pts[t[0]])
                if np.dot(a, nn) < 0:
                    t = t[::-1]
                tr.append(tuple(t))
        for t in tr:
            tri = [q[i] for i in t]
            if len(set(tri)) < 3:
                continue
            a = np.linalg.norm(np.cross(v[tri[1]] - v[tri[0]], v[tri[2]] - v[tri[0]])) / 2
            if a < 1e-13:
                continue
            T.append(tri)
            U.append([u[i] for i in t])
            M.append(m)
    return T, U, M


def corner_normals(v, T, ang):
    """按面积×角度加权、超过 ang 度的边断开的角法线。"""
    T = np.asarray(T)
    P = v[T]
    fn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    ar = np.linalg.norm(fn, axis=1)
    fn = fn / np.maximum(ar[:, None], 1e-20)
    ca = np.zeros((len(T), 3))
    for i in range(3):
        a = P[:, (i + 1) % 3] - P[:, i]
        b = P[:, (i + 2) % 3] - P[:, i]
        c = np.sum(a * b, 1) / np.maximum(np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1), 1e-20)
        ca[:, i] = np.arccos(np.clip(c, -1, 1))
    w = ca * ar[:, None]
    out = np.repeat(fn[:, None, :], 3, 1)
    cosA = math.cos(math.radians(ang))
    flat = T.reshape(-1)
    order = np.argsort(flat, kind='stable')
    sf = flat[order]
    cut = np.flatnonzero(np.diff(sf)) + 1
    fw = w.reshape(-1)
    for grp in np.split(order, cut):
        fi, ci = grp // 3, grp % 3
        N = fn[fi]
        if len(grp) == 1:
            continue
        ok = (N @ N.T) >= cosA
        S = ok @ (N * fw[grp][:, None])
        ln = np.linalg.norm(S, axis=1, keepdims=True)
        S = np.where(ln > 1e-20, S / np.maximum(ln, 1e-20), N)
        out[fi, ci] = S
    return out


_RNG = np.random.RandomState(7)
_DIRS = None


def _hemi(k=40):
    global _DIRS
    if _DIRS is None:
        i = np.arange(k) + 0.5
        ph = i * 2.399963229728653
        z = np.sqrt(1 - i / k * 0.96)
        r = np.sqrt(1 - z * z)
        _DIRS = np.stack([r * np.cos(ph), r * np.sin(ph), z], 1)
    return _DIRS


def bake_ao(V, T, N, reach, strength=0.9, occ=None, k=40):
    """顶点 AO：从每个 (顶点, 法线) 往半球打射线。返回每角 0..1。
    埋在别的壳里的顶点（几乎每根射线都马上撞上）不算遮蔽，改用同面、同壳露在外面的邻居的值，否则会在交界处糊出黑斑。"""
    To = T if occ is None else T[occ]
    bvh = BVHTree.FromPolygons([tuple(p) for p in V], [tuple(int(i) for i in t) for t in To], all_triangles=True)
    D = _hemi(k)
    cache = {}
    out = np.ones(T.shape)
    bur = np.zeros(T.shape, bool)
    eps = reach * 0.004
    Tl = T.tolist()
    for fi in range(len(Tl)):
        for c in range(3):
            vi = Tl[fi][c]
            n = N[fi, c]
            key = (vi, round(n[0], 2), round(n[1], 2), round(n[2], 2))
            if key in cache:
                out[fi, c], bur[fi, c] = cache[key]
                continue
            t = unit(np.cross(n, (0, 0, 1.0) if abs(n[2]) < 0.9 else (1.0, 0, 0)))
            b = np.cross(n, t)
            dirs = D[:, :1] * t + D[:, 1:2] * b + D[:, 2:] * n
            o = V[vi] + n * eps
            oc, hit, near = 0.0, 0, 0
            ov = Vector(o)
            for d in dirs:
                h = bvh.ray_cast(ov, Vector(d), reach)
                if h[0] is not None:
                    oc += 1 - (h[3] / reach) ** 1.0
                    hit += 1
                    near += np.dot(h[1], d) > 0          # 撞到的是背面：说明起点在壳里头
            a = 1 - strength * oc / k
            b = near > k * 0.45 or hit > k * 0.94
            cache[key] = (a, b)
            out[fi, c], bur[fi, c] = a, b
    if bur.any():                                            # 从同壳露在外面的顶点往埋住的顶点抹
        val, wt = np.zeros(len(V)), np.zeros(len(V))
        np.add.at(val, T[~bur], out[~bur])
        np.add.at(wt, T[~bur], 1.0)
        for _ in range(6):
            kn = wt > 0
            cur = np.where(kn, val / np.maximum(wt, 1e-9), 0)
            v2, w2 = np.zeros(len(V)), np.zeros(len(V))
            for i, j in ((0, 1), (1, 2), (2, 0), (1, 0), (2, 1), (0, 2)):
                m = kn[T[:, i]]
                np.add.at(v2, T[m, j], cur[T[m, i]])
                np.add.at(w2, T[m, j], 1.0)
            new = ~kn & (w2 > 0)
            val[new], wt[new] = v2[new] / w2[new], 1.0
            if not new.any():
                break
        fill = np.where(wt > 0, val / np.maximum(wt, 1e-9), 0.8)
        out[bur] = fill[T[bur]]
    return out


def gather(parts):
    """parts → 三角面数组（法线、UV、摆动量、附加明暗都算好），可以送去别的进程。"""
    allv, allt, alln, allu, allm, allo, allw, allp, allk = [], [], [], [], [], [], [], [], []
    base = 0
    info = []
    for pi, p in enumerate(parts):
        T, U, M = triangulate(p)
        if not T:
            continue
        T = np.asarray(T)
        w = np.array([p.wind(q) for q in p.v]) if callable(p.wind) else np.full(len(p.v), float(p.wind))
        sh = np.array([p.shade(q) for q in p.v]) if p.shade is not None else np.ones(len(p.v))
        allv.append(p.v)
        allt.append(T + base)
        alln.append(corner_normals(p.v, T, p.ang))
        allu.append(np.asarray(U, float))
        allm += M
        allo += [p.obj] * len(T)
        allw.append(np.stack([w, sh, np.full(len(p.v), p.ao)], 1))
        allp.append(np.full(len(T), pi))
        allk.append(np.full(len(T), p.occ))
        info.append(dict(i=pi, name=p.name, tris=len(T), closed=p.closed, free=p.free, occ=p.occ, base=base, n=len(p.v)))
        base += len(p.v)
    return dict(V=np.concatenate(allv), T=np.concatenate(allt), N=np.concatenate(alln), UV=np.concatenate(allu), W=np.concatenate(allw),
                PID=np.concatenate(allp), MAT=np.array(allm), OBJ=np.array(allo), OCC=np.concatenate(allk), info=info)


def bake(iid, g, reach=None, ao=0.9, floor=0.55, bval=None):
    """烤顶点色、按对象拆开。返回 {对象名: dict(V,T,N,UV,COL,MAT,PID)}。"""
    V, T, W, OBJ = g['V'], g['T'], g['W'], g['OBJ']
    size = float((V.max(0) - V.min(0)).max())
    a = bake_ao(V, T, g['N'], reach or size * 0.16, ao, g['OCC'])
    a = 1 - (1 - a) * W[T][:, :, 2]
    a = np.clip(a * 1.12, 0, 1)                         # 开阔面回到全亮
    a = np.clip(a * W[T][:, :, 1], floor, 1)
    col = np.ones((len(T), 3, 4))
    col[:, :, 0] = a
    col[:, :, 1] = np.clip(W[T][:, :, 0], 0, 1)
    col[:, :, 2] = (sum(ord(c) * (i + 3) for i, c in enumerate(iid)) % 251) / 255 if bval is None else bval
    out = {}
    for o in dict.fromkeys(OBJ.tolist()):
        m = OBJ == o
        used, inv = np.unique(T[m], return_inverse=True)
        out[o] = dict(V=V[used], T=inv.reshape(-1, 3), N=g['N'][m], UV=g['UV'][m], COL=col[m], MAT=g['MAT'][m], PID=g['PID'][m])
    return out
