# -*- coding: utf-8 -*-
"""噪声体建模工具：纯几何拼装，不依赖 Blender 的修改器和布尔，结果逐字节可重现。

坐标是 Blender 的：1 单位 = 1 米，+Z 上，正面朝 -Y，看向正面时 +X 在画面右边（也就是怪物自己的左手边）。
每个基本体都返回 Geo（顶点、面、每面材质、每角 UV）；倒角面的权重是 0，法线由相邻的大面决定，
所以一段倒角看上去是圆的，大面仍然是平的。
"""
import math
import numpy as np
import bpy  # noqa: F401  先导入它才有 mathutils
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon

TAU = math.tau


# ---------------------------------------------------------------- 变换
def T(x=0.0, y=0.0, z=0.0): return Matrix.Translation((x, y, z))
def RX(d): return Matrix.Rotation(math.radians(d), 4, 'X')
def RY(d): return Matrix.Rotation(math.radians(d), 4, 'Y')
def RZ(d): return Matrix.Rotation(math.radians(d), 4, 'Z')
def SC(x, y=None, z=None): return Matrix.Diagonal((x, x if y is None else y, x if z is None else z, 1.0))


FRONT = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))  # 平面图 (u, v, w) -> (u, -w, v)，正面朝 -Y
BACK = RZ(180) @ FRONT
LEFT = RZ(90) @ FRONT    # 朝 +X
RIGHT = RZ(-90) @ FRONT  # 朝 -X


def aim(d, up=(0, 0, 1), at=(0, 0, 0)):
    """把局部 +Z 对准 d 的矩阵，局部 +Y 尽量靠近 up。"""
    z = Vector(d).normalized(); u = Vector(up)
    if abs(z.dot(u.normalized())) > 0.999: u = Vector((0, 1, 0)) if abs(z.y) < 0.9 else Vector((1, 0, 0))
    x = u.cross(z).normalized(); y = z.cross(x)
    return T(*at) @ Matrix(((x.x, y.x, z.x, 0), (x.y, y.y, z.y, 0), (x.z, y.z, z.z, 0), (0, 0, 0, 1)))


class Geo:
    """顶点、面，以及每个面的材质、平滑角度上限、法线权重、随机数，每个顶点的摆动量。"""
    __slots__ = ('v', 'g', 'f', 'm', 'lim', 'w', 'uv', 'b')

    def __init__(self):
        self.v, self.g, self.f, self.m, self.lim, self.w, self.uv, self.b = [], [], [], [], [], [], [], []

    def add(self, verts, faces, mat, uv=None, lim=50.0, w=1.0, b=0.5, g=0.0):
        o = len(self.v)
        self.v.extend((float(p[0]), float(p[1]), float(p[2])) for p in verts)
        self.g.extend([g] * len(verts) if isinstance(g, (int, float)) else list(g))
        for i, f in enumerate(faces):
            self.f.append(tuple(o + k for k in f))
            self.m.append(mat if isinstance(mat, str) else mat[i])
            self.lim.append(lim)
            self.w.append(w if isinstance(w, (int, float)) else w[i])
            self.uv.append(tuple(uv[i]) if uv is not None and uv[i] is not None else None)
            self.b.append(b)
        return self

    def __iadd__(self, o):
        n = len(self.v)
        self.v.extend(o.v); self.g.extend(o.g)
        self.f.extend(tuple(n + k for k in f) for f in o.f)
        self.m.extend(o.m); self.lim.extend(o.lim); self.w.extend(o.w); self.uv.extend(o.uv); self.b.extend(o.b)
        return self

    def __add__(self, o):
        r = self.copy(); r += o; return r

    def copy(self):
        r = Geo()
        for k in Geo.__slots__: setattr(r, k, list(getattr(self, k)))
        return r

    def at(self, *ms):
        """按矩阵（从左到右相乘）变换后的副本；镜像时翻面。"""
        m = Matrix.Identity(4)
        for k in ms: m = m @ k
        a = np.array(m); p = np.array(self.v, float).reshape(-1, 3)
        r = self.copy()
        r.v = [tuple(q) for q in (p @ a[:3, :3].T + a[:3, 3])]
        if np.linalg.det(a[:3, :3]) < 0: r.flip()
        return r

    def flip(self):
        self.f = [f[::-1] for f in self.f]
        self.uv = [None if u is None else u[::-1] for u in self.uv]
        return self

    def mirror(self): return self.at(SC(-1, 1, 1))

    def orient(self):
        """闭合体：体积为负就整体翻面。"""
        if signed_volume(self) < 0: self.flip()
        return self

    def rand(self, b):
        self.b = [b] * len(self.f); return self

    def sway(self, fn):
        self.g = [float(max(0.0, min(1.0, fn(p)))) for p in self.v]; return self

    def paint(self, mat, where=None):
        for i, f in enumerate(self.f):
            if where is None or where(np.mean([self.v[k] for k in f], axis=0)): self.m[i] = mat
        return self

    def bounds(self):
        p = np.array(self.v); return p.min(0), p.max(0)

    def tris(self): return sum(len(f) - 2 for f in self.f)


def join(*gs):
    r = Geo()
    for g in gs:
        if isinstance(g, Geo): r += g
        else:
            for k in g: r += k
    return r


def signed_volume(g):
    """相对几何中心的有向体积；开口的壳也能大致判断朝向。"""
    p = np.array(g.v); p = p - (p.min(0) + p.max(0)) / 2; s = 0.0
    for f in g.f:
        a = p[f[0]]
        for i in range(1, len(f) - 1): s += np.dot(a, np.cross(p[f[i]], p[f[i + 1]]))
    return s / 6


# ---------------------------------------------------------------- 平面轮廓（逆时针，(u, v)）
def circle(r, n, a0=0.0, rx=None): return [((rx or r) * math.cos(a0 + TAU * i / n), r * math.sin(a0 + TAU * i / n)) for i in range(n)]


def rrect(w, h, r, k=3):
    """圆角矩形；r 可以是一个数或 [右上, 左上, 左下, 右下]。"""
    rs = [r] * 4 if isinstance(r, (int, float)) else r
    out = []
    for i, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        q = max(1e-4, rs[i]); cx, cy = sx * (w / 2 - q), sy * (h / 2 - q)
        for j in range(k + 1):
            a = math.pi / 2 * (i + j / k); out.append((cx + q * math.cos(a), cy + q * math.sin(a)))
    return out


def cham_rect(w, h, c):
    x, y = w / 2, h / 2
    return [(x, -y + c), (x, y - c), (x - c, y), (-x + c, y), (-x, y - c), (-x, -y + c), (-x + c, -y), (x - c, -y)]


def star(n, r0, r1, a0=math.pi / 2):
    return [((r0 if i % 2 == 0 else r1) * math.cos(a0 + math.pi * i / n), (r0 if i % 2 == 0 else r1) * math.sin(a0 + math.pi * i / n)) for i in range(2 * n)]


def chevron(length, half, thick, back=None):
    """指向 +u 的 V 形：尖端 (length, 0)，两翼张到 ±half，厚 thick。"""
    b = length if back is None else back
    return [(length, 0), (length - b, half), (length - b - thick, half), (length - thick * 1.15, 0), (length - b - thick, -half), (length - b, -half)]


def arrow2d(length, half, stem, neck):
    """指向 +v 的箭头：总长 length，箭头半宽 half、箭头长 neck，杆半宽 stem，尾端在 v = 0。"""
    return [(stem, 0), (stem, length - neck), (half, length - neck), (0, length), (-half, length - neck), (-stem, length - neck), (-stem, 0)]


def smooth2d(pts, k=4, closed=True):
    """Catmull-Rom 加密，把控制点连成顺滑轮廓。"""
    p = [np.array(q, float) for q in pts]; n = len(p); out = []
    for i in range(n if closed else n - 1):
        if closed: a, b, c, d = p[i - 1], p[i], p[(i + 1) % n], p[(i + 2) % n]
        else: a, b, c, d = p[max(0, i - 1)], p[i], p[i + 1], p[min(n - 1, i + 2)]
        for j in range(k):
            t = j / k
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    if not closed: out.append(tuple(p[-1]))
    return out


def curve3(pts, n):
    """过控制点的平滑空间曲线，按弧长均匀取 n + 1 个点。"""
    q = np.array(smooth2d(pts, 10, closed=False), float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    t = np.linspace(0, s[-1], n + 1)
    return np.stack([np.interp(t, s, q[:, i]) for i in range(q.shape[1])], 1)


def area2(p): return 0.5 * sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p)))
def ccw(p): return list(p) if area2(p) > 0 else list(p)[::-1]


def inset(p, d):
    """逆时针轮廓向里收 d（尖角限长）。"""
    n = len(p); out = []
    for i in range(n):
        a, b, c = np.array(p[i - 1]), np.array(p[i]), np.array(p[(i + 1) % n])
        e0, e1 = b - a, c - b
        e0 = e0 / (np.linalg.norm(e0) + 1e-12); e1 = e1 / (np.linalg.norm(e1) + 1e-12)
        n0, n1 = np.array((-e0[1], e0[0])), np.array((-e1[1], e1[0]))
        m = n0 + n1; L = np.linalg.norm(m)
        if L < 1e-6: out.append(tuple(b + n0 * d)); continue
        m /= L; out.append(tuple(b + m * min(d / max(0.25, m.dot(n0)), 2.6 * d)))
    return out


# ---------------------------------------------------------------- 基本体
def box(sx, sy, sz, b=0.02, mat='M', skip=(), rects=None, k=1.0):
    """倒角长方体，中心在原点。skip 省掉看不见的面（'-z' 等），rects 给某个面贴图块。k 只是把顶面放大缩小（台形）。"""
    h = (sx / 2, sy / 2, sz / 2); b = min(b, 0.49 * min(sx, sy, sz))
    vs, idx = [], {}
    for i in (-1, 1):
        for j in (-1, 1):
            for l in (-1, 1):
                s = (i, j, l)
                for ax in range(3):
                    p = [s[q] * (h[q] if q == ax else h[q] - b) for q in range(3)]
                    if l > 0: p[0] *= k; p[1] *= k
                    idx[(s, ax)] = len(vs); vs.append(p)
    fs, ws, uvs = [], [], []

    def put(ids, w, uv=None):
        P = [np.array(vs[q]) for q in ids]
        if np.dot(np.cross(P[1] - P[0], P[2] - P[0]), sum(P)) < 0: ids = ids[::-1]; uv = None if uv is None else uv[::-1]
        fs.append(tuple(ids)); ws.append(w); uvs.append(uv)

    for ax in range(3):
        o1, o2 = [q for q in range(3) if q != ax]
        for s in (-1, 1):
            name = ('+' if s > 0 else '-') + 'xyz'[ax]
            if name in skip: continue
            ids = []
            for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                t = [0, 0, 0]; t[ax] = s; t[o1] = a; t[o2] = c; ids.append(idx[(tuple(t), ax)])
            uv = None
            if rects and name in rects:
                u0, v0, u1, v1 = rects[name]
                lu = {'-y': (0, 1), '+y': (0, -1), '+x': (1, 1), '-x': (1, -1), '+z': (0, 1), '-z': (0, 1)}[name]
                va = 1 if ax == 2 else 2
                uv = []
                for q in ids:
                    p = vs[q]; fu = (p[lu[0]] / h[lu[0]] * lu[1] + 1) / 2; fv = (p[va] / h[va] + 1) / 2
                    uv.append((u0 + (u1 - u0) * fu, v0 + (v1 - v0) * fv))
            put(ids, 1.0, uv)
    if b > 1e-5:
        for ax in range(3):  # 平行于 ax 的四条棱
            o1, o2 = [q for q in range(3) if q != ax]
            for a in (-1, 1):
                for c in (-1, 1):
                    def cn(e, f):
                        t = [0, 0, 0]; t[ax] = e; t[o1] = a; t[o2] = c; return idx[(tuple(t), f)]
                    put([cn(-1, o1), cn(1, o1), cn(1, o2), cn(-1, o2)], 0.0)
        for i in (-1, 1):
            for j in (-1, 1):
                for l in (-1, 1): put([idx[((i, j, l), 0)], idx[((i, j, l), 1)], idx[((i, j, l), 2)]], 0.0)
    return Geo().add(vs, fs, mat, uvs, lim=60, w=ws)


def _rect_uv(pts, rect, bb, flipu=False):
    u0, v0, u1, v1 = rect; x0, y0, x1, y1 = bb
    out = []
    for p in pts:
        a = (p[0] - x0) / (x1 - x0); c = (p[1] - y0) / (y1 - y0)
        if flipu: a = 1 - a
        out.append((u0 + (u1 - u0) * a, v0 + (v1 - v0) * c))
    return out


def fill(polys):
    """带洞多边形三角化：[外圈, 洞...] -> 三角形下标（逆时针）。"""
    flat = [q for p in polys for q in p]
    tr = tessellate_polygon([[Vector((q[0], q[1], 0)) for q in p] for p in polys])
    out = []
    for t in tr:
        a, b, c = (np.array(flat[k][:2]) for k in t)
        s = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(s) < 1e-12: continue
        out.append(tuple(t) if s > 0 else tuple(t)[::-1])
    return out


def plate(outline, depth, b=0.01, mat='M', side=None, back=None, rect=None, brect=None, bb=None, holes=(), lim=50, open_back=False, bf=None):
    """平板：轮廓在 (u, v)，厚 depth 沿 w，正面朝 +w，前后棱倒角 b。rect 是正面贴图块，brect 是背面的。"""
    side = side or mat; back = back or side; P = ccw(outline)
    xs, ys = [q[0] for q in P], [q[1] for q in P]
    bb = bb or (min(xs), min(ys), max(xs), max(ys))
    g = Geo(); w1 = depth / 2; bf = 0.0 if open_back else b if bf is None else bf
    loops = [P] + [ccw(h)[::-1] for h in holes]
    vs, faces, mats, ws, uvs = [], [], [], [], []
    front_ids, back_ids, front2, back2 = [], [], [], []
    for L in loops:
        n = len(L); o = len(vs)
        In = inset(L, b) if b > 0 else L
        Ib = inset(L, bf) if bf > 0 else L
        vs += [(q[0], q[1], w1) for q in In]
        if b > 0: vs += [(q[0], q[1], w1 - b) for q in L]
        o1 = o + n if b > 0 else o
        o2 = len(vs); vs += [(q[0], q[1], -w1 + bf) for q in L]
        o3 = o2
        if bf > 0 and not open_back: o3 = len(vs); vs += [(q[0], q[1], -w1) for q in Ib]
        for i in range(n):
            j = (i + 1) % n
            if b > 0: faces.append((o + j, o + i, o1 + i, o1 + j)); mats.append(side); ws.append(0.0); uvs.append(None)
            faces.append((o1 + j, o1 + i, o2 + i, o2 + j)); mats.append(side); ws.append(1.0); uvs.append(None)
            if o3 != o2: faces.append((o2 + j, o2 + i, o3 + i, o3 + j)); mats.append(side); ws.append(0.0); uvs.append(None)
        front_ids += list(range(o, o + n)); back_ids += list(range(o3, o3 + n)); front2.append(In); back2.append(Ib)
    big = 1e3
    for t in fill(front2):
        ids = tuple(front_ids[k] for k in t); faces.append(ids); mats.append(mat); ws.append(big)
        uvs.append(_rect_uv([vs[k] for k in ids], rect, bb) if rect else None)
    if not open_back:
        for t in fill(back2):
            ids = tuple(back_ids[k] for k in t)[::-1]; faces.append(ids); mats.append(back); ws.append(big)
            uvs.append(_rect_uv([vs[k] for k in ids], brect, bb, True) if brect else None)
    return g.add(vs, faces, mats, uvs, lim=lim, w=ws)


def loft(rings, mat='M', cap0=True, cap1=True, loop=False, lim=50, uv=None, orient=True, wrap=True):
    """一串同点数的截面连成面；截面可以是单个点（收尖）。uv(i, j, e) 给出第 i 圈第 j 点的 UV，e = 1 表示它是这一格的末端。wrap=False 时截面是开口折线。"""
    vs, st = [], []
    for r in rings:
        st.append(len(vs)); vs += [tuple(p) for p in r]
    n = max(len(r) for r in rings); fs, uvs = [], []; m = len(rings)

    def U(i, j, js): return None if uv is None else [uv(i2, j2, j2 - j) for i2, j2 in js]
    for i in range(m if loop else m - 1):
        a, c = i, (i + 1) % m; na, nc = len(rings[a]), len(rings[c])
        for j in range(n if wrap else n - 1):
            k = (j + 1) % n
            if na == 1 and nc == 1: continue
            if na == 1: fs.append((st[a], st[c] + k, st[c] + j)); uvs.append(U(i, j, [(i, j), (i + 1, j + 1), (i + 1, j)]))
            elif nc == 1: fs.append((st[a] + j, st[a] + k, st[c])); uvs.append(U(i, j, [(i, j), (i, j + 1), (i + 1, j)]))
            else: fs.append((st[a] + j, st[a] + k, st[c] + k, st[c] + j)); uvs.append(U(i, j, [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]))
    ws = [1.0] * len(fs)
    if not loop and wrap:
        if cap0 and len(rings[0]) > 2: fs.append(tuple(range(st[0], st[0] + n))[::-1]); uvs.append(None); ws.append(20.0)
        if cap1 and len(rings[-1]) > 2: fs.append(tuple(range(st[-1], st[-1] + n))); uvs.append(None); ws.append(20.0)
    g = Geo().add(vs, fs, mat, uvs, lim=lim, w=ws)
    return g.orient() if orient else g


def lathe(profile, n=16, mat='M', sx=1.0, sy=1.0, pw=2.0, lim=50, cap0=True, cap1=True, a0=0.0, a1=TAU, orient=True, uv=None, off=None):
    """绕 Z 旋转体。profile = [(r, z), ...]，从底往上（要做内壁就继续往里往下）；r = 0 收成一点。pw 大于 2 时截面变方。"""
    full = abs(a1 - a0 - TAU) < 1e-6; rings = []
    for r, z in profile:
        if r <= 1e-6: rings.append([(0, 0, z)]); continue
        rg = []
        for j in range(n if full else n + 1):
            a = a0 + (a1 - a0) * j / n; c, s = math.cos(a), math.sin(a)
            if pw != 2.0: c, s = math.copysign(abs(c) ** (2 / pw), c), math.copysign(abs(s) ** (2 / pw), s)
            rg.append((r * sx * c, r * sy * s + (off(z) if off else 0.0), z))
        rings.append(rg)
    return loft(rings, mat, cap0, cap1, lim=lim, orient=orient, uv=uv, wrap=full)


def ellipsoid(rx, ry, rz, n=14, m=8, mat='M', lim=80, z0=-1.0, z1=1.0, pw=2.0):
    prof = []
    for i in range(m + 1):
        t = math.asin(z0) + (math.asin(z1) - math.asin(z0)) * i / m
        prof.append((max(0.0, math.cos(t)) if abs(math.cos(t)) > 1e-6 else 0.0, math.sin(t)))
    return lathe([(r, z * rz) for r, z in prof], n, mat, rx, ry, pw=pw, lim=lim)


def frames(path, up=None):
    """沿路径平行移动的标架：返回每点的 (切线, 法线, 副法线)。"""
    p = np.array(path, float); n = len(p); t = np.zeros_like(p)
    t[1:-1] = p[2:] - p[:-2]; t[0] = p[1] - p[0]; t[-1] = p[-1] - p[-2]
    t /= np.linalg.norm(t, axis=1)[:, None]
    u = np.array(up if up is not None else ((0, 0, 1) if abs(t[0][2]) < 0.9 else (0, 1, 0)), float)
    a = u - t[0] * u.dot(t[0]); a /= np.linalg.norm(a); out = [(t[0], a, np.cross(t[0], a))]
    for i in range(1, n):
        a = out[-1][1]; a = a - t[i] * a.dot(t[i]); a /= np.linalg.norm(a); out.append((t[i], a, np.cross(t[i], a)))
    return out


def tube(path, r, n=8, mat='M', cap='round', flat=1.0, up=None, lim=70, uv=None, a0=0.0, caps=(True, True)):
    """沿路径的管子；r 可逐点变化，flat 压扁副法线方向；cap: round / flat / None。"""
    p = np.array(path, float); fr = frames(p, up)
    rs = [r] * len(p) if isinstance(r, (int, float)) else list(r); rings = []

    def ring(c, f, q): return [tuple(c + q * (math.cos(a0 + TAU * j / n) * f[1] + flat * math.sin(a0 + TAU * j / n) * f[2])) for j in range(n)]
    if cap == 'round' and caps[0]:
        rings += [[tuple(p[0] - fr[0][0] * rs[0] * 0.92)], ring(p[0] - fr[0][0] * rs[0] * 0.6, fr[0], rs[0] * 0.72)]
    for c, f, q in zip(p, fr, rs): rings.append(ring(c, f, q) if q > 1e-6 else [tuple(c)])
    if cap == 'round' and caps[1]:
        rings += [ring(p[-1] + fr[-1][0] * rs[-1] * 0.6, fr[-1], rs[-1] * 0.72), [tuple(p[-1] + fr[-1][0] * rs[-1] * 0.92)]]
    c0 = cap == 'flat' and caps[0]; c1 = cap == 'flat' and caps[1]
    return loft(rings, mat, c0, c1, lim=lim, uv=uv, orient=False)


def sweep(path, prof, mat='M', up=None, scale=None, caps=True, loop=False, lim=40, fr=None):
    """把截面 prof = [(法线方向, 副法线方向), ...] 沿路径扫出实体；scale 逐点缩放。"""
    p = np.array(path, float); prof = ccw(prof)
    if loop:
        fr = fr or frames(np.vstack([p, p[:1]]), up)[:-1]
    fr = fr or frames(p, up); s = scale or [1.0] * len(p)
    rings = [[tuple(c + k * (a * f[1] + b * f[2])) for a, b in prof] for c, f, k in zip(p, fr, s)]
    return loft(rings, mat, caps, caps, loop=loop, lim=lim, orient=False)


def arc(R, prof, a0=0.0, a1=360.0, n=32, mat='M', lim=40, rz=None):
    """绕 Z 的圆环段：prof = [(离环线的径向, 高), ...]，角度用度。"""
    full = abs(a1 - a0 - 360) < 1e-6; rings = []; prof = ccw(prof)[::-1]
    for i in range(n if full else n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n); c, s = math.cos(a), math.sin(a)
        rings.append([((R + q) * c, (R + q) * s, z) for q, z in prof])
    return loft(rings, mat, not full, not full, loop=full, lim=lim, orient=False)


def rec(w, h):
    """不倒角的矩形截面，省面的地方用。"""
    return [(w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2), (-w / 2, -h / 2)]


def bev(w, h, b):
    """带倒角的矩形截面，给 arc / sweep 用。"""
    x, y = w / 2, h / 2
    return [(x, -y + b), (x, y - b), (x - b, y), (-x + b, y), (-x, y - b), (-x, -y + b), (-x + b, -y), (x - b, -y)]


def strip(rows, mat='M', thick=0.012, tile=1.0, back=None, v=(0.0, 1.0), g=None, b=0.5, one=False, u0=0.0, edge=None, rect=None, brect=None):
    """纸带：rows 是沿长度的一串横截线（每条线从下沿到上沿若干点），正面法线 = 横线方向 × 前进方向的反向之一，
    由 rows 的走向决定。两面都有面（one=True 时背面省掉，只留边）。UV 沿长度每 tile 米重复一次。"""
    R = np.array(rows, float); n, m = R.shape[:2]
    du = np.gradient(R, axis=0); dv = np.gradient(R, axis=1) if m > 1 else None
    N = np.cross(du, dv); N /= (np.linalg.norm(N, axis=2)[:, :, None] + 1e-12)
    F, K = R + N * thick / 2, R - N * thick / 2
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(R[:, m // 2], axis=0), axis=1))]) / tile + u0
    if rect is not None:
        s = (s - s[0]) / (s[-1] - s[0]); us = rect[0] + (rect[2] - rect[0]) * s; vv = np.linspace(rect[1], rect[3], m)
    else: us = s; vv = np.linspace(v[0], v[1], m)
    if brect is not None: ub = brect[2] + (brect[0] - brect[2]) * np.linspace(0, 1, n); vb = np.linspace(brect[1], brect[3], m)
    vs = [tuple(p) for r in F for p in r] + [tuple(p) for r in K for p in r]; o = n * m
    fs, mats, uvs, ws = [], [], [], []; back = back or mat; edge = edge or mat

    def put(ids, mt, w, uv=None): fs.append(ids); mats.append(mt); uvs.append(uv); ws.append(w)
    for i in range(n - 1):
        for j in range(m - 1):
            a, c, d, e = i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1
            U = [(us[i], vv[j]), (us[i + 1], vv[j]), (us[i + 1], vv[j + 1]), (us[i], vv[j + 1])]
            put((a, c, d, e), mat, 1.0, U)
            if brect is not None: U = [(ub[i], vb[j]), (ub[i + 1], vb[j]), (ub[i + 1], vb[j + 1]), (ub[i], vb[j + 1])]
            if not one: put((o + e, o + d, o + c, o + a), back, 1.0, [U[3], U[2], U[1], U[0]] if back == mat or brect is not None else None)
        a, c = i * m, (i + 1) * m; ev = vv[0] + (vv[-1] - vv[0]) * 0.02
        put((o + a, o + c, c, a), edge, 0.02, [(us[i], ev), (us[i + 1], ev), (us[i + 1], ev), (us[i], ev)] if edge == mat else None)
        a, c = i * m + m - 1, (i + 1) * m + m - 1
        put((a, c, o + c, o + a), edge, 0.02, [(us[i], ev), (us[i + 1], ev), (us[i + 1], ev), (us[i], ev)] if edge == mat else None)
    for i, fl in ((0, False), (n - 1, True)):
        for j in range(m - 1):
            q = (i * m + j, i * m + j + 1, o + i * m + j + 1, o + i * m + j)
            put(q[::-1] if fl else q, edge, 0.02, [(us[i], vv[0])] * 4 if edge == mat else None)
    gg = 0.0
    if g is not None: gg = [float(g(k / (n - 1))) for k in range(n) for _ in range(m)] * 2
    return Geo().add(vs, fs, mats, uvs, lim=35, w=ws, b=b, g=gg)


def ribbon(path, width, side, mat='M', thick=0.012, tile=1.0, m=2, **kw):
    """沿 path 的平纸带；side 是每点的横向单位向量（或一个常量）。"""
    p = np.array(path, float); s = np.array(side, float)
    if s.ndim == 1: s = np.repeat(s[None], len(p), 0)
    s = s / np.linalg.norm(s, axis=1)[:, None]
    w = np.full(len(p), width) if isinstance(width, (int, float)) else np.array(width, float)
    ts = np.linspace(-0.5, 0.5, m)
    return strip([[p[i] + s[i] * w[i] * t for t in ts] for i in range(len(p))], mat, thick, tile, **kw)


def patch(outline, surf, mat='M', rect=None, k=3, lift=0.005, edge=0.0, lim=60, bb=None):
    """贴在曲面上的一块皮：outline 是 (u, v) 轮廓，surf(u, v) 返回 (点, 外法线)；从中心往外 k 圈，外沿收进表面。"""
    P = ccw(outline); n = len(P); cx, cy = np.mean([q[0] for q in P]), np.mean([q[1] for q in P])
    xs, ys = [q[0] for q in P], [q[1] for q in P]; bb = bb or (min(xs), min(ys), max(xs), max(ys))
    vs, uv2 = [], []

    def put(u, v, h):
        p, nn = surf(u, v); vs.append(tuple(np.array(p) + np.array(nn) * h)); uv2.append((u, v))
    put(cx, cy, lift)
    for i in range(1, k + 1):
        f = i / k
        for q in P: put(cx + (q[0] - cx) * f, cy + (q[1] - cy) * f, lift)
    for q in P: put(cx + (q[0] - cx) * 1.0, cy + (q[1] - cy) * 1.0, -max(0.004, lift))
    fs = [(0, 1 + j, 1 + (j + 1) % n) for j in range(n)]
    for i in range(k):
        a, c = 1 + i * n, 1 + (i + 1) * n
        for j in range(n): fs.append((a + j, c + j, c + (j + 1) % n, a + (j + 1) % n))
    ws = [1.0] * (len(fs) - n) + [0.0] * n
    uvs = [_rect_uv([uv2[q] for q in f], rect, bb) for f in fs] if rect else None
    return Geo().add(vs, fs, mat, uvs, lim=lim, w=ws)


def cone_tooth(r, h, bend=0.0, n=5, mat='M', flat=1.0):
    """一颗牙：底半径 r，高 h，尖端往 -Y 弯 bend。"""
    rings = [[(r * math.cos(TAU * j / n + 0.3), flat * r * math.sin(TAU * j / n + 0.3), 0) for j in range(n)],
             [(0.62 * r * math.cos(TAU * j / n + 0.3), 0.62 * flat * r * math.sin(TAU * j / n + 0.3) - bend * 0.3, h * 0.5) for j in range(n)],
             [(0, -bend, h)]]
    return loft(rings, mat, cap0=False, lim=75)


def glove(mat, cuff, curl=(12, 12, 12), splay=12.0, thumb=(38, 20), n=8, fingers=3, seg=3, cuffmat2=None, L=(0.44, 0.5, 0.42), palm_n=10, cuff_on=True):
    """卡通手套：手腕在原点，手指朝 +Z，手心朝 -Y，拇指在 +X；总长约 1，用时缩放。curl 是每根手指往手心弯的总角度。"""
    g = Geo()
    prof = [(0.0, 0.17, 0.13), (0.10, 0.245, 0.165), (0.28, 0.31, 0.18), (0.44, 0.315, 0.165), (0.54, 0.27, 0.125)]
    g += loft([[(rx * math.cos(TAU * j / palm_n), ry * math.sin(TAU * j / palm_n), z) for j in range(palm_n)] for z, rx, ry in prof] + [[(0, 0, 0.60)]], mat, lim=80)
    xs = {3: (0.2, 0.0, -0.2), 4: (0.23, 0.08, -0.08, -0.22), 5: (0.25, 0.125, 0.0, -0.125, -0.24)}[fingers]
    rad = {3: 0.108, 4: 0.085, 5: 0.074}[fingers]
    for i, x in enumerate(xs):
        c = curl[i % len(curl)] if not isinstance(curl, (int, float)) else curl
        sp = splay * (x / 0.2); p = np.array((x, 0.0, 0.47)); pts = [p]
        le = L[i % len(L)]; steps = seg
        for k in range(steps):
            a = math.radians(c * (k + 0.6) / steps); s = math.radians(sp)
            d = np.array((math.sin(s) * math.cos(a), -math.sin(a), math.cos(s) * math.cos(a)))
            p = p + d * le / steps; pts.append(p)
        g += tube(pts, [rad * 1.02] + [rad] * (steps - 1) + [rad * 0.88], n, mat, lim=80, caps=(False, True))
    a, c = thumb; p = np.array((0.2, -0.02, 0.16)); pts = [p]
    for k in range(2):
        s = math.radians(a - 14 * k); d = np.array((math.sin(s), -math.sin(math.radians(c)) * (0.7 + 0.6 * k), math.cos(s))); d /= np.linalg.norm(d)
        p = p + d * 0.2; pts.append(p)
    g += tube(pts, [rad * 1.12, rad * 1.08, rad * 0.92], n, mat, lim=80, caps=(False, True))
    if cuff_on:
        g += lathe([(0.14, -0.13), (0.262, -0.12), (0.275, 0.02), (0.16, 0.05)], palm_n, cuff, 1, 0.85, lim=50, cap1=False)
        if cuffmat2: g += lathe([(0.262, -0.085), (0.288, -0.070), (0.288, -0.030), (0.266, -0.015)], palm_n, cuffmat2, 1, 0.85, lim=50, cap0=False, cap1=False)
    return g


def gem(r, h, n=6, waist=0.25, mats=('A', 'B', 'C'), top=0.35):
    """切面晶体：上下各收成小台面，刻面按 mats 轮流用色（发光材质没有明暗，靠换色分面）。"""
    vs = [(0, 0, h)]; fs, ms = [], []
    a = [[(r * math.cos(TAU * (j + 0.5 * k) / n), r * math.sin(TAU * (j + 0.5 * k) / n), z) for j in range(n)] for k, z in ((0, waist * h), (1, -waist * h))]
    vs += a[0] + a[1] + [(0, 0, -h)]
    for j in range(n):
        q = (j + 1) % n
        for f, c in (((0, 1 + j, 1 + q), j % 2), ((1 + j, 1 + n + j, 1 + q), 2), ((1 + q, 1 + n + j, 1 + n + q), (j + 1) % 2), ((1 + 2 * n, 1 + n + q, 1 + n + j), j % 2)):
            fs.append(f); ms.append(mats[c])
    return Geo().add(vs, fs, ms, lim=0).orient()


def core(s=1.0, pre='M_Core'):
    """头目共用的弱点：品红切面晶体（A_core）和一圈带四个内指箭头的白环（A_CoreRing），一眼看出往哪儿打。都朝 -Y。"""
    g = gem(0.34, 0.52, 6, 0.22, (pre + 'A', pre + 'B', pre + 'C')).at(SC(s))
    ring = arc(0.62, bev(0.10, 0.12, 0.025), 0, 360, 28, pre + 'Ring').at(RX(90))
    for i in range(4):
        ring += plate(chevron(0.17, 0.13, 0.07, 0.12), 0.09, 0.015, pre + 'A', side=pre + 'A').at(RY(45 + 90 * i), T(0.0, 0, 0), FRONT, T(-0.60, 0, 0.0))
    return g, ring.at(SC(s))


# ---------------------------------------------------------------- 小零件
def disc(r, n, mat, rect=None, z=0.0, dome=0.0, sx=1.0, a0=0.0):
    """朝 +w 的圆片，dome 是中心鼓起的高度。"""
    P = [(sx * r * math.cos(a0 + TAU * j / n), r * math.sin(a0 + TAU * j / n)) for j in range(n)]
    vs = [(0, 0, z + dome)] + [(p[0], p[1], z) for p in P]; fs = [(0, 1 + j, 1 + (j + 1) % n) for j in range(n)]
    uv = [_rect_uv([vs[q] for q in f], rect, (-sx * r, -r, sx * r, r)) for f in fs] if rect else None
    return Geo().add(vs, fs, mat, uv, lim=75)


def button(r, h, n, mat, b=None, top=None, rect=None, dome=0.0, sx=1.0):
    """圆扣：底在 w = 0，高 h，上沿倒角 b；顶面可换材质或贴图。"""
    b = min(h * 0.6, r * 0.3) if b is None else b
    g = lathe([(r, 0), (r, h - b), (r - b, h)] if b > 0 else [(r, 0), (r, h)], n, mat, sx, 1.0, cap0=False, cap1=False, orient=False)
    return g + disc(r - b, n, top or mat, rect, h, dome, (sx * r - b) / (r - b) if sx != 1 else 1.0)


def eye(r, h, white, iris, pupil, shine='#FFFFFF', n=14, ri=0.58, rp=0.3, at=(0.0, 0.0), sx=1.0):
    """朝 +w 的卡通眼：白眼球鼓片、虹膜、瞳孔、高光，层层叠高。"""
    a, b = at; g = lathe([(r, 0), (r * 0.86, h * 0.55), (r * 0.5, h * 0.9), (0, h)], n, white, sx, 1, lim=80, cap0=False)
    if iris: g += button(r * ri, h * 0.4, n, iris, 0).at(T(a, b, h * 0.75))
    g += button(r * rp, h * 0.3, max(8, n - 4), pupil, 0).at(T(a, b, h * 1.1))
    if shine: g += disc(r * 0.13, 6, shine, None, h * 1.45, 0.0).at(T(a + r * 0.17, b + r * 0.17, 0))
    return g


def link(a, b, r, n=6, mat='M', cap=None): return tube([a, b], r, n, mat, cap)


def quad(w, h, mat, rect=None, z=0.0):
    """朝 +w 的一张贴图片。"""
    u0, v0, u1, v1 = rect or (0, 0, 1, 1); x, y = w / 2, h / 2
    return Geo().add([(-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)], [(0, 1, 2, 3)], mat, [[(u0, v0), (u1, v0), (u1, v1), (u0, v1)]] if rect else None)


def rc(w, h): return [(w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2), (-w / 2, -h / 2)]


def ring_at(path, t, r, w, n, mat, bulge=1.12, sx=1.0, inner=0.62):
    """箍在路径 t 处的一圈环；两头收到 inner，看不见环里面。"""
    p = np.array(path, float); i = min(len(p) - 2, max(0, int(t * (len(p) - 1)))); f = t * (len(p) - 1) - i; c = p[i] + (p[i + 1] - p[i]) * f
    return lathe([(r * inner, -w / 2), (r, -w / 2), (r * bulge, -w / 4), (r * bulge, w / 4), (r, w / 2), (r * inner, w / 2)], n, mat, sx, 1.0, cap0=False, cap1=False, orient=False).at(aim(p[i + 1] - p[i], at=c))


def spike(base, tip, r, n=5, mat='M', mid=None):
    """从 base 到 tip 的尖刺，mid 是弯曲的控制点。"""
    a, b = np.array(base, float), np.array(tip, float); c = (a + b) / 2 if mid is None else np.array(mid, float)
    q = [a, a * 0.36 + c * 0.48 + b * 0.16, a * 0.09 + c * 0.42 + b * 0.49, b]; return tube(q, [r, r * 0.80, r * 0.45, 0.0], n, mat, 'flat', caps=(True, False))


def socket(r, out, bowl, glow, n=26, d=0.16, back=0.0):
    """弱点的座子：外面一圈厚圆框，里面一只深色的碗，框上一圈光。朝 +w，w = 0 是框的根；back 是往后接到身体里的筒长。"""
    g = lathe([(r * 1.24, -0.06), (r * 1.26, d * 0.45), (r * 1.19, d * 0.95), (r * 1.05, d), (r * 0.99, d * 0.62)], n, out, cap0=False, cap1=False, orient=False)
    g += lathe([(r * 0.99, d * 0.62), (r * 0.90, 0.0), (r * 0.55, -0.06), (0, -0.075)], n, bowl, cap0=False, cap1=False, orient=False)
    if back: g += lathe([(r * 0.86, -0.06 - back), (r * 1.10, -0.06 - back * 0.55), (r * 1.24, -0.06)], n, out, cap0=False, cap1=False, orient=False)
    return g + lathe([(r * 1.165, d * 0.96), (r * 1.155, d * 0.96 + 0.018), (r * 1.095, d + 0.018), (r * 1.085, d - 0.002)], n, glow, cap0=False, cap1=False, orient=False)


def mask(w, h, dep, n, mat, side, rect, back=None, brect=None, F=(1.0, 0.94, 0.76, 0.45)):
    """鸭蛋形面具，朝 +w，贴图按正面投影。返回 (几何, 表面函数 S(x, y) -> 点)。"""
    def o(f): return [(f * w / 2 * math.cos(TAU * j / n) * (1 + 0.10 * math.sin(TAU * j / n)), f * h / 2 * math.sin(TAU * j / n)) for j in range(n)]
    bb = (-w / 2, -h / 2, w / 2, h / 2); dz = lambda f: dep * math.sqrt(max(0.0, 1 - f * f)); vs, fs, ms, uv, ws = [], [], [], [], []
    vs += [(x, y, -0.035) for x, y in o(0.97)]
    for f in F: vs += [(x, y, dz(f)) for x, y in o(f)]
    vs.append((0, 0, dep)); k = len(F); c = len(vs) - 1
    for i in range(k):
        for j in range(n):
            q = (i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j); fs.append(q); ms.append(side if i == 0 else mat); uv.append(None if i == 0 else _rect_uv([vs[t] for t in q], rect, bb)); ws.append(1.0)
    for j in range(n): q = (k * n + j, k * n + (j + 1) % n, c); fs.append(q); ms.append(mat); uv.append(_rect_uv([vs[t] for t in q], rect, bb)); ws.append(1.0)
    q = tuple(range(n))[::-1]; fs.append(q); ms.append(back or side); uv.append(_rect_uv([vs[t] for t in q], brect, bb, True) if brect else None); ws.append(20.0)
    S = lambda x, y, up=0.0: np.array((x, y, dz(min(1.0, math.hypot(x / (w / 2) / (1 + 0.2 * y / h), y / (h / 2)))) + up))
    return Geo().add(vs, fs, ms, uv, lim=60, w=ws), S


def screen(w, h, r, dome, mat, rect):
    """微鼓的显像管屏幕。"""
    P = ccw(rrect(w, h, r, 2)); n = len(P); vs = [(x, y, 0) for x, y in P] + [(x * 0.62, y * 0.62, dome * 0.72) for x, y in P] + [(0, 0, dome)]
    fs = [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)] + [(n + j, n + (j + 1) % n, 2 * n) for j in range(n)]
    return Geo().add(vs, fs, mat, [_rect_uv([vs[q] for q in f], rect, (-w / 2, -h / 2, w / 2, h / 2)) for f in fs], lim=80)


def crate(s, b, mat, edge, rects):
    """六面各贴一张图的方块，棱是 edge 材质。rects 依次是前、后、右、左、上、下。"""
    g = box(s, s, s, b, mat, rects=dict(zip(('-y', '+y', '+x', '-x', '+z', '-z'), rects)))
    for i, w in enumerate(g.w):
        if w == 0.0: g.m[i] = edge
    return g


def resolve(g, printmat, atlas):
    """把写成 '#RRGGBB' 的面换成图集色卡。"""
    for i, m in enumerate(g.m):
        if m[0] == '#': g.m[i] = printmat; g.uv[i] = (atlas.swatch(m),) * len(g.f[i])
    return g
