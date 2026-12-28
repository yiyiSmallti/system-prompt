"""几何工具库：把几何按「零件」收集起来，最后按 48 米切块、按材质合并成网格。

全部使用 Blender 坐标：x 东、y 北、z 上，1 单位 = 1 米；角度用度，绕 z 逆时针为正。
单个物件在自己的局部坐标里建，正面朝 -y。
"""
import math
from contextlib import contextmanager

import numpy as np

CHUNK = 48.0
CHUNK_ORG = -240.0
MIN_BEV = 0.0095     # 不到 1 厘米的倒角看不出来，直接做成硬边，省面


def mat_t(x, y, z):
    m = np.eye(4)
    m[:3, 3] = (x, y, z)
    return m


def mat_r(axis, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    if abs(c) < 1e-12:
        c = 0.0
    if abs(s) < 1e-12:
        s = 0.0
    m = np.eye(4)
    i, j = {'x': (1, 2), 'y': (2, 0), 'z': (0, 1)}[axis]
    m[i, i], m[i, j], m[j, i], m[j, j] = c, -s, s, c
    return m


class Fr:
    """道路坐标系：u 沿路，v 指向行进方向左侧。"""

    def __init__(self, ox, oy, deg):
        self.ox, self.oy, self.deg = ox, oy, deg
        a = math.radians(deg)
        self.c, self.s = round(math.cos(a), 12), round(math.sin(a), 12)

    def p(self, u, v, z=0.0):
        return (self.ox + u * self.c - v * self.s, self.oy + u * self.s + v * self.c, z)

    def d(self, du, dv):
        return (du * self.c - dv * self.s, du * self.s + dv * self.c)

    def yaw(self, du, dv):
        """局部方向 (du,dv) 对应的 Unity 朝向（0 北，90 东）。"""
        x, y = self.d(du, dv)
        return round(math.degrees(math.atan2(x, y)) % 360.0, 3)


def rot_of_yaw(yaw):
    """Unity 朝向 → 让局部 -y 正面朝向它的 Blender 转角。"""
    return 180.0 - yaw


# ---------------------------------------------------------------- 轮廓
def rrect(w, h, r, n=3, cx=0.0, cz=0.0):
    """圆角矩形（逆时针，从正面看）。"""
    r = min(r, w / 2 - 1e-4, h / 2 - 1e-4)
    if r <= 1e-4:
        return [(cx - w / 2, cz - h / 2), (cx + w / 2, cz - h / 2), (cx + w / 2, cz + h / 2), (cx - w / 2, cz + h / 2)]
    out = []
    for qx, qz, a0 in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)):
        for i in range(n + 1):
            a = math.radians(a0 + 90.0 * i / n)
            out.append((cx + qx * (w / 2 - r) + r * math.cos(a), cz + qz * (h / 2 - r) + r * math.sin(a)))
    return out


def ngon(r, n, cx=0.0, cz=0.0, start=90.0):
    return [(cx + r * math.cos(math.radians(start + 360.0 * i / n)), cz + r * math.sin(math.radians(start + 360.0 * i / n))) for i in range(n)]


def rtri(size, r=0.05, n=3, cz=0.0):
    """圆角正三角形，尖朝上，size 是边长。"""
    h = size * math.sqrt(3) / 2
    pts = [(-size / 2, -h / 3), (size / 2, -h / 3), (0, 2 * h / 3)]
    out = []
    for i in range(3):
        p, a, b = np.array(pts[i]), np.array(pts[i - 1]), np.array(pts[(i + 1) % 3])
        da, db = (a - p) / np.linalg.norm(a - p), (b - p) / np.linalg.norm(b - p)
        t = r / math.tan(math.radians(30))
        bis = (da + db) / np.linalg.norm(da + db)
        cen = p + bis * r / math.sin(math.radians(30))
        p0, p1 = p + da * t, p + db * t
        a0, a1 = math.atan2(*(p0 - cen)[::-1]), math.atan2(*(p1 - cen)[::-1])
        while a1 < a0:
            a1 += 2 * math.pi
        for k in range(n + 1):
            a_ = a0 + (a1 - a0) * k / n
            out.append((cen[0] + r * math.cos(a_), cen[1] + r * math.sin(a_) + cz))
    return out


def ccw(poly):
    """轮廓统一成逆时针。"""
    P = np.array(poly, float)
    q = np.roll(P, -1, 0)
    return P if (P[:, 0] * q[:, 1] - q[:, 0] * P[:, 1]).sum() > 0 else P[::-1].copy()


PETAL = [(0, 0.03), (0.13, 0.17), (0.27, 0.40), (0.335, 0.62), (0.30, 0.83), (0.17, 1.0), (0.0, 0.86),
         (-0.17, 1.0), (-0.30, 0.83), (-0.335, 0.62), (-0.27, 0.40), (-0.13, 0.17)]


def petal(k, r, rot=0.0):
    a = math.radians(72 * k + rot)
    c, s = math.cos(a), math.sin(a)
    return [(r * (x * c - y * s), r * (x * s + y * c)) for x, y in PETAL]


def triangulate(loops, union=False):
    """任意轮廓（多块、带洞、可凹）→ 三角面。约束三角化后按奇偶规则留下内部的面；union 时各轮廓取并集。"""
    from mathutils import Vector
    from mathutils.geometry import delaunay_2d_cdt
    o = np.mean([p for lp in loops for p in lp], axis=0)      # 先挪到原点附近，坐标大时精度不够
    pts, edges = [], []
    for lp in loops:
        i = len(pts)
        pts += [Vector((p[0] - o[0], p[1] - o[1])) for p in lp]
        edges += [(i + k, i + (k + 1) % len(lp)) for k in range(len(lp))]
    V, _, T, *_ = delaunay_2d_cdt(pts, edges, [], 0, 1e-6)
    S = np.array([[*pts[a], *pts[b]] for a, b in edges])
    own = np.concatenate([np.full(len(lp), i) for i, lp in enumerate(loops)])
    F = []
    for t in T:
        a, b, c = (V[i] for i in t)
        ar = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(ar) < 1e-8:
            continue
        x, y = (a[0] + b[0] + c[0]) / 3, (a[1] + b[1] + c[1]) / 3
        m = (S[:, 1] > y) != (S[:, 3] > y)
        q = S[m]
        hit = q[:, 0] + (y - q[:, 1]) / (q[:, 3] - q[:, 1]) * (q[:, 2] - q[:, 0]) > x
        if (np.bincount(own[m][hit], minlength=1) % 2).any() if union else hit.sum() % 2:
            F.append(tuple(t) if ar > 0 else tuple(t[::-1]))
    return [(v[0] + o[0], v[1] + o[1]) for v in V], F


# ---------------------------------------------------------------- 收集器
class Kit:
    def __init__(self, atlas):
        self.parts = []
        self.M = np.eye(4)
        self.atlas = atlas
        self.tag = None
        self.grp = None
        self.base = None
        self.b = 0.5
        self._gid = 0

    # ---- 变换
    @contextmanager
    def at(self, x=0.0, y=0.0, z=0.0, rot=0.0, rx=0.0, ry=0.0, s=1.0):
        old = self.M
        m = old @ mat_t(x, y, z)
        if rot:
            m = m @ mat_r('z', rot)
        if ry:
            m = m @ mat_r('y', ry)
        if rx:
            m = m @ mat_r('x', rx)
        if s != 1.0:
            m = m @ np.diag([s, s, s, 1.0])
        self.M = m
        try:
            yield self
        finally:
            self.M = old

    @contextmanager
    def item(self, x=0.0, y=0.0, z=0.0, rot=0.0, tag=None, b=None):
        """一件独立物件：整件归同一个切块，接地暗角从它的底面算起。"""
        with self.at(x, y, z, rot):
            old = (self.tag, self.grp, self.base, self.b)
            self._gid += 1
            self.grp = self._gid
            self.tag = tag if tag is not None else old[0]
            self.base = float(self.M[2, 3])
            if b is not None:
                self.b = b
            try:
                yield self
            finally:
                self.tag, self.grp, self.base, self.b = old

    @contextmanager
    def frame(self, fr):
        with self.at(fr.ox, fr.oy, 0.0, fr.deg):
            yield self

    # ---- 写入
    def add(self, V, F, UV, mat='M_props', R=None, G=None, th=40.0, ao=True, B=None):
        V = np.asarray(V, float).reshape(-1, 3)
        F = np.asarray(F, int).reshape(-1, 3)
        UV = np.asarray(UV, float).reshape(-1, 3, 2)
        if len(F) == 0:
            return
        W = V @ self.M[:3, :3].T + self.M[:3, 3]
        C = np.ones((len(F), 3, 3))
        C[:, :, 1] = 0.0
        C[:, :, 2] = self.b if B is None else B
        if R is not None:
            R = np.asarray(R, float)
            C[:, :, 0] = R[F] if R.ndim == 1 else R
        if G is not None:
            G = np.asarray(G, float)
            C[:, :, 1] = G[F] if G.ndim == 1 else G
        if np.linalg.det(self.M[:3, :3]) < 0:
            F, UV, C = F[:, ::-1], UV[:, ::-1], C[:, ::-1]
        a, b, c = W[F[:, 0]], W[F[:, 1]], W[F[:, 2]]
        n = np.cross(b - a, c - a)
        ok = np.linalg.norm(n, axis=1) > 1e-9
        if not ok.all():
            F, UV, C, n = F[ok], UV[ok], C[ok], n[ok]
            if len(F) == 0:
                return
        if ao and self.base is not None:
            h = np.clip((W[F][:, :, 2] - self.base) / 0.45, 0, 1)
            C[:, :, 0] *= 0.70 + 0.30 * h ** 0.75
            nz = n[:, 2] / np.linalg.norm(n, axis=1)
            C[nz < -0.6, :, 0] *= 0.72
        self.parts.append(dict(V=W, F=F, UV=UV, C=C, mat=mat, th=th, tag=self.tag, grp=self.grp))

    def quads(self, V, Q, UV, mat='M_props', **kw):
        """Q 是四点面，UV 每面四个角。"""
        Q = np.asarray(Q, int).reshape(-1, 4)
        UV = np.asarray(UV, float).reshape(-1, 4, 2)
        F = np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])
        U = np.concatenate([UV[:, [0, 1, 2]], UV[:, [0, 2, 3]]])
        for key in ('R', 'G'):
            if kw.get(key) is not None:
                a = np.asarray(kw[key], float)
                if a.ndim == 2 and a.shape[1] == 4:
                    kw[key] = np.concatenate([a[:, [0, 1, 2]], a[:, [0, 2, 3]]])
        self.add(V, F, U, mat, **kw)

    # ---- 贴图
    def rect(self, name, sheet='props'):
        return self.atlas[sheet][name]

    def sw(self, name):
        """色块的取样区：留边，避免串色。"""
        u0, v0, u1, v1 = self.atlas['props'][name]
        du, dv = (u1 - u0) * 0.12, (v1 - v0) * 0.10
        return (u0 + du, v0 + dv, u1 - du, v1 - dv)

    def quad(self, p, rect, mat, R=None, G=None, ao=False, uv=None):
        """四点面，p 从左下逆时针；rect 是贴图范围。"""
        if uv is None:
            u0, v0, u1, v1 = rect
            uv = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        self.quads(p, [[0, 1, 2, 3]], [uv], mat, R=None if R is None else [R], G=None if G is None else [G], ao=ao)

    # ---- 方块
    def box(self, cx, cy, cz, w, d, h, sw='gray_l', bev=0.015, faces=None, skip=(), mat='M_props', fmat=None, R=None):
        """倒角方块：cz 是底面高度；faces 给某个面单独的贴图范围。"""
        faces = faces or {}
        b = min(bev, w * 0.45, d * 0.45, h * 0.45)
        b = 0.0 if b < MIN_BEV else b
        hx, hy = w / 2, d / 2
        s0 = self.sw(sw) if isinstance(sw, str) else sw
        sp = {}

        def guv(p):
            fu = (p[0] / w + 0.5) * 0.6 + (p[1] / d + 0.5) * 0.4
            return (s0[0] + (s0[2] - s0[0]) * fu, s0[1] + (s0[3] - s0[1]) * min(1.0, max(0.0, p[2] / h)))

        flat_z = {-1: '-z' in skip, 1: '+z' in skip}  # 不要的顶底面不倒角，侧面直接落到底

        def corner(sx, sy, sz, ax):
            e = [hx, hy, h / 2]
            q = [e[i] - (0 if i == ax or (i == 2 and flat_z[int(sz)]) else b) for i in range(3)]
            return (sx * q[0], sy * q[1], h / 2 + sz * q[2])

        axis = {'-x': (0, -1), '+x': (0, 1), '-y': (1, -1), '+y': (1, 1), '-z': (2, -1), '+z': (2, 1)}
        right = {'-y': (1, 0, 0), '+y': (-1, 0, 0), '+x': (0, 1, 0), '-x': (0, -1, 0), '+z': (1, 0, 0), '-z': (1, 0, 0)}
        upv = {'-y': (0, 0, 1), '+y': (0, 0, 1), '+x': (0, 0, 1), '-x': (0, 0, 1), '+z': (0, 1, 0), '-z': (0, -1, 0)}
        V, Q, U, extra = [], [], [], []
        for name, (ax, sg) in axis.items():
            if name in skip:
                continue
            r_, u_ = np.array(right[name]), np.array(upv[name])
            pts = []
            for a_, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                sgn = a_ * r_ + b_ * u_
                sgn[ax] = sg
                pts.append(corner(*sgn, ax))
            if name in faces:
                extra.append((pts, faces[name]))
            else:
                i = len(V)
                V += pts
                Q.append([i, i + 1, i + 2, i + 3])
                U.append([guv(p) for p in pts])
        with self.at(cx, cy, cz):
            if b > 1e-5:
                for i, j in ((0, 1), (0, 2), (1, 2)):
                    k_ = 3 - i - j
                    for si in (-1, 1):
                        for sj in (-1, 1):
                            if j == 2 and flat_z[sj]:
                                continue
                            pts = []
                            for sk, ax in ((-1, i), (1, i), (1, j), (-1, j)):
                                sg = [0, 0, 0]
                                sg[i], sg[j], sg[k_] = si, sj, sk
                                pts.append(corner(*sg, ax))
                            nrm = np.cross(np.subtract(pts[1], pts[0]), np.subtract(pts[2], pts[0]))
                            out = np.mean(pts, axis=0) - np.array([0, 0, h / 2])
                            if nrm @ out < 0:
                                pts = pts[::-1]
                            q = len(V)
                            V += pts
                            Q.append([q, q + 1, q + 2, q + 3])
                            U.append([guv(p) for p in pts])
                T_, TU = [], []
                for sx in (-1, 1):
                    for sy in (-1, 1):
                        for sz in (-1, 1):
                            if flat_z[sz]:
                                continue
                            pts = [corner(sx, sy, sz, a_) for a_ in range(3)]
                            nrm = np.cross(np.subtract(pts[1], pts[0]), np.subtract(pts[2], pts[0]))
                            if nrm @ np.array([sx, sy, sz]) < 0:
                                pts = pts[::-1]
                            q = len(T_)
                            T_ += pts
                            TU.append([guv(p) for p in pts])
                if T_:
                    self.add(T_, np.arange(len(T_)).reshape(-1, 3), TU, mat, th=1.0)
            if Q:
                self.quads(V, Q, U, mat, th=1.0, R=None if R is None else np.full((len(Q), 4), R))
            for pts, spec in extra:
                rect, m2 = spec if isinstance(spec[0], (tuple, list)) else (spec, fmat or mat)
                self.quad(pts, rect, m2, ao=True, R=None if R is None else [R] * 4)

    # ---- 回转体
    def lathe(self, prof, n=12, sw='gray_l', mat='M_props', caps=(True, True), arc=360.0, start=0.0, th=40.0, cap_rect=None, cap_mat=None, uvw=1.0, R=None):
        """prof 是从下到上的 (半径, 高度)。"""
        rect = self.sw(sw) if isinstance(sw, str) else sw
        m = len(prof)
        full = arc >= 359.9
        k = n if full else n + 1
        ang = [math.radians(start + arc * i / n) for i in range(k)]
        V = [(r * math.cos(a), r * math.sin(a), z) for r, z in prof for a in ang]
        ln = [0.0]
        for i in range(1, m):
            ln.append(ln[-1] + math.hypot(prof[i][0] - prof[i - 1][0], prof[i][1] - prof[i - 1][1]))
        ln = [x / max(ln[-1], 1e-6) for x in ln]
        Q, U = [], []
        for j in range(m - 1):
            for i in range(n):
                i1 = (i + 1) % k
                Q.append([j * k + i, j * k + i1, (j + 1) * k + i1, (j + 1) * k + i])
                a0, a1 = i / n, (i + 1) / n
                f0, f1 = abs(a0 * 2 * uvw % 2 - 1), abs(a1 * 2 * uvw % 2 - 1)
                fu = lambda t: rect[0] + (rect[2] - rect[0]) * t
                fv = lambda t: rect[1] + (rect[3] - rect[1]) * t
                U.append([(fu(f0), fv(ln[j])), (fu(f1), fv(ln[j])), (fu(f1), fv(ln[j + 1])), (fu(f0), fv(ln[j + 1]))])
        rr = None if R is None else np.full((len(Q), 4), R)
        self.quads(V, Q, U, mat, th=th, R=rr)
        if full:
            for end, idx in ((0, 0), (1, m - 1)):
                r, z = prof[idx]
                if not caps[end] or r < 1e-4:
                    continue
                pts = [(r * math.cos(a), r * math.sin(a), z) for a in ang]
                self._fan(pts, up=(end == 1), rect=cap_rect if (cap_rect and end == 1) else rect,
                          mat=(cap_mat or mat) if end == 1 else mat, planar=bool(cap_rect and end == 1), R=R)

    def _fan(self, pts, up, rect, mat, planar, R=None):
        n = len(pts)
        P = np.array(pts)
        lo, hi = P.min(0), P.max(0)

        def uv(p):
            if planar:
                return (rect[0] + (rect[2] - rect[0]) * (p[0] - lo[0]) / (hi[0] - lo[0]), rect[1] + (rect[3] - rect[1]) * (p[1] - lo[1]) / (hi[1] - lo[1]))
            return (rect[0] + (rect[2] - rect[0]) * (0.3 + 0.4 * (p[0] - lo[0]) / (hi[0] - lo[0])), rect[1] + (rect[3] - rect[1]) * (0.75 if up else 0.1))
        F = [(0, i, i + 1) if up else (0, i + 1, i) for i in range(1, n - 1)]
        self.add(P, F, [[uv(P[j]) for j in f] for f in F], mat, th=1.0, R=None if R is None else np.full((len(F), 3), R))

    def cyl(self, x, y, z0, z1, r0, r1=None, n=12, sw='gray_l', bev=0.0, caps=(False, True), mat='M_props', mid=None, **kw):
        """竖直圆柱；高于 1 米时在 0.45 米处多加一圈，让接地暗角收住。"""
        r1 = r0 if r1 is None else r1
        h = z1 - z0
        prof = [(r0, 0.0)]
        if h > 1.0 and mid is not False:
            prof.append((r0 + (r1 - r0) * 0.45 / h, 0.45))
        if bev:
            prof += [(r1 + (r0 - r1) * bev / h, h - bev), (r1 - bev, h)]
        else:
            prof.append((r1, h))
        with self.at(x, y, z0):
            self.lathe(prof, n, sw, mat, caps, **kw)

    def rod(self, p0, p1, r, n=6, sw='gray_l', mat='M_props', caps=True, r1=None):
        """任意两点之间的圆杆。"""
        self.tube([p0, p1], r, n, sw, mat, caps, r1=r1)

    def tube(self, pts, r, n=6, sw='gray_l', mat='M_props', caps=True, r1=None, closed=False, uvu=None, ao=True):
        P = np.array(pts, float)
        m = len(P)
        rect = self.sw(sw) if isinstance(sw, str) else sw
        if closed:
            tan = np.array([P[(i + 1) % m] - P[i - 1] for i in range(m)])
        else:
            tan = np.array([P[min(i + 1, m - 1)] - P[max(i - 1, 0)] for i in range(m)])
        tan /= np.linalg.norm(tan, axis=1)[:, None]
        up = np.array([0, 0, 1.0]) if abs(tan[0][2]) < 0.9 else np.array([1.0, 0, 0])
        x = np.cross(up, tan[0])
        x /= np.linalg.norm(x)
        fr = []
        for i in range(m):
            x = x - tan[i] * (x @ tan[i])
            x /= np.linalg.norm(x)
            fr.append((x.copy(), np.cross(tan[i], x)))
        ln = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        V = []
        for i in range(m):
            ri = r if r1 is None else r + (r1 - r) * ln[i] / max(ln[-1], 1e-9)
            for j in range(n):
                a = 2 * math.pi * (j + 0.5) / n
                V.append(P[i] + ri * (math.cos(a) * fr[i][0] + math.sin(a) * fr[i][1]))
        Q, U = [], []
        seg = m if closed else m - 1
        for i in range(seg):
            i2 = (i + 1) % m
            for j in range(n):
                j1 = (j + 1) % n
                Q.append([i * n + j, i * n + j1, i2 * n + j1, i2 * n + j])
                f0, f1 = abs(2 * j / n - 1), abs(2 * (j + 1) / n - 1)
                if uvu:
                    a0, a1 = ln[i] / uvu, (ln[i + 1] if i + 1 < m else ln[-1]) / uvu
                    U.append([(a0, rect[1] + (rect[3] - rect[1]) * f0), (a0, rect[1] + (rect[3] - rect[1]) * f1),
                              (a1, rect[1] + (rect[3] - rect[1]) * f1), (a1, rect[1] + (rect[3] - rect[1]) * f0)])
                else:
                    fu = lambda t: rect[0] + (rect[2] - rect[0]) * t
                    fv = lambda t: rect[1] + (rect[3] - rect[1]) * t
                    vz = lambda q: 0.35 + 0.5 * (1 if V[q][2] >= P[q // n][2] else 0)
                    ids = Q[-1]
                    U.append([(fu(f0), fv(vz(ids[0]))), (fu(f1), fv(vz(ids[1]))), (fu(f1), fv(vz(ids[2]))), (fu(f0), fv(vz(ids[3])))])
        self.quads(V, Q, U, mat, th=62.0 if n <= 6 else 40.0, ao=ao)
        if caps and not closed:
            for i, flip in ((0, True), (m - 1, False)):
                ring = [V[i * n + j] for j in range(n)]
                F = [(0, a, a + 1) if not flip else (0, a + 1, a) for a in range(1, n - 1)]
                mid = ((rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2)
                self.add(ring, F, [[mid] * 3 for _ in F], mat, th=1.0, ao=ao)

    # ---- 板：轮廓在 xz 平面，正面朝 -y
    def plate(self, poly, y0, y1, front=None, fmat='M_sign', sw='gray_m', back=None, bmat=None, bev=0.0, uvbox=None, mat='M_props', bsw=None):
        """poly 逆时针凸轮廓；y0 正面，y1 背面。front/back 是贴图范围，按轮廓外接框铺满。"""
        P = ccw(poly)
        n = len(P)
        bev = 0.0 if bev < MIN_BEV else bev
        lo, hi = (P.min(0), P.max(0)) if uvbox is None else (np.array(uvbox[0]), np.array(uvbox[1]))
        s0 = self.sw(sw)
        gv = lambda z: s0[1] + (s0[3] - s0[1]) * min(1, max(0, (z - lo[1]) / (hi[1] - lo[1])))
        um = (s0[0] + s0[2]) / 2
        ins = P
        if bev:
            e = P - np.roll(P, 1, 0)
            e /= np.linalg.norm(e, axis=1)[:, None]
            nx = np.stack([e[:, 1], -e[:, 0]], 1)
            nn = nx + np.roll(nx, -1, 0)
            nn /= np.maximum(np.linalg.norm(nn, axis=1), 1e-9)[:, None]
            ins = P - nn * bev
        rings = [(ins, y0), (P, y0 + bev), (P, y1)] if bev else [(P, y0), (P, y1)]
        V, Q, U = [], [], []
        for (A, ya), (B, yb) in zip(rings[:-1], rings[1:]):
            for i in range(n):
                j = (i + 1) % n
                q = len(V)
                V += [(A[i][0], ya, A[i][1]), (B[i][0], yb, B[i][1]), (B[j][0], yb, B[j][1]), (A[j][0], ya, A[j][1])]
                Q.append([q, q + 1, q + 2, q + 3])
                U.append([(um, gv(A[i][1])), (um, gv(B[i][1])), (um, gv(B[j][1])), (um, gv(A[j][1]))])
        self.quads(V, Q, U, mat, th=35.0)

        def face(A, y, rect, m2, flip):
            pts = [(p[0], y, p[1]) for p in A]
            F = [(0, i, i + 1) if not flip else (0, i + 1, i) for i in range(1, n - 1)]
            if rect is None:
                s1 = self.sw(bsw or sw)
                g2 = lambda z: s1[1] + (s1[3] - s1[1]) * min(1, max(0, (z - lo[1]) / (hi[1] - lo[1])))
                uv = lambda p: ((s1[0] + s1[2]) / 2, g2(p[2]))
            else:
                def uv(p):
                    t = (p[0] - lo[0]) / (hi[0] - lo[0])
                    if flip:
                        t = 1 - t
                    return (rect[0] + (rect[2] - rect[0]) * t, rect[1] + (rect[3] - rect[1]) * (p[2] - lo[1]) / (hi[1] - lo[1]))
            self.add(pts, F, [[uv(pts[j]) for j in f] for f in F], m2, th=1.0)
        face(ins, y0, front, fmat if front is not None else mat, False)
        face(P, y1, back, (bmat or fmat) if back is not None else mat, True)

    def prism(self, poly, x0, x1, sw='gray_l', mat='M_props', bev=0.0, side=None, caps=True):
        """侧面轮廓在 yz 平面、沿 x 拉伸（工程车、水马这类侧面造型）。poly 从 +x 看逆时针。"""
        P = ccw(poly)
        n = len(P)
        bev = 0.0 if bev < MIN_BEV else bev
        lo, hi = P.min(0), P.max(0)
        s0 = self.sw(sw)
        gv = lambda z: s0[1] + (s0[3] - s0[1]) * (z - lo[1]) / max(hi[1] - lo[1], 1e-6)
        gu = lambda y: s0[0] + (s0[2] - s0[0]) * (y - lo[0]) / max(hi[0] - lo[0], 1e-6)
        ins = P
        if bev:
            e = np.roll(P, -1, 0) - P
            e /= np.linalg.norm(e, axis=1)[:, None]
            nx = np.stack([e[:, 1], -e[:, 0]], 1)
            nn = nx + np.roll(nx, 1, 0)
            nl = np.linalg.norm(nn, axis=1)
            nn = nn / np.maximum(nl, 1e-9)[:, None]
            cosh = np.maximum((nn * nx).sum(1), 0.35)
            ins = P - nn * (bev / cosh)[:, None]
        rings = [(ins, x0), (P, x0 + bev), (P, x1 - bev), (ins, x1)] if bev else [(P, x0), (P, x1)]
        V, Q, U = [], [], []
        for (A, xa), (B, xb) in zip(rings[:-1], rings[1:]):
            for i in range(n):
                j = (i + 1) % n
                q = len(V)
                V += [(xa, *A[i]), (xa, *A[j]), (xb, *B[j]), (xb, *B[i])]
                Q.append([q, q + 1, q + 2, q + 3])
                U.append([(gu(A[i][0]), gv(A[i][1])), (gu(A[j][0]), gv(A[j][1])), (gu(B[j][0]), gv(B[j][1])), (gu(B[i][0]), gv(B[i][1]))])
        self.quads(V, Q, U, mat, th=28.0)
        if caps:
            ins, tri = triangulate([[tuple(p) for p in ins]])
            for x, flip in ((x1, False), (x0, True)):
                pts = [(x, *p) for p in ins]
                F = [t[::-1] if flip else t for t in tri]
                if side is not None:
                    uv = lambda i: (side[0] + (side[2] - side[0]) * ((ins[i][0] - lo[0]) / (hi[0] - lo[0]) if not flip else 1 - (ins[i][0] - lo[0]) / (hi[0] - lo[0])),
                                    side[1] + (side[3] - side[1]) * (ins[i][1] - lo[1]) / (hi[1] - lo[1]))
                else:
                    uv = lambda i: (gu(ins[i][0]), gv(ins[i][1]))
                self.add(pts, F, [[uv(j) for j in f] for f in F], mat, th=1.0)

    def poly_flat(self, loops, z, uvf, mat, R=None, union=False):
        """水平面上的任意多边形（可带洞），正面朝上。loops: [[(x,y)...],...]"""
        pts, F = triangulate(loops, union)
        self.add([(p[0], p[1], z) for p in pts], F, [[uvf(*pts[i]) for i in f] for f in F], mat, R=None if R is None else np.full((len(F), 3), R), ao=False)

    def card(self, p, rect, G=None, R=None, mat='M_cut'):
        self.quad(p, rect, mat, R=R, G=G)

    def tris(self):
        return sum(len(p['F']) for p in self.parts)


# ---------------------------------------------------------------- 合并
def corner_normals(V, F, th):
    """逐角法线：同一顶点上夹角小于阈值的面取平均。th 是每个面的阈值（度）。"""
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    n = np.cross(b - a, c - a)
    area = np.linalg.norm(n, axis=1)
    fn = n / area[:, None]
    m = len(F)
    e = np.stack([b - a, c - b, a - c], 1)
    e /= np.maximum(np.linalg.norm(e, axis=2), 1e-12)[:, :, None]
    ang = np.arccos(np.clip(-(e * np.roll(e, 1, axis=1)).sum(2), -1, 1))
    corner_v = F.ravel()
    face = np.repeat(np.arange(m), 3)
    w = ang.ravel()
    order = np.argsort(corner_v, kind='stable')
    vs = corner_v[order]
    start = np.concatenate([[0], np.nonzero(np.diff(vs))[0] + 1])
    cnt = np.diff(np.concatenate([start, [len(vs)]]))
    out = np.zeros((3 * m, 3))
    cth = np.cos(np.radians(th))
    for k in np.unique(cnt):
        idx = order[start[cnt == k][:, None] + np.arange(k)[None, :]]
        fi = face[idx]
        nf = fn[fi]
        dot = np.einsum('nik,njk->nij', nf, nf)
        lim = np.maximum(cth[fi][:, :, None], cth[fi][:, None, :]) - 1e-7
        mask = dot >= lim
        s = np.einsum('nij,njk->nik', mask * w[idx][:, None, :], nf)
        ln = np.linalg.norm(s, axis=2, keepdims=True)
        s = np.where(ln > 1e-9, s / np.maximum(ln, 1e-12), nf)
        out[idx.ravel()] = s.reshape(-1, 3)
    return out.reshape(m, 3, 3)


def chunk_name(x, y):
    c = int(np.clip(math.floor((x - CHUNK_ORG) / CHUNK), 0, 9))
    r = int(np.clip(math.floor((y - CHUNK_ORG) / CHUNK), 0, 9))
    return f'V_{c}_{r}'


def assemble(parts):
    """零件 → {对象名: 网格数组}。物件整件归它中心所在的切块；地面按三角面中心切。"""
    grp = {}
    for p in parts:
        if p['tag'] is None and p['grp'] is not None:
            tri = p['V'][p['F']].mean(1)
            s = grp.setdefault(p['grp'], [np.zeros(3), 0])
            s[0] += tri.sum(0)
            s[1] += len(tri)
    cen = {g: s[0] / s[1] for g, s in grp.items()}
    bins = {}
    for p in parts:
        if p['tag'] is not None:
            bins.setdefault(p['tag'], []).append((p, slice(None)))
        elif p['grp'] is not None:
            bins.setdefault(chunk_name(*cen[p['grp']][:2]), []).append((p, slice(None)))
        else:
            tri = p['V'][p['F']].mean(1)
            names = np.array([chunk_name(t[0], t[1]) for t in tri])
            for nm in np.unique(names):
                bins.setdefault(str(nm), []).append((p, names == nm))
    out = {}
    for name in sorted(bins):
        Vs, Fs, Us, Cs, Ms, Ts = [], [], [], [], [], []
        off = 0
        mats = sorted({p['mat'] for p, _ in bins[name]})
        for p, sel in bins[name]:
            F = p['F'][sel]
            used, inv = np.unique(F, return_inverse=True)
            Vs.append(p['V'][used])
            Fs.append(inv.reshape(-1, 3) + off)
            Us.append(p['UV'][sel])
            Cs.append(p['C'][sel])
            Ms.append(np.full(len(F), mats.index(p['mat'])))
            Ts.append(np.full(len(F), p['th']))
            off += len(used)
        V, F = np.concatenate(Vs), np.concatenate(Fs)
        out[name] = dict(V=V, F=F, UV=np.concatenate(Us), C=np.clip(np.concatenate(Cs), 0, 1), M=np.concatenate(Ms), mats=mats,
                         N=corner_normals(V, F, np.concatenate(Ts)))
    return out
