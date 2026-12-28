"""几何内核：把所有零件累积成三角面数组，最后按 48 米方块、按材质合并。右手坐标 (x 东, y 北, z 上)，局部正面朝 -Y。"""
import math
from contextlib import contextmanager
import numpy as np

TAU = math.tau
rad = math.radians


# ---------------------------------------------------------------- 矩阵
def T(x=0, y=0, z=0):
    m = np.eye(4); m[:3, 3] = (x, y, z); return m


def Rz(a):
    c, s = math.cos(a), math.sin(a); m = np.eye(4); m[:2, :2] = ((c, -s), (s, c)); return m


def Rx(a):
    c, s = math.cos(a), math.sin(a); m = np.eye(4); m[1:3, 1:3] = ((c, -s), (s, c)); return m


def Ry(a):
    c, s = math.cos(a), math.sin(a); m = np.eye(4); m[0, 0] = c; m[0, 2] = s; m[2, 0] = -s; m[2, 2] = c; return m


def Sc(x, y=None, z=None):
    y = x if y is None else y; z = x if z is None else z
    return np.diag([x, y, z, 1.0])


def face_yaw(yaw):
    """局部 -Y 转到 Unity 朝向 yaw（0 北，90 东）。"""
    return Rz(math.pi - rad(yaw))


# ---------------------------------------------------------------- 贴图映射
class Surf:
    """贴图映射基类：a 沿纹理横向（米），b 沿纵向（米），A、B 为该面的尺寸。"""
    mat = ''
    grain = None


class Strip(Surf):
    """横向平铺的条带。wrap=True 的条带高度固定为 h 米；否则纵向拉伸铺满。"""
    def __init__(s, mat, v0, v1, h, ulen, wrap=True):
        s.mat, s.v0, s.v1, s.h, s.ulen, s.wrap = mat, v0, v1, h, ulen, wrap

    def uv(s, a, b, A, B, rng, off=None):
        o = (rng.random() if off is None else off)
        B = np.maximum(B, 1e-6)
        k = np.where(B <= s.h * 1.02, b / s.h, b / B) if s.wrap else b / B
        return np.stack([a / s.ulen + o, s.v0 + (s.v1 - s.v0) * np.clip(k, 0, 1)], -1)


class Pal(Surf):
    """色板中的一格，纵向带一点明暗渐变。"""
    def __init__(s, mat, i, n=16):
        s.mat = mat; s.u = (i % n + .5) / n; r = n - 1 - i // n; s.v0 = (r + .14) / n; s.v1 = (r + .86) / n

    def uv(s, a, b, A, B, rng, off=None):
        k = np.clip(b / np.maximum(B, 1e-6), 0, 1)
        return np.stack([np.full(np.shape(k), s.u), s.v0 + (s.v1 - s.v0) * k], -1)


class Rect(Surf):
    """图集中的一块。"""
    def __init__(s, mat, u0, v0, u1, v1, px=1.0):
        s.mat = mat; s.r = (u0, v0, u1, v1); s.aspect = px

    def sub(s, x0, y0, x1, y1):
        u0, v0, u1, v1 = s.r
        return Rect(s.mat, u0 + (u1 - u0) * x0, v0 + (v1 - v0) * y0, u0 + (u1 - u0) * x1, v0 + (v1 - v0) * y1, s.aspect)

    def uv(s, a, b, A, B, rng, off=None):
        u0, v0, u1, v1 = s.r
        return np.stack([u0 + (u1 - u0) * np.clip(a / np.maximum(A, 1e-6), 0, 1), v0 + (v1 - v0) * np.clip(b / np.maximum(B, 1e-6), 0, 1)], -1)


# ---------------------------------------------------------------- 累积器
class Geo:
    def __init__(self, mats, seed=7):
        self.mats = {m: i for i, m in enumerate(mats)}
        self.rng = np.random.default_rng(seed)
        self.V = []; self.AO = []; self.WD = []
        self.F = []; self.UV = []; self.MI = []; self.SM = []; self.RN = []; self.OB = []; self.TG = []
        self.n = 0; self.M = np.eye(4); self.rnd = .5; self.obj = 0; self.objs = ['']; self.objo = [np.zeros(3)]
        self.tag = 0; self.tags = ['']; self.aomul = 1.0
        self.col = []            # 碰撞体三角面 (名字, 顶点 (n,3), 面 (m,3))

    # -- 变换栈
    @contextmanager
    def at(self, x=0, y=0, z=0, rz=0, rx=0, ry=0, s=None, m=None):
        old = self.M; k = T(x, y, z)
        if rz: k = k @ Rz(rz)
        if ry: k = k @ Ry(ry)
        if rx: k = k @ Rx(rx)
        if s is not None: k = k @ (Sc(*s) if hasattr(s, '__len__') else Sc(s))
        if m is not None: k = k @ m
        self.M = old @ k
        try: yield self
        finally: self.M = old

    @contextmanager
    def yaw(self, x, y, z, yaw):
        old = self.M; self.M = old @ T(x, y, z) @ face_yaw(yaw)
        try: yield self
        finally: self.M = old

    @contextmanager
    def rand(self, r):
        old = self.rnd; self.rnd = float(r)
        try: yield self
        finally: self.rnd = old

    @contextmanager
    def anim(self, name, origin):
        """origin 为局部坐标的转轴点；返回后仍记到静态。"""
        o = (self.M @ np.array([*origin, 1.0]))[:3]
        self.objs.append(name); self.objo.append(o); old = self.obj; self.obj = len(self.objs) - 1
        try: yield self
        finally: self.obj = old

    @contextmanager
    def tagged(self, name):
        if name not in self.tags: self.tags.append(name)
        old = self.tag; self.tag = self.tags.index(name)
        try: yield self
        finally: self.tag = old

    def world(self, p):
        return (self.M @ np.array([*p, 1.0]))[:3]

    def dirw(self, d):
        return self.M[:3, :3] @ np.asarray(d, float)

    # -- 基础写入：f (m,3|4)，uv (m,k,2) 或 (n,2)
    def add(self, v, f, uv, mat, smooth=False, ao=1.0, wind=0.0, rnd=None):
        v = np.asarray(v, float).reshape(-1, 3); f = np.asarray(f, np.int64); uv = np.asarray(uv, float)
        if len(f) == 0: return
        if uv.ndim == 2: uv = uv[f]
        if f.shape[1] == 4:
            m = len(f); t = np.empty((2 * m, 3), np.int64); q = np.empty((2 * m, 3, 2))
            t[0::2] = f[:, [0, 1, 2]]; t[1::2] = f[:, [0, 2, 3]]; q[0::2] = uv[:, [0, 1, 2]]; q[1::2] = uv[:, [0, 2, 3]]
            if smooth is not False and np.ndim(smooth): smooth = np.repeat(smooth, 2)
            f, uv = t, q
        M = self.M; w = v @ M[:3, :3].T + M[:3, 3]
        if np.linalg.det(M[:3, :3]) < 0: f = f[:, ::-1]; uv = uv[:, ::-1]
        # 去掉退化面
        e = np.linalg.norm(np.cross(w[f[:, 1]] - w[f[:, 0]], w[f[:, 2]] - w[f[:, 0]]), axis=1) > 1e-9
        if not e.all():
            f, uv = f[e], uv[e]
            if np.ndim(smooth): smooth = np.asarray(smooth)[e]
        k = len(f)
        self.V.append(w); self.AO.append(np.broadcast_to(np.asarray(ao, float) * self.aomul, len(w)).copy()); self.WD.append(np.broadcast_to(np.asarray(wind, float), len(w)).copy())
        self.F.append(f + self.n); self.UV.append(uv); self.MI.append(np.full(k, self.mats[mat], np.int16)); self.SM.append(np.broadcast_to(np.asarray(smooth, bool), k).copy())
        self.RN.append(np.full(k, self.rnd if rnd is None else rnd)); self.OB.append(np.full(k, self.obj, np.int32)); self.TG.append(np.full(k, self.tag, np.int32))
        self.n += len(w)

    # -- 四边形：p0 左下 p1 右下 p2 右上 p3 左上（从正面看）
    def quad(self, p0, p1, p2, p3, S, ao=1., wind=0., rnd=None, two=0.0, smooth=False):
        P = np.array([p0, p1, p2, p3], float)
        A = max(np.linalg.norm(P[1] - P[0]), np.linalg.norm(P[2] - P[3])); B = max(np.linalg.norm(P[3] - P[0]), np.linalg.norm(P[2] - P[1]))
        uv = S.uv(np.array([[0, A, A, 0]]), np.array([[0, 0, B, B]]), np.array([[A]]), np.array([[B]]), self.rng)
        if two:
            n = np.cross(P[1] - P[0], P[3] - P[0]); n = n / (np.linalg.norm(n) + 1e-12) * two / 2
            self.add(P + n, [[0, 1, 2, 3]], uv, S.mat, smooth, ao, wind, rnd); self.add(P - n, [[0, 3, 2, 1]], uv[:, [0, 3, 2, 1]], S.mat, smooth, ao, wind, rnd)
        else: self.add(P, [[0, 1, 2, 3]], uv, S.mat, smooth, ao, wind, rnd)

    def quads(self, P, S, ao=1., wind=0., rnd=None):
        """一次写入多个同材质四边形 P (n,4,3)，顺序同 quad；ao 可给 (n,) 或 (n,4)。"""
        P = np.asarray(P, float).reshape(-1, 4, 3); n = len(P)
        if n == 0: return
        A = np.maximum(np.linalg.norm(P[:, 1] - P[:, 0], axis=1), np.linalg.norm(P[:, 2] - P[:, 3], axis=1))[:, None]; B = np.maximum(np.linalg.norm(P[:, 3] - P[:, 0], axis=1), np.linalg.norm(P[:, 2] - P[:, 1], axis=1))[:, None]; o = np.zeros((n, 1))
        if isinstance(S, Strip): sw = (B > A * 1.05); a = np.where(sw, np.hstack([o, o, B, B]), np.hstack([o, A, A, o])); b = np.where(sw, np.hstack([A, o, o, A]), np.hstack([o, o, B, B])); A, B = np.where(sw, B, A), np.where(sw, A, B); uv = S.uv(a, b, A, B, self.rng, off=self.rng.random((n, 1)))
        else: uv = S.uv(np.hstack([o, A, A, o]), np.hstack([o, o, B, B]), A, B, self.rng)
        ao = np.asarray(ao, float)
        if ao.ndim == 1: ao = np.repeat(ao, 4)
        elif ao.ndim == 2: ao = ao.ravel()
        self.add(P.reshape(-1, 3), np.arange(4 * n).reshape(n, 4), uv, S.mat, False, ao, wind, rnd)

    # -- 大量无倒角盒子：B (n,6) = x0 y0 z0 x1 y1 z1；faces 小写为负侧、大写为正侧
    _FD = {'y': ([0, 1, 5, 4], 0, 2, 1), 'Y': ([3, 2, 6, 7], 0, 2, -1), 'x': ([2, 0, 4, 6], 1, 2, -1), 'X': ([1, 3, 7, 5], 1, 2, 1),
           'z': ([2, 3, 1, 0], 0, 1, -1), 'Z': ([4, 5, 7, 6], 0, 1, 1)}

    def boxes(self, B, S, faces='xXyYzZ', grain=None, ao=1., wind=0., rnd=None):
        B = np.asarray(B, float); n = len(B)
        if B.size == 0: return
        B = np.atleast_2d(B); n = len(B)
        lo, hi = np.minimum(B[:, :3], B[:, 3:]), np.maximum(B[:, :3], B[:, 3:]); sz = hi - lo
        c = np.array([[i & 1, i >> 1 & 1, i >> 2 & 1] for i in range(8)])
        v = lo[:, None] + sz[:, None] * c[None]
        fs = []; us = []
        for ch in faces:
            idx, p, q, sg = self._FD[ch]
            f = np.arange(n)[:, None] * 8 + np.array(idx)[None]
            loc = c[idx]
            P = loc[:, p][None] * sz[:, p][:, None]; Q = loc[:, q][None] * sz[:, q][:, None]; SP, SQ = sz[:, p][:, None], sz[:, q][:, None]
            if sg < 0 and ch in 'xY': P = SP - P
            if ch == 'z': Q = SQ - Q
            g = grain
            if g is None and isinstance(S, Strip) and not isinstance(S, Rect): sw = SQ > SP * 1.05
            elif g is not None: sw = np.full(SP.shape, 'xyz'.index(g) == q)
            else: sw = np.zeros(SP.shape, bool)
            a = np.where(sw, Q, P); b = np.where(sw, P, Q); A = np.where(sw, SQ, SP); Bb = np.where(sw, SP, SQ)
            us.append(S.uv(a, b, A, Bb, self.rng, off=(self.rng.random((n, 1)) if isinstance(S, Strip) else None))); fs.append(f)
        self.add(v.reshape(-1, 3), np.concatenate(fs), np.concatenate(us), S.mat, False, ao, wind, rnd)

    def bx(self, x0, y0, z0, x1, y1, z1, S, bev=0., skip='', faces=None, grain=None, ao=1., wind=0., rnd=None):
        """单个盒子，可倒角（全部棱）。skip 里的面不生成（通常 'z' 为落地底面）。"""
        if x0 > x1: x0, x1 = x1, x0
        if y0 > y1: y0, y1 = y1, y0
        if z0 > z1: z0, z1 = z1, z0
        fc = faces or ''.join(c for c in 'xXyYzZ' if c not in skip)
        b = min(bev, .45 * min(x1 - x0, y1 - y0, z1 - z0))
        if b < .003: return self.boxes([[x0, y0, z0, x1, y1, z1]], S, fc, grain, ao, wind, rnd)
        lo = np.array([x0, y0, z0]); hi = np.array([x1, y1, z1]); sz = hi - lo
        # 每个角 3 个顶点：分别缩进 x、y、z 以外的两轴
        in_lo = {0: 'x' in fc, 1: 'y' in fc, 2: 'z' in fc}; in_hi = {0: 'X' in fc, 1: 'Y' in fc, 2: 'Z' in fc}
        V = np.empty((24, 3))
        for i in range(8):
            s = (i & 1, i >> 1 & 1, i >> 2 & 1)
            for k in range(3):                       # 属于 k 轴朝向的那个面
                for a in range(3):
                    ins = 0 if a == k else (b if ((in_hi if s[a] else in_lo)[a]) else 0)
                    V[i * 3 + k, a] = (hi[a] - ins) if s[a] else (lo[a] + ins)
        F = []; UV = []
        def fuv(k, idx, flip=False):
            p, q = [(1, 2), (0, 2), (0, 1)][k]
            P = V[idx][:, p] - lo[p]; Q = V[idx][:, q] - lo[q]; A, Bq = sz[p], sz[q]
            if flip: P = A - P
            sw = (('xyz'.index(grain) == q) if grain else (isinstance(S, Strip) and Bq > A * 1.05))
            return (Q, P, Bq, A) if sw else (P, Q, A, Bq)
        off = self.rng.random()
        def put(idx, k, flip):
            a, bb, A, Bq = fuv(k, idx, flip)
            u = S.uv(np.array(a)[None], np.array(bb)[None], np.array([[A]]), np.array([[Bq]]), self.rng, off=off)
            if len(idx) == 3: tri.append(idx); tuv.append(u)
            else: F.append(idx); UV.append(u)
        tri = []; tuv = []
        c = lambda x, y, z, k: (x + 2 * y + 4 * z) * 3 + k
        if 'y' in fc: put([c(0, 0, 0, 1), c(1, 0, 0, 1), c(1, 0, 1, 1), c(0, 0, 1, 1)], 1, False)
        if 'Y' in fc: put([c(1, 1, 0, 1), c(0, 1, 0, 1), c(0, 1, 1, 1), c(1, 1, 1, 1)], 1, True)
        if 'x' in fc: put([c(0, 1, 0, 0), c(0, 0, 0, 0), c(0, 0, 1, 0), c(0, 1, 1, 0)], 0, True)
        if 'X' in fc: put([c(1, 0, 0, 0), c(1, 1, 0, 0), c(1, 1, 1, 0), c(1, 0, 1, 0)], 0, False)
        if 'Z' in fc: put([c(0, 0, 1, 2), c(1, 0, 1, 2), c(1, 1, 1, 2), c(0, 1, 1, 2)], 2, False)
        if 'z' in fc: put([c(0, 1, 0, 2), c(1, 1, 0, 2), c(1, 0, 0, 2), c(0, 0, 0, 2)], 2, False)
        # 棱
        def edge(f1, f2, q, k):
            if f1 in fc and f2 in fc: put(q, k, False)
        edge('y', 'Z', [c(0, 0, 1, 1), c(1, 0, 1, 1), c(1, 0, 1, 2), c(0, 0, 1, 2)], 2)
        edge('Y', 'Z', [c(1, 1, 1, 1), c(0, 1, 1, 1), c(0, 1, 1, 2), c(1, 1, 1, 2)], 2)
        edge('x', 'Z', [c(0, 1, 1, 0), c(0, 0, 1, 0), c(0, 0, 1, 2), c(0, 1, 1, 2)], 2)
        edge('X', 'Z', [c(1, 0, 1, 0), c(1, 1, 1, 0), c(1, 1, 1, 2), c(1, 0, 1, 2)], 2)
        edge('y', 'z', [c(1, 0, 0, 1), c(0, 0, 0, 1), c(0, 0, 0, 2), c(1, 0, 0, 2)], 1)
        edge('Y', 'z', [c(0, 1, 0, 1), c(1, 1, 0, 1), c(1, 1, 0, 2), c(0, 1, 0, 2)], 1)
        edge('x', 'z', [c(0, 0, 0, 0), c(0, 1, 0, 0), c(0, 1, 0, 2), c(0, 0, 0, 2)], 0)
        edge('X', 'z', [c(1, 1, 0, 0), c(1, 0, 0, 0), c(1, 0, 0, 2), c(1, 1, 0, 2)], 0)
        edge('x', 'y', [c(0, 0, 0, 0), c(0, 0, 0, 1), c(0, 0, 1, 1), c(0, 0, 1, 0)], 1)
        edge('X', 'y', [c(1, 0, 0, 1), c(1, 0, 0, 0), c(1, 0, 1, 0), c(1, 0, 1, 1)], 1)
        edge('x', 'Y', [c(0, 1, 0, 1), c(0, 1, 0, 0), c(0, 1, 1, 0), c(0, 1, 1, 1)], 1)
        edge('X', 'Y', [c(1, 1, 0, 0), c(1, 1, 0, 1), c(1, 1, 1, 1), c(1, 1, 1, 0)], 1)
        for x in (0, 1):
            for y in (0, 1):
                for z in (0, 1):
                    if ('X' if x else 'x') in fc and ('Y' if y else 'y') in fc and ('Z' if z else 'z') in fc:
                        t = [c(x, y, z, 0), c(x, y, z, 1), c(x, y, z, 2)]
                        if (x + y + z) % 2 == 0: t = t[::-1]
                        put(t, 2, False)
        self.add(V, F, np.concatenate(UV), S.mat, False, ao, wind, rnd)
        if tri: self.add(V, tri, np.concatenate(tuv), S.mat, False, ao, wind, rnd)

    # -- 旋转体：prof [(r,z)...] 自下而上
    def lathe(self, prof, n, S, smooth=True, x=0, y=0, z=0, ao=1., wind=0., rnd=None, a0=0., a1=TAU, capb=False, capt=False, capS=None):
        prof = np.asarray(prof, float); full = abs(a1 - a0 - TAU) < 1e-6; m = n if full else n + 1
        ang = a0 + (a1 - a0) * np.arange(m) / n; cs, sn = np.cos(ang), np.sin(ang); k = len(prof)
        v = np.stack([x + prof[:, 0][:, None] * cs, y + prof[:, 0][:, None] * sn, np.broadcast_to(z + prof[:, 1][:, None], (k, m))], -1).reshape(-1, 3)
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))]); rm = prof[:, 0].max()
        i = np.arange(n); j = (i + 1) % m if full else i + 1
        F = []; Q = []
        for r in range(k - 1):
            F.append(np.stack([r * m + i, r * m + j, (r + 1) * m + j, (r + 1) * m + i], 1))
            a = np.stack([i, i + 1, i + 1, i], 1) * (a1 - a0) / n * rm; b = np.broadcast_to([L[r], L[r], L[r + 1], L[r + 1]], (n, 4))
            Q.append((a, b))
        a = np.concatenate([q[0] for q in Q]); b = np.concatenate([q[1] for q in Q])
        uv = S.uv(a, b, np.full((len(a), 1), rm * (a1 - a0)), np.full((len(a), 1), L[-1]), self.rng)
        self.add(v, np.concatenate(F), uv, S.mat, smooth, ao, wind, rnd)
        for on, ri, up in ((capb, 0, False), (capt, k - 1, True)):
            if on and prof[ri, 0] > 1e-5: self.disc(x, y, z + prof[ri, 1], prof[ri, 0], n, capS or S, up, ao=ao, a0=a0)

    def disc(self, x, y, z, r, n, S, up=True, ao=1., a0=0., rnd=None, wind=0.):
        ang = a0 + np.arange(n) * TAU / n; v = np.stack([x + r * np.cos(ang), y + r * np.sin(ang), np.full(n, z)], 1)
        f = np.array([[0, i, i + 1] for i in range(1, n - 1)]); f = f if up else f[:, ::-1]
        uv = S.uv(np.cos(ang)[None] * r + r, np.sin(ang)[None] * r + r, np.array([[2 * r]]), np.array([[2 * r]]), self.rng)[0]
        self.add(v, f, uv, S.mat, False, ao, wind, rnd)

    def cyl(self, x, y, z, r, h, n, S, r2=None, cap='t', bev=0., smooth=True, capS=None, ao=1., wind=0., rnd=None, a0=0.):
        r2 = r if r2 is None else r2
        p = [(r, 0), (r2, h)] if not bev else [(r, 0), (r2, h - bev), (max(r2 - bev, .001), h)]
        self.lathe(p, n, S, smooth, x, y, z, ao, wind, rnd, a0=a0, a1=a0 + TAU, capb='b' in cap, capt='t' in cap, capS=capS)

    # -- 管线：沿折线的圆管
    def tube(self, P, r, n, S, cap=False, ao=1., wind=0., rnd=None, closed=False):
        P = np.asarray(P, float); k = len(P); d = np.diff(P, axis=0); d /= np.linalg.norm(d, axis=1)[:, None] + 1e-12
        t = np.vstack([d[:1], d[:-1] + d[1:], d[-1:]]); t /= np.linalg.norm(t, axis=1)[:, None] + 1e-12
        up = np.array([0, 0, 1.]) if abs(t[0, 2]) < .95 else np.array([1., 0, 0]); a = np.cross(up, t[0]); a /= np.linalg.norm(a)
        r = np.broadcast_to(r, k); ang = np.arange(n) * TAU / n + (TAU / 8 if n == 4 else 0); V = []
        for i in range(k):
            a = a - t[i] * (a @ t[i]); a /= np.linalg.norm(a) + 1e-12; b = np.cross(t[i], a)
            c = 1.0
            if 0 < i < k - 1: c = 1 / max(.5, math.sqrt((1 + d[i - 1] @ d[i]) / 2))
            V.append(P[i] + r[i] * c * (np.cos(ang)[:, None] * a + np.sin(ang)[:, None] * b))
        V = np.concatenate(V); i = np.arange(n); j = (i + 1) % n; L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); C = TAU * r.max()
        F = np.concatenate([np.stack([q * n + i, q * n + j, (q + 1) * n + j, (q + 1) * n + i], 1) for q in range(k - 1)])
        a_ = np.concatenate([np.broadcast_to([L[q], L[q], L[q + 1], L[q + 1]], (n, 4)) for q in range(k - 1)]); b_ = np.concatenate([np.stack([i, i + 1, i + 1, i], 1) * C / n for q in range(k - 1)])
        uv = S.uv(a_, b_, np.full((len(a_), 1), L[-1]), np.full((len(a_), 1), C), self.rng)
        w = np.repeat(np.broadcast_to(np.asarray(wind, float), k), n)
        self.add(V, F, uv, S.mat, n > 4, ao, w, rnd)
        if cap:
            f = np.array([[0, q, q + 1] for q in range(1, n - 1)])
            u0 = S.uv(np.full((len(f), 3), .01), np.full((len(f), 3), C * .5), np.full((len(f), 1), L[-1]), np.full((len(f), 1), C), self.rng)
            self.add(V[:n], f[:, ::-1], u0, S.mat, False, ao, 0, rnd); self.add(V[-n:], f, u0, S.mat, False, ao, 0, rnd)

    # -- 断面扫掠：prof [(侧向, 上)...]，侧向为行进方向右侧；从后往前看逆时针为正面
    def sweep(self, prof, P, S, closed=False, cap=False, ao=1., prof_closed=False, smooth=False, rnd=None):
        P = np.asarray(P, float); prof = np.asarray(prof, float); k = len(P)
        if P.shape[1] == 2: P = np.hstack([P, np.zeros((k, 1))])
        Q = np.vstack([P, P[:1]]) if closed else P
        d = np.diff(Q, axis=0); d[:, 2] = 0; ln = np.linalg.norm(d, axis=1); d /= ln[:, None] + 1e-12
        if closed: pr, nx = np.roll(d, 1, 0), d
        else: pr, nx = np.vstack([d[:1], d]), np.vstack([d, d[-1:]])
        m = pr + nx; m /= np.linalg.norm(m, axis=1)[:, None] + 1e-12; c = np.clip((m * nx).sum(1), .35, 1)
        side = np.stack([m[:, 1], -m[:, 0], np.zeros(len(m))], 1) / c[:, None]
        if prof_closed: prof = np.vstack([prof, prof[:1]])
        q = len(prof); V = (P[:, None] + side[:, None] * prof[None, :, :1] + np.array([0, 0, 1.]) * prof[None, :, 1:]).reshape(-1, 3)
        L = np.concatenate([[0], np.cumsum(ln)]); pl = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))])
        F = []; a = []; b = []; Bz = []
        for i in range(k if closed else k - 1):
            j = (i + 1) % k
            for r in range(q - 1):
                F.append([i * q + r, j * q + r, j * q + r + 1, i * q + r + 1]); a.append([L[i], L[i + 1], L[i + 1], L[i]]); b.append([0, 0, pl[r + 1] - pl[r], pl[r + 1] - pl[r]]); Bz.append([pl[r + 1] - pl[r]])
        uv = S.uv(np.array(a), np.array(b), np.full((len(a), 1), L[-1]), np.array(Bz), self.rng, off=self.rng.random())
        self.add(V, F, uv, S.mat, smooth, ao, 0, rnd)
        if cap and not closed:
            self.polyf(V[:q] if not prof_closed else V[:q - 1], S, ao=ao); self.polyf(V[-q:][::-1] if not prof_closed else V[-q:-1][::-1], S, ao=ao)

    # -- 任意平面多边形（耳切），逆时针为正面
    def polyf(self, P, S, ao=1., rnd=None, wind=0., uvbox=None, flip=False):
        P = np.asarray(P, float); n = np.zeros(3)
        for i in range(len(P)): n += np.cross(P[i], P[(i + 1) % len(P)])
        if flip: n = -n
        n /= np.linalg.norm(n) + 1e-12
        ref = np.array([0, 0, 1.]) if abs(n[2]) < .9 else np.array([0, 1., 0]); u = np.cross(ref, n); u /= np.linalg.norm(u); w = np.cross(n, u)
        q = np.stack([P @ u, P @ w], 1); f = earclip(q)
        lo = q.min(0) if uvbox is None else np.array(uvbox[:2]); sz = (q.max(0) - lo) if uvbox is None else np.array(uvbox[2:])
        uv = S.uv(q[None, :, 0] - lo[0], q[None, :, 1] - lo[1], np.array([[sz[0]]]), np.array([[sz[1]]]), self.rng)[0]
        self.add(P, f, uv, S.mat, False, ao, wind, rnd)

    def prism(self, poly, z0, z1, S, top=None, bottom=None, ao=1., rnd=None, bev=0.):
        """水平多边形拉伸成柱（逆时针）。"""
        p = np.asarray(poly, float)
        if area2(p) < 0: p = p[::-1]
        n = len(p); L = np.linalg.norm(np.roll(p, -1, 0) - p, axis=1)
        for i in range(n):
            j = (i + 1) % n; a, b = p[i], p[j]
            self.quad((a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1), S, ao=ao, rnd=rnd)
        if top is not None: self.polyf(np.column_stack([p, np.full(n, z1)]), top, ao=ao, rnd=rnd)
        if bottom is not None: self.polyf(np.column_stack([p, np.full(n, z0)])[::-1], bottom, ao=ao, rnd=rnd)

    def plate(self, poly, y0, y1, S, side=None, ao=1., rnd=None, back=False, uvbox=None):
        """立面剪影：poly 为 (x,z) 逆时针（从 -Y 看），从 y0（前）拉伸到 y1（后）。"""
        p = np.asarray(poly, float)
        if area2(p) < 0: p = p[::-1]
        n = len(p); side = side or S
        self.polyf(np.column_stack([p[:, 0], np.full(n, y0), p[:, 1]]), S, ao=ao, rnd=rnd, uvbox=uvbox)
        if back: self.polyf(np.column_stack([p[:, 0], np.full(n, y1), p[:, 1]])[::-1], side, ao=ao, rnd=rnd)
        q = np.roll(p, -1, 0); v = np.concatenate([np.column_stack([p[:, 0], np.full(n, y0), p[:, 1]]), np.column_stack([p[:, 0], np.full(n, y1), p[:, 1]])])
        i = np.arange(n); j = (i + 1) % n; f = np.stack([j, i, i + n, j + n], 1)
        l = np.linalg.norm(q - p, axis=1); d = abs(y1 - y0)
        uv = side.uv(np.stack([l, 0 * l, 0 * l, l], 1), np.broadcast_to([0, 0, d, d], (n, 4)), l[:, None], np.full((n, 1), d), self.rng)
        self.add(v, f, uv, side.mat, False, ao, 0, rnd)

    # -- 布片：fn(u,v)->xyz，u 向右 v 向上，双面
    def sheet(self, fn, nu, nv, S, wind=None, two=.012, ao=1., rnd=None, W=None, H=None, smooth=True):
        u = np.linspace(0, 1, nu + 1); v = np.linspace(0, 1, nv + 1)
        P = np.array([[fn(a, b) for a in u] for b in v], float); w = np.array([[wind(a, b) if wind else 0. for a in u] for b in v]).ravel()
        W = W or np.linalg.norm(np.diff(P[0], axis=0), axis=1).sum(); H = H or np.linalg.norm(np.diff(P[:, 0], axis=0), axis=1).sum()
        U, V_ = np.meshgrid(u, v); m = nu + 1; i, j = np.meshgrid(np.arange(nu), np.arange(nv)); i = i.ravel(); j = j.ravel()
        F = np.stack([j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i], 1)
        uv = S.uv(U.ravel()[None] * W, V_.ravel()[None] * H, np.array([[W]]), np.array([[H]]), self.rng, off=self.rng.random())[0]
        du = np.gradient(P, axis=1); dv = np.gradient(P, axis=0); n = np.cross(du, dv); n /= np.linalg.norm(n, axis=2)[..., None] + 1e-12
        P0 = (P + n * two / 2).reshape(-1, 3); self.add(P0, F, uv, S.mat, smooth, ao, w, rnd)
        if two: self.add((P - n * two / 2).reshape(-1, 3), F[:, [0, 3, 2, 1]], uv, S.mat, smooth, ao, w, rnd)      # 两层用同一条对角线，扭曲的布面才不会互相穿出

    # -- 复制已有零件：rec 记录，stamp 批量盖章
    @contextmanager
    def record(self):
        sub = Geo(list(self.mats), 1); sub.rng = self.rng; sub.rnd = self.rnd
        yield sub

    def stamp(self, sub, mats4, rnds=None):
        if not sub.V: return
        V = np.concatenate(sub.V); AO = np.concatenate(sub.AO); WD = np.concatenate(sub.WD); F = np.concatenate(sub.F); UV = np.concatenate(sub.UV); MI = np.concatenate(sub.MI); SM = np.concatenate(sub.SM); RN = np.concatenate(sub.RN)
        for q, m in enumerate(mats4):
            M = self.M @ m; f, uv = F, UV
            if np.linalg.det(M[:3, :3]) < 0: f = F[:, ::-1]; uv = UV[:, ::-1]
            self.V.append(V @ M[:3, :3].T + M[:3, 3]); self.AO.append(AO); self.WD.append(WD); self.F.append(f + self.n); self.UV.append(uv); self.MI.append(MI); self.SM.append(SM)
            self.RN.append(RN if rnds is None else np.full(len(F), rnds[q])); self.OB.append(np.full(len(F), self.obj, np.int32)); self.TG.append(np.full(len(F), self.tag, np.int32)); self.n += len(V)

    # -- 碰撞体
    def cbox(self, x0, y0, z0, x1, y1, z1, name='C_static'):
        c = np.array([[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0], [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]], float)
        f = [[4, 5, 6], [4, 6, 7], [0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7]]
        self.col.append((name, c @ self.M[:3, :3].T + self.M[:3, 3], np.array(f)))

    def cprism(self, poly, z0, z1, name='C_static', top=True):
        p = np.asarray(poly, float)
        if area2(p) < 0: p = p[::-1]
        n = len(p); z1 = np.broadcast_to(z1, n); v = np.vstack([np.column_stack([p, np.full(n, z0)]), np.column_stack([p, z1])])
        f = []
        for i in range(n): j = (i + 1) % n; f += [[i, j, j + n], [i, j + n, i + n]]
        if top: f += [[a + n, b + n, c + n] for a, b, c in earclip(p)]
        self.col.append((name, v @ self.M[:3, :3].T + self.M[:3, 3], np.array(f)))

    def cquad(self, p0, p1, p2, p3, name='C_static'):
        self.col.append((name, np.array([p0, p1, p2, p3], float) @ self.M[:3, :3].T + self.M[:3, 3], np.array([[0, 1, 2], [0, 2, 3]])))

    def ctri(self, p0, p1, p2, name='C_static'):
        self.col.append((name, np.array([p0, p1, p2], float) @ self.M[:3, :3].T + self.M[:3, 3], np.array([[0, 1, 2]])))

    def cwall(self, P, h, z=None, name='C_static'):
        """沿折线的竖直薄墙（双面）。P 为局部 (x,y[,z])。"""
        P = np.asarray(P, float)
        for a, b in zip(P[:-1], P[1:]):
            za = a[2] if len(a) > 2 else z; zb = b[2] if len(b) > 2 else z
            q = [(a[0], a[1], za), (b[0], b[1], zb), (b[0], b[1], zb + h), (a[0], a[1], za + h)]
            self.cquad(*q, name=name); self.cquad(*q[::-1], name=name)

    # -- 汇总
    def arrays(self):
        return dict(V=np.concatenate(self.V), AO=np.concatenate(self.AO), WD=np.concatenate(self.WD), F=np.concatenate(self.F), UV=np.concatenate(self.UV), MI=np.concatenate(self.MI),
                    SM=np.concatenate(self.SM), RN=np.concatenate(self.RN), OB=np.concatenate(self.OB), TG=np.concatenate(self.TG))

    def tris(self):
        return sum(len(f) for f in self.F)


def area2(p):
    x, y = p[:, 0], p[:, 1]; return float((x * np.roll(y, -1) - np.roll(x, -1) * y).sum())


def earclip(p):
    """简单多边形三角化，返回逆时针三角形；输入顺/逆时针均可（保持输入方向）。"""
    p = np.asarray(p, float); n = len(p); idx = list(range(n)); out = []; sg = 1 if area2(p) >= 0 else -1
    if n == 3: return [[0, 1, 2]]
    def cr(a, b, c): return ((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) * sg
    guard = 0
    while len(idx) > 3 and guard < 4000:
        guard += 1; best = None; k = len(idx)
        for i in range(k):
            a, b, c = idx[i - 1], idx[i], idx[(i + 1) % k]
            ar = cr(p[a], p[b], p[c])
            if ar <= 1e-12: continue
            ok = True
            for j in idx:
                if j in (a, b, c): continue
                if cr(p[a], p[b], p[j]) >= -1e-12 and cr(p[b], p[c], p[j]) >= -1e-12 and cr(p[c], p[a], p[j]) >= -1e-12:
                    ok = False; break
            if ok:
                q = ar / (np.linalg.norm(p[a] - p[b]) * np.linalg.norm(p[b] - p[c]) + np.linalg.norm(p[c] - p[a]) ** 2 * .3 + 1e-9)
                if best is None or q > best[0]: best = (q, i)
        if best is None:                                   # 共线等退化情形：直接丢一个点
            i = min(range(k), key=lambda i: abs(cr(p[idx[i - 1]], p[idx[i]], p[idx[(i + 1) % k]]))); idx.pop(i); continue
        i = best[1]; out.append([idx[i - 1], idx[i], idx[(i + 1) % k]]); idx.pop(i)
    out.append(idx[:3]); return out
