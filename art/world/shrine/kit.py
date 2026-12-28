"""网格工具：按材质攒多边形，统一给 UV0、顶点色、法线；同时登记碰撞体、灯、点位。
坐标一律 Blender：x 东、y 北、z 上，1 单位 = 1 米。材质写成 '名字:子区'，例如 'trim:red'、'print:gaku'、'stone'。"""
import math
from contextlib import contextmanager
import numpy as np
import bpy  # noqa: F401  先载入 bpy，mathutils 才可用
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

STRIPS = {}      # trim 条带：名字 -> (v0, v1, 米)
RECTS = {}       # 图集区域：'print:gaku' -> (u0, v0, u1, v1)
TILE = {'stone': 2.0, 'rock': 4.2, 'moss': 5.0, 'dirt': 4.0, 'gravel': 2.6, 'roof': 2.4, 'water': 6.0, 'glass': 1.0}
TRIM_U = 4.0     # trim 贴图横向一整张 = 4 米
WORLD_UV = {'moss', 'dirt', 'gravel', 'water'}


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def frame(d, up=(0, 0, 1)):
    """列向量 x 沿 d、z 尽量朝 up 的旋转矩阵。"""
    x = unit(d)
    up = np.asarray(up, float)
    if abs(float(x @ unit(up))) > .999:
        up = np.array([0, 1., 0]) if abs(x[1]) < .9 else np.array([1., 0, 0])
    y = unit(np.cross(up, x))
    return np.stack([x, y, np.cross(x, y)], 1)


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def catmull(pts, n=8, closed=False):
    """过点的光滑曲线，n = 每段细分数。"""
    p = np.asarray(pts, float)
    m = len(p)
    out = []
    for i in range(m if closed else m - 1):
        a = p[(i - 1) % m] if closed or i > 0 else 2 * p[0] - p[1]
        b, c = p[i], p[(i + 1) % m]
        d = p[(i + 2) % m] if closed or i < m - 2 else 2 * p[-1] - p[-2]
        for k in range(n):
            t = k / n
            out.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    if not closed:
        out.append(p[-1])
    return np.array(out)


def resample(p, step=None, n=None):
    p = np.asarray(p, float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    n = n or max(2, int(round(s[-1] / step)) + 1)
    q = np.linspace(0, s[-1], n)
    return np.stack([np.interp(q, s, p[:, i]) for i in range(p.shape[1])], 1)


def area2(p):
    x, y = p[:, 0], p[:, 1]
    return float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)) / 2


def ccw(p):
    p = np.asarray(p, float)
    return p if area2(p) > 0 else p[::-1]


def inset(p, d):
    """多边形整体内缩 d（负数外扩），逆时针。"""
    p = ccw(p)
    n = len(p)
    e = unit(np.roll(p, -1, 0) - p)
    nn = np.stack([-e[:, 1], e[:, 0]], 1)
    out = []
    for i in range(n):
        n0, n1 = nn[i - 1], nn[i]
        k = 1 + float(n0 @ n1)
        m = (n0 + n1) / max(k, .35)
        out.append(p[i] + m * d)
    return np.array(out)


def tris_of(poly):
    p = [Vector((float(a[0]), float(a[1]), 0)) for a in poly]
    return np.array(tessellate_polygon([p]), int).reshape(-1, 3)


class Geo:
    def __init__(self, seed=0):
        self.b = []                       # (对象, 材质, P[m,k,3], N, UV, C[m,k,3], 是否算AO)
        self.rng = np.random.default_rng(seed)
        self.M = np.eye(4)
        self.cur = None
        self.solids, self.lamps, self.spots, self.stands = [], [], [], []
        self.movers, self.pivots, self.sounds, self.props = [], {}, [], []
        self.floors = []                  # 额外的可走面 (多边形, 高)：石台、铺石

    # ---- 变换 ----
    @contextmanager
    def at(self, x=0, y=0, z=0, rot=0, tilt=0, roll=0, sc=1, mx=1):
        """rot 绕 z（度，逆时针），tilt 绕 x，roll 绕 y；mx=-1 沿 x 镜像。"""
        old = self.M
        a, b, c = (math.radians(v) for v in (rot, tilt, roll))
        Rz = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
        Rx = np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
        Ry = np.array([[math.cos(c), 0, math.sin(c)], [0, 1, 0], [-math.sin(c), 0, math.cos(c)]])
        T = np.eye(4)
        T[:3, :3] = Rz @ Rx @ Ry @ np.diag([mx * sc, sc, sc])
        T[:3, 3] = (x, y, z)
        self.M = old @ T
        try:
            yield self
        finally:
            self.M = old

    @contextmanager
    def obj(self, name, pivot, kind=None, axis=(0, 0, 1), amount=0, seconds=1.0, on='loop'):
        """活动件：单独成对象，pivot 是局部坐标的转轴原点；axis 用 Blender 局部坐标。"""
        self.pivots[name] = self.w(pivot)
        if kind:
            d = self.d(axis)
            self.movers.append(dict(object=name, kind=kind, axis=[round(float(d[0]), 4), round(float(d[2]), 4), round(float(d[1]), 4)],
                                    amount=amount, seconds=seconds, on=on))
        old, self.cur = self.cur, name
        try:
            yield self
        finally:
            self.cur = old

    def w(self, p):
        return self.M[:3, :3] @ np.asarray(p, float) + self.M[:3, 3]

    def d(self, v):
        return unit(self.M[:3, :3] @ np.asarray(v, float))

    def put(self, other, x=0, y=0, z=0, rot=0, sc=1, b=None, tilt=0, roll=0, mx=1):
        """把另一个 Geo 当部件复制进来（连同碰撞体、灯、点位）。"""
        with self.at(x, y, z, rot, tilt, roll, sc, mx):
            R, t = self.M[:3, :3], self.M[:3, 3]
            flip = np.linalg.det(R) < 0
            Rn = R / abs(np.linalg.det(R)) ** (1 / 3)
            for o, mat, P, N, UV, C, bake in other.b:
                P2, N2, UV2, C2 = P @ R.T + t, N @ Rn.T, UV, C.copy()
                if b is not None:
                    C2[..., 2] = b
                if flip:
                    P2, N2, UV2, C2 = P2[:, ::-1], N2[:, ::-1], UV2[:, ::-1], C2[:, ::-1]
                self.b.append((self.cur or o, mat, P2, N2, UV2, C2, bake))
            for poly, z0, z1, tag in other.solids:
                self.solid(poly, z0, z1, tag)
            for p, col, rng, kind in other.lamps:
                self.lamp(p, col, rng * (sc if sc > .7 else .7), kind)
            fc = lambda y: (math.sin(math.radians(y)), math.cos(math.radians(y)))
            for q in other.spots:
                self.spot(q['id'], q['kind'], q['name'], q['pos'], fc(q['yaw']))
            for q in other.stands:
                self.stand(q['pos'], fc(q['yaw']), q['pose'], q['who'])
            for q in other.props:
                self.prop(q['id'], q['pos'], fc(q['yaw']), q['scale'] * sc)
            for q in other.floors:
                self.floor(q[0], q[1])
            for k, v in other.pivots.items():
                self.pivots[k] = self.w(v)
            for q in other.movers:
                a = q['axis']
                d = self.d((a[0], a[2], a[1]))
                self.movers.append(dict(q, axis=[round(float(d[0]), 4), round(float(d[2]), 4), round(float(d[1]), 4)]))

    # ---- 登记 ----
    def solid(self, poly, z0, z1, tag=''):
        q = np.array([self.w((p[0], p[1], 0))[:2] for p in poly])
        s = self.M[2, 2]
        self.solids.append((ccw(q), z0 * s + self.M[2, 3], z1 * s + self.M[2, 3], tag))

    def sbox(self, x, y, w, d, z0, z1, rot=0, tag=''):
        c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        self.solid([(x + a * c - b * s, y + a * s + b * c) for a, b in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))], z0, z1, tag)

    def scyl(self, x, y, r, z0, z1, n=8, tag=''):
        self.solid([(x + r * math.cos(2 * math.pi * (i + .5) / n), y + r * math.sin(2 * math.pi * (i + .5) / n)) for i in range(n)], z0, z1, tag)

    def floor(self, poly, z):
        q = np.array([self.w((p[0], p[1], z)) for p in poly])
        self.floors.append((ccw(q[:, :2]), float(q[:, 2].mean())))

    def sound(self, kind, p, radius):
        self.sounds.append(dict(kind=kind, pos=self.w(p), radius=radius))

    def lamp(self, p, color='#FFD9A0', rng=6, kind='lantern'):
        self.lamps.append((self.w(p) if self.cur != '_' else p, color, rng, kind))

    def yaw(self, f):
        d = self.d((f[0], f[1], 0))
        return round(math.degrees(math.atan2(d[0], d[1])) % 360, 1)

    def spot(self, id, kind, name, p, face=(0, -1)):
        self.spots.append(dict(id=id, kind=kind, name=name, pos=self.w(p), yaw=self.yaw(face)))

    def stand(self, p, face=(0, -1), pose='stand', who='any'):
        self.stands.append(dict(pos=self.w(p), yaw=self.yaw(face), pose=pose, who=who))

    def prop(self, id, p, face=(0, -1), scale=1.0):
        self.props.append(dict(id=id, pos=self.w(p), yaw=self.yaw(face), scale=scale))

    # ---- 加面 ----
    def add(self, mat, V, UV=None, N=None, ao=1., sway=0., b=None, bake=True, two=False, uvr=None):
        V = np.asarray(V, float)
        if V.ndim == 2:
            V = V[None]
        m, k = V.shape[:2]
        main, _, sub = mat.partition(':')
        if N is None:
            n = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]) if k == 3 else np.cross(V[:, 2] - V[:, 0], V[:, 3] - V[:, 1])
            N = np.repeat(unit(n)[:, None], k, 1)
        R, t = self.M[:3, :3], self.M[:3, 3]
        det = np.linalg.det(R)
        P = V @ R.T + t
        Nw = N @ (R / abs(det) ** (1 / 3)).T
        if UV is None:
            UV = self._uv(main, sub, V, N, P, k)
        C = np.empty((m, k, 3))
        C[..., 0] = ao
        C[..., 1] = sway
        C[..., 2] = self.rng.random() if b is None else b
        if det < 0:
            P, Nw, UV, C = P[:, ::-1], Nw[:, ::-1], UV[:, ::-1], C[:, ::-1]
        if two and main != 'leaf':                  # 双面薄片：两面各让开半毫米，不共面；镂空材质本来就双面渲染，不加
            g = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
            g = unit(g)[:, None] * .0005
            self.b.append((self.cur, main, P[:, ::-1] - g, -Nw[:, ::-1], UV[:, ::-1], C[:, ::-1], bake))
            P = P + g
        self.b.append((self.cur, main, P, Nw, UV, C, bake))

    def _uv(self, main, sub, V, N, P, k):
        m = len(V)
        if main == 'trim':
            return self._strip(V, sub)
        if main in TILE:
            if main in WORLD_UV:
                X, nn, off = P, np.abs(N @ self.M[:3, :3].T).mean(1), np.zeros(2)
            else:
                X, nn, off = V, np.abs(N).mean(1), self.rng.random(2)
            ax = np.where(nn[:, 2] >= (1.35 * nn[:, :2].max(1) if main == 'rock' else .6 * nn.max(1)), 2, np.where(nn[:, 0] > nn[:, 1], 0, 1))
            uv = np.empty((m, k, 2))
            for a, (i, j) in {2: (0, 1), 0: (1, 2), 1: (0, 2)}.items():
                s = ax == a
                uv[s] = X[s][..., [i, j]]
            return uv / (TILE[main] * (2.4 if sub == 'b' else 1)) + off        # rock:b 单块大石，纹理放大，别像垒起来的
        r = RECTS.get(main + ':' + sub)
        if r is None:
            r = (0, 0, 1, 1)
        u0, v0, u1, v1 = r
        if main != 'leaf':
            return self.rect_uv(V.reshape(m, k, 3), N.mean(1), r)
        if k == 4:
            return np.broadcast_to(np.array([(u0, v0), (u1, v0), (u1, v1), (u0, v1)]), (m, 4, 2)).copy()
        return np.broadcast_to(np.array([((u0 + u1) / 2, (v0 + v1) / 2)] * k), (m, k, 2)).copy()

    @staticmethod
    def rect_uv(V, n, r):
        """从正面看过去，左下角对 (u0,v0)：招牌、窗、灯面不会倒也不会镜像。"""
        n = unit(n)
        up = np.where(np.abs(n[:, 2:]) > .95, [[0, 1., 0]], [[0, 0, 1.]])
        R = unit(np.cross(up, n))
        U = np.cross(n, R)
        a, b = np.einsum('mkc,mc->mk', V, R), np.einsum('mkc,mc->mk', V, U)
        f = lambda t: (t - t.min(1, keepdims=True)) / np.maximum(np.ptp(t, axis=1)[:, None], 1e-9)
        return np.stack([r[0] + f(a) * (r[2] - r[0]), r[1] + f(b) * (r[3] - r[1])], -1)

    def _strip(self, V, name):
        """每个面：长边沿条带方向，短边横跨条带；比条带窄就随机错位，比条带宽就拉满。"""
        v0, v1, hs = STRIPS[name]
        e1, e2 = V[:, 1] - V[:, 0], V[:, -1] - V[:, 0]
        l1, l2 = np.linalg.norm(e1, axis=1), np.linalg.norm(e2, axis=1)
        n = unit(np.cross(e1, e2))
        U = unit(np.where((l1 >= l2)[:, None], e1, e2))
        W = np.cross(n, U)
        d = V - V[:, :1]
        a, b = np.einsum('mkc,mc->mk', d, U), np.einsum('mkc,mc->mk', d, W)
        lo = b.min(1, keepdims=True)
        h = b.max(1, keepdims=True) - lo
        off = self.rng.random((len(V), 1))
        v = np.where(h < hs, (b - lo + off * (hs - h)) / hs, (b - lo) / np.maximum(h, 1e-9))
        return np.stack([a / TRIM_U + self.rng.random((len(V), 1)), v0 + v * (v1 - v0)], -1)

    def quad(self, mat, q0, q1, q2, q3, **kw):
        self.add(mat, np.array([[q0, q1, q2, q3]], float), **kw)

    def soft(self, mat, grids, **kw):
        """几张 [nu,nv,3] 面片拼成一体，同一位置的法线一起平滑。grids: (G, flip, ao)"""
        Qs, Us, As = [], [], []
        T = TILE.get(mat.partition(':')[0], 1.)
        for G, flip, ao in grids:
            G = np.asarray(G, float)
            nu, nv = G.shape[:2]
            a, b = np.meshgrid(np.arange(nu - 1), np.arange(nv - 1), indexing='ij')
            du = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=2).max(1))])
            dv = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G, axis=1), axis=2).max(0))])
            if mat.startswith('trim:'):
                v0, v1, hs = STRIPS[mat[5:]]
                w = 1 - np.abs(1 - 2 * dv / max(dv[-1], 1e-9))
                uu = np.stack(np.meshgrid(du / TRIM_U, v0 + (v1 - v0) * w * min(1, dv[-1] / 2 / hs), indexing='ij'), -1)
            elif mat in RECTS:
                r = RECTS[mat]
                uu = np.stack(np.meshgrid(r[0] + (r[2] - r[0]) * du / max(du[-1], 1e-9), r[1] + (r[3] - r[1]) * dv / max(dv[-1], 1e-9), indexing='ij'), -1)
            else:
                uu = np.stack(np.meshgrid(du, dv, indexing='ij'), -1) / T
            A = np.broadcast_to(np.asarray(1. if ao is None else ao, float), (nu, nv))
            pick = lambda X: np.stack([X[a, b], X[a + 1, b], X[a + 1, b + 1], X[a, b + 1]], 2).reshape((-1, 4) + X.shape[2:])
            q, u, o = pick(G), pick(uu), pick(A)
            if flip:
                q, u, o = q[:, ::-1], u[:, ::-1], o[:, ::-1]
            Qs.append(q)
            Us.append(u)
            As.append(o)
        Q, U, A = map(np.concatenate, (Qs, Us, As))
        nf = np.cross(Q[:, 2] - Q[:, 0], Q[:, 3] - Q[:, 1])
        ok = np.linalg.norm(nf, axis=1) > 1e-10
        Q, U, A, nf = Q[ok], U[ok], A[ok], nf[ok]
        _, iv = np.unique(np.round(Q.reshape(-1, 3) * 2e4).astype(np.int64), axis=0, return_inverse=True)
        iv = iv.reshape(-1)
        acc = np.zeros((iv.max() + 1, 3))
        np.add.at(acc, iv, np.repeat(nf, 4, 0))
        self.add(mat, Q, UV=U, N=unit(acc)[iv].reshape(-1, 4, 3), ao=A * kw.pop('ao', 1.), **kw)

    def poly(self, mat, pts, **kw):
        """平面多边形（可凹），逆时针朝外。"""
        p = np.asarray(pts, float)
        n = np.zeros(3)
        for i in range(len(p)):
            n += np.cross(p[i - 1] - p[0], p[i] - p[0])
        n = unit(n)
        f = frame(n) if abs(n[2]) < .999 else np.stack([n, [1., 0, 0], np.cross(n, [1., 0, 0])], 1)
        q = np.stack([p @ f[:, 1], p @ f[:, 2]], 1)
        t = tris_of(q)
        T = p[t]
        bad = np.einsum('ij,j->i', np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), n) < 0
        t[bad] = t[bad][:, ::-1]
        uv = kw.pop('uvfn', None)
        if uv is not None:
            kw['UV'] = uv(p)[t]
        elif mat.startswith('trim:'):               # 整块多边形一起展开，三角之间不断纹
            e = np.roll(p, -1, 0) - p
            U = unit(e[np.argmax(np.linalg.norm(e, axis=1))])
            a, b = p @ U, p @ np.cross(n, U)
            v0, v1, hs = STRIPS[mat[5:]]
            h = b.max() - b.min()
            v = (b - b.min() + self.rng.random() * (hs - h)) / hs if h < hs else (b - b.min()) / max(h, 1e-9)
            kw['UV'] = np.stack([a / TRIM_U + self.rng.random(), v0 + v * (v1 - v0)], 1)[t]
        elif mat in RECTS:
            kw['UV'] = self.rect_uv(p[None], n[None], RECTS[mat])[0][t]
        self.add(mat, p[t], **kw)

    def box(self, mat, c, size, bev=None, skip='', R=None, faces=None, hole='', **kw):
        """倒角盒。skip 用 xXyYzZ 去掉看不见的面（小写负向），hole 只去掉面、棱照样倒；faces 可给某面换材质 {'Z': 'moss'}。"""
        h = np.asarray(size, float) / 2
        c = np.asarray(c, float)
        if bev is None:
            m = float(min(size))
            bev = min(.04, max(.01, m * .08)) if m >= .1 else 0
        bev = min(bev, float(h.min()) * .8)
        names = [('x', 'X'), ('y', 'Y'), ('z', 'Z')]
        has = {(a, s): names[a][(s + 1) // 2] not in skip for a in range(3) for s in (-1, 1)}

        def pt(a, sg):
            v = np.empty(3)
            for i in range(3):
                v[i] = sg[i] * (h[i] if i == a or not has[(i, sg[i])] else h[i] - bev)
            return v
        groups = {}

        def push(m2, q):
            q = np.array(q)
            n = np.cross(q[1] - q[0], q[2] - q[0])
            if n @ q.mean(0) < 0:
                q = q[::-1]
            groups.setdefault((m2, len(q)), []).append(q)
        for a in range(3):
            i, j = (a + 1) % 3, (a + 2) % 3
            for s in (-1, 1):
                if not has[(a, s)] or names[a][(s + 1) // 2] in hole:
                    continue
                q = []
                for si, sj in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    sg = [0, 0, 0]
                    sg[a], sg[i], sg[j] = s, si, sj
                    q.append(pt(a, sg))
                push((faces or {}).get(names[a][(s + 1) // 2], mat), q)
        if bev > 0:
            for a in range(3):                      # 棱（沿 a 方向）
                i, j = (a + 1) % 3, (a + 2) % 3
                for si in (-1, 1):
                    for sj in (-1, 1):
                        if has[(i, si)] and has[(j, sj)]:
                            lo, hi = [0, 0, 0], [0, 0, 0]
                            lo[a], hi[a] = -1, 1
                            lo[i] = hi[i] = si
                            lo[j] = hi[j] = sj
                            push(mat, [pt(i, lo), pt(i, hi), pt(j, hi), pt(j, lo)])
            for sx in (-1, 1):
                for sy in (-1, 1):
                    for sz in (-1, 1):
                        sg = (sx, sy, sz)
                        if all(has[(a, sg[a])] for a in range(3)):
                            push(mat, [pt(0, sg), pt(1, sg), pt(2, sg)])
        kw.setdefault('b', self.rng.random())
        for (m2, _), q in groups.items():
            q = np.array(q)
            self.add(m2, (q if R is None else q @ np.asarray(R).T) + c, **kw)

    def beam(self, mat, p0, p1, w, h, bev=None, ends=True, up=(0, 0, 1), **kw):
        """方料：沿 p0→p1，四条长棱倒角。w 横宽，h 高。"""
        p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
        F = frame(p1 - p0, up)
        m = min(w, h)
        if bev is None:
            bev = min(.03, max(.008, m * .1)) if m >= .09 else 0
        a, b = w / 2, h / 2
        if bev > 0:
            sec = [(-a + bev, -b), (a - bev, -b), (a, -b + bev), (a, b - bev), (a - bev, b), (-a + bev, b), (-a, b - bev), (-a, -b + bev)]
        else:
            sec = [(-a, -b), (a, -b), (a, b), (-a, b)]
        sec = np.array(sec)
        r = sec[:, :1] * F[:, 1] + sec[:, 1:] * F[:, 2]
        A, B = p0 + r, p1 + r
        n = len(sec)
        idx = np.arange(n)
        jdx = (idx + 1) % n
        kw.setdefault('b', self.rng.random())
        self.add(mat, np.stack([A[idx], B[idx], B[jdx], A[jdx]], 1)[:, ::-1], **kw)
        if ends:
            self.poly(mat, A[::-1] if (np.cross(A[1] - A[0], A[2] - A[1]) @ F[:, 0]) > 0 else A, **kw)
            self.poly(mat, B if (np.cross(B[1] - B[0], B[2] - B[1]) @ F[:, 0]) > 0 else B[::-1], **kw)

    def grid(self, mat, G, su=True, sv=True, cu=False, cv=False, flip=False, uv=None, along='u', **kw):
        """参数曲面：G[nu,nv,3]，面朝 dU×dV。su/sv 可为布尔或逐行布尔（False = 该行折线）；cu/cv 闭合。"""
        G = np.asarray(G, float)
        nu, nv = G.shape[:2]
        iu = np.arange(nu if cu else nu - 1)
        iv = np.arange(nv if cv else nv - 1)
        a, b = np.meshgrid(iu, iv, indexing='ij')
        a2, b2 = (a + 1) % nu, (b + 1) % nv
        Q = np.stack([G[a, b], G[a2, b], G[a2, b2], G[a, b2]], 2)
        nf = np.cross(Q[:, :, 2] - Q[:, :, 0], Q[:, :, 3] - Q[:, :, 1])
        ln = np.linalg.norm(nf, axis=-1, keepdims=True)
        mu, mv = nf.shape[:2]
        SU = np.broadcast_to(np.asarray(su, bool), (nu,)) if np.ndim(su) else np.full(nu, bool(su))
        SV = np.broadcast_to(np.asarray(sv, bool), (nv,)) if np.ndim(sv) else np.full(nv, bool(sv))
        cn = np.empty((mu, mv, 4, 3))
        for c, (du, dv) in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
            acc = nf.copy()
            ui, vi = (iu + du) % nu, (iv + dv) % nv
            ou, ov = (-1 if du == 0 else 1), (-1 if dv == 0 else 1)
            nbu = np.roll(nf, -ou, 0) * SU[ui][:, None, None]
            if not cu:
                nbu[0 if du == 0 else -1] = 0
            acc2 = acc + nbu
            nbv = np.roll(acc2, -ov, 1) * SV[vi][None, :, None]
            if not cv:
                nbv[:, 0 if dv == 0 else -1] = 0
            cn[:, :, c] = acc2 + nbv
        cn = unit(cn)
        if uv is None:
            du_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.concatenate([G, G[:1]]) if cu else G, axis=0), axis=2).max(1))])
            dv_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.concatenate([G, G[:, :1]], 1) if cv else G, axis=1), axis=2).max(0))])
            main, _, sub = mat.partition(':')
            if main == 'trim':
                v0, v1, hs = STRIPS[sub]
                L, W, cl = (du_, dv_, cv) if along == 'u' else (dv_, du_, cu)
                w = W / max(W[-1], 1e-9)
                if cl:
                    w = 1 - np.abs(1 - 2 * w)
                    w = w * min(1, W[-1] / 2 / hs)
                elif W[-1] < hs:
                    w = w * W[-1] / hs + self.rng.random() * (1 - W[-1] / hs)
                l = L / TRIM_U + self.rng.random()
                vv = v0 + w * (v1 - v0)
                uu = (np.stack(np.meshgrid(l, vv, indexing='ij'), -1) if along == 'u' else np.stack(np.meshgrid(vv, l, indexing='ij')[::-1], -1))
            elif main in TILE:
                uu = np.stack(np.meshgrid(du_, dv_, indexing='ij'), -1) / TILE[main] + self.rng.random(2)
            else:
                r = RECTS.get(mat, (0, 0, 1, 1))
                fu, fv = du_ / max(du_[-1], 1e-9), dv_ / max(dv_[-1], 1e-9)
                uu = np.stack(np.meshgrid(r[0] + fu * (r[2] - r[0]), r[1] + fv * (r[3] - r[1]), indexing='ij'), -1)
        else:
            uu = np.asarray(uv, float)
            if cu and len(uu) == nu:
                uu = np.concatenate([uu, uu[:1]])
            if cv and uu.shape[1] == nv:
                uu = np.concatenate([uu, uu[:, :1]], 1)
        UV = np.stack([uu[a, b], uu[a + 1, b], uu[a + 1, b + 1], uu[a, b + 1]], 2)
        for key in ('ao', 'sway'):
            if key in kw and np.ndim(kw[key]) == 2:
                g = np.asarray(kw[key], float)
                kw[key] = np.stack([g[a, b], g[a2, b], g[a2, b2], g[a, b2]], 2).reshape(-1, 4)
        ok = (ln[..., 0] > 1e-10).reshape(-1)
        Q, cn, UV = Q.reshape(-1, 4, 3)[ok], cn.reshape(-1, 4, 3)[ok], UV.reshape(-1, 4, 2)[ok]
        for key in ('ao', 'sway'):
            if key in kw and np.ndim(kw[key]) == 2:
                kw[key] = kw[key][ok]
        if flip:
            Q, cn, UV = Q[:, ::-1], -cn[:, ::-1], UV[:, ::-1]
            for key in ('ao', 'sway'):
                if key in kw and np.ndim(kw[key]) == 2:
                    kw[key] = kw[key][:, ::-1]
        self.add(mat, Q, UV=UV, N=cn, **kw)

    def tube(self, mat, pts, r, n=8, cap=(True, True), flat=False, ph=0, sq=1., **kw):
        """沿折线的管子；r 可逐点；sq 竖向压扁。"""
        P = np.asarray(pts, float)
        r = np.broadcast_to(np.asarray(r, float), (len(P),))
        T = unit(np.gradient(P, axis=0))
        F = frame(T[0])
        y, z = F[:, 1], F[:, 2]
        rings = []
        a = 2 * np.pi * np.arange(n) / n + ph
        for i in range(len(P)):
            y = unit(y - T[i] * (y @ T[i]))
            z = np.cross(T[i], y)
            rings.append(P[i] + r[i] * (np.cos(a)[:, None] * y + np.sin(a)[:, None] * z * sq))
        G = np.array(rings)
        self.grid(mat, G, sv=not flat, cv=True, flip=True, **kw)
        kw = {k: v for k, v in kw.items() if k not in ('uv', 'along')}
        for e, on in ((0, cap[0]), (-1, cap[1])):
            if on and r[e] > 1e-3:
                self.poly(mat, G[e][::-1] if e == 0 else G[e], **{k: (float(np.mean(v)) if np.ndim(v) else v) for k, v in kw.items()})

    def cyl(self, mat, p0, p1, r0, r1=None, n=10, cap=(True, True), rings=1, **kw):
        t = np.linspace(0, 1, rings + 1)[:, None]
        p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
        r1 = r0 if r1 is None else r1
        self.tube(mat, p0 + (p1 - p0) * t, r0 + (r1 - r0) * t[:, 0], n, cap, **kw)

    def lathe(self, mat, prof, n=12, flat=False, ph=0, ang=32, sx=1., sy=1., **kw):
        """回转体，prof = [(r, z)...] 由下往上；flat=True 做六角/八角棱面。"""
        prof = np.asarray(prof, float)
        a = 2 * np.pi * np.arange(n) / n + ph
        G = np.stack([prof[:, :1] * np.cos(a) * sx, prof[:, :1] * np.sin(a) * sy, np.repeat(prof[:, 1:], n, 1)], -1)
        d = unit(np.diff(prof, axis=0))
        sm = np.zeros(len(prof), bool)
        sm[1:-1] = np.einsum('ij,ij->i', d[:-1], d[1:]) > math.cos(math.radians(ang))
        self.grid(mat, G, su=sm, sv=not flat, cv=True, flip=True, along=kw.pop('along', 'v'), **kw)

    def sweep(self, mat, path, sec, up=(0, 0, 1), closed=False, ends=True, scale=None, su=True, flip=False, ups=None, **kw):
        """截面 sec[(横, 竖)] 沿 path 扫掠；截面逆时针（从前进方向看过去右手系）。"""
        P = np.asarray(path, float)
        sec = np.asarray(sec, float)
        T = unit(np.gradient(P, axis=0))
        rows = []
        for i in range(len(P)):
            F = frame(T[i], up if ups is None else ups[i])
            s = 1 if scale is None else scale[i]
            rows.append(P[i] + s * (sec[:, :1] * F[:, 1] + sec[:, 1:] * F[:, 2]))
        G = np.array(rows)
        self.grid(mat, G, su=su, sv=False, cv=closed, flip=not flip, **kw)
        if closed and ends:
            kw = {k: v for k, v in kw.items() if k not in ('uv', 'along')}
            for e in (0, -1):
                c = G[e]
                n = np.zeros(3)
                for k in range(len(c)):
                    n += np.cross(c[k - 1] - c[0], c[k] - c[0])
                want = -T[0] if e == 0 else T[-1]
                self.poly(mat, c if n @ want > 0 else c[::-1], **kw)

    def slab(self, mat, poly, z0, z1, bev=.015, top=None, sides=True, topz=None, **kw):
        """板石：多边形顶面 + 倒角 + 侧面，不做底。"""
        p = ccw(poly)
        q = inset(p, bev) if bev > 0 else p
        n = len(p)
        kw.setdefault('b', self.rng.random())
        A = np.column_stack([q, np.full(n, z1)])
        self.poly(top or mat, A, **kw)
        B = np.column_stack([p, np.full(n, z1 - bev * .8 if sides else z0)])
        D = np.column_stack([p, np.full(n, z0)])
        i, j = np.arange(n), (np.arange(n) + 1) % n
        if bev > 0:
            self.add(mat, np.stack([B[i], B[j], A[j], A[i]], 1), **kw)
        if sides:
            self.add(mat, np.stack([D[i], D[j], B[j], B[i]], 1), **kw)

    def extrude(self, mat, outline, t, bev=0, back=True, face=None, **kw):
        """xz 平面的轮廓沿 y 拉伸厚 t，正面朝 -y（用于牌匾、饰板、剪影件）。"""
        p = ccw(outline)
        n = len(p)
        q = inset(p, bev) if bev > 0 else p
        F = np.column_stack([q[:, 0], np.full(n, -t / 2), q[:, 1]])
        S0 = np.column_stack([p[:, 0], np.full(n, -t / 2 + bev), p[:, 1]])
        S1 = np.column_stack([p[:, 0], np.full(n, t / 2), p[:, 1]])
        i, j = np.arange(n), (np.arange(n) + 1) % n
        kw.setdefault('b', self.rng.random())
        self.poly(face or mat, F, **kw)
        if bev > 0:
            self.add(mat, np.stack([S0[i], S0[j], F[j], F[i]], 1), **kw)
        self.add(mat, np.stack([S1[i], S1[j], S0[j], S0[i]], 1), **kw)
        if back:
            self.poly(mat, S1[::-1], **kw)

    def sheet(self, mat, w, h, two=True, sway=0., n=(1, 1), bow=0., **kw):
        """局部 xz 平面的薄片（布、纸），正面朝 -y，原点在上边中点，往下垂。"""
        nu, nv = n[0] + 1, n[1] + 1
        x = np.linspace(-w / 2, w / 2, nu)
        z = np.linspace(-h, 0, nv)
        X, Z = np.meshgrid(x, z, indexing='ij')
        Y = bow * np.sin(np.pi * (-Z / max(h, 1e-6))) * np.cos(X / max(w, 1e-6) * 5)
        sw = np.broadcast_to(sway * (-Z / h), X.shape)
        self.grid(mat, np.stack([X, Y, Z], -1), sway=sw.copy(), **kw)
        if two:
            uv = None
            G = np.stack([X, Y + .004, Z], -1)
            self.grid(mat, G, flip=True, sway=sw.copy(), uv=uv, **kw)

    def cards(self, mat, P, R, U, N=None, ao=1., sway=(0., 0.), b=None, two=False):
        """一批叶片卡：中心 P，半宽 R，半高 U；sway = (下缘, 上缘)。"""
        P, R, U = (np.asarray(a, float) for a in (P, R, U))
        V = np.stack([P - R - U, P + R - U, P + R + U, P - R + U], 1)
        m = len(V)
        if N is not None:
            N = np.asarray(N, float)
            if N.ndim == 2:
                N = np.repeat(N[:, None], 4, 1)
        sw = np.empty((m, 4))
        s0, s1 = (np.broadcast_to(np.asarray(s, float), (m,)) for s in sway)
        sw[:, 0] = sw[:, 1] = s0
        sw[:, 2] = sw[:, 3] = s1
        ao = np.asarray(ao, float)
        if ao.ndim == 1:
            ao = np.repeat(ao[:, None], 4, 1)
        bb = self.rng.random((m, 1)) if b is None else b
        self.add(mat, V, N=N, ao=ao, sway=sw, b=bb, bake=False, two=two)

    # ---- 岩石 ----
    def rock(self, c, r, seed=0, detail=1, moss=0., mat='rock:b', cuts=7, sink=.25, rot=None):
        """大块面的石头：细分二十面体被若干平面削平；moss>0 时朝上的面换青苔。"""
        rng = np.random.default_rng(seed)
        V, F = ico(detail)
        V = V.copy()
        for _ in range(cuts):
            n = unit(rng.normal(size=3) * (1, 1, .8))
            d = rng.uniform(.62, .86)
            h = V @ n
            over = h > d
            V[over] -= np.outer(h[over] - d, n)
        V *= 1 + .05 * rng.normal(size=(len(V), 1))
        V = V * np.asarray(r, float)
        a = rng.uniform(0, 6.28) if rot is None else math.radians(rot)
        ca, sa = math.cos(a), math.sin(a)
        V = V @ np.array([[ca, sa, 0], [-sa, ca, 0], [0, 0, 1]])
        V[:, 2] = np.maximum(V[:, 2], -np.asarray(r)[2] * .55)
        V = V + np.asarray(c, float) + (0, 0, np.asarray(r)[2] * (.55 - sink))
        T = V[F]
        n = unit(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]))
        keep = ~((n[:, 2] < -.8) | (T[:, :, 2].max(1) < c[2] - .25))
        T, n = T[keep], n[keep]
        up = n[:, 2] > (1.01 - moss * .55) if moss > 0 else np.zeros(len(n), bool)
        b = rng.random()
        lo = c[2]
        ao = np.clip(.72 + .28 * (T[..., 2] - lo) / max(np.asarray(r)[2] * .8, .1), .66, 1)
        if (~up).any():
            q, uv = (T - np.asarray(c, float)) / np.asarray(r, float), None
            if mat == 'rock:b':                              # 按所在方位整片投影，相邻的面纹理接得上
                w = np.abs(q.mean(1))
                ax = np.where(n[:, 2] > .8, 2, np.where(w[:, 0] > w[:, 1], 0, 1))
                uv = np.empty(T.shape[:2] + (2,))
                for k_, ij in ((2, [0, 1]), (0, [1, 2]), (1, [0, 2])):
                    uv[ax == k_] = T[ax == k_][..., ij]
                uv = (uv / (TILE['rock'] * 2.4) + self.rng.random(2))[~up]
            self.add(mat, T[~up], UV=uv, ao=ao[~up], b=b)
        if up.any():
            self.add('moss', T[up], ao=ao[up], b=b)


_ico = {}


def ico(d):
    if d in _ico:
        return _ico[d]
    if d == 0:
        t = (1 + 5 ** .5) / 2
        V = unit(np.array([(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)], float))
        F = np.array([(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
                      (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)])
    else:
        V0, F0 = ico(d - 1)
        V, mid, F = list(V0), {}, []

        def m(a, b):
            k = (min(a, b), max(a, b))
            if k not in mid:
                mid[k] = len(V)
                V.append(unit(V0[a] + V0[b]))
            return mid[k]
        for a, b, c in F0:
            x, y, z = m(a, b), m(b, c), m(c, a)
            F += [(a, x, z), (b, y, x), (c, z, y), (x, y, z)]
        V, F = np.array(V), np.array(F)
    _ico[d] = (V, F)
    return _ico[d]


# ---- 汇总成三角面 ----
def triangles(batches):
    """每个 (对象, 材质) 汇总成三角面数组：P N UV C，形状 [n,3,*]。"""
    out = {}
    for o, mat, P, N, UV, C, bake in batches:
        if P.shape[1] == 4:
            d02 = np.linalg.norm(P[:, 0] - P[:, 2], axis=1)
            d13 = np.linalg.norm(P[:, 1] - P[:, 3], axis=1)
            s = d02 <= d13 + 1e-6
            i1 = np.where(s[:, None], [[0, 1, 2]], [[0, 1, 3]])
            i2 = np.where(s[:, None], [[0, 2, 3]], [[1, 2, 3]])
            r = np.arange(len(P))[:, None]
            parts = [[A[r, i] for A in (P, N, UV, C)] for i in (i1, i2)]
            P, N, UV, C = (np.concatenate([a, b]) for a, b in zip(*parts))
        ar = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1)
        ok = ar > 2e-7
        out.setdefault((o, mat), []).append((P[ok], N[ok], UV[ok], C[ok], np.full(int(ok.sum()), bake)))
    return {k: [np.concatenate(a) for a in zip(*v)] for k, v in out.items()}


_ctx = {}


def _ao_job(rng):
    """子进程：算一段采样点的遮蔽。"""
    a, b = rng
    bvh, S, N, D, dist = _ctx['bvh'], _ctx['S'], _ctx['N'], _ctx['D'], _ctx['dist']
    out = np.empty(b - a)
    cast = bvh.ray_cast
    for i in range(a, b):
        F = frame(N[i])
        W = D @ F.T
        o = Vector(S[i])
        occ = 0.
        for w in W:
            h = cast(o, Vector(w), dist)[3]
            if h is not None:
                occ += 1 - (h / dist) ** 1.5
        out[i - a] = occ / len(W)
    return out


def bake_ao(tri, skip_mats=('leaf', 'water', 'glass'), dist=1.7, rays=18, procs=4):
    """顶点环境光遮蔽：采样点稍微往面心和法线方向挪，免得插进地里的角变成黑点。"""
    import multiprocessing as mp
    from mathutils.bvhtree import BVHTree
    occl = np.concatenate([v[0] for k, v in tri.items() if k[1] not in skip_mats])
    n = len(occl)
    bvh = BVHTree.FromPolygons(occl.reshape(-1, 3).tolist(), np.arange(n * 3).reshape(-1, 3).tolist())
    keys, S, N = [], [], []
    for k, (P, Nn, UV, C, bake) in tri.items():
        if k[1] in skip_mats or not bake.any():
            continue
        c = P.mean(1, keepdims=True)
        g = unit(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]))[:, None]
        L = np.linalg.norm(P - c, axis=2, keepdims=True)
        s = P + (c - P) * np.minimum(.14, .16 / np.maximum(L, 1e-6)) + g * .012
        keys.append((k, bake))
        S.append(s[bake].reshape(-1, 3))
        N.append(np.broadcast_to(g, P.shape)[bake].reshape(-1, 3))
    S, N = np.concatenate(S), np.concatenate(N)
    q = np.round(np.concatenate([S / .02, N / .05], 1)).astype(np.int32)
    _, first, inv = np.unique(q, axis=0, return_index=True, return_inverse=True)
    i = np.arange(rays) + .5
    r, th = np.sqrt(i / rays), 2.399963 * i
    D = np.stack([np.sqrt(1 - r * r), r * np.cos(th), r * np.sin(th)], 1)    # frame 的 x 轴是法线
    _ctx.update(bvh=bvh, S=S[first], N=N[first], D=D, dist=dist)
    m = len(first)
    cuts = np.linspace(0, m, procs * 6 + 1).astype(int)
    jobs = list(zip(cuts[:-1], cuts[1:]))
    with mp.get_context('fork').Pool(procs) as pool:
        occ = np.concatenate(pool.map(_ao_job, jobs, chunksize=1))
    occ = occ[inv.reshape(-1)]
    a = 0
    for k, bake in keys:
        P, Nn, UV, C, _ = tri[k]
        m = int(bake.sum())
        o = occ[a:a + m * 3].reshape(m, 3)
        a += m * 3
        # 平滑面：同位置同法线的角取平均
        v = np.clip(1.06 - .62 * o ** .85, .55, 1)
        key = np.round(np.concatenate([P[bake] / .004, Nn[bake] / .04], 2)).astype(np.int64).reshape(-1, 6)
        _, iv = np.unique(key, axis=0, return_inverse=True)
        iv = iv.reshape(-1)
        s = np.bincount(iv, v.reshape(-1)) / np.bincount(iv)
        C[bake, :, 0] = np.clip(C[bake, :, 0] * s[iv].reshape(m, 3), .5, 1)
    return len(first)
