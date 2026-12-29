"""随身小物：书包、挎包、相机、耳机、工作牌、袖标、工具包、钥匙、软尺、毛巾、手套、链子、创可贴……

    parts = gear.build(st=gear.WEAR["cap_kid"])                    # 不知道里面穿什么：按 Style.loose 的布厚空出来
    w = gear.wear(w, "cap_kid")                                    # 组装用这个：贴着 w 里已有的衣服量，套手套的手顺便换掉

带子都是「拉紧的绳子」：先给几个控制点，再一边收紧一边从衣服外壳里顶出来，所以换了衣服厚薄不用改数。
硬物的尺寸写的是做好以后的真实厘米：体型会把母版拉宽压扁，放的时候按骨头的缩放反着除一遍，胖人身上的钥匙圈才还是圆的。
贴图是一张图集：每块料子登记宽高和一个画法，cloth 一张（gear），硬的、金属的一张（gear_hard），手套沿用手的展开图（gear_glove）。
"""
import os
from dataclasses import dataclass, replace
from functools import lru_cache

import numpy as np

import body as B
import cast
import mesh
import parts as PT
import shape as SH
from parts import Mat, Part

TRUNK = ("Hips", "Spine", "Spine1", "Spine2")
CHEST = TRUNK + ("Neck", "LeftShoulder", "RightShoulder")
FEEL = dict(kind="ribbon", stiff=.66, drag=.48, gravity=.40, radius=.010, limit=22)


# ---- 小工具 ------------------------------------------------------------------------------------------
def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def step(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float) / 255


def mix(a, b, k):
    c = rgb(a) * (1 - k) + rgb(b) * k
    return "#%02X%02X%02X" % tuple(int(round(x * 255)) for x in c)


def smooth(a, n=1, ends=True):
    """沿一条线抹匀，两头不动。"""
    a = np.array(a, float)
    for _ in range(n):
        b = a.copy()
        b[1:-1] = (a[:-2] + 2 * a[1:-1] + a[2:]) / 4
        if not ends:
            b[0], b[-1] = (a[0] + a[1]) / 2, (a[-1] + a[-2]) / 2
        a = b
    return a


def rrect(w, h, top, bot=None, n=5, most=None):
    """圆角矩形，逆时针，从底边正中起；左右对称，正上正下各有一点。most 给了，直边上每隔这么多厘米加一点，要鼓、要塌的大面用。"""
    bot = top if bot is None else bot
    half = [(0, -h / 2)]
    for r, cy, a0 in ((bot, -h / 2 + bot, -90), (top, h / 2 - top, 0)):
        for a in np.radians(np.linspace(a0, a0 + 90, n)):
            half.append((w / 2 - r + r * np.cos(a), cy + r * np.sin(a)))
    half.append((0, h / 2))
    half = np.array(half)
    half = half[np.concatenate([[True], np.linalg.norm(np.diff(half, axis=0), axis=1) > .02])]
    if most:
        q = [half[:1]]
        for a, b in zip(half[:-1], half[1:]):
            m = max(int(np.ceil(np.linalg.norm(b - a) / most)), 1)
            q.append(a + (b - a) * (np.arange(1, m + 1) / m)[:, None])
        half = np.concatenate(q)
    return np.concatenate([half, half[-2:0:-1] * [-1, 1]])


def inset(p, d):
    """多边形往里收 d。"""
    e = unit(np.roll(p, -1, 0) - p)
    n = np.stack([-e[:, 1], e[:, 0]], -1)
    m = unit(n + np.roll(n, 1, 0))
    return p + m * d / np.maximum((m * n).sum(1, keepdims=True), .5)


# ---- 画贴图 ------------------------------------------------------------------------------------------
class Brush:
    """一块料子的画布，单位厘米，原点在左下。"""

    def __init__(self, w, h, ppc):
        self.w, self.h = w, h
        nx, ny = max(int(np.ceil(w * ppc)), 4), max(int(np.ceil(h * ppc)), 4)
        self.X, self.Y = np.meshgrid((np.arange(nx) + .5) / nx * w, (np.arange(ny) + .5) / ny * h)
        self.px = w / nx
        self.c = np.ones((ny, nx, 3))

    def fill(self, color):
        self.c[:] = rgb(color)
        return self

    def lay(self, m, color, k=1.):
        m = np.clip(m, 0, 1)[..., None] * k
        self.c += (rgb(color) - self.c) * m
        return self

    def soft(self, d, w=None):
        """距离（正数在里面）变成遮罩，边上只留一两个像素的过渡。"""
        w = w or 2 * self.px
        return step(d / w + .5)

    def box(self, x0, y0, x1, y1, r=0.):
        cx, cy, hw, hh = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2 - r, (y1 - y0) / 2 - r
        qx, qy = np.abs(self.X - cx) - hw, np.abs(self.Y - cy) - hh
        return r - np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) - np.minimum(np.maximum(qx, qy), 0)

    def disc(self, x, y, r):
        return r - np.hypot(self.X - x, self.Y - y)

    def poly(self, pts):
        """多边形的有向距离，里面为正。"""
        p = np.asarray(pts, float)
        d, odd = np.full(self.X.shape, np.inf), np.zeros(self.X.shape, bool)
        for a, b in zip(p, np.roll(p, -1, 0)):
            d = np.minimum(d, self._seg(a, b)[0])
            if abs(b[1] - a[1]) > 1e-9:
                odd ^= ((a[1] > self.Y) != (b[1] > self.Y)) & (self.X < (b[0] - a[0]) * (self.Y - a[1]) / (b[1] - a[1]) + a[0])
        return np.where(odd, d, -d)

    def _seg(self, a, b):
        e = b - a
        t = np.clip(((self.X - a[0]) * e[0] + (self.Y - a[1]) * e[1]) / max(e @ e, 1e-9), 0, 1)
        return np.hypot(self.X - a[0] - t * e[0], self.Y - a[1] - t * e[1]), t

    def near(self, pts, closed=False):
        """到折线的距离和弧长位置。"""
        p = np.asarray(pts, float)
        p = np.concatenate([p, p[:1]]) if closed else p
        d, s, at = np.full(self.X.shape, np.inf), np.zeros(self.X.shape), 0.
        for a, b in zip(p[:-1], p[1:]):
            L = np.linalg.norm(b - a)
            q, t = self._seg(a, b)
            m = q < d
            d[m], s[m] = q[m], at + t[m] * L
            at += L
        return d, s, at

    def line(self, pts, w, color, k=1., closed=False):
        d, _, _ = self.near(pts, closed)
        return self.lay(self.soft(w / 2 - d), color, k)

    def stitch(self, pts, color, w=.10, dash=.42, gap=.22, k=1., closed=False):
        d, s, _ = self.near(pts, closed)
        on = np.minimum(s % (dash + gap), dash - s % (dash + gap))
        return self.lay(self.soft(w / 2 - d) * self.soft(on), color, k)

    def fold(self, p0, p1, w, color, bend=0., k=1., lean=.35):
        """一道折痕：两头尖的柳叶，一侧利落、另一侧稍虚。w 正负决定鼓向哪边。"""
        p0, p1 = np.array(p0, float), np.array(p1, float)
        e = p1 - p0
        L = np.linalg.norm(e)
        e /= L
        x, y = self.X - p0[0], self.Y - p0[1]
        t = (x * e[0] + y * e[1]) / L
        s = (-x * e[1] + y * e[0]) - bend * 4 * t * (1 - t)
        u = np.clip(t, 0, 1)
        g = abs(w) * np.sin(np.pi * u ** .8) ** 1.1
        s = s * np.sign(w)
        m = self.soft(s + 2 * self.px) * step((g - s) / (lean * abs(w) + 1e-6)) * (t > 0) * (t < 1)
        return self.lay(m, color, k)

    def border(self):
        return np.minimum(np.minimum(self.X, self.w - self.X), np.minimum(self.Y, self.h - self.Y))


def plain(color, dark=None, edge=.0):
    def f(b):
        b.fill(color)
        if dark:
            b.lay(b.soft(edge - b.border()), dark)
    return f


def metal(base, dark, light):
    """竖着的反光条：u 从正对外的一侧走到背面，亮、暗、再微亮。"""
    def f(b):
        b.fill(base)
        u = b.X / b.w
        b.lay(b.soft(.13 - np.abs(u - .24), .06), light)
        b.lay(b.soft(.17 - np.abs(u - .66), .06), dark)
    return f


STEEL = ("#A9AEBB", "#676B7C", "#F4F6FA")
BRASS = ("#C79A45", "#7C5528", "#FFF0B4")
GOLD = ("#DDB04A", "#93652A", "#FFF3BE")
BLACK = ("#33323A", "#1F1E26", "#6C6B78")


# ---- 形体 --------------------------------------------------------------------------------------------
@dataclass
class Piece:
    v: np.ndarray
    f: list
    uv: np.ndarray                    # 厘米，在自己那块料子里
    size: tuple                       # 料子的宽高


def slab(out, prof, a, b, mirror=False, deform=None):
    """轮廓 out（厘米，从外面看逆时针）沿 z 叠成一块。prof 每行 (z, 往里收多少[, 朝中心缩几成])，从背面到正面；
    a..b 圈之间算侧面，前后各封一张脸。返回 {"front","side","back"}。"""
    out = np.asarray(out, float)
    prof = [tuple(q) for q in prof]
    if min(np.ptp(out, 0)) > 4 and len(prof) - 1 - b < 2 and len(prof[-1]) < 3:                # 大平面再收一圈：倒角的明暗只留在边上，不会顺着扇形拉出一个叉
        prof.append((prof[-1][0] + .02, prof[-1][1] + .45))
    mid = (out.max(0) + out.min(0)) / 2
    lo, wh = out.min(0), np.ptp(out, 0)
    rows = []
    for z, d, *k in prof:
        p = inset(out, d) if d else out.copy()
        p = mid + (p - mid) * (k[0] if k else 1)
        rows.append(np.column_stack([p, np.full(len(p), float(z))]))
    n, D = len(out), deform or (lambda v: v)
    res = {}
    face = lambda v, back: np.column_stack([np.abs(v[:, 0] - mid[0]) if mirror else (wh[0] + lo[0] - v[:, 0] if back else v[:, 0] - lo[0]), v[:, 1] - lo[1]])
    size = (wh[0] / 2 if mirror else wh[0], wh[1])

    def cap(rs, back):
        v = np.concatenate(rs + [np.append(mid, rs[0 if back else -1][0, 2])[None]])
        f = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(len(rs) - 1) for j in range(n)]
        c, o = len(v) - 1, 0 if back else (len(rs) - 1) * n
        f += [[o + (j + 1) % n, o + j, c] if back else [o + j, o + (j + 1) % n, c] for j in range(n)]
        return Piece(D(v), f, np.clip(face(v, back), 0, size), size)
    res["front"], res["back"] = cap(rows[b:], False), cap(rows[:a + 1], True)
    R = np.stack(rows[a:b + 1])
    R = np.concatenate([R, R[:, :1]], 1)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.concatenate([out, out[:1]]), axis=0), axis=1))])
    t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(R, axis=0), axis=2).mean(1))])
    if mirror:
        s = np.minimum(s, s[-1] - s)
    v, f = mesh.loft(R, closed=False)
    res["side"] = Piece(D(v), f, np.stack(np.meshgrid(s, t), -1).reshape(-1, 2), (s.max(), t[-1]))
    return res


def lathe(prof, n=16, caps=(True, True)):
    """绕 z 转一圈，prof 每行 (半径, z)。料子：横着是绕圈（对折），竖着沿母线走，封口也算在里面。"""
    p = [(r, z) for r, z in prof]
    p = ([(0., p[0][1])] if caps[0] and p[0][0] > 0 else []) + p + ([(0., p[-1][1])] if caps[1] and p[-1][0] > 0 else [])
    p = np.array(p, float)
    t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    th = np.arange(n) * 2 * np.pi / n
    u = np.abs((th + np.pi) % (2 * np.pi) - np.pi) / np.pi * 2.
    v, uv, idx = [], [], []
    for (r, z), y in zip(p, t):
        if r <= 0:
            idx.append([sum(map(len, v))] * n)
            v.append([(0, 0, z)]), uv.append([(1., y)])
        else:
            idx.append(list(range(sum(map(len, v)), sum(map(len, v)) + n)))
            v.append([(r * np.cos(a), r * np.sin(a), z) for a in th]), uv.append([(x, y) for x in u])
    f = []
    for a, b in zip(idx[:-1], idx[1:]):
        for j in range(n):
            q = [a[j], a[(j + 1) % n], b[(j + 1) % n], b[j]]
            q = [x for i, x in enumerate(q) if x != q[i - 1]]
            f.append(q)
    return Piece(np.concatenate(v), f, np.concatenate(uv), (2., t[-1]))


def frames(P, N=None, closed=False):
    """沿线的 (切向, 法向, 横向)。给了 N 就尽量朝着它，不给就平行移动。"""
    T = unit(np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else unit(np.gradient(P, axis=0))
    if N is None:
        N = np.zeros_like(P)
        g = np.eye(3)[np.abs(T[0]).argmin()]
        for i, t in enumerate(T):
            g = unit(g - t * (g @ t))
            N[i] = g
    N = unit(N - T * (N * T).sum(1, keepdims=True))
    return T, N, np.cross(N, T)


def tube(P, r, n=6, closed=False, N=None):
    """圆管。r 可以沿线变。料子宽 1 厘米（绕圈对折），长按弧长。两头收口。"""
    P = np.asarray(P, float)
    T, N, A = frames(P, N, closed)
    r = np.broadcast_to(np.asarray(r, float), (len(P),))
    th = np.arange(n) * 2 * np.pi / n
    R = P[:, None] + (A[:, None] * np.cos(th)[None, :, None] + N[:, None] * np.sin(th)[None, :, None]) * r[:, None, None]
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    if closed:
        s = np.minimum(s, s[-1] - s)
        R = np.concatenate([R, R[:1]])[:-1]
    v, f = mesh.loft(R, caps=(not closed, not closed))
    if closed:
        m = len(P)
        f += [[(m - 1) * n + j, (m - 1) * n + (j + 1) % n, (j + 1) % n, j] for j in range(n)]
    u = np.abs((th - np.pi / 2 + np.pi) % (2 * np.pi) - np.pi) / np.pi
    uv = np.stack([np.tile(u, len(P)), np.repeat(s, n)], -1)
    if not closed:
        uv = np.concatenate([uv, [[.5, 0], [.5, s[-1]]]])
    return Piece(v, f, uv, (1., max(s.max(), .1)))


def oval(a, b, n=10):
    t = np.arange(n) * 2 * np.pi / n
    return np.stack([a * np.cos(t), b * np.sin(t), 0 * t], -1)


# ---- 衣服外壳 ----------------------------------------------------------------------------------------
@lru_cache(1)
def _skin():
    """素体的蒙皮权重，和组装时搬给衣服的是同一份。"""
    import bpy
    import rig as R
    arm = R.armature(B.Body())
    s = R.Skin(arm)
    bpy.data.objects.remove(arm)
    s.arm = None
    return s


class Shell:
    """身上现有东西的最外一层。push(P, off) 把点顶到外面至少 off 米。"""
    SKIP = ("gear", "hand", "nail", "face_", "ear")

    def __init__(self, b, on, loose, without=()):
        from mathutils import Vector
        from mathutils.bvhtree import BVHTree
        L = 0. if on else loose
        q = [B.tube(lambda t, z: b.torso_at(t, z, L), np.linspace(.78, 1.355, 44)), B.tube(lambda t, z: b.neck_at(t, z, L * .4), np.linspace(1.34, 1.42, 9))]
        for s in (1, -1):
            q += [B.tube(lambda t, z: b.leg_at(t, z, L * .5, s), np.linspace(.84, .08, 50)), B.tube(lambda t, x: b.arm_at(t, x, L, s), np.linspace(.11, .52, 34))]
        q = [(v, B.outward(v, f)) for v, f in q]
        q += [(p.v, p.f) for p in on or () if not p.name.startswith(self.SKIP) and not p.name.startswith("hair") and not any(k in p.name for k in without)]
        v, f = mesh.join(q)
        f = [t for x in f for t in ([x[0], x[i], x[i + 1]] for i in range(1, len(x) - 1))]
        F = np.array(f)
        n = np.cross(v[F[:, 1]] - v[F[:, 0]], v[F[:, 2]] - v[F[:, 0]])
        ok = np.linalg.norm(n, axis=1) > 1e-10
        F, n, c = F[ok], unit(n[ok]), v[F[ok]].mean(1)
        t = BVHTree.FromPolygons(v.tolist(), F.tolist())
        free = np.array([t.ray_cast(Vector(a + d * .0012), Vector(d), .07)[0] is None for a, d in zip(c, n)])      # 里子、被盖住的都不算
        self.F, self.n, self.c, self.v = F[free], n[free], c[free], v
        self.V, self.whole = Vector, t
        self.make = lambda keep: (BVHTree.FromPolygons(v.tolist(), self.F[keep].tolist()), self.n[keep])
        self.all = self.make(np.ones(len(self.F), bool))
        self.trunk = self.make(~((np.abs(self.c[:, 0]) > .165) & (self.c[:, 2] > 1.13)))          # 躯干上的东西不认 T 姿里横着的袖子

    def near(self, P, trunk=True):
        t, n = self.trunk if trunk else self.all
        Q, N, d = np.zeros((len(P), 3)), np.zeros((len(P), 3)), np.zeros(len(P))
        for i, p in enumerate(P):
            h, _, j, _ = t.find_nearest(self.V(p))
            Q[i], N[i] = h, n[j]
            d[i] = (p - Q[i]) @ N[i]
        return d, Q, N

    def push(self, P, off, trunk=True):
        d, Q, N = self.near(P, trunk)
        k = d < off
        P = P.copy()
        P[k] = Q[k] + N[k] * np.broadcast_to(off, d.shape)[k][:, None]
        return P, N

    def hit(self, at, way, reach=.30, trunk=True):
        """从 at 沿 way 往外，最外面那层布在哪。返回 (点, 法线)。"""
        t, n = self.trunk if trunk else self.all
        way = unit(np.asarray(way, float))
        h, _, j, _ = t.ray_cast(self.V(np.asarray(at) + way * reach), self.V(-way), reach + .05)
        if h is None:                                                          # 正对着一道深褶，那里的面不算最外层：退回去找所有的面
            h, m, _, _ = self.whole.ray_cast(self.V(np.asarray(at) + way * reach), self.V(-way), reach + .05)
            if h is None:
                raise ValueError(f"{at} 朝 {way} 没碰到衣服")
            return np.array(h), np.array(m)
        return np.array(h), n[j]

    def patch(self, at, way, r=.02, trunk=True):
        """一小片布的平均法线和最高点：硬物要架在褶子尖上，不能照着一道褶子的朝向歪。"""
        way = unit(np.asarray(way, float))
        g = unit(np.cross(way, [0, 0, 1.]) if abs(way[2]) < .9 else np.array([1., 0, 0]))
        h = np.cross(way, g)
        pts = [self.hit(np.asarray(at) + (g * x + h * y) * r, way, trunk=trunk) for x in (-1, 0, 1) for y in (-1, 0, 1)]
        q = np.array([p for p, _ in pts])
        n = unit(np.mean([m for _, m in pts], 0))
        return q[4] + way * ((q - q[4]) @ way).max(), n

    def taut(self, ctrl, n, off, hold=.04, rounds=90, trunk=True, closed=False):
        """过 ctrl 的一条带子，收紧、顶出来，直到两头之间绷住。返回 (线, 法线)。"""
        P0 = mesh.catmull(np.concatenate([ctrl, ctrl[:1]]) if closed else ctrl, n + closed)[:n]
        P = P0.copy()
        for _ in range(rounds):
            m = (np.roll(P, 1, 0) + np.roll(P, -1, 0)) / 2
            q = P + .5 * (m - P) + hold * (P0 - P)
            if not closed:
                q[0], q[-1] = P0[0], P0[-1]
            P, N = self.push(q, off, trunk)
        for _ in range(6):
            N = unit(N + (np.roll(N, 1, 0) + np.roll(N, -1, 0)) / 2) if closed else unit(smooth(N, 1, False))
        return P, N


# ---- 记账、排图、出件 ----------------------------------------------------------------------------------
class Frame:
    """硬物的坐标系：x 往右、y 往上、z 朝外（都是从外面看）。局部厘米 -> 母版世界坐标，体型的缩放先除掉。"""

    def __init__(self, at, z, up, W, S):
        z = unit(np.asarray(z, float))
        y = unit(np.asarray(up, float) - z * (np.asarray(up, float) @ z))
        self.at, self.M, self.W, self.S = np.asarray(at, float), np.stack([np.cross(y, z), y, z]), W, S

    def __call__(self, v):
        return self.at + (np.asarray(v, float) * .01) @ self.M / self.S

    def move(self, v, tilt=0., spin=0., yaw=0.):
        """同一块硬物上再装一个小件：挪到局部 v，再绕 x（tilt）、z（spin）、y（yaw）转几度。"""
        a, b, c = np.radians([tilt, spin, yaw])
        X = np.array([[1, 0, 0], [0, np.cos(a), np.sin(a)], [0, -np.sin(a), np.cos(a)]])
        Z = np.array([[np.cos(b), np.sin(b), 0], [-np.sin(b), np.cos(b), 0], [0, 0, 1]])
        Y = np.array([[np.cos(c), 0, -np.sin(c)], [0, 1, 0], [np.sin(c), 0, np.cos(c)]])
        f = object.__new__(Frame)
        f.at, f.M, f.W, f.S = self(v), X @ Z @ Y @ self.M, self.W, self.S
        return f


class Kit:
    fixed = False                     # 图集已经排好：穿在身上的这一份和画贴图的那一份必须用同一张排法

    def __init__(self, b, st, on=None):
        self.b, self.st, self.shell = b, st, Shell(b, on, st.loose)
        s = cast.SHAPE.get(st.who) or SH.Shape()
        self.fit = SH.Fit(s, b)
        self.items, self.sheets, self.chains, self.item = {}, ({}, {}), {}, None
        self.worn = on or ()
        self.under = Shell(b, on, st.loose, ("collar",)) if any("collar" in p.name for p in on or ()) else self.shell      # 挂脖子的带子从衬衫翻领底下走

    # 权重和坐标系
    def scale(self, W):
        return sum(w * self.fit._affine("mixamorig:" + k)[0] for k, w in W.items())

    def spot(self, p, only=TRUNK):
        s = _skin()
        w = s.at([p], only)[0]
        W = {n.split(":")[-1]: float(x) for n, x in zip(s.names, w) if x > .03}
        t = sum(W.values())
        return {k: x / t for k, x in W.items()}

    def frame(self, at, z, up=(0, 0, 1), bone=None, only=TRUNK):
        """贴在 at 上的硬物。不给 bone 就用那一点的混合权重，整块一个权重，跟着布走；
        会摆的要挂在一根骨头上，先算好体型变过以后布在哪，再反推这根骨头下该放哪。"""
        W = self.spot(at, only)
        if not bone:
            return Frame(at, z, up, W, self.scale(W))
        goal = sum(w * self.fit.points(at, "mixamorig:" + k) for k, w in W.items())
        S, J0, J1 = self.fit._affine("mixamorig:" + bone)
        return Frame(J0 + (goal - J1) / S, z, up, {bone: 1.}, S)

    def weights(self, v, f, only=CHEST, rounds=5):
        import rig as R
        s = _skin()
        w = R.limit(R.smooth(s.at(v, only), f, len(v), rounds))
        return {n.split(":")[-1]: w[:, j] for j, n in enumerate(s.names) if w[:, j].max() > 0}

    def chain(self, name, parent, pts, **feel):
        self.chains[name] = dict(name=name, parent=parent, points=np.array(pts, float), feel={**FEEL, **feel})
        return name

    # 收零件
    def put(self, q, chart, paint, frame=None, W=None, hard=False, sway=None, ink=.0009, only=CHEST, rounds=5, size=None, line=None):
        """q: Piece。frame 给了就是硬物；W 是 {骨: 权重}，不给按位置取。sway: {(链, 第几节): 每顶点或一个数}。"""
        v = frame(q.v) if frame else q.v
        f = [[x for i, x in enumerate(g) if np.abs(v[x] - v[g[i - 1]]).max() > 2e-7] for g in q.f]
        v, f, use = mesh.prune(v, [g for g in f if len(g) > 2])
        W = W or (frame.W if frame else self.weights(v, f, only, rounds))
        size = size or q.size
        book = self.sheets[hard]
        if chart not in book:
            if self.fixed:
                raise ValueError(f"料子 {chart} 没在图集里登记过")
            book[chart] = (max(size[0], .05), max(size[1], .05), paint)
        w, h, _ = book[chart]
        uv = q.uv[use] / np.maximum(q.size, 1e-6) * [w, h]
        self.items.setdefault((self.item, hard), []).append(dict(
            v=v, f=f, uv=uv, chart=chart, W={k: np.broadcast_to(np.asarray(x, float), (len(v),)) for k, x in W.items()},
            sway={k: np.broadcast_to(np.asarray(x, float) if np.ndim(x) == 0 or len(x) == len(v) else np.asarray(x, float)[use], (len(v),)) for k, x in (sway or {}).items()},
            thin=np.full(len(v), ink), line=line))

    def block(self, chart, frame, out, prof, a, b, front, side, back=None, mirror=False, deform=None, **kw):
        q = slab(out, prof, a, b, mirror, deform)
        self.put(q["front"], chart + ".f", front, frame, **kw)
        self.put(q["side"], chart + ".s", side, frame, **kw)
        if back is not False:
            self.put(q["back"], chart + ".b", back or side, frame, **kw)

    def ribbon(self, P, N, w, t, chart, paint, L=None, off=0., hug=0., cols=5, W=None, S=None, shell=None, **kw):
        """一条有厚度的带子：正面 cols 个点，两边圆着收到背面。w、t 厘米，可以沿线变；off 是背面离线多高；
        hug > 0 时横着的每个点各自贴到衣服上，最多往下够 hug 米。L 是料子记多长（厘米）。"""
        T, N, A = frames(P, N)
        m = len(P)
        w, t = (np.broadcast_to(np.asarray(x, float), (m,)) * .01 for x in (w, t))
        S = 1. if S is None else S
        a = np.linspace(-1, 1, cols)
        rise = np.zeros((m, cols))
        base = P[:, None] + (A[:, None] * a[None, :, None] * (w / 2)[:, None, None]) / S
        if hug:
            d, _, n = (shell or self.shell).near(base.reshape(-1, 3))
            d = d.reshape(m, cols)
            rise = np.clip(off - d, -hug, .05)
            rise = smooth(rise, 2, False)
            rise = (rise + smooth(rise.T, 1, False).T) / 2
            rise = np.maximum(rise, off - d)
        base = base + N[:, None] * rise[..., None]
        prof = np.where(np.abs(a) > .99, .35, 1.) * np.where(np.abs(a) < .3, 1.08, 1.)
        top = base + N[:, None] * (t[:, None] * prof[None])[..., None] / S
        low = base[:, ::-1][:, 1:-1]
        R = np.concatenate([top, low], 1)[:, ::-1]                                    # 绕一圈：正面一趟，再从背面回来
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        if L is None:
            L = s[-1] * 100
        v, f = mesh.loft(R, caps=(True, True))
        x = .5 - np.concatenate([a, a[::-1][1:-1]])[::-1] * .5
        wide = float(np.max(w) * 100)
        uv = np.stack([np.tile(x * wide, m), np.repeat(s / s[-1] * L, len(x))], -1)
        uv = np.concatenate([uv, [[wide / 2, 0], [wide / 2, L]]])
        q = Piece(v, B.outward(v, f), uv, (wide, L))
        self.put(q, chart, paint, W=W, size=(wide, L), **kw)
        return s

    # 出件
    def pack(self, hard):
        """排进正方形图集：高的先放，一排排摆，能放多大放多大。返回 (每块 (x, y, 倍数), 边长像素)。"""
        book = self.sheets[hard]
        if not book:
            return {}, 0
        q = sorted(book.items(), key=lambda t: -min(t[1][1], 1e9))
        area = sum(w * h for w, h, _ in book.values())
        gap = .008
        for z in np.geomspace(2.0 / area ** .5, .02 / area ** .5, 240):
            x, y, row, at, ok = gap, gap, 0., {}, True
            for k, (w, h, _) in q:
                w, h = w * z, h * z
                if x + w + gap > 1:
                    x, y, row = gap, y + row + gap, 0.
                if x + w + gap > 1 or y + h + gap > 1:
                    ok = False
                    break
                at[k] = (x, y, z)
                x, row = x + w + gap, max(row, h)
            if ok:
                break
        n = 1024 if z * 1024 < 70 else 512 if z * 512 < 90 else 256
        return at, n

    def paint(self, hard, path):
        from PIL import Image
        from scipy.ndimage import distance_transform_edt
        at, n = self.pack(hard)
        ss = 2
        N = n * ss
        img, on = np.zeros((N, N, 3)), np.zeros((N, N), bool)
        for k, (x, y, z) in at.items():
            w, h, paint = self.sheets[hard][k]
            i0, j0, i1, j1 = int(np.floor(x * N)), int(np.floor(y * N)), int(np.ceil((x + w * z) * N)), int(np.ceil((y + h * z) * N))
            b = Brush(w, h, z * N)
            paint(b)
            ny, nx = b.c.shape[:2]
            yy = np.clip(((np.arange(j0, j1) + .5) / N - y) / (h * z) * ny, 0, ny - 1).astype(int)
            xx = np.clip(((np.arange(i0, i1) + .5) / N - x) / (w * z) * nx, 0, nx - 1).astype(int)
            img[j0:j1, i0:i1] = np.clip(b.c, 0, 1)[yy][:, xx]
            on[j0:j1, i0:i1] = True
        _, (i, j) = distance_transform_edt(~on, return_indices=True)
        img = img[i, j][::-1]
        Image.fromarray((img * 255 + .5).astype("u1")).resize((n, n), Image.LANCZOS).save(path)
        return path

    def parts(self):
        out, at = [], (self.pack(0)[0], self.pack(1)[0])
        for (item, hard), qs in self.items.items():
            n = np.cumsum([0] + [len(q["v"]) for q in qs])
            v, f = mesh.join([(q["v"], q["f"]) for q in qs])
            uv = np.concatenate([q["uv"] * at[hard][q["chart"]][2] + at[hard][q["chart"]][:2] for q in qs])
            bones, sway = {}, {}
            for q, a, b in zip(qs, n[:-1], n[1:]):
                for k, w in q["W"].items():
                    bones.setdefault(k, np.zeros(len(v)))[a:b] = w
                for k, w in q["sway"].items():
                    sway.setdefault(k, np.zeros(len(v)))[a:b] = w
            sp = [{**self.chains[c], "w": {i: w for (d, i), w in sway.items() if d == c}} for c in dict.fromkeys(c for c, _ in sway)]
            thin = np.concatenate([q["thin"] for q in qs])
            nm = PT.normals(v, f)
            out.append(Part("gear_" + item + ("_hard" if hard else ""), v, f, "gear_hard" if hard else "gear", np.clip(uv, 0, 1), ink=float(thin.max()),
                            bones=bones, springs=sp, thin=thin / thin.max(), normals=nm))
        return out


# ---- 每样东西 ----------------------------------------------------------------------------------------
def way(th, tilt=0.):
    """朝向：th 度，0 正前、90 左、180 背后；tilt 往上抬几度。"""
    a, b = np.radians([th, tilt])
    return np.array([np.sin(a) * np.cos(b), -np.cos(a) * np.cos(b), np.sin(b)])


def torso(k, th, z, r=.02, back=0.):
    """躯干 th 方向、z 高处，最外面那层布的点和朝向（朝向压平到 th 附近，不跟着小褶子歪）。"""
    p, n = k.shell.patch((0, .012 + back, z), way(th), r)
    return p, unit(n * [1, 1, .35] + way(th))


def strap_paint(main, deep, light=None, thread=None, m=.16):
    """带子：两边一道缝线，边上压暗。"""
    def f(b):
        b.fill(main)
        d = np.minimum(b.X, b.w - b.X)
        b.lay(b.soft(m * .45 - d), deep)
        if light:
            b.lay(b.soft(b.w * .10 - np.abs(b.X - b.w * .38)), light, .55)
        if thread:
            for x in (m * 1.6, b.w - m * 1.6):
                b.stitch([(x, 0), (x, b.h)], thread)
    return f


def necklace(k, end, neck=(.060, .012, 1.350), back=1.352, chest=(.052, 1.245), n=30, off=.0016, half=False):
    """从胸前 end（左边那头）往上绕过后颈再下来的一圈。end 是 (x, y, z)，右边那头镜像。返回 (线, 法线)。"""
    x, y, z = end
    p, _ = k.shell.hit((0, .012, chest[1]), way(np.degrees(np.arctan2(chest[0], .09))))
    q = [(x, y, z), (chest[0], p[1] - .003, chest[1]), (neck[0] * .98, neck[1] - .040, neck[2] - .032), neck, (neck[0] * .62, neck[1] + .062, back)]
    ctrl = q + [(0, neck[1] + .078, back + .002)] + [(-a, b, c) for a, b, c in q[::-1]]
    P, N = k.under.taut(np.array(ctrl, float), n * 2 + 1, off, hold=.05)
    return P, N


def fall(P, z0, z1):
    """从 z0 往下渐渐交给会摆的那一节，到 z1 全交过去。"""
    return step((z0 - P[:, 2]) / max(z0 - z1, 1e-6))


@dataclass(frozen=True)
class Pack:
    """布面双肩书包。尺寸是真实厘米。"""
    w: float = 28.
    h: float = 41.
    d: float = 13.
    top: float = 1.335                 # 包顶在母版上多高
    main: str = "#3B4A7C"
    deep: str = "#283358"
    light: str = "#5667A0"
    line: str = "#1C2342"
    zipc: str = "#20284A"
    thread: str = "#7F90C4"
    strap: float = 4.8

    def make(k_, k):
        c, b = k_, k.b
        k.item = "pack"
        S = k.scale({"Spine2": 1})
        z = c.top - c.h * .005 / S[2]
        pts = [k.shell.patch((x, .012, q), way(180), .02)[0][1] for x in (-.06, 0, .06) for q in (1.12, 1.18, 1.24, 1.28)]
        F = k.frame((0, max(pts) + .004, z), (0, 1, 0), bone="Spine2")
        W, H, D = c.w, c.h, c.d
        fat = lambda v: v * np.column_stack([1 - .10 * step((v[:, 1] / H + .1) / .6), np.ones(len(v)), 1 - .34 * step((v[:, 1] + H * .30) / (H * .8))])

        def front(p):
            p.fill(c.main)
            x, y = p.X, p.Y                                                     # 左右对折，x 是离中线多远
            o = rrect(W, H, 10.5, 4.) + [0, H / 2]
            arch = inset(o, 2.7)
            arch = arch[(arch[:, 0] >= -.01) & (arch[:, 1] > H * .47)]
            p.line(arch, 1.35, c.deep), p.line(arch, .55, c.zipc)
            p.stitch(inset(arch[::-1], 0) + [-.95, -.75], c.thread, .11)
            p.lay(p.soft(.5 - (o[:, 0].max() - x)) , c.light, .25)
            p.fold((W * .30, H * .465), (W * .385, H * .68), -.7, c.deep, .4, .7)
            p.lay(p.soft(p.box(W * .12, H * .80, W * .23, H * .815, .25)), c.light, .7)
            p.fold((W * .43, 3), (W * .38, H * .36), .9, c.deep, -.5, .9)
            p.lay(p.soft(H * .475 - y, .1) * (x < W * .42) * p.soft(y - H * .43, 2.5), c.deep, .55)       # 口袋上沿压出来的影子
        def side(p):
            p.fill(c.main)
            y = p.Y
            p.lay(p.soft(.55 - y), c.deep), p.lay(p.soft(.5 - (p.h - y)), c.deep)
            p.line([(0, p.h * .50), (p.w, p.h * .50)], .12, c.line)
            p.stitch([(0, p.h * .50 + .35), (p.w, p.h * .50 + .35)], c.thread, .10)
            for i, x in enumerate(np.linspace(W * .5 + 3, p.w - W * .5, 5)):
                p.fold((x, .8), (x + (1.2 if i % 2 else -1.4), p.h * .46), .55 if i % 2 else -.6, c.deep, .3, .85)
                p.fold((x + 2, p.h * .54), (x + .5, p.h - 1), .5, c.deep, -.2, .7)
        prof = [(0, 3.2), (.1, 1.1), (.9, .1), (D * .34, -.25), (D * .66, -.25), (D * .88, .0), (D * .975, .75), (D * 1.02, 2.2), (D * 1.05, 2.2, .72), (D * 1.06, 2.2, .40)]
        k.block("pack", F, rrect(W, H, 10.5, 4., 6), prof, 1, 7, front, side, plain(c.deep), mirror=True, deform=fat, ink=.0011)
        # 滚边：前脸一圈鼓起的棱，剪影上能看见
        o = inset(rrect(W, H, 10.5, 4., 6), .32)
        ring = fat(np.column_stack([o, np.full(len(o), D * .945)]))
        k.put(tube(ring, .34, 4, True, N=unit(ring * [1, 1, 0])), "pack.cord", plain(c.deep), F, ink=.0006)
        # 前袋
        w, h = W * .80, H * .40
        P = F.move((0, -H * .5 + h * .5 + 2.4, D * 1.0), tilt=1.5)

        def pocket(p):
            p.fill(c.main)
            p.line([(0, h - 2.7), (p.w, h - 2.7)], 1.0, c.deep), p.line([(0, h - 2.7), (p.w, h - 2.7)], .42, c.zipc)
            p.stitch([(0, h - 3.6), (p.w, h - 3.6)], c.thread, .10)
            p.lay(p.soft(h - 3.8 - p.Y, .1) * p.soft(p.Y - h + 5.2, 1.6), c.deep, .5)
            e = inset(rrect(w, h, 2.6, 3.2) + [0, h / 2], .55)
            p.stitch(e[(e[:, 0] >= 0)], c.thread, .10)
            p.fold((w * .46, 1.6), (w * .38, h * .60), .6, c.deep, -.4, .7)
            p.lay(p.soft(p.box(w * .20, h * .52, w * .34, h * .57, .2)), c.light, .6)
        k.block("pack.pocket", P, rrect(w, h, 2.6, 3.2, 3), [(-1.4, .1), (1.5, -.1), (3.0, .15), (3.6, .9), (3.9, 3.0)], 0, 3, pocket, plain(c.main, c.deep, .4), False, mirror=True)
        # 拉链头
        for i, (at, sp) in enumerate((((1.7, H * .5 - 2.6, D * .73), 12), ((-1.7, H * .5 - 2.6, D * .73), -12), ((-w * .33, -H * .5 + h - .2, D + 3.8), 0))):
            G = F.move(at, spin=sp, tilt=-4)
            k.block("pull", G, rrect(.85, 2.3, .3, .3, 2) - [0, 1.15], [(0, 0), (.24, 0), (.34, .14)], 0, 2, plain(STEEL[0], STEEL[2], .16), plain(STEEL[1]), False, hard=True, ink=.0006)
        # 提手
        t = np.linspace(0, np.pi, 9)
        hp = np.column_stack([3.4 * np.cos(t), H * .5 - .6 + 3.3 * np.sin(t) ** .8, 1.6 + .9 * np.sin(t)])
        k.ribbon(F(hp), F(hp + [0, 0, 1]) - F(hp), 2.0, .55, "pack.handle", strap_paint(c.main, c.deep, None, c.thread), S=S, cols=3, W=F.W, L=14)
        # 背带
        def pad(p):
            strap_paint(c.main, c.deep, None, c.thread, .35)(p)
            p.lay(p.soft(p.w * .16 - np.abs(p.X - p.w / 2)), c.light, .45)
            for y in np.arange(4, p.h, 4.2):
                p.lay(p.soft(.10 - np.abs(p.Y - y)) * (np.abs(p.X - p.w / 2) < p.w * .28), c.deep)
        for s in (1, -1):
            m = np.array([s, 1, 1])
            a0, a1 = F((-s * 5.6, H * .5 - 3.4, .3)), F((-s * (W * .5 - .4), -H * .5 + 5.2, 2.0))
            q = np.array([a0, (s * .078, .060, 1.350), (s * .086, .012, 1.352), (s * .092, -.050, 1.315), (s * .098, -.098, 1.235), (s * .104, -.105, 1.150)])
            P_, N_ = k.shell.taut(q, 26, .003, .10)
            y = np.linspace(0, 1, 26)
            wd = c.strap * (1 - .16 * step((y - .6) / .4))
            k.ribbon(P_, N_, wd, 1.0 - .3 * step((y - .8) / .2), "pack.strap", pad, S=S, off=.0015, hug=.004, L=36)
            q = np.array([P_[-1], (s * .118, -.088, 1.090), (s * .146, -.035, 1.040), (s * .150, .040, 1.010), a1])
            Q, M = k.shell.taut(q, 16, .003, .10)
            Q[0] = P_[-1] + N_[-1] * .003
            Q[1] = (Q[0] + Q[2]) / 2
            W_ = None
            k.ribbon(Q, M, 2.2, .28, "pack.web", strap_paint(c.deep, c.line), S=S, cols=3, L=24, W=W_)
            # 日字扣和多出来的一截织带
            up = P_[-2] - P_[-1]
            G = k.frame(P_[-1] + N_[-1] * .008, N_[-1], up)
            k.block("buckle", G, rrect(4.0, 2.5, .6, .6, 3), [(-.35, .0), (.25, 0), (.45, .22)], 0, 2, lambda p: (p.fill(BLACK[0]), p.lay(p.soft(p.box(.6, .5, 3.4, .95, .2)), BLACK[1]), p.lay(p.soft(p.box(.6, 1.5, 3.4, 1.95, .2)), BLACK[1]), p.lay(p.soft(.12 - np.abs(p.Y - 1.22)), BLACK[2])), plain(BLACK[1]), False, hard=True, ink=.0007)
            tl = np.column_stack([np.zeros(5), np.linspace(-.6, -6.2, 5), [.15, .5, .7, .6, .75]])
            k.ribbon(G(tl), G(tl + [0, 0, 1]) - G(tl), 2.0, .2, "pack.web", strap_paint(c.deep, c.line), S=S, cols=3, W=G.W)


@dataclass(frozen=True)
class Satchel:
    """小学生硬壳书包：一整片大盖子从背后翻到前面底下。"""
    w: float = 22.5
    h: float = 29.5
    d: float = 16.5
    top: float = 1.335
    main: str = "#B93A4A"
    deep: str = "#8A2438"
    light: str = "#D9636C"
    line: str = "#5A1526"
    thread: str = "#EBA79F"
    inner: str = "#D9B48C"
    lift: float = .0015                # 背带离衣服多高，厚 T 恤会从带子边上顶出来就加

    def make(c, k):
        k.item = "satchel"
        S = k.scale({"Spine2": 1})
        pts = [k.shell.patch((x, .012, q), way(180), .02)[0][1] for x in (-.06, 0, .06) for q in (1.12, 1.18, 1.24, 1.28)]
        F = k.frame((0, max(pts) + .006, c.top - c.h * .005 / S[2]), (0, 1, 0), bone="Spine2")
        W, H, D = c.w, c.h, c.d
        # 侧面的轮廓：背直、顶前圆。(离背多远, 高)
        t = np.radians(np.linspace(0, 90, 6))
        R = 7.5
        out = np.concatenate([[(0, -H / 2 + 2.), (2., -H / 2)], [(D - 2., -H / 2), (D, -H / 2 + 2.)],      # 角要抹得比倒角大，不然往里收时边会交叉，侧面破一道口子
                             
                              np.column_stack([D - R + R * np.cos(t), H / 2 - R + R * np.sin(t)]), [(1.6, H / 2 - .1), (.4, H / 2 - .7), (0, H / 2 - 2)]])
        G = F.move((0, 0, 0), yaw=90)                                            # 局部 z 变成横向：x 朝前脸，y 朝上
        G.M = np.stack([F.M[2], F.M[1], -F.M[0]])

        def cheek(p):
            p.fill(c.main)
            p.lay(p.soft(.7 - p.border()), c.deep, .6)
            e = inset(out - out.min(0), 1.0)
            p.stitch(e, c.thread, .12, closed=True)
            p.lay(p.soft(p.box(D * .62, H * .60, D * .68, H * .84, .3)), c.light, .8), p.lay(p.soft(p.box(D * .62, H * .52, D * .68, H * .56, .2)), c.light, .8)
        w2 = W / 2 - .9
        k.block("satchel", G, out, [(-w2 - .5, 1.6), (-w2 - .3, .5), (-w2, .1), (w2, .1), (w2 + .3, .5), (w2 + .5, 1.6)], 1, 4, cheek, plain(c.deep), cheek, ink=.0011)
        # 两侧封边的棱
        for s in (1, -1):
            ring = np.column_stack([inset(out, .15), np.full(len(out), s * (w2 + .12))])
            k.put(tube(ring, .30, 4, True), "satchel.cord", plain(c.deep), G, ink=.0006)
        # 大盖子
        y = np.concatenate([[(.2, H / 2 - 3.2), (.5, H / 2 - .9), (1.8, H / 2 + .1)], np.column_stack([D - R + (R + .35) * np.cos(t[::-1]), H / 2 - R + (R + .35) * np.sin(t[::-1])]),
                            [(D + .45, H / 2 - R - 6 * i) for i in (1, 2)], [(D + .45, -H / 2 + 4.2), (D + .4, -H / 2 + 2.4), (D + .1, -H / 2 + 1.0)]])
        P = np.column_stack([np.zeros(len(y)), y[:, 1], y[:, 0]])
        g = np.gradient(P, axis=0)
        N = unit(np.cross(np.tile([-1., 0, 0], (len(P), 1)), g))
        N = N * np.sign((N * (P - [0, 0, D * .45])).sum(1).mean())
        w = np.full(len(P), W + .5)
        w[-1], w[-2] = W * .80, W * .96

        def flap(p):
            p.fill(c.main)
            d = np.minimum(np.minimum(p.X, p.w - p.X), p.Y if False else p.h - p.Y)
            p.lay(p.soft(.45 - d), c.deep)
            for q in (1.0, 1.5):
                p.stitch([(q, 0), (q, p.h - q - 2), (q + 2.4, p.h - q), (p.w - q - 2.4, p.h - q), (p.w - q, p.h - q - 2), (p.w - q, 0)], c.thread, .11)
            g_ = p.soft(1.6 - np.abs(p.Y - 13.2 - .10 * (p.X - 5) ** 2 * .08), .3) * p.soft(p.box(3, 9, p.w * .62, 17, 1.6))
            p.lay(g_, c.light, .8)
            p.lay(p.soft(p.box(p.w * .66, 12.0, p.w * .74, 14.4, .8)), c.light, .8)
            p.fold((3, 30), (p.w * .32, 24), .7, c.deep, .5, .6), p.fold((p.w - 3, 36), (p.w * .72, 28), -.8, c.deep, -.4, .6)
            p.lay(p.soft(1.7 - np.abs(p.X - p.w / 2)) * p.soft(p.Y - p.h + 8.5), c.deep, .9)
        k.ribbon(F(P), F(P + N) - F(P), w, .42, "satchel.flap", flap, S=S, cols=7, W=F.W, ink=.0011)
        k.block("clasp", F.move((0, -H / 2 + 2.6, D + .75)), rrect(2.6, 2.0, .5, .5, 3), [(-.2, 0), (.35, 0), (.55, .25)], 0, 2, plain(STEEL[0], STEEL[2], .3), plain(STEEL[1]), False, hard=True, ink=.0006)
        # 侧面挂环
        for s in (1, -1):
            k.put(tube(oval(1.3, 1.5, 10), .16, 4, True), "steel", metal(*STEEL), F.move((s * (W / 2 + .1), H * .12, D * .45), yaw=90), hard=True, ink=.0005)
        # 背带
        def belt(p):
            strap_paint(c.main, c.deep, None, c.thread, .3)(p)
            for y in np.arange(p.h * .62, p.h - 1, 2.0):
                p.lay(p.soft(p.disc(p.w / 2, y, .24)), c.line)
        for s in (1, -1):
            a0, a1 = F((-s * 4.4, H * .5 - 2.2, .2)), F((-s * (W * .5 - 1.2), -H * .5 + 2.4, .8))
            q = np.array([a0, (s * .076, .060, 1.352), (s * .086, .012, 1.354), (s * .094, -.050, 1.315), (s * .102, -.098, 1.225), (s * .118, -.092, 1.120), (s * .146, -.030, 1.050), (s * .146, .045, 1.010), a1])
            P_, N_ = k.shell.taut(q, 40, .003, .10)
            y = np.linspace(0, 1, 40)
            k.ribbon(P_, N_, 4.0 - 1.5 * step((y - .50) / .16), .5, "satchel.strap", belt, S=S, off=c.lift, hug=.004, L=60)
            i = 21
            G_ = k.frame(P_[i] + N_[i] * .006, N_[i], P_[i - 1] - P_[i])
            k.put(tube(rrect(3.4, 2.4, .5, .5, 3) @ np.eye(2, 3), .17, 4, True), "steel", metal(*STEEL), G_, hard=True, ink=.0005)


def flap_bag(c, k, F, name, W, chain, top_w=1.0):
    """翻盖小包的包身：圆角的扁盒子加一片盖子、一颗扣。"""
    w, h, d = c.w, c.h, c.d

    def body(p):
        p.fill(c.main)
        p.lay(p.soft(.5 - p.border()), c.deep, .7)
        e = inset(rrect(w, h, 1.2, 2.2) + [w / 2, h / 2], .5)
        p.stitch(e, c.thread, .09, closed=True)
        p.fold((w * .2, .6), (w * .34, h * .45), .5, c.deep, .2, .8), p.fold((w * .85, .8), (w * .70, h * .5), -.5, c.deep, -.2, .8)
    k.block(name, F, rrect(w, h, 1.2, 2.2, 4), [(0, .6), (.4, 0), (d - .7, 0), (d - .12, .40), (d, 1.1)], 0, 3, body, plain(c.main, c.deep, .5), mirror=False, sway=chain, W=W)
    # 盖子：从背面翻过来
    y = np.array([(.4, h / 2 - .3), (.9, h / 2 + .28), (d * .55, h / 2 + .42), (d - .1, h / 2 + .2), (d + .5, h / 2 - .9), (d + .75, h * .16), (d + .7, -h * .02), (d + .55, -h * .12)])
    P = np.column_stack([np.zeros(len(y)), y[:, 1], y[:, 0]])
    N = unit(np.cross(np.gradient(P, axis=0), np.tile([1., 0, 0], (len(P), 1))))
    N = N * np.sign((N * (P - [0, -2, d * .4])).sum(1).mean())
    ww = np.full(len(P), w + .35)
    ww[-1], ww[-2] = w * .62, w * .90

    def flap(p):
        p.fill(c.main)
        d_ = np.minimum(p.X, p.w - p.X)
        p.lay(p.soft(.28 - np.minimum(d_, p.h - p.Y)), c.deep)
        q = .6
        p.stitch([(q, 0), (q, p.h - 2.0), (q + 2.0, p.h - q), (p.w - q - 2.0, p.h - q), (p.w - q, p.h - 2.0), (p.w - q, 0)], c.thread, .09)
        p.lay(p.soft(p.box(p.w * .16, p.h * .50, p.w * .50, p.h * .60, .3)), c.light, .8)
        p.lay(p.soft(p.box(p.w * .55, p.h * .50, p.w * .62, p.h * .60, .3)), c.light, .8)
    k.ribbon(F(P), F(P + N) - F(P), ww, .32, name + ".flap", flap, S=F.S, cols=7, W=W, sway={a: b for a, b in chain.items()})
    k.put(lathe([(.62, 0), (.62, .2), (.42, .36)], 10, (False, True)), "stud", metal(*GOLD), F.move((0, -h * .02 + .4, d + .95)), hard=True, ink=.0005, W=W, sway=chain)


@dataclass(frozen=True)
class Sling:
    """斜挎小包：带子从右肩到左胯。"""
    w: float = 12.5
    h: float = 10.5
    d: float = 4.6
    th: float = 62.                    # 包在身体哪一侧（度）
    z: float = .925                    # 包的中心多高（母版）
    main: str = "#C23B40"
    deep: str = "#8E2430"
    light: str = "#E0686A"
    line: str = "#5E1722"
    thread: str = "#EFA9A2"
    strap: float = 1.7
    skip: tuple = ()                   # 带子不去绕开的部件（按名字认）：背后挂着的面具要压在带子外面

    def make(c, k):
        k.item = "sling"
        pts = [k.shell.patch((0, .012, z), way(c.th), .02)[0] for z in np.linspace(c.z - .05, c.z + .05, 5)]
        r = max(p @ way(c.th) for p in pts)
        at = np.array([0, .012, c.z]) * [0, 0, 1] + way(c.th) * (r + .003)
        F = k.frame(at, way(c.th), bone="Hips")
        S = F.S
        top = F((0, c.h / 2 + 2, c.d * .4))
        ch = k.chain("gear_sling", "Hips", [top, F((0, 0, c.d * .5)), F((0, -c.h / 2, c.d * .5))], limit=26, stiff=.62)
        k_ = {(ch, 0): 1.}
        flap_bag(c, k, F, "sling", F.W, k_)
        a, b = F((-c.w / 2 + .1, c.h / 2 - 1.0, c.d * .45)), F((c.w / 2 - .1, c.h / 2 - 1.0, c.d * .45))
        q = np.array([a, a * [.72, 1, 1] + [0, -.006, .055], (.050, -.115, 1.120), (-.028, -.115, 1.235), (-.066, -.040, 1.330), (-.074, .020, 1.352), (-.060, .075, 1.330), (.000, .115, 1.225),
                      (.090, .100, 1.090), b * [1.0, 1, 1] + [.004, .012, .05], b])
        shell = Shell(k.b, k.worn, k.st.loose, c.skip) if c.skip else k.shell
        P, N = shell.taut(q, 64, .0025, .035)
        wt = np.maximum(step((.030 - np.linalg.norm(P - a, axis=1)) / .024), step((.030 - np.linalg.norm(P - b, axis=1)) / .024))
        m = 2 * 5 - 2
        k.ribbon(P, N, c.strap, .28, "sling.strap", strap_paint(c.main, c.deep, None, c.thread, .12), S=k.scale({"Spine2": 1}), off=.001, hug=.003, shell=shell, L=95,
                 sway={(ch, 0): np.concatenate([np.repeat(wt, m), wt[[0, -1]]])})
        for p, s in ((a, -1), (b, 1)):
            k.put(tube(oval(.75, .95, 10), .15, 4, True), "gold", metal(*GOLD), F.move((s * (c.w / 2 + .12), c.h / 2 - .6, c.d * .45), yaw=75 * s), hard=True, ink=.0005, sway=k_)
        i = int(np.argmin(np.abs(P[:32, 2] - 1.14)))
        k.put(tube(rrect(c.strap + .8, 1.5, .3, .3, 2) @ np.eye(2, 3), .15, 4, True), "gold", metal(*GOLD), k.frame(P[i] + N[i] * .004, N[i], P[i + 1] - P[i]), hard=True, ink=.0005)


@dataclass(frozen=True)
class Tote:
    """单肩托特包。soft 是布包：口敞着、底下坠、有褶。"""
    side: int = 1                      # 1 左肩，-1 右肩
    w: float = 31.
    h: float = 25.
    d: float = 7.0
    z: float = 1.010                   # 包口在母版上多高
    th: float = 138.                   # 挂在身体哪一侧（度）：贴着侧后方的胯，垂着的手臂正好在它前面
    soft: bool = False
    main: str = "#A9745A"
    deep: str = "#7C4C42"
    light: str = "#C4937A"
    line: str = "#4E2C2C"
    thread: str = "#DDB79E"
    band: str = None                   # 底下拼的一截颜色
    inner: str = "#5E4640"
    strap: float = 2.2
    off: float = .0025                 # 肩带离衣服多远（米）：外套随后还要收身，贴得太紧会陷进去
    apart: float = .020                # 两条肩带错开多远（米）；带子宽就要大过带宽，不然叠在一起闪

    def make(c, k):
        k.item = "tote"
        s, W, H, D = c.side, c.w, c.h, c.d
        zz = c.z - H * .005
        o = way(c.th * s)
        r = max(k.shell.patch((0, .012, q), way((c.th + a) * s), .02)[0] @ o for q in np.linspace(c.z - .16, c.z - .01, 5) for a in (-22, 0, 22))
        F = k.frame(np.array([0, .012 * 0, zz]) + o * (r + .002), o, bone="Spine1")
        S = F.S
        lean = 0.
        ch = k.chain("gear_tote", "Spine1", [F((0, H / 2 + 24, D * .3)), F((0, H / 2, D * .5)), F((0, -H / 2, D * .5))], limit=12, stiff=.72, gravity=.5)
        sw = {(ch, 1): 1.}

        def shape(v):
            v = v.copy()
            t = v[:, 1] / H + .5
            if c.soft:
                v[:, 0] *= 1 + .05 * np.sin(np.pi * t) - .10 * step(t)
                v[:, 2] = (v[:, 2] - D / 2) * (1.16 - .50 * t) + D / 2
                v[:, 1] -= 1.6 * step((t - .6) / .4) * (1 - (np.abs(v[:, 0]) * 2 / W) ** 2)
            else:
                v[:, 0] *= 1 + .07 * t
                v[:, 2] = (v[:, 2] - D / 2) * (1.08 - .34 * t) + D / 2
            return v

        def face(p):
            p.fill(c.main)
            if c.band:
                p.lay(p.soft(H * .30 - p.Y), c.band)
                p.line([(0, H * .30), (W, H * .30)], .14, c.line)
                p.stitch([(0, H * .30 + .5), (W, H * .30 + .5)], c.thread, .10)
            dk = lambda y: c.deep if not c.band or y > H * .3 else mix(c.band, "#241C38", .35)
            p.line([(0, H - 2.2), (W, H - 2.2)], .10, c.line, .8)
            p.stitch([(0, H - .5), (W, H - .5)], c.thread, .10), p.stitch([(0, H - 1.9), (W, H - 1.9)], c.thread, .10)
            if c.soft:
                for x0, y0, x1, y1, w, b in ((7, H - 3, 11, H * .42, 1.0, 1.2), (24, H - 3, 20, H * .38, -1.0, -1.2), (15, H - 4, 14, H * .55, .7, .5), (4, 3, 8, H * .5, .9, -.8), (28, 3, 24, H * .48, -.9, .8), (13, 1.5, 19, H * .22, .8, 1.0)):
                    p.fold((x0 * W / 31, y0), (x1 * W / 31, y1), w, dk(min(y0, y1)), b, .85)
            else:
                p.lay(p.soft(p.box(W * .10, H * .60, W * .16, H * .82, .5)), c.light, .8), p.lay(p.soft(p.box(W * .10, H * .52, W * .16, H * .57, .3)), c.light, .8)
                p.fold((W * .5, 1), (W * .30, H * .34), .8, c.deep, .6, .7), p.fold((W * .92, 2), (W * .84, H * .5), -.7, c.deep, -.4, .7)
            for q in (.30, .70):                                                    # 提手根上的贴片
                p.lay(p.soft(p.box(W * q - 1.6, H - 6.4, W * q + 1.6, H + 2, .4)), c.deep if not c.soft else mix(c.main, c.deep, .5))
                p.stitch([(W * q - 1.25, H), (W * q - 1.25, H - 6.0), (W * q + 1.25, H - 6.0), (W * q + 1.25, H)], c.thread, .09)

        def gusset(p):
            p.fill(c.main)
            if c.band:
                u = p.X
                low = W * .5 + H * .3
                p.lay(p.soft(low - np.minimum(u, p.w - u)), c.band)
            for f in (.5,):
                p.line([(0, p.h * f), (p.w, p.h * f)], .10, c.deep)
        out = rrect(W, H, .5, 2.6 if c.soft else 1.6, 3, 5.6)
        k.block("tote", F, out, [(0, 1.2, .4), (0, 1.2, .75), (0, 1.2), (.12, .35), (.7, 0), (D - .7, 0), (D - .12, .35), (D, 1.2), (D, 1.2, .75), (D, 1.2, .4)], 3, 6, face, gusset, face, deform=shape, sway=sw, ink=.0011)
        # 包口：里子的暗面
        q = shape(np.array([(-W * .465, H / 2 + .02, .75), (W * .465, H / 2 + .02, .75), (W * .465, H / 2 + .02, D - .75), (-W * .465, H / 2 + .02, D - .75)], float))
        n = 7
        a = np.array([[q[0] * (1 - i / n) + q[1] * i / n, q[3] * (1 - i / n) + q[2] * i / n] for i in range(n + 1)])
        a = np.concatenate([a[:, :1], a[:, 1:]], 1).reshape(-1, 3)
        a = np.column_stack([a[:, 0], a[:, 1], a[:, 2]])
        if c.soft:
            t = shape(np.column_stack([np.linspace(-W * .46, W * .46, n + 1), np.full(n + 1, H / 2), np.full(n + 1, D / 2)]))[:, 1]
            a[:, 1] = np.repeat(t, 2)
        a[:, 1] += .06
        f = [[2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2] for i in range(n)]
        k.put(Piece(a, f, np.column_stack([a[:, 0] - a[:, 0].min(), np.tile([0, 3.], n + 1)]), (W, 3.)), "tote.in", plain(c.inner), F, sway=sw, ink=0)
        # 两条肩带：都从包的一面出来，绕过肩膀，回到同一面
        sx = .098
        for i, zc in enumerate((.35, D - .35)):
            e0, e1 = shape(np.array([(-W * .20, H / 2 - 5.5, zc), (W * .20, H / 2 - 5.5, zc), (-W * .20, H / 2 - .2, zc), (W * .20, H / 2 - .2, zc)]))[[0, 1]], None
            e = shape(np.array([(-W * .20, H / 2 - 5.5, zc), (-W * .20, H / 2 - .2, zc), (W * .20, H / 2 - .2, zc), (W * .20, H / 2 - 5.5, zc)]))
            e[:, 2] += (.35 if i else -.05)
            e = F(e)
            x = s * (sx + c.apart * i)
            y_ = s * (.120 + (.012 + (c.apart - .020) * 1.3) * i)
            if (e[0] - e[3]) @ (0, 1, 0) > 0:
                e = e[::-1]
            q = np.array([e[0], e[1], (y_, -.082, 1.190), (x, -.045, 1.318), (x, .015, 1.350), (x, .068, 1.325), (y_, .108, 1.190), e[2], e[3]])
            P0 = mesh.catmull(q[1:-1], 34)
            P, N = k.shell.taut(P0[::3], 34, c.off, .03)
            P = np.concatenate([e[:1], e[:1] * .5 + e[1:2] * .5, P, e[2:3] * .5 + e[3:] * .5, e[3:]])
            N = np.concatenate([np.tile(N[:1], (2, 1)), N, np.tile(N[-1:], (2, 1))])
            u = fall(P, 1.24, 1.08)[:, None]                                         # 往下渐渐转成跟包面平行
            N = unit(N * (1 - u) + o * u)
            wt = fall(P, 1.30, c.z)
            m = 4
            exp = lambda w_: np.concatenate([np.repeat(w_, m), w_[[0, -1]]])
            low = fall(P, c.z + .03, c.z - .005)
            k.ribbon(P, N, c.strap, .34, "tote.strap", strap_paint(c.main if c.soft else c.deep, c.line if not c.soft else c.deep, None, c.thread, .14), S=S, cols=3, L=78,
                     sway={(ch, 0): exp(wt * (1 - low)), (ch, 1): exp(wt * low)})


@dataclass(frozen=True)
class Camera:
    """胸前的相机。film=True 是带五棱镜的老胶片机，否则是小相机。"""
    film: bool = False
    w: float = 10.4
    h: float = 6.4
    d: float = 3.0
    lens: float = 2.35                 # 镜头半径
    long: float = 3.6                  # 镜头伸出多少
    z: float = 1.045
    top: str = "#3C3B44"               # 上盖
    skin: str = "#2B2A32"              # 蒙皮
    trim: str = "#6C6B78"
    strap: str = "#26252C"
    strap_deep: str = "#16151B"
    strap_w: float = 1.1
    thread: str = None

    def make(c, k):
        k.item = "camera"
        W, H, D = c.w, c.h, c.d
        p, n = torso(k, 0, c.z, .035)
        z1 = c.z + H * .005 + .02
        root = k.shell.hit((0, .012, 1.20), way(0))[0]
        F = k.frame(p + n * .003, unit(n * [0, 1, 0] + [0, 0, -.06]), bone="Spine1")
        ch = k.chain("gear_camera", "Spine1", [root + [0, -.006, 0], F((0, 0, D * .5)), F((0, -H * .5, D * .5))], limit=10, stiff=.80, gravity=.5, radius=.02)
        sw = {(ch, 0): 1.}
        o = rrect(W, H, 1.0, .9, 4)

        def face(b):
            b.fill(c.skin)
            b.lay(b.soft(b.Y - H * .74), c.top), b.lay(b.soft(H * .10 - b.Y), c.top)
            for y in (H * .74, H * .10):
                b.line([(0, y), (W, y)], .10, "#17161C")
            b.line([(0, H * .97), (W, H * .97)], .12, c.trim)
            b.lay(b.soft(b.box(W * .06, H * .16, W * .13, H * .68, .2)), mix(c.skin, "#8A8898", .28))
            if not c.film:
                b.lay(b.soft(b.box(W * .66, H * .78, W * .86, H * .95, .12)), "#15141B"), b.lay(b.soft(b.box(W * .69, H * .81, W * .77, H * .92, .08)), "#8FA6C8")
                b.lay(b.soft(b.disc(W * .20, H * .86, .22)), "#E9E2D2")
            else:
                b.lay(b.soft(b.box(W * .07, H * .80, W * .22, H * .92, .12)), mix(c.top, "#4A4C5A", .45))
        k.block("camera", F, o, [(0, .3), (.3, 0), (D - .4, 0), (D - .08, .22), (D, .9)], 1, 3, face, lambda b: (b.fill(c.skin), b.lay(b.soft(.3 - np.minimum(b.Y, b.h - b.Y)), c.trim, .6)), plain(c.skin), hard=True, sway=sw, ink=.0010)
        # 上盖的侧面另外套一圈，银色才包得住顶上
        m = rrect(W + .06, H * .24, .9, .06, 4) + [0, H * .39]
        k.block("camera.top", F, m, [(.12, .25), (.28, 0), (D - .32, 0), (D + .02, .2)], 0, 3, lambda b: (b.fill(c.top), b.lay(b.soft(b.box(b.w * .05, b.h * .62, b.w * .40, b.h * .84, .1)), mix(c.top, "#FFFFFF", .55)), *(() if c.film else (b.lay(b.soft(b.box(b.w * .66, b.h * .16, b.w * .87, b.h * .84, .12)), "#15141B"), b.lay(b.soft(b.box(b.w * .69, b.h * .30, b.w * .77, b.h * .72, .08)), "#8FA6C8")))),
                lambda b: (b.fill(c.top), b.lay(b.soft(.35 - np.abs(b.Y - b.h * .7)), mix(c.top, "#FFFFFF", .45))), False, hard=True, sway=sw, ink=.0008)
        # 镜头：一节节套筒，前面一块玻璃
        r, L = c.lens, c.long
        lens = [(r * 1.12, 0), (r * 1.12, .35), (r, .45), (r, L * .42), (r * 1.06, L * .46), (r * 1.06, L * .74), (r * .98, L * .80), (r * .98, L * .97), (r * .90, L), (r * .80, L * .97), (r * .66, L * .74)]
        cum = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.array(lens), axis=0), axis=1))])

        def barrel(b):
            b.fill(c.skin)
            b.lay(b.soft(cum[2] - b.Y), STEEL[0] if c.film else c.trim)
            m_ = b.soft(b.Y - cum[4]) * b.soft(cum[5] - b.Y)
            b.lay(m_ * (np.sin(b.X * 42) > 0), mix(c.skin, "#8A8898", .35))
            b.lay(b.soft(.10 - np.abs(b.Y - cum[3] - .12)), STEEL[0] if c.film else c.trim)
            b.lay(b.soft(.13 - np.abs(b.X - .42), .1) * (b.Y < cum[7]), mix(c.skin, "#FFFFFF", .42))
            b.lay(b.soft(b.Y - cum[7]) * b.soft(cum[8] - b.Y), STEEL[0] if c.film else c.trim)
            b.lay(b.soft(b.Y - cum[8]), "#121118")
        G = F.move((0 if c.film else -W * .10, -H * .10, D - .05))
        k.put(lathe(lens, 18, (False, False)), "lens", barrel, G, hard=True, sway=sw, ink=.0007)

        def glass(b):
            b.fill("#1C2340")
            x, y = b.X - b.w / 2, b.Y - b.h / 2
            R = b.w / 2
            b.lay(b.soft(R * .78 - np.hypot(x, y)), "#2F3F78"), b.lay(b.soft(R * .50 - np.hypot(x + R * .08, y + R * .1)), "#161A30")
            b.lay(b.soft(R * .24 - np.hypot(x + R * .38, (y - R * .38) * 1.3)), "#DDEBFF"), b.lay(b.soft(R * .13 - np.hypot(x - R * .34, y + R * .36)), "#8C7FD0")
        t = np.arange(18) * 2 * np.pi / 18
        R_, z_ = r * .66, L * .74
        v = np.concatenate([np.column_stack([R_ * np.cos(t), R_ * np.sin(t), np.full(18, z_)]), [[0, 0, z_ + .35]]])
        k.put(Piece(v, [[i, (i + 1) % 18, 18] for i in range(18)], v[:, :2] + R_, (2 * R_, 2 * R_)), "glass", glass, G, hard=True, sway=sw, ink=0)
        # 顶上的零碎
        up = lambda x, z: F.move((x, H / 2 - .06, z), tilt=-90)
        knob = lambda r_, h_: lathe([(r_, 0), (r_, h_ - .1), (r_ - .12, h_)], 12, (False, True))
        dial = lambda b: (b.fill(STEEL[0] if c.film else BLACK[0]), b.lay((np.sin(b.X * 34) > 0) * b.soft(b.Y - .1) * b.soft(.5 - b.Y), STEEL[1] if c.film else BLACK[1]), b.lay(b.soft(.12 - np.abs(b.X - .5)), STEEL[2] if c.film else BLACK[2]))
        k.put(knob(.85, .55), "dial", dial, up(-W * .34, D * .5), hard=True, sway=sw, ink=.0006)
        if c.film:
            k.put(knob(.72, .6), "dial", dial, up(W * .36, D * .5), hard=True, sway=sw, ink=.0006)
            k.put(knob(.32, .5), "shutter", plain(STEEL[2], STEEL[1], .1), up(-W * .20, D * .62), hard=True, sway=sw, ink=.0005)
            t_ = np.array([(-2.6, 0), (2.6, 0), (2.35, .75), (1.25, 1.9), (-1.25, 1.9), (-2.35, .75)])
            k.block("prism", F.move((0, H / 2 - .15, 0)), t_, [(.2, .3), (.45, .0), (D - .2, 0), (D + .3, .12), (D + .42, .4)], 0, 3, lambda b: (b.fill(c.top), b.lay(b.soft(b.poly([(.7, .3), (2.2, .3), (2.2, 1.5), (1.5, 1.5)])), mix(c.top, "#FFFFFF", .5)), b.lay(b.soft(.16 - np.abs(b.Y - .16)), mix(c.top, "#4A4C5A", .55))),
                    lambda b: (b.fill(c.top), b.lay(b.soft(.4 - np.abs(b.Y - b.h * .4)), mix(c.top, "#FFFFFF", .4))), hard=True, sway=sw, ink=.0008)
        else:
            k.put(knob(.45, .4), "shutter", plain(STEEL[0], STEEL[1], .1), up(-W * .12, D * .5), hard=True, sway=sw, ink=.0005)
        # 背带
        lug = [F((x * W * .5, H * .36, D * .5)) for x in (-1, 1)]
        for x in (-1, 1):
            k.put(tube(oval(.42, .62, 8), .11, 4, True), "steel", metal(*STEEL), F.move((x * (W * .5 + .22), H * .42, D * .5), yaw=20), hard=True, sway=sw, ink=.0004)
        e = max(lug, key=lambda q: q[0]) + [.003, 0, .006]
        P, N = necklace(k, e, chest=(.056, 1.24))
        wt = fall(P, 1.20, c.z + H * .005)
        S = k.scale({"Spine2": 1})
        k.ribbon(P, N, c.strap_w, .20, "camera.strap", strap_paint(c.strap, c.strap_deep, None, c.thread, .10), S=S, cols=3, L=90, hug=.002, shell=k.under, off=.0008,
                 sway={(ch, 0): np.concatenate([np.repeat(wt, 4), wt[[0, -1]]])}, ink=.0007)


@dataclass(frozen=True)
class Phones:
    """挂在脖子上的大耳机：两只耳罩搁在锁骨前，头梁绕在后颈。"""
    r: float = 3.9
    thick: float = 2.7
    z: float = 1.346
    x: float = .064
    y: float = -.046
    face: float = 48.                  # 耳罩朝向：0 朝前，90 朝两侧
    main: str = "#A7A9B3"
    dark: str = "#5B5C69"
    light: str = "#E7E9F0"
    pad: str = "#33323C"
    out: float = .0                    # 再往外放多少（帽子、厚领口）
    path: tuple = ()                   # 头梁自己给几个点（左半边，从耳罩往后颈正中，米）；不给就绕着衣服绷过去
    skip: tuple = ()                   # 量位置时不算哪几件：敞着的外套，耳罩搁在里面那件上

    def make(c, k):
        k.item = "phones"
        if c.skip:
            was, k.shell = k.shell, Shell(k.b, k.worn, k.st.loose, c.skip)
            try:
                return replace(c, skip=()).make(k)
            finally:
                k.shell = was
        W = {"Spine2": .75, "Neck": .25}
        S = k.scale(W)
        r = c.r
        cups = []
        for s in (1, -1):
            way_ = np.array([s * np.sin(np.radians(c.face)), -np.cos(np.radians(c.face)), .10])
            at = np.array([s * c.x, c.y, c.z]) + unit(way_ * [1, 1, 0]) * c.out
            d, _, _ = k.shell.near(np.array([at + unit(way_) * -.012, at + [0, 0, -.8 * r * .01 / S[2]], at]))
            at = at + [0, 0, max(0., .004 - d[1])]
            F = Frame(at, way_, (s * -.12, .25, 1), W, S)
            cups.append(F)
            t = c.thick
            prof = [(r * .60, -t * .78), (r * .92, -t * .80), (r * 1.0, -t * .58), (r * .98, -t * .30), (r * .90, -t * .22), (r * .90, -t * .10), (r * .99, 0), (r * .99, t * .22), (r * .90, t * .36), (r * .74, t * .40), (r * .70, t * .30), (r * .30, t * .33)]
            cum = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.array([(0, prof[0][1])] + prof), axis=0), axis=1))])

            def cup(b):
                b.fill(c.main)
                b.lay(b.soft(cum[5] - b.Y), c.pad), b.lay(b.soft(.13 - np.abs(b.X - .55), .08) * b.soft(cum[4] - b.Y), mix(c.pad, "#FFFFFF", .22))
                b.lay(b.soft(cum[6] - b.Y) * b.soft(b.Y - cum[4]), "#1E1D25")
                b.lay(b.soft(.14 - np.abs(b.X - .45), .08) * b.soft(b.Y - cum[6]) * b.soft(cum[9] - b.Y), c.light)
                b.lay(b.soft(.20 - np.abs(b.X - 1.4), .08) * b.soft(b.Y - cum[6]) * b.soft(cum[9] - b.Y), c.dark, .7)
                b.lay(b.soft(b.Y - cum[10]) * b.soft(cum[11] - b.Y), c.dark)
                b.lay(b.soft(b.Y - cum[11]), mix(c.main, c.dark, .35))
                b.lay(b.soft(b.Y - cum[11] - .35) * (np.abs(b.X - .5) < .16), c.light)
            k.put(lathe(prof, 20, (True, True)), "phones", cup, F, W=W, hard=True, ink=.0009)
            # 叉臂
            a = np.radians(np.linspace(-20, 200, 13))
            yoke = np.column_stack([r * 1.10 * np.cos(a), r * 1.10 * np.sin(a), np.full(13, t * .02)])
            k.put(tube(yoke, .27, 6), "phones.yoke", metal(c.main, c.dark, c.light), F, W=W, hard=True, ink=.0006)
        # 头梁：从叉臂顶上往后绕
        a, b = (F((0, r * 1.12, .05)) for F in cups)
        q = np.array([a, a + [.014, .034, -.004], (.078 + c.out, .046 + c.out, 1.372), (.046, .088 + c.out * 1.6, 1.360), (0, .100 + c.out * 1.6, 1.356)])
        if c.path:
            q = np.concatenate([[a], c.path])
        q = np.concatenate([q, (q * [-1, 1, 1])[-2::-1]])
        P = mesh.catmull(q, 33)[:33] if c.path else k.shell.taut(q, 33, .005, .25, 60)[0]
        N = unit(P - [0, .025, 0] - np.array([0, 0, 1]) * P[:, 2:3])
        y = np.abs(np.linspace(-1, 1, 33))
        k.ribbon(P, N, 1.1 + 1.2 * step((.72 - y) / .1), .35 + .65 * step((.72 - y) / .1), "phones.band", lambda b: (b.fill(c.main), b.lay(b.soft(b.h * .36 - np.abs(b.Y - b.h / 2)), c.pad), b.lay(b.soft(.14 - np.abs(b.X - b.w * .35)), mix(c.pad, "#FFFFFF", .25))),
                 S=S, cols=5, W=W, hard=True, ink=.0009)


def lanyard(c, k, name, z, feel=None):
    """挂绳：一圈带子在胸前收到一点。返回 (坐标系, 摆动)。z 是带子收口的高度。"""
    p, n = torso(k, 0, z, .015)
    F = k.frame(p + n * .004, unit(n * [0, 1, 0] + [0, 0, -.02]), bone="Spine2")
    root = k.shell.hit((0, .012, 1.255), way(0))[0] + [0, -.004, 0]
    ch = k.chain("gear_" + name, "Spine2", [root, F((0, 0, .4)), F((0, -8, .4))], **{**dict(limit=20, stiff=.66), **(feel or {})})
    P, N = necklace(k, F((.45, .3, .1)), chest=(.044, 1.235), n=26)
    wt = fall(P, 1.235, z + .01)
    S = k.scale({"Spine2": 1})
    k.ribbon(P, N, c.strap_w, .16, name + ".strap", strap_paint(c.strap, c.strap_deep, None, None, .14), S=S, cols=3, L=85, hug=.002, shell=k.under, off=.0008,
             sway={(ch, 0): np.concatenate([np.repeat(wt, 4), wt[[0, -1]]])}, ink=.0007)
    return F, {(ch, 1): 1.}


@dataclass(frozen=True)
class Badge:
    """工作牌：透明硬套里一张白卡。"""
    w: float = 8.6
    h: float = 6.2
    z: float = 1.150
    strap: str = "#7A3E4C"
    strap_deep: str = "#54263A"
    strap_w: float = 1.0
    card: str = "#F7F7FA"
    photo: str = "#B9C4D6"
    bar: str = "#7A3E4C"

    def make(c, k):
        k.item = "badge"
        F, sw = lanyard(c, k, "badge", c.z)
        W, H = c.w, c.h
        k.put(tube(oval(.42, .52, 8) - [0, .5, 0], .11, 4, True), "steel", metal(*STEEL), F.move((0, 0, .35)), hard=True, sway=sw, ink=.0004)
        k.block("badge.clip", F.move((0, -1.7, .15)), rrect(1.0, 1.7, .3, .2, 3), [(0, 0), (.32, 0), (.42, .15)], 0, 2, plain(STEEL[0], STEEL[2], .2), plain(STEEL[1]), False, hard=True, sway=sw, ink=.0005)

        def card(b):
            b.fill("#C9CEDD")
            b.lay(b.soft(b.box(.38, .38, W - .38, H - .95, .15)), c.card)
            b.lay(b.soft(b.box(.38, H - 1.75, W - .38, H - .95, .1)), c.bar)
            b.lay(b.soft(b.box(.9, .8, 3.1, 3.7, .1)), c.photo)
            b.lay(b.soft(b.disc(2.0, 2.6, .55)) , "#7F8CA6"), b.lay(b.soft(b.box(1.15, .8, 2.85, 1.85, .6)), "#7F8CA6")
            for y, x1 in ((3.2, W - 1.0), (2.3, W - 1.8), (1.4, W - 2.6)):
                b.lay(b.soft(b.box(3.8, y, x1, y + .32, .12)), "#C3C8D6")
            b.lay(b.soft(b.box(W / 2 - .8, H - .68, W / 2 + .8, H - .36, .14)), "#7F8496")
            b.lay(b.soft(.28 - np.abs(b.X - .55 * b.Y - 3.9)) * (b.Y < H - .95), "#FFFFFF", .6)
        k.block("badge.card", F.move((0, -2.3 - H / 2, .12)), rrect(W, H, .6, .6, 3), [(0, .08), (.08, 0), (.28, 0), (.36, .08)], 0, 3, card, plain("#AEB5C8"), hard=True, sway=sw, ink=.0008)


@dataclass(frozen=True)
class Usb:
    """挂绳上的 U 盘。"""
    z: float = 1.140
    strap: str = "#2B2A33"
    strap_deep: str = "#17161D"
    strap_w: float = .9
    main: str = "#2F2E38"
    lamp: str = "#59C08C"

    def make(c, k):
        k.item = "usb"
        F, sw = lanyard(c, k, "usb", c.z)
        k.block("usb.clamp", F.move((0, -.25, .1)), rrect(1.3, 1.0, .2, .2, 2), [(0, 0), (.36, 0), (.46, .12)], 0, 2, plain(STEEL[0], STEEL[2], .2), plain(STEEL[1]), False, hard=True, sway=sw, ink=.0005)
        k.put(tube(oval(.55, .8, 10) - [0, 1.3, 0], .13, 5, True), "steel", metal(*STEEL), F.move((0, 0, .4), yaw=35), hard=True, sway=sw, ink=.0004)
        W, H = 2.1, 4.6

        def body(b):
            b.fill(c.main)
            b.lay(b.soft(b.box(.25, .3, .6, H - .5, .15)), mix(c.main, "#FFFFFF", .30))
            b.lay(b.soft(b.disc(W * .62, H * .24, .2)), c.lamp)
            b.lay(b.soft(b.box(W * .30, H * .84, W * .70, H * .92, .15)), "#14131A")
        G = F.move((0, -2.0 - H / 2, .15))
        k.block("usb", G, rrect(W, H, .5, .35, 3), [(0, .12), (.12, 0), (.75, 0), (.88, .14)], 0, 3, body, plain(c.main), hard=True, sway=sw, ink=.0008)
        k.block("usb.plug", G.move((0, -H / 2 - .62, .2)), rrect(1.35, 1.35, .05, .05, 2), [(0, 0), (.45, 0), (.52, .07)], 0, 2, lambda b: (b.fill(STEEL[0]), b.lay(b.soft(b.box(.28, .35, .52, .70)), "#33343F"), b.lay(b.soft(b.box(.83, .35, 1.07, .70)), "#33343F"), b.lay(b.soft(b.Y - 1.05), STEEL[2])), plain(STEEL[1]), False, hard=True, sway=sw, ink=.0006)


def cuff(k, s, xs, off, n=24, start=0.):
    """套在手臂上的一圈圈绷紧的线。返回 (m, n, 3)，第一点在 start 度（0 正前），往上转。"""
    th = np.radians(start) + np.arange(n) * 2 * np.pi / n
    out = []
    for x in xs:
        P = k.b.arm_at(th, np.full(n, x), .03, s)
        for _ in range(70):
            P = P + .55 * ((np.roll(P, 1, 0) + np.roll(P, -1, 0)) / 2 - P)
            P[:, 0] = s * x
            P, _ = k.shell.push(P, off, trunk=False)
            P[:, 0] = s * x
        out.append(P)
    return np.array(out)


@dataclass(frozen=True)
class Armband:
    """左臂的红袖标，外侧一个白色笔尖。"""
    side: int = 1
    x: tuple = (.188, .272)            # 从哪到哪（离中线多远）
    face: float = 58.                  # 图案朝哪：0 正前，90 朝上（手垂下来就是正外侧）
    main: str = "#C4303C"
    deep: str = "#8C1B2F"
    mark: str = "#FFFFFF"

    def make(c, k):
        k.item = "armband"
        s, n = c.side, 28
        a, b = c.x
        R = cuff(k, s, np.linspace(a, b, 7), .0050, n, c.face + 180)
        axis = R.mean(1, keepdims=True)
        thick = unit((R - axis) * [0, 1, 1]) * .0016
        rows = [R[0] - thick[0] * 1.6, R[0], *(R + thick), R[-1], R[-1] - thick[-1] * 1.6]
        rows = np.array(rows)
        cum = np.linalg.norm(np.diff(np.concatenate([R[2], R[2][:1]]), axis=0), axis=1)
        arc = np.concatenate([[0], np.cumsum(cum)]) * 100
        L, W = 30., (b - a) * 100
        i = L / 2                                                                 # 图案在正中，接缝在背对着它的那边；图案附近按真实厘米，其余拉到头，袖子粗细不影响图案
        t = arc - arc[n // 2]
        far = np.where(t < 0, -t[0], t[-1])
        u = i + np.where(np.abs(t) < 4, t, np.sign(t) * (4 + (np.abs(t) - 4) / np.maximum(far - 4, .1) * (i - 4)))
        G = np.concatenate([rows, rows[:, :1]], 1)
        v, f = mesh.loft(G, closed=False)
        y = np.array([0, 0, .12, *(np.linspace(0, W, 7)[1:-1]), W - .12, W, W])
        uv = np.stack(np.meshgrid(u, y), -1).reshape(-1, 2)

        def paint(p):
            p.fill(c.main)
            p.lay(p.soft(.22 - np.minimum(p.Y, W - p.Y)), c.deep)
            for y_ in (.55, W - .55):
                p.stitch([(0, y_), (L, y_)], "#E88A8A", .09)
            for x0, bend, w_ in ((i + 6.5, .5, .5), (i + 12, -.6, .6), (i + 18, .5, .55), (i - 6.5, -.5, .5)):
                p.fold((x0 % L, .7), ((x0 + 1.2) % L if (x0 % L) < L - 1.3 else x0 % L, W - .9), w_, c.deep, bend, .8)
            # 笔尖：手垂下来尖朝下。y 沿手臂往手的方向
            q = lambda pts: np.array([(i + x_ * 1.25, W * .5 + y_ * 1.25) for x_, y_ in pts])
            sh = [(-.62, -2.6), (.62, -2.6), (.62, -1.95), (.92, -1.75), (1.38, -.2), (1.22, .55), (.58, 1.65), (0, 2.6), (-.58, 1.65), (-1.22, .55), (-1.38, -.2), (-.92, -1.75), (-.62, -1.95)]
            p.lay(p.soft(p.poly(q(sh))), c.mark)
            p.line(q([(0, .2), (0, 2.65)]), .17, c.main), p.lay(p.soft(p.disc(i, W * .5 - .05, .42)), c.main)
            p.line(q([(-1.0, -1.72), (1.0, -1.72)]), .17, c.main)
        q = Piece(v, B_out(v, f, s), uv, (L, W))
        k.put(q, "armband", paint, only=("Arm", "Shoulder", "Spine2"), rounds=6, ink=.0010)


def B_out(v, f, s):
    """绕手臂的面片：左臂的点序法线朝外，右臂是镜像，翻过来。"""
    c = v.mean(0)
    n = PT.normals(v, f)
    return f if ((v - c) * [0, 1, 1] * n).sum() > 0 else mesh.flip(f)


@dataclass(frozen=True)
class Phone:
    """绑在上臂的手机：黑套子、两条松紧带。"""
    side: int = 1
    x: float = .222
    face: float = 60.
    w: float = 8.2
    h: float = 15.8
    main: str = "#2B2A33"
    deep: str = "#17161D"
    glass: str = "#3A4256"
    lit: str = "#93A0BC"
    off: float = .0022                 # 松紧带离袖子多远（米）；袖子蓬就放大，不然带子会陷进去断成一截

    def make(c, k):
        k.item = "phone"
        s = c.side
        bone = ("Left" if s > 0 else "Right") + "Arm"
        a = np.radians(c.face)
        n = np.array([0, -np.cos(a), np.sin(a)])
        ax = k.b.arm_at(0, c.x, -.03, s) * [1, 0, 1] + [0, .021, 0]
        S = k.scale({bone: 1})
        tops = [k.shell.patch(ax + [s * d, 0, 0], n, .018, trunk=False)[0] @ n for d in (-.055, -.03, 0, .03, .055)]
        at = ax + n * (max(tops) - ax @ n + .001)
        F = Frame(at, n, (-s, 0, 0), {bone: 1.}, S)
        W, H = c.w, c.h

        def screen(b):
            b.fill(c.main)
            b.lay(b.soft(b.box(.75, .95, W - .75, H - .95, .7)), "#101018"), b.lay(b.soft(b.box(.95, 1.2, W - .95, H - 1.2, .5)), c.glass)
            m = b.soft(b.box(.95, 1.2, W - .95, H - 1.2, .5))
            b.lay(m * b.soft(b.Y - .9 * b.X - H * .40), mix(c.glass, c.lit, .45)), b.lay(m * b.soft(.55 - np.abs(b.Y - .9 * b.X - H * .28)), mix(c.glass, c.lit, .45))
            b.stitch(inset(rrect(W, H, 1.3, 1.3) + [W / 2, H / 2], .38), "#6C6B78", .08, closed=True)
        k.block("phone", F, rrect(W, H, 1.3, 1.3, 4), [(-.5, .3), (0, 0), (1.0, 0), (1.35, .3), (1.42, 1.0)], 0, 3, screen, plain(c.main, c.deep, .3), hard=True, ink=.0010)
        for d in (-3.9, 3.9):
            x = c.x + d * .01 / S[0]
            R = cuff(k, s, [x], c.off, 24)[0]
            loc = (R - at) * S @ F.M.T * 100
            low = ~((np.abs(loc[:, 0]) < W / 2) & (loc[:, 2] > -2.2))                  # 手机挡着的那一段不要，两头插进套子侧边
            st_ = next(i for i in range(24) if low[i] and not low[i - 1])
            ids = [(st_ + i) % 24 for i in range(int(low.sum()))]
            P = R[ids]
            e = [F((sx * (W / 2 - .3), -d * 0 + (-d), .4)) for sx in (1, -1)]
            e = sorted(e, key=lambda t: np.linalg.norm(t - P[0]))
            P = np.concatenate([[e[0]], P, [e[1]]])
            c0 = np.array([s * x, .021, 1.285])
            N = unit((P - c0) * [0, 1, 1])
            k.ribbon(P, N, 2.0, .22, "phone.band", strap_paint(c.main, c.deep, "#4A4955"), S=S, cols=3, W={bone: 1.}, L=22, ink=.0008)


def key(F, k, chart, colors, sw, L=6.6, r=1.35, kind=0):
    """一把钥匙：圆头（或方头）、杆、两三个齿。F 的原点是穿环的孔，钥匙往 -y 垂。"""
    if kind == 0:
        a = np.radians(np.linspace(-62, 242, 9))
        head = np.column_stack([r * np.cos(a), -r * .7 + r * np.sin(a)])
    else:
        head = np.array([(.9, -r * 1.75), (1.35, -r * 1.3), (1.35, -.1), (.8, .55), (-.8, .55), (-1.35, -.1), (-1.35, -r * 1.3), (-.9, -r * 1.75)])
    y0 = head[0, 1]
    w = .42
    left = [(-w, y0 - .25), (-w, -L + .3), (0, -L)]
    teeth = [(w * .6, -L + .4), (w * .9, -L + .55), (1.05, -L + .7), (1.05, -L + 1.25), (w, -L + 1.4), (w, -L + 1.75), (.9, -L + 1.9), (.9, -L + 2.4), (w, -L + 2.6), (w, y0 - .25)]
    out = np.array(teeth + list(head) + left)
    lo = out.min(0)

    def face(b):
        b.fill(colors[0])
        x, y = b.X + lo[0], b.Y + lo[1]
        b.lay(b.soft(.16 - np.abs(x + .22)) * (y < y0) * (y > -L + .3), colors[2])
        b.lay(b.soft(.15 - np.abs(x - .18)) * (y < y0 - .3) * (y > -L + .3), colors[1])
        d = np.hypot(x, y + r * .7) if kind == 0 else np.maximum(np.abs(x), np.abs(y + r * .6))
        b.lay(b.soft(.10 - np.abs(d - r * .74)), colors[1])
        b.lay(b.soft(.13 - np.abs(d - r * .90)) * (x < -.2) * (y > -r), colors[2])
        b.lay(b.soft(.36 - np.hypot(x, y)), "#3B2E3C")
    # 封口用扇形会从杆外面穿过去，这里按左右两条边搭梯子
    t = .22
    n = len(out)
    front = np.column_stack([out, np.full(n, t / 2)])
    back = np.column_stack([out, np.full(n, -t / 2)])
    from mathutils.geometry import tessellate_polygon
    from mathutils import Vector
    tri = [list(q) for q in tessellate_polygon([[Vector((x, y, 0)) for x, y in out]])]
    turn = lambda q: np.linalg.det([out[q[1]] - out[q[0]], out[q[2]] - out[q[0]]])
    tri = [q if turn(q) > 0 else q[::-1] for q in tri]
    uv, size = out - lo, tuple(np.ptp(out, 0))
    k.put(Piece(front, tri, uv, size), chart, face, F, hard=True, sway=sw, ink=.0005)
    k.put(Piece(back, [q[::-1] for q in tri], uv, size), chart, face, F, hard=True, sway=sw, ink=.0005)
    v = np.concatenate([back, front])
    f = [[i, (i + 1) % n, (i + 1) % n + n, i + n] for i in range(n)]
    k.put(Piece(v, f, np.column_stack([np.tile(np.arange(n) / n, 2), np.repeat([0, .3], n)]), (1., .3)), chart + ".rim", plain(colors[1]), F, hard=True, sway=sw, ink=.0005)


COATS = ("jacket", "tailored")


def waist(k, th, z):
    """腰带上的东西挂多高。外衣盖过腰带的，要从衣摆底下露出来：返回 (露出来的高度, 不算外衣的外壳)。"""
    coat = [p for p in k.worn if p.name in COATS]
    if not coat:
        return z, k.shell
    v = np.concatenate([p.v for p in coat])
    a = np.degrees(np.arctan2(v[:, 0], -(v[:, 1] - .012)))
    v = v[(np.abs(a - th) < 14) & (v[:, 2] < z + .05) & (np.hypot(v[:, 0], v[:, 1]) < .24)]
    if not len(v):
        return z, k.shell
    return min(z, v[:, 2].min()), Shell(k.b, k.worn, 0., COATS)


def hanger(k, shell, d, z0, z1, w, chart, paint, on=True):
    """衣摆底下那截吊带：从腰带接到包上，衣摆掀起来也不会看见包浮着。on=False 只在图集里占个位。"""
    if not on:
        k.sheets[0].setdefault(chart, (w, 12., paint))
        return
    P = np.array([shell.patch((0, .012, z), d, .008)[0] + d * .001 for z in np.linspace(z0, z1, 6)])
    k.ribbon(smooth(P, 2), np.tile(d, (6, 1)), w, .25, chart, paint, S=k.scale({"Hips": 1}), cols=3, W={"Hips": 1.}, L=12., ink=.0006)


@dataclass(frozen=True)
class Keys:
    """一大串钥匙。at="belt" 挂在腰带上，"wrist" 用皮绳套在手腕上。"""
    at: str = "belt"
    side: int = -1
    th: float = 58.
    z: float = 1.037
    count: int = 5
    length: float = 7.2
    colors: tuple = BRASS
    cord: str = "#6B3D34"
    cord_deep: str = "#462432"

    def make(c, k):
        k.item = "keys"
        s = c.side
        spread = np.linspace(-1, 1, c.count)
        if c.at == "belt":
            d = way(c.th * s)
            hem, shell = waist(k, c.th * s, c.z)
            low = hem < c.z - .012
            zt = hem - .010 if low else c.z                                          # 皮扣正好从衣摆底下露一截
            r = max(shell.patch((0, .012, z), d, .015)[0] @ d for z in (zt - .02, zt - .06, zt - .10))
            p = shell.patch((0, .012, zt), d, .015)[0]
            F = k.frame(p + d * (r - p @ d + .009), d, bone="Hips")
            hanger(k, shell, d, c.z, zt, 1.6, "keys.hang", plain("#33303A", "#201E27", .2), low)
            ch = k.chain("gear_keys", "Hips", [F((0, -2.2, .6)), F((0, -7.0, .8)), F((0, -14, .8))], limit=62, stiff=.40, gravity=.8, drag=.30, radius=.02)
            fix, r0, r1 = {}, {(ch, 0): 1.}, {(ch, 1): 1.}
            # 皮扣和登山扣
            k.block("keys.loop", F.move((0, .2, 0)), rrect(2.0, 4.2, .5, .7, 3), [(0, 0), (.35, 0), (.5, .2)], 0, 2, lambda b: (b.fill("#33303A"), b.stitch(inset(rrect(2.0, 4.2, .5, .7) + [1.0, 2.1], .3), "#7D7A8A", .08, closed=True), b.lay(b.soft(b.disc(1.0, 1.0, .35)), STEEL[0])), plain("#201E27"), False, ink=.0007)
            k.put(tube(oval(.9, 1.7, 12) - [0, 3.0, 0], .20, 6, True), "steel", metal(*STEEL), F.move((0, 0, .55), yaw=12), hard=True, ink=.0006, sway=r0)
            C, ring = (0, -6.2, .75), 2.1
            G = F.move(C)
            fan = 26
        else:
            W = {("Left" if s > 0 else "Right") + "Hand": 1.}
            S = k.scale(W)
            # T 姿里手臂横着，钥匙顺着手往指尖方向躺在手背外侧；手垂下来它就是往下垂的
            th = np.linspace(0, 2 * np.pi, 21)[:-1]
            x = .507
            R = k.shell.push(k.b.arm_at(th, np.full(20, x), .0050, s), .0056, trunk=False)[0]          # 袖口盖到手腕的，就套在袖口外面
            R[:, 0] = s * x
            for y_, col in ((0., c.cord), (.55, c.cord_deep)):
                k.put(tube(R + [s * y_ * .01, 0, 0], .0030, 5, True), "cord" + str(int(y_ > 0)), lambda b, col=col: (b.fill(col), b.lay((np.sin((b.Y - b.X * .8) * 9) > .2), mix(col, "#1E1024", .35))), W=W, ink=.0006)
            a = np.radians(72)
            p = k.b.arm_at(a, x + .004, .0072, s)
            p = p + [0, 0, max(0., k.shell.hit((p[0], p[1], 1.285), (0, 0, 1), .12, trunk=False)[0][2] + .005 - p[2])]
            F = Frame(p, (0, -np.cos(a) * .4, 1), (-s, 0, 0), W, S)
            ch = k.chain("gear_keys", next(iter(W)), [F((0, 0, .1)), F((0, -3.2, .25)), F((0, -9.5, .35))], limit=80, stiff=.25, gravity=.9, drag=.35, radius=.012)
            r0, r1 = {(ch, 0): 1.}, {(ch, 1): 1.}
            ring = 1.5
            G = F.move((0, -1.5, .30))
            fan = 20
        k.put(tube(oval(ring, ring, 16), .13, 5, True), "steel", metal(*STEEL), G, hard=True, ink=.0005, sway=r0)
        for i, u in enumerate(spread):
            a = np.radians(-90 + u * 38)
            K = G.move((ring * np.cos(a), ring * np.sin(a), (i % 2 - .5) * .5 + .1), spin=-u * fan * -1, yaw=(-1) ** i * 14, tilt=0)
            key(K, k, f"key{i % 2}", c.colors if i % 3 != 2 else STEEL if c.at == "belt" else c.colors, r1, c.length * (1 - .10 * (i % 3)), 1.35 if i % 2 == 0 else 1.15, i % 2)


@dataclass(frozen=True)
class Tools:
    """挂在腰带上的工具包：两把黄柄螺丝刀、一把蓝柄钳子、一支笔、一卷线。"""
    side: int = 1
    th: float = 66.
    z: float = 1.037                   # 腰带的高度
    w: float = 11.5
    h: float = 14.
    d: float = 4.2
    main: str = "#34333C"
    deep: str = "#1E1D25"
    light: str = "#55535F"
    line: str = "#121118"
    thread: str = "#8A8898"
    grip: str = "#E8B72C"
    grip2: str = "#3E7CC0"

    def make(c, k):
        k.item = "tools"
        s, W, H, D = c.side, c.w, c.h, c.d
        d = way(c.th * s)
        hem, shell = waist(k, c.th * s, c.z)
        low = hem < c.z - .012
        zt = hem - .036 if low else c.z                                              # 露出工具的头
        r = max(shell.patch((0, .012, z), d, .03)[0] @ d for z in np.linspace(zt - .12, zt, 6))
        p, _ = shell.patch((0, .012, zt), d, .02)
        hanger(k, shell, d, c.z, zt, W * .5, "tools.hang", plain(c.deep, c.line, .3), low)
        F = k.frame(p + d * (r - p @ d + .003), d, bone="Hips")
        ch = k.chain("gear_tools", "Hips", [F((0, 1, 1)), F((0, -7, 2)), F((0, -14, 2))], limit=58, stiff=.60, gravity=.6, drag=.5, radius=.03)
        sw = {(ch, 0): 1.}
        kw = dict(sway=sw)

        def face(b):
            b.fill(c.main)
            b.lay(b.soft(.45 - b.border()), c.deep)
            b.line([(0, H * .80), (W, H * .80)], .9, c.deep), b.stitch([(0, H * .80 + .3), (W, H * .80 + .3)], c.thread, .09), b.stitch([(0, H * .80 - .3), (W, H * .80 - .3)], c.thread, .09)
            b.stitch(inset(rrect(W, H, .6, 2.0) + [W / 2, H / 2], .7), c.thread, .09, closed=True)
            b.lay(b.soft(b.box(W * .10, H * .30, W * .15, H * .70, .25)), c.light, .8)
        k.block("tools", F.move((0, -H / 2 - .6, 0)), rrect(W, H, .6, 2.0, 3, 4.), [(0, .4), (.3, 0), (D - .8, 0), (D - .14, .35), (D, 1.0)], 0, 3, face, plain(c.main, c.deep, .4), **kw)
        # 前面一只小袋
        w, h = W * .62, H * .46
        k.block("tools.sub", F.move((-W * .10, -H + h / 2 + .3, D - .1)), rrect(w, h, .4, 1.6, 3, 3.), [(-.3, 0), (.9, 0), (1.36, .3), (1.44, .8)], 0, 2,
                lambda b: (b.fill(c.main), b.lay(b.soft(b.Y - h + 1.0), c.light), b.stitch(inset(rrect(w, h, .4, 1.6) + [w / 2, h / 2], .45), c.thread, .09, closed=True)), plain(c.deep), False, **kw)
        # 皮带环
        k.block("tools.loop", F.move((0, .8, -.1)), rrect(W * .58, 4.4, .5, .3, 3), [(0, 0), (.5, 0), (.7, .25)], 0, 2, lambda b: (b.fill(c.deep), b.stitch(inset(rrect(W * .58, 4.4, .5, .3) + [W * .29, 2.2], .4), c.thread, .09, closed=True), b.lay(b.soft(b.disc(W * .29, 3.3, .42)), STEEL[0])), plain(c.line), False)
        # 插着的工具
        def grip(col):
            return lambda b: (b.fill(col), b.lay((np.abs(b.X % .5 - .25) < .09) * b.soft(b.Y - .5) * b.soft(3.6 - b.Y), mix(col, "#33203A", .35)), b.lay(b.soft(.14 - np.abs(b.X - .55), .1), mix(col, "#FFFFFF", .6)))
        up = lambda x, z, lean: F.move((x, -1.6, z), spin=lean).move((0, 0, 0), tilt=-90)
        driver = lathe([(.62, 0), (.80, .8), (.80, 3.0), (.62, 3.5), (.70, 4.0), (.45, 4.35)], 10, (False, True))
        k.put(driver, "tools.a", grip(c.grip), up(-W * .33, D * .42, -4), hard=True, ink=.0007, **kw)
        k.put(driver, "tools.a", grip(c.grip), up(-W * .13, D * .55, 3), hard=True, ink=.0007, **kw)
        for u in (-1, 1):
            P = np.array([(u * .25, -.5, 0), (u * .45, 1.2, 0), (u * 1.05, 2.8, 0), (u * 1.10, 4.4, 0), (u * .85, 5.4, 0)])
            k.put(tube(mesh.catmull(P, 7), np.interp(np.linspace(0, 1, 7), [0, .3, .9, 1], [.36, .46, .46, .30]), 6), "tools.b", lambda b: (b.fill(c.grip2), b.lay(b.soft(.12 - np.abs(b.X - .3)), mix(c.grip2, "#FFFFFF", .55)), b.lay(b.soft(.13 - np.abs(b.X - .75)), mix(c.grip2, "#241C48", .4))), F.move((W * .17, -1.5, D * .5), spin=-5), hard=True, ink=.0006, **kw)
        k.put(lathe([(.42, 0), (.42, 3.0), (.22, 3.5)], 8, (False, True)), "tools.c", metal(*STEEL), up(W * .37, D * .5, 5), hard=True, ink=.0006, **kw)
        # 侧面挂的一卷线
        G = F.move((W * .40, -H * .62, D + .55), yaw=10)
        k.put(tube(oval(2.3, 2.5, 16), np.where(np.arange(16) % 16 == 0, .50, .42), 6, True), "tools.wire", lambda b: (b.fill(c.main), b.lay(b.soft(.10 - np.abs((b.X * 4) % 1 - .5) / 4), c.light)), G, hard=True, ink=.0007, **kw)
        k.block("tools.tie", G.move((0, 2.4, 0)), rrect(1.0, 1.6, .2, .2, 2), [(-.55, 0), (.5, 0), (.62, .15)], 0, 2, plain(c.grip), plain(c.grip), False, hard=True, ink=.0006, **kw)


@dataclass(frozen=True)
class Tape:
    """搭在脖子上的软尺，两头垂在胸前。"""
    w: float = 2.0
    ends: tuple = (1.015, .985)        # 左右两头垂到多高
    x: float = .070
    main: str = "#F1CF3A"
    deep: str = "#C9962C"
    tick: str = "#4A3A34"

    def make(c, k):
        k.item = "tape"
        q = []
        for s, z in ((1, c.ends[0]), (-1, c.ends[1])):
            hit = lambda x, y: k.shell.patch((s * x, .012, y), way(0), .008)[0]
            low = [hit(c.x + .010, z) + [0, -.012, 0], hit(c.x + .004, z + .07) + [s * .004, -.008, 0], hit(c.x, 1.16) + [0, -.004, 0], hit(c.x - .004, 1.235) + [0, -.003, 0]]
            q.append(np.array(low + [(s * .084, -.038, 1.318), (s * .092, .016, 1.350), (s * .066, .098, 1.356)]))        # 走在翻领外沿以外，贴着领子会和它互相穿
        ctrl = np.concatenate([q[0], [(0, .110, 1.358)], q[1][::-1]])
        P, N = k.shell.taut(ctrl, 58, .0075, .22)
        for _ in range(8):
            N = unit(smooth(N, 1, False))
        S = k.scale({"Spine2": 1})
        L = 92.

        def ruler(b):
            b.fill(c.main)
            for y in np.arange(.5, b.h - .5, 1.0):
                n = int(round(y - .5))
                e = b.w * (.66 if n % 5 == 0 else .40)
                b.lay(b.soft(.085 - np.abs(b.Y - y)) * (b.X < e), c.tick)
            b.lay(b.soft(.12 - np.minimum(b.X, b.w - b.X)), c.deep)
            b.lay(b.soft(1.1 - np.minimum(b.Y, b.h - b.Y)), STEEL[0]), b.lay(b.soft(.12 - np.abs(np.minimum(b.Y, b.h - b.Y) - 1.1)), STEEL[1])
        sway = {}
        for s, nm, z in ((1, "gear_tape_l", c.ends[0]), (-1, "gear_tape_r", c.ends[1])):
            i = np.arange(58) if s > 0 else np.arange(58)[::-1]
            half = i[:29]
            at = lambda z_: P[half[np.argmin(np.abs(P[half, 2] - z_))]]
            ch = k.chain(nm, "Spine2", [at(1.18), at((1.18 + z) / 2), at(z)], limit=30, stiff=.45, gravity=.5)
            on = (P[:, 0] * s > 0)
            w0 = fall(P, 1.19, 1.14) * on
            w1 = fall(P, (1.18 + z) / 2 + .03, (1.18 + z) / 2 - .03) * on
            for j, w_ in ((0, w0 * (1 - w1)), (1, w0 * w1)):
                sway[(ch, j)] = np.concatenate([np.repeat(w_, 4), w_[[0, -1]]])
        k.ribbon(P, N, c.w, .11, "tape", ruler, S=S, cols=3, L=L, hug=.001, off=.0040, sway=sway, ink=.0007)


@dataclass(frozen=True)
class Towel:
    """对折的白毛巾搭在一边肩上。"""
    side: int = -1
    w: float = 14.5
    x: float = .092
    front: float = 1.135
    back: float = 1.165
    main: str = "#F4F4F8"
    deep: str = "#C6C8DC"
    line: str = "#9A9CB8"
    stripe: str = "#DCE3F0"

    def make(c, k):
        k.item = "towel"
        s, S = c.side, k.scale({"Spine2": 1})

        def paint(under):
            def f(b):
                b.fill(c.main if not under else mix(c.main, c.deep, .35))
                for y in (1.0, b.h - 1.0):
                    b.stitch([(0, y), (b.w, y)], c.line, .09, .3, .2)
                for y in (2.6, 3.3, b.h - 2.6, b.h - 3.3):
                    b.lay(b.soft(.16 - np.abs(b.Y - y)), c.deep, .8)
                b.lay(b.soft(.14 - np.minimum(b.X, b.w - b.X)), c.line)
                w, h = b.w, b.h
                for x0, y0, x1, y1, t, q in ((w * .22, 4, w * .34, h * .40, .8, .5), (w * .74, 4, w * .62, h * .36, -.8, -.6), (w * .48, h * .30, w * .40, h * .52, .8, .4), (w * .25, h * .97 - 4, w * .36, h * .62, .8, -.5), (w * .80, h - 5, w * .66, h * .60, -.8, .5),
                                             (w * .12, h * .46, w * .52, h * .50, .7, .5), (w * .9, h * .56, w * .55, h * .53, .6, .4)):
                    b.fold((x0, y0), (x1, y1), t, c.deep, q, .9)
            return f
        off = .0
        for i, (w, dx, dz, t) in enumerate(((c.w, .004, -.010, .55), (c.w * .95, -.002, .012, .75))):
            f, bk = c.front + dz, c.back + dz * 1.5
            hit = lambda th, z: k.shell.patch((s * (c.x + dx) * (.9 if th == 0 else .95), .012, z), way(th), .02)[0]
            q = np.array([hit(0, f) + [s * .006, -.004, 0], hit(0, (f + 1.27) / 2) + [0, -.003, 0], (s * (c.x + dx), -.050, 1.310), (s * (c.x + dx + .002), .012, 1.345), (s * (c.x + dx), .070, 1.312), hit(180, (bk + 1.27) / 2) + [0, .003, 0], hit(180, bk) + [s * .004, .004, 0]])
            P, N = k.shell.taut(q, 26, .0025, .10)
            y = np.linspace(0, 1, 26)
            wave = 1 + .05 * np.cos(y * 2 * np.pi) + .02 * np.sin(y * 17 + i)
            k.ribbon(P, N, w * wave, t, f"towel{i}", paint(i == 0), S=S, cols=9, hug=.030, off=.0015 + i * .0062, L=46, ink=.0010)


def chain_links(k, P, N, pitch, w, r, chart, colors, W=None, S=1., sway=None, every=True):
    """沿线串链环，一个平、一个立。pitch、w、r 厘米。"""
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P * 1., axis=0), axis=1))])
    m = max(int(L[-1] * 100 / pitch), 2)
    at = np.linspace(0, L[-1], m + 1)
    at = (at[1:] + at[:-1]) / 2
    ip = lambda a: np.stack([np.interp(at, L, a[:, j]) for j in range(3)], -1)
    T, Nn, A = frames(P, N)
    c, t, n = ip(P), unit(ip(T)), unit(ip(Nn))
    o = oval(pitch * .74, w, 8)
    for i in range(m):
        F = Frame(c[i], n[i] if i % 2 == 0 else unit(np.cross(t[i], n[i])), t[i], None, S)
        q = tube(o[:, [1, 0, 2]] * [1, 1, 1], r, 3, True)
        q = Piece(F(q.v), q.f, q.uv, q.size)
        w_ = {k_: float(np.interp(at[i], L, v)) for k_, v in (sway or {}).items()}
        k.put(q, chart, metal(*colors), W=W[i] if isinstance(W, list) else k.spot(c[i], CHEST), hard=True, ink=.0004, sway=w_)


@dataclass(frozen=True)
class WatchChain:
    """怀表链：一头别在马甲中间的扣眼上，一头进侧面的表袋，中间垂下来。"""
    a: tuple = (.004, 1.086)           # 扣眼 (x, z)
    b: tuple = (.074, 1.080)           # 表袋口
    drop: float = .030
    colors: tuple = GOLD

    def make(c, k):
        k.item = "watch"
        hit = lambda x, z: k.shell.patch((x, .012, z), way(0), .006)[0]
        (x0, z0), (x1, z1) = c.a, c.b
        P = []
        for t in np.linspace(0, 1, 26):
            P.append(hit(x0 + (x1 - x0) * t, z0 + (z1 - z0) * t - c.drop * (1 - (2 * t - 1) ** 2)))
        P = smooth(np.array(P), 3) + [0, -.0022, 0]
        N = np.tile([0, -1., 0], (26, 1))
        S = k.scale(k.spot(P[12]))
        chain_links(k, P, N, .62, .24, .075, "links", c.colors, S=S)
        F = k.frame(P[0] + [0, -.0010, 0], (0, -1, 0))
        k.put(tube(np.array([(0, -.8, 0), (0, -.4, .05), (0, .4, .05), (0, .8, 0)]), .13, 6), "links", metal(*c.colors), F, hard=True, ink=.0005)
        # 中间坠一枚小坠子
        G = k.frame(P[9] + [0, -.0008, -.004], (0, -1, 0))
        k.put(lathe([(.50, 0), (.55, .08), (.50, .2), (.34, .24)], 12, (True, True)), "links", metal(*c.colors), G.move((0, -.5, 0)), hard=True, ink=.0005)


@dataclass(frozen=True)
class Whistle:
    """脖子上一条金链子，胸前坠一只银哨子。"""
    z: float = 1.150
    x: float = .006
    neck: tuple = (.060, .010, 1.350)
    colors: tuple = GOLD

    def make(c, k):
        k.item = "whistle"
        p, n = torso(k, 0, c.z, .015)
        F = k.frame(p + n * .003, unit(n * [0, 1, 0]), bone="Spine2")
        root = k.shell.hit((0, .012, 1.25), way(0))[0] + [0, -.004, 0]
        ch = k.chain("gear_whistle", "Spine2", [root, F((0, 0, .5)), F((0, -4.5, .8))], limit=20)
        P, N = necklace(k, F((.25, .4, .15)), neck=c.neck, chest=(.046, 1.235), n=34, off=.0032)
        S = k.scale({"Spine2": 1})
        front = P[:, 1] < .012
        for s in (1, -1):
            i = np.nonzero(front & (P[:, 0] * s > 0))[0]
            chain_links(k, P[i], N[i], 1.22, .33, .105, "links", c.colors, S=S, sway={(ch, 0): fall(P[i], 1.24, c.z + .005)})
        i = np.nonzero(~front)[0]
        i = np.arange(i[0] - 1, i[-1] + 2)
        k.put(tube(P[i], .0013, 4), "links.back", lambda b: (b.fill(c.colors[0]), b.lay(np.sin(b.Y * 900) > .2, c.colors[1])), hard=True, ink=.0004)
        sw = {(ch, 1): 1.}
        k.put(tube(oval(.42, .55, 8) - [0, .2, 0], .10, 4, True), "steel", metal(*STEEL), F.move((0, 0, .35), yaw=60), hard=True, sway=sw, ink=.0004)
        # 哨子：圆肚子加一截扁嘴，竖着挂
        G = F.move((0, -2.3, .1))
        t = np.radians(np.linspace(-200, 70, 11))
        out = np.concatenate([np.column_stack([1.25 * np.cos(t), -1.0 + 1.25 * np.sin(t)]), [(1.25, .9), (1.2, 1.9), (.35, 1.9), (.30, 1.05), (-.3, .55)]])

        def body(b):
            b.fill(STEEL[0])
            x, y = b.X - 1.25, b.Y - 2.25
            b.lay(b.soft(.95 - np.hypot(x, y + 1.0)), mix(STEEL[0], STEEL[1], .35)), b.lay(b.soft(.55 - np.hypot(x + .25, y + .75)), STEEL[2])
            b.lay(b.soft(.16 - np.abs(x - .55)) * (y > .2), STEEL[2]), b.lay(b.soft(b.box(1.45, 2.55, 2.55, 2.85, .1)), "#2F2F3A")
        k.block("whistle", G, out, [(0, .18), (.18, 0), (1.35, 0), (1.55, .2)], 0, 3, body, lambda b: (b.fill(STEEL[0]), b.lay(b.soft(.22 - np.abs(b.Y - b.h * .6)), STEEL[2])), hard=True, sway=sw, ink=.0007)


@dataclass(frozen=True)
class Notebook:
    """胸前挂的小册子和笔。"""
    w: float = 8.2
    h: float = 11.
    d: float = 1.3
    x: float = .0
    z: float = 1.205                   # 册子上沿
    strap: str = "#4A3340"
    strap_deep: str = "#2E1E2E"
    strap_w: float = .45
    cover: str = "#C79A66"
    deep: str = "#95683F"
    page: str = "#F3EBDC"
    pen: str = "#4B2F3C"

    def make(c, k):
        k.item = "notebook"
        W, H, D = c.w, c.h, c.d
        p, n = torso(k, 0, c.z - .05, .03)
        q = [k.shell.patch((c.x, .012, z), way(0), .025)[0][1] for z in (c.z - .09, c.z - .05, c.z)]
        F = k.frame((c.x, min(q) - .003, c.z), (0, -1, -.05), bone="Spine2")
        root = k.shell.hit((c.x, .012, 1.27), way(0))[0] + [0, -.004, 0]
        ch = k.chain("gear_notebook", "Spine2", [root, F((0, 0, .5)), F((0, -H, .5))], limit=18)
        sw = {(ch, 1): 1.}
        P, N = necklace(k, F((W * .30, .2, D * .4)), chest=(.048, 1.262), n=22, off=.0014)
        wt = fall(P, 1.27, c.z + .005)
        S = k.scale({"Spine2": 1})
        q = tube(P / .01, c.strap_w * .5, 5, N=N)
        q.v *= .01
        k.put(q, "notebook.cord", lambda b: (b.fill(c.strap), b.lay(np.sin((b.Y * 1. + b.X * .5) * 9) > .1, c.strap_deep)), ink=.0006, sway={(ch, 0): np.concatenate([np.repeat(wt, 5), wt[[0, -1]]])})
        G = F.move((0, -H / 2, 0))

        def cover(b):
            b.fill(c.cover)
            b.lay(b.soft(.22 - b.border()), c.deep)
            b.lay(b.soft(b.box(W * .16, H * .52, W * .84, H * .76, .25)), c.page), b.lay(b.soft(.09 - np.abs(b.box(W * .20, H * .55, W * .80, H * .73, .2))), c.deep)
            b.lay(b.soft(b.disc(W * .5, H * .64, .62)), "#A8536A"), b.lay(b.soft(b.disc(W * .5 - .62, H * .64 + .62, .30)), "#A8536A"), b.lay(b.soft(b.disc(W * .5 + .62, H * .64 + .62, .30)), "#A8536A"), b.lay(b.soft(b.disc(W * .5, H * .64 + .92, .30)), "#A8536A")      # 一只猫爪印
            b.fold((W * .85, .6), (W * .70, H * .42), -.4, c.deep, -.2, .6)
        o = rrect(W, H, .5, .5, 3)
        k.block("notebook", G, o, [(0, .12), (.10, 0), (.22, 0)], 0, 2, plain(c.cover, c.deep, .2), plain(c.deep), sway=sw, ink=.0008)
        k.block("notebook.page", G, rrect(W - .5, H - .5, .3, .3, 2), [(.2, 0), (D - .2, 0)], 0, 1, plain(c.page), lambda b: (b.fill(c.page), b.lay(np.abs((b.Y * 6) % 1 - .5) < .18, "#C9BBA8")), False, sway=sw, ink=0)
        k.block("notebook.f", G.move((0, 0, D - .2)), o, [(0, 0), (.12, 0), (.22, .12)], 0, 2, cover, plain(c.deep), sway=sw, ink=.0008)
        # 上沿的线圈
        for x in np.linspace(-W * .36, W * .36, 6):
            k.put(tube(np.column_stack([np.zeros(8), .05 + .55 * np.sin(np.arange(8) * np.pi / 4), D / 2 + (D / 2 + .15) * np.cos(np.arange(8) * np.pi / 4)]), .09, 4, True), "steel", metal(*STEEL), F.move((x, 0, 0)), hard=True, sway=sw, ink=.0003)
        # 笔用一小截绳子挂在册子边上
        pen(k, F.move((W * .5 + .75, .2, D * .5), spin=4), sw, c.pen, 11.5, GOLD)


def pen(k, F, sw, color, L=13., trim=STEEL, tip=True, r=.42, name="pen", W=None):
    """一支笔，F 的原点在笔尾，笔尖朝 -y。"""
    G = F.move((0, 0, 0), tilt=90)                                               # 局部 z 朝下
    prof = [(r * .75, 0), (r, .15), (r, L * .42), (r * 1.08, L * .43), (r * 1.08, L * .46), (r, L * .47), (r * .96, L * .80), (r * .40, L * .94), (r * .16, L)]
    cum = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.array([(0, 0)] + prof), axis=0), axis=1))])

    def f(b):
        b.fill(color)
        b.lay(b.soft(.13 - np.abs(b.X - .45), .1), mix(color, "#FFFFFF", .5)), b.lay(b.soft(.22 - np.abs(b.X - 1.45), .1), mix(color, "#1E1838", .35))
        b.lay(b.soft(b.Y - cum[3]) * b.soft(cum[6] - b.Y), trim[0]), b.lay(b.soft(b.Y - cum[8] + .3), trim[0])
    k.put(lathe(prof, 8, (True, True)), name, f, G, hard=True, sway=sw, ink=.0006, W=W)
    clip = np.array([(0, -.1, r * .8), (0, -.12, r + .32), (0, -1.0, r + .30), (0, -L * .28, r + .20), (0, -L * .30, r + .34)])
    k.ribbon(F(clip), np.tile(F.M[2], (5, 1)) + F.M[1] * .02, .42, .12, name + ".clip", plain(trim[0], trim[1], .06), S=F.S, cols=3, W=W or F.W, hard=True, sway=sw, ink=.0004)


@dataclass(frozen=True)
class Pocket:
    """胸袋里露出来的东西。at 是袋口正中 (x, z)；pens 每支的颜色；book 给颜色就再插一本小本子。只做露出来的和贴着袋口的那一截。"""
    at: tuple = (.076, 1.238)
    pens: tuple = ("#2F4F8F", "#B5394A")
    gap: float = 1.5
    show: float = 3.6                  # 露出多少厘米
    book: str = None
    book_w: float = 6.6
    tilt: float = 0.

    def make(c, k):
        k.item = "pocket"
        x, z = c.at
        th = np.degrees(np.arctan2(x, .095))
        p, n = k.shell.patch((0, .012, z), way(th), .018)
        p = k.shell.patch((x, .012, z), way(0), .012)[0]
        F = k.frame(p + n * .0005, unit(n * [1, 1, .4]), only=("Spine1", "Spine2"))
        F = F.move((0, 0, 0), spin=c.tilt)
        if c.book:
            w, h = c.book_w, c.show + 1.2
            deep = mix(c.book, "#2A1E48", .4)
            F0, F = F, F.move((0, 0, -.95), tilt=-9)
            k.block("pbook", F.move((0, h / 2 - 1.0, -.15)), rrect(w, h, .6, .6, 3), [(0, .1), (.1, 0), (.28, 0), (.36, .1)], 0, 3, lambda b: (b.fill(c.book), b.lay(b.soft(.2 - b.border()), deep), b.lay(b.soft(.28 - np.abs(b.X - w * .84)), deep)), plain(deep), ink=.0007)
            k.block("pbook.page", F.move((0, h / 2 - 1.05, .18)), rrect(w - .35, h - .2, .3, .1, 2), [(-.3, 0), (.25, 0)], 0, 1, plain("#F4EFE4"), lambda b: (b.fill("#F4EFE4"), b.lay(np.abs((b.Y * 9) % 1 - .5) < .2, "#C9C0B4")), False, ink=0)
            k.block("pbook", F.move((0, h / 2 - 1.0, .42)), rrect(w, h, .6, .6, 3), [(0, .1), (.1, 0), (.22, 0), (.30, .1)], 0, 3, None, plain(deep), ink=.0007)
            F = F0
        for i, col in enumerate(c.pens):
            u = i - (len(c.pens) - 1) / 2
            dx = c.gap * u + (c.book_w * .5 + .9 if c.book else 0)
            top = c.show * (1 - .12 * (i % 2))
            G = F.move((dx, 0, -.42), spin=-u * 5, tilt=-9)                          # 笔杆往里斜，到袋口就沉进布里
            L, r = top + .5, .42
            k.put(lathe([(r * .7, 0), (r, .15), (r, L)], 8, (True, True)), f"ppen{i}", lambda b, col=col: (b.fill(col), b.lay(b.soft(.13 - np.abs(b.X - .45), .1), mix(col, "#FFFFFF", .55)), b.lay(b.soft(.42 - b.Y), STEEL[0])), G.move((0, top, 0), tilt=90), hard=True, ink=.0005)
            e = 1.5                                                                  # 笔夹卡在袋口外面
            clip = np.array([(0, top - .1, r * .8), (0, top - .12, r + .30), (0, top * .5, r + .28), (0, 0, r + .26), (0, -e, r + .30), (0, -e - .25, r + .48)])
            k.ribbon(G(clip), np.tile(G.M[2], (6, 1)) + G.M[1] * .02, .46, .14, "ppen.clip", plain(STEEL[0], STEEL[1], .07), S=G.S, cols=3, W=G.W, hard=True, ink=.0004)


@dataclass(frozen=True)
class Bookmark:
    """胸袋口搭出来的一截书签绳，头上一个小穗。at 是搭在袋口的那一点 (x, z)。"""
    at: tuple = (.099, 1.256)
    drop: float = 4.6                  # 垂下来多长
    main: str = "#A62B38"
    deep: str = "#6E1A2A"

    def make(c, k):
        k.item = "bookmark"
        x, z = c.at
        p, n = k.shell.patch((x, .012, z - .02), way(0), .012)
        F = k.frame(p + n * .0005, unit(n * [1, 1, .4]), only=("Spine1", "Spine2")).move((0, 2.0, 0))
        paint = lambda b: (b.fill(c.main), b.lay(b.soft(.08 - np.minimum(b.X, b.w - b.X)), c.deep, .7))
        y, h = np.array([-.6, .3, .75, .5, -.6, -1.8, -3.0, -c.drop]), np.array([-.1, .05, .25, .55, .50, .45, .42, .40])
        line = np.stack([np.linspace(-.3, .1, 8), y, h], -1)
        up = np.gradient(line, axis=0)
        nn = np.stack([up[:, 0] * 0, -up[:, 2], up[:, 1]], -1) * -1
        k.ribbon(F(line), unit(F(line + nn) - F(line)), .42, .14, "bookmark", paint, S=F.S, cols=3, W=F.W, ink=.0005)
        k.put(lathe([(.16, 0), (.30, .12), (.28, .42), (.20, .56), (.34, .8), (.46, 2.0)], 8, (True, True)), "bookmark.tassel", lambda b: (b.fill(c.main), b.lay(b.soft(.10 - np.abs((b.X * 3) % 1 - .5), .1), c.deep, .7)), F.move((.1, .2 - c.drop, .45), tilt=90), hard=True, ink=.0005)


@dataclass(frozen=True)
class Plaster:
    """膝盖上的创可贴。"""
    side: int = -1
    z: float = .515
    th: float = 8.                     # 往外侧偏几度
    w: float = 6.6
    h: float = 2.2
    tilt: float = 7.
    main: str = "#E3B68C"
    deep: str = "#BC8468"
    pad: str = "#F0CDA6"
    lift: float = 0.                   # 再垫高多少米：膝盖的皮肤跟着大小腿一起弯，贴得太紧会陷进去一角

    def make(c, k):
        k.item = "plaster"
        s, bone = c.side, ("Left" if c.side > 0 else "Right") + "Leg"
        S = self_scale = k.scale({bone: .5, bone[:-3] + "UpLeg": .5})
        a = np.radians(c.tilt * -s)
        nx, ny = 9, 5
        u, v = np.meshgrid(np.linspace(-1, 1, nx), np.linspace(-1, 1, ny))
        x, y = u * c.w / 2, v * c.h / 2
        cut = (np.abs(u) > .99) & (np.abs(v) > .99)
        x = np.where(np.abs(u) > .99, x * np.where(np.abs(v) > .99, .90, np.where(np.abs(v) > .4, .985, 1)), x)
        y = np.where(cut, y * .72, y)
        X, Y = (x * np.cos(a) - y * np.sin(a)) * .01 / S[0], (x * np.sin(a) + y * np.cos(a)) * .01 / S[2]
        cx, cy = k.b.leg_at(np.pi, c.z, 0, s)[0], None
        r = .046
        P, Nn = np.zeros((ny, nx, 3)), np.zeros((ny, nx, 3))
        ax = np.array([s * .085, .004, c.z])
        for i in range(ny):
            for j in range(nx):
                t = np.radians(c.th * s) + X[i, j] / r
                d = np.array([np.sin(t), -np.cos(t), 0])
                P[i, j], Nn[i, j] = k.shell.hit(ax + [0, 0, Y[i, j]], d, .12)
        for _ in range(2):
            Nn = unit(Nn + Nn[:, [0, *range(nx - 1)]] + Nn[:, [*range(1, nx), nx - 1]])
        up = np.where((np.abs(u) < .28)[..., None], .0016, .0010) + c.lift
        top = P + Nn * up
        # 边上一圈压进皮肤里
        idx = np.arange(nx * ny).reshape(ny, nx)
        rim = np.concatenate([idx[0], idx[1:, -1], idx[-1, -2::-1], idx[-2:0:-1, 0]])
        low = (P - Nn * .0012).reshape(-1, 3)[rim]
        V = np.concatenate([top.reshape(-1, 3), low])
        f = [[idx[i, j], idx[i, j + 1], idx[i + 1, j + 1], idx[i + 1, j]] for i in range(ny - 1) for j in range(nx - 1)]
        m = len(rim)
        f += [[rim[(i + 1) % m], rim[i], nx * ny + i, nx * ny + (i + 1) % m] for i in range(m)]
        uv = np.column_stack([(u.ravel() + 1) / 2 * c.w, (v.ravel() + 1) / 2 * c.h])
        uv = np.concatenate([uv, uv[rim]])

        def paint(b):
            b.fill(c.main)
            b.lay(b.soft(b.box(c.w * .34, .12, c.w * .66, c.h - .12, .2)), c.pad), b.lay(b.soft(.055 - np.abs(b.box(c.w * .34, .12, c.w * .66, c.h - .12, .2))), c.deep)
            for x_ in np.concatenate([np.linspace(.65, c.w * .28, 4), np.linspace(c.w * .72, c.w - .65, 4)]):
                for y_ in np.linspace(.5, c.h - .5, 3):
                    b.lay(b.soft(b.disc(x_, y_, .075)), c.deep)
            b.lay(b.soft(.07 - b.border()), c.deep)
        k.put(Piece(V, f, uv, (c.w, c.h)), "plaster", paint, only=(bone, bone[:-3] + "UpLeg"), rounds=1, ink=.0006)


@dataclass(frozen=True)
class EarPen:
    """夹在耳朵上的笔。pencil=True 是六角铅笔。out 往外挪多少毫米（头发厚的时候用）。"""
    side: int = 1
    pencil: bool = False
    color: str = "#3F5F9E"
    length: float = 13.5
    pitch: float = 9.                  # 前头往下压几度
    yaw: float = 7.                    # 前头往外张几度
    out: float = 0.
    fore: float = .37                  # 耳朵前面占几成

    def make(c, k):
        k.item = "earpen"
        s, L = c.side, c.length
        S = k.scale({"Head": 1.})
        at = np.array([s * (.0745 + c.out * .001), .0055, 1.4995])                      # 耳轮顶上
        a, b = np.radians([c.pitch, c.yaw])
        fwd = np.array([s * np.sin(b), -np.cos(b) * np.cos(a), -np.sin(a)])
        F = Frame(at, fwd, (0, 0, 1), {"Head": 1.}, S)
        hair = [p for p in k.worn if p.name.startswith("hair") or p.mat.startswith("hair")]
        if hair:                                                                  # 往外挪到大半支露在鬓发外面为止
            from mathutils import Vector
            from mathutils.bvhtree import BVHTree
            tree = BVHTree.FromPolygons(*map(list, (lambda v, f: (v.tolist(), f))(*mesh.join([(p.v, p.f) for p in hair]))))
            q = F(np.column_stack([np.zeros((12, 2)), np.linspace(-L * .22, L * c.fore, 12)]))
            for more in np.arange(0, .0241, .0015):
                if np.mean([tree.ray_cast(Vector(p + [s * more, 0, 0]), Vector((s, 0, 0)), .06)[0] is None for p in q]) > .7:
                    break
            F.at = F.at + [s * more, 0, 0]
        r = .36
        sides = 6 if c.pencil else 8
        z0, z1 = -L * (1 - c.fore), L * c.fore
        if c.pencil:
            prof = [(r * .95, z0), (r, z0 + .1), (r, z0 + 1.0), (r * 1.06, z0 + 1.05), (r * 1.06, z0 + 1.7), (r, z0 + 1.75), (r, z1 - 2.1), (r * .36, z1 - .7), (.05, z1)]
        else:
            prof = [(r * .55, z0 - .5), (r * .55, z0), (r, z0 + .05), (r, 0), (r * 1.08, .05), (r * 1.08, .45), (r, .5), (r * .95, z1 - 2.0), (r * .42, z1 - .5), (r * .15, z1)]
        cum = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.array([(0, prof[0][1])] + prof), axis=0), axis=1))])

        def f(p):
            p.fill(c.color)
            p.lay(p.soft(.16 - np.abs(p.X - .5), .08), mix(c.color, "#FFFFFF", .5)), p.lay(p.soft(.22 - np.abs(p.X - 1.5), .08), mix(c.color, "#1E1838", .35))
            if c.pencil:
                p.lay(p.soft(cum[3] - p.Y), "#D98A92"), p.lay(p.soft(p.Y - cum[3]) * p.soft(cum[6] - p.Y), GOLD[0])
                p.lay(p.soft(p.Y - cum[7] + .12 * np.cos(p.X * 9)), "#E9C79A"), p.lay(p.soft(p.Y - cum[8]), "#33303C")
            else:
                p.lay(p.soft(cum[2] - p.Y), STEEL[0]), p.lay(p.soft(p.Y - cum[4]) * p.soft(cum[7] - p.Y), STEEL[0]), p.lay(p.soft(p.Y - cum[8] - .6), STEEL[0])
        k.put(lathe(prof, sides, (True, True)), "earpen", f, F, hard=True, ink=.0006)
        if not c.pencil:
            q = np.array([(s * r * .8, .0, z0 + .2), (s * (r + .28), 0, z0 + .25), (s * (r + .26), 0, z0 + 2.4), (s * (r + .14), 0, z0 + 4.2), (s * (r + .28), 0, z0 + 4.5)])
            k.ribbon(F(q), np.tile(F.M[0] * s, (5, 1)) + F.M[2] * .02, .40, .12, "earpen.clip", plain(STEEL[0], STEEL[1], .06), S=S, cols=3, W=F.W, hard=True, ink=.0004)


# ---- 手套 --------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Glove:
    """贴着 hands 的网格往外长一层，布线、权重和手一模一样，手指怎么弯都不穿。half=True 是半指。"""
    half: bool = False
    main: str = "#F6F6FB"
    deep: str = "#C3C6DC"
    line: str = "#8D90AE"
    light: str = "#FFFFFF"
    strap: str = None                  # 手腕上的搭扣带
    palm: str = None                   # 掌心另一块料
    pad: str = None                    # 指节上的垫子
    shade: str = "#BFC0DA"
    ink: str = "#55546E"
    thick: float = .10                 # 厘米
    kind: str = "cloth"
    wrist: int = 6                     # 停在手腕第几圈（hands 的 red 环），越大越往上臂

    def cover(c, ring, N, P):
        """哪些面归手套。"""
        import hands as H
        far = set()
        if c.half:
            for m in H.NAMES:
                for r in ring[m + "_ids"][4:]:
                    far |= set(map(int, r))
            for r in ring["Thumb_ids"][5:]:
                far |= set(map(int, r))
        for r in ring["red"][c.wrist + 1:]:
            far |= set(map(int, r))
        return np.array([not far & set(map(int, f)) for f in N.f])

    def build(c, b, hand):
        import hands as H
        hand = hand or H.Hand()
        S, N, ring, P = H._hand(hand, b)
        src, uv, F, _, _, _ = H._layout()
        W = H._weights(S, N, ring, P)
        n = PT.normals(P * .01, N.f)
        keep = c.cover(ring, N, P)
        out = P + n * c.thick
        if not c.half:                                                        # 指甲那里鼓一点，看不出甲片
            out = out + n * .03
        edge = {}
        for f in (f for f, q in zip(N.f, keep) if q):
            for i in range(len(f)):
                edge[(int(f[i]), int(f[(i + 1) % len(f)]))] = 1
        rim = [e for e in edge if (e[1], e[0]) not in edge]
        ends = sorted({x for e in rim for x in e})
        out[ends] += n[ends] * .045                                           # 收口处卷边，厚一点
        faces = [f for f, q in zip(F, keep) if q]
        v0 = out[src]
        # 收口：从卷边翻进去贴到皮肤里
        at = {}
        for f, g in zip((f for f, q in zip(N.f, keep) if q), faces):
            for i in range(len(f)):
                at[(int(f[i]), int(f[(i + 1) % len(f)]))] = (g[i], g[(i + 1) % len(g)])
        V, U, src2, extra = [v0], [uv], [src], []
        m = len(v0)
        for a, z in rim:
            ga, gz = at[(a, z)]
            q = np.stack([out[z], out[a], P[a] - n[a] * .02, P[z] - n[z] * .02])
            V.append(q), U.append(uv[[gz, ga, ga, gz]]), src2.append(np.array([z, a, a, z]))
            extra.append([m, m + 1, m + 2, m + 3])
            m += 4
        V, U, src2 = np.concatenate(V), np.concatenate(U), np.concatenate(src2)
        faces = [list(map(int, f)) for f in faces] + extra
        V, faces, use = mesh.prune(V, faces)
        U, src2 = U[use], src2[use]
        w = {k: W[src2, i] for i, k in enumerate(H.BONES)}
        nn = H._shade(P, N, ring)[src2]
        side = PT.normals(V * .01, faces)
        k = np.zeros(len(V), bool)
        k[len(V) - 4 * len(rim):] = True
        nn = np.where(k[:, None], side, nn)
        return H._pair("hand_glove", S.world(V), faces, U / H.ATLAS, w, nn, ink=.0008, ink_color=c.ink)

    def paint(c, path, n=1024):
        """在手的展开图上画：布料底色、收口的双明线、手背三道筋、掌心补片、搭扣。"""
        import hands as H
        from PIL import Image
        from scipy.ndimage import distance_transform_edt
        from scipy.spatial import cKDTree
        ss = 2 * n
        src, uv, F, tag, _, (S, ring, P) = H._layout()
        _, N, _, _ = H._hand(H.Hand(), B.Body())
        keep = c.cover(ring, N, P)
        nm = PT.normals(P * .01, N.f)
        edge = {(int(f[i]), int(f[(i + 1) % len(f)])) for f, q in zip(N.f, keep) if q for i in range(len(f))}
        rim = np.array([e for e in edge if (e[1], e[0]) not in edge]).reshape(-1, 2)
        line = (P[rim[:, 0]][:, None] * (1 - np.linspace(0, 1, 9)[None, :, None]) + P[rim[:, 1]][:, None] * np.linspace(0, 1, 9)[None, :, None]).reshape(-1, 3)
        tree = cKDTree(line)
        img, on = np.zeros((ss, ss, 3)), np.zeros((ss, ss), bool)
        y, x, A = H._bake(np.concatenate([P[src], nm[src]], 1), [f for f, q in zip(F, keep) if q], uv / H.ATLAS, ss)
        p, up = A[:, :3], A[:, 5]
        col = np.tile(rgb(c.main), (len(p), 1))

        def lay(m, color, k=1.):
            nonlocal col
            m = np.clip(m, 0, 1)[:, None] * k
            col = col + (rgb(color) - col) * m
        soft = lambda d, w=.03: step(d / w + .5)
        back, pad = soft(up - .15, .2), soft(-up - .25, .15)
        wave = lambda pts: H._stroke(p * [1, 1, 0], [(a, b_, 0) for a, b_ in pts], .10)
        if c.palm:
            lay(pad * soft(8.0 - p[:, 0], .1) * soft(p[:, 0] - .6, .1), c.palm)
        # 指缝、关节和手腕上的折
        for m in H.NAMES:
            ax = S.ax[m]
            j = ax.surf(np.array([0.]), np.array([0.]))[0]
            d = p - j
            t, w = d @ ax.d, d @ ax.a
            if c.pad:
                lay(back * soft(.62 - np.sqrt((t / 1.05) ** 2 + (w / .92) ** 2) * .62 + .18, .05), c.pad)
                lay(back * soft(.045 - np.abs(np.sqrt((t / 1.05) ** 2 + (w / .92) ** 2) * .62 - .80), .03), c.line)
            elif not c.half:
                k1, k2 = ax.knot[1], ax.knot[2]
                for q_, a_ in ((k1, .75), (k2, .65)):
                    for e in (-.28, .28):
                        lay(back * soft(.040 - np.abs(t - q_ - e * (1 - (w / .8) ** 2)), .04) * soft(.62 - np.abs(w), .1) * soft(.6 - np.abs(t - q_), .1), c.deep, a_)
                    lay(pad * soft(.05 - np.abs(t - q_ + .1), .05) * soft(.6 - np.abs(w), .1), c.deep, .9)
        if not c.half:
            for a_, b_ in (((5.0, -1.55), (8.0, -1.62)), ((4.8, .20), (8.2, .18)), ((4.6, 1.75), (7.4, 1.95))):               # 手背三道筋
                m = [a_, ((a_[0] + b_[0]) / 2, (a_[1] + b_[1]) / 2 - .02), b_]
                lay(back * wave(m), c.line), lay(back * wave([(u - .02, v + .13) for u, v in m]), c.light)
        for pts in (((1.6, -1.9), (2.4, -.6), (2.2, .9)), ((.4, 1.9), (1.0, .8), (.9, -.4)), ((-.6, -1.6), (-.2, -.3), (-.5, 1.2))):
            m = H._stroke(p * [1, 1, 0], [(a, b_, 0) for a, b_ in pts], .22)
            lay(m * np.maximum(back, pad * .6), c.deep, .85)
        lay(pad * H._stroke(p * [1, 1, 0], [(6.6, -1.8, 0), (5.2, -.4, 0), (3.6, .1, 0), (2.0, -.2, 0)], .20), c.deep, .8)
        lay(pad * H._stroke(p * [1, 1, 0], [(7.2, 2.4, 0), (6.8, .8, 0), (7.0, -.6, 0)], .16), c.deep, .7)
        if c.strap:
            hand_x = p[:, 0]
            lay(soft(.95 - np.abs(hand_x - .35), .04), c.strap)
            lay(soft(.05 - np.abs(np.abs(hand_x - .35) - .95), .04), c.line)
            lay(soft(.04 - np.abs(np.abs(hand_x - .35) - .72), .04) * (np.sin(p[:, 1] * 14 + p[:, 2] * 14) > -.2), c.light, .7)
            lay(back * soft(.05 - np.abs(p[:, 1] + .9), .04) * soft(.95 - np.abs(hand_x - .35), .04), c.line)
        d = tree.query(p)[0]
        lay(soft(.34 - d, .05), c.deep if c.half else c.main)
        lay(soft(.05 - np.abs(d - .36), .04), c.line)
        lay(soft(.035 - np.abs(d - .20), .03) * (np.sin((p @ np.array([3., 9., 7.])) * 1.6) > -.3), c.light, .8)
        img[y, x], on[y, x] = np.clip(col, 0, 1), True
        dd, (i, j) = distance_transform_edt(~on, return_indices=True)
        img = np.where((dd < 24)[..., None], img[i, j], rgb(c.main))
        Image.fromarray((img * 255 + .5).astype("u1")).resize((n, n), Image.LANCZOS).save(path)
        return path


# ---- 对外 --------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Style:
    who: str = ""                      # 人物 id：按 cast.SHAPE 把硬物的变形除掉；空着就是母版
    items: tuple = ()
    glove: Glove = None
    loose: float = .014                # 不知道里面穿什么时，按离皮肤多厚的衣服空出来（米）
    shade: str = "#BCB4D0"             # 布面背光
    hard_shade: str = "#A9A2C2"        # 硬物背光


@lru_cache(8)
def _kit(st):
    k = Kit(B.Body(), st)
    for q in st.items:
        q.make(k)
    return k


def build(b=None, st=None, on=None, hand=None):
    """on: 身上已经穿好的部件（母版尺寸、T 姿），给了就贴着它们量。hand: hands.Hand，手套用。"""
    st = st or WEAR["cap_kid"]
    if on is None and b is None:
        k = _kit(st)
    else:
        k = Kit(b or B.Body(), st, on)
        k.sheets, k.fixed = _kit(st).sheets, True
        for q in st.items:
            q.make(k)
    out = k.parts() if k.items else []
    if st.glove:
        out += [replace(p, mat="gear_glove") for p in st.glove.build(b or B.Body(), hand)]
    return out


def mats(texdir, st=None):
    st = st or WEAR["cap_kid"]
    os.makedirs(texdir, exist_ok=True)
    k, out = _kit(st), {}
    if k.sheets[0]:
        out["gear"] = Mat("#FFFFFF", st.shade, k.paint(0, texdir + "/gear.png"), kind="cloth")
    if k.sheets[1]:
        out["gear_hard"] = Mat("#FFFFFF", st.hard_shade, k.paint(1, texdir + "/gear_hard.png"), kind="metal")
    if st.glove:
        out["gear_glove"] = Mat("#FFFFFF", st.glove.shade, st.glove.paint(texdir + "/gear_glove.png"), kind=st.glove.kind)
    return out


def under(parts, st):
    """戴了手套，手怎么办：整只的把手和指甲拿掉；半指的把盖住的那片手剪掉，边上留一圈。"""
    if not st.glove:
        return parts
    if not st.glove.half:
        return [p for p in parts if not p.name.startswith(("hand_", "nail_")) or p.name.startswith("hand_glove")]
    import hands as H
    _, N, ring, P = H._hand(H.Hand(), B.Body())
    hide = st.glove.cover(ring, N, P)
    open_ = {int(x) for f, q in zip(N.f, hide) if not q for x in f}
    hide = np.array([q and not any(int(x) in open_ for x in f) for f, q in zip(N.f, hide)])
    out = []
    for p in parts:
        if p.name in ("hand_l", "hand_r") and len(p.f) == len(hide):
            f = [q for q, h in zip(p.f, hide) if not h]
            v, f, use = mesh.prune(p.v, f)
            p = replace(p, v=v, f=f, uv=p.uv[use], normals=None if p.normals is None else p.normals[use], bones={k: x[use] for k, x in p.bones.items()})
        out.append(p)
    return out


def keep_straps():
    """给组装器剪藏面的 person.seen 套一层，只管 gear_ 开头的部件：带子离衣服只有几毫米，seen 会把垫在下面的外衣当成盖在上面的，
    把露在外面的带子剪出洞。这里单独问一遍「有没有射线能出去」，不走「被谁盖着」那条；别的部件照原样。"""
    import person
    old = person.seen
    if getattr(old, "gear", False):
        return

    def seen(arm, parts, W, names, test, coats, *a, **q):
        mine = [i for i in test if parts[i].name.startswith("gear_")]
        ok = old(arm, parts, W, names, [i for i in test if i not in mine], coats, *a, **q)
        if mine:
            got = old(arm, parts, W, names, mine, [], *a, **q)
            for i in mine:
                ok[i] = got[i]
        return ok
    seen.gear = True
    person.seen = seen


def wear(w, who, texdir=None, hand=None):
    """w: closet.outfit() 凑好的一身。把 WEAR[who] 的东西贴着这身衣服做好、加进去，返回同一个 w。"""
    import closet
    import hashlib
    keep_straps()
    st = WEAR[who] if isinstance(who, str) else who
    if not texdir:
        src = open(__file__, encoding="utf-8").read() + repr(st)
        texdir = f"{closet.CACHE}/gear_{hashlib.md5(src.encode()).hexdigest()[:14]}"
    w.parts = under(w.parts, st) + build(st=st, on=w.parts, hand=hand)
    w.mats.update(mats(texdir, st))
    return w


BLACK_GLOVE = Glove(True, "#33323B", "#201F28", "#121119", "#5A5966", strap="#47464F", palm="#4A4854", shade="#B7AFCC", ink="#17161D", wrist=5)

WEAR = {
    # 有名字的人
    "cap_kid": Style("cap_kid", (Pack(w=24., h=34.5, d=12., strap=4.4), Plaster(th=14., w=6., lift=.0022))),
    "lost_child": Style("lost_child", (Sling(w=10.8, h=9.2, d=4.0, th=36., skip=("headwear",)),), loose=.018),
    "reporter": Style("reporter", (Camera(), Armband(), EarPen(color="#4A62AE", out=2., pitch=34.)), loose=.018),
    "photographer": Style("photographer", (Camera(True, 14.0, 8.0, 3.4, 3.0, 5.2, 1.085, top="#C9CCD6", skin="#33313A", trim="#8D90A0", strap="#5E4038", strap_deep="#3B2429", strap_w=1.9, thread="#A98672"),), loose=.018),
    "band_bass": Style("band_bass", (Phones(),), loose=.022),
    "librarian": Style("librarian", (Badge(),), loose=.026),
    "club_ai_head": Style("club_ai_head", (Usb(),), loose=.018),
    "courier": Style("courier", (Phone(x=.252, off=.0055),), replace(BLACK_GLOVE, strap="#33323B", pad="#4B4A56"), loose=.020),
    "phone_master": Style("phone_master", (Tools(),), loose=.018),
    "guard": Style("guard", (Keys(),), loose=.020),
    "landlord": Style("landlord", (Keys("wrist", 1, count=3, length=6.4, colors=STEEL),)),
    "boutique_staff": Style("boutique_staff", (Tape(),), loose=.016),
    "ramen_uncle": Style("ramen_uncle", (Towel(w=13.2, x=.096),), loose=.018),
    "station_staff": Style("station_staff", (Whistle(),), Glove(), loose=.020),
    "arcade_staff": Style("arcade_staff", (), BLACK_GLOVE),
    "scrap_seller": Style("scrap_seller", (), replace(BLACK_GLOVE, main="#3C3A40", deep="#28262E", strap=None, palm="#55504F", light="#6E6A70")),
    "clocksmith": Style("clocksmith", (WatchChain(),), loose=.014),
    "cat_granny": Style("cat_granny", (Notebook(),), loose=.024),
    "book_owner": Style("book_owner", (Bookmark(),), loose=.018),
    "nurse": Style("nurse", (Pocket(at=(.116, 1.236)),), loose=.018),
    "clerk_day": Style("clerk_day", (Pocket(at=(.087, 1.228), pens=("#2B2A33",), book="#EDEBEA", book_w=5.2, show=2.8),), loose=.018),
    "homeware_boss": Style("homeware_boss", (EarPen(pencil=True, color="#E8A93A", out=3., pitch=-3.),)),
    # 路人
    "crowd_boy_b": Style("crowd_boy_b", (Pack(w=29., h=42., d=14., main="#6C7D70", deep="#4A5A55", light="#8C9C8B", line="#2A3534", zipc="#36413F", thread="#A9B8A6"),), loose=.020),
    "crowd_office_f": Style("crowd_office_f", (Tote(-1),), loose=.018),
    "crowd_mother": Style("crowd_mother", (Tote(1, 31., 31., 7.6, 1.01, soft=True, main="#EADFCB", deep="#BFAFA8", light="#F6EFE2", line="#7C6A70", thread="#A08D8A", band="#5C7391", inner="#8E8284", strap=2.4, apart=.030),), loose=.022),
    "crowd_kid_f": Style("crowd_kid_f", (Satchel(),)),
    "crowd_kid_m": Style("crowd_kid_m", (Satchel(main="#454862", deep="#2C2E48", light="#6D7296", line="#14152A", thread="#8288A8", lift=.0055),)),
}
