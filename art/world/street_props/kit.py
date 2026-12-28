"""建模工具箱。单位米；正面朝 -Y，底面中心在原点。每个图元自带倒角、UV（颜色带 / 材质块 / 印刷面）和棱边高光，
同一份道具代码用 far=True 再跑一遍就是远景简模：没有标 f=1 的图元不建，其余去倒角、减分段。"""

import math, random, zlib
from collections import OrderedDict, namedtuple
from contextlib import contextmanager
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import intersect_ray_tri, tessellate_polygon
import atlas

TAU = math.tau
Skin = namedtuple("Skin", "mat mode name sub")
PAINT, PRINT, SIGN, LAMP, GLASS, LEAF = "M_SP_Paint", "M_SP_Print", "M_SP_Sign", "M_SP_Lamp", "M_SP_Glass", "M_SP_Leaf"
STORY, GLOW = "M_SP_Story", "M_SP_StorySign"  # 剧情小道具：印刷面、夜里发光的印刷面
FEAST, DISH, TREAT = "M_SP_Feast", "M_SP_Dish", "M_SP_Treat"  # 神社长桌饭：桌布和桌面、饭菜和碗、大锅这些
RELAY, BEAM = "M_SP_Relay", "M_SP_RelaySign"  # 第零基站屋里：印刷面、亮着的屏幕和灯芯
GHOST, GHOST_LIT = "M_SP_Ghost", "M_SP_GhostSign"  # 会说谎的售货机：字条和本子、亮着的小屏
LOOP, OUTSIDE = "M_SP_Loop", "M_SP_LoopOutside"  # 环线末班车：运行日志、窗外的夜海（名字里有 outside，游戏当窗外的背景板画，不吃屋里的灯）
MATS = (PAINT, PRINT, SIGN, LAMP, GLASS, LEAF, STORY, GLOW, FEAST, DISH, TREAT, RELAY, BEAM, GHOST, GHOST_LIT, LOOP, OUTSIDE)
LIT = (SIGN, LAMP, GLOW, BEAM, GHOST_LIT)
SHEET = {"A": PAINT, "B": PRINT, "C": LEAF, "E": STORY, "F": FEAST, "G": DISH, "H": TREAT, "I": RELAY, "J": GHOST, "K": LOOP}


def C(n):
    return Skin(PAINT, "strip", n, None)  # 颜色带


def L(n):
    return Skin(LAMP, "strip", n, None)  # 灯


def T(n):
    return Skin(PAINT, "tile", n, None)  # 材质块，按真实尺寸取一块


def P(n, sub=None):
    return Skin(SHEET[atlas.REG[n].atlas], "print", n, sub)  # 印刷面


def S(n, sub=None):
    return Skin({"E": GLOW, "I": BEAM, "J": GHOST_LIT}.get(atlas.REG[n].atlas, SIGN), "print", n, sub)  # 夜里发光的印刷面


def SW(n):
    return Skin(SIGN, "print", "sw", atlas.SW[n])  # 夜里发光的纯色


def X(n, sub=None):
    return Skin(LEAF, "print", n, sub)  # 镂空


G = Skin(GLASS, "flat", None, None)


def skin(s):
    return C(s) if isinstance(s, str) else s


def cell(i, nx, ny):  # 印刷面里的第 i 格（从左上数）
    x, y = i % nx, i // nx
    return (x / nx, 1 - (y + 1) / ny, (x + 1) / nx, 1 - y / ny)


# ---------------------------------------------------------------- 平面形状
def rrect(w, d, r=0.03, seg=3, cx=0, cy=0):
    r = min(r, w * 0.499, d * 0.499)
    out = []
    for k, (sx, sy) in enumerate(((1, -1), (1, 1), (-1, 1), (-1, -1))):
        a0 = -90 + 90 * k
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg)
            out.append((cx + sx * (w / 2 - r) + r * math.cos(a), cy + sy * (d / 2 - r) + r * math.sin(a)))
    return out


def circle(r, n=16, cx=0, cy=0, a0=0):
    return [(cx + r * math.cos(math.radians(a0) + TAU * i / n), cy + r * math.sin(math.radians(a0) + TAU * i / n)) for i in range(n)]


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def fillet(pts, r, seg=4):
    """折线拐角改成圆弧。"""
    P_ = [Vector(p) for p in pts]
    out = [P_[0]]
    for i in range(1, len(P_) - 1):
        a, b, c = P_[i - 1], P_[i], P_[i + 1]
        u, v = (a - b), (c - b)
        lu, lv = u.length, v.length
        u.normalize()
        v.normalize()
        ang = u.angle(v, math.pi)
        if ang > math.pi - 0.02:
            out.append(b)
            continue
        rr = r[i - 1] if isinstance(r, (list, tuple)) else r
        t = min(rr / math.tan(ang / 2), lu * 0.49, lv * 0.49)
        q = t * math.tan(ang / 2)
        m = (u + v).normalized()
        ce = b + m * (q / math.sin(ang / 2))
        p0, p1 = b + u * t - ce, b + v * t - ce
        w = p0.angle(p1)
        ax = p0.cross(p1).normalized()
        out += [ce + Matrix.Rotation(w * k / seg, 3, ax) @ p0 for k in range(seg + 1)]
    return out + [P_[-1]]


def arc3(c, r, a0, a1, n, plane="xz"):
    """圆弧点列，角度制；plane 指两个轴。"""
    out = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        p = [0, 0, 0]
        p["xyz".index(plane[0])] = r * math.cos(a)
        p["xyz".index(plane[1])] = r * math.sin(a)
        out.append(Vector(c) + Vector(p))
    return out


def inset(poly, d):
    out, n = [], len(poly)
    for i in range(n):
        (x0, y0), (x1, y1), (x2, y2) = poly[i - 1], poly[i], poly[(i + 1) % n]
        e1, e2 = (x1 - x0, y1 - y0), (x2 - x1, y2 - y1)
        l1, l2 = math.hypot(*e1) or 1e-9, math.hypot(*e2) or 1e-9
        n1, n2 = (-e1[1] / l1, e1[0] / l1), (-e2[1] / l2, e2[0] / l2)
        k = max(0.3, 1 + n1[0] * n2[0] + n1[1] * n2[1])
        out.append((x1 + (n1[0] + n2[0]) * d / k, y1 + (n1[1] + n2[1]) * d / k))
    return out


def area2(poly):
    return 0.5 * sum(poly[i - 1][0] * poly[i][1] - poly[i][0] * poly[i - 1][1] for i in range(len(poly)))


def thin(pts, tol, closed=True, keep=4):
    """远景用：反复删掉偏离最小的点。"""
    pts = [tuple(p) for p in pts]
    while len(pts) > keep:
        best = None
        for i in range(len(pts) if closed else len(pts) - 1):
            if not closed and i == 0:
                continue
            a, b, c = Vector(pts[i - 1]), Vector(pts[i]), Vector(pts[(i + 1) % len(pts)])
            ac = c - a
            t = max(0, min(1, (b - a).dot(ac) / max(ac.length_squared, 1e-12)))
            h = (b - a - ac * t).length
            if best is None or h < best[0]:
                best = (h, i)
        if best is None or best[0] > tol:
            break
        pts.pop(best[1])
    return pts


class Buf:
    def __init__(self, name, origin, mover=None):
        self.name, self.origin, self.mover = name, Vector(origin), mover
        self.V, self.W, self.F = [], [], []


Face = namedtuple("Face", "idx uv mat b nrm ao aomin pid sm")
SIDES = {"f": (0, 1, 2), "k": (0, -1, 2), "l": (1, -1, 2), "r": (1, 1, 2), "t": (0, 1, 1), "b": (0, 1, 1)}  # 从外面看：横轴、方向、竖轴
AXN = {"f": (0, -1, 0), "k": (0, 1, 0), "l": (-1, 0, 0), "r": (1, 0, 0), "t": (0, 0, 1), "b": (0, 0, -1)}


class Kit:
    def __init__(self, id_, far=False):
        self.id, self.far = id_, far
        self.rng = random.Random(zlib.crc32(id_.encode()))
        self.M = [Matrix.Identity(4)]
        self.bufs = OrderedDict()
        self.buf = self.bufs.setdefault("body", Buf("body", (0, 0, 0)))
        self.pid = 0
        self.aomin, self.windf, self.sm = 0.0, None, 50
        self.sits, self.lamps, self.hooks, self.solids = [], [], [], []
        self.hang = False
        self.rb = random.Random(zlib.crc32(id_.encode()) ^ 7)
        self.ground, self.aod, self.free = True, 0.42, set()

    # -- 状态 --
    @contextmanager
    def at(self, x=0, y=0, z=0, rx=0, ry=0, rz=0, s=1, mx=False):
        m = (
            Matrix.Translation((x, y, z))
            @ Matrix.Rotation(math.radians(rz), 4, "Z")
            @ Matrix.Rotation(math.radians(ry), 4, "Y")
            @ Matrix.Rotation(math.radians(rx), 4, "X")
        )
        sc = s if isinstance(s, (tuple, list)) else (s, s, s)
        m = m @ Matrix.Diagonal((sc[0] * (-1 if mx else 1), sc[1], sc[2], 1))
        self.M.append(self.M[-1] @ m)
        try:
            yield self
        finally:
            self.M.pop()

    @contextmanager
    def part(self, name, origin, mover=None, free=False):
        """单独的活动件，原点就是转轴。"""
        old = self.buf
        self.buf = self.bufs.setdefault(name, Buf(name, origin, mover))
        if free:
            self.free.add(name)
        try:
            yield self
        finally:
            self.buf = old

    @contextmanager
    def lit(self, v):
        old, self.aomin = self.aomin, v
        try:
            yield self
        finally:
            self.aomin = old

    @contextmanager
    def wind(self, fn):
        old, self.windf = self.windf, fn
        try:
            yield self
        finally:
            self.windf = old

    def _no(self, f):
        return (self.far and not f) or (not self.far and f == 2)

    # -- 汇总：变换、算 UV --
    def emit(self, V, F, nrm=None, ao=None, sm=None):
        """F: [(顶点序号, 皮肤, st 列表或 None, (宽米,高米), 是否棱边)]"""
        M, buf = self.M[-1], self.buf
        flip = M.determinant() < 0
        base = len(buf.V)
        W = [M @ Vector(v) for v in V]
        self.pid += 1
        glow = None
        buf.V += W
        buf.W += [max(0.0, min(1.0, self.windf(p))) if self.windf else 0.0 for p in W]
        zs = [p.z for p in W]
        zc, span = (min(zs) + max(zs)) / 2, max(max(zs) - min(zs), 0.9)
        off = {}
        for idx, sk, st, dims, edge in F:
            pts = [W[i] for i in idx]
            n = Vector((0, 0, 0))
            for i in range(len(pts)):
                n += pts[i - 1].cross(pts[i])
            if flip:
                n = -n
            nz = n.normalized().z if n.length > 1e-12 else 0
            mode, mat = sk.mode, sk.mat
            if edge and mode in ("tile", "print") and mat != LEAF:
                name = atlas.REG[sk.name].meta.get("edge", "white")
                mode, mat = "strip", PAINT
            elif mode == "strip":
                name = sk.name
            if mode == "strip":
                r = atlas.uv_rect("c_" + name)
                uv = []
                for k, p in enumerate(pts):
                    t = (
                        0.955
                        if edge
                        else 0.03 + 0.82 * max(0, min(1, 0.56 + (p.z - zc) / span * 0.8 + (0.14 if nz > 0.7 else -0.16 if nz < -0.7 else 0)))
                    )
                    uv.append((r[0] + (r[2] - r[0]) * (0.3 + 0.4 * (st[k][0] if st else (k % 2))), r[1] + (r[3] - r[1]) * t))
            elif mode == "flat":
                r = atlas.uv_rect("c_white")
                uv = [(r[0] + (r[2] - r[0]) * (0.3 + 0.4 * (k % 2)), r[1] + (r[3] - r[1]) * (0.4 + 0.1 * (k // 2 % 2))) for k in range(len(pts))]
            else:
                r = atlas.uv_rect(sk.name)
                if mode == "tile":
                    tw, th = atlas.REG[sk.name].meta["m"]
                    du, dv = dims
                    swap = dv > du and tw >= th
                    if swap:
                        du, dv = dv, du
                    su, sv = min(1, du / tw), min(1, dv / th)
                    o = off.setdefault((sk.name, swap), (self.rng.random(), self.rng.random()))
                    q = [((b, a) if swap else (a, b)) for a, b in st]
                    q = [(o[0] * (1 - su) + a * su, o[1] * (1 - sv) + b * sv) for a, b in q]
                else:
                    s = sk.sub or (0, 0, 1, 1)
                    q = [(s[0] + (s[2] - s[0]) * a, s[1] + (s[3] - s[1]) * b) for a, b in st]
                uv = [(r[0] + (r[2] - r[0]) * a, r[1] + (r[3] - r[1]) * b) for a, b in q]
            if mat in LIT and glow is None:
                glow = round(self.rb.uniform(0.62, 0.98), 3)  # 每块招牌、每盏灯一个随机数，都落在亮的那一段
            ii = [base + i for i in idx]
            nn = [nrm(p).normalized() for p in pts] if nrm else None
            aa = [ao(p) for p in pts] if ao else None
            if flip:
                ii, uv = ii[::-1], uv[::-1]
                nn = nn[::-1] if nn else None
                aa = aa[::-1] if aa else None
            buf.F.append(Face(tuple(ii), tuple(uv), mat, glow if mat in LIT else 0.0, nn, aa, self.aomin, self.pid, sm or self.sm))

    @staticmethod
    def _st(pts, letter, lo, hi):
        a, s, b = SIDES[letter]
        ea, eb = max(hi[a] - lo[a], 1e-9), max(hi[b] - lo[b], 1e-9)
        out = []
        for p in pts:
            u, v = (p[a] - lo[a]) / ea, (p[b] - lo[b]) / eb
            out.append((u if s > 0 else 1 - u, v if letter != "b" else 1 - v))
        return out, (ea, eb)

    # -- 盒子：x,y 中心，z 底面；skip 里的面不建，相邻棱也不倒角 --
    def box(self, x, y, z, w, d, h, sk, b=0.01, skip="", on=None, f=0, tx=0, ty=0):
        if self._no(f):
            return
        sk = skin(sk)
        on = {q: skin(v) for k_, v in (on or {}).items() for q in k_}
        b = 0 if self.far else min(b, w * 0.42, d * 0.42, h * 0.42)
        lo, hi = (x - w / 2, y - d / 2, z), (x + w / 2, y + d / 2, z + h)
        let = {(0, 0): "l", (0, 1): "r", (1, 0): "f", (1, 1): "k", (2, 0): "b", (2, 1): "t"}
        ids, V = {}, []

        def vid(c, a):
            key = (c, a if b else 0)
            if key not in ids:
                p = []
                for i in range(3):
                    e = hi[i] if c[i] else lo[i]
                    if i != a and b and let[(i, c[i])] not in skip:
                        e += -b if c[i] else b
                    p.append(e)
                if tx or ty:
                    t = (p[2] - z) / h
                    p[0] = x + (p[0] - x) * (1 - t * tx / w)
                    p[1] = y + (p[1] - y) * (1 - t * ty / d)
                ids[key] = len(V)
                V.append(p)
            return ids[key]

        CR = {
            "f": ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)),
            "k": ((1, 1, 0), (0, 1, 0), (0, 1, 1), (1, 1, 1)),
            "l": ((0, 1, 0), (0, 0, 0), (0, 0, 1), (0, 1, 1)),
            "r": ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)),
            "t": ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)),
            "b": ((0, 1, 0), (1, 1, 0), (1, 0, 0), (0, 0, 0)),
        }
        F = []
        for s, cs in CR.items():
            if s in skip:
                continue
            a = "lr fk bt".split()[0 if s in "lr" else 1 if s in "fk" else 2]
            ax = {"l": 0, "r": 0, "f": 1, "k": 1, "b": 2, "t": 2}[s]
            idx = [vid(c, ax) for c in cs]
            st, dm = self._st([V[i] for i in idx], s, lo, hi)
            F.append((idx, on.get(s, sk), st, dm, False))
        if b:

            def put(idx, out):
                n = Vector((0, 0, 0))
                ps = [Vector(V[i]) for i in idx]
                for i in range(len(ps)):
                    n += ps[i - 1].cross(ps[i])
                F.append((idx if n.dot(Vector(out)) > 0 else idx[::-1], sk, None, (b, b), True))

            for a1, a2, e in ((0, 1, 2), (0, 2, 1), (1, 2, 0)):
                for s1 in (0, 1):
                    for s2 in (0, 1):
                        if let[(a1, s1)] in skip or let[(a2, s2)] in skip:
                            continue
                        c0, c1 = [0, 0, 0], [0, 0, 0]
                        c0[a1] = c1[a1] = s1
                        c0[a2] = c1[a2] = s2
                        c1[e] = 1
                        c0, c1 = tuple(c0), tuple(c1)
                        o = [0, 0, 0]
                        o[a1], o[a2] = 2 * s1 - 1, 2 * s2 - 1
                        put([vid(c0, a1), vid(c1, a1), vid(c1, a2), vid(c0, a2)], o)
            for c in [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]:
                if any(let[(a, c[a])] in skip for a in range(3)):
                    continue
                put([vid(c, 0), vid(c, 1), vid(c, 2)], [2 * q - 1 for q in c])
        self.emit(V, F)

    def slat(self, x, y, z, w, d, h, sk, b=0.005, f=0):
        """沿 x 的木条：只在上面两条长棱倒角，端头是平的（20 面）。"""
        if self._no(f):
            return
        sk = skin(sk)
        x0, x1, y0, y1 = x - w / 2, x + w / 2, y - d / 2, y + d / 2
        b = 0 if self.far else b
        sec = (
            [(y0, z), (y1, z), (y1, z + h - b), (y1 - b, z + h), (y0 + b, z + h), (y0, z + h - b)]
            if b
            else [(y0, z), (y1, z), (y1, z + h), (y0, z + h)]
        )
        n = len(sec)
        V = [(x0, *p) for p in sec] + [(x1, *p) for p in sec]
        F = []
        lo, hi = (x0, y0, z), (x1, y1, z + h)
        let = "bkktff" if b else "bktf"
        for i in range(n):
            j = (i + 1) % n
            idx = [i, j, j + n, i + n]
            st, dm = self._st([V[q] for q in idx], let[i], lo, hi)
            F.append((idx, sk, st, dm, b > 0 and i in (2, 4)))
        for idx, l in ((list(range(n))[::-1], "l"), (list(range(n, 2 * n)), "r")):
            st, dm = self._st([V[q] for q in idx], l, lo, hi)
            F.append((idx, sk, st, dm, False))
        self.emit(V, F)

    # -- 挤出：ax='z' 平面图往上挤；'y' 立面（x,z）前后挤；'x' 侧面（y,z）左右挤。a0<a1 是该轴坐标 --
    def ext(self, poly, a0, a1, sk, b=0.01, ax="z", skip="", on=None, f=0, holes=(), b0=None, b1=None, seg=1, tol=0.02):
        if self._no(f):
            return
        sk = skin(sk)
        on = {q: skin(v) for k_, v in (on or {}).items() for q in k_}
        b0, b1 = (b if b0 is None else b0), (b if b1 is None else b1)
        poly = [tuple(p) for p in poly]
        if area2(poly) < 0:
            poly = poly[::-1]
        if self.far:
            b0 = b1 = 0
            poly = thin(poly, tol)
            holes = ()
        if ax == "z":
            mp = lambda u, v, w: (u, v, w)
            w0, w1 = a0, a1
            c0, c1 = "b", "t"
        elif ax == "y":
            mp = lambda u, v, w: (u, -w, v)
            w0, w1 = -a1, -a0
            c0, c1 = "k", "f"
            b0, b1 = b1, b0
        else:
            mp = lambda u, v, w: (w, u, v)
            w0, w1 = a0, a1
            c0, c1 = "l", "r"
        lim = (w1 - w0) * 0.45
        b0, b1 = min(b0, lim), min(b1, lim)
        rings = []
        if c0 in skip:
            b0 = 0
        if c1 in skip:
            b1 = 0
        for i in range(seg if b0 else 0):
            t = math.pi / 2 * i / seg
            rings.append((b0 * (1 - math.sin(t)), w0 + b0 * (1 - math.cos(t)), True))
        rings.append((0, w0 + b0, False))
        rings.append((0, w1 - b1, True if b1 else False))
        for i in range(seg if b1 else 0):
            t = math.pi / 2 * (i + 1) / seg
            rings.append((b1 * (1 - math.cos(t)), w1 - b1 * (1 - math.sin(t)), True))
        loops = [poly] + [(h[::-1] if area2(h) > 0 else list(h)) for h in holes]
        V, F, caps = [], [], [[], []]
        us, vs = [p[0] for p in poly], [p[1] for p in poly]
        pa, pb = mp(min(us), min(vs), w0), mp(max(us), max(vs), w1)
        lo, hi = [min(a, b_) for a, b_ in zip(pa, pb)], [max(a, b_) for a, b_ in zip(pa, pb)]
        for lp in loops:
            n = len(lp)
            ring = []
            for d, w, _ in rings:
                ring.append(len(V))
                V += [mp(u, v, w) for u, v in (inset(lp, d) if d else lp)]
            for k in range(len(rings) - 1):
                edge = not (rings[k][0] == 0 and rings[k + 1][0] == 0)
                if rings[k][1] == rings[k + 1][1] and rings[k][0] == rings[k + 1][0]:
                    continue
                for i in range(n):
                    j = (i + 1) % n
                    idx = [ring[k] + i, ring[k] + j, ring[k + 1] + j, ring[k + 1] + i]
                    pn = (Vector(V[idx[1]]) - Vector(V[idx[0]])).cross(Vector(V[idx[3]]) - Vector(V[idx[0]]))
                    pn = pn.normalized() if pn.length > 1e-12 else Vector((0, 0, 1))
                    q = max(range(3), key=lambda a: abs(pn[a]))
                    s = {(0, False): "l", (0, True): "r", (1, False): "f", (1, True): "k", (2, False): "b", (2, True): "t"}[(q, pn[q] > 0)]
                    if s in skip and abs(pn[q]) > 0.98:
                        continue
                    st, dm = self._st([V[m] for m in idx], s, lo, hi)
                    F.append((idx, on.get(s, sk) if abs(pn[q]) > 0.75 or s in on else sk, st, dm, edge))
            for e, r in ((0, ring[0]), (1, ring[-1])):
                caps[e].append(list(range(r, r + n)))
        for e, let in ((0, c0), (1, c1)):
            if let in skip:
                continue
            flat = [i for c in caps[e] for i in c]
            q = [
                [
                    Vector((*(inset(lp, rings[0][0] if e == 0 else rings[-1][0]) if (rings[0][0] if e == 0 else rings[-1][0]) else lp)[i], 0))
                    for i in range(len(lp))
                ]
                for lp in loops
            ]
            if len(loops) == 1 and len(poly) == 4:
                tris = [(0, 1, 2, 3)]
            else:
                tris = tessellate_polygon(q)
            fl = [p for c in q for p in c]
            for t in tris:
                ar = sum(fl[t[i - 1]].x * fl[t[i]].y - fl[t[i]].x * fl[t[i - 1]].y for i in range(len(t)))
                if abs(ar) < 1e-10:
                    continue
                idx = [flat[i] for i in t]
                idx = idx if (ar > 0) == (e == 1) else idx[::-1]
                st, dm = self._st([V[i] for i in idx], let, lo, hi)
                F.append((idx, on.get(let, sk), st, dm, False))
        self.emit(V, F)

    def rbox(self, x, y, z, w, d, h, sk, r=0.03, seg=3, b=0.01, **kw):
        self.ext(rrect(w, d, r, seg, x, y), z, z + h, sk, b, "z", **kw)

    def plate(self, poly, y0, y1, sk, b=0.006, **kw):
        self.ext(poly, y0, y1, sk, b, "y", **kw)

    def side(self, poly, x0, x1, sk, b=0.006, **kw):
        self.ext(poly, x0, x1, sk, b, "x", **kw)

    def frame(self, x0, x1, z0, z1, y0, y1, t, sk, b=0.006, **kw):
        t = t if isinstance(t, (tuple, list)) else (t, t, t, t)  # 左 右 下 上
        self.ext(rect(x0, z0, x1, z1), y0, y1, sk, b, "y", holes=[rect(x0 + t[0], z0 + t[2], x1 - t[1], z1 - t[3])], **kw)

    # -- 旋转体：prof 从下往上 [(半径, 高)]，角度 0 在正面，往右增大 --
    def lathe(self, x, y, z, prof, sk, n=12, arc=None, f=0, fn=6, cap=(True, True), on=None, sm=None, ph=0, tol=0.03, nf=None, rep=1):
        """rep：整圈印刷重复几遍（只管 on 里的面）。"""
        if self._no(f):
            return
        prof = [tuple(p) for p in prof]
        if self.far:
            n = min(n, fn)
            prof = thin(prof, tol, False, 2)
            on = None
        a0, a1 = (math.radians(arc[0]), math.radians(arc[1])) if arc else (math.radians(ph), math.radians(ph) + TAU)
        full = arc is None
        m = n if full else n + 1
        V, R = [], []
        for r, h in prof:
            if r < 1e-6:
                R.append([len(V)] * m)
                V.append((x, y, z + h))
            else:
                R.append([len(V) + i for i in range(m)])
                V += [(x + r * math.sin(a0 + (a1 - a0) * i / n), y - r * math.cos(a0 + (a1 - a0) * i / n), z + h) for i in range(m)]
        ln = [0]
        for (r0, h0), (r1, h1) in zip(prof, prof[1:]):
            ln.append(ln[-1] + math.hypot(r1 - r0, h1 - h0))
        tot = max(ln[-1], 1e-9)
        rm = max(p[0] for p in prof)
        F = []
        dims = (rm * abs(a1 - a0), tot)
        for k in range(len(prof) - 1):
            s = skin(on[k]) if on and k < len(on) and on[k] else skin(sk)
            own = on and k < len(on) and on[k]
            for i in range(n):
                j = (i + 1) % m
                ua = i / n if not own else i * rep / n % 1
                ub = ua + (rep if own else 1) / n
                q = [(R[k][i], ua, 0), (R[k][j], ub, 0), (R[k + 1][j], ub, 1), (R[k + 1][i], ua, 1)]
                idx, st = [], []
                for v, u, e in q:
                    if v in idx:
                        continue
                    idx.append(v)
                    st.append((u, e if own else ln[k + e] / tot))
                if len(idx) > 2:
                    F.append((idx, s, st, dims if not own else (rm * abs(a1 - a0), ln[k + 1] - ln[k]), False))
        if full:
            for e, r in ((0, 0), (1, -1)):
                if cap[e] and prof[r][0] > 1e-6:
                    idx = R[r] if e else R[r][::-1]
                    st = [((V[i][0] - x) / prof[r][0] * 0.5 + 0.5, (V[i][1] - y) / prof[r][0] * 0.5 + 0.5) for i in idx]
                    F.append((idx, skin(sk), st, (2 * prof[r][0],) * 2, False))
        self.emit(V, F, sm=sm, nrm=nf)

    def cyl(self, x, y, z, r, h, sk, n=12, b=0, r2=None, **kw):
        r2 = r if r2 is None else r2
        b = 0 if self.far else min(b, h * 0.45, r * 0.6, max(r2, 1e-4) * 0.6)
        self.lathe(x, y, z, [(r - b, 0), (r, b), (r2, h - b), (r2 - b, h)] if b else [(r, 0), (r2, h)], sk, n, **kw)

    def ball(self, x, y, z, r, sk, n=10, m=6, sz=1.0, lo=-90, hi=90, **kw):
        prof = [
            (max(0, r * math.cos(math.radians(lo + (hi - lo) * i / m))), r * sz * math.sin(math.radians(lo + (hi - lo) * i / m)))
            for i in range(m + 1)
        ]
        prof = [(0 if q < 1e-5 else q, h) for q, h in prof]
        self.lathe(x, y, z, prof, sk, n, **kw)

    # -- 扫掠：圆管或矩形扁条 --
    def tube(self, pts, r, sk, n=6, closed=False, caps=True, f=0, fn=3, up=None, flat=None, sm=None, tol=0.03, roll=0):
        """flat=(宽, 厚) 时扫矩形，up 是宽度方向。"""
        if self._no(f):
            return
        sk = skin(sk)
        pts = [Vector(p) for p in pts]
        if self.far:
            pts = [Vector(p) for p in thin(pts, tol, closed, 3 if closed else 2)]
            n = min(n, fn)
        m = len(pts)
        T = []
        for i in range(m):
            a = pts[i] - pts[i - 1] if (i or closed) else None
            b = pts[(i + 1) % m] - pts[i] if (i < m - 1 or closed) else None
            t = (a.normalized() if a else Vector()) + (b.normalized() if b else Vector())
            T.append(t.normalized() if t.length > 1e-9 else (b or a).normalized())
        t0 = T[0]
        N = Vector(up) if up else (Vector((0, 0, 1)) if abs(t0.z) < 0.9 else Vector((0, -1, 0)))
        N = (N - t0 * N.dot(t0)).normalized()
        V, ln = [], [0.0]
        if flat:
            a, b = flat[0] / 2, flat[1] / 2
            sec = [(-a, -b), (a, -b), (a, b), (-a, b)]
            ns = 4
        else:
            ns = n
            sec = [(math.cos(TAU * k / n + math.radians(roll)), math.sin(TAU * k / n + math.radians(roll))) for k in range(n)]
        for i in range(m):
            if i:
                ln.append(ln[-1] + (pts[i] - pts[i - 1]).length)
            if up:
                N = Vector(up)
                N = (N - T[i] * N.dot(T[i])).normalized()
            elif i:
                N = T[i - 1].rotation_difference(T[i]) @ N
                N = (N - T[i] * N.dot(T[i])).normalized()
            B = T[i].cross(N)
            q = 1.0
            if 0 < i < m - 1 or closed:
                d0 = (pts[i] - pts[i - 1]).normalized()
                q = 1 / max(0.5, T[i].dot(d0))
            rr = (r[i] if isinstance(r, (list, tuple)) else r) if not flat else 1
            for u, v in sec:
                V.append(pts[i] + N * (u * rr) + B * (v * rr * (q if flat else 1)))
        tot = ln[-1] + ((pts[0] - pts[-1]).length if closed else 0) or 1e-9
        F = []
        per = 2 * (flat[0] + flat[1]) if flat else TAU * (max(r) if isinstance(r, (list, tuple)) else r)
        for i in range(m if closed else m - 1):
            j = (i + 1) % m
            v0, v1 = ln[i] / tot, (ln[j] / tot if j else 1.0)
            for k in range(ns):
                q = (k + 1) % ns
                F.append(
                    (
                        [i * ns + k, i * ns + q, j * ns + q, j * ns + k],
                        sk,
                        [(k / ns, v0), ((k + 1) / ns, v0), ((k + 1) / ns, v1), (k / ns, v1)],
                        (per, tot),
                        False,
                    )
                )
        if caps and not closed and not self.far:
            for e, i in ((0, 0), (1, m - 1)):
                idx = [i * ns + k for k in range(ns)]
                F.append(
                    (
                        idx if e else idx[::-1],
                        sk,
                        [(0.5 + 0.5 * math.cos(TAU * k / ns), 0.5 + 0.5 * math.sin(TAU * k / ns)) for k in range(ns)],
                        (per / 3, per / 3),
                        False,
                    )
                )
        self.emit(V, F, sm=sm)

    def rod(self, p0, p1, r, sk, n=6, **kw):
        self.tube([p0, p1], r, sk, n, **kw)

    def bar(self, pts, w, t, sk, up=(1, 0, 0), **kw):
        self.tube(pts, 1, sk, 4, up=up, flat=(w, t), **kw)

    def ring(self, x, y, z, R, r, sk, n=16, m=6, axis="z", **kw):
        u, v = {"z": ("x", "y"), "y": ("x", "z"), "x": ("y", "z")}[axis]
        self.tube(arc3((x, y, z), R, 0, 360 * (n - 1) / n, n - 1, u + v), r, sk, m, closed=True, **kw)

    # -- 贴片：中心 (x,y,z)，朝 face 方向，rot 是平面内转角 --
    def decal(self, face, x, y, z, w, h, sk, rot=0, f=0, poly=None):
        if self._no(f):
            return
        a, s, b = SIDES[face]
        c, o = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        V, st = [], []
        for u, v in poly or ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)):
            du, dv = u * w * c - v * h * o, u * w * o + v * h * c
            p = [x, y, z]
            p[a] += du * s
            p[b] += dv * (1 if face != "b" else -1)
            V.append(p)
            st.append((u + 0.5, v + 0.5))
        self.emit(V, [(list(range(len(V))), skin(sk), st, (w, h), False)])

    def quad(self, pts, sk, st=None, dims=(0.3, 0.3), nrm=None, f=0, ao=None):
        if self._no(f):
            return
        self.emit(pts, [(list(range(len(pts))), skin(sk), st or [(0, 0), (1, 0), (1, 1), (0, 1)][: len(pts)], dims, False)], nrm=nrm, ao=ao)

    def grid(self, fn, nu, nv, sk, th=0.004, back=None, f=0, fu=2, fv=3, sm=80, dims=(1, 1), rim="btlr"):
        """曲面布料：fn(u,v) 给正面的点，法线 = du×dv，背面往里退 th；rim 里的边封口（b 下 t 上 l 左 r 右）。"""
        if self._no(f):
            return
        if self.far:
            nu, nv = min(nu, fu), min(nv, fv)
        sk, back = skin(sk), skin(back) if back else skin(sk)
        W = nu + 1
        P0 = [[Vector(fn(i / nu, j / nv)) for i in range(W)] for j in range(nv + 1)]
        V, F = [], []
        for j in range(nv + 1):
            for i in range(W):
                V.append(P0[j][i])
        for j in range(nv + 1):
            for i in range(W):
                du = P0[j][min(nu, i + 1)] - P0[j][max(0, i - 1)]
                dv = P0[min(nv, j + 1)][i] - P0[max(0, j - 1)][i]
                V.append(P0[j][i] - du.cross(dv).normalized() * th)
        o = W * (nv + 1)
        at = lambda i, j: j * W + i
        uv = lambda i, j: (i / nu, j / nv)
        for j in range(nv):
            for i in range(nu):
                q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                F.append(([at(*p) for p in q], sk, [uv(*p) for p in q], dims, False))
                F.append(([o + at(*p) for p in q[::-1]], back, [(1 - uv(*p)[0], uv(*p)[1]) for p in q[::-1]], dims, False))
        ring = (
            [(i, 0, "b") for i in range(nu)]
            + [(nu, j, "r") for j in range(nv)]
            + [(i, nv, "t") for i in range(nu, 0, -1)]
            + [(0, j, "l") for j in range(nv, 0, -1)]
        )
        if not self.far:
            for k in range(len(ring)):
                if ring[k][2] not in rim:
                    continue
                a, b = ring[k][:2], ring[(k + 1) % len(ring)][:2]
                F.append(
                    (
                        [o + at(*a), o + at(*b), at(*b), at(*a)],
                        sk,
                        None if sk.mode == "strip" else [uv(*a), uv(*b), uv(*b), uv(*a)],
                        (th, th),
                        sk.mode != "strip" and sk.mat != LEAF,
                    )
                )
        self.emit(V, F, sm=sm)

    # -- 植物 --
    def card(self, p, out, w, h, sk, roll=0, ctr=None, ao=None, two=True, tilt=0, f=0):
        """叶簇贴片：朝 out，法线按球面，正反两面错开 1 毫米。"""
        if self._no(f):
            return
        out = Vector(out).normalized()
        up = Vector((0, 0, 1)) if abs(out.z) < 0.95 else Vector((0, 1, 0))
        R = up.cross(out).normalized()
        U = out.cross(R).normalized()
        c, s = math.cos(math.radians(roll)), math.sin(math.radians(roll))
        R, U = R * c + U * s, U * c - R * s
        p = Vector(p)
        ctr = Vector(ctr) if ctr is not None else None
        M = self.M[-1]
        nr = (lambda q: (q - M @ ctr) + Vector((0, 0, 0.03))) if ctr is not None else None
        V = [p - R * w / 2 - U * h / 2, p + R * w / 2 - U * h / 2, p + R * w / 2 + U * h / 2, p - R * w / 2 + U * h / 2]
        self.emit(V, [([0, 1, 2, 3], sk, [(0, 0), (1, 0), (1, 1), (0, 1)], (w, h), False)], nrm=nr, ao=ao)
        if two:
            V = [q - out * 0.001 for q in V]
            self.emit(V, [([1, 0, 3, 2], sk, [(1, 0), (0, 0), (0, 1), (1, 1)], (w, h), False)], nrm=nr, ao=ao)

    def tuft(self, x, y, z, w, h, sk, n=3, rz=0, ao=(0.80, 1.0), lean=0, f=0):
        """交叉立片：草、蕨。"""
        for k in range(n):
            a = math.radians(rz + 180 * k / n)
            d = Vector((math.cos(a), math.sin(a), 0))
            o = Vector((-d.y, d.x, 0))
            b = Vector((x, y, z))
            t = b + Vector((0, 0, h)) + o * lean
            zz = (self.M[-1] @ b).z
            up = lambda q: Vector((0, 0, 1)) + o * 0.2
            aof = lambda q: ao[0] + (ao[1] - ao[0]) * max(0, min(1, (q.z - zz) / h))
            for sgn, e in ((1, 0), (-1, 0.001)):
                V = [b - d * w / 2 + o * e, b + d * w / 2 + o * e, t + d * w / 2 + o * e, t - d * w / 2 + o * e]
                q = [(0, 0), (1, 0), (1, 1), (0, 1)]
                if sgn < 0:
                    V, q = V[::-1], q[::-1]
                if not self._no(f):
                    self.emit(V, [([0, 1, 2, 3], sk, q, (w, h), False)], nrm=up, ao=aof)

    def bush(self, x, y, z, rx, ry, rz, sks, n=14, size=0.2, core="leaf_dd", f=0, sway=0.35, top=False):
        """圆灌木：深色内芯 + 一层叶簇贴片。z 是中心高度。"""
        if self._no(f):
            return
        z0 = z - rz
        with self.wind(lambda p: sway * max(0, (p.z - z0) / (2 * rz))):
            with self.at(x, y, z, s=(rx * 0.80, ry * 0.80, rz * 0.80)):
                self.ball(0, 0, 0, 1, core if not self.far else "leaf_d", 8 if not self.far else 5, 5 if not self.far else 3, f=f, fn=6)
            if self.far:
                a = lambda q: 0.95
                for sk, d in ((sks[0], (0, -1, 0.15)), (sks[1 % len(sks)], (0, 1, 0.15)), (sks[-1], (0, -0.2, 1))):
                    self.card(
                        (x + d[0] * rx * 0.5, y + d[1] * ry * 0.5, z + d[2] * rz * 0.55),
                        d,
                        rx * 2.2,
                        (rz if abs(d[1]) > 0.5 else ry) * 2.2,
                        sk,
                        0,
                        (x, y, z - rz * 0.2),
                        a,
                        f=f,
                    )
                return
            for i in range(n):
                t = (i + 0.5) / n
                ph = math.acos(1 - (1.25 if not top else 1.0) * t)
                th = i * 2.39996 + self.rng.uniform(-0.2, 0.2)
                d = Vector((math.sin(ph) * math.sin(th), -math.sin(ph) * math.cos(th), math.cos(ph)))
                p = Vector((x + d.x * rx * 0.82, y + d.y * ry * 0.82, z + d.z * rz * 0.82))
                out = d + Vector([self.rng.uniform(-0.3, 0.3) for _ in range(3)])
                s = size * self.rng.uniform(0.88, 1.16)
                zz = self.M[-1] @ Vector((x, y, z))
                a = lambda q: max(0.60, min(1, 0.80 + 0.22 * (q.z - zz.z) / rz))
                self.card(p, out, s, s, sks[i % len(sks)], self.rng.uniform(-40, 40), (x, y, z - rz * 0.2), a)

    def leaf(self, p, d, L_, w, sk, droop=0.25, f=0):
        """实体叶片：两片折面，两面可见。"""
        if self._no(f):
            return
        p, d = Vector(p), Vector(d).normalized()
        s = d.cross(Vector((0, 0, 1)))
        s = s.normalized() if s.length > 1e-4 else Vector((1, 0, 0))
        u = s.cross(d).normalized()
        tip = p + d * L_ - Vector((0, 0, droop * L_))
        mid = p + d * L_ * 0.5 + u * w * 0.05
        a, b = mid + s * w / 2 + u * w * 0.22, mid - s * w / 2 + u * w * 0.22
        th = -u * 0.0012
        V = [p, a, tip, b, mid]
        self.emit(
            V,
            [
                ([0, 4, 3], skin(sk), None, (w, L_), False),
                ([4, 2, 3], skin(sk), None, (w, L_), False),
                ([0, 1, 4], skin(sk), None, (w, L_), False),
                ([4, 1, 2], skin(sk), None, (w, L_), False),
            ],
            sm=20,
        )
        V2 = [q + th for q in V]
        self.emit(
            V2,
            [
                ([3, 4, 0], skin(sk), None, (w, L_), False),
                ([3, 2, 4], skin(sk), None, (w, L_), False),
                ([4, 1, 0], skin(sk), None, (w, L_), False),
                ([2, 1, 4], skin(sk), None, (w, L_), False),
            ],
            sm=20,
        )

    def bolt(self, face, x, y, z, r=0.011, sk="steel", h=0.006):
        a = Vector(AXN[face])
        p = Vector((x, y, z))
        self.tube([p, p + a * h], r, sk, 6, caps=True)

    def stick(self, x, z, y=-0.3, since=0):
        """从正面（本地 -Y）往里打一条线，返回碰到的表面点和贴合它的转角，好把眼睛、贴纸贴实。"""
        M = self.M[-1]
        Mi = M.inverted()
        o, d = M @ Vector((x, y, z)), (M.to_3x3() @ Vector((0, 1, 0))).normalized()
        best = None
        for F in self.buf.F[since:]:
            for i in range(1, len(F.idx) - 1):
                a, b, c = (self.buf.V[F.idx[q]] for q in (0, i, i + 1))
                h = intersect_ray_tri(a, b, c, d, o, True)
                if h is not None and (best is None or (h - o).length < best[0]):
                    best = ((h - o).length, h, (b - a).cross(c - a))
        p = Mi @ best[1]
        n = (Mi.to_3x3() @ best[2]).normalized()
        return dict(x=p.x, y=p.y, z=p.z, rz=math.degrees(math.atan2(n.x, -n.y)), rx=-math.degrees(math.asin(max(-1, min(1, n.z)))))

    # -- 登记 --
    def sit(self, x, y, z, dx=0, dy=-1):
        self.sits.append(((x, y, z), (dx, dy)))

    def lamp(self, x, y, z, color, rng):
        self.lamps.append(((x, y, z), color, rng))

    def hook(self, x, y, z):
        self.hooks.append((x, y, z))

    def solid(self, x, y, z, w, d, h, rz=0):
        self.solids.append(((x, y, z + h / 2), (w, d, h), rz))  # 贴身的碰撞盒，z 是底

    # ------------------------------------------------------------ 收尾
    def bounds(self):
        V = [v for b in self.bufs.values() for v in b.V]
        return [min(v[i] for v in V) for i in range(3)], [max(v[i] for v in V) for i in range(3)]

    def fit(self, size, keep=""):
        """把外形微调到清单尺寸（只允许 6% 以内），并把底面中心放回原点；keep 里的轴不居中。返回变换，远景简模照用。"""
        lo, hi = self.bounds()
        sc, sh = [], []
        for i in range(3):
            e = hi[i] - lo[i]
            s = size[i] / e if size[i] else 1.0
            assert 0.94 < s < 1.06, (self.id, "xyz"[i], "实际", round(e, 3), "清单", size[i])
            sc.append(s)
            sh.append(0 if "xyz"[i] in keep else -(lo[i] + hi[i]) / 2 if i < 2 else -hi[i] if self.hang else -lo[i])
        return self.apply((sh, sc))

    def apply(self, xf):
        sh, sc = xf
        fx = lambda p: Vector([(p[i] + sh[i]) * sc[i] for i in range(3)])
        for b in self.bufs.values():
            b.V = [fx(v) for v in b.V]
            b.origin = fx(b.origin)
        self.sits = [(tuple(fx(p)), d) for p, d in self.sits]
        self.lamps = [(tuple(fx(p)), c, r) for p, c, r in self.lamps]
        self.hooks = [tuple(fx(p)) for p in self.hooks]
        self.solids = [(tuple(fx(p)), s, a) for p, s, a in self.solids]
        return xf

    def tris(self):
        """三角化 + 加权法线。返回 {部件: (V, W, [(ijk, uv3, mat, b, n3, ao3|None, aomin, pid)])}"""
        out = OrderedDict()
        for nm, b in self.bufs.items():
            T_ = []
            for fc in b.F:
                k = len(fc.idx)
                P_ = [b.V[i] for i in fc.idx]
                if k == 3:
                    tr = [(0, 1, 2)]
                elif k == 4:
                    q = lambda i, j, l: (P_[j] - P_[i]).cross(P_[l] - P_[i])
                    n = q(0, 1, 2) + q(0, 2, 3)
                    bad = q(0, 1, 2).dot(n) <= 0 or q(0, 2, 3).dot(n) <= 0
                    tr = [(0, 1, 2), (0, 2, 3)] if ((P_[0] - P_[2]).length <= (P_[1] - P_[3]).length + 1e-6 and not bad) else [(0, 1, 3), (1, 2, 3)]
                else:
                    n = Vector()
                    for i in range(k):
                        n += P_[i - 1].cross(P_[i])
                    tr = []
                    for t in tessellate_polygon([P_]):
                        tr.append(tuple(t) if (P_[t[1]] - P_[t[0]]).cross(P_[t[2]] - P_[t[0]]).dot(n) > 0 else tuple(t[::-1]))
                for t in tr:
                    c = (P_[t[1]] - P_[t[0]]).cross(P_[t[2]] - P_[t[0]])
                    a = c.length / 2
                    if a < 1e-9:
                        continue
                    T_.append(
                        [
                            tuple(fc.idx[i] for i in t),
                            tuple(fc.uv[i] for i in t),
                            fc.mat,
                            fc.b,
                            tuple(fc.nrm[i] for i in t) if fc.nrm else None,
                            tuple(fc.ao[i] for i in t) if fc.ao else None,
                            fc.aomin,
                            fc.pid,
                            c / (2 * a),
                            a,
                            fc.sm,
                        ]
                    )
            adj, grp = {}, {}
            for t in T_:
                t.append((t[7], round(t[8].x, 2), round(t[8].y, 2), round(t[8].z, 2)))
                grp[t[11]] = grp.get(t[11], 0) + t[9]  # 同一平面整块算权重，圆角旁的细长三角不会把法线带歪
            for i, t in enumerate(T_):
                for v in t[0]:
                    adj.setdefault(v, []).append(i)
            res = []
            for t in T_:
                if t[4] is None:
                    ns = []
                    for c, v in enumerate(t[0]):
                        s = Vector((0, 0, 0))
                        lim = math.cos(math.radians(t[10]))
                        for j in adj[v]:
                            o = T_[j]
                            if o[8].dot(t[8]) < lim:
                                continue
                            q = o[0].index(v)
                            e1, e2 = b.V[o[0][(q + 1) % 3]] - b.V[v], b.V[o[0][(q + 2) % 3]] - b.V[v]
                            s += o[8] * (grp[o[11]] * e1.angle(e2, 0))
                        ns.append(s.normalized() if s.length > 1e-12 else t[8])
                    t[4] = tuple(ns)
                res.append((t[0], t[1], t[2], t[3], t[4], t[5], t[6], t[7]))
            out[nm] = (b.V, b.W, res)
        return out


# ---------------------------------------------------------------- 环境光遮蔽（射线）
def _dirs(n=40):
    out = []
    for i in range(n):
        z = 1 - 2 * (i + 0.5) / n
        r = math.sqrt(1 - z * z)
        a = i * 2.39996
        out.append(Vector((r * math.cos(a), r * math.sin(a), z)))
    return out


DIRS = _dirs()


def bake_ao(parts, dist, ground):
    """每个角 0.55–1；玻璃、叶片不挡光。"""
    V, F = [], []
    for v, _, T_ in parts.values():
        o = len(V)
        V += v
        F += [tuple(o + i for i in t[0]) for t in T_ if t[2] not in (GLASS, LEAF)]
    if ground:
        o = len(V)
        V += [Vector((-9, -9, -0.0005)), Vector((9, -9, -0.0005)), Vector((9, 9, -0.0005)), Vector((-9, 9, -0.0005))]
        F += [(o, o + 1, o + 2), (o, o + 2, o + 3)]
    bvh = BVHTree.FromPolygons(V, F)
    out = {}
    for nm, (v, _, T_) in parts.items():
        acc = {}
        keys = []
        for t in T_:
            c = (v[t[0][0]] + v[t[0][1]] + v[t[0][2]]) / 3
            kk = []
            for q in range(3):
                n = t[4][q]
                k = (t[0][q], round(n.x, 1), round(n.y, 1), round(n.z, 1))
                d = c - v[t[0][q]]
                e = acc.setdefault(k, [Vector((0, 0, 0)), n, 0])
                e[0] += d.normalized() * max(min(0.02, d.length * 0.4), min(0.22, d.length * 0.20)) if d.length > 1e-9 else Vector()
                e[2] += 1
                kk.append(k)
            keys.append(kk)
        val = {}
        for k, (d, n, m) in acc.items():
            for q in (1, 1.9, 0.35):  # 采样点刚好落进螺丝之类的小零件里，就换个地方再采
                p = v[k[0]] + d / m * q + n * 0.004
                occ = tot = skip = 0.0
                for r in DIRS:
                    w = r.dot(n)
                    if w < 0.08:
                        continue
                    h = bvh.ray_cast(p, r, dist)
                    if h[0] is not None and h[3] < 0.03 and r.dot(h[1]) > 0:
                        skip += w
                        continue
                    tot += w
                    if h[0] is not None:
                        occ += w * (1 - h[3] / dist) ** 0.8
                if skip < tot:
                    break
            val[k] = 1 - 0.72 * occ / max(tot, 1e-6)
        out[nm] = [[min(1, max(0.55, t[6], t[5][q] if t[5] else val[kk[q]])) for q in range(3)] for t, kk in zip(T_, keys)]
    return out


# ---------------------------------------------------------------- Blender
def materials():
    for m in MATS:
        if m not in bpy.data.materials:
            bpy.data.materials.new(m)
    return bpy.data.materials


def to_objects(kit, suffix="", ao=True):
    """建根 Empty 和网格对象（未链接父级以外的东西）。返回 (root, [objects])"""
    parts = kit.tris()
    aos = bake_ao(parts, kit.aod, kit.ground) if ao else None
    mats = materials()
    root = bpy.data.objects.new(kit.id + suffix, None)
    root.empty_display_size = 0.2
    bpy.context.scene.collection.objects.link(root)
    objs = []
    for nm, (V, W, T_) in parts.items():
        if not T_:
            continue
        o = kit.bufs[nm].origin
        used = sorted({i for t in T_ for i in t[0]})
        mp = {v: i for i, v in enumerate(used)}
        name = (kit.id + suffix + "_mesh") if nm == "body" else nm + suffix
        me = bpy.data.meshes.new(name)
        me.from_pydata([V[i] - o for i in used], [], [tuple(mp[i] for i in t[0]) for t in T_])
        slots = [m for m in MATS if any(t[2] == m for t in T_)]
        for m in slots:
            me.materials.append(mats[m])
        me.polygons.foreach_set("material_index", [slots.index(t[2]) for t in T_])
        me.polygons.foreach_set("use_smooth", [True] * len(T_))
        uv = me.uv_layers.new(name="UV0")
        uv.data.foreach_set("uv", [c for t in T_ for q in t[1] for c in q])
        col = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
        buf = []
        for i, t in enumerate(T_):
            for q in range(3):
                buf += [aos[nm][i][q] if aos else 1.0, W[t[0][q]], t[3], 1.0]
        col.data.foreach_set("color_srgb", buf)
        me.color_attributes.active_color = col
        me.color_attributes.render_color_index = 0
        me.normals_split_custom_set([n for t in T_ for n in t[4]])
        me.update()
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        ob.location = o
        ob.parent = root
        objs.append(ob)
    return root, objs


SETTINGS = dict(
    axis_forward="-Z",
    axis_up="Y",
    apply_scale_options="FBX_SCALE_UNITS",
    bake_space_transform=True,
    mesh_smooth_type="FACE",
    object_types={"MESH", "EMPTY"},
    use_selection=True,
    add_leaf_bones=False,
    bake_anim=False,
    use_mesh_modifiers=True,
    path_mode="STRIP",
    use_custom_props=True,
)  # 照抄 cache_sea_deep/export_fbx.py


def export_fbx(path, root, objs):
    """单件不转 180°。时间戳固定，重跑字节一致。"""
    import datetime
    from io_scene_fbx import export_fbx_bin as ex

    class Fixed(datetime.datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 4, 7, 9, 0, 0)

    old = ex.datetime.datetime
    try:
        ex.datetime.datetime = Fixed
    except (AttributeError, TypeError):
        ex.datetime = type("D", (), {"datetime": Fixed})
    try:
        bpy.context.view_layer.update()
        bpy.ops.object.select_all(action="DESELECT")
        for o in [root] + objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = root
        bpy.ops.export_scene.fbx(filepath=str(path), **SETTINGS)
    finally:
        try:
            ex.datetime.datetime = old
        except (AttributeError, TypeError):
            pass
