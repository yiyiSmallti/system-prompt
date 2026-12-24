"""建模小工具：旋转体、扫掠、鼓包、挤出、圆角盒、薄片，全部返回 Part。

单位厘米，Z 朝上，正面朝 -Y；导出时统一乘 0.01 变成米。
同一套函数能出两档精度：Q=1 是进游戏的模型，Q>1 是图标用的高模（只加细分，造型和随机摆放不变）。
"""
import math
import contextlib
import numpy as np
import bpy  # noqa: F401  先载入 bpy 才有 mathutils
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
from mathutils.bvhtree import BVHTree

Q = 1.0


def seg(n, lo=3):
    return max(lo, int(round(n * Q)))


@contextlib.contextmanager
def quality(q):
    global Q
    old, Q = Q, q
    try:
        yield
    finally:
        Q = old


def rng(seed):
    return np.random.default_rng(seed)


def rotm(axis, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    if axis == 'x':
        return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    if axis == 'y':
        return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def unit(a):
    a = np.asarray(a, float)
    n = np.linalg.norm(a, axis=-1, keepdims=True)
    return a / np.where(n < 1e-12, 1, n)


def basis(n, spin=0.0):
    """以 n 为 z 轴的正交基，spin 绕 n 转（度）。"""
    n = unit(np.asarray(n, float))
    h = np.array([0, 0, 1.0]) if abs(n[2]) < 0.9 else np.array([0, 1.0, 0])
    x = unit(np.cross(h, n))
    y = np.cross(n, x)
    a = math.radians(spin)
    x, y = x * math.cos(a) + y * math.sin(a), y * math.cos(a) - x * math.sin(a)
    return np.stack([x, y, n], 1)


# ---------------------------------------------------------------- 曲线

def fillet(pts, rad, n=3, closed=False):
    """给折线的拐角倒圆：rad 是单个半径或逐点半径（0 = 保持尖角）。"""
    pts = [np.asarray(p, float) for p in pts]
    k = len(pts)
    rad = [rad] * k if np.isscalar(rad) else list(rad)
    out = []
    for i, p in enumerate(pts):
        r = rad[i]
        if r <= 0 or (not closed and i in (0, k - 1)):
            out.append(p)
            continue
        a, b = pts[(i - 1) % k], pts[(i + 1) % k]
        da, db = a - p, b - p
        la, lb = np.linalg.norm(da), np.linalg.norm(db)
        da, db = da / la, db / lb
        cosv = float(np.clip(da @ db, -1, 1))
        half = math.acos(cosv) / 2
        if half > math.pi / 2 - 0.02 or half < 0.02:
            out.append(p)
            continue
        t = min(r / math.tan(half), la * 0.49, lb * 0.49)
        rr = t * math.tan(half)
        c = p + unit(da + db) * (rr / math.sin(half))
        s, e = p + da * t - c, p + db * t - c
        ang = math.pi - 2 * half
        m = seg(n, 1)
        for j in range(m + 1):
            f = j / m
            w = (math.sin((1 - f) * ang) * s + math.sin(f * ang) * e) / math.sin(ang)
            out.append(c + w)
    return np.array(out)


def spline(pts, n, closed=False):
    """过点的 Catmull-Rom 曲线，均匀弧长取 n 段（按 Q 加密）。"""
    p = np.asarray(pts, float)
    if closed:
        q = np.vstack([p[-1], p, p[0], p[1]])
    else:
        q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    fine = []
    for i in range(1, len(q) - 2):
        t = np.linspace(0, 1, 24, endpoint=False)[:, None]
        a, b, c, d = q[i - 1], q[i], q[i + 1], q[i + 2]
        fine.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    fine = np.vstack(fine + [q[-2][None]])
    return resample(fine, seg(n), closed)


def resample(p, n, closed=False):
    p = np.asarray(p, float)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    t = np.linspace(0, d[-1], n + 1)
    out = np.stack([np.interp(t, d, p[:, k]) for k in range(p.shape[1])], 1)
    return out[:-1] if closed else out


def circle(r, n, cx=0, cy=0, ry=None, a0=0):
    t = np.radians(a0) + np.arange(seg(n)) / seg(n) * 2 * math.pi
    return np.stack([cx + r * np.cos(t), cy + (ry or r) * np.sin(t)], 1)


def rrect(w, h, r, n=3, cx=0, cy=0):
    """圆角矩形轮廓，逆时针。"""
    p = [(-w / 2 + cx, -h / 2 + cy), (w / 2 + cx, -h / 2 + cy), (w / 2 + cx, h / 2 + cy), (-w / 2 + cx, h / 2 + cy)]
    return fillet(p, r, n, True)


def area2(p):
    x, y = p[:, 0], p[:, 1]
    return 0.5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))


# ---------------------------------------------------------------- Part

class Part:
    """一块网格：顶点、三角面、逐角 UV（在自己的贴图块里 0–1），加上材质、贴图块和图标渲染用的参数。

    fx：gloss 高光强度，gp 高光锐度，rim 边缘光，sss 透光感，lw 描边粗细倍数，em 自发光，alpha 透明度，
    steam/holo 特殊处理，noao 不算遮蔽，aomin 遮蔽的下限，cast 是否投影。
    """

    def __init__(s, v, f, uv, tex, mat, ang=50, **fx):
        s.v = np.asarray(v, float).reshape(-1, 3)
        s.f = np.asarray(f, int).reshape(-1, 3)
        s.uv = np.asarray(uv, float).reshape(-1, 3, 2)
        s.tex, s.mat, s.ang, s.fx = tex, mat, ang, fx
        s.dress = False
        s._clean()

    def _clean(s):
        key = np.round(s.v * 2e4).astype(np.int64)
        _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
        inv = inv.reshape(-1)
        s.v = s.v[first]
        s.f = inv[s.f]
        a, b, c = s.f.T
        ok = (a != b) & (b != c) & (a != c)
        n = np.cross(s.v[b] - s.v[a], s.v[c] - s.v[a])
        ok &= np.linalg.norm(n, axis=1) > 1e-7
        if not ok.all():
            s.f, s.uv = s.f[ok], s.uv[ok]
            if not isinstance(s.tex, str):
                s.tex = np.asarray(s.tex)[ok]

    @property
    def tris(s):
        return len(s.f)

    def copy(s):
        p = Part.__new__(Part)
        p.v, p.f, p.uv = s.v.copy(), s.f.copy(), s.uv.copy()
        p.tex, p.mat, p.ang, p.fx, p.dress = s.tex, s.mat, s.ang, dict(s.fx), s.dress
        return p

    def set(s, tex=None, mat=None, ang=None, **fx):
        if tex is not None:
            s.tex = tex
        if mat is not None:
            s.mat = mat
        if ang is not None:
            s.ang = ang
        s.fx.update(fx)
        return s

    def move(s, x=0, y=0, z=0):
        s.v = s.v + np.array([x, y, z], float)
        return s

    def rot(s, axis, deg, at=(0, 0, 0)):
        at = np.asarray(at, float)
        s.v = (s.v - at) @ rotm(axis, deg).T + at
        return s

    def mul(s, m):
        s.v = s.v @ np.asarray(m, float).T
        if np.linalg.det(m) < 0:
            s.flip()
        return s

    def scale(s, x, y=None, z=None):
        y, z = x if y is None else y, x if z is None else z
        s.v = s.v * np.array([x, y, z], float)
        if x * y * z < 0:
            s.flip()
        return s

    def flip(s):
        s.f = s.f[:, ::-1]
        s.uv = s.uv[:, ::-1]
        return s

    def bend(s, fn):
        s.v = np.asarray(fn(s.v.copy()), float)
        return s

    def uvbox(s, u0, v0, u1, v1):
        s.uv = np.array([u0, v0]) + s.uv * np.array([u1 - u0, v1 - v0])
        return s

    def planar(s, axes='xy', box=None, pad=0.0):
        """按投影重算 UV；box=(a0,b0,a1,b1)，缺省用自己的包围盒。"""
        i, j = 'xyz'.index(axes[0]), 'xyz'.index(axes[1])
        p = s.v[:, [i, j]]
        lo, hi = (p.min(0), p.max(0)) if box is None else (np.array(box[:2], float), np.array(box[2:], float))
        size = np.where(hi - lo == 0, 1, hi - lo)
        s.uv = (pad + (p - lo) / size * (1 - 2 * pad))[s.f]
        return s

    def normals(s):
        return corner_normals(s.v, s.f, s.ang)


def join(parts):
    """把同贴图同材质的几块并成一个 Part（描边时当成一体）。"""
    parts = [p for p in parts if p.tris]
    v, f, uv, tex, k = [], [], [], [], 0
    mixed = len({p.tex if isinstance(p.tex, str) else id(p) for p in parts}) > 1
    for p in parts:
        v.append(p.v)
        f.append(p.f + k)
        uv.append(p.uv)
        if mixed:
            tex.append(np.array([p.tex] * p.tris, object) if isinstance(p.tex, str) else np.asarray(p.tex, object))
        k += len(p.v)
    o = parts[0].copy()
    o.v, o.f, o.uv = np.vstack(v), np.vstack(f), np.vstack(uv)
    o.tex = np.concatenate(tex) if mixed else parts[0].tex
    return o


def corner_normals(v, f, ang):
    """按夹角阈值平滑的逐角法线（面积×角度加权）。"""
    p = v[f]
    fn = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    area = np.linalg.norm(fn, axis=1, keepdims=True)
    un = fn / np.where(area < 1e-14, 1, area)
    if ang <= 0:
        return np.repeat(un[:, None], 3, 1)
    w = np.zeros((len(f), 3))
    for k in range(3):
        a = unit(p[:, (k + 1) % 3] - p[:, k])
        b = unit(p[:, (k + 2) % 3] - p[:, k])
        w[:, k] = np.arccos(np.clip((a * b).sum(1), -1, 1))
    wn = un[:, None] * w[..., None] * np.sqrt(area)[:, None]
    if ang >= 180:
        acc = np.zeros_like(v)
        for k in range(3):
            np.add.at(acc, f[:, k], wn[:, k])
        return unit(acc)[f]
    # 每个顶点上，把法线夹角小于阈值的面两两累加
    flat = f.reshape(-1)
    face = np.repeat(np.arange(len(f)), 3)
    corner = np.arange(len(flat))
    order = np.argsort(flat, kind='stable')
    vs = flat[order]
    start = np.r_[0, np.nonzero(np.diff(vs))[0] + 1]
    count = np.diff(np.r_[start, len(vs)])
    out = np.zeros((len(flat), 3))
    lim = math.cos(math.radians(ang))
    wf = wn.reshape(-1, 3)
    for c in np.unique(count):
        rows = start[count == c][:, None] + np.arange(c)
        cor = corner[order][rows]
        fa = face[order][rows]
        nn = un[fa]
        near = np.einsum('aik,ajk->aij', nn, nn) >= lim - 1e-9
        out[cor.reshape(-1)] = np.einsum('aij,ajk->aik', near.astype(float), wf[cor]).reshape(-1, 3)
    return unit(out).reshape(-1, 3, 3)


# ---------------------------------------------------------------- 基本形

def surf(P, UV, tex, mat, ang=50, flip=False, **fx):
    """参数曲面：P 是 (行, 列, 3)，行向上、列向右时法线朝外。四边形沿短对角线切开。"""
    P, UV = np.asarray(P, float), np.asarray(UV, float)
    a, b = P.shape[:2]
    i, j = np.meshgrid(np.arange(a - 1), np.arange(b - 1), indexing='ij')
    q = np.stack([i * b + j, i * b + j + 1, (i + 1) * b + j + 1, (i + 1) * b + j], -1).reshape(-1, 4)
    v = P.reshape(-1, 3)
    uv = UV.reshape(-1, 2)
    d1 = np.linalg.norm(v[q[:, 0]] - v[q[:, 2]], axis=1)
    d2 = np.linalg.norm(v[q[:, 1]] - v[q[:, 3]], axis=1)
    s = (d1 <= d2 * 1.0001)[:, None]
    t1 = np.where(s, q[:, [0, 1, 2]], q[:, [0, 1, 3]])
    t2 = np.where(s, q[:, [0, 2, 3]], q[:, [1, 2, 3]])
    f = np.stack([t1, t2], 1).reshape(-1, 3)
    p = Part(v, f, uv[f], tex, mat, ang, **fx)
    return p.flip() if flip else p


def grid(nu, nv, fn, tex, mat, ang=50, flip=False, **fx):
    """fn(u, v) -> (...,3)，u 向右 v 向上。"""
    u = np.linspace(0, 1, seg(nu, 1) + 1)
    v = np.linspace(0, 1, seg(nv, 1) + 1)
    U, V = np.meshgrid(u, v)
    return surf(fn(U, V), np.stack([U, V], -1), tex, mat, ang, flip, **fx)


def arclen(p):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.asarray(p, float), axis=0), axis=1))]
    return d / d[-1]


def lathe(prof, n, tex, mat, ang=50, uv='cyl', rmul=None, zadd=None, vs=None, start=-90, span=360, box=None, **fx):
    """绕 Z 轴旋转。prof 从外侧底部往上走、翻过口沿再往里走，法线就朝外。
    uv='cyl'：u 绕一圈（0.5 正对 -Y），v 沿轮廓；uv='top'：俯视投影。"""
    prof = np.asarray(prof, float)
    m = seg(n) if span == 360 else max(1, seg(n))
    t = np.linspace(0, 1, m + 1)
    th = np.radians(start + (t - 0.5) * span)
    R, TH = np.meshgrid(prof[:, 0], th, indexing='ij')
    Z = np.repeat(prof[:, 1:2], m + 1, 1)
    if rmul is not None:
        R = R * rmul(TH, Z)
    if zadd is not None:
        Z = Z + zadd(TH, R)
    P = np.stack([R * np.cos(TH), R * np.sin(TH), Z], -1)
    if span == 360:
        P[:, -1] = P[:, 0]
    if uv == 'cyl':
        V = np.asarray(vs, float) if vs is not None else arclen(prof)
        UV = np.stack(np.broadcast_arrays(t[None, :], V[:, None]), -1)
    else:
        r = box or np.abs(prof[:, 0]).max()
        UV = np.stack([0.5 + P[..., 0] / (2 * r), 0.5 + P[..., 1] / (2 * r)], -1)
    return surf(P, UV, tex, mat, ang, **fx)


def disc(r, z, n, tex, mat, rings=1, h=None, ang=60, rmul=None, box=None, r0=0.0, **fx):
    """俯视投影的圆面，h(x,y) 给高度。"""
    rr = np.linspace(r, r0, seg(rings, 1) + 1)
    m = seg(n)
    th = np.linspace(0, 2 * math.pi, m + 1)
    R, TH = np.meshgrid(rr, th, indexing='ij')
    if rmul is not None:
        R = R * rmul(TH)
    X, Y = R * np.cos(TH), R * np.sin(TH)
    Z = np.full_like(X, z) + (h(X, Y) if h is not None else 0)
    X[:, -1], Y[:, -1], Z[:, -1] = X[:, 0], Y[:, 0], Z[:, 0]
    b = box or r
    UV = np.stack([0.5 + X / (2 * b), 0.5 + Y / (2 * b)], -1)
    return surf(np.stack([X, Y, Z], -1), UV, tex, mat, ang, **fx)


def ball(rx, ry, rz, n, m, tex, mat, ang=180, disp=None, uv='sph', z0=-90, z1=90, cap=False, **fx):
    """椭球（可只取一段纬度），disp(单位方向)->半径倍数。uv：sph 经纬、top 俯视、front 正视。"""
    a = np.radians(np.linspace(z0, z1, seg(m, 2) + 1))
    k = seg(n)
    t = np.linspace(0, 1, k + 1)
    th = np.radians(-90) + (t - 0.5) * 2 * math.pi
    A, TH = np.meshgrid(a, th, indexing='ij')
    D = np.stack([np.cos(A) * np.cos(TH), np.cos(A) * np.sin(TH), np.sin(A)], -1)
    D[:, -1] = D[:, 0]
    S = np.ones(D.shape[:2]) if disp is None else disp(D)
    P = D * S[..., None] * np.array([rx, ry, rz])
    for row, lat in ((0, z0), (-1, z1)):
        if abs(lat) == 90:
            P[row] = P[row].mean(0)
    if uv == 'sph':
        UV = np.stack(np.broadcast_arrays(t[None, :], np.linspace(0, 1, len(a))[:, None]), -1)
    elif uv == 'top':
        UV = 0.5 + D[..., :2] * 0.5
    else:
        UV = 0.5 + D[..., [0, 2]] * 0.5
    part = surf(P, UV, tex, mat, ang, **fx)
    if cap and z0 > -90:
        c = P[0, :-1]
        part = join([part, fan(c[::-1], tex, mat, uvs=UV[0, :-1][::-1])])
        part.ang = min(ang, 60)
    return part


def fan(loop, tex, mat, uvs=None, ang=50, **fx):
    """把一圈点封成平面（逆时针朝外），用 Delaunay 三角化，不出狭长扇形。"""
    loop = np.asarray(loop, float)
    c = loop.mean(0)
    n = np.zeros(3)
    for i in range(len(loop)):
        n += np.cross(loop[i] - c, loop[(i + 1) % len(loop)] - c)
    b = basis(n)
    p2 = (loop - c) @ b[:, :2]
    f = tri2d(p2)[1]
    uvs = np.full((len(loop), 2), 0.5) if uvs is None else np.asarray(uvs)
    return Part(loop, f, uvs[f], tex, mat, ang, **fx)


def inside(pts, poly):
    x, y = pts[:, 0:1], pts[:, 1:2]
    a, b = poly, np.roll(poly, -1, 0)
    cond = (a[:, 1] > y) != (b[:, 1] > y)
    dy = np.where(b[:, 1] == a[:, 1], 1e-12, b[:, 1] - a[:, 1])
    xs = (b[:, 0] - a[:, 0]) * (y - a[:, 1]) / dy + a[:, 0]
    return (np.sum(cond & (x < xs), 1) % 2) == 1


def edge_dist(pts, polys):
    d = np.full(len(pts), 1e9)
    for poly in polys:
        a, b = poly, np.roll(poly, -1, 0)
        ab = b - a
        L = (ab ** 2).sum(1) + 1e-12
        for i in range(0, len(pts), 4096):
            p = pts[i:i + 4096, None]
            t = np.clip(((p - a) * ab).sum(2) / L, 0, 1)
            q = a + t[..., None] * ab
            d[i:i + 4096] = np.minimum(d[i:i + 4096], np.sqrt(((p - q) ** 2).sum(2)).min(1))
    return d


def tri2d(outline, sp=0, holes=(), extra=None, rings=()):
    """带约束的平面三角化，sp>0 时在里面撒六角格点。返回点和逆时针三角形，轮廓点排在最前面。
    rings：在离边这几个距离上各排一圈点，让三角形顺着边走，鼓面的明暗交界线才平滑。"""
    o = np.asarray(outline, float)
    loops = [o] + [np.asarray(h, float) for h in holes]
    pts = [l for l in loops]
    if sp > 0:
        sp = sp / max(Q, 0.5) ** 0.85
        lo, hi = o.min(0), o.max(0)
        xs = np.arange(lo[0], hi[0] + sp, sp)
        ys = np.arange(lo[1], hi[1] + sp, sp * 0.866)
        X, Y = np.meshgrid(xs, ys)
        X = X + (np.arange(len(ys)) % 2)[:, None] * sp / 2
        g = np.stack([X.ravel(), Y.ravel()], 1)
        k = inside(g, o)
        for h in loops[1:]:
            k &= ~inside(g, h)
        g = g[k]
        pts.append(g[edge_dist(g, loops) > (rings[-1] if len(rings) else 0) + sp * 0.5])
    for i, r in enumerate(rings):
        q = offset(o, r)
        q = resample(np.vstack([q, q[:1]]), max(8, len(o) - 4 * i), True)
        pts.append(q[(edge_dist(q, loops) > r * 0.93) & inside(q, o)])
    if extra is not None and len(extra):
        pts.append(np.asarray(extra, float))
    allp = np.vstack(pts)
    edges, k = [], 0
    for l in loops:
        edges += [(k + i, k + (i + 1) % len(l)) for i in range(len(l))]
        k += len(l)
    r = delaunay_2d_cdt([Vector(p) for p in allp], edges, [], 0, 1e-7)
    vv = np.array([tuple(p) for p in r[0]])
    # 输出点可能合并过，映射回原来的序号
    back = np.array([src[0] if src else -1 for src in r[3]])
    f = np.array([tuple(t) for t in r[2]], int)
    c = vv[f].mean(1)
    k = inside(c, o)
    for h in loops[1:]:
        k &= ~inside(c, h)
    f = back[f[k]]
    a = allp[f]
    s = (a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 1, 1] - a[:, 0, 1]) * (a[:, 2, 0] - a[:, 0, 0])
    f[s < 0] = f[s < 0][:, ::-1]
    f = f[np.abs(s) > 1e-9]
    return allp, f


def dome(edge, h):
    """鼓包的截面：离边 edge 以内从 0 圆滑升到 h。"""
    def fn(d, p):
        t = np.clip(d / edge, 0, 1)
        return h * np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1))
    return fn


def puff(outline, sp, front, back=None, tex='', mat='', ang=180, holes=(), uvbox=None, backtex=None, extra=None, rings=(), **fx):
    """平面轮廓鼓成立体：front(离边距离, xy)->+z，back 同理往 -z（None 时背面是平的，False 不要背面）。
    先在 XY 平面里做，朝 +Z；要竖起来就 .rot('x', 90)，正面就朝 -Y。"""
    o = np.asarray(outline, float)
    if area2(o) < 0:
        o = o[::-1]
    p, f = tri2d(o, sp, holes, extra, rings)
    d = edge_dist(p, [o] + [np.asarray(h, float) for h in holes])
    nb = len(o) + sum(len(h) for h in holes)
    d[:nb] = 0
    lo, hi = (o.min(0), o.max(0)) if uvbox is None else (np.array(uvbox[:2], float), np.array(uvbox[2:], float))
    uv = (p - lo) / (hi - lo)
    zf = np.broadcast_to(np.asarray(front(d, p), float), (len(p),)).copy()
    a = Part(np.c_[p, zf], f, uv[f], tex, mat, ang, **fx)
    if back is False:
        return a
    zb = np.zeros(len(p)) if back is None else np.broadcast_to(-np.asarray(back(d, p), float), (len(p),)).copy()
    zb[:nb] = zf[:nb]          # 正反两面在边上缝死，不留缝
    b = Part(np.c_[p, zb], f[:, ::-1], uv[f[:, ::-1]], backtex or tex, mat, ang, **fx)
    o2 = join([a, b])
    o2.ang = ang
    return o2


def offset(outline, d):
    """逆时针轮廓向内收 d。"""
    o = np.asarray(outline, float)
    e = unit(np.roll(o, -1, 0) - o)
    n = np.stack([-e[:, 1], e[:, 0]], 1)
    m = unit(n + np.roll(n, 1, 0))
    c = np.clip((m * n).sum(1), 0.35, 1)
    return o + m * (d / c)[:, None]


def slab(outline, t, bev, tex, mat, nb=1, ang=40, holes=(), uvbox=None, sp=0, top=None, sidetex=None, base=True, back=None, **fx):
    """轮廓挤出成厚 t 的板，上下边倒角 bev；朝 +Z，底在 z=0。top(xy)->额外高度。base=False 不要底面（贴死在别的面上时）。
    back 给背面单独的贴图名，左右翻过来贴，从背后看字是正的。"""
    o = np.asarray(outline, float)
    if area2(o) < 0:
        o = o[::-1]
    hs = [np.asarray(h, float) for h in holes]
    hs = [h if area2(h) < 0 else h[::-1] for h in hs]
    k = seg(nb, 1) if bev > 0 else 0
    lo, hi = (o.min(0), o.max(0)) if uvbox is None else (np.array(uvbox[:2], float), np.array(uvbox[2:], float))
    uvf = lambda p: (p[..., :2] - lo) / (hi - lo)
    parts = []
    rings_all = []
    for loop in [o] + hs:
        rings = []
        for i in range(k + 1):
            a = math.pi / 2 * i / k if k else 0
            rings.append((offset(loop, bev * (1 - math.sin(a))) if k else loop, bev * (1 - math.cos(a)) if k else 0))
        rows = [np.c_[r, np.full(len(r), z)] for r, z in rings] + [np.c_[r, np.full(len(r), t - z)] for r, z in rings[::-1]]
        P = np.array([np.vstack([r, r[:1]]) for r in rows])
        UV = uvf(P)
        if sidetex:
            UV = np.stack(np.broadcast_arrays(np.linspace(0, 1, P.shape[1])[None], np.linspace(0, 1, P.shape[0])[:, None]), -1)
        parts.append(surf(P, UV, sidetex or tex, mat, ang, **fx))
        rings_all.append(rings[0][0])
    p, f = tri2d(rings_all[0], sp, rings_all[1:])
    zt = np.full(len(p), float(t)) + (top(p) if top else 0)
    parts.append(Part(np.c_[p, zt], f, uvf(p)[f], tex, mat, ang, **fx))
    if base:
        q = uvf(p)
        if back:
            q[:, 0] = 1 - q[:, 0]
        parts.append(Part(np.c_[p, np.zeros(len(p))], f[:, ::-1], q[f[:, ::-1]], back or tex, mat, ang, **fx))
    o2 = join(parts)
    o2.ang = ang
    return o2


def readable(p, tex=None):
    """薄片的背面会把字照反：反着贴的面左右翻过来，或者换成另一块贴图 tex。"""
    a, b = p.uv[:, 1] - p.uv[:, 0], p.uv[:, 2] - p.uv[:, 0]
    m = a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0] < 0
    if tex:
        t = np.array([p.tex] * p.tris, object) if isinstance(p.tex, str) else np.array(p.tex, object)
        t[m] = tex
        p.tex = t
    else:
        p.uv = p.uv.copy()
        p.uv[m, :, 0] = 1 - p.uv[m, :, 0]
    return p


def frames(p, up=None):
    """沿路径平行移动的坐标架：返回 切线、法线、副法线。"""
    t = np.zeros_like(p)
    t[1:-1] = p[2:] - p[:-2]
    t[0], t[-1] = p[1] - p[0], p[-1] - p[-2]
    t = unit(t)
    n = np.zeros_like(p)
    ref = np.array(up if up is not None else ([0, 0, 1.0] if abs(t[0][2]) < 0.9 else [1.0, 0, 0]), float)
    n[0] = unit(ref - t[0] * (ref @ t[0]))
    for i in range(1, len(p)):
        if up is not None:
            q = ref - t[i] * (ref @ t[i])
            n[i] = unit(q) if np.linalg.norm(q) > 0.1 else n[i - 1]
            continue
        ax = np.cross(t[i - 1], t[i])
        s = np.linalg.norm(ax)
        q = n[i - 1]
        if s > 1e-9:
            ax = ax / s
            a = math.atan2(s, float(t[i - 1] @ t[i]))
            q = q * math.cos(a) + np.cross(ax, q) * math.sin(a) + ax * (ax @ q) * (1 - math.cos(a))
        n[i] = unit(q - t[i] * (q @ t[i]))
    return t, n, np.cross(t, n)


def sweep(path, r, n, tex, mat, ang=60, cap='round', up=None, shape=None, twist=None, caps=2, uvrep=1.0, **fx):
    """沿路径扫掠。r 标量、逐点、或 (K,2) 椭圆半轴；shape 给单位截面多边形（逆时针）。
    v 沿路径，u 绕一圈。cap：round 圆头、flat 平头、None 开口。"""
    p = np.asarray(path, float)
    K = len(p)
    r = np.asarray(r, float)
    if r.ndim == 0:
        r = np.full(K, float(r))
    if r.ndim == 1:
        r = np.stack([r, r], 1)
    if len(r) != K:
        s = np.linspace(0, 1, len(r))
        r = np.stack([np.interp(np.linspace(0, 1, K), s, r[:, k]) for k in (0, 1)], 1)
    t, a, b = frames(p, up)
    if shape is None:
        m = seg(n)
        th = np.arange(m) / m * 2 * math.pi
        cs = np.stack([np.cos(th), np.sin(th)], 1)
    else:
        cs = np.asarray(shape, float)
    cs = np.vstack([cs, cs[:1]])
    tw = np.zeros(K) if twist is None else np.interp(np.linspace(0, 1, K), np.linspace(0, 1, len(twist)), twist)
    dist = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    rows, vs = [], []

    def ring(i, k, along):
        c, s = math.cos(tw[i]), math.sin(tw[i])
        x = (cs[:, 0] * c - cs[:, 1] * s) if shape is not None else None
        if shape is not None:
            y = cs[:, 0] * s + cs[:, 1] * c
            X, Y = x * r[i, 0] * k, y * r[i, 1] * k
        else:
            X0, Y0 = cs[:, 0] * r[i, 0] * k, cs[:, 1] * r[i, 1] * k
            X, Y = X0 * c - Y0 * s, X0 * s + Y0 * c
        rows.append(p[i] + t[i] * along + a[i] * X[:, None] + b[i] * Y[:, None])
        vs.append(dist[i] + along)

    cn = seg(caps, 1)
    if cap == 'round':
        for j in range(cn):
            q = math.pi / 2 * j / cn
            ring(0, math.sin(q), -math.cos(q) * r[0].min())
    elif cap == 'flat':
        ring(0, 0, 0)
    for i in range(K):
        ring(i, 1, 0)
    if cap == 'round':
        for j in range(cn - 1, -1, -1):
            q = math.pi / 2 * j / cn
            ring(K - 1, math.sin(q), math.cos(q) * r[-1].min())
    elif cap == 'flat':
        ring(K - 1, 0, 0)
    P = np.array(rows)
    V = np.array(vs)
    V = (V - V[0]) / (V[-1] - V[0]) * uvrep
    U = np.linspace(0, 1, P.shape[1])
    UV = np.stack(np.broadcast_arrays(U[None], V[:, None]), -1)
    # 截面在 (a,b) 平面逆时针、沿 t 前进：行向前、列逆时针 → 法线朝外
    return surf(P, UV, tex, mat, ang, **fx)


def ribbon(path, w, th, tex, mat, up=(0, 0, 1), ang=50, **fx):
    """扁带子：宽 w、厚 th，宽面法线尽量朝 up。"""
    p = np.asarray(path, float)
    t, a, _ = frames(p, up)
    w = np.broadcast_to(np.asarray(w, float), (len(p),))
    L = arclen(p)
    side = unit(np.cross(t, a))
    top = p + a * th / 2
    bot = p - a * th / 2
    A = side * (w / 2)[:, None]
    P = np.stack([bot - A, bot + A, top + A, top - A, bot - A], 1)
    UV = np.stack(np.broadcast_arrays(np.array([0, 1, 1, 0, 0.0])[None], L[:, None]), -1)
    q = surf(P, UV, tex, mat, ang, **fx)
    ends = []
    for i, order in ((0, [3, 2, 1, 0]), (-1, [0, 1, 2, 3])):
        lp = P[i, order]
        ends.append(Part(lp, [[0, 1, 2], [0, 2, 3]], UV[i, order][[[0, 1, 2], [0, 2, 3]]], tex, mat, ang, **fx))
    o = join([q] + ends)
    o.ang = ang
    # 用体积符号确认朝外
    if volume(o) < 0:
        o.flip()
    return o


def sheet(P, UV, th, tex, mat, ang=50, backtex=None, **fx):
    """有厚度的薄片：P (行,列,3) 是正面，往法线反方向加厚 th。"""
    P, UV = np.asarray(P, float), np.asarray(UV, float)
    du = np.gradient(P, axis=1)
    dv = np.gradient(P, axis=0)
    N = unit(np.cross(du, dv))
    B = P - N * th
    front = surf(P, UV, tex, mat, ang, **fx)
    back = surf(B, UV, backtex or tex, mat, ang, flip=True, **fx)
    ring = lambda X: np.concatenate([X[0, :], X[1:, -1], X[-1, -2::-1], X[-2::-1, 0]])
    e = surf(np.stack([ring(B), ring(P)]), np.stack([ring(UV)] * 2), tex, mat, 20, **fx)
    o = join([front, back, e])
    o.ang = ang
    return o


def gridsheet(nu, nv, fn, th, tex, mat, ang=50, **fx):
    u, v = np.linspace(0, 1, seg(nu, 1) + 1), np.linspace(0, 1, seg(nv, 1) + 1)
    U, V = np.meshgrid(u, v)
    return sheet(fn(U, V), np.stack([U, V], -1), th, tex, mat, ang, **fx)


def rbox(w, d, h, r, tex, mat, n=2, ang=50, faces=None, cuts=(1, 1, 1), **fx):
    """圆角盒，中心在原点。faces 给每面的 (贴图块, u0,v0,u1,v1)：front/back/left/right/top/bottom。"""
    hx, hy, hz = w / 2, d / 2, h / 2
    r = min(r, hx * 0.999, hy * 0.999, hz * 0.999)
    k = seg(n, 1)
    if k == 1 and tuple(cuts) == (1, 1, 1):
        return _cbox(hx, hy, hz, r, tex, mat, ang, faces, fx)

    def axis(half, c):
        core = np.linspace(-(half - r), half - r, max(1, c) + 1)
        a = r * np.tan(np.linspace(0, math.pi / 4, k + 1)[1:])
        return np.r_[-(half - r) - a[::-1], core, (half - r) + a]

    ax, ay, az = axis(hx, cuts[0]), axis(hy, cuts[1]), axis(hz, cuts[2])
    lim = np.array([hx - r, hy - r, hz - r])

    def push(P):
        q = np.clip(P, -lim, lim)
        dd = P - q
        L = np.linalg.norm(dd, axis=-1, keepdims=True)
        return q + dd / np.where(L < 1e-12, 1, L) * r

    out = []
    spec = {
        'front': (ax, az, lambda a, b: np.stack([a, np.full_like(a, -hy), b], -1)),
        'back': (-ax[::1], az, lambda a, b: np.stack([a, np.full_like(a, hy), b], -1)),
        'right': (ay, az, lambda a, b: np.stack([np.full_like(a, hx), a, b], -1)),
        'left': (-ay[::1], az, lambda a, b: np.stack([np.full_like(a, -hx), a, b], -1)),
        'top': (ax, ay, lambda a, b: np.stack([a, b, np.full_like(a, hz)], -1)),
        'bottom': (ax, -ay[::1], lambda a, b: np.stack([a, b, np.full_like(a, -hz)], -1)),
    }
    for name, (ua, va, fn) in spec.items():
        U, V = np.meshgrid(ua, va)
        P = push(fn(U, V))
        uu = (ua - ua[0]) / (ua[-1] - ua[0])
        vv = (va - va[0]) / (va[-1] - va[0])
        UU, VV = np.meshgrid(uu, vv)
        t, u0, v0, u1, v1 = tex, 0, 0, 1, 1
        if faces and name in faces:
            fs = faces[name]
            if isinstance(fs, str):
                t = fs
            else:
                t, u0, v0, u1, v1 = fs
        out.append(surf(P, np.stack([u0 + UU * (u1 - u0), v0 + VV * (v1 - v0)], -1), t, mat, ang, **fx))
    o = join(out)
    o.ang = ang
    return o


def _cbox(hx, hy, hz, r, tex, mat, ang, faces, fx):
    """倒角盒：6 面 + 12 条棱 + 8 个角，共 44 面。棱归到相邻面的贴图边缘。"""
    H = np.array([hx, hy, hz])
    b = r * 0.72
    axes = {'front': (0, 2, 1, -1, 1), 'back': (0, 2, 1, 1, -1), 'right': (1, 2, 0, 1, 1), 'left': (1, 2, 0, -1, -1), 'top': (0, 1, 2, 1, 1), 'bottom': (0, 1, 2, -1, 1)}
    corner = {}
    out = []

    def tf(name, a, b2):
        t, u0, v0, u1, v1 = tex, 0, 0, 1, 1
        fs = (faces or {}).get(name)
        if fs is not None:
            if isinstance(fs, str):
                t = fs
            else:
                t, u0, v0, u1, v1 = fs
        return t, np.stack([u0 + a * (u1 - u0), v0 + b2 * (v1 - v0)], -1)
    for name, (i, j, k, sg, fl) in axes.items():
        P = np.zeros((4, 3))
        q = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)], float)
        P[:, i], P[:, j], P[:, k] = q[:, 0] * (H[i] - b) * fl, q[:, 1] * (H[j] - b) * (-1 if name == 'bottom' else 1), sg * H[k]
        e = b / np.array([2 * H[i], 2 * H[j]])
        uv = np.where(q < 0, e, 1 - e)
        t, UV = tf(name, uv[:, 0], uv[:, 1])
        out.append(Part(P, [[0, 1, 2], [0, 2, 3]], UV[[[0, 1, 2], [0, 2, 3]]], t, mat, ang, **fx))
        for c in range(4):
            corner[(name, tuple(np.sign(P[c]).astype(int)))] = P[c]
    own = {0: ('left', 'right'), 1: ('front', 'back'), 2: ('bottom', 'top')}

    def uv_of(name, p):
        i, j, _, _, fl = axes[name]
        a = (p[:, i] * fl / H[i] + 1) / 2
        b2 = (p[:, j] * (-1 if name == 'bottom' else 1) / H[j] + 1) / 2
        return tf(name, np.clip(a, 0.004, 0.996), np.clip(b2, 0.004, 0.996))
    for a1, a2, a3 in ((0, 1, 2), (1, 2, 0), (0, 2, 1)):
        for s1 in (-1, 1):
            for s2 in (-1, 1):
                f1, f2 = own[a1][(s1 + 1) // 2], own[a2][(s2 + 1) // 2]
                key = lambda s3: tuple({a1: s1, a2: s2, a3: s3}[q] for q in range(3))
                P = np.array([corner[(f1, key(-1))], corner[(f1, key(1))], corner[(f2, key(1))], corner[(f2, key(-1))]])
                n = np.cross(P[1] - P[0], P[2] - P[0])
                w = np.zeros(3)
                w[a1], w[a2] = s1, s2
                if n @ w < 0:
                    P = P[::-1]
                main = f1 if f1 in ('front', 'back') else (f2 if f2 in ('front', 'back') else ('top' if 'top' in (f1, f2) else f1))
                t, UV = uv_of(main, P)
                out.append(Part(P, [[0, 1, 2], [0, 2, 3]], UV[[[0, 1, 2], [0, 2, 3]]], t, mat, ang, **fx))
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                key = (sx, sy, sz)
                fs = [own[0][(sx + 1) // 2], own[1][(sy + 1) // 2], own[2][(sz + 1) // 2]]
                P = np.array([corner[(f, key)] for f in fs])
                if np.cross(P[1] - P[0], P[2] - P[0]) @ np.array(key) < 0:
                    P = P[::-1]
                t, UV = uv_of(fs[1], P)
                out.append(Part(P, [[0, 1, 2]], UV[[[0, 1, 2]]], t, mat, ang, **fx))
    o = join(out)
    o._clean()
    o.ang = ang
    return o


def tube_ring(R, r, n, m, tex, mat, ang=180, **fx):
    """平放的圆环。"""
    k = seg(n)
    t = np.linspace(0, 2 * math.pi, k + 1)
    a = np.linspace(0, 2 * math.pi, seg(m) + 1)
    P = np.zeros((len(a), k + 1, 3))
    for i, q in enumerate(a):
        P[i] = np.stack([(R + r * math.cos(q)) * np.cos(t), (R + r * math.cos(q)) * np.sin(t), np.full(k + 1, r * math.sin(q))], 1)
    UV = np.stack(np.broadcast_arrays(np.linspace(0, 1, k + 1)[None], np.linspace(0, 1, len(a))[:, None]), -1)
    return surf(P, UV, tex, mat, ang, **fx)


def volume(p):
    a, b, c = p.v[p.f[:, 0]], p.v[p.f[:, 1]], p.v[p.f[:, 2]]
    return float(np.einsum('ij,ij->i', a, np.cross(b, c)).sum() / 6)


# ---------------------------------------------------------------- 摆放

def sample(part, n, seed, keep=None, spread=0.0):
    """在表面按面积撒点，返回 [(位置, 法线)]；spread>0 时互相隔开。keep(位置,法线)->bool。"""
    g = rng(seed)
    p = part.v[part.f]
    fn = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    ar = np.linalg.norm(fn, axis=1)
    cum = np.cumsum(ar) / ar.sum()
    cn = part.normals()
    out = []
    for _ in range(n * 40):
        if len(out) >= n:
            break
        i = int(np.searchsorted(cum, g.random()))
        a, b = g.random(2)
        if a + b > 1:
            a, b = 1 - a, 1 - b
        q = p[i, 0] + a * (p[i, 1] - p[i, 0]) + b * (p[i, 2] - p[i, 0])
        nn = unit(cn[i, 0] * (1 - a - b) + cn[i, 1] * a + cn[i, 2] * b)
        if keep is not None and not keep(q, nn):
            continue
        if spread and any(np.linalg.norm(q - o[0]) < spread for o in out):
            continue
        out.append((q, nn))
    return out


def put(part, at, normal=(0, 0, 1), spin=0.0, sink=0.0):
    """把 +Z 朝上的小件贴到某点、立在法线上。"""
    o = part.copy()
    o.v = o.v @ basis(normal, spin).T + np.asarray(at, float) - unit(np.asarray(normal, float)) * sink
    return o


def uv01(uv):
    """图集里不能平铺：出界的三角形整块挪回 0–1，跨界的夹住；本来就在界内的不动。"""
    lo, hi = uv.min(1, keepdims=True), uv.max(1, keepdims=True)
    return np.clip(uv - np.where((hi > 1.0001) | (lo < -0.0001), np.floor(lo + 0.02), 0), 0, 1)


def height(parts, xy, base=0.0):
    """从上往下看，xy 处最高的面有多高；给淋酱、撒料贴着实物表面用。"""
    xy = np.asarray(xy, float)
    out = np.full(len(xy), float(base))
    for p in parts:
        t = p.v[p.f]
        a, b, c = t[:, 0], t[:, 1], t[:, 2]
        d = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1])
        ok = np.abs(d) > 1e-9
        a, b, c, d = a[ok], b[ok], c[ok], d[ok]
        for i in range(0, len(xy), 256):
            q = xy[i:i + 256, None]
            u = ((q[..., 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (q[..., 1] - a[:, 1])) / d
            v = ((b[:, 0] - a[:, 0]) * (q[..., 1] - a[:, 1]) - (q[..., 0] - a[:, 0]) * (b[:, 1] - a[:, 1])) / d
            z = a[:, 2] + u * (b[:, 2] - a[:, 2]) + v * (c[:, 2] - a[:, 2])
            z = np.where((u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6), z, -1e9)
            out[i:i + 256] = np.maximum(out[i:i + 256], z.max(1))
    return out


def rest(p, base, sink=0.03):
    """把一件小东西搁到底下的面上：先按接触处的坡度斜一斜，再抬到刚好不穿过去。"""
    xy = p.v[:, :2]
    h = height(base, xy)
    a = np.c_[xy - xy.mean(0), np.ones(len(xy))]
    k = np.linalg.lstsq(a, h, rcond=None)[0]
    p.v[:, 2] += a[:, :2] @ k[:2]
    p.v[:, 2] += (h - p.v[:, 2]).max() - sink
    return p


# ---------------------------------------------------------------- 遮蔽

def fibo(n):
    i = np.arange(n) + 0.5
    ph = math.pi * (1 + 5 ** 0.5) * i
    z = np.sqrt(1 - i / n)
    r = np.sqrt(i / n)
    return np.stack([r * np.cos(ph), r * np.sin(ph), z], 1)


def bake_ao(parts, rays=40, reach=None, ground=0.35, floor=0.55, strength=0.62):
    """逐角遮蔽值（1 亮，最暗 floor）。透明件和冒的热气不参与挡光。"""
    solid = [p for p in parts if not (p.fx.get('steam') or p.fx.get('noao') or p.mat in ('Glass', 'Steam', 'Holo', 'Ice'))]
    if not solid:
        return [np.ones((p.tris, 3)) for p in parts]
    V, F, k = [], [], 0
    for p in solid:
        V.append(p.v)
        F.append(p.f + k)
        k += len(p.v)
    V, F = np.vstack(V), np.vstack(F)
    size = float((V.max(0) - V.min(0)).max())
    reach = reach or size * 0.32
    tree = BVHTree.FromPolygons([Vector(x) for x in V], [tuple(int(i) for i in t) for t in F])
    dirs = fibo(rays)
    eps = size * 0.0025

    def light(pos, n):
        """这一点往外看，没被挡住的比例。"""
        o = pos + n * eps
        D = dirs @ basis(n).T
        hit = 0.0
        ov = Vector(o)
        for d in D:
            h = tree.ray_cast(ov, Vector(d), reach)
            if h[0] is not None:
                hit += 1.0 - 0.75 * (h[3] / reach)
            elif d[2] < -0.05:
                g = -o[2] / d[2]
                if g < reach:
                    hit += ground * (1 - g / reach)
        return 1 - hit / rays
    out = []
    for p in parts:
        if p.fx.get('steam') or p.fx.get('noao') or p.fx.get('em'):
            out.append(np.ones((p.tris, 3)))
            continue
        cn = p.normals().reshape(-1, 3)
        tri = p.v[p.f]
        pos = tri.reshape(-1, 3)
        key = np.round(np.c_[pos * 1e3, cn * 8]).astype(np.int64)
        _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
        val = np.array([light(pos[c], cn[c]) if np.linalg.norm(cn[c]) > 0.5 else 1.0 for c in first])[inv.reshape(-1)].reshape(-1, 3)
        # 大平面只有边上有顶点，直接插值会整面发黑：改用面内取样的平均值
        fn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        ar = np.linalg.norm(fn, axis=1)
        un = fn / np.maximum(ar, 1e-12)[:, None]
        pk = np.round(np.c_[un * 60, (un * tri[:, 0]).sum(1, keepdims=True) / (size * 0.004)]).astype(np.int64)
        _, gi = np.unique(pk, axis=0, return_inverse=True)
        gi = gi.reshape(-1)
        big = np.nonzero(np.bincount(gi, ar) / 2 > (0.11 * size) ** 2)[0]
        for g in big:
            t = np.nonzero(gi == g)[0]
            r = rng(int(g) + 5)
            pick = t[np.searchsorted(np.cumsum(ar[t]) / ar[t].sum(), (np.arange(20) + 0.5) / 20).clip(0, len(t) - 1)]
            w = r.dirichlet((1.6, 1.6, 1.6), len(pick))
            m = np.mean([light(q, un[i]) for q, i in zip(np.einsum('ij,ijk->ik', w, tri[pick]), pick)])
            val[t] = 0.12 * val[t] + 0.88 * m
        a = np.clip(1 - (1 - val) * strength / 0.62 * 0.9, 0, 1)
        lo = max(floor, p.fx.get('aomin', 0))      # 盘子中心压在菜底下，不能让黑影一路插值到盘边
        out.append(np.clip(lo + (1 - lo) * a ** 1.15, lo, 1))
    return out
