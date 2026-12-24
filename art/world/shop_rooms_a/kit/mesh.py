"""几何构建器：所有形体都直接写三角面、UV、法线和顶点色数据。坐标是 Blender 的（x 东、y 北、z 上），单位米。

皮肤（skin）写法：
  'white'   调色板里的颜色（材质 paint）      '!bulb'  同一张调色板，但用灯材质 lamp
  '@cola'   图集里的一块                      '#wood'  可平铺贴图材质，按米平铺
  '~glass'  玻璃等没有贴图细节的材质          '%sky'   整张贴图铺满这个面
"""
import math
import random
from contextlib import contextmanager

import numpy as np
from mathutils import Matrix, Vector
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from mathutils.bvhtree import BVHTree
from mathutils.geometry import tessellate_polygon

from .paint import METAL, pal_uv

V = Vector


class Part:
    def __init__(self, pivot=(0, 0, 0)):
        self.P, self.N, self.UV, self.M, self.G, self.B, self.K = [], [], [], [], [], [], []
        self.pivot = pivot

    @property
    def tris(self):
        return len(self.M)


class Skin:
    __slots__ = ('mat', 'kind', 'a', 'metal')

    def __init__(self, mat, kind, a, metal=False):
        self.mat, self.kind, self.a, self.metal = mat, kind, a, metal


class Builder:
    def __init__(self, seed=1):
        self.rng = random.Random(seed)
        self.parts = {}
        self.cur = 'V_0_0'
        self.T = Matrix.Identity(4)
        self.regions = {}      # 图集名字 -> (材质, uv 矩形)
        self.tiles = {}        # 平铺材质 -> 每张贴图铺多少米 (u, v)
        self.edge_of = {}      # 平铺材质倒角边用的调色板颜色
        self._skins = {}
        self.tally = {}        # 按标签统计面数
        self._tag = '其它'

    # ------------------------------------------------ 状态
    @contextmanager
    def at(self, x=0, y=0, z=0, rz=0, rx=0, ry=0, s=1):
        old = self.T
        m = Matrix.Translation((x, y, z))
        if rz:
            m = m @ Matrix.Rotation(math.radians(rz), 4, 'Z')
        if rx:
            m = m @ Matrix.Rotation(math.radians(rx), 4, 'X')
        if ry:
            m = m @ Matrix.Rotation(math.radians(ry), 4, 'Y')
        if s != 1:
            sx, sy, sz = (s, s, s) if isinstance(s, (int, float)) else s
            m = m @ Matrix.Diagonal((sx, sy, sz, 1))
        self.T = old @ m
        try:
            yield self
        finally:
            self.T = old

    @contextmanager
    def obj(self, name, pivot=(0, 0, 0)):
        old = self.cur
        self.cur = name
        if name not in self.parts:
            self.parts[name] = Part(tuple(pivot))
        try:
            yield self
        finally:
            self.cur = old

    @contextmanager
    def tag(self, name):
        old = self._tag
        self._tag = name
        try:
            yield self
        finally:
            self._tag = old

    def skin(self, s):
        if isinstance(s, Skin):
            return s
        k = self._skins.get(s)
        if k is None:
            c, r = s[0], s[1:]
            if c == '@':
                mat, uv = self.regions[r]
                k = Skin(mat, 'r', uv)
            elif c == '#':
                k = Skin(r, 't', self.tiles[r])
            elif c == '~':
                k = Skin(r, 'c', (.5, .5))
            elif c == '%':
                k = Skin(r, 'r', (0, 0, 1, 1))
            elif c == '!':
                k = Skin('lamp', 's', pal_uv(r), r in METAL)
            else:
                k = Skin('paint', 's', pal_uv(s), s in METAL)
            self._skins[s] = k
        return k

    def sub(self, s, x0, y0, x1, y1):
        """取图集某块里的一小块（0–1，y 向上）。"""
        k = self.skin(s)
        u0, v0, u1, v1 = k.a
        return Skin(k.mat, 'r', (u0 + (u1 - u0) * x0, v0 + (v1 - v0) * y0, u0 + (u1 - u0) * x1, v0 + (v1 - v0) * y1))

    # ------------------------------------------------ 最底层：一个面
    def face(self, pts, skin, t=None, uv=None, n=None, ga=None, hl=False, g=0., rb=None, k=1., off=(0, 0), convex=True):
        """pts 从正面看逆时针；t 每个角在渐变里的高度 0–1；uv 每个角在图集块里的位置 0–1；n 每个角的法线（局部）。"""
        sk = self.skin(skin)
        m = len(pts)
        P = [V(p) for p in pts]
        a = sk.a
        if sk.kind == 's':
            if hl:
                U = [(a[3], a[4])] * m
            else:
                if t is None:
                    t = [.7] * m
                U = [(a[0], a[1] + (a[2] - a[1]) * q) for q in t]
        elif sk.kind == 'r':
            uv = uv or ((0, 0), (1, 0), (1, 1), (0, 1))[:m]
            U = [(a[0] + (a[2] - a[0]) * q[0], a[1] + (a[3] - a[1]) * q[1]) for q in uv]
        elif sk.kind == 't':
            nn = (P[1] - P[0]).cross(P[2] - P[0])
            if nn.length < 1e-12:
                nn = (P[2] - P[0]).cross(P[-1] - P[0])
            ax = max(range(3), key=lambda i: abs(nn[i]))
            ab = [i for i in range(3) if i != ax]
            if ga in ab:
                ab = [ga, ab[0] if ab[1] == ga else ab[1]]
            U = [(p[ab[0]] / a[0] + off[0], p[ab[1]] / a[1] + off[1]) for p in P]
        else:
            U = [a] * m
        W = [self.T @ p for p in P]
        flip = self.T.determinant() < 0
        if n is None:
            nw = V((0, 0, 0))
            for i in range(m):
                p, q = W[i], W[(i + 1) % m]
                nw += V(((p.y - q.y) * (p.z + q.z), (p.z - q.z) * (p.x + q.x), (p.x - q.x) * (p.y + q.y)))
            if nw.length < 1e-14:
                return
            nw.normalize()
            if flip:
                nw = -nw
            NW = [nw] * m
        else:
            R = self.T.to_3x3().inverted_safe().transposed()
            NW = [(R @ V(q)).normalized() for q in n]
        G = [g(p) for p in P] if callable(g) else (g if isinstance(g, (list, tuple)) else [g] * m)
        if rb is None:
            rb = self.rng.random() if sk.mat == 'sign' else 0.
        if m == 3:
            tri = ((0, 1, 2),)
        elif convex:
            tri = [(0, i, i + 1) for i in range(1, m - 1)]
        else:
            tri = tessellate_polygon([P])
            c = (P[1] - P[0]).cross(P[2] - P[0])
            nl = V((0, 0, 0))
            for i in range(m):
                p, q = P[i], P[(i + 1) % m]
                nl += V(((p.y - q.y) * (p.z + q.z), (p.z - q.z) * (p.x + q.x), (p.x - q.x) * (p.y + q.y)))
            tri = [q if (P[q[1]] - P[q[0]]).cross(P[q[2]] - P[q[0]]).dot(nl) > 0 else (q[0], q[2], q[1]) for q in tri]
        part = self.parts.get(self.cur)
        if part is None:
            part = self.parts[self.cur] = Part()
        for q in tri:
            if flip:
                q = (q[0], q[2], q[1])
            pa, pb, pc = W[q[0]], W[q[1]], W[q[2]]
            if (pb - pa).cross(pc - pa).length < 2e-9:
                continue
            for i in q:
                part.P.append(tuple(W[i])); part.N.append(tuple(NW[i])); part.UV.append(U[i]); part.G.append(G[i])
            part.M.append(sk.mat); part.B.append(rb); part.K.append(k)
            self.tally[self._tag] = self.tally.get(self._tag, 0) + 1

    def quad(self, a, b, c, d, skin, **k):
        self.face((a, b, c, d), skin, **k)

    # ------------------------------------------------ 盒子
    def box(self, x0, y0, z0, x1, y1, z1, skin, bev=0., skip='', edge=None, g=0., rb=None, ga=None, k=1., **sides):
        """倒角盒。skip 用 n s e w t b 去掉看不见的面；sides 可给 top/south/north/east/west/bottom 单独的皮肤。"""
        if x1 < x0: x0, x1 = x1, x0
        if y1 < y0: y0, y1 = y1, y0
        if z1 < z0: z0, z1 = z1, z0
        sk = self.skin(skin)
        dims = (x1 - x0, y1 - y0, z1 - z0)
        if ga is None:
            ga = max(range(3), key=lambda i: dims[i])
        off = (self.rng.random(), self.rng.random()) if sk.kind == 't' else (0, 0)
        b = min(bev, min(dims) * .45)
        i = {c: (0. if c in skip else b) for c in 'nsewtb'}
        X0, X1, Y0, Y1, Z0, Z1 = x0 + i['w'], x1 - i['e'], y0 + i['s'], y1 - i['n'], z0 + i['b'], z1 - i['t']
        kw = dict(g=g, rb=rb, ga=ga, off=off, k=k)
        S = lambda nm: sides.get(nm) or skin
        if 's' not in skip:
            self.face(((X0, y0, Z0), (X1, y0, Z0), (X1, y0, Z1), (X0, y0, Z1)), S('south'), t=(0, 0, 1, 1), **kw)
        if 'n' not in skip:
            self.face(((X1, y1, Z0), (X0, y1, Z0), (X0, y1, Z1), (X1, y1, Z1)), S('north'), t=(0, 0, 1, 1), **kw)
        if 'e' not in skip:
            self.face(((x1, Y0, Z0), (x1, Y1, Z0), (x1, Y1, Z1), (x1, Y0, Z1)), S('east'), t=(0, 0, 1, 1), **kw)
        if 'w' not in skip:
            self.face(((x0, Y1, Z0), (x0, Y0, Z0), (x0, Y0, Z1), (x0, Y1, Z1)), S('west'), t=(0, 0, 1, 1), **kw)
        if 't' not in skip:
            self.face(((X0, Y0, z1), (X1, Y0, z1), (X1, Y1, z1), (X0, Y1, z1)), S('top'), t=(1, 1, 1, 1), **kw)
        if 'b' not in skip:
            self.face(((X0, Y1, z0), (X1, Y1, z0), (X1, Y0, z0), (X0, Y0, z0)), S('bottom'), t=(0, 0, 0, 0), **kw)
        if b <= 0:
            return
        e = edge or (self.edge_of.get(sk.mat) if sk.kind != 's' else None) or (skin if sk.kind in 'st' else 'white')
        es = self.skin(e).kind == 's'
        kw = dict(g=g, rb=0., ga=ga, off=off, k=k)
        # 竖棱
        for cx, cy, a, c in (('w', 's', (x0, Y0), (X0, y0)), ('e', 's', (X1, y0), (x1, Y0)), ('e', 'n', (x1, Y1), (X1, y1)), ('w', 'n', (X0, y1), (x0, Y1))):
            if cx in skip or cy in skip:
                continue
            self.face(((a[0], a[1], Z0), (c[0], c[1], Z0), (c[0], c[1], Z1), (a[0], a[1], Z1)), e, t=(0, 0, 1, 1), hl=es, **kw)
        # 上下横棱
        for zc, zi, zo, up in (('t', Z1, z1, True), ('b', Z0, z0, False)):
            if zc in skip:
                continue
            ring = (('s', (X0, y0), (X1, y0), (X1, Y0), (X0, Y0)), ('e', (x1, Y0), (x1, Y1), (X1, Y1), (X1, Y0)),
                    ('n', (X1, y1), (X0, y1), (X0, Y1), (X1, Y1)), ('w', (x0, Y1), (x0, Y0), (X0, Y0), (X0, Y1)))
            for c, p, q, r, s in ring:
                if c in skip:
                    continue
                f = ((*p, zi), (*q, zi), (*r, zo), (*s, zo)) if up else ((*s, zo), (*r, zo), (*q, zi), (*p, zi))
                self.face(f, e, t=(1,) * 4 if up else (0,) * 4, hl=es and up, **kw)
            for cx, cy, p, q, r in (('w', 's', (x0, Y0), (X0, y0), (X0, Y0)), ('e', 's', (X1, y0), (x1, Y0), (X1, Y0)),
                                    ('e', 'n', (x1, Y1), (X1, y1), (X1, Y1)), ('w', 'n', (X0, y1), (x0, Y1), (X0, Y1))):
                if cx in skip or cy in skip:
                    continue
                f = ((*p, zi), (*q, zi), (*r, zo)) if up else ((*r, zo), (*q, zi), (*p, zi))
                self.face(f, e, t=(1,) * 3 if up else (0,) * 3, hl=es and up, **kw)

    def cbox(self, cx, cy, z0, w, d, h, skin, bev=0., **k):
        self.box(cx - w / 2, cy - d / 2, z0, cx + w / 2, cy + d / 2, z0 + h, skin, bev, **k)

    # ------------------------------------------------ 拉伸多边形
    def prism(self, pts, z0, z1, side, top=None, bottom=None, bev=0., smooth=0., k=1., edge=None, tuv=None, g=0., wrap=None):
        """pts 逆时针的 (x, y)；smooth 相邻边夹角小于这个度数就用圆滑法线；wrap 给图集皮肤时沿周长铺满。"""
        n = len(pts)
        if sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n)) < 0:
            pts = pts[::-1]
        E = [V((pts[(i + 1) % n][1] - pts[i][1], pts[i][0] - pts[(i + 1) % n][0])).normalized() for i in range(n)]

        def inset(b):
            out = []
            for i in range(n):
                a, c = E[i - 1], E[i]
                m = a + c
                q = max(.35, 1 + a.dot(c))
                out.append((pts[i][0] - m.x / q * b, pts[i][1] - m.y / q * b))
            return out
        per = [0]
        for i in range(n):
            per.append(per[-1] + math.dist(pts[i], pts[(i + 1) % n]))
        zt = z1 - bev
        cosl = math.cos(math.radians(smooth)) if smooth else 2
        sk = self.skin(side)
        off = (self.rng.random(), self.rng.random())
        for i in range(n):
            p, q = pts[i], pts[(i + 1) % n]
            na = (E[i - 1] + E[i]).normalized() if E[i - 1].dot(E[i]) > cosl else E[i]
            nb = (E[(i + 1) % n] + E[i]).normalized() if E[(i + 1) % n].dot(E[i]) > cosl else E[i]
            N = ((na.x, na.y, 0), (nb.x, nb.y, 0), (nb.x, nb.y, 0), (na.x, na.y, 0))
            if sk.metal:
                f = lambda v: .5 + .5 * math.sin(math.atan2(v.y, v.x) * 2 + 1)
                t = (f(na), f(nb), f(nb), f(na))
            else:
                t = (0, 0, 1, 1)
            uv = None
            if wrap:
                a, b = per[i] / per[-1] * wrap % 1.0001, per[i + 1] / per[-1] * wrap % 1.0001
                if b < a: b += 1
                uv = ((a, 0), (b, 0), (b, 1), (a, 1))
            self.face(((*p, z0), (*q, z0), (*q, zt), (*p, zt)), side, t=t, n=N, uv=uv, k=k, off=off, g=g)
        cap = pts
        if bev > 0:
            cap = inset(bev)
            e = edge or (side if sk.kind == 's' else (top or side))
            for i in range(n):
                j = (i + 1) % n
                self.face(((*pts[i], zt), (*pts[j], zt), (*cap[j], z1), (*cap[i], z1)), e, t=(1,) * 4, hl=True, k=k, uv=((.5, .5),) * 4, g=g)
        if top is not False:
            xs, ys = [p[0] for p in cap], [p[1] for p in cap]
            w, h = max(xs) - min(xs), max(ys) - min(ys)
            uv = [((p[0] - min(xs)) / w, (p[1] - min(ys)) / h) for p in cap]
            self.face([(*p, z1) for p in cap], top or side, t=(1,) * n, uv=uv, k=k, convex=self._convex(cap), g=g)
        if bottom is not None and bottom is not False:
            q = pts[::-1]
            xs, ys = [p[0] for p in q], [p[1] for p in q]
            uv = [((p[0] - min(xs)) / (max(xs) - min(xs)), (p[1] - min(ys)) / (max(ys) - min(ys))) for p in q]
            self.face([(*p, z0) for p in q], bottom, t=(0,) * n, uv=uv, k=k, convex=self._convex(pts), g=g)

    @staticmethod
    def _convex(p):
        n = len(p)
        return all((p[(i + 1) % n][0] - p[i][0]) * (p[(i + 2) % n][1] - p[(i + 1) % n][1]) - (p[(i + 1) % n][1] - p[i][1]) * (p[(i + 2) % n][0] - p[(i + 1) % n][0]) > -1e-9 for i in range(n))

    @staticmethod
    def rrect(x0, y0, x1, y1, r, seg=4):
        r = min(r, (x1 - x0) / 2, (y1 - y0) / 2)
        out = []
        for cx, cy, a in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
            for i in range(seg + 1):
                q = math.radians(a + 90 * i / seg)
                out.append((cx + r * math.cos(q), cy + r * math.sin(q)))
        # 去掉重合点
        res = []
        for p in out:
            if not res or math.dist(res[-1], p) > 1e-5:
                res.append(p)
        if math.dist(res[0], res[-1]) < 1e-5:
            res.pop()
        return res

    @staticmethod
    def ngon(cx, cy, r, n, a0=0, ry=None, a1=360):
        ry = ry or r
        full = abs(a1 - a0) >= 360 - 1e-6
        m = n if full else n + 1
        return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(m)]

    def rbox(self, x0, y0, z0, x1, y1, z1, r, side, top=None, bev=.008, seg=3, **k):
        self.prism(self.rrect(x0, y0, x1, y1, r, seg), z0, z1, side, top, bev=bev, smooth=50, **k)

    # ------------------------------------------------ 旋转体
    def lathe(self, prof, skin, n=12, a0=0., a1=360., skins=None, wrap='half', hard=40., k=1., rb=None, closed=False, rot=0., g=0.):
        """prof 从下往上走外侧、再往里走内侧的 (r, z)；skins 可给每一段单独的皮肤（None 跳过）。"""
        m = len(prof) - 1
        sg = []
        for i in range(m):
            dr, dz = prof[i + 1][0] - prof[i][0], prof[i + 1][1] - prof[i][1]
            L = math.hypot(dr, dz) or 1e-9
            sg.append((dz / L, -dr / L, L))
        cosl = math.cos(math.radians(hard))
        full = abs(a1 - a0) >= 359.9
        ang = [math.radians(a0 + rot + (a1 - a0) * j / n) for j in range(n + 1)]
        zs = [p[1] for p in prof]
        zmin, zr = min(zs), max(max(zs) - min(zs), 1e-6)
        sl = skins or [skin] * m
        # 同一皮肤的连续段共用一段 v
        span = {}
        i = 0
        while i < m:
            j = i
            while j + 1 < m and sl[j + 1] == sl[i]:
                j += 1
            tot = sum(sg[q][2] for q in range(i, j + 1))
            acc = 0
            for q in range(i, j + 1):
                span[q] = (acc / tot, (acc + sg[q][2]) / tot)
                acc += sg[q][2]
            i = j + 1

        def nrm(i, other):
            a, b = sg[i], sg[other]
            if a[0] * b[0] + a[1] * b[1] < cosl:
                return a[0], a[1]
            x, y = a[0] + b[0], a[1] + b[1]
            q = math.hypot(x, y) or 1
            return x / q, y / q

        def uu(q):
            d = math.degrees(q) % 360
            if wrap == 'full':
                return None
            return (d - 180) / 180 if d >= 180 else (180 - d) / 180  # 朝 -Y（270 度）在正面中间
        for i in range(m):
            s = sl[i]
            if s is None:
                continue
            sk = self.skin(s)
            (r0, z0), (r1, z1) = prof[i], prof[i + 1]
            n0 = nrm(i, i - 1) if i > 0 else (nrm(i, m - 1) if closed else sg[i][:2])
            n1 = nrm(i, i + 1) if i < m - 1 else (nrm(i, 0) if closed else sg[i][:2])
            t0, t1 = (z0 - zmin) / zr, (z1 - zmin) / zr
            v0, v1 = span[i]
            for j in range(n):
                c0, s0, c1, s1 = math.cos(ang[j]), math.sin(ang[j]), math.cos(ang[j + 1]), math.sin(ang[j + 1])
                pts = [(r0 * c0, r0 * s0, z0), (r0 * c1, r0 * s1, z0), (r1 * c1, r1 * s1, z1), (r1 * c0, r1 * s0, z1)]
                N = [(n0[0] * c0, n0[0] * s0, n0[1]), (n0[0] * c1, n0[0] * s1, n0[1]), (n1[0] * c1, n1[0] * s1, n1[1]), (n1[0] * c0, n1[0] * s0, n1[1])]
                if sk.metal:
                    f = lambda q: .5 + .5 * math.sin(2 * q + .8)
                    T_ = [f(ang[j]), f(ang[j + 1]), f(ang[j + 1]), f(ang[j])]
                else:
                    T_ = [t0, t0, t1, t1]
                if wrap == 'full':
                    a, b = j / n, (j + 1) / n
                elif wrap == 'top':
                    a = b = 0
                else:
                    a, b = uu(ang[j]), uu(ang[j + 1])
                UVq = [(a, v0), (b, v0), (b, v1), (a, v1)]
                if wrap == 'top':
                    rm = max(max(p[0] for p in prof), 1e-6)
                    UVq = [(.5 + p[0] / rm / 2, .5 + p[1] / rm / 2) for p in pts]
                if r0 < 1e-7:
                    idx = (0, 2, 3)
                elif r1 < 1e-7:
                    idx = (0, 1, 2)
                else:
                    idx = (0, 1, 2, 3)
                self.face([pts[q] for q in idx], sk, t=[T_[q] for q in idx], uv=[UVq[q] for q in idx], n=[N[q] for q in idx], k=k, rb=rb, g=g)

    def cyl(self, x, y, z0, z1, r, side, top=None, n=12, r1=None, bev=0., bottom=False, **k):
        r1 = r if r1 is None else r1
        top = side if top is None else top
        prof, sk = [(r, z0)], []
        if bev:
            prof += [(r1, z1 - bev), (r1 - bev, z1)]; sk += [side, side]
        else:
            prof += [(r1, z1)]; sk += [side]
        if top is not False:
            prof += [(0, z1)]; sk += [top]
        if bottom:
            prof = [(0, z0)] + prof; sk = [side if bottom is True else bottom] + sk
        with self.at(x, y, 0):
            self.lathe(prof, side, n, skins=sk, **k)

    def ball(self, x, y, z, r, skin, n=10, m=6, sy=1., sz=1., sx=1., a0=-90, a1=90, **k):
        prof = [(max(0, r * math.cos(math.radians(a0 + (a1 - a0) * i / m))), r * math.sin(math.radians(a0 + (a1 - a0) * i / m))) for i in range(m + 1)]
        prof = [(0 if q[0] < 1e-6 else q[0], q[1]) for q in prof]
        with self.at(x, y, z, s=(sx, sy, sz)):
            self.lathe(prof, skin, n, hard=80, **k)

    def torus(self, R, r, skin, n=16, m=6, a0=0, a1=360, **k):
        prof = [(R + r * math.cos(math.tau * i / m - math.pi / 2), r * math.sin(math.tau * i / m - math.pi / 2)) for i in range(m + 1)]
        self.lathe(prof, skin, n, a0, a1, hard=90, closed=True, **k)

    # ------------------------------------------------ 管子
    def tube(self, pts, r, skin, n=6, closed=False, caps=True, k=1., r1=None, g=0., flat=1.):
        P = [V(p) for p in pts]
        m = len(P)
        sk = self.skin(skin)
        tang = []
        for i in range(m):
            a = P[i] - P[i - 1] if (i > 0 or closed) else P[1] - P[0]
            b = P[(i + 1) % m] - P[i] if (i < m - 1 or closed) else P[-1] - P[-2]
            t = a.normalized() + b.normalized()
            tang.append(t.normalized() if t.length > 1e-6 else b.normalized())
        up = V((0, 0, 1)) if abs(tang[0].z) < .9 else V((0, 1, 0))
        u = (up - tang[0] * up.dot(tang[0])).normalized()
        rings, norms = [], []
        for i in range(m):
            u = u - tang[i] * u.dot(tang[i])
            u.normalize()
            w = tang[i].cross(u)
            rr = r if r1 is None else r + (r1 - r) * i / (m - 1)
            ring, nr = [], []
            for j in range(n):
                q = math.tau * j / n
                d = u * math.cos(q) + w * math.sin(q) * flat
                ring.append(P[i] + d * rr); nr.append(d.normalized())
            rings.append(ring); norms.append(nr)
        rng = range(m if closed else m - 1)
        f = (lambda j: .5 + .5 * math.sin(math.tau * j / n * 2 + .8)) if sk.metal else (lambda j: .5 + .5 * math.cos(math.tau * j / n))
        for i in rng:
            i2 = (i + 1) % m
            for j in range(n):
                j2 = (j + 1) % n
                self.face((rings[i][j], rings[i][j2], rings[i2][j2], rings[i2][j]), sk,
                          t=(f(j), f(j + 1), f(j + 1), f(j)), n=(norms[i][j], norms[i][j2], norms[i2][j2], norms[i2][j]), k=k, g=g)
        if caps and not closed:
            self.face(rings[0][::-1], sk, t=(.4,) * n, k=k, g=g)
            self.face(rings[-1], sk, t=(.8,) * n, k=k, g=g)

    # ------------------------------------------------ 曲面网格
    def grid(self, P, skin, uv=None, smooth=True, flip=False, wrap=False, k=1., g=0., double=0., t=None, pinch=False):
        """P[i][j]：i 从下到上、j 从左到右（从正面看）。double>0 时背面再铺一层，间隔 double 米。
        pinch：抱枕、米袋这种四边压扁的，角上的格子换一条对角线，不留贴死的平三角。"""
        m, n = len(P), len(P[0])
        Q = [[V(p) for p in row] for row in P]
        N = [[None] * n for _ in range(m)]
        for i in range(m):
            for j in range(n):
                if wrap:
                    jl, jr = (j - 1) % (n - 1), (j + 1) % (n - 1)
                    if j == n - 1: jr = 1
                    du = Q[i][jr] - Q[i][jl]
                else:
                    du = Q[i][min(n - 1, j + 1)] - Q[i][max(0, j - 1)]
                dv = Q[min(m - 1, i + 1)][j] - Q[max(0, i - 1)][j]
                q = du.cross(dv)
                if q.length < 1e-12:
                    q = V((0, 0, 1)) if i == m - 1 else V((0, 0, -1))
                N[i][j] = (-q if flip else q).normalized()
        zs = [p.z for row in Q for p in row]
        zmin, zr = min(zs), max(max(zs) - min(zs), 1e-6)
        for layer in ((1, -1) if double else (1,)):
            for i in range(m - 1):
                for j in range(n - 1):
                    ij = ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))
                    if flip != (layer < 0):
                        ij = (ij[0], ij[3], ij[2], ij[1])          # 两层走同一条对角线，不然薄布会互相穿
                    if pinch and (i, j) in ((0, n - 2), (m - 2, 0)): ij = ij[1:] + ij[:1]
                    off = double if layer < 0 else 0
                    pts = [Q[a][b] - N[a][b] * off for a, b in ij]
                    nr = [N[a][b] * layer for a, b in ij] if smooth else None
                    self.face(pts, skin, t=[(t(a / (m - 1), b / (n - 1)) if t else (Q[a][b].z - zmin) / zr) for a, b in ij],
                              uv=[uv(a / (m - 1), b / (n - 1)) if uv else (b / (n - 1), a / (m - 1)) for a, b in ij], n=nr, k=k, g=g)

    # ------------------------------------------------ 大平面：为了 AO 切成格子，可挖洞
    def plane(self, o, eu, ev, us, vs, skin, holes=(), k=1., g=0.):
        """o + eu*u + ev*v；us、vs 是切线坐标；holes 里的 (u0, u1, v0, v1) 不铺。法线 = eu × ev。"""
        o, eu, ev = V(o), V(eu), V(ev)
        us, vs = sorted(us), sorted(vs)          # 先排好序，洞口边线才能插进去
        us, vs = sorted(set(us) | {x for h in holes for x in h[:2] if us[0] < x < us[-1]}), sorted(set(vs) | {x for h in holes for x in h[2:] if vs[0] < x < vs[-1]})
        us, vs = self._thin(us), self._thin(vs)
        sk = self.skin(skin)
        for a, b in zip(us, us[1:]):
            for c, d in zip(vs, vs[1:]):
                mu, mv = (a + b) / 2, (c + d) / 2
                if any(h[0] < mu < h[1] and h[2] < mv < h[3] for h in holes):
                    continue
                q = lambda u, v: o + eu * u + ev * v
                T_ = [(v - vs[0]) / (vs[-1] - vs[0]) for v in (c, c, d, d)]
                if sk.kind == 't':
                    s = sk.a
                    U = [(u / s[0], v / s[1]) for u, v in ((a, c), (b, c), (b, d), (a, d))]
                    self.face((q(a, c), q(b, c), q(b, d), q(a, d)), Skin(sk.mat, 'r', (0, 0, 1, 1)), uv=U, k=k, g=g)
                else:
                    U = [((u - us[0]) / (us[-1] - us[0]), (v - vs[0]) / (vs[-1] - vs[0])) for u, v in ((a, c), (b, c), (b, d), (a, d))]
                    self.face((q(a, c), q(b, c), q(b, d), q(a, d)), sk, t=T_, uv=U, k=k, g=g)

    @staticmethod
    def _thin(xs):
        out = [xs[0]]
        for x in xs[1:]:
            if x - out[-1] > 1e-4:
                out.append(x)
        return out

    @staticmethod
    def steps(a, b, step):
        n = max(1, int(round((b - a) / step)))
        return [a + (b - a) * i / n for i in range(n + 1)]

    # ------------------------------------------------ 小形体
    def star(self, r, depth, skin, inner=.46, n=5, back=True, k=1.):
        """鼓起的五角星，朝 -Y，厚 depth。"""
        pts = [(r * (1 if i % 2 == 0 else inner) * math.cos(math.radians(90 + i * 180 / n)), 0, r * (1 if i % 2 == 0 else inner) * math.sin(math.radians(90 + i * 180 / n))) for i in range(2 * n)]
        for s in ((-1, 1) if back else (-1,)):
            c = (0, s * depth / 2, 0)
            for i in range(2 * n):
                p, q = pts[i], pts[(i + 1) % (2 * n)]
                f = (c, q, p) if s > 0 else (c, p, q)
                self.face(f, skin, t=(1, .8 if i % 2 else .35, .35 if i % 2 else .8) if s > 0 else (1, .35 if i % 2 else .8, .8 if i % 2 else .35), k=k)

    def card(self, x0, z0, x1, z1, y, skin, th=.004, back=None, edge='white', k=1.):
        """朝 -Y 的薄板（海报、价签），有厚度，不会穿帮。"""
        self.box(x0, y, z0, x1, y + th, z1, edge, south=skin, north=back or edge, k=k)

    def sheet(self, x0, z0, x1, z1, y, skin, k=1., rb=None):
        """只有正面的贴片，用在紧贴墙面或柜面的地方。"""
        self.face(((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)), skin, t=(0, 0, 1, 1), k=k, rb=rb)


# ---------------------------------------------------------------- 环境光遮蔽
def _dirs(n):
    out = []
    for i in range(n):
        r = math.sqrt((i + .5) / n)
        a = i * 2.399963
        out.append((r * math.cos(a), r * math.sin(a), math.sqrt(max(0, 1 - r * r))))
    return out


def bake_ao(parts, open_mats, rays=18, dist=.8, strength=.72, low=.55, soft=None, flat=('wall', 'ceil')):
    """对每个角点朝法线半球投射短射线，返回 {对象: 每个角的 R 值}。open_mats 里的材质不挡光也不变暗。
    flat 是大块墙面和天花板：网格疏，被招牌、相框盖住的角点会把暗色一路带到旁边，所以盖住的角点不压暗，射线也放短。"""
    vs, fs = [], []
    for p in parts.values():
        for i, m in enumerate(p.M):
            if m in open_mats:
                continue
            b = len(vs)
            vs += p.P[3 * i:3 * i + 3]
            fs.append((b, b + 1, b + 2))
    bvh = BVHTree.FromPolygons(vs, fs, all_triangles=True)
    D = _dirs(rays)
    cache, out = {}, {}
    for name, p in parts.items():
        res = np.ones(len(p.P), 'f4')
        for i, m in enumerate(p.M):
            if m in open_mats:
                continue
            if p.K[i] < 0:               # k 给负数：这个面固定用这个明暗，不算遮蔽（柜子背板这类大面用）
                res[3 * i:3 * i + 3] = -p.K[i]
                continue
            c = (V(p.P[3 * i]) + V(p.P[3 * i + 1]) + V(p.P[3 * i + 2])) / 3
            for q in range(3 * i, 3 * i + 3):
                P, N = p.P[q], p.N[q]
                key = (round(P[0], 3), round(P[1], 3), round(P[2], 3), round(N[0], 1), round(N[1], 1), round(N[2], 1))
                v = cache.get(key)
                if v is None:
                    n = V(N)
                    o = V(P)
                    d = c - o
                    L = d.length
                    o = o + d * min(.12, .012 / max(L, 1e-6)) + n * .004
                    a = V((0, 0, 1)) if abs(n.z) < .9 else V((1, 0, 0))
                    x = n.cross(a).normalized()
                    y = n.cross(x)
                    occ, far = 0., .5 if m in flat else dist
                    covered = m in flat and bvh.ray_cast(o, n, .5)[3] is not None
                    for dx, dy, dz in () if covered else D:
                        h = bvh.ray_cast(o, x * dx + y * dy + n * dz, far)
                        if h[3] is not None:
                            occ += 1 - (h[3] / far) ** 1.5
                    v = cache[key] = .95 if covered else max(low, 1 - strength * (soft or {}).get(m, 1.) * (occ / rays) ** 1.4)
                res[q] = v * p.K[i]
        out[name] = np.clip(_smooth_small(p, res, open_mats), low * .9, 1)
    return out


def _smooth_small(p, res, open_mats, size=.62):
    """小物件顶点少，逐点算出来的明暗会一格一格跳。每个小物件改成「位置＋朝向」的一次函数，明暗就平滑了。"""
    P, N, K = np.array(p.P, 'f8'), np.array(p.N, 'f8'), np.repeat(np.array(p.K, 'f8'), 3)
    use = (K > 0) & np.repeat(np.array([m not in open_mats for m in p.M]), 3)
    if not use.any():
        return res
    _, vid = np.unique(np.round(P * 5000).astype('i8'), axis=0, return_inverse=True)
    vid = vid.ravel(); t = vid.reshape(-1, 3); n = int(vid.max()) + 1
    g = coo_matrix((np.ones(len(t) * 2), (np.r_[t[:, 0], t[:, 1]], np.r_[t[:, 1], t[:, 2]])), shape=(n, n))
    lab = connected_components(g, directed=False)[1][vid]
    order = np.argsort(lab, kind='stable')
    for ix in np.split(order, np.flatnonzero(np.diff(lab[order])) + 1):
        ix = ix[use[ix]]
        if len(ix) < 24:
            continue
        q = P[ix]
        if np.linalg.norm(q.max(0) - q.min(0)) > size:
            continue
        A = np.c_[np.ones(len(ix)), (q - q.mean(0)) * 4, N[ix]]
        y = res[ix] / K[ix]
        c = np.linalg.lstsq(A.T @ A + np.eye(7) * 1e-3 * len(ix), A.T @ y, rcond=None)[0]
        res[ix] = np.clip(A @ c, min(y.min(), .97), 1) * K[ix]
    return res


# ---------------------------------------------------------------- 看不到的面
def unseen(parts, box, clear=('glass',), near=.24, most=120, big=.45, tries=160):
    """从屋里所有放得下相机的位置看一遍，谁也看不到的面标成 False（货品贴着背板的那一半、压在下面的面）。
    box=(x0, x1, y0, y1, 顶)。天花板和会动的物体不参与：前者俯视时会隐藏，后者动了以后会露出别处。"""
    skip = lambda n: n == 'Ceiling' or n.startswith('A_')
    vs, fs, all_vs, all_fs, src = [], [], [], [], []
    for n, p in parts.items():
        for i, m in enumerate(p.M):
            t = p.P[3 * i:3 * i + 3]
            b = len(all_vs); all_vs += t; all_fs.append((b, b + 1, b + 2))
            if m in clear or skip(n): continue
            b = len(vs); vs += t; fs.append((b, b + 1, b + 2)); src.append((n, i))
    bvh, full = BVHTree.FromPolygons(vs, fs, all_triangles=True), BVHTree.FromPolygons(all_vs, all_fs, all_triangles=True)
    x0, x1, y0, y1, top = box
    step = max(.62, ((x1 - x0) * (y1 - y0) * (top - .6) / .55 / 1500) ** .5)     # 机位控制在一千个上下
    eyes = []
    for k, z in enumerate(np.arange(.45, top - .2, .55)):
        for j, y in enumerate(np.arange(y0 + .25, y1 - .2, step)):
            for i, x in enumerate(np.arange(x0 + .25 + .31 * ((j + k) % 2), x1 - .2, step)):
                if full.find_nearest(V((x, y, z)), near)[3] is None: eyes.append((x, y, z))
    E = np.array(eyes)
    cast, up, out = bvh.ray_cast, V((0, 0, 1)), {}

    def blocked(o, g, h):
        """从面上朝相机走，路上有没有被挡住；背对相机的单面在引擎里是透明的，不算挡。"""
        for _ in range(6):
            loc, nor, _i, r = cast(o, g, h)
            if loc is None: return False
            if nor.dot(g) > 0: return True
            o = loc + g * 2e-4; h -= r + 2e-4
            if h <= 0: return False
        return True

    for n, p in parts.items():
        keep = np.ones(len(p.M), bool)
        if skip(n):
            out[n] = keep; continue
        P = np.array(p.P, 'f8').reshape(-1, 3, 3)
        N = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]
        C = P.mean(1)
        L = np.maximum.reduce([np.linalg.norm(P[:, a] - P[:, b], axis=1) for a, b in ((0, 1), (1, 2), (2, 0))])
        for i in range(len(P)):
            if p.M[i] in clear or L[i] > big: continue                # 大面常常只露一条边，抽样会漏，一律留着
            d = E - C[i]; r = np.linalg.norm(d, axis=1); c = d @ N[i]
            f = np.flatnonzero(c > .01)
            m = max(1, min(9, int(L[i] / .22)))
            if m == 1: W = ((1 / 3, 1 / 3, 1 / 3), (.8, .1, .1), (.1, .8, .1), (.1, .1, .8))
            else: W = [((a + 1 / 3) / m, (b + 1 / 3) / m, 1 - (a + b + 2 / 3) / m) for a in range(m) for b in range(m - a)]
            nv = V(N[i]) * .0008
            S = [V(w[0] * P[i, 0] + w[1] * P[i, 1] + w[2] * P[i, 2]) + nv for w in W]
            if N[i, 2] > .15 and any(not blocked(o, up, 30.) for o in S): continue
            seen = False
            if len(f):
                f = rest = f[np.argsort(-c[f] / r[f] ** 1.5, kind='stable')]
                if len(f) > most: f = np.r_[f[:most * 2 // 3], f[most * 2 // 3:][::max(1, (len(f) - most * 2 // 3) // (most // 3))]]
                q = [V(e) for e in E[f]]
                for a in range(0, len(q), 6):                    # 先试最正、最近的几个位置，多数面一两下就看到了
                    for o in S:
                        for e in q[a:a + 6]:
                            g = e - o; h = g.length
                            if not blocked(o, g / h, h): seen = True; break
                        if seen: break
                    if seen: break
                if not seen and len(rest) > len(f):              # 还没看到的，剩下的机位用面心再过一遍
                    o = S[0]
                    for e in rest[most * 2 // 3:]:
                        g = V(E[e]) - o; h = g.length
                        if not blocked(o, g / h, h): seen = True; break
            keep[i] = seen
        out[n] = keep
    # 复查：每个要删的面，拿「面上随机一点 + 随机机位」再试上百次，面越大试得越多，看到一次就留下
    rng = np.random.default_rng(11)
    q, w = rng.uniform((x0 + .2, y0 + .2, .3), (x1 - .2, y1 - .2, top - .1), (5000, 3)), rng.normal(size=(5000, 60, 3))
    q = q[[full.find_nearest(V(a), .2)[3] is None for a in q]]
    for n, keep in out.items():
        T = np.array(parts[n].P, 'f8').reshape(-1, 3, 3)
        for i in np.flatnonzero(~keep):
            t = T[i]; m = np.cross(t[1] - t[0], t[2] - t[0]); m /= max(np.linalg.norm(m), 1e-12)
            f = np.flatnonzero((q - t.mean(0)) @ m > .01)
            if not len(f): continue
            l2 = max((t[a] - t[b]) @ (t[a] - t[b]) for a, b in ((0, 1), (1, 2), (2, 0))); s = tries if l2 < .04 else int(tries * l2 / .02)
            e = q[rng.choice(f, s)]; u, v = rng.random((2, s)); z = u + v > 1; u[z], v[z] = 1 - u[z], 1 - v[z]
            for o, g in zip(t[0] + u[:, None] * (t[1] - t[0]) + v[:, None] * (t[2] - t[0]) + m * .0008, e):
                o = V(o); g = V(g) - o; h = g.length
                if not blocked(o, g / h, h): keep[i] = True; break
    # 兜底：随机机位朝随机方向看，第一眼撞到的面一定留下
    for a, dirs in zip(q, w):
        o = V(a)
        for d in dirs:
            i = cast(o, V(d).normalized(), 40.)[2]
            if i is not None: out[src[i][0]][src[i][1]] = True
    return out, len(E)
